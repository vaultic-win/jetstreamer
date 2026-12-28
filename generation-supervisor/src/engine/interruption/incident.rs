//! Bind the durable lost effect, authenticated status and every surviving
//! file independently. A scope failure is not a result from the guardian.
use super::*;

mod pins;
use pins::*;
pub(crate) use pins::{ARTIFACTS, ORDER, PREDECESSOR};

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(super) struct Stopped {
    campaign: Uuid,
    boot: String,
    operation: Uuid,
    invocation: String,
    order_sha256: String,
    pub(super) owner_sha256: String,
    pub(super) progress_sha256: String,
    pub(super) spawn_sha256: String,
    lost_effect_sha256: String,
    predecessor_sha256: String,
    snapshot: replay::Identity,
    pub(super) output: replay::Identity,
    artifacts: [Uuid; 3],
    observed: i64,
    guardian: (u32, u64),
    producer: (u32, u64),
    spawn: (u32, u64),
    applied: u64,
    input: u64,
    transactions: u64,
    last_progress: i64,
    physically_drained: bool,
    terminal_present: bool,
}

pub(crate) fn partial(id: &replay::Identity) -> bool {
    id.device == 64512
        && id.inode == 191046183
        && id.length == 2_391_808_853
        && id.uid == 1000
        && id.gid == 1001
        && id.mode == 0o100600
        && id.link_count == 1
        && id.changed_seconds == 1798442948
        && id.modified_seconds == 1798442948
        && id.changed_nanoseconds == 542573430
        && id.modified_nanoseconds == 542573430
}

impl Stopped {
    pub(super) fn matches(&self) -> bool {
        self.campaign.to_string() == CAMPAIGN
            && self.boot == BOOT
            && self.operation.to_string() == OPERATION
            && self.invocation == IID
            && self.order_sha256 == ORDER
            && self.owner_sha256 == OWNER
            && self.progress_sha256 == PROGRESS
            && self.spawn_sha256 == SPAWN
            && self.lost_effect_sha256 == sha(lost())
            && self.artifacts == ARTIFACTS
            && self.observed == OBSERVED
            && self.last_progress == OBSERVED - 13
            && self.guardian == (1633288, 124365226)
            && self.producer == (1653665, 124550688)
            && self.spawn == (1633286, 124365224)
            && self.applied == 432005087
            && self.input == 432005093
            && self.transactions == 6405262
            && self.predecessor_sha256 == PREDECESSOR
            && partial(&self.output)
            && self.snapshot.device == 64512
            && self.snapshot.inode == SNAPSHOT_INODE
            && self.snapshot.length == BYTES
            && self.snapshot.link_count == 1
            && self.snapshot.mode & 0o222 == 0
            && self.physically_drained
            && !self.terminal_present
    }
}

fn lost() -> String {
    json!({"error":LOST_JOB,"observed":OBSERVED}).to_string()
}

pub(super) fn verify_effect(c: &Connection, order: &Order, raw: &str) -> Result<()> {
    ensure!(
        order.id.to_string() == OPERATION
            && order.boot == BOOT
            && order.attempt == 6
            && order.generation == 24
            && matches!(order.action, Action::Replay)
            && order.plan.epoch == N
            && order.digest()? == ORDER
            && order.plan.node.sha256 == NODE
            && order.memory == MEMORY
            && order.system_scope.is_some()
            && order.trace_sender.is_none()
            && order.plan.bootstrap_handoff.is_none()
            && order.plan.private_tail.is_none()
            && raw == lost(),
        "wrong interrupted replay effect"
    );
    landed::interrupted_attempt(c, order, raw)?;
    for (seq, at, kind, hash) in [
        (10693, OBSERVED - 12, "progress", PROGRESS_EVENT),
        (10694, OBSERVED, "incomplete", INCOMPLETE_EVENT),
    ] {
        let data: String = c.query_row(
            "SELECT data FROM events WHERE epoch=? AND seq=? AND at=? AND kind=?",
            params![N, seq, at, kind],
            |r| r.get(0),
        )?;
        let event: Value = serde_json::from_str(&data)?;
        ensure!(
            sha(&data) == hash
                && event["attempt"] == 6
                && if seq == 10693 {
                    event["op"] == OPERATION && event["phase"] == "generate"
                } else {
                    event["op"].is_null()
                        && event["phase"] == "attention"
                        && event["reason"] == LOST_JOB
                },
            "wrong interruption event"
        );
    }
    Ok(())
}

