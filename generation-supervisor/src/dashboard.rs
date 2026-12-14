//! Publish only an enrolled board, with a revision precondition. Freeze
//! the document before updating, so an ambiguous response is recoverable.
use crate::{planner, state::*};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    fmt::Write,
    fs,
    os::unix::fs::MetadataExt,
    path::PathBuf,
    process::{Command, Stdio},
};
use uuid::Uuid;

#[derive(Serialize, Deserialize, Clone, Debug)]
#[serde(deny_unknown_fields)]
pub struct Board {
    pub id: Uuid,
    pub executable: crate::r2::Bound,
    pub grant: PathBuf,
    pub revision: u64,
    pub prior_sha256: String,
}
fn escape(s: &str) -> String {
    s.chars()
        .filter(|ch| !ch.is_control())
        .take(350)
        .collect::<String>()
        .replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
}
fn date(t: i64) -> String {
    chrono::DateTime::from_timestamp(t, 0)
        .map(|d| d.format("%Y-%m-%d %H:%M UTC").to_string())
        .unwrap_or_default()
}
pub fn render(db: &State, at: i64) -> Result<String> {
    let intake = Intake::load(&db.conn, &db.config)?;
    let p = planner::latest(&db.conn)?.context("no complete forecast")?;
    let rows = db.epochs()?;
    let failures: std::collections::BTreeMap<u64, String> =
        get(&db.conn, "status_failures")?.unwrap_or_default();
    // Revision zero is the implicit campaign-wide policy. Preserve its
    // historical projection for synthetic rows used by the read-only view.
    let includes = |epoch: u64| intake.revision == 0 || intake.includes(epoch);
    let active = |epoch: u64| intake.revision == 0 || intake.in_range(epoch);
    let mut doc = String::from(
        r##"<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Generation supervisor</title><style>
 body{margin:0;background:#0c1521;color:#dae9ef;font:15px system-ui;font-variant-numeric:tabular-nums}main{margin:auto;padding:2rem;max-width:1200px} h1{font-size:clamp(23px,4vw,40px);margin:.4em 0}small,th{color:#9fb8ca;font-size:13px}b{color:#69e4c1}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:12px 8px;border-bottom:1px solid #263747}td:first-child{color:#81e5d1}section{overflow:auto}td:nth-child(3),td:nth-child(5){white-space:nowrap}th{position:sticky;top:0;background:#122235}.warn{color:#ffc879}progress{accent-color:#69e4c1;width:min(26rem,100%)}</style><main>"##,
    );
    let scoped = rows.iter().filter(|e| includes(e.epoch)).count();
    let carry = rows
        .iter()
        .filter(|e| intake.carry.contains(&e.epoch) && !e.delivery_complete())
        .count();
    let landed = rows
        .iter()
        .filter(|e| includes(e.epoch) && e.landed.is_some() && !e.held)
        .count();
    let verified = rows
        .iter()
        .filter(|e| includes(e.epoch) && e.delivery_complete())
        .count();
    let headline = if carry == 0 {
        format!("Epochs {}", escape(&intake.label().replace('-', "–")))
    } else {
        format!(
            "Epochs {} · {} unfinished carryover{}",
            escape(&intake.label().replace('-', "–")),
            carry,
            if carry == 1 { "" } else { "s" }
        )
    };
    write!(
        doc,
        "<small>{} / OBSERVED {} / PLAN {}</small><h1>{headline}</h1><b>{verified} verified</b> · {landed} new landings · {} earlier playback checks<br><progress max=\"{}\" value=\"{verified}\"></progress><p>{} range finish <b>{}</b> · {} to {}<br><small>{}</small></p>",
        escape(&db.config.node),
        date(at),
        p.id,
        rows.iter().filter(|e| includes(e.epoch) && e.audit).count(),
        scoped,
        if p.conditional {
            "Conditional"
        } else {
            "Expected"
        },
        date(p.eta),
        date(p.p10),
        date(p.p90),
        escape(&p.bottleneck)
    )?;
    if p.conditional {
        write!(
            doc,
            "<p class=\"warn\">Assumes capacity and blocked prerequisites are available by {}.</p>",
            date(p.assumed_release)
        )?;
    }
    if !failures.is_empty() {
        write!(
            doc,
            "<p class=\"warn\">{} status discrepancies remain open.</p>",
            failures.len()
        )?;
    }
    doc.push_str("<section><table><thead><tr><th>Epoch<th>State<th>Observed rate<th>Stage<th>Landing UTC<th>Next action</thead><tbody>");
    for (e, f) in rows.iter().zip(&p.epochs) {
        ensure!(e.epoch == f.epoch, "forecast does not cover range");
        let carryover = intake.carry.contains(&e.epoch);
        let excluded = !active(e.epoch) && !carryover;
        let rate = if at.abs_diff(e.sample.at) > 180 {
            "—".into()
        } else {
            match (e.sample.sps, e.sample.bps) {
                (Some(s), _) => format!("{s:.2} slots/s"),
                (_, Some(b)) => format!("{:.1} MB/s", b / 1e6),
                _ => "—".into(),
            }
        };
        let landing = if excluded {
            "Outside active range".into()
        } else if carryover && !e.delivery_complete() {
            "Carryover · finishing".into()
        } else if e.landed.is_some() {
            date(e.landed.unwrap_or(0))
        } else if f.plan_only {
            format!("{} (plan only)", date(f.eta))
        } else if f.stages.is_empty() {
            "—".into()
        } else {
            date(f.eta)
        };
        let err = failures
            .get(&e.epoch)
            .map(|_| " · Status reconciliation pending")
            .unwrap_or_default();
        let state = if excluded {
            "Outside active range".to_owned()
        } else if carryover {
            format!("Carryover · {}", e.phase.name())
        } else if e.delivery_complete() {
            "Verified".to_owned()
        } else {
            e.phase.name().to_owned()
        };
        let next = if excluded {
            "No new work".to_owned()
        } else if carryover {
            "Finish existing work".to_owned()
        } else if e.delivery_complete() {
            "Complete".to_owned()
        } else {
            e.reason.clone()
        };
        write!(
            doc,
            "<tr><td>{}<td>{}<td>{}<td>{}<td>{}<td>{}{err}",
            e.epoch,
            escape(&state),
            rate,
            if excluded {
                "—".to_owned()
            } else {
                f.observed_pct(e)
                    .map_or_else(|| "—".to_string(), |pct| format!("{pct:.1}%"))
            },
            landing,
            escape(&next)
        )?;
    }
    doc.push_str("</tbody></table></section></main></html>");
    Ok(doc)
}
impl Board {
    pub fn validate(&self, db: &State) -> Result<()> {
        self.executable.verify()?;
        let m = fs::symlink_metadata(&self.grant)?;
        ensure!(
            self.grant.canonicalize()? == self.grant
                && m.is_file()
                && m.mode() & 0o077 == 0
                && m.uid() == unsafe { libc::geteuid() }
                && self.revision > 0
                && self.prior_sha256.len() == 64,
            "untrusted dashboard binding"
        );
        if self.id.to_string() == "d8fe5c0e-93d6-8cca-8f97-0804a224ca5c" {
            ensure!(
                db.config.first == 201
                    && db.config.last == 300
                    && get::<String>(&db.conn, "import")?.is_some(),
                "wrong board enrollment"
            );
        }
        Ok(())
    }
    fn invoke(&self, args: &[&str]) -> Result<Value> {
        let r = Command::new(&self.executable.path)
            .env_clear()
            .env("PATH", "/usr/bin:/bin")
            .env("HOME", std::env::var_os("HOME").context("home")?)
            .args(["dashboard", "--json"])
            .args(args)
            .arg("--grant")
            .arg(&self.grant)
            .arg(self.id.to_string())
            .stdin(Stdio::null())
            .output()?;
        ensure!(
            r.status.success() && r.stdout.len() <= 16 << 20,
            "Gent dashboard command failed or exceeded output limit"
        );
        serde_json::from_slice(&r.stdout).context("invalid board response")
    }
    fn current(&self) -> Result<(u64, String)> {
        let v = self.invoke(&["get"])?;
        let html = v["board"]["html"]
            .as_str()
            .context("missing dashboard readback")?;
        let hash = sha(html);
        ensure!(v["board"]["html_sha256"] == hash, "board readback mismatch");
        Ok((v["revision"].as_u64().context("missing revision")?, hash))
    }
    pub fn publish(&self, db: &State, at: i64) -> Result<()> {
        self.validate(db)?;
        let last = get::<(u64, String)>(&db.conn, "board")?
            .unwrap_or((self.revision, self.prior_sha256.clone()));
        let dir = db.dir.join("boards").join(at.to_string());
        private(&dir)?;
        let html = dir.join("dashboard.html");
        let file = dir.join("intent.json");
        if !html.try_exists()? {
            publish(&html, render(db, at)?.as_bytes())?;
        }
        let hash = sha(fs::read(&html)?);
        if !file.try_exists()? {
            publish(
                &file,
                &serde_json::to_vec(
                    &json!({"previous":last,"id":self.id,"sha":hash,"request":Uuid::new_v4()}),
                )?,
            )?;
        }
        let intent: Value = serde_json::from_slice(&fs::read(&file)?)?;
        ensure!(
            intent["id"] == json!(self.id) && intent["sha"] == hash,
            "dashboard intent changed"
        );
        let before: (u64, String) = serde_json::from_value(intent["previous"].clone())?;
        let after = (before.0 + 1, hash);
        ensure!(last == before || last == after, "stale board intent");
        let current = self.current()?;
        if current == before {
            self.invoke(&[
                "update",
                "--request-id",
                intent["request"].as_str().context("board request")?,
                "--expected-revision",
                &before.0.to_string(),
                "--html-file",
                html.to_str().context("HTML path")?,
            ])?;
        } else {
            ensure!(current == after, "another operator changed the board")
        }
        ensure!(self.current()? == after, "board publication not confirmed");
        db.transaction(|c| {
            put(c, "board", &after)?;
            evidence(c, 0, "board_readback", &intent)?;
            Ok(())
        })
    }
}
