//! A failed replay's files are disposable only after a different verified
//! attempt landed. Never certify a partial JET as a delivered archive.
use super::*;
use crate::{engine::landed::Permit, executor::Order, state};
use serde_json::json;
use std::os::unix::ffi::OsStrExt;

mod agave;

const INTENT: &str = "landed superseded attempt removal intent";
// In particular the ordinary cache/snapshot sweeper must never finish our
// interrupted intent using a stale R2 check. Keep this pin through fsync.
pub(super) const PIN: &str = "landed-attempt-retirement";

fn check_output(m: &Manifest, epoch: u64) -> Result<()> {
    let jet = format!("epoch-{epoch}.jet");
    let mut indexes = BTreeMap::new();
    for item in m.0.iter().skip(1) {
        if item.directory && item.path == "compact-indexes" {
            continue;
        }
        if let Some(rest) = item.path.strip_prefix("compact-indexes/") {
            let (number, leaf) = rest.split_once('/').unwrap_or((rest, ""));
            let n = number.parse::<u64>()?;
            ensure!(
                number == n.to_string() && (epoch - 1..=epoch).contains(&n),
                "foreign attempt compact index"
            );
            if item.directory {
                ensure!(leaf.is_empty(), "nested compact index directory");
            } else {
                let (cid, _) = lanes::index_name(n, leaf).context("unknown compact index")?;
                ensure!(
                    *indexes.entry(n).or_insert(cid) == cid
                        && cid
                            .bytes()
                            .all(|b| b.is_ascii_lowercase() || (b'2'..=b'7').contains(&b)),
                    "unbound attempt compact index"
                );
            }
            continue;
        }
        // An archive checksum, batch receipt, neighboring epoch, staging
        // name or unexpected directory may have independent custody.
        ensure!(
            !item.directory
                && (item.path == jet
                    || (item.path == "genesis.bin"
                        && item.size == 132_347
                        && item.hash
                            == "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0")),
            "unrecognized or committed attempt output"
        );
    }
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

impl Store<'_> {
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
        let mut work = Vec::new();
        // Validate the whole attempt before releasing even one old consumer.
        // A failed Agave cache may need redundant aliases removed before a
        // manifest can be frozen. Validate both siblings before touching it.
        let modern = crate::replay::modern_epoch(n);
        for index in if modern { [2, 0, 1] } else { [2, 1, 0] } {
            let id = ids[index];
            let mut a = self.load(id)?;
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
            check_members(&a, order, &output, end)?;
            let mut detail = json!({"epoch":n,"attempt":order.attempt,"operation":order.id,
                "drain":drain,"superseded":supersession,"artifacts":ids,"artifact":id,
                "manifest":a.manifest.digest()?,"replacement":permit.id,
                "landing":permit.proof,"boundaries":permit.links});
            if a.set.is_some() {
                detail["returned_snapshot"] = json!(returned_history(self.db, &a)?);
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
        for (_, mut a, detail) in work {
            let partial = a.phase == Removing;
            let (parent, name) = self.location(&a)?;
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
