//! Price the next private epoch 266 window while its GCS access is unavailable.
use super::*;

pub(super) const CPUS: &str = "56-63";
pub(super) const EXCLUSIVE_CPUS: &str = "56-63,120-127";
pub(super) const GUARD_CPU: u64 = 120;
pub(super) const BOOTSTRAP: u64 = 114_995_346;
pub(super) const TERMINAL: u64 = 115_002_263;
pub(super) const SNAPSHOT_BYTES: u64 = 15_897_994_428;
pub(super) const RETAINED_BOOTSTRAP: u64 = 114_988_960;
const RETAINED_SNAPSHOT_BYTES: u64 = 15_874_347_369;
pub(super) const OVERLAP_CPU: &str = "9";
pub(super) const OVERLAP_EXCLUSIVE: &str = "9,73";
pub(super) const OVERLAP_MEMORY: u64 = 2 << 30;
pub(super) const OVERLAP_RECEIPTS: u64 = 16 << 20;
pub(super) const OVERLAP_UNIT: &str = "foundation-266-bridge-overlap-v1.service";
pub(super) const EXTENSION_OVERLAP_UNIT: &str = "foundation-266-extension-overlap-v1.service";
pub(super) const NEXT_EXTENSION_OVERLAP_UNIT: &str = "foundation-266-115013869-overlap-v1.service";
pub(super) const SUCCESSOR_OVERLAP_UNIT: &str = "foundation-266-115021104-overlap-v1.service";
pub(super) const SUCCESSOR_OVERLAP_MEMORY: u64 = 3 << 30;
pub(super) const OVERLAP_115028054_UNIT: &str = "foundation-266-115028054-overlap-v1.service";
pub(super) const OVERLAP_115028054_MEMORY: u64 = 4 << 30;
const OVERLAP_115028054_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115028054-overlap-production-v1/launch.json";
const OVERLAP_115028054_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115028054-overlap-tools-v1/acceptance.json";
pub(super) const OVERLAP_115034707_UNIT: &str = "foundation-266-115034707-overlap-v1.service";
pub(super) const OVERLAP_115034707_MEMORY: u64 = 4 << 30;
const OVERLAP_115034707_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115034707-overlap-production-v1/launch.json";
const OVERLAP_115034707_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115034707-overlap-tools-v1/acceptance.json";
pub(super) const OVERLAP_115040225_UNIT: &str = "foundation-266-115040225-overlap-v1.service";
pub(super) const OVERLAP_115040225_MEMORY: u64 = 4 << 30;
const OVERLAP_115040225_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115040225-overlap-production-v1/launch.json";
const OVERLAP_115040225_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115040225-overlap-tools-v1/acceptance.json";
pub(super) const OVERLAP_115046201_UNIT: &str = "foundation-266-115046201-overlap-v1.service";
pub(super) const OVERLAP_115046201_MEMORY: u64 = 5 << 30;
const OVERLAP_115046201_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115046201-overlap-production-v1/launch.json";
const OVERLAP_115046201_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115046201-overlap-tools-v1/acceptance.json";
pub(super) const OVERLAP_115052244_UNIT: &str = "foundation-266-115052244-overlap-v1.service";
pub(super) const OVERLAP_115052244_MEMORY: u64 = 5 << 30;
const OVERLAP_115052244_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115052244-overlap-production-v1/launch.json";
const OVERLAP_115052244_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115052244-overlap-tools-v1/acceptance.json";
pub(super) const OVERLAP_115057217_UNIT: &str = "foundation-266-115057217-overlap-v1.service";
pub(super) const OVERLAP_115057217_MEMORY: u64 = 8 << 30;
const OVERLAP_115057217_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115057217-overlap-production-v1/launch.json";
const OVERLAP_115057217_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115057217-overlap-tools-v1/acceptance.json";

pub(super) const OVERLAP_115063169_UNIT: &str = "foundation-266-115063169-overlap-v1.service";
pub(super) const OVERLAP_115063169_MEMORY: u64 = 8 << 30;
const OVERLAP_115063169_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115063169-overlap-production-v1/launch.json";
const OVERLAP_115063169_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115063169-overlap-tools-v1/acceptance.json";

const EXTENSION_OVERLAP_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-extension-overlap-production-v1/launch.json";
const NEXT_OVERLAP_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115013869-overlap-production-v1/launch.json";
const NEXT_OVERLAP_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115013869-overlap-tools-v1/acceptance.json";
const SUCCESSOR_OVERLAP_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-window-115021104-overlap-production-v1/launch.json";
const SUCCESSOR_OVERLAP_TOOL: &str =
    "/var/lib/jetstreamer/horizon266-window-115021104-overlap-tools-v1/acceptance.json";
const OVERLAP_TOOL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-bridge-overlap-compare-v1/acceptance.json",
    "cd88aae818069fde2f4f697c364b280b555ff262747bc9ca00e923347e26e406",
);
const EXTENSION_OVERLAP_TOOL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-115008107-extension-fleet-v1/acceptance.json",
    "451bac18ad36779c892f4148f28ad9270548888ecbcb944994e556b5ad1d010b",
);

fn require_overlap_idle(n: &mut Native, name: &str) -> Result<()> {
    let unit = n.show_fields(name, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        unit["ActiveState"] == "inactive"
            && unit["MainPID"] == "0"
            && unit["ControlGroup"] == ""
            && unit["Job"] == "",
        "epoch 266 overlap already has a live owner: {name}"
    );
    Ok(())
}

pub(super) fn bridge_overlap_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &BRIDGE_115002263, None)?
        .context("epoch 266 bridge overlap needs its verified terminal and drained guard")
}

pub(super) fn bridge_overlap_evidence(n: &mut Native, bridge: &Bound) -> Result<Value> {
    ensure!(
        &bridge_overlap_input(n)? == bridge,
        "epoch 266 bridge terminal changed during overlap fit"
    );
    let release = Bound::new(OVERLAP_TOOL.0, OVERLAP_TOOL.1);
    let qualification = release.sealed()?;
    let image = binding(&qualification["image"])?;
    let retained = binding(&qualification["original_drain"])?;
    require_overlap_idle(n, OVERLAP_UNIT)?;
    ensure!(
        qualification["schema"] == "foundation-epoch266-bridge-overlap-tool-qualification-v1"
            && qualification["retained_window_test_passed"] == true
            && qualification["retained_window_slots"] == 6386
            && qualification["publication_authorized"] == false,
        "epoch 266 overlap qualification changed"
    );
    ensure!(
        focused::window_266_drained(n, &WINDOW_114995346, None)?.as_ref() == Some(&retained),
        "epoch 266 retained overlap drain changed"
    );
    image.artifact()?;
    Ok(json!({
        "unit": OVERLAP_UNIT, "release": release, "retained_drain": retained,
        "bridge_drain": bridge, "image": image,
        "argv": [image.path, "compare-266-bridge-overlap", bridge.sha256],
        "first_slot": RETAINED_BOOTSTRAP + 1, "last_slot": BOOTSTRAP,
        "memory_max_bytes": OVERLAP_MEMORY, "receipt_bytes": OVERLAP_RECEIPTS,
        "archive_copy_bytes": 0, "publication_authorized": false,
    }))
}

pub(super) fn extension_overlap_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115008107, None)?
        .context("epoch 266 extension overlap needs its verified terminal and drained guard")
}

pub(super) fn extension_overlap_evidence(n: &mut Native, extension: &Bound) -> Result<Value> {
    ensure!(
        &extension_overlap_input(n)? == extension,
        "epoch 266 extension terminal changed during overlap fit"
    );
    require_overlap_idle(n, EXTENSION_OVERLAP_UNIT)?;
    let bridge = bridge_overlap_input(n)?;
    let extension_terminal = binding(&extension.sealed()?["native_terminal"])?.sealed()?;
    let bridge_terminal = binding(&bridge.sealed()?["native_terminal"])?.sealed()?;
    let release = Bound::new(EXTENSION_OVERLAP_TOOL.0, EXTENSION_OVERLAP_TOOL.1);
    let qualification = release.sealed()?;
    let image = binding(&qualification["collector"])?;
    ensure!(
        qualification["schema"] == "foundation-epoch266-retained-bootstrap-extension-fleet-release-v1"
            && qualification["publication_authorized"] == false
            && extension_terminal["bootstrap_checkpoint"] == bridge_terminal["bootstrap_checkpoint"]
            && extension_terminal["last_slot"] == EXTENSION_115008107.last
            && bridge_terminal["last_slot"] == TERMINAL,
        "epoch 266 extension overlap inputs differ from the verified bridge and release"
    );
    image.artifact()?;
    Ok(json!({
        "unit":EXTENSION_OVERLAP_UNIT,"release":release,"image":image,
        "bridge_drain":bridge,"extension_drain":extension,
        "bridge_archive":bridge_terminal["archive"],"extension_archive":extension_terminal["archive"],
        "bridge_manifest":bridge_terminal["segment_manifest"],"extension_manifest":extension_terminal["segment_manifest"],
        "argv":[image.path,"compare-266-extension-overlap",extension.sha256],
        "first_slot":RETAINED_BOOTSTRAP + 1,"last_slot":TERMINAL,
        "slot_count":TERMINAL - RETAINED_BOOTSTRAP,
        "memory_max_bytes":OVERLAP_MEMORY,"receipt_bytes":OVERLAP_RECEIPTS,
        "archive_copy_bytes":0,"publication_authorized":false,
    }))
}

pub(super) fn next_extension_overlap_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115013869, None)?
        .context("epoch 266 115013869 overlap needs its verified terminal and drained guard")
}

