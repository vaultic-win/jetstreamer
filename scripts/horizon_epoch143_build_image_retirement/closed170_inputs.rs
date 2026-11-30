//! Retire generation-pinned bootstrap caches for completed epoch 170 checkpoint intervals.
use super::*;
use anyhow::bail;
use std::{ffi::CString, io::Read, os::fd::FromRawFd, path::PathBuf};

const AREA: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/closed170-bootstrap-retirement-20261130-v1";
const STAGE: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py";
const STAGE_SHA: &str = "33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00";
const CASES: &str = include_str!("closed170_inputs.json");
const CURRENT_PRICE: &str = r#"
import json,runpy,sys,pathlib
api=runpy.run_path(sys.argv[1]); parents=api['current'](); (_,directory),(_,writer)=parents
p=api['package'](directory); w=api['ref'](writer); q=runpy.run_path(str(directory/'capacity.py'))['complete_roster'](False,active143_for_retry=True)
f=api['read'](q['fleet']); latest=max(api['R'].glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda x:x.stat().st_mtime_ns)
ready=api['read'](api['read'](w)['ready']); program=pathlib.Path(api['read'](w)['new']['program']); import subprocess
assert f['owner']=='/root' and f['all_active_status_reports_authenticated_readback'] and not q['preparation_only'] and not q['resource_credit_bytes']
assert q['fleet']==api['ref'](latest) and q['package']==p and q['writer']==w and api['current']()==parents
assert json.loads(subprocess.check_output([sys.executable,'-IB',str(program),'--check-entry']))==api['package'](program.parent)==ready['package']
print(json.dumps(q))
"#;

fn text<'a>(j: &'a Value, field: &str) -> Result<&'a str> {
    j[field]
        .as_str()
        .with_context(|| format!("missing {field}"))
}

fn path(j: &Value) -> Result<&Path> {
    Ok(Path::new(text(j, "path")?))
}

fn pinned(raw: &Value) -> Result<Value> {
    let p = path(raw)?;
    let mut f = open(p, false)?;
    let size = f.metadata()?.len();
    ensure!(
        f.metadata()?.is_file() && size <= 16 << 20,
        "oversize metadata {}",
        p.display()
    );
    let mut bytes = Vec::new();
    (&mut f).take(size + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == size
            && format!("{:x}", Sha256::digest(&bytes)) == text(raw, "sha256")?,
        "changed evidence {}",
        p.display()
    );
    Ok(serde_json::from_slice(&bytes)?)
}

fn specs() -> Result<Vec<Value>> {
    Ok(serde_json::from_str(CASES)?)
}

fn identity(m: &Metadata) -> Value {
    json!([
        m.dev(),
        m.ino(),
        m.len(),
        m.blocks() * 512,
        m.uid(),
        m.gid(),
        m.mode() & 0o777,
        i128::from(m.mtime()) * 1_000_000_000 + i128::from(m.mtime_nsec()),
        i128::from(m.ctime()) * 1_000_000_000 + i128::from(m.ctime_nsec())
    ])
}

fn target(s: &Value) -> Result<&Path> {
    Ok(Path::new(text(s, "file")?))
}

fn check_identity(s: &Value, m: &Metadata) -> Result<()> {
    ensure!(
        m.is_file() && m.nlink() == 1 && identity(m) == s["identity"],
        "bootstrap identity changed at {}",
        s["slot"]
    );
    Ok(())
}

