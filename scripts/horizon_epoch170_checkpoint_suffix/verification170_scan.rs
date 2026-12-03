//! Guarded, zero-copy full verification for the exact epoch 170 V5 archive.
use super::{ARCHIVE_SHA, FIRST, LAST, LENGTH, PARENT, PROVENANCE, TERMINAL, THREAD_STACK};
#[path = "verification170_fit.rs"]
mod fit;
use crate::custody::{Bound, Opened, bound, num, reference, save};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{
    fs::{self, File, OpenOptions, Permissions},
    os::{
        fd::AsRawFd,
        unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    },
    path::Path,
    time::{SystemTime, UNIX_EPOCH},
};

const RUNS: &str =
    "/home/sol/.jetstreamer-private/epoch170-private-current-verification-20261202-v1";
const UNIT: &str = "horizon-170-private-current-verification-20261202-v1.service";
const SLICE: &str = "horizonaudit.slice";
const SERIAL: &str = "/run/lock/horizon-epoch140-suffix-compiler.lock";
const RESERVATION: &str = "private_verification170";
const MEMORY: u64 = 2 << 30;
const CPU: u64 = 1_000_000;
const EVIDENCE: u64 = 16 << 20;
const FILE_MAX: u64 = 4 << 20;
const POSITIONS: u64 = LAST - FIRST + 1;

fn cgroup() -> String {
    format!("/{SLICE}/{UNIT}")
}

fn native() -> Result<String> {
    let cgroup = cgroup();
    ensure!(
        fs::read_to_string("/proc/self/cgroup")?.trim() == format!("0::{cgroup}")
            && std::env::var("RUST_MIN_STACK")?.parse::<u64>()? == THREAD_STACK
            && fs::read_link("/proc/self/ns/net")? != fs::read_link("/proc/1/ns/net")?
            && fs::read_link("/proc/self/ns/mnt")? != fs::read_link("/proc/1/ns/mnt")?,
        "different private verification cgroup, stack, or namespaces"
    );
    let path = Path::new("/sys/fs/cgroup").join(cgroup.trim_start_matches('/'));
    for (file, expected) in [
        ("cpu.max", "100000 100000".to_owned()),
        ("memory.max", MEMORY.to_string()),
        ("memory.swap.max", "0".to_owned()),
        ("pids.max", "96".to_owned()),
    ] {
        ensure!(
            fs::read_to_string(path.join(file))?.trim() == expected,
            "wrong {file}"
        );
    }
    let mut limits = std::mem::MaybeUninit::<libc::rlimit>::uninit();
    ensure!(
        unsafe { libc::getrlimit(libc::RLIMIT_FSIZE, limits.as_mut_ptr()) } == 0,
        "could not read the evidence file size limit"
    );
    let limits = unsafe { limits.assume_init() };
    ensure!(
        limits.rlim_cur == FILE_MAX && limits.rlim_max == FILE_MAX,
        "wrong evidence file size limit"
    );
    let iid = std::env::var("INVOCATION_ID")?;
    ensure!(
        iid.len() == 32
            && iid.bytes().all(|c| c.is_ascii_hexdigit())
            && fs::read_to_string(path.join("cgroup.procs"))?
                .lines()
                .any(|p| p.parse::<u32>().ok() == Some(std::process::id())),
        "missing native verifier invocation or PID"
    );
    Ok(iid)
}

fn sealed_directory(path: &Path) -> Result<()> {
    let m = path.symlink_metadata()?;
    ensure!(
        path.canonicalize()? == path
            && m.is_dir()
            && m.uid() == 0
            && m.gid() == 0
            && m.mode() & 0o777 == 0o700,
        "different private verification directory {}",
        path.display()
    );
    Ok(())
}

fn control(dir: &Path, admission: &Bound, plan: &Value) -> Result<Bound> {
    let doc = admission.json()?;
    let quote = reference(&doc, "whole_roster")?;
    let scope = reference(&doc, "scope")?;
    let until = num(&doc, "valid_until")?;
    let issued = num(&doc, "issued_at")?;
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let exact = json!({
        "unit":UNIT,"phase":"booked","memory_bytes":MEMORY,
        "cpu_micros":CPU,"evidence_bytes":EVIDENCE,"archive_growth_bytes":0,
        "resource_credit_bytes":0,"scope":scope,"deployment":doc["deployment"],"output":dir,
    });
    let roster = quote.json()?;
    let executable = bound(&std::env::current_exe()?)?;
    ensure!(
        issued <= now
            && now <= until
            && until - issued <= 180
            && doc["schema"] == fit::ADMISSION
            && doc["unit"] == UNIT
            && doc["output"] == json!(dir)
            && doc["canonical_writes"] == false
            && doc["publication_authorized"] == false
            && doc["deployment"] == json!(executable)
            && scope.json()? == *plan
            && roster[RESERVATION] == exact,
        "missing, mismatched, or expired native epoch 170 verification booking"
    );
    fit::validate(&roster, &doc["quote"], &exact, fit::available_home(dir)?)?;
    fit::compiler(&doc["quote"])?;
    Ok(scope)
}

