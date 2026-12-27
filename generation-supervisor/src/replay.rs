//! Historical root-checkpoint cohorts and in-process Agave v3 singleton replay.
//!
//! Import an audited v4 snapshot inventory with [ReplayTemplate::expand]. A lane
//! owns one whole cohort and a fresh private root. A private look-ahead
//! epoch participates in verification only, never in delivery.
//!
//! The caller records and reserves the root **before** staging. Run each [Job]
//! in its own supervised scope with a clean environment and closed stdin. Only
//! gcloud uses the login owner's SDK configuration. Verify returned metadata,
//! stage an exact generation, then install it. Require a successful drained
//! invocation and guard before [ReplayPlan::finish] or [ReplayPlan::accept_local].
//! Reconciliation can re-read these proofs without starting the producer again.
//! Ordinary jetstreamer-r2 sync performs both local checks internally. The
//! separate [ReplayPlan::local_checks] entry point is for standalone verification.
//!
//! [example_template] shows the historical input format. For Agave v3 omit
//! workers, pin the in-process node, and supply an independent current-reader
//! expectation including its provenance SHA-256. Both routes require canonical
//! mainnet genesis.bin and a reviewed report fingerprint.
//! A changed build or source selection requires a new attempt root.
use std::{collections::BTreeMap, fs, os::unix::fs::MetadataExt, path::PathBuf};

use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

mod checks;
mod files;
mod source;
pub use checks::Archive;
pub(crate) use checks::TailMember;
pub(crate) use files::Identity;
pub(crate) use files::pacing::limit_snapshot_reads;
pub use files::{BootstrapHandoff, Bound, FileProof};
use files::{absolute, ensure_private, utf8};
pub(crate) use source::audit_tail;
pub use source::{
    AGAVE_V3, PrivateTail, ReplayTemplate, Snapshot, WorkerRepair, audit_cohort, example_template,
    modern_epoch, runtime,
};

const SLOTS: u64 = 432_000;
const GENESIS: &str = "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0";

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CommandSpec {
    pub program: PathBuf,
    pub args: Vec<String>,
    pub env: BTreeMap<String, String>,
}

