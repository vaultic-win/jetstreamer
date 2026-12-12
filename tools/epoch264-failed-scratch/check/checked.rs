// Included after the published classifier's metadata-only Store and operator_review functions.
use std::time::{SystemTime, UNIX_EPOCH};
const DRY_PATH: &str = "/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/proof/accepted.json";
const DRY_SHA: &str = "@ACTUAL_E264_DRY_SHA@";
const DRY_BUILD_PATH: &str = "/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/build/accepted.json";
const DRY_BUILD_SHA: &str = "@ACTUAL_E264_DRY_BUILD_SHA@";
const OUT: &str = "/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1";
const TOTAL_LEDGER_BUDGET: usize = 384 << 20;

fn dry_ref() -> Value {
    json!({"path":DRY_PATH,"sha256":DRY_SHA})
}
fn dry_build_ref() -> Value {
    json!({"path":DRY_BUILD_PATH,"sha256":DRY_BUILD_SHA})
}
pub(super) fn base(plan: &Value, boot: &str, scopes: &BTreeMap<usize, Value>) -> Result<()> {
    ensure!(
        plan["accepted_dry_proof"] == dry_ref() && plan["accepted_dry_build"] == dry_build_ref(),
        "unbound dry proof/build"
    );
    let a = evidence::pinned_json(Path::new(DRY_PATH), 4 << 20, DRY_SHA)?;
    let b = evidence::pinned_json(Path::new(DRY_BUILD_PATH), 4 << 20, DRY_BUILD_SHA)?;
    dry_values(&a, &b, boot, scopes)
}
fn v2_chain(a: &Value, b: &Value) -> Result<()> {
    let release = json!({
        "path": "/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json",
        "sha256": "fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784"
    });
    ensure!(
        DRY_BUILD_SHA == "959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111"
            && a["compiler_release"] == release
            && b["compiler_release"] == release
            && a["invocation_id"] != b["invocation_id"]
            && b["manifest"]["sha256"]
                == "698e2c3163410f115784ec9e917b2f7bc56101f9d56a425f9a106d27e880fb83"
            && b["artifact"]["sha256"]
                == "7bee5544d3d6b6be6a1f5f5b140c94e3165ef941693b993ce6e708db6095fb58",
        "changed v2 compiler or dry proof lineage"
    );
    Ok(())
}

