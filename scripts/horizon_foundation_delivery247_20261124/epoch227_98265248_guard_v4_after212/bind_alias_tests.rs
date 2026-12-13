    #[test]
    fn epoch227_98265248_retry_rejects_foreign_private_mounts() {
        let s = scope();
        let new_pin = || MountPin { inode: 202, device: s.home_output.device,
            mount_id: 23, unique_mount_id: 10023, birth: (3, 0) };
        let host = "23 1 259:1 / /home/ubuntu ro - ext4 /dev/root rw";
        let source = alias_source(host, &new_pin()).unwrap();
        assert_eq!(source, Path::new("/.jetstreamer-private/qualification-227-v1625-retained-98265248-v2"));
        let explicit = format!("23 1 259:1 {} {RETRY_HOST} ro - ext4 /dev/root rw",source.display());
        assert_eq!(alias_source(&explicit,&new_pin()).unwrap().as_os_str(), source.as_os_str());
        for bad in [host.replace("23 ", "24 "), host.replace("259:1", "259:2"),
                    host.replace("ext4", "tmpfs"),host.replace("/home/ubuntu","/foreign"),
                    format!("{host}\n{host}")] {
            assert!(alias_source(&bad, &new_pin()).is_err());
        }
        let table = format!("23 1 259:1 {} {RETRY_VISIBLE} rw - ext4 /dev/root rw", source.display());
        let check = |s1: &str| check_alias(s1, &source, &new_pin(), &s.home_output);
        check(&table).unwrap();
        for bad in [table.replace("23 ", "24 "), table.replace("259:1", "259:2"),
                    table.replace("ext4", "tmpfs"),table.replace("rw -", "ro -"),
                    table.replace("rw -", "rw shared:44 -"), table.replace("/dev/root rw", "/dev/root ro"),
                    table.replace("-v2 ", "-v1 "),table.replace("-v1 ", "-v2 "),
                    format!("{table}\n{table}"),
                    format!("{table}\n32 1 259:1 {} /alias rw - ext4 /dev/root rw",source.display()),
                    format!("{table}\n32 1 259:1 / {RETRY_HOST} rw - ext4 /dev/root rw")] {
            assert!(check(&bad).is_err(), "accepted {bad}");
        }
        let mut other = new_pin();
        other.unique_mount_id += 1;
        assert!(check_alias(&table, &source, &other, &s.home_output).is_err());
    }

    #[test]
    fn epoch227_98265248_retry_binds_exact_worker_cgroup_and_visible_root() {
        let retry = super::super::EPOCH227_98265248_RETRY_UNIT;
        let original = super::super::EPOCH227_98265248_RETAINED_UNIT;
        let group = format!("/system.slice/{retry}");
        let host = Path::new(RETRY_HOST);
        let visible = Path::new(RETRY_VISIBLE);
        assert_eq!(producer_root_path(retry, host).unwrap(),visible);
        assert_eq!(producer_root_path(original, visible).unwrap(),visible);
        assert!(producer_root_path(retry, visible).is_err());
        assert!(producer_root_path(original, host).is_err());
        let worker = retry_worker_root(&group,host).unwrap();
        assert_eq!(worker, visible.join("scratch/.historical-runtime"));
        assert!(retry_worker_root(&group,visible).is_err());
        assert!(retry_worker_root(&group.replace("-v2.","-v1."),host).is_err());
        assert!(retry_worker_root(&group.replace("system.slice","user.slice"),host).is_err());
    }
