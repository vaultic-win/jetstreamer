//! Status lives in a separate state machine from the landing. All callers
//! must hold the parent's epoch queue and provide a live ownership check.
//! The trait is deliberately private: a test backend cannot issue a live
//! verified delivery or be passed to a public mutation method.
use super::journal::{commit, existing, private_dir};
use super::*;
use serde_json::{Value, json};

trait Backend {
    fn now(&self) -> i64 {
        crate::state::now()
    }
    fn observe(&self, n: u64) -> Result<Observation>;
    fn change(
        &self,
        n: u64,
        before: Option<&Object>,
        after: Option<&EpochStatus>,
    ) -> Result<Option<String>>;
}
impl Backend for LiveR2 {
    fn observe(&self, n: u64) -> Result<Observation> {
        self.inspect(n)
    }
    fn change(
        &self,
        n: u64,
        before: Option<&Object>,
        after: Option<&EpochStatus>,
    ) -> Result<Option<String>> {
        self.write_status(n, before, after)
    }
}

/// Private immutable event identity. The controller owns these evidence
/// digests and supplies the current cross-host claim/preflight under its lock.
/// A handoff identifies a separately authenticated transfer of ownership.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StatusOperation {
    pub epoch: u64,
    pub generation: u64,
    pub operation_id: String,
    pub owner: String,
    pub origin: String,
    pub evidence_sha256: String,
    pub model_sha256: String,
    pub plan_sha256: String,
    pub handoff_sha256: Option<String>,
}

// Observation (including recovery of an old generation's already committed
// bytes) is deliberately separate from authority to transmit a replacement.
pub(super) enum RetryWriter {
    Existing(u64),
    PromotedDiagnostic(u64),
}
pub(super) type RetryCheck<'a> = dyn Fn(&Bound, bool) -> Result<RetryWriter> + 'a;

enum Action<'a> {
    Publish(&'a EpochStatus),
    Ready(&'a Bound, &'a Pair),
    Inactive(&'a Bound, &'a Bound),
}

impl Action<'_> {
    fn proposal(&self) -> Option<&EpochStatus> {
        if let Self::Publish(s) = self {
            Some(*s)
        } else {
            None
        }
    }
    fn reason(&self) -> Value {
        match self {
            Self::Publish(_) => json!({"kind":"publish"}),
            Self::Ready(landing, pair) => json!({"kind":"verified","landing":landing,"pair":pair}),
            Self::Inactive(terminal, drain) => {
                json!({"kind":"inactive","terminal":terminal,"drain":drain})
            }
        }
    }
    fn allowed(&self, pair: &Pair) -> Result<()> {
        let state = pair.classify()?.state;
        match self {
            Self::Ready(landing, ready) => {
                landing.verify()?;
                ensure!(
                    state == InventoryState::ReadyPair && *ready == pair,
                    "landing identity changed"
                );
            }
            Self::Inactive(terminal, drain) => {
                terminal.verify()?;
                drain.verify()?;
                ensure!(
                    matches!(state, InventoryState::Missing | InventoryState::ArchiveOnly),
                    "cannot bypass ready-pair reconciliation"
                );
            }
            Self::Publish(_) => ensure!(
                matches!(state, InventoryState::Missing | InventoryState::ArchiveOnly),
                "marker appeared or destination disputed"
            ),
        }
        Ok(())
    }
}

fn read_json(bound: &Bound) -> Result<Value> {
    Ok(serde_json::from_slice(&bound.read()?)?)
}

pub(super) fn throttle_delay(attempt: u32) -> i64 {
    (30_i64 << attempt.min(5)).min(900)
}

// Each definitive 429 authorizes consideration of one more attempt. The
// next send consumes that proof durably, even if the writer dies before I/O.
// Keep the original one-shot retry.json name and transport semantics.
#[derive(Default)]
struct RetryHistory {
    attempt: u32,
    last: Option<Bound>,
    throttled: Option<Bound>,
    unconfirmed_send: bool,
}

impl RetryHistory {
    fn retry_name(&self) -> String {
        if self.attempt == 0 {
            "retry.json".into()
        } else {
            format!("retry-{}.json", self.attempt + 1)
        }
    }

    fn refusal(&self, request: &Bound, at: i64) -> Value {
        json!({"schema":"generation-supervisor-status-429-v1", "request":request,
            "send":self.last.as_ref().unwrap_or(request), "attempt":self.attempt, "at":at})
    }

    fn load(dir: &Path, request: &Bound, now: i64) -> Result<Self> {
        let mut history = Self::default();
        loop {
            let path = dir.join(format!("throttle-{}.json", history.attempt));
            history.throttled = existing(&path)?;
            if let Some(proof) = &history.throttled {
                let record = read_json(proof)?;
                let at = record["at"].as_i64().context("missing throttle time")?;
                ensure!(
                    at > 0 && record == history.refusal(request, at),
                    "foreign status throttle"
                );
                ensure!(
                    now.saturating_sub(at) >= throttle_delay(history.attempt),
                    "R2 status replacement in 429 backoff"
                );
            }
            let Some(next) = existing(&dir.join(history.retry_name()))? else {
                return Ok(history);
            };
            let record = read_json(&next)?;
            ensure!(
                record["schema"] == "generation-supervisor-status-retry-v1"
                    && record["request"] == json!(request)
                    && record["throttled"] == json!(history.throttled)
                    && (history.attempt == 0 || history.throttled.is_some()),
                "unbound status retry"
            );
            history.unconfirmed_send |=
                history.throttled.is_none() || record.get("transport") != Some(&Value::Null);
            history.last = Some(next);
            history.attempt += 1;
        }
    }
}

// A short-lived worker can finish during a 429 backoff. Only close its
// obsolete replacement if every send was definitively refused and R2 still
// has the exact prior object. Never turn an ambiguous send into a new PUT.
#[derive(Serialize, Deserialize)]
pub(super) struct Refusal {
    pub operation: StatusOperation,
    pub documents: std::collections::BTreeMap<String, String>,
    observed: i64,
    predecessor: String,
}

impl StatusOperation {
    pub(super) fn rejected_replacement(
        &self,
        dir: &Path,
        live: &LiveR2,
        status: &EpochStatus,
        previous: &OwnedStatus,
    ) -> Result<Option<Refusal>> {
        self.rejected(dir, live, status, previous)
    }

