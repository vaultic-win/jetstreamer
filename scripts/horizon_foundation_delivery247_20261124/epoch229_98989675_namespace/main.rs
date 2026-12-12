//! Private worker-denial fixture only. The host controller owns the fit, namespace, and PID 1 drain.
mod host;
mod preparation;
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    env,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::{
        fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
        process::ExitStatusExt,
    },
    path::{Path, PathBuf},
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

const KIT: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-namespace-dec12-v1";
const REC: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-fixture-receipts-dec12-v1";
const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1";
const UNIT: &str = "horizon-qualify-229-98994104-bank98989675-namespace-dec12-v1.service";
const GUARD: &str = "horizon-qualify-229-98994104-bank98989675-namespace-dec12-v1-guard.service";
const KINDS: [&str; 6] = [
    "historical_worker",
    "bootstrap",
    "checkpoint_names",
    "genesis",
    "compact_slot_to_cid",
    "compact_cid_to_offset",
];
const MIB: u64 = 1 << 20;
const GIB: u64 = 1 << 30;

fn field<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v[k].as_str().with_context(|| format!("invalid string {k}"))
}
fn number(v: &Value, k: &str) -> Result<u64> {
    v[k].as_u64()
        .with_context(|| format!("invalid unsigned integer {k}"))
}
fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn hexadecimal(s: &str, n: usize) -> bool {
    s.len() == n
        && s.bytes()
            .all(|c| c.is_ascii_digit() || matches!(c, b'a'..=b'f'))
}
fn sha(data: &[u8]) -> String {
    format!("{:x}", Sha256::digest(data))
}
fn hash_file(p: &Path) -> Result<String> {
    let mut h = Sha256::new();
    std::io::copy(&mut File::open(p)?, &mut h)?;
    Ok(format!("{:x}", h.finalize()))
}
fn rec(name: &str) -> PathBuf {
    Path::new(REC).join(name)
}
fn obs(name: &str) -> PathBuf {
    rec("observations").join(name)
}
fn stamp(p: &Path) -> Result<(u64, u64)> {
    let m = fs::symlink_metadata(p)?;
    Ok((m.dev(), m.ino()))
}
fn read_small(path: &Path, uid: u32, mode: Option<u32>) -> Result<Vec<u8>> {
    let meta = fs::symlink_metadata(path)?;
    ensure!(
        path.canonicalize()? == path
            && meta.is_file()
            && meta.uid() == uid
            && meta.nlink() == 1
            && meta.len() <= MIB,
        "receipt identity {}",
        path.display()
    );
    if let Some(m) = mode {
        ensure!(
            meta.mode() & 0o777 == m,
            "unsafe receipt mode {}",
            path.display()
        );
    } else {
        ensure!(
            meta.mode() & 0o222 == 0,
            "unsealed receipt {}",
            path.display()
        );
    }
    let mut data = Vec::new();
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let before = f.metadata()?;
    Read::by_ref(&mut f).take(MIB + 1).read_to_end(&mut data)?;
    let after = f.metadata()?;
    ensure!(
        before.dev() == meta.dev()
            && before.ino() == meta.ino()
            && after.ctime() == before.ctime()
            && after.ctime_nsec() == before.ctime_nsec()
            && data.len() as u64 == meta.len()
            && stamp(path)? == (meta.dev(), meta.ino()),
        "receipt changed"
    );
    Ok(data)
}
fn sealed(path: &Path, expected: Option<&str>) -> Result<Value> {
    let b = read_small(path, 0, None)?;
    if let Some(h) = expected {
        ensure!(
            hexadecimal(h, 64) && sha(&b) == h,
            "digest {}",
            path.display()
        );
    }
    Ok(serde_json::from_slice(&b)?)
}
fn atomic(path: &Path, bytes: &[u8], replace: bool, group: bool) -> Result<()> {
    let parent = path.parent().context("parent")?;
    let tmp = parent.join(format!(
        ".pending-{}-{}",
        std::process::id(),
        path.file_name().context("leaf")?.to_string_lossy()
    ));
    let mut out = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .open(&tmp)?;
    let done = (|| -> Result<()> {
        out.write_all(bytes)?;
        if group {
            std::os::unix::fs::chown(&tmp, Some(0), Some(1000))?;
        }
        out.set_permissions(fs::Permissions::from_mode(if group {
            0o440
        } else {
            0o400
        }))?;
        out.sync_all()?;
        if replace {
            fs::rename(&tmp, path)?;
        } else {
            use std::{ffi::CString, os::unix::ffi::OsStrExt};
            let from = CString::new(tmp.as_os_str().as_bytes())?;
            let to = CString::new(path.as_os_str().as_bytes())?;
            let rc = unsafe {
                libc::renameat2(
                    libc::AT_FDCWD,
                    from.as_ptr(),
                    libc::AT_FDCWD,
                    to.as_ptr(),
                    libc::RENAME_NOREPLACE,
                )
            };
            if rc != 0 {
                return Err(std::io::Error::last_os_error().into());
            }
        }
        File::open(parent)?.sync_all()?;
        Ok(())
    })();
    if tmp.exists() {
        let _ = fs::remove_file(tmp);
    }
    done
}
fn put(path: &Path, value: &Value, replace: bool, group: bool) -> Result<()> {
    let mut bytes = serde_json::to_vec_pretty(value)?;
    bytes.push(b'\n');
    atomic(path, &bytes, replace, group)
}
fn capture(command: &mut Command) -> Result<String> {
    let out = command.output()?;
    ensure!(
        out.status.success(),
        "{}: {}",
        out.status,
        String::from_utf8_lossy(&out.stderr)
    );
    Ok(String::from_utf8(out.stdout)?.trim().to_owned())
}
fn cgroup(unit: &str, cpu: u32, ram: u64, uid: u32) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == uid && unsafe { libc::getuid() } == uid,
        "wrong UID"
    );
    let expected = format!("/system.slice/{unit}");
    ensure!(
        fs::read_to_string("/proc/self/cgroup")?.trim() == format!("0::{expected}"),
        "wrong systemd unit"
    );
    let group = Path::new("/sys/fs/cgroup").join(&expected[1..]);
    ensure!(
        fs::read_to_string(group.join("memory.max"))?.trim() == ram.to_string()
            && fs::read_to_string(group.join("memory.swap.max"))?.trim() == "0",
        "cgroup memory"
    );
    let status = fs::read_to_string("/proc/self/status")?;
    ensure!(
        status
            .lines()
            .find_map(|l| l.strip_prefix("Cpus_allowed_list:"))
            .map(str::trim)
            == Some(cpu.to_string().as_str()),
        "CPU affinity"
    );
    Ok(())
}
fn mount(p: &Path) -> Result<(PathBuf, String, BTreeSet<String>)> {
    let line = capture(
        Command::new("/usr/bin/findmnt")
            .args([
                "--kernel",
                "--first-only",
                "-n",
                "-o",
                "TARGET,FSTYPE,OPTIONS",
                "-T",
            ])
            .arg(p),
    )?;
    let cols: Vec<_> = line.split_ascii_whitespace().collect();
    ensure!(cols.len() == 3, "ambiguous mount");
    Ok((
        PathBuf::from(cols[0]),
        cols[1].into(),
        cols[2].split(',').map(str::to_owned).collect(),
    ))
}
fn healthy(
    p: &Value,
    ready: &Value,
    wrapper: &Value,
    gp: &Value,
    g: &Value,
    stamp: u64,
) -> Result<()> {
    ensure!(
        wrapper["ready"] == *ready
            && gp["unit"] == UNIT
            && gp["schema"] == "jetstreamer-horizon-standalone-guard-plan-v1"
            && gp["invocation_id"] == ready["invocation"]
            && gp["worker_root"] == p["backing_directory"]
            && gp["maximum_root_physical_bytes"] == p["guard_image_directory_cap_bytes"]
            && gp["maximum_worker_vmas"] == 3500000
            && gp["receipt_directory"].as_str() == rec("guard").to_str()
            && gp["filesystem"] == "/home/ubuntu"
            && number(gp, "minimum_free_bytes")? > 0,
        "guard plan and release"
    );
    ensure!(
        g["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
            && g["plan_sha256"] == wrapper["guard_plan_sha256"]
            && g["guard_sha256"] == p["guard"]["sha256"]
            && g["guard_invocation_id"] == wrapper["guard_invocation_id"]
            && hexadecimal(field(g, "guard_invocation_id")?, 32)
            && g["producer_invocation_id"] == ready["invocation"]
            && g["producer"]["invocation_id"] == ready["invocation"]
            && g["producer"]["pid"] == ready["pid"]
            && g["producer"]["cgroup"] == format!("/system.slice/{UNIT}")
            && g["producer"]["active"] == "active"
            && g["producer_stop_enabled"] == true
            && g["workers"] == json!([])
            && g["minimum_free_bytes"] == gp["minimum_free_bytes"]
            && number(g, "available_bytes")? >= number(gp, "minimum_free_bytes")?
            && g["maximum_root_physical_bytes"] == gp["maximum_root_physical_bytes"]
            && g["root_physical_observation"]["maximum_physical_bytes"]
                == gp["maximum_root_physical_bytes"]
            && g["root_physical_observation"]["exceeds_budget"] == false
            && number(
                &g["root_physical_observation"],
                "conservative_physical_bytes"
            )? > 0
            && [
                "trip_reason",
                "worker_observation_error",
                "root_physical_observation_error",
                "target_handoff_error",
                "canary_target_error"
            ]
            .iter()
            .all(|k| g.get(*k) == Some(&Value::Null))
            && stamp
                .checked_sub(number(g, "recorded_unix_seconds")?)
                .is_some_and(|age| age <= 30),
        "guard sample failed or stale"
    );
    Ok(())
}
fn from_mirror(p: &Value, ready: &Value, name: &str, gp: &Value, guard_sha: &str) -> Result<()> {
    let w = sealed(&rec(name), None)?;
    ensure!(w["guard_plan_sha256"] == guard_sha, "guard plan changed");
    let iid = field(&w, "guard_invocation_id")?;
    ensure!(hexadecimal(iid, 32), "invalid guard iid");
    let leaf = format!("sample-{iid}.json");
    ensure!(w["guard_sample"] == leaf, "invalid guard sample leaf");
    let sample = sealed(
        &rec("mirrors").join(leaf),
        Some(field(&w, "guard_sample_sha256")?),
    )?;
    let mirror_meta = rec("mirrors")
        .join(field(&w, "guard_sample")?)
        .symlink_metadata()?;
    ensure!(
        mirror_meta.gid() == 1000 && mirror_meta.mode() & 0o7777 == 0o440,
        "wrong readable guard mirror custody"
    );
    healthy(p, ready, &w, gp, &sample, now()?)
}
fn guard(p: &Value, scope: &str) -> Result<()> {
    cgroup(GUARD, 1, GIB, 0)?;
    let iid = env::var("INVOCATION_ID")?;
    ensure!(hexadecimal(&iid, 32), "guard iid");
    let gp = rec("guard-plan.json");
    let plan = sealed(&gp, None)?;
    let h = hash_file(&gp)?;
    let ready = sealed(&rec("validated-ready.json"), None)?;
    ensure!(
        ready["scope_sha256"] == scope
            && plan["invocation_id"] == ready["invocation"]
            && plan["unit"] == UNIT
            && plan["worker_root"] == p["backing_directory"]
            && plan["maximum_root_physical_bytes"] == p["guard_image_directory_cap_bytes"]
            && plan["receipt_directory"].as_str() == rec("guard").to_str(),
        "guard subject"
    );
    let exe = Path::new(field(&p["guard"], "path")?);
    let pin = field(&p["guard"], "sha256")?;
    ensure!(hash_file(exe)? == pin, "native guard changed");
    let start = now()?;
    let status = Command::new(exe)
        .arg(&gp)
        .args(["--plan-sha256", &h, "--self-sha256", pin])
        .stdout(Stdio::null())
        .status()?;
    ensure!(status.success(), "native guard status {status}");
    let name = format!("sample-{iid}.json");
    let bytes = read_small(&rec("guard").join(&name), 0, Some(0o600))?;
    let sample: Value = serde_json::from_slice(&bytes)?;
    let view = json!({"ready":ready,"guard_invocation_id":iid,"guard_plan_sha256":h,"guard_sample":name,"guard_sample_sha256":sha(&bytes)});
    ensure!(
        number(&sample, "recorded_unix_seconds")? >= start.saturating_sub(1),
        "stale native sample"
    );
    healthy(p, &ready, &view, &plan, &sample, now()?)?;
    atomic(&rec("mirrors").join(name), &bytes, false, true)?;
    put(&rec("heartbeat.json"), &view, true, true)?;
    if !rec("release.json").try_exists()? {
        put(&rec("release.json"), &view, false, true)?;
    }
    Ok(())
}
fn input_stamp(row: &Value) -> Result<Value> {
    let dest = Path::new(field(row, "destination")?);
    let m = fs::symlink_metadata(dest)?;
    let stamp = json!({"device":m.dev(),"inode":m.ino(),"uid":m.uid(),"gid":m.gid(),"size":m.size(),"mode":m.mode()&0o7777,
       "mtime_ns":i128::from(m.mtime())*1_000_000_000+i128::from(m.mtime_nsec()),"ctime_ns":i128::from(m.ctime())*1_000_000_000+i128::from(m.ctime_nsec())});
    ensure!(
        dest.canonicalize()? == dest
            && m.is_file()
            && m.mode() & 0o222 == 0
            && stamp
                .as_object()
                .unwrap()
                .iter()
                .all(|(key, x)| row[key] == *x),
        "binding {}",
        dest.display()
    );
    let (target, _, opts) = mount(dest)?;
    ensure!(
        target == dest && opts.contains("ro") && opts.contains("noexec") && !opts.contains("rw"),
        "binding mount {}",
        dest.display()
    );
    ensure!(
        File::open(dest)?.metadata()?.ino() == m.ino(),
        "binding replaced"
    );
    Ok(stamp)
}
fn empty(p: &Path) -> Result<bool> {
    Ok(fs::read_dir(p)?.next().transpose()?.is_none())
}
fn denial(log: &str, trace: &str, root: &Path) -> Result<String> {
    let errors: Vec<_> = log.lines().filter(|l| l.starts_with("error:")).collect();
    ensure!(
        errors.len() == 1 && log.trim_end().lines().last() == Some(errors[0]),
        "terminal error"
    );
    let path = errors[0]
        .strip_prefix("error: historical worker startup failed: failed to spawn historical worker ")
        .and_then(|s| s.strip_suffix(": Permission denied (os error 13)"))
        .context("error was not EACCES")?;
    let name = Path::new(path)
        .strip_prefix(root)?
        .to_str()
        .context("invalid bound path")?
        .strip_prefix("jetstreamer-historical-parent-")
        .and_then(|s| s.strip_suffix("/bound-worker/historical-worker"))
        .context("wrong bound worker")?;
    ensure!(
        !name.is_empty()
            && name
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'-' | b'_')),
        "scratch name"
    );
    let execs: Vec<_> = trace
        .lines()
        .filter(|s| s.contains("execve(\"") && s.contains("/bound-worker/historical-worker\""))
        .collect();
    ensure!(
        execs.len() == 1
            && execs[0].contains(&format!("execve(\"{path}\","))
            && execs[0].ends_with("= -1 EACCES (Permission denied)"),
        "wrong kernel exec result"
    );
    Ok(path.to_owned())
}
fn child_cmd(exe: &str, p: &Value) -> Result<Command> {
    let mut command = Command::new(exe);
    command.env_clear();
    for (k, v) in p["environment"].as_object().context("environment")? {
        command.env(k, v.as_str().context("environment value")?);
    }
    Ok(command)
}
fn readonly_dir(path: &Path, uid: u32, mode: u32) -> Result<()> {
    let md = path.symlink_metadata()?;
    ensure!(
        path.canonicalize()? == path && md.is_dir() && md.uid() == uid && md.mode() & 0o777 == mode,
        "directory {}",
        path.display()
    );
    Ok(())
}
// if_nameindex queries the caller's network namespace through the kernel.
// /sys/class/net can belong to the host mount namespace even with PrivateNetwork=yes.
fn validate_interfaces(interfaces: &[(u32, String)]) -> Result<()> {
    ensure!(
        interfaces.len() == 1 && interfaces[0].0 != 0 && interfaces[0].1 == "lo",
        "unexpected network interfaces: {interfaces:?}"
    );
    Ok(())
}
fn loopback_network() -> Result<u64> {
    use std::ffi::CStr;
    let namespace = fs::metadata("/proc/self/ns/net")?.ino();
    let list = unsafe { libc::if_nameindex() };
    ensure!(
        !list.is_null(),
        "interface enumeration: {}",
        std::io::Error::last_os_error()
    );
    struct Interfaces(*mut libc::if_nameindex);
    impl Drop for Interfaces {
        fn drop(&mut self) {
            unsafe { libc::if_freenameindex(self.0) };
        }
    }
    let list = Interfaces(list);
    let mut interfaces = Vec::new();
    let mut cursor = list.0;
    loop {
        let item = unsafe { &*cursor };
        if item.if_index == 0 && item.if_name.is_null() {
            break;
        }
        ensure!(
            item.if_index != 0 && !item.if_name.is_null(),
            "invalid interface entry"
        );
        let name = unsafe { CStr::from_ptr(item.if_name) }.to_str()?.to_owned();
        interfaces.push((item.if_index, name));
        cursor = unsafe { cursor.add(1) };
    }
    validate_interfaces(&interfaces)?;
    ensure!(
        fs::metadata("/proc/self/ns/net")?.ino() == namespace,
        "network namespace changed"
    );
    Ok(namespace)
}
fn check_ns(p: &Value) -> Result<Value> {
    use std::ffi::CString;
    use std::os::unix::ffi::OsStrExt;
    cgroup(UNIT, 0, 4 * GIB, 1000)?;
    ensure!(
        unsafe { libc::getgid() } == 1000 && unsafe { libc::getegid() } == 1000,
        "fixture group"
    );
    let status = fs::read_to_string("/proc/self/status")?;
    for field in ["CapInh:", "CapPrm:", "CapEff:", "CapBnd:", "CapAmb:"] {
        ensure!(
            status
                .lines()
                .find_map(|line| line.strip_prefix(field))
                .map(str::trim)
                == Some("0000000000000000"),
            "unexpected capability"
        );
    }
    ensure!(
        status
            .lines()
            .find_map(|line| line.strip_prefix("NoNewPrivs:"))
            .map(str::trim)
            == Some("1"),
        "NoNewPrivileges"
    );

    loopback_network()?;
    let mut limit = std::mem::MaybeUninit::<libc::rlimit>::uninit();
    ensure!(
        unsafe { libc::getrlimit(libc::RLIMIT_FSIZE, limit.as_mut_ptr()) } == 0,
        "file limit"
    );
    let limit = unsafe { limit.assume_init() };
    ensure!(
        limit.rlim_cur == 11 * GIB && limit.rlim_max == 11 * GIB,
        "file ceiling"
    );
    let root = Path::new(ROOT);
    readonly_dir(root, 1000, 0o700)?;
    let mount_info = mount(root)?;
    ensure!(
        mount_info.0 == root
            && mount_info.1 == "ext4"
            && ["rw", "noexec", "nosuid", "nodev"]
                .iter()
                .all(|opt| mount_info.2.contains(*opt))
            && root.metadata()?.dev() != root.parent().unwrap().metadata()?.dev(),
        "fixture must be on private noexec ext4"
    );
    let rp = CString::new(root.as_os_str().as_bytes())?;
    let mut stats = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    ensure!(
        unsafe { libc::statvfs(rp.as_ptr(), stats.as_mut_ptr()) } == 0,
        "fixture capacity"
    );
    let stats = unsafe { stats.assume_init() };
    ensure!(
        stats.f_bavail * stats.f_frsize > number(p, "bootstrap_copy_bytes")?
            && stats.f_blocks * stats.f_frsize <= 12 * GIB,
        "private ext4 capacity"
    );
    for sub in ["scratch", "state", "output"] {
        let dir = root.join(sub);
        readonly_dir(&dir, 1000, 0o700)?;
        ensure!(
            mount(&dir)? == mount_info && empty(&dir)?,
            "fixture dir {sub}"
        );
    }
    let mut bindings = serde_json::Map::new();
    let rows = p["bindings"].as_array().context("bindings")?;
    ensure!(rows.len() == 6, "six bindings");
    for row in rows {
        let k = field(row, "kind")?;
        ensure!(
            KINDS.contains(&k) && !bindings.contains_key(k),
            "invalid input kind"
        );
        bindings.insert(k.into(), input_stamp(row)?);
    }
    let names = rows
        .iter()
        .find(|x| x["kind"] == "checkpoint_names")
        .unwrap();
    let worker = root.join("ledger/historical-worker");
    ensure!(
        hash_file(&root.join("epoch-hashes.txt"))? == field(names, "sha256")?
            && hash_file(&worker)? == field(p, "worker_sha256")?
            && hash_file(Path::new(p["argv"][0].as_str().context("node argv")?))?
                == field(p, "parent_sha256")?
            && p["environment"]["JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION"].as_str()
                == worker.to_str(),
        "node, worker or endpoints changed"
    );
    Ok(Value::Object(bindings))
}
fn observe(p: &Value, scope: &str) -> Result<()> {
    use std::os::unix::process::CommandExt;
    let bindings = check_ns(p)?;
    let iid = env::var("INVOCATION_ID")?;
    ensure!(hexadecimal(&iid, 32), "fixture iid");
    let root = Path::new(ROOT);
    let ready = json!({"invocation":iid,"pid":std::process::id(),"scope_sha256":scope,"network_namespace_inode":loopback_network()?,"mount_namespace_inode":fs::metadata("/proc/self/ns/mnt")?.ino(),"work_device":root.metadata()?.dev()});
    put(&obs("ready.json"), &ready, false, false)?;
    let start = Instant::now();
    while !rec("release.json").try_exists()? {
        ensure!(
            start.elapsed() < Duration::from_secs(60),
            "guard release timeout"
        );
        thread::sleep(Duration::from_millis(200));
    }
    let release = sealed(&rec("release.json"), None)?;
    let gsha = field(&release, "guard_plan_sha256")?;
    let gp = sealed(&rec("guard-plan.json"), Some(gsha))?;
    from_mirror(p, &ready, "release.json", &gp, gsha)?;
    let argv = p["argv"]
        .as_array()
        .context("argv")?
        .iter()
        .map(|arg| arg.as_str().context("argv value"))
        .collect::<Result<Vec<_>>>()?;
    let raw = capture(child_cmd(argv[0], p)?.arg(field(p, "capability_arg")?))?;
    let cap: Value = serde_json::from_str(&raw)?;
    let mut expected = p["capability"].clone();
    expected["worker_executable"] = json!(root.join("ledger/historical-worker"));
    ensure!(cap == expected, "incorrect capability");
    let log_out = obs("node.stdout");
    let log_err = obs("node.stderr");
    let trace_file = obs("exec.trace");
    ensure!(!trace_file.try_exists()?, "trace exists");
    let out = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&log_out)?;
    let err = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&log_err)?;
    let mut command = child_cmd("/usr/bin/strace", p)?;
    let mut child = command
        .args(["-f", "-qq", "-e", "trace=execve", "-s", "512", "-o"])
        .arg(&trace_file)
        .arg("--")
        .args(&argv)
        .stdout(out)
        .stderr(err)
        .process_group(0)
        .spawn()?;
    let deadline = Instant::now() + Duration::from_secs(number(p, "timeout_seconds")?);
    let result = (|| -> Result<std::process::ExitStatus> {
        loop {
            from_mirror(p, &ready, "heartbeat.json", &gp, gsha)?;
            for file in [&log_out, &log_err, &trace_file] {
                if let Ok(meta) = file.metadata() {
                    ensure!(meta.len() <= 16 * MIB, "evidence limit");
                }
            }
            if let Some(done) = child.try_wait()? {
                return Ok(done);
            }
            ensure!(Instant::now() < deadline, "fixture timeout");
            thread::sleep(Duration::from_millis(200));
        }
    })();
    let exit = match result {
        Ok(done) => done,
        Err(e) => {
            unsafe {
                libc::kill(-(child.id() as i32), libc::SIGKILL);
            }
            let _ = child.wait();
            return Err(e);
        }
    };
    let o = fs::read_to_string(&log_out)?;
    let e = fs::read_to_string(&log_err)?;
    let log = o + &e;
    put(
        &obs("node.json"),
        &json!({"invocation":iid,"exit":exit.code(),"signal":exit.signal(),"log":log}),
        false,
        false,
    )?;
    ensure!(exit.code() == Some(1), "unexpected parent exit");
    for needle in [
        "bootstrap 98978468, replay 98978469..=98994104",
        "snapshot verification: 3 snapshot hash(es) loaded from ",
        "slot registry selected execution profile solana-v1.6.20 (Candidate) for slots 98978469..98994105",
        "2 post-bootstrap checkpoint(s) in replay range",
    ] {
        ensure!(log.contains(needle), "missing {needle}");
    }
    ensure!(
        log.contains(&format!(
            "snapshot verification: 3 snapshot hash(es) loaded from {ROOT}/epoch-hashes.txt"
        )) && log.contains(&format!(
            "starting isolated solana-v1.6.20 worker {ROOT}/ledger/historical-worker"
        )),
        "wrong binaries or checkpoint"
    );
    let exec_root = root.join("scratch/.historical-runtime");
    let attempted = denial(&log, &fs::read_to_string(&trace_file)?, &exec_root)?;
    ensure!(
        empty(&root.join("output"))? && empty(&exec_root)?,
        "worker or archive residue"
    );
    put(
        &obs("result.json"),
        &json!({"invocation":iid,"plan_sha256":scope,"bindings":bindings,"capability":cap,"denied_path":attempted,"errno":"EACCES","node_log_sha256":hash_file(&obs("node.json"))?, "trace_sha256":hash_file(&trace_file)?,"worker_started":false,"publication_authorized":false,"production_admitted":false}),
        false,
        false,
    )
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    if args
        .first()
        .is_some_and(|x| x == "prepare" || x == "finalize")
    {
        return preparation::dispatch(&args);
    }
    ensure!(
        (args.len() == 2 || (args.len() == 4 && args[0] == "qualify" && hexadecimal(&args[3], 64)))
            && hexadecimal(&args[1], 64),
        "inside|guard|qualify PLAN_SHA256"
    );
    ensure!(
        env::current_exe()? == Path::new(KIT).join("epoch229-namespace"),
        "unexpected deployment path"
    );
    let p = sealed(&Path::new(KIT).join("fixture-plan.json"), Some(&args[1]))?;
    ensure!(
        p["unit"] == UNIT
            && p["guard_unit"] == GUARD
            && p["compiled_root"] == ROOT
            && p["state_root"] == KIT
            && p["receipts"] == REC
            && p["fixture_admitted"] == false
            && p["production_admitted"] == false
            && p["worker_is_permitted_to_execute"] == false
            && p["cpus"] == json!([0])
            && p["guard_cpu"] == 1
            && p["priced_cpus"] == json!([0, 1, 2, 3])
            && p["unavailable_smt_siblings"] == json!([64, 65, 66, 67])
            && p["worker_sha256"] == preparation::WORKER_SHA
            && p["signed_proofs"] == preparation::signed_refs()?
            && p["guard"]["sha256"]
                == "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9",
        "unexpected fixture scope"
    );
    preparation::deployed_signed_proofs()?;
    match args[0].as_str() {
        "inside" => observe(&p, &args[1]),
        "guard" => guard(&p, &args[1]),
        "qualify" => {
            let selection = if args.len() == 4 {
                json!({"path":args[2],"sha256":args[3]})
            } else {
                p["controls_selection"].clone()
            };
            host::qualify(&p, &args[1], &selection)
        }
        _ => bail!("expected inside, guard or qualify"),
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn network_rejects_every_non_loopback_or_invalid_enumeration() {
        validate_interfaces(&[(1, "lo".into())]).unwrap();
        for bad in [
            vec![],
            vec![(0, "lo".into())],
            vec![(1, "eth0".into())],
            vec![(1, "lo".into()), (2, "eth0".into())],
            vec![(1, "lo".into()), (2, "dummy0".into())],
            vec![(1, "lo".into()), (1, "lo".into())],
            vec![(1, "lo\0eth0".into())],
        ] {
            assert!(validate_interfaces(&bad).is_err(), "accepted {bad:?}");
        }
    }
    #[test]
    #[ignore = "requires explicit expected result in a real network namespace"]
    fn kernel_network_namespace_probe() {
        let expected = env::var("EPOCH229_EXPECT_LOOPBACK").unwrap();
        assert!(matches!(expected.as_str(), "yes" | "no"));
        let result = loopback_network();
        println!(
            "netns={:?}, sysfs={:?}, check={result:?}",
            fs::metadata("/proc/self/ns/net").unwrap().ino(),
            fs::read_dir("/sys/class/net")
                .unwrap()
                .map(|e| e.unwrap().file_name())
                .collect::<Vec<_>>()
        );
        assert_eq!(result.is_ok(), expected == "yes");
    }
    #[test]
    fn kernel_denial_requires_the_exact_worker() {
        let root = Path::new("/ns/scratch/.historical-runtime");
        let p = format!(
            "{}/jetstreamer-historical-parent-abc/bound-worker/historical-worker",
            root.display()
        );
        let log = format!(
            "error: historical worker startup failed: failed to spawn historical worker {p}: Permission denied (os error 13)\n"
        );
        let trace = format!("32 execve(\"{p}\", [], []) = -1 EACCES (Permission denied)\n");
        assert_eq!(denial(&log, &trace, root).unwrap(), p);
        for changed in [
            trace.replace("EACCES", "ENOENT"),
            format!("{trace}32 execve(\"{p}\", [], []) = 0\n"),
            trace.replace("parent-abc", "parent-def"),
        ] {
            assert!(denial(&log, &changed, root).is_err());
        }
        assert!(denial("error: File too large", &trace, root).is_err());
    }
    #[test]
    fn guard_requires_actual_healthy_current_backing_and_invocations() {
        let p = json!({"unit":UNIT,"backing_directory":"/image","guard_image_directory_cap_bytes":15,"guard":{"sha256":"b".repeat(64)}});
        let r = json!({"invocation":"a".repeat(32),"pid":199});
        let w = json!({"ready":r,"guard_invocation_id":"d".repeat(32),"guard_plan_sha256":"c".repeat(64)});
        let gp = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":UNIT,"invocation_id":r["invocation"],"worker_root":"/image","maximum_root_physical_bytes":15,"maximum_worker_vmas":3500000,"receipt_directory":rec("guard"),"filesystem":"/home/ubuntu","minimum_free_bytes":10});
        let g = json!({"schema":"jetstreamer-horizon-standalone-guard-sample-v1","plan_sha256":w["guard_plan_sha256"],"guard_sha256":p["guard"]["sha256"],"guard_invocation_id":w["guard_invocation_id"],
       "producer_invocation_id":r["invocation"],"producer":{"invocation_id":r["invocation"],"pid":199,"cgroup":format!("/system.slice/{UNIT}"),"active":"active"},
       "producer_stop_enabled":true,"workers":[],"minimum_free_bytes":10,"available_bytes":12,"maximum_root_physical_bytes":15,
       "root_physical_observation":{"maximum_physical_bytes":15,"exceeds_budget":false,"conservative_physical_bytes":3},
       "trip_reason":null,"worker_observation_error":null,"root_physical_observation_error":null,"target_handoff_error":null,"canary_target_error":null,"recorded_unix_seconds":1000});
        healthy(&p, &r, &w, &gp, &g, 1001).unwrap();
        for (k, v) in [
            ("trip_reason", json!("low-disk")),
            ("producer_invocation_id", json!("f".repeat(32))),
            ("recorded_unix_seconds", json!(900)),
            ("guard_sha256", json!("a".repeat(64))),
            ("available_bytes", json!(2)),
            ("workers", json!([[99, 2]])),
        ] {
            let mut bad = g.clone();
            bad[k] = v;
            assert!(healthy(&p, &r, &w, &gp, &bad, 1001).is_err());
        }
        let mut foreign = gp.clone();
        foreign["worker_root"] = json!("/shadow");
        assert!(healthy(&p, &r, &w, &foreign, &g, 1001).is_err());
    }
}
