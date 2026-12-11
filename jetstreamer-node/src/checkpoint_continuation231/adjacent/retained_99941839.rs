//! Extend the held 99,919,374 snapshot through 99,941,839 without changing the prior route.
use super::*;

pub(super) const BOOTSTRAP: u64 = 99_919_374;
pub(super) const END: u64 = 99_941_839;
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1";
pub(super) const UNIT: &str =
    "horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service";
pub(super) const PREDECESSOR: &str = "e3ead194680a483497af7f9779cf7039";
pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
    "882e7e07b449d23b2fa5ddc290acb8b07aee2f73a4e7f490ae2b460ca2c1229e";
pub(super) const PREDECESSOR_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1/terminal.json";
const PREDECESSOR_TERMINAL_SHA: &str =
    "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269";
const PREDECESSOR_VERIFICATION: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1/verification-run-v1/completion.json";
const PREDECESSOR_VERIFICATION_SHA: &str =
    "cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b";
const PREDECESSOR_DRAIN: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1/verification-run-v1/verified-drain.json";
const PREDECESSOR_DRAIN_SHA: &str =
    "8042c52888655e878aa79be942c68a843bec6bbd17ac7541cc85557d9433307c";
const PREDECESSOR_OVERLAP: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1/strict-overlap-run-v1/completion.json";
const PREDECESSOR_OVERLAP_SHA: &str =
    "12b5f4152f4439dd055c5fc1cf7d0eb76fffba47853b5fd1b31353dfd367458a";
pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_verification";
const BOOTSTRAP_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon231-99926737-direct-static-v1/predecessor-terminal.json";
const BOOTSTRAP_TERMINAL_SHA: &str =
    "ba529c1e8601c121d296f83bf9b953d77c2b0b05b5037c6653ab093056840792";
const BOOTSTRAP_VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon231-99926737-direct-static-v1/predecessor-verification.json";
const BOOTSTRAP_VERIFICATION_SHA: &str =
    "90c5f7e238cdd17e33f6475007046554752db324fed5df77f4ecced36118deb3";
const BOOTSTRAP_INVOCATION: &str = "292231cee15b4717bca3ec454a86d909";
const BOOTSTRAP_LAUNCH_SHA: &str =
    "39bccf5bfc2a5342aff59d58c0ad486f4cf16095dc10e14d64319044a913df08";
const PRIOR_SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99934488-retained-static-v1/source.json";
const PRIOR_SOURCE_SHA: &str = "1b5f4087c090532c94b4d789566cebc93e15ad5bcf55c3b3b50ad8456328a9d3";
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon231-99919374-direct-bootstrap-intake-v1/custody.json";
const CUSTODY_SHA: &str = "5377a6282896fcfc902106565769136f2ecebb166b050eef6365987c67a84b69";
pub(super) const SNAPSHOT_SHA: &str =
    "4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1";
pub(super) const SNAPSHOT_BYTES: u64 = 10_205_180_990;
pub(super) const SNAPSHOT_NAME: &str =
    "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json";
pub(super) const SOURCE_SHA: &str = match option_env!("JETSTREAMER_EPOCH231_99941839_SOURCE_SHA256")
{
    Some(v) => v,
    None => "",
};
pub(super) const WORKER_SHA: &str = match option_env!("JETSTREAMER_EPOCH231_99941839_WORKER_SHA256")
{
    Some(v) => v,
    None => "",
};
pub(super) const BOOTSTRAP_ACCOUNTS: &str = "HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD";
pub(super) const BOOTSTRAP_BLOCK: &str = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV";
pub(super) const PRIOR_SEAM_SLOT: u64 = 99_926_737;
pub(super) const PRIOR_SEAM_ACCOUNTS: &str = "BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU";
const PRIOR_SEAM_BLOCK: &str = "ERCm6KXb48nEebJTAK2X7b1M9sG5tZ2pYpfSCXZ9CRqu";
pub(super) const SEAM_SLOT: u64 = 99_934_488;
pub(super) const SEAM_ACCOUNTS: &str = "GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT";
const SEAM_BLOCK: &str = "4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV";
pub(super) const END_ACCOUNTS: &str = "6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi";
pub(super) const END_BLOCK: &str = "HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf";

