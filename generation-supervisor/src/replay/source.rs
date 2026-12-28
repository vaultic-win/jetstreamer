//! Import reviewed jetstreamer-gcs-snapshot-preflight-v4 reports. Match the
//! registry in jetstreamer-node/src/compatibility.rs including explicit gaps.
//! The node independently repeats its registry and sealed-manifest checks.
use super::{Bound, Gcloud, Job, ReplayPlan, SLOTS, files};
use anyhow::{Context, Result, bail, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
};

pub const AGAVE_V3: &str = "agave-v3";

/// This is the supervisor's supported modern campaign range, not a statement
/// that Old Faithful has published an epoch or that its inputs are ready.
pub const fn modern_epoch(epoch: u64) -> bool {
    matches!(epoch, 1_000..=crate::tip::MAX_EPOCH)
}

pub fn runtime(epoch: u64) -> Result<&'static str> {
    Ok(match epoch {
        201 | 202 | 204 | 206 | 213 => "solana-v1.6.16",
        203 | 205 | 207..=212 => bail!(
            "epoch {epoch} is a historical runtime gap requiring a separately qualified route"
        ),
        214..=215 => "solana-v1.6.17",
        216..=232 => "solana-v1.6.20",
        233..=265 => "solana-v1.7.15",
        266..=300 => "solana-v1.8.11",
        _ if modern_epoch(epoch) => AGAVE_V3,
        _ => bail!("epoch {epoch} outside supported replay ranges"),
    })
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Snapshot {
    pub bucket: String,
    pub name: String,
    pub generation: String,
    pub size: u64,
    pub crc32c: String,
    pub md5_hash: Option<String>,
}
impl Snapshot {
    pub fn uri(&self) -> String {
        format!("gs://{}/{}#{}", self.bucket, self.name, self.generation)
    }

    /// Compare exact raw and normalized gcloud fields. An absent MD5 is only
    /// admissible for a v4 manifest with explicit null. Do not log SDK output.
    pub fn accept_metadata(&self, bytes: &[u8]) -> Result<()> {
        ensure!(bytes.len() <= 64 * 1024, "oversized GCS response");
        let reply: Metadata = serde_json::from_slice(bytes)
            .map_err(|_| anyhow::anyhow!("invalid GCS object metadata"))?;
        ensure!(
            reply.bucket == self.bucket
                && reply.name == self.name
                && decimal(&reply.generation)? == self.generation
                && decimal(&reply.size)? == self.size.to_string(),
            "GCS object or generation changed"
        );
        let id = format!("{}/{}/{}", self.bucket, self.name, self.generation);
        ensure!(
            (reply.id.is_some() || reply.storage_url.is_some())
                && reply.id.is_none_or(|x| x == id)
                && reply.storage_url.is_none_or(|x| x == self.uri()),
            "GCS response lacks exact generation-bound identity"
        );
        ensure!(
            (reply.crc32c.is_some() || reply.crc32c_hash.is_some())
                && [reply.crc32c, reply.crc32c_hash]
                    .into_iter()
                    .flatten()
                    .all(|v| v == self.crc32c),
            "GCS CRC32C changed"
        );
        let md5 = [reply.raw_md5, reply.md5_hash];
        ensure!(
            md5.iter().any(Option::is_some) == self.md5_hash.is_some()
                && md5
                    .iter()
                    .flatten()
                    .all(|v| Some(v) == self.md5_hash.as_ref()),
            "GCS MD5 changed"
        );
        Ok(())
    }
}

#[derive(Deserialize)]
struct Metadata {
    bucket: String,
    name: String,
    generation: Value,
    size: Value,
    id: Option<String>,
    storage_url: Option<String>,
    crc32c: Option<String>,
    crc32c_hash: Option<String>,
    #[serde(rename = "md5Hash")]
    raw_md5: Option<String>,
    md5_hash: Option<String>,
}

