//! Only the controller can record a shortage or a progress milestone.
//! A request is a floor for planning, never permission to raise a limit.
use super::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Default, Serialize, Deserialize)]
pub struct ResourceRequest {
    pub min_disk_bytes: u64,
    pub min_ram_bytes: u64,
    pub progress_at: Option<i64>,
    /// End of the extended local window. Zero until progress is verified.
    pub until: i64,
}

#[derive(Clone, Copy, Default, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
enum Step {
    #[default]
    Started,
    SourceValidated,
    TestsRan,
    TestsPassed,
}

#[derive(Serialize, Deserialize)]
struct Record {
    epoch: u64,
    attempt: u64,
    ticket: String,
    request: ResourceRequest,
    step: Step,
    evidence: String,
}

fn key(epoch: u64, attempt: u64) -> String {
    format!("repair-resources:{epoch}:{attempt}")
}

fn read(c: &Connection, epoch: u64, attempt: u64) -> Result<Option<Record>> {
    let Some(hash) = state::get::<String>(c, &key(epoch, attempt))? else {
        return Ok(None);
    };
    let row: Record = serde_json::from_value(evidence(c, epoch, "repair_resources", &hash)?)?;
    ensure!(
        row.epoch == epoch && row.attempt == attempt,
        "foreign repair resource receipt"
    );
    Ok(Some(row))
}

pub fn resource_request(db: &State, e: &Epoch) -> Result<Option<ResourceRequest>> {
    if e.landed.is_some() || matches!(e.phase, Phase::Landed | Phase::ReadyPair) {
        return Ok(None);
    }
    Ok(read(&db.conn, e.epoch, e.attempt)?.map(|row| row.request))
}

impl Record {
    fn new(epoch: u64, attempt: u64, ticket: &str) -> Self {
        Self {
            epoch,
            attempt,
            ticket: ticket.to_owned(),
            request: ResourceRequest::default(),
            step: Step::Started,
            evidence: String::new(),
        }
    }

    fn write(&mut self, c: &Connection, proof: &str) -> Result<()> {
        ensure!(
            !c.is_autocommit() && digest(proof, 64),
            "unbound resource receipt"
        );
        self.evidence = proof.to_owned();
        let hash = state::evidence(c, self.epoch, "repair_resources", self)?;
        state::put(c, &key(self.epoch, self.attempt), &hash)?;
        state::event(
            c,
            Some(self.epoch),
            "repair_resources",
            &json!({"ticket":self.ticket,"evidence":hash,"request":self.request,"step":self.step}),
        )
    }

    // Ordered firsts per attempt. Repeated red tests, a new patch hash alone,
    // a fresh process, or a provider claiming progress do not move the clock.
    fn advance(&mut self, step: Step, at: i64) {
        if step > self.step {
            self.step = step;
            self.request.progress_at = Some(at);
            self.request.until = at.saturating_add(crate::storage::policy::REPAIR_SECONDS);
        }
    }
}

fn prior(c: &Connection, t: &Ticket) -> Result<Record> {
    Ok(read(c, t.epoch, t.attempt)?.unwrap_or_else(|| Record::new(t.epoch, t.attempt, &t.id)))
}

