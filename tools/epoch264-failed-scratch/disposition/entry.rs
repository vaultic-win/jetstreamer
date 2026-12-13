const CHECK_KIT: &str = "/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v8";
const CHECK_SHA: &str = "d89de8cc472b4b498e232334d69ce9eb1172195df868d4227ddf5fa58d7a81e3";
fn checked_inode(i: usize, row: &Value) -> Result<()> {
    let path = Path::new(OUT).join(format!("scope-{i}-ledger.json"));
    ensure!(i < 4, "numeric checked ledgers only");
    ensure!(row["ledger"]["path"] == json!(path), "ledger path");
    let stamp = Stamp::of(&absolute(&path, libc::O_PATH)?)?;
    let ns = |(s, n): (i64, i64)| s.checked_mul(1_000_000_000).and_then(|v| v.checked_add(n));
    ensure!(
        stamp.regular()
            && stamp.uid == 0
            && stamp.gid == 0
            && stamp.links == 1
            && stamp.mode & 0o7777 == 0o400
            && row["ledger_device"] == stamp.dev
            && row["ledger_inode"] == stamp.ino
            && row["ledger_bytes"] == stamp.size
            && ns(stamp.ctime) == row["ledger_ctime_ns"].as_i64()
            && ns(stamp.mtime) == row["ledger_mtime_ns"].as_i64(),
        "checked ledger identity drift"
    );
    Ok(())
}
pub(super) fn main() -> Result<()> {
    let argv = std::env::args().skip(1).collect::<Vec<_>>();
    let kit = Path::new(KIT);
    ensure!(
        argv.len() == 3 && argv[0] == "apply" && unsafe { libc::geteuid() } == 0,
        "root apply PLAN SHA"
    );
    let _cycle = lock(CYCLE)?;
    let _local = lock(LOCAL)?;
    let plan_ref = json!({"path":argv[1],"sha256":argv[2]});
    let plan = bound(&plan_ref)?;
    let phase = string(&plan, "phase")?;
    let i = plan["shard"].as_u64().context("scope")? as usize;
    ensure!(
        i < 4
            && !phase.contains('/')
            && Path::new(&argv[1]) == kit.join("control").join(phase).join("apply-plan.json")
            && plan["schema"] == "foundation-264-original-shard-disposition-plan-v1",
        "foreign disposition"
    );
    let ad = check_ref(
        &plan["admission"],
        &kit.join("control").join(phase).join("admission.json"),
        8 << 20,
    )?;
    sandbox::install(i, phase, &plan, kit)?;
    ensure!(
        ad["phase"] == phase
            && ad["unit"] == sandbox::unit()?
            && ad["actor"]["path"] == json!(kit.join("actor.py")),
        "wrong actor"
    );
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
    let boot = boot.trim();
    evidence::failed()?;
    let scopes = acceptances(&plan, boot)?;
    checked::base(&plan, boot, &scopes)?;
    let v990 = check_ref(&plan["v990_completion"], Path::new(V990), 4 << 20)?;
    ensure!(
        sha(&plan["v990_completion"])? == V990_SHA
            && v990["observer"]["sha256"]
                == "d52a4d06a2eb5b055c8ba7d89e765b65ceff6123702593ef659259a04b9b0246",
        "v990 base"
    );
    let indices = scopes.keys().copied().collect::<BTreeSet<_>>();
    let ckit = Path::new(CHECK_KIT);
    let b = evidence::pinned_json(
        &ckit.join("control/build/accepted.json"),
        4 << 20,
        CHECK_SHA,
    )?;
    ensure!(
        plan["checked_acceptance"]["sha256"]
            == "d10881d28943346264420bcc9f1d7672130abe63826e9264411d86617ba5a951",
        "wrong checked generation"
    );
    let c = check_ref(
        &plan["checked_acceptance"],
        &ckit.join("control/check/accepted.json"),
        8 << 20,
    )?;
    let data = &c["checked_evidence"];
    ensure!(
        c["phase"] == "check"
            && c["artifact"] == b["artifact"]
            && c["manifest"] == b["manifest"]
            && c["boot_id"] == boot
            && c["unit"]
                == "qa-foundation-264-114149276-original-shard-ledger-check-dec12-v8.service"
            && c["bytes_retired"] == 0
            && c["disposition_authorized"] == false
            && c["pid1_success"]["_PID"] == "1"
            && c["pid1_success"]["INVOCATION_ID"] == c["invocation_id"]
            && c["physical_drain"] == b["physical_drain"]
            && data["selected_shards"] == json!([0, 1, 2, 3])
            && data["classification_results"] == json!(scopes)
            && data["accepted_dry_proof"] == plan["accepted_dry_proof"],
        "foreign or incomplete checked acceptance"
    );
    for index in 0..4 {
        let fields = &data["checked_ledgers"][index.to_string()];
        checked_inode(index, fields)?;
        let h = sha(&fields["check_review"])?;
        let rec = check_ref(
            &fields["check"],
            &Path::new(OUT).join(format!("scope-{index}-check-{h}.json")),
            1 << 20,
        )?;
        ensure!(
            rec["sha256"] == scopes[&index]["ledger_sha256"]
                && rec["scope"] == TARGETS[index].0
                && rec["iid"] == IID
                && rec["review_sha256"] == h
                && rec["retired_bytes"] == 0,
            "foreign check receipt"
        );
    }
    let field = &data["checked_ledgers"][i.to_string()];
    let checks = bound(&field["check"])?;
    let digest = sha(&field["ledger"])?;
    let r = &plan["owner_decision"];
    let review = sha(r)?;
    let auth = check_ref(
        r,
        &Path::new(OUT).join(format!("review-{review}.json")),
        1 << 20,
    )?;
    ensure!(
        auth["authorized_phase"] == phase
            && auth["scope_ledger_sha256"] == digest
            && auth["artifact_acceptance"] == ad["acceptance"]
            && auth["disposition_authorized"] == true
            && auth["check_only"] == false
            && auth["publication_authorized"] == false
            && auth["checked_acceptance"] == plan["checked_acceptance"]
            && auth["retirement_authorized_ledger_sha256"] == digest
            && auth["checked_review_sha256"] == checks["review_sha256"]
            && auth["staged_launch_review"] == plan["independent_staging"]
            && auth["accepted_owner_roster"] == plan["reviewed_owner_census"]
            && auth["reproduction_review"] == plan["accepted_dry_proof"]
            && auth["current_report"] == ad["selection"]["report"],
        "authority does not match current phase"
    );
    checked::operator_review(review, i, 64236678, 64237245)?;
    let staging_before = staging(&plan, boot, &indices, &ad)?;
    let retained = reproduction_stamps()?;
    reproduction::retained()?;
    let target = Path::new(RUN).join(PARENT).join(WORK).join(TARGETS[i].0);
    let result = transaction::perform(
        i,
        digest,
        review,
        &checks,
        staging_before["expires_unix_seconds"]
            .as_u64()
            .context("staging expiry")?,
        |l| {
            checked_inode(i, field)?;
            evidence::failed()?;
            checked::operator_review(review, i, l.run_inode, l.work_inode)?;
            ensure!(
                staging_before == staging(&plan, boot, &indices, &ad)?
                    && retained == reproduction_stamps()?,
                "owner or reproduction drift"
            );
            let mut ids = l.files.values().map(|s| s.ino).collect::<HashSet<_>>();
            ids.extend([l.target.ino, l.run_inode, l.work_inode]);
            let live = scan::gates(
                ids,
                std::slice::from_ref(&target),
                &staging_before,
                metadata()?,
            )?;
            checked::operator_review(review, i, l.run_inode, l.work_inode)?;
            ensure!(
                retained == reproduction_stamps()?
                    && staging_before == staging(&plan, boot, &indices, &ad)?,
                "gates changed during scan"
            );
            Ok(live)
        },
    )?;
    println!(
        "{}",
        json!({"schema":"foundation-264-original-shard-disposition-result-v1","unit":sandbox::unit()?,"boot_id":boot,
     "plan":plan_ref,"shard":i,"scope":TARGETS[i].0,"failed_invocation":IID,"checked_acceptance":plan["checked_acceptance"],
     "owner_decision":r,"retained_input_bytes_rehashed":26961723602u64,"transaction":result,"publication_authorized":false})
    );
    Ok(())
}
