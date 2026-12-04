//! Inspect the private epoch 166 gate and reprice its existing whole-tree booking.
mod guard_price;
#[cfg(epoch166_next_checkpoint)]
mod next_checkpoint;

#[cfg(all(epoch166_next_checkpoint, not(epoch166_capture_repair)))]
compile_error!("the next epoch 166 checkpoint requires the guarded capture route");
#[cfg(all(epoch166_following_checkpoint, not(epoch166_next_checkpoint)))]
compile_error!("the following epoch 166 checkpoint requires the existing private checkpoint route");

#[cfg(all(epoch166_after_72016542, not(epoch166_following_checkpoint)))]
compile_error!("the epoch 166 continuation from 72016542 requires the following checkpoint route");

#[cfg(all(epoch166_after_72022913, not(epoch166_after_72016542)))]
compile_error!("the epoch 166 continuation from 72022913 requires the 72016542 route");

#[cfg(all(epoch166_after_72029823, not(epoch166_after_72022913)))]
compile_error!("the epoch 166 continuation from 72029823 requires the 72022913 route");

#[cfg(all(epoch166_after_72036831, not(epoch166_after_72029823)))]
compile_error!("the epoch 166 continuation from 72036831 requires the 72029823 route");

#[cfg(all(epoch166_after_72043593, not(epoch166_after_72036831)))]
compile_error!("the epoch 166 continuation from 72043593 requires the 72036831 route");

#[cfg(all(epoch166_after_72050466, not(epoch166_after_72043593)))]
compile_error!("the epoch 166 continuation from 72050466 requires the 72043593 route");

#[cfg(all(epoch166_after_72057246, not(epoch166_after_72050466)))]
compile_error!("the epoch 166 continuation from 72057246 requires the 72050466 route");

#[cfg(all(epoch166_after_72064215, not(epoch166_after_72057246)))]
compile_error!("the epoch 166 continuation from 72064215 requires the 72057246 route");

use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, OpenOptions},
    io::Read,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
#[cfg(not(epoch166_capture_repair))]
const RUNTIME: &str = "epoch166-write-version-gap-20261124-v1";
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const RUNTIME: &str = "epoch166-write-capture-20261202-v1";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const RUNTIME: &str = "epoch166-from-72004310-20261202-v1";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const RUNTIME: &str = "epoch166-from-72010490-20261202-v1";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const RUNTIME: &str = "epoch166-from-72016542-20261203-v1";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const RUNTIME: &str = "epoch166-from-72022913-20261203-v1";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const RUNTIME: &str = "epoch166-from-72029823-20261203-v1";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const RUNTIME: &str = "epoch166-from-72036831-20261203-v1";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const RUNTIME: &str = "epoch166-from-72043593-20261203-v1";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const RUNTIME: &str = "epoch166-from-72050466-20261203-v1";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const RUNTIME: &str = "epoch166-from-72057246-20261204-v1";
#[cfg(epoch166_after_72064215)]
const RUNTIME: &str = "epoch166-from-72064215-20261204-v1";
const LANE: &str = "/home/sol/.jetstreamer-private/epoch166-independent-cold-20261120-v1";
#[cfg(not(epoch166_capture_repair))]
const RUN: &str = "bounded-write-version-20261124-v1";
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const RUN: &str = "bounded-write-capture-20261202-v1";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const RUN: &str = "bounded-from-72004310-20261202-v1";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const RUN: &str = "bounded-from-72010490-20261202-v1";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const RUN: &str = "bounded-from-72016542-20261203-v1";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const RUN: &str = "bounded-from-72022913-20261203-v1";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const RUN: &str = "bounded-from-72029823-20261203-v1";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const RUN: &str = "bounded-from-72036831-20261203-v1";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const RUN: &str = "bounded-from-72043593-20261203-v1";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const RUN: &str = "bounded-from-72050466-20261203-v1";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const RUN: &str = "bounded-from-72057246-20261204-v1";
#[cfg(epoch166_after_72064215)]
const RUN: &str = "bounded-from-72064215-20261204-v1";
const PRIOR: &str = "replacement-local3retry10-20261121-v1/cold-retry11-20261122";
#[cfg(not(epoch166_capture_repair))]
const UNIT: &str = "horizon-qualify-166-write-version-reproduction-20261124-v1.service";
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const UNIT: &str = "horizon-qualify-166-write-capture-20261202-v1.service";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const UNIT: &str = "horizon-qualify-166-from-72004310-20261202-v1.service";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const UNIT: &str = "horizon-qualify-166-from-72010490-20261202-v1.service";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const UNIT: &str = "horizon-qualify-166-from-72016542-20261203-v1.service";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const UNIT: &str = "horizon-qualify-166-from-72022913-20261203-v1.service";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const UNIT: &str = "horizon-qualify-166-from-72029823-20261203-v1.service";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const UNIT: &str = "horizon-qualify-166-from-72036831-20261203-v1.service";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const UNIT: &str = "horizon-qualify-166-from-72043593-20261203-v1.service";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const UNIT: &str = "horizon-qualify-166-from-72050466-20261203-v1.service";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const UNIT: &str = "horizon-qualify-166-from-72057246-20261204-v1.service";
#[cfg(epoch166_after_72064215)]
const UNIT: &str = "horizon-qualify-166-from-72064215-20261204-v1.service";
#[cfg(not(epoch166_capture_repair))]
const TIMER: &str = "horizon-guard-166-write-version-reproduction-20261124-v1.timer";
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const TIMER: &str = "horizon-guard-166-write-capture-20261202-v1.timer";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const TIMER: &str = "horizon-guard-166-from-72004310-20261202-v1.timer";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const TIMER: &str = "horizon-guard-166-from-72010490-20261202-v1.timer";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const TIMER: &str = "horizon-guard-166-from-72016542-20261203-v1.timer";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const TIMER: &str = "horizon-guard-166-from-72022913-20261203-v1.timer";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const TIMER: &str = "horizon-guard-166-from-72029823-20261203-v1.timer";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const TIMER: &str = "horizon-guard-166-from-72036831-20261203-v1.timer";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const TIMER: &str = "horizon-guard-166-from-72043593-20261203-v1.timer";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const TIMER: &str = "horizon-guard-166-from-72050466-20261203-v1.timer";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const TIMER: &str = "horizon-guard-166-from-72057246-20261204-v1.timer";
#[cfg(epoch166_after_72064215)]
const TIMER: &str = "horizon-guard-166-from-72064215-20261204-v1.timer";
#[cfg(not(epoch166_capture_repair))]
const ALIAS: &str = "/run/horizon-166-write-version-v1";
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const ALIAS: &str = "/run/horizon-166-write-capture-v1";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const ALIAS: &str = "/run/horizon-166-from-72004310-v1";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const ALIAS: &str = "/run/horizon-166-from-72010490-v1";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const ALIAS: &str = "/run/horizon-166-from-72016542-v1";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const ALIAS: &str = "/run/horizon-166-from-72022913-v1";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const ALIAS: &str = "/run/horizon-166-from-72029823-v1";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const ALIAS: &str = "/run/horizon-166-from-72036831-v1";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const ALIAS: &str = "/run/horizon-166-from-72043593-v1";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const ALIAS: &str = "/run/horizon-166-from-72050466-v1";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const ALIAS: &str = "/run/horizon-166-from-72057246-v1";
#[cfg(epoch166_after_72064215)]
const ALIAS: &str = "/run/horizon-166-from-72064215-v1";
#[cfg(not(epoch166_capture_repair))]
const ROOT_SHA: &str = "6330ad3f82a308d4d616c7ddcf610faad5a97b4accfc0254013532ec821bdd15";
#[cfg(epoch166_capture_repair)]
const ROOT_SHA: &str = env!("HORIZON166_CAPTURE_ROOT_SHA256");
#[cfg(not(epoch166_capture_repair))]
const INPUT_SHA: &str = "003af2196b0eba330a05ed78dafe3508c598bcc1566caf9528c6818ff076df50";
#[cfg(epoch166_capture_repair)]
const INPUT_SHA: &str = env!("HORIZON166_CAPTURE_INPUT_SHA256");
#[cfg(not(epoch166_capture_repair))]
const LOG_SHA: &str = "1aaeb6c60a550f276f739d0a4bbf1dd192372f2d16794684e37735ceb058428b";
#[cfg(epoch166_capture_repair)]
const LOG_SHA: &str = env!("HORIZON166_CAPTURE_LOG_SHA256");
#[cfg(not(epoch166_capture_repair))]
const GUARD: &str = "epoch166-write-version-reproduction-guard-20261124-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const GUARD: &str = "epoch166-write-capture-guard-20261202-v2/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const GUARD: &str = "epoch166-from-72004310-guard-20261202-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const GUARD: &str = "epoch166-from-72010490-guard-20261202-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const GUARD: &str = "epoch166-from-72016542-guard-20261203-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const GUARD: &str = "epoch166-from-72022913-guard-20261203-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const GUARD: &str = "epoch166-from-72029823-guard-20261203-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const GUARD: &str = "epoch166-from-72036831-guard-20261203-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const GUARD: &str = "epoch166-from-72043593-guard-20261203-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const GUARD: &str = "epoch166-from-72050466-guard-20261203-236g-v1/GUARD_QUALIFIED.json";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const GUARD: &str = "epoch166-from-72057246-guard-20261204-v1/GUARD_QUALIFIED.json";
#[cfg(epoch166_after_72064215)]
const GUARD: &str = "epoch166-from-72064215-guard-20261204-v1/GUARD_QUALIFIED.json";
#[cfg(not(epoch166_capture_repair))]
const GUARD_SHA: &str = "0dae43f20cdfe992fa26cc9141a3e395db7a68a82116a9c4e84577eb9d2fe5a5";
#[cfg(epoch166_capture_repair)]
const GUARD_SHA: &str = env!("HORIZON166_CAPTURE_GUARD_SHA256");
const V6_INVOCATION: &str = "a71285e56d674de3bf793692f93dfbb3";
const V6_PROVIDER: &str = "incident-replay-fit-20261121-v1/tools-homefloor-145-post-v6-build-v1";
const V6_PROVIDER_SHA: &str = "197ba4e755875f01097446ab1a8958c604478e8e183769d451d968b269d7f349";
const V8_INVOCATION: &str = "653a9e16d1de4fbd84bc50cfa85afe70";
const V8_ACTIVE: &str = "survivor172-cadence-20261122-v1/FAILED166_CADENCE_V8_ACTIVE.json";
const V8_ACTIVE_SHA: &str = "5af272261eaf8c57abc806e03778cc0d6657a7fd118fd58476387ed7dd0d39b3";
const V8_SEAL: &str = "survivor172-cadence-20261122-v1/tools-cold168-retry4-failed166-v8-entry146/deployment-seal-receipt.json";
const V8_SEAL_SHA: &str = "3ae90b99cc09e7b58d1f88bc5ed72e8150d0383c906c0a169e401f262dab370a";
struct SemanticCompletion {
    stage: &'static str,
    schema: &'static str,
    invocation: &'static str,
    checker: &'static str,
    checker_sha: &'static str,
    handoff: &'static str,
    submission_sha: &'static str,
    recovery_sha: &'static str,
}

