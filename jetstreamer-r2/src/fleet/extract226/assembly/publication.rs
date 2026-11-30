//! Prepare the independently verified assembly for the ordinary archive uploader.
use super::*;
use serde_json::Value;

pub(crate) mod launch;
mod staged;

const STATE: &str = "/home/sol/.jetstreamer-private/horizon226-publication-v1";
const REPOSITORY: &str =
    "/home/ubuntu/.jetstreamer-private/foundation-226-assembly-release.ELBaxQD7/tree";
const ORIGIN: &str = "git@github-matt-vaultic:vaultic-win/jetstreamer.git";
const READER: &str = "f14f41d9a06c741e1abf6eaa38d975c0f8c54af8";
const READER_QUALIFICATION: &str =
    "/var/lib/jetstreamer/horizon-public-images-f14f41d9-v1/main-acceptance.json";
const READER_QUALIFICATION_SHA: &str =
    "aed45f52b7f64664824739171cba617a4347975bdd05b7f3daba94c7d7224c0f";
const UPLOADER_BUILD: &str =
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/acceptance.json";
const UPLOADER_BUILD_SHA: &str = "65e531c3e79cfe5f1ce13f21ab31150b89505ecb699aaaf2897eb96a29203384";
const UPLOADER_QUALIFICATION: &str = "/home/sol/.jetstreamer-private/horizon-r2-reader-example-loopback-qualification-v1/qualification.json";
const UPLOADER_QUALIFICATION_SHA: &str =
    "84731834cba4f8391d63e5083b0a8807c1d7507148fc791f7026e356dce20d6d";
const ARCHIVE_NAME: &str = "epoch-226.jet";
const CHECKSUM_NAME: &str = "epoch-226.jet.sha256";
const HANDOFF_SCHEMA: &str = "foundation-epoch226-verified-publication-input-v1";

fn reference(path: impl AsRef<Path>, sha: &str) -> Value {
    json!({"path":path.as_ref(),"sha256":sha})
}

fn text<'a>(value: &'a Value, field: &str) -> Result<&'a str> {
    value[field]
        .as_str()
        .with_context(|| format!("epoch 226 missing {field}"))
}

fn sealed(path: &str, sha: &str) -> Result<Value> {
    sealed_json(&reference(path, sha), Path::new(path))
}

fn uploader() -> Result<Value> {
    let build = sealed(UPLOADER_BUILD, UPLOADER_BUILD_SHA)?;
    let passed = sealed(UPLOADER_QUALIFICATION, UPLOADER_QUALIFICATION_SHA)?;
    let qualification = sealed(READER_QUALIFICATION, READER_QUALIFICATION_SHA)?;
    ensure!(
        build["schema"] == "foundation-reader-example-equivalence-tools-v1"
            && build["reader_main_acceptance"]
                == reference(READER_QUALIFICATION, READER_QUALIFICATION_SHA)
            && passed["schema"] == "foundation-exact-reader-source-loopback-qualification-v1"
            && passed["build"] == build["runner"]
            && passed["authenticated_mock_sha256_readback"] == true
            && passed["mode_change_refused_before_full_local_or_remote_playback"] == true
            && qualification["reader_commit"] == READER
            && qualification["pipeline"] == reference(verify::PLUGIN, verify::PLUGIN_SHA)
            && qualification["full_verifier"] == reference(verify::FULL, verify::FULL_SHA),
        "epoch 226 uploader and sealed reader qualification differ"
    );
    let runner = &build["runner"];
    suffix::bytes(runner, Path::new(text(runner, "path")?), 128 << 20)?;
    Ok(runner.clone())
}

