//! Extend a stopped, reviewed historical replay by one adjacent epoch.
//! Ordinary bind and startup keep enforcing the complete approved runtime.
//! This command never starts a controller, allocates an attempt or publishes.
use super::*;
use crate::tip;
mod history;
mod parallel;
mod retained;
mod settled;
mod successor;
mod third;

const FIRST: u64 = 1000;
const START_V5: u64 = third::NEW + 1;
pub(super) const LAST_V5: u64 = 1034;
pub(super) const MAX_PEERS: usize = 24;
const SCHEMA_V5: &str = "generation-supervisor-backfill-extension-v5";
const SCHEMA: &str = "generation-supervisor-backfill-extension-v1";

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Extension {
    campaign: Uuid,
    boot: String,
    generation: i64,
    epoch: u64,
    original: r2::Bound,
    approved_config: r2::Bound,
    replacement: r2::Bound,
    prior_runtime: String,
    next_runtime: String,
    inventory_at: i64,
    inventory_sha256: String,
    intake_sha256: String,
    predecessor: String,
    seam: String,
    plan_sha256: String,
    provenance_sha256: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    producer_qualification: Option<r2::Bound>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    previous_review: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    retained_replay: Option<String>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Review {
    schema: String,
    extension: Extension,
    issued_at: i64,
    valid_until: i64,
    approve_one_epoch: bool,
}

impl Review {
    fn schema_matches(&self) -> bool {
        let x = &self.extension;
        match self.schema.as_str() {
            successor::SCHEMA_V3 => return x.epoch == FIRST + 2 && self.parallel_pins(),
            successor::SCHEMA_V4 => return x.epoch == FIRST + 3 && self.parallel_pins(),
            SCHEMA_V5 => return (START_V5..=LAST_V5).contains(&x.epoch) && self.parallel_pins(),
            _ => (),
        }
        x.retained_replay.is_none()
            && x.previous_review.is_none()
            && match &x.producer_qualification {
                None => self.schema == SCHEMA,
                Some(_) => self.schema == successor::SCHEMA && x.epoch == FIRST + 1,
            }
    }

    fn parallel_pins(&self) -> bool {
        let x = &self.extension;
        x.producer_qualification.is_some()
            && x.previous_review
                .as_ref()
                .is_some_and(|h| repair::digest(h, 64))
            && x.retained_replay
                .as_ref()
                .is_none_or(|h| repair::digest(h, 64))
    }

    fn check(&self, current: &Extension, at: i64) -> Result<()> {
        ensure!(
            self.schema_matches()
                && self.approve_one_epoch
                && &self.extension == current
                && current.generation > 0
                && current.inventory_at > 0
                && self.issued_at >= current.inventory_at
                && at.saturating_sub(current.inventory_at) < 1800
                && (self.issued_at..self.valid_until).contains(&at)
                && self.valid_until.saturating_sub(self.issued_at) <= 1800,
            "changed or expired historical extension"
        );
        Ok(())
    }
}

// Apply the same restriction before approval and when finishing a pending
// binding written by an older supervisor. The predecessor stays unchanged.
fn extension_node(cfg: &Config, epoch: u64) -> Result<&replay::Bound> {
    let node = cfg
        .replay
        .nodes
        .get(&epoch)
        .context("missing explicit extension node")?;
    ensure!(
        !e1000_images::restricted(&node.sha256),
        "the E1000-only image cannot run another epoch"
    );
    Ok(node)
}

// V1 reuses the predecessor's effective node, which can differ from the
// default. The separate E1001 review changes only that new node and revision.
fn policy(
    old: &Config,
    active: &Release,
    next: &Config,
    proposed: &Release,
    qualified: bool,
) -> Result<u64> {
    let last = *old.assigned.last().context("missing predecessor")?;
    let n = last.checked_add(1).context("epoch overflow")?;
    if let Some(warning) = tip::transaction_warning(n) {
        bail!("{warning}");
    }
    ensure!(
        old.assigned.iter().copied().eq(FIRST..=last)
            && !old.repairs.enabled
            && old.limits.system_scope.is_some()
            && match (qualified, n) {
                (true, third::NEW) => old.limits.max_lanes == 2,
                (true, START_V5..=LAST_V5) =>
                    (3..=MAX_PEERS).contains(&old.limits.max_lanes)
                        && old.limits.max_lanes as u64 <= last - FIRST,
                _ => old.limits.max_lanes == 1,
            }
            && active.exclusive == old.assigned
            && active.offload.is_none()
            && active.tip.is_none()
            && active.trace_sender.is_none()
            && active.transfers.is_empty()
            && old.replay.bootstrap_handoffs.is_empty()
            && proposed.valid_until >= active.valid_until,
        "expected an exclusive historical Agave backfill"
    );
    let mut grant = active.clone();
    grant.exclusive.insert(n);
    grant.valid_until = proposed.valid_until;
    let prior = old.replay.nodes.get(&last).unwrap_or(&old.replay.node);
    let node = extension_node(next, n)?;
    if qualified {
        successor::replacement(n, active, proposed, prior, node)?;
        if n >= third::NEW {
            for epoch in FIRST..last {
                let earlier = old.replay.nodes.get(&epoch).unwrap_or(&old.replay.node);
                ensure!(
                    earlier.path != node.path && earlier.sha256 != node.sha256,
                    "E{n} cannot reuse the E{epoch} producer"
                );
            }
        }
        grant.source_revision.clone_from(&proposed.source_revision);
    } else {
        ensure!(node == prior, "V1 requires the predecessor's executable");
    }
    ensure!(
        next.assigned == grant.exclusive
            && serde_json::to_value(grant)? == serde_json::to_value(proposed)?,
        "only the adjacent epoch and a non-shortening lease may be added"
    );
    let mut allowed = old.clone();
    allowed.ownership.clone_from(&next.ownership);
    allowed.assigned.insert(n);
    if qualified && n >= FIRST + 2 {
        parallel::budget(&mut allowed, next, n)?;
    }
    let t = &mut allowed.replay;
    let add = &next.replay;
    let reader = add.readers.get(&n).context("missing explicit reader")?;
    ensure!(
        t.nodes.insert(n, node.clone()).is_none() && t.readers.insert(n, reader.clone()).is_none(),
        "reserved inputs already exist"
    );
    let manifest = add
        .manifest_for
        .get(&n)
        .context("pin the next singleton manifest")?;
    let fingerprint = add
        .manifests
        .get(manifest)
        .context("missing new manifest")?;
    ensure!(
        t.manifests
            .insert(manifest.clone(), fingerprint.clone())
            .is_none()
            && t.manifest_for.insert(n, manifest.clone()).is_none(),
        "expected a new manifest"
    );
    ensure!(
        serde_json::to_value(allowed)? == serde_json::to_value(next)?,
        "unrelated change to runtime, ownership policy, inputs or limits"
    );
    Ok(n)
}

fn document(pin: &replay::Bound) -> Result<Value> {
    let bound = r2::Bound {
        path: pin.path.clone(),
        sha256: pin.sha256.clone(),
    };
    Ok(serde_json::from_slice(&bound.read()?)?)
}

// Compare the full qualification, even fields that don't affect this run.
// Each of these plans must also pass the ordinary typed enrollment checks.
fn reader(plan: &ReplayPlan) -> Result<(Value, Value)> {
    let mut doc = document(plan.reader.as_ref().context("missing reader")?)?;
    let expectations = doc
        .as_object_mut()
        .context("reader plan")?
        .remove("epoch_expectations")
        .context("reader expectations")?;
    ensure!(
        expectations.as_object().is_some_and(|m| m.len() == 1),
        "expected singleton expectation"
    );
    let pin: replay::Bound = serde_json::from_value(expectations[plan.epoch.to_string()].clone())?;
    Ok((doc, document(&pin)?))
}

fn seam(done: &Value, prev: &Value, next: &Value, n: u64) -> Result<String> {
    ensure!(
        done["parent"] == landed::compact::edge(prev, "parent")?
            && done["terminal"] == landed::compact::edge(prev, "terminal")?,
        "independent reader edges disagree with completed backfill"
    );
    adjacent(prev, next, n)
}

fn adjacent(prev: &Value, next: &Value, n: u64) -> Result<String> {
    let (Some(_), Some(mut right)) = landing_links::finalized(prev, n - 1)? else {
        bail!("incomplete independent predecessor boundaries");
    };
    let (Some(mut left), Some(_)) = landing_links::finalized(next, n)? else {
        bail!("incomplete independent successor boundaries");
    };
    // The two captures have different filenames and census windows.
    for link in [&mut right, &mut left] {
        link.as_object_mut()
            .context("invalid link")?
            .remove("evidence");
    }
    ensure!(
        left == right
            && landed::compact::edge(prev, "terminal")? == landed::compact::edge(next, "parent")?,
        "adjacent reader boundaries disagree"
    );
    Ok(sha(serde_json::to_vec(&left)?))
}

fn stopped(db: &State) -> Result<()> {
    stopped_except(db, None)
}

fn stopped_except(db: &State, retained: Option<Uuid>) -> Result<()> {
    let c = &db.conn;
    ensure!(
        db.config.first == FIRST
            && db.config.track_tip
            && get::<Value>(c, "controller")?.is_none()
            && get::<i64>(c, "follow")?.is_some_and(|g| g > 0 && g <= db.generation)
            && get::<bool>(c, "pause")? == Some(true)
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM tickets WHERE result IS NULL)
              OR EXISTS(SELECT 1 FROM effects WHERE result IS NULL AND (?1 IS NULL OR epoch != 1001 OR id != ?1))",
                [retained.map(|op|op.to_string())],
                |r| r.get(0)
            )?
            && db
                .epochs()?
                .iter()
                .all(|e| (retained.is_some() && e.epoch==FIRST+1 && e.operation==retained) || (e.owner.is_none() && e.operation.is_none() && e.status.is_none())),
        "cleanly stop a paused, settled historical follower first"
    );
    Ok(())
}

