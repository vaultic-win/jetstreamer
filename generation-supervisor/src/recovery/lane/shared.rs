//! Only the controller sees the ballots. A lane cannot recruit other agents,
//! inherit a retry grant, or delay another lane waiting for its own review.
use super::*;
use consensus::{Agreement, Family, Vote};
use uuid::Uuid;
pub(super) mod panel;
mod recipient;
pub(crate) use recipient::landed_recipient;
pub(super) mod retained;
pub(crate) use retained::retain_build;

const BALLOT: &str = "lane_patch_vote";

#[derive(Serialize, Deserialize)]
pub(super) struct Ballot {
    receipt: String,
    thread: Uuid,
}

pub(super) fn available(db: &State, n: u64, id: &str) -> Result<bool> {
    let c = &db.conn;
    if let Some(cut) = get::<i64>(c, &format!("recheck_intake:{n}"))?
        && get::<i64>(c, "status_inventory_at")?.unwrap_or_default() <= cut
    {
        return Ok(false);
    }
    Ok(Intake::load(c, &db.config)?.includes(n)
        && repair::diagnostic_queue_idle(c, id)?
        && repair::pending_retry(c, n)?.is_none())
}

// The program and error have to match. Neither proximity, repeated text,
// the worker version alone, nor two clean diagnostic exits are a match.
fn family(n: u64, incident: &V, replay: &V) -> Option<String> {
    let runtime = crate::replay::runtime(n).ok()?;
    let parent = incident["parent_sha256"].as_str()?;
    let site = &replay["finalized_position"];
    let mismatch = &replay["diagnostic"]["execution_mismatch"];
    let program = site["top_level_program"].as_str()?;
    let error = &mismatch["actual"]["Error"]["InstructionError"];
    if !repair::digest(parent, 64)
        || !goal::source_allowed(incident)
        || incident["epoch"] != n
        || replay["epoch"] != n
        || replay["production"] != false
        || replay["state"] != "failed"
        || replay["original"] != incident["operation"]
        || replay["attempt"] != incident["attempt"]
        || site["signature_matched"] != true
        || error["error"].is_null()
        || mismatch["expected"].is_null()
        || site["instruction"].as_u64()? != error["instruction_index"].as_u64()?
        || bs58::decode(program).into_vec().ok()?.len() != 32
    {
        return None;
    }
    let expected = if mismatch["expected"] == "Success" {
        json!("Success")
    } else {
        let expected = &mismatch["expected"]["Error"]["InstructionError"];
        if expected["instruction_index"] != site["instruction"] || expected["error"].is_null() {
            return None;
        }
        expected["error"].clone()
    };
    Some(sha(serde_json::to_vec(&(
        runtime,
        parent,
        program,
        expected,
        &error["error"],
    ))
    .ok()?))
}

fn evidence_key(db: &State, n: u64, id: &str, incident: &V, replay: &V) -> Option<Family> {
    if replay["state"] != "completed" {
        return family(n, incident, replay).map(Family::Signed);
    }
    if !goal::source_allowed(incident) || crate::replay::runtime(n).ok()? != "solana-v1.8.11" {
        return None;
    }
    let retired_history =
        engine::diagnostic::retired_comparison(db, n, id, incident, replay).ok()?;
    Some(Family::Individual { retired_history })
}

fn vote(
    n: u64,
    id: &str,
    review: &Review,
    thread: Uuid,
    context: &str,
    incident: &V,
    basis: Option<Family>,
) -> Option<Vote> {
    Some(Vote {
        epoch: n,
        thread,
        ticket: sha(id),
        context: context.to_owned(),
        failure: incident["failure_sha256"].as_str()?.into(),
        worker: incident["worker_sha256"].as_str()?.into(),
        candidate: review.shared_key(n)?,
        family: basis?,
    })
}

fn fields(v: &Vote) -> V {
    json!({"epoch":v.epoch,"thread":v.thread,"ticket":v.ticket,"context":v.context,
           "failure":v.failure,"worker":v.worker,"candidate":v.candidate,"family":v.family})
}

