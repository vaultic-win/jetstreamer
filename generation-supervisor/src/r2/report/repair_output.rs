//! Measure a closed production attempt while its repair ticket is parked.
//! The caller authenticates the failed order, terminal result and drain.
use super::*;
use crate::executor::{self, Progress};

// The PID in the historical cohort path belongs to the original node. A
// guardian's own checksum progress cannot identify that node, even after exit.
fn replay_child(order: &Order, failure: &Value) -> Result<Option<(u32, u64)>> {
    #[derive(Deserialize)]
    struct Drain {
        id: Uuid,
        epoch: u64,
        owner: Owner,
        physically_drained: bool,
        result_sha256: String,
        exit: Option<i32>,
    }
    private_dir(&order.dir)?;
    let drain: Drain = executor::read(&order.dir.join("drain.json"))?;
    let owner = drain.owner;
    // claim() checked this terminal against the effect and the ticket clock.
    let terminal = Bound {
        path: order.dir.join("result.json"),
        sha256: drain.result_sha256,
    };
    let result: executor::ResultFile = serde_json::from_slice(&terminal.read()?)?;
    ensure!(
        drain.id == order.id
            && drain.epoch == order.plan.epoch
            && drain.physically_drained
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.unit == order.unit()
            && owner.pid > 1
            && owner.ticks > 0
            && owner.phase == Phase::Warmup.name()
            && owner.matched
            && !owner.remote
            && result.owner == owner
            && result.id == order.id
            && result.spec_sha256 == order.digest()?
            && result.exit == drain.exit
            && result.exit != Some(0)
            && !result.safe
            && result.result.is_null()
            && order.issued <= owner.observed
            && (owner.observed..=state::now()).contains(&result.observed),
        "wrong closed production replay"
    );
    let path = order.dir.join("progress.json");
    if missing(&path)? {
        // Dispatch resets the sample. The guardian must finish its snapshot
        // check and install genesis.bin before it can start the node.
        ensure!(
            failure["sample"] == json!(state::Sample::default())
                && result.exit.is_none()
                && result.replay_failure.is_none()
                && result.error.is_some()
                && missing(&order.plan.output_dir().join("genesis.bin"))?
                && missing(&order.plan.archive_path())?,
            "missing progress after replay entry"
        );
        return Ok(None);
    }
    let file = open_file(&path)?;
    let m = file.metadata()?;
    ensure!(
        m.uid() == unsafe { libc::geteuid() } && m.mode() & 0o077 == 0 && m.len() < 16 << 20,
        "untrusted replay progress"
    );
    let p: Progress = serde_json::from_reader(file.take(m.len() + 1))?;
    // finished() parsed the guardian sample before issue() wrote it back
    // to JSON. Compare rates after the same round trip as the evidence.
    let recorded: Value = serde_json::from_slice(&serde_json::to_vec(&p.sample)?)?;
    ensure!(
        failure["sample"] == recorded && (owner.observed..=result.observed).contains(&p.sample.at),
        "progress differs from the closed failure sample"
    );
    if let Some(scan) = p.sample.local_scan {
        // Only the original guardian can report a bootstrap read. Keep the
        // preceding publication until a production child can be identified.
        let bootstrap = state::Sample {
            at: p.sample.at,
            local_scan: Some(scan),
            ..Default::default()
        };
        ensure!(
            p.child == owner.pid
                && p.child_ticks == owner.ticks
                && p.exe == Path::new(&owner.exe)
                && p.phase == Phase::Warmup
                && scan.archive.is_none()
                && scan.total == order.plan.snapshot.size
                && scan.total > 0
                && scan.read <= scan.total
                && (owner.observed..=p.sample.at).contains(&scan.since)
                && p.sample == bootstrap,
            "invalid guardian bootstrap checksum"
        );
        return Ok(None);
    }
    ensure!(
        p.child > 1
            && p.child != owner.pid
            && p.child_ticks > 0
            && p.exe == order.replay_node()?.path
            && matches!(p.phase, Phase::Warmup | Phase::Generate),
        "missing original production child for repair measurement"
    );
    Ok(Some((p.child, p.child_ticks)))
}