    fn rejected(
        &self,
        dir: &Path,
        client: &impl Backend,
        status: &EpochStatus,
        previous: &OwnedStatus,
    ) -> Result<Option<Refusal>> {
        private_dir(dir)?;
        self.prior(Some(previous), &Action::Publish(status))?;
        let request = existing(&dir.join("request.json"))?.context("missing status request")?;
        let history = RetryHistory::load(dir, &request, client.now())?;
        if history.throttled.is_none() {
            return Ok(None);
        }
        let intent = existing(&dir.join("intent.json"))?.context("missing status intent")?;
        ensure!(
            read_json(&request)? == json!(intent),
            "foreign refused request"
        );
        let mut documents = std::collections::BTreeMap::new();
        for entry in std::fs::read_dir(dir)? {
            let entry = entry?;
            let name = entry
                .file_name()
                .into_string()
                .map_err(|_| anyhow::anyhow!("invalid journal name"))?;
            let proof = existing(&entry.path())?.context("missing refusal journal")?;
            documents.insert(name, proof.sha256);
        }
        // load() walked every numbered retry and refusal. Extra files
        // include transport uncertainty, an acknowledgement or a result.
        ensure!(
            !history.unconfirmed_send
                && documents.len() == 3 + 2 * history.attempt as usize
                && documents.contains_key("throttle-0.json")
                && documents.get("intent.json") == Some(&intent.sha256)
                && documents.get("request.json") == Some(&request.sha256)
                && [
                    "transport.json",
                    "retry-transport.json",
                    "reply.json",
                    "result.json"
                ]
                .iter()
                .all(|key| !documents.contains_key(*key)),
            "unsettled rejected status"
        );
        let observed = client.observe(self.epoch)?;
        observed.destination.validate()?;
        Action::Publish(status).allowed(&observed.pair)?;
        let after = status.encode()?;
        ensure!(
            observed.pair.epoch == self.epoch
                && observed.status.as_ref() == Some(&previous.object)
                && read_json(&previous.receipt)?["destination"] == json!(observed.destination)
                && read_json(&intent)?
                    == json!({
                "schema":"generation-supervisor-status-intent-v1","operation":self,
                "key":status_key(self.epoch)?,"destination":observed.destination,
                "previous":previous,"after":after,"after_sha256":digest(&after),"reason":{"kind":"publish"}}),
            "different refused status or predecessor"
        );
        Ok(Some(Refusal {
            operation: self.clone(),
            documents,
            observed: client.now(),
            predecessor: previous.receipt.sha256.clone(),
        }))
    }

    fn prior(&self, old: Option<&OwnedStatus>, action: &Action<'_>) -> Result<()> {
        campaign(self.epoch)?;
        ensure!(
            self.generation > 0
                && [&self.operation_id, &self.owner, &self.origin]
                    .iter()
                    .all(|s| !s.is_empty()
                        && s.len() <= 256
                        && s.bytes()
                            .all(|b| b.is_ascii_alphanumeric() || b"._:-".contains(&b)))
                && lower_hex(&self.evidence_sha256, 64)
                && lower_hex(&self.model_sha256, 64)
                && lower_hex(&self.plan_sha256, 64)
                && self
                    .handoff_sha256
                    .as_ref()
                    .is_none_or(|v| lower_hex(v, 64)),
            "incomplete status ownership"
        );
        if let Some(new) = action.proposal() {
            new.validate(self.epoch, false)?;
        }
        if let Some(prior) = old {
            let status = prior.validated()?;
            ensure!(
                prior.epoch == self.epoch
                    && (prior.owner == self.owner
                        || (action.proposal().is_some() && self.handoff_sha256.is_some())),
                "foreign publication lacks handoff"
            );
            if let Some(next) = action.proposal() {
                ensure!(
                    status.sampled_at_utc < next.sampled_at_utc,
                    "stale or same-second publication; obtain a new sample"
                );
            }
        } else {
            ensure!(action.proposal().is_some(), "missing prior publication");
        }
        Ok(())
    }

    /// Write a new status and return the exact read-back identity. The caller
    /// must retain this receipt and resolve all earlier status effects first.
    pub fn publish(
        &self,
        dir: &Path,
        live: &LiveR2,
        status: &EpochStatus,
        previous: Option<&OwnedStatus>,
        check: impl FnMut() -> Result<()>,
    ) -> Result<OwnedStatus> {
        let b = self.apply(dir, live, previous, Action::Publish(status), check)?;
        self.owned(b)
    }

    pub(super) fn report_status(
        &self,
        dir: &Path,
        live: &LiveR2,
        status: &EpochStatus,
        previous: Option<&OwnedStatus>,
        check: impl FnMut() -> Result<()>,
        retry: &RetryCheck<'_>,
    ) -> Result<OwnedStatus> {
        let result = self.apply_checked(
            dir,
            live,
            previous,
            Action::Publish(status),
            check,
            Some(retry),
        )?;
        self.owned(result)
    }

    fn owned(&self, receipt: Bound) -> Result<OwnedStatus> {
        let record = read_json(&receipt)?;
        let owned = OwnedStatus {
            epoch: self.epoch,
            owner: self.owner.clone(),
            object: serde_json::from_value(record["object"].clone())?,
            receipt,
        };
        owned.validated()?;
        Ok(owned)
    }

    /// Re-open the exact independently accepted delivery and recheck the
    /// remote identity. Retirement may take place after local cleanup.
    pub fn retire_verified(
        &self,
        dir: &Path,
        live: &LiveR2,
        old: &OwnedStatus,
        landing: &Path,
        check: impl FnMut() -> Result<()>,
    ) -> Result<Bound> {
        let root = landing.parent().context("missing landing directory")?;
        private_dir(root)?;
        ensure!(
            landing == root.join("landing.json"),
            "not a landing receipt"
        );
        let b = existing(landing)?.context("missing durable landing")?;
        let v = read_json(&b)?;
        let d = &v["delivery"];
        let pair: Pair = serde_json::from_value(d["pair"].clone())?;
        ensure!(
            v["schema"] == "generation-supervisor-landing-v1"
                && v["epoch"] == self.epoch
                && d["destination"] == json!(live.destination)
                && d["epoch"] == self.epoch
                && v["identity"] == digest(&serde_json::to_vec(&json!([live.destination, pair]))?)
                && pair.classify()?.state == InventoryState::ReadyPair
                && pair.epoch == self.epoch,
            "wrong landing"
        );
        let plan: Bound = serde_json::from_value(v["plan"].clone())?;
        let op: SupervisorPlan = serde_json::from_value(read_json(&plan)?["plan"].clone())?;
        ensure!(
            plan.path == root.join("plan.json")
                && op.generation == v["writer_generation"]
                && v["attempt_id"] == op.attempt_id
                && v["operation_id"] == op.operation_id
                && op.delivery.epoch == self.epoch
                && op.destination == live.destination,
            "unbound landing"
        );
        let mut playback = false;
        let mut readback = false;
        for event in v["events"].as_array().context("landing events")? {
            let e: Bound = serde_json::from_value(event.clone())?;
            let body = read_json(&e)?;
            ensure!(
                e.path.parent() == Some(root) && body["plan_sha256"] == plan.sha256,
                "foreign landing event"
            );
            if body["event"] == "playback-verified" && body["detail"] == d["remote"] {
                playback = true;
            }
            if body["event"] == "bytes-verified" && body["detail"]["sha256"] == op.archive_sha256 {
                readback = true;
            }
        }
        ensure!(playback && readback, "missing landing timeline");
        let receipt: Bound = serde_json::from_value(d["receipt"].clone())?;
        let r = parse_archive_receipt(&receipt.read()?, self.epoch)?;
        super::promotion::verify_remote(&r, &pair)?;
        let local: Bound = serde_json::from_value(d["local"].clone())?;
        ensure!(
            r.archive_sha256 == op.archive_sha256
                && r.archive_length == op.archive_length
                && json!(r.current_reader_playback) == d["remote"],
            "different archive"
        );
        let playback_dir = r
            .current_reader_playback
            .path
            .parent()
            .context("acceptance parent")?;
        ensure!(
            local.path == playback_dir.join("local-acceptance.json"),
            "wrong local evidence"
        );
        super::promotion::validate_acceptances(
            &op.delivery,
            &r,
            &read_json(&r.current_reader_playback)?,
            playback_dir,
            &read_json(&local)?,
        )?;
        self.apply(dir, live, Some(old), Action::Ready(&b, &pair), check)
    }

