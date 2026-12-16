//! Clean only the private Codex home for one epoch. Session history and the
//! controller's resume records stay in place. The campaign DB and evidence
//! are outside this tree.
use super::*;
use std::{
    ffi::{CString, OsStr},
    fs::File,
    io,
    os::{
        fd::{AsRawFd, FromRawFd},
        unix::{ffi::OsStrExt, fs::OpenOptionsExt},
    },
};

const DIRECTORY: i32 = libc::O_RDONLY | libc::O_DIRECTORY;
const NOTE: &str = "handover.md";
const LIMIT: usize = 2048;

// Each child lookup stays on the home filesystem, including for bind mounts
// of another epoch on the same device. O_PATH can pin a link for unlinking
// without ever opening its target.
fn child(parent: &File, name: &OsStr, flags: i32) -> io::Result<File> {
    let name = CString::new(name.as_bytes())?;
    let mut how: libc::open_how = unsafe { std::mem::zeroed() };
    how.flags = (flags | libc::O_NOFOLLOW | libc::O_CLOEXEC) as u64;
    if flags & libc::O_CREAT != 0 {
        how.mode = 0o600;
    }
    how.resolve = libc::RESOLVE_BENEATH | libc::RESOLVE_NO_SYMLINKS | libc::RESOLVE_NO_XDEV;
    // SAFETY: the C string, directory and initialized open_how remain valid.
    let fd = unsafe {
        libc::syscall(
            libc::SYS_openat2,
            parent.as_raw_fd(),
            name.as_ptr(),
            &how,
            size_of::<libc::open_how>(),
        )
    };
    if fd < 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(unsafe { File::from_raw_fd(fd as i32) })
}

fn pinned(dir: &File) -> PathBuf {
    PathBuf::from(format!("/proc/self/fd/{}", dir.as_raw_fd()))
}

fn exclusive(file: &File) -> io::Result<bool> {
    match fs2::FileExt::try_lock_exclusive(file) {
        Ok(()) => Ok(true),
        Err(e) if e.kind() == io::ErrorKind::WouldBlock => Ok(false),
        Err(e) => Err(e),
    }
}

fn owned(meta: &fs::Metadata) -> bool {
    meta.uid() == unsafe { libc::geteuid() } && meta.mode() & 0o077 == 0
}

fn history(name: &str) -> bool {
    if matches!(
        name,
        "epoch-thread" | "session.lock" | "config.toml" | "history.jsonl" | "session_index.jsonl"
    ) {
        return true;
    }
    if let Some(s) = name
        .strip_prefix("finished-")
        .or_else(|| name.strip_prefix("injected-"))
    {
        return s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit());
    }
    // Keep Codex thread and goal state, including uncheckpointed transactions.
    // The separate logs database is disposable.
    let Some((base, suffix)) = name.split_once(".sqlite") else {
        return false;
    };
    matches!(suffix, "" | "-wal" | "-shm" | "-journal")
        && (base == "state"
            || [
                "state_",
                "thread_history_",
                "turn_metadata_",
                "goals_",
                "queue_",
            ]
            .iter()
            .any(|prefix| {
                base.strip_prefix(prefix)
                    .is_some_and(|v| !v.is_empty() && v.bytes().all(|b| b.is_ascii_digit()))
            }))
}

#[derive(PartialEq, Eq, Clone, Copy)]
enum Area {
    Home,
    Scratch,
    Disposable,
}

#[derive(PartialEq, Eq, Clone, Copy)]
enum Cleanup {
    All,
    Targets,
}