fn verified_artifact() -> Result<Value> {
    let state = Path::new(spec::VERIFY_STATE);
    let receipt_path = state.join("completion.json");
    let completed_ref = private157::file_binding(&receipt_path)
        .context("epoch 226 publication requires completed independent verification")?;
    let completed = sealed_json(&completed_ref, &receipt_path)?;
    let verifier = suffix::document(&state.join("cadence-registration.json"))?;
    let plan = sealed_json(&completed["plan"], &state.join("plan.json"))?;
    let terminal = sealed_json(&completed["terminal"], &path("terminal.json"))?;
    let launch = sealed_json(&terminal["launch"], &path("cadence-registration.json"))?;
    let invocation = text(&completed, "invocation_id")?;
    let (_, verify_exit) = drain::clean_success(spec::VERIFY_UNIT, invocation)?;
    let (_, assembly_exit) = drain::clean_success(spec::UNIT, text(&launch, "invocation_id")?)?;
    let archive = archive_identity()?.context("verified epoch 226 archive missing")?;
    let sha = &terminal["scope"]["archive_sha256"];
    let expectation_ref = reference(verify::EXPECTATION, verify::EXPECTATION_SHA);
    ensure!(
        completed["schema"] == "foundation-epoch226-assembly-verification-v1"
            && completed["epoch"] == 226
            && completed["independent_full_verified"] == true
            && completed["plugin_verified"] == true
            && completed["publication_authorized"] == false
            && completed["r2_mutations"] == false
            && terminal["schema"] == "foundation-epoch226-assembly-terminal-v1"
            && terminal["guard_drained"] == true
            && terminal["scope"]["pid1_exit"] == assembly_exit
            && terminal["scope"]["archive"] == archive
            && verifier["schema"] == spec::VERIFY_LAUNCH
            && verifier["actual"]["Id"] == spec::VERIFY_UNIT
            && verifier["actual"]["InvocationID"] == invocation
            && verifier["plan"] == completed["plan"]
            && verifier["terminal"] == completed["terminal"]
            && plan["schema"] == spec::VERIFY_PLAN
            && plan["terminal"] == completed["terminal"]
            && completed["archive"]["path"] == archive["path"]
            && completed["archive"]["identity"] == archive["identity"]
            && completed["archive"]["sha256"] == *sha
            && canonical_digest(sha)
            && completed["expectation"] == expectation_ref
            && !Path::new(text(&archive, "path")?)
                .with_extension("jet.sha256")
                .try_exists()?,
        "epoch 226 independent verification and assembly evidence differ"
    );
    let expected = sealed_json(&expectation_ref, Path::new(verify::EXPECTATION))?;
    let old_view = state.join("view");
    let full_args = verify::full_arguments(&old_view.join(ARCHIVE_NAME), &expected)?;
    let full = sealed_json(&completed["full"], &state.join("full.json"))?;
    resource_verify::validate_bound_child(
        &full,
        Path::new(verify::FULL),
        verify::FULL_SHA,
        &full_args,
    )?;
    let report_path = state.join("plugin-report.json");
    let plugin_args = verify::plugin_arguments(&old_view, &report_path);
    resource_verify::validate_bound_child(
        &completed["plugin"],
        Path::new(verify::PLUGIN),
        verify::PLUGIN_SHA,
        &plugin_args,
    )?;
    let report = root_bound_json(&completed["plugin_report"], &report_path, 0o022)?;
    verify::validate_plugin(&report, &old_view, &plugin_args)?;
    Ok(json!({
        "verification":completed_ref,"terminal":completed["terminal"],
        "archive":completed["archive"],"verifier_exit":verify_exit,"expectation":expectation_ref
    }))
}

fn check_projection(source: &Path, view: &Path, mounts: &str) -> Result<()> {
    let mut entries = mounts.lines().filter_map(|line| {
        let mut fields = line.split_ascii_whitespace();
        (fields.nth(4)? == view.to_str()?)
            .then(|| fields.next())
            .flatten()
    });
    ensure!(
        entries
            .next()
            .is_some_and(|flags| flags.split(',').any(|flag| flag == "ro"))
            && entries.next().is_none(),
        "epoch 226 upload path is not an exact read-only mount"
    );
    ensure!(
        source.canonicalize()? == source
            && view.canonicalize()? == view
            && regular_identity(source)? == regular_identity(view)?,
        "epoch 226 upload view is not the verified archive inode"
    );
    Ok(())
}

fn directory(directory: &Path) -> Result<()> {
    match fs::DirBuilder::new().mode(0o700).create(directory) {
        Ok(()) => {
            File::open(directory.parent().context("epoch 226 directory parent")?)?.sync_all()?
        }
        Err(error) if error.kind() == std::io::ErrorKind::AlreadyExists => {}
        Err(error) => return Err(error.into()),
    }
    let info = directory.symlink_metadata()?;
    ensure!(
        directory.canonicalize()? == directory
            && info.is_dir()
            && info.uid() == 0
            && info.mode() & 0o777 == 0o700,
        "epoch 226 publication directory is not root private"
    );
    Ok(())
}

fn metadata_file(path: &Path, bytes: &[u8]) -> Result<Value> {
    let evidence = suffix::reference(path, bytes);
    if path.try_exists()? {
        suffix::bytes(&evidence, path, 1 << 20)?;
        Ok(evidence)
    } else {
        suffix::write(path, bytes, 0o444)
    }
}

