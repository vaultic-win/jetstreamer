//! Publish the exact verified epoch 170 assembly through a read-only bind.
use super::*;
use std::os::unix::fs::OpenOptionsExt;

pub(super) const EPOCH: u64 = 170;
pub(super) const ALLOCATION: &str = "publication170_allocation";
#[cfg(not(any(
    publication_epoch170_workspace_v2,
    publication_epoch170_versioned_workspace
)))]
pub(super) const STATE: &str = "epoch170-exact-publication-20261203-v1";
#[cfg(publication_epoch170_workspace_v2)]
pub(super) const STATE: &str = "epoch170-exact-publication-20261203-v2";
#[cfg(publication_epoch170_versioned_workspace)]
pub(super) const STATE: &str = env!("HORIZON_PUBLICATION170_STATE");
pub(super) const TOOLS: &str = "admission-tools-v1";
pub(super) const UNIT: &str = "horizon-retained-publish-170-20261203-v1.service";
pub(super) const GROUP: &str = "/system.slice/horizon-retained-publish-170-20261203-v1.service";
pub(super) const ARCHIVE: &str = "/home/sol/.jetstreamer-private/epoch170-private-mixed-assembly-20261202-v1/output/epoch-170.private-v5.jet";
pub(super) const ARCHIVE_SHA: &str =
    "122fc18c2b31949bbeb3e814de1e57fe5e23aa71745b24ebac652ad5e74afd9c";
pub(super) const LENGTH: u64 = 118_963_571_025;
pub(super) const PAIR: &str = "84e3a13ca87f6524a784ac3421341182eb742a77a13e7eedbff7fa8ba1ccc0f4";
pub(super) const RECON: &str = "/home/sol/.jetstreamer-private/epoch170-private-current-verification-20261202-v1/attempt-1796261781946322855/VERIFICATION_CLOSED.json";
#[cfg(not(test))]
pub(super) const WORKSPACE: &str = env!("HORIZON_PUBLICATION170_WORKSPACE_SHA256");
#[cfg(not(test))]
pub(super) const RECONCILED: &str = env!("HORIZON_PUBLICATION170_VERIFICATION_SHA256");
#[cfg(test)]
pub(super) const WORKSPACE: &str = "";
#[cfg(test)]
pub(super) const RECONCILED: &str = "";

const DEVICE: u64 = 64512;
const INODE: u64 = 136195725;
const FIRST: u64 = 73_440_000;
const LAST: u64 = 73_871_999;
const POSITIONS: u64 = LAST - FIRST + 1;
const VERIFICATION_UNIT: &str = "horizon-170-private-current-verification-20261202-v1.service";
const INVOCATION: &str = "8f616d46c846450ebc26eaee4db90c1c";
const VERIFICATION_PID: u64 = 1_349_768;
const ADMISSION_SHA: &str = "1cb956ff80f489fabce560960654e82166876086d95a047318cb2b69076673ae";
const HASHED_SHA: &str = "1fd2646a5a6bc7035d280632aa0eca3ac44c3b89f181b5fec30e279597cc92d0";
const PARENT: &str = "Hc5y2jk8Qtn2MPGvLg3ttWbq5F4ZpU2pDTSxJcJKceQw";
const TERMINAL: &str = "8TjaBurKTd1UA9pZ6rToZFAMLH211EnSy61o4ydiQ4ts";
const PROVENANCE: &str = "1b5c76e498e8e3463569fef690f8ead8a50071ec476bbdbfb2121257a69d269b";

fn workspace() -> Result<Value> {
    let s = fixed(root().join("VERIFIED_INPUTS_FOR_ADMISSION.json"), WORKSPACE).json()?;
    ensure!(
        s["schema"] == "horizon-170-zero-copy-publication-workspace-v1"
            && s["epoch"] == EPOCH
            && s["verified_scan"] == json!(fixed(RECON, RECONCILED))
            && s["archive_sha256"] == ARCHIVE_SHA
            && s["archived_object_bytes"] == LENGTH
            && s["publication_authorized"] == false,
        "different epoch 170 publication workspace"
    );
    #[cfg(publication_epoch170_versioned_workspace)]
    {
        let version = STATE
            .strip_prefix("epoch170-exact-publication-20261203-v")
            .context("epoch 170 workspace name")?
            .parse::<u32>()
            .context("epoch 170 workspace version")?;
        ensure!(
            version >= 3 && s["workspace_version"] == version,
            "different epoch 170 workspace version"
        );
    }
    Ok(s)
}