fn completed(db: &State, row: &r2::Observation) -> Result<(String, Value)> {
    let n = row.pair.epoch;
    let e = db.epoch(n)?;
    let (at, raw): (i64, String) =
        db.conn
            .query_row("SELECT at,proof FROM landings WHERE epoch=?", [n], |r| {
                Ok((r.get(0)?, r.get(1)?))
            })?;
    ensure!(
        row.pair.classify()?.state == r2::InventoryState::ReadyPair
            && row.status.is_none()
            && e.phase == Phase::Landed
            && e.landed == Some(at)
            && !e.held
            && !e.imported
            && e.inventory == "ready-pair"
            && e.status.is_none()
            && e.operation.is_none()
            && e.owner.is_none()
            && e.artifacts.is_empty()
            && !r2::status_cleanup_pending(db, n)?,
        "predecessor is not a retired local landing"
    );
    let proof: Value = serde_json::from_str(&raw)?;
    let (_, done) = landed::compact::peer(&db.conn, n, &proof, row)?;
    landed::compact::retired(db, n)?;
    Ok((sha(raw), done))
}

fn complete_inventory(db: &State, cut: &[r2::Observation], destination: &r2::Destination) -> bool {
    cut.iter().map(|r| r.pair.epoch).eq(FIRST..=db.config.last)
        && cut.iter().all(|row| &row.destination == destination)
}

