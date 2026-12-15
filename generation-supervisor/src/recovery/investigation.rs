//! Read-only replay diagnosis. This has no path into repair::record, ticket
//! disposition, admission or cleanup. Only the fenced controller writes.
use super::*;
use crate::repair::replay_incident;

const LIMIT: u8 = 3;
const CONCURRENCY: usize = 2;
const CONTEXT: &str = "replay_investigation_context";
const ANSWER: &str = "replay_investigation_advice";

#[derive(Default, Serialize, Deserialize)]
struct Review {
    context: String,
    answer: Option<String>,
    attempts: u8,
    due: i64,
    generation: Option<i64>,
}

fn key(id: &str) -> String {
    format!("investigation:{id}")
}

impl Review {
    fn label(&self) -> &'static str {
        if self.answer.is_some() {
            "reviewed"
        } else if self.generation.is_some() && now() < self.due {
            "investigating"
        } else if self.attempts >= LIMIT {
            "unavailable"
        } else {
            "queued"
        }
    }
    fn due(&self) -> bool {
        self.answer.is_none() && self.attempts < LIMIT && self.due <= now()
    }
}

pub(crate) fn label(db: &State, ticket: &str) -> Result<Option<&'static str>> {
    Ok(get::<Review>(&db.conn, &key(ticket))?.map(|r| r.label()))
}

pub(super) fn explain(db: &State, epoch: u64) -> Result<Option<V>> {
    let Some(ticket) = db
        .conn
        .query_row(
            "SELECT id FROM tickets WHERE epoch=? ORDER BY rowid DESC LIMIT 1",
            [epoch],
            |r| r.get::<_, String>(0),
        )
        .optional()?
    else {
        return Ok(None);
    };
    let Some(review) = get::<Review>(&db.conn, &key(&ticket))? else {
        return Ok(replay_incident(db, epoch, &ticket)?
            .map(|incident| json!({"ticket":ticket,"incident":incident})));
    };
    let input = evidence_row(db, epoch, CONTEXT, Some(&review.context))?
        .context("missing investigation input")?;
    ensure!(
        input["ticket"] == ticket && input["incident"]["epoch"] == epoch,
        "foreign incident"
    );
    let advice = if let Some(id) = &review.answer {
        let a =
            evidence_row(db, epoch, ANSWER, Some(id))?.context("missing investigation result")?;
        ensure!(
            a["context"] == review.context && a["ticket"] == ticket,
            "foreign investigation result"
        );
        a["advice"].clone()
    } else {
        V::Null
    };
    Ok(Some(
        json!({"ticket":ticket,"incident":input["incident"],"nearby":input["nearby"],
        "status":review.label(),"attempts":review.attempts,"advice":advice}),
    ))
}

struct Job {
    epoch: u64,
    context: String,
    worker: JoinHandle<Result<V>>,
}

#[derive(Default)]
pub(super) struct Queue {
    jobs: BTreeMap<String, Job>,
    poll: i64,
}

