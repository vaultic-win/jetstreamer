//! Independent, network-isolated full PoH and plugin playback for the committed original epoch 172.
#[allow(dead_code)]
#[path = "../../horizon_epoch168_private_verify/custody.rs"]
mod custody;
#[allow(dead_code)]
#[path = "../../horizon_epoch168_private_verify/scan.rs"]
mod scan;
#[allow(dead_code)]
#[path = "../../horizon_epoch168_private_verify/scope.rs"]
mod scope;

#[allow(dead_code)]
#[path = "../../horizon_epoch168_private_verify/dispatch167.rs"]
mod dispatch167;

use anyhow::{Context, Result, ensure};
use custody::{Bound, bound, num, reference, string};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
use std::os::unix::fs::{DirBuilderExt, MetadataExt, OpenOptionsExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

const DELIVERY: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch172-current-delivery-20261121-v1";
const READER: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch168-current-anza-reader-20261127-v1";
const EQ: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch168-current-anza-read-only-20261127-v1/compiled-input-equivalence.json";
const EVENT: &str = "9de8fa9189531792ecf44bd83408b1a162a666b621d0cf695072d8b3c53faa01";
const ARCHIVE: &str = "/home/sol/.jetstreamer-private/epoch172-standard-lane-20261110-v1/full-metered-20261120-v1/ledger/epoch-172.jet";
const ARCHIVE_SHA: &str = "277695cb2f889e4345faa671827418d3e8e654a5b711c76c23bd2d47c034c240";
// Measured from the V2 header by the bounded native reader on the committed inode.
const HEADER_SHA: &str = "4323747d3dd75f3c1e2a64771b47d08bcf3d1b4c66ced663c1855c8d4d9f4220";
const CPU: u64 = 500_000;
const RAM: u64 = 2 << 30;
const HOME: u64 = 16 << 20;
const LENGTH: u64 = 114_876_760_099;
const FIRST: u64 = 74_304_000;
const LAST: u64 = 74_735_999;
const UNIT: &str = "horizon-172-original-private-verification-20261128-v1.service";

fn fixed(path: impl Into<PathBuf>, sha: &str) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha.to_owned(),
    }
}
fn root() -> &'static Path {
    Path::new(DELIVERY)
}
fn reader_branch() -> Result<Value> {
    scope::branch(&fixed(
        EQ,
        "c11f9e060b518ef772379975e3008b0f630f21929230dc61c3980ddc0868f67f",
    ))
}
fn private_dir(p: &Path) -> Result<()> {
    let m = fs::symlink_metadata(p)?;
    ensure!(
        m.is_dir()
            && p.canonicalize()? == p
            && m.uid() == 0
            && m.gid() == 0
            && m.mode() & 0o777 == 0o700,
        "unrecognized private directory {}",
        p.display()
    );
    Ok(())
}
fn receipt(dir: &Path, name: &str, data: &Value) -> Result<Bound> {
    let path = dir.join(name);
    let mut f = tempfile::NamedTempFile::new_in(dir)?;
    serde_json::to_writer_pretty(&mut f, data)?;
    writeln!(f)?;
    f.as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    f.as_file().sync_all()?;
    f.persist_noclobber(&path)?;
    File::open(dir)?.sync_all()?;
    bound(&path)
}

fn archive_stamp(m: fs::Metadata) -> Result<Value> {
    ensure!(
        m.is_file()
            && m.dev() == 64512
            && m.ino() == 115671061
            && m.len() == LENGTH
            && m.uid() == 1001
            && m.gid() == 1003
            && m.mode() == 0o100440
            && m.nlink() == 1,
        "different epoch 172 archive, ownership or links"
    );
    Ok(
        json!({"device":m.dev(),"inode":m.ino(),"length":m.len(),"uid":m.uid(),"gid":m.gid(),"mode":m.mode(),
        "link_count":m.nlink(),"modified_seconds":m.mtime(),"modified_nanoseconds":m.mtime_nsec(),
        "changed_seconds":m.ctime(),"changed_nanoseconds":m.ctime_nsec()}),
    )
}

struct Inputs {
    event: Bound,
    terminal: Bound,
    expectation: Bound,
    boundary: Value,
    main: Bound,
    verifier: Bound,
    pipeline: Bound,
    file: File,
    stamp: Value,
}