// Discovery appends unassigned epochs and invalidates the reporting clock.
// The last accepted cut still covers every assignment. Reuse it for scan
// scheduling only, never for admission or an extension review.
fn covers_assignments(db: &State, cut: &[r2::Observation], n: u64) -> Result<bool> {
    let (Some(first), Some(last)) = (cut.first(), cut.last()) else {
        return Ok(false);
    };
    if complete_inventory(db, cut, &first.destination) {
        return Ok(true);
    }
    let end = last.pair.epoch;
    if !(n..db.config.last).contains(&end)
        || !cut.iter().map(|row| row.pair.epoch).eq(FIRST..=end)
        || cut.iter().any(|row| row.destination != first.destination)
        || get::<i64>(&db.conn, "inventory_at")? != Some(0)
        || get::<String>(&db.conn, "inventory_dest")?.as_ref() != Some(&first.destination.account)
    {
        return Ok(false);
    }
    let mut stmt = db.conn.prepare(
        "SELECT kind,data FROM events WHERE epoch IS NULL
         AND kind IN ('accepted_observation','tip_extended') ORDER BY seq DESC",
    )?;
    let mut events = stmt.query([])?;
    let mut through = db.config.last;
    while let Some(event) = events.next()? {
        let data: String = event.get(1)?;
        if event.get::<_, String>(0)? == "accepted_observation" {
            if through != end {
                return Ok(false);
            }
            let pin: String = serde_json::from_str(&data)?;
            let entries = serde_json::to_value(cut)?;
            return Ok(diagnostic::receipt(&db.conn, 0, "inventory_cycle", &pin)
                .is_ok_and(|cycle| cycle["entries"] == entries));
        }
        let (old, new): (u64, u64) = serde_json::from_str(&data)?;
        if new != through || !(end..new).contains(&old) {
            return Ok(false);
        }
        through = old;
    }
    Ok(false)
}

