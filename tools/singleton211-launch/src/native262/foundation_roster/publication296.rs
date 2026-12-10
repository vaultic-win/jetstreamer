//! Account for the bounded ordinary uploader after epoch 296 verification drains.
use super::*;

pub(super) const UNIT: &str = "horizon-upload-296-current-reader-v1.service";
pub(super) const RESUME_UNIT: &str = "horizon-upload-296-multipart-resume-v1.service";
pub(super) const RESUME_RETRY_UNIT: &str = "horizon-upload-296-multipart-resume-v2.service";
pub(super) const RESUME_CPUS: &str = "16-19";
pub(super) const RESUME_EXCLUSIVE: &str = "16-19,80-83";
pub(super) const EVIDENCE: u64 = 1 << 30;
const MEMORY: u64 = 32 << 30;
const STATE: &str = "/var/lib/jetstreamer/horizon296-v4-publication-v1";
const VERIFY_DRAIN: &str =
    "/var/lib/jetstreamer/horizon296-v4-private-verification-v1/verified-drain.json";
const VERIFIER: &str = "foundation-296-v4-private-verification-v1.service";
const ARCHIVE: &str = "/var/lib/jetstreamer/horizon296-v4-private-assembly-v2/output/epoch-296.jet";
const VIEW: &str = "/var/lib/jetstreamer/horizon296-v4-publication-v1/view/epoch-296.jet";

