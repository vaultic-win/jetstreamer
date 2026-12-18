//! Source recovery is orthogonal to production ownership. It can inspect
//! receipts, ask for code and parse it, but has no release, replay workspace,
//! destination or executor. No changes to imported epochs or their artifacts.
mod agent;
mod capacity;
pub(crate) mod chat;
pub(crate) mod investigation;
pub(crate) mod lane;
pub(crate) use agent::goal::{clear_idle_targets, reset_idle};
pub(crate) use agent::local_playback_extents;
pub(crate) use capacity::group;
mod checkpoint;
mod checks;
pub(crate) mod traffic;

use crate::{auth, foundation, legacy_exit, planner, r2::Bound, state::*};
use anyhow::{Context, Result, ensure};
use rusqlite::{OptionalExtension, params};
use serde::{Deserialize, Serialize};
use serde_json::{Value as V, json};
use std::{
    collections::BTreeMap,
    path::PathBuf,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    thread::{self, JoinHandle},
};

pub struct Options {
    pub repository: PathBuf,
    pub revision: String,
    pub codex: PathBuf,
    pub probe_gcs: bool,
    pub investigate_replay: bool,
    pub repair_lanes: bool,
    pub billing_project: Option<String>,
}

#[derive(Default, Clone, Debug, Serialize, Deserialize)]
struct Work {
    stage: String,
    detail: String,
    summary: Option<String>,
    attempts: u32,
    checked: i64,
    due: i64,
    verified: usize,
    total: usize,
    context: String,
    basis: String,
    result: Option<String>,
    #[serde(default)]
    budget: Option<capacity::Budget>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    private_tail_check: Option<V>,
    #[serde(default)]
    tested: bool,
    #[serde(default)]
    refresh: bool,
    retries: u32,
    generation: i64,
}
fn key(n: u64) -> String {
    format!("recovery:{n}")
}
fn load(db: &State, n: u64) -> Result<Work> {
    Ok(get(&db.conn, &key(n))?.unwrap_or_default())
}
fn evidence_row(db: &State, n: u64, kind: &str, digest: Option<&str>) -> Result<Option<V>> {
    let row:Option<(String,String)>=db.conn.query_row(
        "SELECT sha,data FROM evidence WHERE epoch=? AND kind=? AND (?3 IS NULL OR sha=?3) ORDER BY rowid DESC LIMIT 1",
        params![n,kind,digest],|r|Ok((r.get(0)?,r.get(1)?))).optional()?;
    row.map(|(hash, raw)| {
        ensure!(sha(&raw) == hash, "evidence digest changed");
        Ok(serde_json::from_str(&raw)?)
    })
    .transpose()
}
pub fn explain(db: &State, n: u64) -> Result<V> {
    let mut v = explain_recovery(db, n)?;
    if let Some(agent) = lane::explain(db, n)? {
        v["epoch"] = json!(n);
        v["repair_agent"] = agent;
    }
    Ok(v)
}
fn explain_recovery(db: &State, n: u64) -> Result<V> {
    let investigation = investigation::explain(db, n)?;
    let Some(work) = get::<Work>(&db.conn, &key(n))? else {
        return Ok(investigation
            .map(|i| json!({"epoch":n,"investigation":i,"replay_authorized":false}))
            .unwrap_or_default());
    };
    let last = match &work.result {
        Some(id) => evidence_row(db, n, "recovery_advice", Some(id))?,
        None => None,
    };
    let context = evidence_row(db, n, "recovery_context", Some(&work.context))?;
    let source_check = evidence_row(db, n, "source_check", None)?;
    let mut view = json!({"epoch":n,"recovery":work,"last_advice":last,"inputs":context,"latest_source_check":source_check,"replay_authorized":false});
    if let Some(i) = investigation {
        view["investigation"] = i;
    }
    if n == 264 {
        view["gcs_check"] = json!({"checked":get::<i64>(&db.conn,"recovery_gcs_at")?,
            "next_check":get::<i64>(&db.conn,"recovery_gcs_due")?,
            "result":get::<V>(&db.conn,"recovery_gcs")?});
    }
    Ok(view)
}
fn projection(v: &V) -> V {
    let mut result = json!({});
    for field in [
        "epoch",
        "last_slot",
        "positions",
        "blocks",
        "skipped_slots",
        "recorded_positions",
        "archive_bytes",
        "first_recorded_slot",
        "warmup_positions",
        "checkpoint_recorded",
        "terminal_checkpoint_verified",
        "exit_status",
        "last_replay_slot",
        "root_physical_bytes_at_trip",
        "maximum_root_physical_bytes",
        "root_preserved",
        "timer_drained",
        "rooted",
        "required_ticks",
        "observed_ticks",
        "endpoints_matching_finalized_rpc",
        "entry_links",
        "transactions",
        "replay_admitted",
        "archive_ready",
        "authenticated_exact_byte_readback",
        "slot",
        "bootstrap_slot",
        "failed_slot",
        "full_poh_verified",
        "strict_overlap_verified",
        "producer_drained",
        "physically_drained",
        "guard_drained",
        "admission_issued",
        "publication_authorized",
        "automatic_retry",
    ] {
        if v[field].is_boolean() || v[field].is_u64() {
            result[field] = v[field].clone()
        }
    }
    result
}

