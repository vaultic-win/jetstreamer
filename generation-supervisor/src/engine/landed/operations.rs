//! Retire closed local guardians and reconciled pre-entry dispatches.
//! Only the landed delivery can replace its receipt with the verified bundle.
mod delivery;
mod entered;
mod interrupted;
mod unentered;
use super::*;
use crate::engine::interruption;
use crate::storage::local::{self, Manifest};
pub(super) use entered::preflight_delivery;
use std::io::Read;
pub(super) use unentered::recover_deliveries;

type Census<'a> = dyn Fn(&Path, &Manifest, bool) -> Result<()> + 'a;

#[derive(Clone, Copy, PartialEq, Eq)]
enum DeliveryPass {
    BeforeOutput,
    BeforeWinner,
    RetirePrior,
}

#[derive(Clone, Copy)]
enum Target<'a> {
    Guardian(&'a Order, &'a str),
    ReviewedDelivery(&'a Order, &'a str, &'a entered::Review),
    Interrupted(&'a Order, &'a str),
    Unentered(&'a Order),
    EmptyAttempt,
    ReviewedMismatch(&'static mismatch::Pins),
}

// The digest outlives compaction. Keep the A3 key unchanged and record
// each verified dump atomically with its own archived removal intent.
fn mismatch_key(pin: &mismatch::Pins) -> String {
    format!("{}-mismatch-digest:1000:{}", pin.kind, pin.number)
}

fn mismatch_marker(c: &Connection, pin: &mismatch::Pins, archived: bool) -> Result<()> {
    ensure!(
        get::<String>(c, &mismatch_key(pin))?.as_deref() == archived.then_some(pin.dump),
        "conflicting mismatch digest for attempt {}",
        pin.number
    );
    Ok(())
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Archive {
    path: PathBuf,
    parent: (u64, u64),
    manifest: Manifest,
    // Preserve the original bytes, including progress, diagnostic evidence
    // and the batch copied out of the replay cache before its removal.
    files: BTreeMap<String, String>,
    // Keep ordinary and historical archive encodings unchanged.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    delivery_review: Option<String>,
}

fn missing(path: &Path) -> bool {
    matches!(path.symlink_metadata(), Err(e) if e.kind() == std::io::ErrorKind::NotFound)
}

fn allowed(name: &str) -> bool {
    matches!(
        name,
        "order.json"
            | "owner.json"
            | "result.json"
            | "spawn.json"
            | "scope-fault"
            | "run.lock"
            | "progress.json"
            | "yield"
            | "replay-failure.json"
            | "drain.json"
            | "archive-batch.json"
            | "diagnostic-drain.json"
            | "workspace.json"
    )
}

impl Archive {
    fn layout(m: &Manifest, target: Target<'_>) -> Result<()> {
        let order = match target {
            Target::Guardian(order, _) => Some(order),
            Target::ReviewedDelivery(..) => return entered::layout(m),
            Target::Interrupted(_, _) => return Self::interruption_layout(m),
            Target::Unentered(_) => return unentered::layout(m),
            Target::EmptyAttempt => None,
            Target::ReviewedMismatch(pin) => return pin.layout(m),
        };
        let Some((root, entries)) = m.0.split_first() else {
            bail!("empty operation manifest");
        };
        ensure!(
            root.directory && root.path.is_empty() && root.mode == 0o700,
            "wrong operation root"
        );
        let mut seen = BTreeSet::new();
        for f in entries {
            let order = order.context("nonempty attempt directory")?;
            let valid = if matches!(order.action, Action::Deliver { .. }) {
                delivery::allowed(f, order.plan.epoch)
            } else {
                !f.directory && allowed(&f.path) && matches!(f.mode, 0o400 | 0o600)
            };
            ensure!(
                (valid || interrupted::allowed(f, order))
                    && f.size <= 32 << 20
                    && seen.insert(f.path.as_str()),
                "unexpected operation contents"
            );
        }
        if order.is_some_and(|o| matches!(o.action, Action::Deliver { .. })) {
            ensure!(
                seen.contains("delivery") && seen.contains("receipts"),
                "missing delivery directories"
            );
        }
        Ok(())
    }

    fn capture(parent: &File, path: &Path, name: &str, target: Target<'_>) -> Result<Self> {
        let manifest = local::portable_snapshot(parent, name, |m| Self::layout(m, target))?;
        let dir = local::open_dir(parent, name)?;
        let mut files = BTreeMap::new();
        for f in interrupted::documents(&manifest) {
            let mut raw = String::new();
            local::read_file(&dir, &f.path)?
                .take(f.size + 1)
                .read_to_string(&mut raw)?;
            ensure!(sha(&raw) == f.hash, "operation changed during archiving");
            files.insert(f.path.clone(), raw);
        }
        let m = parent.metadata()?;
        Ok(Self {
            path: path.into(),
            parent: (m.dev(), m.ino()),
            manifest,
            files,
            delivery_review: match target {
                Target::ReviewedDelivery(_, _, review) => Some(review.digest.clone()),
                _ => None,
            },
        })
    }

    fn document(&self, name: &str) -> Result<&str> {
        self.files
            .get(name)
            .map(String::as_str)
            .with_context(|| format!("missing {name}"))
    }

    // A6 entered its guardian. It is neither an unentered dispatch nor a
    // terminal operation. No temporary, result or drain file is admissible.
    fn interruption_layout(m: &Manifest) -> Result<()> {
        let (root, entries) = m.0.split_first().context("missing interrupted guardian")?;
        let mut required = BTreeSet::from([
            "order.json",
            "owner.json",
            "progress.json",
            "spawn.json",
            "run.lock",
        ]);
        ensure!(
            root.path.is_empty()
                && root.directory
                && root.mode == 0o700
                && entries.iter().all(|entry| {
                    !entry.directory
                        && entry.mode == 0o600
                        && required.remove(entry.path.as_str())
                        && if entry.path == "run.lock" {
                            entry.size == 0
                        } else {
                            (1..=32 << 20).contains(&entry.size)
                        }
                })
                && required.is_empty(),
            "unexpected interrupted guardian contents"
        );
        Ok(())
    }

    fn interruption_files(&self, order: &Order, closed: &interruption::Closed) -> Result<()> {
        Self::interruption_layout(&self.manifest)?;
        ensure!(
            order.id.to_string() == interruption::OPERATION
                && self.path == order.dir
                && self.files.len() == 5
                && self.document("order.json")? == serde_json::to_string(order)?
                && self.document("run.lock")?.is_empty()
                && order.digest()? == closed.order_sha256
                && sha(self.document("owner.json")?) == closed.owner_sha256
                && sha(self.document("progress.json")?) == closed.progress_sha256
                && sha(self.document("spawn.json")?) == closed.spawn_sha256,
            "changed interrupted guardian evidence"
        );
        Ok(())
    }

    // completed() authenticates the unique queued event against the durable
    // disposal journal. Check the same file pins before retiring storage and
    // again against the archived bytes when resuming guardian retirement.
    fn automatic_files(&self, c: &Connection, order: &Order, drain: &str) -> Result<()> {
        let event: String = c.query_row(
            "SELECT data FROM events WHERE epoch=? AND kind='failed_replay_cleanup_queued'
             AND json_extract(data,'$.operation')=?",
            params![order.plan.epoch, order.id.to_string()],
            |row| row.get(0),
        )?;
        let pins: Value = serde_json::from_str(&event)?;
        ensure!(
            self.path == order.dir
                && self.document("order.json")? == serde_json::to_string(order)?
                && self.document("run.lock")?.is_empty()
                && pins["closure"] == json!({"guardian":drain})
                && sha(self.document("drain.json")?) == drain
                && !self.files.contains_key("scope-fault")
                && !self.files.contains_key("archive-batch.json"),
            "changed failed Agave operation"
        );
        for key in ["order", "owner", "progress", "spawn", "result"] {
            ensure!(
                pins[key] == sha(self.document(&format!("{key}.json"))?),
                "changed failed Agave {key} receipt"
            );
        }
        Ok(())
    }

    fn verify(&self, c: &Connection, order: &Order, raw: &str, fresh: bool) -> Result<()> {
        self.verify_guardian(c, order, raw, fresh, None)
    }

    fn verify_guardian(
        &self,
        c: &Connection,
        order: &Order,
        raw: &str,
        fresh: bool,
        review: Option<&entered::Review>,
    ) -> Result<()> {
        let n = order.plan.epoch;
        let id = order.id;
        let r: ResultFile = serde_json::from_str(raw)?;
        let diagnostic = matches!(order.action, Action::DiagnosticReplay { .. });
        ensure!(
            self.document("order.json")? == serde_json::to_string(order)?
                && self.document("owner.json")? == serde_json::to_string(&r.owner)?
                && self.document("result.json")? == raw
                && r.id == id
                && order.digest()? == r.spec_sha256
                && r.owner.host == order.node
                && r.owner.boot == order.boot
                && !r.owner.remote
                && r.owner.matched
                && r.owner.unit == order.unit()
                && order.matches_group(&r.owner.cgroup),
            "unbound operation result"
        );
        let (kind, drain) = if diagnostic {
            ("diagnostic_drain", self.document("diagnostic-drain.json")?)
        } else {
            ("drain", self.document("drain.json")?)
        };
        let digest = sha(drain);
        let proof: Value = serde_json::from_str(drain)?;
        if let Some(pin) = mismatch::for_order(&r.spec_sha256) {
            ensure!(
                digest == pin.drain
                    && sha(raw) == pin.result
                    && sha(self.document("replay-failure.json")?) == pin.failure,
                "changed replay guardian evidence"
            );
        }
        ensure!(
            retirement::has_proof(c, n, kind, &digest, drain)?
                && proof["epoch"] == n
                && proof["physically_drained"] == true
                && proof["result_sha256"] == sha(raw),
            "unconfirmed operation drain"
        );
        if diagnostic {
            let retired = get::<Value>(c, &format!("diagnostic_retired:{id}"))?
                .context("diagnostic workspace pending")?;
            ensure!(
                proof["operation"] == json!(id)
                    && proof["spec_sha256"] == r.spec_sha256
                    && proof["attempt"] == order.attempt
                    && proof["lost"] == false
                    && retired["drain"] == digest
                    && missing(&order.plan.root)
                    && !self.files.contains_key("drain.json"),
                "diagnostic retirement changed"
            );
            if retired.get("workspace").is_some() {
                let workspace = self.document("workspace.json")?;
                ensure!(
                    proof["workspace_sha256"] == sha(workspace)
                        && retired["workspace"] == serde_json::from_str::<Value>(workspace)?,
                    "diagnostic workspace claim changed"
                );
            } else {
                ensure!(
                    retired["successor"]["drain"] == digest
                        && !self.files.contains_key("workspace.json"),
                    "missing legacy successor"
                );
            }
        } else {
            ensure!(
                proof["id"] == json!(id)
                    && proof["owner"] == json!(r.owner)
                    && proof["exit"] == json!(r.exit)
                    && !self.files.contains_key("diagnostic-drain.json")
                    && !self.files.contains_key("workspace.json"),
                "mismatched guardian drain"
            );
        }

        if let Some(review) = review {
            review.verify(self, order, &r)?;
        } else if matches!(order.action, Action::Deliver { .. }) {
            delivery::verify(self, c, order, &r, fresh)?;
        }
        if n >= 1000
            && matches!(order.action, Action::Replay)
            && !r.safe
            && let Some(proof) = retirement::automatic::completed(c, order)?
        {
            self.automatic_files(c, order, &digest)?;
            Store::check_retired_automatic(c, order, r.observed, &digest, &proof)?;
        }
        if matches!(order.action, Action::Replay)
            && r.safe
            && r.exit == Some(0)
            && r.error.is_none()
        {
            let mut batch: replay::Archive = serde_json::from_value(r.result)?;
            batch.receipt.path = order.dir.join("archive-batch.json");
            ensure!(
                batch.epoch == n
                    && batch.path == order.plan.archive_path()
                    && sha(self.document("archive-batch.json")?) == batch.receipt.sha256
                    && get::<replay::Archive>(c, &format!("archive:{n}"))? == Some(batch)
                    && get::<String>(c, &format!("cleanup:{n}:{}", order.attempt))? == Some(digest),
                "unbound producer batch"
            );
        } else if diagnostic && diagnostic::promote::produced(c, order)? {
            ensure!(
                r.safe
                    && r.exit == Some(0)
                    && r.error.is_none()
                    && r.result == json!({"diagnostic":true}),
                "invalid promoted guardian"
            );
            diagnostic::promote::batch(c, order, &digest, self.document("archive-batch.json")?)?;
        } else {
            ensure!(
                !self.files.contains_key("archive-batch.json"),
                "unexpected batch"
            );
        }
        if let Some(s) = self.files.get("replay-failure.json") {
            ensure!(
                serde_json::to_vec(
                    r.replay_failure
                        .as_ref()
                        .context("unbound failure report")?
                )? == s.as_bytes(),
                "unbound failure report"
            );
        }
        if let Some(s) = self.files.get("spawn.json") {
            let v: Value = serde_json::from_str(s)?;
            ensure!(
                v["boot"] == order.boot
                    && v["pid"].as_u64().is_some_and(|p| p > 1)
                    && v["ticks"].is_u64(),
                "invalid spawn receipt"
            );
        }
        if let Some(s) = self.files.get("scope-fault") {
            ensure!(
                order.system_scope.is_some() && !r.safe && *s == r.spec_sha256,
                "unbound system scope violation"
            );
        }
        if let Some(s) = self.files.get("progress.json") {
            serde_json::from_str::<executor::Progress>(s)?;
        }
        if let Some(s) = self.files.get("yield") {
            ensure!(
                *s == r.spec_sha256
                    && get::<String>(c, &format!("yield:{id}"))?.as_ref() == Some(s),
                "unbound pressure yield"
            );
        }
        ensure!(
            self.files.get("run.lock").is_none_or(String::is_empty),
            "unexpected lock contents"
        );
        Ok(())
    }
}

fn locked_guardian(ops: &File, order: &Order, target: Target<'_>) -> Result<(File, Archive)> {
    let name = order.id.to_string();
    let open = || local::read_file(&local::open_dir(ops, &name)?, "run.lock");
    let lock = open()?;
    FileExt::try_lock_exclusive(&lock).context("guardian still owns operation")?;
    let archive = Archive::capture(ops, &order.dir, &name, target)?;
    let held = lock.metadata()?;
    let current = open()?.metadata()?;
    ensure!(
        (held.dev(), held.ino()) == (current.dev(), current.ino()),
        "guardian lock replaced"
    );
    Ok((lock, archive))
}

pub(super) fn check_automatic_files(db: &State, order: &Order, drain: &str) -> Result<File> {
    let raw: String = db.conn.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='warmup'",
        params![order.id.to_string(), order.plan.epoch],
        |row| row.get(0),
    )?;
    let ops = local::open_dir(&local::private_root(&db.dir)?, "ops")?;
    let (lock, archive) = locked_guardian(&ops, order, Target::Guardian(order, &raw))?;
    ensure!(
        archive.document("result.json")? == raw,
        "changed failure result"
    );
    archive.automatic_files(&db.conn, order, drain)?;
    Ok(lock)
}

// Storage retirement precedes journal retirement. The original operation
// must therefore still be complete here, even when resuming a storage unlink.
pub(super) fn check_interrupted_files(
    state_dir: &Path,
    order: &Order,
    raw: &str,
    closed: &interruption::Closed,
    proof: &Value,
) -> Result<File> {
    let receipt: r2::Bound = serde_json::from_value(proof["receipt"].clone())?;
    let pins = reader_files(proof, 1000)?;
    ensure!(
        !pins
            .iter()
            .chain([&receipt])
            .any(|pin| pin.path.starts_with(&order.dir) || pin.path.starts_with(&order.plan.root)),
        "interrupted replay cited by reader"
    );
    let base = local::private_root(state_dir)?;
    let ops = local::open_dir(&base, "ops")?;
    let attempt = local::open_dir(&base, "attempts")?;
    local::portable_snapshot(&attempt, "1000-6", |m| {
        Archive::layout(m, Target::EmptyAttempt)
    })?;
    ensure!(
        order.id.to_string() == interruption::OPERATION,
        "wrong interrupted guardian"
    );
    let (lock, archive) = locked_guardian(&ops, order, Target::Interrupted(order, raw))?;
    archive.interruption_files(order, closed)?;
    Ok(lock)
}

/// A delivery can already own the output. Select the producing operation
/// by its durable drain, since an interrupted launch can reuse the attempt.
/// The original cache receipt must have a durable copy outside the cache.
pub(in crate::engine) fn prepare_agave_cache(
    db: &State,
    store: &Store<'_>,
    e: &Epoch,
    drain: &str,
    until: i64,
) -> Result<()> {
    let [snapshot, cache, output]: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    let storage = replay::StorageDirs {
        snapshot: store.recorded_path(snapshot)?,
        cache: store.attempt_path(cache, Kind::Cache, e)?,
        output: store.recorded_path(output)?,
    };
    let (order, _, slot) = agave_producer(db, e, drain, &storage)?;
    let snapshot_path = order.plan.snapshot_path();
    let basename = snapshot_path
        .file_name()
        .and_then(|s| s.to_str())
        .context("bootstrap name")?;
    store.normalize_agave_cache(e, basename, slot, drain, until)
}

// Concurrent reports need the immutable handoff from this replay to
// this delivery. Recovered remote archives use ordinary reporting.
pub(in crate::engine) fn delivery_drain(
    db: &State,
    e: &Epoch,
    job: &Order,
    destination: &r2::Destination,
) -> Result<Option<String>> {
    let Action::Deliver {
        plan,
        verify: false,
        ..
    } = &job.action
    else {
        return Ok(None);
    };
    let n = e.epoch;
    let Some(drain) = get::<String>(&db.conn, &format!("cleanup:{n}:1"))? else {
        return Ok(None);
    };
    if e.attempt != 1
        || job.attempt != 1
        || e.operation != Some(job.id)
        || plan.epoch != n
        || plan.delivery.epoch != n
        || plan.attempt_id != format!("{n}-1")
        || plan.operation_id != job.id.to_string()
        || plan.generation != u64::try_from(job.generation)?
        || &plan.destination != destination
        || plan.delivery.directory != job.plan.output_dir()
        || plan.archive_length != e.archive_bytes
        || plan.staged_etag.is_some()
        || plan.replace_archive.is_some()
        || get::<String>(&db.conn, &format!("diagnostic_adopted:{n}"))?.is_some()
    {
        return Ok(None);
    }
    let paths = job
        .plan
        .storage
        .as_ref()
        .context("missing delivery directories")?;
    let (producer, archive, _) = agave_producer(db, e, &drain, paths)?;
    Ok((producer.plan == job.plan
        && producer.boot == job.boot
        && (1..=job.generation).contains(&producer.generation)
        && producer.issued <= job.issued
        && archive.bytes == plan.archive_length
        && archive.sha256 == plan.archive_sha256)
        .then_some(drain))
}

// Read only the original guardian's retained evidence. An active delivery
// can verify the same handoff while maintenance holds the storage lock.
fn agave_producer(
    db: &State,
    e: &Epoch,
    drain: &str,
    storage: &replay::StorageDirs,
) -> Result<(Order, replay::Archive, u64)> {
    let c = &db.conn;
    let n = e.epoch;
    ensure!(
        replay::modern_epoch(n)
            && e.profile == replay::AGAVE_V3
            && !e.imported
            && !e.held
            && e.attempt > 0
            && e.private_tail.is_none(),
        "not a managed Agave singleton"
    );
    let (id, raw): (String, String) = c.query_row(
        "SELECT f.id,f.result FROM evidence d JOIN effects f
           ON f.id=json_extract(d.data,'$.id') AND f.epoch=d.epoch
         WHERE d.epoch=? AND d.kind='drain' AND d.sha=? AND f.kind='warmup'
           AND json_extract(f.spec,'$.attempt')=?",
        params![n, drain, e.attempt],
        |row| Ok((row.get(0)?, row.get(1)?)),
    )?;
    let order = effect(db, id.parse()?)?;
    let result: ResultFile = serde_json::from_str(&raw)?;
    let plan = &order.plan;
    ensure!(
        matches!(order.action, Action::Replay)
            && order.node == db.config.node
            && order.attempt == e.attempt
            && plan.epoch == n
            && plan.storage.as_ref() == Some(storage)
            && plan.private_tail.is_none()
            && result.exit == Some(0)
            && result.safe
            && result.error.is_none()
            && result.replay_failure.is_none(),
        "unproven Agave replay"
    );
    let ops = local::open_dir(&local::private_root(&db.dir)?, "ops")?;
    let receipts = Archive::capture(&ops, &order.dir, &id, Target::Guardian(&order, &raw))?;
    receipts.verify(c, &order, &raw, true)?;
    let archive: replay::Archive = serde_json::from_value(result.result)?;
    let saved = receipts.document("archive-batch.json")?;
    let proof: Value = serde_json::from_str(saved)?;
    let slot = plan.runtime_selection()?["bootstrap_slot"]
        .as_u64()
        .context("missing bootstrap")?;
    ensure!(
        sha(receipts.document("drain.json")?) == drain
            && archive.receipt.path == plan.cache_path().join("agave-receipt.json")
            && archive.transaction_id == sha(saved)
            && proof["schema"] == "jetstreamer-agave-singleton-receipt-v1"
            && proof["epoch"] == n
            && proof["bootstrap_slot"] == slot
            && proof["plan_sha256"] == sha(serde_json::to_vec(plan)?)
            && proof["archive_sha256"] == archive.sha256
            && proof["archive_path"] == json!(plan.archive_path())
            && proof["archive"] == json!(archive.identity),
        "Agave receipt does not match replay"
    );
    Ok((order, archive, slot))
}

// A reader can pin arbitrary independent evidence, even if its basename
// also appears in a guardian directory. Playback reports and the public
// inventory are siblings of the accepted local and remote documents.
fn reader_files(proof: &Value, n: u64) -> Result<Vec<r2::Bound>> {
    let reader: r2::Bound = serde_json::from_value(proof["reader_plan"].clone())?;
    let plan: Value = serde_json::from_slice(&reader.read()?)?;
    let endpoint: r2::Bound =
        serde_json::from_value(plan["epoch_expectations"][n.to_string()].clone())?;
    let boundary: Value = serde_json::from_slice(&endpoint.read()?)?;
    let mut pins: Vec<r2::Bound> =
        serde_json::from_value(boundary["independent_evidence"].clone())?;
    for field in ["local", "remote"] {
        pins.push(serde_json::from_value(proof[field].clone())?);
    }
    // The historical reader check no longer runs the executables or
    // rehashes their build inputs, but their references are still live.
    let qualification: r2::Bound = serde_json::from_value(plan["qualification"].clone())?;
    let q: Value = serde_json::from_slice(&qualification.read()?)?;
    pins.extend(serde_json::from_value::<Vec<r2::Bound>>(
        q["source_build_evidence"].clone(),
    )?);
    pins.extend([
        reader,
        endpoint,
        qualification,
        serde_json::from_value(q["pipeline"].clone())?,
        serde_json::from_value(q["full_verifier"].clone())?,
    ]);
    Ok(pins)
}

struct Cleanup<'a> {
    db: &'a State,
    n: u64,
    fence: &'a dyn Fn() -> Result<()>,
    census: &'a Census<'a>,
}

impl Cleanup<'_> {
    fn remove(&self, parent: &str, name: &str, key: String, target: Target<'_>) -> Result<()> {
        (self.fence)()?;
        let db = self.db;
        let path = db.dir.join(parent).join(name);
        let dir = local::open_dir(&local::private_root(&db.dir)?, parent)?;
        let m = dir.metadata()?;
        ensure!(
            m.mode() & 0o7777 == 0o700 && m.uid() == unsafe { libc::geteuid() },
            "untrusted operation parent"
        );
        let intent = format!("removing:{key}");
        let pending = get::<String>(&db.conn, &intent)?;
        let done = get::<String>(&db.conn, &key)?;
        ensure!(
            pending.is_none() || done.is_none(),
            "conflicting operation disposition"
        );
        let prior = pending.as_ref().or(done.as_ref());
        if let Target::ReviewedMismatch(pin) = target {
            ensure!(
                self.n == 1000
                    && parent == "attempts"
                    && name == pin.attempt
                    && key == format!("attempt_retired:1000:{}", pin.number),
                "foreign mismatch disposition"
            );
            mismatch_marker(&db.conn, pin, prior.is_some())?;
        }
        let archive = if let Some(hash) = prior {
            let body: String = db.conn.query_row(
                "SELECT data FROM evidence WHERE epoch=? AND kind='operation_archive' AND sha=?",
                params![self.n, hash],
                |row| row.get(0),
            )?;
            ensure!(sha(&body) == *hash, "operation archive changed");
            let a = serde_json::from_str::<Archive>(&body)?;
            Archive::layout(&a.manifest, target)?;
            a
        } else {
            Archive::capture(&dir, &path, name, target)?
        };
        let mut documents = interrupted::documents(&archive.manifest);
        ensure!(
            archive.delivery_review.as_ref()
                == match target {
                    Target::ReviewedDelivery(_, _, review) => Some(&review.digest),
                    _ => None,
                }
                && archive.path == path
                && archive.parent == (m.dev(), m.ino())
                && documents.clone().count() == archive.files.len()
                && documents.all(|f| archive
                    .files
                    .get(&f.path)
                    .is_some_and(|body| body.len() as u64 == f.size && sha(body) == f.hash)),
            "wrong operation archive"
        );
        match target {
            Target::Unentered(order) => unentered::verify(&archive, order, prior.is_none())?,
            Target::ReviewedDelivery(order, raw, review) => {
                ensure!(
                    self.n == order.plan.epoch
                        && parent == "ops"
                        && name == order.id.to_string()
                        && key == format!("operation_retired:{name}"),
                    "wrong reviewed delivery retirement"
                );
                archive.verify_guardian(&db.conn, order, raw, prior.is_none(), Some(review))?;
            }
            Target::Interrupted(order, raw) => {
                ensure!(
                    self.n == 1000
                        && parent == "ops"
                        && name == interruption::OPERATION
                        && key == format!("operation_retired:{name}"),
                    "wrong interruption retirement"
                );
                let closed = superseded::interruption_proof(db, order, raw)?;
                Store::check_retired_interruption(&db.conn, &db.config.node, &closed)?;
                archive.interruption_files(order, &closed)?;
            }
            Target::Guardian(order, raw) => {
                archive.verify(&db.conn, order, raw, prior.is_none())?;
                interrupted::verify(&db.conn, self.n, &archive)?;
            }
            Target::ReviewedMismatch(pin) => {
                pin.document(&archive.manifest, archive.document(pin.path)?)?;
            }
            Target::EmptyAttempt => {}
        }
        if done.is_some() {
            ensure!(
                !local::present(&dir, name)? && missing(&path),
                "retired directory reappeared"
            );
            return Ok(());
        }
        let hash = if let Some(hash) = pending.as_ref() {
            hash.clone()
        } else {
            (self.fence)()?;
            db.transaction(|c| {
                let hash = evidence(c, self.n, "operation_archive", &archive)?;
                ensure!(
                    retirement::has_proof(
                        c,
                        self.n,
                        "operation_archive",
                        &hash,
                        &serde_json::to_string(&archive)?
                    )?,
                    "operation archive conflict"
                );
                if let Target::ReviewedMismatch(pin) = target {
                    c.execute(
                        "INSERT INTO settings(k,v) VALUES(?,?)",
                        params![mismatch_key(pin), serde_json::to_string(pin.dump)?],
                    )?;
                    mismatch_marker(c, pin, true)?;
                }
                put(c, &intent, &hash)?;
                Ok(hash)
            })?
        };
        // Keep the guardian lock through removal. Opening it before the
        // host census would make this controller a user of its own target.
        let mut locks = Vec::new();
        local::remove_manifest(
            &dir,
            name,
            &archive.manifest,
            pending.is_some(),
            |absent| {
                (self.census)(&path, &archive.manifest, absent)?;
                if let Target::Guardian(order, _)
                | Target::ReviewedDelivery(order, _, _)
                | Target::Interrupted(order, _)
                | Target::Unentered(order) = target
                    && !absent
                {
                    let op = local::open_dir(&dir, name)?;
                    let mut take_lock = |dir: &File, name: &str| -> Result<()> {
                        if local::present(dir, name)? {
                            let file = local::read_file(dir, name)?;
                            FileExt::try_lock_exclusive(&file)
                                .context("guardian still owns operation")?;
                            locks.push(file);
                        }
                        Ok(())
                    };
                    take_lock(&op, "run.lock")?;
                    if matches!(order.action, Action::Deliver { .. })
                        && local::present(&op, "delivery")?
                    {
                        take_lock(&local::open_dir(&op, "delivery")?, "status-commit.lock")?;
                    }
                }
                Ok(())
            },
            self.fence,
        )?;
        dir.sync_all()?;
        (self.fence)()?;
        db.transaction(|c| {
            ensure!(
                !local::present(&dir, name)?
                    && missing(&path)
                    && get::<String>(c, &intent)?.as_ref() == Some(&hash),
                "operation retirement incomplete"
            );
            if let Target::ReviewedMismatch(pin) = target {
                mismatch_marker(c, pin, true)?;
            }
            put(c, &key, &hash)?;
            c.execute("DELETE FROM settings WHERE k=?", [&intent])?;
            Ok(())
        })
    }

    fn run(&self) -> Result<()> {
        (self.fence)()?;
        let db = self.db;
        let n = self.n;
        let epoch = db.epoch(n)?;
        // A flat diagnostic can need its successor's order and owner even
        // after the successor's disposable workspace itself has been swept.
        ensure!(
            !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS (SELECT 1 FROM effects WHERE epoch=? AND
                (result IS NULL OR (kind='diagnostic' AND NOT EXISTS
                 (SELECT 1 FROM settings WHERE k='diagnostic_retired:'||effects.id))))",
                [n],
                |r| r.get(0)
            )?,
            "unfinished operation or diagnostic retirement"
        );
        let raw: String =
            db.conn
                .query_row("SELECT proof FROM landings WHERE epoch=?", [n], |r| {
                    r.get(0)
                })?;
        let proof: Value = serde_json::from_str(&raw)?;
        let current = super::delivery::enrolled(&db.conn, n, &db.dir, &proof)?;
        let receipt: r2::Bound = serde_json::from_value(proof["receipt"].clone())?;
        let pins = reader_files(&proof, n)?;
        // An entered predecessor must still be intact until its successor's
        // retirement commits. On restart the predecessor may then be partial.
        if let Some(id) = current
            && get::<String>(&db.conn, &format!("operation_retired:{id}"))?.is_none()
        {
            self.earlier_deliveries(id, &proof, &pins, DeliveryPass::BeforeWinner)?;
        }
        let mut stmt = db.conn.prepare(
            "SELECT id,kind,generation,started,spec,result FROM effects
             WHERE epoch=? AND (kind!='local_checks' OR id=?) ORDER BY rowid",
        )?;
        let rows = stmt
            .query_map(params![n, current.map(|id| id.to_string())], |r| {
                Ok((
                    r.get::<_, String>(0)?,
                    r.get::<_, String>(1)?,
                    r.get::<_, i64>(2)?,
                    r.get::<_, i64>(3)?,
                    r.get::<_, String>(4)?,
                    r.get::<_, String>(5)?,
                ))
            })?
            .collect::<rusqlite::Result<Vec<_>>>()?;
        let mut attempts = BTreeSet::new();
        let mut reviewed = BTreeMap::new();
        for (id, kind, generation, started, spec, raw) in rows {
            let order: Order = serde_json::from_str(&spec)?;
            let digest = sha(&spec);
            let diagnostic = matches!(order.action, Action::DiagnosticReplay { .. });
            ensure!(
                id == order.id.to_string()
                    && !order.id.is_nil()
                    && digest == order.digest()?
                    && order.node == db.config.node
                    && generation == order.generation
                    && generation <= db.generation
                    && started == order.issued
                    && order.plan.epoch == n
                    && (1..=epoch.attempt).contains(&order.attempt)
                    && order.dir == db.dir.join("ops").join(&id)
                    && (matches!(order.action, Action::Deliver { .. })
                        == (current == Some(order.id)))
                    && (current != Some(order.id) || order.attempt == epoch.attempt)
                    && (if diagnostic {
                        kind == "diagnostic"
                    } else {
                        json!(order.action.initial()) == kind
                    }),
                "foreign operation"
            );
            if diagnostic {
                let root = db.dir.join("diagnostics");
                ensure!(
                    order.plan.storage.is_none()
                        && (order.plan.root == root.join(&id)
                            || order.plan.root == root.join(format!("epoch-{n}")).join(&id)),
                    "foreign diagnostic root"
                );
            } else {
                let attempt = format!("{n}-{}", order.attempt);
                ensure!(
                    order.plan.storage.is_some()
                        && order.plan.root == db.dir.join("attempts").join(&attempt),
                    "unmanaged attempt root"
                );
                attempts.insert(order.attempt);
            }
            if let Some(pin) = mismatch::for_order(&digest) {
                ensure!(
                    !reviewed.contains_key(&pin.number)
                        && (pin.number == 3 || reviewed.contains_key(&3))
                        && n == 1000
                        && order.attempt == pin.number
                        && matches!(order.action, Action::Replay)
                        && epoch.phase == Phase::Landed
                        && epoch.attempt > pin.number
                        && !epoch.held
                        && !epoch.imported
                        && !receipt.path.starts_with(&order.plan.root)
                        && !pins.iter().any(|p| p.path.starts_with(&order.plan.root)),
                    "mismatch still referenced or not superseded"
                );
                pin.committed(db, &order)?;
                reviewed.insert(pin.number, pin);
            }
            ensure!(
                !pins.iter().any(|b| b.path.starts_with(&order.dir))
                    && (current == Some(order.id) || !receipt.path.starts_with(&order.dir)),
                "guardian files cited by reader"
            );
            let target = if id == interruption::OPERATION {
                ensure!(
                    !receipt.path.starts_with(&order.plan.root)
                        && !pins.iter().any(|p| p.path.starts_with(&order.plan.root)),
                    "interrupted attempt cited by reader"
                );
                Target::Interrupted(&order, &raw)
            } else {
                Target::Guardian(&order, &raw)
            };
            self.remove("ops", &id, format!("operation_retired:{id}"), target)?;
        }
        // Require the successful guardian's original or journalled evidence
        // before considering an earlier dispatch of the same delivery.
        if let Some(id) = current {
            self.earlier_deliveries(id, &proof, &pins, DeliveryPass::RetirePrior)?;
        }
        for attempt in attempts {
            self.remove(
                "attempts",
                &format!("{n}-{attempt}"),
                format!("attempt_retired:{n}:{attempt}"),
                if let Some(&pin) = reviewed.get(&attempt) {
                    Target::ReviewedMismatch(pin)
                } else {
                    Target::EmptyAttempt
                },
            )?;
        }
        Ok(())
    }
}

