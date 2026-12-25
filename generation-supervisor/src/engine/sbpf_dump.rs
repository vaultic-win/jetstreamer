//! The known E1000 A3 replay wrote one diagnostic outside the guardian.
//! It stays in the failed attempt until a reviewed successor has landed.
//! These are the original bytes, not a reserialization of the diagnostic.
use super::*;
use crate::storage::local::{self, Manifest};
use std::io::Read;

const ATTEMPT: &str = "1000-3";
const N: u64 = 1000;
const BYTES: u64 = 7241;
const SIG: &str =
    "65UfdBapvKwUsL3eZ5EgnsuvahmBUorMWz3PUmUQbaCNUv31n96RdYx2ra1dRcLarkg8S4qiDjSwBwgKaFZd1i5M";
const SECOND: &str =
    "5pAubRs31Ak3dAJrAGdBpFvQigva9qYdUhEoeCZgxAbXQ2q1NY1KE3vGc7Q2a9yzsG3W8DrK952CJxy9zqgMBSfu";
const TICKET: &str = "E1000-A3-93746613-563d-4633-95aa-bb6be8eaf41d";
const REPAIR: &str = "357a1c697e4dd2a349e139bc069c0b3fdc91b7d5dfbd0feb2b64645ac1f86664";
const CONFIG: &str = "e0c120bd53d1cacdda68bca1edbb957ad72a1cb0f2c9e9917687db822f4c1560";
pub(super) const ORDER: &str = "30b52ed44687fb42e1525832c3accfe6f8c24b2fef9022b651bdf21a78e7b125";
pub(super) const RESULT: &str = "541128831323dd71d585f7d080564a6def5becd46d311be08533022df9eb0b10";
pub(super) const DRAIN: &str = "3cdc9f9a24f81a54e2cd45a9adc73dde65eb46d42c02641da714d1ad0d625921";
pub(super) const FAILURE: &str = "3a779ea9e403210665801731bab8d16115e0848b272cae06790af78b5b8f918c";
pub(super) const DUMP: &str = "598f5ee83489134984651e8dd98f3b9bdccd6a96e2fb7f89e9b072c8744ec1ac";
pub(super) const PATH: &str = "mismatch-dumps/mismatch-slot431984064-entry45-tx94-offset3-sig65UfdBapvKwUsL3eZ5EgnsuvahmBUorMWz3PUmUQbaCNUv31n96RdYx2ra1dRcLarkg8S4qiDjSwBwgKaFZd1i5M-1798177830.json";

fn coordinates(v: &Value) -> Result<()> {
    let tx = &v["transaction"];
    ensure!(
        v["version"] == 1
            && v["timestamp_unix"] == 1798177830
            && v["slot"] == 431984064
            && v["bank_slot"] == 431984064
            && v["entry_index"] == 45
            && v["tx_index"] == 94
            && v["offset"] == 3
            && v["entry"]["start_index"] == 91
            && v["entry"]["tx_count"] == 4
            && v["expected"] == "Ok(())"
            && v["actual"] == "Err(InstructionError(3, UnsupportedProgramId))"
            && tx["message_version"] == "v0"
            && tx["signatures"] == json!([SIG, SECOND])
            && tx["address_table_lookups"] == json!([])
            && tx["header"]
                == json!({"required_signatures":2,"readonly_signed":1,"readonly_unsigned":10}),
        "wrong E1000 A3 mismatch"
    );
    let ix = tx["instructions"]
        .as_array()
        .context("missing instructions")?;
    let budget = "ComputeBudget111111111111111111111111111111";
    let programs = [
        (10, budget),
        (10, budget),
        (11, "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"),
        (15, "B1x53qgNmAdZMfPVZvu89qDmNn3RpdKajRFXqCzE7UPU"),
    ];
    ensure!(
        ix.len() == programs.len()
            && ix
                .iter()
                .zip(programs)
                .enumerate()
                .all(|(i, (row, (index, program)))| row["index"] == i as u64
                    && row["program_index"] == index
                    && row["program"] == program)
            && ix[3]["accounts"]
                == json!([
                    0, 16, 3, 12, 4, 5, 17, 2, 6, 7, 18, 14, 13, 19, 15, 8, 6, 9, 1
                ]),
        "wrong signed transaction instructions"
    );
    Ok(())
}

