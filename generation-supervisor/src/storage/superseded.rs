//! A failed replay's files are disposable only after a different verified
//! attempt landed. Never certify a partial JET as a delivered archive.
use super::*;
use crate::engine::interruption;
use crate::engine::retirement::automatic;
use crate::{engine::landed::Permit, executor::Order, state};
use agave::automatic::Disposal;
use serde_json::json;
use std::os::unix::ffi::OsStrExt;

pub(crate) mod agave;

const INTENT: &str = "landed superseded attempt removal intent";
// In particular the ordinary cache/snapshot sweeper must never finish our
// interrupted intent using a stale R2 check. Keep this pin through fsync.
pub(super) const PIN: &str = "landed-attempt-retirement";

fn genesis(entry: &local::Entry) -> bool {
    !entry.directory
        && entry.path == "genesis.bin"
        && entry.size == 132_347
        && entry.hash == "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0"
}

fn compact_path(item: &local::Entry) -> bool {
    item.path == "compact-indexes" || item.path.starts_with("compact-indexes/")
}

// The same tree must be recognizable before JET removal and after landing.
// A failed fetch can leave an empty directory or part of an index pair.
pub(crate) fn check_compact(m: &Manifest, epoch: u64) -> Result<()> {
    let mut indexes = BTreeMap::new();
    let mut dirs = BTreeSet::new();
    let mut seen = BTreeSet::new();
    for item in m.0.iter().filter(|e| compact_path(e)) {
        ensure!(
            seen.insert(item.path.as_str())
                && if item.directory {
                    item.mode == 0o700 && item.size == 0
                } else {
                    matches!(item.mode, 0o400 | 0o600)
                },
            "duplicate or untrusted compact index member"
        );
        if item.path == "compact-indexes" {
            ensure!(item.directory, "unexpected compact index root");
            continue;
        }
        ensure!(
            seen.contains("compact-indexes"),
            "missing compact index root"
        );
        let rest = item
            .path
            .strip_prefix("compact-indexes/")
            .context("compact index path")?;
        let (number, leaf) = rest.split_once('/').unwrap_or((rest, ""));
        let n = number.parse::<u64>()?;
        ensure!(
            number == n.to_string() && (epoch.saturating_sub(1)..=epoch).contains(&n),
            "foreign attempt compact index"
        );
        if item.directory {
            ensure!(
                rest == number && dirs.insert(n),
                "nested compact index directory"
            );
        } else {
            let (cid, _) = lanes::index_name(n, leaf).context("unknown compact index")?;
            ensure!(
                dirs.contains(&n)
                    && *indexes.entry(n).or_insert(cid) == cid
                    && cid
                        .bytes()
                        .all(|b| b.is_ascii_lowercase() || (b'2'..=b'7').contains(&b)),
                "unbound attempt compact index"
            );
        }
    }
    Ok(())
}

fn check_output(m: &Manifest, epoch: u64) -> Result<()> {
    check_compact(m, epoch)?;
    let jet = format!("epoch-{epoch}.jet");
    for item in m.0.iter().skip(1).filter(|e| !compact_path(e)) {
        // An archive checksum, batch receipt, neighboring epoch, staging
        // name or unexpected directory may have independent custody.
        ensure!(
            (!item.directory && item.path == jet) || genesis(item),
            "unrecognized or committed attempt output"
        );
    }
    Ok(())
}

// Only the separate, committed A6 removal can explain a missing partial
// archive in the original manifest. On resume the disk may hold only a
// prefix, so always use that manifest and the original interruption drain.
fn reviewed_output(c: &Connection, m: &Manifest, drain: &str) -> Result<()> {
    let removed = interruption::output::removed(c)?;
    interrupted_output(c, m, drain, removed)?;
    if removed {
        interruption::output::check_retired_manifest(c, m)?;
    }
    Ok(())
}

fn interrupted_output(c: &Connection, m: &Manifest, drain: &str, removed: bool) -> Result<()> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=1000 AND kind='interruption_drain' AND sha=?",
        [drain],
        |r| r.get(0),
    )?;
    ensure!(state::sha(&raw) == drain, "changed A6 drain evidence");
    let stopped: serde_json::Value = serde_json::from_str(&raw)?;
    let id: crate::replay::Identity = serde_json::from_value(stopped["output"].clone())?;
    check_compact(m, 1000)?;
    let [root, indexes, rest @ .., preset] = m.0.as_slice() else {
        bail!("A6 output differs from the reviewed removal record")
    };
    let compact = if removed {
        rest
    } else {
        let (jet, compact) = rest
            .split_last()
            .context("missing interrupted A6 archive")?;
        ensure!(
            !jet.directory
                && jet.path == "epoch-1000.jet"
                && jet.matches_archive(&id)
                && json!(jet)["allocated"] == 2_391_814_144u64,
            "changed interrupted A6 archive"
        );
        compact
    };
    ensure!(
        stopped["operation"] == interruption::OPERATION
            && interruption::partial(&id)
            && root.directory
            && root.path.is_empty()
            && root.mode == 0o700
            && json!(root.identity())["dev"] == id.device
            && indexes.path == "compact-indexes"
            && json!(indexes.identity())["inode"] == 191_102_977
            && compact.iter().all(compact_path)
            && m.0.iter().all(|e| e.uid == id.uid
                && e.gid == id.gid
                && e.identity().same_mount(root.identity()))
            && genesis(preset)
            && preset.mode == 0o400,
        "changed interrupted A6 output custody"
    );
    Ok(())
}