pub(super) fn clean(db: &State, n: u64, fence: &dyn Fn() -> Result<()>) -> Result<()> {
    Cleanup {
        db,
        n,
        fence,
        census: &local::check_lane_processes,
    }
    .run()
}

// A resumed private-tail check still needs the exact replay batch after
// its guardian has been journaled. Never substitute a different attempt.
pub(in crate::engine) fn saved_batch(c: &Connection, a: &replay::Archive) -> Result<Vec<u8>> {
    let path = &a.receipt.path;
    a.receipt.validate()?;
    let dir = path.parent().context("missing batch parent")?;
    let id = Uuid::parse_str(
        dir.file_name()
            .and_then(|s| s.to_str())
            .context("missing batch operation")?,
    )?;
    let key = format!("operation_retired:{id}");
    let hash = get::<String>(c, &key)?
        .or(get(c, &format!("removing:{key}"))?)
        .context("unconfirmed producer retirement")?;
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='operation_archive' AND sha=?",
        params![a.epoch, hash],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == hash, "changed operation archive");
    let saved: Archive = serde_json::from_str(&raw)?;
    let body = saved.document("archive-batch.json")?;
    ensure!(
        *path == saved.path.join("archive-batch.json") && sha(body) == a.receipt.sha256,
        "wrong retired producer batch"
    );
    Ok(body.as_bytes().to_vec())
}

