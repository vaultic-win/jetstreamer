//! A reviewed delivery which failed before creating an upload. Only its
//! original guardian files may be retired, including after a partial unlink.
use super::*;
use crate::engine::delivery_retry;

// The small operation journals outlive the landed local output. Refuse an
// unreviewed prior before the first output unlink, including on restart.
pub(in crate::engine::landed) fn preflight_delivery(db: &State, permit: &Permit<'_>) -> Result<()> {
    let n = permit.archive.epoch;
    let multiple: bool = db.conn.query_row(
        "SELECT count(*) > 1 FROM effects WHERE epoch=? AND kind='local_checks'
         AND (json_extract(result,'$.error') IS NOT ? OR json_type(result,'$.owner') IS NOT NULL)",
        params![n, LOST_JOB],
        |row| row.get(0),
    )?;
    if !multiple {
        return Ok(());
    }
    let fence = || finish::check_authority(db, permit);
    fence()?;
    let id = super::super::delivery::enrolled(&db.conn, n, &db.dir, &permit.delivery)?
        .context("missing delivery successor")?;
    let pins = reader_files(&permit.delivery, n)?;
    Cleanup {
        db,
        n,
        fence: &fence,
        census: &local::check_lane_processes,
    }
    .earlier_deliveries(id, &permit.delivery, &pins, DeliveryPass::BeforeOutput)?;
    fence()
}

// Portable manifests are in depth-first lexical order. The two directories
// and both empty locks are mandatory. There can be no multipart event,
// pending write, temporary file, local acceptance or loose receipt.
const MEMBERS: [&str; 13] = [
    "",
    "delivery",
    "delivery/plan.json",
    "delivery/started.json",
    "delivery/status-commit.lock",
    "drain.json",
    "order.json",
    "owner.json",
    "progress.json",
    "receipts",
    "result.json",
    "run.lock",
    "spawn.json",
];

pub(super) fn layout(m: &Manifest) -> Result<()> {
    let (uid, gid) = unsafe { (libc::geteuid(), libc::getegid()) };
    ensure!(
        m.0.len() == MEMBERS.len()
            && m.0.iter().zip(MEMBERS).all(|(entry, name)| {
                entry.path == name
                    && entry.uid == uid
                    && entry.gid == gid
                    && match name {
                        "" | "delivery" | "receipts" => entry.directory && entry.mode == 0o700,
                        "delivery/status-commit.lock" | "run.lock" => {
                            !entry.directory && entry.mode == 0o600 && entry.size == 0
                        }
                        "delivery/plan.json" | "delivery/started.json" => {
                            !entry.directory
                                && entry.mode == 0o400
                                && (1..=65536).contains(&entry.size)
                        }
                        _ => {
                            !entry.directory
                                && entry.mode == 0o600
                                && (1..16 << 20).contains(&entry.size)
                        }
                    }
            }),
        "unexpected reviewed delivery contents"
    );
    Ok(())
}

pub(super) struct Review {
    pub(super) digest: String,
    documents: BTreeMap<String, String>,
}

impl Review {
    pub(super) fn load(c: &Connection, prior: &Order, raw: &str, winner: &Order) -> Result<Self> {
        let result: ResultFile = serde_json::from_str(raw)?;
        ensure!(
            prior.id != winner.id
                && prior.attempt == winner.attempt
                && (prior.issued..=winner.issued).contains(&result.observed),
            "foreign delivery retry"
        );
        let digest =
            delivery_retry::reviewed(c, prior, raw)?.context("unreviewed failed delivery")?;
        ensure!(crate::repair::digest(&digest, 64), "bad review digest");
        let documents = delivery_retry::documents(c, prior)?;
        Ok(Self { digest, documents })
    }