impl Inputs {
    fn load() -> Result<Self> {
        let event = fixed(root().join("COMMITTED_EVENT_FOR_VERIFICATION.json"), EVENT);
        let data = event.json()?;
        ensure!(
            data["epoch"] == 172
                && data["archive_publication_authorized"] == false
                && data["archive_verification_completed"] == false,
            "different original verification event"
        );
        let terminal = reference(&data, "terminal")?;
        let t = terminal.json()?;
        let native = fixed(
            root().join("terminal-tools/terminal172"),
            "fa1330215d2d6238f432fc32e3352a9332e729d75aa49c34b39852131973bb0b",
        );
        native.binary()?;
        let actual = Command::new(&native.path).arg("inspect").output()?;
        ensure!(
            actual.status.success()
                && serde_json::from_slice::<Value>(&actual.stdout)? == t
                && t["local_archive"] == data["committed_archive"]
                && t["committed_receipt"] == data["committed_batch"]
                && t["local_archive"]
                    == json!({"path":ARCHIVE,"sha256":ARCHIVE_SHA,"size":LENGTH,"device":64512,"inode":115671061})
                && reference(&data, "guard_retirement")?.json()?["binding"]["terminal"]
                    == json!(terminal),
            "native source identity differs from authenticated event"
        );
        let path = Path::new(ARCHIVE);
        ensure!(path.canonicalize()? == path, "indirect archive");
        let file = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(path)?;
        let stamp = archive_stamp(file.metadata()?)?;
        // The batch is owned by the producer. The root terminal pins its bytes and transaction.
        let batch = reference(&t, "committed_receipt")?;
        let batch_file = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(&batch.path)?;
        let m = batch_file.metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.len() < 1 << 20
                && batch.path.canonicalize()? == batch.path,
            "wrong committed batch"
        );
        let mut bytes = Vec::new();
        batch_file.take((1 << 20) + 1).read_to_end(&mut bytes)?;
        ensure!(
            custody::digest(&bytes) == batch.sha256,
            "committed batch digest changed"
        );
        let b: Value = serde_json::from_slice(&bytes)?;
        let members = b["outcome"]["members"]
            .as_array()
            .context("missing committed members")?;
        ensure!(
            b["transaction_id"] == t["transaction_id"]
                && b["epochs"] == json!([172])
                && b["outcome"]["kind"] == "committed"
                && members.len() == 1
                && members[0]["epoch"] == 172
                && members[0]["archive_sha256"] == ARCHIVE_SHA
                && members[0]["committed_archive"] == stamp,
            "archive metadata differs from the committed batch"
        );
        let expectation = reference(&data, "expectation")?;
        let boundary = expectation.json()?;
        ensure!(
            boundary["epoch"] == 172
                && boundary["parent_slot"] == FIRST - 1
                && boundary["terminal_slot"] == LAST
                && boundary["parent_blockhash"] == "GNF7tpbnZajN5UPJN4cetpBUyvYoZkc4qrnXvGY7xXx2"
                && boundary["terminal_blockhash"] == "8zpSAJW9unont9R6Ztv3BMFY1sdkTj1rCgGmkF3r9qXp",
            "different independent epoch 172 boundary"
        );
        let proofs = boundary["independent_evidence"]
            .as_array()
            .context("independent RPC evidence")?;
        ensure!(
            proofs.len() == 8,
            "incomplete independent boundary evidence"
        );
        for proof in proofs {
            serde_json::from_value::<Bound>(proof.clone())?.binary()?;
        }
        let pkg = fixed(
            Path::new(READER).join("PACKAGE.json"),
            "62b7dd8b88c1210f685932c0dfe2d727ea0686af56953b55132f94bcb92ca7ba",
        )
        .json()?;
        let main = reference(&pkg, "main")?;
        let qualification = main.json()?;
        let verifier = reference(&qualification, "full_verifier")?;
        let pipeline = reference(&qualification, "pipeline")?;
        ensure!(
            qualification["full_and_plugin_capabilities_accepted"] == true
                && qualification["source_artifact_correspondence_accepted"] == true
                && qualification["minimum_thread_stack_bytes"] == 67108864
                && pkg["binaries"]["horizon_pipeline"] == json!(pipeline)
                && pkg["binaries"]["verify_archive"] == json!(verifier)
                && verifier.path == Path::new(READER).join("verify_archive")
                && pipeline.path == Path::new(READER).join("horizon_pipeline"),
            "unbound reader or feature qualification"
        );
        verifier.binary()?;
        pipeline.binary()?;
        let input = Self {
            event,
            terminal,
            expectation,
            boundary,
            main,
            verifier,
            pipeline,
            file,
            stamp,
        };
        input.unchanged()?;
        Ok(input)
    }
    fn unchanged(&self) -> Result<()> {
        let p = Path::new(ARCHIVE);
        ensure!(
            p.canonicalize()? == p
                && self.stamp == archive_stamp(self.file.metadata()?)?
                && self.stamp == archive_stamp(fs::symlink_metadata(p)?)?,
            "committed archive changed during verification"
        );
        Ok(())
    }
    fn full_args(&self, threads: u64) -> Result<Vec<String>> {
        Ok(vec![
            ARCHIVE.into(),
            "--full".into(),
            "--threads".into(),
            threads.to_string(),
            "--anchor".into(),
            (FIRST - 1).to_string(),
            string(&self.boundary, "parent_blockhash")?.into(),
            "--expected-terminal".into(),
            LAST.to_string(),
            string(&self.boundary, "terminal_blockhash")?.into(),
            "--expected-provenance-sha256".into(),
            HEADER_SHA.into(),
        ])
    }
    fn describe(&self) -> Result<Value> {
        Ok(
            json!({"schema":"horizon-172-original-verification-plan-v1","epoch":172,"event":self.event,
            "archive":{"path":ARCHIVE,"sha256":ARCHIVE_SHA,"stamp":self.stamp},"terminal":self.terminal,
            "expectation":self.expectation,"measured_v2_provenance_sha256":HEADER_SHA,"qualification":self.main,"full_verifier":self.verifier,"pipeline":self.pipeline,
            "reader_branch":reader_branch()?,"unit":UNIT,"threads":2,"cpu_quota_micros":CPU,"ram_bytes":RAM,
            "home_bytes":HOME,"archive_scratch_bytes":0,"canonical_writes":false,"full_args":self.full_args(2)?}),
        )
    }
}

fn same_plan(opening: &Value, fresh: &Value) -> bool {
    // Each side checked its full compiler graph. A newer equivalent branch tip may
    // arrive in the short interval between pricing and starting the verifier.
    let mut expected = opening.clone();
    let mut actual = fresh.clone();
    let old = expected
        .as_object_mut()
        .and_then(|o| o.remove("reader_branch"));
    let new = actual
        .as_object_mut()
        .and_then(|o| o.remove("reader_branch"));
    match (old, new) {
        (Some(a), Some(b)) => {
            expected == actual
                && a["reader_comparison"] == b["reader_comparison"]
                && a["compiled_from"] == b["compiled_from"]
                && a["compiled_inputs"] == b["compiled_inputs"]
        }
        _ => false,
    }
}

