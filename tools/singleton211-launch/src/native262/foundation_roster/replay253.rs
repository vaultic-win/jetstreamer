//! Price epoch 253 using its regional singleton preflight and production namespace.
use super::replay256::guard_floor;
use super::*;
#[path = "full_singleton_dispatch.rs"]
pub(super) mod dispatch;

const STATE: &str = "/var/lib/jetstreamer/horizon253-full-replay-runtime-v1";
const DEPLOY: &str = "/var/lib/jetstreamer/horizon253-singleton-dispatch-v2";
const RUNNER: &str =
    "/var/lib/jetstreamer/horizon253-singleton-dispatch-v2/horizon-epoch253-singleton";
const GUARD_SERVICE: &str = "horizon-253-singleton-protective-v1.service";
const TIMER: &str = "horizon-253-singleton-protective-v1.timer";
const GUARD_CPU_PROPERTY: &str = "AllowedCPUs=8";
const RELEASE_SCHEMA: &str = "foundation-epoch253-guard-release-v1";
const ADMISSION_SCHEMA: &str = "foundation-epoch253-full-replay-admission-v1";
pub(super) const CPUS: &str = "8-15";
pub(super) const EXCLUSIVE: &str = "8-15,72-79";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch253-full-replay-roster-binding-v1";
const EPOCH: u64 = 253;
pub(super) const UNIT: &str = "horizon-qualify-253-singleton-v1.service";
pub(super) const GUARD: &str = "horizon-253-singleton-protective-v1";
pub(super) const PROFILE_SHA: &str =
    "7472f477c0838fe5afe28fe27bce0d99b9da7afc807a2d93aeab5e35fdc2dcfb";
pub(super) const REGISTRATION: ReplayRegistration = ReplayRegistration {
    epoch: EPOCH,
    unit: UNIT,
    receipt: (
        "/var/lib/jetstreamer/horizon253-full-replay-runtime-v1/cadence-registration.json",
        "",
    ),
    schema: "foundation-epoch253-replay-cadence-registration-v1",
    node_key: "node",
    receipt_disk: DISK_RECEIPTS,
};
pub(super) const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1";
const HANDOFF: (&str, &str) = (
    "/var/lib/jetstreamer/horizon253-full-replay-runtime-v1/preparation.json",
    "a3812443e5aee3b066d6089606bf5acaa489b4728021bf46f91d9d6349ad0a84",
);
const CAP: u64 = 506_191_984_640;
const MEMORY: u64 = 128_000_000_000;

fn check_previous_run() -> Result<()> {
    ensure!(
        fs::read_dir(Path::new(ROOT).join("state"))?
            .next()
            .is_none(),
        "epoch 253 has an unreconciled private run"
    );
    Ok(())
}

