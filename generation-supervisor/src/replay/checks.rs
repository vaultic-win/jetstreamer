//! Validate the exact v2 publication receipt produced by
//! jetstreamer-node/src/cohort_publication.rs. Neither a final "progress"
//! log line nor a .jet file and its adjacent checksum can replace this proof.
use super::{
    Bound, Job, ReplayPlan, SLOTS,
    files::{self, Identity, utf8},
    source,
};
use anyhow::{Context, Result, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    fs,
    os::unix::{ffi::OsStrExt, fs::MetadataExt},
    path::{Path, PathBuf},
};

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Archive {
    pub epoch: u64,
    pub path: PathBuf,
    pub bytes: u64,
    pub sha256: String,
    pub identity: Identity,
    pub transaction_id: String,
    pub receipt: Bound,
    pub terminal_slot: u64,
    pub terminal_blockhash: String,
    pub manifest_fingerprint: String,
}

#[derive(Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Summary {
    slot: u64,
    bank_hash: [u8; 32],
    accounts_hash: [u8; 32],
    last_blockhash: [u8; 32],
    capitalization: u64,
    transaction_count: u64,
    tick_height: u64,
    slot_complete: bool,
    write_count: u64,
    next_write_version: u64,
}
#[derive(Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Checkpoint {
    slot: u64,
    accounts_hash: [u8; 32],
}
#[derive(Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Member {
    epoch: u64,
    bootstrap: Summary,
    terminal: Summary,
}
#[derive(Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Gate {
    kind: String,
    version: u32,
    verified_manifest_checkpoints: Vec<Checkpoint>,
    members: [Member; 1],
}
#[derive(Serialize)]
struct GateContext<'a> {
    schema: &'a str,
    manifest_fingerprint: [u8; 32],
    epochs: [u64; 1],
    gate: &'a Gate,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Destination {
    path_base64: String,
    device: u64,
    inode: u64,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Committed {
    epoch: u64,
    archive_path_base64: String,
    manifest_path_base64: Option<String>,
    checksum_path_base64: String,
    archive_sha256: String,
    initial_archive: Option<Identity>,
    initial_manifest: Option<Identity>,
    initial_checksum: Option<Identity>,
    committed_archive: Identity,
    committed_manifest: Option<Identity>,
    committed_checksum: Identity,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Outcome {
    kind: String,
    members: [Committed; 1],
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Receipt {
    schema: String,
    transaction_id: String,
    manifest_fingerprint: String,
    destination: Destination,
    epochs: [u64; 1],
    root_checkpoint_gate: Gate,
    publication_context_base64: String,
    outcome: Outcome,
}
fn b64(path: &Path) -> String {
    STANDARD.encode(path.as_os_str().as_bytes())
}

impl ReplayPlan {
    /// The node scopes evidence to both the destination path hash and its
    /// device/inode. Only the current isolated attempt's exact directory counts.
    pub fn receipt_dir(&self) -> Result<PathBuf> {
        let path = self.output_dir();
        files::ensure_private(&path, false)?;
        files::ensure_private(&self.cache_path(), false)?;
        let m = fs::metadata(&path)?;
        let digest = files::digest(path.as_os_str().as_bytes());
        Ok(self.cache_path().join(format!(
            "destination-{digest}/evidence/archive-batches/destination-{:016x}-{:016x}",
            m.dev(),
            m.ino()
        )))
    }

    /// Reconcile an acknowledged producer, or the same operation after a
    /// controller restart. The caller must prove the OS invocation and guard
    /// have both succeeded and drained before consuming this evidence.
    pub fn finish(&self) -> Result<Archive> {
        self.validate()?;
        let dir = self.receipt_dir()?;
        files::ensure_private(&dir, false)?;
        let mut entries = fs::read_dir(&dir)?;
        let entry = entries.next().context("no committed batch")??;
        ensure!(entries.next().is_none(), "ambiguous publication receipts");
        let bytes = files::small(&entry.path(), 32 << 20)?;
        let r: Receipt = serde_json::from_slice(&bytes)?;
        ensure!(
            r.schema == "jetstreamer-root-cohort-publication-receipt-v2"
                && files::sha(&r.transaction_id)
                && r.transaction_id.bytes().any(|b| b != b'0')
                && entry.file_name().to_str() == Some(&format!("batch-{}.json", r.transaction_id))
                && r.manifest_fingerprint == self.manifest_fingerprint
                && r.epochs == [self.epoch]
                && r.outcome.kind == "committed",
            "wrong or uncommitted publication receipt"
        );
        let out = self.output_dir();
        let dest = fs::metadata(&out)?;
        ensure!(
            r.destination.path_base64 == b64(&out)
                && r.destination.device == dest.dev()
                && r.destination.inode == dest.ino(),
            "destination rebound"
        );
        let c = self.cohort()?;
        let gate = &r.root_checkpoint_gate;
        let m = &gate.members[0];
        let first = self.epoch * SLOTS;
        ensure!(
            gate.kind == "sealed-root-checkpoint-cohort"
                && gate.version == 1
                && m.epoch == self.epoch
                && m.bootstrap.slot == c.slot
                && m.bootstrap.slot_complete
                && m.bootstrap.accounts_hash == c.hash
                && m.terminal.slot_complete
                && (first..first + SLOTS).contains(&m.terminal.slot)
                && m.terminal.next_write_version >= m.bootstrap.next_write_version
                && m.terminal.transaction_count >= m.bootstrap.transaction_count
                && m.terminal.tick_height > m.bootstrap.tick_height
                && gate
                    .verified_manifest_checkpoints
                    .iter()
                    .map(|cp| (cp.slot, cp.accounts_hash))
                    .eq(c.checkpoints.iter().copied())
                && c.checkpoints
                    .iter()
                    .all(|&(slot, hash)| slot < m.terminal.slot
                        || (slot == m.terminal.slot && m.terminal.accounts_hash == hash)),
            "checkpoint sequence, bootstrap or terminal mismatch"
        );
        ensure!(
            r.publication_context_base64 == self.encode_context(gate)?,
            "receipt and durable publication context disagree"
        );

        let member = &r.outcome.members[0];
        let path = self.archive_path();
        let checksum = out.join(format!("epoch-{}.jet.sha256", self.epoch));
        ensure!(
            member.epoch == self.epoch
                && member.archive_path_base64 == b64(&path)
                && member.checksum_path_base64 == b64(&checksum)
                && member.manifest_path_base64.is_none()
                && member.initial_archive.is_none()
                && member.initial_manifest.is_none()
                && member.initial_checksum.is_none()
                && member.committed_manifest.is_none()
                && member.committed_archive == files::identity(&path)?
                && member.committed_checksum == files::identity(&checksum)?,
            "replaced output or partial historical segment"
        );
        let sidecar = format!("{}  epoch-{}.jet\n", member.archive_sha256, self.epoch);
        ensure!(
            files::sha(&member.archive_sha256)
                && files::small(&checksum, 80)? == sidecar.as_bytes(),
            "noncanonical checksum"
        );
        let archive = files::measure(&path, None)?;
        ensure!(
            archive.sha256 == member.archive_sha256
                && archive.identity == member.committed_archive
                && files::identity(&checksum)? == member.committed_checksum
                && self.receipt_dir()? == dir
                && files::small(&entry.path(), 32 << 20)? == bytes,
            "committed bytes or receipt changed"
        );
        Ok(Archive {
            epoch: self.epoch,
            path,
            bytes: archive.bytes,
            sha256: archive.sha256,
            identity: archive.identity,
            transaction_id: r.transaction_id,
            receipt: Bound {
                path: entry.path(),
                sha256: files::digest(&bytes),
            },
            terminal_slot: m.terminal.slot,
            terminal_blockhash: bs58::encode(m.terminal.last_blockhash).into_string(),
            manifest_fingerprint: r.manifest_fingerprint,
        })
    }

    fn encode_context(&self, gate: &Gate) -> Result<String> {
        let ctx = GateContext {
            schema: "jetstreamer-root-checkpoint-gate-context-v1",
            manifest_fingerprint: hex::decode(&self.manifest_fingerprint[7..])?
                .try_into()
                .ok()
                .context("manifest digest")?,
            epochs: [self.epoch],
            gate,
        };
        Ok(STANDARD.encode(serde_json::to_vec(&ctx)?))
    }

    #[cfg(test)]
    pub(super) fn test_context(&self, gate: Value) -> Result<String> {
        self.encode_context(&serde_json::from_value(gate)?)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reader {
    schema: String,
    repository: PathBuf,
    origin_url: String,
    scratch_directory: PathBuf,
    minimum_free_bytes: u64,
    reader_commit: String,
    pipeline: Bound,
    full_verifier: Bound,
    qualification: Bound,
    threads: usize,
    maximum_archive_bytes: u64,
    epoch_expectations: BTreeMap<u64, Bound>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Qualification {
    schema: String,
    reader_commit: String,
    pipeline: Bound,
    full_verifier: Bound,
    cargo_features: Vec<String>,
    rustc_flags: Vec<String>,
    minimum_thread_stack_bytes: Option<u64>,
    source_build_evidence: Vec<Bound>,
    source_artifact_correspondence_accepted: bool,
    full_and_plugin_capabilities_accepted: bool,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Expectation {
    schema: String,
    epoch: u64,
    parent_slot: u64,
    parent_blockhash: String,
    terminal_slot: u64,
    terminal_blockhash: String,
    provenance_sha256: Option<String>,
    independent_evidence: Vec<Bound>,
    successor: Option<Successor>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Successor {
    slot: u64,
    response: Bound,
    request: Bound,
}

/// The uploader requires root-owned immutable evidence. Standalone local
/// verification also accepts operator-owned data under the same hash pins.
enum ReaderUse {
    Enrollment,
    Local(u64),
}
impl ReaderUse {
    fn custody(&self, binding: &Bound) -> Result<()> {
        if matches!(self, Self::Enrollment) {
            let m = files::identity(&binding.path)?;
            ensure!(
                m.uid == 0 && m.mode & 0o222 == 0,
                "reader input must be root-owned and immutable: {}",
                binding.path.display()
            );
        }
        Ok(())
    }
    fn document<T: serde::de::DeserializeOwned>(&self, binding: &Bound) -> Result<T> {
        self.custody(binding)?;
        let data = binding.read()?;
        ensure!(data.len() <= 1 << 20, "oversized reader metadata");
        Ok(serde_json::from_slice(&data)?)
    }
    fn evidence(&self, binding: &Bound) -> Result<()> {
        self.custody(binding)?;
        binding.validate()?;
        ensure!(
            files::measure(&binding.path, None)?.sha256 == binding.sha256,
            "reader evidence mismatch: {}",
            binding.path.display()
        );
        Ok(())
    }
}

impl ReplayPlan {
    fn report_path(&self) -> PathBuf {
        self.cache_path().join("local-plugin.json")
    }

    fn reader_jobs(&self) -> Result<Vec<Job>> {
        self.validate()?;
        files::ensure_private(&self.cache_path(), false)?;
        files::ensure_private(&self.output_dir(), false)?;
        self.checked_reader(ReaderUse::Local(
            files::identity(&self.archive_path())?.length,
        ))
    }

    pub(super) fn verify_reader(&self) -> Result<()> {
        self.checked_reader(ReaderUse::Enrollment)?;
        Ok(())
    }

    fn checked_reader(&self, mode: ReaderUse) -> Result<Vec<Job>> {
        let reader = self
            .reader
            .as_ref()
            .context("a pinned current-reader plan is required")?;
        let p: Reader = mode.document(reader)?;
        let q: Qualification = mode.document(&p.qualification)?;
        let archive = self.archive_path();
        files::absolute(&p.repository)?;
        let repo = fs::symlink_metadata(&p.repository)?;
        ensure!(
            repo.is_dir()
                && p.repository.canonicalize()? == p.repository
                && (unsafe { libc::geteuid() } == 0 || repo.uid() == unsafe { libc::geteuid() }),
            "current-reader repository must be canonical and owned by the operator"
        );
        files::ensure_private(&p.scratch_directory, false)?;
        ensure!(
            p.schema == "horizon-current-reader-plan-v1"
                && (p.origin_url.starts_with("git@") || p.origin_url.starts_with("ssh://"))
                && p.minimum_free_bytes > 0
                && p.reader_commit.len() == 40
                && p.reader_commit
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                && (1..=32).contains(&p.threads)
                && p.maximum_archive_bytes > 0
                && match mode {
                    ReaderUse::Enrollment => true,
                    ReaderUse::Local(length) => (1..=p.maximum_archive_bytes).contains(&length),
                }
                && q.schema == "horizon-current-reader-main-acceptance-v1"
                && p.reader_commit == q.reader_commit
                && p.full_verifier == q.full_verifier
                && p.pipeline == q.pipeline
                && q.source_artifact_correspondence_accepted
                && q.full_and_plugin_capabilities_accepted
                && q.cargo_features
                    .iter()
                    .chain(&q.rustc_flags)
                    .all(|s| !s.is_empty())
                && !q.source_build_evidence.is_empty(),
            "missing compatible current reader"
        );
        for binding in [&p.full_verifier, &p.pipeline] {
            mode.custody(binding)?;
            binding.executable()?;
        }
        for b in &q.source_build_evidence {
            mode.evidence(b)?;
        }
        let e: Expectation = mode.document(
            p.epoch_expectations
                .get(&self.epoch)
                .context("missing epoch expectation")?,
        )?;
        let first = self.epoch * SLOTS;
        let last = first + SLOTS - 1;
        ensure!(
            e.epoch == self.epoch
                && e.parent_slot < first
                && !e.independent_evidence.is_empty()
                && ((e.schema == "horizon-current-reader-epoch-expectation-v1"
                    && e.terminal_slot == last
                    && e.successor.is_none())
                    || (e.schema == "horizon-current-reader-epoch-expectation-v2"
                        && (first..last).contains(&e.terminal_slot)
                        && e.successor.is_some())),
            "invalid parent, terminal or skipped-tail expectations"
        );
        source::hash32(&e.parent_blockhash)?;
        source::hash32(&e.terminal_blockhash)?;
        for b in &e.independent_evidence {
            mode.evidence(b)?;
        }
        let mut args = vec![
            utf8(&archive)?.into(),
            "--full".into(),
            "--threads".into(),
            p.threads.to_string(),
            "--anchor".into(),
            e.parent_slot.to_string(),
            e.parent_blockhash,
            "--expected-terminal".into(),
            e.terminal_slot.to_string(),
            e.terminal_blockhash.clone(),
        ];
        if let Some(s) = e.successor {
            let req: Value = mode.document(&s.request)?;
            let block: Value = mode.document(&s.response)?;
            let rpc = &req["request"];
            ensure!(
                s.slot > last
                    && e.independent_evidence.contains(&s.request)
                    && e.independent_evidence.contains(&s.response)
                    && req["endpoint"] == "https://api.mainnet-beta.solana.com"
                    && req["response_sha256"] == s.response.sha256
                    && rpc["jsonrpc"] == "2.0"
                    && rpc["method"] == "getBlock"
                    && rpc["params"]
                        == json!([s.slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
                    && block["jsonrpc"] == "2.0"
                    && block["id"].is_u64()
                    && block["id"] == rpc["id"]
                    && block.get("error").is_none()
                    && block["result"]["parentSlot"] == e.terminal_slot
                    && block["result"]["previousBlockhash"] == e.terminal_blockhash,
                "skipped tail lacks finalized successor proof"
            );
            source::hash32(
                block["result"]["blockhash"]
                    .as_str()
                    .context("missing successor hash")?,
            )?;
            args.extend([
                "--expected-successor".into(),
                s.slot.to_string(),
                e.terminal_slot.to_string(),
                e.terminal_blockhash,
            ]);
        }
        if let Some(hash) = e.provenance_sha256 {
            ensure!(files::sha(&hash), "invalid expected provenance digest");
            args.extend(["--expected-provenance-sha256".into(), hash]);
        }
        let mut env = BTreeMap::new();
        if let Some(stack) = q.minimum_thread_stack_bytes {
            ensure!(
                (2 << 20..=64 << 20).contains(&stack),
                "invalid thread stack"
            );
            env.insert("RUST_MIN_STACK".into(), stack.to_string());
        }
        Ok(vec![
            Job {
                program: p.full_verifier.path,
                args,
                env: env.clone(),
            },
            Job {
                program: p.pipeline.path,
                args: vec![
                    self.epoch.to_string(),
                    utf8(&self.output_dir())?.into(),
                    "--verify-only".into(),
                    "--threads".into(),
                    p.threads.to_string(),
                    "--verification-report".into(),
                    utf8(&self.report_path())?.into(),
                ],
                env,
            },
        ])
    }

    /// Run these two jobs in order only after the producer's successful finish.
    /// The canonical publisher separately verifies the live branch before upload.
    pub fn local_checks(&self) -> Result<Vec<Job>> {
        let jobs = self.reader_jobs()?;
        ensure!(
            fs::symlink_metadata(self.report_path())
                .is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound),
            "existing local checker output requires reconciliation"
        );
        Ok(jobs)
    }

    /// Accept only after the supervisor confirms both exact jobs succeeded and
    /// drained. This records a local observation, never a delivery authorization.
    pub fn accept_local(&self, archive: &Archive) -> Result<Value> {
        let jobs = self.reader_jobs()?;
        ensure!(
            archive.epoch == self.epoch
                && archive.path == self.archive_path()
                && archive.identity == files::identity(&archive.path)?
                && archive.bytes == archive.identity.length
                && archive.manifest_fingerprint == self.manifest_fingerprint
                && jobs[0].args[8] == archive.terminal_slot.to_string()
                && jobs[0].args[9] == archive.terminal_blockhash,
            "local archive changed or terminal differs"
        );
        let bytes = archive.receipt.read()?;
        let receipt: Receipt = serde_json::from_slice(&bytes)?;
        let member = &receipt.outcome.members[0];
        let terminal = &receipt.root_checkpoint_gate.members[0].terminal;
        let checksum = self
            .output_dir()
            .join(format!("epoch-{}.jet.sha256", self.epoch));
        ensure!(
            receipt.schema == "jetstreamer-root-cohort-publication-receipt-v2"
                && receipt.transaction_id == archive.transaction_id
                && receipt.epochs == [self.epoch]
                && receipt.manifest_fingerprint == self.manifest_fingerprint
                && receipt.destination.path_base64 == b64(&self.output_dir())
                && receipt.outcome.kind == "committed"
                && member.epoch == self.epoch
                && member.archive_path_base64 == b64(&archive.path)
                && member.committed_archive == archive.identity
                && member.archive_sha256 == archive.sha256
                && terminal.slot == archive.terminal_slot
                && bs58::encode(terminal.last_blockhash).into_string()
                    == archive.terminal_blockhash
                && member.committed_checksum == files::identity(&checksum)?
                && files::small(&checksum, 80)?
                    == format!("{}  epoch-{}.jet\n", archive.sha256, self.epoch).as_bytes(),
            "local receipt and current archive pair differ"
        );
        let bytes = files::small(&self.report_path(), 1 << 20)?;
        let report: Value = serde_json::from_slice(&bytes)?;
        let plugin = &jobs[1];
        let mut argv = vec![utf8(&plugin.program)?.to_owned()];
        argv.extend(plugin.args.clone());
        let first = self.epoch * SLOTS;
        let last = first + SLOTS - 1;
        let r = &report["report"];
        ensure!(
            report["schema"] == "jetstreamer-horizon-plugin-playback-v1"
                && report["full_epoch_verified"] == true
                && report["source"] == plugin.args[1]
                && report["invocation"] == json!(argv)
                && report["expected_first_slot"] == first
                && report["expected_last_slot"] == last
                && r["epoch"] == self.epoch
                && r["first_slot"] == first
                && r["last_slot"] == last
                && r["slots"] == SLOTS
                && r["worker_count"].as_u64().is_some_and(|n| n > 0)
                && r["blocks"]
                    .as_u64()
                    .zip(r["skipped"].as_u64())
                    .and_then(|(a, b)| a.checked_add(b))
                    == Some(SLOTS)
                && [
                    "entries",
                    "transactions",
                    "transaction_updates",
                    "orphan_updates",
                    "epoch_updates",
                    "account_data_bytes"
                ]
                .iter()
                .all(|k| r[k].is_u64())
                && r["stream_digest"].as_array().is_some_and(
                    |v| v.len() == 32 && v.iter().all(|n| n.as_u64().is_some_and(|b| b < 256))
                ),
            "invalid local playback proof"
        );
        Ok(
            json!({"schema":"generation-supervisor-local-playback-v1","reader":self.reader,"jobs":jobs,"archive":archive,
            "report_sha256":files::digest(&bytes),"report":report}),
        )
    }
}