fn read_only_view(view: &Path, original: &Opened) -> Result<Opened> {
    let read = Opened::open(view)?;
    let mountinfo = fs::read_to_string("/proc/self/mountinfo")?;
    let path = view.to_str().context("archive projection path")?;
    ensure!(
        read.start == original.start
            && mountinfo.lines().any(|line| {
                let mut fields = line.split_ascii_whitespace().skip(4);
                fields.next() == Some(path)
                    && fields
                        .next()
                        .is_some_and(|opts| opts.split(',').any(|p| p == "ro"))
            }),
        "canonical private view is not the exact read-only bind mount"
    );
    Ok(read)
}

fn serial() -> Result<File> {
    let lock = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(SERIAL)?;
    let m = lock.metadata()?;
    let on_disk = fs::symlink_metadata(SERIAL)?;
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.gid() == 0
            && m.nlink() == 1
            && m.mode() & 0o777 == 0o600
            && m.dev() == on_disk.dev()
            && m.ino() == on_disk.ino()
            && unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "different or occupied native verification lock"
    );
    Ok(lock)
}

fn exact_record(full: &str, prefix: &str) -> Result<String> {
    let mut lines = full
        .lines()
        .map(str::trim)
        .filter_map(|line| line.strip_prefix(prefix));
    let value = lines
        .next()
        .context("missing full verification record")?
        .to_owned();
    ensure!(
        lines.next().is_none(),
        "duplicate full verification record {prefix}"
    );
    Ok(value)
}

fn validate(
    full: &str,
    plugin: &Value,
    argv: &[String],
    pipeline: &Path,
    view: &Path,
) -> Result<()> {
    let report = &plugin["report"];
    let invocation: Vec<_> = std::iter::once(pipeline.display().to_string())
        .chain(argv.iter().cloned())
        .collect();
    let blocks = num(report, "blocks")?;
    let skipped = num(report, "skipped")?;
    let orphan = num(report, "orphan_updates")?
        .checked_add(num(report, "epoch_updates")?)
        .context("orphan counter overflow")?;
    ensure!(
        plugin["schema"] == "jetstreamer-horizon-plugin-playback-v1"
            && plugin["source"] == json!(view)
            && plugin["invocation"] == json!(invocation)
            && plugin["full_epoch_verified"] == true
            && plugin["expected_first_slot"] == FIRST
            && plugin["expected_last_slot"] == LAST
            && report["epoch"] == 170
            && report["worker_count"] == 1
            && report["first_slot"] == FIRST
            && report["last_slot"] == LAST
            && report["slots"] == POSITIONS
            && blocks > 0
            && blocks.checked_add(skipped) == Some(POSITIONS)
            && report["stream_digest"].as_array().is_some_and(
                |v| v.len() == 32 && v.iter().all(|b| b.as_u64().is_some_and(|n| n <= 255))
            ),
        "incomplete or different native plugin coverage"
    );
    for (label, expected) in [
        ("slots (blk+skipped)", POSITIONS),
        ("slot frames visited", POSITIONS),
        ("blocks", blocks),
        ("skipped slots", skipped),
        ("transactions", num(report, "transactions")?),
        ("entries", num(report, "entries")?),
        ("tx account updates", num(report, "transaction_updates")?),
        ("orphan updates", orphan),
    ] {
        ensure!(
            crate::scan::count(full, label)? == expected,
            "full verifier and plugin disagree on {label}"
        );
    }
    let recomputed = exact_record(full, "PoH recompute: ")?;
    let (ok, mismatch) = recomputed.split_once(" OK, ").context("PoH result")?;
    ensure!(
        ok.replace(',', "").parse::<u64>()? == blocks
            && mismatch == "0 mismatched"
            && exact_record(full, "archive provenance V5: structurally valid; sha256=")?
                .split_whitespace()
                .next()
                == Some(PROVENANCE)
            && exact_record(full, "chain anchor:")?.trim()
                == format!("slot={} blockhash={PARENT}", FIRST - 1)
            && exact_record(full, "CANONICAL TERMINAL OK: ")?
                .starts_with(&format!("expected slot={LAST} blockhash={TERMINAL},")),
        "missing exact V5, full PoH or canonical boundary proof"
    );
    exact_record(full, "RESULT: OK:")?;
    Ok(())
}