pub(super) fn projected_archive() -> PathBuf {
    root().join("view/epoch-170.jet")
}

fn exact_closure(closure: &Value, scan: &Value) -> Result<()> {
    let terminal = &closure["native_terminal"];
    let archive = &scan["archive_stamp"];
    let counters = &scan["counters"];
    let dir = Path::new(RECON).parent().context("verification attempt")?;
    ensure!(
        closure["schema"] == "horizon-170-private-v5-local-verification-closed-v1"
            && closure["epoch"] == EPOCH
            && closure["scan"]["path"] == json!(dir.join("SCAN.json"))
            && closure["cgroup_drained"] == true
            && closure["archive_sha256"] == ARCHIVE_SHA
            && closure["full_verification_completed"] == true
            && closure["publication_authorized"] == false
            && closure["canonical_writes"] == false
            && terminal["unit"] == VERIFICATION_UNIT
            && terminal["invocation"] == INVOCATION
            && terminal["manager_message_id"] == "7ad2d189f7e94e70a38c781354912448"
            && scan["schema"] == "horizon-170-private-v5-local-scan-v1"
            && scan["epoch"] == EPOCH
            && scan["invocation"] == INVOCATION
            && scan["archive_sha256"] == ARCHIVE_SHA
            && scan["exact_slot_positions"] == POSITIONS
            && scan["publication_authorized"] == false
            && scan["canonical_writes"] == false
            && scan["admission"] == json!(fixed(dir.join("ADMISSION.json"), ADMISSION_SHA))
            && scan["digest"] == json!(fixed(dir.join("HASHED.json"), HASHED_SHA))
            && scan["full"]["exit"] == 0
            && scan["playback"]["exit"] == 0
            && archive["dev"] == DEVICE
            && archive["ino"] == INODE
            && archive["len"] == LENGTH
            && counters["epoch"] == EPOCH
            && counters["worker_count"] == THREADS
            && counters["first_slot"] == FIRST
            && counters["last_slot"] == LAST
            && counters["slots"] == POSITIONS,
        "incomplete, foreign, or changed epoch 170 verification closure"
    );
    Ok(())
}

fn verified() -> Result<Value> {
    let c = fixed(RECON, RECONCILED).json()?;
    let scan = reference(&c, "scan")?.json()?;
    exact_closure(&c, &scan)?;
    let started = reference(&scan, "started")?.json()?;
    ensure!(
        started["unit"] == VERIFICATION_UNIT
            && started["invocation"] == INVOCATION
            && started["pid"] == VERIFICATION_PID
            && started["archive_stamp"] == scan["archive_stamp"]
            && started["admission"] == scan["admission"],
        "different original epoch 170 verifier process"
    );
    let current = custody::Opened::open(Path::new(ARCHIVE))?;
    ensure!(
        serde_json::to_value(&current.start)? == scan["archive_stamp"],
        "retained archive no longer matches the verified inode"
    );
    current.unchanged()?;
    Ok(scan)
}

pub(super) fn private_counters() -> Result<Value> {
    Ok(verified()?["counters"].clone())
}

fn replacement(ws: &Value) -> Result<Bound> {
    let executable = reference(ws, "uploader")?;
    let release = reference(ws, "uploader_seal")?;
    let dir = executable
        .path
        .parent()
        .context("uploader release directory")?;
    let seal = release.json()?;
    let qualification = reference(ws, "uploader_qualification")?.json()?;
    let member = seal["members"]
        .as_array()
        .context("uploader release members")?
        .iter()
        .find(|row| row["name"] == "jetstreamer-r2")
        .context("native uploader release member")?;
    ensure!(
        executable.path == dir.join("jetstreamer-r2")
            && release.path == dir.join("deployment-seal-receipt.json")
            && seal["destination"] == json!(dir)
            && seal["publication_authorized"] == false
            && qualification["source"] == ws["uploader_source"]
            && qualification["results"]["jetstreamer-r2"]["sha256"] == executable.sha256
            && qualification["publication_authorized"] == false
            && qualification["production_started"] == false
            && member["sha256"] == executable.sha256
            && member["mode"] == "0555"
            && fs::symlink_metadata(&executable.path)?.mode() == 0o100555
            && fs::symlink_metadata(&executable.path)?.len() == num(member, "bytes")?,
        "different sealed epoch 170 uploader"
    );
    executable.binary()?;
    Ok(executable)
}

