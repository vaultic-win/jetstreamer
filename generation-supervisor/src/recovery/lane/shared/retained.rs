//! Keep a compact build receipt beyond epoch compaction. Only an observed
//! binding can make it useful. There is no edit, prompt, or grant here.
use super::*;

const KIND: &str = "worker_build_checked";

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Receipt {
    campaign: Uuid,
    vote: Vote,
    state: V,
    commit: String,
    build: V,
    worker: String,
    policy: String,
    binding: String,
}

pub(crate) fn retain_build(
    db: &State,
    next: &engine::Config,
    policy: &engine::WorkerPolicy,
    proposal: &Offer,
    binding: &str,
) -> Result<()> {
    let n = proposal.source;
    let Some(review_hash) = proposal.reviews.get(&n) else {
        // A recipient cannot supply a new build.
        return Ok(());
    };
    let c = &db.conn;
    ensure!(
        !c.is_autocommit(),
        "build receipt outside release transaction"
    );
    let id: String = c.query_row(
        "SELECT id FROM tickets WHERE epoch=? AND result IS NULL",
        [n],
        |r| r.get(0),
    )?;
    let s: Session = get(c, &key(&id))?.context("missing worker review")?;
    let vote = checked(db, n, &id, &s)?.context("missing worker vote")?;
    let review = s.review.context("missing worker proposal")?;
    let fix = next
        .replay
        .worker_repairs
        .get(&n)
        .context("missing qualification")?;
    ensure!(
        (matches!(vote.family, Family::Signed(_))
            || policy.allow_retired_comparisons
                && proposal.agreement.is_none()
                && proposal.reviews.len() == 1)
            && sha(serde_json::to_vec(&review)?) == *review_hash
            && vote.failure == fix.failure_sha256
            && vote.worker == fix.base_worker_sha256
            && review.state["merge"] == fix.source_revision
            && review.state["receipt"] == proposal.tests
            && fix.worker == proposal.image
            && repair::digest(binding, 64),
        "worker receipt changed"
    );
    let proof = Receipt {
        campaign: db.config.id,
        vote,
        commit: review.commit_pin().context("missing merge proof")?,
        build: review.build_proof().context("missing build proof")?,
        state: review.state,
        worker: sha(serde_json::to_vec(fix)?),
        policy: policy.digest()?,
        binding: binding.to_owned(),
    };
    let hash = sha(serde_json::to_vec(&proof)?);
    put(c, &format!("checked-build:{hash}"), &proof)?;
    event(
        c,
        None,
        KIND,
        &json!({"binding":binding,"source":n,"digest":hash}),
    )
}

pub(super) struct Match {
    pub(super) review: Review,
    pub(super) agreement: Agreement,
    pub(super) source: u64,
    pub(super) build: V,
}

// Reopen consensus with the original ballot and every current ballot in the
// same family. The original group can have changed while a peer was held.
pub(super) fn find(
    db: &State,
    cfg: &engine::Config,
    policy: &engine::WorkerPolicy,
    votes: &[Vote],
    n: u64,
    review: &Review,
    rows: &[crate::r2::Observation],
) -> Result<Option<Match>> {
    if !policy.allows(n, now()) || cfg.replay.worker_repairs.contains_key(&n) {
        return Ok(None);
    }
    let Some(local) = votes.iter().find(|v| v.epoch == n) else {
        return Ok(None);
    };
    if !matches!(local.family, Family::Signed(_)) {
        return Ok(None);
    }
    for (_, proof) in records(db, cfg, policy)? {
        let m = proof.vote.epoch;
        if m == n
            || proof.vote.candidate != local.candidate
            || proof.vote.family != local.family
            || proof.vote.worker != local.worker
        {
            continue;
        }
        let fix = &cfg.replay.worker_repairs[&m];
        let mut current = votes.to_vec();
        if let Some(other) = current.iter().find(|v| v.epoch == m) {
            if other != &proof.vote {
                continue;
            }
        } else {
            current.push(proof.vote)
        }
        let Some(agreement) = consensus::agree(&current, n) else {
            continue;
        };
        let Some(covered) = review.confirm_retained(n, m, proof.state, &proof.commit) else {
            continue;
        };
        if covered.enrolled_build(n, &db.dir, policy, &proof.build, rows, fix)? {
            return Ok(Some(Match {
                review: covered,
                agreement,
                source: m,
                build: proof.build,
            }));
        }
    }
    Ok(None)
}