pub(super) fn prior_status(e: &Epoch) -> Result<()> {
    let row = e.status.as_ref().context("missing A6 publication")?;
    let owned: r2::OwnedStatus = serde_json::from_value(row["owned"].clone())?;
    let body = owned.validated()?;
    ensure!(
        owned.epoch == N
            && owned.owner == IID
            && row["origin_attempt"] == 6
            && row["operation_id"] == OPERATION
            && row["origin_iid"] == IID
            && row["owner_iid"] == IID
            && row["file"] == json!({"dev":64512,"inode":191046183,"artifact":ARTIFACTS[2]})
            && row["payload"] == json!(body)
            && body.jet_size_bytes == 2_203_045_649
            && row["etag"] == owned.object.etag
            && row["sha256"] == PREDECESSOR
            && sha(&owned.object.bytes) == PREDECESSOR
            && row.get("predecessor_sha256").is_none(),
        "changed authenticated A6 predecessor"
    );
    Ok(())
}

fn entries(root: &Path) -> Result<BTreeSet<String>> {
    let meta = fs::symlink_metadata(root)?;
    ensure!(
        meta.is_dir()
            && meta.mode() & 0o7777 == 0o700
            && meta.uid() == 1000
            && meta.gid() == 1001
            && meta.dev() == 64512
            && fs::canonicalize(root)? == root,
        "changed private directory"
    );
    fs::read_dir(root)?
        .map(|e| {
            e?.file_name()
                .into_string()
                .map_err(|_| anyhow::anyhow!("unexpected filename"))
        })
        .collect()
}
fn op_files(root: &Path) -> Result<()> {
    ensure!(
        entries(root)?
            == [
                "order.json",
                "owner.json",
                "progress.json",
                "spawn.json",
                "run.lock"
            ]
            .map(String::from)
            .into(),
        "unexpected interruption files"
    );
    for name in [
        "order.json",
        "owner.json",
        "progress.json",
        "spawn.json",
        "run.lock",
    ] {
        let m = fs::symlink_metadata(root.join(name))?;
        ensure!(
            m.is_file()
                && m.mode() & 0o7777 == 0o600
                && m.dev() == 64512
                && m.nlink() == 1
                && m.uid() == 1000
                && m.gid() == 1001
                && (name != "run.lock" || m.len() == 0),
            "changed interruption file"
        );
    }
    Ok(())
}

fn absent(order: &Order, owner: &Owner) -> Result<()> {
    ensure!(
        owner.cgroup == format!("/system.slice/{}", order.unit())
            && matches!(order.check()?, Check::Lost)
            && !executor::is_live(owner)
            && !Path::new("/sys/fs/cgroup")
                .join(owner.cgroup.trim_start_matches('/'))
                .try_exists()?,
        "unsettled or conflicting A6 scope"
    );
    for (pid, start) in [
        (1633286, 124365224),
        (1633288, 124365226),
        (1653665, 124550688),
    ] {
        if Path::new("/proc").join(pid.to_string()).try_exists()? {
            ensure!(ticks(pid)? != start, "A6 process still present");
        }
    }
    Ok(())
}

// Both CAR indexes and the previous slot index predate the interruption.
// Preserve their exact names and inodes throughout this separate cleanup.
fn check_indexes(index: &Path) -> Result<()> {
    const A: &str = "epoch-999-bafyreigxmnetbwmharexf4yhsatuvt7oumzpkmnjv6bm3xqgkqdt3thgba-mainnet-slot-to-cid.index";
    const B: &str = "epoch-1000-bafyreihvgnloaiilehijbe42cloousmwvl2z666zr7wvqprs6wnqfeqo4q-mainnet-slot-to-cid.index";
    const C: &str = "epoch-1000-bafyreihvgnloaiilehijbe42cloousmwvl2z666zr7wvqprs6wnqfeqo4q-mainnet-cid-to-offset-and-size.index";
    for (dir, ino, names) in [
        (index.to_owned(), 191102977, vec!["999", "1000"]),
        (index.join("999"), 191102978, vec![A]),
        (index.join("1000"), 191102980, vec![B, C]),
    ] {
        ensure!(
            entries(&dir)? == names.into_iter().map(str::to_owned).collect()
                && fs::symlink_metadata(&dir)?.ino() == ino,
            "changed A6 compact index directory"
        );
    }
    for (directory, name, ino, bytes) in [
        ("999", A, 191102979, 16_821_289),
        ("1000", B, 191102981, 16_840_282),
        ("1000", C, 191102982, 11_214_327_370),
    ] {
        let meta = fs::symlink_metadata(index.join(directory).join(name))?;
        ensure!(
            meta.mode() == 0o100600
                && meta.dev() == 64512
                && meta.nlink() == 1
                && meta.uid() == 1000
                && meta.gid() == 1001
                && meta.ino() == ino
                && meta.len() == bytes,
            "changed A6 compact index"
        );
    }
    Ok(())
}