fn clear(parent: &File, area: Area, depth: usize, cleanup: Cleanup) -> Result<()> {
    ensure!(depth < 128, "agent scratch nesting limit");
    let path = pinned(parent);
    for item in fs::read_dir(&path)? {
        let name = item?.file_name();
        let text = name.to_str().unwrap_or_default();
        if cleanup == Cleanup::Targets
            && area == Area::Home
            && !matches!(text, "workspace" | "scratch" | "target")
        {
            continue;
        }
        let leaf = path.join(&name);
        let entry = match child(parent, &name, libc::O_PATH) {
            Ok(file) => file,
            // TempDir can finish its own cleanup while we inspect its lease.
            Err(e) if e.kind() == io::ErrorKind::NotFound => continue,
            Err(e) => return Err(e.into()),
        };
        let meta = entry.metadata()?;
        if area == Area::Home {
            if text == NOTE
                && meta.is_file()
                && owned(&meta)
                && meta.nlink() == 1
                && meta.len() <= LIMIT as u64
            {
                // The prompt path rechecks content before forwarding it.
                continue;
            }
            if matches!(text, "sessions" | "archived_sessions") {
                ensure!(meta.is_dir(), "invalid thread directory");
                continue;
            }
            if history(text) {
                ensure!(
                    meta.is_file() && meta.nlink() == 1,
                    "invalid session record"
                );
                continue;
            }
        }
        if !meta.is_dir() {
            if cleanup == Cleanup::All {
                fs::remove_file(leaf)?;
            }
            continue;
        }
        let dir = match child(parent, &name, DIRECTORY) {
            Ok(dir) => dir,
            Err(e) if e.kind() == io::ErrorKind::NotFound => continue,
            Err(e) => return Err(e.into()),
        };
        let now = dir.metadata()?;
        ensure!(
            now.ino() == meta.ino() && now.dev() == meta.dev(),
            "agent directory replaced"
        );
        if area == Area::Home && text == "scratch" {
            // Creators take a shared lock until the new child has its own
            // lease. Live advisor and PR jobs need no goal session lock.
            if exclusive(&dir)? {
                clear(&dir, Area::Scratch, depth + 1, cleanup)?;
            }
            continue;
        }
        if area == Area::Scratch && !exclusive(&dir)? {
            continue;
        }
        if cleanup == Cleanup::Targets && text != "target" {
            clear(&dir, Area::Disposable, depth + 1, cleanup)?;
            continue;
        }
        clear(&dir, Area::Disposable, depth + 1, Cleanup::All)?;
        // Manual resume uses this empty cwd while holding session.lock.
        if (area != Area::Home || text != "workspace")
            && let Err(e) = fs::remove_dir(leaf)
            && !(area == Area::Scratch && e.kind() == io::ErrorKind::NotFound)
        {
            return Err(e.into());
        }
    }
    Ok(())
}

pub(super) struct Round {
    dir: File,
    _lock: File,
    clean_on_drop: bool,
}

impl Round {
    fn acquire(root: &Path, n: u64) -> Result<Option<Self>> {
        ensure!(
            root.is_absolute() && root.canonicalize()? == root,
            "invalid state root"
        );
        let base = fs::OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(root)?;
        let name = format!("lane-agents/epoch-{n}");
        let dir = match child(&base, name.as_ref(), DIRECTORY) {
            Ok(dir) => dir,
            Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(e.into()),
        };
        ensure!(
            owned(&base.metadata()?)
                && owned(&dir.metadata()?)
                && owned(&child(&base, "lane-agents".as_ref(), DIRECTORY)?.metadata()?),
            "invalid epoch home"
        );
        let lock = child(
            &dir,
            "session.lock".as_ref(),
            libc::O_RDWR | libc::O_CREAT | libc::O_NONBLOCK,
        )?;
        let m = lock.metadata()?;
        ensure!(
            m.is_file() && m.nlink() == 1 && owned(&m),
            "invalid session lock"
        );
        if !exclusive(&lock)? {
            return Ok(None);
        }
        Ok(Some(Self {
            dir,
            _lock: lock,
            clean_on_drop: false,
        }))
    }

    pub(super) fn begin(root: &Path, n: u64) -> Result<Option<Self>> {
        let Some(mut round) = Self::acquire(root, n)? else {
            return Ok(None);
        };
        clear(&round.dir, Area::Home, 0, Cleanup::All)?;
        round.clean_on_drop = true;
        Ok(Some(round))
    }

    pub(super) fn finish(mut self) -> Result<()> {
        self.clean_on_drop = false;
        clear(&self.dir, Area::Home, 0, Cleanup::All)
    }

    pub(super) fn prior(&self) -> Option<String> {
        let file = child(&self.dir, NOTE.as_ref(), libc::O_RDONLY | libc::O_NONBLOCK).ok()?;
        let m = file.metadata().ok()?;
        if !m.is_file() || !owned(&m) || m.nlink() != 1 || m.len() > LIMIT as u64 {
            return None;
        }
        let mut text = String::new();
        file.take(LIMIT as u64 + 1).read_to_string(&mut text).ok()?;
        note(&text).filter(|s| !s.is_empty())
    }