pub(super) fn cast(
    db: &State,
    n: u64,
    id: &str,
    review: &Review,
    answer: &Reply,
    context: &str,
    request: &V,
) -> Result<Option<Ballot>> {
    let Some(v) = vote(
        n,
        id,
        review,
        answer.thread,
        context,
        &request["incident"],
        evidence_key(
            db,
            n,
            id,
            &request["incident"],
            &request["diagnostic_replay"],
        ),
    ) else {
        return Ok(None);
    };
    let receipt = evidence(&db.conn, n, BALLOT, &fields(&v))?;
    event(&db.conn, Some(n), BALLOT, &receipt)?;
    Ok(Some(Ballot {
        receipt,
        thread: v.thread,
    }))
}

pub(super) fn checked(db: &State, n: u64, id: &str, s: &Session) -> Result<Option<Vote>> {
    verify_vote(db, n, id, s, Purpose::Current)
}

enum Purpose {
    Current,
    // A running check or comparison still has a ballot. Its vote can
    // prevent agreement, but cannot authorize a build or an adoption.
    InFlight,
    Resume,
    PendingWrite,
}

// Range enrollment is additive. A second worker edit for an enrolled
// epoch could advance the branch to a build the controller cannot adopt.
// Leave completed reviews and outstanding write receipts intact.
pub(super) fn enrollment_block(
    cfg: &engine::Config,
    n: u64,
    review: &Review,
) -> Result<Option<&'static str>> {
    if !cfg.replay.worker_repairs.contains_key(&n)
        || !review.repairs_worker()
        || matches!(review.state["status"].as_str(), Some("merged" | "rejected"))
        || !review.state["number"].is_null()
        || !review.state["head"].is_null()
    {
        return Ok(None);
    }
    let release: engine::Release = serde_json::from_slice(&cfg.ownership.read()?)?;
    // Expiry removes build authority. It cannot reopen an enrolled epoch
    // for a second merge. Check list membership even after expiry.
    Ok(release
        .worker_policy
        .is_some_and(|p| p.selected(n))
        .then_some("Worker already enrolled. A second fix needs a new release."))
}

// A transient failure is not an extra vote or an enrollment. Reconstruct
// eligibility for the original check, including after a controller restart.
pub(super) fn check_assignment(
    db: &State,
    cfg: &engine::Config,
    n: u64,
    id: &str,
    s: &Session,
) -> Result<bool> {
    Ok(!cfg.replay.worker_repairs.contains_key(&n)
        && verify_vote(db, n, id, s, Purpose::Resume)?.is_some())
}

fn verify_vote(
    db: &State,
    n: u64,
    id: &str,
    s: &Session,
    purpose: Purpose,
) -> Result<Option<Vote>> {
    let (Some(ballot), Some(review), Some(context)) = (&s.vote, &s.review, &s.merge_context) else {
        return Ok(None);
    };
    let status = review.state["status"].as_str();
    let resuming = matches!(purpose, Purpose::Resume);
    let pending = matches!(purpose, Purpose::PendingWrite)
        && matches!(status, Some("unavailable" | "awaiting_access" | "timeout"))
        && review.within_budget()
        && review.commit_pin().is_some();
    if matches!(purpose, Purpose::PendingWrite) && !pending {
        return Ok(None);
    }
    let valid_generation = match purpose {
        Purpose::InFlight => s.generation == Some(db.generation),
        Purpose::Resume => s.generation.is_none_or(|g| g < db.generation),
        Purpose::Current | Purpose::PendingWrite => s.generation.is_none(),
    };
    let transient = (resuming || matches!(purpose, Purpose::InFlight))
        && matches!(
            status,
            Some(
                "awaiting_access"
                    | "unavailable"
                    | "contended"
                    | "waiting_inventory"
                    | "waiting_release"
            )
        );
    if !valid_generation
        || s.status == INTERVENTION
        || !available(db, n, id)?
        || !(pending || transient || matches!(status, Some("planned" | "tested" | "merged")))
    {
        return Ok(None);
    }
    let e = db.epoch(n)?;
    if e.held
        || e.imported
        || e.phase != Phase::Repair
        || !idle(&e, None)
        || away(db, &e)?.is_some()
    {
        return Ok(None);
    }
    let Some(incident) = repair::lane_incident(db, n, id)? else {
        return Ok(None);
    };
    let Some(replay) = diagnostic(db, n, id)? else {
        return Ok(None);
    };
    if &merge_context(id, &incident, Some(&replay))? != context {
        return Ok(None);
    }
    let retry;
    let candidate = if transient {
        retry = review.original_check();
        &retry
    } else {
        review
    };
    let Some(v) = vote(
        n,
        id,
        candidate,
        ballot.thread,
        context,
        &incident,
        evidence_key(db, n, id, &incident, &replay),
    ) else {
        return Ok(None);
    };
    let raw = serde_json::to_string(&fields(&v))?;
    ensure!(
        sha(&raw) == ballot.receipt
            && db.conn.query_row::<bool, _, _>(
                "SELECT count(*)=1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?",
                params![n, BALLOT, ballot.receipt, raw],
                |r| r.get(0)
            )?,
        "changed independent patch vote"
    );
    Ok(Some(v))
}

