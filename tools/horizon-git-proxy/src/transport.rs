//! Client side of the read-only Git transport. All remote bytes and both
//! commits are authenticated by the caller before entering the quarantine.
use crate::{BRANCH, Config, MAX_FILE};
use anyhow::{Context, Result, ensure};
use std::{
    collections::BTreeSet,
    fs::{self, File, OpenOptions},
    io::{Read, Seek, SeekFrom},
    os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

const REPO: &str = "vaultic-win/jetstreamer.git";
const SERVICE: &str = "git-upload-pack 'vaultic-win/jetstreamer.git'";

fn target(origin: &str, args: &[String]) -> Result<()> {
    let (user_host, repo) = origin.split_once(':').context("invalid proxy origin")?;
    let host = user_host
        .strip_prefix("git@")
        .context("invalid proxy user")?;
    ensure!(
        repo == REPO
            && !host.is_empty()
            && host.len() <= 253
            && host.split('.').all(|s| !s.is_empty()
                && s.len() <= 63
                && !s.starts_with('-')
                && !s.ends_with('-')
                && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')),
        "invalid proxy repository"
    );
    ensure!(args == [user_host, SERVICE], "unsupported Git request");
    Ok(())
}

pub fn check_args(config: &Config, args: &[String]) -> Result<()> {
    target(&config.origin, args)
}

fn oid(text: &str) -> bool {
    text.len() == 40
        && text
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && text.bytes().any(|b| b != b'0')
}

fn git(dir: &Path) -> Command {
    let mut cmd = Command::new("/usr/bin/git");
    cmd.env_clear()
        .current_dir(dir)
        .env("PATH", "/usr/bin:/bin")
        .env("LC_ALL", "C")
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", "/dev/null")
        .env("GIT_TERMINAL_PROMPT", "0")
        .env("GIT_NO_REPLACE_OBJECTS", "1")
        .env("GIT_NO_LAZY_FETCH", "1")
        .env("GIT_ALLOW_PROTOCOL", "")
        .env("GIT_OPTIONAL_LOCKS", "0")
        .args([
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "gc.auto=0",
            "-c",
            "protocol.version=0",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    cmd
}

fn output(mut cmd: Command, args: &[&str]) -> Result<String> {
    let out = cmd.args(args).stdout(Stdio::piped()).output()?;
    ensure!(out.status.success(), "Git {} failed", args[0]);
    Ok(String::from_utf8(out.stdout)?)
}

fn line(cmd: Command, args: &[&str]) -> Result<String> {
    let mut s = output(cmd, args)?;
    ensure!(
        s.pop() == Some('\n') && !s.contains(['\r', '\n', '\0']),
        "ambiguous Git output"
    );
    Ok(s)
}

fn local(repo: &Path, origin: &str) -> Result<(String, PathBuf)> {
    ensure!(
        repo.is_dir() && repo.canonicalize()? == repo,
        "noncanonical repository"
    );
    ensure!(
        line(git(repo), &["rev-parse", "--show-prefix"])?.is_empty()
            && line(git(repo), &["rev-parse", "--is-shallow-repository"])? == "false",
        "expected a complete repository root"
    );
    let raw = output(
        git(repo),
        &["config", "--null", "--get-all", "remote.origin.url"],
    )?;
    ensure!(
        raw == format!("{origin}\0")
            && line(git(repo), &["remote", "get-url", "--all", "origin"])? == origin,
        "Git origin changed or rewritten"
    );
    // Return 1 means no matching settings. Refuse config read errors too.
    ensure!(
        git(repo)
            .args(["config", "--get-regexp", r"^url\..*\.insteadof$"])
            .status()?
            .code()
            == Some(1),
        "URL rewrites are forbidden"
    );
    let base = line(git(repo), &["rev-parse", "--verify", "HEAD"])?;
    ensure!(
        oid(&base) && line(git(repo), &["cat-file", "-t", &base])? == "commit",
        "local base unavailable"
    );
    let path = line(
        git(repo),
        &[
            "rev-parse",
            "--path-format=absolute",
            "--git-path",
            "objects",
        ],
    )?;
    ensure!(!path.contains([':', '"']), "invalid alternate object path");
    let objects = PathBuf::from(path);
    ensure!(
        objects.is_dir() && objects.canonicalize()? == objects,
        "invalid local object store"
    );
    Ok((base, objects))
}

pub fn base(config: &Config) -> Result<String> {
    Ok(local(&config.repository, &config.origin)?.0)
}

// Git inserts a comment derived from the commit subject after each prerequisite.
// Those comments are opaque bytes. Git's parser never sees any of this header.
fn pack_start(bytes: &[u8], base: &str, head: &str) -> Result<(usize, BTreeSet<String>)> {
    let end = bytes
        .windows(2)
        .position(|b| b == b"\n\n")
        .context("missing bundle header")?;
    let at = end + 2;
    ensure!(
        bytes[at..].starts_with(b"PACK") && !bytes[..end].contains(&0),
        "bad bundle frame"
    );
    let mut rows = bytes[..end].split(|b| *b == b'\n');
    match rows.next() {
        Some(b"# v2 git bundle") => (),
        Some(b"# v3 git bundle") => ensure!(
            rows.next() == Some(&b"@object-format=sha1"[..]),
            "unsupported bundle capabilities"
        ),
        _ => anyhow::bail!("unsupported bundle version"),
    }
    let mut prereqs = BTreeSet::new();
    let advertised = format!("{head} {BRANCH}");
    while let Some(row) = rows.next() {
        if row.first() != Some(&b'-') {
            ensure!(
                row == advertised.as_bytes() && rows.next().is_none() && prereqs.contains(base),
                "unexpected bundle refs or missing base"
            );
            return Ok((at, prereqs));
        }
        ensure!(
            row.len() >= 41 && (row.len() == 41 || row[41] == b' '),
            "malformed prerequisite"
        );
        let id = std::str::from_utf8(&row[1..41])?;
        ensure!(
            oid(id) && id != head && prereqs.insert(id.to_owned()),
            "invalid prerequisite"
        );
    }
    anyhow::bail!("missing bundle tip")
}

fn payload(path: &Path, base: &str, head: &str) -> Result<(File, BTreeSet<String>)> {
    ensure!(path.canonicalize()? == path, "noncanonical bundle path");
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == unsafe { libc::geteuid() }
            && m.nlink() == 1
            && m.mode() & 0o022 == 0
            && m.len() <= MAX_FILE,
        "invalid bundle file"
    );
    let mut prefix = Vec::new();
    (&mut file).take(1 << 20).read_to_end(&mut prefix)?;
    let (at, prereqs) = pack_start(&prefix, base, head)?;
    file.seek(SeekFrom::Start(at as u64))?;
    Ok((file, prereqs))
}

struct View {
    directory: tempfile::TempDir,
    objects: PathBuf,
}

impl View {
    fn cmd(&self) -> Command {
        let mut cmd = git(self.directory.path());
        cmd.env("GIT_ALTERNATE_OBJECT_DIRECTORIES", &self.objects);
        cmd
    }

    fn new(
        spool: &Path,
        objects: PathBuf,
        base: &str,
        head: &str,
        bundle: Option<&Path>,
    ) -> Result<Self> {
        ensure!(
            oid(base) && oid(head) && bundle.is_some() == (base != head),
            "inconsistent bundle"
        );
        let m = spool.symlink_metadata()?;
        ensure!(
            spool.canonicalize()? == spool
                && m.is_dir()
                && m.mode() & 0o077 == 0
                && m.uid() == unsafe { libc::geteuid() },
            "non-private proxy spool"
        );
        let directory = tempfile::Builder::new()
            .prefix(".git-view-")
            .tempdir_in(spool)?;
        fs::set_permissions(directory.path(), fs::Permissions::from_mode(0o700))?;
        ensure!(
            git(directory.path())
                .args([
                    "init",
                    "--quiet",
                    "--bare",
                    "--template=",
                    "--initial-branch=account-updates",
                    "--object-format=sha1"
                ])
                .status()?
                .success(),
            "Git quarantine init failed"
        );
        let view = Self { directory, objects };
        if let Some(path) = bundle {
            let (pack, prereqs) = payload(path, base, head)?;
            ensure!(
                view.cmd()
                    .args(["index-pack", "--strict", "--fix-thin", "--stdin"])
                    .stdin(pack)
                    .status()?
                    .success(),
                "incremental pack failed strict checks"
            );
            // Merges may cross the base's history more than once. Validate every
            // prerequisite against the *actual* cut instead of allowing extras.
            let range = format!("^{base}");
            let walk = output(view.cmd(), &["rev-list", "--boundary", head, &range])?;
            let boundary: BTreeSet<_> = walk
                .lines()
                .filter_map(|s| s.strip_prefix('-'))
                .map(str::to_owned)
                .collect();
            ensure!(boundary == prereqs, "bundle boundary mismatch");
        }
        ensure!(
            line(view.cmd(), &["cat-file", "-t", head])? == "commit"
                && view
                    .cmd()
                    .args(["merge-base", "--is-ancestor", base, head])
                    .status()?
                    .success(),
            "non-descendant Git tip"
        );
        ensure!(
            view.cmd()
                .args([
                    "fsck",
                    "--connectivity-only",
                    "--no-reflogs",
                    "--no-dangling",
                    "--no-progress",
                    head
                ])
                .status()?
                .success(),
            "incomplete Git history"
        );
        ensure!(
            view.cmd()
                .args(["update-ref", "--no-deref", BRANCH, head])
                .status()?
                .success()
                && line(view.cmd(), &["symbolic-ref", "HEAD"])? == BRANCH
                && line(
                    view.cmd(),
                    &["for-each-ref", "--format=%(objectname) %(refname)"]
                )? == format!("{head} {BRANCH}"),
            "quarantine ref mismatch"
        );
        Ok(view)
    }
}

pub fn serve(
    config: &Config,
    expected_base: &str,
    head: &str,
    bundle: Option<&Path>,
) -> Result<()> {
    let (base, objects) = local(&config.repository, &config.origin)?;
    ensure!(base == expected_base, "local HEAD moved");
    let view = View::new(&config.spool, objects, &base, head, bundle)?;
    // The only process allowed to communicate with the caller's Git client.
    let status = view
        .cmd()
        .args(["upload-pack", "--strict", "."])
        .stdin(Stdio::inherit())
        .stdout(Stdio::inherit())
        .status()?;
    ensure!(status.success(), "Git read stream failed");
    view.directory.close()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_upload_pack_only() {
        let origin = format!("git@github.com:{REPO}");
        let args = |host: &str, request: &str| [host.to_string(), request.to_string()];
        let valid = args("git@github.com", SERVICE);
        target(&origin, &valid).unwrap();
        target(
            &format!("git@private-alias:{REPO}"),
            &args("git@private-alias", SERVICE),
        )
        .unwrap();
        for bad in [
            args("git@private-alias", SERVICE),
            args(
                "git@github.com",
                "git-receive-pack 'vaultic-win/jetstreamer.git'",
            ),
            args("git@github.com", "git-upload-pack 'other/jetstreamer.git'"),
            args("git@github.com", &format!("{SERVICE}; echo unexpected")),
            args("git@github.com", &format!("{SERVICE}\n")),
            args("-F", SERVICE),
        ] {
            assert!(target(&origin, &bad).is_err());
        }
        for bad in [
            "git@-unsafe",
            "git@a\nb",
            "git@host.",
            "git@host/sub",
            "git@host:22",
            "any@host",
        ] {
            assert!(target(&format!("{bad}:{REPO}"), &args(bad, SERVICE)).is_err());
        }
        let mut extra = valid.to_vec();
        extra.insert(0, "-oProxyCommand=x".to_owned());
        assert!(target(&origin, &extra).is_err());
        assert!(target(&origin, &valid[..1]).is_err());
    }

    #[test]
    fn exact_prerequisites_and_single_target() {
        let old = "a".repeat(40);
        let new = "b".repeat(40);
        let older = "c".repeat(40);
        let text = format!("# v2 git bundle\n-{old} subject\n{new} {BRANCH}\n\nPACK");
        let read = |s: &str| pack_start(s.as_bytes(), &old, &new);
        let (position, set) = read(&text).unwrap();
        assert_eq!(&text[position..], "PACK");
        assert_eq!(set, BTreeSet::from([old.clone()]));
        let merged = text.replace(
            &format!("-{old}"),
            &format!("-{older} second boundary\n-{old}"),
        );
        assert_eq!(read(&merged).unwrap().1.len(), 2);
        assert!(read(&text.replace("v2 git bundle", "v3 git bundle\n@object-format=sha1")).is_ok());
        for bad in [
            text.replace("v2 git bundle", "v3 git bundle\n@object-format=sha256"),
            text.replace("PACK", "FAIL"),
            text.replace("subject", "subject\0"),
            text.replace(BRANCH, "HEAD"),
            text.replace(BRANCH, &format!("{BRANCH}\n{new} HEAD")),
            text.replace(&old, &older),
            text.replace(&old, &(old.clone() + "d")),
            text.replace(&new, &older),
            text.replace(&new, &new.to_uppercase()),
            merged.replace(&older, &old),
        ] {
            assert!(read(&bad).is_err());
        }
    }

    #[test]
    fn missing_changed_or_extraneous_payloads_are_refused() {
        let a = "a".repeat(40);
        let b = "b".repeat(40);
        let missing = Path::new("never-open");
        for (base, head, bundle) in [
            (&a, &a, Some(missing)),
            (&a, &b, None),
            (&a, &"0".repeat(40), Some(missing)),
        ] {
            assert!(View::new(missing, PathBuf::new(), base, head, bundle).is_err());
        }
    }

    #[test]
    fn refuses_noncanonical_payload_or_additional_link() -> Result<()> {
        let d = tempfile::tempdir()?;
        let a = "a".repeat(40);
        let b = "b".repeat(40);
        let path = d.path().join("payload.bundle");
        fs::write(
            &path,
            format!("# v2 git bundle\n-{a} original\n{b} {BRANCH}\n\nPACK"),
        )?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        let mut raw = String::new();
        payload(&path, &a, &b)?.0.read_to_string(&mut raw)?;
        assert_eq!(raw, "PACK");
        let other = d.path().join("symlink");
        std::os::unix::fs::symlink(&path, &other)?;
        assert!(payload(&other, &a, &b).is_err());
        fs::hard_link(&path, d.path().join("extra.link"))?;
        assert!(payload(&path, &a, &b).is_err());
        Ok(())
    }

    fn fixture_commit(repo: &Path, message: &str) -> Result<String> {
        // Only commits in the disposable fixture inherit the user's Git config.
        // Don't substitute an identity or touch a configured signing agent.
        let home = std::env::var_os("HOME").context("fixture needs configured Git identity")?;
        let command = || {
            let mut cmd = git(repo);
            cmd.env_remove("GIT_CONFIG_GLOBAL").env("HOME", &home);
            cmd
        };
        for setting in ["user.name", "user.email"] {
            ensure!(
                command()
                    .args(["config", "--get", setting])
                    .status()?
                    .success(),
                "fixture needs Git user.name and user.email in the active user's configuration"
            );
        }
        ensure!(
            command()
                .args(["commit", "--no-gpg-sign", "--allow-empty", "-m", message])
                .status()?
                .success(),
            "fixture commit failed"
        );
        line(git(repo), &["rev-parse", "HEAD"])
    }

    #[test]
    fn quarantine_checks_real_bundle_and_advertises_only_the_signed_ref() -> Result<()> {
        let root = tempfile::tempdir()?;
        let dir = root.path();
        fs::set_permissions(dir, fs::Permissions::from_mode(0o700))?;
        let source = dir.join("source");
        let client = dir.join("client");
        let archive = dir.join("step.bundle");
        let origin = format!("git@github.com:{REPO}");
        output(
            git(dir),
            &[
                "init",
                "--quiet",
                "--template=",
                "--initial-branch=account-updates",
                "source",
            ],
        )?;
        let a = fixture_commit(&source, "Initial proxy fixture")?;
        let mut clone = git(dir);
        clone.env("GIT_ALLOW_PROTOCOL", "file");
        output(
            clone,
            &[
                "clone",
                "--quiet",
                "--no-hardlinks",
                "--template=",
                "--local",
                "source",
                "client",
            ],
        )?;
        output(git(&client), &["remote", "set-url", "origin", &origin])?;
        output(
            git(&client),
            &["update-ref", "refs/heads/private-control", &a],
        )?;
        let (current, objects) = local(&client, &origin)?;
        assert_eq!(current, a);
        let same = View::new(dir, objects.clone(), &a, &a, None)?;
        assert_eq!(line(same.cmd(), &["rev-parse", "HEAD"])?, a);
        let old_refs = output(git(&client), &["show-ref"])?;
        let b = fixture_commit(&source, "New proxy fixture")?;
        output(
            git(&source),
            &[
                "bundle",
                "create",
                archive.to_str().unwrap(),
                BRANCH,
                &format!("^{a}"),
            ],
        )?;
        fs::set_permissions(&archive, fs::Permissions::from_mode(0o600))?;
        let view = View::new(dir, objects.clone(), &a, &b, Some(&archive))?;
        let advert = output(
            view.cmd(),
            &["upload-pack", "--strict", "--advertise-refs", "."],
        )?;
        assert!(advert.contains(&format!("{b} HEAD\0")));
        assert!(advert.contains(&format!("{b} {BRANCH}\n")));
        assert!(!advert.contains("private-control") && !advert.contains(&a));
        assert!(output(git(&client), &["cat-file", "-t", &b]).is_err());
        assert_eq!(output(git(&client), &["show-ref"])?, old_refs);
        assert!(View::new(dir, objects.clone(), &b, &a, Some(&archive)).is_err());
        let mut broken = fs::read(&archive)?;
        *broken.last_mut().unwrap() ^= 1;
        fs::write(&archive, broken)?;
        assert!(View::new(dir, objects, &a, &b, Some(&archive)).is_err());
        output(
            git(&client),
            &["config", "url.git@other:.insteadOf", "git@github.com:"],
        )?;
        assert!(local(&client, &origin).is_err());
        Ok(())
    }
}