pub(super) fn measure(
    db: &State,
    e: &Epoch,
    order: &Order,
    failure: &Value,
) -> Result<Option<Measurement>> {
    ensure!(
        e.phase == Phase::Repair
            && e.operation.is_none()
            && e.owner.is_none()
            && !e.held
            && !e.imported
            && e.landed.is_none()
            && e.attempt > 0
            && e.attempt == order.attempt
            && e.epoch == order.plan.epoch
            && order.node == db.config.node
            && order.dir == db.dir.join("ops").join(order.id.to_string())
            && order.plan.root
                == db
                    .dir
                    .join("attempts")
                    .join(format!("{}-{}", e.epoch, e.attempt))
            && order.plan.storage.is_some()
            && e.artifacts.len() == 3,
        "repair measurement requires the original idle attempt"
    );
    let store = match Store::open(
        &db.conn,
        &db.config.node,
        &db.config.root,
        db.generation.try_into()?,
    ) {
        Ok(store) => store,
        Err(err)
            if err.to_string() == "storage root already owned"
                && err
                    .downcast_ref::<std::io::Error>()
                    .is_some_and(|io| io.kind() == std::io::ErrorKind::WouldBlock) =>
        {
            return Ok(None);
        }
        Err(err) => return Err(err),
    };
    let id = e.artifacts[2];
    let output = store.attempt_path(id, Kind::Archive, e)?;
    private_dir(&order.plan.root)?;
    private_dir(&output)?;
    ensure!(
        output == order.plan.output_dir()
            && store.recorded_path(e.artifacts[0])? == order.plan.snapshot_dir()
            && store.recorded_path(e.artifacts[1])? == order.plan.cache_path(),
        "wrong production artifacts for repair"
    );

    // Only a finished, order-bound reclamation allows a formerly pinned
    // partial JET to disappear. Recheck physical absence on every sample.
    if e.epoch >= 1000
        && matches!(order.action, Action::Replay)
        && let Some(disposal) = crate::engine::retirement::automatic::completed(&db.conn, order)?
    {
        let summary = disposal.summary();
        ensure!(
            summary["archive"] == json!(id)
                && summary["cache"] == json!(e.artifacts[1])
                && missing(&order.plan.archive_path())?
                && store.path(id)? == output,
            "changed disposed replay"
        );
        return Ok(Some((0, None)));
    }

    // Reuse the normal output and seal checks for the production phase. A
    // diagnostic publication retained the private production inode in file,
    // but its byte count described a different archive in the scratch copy.
    let mut production = e.clone();
    production.phase = order.action.initial();
    let diagnostic = production.status.take_if(|s| s["diagnostic"].is_object());
    let sample = match &order.action {
        Action::Replay => {
            let Some(child) = replay_child(order, failure)? else {
                return Ok(None);
            };
            let sample = sample_replay(db, &store, &production, id, order, child.0)?
                .context("closed replay output moved")?;
            ensure!(
                replay_child(order, failure)? == Some(child),
                "replay child changed"
            );
            sample
        }
        Action::Probe(_) | Action::Download(..) => sample_output(db, &production, id, &output)?,
        Action::Deliver {
            plan,
            verify: false,
            ..
        } => {
            let sealed =
                state::get::<crate::replay::Archive>(&db.conn, &format!("archive:{}", e.epoch))?
                    .context("missing producer closure for repair")?;
            ensure!(
                plan.epoch == e.epoch
                    && plan.delivery.epoch == e.epoch
                    && plan.delivery.directory == output
                    && plan.operation_id == order.id.to_string()
                    && plan.attempt_id == format!("{}-{}", e.epoch, e.attempt)
                    && plan.generation == u64::try_from(order.generation)?
                    && plan.archive_sha256 == sealed.sha256
                    && plan.archive_length == e.archive_bytes
                    && e.archive_bytes > 0,
                "different delivery archive"
            );
            sample_output(db, &production, id, &output)?
        }
        _ => bail!("no production output for this repair order"),
    };
    if let Some(last) = diagnostic
        && last["origin_attempt"] == e.attempt
        && !last["file"].is_null()
    {
        ensure!(
            sample.1.as_ref() == Some(&last["file"]),
            "production archive changed during diagnostic"
        );
    }
    ensure!(store.path(id)? == output, "managed repair output moved");
    Ok(Some(sample))
}

#[cfg(test)]
pub(super) mod tests {
    use super::*;
    use crate::{
        r2::tests::{dest, tmp},
        replay,
    };

    fn close(order: &Order, result: &executor::ResultFile) -> Result<()> {
        let raw = serde_json::to_vec(result)?;
        let drain = json!({"id":order.id, "epoch":order.plan.epoch,
            "owner":result.owner, "physically_drained":true,
            "exit":result.exit,"result_sha256":state::sha(&raw)});
        state::publish(&order.dir.join("result.json"), &raw)?;
        state::publish(&order.dir.join("drain.json"), &serde_json::to_vec(&drain)?)?;
        Ok(())
    }

