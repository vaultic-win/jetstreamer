//! Price delivery of the exact verified epoch 226 assembly via its read-only view.
use super::*;
use crate::delivery226_stage as staged;

pub(super) const UNIT: &str = "horizon-upload-226-current-reader-v1.service";
pub(super) const CPU: &str = "16-23";
pub(super) const SCHEMA: &str = "foundation-epoch226-delivery-roster-binding-v1";
pub(super) const EXCLUSIVE: &str = "16-23,80-87";
pub(super) const MEMORY: u64 = assembly226::VERIFY_MEMORY;
pub(super) const RECEIPTS: u64 = 1 << 30;
const STATE: &str = "/home/sol/.jetstreamer-private/horizon226-publication-v1";
const UPLOADER: &str =
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2";
const UPLOADER_SHA: &str = "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b";

pub(super) fn publication_json(reference: &Bound, name: &str, retry: bool) -> Result<Value> {
    ensure!(
        reference.path == Path::new(state(retry)).join(name),
        "foreign epoch 226 publication metadata: {name}"
    );
    trusted_parents(&reference.path)?;
    Ok(serde_json::from_slice(&reference.bytes(true)?)?)
}

pub(super) fn state(retry: bool) -> &'static str {
    if retry { staged::STATE } else { STATE }
}

pub(super) fn unit(retry: bool) -> &'static str {
    if retry { staged::UNIT } else { UNIT }
}

pub(super) fn schema(retry: bool) -> &'static str {
    if retry { staged::QUOTE_SCHEMA } else { SCHEMA }
}

pub(super) fn is_staged(handoff: &Bound) -> bool {
    handoff.path == Path::new(staged::STATE).join("handoff.json")
}

pub(super) fn same_live_command(actual: &str, recorded: &str) -> Result<bool> {
    // PID1 can clear ExecStart history during daemon-reload. The caller
    // separately authenticates the live invocation, PID, and start ticks.
    Ok(periodic::stable_command(actual)? == periodic::stable_command(recorded)?)
}

fn route(handoff: &Value, retry: bool) -> Result<()> {
    let state = Path::new(state(retry));
    let view = state.join("view");
    let source = Path::new(assembly226::ROOT).join("output/epoch-226-worker-transition-v3.jet");
    let reader = binding(&handoff["reader_plan"])?;
    let (schema, arguments) = if retry {
        ensure!(
            handoff["predecessor"]["turnover"]
                == json!(Bound::new(staged::TURNOVER_PATH, staged::TURNOVER_SHA))
                && staged::archive_identity_matches(
                    &handoff["predecessor"]["remote_archive_identity"]
                )
                && handoff["artifact"]["archive"]["sha256"] == staged::SHA256
                && handoff["artifact"]["archive"]["identity"]["length"] == staged::LENGTH,
            "epoch 226 staged handoff differs from the verified predecessor"
        );
        (
            staged::SCHEMA,
            json!(staged::arguments(UPLOADER, &reader.sha256)),
        )
    } else {
        (
            "foundation-epoch226-verified-publication-input-v1",
            json!([
                UPLOADER,
                "sync",
                view,
                "--epochs",
                "226-226",
                "--current-reader-plan",
                reader.path,
                "--current-reader-plan-sha256",
                reader.sha256,
                "--receipt-directory",
                state.join("receipts"),
                "--concurrency",
                "1"
            ]),
        )
    };
    ensure!(
        handoff["schema"] == schema
            && handoff["epoch"] == 226
            && handoff["archive_copy_bytes"] == 0
            && handoff["upload_admitted"] == false
            && handoff["r2_mutations"] == false
            && handoff["artifact"]["archive"]["path"] == json!(source)
            && handoff["mount_source"] == json!(source)
            && handoff["mount_target"] == json!(view.join("epoch-226.jet"))
            && handoff["uploader"] == json!(Bound::new(UPLOADER, UPLOADER_SHA))
            && reader.path == state.join("reader-plan.json")
            && handoff["sidecar"]["path"] == json!(view.join("epoch-226.jet.sha256"))
            && handoff["ordinary_upload_argv"] == arguments,
        "epoch 226 delivery does not bind the original archive and ordinary no-copy uploader"
    );
    Ok(())
}