fn handback(plan: &V) -> Result<V> {
    let member = &plan["members"][0];
    ensure!(
        plan["schema"] == "jetstreamer-sealed-deployment-plan-v1"
            && plan["destination"]
                == "/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1066-dec13-v4/worker/retained"
            && plan["members"].as_array().is_some_and(|a| a.len() == 1)
            && member["mode"] == "0555"
            && member["name"] == "jetstreamer-historical-worker-v1-6-20"
            && member["source"]
                == "/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1066-dec13-v4/worker/candidate.bin"
            && member["sha256"]
                == "8a9785d783717c87729882e66438333c174562ac310dd476b1c2ebd116e2819f",
        "unrecognized handback"
    );
    // Reproduce the plan/receipt distinction without opening the binary,
    // changing the rejected plan, invoking a sealer or producing a permit.
    ensure!(
        serde_json::from_value::<u32>(member["mode"].clone()).is_err(),
        "mode type"
    );
    let mode = 0o555_u32;
    Ok(
        json!({"plan_mode_observed":member["mode"],"plan_mode_required":mode,"receipt_mode_required":format!("{mode:04o}"),"candidate_untouched":true}),
    )
}
// Native terminal and physical exit facts outrank status refreshes. A single
// shared digest cannot displace the other observations for an epoch.
fn select(n: u64, refs: &[V], post: &[V]) -> Vec<V> {
    let mut rows = post.to_vec();
    let mut seen = rows
        .iter()
        .map(|v| v["sha256"].clone().to_string())
        .collect::<std::collections::HashSet<_>>();
    let number = n.to_string();
    let mut candidates = vec![];
    for v in refs.iter().rev() {
        let Some(p) = v["path"].as_str() else {
            continue;
        };
        if !p.ends_with(".json") {
            continue;
        }
        let rank = if capacity::record(n, p) {
            0
        } else if p.contains(&number) {
            if p.ends_with("/terminal.json")
                || p.ends_with("/poh-completion.json")
                || p.ends_with("/native-exit-evidence.json")
                || p.ends_with("/repair-backlog.json")
                || p.ends_with("/result.json")
            {
                1
            } else if p.ends_with("/verified-drain.json") || p.ends_with("/strict-overlap.json") {
                2
            } else {
                3
            }
        } else {
            continue;
        };
        candidates.push((rank, v));
    }
    candidates.sort_by_key(|(rank, _)| *rank);
    for (_, v) in candidates {
        if rows.len() >= 5 {
            break;
        }
        if seen.insert(v["sha256"].to_string()) {
            rows.push(v.clone());
        }
    }
    if rows.is_empty()
        && let Some(last) = refs.last()
    {
        rows.push(last.clone())
    }
    rows
}
fn receipts(db: &State, n: u64, sudo: bool) -> Result<(V, Option<V>)> {
    let mut tail = None;
    let row = evidence_row(db, n, "predecessor", None)?.context("no predecessor")?;
    ensure!(row["epoch"] == n, "scope");
    let mut checked = vec![];
    let mut facts = json!({});
    let mut missed = 0;
    let refs = row["gate_evidence"].as_array().context("no receipts")?;
    // Read recent, relevant samples, not thousands of superseded decisions.
    let post = evidence_row(db, n, "post_cut", None)?.unwrap_or_else(|| json!([]));
    let mut selected = select(n, refs, post.as_array().context("post-cut")?);
    // The imported predecessor lists only a host pressure qualification.
    // Include the archived private tail for estimates, never for enrollment.
    if n == 259
        && get::<String>(&db.conn, "import")?.as_deref()
            == Some("5e5cdb064685c3fb80af52274345be2248a30805c836e65ca8d45288ad10ea45")
    {
        selected.push(json!({
            "path":"/home/ubuntu/.jetstreamer-private/epoch259-source-preparation.hmlTd7/preflight-fr2-259-260-private-tail.json",
            "sha256":"48bfdb83140ab1886957c29290c7c1297a7c6fc29865c9949180428e874500c5"
        }));
    }
    for reference in &selected {
        let bound: Bound = serde_json::from_value(reference.clone())?;
        let Ok(v) = foundation::read_metadata(&bound, sudo) else {
            missed += 1;
            continue;
        };
        if capacity::record(n, bound.path.to_str().unwrap_or("")) {
            facts["workspace"] = capacity::terms(n, &v)?;
            if n == 259
                && bound.sha256
                    == "48bfdb83140ab1886957c29290c7c1297a7c6fc29865c9949180428e874500c5"
            {
                tail = Some(crate::replay::audit_tail(&v)?);
            }
        }
        if n == 230
            && bound.sha256 == "4a2a702679c2fcc6e1dff918f10fb84b3697e6e27a5d33a42919119de64c00d3"
        {
            facts["handback"] = handback(&v)?;
        }
        if n == 227
            && bound.sha256 == "9169f085af1cfb6fbf36836874d3e99339dd1b7650feb54f600adcaa0321cbe8"
        {
            ensure!(
                v["epoch"] == n
                    && v["physically_drained"] == true
                    && v["admission_issued"] == false
                    && v["failure"] == "admission_census Permission denied (os error 13)",
                "dispatch evidence"
            );
            let failure: Bound = serde_json::from_value(v["census_failure"].clone())?;
            ensure!(
                failure.sha256
                    == "824eaf12aa2b392680a71a4f1d51b4c4c42b530cb4a94aa5198849b94a604f96"
                    && v["worker_issued"] == false
                    && v["automatic_retry"] == false
                    && v["publication_authorized"] == false,
                "unrecognized census failure"
            );
            let refusal = foundation::read_metadata(&failure, sudo)?;
            ensure!(
                refusal["admission_issued"] == false
                    && refusal["error"] == "Permission denied (os error 13)",
                "census result"
            );
            let upload = db.epoch(256)?;
            facts["dispatch"] = json!({
                "failure": "Census EACCES before admission. Dispatcher drained.",
                "census_failure_sha256": failure.sha256,
                "concurrent_upload_matched": concurrent_upload(&upload, |o| foundation::matches_process(o, sudo)),
                "historical_syscall_known": false,
                "requires_fresh_census": true, "automatic_retry": false
            });
        }
        checked.push(json!({"sha256":bound.sha256,"facts":projection(&v)}));
    }
    // A local adapter check is independent of the archived incident. Do
    // not invalidate an existing source review or bill another model turn.
    Ok((
        json!({"receipts":checked,"unavailable":missed,"selected":selected.len(),"facts":facts}),
        tail,
    ))
}
fn native_sample(db: &State, sudo: bool) -> Result<V> {
    // Check the imported record again. A heartbeat cannot extend native evidence.
    let cut = evidence_row(db, 0, "legacy_cut", None)?.context("missing accepted cut")?;
    let completion =
        foundation::read_metadata(&serde_json::from_value(cut["observation"].clone())?, sudo)?;
    let fleet =
        foundation::read_metadata(&serde_json::from_value(completion["fleet"].clone())?, sudo)?;
    ensure!(
        fleet["schema"] == "jetstreamer-horizon-campaign-fleet-v1"
            && fleet["observer_sha256"] == completion["observer"]["sha256"]
            && fleet["observer_receipt"] == completion["observer"]["path"],
        "unmatched observer"
    );
    let recorded = fleet["recorded_unix_seconds"]
        .as_i64()
        .context("missing fleet timestamp")?;
    Ok(
        json!({"imported_fleet":completion["fleet"]["sha256"],"recorded_unix_seconds":recorded,
        "within_age_window":(0..=1800).contains(&now().saturating_sub(recorded)),"admission":false}),
    )
}
fn save(db: &State, n: u64, w: &Work) -> Result<()> {
    put(&db.conn, &key(n), w)
}
fn priority(n: u64) -> u64 {
    match n {
        230 => 0,
        231 => 1,
        227 => 2,
        229 => 3,
        224 => 4,
        264 => 5,
        212 => 6,
        266 => 7,
        _ => n,
    }
}
pub(crate) fn eligible(e: &Epoch) -> bool {
    e.imported
        && e.operation.is_none()
        && (e.held || e.inventory == "missing")
        && matches!(
            e.phase,
            Phase::Attention | Phase::Reconcile | Phase::External
        )
}
// A restricted diagnostic failed reading this exact uploader's executable
// link. The historical census did not name a syscall. Losing the match
// requires independent exit evidence and never implies that a slot is free.
fn concurrent_upload(e: &Epoch, live: impl FnOnce(&Owner) -> bool) -> bool {
    e.epoch == 256
        && e.imported
        && e.operation.is_none()
        && e.owner
            .as_ref()
            .is_some_and(|o| o.matched && legacy_exit::original_uploader(o) && live(o))
}
fn due(w: &Work, g: i64, worker_running: bool) -> bool {
    // Only an actual in-memory job may suppress polling. A discarded reply
    // or a failed database write can otherwise strand a Coding row forever.
    !worker_running && (w.generation != g || w.stage == "Coding" || w.due <= now())
}
// The only reproduced, editable import defect is the wrong flag order in
// the original synthetic store test. A source mapping, missing prerequisite
// or narrative in an imported report is never a request for a model turn.
fn needs_edit(e: &Epoch, w: &Work, source: Option<&str>) -> bool {
    eligible(e)
        && !e.held
        && e.owner.is_none()
        && e.epoch == 230
        && w.tested
        && w.verified > 0
        && w.verified == w.total
        && source == Some(checks::STORE_ORIGINAL)
}

