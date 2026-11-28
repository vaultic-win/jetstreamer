//! Start the qualified private readers at assembler exit and collect their native
//! success. The sealed verifier owns the whole-roster admission and all scans.
#[allow(dead_code)]
mod custody;
use anyhow::{Context, Result, ensure};
use custody::{Bound, bound, reference, save, string};
use serde_json::{Value, json};
use std::{
    fs,
    io::{BufRead, BufReader},
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    time::{SystemTime, UNIX_EPOCH},
};

const BASE: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const ROOT: &str = "epoch167-exact-private-verification-20261128-v1";
const DONE: &str = "epoch167-assembly-20261127-v1/assembly-turnover-v1/PRIVATE_TERMINAL.json";
const PROVIDERS: &str = "epoch162-first-hourly-completion-20261127-v2";
const QUAL: &str = "690b224f6fd75dec8edce796f2c41ae5143df00930c958d99f04525277f2bd7c";
const FETCHER: &str = "epoch168-exact-private-verification-20261127-v1/tools-v1/dispatch.py";
const FETCH_SHA: &str = "4e5c88e4b1b173a71a88934dd811bf0582d81b7459c5ff8b5f46db6b20407795";
const CADENCE: &str = "horizon-archive-status-cadence-after172-20261120-v1.service";
const ASSEMBLY_END: &str = "horizon-167-private-assembly-native-terminal-20261128-v1.service";
const SCAN_PREFIX: &str = "horizon-167-private-archive-verify-";
const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const FAILURE: &str = "98e322203f7a4ed290d09fe03c09fe15";

fn base(name: &str) -> PathBuf {
    Path::new(BASE).join(name)
}
fn checked(path: PathBuf, sha: &str) -> Bound {
    Bound {
        path,
        sha256: sha.into(),
    }
}
fn call(cmd: &mut Command) -> Result<String> {
    let out = cmd.output()?;
    ensure!(
        out.status.success(),
        "{} exited {}: {}",
        cmd.get_program().to_string_lossy(),
        out.status,
        String::from_utf8_lossy(&out.stderr)
    );
    Ok(String::from_utf8(out.stdout)?.trim().to_owned())
}
fn native(binary: &Bound, args: &[&str]) -> Result<Bound> {
    binary.binary()?;
    Ok(serde_json::from_str(&call(
        Command::new(&binary.path).args(args),
    )?)?)
}
fn fetch() -> Result<()> {
    let previous = checked(base(FETCHER), FETCH_SHA);
    previous.binary()?;
    let head = call(
        Command::new("/usr/bin/python3")
            .args([
                "-IB",
                "-c",
                "import runpy,sys;print(runpy.run_path(sys.argv[1])['fetch']())",
            ])
            .arg(&previous.path),
    )?;
    ensure!(
        head.len() == 40 && head.bytes().all(|c| c.is_ascii_hexdigit()),
        "fetch returned no commit"
    );
    Ok(())
}
fn provider() -> Result<Bound> {
    let mut newest = None;
    for entry in fs::read_dir(base(PROVIDERS))? {
        let path = entry?.path();
        let Some(v) = path
            .file_name()
            .and_then(|n| n.to_str())
            .and_then(|s| s.strip_prefix("issued-price-v"))
            .and_then(|n| n.parse::<u32>().ok())
        else {
            continue;
        };
        let seal = path.join("deployment-seal-receipt.json");
        if v >= 41 && seal.try_exists()? && newest.as_ref().is_none_or(|(rank, _)| v > *rank) {
            newest = Some((v, seal));
        }
    }
    bound(&newest.context("no registered 167 capacity provider")?.1)
}
fn nonce<'a>(s: &'a str, prefix: &str, suffix: &str) -> Option<&'a str> {
    let n = s.strip_prefix(prefix)?.strip_suffix(suffix)?;
    (!n.is_empty() && n.bytes().all(|c| c.is_ascii_digit())).then_some(n)
}
fn selected_event(row: &Value) -> bool {
    if row["_UID"] != "0" {
        return false;
    }
    if row["_PID"] == "1" {
        let name = row["UNIT"].as_str().unwrap_or("");
        return matches!(row["MESSAGE_ID"].as_str(), Some(SUCCESS | FAILURE))
            && (name == ASSEMBLY_END
                || nonce(name, SCAN_PREFIX, ".service").is_some()
                || name == "horizon-retained-publish-168-20261128-v1.service");
    }
    row["_SYSTEMD_UNIT"] == CADENCE
        && row["MESSAGE"]
            .as_str()
            .is_some_and(|m| m.starts_with("{\"fleet\":"))
}

