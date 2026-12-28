//! Only the guardian that produced this landing can retire a delivery journal.
//! Predecessors may still contain the only record of a multipart intent.
use super::*;

const STATUS_LOCK: &str = "delivery/status-commit.lock";

pub(super) fn allowed(f: &local::Entry, epoch: u64) -> bool {
    let name = f.path.as_str();
    if f.directory {
        return matches!(name, "delivery" | "receipts") && f.mode == 0o700;
    }
    match name {
        "run.lock" | STATUS_LOCK => f.size == 0 && f.mode == 0o600,
        "order.json" | "owner.json" | "result.json" | "spawn.json" | "progress.json"
        | "drain.json" => matches!(f.mode, 0o400 | 0o600),
        _ => {
            if f.mode != 0o400 || f.size > 16 << 20 {
                return false;
            }
            let Some(event) = name
                .strip_prefix("delivery/")
                .and_then(|s| s.strip_suffix(".json"))
            else {
                return name == format!("receipts/epoch-{epoch}.r2.json");
            };
            matches!(
                event,
                "plan"
                    | "landing"
                    | "started"
                    | "local-accepted"
                    | "create-intent"
                    | "upload-id"
                    | "complete-intent"
                    | "staged"
                    | "bytes-verified"
                    | "playback-verified"
                    | "commit-intent"
                    | "marker-response"
                    | "marker-observed"
                    | "receipt"
            ) || event.strip_prefix("part-").is_some_and(|s| {
                s.parse::<u32>()
                    .is_ok_and(|n| (1..=10_000).contains(&n) && n.to_string() == s)
            })
        }
    }
}

// Match the exact journal set (including all part numbers) to the action.
// check_landing validates the live references, but cannot be rerun after a
// crash has removed a suffix of the tree. These checks use the saved bytes.
fn check_events(
    archive: &Archive,
    wrapper: &Value,
    plan: &r2::SupervisorPlan,
    verify: bool,
    digest: &str,
) -> Result<()> {
    let mut names = vec!["started".to_owned(), "local-accepted".into()];
    if plan.staged_etag.is_none() {
        let count = plan
            .archive_length
            .div_ceil(plan.delivery.part_size_mib << 20);
        ensure!(
            !verify && (1..=10_000).contains(&count),
            "invalid multipart delivery"
        );
        names.extend(["create-intent".to_owned(), "upload-id".into()]);
        names.extend((1..=count).map(|i| format!("part-{i}")));
        names.push("complete-intent".into());
    }
    names.extend([
        "staged".to_owned(),
        "bytes-verified".into(),
        "playback-verified".into(),
    ]);
    if !verify {
        archive.document(STATUS_LOCK)?;
        names.extend(["commit-intent".to_owned(), "marker-response".into()]);
    }
    names.push("marker-observed".into());
    if archive.files.contains_key("delivery/receipt.json") {
        names.push("receipt".into());
    }
    let events: Vec<r2::Bound> = serde_json::from_value(wrapper["events"].clone())?;
    ensure!(
        events.len() == names.len()
            && archive
                .files
                .keys()
                .filter(|f| f.starts_with("delivery/") && f.ends_with(".json"))
                .count()
                == names.len() + 2, // plan and landing
        "unexpected delivery journal set"
    );
    for (name, pin) in names.iter().zip(events) {
        let relative = format!("delivery/{name}.json");
        let body = archive.document(&relative)?;
        let v: Value = serde_json::from_str(body)?;
        ensure!(
            pin.path == archive.path.join(&relative)
                && pin.sha256 == sha(body)
                && v["event"] == name.as_str()
                && v["plan_sha256"] == digest
                && v["at_unix_millis"].as_u64().is_some_and(|t| t > 0),
            "unbound delivery event"
        );
        let detail = &v["detail"];
        match name.as_str() {
            "receipt" => ensure!(
                detail == &wrapper["delivery"]["receipt"],
                "wrong delivery receipt"
            ),
            "marker-observed" => ensure!(
                v["at_unix_millis"] == wrapper["marker_first_observed_millis"]
                    && detail["modified_unix_seconds"] == wrapper["marker_modified_seconds"]
                    && detail["sha256"] == wrapper["delivery"]["sidecar_body_sha256"]
                    && detail["etag"] == wrapper["delivery"]["pair"]["checksum"]["etag"],
                "wrong marker observation"
            ),
            "marker-response" => {
                let confirmed = detail["confirmed"]
                    .as_bool()
                    .context("missing marker response")?;
                ensure!(
                    wrapper["marker_provenance"]
                        == if confirmed {
                            "acknowledged"
                        } else {
                            "ambiguous-reconciled"
                        },
                    "wrong marker provenance"
                );
            }
            _ => {}
        }
    }
    Ok(())
}

