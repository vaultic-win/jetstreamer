//! Retire only the exact confirmed live pair, separately corroborated CAR
//! pair, pinned audit download and closed per-epoch spool. The ordinary
//! managed copy remains intact until this succeeds. The producer receipts,
//! audit work and all remote data are outside the removal set.
use super::*;
use crate::{
    storage::local,
    tip::{capture, comparison},
};
use files::Member;
use landed::Permit;
use spool::Spool;
mod files;
mod spool;
#[cfg(test)]
mod tests;

fn hash(s: &str) -> bool {
    s.len() == 64
        && s.bytes().any(|b| b != b'0')
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Scope {
    capture: r2::Bound,
    marker: Value,
    path: PathBuf,
    files: [Member; 5],
    spool: Option<Spool>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Intent {
    scope: Scope,
    objects: Option<local::Manifest>,
}

fn verification(
    permit: &Permit<'_>,
    live: &replay::Archive,
    cap: &capture::Capture,
) -> Result<String> {
    let db = permit.db;
    let n = live.epoch;
    let v = get::<Value>(&db.conn, &format!("tip_verified:{n}"))?
        .context("missing local verification")?;
    let digest = v["verification_sha256"]
        .as_str()
        .filter(|s| hash(s))
        .context("invalid verification digest")?;
    let id: Uuid = serde_json::from_value(v["operation"].clone())?;
    let raw: String = db.conn.query_row(
        "SELECT spec FROM effects WHERE epoch=? AND id=? AND result IS NOT NULL",
        params![n, id.to_string()],
        |r| r.get(0),
    )?;
    let order: Order = serde_json::from_str(&raw)?;
    let Action::Deliver { ref plan, .. } = order.action else {
        bail!("verification is not a delivery")
    };
    let reader = order.plan.reader.as_ref().context("missing live reader")?;
    let handoff = serde_json::to_string(&json!({
        "original":live, "copy":permit.archive, "plan":cap.cfg.plan, "reader":reader
    }))?;
    let proof = sha(&handoff);
    ensure!(
        v["archive_sha256"] == live.sha256
            && order.id == id
            && order.plan.epoch == n
            && order.node == db.config.node
            && order.attempt == db.epoch(n)?.attempt
            && order.plan.archive_path() == permit.archive.path
            && order.plan.node == cap.cfg.node
            && order.plan.output_dir() == plan.delivery.directory
            && plan.delivery.reader_plan.path == reader.path
            && plan.delivery.reader_plan.sha256 == reader.sha256
            && get::<String>(&db.conn, &format!("cleanup:{n}:{}", order.attempt))?.as_ref()
                == Some(&proof)
            && retirement::has_proof(&db.conn, n, "live_handoff", &proof, &handoff)?
            && plan.epoch == n
            && plan.archive_sha256 == live.sha256
            && plan.archive_length == live.bytes
            && plan.operation_id == id.to_string()
            && order.dir == db.dir.join("ops").join(id.to_string()),
        "verification belongs to a different operation"
    );
    if !db.conn.query_row::<bool, _, _>(
        "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='poh_verified' AND data=?)",
        params![n, serde_json::to_string(&v)?],
        |r| r.get(0),
    )? {
        // A fast delivery can finish between observations. The controller
        // records the full landing document digest instead in that case.
        // A multipart landing can contain thousands of event references.
        // Use the journal's bounded 16 MiB digest reader.
        let pin = r2::Bound {
            path: order.dir.join("delivery/landing.json"),
            sha256: digest.to_owned(),
        };
        let m = pin.path.symlink_metadata()?;
        ensure!(
            m.uid() == unsafe { libc::geteuid() } && m.mode() & 0o7777 == 0o400,
            "unsafe landing receipt"
        );
        let landed: Value = serde_json::from_slice(&pin.read()?)?;
        ensure!(
            landed["schema"] == "generation-supervisor-landing-v1"
                && landed["operation_id"] == id.to_string()
                && landed["epoch"] == n
                && landed["delivery"]["archive_sha256"] == live.sha256
                && sha(serde_json::to_vec(&landed["delivery"])?) == permit.proof,
            "unbound landing verification"
        );
    }
    Ok(digest.into())
}

fn grant(permit: &Permit<'_>) -> Result<capture::Grant> {
    permit.fence()?;
    let db = permit.db;
    let n = permit.archive.epoch;
    let release = permit.release()?;
    let g = release.tip.context("no live retirement release")?;
    g.validate(db, &release.exclusive)?;
    ensure!(
        g.retire
            && replay::modern_epoch(n)
            && release.exclusive.contains(&n)
            && !get::<bool>(&db.conn, "drain")?.unwrap_or_default()
            && Intake::load(&db.conn, &db.config)?.includes(n)
            && !handoff::reserved(db, n)?
            && repair::pending_retry(&db.conn, n)?.is_none()
            && !r2::status_cleanup_pending(db, n)?,
        "live retirement disabled or still claimed"
    );
    Ok(g)
}

impl Scope {
    fn load(permit: &Permit<'_>, side: Option<replay::Identity>) -> Result<Self> {
        let db = permit.db;
        let c = &db.conn;
        let n = permit.archive.epoch;
        let g = grant(permit)?;
        let cap = capture::Capture::load(db, None)?.context("missing capture binding")?;
        let live = get::<replay::Archive>(c, &format!("live_archive:{n}"))?
            .context("missing original live binding")?;
        let car = get::<replay::Archive>(c, &format!("tip_audit:{n}"))?
            .context("independent CAR still pending")?;
        let compare = get::<comparison::Comparison>(c, &format!("comparison:{n}"))?
            .context("unconfirmed corroboration")?;
        let closed =
            get::<Value>(c, &format!("tip_closed:{n}"))?.context("missing live closure")?;
        ensure!(
            get::<u64>(c, "capture_open_epoch")?.is_some_and(|next| next > n)
                && c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='corroborated' AND data=?) AND NOT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind='disputed')",
                    params![n, serde_json::to_string(&compare)?, n],
                    |row| row.get(0)
                )?,
            "missing or disputed comparison"
        );
        let mut staged = live.clone();
        staged.identity = permit.archive.identity.clone();
        staged.path = permit.archive.path.clone();
        ensure!(
            live.epoch == n
                && db.epoch(n)?.profile == stream::PROFILE
                && staged == permit.archive
                && live.path != staged.path
                && live.identity.inode != staged.identity.inode
                && cap.cfg.comparator.is_some()
                && cap.pin.sha256 == g.capture_sha256
                && cap.plan.contains(n)
                && live.receipt.path == cap.plan.receipt(n)
                && live.path == cap.plan.output.join(r2::archive_key(n)?)
                && live.manifest_fingerprint == format!("sha256:{}", cap.cfg.plan.sha256)
                && closed["archive_sha256"] == live.sha256
                && closed["bytes"] == live.bytes
                && closed["terminal_slot"] == live.terminal_slot
                && closed["transactions"] == compare.live.transactions
                && !local::present(
                    &local::private_root(&cap.plan.output)?,
                    &format!("epoch-{n}.jet.partial")
                )?
                && !local::present(
                    &local::private_root(&cap.plan.scratch)?,
                    &format!("live-{n}.pending")
                )?,
            "unsettled or different live generation"
        );
        let (plan, _, download) = corroborate::frozen(db, n, &live, &car)?;
        let bootstrap: PathBuf = serde_json::from_value(
            serde_json::from_slice::<Value>(&cap.cfg.plan.read()?)?["snapshot"].clone(),
        )?;
        ensure!(
            plan.storage.is_none()
                && plan.private_tail.is_none()
                && plan.reader.is_some()
                && plan.reader.as_ref() == g.audit_readers.get(&n)
                && download.path == plan.snapshot_path()
                && download.path.parent() == Some(plan.root.as_path())
                && download.bytes == download.identity.length
                && download.identity.mode & 0o7777 == 0o400
                && bootstrap.is_absolute()
                && !bootstrap.starts_with(&plan.root)
                && !cap.plan.output.starts_with(&plan.root)
                && !plan.root.starts_with(&cap.plan.output),
            "unexpected audit snapshot or private output"
        );
        let checksum = comparison::corroborated(&compare, &live, &car, &cap.cfg.plan.sha256)?;
        let verification = verification(permit, &live, &cap)?;
        let marker = json!({"schema":"jetstreamer-live-retired-v1","epoch":n,
            "plan_sha256":cap.cfg.plan.sha256,"receipt_sha256":live.receipt.sha256,
            "archive_sha256":live.sha256,"verification_sha256":verification,
            "landing_sha256":permit.proof,"corroboration_sha256":sha(serde_json::to_vec(&compare)?)});
        let files = [
            Member::new(download.path, download.sha256, download.identity)?,
            Member::sidecar(&car, Some(checksum))?,
            Member::archive(&car)?,
            Member::sidecar(&live, side)?,
            Member::archive(&live)?,
        ];
        ensure!(
            files
                .iter()
                .map(|f| (f.stamp.device, f.stamp.inode))
                .collect::<BTreeSet<_>>()
                .len()
                == files.len()
                && files[3].stamp.mode & 0o7777 == 0o400
                && files[0].path != cap.plan.receipt(n),
            "overlapping live retirement artifacts"
        );
        Ok(Self {
            capture: cap.pin,
            marker,
            path: cap.plan.output.join(format!("live-{n}.retired.json")),
            files,
            spool: Spool::bind(c, cap.cfg.spool.as_deref(), &live, g.early_access)?,
        })
    }
    fn recheck(&self, permit: &Permit<'_>) -> Result<()> {
        ensure!(
            self == &Self::load(permit, Some(self.files[3].stamp.clone()))?,
            "live retirement evidence changed"
        );
        Ok(())
    }
}