fn budget(a: &Value, roster: &Value, plan: &Value, now: f64) -> Result<()> {
    let recorded = roster["recorded_unix_seconds"]
        .as_f64()
        .context("roster clock")?;
    let issued = a["issued_at"].as_f64().context("admission clock")?;
    let until = a["valid_until"].as_f64().context("deadline")?;
    ensure!(
        a["schema"] == "horizon-172-original-local-verification-admission-v1"
            && same_plan(&a["plan"], plan)
            && a["epoch"] == 172
            && a["unit"] == UNIT
            && a["canonical_writes"] == false
            && a["owner"] == "/root"
            && a["fits"] == true
            && roster["fits"] == true
            && a["provider"] == a["registered_172_charge"]["provider"]
            && a["provider"] == roster["package"]
            && roster["resource_credit_bytes"] == 0
            && roster["preparation_only"] == false
            && a["fleet"] == roster["fleet"]
            && a["writer"] == roster["writer"]
            && a["registered_172_charge"]["unit"] == UNIT
            && a["registered_172_charge"]["ram_bytes"] == RAM
            && a["registered_172_charge"]["home_bytes"] == HOME
            && a["registered_172_charge"]["cpu_quota_micros"] == CPU
            && a["registered_172_charge"]["archive_scratch_bytes"] == 0
            && num(roster, "ram_margin")? >= num(a, "remaining_ram_bytes")?
            && num(roster, "home_margin")? >= num(a, "remaining_home_bytes")?
            && recorded <= issued
            && issued <= now
            && now <= until
            && until - recorded <= 180.0,
        "unfunded, stale or mismatched scan admission"
    );
    // A root-approved charge can already be debited by the current full-roster provider.
    // Otherwise the full request must be subtracted before accepting the remaining margin.
    let registered = &a["registered_172_charge"];
    if roster.get("private_verification172") != Some(registered) {
        ensure!(
            num(a, "remaining_ram_bytes")?
                .checked_add(RAM)
                .is_some_and(|sum| sum <= num(roster, "ram_margin").unwrap_or_default())
                && num(a, "remaining_home_bytes")?
                    .checked_add(HOME)
                    .is_some_and(|sum| sum <= num(roster, "home_margin").unwrap_or_default()),
            "scan not fully debited against the roster"
        );
    }
    Ok(())
}

