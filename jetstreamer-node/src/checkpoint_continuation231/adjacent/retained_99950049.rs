//! Extend the held 99,919,374 snapshot through 99,950,049 without changing the prior route.
use super::*;

pub(super) const BOOTSTRAP: u64 = 99_919_374;
pub(super) const END: u64 = 99_950_049;
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1";
pub(super) const UNIT: &str =
    "horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service";
pub(super) const PREDECESSOR: &str = "cc1a437b05264bc69f133e5add316fd5";
pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
    "c5b21939f53c4f67553cd526cbb2f6fe8c9ecf697ca832684d5a10c31a1fa793";
pub(super) const PREDECESSOR_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1/terminal.json";
const PREDECESSOR_TERMINAL_SHA: &str =
    "ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d";
pub(super) const PREDECESSOR_VERIFICATION: &str = "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/root-accepted-composite.json";
const PREDECESSOR_VERIFICATION_SHA: &str =
    "bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d";
pub(super) const FULL_POH: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1/poh-completion.json";
const FULL_POH_SHA: &str = "35dcacf99bdbb22e78714cfee34c2b1e538fb4163458a03769719f264b7e2b48";
pub(super) const STRICT_OVERLAP: &str =
    "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/strict-overlap.json";
const STRICT_OVERLAP_SHA: &str = "65070f7afde17095322913844b613380fac1ea3a99945507553f50d5fc9c7a69";
pub(super) const COMPLETION: &str =
    "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/completion.json";
const COMPLETION_SHA: &str = "5c26efae45c6fbd3ac887cc22bc87b114bd14be7c1a88477761969e87ed05a79";
pub(super) const RECOVERY_DRAIN: &str =
    "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/verified-drain.json";
const RECOVERY_DRAIN_SHA: &str = "45dcd5fe7587930b73518246caa193b69299c721430ba9241b4e8c415021318b";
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
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon231-99919374-direct-bootstrap-intake-v1/custody.json";
const CUSTODY_SHA: &str = "5377a6282896fcfc902106565769136f2ecebb166b050eef6365987c67a84b69";
pub(super) const SNAPSHOT_SHA: &str =
    "4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1";
pub(super) const SNAPSHOT_BYTES: u64 = 10_205_180_990;
pub(super) const SNAPSHOT_NAME: &str =
    "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99950049-retained-static-dec12-v1/source.json";
pub(super) const SOURCE_SHA: &str = match option_env!("JETSTREAMER_EPOCH231_99950049_SOURCE_SHA256")
{
    Some(v) => v,
    None => "",
};
pub(super) const WORKER_SHA: &str = match option_env!("JETSTREAMER_EPOCH231_99950049_WORKER_SHA256")
{
    Some(v) => v,
    None => "",
};
pub(super) const BOOTSTRAP_ACCOUNTS: &str = "HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD";
pub(super) const BOOTSTRAP_BLOCK: &str = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV";
pub(super) const EARLIEST_SEAM_SLOT: u64 = 99_926_737;
pub(super) const EARLIEST_SEAM_ACCOUNTS: &str = "BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU";
const EARLIEST_SEAM_BLOCK: &str = "ERCm6KXb48nEebJTAK2X7b1M9sG5tZ2pYpfSCXZ9CRqu";
pub(super) const PRIOR_SEAM_SLOT: u64 = 99_934_488;
pub(super) const PRIOR_SEAM_ACCOUNTS: &str = "GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT";
const PRIOR_SEAM_BLOCK: &str = "4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV";
pub(super) const SEAM_ACCOUNTS: &str = "6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi";
pub(super) const SEAM_BLOCK: &str = "HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf";

pub(super) const SEAM_SLOT: u64 = 99_941_839;
pub(super) const END_ACCOUNTS: &str = "DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz";
pub(super) const END_BLOCK: &str = "Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF";
const SOURCE_CANDIDATE_SHA: &str =
    "4e8ba6d9002d41bfbada5395b140bff1901d339cf40007778f2b9c3a5dc5b77c";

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