    /// The caller checks a complete cross-host negative census *each time*
    /// check runs, including recovery. Losing contact never permits deletion.
    pub fn retire_inactive(
        &self,
        dir: &Path,
        live: &LiveR2,
        old: &OwnedStatus,
        terminal: &Bound,
        drain: &Bound,
        check: impl FnMut() -> Result<()>,
    ) -> Result<Bound> {
        self.apply(
            dir,
            live,
            Some(old),
            Action::Inactive(terminal, drain),
            check,
        )
    }

    fn apply(
        &self,
        dir: &Path,
        client: &impl Backend,
        previous: Option<&OwnedStatus>,
        action: Action<'_>,
        check: impl FnMut() -> Result<()>,
    ) -> Result<Bound> {
        self.apply_checked(dir, client, previous, action, check, None)
    }

    fn apply_checked(
        &self,
        dir: &Path,
        client: &impl Backend,
        previous: Option<&OwnedStatus>,
        action: Action<'_>,
        mut check: impl FnMut() -> Result<()>,
        retry: Option<&RetryCheck<'_>>,
    ) -> Result<Bound> {
        private_dir(dir)?;
        self.prior(previous, &action)?;
        check()?;
        let n = self.epoch;
        let before = previous.map(|o| &o.object);
        let after = action.proposal().map(EpochStatus::encode).transpose()?;
        let sent = existing(&dir.join("request.json"))?;
        let mut history = if let Some(request) = &sent {
            RetryHistory::load(dir, request, client.now())?
        } else {
            ensure!(
                existing(&dir.join("retry.json"))?.is_none()
                    && existing(&dir.join("throttle-0.json"))?.is_none(),
                "missing original status request"
            );
            RetryHistory::default()
        };
        let initial = client.observe(n)?;
        initial.destination.validate()?;
        ensure!(initial.pair.epoch == n, "wrong observation epoch");
        if let Some(old) = previous {
            let owned = read_json(&old.receipt)?;
            if owned["schema"] == "generation-supervisor-status-publication-v1" {
                ensure!(
                    owned["destination"] == json!(initial.destination)
                        && owned["operation"]["generation"]
                            .as_u64()
                            .is_some_and(|g| g <= self.generation),
                    "foreign status generation"
                );
                if let Some(next) = action.proposal() {
                    let prior = old.validated()?;
                    if owned["operation"]["origin"] == self.origin {
                        ensure!(
                            next.elapsed_execution_millis >= prior.elapsed_execution_millis,
                            "origin clock regressed"
                        );
                    } else {
                        ensure!(
                            self.handoff_sha256.is_some(),
                            "origin changed without handoff"
                        );
                    }
                }
            }
        }
        let intent_bytes = serde_json::to_vec(&json!({
            "schema":"generation-supervisor-status-intent-v1","operation":self,"key":status_key(n)?,
            "destination":initial.destination,"previous":previous,"after":after,"after_sha256":after.as_ref().map(|v|digest(v)),"reason":action.reason()
        }))?;
        let pending = existing(&dir.join("intent.json"))?;
        if pending.is_none() {
            action.allowed(&initial.pair)?;
            ensure!(
                initial.status.as_ref() == before,
                "status conflict, missing owned version or unexplained absence"
            );
        }
        let intent = commit(dir, "intent.json", &intent_bytes)?;
        if let Some(done) = existing(&dir.join("result.json"))? {
            let d = read_json(&done)?;
            ensure!(
                d["intent"] == json!(intent)
                    && d["object"] == json!(initial.status)
                    && d["operation"] == json!(self),
                "different result during recovery"
            );
            if after.is_none() {
                action.allowed(&initial.pair)?;
            }
            check()?;
            return Ok(done);
        }

        let current = client.observe(n)?;
        ensure!(
            current.destination == initial.destination && current.pair.epoch == n,
            "destination changed"
        );
        check()?;
        let recovered = current.status.as_ref().map(|o| &o.bytes) == after.as_ref();
        let mut acknowledgement = None;
        if recovered {
            let sent = sent.context("unexplained absence or unowned matching bytes")?;
            ensure!(read_json(&sent)? == json!(intent), "foreign request");
        } else {
            action.allowed(&current.pair)?;
            ensure!(
                current.status.as_ref() == before,
                "conditional version changed"
            );
            let uncertain = existing(&dir.join("transport.json"))?;
            let reply = existing(&dir.join("reply.json"))?;
            ensure!(
                reply.is_none()
                    && existing(&dir.join("retry-transport.json"))?.is_none()
                    && (history.last.is_none() || history.throttled.is_some()),
                "status send already recorded; authenticate outcome"
            );
            // Only the controller tracks an unsent request in SQLite and
            // revalidates the worker before resuming it. Check that claim
            // before journaling a potential PUT. Keep the direct caller's
            // one-shot fence and never roll back a consumed retry.
            let new_report = sent.is_none() && retry.is_some() && action.proposal().is_some();
            let request = if let Some(request) = sent {
                let authorize =
                    retry.context("unresolved status request, recheck operation before retry")?;
                let old = previous.context("cannot retry status creation")?;
                let sample = action
                    .proposal()
                    .context("cannot retry status retirement")?;
                let transfer = old.owner != self.owner;
                let repair = self.owner.starts_with("repair:") || old.owner.starts_with("repair:");
                let promoted = transfer && !repair;
                // A cross-invocation PUT requires definitive refusals for
                // every send. A handoff digest alone never permits a retry.
                ensure!(
                    (if transfer {
                        self.handoff_sha256.is_some()
                            && history.throttled.is_some()
                            && !history.unconfirmed_send
                            && uncertain.is_none()
                            && (repair
                                || (lower_hex(&old.owner, 32)
                                    && lower_hex(&self.owner, 32)
                                    && self.origin == self.owner
                                    && old.validated()?.phase == StatusPhase::Replay
                                    && sample.phase != StatusPhase::Replay))
                    } else {
                        self.handoff_sha256.is_none()
                    }) && initial.status.as_ref() == before
                        && initial.pair == current.pair
                        && read_json(&request)? == json!(intent),
                    "not an unchanged, owned status replacement"
                );
                action.allowed(&initial.pair)?;
                if let Some(proof) = &uncertain {
                    ensure!(
                        read_json(proof)? == json!(request)
                            && (history.last.is_some() || history.throttled.is_none()),
                        "foreign transport outcome"
                    );
                }
                let generation = match authorize(
                    &request,
                    uncertain.is_some() || history.throttled.is_some(),
                )? {
                    RetryWriter::Existing(g) if !promoted => g,
                    RetryWriter::PromotedDiagnostic(g) if promoted && g == self.generation => g,
                    _ => anyhow::bail!("wrong status handoff authority"),
                };
                ensure!(generation >= self.generation, "stale status retry writer");
                let record = json!({"schema":"generation-supervisor-status-retry-v1",
                    "request":request,"transport":uncertain,"writer_generation":generation,
                    "throttled":history.throttled});
                history.last = Some(commit(
                    dir,
                    &history.retry_name(),
                    &serde_json::to_vec(&record)?,
                )?);
                history.attempt += 1;
                request
            } else {
                ensure!(uncertain.is_none(), "unexpected status transport record");
                if new_report {
                    check()?;
                }
                commit(dir, "request.json", &serde_json::to_vec(&intent)?)?
            };
            if !new_report {
                check()?;
            }
            let result = match client.change(n, before, action.proposal()) {
                Ok(value) => value,
                Err(err) => {
                    if err.is::<live::StatusThrottled>() {
                        let name = format!("throttle-{}.json", history.attempt);
                        let refusal = history.refusal(&request, client.now());
                        commit(dir, &name, &serde_json::to_vec(&refusal)?)?;
                    } else if err.is::<live::TransportUncertain>()
                        || (err.is::<live::ReplacementUncertain>()
                            && action.proposal().is_some()
                            && self.handoff_sha256.is_none()
                            && previous.is_some_and(|old| old.owner == self.owner))
                    {
                        // The original bytes and If-Match are bound by the intent.
                        // An uncertain reply consumes the same single retry as a
                        // disconnected transport, even if that retry also fails.
                        let name = if history.last.is_some() {
                            "retry-transport.json"
                        } else {
                            "transport.json"
                        };
                        commit(dir, name, &serde_json::to_vec(&request)?)?;
                    }
                    return Err(err);
                }
            };
            commit(dir, "reply.json", &serde_json::to_vec(&result)?)?;
            acknowledgement = Some(result);
        }
        let observed = client.observe(n)?;
        ensure!(
            observed.destination == initial.destination
                && observed.pair.epoch == n
                && observed.status.as_ref().map(|o| &o.bytes) == after.as_ref(),
            "authenticated readback differs"
        );
        if let Some(object) = &observed.status {
            object.validate(STATUS_LIMIT)?;
        }
        if acknowledgement.is_none() {
            acknowledgement = existing(&dir.join("reply.json"))?
                .map(|r| serde_json::from_slice(&r.read()?).map_err(anyhow::Error::from))
                .transpose()?;
        }
        if let Some(tag) = &acknowledgement {
            ensure!(
                tag.as_ref() == observed.status.as_ref().map(|o| &o.etag),
                "readback ETag differs"
            );
        }
        check()?;
        if after.is_none() {
            action.allowed(&observed.pair)?;
        }
        let data = serde_json::to_vec(&json!({
            "schema": if after.is_some(){"generation-supervisor-status-publication-v1"}else{"generation-supervisor-status-retirement-v1"},
            "intent":intent,"owner":self.owner,"operation":self,"epoch":n,"key":status_key(n)?,
            "bucket":BUCKET,"destination":observed.destination,"previous_etag":before.map(|o|&o.etag),
            "object":observed.status,"readback_sha256":after.as_ref().map(|v|digest(v)),
            "retry":history.last,"request_journaled":true,"response_definitive":acknowledgement.is_some(),"recovered":recovered,
            "authenticated_readback":true,"marker_observed":observed.pair.checksum.is_some(),
            "verified_at_utc":chrono::Utc::now().to_rfc3339()
        }))?;
        commit(dir, "result.json", &data)
    }
}

