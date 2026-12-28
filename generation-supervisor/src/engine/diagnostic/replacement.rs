//! Compare a prospective replacement without binding it or reserving an attempt.
use super::*;
mod rooted;
pub(in crate::engine) use rooted::check_interruption;
pub(super) use rooted::{check_proof, check_rooted, check_sbpf, check_vote};

fn renewal(mut old: Release, next: &Release) -> Result<()> {
    ensure!(
        !old.source_revision
            .eq_ignore_ascii_case(&next.source_revision)
            && next.valid_until >= old.valid_until,
        "expected a new revision without shortening the release"
    );
    old.source_revision.clone_from(&next.source_revision);
    old.valid_until = next.valid_until;
    ensure!(
        serde_json::to_value(old)? == serde_json::to_value(next)?,
        "changed release authority"
    );
    Ok(())
}

fn scoped(current: &Config, next: &Config, n: u64) -> Result<()> {
    let node = next
        .replay
        .nodes
        .get(&n)
        .context("missing scoped replacement node")?;
    let base = current.replay.nodes.get(&n).unwrap_or(&current.replay.node);
    ensure!(
        replay::modern_epoch(n) && node.sha256 != base.sha256 && node.path != base.path,
        "expected a different Agave executable"
    );
    let mut allowed = current.clone();
    allowed.ownership.clone_from(&next.ownership);
    allowed.replay.nodes.insert(n, node.clone());
    allowed.replay.bootstrap_handoffs.remove(&n);
    if let Some(pin) = next.replay.bootstrap_handoffs.get(&n) {
        allowed.replay.bootstrap_handoffs.insert(n, pin.clone());
    }
    ensure!(
        serde_json::to_value(allowed)? == serde_json::to_value(next)?,
        "unrelated configuration change"
    );
    Ok(())
}

fn distinct(a: &replay::FileProof, b: &replay::FileProof) -> bool {
    a.path != b.path
        && (a.identity.device, a.identity.inode) != (b.identity.device, b.identity.inode)
}

fn acquisition(
    mut old: ReplayPlan,
    next: &ReplayPlan,
    attempt: u64,
    retained: &replay::FileProof,
) -> Result<&'static str> {
    if let Some(pin) = &next.bootstrap_handoff {
        pin.check_attempt(attempt)?;
        let file = &pin.file;
        ensure!(
            pin.versioned_uri == old.snapshot_uri()
                && file.bytes == retained.bytes
                && file.sha256 == retained.sha256
                && file.identity.link_count == 1
                && distinct(file, retained)
                && old
                    .bootstrap_handoff
                    .as_ref()
                    .is_none_or(|prior| distinct(file, &prior.file)),
            "replacement requires a fresh staging file for the same snapshot"
        );
    }
    old.node.clone_from(&next.node);
    old.worker.clone_from(&next.node);
    old.bootstrap_handoff.clone_from(&next.bootstrap_handoff);
    ensure!(old == *next, "changed Agave plan or snapshot");
    Ok(if next.bootstrap_handoff.is_some() {
        "staged"
    } else {
        "gcs"
    })
}

