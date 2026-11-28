//! Qualify the historical fleet references left by the retired epoch 144 continuation.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, OpenOptions},
    io::Read,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};
const BASE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/closed168-trace-144-index-inputs-20261128-v1";
const OWNER: &str = "/home/sol/.jetstreamer-private/checkpoint-continuation-144-20261022-v1";
const WRITABLE: &str = "/home/sol/.jetstreamer-private/checkpoint-continuation-144-20261022-v1 /home/sol/.jetstreamer-private/checkpoint-continuation-144.lock";
const UNIT: &str = "horizon-qualify-144-checkpoint-continuation-20261022-v1.service";
const IID: &str = "8fddd3ef045c4fe5b12c7d25f43a4b73";
const LEAF: &str = "epoch-144-bafyreianyhobexxhai2hkddft54xswxxdcs5dhah42csnqw3nzwtakcxsq-mainnet-cid-to-offset-and-size.index";
const PLAN: &str =
    "/usr/local/lib/jetstreamer/horizon-continuation144-launch-plan-20261022-v1/plan.json";
const PLAN_SHA: &str = "7d03772b0cbb865822eec517d3e856f0c28cbd7bbcb7e24ae58ed708647cf8df";
fn raw_record(p: &Path) -> Result<(Vec<u8>, String)> {
    ensure!(
        p.is_absolute() && fs::canonicalize(p)? == p,
        "indirect record {}",
        p.display()
    );
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(p)?;
    let before = f.metadata()?;
    ensure!(
        before.is_file() && before.len() <= 2 << 20,
        "invalid source {}",
        p.display()
    );
    let mut data = Vec::new();
    (&f).take(before.len() + 1).read_to_end(&mut data)?;
    let after = fs::symlink_metadata(p)?;
    ensure!(
        data.len() == before.len() as usize
            && before.ino() == after.ino()
            && before.dev() == after.dev()
            && before.ctime() == after.ctime()
            && before.ctime_nsec() == after.ctime_nsec(),
        "source changed"
    );
    let digest = format!("{:x}", Sha256::digest(&data));
    Ok((data, digest))
}
fn points(s: &str, selected: &[PathBuf]) -> bool {
    s.split(|c: char| c.is_ascii_whitespace() || "\\\"'(){}[]=,;|:".contains(c))
        .filter(|v| v.starts_with('/'))
        .any(|t| selected.iter().any(|p| p == Path::new(t)))
        || (s.contains("Path(") && s.contains(OWNER) && s.contains(LEAF))
}
fn terminal(v: &Value, cmd: &str) -> bool {
    let exact = v["Id"] == UNIT
        && v["InvocationID"] == IID
        && v["MainPID"] == "0"
        && v["ActiveState"] == "failed"
        && v["SubState"] == "failed"
        && v["NRestarts"] == "0";
    let expected = ["ControlPID", "Job", "TriggeredBy", "Triggers"];
    let consistent = expected
        .iter()
        .zip(["0", "", "", ""])
        .all(|(key, value)| v.get(key).is_none_or(|seen| *seen == value));
    let drained = expected
        .iter()
        .zip(["0", "", "", ""])
        .all(|(k, e)| v[*k] == e);
    let timed_out =
        v["Result"] == "timeout" && v["ExecMainStatus"] == "15" && v["ControlGroup"] == "";
    exact
        && consistent
        && (drained || timed_out)
        && v["ExecStart"]
            .as_str()
            .and_then(|s| s.split_once(" ; ignore_errors="))
            .is_some_and(|(argv, _)| argv == cmd)
}
const SUMMARY: &str = "4f7e24f15e2508d74a5d04ebfbb17c5779cf587f877b177f49236eda8e94f6cb";
const REPORT: &str = "b56f972a249dde2d435b403d58669201b0ba5da8e1c0aaec83e009b7ed4b54f4";
const BATCH: &str = "5214df506684f4e6af8400b53b2b8812deb908f2ad6d322fc5cd17b0a58bf3a5";
const OLD: &str = "/var/lib/jetstreamer/horizon-epoch144-assembly-only-admissions-20261022-v1/admission-20261022T025800Z-v3.json";
const OLD_SHA: &str = "6c7c087ef05c3ea4537c10ae895837871757e5c0dd07873c3d3cb5dc80816e19";
const PARTIAL: &str = "/var/lib/jetstreamer/horizon-recovered-resource-frames-20261029-v1/frame20261102T142809-cached145-retained-private154-delivery-terminal-retained-g6-g7-debt-observer-chain-v3.json";
const PARTIAL_SHA: &str = "3cfd1953f87ee55e23a080abb2349e483046f2825a9974c8636433fd3539e753";
const KEY: &str = "106168416";
fn document(p: &Path, expected: &str) -> Result<Value> {
    let (bytes, hash) = raw_record(p)?;
    ensure!(hash == expected, "changed {}", p.display());
    Ok(serde_json::from_slice(&bytes)?)
}
fn unresolved(v: &Value, scope: &[PathBuf]) -> bool {
    match v {
        Value::Object(o) => o
            .iter()
            .any(|(k, v)| points(k, scope) || unresolved(v, scope)),
        Value::Array(a) => a.iter().any(|v| unresolved(v, scope)),
        Value::String(s) => points(s, scope),
        _ => false,
    }
}
fn same_command(v: &Value, cmd: &str) -> bool {
    v.as_str()
        .and_then(|s| s.split_once(" ; ignore_errors="))
        .is_some_and(|(argv, _)| argv == cmd)
}
fn observed_owner(o: &mut Value, cmd: &str) -> Result<()> {
    ensure!(
        o["Id"] == UNIT
            && o["InvocationID"] == IID
            && o["NRestarts"] == "0"
            && same_command(&o["ExecStart"], cmd),
        "different historical invocation"
    );
    let running =
        o["MainPID"] == "3469649" && o["ActiveState"] == "active" && o["SubState"] == "running";
    let failed = o["MainPID"] == "0"
        && o["ActiveState"] == "failed"
        && o["SubState"] == "failed"
        && o["Result"] == "timeout"
        && o["ExecMainStatus"] == "15";
    ensure!(running || failed, "different historical phase");
    o.as_object_mut()
        .context("unit record")?
        .remove("ExecStart");
    Ok(())
}
fn fleet(f: &mut Value, scope: &[PathBuf], cmd: &str) -> Result<()> {
    ensure!(
        matches!(
            f["sampled_at_utc"].as_str(),
            Some(
                "2026-10-22T00:58:00Z"
                    | "2026-10-22T01:28:00Z"
                    | "2026-10-22T01:58:00Z"
                    | "2026-10-22T02:28:00Z"
                    | "2026-10-22T02:58:00Z"
            )
        ),
        "outside original interval"
    );
    observed_owner(&mut f["unit_census"][UNIT], cmd)?;
    for (key, field) in [
        ("active", "producer"),
        ("observer_diagnostics", "producer"),
        ("diagnostics", "unit"),
        ("transitions", "before"),
        ("transitions", "after"),
    ] {
        if let Some(a) = f[key].as_array_mut() {
            for d in a {
                if let Some(row) = d.get_mut(field) {
                    if row["ExecStart"].as_str().is_some_and(|s| points(s, scope)) {
                        observed_owner(row, cmd)?;
                    }
                }
            }
        }
    }
    Ok(())
}
fn closed_row(v: &mut Value, canonical: &Value) -> Result<()> {
    for field in [
        "InvocationID",
        "ExecStart",
        "MainPID",
        "NRestarts",
        "Result",
        "ActiveState",
        "SubState",
        "ExecMainStatus",
        "Restart",
    ] {
        ensure!(v[field] == canonical[field], "different original {field}");
    }
    v.as_object_mut()
        .context("original terminal")?
        .remove("ExecStart");
    Ok(())
}
fn census(f: &mut Value, scope: &[PathBuf], cmd: &str) -> Result<()> {
    let text = f["same_cycle_claim_census"]
        .as_str()
        .context("native unit census")?;
    let (_, argv) = cmd
        .split_once(" ; argv[]=")
        .context("systemd argument vector")?;
    let expected: Vec<_> = [UNIT, "loaded", "failed", "failed"]
        .into_iter()
        .chain(argv.split_ascii_whitespace())
        .collect();
    let lines = text
        .lines()
        .filter(|line| points(line, scope))
        .collect::<Vec<_>>();
    ensure!(
        lines.len() == 1 && lines[0].split_ascii_whitespace().eq(expected),
        "different textual census"
    );
    f.as_object_mut()
        .context("archived ledger")?
        .remove("same_cycle_claim_census");
    Ok(())
}
fn partial_frame(bytes: &[u8], hash: &str, scope: &[PathBuf], cmd: &str) -> Result<()> {
    ensure!(
        hash == PARTIAL_SHA && bytes.len() == 1_312_977 && bytes.ends_with(b"    },\n    "),
        "different partial frame"
    );
    // The final bytes end after a complete, unrelated unit and its separator. Read the
    // observed JSON prefix in memory. The historical file remains truncated on disk.
    let prefix = bytes
        .trim_ascii_end()
        .strip_suffix(b",")
        .context("no trailing separator")?;
    let mut doc = prefix.to_vec();
    doc.extend_from_slice(b"}}");
    let mut f: Value = serde_json::from_slice(&doc)?;
    ensure!(
        f["accepted_resource_lineage"] == true
            && f["archive_mutations"] == false
            && f["full_routine_completion_claimed"] == false
            && f["fleet_owner"]["InvocationID"] == "69bc503aea8f43b584ab77c7d5b1a195",
        "different frame owner"
    );
    let row = &mut f["native_census_after"][UNIT];
    ensure!(
        terminal(row, cmd) && row["ReadWritePaths"] == WRITABLE,
        "different archived PID1 row"
    );
    let o = row.as_object_mut().context("recorded native state")?;
    o.remove("ExecStart");
    o.remove("ReadWritePaths");
    ensure!(!unresolved(&f, scope), "extra reference in recorded bytes");
    Ok(())
}
fn check_extra(
    name: &str,
    problem: &Value,
    scope: &[PathBuf],
    old: &Value,
    cmd: &str,
) -> Result<(String, u64, &'static str)> {
    let (bytes, hash) = raw_record(Path::new(name))?;
    let size = bytes.len() as u64;
    if name == PARTIAL {
        ensure!(
            problem["error"] == "EOF while parsing a value at line 24895 column 4",
            "different partial diagnostic"
        );
        partial_frame(&bytes, &hash, scope, cmd)?;
        return Ok((hash, size, "archived resource observation"));
    }
    ensure!(
        problem["sha256"] == hash,
        "changed archived evidence {name}"
    );
    let mut f: Value = serde_json::from_slice(&bytes)?;
    let kind = match f["schema"].as_str().context("historical schema")? {
        "jetstreamer-horizon-campaign-fleet-v1" => {
            fleet(&mut f, scope, cmd)?;
            "archived resource observation"
        }
        "horizon-root-authoritative-campaign-event-ledger-v1" => {
            census(&mut f, scope, cmd)?;
            "archived resource observation"
        }
        "jetstreamer-private-epoch144-checkpoint-continuation-launch-v2" => {
            ensure!(
                f["epoch"] == 144
                    && f["unit"] == UNIT
                    && f["invocation_id"] == IID
                    && f["launched"] == true
                    && f["recorded_unix_seconds"] == 1792631596
                    && same_command(&f["expected_exec_start"], cmd),
                "different original launch"
            );
            f.as_object_mut().unwrap().remove("expected_exec_start");
            "closed 144 continuation evidence"
        }
        "jetstreamer-private144-assembly-only-v1" => {
            ensure!(
                f["no_replay"] == true
                    && f["epoch"] == 144
                    && f["invocation_id"] == "00ca9bfb862549f6b99117b1ce590365",
                "different assembly"
            );
            closed_row(&mut f["original_terminal"], old)?;
            "closed 144 continuation evidence"
        }
        "jetstreamer-private144-assembly-only-admission-v1" => {
            ensure!(
                name == OLD && hash == OLD_SHA && f["assembly_only_no_replay"] == true,
                "different assembly admission"
            );
            closed_row(&mut f["original_timeout"], old)?;
            for field in ["unit_census_before", "unit_census_after"] {
                let row = &mut f[field][UNIT];
                ensure!(terminal(row, cmd), "different assembly admission census");
                row.as_object_mut()
                    .context("recorded unit")?
                    .remove("ExecStart");
            }
            "closed 144 continuation evidence"
        }
        other => anyhow::bail!("unregistered historical document {other}"),
    };
    ensure!(!unresolved(&f, scope), "unclassified action in {name}");
    Ok((hash, size, kind))
}
fn main() -> Result<()> {
    let base = Path::new(BASE);
    let summary = document(&base.join("HISTORICAL_144_REVIEW_V2.json"), SUMMARY)?;
    ensure!(
        summary["selected"] == 776
            && summary["unresolved"] == 13
            && summary["report"]["sha256"] == REPORT,
        "review summary"
    );
    let report = document(
        Path::new(summary["report"]["path"].as_str().context("report path")?),
        REPORT,
    )?;
    ensure!(
        report["schema"] == "horizon-closed-144-historical-reference-review-v2"
            && report["archived_timeout_sha256"] == OLD_SHA
            && report["source_preview"]
                == "ae1915004689fe2d18fc390e43641c6d689c415df56e20e722361312be0c9897",
        "wrong first review"
    );
    let old = document(Path::new(OLD), OLD_SHA)?;
    let old = &old["original_timeout"];
    let cmd = old["ExecStart"]
        .as_str()
        .and_then(|s| s.split_once(" ; ignore_errors="))
        .context("original PID1 argv")?
        .0;
    let parent = Path::new(OWNER);
    let scope = [
        parent.to_owned(),
        parent.join("ledger"),
        parent.join("ledger/compact-indexes"),
        parent.join("ledger/compact-indexes/144"),
        parent.join("ledger/compact-indexes/144").join(LEAF),
    ];
    let mut registry = BTreeMap::new();
    for (name, o) in report["selected"]
        .as_object()
        .context("previously qualified")?
    {
        let kind = if name == PLAN {
            ensure!(
                o["sha256"] == PLAN_SHA && o["kind"] == "original sealed continuation plan",
                "different plan"
            );
            "closed 144 continuation evidence"
        } else {
            ensure!(
                o["kind"] == "closed 144 PID1 observation"
                    && o["terminal_rows"].as_u64().unwrap_or(0) > 0,
                "different original review"
            );
            "archived resource observation"
        };
        registry.insert(
            name.clone(),
            json!({"key":KEY,"kind":kind,"bytes":o["bytes"],"sha256":o["sha256"]}),
        );
    }
    ensure!(registry.len() == 776, "incomplete previous review");
    for (name, problem) in report["unresolved"].as_object().context("unresolved set")? {
        let (hash, bytes, kind) =
            check_extra(name, problem, &scope, old, cmd).with_context(|| name.clone())?;
        ensure!(
            registry
                .insert(
                    name.clone(),
                    json!({"key":KEY,"kind":kind,"bytes":bytes,"sha256":hash})
                )
                .is_none(),
            "repeated path"
        );
    }
    let native = document(
        &base.join("COMPLETE_aab78047e7df4cfbbb6d04ce2c315901.json"),
        BATCH,
    )?;
    let exact = native["blocked"][KEY]["staged"]
        .as_array()
        .context("native exclusions")?
        .iter()
        .map(|r| {
            r.as_str()
                .and_then(|s| s.strip_prefix("fleet "))
                .context("reference outside fleet lineage")
        })
        .collect::<Result<std::collections::BTreeSet<_>>>()?;
    ensure!(
        registry.len() == 789 && registry.keys().map(String::as_str).eq(exact),
        "different selected paths"
    );
    println!("{}", serde_json::to_string_pretty(&registry)?);
    Ok(())
}
