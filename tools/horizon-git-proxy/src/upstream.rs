//! The coordinator only reads its configured upstream. Each request gets a
//! new object store and two independent Git connections, even for a cache hit.
use crate::{BRANCH, Config, MAX_FILE, Request, oid, uid};
use anyhow::{Context, Result, ensure};
use std::{
    env,
    fs::{self, File, Permissions},
    io::{self, Read},
    os::unix::fs::{FileTypeExt, MetadataExt, PermissionsExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};
use tempfile::{Builder, NamedTempFile};

const SSH: &str = "/usr/bin/ssh -F /dev/null -oHostName=github.com -oHostKeyAlias=github.com \
    -oIdentityFile=none -oPreferredAuthentications=publickey -oBatchMode=yes \
    -oStrictHostKeyChecking=yes -oUpdateHostKeys=no -oForwardAgent=no \
    -oClearAllForwardings=yes -oControlMaster=no -oConnectTimeout=10 \
    -oServerAliveInterval=15 -oServerAliveCountMax=2";

enum Transport {
    GitHub(PathBuf),
    #[cfg(test)]
    Fixture,
}

impl Transport {
    fn command(&self, dir: &Path) -> Command {
        let mut cmd = Command::new("/usr/bin/git");
        cmd.current_dir(dir)
            .env_clear()
            .env("HOME", dir)
            .env("PATH", "/usr/bin:/bin")
            .env("LANG", "C")
            .env("GIT_TERMINAL_PROMPT", "0")
            .env("GIT_CONFIG_GLOBAL", "/dev/null")
            .env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_NO_LAZY_FETCH", "1")
            .stdin(Stdio::null())
            .stderr(Stdio::null())
            .args([
                "--no-replace-objects",
                "-c",
                "protocol.allow=never",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "core.fsmonitor=false",
                "-c",
                "core.commitGraph=false",
                "-c",
                "fetch.fsckObjects=true",
                "-c",
                "transfer.fsckObjects=true",
                "-c",
                "gc.auto=0",
                "-c",
                "maintenance.auto=false",
                "-c",
                "pack.threads=1",
            ]);
        match self {
            Self::GitHub(agent) => {
                cmd.env("GIT_SSH_COMMAND", SSH)
                    .env("SSH_AUTH_SOCK", agent)
                    .args(["-c", "protocol.ssh.allow=always"]);
            }
            #[cfg(test)]
            Self::Fixture => {
                cmd.args(["-c", "protocol.file.allow=always"]);
            }
        }
        cmd
    }

    fn git(&self, dir: &Path, args: &[&str]) -> Result<Vec<u8>> {
        let mut child = self
            .command(dir)
            .args(args)
            .stdout(Stdio::piped())
            .spawn()?;
        let mut output = Vec::new();
        let count = child
            .stdout
            .take()
            .context("missing Git output")?
            .take(65537)
            .read_to_end(&mut output);
        let status = child.wait()?;
        ensure!(
            count? <= 65536 && status.success(),
            "upstream Git {} failed",
            args[0]
        );
        Ok(output)
    }

    fn line(&self, dir: &Path, args: &[&str]) -> Result<String> {
        let raw = self.git(dir, args)?;
        let line = raw.strip_suffix(b"\n").context("expected Git record")?;
        ensure!(
            !line.is_empty() && !line.iter().any(u8::is_ascii_control),
            "ambiguous Git record"
        );
        Ok(std::str::from_utf8(line)?.to_owned())
    }

    fn full_history(&self, dir: &Path) -> Result<()> {
        ensure!(
            self.git(dir, &["rev-parse", "--is-shallow-repository"])? == b"false\n",
            "shallow repository"
        );
        Ok(())
    }

    fn pack(&self, repo: &Path, base: &str, head: &str, dest: &Path) -> Result<()> {
        let parent = dest.parent().context("missing bundle parent")?;
        let target = NamedTempFile::new_in(parent)?;
        let mut pack = self
            .command(repo)
            .args([
                "bundle",
                "create",
                "--version=2",
                "-",
                &format!("{base}..{BRANCH}"),
            ])
            .stdout(Stdio::piped())
            .spawn()?;
        let written = io::copy(
            &mut pack
                .stdout
                .take()
                .context("missing pack output")?
                .take(MAX_FILE + 1),
            &mut target.as_file(),
        );
        // Drop the pipe first on error or overflow, then reap on every path.
        let status = pack.wait()?;
        let length = written?;
        ensure!(
            (1..=MAX_FILE).contains(&length) && status.success(),
            "bundle creation or size"
        );
        let temp = target.path().to_str().context("invalid staging path")?;
        self.git(repo, &["bundle", "verify", temp])?;
        ensure!(
            self.git(repo, &["bundle", "list-heads", temp])?
                == format!("{head} {BRANCH}\n").as_bytes(),
            "unexpected bundle refs"
        );
        target.as_file().sync_all()?;
        target.persist_noclobber(dest)?;
        File::open(parent)?.sync_all()?;
        Ok(())
    }

    fn fetch(&self, local: &Path, origin: &str, base: &str, output: &Path) -> Result<String> {
        ensure!(oid(base), "invalid base");
        let parent = output.parent().context("missing output directory")?;
        ensure!(
            parent.canonicalize()? == parent
                && output.file_name().is_some()
                && matches!(fs::symlink_metadata(output),Err(e) if e.kind()==io::ErrorKind::NotFound),
            "fresh bundle destination required"
        );
        ensure!(
            local.canonicalize()? == local && local.is_dir(),
            "repository path"
        );
        let root = match self
            .line(local, &["rev-parse", "--is-bare-repository"])?
            .as_str()
        {
            "true" => "--absolute-git-dir",
            "false" => "--show-toplevel",
            _ => anyhow::bail!("unknown repository layout"),
        };
        ensure!(
            Path::new(&self.line(local, &["rev-parse", root])?) == local,
            "repository root mismatch"
        );
        ensure!(
            self.line(
                local,
                &["config", "--local", "--get-all", "remote.origin.url"]
            )? == origin
                && self.line(local, &["remote", "get-url", "--all", "origin"])? == origin,
            "configured origin mismatch"
        );
        self.full_history(local)?;
        let objects = PathBuf::from(self.line(
            local,
            &[
                "rev-parse",
                "--path-format=absolute",
                "--git-path",
                "objects",
            ],
        )?);
        ensure!(
            objects.canonicalize()? == objects && objects.is_dir(),
            "unsafe alternate"
        );
        let temp = Builder::new()
            .prefix("upstream-")
            .permissions(Permissions::from_mode(0o700))
            .tempdir_in(parent)?;
        let dir = temp.path();
        self.git(
            dir,
            &[
                "init",
                "--quiet",
                "--bare",
                "--template=",
                "--initial-branch=unused",
            ],
        )?;
        // Only the trusted cached objects are borrowed. In particular the
        // client's base does not select the remote, refspec or destination.
        fs::write(
            dir.join("objects/info/alternates"),
            format!("{}\n", objects.display()),
        )?;
        ensure!(
            self.git(dir, &["cat-file", "-t", base])? == b"commit\n",
            "unknown base commit"
        );
        self.git(dir, &["update-ref", "refs/relay/base", base])?;
        self.git(
            dir,
            &[
                "fetch",
                "--quiet",
                "--no-tags",
                "--no-write-fetch-head",
                "--no-recurse-submodules",
                "--refmap=",
                "--",
                origin,
                &format!("{BRANCH}:{BRANCH}"),
            ],
        )?;
        let head = self.line(dir, &["rev-parse", "--verify", BRANCH])?;
        let advertised = self.git(
            dir,
            &["ls-remote", "--exit-code", "--refs", "--", origin, BRANCH],
        )?;
        check_head(&head, &advertised)?;
        self.full_history(dir)?;
        ensure!(
            self.git(dir, &["cat-file", "-t", &head])? == b"commit\n",
            "not a commit"
        );
        self.git(dir, &["merge-base", "--is-ancestor", base, &head])?;
        self.git(
            dir,
            &[
                "fsck",
                "--connectivity-only",
                "--no-reflogs",
                "--no-dangling",
                &head,
            ],
        )?;
        if base != head {
            self.pack(dir, base, &head, output)?;
        }
        Ok(head)
    }
}

fn check_head(head: &str, advertised: &[u8]) -> Result<()> {
    ensure!(
        oid(head) && advertised == format!("{head}\t{BRANCH}\n").as_bytes(),
        "upstream moved or returned an ambiguous ref"
    );
    Ok(())
}

pub fn resolve(config: &Config, request: &Request, bundle: &Path) -> Result<String> {
    // Alias selection is checked by Config. SSH itself always contacts GitHub
    // using its pinned host key and the coordinator's local agent.
    let host = config
        .origin
        .strip_prefix("git@")
        .and_then(|s| s.strip_suffix(":vaultic-win/jetstreamer.git"))
        .context("unapproved proxy upstream")?;
    ensure!(
        host.as_bytes()
            .first()
            .is_some_and(u8::is_ascii_alphanumeric)
            && host
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'.' | b'-' | b'_')),
        "unapproved upstream host"
    );
    let agent = PathBuf::from(env::var_os("SSH_AUTH_SOCK").context("coordinator agent required")?);
    let meta = agent.symlink_metadata()?;
    ensure!(
        agent.is_absolute()
            && agent.canonicalize()? == agent
            && meta.file_type().is_socket()
            && meta.uid() == uid(),
        "invalid coordinator agent"
    );
    Transport::GitHub(agent).fetch(&config.repository, &config.origin, &request.base, bundle)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn commit(dir: &Path, parent: Option<&str>, message: &str) -> Result<String> {
        let tree = Transport::Fixture.line(dir, &["hash-object", "-t", "tree", "-w", "--stdin"])?;
        // Use the operator's ordinary configured Git identity, just as the
        // repository tests do. No environment identity or command override.
        let mut cmd = Command::new("/usr/bin/git");
        cmd.current_dir(dir)
            .env_clear()
            .env("HOME", env::var_os("HOME").context("HOME")?)
            .env("PATH", "/usr/bin:/bin")
            .stdin(Stdio::null())
            .args([
                "-c",
                "core.hooksPath=/dev/null",
                "commit-tree",
                &tree,
                "-m",
                message,
            ]);
        if let Some(oid) = parent {
            cmd.args(["-p", oid]);
        }
        let result = cmd.output()?;
        ensure!(
            result.status.success(),
            "check configured Git identity for test repository"
        );
        Ok(std::str::from_utf8(&result.stdout)?.trim_end().to_owned())
    }

    #[test]
    fn advertised_ref_is_exclusive_and_current() {
        let head = "b".repeat(40);
        let row = format!("{head}\t{BRANCH}\n");
        assert!(check_head(&head, row.as_bytes()).is_ok());
        for other in [
            row.repeat(2),
            row.replace("account-updates", "other"),
            row.replace('b', "a"),
            row.replace('\t', " "),
            row.replace('\n', "\r\n"),
        ] {
            assert!(check_head(&head, other.as_bytes()).is_err());
        }
    }

    #[test]
    fn fresh_fetch_keeps_local_refs_and_objects_untouched() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let dir = temp.path().canonicalize()?;
        let server = dir.join("server");
        let cache = dir.join("cache");
        let bundle = dir.join("incremental.bundle");
        let git = Transport::Fixture;
        for repo in [&server, &cache] {
            fs::create_dir(repo)?;
            git.git(repo, &["init", "--bare", "--quiet", "--template="])?;
        }
        let origin = format!("file://{}", server.display());
        let base = commit(&server, None, "Base fixture")?;
        git.git(&server, &["update-ref", BRANCH, &base])?;
        git.git(&cache, &["remote", "add", "origin", &origin])?;
        git.git(&cache, &["fetch", "--no-tags", "origin", BRANCH])?;
        let refs = git.git(&cache, &["show-ref"])?;
        assert_eq!(git.fetch(&cache, &origin, &base, &bundle)?, base);
        assert!(!bundle.exists());
        let head = commit(&server, Some(&base), "Next fixture")?;
        git.git(&server, &["update-ref", BRANCH, &head])?;
        assert_eq!(git.fetch(&cache, &origin, &base, &bundle)?, head);
        assert_eq!(git.git(&cache, &["show-ref"])?, refs);
        assert!(git.git(&cache, &["cat-file", "-e", &head]).is_err());
        let raw = fs::read(&bundle)?;
        assert!(raw.starts_with(format!("# v2 git bundle\n-{base} ").as_bytes()));
        git.git(&cache, &["bundle", "verify", bundle.to_str().unwrap()])?;
        assert!(git.fetch(&cache, &origin, &base, &bundle).is_err());
        assert_eq!(fs::read(&bundle)?, raw);
        Ok(())
    }

    #[test]
    fn rejects_foreign_base_shallow_and_rewritten_origins() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let dir = temp.path().canonicalize()?;
        let server = dir.join("server");
        let cache = dir.join("cache");
        let bundle = dir.join("none.bundle");
        let git = Transport::Fixture;
        for repo in [&server, &cache] {
            fs::create_dir(repo)?;
            git.git(repo, &["init", "--quiet", "--bare", "--template="])?;
        }
        let origin = format!("file://{}", server.display());
        git.git(&cache, &["remote", "add", "origin", &origin])?;
        let base = commit(&cache, None, "Divergent root")?;
        let other = commit(&server, None, "Remote root")?;
        git.git(&server, &["update-ref", BRANCH, &other])?;
        assert!(git.fetch(&cache, &origin, &base, &bundle).is_err());
        assert!(git.fetch(&cache, &origin, "--all", &bundle).is_err());
        assert!(git.fetch(&cache, &origin, &other, &bundle).is_err());
        assert!(git.fetch(&cache, "file:///wrong", &base, &bundle).is_err());
        git.git(&cache, &["fetch", "--depth=1", "origin", BRANCH])?;
        assert!(git.fetch(&cache, &origin, &other, &bundle).is_err());
        assert!(!bundle.exists());
        Ok(())
    }
}