pub fn run(admission: Bound) -> Result<Value> {
    let iid = native()?;
    let dir = admission
        .path
        .parent()
        .context("verification attempt directory")?;
    ensure!(
        admission.path == dir.join("ADMISSION.json") && dir.parent() == Some(Path::new(RUNS)),
        "different private verification attempt directory"
    );
    sealed_directory(Path::new(RUNS))?;
    sealed_directory(dir)?;
    let scope = super::inspect_scope()?;
    let plan = control(dir, &admission, &scope)?;
    let original = super::archive()?;
    let view = dir.join("view");
    sealed_directory(&view)?;
    let projected = view.join("epoch-170.jet");
    let mut archive = read_only_view(&projected, &original)?;
    let _serial = serial()?;
    let start = save(
        &dir.join("STARTED.json"),
        &json!({
            "admission":admission,"scope":plan,"unit":UNIT,"invocation":iid,"pid":std::process::id(),
            "archive_stamp":archive.start,"exclusive_serial_lock":true,
        }),
    )?;
    ensure!(
        archive.hash()? == ARCHIVE_SHA && archive.start.len == LENGTH,
        "different archive digest or length"
    );
    let digest = save(
        &dir.join("HASHED.json"),
        &json!({
            "started":start,"invocation":iid,"bytes":LENGTH,"sha256":ARCHIVE_SHA,
        }),
    )?;
    let verifier = reference(&scope, "verifier")?;
    let full_args = vec![
        projected.display().to_string(),
        "--full".into(),
        "--threads".into(),
        "1".into(),
        "--anchor".into(),
        (FIRST - 1).to_string(),
        PARENT.into(),
        "--expected-terminal".into(),
        LAST.to_string(),
        TERMINAL.into(),
        "--expected-provenance-sha256".into(),
        PROVENANCE.into(),
    ];
    let full = crate::scan::job("full", &verifier, &full_args, dir)?;
    archive.unchanged()?;
    let pipeline = reference(&scope, "pipeline")?;
    let plugin = dir.join("plugin.json");
    ensure!(!plugin.try_exists()?, "plugin output already exists");
    let argv = vec![
        "170".into(),
        view.display().to_string(),
        "--verify-only".into(),
        "--threads".into(),
        "1".into(),
        "--verification-report".into(),
        plugin.display().to_string(),
    ];
    let playback = crate::scan::job("playback", &pipeline, &argv, dir)?;
    fs::set_permissions(&plugin, Permissions::from_mode(0o400))?;
    File::open(&plugin)?.sync_all()?;
    let plugin = bound(&plugin)?;
    let full_text = fs::read_to_string(reference(&full, "stdout")?.path)?;
    let report = plugin.json()?;
    validate(&full_text, &report, &argv, &pipeline.path, &view)?;
    archive.unchanged()?;
    read_only_view(&projected, &original)?;
    original.unchanged()?;
    let closing = super::inspect_scope()?;
    ensure!(
        closing["assembly"] == scope["assembly"]
            && closing["archive_stamp"] == scope["archive_stamp"],
        "assembly identity changed during verification"
    );
    Ok(json!(save(
        &dir.join("SCAN.json"),
        &json!({
            "schema":"horizon-170-private-v5-local-scan-v1","epoch":170,"invocation":iid,
            "admission":admission,"scope":plan,"started":start,"digest":digest,
            "full":full,"playback":playback,"plugin":plugin,"counters":report["report"],
            "opening_reader_branch":scope["reader_branch"],"closing_reader_branch":closing["reader_branch"],
            "archive_stamp":original.start,"archive_sha256":ARCHIVE_SHA,"exact_slot_positions":POSITIONS,
            "publication_authorized":false,"canonical_writes":false,
        })
    )?))
}

