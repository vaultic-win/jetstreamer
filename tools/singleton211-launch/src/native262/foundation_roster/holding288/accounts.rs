//! Bind the serial AccountsDb holding owner to its admitted shard.
use super::*;

fn launch_binding(shard: u8) -> Result<Bound> {
    let path = accounts_run_root(shard).join("park-launch.json");
    Ok(Bound::new(&path, hash(&path)?))
}

fn validate_launch(launch: &Bound, shard: u8) -> Result<Value> {
    let root = accounts_run_root(shard);
    let row = launch.sealed()?;
    let admission_ref = binding(&row["admission"])?;
    let admission = admission_ref.sealed()?;
    let source = binding(&admission["source"])?;
    let inspected = source.sealed()?;
    let roster = binding(&admission["roster"])?.sealed()?;
    let image = binding(&row["image"])?;
    let release_path = Path::new(ACCOUNTS_FLEET).join("acceptance.json");
    let release = Bound::new(&release_path, hash(&release_path)?).sealed()?;
    let spec = binding(&row["spec"])?;
    let scope = spec.sealed()?;
    ensure!(
        launch.path == root.join("park-launch.json")
            && row["schema"] == ACCOUNTS_LAUNCH
            && row["shard"] == shard
            && row["source"] == json!(source)
            && row["actual"]["Id"] == ACCOUNTS_UNIT
            && hex(text(&row["actual"], "InvocationID")?, 32)
            && row["retirement_authorized"] == false
            && row["publication_authorized"] == false
            && admission_ref.path == root.join("admission.json")
            && admission["schema"] == ACCOUNTS_ADMISSION
            && admission["unit"] == ACCOUNTS_UNIT
            && admission["shard"] == shard
            && admission["publication_authorized"] == false
            && admission["retirement_authorized"] == false
            && inspected["schema"] == "foundation-epoch288-closed-shard-inspection-v1"
            && inspected["epoch"] == 288
            && inspected["shard"] == shard
            && source.path
                == Path::new(ACCOUNTS_ROOT).join(format!("shard-{shard}-inspection.json"))
            && roster["schema"] == ACCOUNTS_ROSTER_SCHEMA
            && roster["capacity"]["fits"] == true
            && roster["accounts_288_custody_quote"]["source"] == json!(source)
            && roster["accounts_288_custody_quote"]["producer_unit"] == ACCOUNTS_UNIT
            && image.path == Path::new(ACCOUNTS_FLEET).join("jetstreamer-r2")
            && release["schema"] == "foundation-epoch288-accounts-custody-fleet-release-v1"
            && release["runner"] == json!(image)
            && spec.path == root.join("park.json")
            && scope["schema"] == "foundation-epoch288-shard-park-plan-v1"
            && scope["shard"] == shard
            && scope["admission"] == json!(admission_ref),
        "epoch 288 AccountsDb holding is outside its admitted shard"
    );
    Ok(row)
}

pub fn registration(shard: u8) -> Result<(Value, Value)> {
    ensure!(shard < 4, "foreign epoch 288 shard registration");
    let launch = launch_binding(shard)?;
    let row = validate_launch(&launch, shard)?;
    Ok((json!(launch), row))
}

