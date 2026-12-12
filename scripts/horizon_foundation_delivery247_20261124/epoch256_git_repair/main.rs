//! E256 Git repair. Only the private E266-derived launcher includes this module.
use super::*;
use std::os::unix::{fs::FileTypeExt, process::CommandExt};
include!("paths.rs");
pub(super) const CHECK_AUTH: &str = "--delivery256-git-check";
pub(super) const RETAIN: &str = "--delivery256-git-retain";
pub(super) const START: &str = "--delivery256-git-launch";
pub(super) const PROBE: &str = "--delivery256-git-prestart";
// Copy the actual reader's effective identity and command arguments. Keep all
// child output in memory. Never print, log or save Git stderr, origin or keys.
fn git(args: &[&str]) -> Result<String> {
    let repository = Path::new(REPO);
    let owner = fs::metadata(repository)?;
    ensure!(
        repository.canonicalize()? == repository
            && owner.is_dir()
            && owner.uid() == 1000
            && owner.gid() == 1000,
        "repository owner"
    );
    let output = Command::new("/usr/bin/git")
        .uid(owner.uid())
        .gid(owner.gid())
        .arg("-c")
        .arg(format!("safe.directory={}", repository.display()))
        .arg("-C")
        .arg(repository)
        .args(args)
        .stdin(Stdio::null())
        .output()?;
    ensure!(
        output.status.success(),
        "UID 1000 reader Git command failed"
    );
    Ok(String::from_utf8(output.stdout)?.trim().to_owned())
}
fn branch(tip: &str) -> Result<()> {
    ensure!(hex(tip, 40), "expected commit");
    let plan = Bound::new(PLAN, PLAN_SHA).sealed()?;
    ensure!(
        plan["schema"] == "horizon-current-reader-plan-v1"
            && plan["reader_commit"] == READER
            && plan["repository"] == REPO
            && plan["origin_url"] == git(&["remote", "get-url", "origin"])?,
        "reader identity changed"
    );
    git(&[
        "fetch",
        "origin",
        "refs/heads/account-updates:refs/remotes/origin/account-updates",
    ])?;
    let head = git(&["rev-parse", "refs/remotes/origin/account-updates^{commit}"])?;
    ensure!(head == tip, "fetched head changed");
    git(&["merge-base", "--is-ancestor", READER, &head])?;
    let mut args = vec!["diff", "--name-only", "--no-renames", READER, &head, "--"];
    args.extend_from_slice(PUBLISHED_READER_PATHS);
    ensure!(
        PUBLISHED_READER_PATHS.len() == 28 && git(&args)?.is_empty(),
        "reader source drift"
    );
    Ok(())
}
fn safe_socket(s: &str) -> bool {
    s.starts_with('/')
        && s.len() < 108
        && !s.ends_with('/')
        && !s[1..]
            .split('/')
            .any(|part| matches!(part, "" | "." | ".."))
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"/_.-@+".contains(&b))
}
fn agent() -> Result<(String, Value)> {
    let name = std::env::var("SSH_AUTH_SOCK").context("operator agent unavailable")?;
    ensure!(safe_socket(&name), "invalid operator agent path");
    let p = Path::new(&name);
    let m = fs::symlink_metadata(p)?;
    let d = fs::symlink_metadata(p.parent().context("agent directory")?)?;
    ensure!(
        p.canonicalize()? == p
            && m.file_type().is_socket()
            && m.uid() == 1000
            && m.mode() & 0o022 == 0
            && d.is_dir()
            && d.uid() == 1000
            && d.mode() & 0o022 == 0,
        "agent outside operator custody"
    );
    let status = Command::new("/usr/bin/ssh-add")
        .arg("-l")
        .uid(1000)
        .gid(1000)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()?;
    ensure!(status.success(), "operator has no usable identity");
    let obj = json!({"device":m.dev(),"inode":m.ino(),"uid":m.uid(),"mode":m.mode(),
        "parent_inode":d.ino(),"parent_device":d.dev(),"path_digest":crate::digest(name.as_bytes())});
    Ok((name, obj))
}
fn service_identity(iid: &str, cgroup: &str, status: &str) -> Result<()> {
    ensure!(
        hex(iid, 32)
            && iid != FAILED
            && iid.bytes().any(|b| b != b'0')
            && cgroup.trim() == format!("0::/system.slice/{UNIT}"),
        "foreign prestart service"
    );
    for (key, value) in [
        ("Uid:", "0 0 0 0"),
        ("Gid:", "0 0 0 0"),
        ("NoNewPrivs:", "1"),
        ("Cpus_allowed_list:", "48-51"),
        ("Umask:", "0077"),
    ] {
        let got = status
            .lines()
            .filter_map(|line| line.strip_prefix(key))
            .collect::<Vec<_>>();
        ensure!(
            got.len() == 1 && got[0].split_whitespace().eq(value.split_whitespace()),
            "prestart identity differs"
        );
    }
    Ok(())
}
fn login(ssh: &str, prompt: &str, agent: &Value, expected: &Value) -> Result<()> {
    ensure!(
        ssh == SSH
            && prompt == "0"
            && agent == expected
            && agent["uid"] == 1000
            && agent["inode"].as_u64().is_some_and(|i| i > 0)
            && sha(text(agent, "path_digest")?),
        "wrong reader login"
    );
    Ok(())
}
fn preflight(digest: &str) -> Result<()> {
    let iid = std::env::var("INVOCATION_ID")?;
    service_identity(
        &iid,
        &fs::read_to_string("/proc/self/cgroup")?,
        &fs::read_to_string("/proc/self/status")?,
    )?;
    let b = booked(&Bound::new(receipt("admission.json"), digest))?;
    let auth = &b["reader_identity"];
    let image = lease(&auth["actor"], APP)?;
    ensure!(
        std::env::current_exe()? == Path::new(APP)
            && metadata_identity(&fs::metadata("/proc/self/exe")?) == identity(Path::new(APP))?,
        "foreign proof executable"
    );
    sealed_binary(&image, 256 << 20)?;
    let old = lease(&b["qualification"]["dispatcher"], OLD)?;
    ensure!(
        old.sha256 == OLD_SHA
            && b["unit"] == UNIT
            && auth["original_failure"]["sha256"] == FAILURE_SHA,
        "wrong predecessor"
    );
    sealed_binary(&old, 256 << 20)?;
    let (_, initial) = agent()?;
    login(
        &std::env::var("GIT_SSH_COMMAND")?,
        &std::env::var("GIT_TERMINAL_PROMPT")?,
        &initial,
        &auth["agent"],
    )?;
    empty(PROOF)?;
    // Preserve all V1 checks, including endpoint, mounts, source, fit and freshness.
    ensure!(
        Command::new(OLD)
            .args([PRESTART, digest])
            .stdin(Stdio::null())
            .status()?
            .success(),
        "original prestart refused"
    );
    let head = text(&b["qualification"], "published_head")?;
    branch(head)?;
    ensure!(agent()?.1 == initial, "changed operator agent");
    fresh(num(&b, "inventory_seconds")?, now()?, 45)?;
    let proof = json!({"schema":"foundation-epoch256-git-prestart-v1","invocation_id":iid,"service":UNIT,
      "admission":Bound::new(receipt("admission.json"),digest),"boot_id":BOOT,"agent":initial,"git_uid":1000,"git_gid":1000,
      "reader":READER,"reader_plan":b["reader_plan"],"published_head":head,"scopes":28,"actual_fetch":true,
      "original_prestart":old,"actor":image,"archive_bytes_read_by_probe":0,"publication_authorized":false,"measured_seconds":now()?});
    save_json(Path::new(PROOF), "proof.json", &proof)?;
    Ok(())
}
fn verify_proof(p: &Value, iid: &str, admission: &Bound, b: &Value) -> Result<()> {
    ensure!(
        hex(iid, 32)
            && iid != FAILED
            && p["schema"] == "foundation-epoch256-git-prestart-v1"
            && p["invocation_id"] == iid
            && p["service"] == UNIT
            && p["boot_id"] == BOOT
            && p["git_uid"] == 1000
            && p["git_gid"] == 1000
            && p["actor"] == b["reader_identity"]["actor"]
            && p["agent"] == b["reader_identity"]["agent"]
            && p["original_prestart"] == json!(Bound::new(OLD, OLD_SHA))
            && p["published_head"] == b["qualification"]["published_head"]
            && p["reader"] == READER
            && p["reader_plan"] == json!(Bound::new(PLAN, PLAN_SHA))
            && p["scopes"] == 28
            && p["admission"] == json!(admission)
            && p["actual_fetch"] == true
            && p["archive_bytes_read_by_probe"] == 0
            && p["publication_authorized"] == false,
        "reader trial is missing or foreign"
    );
    Ok(())
}