fn source_matches(s: &Value) -> bool {
    let o = &s["strict_overlap"];
    s["schema"] == "foundation-231-99950049-retained-source-candidate-v1"
        && s["bootstrap_slot"] == BOOTSTRAP
        && s["first_slot"] == BOOTSTRAP + 1
        && s["epoch"] == EPOCH
        && s["last_slot"] == END
        && s["positions"] == 30_675
        && s["blocks"] == 28_000
        && s["skips"] == 2_675
        && s["new_segment"]
            == json!({"first":SEAM_SLOT+1,"last":END,"positions":8210,"blocks":7300,"skips":910})
        && o["positions"] == 22_465
        && o["blocks"] == 20_700
        && o["skips"] == 1_765
        && o["all_record_fields_required"] == true
        && o["all_ten_checkpoint_fields_required"] == true
        && o["cursor_normalization_authorized"] == false
        && o["raw_write_start"] == 118_278_697_028_u64
        && o["raw_write_end_exclusive"] == 118_351_150_055_u64
        && s["predecessor_composite"]
            == json!(evidence(
                PREDECESSOR_VERIFICATION,
                PREDECESSOR_VERIFICATION_SHA
            ))
        && s["target_snapshot"]["row"]["metadata"]["generation"] == "1633715441455710"
        && s["target_snapshot"]["row"]["metadata"]["size"] == "10286397692"
        && s["target_snapshot"]["row"]["metadata"]["name"]
            == format!("99791404/hourly/snapshot-{END}-{END_ACCOUNTS}.tar.zst")
        && s["runtime_binary_reuse_permitted"] == false
        && s["publication_authorized"] == false
        && s["replay_admitted"] == false
}

fn checkpoint_at(source: &Value, slot: u64) -> Result<SegmentCheckpointSummary, String> {
    let overlap = &source["strict_overlap"];
    let (value, accounts, block) = match slot {
        EARLIEST_SEAM_SLOT => (
            &overlap["intermediate_checkpoints"][0],
            EARLIEST_SEAM_ACCOUNTS,
            EARLIEST_SEAM_BLOCK,
        ),
        PRIOR_SEAM_SLOT => (
            &overlap["intermediate_checkpoints"][1],
            PRIOR_SEAM_ACCOUNTS,
            PRIOR_SEAM_BLOCK,
        ),
        SEAM_SLOT => (&overlap["checkpoint"], SEAM_ACCOUNTS, SEAM_BLOCK),
        _ => return Err(format!("epoch 231 has no retained checkpoint at {slot}")),
    };
    let checkpoint = bank(value)?;
    require(
        checkpoint.slot == slot
            && checkpoint.slot_complete
            && checkpoint.accounts_hash == accounts
            && checkpoint.last_blockhash == block,
        "retained epoch 231 checkpoint scope differs",
    )?;
    Ok(checkpoint)
}

pub(super) fn validate_source(s: &Value) -> Result<(), String> {
    require(
        SOURCE_SHA == SOURCE_CANDIDATE_SHA && source_matches(s),
        "retained epoch 231 needs the exact source-qualified 99950049 interval",
    )?;
    let t = bound(PREDECESSOR_TERMINAL, PREDECESSOR_TERMINAL_SHA)?;
    let output = &t["private_output"];
    for (slot, expected) in [
        (
            EARLIEST_SEAM_SLOT,
            &output["intermediate_checkpoints"][0]["checkpoint"],
        ),
        (
            PRIOR_SEAM_SLOT,
            &output["intermediate_checkpoints"][1]["checkpoint"],
        ),
        (SEAM_SLOT, &output["terminal_checkpoint"]),
    ] {
        require(
            checkpoint_at(s, slot)? == bank(expected)?,
            "retained full Bank or raw cursor differs from predecessor terminal",
        )?;
    }
    let custody = bound(CUSTODY, CUSTODY_SHA)?;
    require(
        custody["input"]["sha256"] == SNAPSHOT_SHA && custody["input"]["bytes"] == SNAPSHOT_BYTES,
        "retained bootstrap custody differs",
    )
}