// An extension keeps earlier epochs assigned. Discount them for scan
// scheduling only when each pair still matches a retired local landing.
pub(super) fn retired_before(db: &State, assigned: &BTreeSet<u64>, n: u64) -> Result<bool> {
    if !db.config.track_tip
        || db.config.first != FIRST
        || n <= FIRST
        || n > db.config.last
        || !assigned.iter().copied().eq(FIRST..=n)
    {
        return Ok(false);
    }
    let Some(cut) = get::<Vec<r2::Observation>>(&db.conn, "inventory")? else {
        return Ok(false);
    };
    Ok(covers_assignments(db, &cut, n)?
        && cut[..(n - FIRST) as usize]
            .iter()
            .all(|row| completed(db, row).is_ok()))
}

fn vacant(db: &State, row: &r2::Observation) -> Result<()> {
    let n = row.pair.epoch;
    let e = db.epoch(n)?;
    ensure!(
        row.pair.classify()?.state == r2::InventoryState::Missing
            && row.status.is_none()
            && e.phase == Phase::Reconcile
            && e.inventory == "missing"
            && e.attempt == 0
            && e.artifacts.is_empty()
            && !e.held
            && !e.imported
            && !e.prior_verified
            && !e.audit
            && e.restart_after <= now()
            && e.archive_bytes == 0
            && e.private_tail.is_none()
            && e.landed.is_none()
            && e.owner.is_none()
            && e.operation.is_none()
            && e.status.is_none()
            && !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
          OR EXISTS(SELECT 1 FROM effects WHERE epoch=?1)
          OR EXISTS(SELECT 1 FROM tickets WHERE epoch=?1)
          OR EXISTS(SELECT 1 FROM storage_artifacts WHERE json_extract(data,'$.epoch')=?1)",
                [n],
                |r| r.get(0)
            )?
            && Intake::load(&db.conn, &db.config)?.active(n)
            && !handoff::queued(db, n)?
            && !r2::status_cleanup_pending(db, n)?,
        "historical successor is not an unclaimed missing epoch"
    );
    landed::compact::retired(db, n)
}

// An ordinary lease renewal changes the bound config digest without
// changing approved_config. Require the actual last approval even in that
// case and allow only an ownership pin with an extended expiry.
fn renewal(approved: &r2::Bound, old: &Config, active: &Release) -> Result<()> {
    let mut cfg: Config = serde_json::from_slice(&approved.read()?)?;
    let mut grant: Release = serde_json::from_slice(&cfg.ownership.read()?)?;
    ensure!(grant.valid_until <= active.valid_until, "shortened lease");
    grant.valid_until = active.valid_until;
    cfg.ownership.clone_from(&old.ownership);
    ensure!(
        serde_json::to_value(grant)? == serde_json::to_value(active)?
            && serde_json::to_value(cfg)? == serde_json::to_value(old)?,
        "current binding differs from the last approval beyond lease renewal"
    );
    Ok(())
}

// Recovering a committed binding can outlive the observation's admission
// window. Require the original cut and local retirement to remain identical.
// Only a newer authenticated inventory permits dispatch.
fn retired_prefix(
    db: &State,
    destination: &r2::Destination,
    n: u64,
) -> Result<(String, String, Value)> {
    let cut = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing paired cut")?;
    ensure!(
        n > FIRST && n <= db.config.last && complete_inventory(db, &cut, destination),
        "incomplete or foreign inventory"
    );
    let (prefix, remaining) = cut.split_at((n - FIRST) as usize);
    vacant(db, &remaining[0])?;
    let mut prior = None;
    for row in prefix {
        prior = Some(completed(db, row)?);
    }
    let (hash, done) = prior.context("missing compact proof")?;
    Ok((sha(serde_json::to_vec(&cut)?), hash, done))
}

