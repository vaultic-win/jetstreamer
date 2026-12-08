//! Reclaim the generated index of the closed 91,628,579 replay.
use super::{
    appendvec288::lock_issuer,
    appendvec292::failed::{StoppedReference, no_readers_with_schedule_evidence},
    snapshot288::lookup_receipt,
    *,
};
use std::ffi::CString;

mod aliases;

const STATE: &str = "/var/lib/jetstreamer/horizon212-91628579-duplicate-index-custody-review-v1";
const REVIEW_SHA: &str = "ad0d46ae357554c3a719801267f7ecd45a7613977b04429b0881c05f511f21ad";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91628579-v1";
const KEEPER: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91600651-v1";
const INDEX: &str = "output/compact-indexes/212";
const NAME: &str = "epoch-212-bafyreigcp4joykz3vbl4ducrqyz3r6dkpaoasray4dca44btxnh2thscdy-mainnet-cid-to-offset-and-size.index";
const BODY: &str = "27cfc6c27e96fff045146bc081cf3afa7910c01674a00c6164e4942ad54591f2";
const ALLOCATED: u64 = 7_737_004_032;
const PARENT_INODE: u64 = 99_164_349;
const GUARD: &str = "horizon-212-hourly-91628579-protective-v1.service";
const TIMER: &str = "horizon-212-hourly-91628579-protective-v1.timer";
const OBSERVER: &str =
    "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/epoch212_91628579_cadence.py";
const OBSERVER_SHA: &str = "6deb92e05f7f54f4e6bb29367304cc2461b948e1548c7c9464f80a2f9612bd08";

fn nanos(seconds: i64, remainder: i64) -> i128 {
    i128::from(seconds) * 1_000_000_000 + i128::from(remainder)
}

fn exact(meta: &Metadata, stamp: &Value) -> bool {
    meta.is_file()
        && meta.dev() == 66_305
        && meta.uid() == 1000
        && meta.gid() == 1000
        && meta.mode() & 0o7777 == 0o600
        && meta.nlink() == 1
        && meta.ino() == stamp["inode"]
        && meta.len() == stamp["bytes"]
        && meta.blocks().checked_mul(512) == stamp["allocated_bytes"].as_u64()
        && json!(nanos(meta.ctime(), meta.ctime_nsec())) == stamp["ctime_ns"]
        && json!(nanos(meta.mtime(), meta.mtime_nsec())) == stamp["mtime_ns"]
}

fn clean_exit(unit: &str, invocation: &str) -> Result<()> {
    terminal_unit(unit)?;
    let result = Command::new("/usr/bin/journalctl")
        .args([
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={invocation}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ])
        .output()?;
    ensure!(
        result.status.success(),
        "cannot read PID 1 terminal event for {unit}"
    );
    let event: Value = serde_json::from_slice(&result.stdout)?;
    ensure!(
        event["UNIT"] == unit
            && event["INVOCATION_ID"] == invocation
            && event["MESSAGE"] == format!("{unit}: Deactivated successfully."),
        "invalid PID 1 exit for {unit}"
    );
    Ok(())
}

fn closed_window(review: &Value, run: &Path, slot: u64) -> Result<(Value, Value)> {
    let claim = &review["outputs"][slot.to_string()];
    let terminal = value(&claim["terminal"])?;
    let verification = value(&claim["verification"])?;
    let launch = value(&claim["launch"])?;
    ensure!(
        terminal["epoch"] == 212
            && terminal["last_slot"] == slot
            && terminal["state"] == "checkpoint-verified"
            && terminal["unit"] == claim["producer"]
            && terminal["invocation_id"] == claim["producer_invocation"]
            && terminal["producer"]["Result"] == "success"
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && verification["terminal"] == claim["terminal"]
            && verification["producer_invocation"] == claim["producer_invocation"]
            && verification["verifier_invocation"] == claim["verifier_invocation"]
            && launch["owner"]["InvocationID"] == claim["verifier_invocation"]
            && verification["full_poh_verified"] == true
            && verification["verified"] == true,
        "epoch 212 replay or verification proof changed for {slot}"
    );
    for (unit, invocation) in [
        ("producer", "producer_invocation"),
        ("verifier", "verifier_invocation"),
    ] {
        clean_exit(
            claim[unit].as_str().context("closed 212 unit")?,
            claim[invocation]
                .as_str()
                .context("closed 212 invocation")?,
        )?;
    }
    for kind in ["archive", "manifest"] {
        let output = &terminal["private_output"][kind];
        let path = Path::new(output["path"].as_str().context("private output path")?);
        let expected = &output["identity"];
        let metadata = open_regular(path)?.metadata()?;
        ensure!(
            path.starts_with(run.join("output"))
                && output["path"] == verification[kind]["path"]
                && output["sha256"] == verification[kind]["sha256"]
                && metadata.ino() == expected["inode"]
                && metadata.dev() == expected["device"]
                && metadata.len() == expected["bytes"]
                && json!(nanos(metadata.ctime(), metadata.ctime_nsec())) == expected["ctime_ns"]
                && json!(nanos(metadata.mtime(), metadata.mtime_nsec())) == expected["mtime_ns"],
            "retained {slot} private {kind} changed"
        );
    }
    Ok((terminal, claim["verification"].clone()))
}

