//! Agave restores before it can report a slot. Reuse the allocation walk to
//! track only appendvec extraction, then on-disk index construction, in the
//! private diagnostic cache. These counts never leave the stall clock.
use super::{Order, Owner, Phase, Progress, boot};
use std::{
    fs,
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
};

#[derive(Clone, Copy, Eq, PartialEq)]
struct Origin {
    device: u64,
    archive: u64,
    cache: u64,
    accounts: u64,
    extract: u64,
    pid: u32,
    ticks: u64,
}

#[derive(Clone, Copy, Eq, PartialEq)]
struct Index {
    marker: u64,
    directory: u64,
    restart: u64,
}

#[derive(Clone, Copy, Eq, PartialEq)]
pub(super) struct Point {
    origin: Origin,
    index: Option<Index>,
    bytes: u64,
}

impl Point {
    pub(super) fn advances(self, old: Option<Self>) -> bool {
        self.bytes > 0
            && old.is_none_or(|p| {
                p.origin == self.origin
                    && (p.index == self.index && p.bytes < self.bytes
                        || p.index.is_none() && self.index.is_some())
            })
    }
}

pub(super) struct Unpack {
    output: PathBuf,
    uid: u32,
    slot: u64,
    point: Point,
}

impl Unpack {
    // Both ends of the scan must see the original unreaped replay child in
    // the order's enforced system scope. An absent or ambiguous observation
    // merely withholds progress. The guardian checks the limits every tick.
    pub(super) fn start(order: &Order, owner: &Owner, child: &Progress) -> Option<Self> {
        if !order.scoped_agave()
            || order.stall_timeout().is_none()
            || order.plan.storage.is_some()
            || child.phase != Phase::Warmup
            || child.sample.slot.is_some()
            || child.sample.tx.is_some()
            || child.exe != order.replay_node().ok()?.path
            || owner.boot != order.boot
            || !order.matches_group(&owner.cgroup)
            || boot().ok()? != order.boot
            || !child.live_child(owner).ok()?
        {
            return None;
        }
        Self::paths(order, child)
    }

