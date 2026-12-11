//! Root-owned composition for the already-qualified strict231 Rust integrity actor.
//! Resource decisions reuse the byte-pinned accepted fitter and controller supplement.
//! No replay, full-PoH, R2, credential mutation, or failed-generation replacement exists.
#[path = "../strict231_recovery_policy.rs"]
mod policy;
use anyhow::{Context, Result, bail, ensure};
use policy::*;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt, symlink},
    path::{Path, PathBuf},
    process::Command,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
const OP: &str = "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-operator-dec11-v1";
const STAGE: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-strict-runtime-preparation-dec11-v1";
const TINY: &str = "/var/lib/jetstreamer/horizon231-99941839-strict-overlap-actor-build-dec11-v1";
const TINY_SHA: &str = "518d8fa6fb97863ae9ee743c11ab5f44afb2e08aa83e3ddab10c2db0d1adf34e";
const ACTOR_SHA: &str = "6d41b3fb75e208605e3f2d5bb877d7a58a2b8fdca4d10ff9d5ad61a90ebf9c83";
const SOURCE_SHA: &str = "47bf70e3f6460ee779d74307cfa8138822c36655d704db9d4fa6fcd0c7c4613c";
const POLICY_SHA: &str = "87164252941d23d7c9c289ac827168a71053a808663528afc18270070832facf";
const COMMON: &str =
    "/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/dispatch-v2.py";
const COMMON_SHA: &str = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba";
const FIT_SHA: &str = "b1c36de0ef33322557c5892a7b37af9a82e85bc4f59866c5b5363a660ce3ebf1";
const SUPPLEMENT_SHA: &str = "4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf";
const SEALER: &str =
    "/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment";
