//! Fixture-only host setup. Native roster admission uses the previously sealed supplementary pricing helper.
use super::*;
use std::os::fd::AsRawFd;

const BASE: &str = "/var/lib/jetstreamer";
const LOCK: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const PRICE: &str =
    "/var/lib/jetstreamer/horizon229-98994104-bank98989675-namespace-build-dec12-v1/selection.py";
const PRICE_SHA: &str = "8b6d0a498ce0fc90500efb4390624038b2b7f4418e19b6b6035c5238715a7c72";
fn shell(program: &str, args: &[&str]) -> Result<String> {
    capture(Command::new(program).args(args))
}
fn s(p: &Path) -> Result<&str> {
    p.to_str().context("non-UTF8 path")
}
fn emit(name: &str, data: &Value) -> Result<String> {
    let f = rec(name);
    put(&f, data, false, true)?;
    hash_file(&f)
}
fn mk(dir: &Path, mode: u32, uid: u32, gid: u32) -> Result<()> {
    fs::create_dir(dir).with_context(|| format!("create {}", dir.display()))?;
    std::os::unix::fs::chown(dir, Some(uid), Some(gid))?;
    fs::set_permissions(dir, fs::Permissions::from_mode(mode))?;
    Ok(())
}
fn props(unit: &str, keys: &str) -> Result<Value> {
    let out = shell("/usr/bin/systemctl", &["show", "-p", keys, unit])?;
    let mut m = serde_json::Map::new();
    for l in out.lines() {
        let (k, v) = l.split_once('=').context("bad systemd properties")?;
        m.insert(k.into(), json!(v));
    }
    Ok(m.into())
}
pub(super) fn drained(unit: &str) -> Result<bool> {
    Ok(props(unit, "MainPID,ControlGroup,Job")?
        == json!({"MainPID":"0","ControlGroup":"","Job":""})
        && !Path::new("/sys/fs/cgroup/system.slice")
            .join(unit)
            .try_exists()?)
}
fn until(mut test: impl FnMut() -> Result<bool>, secs: u64) -> Result<()> {
    let deadline = Instant::now() + Duration::from_secs(secs);
    while !test()? {
        ensure!(Instant::now() < deadline, "timed out");
        thread::sleep(Duration::from_millis(200));
    }
    Ok(())
}
pub(super) fn succeeds(unit: &str, iid: &str) -> Result<String> {
    let result = shell(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={iid}"),
        ],
    )?;
    let mut matches = Vec::new();
    for l in result.lines() {
        let v: Value = serde_json::from_str(l)?;
        if field(&v, "MESSAGE")? == format!("{unit}: Deactivated successfully.") {
            ensure!(
                v["_PID"] == "1"
                    && v["_UID"] == "0"
                    && v["UNIT"] == unit
                    && v["INVOCATION_ID"] == iid,
                "wrong service identity"
            );
            matches.push(field(&v, "__CURSOR")?.to_owned());
        }
    }
    ensure!(
        matches.len() == 1,
        "no matching PID1 completion for {unit} / {iid}"
    );
    Ok(matches.remove(0))
}
pub(super) fn same_binding(row: &Value) -> Result<()> {
    let src = Path::new(field(row, "path")?);
    let m = src.symlink_metadata()?;
    ensure!(
        src.canonicalize()? == src
            && m.is_file()
            && m.mode() & 0o222 == 0
            && m.dev() == number(row, "device")?
            && m.ino() == number(row, "inode")?
            && m.size() == number(row, "size")?
            && u64::from(m.uid()) == number(row, "uid")?
            && u64::from(m.gid()) == number(row, "gid")?
            && u64::from(m.mode() & 0o7777) == number(row, "mode")?
            && m.ctime() * 1_000_000_000 + m.ctime_nsec()
                == row["ctime_ns"].as_i64().context("ctime")?
            && m.mtime() * 1_000_000_000 + m.mtime_nsec()
                == row["mtime_ns"].as_i64().context("mtime")?,
        "changed source {}",
        src.display()
    );
    Ok(())
}
fn file_ref(v: &Value) -> Result<&Path> {
    let f = Path::new(field(v, "path")?);
    ensure!(
        hash_file(f)? == field(v, "sha256")?,
        "digest {}",
        f.display()
    );
    Ok(f)
}
fn active_invocation(unit: &str) -> Result<String> {
    let status = props(unit, "Id,ActiveState,InvocationID")?;
    let iid = field(&status, "InvocationID")?;
    ensure!(
        status["Id"] == unit
            && status["ActiveState"] == "active"
            && hexadecimal(iid, 32)
            && iid != "0".repeat(32),
        "unidentified fixture owner {unit}"
    );
    Ok(iid.to_owned())
}
struct Owner {
    backing: PathBuf,
    mount: PathBuf,
    image: PathBuf,
    shadow: Option<(u64, u64)>,
    image_id: Option<(u64, u64)>,
    loopdev: Option<String>,
    mounted: bool,
    unit_started: bool,
    timer_started: bool,
    producer_iid: Option<String>,
    timer_iid: Option<String>,
}
impl Owner {
    fn new(p: &Value) -> Result<Self> {
        let backing = PathBuf::from(field(p, "backing_directory")?);
        let image = backing.join("fixture.ext4");
        Ok(Self {
            backing,
            mount: field(p, "fixture_mount")?.into(),
            image,
            shadow: None,
            image_id: None,
            loopdev: None,
            mounted: false,
            unit_started: false,
            timer_started: false,
            producer_iid: None,
            timer_iid: None,
        })
    }
    fn setup(&mut self, p: &Value) -> Result<()> {
        mk(&self.backing, 0o700, 0, 0)?;
        mk(&self.mount, 0o700, 0, 0)?;
        mk(Path::new(ROOT), 0o700, 0, 0)?;
        self.shadow = Some(stamp(Path::new(ROOT))?);
        let img = OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(&self.image)?;
        img.set_len(number(p, "filesystem_image_bytes")?)?;
        self.image_id = Some(stamp(&self.image)?);
        shell(
            "/usr/sbin/mkfs.ext4",
            &["-q", "-F", "-m", "0", "-E", "nodiscard", s(&self.image)?],
        )?;
        let dev = shell(
            "/usr/sbin/losetup",
            &["--find", "--show", "--nooverlap", s(&self.image)?],
        )?;
        ensure!(
            dev.strip_prefix("/dev/loop")
                .is_some_and(|n| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit())),
            "unexpected device"
        );
        self.loopdev = Some(dev.clone());
        ensure!(
            shell(
                "/usr/sbin/losetup",
                &["--noheadings", "--output", "BACK-FILE", &dev]
            )? == s(&self.image)?,
            "wrong backing file"
        );
        shell(
            "/usr/bin/mount",
            &[
                "-t",
                "ext4",
                "-o",
                "rw,nosuid,nodev,noexec",
                &dev,
                s(&self.mount)?,
            ],
        )?;
        self.mounted = true;
        ensure!(
            shell(
                "/usr/bin/findmnt",
                &["-T", s(&self.mount)?, "-n", "-o", "SOURCE"]
            )? == dev,
            "unexpected mounted device"
        );
        let work = self.mount.join("work");
        mk(&work, 0o700, 1000, 1000)?;
        mk(&self.mount.join("observation"), 0o700, 1000, 1000)?;
        for d in ["ledger", "scratch", "output", "state"] {
            mk(&work.join(d), 0o700, 1000, 1000)?;
        }
        for d in ["ledger/compact-indexes", "ledger/compact-indexes/229"] {
            mk(&work.join(d), 0o555, 0, 0)?;
        }
        for row in p["bindings"].as_array().context("sources")? {
            let dest = Path::new(field(row, "destination")?);
            let leaf = work.join(dest.strip_prefix(ROOT)?);
            let _ = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o400)
                .open(leaf)?;
        }
        Ok(())
    }
    fn drain(&self) -> Result<()> {
        if self.unit_started && !drained(UNIT)? {
            ensure!(
                self.producer_iid.as_deref() == Some(active_invocation(UNIT)?.as_str()),
                "foreign producer"
            );
            shell("/usr/bin/systemctl", &["stop", UNIT])?;
        }
        if self.timer_started {
            let timer = GUARD.replace(".service", ".timer");
            ensure!(
                self.timer_iid.as_deref() == Some(active_invocation(&timer)?.as_str()),
                "foreign guard timer"
            );
            shell("/usr/bin/systemctl", &["stop", &timer])?;
            ensure!(
                props(&timer, "ActiveState,Job")? == json!({"ActiveState":"inactive","Job":""}),
                "guard timer remains"
            );
            // The bounded oneshot may have fired once more during shutdown.
            // Never stop a later invocation by bare guard unit name.
            until(|| drained(GUARD), 26)?;
        }
        ensure!(
            (!self.unit_started || drained(UNIT)?) && (!self.timer_started || drained(GUARD)?),
            "campaign cgroup remains"
        );
        if self.mounted {
            ensure!(
                Some(shell(
                    "/usr/bin/findmnt",
                    &["-T", s(&self.mount)?, "-n", "-o", "SOURCE"]
                )?) == self.loopdev,
                "foreign mount"
            );
            shell("/usr/bin/umount", &[s(&self.mount)?])?;
        }
        if let Some(dev) = &self.loopdev {
            ensure!(
                shell(
                    "/usr/sbin/losetup",
                    &["--noheadings", "--output", "BACK-FILE", dev]
                )? == s(&self.image)?,
                "foreign loop"
            );
            shell("/usr/sbin/losetup", &["--detach", dev])?;
            until(
                || Ok(shell("/usr/sbin/losetup", &["-j", s(&self.image)?])?.is_empty()),
                15,
            )?;
        }
        if let Some(id) = self.shadow {
            ensure!(
                stamp(Path::new(ROOT))? == id && empty(Path::new(ROOT))?,
                "occupied or replaced shadow"
            );
            fs::remove_dir(ROOT)?;
        }
        Ok(())
    }
    fn start(&mut self, p: &Value, scope: &str, fit: &Value, census: &Value) -> Result<Value> {
        let args = sealed(&Path::new(KIT).join("candidate-systemd-command.json"), None)?;
        let argv = args
            .as_array()
            .context("systemd argv")?
            .iter()
            .map(|v| v.as_str().context("argument"))
            .collect::<Result<Vec<_>>>()?;
        ensure!(
            argv[0] == "/usr/bin/systemd-run"
                && argv[2] == format!("--unit={UNIT}")
                && argv.ends_with(&["--", &format!("{KIT}/epoch229-namespace"), "inside", scope]),
            "fixture entry point"
        );
        capture(Command::new(argv[0]).args(&argv[1..]))?;
        self.unit_started = true;
        self.producer_iid = Some(active_invocation(UNIT)?);
        let readyfile = self.mount.join("observation/ready.json");
        until(|| Ok(readyfile.try_exists()?), 30)?;
        let ready: Value = serde_json::from_slice(&read_small(&readyfile, 1000, Some(0o400))?)?;
        let iid = field(&ready, "invocation")?;
        let pid = number(&ready, "pid")?;
        ensure!(hexadecimal(iid, 32), "iid");
        let owner = props(UNIT, "ActiveState,MainPID,InvocationID,ControlGroup")?;
        ensure!(
            owner
                == json!({"ActiveState":"active","MainPID":pid.to_string(),"InvocationID":iid,"ControlGroup":format!("/system.slice/{UNIT}")}),
            "foreign unit"
        );
        ensure!(
            self.producer_iid.as_deref() == Some(iid),
            "producer replaced before readiness"
        );
        let work = self.mount.join("work");
        ensure!(
            ready["scope_sha256"] == scope
                && number(&ready, "network_namespace_inode")?
                    == fs::metadata(format!("/proc/{pid}/ns/net"))?.ino()
                && number(&ready, "network_namespace_inode")?
                    != fs::metadata("/proc/self/ns/net")?.ino()
                && number(&ready, "mount_namespace_inode")?
                    == fs::metadata(format!("/proc/{pid}/ns/mnt"))?.ino()
                && number(&ready, "work_device")? == work.metadata()?.dev()
                && stamp(&work)?
                    == stamp(
                        &PathBuf::from(format!("/proc/{pid}/root"))
                            .join(ROOT.trim_start_matches('/'))
                    )?,
            "foreign namespace"
        );
        emit("validated-ready.json", &ready)?;
        let floor = number(&census["capacity"], "required_disk_bytes")?;
        for guard in census["periodic_guards"]
            .as_object()
            .context("guard roster")?
            .values()
        {
            ensure!(
                floor >= number(guard, "minimum_free_bytes")?,
                "unpriced incumbent guard floor"
            );
        }
        ensure!(fit["cpus"] == json!([0, 1, 2, 3]), "priced fixture CPUs");
        let gp = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":UNIT,"invocation_id":iid,"filesystem":"/home/ubuntu","minimum_free_bytes":floor,
            "worker_root":self.backing,"maximum_root_physical_bytes":p["guard_image_directory_cap_bytes"],"maximum_worker_vmas":3500000,"receipt_directory":rec("guard")});
        let gh = emit("guard-plan.json", &gp)?;
        shell(
            field(&p["guard"], "path")?,
            &[
                s(&rec("guard-plan.json"))?,
                "--plan-sha256",
                &gh,
                "--self-sha256",
                field(&p["guard"], "sha256")?,
                "--validate-plan-only",
            ],
        )?;
        shell(
            "/usr/bin/systemd-run",
            &[
                "--quiet",
                &format!("--unit={}", GUARD.trim_end_matches(".service")),
                "--on-active=1s",
                "--on-unit-inactive=6s",
                "--timer-property=AccuracySec=1s",
                "--property=Type=oneshot",
                "--property=AllowedCPUs=1",
                "--property=CPUAffinity=1",
                "--property=MemoryMax=1G",
                "--property=MemorySwapMax=0",
                "--property=TimeoutStartSec=25",
                "--property=Restart=no",
                "--property=KillMode=control-group",
                "--",
                &format!("{KIT}/epoch229-namespace"),
                "guard",
                scope,
            ],
        )?;
        self.timer_started = true;
        self.timer_iid = Some(active_invocation(&GUARD.replace(".service", ".timer"))?);
        until(|| Ok(rec("release.json").try_exists()?), 35)?;
        from_mirror(p, &ready, "release.json", &gp, &gh)?;
        emit(
            "guarded-start.json",
            &json!({"owner":owner,"timer_invocation":self.timer_iid,"scope_sha256":scope,"actual_mount":self.mount,"loop":self.loopdev,"image":self.image,"image_identity":self.image_id,
              "shadow_identity":self.shadow,"fit_sha256":hash_file(&rec("fit.json"))?,"release_sha256":hash_file(&rec("release.json"))?}),
        )?;
        Ok(ready)
    }
    fn finish(&self, ready: &Value) -> Result<Value> {
        until(|| drained(UNIT), 720)?;
        let closure = succeeds(UNIT, field(ready, "invocation")?)?;
        let d = self.mount.join("observation");
        let mut golden = serde_json::Map::new();
        for leaf in [
            "result.json",
            "ready.json",
            "node.json",
            "node.stdout",
            "node.stderr",
            "exec.trace",
        ] {
            let path = d.join(leaf);
            let m = path.symlink_metadata()?;
            ensure!(
                m.is_file()
                    && m.nlink() == 1
                    && m.uid() == 1000
                    && m.size() <= 16 * MIB
                    && path.canonicalize()? == path,
                "invalid kept evidence"
            );
            let data = fs::read(&path)?;
            let target = rec(&format!("sealed-{leaf}"));
            atomic(&target, &data, false, true)?;
            golden.insert(leaf.into(), json!(hash_file(&target)?));
        }
        let outcome = sealed(&rec("sealed-result.json"), None)?;
        ensure!(
            outcome["invocation"] == ready["invocation"]
                && outcome["errno"] == "EACCES"
                && outcome["worker_started"] == false
                && outcome["node_log_sha256"] == golden["node.json"]
                && outcome["trace_sha256"] == golden["exec.trace"]
                && empty(&self.mount.join("work/output"))?
                && empty(&self.mount.join("work/scratch/.historical-runtime"))?,
            "fixture terminal"
        );
        Ok(
            json!({"invocation":ready["invocation"],"pid1_success_cursor":closure,"evidence":golden}),
        )
    }
    fn retire(&self, drain_sha: &str) -> Result<()> {
        ensure!(
            self.image_id == Some(stamp(&self.image)?)
                && shell("/usr/sbin/losetup", &["-j", s(&self.image)?])?.is_empty()
                && empty(&self.mount)?
                && mount(&self.mount)?.0 != self.mount
                && hash_file(&rec("verified-drain.json"))? == drain_sha,
            "image still referenced"
        );
        let files = fs::read_dir(&self.backing)?
            .map(|e| e.map(|e| e.path()))
            .collect::<std::io::Result<Vec<_>>>()?;
        ensure!(files == [self.image.clone()], "foreign backing member");
        let bytes = self.image.metadata()?.blocks() * 512;
        fs::remove_file(&self.image)?;
        fs::remove_dir(&self.backing)?;
        fs::remove_dir(&self.mount)?;
        emit(
            "retired.json",
            &json!({"drain_sha256":drain_sha,"image_device_inode":self.image_id,"image_allocated_bytes":bytes,"image_absent":!self.image.try_exists()?}),
        )?;
        Ok(())
    }
}
pub fn qualify(p: &Value, scope: &str, selection_ref: &Value) -> Result<()> {
    ensure!(unsafe { libc::geteuid() } == 0, "root controller");
    let accepted = sealed(
        file_ref(&p["census_acceptance"])?,
        Some(field(&p["census_acceptance"], "sha256")?),
    )?;
    ensure!(
        accepted["artifact"] == p["native_fitter"],
        "unqualified fitter"
    );
    let drain = sealed(
        file_ref(&p["compiler_drain"])?,
        Some(field(&p["compiler_drain"], "sha256")?),
    )?;
    preparation::validate_parent(&drain)?;
    ensure!(
        drain["parent"] == p["parent_source"]
            && drain["worker"]["sha256"] == p["worker_sha256"]
            && drain["cgroup_drained"] == true
            && drain["mount_drained"] == true,
        "compiled pair"
    );
    let selection_path = file_ref(selection_ref)?;
    let checker = Path::new(preparation::COMPILER).join("selection.py");
    ensure!(
        checker == Path::new(PRICE) && hash_file(&checker)? == PRICE_SHA,
        "selection code"
    );
    let selected: Value = serde_json::from_str(&shell(
        "/usr/bin/python3",
        &[
            "-IB",
            s(&checker)?,
            "check",
            s(selection_path)?,
            field(selection_ref, "sha256")?,
        ],
    )?)?;
    ensure!(
        selected["release"] == p["native_release"]
            && selected["accepted"]["native"] == p["census_acceptance"]
            && selected["parent_drain"] == p["compiler_drain"]
            && selected["confirmation"] == p["parent_confirmation"]
            && selected["worker_drain"] == p["worker_compiler_drain"]
            && selected["parent"] == drain["parent"]
            && selected["worker"] == drain["worker"],
        "control generation"
    );
    let deadline = number(&selected, "deadline_unix")?;
    ensure!(
        now()? + 720 + 90 < deadline,
        "fixture exceeds current report window"
    );
    let roster = file_ref(&p["native_fitter"])?;
    file_ref(&p["guard"])?;
    ensure!(
        hash_file(Path::new(p["argv"][0].as_str().context("node")?))? == field(p, "parent_sha256")?
            && hash_file(Path::new(PRICE))? == PRICE_SHA,
        "tools"
    );
    for r in p["bindings"].as_array().context("inputs")? {
        same_binding(r)?;
    }
    let folder = Path::new(BASE).join(format!(
        "horizon262-foundation-roster-229-causal-workerless-{}",
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()
    ));
    let receipt: Value = serde_json::from_str(&shell(
        s(roster)?,
        &[s(&folder)?, "--active-census-ready-226"],
    )?)?;
    let rq = folder.join("roster.json");
    ensure!(
        receipt["path"].as_str() == rq.to_str() && hash_file(&rq)? == field(&receipt, "sha256")?,
        "census"
    );
    let census: Value = serde_json::from_slice(&fs::read(&rq)?)?;
    let mut target = Owner::new(p)?;
    let work = (|| -> Result<Value> {
        let lock = File::open(LOCK)?;
        ensure!(
            unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
            "shared admission busy"
        );
        for unit in [UNIT, GUARD, &GUARD.replace(".service", ".timer")] {
            ensure!(
                props(unit, "LoadState,ActiveState,Job")?
                    == json!({"LoadState":"not-found","ActiveState":"inactive","Job":""}),
                "unit already exists: {unit}"
            );
        }
        for path in [
            &target.mount,
            &target.backing,
            Path::new(ROOT),
            Path::new(REC),
            Path::new(field(p, "trace_directory")?),
        ] {
            ensure!(
                path.symlink_metadata()
                    .is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound)
                    && path.parent().context("parent")?.canonicalize()? == path.parent().unwrap(),
                "occupied or noncanonical {}",
                path.display()
            );
        }
        let disk = number(p, "filesystem_image_bytes")?
            + number(p, "evidence_bytes")?
            + number(p, "node_copy_bytes")?
            + MIB;
        // Recompute held mounts and all actual owners with the accepted parent fitter.
        let bridge = "import json,runpy,sys;from pathlib import Path;read=lambda i:json.loads(Path(sys.argv[i]).read_bytes());print(json.dumps(runpy.run_path(sys.argv[1])['live'](read(2),Path(sys.argv[5]),int(sys.argv[3]),int(sys.argv[4]),read(6))))";
        let fit: Value = serde_json::from_str(&shell(
            "/usr/bin/python3",
            &[
                "-IB",
                "-c",
                bridge,
                PRICE,
                s(&rq)?,
                &(5 * GIB).to_string(),
                &disk.to_string(),
                KIT,
                s(selection_path)?,
            ],
        )?)?;
        ensure!(
            number(&fit, "persistent_bytes")? == disk
                && number(&fit, "ram_bytes")? == 5 * GIB
                && fit["cpus"] == json!([0, 1, 2, 3])
                && fit["siblings"] == json!([64, 65, 66, 67])
                && number(&fit["margins"], "disk").is_ok()
                && number(&fit["margins"], "available_ram").is_ok()
                && number(&fit["margins"], "hard_ram").is_ok(),
            "installed free floor"
        );
        ensure!(
            now()? + 720 + 90 < deadline,
            "fixture fit elapsed beyond report window"
        );
        mk(Path::new(REC), 0o750, 0, 1000)?;
        mk(&rec("guard"), 0o700, 0, 0)?;
        mk(&rec("mirrors"), 0o750, 0, 1000)?;
        mk(&rec("observations"), 0o700, 0, 0)?;
        emit(
            "fit.json",
            &json!({"census":receipt,"controls_selection":selection_ref,"quote":fit,"plan_sha256":scope,"disk_bytes":disk,"utc_seconds":now()?}),
        )?;
        ensure!(
            file_ref(selection_ref)? == selection_path
                && sealed(selection_path, Some(field(selection_ref, "sha256")?))? == selected,
            "selection changed"
        );
        target.setup(p)?;
        ensure!(
            now()? + 720 + 90 < deadline
                && now()?
                    .checked_sub(number(&census, "recorded_unix_seconds")?)
                    .is_some_and(|age| age < 90),
            "aging fit before fixture start"
        );
        let ready = target.start(p, scope, &fit, &census)?;
        drop(lock);
        target.finish(&ready)
    })();
    let cleanup = target.drain();
    if let Err(e) = cleanup {
        return Err(e.context(format!(
            "host cleanup; preceding result {:?}",
            work.as_ref().err()
        )));
    }
    let mut verdict = work?;
    for label in ["release.json", "heartbeat.json"] {
        let w = sealed(&rec(label), None)?;
        let id = field(&w, "guard_invocation_id")?;
        ensure!(hexadecimal(id, 32), "guard iid");
        let leaf = format!("sample-{id}.json");
        let sample_hash = hash_file(&rec("guard").join(&leaf))?;
        ensure!(
            w["guard_sample"] == leaf
                && w["guard_sample_sha256"] == sample_hash
                && hash_file(&rec("mirrors").join(&leaf))? == sample_hash,
            "guard original/mirror mismatch"
        );
        verdict[label] = json!({"invocation":id,"pid1_success_cursor":succeeds(GUARD,id)?,"sample_sha256":sample_hash});
    }
    verdict["fit_sha256"] = json!(hash_file(&rec("fit.json"))?);
    verdict["start_sha256"] = json!(hash_file(&rec("guarded-start.json"))?);
    ensure!(
        !Path::new(ROOT).try_exists()? && mount(&target.mount)?.0 != target.mount,
        "host shadow or mount remains"
    );
    for k in [
        "guard_drained",
        "producer_drained",
        "mount_drained",
        "shadow_absent",
    ] {
        verdict[k] = json!(true);
    }
    for k in [
        "worker_started",
        "production_admitted",
        "publication_authorized",
    ] {
        verdict[k] = json!(false);
    }
    let h = emit("verified-drain.json", &verdict)?;
    target.retire(&h)?;
    println!(
        "{}",
        json!({"verified_drain_sha256":h,"retired_sha256":hash_file(&rec("retired.json"))?})
    );
    Ok(())
}