const V9_COMPLETION: SemanticCompletion = SemanticCompletion {
    stage: "v9-semantic-complete-drained",
    schema: "horizon-epoch145-v8-census-successor-semantic-completion-v1",
    invocation: "ebdfc34db47c4e7699ea5ccbada5d604",
    checker: "epoch145-semantic-continuity-20261121-v1/tools-v9-census-recovery",
    checker_sha: "8766c269034824f114eb1906e1913188f615309b51243e8e23ca111936efeebd",
    handoff: "epoch145-semantic-continuity-20261121-v1/v9-census-name-handoff",
    submission_sha: "33cef3c0ae1bc0aebe1bd8ab950c781c518ce646656f8ffbc66229aaf823c973",
    recovery_sha: "eaf570320604963b6270c1aa2854c48f6cc0c3a5254c829a699d9b6272e6b2c4",
};
const V10_COMPLETION: SemanticCompletion = SemanticCompletion {
    stage: "v10-semantic-complete-drained",
    schema: "horizon-epoch145-v9-census-successor-semantic-completion-v1",
    invocation: "104f023c5cd24a55b6585ef525b80067",
    checker: "epoch145-semantic-continuity-20261121-v1/tools-v10-census-recovery",
    checker_sha: "29aac4e0527dcea47f4e9bcb14c5e071b67b8d749669873cc04d7cd1cc5d4e75",
    handoff: "epoch145-semantic-continuity-20261121-v1/v10-census-name-handoff",
    submission_sha: "63afb9ef8ffa492e2fe12b05b9eccd6bd2e1c533d024f59ebeb21460e43da8cf",
    recovery_sha: "ed1dd13fb7803f31e90b7040b09359a484f0fef2608bce74a0c65bd2c37fa605",
};
const V12_ACTIVE: &str = "survivor172-cadence-20261122-v1/FAILED166_CADENCE_V12_ACTIVE.json";
const V12_READY: &str = "survivor172-cadence-20261122-v1/FAILED166_CADENCE_V12_READY.json";
const V12_PACKAGE: &str =
    "survivor172-cadence-20261122-v1/tools-cold168-retry5-failed166-v12-entry146";
const V12_SEAL_SHA: &str = "6899ee7708ca74e9bf2a04cb932ce2fc75dff18e16866149b1dbeea3887496ac";
const V12_UNIT: &str = "horizon-archive-status-cadence-after172-20261120-v1.service";
const SEALER_SHA: &str = "e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3";
const LEGACY_CAP: u64 = 288 << 30;
#[cfg(not(epoch166_after_72050466))]
const CAP: u64 = LEGACY_CAP;
#[cfg(epoch166_after_72050466)]
const CAP: u64 = 236 << 30;
#[cfg(any(not(epoch166_after_72050466), epoch166_after_72057246))]
const LOG_PREPARED: &str = "OBSERVER_LOG_PREPARED.json";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const LOG_PREPARED: &str = "OBSERVER_LOG_PREPARED_236G.json";
const MIN_FLOOR: u64 = 8_297_502_499_408;
#[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
const CAPTURE_ACCOUNT: &str = "epoch166_write_capture_accounting";
#[cfg(all(epoch166_next_checkpoint, not(epoch166_following_checkpoint)))]
const CAPTURE_ACCOUNT: &str = "epoch166_successor_accounting";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const CAPTURE_ACCOUNT: &str = "epoch166_following_accounting";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const CAPTURE_ACCOUNT: &str = "epoch166_next_checkpoint_accounting";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72022913_accounting";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72029823_accounting";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72036831_accounting";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72043593_accounting";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72050466_accounting";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72057246_accounting";
#[cfg(epoch166_after_72064215)]
const CAPTURE_ACCOUNT: &str = "epoch166_after_72064215_accounting";

fn runtime() -> PathBuf {
    Path::new(RT).join(RUNTIME)
}
fn reference(path: &Path, sha: &str) -> Value {
    json!({"path":path,"sha256":sha})
}
fn text<'a>(v: &'a Value, field: &str) -> Result<&'a str> {
    v[field]
        .as_str()
        .with_context(|| format!("missing text {field}"))
}
fn num(v: &Value, field: &str) -> Result<u64> {
    v[field]
        .as_u64()
        .with_context(|| format!("missing unsigned integer {field}"))
}
fn stamp(m: &fs::Metadata) -> (u64, u64, u64, i64, i64) {
    (m.dev(), m.ino(), m.len(), m.ctime(), m.ctime_nsec())
}
fn trusted(path: &Path) -> Result<Vec<u8>> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "indirect input {}",
        path.display()
    );
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.gid() == 0
            && m.nlink() == 1
            && m.mode() & 0o022 == 0
            && m.len() <= 64 << 20,
        "invalid input custody {}",
        path.display()
    );
    let mut bytes = Vec::new();
    (&f).take((64 << 20) + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == m.len()
            && stamp(&m) == stamp(&f.metadata()?)
            && stamp(&m) == stamp(&path.symlink_metadata()?),
        "input changed {}",
        path.display()
    );
    Ok(bytes)
}
fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn bound(r: &Value) -> Result<Value> {
    let p = Path::new(text(r, "path")?);
    let b = trusted(p)?;
    ensure!(
        digest(&b) == text(r, "sha256")?,
        "wrong digest {}",
        p.display()
    );
    Ok(serde_json::from_slice(&b)?)
}
fn member(seal: &Value, name: &str) -> Result<Value> {
    let entries = seal["members"]
        .as_array()
        .context("missing sealed members")?;
    let mut matches = entries.iter().filter(|entry| entry["name"] == name);
    let row = matches.next().context("missing sealed member")?;
    ensure!(matches.next().is_none(), "duplicate sealed member");
    let path = Path::new(text(seal, "destination")?).join(name);
    ensure!(
        digest(&trusted(&path)?) == text(row, "sha256")?,
        "sealed member changed {name}"
    );
    Ok(reference(&path, text(row, "sha256")?))
}
fn show(unit: &str, fields: &str) -> Result<BTreeMap<String, String>> {
    let out = Command::new("/usr/bin/systemctl")
        .args(["show", "--no-pager", "--property", fields, "--", unit])
        .env("LC_ALL", "C")
        .output()?;
    ensure!(
        out.status.success(),
        "systemctl show {unit}: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8(out.stdout)?
        .lines()
        .map(|line| {
            let (k, v) = line
                .split_once('=')
                .context("invalid native service property")?;
            Ok((k.to_owned(), v.to_owned()))
        })
        .collect()
}
fn no_file(path: &Path) -> Result<()> {
    match path.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(e) => Err(e.into()),
        Ok(_) => bail!("path already occupied {}", path.display()),
    }
}
fn token(v: &str) -> bool {
    v.len() == 32
        && v.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && v.bytes().any(|b| b != b'0')
}
fn same_file(a: &Path, b: &Path) -> Result<()> {
    let first = a.metadata()?;
    let second = b.metadata()?;
    ensure!(
        (first.dev(), first.ino()) == (second.dev(), second.ino()),
        "different {} and {}",
        a.display(),
        b.display()
    );
    Ok(())
}