pub(super) fn successor_overlap_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115021104, None)?
        .context("epoch 266 115021104 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115028054_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115028054, None)?
        .context("epoch 266 115028054 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115034707_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115034707, None)?
        .context("epoch 266 115034707 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115040225_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115040225, None)?
        .context("epoch 266 115040225 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115046201_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115046201, None)?
        .context("epoch 266 115046201 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115052244_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115052244, None)?
        .context("epoch 266 115052244 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115057217_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115057217, None)?
        .context("epoch 266 115057217 overlap needs its verified terminal and drained guard")
}

pub(super) fn overlap_115063169_input(n: &mut Native) -> Result<Bound> {
    focused::window_266_drained(n, &EXTENSION_115063169, None)?
        .context("epoch 266 115063169 overlap needs its verified terminal and drained guard")
}

struct RetainedOverlap {
    current: &'static focused::Focused,
    previous: &'static focused::Focused,
    unit: &'static str,
    acceptance: &'static str,
    qualification_schema: &'static str,
    command: &'static str,
    memory: u64,
}

fn retained_overlap_evidence(n: &mut Native, current: &Bound, scope: RetainedOverlap) -> Result<Value> {
    ensure!(
        focused::window_266_drained(n, scope.current, None)?.as_ref() == Some(current),
        "epoch 266 current terminal changed"
    );
    require_overlap_idle(n, scope.unit)?;
    let previous = focused::window_266_drained(n, scope.previous, None)?
        .context("epoch 266 preceding overlap archive no longer has its verified drain")?;
    let current_terminal = binding(&current.sealed()?["native_terminal"])?.sealed()?;
    let previous_terminal = binding(&previous.sealed()?["native_terminal"])?.sealed()?;
    let path = Path::new(scope.acceptance);
    trusted_parents(path)?;
    let release = Bound::new(path, hash(path)?);
    let qualification = release.sealed()?;
    let image = binding(&qualification["image"])?;
    ensure!(
        qualification["schema"] == scope.qualification_schema
            && qualification["previous_drain"] == json!(previous)
            && qualification["shared_positions"] == scope.previous.last - RETAINED_BOOTSTRAP
            && qualification["missing_terminal_refused"] == true
            && qualification["publication_authorized"] == false
            && current_terminal["last_slot"] == scope.current.last
            && previous_terminal["last_slot"] == scope.previous.last
            && current_terminal["bootstrap_checkpoint"] == previous_terminal["bootstrap_checkpoint"],
        "epoch 266 overlap inputs differ from the sealed tool and predecessor"
    );
    image.artifact()?;
    Ok(json!({
        "unit":scope.unit,"release":release,"image":image,
        "previous_drain":previous,"current_drain":current,
        "previous_archive":previous_terminal["archive"],"current_archive":current_terminal["archive"],
        "previous_manifest":previous_terminal["segment_manifest"],"current_manifest":current_terminal["segment_manifest"],
        "argv":[image.path,scope.command,current.sha256],
        "first_slot":RETAINED_BOOTSTRAP + 1,"last_slot":scope.previous.last,
        "slot_count":scope.previous.last - RETAINED_BOOTSTRAP,
        "memory_max_bytes":scope.memory,"receipt_bytes":OVERLAP_RECEIPTS,
        "archive_copy_bytes":0,"publication_authorized":false,
    }))
}

pub(super) fn next_extension_overlap_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115013869, previous: &EXTENSION_115008107,
        unit: NEXT_EXTENSION_OVERLAP_UNIT, acceptance: NEXT_OVERLAP_TOOL,
        qualification_schema: "foundation-epoch266-115013869-overlap-tool-qualification-v1",
        command: "compare-266-115013869-overlap", memory: OVERLAP_MEMORY,
    })
}

pub(super) fn successor_overlap_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115021104, previous: &EXTENSION_115013869,
        unit: SUCCESSOR_OVERLAP_UNIT, acceptance: SUCCESSOR_OVERLAP_TOOL,
        qualification_schema: "foundation-epoch266-115021104-overlap-tool-qualification-v1",
        command: "compare-266-115021104-overlap", memory: SUCCESSOR_OVERLAP_MEMORY,
    })
}

pub(super) fn overlap_115028054_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115028054,
        previous: &EXTENSION_115021104,
        unit: OVERLAP_115028054_UNIT,
        acceptance: OVERLAP_115028054_TOOL,
        qualification_schema: "foundation-epoch266-115028054-overlap-tool-qualification-v1",
        command: "compare-266-115028054-overlap",
        memory: OVERLAP_115028054_MEMORY,
    })
}

pub(super) fn overlap_115034707_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115034707,
        previous: &EXTENSION_115028054,
        unit: OVERLAP_115034707_UNIT,
        acceptance: OVERLAP_115034707_TOOL,
        qualification_schema: "foundation-epoch266-115034707-overlap-tool-qualification-v1",
        command: "compare-266-115034707-overlap",
        memory: OVERLAP_115034707_MEMORY,
    })
}

pub(super) fn overlap_115040225_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115040225,
        previous: &EXTENSION_115034707,
        unit: OVERLAP_115040225_UNIT,
        acceptance: OVERLAP_115040225_TOOL,
        qualification_schema: "foundation-epoch266-115040225-overlap-tool-qualification-v1",
        command: "compare-266-115040225-overlap",
        memory: OVERLAP_115040225_MEMORY,
    })
}

pub(super) fn overlap_115046201_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115046201,
        previous: &EXTENSION_115040225,
        unit: OVERLAP_115046201_UNIT,
        acceptance: OVERLAP_115046201_TOOL,
        qualification_schema: "foundation-epoch266-115046201-overlap-tool-qualification-v1",
        command: "compare-266-115046201-overlap",
        memory: OVERLAP_115046201_MEMORY,
    })
}

pub(super) fn overlap_115052244_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115052244,
        previous: &EXTENSION_115046201,
        unit: OVERLAP_115052244_UNIT,
        acceptance: OVERLAP_115052244_TOOL,
        qualification_schema: "foundation-epoch266-115052244-overlap-tool-qualification-v1",
        command: "compare-266-115052244-overlap",
        memory: OVERLAP_115052244_MEMORY,
    })
}

pub(super) fn overlap_115057217_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115057217,
        previous: &EXTENSION_115052244,
        unit: OVERLAP_115057217_UNIT,
        acceptance: OVERLAP_115057217_TOOL,
        qualification_schema: "foundation-epoch266-115057217-overlap-tool-qualification-v1",
        command: "compare-266-115057217-overlap",
        memory: OVERLAP_115057217_MEMORY,
    })
}

pub(super) fn overlap_115063169_evidence(n: &mut Native, current: &Bound) -> Result<Value> {
    retained_overlap_evidence(n, current, RetainedOverlap {
        current: &EXTENSION_115063169,
        previous: &EXTENSION_115057217,
        unit: OVERLAP_115063169_UNIT,
        acceptance: OVERLAP_115063169_TOOL,
        qualification_schema: "foundation-epoch266-115063169-overlap-tool-qualification-v1",
        command: "compare-266-115063169-overlap",
        memory: OVERLAP_115063169_MEMORY,
    })
}

pub(super) const RETAINED_OVERLAP_UNIT: &str =
    "qa-foundation-266-115107409-retained-overlap-comparison-v1.service";
pub(super) const RETAINED_OVERLAP_CPUS: &str = "40-43";
pub(super) const RETAINED_OVERLAP_EXCLUSIVE: &str = "40-43,104-107";
pub(super) const RETAINED_OVERLAP_DISK: u64 = 64 << 20;
const RETAINED_OVERLAP_MEMORY: u64 = 16 << 30;

