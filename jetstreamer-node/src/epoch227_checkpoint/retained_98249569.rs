//! Exact retained cold checkpoint lineage; raw write versions are never normalized.
use super::*;
use crate::checkpoint_continuation::{require, sha};
use jetstreamer_node::segment_manifest::{HistoricalSegmentManifest, SegmentCheckpointSummary};
use std::collections::BTreeMap;

fn checkpoints() -> Result<BTreeMap<u64, SegmentCheckpointSummary>, String> {
    let rows: BTreeMap<u64, SegmentCheckpointSummary> =
        serde_json::from_str(include_str!("retained_98249569-checkpoints.json"))
            .map_err(|error| error.to_string())?;
    require(
        rows.keys().copied().collect::<Vec<_>>()
            == [98_217_355, 98_225_281, 98_233_224, 98_241_655]
            && rows
                .iter()
                .all(|(slot, row)| *slot == row.slot && row.slot_complete),
        "retained 98249569 requires all four observed cold checkpoints",
    )?;
    Ok(rows)
}

pub(super) fn verify_summary(
    expected_slot: u64,
    actual: &SegmentCheckpointSummary,
) -> Result<(), String> {
    let rows = checkpoints()?;
    let expected = rows
        .get(&expected_slot)
        .ok_or("unknown retained checkpoint slot")?;
    require(
        actual == expected,
        "retained 98249569 checkpoint differs in a Bank, account, or raw cursor field",
    )
}

pub(super) fn verify_prior_checkpoint(actual: &HistoricalCheckpoint) -> Result<(), String> {
    if checkpoints()?.contains_key(&actual.slot) {
        let summary = crate::segment_checkpoint_summary(
            &crate::historical_replay::HistoricalCheckpointSummary::try_from(actual)?,
        );
        verify_summary(actual.slot, &summary)?;
    }
    Ok(())
}

pub(super) fn validate_predecessor(manifest: &HistoricalSegmentManifest) -> Result<(), String> {
    manifest.validate().map_err(|error| error.to_string())?;
    let expected = checkpoints()?;
    require(
        manifest.epoch == 227
            && manifest.output_slot_start == 98_217_356
            && manifest.output_slot_count == 24_300
            && manifest.worker_executable_sha256
                == sha("10171d2d251fe26bd5fe3cff8379578ed83cde8d56a4692d75abe0fd0972d7a4")?
            && manifest.archive_sha256
                == sha("d04ad8697da95f00ed928f72ee185d807e5414806b78c6beccd019577c2db831")?
            && manifest.bootstrap == expected[&98_217_355]
            && manifest.terminal == expected[&98_241_655]
            && manifest.emitted_raw_write_versions == (112_109_474_228..112_184_207_586),
        "retained 98249569 predecessor must preserve the complete raw 24300-position segment",
    )
}

#[cfg(all(test, feature = "epoch227-v1-6-25-retained-98249569"))]
mod tests {
    use super::*;

    #[test]
    fn retained_98249569_keeps_bootstrap_five_names_and_all_previous_checkpoints() {
        assert_eq!(
            (BOOTSTRAP, FIRST_ARCHIVE_SLOT, OVERLAP_SLOT, END),
            (98_217_355, 98_217_356, 98_241_655, 98_249_569)
        );
        assert_eq!(END - BOOTSTRAP, 32_214);
        assert_eq!(
            ROOT,
            "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1"
        );
        assert_eq!(CAPABILITY_ARG, "--epoch227-98249569-retained-capability");
        let names = checkpoint_content();
        assert_eq!(
            names,
            include_str!(
                "../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained_source/checkpoint-names.txt"
            )
        );
        assert_eq!(names.lines().count(), 5);
        for slot in [98_225_281, 98_233_224, 98_241_655, 98_249_569] {
            assert!(expected_checkpoint(slot).is_some());
        }
        let args = arguments();
        validate_arguments(&args).unwrap();
        for (index, value) in [
            (1, "/tmp/foreign-root"),
            (3, "--qualification-end-slot=98241655"),
            (4, "--snapshot-archive=/tmp/foreign-snapshot"),
            (5, "--epoch-hashes=/tmp/foreign-checkpoints"),
        ] {
            let mut changed = args.clone();
            changed[index] = value.into();
            assert!(validate_arguments(&changed).is_err());
        }
        assert!(verify_worker([0; 32]).is_err());
        let actual =
            sha(EXPECTED_WORKER.expect("qualified parent must bind the actual accepted worker"))
                .unwrap();
        assert_ne!(actual, [0; 32]);
        verify_worker(actual).unwrap();
        let mut foreign = actual;
        foreign[0] ^= 1;
        assert!(verify_worker(foreign).is_err());
    }

    #[test]
    fn retained_98249569_rejects_every_prior_field_and_raw_cursor_mutation() {
        for expected in checkpoints().unwrap().values() {
            verify_summary(expected.slot, expected).unwrap();
            for field in [
                "slot",
                "bank_hash",
                "accounts_hash",
                "last_blockhash",
                "capitalization",
                "transaction_count",
                "tick_height",
                "slot_complete",
                "write_count",
                "next_write_version",
            ] {
                let mut value = serde_json::to_value(expected).unwrap();
                value[field] = match field {
                    "bank_hash" | "accounts_hash" | "last_blockhash" => {
                        serde_json::json!("11111111111111111111111111111111")
                    }
                    "slot_complete" => serde_json::json!(false),
                    _ => serde_json::json!(value[field].as_u64().unwrap() + 1),
                };
                let changed: SegmentCheckpointSummary = serde_json::from_value(value).unwrap();
                assert!(
                    verify_summary(expected.slot, &changed).is_err(),
                    "accepted field {field} at {}",
                    expected.slot
                );
            }
        }
        let mut warm = checkpoints().unwrap()[&98_217_355].clone();
        warm.next_write_version = 112_106_315_547;
        warm.write_count = 648;
        assert!(verify_summary(98_217_355, &warm).is_err());
    }

    #[test]
    fn retained_98249569_rejects_predecessor_shortening_and_foreign_identity() {
        let good: HistoricalSegmentManifest =
            serde_json::from_str(include_str!("retained_98249569-predecessor.json")).unwrap();
        validate_predecessor(&good).unwrap();
        for field in ["epoch", "output_slot_start", "output_slot_count"] {
            let mut value = serde_json::to_value(&good).unwrap();
            value[field] = serde_json::json!(value[field].as_u64().unwrap() + 1);
            assert!(validate_predecessor(&serde_json::from_value(value).unwrap()).is_err());
        }
        let mut changed = good.clone();
        changed.worker_executable_sha256[0] ^= 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = good.clone();
        changed.archive_sha256[0] ^= 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = good.clone();
        changed.bootstrap.next_write_version -= 3_158_681;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = good.clone();
        changed.terminal.next_write_version += 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = good.clone();
        changed.terminal.slot -= 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = good.clone();
        changed.emitted_raw_write_versions.start += 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = good.clone();
        changed.emitted_raw_write_versions.end += 1;
        assert!(validate_predecessor(&changed).is_err());
    }
}
