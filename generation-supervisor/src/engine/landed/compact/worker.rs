//! A compact landing by itself says nothing about the executable. Keep a
//! separate digest-only witness when the original grant and both production
//! guardians can still be compared, before this transaction prunes them.
use super::*;
use replay::WorkerRepair;

const KIND: &str = "worker_landing_verified";

fn key(n: u64) -> String {
    format!("worker-landing:{n}")
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Receipt {
    campaign: Uuid,
    epoch: u64,
    attempt: u64,
    landing: String,
    repair: String,
    retry: String,
    dispatch: String,
    replay_order: String,
    replay_drain: String,
    batch: String,
    archive: String,
    delivery_order: String,
    delivery_drain: String,
}

impl Receipt {
    fn marker(&self) -> Result<Value> {
        Ok(
            json!({"epoch":self.epoch, "landing":self.landing, "digest":sha(serde_json::to_vec(self)?)}),
        )
    }
}

// Reading the current enrollment alone must never qualify an old landing.
// The caller independently checks the live destination, inventory and policy.
pub(in crate::engine) fn donor(
    db: &State,
    n: u64,
    fix: &WorkerRepair,
    landing: &str,
) -> Result<Option<String>> {
    let c = &db.conn;
    let record = get::<Receipt>(c, &key(n))?;
    let (count, event): (u64, Option<String>) = c.query_row(
        "SELECT count(*),max(data) FROM events WHERE epoch IS NULL
          AND kind=? AND json_extract(data,'$.epoch')=?",
        params![KIND, n],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let Some(proof) = record else {
        ensure!(count == 0, "missing worker landing receipt");
        return Ok(None);
    };
    fix.validate(n, &fix.base_worker_sha256)?;
    let stored: String = c.query_row("SELECT proof FROM landings WHERE epoch=?", [n], |r| {
        r.get(0)
    })?;
    let compact: Value = serde_json::from_str(&stored)?;
    decode(c, n, &compact)?;
    let marker = proof.marker()?;
    ensure!(
        compact["digest"] == landing
            && proof.campaign == db.config.id
            && proof.epoch == n
            && proof.attempt > 1
            && proof.landing == landing
            && proof.repair == sha(serde_json::to_vec(fix)?)
            && proof.replay_order != proof.delivery_order
            && proof.replay_drain != proof.delivery_drain
            && [
                &proof.retry,
                &proof.dispatch,
                &proof.replay_order,
                &proof.replay_drain,
                &proof.batch,
                &proof.archive,
                &proof.delivery_order,
                &proof.delivery_drain,
            ]
            .iter()
            .all(|hash| repair::digest(hash, 64))
            && count == 1
            && event == Some(marker.to_string()),
        "worker landing receipt changed"
    );
    Ok(Some(sha(serde_json::to_vec(&proof)?)))
}

pub(super) struct Candidate {
    cfg: Config,
    release: Release,
    plan: ReplayPlan,
    dispatch: String,
    file: File,
    stamp: replay::Identity,
}

pub(super) fn prepare(permit: &Permit<'_>) -> Result<Option<Candidate>> {
    let n = permit.archive.epoch;
    if n >= 1000 || replay::runtime(n)? != "solana-v1.8.11" {
        return Ok(None);
    }
    let Some(authority) = permit.authority else {
        return Ok(None);
    };
    let release = permit.release()?;
    if !release
        .trace_sender
        .as_ref()
        .is_some_and(|s| s.worker_repairs.contains_key(&n))
    {
        return Ok(None);
    }
    measure(n, authority.config()?, release).map(Some)
}

// Compaction prunes the source documents. Preserve a bounded explanation
// without copying paths or errors from those documents into global events.
pub(super) fn unavailable(c: &Connection, n: u64, landing: &str, stage: &str) -> Result<()> {
    ensure!(!c.is_autocommit(), "worker evidence outside compaction");
    event(
        c,
        None,
        "worker_landing_unavailable",
        &json!({"epoch":n, "landing":landing, "stage":stage}),
    )
}

fn measure(n: u64, cfg: Config, release: Release) -> Result<Candidate> {
    let sender = release
        .trace_sender
        .as_ref()
        .context("missing production sender")?;
    let fix = sender
        .worker_repairs
        .get(&n)
        .context("no enrolled repair")?;
    sender.validate(&cfg.replay)?;
    let plan = cfg.plan(n)?;
    sender.verify_plan(&plan)?;
    let dispatch = repair::dispatch_scope(&cfg, &plan, &release.source_revision, Some(sender))?;
    let file = fix.worker.open_executable()?;
    let stamp = replay::Identity::from(&file.metadata()?);
    Ok(Candidate {
        cfg,
        release,
        plan,
        dispatch,
        file,
        stamp,
    })
}

fn evidence_body(c: &Connection, n: u64, kind: &str, hash: &str) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![n, kind, hash],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == hash, "changed {kind} receipt");
    Ok(serde_json::from_str(&raw)?)
}

