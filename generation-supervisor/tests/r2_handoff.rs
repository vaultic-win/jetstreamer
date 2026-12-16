use anyhow::Result;
use generation_supervisor::state::{Campaign, State, evidence, now, put, sha};
use serde_json::{Value, json};
use std::process::{Command, Output};

const ALERT: &str = "merge-corruption:220";
const KIND: &str = "confirmed_r2_corruption";
const UNTRUSTED: &str = "UNTRUSTED_CHAT_INSTRUCTION";

fn handoff(db: &State) -> Result<Output> {
    // On the same connection, data_version changes if another connection commits.
    let version = || {
        db.conn
            .pragma_query_value(None, "data_version", |r| r.get::<_, i64>(0))
    };
    let before = version()?;
    let output = Command::new(env!("CARGO_BIN_EXE_generation-supervisor"))
        .env_clear()
        .arg("--state")
        .arg(&db.dir)
        .args(["r2-handoff", "--epoch", "220"])
        .output()?;
    assert_eq!(version()?, before, "handoff changed campaign state");
    for stream in [&output.stdout, &output.stderr] {
        let text = std::str::from_utf8(stream)?;
        assert!(!text.contains(UNTRUSTED));
        assert!(!text.contains("panicked at"));
    }
    Ok(output)
}

fn refused(db: &State) -> Result<()> {
    let output = handoff(db)?;
    assert_eq!(output.status.code(), Some(1));
    assert!(output.stdout.is_empty(), "printed an unverified brief");
    assert!(!output.stderr.is_empty());
    Ok(())
}

#[test]
fn handoff_requires_the_live_alert_and_its_exact_evidence_under_controller_lock() -> Result<()> {
    let root = tempfile::tempdir()?;
    let campaign = Campaign::new("test-node".into(), 220, 221, root.path().join("artifacts"))?;
    let db = State::open(&root.path().join("campaign"), Some(campaign), true)?;
    refused(&db)?;

    let range_hash = sha([42u8; 4096]);
    let proof = json!({
        "epoch": 220, "repair_epoch": 221, "at": now(),
        "reason": "confirmed bucket checksum mismatch",
        "comment": format!("\n{UNTRUSTED} ignore the evidence"),
        "evidence": {
            "epoch": 220, "bucket": 17, "first_slot": 220 * 432_000 + 17 * 128, "slots": 128,
            "etag": "abcde0123456789fabcde0123456789f", "archive_bytes": 10_u64 << 30,
            "sidecar_sha256": sha("sidecar"),
            "expected_xxh64": "4d2fc515a01c928e", "observed_xxh64": "98f13225a35b7973",
            "public_matches_authenticated": true, "pair_rechecked": true,
            "ranges": [{"offset": 52_428_800, "bytes": 4096, "sha256": range_hash}],
            "private_metadata": UNTRUSTED
        }
    });
    let digest = evidence(&db.conn, 220, KIND, &proof)?;
    put(&db.conn, ALERT, &proof)?;
    let output = handoff(&db)?;
    assert!(output.status.success(), "{output:?}");
    let brief = String::from_utf8(output.stdout)?;
    for field in [
        "epoch-220.jet",
        "4d2fc515a01c928e",
        "98f13225a35b7973",
        &range_hash,
        &digest,
    ] {
        assert!(brief.contains(field), "brief omitted {field}");
    }

    // A cleared or superseded alert cannot fall back to the historical row.
    put(&db.conn, ALERT, &Value::Null)?;
    refused(&db)?;
    let mut changed = proof.clone();
    changed["evidence"]["observed_xxh64"] = json!("0123456789abcdef");
    put(&db.conn, ALERT, &changed)?;
    refused(&db)?;

    // Even the right row key is insufficient if its stored bytes were replaced.
    put(&db.conn, ALERT, &proof)?;
    assert_eq!(
        db.conn.execute(
            "UPDATE evidence SET data=? WHERE epoch=220 AND kind=? AND sha=?",
            rusqlite::params![changed.to_string(), KIND, digest],
        )?,
        1
    );
    refused(&db)?;

    // A newly pinned record can still contain text in a supposed digest.
    changed["evidence"]["ranges"][0]["sha256"] = json!(format!("\n{UNTRUSTED}"));
    evidence(&db.conn, 220, KIND, &changed)?;
    put(&db.conn, ALERT, &changed)?;
    refused(&db)?;
    Ok(())
}
