use super::{MAX_EPOCH, SLOTS};
use crate::state::{Campaign, Epoch, State, event, get, now, put, record};
use anyhow::{Context, Result, ensure};
use reqwest::{StatusCode, blocking::Client, redirect::Policy};
use rusqlite::{Connection, params};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    error::Error,
    fmt,
    io::Read,
    thread,
    time::Duration,
};

const MAINNET: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const RPC: &str = "https://api.mainnet-beta.solana.com";
const OF: &str = "https://files.old-faithful.net";
const KEY: &str = "tip_discovery_v1";
const SIZE_QUEUE: &str = "tip_pending_car_sizes";
const POLL: i64 = 60;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Chain {
    pub epoch: u64,
    pub finalized_slot: u64,
    pub sampled: i64,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Availability {
    Missing,
    AwaitIndex,
    Ready,
    Unknown,
}

/// A redacted, durable classification for a failed Old Faithful probe.
///
/// The previous implementation reduced every transport, status, and header
/// failure to `Unknown`, leaving the coordinator unable to tell which object
/// needed attention.  These values intentionally contain no URL, body, or
/// provider error text.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum FailureStage {
    Car,
    Index,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum FailureKind {
    Timeout,
    Transport,
    Status,
    Redirect,
    Range,
    Header,
    Empty,
    Parse,
    Join,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct ProbeFailure {
    pub stage: FailureStage,
    pub kind: FailureKind,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct ProbeError(ProbeFailure);

impl ProbeError {
    fn new(stage: FailureStage, kind: FailureKind) -> Self {
        Self(ProbeFailure { stage, kind })
    }
    fn request(stage: FailureStage, error: &reqwest::Error) -> Self {
        Self::new(
            stage,
            if error.is_timeout() {
                FailureKind::Timeout
            } else {
                FailureKind::Transport
            },
        )
    }
}

impl fmt::Display for ProbeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "redacted Old Faithful probe failure")
    }
}

impl Error for ProbeError {}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Source {
    pub availability: Availability,
    pub bytes: Option<u64>,
    pub sampled: i64,
    pub retry_at: i64,
    pub failures: u32,
    #[serde(default)]
    pub last_ready: Option<i64>,
    #[serde(default)]
    pub last_failure: Option<ProbeFailure>,
}

impl Source {
    pub(super) fn ready_until(&self) -> Option<i64> {
        if self.availability == Availability::Ready {
            self.retry_at.checked_add(300)
        } else {
            None
        }
    }
}

#[derive(Clone, Default, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Snapshot {
    pub chain: Option<Chain>,
    pub sources: BTreeMap<u64, Source>,
    pub next_poll: i64,
    pub rpc_failures: u32,
}

pub fn snapshot(conn: &Connection) -> Result<Snapshot> {
    Ok(get(conn, KEY)?.unwrap_or_default())
}

impl Snapshot {
    pub fn newest_car(&self) -> Option<u64> {
        self.newest_car_at(now())
    }
    pub(super) fn newest_car_at(&self, time: i64) -> Option<u64> {
        self.sources
            .keys()
            .rev()
            .copied()
            .find(|&n| self.available_at(n, time))
    }
    pub(super) fn available_at(&self, n: u64, time: i64) -> bool {
        self.chain.is_some_and(|c| n < c.epoch)
            && self
                .sources
                .get(&n)
                .and_then(Source::ready_until)
                .is_some_and(|until| time <= until)
    }
    fn due(&self, first: u64, through: u64, time: i64, waiting: Option<u64>) -> Vec<u64> {
        // Reserve at most one of the eight due probes for historical intake.
        // Keep new holes and the oldest outstanding checks in their usual order.
        let mut work = (first..through)
            .filter_map(|epoch| {
                let due = self.sources.get(&epoch).map_or(0, |s| s.retry_at);
                (due <= time).then_some((Some(epoch) != waiting, due, std::cmp::Reverse(epoch)))
            })
            .collect::<Vec<_>>();
        work.sort_unstable();
        work.into_iter().take(8).map(|(_, _, n)| n.0).collect()
    }
    fn observe(
        &mut self,
        n: u64,
        time: i64,
        probe: Result<(Availability, Option<u64>), ProbeError>,
    ) {
        let (availability, bytes, failures, last_failure) = match probe {
            Ok((kind, len)) => (kind, len, 0, None),
            Err(error) => {
                let failure = error.0;
                (
                    Availability::Unknown,
                    None,
                    self.sources
                        .get(&n)
                        .map_or(1, |s| s.failures.saturating_add(1)),
                    Some(failure),
                )
            }
        };
        let delta = self.chain.map_or(0, |c| c.epoch.saturating_sub(n));
        let interval = match availability {
            Availability::Ready => 6 * 3600,
            Availability::AwaitIndex => 120,
            Availability::Unknown => (60 << (failures - 1).min(4)).min(900),
            Availability::Missing if delta <= 1 => 300,
            Availability::Missing if delta <= 4 => 1800,
            Availability::Missing => 7200,
        };
        let last_ready = if availability == Availability::Ready {
            Some(time)
        } else {
            self.sources.get(&n).and_then(|s| s.last_ready)
        };
        self.sources.insert(
            n,
            Source {
                availability,
                bytes,
                sampled: time,
                retry_at: time + interval,
                failures,
                last_ready,
                last_failure,
            },
        );
    }
}