fn decimal(v: &Value) -> Result<String> {
    if let Some(n) = v.as_u64() {
        return Ok(n.to_string());
    }
    let s = v.as_str().context("invalid GCS integer")?;
    ensure!(
        s.parse::<u64>()?.to_string() == s,
        "invalid decimal GCS integer"
    );
    Ok(s.into())
}
pub(super) fn hash32(s: &str) -> Result<[u8; 32]> {
    ensure!((32..=44).contains(&s.len()), "invalid hash length");
    let mut hash = [0; 32];
    ensure!(
        bs58::decode(s).onto(&mut hash[..]).ok() == Some(32),
        "invalid block or accounts hash"
    );
    Ok(hash)
}
fn base64(v: &str, bytes: usize) -> Result<()> {
    ensure!(v.len() <= 24, "oversized checksum");
    let hash = STANDARD.decode(v)?;
    ensure!(
        hash.len() == bytes && STANDARD.encode(hash) == v,
        "invalid base64 checksum"
    );
    Ok(())
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Record {
    accounts_hash: String,
    anchor_slot: u64,
    crc32c: String,
    extension: String,
    generation: u64,
    md5_hash: Value,
    size: u64,
    slot: u64,
    source: String,
    uri: String,
    versioned_uri: String,
}
impl Record {
    fn snapshot(&self, bucket: &str, allow_hourly: bool, extensions: &[&str]) -> Result<Snapshot> {
        ensure!(
            self.generation > 0 && self.size > 0 && self.size <= 5 * (1u64 << 40),
            "invalid GCS object generation or length"
        );
        hash32(&self.accounts_hash)?;
        ensure!(
            extensions.contains(&self.extension.as_str()),
            "snapshot extension incompatible with runtime"
        );
        let name = format!(
            "snapshot-{}-{}{}",
            self.slot, self.accounts_hash, self.extension
        );
        let name = match self.source.as_str() {
            "root" if self.anchor_slot == self.slot => format!("{}/{name}", self.slot),
            "hourly" if allow_hourly && self.anchor_slot <= self.slot => {
                format!("{}/hourly/{name}", self.anchor_slot)
            }
            "hourly" if !allow_hourly => bail!("hourly snapshots require a single-epoch bootstrap"),
            _ => bail!("invalid checkpoint or bootstrap anchor"),
        };
        ensure!(
            self.uri == format!("{bucket}/{name}")
                && self.versioned_uri == format!("{}#{}", self.uri, self.generation),
            "unbound snapshot name or generation"
        );
        base64(&self.crc32c, 4)?;
        let md5_hash = match &self.md5_hash {
            Value::Null => None,
            Value::String(s) => {
                base64(s, 16)?;
                Some(s.clone())
            }
            _ => bail!("invalid v4 MD5"),
        };
        Ok(Snapshot {
            bucket: bucket
                .strip_prefix("gs://")
                .context("manifest bucket")?
                .into(),
            name,
            generation: self.generation.to_string(),
            size: self.size,
            crc32c: self.crc32c.clone(),
            md5_hash,
        })
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    accepted_extensions: Vec<String>,
    bootstrap: Record,
    first_epoch: u64,
    last_epoch: u64,
    publish_through_epoch: Option<u64>,
    publication_gate: String,
    root_checkpoints: Vec<Record>,
    runtime: String,
}
#[derive(Deserialize)]
struct Manifest {
    bucket: String,
    epoch_slots: u64,
    first_epoch: u64,
    last_epoch: u64,
    schema: String,
    publication_boundary_epoch: Option<u64>,
    verification_cohorts: Vec<Entry>,
}
#[derive(Deserialize)]
struct Envelope {
    manifest: Value,
    manifest_fingerprint: String,
}

pub(super) struct Cohort {
    pub bootstrap: Snapshot,
    pub slot: u64,
    pub hash: [u8; 32],
    pub checkpoints: Vec<(u64, [u8; 32])>,
}

impl Cohort {
    /// Match the AccountsLtHash text format of jetstreamer-node's
    /// write_epoch_hashes_file. The suffix labels the hash scheme here, even
    /// for a bootstrap whose actual archive is lz4. Include the loaded bank.
    pub(super) fn agave_hashes(&self) -> Result<String> {
        let mut names = String::new();
        for (slot, hash) in std::iter::once(&(self.slot, self.hash)).chain(&self.checkpoints) {
            let hash = bs58::encode(hash).into_string();
            names.push_str(&format!("snapshot-{slot}-{hash}.tar.zst\n"));
            ensure!(names.len() <= 1 << 20, "oversized node checkpoint set");
        }
        Ok(names)
    }
}

// Mirror the node's ASCII and integer-only canonicalization, including when
// another workspace dependency enables serde_json's preserve_order feature.
fn canonical(v: &mut Value) -> Result<()> {
    match v {
        Value::Object(obj) => {
            obj.sort_keys();
            for (k, v) in obj.iter_mut() {
                ensure!(k.is_ascii(), "non-ASCII manifest key");
                canonical(v)?;
            }
        }
        Value::Array(a) => {
            for v in a {
                canonical(v)?;
            }
        }
        Value::String(s) => ensure!(s.is_ascii(), "non-ASCII manifest value"),
        Value::Number(n) => ensure!(n.is_u64() || n.is_i64(), "non-integer manifest value"),
        _ => {}
    }
    Ok(())
}

fn load(path: &Path, pin: &str) -> Result<Manifest> {
    decode(serde_json::from_slice(&files::small(path, 16 << 20)?)?, pin)
}

fn decode(mut report: Envelope, pin: &str) -> Result<Manifest> {
    ensure!(
        pin.strip_prefix("sha256:").is_some_and(files::sha),
        "invalid manifest fingerprint"
    );
    canonical(&mut report.manifest)?;
    ensure!(
        report.manifest_fingerprint == pin
            && pin
                == format!(
                    "sha256:{}",
                    files::digest(&serde_json::to_vec(&report.manifest)?)
                ),
        "audited manifest fingerprint mismatch"
    );
    let m: Manifest = serde_json::from_value(report.manifest)?;
    ensure!(
        m.schema == "jetstreamer-gcs-snapshot-preflight-v4"
            && m.epoch_slots == SLOTS
            && matches!(
                m.bucket.as_str(),
                "gs://mainnet-beta-ledger-us-ny5"
                    | "gs://mainnet-beta-ledger-europe-fr2"
                    | "gs://mainnet-beta-ledger-asia-sg1"
            ),
        "unsupported source registry"
    );
    Ok(m)
}

impl Manifest {
    fn entry(&self, epoch: u64) -> Result<&Entry> {
        ensure!(
            (self.first_epoch..=self.last_epoch).contains(&epoch)
                && self
                    .publication_boundary_epoch
                    .is_none_or(|last| epoch <= last && last <= self.last_epoch),
            "manifest excludes epoch {epoch} from publication"
        );
        let mut entries = self
            .verification_cohorts
            .iter()
            .filter(|e| (e.first_epoch..=e.last_epoch).contains(&epoch));
        let e = entries
            .next()
            .with_context(|| format!("no cohort for epoch {epoch}"))?;
        ensure!(entries.next().is_none(), "overlapping manifest cohorts");
        Ok(e)
    }

    fn select(&self, epoch: u64, tail: Option<u64>) -> Result<Cohort> {
        let route = runtime(epoch)?;
        let e = self.entry(epoch)?;
        let last = tail.unwrap_or(epoch);
        if let Some(through) = tail {
            ensure!(
                (epoch, through) == (259, 260)
                    && (self.first_epoch, self.last_epoch) == (epoch, through)
                    && self.verification_cohorts.len() == 1
                    && self.publication_boundary_epoch == Some(epoch)
                    && e.publish_through_epoch == Some(epoch)
                    && e.bootstrap.source == "root"
                    && runtime(through)? == route,
                "expected a single 259-260 cohort with an explicit private tail"
            );
        }
        ensure!(
            e.first_epoch == epoch && e.last_epoch == last,
            "epoch {epoch} needs a jointly reserved multi-epoch cohort, cannot split it"
        );
        self.validate_entry(e, epoch)
    }

    fn validate_entry(&self, e: &Entry, publish_through: u64) -> Result<Cohort> {
        let (epoch, last) = (e.first_epoch, e.last_epoch);
        let extensions = if modern_epoch(epoch) {
            ensure!(last == epoch, "Agave replay requires a singleton");
            [".tar.zst", ".tar.lz4"]
        } else {
            [".tar.zst", ".tar.bz2"]
        };
        ensure!(
            e.publish_through_epoch.unwrap_or(epoch) == publish_through
                && e.publication_gate == "all-archives-validated-and-final-root-verified"
                && e.runtime == runtime(epoch)?
                && e.accepted_extensions.len() == 2
                && extensions
                    .iter()
                    .all(|ext| e.accepted_extensions.iter().any(|s| s == ext)),
            "incompatible runtime, extension or publication gate"
        );
        let bootstrap = e
            .bootstrap
            .snapshot(&self.bucket, epoch == last, &extensions)?;
        let first = epoch * SLOTS;
        let slot = e.bootstrap.slot;
        ensure!(
            (first - SLOTS..first).contains(&slot),
            "invalid predecessor snapshot"
        );
        let anchor = match epoch {
            204 => Some(88_127_580),
            206 => Some(88_991_050),
            213 => Some(92_015_419),
            214 => Some(92_447_542),
            216 => Some(93_311_535),
            233 => Some(100_655_540),
            266 => Some(114_910_768),
            _ => None,
        };
        ensure!(
            anchor.is_none_or(|s| slot >= s),
            "warmup outside registered runtime span"
        );
        let mut previous = slot;
        let mut checkpoints = Vec::new();
        for cp in &e.root_checkpoints {
            cp.snapshot(&self.bucket, false, &extensions)?;
            ensure!(
                cp.slot > previous && cp.slot < (last + 1) * SLOTS,
                "unordered or out-of-range root"
            );
            previous = cp.slot;
            checkpoints.push((cp.slot, hash32(&cp.accounts_hash)?));
        }
        ensure!(previous >= last * SLOTS, "no terminal root in epoch {last}");
        Ok(Cohort {
            bootstrap,
            slot,
            hash: hash32(&e.bootstrap.accounts_hash)?,
            checkpoints,
        })
    }
}

/// Run the same manifest checks on the imported planning record. The
/// separately reviewed release still has to supply its own input bindings.
pub(crate) fn audit_tail(report: &Value) -> Result<Value> {
    let pin = "sha256:972b139afcbd145e996fad058c5109e9a1e793fb1884d41b3bc5f8de2766a03b";
    let cohort = decode(serde_json::from_value(report.clone())?, pin)?.select(259, Some(260))?;
    Ok(
        json!({"manifest_fingerprint":pin, "bootstrap_slot":cohort.slot,
        "generation":cohort.bootstrap.generation, "bootstrap_bytes":cohort.bootstrap.size,
        "terminal_root":cohort.checkpoints.last().context("missing tail root")?.0,
        "replay_positions":2*SLOTS, "deliverable_epoch":259, "private_epoch":260,
        "admission":false}),
    )
}

/// Only explicitly budgeted private verification work may extend a replay.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct PrivateTail {
    pub through: u64,
    pub index_and_log_bytes: u64,
}

/// Opt-in, single-epoch production repair, separately pinned by the issuer.
/// The shared executable and all diagnostic controls keep their original pins.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct WorkerRepair {
    pub worker: Bound,
    pub base_worker_sha256: String,
    pub source_revision: String,
    pub ticket_sha256: String,
    pub failure_sha256: String,
    pub diagnostic_drain_sha256: String,
}