pub(super) fn check(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    n: u64,
    attempt: u64,
    retained: &replay::FileProof,
) -> Result<Value> {
    let attempt = attempt.checked_add(1).context("attempt overflow")?;
    let next: Config = serde_json::from_slice(&proposed.read()?)?;
    scoped(current, &next, n)?;
    let old = serde_json::from_slice(&current.ownership.read()?)?;
    let release = serde_json::from_slice(&next.ownership.read()?)?;
    renewal(old, &release)?;
    let release = next.validate(db)?;
    let plan = next.plan(n)?;
    let method = acquisition(current.plan(n)?, &plan, attempt, retained)?;
    // Repair still has artifacts, so verify_inputs skips its fresh-staging check.
    if let Some(pin) = &plan.bootstrap_handoff {
        pin.verify_staged(&db.config.root)?;
    }
    // Reject a snapshot presented as the replacement image before hashing it.
    ensure!(
        fs::symlink_metadata(&plan.node.path)?.mode() & 0o111 != 0,
        "expected executable node"
    );
    next.verify_inputs(db)?;
    Ok(
        json!({"attempt": attempt, "source_revision": release.source_revision,
        "node_sha256": plan.node.sha256, "handoff": method}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reviewed_owner_cannot_gain_authority() -> Result<()> {
        let current: Release = serde_json::from_value(json!({
          "schema":"generation-supervisor-owner-v1","campaign":Uuid::new_v4(),"node":"test","boot":"boot",
          "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
          "exclusive":[1000],"rules_sha256":sha("rules"),"uploader_sha256":sha("publisher"),
          "source_revision":"a".repeat(40),"prior_writer_drained":true,"conditional_writes_verified":true,
          "valid_until":1234567,"transfers":{}
        }))?;
        let mut next = current.clone();
        assert!(renewal(current.clone(), &next).is_err());
        next.source_revision = "b".repeat(40);
        renewal(current.clone(), &next)?;
        for edit in [
            |r: &mut Release| {
                r.exclusive.insert(1001);
            },
            |r: &mut Release| r.prior_writer_drained = false,
            |r: &mut Release| r.conditional_writes_verified = false,
            |r: &mut Release| r.valid_until -= 1,
            |r: &mut Release| r.node.push('x'),
        ] {
            let mut changed = next.clone();
            edit(&mut changed);
            assert!(renewal(current.clone(), &changed).is_err());
        }
        Ok(())
    }

    #[test]
    fn only_the_selected_override_can_change() -> Result<()> {
        let pin = json!({"path":"/old","sha256":sha("old")});
        let old: Config = serde_json::from_value(json!({
            "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "assigned":[1000],"rules":pin,"ownership":pin,"uploader":pin,
            "replay":{"node":pin,"threads":2,"root":"/root","genesis":"/genesis","manifests":{}}
        }))?;
        let mut next = old.clone();
        assert!(scoped(&old, &next, 1000).is_err());
        let mut node = old.replay.node.clone();
        node.path = "/replacement".into();
        next.replay.nodes.insert(1000, node.clone());
        assert!(scoped(&old, &next, 1000).is_err());
        node.sha256 = sha("new");
        next.replay.nodes.insert(1000, node);
        scoped(&old, &next, 1000)?;
        for edit in [
            |c: &mut Config| {
                c.replay.nodes.insert(1001, c.replay.node.clone());
            },
            |c: &mut Config| c.replay.node.sha256 = sha("global"),
            |c: &mut Config| c.replay.threads += 1,
            |c: &mut Config| c.rules.sha256 = sha("changed"),
            |c: &mut Config| c.limits.staging += 1,
            |c: &mut Config| c.repairs.enabled = true,
        ] {
            let mut changed = next.clone();
            edit(&mut changed);
            assert!(scoped(&old, &changed, 1000).is_err());
        }
        Ok(())
    }

    #[test]
    fn retry_needs_a_new_inode_or_same_generation_gcs() -> Result<()> {
        let (_tmp, mut old, _, retained) = replay::tests::audit_fixture()?;
        let mut file = retained.clone();
        file.path = "/consumed".into();
        old.bootstrap_handoff = Some(Box::new(replay::BootstrapHandoff {
            attempt: 1,
            versioned_uri: old.snapshot_uri(),
            file,
        }));
        let mut next = old.clone();
        let check = |p: &ReplayPlan| acquisition(old.clone(), p, 2, &retained);
        assert!(check(&next).is_err());
        let pin = next.bootstrap_handoff.as_mut().unwrap();
        pin.attempt = 2;
        pin.file.identity.inode += 1;
        assert!(check(&next).is_err());
        let pin = next.bootstrap_handoff.as_mut().unwrap();
        pin.file.path = "/fresh".into();
        assert_eq!(check(&next)?, "staged");
        for edit in [
            |p: &mut replay::BootstrapHandoff| p.attempt = 1,
            |p: &mut replay::BootstrapHandoff| p.file.identity.inode -= 1,
            |p: &mut replay::BootstrapHandoff| p.file.identity.link_count += 1,
            |p: &mut replay::BootstrapHandoff| p.file.sha256 = sha("changed"),
            |p: &mut replay::BootstrapHandoff| p.file.bytes += 1,
            |p: &mut replay::BootstrapHandoff| p.versioned_uri.push('1'),
        ] {
            let mut altered = next.clone();
            edit(altered.bootstrap_handoff.as_mut().unwrap());
            assert!(check(&altered).is_err());
        }
        next.bootstrap_handoff = None;
        assert_eq!(check(&next)?, "gcs");
        next.worker.sha256 = sha("off-process");
        assert!(check(&next).is_err());
        next.worker = next.node.clone();
        next.snapshot.generation.push('1');
        assert!(check(&next).is_err());
        Ok(())
    }
}
