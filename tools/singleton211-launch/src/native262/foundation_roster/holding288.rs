//! Account for encrypted epoch 288 custody alongside native Foundation owners.
use super::*;

pub const UNIT: &str = "foundation-288-closed-partial-custody-v1.service";
pub const ACCOUNTS_UNIT: &str = "foundation-288-accounts-custody-v1.service";
pub const ACCOUNTS_ROOT: &str =
    "/var/lib/jetstreamer/horizon288-full-accounts-custody-preparation-v1";
pub const ACCOUNTS_CENSUS_SHA: &str =
    "4f479c60f59e89625cd271428d62c621906eb6aebc8e273253f238ec589f921c";
pub const ACCOUNTS_ROSTER_SCHEMA: &str = "foundation-epoch288-shard-custody-roster-v1";
pub const ACCOUNTS_PARK: &str = "holding-foundation-288-accounts-park";
pub const ACCOUNTS_FLEET: &str = "/var/lib/jetstreamer/horizon288-accounts-custody-fleet-v1";
pub const ACCOUNTS_ADMISSION: &str = "foundation-epoch288-shard-custody-admission-v1";
pub const ACCOUNTS_LAUNCH: &str = "foundation-epoch288-shard-custody-launch-v1";
mod accounts;
pub mod stream;

pub(super) use accounts::active as active_accounts;
pub use accounts::registration as accounts_registration;

pub fn accounts_run_root(shard: u8) -> PathBuf {
    Path::new(ACCOUNTS_ROOT).join(format!("shard-{shard}-run"))
}
pub const ROOT: &str = "/var/lib/jetstreamer/horizon288-full-partial-custody-hash-v1";
pub const SOURCE_PROOF: &str = "7b57d40aeeb8103218477a00525e6bf32b771eaa16cbbe8e77da5a6b7de45d75";
pub const TMPFS: &str = "/tmp/foundation-288-closed-custody";
pub const TMPFS_BYTES: u64 = 176 << 30;
pub const MEMORY_BYTES: u64 = 224 << 30;
pub const RECEIPT_BYTES: u64 = 256 << 20;
pub const CPUS: &str = "28-29";
pub(super) const EXCLUSIVE: &str = "28-29,92-93";
pub const ROSTER_SCHEMA: &str = "foundation-epoch288-partial-custody-roster-v1";
pub const ADMISSION_SCHEMA: &str = "foundation-epoch288-partial-custody-admission-v1";
pub const PARK: &str = "holding-foundation-288-partial-park";
pub const ADMISSION: &str = "park-admission.json";
const BINARY: &str =
    "/var/lib/jetstreamer/horizon288-closed-partial-custody-tools-v1/jetstreamer-r2";

pub(super) fn preparation() -> Result<Bound> {
    let source = Bound::new(
        Path::new(ROOT).join("closed-source-binding.json"),
        SOURCE_PROOF,
    );
    let row = source.sealed()?;
    ensure!(
        row["schema"] == "foundation-epoch288-full-partial-source-binding-v1"
            && row["epoch"] == 288
            && row["archive_complete"] == false
            && row["remote_custody_verified"] == false
            && row["retirement_authorized"] == false
            && row["publication_authorized"] == false,
        "foreign or complete epoch 288 source"
    );
    Ok(source)
}

pub(super) fn shard_preparation() -> Result<Bound> {
    selected_shard().map(|(_, inspection)| inspection)
}

fn selected_shard() -> Result<(u8, Bound)> {
    let root = Path::new(ACCOUNTS_ROOT);
    let selection = root.join("selected-inspection.json");
    let selected = Bound::new(&selection, hash(&selection)?).sealed()?;
    let source = binding(&selected["inspection"])?;
    let shard = selected["shard"]
        .as_u64()
        .context("missing epoch 288 shard selection")?;
    let census = Bound::new(root.join("shard-census.json"), ACCOUNTS_CENSUS_SHA);
    let original = census.sealed()?;
    let inspected = source.sealed()?;
    let shard = u8::try_from(shard)?;
    ensure!(shard < 4, "foreign epoch 288 shard selection");
    let expected = &original["shards"][usize::from(shard)];
    let path = Path::new(text(&original, "source")?).join(shard.to_string());
    let meta = path.symlink_metadata()?;
    ensure!(
        selected["schema"] == "foundation-epoch288-selected-shard-inspection-v1"
            && source.path == root.join(format!("shard-{shard}-inspection.json"))
            && inspected["schema"] == "foundation-epoch288-closed-shard-inspection-v1"
            && inspected["epoch"] == 288
            && inspected["shard"] == shard
            && inspected["source_census"] == json!(census)
            && inspected["source"] == json!(path)
            && inspected["entries"] == expected["entries"]
            && inspected["logical_bytes"] == expected["logical_bytes"]
            && inspected["allocated_bytes"] == expected["allocated_file_bytes"]
            && hex(text(&inspected, "ordered_member_identity_sha256")?, 64)
            && inspected["remote_mutations"] == false
            && inspected["retirement_authorized"] == false
            && inspected["publication_authorized"] == false
            && path.canonicalize()? == path
            && meta.is_dir()
            && inspected["directory_identity"]["device"] == meta.dev()
            && inspected["directory_identity"]["inode"] == meta.ino(),
        "epoch 288 shard inspection scope differs"
    );
    Ok((shard, source))
}

