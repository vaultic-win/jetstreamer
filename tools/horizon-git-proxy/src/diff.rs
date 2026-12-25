//! Staged source diffs only. Incoming bytes are never applied to the real checkout.
//! The author and reviewer still need to inspect the full patch before sharing or landing it.
use crate::{Config, MAX_FILE};
use anyhow::{Context, Result, ensure};
use std::{
    fs::{self, File, Permissions},
    io::Read,
    os::unix::fs::{OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};
use tempfile::TempDir;

const MAX_PATHS: usize = 256;
const INDEX_LIMIT: u64 = 128 << 20;

fn git(repo: &Path) -> Command {
    let mut cmd = Command::new("/usr/bin/git");
    cmd.current_dir(repo)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("LC_ALL", "C")
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", "/dev/null")
        .env("GIT_ATTR_NOSYSTEM", "1")
        .env("GIT_NO_REPLACE_OBJECTS", "1")
        .env("GIT_OPTIONAL_LOCKS", "0")
        .env("GIT_ALLOW_PROTOCOL", "")
        .env("GIT_TERMINAL_PROMPT", "0")
        .args([
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    cmd
}

// Suppress Git diagnostics containing repository data and limit output before buffering.
fn capture(cmd: &mut Command, limit: u64) -> Result<Vec<u8>> {
    let mut child = cmd.spawn()?;
    let mut out = Vec::new();
    let read = child
        .stdout
        .take()
        .unwrap()
        .take(limit + 1)
        .read_to_end(&mut out);
    if read.is_err() || out.len() as u64 > limit {
        let _ = child.kill();
    }
    let status = child.wait()?;
    read?;
    ensure!(out.len() as u64 <= limit, "Git diff limit exceeded");
    ensure!(status.success(), "isolated Git diff check failed");
    Ok(out)
}

fn line(repo: &Path, args: &[&str]) -> Result<String> {
    let mut bytes = capture(git(repo).args(args), 8192)?;
    ensure!(
        bytes.pop() == Some(b'\n') && !bytes.contains(&b'\n'),
        "unexpected Git answer"
    );
    Ok(String::from_utf8(bytes)?)
}

fn local_file(repo: &Path, name: &str) -> Result<PathBuf> {
    let path = PathBuf::from(line(
        repo,
        &["rev-parse", "--path-format=absolute", "--git-path", name],
    )?);
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "indirect Git path"
    );
    Ok(path)
}

fn at_base(repo: &Path, base: &str) -> Result<()> {
    ensure!(
        repo.is_absolute() && repo.canonicalize()? == repo,
        "indirect repository"
    );
    ensure!(crate::oid(base), "invalid base");
    ensure!(
        line(repo, &["rev-parse", "--verify", "HEAD"])? == base,
        "checkout moved from requested base"
    );
    Ok(())
}

// Both sides use a new bare repository. The actual object store is read through an
// alternate. Git can only write the disposable index and disposable object store.
struct Scratch(TempDir);

impl Scratch {
    fn new(repo: &Path, base: &str) -> Result<Self> {
        at_base(repo, base)?;
        let objects = local_file(repo, "objects")?;
        let root = tempfile::tempdir()?;
        fs::set_permissions(root.path(), Permissions::from_mode(0o700))?;
        capture(
            git(root.path()).args([
                "init",
                "-q",
                "--bare",
                "--template=",
                "--object-format=sha1",
            ]),
            0,
        )?;
        let src = objects.to_str().context("non-UTF8 object path")?;
        ensure!(!src.contains(['\n', '\r']), "invalid object path");
        fs::write(
            root.path().join("objects/info/alternates"),
            format!("{src}\n"),
        )?;
        ensure!(
            line(root.path(), &["cat-file", "-t", base])? == "commit",
            "base is not a commit"
        );
        Ok(Self(root))
    }

    fn canonical(&self, base: &str) -> Result<(Vec<String>, Vec<u8>)> {
        let common = [
            "diff",
            "--cached",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "--no-renames",
        ];
        let stats = capture(
            git(self.0.path())
                .args(common)
                .args(["--raw", "-z", "--no-abbrev", base, "--"]),
            1 << 20,
        )?;
        let paths = checked_paths(&stats)?;
        let patch = capture(
            git(self.0.path())
                .args(common)
                .args(["--binary", "--full-index", base, "--"]),
            MAX_FILE,
        )?;
        check_source(&patch)?;
        Ok((paths, patch))
    }
}

fn checked_paths(stats: &[u8]) -> Result<Vec<String>> {
    let rows = stats.strip_suffix(&[0]).context("no staged changes")?;
    let mut entries = std::str::from_utf8(rows)?.split('\0');
    let mut paths = Vec::new();
    let (mut added, mut deleted) = (false, false);
    while let Some(row) = entries.next() {
        ensure!(paths.len() < MAX_PATHS, "too many changed paths");
        let path = entries.next().context("missing path")?;
        let cols: Vec<_> = row.split(' ').collect();
        match cols.as_slice() {
            [":100644", "100644", _, _, "M"] | [":100755", "100755", _, _, "M"] => (),
            [":000000", "100644", _, _, "A"] => added = true,
            [":100644" | ":100755", "000000", _, _, "D"] => deleted = true,
            _ => anyhow::bail!("unsupported staged change or file mode"),
        }
        // Treat ambiguous delete-plus-add combinations as possible renames.
        ensure!(!(added && deleted), "separate additions from deletions");
        ensure!(source_path(path), "path is outside the source policy");
        paths.push(path.to_owned());
    }
    Ok(paths)
}

fn source_path(name: &str) -> bool {
    let ok = name.split('/').all(|part| {
        !part.is_empty()
            && part.len() <= 255
            && !part.starts_with(['.', '-'])
            && part
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"._-".contains(&b))
    });
    let lower = name.to_ascii_lowercase();
    ok && name.len() <= 1024
        && ![
            "credential",
            "password",
            "secret",
            "id_rsa",
            "id_ed25519",
            "private_key",
            "private-key",
            "token.",
            "keyring",
            "keystore",
        ]
        .iter()
        .any(|term| lower.contains(term))
        && (Path::new(name)
            .file_name()
            .is_some_and(|p| p == "Cargo.lock")
            || matches!(
                lower.rsplit_once('.').map(|p| p.1),
                Some(
                    "rs" | "toml"
                        | "md"
                        | "py"
                        | "sh"
                        | "js"
                        | "ts"
                        | "css"
                        | "html"
                        | "c"
                        | "h"
                        | "cpp"
                        | "yml"
                        | "yaml"
                        | "proto"
                        | "sql"
                )
            ))
}

fn check_source(patch: &[u8]) -> Result<()> {
    ensure!(
        patch.starts_with(b"diff --git ") && !patch.contains(&0),
        "expected a source patch"
    );
    // This catches recognizable accidents. Never rely on it to declassify arbitrary files.
    for row in std::str::from_utf8(patch)?.lines() {
        ensure!(
            row != "GIT binary patch" && !row.starts_with("Binary files "),
            "binary diff refused"
        );
        let lower = row.to_ascii_lowercase();
        ensure!(
            !(lower.contains("-----begin ") && lower.contains("private key-----"))
                && ![
                    "github_pat_",
                    "ghp_",
                    "ghs_",
                    "aws_secret_access_key=",
                    "horizon_secret_access_key=",
                    "authorization: bearer ",
                    "://oauth2:"
                ]
                .iter()
                .any(|s| lower.contains(s)),
            "possible credential in source patch"
        );
    }
    Ok(())
}

fn read_index(path: &Path) -> Result<Vec<u8>> {
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let info = file.metadata()?;
    ensure!(
        info.is_file() && info.len() > 0 && info.len() <= INDEX_LIMIT,
        "invalid index size or type"
    );
    let mut bytes = Vec::new();
    file.take(INDEX_LIMIT + 1).read_to_end(&mut bytes)?;
    ensure!(bytes.len() as u64 == info.len(), "index length changed");
    Ok(bytes)
}

fn check_origin(config: &Config) -> Result<()> {
    let repo = &config.repository;
    ensure!(
        line(repo, &["remote", "get-url", "origin"])? == config.origin
            && line(repo, &["config", "--get-all", "remote.origin.url"])? == config.origin,
        "repository origin drift"
    );
    Ok(())
}

pub fn export(config: &Config, base: &str, output: &Path) -> Result<()> {
    check_origin(config)?;
    export_staged(&config.repository, base, output)
}

fn export_staged(repo: &Path, base: &str, output: &Path) -> Result<()> {
    let scratch = Scratch::new(repo, base)?;
    let index = local_file(repo, "index")?;
    let staged = read_index(&index)?;
    fs::write(scratch.0.path().join("index"), &staged)?;
    let (_, patch) = scratch.canonical(base)?;
    at_base(repo, base)?;
    ensure!(read_index(&index)? == staged, "index changed during export");
    crate::put(output, &patch)
}

pub fn review(
    config: &Config,
    base: &str,
    input: &Path,
    authenticated: &[u8],
) -> Result<Vec<String>> {
    check_origin(config)?;
    review_at(&config.repository, base, input, authenticated)
}

fn review_at(repo: &Path, base: &str, input: &Path, authenticated: &[u8]) -> Result<Vec<String>> {
    let patch = crate::read(input, MAX_FILE)?;
    ensure!(patch == authenticated, "signed patch changed before review");
    check_source(&patch)?;
    let scratch = Scratch::new(repo, base)?;
    let work = scratch.0.path();
    let path = work.join("proposal.diff");
    fs::write(&path, &patch)?;
    capture(git(work).args(["read-tree", base]), 0)?;
    for check in [true, false] {
        let mut cmd = git(work);
        cmd.args(["apply", "--cached", "--whitespace=nowarn"]);
        if check {
            cmd.arg("--check");
        }
        capture(cmd.arg("--").arg(&path), 0)?;
    }
    let (paths, canonical) = scratch.canonical(base)?;
    ensure!(canonical == patch, "noncanonical or misleading patch");
    ensure!(
        crate::read(input, MAX_FILE)? == authenticated,
        "signed patch changed during review"
    );
    at_base(repo, base)?;
    Ok(paths)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{env, os::unix::fs::symlink};

    fn fixture() -> Result<(TempDir, String)> {
        let temp = tempfile::tempdir()?;
        let root = temp.path();
        fs::set_permissions(root, Permissions::from_mode(0o700))?;
        let repo = root.join("repo");
        fs::create_dir(&repo)?;
        capture(git(&repo).args(["init", "--template=", "-q"]), 0)?;
        fs::write(repo.join("lib.rs"), "old\n")?;
        capture(git(&repo).args(["add", "lib.rs"]), 0)?;
        // Use the invoking user's normal Git identity for the disposable test checkout.
        capture(
            git(&repo)
                .env_remove("GIT_CONFIG_GLOBAL")
                .env("HOME", env::var_os("HOME").context("HOME")?)
                .args([
                    "commit",
                    "--no-gpg-sign",
                    "-q",
                    "-m",
                    "Source review fixture",
                ]),
            0,
        )?;
        let base = line(&repo, &["rev-parse", "HEAD"])?;
        Ok((temp, base))
    }

    #[test]
    fn only_staged_diff_round_trips_without_touching_real_objects_or_index() -> Result<()> {
        let (temp, base) = fixture()?;
        let repo = temp.path().join("repo");
        let input = temp.path().join("patch");
        fs::write(repo.join("lib.rs"), "staged\n")?;
        capture(git(&repo).args(["add", "lib.rs"]), 0)?;
        fs::write(repo.join("lib.rs"), "local only\n")?;
        fs::write(repo.join("untracked.rs"), "untracked\n")?;
        let src = repo.join(".git/index");
        let index = fs::read(&src)?;
        let oid = line(&repo, &["rev-parse", ":lib.rs"])?;
        export_staged(&repo, &base, &input)?;
        let bytes = fs::read(&input)?;
        let text = std::str::from_utf8(&bytes)?;
        assert!(
            text.contains("+staged") && !text.contains("local only") && !text.contains("untracked")
        );
        assert!(export_staged(&repo, &base, &input).is_err());
        assert_eq!(fs::read(&src)?, index);
        assert_eq!(fs::read_to_string(repo.join("lib.rs"))?, "local only\n");
        // Simulate a review host without the newly staged blob.
        let review = temp.path().join("review");
        fs::create_dir(&review)?;
        capture(git(&review).args(["init", "--template=", "-q"]), 0)?;
        capture(
            git(&review)
                .env("GIT_ALLOW_PROTOCOL", "file")
                .args(["fetch", "-q", "--no-tags"])
                .arg(&repo)
                .arg(&base),
            0,
        )?;
        capture(git(&review).args(["update-ref", "HEAD", &base]), 0)?;
        assert_eq!(review_at(&review, &base, &input, &bytes)?, ["lib.rs"]);
        assert!(line(&review, &["cat-file", "-t", &oid]).is_err());
        assert!(!review.join(".git/index").exists() && !review.join("lib.rs").exists());
        assert!(review_at(&review, &"b".repeat(40), &input, &bytes).is_err());
        assert!(review_at(&review, &base, &input, b"wrong signed bytes").is_err());
        let forged = [bytes.as_slice(), b"ignored trailer\n"].concat();
        fs::write(&input, &forged)?;
        assert!(review_at(&review, &base, &input, &forged).is_err());
        fs::write(&input, &bytes)?;
        let alias = temp.path().join("alias");
        symlink(&input, &alias)?;
        assert!(review_at(&review, &base, &alias, &bytes).is_err());
        Ok(())
    }

    #[test]
    fn empty_index_symlink_binary_and_edits_to_mode_are_refused() -> Result<()> {
        let (temp, base) = fixture()?;
        let repo = temp.path().join("repo");
        let patch = temp.path().join("proposal");
        assert!(export_staged(&repo, &base, &patch).is_err());
        symlink("lib.rs", repo.join("other.rs"))?;
        capture(git(&repo).args(["add", "other.rs"]), 0)?;
        assert!(export_staged(&repo, &base, &patch).is_err());
        capture(git(&repo).args(["read-tree", &base]), 0)?;
        capture(git(&repo).args(["update-index", "--chmod=+x", "lib.rs"]), 0)?;
        assert!(export_staged(&repo, &base, &patch).is_err());
        fs::write(repo.join("lib.rs"), b"x\0y")?;
        capture(git(&repo).args(["add", "lib.rs"]), 0)?;
        assert!(export_staged(&repo, &base, &patch).is_err());
        assert!(!patch.exists());
        Ok(())
    }

    #[test]
    fn paths_tokens_traversal_and_rename_are_refused() {
        for bad in [
            ".git/config.toml",
            "../a.rs",
            "a/../lib.rs",
            "a//lib.rs",
            "/lib.rs",
            "\nlib.rs",
            "-lib.rs",
            "a b.rs",
            "token.json",
            "secrets.rs",
            "id_rsa",
            "a/private_key.pem",
            "auth.env",
        ] {
            assert!(!source_path(bad), "{bad}");
        }
        assert!(
            checked_paths(b":100644 000000 a b D\0a.rs\0:000000 100644 a b A\0b.rs\0").is_err()
        );
        assert!(checked_paths(b":100644 100644 a b R100\0a.rs\0b.rs\0").is_err());
        for token in [
            "-----BEGIN PRIVATE KEY-----",
            "ghp_abcdef",
            "authorization: Bearer example",
        ] {
            assert!(
                check_source(format!("diff --git a/a.rs b/a.rs\n+{token}\n").as_bytes()).is_err()
            );
        }
    }
}