#[cfg(test)]
fn interruption_fixture() -> Result<(Connection, String, Manifest)> {
    let c = Connection::open_in_memory()?;
    c.execute("CREATE TABLE evidence(epoch,kind,sha,data)", [])?;
    let stopped = json!({"operation":interruption::OPERATION,"output":{
        "device":64512,"inode":191_046_183,"mode":0o100600,"uid":1000,"gid":1001,
        "link_count":1,"length":2_391_808_853u64,"modified_seconds":1798442948,"modified_nanoseconds":542573430,
        "changed_seconds":1798442948,"changed_nanoseconds":542573430
    }})
    .to_string();
    let digest = state::sha(&stopped);
    c.execute(
        "INSERT INTO evidence VALUES(1000,'interruption_drain',?,?)",
        params![digest, stopped],
    )?;
    let file: local::Entry = serde_json::from_value(json!({
        "id":{"dev":64512,"inode":191_046_183,"mount":1},
        "path":"epoch-1000.jet","directory":false,"uid":1000,"gid":1001,"mode":0o600,
        "size":2_391_808_853u64,"allocated":2_391_814_144u64,
        "modified":[1798442948,542573430],"changed":[1798442948,542573430],
        "hash":sha(b"fixture"),"parts":[]
    }))?;
    let mut root = file.clone();
    root.directory = true;
    root.path.clear();
    root.mode = 0o700;
    root.size = 0;
    root.hash.clear();
    let mut indexes = json!(root);
    indexes["path"] = json!("compact-indexes");
    indexes["id"]["inode"] = json!(191_102_977);
    let indexes = serde_json::from_value(indexes)?;
    let mut preset = file.clone();
    preset.path = "genesis.bin".into();
    preset.size = 132_347;
    preset.mode = 0o400;
    preset.hash = "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0".into();
    Ok((c, digest, Manifest(vec![root, indexes, file, preset])))
}

#[test]
fn compact_indexes_require_known_directories_and_one_cid_per_epoch() -> Result<()> {
    let (c, drain, mut m) = interruption_fixture()?;
    let cid = format!("bafyrei{}", "a".repeat(52));
    let mut dir = m.0[1].clone();
    dir.path = "compact-indexes/1000".into();
    let mut file = m.0[2].clone();
    file.path = format!("{}/epoch-1000-{cid}-mainnet-slot-to-cid.index", dir.path);
    let mut second = file.clone();
    second.path = file.path.replace("slot-to-cid", "cid-to-offset-and-size");
    second.mode = 0o400;
    m.0.splice(2..2, [dir, second, file]);
    check_output(&m, 1000)?;
    interrupted_output(&c, &m, &drain, false)?;
    m.0.remove(5);
    interrupted_output(&c, &m, &drain, true)?;
    // A different epoch may use its own CID.
    let mut earlier = m.clone();
    let other_cid = format!("bafyrei{}", "b".repeat(52));
    for mut e in m.0[2..5].iter().cloned() {
        e.path = e.path.replace("1000", "999").replace(&cid, &other_cid);
        earlier.0.insert(earlier.0.len() - 1, e);
    }
    check_compact(&earlier, 1000)?;
    check_compact(&Manifest::default(), 1000)?;
    for position in [1, 2] {
        let mut orphan = m.clone();
        orphan.0.remove(position);
        assert!(check_compact(&orphan, 1000).is_err());
    }
    for (field, value) in [
        ("/1/mode", json!(0o777)),
        ("/2/path", json!("compact-indexes/01000")),
        ("/2/path", json!("compact-indexes/998")),
        ("/2/path", json!("compact-indexes/1001")),
        ("/2/path", json!("compact-indexes/1000/")),
        ("/2/path", json!("compact-indexes/1000/subdir")),
        ("/2/directory", json!(false)),
        ("/3/path", json!(m.0[4].path)),
        ("/3/path", json!("compact-indexes/1000/unrelated")),
        ("/3/path", json!(m.0[3].path.replace("aaaa", "bbbb"))),
        ("/3/path", json!(m.0[3].path.replace("aaaa", "1111"))),
        (
            "/3/path",
            json!(m.0[3].path.replace("epoch-1000-", "epoch-999-")),
        ),
        ("/4/directory", json!(true)),
        ("/4/mode", json!(0o644)),
    ] {
        let mut v = json!(m);
        *v.pointer_mut(field).unwrap() = value;
        let altered = serde_json::from_value(v)?;
        assert!(check_compact(&altered, 1000).is_err(), "{field}");
        assert!(check_output(&altered, 1000).is_err(), "{field}");
    }
    Ok(())
}

#[test]
fn interrupted_output_keeps_the_partial_jet_identity() -> Result<()> {
    let (c, digest, manifest) = interruption_fixture()?;
    let [root, indexes, file, preset] = manifest.0.as_slice() else {
        unreachable!()
    };
    let check = |m: &Manifest| interrupted_output(&c, m, &digest, false);
    check(&manifest)?;
    assert!(check(&Manifest::default()).is_err());
    for index in 0..manifest.0.len() {
        let mut missing = manifest.clone();
        missing.0.remove(index);
        assert!(check(&missing).is_err());
    }
    let mut extra = manifest.clone();
    extra.0.push(preset.clone());
    assert!(check(&extra).is_err());
    let mut forged = manifest.clone();
    forged.0[3].hash = sha(b"foreign");
    assert!(check(&forged).is_err());
    forged.0[3] = preset.clone();
    forged.0[3].mode = 0o600;
    assert!(check(&forged).is_err());
    for (field, value) in [
        ("/id/dev", json!(0)),
        ("/id/inode", json!(191_046_160)),
        ("/allocated", json!(512)),
        ("/size", json!(0)),
        ("/mode", json!(0o644)),
        ("/uid", json!(0)),
        ("/gid", json!(0)),
        ("/directory", json!(true)),
        ("/path", json!("epoch-1000.jet.sha256")),
        ("/modified/1", json!(3)),
        ("/changed/0", json!(1)),
    ] {
        let mut changed = serde_json::to_value(&file)?;
        *changed.pointer_mut(field).unwrap() = value;
        let m = Manifest(vec![
            root.clone(),
            indexes.clone(),
            serde_json::from_value(changed)?,
            preset.clone(),
        ]);
        assert!(check(&m).is_err(), "{field}");
    }
    c.execute("UPDATE evidence SET data='{}'", [])?;
    assert!(check(&manifest).is_err());
    Ok(())
}

