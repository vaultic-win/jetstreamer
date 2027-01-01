//! E1003 may overlap the two independently issued historical replays.
//! Prior reviews prove authorization. Only a retired landing proves delivery.
use super::*;

const ONE: u64 = FIRST + 1;
const TWO: u64 = ONE + 1;
pub(super) const NEW: u64 = TWO + 1;

#[derive(Default)]
pub(super) struct Reservations {
    ids: BTreeSet<Uuid>,
    pids: BTreeSet<u32>,
    invocations: BTreeSet<String>,
    cpus: BTreeSet<usize>,
}

impl Reservations {
    pub(super) fn add(&mut self, e: &Epoch, o: &Order) -> Result<()> {
        let owner = e.owner.as_ref().context("missing producer")?;
        ensure!(
            e.operation == Some(o.id)
                && self.ids.insert(o.id)
                && e.artifacts.iter().all(|a| self.ids.insert(*a))
                && self.pids.insert(owner.pid)
                && self.invocations.insert(owner.iid.clone())
                && o.cpus.iter().all(|c| self.cpus.insert(*c)),
            "overlapping replay identities, storage or CPUs"
        );
        Ok(())
    }
}

// A retained E1001 reservation must have existed before E1002 was reviewed.
// The original E1002 launch must follow both approvals. The order, replay
// event, storage and latest publication are authenticated in retained::peer.
fn chronology(
    n: u64,
    issuer: i64,
    seq: i64,
    v2: &parallel::Approval,
    v3: &parallel::Approval,
) -> Result<()> {
    let x = &v3.doc.extension;
    let valid = match n {
        ONE => {
            x.retained_replay.is_some()
                && v2.doc.extension.generation < issuer
                && issuer <= x.generation
                && v2.bound < seq
                && seq < v3.decision
        }
        TWO => x.generation < issuer && v3.bound < seq,
        _ => false,
    };
    ensure!(valid, "E{n} was not issued under its original release");
    Ok(())
}

fn inventory(
    db: &State,
    destination: &r2::Destination,
    target: u64,
) -> Result<Vec<r2::Observation>> {
    let cut = get::<Vec<r2::Observation>>(&db.conn, "inventory")?.context("missing paired cut")?;
    ensure!(
        (NEW..=LAST_V5).contains(&target)
            && db.config.last >= target
            && complete_inventory(db, &cut, destination),
        "incomplete E{target} inventory"
    );
    Ok(cut)
}

pub(super) fn review(
    db: &State,
    old: &Config,
    approved: &r2::Bound,
    generation: i64,
    live: bool,
) -> Result<(String, Option<String>)> {
    let v3 = parallel::prior_at(db, approved, generation, TWO, successor::SCHEMA_V3)?;
    let x = &v3.doc.extension;
    // Reopen the *approved* release even if the current lease was renewed.
    let issued: Config = serde_json::from_slice(&approved.read()?)?;
    let earlier = parallel::lineage(db, x, &issued)?;
    let grant: Release = serde_json::from_slice(&issued.ownership.read()?)?;
    let prior = issued.plan(TWO)?;
    let (_, edge) = reader(&prior)?;
    successor::verify(
        x.producer_qualification
            .as_ref()
            .context("missing E1002 qualification")?,
        &earlier.plan(ONE)?,
        &prior,
        &grant,
        &edge,
    )?;
    let v2 = parallel::prior_at(db, &x.approved_config, x.generation, ONE, successor::SCHEMA)?;
    ensure!(
        v2.bound < v3.decision && x.previous_review.as_ref() == Some(&v2.id),
        "historical review order changed"
    );
    let cut = inventory(db, &old.destination, NEW)?;
    let anchor = if x.retained_replay.is_some() { 0 } else { 1 };
    ensure!(
        completed(db, &cut[anchor])?.0 == x.predecessor,
        "changed V3 predecessor"
    );
    let rows = [db.epoch(ONE)?, db.epoch(TWO)?];
    let active = rows.iter().filter(|e| e.operation.is_some()).count() as u64;
    let mut reservations = Reservations::default();
    let mut claims = Vec::new();
    for e in rows {
        let n = e.epoch;
        let row = &cut[(n - FIRST) as usize];
        if let Some(id) = e.operation {
            let o = effect(db, id)?;
            let seq = db.conn.query_row(
                "SELECT seq FROM events WHERE epoch=? AND kind='nonresumable_replay'",
                [n],
                |r| r.get(0),
            )?;
            chronology(n, o.generation, seq, &v2, &v3)?;
            reservations.add(&e, &o)?;
            ensure!(
                row.pair.classify()?.state == r2::InventoryState::Missing,
                "E{n} already present"
            );
            let pin = retained::peer(db, old, generation, live, n, o.generation, active)?;
            claims.push((n, "replay", pin));
        } else {
            let (digest, done) = completed(db, row)?;
            let (_, edge) = reader(&old.plan(n)?)?;
            ensure!(
                done["parent"] == landed::compact::edge(&edge, "parent")?
                    && done["terminal"] == landed::compact::edge(&edge, "terminal")?,
                "E{n} landing differs from reviewed boundaries"
            );
            claims.push((n, "retired", digest));
        }
    }
    let pin = if active == 0 {
        None
    } else {
        Some(sha(serde_json::to_vec(&(
            "e1003-predecessors-v1",
            db.config.id,
            &v3.id,
            claims,
        ))?))
    };
    Ok((v3.id, pin))
}