pub(super) fn claim(retry: bool) -> Result<Bound> {
    let path = Path::new(state(retry)).join("pipeline-claim.json");
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value, retry: bool) -> Result<bool> {
    let reference = binding(&booking["handoff"])?;
    let handoff = publication_json(&reference, "handoff.json", retry)?;
    route(&handoff, retry)?;
    let quote = &fit["assembly_226_delivery_quote"];
    let inventory_matches = if retry {
        staged::inventory_matches(&booking["authenticated_staged_archive"])
    } else {
        let inventory = &booking["authenticated_missing_pair"];
        inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && inventory["anomalies"] == 0
            && inventory["entries"].as_array().is_some_and(|rows| {
                rows.len() == 1 && rows[0]["epoch"] == 226 && rows[0]["state"] == "missing"
            })
    };
    Ok(booking["archive_copy_bytes"] == 0
        && booking["reader_plan"] == handoff["reader_plan"]
        && booking["uploader"] == handoff["uploader"]
        && inventory_matches
        && fit["schema"] == schema(retry)
        && fit["epoch"] == 226
        && quote["handoff"] == json!(reference)
        && quote["producer_unit"] == unit(retry)
        && quote["archive_copy_bytes"] == 0
        && quote["receipt_scratch_maximum_bytes"] == RECEIPTS
        && quote["candidate_memory_max_bytes"] == MEMORY
        && fit["capacity"]["candidate_disk_bytes"] == RECEIPTS
        && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
        && fit["capacity"]["cpus"] == "16 17 18 19 20 21 22 23"
        && launch["epoch"] == 226
        && launch["argv"] == handoff["ordinary_upload_argv"])
}