pub(super) fn active_retained_overlap(n: &mut Native) -> Result<AuxiliaryOwner> {
    let stage = Path::new("/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v2/overlap-comparison-v1");
    let path = stage.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    let fit = admission.sealed()?;
    let image = binding(&fit["image"])?;
    image.artifact()?;
    let owner = n.show_fields(RETAINED_OVERLAP_UNIT, &format!("{OWNER_FIELDS},LimitFSIZE"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, RETAINED_OVERLAP_UNIT, iid, RETAINED_OVERLAP_MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let terminal = binding(&fit["producer"])?;
    let verification = binding(&fit["verification"])?;
    let expected = [
        image.path.to_str().context("retained overlap executable path")?,
        "compare-266-115107409-retained-overlap", &terminal.sha256, &verification.sha256,
    ].join("\0") + "\0";
    ensure!(
        admission.path == stage.join("admission.json")
            && fit["schema"] == "foundation-epoch266-115107409-overlap-comparison-admission-v1"
            && fit["publication_authorized"] == false
            && fit["disk_bytes"] == RETAINED_OVERLAP_DISK
            && fit["memory_bytes"] == RETAINED_OVERLAP_MEMORY
            && fit["cpus"] == json!([40, 41, 42, 43])
            && terminal.sha256 == "333b0c2ee37a9aeb53752ec9bee6d84bb631f7935446ef1467aa5260d2a7c733"
            && verification.sha256 == "8d8be7eea4d90d4df140af851acbc89ec640ce0bfa419120391dd90274dc2c4c"
            && terminal.sealed()?["guard_drained"] == true
            && verification.sealed()?["positions"] == 44_240
            && owner["AllowedCPUs"] == RETAINED_OVERLAP_CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup", "MemoryMax", "MemorySwapMax"]
                .into_iter().all(|key| owner[key] == registration["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 266 retained comparison changed its exact reader, inputs or resource scope"
    );
    Ok(AuxiliaryOwner { launch, owner, memory, ticks })
}

pub(super) fn active_extension_overlap(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    let (launch_path, memory_cap) = match unit {
        EXTENSION_OVERLAP_UNIT => (EXTENSION_OVERLAP_LAUNCH, OVERLAP_MEMORY),
        NEXT_EXTENSION_OVERLAP_UNIT => (NEXT_OVERLAP_LAUNCH, OVERLAP_MEMORY),
        SUCCESSOR_OVERLAP_UNIT => (SUCCESSOR_OVERLAP_LAUNCH, SUCCESSOR_OVERLAP_MEMORY),
        OVERLAP_115028054_UNIT => (OVERLAP_115028054_LAUNCH, OVERLAP_115028054_MEMORY),
        OVERLAP_115034707_UNIT => (OVERLAP_115034707_LAUNCH, OVERLAP_115034707_MEMORY),
        OVERLAP_115040225_UNIT => (OVERLAP_115040225_LAUNCH, OVERLAP_115040225_MEMORY),
        OVERLAP_115046201_UNIT => (OVERLAP_115046201_LAUNCH, OVERLAP_115046201_MEMORY),
        OVERLAP_115052244_UNIT => (OVERLAP_115052244_LAUNCH, OVERLAP_115052244_MEMORY),
        OVERLAP_115057217_UNIT => (OVERLAP_115057217_LAUNCH, OVERLAP_115057217_MEMORY),
        OVERLAP_115063169_UNIT => (OVERLAP_115063169_LAUNCH, OVERLAP_115063169_MEMORY),
        _ => bail!("foreign epoch 266 extension overlap unit"),
    };
    let launch_path = Path::new(launch_path);
    let owner = n.show_fields(unit, &format!("{OWNER_FIELDS},LimitFSIZE"))?;
    trusted_parents(launch_path)?;
    let launch = Bound::new(launch_path, hash(launch_path)?);
    let registration = launch.sealed()?;
    let fit = binding(&registration["roster"])?.sealed()?;
    let scope = &fit["epoch266_extension_overlap_quote"];
    let planned = &registration["owner"];
    let image = binding(&scope["image"])?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let args = scope["argv"].as_array().context("epoch 266 overlap command")?
        .iter().map(|arg| arg.as_str().context("invalid overlap argument"))
        .collect::<Result<Vec<_>>>()?.join("\0") + "\0";
    let proc = PathBuf::from(format!("/proc/{pid}"));
    ensure!(
        registration["schema"] == "foundation-epoch266-extension-overlap-launch-v1"
            && registration["publication_authorized"] == false
            && registration["process_start_ticks"] == ticks
            && fit["schema"] == "foundation-epoch266-extension-overlap-roster-v1"
            && fit["capacity"]["fits"] == true
            && scope["unit"] == unit
            && scope["memory_max_bytes"] == memory_cap
            && fit["capacity"]["candidate_total_memory_bytes"] == memory_cap
            && scope["receipt_bytes"] == OVERLAP_RECEIPTS
            && owner["AllowedCPUs"] == OVERLAP_CPU
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter().all(|key| owner[key] == planned[key])
            && fs::read_link(proc.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == args.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 266 overlap launch image, receipt, or live allocation changed"
    );
    image.artifact()?;
    let memory = live::finite_owner(&owner, unit, text(&owner, "InvocationID")?, memory_cap)?;
    Ok(AuxiliaryOwner { launch, owner, memory, ticks })
}

const BRIDGE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-115002263-local-bridge-inputs-v1/source-window.json",
    "8cae98b7a332a6d10be23334ddacbfb38091506479b6e6bd50720c945d36a289",
);
const EXTENSION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114988961-115008107-static-inputs-v1/source-window.json",
    "9555485ea2724c4fb1ccff9c489cbbb50a6cd5d3af8cfa1c8882e4b8119a38fb",
);

pub(super) fn is_bridge(reference: &Bound) -> bool {
    reference.path == Path::new(BRIDGE.0) && reference.sha256 == BRIDGE.1
}

pub(super) fn bridge_source() -> Result<Bound> {
    let reference = Bound::new(BRIDGE.0, BRIDGE.1);
    let bridge = reference.sealed()?;
    let custody = binding(&bridge["bootstrap_custody"])?.sealed()?;
    let input = &custody["input"];
    let retained = &bridge["retained_bootstrap"];
    let snapshot = Path::new(text(retained, "path")?);
    let (device, inode, bytes, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) =
        identity(snapshot)?;
    let original_source = binding(&bridge["previous_window"])?;
    let extension = binding(&bridge["extension_window"])?.sealed()?;
    ensure!(
        bridge["schema"] == "foundation-epoch266-retained-bootstrap-bridge-source-v1"
            && bridge["epoch"] == 266
            && bridge["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && bridge["first_slot"] == RETAINED_BOOTSTRAP + 1
            && bridge["last_slot"] == TERMINAL
            && bridge["slot_positions"] == TERMINAL - RETAINED_BOOTSTRAP
            && bridge["replay_launch_authorized"] == false
            && bridge["publication_authorized"] == false
            && bridge["bootstrap_checkpoint"] == original_source.sealed()?["bootstrap_checkpoint"]
            && bridge["intermediate_checkpoint"] == extension["bootstrap_checkpoint"]
            && extension["source_metadata"] == json!(source()?)
            && custody["schema"] == "foundation-epoch266-next-window-bootstrap-private-custody-v1"
            && custody["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && custody["source_window"] == json!(original_source)
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_rechecked"] == true
            && input["path"] == retained["path"]
            && input["sha256"] == retained["sha256"]
            && input["generation"] == "1641767218592431"
            && retained["generation"] == input["generation"]
            && retained["bytes"] == RETAINED_SNAPSHOT_BYTES
            && input["bytes"] == bytes
            && bytes == RETAINED_SNAPSHOT_BYTES
            && input["device"] == device
            && input["inode"] == inode
            && input["mtime_ns"].as_i64() == Some(mtime * 1_000_000_000 + mtime_ns)
            && input["ctime_ns"].as_i64() == Some(ctime * 1_000_000_000 + ctime_ns)
            && uid == 0
            && mode & 0o222 == 0
            && links == 1,
        "epoch 266 retained bootstrap or sealed checkpoint chain changed"
    );
    Ok(reference)
}

pub(super) fn extension_source() -> Result<(Bound, Bound)> {
    let reference = Bound::new(EXTENSION.0, EXTENSION.1);
    let extension = reference.sealed()?;
    let bridge_ref = bridge_source()?;
    let bridge = bridge_ref.sealed()?;
    let previous = binding(&bridge["previous_window"])?;
    let evidence = binding(&extension["extension_checkpoint_evidence"])?.sealed()?;
    ensure!(
        extension["schema"] == "foundation-epoch266-retained-bootstrap-extension-source-v1"
            && extension["epoch"] == 266
            && extension["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && extension["first_slot"] == RETAINED_BOOTSTRAP + 1
            && extension["last_slot"] == EXTENSION_115008107.last
            && extension["slot_positions"] == EXTENSION_115008107.last - RETAINED_BOOTSTRAP
            && extension["retained_source_window"] == json!(bridge_ref)
            && extension["retained_bootstrap"] == bridge["retained_bootstrap"]
            && extension["bootstrap_custody"] == bridge["bootstrap_custody"]
            && extension["bootstrap_checkpoint"] == bridge["bootstrap_checkpoint"]
            && extension["terminal"] == evidence["terminal"]
            && extension["original_epoch_root_still_required"] == true
            && extension["publication_authorized"] == false,
        "epoch 266 extension source differs from the retained bootstrap and endpoint"
    );
    Ok((reference, previous))
}

pub(super) fn extension_predecessor(n: &mut Native) -> Result<Bound> {
    let (reference, _) = extension_source()?;
    let document = reference.sealed()?;
    let bridge_source = bridge_source()?;
    let previous = predecessor(n, &bridge_source)?;
    let bridge = bridge_overlap_input(n)?;
    let bridge_terminal = binding(&bridge.sealed()?["native_terminal"])?;
    let terminal = bridge_terminal.sealed()?;
    let retained = bridge_source.sealed()?;
    let overlap = binding(&document["previous_overlap"])?.sealed()?;
    let result = binding(&overlap["result"])?.sealed()?;
    ensure!(
        document["previous_terminal"] == json!(bridge_terminal)
            && document["intermediate_checkpoints"] == json!([
                retained["intermediate_checkpoint"], terminal["terminal_checkpoint"]
            ])
            && overlap["schema"] == "foundation-epoch266-retained-bootstrap-bridge-overlap-completion-v1"
            && overlap["compared_slots"] == BOOTSTRAP - RETAINED_BOOTSTRAP
            && overlap["publication_authorized"] == false
            && result["bridge_drain"] == json!(bridge)
            && result["normalized_sha256"] == overlap["normalized_sha256"],
        "epoch 266 extension requires the previous native checkpoints and overlap"
    );
    Ok(previous)
}

pub(super) fn source() -> Result<Bound> {
    let reference = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114995347-115002263-source-metadata-v1/source-metadata.json",
        "0832d4805fb81a7a82f3251332d989f67e826cbf325f6a171d3fe6b04aa95519",
    );
    let source = reference.sealed()?;
    let bootstrap = &source["bootstrap"];
    let terminal = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-next-window-cached-source-v1"
            && source["epoch"] == 266
            && source["first_slot"] == BOOTSTRAP + 1
            && source["last_slot"] == TERMINAL
            && source["positions"] == TERMINAL - BOOTSTRAP
            && source["gcs_metadata_refresh_required"] == true
            && source["snapshot_downloaded"] == false
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false
            && bootstrap["slot"] == BOOTSTRAP
            && bootstrap["generation"] == "1641767216635998"
            && bootstrap["size"] == SNAPSHOT_BYTES
            && terminal["slot"] == TERMINAL
            && terminal["generation"] == "1641767213574183",
        "epoch 266 cached source differs from the proposed window"
    );
    let rows = binding(&source["cached_hourly_inventory"])?.sealed()?;
    let rows = rows
        .as_array()
        .context("missing epoch 266 hourly inventory rows")?;
    for object in [bootstrap, terminal] {
        let bytes = num(object, "size")?.to_string();
        let count = rows
            .iter()
            .filter(|row| {
                let metadata = &row["metadata"];
                row["url"] == object["versioned_uri"]
                    && metadata["bucket"] == object["bucket"]
                    && metadata["name"] == object["name"]
                    && metadata["generation"] == object["generation"]
                    && metadata["size"] == bytes
                    && metadata["crc32c"] == object["crc32c_hash"]
                    && metadata["md5Hash"] == object["md5_hash"]
                    && metadata["etag"] == object["etag"]
            })
            .count();
        ensure!(
            count == 1,
            "epoch 266 source differs from its cached generation metadata"
        );
    }
    let request = binding(&source["rpc_request"])?.sealed()?;
    let response = binding(&source["rpc_response"])?.sealed()?;
    ensure!(
        request["method"] == "getBlock"
            && request["params"][0] == TERMINAL
            && request["params"][1]["commitment"] == "finalized"
            && response["id"] == request["id"]
            && response["result"]["blockhash"] == terminal["finalized_blockhash"],
        "epoch 266 terminal finalized witness changed"
    );
    Ok(reference)
}

pub(super) fn predecessor(n: &mut Native, source: &Bound) -> Result<Bound> {
    let drain = focused::window_266_drained(n, &WINDOW_114995346, None)?
        .context("epoch 266 preceding window has not drained")?;
    let terminal = binding(&drain.sealed()?["native_terminal"])?.sealed()?;
    let checkpoint = &terminal["terminal_checkpoint"];
    let document = source.sealed()?;
    if is_bridge(source) {
        let previous = focused::window_266_drained(n, &WINDOW_114988960, None)?
            .context("epoch 266 retained bootstrap predecessor has not drained")?;
        let prior_terminal = binding(&previous.sealed()?["native_terminal"])?.sealed()?;
        ensure!(
            *checkpoint == document["intermediate_checkpoint"]
                && prior_terminal["terminal_checkpoint"] == document["bootstrap_checkpoint"],
            "epoch 266 retained bootstrap or intermediate checkpoint changed"
        );
        return Ok(previous);
    }
    let bootstrap = &document["bootstrap"];
    ensure!(
        checkpoint["slot"] == BOOTSTRAP
            && checkpoint["slot_complete"] == true
            && checkpoint["accounts_hash"] == bootstrap["accounts_hash"]
            && checkpoint["last_blockhash"] == bootstrap["finalized_blockhash"],
        "epoch 266 preceding Bank does not match the proposed bootstrap"
    );
    Ok(drain)
}

pub(super) fn resources(source: &Bound) -> Result<(u64, u64)> {
    let window = &WINDOW_114995346;
    let receipts_and_tree = capacity::add(window.scratch_cap, window.receipt_disk)?;
    let snapshot = if is_bridge(source) {
        0
    } else {
        capacity::add(SNAPSHOT_BYTES, BOOTSTRAP_COPY_OVERHEAD)?
    };
    Ok((
        capacity::add(snapshot, receipts_and_tree)?,
        capacity::add(
            window.producer_memory,
            capacity::add(window.control_memory(), 1 << 30)?,
        )?,
    ))
}

pub(super) const NEXT_EXTENSION_LAST: u64 = 115_013_869;
pub(super) const EXTENSION_115021104_LAST: u64 = 115_021_104;
const EXTENSION_115021104_SOURCE: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115021104-static-inputs-v1/source-window.json";
const EXTENSION_115021104_SOURCE_SHA: &str = "a58642f699970d9e4f71637ed0cbd812496edd11fabc488c7c163a5c765ff246";
pub(super) const EXTENSION_115028054_LAST: u64 = 115_028_054;
const EXTENSION_115028054_SOURCE: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115028054-static-inputs-v1/source-window.json";
const EXTENSION_115028054_SOURCE_SHA: &str = "052511df0cb44390e6e0408b8c53a32d6921d9990124c2c0f063ac911c117b80";
const SUCCESSOR_OVERLAP_COMPLETION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-115021104-overlap-production-v1/completion.json",
    "5acf6ea2dfdee7610c6b4c41aed110c5e56ce976803755660a5e6eee7aed76e5",
);
const NEXT_OVERLAP_COMPLETION: &str =
    "/var/lib/jetstreamer/horizon266-window-115013869-overlap-production-v1/completion.json";
const NEXT_EXTENSION_SOURCE: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115013869-static-inputs-v1/source-window.json";
const OVERLAP_COMPLETION: &str =
    "/var/lib/jetstreamer/horizon266-extension-overlap-production-v1/completion.json";

pub(super) fn next_extension_source() -> Result<Bound> {
    let path = Path::new(NEXT_EXTENSION_SOURCE);
    trusted_parents(path)?;
    let source = Bound::new(path, hash(path)?);
    source.sealed()?;
    Ok(source)
}

pub(super) fn extension_115021104_source() -> Bound {
    Bound::new(EXTENSION_115021104_SOURCE, EXTENSION_115021104_SOURCE_SHA)
}

pub(super) fn extension_115021104_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, NEXT_EXTENSION_OVERLAP_UNIT)?;
    let drain = next_extension_overlap_input(n)?;
    let source = extension_115021104_source().sealed()?;
    let previous = next_extension_source()?;
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = binding(&source["previous_overlap"])?;
    ensure!(overlap.path == Path::new(NEXT_OVERLAP_COMPLETION),
        "epoch 266 successor does not bind the exact overlap completion");
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(NEXT_OVERLAP_LAUNCH),
        "epoch 266 successor overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let checkpoint = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115021104-source-v1"
            && source["last_slot"] == EXTENSION_115021104_LAST
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115013869-overlap-completion-v1"
            && completion["compared_slots"] == EXTENSION_115008107.last - RETAINED_BOOTSTRAP
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == NEXT_EXTENSION_OVERLAP_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115021104_LAST
            && checkpoint["generation"] == "1641767227427023"
            && checkpoint["accounts_hash"] == "7DLvNhGzDpx9Hn2pLCDoHrBVxKjcbcbofB8rGt8aD1cW"
            && checkpoint["finalized_blockhash"] == "9s7QCuWefayTZw6SPLt6qKsGmN3iLEHTeeMWV9wqBKuY"
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 successor turnover differs from the verified 115013869 overlap"
    );
    Ok(drain)
}