pub(super) fn replacement_uploader() -> Result<Bound> {
    replacement(&workspace()?)
}

fn mount_options<'a>(mounts: &'a str, target: &'a Path) -> impl Iterator<Item = &'a str> {
    mounts.lines().filter_map(move |row| {
        let mut fields = row.split_ascii_whitespace().skip(4);
        (fields.next().map(Path::new) == Some(target))
            .then(|| fields.next())
            .flatten()
    })
}

fn validate_projection(path: &Path, expected: &Value, mounted: bool, mounts: &str) -> Result<()> {
    let file = custody::Opened::open(path)?;
    let identity = serde_json::to_value(&file.start)?;
    let mut options = mount_options(mounts, path);
    let first_mount = options.next();
    if mounted {
        ensure!(
            identity == *expected
                && first_mount.is_some_and(|v| v.split(',').any(|o| o == "ro"))
                && options.next().is_none(),
            "epoch 170 projection must mount the exact verified archive read-only"
        );
    } else {
        ensure!(
            identity["len"] == 0 && identity["mode"] == 0o100400 && first_mount.is_none(),
            "epoch 170 projection placeholder changed outside the publisher namespace"
        );
    }
    file.unchanged()
}

pub(super) fn scope(require_entry: bool) -> Result<Value> {
    let base = root();
    for dir in [
        base.clone(),
        base.join("view"),
        base.join("publication-scratch"),
        base.join("publication-receipts"),
    ] {
        private_directory(&dir)?;
    }
    let ws = workspace()?;
    let scan = verified()?;
    let projected = projected_archive();
    if require_entry {
        ensure!(
            fs::read_link("/proc/self/ns/mnt")? != fs::read_link("/proc/1/ns/mnt")?,
            "publisher still shares the host mount namespace"
        );
    }
    validate_projection(
        &projected,
        &scan["archive_stamp"],
        require_entry,
        &fs::read_to_string("/proc/self/mountinfo")?,
    )?;
    let pair = fixed(projected.with_extension("jet.sha256"), PAIR);
    pair.binary()?;

    let plan_binding = reference(&ws, "reader_plan")?;
    ensure!(
        plan_binding.path == base.join("CURRENT_READER_PLAN.json"),
        "foreign reader plan"
    );
    let plan = plan_binding.json()?;
    let qual = reference(&plan, "qualification")?.json()?;
    let boundary = reference(&plan["epoch_expectations"], "170")?.json()?;
    ensure!(
        plan["schema"] == "horizon-current-reader-plan-v1"
            && plan["reader_commit"] == qual["reader_commit"]
            && plan["pipeline"] == qual["pipeline"]
            && plan["full_verifier"] == qual["full_verifier"]
            && qual["schema"] == "horizon-current-reader-main-acceptance-v1"
            && qual["minimum_thread_stack_bytes"] == (64 << 20)
            && qual["source_artifact_correspondence_accepted"] == true
            && qual["full_and_plugin_capabilities_accepted"] == true
            && plan["threads"] == THREADS
            && plan["maximum_archive_bytes"] == LENGTH
            && num(&plan, "minimum_free_bytes")? > 0
            && plan["scratch_directory"] == json!(base.join("publication-scratch"))
            && plan["epoch_expectations"]
                .as_object()
                .is_some_and(|e| e.len() == 1)
            && boundary["schema"] == "horizon-current-reader-epoch-expectation-v1"
            && boundary["epoch"] == EPOCH
            && boundary["parent_slot"] == FIRST - 1
            && boundary["parent_blockhash"] == PARENT
            && boundary["terminal_slot"] == LAST
            && boundary["terminal_blockhash"] == TERMINAL
            && boundary["provenance_sha256"] == PROVENANCE
            && boundary["independent_evidence"]
                .as_array()
                .is_some_and(|e| e.contains(&json!(fixed(RECON, RECONCILED)))),
        "different qualified epoch 170 reader, plan or boundary expectations"
    );
    for name in ["pipeline", "full_verifier"] {
        reference(&plan, name)?.binary()?;
    }
    let source = string(&ws, "uploader_source")?;
    let current = current_uploader_source("/home/sol/workspace/jetstreamer", source)?;
    if require_entry {
        ensure!(
            current_uploader_source(string(&plan, "repository")?, source)? == current,
            "refresh the reader checkout to the compared branch before entry"
        );
    }
    let uploader = replacement(&ws)?;
    Ok(json!({
        "uploader":uploader,"uploader_source":source,"observed_branch":current,
        "archive":{"path":ARCHIVE,"bytes":LENGTH,"sha256":ARCHIVE_SHA,"stamp":scan["archive_stamp"]},
        "plan_before_root_prices_minimum_free_bytes":plan,
        "canonical_first_upload_argv":[uploader.path,"sync",projected.parent().unwrap(),"--epochs","170-170",
            "--receipt-directory",base.join("publication-receipts"),"--part-size-mib","64","--concurrency","1",
            "--current-reader-plan",plan_binding.path,"--current-reader-plan-sha256",plan_binding.sha256],
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verification_closure_must_bind_the_native_attempt_and_archive() {
        let dir = Path::new(RECON).parent().unwrap();
        let close = json!({
            "schema":"horizon-170-private-v5-local-verification-closed-v1","epoch":EPOCH,
            "scan":{"path":dir.join("SCAN.json")},"cgroup_drained":true,"archive_sha256":ARCHIVE_SHA,
            "full_verification_completed":true,"publication_authorized":false,"canonical_writes":false,
            "native_terminal":{"unit":VERIFICATION_UNIT,"invocation":INVOCATION,
                "manager_message_id":"7ad2d189f7e94e70a38c781354912448"}
        });
        let scan = json!({
            "schema":"horizon-170-private-v5-local-scan-v1","epoch":EPOCH,"invocation":INVOCATION,
            "archive_sha256":ARCHIVE_SHA,"exact_slot_positions":POSITIONS,
            "publication_authorized":false,"canonical_writes":false,
            "admission":fixed(dir.join("ADMISSION.json"),ADMISSION_SHA),
            "digest":fixed(dir.join("HASHED.json"),HASHED_SHA),
            "full":{"exit":0},"playback":{"exit":0},
            "archive_stamp":{"dev":DEVICE,"ino":INODE,"len":LENGTH},
            "counters":{"epoch":EPOCH,"worker_count":THREADS,"first_slot":FIRST,"last_slot":LAST,"slots":POSITIONS}
        });
        exact_closure(&close, &scan).unwrap();
        for (part, key, value) in [
            ("native_terminal", "invocation", json!("foreign")),
            ("native_terminal", "unit", json!("foreign")),
            ("scan", "path", json!("/foreign/SCAN.json")),
        ] {
            let mut invalid = close.clone();
            invalid[part][key] = value;
            assert!(exact_closure(&invalid, &scan).is_err());
        }
        for (part, key, value) in [
            ("archive_stamp", "ino", json!(INODE + 1)),
            ("playback", "exit", json!(1)),
            ("counters", "slots", json!(POSITIONS - 1)),
        ] {
            let mut invalid = scan.clone();
            invalid[part][key] = value;
            assert!(exact_closure(&close, &invalid).is_err());
        }
        assert!(exact_closure(&Value::Null, &scan).is_err());
    }

    #[test]
    fn only_a_read_only_single_mount_of_the_bound_inode_is_accepted() {
        let dir = tempfile::tempdir().unwrap();
        let target = dir.path().join("epoch-170.jet");
        fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o400)
            .open(&target)
            .unwrap();
        let identity = json!(custody::Opened::open(&target).unwrap().start);
        let record = |opts| {
            format!(
                "31 26 253:0 /source {} {opts} - ext4 /dev/mapper/local rw\n",
                target.display()
            )
        };
        validate_projection(&target, &identity, false, "").unwrap();
        validate_projection(&target, &identity, true, &record("ro,nosuid")).unwrap();
        assert!(validate_projection(&target, &identity, true, "").is_err());
        assert!(validate_projection(&target, &identity, false, &record("rw")).is_err());
        assert!(validate_projection(&target, &identity, true, &record("rw")).is_err());
        assert!(validate_projection(&target, &identity, true, &record("ro").repeat(2)).is_err());
        let wrong_inode = json!({"ino":INODE});
        assert!(validate_projection(&target, &wrong_inode, true, &record("ro")).is_err());
    }
}
