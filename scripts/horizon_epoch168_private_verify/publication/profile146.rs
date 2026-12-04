//! Bind the independently funded epoch 146 uploader to its exact retained archive.
use super::*;
use std::os::unix::fs::OpenOptionsExt;

pub(super) const EPOCH: u64 = 146;
pub(super) const ALLOCATION: &str = "publication146_allocation";
pub(super) const STATE: &str = "epoch146-exact-publication-20261202-v1";
#[cfg(not(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
)))]
pub(super) const TOOLS: &str = "admission-tools-v6";
#[cfg(publication_epoch146_relink_v7)]
pub(super) const TOOLS: &str = "admission-tools-v7";
#[cfg(publication_epoch146_relink_v8)]
pub(super) const TOOLS: &str = "admission-tools-v8";
#[cfg(publication_epoch146_relink_v9)]
pub(super) const TOOLS: &str = "admission-tools-v9";
#[cfg(publication_epoch146_relink_v10)]
pub(super) const TOOLS: &str = "admission-tools-v10";
#[cfg(publication_epoch146_relink_v11)]
pub(super) const TOOLS: &str = "admission-tools-v11";
#[cfg(publication_epoch146_relink_v12)]
pub(super) const TOOLS: &str = "admission-tools-v12";
#[cfg(publication_epoch146_relink_v13)]
pub(super) const TOOLS: &str = "admission-tools-v13";
#[cfg(publication_epoch146_relink_v14)]
pub(super) const TOOLS: &str = "admission-tools-v14";
#[cfg(publication_epoch146_relink_v15)]
pub(super) const TOOLS: &str = "admission-tools-v15";
#[cfg(publication_epoch146_relink_v16)]
pub(super) const TOOLS: &str = "admission-tools-v16";
#[cfg(publication_epoch146_relink_v17)]
pub(super) const TOOLS: &str = "admission-tools-v17";
#[cfg(publication_epoch146_relink_v18)]
pub(super) const TOOLS: &str = "admission-tools-v18";
#[cfg(publication_epoch146_relink_v19)]
pub(super) const TOOLS: &str = "admission-tools-v19";
#[cfg(publication_epoch146_relink_v20)]
pub(super) const TOOLS: &str = "admission-tools-v20";
#[cfg(publication_epoch146_relink_v21)]
pub(super) const TOOLS: &str = "admission-tools-v21";
#[cfg(publication_epoch146_relink_v22)]
pub(super) const TOOLS: &str = "admission-tools-v22";
#[cfg(publication_epoch146_relink_v23)]
pub(super) const TOOLS: &str = "admission-tools-v23";
#[cfg(publication_epoch146_relink_v24)]
pub(super) const TOOLS: &str = "admission-tools-v24";
#[cfg(publication_epoch146_relink_v25)]
pub(super) const TOOLS: &str = "admission-tools-v25";
#[cfg(publication_epoch146_relink_v26)]
pub(super) const TOOLS: &str = "admission-tools-v26";
#[cfg(publication_epoch146_relink_v27)]
pub(super) const TOOLS: &str = "admission-tools-v27";

#[cfg(publication_epoch146_relink_v28)]
pub(super) const TOOLS: &str = "admission-tools-v28";

#[cfg(publication_epoch146_relink_v29)]
pub(super) const TOOLS: &str = "admission-tools-v29";

#[cfg(publication_epoch146_relink_v30)]
pub(super) const TOOLS: &str = "admission-tools-v30";
#[cfg(publication_epoch146_relink_v31)]
pub(super) const TOOLS: &str = "admission-tools-v31";
#[cfg(publication_epoch146_relink_v32)]
pub(super) const TOOLS: &str = "admission-tools-v32";
#[cfg(publication_epoch146_relink_v33)]
pub(super) const TOOLS: &str = "admission-tools-v33";
#[cfg(publication_epoch146_relink_v34)]
pub(super) const TOOLS: &str = "admission-tools-v34";
#[cfg(publication_epoch146_relink_v35)]
pub(super) const TOOLS: &str = "admission-tools-v35";
#[cfg(publication_epoch146_relink_v36)]
pub(super) const TOOLS: &str = "admission-tools-v36";
#[cfg(publication_epoch146_relink_v37)]
pub(super) const TOOLS: &str = "admission-tools-v37";