impl WorkerRepair {
    pub(crate) fn validate(&self, n: u64, base: &str) -> Result<()> {
        self.worker.validate()?;
        ensure!(
            runtime(n)? == "solana-v1.8.11"
                && self.base_worker_sha256 == base
                && self.worker.sha256 != base
                && self.source_revision.len() == 40
                && self
                    .source_revision
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                && self.source_revision.bytes().any(|b| b != b'0')
                && [
                    base,
                    &self.worker.sha256,
                    &self.ticket_sha256,
                    &self.failure_sha256,
                    &self.diagnostic_drain_sha256
                ]
                .into_iter()
                .all(|h| files::sha(h) && h.bytes().any(|b| b != b'0')),
            "invalid scoped historical repair"
        );
        Ok(())
    }
}

/// Reuse one sealed build set across a range. Each input report is indexed by
/// its absolute path, mapped to the separately reviewed sha256: fingerprint.
/// The parent directory must exist and each epoch gets a distinct child.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReplayTemplate {
    pub root: PathBuf,
    pub manifests: BTreeMap<PathBuf, String>,
    pub node: Bound,
    /// Isolated historical workers only. Agave runs inside the pinned node.
    #[serde(default)]
    pub workers: BTreeMap<String, Bound>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub worker_repairs: BTreeMap<u64, WorkerRepair>,
    pub genesis: PathBuf,
    pub threads: usize,
    #[serde(default)]
    pub reader: Option<Bound>,
    #[serde(default)]
    pub car_bytes: BTreeMap<u64, u64>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub private_tails: BTreeMap<u64, PrivateTail>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub slot_ranges: BTreeMap<u64, Bound>,
    /// Resolve overlaps between independent regional releases explicitly.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub manifest_for: BTreeMap<u64, PathBuf>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub readers: BTreeMap<u64, Bound>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub nodes: BTreeMap<u64, Bound>,
    /// Authorize a one-way move from private staging into managed custody.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub bootstrap_handoffs: BTreeMap<u64, super::BootstrapHandoff>,
}

