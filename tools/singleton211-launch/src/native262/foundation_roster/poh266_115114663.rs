//! Account for the admitted private full PoH read of the retained epoch 266 window.
use super::*;

pub(super) const UNIT: &str = "foundation-266-through-115114663-full-poh-v1.service";
pub(super) const CPUS: &str = "32-35";
pub(super) const EXCLUSIVE: &str = "32-35,96-99";
pub(super) const DISK: u64 = 64 << 20;
const MEMORY: u64 = 8 << 30;
const ROOT: &str = "/var/lib/jetstreamer/horizon266-through-115114663-full-poh-v1";
const INVOCATION: &str = "104a1b271258406486d1f1387e52f394";
const BOOK_SHA: &str = "68c695682162b466222a802b3fb95d324ed4cc1bd7a12341b47445db890081fe";
const LAUNCH_SHA: &str = "7b6a1f8d56d5ff13b2b8d308a3603abdefc4a7d43877bbdae8b898291245038c";
const PYTHON: &str = "/usr/bin/python3";

fn validate_booking(book: &Value) -> Result<()> {
    ensure!(
        book["phase"] == "poh"
            && book["publication_authorized"] == false
            && book["prior_poh"].is_null()
            && book["fit"]["cpus"] == json!([32, 33, 34, 35])
            && book["fit"]["memory_bytes"] == MEMORY
            && book["fit"]["evidence_bytes"] == DISK
            && book["fit"]["runtime_seconds"] == 900,
        "invalid epoch 266 PoH booking"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(ROOT);
    let launch = Bound::new(root.join("launch.json"), LAUNCH_SHA);
    let registration = launch.sealed()?;
    let admitted = Bound::new(root.join("admission.json"), BOOK_SHA);
    ensure!(
        registration["admission"] == json!(admitted)
            && registration["publication_authorized"] == false,
        "foreign epoch 266 PoH launch"
    );
    let booking = admitted.sealed()?;
    validate_booking(&booking)?;
    let plan = binding(&booking["plan"])?.sealed()?;
    let actor = binding(&booking["actor"])?;
    let reader = binding(&booking["image"]["image"])?;
    ensure!(
        actor.path == root.join("dispatch-worker-result-ready-v3.py")
            && booking["image"]["image"] == plan["reader"],
        "foreign epoch 266 PoH actor or reader"
    );
    actor.artifact()?;
    reader.artifact()?;
    let archive = &booking["closure"]["archive"];
    let archive_path = Path::new(text(archive, "path")?);
    let file = identity(archive_path)?;
    let recorded = &archive["identity"];
    let nanos = |seconds: i64, nanoseconds: i64| {
        seconds.checked_mul(1_000_000_000)?.checked_add(nanoseconds)
    };
    ensure!(
        archive["path"] == plan["archive"]
            && file.3 == 1000
            && file.2 == 23_766_318_522
            && recorded["device"] == file.0
            && recorded["inode"] == file.1
            && recorded["bytes"] == file.2
            && recorded["mtime_ns"].as_i64() == nanos(file.6, file.7)
            && recorded["ctime_ns"].as_i64() == nanos(file.8, file.9),
        "epoch 266 PoH archive identity changed"
    );
    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},RuntimeMaxUSec,PrivateNetwork,LimitFSIZE"),
    )?;
    let memory = live::finite_owner(&owner, UNIT, INVOCATION, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let command = [
        PYTHON,
        "-IB",
        actor.path.to_str().context("epoch 266 PoH actor path")?,
        "verify",
        "poh",
        &admitted.sha256,
    ];
    let argv = registration["argv"]
        .as_array()
        .context("epoch 266 PoH child argv")?;
    let expected = plan["argv"]
        .as_array()
        .context("epoch 266 PoH planned argv")?;
    let fd = argv
        .get(1)
        .and_then(Value::as_str)
        .and_then(|arg| arg.strip_prefix("/proc/self/fd/"))
        .context("epoch 266 PoH held archive descriptor")?;
    ensure!(
        fd.parse::<u32>().is_ok()
            && argv.first() == expected.first()
            && argv.get(2..) == expected.get(2..)
            && metadata_identity(&fs::metadata(process.join("fd").join(fd))?)
                == metadata_identity(&fs::metadata(archive_path)?)
            && registration["process_start_ticks"] == ticks
            && [
                "Id",
                "ActiveState",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "AllowedCPUs",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == registration["owner"][key] && !owner[key].is_null())
            && owner["AllowedCPUs"] == CPUS
            && owner["RuntimeMaxUSec"] == "15min"
            && owner["PrivateNetwork"] == "yes"
            && text(&owner, "LimitFSIZE")?.parse::<u64>()? == 24 << 20
            && metadata_identity(&fs::metadata(process.join("exe"))?)
                == metadata_identity(&fs::metadata(PYTHON)?)
            && fs::read(process.join("cmdline"))? == (command.join("\0") + "\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 266 PoH verifier changed process identity or limits"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