// The guardian directories are already gone. Replay only their journaled
// order, result and physical drain against the corresponding effect.
struct Closed {
    order: Order,
    result: ResultFile,
    drain: String,
    dispatched: u64,
}

fn closed(db: &State, e: &Epoch, id: Uuid, phase: Phase) -> Result<Closed> {
    let c = &db.conn;
    let n = e.epoch;
    let order = effect(db, id)?;
    let tag = json!(phase);
    let (spec, raw): (String, String) = c.query_row(
        "SELECT spec,result FROM effects WHERE epoch=? AND id=? AND kind=? AND generation=? AND started=?",
        params![n,id.to_string(),tag.as_str(),order.generation,order.issued],
        |r| Ok((r.get(0)?,r.get(1)?)))?;
    let result: ResultFile = serde_json::from_str(&raw)?;
    let hash = get::<String>(c, &format!("operation_retired:{id}"))?
        .context("missing retired operation")?;
    let saved = evidence_body(c, n, "operation_archive", &hash)?;
    let files = &saved["files"];
    let drain = files["drain.json"]
        .as_str()
        .context("missing archived drain")?;
    let proof = json!({"id":id,"epoch":n,"owner":result.owner,"exit":0,
        "physically_drained":true,"result_sha256":sha(&raw)});
    ensure!(
        !id.is_nil()
            && order.plan.epoch == n
            && order.attempt == e.attempt
            && order.node == db.config.node
            && (1..=db.generation).contains(&order.generation)
            && order.action.initial() == phase
            && order.digest()? == sha(&spec)
            && !result.owner.remote
            && result.owner.matched
            && result.owner.host == order.node
            && result.owner.boot == order.boot
            && result.owner.unit == order.unit()
            && order.matches_group(&result.owner.cgroup)
            && result.id == id
            && result.spec_sha256 == sha(&spec)
            && result.safe
            && result.exit == Some(0)
            && result.error.is_none()
            && result.replay_failure.is_none()
            && result.bootstrap_parts.is_none()
            && saved["path"] == json!(order.dir)
            && files["order.json"] == spec
            && files["result.json"] == raw
            && files["owner.json"] == serde_json::to_string(&result.owner)?
            && serde_json::to_string(&proof)? == drain
            && retirement::has_proof(c, n, "drain", &sha(drain), drain)?,
        "inconsistent retired {phase:?} operation"
    );
    let dispatched = c.query_row(
        "SELECT min(seq) FROM events WHERE epoch=? AND kind='dispatched'
         AND json_extract(data,'$.op')=? AND json_extract(data,'$.attempt')=?
         AND json_extract(data,'$.phase')=? HAVING count(*)=1",
        params![n, id.to_string(), e.attempt, tag.as_str()],
        |r| r.get(0),
    )?;
    Ok(Closed {
        order,
        result,
        drain: sha(drain),
        dispatched,
    })
}