fn outstanding(root: &Path) -> Result<Option<(String, PathBuf)>> {
    let mut found = None;
    for entry in fs::read_dir(root)? {
        let path = entry?.path();
        let name = path
            .file_name()
            .unwrap()
            .to_str()
            .context("non-UTF8 attempt")?;
        if !name.starts_with("scan-") {
            continue;
        }
        let n = nonce(name, "scan-", "").context("unknown 167 attempt")?;
        ensure!(
            path.is_dir() && path.canonicalize()? == path,
            "redirected scan attempt"
        );
        if path.join("FAILED_CLOSED.json").try_exists()? {
            let failed = bound(&path.join("FAILED_CLOSED.json"))?.json()?;
            ensure!(
                failed["unit"] == format!("{SCAN_PREFIX}{n}.service")
                    && failed["canonical_writes"] == false
                    && !path.join("SCAN.json").try_exists()?,
                "conflicting 167 attempt close"
            );
            continue;
        }
        ensure!(found.is_none(), "multiple unfinished 167 attempts");
        found = Some((format!("{SCAN_PREFIX}{n}.service"), path));
    }
    Ok(found)
}
fn inspect() -> Result<Value> {
    let root = base(ROOT);
    let qa = checked(root.join("QUALIFICATION.json"), QUAL).json()?;
    let binary = reference(&qa, "binary")?;
    let scope = reference(&qa, "scope")?;
    binary.binary()?;
    let state: Value = serde_json::from_str(&call(
        Command::new(&binary.path)
            .arg("scope")
            .arg(&scope.path)
            .arg(&scope.sha256),
    )?)?;
    ensure!(
        state["epoch"] == 167 && state["fixture"] == false && state["scope"] == qa["scope"],
        "wrong scope"
    );
    let capacity = provider()?;
    ensure!(
        capacity.json()?["destination"] == json!(capacity.path.parent()),
        "wrong price provider"
    );
    Ok(
        json!({"scope":scope,"fetched_reader":state["reader_branch"],"price_provider":capacity,
        "assembler_terminal_present":base(DONE).try_exists()?,"existing_attempt":outstanding(&root)?,"canonical_writes":false}),
    )
}
fn check_event_service() -> Result<()> {
    let unit = "horizon-167-private-verification-events-20261128-v1.service";
    let cg = Path::new("/sys/fs/cgroup/system.slice").join(unit);
    let exe = base(ROOT).join("events-v1/receiver");
    let auth = bound(&base(ROOT).join("EVENTS.json"))?.json()?;
    let registered = reference(&auth, "receiver")?;
    registered.binary()?;
    let active = fs::metadata("/proc/self/exe")?;
    let sealed = fs::metadata(&exe)?;
    ensure!(
        registered.path == exe
            && auth["qualification"] == json!(checked(base(ROOT).join("QUALIFICATION.json"), QUAL))
            && active.dev() == sealed.dev()
            && active.ino() == sealed.ino()
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{unit}")
            && fs::read_to_string(cg.join("cpu.max"))?.trim() == "50000 100000"
            && fs::read_to_string(cg.join("memory.max"))?.trim() == (384u64 << 20).to_string()
            && fs::read_to_string(cg.join("memory.swap.max"))?.trim() == "0"
            && std::env::var("INVOCATION_ID")?.len() == 32,
        "use the registered native event service"
    );
    Ok(())
}
fn tick() -> Result<bool> {
    let root = base(ROOT);
    let qualification = checked(root.join("QUALIFICATION.json"), QUAL);
    let qa = qualification.json()?;
    let binary = reference(&qa, "binary")?;
    ensure!(
        qa["native_fixture_passed"] == true && binary.path == root.join("tools-v1/verify"),
        "private decoder qualification changed"
    );
    if !base(DONE).try_exists()? {
        println!("Waiting for the booked 167 assembler and its terminal receipt");
        return Ok(false);
    }
    if let Some((unit, dir)) = outstanding(&root)? {
        if dir.join("SCAN.json").try_exists()? {
            fetch()?;
            let result = native(
                &binary,
                &["finish167", dir.to_str().context("scan directory")?],
            )?;
            ensure!(
                result.path == dir.join("ACCEPTANCE.json"),
                "foreign scan result"
            );
            let v = result.json()?;
            ensure!(
                v["epoch"] == 167
                    && v["fixture"] == false
                    && v["scope"] == qa["scope"]
                    && v["canonical_writes"] == false,
                "foreign private acceptance"
            );
            let pointer = root.join("ACCEPTED.json");
            let doc = json!({"schema":"horizon-167-exact-private-verification-accepted-v1","acceptance":result,"epoch":167,"qualification":qualification,"scope":qa["scope"],"scan_unit":unit,"canonical_writes":false,"publication_authorized":false});
            let r = if pointer.try_exists()? {
                let r = bound(&pointer)?;
                ensure!(r.json()? == doc, "different accepted verifier");
                r
            } else {
                save(&pointer, &doc)?
            };
            println!("{}", serde_json::to_string(&r)?);
            return Ok(true);
        }
        let state = Command::new("/usr/bin/systemctl")
            .args([
                "show",
                "--all",
                "--property=ActiveState,SubState,InvocationID,Job",
                &unit,
            ])
            .output()?;
        ensure!(
            state.status.success() || state.status.code() == Some(4),
            "cannot inspect {unit}"
        );
        let state = String::from_utf8(state.stdout)?;
        println!(
            "{}",
            json!({"scan_unit":unit,"state":state,"complete_report":false})
        );
        return Ok(false);
    }
    ensure!(
        !root.join("ACCEPTED.json").try_exists()?,
        "accepted pointer without its 167 attempt"
    );
    fetch()?;
    let p = provider()?;
    let registration = p.json()?;
    ensure!(
        registration["members"]
            .as_array()
            .is_some_and(|m| m.iter().any(|row| row["name"] == "scan167_price.py")),
        "waiting for the common roster to enroll the private scanner and event receiver"
    );
    let launch = native(
        &binary,
        &[
            "admit167",
            p.path.to_str().context("provider path")?,
            &p.sha256,
        ],
    )?;
    let receipt = launch.json()?;
    ensure!(
        launch
            .path
            .file_name()
            .is_some_and(|s| s == "DISPATCH.json")
            && launch.path.parent().and_then(Path::parent) == Some(root.as_path())
            && receipt["scope"] == qa["scope"]
            && receipt["canonical_writes"] == false
            && nonce(string(&receipt, "unit")?, SCAN_PREFIX, ".service").is_some(),
        "foreign verification launch"
    );
    println!("{}", serde_json::to_string(&launch)?);
    Ok(false)
}
fn watch() -> Result<()> {
    check_event_service()?;
    // Subscribe from the start timestamp before inspecting disk. A terminal
    // recorded during a slow branch fetch or quote will be delivered afterwards.
    let start = format!(
        "@{}",
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs()
    );
    let mut journal = Command::new("/usr/bin/journalctl")
        .args([
            "-q",
            "-b",
            "--no-pager",
            "-o",
            "json",
            "--follow",
            "--since",
            &start,
            "_UID=0",
            "_PID=1",
            &format!("MESSAGE_ID={SUCCESS}"),
            &format!("MESSAGE_ID={FAILURE}"),
            "+",
            "_UID=0",
            &format!("_SYSTEMD_UNIT={CADENCE}"),
        ])
        .stdout(Stdio::piped())
        .spawn()?;
    let mut events = BufReader::new(journal.stdout.take().context("event pipe")?).lines();
    let outcome = (|| -> Result<()> {
        loop {
            match tick() {
                Ok(true) => return Ok(()),
                Ok(false) => {}
                Err(e) => eprintln!("Private verification waits: {e:#}"),
            }
            loop {
                let line = events.next().context("manager event stream stopped")??;
                if selected_event(&serde_json::from_str(&line)?) {
                    break;
                }
            }
        }
    })();
    let _ = journal.kill();
    let _ = journal.wait();
    outcome
}
fn main() -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "root-owned native events required"
    );
    match std::env::args().nth(1).as_deref() {
        Some("watch") => watch(),
        Some("inspect") => {
            println!("{}", inspect()?);
            Ok(())
        }
        _ => anyhow::bail!("expected watch or inspect"),
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn accepts_only_dedicated_manager_events_and_our_cadence() {
        for (name, ok) in [
            (ASSEMBLY_END, true),
            ("horizon-167-private-archive-verify-123.service", true),
            ("horizon-167-private-archive-verify-a.service", false),
            ("horizon-167-private-archive-verify-.service", false),
            ("horizon-168-private-archive-verify-123.service", false),
        ] {
            for id in [SUCCESS, FAILURE] {
                let mut v = json!({"_UID":"0","_PID":"1","UNIT":name,"MESSAGE_ID":id});
                assert_eq!(selected_event(&v), ok);
                v["_UID"] = json!("1000");
                assert!(!selected_event(&v));
            }
        }
        let mut cadence = json!({"_UID":"0","_SYSTEMD_UNIT":CADENCE,"MESSAGE":"{\"fleet\":{}}"});
        assert!(selected_event(&cadence));
        cadence["MESSAGE"] = json!("started");
        assert!(!selected_event(&cadence));
    }
}
