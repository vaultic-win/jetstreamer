//! A repair owns one file in an exported snapshot. The remote is the only
//! shared serialization point. Never update a checkout or use a force push.
use super::{
    Advice, Config, capture, capture_source, check, goal::Focus, session, validate_advice,
};
use crate::state::sha;
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    env, fs,
    os::unix::fs::{DirBuilderExt, FileTypeExt, MetadataExt},
    path::{Path, PathBuf},
    process::Command,
    sync::atomic::{AtomicBool, Ordering},
    time::Instant,
};

const REMOTE: &str = "git@github-matt-vaultic:vaultic-win/jetstreamer.git";
const BASE: &str = "account-updates";
const FETCH: &[&str] = &[
    "fetch",
    "--no-tags",
    "--no-write-fetch-head",
    "--no-auto-maintenance",
    "--no-recurse-submodules",
];
const REMOTE_REF: &str = "refs/verify/account-updates";

/// Apply the change from base to proposed to a concurrent writer's version.
/// A clean output equal to current means the change is already present.
pub(super) fn integrate(
    dir: &Path,
    base: &str,
    current: &str,
    proposed: &str,
    cancel: &AtomicBool,
    deadline: Instant,
) -> Result<Option<String>> {
    ensure!(
        !cancel.load(Ordering::Acquire) && Instant::now() < deadline,
        "content merge interrupted"
    );
    let scratch = tempfile::Builder::new()
        .prefix("integrate-")
        .tempdir_in(dir)?;
    let root = scratch.path();
    for (name, text) in [("base", base), ("current", current), ("proposed", proposed)] {
        ensure!(
            text.len() <= 1 << 20 && !text.contains('\0'),
            "invalid merge input"
        );
        fs::write(root.join(name), text)?;
    }
    // capture bounds stdout, suppresses stderr and rejects nonzero exits.
    // Keep Git's conflict count separate so only a clean file is returned.
    // All shell text and arguments are constants. Never trim the source.
    let mut cmd = session::command("/bin/sh", root);
    cmd.env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", "/dev/null")
        .env("GIT_CEILING_DIRECTORIES", dir)
        .env("GIT_ALLOW_PROTOCOL", "")
        .args([
            "-c",
            r#"/usr/bin/git merge-file -p current base proposed
printf '%s' "$?" > status"#,
        ]);
    let seconds = deadline
        .saturating_duration_since(Instant::now())
        .as_secs()
        .min(10);
    ensure!(seconds > 0, "content merge timed out");
    let output = capture_source(cmd, vec![], seconds, cancel)?;
    ensure!(
        !cancel.load(Ordering::Acquire) && Instant::now() < deadline,
        "content merge interrupted"
    );
    match fs::read_to_string(root.join("status"))?.parse::<i32>()? {
        0 => Ok(Some(String::from_utf8(output)?)),
        1..=127 if !output.is_empty() => Ok(None),
        _ => anyhow::bail!("content merge failed"),
    }
}

fn oid(s: &str) -> Result<&str> {
    ensure!(
        s.len() == 40
            && s.bytes()
                .all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c)),
        "invalid Git object id"
    );
    Ok(s)
}

pub(super) struct Gate<'a> {
    cfg: &'a Config,
    dir: &'a Path,
    socket: PathBuf,
    #[cfg(test)]
    local: Option<PathBuf>,
    cancel: &'a AtomicBool,
    deadline: Instant,
}