pub(super) fn extension_115028054_source() -> Bound {
    Bound::new(EXTENSION_115028054_SOURCE, EXTENSION_115028054_SOURCE_SHA)
}

pub(super) fn extension_115028054_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, SUCCESSOR_OVERLAP_UNIT)?;
    let drain = successor_overlap_input(n)?;
    let source = extension_115028054_source().sealed()?;
    let previous = extension_115021104_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;

    let overlap = Bound::new(SUCCESSOR_OVERLAP_COMPLETION.0, SUCCESSOR_OVERLAP_COMPLETION.1);
    ensure!(
        source["previous_overlap"] == json!(overlap),
        "epoch 266 115028054 source does not bind the exact overlap completion"
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(
        launch.path == Path::new(SUCCESSOR_OVERLAP_LAUNCH),
        "epoch 266 115021104 overlap launch changed"
    );
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115013869.last - RETAINED_BOOTSTRAP;
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    let mut interim = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    interim.push(prior_checkpoint.clone());
    let checkpoint = &source["terminal"];

    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115028054-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115028054_LAST
            && source["slot_positions"] == EXTENSION_115028054_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115021104_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(interim)
            && prior_checkpoint["slot"] == EXTENSION_115021104_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115021104-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == SUCCESSOR_OVERLAP_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115021104-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115013869.last
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115028054_LAST
            && checkpoint["generation"] == "1641767226239013"
            && checkpoint["accounts_hash"] == "2CN83zaBHyFn6NKwXovnvHJNstYg5hi1wFhWFf6C9ZJ3"
            && checkpoint["finalized_blockhash"] == "CFzohmTnBMzvLnE4A39ELaW9LoHia3GCVHt4uJRAZiop"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115028054 turnover differs from the verified 115021104 overlap"
    );
    Ok(drain)
}

pub(super) fn next_extension_predecessor(n: &mut Native, source: &Bound) -> Result<Bound> {
    ensure!(
        &next_extension_source()? == source,
        "epoch 266 extension source custody changed"
    );
    require_overlap_idle(n, EXTENSION_OVERLAP_UNIT)?;
    let drain = extension_overlap_input(n)?;
    let record = source.sealed()?;
    let previous = Bound::new(EXTENSION.0, EXTENSION.1);
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let configured_overlap = binding(&record["previous_overlap"])?;
    ensure!(
        configured_overlap.path == Path::new(OVERLAP_COMPLETION),
        "epoch 266 extension does not bind the exact overlap"
    );
    let completion = configured_overlap.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let mut interim = prior["intermediate_checkpoints"].as_array()
        .context("missing prior epoch 266 intermediate checkpoints")?.clone();
    interim.push(terminal["terminal_checkpoint"].clone());
    let checkpoint = &record["terminal"];
    ensure!(
        record["schema"] == "foundation-epoch266-retained-bootstrap-extension-115013869-source-v1"
            && record["epoch"] == 266
            && record["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && record["first_slot"] == RETAINED_BOOTSTRAP + 1
            && record["last_slot"] == NEXT_EXTENSION_LAST
            && record["slot_positions"] == NEXT_EXTENSION_LAST - RETAINED_BOOTSTRAP
            && record["predecessor_source"] == json!(previous)
            && record["previous_drain"] == json!(drain)
            && record["previous_terminal"] == json!(native)
            && record["bootstrap_custody"] == prior["bootstrap_custody"]
            && record["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && record["retained_bootstrap"] == prior["retained_bootstrap"]
            && record["intermediate_checkpoints"] == json!(interim)
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-extension-overlap-completion-v1"
            && completion["compared_slots"] == TERMINAL - RETAINED_BOOTSTRAP
            && completion["publication_authorized"] == false
            && compared["extension_drain"] == json!(drain)
            && compared["extension_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == NEXT_EXTENSION_LAST
            && checkpoint["generation"] == "1641767208346237"
            && checkpoint["accounts_hash"] == "AkwU15QTVV3SPLkY4d2Vhv8TUo9JwVm5uWnAbqZxRq7N"
            && checkpoint["finalized_blockhash"] == "7SN26rrs9vCKeZZjtmBvuxG4GzTREz4aXFpkrA1bQhPF"
            && record["original_epoch_root_still_required"] == true
            && record["replay_launch_authorized"] == false
            && record["publication_authorized"] == false,
        "epoch 266 extension turnover differs from its retained source and overlap"
    );
    bridge_source()?;
    Ok(drain)
}


pub(super) const EXTENSION_115034707_LAST: u64 = 115_034_707;

pub(super) fn extension_115034707_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114988961-115034707-static-inputs-v1/source-window.json",
        "5b162c07b67863433506d59c744effc7ad8c0ff42928fe163721b5db7284e324",
    )
}

pub(super) fn extension_115034707_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115028054_UNIT)?;
    let drain = overlap_115028054_input(n)?;
    let source = extension_115034707_source().sealed()?;
    let previous = extension_115028054_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115028054-overlap-production-v1/completion.json",
        "bb0b95a2fc243eec48400208c3b68a5e44264abcbf5d361ea58dd212cd412845",
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(OVERLAP_115028054_LAUNCH),
        "epoch 266 115028054 overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115021104_LAST - RETAINED_BOOTSTRAP;
    let mut checkpoints = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    checkpoints.push(prior_checkpoint.clone());
    let checkpoint = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115034707-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115034707_LAST
            && source["slot_positions"] == EXTENSION_115034707_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115028054_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["previous_overlap"] == json!(overlap)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(checkpoints)
            && prior_checkpoint["slot"] == EXTENSION_115028054_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115028054-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == OVERLAP_115028054_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115028054-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115021104_LAST
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115034707_LAST
            && checkpoint["generation"] == "1641767222547828"
            && checkpoint["accounts_hash"] == "BqzFyofZnK3d4qCC66QmyUMXK4M5pa4jdUGbKgB4bDa3"
            && checkpoint["finalized_blockhash"] == "CMuXMxiLpwyopf2eMcsHDD4rgj4BpGcGwB1sJfsqCmZy"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115034707 turnover differs from the verified 115028054 overlap"
    );
    Ok(drain)
}

