//! Replay the verified 99,926,737 seam from the held 99,919,374 snapshot.
use super::*;

pub(super) const BOOTSTRAP: u64 = 99_919_374;
pub(super) const END: u64 = 99_934_488;
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1";
pub(super) const UNIT: &str =
    "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service";
pub(super) const PREDECESSOR: &str = "292231cee15b4717bca3ec454a86d909";
pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
    "39bccf5bfc2a5342aff59d58c0ad486f4cf16095dc10e14d64319044a913df08";
pub(super) const PREDECESSOR_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon231-99926737-direct-static-v1/predecessor-terminal.json";
const PREDECESSOR_TERMINAL_SHA: &str =
    "ba529c1e8601c121d296f83bf9b953d77c2b0b05b5037c6653ab093056840792";
const PREDECESSOR_VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon231-99926737-direct-static-v1/predecessor-verification.json";
const PREDECESSOR_VERIFICATION_SHA: &str =
    "90c5f7e238cdd17e33f6475007046554752db324fed5df77f4ecced36118deb3";
pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_verification";

pub(super) const SNAPSHOT_SHA: &str =
    "4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1";
pub(super) const SNAPSHOT_BYTES: u64 = 10_205_180_990;
pub(super) const SNAPSHOT_NAME: &str =
    "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst";
const SOURCE: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-static-v1/source.json";
pub(super) const SOURCE_SHA: &str =
    "1b5f4087c090532c94b4d789566cebc93e15ad5bcf55c3b3b50ad8456328a9d3";
pub(super) const WORKER_SHA: &str = match option_env!("JETSTREAMER_EPOCH231_99934488_WORKER_SHA256")
{
    Some(digest) => digest,
    None => "",
};

pub(super) const BOOTSTRAP_ACCOUNTS: &str = "HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD";
pub(super) const BOOTSTRAP_BLOCK: &str = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV";
pub(super) const SEAM_SLOT: u64 = 99_926_737;
pub(super) const SEAM_ACCOUNTS: &str = "BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU";
const SEAM_BLOCK: &str = "ERCm6KXb48nEebJTAK2X7b1M9sG5tZ2pYpfSCXZ9CRqu";
pub(super) const END_ACCOUNTS: &str = "GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT";
pub(super) const END_BLOCK: &str = "4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV";

pub(super) fn validate_paths(plan: &AdjacentPlan) -> Result<(), String> {
    require(
        plan.hourly_source.path == Path::new(SOURCE)
            && plan.predecessor_terminal.sha256 == PREDECESSOR_TERMINAL_SHA
            && plan.predecessor_verification.path == Path::new(PREDECESSOR_VERIFICATION)
            && plan.predecessor_verification.sha256 == PREDECESSOR_VERIFICATION_SHA,
        "epoch 231 retained replay requires the exact sealed source and bootstrap receipts",
    )
}

pub(super) fn predecessor_verification_matches(
    _: &AdjacentPlan,
    terminal: &Value,
    verification: &Value,
) -> bool {
    verification["schema"]
        == "foundation-epoch231-99919374-retained-repair-private-verification-completion-v1"
        && verification["epoch"] == EPOCH
        && verification["producer_invocation"] == PREDECESSOR
        && verification["terminal"]["sha256"] == PREDECESSOR_TERMINAL_SHA
        && verification["archive"] == terminal["private_output"]["archive"]
        && verification["manifest"]["path"] == terminal["private_output"]["manifest"]["path"]
        && verification["manifest"]["sha256"] == terminal["private_output"]["manifest"]["sha256"]
        && verification["positions"] == 45_884
        && verification["blocks"] == 42_500
        && verification["verified"] == true
        && verification["full_poh_verified"] == true
        && verification["publication_authorized"] == false
}

fn seam_bank(source: &Value) -> Result<SegmentCheckpointSummary, String> {
    serde_json::from_value(source["checkpoint"].clone()).map_err(|error| error.to_string())
}