// The latest guardian result must name this exact failed action. A bare
// phrase in a ticket or a low-space forecast cannot make a resource claim.
pub(super) fn failed_action(c: &Connection, t: &Ticket, e: &Epoch) -> Result<()> {
    let row:Option<(String,String,String)> = c.query_row(
        "SELECT id,spec,result FROM effects WHERE epoch=? AND json_extract(spec,'$.attempt')=? AND result IS NOT NULL ORDER BY rowid DESC LIMIT 1",
        params![e.epoch,e.attempt], |r|Ok((r.get(0)?,r.get(1)?,r.get(2)?))).optional()?;
    let Some((id, raw, result)) = row else {
        return Ok(());
    };
    let result: Value = serde_json::from_str(&result)?;
    let Some(error) = result["error"].as_str() else {
        return Ok(());
    };
    if result["id"] != id || result["spec_sha256"] != sha(&raw) || sha(error) != t.reason_sha {
        return Ok(());
    }
    let spec: Value = serde_json::from_str(&raw)?;
    let mut row = prior(c, t)?;
    let old = row.request;
    let diagnostic = error
        .split_once(" failed: ")
        .map_or(error, |(_, detail)| detail);
    if let Some(limit) = spec["budget"].as_u64()
        && (matches!(
            diagnostic,
            "final disk overrun"
                | "No space left on device (os error 28)"
                | "Disk quota exceeded (os error 122)"
        ) || (diagnostic == "resource guard stopped operation" && e.sample.resident > limit))
    {
        row.request.min_disk_bytes = old
            .min_disk_bytes
            .max(e.sample.resident.max(limit).saturating_add(1));
    }
    if let Some(limit) = spec["memory"].as_u64()
        && matches!(
            diagnostic,
            "out of memory" | "Cannot allocate memory (os error 12)" | "memory limit exceeded"
        )
    {
        // Sample.peak measures allocated filesystem blocks, not RAM.
        row.request.min_ram_bytes = old.min_ram_bytes.max(limit.saturating_add(1));
    }
    if row.request != old {
        row.ticket = t.id.clone();
        row.write(c, &t.evidence)?;
    }
    Ok(())
}

// The caller has verified the archived source digest and the entire
// corrected postimage against the controller's independent reproduction.
pub(crate) fn source_progress(c: &Connection, e: &Epoch, basis: &str, proof: &str) -> Result<()> {
    let mut row =
        read(c, e.epoch, e.attempt)?.unwrap_or_else(|| Record::new(e.epoch, e.attempt, basis));
    if row.step < Step::SourceValidated {
        row.advance(Step::SourceValidated, now());
        row.write(c, proof)?;
    }
    Ok(())
}

pub(super) fn trial(c: &Connection, t: &Ticket, id: &str) -> Result<()> {
    let result = evidence(c, t.epoch, "repair_tests", id)?;
    ensure!(result["ticket"] == t.id, "foreign test receipt");
    let tests = &result["tests"];
    let mut row = prior(c, t)?;
    let old = row.request;
    let step = row.step;
    if tests["exhausted_disk"] == true {
        row.request.min_disk_bytes = old.min_disk_bytes.max(
            tests["disk_bytes"]
                .as_u64()
                .context("missing disk watermark")?
                .saturating_add(1),
        );
    }
    if tests["exhausted_ram"] == true {
        row.request.min_ram_bytes = old.min_ram_bytes.max(
            tests["ram_bytes"]
                .as_u64()
                .context("missing RAM watermark")?
                .saturating_add(1),
        );
    }
    if tests["drained"] == true
        && tests["manifest"].as_str().is_some_and(|s| digest(s, 64))
        && tests["postimage"].as_str().is_some_and(|s| digest(s, 64))
        && tests["command_sha"].as_str().is_some_and(|s| digest(s, 64))
        && tests["exhausted_disk"] == false
        && tests["exhausted_ram"] == false
    {
        if result["passed"] == true && tests["passed"] == true && tests["exit"] == 0 {
            row.advance(Step::TestsPassed, now());
            row.request.min_disk_bytes = 0;
            row.request.min_ram_bytes = 0;
        } else if tests["exit"] == 101 {
            row.advance(Step::TestsRan, now());
        }
    }
    if row.request != old || step != row.step {
        row.ticket = t.id.clone();
        row.write(c, id)?;
    }
    Ok(())
}

pub(super) fn request(c: &Connection, t: &Ticket, disk: u64, ram: u64) -> Result<()> {
    if disk == 0 && ram == 0 {
        return Ok(());
    }
    let mut row = prior(c, t)?;
    // Requests are considered only on a later turn and only for resources
    // independently exhausted by this same ticket. Never reduce a watermark.
    let old = row.request;
    if row.ticket != t.id
        || (disk > 0 && old.min_disk_bytes == 0)
        || (ram > 0 && old.min_ram_bytes == 0)
    {
        return journal(
            c,
            t,
            "rejected",
            &json!({"reason":"resource request lacks prior exhaustion evidence"}),
        );
    }
    row.request.min_disk_bytes = disk.max(old.min_disk_bytes);
    row.request.min_ram_bytes = ram.max(old.min_ram_bytes);
    if old != row.request {
        let evidence = row.evidence.clone();
        row.write(c, &evidence)?;
    }
    Ok(())
}