fn observe(
    db: &State,
    original: &r2::Bound,
    replacement: &r2::Bound,
    approved_path: &Path,
    producer: Option<&r2::Bound>,
    generation: i64,
) -> Result<Extension> {
    let (old, active) = routes::ticket_config(db, original)?;
    let next: Config = serde_json::from_slice(&replacement.read()?)?;
    let proposed = next.validate(db)?;
    let n = policy(&old, &active, &next, &proposed, producer.is_some())?;
    let v3 = n == FIRST + 2 && producer.is_some();
    let v4 = n == FIRST + 3 && producer.is_some();
    let v5 = (START_V5..=LAST_V5).contains(&n) && producer.is_some();
    let keep = if v5 {
        db.epochs()?
            .iter()
            .any(|e| (FIRST + 1..n).contains(&e.epoch) && e.operation.is_some())
    } else if v4 {
        db.epoch(FIRST + 1)?.operation.is_some() || db.epoch(FIRST + 2)?.operation.is_some()
    } else {
        v3 && next.limits.max_lanes == 2 && db.epoch(FIRST + 1)?.operation.is_some()
    };
    if v5 {
        settled::prefix(db, None, keep, n)?;
    } else if v4 {
        settled::check(db, None, keep)?;
    } else {
        parallel::settled(db, None, keep)?;
    }
    if n > FIRST + 1 && !v3 && !v4 && !v5 {
        successor::check_prior(db)?;
    }
    let c = &db.conn;
    let approved_config = r2::Bound {
        path: approved_path.to_owned(),
        sha256: get(c, "approved_config")?.context("missing approved configuration")?,
    };
    renewal(&approved_config, &old, &active)?;
    let prior_runtime = old.runtime_hash(&active)?;
    let next_runtime = next.runtime_hash(&proposed)?;
    ensure!(
        prior_runtime != next_runtime
            && get::<String>(c, "approved_runtime")?.as_ref() == Some(&prior_runtime)
            && get::<Value>(c, &key(n))?.is_none()
            && get::<Gcloud>(c, "gcloud")?.is_some()
            && get::<u32>(c, "gcloud_failures")?.unwrap_or_default() == 0
            && get::<i64>(c, "gcloud_retry")?.unwrap_or_default() <= now()
            && tip::backfill_available(db, n)?
            && snapshot_ok(db, &next)?
            && proposed.valid_until.saturating_sub(now())
                >= i64::try_from(next.limits.runtime(Phase::Warmup))?.saturating_add(125),
        "missing current runtime approval, inventory, personal login, CAR coverage or lease"
    );
    let (previous_review, retained_replay) = if v5 {
        let (id, peers) = history::review(db, &old, &approved_config, generation, true, n)?;
        (Some(id), peers)
    } else if v4 {
        let (id, peers) = third::review(db, &old, &approved_config, generation, true)?;
        (Some(id), peers)
    } else if v3 {
        (
            Some(parallel::previous(
                db,
                &old,
                &active,
                &approved_config,
                generation,
            )?),
            keep.then(|| retained::pin(db, &old, generation, true))
                .transpose()?,
        )
    } else {
        (None, None)
    };
    let (inventory_sha256, predecessor, done) =
        parallel::prefix(db, &next.destination, n, retained_replay.as_deref())?;
    for &epoch in &old.assigned {
        ensure!(
            old.plan(epoch)? == next.plan(epoch)?,
            "changed earlier plan"
        );
    }
    next.verify_inputs(db)?;
    let previous = old.plan(n - 1)?;
    let (before, prev) = reader(&previous)?;
    let plan = next.plan(n)?;
    let (after, edge) = reader(&plan)?;
    ensure!(
        before == after && prev["provenance_sha256"] != edge["provenance_sha256"],
        "changed reader qualification or reused predecessor provenance"
    );
    if let Some(pin) = producer {
        successor::verify(pin, &previous, &plan, &proposed, &edge)?;
    }
    Ok(Extension {
        producer_qualification: producer.cloned(),
        previous_review,
        retained_replay,
        campaign: db.config.id,
        boot: boot()?,
        generation,
        epoch: n,
        original: original.clone(),
        approved_config,
        replacement: replacement.clone(),
        prior_runtime,
        next_runtime,
        inventory_at: get(c, "inventory_at")?.context("missing inventory timestamp")?,
        inventory_sha256,
        intake_sha256: sha(serde_json::to_vec(&Intake::load(c, &db.config)?)?),
        predecessor,
        seam: match done {
            Some(proof) => seam(&proof, &prev, &edge, n)?,
            None => adjacent(&prev, &edge, n)?,
        },
        plan_sha256: sha(serde_json::to_vec(&plan)?),
        provenance_sha256: edge["provenance_sha256"]
            .as_str()
            .context("missing provenance")?
            .into(),
    })
}