fn evidence(path: &str, digest: &str) -> Evidence {
    Evidence {
        path: PathBuf::from(path),
        sha256: digest.into(),
    }
}
fn bound(path: &str, digest: &str) -> Result<Value, String> {
    json_evidence(&evidence(path, digest))
}
fn bank(v: &Value) -> Result<SegmentCheckpointSummary, String> {
    serde_json::from_value(v.clone()).map_err(|e| e.to_string())
}
fn closed_terminal(t: &Value, invocation: &str, launch: &str) -> bool {
    t["schema"] == "foundation-epoch231-hourly-terminal-v1"
        && t["epoch"] == EPOCH
        && t["invocation_id"] == invocation
        && t["launch"]["sha256"] == launch
        && t.get("failure").is_some_and(Value::is_null)
        && t["producer"]["ExecMainStatus"] == "0"
        && t["producer"]["MainPID"] == "0"
        && t["producer"]["ControlGroup"] == ""
        && t["guard_drained"] == true
        && t["timer"]["ActiveState"] == "inactive"
        && t["publication_authorized"] == false
}
pub(super) fn validate_paths(plan: &AdjacentPlan) -> Result<(), String> {
    require(
        plan.hourly_source.path == Path::new(SOURCE)
            && plan.predecessor_terminal.path == Path::new(PREDECESSOR_TERMINAL)
            && plan.predecessor_terminal.sha256 == PREDECESSOR_TERMINAL_SHA
            && plan.predecessor_verification.path == Path::new(PREDECESSOR_VERIFICATION)
            && plan.predecessor_verification.sha256 == PREDECESSOR_VERIFICATION_SHA,
        "retained 231 successor requires its exact source and predecessor receipts",
    )
}
pub(super) fn predecessor_verification_matches(_: &AdjacentPlan, t: &Value, v: &Value) -> bool {
    v["schema"] == "foundation-epoch231-99934488-retained-private-poh-completion-v1"
        && v["epoch"] == EPOCH
        && v["producer_invocation"] == PREDECESSOR
        && v["terminal"] == json!(evidence(PREDECESSOR_TERMINAL, PREDECESSOR_TERMINAL_SHA))
        && v["archive"] == t["private_output"]["archive"]
        && v["manifest"] == t["private_output"]["manifest"]
        && v["positions"] == 15_114
        && v["blocks"] == 13_900
        && v["verified"] == true
        && v["full_poh_verified"] == true
        && v["publication_authorized"] == false
}
fn source_contract(s: &Value) -> Result<(), String> {
    let prior = bank(&s["prior_checkpoint"])?;
    let seam = bank(&s["checkpoint"])?;
    require(
        s["schema"] == "foundation-epoch231-99941839-retained-source-candidate-v1"
            && s["epoch"] == EPOCH
            && s["retained_bootstrap_slot"] == BOOTSTRAP
            && s["first_slot"] == BOOTSTRAP + 1
            && s["last_slot"] == END
            && s["positions"] == 22_465
            && s["extension_first_slot"] == SEAM_SLOT + 1
            && s["extension_positions"] == 7_351
            && s["extension_blocks"] == 6_800
            && s["total_recorded_blocks"] == 20_700
            && prior.slot == PRIOR_SEAM_SLOT
            && prior.slot_complete
            && prior.accounts_hash == PRIOR_SEAM_ACCOUNTS
            && prior.last_blockhash == PRIOR_SEAM_BLOCK
            && seam.slot == SEAM_SLOT
            && seam.slot_complete
            && seam.accounts_hash == SEAM_ACCOUNTS
            && seam.last_blockhash == SEAM_BLOCK
            && s["blocks"]["first_child"]["parentSlot"] == SEAM_SLOT
            && s["blocks"]["first_child"]["previousBlockhash"] == SEAM_BLOCK
            && s["blocks"]["terminal"]["blockhash"] == END_BLOCK
            && s["expected_end_accounts_hash"] == END_ACCOUNTS
            && s["cached_endpoints"]["terminal"]["generation"] == "1633715480659616"
            && s["replay_admitted"] == false
            && s["publication_authorized"] == false,
        "retained 231 successor source differs from the exact checkpoints and scope",
    )
}
fn predecessor_evidence_matches(t: &Value, v: &Value, d: &Value, overlap: &Value) -> bool {
    d["completion"]
        == json!(evidence(
            PREDECESSOR_VERIFICATION,
            PREDECESSOR_VERIFICATION_SHA
        ))
        && d["pid1_success_cursor"]
            .as_str()
            .is_some_and(|s| s.starts_with("s="))
        && d["publication_authorized"] == false
        && v["verifier_invocation"].as_str().is_some_and(|s| {
            s.len() == 32
                && s.bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        })
        && overlap["schema"] == "foundation-epoch231-99934488-private-overlap-v1"
        && overlap["epoch"] == EPOCH
        && overlap["successor"] == v["terminal"]
        && overlap["successor_verification"] == d["completion"]
        && overlap["successor_invocation"] == PREDECESSOR
        && overlap["successor_archive"] == t["private_output"]["archive"]
        && overlap["first"] == BOOTSTRAP + 1
        && overlap["last"] == PRIOR_SEAM_SLOT
        && overlap["positions"] == 7_363
        && overlap["terminal_overlap_blockhash"] == PRIOR_SEAM_BLOCK
        && overlap["normalized_sha256"]
            .as_str()
            .is_some_and(|s| sha(s).is_ok())
        && overlap["publication_authorized"] == false
}
pub(super) fn validate_source(s: &Value) -> Result<(), String> {
    source_contract(s)?;
    let prior = bound(PRIOR_SOURCE, PRIOR_SOURCE_SHA)?;
    let terminal = bound(PREDECESSOR_TERMINAL, PREDECESSOR_TERMINAL_SHA)?;
    require(
        s["prior_checkpoint"] == prior["checkpoint"]
            && s["checkpoint"] == terminal["private_output"]["terminal_checkpoint"],
        "retained 231 source changed a previously verified full Bank or raw cursor",
    )?;
    let custody = bound(CUSTODY, CUSTODY_SHA)?;
    require(
        custody["input"]["sha256"] == SNAPSHOT_SHA && custody["input"]["bytes"] == SNAPSHOT_BYTES,
        "retained 231 bootstrap differs from its accepted custody",
    )
}
pub(super) fn predecessor_checkpoint(
    plan: &AdjacentPlan,
) -> Result<SegmentCheckpointSummary, String> {
    let t = json_evidence(&plan.predecessor_terminal)?;
    let v = json_evidence(&plan.predecessor_verification)?;
    let d = bound(PREDECESSOR_DRAIN, PREDECESSOR_DRAIN_SHA)?;
    let overlap = bound(PREDECESSOR_OVERLAP, PREDECESSOR_OVERLAP_SHA)?;
    require(
        closed_terminal(&t, PREDECESSOR, PREDECESSOR_LAUNCH_SHA)
            && predecessor_verification_matches(plan, &t, &v)
            && predecessor_evidence_matches(&t, &v, &d, &overlap),
        "retained 231 predecessor must have closed, verified full PoH and passed strict overlap",
    )?;
    let bootstrap = bound(BOOTSTRAP_TERMINAL, BOOTSTRAP_TERMINAL_SHA)?;
    let verified = bound(BOOTSTRAP_VERIFICATION, BOOTSTRAP_VERIFICATION_SHA)?;
    require(
        closed_terminal(&bootstrap, BOOTSTRAP_INVOCATION, BOOTSTRAP_LAUNCH_SHA)
            && verified["schema"]
                == "foundation-epoch231-99919374-retained-repair-private-verification-completion-v1"
            && verified["epoch"] == EPOCH
            && verified["producer_invocation"] == BOOTSTRAP_INVOCATION
            && verified["terminal"]["sha256"] == BOOTSTRAP_TERMINAL_SHA
            && verified["archive"] == bootstrap["private_output"]["archive"]
            && verified["manifest"]["path"] == bootstrap["private_output"]["manifest"]["path"]
            && verified["manifest"]["sha256"] == bootstrap["private_output"]["manifest"]["sha256"]
            && verified["positions"] == 45_884
            && verified["blocks"] == 42_500
            && verified["verified"] == true
            && verified["full_poh_verified"] == true
            && verified["publication_authorized"] == false,
        "retained 231 bootstrap must preserve its original full verification",
    )?;
    let checkpoint = bank(&bootstrap["private_output"]["terminal_checkpoint"])?;
    require(
        checkpoint.slot == BOOTSTRAP
            && checkpoint.slot_complete
            && checkpoint.accounts_hash == BOOTSTRAP_ACCOUNTS
            && checkpoint.last_blockhash == BOOTSTRAP_BLOCK,
        "retained 231 bootstrap Bank differs",
    )?;
    Ok(checkpoint)
}
fn full_checkpoint_matches(
    actual: &SegmentCheckpointSummary,
    expected: &Value,
) -> Result<bool, String> {
    Ok(*actual == bank(expected)?)
}