#[test]
fn interrupted_output_accepts_only_the_committed_layout_on_resume() -> Result<()> {
    let (c, drain, both) = interruption_fixture()?;
    let mut retired = both.clone();
    retired.0.remove(2);
    for (manifest, removed) in [(&both, false), (&retired, true)] {
        let saved: Manifest = serde_json::from_slice(&serde_json::to_vec(manifest)?)?;
        interrupted_output(&c, &saved, &drain, removed)?;
        assert!(interrupted_output(&c, &saved, &drain, !removed).is_err());
        assert!(interrupted_output(&c, &saved, &sha(b"other drain"), removed).is_err());
        for len in 0..saved.0.len() {
            let prefix = Manifest(saved.0[..len].to_vec());
            assert!(interrupted_output(&c, &prefix, &drain, removed).is_err());
        }
    }
    for (field, value) in [
        ("/0/mode", json!(0o755)),
        ("/0/uid", json!(0)),
        ("/1/id/inode", json!(191_102_978)),
        ("/1/id/mount", json!(2)),
        ("/1/directory", json!(false)),
        ("/1/mode", json!(0o755)),
        ("/1/gid", json!(0)),
        ("/2/directory", json!(true)),
        ("/2/mode", json!(0o600)),
        ("/2/path", json!("epoch-1000.jet")),
        ("/2/hash", json!(sha(b"other genesis"))),
        ("/2/size", json!(132_348)),
        ("/2/gid", json!(0)),
        ("/2/uid", json!(0)),
    ] {
        let mut changed = serde_json::to_value(&retired)?;
        *changed.pointer_mut(field).unwrap() = value;
        let altered = serde_json::from_value(changed)?;
        assert!(
            interrupted_output(&c, &altered, &drain, true).is_err(),
            "{field}"
        );
    }
    Ok(())
}

#[test]
fn retired_partial_still_requires_the_original_interrupted_identity() -> Result<()> {
    let (c, drain, mut retired) = interruption_fixture()?;
    retired.0.remove(2);
    let raw: String = c.query_row("SELECT data FROM evidence", [], |r| r.get(0))?;
    for (field, value) in [
        ("/operation", json!(Uuid::new_v4())),
        ("/output/inode", json!(191_046_184)),
        ("/output/length", json!(2_391_808_854u64)),
        ("/output/device", json!(0)),
        ("/output/link_count", json!(2)),
        ("/output/mode", json!(0o100400)),
    ] {
        let mut changed: serde_json::Value = serde_json::from_str(&raw)?;
        *changed.pointer_mut(field).unwrap() = value;
        let changed = changed.to_string();
        let foreign = state::sha(&changed);
        c.execute(
            "UPDATE evidence SET data=?,sha=?",
            params![changed, foreign],
        )?;
        assert!(
            interrupted_output(&c, &retired, &drain, true).is_err(),
            "{field}"
        );
        assert!(
            interrupted_output(&c, &retired, &foreign, true).is_err(),
            "{field}"
        );
    }
    Ok(())
}

#[test]
fn interrupted_output_journal_must_survive_until_guardian_retirement() -> Result<()> {
    let (c, drain, manifest) = interruption_fixture()?;
    c.execute_batch(
        "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT);
         CREATE TABLE events(seq INTEGER PRIMARY KEY,epoch,kind,at,data);
         CREATE TABLE storage_artifacts(id,node,version,data);
         CREATE TABLE storage_journal(id,version,event,proof);",
    )?;
    let closed = interruption::Closed {
        drain,
        artifacts: std::array::from_fn(|_| Uuid::new_v4()),
        observed: 1,
        order_sha256: sha(b"order"),
        owner_sha256: sha(b"owner"),
        progress_sha256: sha(b"progress"),
        spawn_sha256: sha(b"spawn"),
    };
    let id = closed.artifacts[2].to_string();
    let data = json!({"id":id,"epoch":1000,"creator":"e1000-a6","kind":"Archive",
        "generation":27,"version":5,"phase":"Removed","manifest":manifest,
        "proofs":{},"consumers":[],"released":["e1000-a6"]});
    let intent = json!({"operation":interruption::OPERATION,"artifacts":closed.artifacts,
        "epoch":1000,"attempt":6,"artifact":id,"drain":closed.drain,
        "manifest":manifest.digest()?})
    .to_string();
    let receipt = json!({"artifact":id,"intent":state::sha(&intent)});
    c.execute(
        "INSERT INTO storage_artifacts VALUES(?,'node',5,?)",
        params![id, data.to_string()],
    )?;
    c.execute(
        "INSERT INTO storage_journal VALUES(?1,4,?2,?3),(?1,5,'superseded removal confirmed',?4)",
        params![id, INTENT, intent, receipt.to_string()],
    )?;
    let check = || Store::check_retired_interruption(&c, "node", &closed);
    check()?;
    for sql in [
        "UPDATE storage_artifacts SET version=4",
        "UPDATE storage_artifacts SET data=json_set(data,'$.phase','Removing')",
        "UPDATE storage_artifacts SET data=json_remove(data,'$.manifest[1]')",
        "UPDATE storage_journal SET proof='{}' WHERE version=5",
        "DELETE FROM storage_journal WHERE version=4",
        "INSERT INTO events(epoch,kind,data) VALUES(1000,'interrupted_output_removed','{}')",
        "INSERT INTO settings VALUES('interrupted-output:1000:6','{}')",
    ] {
        c.execute_batch("SAVEPOINT change")?;
        c.execute(sql, [])?;
        assert!(check().is_err(), "{sql}");
        c.execute_batch("ROLLBACK TO change; RELEASE change")?;
    }
    check()?;
    Ok(())
}