fn input(
    state: &Path,
    proof: &Value,
    uploader: &Value,
    staged: Option<staged::Input>,
) -> Result<Value> {
    let archive = &proof["archive"];
    let hash = text(archive, "sha256")?;
    let length = archive["identity"]["length"]
        .as_u64()
        .context("epoch 226 archive length")?;
    ensure!(
        length > 0 && canonical_digest(&archive["sha256"]),
        "invalid verified epoch 226 archive"
    );
    let source = Path::new(text(archive, "path")?);
    let view = state.join("view");
    let mounted = view.join(ARCHIVE_NAME);
    let checksum = view.join(CHECKSUM_NAME);
    let metadata = format!("{hash}  {ARCHIVE_NAME}\n");
    let plan_path = state.join("reader-plan.json");
    let mut plan = json!({
        "schema":"horizon-current-reader-plan-v1","repository":REPOSITORY,"origin_url":ORIGIN,
        "reader_commit":READER,"pipeline":reference(verify::PLUGIN,verify::PLUGIN_SHA),
        "full_verifier":reference(verify::FULL,verify::FULL_SHA),
        "qualification":reference(READER_QUALIFICATION,READER_QUALIFICATION_SHA),
        "scratch_directory":state.join("reader"),"threads":1,"maximum_archive_bytes":length,
        "minimum_free_bytes":SHARED_FLOOR,"epoch_expectations":{"226":proof["expectation"]}
    });
    if let Some(retry) = &staged {
        for (key, value) in &retry.reader {
            plan[key] = value.clone();
        }
    }
    for directory_path in [
        state.to_owned(),
        view.clone(),
        state.join("reader"),
        state.join("receipts"),
    ] {
        directory(&directory_path)?;
    }
    ensure!(
        fs::metadata(state)?.dev() == fs::metadata(source)?.dev(),
        "epoch 226 view filesystem differs"
    );
    metadata_file(&mounted, b"")?;
    let sidecar = metadata_file(&checksum, metadata.as_bytes())?;
    let reader_plan = metadata_file(&plan_path, &suffix::encode(&plan)?)?;
    let argv = json!([
        uploader["path"],
        "sync",
        view,
        "--epochs",
        "226-226",
        "--current-reader-plan",
        reader_plan["path"],
        "--current-reader-plan-sha256",
        reader_plan["sha256"],
        "--receipt-directory",
        state.join("receipts"),
        "--concurrency",
        "1"
    ]);
    let mut handoff = json!({
        "schema":HANDOFF_SCHEMA,"epoch":226,"artifact":proof,"uploader":uploader,"reader_plan":reader_plan,
        "sidecar":sidecar,"mount_source":source,"mount_target":mounted,
        "ordinary_upload_argv":argv,"archive_copy_bytes":0,"upload_admitted":false,"r2_mutations":false
    });
    if let Some(retry) = staged {
        handoff["schema"] = json!(staged::route::SCHEMA);
        handoff["ordinary_upload_argv"] = json!(staged::route::arguments(
            text(uploader, "path")?,
            text(&reader_plan, "sha256")?
        ));
        handoff["predecessor"] = retry.predecessor;
    }
    metadata_file(&state.join("handoff.json"), &suffix::encode(&handoff)?)
}