const SEALER_SHA: &str = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853";
const REPO: &str = "/home/ubuntu/workspace/jetstreamer";
const OWN_PATH: &str = "tools/horizon257-source-profile/src/bin/epoch231_strict_operator.rs";
const OWN_BYTES: &[u8] = include_bytes!("epoch231_strict_operator.rs");
const RUN_TEMPLATE: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_strict_recovery/foundation-231-99941839-strict-overlap-recovery-v1.service.in"
);
const COLLECT_TEMPLATE: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_strict_recovery/foundation-231-99941839-strict-overlap-recovery-collect-v1.service.in"
);
const FIELDS: &str = "Id,LoadState,ActiveState,Transient,DropInPaths,NeedDaemonReload,FragmentPath,Type,User,Group,Slice,ExecStart,ExecStartPre,ExecStartPost,ExecCondition,OnSuccess,OnFailure,After,AllowedCPUs,CPUAffinity,MemoryMax,MemorySwapMax,RuntimeMaxUSec,TimeoutStopUSec,KillMode,Restart,TasksMax,LimitFSIZE,UMask,NoNewPrivileges,PrivateNetwork,PrivateTmp,ProtectSystem,ProtectHome,ReadWritePaths,ReadOnlyPaths,CapabilityBoundingSet,AmbientCapabilities,Environment,EnvironmentFiles,PassEnvironment,RootDirectory,RootImage";
fn s<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v[k].as_str().with_context(|| format!("missing {k}"))
}
fn hash(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn now() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_millis() as u64
}
fn boot() -> Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', ""))
}
fn ident(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),"mtime_ns":m.mtime()as i128*1_000_000_000+m.mtime_nsec()as i128,"ctime_ns":m.ctime()as i128*1_000_000_000+m.ctime_nsec()as i128})
}
fn read(p: &Path, max: u64) -> Result<Vec<u8>> {
    ensure!(p.is_absolute() && p.canonicalize()? == p, "canonical input");
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(p)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file() && m.uid() == 0 && m.nlink() == 1 && m.mode() & 0o222 == 0 && m.len() <= max,
        "immutable input custody: {}",
        p.display()
    );
    let id = ident(&m);
    let mut b = Vec::new();
    Read::by_ref(&mut f).take(max + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 <= max && id == ident(&f.metadata()?) && id == ident(&p.symlink_metadata()?),
        "input changed"
    );
    Ok(b)
}
fn r(p: impl AsRef<Path>) -> Result<Value> {
    let p = p.as_ref();
    let b = read(p, 256 << 20)?;
    Ok(reference(p.to_str().context("path")?, &hash(&b)))
}
fn bound(v: &Value) -> Result<Value> {
    let p = Path::new(s(v, "path")?);
    let b = read(p, 24 << 20)?;
    ensure!(hash(&b) == s(v, "sha256")?, "bound hash {}", p.display());
    Ok(serde_json::from_slice(&b)?)
}
fn pinned(p: impl AsRef<Path>, sha: &str) -> Result<Value> {
    bound(&reference(p.as_ref().to_str().context("path")?, sha))
}
fn write(p: &Path, b: &[u8], mode: u32) -> Result<Value> {
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(mode)
        .custom_flags(libc::O_NOFOLLOW)
        .open(p)?;
    f.write_all(b)?;
    f.sync_all()?;
    File::open(p.parent().context("parent")?)?.sync_all()?;
    Ok(reference(p.to_str().context("path")?, &hash(b)))
}
fn save(p: impl AsRef<Path>, v: &Value) -> Result<Value> {
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    write(p.as_ref(), &b, 0o400)
}
fn cmd(program: &str, args: &[&str]) -> Result<String> {
    let o = Command::new(program).args(args).output()?;
    ensure!(
        o.status.success(),
        "command failed {program}: {}",
        String::from_utf8_lossy(&o.stderr)
    );
    ensure!(o.stdout.len() < 24 << 20, "command output bound");
    Ok(String::from_utf8(o.stdout)?.trim().to_owned())
}
fn git(args: &[&str]) -> Result<String> {
    let mut a = vec![
        "-c",
        "safe.directory=/home/ubuntu/workspace/jetstreamer",
        "-C",
        REPO,
    ];
    a.extend_from_slice(args);
    cmd("/usr/bin/git", &a)
}
fn props(unit: &str, fields: &str) -> Result<Value> {
    let raw = cmd(
        "/usr/bin/systemctl",
        &["show", unit, &format!("--property={fields}")],
    )?;
    let mut m = serde_json::Map::new();
    for line in raw.lines() {
        let (k, v) = line.split_once('=').context("property")?;
        ensure!(m.insert(k.into(), json!(v)).is_none(), "duplicate property");
    }
    Ok(Value::Object(m))
}
fn drained(unit: &str) -> Result<Value> {
    let p = props(
        unit,
        "ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID",
    )?;
    ensure!(
        matches!(p["ActiveState"].as_str(), Some("inactive" | "failed"))
            && p["MainPID"] == "0"
            && p["ControlPID"] == "0"
            && p["ControlGroup"] == ""
            && p["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
        "not drained {unit}"
    );
    Ok(p)
}
fn unused(unit: &str) -> Result<()> {
    ensure!(
        props(unit, "LoadState,ActiveState,Job")?
            == json!({"LoadState":"not-found","ActiveState":"inactive","Job":""})
            && !Path::new("/etc/systemd/system").join(unit).exists(),
        "existing unit {unit}"
    );
    ensure!(
        cmd(
            "/usr/bin/journalctl",
            &["--no-pager", "-o", "json", &format!("_SYSTEMD_UNIT={unit}")]
        )?
        .is_empty(),
        "previous invocation {unit}"
    );
    Ok(())
}
fn helper_pins() -> Result<()> {
    for (p, h) in [
        (COMMON.to_owned(), COMMON_SHA),
        (format!("{TINY}/admit.py"), FIT_SHA),
        (format!("{TINY}/controller227.py"), SUPPLEMENT_SHA),
        (SEALER.to_owned(), SEALER_SHA),
    ] {
        ensure!(r(&p)? == reference(&p, h), "helper pin {p}");
    }
    Ok(())
}
fn success(unit: &str, iid: &str, boot_id: &str) -> Result<Value> {
    helper_pins()?;
    let code = "import runpy,sys,json; h=runpy.run_path(sys.argv[1]); print(json.dumps(h['clean_success'](sys.argv[2],sys.argv[3],sys.argv[4])))";
    Ok(serde_json::from_str(&cmd(
        "/usr/bin/python3",
        &["-IB", "-c", code, COMMON, unit, iid, boot_id],
    )?)?)
}
fn source_proof(config: &Value) -> Result<Value> {
    let tip = git(&["rev-parse", "origin/account-updates"])?;
    ensure!(
        git(&["ls-remote", "origin", "refs/heads/account-updates"])?
            .split_whitespace()
            .next()
            == Some(tip.as_str()),
        "refresh origin before action"
    );
    git(&[
        "merge-base",
        "--is-ancestor",
        s(config, "source_revision")?,
        &tip,
    ])?;
    let o = Command::new("/usr/bin/git")
        .args([
            "-c",
            "safe.directory=/home/ubuntu/workspace/jetstreamer",
            "-C",
            REPO,
            "show",
            &format!("{tip}:{OWN_PATH}"),
        ])
        .output()?;
    ensure!(
        o.status.success() && o.stdout == OWN_BYTES,
        "operator source not published unchanged"
    );
    for (unit, template) in [(UNIT, RUN_TEMPLATE), (COLLECT, COLLECT_TEMPLATE)] {
        let path = format!(
            "scripts/horizon_foundation_delivery247_20261124/epoch231_strict_recovery/{unit}.in"
        );
        let o = Command::new("/usr/bin/git")
            .args([
                "-c",
                "safe.directory=/home/ubuntu/workspace/jetstreamer",
                "-C",
                REPO,
                "show",
                &format!("{tip}:{path}"),
            ])
            .output()?;
        ensure!(
            o.status.success() && o.stdout == template.as_bytes(),
            "current service template differs: {unit}"
        );
    }
    let accepted_operator = bound(&config["operator_acceptance"])?;
    ensure!(
        accepted_operator["tests_passed"] == true
            && accepted_operator["cgroup_drained"] == true
            && accepted_operator["normal_test_count"] == 15
            && accepted_operator["actual_metadata_test_count"] == 1
            && accepted_operator["artifact"] == config["operator_artifact"]
            && accepted_operator["source_hashes"][OWN_PATH] == hash(OWN_BYTES),
        "operator qualification receipt"
    );
    let operator_launch = bound(&accepted_operator["launch"])?;
    let operator_unit = s(&operator_launch["owner"], "ControlGroup")?
        .strip_prefix("/system.slice/")
        .context("operator compiler unit")?;
    ensure!(!operator_unit.contains('/'), "operator compiler scope");
    drained(operator_unit)?;
    ensure!(
        success(
            operator_unit,
            s(&operator_launch["owner"], "InvocationID")?,
            &boot()?
        )? == accepted_operator["pid1_success"],
        "operator compiler PID1 success"
    );
    let mut paths = std::collections::BTreeMap::new();
    let mut proofs = serde_json::Map::new();
    for kind in ["native", "collector", "fleet"] {
        let b = bound(&config["builds"][kind])?;
        ensure!(
            b["tests_passed"] == true && !s(&b, "pid1_success")?.is_empty(),
            "unqualified controls"
        );
        ensure!(
            r(s(&b["artifact"], "path")?)? == b["artifact"],
            "control artifact"
        );
        let launch = bound(&b["launch"])?;
        let cg = s(&launch["owner"], "ControlGroup")?;
        let unit = cg.strip_prefix("/system.slice/").context("compiler unit")?;
        ensure!(!unit.contains('/'), "compiler cgroup");
        drained(unit)?;
        ensure!(
            success(unit, s(&launch["owner"], "InvocationID")?, &boot()?)? == b["pid1_success"],
            "compiler PID1 proof"
        );
        for (p, h) in b["source_hashes"].as_object().context("source map")? {
            let h = h.as_str().context("source digest")?;
            let o = Command::new("/usr/bin/git")
                .args([
                    "-c",
                    "safe.directory=/home/ubuntu/workspace/jetstreamer",
                    "-C",
                    REPO,
                    "show",
                    &format!("{tip}:{p}"),
                ])
                .output()?;
            ensure!(
                o.status.success() && hash(&o.stdout) == h,
                "current compiled input {p}"
            );
            if let Some(old) = paths.insert(p.clone(), h.to_owned()) {
                ensure!(old == h, "control source disagreement");
            }
        }
        proofs.insert(kind.into(), config["builds"][kind].clone());
    }
    let native = bound(&config["native_release"])?;
    ensure!(
        native["build"] == config["builds"]["native"]
            && native["roster"] == bound(&config["builds"]["native"])?["artifact"],
        "native release"
    );
    let tiny = pinned(format!("{TINY}/accepted-build.json"), TINY_SHA)?;
    ensure!(
        tiny["tests_passed"] == true
            && tiny["cgroup_drained"] == true
            && tiny["normal_test_count"] == 7
            && tiny["actual_metadata_test_count"] == 1
            && tiny["artifact"] == reference(format!("{TINY}/output/recover"), ACTOR_SHA),
        "tiny acceptance"
    );
    ensure!(
        r(format!("{TINY}/output/recover"))? == tiny["artifact"],
        "tiny artifact"
    );
    for (p, h) in tiny["source_hashes"]
        .as_object()
        .context("tiny source map")?
    {
        let o = Command::new("/usr/bin/git")
            .args([
                "-c",
                "safe.directory=/home/ubuntu/workspace/jetstreamer",
                "-C",
                REPO,
                "show",
                &format!("{tip}:{p}"),
            ])
            .output()?;
        ensure!(
            o.status.success() && json!(hash(&o.stdout)) == *h,
            "tiny source changed"
        );
    }
    let binding = pinned(
        format!("{TINY}/controller227-binding.json"),
        "2820d8759ce28c14c9e85a8127236991d83099f981b33dcde952fd11911059ff",
    )?;
    for (p, h) in binding["compiled_source_hashes"]
        .as_object()
        .context("controller source")?
    {
        if !p.ends_with("/foundation_roster.rs") {
            ensure!(
                paths.get(p).map(String::as_str) == h.as_str(),
                "controller source drift"
            );
        }
    }
    Ok(
        json!({"revision":tip,"compiled_revision":config["source_revision"],"compiled_paths":paths.len(),"builds":proofs,"actor_acceptance":reference(format!("{TINY}/accepted-build.json"),TINY_SHA),"native_release":config["native_release"],"operator_source_sha256":hash(OWN_BYTES)}),
    )
}
fn make_plan() -> Value {
    json!({"schema":"foundation-epoch231-strict-overlap-recovery-plan-v1","actor":reference(format!("{STATE}/recover"),ACTOR_SHA),"source_sha256":SOURCE_SHA,"policy_sha256":POLICY_SHA,"comparator":reference(COMPARATOR,COMPARATOR_SHA),"comparator_acceptance":reference(ACCEPTANCE,ACCEPTANCE_SHA),"terminal":reference(format!("{RUNTIME}/terminal.json"),TERMINAL),"full_poh":reference(format!("{OLD}/poh-completion.json"),POH),"failure":reference(FAILURE_PATH,FAILURE),"comparison_timeout_seconds":1800,"memory_bytes":6u64<<30,"evidence_bytes":64u64<<20,"collection_memory_bytes":1u64<<30,"collection_evidence_bytes":4u64<<20,"replay_authorized":false,"publication_authorized":false})
}
fn prepare(config_path: &str, config_sha: &str) -> Result<Value> {
    helper_pins()?;
    let config = pinned(config_path, config_sha)?;
    ensure!(
        config["schema"] == "foundation-strict231-operator-bindings-v1",
        "config schema"
    );
    ensure!(
        r(std::env::current_exe()?)? == config["operator_artifact"],
        "operator image"
    );
    let proof = source_proof(&config)?;
    ensure!(
        !Path::new(STATE).exists() && !Path::new(OP).exists() && !Path::new(STAGE).exists(),
        "preserve existing generations"
    );
    let plan = make_plan();
    plan_policy(&plan)?;
    failure_policy(&bound(&plan["failure"])?)?;
    poh_policy(&bound(&plan["terminal"])?, &bound(&plan["full_poh"])?)?;
    bound(&plan["comparator_acceptance"])?;
    fs::create_dir(STAGE)?;
    fs::set_permissions(STAGE, fs::Permissions::from_mode(0o700))?;
    let planref = save(Path::new(STAGE).join("plan.json"), &plan)?;
    let configref = save(Path::new(STAGE).join("bindings.json"), &config)?;
    let runref = write(
        &Path::new(STAGE).join(format!("{UNIT}.in")),
        RUN_TEMPLATE.as_bytes(),
        0o400,
    )?;
    let collectref = write(
        &Path::new(STAGE).join(format!("{COLLECT}.in")),
        COLLECT_TEMPLATE.as_bytes(),
        0o400,
    )?;
    let runtime = save(
        Path::new(STAGE).join("runtime-deployment.json"),
        &json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":STATE,"members":[{"name":"recover","source":format!("{TINY}/output/recover"),"sha256":ACTOR_SHA,"mode":365},{"name":"plan.json","source":planref["path"],"sha256":planref["sha256"],"mode":292}]}),
    )?;
    let operator = save(
        Path::new(STAGE).join("operator-deployment.json"),
        &json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":OP,"members":[{"name":"operator","source":config["operator_artifact"]["path"],"sha256":config["operator_artifact"]["sha256"],"mode":365},{"name":"bindings.json","source":configref["path"],"sha256":configref["sha256"],"mode":292},{"name":format!("{UNIT}.in"),"source":runref["path"],"sha256":runref["sha256"],"mode":292},{"name":format!("{COLLECT}.in"),"source":collectref["path"],"sha256":collectref["sha256"],"mode":292}]}),
    )?;
    save(
        Path::new(STAGE).join("prepared.json"),
        &json!({"schema":"foundation-strict231-runtime-prepared-v1","source":proof,"bindings":configref,"plans":{"runtime":runtime,"operator":operator},"plan":reference(format!("{STATE}/plan.json"),s(&planref,"sha256")?),"services_started":false,"full_poh_repeated":false,"publication_authorized":false}),
    )
}
fn prepared() -> Result<Value> {
    bound(&r(Path::new(STAGE).join("prepared.json"))?)
}
fn seal() -> Result<Value> {
    let p = prepared()?;
    source_proof(&bound(&p["bindings"])?)?;
    for label in ["runtime", "operator"] {
        let v = &p["plans"][label];
        bound(v)?;
        cmd(
            SEALER,
            &[
                s(v, "path")?,
                "--plan-sha256",
                s(v, "sha256")?,
                "--self-sha256",
                SEALER_SHA,
            ],
        )?;
    }
    let check: Value = serde_json::from_str(&cmd(
        &format!("{STATE}/recover"),
        &["check", s(&p["plan"], "sha256")?],
    )?)?;
    save(
        Path::new(STAGE).join("sealed.json"),
        &json!({"prepared":r(Path::new(STAGE).join("prepared.json"))?,"runtime_seal":r(Path::new(STATE).join("deployment-seal-receipt.json"))?,"operator_seal":r(Path::new(OP).join("deployment-seal-receipt.json"))?,"check":check,"actual_sandbox_proof_pending":true,"services_started":false}),
    )
}
fn own_image(config: &Value) -> Result<()> {
    ensure!(
        std::env::current_exe()? == Path::new(OP).join("operator")
            && r(std::env::current_exe()?)?
                == reference(
                    format!("{OP}/operator"),
                    s(&config["operator_artifact"], "sha256")?
                ),
        "sealed operator image"
    );
    Ok(())
}
fn startup(phase: &str) -> Result<Value> {
    let unit = format!("foundation231-strict-overlap-{phase}-startup-v1.scope");
    let p = props(&unit, "ActiveState,ControlGroup,MemoryMax,MemorySwapMax")?;
    ensure!(
        p["ActiveState"] == "active"
            && p["MemoryMax"] == (512u64 << 20).to_string()
            && p["MemorySwapMax"] == "0"
            && p["ControlGroup"] == format!("/system.slice/{unit}")
            && fs::read_to_string("/proc/self/cgroup")? == format!("0::/system.slice/{unit}\n"),
        "separate bounded startup scope"
    );
    Ok(json!({"unit":unit,"properties":p,"pid":std::process::id(),"memory_bytes":512u64<<20}))
}
fn fit(config: &Value) -> Result<(File, Value)> {
    helper_pins()?;
    let release = bound(&config["native_release"])?;
    ensure!(
        r(s(&release["roster"], "path")?)? == release["roster"],
        "native image"
    );
    let folder = format!(
        "/var/lib/jetstreamer/horizon262-foundation-roster-231-strict-{}",
        now()
    );
    let cr: Value = serde_json::from_str(&cmd(
        s(&release["roster"], "path")?,
        &[&folder, "--active-census-ready-226"],
    )?)?;
    bound(&cr)?;
    let lock =
        File::open("/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock")?;
    ensure!(
        unsafe {
            libc::flock(
                std::os::fd::AsRawFd::as_raw_fd(&lock),
                libc::LOCK_EX | libc::LOCK_NB,
            )
        } == 0,
        "cycle lock busy"
    );
    // Composition only: both called policies are the accepted unchanged files.
    let code = "import json,runpy,sys; from pathlib import Path; c=json.loads(Path(sys.argv[1]).read_bytes()); s=runpy.run_path(sys.argv[2]); f=runpy.run_path(sys.argv[3]); p,w=s['projected'](c); q=f['live'](p,Path(sys.argv[4]),{40,41,45},(7<<30)+(512<<20),68<<20); s['recheck'](w); q['supplemental_controller227']=w; print(json.dumps(q))";
    let mut q: Value = serde_json::from_str(&cmd(
        "/usr/bin/python3",
        &[
            "-IB",
            "-c",
            code,
            s(&cr, "path")?,
            &format!("{TINY}/controller227.py"),
            &format!("{TINY}/admit.py"),
            STATE,
        ],
    )?)?;
    q["census"] = cr;
    q["roster_release"] = config["native_release"].clone();
    q["admission_controller_memory_bytes"] = json!(512u64 << 20);
    Ok((lock, q))
}
fn empty_array(k: &str, v: &str) -> Result<()> {
    let expected = match k {
        "ExecStartPre" | "ExecStartPost" | "ExecCondition" => "a(sasbttttuii) 0",
        "EnvironmentFiles" => "a(sb) 0",
        _ => bail!("omitted scalar {k}"),
    };
    ensure!(v == expected, "nonempty typed property {k}");
    Ok(())
}
fn sets(s: &str) -> BTreeSet<&str> {
    s.split_whitespace().collect()
}
fn production_props(unit: &str) -> Result<Value> {
    let mut p = props(unit, FIELDS)?;
    let obj = format!(
        "/org/freedesktop/systemd1/unit/{}",
        unit.bytes()
            .map(|b| if b.is_ascii_alphanumeric() {
                (b as char).to_string()
            } else {
                format!("_{b:02x}")
            })
            .collect::<String>()
    );
    for key in FIELDS.split(',') {
        if p.get(key).is_none() {
            let value = cmd(
                "/usr/bin/busctl",
                &[
                    "get-property",
                    "org.freedesktop.systemd1",
                    &obj,
                    "org.freedesktop.systemd1.Service",
                    key,
                ],
            )?;
            empty_array(key, &value)?;
            p[key] = json!("");
        }
    }
    p["After"] = json!(
        sets(s(&p, "After")?)
            .into_iter()
            .collect::<Vec<_>>()
            .join(" ")
    );
    Ok(p)
}
fn unit_policy(
    p: &Value,
    unit: &str,
    plan_sha: &str,
    admission_sha: &str,
    fragment: &str,
) -> Result<()> {
    let collect = unit == COLLECT;
    ensure!(unit == UNIT || collect, "foreign unit");
    ensure!(
        p["Id"] == unit
            && p["LoadState"] == "loaded"
            && p["ActiveState"] == "inactive"
            && p["Transient"] == "no"
            && p["DropInPaths"] == ""
            && p["NeedDaemonReload"] == "no",
        "unit identity/state"
    );
    ensure!(
        p["FragmentPath"] == fragment || p["FragmentPath"] == format!("/etc/systemd/system/{unit}"),
        "fragment"
    );
    for k in [
        "ExecStartPre",
        "ExecStartPost",
        "ExecCondition",
        "OnFailure",
        "EnvironmentFiles",
        "PassEnvironment",
        "RootDirectory",
        "RootImage",
    ] {
        ensure!(p[k] == "", "unexpected action {k}");
    }
    let argv = format!(
        "{STATE}/recover {} {plan_sha}{}",
        if collect { "collect" } else { "run" },
        if collect {
            String::new()
        } else {
            format!(" {admission_sha}")
        }
    );
    let prefix = format!("{{ path={STATE}/recover ; argv[]={argv} ; ignore_errors=no ; ");
    let exec = s(p, "ExecStart")?;
    ensure!(
        exec.starts_with(&prefix)
            && exec.matches("argv[]=").count() == 1
            && exec.matches('{').count() == 1,
        "exact ExecStart"
    );
    ensure!(
        p["OnSuccess"] == if collect { "" } else { COLLECT },
        "OnSuccess"
    );
    let mut after = sets(
        "-.mount basic.target sysinit.target system.slice systemd-journald.socket systemd-tmpfiles-setup.service tmp.mount",
    );
    if collect {
        after.insert(UNIT);
    }
    ensure!(sets(s(p, "After")?) == after, "dependency set changed");
    let affinity = s(p, "CPUAffinity")?.replace("40-41", "40 41");
    ensure!(
        sets(&affinity) == if collect { sets("45") } else { sets("40 41") },
        "affinity"
    );
    let expected = [
        ("Type", "exec"),
        ("User", "root"),
        ("Group", "root"),
        ("Slice", "system.slice"),
        ("AllowedCPUs", if collect { "45" } else { "40-41" }),
        ("MemorySwapMax", "0"),
        ("RuntimeMaxUSec", if collect { "2min" } else { "33min" }),
        ("TimeoutStopUSec", "15s"),
        ("KillMode", "control-group"),
        ("Restart", "no"),
        ("TasksMax", "128"),
        ("LimitFSIZE", "8388608"),
        ("UMask", "0077"),
        ("NoNewPrivileges", "yes"),
        ("PrivateNetwork", "yes"),
        ("PrivateTmp", "yes"),
        ("ProtectSystem", "strict"),
        ("ProtectHome", "read-only"),
    ];
    for (k, v) in expected {
        ensure!(p[k] == v, "unit property {k}");
    }
    ensure!(
        p["MemoryMax"] == ((if collect { 1u64 } else { 6u64 }) << 30).to_string(),
        "memory"
    );
    ensure!(p["ReadWritePaths"] == STATE, "writable root");
    let ro = static_paths(true);
    ensure!(
        sets(s(p, "ReadOnlyPaths")?) == ro.iter().map(String::as_str).collect(),
        "read-only statics"
    );
    for k in ["CapabilityBoundingSet", "AmbientCapabilities"] {
        ensure!(
            sets(s(p, k)?) == sets("cap_dac_override cap_dac_read_search"),
            "capabilities"
        );
    }
    ensure!(
        sets(s(p, "Environment")?) == sets("RUST_MIN_STACK=67108864 MALLOC_ARENA_MAX=2"),
        "environment"
    );
    Ok(())
}
fn static_paths(admission: bool) -> Vec<String> {
    let mut a = vec![
        "recover",
        "plan.json",
        "deployment-seal-receipt.json",
        "SHA256SUMS",
    ];
    if admission {
        a.push("admission.json");
    }
    a.iter().map(|n| format!("{STATE}/{n}")).collect()
}
fn ro_open(p: &Path) -> Result<Value> {
    let before = ident(&p.symlink_metadata()?);
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(p)?;
    ensure!(
        ident(&f.metadata()?) == before && ident(&p.symlink_metadata()?) == before,
        "readonly input moved"
    );
    let c = std::ffi::CString::new(p.as_os_str().as_encoded_bytes())?;
    let mut stat = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    ensure!(
        unsafe { libc::statvfs(c.as_ptr(), stat.as_mut_ptr()) } == 0,
        "statvfs"
    );
    ensure!(
        unsafe { stat.assume_init() }.f_flag & libc::ST_RDONLY != 0,
        "input mount writable"
    );
    match OpenOptions::new()
        .write(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(p)
    {
        Err(e) => ensure!(
            e.raw_os_error() == Some(libc::EROFS),
            "write denial must be EROFS"
        ),
        Ok(_) => bail!("writable input"),
    };
    Ok(
        json!({"path":p,"identity":before,"readonly_open":true,"write_rejected_errno":libc::EROFS,"payload_bytes_read":0}),
    )
}
fn fixture_unit(phase: &str) -> String {
    format!("qa-foundation-231-strict-sandbox-{phase}-v1.service")
}
fn expected_input_paths(plan: &Value) -> Result<Vec<PathBuf>> {
    let mut paths = static_paths(false)
        .into_iter()
        .map(PathBuf::from)
        .collect::<Vec<_>>();
    for k in [
        "comparator",
        "comparator_acceptance",
        "terminal",
        "full_poh",
        "failure",
    ] {
        paths.push(PathBuf::from(s(&plan[k], "path")?));
    }
    let prior = pinned(format!("{PREDECESSOR}/terminal.json"), PREDECESSOR_TERMINAL)?;
    paths.push(PathBuf::from(format!("{PREDECESSOR}/terminal.json")));
    let t = bound(&plan["terminal"])?;
    for doc in [&t, &prior] {
        for k in ["archive", "manifest"] {
            let row = &doc["private_output"][k];
            let p = PathBuf::from(s(row, "path")?);
            ensure!(
                ident(&p.symlink_metadata()?) == row["identity"],
                "closed input identity"
            );
            paths.push(p);
        }
    }
    Ok(paths)
}
fn sandbox_child(phase: &str, plan_sha: &str, host_mnt: &str, host_net: &str) -> Result<Value> {
    ensure!(phase == "run" || phase == "collect", "fixture phase");
    let plan = pinned(format!("{STATE}/plan.json"), plan_sha)?;
    let config = bound(&r(format!("{OP}/bindings.json"))?)?;
    own_image(&config)?;
    let status = fs::read_to_string("/proc/self/status")?;
    let vals = status
        .lines()
        .filter_map(|l| l.split_once(':'))
        .collect::<std::collections::BTreeMap<_, _>>();
    for k in ["CapEff", "CapBnd", "CapAmb"] {
        ensure!(
            u64::from_str_radix(vals.get(k).context("caps")?.trim(), 16)? == 6,
            "caps"
        );
    }
    for k in ["Uid", "Gid"] {
        ensure!(
            vals.get(k)
                .context("identity")?
                .split_whitespace()
                .collect::<Vec<_>>()
                == ["0", "0", "0", "0"],
            "root identity"
        );
    }
    ensure!(
        vals.get("NoNewPrivs").context("NNP")?.trim() == "1",
        "no new privileges"
    );
    let mut names = Vec::new();
    unsafe {
        let ptr = libc::if_nameindex();
        ensure!(!ptr.is_null(), "interfaces");
        let mut p = ptr;
        while !(*p).if_name.is_null() {
            names.push(std::ffi::CStr::from_ptr((*p).if_name).to_str()?.to_owned());
            p = p.add(1);
        }
        libc::if_freenameindex(ptr);
    }
    ensure!(names == ["lo"], "private network");
    ensure!(
        fs::read_link("/proc/self/ns/mnt")?.to_str() != Some(host_mnt)
            && fs::read_link("/proc/self/ns/net")?.to_str() != Some(host_net),
        "private namespaces"
    );
    for k in [
        "HORIZON_ACCESS_KEY_ID",
        "HORIZON_SECRET_ACCESS_KEY",
        "HORIZON_S3_ENDPOINT",
        "HORIZON_TOKEN",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ] {
        ensure!(std::env::var_os(k).is_none(), "credential exposure");
    }
    let mut affinity = unsafe { std::mem::zeroed::<libc::cpu_set_t>() };
    ensure!(
        unsafe {
            libc::sched_getaffinity(0, std::mem::size_of::<libc::cpu_set_t>(), &mut affinity)
        } == 0,
        "affinity read"
    );
    let actual = (0..libc::CPU_SETSIZE as usize)
        .filter(|cpu| unsafe { libc::CPU_ISSET(*cpu, &affinity) })
        .collect::<BTreeSet<_>>();
    ensure!(
        actual
            == if phase == "run" {
                BTreeSet::from([40, 41])
            } else {
                BTreeSet::from([45])
            },
        "kernel affinity"
    );
    let unit = fixture_unit(phase);
    let inv = std::env::var("INVOCATION_ID")?;
    let owner = props(
        &unit,
        "Id,MainPID,InvocationID,AllowedCPUs,MemoryMax,MemorySwapMax,PrivateNetwork,NoNewPrivileges,ProtectHome,ProtectSystem,ReadWritePaths,ReadOnlyPaths",
    )?;
    ensure!(
        owner["Id"] == unit
            && owner["MainPID"] == std::process::id().to_string()
            && owner["InvocationID"] == inv
            && iid(&json!(inv))
            && fs::read_to_string("/proc/self/cgroup")? == format!("0::/system.slice/{unit}\n"),
        "fixture owner"
    );
    ensure!(
        Path::new(STATE).metadata()?.mode() & 0o777 == 0o555
            && !Path::new(STATE).join("admission.json").exists(),
        "sealed directory/admission"
    );
    let check: Value =
        serde_json::from_str(&cmd(&format!("{STATE}/recover"), &["check", plan_sha])?)?;
    let mut opened = Vec::new();
    for p in expected_input_paths(&plan)? {
        opened.push(ro_open(&p)?);
    }
    // ProtectSystem=strict must also reject creating outside the explicitly writable state.
    let outside = Path::new(STATE)
        .parent()
        .unwrap()
        .join(format!(".strict231-outside-{}", std::process::id()));
    match OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&outside)
    {
        Err(e) => ensure!(e.raw_os_error() == Some(libc::EROFS), "outside denial"),
        Ok(_) => bail!(
            "outside writable; unexpected test file {}",
            outside.display()
        ),
    };
    expected_input_paths(&plan)?;
    let v = json!({"schema":"foundation-strict231-sandbox-proof-v1","phase":phase,"unit":unit,"invocation":inv,"boot_id":boot()?,"owner":owner,"plan":reference(format!("{STATE}/plan.json"),plan_sha),"actor":plan["actor"],"source_sha256":plan["source_sha256"],"policy_sha256":plan["policy_sha256"],"operator":r(format!("{OP}/operator"))?,"capabilities":6,"effective_uids":["0","0","0","0"],"effective_gids":["0","0","0","0"],"opened":opened,"actor_check":check,"archive_payload_bytes_read":0,"admission_absent":true,"receipt_create_fsync_readback":true,"outside_write_rejected_errno":libc::EROFS,"publication_authorized":false});
    let rr = save(format!("{STATE}/sandbox-{phase}.json"), &v)?;
    ensure!(
        bound(&rr)? == v && Path::new(STATE).metadata()?.mode() & 0o777 == 0o555,
        "fixture receipt roundtrip"
    );
    Ok(rr)
}
fn sandbox_receipt_policy(
    r: &Value,
    phase: &str,
    plan: &Value,
    pr: &Value,
    operator: &Value,
) -> Result<()> {
    let collect = phase == "collect";
    ensure!(
        r["schema"] == "foundation-strict231-sandbox-proof-v1"
            && r["phase"] == phase
            && r["unit"] == fixture_unit(phase)
            && iid(&r["invocation"])
            && iid(&r["boot_id"])
            && r["plan"] == *pr
            && r["actor"] == plan["actor"]
            && r["source_sha256"] == plan["source_sha256"]
            && r["policy_sha256"] == plan["policy_sha256"]
            && r["operator"] == *operator,
        "sandbox identity"
    );
    ensure!(
        r["capabilities"] == 6
            && r["effective_uids"] == json!(["0", "0", "0", "0"])
            && r["effective_gids"] == json!(["0", "0", "0", "0"])
            && r["archive_payload_bytes_read"] == 0
            && r["admission_absent"] == true
            && r["receipt_create_fsync_readback"] == true
            && r["outside_write_rejected_errno"] == libc::EROFS
            && r["publication_authorized"] == false,
        "sandbox proof"
    );
    let o = &r["owner"];
    ensure!(
        o["Id"] == fixture_unit(phase)
            && o["InvocationID"] == r["invocation"]
            && s(o, "MainPID")?.parse::<u32>()? > 0
            && o["AllowedCPUs"] == if collect { "45" } else { "40-41" },
        "sandbox owner"
    );
    ensure!(
        o["MemoryMax"] == ((if collect { 1u64 } else { 6u64 }) << 30).to_string()
            && o["MemorySwapMax"] == "0"
            && o["PrivateNetwork"] == "yes"
            && o["NoNewPrivileges"] == "yes"
            && o["ProtectSystem"] == "strict"
            && o["ProtectHome"] == "read-only"
            && o["ReadWritePaths"] == STATE,
        "sandbox envelope"
    );
    let a = r["opened"].as_array().context("opened inputs")?;
    let mut paths = BTreeSet::new();
    for item in a {
        ensure!(
            item["readonly_open"] == true
                && item["write_rejected_errno"] == libc::EROFS
                && item["payload_bytes_read"] == 0
                && paths.insert(s(item, "path")?),
            "sandbox input protection"
        );
    }
    ensure!(
        a.len() >= 14
            && static_paths(false)
                .iter()
                .all(|p| paths.contains(p.as_str())),
        "protected statics"
    );
    Ok(())
}
fn sandbox() -> Result<Value> {
    let controller = startup("sandbox")?;
    let p = prepared()?;
    let config = bound(&p["bindings"])?;
    own_image(&config)?;
    source_proof(&config)?;
    ensure!(
        bound(&r(format!("{STAGE}/sealed.json"))?)?["prepared"]
            == r(format!("{STAGE}/prepared.json"))?,
        "sealed binding"
    );
    let plan = bound(&p["plan"])?;
    let (_lock, fit) = fit(&config)?;
    let fitref = save(
        format!("{STAGE}/fixture-fit.json"),
        &json!({"fit":fit,"admission_controller":controller}),
    )?;
    let mut phases = serde_json::Map::new();
    for phase in ["run", "collect"] {
        let unit = fixture_unit(phase);
        unused(&unit)?;
        let cpu = if phase == "run" { "40-41" } else { "45" };
        let ram = if phase == "run" { "6G" } else { "1G" };
        let ro = static_paths(false).join(" ");
        let props = vec![
            format!("AllowedCPUs={cpu}"),
            format!("CPUAffinity={cpu}"),
            format!("MemoryMax={ram}"),
            "MemorySwapMax=0".into(),
            "RuntimeMaxSec=60s".into(),
            "User=root".into(),
            "Group=root".into(),
            "TasksMax=128".into(),
            "LimitFSIZE=8388608".into(),
            "UMask=0077".into(),
            "KillMode=control-group".into(),
            "Restart=no".into(),
            "NoNewPrivileges=yes".into(),
            "PrivateNetwork=yes".into(),
            "PrivateTmp=yes".into(),
            "ProtectSystem=strict".into(),
            "ProtectHome=read-only".into(),
            format!("ReadWritePaths={STATE}"),
            format!("ReadOnlyPaths={ro}"),
            "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH".into(),
            "AmbientCapabilities=CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH".into(),
            "Environment=RUST_MIN_STACK=67108864 MALLOC_ARENA_MAX=2".into(),
        ];
        let mut args = vec![
            "--quiet".to_owned(),
            "--wait".into(),
            "--service-type=exec".into(),
            format!("--unit={unit}"),
        ];
        args.extend(props.into_iter().map(|p| format!("--property={p}")));
        args.extend([
            "--".into(),
            format!("{OP}/operator"),
            "sandbox-child".into(),
            phase.into(),
            s(&p["plan"], "sha256")?.into(),
            fs::read_link("/proc/self/ns/mnt")?
                .to_string_lossy()
                .into_owned(),
            fs::read_link("/proc/self/ns/net")?
                .to_string_lossy()
                .into_owned(),
        ]);
        cmd(
            "/usr/bin/systemd-run",
            &args.iter().map(String::as_str).collect::<Vec<_>>(),
        )?;
        let rr = r(format!("{STATE}/sandbox-{phase}.json"))?;
        let v = bound(&rr)?;
        sandbox_receipt_policy(&v, phase, &plan, &p["plan"], &r(format!("{OP}/operator"))?)?;
        drained(&unit)?;
        let cursor = success(&unit, s(&v, "invocation")?, s(&v, "boot_id")?)?;
        phases.insert(
            phase.into(),
            json!({"receipt":rr,"unit":unit,"cgroup_gone":true,"pid1_success":cursor}),
        );
    }
    save(
        format!("{STAGE}/sandbox-qualified.json"),
        &json!({"schema":"foundation-strict231-sandbox-qualification-v1","fit":fitref,"phases":phases,"plan":p["plan"],"operator":r(format!("{OP}/operator"))?,"services_drained":true,"admission_not_created":true,"full_poh_repeated":false,"publication_authorized":false}),
    )
}
fn launch() -> Result<Value> {
    let controller = startup("run")?;
    let p = prepared()?;
    let config = bound(&p["bindings"])?;
    own_image(&config)?;
    let source = source_proof(&config)?;
    let plan = bound(&p["plan"])?;
    let q = bound(&r(format!("{STAGE}/sandbox-qualified.json"))?)?;
    ensure!(
        q["schema"] == "foundation-strict231-sandbox-qualification-v1"
            && q["plan"] == p["plan"]
            && q["services_drained"] == true
            && q["admission_not_created"] == true
            && q["full_poh_repeated"] == false
            && q["publication_authorized"] == false,
        "sandbox qualification"
    );
    ensure!(
        q["phases"].as_object().context("sandbox phases")?.len() == 2,
        "phase set"
    );
    bound(&q["fit"])?;
    for phase in ["run", "collect"] {
        let row = &q["phases"][phase];
        let rr = bound(&row["receipt"])?;
        sandbox_receipt_policy(&rr, phase, &plan, &p["plan"], &r(format!("{OP}/operator"))?)?;
        ensure!(
            row["receipt"]["path"] == format!("{STATE}/sandbox-{phase}.json")
                && row["unit"] == fixture_unit(phase)
                && row["cgroup_gone"] == true
                && rr["boot_id"] == boot()?,
            "sandbox receipt provenance"
        );
        let expected = expected_input_paths(&plan)?
            .into_iter()
            .map(|p| p.to_string_lossy().into_owned())
            .collect::<BTreeSet<_>>();
        let observed = rr["opened"]
            .as_array()
            .context("opened paths")?
            .iter()
            .map(|v| s(v, "path").map(str::to_owned))
            .collect::<Result<BTreeSet<_>>>()?;
        ensure!(expected == observed, "foreign sandbox input set");
        drained(&fixture_unit(phase))?;
        ensure!(
            success(
                &fixture_unit(phase),
                s(&rr, "invocation")?,
                s(&rr, "boot_id")?
            )? == row["pid1_success"],
            "sandbox PID1 proof"
        );
    }
    for unit in [UNIT, COLLECT] {
        unused(unit)?;
    }
    ensure!(
        !Path::new(STATE).join("admission.json").exists()
            && !Path::new(STATE).join("launch.json").exists(),
        "prior admission"
    );
    cmd(
        &format!("{STATE}/recover"),
        &["check", s(&p["plan"], "sha256")?],
    )?;
    let (_lock, mut fit) = fit(&config)?;
    fit["memory_bytes"] = json!(6u64 << 30);
    fit["evidence_bytes"] = json!(64u64 << 20);
    fit["cpus"] = json!([40, 41]);
    fit["siblings"] = json!([104, 105]);
    fit["collection_memory_bytes"] = json!(1u64 << 30);
    fit["collection_evidence_bytes"] = json!(4u64 << 20);
    fit["collection_cpus"] = json!([45]);
    fit["collection_siblings"] = json!([109]);
    let ad = json!({"schema":"foundation-epoch231-strict-overlap-recovery-admission-v1","plan":p["plan"],"actor":plan["actor"],"terminal":plan["terminal"],"full_poh":plan["full_poh"],"failure":plan["failure"],"boot_id":fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim(),"admitted_unix_ms":now(),"publication_authorized":false,"source":source,"admission_controller":controller,"sandbox":r(format!("{STAGE}/sandbox-qualified.json"))?,"fit":fit});
    let ar = save(format!("{STATE}/admission.json"), &ad)?;
    let mut rendered = serde_json::Map::new();
    for (unit, template) in [(COLLECT, COLLECT_TEMPLATE), (UNIT, RUN_TEMPLATE)] {
        let txt = template
            .replace("@PLAN_SHA@", s(&p["plan"], "sha256")?)
            .replace("@ADMISSION_SHA@", s(&ar, "sha256")?);
        ensure!(
            !txt.contains("@PLAN_SHA@") && !txt.contains("@ADMISSION_SHA@"),
            "unbound template"
        );
        let rr = write(&Path::new(STAGE).join(unit), txt.as_bytes(), 0o444)?;
        rendered.insert(unit.into(), rr);
    }
    cmd(
        "/usr/bin/systemd-analyze",
        &[
            "verify",
            s(&rendered[UNIT], "path")?,
            s(&rendered[COLLECT], "path")?,
        ],
    )?;
    for unit in [COLLECT, UNIT] {
        symlink(
            s(&rendered[unit], "path")?,
            Path::new("/etc/systemd/system").join(unit),
        )?;
    }
    File::open("/etc/systemd/system")?.sync_all()?;
    cmd("/usr/bin/systemctl", &["daemon-reload"])?;
    let mut loaded = serde_json::Map::new();
    for unit in [UNIT, COLLECT] {
        let row = production_props(unit)?;
        unit_policy(
            &row,
            unit,
            s(&p["plan"], "sha256")?,
            s(&ar, "sha256")?,
            s(&rendered[unit], "path")?,
        )?;
        ensure!(
            Path::new(s(&row, "FragmentPath")?).canonicalize()?
                == Path::new(s(&rendered[unit], "path")?)
                && r(s(&rendered[unit], "path")?)? == rendered[unit],
            "installed fragment"
        );
        loaded.insert(unit.into(), row);
    }
    ensure!(
        now() - ad["admitted_unix_ms"].as_u64().context("time")? < 60_000,
        "admission aged; retain and reconcile"
    );
    for unit in [UNIT, COLLECT] {
        ensure!(
            production_props(unit)? == loaded[unit],
            "effective unit changed"
        );
    }
    save(
        format!("{STAGE}/installation.json"),
        &json!({"admission":ar,"units":rendered,"effective_units":loaded,"source":source,"sandbox":q,"publication_authorized":false}),
    )?;
    cmd("/usr/bin/systemctl", &["start", UNIT])?;
    let deadline = Instant::now() + Duration::from_secs(15);
    while !Path::new(STATE).join("launch.json").exists() {
        ensure!(
            Instant::now() < deadline
                && matches!(
                    props(UNIT, "ActiveState")?["ActiveState"].as_str(),
                    Some("active" | "activating")
                ),
            "launch failed; preserve evidence"
        );
        std::thread::sleep(Duration::from_millis(100));
    }
    let l = bound(&r(format!("{STATE}/launch.json"))?)?;
    ensure!(
        l["admission"] == ar && l["plan"] == p["plan"],
        "actual launch binding"
    );
    save(
        format!("{STAGE}/root-launch.json"),
        &json!({"launch":r(format!("{STATE}/launch.json"))?,"admission":ar,"reserve_until_both_phases_drained":{"memory_bytes":7u64<<30,"evidence_bytes":68u64<<20,"cpus":[40,41,45],"siblings":[104,105,109]},"full_poh_repeated":false,"publication_authorized":false}),
    )
}
fn bind_controls(
    operator_acceptance: &str,
    native_path: &str,
    collector_path: &str,
    fleet_path: &str,
    release_path: &str,
) -> Result<Value> {
    let native_ref = r(native_path)?;
    let native = bound(&native_ref)?;
    let config = json!({"schema":"foundation-strict231-operator-bindings-v1",
        "source_revision":native["source_revision"],
        "operator_artifact":r(std::env::current_exe()?)?,"operator_acceptance":r(operator_acceptance)?,
        "builds":{"native":native_ref,"collector":r(collector_path)?,"fleet":r(fleet_path)?},
        "native_release":r(release_path)?});
    source_proof(&config)?;
    save(
        "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-strict-runtime-bindings-dec11-v1.json",
        &config,
    )
}
fn main() -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "root operator only");
    unsafe { libc::umask(0o077) };
    let a = std::env::args().skip(1).collect::<Vec<_>>();
    let v = match a.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["bind-controls", accepted, native, collector, fleet, release] => {
            bind_controls(accepted, native, collector, fleet, release)?
        }
        ["prepare", path, sha] => prepare(path, sha)?,
        ["seal"] => seal()?,
        ["sandbox"] => sandbox()?,
        ["sandbox-child", phase, sha, mnt, net] => sandbox_child(phase, sha, mnt, net)?,
        ["launch"] => launch()?,
        _ => bail!("usage: prepare BINDINGS SHA | seal | sandbox | launch"),
    };
    println!("{}", serde_json::to_string(&v)?);
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn typed_empty_arrays_reject_scalars_or_nonempty() {
        for k in ["ExecStartPre", "ExecStartPost", "ExecCondition"] {
            empty_array(k, "a(sasbttttuii) 0").unwrap();
            assert!(empty_array(k, "a(sasbttttuii) 1").is_err());
        }
        empty_array("EnvironmentFiles", "a(sb) 0").unwrap();
        assert!(empty_array("MemoryMax", "t 0").is_err());
        assert!(empty_array("EnvironmentFiles", "").is_err());
    }
    #[test]
    fn dependencies_are_sets_without_dropping_members() {
        assert_eq!(sets("b a a"), sets("a b"));
        assert_ne!(sets("a b c"), sets("a b"));
    }
    #[test]
    fn actual_plan_pins_strict_only_scope_and_full_reservation() {
        let p = make_plan();
        plan_policy(&p).unwrap();
        assert_eq!(p["memory_bytes"], 6u64 << 30);
        assert_eq!(p["collection_memory_bytes"], 1u64 << 30);
        assert_eq!(
            p["full_poh"],
            reference(format!("{OLD}/poh-completion.json"), POH)
        );
        assert_eq!(p["source_sha256"], SOURCE_SHA);
        assert_eq!(p["policy_sha256"], POLICY_SHA);
        assert!(!RUN_TEMPLATE.contains("verify-only"));
        assert!(RUN_TEMPLATE.contains("MemoryMax=6G"));
        assert!(RUN_TEMPLATE.contains("CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH"));
    }
    #[test]
    fn fixture_phase_names_cannot_collide_with_production() {
        for p in ["run", "collect"] {
            assert_ne!(fixture_unit(p), UNIT);
            assert_ne!(fixture_unit(p), COLLECT);
        }
    }
    fn unit_fixture(collect: bool) -> (Value, String, String, String, String) {
        let unit = if collect { COLLECT } else { UNIT }.to_owned();
        let plan = "a".repeat(64);
        let admission = "b".repeat(64);
        let fragment = format!("{STAGE}/{unit}");
        let mut p = serde_json::Map::new();
        for key in FIELDS.split(',') {
            p.insert(key.into(), json!(""));
        }
        let argv = format!(
            "{STATE}/recover {} {plan}{}",
            if collect { "collect" } else { "run" },
            if collect {
                String::new()
            } else {
                format!(" {admission}")
            }
        );
        let mut v = Value::Object(p);
        for (k, x) in [
            ("Id", unit.clone()),
            ("LoadState", "loaded".into()),
            ("ActiveState", "inactive".into()),
            ("Transient", "no".into()),
            ("NeedDaemonReload", "no".into()),
            ("FragmentPath", fragment.clone()),
            ("Type", "exec".into()),
            ("User", "root".into()),
            ("Group", "root".into()),
            ("Slice", "system.slice".into()),
            (
                "ExecStart",
                format!(
                    "{{ path={STATE}/recover ; argv[]={argv} ; ignore_errors=no ; start_time=[n/a] ; }}"
                ),
            ),
            (
                "OnSuccess",
                if collect {
                    String::new()
                } else {
                    COLLECT.into()
                },
            ),
            (
                "After",
                format!(
                    "tmp.mount basic.target system.slice -.mount sysinit.target systemd-tmpfiles-setup.service systemd-journald.socket{}",
                    if collect {
                        format!(" {UNIT}")
                    } else {
                        String::new()
                    }
                ),
            ),
            (
                "AllowedCPUs",
                if collect { "45".into() } else { "40-41".into() },
            ),
            (
                "CPUAffinity",
                if collect { "45".into() } else { "40 41".into() },
            ),
            (
                "MemoryMax",
                ((if collect { 1u64 } else { 6u64 }) << 30).to_string(),
            ),
            ("MemorySwapMax", "0".into()),
            (
                "RuntimeMaxUSec",
                if collect {
                    "2min".into()
                } else {
                    "33min".into()
                },
            ),
            ("TimeoutStopUSec", "15s".into()),
            ("KillMode", "control-group".into()),
            ("Restart", "no".into()),
            ("TasksMax", "128".into()),
            ("LimitFSIZE", "8388608".into()),
            ("UMask", "0077".into()),
            ("NoNewPrivileges", "yes".into()),
            ("PrivateNetwork", "yes".into()),
            ("PrivateTmp", "yes".into()),
            ("ProtectSystem", "strict".into()),
            ("ProtectHome", "read-only".into()),
            ("ReadWritePaths", STATE.into()),
            ("ReadOnlyPaths", static_paths(true).join(" ")),
            (
                "CapabilityBoundingSet",
                "cap_dac_override cap_dac_read_search".into(),
            ),
            (
                "AmbientCapabilities",
                "cap_dac_override cap_dac_read_search".into(),
            ),
            (
                "Environment",
                "RUST_MIN_STACK=67108864 MALLOC_ARENA_MAX=2".into(),
            ),
        ] {
            v[k] = json!(x);
        }
        (v, unit, plan, admission, fragment)
    }
    #[test]
    fn exact_production_units_accept_unordered_dependencies() {
        for collect in [false, true] {
            let (p, u, pr, ar, f) = unit_fixture(collect);
            unit_policy(&p, &u, &pr, &ar, &f).unwrap();
        }
    }
    #[test]
    fn production_units_reject_security_actions_source_and_dependency_drift() {
        let (p, u, pr, ar, f) = unit_fixture(false);
        for (k, v) in [
            ("DropInPaths", "/foreign"),
            ("ExecStart", "/bin/true"),
            ("ExecStartPre", "/bin/true"),
            ("ExecCondition", "/bin/true"),
            ("OnSuccess", ""),
            ("OnFailure", "foreign.service"),
            ("AllowedCPUs", "40-42"),
            ("CPUAffinity", "1"),
            ("MemoryMax", "1"),
            ("MemorySwapMax", "1"),
            ("RuntimeMaxUSec", "infinity"),
            ("User", "ubuntu"),
            ("Slice", "other.slice"),
            ("PrivateNetwork", "no"),
            ("NoNewPrivileges", "no"),
            ("ProtectSystem", "no"),
            ("ReadWritePaths", "/"),
            ("ReadOnlyPaths", ""),
            ("AmbientCapabilities", "cap_sys_admin"),
            ("Environment", "TOKEN=secret"),
            ("After", "basic.target"),
            ("EnvironmentFiles", "/tmp/secret"),
            ("RootDirectory", "/foreign"),
        ] {
            let mut bad = p.clone();
            bad[k] = json!(v);
            assert!(unit_policy(&bad, &u, &pr, &ar, &f).is_err(), "{k}");
        }
        assert!(unit_policy(&p, &u, &"c".repeat(64), &ar, &f).is_err());
        assert!(unit_policy(&p, &u, &pr, &"c".repeat(64), &f).is_err());
    }
    fn sandbox_sample(phase: &str) -> (Value, Value, Value, Value) {
        let plan = make_plan();
        let pr = reference(format!("{STATE}/plan.json"), &"a".repeat(64));
        let op = reference(format!("{OP}/operator"), &"b".repeat(64));
        let unit = fixture_unit(phase);
        let mut paths = static_paths(false);
        paths.extend((0..10).map(|i| format!("/synthetic/{i}")));
        let r = json!({"schema":"foundation-strict231-sandbox-proof-v1","phase":phase,"unit":unit,"invocation":"e".repeat(32),"boot_id":"f".repeat(32),"plan":pr,"actor":plan["actor"],"source_sha256":plan["source_sha256"],"policy_sha256":plan["policy_sha256"],"operator":op,"capabilities":6,"effective_uids":["0","0","0","0"],"effective_gids":["0","0","0","0"],"archive_payload_bytes_read":0,"admission_absent":true,"receipt_create_fsync_readback":true,"outside_write_rejected_errno":libc::EROFS,"publication_authorized":false,"owner":{"Id":unit,"MainPID":"123","InvocationID":"e".repeat(32),"AllowedCPUs":if phase=="run"{"40-41"}else{"45"},"MemoryMax":((if phase=="run"{6u64}else{1u64})<<30).to_string(),"MemorySwapMax":"0","PrivateNetwork":"yes","NoNewPrivileges":"yes","ProtectSystem":"strict","ProtectHome":"read-only","ReadWritePaths":STATE},"opened":paths.iter().map(|p|json!({"path":p,"readonly_open":true,"write_rejected_errno":libc::EROFS,"payload_bytes_read":0})).collect::<Vec<_>>()});
        (r, plan, pr, op)
    }
    #[test]
    fn exact_sandbox_receipts_require_both_distinct_phase_contracts() {
        for phase in ["run", "collect"] {
            let (r, p, pr, op) = sandbox_sample(phase);
            sandbox_receipt_policy(&r, phase, &p, &pr, &op).unwrap();
            assert!(
                sandbox_receipt_policy(
                    &r,
                    if phase == "run" { "collect" } else { "run" },
                    &p,
                    &pr,
                    &op
                )
                .is_err()
            );
        }
    }
    #[test]
    fn sandbox_proof_rejects_identity_access_custody_and_envelope_mutations() {
        let (r, p, pr, op) = sandbox_sample("run");
        for (k, v) in [
            ("capabilities", json!(4)),
            ("admission_absent", json!(false)),
            ("receipt_create_fsync_readback", json!(false)),
            ("archive_payload_bytes_read", json!(1)),
            ("invocation", Value::Null),
            ("operator", json!({})),
            ("plan", json!({})),
            ("publication_authorized", json!(true)),
            ("outside_write_rejected_errno", json!(13)),
        ] {
            let mut bad = r.clone();
            bad[k] = v;
            assert!(
                sandbox_receipt_policy(&bad, "run", &p, &pr, &op).is_err(),
                "{k}"
            );
        }
        for (k, v) in [
            ("MemorySwapMax", "1"),
            ("MemoryMax", "1"),
            ("AllowedCPUs", "40-42"),
            ("PrivateNetwork", "no"),
            ("ReadWritePaths", "/"),
        ] {
            let mut bad = r.clone();
            bad["owner"][k] = json!(v);
            assert!(
                sandbox_receipt_policy(&bad, "run", &p, &pr, &op).is_err(),
                "{k}"
            );
        }
        let mut bad = r.clone();
        bad["opened"][0]["write_rejected_errno"] = json!(13);
        assert!(sandbox_receipt_policy(&bad, "run", &p, &pr, &op).is_err());
    }
    #[test]
    #[ignore = "actual retained immutable metadata only; no census, service or payload scan"]
    fn actual_retained_231_bindings_match_qualified_actor() {
        let p = make_plan();
        plan_policy(&p).unwrap();
        failure_policy(&bound(&p["failure"]).unwrap()).unwrap();
        poh_policy(
            &bound(&p["terminal"]).unwrap(),
            &bound(&p["full_poh"]).unwrap(),
        )
        .unwrap();
        let tiny = pinned(format!("{TINY}/accepted-build.json"), TINY_SHA).unwrap();
        assert_eq!(tiny["artifact"]["sha256"], ACTOR_SHA);
        assert_eq!(
            tiny["source_hashes"]["tools/horizon257-source-profile/src/bin/epoch231_strict_recovery.rs"],
            SOURCE_SHA
        );
        assert_eq!(
            tiny["source_hashes"]["tools/horizon257-source-profile/src/strict231_recovery_policy.rs"],
            POLICY_SHA
        );
        assert_eq!(expected_input_paths(&p).unwrap().len(), 14);
    }
}