struct Job {
    basis: String,
    worker: JoinHandle<Result<V>>,
}
pub struct Recovery {
    cfg: agent::Config,
    probe_gcs: bool,
    project: Option<String>,
    cancel: Arc<AtomicBool>,
    jobs: BTreeMap<u64, Job>,
    investigations: Option<investigation::Queue>,
    lanes: Option<lane::Queue>,
    gcs: Option<JoinHandle<Result<V>>>,
    next_poll: i64,
    sources: BTreeMap<&'static str, String>,
}

fn next_gcs_check(checked: i64, result: &V) -> i64 {
    let delay = if result["authenticated"] == true {
        1500
    } else if result["failure"].as_str().is_some_and(auth::needs_sign_in) {
        auth::SIGN_IN_RETRY_SECS
    } else {
        900
    };
    checked.saturating_add(delay)
}

impl Drop for Recovery {
    fn drop(&mut self) {
        self.cancel.store(true, Ordering::SeqCst);
        if let Some(q) = &mut self.investigations {
            q.join();
        }
        if let Some(q) = &mut self.lanes {
            q.join();
        }
        for job in std::mem::take(&mut self.jobs).into_values() {
            let _ = job.worker.join();
        }
        if let Some(gcs) = self.gcs.take() {
            let _ = gcs.join();
        }
    }
}
impl Recovery {
    pub fn start(db: &State, o: Options) -> Result<Self> {
        ensure!(
            db.config.node == node()?
                && ((db.config.first == 201
                    && db.config.last == 300
                    && get::<String>(&db.conn, "import")?.is_some())
                    || (o.repair_lanes
                        && !o.probe_gcs
                        && o.billing_project.is_none()
                        && get::<String>(&db.conn, "import")?.is_none())),
            "import checks require the local Foundation import"
        );
        let cfg = agent::Config::new(o.repository, o.revision, o.codex, db.dir.clone())?;
        let probe_gcs = o.probe_gcs || o.billing_project.is_some();
        if let Some(project) = o.billing_project.as_deref() {
            auth::billing_arg(project)?;
        }
        let rows = db.epochs()?;
        db.transaction(|c|{
            put(c,"recovery_generation",&db.generation)?;
            if o.repair_lanes {
                put(c,"lane-agent-generation",&db.generation)?;
                for e in &rows {
                    if !e.imported && (e.attempt>0 || e.phase==Phase::Repair) {chat::seed(c,e.epoch)?;}
                }
            }
            // Retry immediately when the probe or the selected billing project changes.
            let probe_id=sha(format!("personal-gcs-4:{probe_gcs}:{:?}",o.billing_project));
            if get::<String>(c,"probe_id")?.as_ref()!=Some(&probe_id) {
                put(c,"probe_id",&probe_id)?;
                put(c,"recovery_gcs_due",&0)?;
                c.execute("DELETE FROM settings WHERE k IN ('recovery_gcs','recovery_gcs_at')",[])?;
            } else if probe_gcs
                && let Some(checked) = get::<i64>(c, "recovery_gcs_at")?
                && let Some(result) = get::<V>(c, "recovery_gcs")?
            {
                // Shorten a sign-in wait saved by an older controller.
                let due = next_gcs_check(checked, &result);
                if get::<i64>(c, "recovery_gcs_due")?.is_some_and(|old| old > due) {
                    put(c, "recovery_gcs_due", &due)?;
                }
            }
            for e in rows.iter().filter(|e|eligible(e)&&!e.owner.as_ref().is_some_and(|o|o.matched)){
                let mut w=load(db,e.epoch)?;
                w.stage="Auditing".into(); w.detail="Inspect the imported evidence and source bindings".into();w.due=0;
                put(c,&key(e.epoch),&w)?;
            }
            event(c,None,"recovery_started",&json!({"generation":db.generation,"revision":cfg.revision,"client":cfg.cli_hash,"model":"gpt-6.3-astra","effort":"ultra","execution":false}))
        })?;
        Ok(Self {
            cfg,
            probe_gcs,
            project: o.billing_project,
            cancel: Arc::default(),
            jobs: BTreeMap::new(),
            investigations: o.investigate_replay.then(Default::default),
            lanes: o.repair_lanes.then(Default::default),
            gcs: None,
            next_poll: 0,
            sources: BTreeMap::new(),
        })
    }

