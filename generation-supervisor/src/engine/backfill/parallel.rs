//! The second historical slot requires a fresh review of E1001's original
//! approval. A retained producer proves ownership, never delivery.
use super::*;

const PRIOR: u64 = FIRST + 1;
const NEW: u64 = PRIOR + 1;

pub(super) fn budget(allowed: &mut Config, next: &Config, n: u64) -> Result<()> {
    if n == NEW && next.limits.max_lanes == 1 {
        return Ok(());
    }
    let l = &mut allowed.limits;
    let lane = l.system_scope.as_ref().context("missing original scope")?;
    let count = match n {
        NEW if l.max_lanes == 1 && l.system_scope_budget.is_none() => 2,
        third::NEW
            if l.max_lanes == 2 && l.system_scope_budget.as_ref() == Some(&lane.aggregate(2)?) =>
        {
            3
        }
        START_V5..=LAST_V5 => {
            let before = l.max_lanes;
            let after = next.limits.max_lanes;
            ensure!(
                (3..=MAX_PEERS).contains(&before)
                    && (before..=before + 1).contains(&after)
                    && after <= MAX_PEERS
                    && (before as u64) < n - FIRST
                    && l.system_scope_budget.as_ref() == Some(&lane.aggregate(before as u32)?),
                "expected an unchanged historical budget or exactly one new allowance"
            );
            after as u32
        }
        _ => bail!("changed previous historical scope budget"),
    };
    let total = lane.aggregate(count)?;
    ensure!(
        next.limits.max_lanes == count as usize
            && next.limits.system_scope_budget.as_ref() == Some(&total),
        "expected exactly {count} original scope allowances"
    );
    l.max_lanes = count as usize;
    l.system_scope_budget = Some(total);
    Ok(())
}

pub(super) fn settled(db: &State, pending: Option<&r2::Bound>, keep: bool) -> Result<()> {
    if keep {
        let op = db
            .epoch(PRIOR)?
            .operation
            .context("missing retained operation")?;
        stopped_except(db, Some(op))?;
        ensure!(
            db.conn.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=1001 AND id=? AND kind='warmup' AND result IS NULL)",
                [op.to_string()], |r| r.get(0)
            )?,
            "missing active E1001 replay"
        );
        diagnostic::follow::with_predecessor(db, pending, op)
    } else {
        stopped(db)?;
        diagnostic::follow::settled_with_binding(db, pending)
    }
}

pub(super) fn prior_review(
    db: &State,
    approved: &r2::Bound,
    generation: i64,
) -> Result<(String, Review)> {
    let prior = prior_at(db, approved, generation, PRIOR, successor::SCHEMA)?;
    Ok((prior.id, prior.doc))
}

pub(super) struct Approval {
    pub(super) id: String,
    pub(super) doc: Review,
    pub(super) decision: i64,
    pub(super) bound: i64,
}

pub(super) fn prior_at(
    db: &State,
    approved: &r2::Bound,
    generation: i64,
    n: u64,
    schema: &str,
) -> Result<Approval> {
    let c = &db.conn;
    let (id, raw, count): (String, String, u64) = c.query_row(
        "SELECT sha,data,count(*) OVER() FROM evidence WHERE epoch=0 AND kind='backfill_extension'
         AND json_extract(data,'$.extension.epoch')=?",
        [n],
        |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
    )?;
    let doc: Review = serde_json::from_str(&raw)?;
    let p = &doc.extension;
    ensure!(
        count == 1
            && get::<String>(c, &key(n))?.as_ref() == Some(&id)
            && sha(&raw) == id
            && serde_json::to_string(&doc)? == raw
            && doc.schema == schema
            && p.epoch == n
            && doc.schema_matches()
            && doc.approve_one_epoch
            && p.campaign == db.config.id
            && p.boot == boot()?
            && p.generation > 0
            && p.generation < generation
            && &p.replacement == approved,
        "missing or changed E{n} producer approval"
    );
    doc.check(p, doc.issued_at)?;
    let mut stmt = c.prepare(
        "SELECT seq,kind,data FROM events WHERE epoch IS NULL AND
         ((kind='backfill_extension_approved' AND json_extract(data,'$.epoch')=?)
          OR (kind='backfill_extension_bound' AND data=?)) ORDER BY seq",
    )?;
    let mut rows = stmt.query(params![n, serde_json::to_string(&approved.sha256)?])?;
    let request = rows
        .next()?
        .with_context(|| format!("missing E{n} authorization"))?;
    let decision = request.get::<_, i64>(0)?;
    let kind: String = request.get(1)?;
    let event: Value = serde_json::from_str(&request.get::<_, String>(2)?)?;
    ensure!(
        kind == "backfill_extension_approved" && event["review"] == id && event["epoch"] == n,
        "E{n} approval event differs"
    );
    let binding = rows.next()?.context("missing binding")?;
    let bound = binding.get::<_, i64>(0)?;
    ensure!(
        decision > 0
            && decision < bound
            && binding.get::<_, String>(1)? == "backfill_extension_bound"
            && rows.next()?.is_none(),
        "E{n} approval was not bound exactly once"
    );
    Ok(Approval {
        id,
        doc,
        decision,
        bound,
    })
}