// A later repair under the same grant may start from an enrolled build.
// Never infer qualification from Git ancestry or a manually added worker.
fn records(
    db: &State,
    cfg: &engine::Config,
    policy: &engine::WorkerPolicy,
) -> Result<Vec<(String, Receipt)>> {
    let mut found = Vec::new();
    if cfg.replay.worker_repairs.is_empty() {
        return Ok(found);
    }
    let mut q=db.conn.prepare(
        "SELECT json_extract(b.data,'$.digest'),json_extract(b.data,'$.source'),json_extract(b.data,'$.binding')
         FROM events b WHERE b.epoch IS NULL AND b.kind=?
           AND EXISTS(SELECT 1 FROM events a WHERE a.epoch IS NULL AND a.kind='release_bound'
                    AND a.seq>b.seq AND a.data=json_quote(json_extract(b.data,'$.binding')))
         ORDER BY b.seq DESC")?;
    let mut records = q.query([KIND])?;
    while let Some(row) = records.next()? {
        let m = row.get::<_, u64>(1)?;
        let Some(fix) = cfg.replay.worker_repairs.get(&m) else {
            continue;
        };
        if !policy.allows(m, now()) {
            continue;
        }
        let hash = row.get::<_, String>(0)?;
        ensure!(repair::digest(&hash, 64), "invalid build reference");
        let proof: Receipt =
            get(&db.conn, &format!("checked-build:{hash}"))?.context("missing build record")?;
        ensure!(
            sha(serde_json::to_vec(&proof)?) == hash
                && proof.vote.epoch == m
                && proof.binding == row.get::<_, String>(2)?
                && proof.campaign == db.config.id,
            "changed retained build"
        );
        if proof.policy != policy.digest()?
            || proof.worker != sha(serde_json::to_vec(fix)?)
            || proof.state["merge"] != fix.source_revision
            || proof.state["remote_tip"] != fix.source_revision
            || proof.build["image"]["sha256"] != fix.worker.sha256
            || proof.vote.worker != fix.base_worker_sha256
            || proof.vote.failure != fix.failure_sha256
        {
            continue;
        }

        found.push((hash, proof));
    }
    Ok(found)
}

pub(in crate::recovery::lane) fn parents(
    db: &State,
    cfg: &engine::Config,
    policy: &engine::WorkerPolicy,
) -> Result<BTreeMap<String, String>> {
    let mut parents = BTreeMap::new();
    for (digest, proof) in records(db, cfg, policy)? {
        let revision = proof.state["merge"]
            .as_str()
            .context("missing build revision")?;
        parents.entry(revision.to_owned()).or_insert(digest);
    }
    Ok(parents)
}

// Only a scheduling hint. Never use these commits as a build parent
// without an independent record from parents() and actual adoption.
pub(in crate::recovery::lane) fn awaiting(
    db: &State,
    cfg: &engine::Config,
    policy: &engine::WorkerPolicy,
) -> Result<BTreeSet<String>> {
    // A successful push can lose its confirming fetch. If another job
    // actually observes that exact tip, leave time for reconciliation.
    let mut q = db.conn.prepare(
        "SELECT t.epoch,json_extract(s.v,'$.review.intent.merge.id')
        FROM tickets t JOIN settings s ON s.k='lane-agent:'||t.id
        WHERE t.result IS NULL
        AND json_type(s.v,'$.review.intent.merge.id')='text'
        AND (json_extract(s.v,'$.review.state.status') IN
             ('tested','unavailable','awaiting_access','timeout')
             OR (json_extract(s.v,'$.review.state.status')='merged'
             AND json_extract(s.v,'$.review.state.merge')=json_extract(s.v,'$.review.intent.merge.id')
             AND json_extract(s.v,'$.review.state.merge')=json_extract(s.v,'$.review.state.remote_tip')))
        AND json_extract(s.v,'$.review.intent.plan.checks.qualified_worker.policy')=?",
    )?;
    let mut rows = q.query([policy.digest()?])?;
    let mut tips = BTreeSet::new();
    while let Some(row) = rows.next()? {
        let n = row.get::<_, u64>(0)?;
        if policy.allows(n, now()) && !cfg.replay.worker_repairs.contains_key(&n) {
            tips.insert(row.get(1)?);
        }
    }
    Ok(tips)
}