fn verified_predecessor(t: &Value, c: &Value, f: &Value, d: &Value, o: &Value) -> bool {
    let poh = json!(evidence(FULL_POH, FULL_POH_SHA));
    let terminal = json!(evidence(PREDECESSOR_TERMINAL, PREDECESSOR_TERMINAL_SHA));
    closed_terminal(t, PREDECESSOR, PREDECESSOR_LAUNCH_SHA)
        && t["state"] == "checkpoint-verified"
        && t["producer_drained"] == true
        && t["last_slot"] == SEAM_SLOT
        && t["recorded_positions"] == 22_465
        && c["schema"] == "foundation-epoch231-99941839-recovery-acceptance-v1"
        && c["original_unit_succeeded"] == false
        && c["full_poh_verified"] == true
        && c["strict_overlap_verified"] == true
        && c["positions"] == 22_465
        && c["overlap_positions"] == 15_114
        && c["full_poh"] == poh
        && c["strict_overlap"] == json!(evidence(STRICT_OVERLAP, STRICT_OVERLAP_SHA))
        && c["full_poh_invocation"] == "8867878fe7054c25a4333cb124f66790"
        && c["overlap_invocation"] == "c63fdb7280dc44aeac8f842d80ba2a45"
        && c["recovery_drain"] == json!(evidence(RECOVERY_DRAIN, RECOVERY_DRAIN_SHA))
        && c["completion"] == json!(evidence(COMPLETION, COMPLETION_SHA))
        && f["producer_invocation"] == PREDECESSOR
        && f["verifier_invocation"] == c["full_poh_invocation"]
        && f["terminal"] == terminal
        && f["archive"] == t["private_output"]["archive"]
        && f["manifest"] == t["private_output"]["manifest"]
        && f["positions"] == 22_465
        && f["blocks"] == 20_700
        && f["skipped_slots"] == 1_765
        && f["full_poh_verified"] == true
        && o["successor_full_poh"] == poh
        && o["successor_invocation"] == PREDECESSOR
        && o["successor"] == terminal
        && o["strict_overlap_accepted"] == true
        && o["positions"] == 15_114
        && o["last_slot"] == PRIOR_SEAM_SLOT
        && d["completion"] == c["completion"]
        && d["full_poh_invocation"] == c["full_poh_invocation"]
        && d["overlap_invocation"] == c["overlap_invocation"]
        && d["overlap_unit_succeeded"] == true
        && d["recovery_cgroup_gone"] == true
        && d["producer_closed"] == true
        && [t, c, f, d, o]
            .iter()
            .all(|v| v["publication_authorized"] == false)
}

pub(super) fn predecessor_checkpoint(
    plan: &AdjacentPlan,
) -> Result<SegmentCheckpointSummary, String> {
    let t = json_evidence(&plan.predecessor_terminal)?;
    let c = json_evidence(&plan.predecessor_verification)?;
    let f = bound(FULL_POH, FULL_POH_SHA)?;
    let d = bound(RECOVERY_DRAIN, RECOVERY_DRAIN_SHA)?;
    let o = bound(STRICT_OVERLAP, STRICT_OVERLAP_SHA)?;
    require(
        verified_predecessor(&t, &c, &f, &d, &o),
        "epoch 231 predecessor requires genuine full PoH and recovered strict overlap",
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

pub(crate) fn verify_retained_checkpoint(
    checkpoint: &historical_replay::HistoricalCheckpointSummary,
) -> Result<(), String> {
    if !matches!(
        checkpoint.slot,
        EARLIEST_SEAM_SLOT | PRIOR_SEAM_SLOT | SEAM_SLOT
    ) {
        return Ok(());
    }
    let source = bound(SOURCE, SOURCE_SHA)?;
    require(
        segment_checkpoint_summary(checkpoint) == checkpoint_at(&source, checkpoint.slot)?,
        "epoch 231 replay differs from a retained full checkpoint or raw write cursor",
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
    fn retained_requires_all_five_checkpoints() {
        let expectations = checkpoint_expectations().unwrap();
        assert_eq!(
            expectations.keys().copied().collect::<Vec<_>>(),
            [
                BOOTSTRAP,
                EARLIEST_SEAM_SLOT,
                PRIOR_SEAM_SLOT,
                SEAM_SLOT,
                END
            ]
        );
        let verifier = SnapshotVerifier::new(expectations.clone(), None);
        for (slot, expected) in expectations {
            assert!(verifier.finish().is_err());
            let BankHashExpectation::LegacyAccountsHash(hash) = expected else {
                panic!("legacy hash required")
            };
            verifier.verify_legacy_accounts_hash(slot, hash);
        }
        assert!(verifier.finish().is_ok());
    }

    #[test]
    #[ignore = "requires the genuine retained receipts and sealed endpoint source"]
    fn actual_source_checkpoints_and_recovered_predecessor() {
        let p = plan();
        validate_paths(&p).unwrap();
        let s = bound(SOURCE, SOURCE_SHA).unwrap();
        validate_source(&s).unwrap();
        assert_eq!(
            predecessor_checkpoint(&p).unwrap().next_write_version,
            118_257_888_307
        );
        for slot in [EARLIEST_SEAM_SLOT, PRIOR_SEAM_SLOT, SEAM_SLOT] {
            let mut bad = s.clone();
            let key = match slot {
                EARLIEST_SEAM_SLOT => {
                    "/strict_overlap/intermediate_checkpoints/0/next_write_version"
                }
                PRIOR_SEAM_SLOT => "/strict_overlap/intermediate_checkpoints/1/next_write_version",
                _ => "/strict_overlap/checkpoint/next_write_version",
            };
            *bad.pointer_mut(key).unwrap() = json!(0);
            assert!(validate_source(&bad).is_err());
        }
        let mut bad = s.clone();
        bad["strict_overlap"]["cursor_normalization_authorized"] = json!(true);
        assert!(!source_matches(&bad));
    }
}
