//! Match the imported E256 delivery to its sealed reader results. No verifier,
//! cloud access or promotion. Every privileged read uses a fixed filename.
use super::{Owner, R2_RECEIPT, Receipts, V, bytes, json, sha};
use anyhow::{Context, Result, ensure};

pub(super) const READER: &str = "0b621998bc359a3c3264c3e321c7efafd0741675";
const SCRATCH: &str = "/var/lib/jetstreamer/horizon256-reader-scratch-dec12-v1";
const PUBLIC: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
pub(crate) mod live;
const PLUGIN: &str =
    "/var/lib/jetstreamer/horizon296-current-reader-build-v1/output/horizon_pipeline";
const PLUGIN_SHA: &str = "fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output";
const PLAN: &str =
    "/var/lib/jetstreamer/horizon256-current-reader-preparation-v1/epoch-256-plan.json";
const PLAN_SHA: &str = "584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf";

fn reader_dir<'a>(path: &'a str, pid: u32, leaf: &str) -> Option<&'a str> {
    let dir = path.strip_suffix(leaf)?;
    let prefix = format!("{SCRATCH}/epoch-256-{pid}-");
    let suffix = dir.strip_prefix(&prefix)?;
    let tag = suffix.parse::<u128>().ok()?;
    (tag != 0 && tag.to_string() == suffix).then_some(dir)
}

fn directory(path: &str, pid: u32) -> Option<String> {
    reader_dir(path, pid, "/remote-playback-acceptance.json").map(str::to_owned)
}

fn invocation(dir: &str, public: bool) -> Vec<String> {
    let source = if public { PUBLIC } else { OUTPUT };
    let name = if public {
        "remote-plugin"
    } else {
        "local-plugin"
    };
    let mut expected = vec![
        PLUGIN.to_owned(),
        "256".into(),
        source.into(),
        "--verify-only".into(),
        "--threads".into(),
        "4".into(),
        "--verification-report".into(),
        format!("{dir}/{name}.json"),
    ];
    if public {
        expected.extend([
            "--archive-inventory".into(),
            format!("{dir}/public-archive-inventory.json"),
        ]);
    }
    expected
}

fn matches_reports(a: &V, b: &V) -> bool {
    for (play, src) in [(a, OUTPUT), (b, PUBLIC)] {
        let report = &play["report"];
        if play["process_exit_code"] != 0
            || report["schema"] != "jetstreamer-horizon-plugin-playback-v1"
            || report["source"] != src
            || report["full_epoch_verified"] != true
            || report["expected_first_slot"] != 110592000
            || report["expected_last_slot"] != 111023999
            || !play["invocation"]
                .as_array()
                .is_some_and(|args| !args.is_empty())
            || play["invocation"] != report["invocation"]
        {
            return false;
        }
    }
    let data = &a["report"]["report"];
    *data == b["report"]["report"]
        && data["epoch"] == 256
        && data["slots"] == 432000
        && data["first_slot"] == 110592000
        && data["last_slot"] == 111023999
        && data["blocks"] == 396619
        && data["skipped"] == 35381
        && data["worker_count"] == 4
        && [
            "entries",
            "transactions",
            "transaction_updates",
            "orphan_updates",
            "epoch_updates",
            "account_data_bytes",
        ]
        .iter()
        .all(|k| data[*k].is_u64())
        && data["stream_digest"].as_array().is_some_and(|v| {
            v.len() == 32 && v.iter().all(|b| b.as_u64().is_some_and(|x| x <= 255))
        })
}

fn timeline(start: &V, inventory: &V, playback: &V, receipt: &V, now: i64) -> bool {
    matches!((start.as_i64(),inventory.as_i64(),playback.as_i64(),receipt.as_i64()),
        (Some(a),Some(b),Some(c),Some(d)) if a>0 && a<=b && b<=c && c<=d && d<=now)
}