    pub(super) fn save(&self, handover: Option<&str>) -> Result<()> {
        let Some(text) = handover.and_then(note) else {
            return Ok(());
        };
        let dir = pinned(&self.dir);
        let dest = dir.join(NOTE);
        if text.is_empty() {
            match fs::remove_file(dest) {
                Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(()),
                other => other?,
            }
        } else {
            let mut tmp = tempfile::NamedTempFile::new_in(&dir)?;
            tmp.write_all(text.as_bytes())?;
            tmp.as_file().sync_all()?;
            tmp.persist(dest)?;
        }
        self.dir.sync_all()?;
        Ok(())
    }
}

impl Drop for Round {
    fn drop(&mut self) {
        // Early errors and cancellations drop all children before this guard.
        // A later idle pass handles an interrupted or failed cleanup.
        if self.clean_on_drop {
            let _ = clear(&self.dir, Area::Home, 0, Cleanup::All);
        }
    }
}

pub(crate) fn reset_idle(root: &Path, epoch: u64) -> Result<()> {
    if let Some(round) = Round::acquire(root, epoch)? {
        clear(&round.dir, Area::Home, 0, Cleanup::All)?;
    }
    Ok(())
}

/// A repair spill may reclaim Cargo output without resetting the session.
/// Keep the session lock and the same scratch creation and job leases as reset.
pub(crate) fn clear_idle_targets(root: &Path, epoch: u64) -> Result<()> {
    if let Some(round) = Round::acquire(root, epoch)? {
        clear(&round.dir, Area::Home, 0, Cleanup::Targets)?;
    }
    Ok(())
}