pub fn inspect_backfill_extension(
    db: &State,
    original: &r2::Bound,
    replacement: &r2::Bound,
    approved_path: Option<&Path>,
) -> Result<Extension> {
    inspect_backfill_producer(db, original, replacement, approved_path, None)
}

pub fn inspect_backfill_producer(
    db: &State,
    original: &r2::Bound,
    replacement: &r2::Bound,
    approved_path: Option<&Path>,
    producer: Option<&r2::Bound>,
) -> Result<Extension> {
    observe(
        db,
        original,
        replacement,
        approved_path.unwrap_or(&original.path),
        producer,
        db.generation,
    )
}

// Check the durable chain before deferring a scan or doing concurrent reporting.
// This is not permission to admit an operation or to advance a binding.
pub(super) fn approved_prefix(db: &State, n: u64) -> Result<bool> {
    if !(START_V5..=LAST_V5).contains(&n)
        || get::<Value>(&db.conn, routes::RESTORE_PENDING)?.is_some()
    {
        return Ok(false);
    }
    let (Some(id), Some(config), Some(runtime)) = (
        get::<String>(&db.conn, &key(n))?,
        get::<String>(&db.conn, "approved_config")?,
        get::<String>(&db.conn, "approved_runtime")?,
    ) else {
        return Ok(false);
    };
    let proof = diagnostic::receipt(&db.conn, 0, "backfill_extension", &id)?;
    let doc: Review = serde_json::from_value(proof)?;
    let x = &doc.extension;
    if doc.schema != SCHEMA_V5
        || x.epoch != n
        || x.replacement.sha256 != config
        || x.next_runtime != runtime
    {
        return Ok(false);
    }
    let chain = history::through(db, &x.replacement, db.generation, n)?;
    Ok(chain.last().is_some_and(|a| a.id == id))
}

fn key(n: u64) -> String {
    format!("approved-backfill:{n}")
}

// Keep the authorization outside epoch-local evidence, which is pruned on
// compaction. The existing pending fence blocks even an older follower.
fn commit(db: &State, pin: &r2::Bound, doc: &Review) -> Result<()> {
    let x = &doc.extension;
    db.transaction(|_| {
        ensure!(
            x.generation.checked_add(1) == Some(db.generation),
            "different writer"
        );
        let actual = observe(
            db,
            &x.original,
            &x.replacement,
            &x.approved_config.path,
            x.producer_qualification.as_ref(),
            x.generation,
        )?;
        pin.verify()?;
        doc.check(&actual, now())?;
        record_approval(db, pin, doc)
    })
}

fn record_approval(db: &State, pin: &r2::Bound, doc: &Review) -> Result<()> {
    let c = &db.conn;
    let x = &doc.extension;
    ensure!(
        !c.is_autocommit()
            && get::<Value>(c, &key(x.epoch))?.is_none()
            && get::<Value>(c, routes::RESTORE_PENDING)?.is_none(),
        "pending or already approved extension"
    );
    let receipt = evidence(c, 0, "backfill_extension", doc)?;
    put(c, &key(x.epoch), &receipt)?;
    put(c, "approved_config", &x.replacement.sha256)?;
    put(c, "approved_runtime", &x.next_runtime)?;
    put(c, routes::RESTORE_PENDING, pin)?;
    put(c, &format!("recheck_intake:{}", x.epoch), &x.inventory_at)?;
    event(
        c,
        None,
        "backfill_extension_approved",
        &json!({"epoch":x.epoch,"review":receipt,"pin":pin}),
    )
}