fn reconcile(launch: &V, receipt: &V, play: &V, local: &V, inv: &V, now: i64) -> Result<()> {
    let remote = &play["remote_playback"];
    let object = &remote["object"];
    let etag = receipt["archive_etag"].as_str().context("missing ETag")?;
    ensure!(
        receipt["multipart_part_size"]
            .as_u64()
            .is_some_and(|s| s > 0)
            && play["schema"] == "horizon-r2-current-reader-playback-acceptance-v1"
            && play["reader_commit"] == READER
            && play["epoch"] == 256
            && play["reader_plan"] == json!({"path":PLAN,"sha256":PLAN_SHA})
            && play["readiness_sidecar_committed"] == false
            && play.get("retained_staged_readback_verified").is_none()
            && remote["public_origin"] == PUBLIC
            && local["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local["reader_plan"] == play["reader_plan"]
            && local["full_exit_code"] == 0
            && local.get("verification_drain").is_none()
            && local["local_playback"] == play["local_playback"]
            && matches_reports(&play["local_playback"], &remote["playback"]),
        "reader results disagree"
    );
    ensure!(
        inv["schema"] == "horizon-r2-chronological-audit-inventory-v1"
            && inv["bucket"] == receipt["bucket"]
            && object["bucket"] == receipt["bucket"]
            && object["key"] == receipt["archive_key"]
            && object["length"] == receipt["archive_length"]
            && object["sha256"] == receipt["archive_sha256"]
            && object["etag"] == etag
            && inv["objects"]
                == json!([{"epoch":256,"key":"epoch-256.jet","bytes":receipt["archive_length"],"etag":format!("\"{etag}\"")}])
            && timeline(
                &launch["started_seconds"],
                &inv["observed_at"],
                &play["verified_unix_seconds"],
                &receipt["verified_unix_seconds"],
                now
            ),
        "foreign object or stale reader evidence"
    );
    Ok(())
}

pub(super) fn check(r: &mut Receipts, owner: &Owner, launch: &V, receipt: &V) -> Result<()> {
    let binding = &receipt["current_reader_playback"];
    let dir = directory(binding["path"].as_str().unwrap_or_default(), owner.pid)
        .context("foreign reader directory")?;
    super::private_dirs(r.sudo, &[SCRATCH, &dir])?;
    let play = r.bound("playback", &dir, "remote-playback-acceptance", binding)?;
    let local = r.read("local", &dir, "local-acceptance")?;
    let remote = &play["remote_playback"];
    let inv = r.bound(
        "inventory",
        &dir,
        "public-archive-inventory",
        &remote["archive_inventory"],
    )?;
    reconcile(launch, receipt, &play, &local, &inv, crate::state::now())?;
    for (key, name, result) in [
        ("local_report", "local-plugin", &play["local_playback"]),
        ("public_report", "remote-plugin", &remote["playback"]),
    ] {
        let expected = invocation(&dir, key == "public_report");
        ensure!(
            result["pipeline"] == json!({"path":PLUGIN,"sha256":PLUGIN_SHA})
                && result["invocation"] == json!(expected),
            "foreign reader invocation"
        );
        let report = r.bound(key, &dir, name, &result["report_binding"])?;
        ensure!(report == result["report"], "reader report changed");
    }
    // Root's legacy writer publishes a mutable file. Reopen the exact same
    // leaf after checking the sealed evidence, then require the original hash.
    let raw = bytes(R2_RECEIPT, r.sudo)?.context("receipt vanished")?;
    ensure!(sha(&raw) == r.refs["readback"]["sha256"], "receipt changed");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn playback_paths_are_derived_from_the_original_pid_and_one_decimal_tag() {
        let leaf = "remote-playback-acceptance.json";
        let sample = format!("{SCRATCH}/epoch-256-3236557-1797174190550123456");
        let path = format!("{sample}/{leaf}");
        assert_eq!(directory(&path, 3236557), Some(sample.clone()));
        assert!(directory(&path, 3301443).is_none());
        for bad in [
            "0",
            "001",
            "+123",
            "123/..",
            "123/../124",
            "123/other",
            "123/",
            "-33",
            "123%2F",
            "",
        ] {
            assert!(
                directory(
                    &format!("{SCRATCH}/epoch-256-3236557-{bad}/{leaf}"),
                    3236557
                )
                .is_none()
            );
        }
        assert!(directory(&format!("{sample}/local-acceptance.json"), 3236557).is_none());
    }

    #[test]
    fn ties_playback_to_identical_streams_inventory_and_original_time_window() {
        let data = json!({"epoch":256,"slots":432000,"first_slot":110592000,"last_slot":111023999,"blocks":396619,"skipped":35381,
            "worker_count":4,"entries":1,"transactions":2,"transaction_updates":3,"orphan_updates":4,"epoch_updates":5,"account_data_bytes":6,"stream_digest":vec![42;32]});
        let playback = |source: &str| {
            json!({"process_exit_code":0,"invocation":["reader",source],"report":{
            "schema":"jetstreamer-horizon-plugin-playback-v1","source":source,"invocation":["reader",source],
            "expected_first_slot":110592000,"expected_last_slot":111023999,"full_epoch_verified":true,"report":data}})
        };
        let plan = json!({"path":PLAN,"sha256":PLAN_SHA});
        let proof = json!({
            "launch":{"started_seconds":20},
            "receipt":{"archive_etag":"abc","archive_length":67,"archive_key":"epoch-256.jet","archive_sha256":"hash",
                "multipart_part_size":42,"verified_unix_seconds":24,"bucket":"bucket"},
            "play":{"schema":"horizon-r2-current-reader-playback-acceptance-v1","epoch":256,
                "reader_plan":plan,"reader_commit":READER,"readiness_sidecar_committed":false,
                "verified_unix_seconds":23,"local_playback":playback(OUTPUT),"remote_playback":{"public_origin":PUBLIC,
                   "object":{"length":67,"bucket":"bucket","key":"epoch-256.jet","sha256":"hash","etag":"abc"},"playback":playback(PUBLIC)}},
            "local":{"schema":"horizon-current-reader-local-acceptance-v1","reader_plan":plan,"full_exit_code":0,"local_playback":playback(OUTPUT)},
            "inv":{"schema":"horizon-r2-chronological-audit-inventory-v1","bucket":"bucket","observed_at":22,
                "objects":[{"epoch":256,"key":"epoch-256.jet","bytes":67,"etag":"\"abc\""}]}});
        let ok = |p: &V| {
            reconcile(
                &p["launch"],
                &p["receipt"],
                &p["play"],
                &p["local"],
                &p["inv"],
                24,
            )
            .is_ok()
        };
        assert!(ok(&proof));
        for (key, val) in [
            ("/launch/started_seconds", json!(23)),
            ("/inv/observed_at", json!(24)),
            ("/play/verified_unix_seconds", json!(25)),
            ("/receipt/verified_unix_seconds", json!(25)),
            ("/receipt/multipart_part_size", json!(0)),
            ("/receipt/archive_sha256", json!("foreign")),
            ("/local/full_exit_code", json!(1)),
            ("/play/reader_commit", V::Null),
            ("/play/reader_plan/sha256", V::Null),
            ("/inv/objects/0/epoch", json!(255)),
            ("/inv/objects/0/etag", json!("abc")),
            ("/play/remote_playback/object/length", json!(68)),
            ("/play/remote_playback/public_origin", json!(OUTPUT)),
            (
                "/play/remote_playback/playback/report/full_epoch_verified",
                json!(false),
            ),
            (
                "/play/remote_playback/playback/report/report/stream_digest/2",
                json!(4),
            ),
            ("/play/local_playback/process_exit_code", json!(1)),
            ("/play/readiness_sidecar_committed", json!(true)),
        ] {
            let mut bad = proof.clone();
            *bad.pointer_mut(key).unwrap() = val;
            assert!(!ok(&bad), "{key}");
        }
    }
}
