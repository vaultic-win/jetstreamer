//! Bind the restored Bank and every qualified mount to the successor owner.
use super::*;

#[cfg(not(epoch166_following_checkpoint))]
const FIRST_BANK: u64 = 72_004_310;
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const FIRST_BANK: u64 = 72_010_490;
#[cfg(epoch166_after_72016542)]
const FIRST_BANK: u64 = 72_016_542;
#[cfg(not(epoch166_following_checkpoint))]
const SNAPSHOT: &str = "snapshot-72004310-CSJ8EtuiTMeYbVcQDxvAcwo9Ni3w2i8jfj5x6nyUbW65.tar.zst";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const SNAPSHOT: &str = "snapshot-72010490-37rXMaXQX4yCKSPma35kNZouGMkum7p5wXLqBhFZJYF7.tar.zst";
#[cfg(epoch166_after_72016542)]
const SNAPSHOT: &str = "snapshot-72016542-5w6dSf2pE7857uDnC6S2j4itqeEnStzYCAAtZyXP3UvX.tar.zst";
#[cfg(not(epoch166_following_checkpoint))]
const GENERATION: &str = "1634787353829241";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const GENERATION: &str = "1634787355557210";
#[cfg(epoch166_after_72016542)]
const GENERATION: &str = "1634787354605354";

#[cfg(not(epoch166_after_72016542))]
const STAGING_DATE: &str = "20261202";
#[cfg(epoch166_after_72016542)]
const STAGING_DATE: &str = "20261203";

pub(super) fn generation(mut evidence: Value, guard: &Value) -> Result<Value> {
    let pin = reference(
        &runtime().join("ADMISSION_INPUTS.json"),
        env!("HORIZON166_NEXT_ADMISSION_INPUTS_SHA256"),
    );
    let prepared = bound(&pin)?;
    let namespace = bound(&prepared["namespace"])?;
    let bootstrap = bound(&prepared["bootstrap"])?;
    let snapshot = Path::new(LANE)
        .join(format!("bootstrap-from-{FIRST_BANK}-{STAGING_DATE}-v1"))
        .join(SNAPSHOT);
    ensure!(
        prepared["schema"] == "horizon-166-successor-admission-inputs-v1"
            && prepared["root"] == evidence["successor_root"]
            && prepared["inputs"] == evidence["input_seal"]
            && prepared["guard"] == evidence["guard_qualification"]
            && prepared["append_log"] == evidence["append_log"]
            && prepared["unit"] == evidence["unit_file"]
            && prepared["replay_launch_authorized"] == false
            && namespace["root"] == prepared["root"]
            && namespace["guard"] == prepared["guard"]
            && namespace["bootstrap"] == prepared["bootstrap"]
            && namespace["unit"] == prepared["unit"]
            && namespace["replay_started"] == false
            && guard["schema"] == "horizon-166-successor-guard-qualification-v1"
            && guard["root"] == prepared["root"]
            && guard["inputs"] == prepared["inputs"]
            && guard["production_started"] == false
            && guard["cases"]["exact"]["result"]["validated"] == true
            && guard["cases"]["exact"]["result"]["unit"] == UNIT,
        "different prepared successor admission scope"
    );
    let booking = bound(&bootstrap["booking"])?;
    ensure!(
        bootstrap["schema"] == "horizon-166-generation-bootstrap-restored-v1"
            && bootstrap["epoch"] == 166
            && bootstrap["slot"] == FIRST_BANK
            && bootstrap["path"] == json!(snapshot)
            && bootstrap["replay_admitted"] == false
            && booking["source"] == namespace["source"]
            && booking["archive"]["generation"] == GENERATION
            && booking["target"] == bootstrap["path"]
            && token(text(&bootstrap, "invocation")?)
            && token(text(&namespace["read_only_mounts"], "invocation")?),
        "different restored successor generation"
    );
    #[cfg(epoch166_following_checkpoint)]
    check_verified_input(&booking, &bound(&prepared["root"])?)?;
    let meta = snapshot.symlink_metadata()?;
    ensure!(
        snapshot.canonicalize()? == snapshot
            && meta.is_file()
            && meta.nlink() == 1
            && meta.mode() & 0o7777 == 0o600
            && meta.uid() == 1001
            && meta.gid() == 1003
            && snapshot_identity(&meta, &bootstrap["snapshot"]),
        "restored successor snapshot changed"
    );
    evidence["successor_admission_inputs"] = pin;
    evidence["namespace"] = prepared["namespace"].clone();
    Ok(evidence)
}

