
    #[cfg(feature = "epoch227-split-periodic-guard")]
    #[test]
    fn epoch227_98265248_bootstrap_replays_actual_v6_guard_and_mount_rejection() {
        let original = include_str!("v6-guard-plan.json");
        let failed: super::super::Plan = serde_json::from_str(original).unwrap();
        assert!(super::super::validate_plan(&failed).is_err());
        let text = original.replace("-v6", "-v7");
        let plan: super::super::Plan = serde_json::from_str(&text).unwrap();
        super::super::validate_plan(&plan).unwrap();
        let body: serde_json::Value = serde_json::from_str(&text).unwrap();
        let scope: Scope = serde_json::from_value(body["epoch227_split_storage"]["scope"].clone()).unwrap();
        let observed: serde_json::Value = serde_json::from_str(include_str!("v6-mount-observation.json")).unwrap();
        let private: MountPin = serde_json::from_value(observed["visible_descriptors"][""].clone()).unwrap();
        let table = observed["mountinfo"].as_str().unwrap().replace("-v6", "-v7");
        let root = Path::new(BOOTSTRAP_HOST);
        assert_eq!(scope.root().unwrap(), root);
        assert_eq!(producer_root_path(&scope.unit, root).unwrap(), Path::new(RETRY_VISIBLE));
        check_alias_for(&table, root, &private, &scope.home_output, root).unwrap();
        check_mountinfo(&table, Path::new(RETRY_VISIBLE), &scope.scratch, &scope.home_output, true).unwrap();
        for (old, new) in [("rw,nosuid,nodev,relatime - tmpfs", "rw,nosuid,nodev,noexec,relatime - tmpfs"),
                           ("noswap", "swap"), (" - tmpfs foundation-227-v7-private-scratch", " - ext4 foundation-227-v7-private-scratch")] {
            assert!(table.contains(old));
            assert!(check_mountinfo(&table.replace(old, new), Path::new(RETRY_VISIBLE), &scope.scratch, &scope.home_output, true).is_err());
        }
        for wrong in ["-v1", "-v4", "-v5", "-v6", "-v8"] {
            let bad = text.replace("-v7", wrong);
            let plan: super::super::Plan = serde_json::from_str(&bad).unwrap();
            // Older supported routes retain their own rules. Relabelling only
            // the producer unit while preserving V7 storage must always fail.
            let mut value: serde_json::Value = serde_json::from_str(&text).unwrap();
            value["unit"] = serde_json::Value::String(plan.unit);
            assert!(super::super::validate_plan(&serde_json::from_value(value).unwrap()).is_err());
        }
    }
