//! Historical replays require the exact v2 receipt produced by
//! jetstreamer-node/src/cohort_publication.rs. The in-process Agave singleton
//! has its own evidence contract. Neither accepts a "progress" line as proof.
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
    members: Vec<Member>,
}
#[derive(Serialize)]
struct GateContext<'a> {
    schema: &'a str,
    manifest_fingerprint: [u8; 32],
    epochs: Vec<u64>,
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
    members: Vec<Committed>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Receipt {
    schema: String,
    transaction_id: String,
    manifest_fingerprint: String,
    destination: Destination,
    epochs: Vec<u64>,
    root_checkpoint_gate: Gate,
    publication_context_base64: String,
    outcome: Outcome,
}
enum Verification<'a> {
    Identities,
    Relocated(&'a Path),
    Contents(&'a mut dyn FnMut(u64, u64, u64) -> Result<()>),
}

fn b64(path: &Path) -> String {
    STANDARD.encode(path.as_os_str().as_bytes())
}

/// The producer's private member. Its identity must never be inferred from
/// the published pair, even if both producers landed at the same block.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub(crate) struct TailMember {
    pub epoch: u64,
    pub sha256: String,
    pub archive: Identity,
    pub checksum: Identity,
    pub updates: u64,
    pub terminal_slot: u64,
    pub terminal_blockhash: String,
}

impl Archive {
    pub(crate) fn tail_member(
        &self,
        resuming: bool,
        epoch: u64,
        saved: Option<Vec<u8>>,
    ) -> Result<TailMember> {
        let bytes = match saved {
            Some(raw) => {
                ensure!(
                    resuming && files::digest(&raw) == self.receipt.sha256,
                    "wrong archived tail receipt"
                );
                raw
            }
            None => self.receipt.read()?,
        };
        let r: Receipt = serde_json::from_slice(&bytes)?;
        let [first, tail] = r.outcome.members.as_slice() else {
            anyhow::bail!("expected exactly two private batch outputs");
        };
        let [left, right] = r.root_checkpoint_gate.members.as_slice() else {
            anyhow::bail!("missing private batch checkpoints");
        };
        ensure!(
            (self.epoch, epoch) == (259, 260)
                && r.schema == "jetstreamer-root-cohort-publication-receipt-v2"
                && r.transaction_id == self.transaction_id
                && r.manifest_fingerprint == self.manifest_fingerprint
                && r.epochs == [self.epoch, epoch]
                && r.outcome.kind == "committed"
                && first.epoch == self.epoch
                && first.committed_archive == self.identity
                && first.archive_sha256 == self.sha256
                && tail.epoch == epoch
                && files::sha(&tail.archive_sha256)
                && tail.committed_archive.length > 0
                && left.epoch == self.epoch
                && right.epoch == epoch
                && left.terminal == right.bootstrap
                && left.terminal.slot == self.terminal_slot
                && bs58::encode(left.terminal.last_blockhash).into_string()
                    == self.terminal_blockhash
                && right.terminal.slot_complete
                && right.terminal.slot / SLOTS == epoch,
            "private batch does not match the committed producer and checkpoints"
        );
        // After intent the frozen manifest covers the exact remainder.
        if !resuming {
            r.check_pairs(self.path.parent().context("missing private output")?)?;
        }
        Ok(TailMember {
            epoch,
            sha256: tail.archive_sha256.clone(),
            archive: tail.committed_archive.clone(),
            checksum: tail.committed_checksum.clone(),
            updates: right
                .terminal
                .next_write_version
                .checked_sub(right.bootstrap.next_write_version)
                .context("private write version regressed")?,
            terminal_slot: right.terminal.slot,
            terminal_blockhash: bs58::encode(right.terminal.last_blockhash).into_string(),
        })
    }
}

impl ReplayPlan {
    fn destination_cache(&self) -> Result<PathBuf> {
        let path = self.output_dir();
        files::ensure_private(&path, false)?;
        files::ensure_private(&self.cache_path(), false)?;
        let digest = files::digest(path.as_os_str().as_bytes());
        Ok(self.cache_path().join(format!("destination-{digest}")))
    }

    /// The node scopes evidence to both the destination path hash and its
    /// device/inode. Only the current isolated attempt's exact directory counts.
    pub fn receipt_dir(&self) -> Result<PathBuf> {
        let cache = self.destination_cache()?;
        let m = fs::metadata(self.output_dir())?;
        Ok(cache.join(format!(
            "evidence/archive-batches/destination-{:016x}-{:016x}",
            m.dev(),
            m.ino()
        )))
    }