pub(super) const EXTENSION_115040225_LAST: u64 = 115_040_225;

pub(super) fn extension_115040225_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114988961-115040225-static-inputs-v1/source-window.json",
        "d3819095be171c461023392fdbe23d20f7c0e1b7dad05dc91ac0a3f5782d59e0",
    )
}

pub(super) fn extension_115040225_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115034707_UNIT)?;
    let drain = overlap_115034707_input(n)?;
    let source = extension_115040225_source().sealed()?;
    let previous = extension_115034707_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115034707-overlap-production-v1/completion.json",
        "114bef5c4b6531083a12640f5ce3a6fb6eaa6336a525f55065185d5d14aeba38",
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(OVERLAP_115034707_LAUNCH),
        "epoch 266 115034707 overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115028054_LAST - RETAINED_BOOTSTRAP;
    let mut checkpoints = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    checkpoints.push(prior_checkpoint.clone());
    let checkpoint = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115040225-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115040225_LAST
            && source["slot_positions"] == EXTENSION_115040225_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115034707_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["previous_overlap"] == json!(overlap)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(checkpoints)
            && prior_checkpoint["slot"] == EXTENSION_115034707_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115034707-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == OVERLAP_115034707_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115034707-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115028054_LAST
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115040225_LAST
            && checkpoint["generation"] == "1641767211105545"
            && checkpoint["accounts_hash"] == "4pPEm81HaDTPpFra9M2E5YSVFPth8jsQoDuJ7zYCrNU1"
            && checkpoint["finalized_blockhash"] == "CwZaGAQrvfAZUq5NP9PvaLDDxcX1VqvZW2Tz9WNgsfHz"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115040225 turnover differs from the verified 115034707 overlap"
    );
    Ok(drain)
}

pub(super) const EXTENSION_115046201_LAST: u64 = 115_046_201;

pub(super) fn extension_115046201_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114988961-115046201-static-inputs-v1/source-window.json",
        "545ab2f43acb94dfffaee14bd25999fad8645cf02236da51fbd52156fb9749c2",
    )
}

pub(super) fn extension_115046201_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115040225_UNIT)?;
    let drain = overlap_115040225_input(n)?;
    let source = extension_115046201_source().sealed()?;
    let previous = extension_115040225_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115040225-overlap-production-v1/completion.json",
        "f2ed1c9dcdfb41938dfab7322a334275dde81bb4cc145864274a0093cc6b42c7",
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(OVERLAP_115040225_LAUNCH),
        "epoch 266 115040225 overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115034707_LAST - RETAINED_BOOTSTRAP;
    let mut checkpoints = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    checkpoints.push(prior_checkpoint.clone());
    let checkpoint = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115046201-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115046201_LAST
            && source["slot_positions"] == EXTENSION_115046201_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115040225_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["previous_overlap"] == json!(overlap)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(checkpoints)
            && prior_checkpoint["slot"] == EXTENSION_115040225_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115040225-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == OVERLAP_115040225_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115040225-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115034707_LAST
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115046201_LAST
            && checkpoint["generation"] == "1641767219696948"
            && checkpoint["accounts_hash"] == "4z9rJiohpdsxBn5YedwmuWu5kWrTcMjLD8EZo7fGCDxG"
            && checkpoint["finalized_blockhash"] == "G6gANYCNbyjJALjQT8x2NqDhYcAghvECATZwwS66GULw"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115046201 turnover differs from the verified 115040225 overlap"
    );
    Ok(drain)
}

pub(super) const EXTENSION_115052244_LAST: u64 = 115_052_244;

pub(super) fn extension_115052244_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114988961-115052244-static-inputs-v1/source-window.json",
        "74f894d5a971055bfe58926d803cdc65263e14710f2000b94a85a30af13aaa29",
    )
}

pub(super) fn extension_115052244_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115046201_UNIT)?;
    let drain = overlap_115046201_input(n)?;
    let source = extension_115052244_source().sealed()?;
    let previous = extension_115046201_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115046201-overlap-production-v1/completion.json",
        "041ba91dbc4bf6cf39c0100fa2b5a6cfe18c6528052ba793d84065f8ceec2d99",
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(OVERLAP_115046201_LAUNCH),
        "epoch 266 115046201 overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115040225_LAST - RETAINED_BOOTSTRAP;
    let mut checkpoints = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    checkpoints.push(prior_checkpoint.clone());
    let checkpoint = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115052244-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115052244_LAST
            && source["slot_positions"] == EXTENSION_115052244_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115046201_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["previous_overlap"] == json!(overlap)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(checkpoints)
            && prior_checkpoint["slot"] == EXTENSION_115046201_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115046201-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == OVERLAP_115046201_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115046201-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115040225_LAST
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115052244_LAST
            && checkpoint["generation"] == "1641767223244569"
            && checkpoint["accounts_hash"] == "6vMEqAEPs5so4MwwToiRDmbYgBN7wDioU45FuebXt96L"
            && checkpoint["finalized_blockhash"] == "ETXoDW3q2GwH9JYijaFzC3kwy13GDnmjjZegTFt2bHuA"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115052244 turnover differs from the verified 115046201 overlap"
    );
    Ok(drain)
}

pub(super) const EXTENSION_115057217_LAST: u64 = 115_057_217;
pub(super) const EXTENSION_115063169_LAST: u64 = 115_063_169;

pub(super) fn extension_115057217_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114988961-115057217-static-inputs-v1/source-window.json",
        "cd368a57ddc551cf484bc95534331b3a76297b7bb5b9cb719a9c1bc2a34cdd87",
    )
}

pub(super) fn adjacent_115069270_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115063170-115069270-static-inputs-v1/source-window.json",
        "49e60c8e9c800353f353418dec7b43de563030eb2ebdd53c7ba6ca32cd3c6935",
    )
}

pub(super) fn adjacent_115069270_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115063169_UNIT)?;
    let drain = overlap_115063169_input(n)?;
    let packet = adjacent_115069270_source().sealed()?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let overlap_ref = binding(&packet["predecessor_overlap"])?;
    let overlap = overlap_ref.sealed()?;
    let compared = binding(&overlap["result"])?.sealed()?;
    let checkpoint = &terminal["terminal_checkpoint"];
    ensure!(
        packet["schema"] == "foundation-epoch266-adjacent-115069270-source-v1"
            && packet["epoch"] == 266 && packet["bootstrap_slot"] == EXTENSION_115063169_LAST
            && packet["first_slot"] == EXTENSION_115063169_LAST + 1 && packet["last_slot"] == 115_069_270
            && packet["original_epoch_root_still_required"] == true
            && packet["predecessor_drain"] == json!(drain)
            && packet["predecessor_terminal"]["sha256"] == terminal_ref.sha256
            && packet["predecessor_manifest"]["sha256"] == terminal["segment_manifest"]["sha256"]
            && packet["predecessor"]["sha256"] == terminal["archive"]["sha256"]
            && packet["bootstrap_checkpoint"]["accounts_hash"] == checkpoint["accounts_hash"]
            && packet["bootstrap_checkpoint"]["blockhash"] == checkpoint["last_blockhash"]
            && overlap["schema"] == "foundation-epoch266-retained-bootstrap-115063169-overlap-completion-v1"
            && overlap["compared_slots"] == 68_257 && overlap["publication_authorized"] == false
            && overlap["original_epoch_root_still_required"] == true
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["slot_count"] == overlap["compared_slots"]
            && compared["normalized_sha256"] == overlap["normalized_sha256"],
        "epoch 266 adjacent candidate lost its verified checkpoint and overlap"
    );
    Ok(drain)
}

pub(super) fn retained_115075012_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115075012-retained-overlap-source-v1/source-window.json",
        "4f560f676b1fb61ce4245dad260ecb59e3bd0f790b67b21a72b7085685531dfb",
    )
}

pub(super) fn retained_115075012_predecessor(n: &mut Native) -> Result<Bound> {
    let drain = focused::window_266_drained(n, &focused::ADJACENT_115069270, None)?
        .context("missing verified epoch 266 overlap checkpoint")?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let source = retained_115075012_source().sealed()?;
    let verification_ref = binding(&source["previous_verification"])?;
    let verification = verification_ref.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch266-115075012-retained-overlap-source-v1"
            && source["epoch"] == 266 && source["bootstrap_slot"] == EXTENSION_115063169_LAST
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_075_012 && source["positions"] == 11_843
            && source["original_epoch_root_still_required"] == true
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["previous_archive"] == terminal["archive"]
            && source["overlap_positions"] == terminal["slot_count"]
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["archive"]
            && verification["positions"] == 6_101 && verification["poh_blocks"] == 5_200
            && verification["last_slot"] == 115_069_270
            && verification["publication_authorized"] == false,
        "epoch 266 retained replay lost its independently verified overlap"
    );
    Ok(drain)
}

pub(super) fn retained_115080914_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115080914-retained-overlap-source-v1/source-window.json",
        "a0cdced06b5070a4948fd0bc082f1af0b92f3f954ded1b44e476301eeb2d91c4",
    )
}

pub(super) fn retained_115080914_overlap() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon-foundation-224-266-overlap-tools-v1/epoch266/completion.json",
        "417376d1e08fb570cdd6322fcc6c307cf8720f2f3a9fdb97729d89fcd7a4d69f",
    )
}

pub(super) fn retained_115080914_predecessor(n: &mut Native) -> Result<Bound> {
    let drain = focused::window_266_drained(n, &focused::RETAINED_115075012, None)?
        .context("missing verified epoch 266 overlap checkpoint through slot 115075012")?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let source = retained_115080914_source().sealed()?;
    let verification_ref = binding(&source["previous_verification"])?;
    let verification = verification_ref.sealed()?;
    let completion = retained_115080914_overlap().sealed()?;
    let overlap = binding(&completion["result"])?.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch266-115080914-retained-overlap-source-v1"
            && source["epoch"] == 266 && source["bootstrap_slot"] == EXTENSION_115063169_LAST
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_080_914 && source["positions"] == 17_745
            && source["original_epoch_root_still_required"] == true
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["previous_archive"] == terminal["archive"]
            && source["overlap_positions"] == terminal["slot_count"]
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["archive"]
            && verification["positions"] == 11_843 && verification["poh_blocks"] == 10_200
            && verification["last_slot"] == 115_075_012
            && verification["publication_authorized"] == false
            && completion["schema"] == "foundation-private-overlap-completion-v1"
            && completion["invocation_id"] == "41628ecd13544e6ab042763f202fa8eb"
            && completion["pid1_success"] == true && completion["cgroup_drained"] == true
            && completion["publication_authorized"] == false
            && overlap["schema"] == "foundation-epoch266-115075012-private-overlap-v1"
            && overlap["first_slot"] == EXTENSION_115063169_LAST + 1
            && overlap["last_slot"] == 115_069_270 && overlap["positions"] == 6_101
            && overlap["successor"] == json!(drain)
            && overlap["successor_full_poh"] == json!(verification_ref)
            && overlap["successor_archive"] == terminal["archive"]
            && overlap["publication_authorized"] == false,
        "epoch 266 retained replay lost its strict overlap or verified predecessor"
    );
    Ok(drain)
}