#[cfg(all(epoch166_capture_repair, epoch166_capture_private_state))]
fn private_state_unit(
    runtime: &Path,
    input: &Value,
    original: &Value,
    guard: &Value,
) -> Result<Value> {
    let directory = runtime.join("sealed-private-state-fragment-v1");
    let deployment = reference(
        &directory.join("deployment-seal-receipt.json"),
        "2e3ae2a3a08dfe990ab241a3898b8b88dc3a88da8d8f299820e4fdde99e75d0d",
    );
    let seal = bound(&deployment)?;
    let source = bound(&member(&seal, "SOURCE.json")?)?;
    let unit = member(&seal, UNIT)?;
    let abort = bound(&source["released_startup_abort"])?;
    ensure!(
        seal["destination"] == json!(directory)
            && seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && source["schema"] == "horizon-166-capture-private-state-fragment-v1"
            && source["original_input"] == *input
            && source["original_unit"] == *original
            && source["guard_qualification"] == *guard
            && source["unit"] == UNIT
            && source["replay_launch_authorized"] == false
            && abort["release_consumed"] == true
            && abort["replay_progress_observed"] == false
            && unit["sha256"] == "58428788726c420bc147aede9f5738c3da9e35ef2ab1e6635f6e3abbc9b3a09e",
        "different qualified private-state fragment or preserved capture lineage"
    );
    Ok(unit)
}

fn generation() -> Result<Value> {
    let r = runtime();
    let root_ref = reference(&r.join("SUCCESSOR_ROOT.json"), ROOT_SHA);
    let root = bound(&root_ref)?;
    let dir = Path::new(LANE).join(RUN);
    let m = dir.symlink_metadata()?;
    ensure!(
        dir.canonicalize()? == dir
            && root["root"] == json!(dir)
            && root["device"] == m.dev()
            && root["inode"] == m.ino()
            && m.is_dir()
            && m.uid() == 0
            && m.mode() & 0o7777 == 0o755,
        "different reproduction root"
    );
    let seal_ref = reference(&r.join("sealed/deployment-seal-receipt.json"), INPUT_SHA);
    ensure!(
        root["input_deployment"] == seal_ref,
        "input generation not bound to root"
    );
    let seal = bound(&seal_ref)?;
    ensure!(
        seal["destination"] == json!(r.join("sealed")),
        "incorrect input seal destination"
    );
    let gate = member(&seal, "gate")?;
    #[cfg(epoch166_capture_repair)]
    let worker = {
        let worker = member(&seal, "historical-worker-v1-5-6")?;
        let expected = env!("HORIZON166_CAPTURE_WORKER_SHA256");
        ensure!(
            worker["sha256"] == expected
                && expected != "cf5fa883df75b23de82af52dc0e90c013f8e83397b445027e510a1137decc819",
            "foreign or legacy epoch 166 worker"
        );
        worker
    };
    let unit = member(&seal, UNIT)?;
    let guard_ref = reference(&Path::new(RT).join(GUARD), GUARD_SHA);
    let guard = bound(&guard_ref)?;
    #[cfg(all(epoch166_capture_repair, not(epoch166_next_checkpoint)))]
    ensure!(
        guard["schema"] == "horizon-166-capture-raw-guard-qualification-v1"
            && guard["successor_root"] == root_ref
            && guard["input_seal"] == seal_ref
            && guard["resource_credit_bytes"] == 0
            && guard.get("contract") == Some(&Value::Null),
        "wrong raw-floor capture guard qualification"
    );
    #[cfg(all(epoch166_capture_repair, epoch166_capture_private_state))]
    let unit = private_state_unit(&r, &seal_ref, &unit, &guard_ref)?;
    let log_ref = reference(&r.join(LOG_PREPARED), LOG_SHA);
    let log = bound(&log_ref)?;
    let log_path = dir.join("producer.log");
    let m = log_path.symlink_metadata()?;
    ensure!(
        log["path"] == json!(log_path)
            && log["successor_root"] == root_ref
            && log["guard_qualification"] == guard_ref
            && log["device"] == m.dev()
            && log["inode"] == m.ino()
            && m.is_file()
            && m.uid() == 0
            && m.gid() == 0
            && m.nlink() == 1
            && m.mode() & 0o7777 == 0o600,
        "different append log"
    );
    bound(&root["predecessor_terminal"])?;
    let evidence = json!({"successor_root":root_ref,"input_seal":seal_ref,"gate":gate,"unit_file":unit,"guard_qualification":guard_ref,
        "guard":guard["guard"],"guard_contract":guard["contract"],"append_log":log_ref,"retry11_terminal":root["predecessor_terminal"]});
    #[cfg(epoch166_capture_repair)]
    let evidence = {
        let mut evidence = evidence;
        evidence["worker"] = worker;
        evidence
    };
    #[cfg(epoch166_next_checkpoint)]
    let evidence = next_checkpoint::generation(evidence, &guard)?;
    Ok(evidence)
}

fn vacant() -> Result<()> {
    for unit in [UNIT, TIMER, &TIMER.replace(".timer", ".service")] {
        let v = show(
            unit,
            "Id,LoadState,ActiveState,SubState,Job,MainPID,ControlPID",
        )?;
        ensure!(
            v.get("Id").map(String::as_str) == Some(unit)
                && v["ActiveState"] == "inactive"
                && v["SubState"] == "dead"
                && matches!(v["LoadState"].as_str(), "not-found" | "loaded")
                && v["Job"].is_empty()
                && ["MainPID", "ControlPID"]
                    .iter()
                    .all(|k| v.get(*k).is_none_or(|pid| pid == "0")),
            "occupied {unit}"
        );
    }
    let root = runtime();
    for name in [
        "barrier/allow",
        "START_INTENT.json",
        "FIRST_GUARD.json",
        "ACTUAL_ADMISSION_AND_PROTECTION.json",
    ] {
        no_file(&root.join(name))?;
    }
    ensure!(
        Path::new(LANE)
            .join(RUN)
            .join("producer.log")
            .metadata()?
            .len()
            == 0,
        "diagnostic log already contains a prior run"
    );
    Ok(())
}

fn accepted_fleet(fleet: &Value) -> Result<Value> {
    let p = Path::new(text(fleet, "path")?);
    ensure!(
        p.file_name().and_then(|v| v.to_str()) == Some("ROOT_COMPLETE_OPERATIONAL_FLEET.json")
            && p.parent().and_then(Path::parent) == Some(Path::new(RT)),
        "wrong fleet path"
    );
    let document = bound(fleet)?;
    #[cfg(epoch166_next_checkpoint)]
    next_checkpoint::check_predecessor(&document)?;
    Ok(document)
}

