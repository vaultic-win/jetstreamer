//! Ticket-scoped, read-only work. The durable request reserves a queue slot.
//! Only the ordinary goal may propose an edit or ask for a retry.
use super::*;

const KIND: &str = "lane_investigation";
pub(super) const COLLECTING: &str = "collecting evidence";
const RETRYING: &str = "retrying evidence collection";
const REVIEW: &str = "reviewing new evidence";
const BLOCKED: &str = "investigation evidence unavailable";
const MAX_STARTS: u8 = 3;

#[derive(Default, Serialize, Deserialize)]
pub(super) struct Investigation {
    scope: String,
    // Fence each in-flight turn to its private proposal. A new rejection
    // cannot replenish the checks already spent on the same facts.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    review_sha256: Option<String>,
    // Receipt hashes only. Load facts from the original epoch's evidence.
    receipts: Vec<String>,
    unavailable: Vec<String>,
    starts: u8,
    #[serde(default)]
    pub(super) follow_up: bool,
    #[serde(default)]
    exhausted: bool,
}

pub(super) fn scope(id: &str, revision: (&str, &str), r: &V) -> Result<String> {
    // A clock, queue generation, neighboring failure or an agent's wording
    // cannot renew a spent assignment.
    Ok(sha(serde_json::to_vec(&(
        id,
        revision,
        &r["epoch"],
        &r["incident"],
        &r["diagnostic_replay"],
        &r["runtime_selection"],
        &r["replay_inputs"],
    ))?))
}

impl Investigation {
    pub(super) fn primary_reviewed(&mut self, request: &V) {
        // An unrelated turn cannot acknowledge a pending investigation.
        if self.follow_up
            && request["review_only"] == false
            && request["investigation_scope"] == self.scope
            && request["evidence_task"].is_null()
        {
            self.follow_up = false;
        }
    }

    fn reports(&self, c: &Connection, n: u64) -> Result<Vec<V>> {
        ensure!(self.receipts.len() <= 3, "too many investigation results");
        self.receipts
            .iter()
            .map(|digest| {
                let bytes: String = c.query_row(
                    "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
                    params![n, KIND, digest],
                    |r| r.get(0),
                )?;
                let report: V = serde_json::from_str(&bytes)?;
                ensure!(
                    sha(&bytes) == *digest
                        && report["scope"] == self.scope
                        && report["epoch"] == n
                        && goal::investigate::valid(&report),
                    "changed investigation receipt"
                );
                Ok(report)
            })
            .collect()
    }

    fn record(&mut self, c: &Connection, n: u64, result: &V) -> Result<String> {
        let digest = evidence(c, n, KIND, result)?;
        self.receipts.push(digest.clone());
        self.reports(c, n)?;
        self.starts = 0;
        self.follow_up = true;
        Ok(digest)
    }

    // Missing optional history can only be omitted before a finding cites
    // it. Once cited, both the receipt and its underlying chain must verify.
    fn inputs(&self, db: &State, epoch: &Epoch, id: &str, r: &V) -> Result<(Vec<V>, Option<V>)> {
        let reports = self.reports(&db.conn, epoch.epoch)?;
        let expected = &r["evidence_task"]["facts"]["history"];
        let pinned = !expected.is_null()
            || reports
                .iter()
                .any(|v| !v["pins"]["history_sha256"].is_null());
        let history =
            if pinned || (closed(r) && !self.unavailable.iter().any(|s| s == "trace_history")) {
                match engine::diagnostic::trace_history(
                    db,
                    epoch,
                    id,
                    &r["incident"],
                    &r["diagnostic_replay"],
                ) {
                    Ok(v) => Some(v),
                    Err(error) if pinned => return Err(error),
                    Err(_) => None,
                }
            } else {
                None
            };
        if let Some(h) = &history {
            ensure!(
                (expected.is_null() || expected == h)
                    && reports
                        .iter()
                        .all(|v| v["pins"]["history_sha256"] == h["history_sha256"]),
                "changed investigation history"
            );
        }
        Ok((reports, history))
    }
}

fn closed(r: &V) -> bool {
    matches!(
        r["diagnostic_replay"]["state"].as_str(),
        Some("completed" | "failed")
    )
}