impl Queue {
    pub(super) fn len(&self) -> usize {
        self.jobs.len()
    }
    pub(super) fn join(&mut self) {
        for j in std::mem::take(&mut self.jobs).into_values() {
            let _ = j.worker.join();
        }
    }
    pub(super) fn tick(
        &mut self,
        db: &State,
        cfg: &agent::Config,
        cancel: &Arc<AtomicBool>,
        capacity: usize,
    ) -> Result<()> {
        self.poll_with(db, capacity.min(CONCURRENCY), |input| {
            let cfg = cfg.clone();
            let cancel = cancel.clone();
            thread::Builder::new()
                .name("replay-review".into())
                .spawn(move || agent::investigate(cfg, input, cancel))
        })
    }
    fn poll_with(
        &mut self,
        db: &State,
        capacity: usize,
        launch: impl Fn(V) -> std::io::Result<JoinHandle<Result<V>>>,
    ) -> Result<()> {
        if now() < self.poll {
            return Ok(());
        }
        self.poll = now() + 5;
        let finished: Vec<_> = self
            .jobs
            .iter()
            .filter(|(_, j)| j.worker.is_finished())
            .map(|(k, _)| k.clone())
            .collect();
        for id in finished {
            let job = self.jobs.remove(&id).unwrap();
            let advice = job.worker.join().ok().and_then(Result::ok);
            finish(db, job.epoch, &id, &job.context, advice)?;
        }
        if self.len() >= capacity
            || db.paused()?
            || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
        {
            return Ok(());
        }
        let mut stmt = db
            .conn
            .prepare("SELECT epoch,id FROM tickets WHERE result IS NULL ORDER BY rowid DESC")?;
        let open = stmt
            .query_map([], |r| Ok((r.get::<_, u64>(0)?, r.get::<_, String>(1)?)))?
            .collect::<rusqlite::Result<Vec<_>>>()?;
        drop(stmt);
        for (epoch, id) in &open {
            if self.len() >= capacity {
                break;
            }
            let mut review = get::<Review>(&db.conn, &key(id))?.unwrap_or_default();
            if !review.due() || self.jobs.contains_key(id) {
                continue;
            }
            let Some(incident) = replay_incident(db, *epoch, id)? else {
                continue;
            };
            let input = if review.attempts > 0 {
                let old = evidence_row(db, *epoch, CONTEXT, Some(&review.context))?
                    .context("missing incident")?;
                ensure!(
                    old["ticket"] == *id && old["incident"] == incident,
                    "changed incident"
                );
                old
            } else {
                let at = incident["exited_at"]
                    .as_i64()
                    .context("missing exit time")?;
                let mut nearby = Vec::new();
                for (n, other) in &open {
                    if id != other
                        && let Ok(Some(peer)) = replay_incident(db, *n, other)
                        && peer["exited_at"]
                            .as_i64()
                            .is_some_and(|t| at.abs_diff(t) <= 1800)
                    {
                        nearby.push(peer);
                        if nearby.len() == 4 {
                            break;
                        }
                    }
                }
                json!({"ticket":id,"incident":incident,"nearby":nearby})
            };
            // Keep identifiers out of the prompt. A restart waits out the
            // bounded 480 s invocation before attempting the same input.
            let prompt = json!({"incident":input["incident"],"nearby":input["nearby"]});
            db.transaction(|c| {
                review.context = evidence(c, *epoch, CONTEXT, &input)?;
                review.attempts += 1;
                review.generation = Some(db.generation);
                review.due = now() + 540;
                put(c, &key(id), &review)?;
                event(
                    c,
                    Some(*epoch),
                    "replay_investigation_started",
                    &json!({"ticket":id,"attempt":review.attempts,"context":review.context}),
                )
            })?;
            match launch(prompt) {
                Ok(worker) => {
                    self.jobs.insert(
                        id.clone(),
                        Job {
                            epoch: *epoch,
                            context: review.context,
                            worker,
                        },
                    );
                }
                Err(_) => finish(db, *epoch, id, &review.context, None)?,
            }
        }
        Ok(())
    }
}