pub fn backfill_available(db: &State, n: u64) -> Result<bool> {
    if !db.config.track_tip {
        return Ok(true);
    }
    Ok(snapshot(&db.conn)?.available_at(n, now()))
}

pub fn summary(c: &Connection, cfg: &Campaign) -> Result<Option<String>> {
    if !cfg.track_tip {
        return Ok(None);
    }
    let snap = snapshot(c)?;
    let Some(head) = snap.chain else {
        return Ok(Some(format!(
            "{}–tip · awaiting finalized mainnet",
            cfg.first
        )));
    };
    let time = now();
    let newest = snap
        .newest_car_at(time)
        .map_or_else(|| "—".to_owned(), |n| format!("E{n}"));
    let available = snap
        .sources
        .keys()
        .filter(|&&n| snap.available_at(n, time))
        .count();
    let live = get::<super::capture::Status>(c, "capture_progress")?
        .map(|v| {
            format!(
                " · Rooted E{} slot {} ({} behind)",
                v.epoch,
                v.recorded_slot,
                head.finalized_slot.saturating_sub(v.recorded_slot)
            )
        })
        .unwrap_or_default();
    let stale = if snap.rpc_failures > 0 || time - head.sampled > 180 {
        " · stale"
    } else {
        ""
    };
    let warning = super::transaction_warning(head.epoch)
        .map(|message| format!(" · {message}"))
        .unwrap_or_default();
    Ok(Some(format!(
        "{}–tip · Mainnet E{} slot {}{stale}{warning} · Old Faithful {newest} ({available} ready){live}",
        cfg.first, head.epoch, head.finalized_slot,
    )))
}

fn mainnet(info: &Value, genesis: &str, time: i64) -> Result<Chain> {
    ensure!(genesis == MAINNET, "unexpected chain genesis");
    let slot = info["absoluteSlot"]
        .as_u64()
        .context("missing finalized slot")?;
    let epoch = info["epoch"].as_u64().context("missing epoch")?;
    // Reject unbounded growth before even constructing the probe list.
    // Even a slot every 100ms since mainnet genesis leaves ample slack.
    let ceiling = u64::try_from(time.saturating_sub(1_584_368_000))?.saturating_mul(10);
    ensure!(
        (1..=MAX_EPOCH).contains(&epoch)
            && slot <= ceiling
            && slot / SLOTS == epoch
            && info["slotIndex"].as_u64() == Some(slot % SLOTS)
            && info["slotsInEpoch"].as_u64() == Some(SLOTS),
        "inconsistent finalized epoch schedule"
    );
    Ok(Chain {
        epoch,
        finalized_slot: slot,
        sampled: time,
    })
}

fn rpc(c: &Client, method: &str, params: Value) -> Result<Value> {
    let response = c
        .post(RPC)
        .json(&json!({"jsonrpc":"2.0","id":1,"method":method,"params":params}))
        .send()?
        .error_for_status()?;
    let mut buf = Vec::new();
    response.take(16385).read_to_end(&mut buf)?;
    ensure!(buf.len() <= 16384, "oversize mainnet RPC reply");
    let v: Value = serde_json::from_slice(&buf)?;
    ensure!(
        v["id"] == 1 && v["jsonrpc"] == "2.0" && v.get("error").is_none() && !v["result"].is_null(),
        "invalid mainnet RPC reply"
    );
    Ok(v["result"].clone())
}
fn head(c: &Client) -> Result<Chain> {
    let genesis = rpc(c, "getGenesisHash", json!([]))?;
    let info = rpc(c, "getEpochInfo", json!([{"commitment":"finalized"}]))?;
    mainnet(
        &info,
        genesis.as_str().context("invalid network identity")?,
        now(),
    )
}