pub(super) fn previous(
    db: &State,
    old: &Config,
    active: &Release,
    approved: &r2::Bound,
    generation: i64,
) -> Result<String> {
    let (id, doc) = prior_review(db, approved, generation)?;
    let x = &doc.extension;
    let original = old.plan(FIRST)?;
    let previous = old.plan(PRIOR)?;
    let (a, origin) = reader(&original)?;
    let (b, edge) = reader(&previous)?;
    let cut = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing paired cut")?;
    ensure!(
        complete_inventory(db, &cut, &old.destination),
        "incomplete V3 inventory"
    );
    let (digest, done) = completed(db, cut.first().context("missing compact E1000")?)?;
    ensure!(
        a == b
            && digest == x.predecessor
            && seam(&done, &origin, &edge, PRIOR)? == x.seam
            && old.runtime_hash(active)? == x.next_runtime
            && sha(serde_json::to_vec(&previous)?) == x.plan_sha256
            && edge["provenance_sha256"] == x.provenance_sha256,
        "changed E1001 predecessor or plan"
    );
    successor::verify(
        x.producer_qualification
            .as_ref()
            .context("missing E1001 producer")?,
        &original,
        &previous,
        active,
        &edge,
    )?;
    Ok(id)
}

pub(super) fn prefix(
    db: &State,
    destination: &r2::Destination,
    n: u64,
    retained: Option<&str>,
) -> Result<(String, String, Option<Value>)> {
    let Some(pin) = retained else {
        let (cut, digest, done) = retired_prefix(db, destination, n)?;
        return Ok((cut, digest, Some(done)));
    };
    if (third::NEW..=LAST_V5).contains(&n) {
        return third::prefix(db, destination, pin, n);
    }
    let cut = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing paired cut")?;
    ensure!(
        n == NEW
            && db.config.last >= n
            && complete_inventory(db, &cut, destination)
            && repair::digest(pin, 64)
            && cut[1].pair.classify()?.state == r2::InventoryState::Missing,
        "unexpected retained predecessor inventory"
    );
    vacant(db, &cut[2])?;
    // Anchor the prefix at its last real compact landing. The replay pin
    // separately covers the still-active neighbor, including its latest STATUS.
    let (digest, _) = completed(db, &cut[0])?;
    Ok((sha(serde_json::to_vec(&cut)?), digest, None))
}

// Run after taking the campaign leases, before committing any authorization.
// The paired cut can predate the active producer's latest authenticated write.
pub(super) fn remote(db: &State, cfg: &Config) -> Result<()> {
    let cut = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing paired cut")?;
    ensure!(
        db.config.last >= NEW && complete_inventory(db, &cut, &cfg.destination),
        "incomplete cut"
    );
    let prior = db.epoch(PRIOR)?.status.context("missing E1001 status")?;
    let owned: r2::OwnedStatus = serde_json::from_value(prior["owned"].clone())?;
    owned.validated()?;
    let client = r2::LiveR2::from_env(&cfg.destination)?;
    let previous = client.inspect(PRIOR)?;
    let next = client.inspect(NEW)?;
    same_publication(&cut[1], &cut[2], owned.object, &previous, &next)
}

pub(super) fn same_publication(
    earlier: &r2::Observation,
    vacant: &r2::Observation,
    owned: r2::Object,
    previous: &r2::Observation,
    next: &r2::Observation,
) -> Result<()> {
    ensure!(
        previous.destination == earlier.destination
            && next.destination == earlier.destination
            && previous.pair.epoch == PRIOR
            && previous.pair == earlier.pair
            && previous.pair.classify()?.state == r2::InventoryState::Missing
            && previous.status.as_ref() == Some(&owned)
            && next.pair.epoch == NEW
            && next == vacant
            && next.status.is_none()
            && next.pair.classify()?.state == r2::InventoryState::Missing,
        "E1001 publication or E1002 vacancy changed"
    );
    Ok(())
}

// Binding recovery reopens the approval and exact frozen controller state.
// The same guardian may have advanced or exited since the commit.
pub(super) fn recover(db: &State, x: &Extension, cfg: &Config) -> Result<()> {
    let old = lineage(db, x, cfg)?;
    if let Some(pin) = &x.retained_replay {
        ensure!(
            cfg.limits.max_lanes == 2 && &retained::pin(db, &old, x.generation, false)? == pin,
            "changed retained E1001 execution"
        );
    }
    Ok(())
}

// The old STATUS can advance after adoption. Reopen the immutable review,
// plans and qualifications separately from the stopped producer observation.
pub(super) fn lineage(db: &State, x: &Extension, cfg: &Config) -> Result<Config> {
    let old: Config = serde_json::from_slice(&x.original.read()?)?;
    let active: Release = serde_json::from_slice(&old.ownership.read()?)?;
    let proposed: Release = serde_json::from_slice(&cfg.ownership.read()?)?;
    renewal(&x.approved_config, &old, &active)?;
    ensure!(
        policy(&old, &active, cfg, &proposed, true)? == NEW
            && old.runtime_hash(&active)? == x.prior_runtime
            && cfg.runtime_hash(&proposed)? == x.next_runtime
            && Some(previous(
                db,
                &old,
                &active,
                &x.approved_config,
                x.generation
            )?) == x.previous_review,
        "different V3 handback"
    );
    let plan = cfg.plan(NEW)?;
    let (a, prev) = reader(&old.plan(PRIOR)?)?;
    let (b, edge) = reader(&plan)?;
    ensure!(
        a == b
            && x.seam == adjacent(&prev, &edge, NEW)?
            && sha(serde_json::to_vec(&plan)?) == x.plan_sha256
            && edge["provenance_sha256"] == x.provenance_sha256,
        "changed V3 producer plan"
    );
    Ok(old)
}