fn permits(admission: &Bound, dir: &Path, plan: &Value) -> Result<()> {
    private_dir(dir)?;
    ensure!(
        dir.parent() == Some(root().join("verification-runs").as_path())
            && admission.path == dir.join("ADMISSION.json"),
        "unregistered admission location"
    );
    let a = admission.json()?;
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs_f64();
    let r = reference(&a, "whole_roster")?;
    let roster = r.json()?;
    budget(&a, &roster, plan, now)?;
    let provider = reference(&a, "provider")?;
    ensure!(
        reference(&a, "deployment")? == sealed_executable()?.0,
        "different verifier deployment"
    );
    let p = provider.json()?;
    ensure!(
        p["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && p["members"]
                .as_array()
                .context("provider members")?
                .iter()
                .any(|x| x["name"] == "capacity.py"),
        "invalid roster provider"
    );
    let placement = &a["cpu_placement"];
    ensure!(
        placement["slice"] == "system.slice"
            && placement["fits"] == true
            && placement["proposed_cpu_quota_micros"] == CPU
            && placement["original_producer"] == "0e17b745938546608b0bdc52815151d0"
            && placement["preserves_audit_slice"] == true,
        "unregistered original half-core placement"
    );
    let cg = fs::read_to_string("/proc/self/cgroup")?;
    ensure!(
        cg.trim() == format!("0::/system.slice/{UNIT}"),
        "unexpected verifier cgroup"
    );
    let base = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    for (k, v) in [
        ("cpu.max", "50000 100000".to_owned()),
        ("memory.max", RAM.to_string()),
        ("memory.swap.max", "0".into()),
        ("pids.max", "96".into()),
    ] {
        ensure!(
            fs::read_to_string(base.join(k))?.trim() == v,
            "wrong verifier limit {k}"
        );
    }
    ensure!(
        std::env::var("RUST_MIN_STACK")? == "67108864"
            && fs::read_link("/proc/self/ns/net")? != fs::read_link("/proc/1/ns/net")?
            && fs::read_link("/proc/self/ns/mnt")? != fs::read_link("/proc/1/ns/mnt")?,
        "different scan isolation"
    );
    Ok(())
}

fn validate(full: &str, plugin: &Value, args: &[String], pipeline: &Path) -> Result<()> {
    let p = &plugin["report"];
    let expected: Vec<_> = std::iter::once(pipeline.display().to_string())
        .chain(args.iter().cloned())
        .collect();
    ensure!(
        plugin["schema"] == "jetstreamer-horizon-plugin-playback-v1"
            && plugin["source"] == json!(Path::new(ARCHIVE).parent())
            && plugin["invocation"] == json!(expected)
            && plugin["full_epoch_verified"] == true
            && plugin["expected_first_slot"] == FIRST
            && plugin["expected_last_slot"] == LAST
            && p["epoch"] == 172
            && p["worker_count"] == 2
            && p["slots"] == 432000
            && p["first_slot"] == FIRST
            && p["last_slot"] == LAST
            && p["blocks"] == 384493
            && p["skipped"] == 47507
            && p["transactions"] == 220241274
            && p["stream_digest"].as_array().is_some_and(
                |x| x.len() == 32 && x.iter().all(|v| v.as_u64().is_some_and(|n| n <= 255))
            ),
        "incomplete or different native plugin coverage"
    );
    let orphan = num(p, "orphan_updates")?
        .checked_add(num(p, "epoch_updates")?)
        .context("orphan count overflow")?;
    for (key, value) in [
        ("slots (blk+skipped)", 432000),
        ("slot frames visited", 432000),
        ("blocks", 384493),
        ("skipped slots", 47507),
        ("transactions", 220241274),
        ("entries", num(p, "entries")?),
        ("tx account updates", num(p, "transaction_updates")?),
        ("orphan updates", orphan),
    ] {
        ensure!(
            scan::count(full, key)? == value,
            "full and plugin disagree on {key}"
        );
    }
    let digests: Vec<_> = full
        .lines()
        .filter_map(|l| l.strip_prefix("archive provenance V2: structurally valid; sha256="))
        .collect();
    ensure!(digests.len()==1 && digests[0].split_once(' ').is_some_and(|(digest,_)|digest == HEADER_SHA)
         && full.lines().any(|l|l.trim() == "chain anchor:        slot=74303999 blockhash=GNF7tpbnZajN5UPJN4cetpBUyvYoZkc4qrnXvGY7xXx2")
         && full.lines().any(|l|l.starts_with("CANONICAL TERMINAL OK: expected slot=74735999 blockhash=8zpSAJW9unont9R6Ztv3BMFY1sdkTj1rCgGmkF3r9qXp,"))
         && full.lines().any(|l|l.starts_with("RESULT: OK:"))
         && full.lines().any(|l|l.trim() == "PoH recompute: 384,493 OK, 0 mismatched"),
         "missing V2 structural, PoH or independent boundary proof");
    Ok(())
}

fn run(mut input: Inputs, admission: Bound) -> Result<Value> {
    let dir = admission.path.parent().context("admission dir")?;
    let plan = input.describe()?;
    permits(&admission, dir, &plan)?;
    let iid = std::env::var("INVOCATION_ID")?;
    ensure!(
        iid.len() == 32 && iid.bytes().all(|b| b.is_ascii_hexdigit()),
        "invalid invocation"
    );
    let started = receipt(
        dir,
        "STARTED.json",
        &json!({"admission":admission,"plan":plan,"invocation":iid,"pid":std::process::id()}),
    )?;
    let mut hash = Sha256::new();
    let mut n = 0u64;
    let mut buffer = vec![0; 1024 * 1024];
    loop {
        let bytes = input.file.read(&mut buffer)?;
        if bytes == 0 {
            break;
        }
        hash.update(&buffer[..bytes]);
        let before = n;
        n += bytes as u64;
        ensure!(n <= LENGTH, "committed archive grew during hashing");
        if n >> 32 != before >> 32 {
            eprintln!("original epoch 172 SHA-256 checked {n} of {LENGTH} bytes");
        }
    }
    ensure!(
        n == LENGTH && format!("{:x}", hash.finalize()) == ARCHIVE_SHA,
        "independent SHA-256 or length mismatch"
    );
    input.unchanged()?;
    let hashed = receipt(
        dir,
        "HASHED.json",
        &json!({"started":started,"invocation":iid,"bytes":n,"sha256":ARCHIVE_SHA,"stamp":input.stamp}),
    )?;
    let full = scan::job("full", &input.verifier, &input.full_args(2)?, dir)?;
    input.unchanged()?;
    let full_ref = receipt(
        dir,
        "FULL.json",
        &json!({"hash":hashed,"invocation":iid,"native":full}),
    )?;
    let plugin_path = dir.join("plugin.json");
    let argv = vec![
        "172".into(),
        Path::new(ARCHIVE).parent().unwrap().display().to_string(),
        "--verify-only".into(),
        "--threads".into(),
        "2".into(),
        "--verification-report".into(),
        plugin_path.display().to_string(),
    ];
    let playback = scan::job("playback", &input.pipeline, &argv, dir)?;
    fs::set_permissions(&plugin_path, fs::Permissions::from_mode(0o400))?;
    File::open(&plugin_path)?.sync_all()?;
    let plugin = bound(&plugin_path)?;
    validate(
        &fs::read_to_string(dir.join("full.stdout"))?,
        &plugin.json()?,
        &argv,
        &input.pipeline.path,
    )?;
    input.unchanged()?;
    let closing = reader_branch()?;
    Ok(json!(receipt(
        dir,
        "VERIFIED_LOCAL.json",
        &json!({"schema":"horizon-172-independent-local-verification-v1","epoch":172,
        "invocation":iid,"admission":admission,"event":input.event,"hash":hashed,"full":full_ref,"playback":playback,
        "plugin":plugin,"opening_reader":plan["reader_branch"],"closing_reader":closing,"archive_sha256":ARCHIVE_SHA,
        "exact_coverage":432000,"canonical_r2_verified":false,"canonical_writes":false})
    )?))
}
fn now() -> Result<f64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs_f64())
}
fn source_booking(input: &Inputs, roster: &Value) -> Result<Value> {
    let donor = &roster["original_172_accounting"];
    let native = &roster["base_169"]["native"];
    let event = input.event.json()?;
    ensure!(
        donor == &native["raw"]["joint"]["original_172_accounting"]
            && donor["phase"] == "committed"
            && donor["committed"]["terminal"] == json!(input.terminal)
            && donor["committed"]["guard_retirement"] == event["guard_retirement"]
            && donor["invocation_id"] == "0e17b745938546608b0bdc52815151d0"
            && donor["producer_quota_micros"] == CPU
            && donor["producer_ram"] == 68u64 << 30
            && donor["retained_home_cap"] == 288u64 << 30
            && donor["guard_ram"] == 1u64 << 30
            && donor["guard_quota_micros"] == 250_000
            && native["original172_parent_residency"]["guard_memory_max"] == 1u64 << 30
            && native["original172_parent_residency"]["producer_memory_max"] == 68u64 << 30
            && donor["resource_credit_bytes"] == 0
            && donor["reservation_ending_bytes"] == 0
            && native["original172_parent_residency"]["nonresident_commitment"] == 68u64 << 30,
        "original half-core, terminal or retained reservation changed"
    );
    let publisher = Command::new("/usr/bin/systemctl")
        .args([
            "show",
            "horizon-publish-172-full-committed.service",
            "-p",
            "ActiveState,MainPID,ControlPID,Job",
        ])
        .output()?;
    let state = String::from_utf8(publisher.stdout)?;
    ensure!(
        (publisher.status.success() || publisher.status.code() == Some(4))
            && ["ActiveState=inactive", "MainPID=0", "ControlPID=0", "Job="]
                .iter()
                .all(|x| state.lines().any(|v| v == *x)),
        "original 172 published-source controller is occupied"
    );
    let producer = scan::terminal(
        string(donor, "producer_unit")?,
        string(donor, "invocation_id")?,
    )?;
    Ok(
        json!({"slice":"system.slice","fits":true,"proposed_cpu_quota_micros":CPU,
          "original_producer":donor["invocation_id"],"producer_terminal":producer,"preserves_audit_slice":true,
          "retained_original_producer_quota_micros":donor["producer_quota_micros"]}),
    )
}
fn private_runs() -> Result<PathBuf> {
    let runs = root().join("verification-runs");
    if !runs.try_exists()? {
        fs::DirBuilder::new().mode(0o700).create(&runs)?;
        File::open(root())?.sync_all()?;
    }
    private_dir(&runs)?;
    Ok(runs)
}