impl Intent {
    fn acquire(permit: &Permit<'_>) -> Result<(Self, String, bool)> {
        let db = permit.db;
        let n = permit.archive.epoch;
        let key = format!("live_retirement:{n}");
        if let Some(id) = get::<String>(&db.conn, &key)? {
            let raw: String = db.conn.query_row(
                "SELECT data FROM evidence WHERE epoch=? AND kind='live_retirement' AND sha=?",
                params![n, id],
                |r| r.get(0),
            )?;
            ensure!(sha(&raw) == id, "changed live retirement intent");
            let intent: Self = serde_json::from_str(&raw)?;
            intent.scope.recheck(permit)?;
            ensure!(
                intent.scope.spool.is_some() == intent.objects.is_some(),
                "missing spool intent"
            );
            return Ok((intent, id, true));
        }
        let scope = Scope::load(permit, None)?;
        ensure!(
            scope
                .path
                .symlink_metadata()
                .is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound)
                && get::<Value>(&db.conn, &format!("live_retired:{n}"))?.is_none()
                && get::<Value>(&db.conn, &format!("live_unlink:{n}"))?.is_none(),
            "unowned retirement state"
        );
        let objects = scope.spool.as_ref().map(Spool::snap).transpose()?;
        for file in &scope.files {
            file.verify()?;
        }
        scope.recheck(permit)?;
        permit.confirm(false)?;
        let intent = Self { scope, objects };
        let id = db.transaction(|c| {
            grant(permit)?;
            ensure!(get::<Value>(c, &key)?.is_none(), "concurrent retirement");
            let digest = evidence(c, n, "live_retirement", &intent)?;
            ensure!(
                retirement::has_proof(
                    c,
                    n,
                    "live_retirement",
                    &digest,
                    &serde_json::to_string(&intent)?
                )?,
                "live retirement evidence collision"
            );
            put(c, &key, &digest)?;
            put(c, &format!("live_unlink:{n}"), &0)?;
            Ok(digest)
        })?;
        Ok((intent, id, false))
    }
}

