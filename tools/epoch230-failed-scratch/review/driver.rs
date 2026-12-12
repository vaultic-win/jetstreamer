use super::*;
use std::collections::{BTreeSet, HashSet};
use std::time::{SystemTime, UNIX_EPOCH};
const BASE: &str =
    "/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v2";
const KIT: &str = "/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v2";
const V990: &str =
    "/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json";
const V990_SHA: &str = "4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195";
const CLASSIFIED: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-original-scratch-classified-v990-v2.json";
const CLASSIFIED_SHA: &str = "cc767c8e9c44bb3627aecf4e5dd886af66a8b77a8b15bf91c489aa4d70b59990";
pub const CATEGORIES: [&str; 7] = [
    "system_and_user_services_jobs_timers_paths_sockets",
    "on_success_failure_templates_generators_and_environment",
    "gent_queue_retry_and_scheduled_registrations",
    "sealed_prepared_launches_and_delayed_prehooks",
    "native_owner_guard_auxiliary_and_retained_mounts",
    "kernel_handles_namespaces_and_message_queues",
    "reproduction_and_failed_generation_metadata",
];
fn string<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v.get(k)
        .and_then(Value::as_str)
        .with_context(|| format!("missing {k}"))
}
fn check_ref(v: &Value, p: &Path, max: u64) -> Result<Value> {
    ensure!(
        v["path"].as_str().map(Path::new) == Some(p),
        "unexpected evidence path {}",
        p.display()
    );
    let m = absolute(p, libc::O_PATH)?.metadata()?;
    ensure!(
        m.uid() == 0 && m.nlink() == 1 && m.is_file() && m.mode() & 0o222 == 0,
        "evidence custody {}",
        p.display()
    );
    evidence::pinned_json(p, max, string(v, "sha256")?)
}
fn bound(v: &Value) -> Result<Value> {
    check_ref(v, Path::new(string(v, "path")?), 16 << 20)
}
fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn sha(v: &Value) -> Result<&str> {
    let h = string(v, "sha256")?;
    ensure!(
        h.len() == 64
            && h.bytes()
                .all(|b| b.is_ascii_digit() || matches!(b, b'a'..=b'f')),
        "bad hash"
    );
    Ok(h)
}
fn phase(a: &Value, name: &str, boot: &str) -> Result<()> {
    let unit = format!("qa-foundation-230-99689371-original-scratch-{name}-dec12-v2.service");
    let event = &a["pid1_success"];
    let iid = string(a, "invocation_id")?;
    ensure!(
        iid.len() == 32
            && iid
                .bytes()
                .all(|b| b.is_ascii_digit() || matches!(b, b'a'..=b'f'))
            && iid.bytes().any(|b| b != b'0'),
        "bad classifier invocation"
    );
    ensure!(
        a["phase"] == name
            && a["unit"] == unit
            && a["boot_id"] == boot
            && a["bytes_retired"] == 0
            && a["disposition_authorized"] == false
            && a["publication_authorized"] == false,
        "unsupported acceptance"
    );
    ensure!(
        event["_PID"] == "1"
            && event["UNIT"] == unit
            && event["INVOCATION_ID"] == iid
            && event["_BOOT_ID"] == boot.replace('-', "")
            && event["MESSAGE"] == format!("{unit}: Deactivated successfully.")
            && !string(event, "__CURSOR")?.is_empty(),
        "PID1 proof"
    );
    ensure!(
        a["physical_drain"]
            == json!({"ActiveState":"inactive","ControlPID":"0","MainPID":"0","ControlGroup":"","Job":""}),
        "drain mismatch"
    );
    Ok(())
}
fn acceptances(plan: &Value, boot: &str) -> Result<BTreeMap<usize, Value>> {
    let base = Path::new(BASE);
    let a = &plan["classifier_build"];
    let summary = check_ref(&plan["classified_summary"], Path::new(CLASSIFIED), 2 << 20)?;
    ensure!(
        sha(&plan["classified_summary"])? == CLASSIFIED_SHA
            && summary["qualification"] == *a
            && summary["accounts_state"]
                == json!({"candidate_files":423253,"leaf_allocated_bytes":198044381184u64})
            && summary["retired_bytes"] == 0
            && summary["disposition_authorized"] == false,
        "wrong accepted classifier generation"
    );
    let build = check_ref(a, &base.join("control/build/accepted.json"), 2 << 20)?;
    phase(&build, "build", boot)?;
    let artifact = &build["artifact"];
    sha(artifact)?;
    ensure!(
        artifact["path"] == json!(base.join("output/build/epoch230-failed-scratch")),
        "classifier artifact path"
    );
    let m = check_ref(&build["manifest"], &base.join("manifest.json"), 8 << 20)?;
    ensure!(
        m["recipe"]["tests"]
            .as_array()
            .is_some_and(|v| v.len() == 10)
            && build["tests_passed"] == m["recipe"]["tests"],
        "classifier qualification"
    );
    let mut scopes = BTreeMap::new();
    for row in plan["classifications"]
        .as_array()
        .context("actual classifications")?
    {
        let n = row["shard"].as_u64().context("shard index")?;
        ensure!(n < 4, "not an accounts-state shard");
        let i = n as usize;
        ensure!(
            row["acceptance"] == summary["scopes"][i.to_string()]["accepted"],
            "classification not in reviewed v2 summary"
        );
        let name = format!("classify-{i}");
        let c = check_ref(
            &row["acceptance"],
            &base.join("control").join(&name).join("accepted.json"),
            2 << 20,
        )?;
        phase(&c, &name, boot)?;
        let d = check_ref(
            &c["result"],
            &base.join("output").join(&name).join("result.json"),
            4 << 20,
        )?;
        let cmd = d["commands"].as_array().context("missing invocation")?;
        ensure!(cmd.len() == 1, "unexpected commands");
        let cmd = &cmd[0];
        ensure!(
            c["manifest"] == build["manifest"]
                && c["artifact"] == *artifact
                && d["manifest"] == c["manifest"]
                && d["artifact"] == *artifact
                && d["acceptance"] == *a
                && d["invocation_id"] == c["invocation_id"]
                && d["boot_id"] == boot
                && d["phase"] == name
                && cmd["argv"] == json!([string(artifact, "path")?, "classify", TARGETS[i].0])
                && cmd["exit_code"] == 0,
            "classification producer mismatch"
        );
        let result = check_ref(
            &cmd["stdout"],
            &base.join("output").join(&name).join("00.stdout"),
            1 << 20,
        )?;
        ensure!(
            result == d["classification"]
                && result == c["classification"]
                && result["scope"] == TARGETS[i].0
                && result["disposition_authorized"] == false
                && scopes.insert(i, result).is_none(),
            "classification mismatch"
        );
    }
    ensure!(
        !scopes.is_empty(),
        "no selected actual accepted classification"
    );
    Ok(scopes)
}
fn classification(l: &Ledger) -> Result<Value> {
    Ok(
        json!({"scope":l.scope,"candidate_files":l.files.len(),"leaf_allocated_bytes":l.allocated_leaf_bytes,"directory_blocks":l.target.blocks,"ledger_sha256":format!("{:x}",Sha256::digest(serde_json::to_vec(l)?)),"disposition_authorized":false}),
    )
}
fn verify_ledger(l: &Ledger, expected: &Value) -> Result<()> {
    ensure!(
        classification(l)? == *expected,
        "classification ledger changed: {}",
        l.scope
    );
    Ok(())
}
fn checked_classification(i: usize, expected: &Value) -> Result<Ledger> {
    let l = classify(i)?;
    verify_ledger(&l, expected)?;
    Ok(l)
}
fn review_shape(
    r: &Value,
    boot: &str,
    report: &Value,
    release: &Value,
    shards: &BTreeSet<usize>,
    sec: u64,
) -> Result<()> {
    let t = r["reviewed_unix_seconds"].as_u64().context("review time")?;
    let until = r["expires_unix_seconds"]
        .as_u64()
        .context("review expiry")?;
    ensure!(
        t <= sec
            && sec <= until
            && until - t <= 1800
            && r["boot_id"] == boot
            && r["invocation_id"] == IID
            && r["current_report"] == *report
            && r["native_release"] == *release
            && r["selected_shards"] == json!(shards)
            && r["retirement_authorized"] == false
            && r["publication_authorized"] == false,
        "stale/foreign staged review"
    );
    ensure!(
        r["schema"] == "foundation-230-original-independent-staging-review-v2"
            && r["reviewer"].as_str().is_some_and(|s| !s.trim().is_empty()),
        "independent reviewer required"
    );
    let cats = r["inventory"].as_object().context("independent coverage")?;
    ensure!(cats.len() == CATEGORIES.len(), "incomplete inventory");
    for k in CATEGORIES {
        let e = &cats.get(k).context("missing review category")?;
        ensure!(
            e["conclusion"] == "no-selected-shard-consumer"
                && e["unresolved"] == json!([])
                && e["sources"].as_array().is_some_and(|v| !v.is_empty()),
            "unresolved category {k}"
        );
    }
    Ok(())
}
fn inventory_document(v: &Value) -> Result<Value> {
    let p = Path::new(string(v, "path")?);
    ensure!(
        p.extension().is_some_and(|x| x == "json")
            && (p.starts_with("/var/lib/jetstreamer")
                || p.starts_with("/home/ubuntu/.codex/diagnostics")
                || p.starts_with("/home/ubuntu/.jetstreamer-private")),
        "unexpected reviewed JSON path"
    );
    check_ref(v, p, 4 << 20)
}
fn entries(x: &Value) -> Result<()> {
    let a = x["entries"]
        .as_array()
        .context("missing reviewed entries")?;
    ensure!(a.len() <= 16384, "oversized entry list");
    for row in a {
        ensure!(
            row["identity"]
                .as_str()
                .is_some_and(|s| !s.trim().is_empty())
                && row["basis"].as_str().is_some_and(|s| !s.trim().is_empty())
                && matches!(
                    row["relationship"].as_str(),
                    Some(
                        "disjoint-current-owner"
                            | "historical-readonly-metadata"
                            | "inactive-no-trigger"
                            | "no-candidate-reference"
                    )
                ),
            "unresolved or active staged entry"
        );
        ensure!(
            row["source_index"]
                .as_u64()
                .is_some_and(|i| i < (x["sources"].as_array().map_or(0, |v| v.len()) as u64)),
            "unbound entry source"
        );
    }
    Ok(())
}
fn staging(plan: &Value, boot: &str, shards: &BTreeSet<usize>, ad: &Value) -> Result<Value> {
    let kit = Path::new(KIT);
    let r = bound(&plan["independent_staging"])?;
    review_shape(
        &r,
        boot,
        &ad["selection"]["report"],
        &ad["selection"]["release"],
        shards,
        now()?,
    )?;
    ensure!(
        r["reviewed_classifications"] == plan["classifications"],
        "review not bound to selected acceptances"
    );
    let basis = bound(&ad["census"])?;
    let records = basis["owners"]
        .as_object()
        .context("fresh native owner roster")?;
    let mut owners = records
        .iter()
        .map(|(unit, row)| {
            Ok((
                unit.clone(),
                string(&row["systemd"], "InvocationID")?.to_owned(),
            ))
        })
        .collect::<Result<BTreeMap<_, _>>>()?;
    for (name, row) in ad["fit"]["auxiliary"]
        .as_object()
        .context("native auxiliary envelopes")?
    {
        let iid = string(row, "InvocationID")?.to_owned();
        if let Some(previous) = owners.insert(name.clone(), iid.clone()) {
            ensure!(iid == previous, "auxiliary IID mismatch");
        }
    }
    if let Some(iid) = ad["fit"]["registered_controller_227"]["owner"]["InvocationID"].as_str() {
        owners.insert(
            "qa-227-checkpoint-98257605-retained-controller-v1.service".into(),
            iid.into(),
        );
    }
    // Operator can bind the actual owners from an already accepted observation/fit.
    // Dynamic consumption, prospective admission JSON and our own future IID are unnecessary.
    ensure!(
        r["owner_invocations"] == json!(owners),
        "independently reviewed ownership differs from fresh native fit"
    );
    scan::owner_identities(records, &basis["periodic_guards"], &ad["fit"])?;
    let mut seen = BTreeSet::new();
    for k in CATEGORIES {
        let item = &r["inventory"][k];
        entries(item)?;
        for source in item["sources"].as_array().context("authority evidence")? {
            if seen.insert((string(source, "path")?.to_owned(), sha(source)?.to_owned())) {
                ensure!(seen.len() <= 128, "staging reference budget");
                inventory_document(source)?;
            }
        }
    }
    ensure!(
        ad["phase"] == "proof"
            && ad["unit"] == "qa-foundation-230-99689371-original-reference-proof-dec12-v2.service"
            && ad["actor"]["path"] == json!(kit.join("actor.py")),
        "unexpected admission"
    );
    Ok(r)
}
fn reproduction_stamps() -> Result<BTreeMap<PathBuf, Stamp>> {
    let p = evidence::pinned_json(
        &Path::new(STATE).join("profile.json"),
        4 << 20,
        "22d979e92321bfd3072d8af0b6029a2e599f8f416c751e856431a0c370027e18",
    )?;
    let mut stamps = BTreeMap::new();
    let mut original_bytes = 0u64;
    for v in p["readonly_bindings"].as_array().context("originals")? {
        let path = PathBuf::from(string(v, "path")?);
        let id = Stamp::of(&absolute(&path, libc::O_PATH)?)?;
        original_bytes = original_bytes
            .checked_add(id.size)
            .context("bytes overflow")?;
        ensure!(
            id.regular() && stamps.insert(path, id).is_none(),
            "duplicate original"
        );
    }
    ensure!(
        stamps.len() == 4 && original_bytes == 20859659246,
        "retained input budget changed"
    );
    for field in [
        "checkpoint_names",
        "node",
        "worker",
        "guard",
        "extent",
        "bootstrap_custody",
        "bootstrap_bank_witness",
        "source",
        "predecessor_completion",
        "predecessor_full_poh",
        "predecessor_poh_drain",
        "predecessor_strict_overlap",
        "predecessor_terminal",
        "producer_deployment",
        "fixture_pid1_drain",
    ] {
        let path = PathBuf::from(string(&p[field], "path")?);
        let id = Stamp::of(&absolute(&path, libc::O_PATH)?)?;
        stamps.insert(path, id);
    }
    let worker = Path::new(RUN)
        .join(PARENT)
        .join("bound-worker/historical-worker");
    let id = Stamp::of(&absolute(&worker, libc::O_PATH)?)?;
    stamps.insert(worker, id);
    Ok(stamps)
}
fn metadata() -> Result<BTreeMap<PathBuf, (u64, u64)>> {
    let mut items = BTreeMap::new();
    // Static finite metadata list; no operator-specified allowed paths. A terminal can refer to
    // a past invocation without opening any leaf or ancestor of the candidate.
    for (n, h) in [
        (
            "terminal.json",
            "baa8bf9f5257946f9f4b8045a317ce50c087a045949b3801335a10eeab5d4e0a",
        ),
        (
            "profile.json",
            "22d979e92321bfd3072d8af0b6029a2e599f8f416c751e856431a0c370027e18",
        ),
    ] {
        let p = Path::new(STATE).join(n);
        let before = Stamp::of(&absolute(&p, libc::O_PATH)?)?;
        evidence::pinned_json(&p, 4 << 20, h)?;
        ensure!(
            before == Stamp::of(&absolute(&p, libc::O_PATH)?)?,
            "metadata rebound"
        );
        items.insert(p, (before.dev, before.ino));
    }
    Ok(items)
}
pub(super) fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let kit = Path::new(KIT);
    ensure!(
        args.len() == 3
            && args[0] == "proof"
            && Path::new(&args[1]) == kit.join("control/proof/proof-plan.json")
            && unsafe { libc::geteuid() } == 0,
        "expected root proof and exact plan"
    );
    let _cycle = lock(CYCLE)?;
    let _local = lock(LOCAL)?;
    let plan_ref = json!({"path":args[1],"sha256":args[2]});
    let plan = bound(&plan_ref)?;
    ensure!(
        plan["schema"] == "foundation-230-original-readonly-review-plan-v1",
        "plan schema"
    );
    let v990 = check_ref(&plan["v990_completion"], Path::new(V990), 4 << 20)?;
    ensure!(
        sha(&plan["v990_completion"])? == V990_SHA
            && v990["observer"]["sha256"]
                == "d52a4d06a2eb5b055c8ba7d89e765b65ceff6123702593ef659259a04b9b0246",
        "v990 observation"
    );
    let admission_ref = &plan["admission"];
    let ad = check_ref(
        admission_ref,
        &kit.join("control/proof/admission.json"),
        8 << 20,
    )?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
    let boot = boot.trim();
    evidence::failed()?;
    let scopes = acceptances(&plan, boot)?;
    let indices = scopes.keys().copied().collect::<BTreeSet<_>>();
    let staging_before = staging(&plan, boot, &indices, &ad)?;
    let mut ids = HashSet::new();
    let mut paths = Vec::new();
    for (&i, expected) in &scopes {
        let l = checked_classification(i, expected)?;
        ids.insert(l.target.ino);
        for v in l.files.values() {
            ensure!(ids.insert(v.ino), "repeated selected shard inode");
        }
        paths.push(Path::new(RUN).join(PARENT).join(WORK).join(TARGETS[i].0));
    }
    let reproduction = reproduction_stamps()?;
    evidence::retained()?;
    let live = scan::gates(ids, &paths, &staging_before, metadata()?)?;
    for (&i, expected) in &scopes {
        checked_classification(i, expected)?;
    }
    evidence::failed()?;
    ensure!(
        reproduction_stamps()? == reproduction,
        "retained inode/timestamps changed during verification"
    );
    ensure!(
        staging_before == staging(&plan, boot, &indices, &ad)?,
        "staging review changed"
    );
    println!(
        "{}",
        json!({"schema":"foundation-230-original-dry-reference-evidence-v1","plan":plan_ref,"admission":admission_ref,"boot_id":boot,"failed_invocation":IID,"selected_shards":indices,"classification_results":scopes,"independent_staging":plan["independent_staging"],"census":ad["census"],"retained_input_bytes_rehashed":20859659246u64,"retained_passes":1,"live_observations":live,"bytes_retired":0,"disposition_authorized":false,"publication_authorized":false})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn actual_classification_digest_binds_every_leaf_and_target_stamp() {
        let id = Stamp {
            dev: DEVICE,
            ino: 141,
            mode: 0o100600,
            uid: 1000,
            gid: 1000,
            links: 1,
            size: 123,
            blocks: 8,
            mtime: (3, 4),
            ctime: (5, 6),
        };
        let mut l = Ledger {
            schema: "test".into(),
            scope: "accounts-state/0".into(),
            iid: IID.into(),
            run_inode: 1,
            work_inode: 2,
            target: id.clone(),
            files: BTreeMap::from([("1.1".into(), id)]),
            allocated_leaf_bytes: 4096,
        };
        let good = classification(&l).unwrap();
        assert!(verify_ledger(&l, &good).is_ok());
        for (k, v) in [
            ("scope", json!("accounts-state/4")),
            ("disposition_authorized", json!(true)),
            ("candidate_files", json!(0)),
            ("leaf_allocated_bytes", json!(0)),
            ("ledger_sha256", json!("other")),
        ] {
            let mut bad = good.clone();
            bad[k] = v;
            assert!(verify_ledger(&l, &bad).is_err());
        }
        l.files.get_mut("1.1").unwrap().ctime.1 += 1;
        assert!(verify_ledger(&l, &good).is_err());
    }
    #[test]
    fn staged_refs_reject_unknown_consumers_and_unbound_substitution() {
        let r = json!({"entries":[{"identity":"retained failed terminal","basis":"exact historical receipt, no queued edge","relationship":"historical-readonly-metadata","source_index":0}],"sources":[{"path":"/p.json","sha256":"h"}]});
        assert!(entries(&r).is_ok());
        for (k, v) in [
            ("source_index", json!(1)),
            ("relationship", json!("scheduled-replay")),
            ("identity", Value::Null),
            ("basis", json!("")),
        ] {
            let mut b = r.clone();
            b["entries"][0][k] = v;
            assert!(entries(&b).is_err());
        }
    }
    #[test]
    fn staging_requires_every_authority_exact_owners_and_current_review_window() {
        let cats=CATEGORIES.into_iter().map(|k|(k,json!({"conclusion":"no-selected-shard-consumer","unresolved":[],"sources":[{"path":"/reviewed/source.json","sha256":"a"}],"entries":[]}))).collect::<BTreeMap<_,_>>();
        let shards = BTreeSet::from([1, 3]);
        let base = json!({"schema":"foundation-230-original-independent-staging-review-v2","boot_id":"b","invocation_id":IID,"current_report":"r","native_release":"n","selected_shards":[1,3],"reviewer":"operator","reviewed_unix_seconds":100,"expires_unix_seconds":1100,"retirement_authorized":false,"publication_authorized":false,"inventory":cats});
        let test =
            |r: &Value, sec| review_shape(r, "b", &json!("r"), &json!("n"), &shards, sec).is_ok();
        assert!(test(&base, 105));
        assert!(!test(&base, 1101));
        assert!(!test(&base, 99));
        for (k, v) in [
            ("native_release", json!("foreign")),
            ("current_report", Value::Null),
            ("reviewer", json!("")),
            ("selected_shards", json!([1, 3, 4])),
            ("retirement_authorized", json!(true)),
            ("expires_unix_seconds", json!(99999)),
        ] {
            let mut bad = base.clone();
            bad[k] = v;
            assert!(!test(&bad, 105));
        }
        for k in CATEGORIES {
            for (field, v) in [
                ("sources", json!([])),
                ("conclusion", json!("unknown")),
                ("unresolved", json!(["foreign scheduled consumer"])),
            ] {
                let mut bad = base.clone();
                bad["inventory"][k][field] = v;
                assert!(!test(&bad, 105));
            }
        }
    }
    #[test]
    fn rejects_different_classifier_invocation_failed_pid1_or_incomplete_drain() {
        let iid = "1234567890abcdef1234567890abcdef";
        let unit = "qa-foundation-230-99689371-original-scratch-classify-2-dec12-v2.service";
        let a = json!({"phase":"classify-2","unit":unit,"boot_id":"ab-cd","invocation_id":iid,"bytes_retired":0,"disposition_authorized":false,"publication_authorized":false,"pid1_success":{"_PID":"1","UNIT":unit,"INVOCATION_ID":iid,"_BOOT_ID":"abcd","MESSAGE":format!("{unit}: Deactivated successfully."),"__CURSOR":"actual-cursor"},"physical_drain":{"ActiveState":"inactive","ControlPID":"0","MainPID":"0","ControlGroup":"","Job":""}});
        assert!(phase(&a, "classify-2", "ab-cd").is_ok());
        for (p, v) in [
            ("/pid1_success/INVOCATION_ID", json!("foreign")),
            ("/pid1_success/_PID", json!("9")),
            ("/pid1_success/MESSAGE", json!("Failed")),
            ("/physical_drain/ControlGroup", json!("owned")),
            ("/phase", json!("classify-4")),
            ("/disposition_authorized", json!(true)),
            ("/boot_id", json!("other")),
        ] {
            let mut b = a.clone();
            *b.pointer_mut(p).unwrap() = v;
            assert!(phase(&b, "classify-2", "ab-cd").is_err());
        }
    }
}