// Both replay paths scope receipts to the original output. A prior cleanup
// pass may have already unlinked it, so use its durable registration.
fn destination(order: &Order, out: &Identity) -> Result<(String, String)> {
    let scope = format!(
        "destination-{}",
        sha(order.plan.output_dir().as_os_str().as_bytes())
    );
    let identity = serde_json::to_value(out)?;
    let receipts = format!(
        "evidence/archive-batches/destination-{:016x}-{:016x}",
        identity["dev"].as_u64().context("output device")?,
        identity["inode"].as_u64().context("output inode")?
    );
    Ok((scope, receipts))
}

fn check_cache(m: &Manifest, order: &Order, out: &Identity, end: i64) -> Result<()> {
    let plan = &order.plan;
    let n = plan.epoch;
    if crate::replay::modern_epoch(n) {
        return agave::Cache::from_order(order, end, out)?.check(m, None);
    }
    let (scope, receipts) = destination(order, out)?;
    let cohort = format!("work/root-cohort-{n}-{}", plan.through());
    let marker = sha(&serde_json::to_vec_pretty(&json!({
        "end_epoch":plan.through(), "manifest_fingerprint":plan.manifest_fingerprint,
        "schema":"jetstreamer-root-cohort-run-v1", "start_epoch":n, "status":"running-private"
    }))?);
    let lock = format!("locks/epoch-{n}.lock");
    let tail_lock = format!("locks/epoch-{}.lock", plan.through());
    let jet = format!("archives/epoch-{n}.jet");
    let mut run = None;
    let mut found_marker = false;
    let numeric = |s: &str| s.parse::<u64>().is_ok_and(|v| v.to_string() == s);
    for item in m.0.iter().skip(1) {
        if item.directory && item.path == scope {
            continue;
        }
        if let Some(path) = item
            .path
            .strip_prefix(&scope)
            .and_then(|p| p.strip_prefix('/'))
        {
            if item.directory
                && (matches!(
                    path,
                    "evidence" | "evidence/archive-batches" | "locks" | "work"
                ) || path == receipts
                    || path == cohort)
            {
                continue;
            }
            if !item.directory && (path == lock || path == tail_lock) && item.size == 0 {
                continue;
            }
            let rest = path
                .strip_prefix(&cohort)
                .and_then(|p| p.strip_prefix('/'))
                .context("unrecognized cache path or archive receipt")?;
            let (name, suffix) = rest.split_once('/').unwrap_or((rest, ""));
            if run != Some(name) {
                let (pid, timestamp) = name
                    .strip_prefix("run-")
                    .and_then(|s| s.split_once('-'))
                    .context("unexpected cohort run")?;
                let seconds = i64::try_from(timestamp.parse::<u64>()? / 1_000_000_000)?;
                ensure!(
                    run.is_none()
                        && pid.parse::<u32>()? > 0
                        && numeric(pid)
                        && numeric(timestamp)
                        && (order.issued..=end).contains(&seconds),
                    "ambiguous cohort run or outside failed replay"
                );
                run = Some(name);
            }
            match suffix {
                "" | "archives" | "inputs" | "scratch" | "scratch/.historical-runtime"
                    if item.directory =>
                {
                    continue;
                }
                "cohort-state.json" if !item.directory && item.hash == marker => {
                    found_marker = true;
                    continue;
                }
                leaf if !item.directory && leaf == jet => continue,
                _ => bail!("unrecognized cohort cache or staged evidence"),
            }
        }
        // Earlier attempts may contain the simple numeric accounts cache.
        let dir = if item.directory {
            item.path.as_str()
        } else {
            let (parent, leaf) = item.path.rsplit_once('/').context("unknown cache file")?;
            let (slot, index) = leaf.split_once('.').context("unknown cache file")?;
            ensure!(
                numeric(slot) && numeric(index) && parent.split('/').any(|p| p == "accounts"),
                "unknown attempt cache file"
            );
            parent
        };
        ensure!(
            dir.split('/').all(|p| p == "accounts" || numeric(p)),
            "unknown attempt cache directory"
        );
    }
    ensure!(
        run.is_none() || found_marker,
        "missing private cohort marker"
    );
    Ok(())
}

fn check_members(a: &Artifact, order: &Order, output: &Identity, end: i64) -> Result<()> {
    let root = a.manifest.0.first().context("missing attempt manifest")?;
    ensure!(
        root.directory && root.path.is_empty() && Some(root.identity()) == a.dir.as_ref(),
        "wrong attempt root"
    );
    match a.kind {
        Kind::Snapshot => {
            let path = order.plan.snapshot_path();
            let name = path
                .file_name()
                .and_then(|s| s.to_str())
                .context("snapshot name")?;
            let mut found = false;
            for item in a.manifest.0.iter().skip(1) {
                ensure!(!item.directory, "unexpected attempt input directory");
                if item.path == name {
                    ensure!(
                        item.size == order.plan.snapshot.size,
                        "changed attempt snapshot"
                    );
                    found = true;
                } else {
                    ensure!(
                        item.path == ".snapshot-intent-v1.json" && item.size < 1 << 20,
                        "unknown attempt input"
                    );
                }
            }
            ensure!(found, "missing attempt snapshot");
        }
        Kind::Cache => check_cache(&a.manifest, order, output, end)?,
        Kind::Archive | Kind::Failure => check_output(&a.manifest, a.epoch)?,
        _ => bail!("unexpected attempt role"),
    }
    Ok(())
}