fn readers(root: &Path, target: &Path) -> Result<Value> {
    terminal_unit(TIMER)?;
    assert_no_nested_mount(target)?;
    let dropin = Path::new("/etc/systemd/system/foundation-publication-cadence-v222.service.d")
        .join(format!("{}-212-fit.conf", "z".repeat(232)));
    for (path, expected) in [
        (
            dropin.as_path(),
            "3dfab5ce36a7b94b4f8b48713b9581377b84e5658aa1071ce657904846f4b9ab",
        ),
        (Path::new(OBSERVER), OBSERVER_SHA),
        (
            Path::new(
                "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/diagnostic296_meter.py",
            ),
            "73d061f64d2d870373ffaa8ee461f414989176bb3a8c2ccb8edc7e62d981a229",
        ),
    ] {
        let mut file = open_regular(path)?;
        let metadata = file.metadata()?;
        ensure!(
            metadata.uid() == 0
                && metadata.mode() & 0o022 == 0
                && metadata.len() < JSON_LIMIT
                && digest(&mut file)? == expected
                && identity(&metadata) == identity(&path.symlink_metadata()?),
            "passive epoch 212 observer reference changed: {}",
            path.display()
        );
    }
    // The bound observer uses the root to register the closed attempt. Its
    // inactive-unit branch does not add the root to the active scratch set.
    let passive =
        json!({"origin":dropin,"chain":[OBSERVER],"targets":[target],"sha256":OBSERVER_SHA});
    let scheduled = no_readers_with_schedule_evidence(
        root,
        target,
        &[(
            GUARD,
            "576594959b704321bf5efd4100cf5040",
            StoppedReference::GuardPlan {
                recipe_sha256: "2b3e9788fb1c450a7fbc7381c76a476871b3051a500a7db1fd15f6216ba98039",
                path: "/var/lib/jetstreamer/horizon212-hourly-91628579-runtime-v1/guard-plan.json",
                plan_sha256: "1e4872db518f8dd9b15ba232ed635b641ab36e71fd4047657eeec830f42efd4c",
            },
        )],
        None,
        Some(&passive),
    )?;
    Ok(json!({"scheduled":scheduled,"inode_mount_scan_processes":
        aliases::check_inode_and_mount_aliases([99_164_351, PARENT_INODE], target)?}))
}