#[cfg(test)]
mod tests {
    mod interrupted_tests;
    mod reviewed_interruption;
    mod unentered_tests;
    use super::*;
    use std::cell::Cell;
    use tempfile::TempDir;

    pub(super) const N: u64 = 296;

    pub(super) fn make_operation(
        db: &State,
        id: Uuid,
        plan: ReplayPlan,
        action: Action,
    ) -> Result<(Order, ResultFile)> {
        let o = Order {
            id,
            system_scope: None,
            host_ram_floor: None,
            generation: db.generation,
            attempt: 1,
            plan,
            action,
            node: db.config.node.clone(),
            boot: "boot".into(),
            dir: db.dir.join("ops").join(id.to_string()),
            issued: now(),
            cpus: vec![0],
            memory: 1,
            runtime: 1,
            disk_floor: 1,
            budget: 1,
            image: sha("image"),
            trace_sender: None,
        };
        private(&o.dir)?;
        let owner = Owner {
            host: o.node.clone(),
            unit: o.unit(),
            boot: o.boot.clone(),
            iid: id.simple().to_string(),
            pid: 66,
            ticks: 2,
            cgroup: format!("/user.slice/{}", o.unit()),
            exe: "test".into(),
            ram: 1,
            cpus: "0".into(),
            phase: o.action.initial().name().into(),
            observed: now(),
            matched: true,
            remote: false,
        };
        let result = ResultFile {
            id,
            owner,
            spec_sha256: o.digest()?,
            exit: Some(0),
            safe: true,
            result: Value::Null,
            replay_failure: None,
            bootstrap_parts: None,
            error: None,
            observed: now(),
        };
        Ok((o, result))
    }