fn current_fleet(fleet: &Value) -> Result<Value> {
    let f = accepted_fleet(fleet)?;
    let timer = text(&f, "sole_next_timer")?;
    ensure!(
        timer.starts_with("horizon-observer-root")
            && timer.ends_with(".timer")
            && !timer.contains('/'),
        "foreign observer timer"
    );
    let next = timer
        .trim_start_matches("horizon-observer-")
        .trim_end_matches(".timer");
    no_file(
        &Path::new(RT)
            .join(next)
            .join("ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
    )?;
    let state = show(timer, "Id,ActiveState,SubState,Job")?;
    ensure!(
        state["Id"] == timer
            && state["ActiveState"] == "active"
            && state["SubState"] == "waiting"
            && state["Job"].is_empty(),
        "fleet observer has turned over"
    );
    bound(&f["sole_next_observer"])?;
    Ok(f)
}

fn home_funding(native: &Value, retry5: bool) -> Result<(u64, u64)> {
    let donor = &native["epoch159_donor_cover"];
    let donor_home = num(donor, "native_home_required")?;
    let current = num(native, "complete_required_HOME_bytes")?;
    let zero = num(native, "full166_zero_remaining_native_HOME_bytes")?;
    if !retry5 {
        ensure!(
            zero > 0 && zero <= current && current <= donor_home,
            "inconsistent full-tree projection or donor requirement"
        );
        return Ok((
            donor_home,
            zero.checked_add(donor_home - current)
                .context("donor floor overflow")?,
        ));
    }

    let projection = &native["full166_retry5_projection"];
    let base = num(projection, "native_current_HOME_bytes")?;
    let booking = &native["retry5_complete_booking"];
    let lag = num(booking, "outside_cap_stop_allowance_bytes")?;
    let growth = num(booking, "candidate_remaining_bytes")?;
    let guard = num(native, "active168_guard_floor")?;
    ensure!(
        zero > 0
            && zero <= base
            && base <= donor_home
            && projection["native_zero_remaining_HOME_bytes"] == zero
            && projection["funded_current_HOME_bytes"] == current
            && booking["schema"] == "horizon-168-retry5-complete-booking-v1"
            && booking["funded"] == true
            && booking["retained_source"] == native["retry5_retained_source"]
            && booking["retained_base_HOME_bytes"] == donor_home
            && booking["retained_guard_floor_bytes"] == guard
            && booking["complete_required_HOME_bytes"] == current
            && native["bookings"]["168"]["cap_bytes"] == (512u64 << 30)
            && native["bookings"]["168"]["remaining_bytes"] == growth
            && lag == (8u64 << 30)
            && donor["credited_retirement_bytes"] == 0,
        "incomplete retry5 reservation or epoch 166 projection"
    );
    let combined = |floor: u64| {
        floor
            .checked_add(lag)
            .and_then(|value| value.max(guard).checked_add(growth))
            .context("retry5 combined HOME overflow")
    };
    let zero_funded = combined(donor_home - (base - zero))?;
    ensure!(
        combined(donor_home)? == current
            && projection["funded_zero_remaining_HOME_bytes"] == zero_funded,
        "retry5 growth differs between epoch 166 projections"
    );
    Ok((current, zero_funded))
}

fn prestart_price(
    n: &Value,
    fleet_ref: &Value,
    fleet: &Value,
    evidence: &Value,
    now: u64,
    retry5: bool,
) -> Result<Value> {
    let book = &n["bookings"]["166"];
    let used = num(book, "physical_bytes")?;
    let remaining = num(book, "remaining_bytes")?;
    let donor = &n["epoch159_donor_cover"];
    let recorded = num(n, "recorded_unix_seconds")?;
    ensure!(
        now.checked_sub(recorded).is_some_and(|age| age <= 120)
            && n["schema"] == "horizon-incident-replay-fit-v1"
            && n["epoch"] == 145
            && n["fleet"] == *fleet_ref
            && n["fits"] == true
            && n["replay_launch_authorized"] == false
            && n["resource_credit_bytes"] == 0
            && n.get("candidate") == Some(&Value::Null)
            && n.get("bounded_qualification") == Some(&Value::Null)
            && n["complete_cpu_quota_micros"] == 64_000_000u64
            && n["complete_memory_plus_reserve_bytes"] == 810_658_050_048u64
            && n["failed_cold166"]["terminal"] == evidence["retry11_terminal"]
            && n["failed_cold166"]["reservation_ending_bytes"] == 0
            && n["replacements"].get("166").is_none()
            && book["root"] == LANE
            && book["run"] == json!(Path::new(LANE).join(PRIOR))
            && num(book, "cap_bytes")? == LEGACY_CAP
            && used.checked_add(remaining) == Some(LEGACY_CAP)
            && remaining > 0
            && book["measurement"] == "two complete stopped-tree walks"
            && donor["fleet"] == *fleet_ref
            && donor["native_recorded_unix_seconds"] == recorded
            && donor["schema"] == "horizon-145-drained-159-donor-cover-v1",
        "unfunded or foreign epoch 166 predecessor price"
    );
    let mut absolute = MIN_FLOOR.max(num(n, "active168_guard_floor")?);
    if let Some(floor) = n["candidate136"].get("guard_floor") {
        absolute = absolute.max(floor.as_u64().context("invalid candidate136 floor")?);
    }
    for v in n["survivors"]
        .as_object()
        .context("missing survivors")?
        .values()
    {
        absolute = absolute.max(num(&v["guard"], "floor")?);
    }
    for v in n["replacements"]
        .as_object()
        .context("missing replacements")?
        .values()
    {
        absolute = absolute.max(num(v, "floor")?);
    }
    let base = num(n, "complete_required_HOME_bytes")?;
    ensure!(
        num(n, "protected_raw_floor_bytes")? <= base,
        "inconsistent native floor"
    );
    let (current_donor, zero_donor) = home_funding(n, retry5)?;
    let funded = current_donor.max(
        zero_donor
            .checked_add(remaining)
            .context("full-tree price overflow")?,
    );
    let floor = absolute.max(funded - remaining);
    let required = floor
        .checked_add(remaining)
        .context("fleet price overflow")?;
    let available = num(n, "available_HOME_bytes")?.min(num(
        fleet,
        "complete_cycle_conservative_available_DATA_bytes",
    )?);
    ensure!(
        required <= available,
        "epoch 166 HOME requires {required} bytes, available {available}, shortfall {} bytes, zero-remaining donor floor {zero_donor}, remaining {remaining}",
        required.saturating_sub(available)
    );
    ensure!(
        required - funded <= num(donor, "remaining_home_bytes")?
            && num(n, "available_memory_bytes")? >= num(n, "required_available_memory_bytes")?,
        "epoch 166 exceeds retained HOME, donor, or memory capacity"
    );
    let mut q = n.clone();
    q["epoch"] = json!(166);
    q["protected_raw_floor_bytes"] = json!(floor);
    q["complete_required_HOME_bytes"] = json!(required);
    q["available_HOME_bytes"] = json!(available);
    q["bookings"]["166"]["run"] = json!(Path::new(LANE).join(RUN));
    q["epoch166_write_version_reproduction"] = json!({"stage":"prestart","evidence":evidence,"predecessor_booking":book,
        "whole_tree_remaining_bytes":remaining,"absolute_incumbent_floor_bytes":absolute,"native_donor_requirement":funded,"zero_remaining_donor_floor_bytes":zero_donor,
        "additional_required_home_bytes":required-funded,"first_guard_required_before_release":true,
        "private_diagnostic":true,"archive_publication_authorized":false});
    Ok(q)
}

fn ticks(proc: &Path) -> Result<u64> {
    let line = fs::read_to_string(proc.join("stat"))?;
    let fields = line.rsplit_once(") ").context("invalid proc stat")?.1;
    Ok(fields
        .split_whitespace()
        .nth(19)
        .context("missing process start")?
        .parse()?)
}
fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn live_document(p: &Path) -> Result<(Value, Value)> {
    let bytes = trusted(p)?;
    Ok((
        serde_json::from_slice(&bytes)?,
        reference(p, &digest(&bytes)),
    ))
}
#[cfg(not(epoch166_capture_repair))]
fn verify_prestart_kind(price: &Value, evidence: &Value) -> Result<()> {
    let row = &price["epoch166_write_version_reproduction"];
    ensure!(
        row["stage"] == "prestart"
            && row["evidence"] == *evidence
            && num(row, "zero_remaining_donor_floor_bytes")? > 0,
        "different legacy reproduction booking"
    );
    Ok(())
}

#[cfg(epoch166_capture_repair)]
fn verify_prestart_kind(price: &Value, evidence: &Value) -> Result<()> {
    let row = &price[CAPTURE_ACCOUNT];
    ensure!(
        price["schema"] == "horizon-166-write-capture-current-native-price-v1"
            && price["phase"] == "prestart"
            && row["evidence"] == *evidence
            && row["native_162_compute_remains_charged"] == true
            && row["donor_transfer"] == false
            && num(&row["charge"], "ram")? == 69 << 30
            && num(&row["charge"], "cpu")? == 10_000_000
            && num(&row["charge"], "home")? == CAP + (64 << 20),
        "different capture booking"
    );
    let retained = &row["retained_170_replay"];
    if retained.is_null() {
        ensure!(num(row, "additional_ram")? == 69 << 30, "undercharged capture RAM");
    } else {
        let drain = bound(&retained["drain"])?;
        let custody = bound(&retained["custody"])?;
        let iid = "a9b731e0cd3a466f9a022e6f97e95d67";
        ensure!(
            retained["drain"]["sha256"]
                == "7d5863020582f158bef425d5aa060553ee203a3497d47f3648957b801b31b7ab"
                && retained["prior_invocation"] == iid
                && drain["bindings"]["invocation"] == iid
                && drain["custody"] == retained["custody"]
                && drain["producer_drained"] == true
                && drain["guard_drained"] == true
                && custody["native_producer"]["producer"]["INVOCATION_ID"] == iid
                && num(retained, "previously_charged_ram")? == 57 << 30
                && num(row, "additional_ram")? == 12 << 30,
            "wrong closed epoch 170 replay allocation"
        );
    }
    for key in ["provider", "writer"] {
        bound(&price[key])?;
    }
    Ok(())
}

fn held(fleet: &Value, evidence: &Value) -> Result<Value> {
    let dir = runtime();
    let lane_run = Path::new(LANE).join(RUN);
    let (intent, iref) = live_document(&dir.join("START_INTENT.json"))?;
    let price_ref = &intent["prestart"];
    let price = bound(price_ref)?;
    verify_prestart_kind(&price, evidence)?;
    ensure!(
        intent["schema"] == "horizon-166-write-version-reproduction-start-intent-v1"
            && intent["epoch"] == 166
            && intent["producer_unit"] == UNIT
            && intent["timer_unit"] == TIMER
            && intent["fleet"] == *fleet
            && price["fleet"] == *fleet
            && price["epoch"] == 166
            && price["fits"] == true
            && price["resource_credit_bytes"] == 0
            && price["replay_launch_authorized"] == false
            && intent["armed_floor"] == price["protected_raw_floor_bytes"]
            && num(&intent, "armed_floor")? >= MIN_FLOOR
            && price["bookings"]["166"]["run"] == json!(lane_run)
            && num(&price["bookings"]["166"], "cap_bytes")? == CAP,
        "different reproduction intent or prestart booking"
    );
    for name in [
        "barrier/allow",
        "AUTHORIZED_GATED_PAYLOAD.json",
        "ACTUAL_ADMISSION_AND_PROTECTION.json",
        "FIRST_PROTECTED_WORKER.json",
    ] {
        no_file(&dir.join(name))?;
    }
    let fields = "Id,FragmentPath,LoadState,ActiveState,SubState,Job,MainPID,ControlPID,InvocationID,NRestarts,Restart,ControlGroup,KillMode,CPUQuotaPerSecUSec,MemoryMax,MemorySwapMax,TasksMax,User,Group,DropInPaths";
    let unit = show(UNIT, fields)?;
    let group = format!("/system.slice/{UNIT}");
    ensure!(
        unit["Id"] == UNIT
            && unit["LoadState"] == "loaded"
            && unit["ActiveState"] == "active"
            && unit["SubState"] == "running"
            && unit["Job"].is_empty()
            && unit["ControlPID"] == "0"
            && unit["ControlGroup"] == group
            && unit["Restart"] == "no"
            && unit["NRestarts"] == "0"
            && unit["KillMode"] == "control-group"
            && unit["CPUQuotaPerSecUSec"] == "9s"
            && unit["MemoryMax"] == "73014444032"
            && unit["MemorySwapMax"] == "0"
            && unit["TasksMax"] == "1024"
            && unit["User"] == "sol"
            && unit["Group"] == "horizon"
            && unit["DropInPaths"].is_empty()
            && token(&unit["InvocationID"]),
        "different native service or resource limits"
    );
    let fragment = Path::new(&unit["FragmentPath"]).canonicalize()?;
    ensure!(
        digest(&trusted(&fragment)?) == text(&evidence["unit_file"], "sha256")?,
        "different PID 1 fragment"
    );
    let pid = unit["MainPID"].parse::<u32>()?;
    ensure!(pid > 1, "missing held producer PID");
    let proc = Path::new("/proc").join(pid.to_string());
    let cgroup = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    let start = ticks(&proc)?;
    ensure!(
        fs::read_to_string(proc.join("cgroup"))?.trim() == format!("0::{group}")
            && fs::read_to_string(cgroup.join("cgroup.procs"))?.trim() == pid.to_string()
            && fs::read_to_string(cgroup.join("memory.max"))?.trim() == "73014444032"
            && fs::read_to_string(cgroup.join("memory.swap.max"))?.trim() == "0"
            && fs::read_to_string(cgroup.join("pids.max"))?.trim() == "1024",
        "different kernel cgroup or population"
    );
    let cpu = fs::read_to_string(cgroup.join("cpu.max"))?;
    let values: Vec<u64> = cpu
        .split_whitespace()
        .map(str::parse)
        .collect::<std::result::Result<_, _>>()?;
    ensure!(
        values.len() == 2 && values[1] > 0 && values[1].checked_mul(9) == Some(values[0]),
        "different kernel CPU reservation"
    );
    let status = fs::read_to_string(proc.join("status"))?;
    for (name, id) in [("Uid:", "1001"), ("Gid:", "1003")] {
        let row = status
            .lines()
            .find_map(|l| l.strip_prefix(name))
            .context("missing held credentials")?;
        ensure!(
            row.split_whitespace().eq([id, id, id, id]),
            "changed held credentials"
        );
    }
    let alias = Path::new(ALIAS);
    let projected = proc.join("root").join(alias.strip_prefix("/")?);
    let gate = Path::new(text(&evidence["gate"], "path")?);
    same_file(&proc.join("exe"), gate)?;
    same_file(&projected.join("gate"), gate)?;
    #[cfg(epoch166_capture_repair)]
    same_file(
        &projected.join("historical-worker-v1-5-6"),
        Path::new(text(&evidence["worker"], "path")?),
    )?;

    same_file(&projected.join("barrier"), &dir.join("barrier"))?;
    same_file(&proc.join("fd/1"), &lane_run.join("producer.log"))?;
    same_file(&proc.join("fd/2"), &lane_run.join("producer.log"))?;
    no_file(&projected.join("barrier/allow"))?;
    ensure!(
        fs::read(proc.join("cmdline"))? == format!("{ALIAS}/gate\0").as_bytes(),
        "different gate argv"
    );
    let mounts = fs::read_to_string(proc.join("mountinfo"))?;
    #[cfg(epoch166_capture_repair)]
    let checked_mounts = ["gate", "barrier", "historical-worker-v1-5-6"];
    #[cfg(not(epoch166_capture_repair))]
    let checked_mounts = ["gate", "barrier"];
    for name in checked_mounts {
        let target = alias.join(name);
        let present = mounts
            .lines()
            .filter(|line| {
                let mut f = line.split_whitespace();
                f.nth(4) == target.to_str()
                    && f.next()
                        .is_some_and(|opts| opts.split(',').any(|v| v == "ro"))
            })
            .count();
        ensure!(present == 1, "incorrect read-only gate projection {name}");
    }
    #[cfg(epoch166_next_checkpoint)]
    next_checkpoint::verify_mounts(evidence, &proc.join("root"), &mounts)?;
    let exe = proc.join("exe").metadata()?;
    ensure!(
        ticks(&proc)? == start
            && unit == show(UNIT, fields)?
            && fs::read_to_string(cgroup.join("cgroup.procs"))?.trim() == pid.to_string(),
        "gate changed during census"
    );
    Ok(
        json!({"unit":UNIT,"producer_unit":UNIT,"producer_invocation_id":unit["InvocationID"],"invocation_id":unit["InvocationID"],
        "producer_pid":pid,"start_ticks":start,"cgroup":group,"processes":[[pid,start,exe.dev(),exe.ino()]],
        "boot_id":fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim(),"start_intent":iref,
        "fleet":fleet,"prestart":price_ref,"armed_floor":intent["armed_floor"],"root":evidence["successor_root"]}),
    )
}

fn owner(mode: &str, fleet: &Value, evidence: &Value) -> Result<Value> {
    if mode == "prestart" {
        vacant()?;
        return Ok(Value::Null);
    }
    let mut actor = held(fleet, evidence)?;
    if mode == "post-guard" {
        let proof = guard_price::first_guard(&actor, evidence)?;
        ensure!(
            actor == held(fleet, evidence)?,
            "actor changed during guard check"
        );
        actor["first_guard"] = proof;
    }
    Ok(actor)
}

fn reprice_held(
    price: &mut Value,
    n: &Value,
    actor: &Value,
    prior: &Value,
    fleet: &Value,
    retry5: bool,
) -> Result<()> {
    ensure!(
        n["population"][UNIT] == json!([[actor["producer_pid"], actor["start_ticks"]]])
            && n["status_registration"] == prior["status_registration"]
            && n["fleet"] == prior["fleet"],
        "incumbent writer, held population, or fleet changed"
    );
    let book = &n["bookings"]["166"];
    let first = &actor["first_guard"];
    let physical =
        num(book, "physical_bytes")?.min(num(&prior["bookings"]["166"], "physical_bytes")?);
    let physical = if first.is_null() {
        physical
    } else {
        physical.min(num(first, "physical_bytes")?)
    };
    let remaining = LEGACY_CAP
        .checked_sub(physical)
        .context("actual tree exceeds reservation")?;
    let extra = num(book, "physical_bytes")? - physical;
    let donor = &n["epoch159_donor_cover"];
    let funded = home_funding(n, retry5)?
        .0
        .checked_add(extra)
        .context("actual complete price overflow")?
        .max(
            num(
                &price["epoch166_write_version_reproduction"],
                "zero_remaining_donor_floor_bytes",
            )?
            .checked_add(remaining)
            .context("actual full-tree floor overflow")?,
        );
    let armed = num(actor, "armed_floor")?;
    let absolute = num(
        &price["epoch166_write_version_reproduction"],
        "absolute_incumbent_floor_bytes",
    )?;
    ensure!(
        armed >= absolute && armed >= funded.checked_sub(remaining).context("invalid funding")?,
        "first guard floor cannot cover complete current fleet"
    );
    let available = num(price, "available_HOME_bytes")?.min(num(
        fleet,
        "complete_cycle_conservative_available_DATA_bytes",
    )?);
    let available = if first.is_null() {
        available
    } else {
        available.min(num(first, "available_bytes")?)
    };
    let required = armed
        .checked_add(remaining)
        .context("actual booking overflow")?;
    ensure!(
        required >= funded
            && required <= available
            && required - funded <= num(donor, "remaining_home_bytes")?,
        "insufficient donor or measured HOME for remaining whole tree"
    );
    price["available_HOME_bytes"] = json!(available);
    price["complete_required_HOME_bytes"] = json!(required);
    price["protected_raw_floor_bytes"] = json!(armed);
    price["bookings"]["166"]["physical_bytes"] = json!(physical);
    price["bookings"]["166"]["remaining_bytes"] = json!(remaining);
    price["bookings"]["166"]["measurement"] =
        json!("conservative prestart and held whole-tree measurements");
    price["candidate"] = actor.clone();
    let detail = &mut price["epoch166_write_version_reproduction"];
    detail["stage"] = json!(if first.is_null() {
        "held"
    } else {
        "post-guard"
    });
    detail["whole_tree_remaining_bytes"] = json!(remaining);
    detail["native_donor_requirement"] = json!(funded);
    detail["additional_required_home_bytes"] = json!(required - funded);
    detail["start_intent"] = actor["start_intent"].clone();
    detail["first_guard"] = first.clone();
    Ok(())
}

fn v6_price_refs(native: &Value) -> Result<(&Value, &Value)> {
    let root = Path::new(RT);
    let phase = &native["phase145"];
    let complete = &phase["completion"];
    let checker = &phase["checker_seal"];
    ensure!(
        phase["stage"] == "v6-semantic-complete-drained"
            && phase["completed_invocation_id"] == V6_INVOCATION
            && complete["path"]
                == json!(
                    root.join("epoch145-guarded-export-20261121-v1/state")
                        .join(V6_INVOCATION)
                        .join("complete.json")
                )
            && *checker
                == reference(
                    &root.join(V6_PROVIDER).join("deployment-seal-receipt.json"),
                    V6_PROVIDER_SHA,
                ),
        "epoch 166 requires the exact drained V6 verifier and completion provider"
    );
    let writer = &native["status_registration"];
    ensure!(
        writer["invocation_id"] == V8_INVOCATION
            && writer["consumer_seal"] == reference(&root.join(V8_SEAL), V8_SEAL_SHA),
        "epoch 166 V6 price requires the registered V8 writer"
    );
    Ok((complete, checker))
}

fn verify_v6_dependencies(native: &Value) -> Result<()> {
    let (complete, checker) = v6_price_refs(native)?;
    let root = Path::new(RT);
    let package = bound(checker)?;
    ensure!(
        package["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && package["destination"] == json!(root.join(V6_PROVIDER))
            && package["sealer_sha256"] == SEALER_SHA
            && package["remote_mutations"] == false
            && package["r2_mutations"] == false,
        "foreign V6 completion provider seal"
    );
    member(&package, "incident-post-phase.py")?;
    bound(complete)?;
    let writer = &native["status_registration"];
    let active = bound(&reference(&root.join(V8_ACTIVE), V8_ACTIVE_SHA))?;
    let current = &active["new"];
    ensure!(
        active["schema"] == "horizon-epoch166-cadence-rejoin-active-v1"
            && current["invocation_id"] == writer["invocation_id"]
            && current["pid"] == writer["pid"]
            && current["start_ticks"] == writer["start_ticks"],
        "epoch 166 V8 writer identity changed"
    );
    bound(&writer["consumer_seal"])?;
    Ok(())
}

fn census_price_refs<'a>(native: &'a Value, owner: &SemanticCompletion) -> Result<[&'a Value; 3]> {
    let root = Path::new(RT);
    let phase = &native["phase145"];
    let complete = &phase["completion"];
    let checker = &phase["checker_seal"];
    let semantic = &phase["semantic_receipt"];
    ensure!(
        phase["stage"] == owner.stage
            && phase["completed_invocation_id"] == owner.invocation
            && complete["path"]
                == json!(
                    root.join("epoch145-guarded-export-20261121-v1/state")
                        .join(owner.invocation)
                        .join("complete.json")
                )
            && semantic["path"] == json!(root.join(owner.handoff).join("SEMANTIC_COMPLETION.json"))
            && *checker
                == reference(
                    &root
                        .join(owner.checker)
                        .join("deployment-seal-receipt.json"),
                    owner.checker_sha
                )
            && native["status_registration"]["consumer_seal"]
                == reference(
                    &root.join(V12_PACKAGE).join("deployment-seal-receipt.json"),
                    V12_SEAL_SHA
                ),
        "epoch 166 requires the exact semantic completion and V12 quote"
    );
    Ok([complete, checker, semantic])
}

fn v12_identity(writer: &Value, active: &Value, ready: &Value) -> Result<()> {
    let root = Path::new(RT);
    let actor = &active["new"];
    ensure!(
        active["schema"] == "horizon-epoch166-cadence-rejoin-active-v1"
            && active["producer_mutations"] == false
            && active["ready"]["path"] == json!(root.join(V12_READY))
            && ready["schema"] == "horizon-epoch166-cadence-rejoin-ready-v1"
            && ready["package"] == writer["consumer_seal"]
            && actor["unit"] == V12_UNIT
            && actor["program"] == json!(root.join(V12_PACKAGE).join("status_cycle.py"))
            && token(text(actor, "invocation_id")?)
            && num(actor, "pid")? > 1
            && num(actor, "start_ticks")? > 0
            && ["invocation_id", "pid", "start_ticks"]
                .iter()
                .all(|key| actor[*key] == writer[*key]),
        "epoch 166 V12 writer identity changed"
    );
    Ok(())
}

fn verify_census_dependencies(native: &Value, owner: &SemanticCompletion) -> Result<Value> {
    let [complete, checker, semantic] = census_price_refs(native, owner)?;
    let root = Path::new(RT);
    let package = bound(checker)?;
    ensure!(
        package["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && package["destination"] == json!(root.join(owner.checker))
            && package["sealer_sha256"] == SEALER_SHA
            && package["remote_mutations"] == false
            && package["r2_mutations"] == false,
        "foreign semantic checker seal"
    );
    member(&package, "v5v_semantic_completion.py")?;
    let terminal = bound(semantic)?;
    ensure!(
        terminal["schema"] == owner.schema
            && terminal["invocation_id"] == owner.invocation
            && terminal["completion"] == *complete
            && bound(complete)?["iid"] == owner.invocation
            && terminal["startup_evidence"]["worker_seal"] == *checker
            && terminal["startup_evidence"]["submission_result"]
                == reference(
                    &root.join(owner.handoff).join("START_RESULT.json"),
                    owner.submission_sha
                )
            && terminal["start"] == terminal["startup_evidence"]["start"]
            && terminal["start"]
                == reference(
                    &root
                        .join("epoch145-guarded-export-20261121-v1/state")
                        .join(owner.invocation)
                        .join("recovery-started.json"),
                    owner.recovery_sha,
                )
            && terminal["native_success"]["INVOCATION_ID"] == owner.invocation
            && terminal["native_success"]["_PID"] == "1"
            && terminal["native_success"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && terminal["publication_authorized"] == false
            && terminal["r2_mutations"] == false,
        "epoch 166 semantic completion changed"
    );
    let writer = &native["status_registration"];
    bound(&writer["consumer_seal"])?;
    let (active, active_ref) = live_document(&root.join(V12_ACTIVE))?;
    ensure!(
        active["ready"]["path"] == json!(root.join(V12_READY)),
        "foreign V12 ready path"
    );
    v12_identity(writer, &active, &bound(&active["ready"])?)?;
    let pid = num(writer, "pid")?;
    let manager = show(
        V12_UNIT,
        "Id,InvocationID,ActiveState,SubState,MainPID,NRestarts",
    )?;
    ensure!(
        manager["Id"] == V12_UNIT
            && manager["InvocationID"] == text(writer, "invocation_id")?
            && manager["ActiveState"] == "active"
            && manager["SubState"] == "running"
            && manager["MainPID"] == pid.to_string()
            && manager["NRestarts"] == "0"
            && ticks(&Path::new("/proc").join(pid.to_string()))? == num(writer, "start_ticks")?,
        "epoch 166 V12 live writer changed"
    );
    Ok(active_ref)
}

fn price(mode: &str, fleet: &Value, generation_name: &str, seal_sha: &str) -> Result<Value> {
    let f = current_fleet(fleet)?;
    let evidence = generation()?;
    let before = owner(mode, fleet, &evidence)?;
    ensure!(
        matches!(
            generation_name,
            "v5w" | "post145" | "post145-v5z" | "post145-v6" | "post145-v9" | "post145-v10"
        ),
        "unknown epoch 145 provider generation"
    );
    let deployment = Path::new(RT).join(format!(
        "incident-replay-fit-20261121-v1/tools-homefloor-166-write-version-{generation_name}-v1"
    ));
    let sr = reference(&deployment.join("deployment-seal-receipt.json"), seal_sha);
    let seal = bound(&sr)?;
    ensure!(
        seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && seal["destination"] == json!(deployment)
            && seal["sealer_sha256"] == SEALER_SHA,
        "foreign capacity deployment"
    );
    let program = member(&seal, "post-stop-fit")?;
    let local = fs::read_link("/proc/self/exe")?;
    let sealed = member(&seal, "reproduction-admission")?;
    ensure!(
        digest(&trusted(&local)?) == text(&sealed, "sha256")?,
        "native observer differs from sealed provider member"
    );
    let out = Command::new("/usr/bin/timeout")
        .args(["120", "/usr/bin/python3", "-IB", text(&program, "path")?])
        .arg(format!("--repro166={mode}"))
        .args(["145", text(fleet, "path")?, text(fleet, "sha256")?])
        .output()?;
    ensure!(
        out.status.success(),
        "native capacity capture: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    let n: Value = serde_json::from_slice(&out.stdout)?;
    ensure!(
        current_fleet(fleet)? == f
            && generation()? == evidence
            && owner(mode, fleet, &evidence)? == before,
        "actor or fleet changed during native capacity capture"
    );
    ensure!(
        n.get("reproduction166_owner") == Some(&before),
        "unbound held owner"
    );
    let requires_v6 = generation_name == "post145-v6";
    let semantic_owner = match generation_name {
        "post145-v9" => Some(&V9_COMPLETION),
        "post145-v10" => Some(&V10_COMPLETION),
        _ => None,
    };
    if requires_v6 {
        verify_v6_dependencies(&n)?;
    }
    let active_v12 = semantic_owner
        .map(|owner| verify_census_dependencies(&n, owner))
        .transpose()?;
    let requires_v12 = semantic_owner.is_some();
    let mut result = prestart_price(&n, fleet, &f, &evidence, now()?, requires_v12)?;
    if !before.is_null() {
        let prior = bound(&before["prestart"])?;
        if requires_v6 {
            ensure!(
                v6_price_refs(&prior)? == v6_price_refs(&n)?
                    && prior["epoch166_write_version_reproduction"]["native_capture"]["deployment"]
                        == sr,
                "V6 completion or native provider changed since epoch 166 prestart"
            );
        }
        if let (Some(owner), Some(active)) = (semantic_owner, &active_v12) {
            let saved = &prior["epoch166_write_version_reproduction"]["native_capture"];
            ensure!(
                census_price_refs(&prior, owner)? == census_price_refs(&n, owner)?
                    && saved["deployment"] == sr
                    && saved["cadence_active"] == *active,
                "semantic completion, V12 receipt or native provider changed since epoch 166 prestart"
            );
        }
        reprice_held(&mut result, &n, &before, &prior, &f, requires_v12)?;
    }
    result["epoch166_write_version_reproduction"]["native_capture"] =
        json!({"deployment":sr,"program":program,"stdout_sha256":digest(&out.stdout)});
    if let Some(active) = active_v12 {
        result["epoch166_write_version_reproduction"]["native_capture"]["cadence_active"] = active;
    }
    Ok(result)
}

fn dispatch() -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "root access to native fleet evidence required"
    );
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.as_slice() {
        #[cfg(epoch166_next_checkpoint)]
        [op] if op == "scope" => generation(),
        [op, mode, path, sha]
            if op == "owner" && matches!(mode.as_str(), "prestart" | "held" | "post-guard") =>
        {
            let fleet = reference(Path::new(path), sha);
            current_fleet(&fleet)?;
            owner(mode, &fleet, &generation()?)
        }
        #[cfg(epoch166_capture_repair)]
        [op, mode, path, sha]
            if op == "observe" && matches!(mode.as_str(), "prestart" | "held") =>
        {
            // The sole writer observes the previous accepted fleet while its
            // scheduled observer is completing. Quote and release must still
            // use the strict current-fleet owner command.
            let fleet = reference(Path::new(path), sha);
            accepted_fleet(&fleet)?;
            owner(mode, &fleet, &generation()?)
        }
        #[cfg(not(epoch166_capture_repair))]
        [op, mode, path, sha, provider, seal]
            if op == "quote" && matches!(mode.as_str(), "prestart" | "held" | "post-guard") =>
        {
            price(mode, &reference(Path::new(path), sha), provider, seal)
        }
        #[cfg(epoch166_capture_repair)]
        _ => bail!(
            "expected owner or observe STAGE FLEET SHA; the capture route requires an enrolled native provider quote"
        ),
        #[cfg(not(epoch166_capture_repair))]
        _ => bail!("expected owner STAGE FLEET SHA, or quote STAGE FLEET SHA PROVIDER SEAL_SHA"),
    }
}
fn main() -> Result<()> {
    println!("{}", serde_json::to_string(&dispatch()?)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn v6_price_requires_exact_completion_provider_and_v8_writer() {
        let root = Path::new(RT);
        let complete = reference(
            &root
                .join("epoch145-guarded-export-20261121-v1/state")
                .join(V6_INVOCATION)
                .join("complete.json"),
            "completion",
        );
        let checker = reference(
            &root.join(V6_PROVIDER).join("deployment-seal-receipt.json"),
            V6_PROVIDER_SHA,
        );
        let price = json!({
            "phase145":{
                "stage":"v6-semantic-complete-drained",
                "completed_invocation_id":V6_INVOCATION,
                "completion":complete,
                "checker_seal":checker,
            },
            "status_registration":{
                "invocation_id":V8_INVOCATION,
                "consumer_seal":reference(&root.join(V8_SEAL), V8_SEAL_SHA),
            }
        });
        assert_eq!(v6_price_refs(&price).unwrap(), (&complete, &checker));
        for (path, replacement) in [
            ("/phase145/stage", json!("v5z-semantic-complete-drained")),
            ("/phase145/completed_invocation_id", json!("foreign")),
            ("/phase145/completion", Value::Null),
            ("/phase145/checker_seal/path", json!("/different/receipt")),
            ("/phase145/checker_seal/sha256", json!("foreign")),
            ("/status_registration/invocation_id", json!("foreign")),
            (
                "/status_registration/consumer_seal/sha256",
                json!("foreign"),
            ),
        ] {
            let mut wrong = price.clone();
            *wrong.pointer_mut(path).unwrap() = replacement;
            assert!(v6_price_refs(&wrong).is_err(), "{path}");
        }
    }

    fn fixture() -> (Value, Value, Value, Value) {
        let fleet_ref = json!({"path":"/fleet","sha256":"test"});
        let fleet = json!({"complete_cycle_conservative_available_DATA_bytes":MIN_FLOOR+16_000});
        let evidence = json!({"retry11_terminal":"spent"});
        let native = json!({"schema":"horizon-incident-replay-fit-v1","epoch":145,"fleet":fleet_ref,
            "recorded_unix_seconds":100,"fits":true,"candidate":null,"bounded_qualification":null,
            "replay_launch_authorized":false,"resource_credit_bytes":0,
            "complete_cpu_quota_micros":64_000_000,"complete_memory_plus_reserve_bytes":810_658_050_048u64,
            "failed_cold166":{"terminal":"spent","reservation_ending_bytes":0},
            "bookings":{"166":{"root":LANE,"run":Path::new(LANE).join(PRIOR),"cap_bytes":LEGACY_CAP,
                "physical_bytes":LEGACY_CAP-2000,"remaining_bytes":2000,"measurement":"two complete stopped-tree walks"}},
            "epoch159_donor_cover":{"fleet":fleet_ref,"native_recorded_unix_seconds":100,"schema":"horizon-145-drained-159-donor-cover-v1",
                "native_home_required":MIN_FLOOR+10_000,"remaining_home_bytes":4000},
            "full166_zero_remaining_native_HOME_bytes":MIN_FLOOR+4000,
            "active168_guard_floor":MIN_FLOOR,"survivors":{"172":{"guard":{"floor":MIN_FLOOR+3000}}},
            "candidate136":{"occupied":false},"replacements":{"167":{"floor":MIN_FLOOR+100}},
            "protected_raw_floor_bytes":MIN_FLOOR,"complete_required_HOME_bytes":MIN_FLOOR+6000,
            "available_HOME_bytes":MIN_FLOOR+20_000,"required_available_memory_bytes":100,"available_memory_bytes":101,
            "status_registration":{"invocation_id":"same"}});
        (native, fleet_ref, fleet, evidence)
    }

    #[test]
    fn v9_quote_keeps_retry5_at_prestart_held_and_postguard() {
        let (mut n, r, mut f, e) = fixture();
        let base = MIN_FLOOR + 6000;
        let zero = MIN_FLOOR + 4000;
        let donor = MIN_FLOOR + 10000;
        let lag = 8u64 << 30;
        let current = donor + lag + 2000;
        n["complete_required_HOME_bytes"] = json!(current);
        n["available_HOME_bytes"] = json!(current + 10000);
        f["complete_cycle_conservative_available_DATA_bytes"] = json!(current + 9000);
        n["epoch159_donor_cover"]["credited_retirement_bytes"] = json!(0);
        n["retry5_retained_source"] = json!({"path":"/retained","sha256":"fixture"});
        n["bookings"]["168"] = json!({"cap_bytes":512u64<<30,"remaining_bytes":2000});
        n["retry5_complete_booking"] = json!({
            "schema":"horizon-168-retry5-complete-booking-v1", "funded":true,
            "outside_cap_stop_allowance_bytes":lag, "candidate_remaining_bytes":2000,
            "retained_guard_floor_bytes":MIN_FLOOR, "retained_base_HOME_bytes":donor,
            "retained_source":n["retry5_retained_source"], "complete_required_HOME_bytes":current
        });
        n["full166_retry5_projection"] = json!({
            "native_current_HOME_bytes":base, "native_zero_remaining_HOME_bytes":zero,
            "funded_current_HOME_bytes":current, "funded_zero_remaining_HOME_bytes":current-2000
        });
        let prior = prestart_price(&n, &r, &f, &e, 101, true).unwrap();
        assert_eq!(prior["complete_required_HOME_bytes"], current);
        assert_eq!(prior["phase145"], n["phase145"]);
        assert_ne!(home_funding(&n, true).unwrap().0, donor);
        assert!(home_funding(&n, false).is_err());
        n["population"] = json!({(UNIT):[[17,45]]});
        let mut actor = json!({"producer_pid":17,"start_ticks":45,"armed_floor":current-2000});
        let mut held = prior.clone();
        reprice_held(&mut held, &n, &actor, &prior, &f, true).unwrap();
        assert_eq!(held["complete_required_HOME_bytes"], current);
        actor["first_guard"] = json!({"physical_bytes":LEGACY_CAP-2100, "available_bytes":current+150});
        let mut guarded = prior.clone();
        reprice_held(&mut guarded, &n, &actor, &prior, &f, true).unwrap();
        assert_eq!(guarded["complete_required_HOME_bytes"], current + 100);
        assert_eq!(
            guarded["retry5_complete_booking"],
            n["retry5_complete_booking"]
        );
        actor["first_guard"]["available_bytes"] = json!(current + 99);
        assert!(reprice_held(&mut guarded, &n, &actor, &prior, &f, true).is_err());
        n["full166_retry5_projection"]["funded_zero_remaining_HOME_bytes"] = json!(current - 2001);
        assert!(home_funding(&n, true).is_err());
    }

    #[test]
    fn rejects_crossed_semantic_completion_and_v12_process() {
        let root = Path::new(RT);
        let seal = reference(
            &root.join(V12_PACKAGE).join("deployment-seal-receipt.json"),
            V12_SEAL_SHA,
        );
        let writer = json!({"consumer_seal":seal,"invocation_id":"3".repeat(32),"pid":723,"start_ticks":931});
        for (owner, other) in [
            (&V9_COMPLETION, &V10_COMPLETION),
            (&V10_COMPLETION, &V9_COMPLETION),
        ] {
            let mut n = json!({
                "phase145":{
                    "stage":owner.stage,"completed_invocation_id":owner.invocation,
                    "completion":reference(&root.join("epoch145-guarded-export-20261121-v1/state")
                        .join(owner.invocation).join("complete.json"),"completion"),
                    "semantic_receipt":reference(&root.join(owner.handoff).join("SEMANTIC_COMPLETION.json"),"semantics"),
                    "checker_seal":reference(&root.join(owner.checker).join("deployment-seal-receipt.json"),owner.checker_sha)
                },
                "status_registration":writer
            });
            census_price_refs(&n, owner).unwrap();
            assert!(census_price_refs(&n, other).is_err());
            n["phase145"]["completed_invocation_id"] = json!(other.invocation);
            assert!(census_price_refs(&n, owner).is_err());
            n["phase145"]["completed_invocation_id"] = json!(owner.invocation);
            n["status_registration"]["consumer_seal"] =
                json!({"path":V8_SEAL,"sha256":V8_SEAL_SHA});
            assert!(census_price_refs(&n, owner).is_err());
        }
        let ready = json!({"schema":"horizon-epoch166-cadence-rejoin-ready-v1","package":seal});
        let mut active = json!({
            "schema":"horizon-epoch166-cadence-rejoin-active-v1","producer_mutations":false,
            "ready":reference(&root.join(V12_READY),"ready"),
            "new":{"unit":V12_UNIT,"program":root.join(V12_PACKAGE).join("status_cycle.py"),
                "invocation_id":writer["invocation_id"],"pid":writer["pid"],"start_ticks":writer["start_ticks"] }
        });
        v12_identity(&writer, &active, &ready).unwrap();
        active["new"]["start_ticks"] = json!(932);
        assert!(v12_identity(&writer, &active, &ready).is_err());
    }

    #[test]
    fn transfers_one_whole_tree_and_preserves_donor_and_incumbents() {
        let (mut n, r, f, e) = fixture();
        let q = prestart_price(&n, &r, &f, &e, 101, false).unwrap();
        assert_eq!(q["protected_raw_floor_bytes"], MIN_FLOOR + 8000);
        assert_eq!(q["complete_required_HOME_bytes"], MIN_FLOOR + 10000);
        assert_eq!(q["available_HOME_bytes"], MIN_FLOOR + 16000);
        assert_eq!(q["bookings"]["166"]["remaining_bytes"], 2000);
        assert_eq!(q["replay_launch_authorized"], false);
        n["replacements"]["167"]["floor"] = json!(MIN_FLOOR + 9000);
        let q = prestart_price(&n, &r, &f, &e, 101, false).unwrap();
        assert_eq!(q["complete_required_HOME_bytes"], MIN_FLOOR + 11000);
        n["epoch159_donor_cover"]["remaining_home_bytes"] = json!(999);
        assert!(prestart_price(&n, &r, &f, &e, 101, false).is_err());
    }
    #[test]
    fn incumbent_commitments_remain_when_the_tree_reaches_its_cap() {
        let (mut n, r, f, e) = fixture();
        n["full166_zero_remaining_native_HOME_bytes"] = n["complete_required_HOME_bytes"].clone();
        n["epoch159_donor_cover"]["remaining_home_bytes"] = json!(0);
        let q = prestart_price(&n, &r, &f, &e, 101, false).unwrap();
        assert_eq!(q["complete_required_HOME_bytes"], MIN_FLOOR + 12000);
        assert_eq!(q["protected_raw_floor_bytes"], MIN_FLOOR + 10000);
        n["available_HOME_bytes"] = json!(MIN_FLOOR + 11000);
        assert!(prestart_price(&n, &r, &f, &e, 101, false).is_err());
        n.as_object_mut()
            .unwrap()
            .remove("full166_zero_remaining_native_HOME_bytes");
        assert!(prestart_price(&n, &r, &f, &e, 101, false).is_err());
    }
    #[test]
    fn rejects_foreign_spent_stale_and_underfunded_evidence() {
        let (n, r, f, e) = fixture();
        for (path, value) in [
            ("/epoch", json!(166)),
            ("/bookings/166/run", json!(Path::new(LANE).join(RUN))),
            ("/bookings/166/remaining_bytes", json!(1999)),
            ("/failed_cold166/terminal", json!("other")),
            ("/recorded_unix_seconds", json!(101)),
            ("/available_memory_bytes", json!(99)),
            (
                "/epoch159_donor_cover/native_home_required",
                json!(MIN_FLOOR + 5999),
            ),
            ("/available_HOME_bytes", json!(MIN_FLOOR + 9999)),
            ("/replay_launch_authorized", json!(true)),
        ] {
            let mut bad = n.clone();
            *bad.pointer_mut(path).unwrap() = value;
            assert!(
                prestart_price(&bad, &r, &f, &e, 100, false).is_err(),
                "{path}"
            );
        }
        assert!(prestart_price(&n, &r, &f, &e, 221, false).is_err());
    }
    #[test]
    fn guarded_quote_uses_smallest_measurement_and_checks_the_armed_floor() {
        let (mut n, r, f, e) = fixture();
        let prior = prestart_price(&n, &r, &f, &e, 101, false).unwrap();
        n["population"] = json!({(UNIT):[[17,45]]});
        let mut actor = json!({"producer_pid":17,"start_ticks":45,"armed_floor":MIN_FLOOR+8000,
            "first_guard":{"physical_bytes":LEGACY_CAP-2100,"available_bytes":MIN_FLOOR+14000}});
        let mut q = prior.clone();
        reprice_held(&mut q, &n, &actor, &prior, &f, false).unwrap();
        assert_eq!(q["bookings"]["166"]["remaining_bytes"], 2100);
        assert_eq!(q["complete_required_HOME_bytes"], MIN_FLOOR + 10100);
        assert_eq!(q["candidate"], actor);
        actor["armed_floor"] = json!(MIN_FLOOR + 7999);
        assert!(reprice_held(&mut q, &n, &actor, &prior, &f, false).is_err());
        actor["armed_floor"] = json!(MIN_FLOOR + 8000);
        n["population"][UNIT] = json!([[17, 46]]);
        assert!(reprice_held(&mut q, &n, &actor, &prior, &f, false).is_err());
    }
}