impl Session {
    // Record a local veto without exposing raw errors, losing an existing
    // receipt, or returning early from the queue poll for unrelated tickets.
    pub(super) fn block_evidence(&mut self, c: &Connection, n: u64, id: &str) -> Result<()> {
        self.next(BLOCKED);
        self.activity = Some("Checking investigation evidence".into());
        self.repair_eta = None;
        self.due = now() + 300;
        event(
            c,
            Some(n),
            "lane_evidence_blocked",
            &json!({
                "ticket":id, "retry_at":self.due,
                "scope":self.investigation.as_ref().map(|t| &t.scope)
            }),
        )
    }

    fn review_pin(&self) -> Result<Option<String>> {
        self.review
            .as_ref()
            .map(|r| serde_json::to_vec(r).map(sha))
            .transpose()
            .map_err(Into::into)
    }

    pub(super) fn evidence_request(&self, request: &V) -> bool {
        self.review.as_ref().is_none_or(Review::locally_rejected) && self.investigating(request)
    }

    pub(super) fn check_evidence(
        &self,
        db: &State,
        epoch: &Epoch,
        id: &str,
        request: &V,
    ) -> Result<()> {
        let track = self
            .investigation
            .as_ref()
            .context("missing investigation")?;
        ensure!(
            self.evidence_request(request) && track.review_sha256 == self.review_pin()?,
            "changed investigation review"
        );
        let (reports, _) = track.inputs(db, epoch, id, request)?;
        ensure!(
            request["investigation_scope"] == track.scope
                && request.get("evidence_findings")
                    == (!reports.is_empty()).then(|| json!(reports)).as_ref()
                && request.get("unavailable_checks")
                    == (!track.unavailable.is_empty())
                        .then(|| json!(track.unavailable))
                        .as_ref(),
            "changed investigation input"
        );
        Ok(())
    }

    pub(super) fn evidence_due(&self, at: i64) -> bool {
        if !self.review.as_ref().is_none_or(Review::locally_rejected)
            || self.capacity_only
            || self.provider_resume > at
            || self.failures >= 16
            || self.offload_until > at
        {
            return false;
        }
        // A failed primary turn must serve its ordinary delay. An earlier
        // blocked decision still needs independent evidence. Keep the failure
        // charged through collection, including any retry after a restart.
        if self.failures != 0
            && (self.due > at
                || !matches!(
                    self.status.as_str(),
                    "retrying (MessagingLoop)" | COLLECTING | REVIEW | RETRYING | BLOCKED
                ))
        {
            return false;
        }
        if self.status == RETRYING || self.status == BLOCKED {
            return self.due <= at;
        }
        if self.status == COLLECTING
            || self.status == REVIEW
            || self.investigation.as_ref().is_some_and(|i| i.follow_up)
        {
            return true;
        }
        matches!(
            self.status.as_str(),
            "continuing" | WAITING_FOR_EVIDENCE | "retrying (MessagingLoop)"
        ) && self.blocked_review()
            && self
                .investigation
                .as_ref()
                .is_none_or(|i| !i.exhausted && i.receipts.len() + i.unavailable.len() < 3)
    }