#[cfg(test)]
pub(super) mod tests {
    use super::super::tests::{dest, head, object, status, tmp};
    use super::*;
    use std::cell::{Cell, RefCell};

    // Private disposable store. The mutation interface has no archive key.
    struct Disposable {
        row: RefCell<Observation>,
        clock: Cell<i64>,
        throttled: Cell<bool>,
        writes: Cell<u32>,
        reads: Cell<u32>,
        disconnect: Cell<bool>,
        server_error: Cell<Option<(u16, bool)>>,
        lost: Cell<bool>,
        unsupported: Cell<bool>,
        race: Cell<bool>,
    }
    impl Disposable {
        fn empty() -> Self {
            Self {
                row: RefCell::new(Observation {
                    destination: dest(),
                    pair: Pair {
                        epoch: 227,
                        archive: None,
                        checksum: None,
                    },
                    status: None,
                }),
                clock: Cell::new(1_000),
                throttled: Cell::new(false),
                reads: Cell::new(0),
                writes: Cell::new(0),
                disconnect: Cell::new(false),
                server_error: Cell::new(None),
                lost: Cell::new(false),
                unsupported: Cell::new(false),
                race: Cell::new(false),
            }
        }
    }
    impl Backend for Disposable {
        fn now(&self) -> i64 {
            self.clock.get()
        }
        fn observe(&self, n: u64) -> Result<Observation> {
            self.reads.set(self.reads.get() + 1);
            let row = self.row.borrow();
            ensure!(row.pair.epoch == n);
            Ok(row.clone())
        }
        fn change(
            &self,
            n: u64,
            before: Option<&Object>,
            after: Option<&EpochStatus>,
        ) -> Result<Option<String>> {
            if self.disconnect.replace(false) {
                return Err(live::TransportUncertain.into());
            }
            ensure!(!self.unsupported.get(), "unsupported conditional mutation");
            let mut row = self.row.borrow_mut();
            ensure!(n == row.pair.epoch && (after.is_some() || before.is_some()));
            if self.race.replace(false) {
                row.status = Some(object(b"other writer".to_vec()));
            }
            ensure!(row.status.as_ref() == before, "precondition failed");
            if after.is_some() {
                ensure!(row.pair.checksum.is_none(), "late status");
            }
            if self.throttled.get() && before.is_some() && after.is_some() {
                return Err(live::StatusThrottled.into());
            }
            let server_error = self.server_error.take();
            if let Some((code, false)) = server_error {
                return Err(live::uncertain_replacement(code).unwrap().into());
            }
            self.writes.set(self.writes.get() + 1);
            row.status = after.map(|s| s.encode().map(object)).transpose()?;
            if let Some((code, true)) = server_error {
                return Err(live::uncertain_replacement(code).unwrap().into());
            }
            if self.lost.replace(false) {
                return Err(live::TransportUncertain.into());
            }
            Ok(row.status.as_ref().map(|o| o.etag.clone()))
        }
    }
    fn op(seq: u64) -> StatusOperation {
        StatusOperation {
            epoch: 227,
            owner: "a".repeat(32),
            origin: "a".repeat(32),
            generation: 2,
            operation_id: seq.to_string(),
            evidence_sha256: "1".repeat(64),
            model_sha256: "2".repeat(64),
            plan_sha256: "3".repeat(64),
            handoff_sha256: None,
        }
    }
    fn put(
        d: &Path,
        b: &Disposable,
        op: &StatusOperation,
        s: &EpochStatus,
        old: Option<&OwnedStatus>,
    ) -> Result<OwnedStatus> {
        op.owned(op.apply(d, b, old, Action::Publish(s), || Ok(()))?)
    }
    fn replacement() -> EpochStatus {
        let mut sample = status();
        sample.sampled_at_utc = "2026-12-13T21:00:02Z".into();
        sample.elapsed_execution_millis += 2000;
        sample.jet_size_bytes += 33;
        sample
    }