struct Reviewed<'a> {
    path: &'a PathBuf,
    pin: &'a String,
    manifest: Manifest,
}

/// Report-only coverage of the configured inputs. An absent epoch has no
/// selected report. Invalid pins or ambiguous choices must stay distinct
/// from missing data. This does not qualify a reader or authorize execution.
#[derive(Default)]
pub(crate) struct ManifestCoverage {
    pub(crate) cohorts: BTreeMap<u64, (u64, u64)>,
    pub(crate) unresolved: Vec<u64>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct JointInputs {
    template: Bound,
    expectations: BTreeMap<u64, Bound>,
}

/// Check a whole public cohort without creating a ReplayPlan, granting an
/// assignment, or interpreting draft expectations as reader qualifications.
pub fn audit_cohort(inputs: &Bound, campaign: std::ops::RangeInclusive<u64>) -> Result<Value> {
    let JointInputs {
        template,
        expectations,
    } = serde_json::from_slice(&inputs.read()?)?;
    let data: Value = serde_json::from_slice(&template.read()?)?;
    let source: ReplayTemplate =
        serde_json::from_value(data.get("replay").cloned().unwrap_or(data))?;
    let mut epochs = expectations.keys().copied();
    let first = epochs.next().context("missing expectations")?;
    let last = epochs.next_back().context("expected multiple epochs")?;
    ensure!(
        first >= 201
            && first < last
            && last <= 300
            && campaign.contains(&first)
            && campaign.contains(&last)
            && expectations.keys().copied().eq(first..=last),
        "expected consecutive campaign epochs"
    );
    let (cohort, fingerprint) = source.joint(first, last)?;
    let terminals = super::checks::audit_expectations(&expectations, &cohort)?;
    let route = runtime(first)?;
    ensure!(
        source.worker_repairs.range(first..=last).next().is_none(),
        "a scoped worker cannot represent a joint cohort"
    );
    let worker = source.workers.get(route).context("missing cohort worker")?;
    let node = source.nodes.get(&first).unwrap_or(&source.node);
    ReplayPlan::verify_ranges(source.slot_ranges.get(&first), first, last)?;
    ReplayPlan::verify_producer(node, Some(worker), &source.genesis)?;
    let missing: Vec<_> = (first..=last)
        .filter(|n| source.readers.get(n).or(source.reader.as_ref()).is_none())
        .collect();
    Ok(json!({
        "inputs_sha256":inputs.sha256, "template_sha256":template.sha256,
        "first_epoch":first, "last_epoch":last, "runtime":route,
        "manifest_fingerprint":fingerprint, "bootstrap_slot":cohort.slot,
        "snapshot_bytes":cohort.bootstrap.size, "generation":cohort.bootstrap.generation,
        "terminal_root":cohort.checkpoints.last().context("missing root")?.0,
        "terminal_slots":terminals, "node_sha256":node.sha256, "worker_sha256":worker.sha256,
        "missing_reader_bindings":missing, "reader_enrollment_checked":false,
        "joint_execution_supported":false, "admission":false
    }))
}

impl ReplayTemplate {
    fn reviewed(&self) -> Result<Vec<Reviewed<'_>>> {
        self.manifests
            .iter()
            .map(|(path, pin)| {
                Ok(Reviewed {
                    path,
                    pin,
                    manifest: load(path, pin)?,
                })
            })
            .collect()
    }