fn grant(
    db: &State,
    e: &Epoch,
    candidate: &Candidate,
    fix: &WorkerRepair,
    producer: &Closed,
) -> Result<String> {
    let n = e.epoch;
    let c = &db.conn;
    let prior = e
        .attempt
        .checked_sub(1)
        .filter(|a| *a > 0)
        .context("not a replay retry")?;
    ensure!(
        repair::spent_worker(db, &candidate.cfg, &candidate.release, fix, n)?,
        "unspent repair"
    );
    let record: String = c.query_row(
        "SELECT v FROM settings WHERE k=?",
        [format!("superseded:{n}:{prior}")],
        |r| r.get(0),
    )?;
    let old: Value = serde_json::from_str(&record)?;
    let ids: [Uuid; 3] = serde_json::from_value(old["artifacts"].clone())?;
    let pin = old["retry"]
        .as_str()
        .context("missing supersession grant")?;
    let retry = evidence_body(c, n, "lane_retry", pin)?;
    // spent_worker also recognizes a later release with different limits.
    // Here the actual replay must be the immediate, scoped correction.
    ensure!(
        old["reason"] == repair::RETRY
            && old["epoch"] == n
            && old["attempt"] == prior
            && ids.iter().all(|id| !e.artifacts.contains(id))
            && retirement::has_proof(c, n, "superseded", &sha(&record), &record)?
            && retry["failure"] == fix.failure_sha256
            && retry["attempt"] == prior
            && retry["grant"]["dispatch"] == candidate.dispatch
            && retry["grant"]["worker_repair_sha256"] == sha(serde_json::to_vec(fix)?)
            && c.query_row::<bool, _, _>(
                "SELECT count(*)=1 AND max(seq)<?3 FROM events
                 WHERE epoch=?1 AND kind='lane_retry_verified' AND data=?2",
                params![n, serde_json::to_string(pin)?, producer.dispatched],
                |r| r.get(0)
            )?,
        "wrong replay dispatch"
    );
    Ok(pin.to_owned())
}

fn capture(
    permit: &Permit<'_>,
    e: &Epoch,
    candidate: &Candidate,
    landing: &str,
) -> Result<Receipt> {
    let db = permit.db;
    let c = &db.conn;
    let n = e.epoch;
    let a = &permit.archive;
    ensure!(
        c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=? AND proof=?
             AND json_extract(proof,'$.done') IS NULL)",
            params![n, permit.delivery.to_string()],
            |r| r.get(0)
        )?,
        "original delivery already compacted or changed"
    );
    let sender = candidate
        .release
        .trace_sender
        .as_ref()
        .context("missing trace sender")?;
    let fix = sender
        .worker_repairs
        .get(&n)
        .context("missing worker repair")?;
    let drain =
        get::<String>(c, &format!("cleanup:{n}:{}", e.attempt))?.context("missing replay drain")?;
    let d = evidence_body(c, n, "drain", &drain)?;
    let producer = closed(
        db,
        e,
        serde_json::from_value(d["id"].clone())?,
        Phase::Warmup,
    )?;
    let order = &producer.order;
    let mut expected = candidate.plan.clone();
    expected.root = db.dir.join("attempts").join(format!("{n}-{}", e.attempt));
    let root = db.config.root.join(format!("epoch-{n}"));
    let [snapshot, cache, output]: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    expected.storage = Some(replay::StorageDirs {
        snapshot: root.join(snapshot.to_string()),
        cache: root.join(cache.to_string()),
        output: root.join(output.to_string()),
    });
    let mut batch: replay::Archive = serde_json::from_value(producer.result.result.clone())?;
    batch.receipt.path = order.dir.join("archive-batch.json");
    ensure!(
        matches!(order.action, Action::Replay)
            && order.trace_sender == Some(sender.for_epoch(n))
            && order.plan == expected
            && order.plan.worker == fix.worker
            && order.worker_trace().is_none()
            && producer.drain == drain
            && &batch == a
            && a.path == order.plan.archive_path()
            && a.manifest_fingerprint == order.plan.manifest_fingerprint
            && sha(operations::saved_batch(c, a)?) == a.receipt.sha256,
        "wrong production replay"
    );
    let retry = grant(db, e, candidate, fix, &producer)?;
    let id = delivery::enrolled(c, n, &db.dir, &permit.delivery)?.context("unmanaged delivery")?;
    let winner = closed(db, e, id, Phase::LocalChecks)?;
    let Action::Deliver {
        plan, publisher, ..
    } = &winner.order.action
    else {
        bail!("not a delivery")
    };
    ensure!(
        winner.dispatched > producer.dispatched
            && winner.order.plan == expected
            && winner.order.trace_sender.is_none()
            && winner.result.result == permit.delivery
            && get::<Uuid>(c, &format!("delivery:{n}"))? == Some(id)
            && *publisher == candidate.cfg.uploader
            && plan.uploader_sha256 == publisher.sha256
            && plan.operation_id == id.to_string()
            && plan.attempt_id == format!("{n}-{}", e.attempt)
            && plan.generation == u64::try_from(winner.order.generation)?
            && plan.epoch == n
            && plan.destination == *permit.destination
            && plan.delivery.directory == order.plan.output_dir()
            && plan.archive_length == a.bytes
            && plan.archive_sha256 == a.sha256
            && permit.delivery["archive_sha256"] == a.sha256
            && replay::Identity::from(&candidate.file.metadata()?) == candidate.stamp
            && replay::Identity::from(&fix.worker.path.symlink_metadata()?) == candidate.stamp,
        "changed worker or unrelated delivery"
    );
    Ok(Receipt {
        campaign: db.config.id,
        epoch: n,
        attempt: e.attempt,
        landing: landing.to_owned(),
        repair: sha(serde_json::to_vec(fix)?),
        retry,
        dispatch: candidate.dispatch.clone(),
        replay_order: producer.result.spec_sha256,
        replay_drain: drain,
        batch: a.receipt.sha256.clone(),
        archive: a.sha256.clone(),
        delivery_order: winner.result.spec_sha256,
        delivery_drain: winner.drain,
    })
}