    pub(in crate::r2) fn replace_in_memory(
        dir: &Path,
        op: &StatusOperation,
        sample: &EpochStatus,
        old: &OwnedStatus,
    ) -> Result<OwnedStatus> {
        let b = Disposable::empty();
        b.row.borrow_mut().pair.epoch = op.epoch;
        b.row.borrow_mut().status = Some(old.object.clone());
        put(dir, &b, op, sample, Some(old))
    }

    pub(in crate::r2) fn refused_handoff(dir: &Path, old: &OwnedStatus) -> Result<Refusal> {
        let b = Disposable::empty();
        b.row.borrow_mut().pair.epoch = old.epoch;
        b.row.borrow_mut().status = Some(old.object.clone());
        let mut next = op(2);
        next.epoch = old.epoch;
        next.operation_id = dir.file_name().unwrap().to_string_lossy().into_owned();
        next.owner = format!("repair:{}", "1".repeat(64));
        next.origin = next.owner.clone();
        next.handoff_sha256 = Some("2".repeat(64));
        let start = old.validated()?.landing()?;
        let sample = EpochStatus::measured(
            old.epoch,
            0,
            start,
            start + chrono::Duration::seconds(60),
            start + chrono::Duration::seconds(660),
            StatusPhase::Verification,
        )?;
        let send = || {
            next.apply_checked(
                dir,
                &b,
                Some(old),
                Action::Publish(&sample),
                || Ok(()),
                Some(&|_, _| Ok(RetryWriter::Existing(2))),
            )
        };
        b.throttled.set(true);
        assert!(send().unwrap_err().is::<live::StatusThrottled>());
        b.clock.set(1030);
        assert!(send().unwrap_err().is::<live::StatusThrottled>());
        assert!(next.rejected(dir, &b, &sample, old).is_err());
        b.clock.set(1090);
        let proof = next.rejected(dir, &b, &sample, old)?.unwrap();
        assert_eq!(proof.documents.len(), 5);
        assert_eq!(b.writes.get(), 0);
        Ok(proof)
    }

    #[test]
    fn repair_handoff_in_either_direction_can_retry_only_a_bound_throttle() -> Result<()> {
        for (incoming, throttle) in [(true, true), (true, false), (false, true), (false, false)] {
            let create = tmp();
            let replace = tmp();
            let b = Disposable::empty();
            let mut prior = op(1);
            let mut repair = op(2);
            let ticket = if incoming { &mut repair } else { &mut prior };
            ticket.owner = format!("repair:{}", "1".repeat(64));
            ticket.origin = ticket.owner.clone();
            let old = put(create.path(), &b, &prior, &status(), None)?;
            repair.handoff_sha256 = Some("2".repeat(64));
            let mut sample = replacement();
            sample.phase = StatusPhase::Verification;
            let send = || {
                repair.apply_checked(
                    replace.path(),
                    &b,
                    Some(&old),
                    Action::Publish(&sample),
                    || Ok(()),
                    Some(&|_, journaled| {
                        ensure!(journaled);
                        Ok(RetryWriter::Existing(2))
                    }),
                )
            };
            b.throttled.set(throttle);
            b.disconnect.set(!throttle);
            assert!(send().is_err());
            b.throttled.set(false);
            assert!(send().is_err());
            b.clock.set(1030);
            let closed = || repair.rejected(replace.path(), &b, &sample, &old);
            if throttle {
                assert_eq!(closed()?.unwrap().documents.len(), 3);
                let prior = b.row.borrow_mut().status.replace(object(b"other".to_vec()));
                assert!(closed().is_err());
                b.row.borrow_mut().status = prior;
                let mut foreign = sample.clone();
                foreign.jet_size_bytes += 1;
                assert!(repair.rejected(replace.path(), &b, &foreign, &old).is_err());
            } else {
                assert!(closed()?.is_none());
            }
            assert_eq!(send().is_ok(), throttle);
            assert!(closed()?.is_none());
            assert_eq!(b.writes.get(), if throttle { 2 } else { 1 });
        }
        Ok(())
    }

    #[test]
    fn promoted_diagnostic_retries_only_an_unambiguous_throttle() -> Result<()> {
        for fault in 0..10 {
            let create = tmp();
            let replace = tmp();
            let d = replace.path();
            let b = Disposable::empty();
            let old = put(create.path(), &b, &op(1), &status(), None)?;
            let mut next = op(2);
            next.owner = "b".repeat(32);
            next.origin = next.owner.clone();
            next.handoff_sha256 = Some("4".repeat(64));
            let mut sample = replacement();
            if fault != 8 {
                sample.phase = StatusPhase::Verification;
            }
            let send = || {
                next.apply_checked(
                    d,
                    &b,
                    Some(&old),
                    Action::Publish(&sample),
                    || Ok(()),
                    Some(&|_, journaled| {
                        ensure!(journaled);
                        Ok(match fault {
                            1 => RetryWriter::Existing(2),
                            2 => RetryWriter::PromotedDiagnostic(3),
                            _ => RetryWriter::PromotedDiagnostic(2),
                        })
                    }),
                )
            };
            b.throttled.set(fault != 3 && fault != 4);
            b.disconnect.set(fault == 3);
            if fault == 4 {
                b.server_error.set(Some((503, false)));
            }
            assert!(send().is_err());
            b.throttled.set(false);
            assert!(send().is_err());
            b.clock.set(1030);
            assert!(!d.join("retry.json").exists());
            match fault {
                5 => b.row.borrow_mut().status.as_mut().unwrap().etag = "changed".into(),
                6 => {
                    let request = existing(&d.join("request.json"))?.unwrap();
                    commit(d, "transport.json", &serde_json::to_vec(&request)?)?;
                }
                7 => {
                    b.row.borrow_mut().pair.checksum =
                        Some(object(checksum_bytes(227, &"a".repeat(64))?))
                }
                9 => b.disconnect.set(true),
                _ => (),
            }
            if fault == 0 {
                assert_eq!(
                    next.rejected(d, &b, &sample, &old)?
                        .unwrap()
                        .documents
                        .len(),
                    3
                );
                let done = send()?;
                assert_eq!(next.owned(done.clone())?.validated()?, sample);
                assert_eq!(send()?, done);
                assert_eq!(b.writes.get(), 2);
            } else {
                assert!(send().is_err());
                assert!(send().is_err());
                assert_eq!(b.writes.get(), 1);
                assert_eq!(d.join("retry.json").exists(), fault == 9);
                if matches!(fault, 3..=7 | 9) {
                    assert!(!matches!(next.rejected(d, &b, &sample, &old), Ok(Some(_))));
                }
            }
        }
        Ok(())
    }

