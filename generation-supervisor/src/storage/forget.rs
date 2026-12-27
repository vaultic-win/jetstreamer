//! Final database-only retirement under the Store lock. The caller has already
//! confirmed landing and physical removal. A separate repair registry, if
//! present, is locked and checked for absence here. No filesystem or R2
//! mutations: the caller's transaction also retires the other references.
use super::*;
use serde_json::Value;

pub(crate) fn forget_landed(c: &Connection, node: &str, epoch: u64) -> Result<()> {
    check_node(node)?;
    ensure!(
        !c.is_autocommit(),
        "storage retirement requires the landing transaction"
    );
    let campaign = crate::state::get::<crate::state::Campaign>(c, "campaign")?
        .context("missing storage campaign")?;
    ensure!(
        campaign.node == node && !campaign.id.is_nil(),
        "wrong storage campaign"
    );
    let repair = format!("gs-repair-{}", campaign.id);
    let mut repair_root = None;
    let mut artifacts = BTreeMap::new();
    let mut sets = BTreeMap::new();
    let mut q = c.prepare(
        "SELECT id,node,version,data,blocker FROM storage_artifacts
         WHERE json_extract(data,'$.epoch')=?",
    )?;
    let mut rows = q.query([epoch])?;
    while let Some(row) = rows.next()? {
        let id: String = row.get(0)?;
        let owner: String = row.get(1)?;
        let a: Artifact = serde_json::from_str(row.get_ref(3)?.as_str()?)?;
        ensure!(
            (owner == node || (owner == repair && a.kind == Kind::Worktree && a.set.is_none()))
                && a.epoch == epoch
                && !a.id.is_nil()
                && a.id.to_string() == id
                && row.get::<_, u64>(2)? == a.version
                && a.phase == Removed
                && row.get::<_, Option<String>>(4)?.is_none()
                && a.lane.is_none()
                && a.consumers.is_empty(),
            "unresolved or foreign artifact {id}"
        );
        if owner != node {
            if repair_root.is_none() {
                check_node(&repair)?;
                let path = campaign.root.join(".repair");
                let identity: String = c.query_row(
                    "SELECT identity FROM storage_nodes WHERE node=? AND root=? AND scope IS NULL",
                    params![repair, path.to_str().context("non-UTF8 repair root")?],
                    |r| r.get(0),
                )?;
                let root = local::private_root(&path)?;
                fs2::FileExt::try_lock_exclusive(&root).context("repair storage in use")?;
                ensure!(
                    local::identity(&root)? == serde_json::from_str::<Identity>(&identity)?,
                    "repair storage root replaced"
                );
                repair_root = Some(root);
            }
            let root = repair_root.as_ref().context("missing repair registry")?;
            if let Some(parent) = &a.epoch_dir {
                let name = format!("epoch-{epoch}");
                if local::present(root, &name)? {
                    let dir = local::open_dir(root, &name)?;
                    ensure!(
                        &local::identity(&dir)? == parent && !local::present(&dir, &id)?,
                        "repair directory changed or repository reappeared"
                    );
                }
            } else {
                ensure!(
                    !local::present(root, &id)?,
                    "flat repair worktree reappeared"
                );
            }
        }
        removed(c, &a)?;
        cleared_sets(c, &owner, &a, &mut sets)?;
        artifacts.insert(id, (owner, a.version));
    }

    // Check every candidate before modifying any index. In particular, a set
    // imported from another node has a separate per-set decryption key.
    unclaimed(c, epoch, &artifacts, &sets)?;
    for (set, count) in sets {
        ensure!(
            c.execute(
                "DELETE FROM storage_objects WHERE set_id=?",
                [set.to_string()]
            )? == count,
            "scratch journal changed"
        );
        c.execute(
            "DELETE FROM storage_import_keys WHERE epoch=? AND set_id=?",
            params![epoch, set.to_string()],
        )?;
    }
    for (id, (owner, version)) in artifacts {
        c.execute(
            "DELETE FROM settings WHERE k IN ('received-proof:'||?1,'received-intent:'||?1)",
            [&id],
        )?;
        c.execute(
            "UPDATE settings SET v=json_remove(v,?1) WHERE k='rotation_decisions' AND json_type(v,?1) IS NOT NULL",
            [format!("$.items.\"{id}\"")],
        )?;
        ensure!(
            c.execute("DELETE FROM storage_journal WHERE id=?", [&id])? as u64 == version
                && c.execute(
                    "DELETE FROM storage_artifacts WHERE node=? AND id=? AND version=?",
                    params![owner, id, version]
                )? == 1,
            "storage journal changed"
        );
    }
    Ok(())
}