fn len(c: &Client, url: String, stage: FailureStage) -> Result<Option<u64>, ProbeError> {
    let r = c
        .head(url)
        .header("Accept-Encoding", "identity")
        .send()
        .map_err(|error| ProbeError::request(stage, &error))?;
    if r.status() == StatusCode::NOT_FOUND {
        return Ok(None);
    }
    if r.status().is_redirection() {
        return Err(ProbeError::new(stage, FailureKind::Redirect));
    }
    if r.status() != StatusCode::OK {
        return Err(ProbeError::new(stage, FailureKind::Status));
    }
    if r.headers().get("content-range").is_some() {
        return Err(ProbeError::new(stage, FailureKind::Range));
    }
    if r.headers().get_all("content-length").iter().count() != 1 {
        return Err(ProbeError::new(stage, FailureKind::Header));
    }
    let length = r
        .headers()
        .get("content-length")
        .and_then(|value| value.to_str().ok())
        .and_then(|value| value.parse::<u64>().ok())
        .ok_or_else(|| ProbeError::new(stage, FailureKind::Parse))?;
    if length == 0 {
        return Err(ProbeError::new(stage, FailureKind::Empty));
    }
    Ok(Some(length))
}
fn car(c: &Client, n: u64) -> Result<(Availability, Option<u64>), ProbeError> {
    let Some(bytes) = len(c, format!("{OF}/{n}/epoch-{n}.car"), FailureStage::Car)? else {
        return Ok((Availability::Missing, None));
    };
    let index = len(
        c,
        format!("{OF}/{n}/epoch-{n}-slot-ranges.raw"),
        FailureStage::Index,
    )?;
    // Discovery is an advisory input. The replay engine still checks the
    // actual index contents, CAR coverage and state commitments.
    Ok((
        if index == Some(SLOTS * 12) {
            Availability::Ready
        } else {
            Availability::AwaitIndex
        },
        Some(bytes),
    ))
}

struct Observation {
    chain: Option<Chain>,
    sources: BTreeMap<u64, Source>,
}
fn probe(first: u64, mut state: Snapshot, waiting: Option<u64>) -> Result<Observation> {
    let c = Client::builder()
        .https_only(true)
        .no_proxy()
        .redirect(Policy::none())
        .connect_timeout(Duration::from_secs(4))
        .timeout(Duration::from_secs(8))
        .retry(reqwest::retry::never())
        .build()?;
    let chain = head(&c).ok().filter(|new| {
        state
            .chain
            .is_none_or(|prev| new.finalized_slot >= prev.finalized_slot)
    });
    if let Some(new) = chain {
        state.chain = Some(new);
    }
    let mut sources = BTreeMap::new();
    if let Some(known) = state.chain {
        let due = state.due(first, known.epoch, now(), waiting);
        for batch in due.chunks(4) {
            thread::scope(|scope| {
                let client = &c;
                let work = batch
                    .iter()
                    .map(|&n| (n, scope.spawn(move || car(client, n))))
                    .collect::<Vec<_>>();
                for (n, res) in work {
                    state.observe(
                        n,
                        now(),
                        res.join().unwrap_or_else(|_| {
                            Err(ProbeError::new(FailureStage::Car, FailureKind::Join))
                        }),
                    );
                    sources.insert(n, state.sources[&n]);
                }
            });
        }
    }
    Ok(Observation { chain, sources })
}

// A paced storage scan can span many poll intervals. Its State has a fixed
// range, and its epoch versions can be pinned by an in-flight transaction.
// Only public discovery metadata may change while that scan is running.
fn save_observation(db: &mut State, data: &Observation, at: i64, scanning: bool) -> Result<bool> {
    let mut snap = snapshot(&db.conn)?;
    ensure!(db.config.track_tip, "fixed campaign cannot follow tip");
    let mut cfg = db.config.clone();
    let old = cfg.last;
    if let Some(h) = data.chain {
        ensure!(
            h.epoch <= MAX_EPOCH
                && h.epoch == h.finalized_slot / SLOTS
                && snap
                    .chain
                    .is_none_or(|p| p.finalized_slot <= h.finalized_slot),
            "finalized tip regressed"
        );
        snap.chain = Some(h);
        snap.rpc_failures = 0;
        cfg.last = cfg.last.max(h.epoch);
    } else {
        snap.rpc_failures = snap.rpc_failures.saturating_add(1);
    }
    ensure!(!scanning || old == cfg.last, "tip growth during storage");
    snap.next_poll = at + POLL;
    db.transaction(|c| {
        ensure!(
            get::<Campaign>(c, "campaign")?.as_ref() == Some(&db.config),
            "campaign changed"
        );
        if old < cfg.last {
            for i in old + 1..=cfg.last {
                c.execute(
                    "INSERT INTO epochs VALUES(?,0,?)",
                    params![i, serde_json::to_string(&Epoch::new(i, at))?],
                )?;
            }
            put(c, "campaign", &cfg)?;
            // The previous authenticated inventory covers the old range only.
            // Keep the rows for comparing immutable pairs on the next cut.
            put(c, "inventory_at", &0i64)?;
            event(c, None, "tip_extended", &(old, cfg.last))?;
        }
        let mut pending = BTreeSet::new();
        for (&n, &src) in &data.sources {
            ensure!(
                n >= cfg.first && n < cfg.last,
                "out-of-range source observation"
            );
            let e = db.epoch(n)?;
            if needs_size(&e) && src.ready_until().is_some_and(|until| at <= until) {
                let bytes = src.bytes.context("missing source size")?;
                if scanning {
                    pending.insert(n);
                } else {
                    save_size(c, e, bytes)?;
                }
            }
            snap.sources.insert(n, src);
        }
        if !scanning {
            apply_sizes(db, c, &snap, at)?;
        } else if !pending.is_empty() {
            pending.extend(get::<BTreeSet<u64>>(c, SIZE_QUEUE)?.unwrap_or_default());
            put(c, SIZE_QUEUE, &pending)?;
        }
        put(c, KEY, &snap)?;
        put(
            c,
            "gate:mainnet",
            &(snap.rpc_failures > 0)
                .then_some("Finalized mainnet observation unavailable, retrying"),
        )?;
        Ok(())
    })?;
    db.config = cfg;
    Ok(old != db.config.last)
}

