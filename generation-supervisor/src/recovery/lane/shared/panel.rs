//! One simultaneous, private comparison for a split vote. A lane can veto
//! sharing. No peer chooses the participants, the agenda or a leader.
use super::*;
use agent::review::panel::{choose, comparable, select};

const STATUS: &str = "comparing repair options";

struct Member {
    id: String,
    vote: Vote,
    review: Review,
    mismatch: V,
}

struct Round {
    members: Vec<Member>,
    digest: String,
    until: i64,
    revision: String,
    owner: String,
    after: i64,
    generation: i64,
}

type Choice = Option<(String, Uuid)>;

pub(in crate::recovery::lane) struct Active {
    round: Round,
    handles: Vec<Option<JoinHandle<Choice>>>,
}

impl Active {
    pub(in crate::recovery::lane) fn len(&self) -> usize {
        self.handles.len()
    }

    pub(in crate::recovery::lane) fn join(self) {
        for h in self.handles.into_iter().flatten() {
            let _ = h.join();
        }
    }
}

// One window per proposal. A new arrival joins the existing deadline
// without resetting it or occupying any worker. Only a controller vote
// from this worker and failure family can shorten the default window.
// A turn finishing on the first poll past the deadline can still join
// before the scheduler assigns a check in that same poll.
pub(in crate::recovery::lane) fn due(
    c: &Connection,
    n: u64,
    ballot: &Ballot,
    at: i64,
) -> Result<i64> {
    if crate::replay::runtime(n)? != "solana-v1.8.11" {
        return Ok(at + 5);
    }
    let sql =
        "SELECT min(json_extract(s.v,'$.due')) FROM tickets t
         JOIN settings s ON s.k='lane-agent:'||t.id
         JOIN evidence v ON v.epoch=t.epoch AND v.kind=? AND v.sha=json_extract(s.v,'$.vote.receipt')
         JOIN evidence u ON u.epoch=? AND u.kind=v.kind AND u.sha=?
         WHERE t.epoch!=u.epoch AND t.result IS NULL
           AND json_extract(s.v,'$.status')='preparing merge'
           AND json_extract(s.v,'$.generation') IS NULL
           AND json_extract(s.v,'$.review.state.status')='planned'
           AND json_extract(s.v,'$.review.checks_started') IS NULL
           AND json_type(u.data,'$.family')='text'
           AND json_extract(v.data,'$.family')=json_extract(u.data,'$.family')
           AND json_extract(v.data,'$.worker')=json_extract(u.data,'$.worker')";
    let first: Option<i64> =
        c.query_row(sql, params![BALLOT, n, ballot.receipt], |row| row.get(0))?;
    Ok(first.unwrap_or(at + 30).clamp(at, at + 30))
}

fn seen(c: &Connection, thread: Uuid) -> Result<bool> {
    // Match stored UUIDs only. Never copy prior messages into a comparison.
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM evidence
        WHERE kind IN ('lane_patch_vote','lane_investigation','lane_conversation_v1')
        AND instr(data,?1)>0) OR EXISTS(SELECT 1 FROM settings WHERE k GLOB 'checked-build:*'
        AND json_extract(v,'$.vote.thread')=?1)",
        [thread.to_string()],
        |r| r.get(0),
    )?)
}