fn validate_origin(s: &Value) -> Result<Value> {
    let c = pinned(&s["custody"])?;
    let name = target(s)?;
    let f = &c["file"];
    let o = &c["remote_object"];
    ensure!(
        c["schema"] == "jetstreamer-bound-gcs-snapshot-restore-v1"
            && c["source"] == "generation-pinned-download"
            && c["snapshot_slot"] == s["slot"]
            && c["destination"] == s["file"]
            && f["device"] == s["identity"][0]
            && f["inode"] == s["identity"][1]
            && f["size"] == s["identity"][2]
            && f["mtime_ns"] == s["identity"][7]
            && o["bucket"] == "mainnet-beta-ledger-us-ny5"
            && c["generation"] == o["generation"]
            && o["size"] == f["size"]
            && o["md5_base64"] == f["md5_base64"]
            && o["crc32c_base64"] == f["crc32c_base64"],
        "different original transfer"
    );
    let key = format!(
        "73439777/hourly/{}",
        name.file_name()
            .unwrap()
            .to_str()
            .context("bootstrap name")?
    );
    let uri = format!(
        "gs://{}/{key}#{}",
        text(o, "bucket")?,
        o["generation"].as_u64().context("missing NY5 generation")?
    );
    ensure!(
        o["name"] == key && o["versioned_uri"] == uri && c["versioned_uri"] == uri,
        "changed restore route"
    );
    let g = text(&c, "gcloud_bin")?;
    ensure!(
        g == "/usr/lib/google-cloud-sdk/bin/gcloud"
            && format!("{:x}", Sha256::digest(std::fs::read(g)?)) == text(&c, "gcloud_bin_sha256")?,
        "changed GCloud binary"
    );
    let raw = command(
        "/usr/sbin/runuser",
        &[
            "-u",
            "sol",
            "--",
            "/usr/bin/env",
            "CLOUDSDK_CONFIG=/home/sol/.config/gcloud",
            "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true",
            "CLOUDSDK_CORE_DISABLE_PROMPTS=true",
            g,
            "--account",
            text(&c, "gcloud_account")?,
            "--billing-project",
            text(&c, "billing_project")?,
            "storage",
            "objects",
            "describe",
            &uri,
            "--format=json",
        ],
    )?;
    let now: Value = serde_json::from_str(&raw)?;
    for k in ["name", "bucket"] {
        ensure!(now[k] == o[k], "NY5 {k} differs");
    }
    for k in ["size", "generation"] {
        let n = o[k].as_u64().context("non-numeric original identity")?;
        ensure!(now[k] == n || now[k] == n.to_string(), "NY5 {k} differs");
    }
    ensure!(
        now["md5_hash"] == f["md5_base64"] && now["crc32c_hash"] == f["crc32c_base64"],
        "NY5 digests changed"
    );
    Ok(
        json!({"uri":uri,"size":f["size"],"sha256":f["sha256"],"md5":now["md5_hash"],"crc32c":now["crc32c_hash"]}),
    )
}