pub(super) fn retained_115087500_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115087500-retained-overlap-source-v1/source-window.json",
        "c6068e4367417bfd8a8f86e7710a58ba82956487dc6251b7b6828e44fa721fdb",
    )
}

pub(super) fn retained_115087500_overlap() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115063170-115080914-retained-runtime-v1/overlap-comparison-v1/completion.json",
        "b1971cbd368ba23862bdca2f3dcf16c99588bf8664264c8ff486e8f38ebde833",
    )
}

pub(super) fn retained_115087500_predecessor(n: &mut Native) -> Result<Bound> {
    let drain = focused::window_266_drained(n, &focused::RETAINED_115080914, None)?
        .context("missing verified epoch 266 predecessor through slot 115080914")?;
    require_overlap_idle(n, "qa-foundation-266-115080914-retained-overlap-comparison-v1.service")?;
    require_overlap_idle(n, "foundation-266-through-115080914-full-poh-v1.service")?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let source = retained_115087500_source().sealed()?;
    let prior = retained_115080914_source();
    let verification_ref = binding(&source["previous_verification"])?;
    let verification = verification_ref.sealed()?;
    let completion_ref = retained_115087500_overlap();
    let completion = completion_ref.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let manager = &completion["manager"];
    ensure!(
        source["schema"] == "foundation-epoch266-115087500-retained-overlap-source-v1"
            && source["epoch"] == 266 && source["bootstrap_slot"] == EXTENSION_115063169_LAST
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_087_500 && source["positions"] == 24_331
            && source["expected_poh_blocks"] == 21_100
            && source["terminal_accounts_hash"] == "H9JrEP4Yj2ZJkFYax2NCyL5iDevku1kBhbpdCCiXuKEL"
            && source["finalized_terminal_blockhash"] == "2L27MZ48DCt6P4W61WC7cGhWNLeNV19t8h66VjXUJKW6"
            && source["original_epoch_root_still_required"] == true
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["previous_retained_source"] == json!(prior)
            && source["previous_strict_overlap"] == json!(completion_ref)
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["previous_archive"] == terminal["archive"]
            && source["overlap_positions"] == terminal["slot_count"]
            && source["additional_bootstrap_payload_bytes"] == 0
            && source["placement_admitted"] == false
            && source["publication_authorized"] == false
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["archive"]
            && verification["positions"] == 17_745 && verification["poh_blocks"] == 15_100
            && verification["last_slot"] == 115_080_914
            && verification["publication_authorized"] == false
            && completion["schema"] == "foundation-epoch266-115080914-retained-overlap-completion-v1"
            && completion["invocation_id"] == "53c2c524c2f44ce89117e512d4612cfd"
            && completion["strict_overlap_accepted"] == true
            && manager["ActiveState"] == "inactive" && manager["ControlGroup"] == ""
            && manager["MainPID"] == "0" && manager["ExecMainStatus"] == "0"
            && manager["Result"] == "success"
            && completion["successor"] == json!(drain)
            && completion["publication_authorized"] == false
            && compared["schema"] == "foundation-epoch266-115080914-private-overlap-v1"
            && compared["first_slot"] == EXTENSION_115063169_LAST + 1
            && compared["last_slot"] == 115_075_012 && compared["positions"] == 11_843
            && compared["successor"] == json!(drain)
            && compared["successor_full_poh"] == json!(verification_ref)
            && compared["successor_archive"] == terminal["archive"]
            && compared["publication_authorized"] == false,
        "epoch 266 retained replay lost its strict overlap or verified predecessor"
    );
    Ok(drain)
}

pub(super) fn retained_115093827_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115093827-retained-overlap-source-v1/source-window.json",
        "e93de6f76a177ddfc7b3992c132998b1d5c8611cb780342633cb8d279a62e973",
    )
}

pub(super) fn retained_115093827_overlap() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115063170-115087500-retained-runtime-v1/overlap-comparison-v1/completion.json",
        "885f829600b5cfc8b251a87f7e0f26d9e6bb42446d61652f2c6789948aaab2f5",
    )
}