fn removed(c: &Connection, a: &Artifact) -> Result<()> {
    let id = a.id.to_string();
    let complete: bool = c.query_row(
        "SELECT min(version)=1 AND max(version)=?2 AND count(*)=?2
         FROM storage_journal WHERE id=?1",
        params![id, a.version],
        |r| r.get(0),
    )?;
    ensure!(complete, "incomplete artifact history {id}");
    let (event, proof, prior, intent): (String, String, String, String) = c.query_row(
        "SELECT f.event,f.proof,i.event,i.proof FROM storage_journal f JOIN storage_journal i
           ON i.id=f.id AND i.version=f.version-1 WHERE f.id=? AND f.version=?",
        params![id, a.version],
        |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)),
    )?;
    if a.kind == Kind::Worktree {
        ensure!(a.set.is_none() && c.query_row::<bool,_,_>(
            "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND version=1 AND event='allocate' AND proof=?)",
            params![id,a.creator], |r| r.get(0))?, "missing repository allocation");
    }
    if event == "repository never created" {
        ensure!(
            a.kind == Kind::Worktree
                && a.dir.is_none()
                && a.epoch_dir.is_some()
                && a.checkout.is_none()
                && a.proofs.is_empty()
                && a.released.is_empty()
                && a.set.is_none()
                && a.manifest.0.is_empty()
                && proof.is_empty()
                && matches!(
                    (a.version, prior.as_str()),
                    (2, "allocate") | (3, "repair repository plan")
                ),
            "unconfirmed repository allocation"
        );
        return Ok(());
    }
    ensure!(
        a.before.is_some() && a.after.is_some(),
        "missing removal measurements"
    );
    match (prior.as_str(), event.as_str()) {
        ("local removal intent", "removal confirmed") => {
            let (digest, before, gates): (String, Option<u64>, BTreeMap<Gate, String>) =
                serde_json::from_str(&intent)?;
            // Independent checkouts retain their original closure digest
            // only. Legacy Git-linked worktrees retain the full manifest.
            let independent = a.kind == Kind::Worktree && a.checkout.is_none();
            let bound = if independent {
                check_hash(&digest)?;
                a.manifest.0.is_empty() && c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND event='closed' AND proof=?)",
                    params![id, digest], |r|r.get(0))?
            } else {
                digest == a.manifest.digest()?
            };
            ensure!(
                before == a.before
                    && gates == a.proofs
                    && bound
                    && (a.kind != Kind::Worktree
                        || (a.dir.is_some() && a.blocker(false).is_none()))
                    && proof == serde_json::to_string(&(before, a.after))?,
                "changed removal confirmation {id}"
            );
        }
        ("held import removal intent", "held import removal confirmed")
        | ("landed superseded attempt removal intent", "superseded removal confirmed") => {
            let receipt: Value = serde_json::from_str(&proof)?;
            if prior == "landed superseded attempt removal intent" {
                let detail: Value = serde_json::from_str(&intent)?;
                if a.set.is_some() || detail.get("returned_snapshot").is_some() {
                    ensure!(detail["returned_snapshot"] == superseded::returned_history(c,a)?
                        && detail["epoch"] == a.epoch && detail["attempt"] == 1
                        && detail["artifact"]==id && detail["artifacts"][0]==id
                        && detail["manifest"]==a.manifest.digest()?
                        && detail["superseded"]==receipt["superseded"]
                        && detail["landing"]==receipt["landing"]
                        && c.query_row::<bool,_,_>(
                            "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='superseded_retired' AND data=? AND sha=?)",
                            params![a.epoch,proof,sha(proof.as_bytes())], |r| r.get(0))?,
                        "changed superseded return proof");
                }
            } else {
                ensure!(a.set.is_none(), "held import has scratch history");
            }
            ensure!(
                a.kind != Kind::Worktree
                    && receipt["artifact"] == id
                    && receipt["intent"] == sha(intent.as_bytes())
                    && receipt["before"].as_u64() == a.before
                    && receipt["after"].as_u64() == a.after,
                "changed retirement confirmation {id}"
            );
        }
        _ => bail!("unconfirmed removal {id}"),
    }
    Ok(())
}