pub(super) fn validate_source(source: &Value) -> Result<(), String> {
    let checkpoint = seam_bank(source)?;
    require(
        source["schema"] == "foundation-epoch231-99934488-retained-source-candidate-v1"
            && source["epoch"] == EPOCH
            && source["retained_bootstrap_slot"] == BOOTSTRAP
            && source["first_slot"] == BOOTSTRAP + 1
            && source["last_slot"] == END
            && source["positions"] == END - BOOTSTRAP
            && source["extension_first_slot"] == SEAM_SLOT + 1
            && source["extension_positions"] == END - SEAM_SLOT
            && source["extension_blocks"] == 7_200
            && source["total_recorded_blocks"] == 13_900
            && checkpoint.slot == SEAM_SLOT
            && checkpoint.slot_complete
            && checkpoint.accounts_hash == SEAM_ACCOUNTS
            && checkpoint.last_blockhash == SEAM_BLOCK
            && source["blocks"]["first_child"]["parentSlot"] == SEAM_SLOT
            && source["blocks"]["first_child"]["previousBlockhash"] == SEAM_BLOCK
            && source["blocks"]["terminal"]["blockhash"] == END_BLOCK
            && source["expected_end_accounts_hash"] == END_ACCOUNTS
            && source["cached_endpoints"]["terminal"]["generation"] == "1633715440129852"
            && source["replay_admitted"] == false
            && source["publication_authorized"] == false,
        "epoch 231 retained source differs from the pinned seam or next checkpoint",
    )
}

pub(crate) fn verify_retained_checkpoint(
    checkpoint: &historical_replay::HistoricalCheckpointSummary,
) -> Result<(), String> {
    if checkpoint.slot != SEAM_SLOT {
        return Ok(());
    }
    let source = json_evidence(&Evidence {
        path: PathBuf::from(SOURCE),
        sha256: SOURCE_SHA.to_owned(),
    })?;
    require(
        segment_checkpoint_summary(checkpoint) == seam_bank(&source)?,
        "epoch 231 retained replay disagrees with the full 99,926,737 seam Bank",
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_route_binds_full_predecessor_verification() {
        let evidence = Evidence {
            path: PathBuf::from("/sealed/input"),
            sha256: "1".repeat(64),
        };
        let mut plan = AdjacentPlan {
            schema: "jetstreamer-private-epoch231-adjacent-plan-v1".into(),
            producer_unit: UNIT.into(),
            node_sha256: "2".repeat(64),
            admission: evidence.clone(),
            run_root: PathBuf::from(RUN_ROOT),
            minimum_free_bytes: 1,
            predecessor_terminal: Evidence {
                path: PathBuf::from(PREDECESSOR_TERMINAL),
                sha256: PREDECESSOR_TERMINAL_SHA.into(),
            },
            predecessor_verification: Evidence {
                path: PathBuf::from(PREDECESSOR_VERIFICATION),
                sha256: PREDECESSOR_VERIFICATION_SHA.into(),
            },
            snapshot: evidence.clone(),
            worker: evidence.clone(),
            genesis: evidence.clone(),
            index_projection: evidence,
            hourly_source: Evidence {
                path: PathBuf::from(SOURCE),
                sha256: SOURCE_SHA.into(),
            },
        };
        assert!(validate_paths(&plan).is_ok());
        let terminal = json!({"private_output": {
            "archive": {"path": "/archive", "sha256": "archive"},
            "manifest": {"path": "/manifest", "sha256": "manifest"}
        }});
        let verified = json!({
            "schema": "foundation-epoch231-99919374-retained-repair-private-verification-completion-v1",
            "epoch": EPOCH,
            "producer_invocation": PREDECESSOR,
            "terminal": plan.predecessor_terminal,
            "archive": terminal["private_output"]["archive"],
            "manifest": terminal["private_output"]["manifest"],
            "positions": 45_884,
            "blocks": 42_500,
            "verified": true,
            "full_poh_verified": true,
            "publication_authorized": false,
        });
        assert!(predecessor_verification_matches(&plan, &terminal, &verified));
        for (field, invalid) in [
            ("full_poh_verified", json!(false)),
            ("producer_invocation", json!("different invocation")),
            ("blocks", json!(42_499)),
            ("manifest", json!({"path": "/wrong", "sha256": "manifest"})),
        ] {
            let mut mismatch = verified.clone();
            mismatch[field] = invalid;
            assert!(!predecessor_verification_matches(&plan, &terminal, &mismatch));
        }
        plan.predecessor_verification.sha256 = "3".repeat(64);
        assert!(validate_paths(&plan).is_err());
    }

    #[test]
    fn retained_route_requires_bootstrap_seam_and_terminal() {
        let expectations = checkpoint_expectations().unwrap();
        assert_eq!(
            expectations.keys().copied().collect::<Vec<_>>(),
            [BOOTSTRAP, SEAM_SLOT, END]
        );
        let verifier = SnapshotVerifier::new(expectations.clone(), None);
        for (slot, expectation) in expectations {
            assert!(verifier.finish().is_err());
            let BankHashExpectation::LegacyAccountsHash(accounts) = expectation else {
                panic!("expected an accounts hash for slot {slot}");
            };
            verifier.verify_legacy_accounts_hash(slot, accounts);
        }
        assert!(verifier.finish().is_ok());
    }
}