impl Gate<'_> {
    fn cmd(&self, path: &str) -> Command {
        session::command(path, self.dir)
    }

    fn run(&self, cmd: Command, input: &[u8]) -> Result<String> {
        let budget = self
            .deadline
            .saturating_duration_since(Instant::now())
            .as_secs()
            .min(90);
        ensure!(
            budget > 0 && !self.cancel.load(Ordering::Relaxed),
            "merge gate stopped"
        );
        let bytes = capture(cmd, input.to_vec(), budget, self.cancel)
            .map_err(|_| anyhow::anyhow!("merge command unavailable"))?;
        Ok(std::str::from_utf8(&bytes)
            .context("invalid merge response")?
            .trim_end_matches('\n')
            .into())
    }

    fn git_command(&self) -> Command {
        let mut cmd = self.cmd("/usr/bin/git");
        cmd.env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_CONFIG_GLOBAL", "/dev/null")
            .env("GIT_TERMINAL_PROMPT", "0")
            .env("GIT_NO_REPLACE_OBJECTS", "1")
            .env("GIT_NO_LAZY_FETCH", "1")
            .env("GIT_ALLOW_PROTOCOL", "")
            .env("GIT_INDEX_FILE", self.dir.join("index"))
            .args([
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "user.useConfigOnly=true",
                "-c",
                "commit.gpgSign=false",
                "-c",
                "gc.auto=0",
            ]);
        cmd
    }

    fn git(&self, args: &[&str], input: &[u8]) -> Result<String> {
        let mut cmd = self.git_command();
        match args[0] {
            // Keep the source repository's configured identity. Write the
            // proposal commit into the disposable object store only.
            "commit-tree" => {
                cmd.current_dir(&self.cfg.repo)
                    .env("HOME", "/home/ubuntu")
                    .env_remove("GIT_CONFIG_NOSYSTEM")
                    .env_remove("GIT_CONFIG_GLOBAL")
                    .env("GIT_OBJECT_DIRECTORY", self.dir.join("objects"));
            }
            "fetch" | "push" => {
                #[cfg(test)]
                if self.local.is_some() {
                    cmd.env("GIT_ALLOW_PROTOCOL", "file").args(args);
                    return self.run(cmd, input);
                }
                cmd.env("GIT_ALLOW_PROTOCOL", "ssh")
                    .env("SSH_AUTH_SOCK", &self.socket)
                    .env(
                        "GIT_SSH_COMMAND",
                        "/usr/bin/ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10",
                    );
            }
            _ => {}
        }
        cmd.args(args);
        self.run(cmd, input)
    }

    fn snapshot(&self, name: &str) -> Result<()> {
        let base = oid(&self.cfg.revision)?;
        let source = &self.cfg.repo;
        ensure!(
            source.is_absolute() && source.canonicalize()? == *source,
            "invalid source repository"
        );
        self.git(
            &[
                "init",
                "--bare",
                "--template=",
                &format!("--initial-branch={name}"),
                ".",
            ],
            &[],
        )?;
        // A direct fetch copies the pinned snapshot, including the unchanged
        // blobs. Scratch borrows neither a path nor an inode from the source.
        let mut fetch = self.git_command();
        fetch
            .env("GIT_ALLOW_PROTOCOL", "file")
            .args(FETCH)
            .args(["--depth=1", "--"])
            .arg(source)
            .arg(format!("{base}:refs/heads/{name}"));
        self.run(fetch, &[])?;
        ensure!(
            self.git(&["cat-file", "-t", base], &[])? == "commit",
            "expected pinned commit"
        );
        Ok(())
    }

    pub(super) fn tree(&self, base: &str, file: &str, candidate: &str) -> Result<String> {
        let old = self.git(&["ls-tree", base, "--", file], &[])?;
        ensure!(
            old.starts_with("100644 blob ") && old.ends_with(&format!("\t{file}")),
            "expected regular file"
        );
        let blob = self.git(
            &["hash-object", "-w", "--stdin", "--no-filters"],
            candidate.as_bytes(),
        )?;
        let entry = format!("100644 blob {}\t{file}", oid(&blob)?);
        ensure!(old != entry, "unchanged proposal");
        self.git(&["read-tree", base], &[])?;
        self.git(&["update-index", "--cacheinfo", "100644", &blob, file], &[])?;
        let tree = self.git(&["write-tree"], &[])?;
        oid(&tree)?;
        Ok(tree)
    }

    pub(super) fn new<'a>(
        cfg: &'a Config,
        dir: &'a Path,
        cancel: &'a AtomicBool,
        deadline: Instant,
    ) -> Result<Gate<'a>> {
        let socket = env::var_os("SSH_AUTH_SOCK")
            .map(PathBuf::from)
            .context("no SSH agent")?;
        ensure!(
            socket.is_absolute()
                && fs::symlink_metadata(&socket).is_ok_and(
                    |m| m.file_type().is_socket() && m.uid() == unsafe { libc::geteuid() }
                ),
            "invalid SSH agent"
        );
        let gate = Gate {
            cfg,
            dir,
            socket,
            cancel,
            deadline,
            #[cfg(test)]
            local: None,
        };
        let mut agent = gate.cmd("/usr/bin/ssh-add");
        agent.env("SSH_AUTH_SOCK", &gate.socket).arg("-l");
        ensure!(!gate.run(agent, &[])?.is_empty(), "no SSH identity");
        Ok(gate)
    }

    fn remote(&self) -> &str {
        #[cfg(test)]
        if let Some(local) = &self.local {
            return local.to_str().unwrap();
        }
        REMOTE
    }

    /// Fetch only account-updates, negotiating from the local shallow copy.
    /// Do not cap the number of intervening epochs at an arbitrary depth.
    pub(super) fn start(&self) -> Result<String> {
        self.snapshot("source")?;
        let tip = self.fetch()?;
        self.ancestor(&self.cfg.revision, &tip)?;
        Ok(tip)
    }
    fn fetch(&self) -> Result<String> {
        let spec = format!("refs/heads/{BASE}:{REMOTE_REF}");
        let mut args = FETCH.to_vec();
        args.extend(["--", self.remote(), spec.as_str()]);
        self.git(&args, &[])?;
        let tip = self.git(&["rev-parse", "--verify", REMOTE_REF], &[])?;
        Ok(oid(&tip)?.to_owned())
    }
    fn ancestor(&self, base: &str, tip: &str) -> Result<()> {
        self.git(&["merge-base", "--is-ancestor", oid(base)?, oid(tip)?], &[])?;
        Ok(())
    }

    pub(super) fn source(&self, tip: &str, file: &str) -> Result<String> {
        let read = |rev: &str, path: &str| self.git(&["ls-tree", rev, "--", path], &[]);
        let rules = read(&self.cfg.revision, super::RULES)?;
        ensure!(
            !rules.is_empty() && rules == read(oid(tip)?, super::RULES)?,
            "changed production rules"
        );
        let entry = read(tip, file)?;
        ensure!(
            entry.starts_with("100644 blob ") && entry.ends_with(&format!("\t{file}")),
            "unexpected source mode"
        );
        let mut cmd = self.git_command();
        cmd.args(["cat-file", "blob", &format!("{tip}:{file}")]);
        let bytes = capture_source(
            cmd,
            vec![],
            self.deadline
                .saturating_duration_since(Instant::now())
                .as_secs()
                .min(10),
            self.cancel,
        )?;
        Ok(String::from_utf8(bytes)?)
    }

    pub(super) fn export(&self, dir: &Path, file: &str, candidate: &str) -> Result<()> {
        fs::DirBuilder::new().mode(0o700).create(dir)?;
        let mut cmd = self.git_command();
        cmd.env("GIT_WORK_TREE", dir).args([
            "checkout-index",
            "--all",
            &format!("--prefix={}/", dir.display()),
        ]);
        self.run(cmd, &[])?;
        ensure!(
            dir.join(file).canonicalize()? == dir.join(file)
                && fs::read(dir.join(file))? == candidate.as_bytes(),
            "export mismatch"
        );
        Ok(())
    }

    fn commit(&self, tree: &str, parents: &[&str], subject: &str) -> Result<Commit> {
        let mut args = vec!["commit-tree", oid(tree)?];
        for p in parents {
            args.extend(["-p", oid(p)?]);
        }
        args.extend(["-m", subject]);
        let id = self.git(&args, &[])?;
        let raw = self.git(&["cat-file", "commit", oid(&id)?], &[])? + "\n";
        let commit = Commit { id, raw };
        commit.validate(self, tree, parents, subject)?;
        Ok(commit)
    }

    /// This is the write-ahead record. The next lane poll gets it only after
    /// the SQLite transaction commits. No worktree or Git index must survive.
    pub(super) fn seal(&self, plan: Tested) -> Result<Intent> {
        ensure!(
            plan.checks["permanent_fix_review"] == true,
            "missing permanent fix review"
        );
        let (subject, title) = plan.titles()?;
        let head = self.commit(&plan.tree, &[&plan.tip], &subject)?;
        let merge = self.commit(&plan.tree, &[&plan.tip, &head.id], &title)?;
        Ok(Intent { plan, head, merge })
    }

    /// Recreate the exact two tested objects after a restart. An interrupted
    /// push is reconciled by ancestry before any retry, even if another
    /// machine has appended commits in the meantime.
    pub(super) fn finish(
        &self,
        tip: &str,
        epoch: u64,
        focus: Focus,
        original: &str,
        intent: &Intent,
        authorize: impl FnOnce() -> Result<bool>,
    ) -> Result<Value> {
        let Tested {
            tip: base,
            tree,
            edit,
            candidate_sha256,
            ..
        } = &intent.plan;
        let file = focus.source().0;
        ensure!(focus.for_epoch(epoch), "foreign runtime in merge intent");
        ensure!(
            intent.plan.epoch == epoch
                && intent.plan.source == self.cfg.revision
                && intent.plan.file == file
                && intent.plan.proposal_sha256 == original,
            "foreign merge intent"
        );
        self.ancestor(base, tip)?;
        let input = self.source(base, file)?;
        validate_advice(edit)?;
        let candidate = check(edit, &input, focus.snippet(&input)?)?.context("empty merge")?;
        ensure!(
            sha(&candidate) == *candidate_sha256
                && !super::super::checks::denies_change(file, &input, &candidate)
                && self.tree(base, file, &candidate)? == *tree,
            "merge tree changed"
        );
        let (subject, title) = intent.plan.titles()?;
        intent.head.validate(self, tree, &[base], &subject)?;
        intent
            .merge
            .validate(self, tree, &[base, &intent.head.id], &title)?;
        let merge = &intent.merge.id;
        let mut remote_tip = tip.to_owned();
        if tip == base {
            // Old receipts can prove a push already happened, but cannot
            // authorize a new write without the independent permanence check.
            if intent.plan.checks["permanent_fix_review"] != true {
                return Ok(json!({"status":"rejected", "reason":"missing permanent fix review"}));
            }
            // The sole write is a normal, non-forced update to the fixed ref.
            // A concurrent writer makes this a non-fast-forward. Git also
            // compares the advertised old OID atomically at receive-pack.
            let spec = format!("{merge}:refs/heads/{BASE}");
            // Read-only reconciliation of a lost response remains possible
            // even after the diagnostic closes. Never start a stale write.
            if !authorize()? {
                return Ok(
                    json!({"status":"rejected", "reason":"repair superseded or validation expired"}),
                );
            }
            let push = self.git(
                &[
                    "push",
                    "--no-follow-tags",
                    "--recurse-submodules=no",
                    "--",
                    self.remote(),
                    &spec,
                ],
                &[],
            );
            remote_tip = self.fetch()?;
            if remote_tip == *base {
                push?;
                anyhow::bail!("push not confirmed");
            }
        }
        if self.ancestor(merge, &remote_tip).is_err() {
            // Distinguish a proven competing writer from a fetch failure.
            let missing = self.git(
                &[
                    "rev-list",
                    "--max-count=1",
                    merge,
                    &format!("^{remote_tip}"),
                ],
                &[],
            )?;
            ensure!(missing == *merge, "unknown merge outcome");
            return Ok(json!({"status":"contended","remote_tip":remote_tip}));
        }
        Ok(
            json!({"status":"merged","merge":merge,"head":intent.head.id,"remote_tip":remote_tip,
            "candidate_sha256":candidate_sha256,"proposal_sha256":original,"tree":tree,
            "receipt":intent.plan.digest()?}),
        )
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct Commit {
    id: String,
    raw: String,
}
impl Commit {
    fn headers(&self, tree: &str, parents: &[&str], subject: &str) -> Result<()> {
        let (header, message) = self.raw.split_once("\n\n").context("invalid commit")?;
        let mut lines = header.lines();
        ensure!(
            lines.next() == Some(format!("tree {}", oid(tree)?).as_str()),
            "wrong tree"
        );
        for p in parents {
            ensure!(
                lines.next() == Some(format!("parent {}", oid(p)?).as_str()),
                "wrong commit parents"
            );
        }
        ensure!(
            lines.next().is_some_and(|s| s.starts_with("author "))
                && lines.next().is_some_and(|s| s.starts_with("committer "))
                && lines.next().is_none()
                && message == format!("{subject}\n"),
            "invalid commit metadata"
        );
        Ok(())
    }

    fn validate(&self, gate: &Gate<'_>, tree: &str, parents: &[&str], subject: &str) -> Result<()> {
        self.headers(tree, parents, subject)?;
        ensure!(
            gate.git(
                &["hash-object", "-w", "-t", "commit", "--stdin"],
                self.raw.as_bytes()
            )? == oid(&self.id)?,
            "invalid commit identity"
        );
        Ok(())
    }
}

// Recheck the immutable manifest structure when restoring a tested intent.
// The collector and the offline reader independently verify the actual bytes.
fn sample_receipt(proof: &Value) -> Result<()> {
    let digest = |v: &Value| {
        v.as_str().is_some_and(|s| {
            s.len() == 64
                && s.bytes()
                    .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        })
    };
    let rows = proof["samples"]
        .as_array()
        .context("missing archive samples")?;
    ensure!(
        proof["schema"] == "r2-bucket-samples-v1"
            && digest(&proof["validator_sha256"])
            && rows.len() == 3,
        "invalid archive sample manifest"
    );
    let mut previous = 0;
    for row in rows {
        let epoch = row["epoch"].as_u64().context("missing sample epoch")?;
        let size = row["archive_bytes"]
            .as_u64()
            .context("missing archive length")?;
        let first = row["first_slot"].as_u64().context("missing sample start")?;
        let slots = row["slots"].as_u64().context("missing sample length")?;
        let ranges = row["ranges"].as_array().context("missing archive ranges")?;
        ensure!(
            epoch > previous
                && crate::r2::archive_key(epoch).is_ok()
                && size <= 5 << 40
                && row["etag"]
                    .as_str()
                    .is_some_and(|tag| !tag.is_empty() && tag.len() <= 256)
                && digest(&row["sidecar_sha256"])
                && row["bucket"].as_u64().is_some_and(|n| n < 432_000)
                && first / 432_000 == epoch
                && (1..=65535).contains(&slots)
                && first % 432_000 + slots <= 432_000
                && ranges.len() == 4,
            "invalid archive sample"
        );
        previous = epoch;
        let mut end = 0;
        for (i, range) in ranges.iter().enumerate() {
            let offset = range["offset"].as_u64().context("missing range offset")?;
            let bytes = range["bytes"].as_u64().context("missing range length")?;
            ensure!(
                digest(&range["sha256"])
                    && (1..=128 << 20).contains(&bytes)
                    && offset >= end
                    && (i != 0 || offset == 0)
                    && (i != 3 || (offset == end && bytes == 48)),
                "invalid archive range"
            );
            end = offset.checked_add(bytes).context("range overflow")?;
        }
        ensure!(end == size, "archive footer does not match length");
    }
    Ok(())
}

#[derive(Clone, Serialize, Deserialize)]
pub(super) struct Tested {
    pub epoch: u64,
    pub source: String,
    pub tip: String,
    pub file: String,
    pub proposal_sha256: String,
    pub edit: Advice,
    pub candidate_sha256: String,
    pub tree: String,
    pub samples: Value,
    pub checks: Value,
    pub reviewer: String,
    pub rounds: u8,
}
impl Tested {
    fn digest(&self) -> Result<String> {
        Ok(sha(serde_json::to_vec(self)?))
    }
    fn titles(&self) -> Result<(String, String)> {
        sample_receipt(&self.samples)?;
        ensure!(
            self.checks["status"] == "passed"
                && self.checks["tree"] == self.tree
                && self.checks["archive_regression"] == true
                && self.checks["offline"] == true,
            "missing local regression receipt"
        );
        Ok((
            format!("Repair epoch {} in {}", self.epoch, self.file),
            format!(
                "Merge epoch {} repair into {BASE}\n\nLocal validation {}",
                self.epoch,
                self.digest()?
            ),
        ))
    }
}

#[derive(Clone, Serialize, Deserialize)]
pub(super) struct Intent {
    plan: Tested,
    head: Commit,
    merge: Commit,
}
impl Intent {
    pub(super) fn qualification(&self) -> Option<&Value> {
        self.plan.checks.get("qualified_worker")
    }

    pub(super) fn merge_bytes(&self) -> &[u8] {
        self.merge.raw.as_bytes()
    }

    pub(super) fn unchanged(&self, expected: &str) -> bool {
        self.plan.proposal_sha256 == expected && self.plan.candidate_sha256 == expected
    }

    // Read only the controller's confirmed intent. Neither the proposal
    // transcript nor the portable summary carries a local regression proof.
    pub(super) fn shared_receipt(
        &self,
        epoch: u64,
        base: &str,
        file: &str,
        expected: &str,
        state: &Value,
    ) -> Result<()> {
        let p = &self.plan;
        let (target, worker) = super::merge_tests::worker_receipt(file).context("worker suite")?;
        let mut core = p.checks.clone();
        if let Some(image) = core
            .as_object_mut()
            .and_then(|o| o.remove("qualified_worker"))
        {
            let pin = |v: &Value| {
                v.as_str()
                    .is_some_and(|s| crate::repair::digest(s, 64) && s.bytes().any(|b| b != b'0'))
            };
            ensure!(
                p.file.starts_with("historical-runtime/v1_8_11/")
                    && image["tree"] == p.tree
                    && image.as_object().is_some_and(|o| if p.tip == p.source {
                        o.len() == 3
                    } else {
                        o.len() == 4 && pin(&image["previous_build"])
                    })
                    && pin(&image["policy"])
                    && pin(&image["sha256"]),
                "invalid release image"
            );
        }
        let unit = p.checks["unit"].as_str().context("check unit")?;
        let id = uuid::Uuid::parse_str(
            unit.strip_prefix("gs-check-")
                .and_then(|v| v.strip_suffix(".service"))
                .context("worker check identity")?,
        )?;
        let reviewer = uuid::Uuid::parse_str(&p.reviewer)?;
        let remote = state["remote_tip"].as_str().context("remote tip")?;
        for oid in [&p.tip[..], &p.tree, &self.head.id, &self.merge.id, remote] {
            ensure!(
                crate::repair::digest(oid, 40) && oid.bytes().any(|b| b != b'0'),
                "invalid object"
            );
        }
        ensure!(
            p.epoch == epoch
                && p.source == base
                && p.file == file
                && self.unchanged(expected)
                && p.tip != self.head.id
                && p.tip != self.merge.id
                && self.merge.id != self.head.id
                && remote != p.tip
                && remote != self.head.id
                && (1..=3).contains(&p.rounds)
                && !reviewer.is_nil()
                && reviewer.to_string() == p.reviewer
                && id.get_version_num() == 4
                && unit == format!("gs-check-{}.service", id.simple())
                && p.samples["validator_sha256"] == sha(super::samples::VALIDATOR)
                && core
                    == json!({"status":"passed","tree":p.tree,"target":target,"offline":true,
                "archive_regression":true,"permanent_fix_review":true,"unit":unit,
                "elapsed_ms":p.checks["elapsed_ms"].as_u64().context("duration")?,
                "historical_worker":worker})
                && *state
                    == json!({"status":"merged","merge":self.merge.id,"head":self.head.id,
                "remote_tip":remote,"candidate_sha256":expected,"proposal_sha256":expected,
                "tree":p.tree,"receipt":p.digest()?}),
            "different tested worker merge"
        );
        validate_advice(&p.edit)?;
        ensure!(
            !p.edit.original.trim().is_empty()
                && !p.edit.replacement.trim().is_empty()
                && p.edit.original != p.edit.replacement,
            "empty edit"
        );
        let (title, message) = p.titles()?;
        self.head.headers(&p.tree, &[&p.tip], &title)?;
        self.merge
            .headers(&p.tree, &[&p.tip, &self.head.id], &message)
    }

    pub(super) fn samples_current(&self, rows: &[crate::r2::Observation]) -> Result<bool> {
        current_pairs(&self.plan.samples, rows)
    }

    pub(super) fn sample_proof(&self) -> &Value {
        &self.plan.samples
    }
}

pub(super) fn current_pairs(samples: &Value, rows: &[crate::r2::Observation]) -> Result<bool> {
    sample_receipt(samples)?;
    for sample in samples["samples"].as_array().unwrap() {
        let Some(row) = rows.iter().find(|r| sample["epoch"] == r.pair.epoch) else {
            return Ok(false);
        };
        let proof = row.pair.classify()?;
        if proof.state != crate::r2::InventoryState::ReadyPair
            || proof.sidecar_sha256.as_deref() != sample["sidecar_sha256"].as_str()
            || proof.archive_length != sample["archive_bytes"].as_u64()
            || proof.archive_etag.as_deref() != sample["etag"].as_str()
        {
            return Ok(false);
        }
    }
    Ok(true)
}

impl Intent {
    pub(super) fn parent(&self) -> &str {
        &self.plan.tip
    }

    pub(super) fn edit(&self) -> &Advice {
        &self.plan.edit
    }

    pub(super) fn validated(&self) -> Result<Value> {
        Ok(
            json!({"status":"tested","receipt":self.plan.digest()?,"tree":self.plan.tree,
            "base":self.plan.tip,"candidate_sha256":self.plan.candidate_sha256}),
        )
    }
    pub(super) fn covers(&self, state: &Value, proposal: &str) -> bool {
        self.merge.id == state["merge"]
            && self.plan.proposal_sha256 == proposal
            && self.plan.candidate_sha256 == state["candidate_sha256"]
            && self.plan.digest().is_ok_and(|d| d == state["receipt"])
    }
}

#[cfg(test)]
pub(super) mod tests {
    use super::*;
    use std::time::Duration;

    #[test]
    fn concurrent_edits_preserve_exact_bytes_and_detect_conflicts() -> Result<()> {
        let root = tempfile::tempdir()?;
        let cancel = AtomicBool::new(false);
        let deadline = Instant::now() + Duration::from_secs(30);
        let merge = |base, current, proposed| {
            integrate(root.path(), base, current, proposed, &cancel, deadline)
        };
        let base = "first\nshared\nlast";
        let a = "one\nshared\nlast";
        let b = "first\nshared\ntwo";
        let both = "one\nshared\ntwo";
        assert_eq!(merge(base, a, b)?.as_deref(), Some(both));
        assert_eq!(merge(base, b, a)?.as_deref(), Some(both));
        assert_eq!(merge(base, a, a)?.as_deref(), Some(a));
        assert_eq!(merge(base, both, a)?.as_deref(), Some(both));
        // After reverting only A, integrating A changes the file again.
        assert_ne!(merge(base, b, a)?.as_deref(), Some(b));
        assert_eq!(merge(base, a, "another\nshared\nlast")?, None);
        let exact = "one\r\n\r\n";
        assert_eq!(merge(base, base, exact)?.as_deref(), Some(exact));
        assert!(merge(base, a, "invalid\0blob").is_err());
        cancel.store(true, Ordering::Release);
        assert!(merge(base, a, b).is_err());
        assert_eq!(fs::read_dir(root.path())?.count(), 0);
        Ok(())
    }

    pub(in crate::recovery::agent) fn samples() -> Value {
        let rows = [201u64, 230, 298].map(|epoch| {
            let ranges = [(0, 64), (64, 512), (4096, 256), (4352, 48)].map(|(offset, bytes)| {
                json!({"offset":offset,"bytes":bytes,"sha256":sha(format!("{epoch}:{offset}"))})
            });
            json!({"epoch":epoch,"archive_bytes":4400,"etag":format!("etag-{epoch}"),
                "sidecar_sha256":sha(epoch.to_string()),"ranges":ranges,
                "bucket":0,"first_slot":epoch * 432_000,"slots":1024})
        });
        json!({"schema":"r2-bucket-samples-v1","samples":rows,"validator_sha256":sha("validator")})
    }

    #[test]
    fn requires_three_distinct_complete_archive_samples() -> Result<()> {
        sample_receipt(&samples())?;
        for (path, value) in [
            ("/schema", json!("unknown")),
            ("/validator_sha256", Value::Null),
            ("/samples", json!([])),
            ("/samples/1", samples()["samples"][0].clone()),
            ("/samples/2/slots", json!(0)),
            ("/samples/1/sidecar_sha256", json!("")),
            ("/samples/1/ranges/1/sha256", json!("bad")),
            ("/samples/0/ranges/2/offset", json!(u64::MAX)),
            ("/samples/2/ranges/3/bytes", json!(47)),
        ] {
            let mut proof = samples();
            *proof.pointer_mut(path).unwrap() = value;
            assert!(sample_receipt(&proof).is_err(), "{path}");
        }
        Ok(())
    }

    #[test]
    #[ignore = "requires read-only Git SSH, authenticated inventory and host sandbox"]
    fn live_merge_checks_without_publication() -> Result<()> {
        rehearse_merge(Focus::Reader)
    }

    #[test]
    #[ignore = "requires a loaded SSH identity, authenticated inventory and host sandbox"]
    fn live_worker_checks_without_publication() -> Result<()> {
        rehearse_merge(Focus::FeatureAccounts18)
    }

    fn rehearse_merge(focus: Focus) -> Result<()> {
        let path = PathBuf::from(env::var_os("GS_R2_SAMPLE_INVENTORY").context("inventory")?);
        let root = tempfile::tempdir_in(path.parent().unwrap())?;
        let repo = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
        let head = Command::new("git")
            .current_dir(repo)
            .args(["rev-parse", "HEAD"])
            .output()?;
        let cfg = Config::new(
            repo.into(),
            String::from_utf8(head.stdout)?.trim().to_string(),
            "/home/ubuntu/.local/bin/codex".into(),
            root.path().into(),
        )?;
        let tmp = session::scratch(root.path(), 201, session::Purpose::Pull)?;
        let work = tmp.path();
        let deadline = Instant::now() + Duration::from_secs(1800);
        let cancel = AtomicBool::new(false);
        let gate = Gate::new(&cfg, work, &cancel, deadline)?;
        let tip = if focus == Focus::Reader {
            gate.start().context("read account-updates")?
        } else {
            // Exercise the local worker and its pinned toolchain before publication.
            gate.snapshot("source")?;
            cfg.revision.clone()
        };
        let (file, _) = focus.source();
        let original = gate.source(&tip, file)?;
        let candidate = format!("{original}\n// Local export check\n");
        let tree = gate.tree(&tip, file, &candidate)?;
        let checkout = work.join("checkout");
        gate.export(&checkout, file, &candidate)
            .context("candidate export")?;
        let rows: Vec<crate::r2::Observation> = serde_json::from_slice(&fs::read(path)?)?;
        let evidence = super::super::samples::collect(&rows, work, &cancel, deadline)?;
        sample_receipt(&evidence)?;
        for item in evidence["samples"].as_array().unwrap() {
            eprintln!(
                "Checking epoch {} bucket {} slots {}",
                item["epoch"], item["bucket"], item["slots"]
            );
        }
        let status = super::super::merge_tests::run(
            &cfg,
            file,
            &tree,
            &checkout,
            &work.join("samples"),
            &cancel,
            deadline,
        )?;
        assert_eq!(status["tree"], tree);
        assert_eq!(status["archive_regression"], true);
        if focus == Focus::FeatureAccounts18 {
            assert_eq!(status["historical_worker"]["rustc"], "1.52.1");
            assert_eq!(status["historical_worker"]["stdio"], true);
        }
        Ok(())
    }
    fn fixture(root: &Path) -> Result<(Config, PathBuf)> {
        let source = root.join("source");
        fs::create_dir(&source)?;
        let git = |args: &[&str]| -> Result<String> {
            let out = session::command("/usr/bin/git", &source)
                .env("HOME", "/home/ubuntu")
                .args([
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "user.useConfigOnly=true",
                    "-c",
                    "commit.gpgSign=false",
                ])
                .args(args)
                .output()?;
            ensure!(out.status.success(), "fixture Git command failed: {args:?}");
            Ok(String::from_utf8(out.stdout)?.trim_end().to_owned())
        };
        git(&[
            "init",
            "--template=",
            "--initial-branch=account-updates",
            ".",
        ])?;
        let file = Focus::Reader.source().0;
        for path in [file, super::super::RULES] {
            fs::create_dir_all(source.join(path).parent().unwrap())?;
            fs::write(source.join(path), "fn start() {}\nfn other() {}\n")?;
        }
        git(&["add", file, super::super::RULES])?;
        git(&["commit", "-m", "Fixture base"])?;
        let revision = git(&["rev-parse", "HEAD"])?;
        let remote = root.join("origin.git");
        git(&[
            "clone",
            "--bare",
            "--no-local",
            ".",
            remote.to_str().unwrap(),
        ])?;
        Ok((
            Config {
                repo: source,
                revision,
                root: root.join("state"),
                cli: PathBuf::new(),
                cli_hash: String::new(),
                rule_hash: String::new(),
                rustfmt: PathBuf::new(),
            },
            remote,
        ))
    }

    fn local<'a>(cfg: &'a Config, remote: &Path, dir: &'a Path) -> Gate<'a> {
        static CANCEL: AtomicBool = AtomicBool::new(false);
        Gate {
            cfg,
            dir,
            socket: PathBuf::new(),
            local: Some(remote.to_owned()),
            cancel: &CANCEL,
            deadline: Instant::now() + Duration::from_secs(90),
        }
    }

    fn prepare(g: &Gate<'_>, base: &str, n: u64, old: &str, new: &str) -> Result<Intent> {
        let file = Focus::Reader.source().0;
        let original = g.source(base, file)?;
        let edit = Advice {
            original: old.into(),
            replacement: new.into(),
            summary: "fixture".into(),
            next: "revise".into(),
        };
        let candidate = check(&edit, &original, Focus::Reader.snippet(&original)?)?.unwrap();
        let tree = g.tree(base, file, &candidate)?;
        g.export(&g.dir.join("checkout"), file, &candidate)?;
        let checks = json!({"tree":tree,"status":"passed","archive_regression":true,"offline":true,"permanent_fix_review":true});
        g.seal(Tested {
            epoch: n,
            source: g.cfg.revision.clone(),
            tip: base.to_owned(),
            file: file.into(),
            proposal_sha256: sha(new),
            edit,
            candidate_sha256: sha(candidate),
            tree,
            samples: samples(),
            checks,
            reviewer: "test".into(),
            rounds: 1,
        })
    }

    #[test]
    fn legacy_intents_can_only_reconcile_completed_pushes() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (cfg, remote) = fixture(root.path())?;
        let dir = session::scratch(&cfg.root, 274, session::Purpose::Pull)?;
        let gate = local(&cfg, &remote, dir.path());
        let base = gate.start()?;
        let mut plan = prepare(&gate, &base, 274, "start", "first")?.plan;
        plan.checks
            .as_object_mut()
            .unwrap()
            .remove("permanent_fix_review");
        assert!(gate.seal(plan.clone()).is_err());

        // Reproduce the pre-upgrade commit IDs and receipt.
        let (subject, title) = plan.titles()?;
        let head = gate.commit(&plan.tree, &[&base], &subject)?;
        let merge = gate.commit(&plan.tree, &[&base, &head.id], &title)?;
        let legacy = Intent { plan, head, merge };
        let reconcile = |tip| {
            gate.finish(tip, 274, Focus::Reader, &sha("first"), &legacy, || {
                panic!("legacy intent requested a new push")
            })
        };
        assert_eq!(reconcile(&base)?["status"], "rejected");
        assert_eq!(gate.fetch()?, base);
        assert_eq!(reconcile(&legacy.merge.id)?["status"], "merged");
        Ok(())
    }

    #[test]
    fn two_coordinators_retest_on_contention_and_reconcile_lost_push_response() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (cfg, remote) = fixture(root.path())?;
        let scratch = |n| session::scratch(&cfg.root, n, session::Purpose::Pull);
        let dir_a = scratch(274)?;
        let dir_b = scratch(290)?;
        let a = local(&cfg, &remote, dir_a.path());
        let b = local(&cfg, &remote, dir_b.path());
        let base = a.start()?;
        assert_eq!(b.start()?, base);
        let fix_a = prepare(&a, &base, 274, "start", "first")?;
        let fix_b = prepare(&b, &base, 290, "other", "second")?;
        let mut observations = [201u64, 230, 298].map(|epoch| {
            let mut row = super::super::samples::tests::row(epoch);
            let head = row.pair.archive.as_mut().unwrap();
            head.length = 4400;
            head.etag = format!("etag-{epoch}");
            row.pair.checksum.as_mut().unwrap().bytes =
                crate::r2::checksum_bytes(epoch, &sha(epoch.to_string())).unwrap();
            row
        });
        assert!(fix_a.samples_current(&observations)?);
        assert!(!fix_a.samples_current(&observations[..2])?);
        let old = observations[0].clone();
        observations[0].pair.archive.as_mut().unwrap().etag = "replacement".into();
        assert!(!fix_a.samples_current(&observations)?);
        observations[0] = old;
        observations[1].pair.checksum.as_mut().unwrap().bytes =
            crate::r2::checksum_bytes(230, &sha("changed"))?;
        assert!(!fix_a.samples_current(&observations)?);
        let saved = serde_json::to_vec(&fix_a)?;
        let mut tampered = fix_a.clone();
        tampered.plan.checks["status"] = json!("failed");
        assert!(
            a.finish(&base, 274, Focus::Reader, &sha("first"), &tampered, || Ok(
                true
            ))
            .is_err()
        );
        assert!(
            a.finish(&base, 290, Focus::Reader, &sha("first"), &fix_a, || Ok(
                true
            ))
            .is_err()
        );
        let denied = a.finish(&base, 274, Focus::Reader, &sha("first"), &fix_a, || {
            Ok(false)
        })?;
        assert_eq!(denied["status"], "rejected");
        assert_eq!(a.fetch()?, base);
        let receipt = a.finish(&base, 274, Focus::Reader, &sha("first"), &fix_a, || {
            Ok(true)
        })?;
        assert_eq!(receipt["status"], "merged");
        assert!(fix_a.covers(&receipt, &sha("first")));
        assert_eq!(
            b.finish(&base, 290, Focus::Reader, &sha("second"), &fix_b, || Ok(
                true
            ))?["status"],
            "contended"
        );
        let later = b.fetch()?;
        assert_eq!(later, fix_a.merge.id);
        assert_eq!(
            b.finish(&later, 290, Focus::Reader, &sha("second"), &fix_b, || Ok(
                true
            ))?["status"],
            "contended"
        );
        drop(dir_a);
        drop(dir_b);
        let dir_c = scratch(290)?;
        let c = local(&cfg, &remote, dir_c.path());
        assert_eq!(c.start()?, later);
        let tested = prepare(&c, &later, 290, "other", "second")?;
        let last = c.finish(&later, 290, Focus::Reader, &sha("second"), &tested, || {
            Ok(true)
        })?;
        assert_eq!(last["status"], "merged");
        let dir_d = scratch(274)?;
        let d = local(&cfg, &remote, dir_d.path());
        let tip = d.start()?;
        let verified = d.finish(
            &tip,
            274,
            Focus::Reader,
            &sha("first"),
            &serde_json::from_slice(&saved)?,
            || panic!("a completed push requires no new write permit"),
        )?;
        assert_eq!(verified["merge"], fix_a.merge.id);
        assert_eq!(d.fetch()?, tip);
        assert_eq!(
            d.source(&tip, Focus::Reader.source().0)?,
            "fn first() {}\nfn second() {}\n"
        );
        assert_eq!(
            d.git(
                &[
                    "rev-list",
                    "--first-parent",
                    "--count",
                    &format!("{base}..{tip}")
                ],
                &[]
            )?,
            "2"
        );
        assert_eq!(
            cfg.blob(Focus::Reader.source().0)?,
            "fn start() {}\nfn other() {}\n"
        );
        Ok(())
    }
}
