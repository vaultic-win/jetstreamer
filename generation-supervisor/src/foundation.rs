//! Offline transfer of ownership *records*. Legacy artifacts are never added
//! to the managed artifact namespace. A stale observation cannot authorize I/O.
use crate::{
    r2::{Bound, EpochStatus, parse_inventory},
    state::*,
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value as V, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::{Path, PathBuf},
    process::Command,
};

#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Cut {
    pub observation: Bound,
    pub publication: Bound,
    pub board: Bound,
    pub boot: String,
    pub gaps: BTreeMap<u64, String>,
    pub additional: BTreeMap<u64, Vec<Bound>>,
    pub external: BTreeMap<u64, V>,
    pub audits: BTreeMap<u64, Bound>,
}
#[derive(Debug, Serialize, Deserialize)]
pub struct Summary {
    pub first: u64,
    pub last: u64,
    pub sampled: i64,
    pub next: i64,
    pub cut: String,
    pub board_revision: u64,
    pub pairs: u64,
    pub missing: u64,
    pub statuses: usize,
    pub gates: usize,
    pub historical_audits: usize,
    pub external_reports: usize,
    pub active_at_cut: usize,
    pub owners_matched: usize,
    pub held: usize,
}
fn num(x: &V) -> Result<u64> {
    x.as_u64().context("expected unsigned integer")
}
fn string(x: &V) -> Result<&str> {
    x.as_str().context("missing string")
}
fn list(x: &V) -> Result<&Vec<V>> {
    x.as_array().context("missing array")
}
fn ts(x: &V) -> Result<i64> {
    Ok(chrono::DateTime::parse_from_rfc3339(string(x)?)?.timestamp())
}
fn bound(x: &V) -> Result<Bound> {
    Ok(serde_json::from_value(x.clone())?)
}
fn path_sha(x: &V, k: &str) -> Result<Bound> {
    Ok(Bound {
        path: string(&x[k])?.into(),
        sha256: string(&x[format!("{k}_sha256")])?.into(),
    })
}
/// Only read files named by digest-bound records. No user-controlled commands
/// or privileged copy into the state directory. Sudo is opt-in and noninteractive.
struct Reader {
    sudo: bool,
}
impl Reader {
    fn bytes(&self, r: &Bound) -> Result<Vec<u8>> {
        r.validate()?;
        let p = &r.path;
        let bytes = if self.sudo {
            ensure!(
                p.starts_with("/var/lib/jetstreamer")
                    || p.starts_with("/home/ubuntu/.codex/diagnostics")
                    || p.starts_with("/home/ubuntu/.jetstreamer-private"),
                "unexpected receipt root"
            );
            ensure!(
                matches!(
                    p.extension().and_then(|x| x.to_str()),
                    Some("json" | "html")
                ),
                "only metadata receipts may be read"
            );
            let output = Command::new("/usr/bin/sudo")
                .args(["-n", "/usr/bin/head", "-c", "16777217", "--"])
                .arg(p)
                .output()?;
            ensure!(
                output.status.success() && output.stdout.len() <= 16777216,
                "unavailable or oversize receipt {}",
                p.display()
            );
            output.stdout
        } else {
            r.read()?
        };
        ensure!(
            sha(&bytes) == r.sha256,
            "evidence digest changed for {}",
            p.display()
        );
        Ok(bytes)
    }
    fn json(&self, r: &Bound) -> Result<V> {
        serde_json::from_slice(&self.bytes(r)?)
            .with_context(|| format!("decoding {}", r.path.display()))
    }
    fn deref(&self, x: &V) -> Result<V> {
        self.json(&bound(x)?)
    }
}
pub(crate) fn read_metadata(r: &Bound, sudo: bool) -> Result<V> {
    Reader { sudo }.json(r)
}
pub(crate) fn process_exe(pid: u32, sudo: bool) -> Result<PathBuf> {
    let path = format!("/proc/{pid}/exe");
    if let Ok(p) = fs::read_link(&path) {
        return Ok(p);
    }
    ensure!(sudo, "cannot access process executable");
    let cmd = Command::new("/usr/bin/sudo")
        .args(["-n", "/usr/bin/readlink", "--", &path])
        .output()?;
    ensure!(cmd.status.success(), "cannot read process executable");
    Ok(String::from_utf8(cmd.stdout)?.trim_end().into())
}
pub fn matches_process(o: &Owner, sudo: bool) -> bool {
    (||->Result<()>{
 ensure!(!o.remote&&o.boot==boot()?&&o.pid>1&&ticks(o.pid)?==o.ticks,"identity changed");
 ensure!(o.unit.ends_with(".service")&&o.unit.bytes().all(|b|b.is_ascii_alphanumeric()||b"-._@".contains(&b))&&!o.unit.starts_with('-'),"unsafe unit");
 let cmd=Command::new("/usr/bin/systemctl").args(["show","--no-pager","--property=Id,InvocationID,ActiveState,SubState,MainPID,ControlGroup,MemoryMax,MemorySwapMax,AllowedCPUs,NRestarts","--",&o.unit]).output()?;
 let text=String::from_utf8(cmd.stdout)?;
 let kv:BTreeMap<_,_>=text.lines().filter_map(|s|s.split_once('=')).collect();
 for (k,v) in [("Id",o.unit.clone()),("InvocationID",o.iid.clone()),("ActiveState","active".into()),("SubState","running".into()),("MainPID",o.pid.to_string()),("ControlGroup",o.cgroup.clone()),("MemoryMax",o.ram.to_string()),("MemorySwapMax","0".into()),("AllowedCPUs",o.cpus.clone()),("NRestarts","0".into())]{
 ensure!(kv.get(k)==Some(&v.as_str()),"service changed");
 }
 ensure!(cmd.status.success() && process_exe(o.pid,sudo)?==Path::new(&o.exe)&&
 fs::read_to_string(format!("/proc/{}/cgroup",o.pid))?.trim()==format!("0::{}",o.cgroup)&&ticks(o.pid)?==o.ticks,"process changed");
 Ok(())})().is_ok()
}
fn owner(r: &Reader, c: &Cut, host: &str, claim: &V) -> Result<Owner> {
    let (unit, launch, producer) = if claim["producer"].is_object() {
        (
            &claim["producer"],
            r.json(&path_sha(claim, "launch_receipt")?)?,
            true,
        )
    } else {
        r.deref(&claim["evidence"][0])?;
        (&claim["unit"], r.deref(&claim["evidence"][1])?, false)
    };
    let actual = &launch["owner"];
    for k in ["MainPID", "InvocationID", "Id", "ControlGroup"] {
        ensure!(unit[k] == actual[k], "launch {k} differs from fleet")
    }
    let mut o = Owner {
        host: host.into(),
        unit: string(&unit["Id"])?.into(),
        boot: c.boot.clone(),
        iid: string(&unit["InvocationID"])?.into(),
        pid: string(&unit["MainPID"])?.parse()?,
        ticks: num(&launch["process_start_ticks"])?,
        cgroup: string(&unit["ControlGroup"])?.into(),
        exe: string(if producer {
            &launch["node_path"]
        } else {
            &launch["argv"][0]
        })?
        .into(),
        ram: string(&actual["MemoryMax"])?.parse()?,
        cpus: string(&actual["AllowedCPUs"])?.into(),
        phase: string(&claim["phase"])?.into(),
        observed: ts(&claim["sampled_at_utc"])?,
        matched: false,
        remote: false,
    };
    ensure!(
        o.iid.len() == 32 && o.cgroup == format!("/system.slice/{}", o.unit),
        "bad unit identity"
    );
    o.matched = matches_process(&o, r.sudo);
    Ok(o)
}
impl Cut {
    pub fn import(&self, db: &State, sudo: bool) -> Result<Summary> {
        let r = Reader { sudo };
        let cfg = &db.config;
        ensure!(
            (cfg.first, cfg.last) == (201, 300),
            "Foundation imports require 201-300"
        );
        let id = sha(serde_json::to_vec(self)?);
        if let Some(old) = get::<String>(&db.conn, "import")? {
            ensure!(old == id, "new source must not overwrite imported work");
            let summary: String =
                db.conn
                    .query_row("SELECT data FROM imports WHERE hash=?", [id], |x| x.get(0))?;
            return Ok(serde_json::from_str(&summary)?);
        }
        ensure!(
            db.paused()? && db.epochs()?.iter().all(|e| e.version == 0),
            "import only into a new paused state"
        );
        let cut = r.json(&self.observation)?;
        let publication = r.json(&self.publication)?;
        let board = r.deref(&publication["dashboard"])?;
        ensure!(
            publication["accepted_fleet"] == cut["fleet"]
                && board["accepted_fleet"] == cut["fleet"]
                && board["native_observer"] == cut["observer"],
            "mixed observation / board"
        );
        let fleet = r.deref(&cut["fleet"])?;
        let obs = r.deref(&cut["observer"])?;
        let sampled = ts(&fleet["sampled_at_utc"])?;
        let next = ts(&obs["cadence"]["next_routine_observation_not_before_utc"])?;
        ensure!(
            fleet["schema"] == "jetstreamer-horizon-campaign-fleet-v1"
                && fleet["observer_receipt"] == cut["observer"]["path"]
                && fleet["observer_sha256"] == cut["observer"]["sha256"]
                && ts(&obs["recorded_at_utc"])? == sampled
                && ts(&board["sampled_at"])? == sampled
                && next >= sampled + 1800,
            "unmatched observer or cadence"
        );
        r.json(&path_sha(&fleet, "plan")?)?;
        for control in cut["controls"]
            .as_object()
            .context("missing controls")?
            .values()
        {
            r.deref(control)?;
        }
        let frame = r.json(&self.board)?;
        let html = Bound {
            path: self.board.path.with_file_name("dashboard.html"),
            sha256: string(&board["sha256"])?.into(),
        };
        ensure!(
            ts(&frame["sampled_at"])? == sampled
                && frame["first_epoch"] == 201
                && frame["last_epoch"] == 300
                && r.bytes(&html)?.len() as u64 == num(&board["html_bytes"])?,
            "dashboard binding"
        );
        let raw = r.bytes(&bound(&board["inventory"])?)?;
        let inventory = parse_inventory(&raw, 201, 300)?;
        ensure!(
            serde_json::from_slice::<V>(&raw)? == fleet["inventory"],
            "inventory drift"
        );
        let status = r.deref(&publication["observed_status_inventory"])?;
        ensure!(
            board["status_inventory"] == publication["observed_status_inventory"],
            "mixed status inventory"
        );
        let mut statuses = BTreeMap::new();
        for (k, v) in publication["refreshed"]
            .as_object()
            .context("missing status receipts")?
        {
            let n = k.parse::<u64>()?;
            let receipt = r.deref(&v["completion"])?;
            let intent = r.deref(&receipt["intent"])?;
            let body = r.bytes(&bound(&receipt["readback"])?)?;
            ensure!(
                v["outcome"] == "refreshed"
                    && receipt["authenticated_exact_byte_readback"] == true
                    && receipt["sidecar_race_detected"] == false
                    && receipt["key"] == format!("epoch-{n}.epoch-status.json")
                    && receipt["key"] == intent["key"]
                    && body == r.bytes(&bound(&intent["payload"])?)?,
                "status readback mismatch for {n}"
            );
            EpochStatus::decode(n, &body, false)?;
            statuses.insert(n,json!({"receipt":v["completion"],"etag":receipt["etag"],"sha256":sha(&body),"key":receipt["key"],"payload":serde_json::from_slice::<V>(&body)?,"ownership":"legacy"}));
        }
        let mut covered = BTreeSet::new();
        for x in list(&status["absent"])? {
            ensure!(covered.insert(num(x)?), "repeated absent key")
        }
        for (k, s) in status["found"].as_object().context("missing statuses")? {
            let n = k.parse::<u64>()?;
            ensure!(
                covered.insert(n) && s["object"]["Key"] == format!("epoch-{n}.epoch-status.json"),
                "status identity"
            );
            r.deref(&s["readback"])?;
        }
        ensure!(
            covered.into_iter().eq(201..=300),
            "incomplete status inventory"
        );
        let rows = list(&fleet["epochs"])?;
        ensure!(
            rows.len() == 100 && inventory.entries.len() == 100,
            "incomplete cut"
        );
        let mut owners = BTreeMap::new();
        for x in list(&fleet["active"])? {
            let n = num(&x["epoch"])?;
            ensure!(
                (201..=300).contains(&n)
                    && owners.insert(n, owner(&r, self, &cfg.node, x)?).is_none(),
                "duplicate or foreign owner"
            )
        }
        let mut audit = BTreeMap::new();
        for (&n, reference) in &self.audits {
            let a = r.json(reference)?;
            let i = n.checked_sub(201).context("audit epoch")? as usize;
            let entry = fleet["inventory"]["entries"]
                .get(i)
                .context("audit outside range")?;
            let plugin = if a["plugin_report"]["path"].is_string() {
                r.deref(&a["plugin_report"])?
            } else {
                a["plugin_report"].clone()
            };
            let matched = a["authenticated_archive_identity"] == *entry
                || a["authenticated_inventory"] == *entry
                || a["root_post_inventory"]["entries"]
                    .as_array()
                    .is_some_and(|v| v.contains(entry));
            ensure!(
                a["epoch"] == n
                    && a["full_plugin_accepted"] == true
                    && plugin["full_epoch_verified"] == true
                    && plugin["report"]["epoch"] == n
                    && plugin["report"]["slots"] == 432000
                    && matched,
                "epoch {n} audit does not match accepted remote identity"
            );
            audit.insert(n,json!({"receipt":reference,"host":a["source_host"],"iid":a["invocation"],"accepted":a["accepted_at_utc"],"report":plugin["report"]}));
        }
        let mut summary = Summary {
            first: 201,
            last: 300,
            sampled,
            next,
            cut: id.clone(),
            board_revision: num(&board["revision"])?,
            pairs: inventory.ready_pairs as u64,
            missing: inventory.missing as u64,
            statuses: statuses.len(),
            gates: 0,
            historical_audits: audit.len(),
            external_reports: self.external.len(),
            active_at_cut: owners.len(),
            owners_matched: owners.values().filter(|o| o.matched).count(),
            held: 0,
        };
        let mut epochs = vec![];
        for (row, entry) in rows.iter().zip(&inventory.entries) {
            let n = entry.epoch;
            ensure!(row["epoch"] == n, "wrong row");
            let mut e = Epoch::new(n, sampled);
            e.imported = true;
            e.status = statuses.remove(&n);
            e.audit = audit.contains_key(&n);
            e.inventory =
                string(&fleet["inventory"]["entries"][(n - 201) as usize]["state"])?.into();
            e.archive_bytes = entry
                .archive_length
                .or_else(|| board["measurements"][n.to_string()]["archive_bytes"].as_u64())
                .unwrap_or(0);
            e.phase = match string(&row["state"])? {
                "remote-ready" => {
                    ensure!(e.inventory == "ready-pair", "false remote readiness");
                    Phase::ReadyPair
                }
                "not-yet-staged" => Phase::Reconcile,
                "blocked-qualification" | "failed-needs-repair" | "post-replay-pipeline" => {
                    Phase::Attention
                }
                _ => anyhow::bail!("unrecognized legacy phase for epoch {n}"),
            };
            e.held = !matches!(e.phase, Phase::Reconcile | Phase::ReadyPair);
            e.reason = string(&row["next_action"])?.to_owned();
            let lane = list(&frame["lanes"])?.iter().find(|l| l["epoch"] == n);
            if let Some(l) = lane {
                e.since = ts(&l["phase_started_at"]).unwrap_or(sampled);
                e.sample.at = sampled;
                e.sample.slot = l["slot"].as_u64();
                if let Some(reason) = l["attention"].as_str() {
                    e.reason = format!("{} · {}", string(&l["work"])?, reason)
                }
            }
            if let Some(msg) = self.gaps.get(&n) {
                e.reason = msg.clone();
                e.held = true;
            }
            if let Some(o) = owners.remove(&n) {
                e.phase = Phase::External;
                e.held = true;
                e.reason = format!(
                    "{} · {}",
                    o.phase,
                    if o.matched {
                        "matched at import, legacy owner"
                    } else {
                        "invocation no longer matches, collect original drain"
                    }
                );
                e.sample.sps =
                    board["measurements"][n.to_string()]["measured_slots_per_second"].as_f64();
                e.owner = Some(o);
            }
            if e.held {
                summary.held += 1;
            }
            for g in list(&row["gate_evidence"])? {
                bound(g)?.validate()?;
                summary.gates += 1;
            }
            if let Some(extra) = self.additional.get(&n) {
                for z in extra {
                    r.bytes(z)?;
                }
            }
            epochs.push(e);
        }
        ensure!(statuses.is_empty() && owners.is_empty(), "unmapped owners");
        db.transaction(|c|{
 for ((e,row),inv) in epochs.iter_mut().zip(rows).zip(&inventory.entries){
 let n=e.epoch;
 evidence(c,n,"predecessor",row)?;
 evidence(c,n,"inventory",inv)?;
 if let Some(x)=audit.get(&n){evidence(c,n,"accepted_playback",x)?;}
 if let Some(x)=self.external.get(&n){evidence(c,n,"external_pending_review",x)?;}
 if let Some(x)=self.additional.get(&n){evidence(c,n,"post_cut",x)?;}
 for k in ["diagnostics","pipelines"]{for x in list(&fleet[k])?.iter().filter(|x|x["epoch"]==n){
 let mut item=x.clone();
 for u in ["unit","producer"]{if let Some(unit)=item[u].as_object_mut(){unit.remove("ExecStart");}}
 evidence(c,n,k,&item)?;
 }}
 if let Some(m)=board["measurements"].get(n.to_string()){
 evidence(c,n,"measurement",&json!({"source":publication["dashboard"],"key":n.to_string(),"launch":m["launch"],"profile":m["profile"],"active_delivery_claim":m["active_delivery_claim"],"terminal_watcher":m["terminal_watcher"],"verifier_scope":m["verifier_scope"]}))?;
 }
 record(c,e,"imported")?;
 }
 evidence(c,0,"legacy_cut",self)?;put(c,"next_report",&next)?;put(c,"import",&id)?;
 c.execute("INSERT INTO imports VALUES(?,?,?)",rusqlite::params![id,now(),serde_json::to_string(&summary)?])?;
 event(c,None,"import_complete",&summary)
 })?;
        Ok(summary)
    }
}