pub(crate) fn run() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    ensure!(
        unsafe { libc::geteuid() } == 0 && args.len() >= 3,
        "epoch 226 publication requires root"
    );
    let state = Path::new(STATE);
    match args[2].as_str() {
        "--check" if args.len() == 3 => {
            let image = uploader()?;
            println!(
                "{}",
                json!({"epoch":226,"uploader":image,"archive_copy_bytes":0,"prepared":false})
            );
        }
        "--check-staged" if args.len() == 3 => {
            let proof = verified_artifact()?;
            let previous = staged::predecessor(&proof)?;
            println!(
                "{}",
                json!({"epoch":226,"predecessor":previous,"archive":proof["archive"]})
            );
        }
        "--prepare" if args.len() == 3 => {
            ensure!(
                env::var("CODEX_THREAD_ID").as_deref() == Ok(suffix::THREAD),
                "Foundation controller changed"
            );
            let _lock = suffix::cadence_lock()?;
            let proof = verified_artifact()?;
            let image = uploader()?;
            println!("{}", input(state, &proof, &image, None)?);
        }
        "--prepare-staged" if args.len() == 6 && args[4] == "--qualification-sha256" => {
            ensure!(
                env::var("CODEX_THREAD_ID").as_deref() == Ok(suffix::THREAD),
                "Foundation controller changed"
            );
            let _lock = suffix::cadence_lock()?;
            let proof = verified_artifact()?;
            let image = uploader()?;
            let retry = staged::prepare(&proof, Path::new(&args[3]), &args[5])?;
            println!(
                "{}",
                input(Path::new(staged::route::STATE), &proof, &image, Some(retry))?
            );
        }
        operation @ ("--check-view" | "--check-staged-view")
            if args.len() == 5 && args[3] == "--handoff-sha256" =>
        {
            let is_staged = operation == "--check-staged-view";
            let state = if is_staged {
                Path::new(staged::route::STATE)
            } else {
                state
            };
            let schema = if is_staged {
                staged::route::SCHEMA
            } else {
                HANDOFF_SCHEMA
            };
            let filed = state.join("handoff.json");
            let handoff = sealed_json(&reference(&filed, &args[4]), &filed)?;
            let proof = verified_artifact()?;
            let target = state.join("view").join(ARCHIVE_NAME);
            let source = Path::new(text(&proof["archive"], "path")?);
            ensure!(
                handoff["schema"] == schema
                    && handoff["epoch"] == 226
                    && handoff["artifact"] == proof
                    && handoff["uploader"] == uploader()?
                    && handoff["mount_source"] == json!(source)
                    && handoff["mount_target"] == json!(target)
                    && handoff["archive_copy_bytes"] == 0
                    && handoff["upload_admitted"] == false,
                "foreign epoch 226 publication input"
            );
            if is_staged {
                staged::validate(&handoff)?;
            }
            check_projection(
                source,
                &target,
                &fs::read_to_string("/proc/self/mountinfo")?,
            )?;
            let sidecar = suffix::bytes(
                &handoff["sidecar"],
                &state.join("view").join(CHECKSUM_NAME),
                256,
            )?;
            ensure!(
                sidecar
                    == format!("{}  {ARCHIVE_NAME}\n", text(&proof["archive"], "sha256")?)
                        .into_bytes(),
                "epoch 226 canonical local checksum differs"
            );
            sealed_json(&handoff["reader_plan"], &state.join("reader-plan.json"))?;
            if is_staged {
                crate::current_reader::check_current_reader(&serde_json::from_value(
                    handoff["reader_plan"].clone(),
                )?)?;
            }
            println!(
                "{}",
                json!({"epoch":226,"same_inode_read_only":true,"archive_copy_bytes":0,"uploaded":false})
            );
        }
        _ => anyhow::bail!(
            "usage: prepare-epoch226-publication --check|--check-staged | --prepare | --prepare-staged MAIN_ACCEPTANCE --qualification-sha256 HEX | --check-view|--check-staged-view --handoff-sha256 HEX"
        ),
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn upload_projection_requires_exact_read_only_inode() -> Result<()> {
        let directory = tempfile::tempdir()?;
        let source = directory.path().join("unchanged.jet");
        let view = directory.path().join(ARCHIVE_NAME);
        fs::write(&source, b"archive")?;
        let line =
            |p: &Path, mode| format!("2 1 0:1 / {} {mode} - ext4 /dev/fixture ro\n", p.display());
        fs::write(&view, b"archive")?;
        assert!(check_projection(&source, &view, &line(&view, "ro")).is_err());
        assert!(check_projection(&source, &source, &line(&source, "ro")).is_ok());
        assert!(check_projection(&source, &source, &line(&source, "rw")).is_err());
        assert!(check_projection(&source, &source, &line(&view, "ro")).is_err());
        let duplicate = line(&source, "ro").repeat(2);
        assert!(check_projection(&source, &source, &duplicate).is_err());
        Ok(())
    }

    #[test]
    #[ignore = "requires the isolated systemd bind-mount fixture"]
    fn validates_real_read_only_mount_and_rejects_writable_alias() -> Result<()> {
        let base = PathBuf::from(env::var("HORIZON226_PROJECTION_FIXTURE")?);
        let source = base.join("source.jet");
        let read_only = base.join("readonly/epoch-226.jet");
        let writable = base.join("writable/epoch-226.jet");
        let mounts = fs::read_to_string("/proc/self/mountinfo")?;
        check_projection(&source, &read_only, &mounts)?;
        assert_eq!(regular_identity(&source)?, regular_identity(&writable)?);
        assert!(check_projection(&source, &writable, &mounts).is_err());
        Ok(())
    }
}