// A second spill replaces Artifact.set, but the first set's object journal
// survives. Walk *all* restore receipts and require a matching terminal entry
// and complete object history for each, including the manifest itself.
pub(super) fn cleared_sets(
    c: &Connection,
    node: &str,
    a: &Artifact,
    sets: &mut BTreeMap<Uuid, usize>,
) -> Result<()> {
    let id = a.id.to_string();
    let starts: usize = c.query_row(
        "SELECT count(*) FROM storage_journal WHERE id=? AND event IN ('upload intent','received scratch')",
        [&id], |r| r.get(0))?;
    if starts == 0 && a.set.is_none() {
        return Ok(());
    }
    let current = a.set.as_ref().context("missing scratch history")?.id()?;
    let scope: ScratchScope = serde_json::from_str(&c.query_row::<String, _, _>(
        "SELECT scope FROM storage_nodes WHERE node=?",
        [node],
        |r| r.get(0),
    )?)?;
    scope.validate()?;
    ensure!(scope.node == node, "foreign scratch enrollment");
    let mut q = c.prepare(
        "SELECT r.proof,p.event,p.proof,d.proof,r.version
         FROM storage_journal r JOIN storage_journal p ON p.id=r.id AND p.version=r.version+1
         JOIN storage_journal d ON d.id=r.id AND d.version=r.version+2
         WHERE r.id=? AND r.event='durable restore receipt'
           AND d.event='all scratch keys confirmed absent' ORDER BY r.version",
    )?;
    let mut rows = q.query([&id])?;
    let mut restored = 0;
    let mut last = None;
    while let Some(row) = rows.next()? {
        let raw = row.get_ref(0)?.as_str()?;
        let (set, index, installed, accepted): (Uuid, String, String, BTreeMap<String, String>) =
            serde_json::from_str(raw)?;
        let receipt = sha(raw.as_bytes());
        check_hash(&index)?;
        check_hash(&installed)?;
        check_hash(row.get_ref(2)?.as_str()?)?;
        ensure!(
            !set.is_nil()
                && !accepted.is_empty()
                && accepted
                    .iter()
                    .all(|(who, proof)| a.released.contains(who) && check_hash(proof).is_ok())
                && row.get_ref(1)?.as_str()? == "conditional cleanup authority"
                && row.get_ref(3)?.as_str()? == receipt,
            "unconfirmed scratch cleanup {set}"
        );
        // Find the exact version of the archive layout in use at the time.
        // Older transfers may have upgraded their volume packing in place.
        let (event, mut manifest): (String, String) = c.query_row(
            "SELECT event,proof FROM storage_journal WHERE id=? AND version<?
             AND event IN ('upload intent','indexed archive upgrade','received scratch')
             ORDER BY version DESC LIMIT 1",
            params![id, row.get::<_, u64>(4)?],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        let imported = event == "received scratch";
        ensure!(
            imported
                == c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_import_keys WHERE set_id=? AND epoch=?)",
                    params![set.to_string(), a.epoch],
                    |r| r.get(0)
                )?,
            "unbound scratch import {set}"
        );
        if set == current {
            let (saved, digest, confirmations): (String, String, String) = c.query_row(
                "SELECT json_extract(data,'$.set.manifest'),json_extract(data,'$.set.receipt'),
                        json_extract(data,'$.set.accepted') FROM storage_artifacts WHERE id=?",
                [&id],
                |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
            )?;
            ensure!(
                (imported || saved == manifest)
                    && digest == receipt
                    && accepted
                        == serde_json::from_str::<BTreeMap<String, String>>(&confirmations)?
                    && installed == a.manifest.digest()?,
                "scratch receipt changed"
            );
            manifest = saved;
        }
        let (layout, space) = if imported && set != current {
            // After another rotation the received ticket's original manifest
            // is no longer in Artifact.set. Only the epoch-keyed, indexed
            // snapshot layout can be transferred. Reconstruct every data key
            // from the restored blocks and the index key from its receipt.
            ensure!(
                a.kind == Kind::Snapshot
                    && restored == 0
                    && accepted.len() == 1
                    && accepted.contains_key(&format!("controller-{set}")),
                "unexpected imported scratch history {set}"
            );
            (Some(archive::Layout::new(0)), ObjectSpace::Epoch(a.epoch))
        } else {
            let m: Spill = serde_json::from_str(&manifest)?;
            ensure!(
                sha(manifest.as_bytes()) == index
                    && m.set == set
                    && m.epoch == a.epoch
                    && m.artifact == a.id
                    && m.consumers.iter().eq(accepted.keys())
                    && if imported {
                        m.epoch_keys
                            && m.scope.bucket == scope.bucket
                            && m.scope.account == scope.account
                    } else {
                        m.scope == scope
                    },
                "scratch manifest changed {set}"
            );
            (
                m.archive,
                if m.epoch_keys {
                    ObjectSpace::Epoch(a.epoch)
                } else {
                    ObjectSpace::Legacy
                },
            )
        };
        let expected = archive::volumes_in_space(&scope, set, &a.manifest, layout, space)?;
        ensure!(!expected.is_empty(), "missing scratch data {set}");
        let prefix = match space {
            ObjectSpace::Epoch(n) => format!("{}epoch-{n}/", ScratchScope::SHARED_PREFIX),
            ObjectSpace::Legacy => scope.prefix(),
            ObjectSpace::Probe => bail!("probe is not an artifact"),
        };
        let keys = expected
            .into_iter()
            .map(|o| o.key())
            .chain(std::iter::once(format!("{prefix}{set}/manifest-{index}")));
        let count = objects(c, set, keys)?;
        ensure!(
            sets.insert(set, count).is_none(),
            "shared scratch set {set}"
        );
        restored += 1;
        last = Some(set);
    }
    ensure!(
        starts == restored && last == Some(current),
        "unfinished scratch journal {id}"
    );
    Ok(())
}