    pub(super) fn verify(
        &self,
        archive: &Archive,
        order: &Order,
        result: &ResultFile,
    ) -> Result<()> {
        let Action::Deliver {
            publisher,
            plan,
            verify: false,
        } = &order.action
        else {
            bail!("wrong reviewed delivery action");
        };
        ensure!(
            archive.path == order.dir
                && archive.delivery_review.as_ref() == Some(&self.digest)
                && archive.files.len() == self.documents.len()
                && archive
                    .files
                    .iter()
                    .all(|(name, body)| self.documents.get(name) == Some(&sha(body)))
                && !result.safe
                && result.exit == Some(1)
                && result.error.as_deref()
                    == Some(
                        "Local checks failed: Local checks engine returned Some(1), outputs retained"
                    )
                && result.result.is_null()
                && result.replay_failure.is_none()
                && result.bootstrap_parts.is_none(),
            "changed reviewed delivery documents or failure"
        );
        let body = archive.document("delivery/plan.json")?;
        let event: Value = serde_json::from_str(archive.document("delivery/started.json")?)?;
        let progress: executor::Progress =
            serde_json::from_str(archive.document("progress.json")?)?;
        let started = event["at_unix_millis"]
            .as_u64()
            .context("missing delivery start")?;
        ensure!(
            plan.operation_id == order.id.to_string()
                && plan.epoch == order.plan.epoch
                && plan.delivery.epoch == plan.epoch
                && plan.attempt_id == format!("{}-{}", plan.epoch, order.attempt)
                && plan.generation == u64::try_from(order.generation)?
                && plan.staged_etag.is_none()
                && plan.replace_archive.is_none()
                && plan.uploader_sha256 == publisher.sha256
                && plan.delivery.directory == order.plan.output_dir()
                && plan.delivery.receipt_directory == order.dir.join("receipts")
                && json!(order.plan.reader) == json!(plan.delivery.reader_plan)
                && body
                    == serde_json::to_string(&json!({
                        "schema":"generation-supervisor-sync-v1", "plan":plan,"args":plan.delivery.args(false)?
                    }))?
                && progress.phase == Phase::LocalChecks
                && progress.exe == publisher.path
                && progress.child > 1
                && progress.child_ticks > 0
                && (order.issued..=result.observed).contains(&progress.sample.at)
                && (result.owner.observed..=progress.sample.at)
                    .contains(&i64::try_from(started / 1000)?)
                && event
                    == json!({"event":"started","at_unix_millis":started,"plan_sha256":sha(body),"detail":{"pid":progress.child}}),
            "changed reviewed delivery plan or start"
        );
        Ok(())
    }
}

impl Cleanup<'_> {
    // Never remove the successful delivery's original receipt while an
    // entered predecessor has unclassified state. The real retirement
    // reopens and checks everything after the winner has been archived.
    pub(super) fn preflight_reviewed_delivery(
        &self,
        order: &Order,
        raw: &str,
        review: &Review,
    ) -> Result<()> {
        (self.fence)()?;
        let id = order.id.to_string();
        let c = &self.db.conn;
        let key = format!("operation_retired:{id}");
        ensure!(
            get::<String>(c, &key)?.is_none()
                && get::<String>(c, &format!("removing:{key}"))?.is_none(),
            "predecessor retirement before winner"
        );
        let ops = local::open_dir(&local::private_root(&self.db.dir)?, "ops")?;
        let target = Target::ReviewedDelivery(order, raw, review);
        let archive = Archive::capture(&ops, &order.dir, &id, target)?;
        archive.verify_guardian(c, order, raw, true, Some(review))?;
        (self.census)(&order.dir, &archive.manifest, false)?;
        let dir = local::open_dir(&ops, &id)?;
        let run = local::read_file(&dir, "run.lock")?;
        FileExt::try_lock_exclusive(&run).context("reviewed guardian still running")?;
        let status = local::read_file(&dir, "delivery/status-commit.lock")?;
        FileExt::try_lock_exclusive(&status).context("reviewed delivery status still active")?;
        (self.fence)()
    }
}

#[cfg(test)]
mod tests;
