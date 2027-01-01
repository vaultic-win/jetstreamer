//! A stopped follower can leave earlier signed replay effects running.
//! Keep the controller's durable claim separate from live child observations.
//! Only the follower can collect a terminal receipt or change the claim.
use super::*;

mod artifacts;
#[cfg(test)]
pub(super) mod recovery_test;
mod status;
#[cfg(test)]
mod tests;

const N: u64 = FIRST + 1;

pub(super) fn pin(db: &State, old: &Config, review_generation: i64, live: bool) -> Result<String> {
    // V3 has just one retained replay. Its issuing controller is also
    // the last follower, even after an interrupted offline review.
    review(db, old, review_generation, live, None)
}

struct Peer {
    tag: &'static str,
    epoch: u64,
    issuer: i64,
    active_count: u64,
}

pub(super) fn peer(
    db: &State,
    old: &Config,
    review_generation: i64,
    live: bool,
    epoch: u64,
    expected_issuer: i64,
    active_count: u64,
) -> Result<String> {
    let target = old
        .assigned
        .last()
        .and_then(|last| last.checked_add(1))
        .context("missing predecessor assignment")?;
    // A replay can survive several extensions. Select the commitment by
    // the review's full assignment, never by the replay's epoch or issuer.
    let tag = if target == third::NEW {
        "e1003-retained-peer-v1"
    } else {
        ensure!(
            (START_V5..=LAST_V5).contains(&target)
                && target <= db.config.last
                && (3..=MAX_PEERS).contains(&old.limits.max_lanes)
                && old.limits.max_lanes as u64 <= target - N
                && (1..=old.limits.max_lanes).contains(&usize::try_from(active_count)?),
            "unexpected retained replay count or V5 target"
        );
        "historical-retained-peer-v1"
    };
    ensure!(
        (N..target).contains(&epoch) && old.assigned.iter().copied().eq(FIRST..target),
        "unexpected predecessor assignment"
    );
    review(
        db,
        old,
        review_generation,
        live,
        Some(Peer {
            tag,
            epoch,
            issuer: expected_issuer,
            active_count,
        }),
    )
}

fn review(
    db: &State,
    old: &Config,
    review_generation: i64,
    live: bool,
    peer: Option<Peer>,
) -> Result<String> {
    let c = &db.conn;
    // The original issuer owns the replay, effect and artifact rows.
    // The last follower owns the storage fence and current publication.
    let follower = get::<i64>(c, "follow")?.context("missing replay follower")?;
    let (n, original_generation, active_count) = match &peer {
        Some(p) => (p.epoch, p.issuer, p.active_count),
        None => {
            ensure!(
                old.assigned == BTreeSet::from([FIRST, N]),
                "expected E1001 assignment"
            );
            (N, follower, 1)
        }
    };
    let (version, raw): (u64, String) =
        c.query_row("SELECT version,data FROM epochs WHERE epoch=?", [n], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })?;
    let e: Epoch = serde_json::from_str(&raw)?;
    let grant = get::<String>(c, &key(n))?.with_context(|| format!("missing E{n} approval"))?;
    ensure!(
        original_generation > 0
            && original_generation <= follower
            && follower <= review_generation
            && review_generation <= db.generation
            && get::<i64>(c, "generation")? == Some(db.generation)
            && repair::digest(&grant, 64)
            && e.version == version
            && e.epoch == n
            && e.attempt == 1
            && e.profile == replay::runtime(n)?
            && matches!(e.phase, Phase::Warmup | Phase::Generate)
            && !e.imported
            && !e.held
            && !e.audit
            && !e.prior_verified
            && e.inventory == "missing"
            && e.archive_bytes == 0
            && e.private_tail.is_none()
            && e.landed.is_none()
            && !status_pending(c, n)?
            && repair::pending_retry(c, n)?.is_none()
            && !handoff::reserved(db, n)?
            && c.query_row::<bool, _, _>(
                "SELECT (SELECT count(*) FROM effects WHERE result IS NULL)=?2
                 AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='warmup')=1
                 AND NOT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
                 AND NOT EXISTS(SELECT 1 FROM tickets WHERE epoch=?1)",
                [n, active_count],
                |r| r.get(0)
            )?,
        "expected original E{n} production replay"
    );
    let id = e.operation.context("missing retained operation")?;
    let owner = e.owner.as_ref().context("missing retained guardian")?;
    let o = effect(db, id)?;
    let order = o.digest()?;
    ensure!(
        c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND id=? AND generation=?
              AND kind='warmup' AND result IS NULL AND started=? AND spec=?)",
            params![
                n,
                id.to_string(),
                original_generation,
                o.issued,
                serde_json::to_string(&o)?
            ],
            |r| r.get(0),
        )? && c.query_row::<bool, _, _>(
            "SELECT count(*)=1 AND min(data)=? FROM events
             WHERE epoch=? AND kind='nonresumable_replay'",
            params![
                json!({"operation": id, "order": order, "artifacts": e.artifacts}).to_string(),
                n
            ],
            |r| r.get(0),
        )?,
        "E{n} replay reservation changed"
    );
    let plan = artifacts::assignment(db, old, &e)?;
    ensure!(
        o.plan == plan && o.boot == boot()? && o.node == db.config.node,
        "different E{n} replay, boot or host"
    );
    binding(&o, owner, n, original_generation, &old.limits)?;
    storage::local::private_root(&o.dir)?;
    let spawn: Value = executor::read(&o.dir.join("spawn.json"))?;
    check_spawn(&spawn, owner)?;
    for (name, digest) in [
        ("order.json", order.clone()),
        ("owner.json", sha(serde_json::to_vec(owner)?)),
        ("spawn.json", sha(serde_json::to_vec(&spawn)?)),
    ] {
        let path = o.dir.join(name);
        let m = path.symlink_metadata()?;
        ensure!(
            m.uid() == unsafe { libc::geteuid() } && m.mode() & 0o077 == 0,
            "untrusted E{n} receipt"
        );
        r2::Bound {
            path,
            sha256: digest,
        }
        .verify()?;
    }
    let storage = artifacts::claims(db, &e, &o, follower)?;
    status::check(db, &old.destination, &e, &o, owner, follower)?;
    // Preserve the old issuer independently of the image used for review.
    r2::Bound {
        path: owner.exe.clone().into(),
        sha256: o.image.clone(),
    }
    .verify()?;
    if peer.is_some() {
        o.plan.node.executable()?;
    }
    if live {
        running(&o, owner)?;
    }
    // No progress.json, running process state or growing file sizes belong
    // in the commitment. The stopped epoch row includes the exact publication.
    if let Some(p) = peer {
        return Ok(sha(serde_json::to_vec(&(
            p.tag,
            db.config.id,
            n,
            original_generation,
            follower,
            active_count,
            old,
            grant,
            sha(raw),
            order,
            owner,
            spawn,
            storage,
        ))?));
    }
    // Keep the exact V3 byte sequence on recovery.
    Ok(sha(serde_json::to_vec(&(
        "e1001-retained-replay-v1",
        db.config.id,
        original_generation,
        old,
        grant,
        sha(raw),
        order,
        owner,
        spawn,
        storage,
    ))?))
}