    #[test]
    fn rejected_handoff_before_send_never_leaves_an_uncertain_request() -> Result<()> {
        let create = tmp();
        let replace = tmp();
        let b = Disposable::empty();
        let old = put(create.path(), &b, &op(1), &status(), None)?;
        let mut handoff = op(2);
        handoff.owner = "b".repeat(32);
        handoff.origin = handoff.owner.clone();
        handoff.handoff_sha256 = Some("4".repeat(64));
        let mut checks = 0;
        let dir = replace.path();
        let sample = replacement();
        let send = |check: &mut dyn FnMut() -> Result<()>| {
            handoff.apply_checked(
                dir,
                &b,
                Some(&old),
                Action::Publish(&sample),
                check,
                Some(&|_, _| panic!("an unsent report must not consume a retry")),
            )
        };
        let changed = send(&mut || {
            checks += 1;
            ensure!(checks != 3, "worker exited");
            Ok(())
        });
        assert_eq!(changed.unwrap_err().to_string(), "worker exited");
        assert!(dir.join("intent.json").is_file());
        assert!(!dir.join("request.json").exists());
        assert_eq!(b.writes.get(), 1);
        assert!(send(&mut || anyhow::bail!("still fenced")).is_err());
        assert_eq!(b.writes.get(), 1);
        let done = send(&mut || Ok(()))?;
        assert_eq!(handoff.owned(done)?.validated()?, sample);
        assert_eq!(b.writes.get(), 2);
        Ok(())
    }

    #[test]
    fn obsolete_same_owner_update_needs_definitive_refusal_and_exact_predecessor() -> Result<()> {
        for uncertain in [false, true] {
            let create = tmp();
            let replace = tmp();
            let d = replace.path();
            let b = Disposable::empty();
            let old = put(create.path(), &b, &op(1), &status(), None)?;
            let next = op(2);
            let sample = replacement();
            b.throttled.set(!uncertain);
            b.disconnect.set(uncertain);
            assert!(put(d, &b, &next, &sample, Some(&old)).is_err());
            let close = || next.rejected(d, &b, &sample, &old);
            if uncertain {
                assert!(close()?.is_none());
            } else {
                assert!(close().is_err());
                b.clock.set(1030);
                assert_eq!(close()?.unwrap().documents.len(), 3);
                b.row.borrow_mut().status.as_mut().unwrap().etag = "changed".into();
                assert!(close().is_err());
            }
            assert_eq!(b.writes.get(), 1);
        }
        Ok(())
    }

    #[test]
    fn durable_429_backoff_doubles_rechecks_and_recovers_once() -> Result<()> {
        let create = tmp();
        let replace = tmp();
        let b = Disposable::empty();
        let old = put(create.path(), &b, &op(1), &status(), None)?;
        let d = replace.path();
        let sample = replacement();
        let approvals = Cell::new(0);
        let authorize = |request: &Bound, journaled: bool| {
            assert!(journaled);
            assert_eq!(request, &existing(&d.join("request.json"))?.unwrap());
            approvals.set(approvals.get() + 1);
            Ok(RetryWriter::Existing(2))
        };
        let send = || {
            op(2).apply_checked(
                d,
                &b,
                Some(&old),
                Action::Publish(&sample),
                || Ok(()),
                Some(&authorize),
            )
        };
        b.throttled.set(true);
        for (attempt, delay) in [30, 60, 120, 240, 480, 900, 900].into_iter().enumerate() {
            assert!(send().unwrap_err().is::<live::StatusThrottled>());
            let proof = existing(&d.join(format!("throttle-{attempt}.json")))?.unwrap();
            let record = read_json(&proof)?;
            assert_eq!(record["attempt"], attempt);
            let reads = b.reads.get();
            b.clock.set(b.now() + delay - 1);
            assert!(send().unwrap_err().to_string().contains("429 backoff"));
            assert_eq!(b.reads.get(), reads);
            assert_eq!(approvals.get(), attempt);
            assert_eq!(b.writes.get(), 1);
            b.clock.set(b.now() + 1);
        }
        b.throttled.set(false);
        let done = send()?;
        assert_eq!(op(2).owned(done.clone())?.validated()?, sample);
        assert_eq!(send()?, done);
        assert_eq!((b.writes.get(), approvals.get()), (2, 7));
        Ok(())
    }

    #[test]
    fn a_throttle_cannot_override_a_conflict_or_reuse_a_consumed_send() -> Result<()> {
        for fault in 0..6 {
            let create = tmp();
            let replace = tmp();
            let b = Disposable::empty();
            let old = put(create.path(), &b, &op(1), &status(), None)?;
            let d = replace.path();
            let sample = replacement();
            b.throttled.set(true);
            assert!(put(d, &b, &op(2), &sample, Some(&old)).is_err());
            b.clock.set(b.now() + 30);
            b.throttled.set(false);
            match fault {
                0 => b.row.borrow_mut().status.as_mut().unwrap().etag = "different".into(),
                1 => {
                    b.row.borrow_mut().pair.checksum =
                        Some(object(checksum_bytes(227, &"a".repeat(64))?))
                }
                2 => b.disconnect.set(true),
                3 => b.unsupported.set(true),
                4 => {
                    let request = existing(&d.join("request.json"))?.unwrap();
                    commit(d, "transport.json", &serde_json::to_vec(&request)?)?;
                }
                _ => (),
            }
            let permit = |_: &Bound, _: bool| {
                ensure!(fault != 5, "no longer live");
                Ok(RetryWriter::Existing(2))
            };
            let send = || {
                op(2).apply_checked(
                    d,
                    &b,
                    Some(&old),
                    Action::Publish(&sample),
                    || Ok(()),
                    Some(&permit),
                )
            };
            assert!(send().is_err());
            assert_eq!(d.join("retry.json").exists(), matches!(fault, 2 | 3));
            b.unsupported.set(false);
            b.clock.set(b.now() + 3600);
            assert!(send().is_err());
            assert_eq!(b.writes.get(), 1);
        }
        Ok(())
    }