    fn find_reviewed<'a>(
        &self,
        manifests: &'a [Reviewed<'a>],
        epoch: u64,
    ) -> Result<Option<&'a Reviewed<'a>>> {
        let mut matching = manifests.iter().filter(|m| {
            (m.manifest.first_epoch..=m.manifest.last_epoch).contains(&epoch)
                && self.manifest_for.get(&epoch).is_none_or(|p| p == m.path)
        });
        let selected = matching.next();
        ensure!(
            matching.next().is_none(),
            "multiple manifests for epoch {epoch}"
        );
        Ok(selected)
    }

    fn resolve<'a>(&self, manifests: &'a [Reviewed<'a>], epoch: u64) -> Result<&'a Reviewed<'a>> {
        self.find_reviewed(manifests, epoch)?
            .with_context(|| format!("no reviewed manifest for epoch {epoch}"))
    }

    /// Read the pinned reports once per projection, even when many epochs
    /// share a report. Report a grouping only for a selected public member.
    pub(crate) fn manifest_coverage(&self, epochs: &[u64]) -> ManifestCoverage {
        let mut coverage = ManifestCoverage::default();
        if epochs.is_empty() {
            return coverage;
        }
        let Ok(reports) = self.reviewed() else {
            coverage.unresolved.extend_from_slice(epochs);
            return coverage;
        };
        for &n in epochs {
            let selected = self.find_reviewed(&reports, n).and_then(|matched| {
                let Some(report) = matched else {
                    ensure!(!self.manifest_for.contains_key(&n), "invalid report choice");
                    return Ok(None);
                };
                let m = &report.manifest;
                let e = m.entry(n)?;
                let through = e.publish_through_epoch.unwrap_or(e.last_epoch);
                ensure!(
                    m.first_epoch <= e.first_epoch
                        && e.last_epoch <= m.last_epoch
                        && e.last_epoch < u64::MAX / SLOTS
                        && (n..=e.last_epoch).contains(&through),
                    "invalid cohort coverage"
                );
                m.validate_entry(e, through)?;
                Ok(Some((e.first_epoch, e.last_epoch)))
            });
            match selected {
                Ok(Some(range)) => {
                    coverage.cohorts.insert(n, range);
                }
                Ok(None) => {}
                Err(_) => coverage.unresolved.push(n),
            }
        }
        coverage
    }

    pub(super) fn joint(&self, first: u64, last: u64) -> Result<(Cohort, String)> {
        ensure!(
            first >= 201 && first < last && last <= 300,
            "invalid joint range"
        );
        self.validate_tails(|i| (first..=last).contains(&i))?;
        files::absolute(&self.root)?;
        ensure!(
            (1..=256).contains(&self.threads),
            "invalid replay thread budget"
        );
        let manifests = self.reviewed()?;
        let selected = self.resolve(&manifests, first)?;
        let m = &selected.manifest;
        let entry = m.entry(first)?;
        ensure!(
            (entry.first_epoch, entry.last_epoch) == (first, last),
            "expected one complete joint cohort"
        );
        let node = self.nodes.get(&first).unwrap_or(&self.node);
        for n in first..=last {
            // The selected entry covers the entire interval. Check for
            // overlaps and publication restrictions on every member.
            m.entry(n)?;
            ensure!(
                self.resolve(&manifests, n)?.path == selected.path
                    && runtime(n)? == entry.runtime
                    && !self.private_tails.contains_key(&n)
                    && self.nodes.get(&n).unwrap_or(&self.node) == node
                    && self.car_bytes.get(&n) != Some(&0)
                    && self
                        .slot_ranges
                        .get(&n)
                        .is_none_or(|b| Some(b) == self.slot_ranges.get(&first)),
                "inconsistent cohort inputs for epoch {n}"
            );
        }
        Ok((m.validate_entry(entry, last)?, selected.pin.clone()))
    }

    pub(crate) fn validate_tails(&self, assigned: impl Fn(u64) -> bool) -> Result<()> {
        for (&n, t) in &self.private_tails {
            ensure!(
                (n, t.through) == (259, 260)
                    && (1..(1 << 60)).contains(&t.index_and_log_bytes)
                    && !assigned(t.through),
                "private 259-260 replay requires an index/log budget and exclusive delivery of 259"
            );
        }
        Ok(())
    }
    pub fn expand(&self, first: u64, last: u64) -> Result<Vec<ReplayPlan>> {
        ensure!(
            first <= last
                && ((first >= 201 && last <= 300) || (modern_epoch(first) && modern_epoch(last))),
            "invalid replay range"
        );
        self.validate_tails(|i| (first..=last).contains(&i))?;
        files::absolute(&self.root)?;
        let manifests = self.reviewed()?;
        let mut plans = Vec::new();
        for epoch in first..=last {
            let route = runtime(epoch)?;
            let &Reviewed {
                path,
                pin,
                manifest: ref m,
            } = self.resolve(&manifests, epoch)?;
            let private_tail = self.private_tails.get(&epoch).map(|t| t.through);
            let node = self.nodes.get(&epoch).unwrap_or(&self.node);
            let worker = if route == AGAVE_V3 {
                ensure!(
                    !self.workers.contains_key(AGAVE_V3),
                    "Agave v3 is in-process and does not accept a separate worker"
                );
                node
            } else {
                self.workers
                    .get(route)
                    .with_context(|| format!("missing sealed worker {route}"))?
            };
            let worker =
                if let Some(repair) = self.worker_repairs.get(&epoch) {
                    repair.validate(epoch, &worker.sha256)?;
                    ensure!(
                        private_tail.is_none()
                            && self.workers.values().all(|w| w.path != repair.worker.path
                                && w.sha256 != repair.worker.sha256),
                        "repair requires an independent historical worker"
                    );
                    &repair.worker
                } else {
                    worker
                };
            let plan = ReplayPlan {
                epoch,
                private_tail,
                slot_ranges: self.slot_ranges.get(&epoch).cloned(),
                root: self.root.join(format!("epoch-{epoch}")),
                snapshot: m.select(epoch, private_tail)?.bootstrap,
                bootstrap_handoff: self.bootstrap_handoffs.get(&epoch).cloned().map(Box::new),
                manifest: path.clone(),
                manifest_fingerprint: pin.clone(),
                node: node.clone(),
                worker: worker.clone(),
                genesis: self.genesis.clone(),
                threads: self.threads,
                reader: self.readers.get(&epoch).or(self.reader.as_ref()).cloned(),
                car_bytes: self.car_bytes.get(&epoch).copied(),
                storage: None,
            };
            plan.validate()?;
            plans.push(plan);
        }
        Ok(plans)
    }
}

