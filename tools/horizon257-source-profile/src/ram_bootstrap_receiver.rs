//! Serialized host-side lifecycle for the sealed GCS receiver. Payload, GCloud
//! temporary files and credential database copy-on-write pages stay on RAM.
use super::*;
use std::{
    fs::{File, OpenOptions},
    io::{Read, Write},
    os::{
        fd::AsRawFd,
        unix::fs::{OpenOptionsExt, PermissionsExt},
    },
};

const NATIVE: &str = "/var/lib/jetstreamer/horizon230-266-joint-native-dec10-v2/output/horizon-native262-foundation-roster";
const NATIVE_SHA: &str = "d63d1e5ad66818a91f3fd5609cbc958b7ce72b73b7dc4cfbe7ef8d2aa560a5fd";
const GCLOUD: &str = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud";
const LOCK: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn lock() -> Result<File> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "root receiver authority required"
    );
    let f = File::open(LOCK)?;
    ensure!(
        unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "another controller owns the fleet transition"
    );
    Ok(f)
}
fn dir(p: &Path, mode: u32) -> Result<()> {
    fs::create_dir(p)?;
    fs::set_permissions(p, fs::Permissions::from_mode(mode))?;
    Ok(())
}
fn save(path: &Path, v: &Value) -> Result<()> {
    let tmp = path.with_extension(format!("{}.tmp", std::process::id()));
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(&tmp)?;
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    f.write_all(&b)?;
    f.sync_all()?;
    fs::hard_link(&tmp, path)?;
    fs::remove_file(&tmp)?;
    File::open(path.parent().context("missing parent")?)?.sync_all()?;
    Ok(())
}
fn owner_dir(p: &Path) -> Result<()> {
    dir(p, 0o700)?;
    cmd(
        "/usr/bin/chown",
        &["1000:1000", p.to_str().context("path")?],
    )?;
    Ok(())
}
fn mounted(p: &Path) -> bool {
    Command::new("/usr/bin/mountpoint")
        .args(["-q", "--"])
        .arg(p)
        .status()
        .is_ok_and(|s| s.success())
}
fn mount_tmp(p: &Path, size: u64, name: &str, user: bool) -> Result<()> {
    let opts = format!(
        "size={size},noswap,nodev,nosuid,noexec,{}",
        if user {
            "mode=0700,uid=1000,gid=1000"
        } else {
            "mode=0711,uid=0,gid=0"
        }
    );
    cmd(
        "/usr/bin/mount",
        &[
            "-t",
            "tmpfs",
            "-o",
            &opts,
            name,
            p.to_str().context("mount path")?,
        ],
    )?;
    ensure!(
        cmd(
            "/usr/bin/findmnt",
            &[
                "--mountpoint",
                p.to_str().unwrap(),
                "-b",
                "-n",
                "-o",
                "SIZE"
            ]
        )?
        .parse::<u64>()?
            == size,
        "tmpfs size differs"
    );
    let actual = cmd(
        "/usr/bin/findmnt",
        &[
            "--mountpoint",
            p.to_str().unwrap(),
            "-n",
            "-o",
            "FSTYPE,OPTIONS",
        ],
    )?;
    ensure!(
        actual.starts_with("tmpfs ")
            && ["noswap", "nodev", "nosuid", "noexec"]
                .iter()
                .all(|s| actual.split([',', ' ']).any(|p| p == *s)),
        "tmpfs options differ"
    );
    Ok(())
}
fn check_affinities() -> Result<()> {
    let cpus = mask("30-31,94-95")?;
    let online = mask(fs::read_to_string("/sys/devices/system/cpu/online")?.trim())?;
    for p in fs::read_dir("/proc")?
        .flatten()
        .filter(|p| p.file_name().to_string_lossy().parse::<u32>().is_ok())
    {
        if fs::read(p.path().join("cmdline")).is_ok_and(|v| v.is_empty()) {
            continue;
        }
        let threads = match fs::read_dir(p.path().join("task")) {
            Ok(v) => v,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => continue,
            Err(e) => return Err(e.into()),
        };
        for t in threads.flatten() {
            let s = match fs::read_to_string(t.path().join("status")) {
                Ok(s) => s,
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => continue,
                Err(e) => return Err(e.into()),
            };
            let actual = mask(
                s.lines()
                    .find_map(|l| l.strip_prefix("Cpus_allowed_list:"))
                    .context("process affinity")?
                    .trim(),
            )?;
            ensure!(
                actual == online || cpus.is_disjoint(&actual),
                "pinned task overlaps transfer CPUs: {}",
                t.path().display()
            );
        }
    }
    Ok(())
}
fn fixture(name: &str, sha: &str) -> Result<()> {
    let p = Path::new(
        "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-next-99657573",
    )
    .join(name);
    bound(&p, sha)?;
    Ok(())
}
fn account() -> Result<String> {
    let value = cmd(
        "/usr/sbin/runuser",
        &[
            "-u",
            "ubuntu",
            "--",
            "/usr/bin/env",
            "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=1",
            "CLOUDSDK_CORE_DISABLE_PROMPTS=1",
            GCLOUD,
            "config",
            "get-value",
            "account",
            "--quiet",
        ],
    )?;
    ensure!(
        !value.is_empty()
            && value
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || b"@._-".contains(&c)),
        "invalid enrolled identity"
    );
    Ok(value)
}
fn own_base(route: &Route) -> PathBuf {
    Path::new(RAM).join(route.epoch.to_string())
}
fn unit(route: &Route) -> String {
    format!(
        "foundation-{}-{}-ram-snapshot-intake-v1.service",
        route.epoch, route.boot
    )
}
pub(super) fn receive(route: &Route) -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "root required");
    let base = own_base(route);
    ensure!(
        !base.exists(),
        "existing intake or custody at {}",
        base.display()
    );
    fixture(
        "ram-custody-fixture.json",
        "39efd69dda103029ae3ef86492065d03148b0e1e5e45d0fc83e372c95b6de8d2",
    )?;
    fixture(
        "readonly-credentials-overlay-fixture.json",
        "2cd1d10adeccbd828ea941371a2059df288411ad046968e854aec28c5dfb5ff0",
    )?;
    bound(Path::new(NATIVE), NATIVE_SHA)?;
    let census = Path::new(BASE).join(format!(
        "horizon262-foundation-roster-ram-input-{}-{}",
        route.epoch,
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()
    ));
    let data: Value = serde_json::from_str(&cmd(
        NATIVE,
        &[census.to_str().unwrap(), "--active-census-ready-226"],
    )?)?;
    let path = census.join("roster.json");
    ensure!(data["path"] == json!(path), "native census path");
    let account = account()?;
    let _lock = lock()?;
    let fit = quote(route, &path, text(&data, "sha256")?)?;
    check_affinities()?;
    let handler = format!("foundation-ram-bootstrap-seal@{}.service", route.epoch);
    let handler_path = Path::new("/run/systemd/system/foundation-ram-bootstrap-seal@.service");
    bound(
        handler_path,
        &digest(include_bytes!("foundation-ram-bootstrap-seal@.service")),
    )?;
    ensure!(
        show(&handler, "LoadState,ActiveState,FragmentPath")?["FragmentPath"]
            == handler_path.to_str().unwrap(),
        "wrong custody handler"
    );
    let name = unit(route);
    let props = show(&name, "LoadState,ActiveState,Job")?;
    ensure!(
        props["LoadState"] == "not-found"
            && props["ActiveState"] == "inactive"
            && props["Job"].is_empty(),
        "intake unit already exists"
    );
    if !Path::new(RAM).exists() {
        dir_at_root()?;
    }
    let root = fs::symlink_metadata(RAM)?;
    ensure!(
        root.is_dir()
            && root.uid() == 0
            && root.mode() & 0o022 == 0
            && Path::new(RAM).canonicalize()? == Path::new(RAM),
        "unsafe state directory"
    );
    dir_create(&base)?;
    let payload = base.join("payload");
    let auth = base.join("auth");
    dir_create(&payload)?;
    dir_create(&auth)?;
    save(&base.join("admission.json"), &fit)?;
    let mut started = false;
    let attempt = (|| -> Result<Value> {
        mount_tmp(
            &payload,
            route.mount_gib * GIB,
            "foundation-held-bootstrap",
            true,
        )?;
        mount_tmp(&auth, OVERLAY, "foundation-transient-gcloud-config", false)?;
        let upper = auth.join("upper");
        let work = auth.join("work");
        let view = auth.join("view");
        let temp = auth.join("temp");
        owner_dir(&upper)?;
        dir(&work, 0o700)?;
        dir(&view, 0o700)?;
        owner_dir(&temp)?;
        let opts = format!(
            "lowerdir=/home/ubuntu/.config/gcloud,upperdir={},workdir={},nosuid,nodev,noexec",
            upper.display(),
            work.display()
        );
        cmd(
            "/usr/bin/mount",
            &[
                "-t",
                "overlay",
                "overlay",
                "-o",
                &opts,
                view.to_str().unwrap(),
            ],
        )?;
        let input = &fit["input"];
        let file = Path::new(text(input, "name")?)
            .file_name()
            .context("snapshot filename")?;
        let dest = payload.join(file);
        let receipt = payload.join("gcs-restore.json");
        let hard = integer(&fit, "total_receiver_ram_bytes")?;
        let fs_floor = 8 << 20;
        let props = vec![
            "User=ubuntu".to_owned(),
            "Group=ubuntu".into(),
            "AllowedCPUs=30-31".into(),
            "CPUAffinity=30-31".into(),
            format!("MemoryMax={hard}"),
            "MemorySwapMax=0".into(),
            "NoNewPrivileges=yes".into(),
            "ProtectSystem=strict".into(),
            "ProtectHome=read-only".into(),
            format!(
                "ReadWritePaths={} {} {}",
                payload.display(),
                view.display(),
                temp.display()
            ),
            "TasksMax=96".into(),
            "RuntimeMaxSec=1200".into(),
            "UMask=0077".into(),
            "Restart=no".into(),
            format!("OnSuccess={handler}"),
            "OOMPolicy=kill".into(),
            format!("StandardOutput=append:{}/intake.log", base.display()),
            format!("StandardError=append:{}/intake.log", base.display()),
        ];
        let mut pc = Command::new("/usr/bin/systemd-run");
        pc.args(["--quiet", "--service-type=exec", "--unit", &name]);
        for opt in &props {
            pc.arg(format!("--property={opt}"));
        }
        pc.args([
            "--",
            "/usr/bin/env",
            "CLOUDSDK_CORE_DISABLE_PROMPTS=1",
            "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=1",
        ])
        .arg(format!("CLOUDSDK_CONFIG={}", view.display()))
        .arg(format!(
            "CLOUDSDK_STORAGE_TRACKER_FILES_DIRECTORY={}",
            temp.display()
        ))
        .arg(format!("TMPDIR={}", temp.display()))
        .args([
            "/usr/bin/python3",
            "-IB",
            RECEIVER,
            "--gcloud-bin",
            GCLOUD,
            "--gcloud-account",
            &account,
            "--versioned-uri",
            text(input, "storage_url")?,
            "--destination",
        ])
        .arg(&dest)
        .args([
            "--expected-size",
            &route.bytes.to_string(),
            "--expected-crc32c",
            text(input, "crc32c_hash")?,
            "--expected-md5",
            text(input, "md5_hash")?,
            "--receipt",
        ])
        .arg(&receipt)
        .arg("--filesystem")
        .arg(&payload)
        .args(["--minimum-free-bytes", &fs_floor.to_string()]);
        let r = pc.output()?;
        ensure!(
            r.status.success(),
            "service start failed: {}",
            String::from_utf8_lossy(&r.stderr)
        );
        started = true;
        let actual = show(
            &name,
            "ActiveState,MainPID,AllowedCPUs,InvocationID,MemoryMax,MemorySwapMax,ControlGroup",
        )?;
        ensure!(
            actual["ActiveState"] == "active"
                && actual["MainPID"] != "0"
                && actual["AllowedCPUs"] == "30-31"
                && actual["MemoryMax"] == hard.to_string()
                && actual["MemorySwapMax"] == "0"
                && actual["InvocationID"].len() == 32,
            "receiver did not enter the bound cgroup"
        );
        Ok(
            json!({"epoch":route.epoch,"unit":name,"owner":actual,"admission_sha256":digest(&fs::read(base.join("admission.json"))?),"source_sha256":route.digest,"source_path":fit["source_path"],"path":dest,"readback_path":receipt,"properties":props,"boot_id":fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim(),"publication_authorized":false,"replay_authorized":false}),
        )
    })();
    match attempt {
        Ok(v) => {
            save(&base.join("launch.json"), &v)?;
            println!("{}", v);
            Ok(())
        }
        Err(e) => {
            if started {
                let _ = cmd("/usr/bin/systemctl", &["stop", &name]);
            }
            let live = show(&name, "ActiveState,MainPID")?;
            if live["MainPID"] == "0"
                && (live["ActiveState"] == "inactive" || live["ActiveState"] == "failed")
            {
                for p in [auth.join("view"), auth, payload] {
                    if mounted(&p) {
                        cmd("/usr/bin/umount", &[p.to_str().unwrap()])?;
                    }
                }
            }
            save(
                &base.join("gate.json"),
                &json!({"error":e.to_string(),"unit":name,"started":started,"observed_unix":now()?}),
            )?;
            Err(e)
        }
    }
}
fn dir_at_root() -> Result<()> {
    dir(Path::new(RAM), 0o711)
}
fn dir_create(path: &Path) -> Result<()> {
    dir(path, 0o711)
}
pub(super) fn seal(route: &Route) -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "root required");
    let base = own_base(route);
    let launch: Value = serde_json::from_slice(&fs::read(base.join("launch.json"))?)?;
    let admission = fs::read(base.join("admission.json"))?;
    ensure!(
        launch["admission_sha256"] == digest(&admission) && launch["source_sha256"] == route.digest,
        "launch linkage changed"
    );
    let fit: Value = serde_json::from_slice(&admission)?;
    let input = &fit["input"];
    let name = unit(route);
    let iid = text(&launch["owner"], "InvocationID")?;
    let states = show(&name, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        states["ActiveState"] == "inactive"
            && states["MainPID"] == "0"
            && states["Job"].is_empty()
            && states["ControlGroup"].is_empty(),
        "transfer has not drained successfully"
    );
    let logs = cmd(
        "/usr/bin/journalctl",
        &[
            "--no-pager",
            "-b",
            "-o",
            "json",
            "_PID=1",
            &format!("UNIT={name}"),
            &format!("INVOCATION_ID={iid}"),
        ],
    )?;
    let success = successful_exit(&logs, &name, iid)?;
    let payload = base.join("payload");
    let path = Path::new(text(&launch, "path")?);
    let restore = payload.join("gcs-restore.json");
    let rb = fs::read(&restore)?;
    let r: Value = serde_json::from_slice(&rb)?;
    ensure!(
        path.parent() == Some(payload.as_path())
            && mounted(&payload)
            && path.canonicalize()? == path
            && r["source"] == "generation-pinned-download"
            && r["generation"].as_u64().map(|n| n.to_string()).as_deref()
                == input["generation"].as_str()
            && r["snapshot_slot"] == route.boot
            && r["destination"] == json!(path)
            && r["file"]["size"] == route.bytes
            && r["file"]["md5_base64"] == input["md5_hash"]
            && r["file"]["crc32c_base64"] == input["crc32c_hash"]
            && r["script_sha256"] == RECEIVER_SHA
            && r["remote_mutations"] == false,
        "receiver readback binding differs"
    );
    let mut f = File::open(path)?;
    let initial = f.metadata()?;
    ensure!(
        initial.is_file()
            && initial.nlink() == 1
            && initial.dev() == fs::metadata(&payload)?.dev()
            && initial.len() == route.bytes
            && initial.ino() == integer(&r["file"], "inode")?
            && (initial.uid() == 1000 || initial.uid() == 0),
        "payload identity changed"
    );
    let mut hash = Sha256::new();
    let mut buf = [0u8; 256 * 1024];
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 {
            break;
        }
        hash.update(&buf[..n]);
    }
    let sha = format!("{:x}", hash.finalize());
    ensure!(r["file"]["sha256"] == sha, "independent full SHA differs");
    let after = f.metadata()?;
    ensure!(
        initial.ino() == after.ino()
            && initial.ctime() == after.ctime()
            && initial.ctime_nsec() == after.ctime_nsec()
            && fs::symlink_metadata(path)?.ino() == initial.ino(),
        "payload changed during SHA"
    );
    if after.uid() != 0 || after.gid() != 1000 || after.mode() & 0o777 != 0o440 {
        ensure!(
            unsafe { libc::fchown(f.as_raw_fd(), 0, 1000) } == 0,
            "payload ownership"
        );
        f.set_permissions(fs::Permissions::from_mode(0o440))?;
        f.sync_all()?;
    }
    let auth = base.join("auth");
    for p in [auth.join("view"), auth] {
        if mounted(&p) {
            cmd("/usr/bin/umount", &[p.to_str().unwrap()])?;
        }
    }
    if !cmd(
        "/usr/bin/findmnt",
        &[
            "--mountpoint",
            payload.to_str().unwrap(),
            "-n",
            "-o",
            "OPTIONS",
        ],
    )?
    .split(',')
    .any(|x| x == "ro")
    {
        cmd(
            "/usr/bin/mount",
            &["-o", "remount,ro", payload.to_str().unwrap()],
        )?;
    }
    let current = fs::symlink_metadata(path)?;
    ensure!(
        current.dev() == initial.dev()
            && current.ino() == initial.ino()
            && current.len() == route.bytes
            && current.nlink() == 1
            && current.uid() == 0
            && current.mode() & 0o777 == 0o440
            && current.mtime() == initial.mtime()
            && current.mtime_nsec() == initial.mtime_nsec(),
        "read-only retained payload changed"
    );
    let result = json!({"schema":"foundation-ram-bootstrap-custody-v1","epoch":route.epoch,"slot":route.boot,"path":path,"sha256":sha,"bytes":route.bytes,"device":current.dev(),"inode":current.ino(),"source_sha256":route.digest,"crc32c":input["crc32c_hash"],"md5":input["md5_hash"],"generation":input["generation"],"receiver_sha256":RECEIVER_SHA,"readback_path":restore,"readback_sha256":digest(&rb),"launch_sha256":digest(&fs::read(base.join("launch.json"))?),"transfer_invocation":iid,"pid1_success":success["__CURSOR"],"volatile_until_handoff":true,"remaining_ram_charge":route.mount_gib*GIB,"no_ext4_payload_bytes":true,"publication_authorized":false});
    let cp = base.join("custody.json");
    if cp.exists() {
        ensure!(
            serde_json::from_slice::<Value>(&fs::read(&cp)?)? == result,
            "prior custody differs"
        );
    } else {
        save(&cp, &result)?;
    }
    println!(
        "{}",
        json!({"path":cp,"sha256":digest(&fs::read(&cp)?),"payload_sha256":sha})
    );
    Ok(())
}