// Executed in the new controller's registration transaction. Only consume
// orphaned comparisons. Original edits and all cooldowns remain in force.
pub(in crate::recovery) fn recover(db: &State) -> Result<()> {
    let c = &db.conn;
    ensure!(
        !c.is_autocommit(),
        "comparison recovery outside registration"
    );
    let mut q = c.prepare(
        "SELECT t.epoch,s.k FROM tickets t JOIN settings s ON s.k='lane-agent:'||t.id
        WHERE t.result IS NULL AND json_extract(s.v,'$.status')=?",
    )?;
    let stale = q
        .query_map([STATUS], |row| {
            Ok((row.get::<_, u64>(0)?, row.get::<_, String>(1)?))
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    let at = now();
    for (n, k) in stale {
        let mut s = get::<Session>(c, &k)?.context("missing comparison session")?;
        if s.generation.is_some_and(|g| g < db.generation) {
            s.next("preparing merge");
            s.activity = None;
            s.due = at.max(s.provider_resume).max(s.offload_until);
            put(c, &k, &s)?;
            event(c, Some(n), "lane_comparison_interrupted", &s.compared)?;
        }
    }
    Ok(())
}

fn available_now(db: &State) -> Result<bool> {
    let c = &db.conn;
    Ok(!db.paused()?
        && !blocked(c)?
        && !get::<bool>(c, "drain")?.unwrap_or(false)
        && get::<i64>(c, GENERATION)? == Some(db.generation)
        && get::<i64>(c, "generation")? == Some(db.generation))
}

fn local(db: &State, cfg: &engine::Config) -> Result<Vec<Member>> {
    let c = &db.conn;
    let mut q = c.prepare(
        "SELECT t.epoch,t.id FROM tickets t JOIN settings s ON s.k='lane-agent:'||t.id
         WHERE t.result IS NULL AND json_type(s.v,'$.vote')='object' ORDER BY t.epoch",
    )?;
    let mut members = Vec::new();
    let mut rows = q.query([])?;
    while let Some(row) = rows.next()? {
        let n = row.get::<_, u64>(0)?;
        if !cfg.assigned.contains(&n) {
            continue;
        }
        let id = row.get::<_, String>(1)?;
        let Some(s) = get::<Session>(c, &key(&id))? else {
            continue;
        };
        let Some(vote) = family_vote(db, n, &id, &s)? else {
            continue;
        };
        if !matches!(vote.family, Family::Signed(_)) {
            continue;
        }
        let Some(review) = s.review else { continue };
        let Some(replay) = diagnostic(db, n, &id)? else {
            continue;
        };
        members.push(Member {
            id,
            vote,
            review,
            mismatch: replay["diagnostic"]["execution_mismatch"].clone(),
        });
    }
    Ok(members)
}

fn comparable_family(votes: &[Vote], slots: usize) -> bool {
    if !(2..=slots.min(4)).contains(&votes.len()) {
        return false;
    }
    let mut aligned = votes.to_owned();
    let first = &votes[0];
    if aligned.iter().all(|v| v.candidate == first.candidate) {
        return false;
    }
    // Use the normal independence checks before showing even anonymized options.
    for vote in &mut aligned {
        vote.candidate = first.candidate.clone()
    }
    consensus::agree(&aligned, first.epoch).is_some_and(|a| a.members.len() == votes.len())
}

fn prepare(
    db: &State,
    cfg: &engine::Config,
    revision: &str,
    slots: usize,
) -> Result<Option<Round>> {
    if slots < 2 || !available_now(db)? {
        return Ok(None);
    }
    let mut groups = BTreeMap::new();
    for member in local(db, cfg)? {
        groups
            .entry((member.vote.worker.clone(), member.vote.family.clone()))
            .or_insert_with(Vec::new)
            .push(member);
    }
    'groups: for members in groups.into_values() {
        let votes: Vec<_> = members.iter().map(|m| m.vote.clone()).collect();
        if !comparable_family(&votes, slots) {
            continue;
        }
        let first = &members[0];
        for m in &members {
            let s = get::<Session>(&db.conn, &key(&m.id))?.context("missing ballot")?;
            if s.generation.is_some()
                || cfg.replay.worker_repairs.contains_key(&m.vote.epoch)
                || s.compared.as_ref() == Some(&m.vote.context)
                || s.due > now()
                || s.provider_resume > now()
                || s.failures > 0
                || s.offload_until > now()
                || !comparable(&first.review, first.vote.epoch, &m.review, m.vote.epoch)
                || !engine::ready_for_dispatch(db, &db.epoch(m.vote.epoch)?)?
            {
                continue 'groups;
            }
        }
        let owner = cfg.ownership.sha256.clone();
        let after = db
            .conn
            .query_row("SELECT coalesce(max(seq),0) FROM events", [], |r| r.get(0))?;
        let digest = sha(serde_json::to_vec(&(
            db.generation,
            &owner,
            revision,
            &votes,
        ))?);
        return Ok(Some(Round {
            members,
            digest,
            until: now() + 120,
            revision: revision.into(),
            owner,
            after,
            generation: db.generation,
        }));
    }
    Ok(None)
}

impl Round {
    fn reserve(&self, db: &State) -> Result<()> {
        for m in &self.members {
            let c = &db.conn;
            let mut s = get::<Session>(c, &key(&m.id))?.context("missing review")?;
            s.compared = Some(m.vote.context.clone());
            s.generation = Some(db.generation);
            s.status = STATUS.into();
            s.activity = Some("Comparing anonymous fixes".into());
            s.due = self.until;
            put(c, &key(&m.id), &s)?;
            event(
                c,
                Some(m.vote.epoch),
                "lane_comparison_started",
                &self.digest,
            )?;
        }
        Ok(())
    }

    fn launch(self, cfg: &agent::Config, cancel: &Arc<AtomicBool>) -> Active {
        let options: BTreeMap<_, _> = self
            .members
            .iter()
            .map(|m| (m.vote.candidate.clone(), m.review.clone()))
            .collect();
        let handles = self
            .members
            .iter()
            .map(|m| {
                let options: Vec<_> = options.values().cloned().collect();
                let cfg = cfg.clone();
                let cancel = cancel.clone();
                let n = m.vote.epoch;
                let review = m.review.clone();
                let mismatch = m.mismatch.clone();
                let until = self.until;
                thread::Builder::new()
                    .name(format!("compare-E{n}"))
                    .spawn(move || {
                        choose(&cfg, n, &review, &options, &mismatch, &cancel, until).ok()
                    })
                    .ok()
            })
            .collect();
        Active {
            round: self,
            handles,
        }
    }

    fn finish(
        &self,
        db: &State,
        cfg: &engine::Config,
        revision: &str,
        answers: &[Choice],
    ) -> Result<bool> {
        let c = &db.conn;
        ensure!(!c.is_autocommit(), "non-atomic comparison");
        ensure!(
            self.generation == db.generation,
            "comparison generation changed"
        );
        let changed: bool = c.query_row(
            "SELECT EXISTS(SELECT 1 FROM events WHERE seq>? AND kind IN ('control','release_bound'))",
            [self.after], |r| r.get(0),
        )?;
        // Release the group at one instant so the next poll cannot see
        // only a prefix of the voters as due.
        let at = now();
        let mut current = at <= self.until
            && revision == self.revision
            && !changed
            && cfg.ownership.sha256 == self.owner
            && available_now(db)?;
        // Return every reservation even on an abstention, timeout or stale turn.
        for m in &self.members {
            if let Some(mut s) = get::<Session>(c, &key(&m.id))?
                && s.generation == Some(db.generation)
                && s.status == STATUS
                && s.compared.as_ref() == Some(&m.vote.context)
            {
                current &= serde_json::to_vec(&s.review)? == serde_json::to_vec(&m.review)?
                    && s.provider_resume <= at
                    && s.offload_until <= at
                    && s.failures == 0;
                s.next("preparing merge");
                s.activity = None;
                s.due = at.max(s.provider_resume).max(s.offload_until);
                put(c, &key(&m.id), &s)?;
            } else {
                current = false
            }
        }
        let Some((choice, _)) = answers.first().and_then(Option::as_ref) else {
            return Ok(false);
        };
        let mut threads: BTreeSet<_> = self.members.iter().map(|m| m.vote.thread).collect();
        if !current
            || answers.len() != self.members.len()
            || !answers.iter().all(|a| {
                a.as_ref()
                    .is_some_and(|(v, t)| v == choice && !t.is_nil() && threads.insert(*t))
            })
        {
            return Ok(false);
        }
        // An ephemeral reply cannot borrow an earlier discussion, vote or finding.
        for (_, thread) in answers.iter().flatten() {
            if seen(c, *thread)? {
                return Ok(false);
            }
        }
        let Some(selected) = self.members.iter().find(|m| &m.vote.candidate == choice) else {
            return Ok(false);
        };
        let all = local(db, cfg)?;
        let family = all.iter().filter(|m| {
            m.vote.family == selected.vote.family && m.vote.worker == selected.vote.worker
        });
        if !family
            .map(|m| &m.vote)
            .eq(self.members.iter().map(|m| &m.vote))
        {
            return Ok(false);
        }
        let mut confirmed = Vec::new();
        for (m, answer) in self.members.iter().zip(answers) {
            if cfg.replay.worker_repairs.contains_key(&m.vote.epoch)
                || !engine::ready_for_dispatch(db, &db.epoch(m.vote.epoch)?)?
            {
                return Ok(false);
            }
            let Some((_, thread)) = answer else {
                return Ok(false);
            };
            let mut v = m.vote.clone();
            let review = select(&m.review, v.epoch, &selected.review)?;
            v.thread = *thread;
            v.candidate = review.shared_key(v.epoch).context("invalid choice")?;
            ensure!(v.candidate == *choice, "different selected edit");
            confirmed.push((m.id.as_str(), v, review));
        }
        let votes: Vec<_> = confirmed.iter().map(|(_, v, _)| v.clone()).collect();
        let agreement =
            consensus::agree(&votes, selected.vote.epoch).context("incomplete comparison")?;
        for (id, v, review) in confirmed {
            let mut s = get::<Session>(c, &key(id))?.context("missing agreement")?;
            let receipt = evidence(c, v.epoch, BALLOT, &fields(&v))?;
            event(c, Some(v.epoch), BALLOT, &receipt)?;
            s.vote = Some(Ballot {
                receipt,
                thread: v.thread,
            });
            s.review = Some(review);
            put(c, &key(id), &s)?;
            event(
                c,
                Some(v.epoch),
                "lane_comparison_agreed",
                &json!({"round":self.digest,"agreement":agreement.digest,"candidate":choice}),
            )?;
        }
        Ok(true)
    }
}

pub(in crate::recovery::lane) fn tick(
    queue: &mut Queue,
    db: &State,
    cfg: &engine::Config,
    agent: &agent::Config,
    cancel: &Arc<AtomicBool>,
    capacity: usize,
) -> Result<()> {
    if let Some(job) = queue.comparison.as_ref() {
        if job.handles.iter().flatten().any(|h| !h.is_finished()) {
            return Ok(());
        }
        let job = queue.comparison.as_mut().unwrap();
        let mut answers: Vec<_> = job
            .handles
            .iter_mut()
            .map(|h| h.take()?.join().ok()?)
            .collect();
        if cancel.load(Ordering::Acquire) {
            answers.clear()
        }
        db.transaction(|c| {
            let agreed = job.round.finish(db, cfg, &agent.revision, &answers)?;
            event(
                c,
                None,
                "lane_comparison_finished",
                &json!({"round":job.round.digest,"agreed":agreed}),
            )
        })?;
        queue.comparison = None;
        return Ok(());
    }
    let free = capacity.saturating_sub(queue.len());
    if free < 2 || cancel.load(Ordering::Acquire) {
        return Ok(());
    }
    let planned: bool = db.conn.query_row(
        "SELECT count(*)>=2 FROM settings WHERE k GLOB 'lane-agent:*'
           AND json_type(v,'$.vote')='object' AND json_extract(v,'$.review.state.status')='planned'",
        [], |r| r.get(0),
    )?;
    if !planned {
        return Ok(());
    }
    let round = db.transaction(|_| {
        let round = prepare(db, cfg, &agent.revision, free)?;
        if let Some(r) = &round {
            r.reserve(db)?;
        }
        Ok(round)
    })?;
    if let Some(round) = round {
        queue.comparison = Some(round.launch(agent, cancel));
    }
    Ok(())
}

#[cfg(test)]
mod tests;