fn unchanged_map(old: &Value, new: &Value, all: &Value) -> Result<()> {
    let mut expect = old.clone();
    let m = expect.as_object_mut().context("donor source map")?;
    if m.contains_key(SOURCE) {
        ensure!(
            m[SOURCE] == PRIOR_SOURCE && all[SOURCE] != PRIOR_SOURCE,
            "unexpected donor module"
        );
        for name in [SOURCE, EXTRA[0], EXTRA[1]] {
            ensure!(
                sha(text(all, name)?) && (name == SOURCE || !m.contains_key(name)),
                "unexpected repair path"
            );
            m.insert(name.to_owned(), all[name].clone());
        }
    }
    ensure!(expect == *new, "unreviewed source changes");
    Ok(())
}
fn accepted_retry(donor: &Value, new: &Value) -> Result<()> {
    let hashes = &new["source_hashes"];
    ensure!(
        donor["source_revision"] == DONOR_REV
            && new["tests_passed"] == true
            && new["publication_authorized"] == false,
        "wrong predecessor or tests"
    );
    unchanged_map(&donor["source_hashes"], hashes, hashes)?;
    let old = donor["per_depfile_source_hashes"]
        .as_object()
        .context("depfiles")?;
    let deps = new["per_depfile_source_hashes"]
        .as_object()
        .context("current depfiles")?;
    ensure!(old.keys().eq(deps.keys()), "changed depfiles");
    for (key, row) in old {
        unchanged_map(row, &deps[key], hashes)?;
    }
    let retained = donor["additional_exact_tests"]
        .as_object()
        .context("retained tests")?;
    let current = &new["additional_exact_tests"];
    ensure!(
        current
            .as_object()
            .is_some_and(|m| m.len() == retained.len() + SELECTED.len()),
        "selector count changed"
    );
    for name in retained.keys() {
        passed(current, name)?;
    }
    for name in SELECTED {
        passed(
            current,
            &format!("native262::foundation_roster::publication256::retry::tests::{name}"),
        )?;
    }
    Ok(())
}
fn qualify(n: &mut Native, digest: &str) -> Result<(Value, Value)> {
    let parent = Path::new(APP)
        .parent()
        .and_then(Path::parent)
        .context("delivery kit")?;
    let release = Bound::new(parent.join("native-roster-release.json"), digest);
    let r = release.sealed()?;
    let build = lease(&r["build"], parent.join("accepted-build.json"))?;
    let new = build_proof(&build, true)?;
    let donor = Bound::new(DONOR, DONOR_SHA);
    accepted_retry(&donor.sealed()?, &new)?;
    let rev = text(&new, "source_revision")?;
    ensure!(
        r["schema"] == "foundation-private-verification-roster-release-v1"
            && r["producer_admitted"] == false
            && r["publication_authorized"] == false
            && r["roster"] == new["artifact"]
            && r["source_revision"] == rev
            && hex(rev, 40)
            && r["roster"]["path"] == APP,
        "unrelated delivery helper release"
    );
    let old = Bound::new(OLD, OLD_SHA);
    sealed_binary(&old, 256 << 20)?;
    let reply: Value = serde_json::from_slice(&n.run(
        OLD,
        &[
            CHECK,
            OLD_RELEASE,
            OLD_SHA_RELEASE,
            FLEET,
            FLEET_SHA,
            PREP_SHA,
        ],
    )?)?;
    let proof = binding(&reply["qualification"])?;
    let q = proof.sealed()?;
    ensure!(
        q["dispatcher"] == json!(old)
            && q["release"] == json!(Bound::new(OLD_RELEASE, OLD_SHA_RELEASE))
            && q["fleet"] == json!(Bound::new(FLEET, FLEET_SHA))
            && q["publication_authorized"] == false
            && reply["publication_authorized"] == false
            && q["reader_plan"] == json!(Bound::new(PLAN, PLAN_SHA)),
        "wrong original proof"
    );
    let head = text(&q, "published_head")?;
    ensure!(hex(head, 40), "wrong shared revision");
    for (a, b) in [(DONOR_REV, rev), (ORIGINAL, rev), (rev, head)] {
        super::git(n, &["merge-base", "--is-ancestor", a, b])?;
    }
    let relocations = [
        (
            MODULE,
            "tools/singleton211-launch/src/native262/foundation_roster_production266_115161723.rs",
        ),
        (
            "tools/singleton211-launch/src/native262/foundation_roster/disk230.rs",
            "tools/singleton211-launch/src/native262/foundation_roster/disk230_production266_115161723.rs",
        ),
        (
            "tools/singleton211-launch/src/native262/foundation_roster/focused.rs",
            "tools/singleton211-launch/src/native262/foundation_roster/focused_production266_115161723.rs",
        ),
        (
            "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs",
            "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_production266_115161723.rs",
        ),
        (SOURCE, RETRY_COPY),
    ];
    let mut unchanged = new["source_hashes"].clone();
    for (name, copy) in relocations {
        let entry = unchanged
            .as_object_mut()
            .context("map")?
            .remove(name)
            .context("relocation absent")?;
        for (version, path) in [(rev, name), (rev, copy), (head, copy)] {
            ensure!(
                crate::digest(&super::git(n, &["show", &format!("{version}:{path}")])?) == entry,
                "relocated source differs"
            );
        }
        ensure!(
            super::git(
                n,
                &[
                    "diff",
                    "--name-only",
                    "--no-renames",
                    ORIGINAL,
                    head,
                    "--",
                    name
                ]
            )?
            .is_empty(),
            "shared canonical path changed"
        );
    }
    for name in EXTRA {
        ensure!(
            crate::digest(&super::git(n, &["show", &format!("{rev}:{name}")])?)
                == new["source_hashes"][name],
            "helper source differs"
        );
    }
    matches_tree(n, rev, head, &unchanged)?;
    let auth = json!({"schema":"foundation-epoch256-delivery-git-qualification-v1","original_failure":Bound::new(FAILURE,FAILURE_SHA),
        "original_qualification":proof,"roster_donor":donor,"actor":r["roster"],"build":build,"release":release,
        "private_revision":rev,"published_head":head,"publication_authorized":false});
    Ok((q, auth))
}
fn historical(reference: &Bound) -> Result<Value> {
    Ok(serde_json::from_slice(&reference.bytes(true)?)?)
}
fn assert_failed(owner: &Value) -> Result<()> {
    ensure!(
        owner["Id"] == UNIT
            && owner["InvocationID"] == FAILED
            && owner["ActiveState"] == "failed"
            && owner["SubState"] == "failed"
            && owner["ExecMainPID"] == "3195117"
            && owner["ExecMainStatus"] == "1"
            && owner["Result"] == "exit-code"
            && owner["NRestarts"] == "0"
            && drained(owner),
        "wrong failed unit"
    );
    Ok(())
}
fn prior() -> Result<Value> {
    let d = historical(&Bound::new(FAILURE, FAILURE_SHA))?;
    ensure!(
        d["schema"] == "foundation-256-upload-fetch-failure-v1"
            && d["invocation_id"] == FAILED
            && d["boot_id"] == BOOT
            && d["physically_drained"] == true
            && d["identities_unchanged"] == true
            && d["delivery_completed"] == false
            && d["delivery_receipts"] == json!([])
            && d["remote_pair"] == "missing"
            && d["publication_authorized"] == false
            && d["retirement_authorized"] == false
            && d["handoff"] == json!(Bound::new(HANDOFF, HANDOFF_SHA)),
        "wrong failed delivery"
    );
    assert_failed(&d["owner"])?;
    missing(&historical(&binding(&d["post_inventory"])?)?)?;
    for key in ["pid1_events", "log"] {
        binding(&d[key])?.bytes(true)?;
    }
    let r = historical(&Bound::new(REPORT, REPORT_SHA))?;
    let cfg = historical(&binding(&r["configuration"])?)?;
    let fleet = historical(&binding(&r["fleet"])?)?;
    let rows = fleet["pipelines"]
        .as_array()
        .context("prior fleet")?
        .iter()
        .filter(|x| x["epoch"] == 256)
        .collect::<Vec<_>>();
    ensure!(
        cfg["delivery256"] == json!({"claim":d["pipeline_claim"]})
            && rows.len() == 1
            && rows[0]["live"] == false
            && rows[0]["expected_invocation_id"] == FAILED
            && rows[0]["unit"]["Id"] == UNIT
            && rows[0]["unit"]["Result"] == "exit-code"
            && rows[0]["unit"]["ActiveState"] == "failed"
            && fleet["sampled_at_utc"] == "2026-12-12T14:53:36Z"
            && !fleet["active"]
                .as_array()
                .context("active")?
                .iter()
                .any(|x| x["epoch"] == 256),
        "E256 was live at acceptance"
    );
    Ok(d)
}
fn old_members(base: &str) -> Result<Value> {
    private(Path::new(base))?;
    let p = Path::new(base);
    let entries = fs::read_dir(p)?
        .map(|e| e.map(|x| x.file_name()))
        .collect::<std::io::Result<BTreeSet<_>>>()?;
    let names = OLD_MEMBERS
        .iter()
        .map(|r| OsString::from(r.0))
        .chain([OsString::from("receipts")])
        .collect::<BTreeSet<_>>();
    ensure!(entries == names, "prior state includes unexpected files");
    empty(p.join("receipts").to_str().context("receipt path")?)?;
    let mut members = serde_json::Map::new();
    for (name, digest, ino, mode) in OLD_MEMBERS {
        let file = p.join(name);
        let id = identity(&file)?;
        let original = Bound::new(receipt(name), digest);
        let retained = Bound::new(Path::new(ARCHIVED).join(name), digest);
        Bound::new(&file, digest).bytes(mode == 0o400)?;
        ensure!(
            id.0 == 66305
                && id.1 == ino
                && id.3 == 0
                && id.4 & 0o7777 == mode
                && fs::symlink_metadata(&file)?.gid() == 0
                && identity(&file)? == id,
            "prior package member drift"
        );
        members.insert(
            name.to_owned(),
            json!({"prior":original,"retained":retained,"identity":id}),
        );
    }
    let dir = fs::symlink_metadata(p)?;
    let receipts = fs::symlink_metadata(p.join("receipts"))?;
    Ok(
        json!({"members":members,"device":dir.dev(),"state_inode":dir.ino(),"receipts_inode":receipts.ino()}),
    )
}
fn restore_context(n: &mut Native, auth: &Value) -> Result<Value> {
    let _cycle = cadence_lock()?;
    let _source = lock_source()?;
    let d = prior()?;
    released(n)?;
    let cohort = source(&Bound::new(HANDOFF, HANDOFF_SHA))?;
    ensure!(
        cohort["terminal"]["archive"] == d["archive"]
            && cohort["terminal"]["sidecar"] == d["sidecar"],
        "cohort changed"
    );
    let fields = "Id,InvocationID,ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job,ExecMainPID,ExecMainStatus,Result,NRestarts,ExecMainExitTimestampMonotonic";
    let owner = n.show_fields(UNIT, fields)?;
    assert_failed(&owner)?;
    ensure!(
        owner["ExecMainExitTimestampMonotonic"] == d["owner"]["ExecMainExitTimestampMonotonic"],
        "termination changed"
    );
    let cgroup = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    absent(&cgroup)?;
    empty(SCRATCH)?;
    let before = old_members(STATE)?;
    absent(Path::new(ARCHIVED))?;
    absent(Path::new(LEDGER))?;
    fs::DirBuilder::new().mode(0o700).create(LEDGER)?;
    let ledger = Path::new(LEDGER);
    let intent = save_json(
        ledger,
        "intent.json",
        &json!({"owner":owner,"state":before,"qualification":auth,
            "prior_observation":Bound::new(REPORT,REPORT_SHA),"failure":Bound::new(FAILURE,FAILURE_SHA)}),
    )?;
    ensure!(
        old_members(STATE)? == before && n.show_fields(UNIT, fields)? == owner,
        "prior changed before retention"
    );
    absent(&cgroup)?;
    let from = std::ffi::CString::new(STATE)?;
    let to = std::ffi::CString::new(ARCHIVED)?;
    // The only path move is the exact already drained error package. Both
    // literals are on the same filesystem. No replace, copy or deletion.
    if unsafe {
        libc::renameat2(
            libc::AT_FDCWD,
            from.as_ptr(),
            libc::AT_FDCWD,
            to.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    } != 0
    {
        return Err(std::io::Error::last_os_error().into());
    }
    File::open(FILESYSTEM)?.sync_all()?;
    ensure!(
        old_members(ARCHIVED)? == before && n.show_fields(UNIT, fields)? == owner,
        "failure custody changed"
    );
    absent(Path::new(STATE))?;
    absent(&cgroup)?;
    let retained = save_json(
        ledger,
        "retained.json",
        &json!({"schema":"foundation-epoch256-git-failure-retention-v1",
        "intent":intent,"owner":owner,"state":before,"failure":Bound::new(FAILURE,FAILURE_SHA),
        "release":auth["release"],"actor":auth["actor"],"launch_issued":false,"publication_authorized":false}),
    )?;
    // The parent retains the separate decision to reset this exact failed unit.
    Ok(json!({"retained":retained,"reset_issued":false,"launch_issued":false}))
}
fn retained(sha: &str, auth: &Value) -> Result<Bound> {
    let reference = Bound::new(Path::new(LEDGER).join("retained.json"), sha);
    let r = reference.sealed()?;
    let i = lease(&r["intent"], Path::new(LEDGER).join("intent.json"))?.sealed()?;
    let fail = prior()?;
    assert_failed(&r["owner"])?;
    ensure!(
        r["schema"] == "foundation-epoch256-git-failure-retention-v1"
            && r["release"] == auth["release"]
            && r["actor"] == auth["actor"]
            && r["failure"] == json!(Bound::new(FAILURE, FAILURE_SHA))
            && i["failure"] == r["failure"]
            && i["owner"] == r["owner"]
            && i["state"] == r["state"]
            && r["state"] == old_members(ARCHIVED)?
            && i["prior_observation"] == json!(Bound::new(REPORT, REPORT_SHA))
            && fail["invocation_id"] == FAILED,
        "failure was not preserved"
    );
    Ok(reference)
}

// Same frame, owner, pricing, inventory and post-launch checks as V1.
fn dispatch(n: &mut Native, qualified: &Value, handoff: &Bound, auth: &Value) -> Result<Value> {
    let _cycle = cadence_lock()?;
    let _source = lock_source()?;
    let cohort = source(handoff)?;
    let (socket, identity) = agent()?;
    ensure!(
        identity == auth["agent"],
        "agent changed after qualification"
    );
    released(n)?;
    unoccupied(n)?;
    empty(SCRATCH)?;
    let plan = lease(&qualified["reader_plan"], PLAN)?;
    let writes = delivery271::git_write_paths(n, &plan)?
        .into_iter()
        .collect::<Vec<_>>()
        .join(" ");
    let image = std::env::current_exe()?;
    let executable = image.to_str().context("dispatcher path")?;
    ensure!(
        qualified["dispatcher"]["path"] == OLD
            && auth["actor"]["path"] == executable
            && executable == APP
            && !executable.contains(char::is_whitespace),
        "unsafe dispatcher path"
    );
    let measured = measure(n, None, Some(Quote::CensusReady226))?;
    let census = save_json(&n.root, "roster.json", &measured)?;
    let initial = fit(n, &census)?;
    let target = inventory(n)?;
    let inspected = now()?;
    ensure!(
        source(handoff)? == cohort,
        "source changed during admission"
    );
    released(n)?;
    unoccupied(n)?;
    empty(SCRATCH)?;
    let price = fit(n, &census)?;
    ensure!(
        price["controller"] == initial["controller"],
        "controller changed between fits"
    );
    fresh(inspected, now()?, 30)?;
    let args = argv(&plan);
    for path in [STATE, RECEIPTS, PROOF] {
        fs::DirBuilder::new().mode(0o700).create(path)?;
        private(Path::new(path))?;
    }
    File::open(FILESYSTEM)?.sync_all()?;
    let booking = json!({"schema":"foundation-epoch256-delivery-admission-v1","epoch":256,
        "unit":UNIT,"handoff":handoff,"qualification":qualified,"reader_identity":auth,"ordinary_sync_admitted":true,
        "archive_copy_bytes":0,"retirement_authorized":false,
        "archive":cohort["terminal"]["archive"],"sidecar":cohort["terminal"]["sidecar"],
        "argv":args,"reader_plan":plan,"cpus":CPUS,"runtime":RUNTIME,"memory":MEMORY,"evidence":EVIDENCE,
        "census":census,"initial_fit":initial,"final_fit":price,"inventory":target,"inventory_seconds":inspected});
    let admission = save_json(Path::new(STATE), "admission.json", &booking)?;
    let mut options = vec![
        "--quiet".into(),
        format!("--unit={UNIT}"),
        "--service-type=exec".into(),
        delivery271::AUTH.into(),
        format!("--setenv=SSH_AUTH_SOCK={socket}"),
        format!("--setenv=GIT_SSH_COMMAND={SSH}"),
        "--property=TimeoutStartSec=12s".into(),
        format!("--property=AllowedCPUs={CPUS}"),
        format!("--property=CPUAffinity={CPUS}"),
        format!("--property=MemoryMax={MEMORY}"),
        "--property=MemorySwapMax=0".into(),
        format!("--property=RuntimeMaxSec={RUNTIME}s"),
        "--property=TasksMax=256".into(),
        "--property=Delegate=no".into(),
        "--property=Restart=no".into(),
        "--property=KillMode=control-group".into(),
        "--property=ProtectHome=read-only".into(),
        "--property=ProtectSystem=strict".into(),
        "--property=ProtectControlGroups=yes".into(),
        "--property=NoNewPrivileges=yes".into(),
        "--property=UMask=0077".into(),
        "--property=LimitCORE=0".into(),
        "--setenv=RUST_MIN_STACK=67108864".into(),
        "--setenv=RAYON_NUM_THREADS=4".into(),
        "--setenv=TOKIO_WORKER_THREADS=2".into(),
        "--setenv=MALLOC_ARENA_MAX=2".into(),
        "--setenv=GIT_TERMINAL_PROMPT=0".into(),
        format!("--property=ReadWritePaths={RECEIPTS} {SCRATCH} {writes} {PROOF}"),
        format!("--property=BindReadOnlyPaths={OUTPUT}/{ARCHIVE} {OUTPUT}/{SIDECAR}"),
        format!(
            "--property=ExecStartPre={executable} {PROBE} {}",
            admission.sha256
        ),
        format!("--property=StandardOutput=append:{STATE}/operation.log"),
        "--property=StandardError=inherit".into(),
        "--".into(),
    ];
    options.extend(args.iter().cloned());
    n.run(
        "/usr/bin/systemd-run",
        &options.iter().map(String::as_str).collect::<Vec<_>>(),
    )?;
    let (owner, _, ticks) = inspect(n, &booking)?;
    let proof = local(Path::new(PROOF).join("proof.json"))?;
    let trial = proof.sealed()?;
    verify_proof(&trial, text(&owner, "InvocationID")?, &admission, &booking)?;
    fresh(num(&trial, "measured_seconds")?, now()?, 30)?;
    let launch = save_json(
        Path::new(STATE),
        "launch.json",
        &json!({
        "schema":"foundation-epoch256-delivery-launch-v1","owner":owner,"process_start_ticks":ticks,
        "admission":admission,"argv":args,"started_seconds":now()?,"reader_preflight":proof}),
    )?;
    let claim = save_json(
        Path::new(STATE),
        "pipeline-claim.json",
        &json!({
        "epoch":256,"phase":"upload-readback","unit":UNIT,"invocation_id":owner["InvocationID"],
        "expected_exec_start":owner["ExecStart"],"evidence":[admission,launch]}),
    )?;
    Ok(
        json!({"launch":launch,"admission":admission,"pipeline_claim":claim,"census":census,"reader_preflight":proof,"retained_failure":auth["retained"],
        "delivery_complete":false,"retirement_authorized":false}),
    )
}

pub(super) fn run(mode: &str, args: &[&str]) -> Result<()> {
    if let (PROBE, [digest]) = (mode, args) {
        ensure!(sha(digest), "admission digest");
        return preflight(digest);
    }
    let release = match (mode, args) {
        (CHECK_AUTH | RETAIN, [release]) if sha(release) => *release,
        (START, [release, prior]) if sha(release) && sha(prior) => *release,
        _ => bail!("unsupported Git repair operation or missing binding"),
    };
    let root = Path::new(FILESYSTEM).join(format!(
        "horizon262-foundation-roster-256-{}-{}-{}",
        mode.trim_start_matches('-'),
        std::process::id(),
        mono()?
    ));
    trusted_parents(&root)?;
    fs::DirBuilder::new().mode(0o700).create(&root)?;
    let mut n = Native {
        root,
        counter: 0,
        deadline: Some(capacity::add(mono()?, 180_000_000)?),
    };
    let op = (|| -> Result<Value> {
        ensure!(
            fs::read_to_string("/proc/sys/kernel/random/boot_id")?
                .trim()
                .replace('-', "")
                == BOOT,
            "foreign boot"
        );
        let (_, identity) = agent()?;
        let (q, mut auth) = qualify(&mut n, release)?;
        auth["agent"] = identity;
        let qualification = save_json(&n.root, "identity-qualification.json", &auth)?;
        match mode {
            CHECK_AUTH => {
                prior()?;
                Ok(
                    json!({"identity_qualification":qualification,"original_qualification":auth["original_qualification"],
                  "launch_issued":false,"publication_authorized":false}),
                )
            }
            RETAIN => restore_context(&mut n, &auth),
            START => {
                let previous = retained(args[1], &auth)?;
                auth["retained"] = json!(previous);
                dispatch(&mut n, &q, &Bound::new(HANDOFF, HANDOFF_SHA), &auth)
            }
            _ => bail!("invalid mode"),
        }
    })();
    match op {
        Ok(v) => println!("{v}"),
        Err(e) => {
            let r = save_json(
                &n.root,
                "failure.json",
                &json!({"mode":mode,"error":format!("{e:#}")}),
            )?;
            eprintln!("{}", json!({"failure":r}));
            return Err(e);
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    const NEW: &str = "2198636ddac6403dbac40c0f56a6ae77";
    #[test]
    fn allows_only_new_service_identity() {
        let group = format!("0::/system.slice/{UNIT}\n");
        let status = "Uid:\t0 0 0 0\nGid:\t0 0 0 0\nUmask:\t0077\nNoNewPrivs:\t1\nCpus_allowed_list:\t48-51\n";
        service_identity(NEW, &group, status).unwrap();
        for x in [FAILED, "", "0", "00000000000000000000000000000000"] {
            assert!(service_identity(x, &group, status).is_err());
        }
        for bad in [
            status.replace("48-51", "48"),
            status.replace("0077", "0022"),
            status.replace("Privs:\t1", "Privs:\t0"),
            status.replace("0 0 0 0", "1000 1000 1000 1000"),
        ] {
            assert!(service_identity(NEW, &group, &bad).is_err());
        }
        assert!(service_identity(NEW, "0::/system.slice/guest.service", status).is_err());
    }
    #[test]
    fn requires_working_reader_login() {
        let a = json!({"uid":1000,"inode":111,"path_digest":"a".repeat(64)});
        login(SSH, "0", &a, &a).unwrap();
        for (s, p) in [("", "0"), ("/usr/bin/ssh", "0"), (SSH, "1")] {
            assert!(login(s, p, &a, &a).is_err());
        }
        for key in ["uid", "inode", "path_digest"] {
            let mut v = a.clone();
            v[key] = Value::Null;
            assert!(login(SSH, "0", &v, &a).is_err());
        }
    }
    #[test]
    fn rejects_bad_socket_spellings() {
        assert!(safe_socket("/run/user/1000/keyring/ssh"));
        for p in [
            "",
            "agent",
            "/run/../x",
            "/x/ssh%h",
            "/x/ssh$h",
            "/x/ssh h",
            "/x//a",
            "/x/",
            "/x/\nSSH=1",
            "/x/agent;test",
        ] {
            assert!(!safe_socket(p));
        }
    }
    #[test]
    fn binds_original_failure() {
        let o = json!({"Id":UNIT,"InvocationID":FAILED,"ActiveState":"failed","SubState":"failed","ExecMainPID":"3195117",
            "ExecMainStatus":"1","Result":"exit-code","NRestarts":"0","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""});
        assert_failed(&o).unwrap();
        for k in o.as_object().unwrap().keys() {
            let mut v = o.clone();
            v[k] = Value::Null;
            assert!(assert_failed(&v).is_err());
        }
    }
    #[test]
    fn rejects_partial_retry_proof() {
        let a = Bound::new(receipt("admission.json"), "f".repeat(64));
        let b = json!({"reader_identity":{"actor":{"path":APP},"agent":{"inode":5}},"qualification":{"published_head":"c".repeat(40)}});
        let p = json!({"schema":"foundation-epoch256-git-prestart-v1","service":UNIT,"invocation_id":NEW,
            "boot_id":BOOT,"admission":a,"agent":{"inode":5},"git_uid":1000,"git_gid":1000,
            "reader":READER,"reader_plan":Bound::new(PLAN,PLAN_SHA),"published_head":"c".repeat(40),"scopes":28,
            "actual_fetch":true,"original_prestart":Bound::new(OLD,OLD_SHA),"actor":{"path":APP},
            "archive_bytes_read_by_probe":0,"publication_authorized":false});
        verify_proof(&p, NEW, &a, &b).unwrap();
        for k in p.as_object().unwrap().keys() {
            let mut bad = p.clone();
            bad[k] = Value::Null;
            assert!(verify_proof(&bad, NEW, &a, &b).is_err(), "{k}");
        }
        assert!(verify_proof(&p, FAILED, &a, &b).is_err());
    }
    fn maps() -> (Value, Value) {
        let mut old = json!({"other":"d".repeat(64)});
        old[SOURCE] = json!(PRIOR_SOURCE);
        let mut new = old.clone();
        new[SOURCE] = json!("c".repeat(64));
        for p in EXTRA {
            new[p] = json!("e".repeat(64));
        }
        (old, new)
    }
    #[test]
    fn only_exact_retry_sources() {
        let (old, new) = maps();
        unchanged_map(&old, &new, &new).unwrap();
        for key in [SOURCE, EXTRA[0], EXTRA[1], "other", "unrelated"] {
            let mut bad = new.clone();
            bad[key] = json!("z");
            assert!(unchanged_map(&old, &bad, &new).is_err());
        }
    }
    #[test]
    fn rejects_lost_test_or_wrong_map() {
        let (old, new) = maps();
        let donor = json!({"source_revision":DONOR_REV,"source_hashes":old,"per_depfile_source_hashes":{"a":old},"additional_exact_tests":{"prior":""}});
        let mut status = json!({"source_hashes":new,"per_depfile_source_hashes":{"a":new},"tests_passed":true,
             "publication_authorized":false,"additional_exact_tests":{}});
        let names = SELECTED
            .iter()
            .map(|s| format!("native262::foundation_roster::publication256::retry::tests::{s}"))
            .chain(["prior".to_owned()]);
        for name in names {
            status["additional_exact_tests"][name.as_str()] = json!(format!(
                "running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
            ));
        }
        accepted_retry(&donor, &status).unwrap();
        for key in [
            "source_hashes",
            "per_depfile_source_hashes",
            "tests_passed",
            "publication_authorized",
            "additional_exact_tests",
        ] {
            let mut bad = status.clone();
            bad[key] = Value::Null;
            assert!(accepted_retry(&donor, &bad).is_err());
        }
        status["additional_exact_tests"]["prior"] = json!("filtered");
        assert!(accepted_retry(&donor, &status).is_err());
    }
}
