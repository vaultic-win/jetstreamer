//! One failed, non-resumable Agave replay. The engine verifies enrollment,
//! producer failure, physical drain and exclusive ownership. Removing
//! disposable files leaves all three claims and the failed attempt intact.
use super::*;
use crate::storage::local::agave::reviewed::{self as scratch, Cursor, SweepPlan};
use serde_json::Value;

const GENESIS: &str = "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0";

// Recovery imports are flat. Failed Agave outputs may retain compact index
// directories, so use the same descriptor-relative walk as landed storage.
pub(crate) fn output_metadata(path: &Path) -> Result<Manifest> {
    at_directory(path, &local::private_root(path)?)
}

pub(crate) fn at_directory(path: &Path, held: &File) -> Result<Manifest> {
    let parent = File::open(path.parent().context("missing output parent")?)?;
    let name = path
        .file_name()
        .and_then(|s| s.to_str())
        .context("missing output name")?;
    let m = local::portable_metadata(&parent, name)?;
    ensure!(
        m.0[0].identity() == &local::identity(held)?,
        "output directory changed"
    );
    Ok(m)
}

pub(crate) fn partial_members(
    m: &Manifest,
    epoch: u64,
) -> Result<(&local::Entry, &local::Entry, &local::Entry)> {
    let [root, compact @ .., jet, genesis] = m.0.as_slice() else {
        bail!("incomplete failed replay output")
    };
    let mut seen = BTreeSet::new();
    ensure!(
        root.directory
            && root.path.is_empty()
            && root.mode == 0o700
            && jet.path == format!("epoch-{epoch}.jet")
            && !jet.directory
            && genesis.path == "genesis.bin"
            && !genesis.directory
            && compact.iter().all(compact_path)
            && m.0.iter().all(|e| e.uid == root.uid
                && e.gid == root.gid
                && e.identity().same_mount(root.identity())
                && e.parts.is_empty()
                && e.hash.is_empty()
                && seen.insert(json!(e.identity())["inode"].as_u64().unwrap_or(0)))
            && !seen.contains(&0),
        "unexpected Agave output member"
    );
    check_compact(m, epoch)?;
    Ok((root, jet, genesis))
}

// Only unlinking the JET may change the top directory timestamps and block
// count. All surviving files and nested directory stamps remain exact.
pub(crate) fn check_after(before: &Manifest, after: &Manifest, epoch: u64) -> Result<()> {
    let (root, _, genesis) = partial_members(before, epoch)?;
    let [dir, compact @ .., file] = after.0.as_slice() else {
        bail!("unexpected surviving output membership")
    };
    ensure!(
        root.same_metadata(dir, true)
            && dir.hash.is_empty()
            && dir.parts.is_empty()
            && compact == &before.0[1..before.0.len() - 2]
            && file == genesis,
        "changed Agave output directory, compact indexes or genesis"
    );
    Ok(())
}

