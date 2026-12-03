use super::*;

const EPOCH: u64 = 258;
const BUCKET: &str = "solana-archive-with-accounts-data";
const KEY: &str = "epoch-258.jet";
const LENGTH: u64 = 190_188_440_881;
const ETAG: &str = "1467fcde078a2fa23a59b5b362132adf-2835";
const SHA256: &str = "367c68c8ec5f09800b8b80aa366e4f8315d3812428c4dbb494ccb04ad9bd61b3";
const PUBLIC: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
const UNIT: &str = "horizon-upload-258-current-reader-v4.service";
const INVOCATION: &str = "8fb8d9af21904420b5c4ef3aa1bec950";
const RETAINED: &str =
    "/var/lib/jetstreamer/horizon258-retained-public-playback-8fb8d9af-v1/retained-playback.json";
const RETAINED_SHA: &str = "d208b11b32af4ccbdd71a274861d63848d9b661c9c6b6542145bb4b14cfa844d";
const READER_COMMIT: &str = "6c24b48658a402fa9ff354b659cc70fd5bd621cc";
const MAIN_SHA: &str = "fb8686c79a884d88f02b55bf91c6aa4f7ec96877bebb8e230314fea06ebba395";

pub(super) struct RetainedPlayback {
    pub(super) epoch: u64,
    pub(super) key: &'static str,
    pub(super) length: u64,
    pub(super) etag: &'static str,
    pub(super) sha256: &'static str,
    pub(super) unit: &'static str,
    pub(super) invocation: &'static str,
    pub(super) uploader_pid: &'static str,
    pub(super) retained: &'static str,
    pub(super) retained_sha: &'static str,
    pub(super) reader_commit: &'static str,
    pub(super) qualification_sha: &'static str,
}

const EPOCH258: RetainedPlayback = RetainedPlayback {
    epoch: EPOCH,
    key: KEY,
    length: LENGTH,
    etag: ETAG,
    sha256: SHA256,
    unit: UNIT,
    invocation: INVOCATION,
    uploader_pid: "1503724",
    retained: RETAINED,
    retained_sha: RETAINED_SHA,
    reader_commit: READER_COMMIT,
    qualification_sha: MAIN_SHA,
};

fn evidence(doc: &Value, key: &str) -> Result<Bound> {
    serde_json::from_value(doc[key].clone())
        .with_context(|| format!("invalid retained playback {key}"))
}