/// Fill the pins with independently reviewed hashes before expanding. Split a
/// range at gaps. Worker map keys are the exact manifest runtime identities.
pub fn example_template() -> Value {
    json!({
        "root":"/campaign/replay/attempt-001",
        "manifests":{"/campaign/inputs/epochs-253-255.json":"sha256:<manifest-fingerprint>"},
        "node":{"path":"/campaign/bin/jetstreamer-node","sha256":"<node-sha256>"},
        "workers":{"solana-v1.7.15":{"path":"/campaign/bin/jetstreamer-historical-worker-v1-7-15","sha256":"<worker-sha256>"}},
        "genesis":"/campaign/inputs/genesis.bin","threads":4,
        "reader":{"path":"/campaign/inputs/current-reader.json","sha256":"<reader-plan-sha256>"},
        "car_bytes":{}
    })
}

impl Gcloud {
    fn command(&self, argv: Vec<String>) -> Result<Job> {
        files::absolute(&self.executable)?;
        files::absolute(&self.config)?;
        ensure!(
            crate::auth::personal(&self.account),
            "expected a named gcloud user login"
        );
        let mut args = vec!["--quiet".into(), format!("--account={}", self.account)];
        if let Some(project) = &self.billing_project {
            args.push(crate::auth::billing_arg(project)?);
        }
        args.push("storage".into());
        args.extend(argv);
        Ok(Job {
            program: self.executable.clone(),
            args,
            env: crate::auth::sdk_env(&self.config)?,
        })
    }
}
impl ReplayPlan {
    // Resolve the entire versioned object from the approved manifest. A
    // checkpoint slot and accounts hash alone do not identify an archive.
    pub(crate) fn last_agave_root(&self) -> Result<Snapshot> {
        ensure!(
            modern_epoch(self.epoch) && self.private_tail.is_none(),
            "expected Agave singleton"
        );
        let report = load(&self.manifest, &self.manifest_fingerprint)?;
        ensure!(
            report.select(self.epoch, None)?.bootstrap == self.snapshot,
            "bootstrap changed"
        );
        report
            .entry(self.epoch)?
            .root_checkpoints
            .last()
            .context("missing final root")?
            .snapshot(&report.bucket, false, &[".tar.zst", ".tar.lz4"])
    }

