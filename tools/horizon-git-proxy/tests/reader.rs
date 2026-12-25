//! A disposable repository, real Git SSH argv and the exact two reader commands.
//! Only the coordinator's authenticated, signed response is simulated.
use anyhow::{Context, Result, ensure};
use ed25519_dalek::{Signer, SigningKey};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    os::unix::fs::PermissionsExt,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
const BIN: &str = env!("CARGO_BIN_EXE_horizon-git-proxy");
const REMOTE: &str = "git@github.com:vaultic-win/jetstreamer.git";
const BRANCH: &str = "refs/heads/account-updates";
fn git(p: &Path) -> Command {
    let mut cmd = Command::new("/usr/bin/git");
    cmd.current_dir(p)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("HOME", env::var_os("HOME").unwrap())
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_ALLOW_PROTOCOL", "ssh")
        .args(["-c", "core.hooksPath=/dev/null"])
        .stdin(Stdio::null());
    cmd
}
fn run(cmd: &mut Command) -> Result<String> {
    let o = cmd.output()?;
    ensure!(
        o.status.success(),
        "Git fixture failed {}",
        String::from_utf8_lossy(&o.stderr)
    );
    Ok(String::from_utf8(o.stdout)?.trim().to_owned())
}
fn file(p: &Path, b: &[u8]) -> Result<()> {
    fs::write(p, b)?;
    fs::set_permissions(p, fs::Permissions::from_mode(0o600))?;
    Ok(())
}
fn sha(b: &[u8]) -> String {
    hex::encode(Sha256::digest(b))
}
struct Fixture {
    _tmp: tempfile::TempDir,
    repo: PathBuf,
    config: PathBuf,
    spool: PathBuf,
    base: String,
    head: String,
    bundle: Vec<u8>,
    coordinator: SigningKey,
}
impl Fixture {
    fn new() -> Result<Self> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path().canonicalize()?;
        fs::set_permissions(&dir, fs::Permissions::from_mode(0o700))?;
        let repo = dir.join("repo");
        let spool = dir.join("spool");
        let config = dir.join("client.json");
        for path in [&spool, &repo] {
            fs::create_dir(path)?;
            fs::set_permissions(path, fs::Permissions::from_mode(0o700))?;
        }
        run(git(&repo).args(["init", "--template=", "-b", "account-updates"]))?;
        run(git(&repo).args(["remote", "add", "origin", REMOTE]))?;
        let commit = |message: &str| -> Result<String> {
            file(&repo.join("lib.rs"), message.as_bytes())?;
            run(git(&repo).args(["add", "lib.rs"]))?;
            run(git(&repo).args(["commit", "--no-gpg-sign", "-qm", message]))?;
            run(git(&repo).args(["rev-parse", "HEAD"]))
        };
        commit("initial")?;
        commit("parent")?;
        let base = commit("first")?;
        let origin = dir.join("fixture-upstream");
        run(git(&dir).env("GIT_ALLOW_PROTOCOL", "file").args([
            "clone",
            "-q",
            "--no-local",
            "repo",
            "fixture-upstream",
        ]))?;
        file(&origin.join("lib.rs"), b"second\n")?;
        run(git(&origin).args(["commit", "--no-gpg-sign", "-am", "second"]))?;
        let head = run(git(&origin).args(["rev-parse", "HEAD"]))?;
        run(git(&origin).args([
            "bundle",
            "create",
            "--version=2",
            "../objects.bundle",
            &format!("{base}..{BRANCH}"),
        ]))?;
        let bundle = fs::read(dir.join("objects.bundle"))?;
        let id = dir.join("local");
        run(Command::new(BIN).arg("keygen").arg(&id))?;
        let coord_path = dir.join("coordinator");
        let peer = run(Command::new(BIN).arg("keygen").arg(&coord_path))?;
        let coordinator = SigningKey::from_bytes(&fs::read(coord_path)?.try_into().unwrap());
        file(
            &config,
            &serde_json::to_vec(
                &json!({"role":"client","repository":repo,"origin":REMOTE,"identity":id,"peer":peer,"spool":spool}),
            )?,
        )?;
        for (k, v) in [
            ("ssh.variant", "simple".into()),
            ("protocol.version", "0".into()),
            (
                "core.sshCommand",
                format!("'{}' ssh '{}'", BIN, config.display()),
            ),
        ] {
            run(git(&repo).args(["config", "--local", k, &v]))?;
        }
        Ok(Self {
            _tmp: tmp,
            repo,
            config,
            spool,
            base,
            head,
            bundle,
            coordinator,
        })
    }
    fn exchange(&self, args: &[&str], same: bool) -> Result<String> {
        let mut git = git(&self.repo)
            .env("GIT_CONFIG_GLOBAL", "/dev/null")
            .args(args)
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()?;
        let started = Instant::now();
        let req = loop {
            if git.try_wait()?.is_some() {
                anyhow::bail!(
                    "early client exit: {}",
                    String::from_utf8_lossy(&git.wait_with_output()?.stderr)
                );
            }
            if let Some(dir) = fs::read_dir(&self.spool)?
                .filter_map(Result::ok)
                .map(|e| e.path())
                .find(|p| p.join("request.json").is_file() && !p.join("closed").exists())
            {
                break dir;
            }
            ensure!(
                started.elapsed() < Duration::from_secs(10),
                "request timeout"
            );
            std::thread::sleep(Duration::from_millis(20));
        };
        let raw = fs::read(req.join("request.json"))?;
        let nonce = req
            .file_name()
            .unwrap()
            .to_str()
            .unwrap()
            .strip_prefix("out-")
            .context("bad spool path")?;
        let pending = run(Command::new(BIN).arg("pending").arg(&self.config))?;
        let found: serde_json::Value = serde_json::from_str(&pending)?;
        ensure!(
            found["nonce"] == nonce
                && found["request_sha256"] == sha(&raw)
                && found["base"] == self.base
        );
        let answer = tempfile::tempdir_in(&self.spool)?;
        fs::set_permissions(answer.path(), fs::Permissions::from_mode(0o700))?;
        let bundle = if same {
            None
        } else {
            file(&answer.path().join("objects.bundle"), &self.bundle)?;
            Some(format!(
                r#"{{"size":{},"sha256":"{}"}}"#,
                self.bundle.len(),
                sha(&self.bundle)
            ))
        };
        let head = if same { &self.base } else { &self.head };
        let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
        let body = format!(
            r#"{{"schema":"jetstreamer-git-read-v1","request_sha256":"{}","observed":{now},"head":"{head}","bundle":{}}}"#,
            sha(&raw),
            bundle.as_deref().unwrap_or("null")
        );
        let sig = hex::encode(self.coordinator.sign(body.as_bytes()).to_bytes());
        file(
            &answer.path().join("answer.json"),
            format!(r#"{{"body":{body},"signature":"{sig}"}}"#).as_bytes(),
        )?;
        run(Command::new(BIN)
            .arg("deliver")
            .arg(&self.config)
            .arg(nonce)
            .arg(answer.path()))?;
        let o = git.wait_with_output()?;
        ensure!(
            o.status.success(),
            "client refused {}",
            String::from_utf8_lossy(&o.stderr)
        );
        ensure!(req.join("closed").exists());
        ensure!(run(Command::new(BIN).arg("pending").arg(&self.config))?.is_empty());
        Ok(String::from_utf8(o.stdout)?.trim().to_owned())
    }
}
#[test]
fn fresh_fetch_and_independent_advertisement() -> Result<()> {
    let f = Fixture::new()?;
    let ad = ["ls-remote", "--refs", "--exit-code", "origin", BRANCH];
    let fetch = [
        "fetch",
        "--no-write-fetch-head",
        "--no-tags",
        "--no-recurse-submodules",
        "--refmap=",
        "origin",
        BRANCH,
    ];
    ensure!(f.exchange(&ad, true)? == format!("{}\t{BRANCH}", f.base));
    f.exchange(&fetch, false)?;
    ensure!(f.exchange(&ad, false)? == format!("{}\t{BRANCH}", f.head));
    ensure!(run(git(&f.repo).args(["cat-file", "-t", &f.head]))? == "commit");
    run(git(&f.repo).args(["merge-base", "--is-ancestor", &f.base, &f.head]))?;
    ensure!(run(git(&f.repo).args(["rev-parse", "HEAD"]))? == f.base);
    ensure!(!f.repo.join(".git/FETCH_HEAD").exists());
    ensure!(fs::read_dir(&f.spool)?.count() == 3);
    Ok(())
}

