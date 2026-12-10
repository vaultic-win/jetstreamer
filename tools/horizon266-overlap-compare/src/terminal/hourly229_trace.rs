//! Preserve the exact failed vote's diagnostic evidence without verifying an archive.
use super::*;

const VOTE_HASH: &str = "GX4nuyd3Z1UXdYCpFD5dS6R5YWDq8P5tZyRFpsoGFoQ";
const SIGNATURE: &str =
    "2bdJqa9VYZmgykpHe4nVvsyye4AiL4gP5A1RNNrapXXwcZHK3Z8QF6o8uogMLy4CKCSuqSZwG8owCVSiesfAwH7";

fn classify(
    rows: &[Value],
    unit: &str,
    invocation: &str,
    boot: &str,
    exit: &UnitState,
) -> Result<&'static str> {
    for row in rows {
        ensure!(
            row["_SYSTEMD_UNIT"] == unit
                && row["_SYSTEMD_INVOCATION_ID"] == invocation
                && row["_BOOT_ID"] == boot
                && row["_UID"] == "1000",
            "foreign epoch 229 trace journal record"
        );
    }
    let messages: Vec<&str> = rows
        .iter()
        .filter_map(|row| row["MESSAGE"].as_str())
        .collect();
    let trace = messages.iter().any(|m| {
        m.contains("historical trace: bank_slot=98979573 parent_slot=98979572 ")
            && m.contains("parent_hash=Some(")
            && m.contains("vote=Some(")
            && m.contains(VOTE_HASH)
            && m.contains("slot_hashes=Some(")
            && m.contains("98979572")
    });
    let mismatch = messages.iter().any(|m| {
        m.contains(
            "historical execution mismatch at slot 98979573 entry 42 transaction 38 signature ",
        ) && m.contains(SIGNATURE)
            && m.contains("expected None, got Some(")
            && m.contains("Custom(2)")
    });
    Ok(
        if trace
            && mismatch
            && exit.get("Result").is_some_and(|x| x == "exit-code")
            && exit.get("ExecMainStatus").is_some_and(|x| x == "1")
        {
            "expected-vote-mismatch-trace-collected"
        } else {
            "diagnostic-incomplete-or-unexpected-exit"
        },
    )
}

pub(super) fn capture(unit: &str, invocation: &str, boot: &str, exit: &UnitState) -> Result<Value> {
    let rows = journal_rows(&[
        "--lines=256",
        &format!("_SYSTEMD_INVOCATION_ID={invocation}"),
        &format!("_SYSTEMD_UNIT={unit}"),
    ])?;
    let encoded = serde_json::to_vec(&rows)?;
    ensure!(
        encoded.len() <= 32 << 20,
        "bounded epoch 229 trace exceeds evidence allowance"
    );
    let outcome = classify(&rows, unit, invocation, boot, exit)?;
    Ok(
        json!({"unit":unit,"invocation_id":invocation,"boot_id":boot,"outcome":outcome,
        "journal_records":rows,"journal_bytes":encoded.len(),"journal_sha256":digest(&encoded),
        "expected_slot":98_979_573,"expected_entry":42,"expected_transaction":38,
        "expected_signature":SIGNATURE,"signed_vote_bank_hash":VOTE_HASH,
        "checkpoint_verified":false,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    fn evidence() -> (Vec<Value>, UnitState) {
        let base = json!({"_SYSTEMD_UNIT":"trace.service","_SYSTEMD_INVOCATION_ID":"iid","_BOOT_ID":"boot","_UID":"1000"});
        let mut trace = base.clone();
        trace["MESSAGE"] = json!(format!(
            "historical trace: bank_slot=98979573 parent_slot=98979572 parent_hash=Some(parent) vote=Some(Vote {{ hash: {VOTE_HASH} }}) slot_hashes=Some([(98979572, parent)])"
        ));
        let mut mismatch = base;
        mismatch["MESSAGE"] = json!(format!(
            "historical execution mismatch at slot 98979573 entry 42 transaction 38 signature {SIGNATURE}: expected None, got Some(Custom(2))"
        ));
        (
            [trace, mismatch].into(),
            [
                ("Result".into(), "exit-code".into()),
                ("ExecMainStatus".into(), "1".into()),
            ]
            .into(),
        )
    }
    #[test]
    fn trace_requires_exact_vote_context_and_failure() {
        let (rows, exit) = evidence();
        assert_eq!(
            classify(&rows, "trace.service", "iid", "boot", &exit).unwrap(),
            "expected-vote-mismatch-trace-collected"
        );
        for (from, to) in [
            ("bank_slot=98979573", "bank_slot=98979574"),
            ("slot_hashes=Some(", "slot_hashes=None("),
            (VOTE_HASH, "other"),
            (SIGNATURE, "other"),
            ("Custom(2)", "Custom(3)"),
        ] {
            let changed = rows
                .iter()
                .cloned()
                .map(|mut row| {
                    row["MESSAGE"] = json!(row["MESSAGE"].as_str().unwrap().replace(from, to));
                    row
                })
                .collect::<Vec<_>>();
            assert_eq!(
                classify(&changed, "trace.service", "iid", "boot", &exit).unwrap(),
                "diagnostic-incomplete-or-unexpected-exit"
            );
        }
        for status in ["timeout", "oom-kill", "success"] {
            let mut changed = exit.clone();
            changed.insert("Result".into(), status.into());
            assert_eq!(
                classify(&rows, "trace.service", "iid", "boot", &changed).unwrap(),
                "diagnostic-incomplete-or-unexpected-exit"
            );
        }
    }
    #[test]
    fn trace_rejects_foreign_boot_invocation_or_uid() {
        let (rows, exit) = evidence();
        for key in [
            "_SYSTEMD_UNIT",
            "_SYSTEMD_INVOCATION_ID",
            "_BOOT_ID",
            "_UID",
        ] {
            let mut changed = rows.clone();
            changed[0][key] = json!("foreign");
            assert!(classify(&changed, "trace.service", "iid", "boot", &exit).is_err());
        }
    }
}