pub(in super::super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let (shard, source) = selected_shard()?;
    let launch = launch_binding(shard)?;
    let row = validate_launch(&launch, shard)?;
    let owner = n.show_fields(ACCOUNTS_UNIT, OWNER_FIELDS)?;
    let iid = text(&row["actual"], "InvocationID")?;
    live::same_owner(&owner, &row["actual"])?;
    let memory = live::finite_owner(&owner, ACCOUNTS_UNIT, iid, MEMORY_BYTES)?;
    let image = binding(&row["image"])?;
    image.artifact()?;
    let spec = binding(&row["spec"])?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let exe = proc.join("exe");
    let expected = [
        image.path.to_str().context("epoch 288 shard image path")?,
        ACCOUNTS_PARK,
        spec.path.to_str().context("epoch 288 shard plan path")?,
        "--spec-sha256",
        &spec.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && row["source"] == json!(source)
            && fs::read_link(&exe)? == image.path
            && metadata_identity(&fs::metadata(&exe)?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 288 AccountsDb holding process scope changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

fn validate_successor(previous: &Value, next: &Value, owner: &Value) -> Result<()> {
    let previous_shard = num(previous, "shard")?;
    let next_shard = num(next, "shard")?;
    let previous_iid = text(&previous["actual"], "InvocationID")?;
    let next_iid = text(&next["actual"], "InvocationID")?;
    ensure!(
        previous_shard < 4
            && next_shard < 4
            && previous_shard != next_shard
            && previous["actual"]["Id"] == ACCOUNTS_UNIT
            && next["actual"]["Id"] == ACCOUNTS_UNIT
            && hex(previous_iid, 32)
            && hex(next_iid, 32)
            && previous_iid != next_iid,
        "epoch 288 successor must be a distinct admitted AccountsDb shard"
    );
    live::same_owner(&next["actual"], owner)
}

pub(super) fn closed_observation(
    n: &mut Native,
    unit: &str,
    observed: &Value,
    successor: Option<&AuxiliaryOwner>,
) -> Result<()> {
    let items = observed["evidence"]
        .as_array()
        .context("missing epoch 288 holding evidence")?;
    let [reference, admission] = items.as_slice() else {
        bail!("unexpected epoch 288 observed holding evidence")
    };
    let launch = binding(reference)?;
    let raw = launch.sealed()?;
    let row = if unit == UNIT {
        ensure!(
            launch.path == Path::new(ROOT).join("park-launch.json")
                && raw["schema"] == "foundation-epoch288-partial-custody-launch-v1",
            "foreign closed epoch 288 partial launch"
        );
        raw
    } else {
        let shard = u8::try_from(num(&raw, "shard")?)?;
        ensure!(shard < 4, "foreign closed epoch 288 shard");
        validate_launch(&launch, shard)?
    };
    for key in [
        "Id",
        "InvocationID",
        "MainPID",
        "ActiveState",
        "SubState",
        "NRestarts",
        "ControlGroup",
    ] {
        ensure!(
            row["actual"][key] == observed["unit"][key] && !row["actual"][key].is_null(),
            "epoch 288 sampled holding owner changed {key}"
        );
    }
    ensure!(
        live::command_identity(text(&row["actual"], "ExecStart")?)?
            == live::command_identity(text(&observed["unit"], "ExecStart")?)?,
        "epoch 288 sampled holding command changed"
    );
    ensure!(
        row["admission"] == *admission,
        "epoch 288 observed holding admission changed"
    );
    let iid = text(&row["actual"], "InvocationID")?;
    if let Some(successor) = successor {
        ensure!(
            unit == ACCOUNTS_UNIT,
            "unexpected epoch 288 holding successor"
        );
        // The serial unit now belongs to the separately admitted shard. The
        // predecessor's custody and exact PID 1 exit still have to pass below.
        validate_successor(&row, &successor.launch.sealed()?, &successor.owner)?;
        live::same_owner(&successor.owner, &n.show_fields(unit, OWNER_FIELDS)?)?;
    } else {
        let props = n.show_fields(
            unit,
            "Id,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainStatus,NRestarts",
        )?;
        ensure!(
            props["Id"] == unit
                && props["ActiveState"] == "inactive"
                && props["SubState"] == "dead"
                && props["MainPID"] == "0"
                && props["ControlPID"] == "0"
                && props["ControlGroup"] == ""
                && props["Job"] == ""
                && props["Result"] == "success"
                && props["ExecMainStatus"] == "0"
                && props["NRestarts"] == "0"
                && (props["InvocationID"] == "" || props["InvocationID"] == iid)
                && !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
            "epoch 288 observed holding invocation has not drained"
        );
    }
    let spec = binding(&row["spec"])?;
    let prefix = if unit == UNIT {
        "partial288"
    } else {
        "accounts288"
    };
    let custody_path =
        Path::new("/var/lib/jetstreamer/horizon-foundation-closed-private-holding-v1/receipts")
            .join(format!("{prefix}-custody-{}.json", spec.sha256));
    let custody = Bound::new(&custody_path, hash(&custody_path)?).sealed()?;
    ensure!(
        custody["epoch"] == 288
            && custody["plan"] == json!(spec)
            && custody["admission"] == *admission
            && custody["invocation_id"] == iid
            && custody["remote_ciphertext_sha256_verified"] == true
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["publication_authorized"] == false,
        "epoch 288 observed holding invocation has no accepted custody"
    );
    let records = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let result: Value = serde_json::from_slice(&records)?;
    ensure!(
        result["UNIT"] == unit && result["INVOCATION_ID"] == iid,
        "epoch 288 holding PID 1 exit differs"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn shard_launch(shard: u8, iid: &str, pid: &str) -> Value {
        json!({
            "shard": shard,
            "actual": {
                "Id": ACCOUNTS_UNIT,
                "LoadState": "loaded",
                "InvocationID": iid,
                "MainPID": pid,
                "NRestarts": "0",
                "ActiveState": "active",
                "SubState": "running",
                "Result": "success",
                "ControlGroup": format!("/system.slice/{ACCOUNTS_UNIT}"),
                "ExecStart": format!(
                    "{{ path=/bin/park ; argv[]=/bin/park {shard} ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid={pid} ; code=(null) ; status=0/0 }}"
                ),
            },
        })
    }

    #[test]
    fn successor_matches_live_admission_and_replaces_only_a_distinct_shard() -> Result<()> {
        let previous = shard_launch(0, &"a".repeat(32), "100");
        let next = shard_launch(1, &"b".repeat(32), "101");
        validate_successor(&previous, &next, &next["actual"])?;

        let same_shard = shard_launch(0, &"b".repeat(32), "101");
        assert!(validate_successor(&previous, &same_shard, &same_shard["actual"]).is_err());
        let reused_invocation = shard_launch(1, &"a".repeat(32), "101");
        assert!(
            validate_successor(&previous, &reused_invocation, &reused_invocation["actual"])
                .is_err()
        );
        let other_owner = shard_launch(1, &"c".repeat(32), "102");
        assert!(validate_successor(&previous, &next, &other_owner["actual"]).is_err());
        Ok(())
    }
}
