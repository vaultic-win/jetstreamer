use super::*;
use std::os::unix::fs::OpenOptionsExt;

// Created only by prepare172.py after both the real scan and the 167 publisher close.
include!(env!("HORIZON172_PUBLICATION_PINS"));

pub(super) const EPOCH: u64 = 172;
pub(super) const ALLOCATION: &str = "publication172_allocation";
pub(super) const STATE: &str = "epoch172-exact-publication-v1";
#[cfg(not(publication_epoch172_reader_gate))]
pub(super) const TOOLS: &str = "admission-tools-v2";
#[cfg(all(publication_epoch172_reader_gate, not(publication_epoch172_reader_gate_v4)))]
pub(super) const TOOLS: &str = "admission-tools-v3";
#[cfg(publication_epoch172_reader_gate_v4)]
pub(super) const TOOLS: &str = "admission-tools-v4";
pub(super) const UNIT: &str = "horizon-retained-publish-172-20261129-v1.service";
pub(super) const GROUP: &str = "/system.slice/horizon-retained-publish-172-20261129-v1.service";
pub(super) const ARCHIVE: &str = "/home/sol/.jetstreamer-private/epoch172-standard-lane-20261110-v1/full-metered-20261120-v1/ledger/epoch-172.jet";
pub(super) const ARCHIVE_SHA: &str =
    "277695cb2f889e4345faa671827418d3e8e654a5b711c76c23bd2d47c034c240";
pub(super) const LENGTH: u64 = 114_876_760_099;
pub(super) const PAIR: &str = "6649cae12044459032b9ef90c1b0f5b83e96bff90f6c06d72451968d683053f9";
pub(super) const RECON: &str = "epoch172-current-delivery-20261121-v1/verification-runs/scan-1795904129129590572/VERIFIED_LOCAL.json";
pub(super) const OLD_CLOSURE: &str = "epoch167-exact-publication-v1/admission/CLOSED.json";
#[cfg(not(publication_epoch172_current_reader))]
pub(super) const OLD_SEAL: &str =
    "c68840b4ee986aa70cc6d56998a282f26a87a52ba0d4a3a2484162ff8403fa76";
#[cfg(not(publication_epoch172_current_reader))]
const OLD_EXE: &str = "0524219909f6f39734187379cbbe935077d52ce9c0f8e3145a3e18b3026dfcd0";
#[cfg(not(publication_epoch172_current_reader))]
const PREVIOUS_TOOLS: &str = "epoch167-exact-publication-v1/admission-tools-v1";
#[cfg(publication_epoch172_current_reader)]
const PREVIOUS_TOOLS: &str = "epoch167-exact-publication-v1/admission-tools-current-reader-v2";
const STATIC: &str = "0493af54eb5d630cdae02f5154cfc029c03343fafbc69850dacb4e3f32d90b90";
const FULL: &str = "192e5ab6ab5522380c4dac4b9a827a7692adb2bb80f7107ba5cff3a7f224a51a";
const IID: &str = "97b0da3fc0e24c5da1cdf4b4375ffacc";

#[cfg(publication_epoch172_reader_gate_v4)]
pub(super) use super::retry172::replacement_uploader;

#[cfg(all(publication_epoch172_reader_gate, not(publication_epoch172_reader_gate_v4)))]
pub(super) fn replacement_uploader() -> Result<Bound> {
    let directory = root().join("uploader-reader-gate-v1");
    let deployment = fixed(
        directory.join("deployment-seal-receipt.json"),
        "66f85a030ce84bedf6a0b0a5bceb1b47fa1a87da424b7a9c019a6ae57dc16a20",
    )
    .json()?;
    let build = fixed(
        directory.join("BUILD.json"),
        "c209be5783c788b7b2e3446ccdadc4a75e3590dfa0df1c973a2000a45d92e389",
    )
    .json()?;
    let uploader = fixed(
        directory.join("jetstreamer-r2"),
        "ce2e047ec211c88345ae8c7d29b556bb23aaa22efccf635660c6789fcce74606",
    );
    let seal_members = deployment["members"]
        .as_array()
        .context("uploader members")?;
    ensure!(
        deployment["destination"] == json!(directory)
            && deployment["publication_authorized"] == false
            && build["schema"] == "horizon-172-uploader-reader-gate-build-v1"
            && build["source"] == "a8999b38badae737ecc0c8182f2469f2ead6b6ff",
        "different exact uploader replacement build"
    );
    ensure!(
        build["members"]["jetstreamer-r2"]["sha256"] == uploader.sha256
            && build["focused_reader_tests"] == 12
            && build["new_archive_publication_authorized"] == false
            && seal_members.iter().any(|member| {
                member["name"] == "jetstreamer-r2"
                    && member["mode"] == "0555"
                    && member["sha256"] == uploader.sha256
            }),
        "different replacement uploader evidence"
    );
    uploader.binary()?;
    Ok(uploader)
}