    fn paths(order: &Order, child: &Progress) -> Option<Self> {
        let scratch = order.plan.cache_path().join("scratch");
        let accounts = scratch.join("accounts-run");
        let archive = order.plan.snapshot_path();
        let name = archive.file_name()?.to_str()?;
        let slot = name
            .strip_prefix("snapshot-")?
            .split_once('-')?
            .0
            .parse()
            .ok()?;
        let extract = scratch.join(format!(".snapshot-extract-{name}"));
        let uid = unsafe { libc::geteuid() };
        let file = fs::symlink_metadata(&archive).ok()?;
        if !file.is_file()
            || file.uid() != uid
            || file.mode() & 0o7777 != 0o400
            || file.nlink() != 1
            || file.len() != order.plan.snapshot.size
        {
            return None;
        }
        let device = file.dev();
        let directory = |path: &Path, private: bool| {
            let m = fs::symlink_metadata(path).ok()?;
            (m.is_dir()
                && m.dev() == device
                && m.uid() == uid
                && (!private || m.mode() & 0o7777 == 0o700)
                && path.canonicalize().ok()? == path)
                .then_some(m.ino())
        };
        directory(&order.plan.root, true)?;
        let origin = Origin {
            device,
            archive: file.ino(),
            cache: directory(&order.plan.cache_path(), true)?,
            accounts: directory(&accounts, false)?,
            extract: directory(&extract, false)?,
            pid: child.child,
            ticks: child.child_ticks,
        };
        // load_bank_from_snapshot_archive writes this three-byte marker
        // before constructing the disk index. BucketMap recreates its drive,
        // so bind the index only once its restart map exists.
        let local =
            |m: &fs::Metadata| m.is_file() && m.dev() == device && m.uid() == uid && m.nlink() == 1;
        let (output, index) = match fs::symlink_metadata(extract.join(".stage_unpacked")) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (accounts, None),
            Ok(m) if local(&m) && m.len() == 3 => {
                let drive = scratch.join("accounts-index");
                let directory = directory(&drive, false)?;
                let restart = fs::symlink_metadata(drive.join("accounts_index_restart")).ok()?;
                if !local(&restart) || restart.len() == 0 {
                    return None;
                }
                (
                    drive,
                    Some(Index {
                        marker: m.ino(),
                        directory,
                        restart: restart.ino(),
                    }),
                )
            }
            _ => return None,
        };
        Some(Self {
            output,
            uid,
            slot,
            point: Point {
                origin,
                index,
                bytes: 0,
            },
        })
    }

    fn expected(&self, name: &str) -> bool {
        let decimal = |s: &str| !s.starts_with('+') && (s.len() == 1 || !s.starts_with('0'));
        if self.point.index.is_some() {
            // solana-bucket-map 3.1.12 uses a random decimal u128 filename.
            decimal(name) && name.parse::<u128>().is_ok()
        } else {
            name.split_once('.').is_some_and(|(slot, id)| {
                decimal(slot)
                    && slot.parse::<u64>().is_ok_and(|s| s <= self.slot)
                    && decimal(id)
                    && id.parse::<u64>().is_ok()
            })
        }
    }

    pub(super) fn record(&mut self, path: &Path, m: &fs::Metadata) {
        if path.parent() == Some(&self.output)
            && m.dev() == self.point.origin.device
            && m.nlink() == 1
            && m.uid() == self.uid
            && path
                .file_name()
                .and_then(|n| n.to_str())
                .is_some_and(|n| self.expected(n))
        {
            // Exclude sparse capacity. Only count backed bytes up to EOF.
            let bytes = m.len().min(m.blocks().saturating_mul(512));
            self.point.bytes = self.point.bytes.saturating_add(bytes);
        }
    }

    pub(super) fn finish(self, order: &Order, owner: &Owner, child: &Progress) -> Option<Point> {
        let end = Self::start(order, owner, child)?;
        (self.point.origin == end.point.origin && self.point.index == end.point.index)
            .then_some(self.point)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::{
        Action, CommandSpec, SystemLimits, directory_size, stall, telemetry,
        tests::{diagnostic_order, stopped_fixture},
    };
    use anyhow::Result;
    use std::{
        os::unix::fs::{PermissionsExt, symlink},
        time::{Duration, Instant},
    };

    #[test]
    fn only_scoped_agave_replays_get_the_same_restore_profile() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        let blank = CommandSpec {
            program: order.plan.node.path.clone(),
            args: vec!["--verify".into()],
            env: Default::default(),
        };
        let configured = |order: &Order| {
            let mut job = blank.clone();
            order.configure_replay(&mut job);
            job
        };
        for action in [order.action.clone(), Action::Replay] {
            order.action = action;
            order.plan.epoch = 1000;
            order.system_scope = None;
            assert_eq!(configured(&order), blank);
            order.system_scope = Some(SystemLimits::default());
            let mut same = blank.clone();
            same.env = [
                ("JETSTREAMER_ACCOUNTS_INDEX_ON_DISK", "1"),
                ("JETSTREAMER_SNAPSHOT_UNPACK_NO_PERCENT", "1"),
                ("JETSTREAMER_BUFFER_WINDOW", "536870912"),
            ]
            .map(|(key, value)| (key.into(), value.into()))
            .into();
            assert_eq!(configured(&order), same);
            order.plan.epoch = 253;
            assert_eq!(configured(&order), blank);
        }
        order.plan.epoch = 1000;
        order.action = Action::Probe(crate::replay::tests::login());
        assert_eq!(configured(&order), blank);
        Ok(())
    }

    #[test]
    fn only_allocated_private_appendvecs_count_during_the_actual_extraction() -> Result<()> {
        let (_tmp, order) = diagnostic_order()?;
        let (_, child) = stopped_fixture(&order)?;
        let cache = order.plan.cache_path();
        crate::state::private(&cache)?;
        let archive = order.plan.snapshot_path();
        fs::write(&archive, vec![0; order.plan.snapshot.size as usize])?;
        fs::set_permissions(&archive, fs::Permissions::from_mode(0o400))?;
        let scratch = cache.join("scratch");
        let accounts = scratch.join("accounts-run");
        fs::create_dir_all(accounts.join("run"))?;
        let paths = || Unpack::paths(&order, &child);
        assert!(paths().is_none());
        let extract = scratch.join(format!(
            ".snapshot-extract-{}",
            archive.file_name().unwrap().to_str().unwrap()
        ));
        fs::create_dir(&extract)?;
        let measure = || -> Result<Point> {
            let mut scan = paths().unwrap();
            directory_size(&cache, Some(&mut scan))?;
            Ok(scan.point)
        };
        for name in [
            "run/1.0",
            "01.0",
            "+1.0",
            "1.0.tmp",
            "999999999.0",
            "unrelated",
        ] {
            fs::write(accounts.join(name), b"unrelated data")?;
        }
        fs::write(scratch.join("1.0"), b"unrelated")?;
        fs::hard_link(accounts.join("unrelated"), accounts.join("2.0"))?;
        symlink(&archive, accounts.join("3.0"))?;
        fs::File::create(accounts.join("4.0"))?.set_len(16 << 20)?;
        assert_eq!(measure()?.bytes, 0);
        fs::write(accounts.join("1.0"), b"data")?;
        let unpack = measure()?;
        assert_eq!(unpack.bytes, 4);
        let index = scratch.join("accounts-index");
        fs::create_dir(&index)?;
        fs::write(
            index.join("340282366920938463463374607431768211454"),
            b"abc",
        )?;
        fs::write(
            index.join("340282366920938463463374607431768211456"),
            b"overflow",
        )?;
        fs::write(index.join("1.0"), b"not a bucket")?;
        assert_eq!(measure()?.bytes, 4);
        fs::write(extract.join(".stage_unpacked"), b"ok\n")?;
        assert!(paths().is_none());
        fs::write(index.join("accounts_index_restart"), b"restart")?;
        let built = measure()?;
        assert_eq!(built.bytes, 3);
        assert!(built.advances(Some(unpack)));
        assert!(!unpack.advances(Some(built)));
        fs::write(index.join("987654321"), b"more")?;
        let next = measure()?;
        assert!(next.advances(Some(built)));
        fs::rename(&index, scratch.join("old-index"))?;
        fs::create_dir(&index)?;
        fs::write(index.join("accounts_index_restart"), b"restart")?;
        fs::write(index.join("123456789"), b"more buckets")?;
        assert!(!measure()?.advances(Some(next)));
        fs::remove_file(extract.join(".stage_unpacked"))?;
        fs::rename(&accounts, scratch.join("other"))?;
        symlink(scratch.join("other"), &accounts)?;
        assert!(paths().is_none());
        Ok(())
    }

    #[test]
    fn growth_can_cross_ninety_minutes_but_cannot_revive_a_stall_or_extend_replay() {
        let start = Instant::now();
        let tick = |s| start + Duration::from_secs(s);
        let mut watch = stall::Watch::new(start, 0);
        let mut p = Point {
            bytes: 0,
            index: None,
            origin: Origin {
                device: 1,
                archive: 2,
                cache: 3,
                accounts: 4,
                extract: 5,
                pid: 6,
                ticks: 7,
            },
        };
        watch.unpack(tick(500), 500, p);
        assert_eq!(watch.changed_at, 0);
        for i in 1..=6 {
            p.bytes = i;
            watch.unpack(tick(i * 1000), (i * 1000) as i64, p);
            assert!(!watch.expired(tick(i * 1000)));
        }
        for bytes in [6, 3, 6] {
            watch.unpack(tick(6100), 6100, Point { bytes, ..p });
        }
        p.bytes += 1;
        for change in 0..7 {
            let mut bad = p;
            let o = &mut bad.origin;
            match change {
                0 => o.pid += 1,
                1 => o.ticks += 1,
                2 => o.accounts += 1,
                3 => o.extract += 1,
                4 => o.device += 1,
                5 => o.cache += 1,
                _ => o.archive += 1,
            }
            watch.unpack(tick(7000), 7000, bad);
        }
        assert_eq!(watch.changed_at, 6000);
        watch.unpack(tick(7800), 7800, p);
        assert!(watch.expired(tick(7800)));

        let mut replay = stall::Watch::new(start, 0);
        let counters = telemetry::Counters::new(&Action::Replay);
        telemetry::stream(
            b"warmup slot 1000/2000 (50%) txs=1 accounts=2 slots_per_sec=1.0\n".as_slice(),
            counters.clone(),
            false,
            true,
        );
        replay.replay(tick(1), 1, &counters.lock().unwrap());
        replay.unpack(tick(800), 800, p);
        assert_eq!(replay.changed_at, 1);
    }
}