pub(super) fn retained_115093827_predecessor(n: &mut Native) -> Result<Bound> {
    let drain = focused::window_266_drained(n, &focused::RETAINED_115087500, None)?
        .context("missing verified epoch 266 predecessor through slot 115087500")?;
    require_overlap_idle(n, "qa-foundation-266-115087500-retained-overlap-comparison-v1.service")?;
    require_overlap_idle(n, "foundation-266-through-115087500-full-poh-v1.service")?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let source = retained_115093827_source().sealed()?;
    let prior = retained_115087500_source();
    let verification_ref = binding(&source["previous_verification"])?;
    let verification = verification_ref.sealed()?;
    let completion_ref = retained_115093827_overlap();
    let completion = completion_ref.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let manager = &completion["manager"];
    ensure!(
        source["schema"] == "foundation-epoch266-115093827-retained-overlap-source-v1"
            && source["epoch"] == 266 && source["bootstrap_slot"] == EXTENSION_115063169_LAST
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_093_827 && source["positions"] == 30_658
            && source["expected_poh_blocks"] == 27_000
            && source["terminal_accounts_hash"] == "CvhcXBJCoZLFrCQX4tCHNv9Lp1SdkvqrQH3hvediUJ1u"
            && source["finalized_terminal_blockhash"] == "3o1nrL11aX77tGafVefEFdpRyp2ip7RaySsmcVM98MJz"
            && source["original_epoch_root_still_required"] == true
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["previous_retained_source"] == json!(prior)
            && source["previous_strict_overlap"] == json!(completion_ref)
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["previous_archive"] == terminal["archive"]
            && source["overlap_positions"] == terminal["slot_count"]
            && source["additional_bootstrap_payload_bytes"] == 0
            && source["placement_admitted"] == false
            && source["publication_authorized"] == false
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["archive"]
            && verification["positions"] == 24_331 && verification["poh_blocks"] == 21_100
            && verification["last_slot"] == 115_087_500
            && verification["publication_authorized"] == false
            && completion["schema"] == "foundation-epoch266-115087500-retained-overlap-completion-v1"
            && completion["invocation_id"] == "7626d3f27e7b4ba3bc152c010c0b8747"
            && completion["strict_overlap_accepted"] == true
            && completion["unit"] == "qa-foundation-266-115087500-retained-overlap-comparison-v1.service"
            && manager["ActiveState"] == "inactive" && manager["ControlGroup"] == ""
            && manager["MainPID"] == "0" && manager["ExecMainStatus"] == "0"
            && manager["Result"] == "success"
            && completion["successor"] == json!(drain)
            && completion["publication_authorized"] == false
            && compared["schema"] == "foundation-epoch266-115087500-private-overlap-v1"
            && compared["first_slot"] == EXTENSION_115063169_LAST + 1
            && compared["last_slot"] == 115_080_914 && compared["positions"] == 17_745
            && compared["successor"] == json!(drain)
            && compared["successor_full_poh"] == json!(verification_ref)
            && compared["successor_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == "46ec90e1e6a16a7a0cecf6b24e7f3646c196fff3caa9ab8b5e7612fcef32eee1"
            && compared["publication_authorized"] == false,
        "epoch 266 retained replay lost its strict overlap or verified predecessor"
    );
    Ok(drain)
}

pub(super) fn retained_115100605_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115100605-retained-overlap-source-v1/source-window.json",
        match option_env!("JETSTREAMER_EPOCH266_115100605_SOURCE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    )
}

pub(super) fn retained_115100605_overlap() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115063170-115093827-retained-runtime-v1/overlap-comparison-v1/result.json",
        match option_env!("JETSTREAMER_EPOCH266_115093827_OVERLAP_RESULT_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    )
}

pub(super) fn retained_115100605_predecessor(n: &mut Native) -> Result<Bound> {
    const COMPARATOR: &str = "qa-foundation-266-115093827-retained-overlap-comparison-v1.service";
    const VERIFIER: &str = "foundation-266-through-115093827-full-poh-v1.service";
    let drain = focused::window_266_drained(n, &focused::RETAINED_115093827, None)?
        .context("missing verified epoch 266 predecessor through slot 115093827")?;
    for unit in [COMPARATOR, VERIFIER] {
        require_overlap_idle(n, unit)?;
        ensure!(
            !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
            "epoch 266 verification cgroup has not drained: {unit}"
        );
    }

    let source = retained_115100605_source().sealed()?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let verification_ref = binding(&source["previous_verification"])?;
    let verification = verification_ref.sealed()?;
    let comparison_ref = retained_115100605_overlap();
    let comparison = comparison_ref.sealed()?;
    let overlap_exit = &source["strict_overlap_exit"];
    let overlap_launch = binding(&overlap_exit["launch"])?.sealed()?;
    let overlap_admission = binding(&overlap_launch["admission"])?.sealed()?;
    let verifier_exit = &source["verification_exit"];
    let verifier_launch = binding(&verifier_exit["launch"])?.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch266-115100605-retained-overlap-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == EXTENSION_115063169_LAST
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_100_605
            && source["positions"] == 37_436
            && source["expected_poh_blocks"] == 33_000
            && source["terminal_accounts_hash"] == "9WWMXJLpgsQDFGjze976udJC9P87FAT2YBTfHNRFhBW9"
            && source["finalized_terminal_blockhash"] == "14EDVz8W5joz3SMe1o5ewVaS96oyuS8X2YS2rmCtoBVd"
            && source["original_epoch_root_still_required"] == true
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["previous_retained_source"] == json!(retained_115093827_source())
            && source["previous_strict_overlap"] == json!(comparison_ref)
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["previous_archive"] == terminal["archive"]
            && source["overlap_positions"] == terminal["slot_count"]
            && source["additional_bootstrap_payload_bytes"] == 0
            && source["placement_admitted"] == false
            && source["publication_authorized"] == false,
        "epoch 266 continuation is outside its sealed checkpoint scope"
    );
    ensure!(
        verification["schema"] == "foundation-epoch266-115093827-full-poh-v1"
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["archive"]
            && verification["positions"] == 30_658
            && verification["poh_blocks"] == 27_000
            && verification["last_slot"] == 115_093_827
            && verification["invocation_id"] == verifier_exit["invocation_id"]
            && verifier_launch["owner"]["Id"] == VERIFIER
            && verifier_launch["owner"]["InvocationID"] == verifier_exit["invocation_id"]
            && verifier_exit["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
            && verification["publication_authorized"] == false
            && comparison["schema"] == "foundation-epoch266-115093827-private-overlap-v1"
            && comparison["first_slot"] == EXTENSION_115063169_LAST + 1
            && comparison["last_slot"] == 115_087_500
            && comparison["positions"] == 24_331
            && comparison["successor"] == json!(drain)
            && comparison["successor_invocation"] == terminal["invocation_id"]
            && comparison["successor_full_poh"] == json!(verification_ref)
            && comparison["successor_archive"] == terminal["archive"]
            && overlap_launch["owner"]["Id"] == COMPARATOR
            && overlap_launch["owner"]["InvocationID"] == overlap_exit["invocation_id"]
            && overlap_exit["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
            && overlap_admission["terminal"] == json!(drain)
            && overlap_admission["verification"] == json!(verification_ref)
            && comparison["publication_authorized"] == false,
        "epoch 266 retained replay lost its strict overlap or independently verified predecessor"
    );
    Ok(drain)
}

pub(super) fn retained_115107409_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115107409-retained-overlap-source-v1/source-window.json",
        match option_env!("JETSTREAMER_EPOCH266_115107409_SOURCE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    )
}

pub(super) fn retained_115107409_retry_archive(n: &mut Native) -> Result<Bound> {
    use std::os::unix::fs::MetadataExt;

    let timeout = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v1/runtime-timeout-guard-drained.json",
        "5b3dfd2824268a356c045c3ec3c81ff68b105b2df4299d5f074ef680c0821596",
    );
    let drained = timeout.sealed()?;
    ensure!(
        drained["publication_authorized"] == false
            && drained["guard"]["ActiveState"] == "inactive"
            && drained["timer"]["ActiveState"] == "inactive",
        "the epoch 266 timed-out producer has no sealed guard drain"
    );
    let closure = binding(&drained["closure"])?.sealed()?;
    for (unit, original) in [
        (focused::RETAINED_115107409.unit, &closure["producer"]),
        ("epoch266-window-115107409-retained-terminal-v1.service", &closure["watcher"]),
        ("horizon-266-window-115107409-retained-protective-v1.service", &drained["guard"]),
    ] {
        let owner = n.show_fields(unit, "ActiveState,MainPID,ControlGroup,Job,InvocationID,Result")?;
        ensure!(
            (owner["ActiveState"] == "inactive"
                || (owner["ActiveState"] == "failed"
                    && owner["InvocationID"] == original["InvocationID"]
                    && owner["Result"] == original["Result"]))
                && owner["MainPID"] == "0" && owner["ControlGroup"] == "" && owner["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
            "epoch 266 original runtime cgroup remains: {unit}"
        );
    }
    let timer = n.show_fields("horizon-266-window-115107409-retained-protective-v1.timer", "ActiveState,Job")?;
    ensure!(timer["ActiveState"] == "inactive" && timer["Job"] == "", "epoch 266 original timer remains active");

    let state = Path::new(focused::RETRY_RETAINED_115107409.state);
    let path = state.join("restored-lineage/custody.json");
    trusted_parents(&path)?;
    let custody = Bound::new(&path, hash(&path).context("epoch 266 restored archive custody is pending")?);
    let handoff = custody.sealed()?;
    let restore_state =
        Path::new("/var/lib/jetstreamer/horizon266-115063169-archive-restore-subrange-v4");
    let restore_unit = super::restore266::ARCHIVE_SUBRANGE_UNIT;
    let completion = binding(&handoff["restore_completion"])?;
    ensure!(
        completion.path == restore_state.join("completion.json"),
        "foreign epoch 266 subrange restore completion"
    );
    let restored = completion.sealed()?;
    let launch_ref = binding(&restored["launch"])?;
    ensure!(
        launch_ref.path == restore_state.join("launch.json"),
        "foreign epoch 266 subrange restore launch"
    );
    let launch = launch_ref.sealed()?;
    let native = binding(&restored["native_restore"])?.sealed()?;
    let staged = Path::new(text(&native, "staged_output")?);
    let filename = "epoch-266-slots-114988961-115063169.jet";
    let staging_root = Path::new(
        "/var/lib/jetstreamer/horizon-foundation-closed-private-holding-v1/restores/archive266-115063169-subrange-v4",
    );
    let archive = state.join("restored-lineage").join(filename);
    let protected_path = state.join("input").join(filename);
    let metadata = archive.symlink_metadata()?;
    ensure!(
        handoff["schema"] == "foundation-epoch266-115063169-restore-projection-custody-v1"
            && handoff["archive"]["path"] == json!(archive)
            && handoff["archive"]["sha256"] == native["plaintext_sha256"]
            && handoff["projection"] == json!(protected_path)
            && handoff["same_inode"] == true
            && handoff["publication_authorized"] == false
            && restored["publication_authorized"] == false
            && restored["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
            && launch["unit"] == restore_unit
            && launch["owner"]["Id"] == restore_unit
            && launch["publication_authorized"] == false
            && native["schema"] == "foundation-epoch266-115063169-encrypted-restore-completion-v1"
            && native["launch"] == json!(launch_ref)
            && native["invocation_id"] == launch["owner"]["InvocationID"]
            && native["remote_identity_and_plaintext_verified"] == true
            && native["staging_only"] == true
            && native["remote_mutations"] == false
            && native["publication_authorized"] == false
            && staged == staging_root.join(filename)
            && native["plaintext_sha256"] == "9c364c4b8b87cca079b0ba2423d6d03b599631a57a54c461b693f62a29f429ff"
            && native["plaintext_bytes"] == 34_576_650_598_u64
            && metadata.is_file()
            && archive.canonicalize()? == archive
            && metadata.uid() == 0 && metadata.gid() == 1000
            && metadata.mode() & 0o777 == 0o440 && metadata.nlink() == 1
            && metadata.len() == 34_576_650_598
            && restored["identity"]["device"] == metadata.dev()
            && restored["identity"]["inode"] == metadata.ino()
            && !staged.try_exists()?,
        "epoch 266 restored archive projection does not preserve the native custody inode"
    );
    require_overlap_idle(n, restore_unit)?;
    ensure!(
        !Path::new("/sys/fs/cgroup/system.slice").join(restore_unit).exists(),
        "epoch 266 subrange restore cgroup has not drained"
    );
    Ok(custody)
}

pub(super) fn retained_115107409_overlap() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115063170-115100605-retained-runtime-v1/overlap-comparison-v1/result.json",
        match option_env!("JETSTREAMER_EPOCH266_115100605_OVERLAP_RESULT_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    )
}

pub(super) fn retained_115107409_predecessor(n: &mut Native) -> Result<Bound> {
    const COMPARATOR: &str = "qa-foundation-266-115100605-retained-overlap-comparison-v1.service";
    const VERIFIER: &str = "foundation-266-through-115100605-full-poh-v1.service";
    let drain = focused::window_266_drained(n, &focused::RETAINED_115100605, None)?
        .context("missing verified epoch 266 predecessor through slot 115100605")?;
    for unit in [COMPARATOR, VERIFIER] {
        require_overlap_idle(n, unit)?;
        ensure!(
            !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
            "epoch 266 verification cgroup has not drained: {unit}"
        );
    }

    let source = retained_115107409_source().sealed()?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let verification_ref = binding(&source["previous_verification"])?;
    let verification = verification_ref.sealed()?;
    let comparison_ref = retained_115107409_overlap();
    let comparison = comparison_ref.sealed()?;
    let overlap_exit = &source["strict_overlap_exit"];
    let overlap_launch = binding(&overlap_exit["launch"])?.sealed()?;
    let overlap_admission = binding(&overlap_launch["admission"])?.sealed()?;
    let verifier_exit = &source["verification_exit"];
    let verifier_launch = binding(&verifier_exit["launch"])?.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch266-115107409-retained-overlap-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == EXTENSION_115063169_LAST
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_107_409
            && source["positions"] == 44_240
            && source["expected_poh_blocks"] == 39_100
            && source["terminal_accounts_hash"] == "E4Pf9jT1ZA4tdMd4V44MmNQim9PDpM1gyFDYg7tnnout"
            && source["finalized_terminal_blockhash"] == "5WkDNSC6fveh5BTfoB4RQb6savEffJQ4pabBeweg2UHv"
            && source["original_epoch_root_still_required"] == true
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["previous_retained_source"] == json!(retained_115100605_source())
            && source["previous_strict_overlap"] == json!(comparison_ref)
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["previous_archive"] == terminal["archive"]
            && source["overlap_positions"] == terminal["slot_count"]
            && source["additional_bootstrap_payload_bytes"] == 0
            && source["fresh_gcs_metadata_authenticated"] == true
            && source["placement_admitted"] == false
            && source["publication_authorized"] == false,
        "epoch 266 continuation is outside its sealed checkpoint scope"
    );
    ensure!(
        verification["schema"] == "foundation-epoch266-115100605-full-poh-v1"
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["archive"]
            && verification["positions"] == 37_436
            && verification["poh_blocks"] == 33_000
            && verification["last_slot"] == 115_100_605
            && verification["invocation_id"] == verifier_exit["invocation_id"]
            && verifier_launch["owner"]["Id"] == VERIFIER
            && verifier_launch["owner"]["InvocationID"] == verifier_exit["invocation_id"]
            && verifier_exit["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
            && verification["publication_authorized"] == false
            && comparison["schema"] == "foundation-epoch266-115100605-private-overlap-v1"
            && comparison["first_slot"] == EXTENSION_115063169_LAST + 1
            && comparison["last_slot"] == 115_093_827
            && comparison["positions"] == 30_658
            && comparison["successor"] == json!(drain)
            && comparison["successor_invocation"] == terminal["invocation_id"]
            && comparison["successor_full_poh"] == json!(verification_ref)
            && comparison["successor_archive"] == terminal["archive"]
            && overlap_launch["owner"]["Id"] == COMPARATOR
            && overlap_launch["owner"]["InvocationID"] == overlap_exit["invocation_id"]
            && overlap_exit["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
            && overlap_admission["producer"] == json!(drain)
            && overlap_admission["verification"] == json!(verification_ref)
            && comparison["publication_authorized"] == false,
        "epoch 266 retained replay lost its strict overlap or independently verified predecessor"
    );
    Ok(drain)
}

pub(super) fn retained_115114663_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-115114663-retained-overlap-source-v1/source-window.json",
        "95a53f828be9a0fcb61716d7db1020a9e3dcab1b9a36064358104471b1baba06",
    )
}

pub(super) struct Retained115114663 {
    pub(super) drain: Bound,
    pub(super) comparison: Bound,
    pub(super) keeper: Bound,
}

pub(super) fn retained_115114663_inputs(n: &mut Native) -> Result<Retained115114663> {
    let source = retained_115114663_source().sealed()?;
    let drain = focused::window_266_drained(n, &focused::RETRY_RETAINED_115107409, None)?
        .context("missing verified epoch 266 predecessor through slot 115107409")?;
    let terminal_ref = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let verification = binding(&source["previous_verification"])?.sealed()?;
    let comparison = binding(&source["previous_strict_overlap"])?;
    let overlap = comparison.sealed()?;
    let completion = binding(&source["strict_overlap_completion"])?.sealed()?;
    const VERIFIER: &str = "foundation-266-through-115107409-full-poh-v1.service";
    let verify_exit = &source["verification_exit"];
    let verify_launch = binding(&verify_exit["launch"])?.sealed()?;
    let compare_exit = &source["strict_overlap_exit"];
    let compare_launch = binding(&compare_exit["launch"])?.sealed()?;
    let comparator = text(&compare_launch["owner"], "Id")?;
    for unit in [VERIFIER, comparator] {
        require_overlap_idle(n, unit)?;
        ensure!(
            !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
            "epoch 266 predecessor verification cgroup has not drained: {unit}"
        );
    }
    ensure!(
        source["schema"] == "foundation-epoch266-115114663-retained-overlap-source-v1"
            && source["epoch"] == 266
            && source["first_slot"] == EXTENSION_115063169_LAST + 1
            && source["last_slot"] == 115_114_663
            && source["positions"] == 51_494
            && source["expected_poh_blocks"] == 45_400
            && source["original_epoch_root_still_required"] == true
            && source["publication_authorized"] == false
            && source["placement_admitted"] == false
            && source["additional_bootstrap_payload_bytes"] == 0
            && source["previous_terminal"] == json!(drain)
            && source["previous_native_terminal"] == json!(terminal_ref)
            && source["previous_archive"] == terminal["archive"]
            && source["full_intermediate_checkpoint"] == terminal["terminal_checkpoint"]
            && source["overlap_positions"] == terminal["slot_count"]
            && verification["schema"] == "foundation-epoch266-115107409-full-poh-v1"
            && verification["archive"] == terminal["archive"]
            && verification["native_terminal"] == json!(terminal_ref)
            && verification["last_slot"] == 115_107_409
            && verification["positions"] == 44_240
            && verification["poh_blocks"] == 39_100
            && verification["publication_authorized"] == false
            && verification["invocation_id"] == verify_exit["invocation_id"]
            && verify_launch["owner"]["Id"] == VERIFIER
            && verify_launch["owner"]["InvocationID"] == verify_exit["invocation_id"]
            && verify_exit["pid1_success_cursor"].as_str().is_some_and(|cursor| !cursor.is_empty())
            && overlap["schema"] == "foundation-epoch266-115107409-private-overlap-v1"
            && overlap["successor_archive"] == terminal["archive"]
            && overlap["successor"] == json!(drain)
            && overlap["positions"] == 37_436
            && overlap["publication_authorized"] == false
            && completion["comparison"] == json!(comparison)
            && completion["launch"] == compare_exit["launch"]
            && completion["cursor"] == compare_exit["pid1_success_cursor"]
            && completion["strict_overlap_accepted"] == true
            && completion["publication_authorized"] == false
            && compare_launch["owner"]["InvocationID"] == compare_exit["invocation_id"],
        "epoch 266 requires the exact verified predecessor and strict overlap"
    );
    let keeper = keeper266::readonly_projection(n, &focused::RETAINED_115114663.profile())?;
    Ok(Retained115114663 { drain, comparison, keeper })
}

pub(super) fn extension_115063169_source() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon266-window-114988961-115063169-static-inputs-v1/source-window.json",
        "c2acf005fc9a66d530cea58528c7e812663eeae27185b9d076a61be2442dca90",
    )
}