#[cfg(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
))]
#[path = "relink146.rs"]
mod relink;
#[cfg(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
))]
use relink::UPLOADER_SOURCE;
#[cfg(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
))]
pub(super) use relink::replacement_uploader;
pub(super) const UNIT: &str = "horizon-retained-publish-146-20261202-v1.service";
pub(super) const GROUP: &str = "/system.slice/horizon-retained-publish-146-20261202-v1.service";
pub(super) const ARCHIVE: &str = "/home/sol/.jetstreamer-private/epoch146-standard-lane-20261122-v1/full-local-v1/ledger/epoch-146.jet";
pub(super) const ARCHIVE_SHA: &str =
    "022898966dabe337a78fc94e22a7080ff1398ffbf7128840b9c7a9a44fe6cd66";
pub(super) const LENGTH: u64 = 107_023_410_712;
pub(super) const PAIR: &str = "118e4a30c6cd4bd77cabc274c3d33f1722ac26d8ffc2c1164ce4012cf4ac2529";
pub(super) const WORKSPACE: &str =
    "0cd7a6f97e9af349515ceca51a31e3f85862b01bc9d7f4e794d81f3d86c0b34e";
pub(super) const RECON: &str = "epoch146-full-local-admission-20261126-v1/current-reader-verification-v2/FULL_POH_COMPLETE.json";
pub(super) const RECONCILED: &str =
    "c19feb68b8e98428c337826221ae895d15dce2935e32a9a36d4a61d48aa4f59e";
const LOCAL: &str =
    "epoch146-full-local-admission-20261126-v1/current-reader-plugin-v1/LOCAL_PLUGIN_COMPLETE.json";
const TERMINAL: &str = "epoch146-full-local-admission-20261126-v1/FULL146_STATUS_TERMINAL.json";
#[cfg(not(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
)))]
const UPLOADER_SHA: &str = "ab1a5a8736a207f273a3fe4274fdb185b4ef4e65aa22212b0a1ab8cfc31a6518";
#[cfg(not(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
)))]
const UPLOADER_SEAL: &str = "75590297f9afc56be122cb42930994807b5ffd3f7bfabd09f10cb3e5cdd551b1";
#[cfg(not(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
)))]
const RESULT: &str = "7cffd6bcf90e5f748805555be603f527d47827f3440ea9381abd5797127f27c4";
#[cfg(not(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
)))]
const UPLOADER_SOURCE: &str = "b6f0be7994a93c49606cecb3ac63fafa536d488d";
const READER_SOURCE: &str = "35844779b046c2287edc90c0f60a72b2704d1573";

fn success(v: &Value) -> bool {
    v["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448" && v["_PID"] == "1" && v["_UID"] == "0"
}

#[cfg(not(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v8,
    publication_epoch146_relink_v9,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
)))]
pub(super) fn replacement_uploader() -> Result<Bound> {
    let directory = root().join("uploader-v6");
    let seal = fixed(
        directory.join("deployment-seal-receipt.json"),
        UPLOADER_SEAL,
    )
    .json()?;
    let qualified = fixed(directory.join("LINK_RESULT.json"), RESULT).json()?;
    let exit = fixed(
        directory.join("UPLOADER_RETRY_EXIT.json"),
        "c3f4cbc4389ddb5d3c7e7ee99a5c59e7070bf7872f0b4e5f05c0773ec7370f18",
    )
    .json()?;
    let uploader = fixed(directory.join("jetstreamer-r2"), UPLOADER_SHA);
    let member = seal["members"]
        .as_array()
        .context("missing uploader members")?
        .iter()
        .find(|row| row["name"] == "jetstreamer-r2")
        .context("missing uploader member")?;
    ensure!(
        seal["destination"] == json!(directory)
            && seal["publication_authorized"] == false
            && member["sha256"] == UPLOADER_SHA
            && member["mode"] == "0555"
            && qualified["source"] == UPLOADER_SOURCE
            && qualified["publication_authorized"] == false
            && qualified["results"]["jetstreamer-r2"]["sha256"] == UPLOADER_SHA
            && qualified["results"]["jetstreamer-r2"]["bytes"] == member["bytes"]
            && exit["exit"] == 0
            && success(&exit["pid1"])
            && exit["result"]["sha256"] == RESULT
            && exit["invocation"] == exit["pid1"]["INVOCATION_ID"],
        "different sealed uploader or exact successful link",
    );
    uploader.binary()?;
    Ok(uploader)
}