pub(super) fn verify(
    archive: &Archive,
    c: &Connection,
    order: &Order,
    result: &ResultFile,
    fresh: bool,
) -> Result<()> {
    let Action::Deliver {
        publisher,
        plan,
        verify,
    } = &order.action
    else {
        bail!("not a delivery");
    };
    let n = order.plan.epoch;
    let proof = &result.result;
    let (id, raw): (String, String) =
        c.query_row("SELECT id,proof FROM landings WHERE epoch=?", [n], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })?;
    let wrapper: Value = serde_json::from_str(archive.document("delivery/landing.json")?)?;
    let root = order.dir.join("delivery");
    let receipt = format!("receipts/epoch-{n}.r2.json");
    let receipt_pin: r2::Bound = serde_json::from_value(proof["receipt"].clone())?;
    ensure!(
        result.safe
            && result.exit == Some(0)
            && result.error.is_none()
            && result.replay_failure.is_none()
            && serde_json::to_string(proof)? == raw
            && wrapper["delivery"] == *proof
            && wrapper["identity"] == id
            && wrapper["schema"] == "generation-supervisor-landing-v1"
            && wrapper["epoch"] == n
            && wrapper["operation_id"] == order.id.to_string()
            && wrapper["writer_generation"] == order.generation
            && wrapper["attempt_id"] == format!("{n}-{}", order.attempt)
            && (!verify || wrapper["marker_provenance"] == "existing-pair")
            && archive.document("run.lock")?.is_empty(),
        "delivery is not the landed operation"
    );
    let delivery = &plan.delivery;
    ensure!(
        plan.epoch == n
            && plan.operation_id == order.id.to_string()
            && plan.attempt_id == format!("{n}-{}", order.attempt)
            && plan.generation == u64::try_from(order.generation)?
            && plan.uploader_sha256 == publisher.sha256
            && proof["destination"] == json!(plan.destination)
            && proof["archive_sha256"] == plan.archive_sha256
            && proof["pair"]["archive"]["length"] == plan.archive_length
            && plan
                .staged_etag
                .as_ref()
                .is_none_or(|tag| proof["pair"]["archive"]["etag"] == tag.as_str())
            && delivery.epoch == n
            && delivery.directory == order.plan.output_dir()
            && delivery.receipt_directory == order.dir.join("receipts")
            && proof["reader_plan"] == json!(delivery.reader_plan)
            && proof["reader_plan"] == json!(order.plan.reader)
            && receipt_pin.path == order.dir.join(&receipt)
            && sha(archive.document(&receipt)?) == receipt_pin.sha256,
        "wrong delivery plan or receipt"
    );
    // The reader documents must already be enrolled. An intact loose
    // receipt alone is insufficient authority to remove its last copy.
    let saved = r2::saved_documents(c, proof, n)?;
    ensure!(
        saved.get(&receipt_pin.path) == Some(&receipt_pin.sha256),
        "delivery evidence not saved"
    );
    let body = archive.document("delivery/plan.json")?;
    let digest = sha(body);
    ensure!(
        body == serde_json::to_string(&json!({
            "schema":"generation-supervisor-sync-v1", "plan":plan, "args":delivery.args(*verify)?
        }))? && wrapper["plan"] == json!({"path":root.join("plan.json"),"sha256":digest}),
        "unbound delivery plan"
    );
    check_events(archive, &wrapper, plan, *verify, &digest)?;
    if fresh {
        plan.check_landing(&root, &wrapper, proof)?;
    }
    Ok(())
}
