//! A persistent epoch home can outlive many sessions. Each invocation holds
//! a lease on its own scratch directory until its last child has exited.
use crate::state::private;
use anyhow::Result;
use std::{
    ffi::OsStr,
    fs::{File, Permissions},
    os::unix::fs::PermissionsExt,
    path::{Path, PathBuf},
    process::Command,
};
use tempfile::TempDir;

mod isolation;

pub(super) const CLEANUP: &str = "Keep all work within this epoch. At session end, return control so the coordinator deletes all unneeded material in your disposable session scratch. You are read-only. Never delete files yourself or supply deletion paths. Preserve the thread, evidence, inputs and outputs.";

pub(super) fn private_home(root: &Path, epoch: u64) -> Result<PathBuf> {
    // Check each parent before creating its children. A symlink at lane-agents
    // must not let recursive directory creation write into another workspace.
    private(root)?;
    private(&root.join("lane-agents"))?;
    let home = super::goal::home(root, epoch);
    private(&home)?;
    Ok(home)
}

pub(super) enum Purpose {
    Advisor,
    Goal,
    Pull,
}

pub(super) struct Scratch {
    // Fields drop in declaration order. Keep the lease through TempDir cleanup.
    dir: TempDir,
    _lease: File,
}

impl Scratch {
    pub(super) fn path(&self) -> &Path {
        self.dir.path()
    }
}

pub(super) fn scratch(root: &Path, epoch: u64, purpose: Purpose) -> Result<Scratch> {
    let parent = private_home(root, epoch)?.join("scratch");
    private(&parent)?;
    // Exclude the idle reaper between mkdir and locking the new directory.
    let gate = File::open(&parent)?;
    fs2::FileExt::lock_shared(&gate)?;
    let prefix = match purpose {
        Purpose::Advisor => "advisor-",
        Purpose::Goal => "goal-",
        Purpose::Pull => "pr-",
    };
    let dir = tempfile::Builder::new()
        .prefix(prefix)
        .permissions(Permissions::from_mode(0o700))
        .tempdir_in(parent)?;
    let lease = File::open(dir.path())?;
    fs2::FileExt::try_lock_exclusive(&lease)?;
    Ok(Scratch { dir, _lease: lease })
}

pub(super) fn command(program: impl AsRef<OsStr>, scratch: &Path) -> Command {
    let mut cmd = Command::new(program);
    cmd.env_clear()
        .current_dir(scratch)
        .env("PATH", "/usr/bin:/bin")
        .env("HOME", scratch)
        .env("XDG_CACHE_HOME", scratch)
        .env("TMPDIR", scratch)
        .env("TMP", scratch)
        .env("TEMP", scratch);
    cmd
}

pub(super) fn codex(cli: &Path, home: &Path, work: &Path, scratch: &Path) -> Command {
    let mut cmd = command(cli, scratch);
    cmd.current_dir(work)
        .env("HOME", home)
        .env("CODEX_HOME", home);
    isolation::confine(&mut cmd, cli, home, work, scratch);
    cmd
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{fs, os::unix::fs::symlink};

    #[test]
    fn session_cleanup_spares_other_sessions_epochs_and_durable_evidence() -> Result<()> {
        let test = tempfile::tempdir()?;
        let root = test.path().join("state");
        let home = private_home(&root, 274)?;
        let marker = home.join("epoch-thread");
        fs::write(&marker, b"saved")?;
        let goal = scratch(&root, 274, Purpose::Goal)?;
        let other = scratch(&root, 295, Purpose::Pull)?;
        let scratch_parent = home.join("scratch");
        assert_eq!(goal.path().parent(), Some(scratch_parent.as_path()));
        assert!(
            other
                .path()
                .starts_with(root.join("lane-agents/epoch-295/scratch"))
        );
        let path = {
            let advisor = scratch(&root, 274, Purpose::Advisor)?;
            assert_eq!(advisor.path().parent(), goal.path().parent());
            assert_ne!(advisor.path(), goal.path());
            assert_eq!(
                fs::metadata(advisor.path())?.permissions().mode() & 0o777,
                0o700
            );
            fs::write(advisor.path().join("temporary"), b"test")?;
            symlink(&home, advisor.path().join("do-not-follow"))?;
            advisor.path().to_owned()
        };
        assert!(!path.try_exists()?);
        assert_eq!(fs::read(marker)?, b"saved");
        assert!(goal.path().exists() && other.path().exists());
        let interrupted = || -> Result<()> {
            let scratch = scratch(&root, 274, Purpose::Pull)?;
            fs::write(scratch.path().join("index"), b"temporary")?;
            anyhow::bail!("cancelled")
        };
        assert!(interrupted().is_err());
        assert_eq!(fs::read_dir(&scratch_parent)?.count(), 1);
        Ok(())
    }

    #[test]
    fn refuses_symlinked_epoch_parent_or_scratch_before_creating_children() -> Result<()> {
        let test = tempfile::tempdir()?;
        let root = test.path().join("state");
        private(&root)?;
        let target = test.path().join("other");
        private(&target)?;
        let epoch = root.join("lane-agents/epoch-295");
        for path in [
            root.join("lane-agents"),
            epoch.clone(),
            epoch.join("scratch"),
        ] {
            symlink(&target, &path)?;
            assert!(scratch(&root, 295, Purpose::Advisor).is_err());
            assert_eq!(fs::read_dir(&target)?.count(), 0);
            fs::remove_file(&path)?;
            private(&path)?;
        }
        Ok(())
    }

    #[test]
    fn durable_thread_and_disposable_subprocess_paths_are_distinct() {
        let home = Path::new("/state/lane-agents/epoch-274");
        let workspace = home.join("workspace");
        let tmp = home.join("scratch/test");
        let cli = Path::new("/bin/codex");
        for (cmd, work, expected_home) in [
            (
                codex(cli, home, &workspace, &tmp),
                workspace.as_path(),
                home,
            ),
            (codex(cli, &tmp, &tmp, &tmp), tmp.as_path(), tmp.as_path()),
            (command("git", &tmp), tmp.as_path(), tmp.as_path()),
        ] {
            assert_eq!(cmd.get_current_dir(), Some(work));
            let get = |name: &str| {
                cmd.get_envs()
                    .find(|(key, _)| *key == name)
                    .and_then(|(_, value)| value)
            };
            for key in ["TMPDIR", "TMP", "TEMP", "XDG_CACHE_HOME"] {
                assert_eq!(get(key), Some(tmp.as_os_str()));
            }
            assert_eq!(get("HOME"), Some(expected_home.as_os_str()));
            if cmd.get_program() == cli.as_os_str() {
                assert_eq!(get("CODEX_HOME"), Some(expected_home.as_os_str()));
            }
        }
    }
}