pub(super) fn run(apply: bool) -> Result<()> {
    let _issuer = lock_issuer()?;
    let _cycle = lock(CYCLE_LOCK)?;
    let _mutation = lock(LOCAL_LOCK)?;
    let state = Path::new(STATE);
    let root = Path::new(ROOT);
    let parent = root.join(INDEX);
    let target = parent.join(NAME);
    let keeper = Path::new(KEEPER).join(INDEX).join(NAME);
    let review_path = state.join("digest-and-live-reference-review.json");
    let review: Value = read_bound(&review_path, REVIEW_SHA, JSON_LIMIT)?;
    let old = &review["target"];
    let held = &review["keeper"];
    ensure!(
        old["path"] == json!(target)
            && old["inode"] == 99_164_351
            && held["path"] == json!(keeper)
            && held["inode"] == 43_699_489
            && old["sha256"] == BODY
            && held["sha256"] == BODY
            && old["bytes"] == 7_736_993_734_u64
            && held["bytes"] == old["bytes"]
            && old["allocated_bytes"] == ALLOCATED,
        "foreign duplicate index scope"
    );
    let (terminal, verification) = closed_window(&review, root, 91_628_579)?;
    closed_window(&review, Path::new(KEEPER), 91_600_651)?;
    let next: Value = read_bound(
        Path::new(
            "/var/lib/jetstreamer/horizon212-91635541-boundary-witness-source-v1/source.json",
        ),
        "926d4d18419b610773251716ab6305c417e59ee4973e6a6bd7f40c5d02ec1485",
        JSON_LIMIT,
    )?;
    ensure!(
        next["first_new_slot"] == 91_628_580
            && next["prior_full_poh"] == verification
            && next["prior_archive"] == terminal["private_output"]["archive"]
            && next["replay_admitted"] == false
            && next["publication_authorized"] == false,
        "prepared successor does not preserve its verified predecessor archive boundary"
    );
    let scope = json!({"review":{"path":review_path,"sha256":REVIEW_SHA},"target":target,"keeper":keeper,
        "target_inode":old["inode"],"keeper_inode":held["inode"],"sha256":BODY,
        "retained_output":terminal["private_output"]});
    let check_path = state.join("native-check.json");
    let intent_path = state.join("native-intent.json");
    let done_path = state.join("native-completion.json");
    let pending = lookup_receipt(&intent_path)?;
    let retained = open_regular(&keeper)?;
    ensure!(
        exact(&retained.metadata()?, held),
        "keeper identity changed"
    );
    if let Some((binding, done)) = lookup_receipt(&done_path)? {
        ensure!(
            pending.is_some()
                && done["scope"] == scope
                && target
                    .symlink_metadata()
                    .is_err_and(|err| err.kind() == io::ErrorKind::NotFound),
            "existing completion conflicts with disk"
        );
        println!("{}", serde_json::to_string(&binding)?);
        return Ok(());
    }
    let dir = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(&parent)?;
    ensure!(
        parent.canonicalize()? == parent && dir.metadata()?.ino() == PARENT_INODE,
        "generated index parent changed"
    );
    let before = available(&parent)?;
    let current = match target.symlink_metadata() {
        Ok(metadata) => {
            let mut file = open_regular(&target)?;
            ensure!(
                exact(&metadata, old)
                    && exact(&file.metadata()?, old)
                    && digest(&mut file)? == BODY
                    && exact(&file.metadata()?, old),
                "generated index changed while hashing"
            );
            Some(file)
        }
        Err(err) if apply && pending.is_some() && err.kind() == io::ErrorKind::NotFound => None,
        Err(err) => return Err(err).context("missing target without retirement intent"),
    };
    ensure!(
        digest(&mut &retained)? == BODY && exact(&retained.metadata()?, held),
        "independent keeper content changed"
    );
    let scanned = readers(root, &target)?;
    if !apply {
        ensure!(pending.is_none(), "retirement already started");
        let binding = write_json(
            &check_path,
            &json!({"scope":scope,"readers":scanned,
            "check_only":true,"verified_equal_bytes":true,"allocated_bytes":ALLOCATED,
            "retirement_performed":false}),
        )?;
        println!("{}", serde_json::to_string(&binding)?);
        return Ok(());
    }
    ensure!(
        fs::read_to_string("/proc/self/cgroup")?.trim()
            == "0::/system.slice/qa-foundation-212-91628579-index-apply-v1.service",
        "retirement requires the admitted apply cgroup"
    );
    let (check, checked) = lookup_receipt(&check_path)?.context("missing native check receipt")?;
    ensure!(
        checked["scope"] == scope
            && checked["verified_equal_bytes"] == true
            && checked["check_only"] == true,
        "native check conflicts with apply scope"
    );
    let evidence = json!({"scope":scope,"check":check,"allocated_bytes":ALLOCATED});
    let intent = match pending {
        Some((binding, previous)) => {
            ensure!(previous == evidence, "different retirement intent");
            binding
        }
        None => write_json(&intent_path, &evidence)?,
    };
    if let Some(file) = current {
        ensure!(
            identity(&dir.metadata()?) == identity(&parent.symlink_metadata()?)
                && exact(&file.metadata()?, old)
                && exact(&target.symlink_metadata()?, old)
                && exact(&keeper.symlink_metadata()?, held),
            "retirement endpoints changed"
        );
        let name = CString::new(NAME)?;
        if unsafe { libc::unlinkat(dir.as_raw_fd(), name.as_ptr(), 0) } != 0 {
            return Err(io::Error::last_os_error())
                .context("unlink exact epoch 212 generated index");
        }
        ensure!(
            file.metadata()?.nlink() == 0,
            "retired index inode still linked"
        );
    }
    dir.sync_all()?;
    ensure!(
        exact(&keeper.symlink_metadata()?, held)
            && target
                .symlink_metadata()
                .is_err_and(|err| err.kind() == io::ErrorKind::NotFound),
        "retirement outcome differs from the exact scope"
    );
    let binding = write_json(
        &done_path,
        &json!({"scope":scope,"intent":intent,"readers":scanned,
        "allocated_bytes_removed":ALLOCATED,"free_before_bytes":before,"free_after_bytes":available(&parent)?,
        "retirement_performed":true,"remote_mutations":false,"requires_fresh_fit":true}),
    )?;
    println!("{}", serde_json::to_string(&binding)?);
    Ok(())
}