fn stamp(m: fs::Metadata) -> Result<Value> {
    ensure!(
        m.is_file()
            && m.dev() == fs::metadata("/home/sol")?.dev()
            && m.nlink() == 1
            && m.uid() == 1001
            && m.gid() == 1003
            && m.mode() & 0o777 == 0o440,
        "unexpected retained epoch 146 inode custody"
    );
    Ok(json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),
        "mtime_ns":m.mtime() * 1_000_000_000 + m.mtime_nsec(),
        "ctime_ns":m.ctime() * 1_000_000_000 + m.ctime_nsec()}))
}

fn original(path: &Path) -> Result<(File, Value)> {
    ensure!(path.canonicalize()? == path, "indirect epoch 146 source");
    let f = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let identity = stamp(f.metadata()?)?;
    ensure!(
        stamp(path.symlink_metadata()?)? == identity,
        "epoch 146 path changed"
    );
    Ok((f, identity))
}

fn local_report(pin: &Bound) -> Result<Value> {
    ensure!(
        pin.path.canonicalize()? == pin.path,
        "indirect retained plugin report"
    );
    let f = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(&pin.path)?;
    let before = f.metadata()?;
    ensure!(
        before.is_file()
            && before.uid() == 1001
            && before.gid() == 1003
            && before.nlink() == 1
            && before.mode() & 0o777 == 0o600
            && before.len() <= 2 << 20,
        "different retained plugin report custody"
    );
    let mut raw = Vec::new();
    f.take((2 << 20) + 1).read_to_end(&mut raw)?;
    let after = pin.path.symlink_metadata()?;
    ensure!(
        (
            before.dev(),
            before.ino(),
            before.ctime(),
            before.ctime_nsec(),
            before.len()
        ) == (
            after.dev(),
            after.ino(),
            after.ctime(),
            after.ctime_nsec(),
            raw.len() as u64
        ) && custody::digest(&raw) == pin.sha256,
        "retained plugin report changed"
    );
    Ok(serde_json::from_slice(&raw)?)
}

fn verified() -> Result<(Value, Value)> {
    let base = Path::new(RT);
    let terminal = fixed(
        base.join(TERMINAL),
        "553f105bb829be2f5c77c57f9b3b290592c6f359c08dcd3e2d05a750fa39d264",
    )
    .json()?;
    let full = fixed(base.join(RECON), RECONCILED).json()?;
    let plugin = fixed(
        base.join(LOCAL),
        "451daf337c23b0793dddcba7e518a241b89e80577c4371e87ae23ddd0d66689d",
    )
    .json()?;
    let playback = local_report(&reference(&plugin, "playback")?)?;
    let archive = &terminal["archive"];
    let counters = &plugin["counters"];
    ensure!(
        archive["path"] == ARCHIVE
            && archive["bytes"] == LENGTH
            && archive["sha256"] == ARCHIVE_SHA
            && terminal["archive_publication_authorized"] == false
            && terminal["resource_credit_bytes"] == 0
            && success(&terminal["pid1_terminal_event"])
            && full["archive"] == *archive
            && plugin["archive"] == *archive
            && success(&full["pid1"])
            && success(&plugin["terminal"])
            && full["epoch"] == EPOCH
            && plugin["epoch"] == EPOCH
            && full["verified_positions"] == 432000
            && counters["epoch"] == EPOCH
            && counters["worker_count"] == 2
            && counters["slots"] == 432000
            && counters["first_slot"] == 63072000
            && counters["last_slot"] == 63503999
            && counters["blocks"] == 396349
            && counters["skipped"] == 35651
            && counters["transactions"] == 226928586
            && playback["full_epoch_verified"] == true
            && playback["report"] == *counters,
        "different native epoch 146 terminal, proof or playback counters",
    );
    Ok((archive.clone(), counters.clone()))
}