    pub(crate) fn cohort_root(&self) -> Result<PathBuf> {
        Ok(self.destination_cache()?.join("work").join(format!(
            "root-cohort-{}-{}",
            self.epoch,
            self.through()
        )))
    }

    /// A replay order uses a fresh cache and starts one root-cohort run.
    /// Never pick the newest run or infer ownership from a filename alone.
    pub(crate) fn staged_archives(&self, pid: u32, issued: i64) -> Result<Option<PathBuf>> {
        if source::modern_epoch(self.epoch) {
            // An ordinary singleton records directly in its private output
            // directory. It never creates a historical staging cohort.
            return Ok(None);
        }
        #[derive(Deserialize)]
        #[serde(deny_unknown_fields)]
        struct Run {
            schema: String,
            status: String,
            start_epoch: u64,
            end_epoch: u64,
            manifest_fingerprint: String,
        }
        let root = self.cohort_root()?;
        let work = root.parent().context("missing cohort work directory")?;
        for path in [
            work.parent().context("missing destination cache")?,
            work,
            &root,
        ] {
            match path.symlink_metadata() {
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
                Err(e) => return Err(e.into()),
                Ok(_) => files::ensure_private(path, false)?,
            }
        }
        let mut runs = fs::read_dir(root)?;
        let Some(entry) = runs.next().transpose()? else {
            return Ok(None);
        };
        ensure!(runs.next().is_none(), "ambiguous private cohort run");
        let name = entry.file_name();
        let stamp = name
            .to_str()
            .and_then(|s| s.strip_prefix(&format!("run-{pid}-")))
            .context("foreign private cohort run")?;
        let ns: u64 = stamp.parse()?;
        ensure!(
            stamp == ns.to_string()
                && (issued..=crate::state::now()).contains(&((ns / 1_000_000_000) as i64)),
            "private cohort run outside current order"
        );
        let run = entry.path();
        files::ensure_private(&run, false)?;
        let marker: Run =
            serde_json::from_slice(&files::small(&run.join("cohort-state.json"), 4096)?)?;
        ensure!(
            marker.schema == "jetstreamer-root-cohort-run-v1"
                && marker.status == "running-private"
                && marker.start_epoch == self.epoch
                && marker.end_epoch == self.through()
                && marker.manifest_fingerprint == self.manifest_fingerprint,
            "private cohort does not match replay plan"
        );
        let archives = run.join("archives");
        files::ensure_private(&archives, false)?;
        Ok(Some(archives))
    }

    /// Reconcile an acknowledged producer, or the same operation after a
    /// controller restart. The caller must prove the OS invocation and guard
    /// have both succeeded and drained before consuming this evidence.
    pub fn finish(&self) -> Result<Archive> {
        self.finish_checked(|_, _, _| Ok(()))
    }

    /// As [Self::finish], checking the guardian before each 1 MiB chunk and
    /// after the last read of every archive, including a private tail. Each
    /// callback reports that member's epoch, bytes hashed and expected length.
    pub(crate) fn finish_checked(
        &self,
        mut guard: impl FnMut(u64, u64, u64) -> Result<()>,
    ) -> Result<Archive> {
        self.validate()?;
        if source::modern_epoch(self.epoch) {
            return self.finish_agave(&mut guard);
        }
        let dir = self.receipt_dir()?;
        files::ensure_private(&dir, false)?;
        let mut entries = fs::read_dir(&dir)?;
        let entry = entries.next().context("no committed batch")??;
        ensure!(entries.next().is_none(), "ambiguous publication receipts");
        let bytes = files::small(&entry.path(), 32 << 20)?;
        let binding = Bound {
            path: entry.path(),
            sha256: files::digest(&bytes),
        };
        let archive = self.checked_archive(binding, &bytes, Verification::Contents(&mut guard))?;
        ensure!(
            entry.file_name().to_str() == Some(&format!("batch-{}.json", archive.transaction_id))
                && self.receipt_dir()? == dir,
            "private receipt name or destination changed"
        );
        Ok(archive)
    }

    /// The controller retains a digest-bound copy outside the replay cache.
    /// Check the exact batch identities and both small sidecars here. The
    /// controller must never block on hundreds of GB of archive hashing.
    pub fn revalidate_archive(&self, archive: &Archive) -> Result<()> {
        self.validate()?;
        self.recheck_retained(archive, Verification::Identities)
    }