// Read only the scratch index fields needed to replay its object-key layout.
// The journaled index digest covers the whole original manifest. The restored
// tree has new inodes, but its ordered blocks must reproduce the same keys.
#[derive(Deserialize)]
struct Spill {
    artifact: Uuid,
    epoch: u64,
    set: Uuid,
    scope: ScratchScope,
    consumers: BTreeSet<String>,
    archive: Option<archive::Layout>,
    #[serde(default)]
    epoch_keys: bool,
}

fn objects(c: &Connection, set: Uuid, expected: impl Iterator<Item = String>) -> Result<usize> {
    let mut q = c.prepare(
        "SELECT ordinal,binding,etag,delete_intent,absent_at FROM storage_objects
         WHERE set_id=? ORDER BY ordinal",
    )?;
    let mut rows = q.query([set.to_string()])?;
    let mut count = 0;
    for key in expected {
        let row = rows.next()?.context("missing scratch object history")?;
        ensure!(
            row.get::<_, usize>(0)? == count
                && row.get_ref(1)?.as_str()? == key
                && !Uuid::parse_str(row.get_ref(3)?.as_str()?)?.is_nil()
                && row.get::<_, i64>(4)? > 0,
            "incomplete scratch deletion {set}"
        );
        remote::valid_tag(row.get_ref(2)?.as_str()?)?;
        count += 1;
    }
    ensure!(rows.next()?.is_none(), "unexpected scratch object {set}");
    Ok(count)
}