    fn cloud(&mut self, db: &State) -> Result<()> {
        if !self.probe_gcs {
            return Ok(());
        }
        if self.gcs.as_ref().is_some_and(|task| task.is_finished()) {
            let res = self
                .gcs
                .take()
                .unwrap()
                .join()
                .unwrap_or_else(|_| Err(anyhow::anyhow!("GCS probe interrupted")));
            let ok = res.is_ok();
            let data = res
                .unwrap_or_else(|error| json!({"authenticated":false,"failure":error.to_string()}));
            db.transaction(|c| {
                let hash = evidence(c, 264, "recovery_gcs", &data)?;
                put(c, "recovery_gcs", &data)?;
                let checked = now();
                put(c, "recovery_gcs_at", &checked)?;
                put(c, "recovery_gcs_due", &next_gcs_check(checked, &data))?;
                let mut w = load(db, 264)?;
                w.due = 0;
                w.refresh = true;
                put(c, &key(264), &w)?;
                event(
                    c,
                    Some(264),
                    "recovery_gcs_checked",
                    &json!({"sha":hash,"accepted":ok}),
                )
            })?;
        }
        if self.gcs.is_none()
            && crate::state::Intake::load(&db.conn, &db.config)?.includes(264)
            && eligible(&db.epoch(264)?)
            && get::<i64>(&db.conn, "recovery_gcs_due")?.unwrap_or_default() <= now()
        {
            let project = self.project.clone();
            // Missing pin files only block this probe. Other owners must
            // still be checked and re-priced in the same tick.
            let cfg = self.cfg.clone();
            self.gcs = Some(
                thread::Builder::new()
                    .name("snapshot-metadata".into())
                    .spawn(move || {
                        let pins = cfg
                            .blob(auth::RECOVERY_PINS)
                            .map_err(|_| anyhow::anyhow!("Pinned snapshot source unavailable"))?;
                        auth::recovery_probe(project.as_deref(), &pins)
                    })?,
            );
        }
        Ok(())
    }