pub(super) fn read_stopped(db: &State, order: &Order) -> Result<Stopped> {
    let c = &db.conn;
    let raw: String = c.query_row("SELECT result FROM effects WHERE id=?", [OPERATION], |r| {
        r.get(0)
    })?;
    verify_effect(c, order, &raw)?;
    ensure!(
        boot()? == BOOT
            && db.config.id.to_string() == CAMPAIGN
            && order.node == db.config.node
            && order.dir == db.dir.join("ops").join(OPERATION)
            && get::<u64>(c, "interrupted:1000:6")? == Some(1),
        "wrong stopped operation"
    );
    op_files(&order.dir)?;
    let read = |name: &str, hash: &str| {
        r2::Bound {
            path: order.dir.join(name),
            sha256: hash.into(),
        }
        .read()
    };
    ensure!(
        read("order.json", ORDER)? == serde_json::to_vec(order)?,
        "changed A6 order"
    );
    let owner: Owner = serde_json::from_slice(&read("owner.json", OWNER)?)?;
    let p: executor::Progress = serde_json::from_slice(&read("progress.json", PROGRESS)?)?;
    let spawn: Value = serde_json::from_slice(&read("spawn.json", SPAWN)?)?;
    ensure!(
        owner.iid == IID
            && owner.matched
            && !owner.remote
            && owner.ram == MEMORY
            && owner.phase == Phase::Warmup.name()
            && p.phase == Phase::Generate
            && p.sample.target == Some(432431999)
            && p.sample
                .execution
                .is_some_and(|v| v.at == OBSERVED - 13 && v.current.is_none())
            && p.exe == order.plan.node.path
            && spawn == json!({"pid":1633286,"ticks":124365224,"boot":BOOT}),
        "changed process evidence"
    );
    absent(order, &owner)?;
    let file = diagnostic::acquired_for_attempt(c, N, 6, BYTES, order)?;
    let out = order.plan.archive_path();
    check_indexes(&order.plan.output_dir().join("compact-indexes"))?;
    let mut expected = BTreeSet::from(["genesis.bin".to_string(), "compact-indexes".to_string()]);
    let output = match fs::symlink_metadata(&out) {
        Ok(meta) => {
            ensure!(
                fs::canonicalize(&out)? == out
                    && meta.blocks() * 512 == 2_391_814_144
                    && !output::completed(c)?,
                "changed archive path"
            );
            expected.insert("epoch-1000.jet".to_string());
            (&meta).into()
        }
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            // Only the controller's durable removal intent can explain absence.
            let original = committed(c)?.1.output;
            ensure!(
                output::permits_absence(c, &original)?,
                "missing interrupted archive"
            );
            original
        }
        Err(err) => return Err(err.into()),
    };
    ensure!(
        file.sha256 == SNAPSHOT
            && file.identity == (&fs::symlink_metadata(&file.path)?).into()
            && entries(&order.plan.output_dir())? == expected,
        "changed A6 custody"
    );
    let genesis = order.plan.output_dir().join("genesis.bin");
    let g = fs::symlink_metadata(&genesis)?;
    ensure!(
        g.is_file()
            && g.mode() & 0o7777 == 0o400
            && g.uid() == 1000
            && g.gid() == 1001
            && g.ino() == 191046173
            && g.len() == 132347
            && g.nlink() == 1,
        "changed genesis custody"
    );
    r2::Bound {
        path: genesis,
        sha256: "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0".into(),
    }
    .verify()?;
    let stopped = Stopped {
        campaign: db.config.id,
        boot: order.boot.clone(),
        operation: order.id,
        invocation: owner.iid.clone(),
        order_sha256: order.digest()?,
        owner_sha256: OWNER.into(),
        progress_sha256: PROGRESS.into(),
        spawn_sha256: SPAWN.into(),
        lost_effect_sha256: sha(&raw),
        predecessor_sha256: PREDECESSOR.into(),
        snapshot: file.identity,
        output,
        artifacts: ARTIFACTS,
        observed: OBSERVED,
        guardian: (owner.pid, owner.ticks),
        producer: (p.child, p.child_ticks),
        spawn: (1633286, 124365224),
        applied: p
            .sample
            .execution
            .and_then(|s| s.applied)
            .context("no applied slot")?,
        input: p.sample.slot.context("no input")?,
        transactions: p.sample.tx.context("no transactions")?,
        last_progress: p.sample.at,
        physically_drained: true,
        terminal_present: false,
    };
    ensure!(stopped.matches(), "unmatched A6 custody");
    op_files(&order.dir)?;
    absent(order, &owner)?;
    Ok(stopped)
}