    #[test]
    fn ambiguous_server_reply_never_duplicates_an_applied_replacement() -> Result<()> {
        for code in [403, 409, 412, 429, 501, 505] {
            assert!(live::uncertain_replacement(code).is_none());
        }
        for code in [500, 502, 503, 504] {
            for (committed, repeat) in [(true, false), (false, false), (false, true)] {
                let create = tmp();
                let replace = tmp();
                let b = Disposable::empty();
                let mut first = op(1);
                first.owner = format!("repair:{}", "1".repeat(64));
                first.origin = first.owner.clone();
                let old = put(create.path(), &b, &first, &status(), None)?;
                let mut next = first.clone();
                next.operation_id = "2".to_string();
                let sample = replacement();
                let d = replace.path();
                b.server_error.set(Some((code, committed)));
                assert!(
                    put(d, &b, &next, &sample, Some(&old))
                        .unwrap_err()
                        .is::<live::ReplacementUncertain>()
                );
                let req = existing(&d.join("request.json"))?.unwrap();
                assert_eq!(
                    read_json(&existing(&d.join("transport.json"))?.unwrap())?,
                    json!(req)
                );
                let attempts = Cell::new(0);
                let permit = |r: &Bound, proof: bool| {
                    assert!(proof && r == &req && !committed);
                    attempts.set(attempts.get() + 1);
                    Ok(RetryWriter::Existing(next.generation))
                };
                let send = || {
                    next.apply_checked(
                        d,
                        &b,
                        Some(&old),
                        Action::Publish(&sample),
                        || Ok(()),
                        Some(&permit),
                    )
                };
                if repeat {
                    b.server_error.set(Some((code, false)));
                    assert!(send().unwrap_err().is::<live::ReplacementUncertain>());
                    assert!(d.join("retry-transport.json").exists());
                    assert!(send().is_err());
                    assert_eq!(b.writes.get(), 1);
                } else {
                    let done = send()?;
                    assert_eq!(done, send()?);
                    let proof = read_json(&done)?;
                    assert_eq!(proof["authenticated_readback"], true);
                    assert_eq!(proof["recovered"], committed);
                    assert_eq!(proof["retry"].is_null(), committed);
                    assert_eq!(next.owned(done)?.validated()?, sample);
                    assert_eq!(b.writes.get(), 2);
                }
                assert_eq!(attempts.get(), u32::from(!committed));
            }
        }
        Ok(())
    }

    #[test]
    fn server_errors_do_not_journal_a_create_or_handoff_for_retry() -> Result<()> {
        let create = tmp();
        let b = Disposable::empty();
        b.server_error.set(Some((500, false)));
        assert!(
            put(create.path(), &b, &op(1), &status(), None)
                .unwrap_err()
                .is::<live::ReplacementUncertain>()
        );
        assert!(!create.path().join("transport.json").exists());
        let initial = tmp();
        let old = put(initial.path(), &b, &op(1), &status(), None)?;
        let mut next = op(2);
        next.owner = format!("repair:{}", "1".repeat(64));
        next.origin = next.owner.clone();
        next.handoff_sha256 = Some("2".repeat(64));
        let replace = tmp();
        let mut sample = replacement();
        sample.phase = StatusPhase::Verification;
        b.server_error.set(Some((503, false)));
        assert!(
            put(replace.path(), &b, &next, &sample, Some(&old))
                .unwrap_err()
                .is::<live::ReplacementUncertain>()
        );
        assert!(!replace.path().join("transport.json").exists());
        assert_eq!(b.writes.get(), 1);
        Ok(())
    }

    #[test]
    fn uncertain_replacement_retries_once_and_recovers_a_lost_response() -> Result<()> {
        for lost in [false, true] {
            let create = tmp();
            let replace = tmp();
            let b = Disposable::empty();
            let old = put(create.path(), &b, &op(1), &status(), None)?;
            let d = replace.path();
            let s = replacement();
            b.disconnect.set(true);
            assert!(
                put(d, &b, &op(2), &s, Some(&old))
                    .unwrap_err()
                    .is::<live::TransportUncertain>()
            );
            assert_eq!(b.writes.get(), 1);
            let request = existing(&d.join("request.json"))?.unwrap();
            let transport = existing(&d.join("transport.json"))?.unwrap();
            assert_eq!(read_json(&transport)?, json!(request));
            // Plain observation without the reporter's live claim is insufficient.
            assert!(put(d, &b, &op(2), &s, Some(&old)).is_err());
            let requests = Cell::new(0);
            let retry = |r: &Bound, proof: bool| {
                assert!(proof && r == &request);
                requests.set(requests.get() + 1);
                Ok(RetryWriter::Existing(2))
            };
            let send = || {
                op(2).apply_checked(
                    d,
                    &b,
                    Some(&old),
                    Action::Publish(&s),
                    || Ok(()),
                    Some(&retry),
                )
            };
            b.lost.set(lost);
            if lost {
                assert!(send().unwrap_err().is::<live::TransportUncertain>());
            }
            let done = send()?;
            assert_eq!(done, send()?);
            let result = read_json(&done)?;
            assert_eq!(result["authenticated_readback"], true);
            assert_eq!(result["recovered"], lost);
            assert_eq!(result["response_definitive"], !lost);
            let retry: Bound = serde_json::from_value(result["retry"].clone())?;
            let audit = read_json(&retry)?;
            assert_eq!(audit["request"], json!(request));
            assert_eq!(audit["writer_generation"], 2);
            assert_eq!(audit["transport"], json!(transport));
            assert_eq!(op(2).owned(done)?.validated()?, s);
            assert_eq!((requests.get(), b.writes.get()), (1, 2));
            request.verify()?;
        }
        Ok(())
    }

