//! Resolve settings while the landing transaction still has the effect and
//! ticket IDs. A number or UUID appearing in an unrelated key proves nothing.
use crate::{
    repair,
    state::{get, sha},
};
use anyhow::{Result, ensure};
use rusqlite::Connection;
use serde_json::Value;

pub(super) fn prune(c: &Connection, n: u64) -> Result<()> {
    ensure!(!c.is_autocommit(), "landing settings require a transaction");
    ensure!(
        super::super::status_clear(c, n)?
            && repair::pending_retry(c, n)?.is_none()
            && !get::<Value>(c, &format!("recovery:{n}"))?.is_some_and(|v| matches!(
                v["stage"].as_str(),
                Some("Queued" | "Coding" | "Auditing")
            )),
        "unresolved status, retry or recovery for epoch {n}"
    );

    // Keep received:<epoch> while the durable incoming ticket can be seen
    // again. Corruption alerts and release review locks also outlive a lane.
    let mut keys = vec![
        format!("archive:{n}"),
        format!("diagnostic_candidate:{n}"),
        format!("diagnostic_verified:{n}"),
        format!("diagnostic_transfer:{n}"),
        format!("diagnostic_retry_at:{n}"),
        format!("diagnostic_adopted:{n}"),
        format!("gate:diagnostic_archive:{n}"),
        format!("delivery:{n}"),
        format!("delivery-review:{n}"),
        format!("metadata:{n}"),
        format!("prior_delivery:{n}"),
        format!("status_generation_base_{n}"),
        format!("pending_status_{n}"),
        format!("orphan_status:{n}"),
        format!("recheck_intake:{n}"),
        format!("legacy_idle:{n}"),
        format!("legacy_drain:{n}"),
        format!("retired_legacy_owner:{n}"),
        format!("exit:{n}"),
        format!("recovery:{n}"),
        format!("chat-head:{n}"),
        format!("reader_removal:{n}"),
        format!("retire_home:diagnostics:{n}"),
        format!("retire_home:lane-agents:{n}"),
        format!("retire_after:{n}"),
        format!("gate:fit:{n}"),
        format!("gate:retry:{n}"),
        format!("gate:worker:{n}"),
        format!("gate:handoff:{n}"),
        format!("gate:diagnostic:{n}"),
        format!("gate:retirement:{n}"),
        format!("gate:agave_cache:{n}"),
    ];
    if n == 1000 {
        // The journal and its events have the same lifetime. Require the
        // terminal cursor before compacting them in this landing transaction.
        crate::engine::diagnostic::checked_cache_journal(c)?;
        keys.push("proof-cache:1000:5".into());
        crate::engine::diagnostic::cache_maintenance::checked_vote_journal(c)?;
        keys.push("vote-cache:1000:4".into());
        crate::engine::interruption::accounts::checked_cache_journal(c)?;
        keys.push("interrupted-cache:1000:6".into());
        crate::engine::interruption::output::removed(c)?;
        keys.push(crate::engine::interruption::output::KEY.into());
        keys.push(crate::engine::interruption::KEY.into());
    }
    if n == 256 {
        keys.push("transport:256".into());
    }
    if n >= 1000 {
        crate::engine::retirement::automatic::compact(c, n, &mut keys)?;
    }
    attempts(c, n, &mut keys)?;
    let mut effects = c.prepare("SELECT id, result IS NULL FROM effects WHERE epoch=?")?;
    let mut rows = effects.query([n])?;
    while let Some(row) = rows.next()? {
        let id: String = row.get(0)?;
        ensure!(
            !row.get::<_, bool>(1)?
                && get::<Value>(c, &format!("removing:operation_retired:{id}"))?.is_none()
                && get::<Value>(c, &format!("diagnostic_removing:{id}"))?.is_none(),
            "unfinished effect {id}"
        );
        keys.extend([
            format!("operation_retired:{id}"),
            format!("yield:{id}"),
            format!("diagnostic_retired:{id}"),
            format!("diagnostic_full:{id}"),
            format!("diagnostic_accounts:{id}"),
            format!("diagnostic_finalized_position:{id}"),
            format!("diagnostic_finalized_loader:{id}"),
            format!("diagnostic_signed_message:{id}"),
            format!("diagnostic_opening_rewards:{id}"),
            format!("diagnostic_feature_activations:{id}"),
        ]);
    }

    let generation = get::<i64>(c, "generation")?;
    let mut tickets = c.prepare("SELECT id, result IS NULL FROM tickets WHERE epoch=?")?;
    let mut rows = tickets.query([n])?;
    while let Some(row) = rows.next()? {
        let id: String = row.get(0)?;
        ensure!(!row.get::<_, bool>(1)?, "unfinished ticket {id}");
        // A read-only investigation can still be returning its answer after
        // the controller records the repair result. Fence live callbacks.
        for (prefix, field) in [
            ("lane-agent", "generation"),
            ("investigation", "generation"),
            ("repair", "running"),
        ] {
            let key = format!("{prefix}:{id}");
            if let Some(value) = get::<Value>(c, &key)? {
                ensure!(
                    value[field].is_null()
                        || value[field].as_i64().is_some_and(|g| Some(g) != generation),
                    "active repair worker for ticket {id}"
                );
                keys.push(key);
            }
        }
        keys.push(format!("repair-policy:{id}"));
    }

    let mut remove = c.prepare("DELETE FROM settings WHERE k=?")?;
    for key in keys {
        remove.execute([key])?;
    }
    Ok(())
}