// A missing or unsafe field never overwrites a useful note. An explicit
// empty string clears it. Reject the entire text before any normalization.
pub(super) fn note(text: &str) -> Option<String> {
    if text.len() > LIMIT
        || !safe(text)
        || !text
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b" \n.,()#-'".contains(&b))
        || text.split_whitespace().any(|w| w.len() > 32)
    {
        return None;
    }
    let lower = text.to_ascii_lowercase();
    if [
        "password",
        "secret",
        "authorization",
        "access key",
        "api key",
        "accesskey",
        "credential",
    ]
    .iter()
    .any(|s| lower.contains(s))
    {
        return None;
    }
    let text = text.trim();
    (text.is_empty() || text.bytes().any(|b| b.is_ascii_alphabetic())).then(|| text.to_owned())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    #[test]
    fn offload_removes_only_idle_target_directories_in_the_selected_lane() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("state");
        let home = session::private_home(&root, 274)?;
        let other = session::private_home(&root, 295)?.join("workspace/target");
        private(&other)?;
        fs::write(other.join("other"), b"untouched")?;
        let stale = home.join("scratch/pr-old/crate");
        let workspace = home.join("workspace");
        for dir in [&stale, &workspace] {
            private(&dir.join("target/release"))?;
            fs::write(dir.join("target/release/binary"), b"build")?;
            fs::write(dir.join("Cargo.toml"), b"keep")?;
        }
        private(&workspace.join("target-data"))?;
        fs::write(workspace.join("target-data/target"), b"file")?;
        symlink(&other, stale.join("target/link"))?;
        symlink(&other, workspace.join("link"))?;
        private(&home.join("sessions/target"))?;
        fs::write(home.join("logs_2.sqlite"), b"keep")?;
        let active = session::scratch(&root, 274, session::Purpose::Pull)?;
        private(&active.path().join("target"))?;
        let lock = home.join("session.lock");
        publish(&lock, b"")?;
        let session = File::open(lock)?;
        fs2::FileExt::try_lock_exclusive(&session)?;
        clear_idle_targets(&root, 274)?;
        assert!(workspace.join("target").is_dir());
        assert!(stale.join("target").is_dir());
        drop(session);
        let creating = File::open(home.join("scratch"))?;
        fs2::FileExt::lock_shared(&creating)?;
        clear_idle_targets(&root, 274)?;
        assert!(!workspace.join("target").try_exists()?);
        assert!(stale.join("target").is_dir());
        drop(creating);
        clear_idle_targets(&root, 274)?;
        clear_idle_targets(&root, 274)?;
        assert!(!stale.join("target").try_exists()?);
        assert!(active.path().join("target").is_dir());
        assert!(home.join("sessions/target").is_dir());
        assert!(workspace.join("link").is_symlink());
        assert_eq!(fs::read(other.join("other"))?, b"untouched");
        assert_eq!(fs::read(workspace.join("target-data/target"))?, b"file");
        assert_eq!(fs::read(stale.join("Cargo.toml"))?, b"keep");
        assert_eq!(fs::read(workspace.join("Cargo.toml"))?, b"keep");
        assert_eq!(fs::read(home.join("logs_2.sqlite"))?, b"keep");
        Ok(())
    }

    #[test]
    fn reset_keeps_thread_state_and_does_not_touch_other_epochs_or_audit_data() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("state");
        let home = session::private_home(&root, 274)?;
        let other = session::private_home(&root, 295)?;
        let audit = root.join("state.db");
        fs::write(&audit, b"audit")?;
        fs::write(other.join("logs_2.sqlite"), b"live")?;
        let keep = [
            "epoch-thread",
            "history.jsonl",
            "session_index.jsonl",
            "sessions/rollout.jsonl",
            "archived_sessions/rollout.jsonl",
            "config.toml",
            "state_5.sqlite",
            "state_5.sqlite-wal",
            "state_5.sqlite-shm",
            "state_5.sqlite-journal",
            "goals_1.sqlite",
            "goals_1.sqlite-wal",
            "queue_1.sqlite",
            "queue_1.sqlite-shm",
            "thread_history_1.sqlite",
            "turn_metadata_1.sqlite-wal",
            &format!("finished-{}", "a".repeat(64)),
            &format!("injected-{}", "b".repeat(64)),
        ];
        let purge = [
            "workspace/nested/build",
            "scratch/goal-previous/failed",
            "scratch/pr-old/blob",
            "scratch/advisor-old/cache",
            "logs_2.sqlite",
            "logs_2.sqlite-wal",
            "log/codex.log",
            "cache/index",
            "tmp/remnant",
            "spare.md",
            "finished-any",
            "state_5.sqlite.bak",
            "other-handover.md",
        ];
        for name in keep.iter().chain(&purge) {
            let p = home.join(name);
            private(p.parent().unwrap())?;
            publish(&p, b"kept")?;
        }
        symlink(&other, home.join("workspace/outside"))?;
        symlink(&audit, home.join("audit-link"))?;
        reset_idle(&root, 274)?;
        reset_idle(&root, 274)?;
        for name in keep {
            assert_eq!(fs::read(home.join(name))?, b"kept");
        }
        for name in purge {
            assert!(!home.join(name).try_exists()?, "{name}");
        }
        assert_eq!(fs::read_dir(home.join("workspace"))?.count(), 0);
        assert_eq!(fs::read_dir(home.join("scratch"))?.count(), 0);
        assert_eq!(fs::read(other.join("logs_2.sqlite"))?, b"live");
        assert_eq!(fs::read(audit)?, b"audit");
        reset_idle(&root, 275)?;
        assert!(!super::super::home(&root, 275).try_exists()?);
        Ok(())
    }

    #[test]
    fn manual_and_managed_locks_exclude_the_reaper_even_on_early_return() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("state");
        let home = session::private_home(&root, 274)?;
        let active = home.join("logs_2.sqlite");
        let lock = home.join("session.lock");
        publish(&lock, b"")?;
        let manual = File::open(&lock)?;
        fs2::FileExt::try_lock_exclusive(&manual)?;
        fs::write(&active, b"live")?;
        reset_idle(&root, 274)?;
        assert!(Round::begin(&root, 274)?.is_none());
        assert_eq!(fs::read(&active)?, b"live");
        drop(manual);
        {
            let _round = Round::begin(&root, 274)?.unwrap();
            assert!(!active.try_exists()?);
            fs::write(&active, b"managed")?;
            reset_idle(&root, 274)?;
            assert_eq!(fs::read(&active)?, b"managed");
        }
        assert!(!active.try_exists()?);
        Ok(())
    }

    #[test]
    fn idle_reaping_respects_all_live_scratch_leases() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("state");
        for purpose in [
            session::Purpose::Advisor,
            session::Purpose::Goal,
            session::Purpose::Pull,
        ] {
            let active = session::scratch(&root, 274, purpose)?;
            let path = active.path().join("kept");
            fs::write(&path, b"live")?;
            let stale = active.path().parent().unwrap().join("pr-previous");
            private(&stale)?;
            reset_idle(&root, 274)?;
            assert_eq!(fs::read(&path)?, b"live");
            assert!(!stale.try_exists()?);
        }
        Ok(())
    }

    #[test]
    fn linked_epoch_and_manual_lock_never_authorize_cleanup() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("state");
        let other = session::private_home(&root, 295)?;
        let home = super::super::home(&root, 274);
        fs::write(other.join("preserved"), b"other")?;
        symlink(&other, &home)?;
        assert!(reset_idle(&root, 274).is_err());
        assert_eq!(fs::read(other.join("preserved"))?, b"other");
        fs::remove_file(&home)?;
        private(&home)?;
        fs::write(home.join("logs_2.sqlite"), b"unlocked")?;
        symlink(other.join("preserved"), home.join("session.lock"))?;
        assert!(reset_idle(&root, 274).is_err());
        assert_eq!(fs::read(home.join("logs_2.sqlite"))?, b"unlocked");
        Ok(())
    }

    #[test]
    fn one_private_handover_is_revalidated_replaced_or_explicitly_cleared() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("state");
        let home = session::private_home(&root, 274)?;
        let path = home.join(NOTE);
        let round = Round::begin(&root, 274)?.unwrap();
        assert!(round.prior().is_none());
        round.save(Some("  Check the replay boundary.\n- Compare entries.\n"))?;
        assert_eq!(fs::metadata(&path)?.mode() & 0o777, 0o600);
        round.finish()?;
        reset_idle(&root, 274)?;
        let round = Round::begin(&root, 274)?.unwrap();
        assert_eq!(
            round.prior().as_deref(),
            Some("Check the replay boundary.\n- Compare entries.")
        );
        round.save(Some("Boundary confirmed."))?;
        round.save(None)?;
        round.save(Some("Read /root/secret"))?;
        assert_eq!(fs::read_to_string(&path)?, "Boundary confirmed.");
        fs::write(&path, b"Bearer forbidden")?;
        assert!(round.prior().is_none());
        round.save(Some(""))?;
        assert!(!path.try_exists()?);
        let outside = tmp.path().join("outside");
        publish(&outside, b"Do not read")?;
        symlink(&outside, &path)?;
        assert!(round.prior().is_none());
        round.save(Some("Review completed."))?;
        assert_eq!(fs::read_to_string(&outside)?, "Do not read");
        assert_eq!(round.prior().as_deref(), Some("Review completed."));
        round.finish()?;
        fs::write(&path, vec![b'x'; LIMIT + 1])?;
        reset_idle(&root, 274)?;
        assert!(!path.try_exists()?);
        Ok(())
    }

    #[test]
    fn advisory_text_has_no_effect_on_decision_hash_or_retry_authority() -> Result<()> {
        let mut answer = json!({"outcome":"request_more_time","basis":"","restart_stage":false,
            "focus":"reader","advice":{"summary":"Check frames","next":"Review boundary","original":"","replacement":""}});
        let base = serde_json::to_vec(&decision(&answer.to_string())?)?;
        assert_eq!(output_schema()["properties"]["handover"]["type"], "string");
        for note in [
            "Bearer private",
            "read /etc/hosts",
            "https://test",
            "passWord is test",
            "foo\u{1b}bar",
            "next\rline",
            "shell $(command)",
            &"word ".repeat(410),
            &"A".repeat(33),
        ] {
            answer["handover"] = json!(note);
            let d = decision(&answer.to_string())?;
            assert_eq!(d.handover, None);
            assert_eq!(serde_json::to_vec(&d)?, base);
        }
        answer["handover"] = json!("Test the historical reader.");
        let d = decision(&answer.to_string())?;
        assert_eq!(d.handover.as_deref(), Some("Test the historical reader."));
        assert_eq!(serde_json::to_vec(&d)?, base);
        answer["outcome"] = json!("resolved_retry");
        answer["basis"] = json!("a".repeat(64));
        assert!(disposition(&answer.to_string(), &json!({"goal_status":"complete"})).is_err());
        Ok(())
    }
}