fn check_projection(process: &Path, archive: &Value) -> Result<()> {
    let actual = identity(Path::new(ARCHIVE))?;
    let projected = process.join("root").join(VIEW.trim_start_matches('/'));
    let mapped = fs::symlink_metadata(projected)?;
    let stamp = &archive["identity"];
    ensure!(
        mapped.is_file()
            && metadata_identity(&mapped) == actual
            && actual.3 == 0
            && archive["path"] == ARCHIVE
            && archive["bytes"] == actual.2
            && stamp["device"] == actual.0
            && stamp["inode"] == actual.1
            && stamp["length"] == actual.2
            && stamp["mtime_ns"] == actual.6 * 1_000_000_000 + actual.7
            && stamp["ctime_ns"] == actual.8 * 1_000_000_000 + actual.9,
        "epoch 296 delivery archive projection changed its verified source inode"
    );
    let mounts = fs::read_to_string(process.join("mountinfo"))?;
    let mut view = mounts.lines().filter_map(|line| {
        let fields = line.split_whitespace().collect::<Vec<_>>();
        (fields.get(4) == Some(&VIEW)).then_some(fields)
    });
    ensure!(
        view.next()
            .and_then(|fields| fields.get(5).copied())
            .is_some_and(|flags| flags.split(',').any(|flag| flag == "ro"))
            && view.next().is_none(),
        "epoch 296 delivery lost its single read-only archive bind"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let state = Path::new(STATE);
    let path = state.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let booked = admission.sealed()?;
    let image = binding(&booked["artifact"])?;
    image.artifact()?;
    let build = binding(&booked["build"])?;
    let built = build.sealed()?;
    let build_base = build
        .path
        .parent()
        .and_then(Path::parent)
        .context("epoch 296 build scope")?;
    let build_version = build_base
        .file_name()
        .and_then(|value| value.to_str())
        .and_then(|name| name.strip_prefix("horizon296-publication-linked-build-v"))
        .context("epoch 296 publisher build generation")?;
    ensure!(
        build_base.parent() == Some(Path::new("/var/lib/jetstreamer"))
            && build_version
                .parse::<u64>()
                .is_ok_and(|version| version > 0)
            && build.path == build_base.join("output/build.json")
            && image.path == build_base.join("output/jetstreamer-r2")
            && built["schema"] == "foundation-epoch296-publisher-build-v1"
            && built["artifact"] == booked["artifact"],
        "invalid epoch 296 publisher build binding"
    );
    let reader = binding(&booked["reader_plan"])?;
    let plan = reader.sealed()?;
    let verification = binding(&booked["verification"])?;
    let verified = verification.sealed()?;
    let census = binding(&booked["census"])?.sealed()?;

    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},RuntimeMaxUSec"))?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let sidecar = binding(&booked["sidecar"])?;
    let digest = text(&booked["archive"], "sha256")?;
    let argv = [
        image.path.to_str().context("publisher executable")?,
        "sync",
        concat!("/var/lib/jetstreamer/horizon296-v4-publication-v1", "/view"),
        "--epochs",
        "296-296",
        "--current-reader-plan",
        "/var/lib/jetstreamer/horizon296-v4-publication-v1/reader-plan.json",
        "--current-reader-plan-sha256",
        reader.sha256.as_str(),
        "--receipt-directory",
        "/var/lib/jetstreamer/horizon296-v4-publication-v1/receipts",
        "--concurrency",
        "1",
        "--foundation-296-verification-sha256",
        verification.sha256.as_str(),
    ];
    ensure!(
        record["schema"] == "foundation-epoch296-publication-launch-v1"
            && record["process_start_ticks"] == ticks
            && record["argv"] == json!(argv)
            && record["artifact"] == booked["artifact"]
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
            && booked["schema"] == "foundation-epoch296-publication-admission-v1"
            && booked["unit"] == UNIT
            && booked["epoch"] == 296
            && booked["ordinary_sync_admitted"] == true
            && booked["archive_copy_bytes"] == 0
            && booked["ram_bytes"] == MEMORY
            && booked["home_bytes"] == EVIDENCE
            && booked["runtime_seconds"] == 86_400
            && booked["cpus"] == json!([18, 19, 20, 21])
            && booked["mount_target"] == VIEW
            && booked["argv"] == record["argv"]
            && reader.path == state.join("reader-plan.json")
            && plan["threads"] == 4
            && verification.path == Path::new(VERIFY_DRAIN)
            && verified["schema"] == "foundation-epoch296-v4-private-verification-drain-v1"
            && verified["publication_authorized"] == false
            && !text(&verified, "pid1_success_cursor")?.is_empty()
            && verified["archive"] == booked["archive"]
            && sidecar.path == state.join("view/epoch-296.jet.sha256")
            && hex(digest, 64)
            && sidecar.bytes(true)? == format!("{digest}  epoch-296.jet\n").as_bytes()
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["admission_issued"] == false
            && census["publication_authorized"] == false
            && census["capacity"]["fits"] == true
            && census["capacity"]["protected_226_suffix_state"] == "verified-closed"
            && census["owners"][VERIFIER].is_null()
            && owner["AllowedCPUs"] == assembly296::CPUS
            && owner["RuntimeMaxUSec"] == "1d"
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == (argv.join("\0") + "\0").as_bytes(),
        "epoch 296 publisher changed its exact sync, verifier proof or bounded scope"
    );
    check_projection(&process, &booked["archive"])?;
    ensure!(
        process_ticks(pid)? == ticks,
        "epoch 296 publisher changed during the roster measurement"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

pub(super) fn active_resume(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    let (state, launch_sha256) = match unit {
        RESUME_UNIT => (
            Path::new("/var/lib/jetstreamer/horizon296-multipart-resume-live-v1"),
            "9917331a0c6d001fe4a46581cb51ca291ef516ef0c8a6c4a95242c523ee025f7".into(),
        ),
        RESUME_RETRY_UNIT => {
            let state = Path::new("/var/lib/jetstreamer/horizon296-multipart-resume-live-v2");
            let path = state.join("launch.json");
            trusted_parents(&path)?;
            (state, hash(&path)?)
        }
        _ => anyhow::bail!("unrecognized epoch 296 multipart resume owner"),
    };
    let launch = Bound::new(state.join("launch.json"), launch_sha256);
    let record = launch.sealed()?;
    let admission = Bound::new(state.join("admission.json"), text(&record, "admission_sha256")?);
    let booked = admission.sealed()?;
    let image = binding(&booked["actor"])?;
    image.artifact()?;
    if unit == RESUME_RETRY_UNIT {
        let build_root = Path::new("/var/lib/jetstreamer/horizon296-prior-boot-resume-build-v1");
        let drain = binding(&booked["build_drain"])?;
        let built = drain.sealed()?;
        let build = binding(&built["build"])?;
        let result = build.sealed()?;
        ensure!(
            drain.path == build_root.join("verified-drain.json")
                && build.path == build_root.join("output/build.json")
                && image.path == build_root.join("output/jetstreamer-r2")
                && built["schema"] == "foundation-296-prior-boot-publisher-build-drain-v1"
                && built["artifact"] == booked["actor"]
                && result["artifact"] == booked["actor"]
                && !text(&built, "pid1_success_cursor")?.is_empty(),
            "epoch 296 resume retry lacks its exact qualified compiler drain"
        );
    }
    let reader = binding(&booked["reader_plan"])?;
    let plan = reader.sealed()?;
    let verification = binding(&booked["verification"])?;
    let verified = verification.sealed()?;
    let resume = Bound::new(
        "/var/lib/jetstreamer/horizon296-multipart-resume-build-v1/resume-plan.json",
        text(&booked, "resume_plan_sha256")?,
    );
    let parts = resume.sealed()?;
    let owner = n.show_fields(unit, &format!("{OWNER_FIELDS},RuntimeMaxUSec"))?;
    let invocation = text(&record["owner"], "InvocationID")?;
    let memory = live::finite_owner(&owner, unit, invocation, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let receipts = state.join("receipts");
    let argv = [
        image.path.to_str().context("resume publisher executable")?,
        "sync",
        concat!("/var/lib/jetstreamer/horizon296-v4-publication-v1", "/view"),
        "--epochs",
        "296-296",
        "--current-reader-plan",
        reader.path.to_str().context("reader plan path")?,
        "--current-reader-plan-sha256",
        reader.sha256.as_str(),
        "--receipt-directory",
        receipts.to_str().context("resume receipt directory")?,
        "--concurrency",
        "1",
        "--foundation-296-verification-sha256",
        verification.sha256.as_str(),
        "--foundation-296-multipart-resume-plan",
        resume.path.to_str().context("multipart resume plan path")?,
        "--foundation-296-multipart-resume-sha256",
        resume.sha256.as_str(),
    ];
    ensure!(
        record["epoch"] == 296 && record["unit"] == unit
            && booked["epoch"] == 296 && booked["unit"] == unit
            && booked["boot_id"] == fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim()
            && booked["ram_cap"] == MEMORY && booked["disk_incremental"] == EVIDENCE
            && booked["allowed_cpus"] == json!([16, 17, 18, 19])
            && owner["AllowedCPUs"] == RESUME_CPUS && owner["RuntimeMaxUSec"] == "1d"
            && ["ActiveState", "MainPID", "ControlGroup", "MemoryMax", "MemorySwapMax"]
                .into_iter().all(|key| owner[key] == record["owner"][key])
            && reader.path == Path::new(STATE).join("reader-plan.json")
            && plan["threads"] == 4 && verification.path == Path::new(VERIFY_DRAIN)
            && verified["schema"] == "foundation-epoch296-v4-private-verification-drain-v1"
            && verified["archive"] == booked["archive"] && verified["publication_authorized"] == false
            && !text(&verified, "pid1_success_cursor")?.is_empty()
            && parts["schema"] == "foundation-epoch296-multipart-resume-v1"
            && parts["bucket"] == "solana-archive-with-accounts-data" && parts["key"] == "epoch-296.jet"
            && parts["sha256"] == booked["archive"]["sha256"] && parts["length"] == booked["archive"]["bytes"]
            && parts["minimum_prefix_parts"] == 2379
            && booked["argv"] == json!(argv)
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == (argv.join("\0") + "\0").as_bytes(),
        "epoch 296 resume publisher changed its exact invocation, inputs or capacity scope"
    );
    check_projection(&process, &booked["archive"])?;
    ensure!(process_ticks(pid)? == ticks, "epoch 296 resume publisher changed during census");
    Ok(AuxiliaryOwner { launch, owner, memory, ticks })
}

/// Validate the sampled delivery against the independently bound auxiliary owner.
/// Its disk and memory already enter the census through that owner's booking.
pub(super) fn reconcile_fleet(fleet: &mut Value, active: Option<&AuxiliaryOwner>) -> Result<()> {
    let rows = fleet["active"].as_array_mut().context("Foundation active roster")?;
    let Some(index) = rows.iter().position(|row| {
        row["epoch"] == 296 && row["phase"] == "upload-readback"
    }) else {
        return Ok(());
    };
    let row = &rows[index];
    let publisher = active.context("sampled epoch 296 delivery no longer has a live booking")?;
    ensure!(
        row["expected_invocation_id"] == publisher.owner["InvocationID"]
            && row["ordinary_replay_claim"] == false
            && row["unit"]["Id"] == publisher.owner["Id"]
            && matches!(row["unit"]["Id"].as_str(), Some(UNIT | RESUME_UNIT | RESUME_RETRY_UNIT))
            && rows.iter().filter(|row| row["epoch"] == 296).count() == 1,
        "epoch 296 sampled publisher identity or ownership differs"
    );
    live::same_owner(&row["unit"], &publisher.owner)?;
    rows.remove(index);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reconciles_only_the_exact_booked_publisher() {
        let owner = json!({
            "Id": UNIT, "MainPID":"296", "InvocationID":"publisher", "ActiveState":"active",
            "SubState":"running","NRestarts":"0","Result":"success","LoadState":"loaded",
            "ControlGroup":"/system.slice/epoch296",
            "ExecStart":"{ path=/uploader ; argv[]=/uploader 296 ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=296 ; code=(null) ; status=0/0 }",
        });
        let mut publisher = AuxiliaryOwner {
            launch: Bound::new("/test/296.json", "test"),
            owner: owner.clone(), memory: MEMORY, ticks: 296,
        };
        let row = json!({"epoch":296,"phase":"upload-readback","expected_invocation_id":"publisher",
                         "ordinary_replay_claim":false,"unit":owner});
        let sibling = json!({"epoch":264,"phase":"diagnostic-qualification"});
        let sample = json!({"active":[row,sibling]});
        assert!(reconcile_fleet(&mut sample.clone(), None).is_err());
        let mut changed = sample.clone();
        changed["active"][0]["unit"]["MainPID"] = json!("297");
        assert!(reconcile_fleet(&mut changed, Some(&publisher)).is_err());
        let mut duplicate = sample.clone();
        duplicate["active"].as_array_mut().unwrap().push(row);
        assert!(reconcile_fleet(&mut duplicate, Some(&publisher)).is_err());
        let mut exact = sample.clone();
        reconcile_fleet(&mut exact, Some(&publisher)).unwrap();
        assert_eq!(exact["active"], json!([sibling]));

        publisher.owner["Id"] = json!(RESUME_UNIT);
        assert!(reconcile_fleet(&mut sample.clone(), Some(&publisher)).is_err());
        let mut resumed = sample;
        resumed["active"][0]["unit"]["Id"] = json!(RESUME_UNIT);
        reconcile_fleet(&mut resumed, Some(&publisher)).unwrap();
        assert_eq!(resumed["active"], json!([sibling]));
    }
}
