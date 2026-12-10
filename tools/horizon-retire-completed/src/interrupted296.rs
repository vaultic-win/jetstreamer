//! Retire only the interrupted v1 assembly after its replacement landed.
use super::*;

const TARGET: &str = "/var/lib/jetstreamer/horizon296-v4-private-assembly-v1/output/epoch-296.jet";
const UNIT: &str = "foundation-296-v4-private-assembly-v1.service";
const READY: &str =
    "/var/lib/jetstreamer/horizon296-multipart-resume-live-v2/receipts/epoch-296.r2.json";
const READY_SHA: &str = "68157732beb2f1cabebd2d9b04c1a80f5118f6130e8182c4e14765d5448436c9";
const DRAIN: &str = "/var/lib/jetstreamer/horizon296-v4-private-assembly-v2/prior-attempt.json";
const DRAIN_SHA: &str = "4d0ffc2a31b640b9d6159716dc8658433290149e4d22b4395ba93937b7cd59c9";

pub(super) fn selected(t: &Target) -> bool {
    t.epoch == 296 && t.path == Path::new(TARGET)
}

pub(super) fn check_plan(p: &Plan) -> Result<()> {
    ensure!(
        p.schema == "horizon-retire-completed-v1"
            && p.inactive_units.iter().any(|u| u == UNIT)
            && p.proofs.iter().any(|r| r.epoch == 296
                && r.receipt.path == Path::new(READY)
                && r.receipt.sha256 == READY_SHA),
        "interrupted 296 assembly requires its original unit and exact successful R2 readback"
    );
    Ok(())
}

pub(super) fn check(t: &Target) -> Result<()> {
    let drain = Bound {
        path: DRAIN.into(),
        sha256: DRAIN_SHA.into(),
    };
    let previous: Value = serde_json::from_slice(&bound(&drain, LIMIT)?)?;
    let id = &t.identity;
    let stamp_ns = |s: i64, ns: i64| i128::from(s) * 1_000_000_000 + i128::from(ns);
    let original = &previous["archive"]["identity"];
    ensure!(
        selected(t)
            && previous["archive"]["path"] == TARGET
            && original["device"] == id.dev
            && original["inode"] == id.ino
            && original["length"] == id.len
            && original["links"] == id.nlink
            && original["uid"] == id.uid
            && original["gid"] == id.gid
            && original["mode"] == (id.mode & 0o7777)
            && original["mtime_ns"].as_i64().map(i128::from)
                == Some(stamp_ns(id.mtime, id.mtime_ns))
            && original["ctime_ns"].as_i64().map(i128::from)
                == Some(stamp_ns(id.ctime, id.ctime_ns)),
        "interrupted assembly target differs from the PID 1 drain"
    );
    // The existing plan verifier checks the whole-object SHA against the current
    // remote pair. The pinned v2 completion ties that archive to this v1 drain.
    let complete = Bound {
        path: "/var/lib/jetstreamer/horizon296-v4-private-assembly-v2/completion.json".into(),
        sha256: "f8365f59f3fe7cc9c586ed96eaf76a3e355c8b14da6173626ad468aba9d08a4a".into(),
    };
    let done: Value = serde_json::from_slice(&bound(&complete, LIMIT)?)?;
    let ready = Bound {
        path: READY.into(),
        sha256: READY_SHA.into(),
    };
    let r2: Value = serde_json::from_slice(&bound(&ready, LIMIT)?)?;
    let assembly = &done["assembly"];
    ensure!(
        assembly["prior_attempt"] == json!({"path": DRAIN,"sha256": DRAIN_SHA})
            && assembly["epoch"] == 296
            && assembly["slots"] == 432_000
            && assembly["archive"]["sha256"] == r2["archive_sha256"]
            && assembly["archive"]["bytes"] == r2["archive_length"],
        "interrupted assembly lacks its completed and delivered replacement"
    );
    check_units(&[UNIT.to_owned()], true)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plan() -> Plan {
        serde_json::from_value(json!({
            "schema":"horizon-retire-completed-v1","obsolete_local_files_authorized":true,
            "no_staged_consumers_confirmed":true,"remote_mutations":false,
            "inventory_binary":{"path":"/inventory","sha256":"unused"},
            "proofs":[{"epoch":296,"receipt":{"path":READY,"sha256":READY_SHA}}],
            "inactive_units":[UNIT],"targets":[],"audit":"/audit"
        }))
        .unwrap()
    }

    #[test]
    fn exact_interrupted_296_requires_ordinary_plan_and_original_readback() {
        let mut p = plan();
        assert!(check_plan(&p).is_ok());
        p.schema = "horizon-retire-completed-hardlink-group-v1".into();
        assert!(check_plan(&p).is_err());
        let mut p = plan();
        p.proofs[0].receipt.sha256 = "0".repeat(64);
        assert!(check_plan(&p).is_err());
        let mut p = plan();
        p.inactive_units.clear();
        assert!(check_plan(&p).is_err());
    }

    #[test]
    #[ignore = "requires the retained Foundation interrupted assembly and original PID 1 receipts"]
    fn actual_296_interrupted_source_matches_delivered_replacement() {
        let path = PathBuf::from(TARGET);
        let identity = stamp(&exact(&path).unwrap());
        let mut target = Target {
            epoch: 296,
            path,
            identity,
            reason: "superseded interrupted assembly".into(),
            external_bootstrap_review: None,
        };
        check_target(&target).unwrap();
        target.path = PathBuf::from(
            "/var/lib/jetstreamer/horizon296-v4-private-assembly-v2/output/epoch-296.jet",
        );
        assert!(!selected(&target));
        assert!(check_target(&target).is_err());
        target.path = PathBuf::from(TARGET);
        target.identity.ino += 1;
        assert!(check(&target).is_err());
    }
}