    pub(in crate::r2::report) fn fixture(root: &Path) -> Result<(State, Epoch, Order)> {
        let db = super::super::tests::controller(root, "source")?;
        let mut e = db.epoch(253)?;
        e.phase = Phase::Repair;
        e.attempt = 1;
        let mut plan = replay::tests::single_epoch(root, e.epoch)
            .expand(e.epoch, e.epoch)?
            .pop()
            .unwrap();
        plan.root = db.dir.join("attempts/253-1");
        state::private(&plan.root)?;
        {
            let s = Store::open(
                &db.conn,
                "source",
                &db.config.root,
                db.generation.try_into()?,
            )?;
            for kind in [Kind::Snapshot, Kind::Cache, Kind::Archive] {
                let id = s.allocate_epoch(e.epoch, kind, "e253-a1")?;
                s.begin(id)?;
                e.artifacts.push(id);
            }
            plan.storage = Some(replay::StorageDirs {
                snapshot: s.path(e.artifacts[0])?,
                cache: s.path(e.artifacts[1])?,
                output: s.path(e.artifacts[2])?,
            });
        }
        let id = Uuid::new_v4();
        let order = Order {
            id,
            system_scope: None,
            host_ram_floor: None,
            generation: db.generation,
            attempt: e.attempt,
            plan,
            action: Action::Replay,
            node: db.config.node.clone(),
            boot: Uuid::new_v4().to_string(),
            dir: db.dir.join("ops").join(id.to_string()),
            issued: state::now() - 7200,
            cpus: vec![0],
            memory: 10,
            runtime: 1,
            disk_floor: 1,
            budget: 10,
            image: state::sha("fixture"),
            trace_sender: None,
        };
        let owner = Owner {
            host: order.node.clone(),
            boot: order.boot.clone(),
            iid: id.simple().to_string(),
            unit: order.unit(),
            pid: 100,
            ticks: 2,
            cgroup: "test".into(),
            exe: "guardian".into(),
            ram: 10,
            cpus: "0".into(),
            phase: Phase::Warmup.name().into(),
            observed: order.issued,
            matched: true,
            remote: false,
        };
        state::private(&order.dir)?;
        close(
            &order,
            &executor::ResultFile {
                id,
                owner,
                spec_sha256: order.digest()?,
                exit: Some(1),
                safe: false,
                result: Value::Null,
                replay_failure: None,
                bootstrap_parts: None,
                error: Some("failed".into()),
                observed: order.issued + 60,
            },
        )?;
        let progress = Progress {
            phase: Phase::Warmup,
            sample: state::Sample {
                at: order.issued,
                ..Default::default()
            },
            child: 123,
            child_ticks: 4,
            exe: order.plan.node.path.clone(),
        };
        state::publish(
            &order.dir.join("progress.json"),
            &serde_json::to_vec(&progress)?,
        )?;
        e.sample = progress.sample;
        Ok((db, e, order))
    }

    #[test]
    fn staged_production_output_survives_an_unrelated_diagnostic_size() -> Result<()> {
        let root = tmp();
        let (db, mut e, order) = fixture(root.path())?;
        let failure = json!({"sample":e.sample});
        let run = order
            .plan
            .cohort_root()?
            .join(format!("run-123-{}000000000", order.issued));
        let archives = run.join("archives");
        state::private(&archives)?;
        let marker = json!({"schema":"jetstreamer-root-cohort-run-v1","status":"running-private",
            "start_epoch":253,"end_epoch":253,"manifest_fingerprint":order.plan.manifest_fingerprint});
        state::publish(
            &run.join("cohort-state.json"),
            &serde_json::to_vec(&marker)?,
        )?;
        let jet = archives.join("epoch-253.jet");
        assert_eq!(measure(&db, &e, &order, &failure)?, Some((0, None)));
        fs::write(&jet, b"JET")?;
        let observed = measure(&db, &e, &order, &failure)?.unwrap();
        assert_eq!(observed.0, 3);
        let pin = observed.1.as_ref().unwrap();
        assert_eq!(pin["artifact"], json!(e.artifacts[2]));
        e.status = Some(json!({"origin_attempt":1,"file":pin,
            "diagnostic":{"file":{"inode":99}},"payload":{"jet_size_bytes":9000}}));
        let original = e.clone();
        assert_eq!(measure(&db, &e, &order, &failure)?, Some(observed.clone()));
        assert_eq!(e, original);
        fs::write(order.plan.archive_path(), b"other")?;
        assert!(measure(&db, &e, &order, &failure).is_err());
        fs::remove_file(order.plan.archive_path())?;
        fs::rename(&jet, order.plan.archive_path())?;
        assert_eq!(measure(&db, &e, &order, &failure)?, Some(observed));
        e.status
            .as_mut()
            .unwrap()
            .as_object_mut()
            .unwrap()
            .remove("diagnostic");
        assert!(measure(&db, &e, &order, &failure).is_err());
        e = original;
        fs::rename(order.plan.archive_path(), archives.join("previous"))?;
        assert!(measure(&db, &e, &order, &failure).is_err());
        fs::write(&jet, b"JET")?;
        assert!(measure(&db, &e, &order, &failure).is_err());
        Ok(())
    }