#[test]
fn staged_proposal_authenticates_both_peers_and_never_applies() -> Result<()> {
    let f = Fixture::new()?;
    let root = f.repo.parent().unwrap();
    let coordinator = root.join("reviewer");
    run(git(root).env("GIT_ALLOW_PROTOCOL", "file").args([
        "clone",
        "--no-local",
        "-q",
        "repo",
        "reviewer",
    ]))?;
    fs::set_permissions(&coordinator, fs::Permissions::from_mode(0o700))?;
    run(git(&coordinator).args(["remote", "set-url", "origin", REMOTE]))?;
    let original = fs::read(coordinator.join("lib.rs"))?;
    let spool = root.join("responses");
    fs::create_dir(&spool)?;
    fs::set_permissions(&spool, fs::Permissions::from_mode(0o700))?;
    let cfg = root.join("reviewer.json");
    let client = SigningKey::from_bytes(&fs::read(root.join("local"))?.try_into().unwrap());
    file(
        &cfg,
        &serde_json::to_vec(&json!({
            "role":"coordinator","origin":REMOTE,"repository":coordinator,
            "spool":spool,"identity":root.join("coordinator"),
            "peer":hex::encode(client.verifying_key().as_bytes())
        }))?,
    )?;
    file(&f.repo.join("lib.rs"), b"fn example() {}\n")?;
    run(git(&f.repo).args(["add", "lib.rs"]))?;
    file(&f.repo.join("lib.rs"), b"unstaged text\n")?;
    run(Command::new(BIN).arg("submit").arg(&f.config).arg(&f.base))?;
    ensure!(run(Command::new(BIN).arg("pending").arg(&f.config))?.is_empty());
    let request = fs::read_dir(&f.spool)?.next().unwrap()?.path();
    let nonce = request
        .file_name()
        .unwrap()
        .to_str()
        .unwrap()
        .strip_prefix("out-")
        .unwrap();
    let patch = fs::read(request.join("change.patch"))?;
    ensure!(String::from_utf8_lossy(&patch).contains("fn example()"));
    ensure!(!String::from_utf8_lossy(&patch).contains("unstaged"));
    let exec = |verb: &str| run(Command::new(BIN).arg(verb).arg(&cfg).arg(&request));
    ensure!(exec("respond").is_err());
    exec("review")?;
    ensure!(exec("review").is_err());
    let record = spool.join(format!("review-{nonce}")).join("review.json");
    let review: serde_json::Value = serde_json::from_slice(&fs::read(record)?)?;
    ensure!(review["base"] == f.base && review["paths"] == json!(["lib.rs"]));
    ensure!(review["applied"] == false && review["publication_authorized"] == false);
    ensure!(review["patch"]["sha256"] == sha(&patch));
    ensure!(fs::read(coordinator.join("lib.rs"))? == original);
    ensure!(run(git(&coordinator).args(["status", "--porcelain"]))?.is_empty());
    ensure!(run(git(&coordinator).args(["rev-parse", "HEAD"]))? == f.base);
    Ok(())
}