    fn inspect(&mut self, db: &State, e: &Epoch, sudo: bool) -> Result<()> {
        let n = e.epoch;
        let mut w = load(db, n)?;
        if !e.owner.as_ref().is_some_and(|o| o.matched)
            && !due(&w, db.generation, self.jobs.contains_key(&n))
        {
            return Ok(());
        }
        let owner = e.owner.as_ref();
        let exit = if owner.is_some() {
            let facts = legacy_exit::inspect(db, e, sudo)?;
            let id = evidence(&db.conn, n, "legacy_observation", &facts)?;
            put(
                &db.conn,
                &format!("exit:{n}"),
                &json!({"at":now(),"sha":id,"summary":facts["summary"]}),
            )?;
            if owner.is_some_and(|o| o.matched) {
                // A missing TCP sample cannot invalidate ownership or issue a retry.
                if n == 256 && traffic::sample(db, e, sudo, &facts["units"]).is_err() {
                    db.conn
                        .execute("DELETE FROM settings WHERE k='transport:256'", [])?;
                }
                db.conn
                    .execute("DELETE FROM settings WHERE k=?", [key(n)])?;
                return Ok(());
            }
            // No process details, invocation IDs, log strings or paths go to a model.
            json!({"summary":facts["summary"],"terminal":projection(&facts["terminal"]),"dispatch_failed":facts["dispatch_failed"],"full_poh":facts["full_poh_bound"],"strict":facts["strict_overlap_bound"]})
        } else {
            V::Null
        };
        // Revalidate even an old Queued row. Queues can outlive the
        // controller, or acquire an ownership hold before a slot opens.
        {
            w.stage = "Auditing".into();
            w.checked = now();
            w.detail = "Checking imported metadata digests".into();
            save(db, n, &w)?;
            let (mut data, tail_check) = receipts(db, n, sudo)?;
            w.private_tail_check = tail_check;
            if n == 264 {
                // Source estimates are local to the specified replay tree.
                // They cannot authorize a cap change or consume host space.
                let cap = self.cfg.blob("scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_native_source/cap-reconciliation.json")?;
                let pins = self.cfg.blob(auth::RECOVERY_PINS)?;
                data["facts"]["tree_forecast"] = checkpoint::cap_review(&cap, &pins)?;
            }
            let forecast = planner::latest(&db.conn)?;
            w.budget = capacity::price(
                n,
                &data["facts"]["workspace"],
                forecast.as_ref(),
                &db.epochs()?,
                &planner::observations(&db.conn)?,
            )?;
            // Keep timestamps and fluctuating disk counters out of the turn key.
            if let Some(b) = &w.budget {
                data["facts"]["estimate"] = b.inputs.clone();
            }
            w.refresh = false;
            w.verified = data["receipts"].as_array().context("receipt set")?.len();
            w.total = data["selected"].as_u64().unwrap_or(0) as usize;
            let gcs = if n == 264 {
                get::<V>(&db.conn, "recovery_gcs")?.unwrap_or_default()
            } else {
                V::Null
            };
            let verified_fix = checks::checked_source(&self.cfg, n, &data)?;
            w.tested = verified_fix.is_some();
            if let Some(proof) = &verified_fix {
                evidence(&db.conn, n, "source_check", proof)?;
                data["facts"]["writer_corrected"] = json!(true);
                data["facts"]["store_contract"] = proof["store_contract"].clone();
            }
            if exit["dispatch_failed"] == true && n == 231 {
                data["facts"]["native_sample"] = native_sample(db, sudo)?;
            }
            let source = if let Some((path, _)) = agent::target(n, w.tested) {
                if !self.sources.contains_key(path) {
                    self.sources.insert(path, sha(self.cfg.blob(path)?));
                }
                self.sources.get(path)
            } else {
                None
            };
            // Do not bill a second turn when an unrelated Git revision changes.
            // Every actual response still records the exact base revision.
            let problem = if gcs["authenticated"] == true {
                "All three pinned snapshot generations matched. Source and index qualification outstanding."
            } else if crate::repair::provider::safe(&e.reason) && e.reason.len() < 1600 {
                e.reason.as_str()
            } else {
                "Source qualification required"
            };
            let info = json!({"epoch":n,"observations":data,"exit":exit,"snapshot":gcs,"source":source,"rules":self.cfg.rule_hash,"problem":problem});
            let digest = evidence(&db.conn, n, "recovery_context", &info)?;
            if digest != w.context {
                w.context = digest;
                w.basis = sha(format!("{}:{n}:{}", db.config.id, w.context));
                w.result = None;
                w.retries = 0;
                w.summary = None;
            }
            w.generation = db.generation;
            w.checked = now();
            w.due = w.checked
                + if n == 227 || owner.is_some() || w.budget.is_some() {
                    60
                } else {
                    900
                };
            let closed = exit["full_poh"] == true && exit["strict"] == true;
            if closed || agent::source(n).is_none() {
                w.stage = "Recheck".into();
                w.detail = exit["summary"].as_str().unwrap_or(&e.reason).into();
            } else {
                if let Some(id) = &w.result {
                    let answer = evidence_row(db, n, "recovery_advice", Some(id))?
                        .context("missing result")?;
                    describe(&mut w, &answer);
                    if n == 230 && w.tested && w.stage == "Proposal" {
                        let source = self
                            .cfg
                            .blob(agent::target(n, true).context("missing diagnostic")?.0)?;
                        if answer["basis"] != w.basis
                            || !agent::stored_diagnostic(&source, &answer).unwrap_or(false)
                        {
                            w.stage = "Check failed".into();
                            w.summary = None;
                            w.detail = "Archived proposal failed the current diagnostic checks. Original evidence preserved.".into();
                        }
                    }
                } else if needs_edit(e, &w, source.map(String::as_str)) {
                    w.stage = "Queued".into();
                    w.detail = "Correct the synthetic store regression against the verified argument order".into();
                    w.due = 0;
                } else {
                    w.stage = "Recheck".into();
                    w.detail = exit["summary"].as_str().unwrap_or(problem).to_owned();
                    if w.tested {
                        w.detail = format!(
                            "Handback fix tested in source. Divergence still open. {}",
                            w.detail
                        );
                    }
                }
                if let Some(b) = &w.budget {
                    w.detail = format!("{} {}", b.summary(), w.detail);
                }
                if data["facts"]["dispatch"]["concurrent_upload_matched"] == true {
                    w.stage = "Recheck".into();
                    w.detail = "Epoch 256 uploader still active. Restricted process inspection returned EACCES. Check again after confirmed drain and before a fresh census.".into();
                }
                if gcs["authenticated"] == true
                    && let Some(at) = get::<i64>(&db.conn, "recovery_gcs_at")?
                    && let Some(time) = chrono::DateTime::from_timestamp(at, 0)
                {
                    let tag = if (0..=1800).contains(&(now() - at)) {
                        "matched"
                    } else {
                        "stale"
                    };
                    w.detail = format!(
                        "GCS metadata {tag} · 3/3 at {} UTC. {}",
                        time.format("%b %d %H:%M"),
                        w.detail
                    );
                }
                if let Some(error) = gcs["failure"].as_str() {
                    w.stage = "Recheck".into();
                    w.detail = error.to_owned();
                    w.due = get::<i64>(&db.conn, "recovery_gcs_due")?
                        .unwrap_or(w.due)
                        .max(now() + 1);
                }
                if let Some(gap) = tree_warning(&data["facts"]["tree_forecast"]) {
                    w.detail = format!("{gap} {}", w.detail);
                }
                if n == 231 && exit["dispatch_failed"] == true {
                    w.detail = exit["summary"].as_str().unwrap_or_default().to_owned();
                    w.stage = "Recheck".into();
                }
            }
            save(db, n, &w)?;
        }
        if w.stage == "Queued"
            && self.jobs.len()
                + self
                    .investigations
                    .as_ref()
                    .map_or(0, investigation::Queue::len)
                + self.lanes.as_ref().map_or(0, lane::Queue::len)
                < 6
            && !(n == 264 && self.gcs.is_some())
        {
            let context = evidence_row(db, n, "recovery_context", Some(&w.context))?
                .context("missing context")?;
            let mut query=db.conn.prepare("SELECT sha,data FROM evidence WHERE epoch=? AND kind='recovery_advice' ORDER BY rowid DESC LIMIT 6")?;
            let mut prior = vec![];
            for raw in query.query_map([n], |r| {
                Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
            })? {
                let (hash, body) = raw?;
                ensure!(sha(&body) == hash, "prior turn changed");
                let v: V = serde_json::from_str(&body)?;
                let mut turn = json!({"summary":v["advice"]["summary"],"next":v["advice"]["next"],"status":v["status"],"revision":v["revision"]});
                if prior.is_empty() {
                    turn["previous_edit"] =
                        json!([v["advice"]["original"], v["advice"]["replacement"]]);
                }
                prior.push(turn);
            }
            prior.reverse();
            let cfg = self.cfg.clone();
            let cancel = self.cancel.clone();
            let purpose = exit["summary"]
                .as_str()
                .or_else(|| context["problem"].as_str())
                .unwrap_or("Inspect pinned source");
            let prompt = json!({"session":format!("{}:{n}",db.config.id),"input":context,"previous":prior,"last_attempt":w.summary});
            let job = Job {
                basis: w.basis.clone(),
                worker: thread::Builder::new()
                    .name(format!("recover-{n}"))
                    .spawn(move || agent::run(cfg, n, prompt, cancel))?,
            };
            self.jobs.insert(n, job);
            w.stage = "Coding".into();
            w.checked = now();
            w.attempts += 1;
            w.detail = format!("Astra Ultra · {purpose}");
            db.transaction(|c| {
                put(c, &key(n), &w)?;
                event(
                    c,
                    Some(n),
                    "recovery_turn",
                    &json!({"turn":w.attempts,"basis":w.basis}),
                )
            })?;
        }
        Ok(())
    }