fn family_vote(db: &State, n: u64, id: &str, s: &Session) -> Result<Option<Vote>> {
    if s.generation.is_some() {
        verify_vote(db, n, id, s, Purpose::InFlight)
    } else {
        checked(db, n, id, s)
    }
}

#[derive(Default)]
struct Ballots {
    votes: Vec<Vote>,
    reviews: BTreeMap<u64, Review>,
    in_flight: Vec<Vote>,
    withdrawn: Vec<Vote>,
}

impl Ballots {
    // Use the same veto for scheduling, merge reuse and enrollment, including
    // when the builder has already landed and only its retained proof remains.
    fn sharing(&self, n: u64) -> Option<&[Vote]> {
        let own = self.votes.iter().find(|v| v.epoch == n)?;
        if self
            .withdrawn
            .iter()
            .any(|v| v.worker == own.worker && v.family == own.family)
        {
            return None;
        }
        if self.in_flight.iter().any(|v| {
            v.worker == own.worker && v.family == own.family && v.candidate != own.candidate
        }) {
            return None;
        }
        Some(&self.votes)
    }

    fn agreement(&self, n: u64) -> Option<Agreement> {
        consensus::agree(self.sharing(n)?, n)
    }
}

// Read a single SQLite snapshot. The original push is always performed by
// its own review. Other lanes can adopt only the exact tested merge. They
// must still prove that their own qualified release includes it.
fn ballots(db: &State, cfg: &engine::Config, peers: &[(u64, String)]) -> Result<Ballots> {
    let mut group = Ballots::default();
    let mut seen = BTreeSet::new();
    for (m, id) in peers {
        if cfg.assigned.contains(m)
            && let Some(s) = get::<Session>(&db.conn, &key(id))?
            && let Some(v) = family_vote(db, *m, id, &s)?
            && let Some(review) = s.review
        {
            ensure!(seen.insert(*m), "ambiguous epoch votes");
            if s.worker_dissent {
                group.withdrawn.push(v);
            } else if s.generation.is_some() {
                group.in_flight.push(v);
            } else {
                group.reviews.insert(*m, review);
                group.votes.push(v);
            }
        }
    }
    Ok(group)
}

// A tested write is reconciled by its owner. The wait is bounded by the
// original test budget and ends on any rejection, dissent, or stale ballot.
fn wait_for_write<'a>(
    n: u64,
    agreement: &'a Agreement,
    reviews: &BTreeMap<u64, Review>,
) -> Option<&'a u64> {
    agreement.members.iter().find(|&&m| {
        m != n && reviews[&m].state["status"] == "tested" && reviews[&m].within_budget()
    })
}

// A successful push can lose its confirming fetch. Starting a second check
// would spend a peer's eligibility to adopt the result. Reconstruct only a
// bounded wait here. These votes never enter a merge, panel or release.
fn reconciling(
    db: &State,
    cfg: &engine::Config,
    peers: &[(u64, String)],
    n: u64,
    current: &[Vote],
) -> Result<Option<u64>> {
    let mut pending = Vec::new();
    for (m, id) in peers {
        if *m != n
            && cfg.assigned.contains(m)
            && !cfg.replay.worker_repairs.contains_key(m)
            && let Some(s) = get::<Session>(&db.conn, &key(id))?
            && let Some(v) = verify_vote(db, *m, id, &s, Purpose::PendingWrite)?
        {
            pending.push(v);
        }
    }
    if pending.is_empty() {
        return Ok(None);
    }
    let count = pending.len();
    pending.extend_from_slice(current);
    Ok(consensus::agree(&pending, n).and_then(|a| {
        pending[..count]
            .iter()
            .find(|v| a.members.contains(&v.epoch))
            .map(|v| v.epoch)
    }))
}

