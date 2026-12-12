//! Exact input manifest for replay from 98,217,355 through 98,257,605.
use super::*;
use crate::checkpoint_continuation::require;
use jetstreamer_node::segment_manifest::HistoricalSegmentManifest;

fn pinned_manifest() -> Result<HistoricalSegmentManifest, String> {
    let manifest: HistoricalSegmentManifest =
        serde_json::from_str(include_str!("retained_98257605-predecessor.json"))
            .map_err(|error| error.to_string())?;
    manifest.validate().map_err(|error| error.to_string())?;
    Ok(manifest)
}

pub(super) fn validate_predecessor(actual: &HistoricalSegmentManifest) -> Result<(), String> {
    require(
        actual == &pinned_manifest()?,
        "retained 98257605 predecessor differs from the completed 32214-position segment",
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::checkpoint_continuation::sha;
    use jetstreamer_node::segment_manifest::SegmentCheckpointSummary;

    #[test]
    fn retained_98257605_requires_exact_bounds_names_argv_and_accepted_worker() {
        assert_eq!(
            (BOOTSTRAP, FIRST_ARCHIVE_SLOT, OVERLAP_SLOT, END),
            (98_217_355, 98_217_356, 98_249_569, 98_257_605)
        );
        assert_eq!(
            ROOT,
            "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1"
        );
        assert_eq!(CAPABILITY_ARG, "--epoch227-98257605-retained-capability");
        let slots: Vec<u64> = checkpoint_content()
            .lines()
            .map(|line| line.split('-').nth(1).unwrap().parse().unwrap())
            .collect();
        assert_eq!(
            slots,
            [
                BOOTSTRAP,
                98_225_281,
                98_233_224,
                98_241_655,
                OVERLAP_SLOT,
                END
            ]
        );
        for slot in &slots[1..] {
            assert!(expected_checkpoint(*slot).is_some());
        }
        let args = arguments();
        validate_arguments(&args).unwrap();
        for (index, value) in [
            (1, "/tmp/foreign-root"),
            (3, "--qualification-end-slot=98249569"),
            (4, "--snapshot-archive=/tmp/other"),
            (5, "--epoch-hashes=/tmp/other"),
        ] {
            let mut changed = args.clone();
            changed[index] = value.into();
            assert!(validate_arguments(&changed).is_err());
        }
        let mut worker = sha(EXPECTED_WORKER.expect("accepted worker hash required")).unwrap();
        assert_ne!(worker, [0; 32]);
        verify_worker(worker).unwrap();
        worker[0] ^= 1;
        assert!(verify_worker(worker).is_err());
    }

    #[test]
    fn retained_98257605_rejects_all_ten_overlap_field_changes() {
        let expected = pinned_manifest().unwrap().terminal;
        verify_overlap(&expected, &expected).unwrap();
        for (field, entry) in serde_json::to_value(&expected)
            .unwrap()
            .as_object()
            .unwrap()
        {
            let mut changed = serde_json::to_value(&expected).unwrap();
            changed[field] = match entry {
                serde_json::Value::String(_) => {
                    serde_json::json!("11111111111111111111111111111111")
                }
                serde_json::Value::Bool(_) => serde_json::json!(false),
                _ => serde_json::json!(entry.as_u64().unwrap() + 1),
            };
            let actual: SegmentCheckpointSummary = serde_json::from_value(changed).unwrap();
            assert!(
                verify_overlap(&expected, &actual).is_err(),
                "accepted {field}"
            );
        }
    }

    #[test]
    fn retained_98257605_binds_complete_predecessor_archive_and_raw_versions() {
        let manifest = pinned_manifest().unwrap();
        validate_predecessor(&manifest).unwrap();
        assert_eq!(manifest.terminal.next_write_version, 112_208_418_753);
        assert_eq!(manifest.terminal.write_count, 1145);
        assert_eq!(manifest.output_slot_count, 32_214);
        let mut changed = manifest.clone();
        changed.archive_sha256[0] ^= 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = manifest.clone();
        changed.worker_executable_sha256[0] ^= 1;
        assert!(validate_predecessor(&changed).is_err());
        let mut changed = manifest;
        changed.emitted_raw_write_versions.end -= 1;
        assert!(validate_predecessor(&changed).is_err());
    }
}