    fn collect(&mut self, db: &State) -> Result<()> {
        let finished = self
            .jobs
            .iter()
            .filter_map(|(&n, j)| j.worker.is_finished().then_some(n))
            .collect::<Vec<_>>();
        for n in finished {
            let job = self.jobs.remove(&n).unwrap();
            let outcome = job
                .worker
                .join()
                .unwrap_or_else(|_| Err(anyhow::anyhow!("interrupted")));
            let mut w = load(db, n)?;
            let e = db.epoch(n)?;
            if w.generation != db.generation
                || job.basis != w.basis
                || !eligible(&e)
                || e.held
                || e.owner.is_some()
            {
                continue;
            }
            db.transaction(|c|{
                w.checked=now();
                match outcome{
                    Ok(mut v)=>{
                        v["basis"]=json!(job.basis);
                        let id=evidence(c,n,"recovery_advice",&v)?;
                        if n==230 && w.tested && v["status"]=="syntax_checked" {
                            // The worker accepted the exact independently reproduced edit.
                            crate::repair::resources::source_progress(c,&e,&w.basis,&id)?;
                        }
                        if matches!(v["status"].as_str(),Some("edit_mismatch"|"syntax_error"|"contract_rejected")) && w.retries<2{
                            retry(&mut w,"Edit failed the parent’s source check. Revise against the original excerpt.");
                        }else{
                            w.result=Some(id);w.due=if w.refresh||matches!(n,227|231|264) {0}else if w.budget.is_some(){now()+60}else{now()+900};describe(&mut w,&v);
                        }
                    }
                    Err(error)=>{
                        let why=match error.to_string().as_str(){
                            "advisor protocol"=>"Invalid agent reply. Retrying the same epoch.",
                            "missing provider access"=>"Codex provider login unavailable. Retrying.",
                            "advisor process"=>"Codex turn interrupted or failed. Retrying.",
                            _=>"Check the pinned source and advisor bindings again.",
                        };
                        retry(&mut w,why);
                    }
                }
                put(c,&key(n),&w)?;event(c,Some(n),"recovery_turn_finished",&json!({"stage":w.stage,"turn":w.attempts,"evidence":w.result,"next":w.due}))
            })?;
        }
        Ok(())
    }
    pub(crate) fn investigate(
        &mut self,
        db: &State,
        runtime: &crate::engine::Config,
    ) -> Result<()> {
        if let Some(q) = &mut self.lanes {
            q.tick(
                db,
                runtime,
                &self.cfg,
                &self.cancel,
                runtime
                    .limits
                    .max_lanes
                    .max(6)
                    .saturating_sub(self.jobs.len()),
            )?;
        }
        if let Some(q) = &mut self.investigations {
            q.tick(
                db,
                &self.cfg,
                &self.cancel,
                6usize.saturating_sub(self.jobs.len()),
            )?;
        }
        Ok(())
    }
    pub fn tick(&mut self, db: &State, sudo: bool) -> Result<()> {
        self.collect(db)?;
        let cloud = self.cloud(db);
        if now() < self.next_poll {
            return cloud;
        }
        let mut rows = db.epochs()?;
        let intake = crate::state::Intake::load(&db.conn, &db.config)?;
        rows.retain(|e| intake.includes(e.epoch) || e.owner.as_ref().is_some_and(|o| o.matched));
        rows.sort_by_key(|e| priority(e.epoch));
        for e in rows.iter().filter(|e| eligible(e)) {
            if e.owner.as_ref().is_some_and(|o| o.matched)
                && get::<V>(&db.conn, &format!("exit:{}", e.epoch))?
                    .is_some_and(|r| r["at"].as_i64().unwrap_or(0) > now() - 60)
            {
                continue;
            }
            if self.inspect(db, e, sudo).is_err() {
                let mut w = load(db, e.epoch)?;
                w.generation = db.generation;
                retry(
                    &mut w,
                    "Receipt or owner check failed. Rechecking without changing ownership.",
                );
                save(db, e.epoch, &w)?;
            }
        }
        self.next_poll = now() + 3;
        cloud
    }
}
fn tree_warning(review: &V) -> Option<String> {
    let limit = review["requested_tree_bytes"].as_u64()?;
    let estimate = review["recent_slope_bytes"].as_u64()?;
    let gap = estimate.checked_sub(limit)?;
    (gap > 0).then(|| {
        format!(
            "Tree cap {} GiB · recent forecast {:.1} GiB · {:.1} GiB over cap.",
            limit / planner::GIB,
            estimate as f64 / planner::GIB as f64,
            gap as f64 / planner::GIB as f64
        )
    })
}
fn retry(w: &mut Work, why: &str) {
    w.retries = w.retries.saturating_add(1);
    w.checked = now();
    w.stage = "Retry".into();
    w.detail = why.into();
    w.summary = Some(why.into());
    w.due = w.checked + (30i64 << w.retries.min(5)).min(900);
}
fn describe(w: &mut Work, v: &V) {
    w.stage = match v["status"].as_str() {
        Some("syntax_checked") => "Proposal",
        Some("analysis") if w.tested => "Tested",
        Some("analysis") => "Reviewed",
        _ => "Check failed",
    }
    .into();
    w.detail = v["advice"]["next"]
        .as_str()
        .unwrap_or("Inspect source proposal")
        .to_owned();
    w.summary = v["advice"]["summary"].as_str().map(str::to_owned);
    if w.tested {
        w.detail = format!(
            "Handback fix tested in source. Divergence still open. {}",
            w.detail
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn select_deduplicates_receipts_and_prioritizes_terminal_and_price() {
        let mut refs = vec![
            json!({"path":"/horizon281-282-workspace-v189-a1/assessment.json","sha256":"aa"}),
            json!({"path":"/old/281/terminal.json","sha256":"bb"}),
        ];
        refs.extend((0..20).map(|_| json!({"path":"/old/281/completion.json","sha256":"cc"})));
        let post = json!({"path":"/correction.json","sha256":"dd"});
        let selected = select(281, &refs, std::slice::from_ref(&post));
        assert_eq!(
            selected,
            [post, refs[0].clone(), refs[1].clone(), refs[2].clone()]
        );
        assert_eq!(select(281, &refs, &refs[..1]).len(), 3);
        assert_eq!(select(275, &[], &[]).len(), 0);
    }

    #[test]
    fn retry_scope_and_restart_fences() {
        let mut e = Epoch::new(212, now());
        assert!(!eligible(&e));
        e.imported = true;
        e.held = true;
        assert!(eligible(&e));
        e.operation = Some(uuid::Uuid::new_v4());
        assert!(!eligible(&e));
        let mut w = Work {
            generation: 1,
            stage: "Coding".into(),
            ..Default::default()
        };
        assert!(!due(&w, 1, true));
        assert!(due(&w, 1, false));
        assert!(due(&w, 2, false));
        retry(&mut w, "check");
        assert!(!due(&w, 1, false));
        assert!(w.due > w.checked);
        for _ in 0..30 {
            retry(&mut w, "check");
        }
        assert_eq!(w.due - w.checked, 900);
        let answer = json!({"status":"syntax_checked","advice":{"summary":"s","next":"n"}});
        describe(&mut w, &answer);
        assert_eq!(w.stage, "Proposal");
        assert!(!w.tested);
    }

    #[test]
    fn tree_gap_is_a_forecast_and_does_not_consume_disk() {
        let review =
            json!({"requested_tree_bytes":484*planner::GIB,"recent_slope_bytes":768157337366_u64});
        let warning = tree_warning(&review).unwrap();
        assert!(warning.contains("484 GiB") && warning.contains("231.4 GiB over cap"));
        assert_eq!(tree_warning(&V::Null), None);
        assert_eq!(
            tree_warning(&json!({"requested_tree_bytes":1000,"recent_slope_bytes":800})),
            None
        );
    }

    #[test]
    fn restricted_census_dependency_tracks_only_the_original_uploader() {
        let mut e = Epoch::new(256, now());
        e.imported = true;
        e.owner = Some(Owner {
            host: "local".into(),
            unit: "horizon-upload-256-recovery-reader-dec13-v1.service".into(),
            boot: "6d947943-ee2d-44ea-a0b5-bf86f46c9f1f".into(),
            iid: "9090da0046434fa5892be998b79f78f6".into(),
            pid: 3236557,
            ticks: 31200480,
            cgroup: "/system.slice/test".into(),
            exe: "/test".into(),
            ram: 1,
            cpus: "1".into(),
            phase: "upload-readback".into(),
            observed: now(),
            matched: true,
            remote: false,
        });
        assert!(concurrent_upload(&e, |_| true));
        assert!(!concurrent_upload(&e, |_| false));
        for (field, replacement) in [
            ("boot", json!("other")),
            ("ticks", json!(9)),
            ("iid", json!("new")),
            ("pid", json!(100)),
            ("remote", json!(true)),
            ("matched", json!(false)),
            ("unit", json!("other.service")),
        ] {
            let mut v = serde_json::to_value(&e).unwrap();
            v["owner"][field] = replacement;
            let other: Epoch = serde_json::from_value(v).unwrap();
            assert!(!concurrent_upload(&other, |_| panic!(
                "must reject {field} before querying"
            )));
        }
        e.owner = None;
        assert!(!concurrent_upload(&e, |_| true));
    }

    fn offline(path: &std::path::Path) -> Recovery {
        Recovery {
            cfg: agent::Config {
                repo: path.into(),
                revision: "0".repeat(40),
                root: path.into(),
                cli: "/nonexistent".into(),
                rustfmt: "/nonexistent".into(),
                cli_hash: "".into(),
                rule_hash: "dummy".into(),
            },
            probe_gcs: false,
            project: None,
            cancel: Arc::default(),
            jobs: BTreeMap::new(),
            investigations: None,
            lanes: None,
            gcs: None,
            next_poll: 0,
            sources: BTreeMap::new(),
        }
    }

    #[test]
    fn recovery_rechecks_sign_in_every_minute_then_resumes_normal_cadence() {
        let rejected =
            |stderr: &[u8]| json!({"authenticated":false,"failure":auth::classify(stderr)});
        assert_eq!(next_gcs_check(100, &rejected(b"invalid_rapt")), 160);
        assert_eq!(next_gcs_check(160, &rejected(b"login required")), 220);
        assert_eq!(next_gcs_check(220, &json!({"authenticated":true})), 1720);
        assert_eq!(next_gcs_check(100, &rejected(b"429")), 1000);
        assert_eq!(next_gcs_check(100, &rejected(b"403")), 1000);
    }

    #[test]
    fn missing_gcs_pin_does_not_starve_other_receipt_checks() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let campaign = Campaign::new(node()?, 201, 300, dir.path().join("data"))?;
        let db = State::open(&dir.path().join("state"), Some(campaign), true)?;
        for n in [227, 264] {
            let mut e = db.epoch(n)?;
            e.imported = true;
            e.held = true;
            db.save(&mut e, "fixture")?;
        }
        let mut r = offline(dir.path());
        r.probe_gcs = true;
        let before = now();
        r.tick(&db, false)?;
        // The other epoch reached its missing receipt gate despite the
        // missing repository. Neither this test nor its probe can run gcloud.
        assert_eq!(load(&db, 227)?.stage, "Retry");
        let deadline = std::time::Instant::now() + std::time::Duration::from_secs(10);
        while r.gcs.as_ref().is_some_and(|j| !j.is_finished()) {
            assert!(std::time::Instant::now() < deadline);
            thread::sleep(std::time::Duration::from_millis(10));
        }
        r.cloud(&db)?;
        let view = explain(&db, 264)?;
        let check = &view["gcs_check"];
        assert_eq!(check["result"]["authenticated"], false);
        assert_eq!(
            check["result"]["failure"],
            "Pinned snapshot source unavailable"
        );
        assert!(check["checked"].as_i64().unwrap() >= before);
        assert_eq!(
            check["next_check"].as_i64().unwrap() - check["checked"].as_i64().unwrap(),
            900
        );
        assert!(r.gcs.is_none());
        assert!(r.jobs.is_empty());
        Ok(())
    }

    #[test]
    fn only_verified_unheld_store_regression_needs_an_edit() {
        let mut e = Epoch::new(230, now());
        e.imported = true;
        e.inventory = "missing".into();
        let mut w = Work {
            tested: true,
            verified: 1,
            total: 1,
            ..Default::default()
        };
        let original = Some(checks::STORE_ORIGINAL);
        assert!(needs_edit(&e, &w, original));
        assert!(!needs_edit(&e, &w, None));
        assert!(!needs_edit(&e, &w, Some("other")));
        w.verified = 0;
        assert!(!needs_edit(&e, &w, original));
        w.verified = 1;
        w.tested = false;
        assert!(!needs_edit(&e, &w, original));
        w.tested = true;
        e.held = true;
        assert!(!needs_edit(&e, &w, original));
        e.held = false;
        for n in [212, 227, 231, 264, 281] {
            e.epoch = n;
            assert!(!needs_edit(&e, &w, original));
        }
    }

    #[test]
    fn recheck_and_reopen_do_not_dispatch_duplicate_turns() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let campaign = Campaign::new(node()?, 201, 300, dir.path().join("data"))?;
        let path = dir.path().join("state");
        let db = State::open(&path, Some(campaign), true)?;
        let mut e = db.epoch(212)?;
        e.imported = true;
        e.held = true;
        db.save(&mut e, "fixture")?;
        let fact = json!({"epoch":212,"positions":45,"test_secret":"excluded"});
        let receipt = serde_json::to_vec(&fact)?;
        let file = dir.path().join("record212.json");
        publish(&file, &receipt)?;
        evidence(
            &db.conn,
            212,
            "predecessor",
            &json!({"epoch":212,"gate_evidence":[{"path":file,"sha256":sha(&receipt)}]}),
        )?;
        let mut r = offline(&path);
        r.sources
            .insert(agent::source(212).unwrap().0, "a".repeat(64));
        r.inspect(&db, &e, false)?;
        let mut w = load(&db, 212)?;
        assert_eq!(w.stage, "Recheck");
        assert_eq!(w.attempts, 0);
        assert!(r.jobs.is_empty() && w.due > w.checked);
        // A queued review from an older release must not bypass the new gate.
        w.stage = "Queued".into();
        w.due = 0;
        save(&db, 212, &w)?;
        r.inspect(&db, &e, false)?;
        w = load(&db, 212)?;
        assert_eq!(w.stage, "Recheck");
        assert!(r.jobs.is_empty());
        let ctx = evidence_row(&db, 212, "recovery_context", Some(&w.context))?.unwrap();
        assert_eq!(ctx["observations"]["receipts"][0]["facts"]["positions"], 45);
        assert!(!ctx.to_string().contains("excluded"));
        let prior = json!({"basis":w.basis,"status":"analysis","advice":{"summary":"example","next":"review"}});
        w.result = Some(evidence(&db.conn, 212, "recovery_advice", &prior)?);
        w.attempts = 1;
        save(&db, 212, &w)?;
        let epoch_before = db.epoch(212)?;
        drop(db);
        let db = State::open(&path, None, true)?;
        r.jobs.clear();
        r.cfg.revision = "1".repeat(40);
        r.inspect(&db, &e, false)?;
        assert!(r.jobs.is_empty());
        assert_eq!(load(&db, 212)?.stage, "Reviewed");
        assert_eq!(load(&db, 212)?.attempts, 1);
        let mut stranded = load(&db, 212)?;
        stranded.stage = "Coding".into();
        save(&db, 212, &stranded)?;
        r.inspect(&db, &e, false)?;
        assert_eq!(load(&db, 212)?.stage, "Reviewed");
        assert!(r.jobs.is_empty());
        assert_eq!(db.epoch(212)?, epoch_before);
        assert_eq!(explain(&db, 212)?["replay_authorized"], false);
        assert!(db.paused()?);
        Ok(())
    }
}