pub(crate) fn compare_retired(after: &Manifest, full: &Manifest) -> Result<()> {
    let mut metadata = full.clone();
    for item in &mut metadata.0 {
        if !item.directory {
            check_hash(&item.hash)?;
            ensure!(
                item.parts.len() as u64 == item.size.div_ceil(local::PART as u64)
                    && item.parts.iter().all(|s| check_hash(s).is_ok())
                    && (item.parts.len() != 1 || item.parts[0] == item.hash)
                    && (item.path != "genesis.bin" || item.hash == GENESIS),
                "invalid surviving output digest"
            );
            item.hash.clear();
            item.parts.clear();
        }
    }
    ensure!(metadata == *after, "changed landed Agave output");
    Ok(())
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Claim {
    id: Uuid,
    version: u64,
    generation: u64,
    row_sha256: String,
    dir: Identity,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Scope {
    campaign: Uuid,
    node: String,
    boot: String,
    epoch: u64,
    attempt: u64,
    operation: Uuid,
    order_sha256: String,
    generation: i64,
    end: i64,
    uid: u32,
    gid: u32,
    claims: [Claim; 3],
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Output {
    before: Manifest,
    original: crate::replay::Identity,
    allocated_bytes: u64,
    identity_sha256: String,
    genesis_sha256: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Completion {
    after: Manifest,
    free_bytes_after: u64,
    finished_at: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(crate) struct Disposal {
    scope: Scope,
    plan: SweepPlan,
    output: Output,
    free_bytes_before: u64,
    cursor: Option<Cursor>,
    jet_intent: bool,
    complete: Option<Completion>,
}

fn digest<T: Serialize>(input: &T) -> Result<String> {
    Ok(state::sha(serde_json::to_vec(input)?))
}

fn eligible_attempt(epoch: u64, campaign: Uuid, attempt: u64, generation: i64) -> bool {
    crate::replay::modern_epoch(epoch)
        && generation > 0
        && attempt > 0
        && (epoch != 1_000
            || campaign.to_string() != "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627"
            || (attempt >= 7 && generation > 24))
}

impl Output {
    fn validate(&self, scope: &Scope) -> Result<()> {
        let (root, jet, genesis) = partial_members(&self.before, scope.epoch)?;
        let id = &self.original;
        ensure!(
            root.uid == scope.uid
                && root.gid == scope.gid
                && root.identity() == &scope.claims[2].dir
                && jet.matches_archive(id)
                && id.mode == 0o100600
                && id.length > 0
                && id.link_count == 1
                && id.device > 0
                && id.inode > 0
                && id.modified_seconds <= scope.end
                && id.changed_seconds <= scope.end
                && self.identity_sha256 == digest(jet)?
                && self.allocated_bytes > 0
                && self.allocated_bytes % 512 == 0
                && json!(jet)["allocated"] == self.allocated_bytes
                && genesis.size == 132_347
                && genesis.mode == 0o400
                && self.genesis_sha256 == GENESIS,
            "unexpected failed Agave archive or genesis"
        );
        Ok(())
    }
}

impl Disposal {
    pub(crate) fn original(&self) -> &crate::replay::Identity {
        &self.output.original
    }

    fn validate(&self) -> Result<()> {
        let s = &self.scope;
        ensure!(
            eligible_attempt(s.epoch, s.campaign, s.attempt, s.generation)
                && !s.operation.is_nil()
                && !s.campaign.is_nil()
                && s.end > 0
                && !s.node.is_empty()
                && !s.boot.is_empty()
                && check_hash(&s.order_sha256).is_ok()
                && s.claims.iter().all(|a| !a.id.is_nil()
                    && a.generation > 0
                    && a.generation <= s.generation as u64
                    && a.generation == s.claims[0].generation
                    && a.dir.same_mount(&s.claims[0].dir)
                    && a.version > 0
                    && check_hash(&a.row_sha256).is_ok())
                && s.claims.iter().map(|a| a.id).collect::<BTreeSet<_>>().len() == 3
                && s.claims[0].dir != s.claims[1].dir
                && s.claims[0].dir != s.claims[2].dir
                && s.claims[1].dir != s.claims[2].dir
                && self.plan.accounts > 0
                && self.plan.indexes > 0
                && self.plan.allocated > 0
                && self
                    .plan
                    .accounts
                    .checked_add(self.plan.indexes)
                    .is_some_and(|n| n <= self.plan.names)
                && self
                    .plan
                    .allocated
                    .checked_add(self.output.allocated_bytes)
                    .is_some()
                && self.plan.names < u64::MAX
                && check_hash(&self.plan.directories).is_ok()
                && check_hash(&self.plan.targets).is_ok()
                && check_hash(&self.plan.preserved).is_ok()
                && self.cursor.as_ref().is_none_or(|p| p.plan == self.plan)
                && (!self.jet_intent || self.cursor.as_ref().is_some_and(Cursor::finished))
                && self
                    .complete
                    .as_ref()
                    .is_none_or(|v| self.jet_intent && v.finished_at >= s.end),
            "inconsistent Agave disposal"
        );
        self.output.validate(s)?;
        if let Some(done) = &self.complete {
            check_after(&self.output.before, &done.after, s.epoch)?;
        }
        Ok(())
    }

    pub(crate) fn check_order(&self, order: &Order, ids: [Uuid; 3], end: i64) -> Result<()> {
        self.validate()?;
        let s = &self.scope;
        ensure!(
            s.operation == order.id
                && s.order_sha256 == order.digest()?
                && s.end == end
                && s.generation == order.generation
                && s.epoch == order.plan.epoch
                && s.attempt == order.attempt
                && s.node == order.node
                && s.boot == order.boot
                && matches!(order.action, Action::Replay)
                && order.plan.private_tail.is_none()
                && order.plan.bootstrap_handoff.is_none()
                && order.trace_sender.is_none()
                && ids == s.claims.each_ref().map(|a| a.id)
                && self.output.original.changed_seconds >= order.issued
                && self.output.original.modified_seconds >= order.issued,
            "Agave disposal belongs to another failed replay"
        );
        Ok(())
    }

    pub(in crate::storage::superseded) fn check_claim(
        &self,
        index: usize,
        actual: &Artifact,
    ) -> Result<()> {
        self.validate()?;
        let s = &self.scope;
        let claim = s.claims.get(index).context("unknown Agave claim")?;
        ensure!(
            actual.id == claim.id
                && actual.kind == [Kind::Snapshot, Kind::Cache, Kind::Archive][index]
                && actual.epoch == s.epoch
                && actual.creator == format!("e{}-a{}", s.epoch, s.attempt)
                && actual.generation == claim.generation
                && actual.dir.as_ref() == Some(&claim.dir)
                && actual.version >= claim.version
                && (actual.version > claim.version || digest(actual)? == claim.row_sha256),
            "changed original Agave claim"
        );
        Ok(())
    }

    pub(crate) fn finished(&self) -> bool {
        self.complete.is_some() && self.validate().is_ok()
    }

    pub(crate) fn summary(&self) -> Value {
        let finished = self.finished();
        // The removal intent and receipt must bind the same original
        // inventory, even as the journal advances through unlink batches.
        let original = (
            &self.scope,
            &self.plan,
            &self.output,
            self.free_bytes_before,
        );
        json!({"operation":self.scope.operation, "order":self.scope.order_sha256,
            "epoch":self.scope.epoch,"attempt":self.scope.attempt,
            "plan_sha256":digest(&original).expect("serializable Agave inventory"),
            "disposal_sha256":digest(self).expect("serializable Agave disposal"),
            "cache":self.scope.claims[1].id, "archive":self.scope.claims[2].id,
            "targets":["scratch/accounts-run/<slot>.<id>", "scratch/accounts-run/run/<slot>.<id>",
                "scratch/accounts-run/snapshot/<bootstrap>/<slot>.<id>",
                "scratch/accounts-index/<decimal>", "scratch/accounts-index/accounts_index_restart",
                format!("epoch-{}.jet",self.scope.epoch)],
            "account_inodes":self.plan.accounts,"index_inodes":self.plan.indexes,
            "cache_names":self.plan.names,"cache_allocated_bytes":self.plan.allocated,
            "jet_bytes":self.output.original.length,"jet_allocated_bytes":self.output.allocated_bytes,
            "jet_identity_sha256":self.output.identity_sha256,
            "finished":finished,"free_bytes_before":self.free_bytes_before,
            "free_bytes_after":self.complete.as_ref().map(|v|v.free_bytes_after),
            "removed_names":if finished {self.plan.names.saturating_add(1)} else {0},
            "removed_allocated_bytes":if finished {self.plan.allocated.saturating_add(self.output.allocated_bytes)} else {0},
            "artifact_released":false,"status_retired":false})
    }

    pub(crate) fn check_survivor(&self, manifest: &Manifest) -> Result<()> {
        self.validate()?;
        let done = self.complete.as_ref().context("unfinished Agave removal")?;
        compare_retired(&done.after, manifest)
    }

    // The caller authenticates genesis and excludes all readers both before
    // and after this operation. Absence can only resume an existing intent.
    fn remove_output(
        &self,
        parent: &File,
        name: &str,
        current: &Manifest,
        check: impl Fn() -> Result<()>,
    ) -> Result<Manifest> {
        self.validate()?;
        ensure!(
            self.jet_intent
                && self.complete.is_none()
                && name == self.scope.claims[2].id.to_string(),
            "missing or spent partial JET intent"
        );
        let present = *current == self.output.before;
        if !present {
            check_after(&self.output.before, current, self.scope.epoch)?;
        }
        check()?;
        let dir = local::open_dir(parent, name)?;
        ensure!(
            local::portable_metadata(parent, name)? == *current
                && local::identity(&dir)? == self.scope.claims[2].dir,
            "changed Agave output"
        );
        if present {
            let (_, jet, _) = partial_members(&self.output.before, self.scope.epoch)?;
            let file = local::read_file(&dir, &jet.path)?;
            check()?;
            local::unlink_recovery_member(&dir, jet)?;
            dir.sync_all()?;
            ensure!(file.metadata()?.nlink() == 0, "partial JET still linked");
        } else {
            dir.sync_all()?;
        }
        let after = local::portable_metadata(parent, name)?;
        check_after(&self.output.before, &after, self.scope.epoch)?;
        Ok(after)
    }
}

struct Held<'a> {
    scope: Scope,
    cache: Cache<'a>,
    rows: [(Artifact, String); 3],
    parent: File,
    cache_name: String,
    output_name: String,
}

impl<'a> Held<'a> {
    fn bind(store: &Store<'_>, order: &'a Order, end: i64, ids: [Uuid; 3]) -> Result<Self> {
        store.fence()?;
        let campaign =
            state::get::<state::Campaign>(store.db, "campaign")?.context("no campaign")?;
        let epoch = order.plan.epoch;
        ensure!(
            eligible_attempt(epoch, campaign.id, order.attempt, order.generation)
                && order.generation as u64 <= store.generation
                && order.node == store.node
                && order.boot == state::boot()?
                && order.issued <= end
                && end <= now()
                && campaign.node == store.node
                && campaign.root == store.root
                && (campaign.first..=campaign.last).contains(&epoch)
                && matches!(order.action, Action::Replay)
                && order.plan.private_tail.is_none()
                && order.plan.bootstrap_handoff.is_none()
                && order.trace_sender.is_none()
                && ids.iter().all(|v| !v.is_nil())
                && BTreeSet::from(ids).len() == 3,
            "requires a local, future singleton production replay"
        );
        let uid = unsafe { libc::geteuid() };
        let gid = unsafe { libc::getegid() };
        let paths = [
            order.plan.snapshot_dir(),
            order.plan.cache_path(),
            order.plan.output_dir(),
        ];
        let creator = format!("e{epoch}-a{}", order.attempt);
        let replay = format!("replay-{epoch}-{}", order.attempt);
        let capture = |i: usize| -> Result<(Artifact, String)> {
            let a = store.load(ids[i])?;
            let (kind, phase) = [
                (Kind::Snapshot, Retained),
                (Kind::Cache, Writing),
                (Kind::Archive, Writing),
            ][i];
            ensure!(
                a.kind == kind
                    && a.phase == phase
                    && a.epoch == epoch
                    && a.creator == creator
                    && a.generation > 0
                    && a.generation <= order.generation as u64
                    && a.version > 0
                    && a.lane.is_none()
                    && a.checkout.is_none()
                    && a.set.is_none()
                    && a.epoch_dir.is_some()
                    && a.dir.is_some()
                    && a.consumers.len() == 1
                    && store.disk_path(&a) == paths[i],
                "changed or incomplete Agave assignment"
            );
            store.verify_dir(&a)?;
            let (parent, name) = store.location(&a)?;
            let m = local::open_dir(&parent, &name)?.metadata()?;
            ensure!(
                m.uid() == uid && m.gid() == gid && m.mode() & 0o7777 == 0o700,
                "changed Agave owner"
            );
            if i == 0 {
                ensure!(
                    a.consumers.contains(&replay)
                        && a.released.len() == 1
                        && a.released.contains(&creator)
                        && a.manifest.0.first().map(local::Entry::identity) == a.dir.as_ref(),
                    "unprotected Agave input"
                );
                check_members(&a, order, a.dir.as_ref().unwrap(), end)?;
                store.check_tree(&a)?;
            } else {
                ensure!(
                    a.consumers.contains(&creator)
                        && a.released.is_empty()
                        && a.proofs.is_empty()
                        && a.manifest.0.is_empty(),
                    "changed replay consumer"
                );
            }
            let raw = serde_json::to_string(&a)?;
            Ok((a, raw))
        };
        let rows = [capture(0)?, capture(1)?, capture(2)?];
        let input = &rows[0].0;
        ensure!(
            rows.iter()
                .all(|(a, _)| a.epoch_dir == input.epoch_dir && a.generation == input.generation),
            "split Agave assignment"
        );
        let claims = rows.each_ref().map(|(a, raw)| Claim {
            id: a.id,
            version: a.version,
            generation: a.generation,
            row_sha256: state::sha(raw),
            dir: a.dir.clone().unwrap(),
        });
        let cache = Cache::from_order(order, end, &claims[2].dir)?;
        let (parent, cache_name) = store.location(&rows[1].0)?;
        let scope = Scope {
            campaign: campaign.id,
            node: order.node.clone(),
            boot: order.boot.clone(),
            epoch,
            attempt: order.attempt,
            operation: order.id,
            order_sha256: order.digest()?,
            generation: order.generation,
            end,
            uid,
            gid,
            claims,
        };
        Ok(Self {
            scope,
            cache,
            rows,
            parent,
            cache_name,
            output_name: ids[2].to_string(),
        })
    }

    fn fence(&self, store: &Store<'_>) -> Result<()> {
        store.fence()?;
        ensure!(
            state::get::<bool>(store.db, "pause")? == Some(false)
                && !state::get::<bool>(store.db, "drain")?.unwrap_or(false)
                && state::get::<state::Campaign>(store.db, "campaign")?
                    .is_some_and(|cfg| cfg.id == self.scope.campaign
                        && cfg.node == store.node
                        && cfg.root == store.root),
            "paused or changed Agave maintenance owner"
        );
        let parent = local::identity(&self.parent)?;
        let mut q=store.db.prepare_cached(
            "SELECT EXISTS(SELECT 1 FROM storage_artifacts WHERE node=? AND id=? AND version=? AND data=?)")?;
        for (row, data) in &self.rows {
            ensure!(
                row.epoch_dir.as_ref() == Some(&parent)
                    && q.query_row::<bool, _, _>(
                        params![store.node, row.id.to_string(), row.version, data],
                        |r| r.get(0)
                    )?,
                "changed failed attempt assignment"
            );
            store.verify_dir(row)?;
        }
        store.check_tree(&self.rows[0].0)
    }

    fn inspect_cache(&self, _store: &Store<'_>, m: &Manifest) -> Result<()> {
        ensure!(
            m.0.first().map(local::Entry::identity) == Some(&self.scope.claims[1].dir),
            "cache directory changed"
        );
        self.cache
            .check(m, Some(&local::open_dir(&self.parent, &self.cache_name)?))?;
        self.cache.loaded(m)?;
        let path = self.cache.order.plan.cache_path();
        #[cfg(test)]
        if let Some(probe) = _store.probe {
            return probe(&path);
        }
        local::check_agave_processes(&path, m, &self.cache.archive, self.cache.slot)
    }

    fn metadata(&self) -> Result<Manifest> {
        let m = local::portable_metadata(&self.parent, &self.output_name)?;
        ensure!(
            m.0.first().map(local::Entry::identity) == Some(&self.scope.claims[2].dir),
            "archive directory changed"
        );
        Ok(m)
    }
    fn genesis(&self, expected: &Manifest) -> Result<()> {
        let dir = local::open_dir(&self.parent, &self.output_name)?;
        let mut file = local::read_file(&dir, "genesis.bin")?;
        ensure!(file.metadata()?.len() == 132_347, "changed genesis length");
        let mut bytes = vec![0; 132_347];
        scans::read(&mut file, &mut bytes)?;
        ensure!(
            state::sha(bytes) == GENESIS && self.metadata()? == *expected,
            "changed mainnet genesis or archive directory"
        );
        Ok(())
    }
    fn output(&self) -> Result<Output> {
        let before = self.metadata()?;
        let (_, jet, _) = partial_members(&before, self.scope.epoch)?;
        let dir = local::open_dir(&self.parent, &self.output_name)?;
        let file = local::read_file(&dir, &format!("epoch-{}.jet", self.scope.epoch))?;
        let meta = file.metadata()?;
        let original = (&meta).into();
        let identity_sha256 = digest(jet)?;
        let allocated_bytes = meta
            .blocks()
            .checked_mul(512)
            .context("archive allocation overflow")?;
        let out = Output {
            before,
            original,
            identity_sha256,
            allocated_bytes,
            genesis_sha256: GENESIS.into(),
        };
        out.validate(&self.scope)?;
        Ok(out)
    }
    fn census(&self, _store: &Store<'_>, expected: &Manifest) -> Result<()> {
        self.genesis(expected)?;
        let path = self.cache.order.plan.output_dir();
        #[cfg(test)]
        if let Some(probe) = _store.probe {
            return probe(&path);
        }
        local::check_lane_processes(&path, expected, false)?;
        ensure!(
            self.metadata()? == *expected,
            "archive changed during census"
        );
        Ok(())
    }
}

impl Store<'_> {
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn sweep_failed_agave(
        &self,
        order: &Order,
        end: i64,
        ids: [Uuid; 3],
        prior: Option<&Disposal>,
        window: std::ops::Range<i64>,
        fence: impl Fn() -> Result<()>,
        mut journal: impl FnMut(&Disposal) -> Result<()>,
    ) -> Result<Disposal> {
        fence()?;
        let held = Held::bind(self, order, end, ids)?;
        let guard = || -> Result<()> {
            fence()?;
            held.fence(self)?;
            ensure!(window.contains(&now()), "Agave maintenance window expired");
            Ok(())
        };
        let publish =
            |d: &Disposal, journal: &mut dyn FnMut(&Disposal) -> Result<()>| -> Result<()> {
                d.check_order(order, ids, end)?;
                guard()?;
                journal(d)?;
                guard()
            };
        let inspect = |m: &Manifest| -> Result<()> {
            guard()?;
            held.inspect_cache(self, m)?;
            guard()
        };
        guard()?;
        let mut d = if let Some(saved) = prior {
            saved.check_order(order, ids, end)?;
            ensure!(saved.scope == held.scope, "Agave claim changed on resume");
            saved.clone()
        } else {
            let output = held.output()?;
            held.census(self, &output.before)?;
            let plan = scratch::inspect(
                &held.parent,
                &held.cache_name,
                &held.cache.archive,
                held.cache.slot,
                inspect,
            )?;
            ensure!(
                held.metadata()? == output.before,
                "archive changed during account inventory"
            );
            let d = Disposal {
                scope: held.scope.clone(),
                plan,
                output,
                free_bytes_before: fs2::available_space(&self.root)?,
                cursor: None,
                jet_intent: false,
                complete: None,
            };
            publish(&d, &mut journal)?;
            d
        };
        if let Some(receipt) = &d.complete {
            held.census(self, &receipt.after)?;
            guard()?;
            return Ok(d);
        }
        let current = held.metadata()?;
        if current != d.output.before {
            ensure!(d.jet_intent, "missing partial JET before intent");
            check_after(&d.output.before, &current, d.scope.epoch)?;
        }
        held.census(self, &current)?;
        let check = || -> Result<()> {
            guard()?;
            ensure!(
                held.metadata()? == current,
                "partial JET changed during account removal"
            );
            Ok(())
        };
        // A completed cursor is also replayed, checking the zero-name
        // suffix and the preserved Bank before any archive operation.
        let previous = d.cursor.clone();
        let plan = d.plan.clone();
        let cursor = scratch::sweep(
            &held.parent,
            &held.cache_name,
            &held.cache.archive,
            held.cache.slot,
            &plan,
            previous.as_ref(),
            window.clone(),
            inspect,
            check,
            |next| {
                d.cursor = Some(next.clone());
                publish(&d, &mut journal)
            },
        )?;
        ensure!(
            cursor.finished() && d.cursor.as_ref() == Some(&cursor),
            "incomplete account removal"
        );
        check()?;
        if !d.jet_intent {
            d.jet_intent = true;
            publish(&d, &mut journal)?;
        }
        // No output descriptor spans the host census. Reopen only via the
        // registered epoch parent, then revalidate the file at unlinkat.
        held.census(self, &current)?;
        let after = d.remove_output(&held.parent, &held.output_name, &current, check)?;
        held.census(self, &after)?;
        guard()?;
        d.complete = Some(Completion {
            after,
            free_bytes_after: fs2::available_space(&self.root)?,
            finished_at: now(),
        });
        publish(&d, &mut journal)?;
        Ok(d)
    }
}

#[cfg(test)]
pub(crate) fn completed_fixture() -> Result<(Disposal, Manifest)> {
    let member = |name: &str, inode: u64, mode: u32, size: u64| {
        json!({"path":name,"directory":name.is_empty(),
        "id":{"dev":1,"mount":77,"inode":inode},"mode":mode,"uid":1000,"gid":1001,"size":size,
        "allocated":4096,"hash":"","parts":[],"changed":[11,2],"modified":[10,4]})
    };
    let before: Manifest = serde_json::from_value(json!([
        member("", 3, 0o700, 0),
        member("epoch-1001.jet", 4, 0o600, 100),
        member("genesis.bin", 5, 0o400, 132347)
    ]))?;
    let claim = |inode: u64| -> Result<Claim> {
        Ok(Claim {
            id: Uuid::new_v4(),
            version: 3,
            generation: 1,
            row_sha256: state::sha(inode.to_string()),
            dir: serde_json::from_value(json!({"dev":1,"mount":77,"inode":inode}))?,
        })
    };
    let scope = Scope {
        campaign: Uuid::new_v4(),
        node: "fixture".into(),
        boot: "fixture".into(),
        epoch: 1001,
        attempt: 7,
        operation: Uuid::new_v4(),
        order_sha256: state::sha("order"),
        generation: 3,
        end: 12,
        uid: 1000,
        gid: 1001,
        claims: [claim(1)?, claim(2)?, claim(3)?],
    };
    let plan = SweepPlan {
        accounts: 1,
        indexes: 1,
        names: 3,
        allocated: 8192,
        targets: state::sha("targets"),
        preserved: state::sha("bank"),
        directories: state::sha("dirs"),
    };
    let cursor: Cursor = serde_json::from_value(json!({"plan":plan,"remaining":0,
        "directories":[null,null,null,null],"first_changed":null,
        "prefixes":[{"hash":plan.targets,"partial":false,"touched":0}]}))?;
    let mut after = before.clone();
    after.0.remove(1);
    let mut full = after.clone();
    full.0[1].hash = GENESIS.to_string();
    full.0[1].parts = vec![GENESIS.to_string()];
    let output = Output {
        identity_sha256: digest(&before.0[1])?,
        before,
        allocated_bytes: 4096,
        genesis_sha256: GENESIS.into(),
        original: crate::replay::Identity {
            device: 1,
            inode: 4,
            mode: 0o100600,
            uid: 1000,
            gid: 1001,
            link_count: 1,
            length: 100,
            changed_seconds: 11,
            changed_nanoseconds: 2,
            modified_seconds: 10,
            modified_nanoseconds: 4,
        },
    };
    let d = Disposal {
        scope,
        plan,
        output,
        free_bytes_before: 512,
        cursor: Some(cursor),
        jet_intent: true,
        complete: Some(Completion {
            after,
            free_bytes_after: 16384,
            finished_at: 15,
        }),
    };
    d.check_survivor(&full)?;
    Ok((d, full))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{cell::Cell, fs, os::unix::fs::PermissionsExt};

    #[test]
    fn the_current_campaign_never_admits_a_stopped_predecessor() -> Result<()> {
        let current = "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627".parse()?;
        for n in 1..=6 {
            assert!(!eligible_attempt(1000, current, n, 25));
        }
        assert!(!eligible_attempt(1000, current, 7, 24));
        assert!(eligible_attempt(1000, current, 7, 25));
        assert!(eligible_attempt(1000, Uuid::new_v4(), 1, 1));
        assert!(eligible_attempt(1001, current, 1, 25));
        assert!(!eligible_attempt(999, current, 7, 25));
        Ok(())
    }

    #[test]
    fn original_assignment_and_genesis_are_checked_before_the_first_intent() -> Result<()> {
        let (_inputs, mut plan, _, _) = crate::replay::tests::audit_fixture()?;
        let tmp = tempfile::tempdir()?;
        let root = tmp.path();
        fs::set_permissions(root, fs::Permissions::from_mode(0o700))?;
        let db = Connection::open_in_memory()?;
        init(&db)?;
        db.execute(
            "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT NOT NULL)",
            [],
        )?;
        let campaign = state::Campaign::new("fixture".into(), 1001, 1001, root.to_owned())?;
        state::put(&db, "campaign", &campaign)?;
        state::put(&db, "generation", &25)?;
        state::put(&db, "pause", &false)?;
        let mut store = Store::open(&db, "fixture", root, 25)?;
        store.probe = Some(|_| panic!("unexpected live reader check"));
        let create = |kind| -> Result<Uuid> {
            let id = store.allocate_epoch(1001, kind, "e1001-a7")?;
            store.begin(id)?;
            store.pin(id, "e1001-a7")?;
            Ok(id)
        };
        let ids = [
            create(Kind::Snapshot)?,
            create(Kind::Cache)?,
            create(Kind::Archive)?,
        ];
        let source = plan.snapshot_path();
        plan.storage = Some(crate::replay::StorageDirs {
            snapshot: store.path(ids[0])?,
            cache: store.path(ids[1])?,
            output: store.path(ids[2])?,
        });
        fs::copy(source, plan.snapshot_path())?;
        store.close(ids[0])?;
        store.pin(ids[0], "replay-1001-7")?;
        store.release(ids[0], "e1001-a7")?;
        let genesis = plan.output_dir().join("genesis.bin");
        fs::write(&genesis, vec![0u8; 132_347])?;
        fs::set_permissions(&genesis, fs::Permissions::from_mode(0o400))?;
        fs::write(plan.archive_path(), b"unfinished")?;
        fs::set_permissions(plan.archive_path(), fs::Permissions::from_mode(0o600))?;
        File::open(plan.archive_path())?.sync_all()?;
        let order = Order {
            id: Uuid::new_v4(),
            generation: 25,
            attempt: 7,
            plan,
            action: Action::Replay,
            node: campaign.node,
            boot: state::boot()?,
            dir: root.join("ops"),
            issued: now() - 60,
            cpus: vec![0],
            memory: 1,
            runtime: 60,
            disk_floor: 1,
            budget: 1,
            image: state::sha("image"),
            system_scope: None,
            host_ram_floor: None,
            trace_sender: None,
        };
        let end = now();
        let held = Held::bind(&store, &order, end, ids)?;
        held.fence(&store)?;
        temporary_layout(&order, &held.scope.claims[2].dir)?;
        let output = held.output()?;
        let (mut d, _) = completed_fixture()?;
        d.scope = held.scope.clone();
        d.output = output;
        d.complete = None;
        d.jet_intent = false;
        d.cursor = None;
        d.check_order(&order, ids, end)?;
        let mut changed = order.clone();
        changed.attempt += 1;
        assert!(d.check_order(&changed, ids, end).is_err());
        assert!(d.check_order(&order, ids, end + 1).is_err());
        assert!(
            d.check_order(&order, [ids[1], ids[0], ids[2]], end)
                .is_err()
        );
        for (i, (row, _)) in held.rows.iter().enumerate() {
            d.check_claim(i, row)?;
        }
        for previous in [None, Some(&d)] {
            let err = store
                .sweep_failed_agave(
                    &order,
                    end,
                    ids,
                    previous,
                    0..i64::MAX,
                    || Ok(()),
                    |_| panic!("cannot approve a different genesis"),
                )
                .unwrap_err();
            assert!(err.to_string().contains("changed mainnet genesis"), "{err}");
        }
        state::put(&db, "pause", &true)?;
        assert!(held.fence(&store).is_err());
        state::put(&db, "pause", &false)?;
        store.pin(ids[1], "reader")?;
        assert!(held.fence(&store).is_err());
        assert!(Held::bind(&store, &order, end, ids).is_err());
        assert_eq!(fs::read(order.plan.archive_path())?, b"unfinished");
        Ok(())
    }

    fn temporary_layout(base: &Order, output: &Identity) -> Result<()> {
        let mut order = base.clone();
        order.system_scope = Some(Default::default());
        order.issued = INTERRUPTED_AT + 1;
        let cache = Cache::from_order(&order, order.issued + 60, output)?;
        let dir = File::open(order.plan.cache_path())?;
        let mut m = local::recovery_metadata(&dir)?;
        let mut hashes = m.0[0].clone();
        hashes.directory = false;
        hashes.path = HASHES.to_owned();
        hashes.mode = 0o400;
        hashes.size = cache.hashes.len() as u64;
        hashes.hash = sha(cache.hashes.as_bytes());
        m.0.push(hashes);
        cache.check(&m, None)?;
        let mut entry = m.0[0].clone();
        entry.path = ".tmpaBc123".into();
        m.0.insert(1, entry.clone());
        cache.check(&m, None)?;
        for path in [".tmpaBc123/child", ".tmp123abc", ".tmpaBc123"] {
            let mut extra = m.clone();
            let mut changed = entry.clone();
            changed.path = path.into();
            extra.0.insert(2, changed);
            assert!(cache.check(&extra, None).is_err(), "{path}");
        }
        for path in [
            ".tmp",
            ".tmp12345",
            ".tmp1234567",
            ".tmp12345-",
            ".tmp/12345",
        ] {
            let mut changed = m.clone();
            changed.0[1].path = path.into();
            assert!(cache.check(&changed, None).is_err(), "{path}");
        }
        let mut bad = m.clone();
        bad.0[1].directory = false;
        assert!(cache.check(&bad, None).is_err());
        bad.0[1] = entry.clone();
        bad.0[1].mode = 0o777;
        assert!(cache.check(&bad, None).is_err());
        assert!(Temporary::Interrupted.check(&entry, false).is_err());
        entry.path = ".tmpvcDGYq".into();
        Temporary::Interrupted.check(&entry, false)?;
        assert!(Temporary::Interrupted.check(&entry, true).is_err());
        order.issued = INTERRUPTED_AT;
        assert!(
            Cache::from_order(&order, order.issued + 60, output)?
                .check(&m, None)
                .is_err()
        );
        order.id = interruption::OPERATION.parse()?;
        assert!(Temporary::policy(&order).is_err());
        Ok(())
    }

    #[test]
    fn ordered_claims_must_match_their_original_rows_before_landing() -> Result<()> {
        let (mut d, _) = completed_fixture()?;
        for (index, kind) in [Kind::Snapshot, Kind::Cache, Kind::Archive]
            .into_iter()
            .enumerate()
        {
            let claim = &mut d.scope.claims[index];
            let mut row: Artifact = serde_json::from_value(json!({
                "id":claim.id,"epoch":1001,"creator":"e1001-a7","kind":kind,
                "generation":claim.generation,"version":claim.version,"dir":claim.dir,
                "phase":if index == 0 {Retained} else {Writing},
                "manifest":[],"proofs":{},"consumers":["e1001-a7"],"released":[]
            }))?;
            claim.row_sha256 = digest(&row)?;
            d.check_claim(index, &row)?;
            assert!(d.check_claim(3, &row).is_err());
            assert!(d.check_claim((index + 1) % 3, &row).is_err());
            row.consumers.clear();
            assert!(d.check_claim(index, &row).is_err());
            row.version += 1;
            d.check_claim(index, &row)?;
            for (key, value) in [
                ("/epoch", json!(1000)),
                ("/creator", json!("e1001-a6")),
                ("/kind", json!(Kind::Failure)),
                ("/generation", json!(2)),
                ("/id", json!(Uuid::new_v4())),
                ("/version", json!(1)),
                ("/dir/inode", json!(90)),
                ("/dir/mount", json!(99)),
            ] {
                let mut data = json!(row);
                *data.pointer_mut(key).unwrap() = value;
                assert!(
                    d.check_claim(index, &serde_json::from_value(data)?)
                        .is_err(),
                    "{key}"
                );
            }
        }
        Ok(())
    }

    #[test]
    fn completion_requires_a_finished_account_cursor_and_exact_output() -> Result<()> {
        let (d, full) = completed_fixture()?;
        assert!(d.finished());
        assert_eq!(d.original().length, 100);
        assert_eq!(d.summary()["removed_names"], 4);
        assert_eq!(d.summary()["removed_allocated_bytes"], 12288);
        assert_eq!(d.summary()["disposal_sha256"], digest(&d)?);
        let original = d.summary()["plan_sha256"].clone();
        for (key, value) in [
            ("/scope/generation", json!(0)),
            ("/scope/claims/1/dir/mount", json!(78)),
            ("/scope/claims/2/version", json!(0)),
            ("/scope/claims/2/row_sha256", json!("g".repeat(64))),
            ("/scope/claims/0/id", json!(d.scope.claims[2].id)),
            ("/output/identity_sha256", json!(state::sha("other"))),
            ("/output/genesis_sha256", json!(state::sha("other"))),
            ("/output/original/link_count", json!(2)),
            ("/output/original/mode", json!(0o100400)),
            ("/output/original/length", json!(0)),
            ("/output/original/changed_seconds", json!(20)),
            ("/output/allocated_bytes", json!(512)),
            ("/output/before/1/path", json!("epoch-1000.jet")),
            ("/output/before/2/path", json!("other")),
            ("/output/before/2/id/mount", json!(78)),
            ("/output/before/2/mode", json!(0o600)),
            ("/plan/names", json!(1)),
            ("/plan/indexes", json!(0)),
            ("/cursor", Value::Null),
            ("/cursor/remaining", json!(1)),
            ("/cursor/prefixes/0/hash", json!(state::sha("different"))),
            ("/cursor/plan/allocated", json!(0)),
            ("/jet_intent", json!(false)),
            ("/complete/after/1/changed/0", json!(7)),
            ("/complete/finished_at", json!(11)),
        ] {
            let mut raw = json!(d);
            *raw.pointer_mut(key).unwrap() = value;
            let changed: Disposal = serde_json::from_value(raw)?;
            assert!(!changed.finished(), "{key}");
            assert!(changed.check_survivor(&full).is_err(), "{key}");
        }
        let mut pending = d;
        pending.complete = None;
        pending.validate()?;
        assert!(!pending.finished());
        assert_eq!(pending.summary()["removed_names"], 0);
        assert_eq!(pending.summary()["plan_sha256"], original);
        assert!(pending.check_survivor(&full).is_err());
        pending.jet_intent = false;
        pending.cursor = None;
        pending.validate()?;
        assert_eq!(pending.summary()["removed_allocated_bytes"], 0);
        assert_eq!(pending.summary()["plan_sha256"], original);
        for (path, value) in [
            ("/scope/claims/0/version", json!(4)),
            ("/plan/targets", json!(state::sha("different targets"))),
            ("/output/before/2/modified/0", json!(11)),
            ("/free_bytes_before", json!(100)),
        ] {
            let mut data = json!(pending);
            *data.pointer_mut(path).unwrap() = value;
            let other: Disposal = serde_json::from_value(data)?;
            other.validate()?;
            assert_ne!(other.summary()["plan_sha256"], original, "{path}");
        }
        Ok(())
    }

    // Exercise the descriptor-relative unlink and restart boundary with
    // synthetic files. The surrounding census independently hashes genesis.
    fn intent() -> Result<(tempfile::TempDir, Disposal)> {
        let (mut d, _) = completed_fixture()?;
        let tmp = tempfile::tempdir()?;
        for claim in &mut d.scope.claims {
            let dir = tmp.path().join(claim.id.to_string());
            fs::create_dir(&dir)?;
            fs::set_permissions(&dir, fs::Permissions::from_mode(0o700))?;
            claim.dir = local::identity(&File::open(&dir)?)?;
        }
        let path = tmp.path().join(d.scope.claims[2].id.to_string());
        for (name, len, mode) in [
            ("epoch-1001.jet", 100, 0o600),
            ("genesis.bin", 132347, 0o400),
        ] {
            let target = path.join(name);
            fs::write(&target, vec![1u8; len])?;
            fs::set_permissions(&target, fs::Permissions::from_mode(mode))?;
            File::open(target)?.sync_all()?;
        }
        let meta = fs::metadata(path.join("epoch-1001.jet"))?;
        d.scope.uid = meta.uid();
        d.scope.gid = meta.gid();
        d.scope.end = now();
        d.output.original = (&meta).into();
        d.output.allocated_bytes = meta.blocks() * 512;
        d.output.before = local::recovery_metadata(&File::open(path)?)?;
        d.output.identity_sha256 = digest(&d.output.before.0[1])?;
        d.complete = None;
        d.validate()?;
        Ok((tmp, d))
    }

    #[test]
    fn one_unlink_and_a_repeated_directory_sync_preserve_genesis() -> Result<()> {
        let (tmp, mut d) = intent()?;
        let name = d.scope.claims[2].id.to_string();
        let parent = File::open(tmp.path())?;
        let path = tmp.path().join(&name);
        let before = d.output.before.clone();
        d.jet_intent = false;
        assert!(d.remove_output(&parent, &name, &before, || Ok(())).is_err());
        d.jet_intent = true;
        assert!(path.join("epoch-1001.jet").is_file());
        let after = d.remove_output(&parent, &name, &before, || Ok(()))?;
        assert!(!path.join("epoch-1001.jet").exists());
        assert_eq!(after.0[1], before.0[2]);
        assert_eq!(d.remove_output(&parent, &name, &after, || Ok(()))?, after);
        d.complete = Some(Completion {
            after: after.clone(),
            free_bytes_after: 1,
            finished_at: now(),
        });
        assert!(d.finished());
        assert!(d.remove_output(&parent, &name, &after, || Ok(())).is_err());
        Ok(())
    }

    #[test]
    fn compact_indexes_survive_unlink_restart_and_landing_verification() -> Result<()> {
        let (tmp, mut d) = intent()?;
        let parent = File::open(tmp.path())?;
        let name = d.scope.claims[2].id.to_string();
        let output = tmp.path().join(&name);
        let compact = output.join("compact-indexes");
        fs::create_dir(&compact)?;
        fs::set_permissions(&compact, fs::Permissions::from_mode(0o700))?;
        let mut indexes = Vec::new();
        for epoch in [1000, 1001] {
            let folder = compact.join(epoch.to_string());
            fs::create_dir(&folder)?;
            fs::set_permissions(&folder, fs::Permissions::from_mode(0o700))?;
            for kind in ["cid-to-offset-and-size", "slot-to-cid"] {
                let file = folder.join(format!(
                    "epoch-{epoch}-bafyrei{}-mainnet-{kind}.index",
                    "a".repeat(52)
                ));
                fs::write(&file, b"index")?;
                fs::set_permissions(&file, fs::Permissions::from_mode(0o600))?;
                File::open(&file)?.sync_all()?;
                indexes.push(file);
            }
        }
        let before = local::portable_metadata(&parent, &name)?;
        d.output.identity_sha256 = digest(partial_members(&before, 1001)?.1)?;
        d.output.before = before.clone();
        d.validate()?;
        assert_eq!(before, output_metadata(&output)?);
        for (field, value) in [
            ("/1/path", json!("unrecognized")),
            ("/1/mode", json!(0o755)),
            ("/2/path", json!("compact-indexes/999")),
            ("/3/path", json!("compact-indexes/1000/unknown")),
            ("/3/uid", json!(0xffff_ffffu32)),
            ("/3/mode", json!(0o666)),
            ("/3/id/mount", json!(0)),
        ] {
            let mut data = json!(before);
            *data.pointer_mut(field).unwrap() = value;
            assert!(
                partial_members(&serde_json::from_value(data)?, 1001).is_err(),
                "{field}"
            );
        }
        let after = d.remove_output(&parent, &name, &before, || Ok(()))?;
        assert!(!output.join("epoch-1001.jet").exists());
        for index in &indexes {
            assert_eq!(fs::read(index)?, b"index");
        }
        assert_eq!(d.remove_output(&parent, &name, &after, || Ok(()))?, after);
        let mut full = after.clone();
        for item in full.0.iter_mut().filter(|e| !e.directory) {
            item.hash = if item.path == "genesis.bin" {
                GENESIS.to_owned()
            } else {
                state::sha("index")
            };
            item.parts.push(item.hash.clone());
        }
        let mut done = d.clone();
        done.complete = Some(Completion {
            after: after.clone(),
            free_bytes_after: 1,
            finished_at: now(),
        });
        done.check_survivor(&full)?;
        full.0[3].parts.clear();
        assert!(done.check_survivor(&full).is_err());
        fs::write(&indexes[0], b"changed")?;
        let changed = local::portable_metadata(&parent, &name)?;
        assert!(
            d.remove_output(&parent, &name, &changed, || Ok(()))
                .is_err()
        );
        assert!(d.remove_output(&parent, &name, &after, || Ok(())).is_err());
        assert_eq!(fs::read(&indexes[0])?, b"changed");
        Ok(())
    }

    #[test]
    fn changed_members_revocation_and_competing_links_block_unlink() -> Result<()> {
        for case in ["busy", "intent", "link", "replace", "extra", "genesis"] {
            let (tmp, mut d) = intent()?;
            let name = d.scope.claims[2].id.to_string();
            let path = tmp.path().join(&name);
            let file = path.join("epoch-1001.jet");
            let parent = File::open(tmp.path())?;
            let count = Cell::new(0);
            match case {
                "intent" => d.jet_intent = false,
                "link" => fs::hard_link(&file, tmp.path().join("link"))?,
                "replace" => {
                    fs::rename(&file, tmp.path().join("moved"))?;
                    fs::write(&file, b"another")?;
                }
                "extra" => fs::write(path.join("complete"), b"unexpected")?,
                "genesis" => fs::remove_file(path.join("genesis.bin"))?,
                "busy" => (),
                _ => unreachable!(),
            }
            let result = d.remove_output(&parent, &name, &d.output.before, || {
                count.set(count.get() + 1);
                ensure!(case != "busy" || count.get() < 2, "lease revoked");
                Ok(())
            });
            assert!(result.is_err(), "{case}");
            assert!(file.is_file(), "{case}");
        }
        Ok(())
    }
}
