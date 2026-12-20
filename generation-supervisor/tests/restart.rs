use generation_supervisor::{
    executor::{Action, Check, Order},
    planner,
    replay::{Bound, ReplayPlan, Snapshot},
    state::*,
};
use serde_json::Value;
use std::{
    fs,
    io::Write,
    path::Path,
    process::{Command, Stdio},
    thread,
    time::Duration,
};
use uuid::Uuid;
const BIN: &str = env!("CARGO_BIN_EXE_generation-supervisor");
fn invoke(dir: &Path, args: &[&str]) -> Command {
    let mut cmd = Command::new(BIN);
    cmd.env_clear().arg("--state").arg(dir).args(args);
    cmd
}

#[test]
fn follow_survives_invalid_release_without_resuming() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("campaign");
    assert!(
        invoke(&path, &["run", "--range", "259-259", "--once"])
            .output()
            .unwrap()
            .status
            .success()
    );
    let pin = path.join("execution-binding.json");
    publish(&pin, b"{}").unwrap();
    let mut ctl = invoke(&path, &["run", "--headless", "--follow"])
        .spawn()
        .unwrap();
    let check = |valid: bool| {
        for _ in 0..200 {
            let db = State::open(&path, None, false).unwrap();
            if let Some(data) = get::<Value>(&db.conn, "routes").unwrap()
                && data["follow"] == true
                && data["binding_valid"] == valid
            {
                assert_eq!(data["execution_release_current"], false);
                assert!(db.paused().unwrap());
                return true;
            }
            thread::sleep(Duration::from_millis(50));
        }
        false
    };
    let rejected = check(false);
    fs::remove_file(pin).unwrap();
    let cleared = check(true);
    unsafe {
        libc::kill(ctl.id() as i32, libc::SIGTERM);
    }
    assert!(ctl.wait().unwrap().success() && rejected && cleared);
    let db = State::open(&path, None, false).unwrap();
    assert!(
        get::<Option<String>>(&db.conn, "gate:binding")
            .unwrap()
            .flatten()
            .is_none()
    );
    assert!(db.epoch(259).unwrap().operation.is_none());
}