fn dry_values(a: &Value, b: &Value, boot: &str, scopes: &BTreeMap<usize, Value>) -> Result<()> {
    v2_chain(a, b)?;
    let d = &a["dry_review"];
    for (row, phase) in [(a, "proof"), (b, "build")] {
        let unit =
            format!("qa-foundation-264-114149276-original-reference-{phase}-dec12-v2.service");
        let event = &row["pid1_success"];
        let iid = row["invocation_id"]
            .as_str()
            .context("missing actual dry invocation")?;
        ensure!(
            iid.len() == 32
                && iid
                    .bytes()
                    .all(|b| b.is_ascii_digit() || matches!(b, b'a'..=b'f'))
                && iid.bytes().any(|b| b != b'0'),
            "invalid dry invocation"
        );
        ensure!(
            row["phase"] == phase
                && row["unit"] == unit
                && row["boot_id"] == boot
                && row["bytes_retired"] == 0
                && row["disposition_authorized"] == false
                && row["publication_authorized"] == false
                && event["_PID"] == "1"
                && event["INVOCATION_ID"] == iid
                && event["UNIT"] == unit
                && event["_BOOT_ID"] == boot.replace('-', "")
                && event["MESSAGE"] == format!("{unit}: Deactivated successfully.")
                && event["__CURSOR"].as_str().is_some_and(|s| !s.is_empty())
                && row["physical_drain"]
                    == json!({"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""}),
            "dry phase not successful and drained"
        );
    }
    ensure!(
        scopes.len() == 4
            && scopes.keys().copied().eq(0..4)
            && a["manifest"] == b["manifest"]
            && a["artifact"] == b["artifact"]
            && b["tests_passed"].as_array().is_some_and(|v| v.len() == 19)
            && b["artifact"]["path"]
                == "/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/output/build/epoch264-reference-review"
            && d["schema"] == "foundation-264-original-dry-reference-evidence-v1"
            && d["boot_id"] == boot
            && d["failed_invocation"] == IID
            && d["bytes_retired"] == 0
            && d["disposition_authorized"] == false
            && d["publication_authorized"] == false
            && d["retained_input_bytes_rehashed"] == 26961723602u64
            && d["retained_passes"] == 1
            && d["selected_shards"] == json!([0, 1, 2, 3])
            && d["classification_results"] == json!(scopes),
        "E264 dry proof/build mismatch"
    );
    Ok(())
}
fn review_shape(r: &Value, plan: &Value, expected: &Value) -> Result<()> {
    ensure!(
        r["check_only"] == true
            && r["publication_authorized"] == false
            && r["disposition_authorized"] == false
            && r.get("retirement_authorized_ledger_sha256").is_none()
            && r.get("checked_review_sha256").is_none()
            && r["reproduction_review"] == dry_ref()
            && r["staged_launch_review"] == plan["independent_staging"]
            && r["scope_ledger_sha256"] == expected["ledger_sha256"]
            && r["accepted_owner_roster"] == plan["reviewed_owner_census"],
        "check authority mismatch"
    );
    Ok(())
}
pub(super) fn authority(plan: &Value, i: usize, expected: &Value) -> Result<String> {
    ensure!(
        i < 4 && expected["scope"] == TARGETS[i].0,
        "invalid check scope"
    );
    let row = &plan["scope_reviews"][i.to_string()];
    let digest = row["sha256"].as_str().context("review SHA")?;
    ensure!(
        digest.len() == 64
            && digest
                .bytes()
                .all(|b| b.is_ascii_digit() || matches!(b, b'a'..=b'f')),
        "invalid digest"
    );
    let p = Path::new(OUT).join(format!("review-{digest}.json"));
    ensure!(row["path"] == json!(p), "scope review location");
    let r = evidence::pinned_json(&p, 1 << 20, digest)?;
    review_shape(&r, plan, expected)?;
    operator_review(digest, i, 64236678, 64237245)?;
    Ok(digest.into())
}
pub(super) struct Pending {
    rows: Vec<(usize, String, Vec<u8>, Value)>,
    bytes: usize,
}
impl Pending {
    pub(super) fn new() -> Self {
        Self {
            rows: Vec::new(),
            bytes: 0,
        }
    }
    pub(super) fn add(
        &mut self,
        i: usize,
        digest: String,
        l: &Ledger,
        expected: &Value,
    ) -> Result<()> {
        ensure!(
            i < 4 && !self.rows.iter().any(|r| r.0 == i) && l.scope == TARGETS[i].0 && l.iid == IID,
            "repeated or foreign checked scope"
        );
        let bytes = serde_json::to_vec(l)?;
        self.bytes = self
            .bytes
            .checked_add(bytes.len())
            .context("ledger byte overflow")?;
        ensure!(
            self.bytes <= TOTAL_LEDGER_BUDGET,
            "checked ledgers exceed priced persistent space"
        );
        let h = format!("{:x}", Sha256::digest(&bytes));
        ensure!(expected["ledger_sha256"] == h, "changed ledger");
        let result = json!({"scope":l.scope,"iid":IID,"sha256":h,"candidate_files":l.files.len(),"leaf_allocated_bytes":l.allocated_leaf_bytes,"review_sha256":digest,"retired_bytes":0});
        self.rows.push((i, digest, bytes, result));
        Ok(())
    }
    pub(super) fn persist(self, plan: &Value, scopes: &BTreeMap<usize, Value>) -> Result<Value> {
        ensure!(
            self.rows.len() == 4 && scopes.len() == 4,
            "check all original numeric shards"
        );
        for (i, digest, _, _) in &self.rows {
            ensure!(
                authority(plan, *i, &scopes[i])? == *digest,
                "scope authority expired or changed"
            );
        }
        let mut evidence = BTreeMap::new();
        for (i, digest, bytes, result) in self.rows {
            let s = Store::new(i)?;
            let check_name = format!("check-{digest}.json");
            s.put("ledger.json", &bytes)?;
            s.json(&check_name, &result)?;
            let proof = serde_json::to_vec(&result)?;
            let name = format!("scope-{i}-ledger.json");
            let pinned = beneath(&s.dir, Path::new(&name), libc::O_PATH, true)?;
            let stamp = Stamp::of(&pinned)?;
            ensure!(
                s.read("ledger.json", TOTAL_LEDGER_BUDGET as u64)?
                    .as_deref()
                    == Some(bytes.as_slice())
                    && s.read(&check_name, 1 << 20)?.as_deref() == Some(proof.as_slice()),
                "durable ledger/check readback failed"
            );
            ensure!(
                stamp == Stamp::of(&pinned)?
                    && stamp == Stamp::of(&absolute(&Path::new(OUT).join(&name), libc::O_PATH)?)?,
                "checked ledger identity changed"
            );
            let ns = |(sec, nsec): (i64, i64)| -> Result<i64> {
                ensure!((0..1_000_000_000).contains(&nsec), "invalid timestamp");
                sec.checked_mul(1_000_000_000)
                    .and_then(|v| v.checked_add(nsec))
                    .context("timestamp overflow")
            };
            evidence.insert(i,json!({"scope":TARGETS[i].0,"check_review":plan["scope_reviews"][i.to_string()],
                "ledger":{"path":Path::new(OUT).join(format!("scope-{i}-ledger.json")),"sha256":result["sha256"]},
                "check":{"path":Path::new(OUT).join(format!("scope-{i}-{check_name}")),"sha256":format!("{:x}",Sha256::digest(proof))},
                "ledger_device":stamp.dev,"ledger_inode":stamp.ino,"ledger_ctime_ns":ns(stamp.ctime)?,"ledger_mtime_ns":ns(stamp.mtime)?,"ledger_bytes":bytes.len(),"candidate_files":result["candidate_files"],"leaf_allocated_bytes":result["leaf_allocated_bytes"]}));
        }
        Ok(json!(evidence))
    }
}
#[cfg(test)]
mod check_tests {
    use super::*;
    fn lineage(phase: &str) -> Value {
        let iid = if phase == "proof" {
            "1234567890abcdef1234567890abcdef"
        } else {
            "2234567890abcdef1234567890abcdef"
        };
        json!({"invocation_id":iid,
            "compiler_release":{"path":"/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json",
                "sha256":"fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784"},
            "manifest":{"path":"synthetic","sha256":"698e2c3163410f115784ec9e917b2f7bc56101f9d56a425f9a106d27e880fb83"},
            "artifact":{"path":"/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/output/build/epoch264-reference-review","sha256":"7bee5544d3d6b6be6a1f5f5b140c94e3165ef941693b993ce6e708db6095fb58"}})
    }

    #[test]
    fn v2_requires_the_original_compiler_drain_and_distinct_successes() {
        let p = lineage("proof");
        let b = lineage("build");
        v2_chain(&p, &b).unwrap();
        assert!(v2_chain(&b, &b).is_err());
        for field in ["/compiler_release/path", "/compiler_release/sha256"] {
            let mut bad = p.clone();
            *bad.pointer_mut(field).unwrap() = json!("foreign");
            assert!(v2_chain(&bad, &b).is_err());
            bad = b.clone();
            *bad.pointer_mut(field).unwrap() = Value::Null;
            assert!(v2_chain(&p, &bad).is_err());
        }
        for key in ["artifact", "manifest"] {
            let mut bad = b.clone();
            bad[key]["sha256"] = json!("changed");
            assert!(v2_chain(&p, &bad).is_err());
        }
    }

    #[test]
    fn dry_proof_requires_both_exact_successful_generations() {
        let boot = "synthetic-boot";
        let scopes = (0..4)
            .map(|i| {
                (
                    i,
                    json!({"scope":TARGETS[i].0,"ledger_sha256":"synthetic-ledger"}),
                )
            })
            .collect::<BTreeMap<_, _>>();
        let sample = |phase: &str| {
            let unit =
                format!("qa-foundation-264-114149276-original-reference-{phase}-dec12-v2.service");
            let mut v = lineage(phase);
            let event = json!({"_PID":"1","INVOCATION_ID":v["invocation_id"],"UNIT":unit,"_BOOT_ID":"syntheticboot","MESSAGE":format!("{unit}: Deactivated successfully."),"__CURSOR":"synthetic-cursor"});
            v["phase"] = json!(phase);
            v["unit"] = json!(unit);
            v["boot_id"] = json!(boot);
            v["pid1_success"] = event;
            v["bytes_retired"] = json!(0);
            v["disposition_authorized"] = json!(false);
            v["publication_authorized"] = json!(false);
            v["physical_drain"] = json!({"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""});
            v
        };
        let mut a = sample("proof");
        let mut b = sample("build");
        b["tests_passed"] = json!(vec!["synthetic-test"; 19]);
        a["dry_review"] = json!({"schema":"foundation-264-original-dry-reference-evidence-v1","boot_id":boot,"failed_invocation":IID,
            "bytes_retired":0,"disposition_authorized":false,"publication_authorized":false,"retained_input_bytes_rehashed":26961723602u64,
            "retained_passes":1,"selected_shards":[0,1,2,3],"classification_results":scopes});
        dry_values(&a, &b, boot, &scopes).unwrap();
        for (which, pointer, value) in [
            (
                0,
                "/dry_review/retained_input_bytes_rehashed",
                json!(20859659246u64),
            ),
            (0, "/dry_review/failed_invocation", json!("foreign")),
            (0, "/dry_review/selected_shards", json!([0, 1, 2, 4])),
            (
                0,
                "/dry_review/classification_results/0/ledger_sha256",
                json!("changed"),
            ),
            (0, "/dry_review/publication_authorized", json!(true)),
            (
                0,
                "/unit",
                json!("qa-foundation-264-114149276-original-reference-proof-dec12-v1.service"),
            ),
            (
                1,
                "/unit",
                json!("qa-foundation-264-114149276-original-reference-build-dec12-v1.service"),
            ),
            (0, "/pid1_success/_PID", json!("7")),
            (1, "/pid1_success/INVOCATION_ID", json!("foreign")),
            (1, "/physical_drain/MainPID", json!("12")),
            (1, "/tests_passed", json!([])),
            (1, "/artifact/sha256", json!("foreign")),
            (1, "/manifest/sha256", json!("foreign")),
            (1, "/boot_id", json!("foreign")),
        ] {
            let mut pair = [a.clone(), b.clone()];
            *pair[which].pointer_mut(pointer).unwrap() = value;
            assert!(
                dry_values(&pair[0], &pair[1], boot, &scopes).is_err(),
                "accepted {which}:{pointer}"
            );
        }
    }
    #[test]
    fn refuses_disposition_or_other_generation_in_check_review() {
        let p = json!({"independent_staging":"s","reviewed_owner_census":"c"});
        let e = json!({"ledger_sha256":"h"});
        let r = json!({"check_only":true,"publication_authorized":false,"disposition_authorized":false,"reproduction_review":dry_ref(),
          "staged_launch_review":"s","scope_ledger_sha256":"h","accepted_owner_roster":"c"});
        assert!(review_shape(&r, &p, &e).is_ok());
        for (key, x) in [
            ("retirement_authorized_ledger_sha256", json!("h")),
            ("checked_review_sha256", Value::Null),
            ("reproduction_review", Value::Null),
            ("scope_ledger_sha256", json!("other")),
            ("disposition_authorized", json!(true)),
            ("staged_launch_review", json!("foreign")),
            ("accepted_owner_roster", Value::Null),
        ] {
            let mut wrong = r.clone();
            wrong[key] = x;
            assert!(review_shape(&wrong, &p, &e).is_err());
        }
    }
    #[test]
    fn ext4_immutable_metadata_only_checked_store_roundtrip() {
        let temp = tempfile::tempdir().unwrap();
        fs::set_permissions(temp.path(), fs::Permissions::from_mode(0o700)).unwrap();
        let dir = File::open(temp.path()).unwrap();
        private_dir(&dir).unwrap();
        let s = Store { dir, i: 2 };
        s.put("ledger.json", b"original").unwrap();
        s.put("ledger.json", b"original").unwrap();
        assert!(s.put("ledger.json", b"conflict").is_err());
        assert_eq!(s.read("ledger.json", 16).unwrap().unwrap(), b"original");
        s.json("check-test.json", &json!({"retired_bytes":0}))
            .unwrap();
        assert_eq!(
            s.maybe("check-test.json").unwrap(),
            Some(json!({"retired_bytes":0}))
        );
    }
}