    // Returns true for a specialist assignment or an immediate primary review.
    pub(super) fn prepare_evidence(
        &mut self,
        db: &State,
        epoch: &Epoch,
        id: &str,
        runtime: (&engine::Config, &agent::Config),
        r: &mut V,
    ) -> Result<bool> {
        let n = epoch.epoch;
        let (cfg, agent) = runtime;
        if !self.evidence_request(r)
            || !shared::available(db, n, id)?
            || !cfg.assigned.contains(&n)
            || epoch.held
            || epoch.imported
            || epoch.phase != Phase::Repair
            || !idle(epoch, r.get("diagnostic_replay"))
            || !goal::source_allowed(&r["incident"])
            || r["capacity_pressure"] != false
            || !r["retry_basis"].is_null()
        {
            return Ok(false);
        }
        let ready = self.evidence_due(now());
        if !ready && self.investigation.is_none() {
            return Ok(false);
        }
        let pin = scope(id, (&agent.revision, &cfg.ownership.sha256), r)?;
        if self.investigation.as_ref().is_some_and(|i| i.scope != pin) {
            self.investigation = None;
            self.pace = None;
            return Ok(true);
        }
        let review_pin = self.review_pin()?;
        let track = self.investigation.get_or_insert_with(|| Investigation {
            scope: pin,
            ..Default::default()
        });
        track.review_sha256 = review_pin;
        let (reports, history) = track.inputs(db, epoch, id, r)?;
        if closed(r) && history.is_none() && !track.unavailable.iter().any(|s| s == "trace_history")
        {
            // Skip this one projection for this scope. The other two checks
            // can still inspect their own sources with explicit null history.
            track.unavailable.push("trace_history".into());
            track.starts = 0;
        }
        r["investigation_scope"] = json!(track.scope);
        if !reports.is_empty() {
            r["evidence_findings"] = json!(reports);
        }
        if !track.unavailable.is_empty() {
            r["unavailable_checks"] = json!(track.unavailable);
        }
        ensure!(
            serde_json::to_vec(r)?.len() <= 127 * 1024,
            "oversized investigation request"
        );
        if track.follow_up {
            // Keep this obligation until a current primary answer commits.
            return Ok(true);
        }
        if !ready {
            return Ok(false);
        }
        let Some(kind) = ["trace_history", "source_comparison", "release_check"]
            .into_iter()
            .find(|k| {
                (*k != "trace_history" || history.is_some())
                    && !reports.iter().any(|v| v["kind"] == *k)
                    && !track.unavailable.iter().any(|v| v == k)
            })
        else {
            track.exhausted = true;
            return Ok(false);
        };
        if track.starts >= MAX_STARTS {
            // Covers a controller lost with each of the preceding jobs.
            track.unavailable.push(kind.into());
            track.starts = 0;
            r["unavailable_checks"] = json!(track.unavailable);
            track.follow_up = true;
            return Ok(true);
        }
        let prior: Vec<_> = reports
            .iter()
            .map(|v| json!({"summary":v["summary"],"next":v["next"]}))
            .collect();
        // A public terminal label alone does not prove a closed diagnostic.
        let diagnostic_closed = match (closed(r), history.is_some()) {
            (true, false) => None,
            (terminal, _) => Some(terminal),
        };
        let release = json!({"worker_enrolled":cfg.replay.worker_repairs.contains_key(&n),
            "runtime_assigned":cfg.assigned.contains(&n),"correction_offered":false,
            "diagnostic_closed":diagnostic_closed});
        r["evidence_task"] = json!({"scope":track.scope,"kind":kind,
            "facts":{"history":history,"release":release,"prior_findings":prior}});
        ensure!(
            serde_json::to_vec(r)?.len() <= 127 * 1024,
            "oversized investigation request"
        );
        track.starts += 1;
        Ok(true)
    }

    pub(super) fn finish_evidence(
        &mut self,
        c: &Connection,
        request: &V,
        message: &mut V,
        current: Option<(&str, &str)>,
        reply: &AgentResult,
    ) -> Result<()> {
        let task = &request["evidence_task"];
        let n = request["epoch"]
            .as_u64()
            .context("missing evidence epoch")?;
        self.generation = None;
        self.repair_eta = None;
        message["role"] = json!("controller");
        message["check"] = task["kind"].clone();
        let track = self
            .investigation
            .as_mut()
            .context("missing evidence assignment")?;
        ensure!(task["scope"] == track.scope && (1..=MAX_STARTS).contains(&track.starts));
        if let Some((revision, pin)) = current
            && track.scope == pin
        {
            if let Ok(Response::Evidence(report)) = reply
                && goal::investigate::valid(report)
                && report["epoch"] == n
                && report["revision"] == revision
                && report["scope"] == task["scope"]
                && report["kind"] == task["kind"]
                && report["focus"] == request["source_focus"]
                && report["pins"]["history_sha256"] == task["facts"]["history"]["history_sha256"]
                && report["pins"]["release"] == task["facts"]["release"]
            {
                let digest = track.record(c, n, report)?;
                message["finding_sha256"] = json!(digest);
                self.status = REVIEW.into();
                self.activity = Some("Reviewing new evidence".into());
                self.due = now();
            } else if track.starts >= MAX_STARTS {
                track.unavailable.push(
                    task["kind"]
                        .as_str()
                        .context("missing evidence kind")?
                        .into(),
                );
                track.starts = 0;
                track.follow_up = true;
                self.status = "reviewing unavailable check".into();
                self.activity = Some("Reviewing alternative checks".into());
                self.due = now();
            } else {
                self.status = RETRYING.into();
                self.activity = Some("Evidence collection retry scheduled".into());
                self.due = now() + (30 << track.starts);
            }
        } else {
            self.investigation = None;
            self.pace = None;
            self.next("stale evidence assignment");
            self.due = now();
        }
        message["status"] = json!(self.status);
        event(c, Some(n), "lane_evidence_checked", message)
    }
}

#[cfg(test)]
mod tests;