fn attempts(c: &Connection, n: u64, keys: &mut Vec<String>) -> Result<()> {
    // Include historical attempts without assuming contiguous attempt IDs.
    let separator = format!(":{n}:");
    let mut stmt = c.prepare("SELECT k FROM settings WHERE instr(k, ?) > 0")?;
    let mut rows = stmt.query([&separator])?;
    while let Some(row) = rows.next()? {
        let key: String = row.get(0)?;
        let Some((prefix, suffix)) = key.split_once(&separator) else {
            continue;
        };
        if prefix == "lane-retry-used" {
            if suffix.len() == 64
                && suffix
                    .bytes()
                    .all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
            {
                keys.push(key);
            }
            continue;
        }
        let Ok(attempt) = suffix.parse::<u64>() else {
            continue;
        };
        if attempt.to_string() != suffix {
            continue;
        }
        match prefix {
            "snapshot" | "cleanup" | "transient" | "interrupted" | "diagnostic"
            | "repair-resources" | "gate:failed-replay" | "gate:superseded" | "attempt_retired" => {
            }
            "removing:attempt_retired" => anyhow::bail!("unfinished removal for {n}:{attempt}"),
            "superseded" => {
                // The sweep names its release marker by the exact stored
                // bytes, including the original serialization of numbers.
                let raw: String =
                    c.query_row("SELECT v FROM settings WHERE k=?", [&key], |r| r.get(0))?;
                let record: Value = serde_json::from_str(&raw)?;
                ensure!(
                    record["epoch"] == n && record["attempt"] == attempt,
                    "foreign supersession record {key}"
                );
                keys.push(format!("released:{}", sha(raw)));
            }
            _ => continue,
        }
        keys.push(key);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::put;
    use serde_json::json;

    fn fixture() -> Result<Connection> {
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
             CREATE TABLE effects(id TEXT PRIMARY KEY, epoch INTEGER, result TEXT);
             CREATE TABLE tickets(id TEXT PRIMARY KEY, epoch INTEGER, result TEXT);
             INSERT INTO effects VALUES ('op',25,'{}'), ('op2',250,NULL);
             INSERT INTO tickets VALUES ('ticket',25,'{}'), ('ticket2',250,NULL);",
        )?;
        put(&c, "generation", &8)?;
        put(&c, "archive:25", &true)?;
        Ok(c)
    }

    #[test]
    fn e1000_sweep_and_events_retire_together_only_after_completion() -> Result<()> {
        let mut db = fixture()?;
        db.execute_batch("CREATE TABLE events(seq INTEGER PRIMARY KEY,at,epoch,kind,data);")?;
        let c = db.transaction()?;
        let key = "proof-cache:1000:5";
        let check = crate::engine::diagnostic::checked_cache_journal;
        check(&c)?;
        prune(&c, 1000)?;
        let subject = json!({"campaign":uuid::Uuid::new_v4(),"boot":"test","epoch_version":7622,
          "handback":{"path":"/review","sha256":sha("review")},"retry":sha("retry"),
          "cache":"5be665a3-feda-4e11-ab7a-dc3fb7094138",
          "operation":"518289be-325d-4175-a5e4-b60e2d21b846",
          "drain":crate::engine::proof_dump::DRAIN,
          "predecessor":"b81ab3a2f896dd525231ca72471dbb6821ad94b931de745bdaa9fd388cb9e237",
          "inventory":{"accounts":2,"indexes":1,"names":4,"allocated":32768,
             "targets":sha("t"),"directories":sha("d"),"preserved":sha("p")}});
        let cursor = json!({"plan":subject["inventory"],"remaining":0,"directories":[null,null,null,null],
          "first_changed":null,"prefixes":[{"hash":sha("t"),"partial":false,"touched":0}]});
        put(&c, key, &json!({"subject":subject,"cursor":cursor}))?;
        crate::state::event(&c, Some(1000), "proof_accounts_removing", &subject)?;
        assert!(prune(&c, 1000).is_err());
        let end = json!({"cache":subject["cache"],"operation":subject["operation"],"retry":subject["retry"],"drain":subject["drain"],
            "inventory":subject["inventory"],"remaining_target_names":0,"artifact_released":false,"status_retired":false,"replay_started":false});
        crate::state::event(&c, Some(1000), "proof_accounts_removed", &end)?;
        check(&c)?;
        prune(&c, 1000)?;
        assert!(get::<Value>(&c, key)?.is_none());
        c.execute("DELETE FROM events WHERE epoch=1000", [])?;
        check(&c)?;
        Ok(())
    }

    #[test]
    fn keys_are_bound_to_exact_epoch_attempt_effect_and_ticket() -> Result<()> {
        let mut db = fixture()?;
        let c = db.transaction()?;
        let raw = r#"{ "epoch":25, "attempt":1, "sample":1.00 }"#;
        c.execute("INSERT INTO settings VALUES('superseded:25:1',?)", [raw])?;
        let release = format!("released:{}", sha(raw));
        let retry = format!("lane-retry-used:25:{}", sha("basis"));
        let obsolete = [
            "archive:25",
            "snapshot:25:1",
            "cleanup:25:3",
            "attempt_retired:25:3",
            "diagnostic:25:1",
            "repair-resources:25:1",
            "gate:superseded:25:1",
            "gate:failed-replay:25:1",
            "gate:worker:25",
            "retire_home:lane-agents:25",
            "chat-head:25",
            "reader_removal:25",
            "pending_status_25",
            "orphan_status:25",
            "operation_retired:op",
            "diagnostic_retired:op",
            "yield:op",
            "diagnostic_finalized_position:op",
            "diagnostic_finalized_loader:op",
            "diagnostic_signed_message:op",
            "diagnostic_opening_rewards:op",
            "diagnostic_feature_activations:op",
            "repair:ticket",
            "repair-policy:ticket",
            "lane-agent:ticket",
            "investigation:ticket",
            &release,
            &retry,
        ];
        let keep = [
            "campaign",
            "gate:storage",
            "lane-agent-generation",
            "repair-reviewed:base",
            "received:25",
            "received-proof:op",
            "received-intent:op",
            "merge-corruption:25",
            "transport:256",
            "archive:250",
            "archive:025",
            "snapshot:250:1",
            "snapshot:25:1:2",
            "snapshot:25:01",
            "lane-retry-used:25:other",
            "gate:other:25",
            "custom:25:1",
            "retire_home:other:25",
            "released:other",
            "operation_retired:op2",
            "yield:ticket",
            "lane-agent:op",
            "repair:ticket2",
            "investigation:ticket2",
        ];
        for key in obsolete {
            put(&c, key, &Value::Null)?;
        }
        put(&c, "lane-agent:ticket", &json!({"generation":7}))?;
        for key in keep {
            put(&c, key, &true)?;
        }
        prune(&c, 25)?;
        for key in obsolete.into_iter().chain(["superseded:25:1"]) {
            assert!(get::<Value>(&c, key)?.is_none(), "{key}");
        }
        for key in keep {
            assert_eq!(get::<bool>(&c, key)?, Some(true), "{key}");
        }
        prune(&c, 256)?;
        assert!(get::<Value>(&c, "transport:256")?.is_none());
        c.rollback()?;
        assert_eq!(get::<bool>(&db, "archive:25")?, Some(true));
        Ok(())
    }

    #[test]
    fn outstanding_work_blocks_pruning_before_any_deletion() -> Result<()> {
        let mut db = fixture()?;
        assert!(prune(&db, 25).is_err());
        for (key, value) in [
            ("pending_status_25", json!({"pending":true})),
            ("orphan_status:25", json!("request")),
            ("status_failures", json!({"25":"unconfirmed"})),
            ("lane-retry-pending:25", json!("retry")),
            ("recovery:25", json!({"stage":"Coding"})),
            ("lane-agent:ticket", json!({"generation":8})),
            ("investigation:ticket", json!({"generation":8})),
            ("repair:ticket", json!({"running":8})),
            ("removing:operation_retired:op", json!("digest")),
            ("removing:attempt_retired:25:1", json!("digest")),
            ("diagnostic_removing:op", json!({})),
            ("superseded:25:1", json!({"epoch":250,"attempt":1})),
        ] {
            let c = db.transaction()?;
            put(&c, key, &value)?;
            assert!(prune(&c, 25).is_err(), "{key}");
            assert_eq!(get::<bool>(&c, "archive:25")?, Some(true));
            assert_eq!(get::<Value>(&c, key)?, Some(value));
        }
        for sql in [
            "UPDATE effects SET result=NULL WHERE epoch=25",
            "UPDATE tickets SET result=NULL WHERE epoch=25",
        ] {
            let c = db.transaction()?;
            c.execute(sql, [])?;
            assert!(prune(&c, 25).is_err());
            assert_eq!(get::<bool>(&c, "archive:25")?, Some(true));
        }
        Ok(())
    }
}