fn stamp(m: fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"length":m.len(),"uid":m.uid(),"gid":m.gid(),"mode":m.mode(),
        "link_count":m.nlink(),"modified_seconds":m.mtime(),"modified_nanoseconds":m.mtime_nsec(),
        "changed_seconds":m.ctime(),"changed_nanoseconds":m.ctime_nsec()})
}

fn original(path: &Path) -> Result<File> {
    ensure!(path.canonicalize()? == path, "indirect producer path");
    let f = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.dev() == 64512
            && m.uid() == 1001
            && m.gid() == 1003
            && m.mode() == 0o100440
            && m.nlink() == 1
            && stamp(m) == stamp(path.symlink_metadata()?),
        "original producer file changed: {}",
        path.display()
    );
    Ok(f)
}

fn verified() -> Result<(Value, Value)> {
    let workspace = fixed(root().join("VERIFIED_INPUTS_FOR_ADMISSION.json"), WORKSPACE).json()?;
    let accepted = fixed(Path::new(RT).join(RECON), RECONCILED);
    let local = accepted.json()?;
    let full = reference(&local, "full")?;
    let full_doc = full.json()?;
    let plugin = reference(&local, "plugin")?.json()?;
    let counts = &plugin["report"];
    let terminal = &workspace["scan_terminal"];
    ensure!(
        workspace["schema"] == "horizon-172-native-publication-inputs-v1"
            && workspace["epoch"] == EPOCH
            && workspace["verified_scan"] == json!(accepted)
            && workspace["counters"] == *counts
            && workspace["plugin"] == local["plugin"]
            && workspace["full"] == json!(full)
            && full.sha256 == FULL
            && full_doc["native"]["exit"] == 0
            && full_doc["invocation"] == IID
            && local["schema"] == "horizon-172-independent-local-verification-v1"
            && local["epoch"] == EPOCH
            && local["hash"] == full_doc["hash"]
            && local["invocation"] == IID
            && local["archive_sha256"] == ARCHIVE_SHA
            && local["playback"]["exit"] == 0
            && local["exact_coverage"] == 432000
            && local["canonical_writes"] == false
            && local["canonical_r2_verified"] == false
            && terminal["INVOCATION_ID"] == IID
            && terminal["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && terminal["_PID"] == "1"
            && terminal["_UID"] == "0"
            && terminal["UNIT"] == "horizon-172-original-private-verification-20261128-v1.service"
            && plugin["full_epoch_verified"] == true
            && counts["epoch"] == EPOCH
            && counts["worker_count"] == 2
            && counts["slots"] == 432000
            && counts["blocks"] == 384493
            && counts["skipped"] == 47507
            && counts["transactions"] == 220241274
            && counts["first_slot"] == 74304000
            && counts["last_slot"] == 74735999,
        "different original epoch 172 native acceptance, PID1 terminal or playback counters"
    );
    Ok((workspace, counts.clone()))
}

pub(super) fn private_counters() -> Result<Value> {
    Ok(verified()?.1)
}

pub(super) fn scope(_require_sidecar: bool) -> Result<Value> {
    private_directory(&root())?;
    for folder in ["publication-receipts", "publication-scratch"] {
        private_directory(&root().join(folder))?;
    }
    let (workspace, _) = verified()?;
    let input = fixed(root().join("PUBLICATION_STATIC_INPUTS.json"), STATIC);
    let mut static_inputs = input.json()?;
    let template = static_inputs["plan_before_fresh_admission"].clone();
    let archive = original(Path::new(ARCHIVE))?;
    let archive_stamp = stamp(archive.metadata()?);
    let checksum = format!("{ARCHIVE}.sha256");
    let mut side = original(Path::new(&checksum))?;
    let side_stamp = stamp(side.metadata()?);
    let mut bytes = Vec::new();
    (&mut side).take(81).read_to_end(&mut bytes)?;
    let body = format!("{ARCHIVE_SHA}  epoch-{EPOCH}.jet\n");
    let closure = fixed(Path::new(RT).join(OLD_CLOSURE), OLD_CLOSURE_SHA);
    let closed = closure.json()?;
    let prior_dir = Path::new(RT).join(PREVIOUS_TOOLS);
    let prior = fixed(prior_dir.join("publication"), OLD_EXE);
    prior.binary()?;
    let previous: Value =
        serde_json::from_str(&command(&[prior.path.to_str().unwrap(), "inspect-owner"])?)?;
    let local = fixed(Path::new(RT).join(RECON), RECONCILED).json()?;
    let full = reference(&local, "full")?.json()?;
    let terminal = reference(&local, "event")?.json()?;
    let event = reference(&terminal, "terminal")?.json()?;
    let reader = reference(&workspace, "reader_comparison")?.json()?;
    ensure!(
        workspace["static"] == json!(input)
            && workspace["archive"] == static_inputs["archive"]
            && static_inputs["epoch"] == EPOCH
            && static_inputs["archive"]["sha256"] == ARCHIVE_SHA
            && static_inputs["archive"]["path"] == ARCHIVE
            && static_inputs["archive"]["stamp"] == archive_stamp
            && archive_stamp["length"] == LENGTH
            && event["local_archive"]["inode"] == archive_stamp["inode"]
            && event["local_archive"]["sha256"] == ARCHIVE_SHA
            && local["hash"] == static_inputs["archive_hash_evidence"]
            && full["native"]["program"] == template["full_verifier"]
            && local["playback"]["program"] == template["pipeline"]
            && reader["full_check"] == local["full"]
            && reader["exact_reader_diff"] == json!([])
            && reader["ordinary_uploader_diff"] == json!([])
            && template["threads"] == 2
            && template["maximum_archive_bytes"] == LENGTH
            && static_inputs["local_checksum"] == json!(fixed(&checksum, PAIR))
            && bytes == body.as_bytes()
            && custody::digest(&bytes) == PAIR
            && side_stamp["length"] == bytes.len()
            && closed["unit"] == "horizon-retained-publish-167-20261129-v1.service"
            && closed["verified_native_ready_pair"] == true
            && previous["epoch"] == 167
            && previous["operator"]
                == json!(fixed(
                    prior_dir.join("deployment-seal-receipt.json"),
                    OLD_SEAL
                ))
            && previous["owner"]["phase"] == "closed"
            && previous["owner"]["closure"] == json!(closure)
            && workspace["prior_publication"] == json!(closure)
            && stamp(side.metadata()?) == side_stamp
            && stamp(Path::new(&checksum).symlink_metadata()?) == side_stamp
            && stamp(archive.metadata()?) == archive_stamp
            && stamp(Path::new(ARCHIVE).symlink_metadata()?) == archive_stamp,
        "changed epoch 172 archive, existing sidecar, native reader or serial publisher closure"
    );

    #[cfg(publication_epoch172_current_reader)]
    let template = {
        let attempt = reference(&closed, "attempt")?.json()?;
        let plan = reference(&attempt, "plan")?.json()?;
        let qualification = reference(&attempt, "successor_reader")?;
        let accepted = qualification.json()?;
        let playback = lifecycle::root_snapshot(&reference(&closed, "remote_playback")?)?;
        let replacement = &workspace["replacement_reader"];
        ensure!(
            attempt["operator"] == previous["operator"]
                && attempt["unit"] == closed["unit"]
                && playback["reader_plan"] == attempt["plan"]
                && playback["qualification"] == json!(qualification)
                && plan["qualification"] == json!(qualification)
                && plan["reader_commit"] == accepted["reader_commit"]
                && accepted["source_artifact_correspondence_accepted"] == true
                && accepted["full_and_plugin_capabilities_accepted"] == true,
            "different predecessor reader or verified playback"
        );
        let mut next = template;
        for key in [
            "reader_commit",
            "qualification",
            "pipeline",
            "full_verifier",
        ] {
            ensure!(replacement[key] == plan[key], "different admitted {key}");
            next[key] = plan[key].clone();
        }
        for key in ["pipeline", "full_verifier"] {
            ensure!(accepted[key] == next[key], "different qualified {key}");
            reference(&next, key)?.binary()?;
        }
        next
    };
    #[cfg(not(publication_epoch172_current_reader))]
    ensure!(
        workspace.get("replacement_reader").is_none(),
        "requires the replacement-reader profile"
    );

    #[cfg(publication_epoch172_reader_gate)]
    {
        static_inputs["uploader"] = json!(replacement_uploader()?);
    }
    static_inputs["canonical_first_upload_argv"] = json!([
        static_inputs["uploader"]["path"],
        "sync",
        Path::new(ARCHIVE).parent(),
        "--epochs",
        "172-172",
        "--receipt-directory",
        root().join("publication-receipts"),
        "--part-size-mib",
        "64",
        "--concurrency",
        "1",
        "--current-reader-plan",
        root().join("plan.json"),
        "--current-reader-plan-sha256",
        "<freshly priced plan SHA-256>"
    ]);
    static_inputs["plan_before_root_prices_minimum_free_bytes"] = template;
    Ok(static_inputs)
}