fn needs_size(e: &Epoch) -> bool {
    e.operation.is_none() && !e.delivery_complete() && e.car_bytes == 0
}

fn save_size(c: &Connection, mut e: Epoch, bytes: u64) -> Result<()> {
    e.car_bytes = bytes;
    record(c, &mut e, "tip_car")
}

// Re-read the current source and epoch together. A later miss, expiry,
// assignment or completed delivery wins over an earlier size hint.
fn apply_sizes(db: &State, c: &Connection, snap: &Snapshot, at: i64) -> Result<()> {
    let Some(pending) = get::<BTreeSet<u64>>(c, SIZE_QUEUE)? else {
        return Ok(());
    };
    for n in pending {
        ensure!(
            (db.config.first..db.config.last).contains(&n),
            "out-of-range pending size"
        );
        if snap.available_at(n, at) {
            let e = db.epoch(n)?;
            if needs_size(&e) && e.owner.is_none() && !e.held && !e.imported {
                save_size(c, e, snap.sources[&n].bytes.context("missing source size")?)?;
            }
        }
    }
    c.execute("DELETE FROM settings WHERE k=?", [SIZE_QUEUE])?;
    Ok(())
}

fn flush_sizes(db: &State) -> Result<()> {
    if !db
        .conn
        .prepare_cached("SELECT 1 FROM settings WHERE k=?")?
        .exists([SIZE_QUEUE])?
    {
        return Ok(());
    }
    db.transaction(|c| {
        ensure!(
            get::<Campaign>(c, "campaign")?.as_ref() == Some(&db.config),
            "campaign changed"
        );
        apply_sizes(db, c, &snapshot(c)?, now())
    })
}

// A missing epoch can be waiting for the next extension before it has
// an assignment. This hint only orders public CAR/index probes.
fn next_input(db: &State) -> Result<Option<u64>> {
    use crate::state::{Intake, Phase};
    let intake = Intake::load(&db.conn, &db.config)?;
    Ok(db
        .epochs()?
        .into_iter()
        .find(|e| {
            intake.active(e.epoch)
                && e.inventory == "missing"
                && !e.held
                && !e.imported
                && e.operation.is_none()
                && e.owner.is_none()
                && matches!(
                    e.phase,
                    Phase::Reconcile | Phase::Planned | Phase::Preflight | Phase::Acquire
                )
        })
        .map(|e| e.epoch))
}

#[derive(Default)]
pub struct Tracker {
    job: Option<thread::JoinHandle<Result<Observation>>>,
    deferred: Option<Observation>,
}
impl Tracker {
    /// Returns true only for a completed refresh. No lease callback or
    /// enrollment changes are allowed until the controller joins the batch.
    pub(crate) fn during_storage(&mut self, db: &mut State) -> Result<bool> {
        if !db.config.track_tip {
            return Ok(false);
        }
        let Some(data) = self.poll(db, false)? else {
            return Ok(false);
        };
        if data.chain.is_some_and(|h| h.epoch > db.config.last) {
            self.deferred = Some(data);
            return Ok(false);
        }
        self.save(db, data, true)?;
        Ok(true)
    }

    // A brief collision with the storage writer must not cause a second
    // network request. Recheck the original observation under the same fences.
    fn save(&mut self, db: &mut State, data: Observation, scanning: bool) -> Result<bool> {
        let result = save_observation(db, &data, now(), scanning);
        if let Err(err) = &result
            && matches!(
                err.downcast_ref::<rusqlite::Error>()
                    .and_then(rusqlite::Error::sqlite_error_code),
                Some(rusqlite::ErrorCode::DatabaseBusy | rusqlite::ErrorCode::DatabaseLocked)
            )
        {
            self.deferred = Some(data);
        }
        result
    }

    fn poll(&mut self, db: &State, once: bool) -> Result<Option<Observation>> {
        if self.deferred.is_some() {
            return Ok(self.deferred.take());
        }
        if self.job.is_none() {
            let state = snapshot(&db.conn)?;
            if state.next_poll > now() && state.next_poll <= now() + POLL {
                return Ok(None);
            }
            let first = db.config.first;
            let waiting = next_input(db)?;
            self.job = Some(thread::spawn(move || probe(first, state, waiting)));
        }
        if !once && !self.job.as_ref().unwrap().is_finished() {
            return Ok(None);
        }
        let data = self
            .job
            .take()
            .unwrap()
            .join()
            .map_err(|_| anyhow::anyhow!("tip poll stopped"))??;
        Ok(Some(data))
    }