    pub(super) fn cohort(&self) -> Result<Cohort> {
        load(&self.manifest, &self.manifest_fingerprint)?.select(self.epoch, self.private_tail)
    }

    // Planned routing only. This checks the order's own pinned manifest,
    // including its runtime and bootstrap, without opening any payload.
    pub(crate) fn runtime_selection(&self) -> Result<Value> {
        let cohort = self.cohort()?;
        ensure!(cohort.bootstrap == self.snapshot, "bootstrap changed");
        let start = self.epoch * SLOTS;
        Ok(json!({
            "runtime":runtime(self.epoch)?,
            "bootstrap_slot":cohort.slot,
            "warmup_positions":start - cohort.slot - 1,
            "output_start":start,
            "output_end_exclusive":(self.through()+1)*SLOTS,
            "planned_root_count":cohort.checkpoints.len(),
            "first_planned_root":cohort.checkpoints.first().context("missing first root")?.0,
            "last_planned_root":cohort.checkpoints.last().context("missing last root")?.0
        }))
    }
    pub fn describe(&self, gcloud: &Gcloud) -> Result<Job> {
        self.preflight(gcloud)
    }
    pub fn preflight(&self, gcloud: &Gcloud) -> Result<Job> {
        self.validate()?;
        gcloud.command(vec![
            "objects".into(),
            "describe".into(),
            self.snapshot_uri(),
            "--raw".into(),
            "--format=json(bucket,name,generation,id,size,crc32c,md5Hash)".into(),
        ])
    }
    pub fn accept_preflight(&self, bytes: &[u8]) -> Result<()> {
        self.validate()?;
        self.snapshot.accept_metadata(bytes)
    }
    pub fn download(&self, gcloud: &Gcloud, metadata: &[u8]) -> Result<Job> {
        ensure!(
            self.bootstrap_handoff.is_none(),
            "local bootstrap requires handoff"
        );
        self.accept_preflight(metadata)?;
        let job = gcloud.command(vec![
            "cp".into(),
            "--no-clobber".into(),
            self.snapshot_uri(),
            files::utf8(&self.staging_path())?.into(),
        ])?;
        files::ensure_private(&self.snapshot_dir(), self.storage.is_none())?;
        for p in [
            self.snapshot_path(),
            self.staging_path(),
            self.sdk_staging_path(),
        ] {
            match std::fs::symlink_metadata(&p) {
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
                Err(e) => return Err(e.into()),
                Ok(_) => bail!("snapshot path already exists, verify or reconcile before download"),
            }
        }
        self.enroll_download()?;
        Ok(job)
    }
}