fn snapshot_identity(meta: &fs::Metadata, snapshot: &Value) -> bool {
    let mtime_ns = i128::from(meta.mtime()) * 1_000_000_000 + i128::from(meta.mtime_nsec());
    snapshot["device"] == meta.dev()
        && snapshot["inode"] == meta.ino()
        && snapshot["size"] == meta.len()
        && snapshot["uid"] == meta.uid()
        && snapshot["mtime_ns"].as_i64().map(i128::from) == Some(mtime_ns)
}

pub(super) fn check_predecessor(fleet: &Value) -> Result<()> {
    #[cfg(not(epoch166_following_checkpoint))]
    let old = &fleet["current_private166_write_capture"];
    #[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
    let old = &fleet["current_private166_from_72004310"];
    #[cfg(epoch166_after_72016542)]
    let old = &fleet["current_private166_from_72010490"];
    let prepared = bound(&reference(
        &runtime().join("ADMISSION_INPUTS.json"),
        env!("HORIZON166_NEXT_ADMISSION_INPUTS_SHA256"),
    ))?;
    let root = bound(&prepared["root"])?;
    let terminal = bound(&root["predecessor_terminal"])?;
    #[cfg(not(epoch166_following_checkpoint))]
    let (iid, exit) = (&terminal["invocation"], &terminal["terminal"]);
    #[cfg(epoch166_following_checkpoint)]
    let (iid, exit) = (
        &terminal["owner"]["actor"]["invocation_id"],
        &terminal["owner"]["terminal"],
    );
    ensure!(
        fleet["all_active_status_reports_authenticated_readback"] == true
            && old["phase"] == "drained"
            && old["actor"]["invocation_id"] == *iid
            && old["terminal"] == *exit
            && old["terminal"]["result"] == "7ad2d189f7e94e70a38c781354912448"
            && old["terminal"]["status"] == "0",
        "the exact preceding epoch 166 producer has not drained"
    );
    Ok(())
}

#[cfg(epoch166_following_checkpoint)]
fn check_verified_input(booking: &Value, root: &Value) -> Result<()> {
    let source = bound(&booking["source"])?;
    let verified = bound(&source["accepted_predecessor"])?;
    #[cfg(not(epoch166_after_72016542))]
    let (previous_first, end) = (72_004_311_u64, 72_016_542_u64);
    #[cfg(epoch166_after_72016542)]
    let (previous_first, end) = (72_010_491_u64, 72_022_913_u64);
    ensure!(
        source["schema"] == "anza-166-following-input-bound-v1"
            && source["epoch"] == 166
            && source["first_slot"] == FIRST_BANK + 1
            && source["last_slot"] == end
            && source["predecessor_closed_and_verified"] == true
            && source["producer_terminal"] == root["predecessor_terminal"]
            && source["bootstrap_object"] == booking["archive"]
            && verified["producer_terminal"] == root["predecessor_terminal"]
            && verified["first_slot"] == previous_first
            && verified["last_slot"] == FIRST_BANK
            && verified["slots"] == FIRST_BANK - previous_first + 1
            && verified["mismatches"] == 0
            && verified["publication_authorized"] == false,
        "following epoch 166 input lacks exact verified predecessor custody"
    );
    Ok(())
}

pub(super) fn verify_mounts(evidence: &Value, process_root: &Path, mountinfo: &str) -> Result<()> {
    let namespace = bound(&evidence["namespace"])?;
    let mounts = namespace["read_only_mounts"]["mounts"]
        .as_object()
        .context("missing qualified successor mount names")?;
    let snapshot = Path::new(ALIAS).join(SNAPSHOT);
    ensure!(
        mounts.len() == 8 && mounts.contains_key(snapshot.to_str().context("snapshot path")?),
        "different successor mount count"
    );
    for (target, expected) in mounts {
        let target = Path::new(target);
        let relative = target.strip_prefix("/")?;
        let meta = process_root.join(relative).metadata()?;
        let found = json!([
            meta.dev(),
            meta.ino(),
            meta.len(),
            meta.uid(),
            meta.gid(),
            meta.mode() & libc::S_IFMT
        ]);
        ensure!(
            *expected == found
                && mountinfo.lines().any(|line| {
                    let mut fields = line.split_whitespace();
                    fields.nth(4) == target.to_str()
                        && fields
                            .next()
                            .is_some_and(|opts| opts.split(',').any(|v| v == "ro"))
                }),
            "held successor mount differs from preflight: {}",
            target.display()
        );
    }
    let prepared = bound(&evidence["successor_admission_inputs"])?;
    let bootstrap = bound(&prepared["bootstrap"])?;
    let held = process_root.join(snapshot.strip_prefix("/")?).metadata()?;
    ensure!(
        snapshot_identity(&held, &bootstrap["snapshot"]),
        "held successor snapshot was modified after preflight"
    );
    Ok(())
}