// Preserve the full pre-intent snapshot and its immutable scratch history
// across interrupted deletion. The only permitted changes are the landing
// pin, release of that pin and the replay, and the two retirement entries.
// No open, staged or remotely held artifact can enter this path.
pub(super) fn returned_history(c: &Connection, a: &Artifact) -> Result<String> {
    let replay = format!("replay-{}-1", a.epoch);
    let mut released = a.released.clone();
    let mut consumers = a.consumers.clone();
    let offset = match a.phase {
        Cleared => 0,
        Removing => {
            ensure!(consumers.remove(PIN), "missing recovery pin");
            1
        }
        Removed => {
            ensure!(
                consumers.is_empty() && released.remove(PIN) && released.remove(&replay),
                "missing retired input pins"
            );
            consumers.insert(replay.clone());
            2
        }
        _ => bail!("unresolved superseded snapshot"),
    };
    let version = a
        .version
        .checked_sub(offset)
        .context("missing cleared snapshot")?;
    ensure!(
        a.kind == Kind::Snapshot
            && !crate::replay::modern_epoch(a.epoch)
            && a.creator == format!("e{}-a1", a.epoch)
            && released.contains(&a.creator)
            && a.set.is_some()
            && a.lane.is_none()
            && a.checkout.is_none()
            && a.dir.is_some()
            && a.epoch_dir.is_some()
            && !released.contains(PIN)
            && !released.contains(&replay)
            && consumers == BTreeSet::from([replay]),
        "unexpected returned input custody"
    );
    let mut hash = Sha256::new();
    hash.update(serde_json::to_vec(&(
        "returned-snapshot-v1",
        a.id,
        a.epoch,
        &a.creator,
        a.generation,
        version,
        &a.epoch_dir,
        &a.dir,
        a.manifest.digest()?,
        &a.proofs,
        consumers,
        released,
        &a.set,
    ))?);
    let mut q = c.prepare(
        "SELECT version,json_array(version,generation,at,event,proof)
         FROM storage_journal WHERE id=? ORDER BY version",
    )?;
    let mut rows = q.query([a.id.to_string()])?;
    let mut seen = 0;
    while let Some(r) = rows.next()? {
        seen += 1;
        ensure!(r.get::<_, u64>(0)? == seen, "interrupted snapshot history");
        if seen <= version {
            hash.update(r.get_ref(1)?.as_str()?.as_bytes());
        }
    }
    ensure!(seen == a.version, "changed snapshot history");
    let mut q = c.prepare(
        "SELECT json_array(set_id,ordinal,binding,etag,delete_intent,absent_at,
             verified,bytes,uploaded_at,verified_at,downloaded_at)
         FROM storage_objects WHERE set_id IN (
             SELECT json_extract(proof,'$[0]') FROM storage_journal
             WHERE id=? AND event='durable restore receipt')
         ORDER BY set_id,ordinal",
    )?;
    let mut rows = q.query([a.id.to_string()])?;
    while let Some(r) = rows.next()? {
        hash.update(r.get_ref(0)?.as_str()?.as_bytes());
    }
    Ok(hex::encode(hash.finalize()))
}

// An interrupted removal may already have unlinked genesis.bin. Always
// verify the original, fully hashed manifest, even when the tree is gone.
fn automatic_survivor(a: &Artifact, proof: &Disposal) -> Result<()> {
    check_compact(&a.manifest, a.epoch)?;
    ensure!(
        proof.finished()
            && a.kind == Kind::Archive
            && a.epoch >= 1000
            && matches!(a.manifest.0.as_slice(), [root, compact @ .., preset]
                if root.directory && root.path.is_empty()
                    && Some(root.identity()) == a.dir.as_ref()
                    && compact.iter().all(compact_path)
                    && genesis(preset)),
        "missing or changed Agave survivor"
    );
    proof.check_survivor(&a.manifest)
}

#[cfg(test)]
mod automatic_landing {
    use super::*;

    fn output(proof: &Disposal, survivor: &Manifest) -> Result<Artifact> {
        let doc = json!(proof);
        let claim = &doc["scope"]["claims"][2];
        Ok(serde_json::from_value(json!({
            "id":claim["id"],"epoch":1001,"creator":"e1001-a7","kind":"Archive",
            "generation":claim["generation"],"version":claim["version"].as_u64().unwrap()+3,
            "dir":claim["dir"],"phase":"Removed","manifest":survivor,
            "proofs":{},"consumers":[],"released":["e1001-a7", PIN]
        }))?)
    }

    #[test]
    fn only_the_original_hashed_survivor_can_be_retired_or_resumed() -> Result<()> {
        let (proof, survivor) = agave::automatic::completed_fixture()?;
        let mut archive = output(&proof, &survivor)?;
        for phase in [Writing, Retained, Removing, Removed] {
            archive.phase = phase;
            archive.manifest = survivor.clone();
            automatic_survivor(&archive, &proof)?;
            // Prefixes on disk can only be explained by a removal intent
            // bound to the entire, unchanged manifest.
            archive.manifest.0.pop();
            assert!(automatic_survivor(&archive, &proof).is_err());
        }
        for (field, value) in [
            ("/0/mode", json!(0o755)),
            ("/0/id/mount", json!(0)),
            ("/1/id/inode", json!(0)),
            ("/1/size", json!(132_348)),
            ("/1/mode", json!(0o600)),
            ("/1/hash", json!(sha(b"foreign genesis"))),
            ("/1/parts", json!([])),
            ("/1/path", json!("epoch-1001.jet")),
        ] {
            let mut changed = json!(survivor);
            *changed.pointer_mut(field).unwrap() = value;
            archive.manifest = serde_json::from_value(changed)?;
            assert!(automatic_survivor(&archive, &proof).is_err(), "{field}");
        }
        archive.manifest = survivor.clone();
        let mut jet = survivor.0[1].clone();
        jet.path = "epoch-1001.jet".into();
        archive.manifest.0.insert(1, jet);
        assert!(automatic_survivor(&archive, &proof).is_err());
        archive.manifest = survivor;
        let mut pending = json!(proof);
        pending["complete"] = serde_json::Value::Null;
        assert!(automatic_survivor(&archive, &serde_json::from_value(pending)?).is_err());
        archive.kind = Kind::Failure;
        assert!(automatic_survivor(&archive, &proof).is_err());
        Ok(())
    }