fn committed(db: &State, pin: &r2::Bound, doc: &Review, cfg: &Config) -> Result<()> {
    let keep = doc.extension.retained_replay.is_some();
    if doc.schema == SCHEMA_V5 {
        settled::prefix(db, Some(pin), keep, doc.extension.epoch)?;
    } else if doc.schema == successor::SCHEMA_V4 {
        settled::check(db, Some(pin), keep)?;
    } else {
        parallel::settled(db, Some(pin), keep)?;
    }
    let c = &db.conn;
    let x = &doc.extension;
    let raw = serde_json::to_string(doc)?;
    let receipt = sha(&raw);
    let present = c.query_row::<bool, _, _>(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=0 AND kind='backfill_extension' AND sha=? AND data=?)",
        params![receipt, raw], |r| r.get(0)
    )?;
    ensure!(
        doc.schema_matches()
            && doc.approve_one_epoch
            && x.boot == boot()?
            && x.campaign == db.config.id
            && x.generation < db.generation
            && get::<String>(c, &key(x.epoch))?.as_ref() == Some(&receipt)
            && get::<String>(c, "approved_config")?.as_ref() == Some(&x.replacement.sha256)
            && get::<String>(c, "approved_runtime")?.as_ref() == Some(&x.next_runtime)
            && get::<i64>(c, &format!("recheck_intake:{}", x.epoch))? == Some(x.inventory_at)
            && get::<i64>(c, "inventory_at")? == Some(x.inventory_at)
            && get::<i64>(c, "status_inventory_at")? == Some(x.inventory_at)
            && sha(serde_json::to_vec(&Intake::load(c, &db.config)?)?) == x.intake_sha256
            && present,
        "no matching pending historical extension"
    );
    if doc.schema == successor::SCHEMA_V3 {
        parallel::recover(db, x, cfg)?;
    } else if doc.schema == successor::SCHEMA_V4 {
        third::recover(db, x, cfg)?;
    } else if doc.schema == SCHEMA_V5 {
        history::recover(db, x, cfg)?;
    }
    let (cut, predecessor, _) =
        parallel::prefix(db, &cfg.destination, x.epoch, x.retained_replay.as_deref())?;
    ensure!(
        cut == x.inventory_sha256 && predecessor == x.predecessor,
        "retired prefix changed"
    );
    extension_node(cfg, x.epoch)?;
    if let Some(qualification) = &x.producer_qualification {
        // Reopen all immutable qualification inputs even after a crash. The
        // original admission window need not be current for binding recovery.
        let grant: Release = serde_json::from_slice(&cfg.ownership.read()?)?;
        let plan = cfg.plan(x.epoch)?;
        let (_, edge) = reader(&plan)?;
        successor::verify(qualification, &cfg.plan(x.epoch - 1)?, &plan, &grant, &edge)?;
    }
    // Either side of the atomic rename can survive a crash. Reject a
    // foreign or missing binding before allocating a recovery generation.
    routes::check_bound_config(db, &x.original)
        .or_else(|_| routes::check_bound_config(db, &x.replacement))?;
    pin.verify()
}

pub fn approve_backfill_extension(path: &Path, pin: &r2::Bound, finish_only: bool) -> Result<()> {
    let doc: Review = serde_json::from_slice(&pin.read()?)?;
    let x = &doc.extension;
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another bind in progress")?;
    let cfg: Config = serde_json::from_slice(&x.replacement.read()?)?;
    let mut locks = Vec::new();
    let db = State::open_binding(path, finish_only.then_some(pin), |db| {
        if finish_only {
            committed(db, pin, &doc, &cfg)?;
        } else {
            let actual = inspect_backfill_producer(
                db,
                &x.original,
                &x.replacement,
                Some(&x.approved_config.path),
                x.producer_qualification.as_ref(),
            )?;
            doc.check(&actual, now())?;
        }
        locks = leases(db, &cfg.destination)?;
        if !finish_only && matches!(doc.schema.as_str(), successor::SCHEMA_V4 | SCHEMA_V5) {
            third::remote(db, &cfg, x.epoch)?;
        } else if !finish_only && x.retained_replay.is_some() {
            parallel::remote(db, &cfg)?;
        }
        pin.verify()
    })?;
    if !finish_only {
        commit(&db, pin, &doc)?;
    }
    committed(&db, pin, &doc, &cfg)?;
    routes::finish_restore_binding(&db, &directory, &x.original, &x.replacement)?;
    db.transaction(|c| {
        committed(&db, pin, &doc, &cfg)?;
        routes::check_bound_config(&db, &x.replacement)?;
        c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
        event(c, None, "backfill_extension_bound", &x.replacement.sha256)
    })
}

#[cfg(test)]
mod tests;