type Manager = BTreeMap<String, String>;

fn manager() -> Result<Manager> {
    let out = Command::new("/usr/bin/systemctl")
        .args(["show", "--all", "-p", "Id,LoadState,ActiveState,InvocationID,ExecStart,Result,MainPID,ControlPID,ControlGroup,Job", UNIT])
        .output()?;
    ensure!(
        matches!(out.status.code(), Some(0 | 4)),
        "cannot inspect existing verifier"
    );
    let state: Manager = String::from_utf8(out.stdout)?
        .lines()
        .filter_map(|l| l.split_once('='))
        .map(|(k, v)| (k.to_owned(), v.to_owned()))
        .collect();
    ensure!(
        state.get("Id").map(String::as_str) == Some(UNIT),
        "unexpected verifier unit"
    );
    Ok(state)
}

fn manager_invocation<'a>(state: &'a Manager, old: &Bound) -> Option<&'a str> {
    let exe = root().join("committed-verifier-v1/verify172");
    let args = format!(
        "argv[]={exe} run {ad} {sha}",
        exe = exe.display(),
        ad = old.path.display(),
        sha = old.sha256
    );
    let command = state.get("ExecStart")?;
    let iid = state.get("InvocationID")?;
    (command.split(" ; ").any(|part| part == args)
        && iid.len() == 32
        && iid.bytes().all(|b| b.is_ascii_hexdigit()))
    .then_some(iid.as_str())
}

fn drained(state: &Manager) -> Result<bool> {
    let eq = |key: &str, val: &str| state.get(key).is_some_and(|x| x == val);
    if !(eq("MainPID", "0")
        && eq("ControlPID", "0")
        && eq("Job", "")
        && (eq("ActiveState", "inactive") || eq("ActiveState", "failed")))
    {
        return Ok(false);
    }
    let cg = state.get("ControlGroup").context("missing cgroup")?;
    if cg.is_empty() {
        return Ok(true);
    }
    ensure!(
        cg == &format!("/system.slice/{UNIT}"),
        "wrong verifier cgroup"
    );
    let events = Path::new("/sys/fs/cgroup/system.slice")
        .join(UNIT)
        .join("cgroup.events");
    match fs::read_to_string(events) {
        Ok(v) => Ok(v.lines().any(|l| l == "populated 0")),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(true),
        Err(e) => Err(e.into()),
    }
}

fn failure(iid: &str) -> Result<Value> {
    ensure!(
        iid.len() == 32 && iid.bytes().all(|c| c.is_ascii_hexdigit()),
        "invalid historical verifier invocation"
    );
    let out = Command::new("/usr/bin/journalctl")
        .args([
            "-q",
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_UID=0",
            "_PID=1",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={iid}"),
        ])
        .output()?;
    ensure!(
        out.status.success() && out.stdout.len() < 256 * 1024,
        "cannot read verifier manager events"
    );
    let rows = std::str::from_utf8(&out.stdout)?
        .lines()
        .map(serde_json::from_str)
        .collect::<serde_json::Result<Vec<Value>>>()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    ensure!(
        rows.iter().all(|e| e["_BOOT_ID"] == boot
            && e["UNIT"] == UNIT
            && e["INVOCATION_ID"] == iid
            && e["MESSAGE_ID"] != "7ad2d189f7e94e70a38c781354912448")
            && rows
                .iter()
                .any(|e| e["MESSAGE_ID"] == "d9b373ed55a64feb8242e02dbe79a49c"
                    || e["MESSAGE_ID"] == "be02cf6855d2428ba40df7e9d022f03d"),
        "missing bound PID1 failure for {UNIT}/{iid}"
    );
    Ok(json!(rows))
}