    /// The original receipt stays byte-for-byte intact. A checked transfer
    /// moves the ledger as a directory, preserving the destination inode and
    /// every file identity. Only the physical lookup root changes.
    pub(crate) fn check_relocated(&self, source: &Archive, ledger: &Path) -> Result<()> {
        self.validate()?;
        ensure!(
            self.storage.is_none()
                && self.private_tail.is_none()
                && source.path == self.archive_path()
                && ledger != self.output_dir()
                && !self.output_dir().try_exists()?,
            "ambiguous diagnostic output"
        );
        self.recheck_retained(source, Verification::Relocated(ledger))
    }

    fn recheck_retained(&self, archive: &Archive, mode: Verification<'_>) -> Result<()> {
        let bytes = archive.receipt.read()?;
        ensure!(
            self.checked_archive(archive.receipt.clone(), &bytes, mode)? == *archive,
            "retained receipt and local archive differ"
        );
        Ok(())
    }

    fn receipt_epochs(&self) -> Result<Vec<u64>> {
        ensure!(
            self.private_tail.is_none() || (self.epoch, self.private_tail) == (259, Some(260)),
            "unsupported private replay cohort"
        );
        Ok(std::iter::once(self.epoch)
            .chain(self.private_tail)
            .collect())
    }

    fn checked_archive(
        &self,
        receipt: Bound,
        bytes: &[u8],
        mode: Verification<'_>,
    ) -> Result<Archive> {
        if source::modern_epoch(self.epoch) {
            return self.checked_agave(receipt, bytes, mode);
        }
        let r: Receipt = serde_json::from_slice(bytes)?;
        let epochs = self.receipt_epochs()?;
        ensure!(
            r.schema == "jetstreamer-root-cohort-publication-receipt-v2"
                && files::sha(&r.transaction_id)
                && r.transaction_id.bytes().any(|b| b != b'0')
                && r.manifest_fingerprint == self.manifest_fingerprint
                && r.epochs == epochs
                && r.outcome.kind == "committed"
                && r.outcome
                    .members
                    .iter()
                    .map(|m| m.epoch)
                    .eq(epochs.iter().copied()),
            "wrong or uncommitted publication receipt"
        );
        let c = self.cohort()?;
        let gate = &r.root_checkpoint_gate;
        ensure!(
            gate.kind == "sealed-root-checkpoint-cohort"
                && gate.version == 1
                && gate
                    .members
                    .iter()
                    .map(|m| m.epoch)
                    .eq(epochs.iter().copied())
                && gate.members[0].bootstrap.slot == c.slot
                && gate.members[0].bootstrap.accounts_hash == c.hash
                && gate
                    .members
                    .windows(2)
                    .all(|pair| pair[0].terminal == pair[1].bootstrap)
                && gate
                    .verified_manifest_checkpoints
                    .iter()
                    .map(|cp| (cp.slot, cp.accounts_hash))
                    .eq(c.checkpoints.iter().copied())
                && c.checkpoints
                    .last()
                    .is_some_and(|&(slot, _)| slot >= self.through() * SLOTS),
            "checkpoint sequence, bootstrap or carried state mismatch"
        );
        for m in &gate.members {
            let first = m.epoch * SLOTS;
            let end = first + SLOTS;
            // A checkpoint in a skipped suffix cannot be covered by the
            // following epoch. Warmup roots belong to the first member.
            let roots_match = c
                .checkpoints
                .iter()
                .filter(|&&(slot, _)| slot < end && (m.epoch == self.epoch || slot >= first))
                .all(|&(slot, hash)| {
                    slot < m.terminal.slot
                        || (slot == m.terminal.slot && m.terminal.accounts_hash == hash)
                });
            ensure!(
                m.bootstrap.slot_complete
                    && m.terminal.slot_complete
                    && (first..end).contains(&m.terminal.slot)
                    && m.terminal.next_write_version >= m.bootstrap.next_write_version
                    && m.terminal.transaction_count >= m.bootstrap.transaction_count
                    && m.terminal.tick_height > m.bootstrap.tick_height
                    && roots_match,
                "invalid epoch {} terminal or manifest checkpoint",
                m.epoch
            );
        }
        ensure!(
            r.publication_context_base64 == self.encode_context(gate)?,
            "receipt and durable publication context disagree"
        );

        let out = self.output_dir();
        if let Verification::Relocated(actual) = &mode {
            r.check_at(&out, actual)?;
        } else {
            r.check_pairs(&out)?;
        }
        if let Verification::Contents(guard) = mode {
            for member in &r.outcome.members {
                let path = out.join(format!("epoch-{}.jet", member.epoch));
                let archive = files::measure_progress(&path, None, |read| {
                    guard(member.epoch, read, member.committed_archive.length)
                })?;
                ensure!(
                    archive.sha256 == member.archive_sha256
                        && archive.identity == member.committed_archive,
                    "committed archive changed for epoch {}",
                    member.epoch
                );
            }
            // Hashing the second archive can take a long time. Rebind every
            // member, including the first pair, before exposing any result.
            r.check_pairs(&out)?;
        }
        ensure!(
            files::small(&receipt.path, 32 << 20)? == bytes,
            "committed receipt changed"
        );
        let member = &r.outcome.members[0];
        let terminal = &gate.members[0].terminal;
        Ok(Archive {
            epoch: self.epoch,
            path: self.archive_path(),
            bytes: member.committed_archive.length,
            sha256: member.archive_sha256.clone(),
            identity: member.committed_archive.clone(),
            transaction_id: r.transaction_id,
            receipt,
            terminal_slot: terminal.slot,
            terminal_blockhash: bs58::encode(terminal.last_blockhash).into_string(),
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
            epochs: self.receipt_epochs()?,
            gate,
        };
        let bytes = serde_json::to_vec(&ctx)?;
        ensure!(
            bytes.len() <= 4 << 20,
            "oversized durable publication context"
        );
        Ok(STANDARD.encode(bytes))
    }

    #[cfg(test)]
    pub(super) fn test_context(&self, gate: Value) -> Result<String> {
        self.encode_context(&serde_json::from_value(gate)?)
    }
}

impl Receipt {
    fn check_pairs(&self, out: &Path) -> Result<()> {
        self.check_at(out, out)
    }

