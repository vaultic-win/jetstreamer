//! Reopen the immutable approvals in reverse, then check the current
//! predecessor claims in epoch order. Earlier publications may have advanced.
use super::{LAST_V5 as LAST, START_V5 as START, *};
use parallel::Approval;

fn approvals(db: &State, approved: &r2::Bound, generation: i64, n: u64) -> Result<Vec<Approval>> {
    ensure!((START..=LAST).contains(&n), "unsupported V5 epoch");
    through(db, approved, generation, n - 1)
}

pub(super) fn through(
    db: &State,
    approved: &r2::Bound,
    generation: i64,
    last: u64,
) -> Result<Vec<Approval>> {
    ensure!(
        (third::NEW..=LAST).contains(&last),
        "unsupported historical prefix"
    );
    let mut pin = approved.clone();
    let mut before = generation;
    let mut chain: Vec<Approval> = Vec::new();
    for epoch in (FIRST + 1..=last).rev() {
        let schema = match epoch {
            1001 => successor::SCHEMA,
            1002 => successor::SCHEMA_V3,
            1003 => successor::SCHEMA_V4,
            _ => SCHEMA_V5,
        };
        let prior = parallel::prior_at(db, &pin, before, epoch, schema)?;
        let x = &prior.doc.extension;
        if let Some(later) = chain.last() {
            let y = &later.doc.extension;
            ensure!(
                prior.bound < later.decision
                    && y.previous_review.as_ref() == Some(&prior.id)
                    && x.next_runtime == y.prior_runtime,
                "broken approval chain after E{epoch}"
            );
        }
        before = x.generation;
        pin.clone_from(&x.approved_config);
        chain.push(prior);
    }
    chain.reverse();
    Ok(chain)
}

// Validate the exact ownership and producer in force at this step. Expired
// original leases are evidence only. Each renewal must preserve the release.
fn releases(x: &Extension, issued: &Config) -> Result<(Config, Release)> {
    let n = x.epoch;
    let prior: Config = serde_json::from_slice(&x.original.read()?)?;
    let active: Release = serde_json::from_slice(&prior.ownership.read()?)?;
    let grant: Release = serde_json::from_slice(&issued.ownership.read()?)?;
    renewal(&x.approved_config, &prior, &active)?;
    ensure!(
        active.campaign == x.campaign
            && active.boot == x.boot
            && active.destination == prior.destination
            && policy(&prior, &active, issued, &grant, true)? == n
            && prior.runtime_hash(&active)? == x.prior_runtime
            && issued.runtime_hash(&grant)? == x.next_runtime
            && x.prior_runtime != x.next_runtime,
        "changed E{n} extension policy or runtime"
    );
    Ok((prior, grant))
}

fn transition(x: &Extension, issued: &Config) -> Result<(Config, ReplayPlan, Value)> {
    let n = x.epoch;
    let (prior, grant) = releases(x, issued)?;
    let previous = prior.plan(n - 1)?;
    let plan = issued.plan(n)?;
    let (before, prev) = reader(&previous)?;
    let (after, edge) = reader(&plan)?;
    ensure!(
        previous == issued.plan(n - 1)?
            && sha(serde_json::to_vec(&plan)?) == x.plan_sha256
            && before == after
            && prev["provenance_sha256"] != edge["provenance_sha256"]
            && edge["provenance_sha256"] == x.provenance_sha256
            && adjacent(&prev, &edge, n)? == x.seam,
        "changed E{n} producer plan or boundaries"
    );
    successor::verify(
        x.producer_qualification
            .as_ref()
            .context("missing historical producer qualification")?,
        &previous,
        &plan,
        &grant,
        &edge,
    )?;
    Ok((prior, plan, edge))
}

// Finish reading the historical transcripts before sampling live owners.
fn boundaries(chain: &[Approval], current: &Config) -> Result<Vec<Value>> {
    let origin = current.plan(FIRST)?;
    let mut edges = vec![reader(&origin)?.1];
    for approval in chain {
        let x = &approval.doc.extension;
        let issued: Config = serde_json::from_slice(&x.replacement.read()?)?;
        let (_, plan, edge) = transition(x, &issued)?;
        ensure!(
            current.plan(x.epoch)? == plan
                && (x.epoch != FIRST + 1 || issued.plan(FIRST)? == origin),
            "changed plan after E{} approval",
            x.epoch
        );
        edges.push(edge);
    }
    Ok(edges)
}

fn chronology(
    current: &Approval,
    next: Option<&Approval>,
    generation: i64,
    issuer: i64,
    seq: i64,
) -> Result<()> {
    let x = &current.doc.extension;
    ensure!(
        x.generation < issuer
            && issuer <= generation
            && current.bound < seq
            && next.is_none_or(|later| {
                later.doc.extension.retained_replay.is_some()
                    && issuer <= later.doc.extension.generation
                    && seq < later.decision
            }),
        "E{} replay was not issued under its original approval",
        x.epoch
    );
    Ok(())
}

fn retired(db: &State, row: &r2::Observation, edge: &Value) -> Result<String> {
    let (digest, done) = completed(db, row)?;
    ensure!(
        done["parent"] == landed::compact::edge(edge, "parent")?
            && done["terminal"] == landed::compact::edge(edge, "terminal")?,
        "E{} landing differs from the approved plan",
        row.pair.epoch
    );
    Ok(digest)
}