pub(super) fn extension_115063169_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115057217_UNIT)?;
    let drain = overlap_115057217_input(n)?;
    let source = extension_115063169_source().sealed()?;
    let previous = extension_115057217_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115057217-overlap-production-v1/completion.json",
        "fa29ac6785287369b7b6aa2c0345ed3a904f43152a11f3eca09ce8d1899ede81",
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(OVERLAP_115057217_LAUNCH),
        "epoch 266 115057217 overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115052244_LAST - RETAINED_BOOTSTRAP;
    let checkpoint = &source["terminal"];
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    let mut checkpoints = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    checkpoints.push(prior_checkpoint.clone());
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115063169-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115063169_LAST
            && source["slot_positions"] == EXTENSION_115063169_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115057217_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["previous_overlap"] == json!(overlap)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(checkpoints)
            && prior_checkpoint["slot"] == EXTENSION_115057217_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115057217-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == OVERLAP_115057217_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115057217-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115052244_LAST
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115063169_LAST
            && checkpoint["generation"] == "1641767226621553"
            && checkpoint["accounts_hash"] == "6VJt67hSp1TgfuqSSHriXqsx484zVRW1gaEygACScBUP"
            && checkpoint["finalized_blockhash"] == "7i9mkA1yZ4HgjUW3u6N146R1idp7pEztNkicJsoFPHQ8"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115063169 turnover differs from the verified 115057217 overlap"
    );
    Ok(drain)
}

pub(super) fn extension_115057217_predecessor(n: &mut Native) -> Result<Bound> {
    require_overlap_idle(n, OVERLAP_115052244_UNIT)?;
    let drain = overlap_115052244_input(n)?;
    let source = extension_115057217_source().sealed()?;
    let previous = extension_115052244_source();
    let prior = previous.sealed()?;
    let native = binding(&drain.sealed()?["native_terminal"])?;
    let terminal = native.sealed()?;
    let overlap = Bound::new(
        "/var/lib/jetstreamer/horizon266-window-115052244-overlap-production-v1/completion.json",
        "12d9bdfc2f29cd3828abd34acf1a6f67056a87d74a84826ab2d349bcf6d8be29",
    );
    let completion = overlap.sealed()?;
    let launch = binding(&completion["launch"])?;
    ensure!(launch.path == Path::new(OVERLAP_115052244_LAUNCH),
        "epoch 266 115052244 overlap launch changed");
    let launched = launch.sealed()?;
    let compared = binding(&completion["result"])?.sealed()?;
    let overlap_slots = EXTENSION_115046201_LAST - RETAINED_BOOTSTRAP;
    let mut checkpoints = prior["intermediate_checkpoints"]
        .as_array().context("missing prior epoch 266 intermediate checkpoints")?.clone();
    let prior_checkpoint = &terminal["terminal_checkpoint"];
    checkpoints.push(prior_checkpoint.clone());
    let checkpoint = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch266-retained-bootstrap-extension-115057217-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == RETAINED_BOOTSTRAP
            && source["first_slot"] == RETAINED_BOOTSTRAP + 1
            && source["last_slot"] == EXTENSION_115057217_LAST
            && source["slot_positions"] == EXTENSION_115057217_LAST - RETAINED_BOOTSTRAP
            && source["archive_overlap_slots_to_recheck"] == EXTENSION_115052244_LAST - RETAINED_BOOTSTRAP
            && source["predecessor_source"] == json!(previous)
            && source["previous_drain"] == json!(drain)
            && source["previous_terminal"] == json!(native)
            && source["previous_overlap"] == json!(overlap)
            && source["bootstrap_checkpoint"] == prior["bootstrap_checkpoint"]
            && source["bootstrap_custody"] == prior["bootstrap_custody"]
            && source["retained_bootstrap"] == prior["retained_bootstrap"]
            && source["retained_source_window"] == prior["retained_source_window"]
            && source["intermediate_checkpoints"] == json!(checkpoints)
            && prior_checkpoint["slot"] == EXTENSION_115052244_LAST
            && prior_checkpoint["accounts_hash"] == prior["terminal"]["accounts_hash"]
            && prior_checkpoint["last_blockhash"] == prior["terminal"]["finalized_blockhash"]
            && completion["schema"] == "foundation-epoch266-retained-bootstrap-115052244-overlap-completion-v1"
            && completion["compared_slots"] == overlap_slots
            && completion["original_epoch_root_still_required"] == true
            && completion["publication_authorized"] == false
            && launched["owner"]["Id"] == OVERLAP_115052244_UNIT
            && launched["owner"]["InvocationID"] == completion["invocation_id"]
            && compared["schema"] == "foundation-epoch266-retained-bootstrap-115052244-overlap-v1"
            && compared["first_slot"] == RETAINED_BOOTSTRAP + 1
            && compared["last_slot"] == EXTENSION_115046201_LAST
            && compared["slot_count"] == overlap_slots
            && compared["current_drain"] == json!(drain)
            && compared["current_archive"] == terminal["archive"]
            && compared["normalized_sha256"] == completion["normalized_sha256"]
            && hex(text(&compared, "normalized_sha256")?, 64)
            && checkpoint["slot"] == EXTENSION_115057217_LAST
            && checkpoint["generation"] == "1641767221933215"
            && checkpoint["accounts_hash"] == "AAsk2zpcxJvoXpFj1gZFZqYbAyEDKTBcZuZCqtwg2YyQ"
            && checkpoint["finalized_blockhash"] == "5gXCnKR5XZg8UFTgxjLibeff43TQE95EyfATCGDGh1rH"
            && source["original_epoch_root_still_required"] == true
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false,
        "epoch 266 115057217 turnover differs from the verified 115052244 overlap"
    );
    Ok(drain)
}
