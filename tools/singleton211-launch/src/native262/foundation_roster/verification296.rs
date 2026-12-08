//! Account for the exact read-only verifier after private assembly drains.
use super::*;
use std::io::{Read, Seek, SeekFrom};

pub(super) const UNIT: &str = "foundation-296-v4-private-verification-v1.service";
pub(super) const EVIDENCE: u64 = 256 << 20;
const MEMORY: u64 = 32 << 30;
const STATE: &str = "/var/lib/jetstreamer/horizon296-v4-private-verification-v1";
const ASSEMBLY_DRAIN: &str =
    "/var/lib/jetstreamer/horizon296-v4-private-assembly-v1/completion.json";
const ASSEMBLY_RETRY_DRAIN: &str =
    "/var/lib/jetstreamer/horizon296-v4-private-assembly-v2/completion.json";
const PYTHON: &str = "/usr/bin/python3";

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let state = Path::new(STATE);
    let path = state.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let booking = admission.sealed()?;
    let plan = binding(&booking["plan"])?;
    let planned = plan.sealed()?;
    let assembly = binding(&planned["assembly"])?;
    let drained = assembly.sealed()?;
    let expected_drain_schema = if assembly.path == Path::new(ASSEMBLY_DRAIN) {
        "foundation-epoch296-v4-private-assembly-verified-drain-v1"
    } else {
        ensure!(
            assembly.path == Path::new(ASSEMBLY_RETRY_DRAIN),
            "foreign epoch 296 assembly drain"
        );
        "foundation-epoch296-v4-private-assembly-verified-drain-v2"
    };
    let image = binding(&booking["image"])?;
    image.artifact()?;
    let census = binding(&booking["census"])?.sealed()?;

    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let args = [
        PYTHON,
        "-sB",
        image.path.to_str().context("verification runner path")?,
        "--run",
        admission.sha256.as_str(),
    ];
    ensure!(
        record["schema"] == "foundation-epoch296-v4-private-verification-launch-v1"
            && record["process_start_ticks"] == ticks
            && record["publication_authorized"] == false
            && record["argv"] == json!(args)
            && [
                "Id",
                "ActiveState",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "AllowedCPUs",
                "MemoryMax",
                "MemorySwapMax",
            ]
            .into_iter()
            .all(|key| owner[key] == record["owner"][key])
            && admission.path == state.join("admission.json")
            && booking["schema"] == "foundation-epoch296-v4-private-verification-admission-v1"
            && booking["unit"] == UNIT
            && booking["verification_admitted"] == true
            && booking["publication_authorized"] == false
            && booking["memory_bytes"] == MEMORY
            && booking["evidence_bytes"] == EVIDENCE
            && booking["cpus"] == json!([18, 19, 20, 21])
            && plan.path == state.join("plan.json")
            && planned["schema"] == "foundation-epoch296-v4-private-verification-plan-v1"
            && planned["epoch"] == 296
            && planned["publication_authorized"] == false
            && drained["schema"] == expected_drain_schema
            && drained["publication_authorized"] == false
            && !text(&drained, "pid1_success_cursor")?.is_empty()
            && planned["archive"] == drained["assembly"]["archive"]
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["capacity"]["fits"] == true
            && census["admission_issued"] == false
            && census["publication_authorized"] == false
            && census["active_assembly_296_launch"].is_null()
            && owner["AllowedCPUs"] == assembly296::CPUS
            && metadata_identity(&fs::metadata(process.join("exe"))?)
                == metadata_identity(&fs::metadata(PYTHON)?)
            && fs::read(process.join("cmdline"))? == (args.join("\0") + "\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 296 verifier changed its admitted image, archive or bounded scope"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

pub(super) fn progress(verifier: &AuxiliaryOwner) -> Result<Value> {
    let state = Path::new(STATE);
    let (phase, slots, transactions) = if let Some(log) = log_tail(&state.join("plugin.log"))? {
        let transactions = log.lines().rev().find_map(|line| {
            let (_, pulse) = line.split_once("horizon_tps elapsed_seconds=")?;
            let (_, count) = pulse.split_once(" transactions=")?;
            count.split_whitespace().next()?.parse::<u64>().ok()
        });
        ("plugin-playback", None, transactions)
    } else if let Some(log) = log_tail(&state.join("full.log"))? {
        ("full-poh", log.lines().rev().find_map(verified_slots), None)
    } else {
        return Ok(Value::Null);
    };
    Ok(json!({
        "invocation_id": verifier.owner["InvocationID"],
        "process_start_ticks": verifier.ticks,
        "phase": phase,
        "slots": slots,
        "transactions": transactions,
        "positions": 432_000,
        "publication_authorized": false,
    }))
}

fn log_tail(path: &Path) -> Result<Option<String>> {
    let mut log = match fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)
    {
        Ok(log) => log,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(err) => return Err(err.into()),
    };
    let metadata = log.metadata()?;
    ensure!(
        metadata.is_file() && metadata.uid() == 0,
        "foreign 296 verifier log"
    );
    log.seek(SeekFrom::Start(metadata.len().saturating_sub(8192)))?;
    let mut bytes = Vec::new();
    log.take(8192).read_to_end(&mut bytes)?;
    Ok(Some(String::from_utf8_lossy(&bytes).into_owned()))
}

fn verified_slots(line: &str) -> Option<u64> {
    let (_, count) = line.strip_prefix("[verify] ")?.split_once(" | ")?;
    let (slots, rest) = count.split_once(" / ")?;
    if !rest.starts_with("432,000 slots | ") {
        return None;
    }
    let slots = slots.replace(',', "").parse().ok()?;
    (slots <= 432_000).then_some(slots)
}

#[cfg(test)]
mod tests {
    use super::verified_slots;

    #[test]
    fn reads_only_the_verifiers_full_epoch_counter() {
        assert_eq!(
            verified_slots("[verify] 1.9% | 8,192 / 432,000 slots | 400 slots/s | eta 00:17:40"),
            Some(8_192)
        );
        assert_eq!(
            verified_slots(
                "[verify] 100.0% | 432,001 / 432,000 slots | 400 slots/s | eta 00:00:00"
            ),
            None
        );
        assert_eq!(
            verified_slots("[verify] 50.0% | 8,192 / 16,384 slots | 400 slots/s | eta 00:00:20"),
            None
        );
    }
}