fn previous(runs: &Path) -> Result<Option<Value>> {
    let state = manager()?;
    for entry in fs::read_dir(runs)? {
        let dir = entry?.path();
        private_dir(&dir)?;
        let name = dir.join("ADMISSION.json");
        if !name.try_exists()? {
            continue;
        }
        let ad = bound(&name)?;
        let accepted = dir.join("VERIFIED_LOCAL.json");
        if accepted.try_exists()? {
            let result = bound(&accepted)?;
            ensure!(
                result.json()?["admission"] == json!(ad),
                "misbound completed verifier"
            );
            return Ok(Some(
                json!({"disposition":"existing-local-verification","receipt":result}),
            ));
        }
        if dir.join("FAILED_CLOSED.json").try_exists()?
            || dir.join("SUBMISSION_REFUSED.json").try_exists()?
        {
            continue;
        }
        let matched = manager_invocation(&state, &ad);
        if !drained(&state)? {
            ensure!(
                matched.is_some(),
                "verifier unit occupied by another admission"
            );
            return Ok(Some(
                json!({"disposition":"existing-verifier","admission":ad,"manager":state}),
            ));
        }
        let mut iid = matched.map(str::to_owned);
        for key in ["STARTED.json", "DISPATCH.json"] {
            if dir.join(key).try_exists()? {
                let record = bound(&dir.join(key))?.json()?;
                let saved = string(&record, "invocation")?;
                ensure!(
                    record["admission"] == json!(ad) && iid.as_deref().is_none_or(|i| i == saved),
                    "conflicting native verifier bindings"
                );
                iid = Some(saved.to_owned());
            }
        }
        let events = if let Some(iid) = &iid {
            let events = failure(iid)?;
            if state.get("ActiveState").is_some_and(|v| v == "failed") {
                ensure!(matched == Some(iid.as_str()), "foreign failed unit");
                let reset = Command::new("/usr/bin/systemctl")
                    .args(["reset-failed", UNIT])
                    .status()?;
                ensure!(
                    reset.success() && drained(&manager()?)?,
                    "failed verifier did not release"
                );
            }
            events
        } else {
            ensure!(
                now()? > ad.json()?["valid_until"].as_f64().context("old deadline")?
                    && state.get("LoadState").is_some_and(|v| v == "not-found"),
                "previous admission is still unresolved"
            );
            Value::Null
        };
        receipt(
            &dir,
            "FAILED_CLOSED.json",
            &json!({"admission":ad,"invocation":iid,"manager":state,
            "terminal_events":events,"canonical_writes":false}),
        )?;
    }
    ensure!(drained(&manager()?)?, "verifier unit occupied");
    Ok(None)
}

fn refresh_reader() -> Result<String> {
    let package = root().join("event-tools-bounded");
    fixed(
        package.join("terminal_event.py"),
        "03c9c42155090ddd574afe4fcaa185dc6064e820b85dad00b64b3e41ad8387cf",
    )
    .binary()?;
    let agent = Command::new("/usr/bin/python3").args(["-IB","-c",
        "import sys;sys.path.insert(0,sys.argv[1]);import terminal_event;print(terminal_event.agents())"])
        .arg(&package).output()?;
    ensure!(
        agent.status.success(),
        "the publishing user's authenticated Git route is unavailable"
    );
    let socket = String::from_utf8(agent.stdout)?;
    let result = Command::new("/usr/bin/timeout")
        .args([
            "60",
            "/usr/sbin/runuser",
            "-u",
            "sol",
            "--",
            "/usr/bin/env",
            "-i",
            "HOME=/home/sol",
            "PATH=/usr/bin:/bin",
            "GIT_TERMINAL_PROMPT=0",
            "GIT_SSH_COMMAND=/usr/bin/ssh -o BatchMode=yes -o ConnectTimeout=6",
            &format!("SSH_AUTH_SOCK={}", socket.trim()),
            "/usr/bin/git",
            "-C",
            "/home/sol/workspace/jetstreamer",
            "fetch",
            "--quiet",
            "--no-write-fetch-head",
            "origin",
            "refs/heads/account-updates:refs/remotes/origin/account-updates",
        ])
        .output()?;
    ensure!(
        result.status.success(),
        "fresh account-updates fetch failed"
    );
    scope::git_status(&["rev-parse", "refs/remotes/origin/account-updates"])
}