// Validate names and modes before opening any contents. The same contract
// applies to the archived manifest when an interrupted removal is resumed.
pub(super) fn layout(m: &Manifest) -> Result<()> {
    let [root, dir, file] = m.0.as_slice() else {
        bail!("expected only the A3 mismatch dump")
    };
    ensure!(
        root.path.is_empty()
            && dir.path == "mismatch-dumps"
            && [root, dir]
                .iter()
                .all(|d| d.directory && d.mode == 0o700 && d.uid == 1000)
            && !file.directory
            && file.path == PATH
            && file.mode == 0o600
            && file.uid == 1000
            && file.gid == 1001
            && file.size == BYTES,
        "unexpected A3 mismatch file or directory"
    );
    Ok(())
}

pub(super) fn document(m: &Manifest, raw: &str) -> Result<()> {
    layout(m)?;
    let file = &m.0[2];
    ensure!(
        file.hash == DUMP && file.parts == [DUMP] && raw.len() as u64 == BYTES && sha(raw) == DUMP,
        "changed A3 mismatch bytes"
    );
    coordinates(&serde_json::from_str(raw)?)
}

fn attempts(root: &Path) -> Result<File> {
    let state = root
        .parent()
        .and_then(Path::parent)
        .context("missing state directory")?;
    ensure!(
        root.as_os_str() == state.join("attempts").join(ATTEMPT).as_os_str()
            && fs::canonicalize(root)?.as_os_str() == root.as_os_str(),
        "not the canonical E1000 A3 root"
    );
    let dir = local::open_dir(&local::private_root(state)?, "attempts")?;
    let m = dir.metadata()?;
    ensure!(
        m.uid() == 1000 && m.mode() & 0o7777 == 0o700,
        "untrusted attempts directory"
    );
    Ok(dir)
}

pub(crate) fn verify(root: &Path) -> Result<()> {
    let parent = attempts(root)?;
    let original = local::portable_snapshot(&parent, ATTEMPT, layout)?;
    let dir = local::open_dir(&parent, ATTEMPT)?;
    let mut raw = String::new();
    local::read_file(&dir, PATH)?
        .take(BYTES + 1)
        .read_to_string(&mut raw)?;
    document(&original, &raw)?;
    ensure!(
        original == local::portable_snapshot(&attempts(root)?, ATTEMPT, layout)?,
        "A3 attempt changed during inspection"
    );
    Ok(())
}

fn receipt(c: &Connection, kind: &str, pin: &str) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![N, kind, pin],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == pin, "changed E1000 {kind} evidence");
    Ok(serde_json::from_str(&raw)?)
}

// A spent retry is not pending. Follow its retained evidence back to the
// exact consumed operator ticket without re-authorizing or renewing it.
pub(super) fn committed(db: &State, order: &Order) -> Result<()> {
    let c = &db.conn;
    let basis = receipt(c, "repair_failure", REPAIR)?;
    let raw: String = c.query_row(
        "SELECT v FROM settings WHERE k='superseded:1000:3'",
        [],
        |r| r.get(0),
    )?;
    ensure!(
        retirement::has_proof(c, N, "superseded", &sha(&raw), &raw)?,
        "unbound A3 supersession"
    );
    let prior: Value = serde_json::from_str(&raw)?;
    let ids: [Uuid; 3] = serde_json::from_value(prior["artifacts"].clone())?;
    ensure!(
        prior["epoch"] == N
            && prior["attempt"] == 3
            && prior["approval"] == CONFIG
            && prior["reason"] == repair::RETRY
            && basis["campaign"] == json!(db.config.id)
            && basis["attempt"] == 3
            && basis["phase"] == "warmup"
            && basis["artifacts"] == json!(ids),
        "wrong A3 supersession"
    );
    reviewed(
        c,
        db.config.id,
        order.id,
        &order.boot,
        db.generation,
        &prior,
    )
}

