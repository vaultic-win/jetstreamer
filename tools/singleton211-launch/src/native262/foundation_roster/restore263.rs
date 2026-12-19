//! Quote the sealed epoch 263 bootstrap restore against the current fleet.
use super::*;
mod first_fire;
pub(super) use first_fire::execute;

pub(super) const CPUS: &str = "32-39";
pub(super) const EXCLUSIVE: &str = "32-39,96-103";
pub(super) const GUARD_CPU: u64 = 96;
pub(super) const PRODUCER_MEMORY: u64 = 192_000_000_000;
pub(super) const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const RECEIPT_DISK: u64 = 256 << 20;
pub(super) const TMPFS: u64 = 128 << 30;
pub(super) const ROOT_CAP: u64 = 124 << 30;
pub(super) const SCHEMA: &str = "foundation-epoch263-native-cold-roster-binding-v1";
pub(super) const UNIT: &str = "horizon-263-native-cold-v1.service";
pub(super) const GUARD_UNIT: &str = "horizon-native263-protective-v1.service";
pub(super) const HARNESS: &str =
    "/var/lib/jetstreamer/horizon263-native-input-cold-v1/horizon263-native-input";

mod profile {
    pub(super) const ROOT: &str = "/run/horizon263-native-cold-v1";
    pub(super) const FILESYSTEM: &str = "/var/lib/jetstreamer";
}
#[path = "../../../../../jetstreamer-horizon-observe/src/native_input_diagnostic/tmpfs263.rs"]
mod tmpfs;
use profile::ROOT;
const INPUT: &str = "/var/lib/jetstreamer/horizon263-native-input-cold-v1/inputs.json";

pub(super) fn scratch(launch_fit: bool, disk: u64) -> Result<Value> {
    if !launch_fit {
        absent(Path::new(ROOT))?;
        return Ok(Value::Null);
    }
    let mount = tmpfs::observe(true)?;
    ensure!(
        mount.device != disk
            && mount.bytes == 0
            && mount.free_inodes == tmpfs::INODES - 1
            && fs::read_dir(ROOT)?.next().is_none(),
        "epoch 263 launch fit requires the exact empty scratch mount"
    );
    Ok(json!({"root":ROOT,"device":mount.device,"inode":mount.inode,
        "bytes":TMPFS,"inodes":tmpfs::INODES,"free_inodes":mount.free_inodes,
        "used_bytes":mount.bytes,"maximum_root_physical_bytes":ROOT_CAP,
        "minimum_free_bytes":TMPFS-ROOT_CAP,"minimum_free_inodes":4096,
        "charged_within_memory_max":true}))
}

pub(super) fn preparation() -> Result<Bound> {
    let proof = Bound::new(
        "/var/lib/jetstreamer/horizon263-native-input-cold-v1/static-qualification.json",
        "422f6027e02f49c90ef88cb34591dd29dc713c7ee42b6bb4ccd900a6a3f64eae",
    );
    let check = proof.sealed()?;
    let packet_ref = binding(&check["input_packet"])?;
    let packet = packet_ref.sealed()?;
    let guard_plan = binding(&check["static_guard_plan"])?.sealed()?;
    let source = bootstrap_263_intake()?;
    let inputs = &check["inputs"];
    let guard = &check["static_guard_validation"];
    ensure!(
        check["schema"] == "foundation-epoch263-native-restore-static-qualification-v1"
            && check["epoch"] == 263
            && check["scratch_root"] == ROOT
            && check["tmpfs_source"] == "horizon263-native-cold"
            && check["tmpfs_bytes"] == TMPFS
            && check["tmpfs_inodes"] == 1_048_576
            && check["worker_cpus"] == CPUS
            && check["guard_cpu"] == GUARD_CPU
            && check["namespace_discarded"] == true
            && check["missing_first_guard_rejected"] == true
            && check["nonempty_root_rejected"] == true
            && check["wrong_epoch_guard_rejected"] == true
            && check["worker_execution"] == false
            && check["admission_authorized"] == false
            && check["publication_authorized"] == false
            && packet_ref.path == Path::new(INPUT)
            && packet["original_proofs"]["source.json"] == json!(source)
            && packet["custody_identity_verified"] == true
            && packet["snapshot_extracted"] == false
            && inputs["schema"] == "horizon263-sealed-input-validation-v1"
            && inputs["input_packet_sha256"] == packet_ref.sha256
            && inputs["bootstrap_slot"] == BOOTSTRAP_263_SLOT
            && inputs["measured_identities_accepted"] == true
            && inputs["worker_started"] == false
            && guard["schema"] == "horizon263-native-guard-static-validation-v1"
            && guard["validated"] == true
            && guard["plan_sha256"] == check["static_guard_plan"]["sha256"]
            && guard_plan["worker_root"] == ROOT
            && guard_plan["maximum_root_physical_bytes"] == ROOT_CAP
            && guard_plan["native_main"]["sha256"] == check["harness"]["sha256"],
        "epoch 263 restore differs from its sealed input and guard qualification"
    );
    for artifact in [&check["harness"], &check["guard"]] {
        binding(artifact)?.artifact()?;
    }
    let files = packet["files"]
        .as_array()
        .context("epoch 263 packet files")?;
    ensure!(files.len() == 3, "epoch 263 packet input count changed");
    for file in files {
        let path = Path::new(text(file, "path")?);
        let meta = fs::symlink_metadata(path)?;
        let expected = &file["identity"];
        ensure!(
            path.canonicalize()? == path
                && meta.is_file()
                && meta.uid() == 0
                && meta.gid() == 0
                && meta.mode() & 0o222 == 0
                && meta.nlink() == 1
                && meta.dev() == num(expected, "device")?
                && meta.ino() == num(expected, "inode")?
                && meta.len() == num(expected, "bytes")?
                && expected["mtime"] == json!(meta.mtime())
                && expected["mtime_nsec"] == json!(meta.mtime_nsec())
                && expected["ctime"] == json!(meta.ctime())
                && expected["ctime_nsec"] == json!(meta.ctime_nsec()),
            "epoch 263 readonly input identity changed: {}",
            path.display()
        );
    }
    Ok(proof)
}
