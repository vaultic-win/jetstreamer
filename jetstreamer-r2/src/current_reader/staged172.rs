use super::*;

const BUCKET: &str = "solana-archive-with-accounts-data";
const KEY: &str = "epoch-172.jet";
const LENGTH: u64 = 114_876_760_099;
const ETAG: &str = "e7cb2c8503992579251ac0b971eec4dc-1712";
const SHA256: &str = "277695cb2f889e4345faa671827418d3e8e654a5b711c76c23bd2d47c034c240";
const UNIT: &str = "horizon-retained-publish-172-20261129-v1.service";
const INVOCATION: &str = "8f7c7aba64f84a588ca5f4832bc12982";
const PUBLIC: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
const RETAINED: &str = "/home/sol/.jetstreamer-private/anza-166-collected-terminal-20261202.oxlwmZwC/EPOCH172_RETAINED_PLAYBACK.json";
const RETAINED_SHA: &str = "3287939e6d8092e65a2e862287a9f9bad7f5b1ceb57a72c6c02f1cea1c0887d8";
const RUN: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch172-exact-publication-v1/publication-scratch/epoch-172-3034951-1796179658225070070";
const INVENTORY_SHA: &str = "0ea9632efb5838769a2521880f28b088a93c43b1a7a1209ab764565367be9827";

fn field(doc: &Value, key: &str) -> Result<Bound> {
    serde_json::from_value(doc[key].clone()).with_context(|| format!("invalid retained {key}"))
}

fn journal(witness: &Value, selector: &[&str]) -> Result<Value> {
    let cursor = witness["__CURSOR"]
        .as_str()
        .context("missing retained cursor")?;
    let query = Command::new("/usr/bin/journalctl")
        .args([
            "--quiet",
            "--no-pager",
            "--output=json",
            "-n",
            "1",
            "--cursor",
            cursor,
        ])
        .args(selector)
        .output()?;
    ensure!(
        query.status.success() && query.stderr.is_empty(),
        "retained journal query failed"
    );
    let row: Value = serde_json::from_slice(&query.stdout)?;
    for key in ["__CURSOR", "MESSAGE", "__REALTIME_TIMESTAMP"] {
        ensure!(
            row[key] == witness[key],
            "retained journal event changed {key}"
        );
    }
    Ok(row)
}

fn verify_terminal(retained: &Value) -> Result<()> {
    let unit = format!("_SYSTEMD_UNIT={UNIT}");
    let invocation = format!("_SYSTEMD_INVOCATION_ID={INVOCATION}");
    let readback = journal(
        &retained["whole_object_readback"],
        &[&unit, &invocation, "_PID=3034951"],
    )?;
    let event: Value = serde_json::from_str(
        readback["MESSAGE"]
            .as_str()
            .context("missing R2 readback event")?,
    )?;
    ensure!(
        event["event"] == "r2-readback-verified"
            && event["key"] == KEY
            && event["hashed_bytes"] == LENGTH
            && event["total_bytes"] == LENGTH
            && event["whole_file_sha256_verified"] == true,
        "incomplete original authenticated whole-object readback"
    );
    journal(&retained["public_completion"], &[&unit, &invocation])?;
    let native = journal(
        &retained["parent_refusal"][1],
        &[
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={INVOCATION}"),
        ],
    )?;
    ensure!(
        native["MESSAGE"]
            .as_str()
            .is_some_and(|m| m.ends_with("status=1/FAILURE")),
        "original publisher did not close after the reader source refusal"
    );
    Ok(())
}