pub(super) fn quote() -> Result<FullReplayQuote> {
    let reference = Bound::new(HANDOFF.0, HANDOFF.1);
    let handoff = reference.sealed()?;
    let inputs = binding(&handoff["inputs"])?;
    let source = inputs.sealed()?;
    let profile_ref = binding(&handoff["profile"])?;
    let profile = profile_ref.sealed()?;
    let static_proof = binding(&source["prior_static_preflight"])?.sealed()?;
    let warmup = binding(&source["warmup_index"])?.sealed()?;
    let custody = binding(&static_proof["staged_bootstrap"])?.sealed()?;
    let ns = binding(&handoff["namespace"])?.sealed()?;
    let guard_plan = binding(&handoff["guard_plan"])?;
    let guard = guard_plan.sealed()?;
    let validation = binding(&handoff["guard_validation"])?.sealed()?;
    let capacity = &handoff["capacity_model"];
    ensure!(
        handoff["schema"] == "foundation-epoch253-full-static-handoff-v1"
            && handoff["epoch"] == EPOCH
            && handoff["admission_issued"] == false
            && handoff["publication_authorized"] == false
            && profile_ref.sha256 == PROFILE_SHA
            && profile["unit"] == UNIT
            && profile["worker_root"] == ROOT
            && profile["inputs"] == json!(inputs)
            && profile["allowed_cpus"] == CPUS
            && source["capacity_model"] == *capacity
            && capacity["working_tree_cap_bytes"] == CAP
            && capacity["producer_memory_max_bytes"] == MEMORY
            && capacity["receipt_reserve_bytes"] == DISK_RECEIPTS
            && capacity["guard_memory_max_bytes"] == 1u64 << 30
            && profile["maximum_root_physical_bytes"] == CAP
            && profile["maximum_memory_bytes"] == MEMORY
            && profile["readonly_bindings"] == source["readonly_bindings"]
            && static_proof["worker_started"] == false
            && static_proof["bootstrap_slot"] == 109_294_896
            && source["bootstrap"] == custody["snapshot"]
            && source["bootstrap"]["generation"] == 1638564437434808u64
            && source["terminal_checkpoint"] == static_proof["checkpoint"]
            && static_proof["checkpoint"]["slot"] == 109_727_021
            && static_proof["checkpoint"]["generation"] == 1638818595616653u64
            && warmup["present"] == 962
            && warmup["skipped"] == 141
            && source["node"] == static_proof["node"]
            && source["worker"] == static_proof["qualified_worker"]
            && ns["profile"] == json!(profile_ref)
            && ns["worker_started"] == false
            && ns["private_state_writable"] == true
            && ns["host_guard_sees_empty_placeholders"] == true
            && guard["unit"] == UNIT
            && guard["worker_root"] == ROOT
            && guard["maximum_root_physical_bytes"] == CAP
            && validation["validated"] == true
            && validation["producer_signaled"] == false
            && validation["plan_sha256"] == guard_plan.sha256,
        "epoch 253 regional source, custody, namespace or guard changed"
    );
    for key in ["node", "worker"] {
        binding(&source[key])?.artifact()?;
    }
    binding(&profile["guard"])?.artifact()?;
    binding(&source["manifest"])?.sealed()?;
    let overrides = binding(&source["slot_ranges_override"])?.sealed()?;
    let index_rows = overrides["entries"]
        .as_array()
        .context("regional raw indexes")?;
    let mounts = profile["readonly_bindings"]
        .as_array()
        .context("projected inputs")?;
    ensure!(
        mounts.len() == 4 && index_rows.len() == 2,
        "epoch 253 input count changed"
    );
    for row in mounts {
        let path = Path::new(text(row, "path")?);
        let (dev, ino, bytes, _, mode, _, mt, ns_mt, ct, ns_ct) = identity(path)?;
        ensure!(
            row["device"] == dev
                && row["inode"] == ino
                && row["bytes"] == bytes
                && row["mtime_ns"].as_i64().map(i128::from)
                    == Some(i128::from(mt) * 1_000_000_000 + i128::from(ns_mt))
                && row["ctime_ns"].as_i64().map(i128::from)
                    == Some(i128::from(ct) * 1_000_000_000 + i128::from(ns_ct))
                && mode & 0o022 == 0,
            "changed local 253 input {}",
            path.display()
        );
    }
    ensure!(
        mounts[0]["sha256"] == source["bootstrap"]["sha256"]
            && mounts[0]["bytes"] == 14_264_938_619u64,
        "253 held bootstrap differs"
    );
    for index in index_rows {
        Bound::new(text(index, "path")?, text(index, "sha256")?).artifact()?;
    }
    // The retained compact indices are owned by the producer UID. Their inode
    // metadata and complete hashes are qualified before read-only projection.
    for row in &mounts[1..] {
        let path = Path::new(text(row, "path")?);
        let before = identity(path)?;
        ensure!(path.canonicalize()? == path && before.2 < 32 << 20
            && hash(path)? == text(row, "sha256")? && identity(path)? == before,
            "epoch 253 projected index or genesis changed");
    }
    Ok(FullReplayQuote {
        epoch: EPOCH,
        reference,
        inputs,
        working_disk: CAP,
        producer_memory: MEMORY,
    })
}

#[cfg(test)]
mod qualification {
    #[test]
    #[ignore = "requires the sealed Foundation epoch 253 inputs"]
    fn sealed_regional_inputs_and_guard() {
        super::quote().expect("epoch 253 source and namespace");
    }
}