fn adopt(
    c: &Connection,
    n: u64,
    id: &str,
    s: &mut Session,
    matched: retained::Match,
) -> Result<bool> {
    let retained::Match {
        review,
        agreement,
        source,
        build,
    } = matched;
    let proof = json!({"review":sha(serde_json::to_vec(&review)?),"build":build,
        "agreement":agreement.digest,"members":agreement.members,
        "source_epoch":source,"epoch":n,"merge":review.state["merge"],
        "candidate":review.state["candidate_sha256"],"tests":review.state["receipt"]});
    let hash = evidence(c, n, "lane_shared_merge", &proof)?;
    s.review = Some(review);
    s.next("merged, awaiting release");
    s.activity = Some("Shared fix passed independent checks".into());
    s.due = now();
    put(c, &key(id), s)?;
    event(c, Some(n), "lane_shared_merge", &hash)?;
    Ok(true)
}

// If matching votes arrive together, run the first authorized builder
// before an unlisted proposer can merge the same edit without a build.
// Swap only two ready members of a unanimous family. All other positions
// and every launch check remain unchanged.
pub(super) fn prefer_builder(
    db: &State,
    cfg: &engine::Config,
    policy: &engine::WorkerPolicy,
    ready: &BTreeSet<u64>,
    open: &mut [(u64, String)],
) -> Result<()> {
    let current = ballots(db, cfg, open)?;
    let at = now();
    // An enrolled peer can still object, but cannot lead the next build.
    let runnable = |n: &u64| ready.contains(n) && !cfg.replay.worker_repairs.contains_key(n);
    let mut visited = BTreeSet::new();
    for v in &current.votes {
        if v.worker != policy.base_worker_sha256
            || !runnable(&v.epoch)
            || !visited.insert(&v.family)
        {
            continue;
        }
        let Some(group) = current.agreement(v.epoch) else {
            continue;
        };
        let mut members = open
            .iter()
            .enumerate()
            .filter(|(_, (n, _))| runnable(n) && group.members.binary_search(n).is_ok());
        if let Some((first, (n, _))) = members.next()
            && !policy.allows(*n, at)
            && let Some((builder, _)) = members.find(|(_, (m, _))| policy.allows(*m, at))
        {
            open.swap(first, builder);
        }
    }
    Ok(())
}

pub(super) fn reuse(
    db: &State,
    cfg: &engine::Config,
    policy: Option<&engine::WorkerPolicy>,
    peers: &[(u64, String)],
    n: u64,
    id: &str,
    s: &mut Session,
) -> Result<bool> {
    if !s
        .review
        .as_ref()
        .is_some_and(|r| r.state["status"] == "planned")
        || s.generation.is_some()
        || cfg.replay.worker_repairs.contains_key(&n)
        || (peers.len() < 2 && cfg.replay.worker_repairs.is_empty())
    {
        return Ok(false);
    }
    db.transaction(|c| {
        if db.paused()?
            || get::<bool>(c, "drain")?.unwrap_or(false)
            || get::<i64>(c, GENERATION)? != Some(db.generation)
            || get::<i64>(c, "generation")? != Some(db.generation)
            || blocked(c)?
        {
            return Ok(false);
        }
        let current = ballots(db, cfg, peers)?;
        let Some(votes) = current.sharing(n) else {
            return Ok(false);
        };
        let reviews = &current.reviews;
        let Some(own) = reviews.get(&n) else {
            return Ok(false);
        };
        if let Some(source) = reconciling(db, cfg, peers, n, votes)? {
            s.next("checking shared fix");
            s.activity = Some(format!("Checking E{source} merge confirmation"));
            s.due = now() + 5;
            put(c, &key(id), s)?;
            return Ok(true);
        }
        let rows = inventory(db, &cfg.destination)?;
        if rows.len() < 3 {
            return Ok(false);
        }
        if !cfg.replay.worker_repairs.is_empty()
            && let Some(policy) = policy
            && let Some(matched) = retained::find(db, cfg, policy, votes, n, own, &rows)?
        {
            return adopt(c, n, id, s, matched);
        }
        let Some(agreement) = consensus::agree(votes, n) else {
            return Ok(false);
        };
        for &m in &agreement.members {
            if m == n || cfg.replay.worker_repairs.contains_key(&m) {
                continue;
            }
            if let Some(covered) = own.shared_merge(n, &reviews[&m], m, &rows)? {
                if let Some(grant) = policy.filter(|p| p.allows(n, now()))
                    && reviews[&m]
                        .qualified(
                            m,
                            grant,
                            &retained::parents(db, cfg, grant)?,
                            &db.dir,
                            &rows,
                        )?
                        .is_none()
                {
                    continue;
                }
                return adopt(
                    c,
                    n,
                    id,
                    s,
                    retained::Match {
                        review: covered,
                        agreement,
                        source: m,
                        build: reviews[&m].build_proof().unwrap_or_default(),
                    },
                );
            }
        }
        if let Some(source) = wait_for_write(n, &agreement, reviews) {
            s.next("checking shared fix");
            s.activity = Some(format!("Waiting for tested E{source} merge"));
            s.due = now() + 5;
            put(c, &key(id), s)?;
            return Ok(true);
        }
        Ok(false)
    })
}