fn binding(o: &Order, owner: &Owner, n: u64, generation: i64, limits: &Limits) -> Result<()> {
    let cpus = o
        .cpus
        .iter()
        .map(usize::to_string)
        .collect::<Vec<_>>()
        .join(",");
    ensure!(
        o.generation == generation
            && o.attempt == 1
            && o.plan.epoch == n
            && matches!(o.action, Action::Replay)
            && o.trace_sender.is_none()
            && o.plan.private_tail.is_none()
            && o.plan.bootstrap_handoff.is_none()
            && o.system_scope.is_some()
            && o.system_scope == limits.system_scope
            && o.host_ram_floor == limits.scope_ram_floor()
            && o.disk_floor == limits.floor
            && o.memory == limits.ram_per_lane
            && o.runtime == limits.runtime(Phase::Warmup)
            && o.budget > 0
            && o.cpus.len() == limits.cpu_per_lane
            && o.cpus.windows(2).all(|p| p[0] < p[1])
            && owner.cpus == cpus
            && owner.ram == o.memory
            && owner.matched
            && !owner.remote
            && owner.boot == o.boot
            && owner.host == o.node
            && owner.unit == o.unit()
            && o.matches_group(&owner.cgroup)
            && owner.phase == Phase::Warmup.name()
            && owner.pid > 1
            && owner.ticks > 0
            && repair::digest(&owner.iid, 32)
            && owner.iid.bytes().any(|v| v != b'0')
            && o.issued > 0
            && (o.issued..=now()).contains(&owner.observed),
        "changed E{n} replay budget or guardian"
    );
    Ok(())
}

fn check_spawn(s: &Value, owner: &Owner) -> Result<()> {
    ensure!(
        s.as_object().is_some_and(|m| m.len() == 3)
            && s["boot"] == owner.boot
            && s["pid"]
                .as_u64()
                .is_some_and(|v| (2..=u64::from(u32::MAX)).contains(&v))
            && s["ticks"]
                .as_u64()
                .is_some_and(|v| (1..=owner.ticks).contains(&v)),
        "wrong replay launcher"
    );
    Ok(())
}

// Order::check may persist a scope fault and also returns cached progress
// after its child exits. Inspection must do neither.
fn running(o: &Order, owner: &Owner) -> Result<()> {
    let n = o.plan.epoch;
    ensure!(executor::is_live(owner), "E{n} guardian is no longer live");
    let p: executor::Progress = executor::read(&o.dir.join("progress.json"))?;
    ensure!(
        matches!(p.phase, Phase::Warmup | Phase::Generate)
            && p.sample.local_scan.is_none()
            && p.sample.at >= o.issued
            && p.sample.fresh_through(now()).is_some()
            && p.exe == o.plan.node.path
            && p.live_child(owner)?,
        "no fresh E{n} node observation"
    );
    o.verify_system_scope(&owner.cgroup)?;
    for (pid, exe) in [
        (owner.pid, Path::new(&owner.exe)),
        (p.child, p.exe.as_path()),
    ] {
        let actual = fs::metadata(format!("/proc/{pid}/exe"))?;
        let pinned = exe.symlink_metadata()?;
        ensure!(
            pinned.is_file() && (actual.dev(), actual.ino()) == (pinned.dev(), pinned.ino()),
            "E{n} process image changed"
        );
    }
    ensure!(
        !o.scope_fault()?
            && !o.dir.join("result.json").try_exists()?
            && !o.dir.join("drain.json").try_exists()?
            && executor::is_live(owner)
            && p.live_child(owner)?,
        "E{n} replay exited or changed during review"
    );
    Ok(())
}
