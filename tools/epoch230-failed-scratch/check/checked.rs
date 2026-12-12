// Included after the published classifier's metadata-only Store and operator_review functions.
use std::time::{SystemTime, UNIX_EPOCH};
const DRY_PATH: &str = "/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v3/control/proof/accepted.json";
const DRY_SHA: &str = "9ebbce71bcd75164e9e73b56ac196cb178ea830e505b9afe2e368299a2753761";
const TOTAL_LEDGER_BUDGET: usize = 384 << 20;

fn dry_ref() -> Value {
    json!({"path":DRY_PATH,"sha256":DRY_SHA})
}
pub(super) fn base(plan: &Value, boot: &str, scopes: &BTreeMap<usize, Value>) -> Result<()> {
    ensure!(plan["accepted_dry_proof"] == dry_ref(), "unbound dry proof");
    let a = evidence::pinned_json(Path::new(DRY_PATH), 4 << 20, DRY_SHA)?;
    let d = &a["dry_review"];
    ensure!(
        a["boot_id"] == boot
            && a["phase"] == "proof"
            && d["failed_invocation"] == IID
            && a["bytes_retired"] == 0
            && a["disposition_authorized"] == false
            && a["publication_authorized"] == false
            && d["retained_input_bytes_rehashed"] == 20859659246u64
            && d["retained_passes"] == 1
            && d["selected_shards"] == json!([0, 1, 2, 3])
            && d["classification_results"] == json!(scopes)
            && a["pid1_success"]["INVOCATION_ID"] == a["invocation_id"]
            && a["pid1_success"]["_PID"] == "1"
            && a["physical_drain"]
                == json!({"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""}),
        "v3 proof mismatch"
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
    operator_review(digest, i, 57709206, 57709242)?;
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