fn verification_closed(n: &mut Native, artifact: &Value) -> Result<()> {
    let (_, registration) = assembly226::verification_registration()?;
    let invocation = text(&registration["actual"], "InvocationID")?;
    let proof = binding(&artifact["verification"])?;
    let completed = proof.sealed()?;
    let current = n.show_fields(assembly226::VERIFY_UNIT,
        "Id,InvocationID,ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job,Result,ExecMainStatus,NRestarts")?;
    ensure!(
        proof.path == Path::new(assembly226::VERIFY_STATE).join("completion.json")
            && current["Id"] == assembly226::VERIFY_UNIT
            && current["ActiveState"] == "inactive"
            && current["SubState"] == "dead"
            && current["Result"] == "success"
            && ["MainPID", "ControlPID", "ExecMainStatus", "NRestarts"]
                .into_iter()
                .all(|key| current[key] == "0")
            && ["ControlGroup", "Job"]
                .into_iter()
                .all(|key| current[key] == "")
            && (current["InvocationID"] == "" || current["InvocationID"] == invocation)
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(assembly226::VERIFY_UNIT)
                .try_exists()?
            && completed["schema"] == "foundation-epoch226-assembly-verification-v1"
            && completed["epoch"] == 226
            && completed["invocation_id"] == invocation
            && completed["independent_full_verified"] == true
            && completed["plugin_verified"] == true
            && completed["archive"] == artifact["archive"]
            && completed["terminal"] == artifact["terminal"]
            && completed["plan"] == registration["plan"],
        "epoch 226 upload requires the exact successful verification invocation to drain"
    );
    let bytes = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", assembly226::VERIFY_UNIT),
            &format!("INVOCATION_ID={invocation}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&bytes).context("epoch 226 delivery verifier exit")?;
    ensure!(
        event == artifact["verifier_exit"],
        "epoch 226 delivery verifier exit changed"
    );
    Ok(())
}

pub(super) fn preparation(n: &mut Native, retry: bool) -> Result<Bound> {
    let state = Path::new(state(retry));
    let path = state.join("handoff.json");
    trusted_parents(&path)
        .context("epoch 226 upload handoff is pending independent verification")?;
    let reference = Bound::new(
        &path,
        hash(&path).context("epoch 226 upload handoff is pending independent verification")?,
    );
    let handoff = publication_json(&reference, "handoff.json", retry)?;
    route(&handoff, retry)?;
    let artifact = &handoff["artifact"];
    verification_closed(n, artifact)?;
    let closure = assembly226::closed(n)?;
    ensure!(
        artifact["terminal"] == json!(closure),
        "foreign epoch 226 assembly closure"
    );
    let archive = &artifact["archive"];
    let source = Path::new(text(archive, "path")?);
    let file = source.symlink_metadata()?;
    ensure!(
        source.canonicalize()? == source
            && file.is_file()
            && file.nlink() == 1
            && file.len() > 0
            && archive["identity"]
                == json!({
                    "device":file.dev(),"inode":file.ino(),"length":file.len(),
                    "modified_seconds":file.mtime(),"modified_nanoseconds":file.mtime_nsec()
                }),
        "epoch 226 verified source changed before delivery pricing"
    );
    let plan = publication_json(
        &binding(&handoff["reader_plan"])?,
        "reader-plan.json",
        retry,
    )?;
    ensure!(
        plan["schema"] == "horizon-current-reader-plan-v1"
            && plan["epoch_expectations"]["226"] == artifact["expectation"]
            && plan["maximum_archive_bytes"] == file.len()
            && plan["scratch_directory"] == json!(state.join("reader"))
            && plan["threads"] == 1,
        "epoch 226 delivery reader plan differs"
    );
    let sidecar = binding(&handoff["sidecar"])?;
    let sidecar_meta = sidecar.path.symlink_metadata()?;
    let sha = text(archive, "sha256")?;
    ensure!(
        hex(sha, 64)
            && sidecar.path.canonicalize()? == sidecar.path
            && sidecar_meta.is_file()
            && sidecar_meta.uid() == 0
            && sidecar_meta.nlink() == 1
            && sidecar_meta.mode() & 0o222 == 0
            && sidecar_meta.len() == 80
            && hash(&sidecar.path)? == sidecar.sha256
            && fs::read(&sidecar.path)? == format!("{sha}  epoch-226.jet\n").into_bytes(),
        "epoch 226 local canonical checksum changed"
    );
    binding(&handoff["uploader"])?.artifact()?;
    ensure!(
        !listed_owners(n)?
            .iter()
            .any(|name| name == UNIT || name == staged::UNIT),
        "epoch 226 delivery already has an owner"
    );
    Ok(reference)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn staged_delivery_accepts_cleared_history_with_the_same_command() -> Result<()> {
        let command = "{ path=/sealed/r2 ; argv[]=/sealed/r2 sync /sealed/view ; ignore_errors=no";
        let launched = format!("{command} ; start_time=[Mon 2026-11-30 09:16:45 UTC] ; stop_time=[n/a] ; pid=281885 ; code=(null) ; status=0/0 }}");
        let reloaded = format!("{command} ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }}");
        assert!(same_live_command(&reloaded, &launched)?);
        assert!(!same_live_command(&reloaded.replace("/sealed/view", "/other/view"), &launched)?);
        assert!(same_live_command(&reloaded.replace("ignore_errors=no", "ignore_errors=yes"), &launched).is_err());
        Ok(())
    }

    #[test]
    fn delivery_route_pins_upload_name_arguments_and_original_inode_projection() {
        let state = Path::new(STATE);
        let view = state.join("view");
        let source = Path::new(assembly226::ROOT).join("output/epoch-226-worker-transition-v3.jet");
        let reader = Bound::new(state.join("reader-plan.json"), "a".repeat(64));
        let handoff = json!({
            "schema":"foundation-epoch226-verified-publication-input-v1","epoch":226,
            "archive_copy_bytes":0,"upload_admitted":false,"r2_mutations":false,
            "artifact":{"archive":{"path":source}},"mount_source":source,"mount_target":view.join("epoch-226.jet"),
            "reader_plan":reader,"uploader":Bound::new(UPLOADER,UPLOADER_SHA),
            "sidecar":{"path":view.join("epoch-226.jet.sha256")},
            "ordinary_upload_argv":[UPLOADER,"sync",view,"--epochs","226-226",
                "--current-reader-plan",reader.path,"--current-reader-plan-sha256",reader.sha256,
                "--receipt-directory",state.join("receipts"),"--concurrency","1"]
        });
        route(&handoff, false).unwrap();
        for (key, value) in [
            ("epoch", json!(227)),
            ("mount_source", json!("/tmp/epoch-226.jet")),
            ("mount_target", json!("/tmp/epoch-226.jet")),
            ("archive_copy_bytes", json!(1)),
            (
                "ordinary_upload_argv",
                json!(["sync", "--overwrite-existing"]),
            ),
            ("upload_admitted", json!(true)),
        ] {
            let mut changed = handoff.clone();
            changed[key] = value;
            assert!(route(&changed, false).is_err(), "{key}");
        }
    }
}