/// The next intended unlink is durable before unlinkat. Only *that* loss
/// is resumable. A missing later file, or any earlier resurrection, vetoes.
fn remaining(files: &[Member], cursor: usize) -> Result<usize> {
    ensure!(cursor <= files.len(), "invalid live retirement cursor");
    let mut count = 0;
    for (i, file) in files.iter().enumerate() {
        if file.present()? {
            ensure!(i + 1 >= cursor, "retired file reappeared");
        } else {
            ensure!(
                i == count && i < cursor,
                "missing file without unlink intent"
            );
            count += 1;
        }
    }
    Ok(count)
}

pub(super) fn retire(permit: &Permit<'_>) -> Result<()> {
    let db = permit.db;
    let n = permit.archive.epoch;
    let (intent, id, resume) = Intent::acquire(permit)?;
    let scope = &intent.scope;
    let done = format!("live_retired:{n}");
    let key = format!("live_unlink:{n}");
    let cursor = get::<usize>(&db.conn, &key)?.context("missing retirement cursor")?;
    let first = remaining(&scope.files, cursor)?;
    let body = serde_json::to_vec(&scope.marker)?;
    let receipt = json!({"intent":id,"marker":scope.marker});
    if let Some(prior) = get::<Value>(&db.conn, &done)? {
        ensure!(
            prior == receipt && first == scope.files.len(),
            "retirement completion changed"
        );
        if let Some(spool) = &scope.spool {
            spool.gone()?;
        }
        return files::marker(&scope.path, &body, false);
    }
    let fence = || -> Result<()> {
        grant(permit)?;
        ensure!(
            get::<String>(&db.conn, &format!("live_retirement:{n}"))?.as_ref() == Some(&id),
            "changed retirement intent"
        );
        Ok(())
    };
    if resume {
        for file in &scope.files[first..] {
            file.verify()?;
        }
    }
    if let (Some(spool), Some(objects)) = (&scope.spool, &intent.objects) {
        if cursor > 0 {
            spool.gone()?;
        } else {
            spool.remove(
                objects,
                resume,
                &|| permit.confirm(resume),
                &fence,
                local::check_lane_processes,
            )?;
        }
    }
    scope.recheck(permit)?;
    permit.confirm(resume)?;
    fence()?;
    files::marker(&scope.path, &body, cursor == 0)?;
    for (i, file) in scope.files.iter().enumerate().skip(first) {
        db.transaction(|c| {
            fence()?;
            ensure!(
                get::<usize>(c, &key)?.is_some_and(|k| k == i || k == i + 1),
                "concurrent live unlink"
            );
            put(c, &key, &(i + 1))
        })?;
        file.remove(&local::check_closed_processes, &|| {
            fence()?;
            files::marker(&scope.path, &body, false)?;
            scope.recheck(permit)
        })?;
    }
    ensure!(
        remaining(&scope.files, scope.files.len())? == scope.files.len(),
        "live retirement incomplete"
    );
    files::marker(&scope.path, &body, false)?;
    db.transaction(|c| {
        fence()?;
        put(c, &done, &receipt)?;
        event(c, Some(n), "live_retired", &receipt)
    })
}