pub(super) fn prefix(
    db: &State,
    destination: &r2::Destination,
    pin: &str,
    target: u64,
) -> Result<(String, String, Option<Value>)> {
    let cut = inventory(db, destination, target)?;
    let index = (target - FIRST) as usize;
    vacant(db, &cut[index])?;
    let (anchor, _) = completed(db, &cut[0])?;
    let mut retained = false;
    let mut terminal = None;
    for row in &cut[1..index] {
        if db.epoch(row.pair.epoch)?.operation.is_some() {
            ensure!(
                row.pair.classify()?.state == r2::InventoryState::Missing,
                "retained pair changed"
            );
            retained = true;
        } else {
            let (_, done) = completed(db, row)?;
            if row.pair.epoch == target - 1 {
                terminal = Some(done);
            }
        }
    }
    ensure!(
        retained && repair::digest(pin, 64),
        "missing retained replay"
    );
    Ok((sha(serde_json::to_vec(&cut)?), anchor, terminal))
}

fn current(
    target: u64,
    row: &r2::Observation,
    latest: Option<&r2::Object>,
    seen: &r2::Observation,
) -> Result<()> {
    if let Some(owned) = latest {
        ensure!(
            (ONE..target).contains(&row.pair.epoch)
                && seen.destination == row.destination
                && seen.pair == row.pair
                && seen.pair.classify()?.state == r2::InventoryState::Missing
                && seen.status.as_ref() == Some(owned),
            "retained publication changed"
        );
    } else {
        ensure!(
            row == seen && seen.status.is_none(),
            "published predecessor or vacancy changed"
        );
    }
    Ok(())
}

// Called under the campaign leases. Reading the pairing and the current
// owned STATUS never claims an object or permits a conditional overwrite.
pub(super) fn remote(db: &State, cfg: &Config, target: u64) -> Result<()> {
    let cut = inventory(db, &cfg.destination, target)?;
    let client = r2::LiveR2::from_env(&cfg.destination)?;
    for row in &cut[..=(target - FIRST) as usize] {
        let n = row.pair.epoch;
        let e = db.epoch(n)?;
        let latest = if e.operation.is_some() {
            let status = e.status.context("missing publication")?;
            let owned: r2::OwnedStatus = serde_json::from_value(status["owned"].clone())?;
            owned.validated()?;
            Some(owned.object)
        } else {
            None
        };
        current(target, row, latest.as_ref(), &client.inspect(n)?)?;
    }
    Ok(())
}

pub(super) fn recover(db: &State, x: &Extension, cfg: &Config) -> Result<()> {
    let old: Config = serde_json::from_slice(&x.original.read()?)?;
    let active: Release = serde_json::from_slice(&old.ownership.read()?)?;
    let proposed: Release = serde_json::from_slice(&cfg.ownership.read()?)?;
    renewal(&x.approved_config, &old, &active)?;
    let (prior, peers) = review(db, &old, &x.approved_config, x.generation, false)?;
    let plan = cfg.plan(NEW)?;
    let (a, prev) = reader(&old.plan(TWO)?)?;
    let (b, edge) = reader(&plan)?;
    ensure!(
        policy(&old, &active, cfg, &proposed, true)? == NEW
            && old.runtime_hash(&active)? == x.prior_runtime
            && cfg.runtime_hash(&proposed)? == x.next_runtime
            && x.previous_review.as_ref() == Some(&prior)
            && x.retained_replay == peers
            && a == b
            && x.seam == adjacent(&prev, &edge, NEW)?
            && sha(serde_json::to_vec(&plan)?) == x.plan_sha256
            && edge["provenance_sha256"] == x.provenance_sha256,
        "different E1003 handback"
    );
    Ok(())
}

#[cfg(test)]
mod tests;