    fn check_at(&self, recorded: &Path, out: &Path) -> Result<()> {
        files::ensure_private(out, false)?;
        let dest = fs::metadata(out)?;
        ensure!(
            self.destination.path_base64 == b64(recorded)
                && self.destination.device == dest.dev()
                && self.destination.inode == dest.ino(),
            "destination rebound"
        );
        for m in &self.outcome.members {
            let path = out.join(format!("epoch-{}.jet", m.epoch));
            let checksum = out.join(format!("epoch-{}.jet.sha256", m.epoch));
            ensure!(
                m.archive_path_base64 == b64(&recorded.join(format!("epoch-{}.jet", m.epoch)))
                    && m.checksum_path_base64
                        == b64(&recorded.join(format!("epoch-{}.jet.sha256", m.epoch)))
                    && m.manifest_path_base64.is_none()
                    && m.initial_archive.is_none()
                    && m.initial_manifest.is_none()
                    && m.initial_checksum.is_none()
                    && m.committed_manifest.is_none()
                    && m.committed_archive.length > 0
                    && m.committed_archive == files::identity(&path)?
                    && m.committed_checksum == files::identity(&checksum)?,
                "replaced output or partial historical segment for epoch {}",
                m.epoch
            );
            let sidecar = format!("{}  epoch-{}.jet\n", m.archive_sha256, m.epoch);
            ensure!(
                files::sha(&m.archive_sha256) && files::small(&checksum, 80)? == sidecar.as_bytes(),
                "noncanonical checksum for epoch {}",
                m.epoch
            );
        }
        Ok(())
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
    Local,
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
    fn expectation(&self, epoch: u64, binding: &Bound) -> Result<Expectation> {
        let e: Expectation = self.document(binding)?;
        let first = epoch * SLOTS;
        let last = first + SLOTS - 1;
        ensure!(
            e.epoch == epoch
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
            self.evidence(b)?;
        }
        if let Some(s) = &e.successor {
            let req: Value = self.document(&s.request)?;
            let block: Value = self.document(&s.response)?;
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
        }
        if let Some(hash) = &e.provenance_sha256 {
            ensure!(files::sha(hash), "invalid expected provenance digest");
        }
        Ok(e)
    }
}

/// Independent draft inputs have local custody. They can establish continuity
/// for preparation, but can never substitute for a sealed enrollment.
pub(super) fn audit_expectations(
    inputs: &BTreeMap<u64, Bound>,
    cohort: &source::Cohort,
) -> Result<Vec<u64>> {
    let mut previous: Option<Expectation> = None;
    let mut terminals = Vec::new();
    for (&epoch, pin) in inputs {
        let e = ReaderUse::Local
            .expectation(epoch, pin)
            .with_context(|| format!("epoch {epoch} boundary"))?;
        if let Some(left) = previous {
            ensure!(
                left.terminal_slot == e.parent_slot
                    && left.terminal_blockhash == e.parent_blockhash
                    && left.successor.is_none_or(|s| s.slot <= e.terminal_slot),
                "boundary mismatch for {}/{epoch}",
                left.epoch
            );
        } else {
            ensure!(cohort.slot <= e.parent_slot, "bootstrap after first parent");
        }
        ensure!(
            cohort
                .checkpoints
                .iter()
                .all(|(slot, _)| *slot / SLOTS != epoch || *slot <= e.terminal_slot),
            "checkpoint after epoch {epoch} terminal"
        );
        terminals.push(e.terminal_slot);
        previous = Some(e);
    }
    Ok(terminals)
}

impl ReplayPlan {
    fn report_path(&self) -> PathBuf {
        self.cache_path().join("local-plugin.json")
    }