fn terminal(s: &Value) -> Result<Value> {
    let d = pinned(&s["drain"])?;
    let end = pinned(&d["custody"])?;
    let compare = pinned(&end["comparison"])?;
    ensure!(
        (d["producer_and_guard_drained"] == true
            || (d["producer_drained"] == true && d["guard_drained"] == true))
            && d["scratch_released"] == true
            && d["publication_authorized"] == false
            && d["resource_credit_bytes"] == 0
            && end["archive_publication_authorized"] == false
            && end["actual_terminal"]["slot"] == s["last"]
            && end["actual_terminal"]["slot_complete"] == true
            && compare["checkpoints"][0]["slot"] == s["slot"]
            && compare["checkpoints"][1] == end["actual_terminal"],
        "unclosed interval {}",
        s["slot"]
    );
    let native = &end["native_producer"];
    let ev = native
        .get("producer_event")
        .or_else(|| native.get("producer"))
        .context("native producer exit")?;
    ensure!(
        ev["_PID"] == "1"
            && ev["INVOCATION_ID"] == s["invocation"]
            && ev["UNIT"] == s["unit"]
            && ev["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
        "unverified producer closure"
    );
    let range = &end["archive"];
    let jet = path(range)?;
    let m = std::fs::symlink_metadata(jet)?;
    ensure!(
        m.is_file()
            && jet.canonicalize()? == jet
            && jet.file_name().and_then(|x| x.to_str()) == Some("epoch-170.diagnostic.jet")
            && json!([
                m.dev(),
                m.ino(),
                m.len(),
                m.mtime(),
                m.mtime_nsec(),
                m.ctime(),
                m.ctime_nsec()
            ]) == range["identity"],
        "changed closed segment"
    );
    pinned(&range["manifest"])?;
    pinned(&native["pid1"])?;
    drained(text(s, "unit")?, "inactive")?;
    Ok(
        json!({"drain":s["drain"],"custody":d["custody"],"comparison":end["comparison"],"producer_exit":native["pid1"],"archive":range,"terminal":end["actual_terminal"]}),
    )
}

fn project() -> Result<Value> {
    verify(Path::new(STAGE), STAGE_SHA)?;
    let q: Value = serde_json::from_str(&command(
        "/usr/bin/python3",
        &["-IB", "-c", CURRENT_PRICE, STAGE],
    )?)?;
    let mut peers = serde_json::Map::new();
    for (name, row) in q.as_object().context("whole native roster")? {
        if !name.ends_with("_accounting") {
            continue;
        }
        let mut fields = serde_json::Map::new();
        for k in [
            "phase",
            "charged",
            "writer_enrolled",
            "scope",
            "enrollment",
            "observed_floor",
            "producer_memory",
            "guard_memory",
            "maximum_output",
            "home_growth",
            "additional_ram",
            "additional_cpu",
            "memory_max",
            "control",
            "producer_booking_reused",
        ] {
            if let Some(value) = row.get(k) {
                fields.insert(k.into(), value.clone());
            }
        }
        for k in ["actor", "owner"] {
            if let Some(v) = row.get(k) {
                fields.insert(
                    k.into(),
                    json!([
                        v["phase"],
                        v["invocation"],
                        v["invocation_id"],
                        v["actor"],
                        v["guard_plan"],
                        v["interface"],
                        v["release"]
                    ]),
                );
            }
        }
        peers.insert(name.clone(), Value::Object(fields));
    }
    Ok(
        json!({"fleet":q["fleet"],"price":q["package"],"writer":q["writer"],"credit":q["resource_credit_bytes"],"peers":peers,"guards":q["observed_sibling_guard_floors"],"actors":q["base_169"]["native"]["observed_actors"].as_array().context("native roster actors")?.iter().map(|v|json!([v["epoch"],v["unit"],v["invocation_id"]])).collect::<Vec<_>>()}),
    )
}

fn mount(args: &[&str]) -> Result<()> {
    command("/usr/bin/mount", args)?;
    Ok(())
}
fn mask(selected: &[Value]) -> Result<()> {
    ensure!(
        std::fs::read_link("/proc/self/ns/mnt")? != std::fs::read_link("/proc/1/ns/mnt")?,
        "a private mount namespace is required"
    );
    mount(&[
        "-t",
        "tmpfs",
        "-o",
        "size=8M,noswap,nodev,nosuid,mode=0700",
        "tmpfs",
        "/tmp",
    ])?;
    for s in selected {
        let p = target(s)?;
        if !p.try_exists()? {
            continue;
        }
        let dir = p.parent().context("bootstrap directory")?;
        let m = dir.metadata()?;
        let scratch = PathBuf::from(format!("/tmp/{}", s["slot"]));
        std::fs::create_dir(&scratch)?;
        mount(&["--bind", dir.to_str().unwrap(), scratch.to_str().unwrap()])?;
        mount(&[
            "-t",
            "tmpfs",
            "-o",
            &format!(
                "size=256K,noswap,nodev,nosuid,mode={:o},uid={},gid={}",
                m.mode() & 0o777,
                m.uid(),
                m.gid()
            ),
            "tmpfs",
            dir.to_str().unwrap(),
        ])?;
        for e in scratch.read_dir()? {
            let e = e?;
            let target = dir.join(e.file_name());
            if target == p {
                continue;
            }
            let t = e.file_type()?;
            if t.is_symlink() {
                std::os::unix::fs::symlink(std::fs::read_link(e.path())?, target)?;
                continue;
            }
            if t.is_dir() {
                std::fs::create_dir(&target)?;
            } else {
                ensure!(t.is_file(), "non-file sibling");
                File::create_new(&target)?;
            }
            mount(&[
                "--bind",
                e.path().to_str().unwrap(),
                target.to_str().unwrap(),
            ])?;
        }
        ensure!(!p.try_exists()?, "bootstrap remained in private view");
    }
    Ok(())
}

fn stored_pin(state: &Path, name: &str) -> Result<Value> {
    let p = state.join(name);
    let bytes = std::fs::read(&p)?;
    let sha = format!("{:x}", Sha256::digest(&bytes));
    verify(&p, &sha)?;
    Ok(json!({"path":p,"sha256":sha}))
}

fn persist(state: &Path, name: &str, doc: &Value) -> Result<Value> {
    let p = state.join(name);
    if p.try_exists()? {
        let pin = stored_pin(state, name)?;
        ensure!(pinned(&pin)? == *doc, "different existing receipt {name}");
        return Ok(pin);
    }
    let mut temp = tempfile::NamedTempFile::new_in(state)?;
    serde_json::to_writer_pretty(&mut temp, doc)?;
    temp.write_all(b"\n")?;
    use std::os::unix::fs::PermissionsExt;
    temp.as_file()
        .set_permissions(std::fs::Permissions::from_mode(0o400))?;
    temp.as_file().sync_all()?;
    temp.persist_noclobber(&p)?;
    File::open(state)?.sync_all()?;
    stored_pin(state, name)
}

fn detach(s: &Value, state: &Path, check: &Value, proof: &Value) -> Result<Value> {
    let path = target(s)?;
    let dir = path.parent().context("bootstrap parent")?;
    let parent = open(dir, false)?;
    let d = parent.metadata()?;
    ensure!(
        d.is_dir() && json!([d.dev(), d.ino(), d.uid(), d.gid(), d.mode() & 0o777]) == s["parent"],
        "bootstrap directory changed"
    );
    let tag = format!("slot-{}", s["slot"]);
    let intent_name = tag.clone() + "-intent.json";
    let done_name = tag + "-complete.json";
    let original = pinned(check)?;
    ensure!(original["scope"] == *s, "different original scope");
    if !path.try_exists()? {
        let intent = stored_pin(state, &intent_name)?;
        ensure!(
            pinned(&intent)?["check"] == *check,
            "missing matching unlink intent for absent input"
        );
        let result = json!({"check":check,"intent":intent,"path":path,"retired_allocation":s["identity"][3],"resource_credit_bytes":0});
        return persist(state, &done_name, &result);
    }
    ensure!(
        !state.join(&done_name).try_exists()?,
        "a retired bootstrap was restored"
    );
    let closure = inspect(s)?;
    ensure!(
        closure["terminal"] == original["terminal"] && closure["restore"] == original["restore"],
        "changed closure"
    );
    let basename = CString::new(path.file_name().unwrap().as_encoded_bytes())?;
    let fd = unsafe {
        libc::openat(
            parent.as_raw_fd(),
            basename.as_ptr(),
            libc::O_RDWR | libc::O_NOFOLLOW | libc::O_CLOEXEC,
        )
    };
    ensure!(
        fd >= 0,
        "open bootstrap: {}",
        std::io::Error::last_os_error()
    );
    let file = unsafe { File::from_raw_fd(fd) };
    check_identity(s, &file.metadata()?)?;
    ensure!(
        unsafe { libc::fcntl(fd, libc::F_SETLEASE, libc::F_WRLCK) } == 0,
        "bootstrap still open or mapped"
    );
    let intent = if state.join(&intent_name).try_exists()? {
        let old = stored_pin(state, &intent_name)?;
        ensure!(
            pinned(&old)?["check"] == *check,
            "different previous intent"
        );
        old
    } else {
        persist(
            state,
            &intent_name,
            &json!({"check":check,"recheck":closure,"masked_roster":proof}),
        )?
    };
    check_identity(s, &path.symlink_metadata()?)?;
    ensure!(
        unsafe { libc::fcntl(fd, libc::F_GETLEASE) } == libc::F_WRLCK,
        "bootstrap lease changed"
    );
    ensure!(
        unsafe { libc::unlinkat(parent.as_raw_fd(), basename.as_ptr(), 0) } == 0,
        "unlink bootstrap: {}",
        std::io::Error::last_os_error()
    );
    parent.sync_all()?;
    ensure!(
        file.metadata()?.nlink() == 0 && !path.try_exists()?,
        "bootstrap still linked"
    );
    drop(file);
    persist(
        state,
        &done_name,
        &json!({"check":check,"intent":intent,"path":path,"retired_allocation":s["identity"][3],"resource_credit_bytes":0}),
    )
}

fn inspect(s: &Value) -> Result<Value> {
    let path = target(s)?;
    check_identity(s, &path.symlink_metadata()?)?;
    let restore = validate_origin(s)?;
    let closed = terminal(s)?;
    let scan = process_references::scan(Path::new("/proc"), path)?;
    ensure!(
        scan.inspected_processes > 0 && scan.references.is_empty(),
        "live references to {}: {:?}",
        s["slot"],
        scan.references
    );
    let staged = dev_cache_check::sol_staged_path_references(path)?;
    ensure!(
        staged["references"].as_array().is_some_and(Vec::is_empty),
        "staged snapshot reference: {staged}"
    );
    let service = runtime_staging_allowed(path, &[])?;
    let ns = no_private_bind(path)?;
    no_loop_alias(&[path])?;
    Ok(
        json!({"scope":s,"terminal":closed,"restore":restore,"processes":scan,"staged":staged,"runtime_staging":service,"namespaces":ns}),
    )
}

pub(super) fn run(action: &str) -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "root required");
    let all = specs()?;
    let state = Path::new(AREA);
    let executable = std::env::current_exe()?;
    if action == "--test-170-input-evidence" {
        for s in &all {
            let t = target(s)?;
            check_identity(s, &t.symlink_metadata()?)?;
            terminal(s)?;
            validate_origin(s)?;
        }
        println!(
            "checked {} exact closures and source generations",
            all.len()
        );
        return Ok(());
    }
    ensure!(
        executable == state.join("tools-v1/retire"),
        "use sealed 170 input operator"
    );
    let package: Value = serde_json::from_reader(open(
        &executable.with_file_name("deployment-seal-receipt.json"),
        false,
    )?)?;
    let member = package["members"]
        .as_array()
        .context("deployment members")?
        .iter()
        .find(|v| v["name"] == "retire")
        .context("absent executable binding")?;
    verify(&executable, text(member, "sha256")?)?;
    if action == "--masked-170-inputs" {
        mask(&all)?;
        println!("{}", project()?);
        return Ok(());
    }
    let _operation = lock(
        Path::new("/run/horizon-epoch171-to136-g1.operation.lock"),
        26,
        3453440,
        0,
    )?;
    let _mutation = lock(
        &Path::new(HOME).join("r2-receipts/local-mutation.lock"),
        64512,
        101135013,
        1001,
    )?;
    let regular = project()?;
    let shadow: Value = serde_json::from_str(&command(
        "/usr/bin/unshare",
        &[
            "--mount",
            "--propagation",
            "private",
            "--",
            executable.to_str().unwrap(),
            "--masked-170-inputs",
        ],
    )?)?;
    ensure!(
        regular == shadow,
        "withholding the old bootstrap(s) changed current producer, guard, price or writer bindings"
    );
    let stamp = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_nanos();
    let proof = persist(state, &format!("masked-{stamp}.json"), &regular)?;
    let mut receipts = Vec::new();
    for s in all {
        let check_name = format!("slot-{}-check.json", s["slot"]);
        let pin = if state.join(&check_name).try_exists()? {
            let p = stored_pin(state, &check_name)?;
            ensure!(pinned(&p)?["scope"] == s, "changed scope");
            p
        } else {
            let mut record = inspect(&s)?;
            record["masked_roster"] = proof.clone();
            persist(state, &check_name, &record)?
        };
        receipts.push(if action == "--apply-170-inputs" {
            detach(&s, state, &pin, &proof)?
        } else if action == "--check-170-inputs" {
            pin
        } else {
            bail!("unknown input action")
        });
    }
    println!("{}", serde_json::to_string_pretty(&receipts)?);
    Ok(())
}