// Called in the same transaction as the first check assignment. The
// scheduler picks the first runnable lane by its normal deadline. A
// proposal cannot choose a leader or reserve another agent's capacity.
pub(super) fn started(
    db: &State,
    cfg: &engine::Config,
    peers: &[(u64, String)],
    n: u64,
) -> Result<()> {
    let current = ballots(db, cfg, peers)?;
    if let Some(a) = current.agreement(n) {
        let proof = json!({"agreement":a.digest, "members":a.members, "source_epoch":n,
            "candidate":current.reviews[&n].shared_key(n)});
        event(&db.conn, Some(n), "lane_consensus", &proof)?;
    }
    Ok(())
}

// No model can name the source or target set. Reconstruct every assignment
// from open tickets, closed diagnostics and this controller's sealed review.
#[derive(PartialEq, Eq, Debug, Serialize)]
pub(crate) struct Offer {
    pub source: u64,
    pub revision: String,
    pub image: crate::replay::Bound,
    pub tests: String,
    pub agreement: Option<String>,
    pub reviews: BTreeMap<u64, String>,
}

pub(crate) fn offer(
    db: &State,
    cfg: &engine::Config,
    policy: &engine::WorkerPolicy,
) -> Result<Option<Offer>> {
    let c = &db.conn;
    if blocked(c)?
        || get::<i64>(c, GENERATION)? != Some(db.generation)
        || !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'lane-agent:*'
             AND json_extract(v,'$.review.state.status')='merged'
             AND (json_type(v,'$.review.intent.plan.checks.qualified_worker')='object'
                OR json_type(v,'$.review.state.shared_from')='integer'))",
            [],
            |r| r.get(0),
        )?
    {
        return Ok(None);
    }
    let mut q = c.prepare("SELECT epoch,id FROM tickets WHERE result IS NULL ORDER BY rowid")?;
    let peers = q
        .query_map([], |r| Ok((r.get::<_, u64>(0)?, r.get::<_, String>(1)?)))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    // Evaluate dissent before applying the issuer's release scope. A
    // temporarily unavailable recipient cannot block its peers, nor can
    // dropping it from the target list manufacture unanimity.
    let current = ballots(db, cfg, &peers)?;
    let reviews = &current.reviews;
    if current.votes.is_empty() {
        return Ok(None);
    }
    let rows = inventory(db, &cfg.destination)?;
    if rows.len() < 3 {
        return Ok(None);
    }
    let mut eligible = BTreeSet::new();
    for v in &current.votes {
        let n = v.epoch;
        if policy.allows(n, now())
            && (matches!(v.family, Family::Signed(_)) || policy.allow_retired_comparisons)
            && v.worker == policy.base_worker_sha256
            && !cfg.replay.worker_repairs.contains_key(&n)
        {
            let e = db.epoch(n)?;
            if e.inventory == "missing"
                && e.landed.is_none()
                && engine::ready_for_dispatch(db, &e)?
                && engine::observed_source_clear(db, &cfg.destination, &e)?
            {
                eligible.insert(n);
            }
        }
    }
    let parents = retained::parents(db, cfg, policy)?;
    for v in &current.votes {
        let n = v.epoch;
        if !eligible.contains(&n) {
            continue;
        }
        let donor = &reviews[&n];
        let Some(image) = donor.qualified(n, policy, &parents, &db.dir, &rows)? else {
            continue;
        };
        let agreement = current.agreement(n);
        let mut selected = BTreeMap::from([(n, sha(serde_json::to_vec(donor)?))]);
        if let Some(a) = &agreement {
            // Give all agreeing tickets one opportunity to adopt the receipt.
            // An unrelated or dissenting proposal never waits on this group.
            if a.members
                .iter()
                .any(|m| eligible.contains(m) && reviews[m].state["status"] == "planned")
            {
                let finished: Option<i64> = c.query_row(
                    "SELECT max(at) FROM events WHERE epoch=? AND kind='lane_agent_finished'
                    AND json_extract(data,'$.status')='merged, awaiting release'",
                    [n],
                    |r| r.get(0),
                )?;
                if finished.is_some_and(|at| (0..60).contains(&(now() - at))) {
                    continue;
                }
            }
            for &m in &a.members {
                if m != n && eligible.contains(&m) && reviews[&m].same_release(m, donor, n) {
                    selected.insert(m, sha(serde_json::to_vec(&reviews[&m])?));
                }
            }
        }
        return Ok(Some(Offer {
            source: n,
            revision: donor.state["merge"]
                .as_str()
                .context("missing merge")?
                .into(),
            image,
            tests: donor.state["receipt"]
                .as_str()
                .context("missing test digest")?
                .into(),
            agreement: agreement.map(|a| a.digest),
            reviews: selected,
        }));
    }
    // An enrolled source can finish before a delayed peer's next turn.
    // Its exact worker and this ticket's private adoption record must agree.
    for v in &current.votes {
        let n = v.epoch;
        let review = &reviews[&n];
        let Some(m) = review.state["shared_from"].as_u64() else {
            continue;
        };
        let Some(prior) = cfg.replay.worker_repairs.get(&m) else {
            continue;
        };
        if !policy.allows(m, now()) || m == n || !eligible.contains(&n) {
            continue;
        }
        let Some(votes) = current.sharing(n) else {
            continue;
        };
        let Some(matched) = retained::find(db, cfg, policy, votes, n, review, &rows)? else {
            continue;
        };
        let hash = sha(serde_json::to_vec(review)?);
        let mut q = c.prepare(
            "SELECT e.sha,e.data FROM evidence e JOIN events a
            ON e.epoch=a.epoch AND e.kind=a.kind AND a.data=json_quote(e.sha)
            WHERE e.kind='lane_shared_merge' AND e.epoch=? AND json_extract(e.data,'$.review')=?",
        )?;
        let mut candidates = q.query(params![n, hash])?;
        while let Some(row) = candidates.next()? {
            let raw: String = row.get(1)?;
            ensure!(
                sha(&raw) == row.get::<_, String>(0)?,
                "changed shared qualification"
            );
            let proof: V = serde_json::from_str(&raw)?;
            if proof["source_epoch"] != m
                || proof["epoch"] != n
                || proof["tests"] != review.state["receipt"]
                || proof["merge"] != prior.source_revision
                || proof["candidate"] != review.state["candidate_sha256"]
                || proof["build"] != matched.build
                || matched.source != m
            {
                continue;
            }
            let agreement = proof["agreement"].as_str().context("missing shared vote")?;
            ensure!(repair::digest(agreement, 64), "invalid shared vote");
            return Ok(Some(Offer {
                source: m,
                revision: prior.source_revision.clone(),
                image: prior.worker.clone(),
                tests: proof["tests"].as_str().context("missing tests")?.into(),
                agreement: Some(matched.agreement.digest),
                reviews: BTreeMap::from([(n, hash.clone())]),
            }));
        }
    }
    Ok(None)
}

#[cfg(test)]
mod tests;
