//! Account for the independent comparison after the epoch 231 producer drains.
use super::*;

pub(super) const UNIT: &str = "foundation-231-99819190-private-overlap-v1.service";
pub(super) const CPUS: &str = "48-49";
pub(super) const EXCLUSIVE: &str = "48-49,112-113";
pub(super) const MEMORY: u64 = 4 << 30;
pub(super) const DISK: u64 = 16 << 20;
pub(super) const FLAG: &str = "--verify231-99819190-overlap-quote";
pub(super) const SCHEMA: &str = "foundation-epoch231-99819190-overlap-roster-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-production-v1";
const TERMINAL: &str = "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v1/terminal.json";
const PRODUCER: &str = "horizon-qualify-checkpoint-continuation-231-99819190-v1.service";
const INVOCATION: &str = "3778f57ff60c4c6eb38739497e3deac1";
const WATCHER: &str = "epoch231-hourly-99819190-terminal-v1.service";
const GUARD: &str = "horizon-231-hourly-99819190-protective-v1.service";
const TIMER: &str = "horizon-231-hourly-99819190-protective-v1.timer";
const COMMAND: &str = "compare-hourly231-retained-overlap";
const IMAGE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-build-v2/output/horizon266-overlap-compare",
    "6596c6d43fe0f0284650db5e7e0df328e96c55e1a539ccfea50839937f52780a",
);
const SOURCE_QUALIFICATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-source-v2/source-qualification.json",
    "cbc08097d42e2c464dd3d44cb5590cded3ae7f00fe19e297a9a0301ea671c963",
);

fn terminal_value(terminal: &Bound) -> Result<Value> {
    let closed = terminal.sealed()?;
    ensure!(
        closed["schema"] == "foundation-epoch231-hourly-terminal-v1"
            && closed["epoch"] == 231
            && closed["unit"] == PRODUCER
            && closed["invocation_id"] == INVOCATION
            && closed["guard_drained"] == true
            && closed["publication_authorized"] == false
            && closed["private_output"]["terminal_checkpoint"]["slot"] == 99_819_190
            && closed.get("failure").is_some_and(Value::is_null),
        "epoch 231 overlap lacks the verified producer terminal"
    );
    Ok(closed)
}

pub(super) fn prepare(n: &mut Native) -> Result<Value> {
    let path = Path::new(TERMINAL);
    trusted_parents(path)?;
    let terminal = Bound::new(
        path,
        hash(path).context("epoch 231 terminal receipt is pending")?,
    );
    terminal_value(&terminal)?;
    let source = Bound::new(SOURCE_QUALIFICATION.0, SOURCE_QUALIFICATION.1);
    source.sealed()?;
    let image = Bound::new(IMAGE.0, IMAGE.1);
    image.artifact()?;
    for unit in [PRODUCER, WATCHER, GUARD] {
        let owner = n.show_fields(unit, "ActiveState,MainPID,ControlGroup,Job")?;
        ensure!(
            matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed"))
                && owner["MainPID"] == "0"
                && owner["ControlGroup"] == ""
                && owner["Job"] == "",
            "epoch 231 verification is waiting for {unit} drain"
        );
    }
    let timer = n.show_fields(TIMER, "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "epoch 231 verification is waiting for guard timer drain"
    );
    Ok(json!({
        "unit": UNIT, "binary": image, "terminal": terminal, "source_qualification": source,
        "argv": [IMAGE.0, COMMAND, &terminal.sha256],
        "cpus": CPUS, "exclusive_cpus": EXCLUSIVE, "memory_bytes": MEMORY, "disk_bytes": DISK,
        "first_slot": 99_803_090, "last_slot": 99_811_168, "positions": 8_079,
        "publication_authorized": false,
    }))
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let root = Path::new(STATE);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 231 overlap admission"
    );
    let admitted = admission.sealed()?;
    let image = binding(&admitted["binary"])?;
    let terminal = binding(&admitted["terminal"])?;
    let source = binding(&admitted["source_qualification"])?;
    ensure!(
        image == Bound::new(IMAGE.0, IMAGE.1)
            && terminal.path == Path::new(TERMINAL)
            && source == Bound::new(SOURCE_QUALIFICATION.0, SOURCE_QUALIFICATION.1),
        "foreign epoch 231 overlap executable, terminal, or source qualification"
    );
    source.sealed()?;
    terminal_value(&terminal)?;
    let fit = binding(&admitted["roster"])?.sealed()?;
    let capacity = &fit["capacity"];
    let scope = &fit["epoch231_overlap_quote"];
    ensure!(
        registration["schema"] == "foundation-epoch231-99819190-overlap-launch-v1"
            && registration["publication_authorized"] == false
            && admitted["schema"] == "foundation-epoch231-99819190-overlap-admission-v1"
            && admitted["unit"] == UNIT
            && admitted["memory_bytes"] == MEMORY
            && admitted["disk_bytes"] == DISK
            && admitted["publication_authorized"] == false
            && fit["schema"] == SCHEMA
            && capacity["fits"] == true
            && capacity["candidate_total_memory_bytes"] == MEMORY
            && capacity["candidate_disk_bytes"] == DISK
            && scope["unit"] == UNIT
            && scope["cpus"] == CPUS
            && scope["binary"] == admitted["binary"]
            && scope["terminal"] == admitted["terminal"]
            && scope["source_qualification"] == admitted["source_qualification"],
        "epoch 231 overlap lacks its verified producer terminal and complete admission"
    );
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let argv = format!("{}\0{COMMAND}\0{}\0", IMAGE.0, terminal.sha256);
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|key| owner[key] == registration["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == argv.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 231 overlap process identity or booking changed"
    );
    image.artifact()?;
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