    pub fn tick(
        &mut self,
        db: &mut State,
        once: bool,
        mut reserve: impl FnMut(u64, u64) -> Result<()>,
    ) -> Result<bool> {
        if !db.config.track_tip {
            return Ok(false);
        }
        let Some(data) = self.poll(db, once)? else {
            if self.job.is_none() {
                flush_sizes(db)?;
            }
            return Ok(false);
        };
        if let Some(h) = data.chain
            && h.epoch > db.config.last
        {
            reserve(db.config.last + 1, h.epoch)?;
        }
        self.save(db, data, false)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::{Intake, Phase};
    fn commit(db: &mut State, data: Observation, at: i64) -> Result<bool> {
        save_observation(db, &data, at, false)
    }
    fn campaign(tmp: &Path, open: bool) -> Result<Campaign> {
        let mut cfg = Campaign::new("test".into(), 1001, 1001, tmp.join("storage"))?;
        cfg.track_tip = open;
        Ok(cfg)
    }
    use std::path::Path;
    fn observed(n: u64, at: i64) -> Observation {
        Observation {
            chain: Some(Chain {
                epoch: n,
                finalized_slot: n * SLOTS + 20,
                sampled: at,
            }),
            sources: BTreeMap::new(),
        }
    }

    fn completed(observation: Observation) -> Tracker {
        let task = thread::spawn(move || Ok(observation));
        while !task.is_finished() {
            thread::yield_now();
        }
        Tracker {
            job: Some(task),
            ..Default::default()
        }
    }

    #[test]
    fn long_scan_refreshes_known_sources_before_the_next_storage_turn() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let path = tmp.path().join("state");
        let mut db = State::open(&path, Some(campaign(tmp.path(), true)?), true)?;
        let at = now();
        commit(&mut db, observed(1002, at - 24_000), at - 24_000)?;
        put(&db.conn, "inventory_at", &at)?;
        put(&db.conn, "report_pending", &true)?;
        let scan = db.maintenance()?;
        let before = scan.epoch(1001)?.version;
        let mut snap = snapshot(&db.conn)?;
        snap.observe(1001, at, Ok((Availability::Ready, Some(321))));
        let mut data = observed(1002, at);
        data.sources = snap.sources;
        let mut tracker = completed(data);
        assert!(tracker.during_storage(&mut db)?);
        assert!(backfill_available(&db, 1001)?);
        assert_eq!(snapshot(&db.conn)?.chain.unwrap().sampled, at);
        assert_eq!(scan.epoch(1001)?.version, before);
        assert_eq!(scan.epoch(1001)?.car_bytes, 0);
        assert_eq!(get::<i64>(&db.conn, "inventory_at")?, Some(at));
        assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(true));
        assert!(db.paused()?);
        drop(scan);
        drop(db);
        let mut db = State::open(&path, None, true)?;
        let mut tracker = Tracker::default();
        for _ in 0..2 {
            assert!(!tracker.tick(&mut db, false, |_, _| unreachable!())?);
            assert!(tracker.job.is_none());
            assert_eq!(db.epoch(1001)?.car_bytes, 321);
            assert_eq!(db.epoch(1001)?.version, before + 1);
        }
        Ok(())
    }

    #[test]
    fn long_scan_defers_the_whole_extension_until_leases_are_reserved() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("state"),
            Some(campaign(tmp.path(), true)?),
            true,
        )?;
        let at = now();
        put(&db.conn, "inventory_at", &at)?;
        let scan = db.maintenance()?;
        let mut tracker = completed(observed(1003, at));
        for _ in 0..2 {
            assert!(!tracker.during_storage(&mut db)?);
            assert_eq!(scan.epochs()?.len(), 1);
            assert_eq!(get::<i64>(&db.conn, "inventory_at")?, Some(at));
            assert!(snapshot(&db.conn)?.chain.is_none());
        }
        drop(scan);
        let mut calls = Vec::new();
        assert!(tracker.tick(&mut db, false, |a, b| {
            calls.push((a, b));
            Ok(())
        })?);
        assert_eq!(calls, [(1002, 1003)]);
        assert_eq!(db.epochs()?.len(), 3);
        assert_eq!(get::<i64>(&db.conn, "inventory_at")?, Some(0));
        Ok(())
    }

    #[test]
    fn long_scan_rechecks_each_size_against_latest_evidence_and_ownership() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("state"),
            Some(campaign(tmp.path(), true)?),
            true,
        )?;
        let at = now();
        commit(&mut db, observed(1009, at), at)?;
        let mut snap = snapshot(&db.conn)?;
        for batch in [1001..=1004, 1005..=1008] {
            let mut data = observed(1009, at);
            for n in batch {
                let time = if n == 1001 { at - 24_000 } else { at };
                snap.observe(n, time, Ok((Availability::Ready, Some(n))));
                data.sources.insert(n, snap.sources[&n]);
            }
            assert!(completed(data).during_storage(&mut db)?);
        }
        let mut later = observed(1009, at);
        snap.observe(1002, at, Ok((Availability::Missing, None)));
        later.sources.insert(1002, snap.sources[&1002]);
        assert!(completed(later).during_storage(&mut db)?);
        for n in 1003..=1006 {
            let mut e = db.epoch(n)?;
            match n {
                1003 => e.operation = Some(uuid::Uuid::new_v4()),
                1004 => e.phase = Phase::Landed,
                1005 => e.car_bytes = 42,
                _ => e.held = true,
            }
            db.save(&mut e, "changed")?;
        }
        flush_sizes(&db)?;
        assert!(get::<BTreeSet<u64>>(&db.conn, SIZE_QUEUE)?.is_none());
        assert_eq!(
            db.epochs()?.iter().map(|e| e.car_bytes).collect::<Vec<_>>(),
            [0, 0, 0, 0, 42, 0, 1007, 1008, 0]
        );
        Ok(())
    }

    #[test]
    fn long_scan_prefers_a_finished_probe_over_queued_lengths() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("state"),
            Some(campaign(tmp.path(), true)?),
            true,
        )?;
        let at = now();
        commit(&mut db, observed(1004, at), at)?;
        let mut snap = snapshot(&db.conn)?;
        for n in 1001..=1003 {
            snap.observe(n, at, Ok((Availability::Ready, Some(1))));
        }
        let mut earlier = observed(1004, at);
        earlier.sources = snap.sources.clone();
        assert!(completed(earlier).during_storage(&mut db)?);
        snap.observe(1001, at, Ok((Availability::Missing, None)));
        snap.observe(1002, at, Ok((Availability::Ready, Some(2))));
        let mut latest = observed(1004, at);
        latest.sources = snap.sources;
        latest.sources.remove(&1003);
        let mut tracker = completed(latest);
        assert!(!tracker.tick(&mut db, false, |_, _| unreachable!())?);
        assert_eq!(db.epoch(1001)?.car_bytes, 0);
        assert_eq!(db.epoch(1002)?.car_bytes, 2);
        assert_eq!(db.epoch(1003)?.car_bytes, 1);
        Ok(())
    }

    #[test]
    fn long_scan_retries_a_busy_save_without_another_probe() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("state"),
            Some(campaign(tmp.path(), true)?),
            true,
        )?;
        db.conn.busy_timeout(Duration::ZERO)?;
        let other = db.maintenance()?;
        let tx = rusqlite::Transaction::new_unchecked(
            &other.conn,
            rusqlite::TransactionBehavior::Immediate,
        )?;
        let at = now();
        let mut tracker = completed(observed(1001, at));
        assert!(tracker.during_storage(&mut db).is_err());
        tx.rollback()?;
        // Even if polling is not due, retry the same completed result.
        let state = Snapshot {
            next_poll: at + POLL,
            ..Default::default()
        };
        put(&db.conn, KEY, &state)?;
        assert!(tracker.during_storage(&mut db)?);
        assert_eq!(snapshot(&db.conn)?.chain.unwrap().sampled, at);
        assert!(tracker.job.is_none());
        Ok(())
    }

    #[test]
    fn long_scan_preserves_coverage_if_reservation_fails_or_the_writer_changes() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("state"),
            Some(campaign(tmp.path(), true)?),
            true,
        )?;
        let at = now();
        let mut tracker = completed(observed(1002, at));
        assert!(!tracker.during_storage(&mut db)?);
        assert!(
            tracker
                .tick(&mut db, false, |_, _| anyhow::bail!("lease denied"))
                .is_err()
        );
        assert!(save_observation(&mut db, &observed(1002, at), at, true).is_err());
        assert_eq!(db.epochs()?.len(), 1);
        put(&db.conn, "generation", &(db.generation + 1))?;
        assert!(
            completed(observed(1001, at))
                .during_storage(&mut db)
                .is_err()
        );
        assert_eq!(snapshot(&db.conn)?, Snapshot::default());
        Ok(())
    }
    #[test]
    fn only_consistent_finalized_mainnet_schedules() -> Result<()> {
        let ok =
            json!({"absoluteSlot":SLOTS*1001+20,"epoch":1001,"slotIndex":20,"slotsInEpoch":SLOTS});
        assert_eq!(mainnet(&ok, MAINNET, now())?.epoch, 1001);
        assert!(mainnet(&ok, "other", now()).is_err());
        for (field, value) in [
            ("absoluteSlot", 0),
            ("epoch", 1002),
            ("slotIndex", 21),
            ("slotsInEpoch", 5),
        ] {
            let mut bad = ok.clone();
            bad[field] = json!(value);
            assert!(mainnet(&bad, MAINNET, now()).is_err());
        }
        let huge = json!({"absoluteSlot":SLOTS*MAX_EPOCH,"epoch":MAX_EPOCH,"slotIndex":0,"slotsInEpoch":SLOTS});
        assert!(mainnet(&huge, MAINNET, now()).is_err());
        Ok(())
    }
    #[test]
    fn car_availability_and_transaction_support_are_independent() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let cfg = campaign(tmp.path(), true)?;
        let mut db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        let at = now();
        commit(&mut db, observed(1034, at), at)?;
        assert!(crate::tip::report(&db)?["transaction_warning"].is_null());
        commit(&mut db, observed(1035, at), at)?;
        let warning = crate::tip::transaction_warning(1035).unwrap();
        let headline = summary(&db.conn, &db.config)?.unwrap();
        assert!(
            headline
                .chars()
                .take(78)
                .collect::<String>()
                .contains(warning)
        );
        let mut next = observed(1036, at);
        next.sources.insert(
            1035,
            Source {
                sampled: at,
                availability: Availability::Ready,
                bytes: Some(123),
                retry_at: at + POLL,
                failures: 0,
                last_ready: Some(at),
                last_failure: None,
            },
        );
        commit(&mut db, next, at)?;
        let report = crate::tip::report(&db)?;
        let row = report["epochs"]
            .as_array()
            .unwrap()
            .iter()
            .find(|row| row["epoch"] == 1035)
            .unwrap();
        assert_eq!(report["transaction_warning"], warning);
        assert_eq!(row["old_faithful"]["availability"], "ready");
        assert_eq!(row["trust"], "pending");
        assert_eq!(row["landed"], false);
        assert!(db.paused()?);
        Ok(())
    }
    #[test]
    fn growth_is_atomic_monotonic_and_preserves_pause_and_intake() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let cfg = campaign(tmp.path(), true)?;
        let dir = tmp.path().join("state");
        let at = now();
        let mut db = State::open(&dir, Some(cfg.clone()), true)?;
        let viewer = State::open(&dir, None, false)?;
        put(&db.conn, "inventory_at", &at)?;
        put(&db.conn, "report_pending", &true)?;
        put(&db.conn, "next_report", &(at + 1800))?;
        assert!(!commit(&mut db, observed(1000, at), at)?);
        assert_eq!(db.epochs()?.len(), 1);
        let mut bad = observed(1004, at);
        bad.sources.insert(
            999,
            Source {
                sampled: at,
                availability: Availability::Ready,
                bytes: Some(11),
                retry_at: at + 1,
                failures: 0,
                last_ready: Some(at),
                last_failure: None,
            },
        );
        assert!(commit(&mut db, bad, at).is_err());
        assert_eq!(db.epochs()?.len(), 1);
        assert_eq!(get::<i64>(&db.conn, "inventory_at")?, Some(at));
        assert!(commit(&mut db, observed(1003, at), at)?);
        assert_eq!(get::<i64>(&db.conn, "inventory_at")?, Some(0));
        assert_eq!(get::<bool>(&db.conn, "report_pending")?, Some(true));
        assert_eq!(get::<i64>(&db.conn, "next_report")?, Some(at + 1800));
        assert!(db.paused()?);
        assert!(
            db.epochs()?
                .iter()
                .all(|e| e.phase == Phase::Reconcile && e.owner.is_none() && e.operation.is_none())
        );
        assert_eq!(viewer.epochs()?.len(), 3);
        assert_eq!(
            crate::tip::report(&viewer)?["epochs"]
                .as_array()
                .unwrap()
                .len(),
            3
        );
        assert!(!commit(&mut db, observed(1003, at), at)?);
        assert!(commit(&mut db, observed(1002, at), at).is_err());
        assert!(Intake::apply(&db, "1001-1003", 0, None)?);
        assert!(commit(&mut db, observed(1004, at), at)?);
        assert!(!Intake::load(&db.conn, &db.config)?.includes(1004));
        assert!(Intake::apply(&db, "all", 1, None)?);
        assert!(commit(&mut db, observed(1005, at), at)?);
        assert!(Intake::load(&db.conn, &db.config)?.includes(1005));
        assert!(!commit(
            &mut db,
            Observation {
                chain: None,
                sources: BTreeMap::new()
            },
            at
        )?);
        assert_eq!(snapshot(&db.conn)?.rpc_failures, 1);
        drop(db);
        let reopened = State::open(&dir, Some(cfg), true)?;
        assert_eq!(reopened.epochs()?.len(), 5);
        assert!(reopened.paused()?);
        drop(reopened);
        assert!(State::open(&dir, Some(campaign(tmp.path(), false)?), true).is_err());
        Ok(())
    }
    #[test]
    fn adaptive_car_polls_distinguish_missing_lagging_and_failed() -> Result<()> {
        let mut s = Snapshot {
            chain: observed(1012, 200).chain,
            ..Default::default()
        };
        assert_eq!(
            s.due(1001, 1012, 200, None),
            (1004..1012).rev().collect::<Vec<_>>()
        );
        for n in 1004..1012 {
            s.observe(n, 200, Ok((Availability::Missing, None)))
        }
        assert_eq!(s.due(1001, 1012, 201, None), [1003, 1002, 1001]);
        assert_eq!(s.due(1004, 1012, 500, None), [1011]);
        s.observe(1011, 500, Ok((Availability::AwaitIndex, Some(500))));
        assert!(s.newest_car_at(500).is_none());
        s.observe(1011, 620, Ok((Availability::Ready, Some(500))));
        assert_eq!(s.newest_car_at(620), Some(1011));
        for time in 700..710 {
            s.observe(
                1011,
                time,
                Err(ProbeError::new(FailureStage::Car, FailureKind::Timeout)),
            );
        }
        assert!(s.newest_car_at(710).is_none());
        assert_eq!(s.sources[&1011].last_ready, Some(620));
        assert_eq!(s.sources[&1011].retry_at, 1609);
        Ok(())
    }
    #[test]
    fn reserve_one_due_probe_for_the_next_missing_input() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut cfg = Campaign::new("test".into(), 1000, 1128, tmp.path().join("storage"))?;
        cfg.track_tip = true;
        let db = State::open(&tmp.path().join("db"), Some(cfg), true)?;
        for n in [1001, 1002, 1003] {
            let mut e = db.epoch(n)?;
            e.inventory = "missing".into();
            e.held = n == 1002;
            record(&db.conn, &mut e, "test")?;
        }
        let target = next_input(&db)?;
        assert_eq!(target, Some(1001));
        let mut s = Snapshot::default();
        for n in 1000..1128 {
            s.observe(n, 100, Ok((Availability::Ready, Some(1))));
        }
        let due = s.sources[&1001].retry_at;
        let rest = s.due(1000, 1128, due, None);
        assert!(!rest.contains(&1001));
        let first = s.due(1000, 1128, due, target);
        assert_eq!(first[0], 1001);
        assert_eq!(first[1..], rest[..7]);
        assert_eq!(s.due(1000, 1128, due, Some(1128)), rest);
        assert_eq!(s.due(1000, 1128, due, Some(999)), rest);
        assert!(s.due(1000, 1128, due - 1, target).is_empty());
        s.observe(
            1001,
            due,
            Err(ProbeError::new(FailureStage::Index, FailureKind::Timeout)),
        );
        assert_eq!(s.due(1000, 1128, due + 1, target), rest);
        assert!(Intake::apply(&db, "1002-1128", 0, None)?);
        assert_eq!(next_input(&db)?, Some(1003));
        Ok(())
    }

    #[test]
    fn car_grace_is_inclusive_and_never_covers_the_open_epoch() {
        let mut s = Snapshot {
            chain: observed(1002, 100).chain,
            ..Default::default()
        };
        for n in 1001..=1002 {
            s.observe(n, 100, Ok((Availability::Ready, Some(1))));
        }
        let until = s.sources[&1001].retry_at + 300;
        assert!(s.available_at(1001, until));
        assert!(!s.available_at(1002, until));
        assert_eq!(s.newest_car_at(until), Some(1001));
        assert!(!s.available_at(1001, until + 1));
        assert_eq!(s.newest_car_at(until + 1), None);
        s.chain = None;
        assert!(!s.available_at(1001, until));
    }

    #[test]
    fn expired_car_no_longer_counts_as_ready_but_keeps_its_observation() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("db"),
            Some(campaign(tmp.path(), true)?),
            true,
        )?;
        let at = now();
        commit(&mut db, observed(1003, at), at)?;
        let mut state = snapshot(&db.conn)?;
        state.observe(1001, at, Ok((Availability::Ready, Some(123))));
        state.observe(1002, at - 7 * 3600, Ok((Availability::Ready, Some(456))));
        put(&db.conn, KEY, &state)?;
        assert_eq!(state.newest_car(), Some(1001));
        assert!(backfill_available(&db, 1001)?);
        assert!(!backfill_available(&db, 1002)?);
        let view = crate::tip::report(&db)?;
        assert_eq!(view["old_faithful"], 1001);
        assert_eq!(view["awaiting_car_or_index"], json!([1002]));
        let rows = &view["epochs"];
        assert_eq!(rows[0]["backfill_available"], true);
        assert_eq!(rows[1]["backfill_available"], false);
        assert_eq!(rows[1]["old_faithful"]["availability"], "ready");
        assert_eq!(
            rows[1]["car_ready_until"],
            state.sources[&1002].retry_at + 300
        );
        assert_eq!(rows[2]["backfill_available"], false);
        assert!(rows[2]["car_ready_until"].is_null());
        assert!(
            summary(&db.conn, &db.config)?
                .unwrap()
                .contains("Old Faithful E1001 (1 ready)")
        );
        assert_eq!(state, snapshot(&db.conn)?);
        Ok(())
    }

    #[test]
    fn fixed_campaign_never_follows_or_gains_materialized_epochs() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let mut db = State::open(
            &tmp.path().join("db"),
            Some(campaign(tmp.path(), false)?),
            true,
        )?;
        let mut tracker = Tracker::default();
        assert!(!tracker.during_storage(&mut db)?);
        assert!(tracker.job.is_none());
        assert!(!tracker.tick(&mut db, true, |_, _| unreachable!())?);
        assert!(commit(&mut db, observed(1100, now()), now()).is_err());
        assert_eq!(db.epochs()?.len(), 1);
        assert!(crate::tip::report(&db).is_err());
        Ok(())
    }
}