pub type Job = CommandSpec;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Gcloud {
    pub executable: PathBuf,
    pub config: PathBuf,
    pub account: String,
    pub billing_project: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReplayPlan {
    pub epoch: u64,
    /// Last private member. Keep pre-existing singleton order hashes stable.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub private_tail: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub slot_ranges: Option<Bound>,
    pub root: PathBuf,
    pub snapshot: Snapshot,
    /// An explicitly released, fully sealed predecessor, never a partial.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub bootstrap_handoff: Option<Box<BootstrapHandoff>>,
    pub manifest: PathBuf,
    pub manifest_fingerprint: String,
    pub node: Bound,
    /// Execution image. For historical replay this pins a separate binary.
    /// In-process Agave plans bind this to the exact selected node itself.
    pub worker: Bound,
    pub genesis: PathBuf,
    pub threads: usize,
    /// Same bound current-reader plan consumed by jetstreamer-r2 sync.
    #[serde(default)]
    pub reader: Option<Bound>,
    /// Byte length observed for this epoch's Old Faithful CAR (planning only).
    #[serde(default)]
    pub car_bytes: Option<u64>,
    #[serde(default)]
    pub storage: Option<StorageDirs>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StorageDirs {
    pub snapshot: PathBuf,
    pub cache: PathBuf,
    pub output: PathBuf,
}

impl ReplayPlan {
    pub fn through(&self) -> u64 {
        self.private_tail.unwrap_or(self.epoch)
    }

    pub fn with_storage(
        mut self,
        snapshot_dir: PathBuf,
        cache_dir: PathBuf,
        output_dir: PathBuf,
    ) -> Result<Self> {
        self.storage = Some(StorageDirs {
            snapshot: snapshot_dir,
            cache: cache_dir,
            output: output_dir,
        });
        self.validate()?;
        Ok(self)
    }

    pub fn validate(&self) -> Result<()> {
        runtime(self.epoch)?;
        for path in [&self.root, &self.manifest, &self.genesis] {
            absolute(path)?;
        }
        self.node.validate()?;
        self.worker.validate()?;
        if modern_epoch(self.epoch) {
            ensure!(
                self.worker == self.node && self.private_tail.is_none(),
                "Agave singleton requires one in-process executable"
            );
        }
        if let Some(s) = &self.storage {
            for p in [&s.snapshot, &s.cache, &s.output] {
                absolute(p)?;
            }
            ensure!(
                s.snapshot != s.cache
                    && s.snapshot != s.output
                    && s.cache != s.output
                    && s.snapshot.parent() == s.cache.parent()
                    && s.snapshot.parent() == s.output.parent(),
                "artifact directories must be disjoint siblings"
            );
        }
        ensure!(
            (1..=256).contains(&self.threads),
            "invalid replay thread budget"
        );
        ensure!(self.car_bytes != Some(0), "zero-sized CAR");
        if let Some(reader) = &self.reader {
            reader.validate()?;
        }
        let cohort = self.cohort()?;
        if modern_epoch(self.epoch) {
            cohort.agave_hashes()?;
        }
        ensure!(
            cohort.bootstrap == self.snapshot,
            "snapshot differs from audited cohort"
        );
        if let Some(pin) = &self.bootstrap_handoff {
            pin.check_plan(self)?;
        }
        Ok(())
    }

    pub fn car_bytes(&self) -> Option<u64> {
        self.car_bytes
    }
    pub fn snapshot_uri(&self) -> String {
        self.snapshot.uri()
    }
    pub fn snapshot_dir(&self) -> PathBuf {
        self.storage
            .as_ref()
            .map_or_else(|| self.root.clone(), |s| s.snapshot.clone())
    }
    pub fn snapshot_path(&self) -> PathBuf {
        self.snapshot_dir()
            .join(self.snapshot.name.rsplit('/').next().unwrap_or_default())
    }
    pub fn staging_path(&self) -> PathBuf {
        self.snapshot_dir().join("snapshot.partial")
    }
    pub fn cache_path(&self) -> PathBuf {
        self.storage
            .as_ref()
            .map_or_else(|| self.root.join("state"), |s| s.cache.clone())
    }
    pub fn output_dir(&self) -> PathBuf {
        self.storage
            .as_ref()
            .map_or_else(|| self.root.join("ledger"), |s| s.output.clone())
    }
    pub fn archive_path(&self) -> PathBuf {
        self.output_dir().join(format!("epoch-{}.jet", self.epoch))
    }

    fn producer_inputs(&self) -> Result<Vec<u8>> {
        self.validate()?;
        self.check_ranges()?;
        Self::verify_producer(
            &self.node,
            (!modern_epoch(self.epoch)).then_some(&self.worker),
            &self.genesis,
        )
    }

    fn verify_producer(
        node: &Bound,
        worker: Option<&Bound>,
        genesis: &std::path::Path,
    ) -> Result<Vec<u8>> {
        node.executable()?;
        if let Some(worker) = worker {
            worker.executable()?;
        }
        let bytes = files::small(genesis, 132_347)?;
        ensure!(
            bytes.len() == 132_347 && files::digest(&bytes) == GENESIS,
            "wrong mainnet genesis"
        );
        Ok(bytes)
    }

    /// Verify immutable inputs without fetching a branch, contacting a cloud
    /// service, executing binaries, creating directories or requiring an archive.
    /// The qualified publisher still performs live branch and capacity checks.
    pub fn verify_enrollment(&self) -> Result<()> {
        self.producer_inputs()?;
        self.verify_reader()?;
        Ok(())
    }

    /// Construct a producer command only after all immutable inputs have been
    /// checked. No fallback to unpinned gcloud downloads or ambient worker paths.
    pub fn replay(&self) -> Result<Job> {
        self.replay_checked(|_| Ok(()))
    }

    /// As [Self::replay], checking the guardian before each 1 MiB snapshot
    /// chunk and after the last read. An error stops before preparing output.
    pub(crate) fn replay_checked(&self, guard: impl FnMut(u64) -> Result<()>) -> Result<Job> {
        self.prepare_replay(|| self.verify_snapshot_progress(guard).map(|_| ()))
    }

    pub(crate) fn diagnostic_replay(
        &self,
        source: &FileProof,
        guard: impl FnMut(u64, Option<u64>) -> Result<()>,
    ) -> Result<Job> {
        self.prepare_replay(|| self.diagnostic_snapshot(source, guard))
    }

    fn prepare_replay(&self, snapshot: impl FnOnce() -> Result<()>) -> Result<Job> {
        let bytes = self.producer_inputs()?;
        if modern_epoch(self.epoch) || self.reader.is_some() {
            self.verify_reader()?;
        }
        snapshot()?;
        let out = self.output_dir();
        let cache = self.cache_path();
        ensure_private(&out, self.storage.is_none())?;
        ensure_private(&cache, self.storage.is_none())?;
        ensure!(
            fs::metadata(&out)?.dev() == fs::metadata(&cache)?.dev(),
            "node private run root must share output filesystem"
        );
        for entry in fs::read_dir(&out)? {
            ensure!(
                entry?.file_name() == "genesis.bin",
                "existing producer output requires reconciliation"
            );
        }
        ensure!(
            fs::read_dir(&cache)?.next().is_none(),
            "existing node state requires reconciliation or a new attempt"
        );
        // The node otherwise fetches genesis implicitly, outside the login broker.
        files::put_once(&out.join("genesis.bin"), &bytes)?;
        if modern_epoch(self.epoch) {
            files::put_once(
                &self.agave_hashes_path(),
                self.cohort()?.agave_hashes()?.as_bytes(),
            )?;
        }
        self.node_job()
    }

    fn agave_hashes_path(&self) -> PathBuf {
        self.cache_path().join("epoch-hashes.txt")
    }

    /// Reconstruct the cache inputs from the failed order's own pinned manifest.
    /// A later attempt may have selected a different bootstrap.
    pub(crate) fn agave_cache_inputs(&self) -> Result<(u64, String)> {
        let cohort = self.cohort()?;
        ensure!(
            modern_epoch(self.epoch)
                && self.private_tail.is_none()
                && self.node == self.worker
                && self.snapshot == cohort.bootstrap,
            "wrong Agave cache plan"
        );
        Ok((cohort.slot, cohort.agave_hashes()?))
    }

    fn agave_plan_digest(&self) -> Result<String> {
        Ok(files::digest(&serde_json::to_vec(self)?))
    }

    fn check_ranges(&self) -> Result<()> {
        Self::verify_ranges(self.slot_ranges.as_ref(), self.epoch, self.through())
    }

    fn verify_ranges(pin: Option<&Bound>, first: u64, last: u64) -> Result<()> {
        #[derive(Deserialize)]
        #[serde(deny_unknown_fields)]
        struct Ranges {
            schema: String,
            entries: Vec<Entry>,
        }
        #[derive(Deserialize)]
        #[serde(deny_unknown_fields)]
        struct Entry {
            epoch: u64,
            path: PathBuf,
            sha256: String,
        }
        let Some(pin) = pin else {
            return Ok(());
        };
        let ranges: Ranges = serde_json::from_slice(&pin.read()?)?;
        ensure!(
            ranges.schema == "jetstreamer-local-slot-ranges-overrides-v1"
                && ranges.entries.iter().map(|e| e.epoch).eq(first - 1..=last),
            "slot range coverage differs from replay"
        );
        for row in ranges.entries {
            let table = Bound {
                path: row.path,
                sha256: row.sha256,
            };
            ensure!(
                table.read()?.len() == 12 * SLOTS as usize,
                "wrong slot range table length"
            );
        }
        Ok(())
    }

    fn node_job(&self) -> Result<Job> {
        let out = self.output_dir();
        let cache = self.cache_path();
        let private = utf8(&cache)?.to_owned();
        let threads = self.threads.to_string();
        let mut env = BTreeMap::from([
            ("JETSTREAMER_PRIVATE_RUN_ROOT".into(), private.clone()),
            ("JETSTREAMER_EPOCH_ATTEMPTS".into(), "1".into()),
            ("TMPDIR".into(), private.clone()),
            ("HOME".into(), private),
            ("RUST_LOG".into(), "info".into()),
        ]);
        if let Some(pin) = &self.slot_ranges {
            env.insert(
                "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST".into(),
                utf8(&pin.path)?.into(),
            );
            env.insert(
                "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256".into(),
                pin.sha256.clone(),
            );
        }
        for key in [
            "JETSTREAMER_THREADS",
            "JETSTREAMER_REPLAY_THREADS",
            "JETSTREAMER_RIPGET_THREADS",
            "RAYON_NUM_THREADS",
            "TOKIO_WORKER_THREADS",
        ] {
            env.insert(key.into(), threads.clone());
        }
        let route = runtime(self.epoch)?;
        if route == AGAVE_V3 {
            // Agave uses the ordinary verified single-epoch path. Supplying
            // both overrides suppresses the node's own GCS selection. No
            // --range-info, which would suppress the final archive readback.
            return Ok(Job {
                program: self.node.path.clone(),
                args: vec![
                    self.epoch.to_string(),
                    utf8(&out)?.into(),
                    "--verify".into(),
                    format!("--snapshot-archive={}", utf8(&self.snapshot_path())?),
                    format!("--epoch-hashes={}", utf8(&self.agave_hashes_path())?),
                    format!("--replay-scratch={}", utf8(&cache.join("scratch"))?),
                    format!("--agave-receipt={}", self.agave_plan_digest()?),
                ],
                env,
            });
        }
        env.insert("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME".into(), "yes".into());
        env.insert("JETSTREAMER_HISTORICAL_POH_THREADS".into(), threads);
        let ver = route.trim_start_matches("solana-v").replace('.', "_");
        env.insert(
            format!("JETSTREAMER_HISTORICAL_WORKER_V{ver}"),
            utf8(&self.worker.path)?.into(),
        );
        Ok(Job {
            program: self.node.path.clone(),
            args: vec![
                match self.private_tail {
                    Some(last) => format!("{}-{last}", self.epoch),
                    None => self.epoch.to_string(),
                },
                utf8(&out)?.into(),
                "--verify".into(),
                "--root-checkpoint-cohort".into(),
                format!("--cohort-manifest={}", utf8(&self.manifest)?),
                format!(
                    "--cohort-manifest-fingerprint={}",
                    self.manifest_fingerprint
                ),
                format!("--snapshot-archive={}", utf8(&self.snapshot_path())?),
            ],
            env,
        })
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Progress {
    pub warmup: bool,
    pub slot: Option<u64>,
    pub transactions: Option<u64>,
    pub accounts: Option<u64>,
    pub slots_per_sec: Option<f64>,
}

/// jetstreamer-node resets its counters between warmup and recording. A final
/// progress line is never evidence of a successful publication.
pub fn parse_progress(line: &str) -> Option<Progress> {
    if line.len() > 16 * 1024 {
        return None;
    }
    let mut words = line.split_ascii_whitespace();
    let phase = words.find(|word| matches!(*word, "warmup" | "progress"))?;
    if words.next()? != "slot" {
        return None;
    }
    let (slot, target) = words.next()?.split_once('/')?;
    let slot = slot.parse::<u64>().ok()?;
    if slot == 0 || slot > target.parse().ok()? {
        return None;
    }
    let percent = words
        .next()?
        .strip_prefix('(')?
        .strip_suffix("%)")?
        .parse::<f64>()
        .ok()?;
    if !(0.0..=100.0).contains(&percent) {
        return None;
    }
    let transactions = words.next()?.strip_prefix("txs=")?.parse().ok()?;
    let accounts = words.next()?.strip_prefix("accounts=")?.parse().ok()?;
    let rate = words.next()?.strip_prefix("slots_per_sec=")?;
    let slots_per_sec = if rate == "n/a" {
        None
    } else {
        let r = rate.parse::<f64>().ok()?;
        if !r.is_finite() || r < 0. {
            return None;
        }
        Some(r)
    };
    Some(Progress {
        warmup: phase == "warmup",
        slot: Some(slot),
        transactions: Some(transactions),
        accounts: Some(accounts),
        slots_per_sec,
    })
}

#[cfg(test)]
pub(crate) mod tests;