fn reviewed(
    c: &Connection,
    campaign: Uuid,
    operation: Uuid,
    boot: &str,
    generation: i64,
    prior: &Value,
) -> Result<()> {
    let retry = prior["retry"].as_str().context("missing A3 retry")?;
    let row = receipt(c, "lane_retry", retry)?;
    let g = &row["grant"];
    let fingerprint = g["fingerprint"]
        .as_str()
        .context("missing A3 fingerprint")?;
    let review = g["operator_review"]
        .as_str()
        .context("missing A3 operator review")?;
    let doc = receipt(c, "restore_review", review)?;
    let o = &doc["observation"];
    let next = doc["replacement"]["sha256"]
        .as_str()
        .context("missing A4 config")?;
    let created = row["generation"]
        .as_i64()
        .context("missing grant generation")?;
    let (request, result): (String, String) = c.query_row(
        "SELECT request,result FROM tickets WHERE epoch=? AND id=?",
        params![N, TICKET],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let out: repair::Outcome = serde_json::from_str(&result)?;
    ensure!(
        row["epoch"] == N
            && row["attempt"] == 3
            && row["failure"] == REPAIR
            && row["ticket"] == TICKET
            && g["stage"] == "replay"
            && g["restart_stage"] == true
            && g["generation"] == created
            && created > 0
            && created <= generation
            && doc["generation"] == created - 1
            && out.epoch == N
            && out.attempt == 3
            && out.ticket == TICKET
            && out.retry
            && out.diagnosis == repair::RETRY
            && out.retry_from == Phase::Warmup
            && out.patch.is_none()
            && out.proof.is_none()
            && g["reason"] == out.reason,
        "unverified A3 ticket disposition"
    );
    ensure!(
        doc["schema"] == "generation-supervisor-sbpf-restore-approval-v1"
            && doc["campaign"] == json!(campaign)
            && doc["boot"] == boot
            && doc["epoch"] == N
            && doc["one_time_handback"] == true
            && doc["ticket"] == TICKET
            && doc["original"]["sha256"] == CONFIG
            && next != CONFIG
            && repair::digest(next, 64)
            && o["schema"] == "generation-supervisor-sbpf-restore-observation-v1"
            && o["campaign"] == doc["campaign"]
            && o["boot"] == boot
            && o["generation"] == doc["generation"]
            && o["epoch"] == N
            && o["attempt"] == 3
            && o["operation"] == json!(operation)
            && o["ticket"] == TICKET
            && o["ticket_sha256"] == sha(request)
            && o["artifacts"] == prior["artifacts"]
            && o["failure"] == REPAIR
            && o["order_sha256"] == ORDER
            && o["result_sha256"] == RESULT
            && o["drain_sha256"] == DRAIN
            && o["replay_failure_sha256"] == FAILURE
            && o["dump_sha256"] == DUMP
            && o["replacement"]["attempt"] == 4
            && o["replacement"]["handoff"] == "gcs",
        "A3 mismatch not covered by committed review"
    );
    ensure!(
        repair::digest(fingerprint,64)
        && get::<bool>(c,&format!("preserve-retry:{retry}"))?==Some(true)
        && get::<String>(c,&format!("lane-retry-used:{N}:{fingerprint}"))?.as_deref()==Some(retry)
        && c.query_row::<bool,_,_>(
            "SELECT (SELECT count(*) FROM events WHERE epoch=?1 AND kind='lane_retry_verified' AND data=?2)=1
                AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='restore_binding_complete' AND data=?3)=1
                AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='restore_reviewed'
                    AND json_extract(data,'$.review')=?4 AND json_extract(data,'$.retry')=?5)=1",
            params![N,serde_json::to_string(retry)?,serde_json::to_string(next)?,review,retry], |r|r.get(0))?,
        "missing committed A3 handback"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn signed_mismatch_has_one_coordinate_and_instruction_sequence() -> Result<()> {
        let mut tx = json!({
            "signatures":[SIG,SECOND], "message_version":"v0", "address_table_lookups":[],
            "header":{"required_signatures":2,"readonly_signed":1,"readonly_unsigned":10}
        });
        let budget = "ComputeBudget111111111111111111111111111111";
        tx["instructions"] = json!([
            {"index":0,"program_index":10,"program":budget},
            {"index":1,"program_index":10,"program":budget},
            {"index":2,"program_index":11,"program":"ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"},
            {"index":3,"program_index":15,"program":"B1x53qgNmAdZMfPVZvu89qDmNn3RpdKajRFXqCzE7UPU",
                "accounts":[0,16,3,12,4,5,17,2,6,7,18,14,13,19,15,8,6,9,1]}
        ]);
        let v = json!({"version":1,"timestamp_unix":1798177830,"slot":431984064,"bank_slot":431984064,
            "entry_index":45,"tx_index":94,"offset":3,"entry":{"start_index":91,"tx_count":4},
            "expected":"Ok(())","actual":"Err(InstructionError(3, UnsupportedProgramId))",
            "transaction":tx});
        coordinates(&v)?;
        assert_eq!(
            PATH,
            format!(
                "mismatch-dumps/mismatch-slot431984064-entry45-tx94-offset3-sig{SIG}-1798177830.json"
            )
        );
        for field in [
            "/version",
            "/timestamp_unix",
            "/slot",
            "/bank_slot",
            "/entry_index",
            "/tx_index",
            "/offset",
            "/entry/start_index",
            "/entry/tx_count",
            "/expected",
            "/actual",
            "/transaction/signatures/0",
            "/transaction/signatures/1",
            "/transaction/address_table_lookups",
            "/transaction/message_version",
            "/transaction/header/required_signatures",
            "/transaction/instructions/0/index",
            "/transaction/instructions/1/program",
            "/transaction/instructions/2/program_index",
            "/transaction/instructions/3/program",
            "/transaction/instructions/3/accounts/17",
        ] {
            let mut wrong = v.clone();
            *wrong.pointer_mut(field).unwrap() = Value::Null;
            assert!(coordinates(&wrong).is_err(), "{field}");
        }
        Ok(())
    }

    #[test]
    fn dump_layout_and_custody_are_closed_to_other_files_and_links() -> Result<()> {
        use std::os::unix::fs::symlink;
        let tmp = tempfile::tempdir()?;
        let state = tmp.path().join("state");
        let root = state.join("attempts").join(ATTEMPT);
        private(&root.join("mismatch-dumps"))?;
        let path = root.join(PATH);
        let other = tmp.path().join("aliased");
        let bytes = vec![b' '; BYTES as usize];
        publish(&path, &bytes)?;
        let parent = local::open_dir(&local::private_root(&state)?, "attempts")?;
        let snapshot = || local::portable_snapshot(&parent, ATTEMPT, |_| Ok(()));
        let mut m = snapshot()?;
        // Test the recorded owner independently of the test process UID.
        for entry in &mut m.0 {
            entry.uid = 1000;
            entry.gid = 1001;
        }
        layout(&m)?;
        assert!(verify(&root).is_err());
        assert!(verify(&state.join("attempts/1000-4")).is_err());
        m.0[2].hash = DUMP.into();
        m.0[2].parts = vec![DUMP.into()];
        assert!(document(&m, std::str::from_utf8(&bytes)?).is_err());
        for i in 0..8 {
            let mut bad = m.clone();
            match i {
                0 => bad.0[0].mode = 0o755,
                1 => bad.0[1].path = "other".into(),
                2 => bad.0[2].path.push('1'),
                3 => bad.0[2].mode = 0o644,
                4 => bad.0[2].size -= 1,
                5 => bad.0[2].uid = 0,
                6 => bad.0[2].gid = 0,
                _ => bad.0.push(m.0[2].clone()),
            }
            assert!(layout(&bad).is_err(), "{i}");
        }
        fs::hard_link(&path, &other)?;
        assert!(snapshot().is_err());
        fs::remove_file(&path)?;
        symlink(&other, &path)?;
        assert!(snapshot().is_err());
        assert_eq!(fs::read(other)?, bytes);
        Ok(())
    }

    #[test]
    fn committed_review_needs_both_consumption_and_the_original_attempt() -> Result<()> {
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE settings(k PRIMARY KEY,v);
            CREATE TABLE events(at,epoch,kind,data);
            CREATE TABLE tickets(epoch,id,request,result);
            CREATE TABLE evidence(epoch,kind,sha,data);",
        )?;
        let campaign = Uuid::new_v4();
        let operation = Uuid::new_v4();
        let artifacts = [Uuid::new_v4(), Uuid::new_v4(), Uuid::new_v4()];
        let next = sha("config A4");
        let fp = sha("fingerprint");
        let request = "original request";
        let out = repair::Outcome {
            epoch: N,
            ticket: TICKET.into(),
            attempt: 3,
            diagnosis: repair::RETRY.into(),
            retry_from: Phase::Warmup,
            reason: "approved".into(),
            patch: None,
            proof: None,
            retry: true,
        };
        c.execute(
            "INSERT INTO tickets VALUES(?,?,?,?)",
            params![N, TICKET, request, serde_json::to_string(&out)?],
        )?;
        let observation = json!({"schema":"generation-supervisor-sbpf-restore-observation-v1",
            "campaign":campaign,"boot":"boot","generation":14,"epoch":N,"attempt":3,
            "ticket":TICKET,"ticket_sha256":sha(request),"operation":operation,"artifacts":artifacts,
            "order_sha256":ORDER,"result_sha256":RESULT,"drain_sha256":DRAIN,"failure":REPAIR,
            "replay_failure_sha256":FAILURE,"dump_sha256":DUMP,"replacement":{"attempt":4,"handoff":"gcs"}});
        let review = evidence(
            &c,
            N,
            "restore_review",
            &json!({
                "schema":"generation-supervisor-sbpf-restore-approval-v1","campaign":campaign,"boot":"boot",
                "generation":14,"epoch":N,"ticket":TICKET,"one_time_handback":true,
                "original":{"sha256":CONFIG},"replacement":{"sha256":next},"observation":observation
            }),
        )?;
        let retry = evidence(
            &c,
            N,
            "lane_retry",
            &json!({
                "epoch":N,"attempt":3,"failure":REPAIR,"ticket":TICKET,"generation":15,
                "grant":{"fingerprint":fp,"operator_review":review,"stage":"replay",
                    "restart_stage":true,"generation":15,"reason":"approved"}
            }),
        )?;
        let prior = json!({"retry":retry,"artifacts":artifacts});
        let check = || reviewed(&c, campaign, operation, "boot", 16, &prior);
        put(&c, &format!("preserve-retry:{retry}"), &true)?;
        put(&c, &format!("lane-retry-used:{N}:{fp}"), &retry)?;
        event(&c, Some(N), "lane_retry_verified", &retry)?;
        event(
            &c,
            Some(N),
            "restore_reviewed",
            &json!({"review":review,"retry":retry}),
        )?;
        assert!(check().is_err());
        event(&c, Some(N), "restore_binding_complete", &next)?;
        check()?;
        assert!(reviewed(&c, campaign, Uuid::nil(), "boot", 16, &prior).is_err());
        assert!(reviewed(&c, campaign, operation, "boot", 14, &prior).is_err());
        for fault in [
            "UPDATE tickets SET request='wrong'",
            "UPDATE tickets SET result=NULL",
            "DELETE FROM settings WHERE k LIKE 'preserve-retry:%'",
            "DELETE FROM settings WHERE k LIKE 'lane-retry-used:%'",
            "DELETE FROM events WHERE kind='lane_retry_verified'",
            "INSERT INTO events SELECT * FROM events WHERE kind='restore_reviewed'",
            "UPDATE evidence SET data=json_set(data,'$.observation.dump_sha256','wrong') WHERE kind='restore_review'",
            "DELETE FROM evidence WHERE kind='lane_retry'",
        ] {
            c.execute_batch("SAVEPOINT mutation")?;
            c.execute(fault, [])?;
            assert!(check().is_err(), "{fault}");
            c.execute_batch("ROLLBACK TO mutation; RELEASE mutation")?;
        }
        check()
    }
}