#[test]
fn shadow_restart_and_interruption() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("campaign");
    let run = || {
        invoke(&path, &["run", "--range", "201-300", "--once"])
            .output()
            .unwrap()
    };
    assert!(run().status.success());
    let campaign = State::open(&path, None, false).unwrap().config;
    let mut ctl = invoke(&path, &["run", "--headless"]).spawn().unwrap();
    let wait = |cond: &dyn Fn() -> bool| {
        for _ in 0..150 {
            if cond() {
                return;
            }
            thread::sleep(Duration::from_millis(20))
        }
        panic!("timeout")
    };
    wait(&|| {
        State::open(&path, None, false)
            .is_ok_and(|db| planner::latest(&db.conn).unwrap().unwrap().id >= 2)
    });
    let second = run();
    assert!(
        !second.status.success()
            && String::from_utf8_lossy(&second.stderr).contains("already has a controller")
    );
    let read = invoke(&path, &["status"]).output().unwrap();
    assert!(read.status.success());
    let summary = String::from_utf8_lossy(&read.stdout);
    assert!(summary.contains("SHADOW") && !summary.contains("OFFLINE"));
    for action in ["resume", "drain", "pause", "recheck"] {
        assert!(
            !invoke(&path, &["control", action])
                .output()
                .unwrap()
                .status
                .success()
        );
    }
    assert!(
        invoke(&path, &["control", "replan"])
            .output()
            .unwrap()
            .status
            .success()
    );
    wait(&|| {
        State::open(&path, None, false)
            .is_ok_and(|db| planner::latest(&db.conn).unwrap().unwrap().id >= 3)
    });
    unsafe {
        libc::kill(ctl.id() as i32, libc::SIGINT);
    }
    assert!(ctl.wait().unwrap().success());
    let offline = || {
        let status = invoke(&path, &["status"]).output().unwrap();
        assert!(String::from_utf8_lossy(&status.stdout).contains("OFFLINE"));
        assert!(
            !invoke(&path, &["control", "replan"])
                .output()
                .unwrap()
                .status
                .success()
        );
    };
    offline();
    let mut interrupted = invoke(&path, &["run", "--headless"]).spawn().unwrap();
    wait(&|| {
        State::open(&path, None, false)
            .is_ok_and(|db| planner::latest(&db.conn).unwrap().unwrap().id >= 4)
    });
    interrupted.kill().unwrap();
    interrupted.wait().unwrap();
    offline();
    assert!(run().status.success());
    let db = State::open(&path, None, false).unwrap();
    assert_eq!(db.config, campaign);
    assert!(db.paused().unwrap());
    assert_eq!(db.epochs().unwrap().len(), 100);
    let p = planner::latest(&db.conn).unwrap().unwrap();
    assert!(p.conditional && p.eta > p.at && p.id >= 5);
    for t in ["imports", "effects", "landings", "tickets", "observations"] {
        assert_eq!(
            db.conn
                .query_row(&format!("SELECT COUNT(*) FROM {t}"), [], |r| r
                    .get::<_, i64>(0))
                .unwrap(),
            0
        );
    }
    assert!(
        !invoke(&path, &["run", "--range", "210-218", "--once"])
            .output()
            .unwrap()
            .status
            .success()
    );
    assert!(
        !invoke(&path, &["run", "--once", "--resume"])
            .output()
            .unwrap()
            .status
            .success()
    );
    let backup = root.path().join("checked.db");
    db.backup(&backup).unwrap();
    assert!(db.backup(&backup).is_err());
}
#[test]
fn imports_and_executor_refuse_unknown_authority() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("campaign");
    let src = root.path().join("cut.json");
    fs::write(&src, b"{}").unwrap();
    let output = invoke(
        &path,
        &[
            "import",
            "--from",
            src.to_str().unwrap(),
            "--sha256",
            &sha("other"),
        ],
    )
    .output()
    .unwrap();
    assert!(String::from_utf8_lossy(&output.stderr).contains("digest"));
    assert!(!path.exists());
    let mut cmd = Command::new(BIN);
    cmd.env_clear()
        .arg("executor")
        .arg(root.path())
        .stdin(Stdio::piped())
        .stderr(Stdio::null());
    let mut child = cmd.spawn().unwrap();
    child.stdin.take().unwrap().write_all(&[0; 64]).unwrap();
    assert!(!child.wait().unwrap().success());
    assert!(!root.path().join("owner.json").exists());
}
#[test]
fn writer_rollback_and_fence() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("db");
    let db = State::open(
        &path,
        Some(Campaign::new(node().unwrap(), 208, 210, root.path().join("vol")).unwrap()),
        true,
    )
    .unwrap();
    let mut row = db.epoch(209).unwrap();
    let mut stale = row.clone();
    assert!(row.transition(Phase::Landed, "invented").is_err());
    row.transition(Phase::Planned, "plan").unwrap();
    db.save(&mut row, "first").unwrap();
    assert!(db.save(&mut stale, "overwrite").is_err());
    assert!(
        db.transaction::<()>(|c| {
            put(c, "broken", &true)?;
            anyhow::bail!("undo")
        })
        .is_err()
    );
    assert!(get::<Value>(&db.conn, "broken").unwrap().is_none());
    assert_eq!(db.epoch(209).unwrap(), row);
    put(&db.conn, "generation", &777).unwrap();
    assert!(db.save(&mut row, "wrong owner").is_err());
}
/// Fails before invoking a worker, SDK, cloud or credential path. Only the
/// guardian is real. Exercise delivery of the MAC and cgroup identity.
#[test]
#[ignore = "requires a user systemd instance with delegated pids and memory controllers"]
fn scope_drain() {
    use hmac::{Hmac, Mac};
    let temp = tempfile::tempdir().unwrap();
    let root = temp.path().join("trial");
    private(&root).unwrap();
    let id = Uuid::new_v4();
    let dir = root.join(id.to_string());
    private(&dir).unwrap();
    let absent = Bound {
        path: root.join("no-binary"),
        sha256: sha("no"),
    };
    let order = Order {
        id,
        system_scope: None,
        host_ram_floor: None,
        generation: 1,
        attempt: 1,
        plan: ReplayPlan {
            bootstrap_handoff: None,
            slot_ranges: None,
            private_tail: None,
            epoch: 212,
            root: root.clone(),
            snapshot: Snapshot {
                bucket: "test".into(),
                name: "missing".into(),
                generation: "1".into(),
                size: 1,
                crc32c: "".into(),
                md5_hash: None,
            },
            manifest: root.join("absent"),
            manifest_fingerprint: String::new(),
            node: absent.clone(),
            worker: absent,
            genesis: root.join("none"),
            threads: 1,
            reader: None,
            car_bytes: None,
            storage: None,
        },
        action: Action::Replay,
        node: node().unwrap(),
        boot: boot().unwrap(),
        dir: dir.clone(),
        issued: now(),
        cpus: vec![planner::host(&root).unwrap().cores[0]],
        memory: 268435456,
        runtime: 30,
        disk_floor: 1,
        budget: 1000000,
        image: sha(fs::read(BIN).unwrap()),
        trace_sender: None,
    };
    let raw = serde_json::to_vec(&order).unwrap();
    publish(&dir.join("order.json"), &raw).unwrap();
    let key = [53; 32];
    let mut mac = Hmac::<sha2::Sha256>::new_from_slice(&key).unwrap();
    mac.update(&raw);
    let mut child = Command::new("/usr/bin/systemd-run")
        .args([
            "--user",
            "--scope",
            "--collect",
            "--quiet",
            &format!("--unit=generation-supervisor-212-{}.scope", id.simple()),
            "--property=TasksMax=4096",
            "--property=MemoryMax=268435456",
            "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=30",
            "--",
            BIN,
            "executor",
        ])
        .arg(&dir)
        .stdin(Stdio::piped())
        .spawn()
        .unwrap();
    let mut stdin = child.stdin.take().unwrap();
    stdin.write_all(&key).unwrap();
    stdin.write_all(&mac.finalize().into_bytes()).unwrap();
    drop(stdin);
    assert!(child.wait().unwrap().success());
    for _ in 0..50 {
        match order.check().unwrap() {
            Check::Closed(r) => {
                assert!(r.error.unwrap().contains("runtime gap"));
                assert!(!r.safe);
                return;
            }
            Check::Running(..) | Check::DrainPending => thread::sleep(Duration::from_millis(50)),
            x => panic!("{x:?}"),
        }
    }
    panic!("scope did not drain")
}