pub(super) fn retain(
    permit: &Permit<'_>,
    e: &Epoch,
    candidate: &Candidate,
    landing: &str,
) -> Result<()> {
    let Ok(proof) = capture(permit, e, candidate, landing) else {
        // Never infer an executable from the current release or inhibit
        // cleanup when any part of the production chain is unavailable.
        return unavailable(&permit.db.conn, e.epoch, landing, "production_records");
    };
    let c = &permit.db.conn;
    ensure!(!c.is_autocommit(), "worker receipt outside compaction");
    c.execute(
        "INSERT INTO settings(k,v) VALUES(?,?)",
        params![key(e.epoch), serde_json::to_string(&proof)?],
    )?;
    event(c, None, KIND, &proof.marker()?)
}

#[cfg(test)]
pub(in crate::engine) mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;
    const N: u64 = 290;

    fn enrollment(db: &State, dir: &Path) -> Result<Candidate> {
        let mut old = db.epoch(N)?;
        old.phase = Phase::Repair;
        old.attempt = 1;
        old.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        let ticket =
            db.transaction(|c| repair::issue(c, &old, Phase::Generate, "worker failure"))?;
        let c = &db.conn;
        let failure: String = c.query_row(
            "SELECT json_extract(request,'$.evidence') FROM tickets WHERE id=?",
            [&ticket],
            |r| r.get(0),
        )?;
        let mut template = replay::tests::single_epoch(dir, N);
        template.reader = Some(template.node.clone());
        let image = dir.join("corrected");
        fs::write(&image, b"corrected")?;
        fs::set_permissions(&image, fs::Permissions::from_mode(0o500))?;
        let fix = WorkerRepair {
            worker: replay::Bound {
                path: image,
                sha256: sha("corrected"),
            },
            base_worker_sha256: template.workers[replay::runtime(N)?].sha256.clone(),
            source_revision: "b".repeat(40),
            ticket_sha256: diagnostic::ticket_digest(db, N, &ticket)?,
            failure_sha256: failure.clone(),
            diagnostic_drain_sha256: sha("diagnostic"),
        };
        template.worker_repairs.insert(N, fix.clone());
        let pin = json!({"path":dir.join("pin"),"sha256":sha("pin")});
        let cfg: Config = serde_json::from_value(json!({
            "destination":{"account":"a".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "rules":pin,"uploader":pin,"ownership":pin,"assigned":[N],"replay":template
        }))?;
        let release: Release = serde_json::from_value(json!({
            "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,"boot":"test",
            "destination":cfg.destination,"exclusive":[N],"rules_sha256":cfg.rules.sha256,
            "uploader_sha256":cfg.uploader.sha256,"source_revision":"a".repeat(40),"prior_writer_drained":true,
            "conditional_writes_verified":true,"valid_until":now()+900,"transfers":{},
            "trace_sender":{"node":{"path":dir.join("sender"),"sha256":sha("sender")},
            "source_revision":"c".repeat(40),"base_node_sha256":template.node.sha256,
            "workers":{"solana-v1.8.11":fix.base_worker_sha256},"worker_repairs":template.worker_repairs}
        }))?;
        let candidate = measure(N, cfg, release)?;
        let fingerprint = sha("correction");
        let grant = json!({
            "generation":db.generation,"id":sha("grant"),"fingerprint":fingerprint,
            "dispatch":candidate.dispatch,"stage":"replay","restart_stage":true,"reason":"corrected",
            "worker_repair_sha256":sha(serde_json::to_vec(&fix)?)
        });
        let outcome = repair::Outcome {
            epoch: N,
            ticket: ticket.clone(),
            attempt: 1,
            diagnosis: repair::RETRY.into(),
            retry_from: Phase::Generate,
            reason: "corrected".into(),
            patch: None,
            proof: None,
            retry: true,
        };
        c.execute(
            "UPDATE tickets SET result=? WHERE id=?",
            params![serde_json::to_string(&outcome)?, ticket],
        )?;
        let retry = evidence(
            c,
            N,
            "lane_retry",
            &json!({
                "ticket":ticket,"epoch":N,"attempt":1,"failure":failure,"grant":grant,"generation":db.generation
            }),
        )?;
        put(c, &format!("lane-retry-used:{N}:{fingerprint}"), &retry)?;
        event(c, Some(N), "lane_retry_verified", &retry)?;
        put(c, &format!("lane-retry-pending:{N}"), &retry)?;
        retain_failed(c, &mut old, repair::RETRY)?;
        db.transaction(|c| repair::clear_retry_dispatch(c, N))?;
        Ok(candidate)
    }

    fn journal(db: &State, o: &Order, value: Value) -> Result<String> {
        let c = &db.conn;
        let id = o.id;
        let owner = Owner {
            host: o.node.clone(),
            unit: o.unit(),
            boot: o.boot.clone(),
            iid: Uuid::new_v4().simple().to_string(),
            pid: 123,
            ticks: 45,
            cgroup: format!("/user.slice/{}", o.unit()),
            exe: "/test/guardian".into(),
            ram: o.memory,
            cpus: "0".into(),
            phase: "test".into(),
            observed: 22,
            matched: true,
            remote: false,
        };
        let r = ResultFile {
            id,
            owner: owner.clone(),
            spec_sha256: o.digest()?,
            exit: Some(0),
            safe: true,
            result: value,
            error: None,
            observed: 23,
            replay_failure: None,
            bootstrap_parts: None,
        };
        let spec = serde_json::to_string(o)?;
        let raw = serde_json::to_string(&r)?;
        let phase = o.action.initial();
        c.execute(
            "INSERT INTO effects VALUES(?,?,?,?,?,?,?)",
            params![
                id.to_string(),
                N,
                o.generation,
                o.issued,
                json!(phase).as_str(),
                spec,
                raw
            ],
        )?;
        event(
            c,
            Some(N),
            "dispatched",
            &json!({"attempt":o.attempt,"phase":phase,"op":id}),
        )?;
        let drain = json!({"id":id,"epoch":N,"owner":owner,"exit":0,"physically_drained":true,"result_sha256":sha(&raw)});
        let saved = evidence(
            c,
            N,
            "operation_archive",
            &json!({
                "path":o.dir,"parent":[1,2],"manifest":[],
                "files":{"order.json":spec,"owner.json":serde_json::to_string(&owner)?,"result.json":raw,
                    "drain.json":drain.to_string(),"archive-batch.json":"batch"}
            }),
        )?;
        put(c, &format!("operation_retired:{id}"), &saved)?;
        evidence(c, N, "drain", &drain)
    }

    fn inventory(cfg: &Config, n: u64) -> Result<r2::Observation> {
        let mut pair = r2::Pair {
            epoch: n,
            archive: None,
            checksum: None,
        };
        if n == N {
            pair.archive = Some(r2::ArchiveHead {
                length: 12,
                etag: "1".repeat(32),
                version: None,
                content_type: "application/octet-stream".into(),
                metadata: BTreeMap::from([("sha256".into(), sha("archive"))]),
                checksum_type: None,
                checksum_sha256: None,
            });
            pair.checksum = Some(r2::Object {
                bytes: r2::checksum_bytes(n, &sha("archive"))?,
                etag: "2".repeat(32),
                version: None,
            });
        }
        Ok(r2::Observation {
            destination: cfg.destination.clone(),
            pair,
            status: None,
        })
    }

    fn landed<'a>(db: &'a State, candidate: &'a Candidate) -> Result<(Epoch, Permit<'a>, String)> {
        let mut e = db.epoch(N)?;
        e.attempt = 2;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        let dir = |i: usize| {
            db.config
                .root
                .join(format!("epoch-{N}"))
                .join(e.artifacts[i].to_string())
        };
        let mut plan = candidate
            .plan
            .clone()
            .with_storage(dir(0), dir(1), dir(2))?;
        plan.root = db.dir.join(format!("attempts/{N}-2"));
        let id = Uuid::new_v4();
        let mut order = Order {
            id,
            generation: db.generation,
            attempt: 2,
            plan,
            action: Action::Replay,
            node: db.config.node.clone(),
            boot: "test".into(),
            dir: db.dir.join("ops").join(id.to_string()),
            issued: 20,
            cpus: vec![0],
            memory: 1,
            runtime: 60,
            disk_floor: 1,
            budget: 1,
            image: sha("controller"),
            system_scope: None,
            host_ram_floor: None,
            trace_sender: candidate.release.trace_sender.clone(),
        };
        let mut archive = replay::Archive {
            epoch: N,
            path: order.plan.archive_path(),
            bytes: 12,
            sha256: sha("archive"),
            identity: candidate.stamp.clone(),
            transaction_id: sha("transaction"),
            receipt: replay::Bound {
                path: order.plan.cache_path().join("receipt"),
                sha256: sha("batch"),
            },
            terminal_slot: 5,
            terminal_blockhash: sha("terminal"),
            manifest_fingerprint: order.plan.manifest_fingerprint.clone(),
        };
        let c = &db.conn;
        let drain = journal(db, &order, json!(archive))?;
        put(c, &format!("cleanup:{N}:2"), &drain)?;
        archive.receipt.path = order.dir.join("archive-batch.json");
        let delivery = Uuid::new_v4();
        let receipts = db
            .dir
            .join("ops")
            .join(delivery.to_string())
            .join("receipts");
        let cfg = &candidate.cfg;
        order.id = delivery;
        order.dir = receipts.parent().unwrap().into();
        order.trace_sender = None;
        order.action = Action::Deliver {
            publisher: cfg.uploader.clone(),
            verify: false,
            plan: Box::new(r2::SupervisorPlan {
                epoch: N,
                attempt_id: format!("{N}-2"),
                operation_id: delivery.to_string(),
                generation: db.generation as u64,
                destination: cfg.destination.clone(),
                archive_sha256: archive.sha256.clone(),
                archive_length: archive.bytes,
                staged_etag: None,
                replace_archive: None,
                uploader_sha256: cfg.uploader.sha256.clone(),
                delivery: r2::Delivery {
                    epoch: N,
                    directory: order.plan.output_dir(),
                    receipt_directory: receipts.clone(),
                    reader_plan: cfg.uploader.clone(),
                    part_size_mib: 64,
                    concurrency: 8,
                },
            }),
        };
        let proof = json!({"epoch":N,"archive_sha256":archive.sha256,
             "receipt":{"path":receipts.join(format!("epoch-{N}.r2.json")),"sha256":sha("receipt")}});
        journal(db, &order, proof.clone())?;
        put(c, &format!("delivery:{N}"), &delivery)?;
        let done = compact_body(cfg);
        let digest = sha(serde_json::to_vec(&("id", 42, &done))?);
        c.execute(
            "INSERT INTO landings VALUES(?,'id',42,?)",
            params![N, proof.to_string()],
        )?;
        let permit = Permit {
            db,
            authority: None,
            destination: &cfg.destination,
            until: now() + 900,
            inspect: &|_| unreachable!(),
            id: e.artifacts[2],
            creator: format!("e{N}-a2"),
            archive,
            proof: sha(proof.to_string()),
            links: [sha("left"), sha("right")],
            tail: None,
            delivery: proof,
        };
        Ok((e, permit, digest))
    }

    fn fixture(dir: &Path) -> Result<State> {
        State::open(
            &dir.join("state"),
            Some(Campaign::new("test".into(), N, N, dir.join("root"))?),
            true,
        )
    }

    fn compact_body(cfg: &Config) -> Value {
        json!({"epoch":N,"schema":FORMAT,"pair_digest":identity(&cfg.destination,&inventory(cfg,N).unwrap().pair),"parent":sha("parent"),"terminal":sha("terminal")})
    }

    pub(in crate::engine) fn compacted(db: &State, dir: &Path) -> Result<(Config, Release)> {
        let candidate = enrollment(db, dir)?;
        let (e, p, digest) = landed(db, &candidate)?;
        let fix = &candidate.cfg.replay.worker_repairs[&N];
        // A prior compact row cannot be attributed even if the other records survive.
        let compact = json!({"digest":digest,"done":compact_body(&candidate.cfg)}).to_string();
        db.conn.execute_batch("SAVEPOINT legacy")?;
        db.conn.execute("UPDATE landings SET proof=?", [&compact])?;
        assert!(capture(&p, &e, &candidate, &digest).is_err());
        retain(&p, &e, &candidate, &digest)?;
        assert_eq!(donor(db, N, fix, &digest)?, None);
        db.conn
            .execute_batch("ROLLBACK TO legacy; RELEASE legacy")?;
        let proof = capture(&p, &e, &candidate, &digest)?;
        db.transaction(|c| {
            retain(&p, &e, &candidate, &digest)?;
            settings::prune(c, N)?;
            for table in ["turns", "tickets", "effects", "events", "evidence"] {
                c.execute(&format!("DELETE FROM {table} WHERE epoch=?"), [N])?;
            }
            c.execute("UPDATE landings SET proof=?", [&compact])?;
            Ok(())
        })?;
        let raw = serde_json::to_string(&proof)?;
        assert!(!raw.contains('/') && !raw.contains(&fix.ticket_sha256));
        assert_eq!(donor(db, N, fix, &digest)?, Some(sha(raw)));
        let mut e = db.epoch(N)?;
        e.phase = Phase::Landed;
        e.landed = Some(42);
        e.inventory = "ready-pair".into();
        db.save(&mut e, "compacted")?;
        let rows = (db.config.first..=db.config.last)
            .map(|n| inventory(&candidate.cfg, n))
            .collect::<Result<Vec<_>>>()?;
        put(&db.conn, "inventory", &rows)?;
        Ok((candidate.cfg, candidate.release))
    }

    #[test]
    fn production_receipt_survives_pruning_and_rejects_substitution() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = fixture(tmp.path())?;
        let (cfg, _) = compacted(&db, tmp.path())?;
        let fix = &cfg.replay.worker_repairs[&N];
        let digest = get::<Receipt>(&db.conn, &key(N))?.unwrap().landing;
        assert!(donor(&db, N, fix, &sha("other")).is_err());
        let mut other = fix.clone();
        other.source_revision = "d".repeat(40);
        assert!(donor(&db, N, &other, &digest).is_err());
        other = fix.clone();
        other.worker.path = tmp.path().join("different-worker");
        assert!(donor(&db, N, &other, &digest).is_err());
        for sql in [
            "UPDATE landings SET id='other'",
            "DELETE FROM settings WHERE k='worker-landing:290'",
            "UPDATE settings SET v=json_set(v,'$.attempt',9) WHERE k='worker-landing:290'",
            "UPDATE settings SET v=json_set(v,'$.replay_drain','x') WHERE k='worker-landing:290'",
            "DELETE FROM events WHERE kind='worker_landing_verified'",
            "INSERT INTO events(at,kind,data) SELECT at,kind,data FROM events WHERE kind='worker_landing_verified'",
        ] {
            db.conn.execute_batch("SAVEPOINT change")?;
            assert_eq!(db.conn.execute(sql, [])?, 1);
            assert!(donor(&db, N, fix, &digest).is_err(), "{sql}");
            db.conn
                .execute_batch("ROLLBACK TO change; RELEASE change")?;
        }
        Ok(())
    }

    #[test]
    fn incomplete_production_chain_leaves_landing_without_a_donor() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = fixture(tmp.path())?;
        let candidate = enrollment(&db, tmp.path())?;
        let (e, p, digest) = landed(&db, &candidate)?;
        capture(&p, &e, &candidate, &digest)?;
        for sql in [
            "DELETE FROM events WHERE kind='lane_retry_verified'",
            "DELETE FROM settings WHERE k GLOB 'lane-retry-used:*'",
            "DELETE FROM settings WHERE k='superseded:290:1'",
            "DELETE FROM evidence WHERE kind='lane_retry'",
            "DELETE FROM evidence WHERE kind='drain'",
            "DELETE FROM evidence WHERE kind='operation_archive'",
            "INSERT INTO events(at,epoch,kind,data) SELECT at,epoch,kind,data FROM events WHERE kind='dispatched'",
            "DELETE FROM events WHERE kind='dispatched' AND json_extract(data,'$.phase')='local_checks'",
            "UPDATE effects SET result=json_set(result,'$.exit',1) WHERE kind='warmup'",
            "UPDATE effects SET spec=json_set(spec,'$.action','Replay') WHERE kind='local_checks'",
            "UPDATE effects SET spec=json_set(spec,'$.plan.epoch',291) WHERE kind='warmup'",
            "UPDATE effects SET spec=json_set(spec,'$.trace_sender',null) WHERE kind='warmup'",
        ] {
            db.conn.execute_batch("SAVEPOINT change")?;
            assert!(db.conn.execute(sql, [])? > 0);
            assert!(capture(&p, &e, &candidate, &digest).is_err(), "{sql}");
            retain(&p, &e, &candidate, &digest)?;
            let status: String = db.conn.query_row(
                "SELECT data FROM events WHERE epoch IS NULL AND kind='worker_landing_unavailable'",
                [],
                |r| r.get(0),
            )?;
            assert_eq!(
                serde_json::from_str::<Value>(&status)?,
                json!({"epoch":N,"landing":digest,"stage":"production_records"})
            );
            assert_eq!(
                donor(&db, N, &candidate.cfg.replay.worker_repairs[&N], &digest)?,
                None
            );
            db.conn
                .execute_batch("ROLLBACK TO change; RELEASE change")?;
        }
        let path = &candidate.plan.worker.path;
        fs::remove_file(path)?;
        fs::write(path, b"corrected")?;
        fs::set_permissions(path, fs::Permissions::from_mode(0o500))?;
        assert!(capture(&p, &e, &candidate, &digest).is_err());
        Ok(())
    }

    #[test]
    fn an_old_spent_grant_must_still_match_this_dispatch() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = fixture(tmp.path())?;
        let candidate = enrollment(&db, tmp.path())?;
        let (e, p, digest) = landed(&db, &candidate)?;
        let mut changed = candidate.cfg.clone();
        changed.limits.max_runtime_secs += 1;
        let changed = measure(N, changed, candidate.release.clone())?;
        let fix = &changed.cfg.replay.worker_repairs[&N];
        assert!(repair::spent_worker(
            &db,
            &changed.cfg,
            &changed.release,
            fix,
            N
        )?);
        assert_ne!(changed.dispatch, candidate.dispatch);
        assert!(capture(&p, &e, &changed, &digest).is_err());
        Ok(())
    }
}