    fn reader_jobs(&self) -> Result<Vec<Job>> {
        self.validate()?;
        files::ensure_private(&self.cache_path(), false)?;
        files::ensure_private(&self.output_dir(), false)?;
        self.checked_reader(ReaderUse::Local)
    }

    pub(super) fn verify_reader(&self) -> Result<()> {
        self.checked_reader(ReaderUse::Enrollment)?;
        Ok(())
    }

    fn bound_expectation(&self, mode: &ReaderUse, p: &Reader) -> Result<Expectation> {
        let e = mode.expectation(
            self.epoch,
            p.epoch_expectations
                .get(&self.epoch)
                .context("missing epoch expectation")?,
        )?;
        if source::modern_epoch(self.epoch) {
            ensure!(
                e.provenance_sha256
                    .as_deref()
                    .is_some_and(|pin| pin.bytes().any(|b| b != b'0')),
                "Agave replay requires independently pinned archive provenance"
            );
        }
        Ok(e)
    }

    fn reader_expectation(&self, mode: &ReaderUse, p: &Reader) -> Result<Expectation> {
        let e = self.bound_expectation(mode, p)?;
        if source::modern_epoch(self.epoch) {
            let c = self.cohort()?;
            ensure!(
                c.slot <= e.parent_slot
                    && c.checkpoints
                        .last()
                        .is_some_and(|(slot, _)| *slot <= e.terminal_slot),
                "Agave snapshot or checkpoint lies beyond the proven epoch boundaries"
            );
        }
        Ok(e)
    }

    fn approved_reader(&self, mode: &ReaderUse) -> Result<(Reader, Qualification)> {
        let reader = self
            .reader
            .as_ref()
            .context("a pinned current-reader plan is required")?;
        let p: Reader = mode.document(reader)?;
        let q: Qualification = mode.document(&p.qualification)?;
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
        if let Some(stack) = q.minimum_thread_stack_bytes {
            ensure!(
                (2 << 20..=64 << 20).contains(&stack),
                "invalid thread stack"
            );
        }
        Ok((p, q))
    }

    fn checked_reader(&self, mode: ReaderUse) -> Result<Vec<Job>> {
        let (p, q) = self.approved_reader(&mode)?;
        let archive = self.archive_path();
        if matches!(mode, ReaderUse::Local) {
            ensure!(
                (1..=p.maximum_archive_bytes).contains(&files::identity(&archive)?.length),
                "archive exceeds reader limits"
            );
        }
        let e = self.reader_expectation(&mode, &p)?;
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
            args.extend([
                "--expected-successor".into(),
                s.slot.to_string(),
                e.terminal_slot.to_string(),
                e.terminal_blockhash,
            ]);
        }
        if let Some(hash) = e.provenance_sha256 {
            args.extend(["--expected-provenance-sha256".into(), hash]);
        }
        let mut env = BTreeMap::new();
        if let Some(stack) = q.minimum_thread_stack_bytes {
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
        self.recheck_retained(archive, Verification::Contents(&mut |_, _, _| Ok(())))?;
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

#[cfg(test)]
mod tail_tests;

mod agave;
mod live;