    #[test]
    fn retry_preserves_preconditions_and_cannot_send_a_third_time() -> Result<()> {
        for fault in 0..12 {
            let create = tmp();
            let replace = tmp();
            let b = Disposable::empty();
            let old = put(create.path(), &b, &op(1), &status(), None)?;
            let d = replace.path();
            let s = replacement();
            b.disconnect.set(fault != 0);
            b.unsupported.set(fault == 0);
            assert!(put(d, &b, &op(2), &s, Some(&old)).is_err());
            b.unsupported.set(false);
            let retry = |_: &Bound, proof: bool| {
                ensure!(proof && fault != 1, "no valid retry authorization");
                Ok(RetryWriter::Existing(if fault == 2 { 1 } else { 2 }))
            };
            match fault {
                3 => b.row.borrow_mut().status.as_mut().unwrap().version = Some("other".into()),
                4 => b.row.borrow_mut().status.as_mut().unwrap().etag = "different".into(),
                5 => b.row.borrow_mut().status.as_mut().unwrap().bytes.push(0),
                6 => {
                    b.row.borrow_mut().pair.checksum =
                        Some(object(checksum_bytes(227, &"d".repeat(64))?))
                }
                7 => b.disconnect.set(true),
                8 => b.race.set(true),
                9 => b.unsupported.set(true),
                10 => {
                    commit(d, "reply.json", br#""previous""#)?;
                }
                _ => (),
            }
            let mut count = 0;
            let mut check = || {
                count += 1;
                ensure!(
                    fault != 11 || count != 3,
                    "claim changed after recording retry"
                );
                Ok(())
            };
            assert!(
                op(2)
                    .apply_checked(
                        d,
                        &b,
                        Some(&old),
                        Action::Publish(&s),
                        &mut check,
                        Some(&retry)
                    )
                    .is_err()
            );
            b.unsupported.set(false);
            if matches!(fault, 7..=9 | 11) {
                assert!(d.join("retry.json").is_file());
                b.row.borrow_mut().status = Some(old.object.clone());
                assert!(
                    op(2)
                        .apply_checked(
                            d,
                            &b,
                            Some(&old),
                            Action::Publish(&s),
                            || Ok(()),
                            Some(&retry)
                        )
                        .is_err()
                );
            } else {
                assert!(!d.join("retry.json").exists());
            }
            assert_eq!(b.writes.get(), 1);
        }
        Ok(())
    }

    #[test]
    fn transport_error_never_reissues_create_or_delete() -> Result<()> {
        let b = Disposable::empty();
        let create = tmp();
        let permit =
            |_: &Bound, _: bool| -> Result<RetryWriter> { panic!("must not request retry") };
        let put_new = || {
            op(1).apply_checked(
                create.path(),
                &b,
                None,
                Action::Publish(&status()),
                || Ok(()),
                Some(&permit),
            )
        };
        b.disconnect.set(true);
        assert!(put_new().is_err());
        assert!(put_new().is_err());
        let good = tmp();
        let old = put(good.path(), &b, &op(2), &status(), None)?;
        let d = tmp();
        let drain = commit(d.path(), "drain.json", b"drain")?;
        let terminal = commit(d.path(), "terminal.json", b"terminal")?;
        let delete = || {
            op(3).apply_checked(
                d.path(),
                &b,
                Some(&old),
                Action::Inactive(&terminal, &drain),
                || Ok(()),
                Some(&permit),
            )
        };
        b.disconnect.set(true);
        assert!(delete().is_err());
        assert!(delete().is_err());
        assert_eq!(b.writes.get(), 1);
        Ok(())
    }

    #[test]
    fn disposable_publication_succession_lost_ack_and_verified_retirement() -> Result<()> {
        let create = tmp();
        let replace = tmp();
        let retire = tmp();
        let bucket = Disposable::empty();
        let s = status();
        bucket.lost.set(true);
        assert!(put(create.path(), &bucket, &op(1), &s, None).is_err());
        let first = put(create.path(), &bucket, &op(1), &s, None)?;
        assert_eq!(read_json(&first.receipt)?["response_definitive"], false);
        assert_eq!(first, put(create.path(), &bucket, &op(1), &s, None)?);
        let mut next = op(2);
        assert!(put(replace.path(), &bucket, &next, &s, Some(&first)).is_err());
        let mut upload = s.clone();
        upload.sampled_at_utc = "2026-12-13T21:00:01Z".into();
        upload.phase = StatusPhase::Upload;
        upload.elapsed_execution_millis += 1000;
        next.owner = "b".repeat(32);
        assert!(put(replace.path(), &bucket, &next, &upload, Some(&first)).is_err());
        next.handoff_sha256 = Some("4".repeat(64));
        let owned = put(replace.path(), &bucket, &next, &upload, Some(&first))?;
        assert_eq!(owned.validated()?, upload);
        assert_eq!(bucket.writes.get(), 2);
        let landing = commit(retire.path(), "landing.json", b"fixture only")?;
        let pair = Pair {
            epoch: 227,
            archive: Some(head()),
            checksum: Some(object(checksum_bytes(227, &"a".repeat(64))?)),
        };
        bucket.row.borrow_mut().pair = pair.clone();
        let mut late = upload.clone();
        late.sampled_at_utc = "2026-12-13T21:00:02Z".into();
        assert!(put(retire.path(), &bucket, &next, &late, Some(&owned)).is_err());
        assert!(
            next.apply(
                retire.path(),
                &bucket,
                Some(&owned),
                Action::Inactive(&landing, &landing),
                || Ok(())
            )
            .is_err()
        );
        next.operation_id = "3".into();
        bucket.lost.set(true);
        let delete = || {
            next.apply(
                retire.path(),
                &bucket,
                Some(&owned),
                Action::Ready(&landing, &pair),
                || Ok(()),
            )
        };
        assert!(delete().is_err());
        let done = delete()?;
        assert_eq!(read_json(&done)?["recovered"], true);
        assert_eq!(delete()?, done);
        assert_eq!(bucket.writes.get(), 3);
        assert!(bucket.row.borrow().status.is_none());
        assert_eq!(bucket.row.borrow().pair, pair);
        bucket.row.borrow_mut().pair.archive.as_mut().unwrap().etag = "changed".into();
        assert!(delete().is_err());
        Ok(())
    }
    #[test]
    fn disposable_only_proven_inactivity_permits_removal() -> Result<()> {
        let create = tmp();
        let retire = tmp();
        let bucket = Disposable::empty();
        let old = put(create.path(), &bucket, &op(1), &status(), None)?;
        let terminal = commit(retire.path(), "terminal.json", b"closed")?;
        let drain = commit(retire.path(), "drain.json", b"drained")?;
        let try_retire = |i| {
            let mut calls = 0;
            op(2).apply(
                retire.path(),
                &bucket,
                Some(&old),
                Action::Inactive(&terminal, &drain),
                || {
                    calls += 1;
                    ensure!(i != calls, "cross-host claim changed");
                    Ok(())
                },
            )
        };
        assert!(try_retire(1).is_err());
        assert!(try_retire(2).is_err());
        assert_eq!(bucket.writes.get(), 1);
        let present = bucket.row.borrow_mut().status.take();
        assert!(try_retire(0).is_err()); // unexplained disappearance
        bucket.row.borrow_mut().status = present;
        assert!(try_retire(4).is_err()); // postcondition interrupted
        assert_eq!(bucket.writes.get(), 2);
        assert!(bucket.row.borrow().status.is_none());
        assert_eq!(read_json(&try_retire(0)?)?["response_definitive"], true);
        assert_eq!(bucket.writes.get(), 2);
        Ok(())
    }
    #[test]
    fn disposable_conditional_only_and_no_stale_writer_replay() -> Result<()> {
        for failure in 0..5 {
            let d = tmp();
            let b = Disposable::empty();
            let mut count = 0;
            let operation = op(1);
            let apply =
                || operation.apply(d.path(), &b, None, Action::Publish(&status()), || Ok(()));
            match failure {
                0 => b.race.set(true),
                1 => b.unsupported.set(true),
                2 => {
                    let res =
                        operation.apply(d.path(), &b, None, Action::Publish(&status()), || {
                            count += 1;
                            ensure!(count != 3, "fenced");
                            Ok(())
                        });
                    assert!(res.is_err());
                }
                3 => b.row.borrow_mut().status = Some(object(status().encode()?)),
                _ => {
                    b.row.borrow_mut().pair.checksum =
                        Some(object(checksum_bytes(227, &"d".repeat(64))?))
                }
            }
            assert!(apply().is_err());
            b.unsupported.set(false);
            assert!(apply().is_err());
            assert_eq!(b.writes.get(), 0);
        }
        Ok(())
    }
    #[test]
    fn disposable_rejects_changed_etag_or_unbound_receipt() -> Result<()> {
        let create = tmp();
        let replace = tmp();
        let b = Disposable::empty();
        let mut s = status();
        let mut old = put(create.path(), &b, &op(1), &s, None)?;
        s.sampled_at_utc = "2026-12-13T21:01:02Z".into();
        b.row.borrow_mut().status.as_mut().unwrap().etag = "swapped".into();
        assert!(put(replace.path(), &b, &op(2), &s, Some(&old)).is_err());
        b.row.borrow_mut().status = Some(old.object.clone());
        old.receipt.sha256 = "a".repeat(64);
        assert!(put(replace.path(), &b, &op(2), &s, Some(&old)).is_err());
        assert_eq!(b.writes.get(), 1);
        Ok(())
    }
}