    #[test]
    fn contention_defers_and_changed_child_proof_fails() -> Result<()> {
        let root = tmp();
        let (db, e, mut order) = fixture(root.path())?;
        let failure = json!({"sample":e.sample});
        let lock = Store::open(
            &db.conn,
            "source",
            &db.config.root,
            db.generation.try_into()?,
        )?;
        assert_eq!(measure(&db, &e, &order, &failure)?, None);
        drop(lock);
        let progress = order.dir.join("progress.json");
        let original: Progress = executor::read(&progress)?;
        for change in 0..6 {
            let mut p = original.clone();
            match change {
                0 => p.exe = "/foreign".into(),
                1 => p.child = 100,
                2 => p.child_ticks = 0,
                3 => p.sample.at -= 1,
                4 => p.phase = Phase::Repair,
                _ => p.child = 1,
            }
            fs::write(&progress, serde_json::to_vec(&p)?)?;
            assert!(measure(&db, &e, &order, &failure).is_err());
        }
        fs::remove_file(progress)?;
        assert!(measure(&db, &e, &order, &failure).is_err());
        for action in [
            Action::Probe(replay::tests::login()),
            Action::Download(replay::tests::login(), Value::Null),
        ] {
            order.action = action;
            assert_eq!(measure(&db, &e, &order, &failure)?, Some((0, None)));
            fs::write(order.plan.archive_path(), b"unexpected")?;
            assert!(measure(&db, &e, &order, &failure).is_err());
            fs::remove_file(order.plan.archive_path())?;
        }
        order.attempt += 1;
        assert!(measure(&db, &e, &order, &failure).is_err());
        Ok(())
    }

    #[test]
    fn progress_must_match_the_failure_and_the_terminal_clock() -> Result<()> {
        let root = tmp();
        let (db, mut e, order) = fixture(root.path())?;
        let path = order.dir.join("progress.json");
        let mut p: Progress = executor::read(&path)?;
        let result: executor::ResultFile = executor::read(&order.dir.join("result.json"))?;
        let original = json!({"sample":p.sample});
        // A later diagnostic may already have replaced the displayed sample.
        e.sample.tx = Some(999);
        assert_eq!(measure(&db, &e, &order, &original)?, Some((0, None)));
        assert!(measure(&db, &e, &order, &json!({"sample":e.sample})).is_err());
        assert!(measure(&db, &e, &order, &json!({})).is_err());
        p.sample.resident += 1;
        fs::write(&path, serde_json::to_vec(&p)?)?;
        assert!(measure(&db, &e, &order, &original).is_err());
        for at in [result.owner.observed - 1, result.observed + 1] {
            p.sample.at = at;
            fs::write(&path, serde_json::to_vec(&p)?)?;
            assert!(measure(&db, &e, &order, &json!({"sample":p.sample})).is_err());
        }
        p.sample.at = result.observed;
        p.sample.tps = Some(1.0 / 3.0);
        fs::write(&path, serde_json::to_vec(&p)?)?;
        let closed: Progress = executor::read(&path)?;
        let last: Value =
            serde_json::from_slice(&serde_json::to_vec(&json!({"sample":closed.sample}))?)?;
        assert_eq!(measure(&db, &e, &order, &last)?, Some((0, None)));
        let mut changed = result;
        changed.observed += 1;
        fs::write(order.dir.join("result.json"), serde_json::to_vec(&changed)?)?;
        assert!(measure(&db, &e, &order, &last).is_err());
        Ok(())
    }