fn verify_terminal(profile: &RetainedPlayback, retained: &Value) -> Result<()> {
    let launch = bound_json(&evidence(retained, "launch")?)?;
    let booking = evidence(retained, "booking")?;
    ensure!(
        launch["booking"] == json!(booking)
            && launch["owner"]["Id"] == profile.unit
            && launch["owner"]["InvocationID"] == profile.invocation
            && launch["owner"]["MainPID"] == profile.uploader_pid
            && bound_json(&booking)?["reader_plan"] == retained["original_plan"],
        "retained playback differs from its launch"
    );
    let journal = Command::new("/usr/bin/journalctl")
        .args([
            "--boot",
            "--quiet",
            "--no-pager",
            "--output=json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", profile.unit),
            &format!("INVOCATION_ID={}", profile.invocation),
            "MESSAGE_ID=d9b373ed55a64feb8242e02dbe79a49c",
        ])
        .output()?;
    ensure!(
        journal.status.success() && journal.stderr.is_empty(),
        "retained exit journal unavailable"
    );
    let exited: Value = serde_json::from_slice(&journal.stdout)?;
    ensure!(
        exited["__CURSOR"] == retained["pid1"]["__CURSOR"]
            && exited["UNIT_RESULT"] == "exit-code"
            && exited["UNIT"] == profile.unit
            && exited["INVOCATION_ID"] == profile.invocation
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(profile.unit)
                .exists(),
        "retained publisher did not drain"
    );

    let log = evidence(retained, "operation_log")?;
    bound_file(&log)?;
    ensure!(
        fs::metadata(&log.path)?.len() <= 1024 * 1024,
        "oversized retained operation log"
    );
    let log = fs::read_to_string(&log.path)?;
    let (before_playback, after_playback) = log
        .rsplit_once(&format!(
            "horizon pipeline: epoch {} complete",
            profile.epoch
        ))
        .context("missing retained public playback completion")?;
    let readback = &retained["readback"];
    ensure!(
        readback["event"] == "r2-readback-verified"
            && readback["key"] == profile.key
            && readback["hashed_bytes"] == profile.length
            && readback["total_bytes"] == profile.length
            && readback["whole_file_sha256_verified"] == true
            && before_playback
                .lines()
                .any(|line| serde_json::from_str::<Value>(line).ok().as_ref() == Some(readback))
            && after_playback.contains("local source revalidation complete")
            && after_playback.contains(
                "reviewed transition requires exact original artifact/features acceptance"
            ),
        "retained readback, final revalidation or reader-only refusal is missing"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires Foundation's sealed epoch 258 files, live Git origin and PID 1 journal"]
    fn accepts_only_the_exact_drained_and_fully_verified_staged_object() {
        let retained = bound_json(&Bound {
            path: RETAINED.into(),
            sha256: RETAINED_SHA.into(),
        })
        .unwrap();
        let original = evidence(&retained, "original_plan").unwrap();
        let mut plan = bound_json(&original).unwrap();
        let directory = tempfile::tempdir().unwrap();
        plan["scratch_directory"] = json!(directory.path());
        plan["reader_commit"] = json!(READER_COMMIT);
        plan["qualification"] = json!({
            "path":"/var/lib/jetstreamer/horizon-foundation-current-reader-6c24b4865-equivalence-v1/main-acceptance.json",
            "sha256":MAIN_SHA,
        });
        let replacement = write_json(&directory.path().join("plan.json"), &plan).unwrap();
        let local = bound_json(&evidence(&retained, "local_acceptance").unwrap()).unwrap();
        let archive = Path::new(local["full_invocation"][0].as_str().unwrap());
        let object = |etag: &str| RemoteObject {
            bucket: BUCKET.into(),
            key: KEY.into(),
            length: LENGTH,
            etag: etag.into(),
            sha256: SHA256.into(),
        };
        assert!(
            Gate::resume_staged258(replacement.clone(), archive, object("wrong"), PUBLIC).is_err()
        );
        assert!(Gate::resume_staged258(original, archive, object(ETAG), PUBLIC).is_err());
        let gate = Gate::resume_staged258(replacement, archive, object(ETAG), PUBLIC).unwrap();
        let receipt = bound_json(&gate.publication_receipt().unwrap()).unwrap();
        assert_eq!(
            receipt["remote_playback"]["retained_readback"]["sha256"],
            RETAINED_SHA
        );
        assert_eq!(
            receipt["remote_playback"]["playback"]["report"]["report"]["slots"],
            432000
        );
        assert_eq!(receipt["readiness_sidecar_committed"], false);
    }
}

impl Gate {
    pub(crate) fn resume_staged258(
        binding: Bound,
        archive: &Path,
        remote: RemoteObject,
        public_origin: &str,
    ) -> Result<Self> {
        Self::resume_retained_playback(&EPOCH258, binding, archive, remote, public_origin)
    }