fn finish(db: &State, epoch: u64, id: &str, context: &str, advice: Option<V>) -> Result<()> {
    db.transaction(|c| {
        let mut review = get::<Review>(c, &key(id))?.context("missing investigation")?;
        if review.context != context
            || review.generation != Some(db.generation)
            || review.answer.is_some()
        {
            return Ok(());
        }
        let input = evidence_row(db, epoch, CONTEXT, Some(context))?.context("missing context")?;
        review.generation = None;
        let kind = if replay_incident(db, epoch, id)?.as_ref() != input.get("incident")
            || input["ticket"] != id
        {
            review.due = now() + 300;
            "replay_investigation_stale"
        } else if let Some(advice) = advice {
            review.answer = Some(evidence(
                c,
                epoch,
                ANSWER,
                &json!({"ticket":id,"context":context,"advice":advice}),
            )?);
            review.due = 0;
            "replay_investigation_completed"
        } else {
            review.due = now() + 60 * i64::from(review.attempts).pow(2);
            "replay_investigation_unavailable"
        };
        put(c, &key(id), &review)?;
        event(
            c,
            Some(epoch),
            kind,
            &json!({"ticket":id,"context":context,"answer":review.answer}),
        )
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::review_fixture;
    const ERROR: &str = "error: No space left on device (os error 28)";

    fn never(_: V) -> std::io::Result<JoinHandle<Result<V>>> {
        panic!("unexpected agent launch")
    }

    #[test]
    fn investigates_one_bound_failure_without_mutating_the_ticket() -> Result<()> {
        let (_tmp, db, n, id) = review_fixture(Some(ERROR))?;
        let original = db.epoch(n)?;
        let mut queue = Queue::default();
        queue.poll_with(&db, 2, never)?;
        put(&db.conn, "pause", &false)?;
        put(&db.conn, "drain", &true)?;
        Queue::default().poll_with(&db, 2, never)?;
        put(&db.conn, "drain", &false)?;
        queue.poll = 0;
        queue.poll_with(&db, 2, |prompt| {
            let f = &prompt["incident"]["diagnostic"];
            assert_eq!(f["stderr_excerpt"], ERROR);
            assert_eq!(f["resources"]["memory_peak_bytes"], 1234);
            assert!(!prompt.to_string().contains("owner"));
            assert!(!prompt.to_string().contains("outputs retained"));
            Ok(thread::spawn(|| {
                Ok(json!({"summary":"Disk full","next":"Check the filesystem"}))
            }))
        })?;
        assert_eq!(queue.len(), 1);
        Queue::default().poll_with(&db, 2, never)?; // persisted in-flight lease
        while !queue.jobs[&id].worker.is_finished() {
            thread::yield_now();
        }
        queue.poll = 0;
        queue.poll_with(&db, 2, never)?;
        assert_eq!(label(&db, &id)?, Some("reviewed"));
        let report = crate::recovery::explain(&db, n)?;
        assert_eq!(report["investigation"]["advice"]["summary"], "Disk full");
        assert_eq!(report["replay_authorized"], false);
        assert_eq!(original, db.epoch(n)?);
        assert!(replay_incident(&db, n, &id)?.is_some());
        let dir = db.dir.clone();
        drop(db);
        let reopened = State::open(&dir, None, true)?;
        Queue::default().poll_with(&reopened, 2, never)?;
        assert_eq!(report, crate::recovery::explain(&reopened, n)?);
        Ok(())
    }

    #[test]
    fn legacy_failure_is_explicit_and_tampered_evidence_cannot_be_sent() -> Result<()> {
        let (_tmp, db, n, id) = review_fixture(None)?;
        assert!(replay_incident(&db, n, &id)?.unwrap()["diagnostic"].is_null());
        db.conn
            .execute("UPDATE evidence SET data=data||' ' WHERE kind='drain'", [])?;
        assert!(replay_incident(&db, n, &id).is_err());
        let (_tmp, db, n, id) = review_fixture(Some("error: https://example.invalid/SECRET"))?;
        assert!(replay_incident(&db, n, &id).is_err());
        put(&db.conn, "pause", &false)?;
        assert!(Queue::default().poll_with(&db, 2, never).is_err());
        Ok(())
    }

    #[test]
    fn stale_answers_are_discarded_and_outages_bounded() -> Result<()> {
        let (_tmp, db, n, id) = review_fixture(None)?;
        put(&db.conn, "pause", &false)?;
        let mut q = Queue::default();
        q.poll_with(&db, 2, |_| {
            Ok(thread::spawn(|| Ok(json!({"summary":"stale"}))))
        })?;
        let mut e = db.epoch(n)?;
        e.held = true;
        db.save(&mut e, "hold")?;
        while !q.jobs[&id].worker.is_finished() {
            thread::yield_now();
        }
        q.poll = 0;
        q.poll_with(&db, 2, never)?;
        assert!(explain(&db, n)?.unwrap()["advice"].is_null());
        e.held = false;
        db.save(&mut e, "release")?;
        for _ in 1..LIMIT {
            Queue::default().poll_with(&db, 2, never)?;
            let mut r = get::<Review>(&db.conn, &key(&id))?.unwrap();
            r.due = 0;
            put(&db.conn, &key(&id), &r)?;
            Queue::default().poll_with(&db, 2, |_| Err(std::io::Error::other("offline")))?;
        }
        assert_eq!(label(&db, &id)?, Some("unavailable"));
        assert_eq!(db.epoch(n)?.phase, Phase::Repair);
        Ok(())
    }
}