// This owner is priced by the native auxiliary census. Remove just its
// observation from the replay join after binding it to the same process.
pub(super) fn account_observation(
    rows: &mut Vec<Value>,
    old: Option<&AuxiliaryOwner>,
    shard: Option<&AuxiliaryOwner>,
    n: &mut Native,
) -> Result<()> {
    let mut matches = rows.iter().enumerate().filter(|(_, row)| {
        row["phase"] == "private-holding"
            || matches!(row["unit"]["Id"].as_str(), Some(UNIT | ACCOUNTS_UNIT))
    });
    let Some((index, row)) = matches.next() else {
        return Ok(());
    };
    let unit = text(&row["unit"], "Id")?;
    let active = match unit {
        UNIT => old,
        ACCOUNTS_UNIT => shard,
        _ => None,
    };
    ensure!(
        matches.next().is_none()
            && row["epoch"] == 288
            && row["phase"] == "private-holding"
            && matches!(unit, UNIT | ACCOUNTS_UNIT),
        "unexpected or duplicate Foundation private holding row"
    );
    match active {
        Some(owner)
            if unit == ACCOUNTS_UNIT
                && row["unit"]["InvocationID"] != owner.owner["InvocationID"] =>
        {
            accounts::closed_observation(n, unit, row, Some(owner))?;
        }
        Some(owner) => live::same_owner(&row["unit"], &owner.owner)?,
        None => accounts::closed_observation(n, unit, row, None)?,
    }
    rows.remove(index);
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY_BYTES)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS,
        "epoch 288 custody CPU set changed"
    );
    let launch_path = Path::new(ROOT).join("park-launch.json");
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let launched = launch.sealed()?;
    for key in [
        "Id",
        "InvocationID",
        "MainPID",
        "AllowedCPUs",
        "MemoryMax",
        "MemorySwapMax",
    ] {
        ensure!(
            launched["actual"][key] == owner[key] && !owner[key].is_null(),
            "epoch 288 custody launch changed {key}"
        );
    }
    let admission_ref = binding(&launched["admission"])?;
    let admission = admission_ref.sealed()?;
    let image = binding(&admission["binary"])?;
    let spec = binding(&launched["spec"])?;
    let scope = spec.sealed()?;
    ensure!(
        launched["schema"] == "foundation-epoch288-partial-custody-launch-v1"
            && admission_ref.path == Path::new(ROOT).join(ADMISSION)
            && admission["schema"] == ADMISSION_SCHEMA
            && admission["unit"] == UNIT
            && admission["source"] == json!(preparation()?)
            && admission["retirement_authorized"] == false
            && admission["publication_authorized"] == false
            && image.path == Path::new(BINARY)
            && spec.path == Path::new(ROOT).join("park.json")
            && scope["schema"] == "foundation-epoch288-partial-custody-plan-v1"
            && scope["admission"] == json!(admission_ref),
        "epoch 288 custody capacity enrollment differs"
    );
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let exe = proc.join("exe");
    let expected = [
        BINARY,
        PARK,
        spec.path.to_str().context("invalid epoch 288 plan path")?,
        "--spec-sha256",
        &spec.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        fs::read_link(&exe)? == image.path
            && metadata_identity(&fs::metadata(&exe)?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 288 custody process or command differs from its admission"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn holding_observation_is_joined_before_the_old_replay_is_released() -> Result<()> {
        let owner = json!({
            "Id":UNIT,"LoadState":"loaded","InvocationID":"a".repeat(32),"MainPID":"100",
            "NRestarts":"0","ActiveState":"active","SubState":"running","Result":"success",
            "ControlGroup":format!("/system.slice/{UNIT}"),
            "ExecStart":"{ path=/bin/park ; argv[]=/bin/park ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=100 ; code=(null) ; status=0/0 }"
        });
        let parked = json!({"epoch":288,"phase":"private-holding","unit":owner});
        let replay = json!({"epoch":288,"phase":"replay"});
        let mut rows = vec![parked.clone(), replay.clone()];
        let dir = tempfile::tempdir()?;
        let mut native = Native {
            root: dir.path().into(),
            counter: 0,
            deadline: None,
        };
        let live = AuxiliaryOwner {
            launch: Bound::new(Path::new("/test/launch.json"), "b".repeat(64)),
            owner,
            memory: MEMORY_BYTES,
            ticks: 1,
        };
        assert!(account_observation(&mut rows, None, None, &mut native).is_err());
        assert!(
            account_observation(
                &mut vec![parked.clone(), parked],
                Some(&live),
                None,
                &mut native
            )
            .is_err()
        );
        account_observation(&mut rows, Some(&live), None, &mut native)?;
        assert_eq!(rows, vec![replay]);
        Ok(())
    }
}
