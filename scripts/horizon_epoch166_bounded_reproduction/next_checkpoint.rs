//! Bind the restored Bank and every qualified mount to the successor owner.
use super::*;

#[cfg(not(epoch166_following_checkpoint))]
const FIRST_BANK: u64 = 72_004_310;
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const FIRST_BANK: u64 = 72_010_490;
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const FIRST_BANK: u64 = 72_016_542;
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const FIRST_BANK: u64 = 72_022_913;
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const FIRST_BANK: u64 = 72_029_823;
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const FIRST_BANK: u64 = 72_036_831;
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const FIRST_BANK: u64 = 72_043_593;
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const FIRST_BANK: u64 = 72_050_466;
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const FIRST_BANK: u64 = 72_057_246;
#[cfg(epoch166_after_72064215)]
const FIRST_BANK: u64 = 72_064_215;
#[cfg(not(epoch166_following_checkpoint))]
const SNAPSHOT: &str = "snapshot-72004310-CSJ8EtuiTMeYbVcQDxvAcwo9Ni3w2i8jfj5x6nyUbW65.tar.zst";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const SNAPSHOT: &str = "snapshot-72010490-37rXMaXQX4yCKSPma35kNZouGMkum7p5wXLqBhFZJYF7.tar.zst";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const SNAPSHOT: &str = "snapshot-72016542-5w6dSf2pE7857uDnC6S2j4itqeEnStzYCAAtZyXP3UvX.tar.zst";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const SNAPSHOT: &str = "snapshot-72022913-94DFE8QKBWEYBkbXBRZ3NsJ2Gsoxjbn4TnpyDDAtR3BZ.tar.zst";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const SNAPSHOT: &str = "snapshot-72029823-2TPSu5vDiBzr6q5XC7edJiEpdkNKBN8jznDnLYQ91KHd.tar.zst";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const SNAPSHOT: &str = "snapshot-72036831-eFydCdHVDf8NZtfpndqjXri48jJfMzc3dpVw85YzTpa.tar.zst";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const SNAPSHOT: &str = "snapshot-72043593-sjRcCrWRSpjnP6Q2PBaxt8UvJkBfFWV4VZPEvtgEu2V.tar.zst";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const SNAPSHOT: &str = "snapshot-72050466-98YtnJmBsY51zZ4ii3UzvqztR88fdiEMJ15jY9kXCZtb.tar.zst";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const SNAPSHOT: &str = "snapshot-72057246-4WRzdr2iFbcrcp3STC3UmCGYRjYPXRFxjWie6Ygax1oQ.tar.zst";
#[cfg(epoch166_after_72064215)]
const SNAPSHOT: &str = "snapshot-72064215-7JszP3xMXvkVoEYCdUVB1ddbr8WzECn16QRhcWTsYcyk.tar.zst";
#[cfg(not(epoch166_following_checkpoint))]
const GENERATION: &str = "1634787353829241";
#[cfg(all(epoch166_following_checkpoint, not(epoch166_after_72016542)))]
const GENERATION: &str = "1634787355557210";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
const GENERATION: &str = "1634787354605354";
#[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
const GENERATION: &str = "1634787349362862";
#[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
const GENERATION: &str = "1634787349444870";
#[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
const GENERATION: &str = "1634787354460601";
#[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
const GENERATION: &str = "1634787353234207";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const GENERATION: &str = "1634787354231372";
#[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
const GENERATION: &str = "1634787364234561";
#[cfg(epoch166_after_72064215)]
const GENERATION: &str = "1634787397781223";

#[cfg(not(epoch166_after_72016542))]
const STAGING_DATE: &str = "20261202";
#[cfg(all(epoch166_after_72016542, not(epoch166_after_72057246)))]
const STAGING_DATE: &str = "20261203";
#[cfg(epoch166_after_72057246)]
const STAGING_DATE: &str = "20261204";