fn sealed_executable() -> Result<(Bound, Bound)> {
    let tools = root().join("committed-verifier-v1");
    let seal = bound(&tools.join("deployment-seal-receipt.json"))?;
    let members = seal.json()?;
    ensure!(
        members["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && members["destination"] == json!(tools),
        "different verification deployment"
    );
    let rows = members["members"]
        .as_array()
        .context("verification tool members")?;
    let member = rows
        .iter()
        .find(|v| v["name"] == "verify172")
        .context("unregistered scanner")?;
    let exe = fixed(tools.join("verify172"), string(member, "sha256")?);
    exe.binary()?;
    ensure!(
        (
            fs::metadata("/proc/self/exe")?.dev(),
            fs::metadata("/proc/self/exe")?.ino()
        ) == (
            fs::metadata(&exe.path)?.dev(),
            fs::metadata(&exe.path)?.ino()
        ),
        "use sealed verifier admission"
    );
    Ok((seal, exe))
}

fn dispatch(provider: Bound, issue: bool) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "verification admission requires the root coordinator"
    );
    let fetched = refresh_reader()?;
    let input = Inputs::load()?;
    let plan = input.describe()?;
    ensure!(
        plan["reader_branch"]["fetched_commit"] == fetched,
        "branch advanced while checking the reader graph"
    );
    let _lock = dispatch167::lock("/run/horizon-epoch171-to136-g1.operation.lock")?;
    if issue {
        if let Some(existing) = previous(&private_runs()?)? {
            return Ok(existing);
        }
    }
    let roster = dispatch167::roster(&provider)?;
    let placement = source_booking(&input, &roster)?;
    let home = num(&roster, "home_margin")?
        .checked_sub(HOME)
        .context("insufficient HOME for verification evidence")?;
    let ram = num(&roster, "ram_margin")?
        .checked_sub(RAM)
        .context("insufficient RAM for local verification")?;
    // Use the original producer's half-core. Charge RAM and evidence above the
    // complete incumbent roster, including each live sibling's protected runway.
    let issued = now()?;
    let until = roster["recorded_unix_seconds"]
        .as_f64()
        .context("roster clock")?
        + 150.0;
    let mut a = json!({"schema":"horizon-172-original-local-verification-admission-v1","epoch":172,"owner":"/root",
        "plan":plan,"unit":UNIT,"fits":roster["fits"],"provider":provider,"fleet":roster["fleet"],"writer":roster["writer"],
        "registered_172_charge":{"provider":provider,"unit":UNIT,"ram_bytes":RAM,"home_bytes":HOME,"archive_scratch_bytes":0,"cpu_quota_micros":CPU},
        "remaining_home_bytes":home,"remaining_ram_bytes":ram,"cpu_placement":placement,"issued_at":issued,"valid_until":until,
        "canonical_writes":false,"resource_credit_bytes":0,"sibling_runways":roster["fifth162_simultaneous_runways"]});
    budget(&a, &roster, &plan, issued)?;
    if !issue {
        return Ok(json!({"prospective":a,"whole_roster":roster,"launched":false}));
    }
    let (seal, exe) = sealed_executable()?;
    let runs = private_runs()?;
    let dir = runs.join(format!(
        "scan-{}",
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()
    ));
    fs::DirBuilder::new().mode(0o700).create(&dir)?;
    File::open(&runs)?.sync_all()?;
    a["whole_roster"] = json!(receipt(&dir, "ROSTER.json", &roster)?);
    a["deployment"] = json!(seal);
    let ad = receipt(&dir, "ADMISSION.json", &a)?;
    let mut command = Command::new("/usr/bin/systemd-run");
    command.args([
        "--quiet",
        "--service-type=exec",
        &format!("--unit={UNIT}"),
        "--slice=system.slice",
        "--setenv=RUST_MIN_STACK=67108864",
        "--setenv=RAYON_NUM_THREADS=2",
        "--setenv=TOKIO_WORKER_THREADS=1",
    ]);
    for prop in [
        "CPUQuota=50%",
        "CPUQuotaPeriodSec=100ms",
        "MemoryMax=2G",
        "MemorySwapMax=0",
        "TasksMax=96",
        "Nice=15",
        "CPUWeight=10",
        "IOSchedulingClass=idle",
        "Restart=no",
        "KillMode=control-group",
        "UMask=0077",
        "LimitCORE=0",
        "LimitFSIZE=4M",
        "PrivateNetwork=yes",
        "PrivateMounts=yes",
        "PrivateTmp=yes",
        "ProtectSystem=strict",
        "ProtectHome=read-only",
        "NoNewPrivileges=yes",
    ] {
        command.arg(format!("--property={prop}"));
    }
    let result = command
        .arg(format!("--property=ReadWritePaths={}", dir.display()))
        .arg(format!("--property=BindReadOnlyPaths={ARCHIVE}"))
        .arg("--")
        .arg(&exe.path)
        .arg("run")
        .arg(&ad.path)
        .arg(&ad.sha256)
        .output()?;
    let state = manager()?;
    if let Some(iid) = manager_invocation(&state, &ad) {
        let dispatch = receipt(
            &dir,
            "DISPATCH.json",
            &json!({"unit":UNIT,"invocation":iid,"admission":ad,
            "deployment":seal,"manager":state,"submit_exit":result.status.code()}),
        )?;
        ensure!(
            result.status.success(),
            "verifier submission returned {}: {}",
            result.status,
            String::from_utf8_lossy(&result.stderr)
        );
        return Ok(
            json!({"disposition":"local-verification-submitted","dispatch":dispatch,"admission":ad}),
        );
    }
    if !result.status.success()
        && drained(&state)?
        && state.get("LoadState").is_some_and(|v| v == "not-found")
        && !dir.join("STARTED.json").try_exists()?
    {
        receipt(
            &dir,
            "SUBMISSION_REFUSED.json",
            &json!({"admission":ad,"error":String::from_utf8_lossy(&result.stderr),"manager":state}),
        )?;
    }
    anyhow::bail!(
        "cannot bind verifier submission to PID1, exit {}: {}",
        result.status,
        String::from_utf8_lossy(&result.stderr)
    )
}