pub(super) fn private_counters() -> Result<Value> {
    Ok(verified()?.1)
}

pub(super) fn scope(require_entry: bool) -> Result<Value> {
    private_directory(&root())?;
    if require_entry {
        for dir in ["publication-scratch", "publication-receipts"] {
            private_directory(&root().join(dir))?;
        }
    }
    let plan_binding = fixed(root().join("CURRENT_READER_PLAN.json"), WORKSPACE);
    let plan = plan_binding.json()?;
    let qualification = reference(&plan, "qualification")?.json()?;
    let expectation = reference(&plan["epoch_expectations"], "146")?.json()?;
    ensure!(
        plan["schema"] == "horizon-current-reader-plan-v1"
            && plan["reader_commit"] == READER_SOURCE
            && plan["full_verifier"] == qualification["full_verifier"]
            && plan["pipeline"] == qualification["pipeline"]
            && qualification["reader_commit"] == READER_SOURCE
            && qualification["minimum_thread_stack_bytes"] == 67108864
            && qualification["full_and_plugin_capabilities_accepted"] == true
            && qualification["source_artifact_correspondence_accepted"] == true
            && plan["threads"] == 2
            && plan["maximum_archive_bytes"] == LENGTH
            && plan["scratch_directory"] == json!(root().join("publication-scratch"))
            && expectation["epoch"] == EPOCH
            && expectation["parent_slot"] == 63071999
            && expectation["terminal_slot"] == 63503999,
        "different current reader or boundary expectations",
    );
    for key in ["pipeline", "full_verifier"] {
        reference(&plan, key)?.binary()?;
    }
    let (archive, counts) = verified()?;
    let path = Path::new(ARCHIVE);
    let (opened, file) = original(path)?;
    ensure!(
        ["device", "inode", "bytes", "mtime_ns", "ctime_ns"]
            .iter()
            .all(|k| file[*k] == archive[*k]),
        "retained archive differs from verified inode"
    );
    let checksum = PathBuf::from(format!("{ARCHIVE}.sha256"));
    let (mut opened_side, side) = original(&checksum)?;
    let mut bytes = Vec::new();
    (&mut opened_side).take(81).read_to_end(&mut bytes)?;
    ensure!(
        side["bytes"] == bytes.len()
            && custody::digest(&bytes) == PAIR
            && bytes == format!("{ARCHIVE_SHA}  epoch-146.jet\n").as_bytes()
            && file == stamp(opened.metadata()?)?
            && file == stamp(path.symlink_metadata()?)?
            && side == stamp(opened_side.metadata()?)?
            && side == stamp(checksum.symlink_metadata()?)?,
        "archive or canonical local checksum changed"
    );
    let current = current_uploader_source("/home/sol/workspace/jetstreamer", UPLOADER_SOURCE)?;
    if require_entry {
        let reader_checkout =
            current_uploader_source(string(&plan, "repository")?, UPLOADER_SOURCE)?;
        ensure!(
            reader_checkout == current,
            "refresh the reader checkout to the compared branch before entry"
        );
    }
    let uploader = replacement_uploader()?;
    Ok(
        json!({"uploader":uploader,"uploader_source":UPLOADER_SOURCE,"observed_branch":current,
        "archive":archive,"counters":counts,
        "plan_before_root_prices_minimum_free_bytes":plan,
        "canonical_first_upload_argv":[uploader.path,"sync",path.parent().unwrap(),"--epochs","146-146",
            "--receipt-directory",root().join("publication-receipts"),"--part-size-mib","64","--concurrency","1",
            "--current-reader-plan",plan_binding.path,"--current-reader-plan-sha256",plan_binding.sha256]}),
    )
}