    #[test]
    fn guardian_snapshot_read_defers_without_impersonating_the_node() -> Result<()> {
        let root = tmp();
        let (db, e, order) = fixture(root.path())?;
        let path = order.dir.join("progress.json");
        let result: executor::ResultFile = executor::read(&order.dir.join("result.json"))?;
        let scan = state::LocalScan {
            archive: None,
            read: 0,
            total: order.plan.snapshot.size,
            since: result.owner.observed,
        };
        let progress = Progress {
            phase: Phase::Warmup,
            child: result.owner.pid,
            child_ticks: result.owner.ticks,
            exe: result.owner.exe.into(),
            sample: state::Sample {
                local_scan: Some(scan),
                at: result.observed,
                ..Default::default()
            },
        };
        fs::write(&path, serde_json::to_vec(&progress)?)?;
        let failure = json!({"sample":progress.sample});
        assert_eq!(measure(&db, &e, &order, &failure)?, None);
        for change in 0..9 {
            let mut p = progress.clone();
            let read = p.sample.local_scan.as_mut().unwrap();
            match change {
                0 => p.phase = Phase::Generate,
                1 => p.child += 1,
                2 => p.child_ticks += 1,
                3 => p.exe = order.plan.node.path.clone(),
                4 => read.archive = Some(e.epoch),
                5 => read.read = read.total + 1,
                6 => read.total += 1,
                7 => read.since -= 1,
                _ => p.sample.slot = Some(123),
            }
            fs::write(&path, serde_json::to_vec(&p)?)?;
            assert!(measure(&db, &e, &order, &json!({"sample":p.sample})).is_err());
        }
        Ok(())
    }

    #[test]
    fn absent_progress_needs_an_empty_pre_entry_attempt() -> Result<()> {
        let root = tmp();
        let (db, e, order) = fixture(root.path())?;
        let mut result: executor::ResultFile = executor::read(&order.dir.join("result.json"))?;
        fs::remove_file(order.dir.join("progress.json"))?;
        let failure = json!({"sample":state::Sample::default()});
        assert!(measure(&db, &e, &order, &failure).is_err());
        result.exit = None;
        fs::remove_file(order.dir.join("result.json"))?;
        fs::remove_file(order.dir.join("drain.json"))?;
        close(&order, &result)?;
        assert_eq!(measure(&db, &e, &order, &failure)?, None);
        assert!(measure(&db, &e, &order, &json!({"sample":e.sample})).is_err());
        for path in [
            order.plan.archive_path(),
            order.plan.output_dir().join("genesis.bin"),
        ] {
            fs::write(&path, b"unexpected")?;
            assert!(measure(&db, &e, &order, &failure).is_err());
            fs::remove_file(path)?;
        }
        Ok(())
    }

    #[test]
    fn failed_delivery_requires_the_same_sealed_archive() -> Result<()> {
        let root = tmp();
        let (db, mut e, mut order) = fixture(root.path())?;
        let failure = json!({"sample":e.sample});
        let path = order.plan.archive_path();
        fs::write(&path, b"JET")?;
        e.archive_bytes = 3;
        let seal = replay::Archive {
            epoch: e.epoch,
            path: path.clone(),
            bytes: 3,
            sha256: state::sha("JET"),
            identity: (&path.symlink_metadata()?).into(),
            transaction_id: "test".into(),
            receipt: order.plan.node.clone(),
            terminal_slot: 1,
            terminal_blockhash: "test".into(),
            manifest_fingerprint: order.plan.manifest_fingerprint.clone(),
        };
        let publisher = Bound {
            path: root.path().join("publisher"),
            sha256: state::sha("publisher"),
        };
        let delivery = Delivery {
            epoch: e.epoch,
            directory: order.plan.output_dir(),
            receipt_directory: order.dir.join("receipts"),
            reader_plan: publisher.clone(),
            part_size_mib: 64,
            concurrency: 8,
        };
        order.action = Action::Deliver {
            plan: Box::new(SupervisorPlan {
                epoch: e.epoch,
                attempt_id: "253-1".into(),
                operation_id: order.id.to_string(),
                generation: order.generation.try_into()?,
                destination: dest(),
                delivery,
                archive_sha256: seal.sha256.clone(),
                archive_length: seal.bytes,
                staged_etag: None,
                replace_archive: None,
                uploader_sha256: publisher.sha256.clone(),
            }),
            publisher,
            verify: false,
        };
        assert!(measure(&db, &e, &order, &failure).is_err());
        state::put(&db.conn, "archive:253", &seal)?;
        assert_eq!(measure(&db, &e, &order, &failure)?.unwrap().0, 3);
        fs::rename(&path, path.with_extension("previous"))?;
        fs::write(&path, b"JET")?;
        assert!(measure(&db, &e, &order, &failure).is_err());
        Ok(())
    }
}