fn main() -> Result<()> {
    let words: Vec<_> = std::env::args().skip(1).collect();
    let result = match words.as_slice() {
        [cmd] if cmd == "plan" => Inputs::load()?.describe()?,
        [cmd, p, d] if cmd == "quote" || cmd == "admit" => dispatch(fixed(p, d), cmd == "admit")?,
        [cmd, p, d] if cmd == "run" => run(Inputs::load()?, fixed(p, d))?,
        _ => anyhow::bail!(
            "usage: verify172 plan | quote|admit PROVIDER_SEAL SHA256 | run ADMISSION SHA256"
        ),
    };
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_local_reports_and_refusals() {
        let args = vec!["172".into(), "/ledger".into(), "--verify-only".into()];
        let native = Path::new("/fixture/horizon_pipeline");
        let plugin = json!({"schema":"jetstreamer-horizon-plugin-playback-v1","source":Path::new(ARCHIVE).parent(),
            "invocation":["/fixture/horizon_pipeline","172","/ledger","--verify-only"],"full_epoch_verified":true,
            "expected_first_slot":FIRST,"expected_last_slot":LAST,"report":{"epoch":172,"worker_count":2,"slots":432000,
            "first_slot":FIRST,"last_slot":LAST,"blocks":384493,"skipped":47507,"transactions":220241274,"entries":155,
            "transaction_updates":31,"orphan_updates":6,"epoch_updates":2,"stream_digest":vec![11u8;32]}});
        let full = format!(
            "archive provenance V2: structurally valid; sha256={} (not runtime/publication admission)\n\
             slots (blk+skipped): 432,000\nslot frames visited: 432,000\nblocks: 384,493\nskipped slots: 47,507\n\
             transactions: 220,241,274\nentries: 155\ntx account updates: 31\norphan updates: 8\n\
             PoH recompute: 384,493 OK, 0 mismatched\n\
             chain anchor:        slot=74303999 blockhash=GNF7tpbnZajN5UPJN4cetpBUyvYoZkc4qrnXvGY7xXx2\n\
             CANONICAL TERMINAL OK: expected slot=74735999 blockhash=8zpSAJW9unont9R6Ztv3BMFY1sdkTj1rCgGmkF3r9qXp, actual=...\n\
             RESULT: OK: every block recomputes\n",
            HEADER_SHA
        );
        validate(&full, &plugin, &args, native).unwrap();
        for bad in [
            full.replace("V2:", "V3:"),
            full.replace(HEADER_SHA, &"a".repeat(64)),
            full.replace("0 mismatched", "1 mismatched"),
            full.replace("74303999", "74303998"),
            full.replace("74735999", "74735998"),
            full.replace("31\norphan", "30\norphan"),
            full.replace("220,241,274", "220,241,273"),
            full.replace(
                "slot frames visited: 432,000",
                "slot frames visited: 431,999",
            ),
            full.replace("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(validate(&bad, &plugin, &args, native).is_err());
        }
        for (field, value) in [
            ("blocks", json!(384492)),
            ("worker_count", json!(1)),
            ("stream_digest", json!(vec![0; 31])),
        ] {
            let mut bad = plugin.clone();
            bad["report"][field] = value;
            assert!(validate(&full, &bad, &args, native).is_err());
        }
    }

    #[test]
    fn manager_requires_the_exact_submitted_command() {
        let ad = fixed("/private/ADMISSION.json", &"a".repeat(64));
        let iid = "f".repeat(32);
        let exe = root().join("committed-verifier-v1/verify172");
        let cmd = format!(
            "{{ path={exe} ; argv[]={exe} run {ad} {sha} ; ignore_errors=no ; pid=123 }}",
            exe = exe.display(),
            ad = ad.path.display(),
            sha = ad.sha256
        );
        let mut manager = Manager::from([
            ("InvocationID".into(), iid.clone()),
            ("ExecStart".into(), cmd.clone()),
        ]);
        assert_eq!(manager_invocation(&manager, &ad), Some(iid.as_str()));
        manager.insert("ExecStart".into(), cmd.replace(&ad.sha256, &"b".repeat(64)));
        assert_eq!(manager_invocation(&manager, &ad), None);
        manager.insert("ExecStart".into(), cmd.replace(" run ", " quote "));
        assert_eq!(manager_invocation(&manager, &ad), None);
    }

    #[test]
    fn private_full_roster_and_expiry() {
        let plan = json!({"epoch":172,"reader_branch":{"reader_comparison":"r","compiled_from":"s","compiled_inputs":175,"fetched_commit":"old"}});
        let registered = json!({"provider":"p","unit":UNIT,"ram_bytes":RAM,"home_bytes":HOME,"cpu_quota_micros":CPU,"archive_scratch_bytes":0});
        let roster = json!({"fits":true,"package":"p","fleet":"f","writer":"w","resource_credit_bytes":0,
            "preparation_only":false,"ram_margin":RAM+8,"home_margin":HOME+10,"recorded_unix_seconds":12345.0});
        let permit = json!({"schema":"horizon-172-original-local-verification-admission-v1","epoch":172,"plan":plan,
            "unit":UNIT,"canonical_writes":false,"owner":"/root","fits":true,"provider":"p","registered_172_charge":registered,
            "fleet":"f","writer":"w","remaining_ram_bytes":8,"remaining_home_bytes":10,"issued_at":12346.0,"valid_until":12496.0});
        budget(&permit, &roster, &plan, 12347.0).unwrap();
        let mut newer = plan.clone();
        newer["reader_branch"]["fetched_commit"] = json!("new-compatible");
        budget(&permit, &roster, &newer, 12347.0).unwrap();
        newer["reader_branch"]["compiled_from"] = json!("unqualified");
        assert!(budget(&permit, &roster, &newer, 12347.0).is_err());
        let mut conservative = permit.clone();
        conservative["remaining_home_bytes"] = json!(1);
        budget(&conservative, &roster, &plan, 12347.0).unwrap();
        for (field, v) in [
            ("home_margin", json!(HOME - 1)),
            ("ram_margin", json!(RAM - 1)),
            ("fits", json!(false)),
            ("package", json!("foreign")),
            ("fleet", json!("other")),
            ("resource_credit_bytes", json!(1)),
        ] {
            let mut bad = roster.clone();
            bad[field] = v;
            assert!(budget(&permit, &bad, &plan, 12347.0).is_err());
        }
        assert!(budget(&permit, &roster, &plan, 12344.0).is_err());
        assert!(budget(&permit, &roster, &plan, 12497.0).is_err());
    }
}