impl Gate {
    pub(crate) fn resume_staged172(
        binding: Bound,
        archive: &Path,
        remote: RemoteObject,
        public_origin: &str,
    ) -> Result<Self> {
        ensure!(
            unsafe { libc::geteuid() } == 0
                && remote.bucket == BUCKET
                && remote.key == KEY
                && remote.length == LENGTH
                && remote.etag == ETAG
                && remote.sha256 == SHA256
                && public_origin == PUBLIC,
            "different epoch 172 retained archive identity"
        );
        let evidence = Bound {
            path: RETAINED.into(),
            sha256: RETAINED_SHA.into(),
        };
        let retained = bound_json(&evidence)?;
        ensure!(
            retained["epoch"] == 172
                && retained["uploader_unit"] == UNIT
                && retained["uploader_invocation"] == INVOCATION
                && retained["local_and_public_reports_equal"] == true
                && retained["sidecar_present"] == false
                && retained["publication_authorized"] == false,
            "different retained playback or original publisher"
        );
        verify_terminal(&retained)?;
        let original_plan = field(&retained, "original_plan")?;
        let prior: Plan = serde_json::from_value(bound_json(&original_plan)?)?;
        let plan: Plan = serde_json::from_value(bound_json(&binding)?)?;
        let qualification = qualified_reader(&plan)?;
        ensure!(
            plan.schema == prior.schema
                && plan.reader_commit == prior.reader_commit
                && plan.origin_url == prior.origin_url
                && plan.pipeline == prior.pipeline
                && plan.full_verifier == prior.full_verifier
                && plan.qualification == prior.qualification
                && plan.threads == 2
                && prior.threads == 2
                && plan.epoch_expectations.get(&172) == prior.epoch_expectations.get(&172)
                && plan.maximum_archive_bytes >= LENGTH,
            "replacement reader plan differs from retained verification"
        );
        let boundary: EpochExpectation = serde_json::from_value(bound_json(
            plan.epoch_expectations
                .get(&172)
                .context("missing exact epoch 172 boundary evidence")?,
        )?)?;
        for item in &boundary.independent_evidence {
            bound_file(item)?;
        }
        let full = full_arguments(archive, 172, plan.threads, &boundary)?;
        let local_acceptance = field(&retained, "local_acceptance")?;
        let local = bound_json(&local_acceptance)?;
        let local_ref = field(&retained, "local_playback")?;
        let local_report = bound_json(&local_ref)?;
        ensure!(
            local["schema"] == "horizon-current-reader-local-acceptance-v1"
                && local["reader_plan"] == json!(original_plan)
                && local["full_exit_code"] == 0
                && local["full_invocation"] == json!(full)
                && local["full_verifier"] == json!(plan.full_verifier)
                && local["local_playback"]["report"] == local_report
                && local["local_playback"]["report_binding"] == json!(local_ref)
                && local["local_playback"]["pipeline"] == json!(plan.pipeline)
                && local["local_playback"]["process_exit_code"] == 0
                && local["minimum_thread_stack_bytes"]
                    == json!(qualification.minimum_thread_stack_bytes),
            "different retained local full or plugin verification"
        );
        let local_invocation: Vec<String> =
            serde_json::from_value(local["local_playback"]["invocation"].clone())?;
        let source = archive
            .parent()
            .and_then(Path::to_str)
            .context("missing archive parent")?;
        validate_report(&local_report, 172, source, &local_invocation)?;
        let remote_ref = field(&retained, "public_playback")?;
        let remote_report = bound_json(&remote_ref)?;
        let inventory = Bound {
            path: Path::new(RUN).join("public-archive-inventory.json"),
            sha256: INVENTORY_SHA.into(),
        };
        let inventory_doc = bound_json(&inventory)?;
        ensure!(
            inventory_doc["bucket"] == BUCKET
                && inventory_doc["objects"]
                    == json!([
                        {"epoch":172,"key":KEY,"bytes":LENGTH,"etag":format!("\"{ETAG}\"")}
                    ]),
            "different retained strong ETag inventory"
        );
        let remote_args = vec![
            plan.pipeline.path.to_string_lossy().into_owned(),
            "172".into(),
            PUBLIC.into(),
            "--verify-only".into(),
            "--threads".into(),
            "2".into(),
            "--verification-report".into(),
            remote_ref.path.to_string_lossy().into_owned(),
            "--archive-inventory".into(),
            inventory.path.to_string_lossy().into_owned(),
        ];
        validate_report(&remote_report, 172, public_origin, &remote_args)?;
        let remote_playback = json!({"report":remote_report,"report_binding":remote_ref,
            "pipeline":plan.pipeline,"invocation":remote_args,"process_exit_code":0});
        let local_playback = local["local_playback"].clone();
        matching_playback(&local_playback, &remote_playback)?;
        private_directory(&plan.scratch_directory)?;
        check_readback_capacity(&plan, 0)?;
        current_branch(&plan)?;
        let directory = plan.scratch_directory.join(format!(
            "epoch-172-retained-{}-{}",
            std::process::id(),
            SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()
        ));
        fs::DirBuilder::new().mode(0o700).create(&directory)?;
        Ok(Self {
            plan,
            plan_binding: binding,
            epoch: 172,
            length: LENGTH,
            digest: SHA256.into(),
            directory,
            retained: None,
            local_playback,
            remote_playback: Some(json!({"object":remote,"public_origin":public_origin,
                "archive_inventory":inventory,"playback":remote_playback,"retained_readback":evidence,
                "retained_local_acceptance":local_acceptance})),
            minimum_thread_stack_bytes: qualification.minimum_thread_stack_bytes,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires the sealed epoch 172 files, live Git origin and retained journal"]
    fn authenticates_the_exact_retained_readback_and_both_playbacks() {
        let retained = bound_json(&Bound {
            path: RETAINED.into(),
            sha256: RETAINED_SHA.into(),
        })
        .unwrap();
        let original = field(&retained, "original_plan").unwrap();
        let mut plan = bound_json(&original).unwrap();
        let directory = tempfile::tempdir().unwrap();
        plan["scratch_directory"] = json!(directory.path());
        let replacement = write_json(&directory.path().join("plan.json"), &plan).unwrap();
        let local = bound_json(&field(&retained, "local_acceptance").unwrap()).unwrap();
        let archive = Path::new(local["full_invocation"][0].as_str().unwrap());
        let object = |etag: &str| RemoteObject {
            bucket: BUCKET.into(),
            key: KEY.into(),
            length: LENGTH,
            sha256: SHA256.into(),
            etag: etag.into(),
        };
        assert!(
            Gate::resume_staged172(replacement.clone(), archive, object("changed"), PUBLIC)
                .is_err()
        );
        let gate = Gate::resume_staged172(replacement, archive, object(ETAG), PUBLIC).unwrap();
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