type Claim = (u64, &'static str, String);

fn commitment(campaign: Uuid, n: u64, prior: &str, claims: &[Claim]) -> Result<Option<String>> {
    if claims.iter().all(|(_, kind, _)| *kind == "retired") {
        return Ok(None);
    }
    Ok(Some(sha(serde_json::to_vec(&(
        "historical-predecessors-v1",
        campaign,
        n,
        prior,
        claims,
    ))?)))
}

// An older review without a replay pin required the entire prefix retired.
// In particular, an active E1001 cannot disappear for E1003 then reappear.
fn anchor(x: &Extension, first: &str, claims: &[Claim]) -> Result<()> {
    let expected = if x.retained_replay.is_some() {
        first
    } else {
        ensure!(
            claims.iter().all(|(_, kind, _)| *kind == "retired"),
            "retained producer missing from E{} approval",
            x.epoch
        );
        claims
            .last()
            .map_or(first, |(_, _, digest)| digest.as_str())
    };
    ensure!(
        x.predecessor == expected,
        "changed E{} predecessor",
        x.epoch
    );
    Ok(())
}

pub(super) fn review(
    db: &State,
    old: &Config,
    approved: &r2::Bound,
    generation: i64,
    live: bool,
    n: u64,
) -> Result<(String, Option<String>)> {
    let chain = approvals(db, approved, generation, n)?;
    let active: Release = serde_json::from_slice(&old.ownership.read()?)?;
    renewal(approved, old, &active)?;
    let cut = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing paired cut")?;
    ensure!(
        db.config.last >= n
            && old.assigned.iter().copied().eq(FIRST..n)
            && complete_inventory(db, &cut, &old.destination),
        "incomplete E{n} predecessor inventory or assignment"
    );
    let edges = boundaries(&chain, old)?;
    let first = retired(db, &cut[0], &edges[0])?;
    let rows = (FIRST + 1..n)
        .map(|epoch| db.epoch(epoch))
        .collect::<Result<Vec<_>>>()?;
    let count = rows.iter().filter(|e| e.operation.is_some()).count();
    ensure!(count <= old.limits.max_lanes, "too many retained producers");
    let mut reservations = third::Reservations::default();
    let mut claims = Vec::with_capacity(rows.len());
    for (i, e) in rows.iter().enumerate() {
        let current = &chain[i];
        let x = &current.doc.extension;
        let epoch = x.epoch;
        anchor(x, &first, &claims)?;
        ensure!(e.epoch == epoch, "changed E{epoch} assignment");
        let row = &cut[i + 1];
        if let Some(id) = e.operation {
            let order = effect(db, id)?;
            let seq = db.conn.query_row(
                "SELECT min(seq) FROM events WHERE epoch=? AND kind='nonresumable_replay'
                 HAVING count(*)=1",
                [epoch],
                |r| r.get(0),
            )?;
            chronology(current, chain.get(i + 1), generation, order.generation, seq)?;
            reservations.add(e, &order)?;
            ensure!(
                row.pair.classify()?.state == r2::InventoryState::Missing,
                "E{epoch} already present"
            );
            let pin = retained::peer(
                db,
                old,
                generation,
                live,
                epoch,
                order.generation,
                count as u64,
            )?;
            claims.push((epoch, "replay", pin));
        } else {
            claims.push((epoch, "retired", retired(db, row, &edges[i + 1])?));
        }
    }
    let prior = chain.last().context("empty historical chain")?.id.clone();
    let peers = commitment(db.config.id, n, &prior, &claims)?;
    Ok((prior, peers))
}

// On recovery even the last retained replay must precede a durable approval.
// The writer cannot issue a replay or complete another binding while pending.
fn pending(db: &State, n: u64) -> Result<()> {
    let id = get::<String>(&db.conn, &key(n))?.context("missing V5 approval")?;
    let (seq, raw): (i64, String) = db.conn.query_row(
        "SELECT min(seq),min(data) FROM events WHERE epoch IS NULL
         AND kind='backfill_extension_approved' AND json_extract(data,'$.epoch')=?
         HAVING count(*)=1",
        [n],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let event: Value = serde_json::from_str(&raw)?;
    ensure!(
        event["epoch"] == n
            && event["review"] == id
            && !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM events WHERE seq>? AND
             kind IN ('backfill_extension_bound','nonresumable_replay'))",
                [seq],
                |r| r.get(0)
            )?,
        "changed E{n} approval or replay chronology"
    );
    Ok(())
}

pub(super) fn recover(db: &State, x: &Extension, cfg: &Config) -> Result<()> {
    ensure!((START..=LAST).contains(&x.epoch), "unsupported V5 recovery");
    pending(db, x.epoch)?;
    let issued: Config = serde_json::from_slice(&x.replacement.read()?)?;
    ensure!(
        serde_json::to_value(&issued)? == serde_json::to_value(cfg)?,
        "changed V5 replacement"
    );
    let (old, _, _) = transition(x, &issued)?;
    let (prior, peers) = review(db, &old, &x.approved_config, x.generation, false, x.epoch)?;
    ensure!(
        x.previous_review.as_ref() == Some(&prior) && x.retained_replay == peers,
        "changed V5 predecessor handback"
    );
    Ok(())
}

#[cfg(test)]
mod tests;