#[test]
fn depth_two_reader_uses_a_separate_full_cache() -> Result<()> {
    let mut f = Fixture::new()?;
    let root = f.repo.parent().unwrap().to_owned();
    let cache = f.repo.clone();
    let source = format!("file://{}", cache.display());
    run(git(&root).env("GIT_ALLOW_PROTOCOL", "file").args([
        "clone",
        "--no-checkout",
        "--quiet",
        "--depth=2",
        &source,
        "shallow",
    ]))?;
    f.repo = root.join("shallow");
    run(git(&f.repo).args(["remote", "set-url", "origin", REMOTE]))?;
    for option in ["ssh.variant", "protocol.version", "core.sshCommand"] {
        let setting = run(git(&cache).args(["config", "--local", "--get", option]))?;
        run(git(&f.repo).args(["config", "--local", option, &setting]))?;
    }
    let boundary = fs::read(f.repo.join(".git/shallow"))?;
    ensure!(run(git(&f.repo).args(["rev-list", "--count", "HEAD"]))? == "2");
    let fetch = [
        "fetch",
        "--no-write-fetch-head",
        "--no-tags",
        "--no-recurse-submodules",
        "--refmap=",
        "origin",
        BRANCH,
    ];
    f.exchange(&fetch, false)?;
    ensure!(
        f.exchange(
            &["ls-remote", "--refs", "--exit-code", "origin", BRANCH],
            false
        )? == format!("{}\t{BRANCH}", f.head)
    );
    run(git(&f.repo).args(["merge-base", "--is-ancestor", &f.base, &f.head]))?;
    ensure!(fs::read(f.repo.join(".git/shallow"))? == boundary);
    for dir in [&f.repo, &cache] {
        ensure!(run(git(dir).args(["rev-parse", "HEAD"]))? == f.base);
        ensure!(!dir.join(".git/FETCH_HEAD").exists());
    }
    Ok(())
}