fn successful_exit(logs: &str, name: &str, iid: &str) -> Result<Value> {
    let rows = logs
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let message = format!("{name}: Deactivated successfully.");
    let mut matches = rows.into_iter().filter(|v| {
        v["_PID"] == "1"
            && v["UNIT"] == name
            && v["INVOCATION_ID"] == iid
            && v["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && v["MESSAGE"] == message
            && v["__CURSOR"].as_str().is_some_and(|s| !s.is_empty())
    });
    let row = matches
        .next()
        .context("missing invocation-bound PID 1 success")?;
    ensure!(matches.next().is_none(), "duplicate PID 1 success");
    Ok(row)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn closure_accepts_native_unit_success_and_rejects_other_invocations() {
        let unit = "foundation-230-99649822-ram-snapshot-intake-v1.service";
        let iid = "0a8cc5510fa947f08b6cc60617d9e15a";
        let line=json!({"_PID":"1","UNIT":unit,"INVOCATION_ID":iid,"MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448","MESSAGE":format!("{unit}: Deactivated successfully."),"__CURSOR":"s=fixture"}).to_string();
        assert!(successful_exit(&line, unit, iid).is_ok());
        assert!(successful_exit(&line, unit, "another").is_err());
        assert!(successful_exit(&format!("{line}\n{line}"), unit, iid).is_err());
    }
}
