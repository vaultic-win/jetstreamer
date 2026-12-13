//! Bind each prefix Bank and its raw cursor to the verified epoch 227 segment.
use super::*;
use crate::checkpoint_continuation::{require, sha};
use jetstreamer_node::segment_manifest::{HistoricalSegmentManifest, SegmentCheckpointSummary};
use std::collections::BTreeMap;

// Generated only after native producer, full-verification and strict-overlap drains.
include!("retained_98265248_identity.rs");

const PREFIX_SLOTS: [u64; 6] = [
    98_217_355, 98_225_281, 98_233_224, 98_241_655, 98_249_569, 98_257_605,
];

fn prefix_checkpoints() -> Result<BTreeMap<u64, SegmentCheckpointSummary>, String> {
    let rows: BTreeMap<u64, SegmentCheckpointSummary> =
        serde_json::from_str(include_str!("retained_98265248-checkpoints.json"))
            .map_err(|error| error.to_string())?;
    require(
        rows.keys().copied().eq(PREFIX_SLOTS)
            && rows
                .iter()
                .all(|(slot, row)| row.slot == *slot && row.slot_complete),
        "epoch 227 requires all six observed retained checkpoints",
    )?;
    Ok(rows)
}

fn prefix_manifest() -> Result<HistoricalSegmentManifest, String> {
    let manifest: HistoricalSegmentManifest =
        serde_json::from_str(include_str!("retained_98265248-predecessor.json"))
            .map_err(|error| error.to_string())?;
    manifest.validate().map_err(|error| error.to_string())?;
    Ok(manifest)
}

pub(super) fn validate_predecessor(actual: &HistoricalSegmentManifest) -> Result<(), String> {
    let rows = prefix_checkpoints()?;
    require(
        actual == &prefix_manifest()?
            && actual.epoch == 227
            && actual.output_slot_start == FIRST_ARCHIVE_SLOT
            && actual.output_slot_count == OVERLAP_SLOT - BOOTSTRAP
            && actual.bootstrap == rows[&BOOTSTRAP]
            && actual.terminal == rows[&OVERLAP_SLOT]
            && actual.archive_sha256 == sha(ARCHIVE_SHA)?
            && actual.worker_executable_sha256
                == sha("141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81")?
            && actual.emitted_raw_write_versions
                == (actual.bootstrap.next_write_version..actual.terminal.next_write_version),
        "epoch 227 predecessor differs from the complete verified 40250-position segment",
    )
}

fn verify_summary(
    expected: &SegmentCheckpointSummary,
    actual: &SegmentCheckpointSummary,
) -> Result<(), String> {
    require(
        expected == actual,
        "epoch 227 retained Bank or raw cursor differs from the verified prefix",
    )
}

pub(super) fn verify_expected_checkpoint(checkpoint: &HistoricalCheckpoint) -> Result<(), String> {
    if PREFIX_SLOTS.contains(&checkpoint.slot) {
        let rows = prefix_checkpoints()?;
        let actual = crate::segment_checkpoint_summary(
            &crate::historical_replay::HistoricalCheckpointSummary::try_from(checkpoint)?,
        );
        verify_summary(&rows[&checkpoint.slot], &actual)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_98265248_requires_exact_bounds_names_argv_and_accepted_worker() {
        assert_eq!(
            (BOOTSTRAP, FIRST_ARCHIVE_SLOT, OVERLAP_SLOT, END),
            (98_217_355, 98_217_356, 98_257_605, 98_265_248)
        );
        let content = checkpoint_content();
        let slots: Vec<u64> = content
            .lines()
            .map(|line| line.split('-').nth(1).unwrap().parse().unwrap())
            .collect();
        assert_eq!(
            slots,
            [
                98_217_355, 98_225_281, 98_233_224, 98_241_655, 98_249_569, 98_257_605, 98_265_248
            ]
        );
        for &slot in &slots[1..] {
            assert!(expected_checkpoint(slot).is_some());
        }
        let args = arguments();
        validate_arguments(&args).unwrap();
        for (i, value) in [
            (1, "/tmp/foreign"),
            (3, "--qualification-end-slot=98257605"),
            (4, "--snapshot-archive=/tmp/wrong"),
            (5, "--epoch-hashes=/tmp/wrong"),
        ] {
            let mut bad = args.clone();
            bad[i] = value.into();
            assert!(validate_arguments(&bad).is_err());
        }
        let mut worker = sha(EXPECTED_WORKER.expect("accepted worker digest required")).unwrap();
        verify_worker(worker).unwrap();
        worker[0] ^= 1;
        assert!(verify_worker(worker).is_err());
    }

    #[test]
    fn retained_98265248_rejects_all_ten_fields_at_every_retained_checkpoint() {
        for expected in prefix_checkpoints().unwrap().values() {
            verify_summary(expected, expected).unwrap();
            let value = serde_json::to_value(expected).unwrap();
            for (key, field) in value.as_object().unwrap() {
                let mut changed = value.clone();
                changed[key] = match field {
                    serde_json::Value::String(_) => {
                        serde_json::json!("11111111111111111111111111111111")
                    }
                    serde_json::Value::Bool(_) => serde_json::json!(false),
                    _ => serde_json::json!(field.as_u64().unwrap() + 1),
                };
                let observed = serde_json::from_value(changed).unwrap();
                assert!(
                    verify_summary(expected, &observed).is_err(),
                    "accepted {key}"
                );
            }
        }
    }

    #[test]
    fn retained_98265248_binds_manifest_archive_worker_and_raw_versions() {
        let manifest = prefix_manifest().unwrap();
        validate_predecessor(&manifest).unwrap();
        assert_eq!(manifest.output_slot_count, 40_250);
        let mut candidate = manifest.clone();
        candidate.archive_sha256[0] ^= 1;
        assert!(validate_predecessor(&candidate).is_err());
        let mut candidate = manifest.clone();
        candidate.worker_executable_sha256[0] ^= 1;
        assert!(validate_predecessor(&candidate).is_err());
        let mut candidate = manifest;
        candidate.emitted_raw_write_versions.end -= 1;
        assert!(validate_predecessor(&candidate).is_err());
    }
}