pub fn review(scan: Bound) -> Result<Value> {
    let dir = scan.path.parent().context("closed verification attempt")?;
    ensure!(
        scan.path == dir.join("SCAN.json") && dir.parent() == Some(Path::new(RUNS)),
        "different private verification result directory"
    );
    sealed_directory(Path::new(RUNS))?;
    sealed_directory(dir)?;
    let completed = scan.json()?;
    let iid = crate::custody::string(&completed, "invocation")?;
    let before = crate::scan::terminal(UNIT, iid)?;
    let drained = Path::new("/sys/fs/cgroup").join(cgroup().trim_start_matches('/'));
    ensure!(
        !drained.try_exists()?,
        "private verification cgroup still exists"
    );
    let admission = reference(&completed, "admission")?;
    let started = reference(&completed, "started")?;
    let digest = reference(&completed, "digest")?;
    let plugin = reference(&completed, "plugin")?;
    let scope = reference(&completed, "scope")?;
    let accepted = admission.json()?;
    let entered = started.json()?;
    let hashed = digest.json()?;
    let plan = scope.json()?;
    let expected = super::inspect_scope()?;
    ensure!(
        completed["schema"] == "horizon-170-private-v5-local-scan-v1"
            && completed["epoch"] == 170
            && completed["archive_stamp"] == plan["archive_stamp"]
            && plan["archive_stamp"] == expected["archive_stamp"]
            && plan["assembly"] == expected["assembly"]
            && completed["archive_sha256"] == ARCHIVE_SHA
            && completed["exact_slot_positions"] == POSITIONS
            && completed["publication_authorized"] == false
            && completed["canonical_writes"] == false
            && accepted["schema"] == fit::ADMISSION
            && accepted["unit"] == UNIT
            && accepted["scope"] == json!(scope)
            && accepted["output"] == json!(dir)
            && accepted["publication_authorized"] == false
            && accepted["canonical_writes"] == false
            && entered["unit"] == UNIT
            && entered["scope"] == json!(scope)
            && entered["admission"] == json!(admission)
            && entered["invocation"] == iid
            && entered["archive_stamp"] == completed["archive_stamp"]
            && entered["exclusive_serial_lock"] == true
            && hashed["started"] == json!(started)
            && hashed["invocation"] == iid
            && hashed["bytes"] == LENGTH
            && hashed["sha256"] == ARCHIVE_SHA,
        "different verification receipt chain"
    );
    let full = &completed["full"];
    let playback = &completed["playback"];
    let stdout = reference(full, "stdout")?;
    let out = plugin.json()?;
    ensure!(
        full["program"] == expected["verifier"]
            && playback["program"] == expected["pipeline"]
            && full["exit"] == 0
            && playback["exit"] == 0
            && completed["counters"] == out["report"],
        "different native verification outputs"
    );
    stdout.binary()?;
    let argv = serde_json::from_value::<Vec<String>>(playback["argv"].clone())?;
    validate(
        &fs::read_to_string(&stdout.path)?,
        &out,
        &argv,
        &reference(&expected, "pipeline")?.path,
        &dir.join("view"),
    )?;
    ensure!(
        crate::scan::terminal(UNIT, iid)? == before && !drained.try_exists()?,
        "private verification terminal changed during review"
    );
    Ok(json!({
        "schema":"horizon-170-private-v5-local-verification-closed-v1","epoch":170,
        "scan":scan,"native_terminal":before,"cgroup_drained":true,
        "archive_sha256":ARCHIVE_SHA,"full_verification_completed":true,
        "reader_branch":expected["reader_branch"],"publication_authorized":false,
        "canonical_writes":false,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn requires_agreement_and_every_poh_block() {
        let binary = Path::new("/private/horizon_pipeline");
        let view = Path::new("/private/view");
        let args = vec!["170".to_owned(), view.display().to_string()];
        let mut plugin = json!({
            "schema":"jetstreamer-horizon-plugin-playback-v1","source":view,
            "invocation":[binary,"170",view],"full_epoch_verified":true,
            "expected_first_slot":FIRST,"expected_last_slot":LAST,
            "report":{"epoch":170,"worker_count":1,"first_slot":FIRST,"last_slot":LAST,
               "slots":POSITIONS,"blocks":400000,"skipped":32000,"transactions":30,
               "entries":60,"transaction_updates":90,"orphan_updates":9,"epoch_updates":3,
               "stream_digest":vec![1;32]},
        });
        let full = format!(
            "archive provenance V5: structurally valid; sha256={PROVENANCE} (structural)\n\
             slots (blk+skipped): 432,000\nslot frames visited: 432,000\nblocks: 400,000\n\
             skipped slots: 32,000\ntransactions: 30\nentries: 60\n\
             tx account updates: 90\norphan updates: 12\n\
             PoH recompute: 400,000 OK, 0 mismatched\nchain anchor: slot={} blockhash={PARENT}\n\
             RESULT: OK: verified\nCANONICAL TERMINAL OK: expected slot={LAST} blockhash={TERMINAL}, exact\n",
            FIRST - 1
        );
        validate(&full, &plugin, &args, binary, view).unwrap();
        assert!(
            validate(
                &full.replace("0 mismatched", "0 mismatched, 1 unverifiable"),
                &plugin,
                &args,
                binary,
                view
            )
            .is_err()
        );
        assert!(
            validate(
                &full.replace(PROVENANCE, ARCHIVE_SHA),
                &plugin,
                &args,
                binary,
                view
            )
            .is_err()
        );
        assert!(
            validate(
                &full.replace(TERMINAL, PARENT),
                &plugin,
                &args,
                binary,
                view
            )
            .is_err()
        );
        plugin["report"]["epoch_updates"] = json!(5);
        assert!(validate(&full, &plugin, &args, binary, view).is_err());
        plugin["report"]["epoch_updates"] = json!(3);
        plugin["full_epoch_verified"] = json!(false);
        assert!(validate(&full, &plugin, &args, binary, view).is_err());
    }
}