pub(crate) fn verify_retained_checkpoint(
    checkpoint: &historical_replay::HistoricalCheckpointSummary,
) -> Result<(), String> {
    let key = match checkpoint.slot {
        PRIOR_SEAM_SLOT => "prior_checkpoint",
        SEAM_SLOT => "checkpoint",
        _ => return Ok(()),
    };
    let source = bound(SOURCE, SOURCE_SHA)?;
    require(
        full_checkpoint_matches(&segment_checkpoint_summary(checkpoint), &source[key])?,
        "retained 231 replay disagrees with a full verified seam Bank or raw cursor",
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    fn plan() -> AdjacentPlan {
        let e = evidence("/sealed/input", &"1".repeat(64));
        AdjacentPlan {
            schema: "jetstreamer-private-epoch231-adjacent-plan-v1".into(),
            producer_unit: UNIT.into(),
            node_sha256: "2".repeat(64),
            admission: e.clone(),
            run_root: RUN_ROOT.into(),
            minimum_free_bytes: 1,
            predecessor_terminal: evidence(PREDECESSOR_TERMINAL, PREDECESSOR_TERMINAL_SHA),
            predecessor_verification: evidence(
                PREDECESSOR_VERIFICATION,
                PREDECESSOR_VERIFICATION_SHA,
            ),
            snapshot: e.clone(),
            worker: e.clone(),
            genesis: e.clone(),
            index_projection: e,
            hourly_source: evidence(SOURCE, SOURCE_SHA),
        }
    }
    #[test]
    fn retained_successor_plan_requires_build_bound_worker_and_source_pins() {
        // Exercise the same plan predicate as production. These constants come
        // from the explicit build environment; no test worker digest is invented.
        assert_ne!(sha(WORKER_SHA).unwrap(), [0; 32]);
        assert_ne!(sha(SOURCE_SHA).unwrap(), [0; 32]);
        let mut p = plan();
        p.snapshot = evidence(&format!("/sealed/{SNAPSHOT_NAME}"), SNAPSHOT_SHA);
        p.worker = evidence("/sealed/worker", WORKER_SHA);
        p.genesis = evidence("/sealed/genesis.tar.bz2", GENESIS);
        p.index_projection = evidence("/sealed/index-projection.json", INDEX_PROJECTION);
        let args = Invocation {
            destination: Path::new(RUN_ROOT).join("ledger"),
            plan: evidence("/sealed/plan.json", &"3".repeat(64)),
        };
        super::super::validate_plan(&p, &args).unwrap();
        for worker in [true, false] {
            let expected = if worker { WORKER_SHA } else { SOURCE_SHA };
            let mut foreign = expected.to_owned();
            foreign.replace_range(..1, if expected.starts_with('0') { "1" } else { "0" });
            for bad in [
                String::new(),
                "0".repeat(64),
                "not-a-digest".into(),
                foreign,
            ] {
                if worker {
                    p.worker.sha256 = bad;
                } else {
                    p.hourly_source.sha256 = bad;
                }
                assert!(
                    super::super::validate_plan(&p, &args).is_err(),
                    "{} pin was not bound",
                    if worker { "worker" } else { "source" }
                );
                if worker {
                    p.worker.sha256 = expected.into();
                } else {
                    p.hourly_source.sha256 = expected.into();
                }
                super::super::validate_plan(&p, &args).unwrap();
            }
        }
    }

    #[test]
    fn retained_successor_binds_predecessor_full_poh() {
        let mut p = plan();
        assert!(validate_paths(&p).is_ok());
        let t = json!({"private_output":{"archive":{"path":"/archive","sha256":"archive"},"manifest":{"path":"/manifest","sha256":"manifest"}}});
        let v = json!({"schema":"foundation-epoch231-99934488-retained-private-poh-completion-v1","epoch":EPOCH,"producer_invocation":PREDECESSOR,"terminal":p.predecessor_terminal,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"positions":15114,"blocks":13900,"verified":true,"full_poh_verified":true,"publication_authorized":false});
        assert!(predecessor_verification_matches(&p, &t, &v));
        for (k, bad) in [
            ("full_poh_verified", json!(false)),
            ("positions", json!(15113)),
            ("blocks", json!(13899)),
            ("producer_invocation", json!("foreign")),
            (
                "terminal",
                json!({"path":"/foreign","sha256":PREDECESSOR_TERMINAL_SHA}),
            ),
            ("manifest", json!({"path":"/foreign","sha256":"manifest"})),
        ] {
            let mut v = v.clone();
            v[k] = bad;
            assert!(!predecessor_verification_matches(&p, &t, &v));
        }
        p.predecessor_terminal.path = "/foreign".into();
        assert!(validate_paths(&p).is_err());
    }
    #[test]
    fn retained_successor_requires_all_four_checkpoints() {
        let expectations = checkpoint_expectations().unwrap();
        assert_eq!(
            expectations.keys().copied().collect::<Vec<_>>(),
            [BOOTSTRAP, PRIOR_SEAM_SLOT, SEAM_SLOT, END]
        );
        let verifier = SnapshotVerifier::new(expectations.clone(), None);
        for (slot, expectation) in expectations {
            assert!(verifier.finish().is_err());
            let BankHashExpectation::LegacyAccountsHash(hash) = expectation else {
                panic!("legacy hash expected")
            };
            verifier.verify_legacy_accounts_hash(slot, hash);
        }
        assert!(verifier.finish().is_ok());
    }
    fn seam_fixture() -> Value {
        json!({"slot":SEAM_SLOT,"accounts_hash":SEAM_ACCOUNTS,"last_blockhash":SEAM_BLOCK,
            "bank_hash":"GigqSR6xwsVwFZXYtyLAvS7CmFk8ufsY7o8ASXnA1jwF", "capitalization":505735621001915554u64,
            "transaction_count":31431018617u64,"tick_height":6395807296u64,"slot_complete":true,
            "write_count":1972,"next_write_version":118327765463u64})
    }
    #[test]
    fn retained_successor_rejects_each_full_bank_drift() {
        let expected = seam_fixture();
        let actual = bank(&expected).unwrap();
        assert!(full_checkpoint_matches(&actual, &expected).unwrap());
        for (key, invalid) in [
            ("slot", json!(SEAM_SLOT + 1)),
            ("accounts_hash", json!(PRIOR_SEAM_ACCOUNTS)),
            ("last_blockhash", json!(PRIOR_SEAM_BLOCK)),
            (
                "bank_hash",
                json!("AccUCgCXt6kpWwpGbAQcNhEgGDwZ7Rkiy68bzuucXxTN"),
            ),
            ("capitalization", json!(1)),
            ("transaction_count", json!(1)),
            ("tick_height", json!(1)),
            ("slot_complete", json!(false)),
            ("write_count", json!(1)),
            ("next_write_version", json!(1)),
        ] {
            let mut changed = expected.clone();
            changed[key] = invalid;
            assert!(
                !full_checkpoint_matches(&actual, &changed).unwrap(),
                "{key}"
            );
            changed.as_object_mut().unwrap().remove(key);
            assert!(
                full_checkpoint_matches(&actual, &changed).is_err(),
                "missing {key}"
            );
        }
    }
    #[test]
    fn retained_successor_rejects_wrong_source_scope() {
        let mut prior = seam_fixture();
        prior["slot"] = json!(PRIOR_SEAM_SLOT);
        prior["accounts_hash"] = json!(PRIOR_SEAM_ACCOUNTS);
        prior["last_blockhash"] = json!(PRIOR_SEAM_BLOCK);
        let source = json!({"schema":"foundation-epoch231-99941839-retained-source-candidate-v1","epoch":EPOCH,
            "retained_bootstrap_slot":BOOTSTRAP,"first_slot":BOOTSTRAP+1,"last_slot":END,"positions":22465,
            "extension_first_slot":SEAM_SLOT+1,"extension_positions":7351,"extension_blocks":6800,"total_recorded_blocks":20700,
            "checkpoint":seam_fixture(),"prior_checkpoint":prior,
            "blocks":{"first_child":{"parentSlot":SEAM_SLOT,"previousBlockhash":SEAM_BLOCK},"terminal":{"blockhash":END_BLOCK}},
            "expected_end_accounts_hash":END_ACCOUNTS,"cached_endpoints":{"terminal":{"generation":"1633715480659616"}},
            "replay_admitted":false,"publication_authorized":false});
        assert!(source_contract(&source).is_ok());
        for (key, invalid) in [
            ("retained_bootstrap_slot", json!(SEAM_SLOT)),
            ("first_slot", json!(SEAM_SLOT + 1)),
            ("last_slot", json!(END + 1)),
            ("positions", json!(7351)),
            ("extension_first_slot", json!(PRIOR_SEAM_SLOT + 1)),
            ("extension_blocks", json!(6801)),
            ("total_recorded_blocks", json!(20600)),
            ("replay_admitted", json!(true)),
            ("publication_authorized", json!(true)),
            ("expected_end_accounts_hash", json!(SEAM_ACCOUNTS)),
        ] {
            let mut changed = source.clone();
            changed[key] = invalid;
            assert!(source_contract(&changed).is_err(), "{key}");
        }
        let mut changed = source.clone();
        changed["prior_checkpoint"] = source["checkpoint"].clone();
        assert!(source_contract(&changed).is_err());
        let mut changed = source.clone();
        changed["cached_endpoints"]["terminal"]["generation"] = json!("1633715440129852");
        assert!(source_contract(&changed).is_err());
    }
    #[test]
    fn retained_successor_rejects_unclosed_predecessor() {
        let t = json!({"schema":"foundation-epoch231-hourly-terminal-v1","epoch":EPOCH,"invocation_id":PREDECESSOR,
            "launch":{"sha256":PREDECESSOR_LAUNCH_SHA},"failure":null,"producer":{"ExecMainStatus":"0","MainPID":"0","ControlGroup":""},
            "guard_drained":true,"timer":{"ActiveState":"inactive"},"publication_authorized":false});
        assert!(closed_terminal(&t, PREDECESSOR, PREDECESSOR_LAUNCH_SHA));
        for (key, invalid) in [
            ("invocation_id", json!(BOOTSTRAP_INVOCATION)),
            ("failure", json!("failed")),
            ("guard_drained", json!(false)),
            ("publication_authorized", json!(true)),
        ] {
            let mut changed = t.clone();
            changed[key] = invalid;
            assert!(!closed_terminal(
                &changed,
                PREDECESSOR,
                PREDECESSOR_LAUNCH_SHA
            ));
        }
        for (key, invalid) in [
            ("ExecMainStatus", "1"),
            ("MainPID", "19"),
            ("ControlGroup", "/live"),
        ] {
            let mut changed = t.clone();
            changed["producer"][key] = json!(invalid);
            assert!(!closed_terminal(
                &changed,
                PREDECESSOR,
                PREDECESSOR_LAUNCH_SHA
            ));
        }
        let mut changed = t.clone();
        changed["timer"]["ActiveState"] = json!("active");
        assert!(!closed_terminal(
            &changed,
            PREDECESSOR,
            PREDECESSOR_LAUNCH_SHA
        ));
    }

    #[test]
    fn retained_successor_rejects_foreign_verifier_drain_and_overlap() {
        let t = json!({"private_output":{"archive":{"path":"/archive","sha256":"archive"}}});
        let v = json!({"terminal":evidence(PREDECESSOR_TERMINAL,PREDECESSOR_TERMINAL_SHA),"verifier_invocation":"403ecf6dcd3c497aaec61918a9dba8ac"});
        let d = json!({"completion":evidence(PREDECESSOR_VERIFICATION,PREDECESSOR_VERIFICATION_SHA),"pid1_success_cursor":"s=actual","publication_authorized":false});
        let overlap = json!({"schema":"foundation-epoch231-99934488-private-overlap-v1","epoch":EPOCH,
            "successor":v["terminal"],"successor_verification":d["completion"],"successor_invocation":PREDECESSOR,
            "successor_archive":t["private_output"]["archive"],"first":BOOTSTRAP+1,"last":PRIOR_SEAM_SLOT,"positions":7363,
            "terminal_overlap_blockhash":PRIOR_SEAM_BLOCK,"normalized_sha256":"1".repeat(64),"publication_authorized":false});
        assert!(predecessor_evidence_matches(&t, &v, &d, &overlap));
        for bad in [
            Value::Null,
            json!(""),
            json!("bad"),
            json!("403ECF6DCD3C497AAEC61918A9DBA8AC"),
        ] {
            let mut changed = v.clone();
            changed["verifier_invocation"] = bad;
            assert!(!predecessor_evidence_matches(&t, &changed, &d, &overlap));
        }
        for (key, bad) in [
            (
                "completion",
                json!({"path":"/foreign","sha256":PREDECESSOR_VERIFICATION_SHA}),
            ),
            ("pid1_success_cursor", json!("")),
            ("publication_authorized", json!(true)),
        ] {
            let mut changed = d.clone();
            changed[key] = bad;
            assert!(!predecessor_evidence_matches(&t, &v, &changed, &overlap));
        }
        for (key, bad) in [
            ("successor_invocation", json!(BOOTSTRAP_INVOCATION)),
            ("first", json!(BOOTSTRAP + 2)),
            ("last", json!(SEAM_SLOT)),
            ("positions", json!(15114)),
            ("publication_authorized", json!(true)),
            ("normalized_sha256", json!("")),
        ] {
            let mut changed = overlap.clone();
            changed[key] = bad;
            assert!(!predecessor_evidence_matches(&t, &v, &d, &changed));
        }
    }

    #[test]
    #[ignore = "requires the exact retained Foundation metadata and newly sealed source"]
    fn retained_successor_actual_source_and_predecessor_match() {
        let p = plan();
        validate_paths(&p).unwrap();
        validate_source(&bound(SOURCE, SOURCE_SHA).unwrap()).unwrap();
        let bootstrap = predecessor_checkpoint(&p).unwrap();
        assert_eq!(bootstrap.slot, BOOTSTRAP);
        assert_eq!(bootstrap.next_write_version, 118_257_888_307);
    }
}