    fn setup(diagnostic: bool) -> Result<(TempDir, State, Order, Value)> {
        let (tmp, mut plan, snapshot) = replay::tests::diagnostic_fixture()?;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, N, N, tmp.path().join("artifacts"))?),
            true,
        )?;
        let id = Uuid::new_v4();
        let output = tmp.path().join("output");
        private(&output)?;
        let proof = r2::test_landing(tmp.path(), &output)?;
        db.conn.execute(
            "INSERT INTO landings VALUES(?,'landed',?,?)",
            params![N, now(), proof.to_string()],
        )?;
        let mut epoch = db.epoch(N)?;
        epoch.attempt = 1;
        plan.epoch = N;
        let action = if diagnostic {
            plan.root = db.dir.join(format!("diagnostics/epoch-{N}/{id}"));
            Action::DiagnosticReplay {
                snapshot: Box::new(snapshot),
                stall_timeout_secs: None,
                stop_after_restore: false,
            }
        } else {
            plan.root = db.dir.join(format!("attempts/{N}-1"));
            private(&plan.root)?;
            plan.storage = Some(replay::StorageDirs {
                snapshot: tmp.path().join("snapshot"),
                cache: tmp.path().join("cache"),
                output,
            });
            Action::Replay
        };
        let (o, mut result) = make_operation(&db, id, plan, action)?;
        let kind = if diagnostic {
            result.result = json!({"diagnostic":true});
            "diagnostic"
        } else {
            let path = o.plan.archive_path();
            let meta = path.metadata()?;
            let batch = tmp.path().join("batch.json");
            publish(&batch, b"producer-receipt")?;
            result.result = json!(replay::Archive {
                epoch: N,
                path,
                bytes: meta.len(),
                sha256: proof["archive_sha256"].as_str().unwrap().into(),
                identity: (&meta).into(),
                transaction_id: "fixture".into(),
                receipt: replay::Bound {
                    path: batch,
                    sha256: sha("producer-receipt")
                },
                terminal_slot: (N + 1) * 432000 - 1,
                terminal_blockhash: "fixture".into(),
                manifest_fingerprint: o.plan.manifest_fingerprint.clone()
            });
            "warmup"
        };
        let raw = serde_json::to_string(&result)?;
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,?,?,?)",
            params![
                id.to_string(),
                N,
                o.generation,
                o.issued,
                kind,
                serde_json::to_string(&o)?,
                diagnostic.then_some(&raw)
            ],
        )?;
        publish(&o.dir.join("order.json"), &serde_json::to_vec(&o)?)?;
        publish(&o.dir.join("result.json"), raw.as_bytes())?;
        publish(
            &o.dir.join("owner.json"),
            &serde_json::to_vec(&result.owner)?,
        )?;
        publish(&o.dir.join("run.lock"), b"")?;
        let mut drain = json!({"epoch":N,"result_sha256":sha(raw),"physically_drained":true});
        if diagnostic {
            let workspace = json!({"operation":id,"epoch":N,"spec":o.digest()?});
            let claim = serde_json::to_vec(&workspace)?;
            publish(&o.dir.join("workspace.json"), &claim)?;
            drain["workspace_sha256"] = json!(sha(claim));
            drain["operation"] = json!(id);
            drain["attempt"] = json!(1);
            drain["lost"] = json!(false);
            drain["spec_sha256"] = json!(o.digest()?);
            let hash = evidence(&db.conn, N, "diagnostic_drain", &drain)?;
            put(
                &db.conn,
                &format!("diagnostic_retired:{id}"),
                &json!({"drain":hash,"workspace":workspace}),
            )?;
            publish(
                &o.dir.join("diagnostic-drain.json"),
                &serde_json::to_vec(&drain)?,
            )?;
        } else {
            epoch.phase = Phase::Warmup;
            epoch.operation = Some(id);
            finished(&db, &mut epoch, &o, &result)?;
        }
        epoch.phase = Phase::Landed;
        db.save(&mut epoch, "test")?;
        Ok((tmp, db, o, proof))
    }

    #[test]
    fn automatic_reclamation_requires_the_same_closed_guardian_until_archived() -> Result<()> {
        let (root, plan, _, _) = replay::tests::audit_fixture()?;
        let n = plan.epoch;
        let db = State::open(
            &root.path().join("state"),
            Some(Campaign::new(node()?, n, n, root.path().join("data"))?),
            true,
        )?;
        let id = Uuid::new_v4();
        let (order, mut result) = make_operation(&db, id, plan, Action::Replay)?;
        result.exit = Some(1);
        result.safe = false;
        result.error =
            Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into());
        let raw = serde_json::to_string(&result)?;
        let owner = serde_json::to_string(&result.owner)?;
        let spec = serde_json::to_string(&order)?;
        let digest = sha("drain");
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,?,?,?)",
            params![
                id.to_string(),
                n,
                order.generation,
                order.issued,
                "warmup",
                spec,
                raw
            ],
        )?;
        let mut pins = json!({"operation":id, "closure":{"guardian":digest}});
        for (field, text) in [
            ("order", spec.as_str()),
            ("result", raw.as_str()),
            ("owner", owner.as_str()),
            ("progress", "progress"),
            ("spawn", "spawn"),
            ("drain", "drain"),
        ] {
            publish(&order.dir.join(format!("{field}.json")), text.as_bytes())?;
            pins[field] = json!(sha(text));
        }
        publish(&order.dir.join("run.lock"), b"")?;
        event(&db.conn, Some(n), "failed_replay_cleanup_queued", &pins)?;
        let check = || check_automatic_files(&db, &order, &digest);
        let held = check()?;
        assert!(check().is_err());
        drop(held);
        let ops = local::open_dir(&local::private_root(&db.dir)?, "ops")?;
        let saved = Archive::capture(
            &ops,
            &order.dir,
            &id.to_string(),
            Target::Guardian(&order, &raw),
        )?;
        let bytes = serde_json::to_vec(&saved)?;
        saved.automatic_files(&db.conn, &order, &digest)?;
        for name in saved.files.keys() {
            let path = order.dir.join(name);
            let held = order.dir.parent().unwrap().join(name);
            fs::rename(&path, &held)?;
            assert!(check().is_err(), "{name}");
            fs::rename(held, path)?;
            let mut changed: Archive = serde_json::from_slice(&bytes)?;
            changed.files.get_mut(name).unwrap().push('!');
            assert!(
                changed.automatic_files(&db.conn, &order, &digest).is_err(),
                "{name}"
            );
        }
        drop(check()?);
        pins["closure"] = json!({"scope_oom":{"invocation":"lost","unit":order.unit()}});
        db.conn.execute(
            "UPDATE events SET data=? WHERE kind='failed_replay_cleanup_queued'",
            [pins.to_string()],
        )?;
        assert!(check().is_err());
        assert!(saved.automatic_files(&db.conn, &order, &digest).is_err());
        Ok(())
    }

    #[test]
    fn agave_cache_requires_proven_replay_custody_and_preserves_the_archive() -> Result<()> {
        let root = tempfile::tempdir()?;
        let n = 1001;
        let db = State::open(
            &root.path().join("state"),
            Some(Campaign::new(node()?, n, n, root.path().join("data"))?),
            true,
        )?;
        let mut e = db.epoch(n)?;
        e.profile = replay::AGAVE_V3.into();
        e.transition(Phase::Planned, "test")?;
        allocate(&db, &mut e)?;
        let mut s = store(&db)?;
        let cache = e.artifacts[1];
        let storage = replay::StorageDirs {
            snapshot: s.path(e.artifacts[0])?,
            cache: s.path(cache)?,
            output: s.path(e.artifacts[2])?,
        };
        let (_tmp, plan, archive, snapshot) = replay::tests::audit_fixture_in(Some(storage))?;
        let id = Uuid::new_v4();
        let (o, mut result) = make_operation(&db, id, plan, Action::Replay)?;
        result.result = json!(archive);
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,NULL)",
            params![
                id.to_string(),
                n,
                o.generation,
                o.issued,
                serde_json::to_string(&o)?
            ],
        )?;
        publish(&o.dir.join("order.json"), &serde_json::to_vec(&o)?)?;
        publish(&o.dir.join("result.json"), &serde_json::to_vec(&result)?)?;
        publish(
            &o.dir.join("owner.json"),
            &serde_json::to_vec(&result.owner)?,
        )?;
        let slot = o.plan.runtime_selection()?["bootstrap_slot"]
            .as_u64()
            .unwrap();
        let accounts = o.plan.cache_path().join("scratch/accounts-run");
        let farm = accounts.join("snapshot").join(slot.to_string());
        fs::create_dir_all(&farm)?;
        let original = accounts.join("1.3");
        let alias = farm.join("1.3");
        fs::write(&original, b"fixture")?;
        fs::hard_link(&original, &alias)?;
        e.operation = Some(id);
        e.phase = Phase::Warmup;
        let until = now() + 600;
        assert!(prepare_agave_cache(&db, &s, &e, &sha("fake"), until).is_err());
        finished(&db, &mut e, &o, &result)?;
        let drain = sha(fs::read(o.dir.join("drain.json"))?);
        // A lost pre-entry launch can share this attempt with the actual
        // replay. Only the latter has the bound, successful drain.
        let lost = Uuid::new_v4();
        db.conn.execute(
            "INSERT INTO effects SELECT ?1,epoch,generation,started,kind,
                json_set(spec,'$.id',?1),?2 FROM effects WHERE id=?3",
            params![
                lost.to_string(),
                json!({"error":"lost"}).to_string(),
                id.to_string()
            ],
        )?;
        put(&db.conn, "mode", &"execute")?;
        let rows = storage::explain(&db.conn, &db.config.node)?;
        let prepare = |s: &Store<'_>| prepare_agave_cache(&db, s, &e, &drain, until);
        assert!(prepare(&s).is_err()); // paused
        put(&db.conn, "pause", &false)?;
        put(&db.conn, "drain", &true)?;
        assert!(prepare(&s).is_err());
        put(&db.conn, "drain", &false)?;
        assert!(prepare_agave_cache(&db, &s, &e, &drain, now()).is_err());
        s.probe = Some(|_| bail!("open descriptor"));
        assert!(
            close_agave_cache(&db, &s, &rows, &e, &drain, until)
                .unwrap_err()
                .to_string()
                .contains("open descriptor")
        );
        s.probe = Some(|_| Ok(()));
        assert!(prepare_agave_cache(&db, &s, &e, &sha("wrong drain"), until).is_err());
        let mut changed = e.clone();
        changed.artifacts.swap(0, 2);
        assert!(close_agave_cache(&db, &s, &rows, &changed, &drain, until).is_err());
        assert!(prepare_agave_cache(&db, &s, &changed, &drain, until).is_err());
        for r in storage::explain(&db.conn, &db.config.node)? {
            let prior = rows.iter().find(|old| old.id == r.id).unwrap();
            assert_eq!((r.phase, &r.consumers), (prior.phase, &prior.consumers));
        }
        let saved = o.dir.join("archive-batch.json");
        let bytes = fs::read(&saved)?;
        fs::write(&saved, b"unverified")?;
        assert!(prepare(&s).is_err());
        fs::write(&saved, &bytes)?;
        assert!(alias.exists());
        assert!(s.close(cache).is_err());
        prepare(&s)?;
        assert!(!alias.exists());
        assert_eq!(fs::read(original)?, b"fixture");
        close_agave_cache(&db, &s, &rows, &e, &drain, until)?;
        assert!(prepare(&s).is_err());
        assert_eq!(o.plan.verify_snapshot()?, snapshot);
        let a = get::<replay::Archive>(&db.conn, &format!("archive:{n}"))?.unwrap();
        o.plan.revalidate_archive(&a)?;
        assert_eq!(fs::read(&a.receipt.path)?, bytes);
        check_delivery_handoff(&db, &e, &o, &a, &drain)?;
        Ok(())
    }

    // Run against the same genuine producer closure while the independent
    // storage lock is still held. Only the copied receipts are needed.
    fn check_delivery_handoff(
        db: &State,
        source: &Epoch,
        producer: &Order,
        a: &replay::Archive,
        drain: &str,
    ) -> Result<()> {
        let mut e = source.clone();
        let n = e.epoch;
        let id = Uuid::new_v4();
        let dest = r2::Destination {
            account: "1".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        };
        let publisher = r2::Bound {
            path: db.dir.join("publisher"),
            sha256: sha("publisher"),
        };
        let action = Action::Deliver {
            publisher: publisher.clone(),
            verify: false,
            plan: Box::new(r2::SupervisorPlan {
                epoch: n,
                attempt_id: format!("{n}-1"),
                operation_id: id.to_string(),
                generation: db.generation as u64,
                destination: dest.clone(),
                delivery: r2::Delivery {
                    epoch: n,
                    directory: producer.plan.output_dir(),
                    receipt_directory: db.dir.join("ops").join(id.to_string()).join("receipts"),
                    reader_plan: publisher.clone(),
                    part_size_mib: 64,
                    concurrency: 4,
                },
                archive_length: a.bytes,
                archive_sha256: a.sha256.clone(),
                staged_etag: None,
                replace_archive: None,
                uploader_sha256: publisher.sha256,
            }),
        };
        let (order, _) = make_operation(db, id, producer.plan.clone(), action)?;
        e.operation = Some(id);
        let check = |order: &Order| delivery_drain(db, &e, order, &dest);
        assert_eq!(check(&order)?.as_deref(), Some(drain));
        for mutate in [
            (|p: &mut r2::SupervisorPlan| p.archive_sha256 = sha("wrong"))
                as fn(&mut r2::SupervisorPlan),
            |p| p.archive_length += 1,
            |p| p.staged_etag = Some("staged".into()),
            |p| p.delivery.directory.push("foreign"),
            |p| p.operation_id = Uuid::new_v4().to_string(),
        ] {
            let mut bad = order.clone();
            let Action::Deliver { plan, .. } = &mut bad.action else {
                unreachable!()
            };
            mutate(plan);
            assert!(check(&bad)?.is_none());
        }
        let mut bad = order.clone();
        bad.plan.storage.as_mut().unwrap().cache.push("other");
        assert!(check(&bad).is_err());
        let path = producer.dir.join("drain.json");
        let raw = fs::read(&path)?;
        fs::write(&path, b"{}")?;
        assert!(check(&order).is_err());
        fs::write(path, raw)?;
        assert_eq!(check(&order)?.as_deref(), Some(drain));
        Ok(())
    }

    pub(super) fn sweep(db: &State) -> Result<()> {
        Cleanup {
            db,
            n: N,
            fence: &|| {
                ensure!(db.conn.is_autocommit(), "store fence inside transaction");
                Ok(())
            },
            census: &|_, _, _| Ok(()),
        }
        .run()
    }

    #[test]
    fn retire_closed_effect_and_empty_attempt_but_keep_unrelated_delivery_and_reopen_boundary()
    -> Result<()> {
        let (_tmp, db, order, proof) = setup(false)?;
        let delivery = Uuid::new_v4();
        let path = db.dir.join(format!("ops/{delivery}/delivery"));
        private(&path)?;
        publish(&path.join("landing.json"), b"receipt")?;
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,1,1,'local_checks','{}','{}')",
            params![delivery.to_string(), N],
        )?;
        sweep(&db)?;
        sweep(&db)?;
        assert!(missing(&order.dir) && missing(&order.plan.root));
        assert_eq!(fs::read(path.join("landing.json"))?, b"receipt");
        let mut batch = get::<replay::Archive>(&db.conn, "archive:296")?.unwrap();
        assert_eq!(saved_batch(&db.conn, &batch)?, b"producer-receipt");
        batch.receipt.sha256 = sha("wrong batch");
        assert!(saved_batch(&db.conn, &batch).is_err());
        let pin = get::<String>(&db.conn, &format!("operation_retired:{}", order.id))?.unwrap();
        let raw: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='operation_archive' AND sha=?",
            params![N, pin],
            |r| r.get(0),
        )?;
        let archived: Archive = serde_json::from_str(&raw)?;
        assert_eq!(
            archived.document("order.json")?,
            serde_json::to_string(&order)?
        );
        assert_eq!(archived.document("archive-batch.json")?, "producer-receipt");
        r2::checked_boundary(&proof, N)?;
        private(&order.dir)?;
        assert!(sweep(&db).is_err() && order.dir.is_dir());
        Ok(())
    }

    #[test]
    fn census_refusal_then_partial_removal_and_restart_recheck_durable_manifest() -> Result<()> {
        let (_tmp, db, o, _) = setup(false)?;
        let blocked = Cleanup {
            db: &db,
            n: N,
            fence: &|| Ok(()),
            census: &|_, _, _| bail!("busy"),
        };
        assert_eq!(blocked.run().unwrap_err().to_string(), "busy");
        assert!(o.dir.join("run.lock").is_file());
        let held = lock(&o.dir.join("run.lock"))?;
        assert!(sweep(&db).is_err());
        assert!(o.dir.join("run.lock").exists());
        drop(held);
        let scanning = Cell::new(false);
        let partial = Cleanup {
            db: &db,
            n: N,
            census: &|_, _, _| {
                scanning.set(true);
                Ok(())
            },
            fence: &|| {
                ensure!(
                    !scanning.get() || o.dir.join("run.lock").exists(),
                    "expired"
                );
                Ok(())
            },
        };
        assert_eq!(partial.run().unwrap_err().to_string(), "expired");
        assert!(o.dir.join("result.json").is_file() && missing(&o.dir.join("run.lock")));
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        sweep(&db)?;
        assert!(missing(&o.dir) && missing(&o.plan.root));
        Ok(())
    }

    #[test]
    fn unknown_files_links_and_replaced_receipts_block_cleanup() -> Result<()> {
        let (tmp, db, o, _) = setup(false)?;
        let outside = tmp.path().join("external");
        publish(&outside, b"keep")?;
        let file = o.dir.join("progress.json");
        std::os::unix::fs::symlink(&outside, &file)?;
        assert!(sweep(&db).is_err());
        fs::remove_file(&file)?;
        fs::hard_link(&outside, &file)?;
        assert!(sweep(&db).is_err());
        fs::remove_file(&file)?;
        publish(&o.dir.join("unknown"), b"keep")?;
        assert!(sweep(&db).is_err());
        fs::remove_file(o.dir.join("unknown"))?;
        let hold = Cleanup {
            db: &db,
            n: N,
            fence: &|| Ok(()),
            census: &|_, _, _| bail!("busy"),
        };
        assert_eq!(hold.run().unwrap_err().to_string(), "busy");
        let owner = o.dir.join("owner.json");
        fs::rename(&owner, tmp.path().join("prior"))?;
        publish(&owner, &fs::read(tmp.path().join("prior"))?)?;
        assert!(sweep(&db).is_err());
        assert!(owner.exists() && o.dir.join("run.lock").exists());
        assert_eq!(fs::read(outside)?, b"keep");
        Ok(())
    }

    #[test]
    fn diagnostics_wait_for_workspace_and_preserve_its_receipt() -> Result<()> {
        let (_tmp, db, o, _) = setup(true)?;
        let key = format!("diagnostic_retired:{}", o.id);
        let retired = get::<Value>(&db.conn, &key)?.unwrap();
        db.conn.execute("DELETE FROM settings WHERE k=?", [&key])?;
        assert!(sweep(&db).is_err() && o.dir.join("workspace.json").is_file());
        put(&db.conn, &key, &retired)?;
        private(&o.plan.root)?;
        assert!(sweep(&db).is_err() && o.dir.is_dir());
        fs::remove_dir(&o.plan.root)?;
        sweep(&db)?;
        assert!(missing(&o.dir));
        assert_eq!(get::<Value>(&db.conn, &key)?, Some(retired));
        Ok(())
    }

    #[test]
    fn operation_referenced_by_reader_is_retained() -> Result<()> {
        let (tmp, db, o, mut proof) = setup(false)?;
        let reader: r2::Bound = serde_json::from_value(proof["reader_plan"].clone())?;
        let original: Value = serde_json::from_slice(&reader.read()?)?;
        for (name, field) in [
            ("boundary", "independent_evidence"),
            ("qualification", "source_build_evidence"),
        ] {
            let mut plan = original.clone();
            let pin = if name == "boundary" {
                &mut plan["epoch_expectations"][N.to_string()]
            } else {
                &mut plan["qualification"]
            };
            let old: r2::Bound = serde_json::from_value(pin.clone())?;
            let mut packet: Value = serde_json::from_slice(&old.read()?)?;
            packet[field] = json!([{"path":o.dir.join("order.json"), "sha256":o.digest()?}]);
            let path = tmp.path().join(format!("extra-{name}"));
            let document = packet.to_string();
            publish(&path, document.as_bytes())?;
            *pin = json!({"path":path,"sha256":sha(document)});
            let reader = tmp.path().join(format!("reader-{name}"));
            let plan = plan.to_string();
            publish(&reader, plan.as_bytes())?;
            proof["reader_plan"] = json!({"path":reader, "sha256":sha(plan)});
            db.conn.execute(
                "UPDATE landings SET proof=? WHERE epoch=?",
                params![proof.to_string(), N],
            )?;
            assert_eq!(
                sweep(&db).unwrap_err().to_string(),
                "guardian files cited by reader"
            );
            assert!(o.dir.join("archive-batch.json").is_file());
        }
        Ok(())
    }

    #[test]
    fn nonempty_attempt_is_never_recursively_removed() -> Result<()> {
        let (_tmp, db, o, _) = setup(false)?;
        let old = o.plan.root.join("saved-download");
        publish(&old, b"evidence")?;
        assert!(sweep(&db).is_err());
        assert_eq!(fs::read(old)?, b"evidence");
        Ok(())
    }

    #[test]
    fn mismatch_is_not_a_general_guardian_or_attempt_exception() -> Result<()> {
        let (_tmp, db, order, _) = setup(false)?;
        let dump = order.plan.root.join(sbpf_dump::PATH);
        private(dump.parent().unwrap())?;
        publish(&dump, b"retained")?;
        assert!(!allowed(sbpf_dump::PATH));
        assert!(sweep(&db).is_err());
        assert_eq!(fs::read(dump)?, b"retained");
        assert!(get::<String>(&db.conn, &mismatch_key(&sbpf_dump::PINS))?.is_none());
        Ok(())
    }

    #[test]
    fn mismatch_digest_can_only_resume_with_its_archive() -> Result<()> {
        let c = Connection::open_in_memory()?;
        c.execute("CREATE TABLE settings(k PRIMARY KEY,v)", [])?;
        let a3 = &sbpf_dump::PINS;
        let a4 = &vote_dump::PINS;
        assert_eq!(mismatch_key(a3), "sbpf-mismatch-digest:1000:3");
        assert_eq!(mismatch_key(a4), "vote-mismatch-digest:1000:4");
        for pin in [a3, a4] {
            let key = mismatch_key(pin);
            mismatch_marker(&c, pin, false)?;
            assert!(mismatch_marker(&c, pin, true).is_err());
            put(&c, &key, &pin.dump)?;
            mismatch_marker(&c, pin, true)?;
            assert!(mismatch_marker(&c, pin, false).is_err());
            put(&c, &key, &if pin.number == 3 { a4.dump } else { a3.dump })?;
            assert!(mismatch_marker(&c, pin, true).is_err());
            assert!(mismatch_marker(&c, pin, false).is_err());
        }
        Ok(())
    }

    // Build a real local_checks effect with a fresh operation ID and the
    // same archive as setup(). The signed destination is a test fixture.
    fn delivered(verify: bool) -> Result<(TempDir, State, Order, Value)> {
        delivered_after(verify, |_, _| Ok(()))
    }

    pub(super) fn delivered_after(
        verify: bool,
        before: impl FnOnce(&State, &Order) -> Result<()>,
    ) -> Result<(TempDir, State, Order, Value)> {
        use std::os::unix::fs::PermissionsExt;
        let (tmp, db, mut order, mut proof) = setup(false)?;
        let mut result: ResultFile =
            serde_json::from_slice(&fs::read(order.dir.join("result.json"))?)?;
        let id = Uuid::new_v4();
        order.id = id;
        order.dir = db.dir.join("ops").join(id.to_string());
        order.plan.reader = Some(serde_json::from_value(proof["reader_plan"].clone())?);
        let journal = order.dir.join("delivery");
        let receipts = order.dir.join("receipts");
        private(&journal)?;
        private(&receipts)?;
        let receipt = receipts.join(format!("epoch-{N}.r2.json"));
        fs::rename(proof["receipt"]["path"].as_str().unwrap(), &receipt)?;
        proof["receipt"]["path"] = json!(receipt);
        let pair = &proof["pair"];
        let publisher = r2::Bound {
            path: tmp.path().join("publisher"),
            sha256: sha("publisher"),
        };
        let plan = r2::SupervisorPlan {
            epoch: N,
            attempt_id: format!("{N}-1"),
            operation_id: id.to_string(),
            generation: db.generation as u64,
            destination: serde_json::from_value(proof["destination"].clone())?,
            archive_sha256: proof["archive_sha256"].as_str().unwrap().into(),
            archive_length: pair["archive"]["length"].as_u64().unwrap(),
            staged_etag: verify.then(|| pair["archive"]["etag"].as_str().unwrap().into()),
            replace_archive: None,
            uploader_sha256: publisher.sha256.clone(),
            delivery: r2::Delivery {
                epoch: N,
                directory: order.plan.output_dir(),
                receipt_directory: receipts,
                reader_plan: serde_json::from_value(proof["reader_plan"].clone())?,
                part_size_mib: 64,
                concurrency: 8,
            },
        };
        let args = if verify {
            plan.prepare_verify(&journal)?
        } else {
            publish(&journal.join("status-commit.lock"), b"")?;
            plan.prepare(&journal)?
        };
        let hash = args.last().unwrap();
        let write = |name: &str, body: Value| -> Result<r2::Bound> {
            let path = journal.join(format!("{name}.json"));
            let raw = serde_json::to_vec(&body)?;
            publish(&path, &raw)?;
            fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
            Ok(r2::Bound {
                path,
                sha256: sha(&raw),
            })
        };
        let stamp = now() * 1000;
        let mut events = Vec::new();
        let mut log = |name: &str, detail: Value| -> Result<()> {
            events.push(write(
                name,
                json!({"event":name,"detail":detail,
                "at_unix_millis":stamp,"plan_sha256":hash}),
            )?);
            Ok(())
        };
        log("started", json!({"pid":42}))?;
        log("local-accepted", json!({"sha256":plan.archive_sha256}))?;
        if !verify {
            for name in ["create-intent", "upload-id", "part-1", "complete-intent"] {
                log(name, json!({"number":1}))?;
            }
        }
        log("staged", pair["archive"].clone())?;
        log("bytes-verified", json!({"sha256":plan.archive_sha256}))?;
        log("playback-verified", proof["remote"].clone())?;
        if !verify {
            log("commit-intent", json!({"playback":proof["remote"]}))?;
            log("marker-response", json!({"confirmed":true}))?;
        }
        log(
            "marker-observed",
            json!({"key":r2::checksum_key(N)?,
            "sha256":proof["sidecar_body_sha256"],"etag":pair["checksum"]["etag"],
            "version":pair["checksum"]["version"],"modified_unix_seconds":null}),
        )?;
        log("receipt", proof["receipt"].clone())?;
        write(
            "landing",
            json!({"schema":"generation-supervisor-landing-v1",
                "identity":sha(json!([plan.destination,pair]).to_string()),"epoch":N,
                "attempt_id":plan.attempt_id,"operation_id":id,"writer_generation":plan.generation,
                "plan":{"path":journal.join("plan.json"),"sha256":hash},"events":events,
                "delivery":proof,"accepted_at_utc":chrono::Utc::now().to_rfc3339(),
                "marker_first_observed_millis":stamp,"marker_modified_seconds":null,
                "marker_provenance":if verify {"existing-pair"}else{"acknowledged"}
            }),
        )?;
        order.action = Action::Deliver {
            publisher,
            plan: Box::new(plan),
            verify,
        };
        db.conn.execute("DELETE FROM landings WHERE epoch=?", [N])?;
        before(&db, &order)?;
        order.issued = now();
        result.id = id;
        result.spec_sha256 = order.digest()?;
        result.owner.unit = order.unit();
        result.owner.iid = id.simple().to_string();
        result.owner.cgroup = format!("/user.slice/{}", order.unit());
        result.owner.phase = order.action.initial().name().into();
        result.observed = order.issued;
        result.result = proof.clone();
        for (name, bytes) in [
            ("order.json", serde_json::to_vec(&order)?),
            ("result.json", serde_json::to_vec(&result)?),
            ("owner.json", serde_json::to_vec(&result.owner)?),
            ("run.lock", vec![]),
        ] {
            publish(&order.dir.join(name), &bytes)?;
        }
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'local_checks',?,NULL)",
            params![
                id.to_string(),
                N,
                order.generation,
                order.issued,
                serde_json::to_string(&order)?
            ],
        )?;
        let mut e = db.epoch(N)?;
        e.operation = Some(id);
        e.phase = Phase::LocalChecks;
        put(&db.conn, &format!("delivery:{N}"), &id)?;
        db.save(&mut e, "dispatched")?;
        finished(&db, &mut e, &order, &result)?;
        Ok((tmp, db, order, proof))
    }

    #[test]
    fn enrolled_delivery_requires_saved_receipt_and_both_locks() -> Result<()> {
        let (_tmp, db, o, proof) = delivered(false)?;
        let status = o.dir.join("delivery/status-commit.lock");
        let receipt = o.dir.join(format!("receipts/epoch-{N}.r2.json"));
        assert!(sweep(&db).is_err() && receipt.is_file());
        r2::save_delivery_evidence(&db.conn, &proof, N)?;
        let key = format!("operation_retired:{}", o.id);
        let held = lock(&status)?;
        assert!(sweep(&db).is_err() && receipt.is_file());
        assert!(get::<String>(&db.conn, &format!("removing:{key}"))?.is_some());
        drop(held);
        let held = lock(&o.dir.join("run.lock"))?;
        assert!(sweep(&db).is_err() && status.is_file());
        drop(held);
        let raw = fs::read(&receipt)?;
        sweep(&db)?;
        assert!(missing(&o.dir));
        let hash = get::<String>(&db.conn, &key)?.unwrap();
        let data: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='operation_archive' AND sha=?",
            params![N, hash],
            |r| r.get(0),
        )?;
        let archive: Archive = serde_json::from_str(&data)?;
        assert_eq!(
            archive
                .document(&format!("receipts/epoch-{N}.r2.json"))?
                .as_bytes(),
            raw
        );
        assert!(archive.files.contains_key("delivery/part-1.json"));
        r2::checked_saved(&db.conn, &proof, N, Some(&o.plan.archive_path()))?;
        Ok(())
    }

    #[test]
    fn verification_resumes_without_loose_receipt_after_restart() -> Result<()> {
        let (_tmp, db, o, proof) = delivered(true)?;
        r2::save_delivery_evidence(&db.conn, &proof, N)?;
        let receipt = o.dir.join(format!("receipts/epoch-{N}.r2.json"));
        let interrupted = Cleanup {
            db: &db,
            n: N,
            census: &|_, _, _| Ok(()),
            fence: &|| {
                ensure!(receipt.exists(), "stopped after receipt");
                Ok(())
            },
        };
        assert_eq!(
            interrupted.run().unwrap_err().to_string(),
            "stopped after receipt"
        );
        assert!(missing(&receipt) && o.dir.join("delivery/landing.json").is_file());
        let root = db.dir.clone();
        drop(db);
        let db = State::open(&root, None, true)?;
        r2::checked_saved(&db.conn, &proof, N, None)?;
        sweep(&db)?;
        sweep(&db)?;
        assert!(missing(&o.dir));
        Ok(())
    }

    #[test]
    fn pending_status_unclaimed_event_and_changed_receipt_are_vetoes() -> Result<()> {
        use std::os::unix::fs::PermissionsExt;
        let (_tmp, db, o, proof) = delivered(false)?;
        r2::save_delivery_evidence(&db.conn, &proof, N)?;
        for file in [
            "delivery/status-pending",
            "delivery/part-2.json",
            "receipts/epoch-1.r2.json",
        ] {
            let path = o.dir.join(file);
            publish(&path, b"unexpected")?;
            fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
            assert!(sweep(&db).is_err() && path.is_file());
            fs::remove_file(path)?;
        }
        let receipt = o.dir.join(format!("receipts/epoch-{N}.r2.json"));
        fs::remove_file(&receipt)?;
        publish(&receipt, b"changed")?;
        fs::set_permissions(&receipt, fs::Permissions::from_mode(0o400))?;
        assert!(sweep(&db).is_err() && o.dir.join("delivery/landing.json").is_file());
        assert!(
            get::<String>(&db.conn, &format!("removing:operation_retired:{}", o.id))?.is_none()
        );
        Ok(())
    }
}