    #[test]
    fn guardian_retirement_rechecks_the_disposal_and_its_original_drain() -> Result<()> {
        let (proof, survivor) = agave::automatic::completed_fixture()?;
        let mut doc = json!(proof);
        let scope = &doc["scope"];
        let claim =
            |index: usize| serde_json::from_value::<Uuid>(scope["claims"][index]["id"].clone());
        let ids = [claim(0)?, claim(1)?, claim(2)?];
        let end = scope["end"].as_i64().unwrap();
        let (tmp, mut plan, _, _) = crate::replay::tests::audit_fixture()?;
        plan.storage = Some(crate::replay::StorageDirs {
            snapshot: tmp.path().join(ids[0].to_string()),
            cache: tmp.path().join(ids[1].to_string()),
            output: tmp.path().join(ids[2].to_string()),
        });
        let order = Order {
            id: serde_json::from_value(scope["operation"].clone())?,
            generation: scope["generation"].as_i64().unwrap(),
            attempt: 7,
            plan,
            action: crate::executor::Action::Replay,
            node: scope["node"].as_str().unwrap().into(),
            boot: scope["boot"].as_str().unwrap().into(),
            dir: tmp.path().join("ops"),
            issued: 0,
            cpus: vec![0],
            memory: 1,
            runtime: 60,
            disk_floor: 1,
            budget: 1,
            image: sha(b"test"),
            system_scope: None,
            host_ram_floor: None,
            trace_sender: None,
        };
        doc["scope"]["order_sha256"] = json!(order.digest()?);
        let proof: Disposal = serde_json::from_value(doc)?;
        let archive = output(&proof, &survivor)?;
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT);
             CREATE TABLE storage_artifacts(id,node,version,data);
             CREATE TABLE storage_journal(id,version,event,proof);",
        )?;
        let id = archive.id.to_string();
        let prior = json!({"epoch":1001,"attempt":7,"artifacts":ids}).to_string();
        let drain = sha(b"original drain");
        let intent = json!({"operation": order.id,"artifacts":ids,"epoch":1001,"attempt":7,
            "artifact":id,"drain":drain,"manifest":survivor.digest()?,
            "superseded":state::sha(&prior),"agave_disposal":state::sha(serde_json::to_vec(&proof)?)})
            .to_string();
        let receipt = json!({"artifact":id,"intent":state::sha(&intent)});
        c.execute(
            "INSERT INTO settings VALUES('superseded:1001:7',?)",
            [&prior],
        )?;
        c.execute(
            "INSERT INTO storage_artifacts VALUES(?,?,?,?)",
            params![
                id,
                order.node,
                archive.version,
                serde_json::to_string(&archive)?
            ],
        )?;
        c.execute(
            "INSERT INTO storage_journal VALUES(?1,?2-1,?3,?4),(?1,?2,'superseded removal confirmed',?5)",
            params![id, archive.version, INTENT, intent, receipt.to_string()],
        )?;
        let check = |end, drain: &str, proof: &Disposal| {
            Store::check_retired_automatic(&c, &order, end, drain, proof)
        };
        check(end, &drain, &proof)?;
        assert!(check(end + 1, &drain, &proof).is_err());
        assert!(check(end, &sha(b"other drain"), &proof).is_err());
        let mut changed = json!(proof);
        changed["free_bytes_before"] = json!(u64::MAX);
        let changed: Disposal = serde_json::from_value(changed)?;
        assert!(check(end, &drain, &changed).is_err());
        for sql in [
            "DELETE FROM settings",
            "UPDATE settings SET v=json_set(v,'$.attempt',8)",
            "UPDATE settings SET v=json_set(v,'$.reason','changed')",
            "UPDATE storage_artifacts SET data=json_set(data,'$.generation',9)",
            "UPDATE storage_artifacts SET data=json_set(data,'$.dir.inode',0)",
            "UPDATE storage_artifacts SET data=json_set(data,'$.phase','Removing')",
            "UPDATE storage_artifacts SET data=json_remove(data,'$.manifest[1]')",
            "DELETE FROM storage_journal WHERE event='superseded removal confirmed'",
        ] {
            c.execute_batch("SAVEPOINT change")?;
            c.execute(sql, [])?;
            assert!(check(end, &drain, &proof).is_err(), "{sql}");
            c.execute_batch("ROLLBACK TO change; RELEASE change")?;
        }
        check(end, &drain, &proof)
    }
}