#[cfg(any(not(epoch166_after_72050466), epoch166_after_72057246))]
const ADMISSION_INPUTS: &str = "ADMISSION_INPUTS.json";
#[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
const ADMISSION_INPUTS: &str = "ADMISSION_INPUTS_236G.json";

pub(super) fn generation(mut evidence: Value, guard: &Value) -> Result<Value> {
    let pin = reference(
        &runtime().join(ADMISSION_INPUTS),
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
    #[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
    {
        let reprice = bound(&prepared["physical_cap_evidence"])?;
        let template = bound(&guard["cases"]["exact"]["plan"])?;
        ensure!(
            prepared["physical_cap_evidence"] == guard["physical_cap_evidence"]
                && reprice["schema"] == "horizon-epoch166-physical-cap-reprice-preview-v1"
                && reprice["terminal"] == evidence["retry11_terminal"]
                && reprice["proposed_worker_cap_bytes"] == CAP
                && num(&reprice, "peak_sample_bytes")?
                    .checked_add(num(&reprice, "margin_above_previous_peak")?) == Some(CAP)
                && reprice["resource_credit_bytes"] == 0
                && reprice["replay_authorized"] == false
                && template["maximum_root_physical_bytes"] == CAP,
            "different epoch 166 physical-cap evidence or guard template"
        );
    }
    #[cfg(epoch166_after_72057246)]
    {
        let template = bound(&guard["cases"]["exact"]["plan"])?;
        ensure!(
            template["maximum_root_physical_bytes"] == CAP
                && template["unit"] == UNIT
                && template["receipt_directory"] == json!(runtime().join("guard-receipts")),
            "different epoch 166 successor guard budget or scope"
        );
    }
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
    #[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
    let old = &fleet["current_private166_from_72010490"];
    #[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
    let old = &fleet["current_private166_from_72016542"];
    #[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
    let old = &fleet["current_private166_from_72022913"];
    #[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
    let old = &fleet["current_private166_from_72029823"];
    #[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
    let old = &fleet["current_private166_from_72036831"];
    #[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
    let old = &fleet["current_private166_from_72043593"];
    #[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
    let old = &fleet["current_private166_from_72050466"];
    #[cfg(epoch166_after_72064215)]
    let old = &fleet["current_private166_from_72057246"];
    let prepared = bound(&reference(
        &runtime().join(ADMISSION_INPUTS),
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
    check_verified_scope(booking, root, &source, &verified)
}

#[cfg(epoch166_following_checkpoint)]
fn check_verified_scope(booking: &Value, root: &Value, source: &Value, verified: &Value) -> Result<()> {
    #[cfg(not(epoch166_after_72016542))]
    let (previous_first, end) = (72_004_311_u64, 72_016_542_u64);
    #[cfg(all(epoch166_after_72016542, not(epoch166_after_72022913)))]
    let (previous_first, end) = (72_010_491_u64, 72_022_913_u64);
    #[cfg(all(epoch166_after_72022913, not(epoch166_after_72029823)))]
    let (previous_first, end) = (72_016_543_u64, 72_029_823_u64);
    #[cfg(all(epoch166_after_72029823, not(epoch166_after_72036831)))]
    let (previous_first, end) = (72_022_914_u64, 72_036_831_u64);
    #[cfg(all(epoch166_after_72036831, not(epoch166_after_72043593)))]
    let (previous_first, end) = (72_029_824_u64, 72_043_593_u64);
    #[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
    let (previous_first, end) = (72_036_832_u64, 72_050_466_u64);
    #[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
    let (previous_first, end) = (72_043_594_u64, 72_057_246_u64);
    #[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
    let (previous_first, end) = (72_050_467_u64, 72_064_215_u64);
    #[cfg(epoch166_after_72064215)]
    let (previous_first, end) = (72_057_247_u64, 72_070_826_u64);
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

#[cfg(all(test, epoch166_after_72022913, not(epoch166_after_72029823)))]
mod tests {
    use super::*;

    #[test]
    fn exact_predecessor_and_new_window_are_both_required() {
        let terminal = json!({"path": "/fixture/terminal.json", "sha256": "terminal"});
        let archive = json!({"name": SNAPSHOT, "generation": GENERATION});
        let booking = json!({"archive": archive});
        let root = json!({"predecessor_terminal": terminal});
        let mut source = json!({
            "schema": "anza-166-following-input-bound-v1",
            "epoch": 166, "first_slot": 72_022_914, "last_slot": 72_029_823,
            "predecessor_closed_and_verified": true,
            "producer_terminal": terminal, "bootstrap_object": archive,
        });
        let mut verified = json!({
            "first_slot": 72_016_543, "last_slot": 72_022_913, "slots": 6_371,
            "producer_terminal": terminal, "mismatches": 0, "publication_authorized": false,
        });
        check_verified_scope(&booking, &root, &source, &verified).unwrap();
        verified["first_slot"] = json!(72_010_491);
        assert!(check_verified_scope(&booking, &root, &source, &verified).is_err());
        verified["first_slot"] = json!(72_016_543);
        source["last_slot"] = json!(72_022_913);
        assert!(check_verified_scope(&booking, &root, &source, &verified).is_err());
    }
}

#[cfg(all(test, epoch166_after_72029823, not(epoch166_after_72036831)))]
mod tests {
    use super::*;

    #[test]
    fn successor_preserves_exact_terminal_and_full_poh_custody() {
        let terminal = json!({"path": "/fixture/terminal.json", "sha256": "terminal"});
        let archive = json!({
            "name": "snapshot-72029823-2TPSu5vDiBzr6q5XC7edJiEpdkNKBN8jznDnLYQ91KHd.tar.zst",
            "generation": "1634787349444870",
        });
        assert_eq!(archive["name"], SNAPSHOT);
        assert_eq!(archive["generation"], GENERATION);
        let booking = json!({"archive": archive});
        let root = json!({"predecessor_terminal": terminal});
        let source = json!({
            "schema": "anza-166-following-input-bound-v1",
            "epoch": 166,
            "first_slot": 72_029_824,
            "last_slot": 72_036_831,
            "predecessor_closed_and_verified": true,
            "producer_terminal": terminal,
            "bootstrap_object": archive,
        });
        let verified = json!({
            "first_slot": 72_022_914,
            "last_slot": 72_029_823,
            "slots": 6_910,
            "producer_terminal": terminal,
            "mismatches": 0,
            "publication_authorized": false,
        });
        check_verified_scope(&booking, &root, &source, &verified).unwrap();
        for (key, value) in [
            ("first_slot", json!(72_022_913)),
            ("last_slot", json!(72_029_822)),
            ("slots", json!(6_909)),
            ("mismatches", json!(1)),
            ("publication_authorized", json!(true)),
            ("producer_terminal", json!({"path": "/fixture/foreign.json", "sha256": "foreign"})),
        ] {
            let mut wrong = verified.clone();
            wrong[key] = value;
            assert!(check_verified_scope(&booking, &root, &source, &wrong).is_err(), "{key}");
        }
        for (key, value) in [
            ("first_slot", json!(72_029_823)),
            ("last_slot", json!(72_036_830)),
            ("predecessor_closed_and_verified", json!(false)),
            ("bootstrap_object", json!({"name": SNAPSHOT, "generation": "other"})),
            ("producer_terminal", json!({"path": "/fixture/terminal.json", "sha256": "foreign"})),
        ] {
            let mut wrong = source.clone();
            wrong[key] = value;
            assert!(check_verified_scope(&booking, &root, &wrong, &verified).is_err(), "{key}");
        }
    }
}

#[cfg(all(test, epoch166_after_72036831))]
mod tests {
    use super::*;

    #[test]
    fn successor_preserves_exact_terminal_and_full_poh_custody() {
        let terminal = json!({"path": "/fixture/terminal.json", "sha256": "terminal"});
        #[cfg(not(epoch166_after_72043593))]
        let (snapshot, generation, previous_first, previous_last, end) = (
            "snapshot-72036831-eFydCdHVDf8NZtfpndqjXri48jJfMzc3dpVw85YzTpa.tar.zst",
            "1634787354460601", 72_029_824_u64, 72_036_831_u64, 72_043_593_u64,
        );
        #[cfg(all(epoch166_after_72043593, not(epoch166_after_72050466)))]
        let (snapshot, generation, previous_first, previous_last, end) = (
            "snapshot-72043593-sjRcCrWRSpjnP6Q2PBaxt8UvJkBfFWV4VZPEvtgEu2V.tar.zst",
            "1634787353234207", 72_036_832_u64, 72_043_593_u64, 72_050_466_u64,
        );
        #[cfg(all(epoch166_after_72050466, not(epoch166_after_72057246)))]
        let (snapshot, generation, previous_first, previous_last, end) = (
            "snapshot-72050466-98YtnJmBsY51zZ4ii3UzvqztR88fdiEMJ15jY9kXCZtb.tar.zst",
            "1634787354231372", 72_043_594_u64, 72_050_466_u64, 72_057_246_u64,
        );
        #[cfg(all(epoch166_after_72057246, not(epoch166_after_72064215)))]
        let (snapshot, generation, previous_first, previous_last, end) = (
            "snapshot-72057246-4WRzdr2iFbcrcp3STC3UmCGYRjYPXRFxjWie6Ygax1oQ.tar.zst",
            "1634787364234561", 72_050_467_u64, 72_057_246_u64, 72_064_215_u64,
        );
        #[cfg(epoch166_after_72064215)]
        let (snapshot, generation, previous_first, previous_last, end) = (
            "snapshot-72064215-7JszP3xMXvkVoEYCdUVB1ddbr8WzECn16QRhcWTsYcyk.tar.zst",
            "1634787397781223", 72_057_247_u64, 72_064_215_u64, 72_070_826_u64,
        );
        let slots = previous_last - previous_first + 1;
        let archive = json!({"name": snapshot, "generation": generation});
        assert_eq!(archive["name"], SNAPSHOT);
        assert_eq!(archive["generation"], GENERATION);
        let booking = json!({"archive": archive});
        let root = json!({"predecessor_terminal": terminal});
        let source = json!({
            "schema": "anza-166-following-input-bound-v1",
            "epoch": 166,
            "first_slot": previous_last + 1,
            "last_slot": end,
            "predecessor_closed_and_verified": true,
            "producer_terminal": terminal,
            "bootstrap_object": archive,
        });
        let verified = json!({
            "first_slot": previous_first,
            "last_slot": previous_last,
            "slots": slots,
            "producer_terminal": terminal,
            "mismatches": 0,
            "publication_authorized": false,
        });
        check_verified_scope(&booking, &root, &source, &verified).unwrap();
        for (key, value) in [
            ("first_slot", json!(previous_first - 1)),
            ("last_slot", json!(previous_last - 1)),
            ("slots", json!(slots - 1)),
            ("mismatches", json!(1)),
            ("publication_authorized", json!(true)),
            ("producer_terminal", json!({"path": "/fixture/foreign.json", "sha256": "foreign"})),
        ] {
            let mut wrong = verified.clone();
            wrong[key] = value;
            assert!(check_verified_scope(&booking, &root, &source, &wrong).is_err(), "{key}");
        }
        for (key, value) in [
            ("first_slot", json!(previous_last)),
            ("last_slot", json!(end - 1)),
            ("predecessor_closed_and_verified", json!(false)),
            ("bootstrap_object", json!({"name": SNAPSHOT, "generation": "other"})),
            ("producer_terminal", json!({"path": "/fixture/terminal.json", "sha256": "foreign"})),
        ] {
            let mut wrong = source.clone();
            wrong[key] = value;
            assert!(check_verified_scope(&booking, &root, &wrong, &verified).is_err(), "{key}");
        }
    }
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