#[test]
fn release_scaffold_is_bound_and_disabled() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("campaign");
    let init = invoke(&path, &["init", "--range", "251-254"])
        .output()
        .unwrap();
    assert!(init.status.success());
    let campaign: Campaign = serde_json::from_slice(&init.stdout).unwrap();
    let config = root.path().join("review.json");
    let template = invoke(&path, &["template"]).output().unwrap();
    assert!(template.status.success());
    fs::write(&config, template.stdout).unwrap();
    let render = |rev: &str| {
        invoke(
            &path,
            &[
                "release-template",
                "--config",
                config.to_str().unwrap(),
                "--revision",
                rev,
            ],
        )
        .output()
        .unwrap()
    };
    assert!(!render("HEAD").status.success());
    let result = render(&"b".repeat(40));
    assert!(
        result.status.success(),
        "{:?}",
        String::from_utf8_lossy(&result.stderr)
    );
    let r: generation_supervisor::engine::Release = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(r.campaign, campaign.id);
    assert_eq!(r.boot, boot().unwrap());
    assert_eq!(r.node, campaign.node);
    assert_eq!(
        r.scratch_cleanup_prefix,
        Some("generation-supervisor-scratch/".to_owned())
    );
    assert_eq!(r.exclusive.into_iter().collect::<Vec<_>>(), [253]);
    assert!(!r.prior_writer_drained && !r.conditional_writes_verified);
    assert_eq!(r.valid_until, 0);
    assert!(r.transfers.is_empty());
}

#[test]
fn moving_campaign_service_pins_identity_and_preserves_pause() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path().join("private state");
    let init = || {
        let out = invoke(&dir, &["init", "--range", "1001-tip"])
            .output()
            .unwrap();
        assert!(out.status.success(), "{:?}", out.stderr);
        serde_json::from_slice::<Value>(&out.stdout).unwrap()
    };
    let campaign = init();
    assert_eq!(campaign["track_tip"], true);
    assert_eq!(campaign["first"], 1001);
    assert_eq!(campaign, init());
    for other in ["1001-1001", "1002-tip"] {
        assert!(
            !invoke(&dir, &["init", "--range", other])
                .output()
                .unwrap()
                .status
                .success()
        );
    }
    let service = invoke(&dir, &["service", "print"]).output().unwrap();
    assert!(service.status.success(), "{:?}", service.stderr);
    let text = String::from_utf8(service.stdout).unwrap();
    let start = text.lines().find(|s| s.starts_with("ExecStart=")).unwrap();
    for value in [
        "--headless",
        "--listen",
        "--follow",
        "--campaign",
        campaign["id"].as_str().unwrap(),
        dir.to_str().unwrap(),
    ] {
        assert!(start.contains(&format!("\"{value}\"")), "{start}");
    }
    assert!(!start.contains("--resume") && !start.contains("--range"));
    for option in ["--resume", "--range=1001-1002"] {
        assert!(
            !invoke(&dir, &["service", "print", "--", option])
                .output()
                .unwrap()
                .status
                .success()
        );
    }
    let tip = invoke(&dir, &["tip"]).output().unwrap();
    assert!(tip.status.success());
    let view = serde_json::from_slice::<Value>(&tip.stdout).unwrap();
    assert_eq!(view["campaign"], campaign["id"]);
    assert_eq!(view["range"], "1001-tip");
    assert_eq!(view["paused"], true);
    assert_eq!(view["epochs"][0]["trust"], "pending");
    assert_eq!(view["epochs"][0]["landed"], false);
}