impl Store<'_> {
    // The operation archive can be resumed after its output directory has
    // gone. Require the same original manifest and removal decision then.
    fn retired_output(
        c: &Connection,
        node: &str,
        id: Uuid,
    ) -> Result<(Artifact, serde_json::Value)> {
        let (data, intent, final_proof): (String, String, String) = c.query_row(
            "SELECT a.data,i.proof,f.proof FROM storage_artifacts a
             JOIN storage_journal i ON i.id=a.id AND i.version=a.version-1
             JOIN storage_journal f ON f.id=a.id AND f.version=a.version
             WHERE a.id=? AND a.node=? AND i.event=? AND f.event='superseded removal confirmed'
               AND json_extract(a.data,'$.version')=a.version",
            params![id.to_string(), node, INTENT],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
        )?;
        let a: Artifact = serde_json::from_str(&data)?;
        let detail: serde_json::Value = serde_json::from_str(&intent)?;
        let receipt: serde_json::Value = serde_json::from_str(&final_proof)?;
        ensure!(
            a.id == id
                && a.kind == Kind::Archive
                && a.phase == Removed
                && a.consumers.is_empty()
                && detail["epoch"] == a.epoch
                && detail["artifact"] == json!(id)
                && detail["manifest"] == a.manifest.digest()?
                && receipt["artifact"] == json!(id)
                && receipt["intent"] == state::sha(&intent),
            "unconfirmed superseded output retirement"
        );
        Ok((a, detail))
    }

    pub(crate) fn check_retired_interruption(
        c: &Connection,
        node: &str,
        closed: &interruption::Closed,
    ) -> Result<()> {
        let (a, detail) = Self::retired_output(c, node, closed.artifacts[2])?;
        ensure!(
            a.epoch == 1000
                && a.creator == "e1000-a6"
                && detail["attempt"] == 6
                && detail["operation"] == interruption::OPERATION
                && detail["artifacts"] == json!(closed.artifacts)
                && detail["drain"] == closed.drain,
            "unconfirmed interrupted A6 output retirement"
        );
        reviewed_output(c, &a.manifest, &closed.drain)
    }

    pub(crate) fn check_retired_automatic(
        c: &Connection,
        order: &Order,
        end: i64,
        drain: &str,
        proof: &Disposal,
    ) -> Result<()> {
        let n = order.plan.epoch;
        let attempt = order.attempt;
        let raw: String = c.query_row(
            "SELECT v FROM settings WHERE k=?",
            [format!("superseded:{n}:{attempt}")],
            |r| r.get(0),
        )?;
        let prior: serde_json::Value = serde_json::from_str(&raw)?;
        let ids: [Uuid; 3] = serde_json::from_value(prior["artifacts"].clone())?;
        proof.check_order(order, ids, end)?;
        let (a, detail) = Self::retired_output(c, &order.node, ids[2])?;
        proof.check_claim(2, &a)?;
        ensure!(
            prior["epoch"] == n
                && prior["attempt"] == attempt
                && a.epoch == n
                && a.creator == format!("e{n}-a{attempt}")
                && detail["attempt"] == attempt
                && detail["operation"] == json!(order.id)
                && detail["artifacts"] == json!(ids)
                && detail["drain"] == drain
                && detail["superseded"] == state::sha(&raw)
                && detail["agave_disposal"] == state::sha(serde_json::to_vec(proof)?),
            "changed failed Agave retirement"
        );
        automatic_survivor(&a, proof)
    }

    pub(crate) fn retire_superseded(
        &self,
        permit: &Permit<'_>,
        order: &Order,
        end: i64,
        ids: [Uuid; 3],
        supersession: &str,
        drain: &str,
    ) -> Result<()> {
        let n = permit.archive.epoch;
        let creator = format!("e{n}-a{}", order.attempt);
        let replay = format!("replay-{n}-{}", order.attempt);
        let replacement = self.load(permit.id)?;
        ensure!(
            replacement.kind == Kind::Archive
                && replacement.epoch == n
                && replacement.creator == permit.creator
                && replacement.phase == Removed
                && replacement.proofs.get(&Gate::CanonicalLanding) == Some(&permit.proof)
                && replacement.proofs.get(&Gate::FullVerification) == Some(&permit.proof)
                && replacement.proofs.get(&Gate::PluginPlayback) == Some(&permit.proof)
                && replacement.consumers.is_empty(),
            "replacement archive not retired"
        );
        let (parent, name) = self.location(&replacement)?;
        ensure!(!local::present(&parent, &name)?, "replacement reappeared");
        let output = self
            .load(ids[2])?
            .dir
            .context("missing output directory identity")?;
        let interrupted = order.id.to_string() == interruption::OPERATION;
        let disposal = if n >= 1000 && !interrupted {
            automatic::completed(self.db, order)?
        } else {
            None
        };
        if let Some(proof) = &disposal {
            ensure!(proof.finished(), "unfinished Agave disposal");
            proof.check_order(order, ids, end)?;
        }
        let members = |a: &Artifact| -> Result<()> {
            check_members(a, order, &output, end)?;
            if interrupted && a.id == ids[2] {
                ensure!(
                    a.kind == Kind::Archive && n == 1000 && order.attempt == 6,
                    "wrong interrupted archive role"
                );
                reviewed_output(self.db, &a.manifest, drain)?;
            }
            if a.id == ids[2]
                && let Some(proof) = &disposal
            {
                automatic_survivor(a, proof)?;
            }
            Ok(())
        };
        let mut work = Vec::new();
        // Validate the whole attempt before releasing even one old consumer.
        // A failed Agave cache may need redundant aliases removed before a
        // manifest can be frozen. Validate both siblings before touching it.
        let modern = crate::replay::modern_epoch(n);
        for index in if modern { [2, 0, 1] } else { [2, 1, 0] } {
            let id = ids[index];
            let mut a = self.load(id)?;
            if let Some(proof) = &disposal {
                proof.check_claim(index, &a)?;
            }
            ensure!(
                a.epoch == n
                    && a.creator == creator
                    && a.creator != permit.creator
                    && a.lane.is_none()
                    && a.checkout.is_none()
                    && (a.set.is_none()
                        || (index == 0
                            && order.attempt == 1
                            && !modern
                            && matches!(a.phase, Cleared | Removing)))
                    && matches!(
                        (index, a.kind),
                        (0, Kind::Snapshot) | (1, Kind::Cache) | (2, Kind::Archive | Kind::Failure)
                    )
                    && a.consumers.iter().all(|who| who == &creator
                        || (index == 0 && who == &replay)
                        || (a.phase == Removing && who == PIN)),
                "protected superseded storage"
            );
            let (parent, name) = self.location(&a)?;
            if a.phase == Removed {
                if index == 2 && interrupted {
                    members(&a)?;
                }
                if index == 2
                    && let Some(proof) = &disposal
                {
                    Self::check_retired_automatic(self.db, order, end, drain, proof)?;
                }
                ensure!(
                    !local::present(&parent, &name)?,
                    "retired artifact reappeared"
                );
                continue;
            }
            let partial = a.phase == Removing;
            if a.set.is_some() {
                self.landed_return(&a, order, &ids, drain)?;
            }
            if !partial {
                ensure!(
                    matches!(a.phase, Writing | Retained)
                        || (a.phase == Cleared && a.set.is_some()),
                    "unsettled superseded storage"
                );
                self.verify_dir(&a)?;
                if a.phase == Cleared {
                    ensure!(
                        self.snapshot_tree(&a)? == a.manifest,
                        "changed returned snapshot"
                    );
                }
                if a.phase == Writing {
                    a.manifest = if modern && a.kind == Kind::Cache {
                        let cache = agave::Cache::from_order(order, end, &output)?;
                        cache.normalize(self, &mut a, permit, supersession, drain)?;
                        cache.freeze(self, &a)?
                    } else {
                        self.snapshot_tree(&a)?
                    };
                }
                self.check_tree(&a)?;
                // A prior, link-free failure may have been closed by the
                // ordinary sweeper. Recheck the controls against the actual
                // order lifetime before creating a retirement intent.
                if modern && a.kind == Kind::Cache && a.phase == Retained {
                    agave::Cache::from_order(order, end, &output)?
                        .check(&a.manifest, Some(&local::open_dir(&parent, &name)?))?;
                }
            }
            members(&a)?;
            let mut detail = json!({"epoch":n,"attempt":order.attempt,"operation":order.id,
                "drain":drain,"superseded":supersession,"artifacts":ids,"artifact":id,
                "manifest":a.manifest.digest()?,"replacement":permit.id,
                "landing":permit.proof,"boundaries":permit.links});
            if a.set.is_some() {
                detail["returned_snapshot"] = json!(returned_history(self.db, &a)?);
            }
            if index == 2
                && let Some(proof) = &disposal
            {
                detail["agave_disposal"] = json!(state::sha(serde_json::to_vec(proof)?));
            }
            let detail = detail.to_string();
            if partial {
                ensure!(a.consumers.contains(PIN) && self.db.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND version=? AND event=? AND proof=?)",
                    params![id.to_string(), a.version, INTENT, detail], |r| r.get(0))?,
                    "unbound superseded removal intent");
            }
            self.check_unused(&a)?;
            work.push((index, a, detail));
        }
        if work.is_empty() {
            return Ok(());
        }
        // The successful output is already absent, including on the first
        // attempt to reclaim these old trees.
        permit.confirm(true)?;
        // Keep the original output, cache, input removal order on recovery too.
        work.sort_by_key(|(index, _, _)| std::cmp::Reverse(*index));
        for (index, mut a, detail) in work {
            let partial = a.phase == Removing;
            let (parent, name) = self.location(&a)?;
            if let Some(proof) = &disposal {
                let fresh = self.load(a.id)?;
                proof.check_claim(index, &fresh)?;
                ensure!(
                    fresh.version == a.version
                        && automatic::completed(self.db, order)?.as_ref() == Some(proof),
                    "Agave disposal changed before retirement"
                );
            }
            if a.set.is_some() {
                // Sibling removals and the remote check may have taken time.
                let fresh = self.load(a.id)?;
                self.landed_return(&fresh, order, &ids, drain)?;
                ensure!(
                    fresh.version == a.version
                        && fresh.phase == a.phase
                        && serde_json::from_str::<serde_json::Value>(&detail)?["returned_snapshot"]
                            == returned_history(self.db, &fresh)?,
                    "changed returned snapshot before retirement"
                );
            }
            if !partial {
                self.check_tree(&a)?;
                self.check_unused(&a)?;
                permit.fence()?;
                if a.phase == Writing {
                    let digest = a.manifest.digest()?;
                    self.save(&mut a, Retained, "superseded tree frozen", &digest)?;
                }
                a.before = Some(fs2::available_space(&self.root)?);
                a.consumers.insert(PIN.into());
                self.save(&mut a, Removing, INTENT, &detail)?;
            }
            local::remove_manifest(
                &parent,
                &name,
                &a.manifest,
                partial,
                |absent| {
                    if partial {
                        permit.confirm(true)?;
                    }
                    self.check_remainder(&a, absent)
                },
                || {
                    self.fence()?;
                    permit.fence()
                },
            )?;
            parent.sync_all()?;
            self.location(&a)?;
            ensure!(
                !local::present(&parent, &name)?,
                "superseded artifact reappeared"
            );
            permit.fence()?;
            a.after = Some(fs2::available_space(&self.root)?);
            a.released.append(&mut a.consumers);
            let final_proof = json!({"artifact":a.id,"superseded":supersession,"intent":state::sha(&detail),
                "landing":permit.proof,"before":a.before,"after":a.after});
            self.save_with(
                &mut a,
                Removed,
                "superseded removal confirmed",
                &final_proof.to_string(),
                |tx| {
                    let digest = state::evidence(tx, n, "superseded_retired", &final_proof)?;
                    state::event(tx, Some(n), "superseded_retired", &digest)
                },
            )?;
        }
        Ok(())
    }
}