    pub(super) fn resume_retained_playback(
        profile: &RetainedPlayback,
        binding: Bound,
        archive: &Path,
        remote: RemoteObject,
        public_origin: &str,
    ) -> Result<Self> {
        ensure!(
            unsafe { libc::geteuid() } == 0
                && remote.bucket == BUCKET
                && remote.key == profile.key
                && remote.length == profile.length
                && remote.etag == profile.etag
                && remote.sha256 == profile.sha256
                && public_origin == PUBLIC,
            "different retained archive identity"
        );
        let retained_ref = Bound {
            path: profile.retained.into(),
            sha256: profile.retained_sha.into(),
        };
        let retained = bound_json(&retained_ref)?;
        let authenticated_inventory = bound_json(&evidence(&retained, "authenticated_inventory")?)?;
        ensure!(
            retained["schema"]
                == format!(
                    "foundation-epoch{}-retained-public-playback-v1",
                    profile.epoch
                )
                && retained["epoch"] == profile.epoch
                && retained["uploader_unit"] == profile.unit
                && retained["uploader_invocation"] == profile.invocation
                && retained["sidecar_present"] == false
                && retained["publication_authorized"] == false
                && authenticated_inventory["entries"] == json!([retained["archive"]])
                && retained["archive"]["archive_length"] == profile.length
                && retained["archive"]["archive_etag"] == profile.etag
                && retained["archive"]["archive_metadata_sha256"] == profile.sha256
                && retained["archive"]["state"] == "archive-only",
            "retained playback is not bound to the staged inventory"
        );
        verify_terminal(profile, &retained)?;

        let original = evidence(&retained, "original_plan")?;
        let prior: Plan = serde_json::from_value(bound_json(&original)?)?;
        let plan: Plan = serde_json::from_value(bound_json(&binding)?)?;
        ensure!(
            plan.schema == prior.schema
                && plan.repository == prior.repository
                && plan.origin_url == prior.origin_url
                && plan.reader_commit == profile.reader_commit
                && plan.qualification.sha256 == profile.qualification_sha
                && plan.pipeline == prior.pipeline
                && plan.full_verifier == prior.full_verifier
                && plan.threads == 8
                && prior.threads == 8
                && plan.epoch_expectations == prior.epoch_expectations
                && plan.maximum_archive_bytes >= profile.length,
            "retained replacement plan differs from the qualified retained playback"
        );
        let qualification = qualified_reader(&plan)?;
        let expectation: EpochExpectation = serde_json::from_value(bound_json(
            plan.epoch_expectations
                .get(&profile.epoch)
                .context("missing retained boundary")?,
        )?)?;
        for binding in &expectation.independent_evidence {
            bound_file(binding)?;
        }
        let full = full_arguments(archive, profile.epoch, plan.threads, &expectation)?;
        let acceptance = evidence(&retained, "local_acceptance")?;
        let local = bound_json(&acceptance)?;
        let local_ref = evidence(&retained, "local_playback")?;
        let local_report = bound_json(&local_ref)?;
        let local_playback = local["local_playback"].clone();
        let source = archive
            .parent()
            .and_then(Path::to_str)
            .context("missing local archive parent")?;
        let invocation = |source: &str, report: &Bound| {
            vec![
                plan.pipeline.path.to_string_lossy().into_owned(),
                profile.epoch.to_string(),
                source.into(),
                "--verify-only".into(),
                "--threads".into(),
                plan.threads.to_string(),
                "--verification-report".into(),
                report.path.to_string_lossy().into_owned(),
            ]
        };
        ensure!(
            local["schema"] == "horizon-current-reader-local-acceptance-v1"
                && local["reader_plan"] == json!(original)
                && local["full_exit_code"] == 0
                && local["full_invocation"] == json!(full)
                && local["full_verifier"] == json!(plan.full_verifier)
                && local["minimum_thread_stack_bytes"]
                    == json!(qualification.minimum_thread_stack_bytes)
                && local_playback["report_binding"] == json!(local_ref)
                && local_playback["report"] == local_report
                && local_playback["pipeline"] == json!(plan.pipeline)
                && local_playback["process_exit_code"] == 0,
            "retained local acceptance differs from the exact reader replay"
        );
        validate_report(
            &local_report,
            profile.epoch,
            source,
            &invocation(source, &local_ref),
        )?;
        let inventory = evidence(&retained, "public_archive_inventory")?;
        let inventory_doc = bound_json(&inventory)?;
        ensure!(
            inventory_doc["bucket"] == BUCKET
                && inventory_doc["objects"]
                    == json!([
                        {"epoch":profile.epoch,"key":profile.key,"bytes":profile.length,"etag":format!("\"{}\"", profile.etag)}
                    ]),
            "retained public playback used a different strong ETag"
        );
        let remote_ref = evidence(&retained, "public_playback")?;
        let remote_report = bound_json(&remote_ref)?;
        let mut remote_args = invocation(public_origin, &remote_ref);
        remote_args.extend([
            "--archive-inventory".into(),
            inventory.path.to_string_lossy().into_owned(),
        ]);
        validate_report(&remote_report, profile.epoch, public_origin, &remote_args)?;
        let remote_playback = json!({"report":remote_report,"report_binding":remote_ref,
            "pipeline":plan.pipeline,"invocation":remote_args,"process_exit_code":0});
        matching_playback(&local_playback, &remote_playback)?;
        private_directory(&plan.scratch_directory)?;
        check_readback_capacity(&plan, 0)?;
        current_branch(&plan)?;
        let directory = plan.scratch_directory.join(format!(
            "epoch-{}-retained-{}-{}",
            profile.epoch,
            std::process::id(),
            SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()
        ));
        fs::DirBuilder::new().mode(0o700).create(&directory)?;
        Ok(Self {
            plan,
            plan_binding: binding,
            epoch: profile.epoch,
            length: profile.length,
            digest: profile.sha256.into(),
            directory,
            retained: None,
            local_playback,
            remote_playback: Some(json!({"object":remote,"public_origin":public_origin,
                "archive_inventory":inventory,"playback":remote_playback,"retained_readback":retained_ref,
                "retained_local_acceptance":acceptance})),
            minimum_thread_stack_bytes: qualification.minimum_thread_stack_bytes,
        })
    }
}