fn unclaimed(
    c: &Connection,
    epoch: u64,
    artifacts: &BTreeMap<String, (String, u64)>,
    sets: &BTreeMap<Uuid, usize>,
) -> Result<()> {
    let ids = serde_json::to_string(artifacts)?;
    let scratch = serde_json::to_string(sets)?;
    let busy: bool = c.query_row(
        "WITH ids AS (SELECT key AS id FROM json_each(?2)),
              sets AS (SELECT key AS id FROM json_each(?3))
         SELECT EXISTS(SELECT 1 FROM storage_outgoing WHERE epoch=?1
                    OR EXISTS(SELECT 1 FROM ids WHERE instr(CAST(body AS TEXT),id))
                    OR EXISTS(SELECT 1 FROM sets WHERE instr(CAST(body AS TEXT),id)))
         OR EXISTS(SELECT 1 FROM storage_import_keys WHERE (epoch=?1) != (set_id IN sets))
         OR EXISTS(SELECT 1 FROM storage_objects WHERE binding GLOB ?4 AND set_id NOT IN sets)
         OR EXISTS(SELECT 1 FROM epochs e, json_each(e.data,'$.artifacts') a
                    WHERE (e.epoch=?1) != (a.value IN ids))
         OR EXISTS(SELECT 1 FROM epochs WHERE epoch=?1 AND (json_extract(data,'$.owner') IS NOT NULL
                    OR json_extract(data,'$.operation') IS NOT NULL OR json_extract(data,'$.held')))
         OR EXISTS(SELECT 1 FROM effects WHERE result IS NULL AND
                    (epoch=?1 OR EXISTS(SELECT 1 FROM ids WHERE instr(spec,id))))
         OR EXISTS(SELECT 1 FROM tickets WHERE result IS NULL AND
                    (epoch=?1 OR EXISTS(SELECT 1 FROM ids WHERE instr(request,id))))
         OR EXISTS(SELECT 1 FROM settings WHERE k GLOB 'legacy_lane_import:*' AND json_extract(v,'$.epoch')=?1)
         OR EXISTS(SELECT 1 FROM settings WHERE k='offload_blockers'
                    AND EXISTS(SELECT 1 FROM json_each(v) WHERE key IN ids OR json_extract(value,'$.epoch')=?1))
         OR EXISTS(SELECT 1 FROM settings WHERE k='offload_eligible'
                    AND EXISTS(SELECT 1 FROM json_each(v,'$[1]') WHERE key IN ids))
         OR EXISTS(SELECT 1 FROM storage_artifacts WHERE json_extract(data,'$.set') IS NOT NULL
                    AND ((id NOT IN ids AND (json_extract(json_extract(data,'$.set.manifest'),'$.set') IN sets
                      OR json_extract(json_extract(data,'$.set.manifest'),'$.artifact') IN ids))
                      OR EXISTS(SELECT 1 FROM json_each(data,'$.set.repair.artifacts') r
                                WHERE (storage_artifacts.id IN ids) != (r.value IN ids))))
         OR EXISTS(SELECT 1 FROM settings s,json_each(s.v,'$.artifacts') a
                    WHERE s.k GLOB 'superseded:*' AND json_extract(s.v,'$.epoch')!=?1 AND a.value IN ids)
         OR EXISTS(SELECT 1 FROM storage_journal WHERE id NOT IN ids
                    AND CASE WHEN event='durable restore receipt' THEN json_extract(proof,'$[0]') IN sets
                             WHEN event IN ('upload intent','indexed archive upgrade') THEN json_extract(proof,'$.set') IN sets END)",
        params![epoch, ids, scratch, format!("{}epoch-{epoch}/*", ScratchScope::SHARED_PREFIX)], |r| r.get(0))?;
    ensure!(!busy, "epoch storage still claimed, shared or unresolved");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        state::{Campaign, State, put},
        storage::tests::{Backend, closed, reserve},
    };

    fn setup() -> Result<(tempfile::TempDir, State)> {
        let tmp = tempfile::tempdir()?;
        let config = Campaign::new("test-node".into(), 229, 230, tmp.path().join("data"))?;
        let db = State::open(&tmp.path().join("state"), Some(config), true)?;
        Ok((tmp, db))
    }

    fn store(db: &State) -> Result<Store<'_>> {
        let mut s = Store::open(
            &db.conn,
            &db.config.node,
            &db.config.root,
            db.generation as u64,
        )?;
        s.probe = Some(|_| Ok(()));
        Ok(s)
    }

    #[test]
    fn retirement_rolls_back_with_parent_and_does_not_reappear_on_restart() -> Result<()> {
        let (_tmp, db) = setup()?;
        let s = store(&db)?;
        let id = closed(&s, Kind::Cache)?;
        s.prove(id, Gate::Obsolete, &sha(b"done"))?;
        s.sweep()?;
        let other = s.allocate(230, Kind::Snapshot, "still-needed")?;
        put(&db.conn, &format!("received-proof:{other}"), &sha(b"other"))?;
        assert!(forget_landed(&db.conn, "test-node", 229).is_err());
        let tx = db.conn.unchecked_transaction()?;
        forget_landed(&tx, "test-node", 229)?;
        tx.rollback()?;
        assert_eq!(s.load(id)?.phase, Removed);
        db.transaction(|c| forget_landed(c, "test-node", 229))?;
        assert_eq!(
            db.conn.query_row(
                "SELECT count(*) FROM storage_journal WHERE id=?",
                [id.to_string()],
                |r| r.get::<_, usize>(0)
            )?,
            0
        );
        assert_eq!(
            crate::state::get::<String>(&db.conn, &format!("received-proof:{other}"))?,
            Some(sha(b"other"))
        );
        let dir = db.dir.clone();
        drop(s);
        drop(db);
        let db = State::open(&dir, None, true)?;
        let rows = store(&db)?.recover(None)?;
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].id, other);
        Ok(())
    }

    #[test]
    fn live_shared_foreign_or_incomplete_artifacts_protect_the_whole_epoch() -> Result<()> {
        let (_tmp, db) = setup()?;
        let s = store(&db)?;
        let id = closed(&s, Kind::Cache)?;
        s.prove(id, Gate::Obsolete, &sha(b"done"))?;
        let other = closed(&s, Kind::Snapshot)?;
        s.sweep()?;
        assert!(
            db.transaction(|c| forget_landed(c, "test-node", 229))
                .is_err()
        );
        s.prove(other, Gate::Obsolete, &sha(b"done"))?;
        s.sweep()?;
        for mutation in [
            "UPDATE storage_artifacts SET node='other' WHERE id=?1",
            "UPDATE storage_artifacts SET data=json_set(data,'$.consumers',json_array('reader')) WHERE id=?1",
            "DELETE FROM storage_journal WHERE id=?1 AND event='removal confirmed'",
            "UPDATE storage_journal SET proof='[]' WHERE id=?1 AND event='local removal intent'",
            "UPDATE epochs SET data=json_set(data,'$.artifacts',json_array(?1)) WHERE epoch=230",
            "INSERT INTO storage_outgoing VALUES(229,?1)",
            "INSERT INTO storage_import_keys VALUES(?1,229,zeroblob(32))",
            "INSERT INTO effects VALUES('reader',230,1,1,'read',?1,NULL)",
        ] {
            let tx = db.conn.unchecked_transaction()?;
            assert_eq!(tx.execute(mutation, [id.to_string()])?, 1);
            assert!(forget_landed(&tx, "test-node", 229).is_err(), "{mutation}");
            assert_eq!(
                tx.query_row("SELECT count(*) FROM storage_artifacts", [], |r| r
                    .get::<_, usize>(0))?,
                2
            );
            tx.rollback()?;
        }
        db.transaction(|c| forget_landed(c, "test-node", 229))
    }

    #[test]
    fn only_this_campaign_can_forget_its_absent_repair_worktrees() -> Result<()> {
        let (_tmp, db) = setup()?;
        let _store = store(&db)?;
        put(&db.conn, "pause", &false)?;
        let node = format!("gs-repair-{}", db.config.id);
        let root = db.config.root.join(".repair");
        crate::state::private(&root)?;
        let mut repairs = Store::open(&db.conn, &node, &root, db.generation as u64)?;
        repairs.probe = Some(|_| Ok(()));
        let unplanned = repairs.allocate_epoch(229, Kind::Worktree, "ticket-a")?;
        let planned = repairs.allocate_epoch(229, Kind::Worktree, "ticket-b")?;
        repairs.plan_repository(planned, &"a".repeat(40), 1, "candidate")?;
        // Model a crash after the private directory was registered, before
        // Git started. The real sweeper closes and retires this partial tree.
        let partial = repairs.allocate_epoch(229, Kind::Worktree, "ticket-c")?;
        repairs.plan_repository(partial, &"b".repeat(40), 1, "candidate")?;
        let mut a = repairs.load(partial)?;
        let (parent, leaf) = repairs.location(&a)?;
        a.dir = Some(local::identity(&local::mkdir(&parent, &leaf)?)?);
        repairs.save(&mut a, Writing, "epoch repository intent", "{}")?;
        assert!(
            repairs
                .sweep_repositories()?
                .iter()
                .all(|r| r.phase == Removed)
        );
        let forget = || db.transaction(|c| forget_landed(c, "test-node", 229));
        assert!(forget().is_err(), "repair registry still locked");
        drop(repairs);
        for mutation in [
            "UPDATE storage_artifacts SET node='gs-repair-00000000-0000-0000-0000-000000000000' WHERE id=?1",
            "UPDATE storage_artifacts SET data=json_set(data,'$.kind','Snapshot') WHERE id=?1",
            "UPDATE storage_nodes SET root='/wrong' WHERE node=(SELECT node FROM storage_artifacts WHERE id=?1)",
            "UPDATE storage_nodes SET identity='{}' WHERE node=(SELECT node FROM storage_artifacts WHERE id=?1)",
            "UPDATE storage_journal SET proof='other' WHERE id=?1 AND event='closed'",
        ] {
            let tx = db.conn.unchecked_transaction()?;
            assert_eq!(tx.execute(mutation, [partial.to_string()])?, 1);
            assert!(forget_landed(&tx, "test-node", 229).is_err(), "{mutation}");
            tx.rollback()?;
        }
        let path = root.join("epoch-229").join(unplanned.to_string());
        std::fs::create_dir(&path)?;
        assert!(forget().is_err(), "unregistered directory reappeared");
        std::fs::remove_dir(path)?;
        forget()?;
        assert!(explain(&db.conn, &node)?.is_empty());
        let _reopened = Store::open(&db.conn, &node, &root, db.generation as u64)?;
        Ok(())
    }

    #[test]
    fn earlier_scratch_generations_need_their_own_deletion_receipts() -> Result<()> {
        let (_tmp, db) = setup()?;
        let s = store(&db)?;
        let id = closed(&s, Kind::Snapshot)?;
        let b = Backend::new();
        let mut sets = Vec::new();
        for _ in 0..2 {
            let set = s.park_for_controller(id, sha(b"qualified"), reserve(), &b)?;
            sets.push(set.to_string());
            s.restore(id, set, reserve(), &b)?;
            let user = format!("controller-{set}");
            s.accept_restore(id, set, &user, &sha(b"received"), &b)?;
            s.release(id, &user)?;
            for gate in [
                Gate::Drained,
                Gate::NoStagedUsers,
                Gate::SafeForScratch,
                Gate::RestartQualified,
            ] {
                s.prove(id, gate, &sha(b"qualified"))?;
            }
        }
        s.prove(id, Gate::Obsolete, &sha(b"done"))?;
        s.sweep()?;
        assert_eq!(s.load(id)?.phase, Removed);
        for mutation in [
            "UPDATE storage_objects SET absent_at=NULL WHERE set_id=? AND ordinal=0",
            "UPDATE storage_objects SET delete_intent=NULL WHERE set_id=? AND ordinal=0",
            "DELETE FROM storage_objects WHERE set_id=? AND ordinal=1",
            "UPDATE storage_objects SET binding=substr(binding,1,length(binding)-64)||printf('%064d',1) WHERE set_id=? AND ordinal=0",
            "INSERT INTO storage_import_keys VALUES(?,230,zeroblob(32))",
        ] {
            let tx = db.conn.unchecked_transaction()?;
            assert_eq!(tx.execute(mutation, [&sets[0]])?, 1);
            assert!(forget_landed(&tx, "test-node", 229).is_err(), "{mutation}");
            tx.rollback()?;
        }
        db.transaction(|c| forget_landed(c, "test-node", 229))?;
        assert_eq!(
            db.conn
                .query_row("SELECT count(*) FROM storage_objects", [], |r| r
                    .get::<_, usize>(0))?,
            0
        );
        assert_eq!(
            db.conn.query_row(
                "SELECT count(*) FROM storage_nodes WHERE scope IS NOT NULL",
                [],
                |r| r.get::<_, usize>(0)
            )?,
            1
        );
        Ok(())
    }
}