#[test]
fn check_personal_login_before_handover() -> anyhow::Result<()> {
    use serde_json::json;
    use std::os::unix::fs::PermissionsExt;
    let tmp = tempfile::tempdir()?;
    let root = tmp.path();
    let path = root.join("campaign");
    let db = State::open(
        &path,
        Some(Campaign::new(node()?, 233, 233, root.join("artifacts"))?),
        true,
    )?;
    let generation = db.generation;
    let sdk = root.join("sdk");
    fs::create_dir(&sdk)?;
    fs::set_permissions(&sdk, fs::Permissions::from_mode(0o700))?;
    let gcloud = root.join("gcloud");
    fs::write(
        &gcloud,
        r##"#!/bin/sh
set -eu
case "$*" in
  "--quiet config list "*) echo '{"core":{"account":"fixture@example.org"}}' ;;
  "--quiet auth list "*) echo '[{"account":"fixture@example.org","status":"ACTIVE"}]' ;;
  "--quiet --account=fixture@example.org storage objects describe "*"#1634136853781030 --raw --format=json(bucket,name,generation,id,size,crc32c,md5Hash)")
    if [ ! -f "$CLOUDSDK_CONFIG/reply" ]; then echo 'reauth required: private-detail' >&2; exit 1; fi
    cat "$CLOUDSDK_CONFIG/reply" ;;
  *) exit 12 ;;
esac
"##,
    )?;
    fs::set_permissions(&gcloud, fs::Permissions::from_mode(0o500))?;
    let manifest = root.join("manifest.json");
    fs::write(&manifest, include_bytes!("fixtures/preflight-233-301.json"))?;
    let image = json!({"path":root.join("image"),"sha256":"1".repeat(64)});
    let cfg = json!({"root":root.join("replay"), "node":image, "workers":{"solana-v1.7.15":image},
        "manifests":{manifest.to_str().unwrap():"sha256:3f0e03105ba1e6b166091d3519e1aea1f432d81e51044c3a35f49fb3e8991970"},
        "genesis":root.join("genesis"), "threads":4});
    let template = root.join("template.json");
    fs::write(&template, serde_json::to_vec(&json!({"replay": cfg}))?)?;
    let parsed: generation_supervisor::replay::ReplayTemplate = serde_json::from_value(cfg)?;
    let s = parsed.expand(233, 233)?.pop().unwrap().snapshot;
    let run = |probe: bool| {
        let mut cmd = invoke(&path, &["setup", "--template"]);
        cmd.arg(&template)
            .args(["--epoch", "233", "--gcloud"])
            .arg(&gcloud)
            .arg("--sdk-config")
            .arg(&sdk)
            .env("HOME", root);
        if probe {
            cmd.arg("--check-only");
        }
        cmd.output().unwrap()
    };
    let failed = run(true);
    let error = String::from_utf8_lossy(&failed.stderr);
    assert!(
        !failed.status.success()
            && error.contains("sign-in required")
            && !error.contains("private-detail"),
        "{error}"
    );
    let mut meta = json!({"bucket":s.bucket,"name":s.name,"generation":s.generation,"size":s.size,
        "id":format!("{}/{}/{}",s.bucket,s.name,s.generation),"crc32c":s.crc32c,"md5Hash":s.md5_hash});
    let reply = sdk.join("reply");
    fs::write(&reply, serde_json::to_vec(&meta)?)?;
    let good = run(true);
    assert!(
        good.status.success(),
        "{}",
        String::from_utf8_lossy(&good.stderr)
    );
    assert!(String::from_utf8_lossy(&good.stdout).contains("No enrollment saved"));
    assert!(!run(false).status.success());
    assert_eq!(get::<i64>(&db.conn, "generation")?, Some(generation));
    assert!(get::<Value>(&db.conn, "gcloud")?.is_none());
    meta["generation"] = json!("123");
    fs::write(&reply, serde_json::to_vec(&meta)?)?;
    assert!(!run(true).status.success());
    put(&db.conn, "pause", &false)?;
    assert!(String::from_utf8_lossy(&run(true).stderr).contains("idle, paused shadow"));
    put(&db.conn, "pause", &true)?;
    drop(db);
    meta["generation"] = json!(s.generation);
    fs::write(&reply, serde_json::to_vec(&meta)?)?;
    assert!(run(false).status.success());
    let enrolled = State::open(&path, None, false)?;
    assert_eq!(enrolled.generation, generation + 1);
    assert!(get::<Value>(&enrolled.conn, "gcloud")?.is_some());
    assert!(!run(true).status.success());
    Ok(())
}
