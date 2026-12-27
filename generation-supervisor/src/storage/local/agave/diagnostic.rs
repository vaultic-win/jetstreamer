//! Only the accounts cache of a failed, superseded private restore.
//! Keep the snapshot, Bank, checkpoint file, alias directories and link to
//! the empty farm until ordinary post-landing workspace retirement.
use super::super::disposable::Scratch;
use super::*;
use crate::executor::Order;

const INDEX: &str = "scratch/accounts-index";
const RUN: &str = "scratch/accounts-run/run";
const BATCH: usize = 1024;

pub(crate) struct DiagnosticCache<'a> {
    path: &'a Path,
    workspace: &'a Scratch,
    archive: String,
    slot: u64,
    hashes: String,
}

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq, Clone)]
#[serde(deny_unknown_fields)]
pub(crate) struct AccountSweep {
    pub accounts: u64,
    pub indexes: u64,
    pub allocated: u64,
    preserved: String,
    // All permissible suffixes of the current batch. A crash may have
    // removed its first few entries, never its successors or a new file.
    remaining: usize,
    suffixes: Vec<String>,
}

impl AccountSweep {
    pub(crate) fn finished(&self) -> bool {
        self.remaining == 0
            && self.suffixes == [hex::encode([0u8; 32])]
            && self.accounts > 0
            && self.indexes > 1
            && self.preserved.len() == 64
    }
}

struct Target {
    file: usize,
    alias: Option<usize>,
    account: bool,
}

impl DiagnosticCache<'_> {
    pub(crate) fn new<'a>(order: &'a Order, workspace: &'a Scratch) -> Result<DiagnosticCache<'a>> {
        let (slot, hashes) = order.plan.agave_cache_inputs()?;
        ensure!(
            order.plan.storage.is_none()
                && matches!(
                    order.action,
                    crate::executor::Action::DiagnosticReplay {
                        stop_after_restore: true,
                        ..
                    }
                )
                && order.plan.epoch == 1000,
            "not a private restore"
        );
        let archive = order
            .plan
            .snapshot_path()
            .file_name()
            .and_then(|s| s.to_str())
            .context("no snapshot basename")?
            .to_owned();
        Ok(DiagnosticCache {
            path: &order.plan.root,
            workspace,
            archive,
            slot,
            hashes,
        })
    }

    fn root(&self) -> Result<File> {
        ensure!(
            &Scratch::capture(self.path)? == self.workspace,
            "workspace changed"
        );
        let root = private_root(self.path)?;
        ensure!(
            identity(&root)? == self.workspace.directory,
            "workspace identity changed"
        );
        Ok(root)
    }
    fn request(&self, state: &Identity) -> Result<Vec<u8>> {
        serde_json::to_vec(&CensusRequest::Diagnostic(DiagnosticRequest {
            canonical_root: self.path.parent().context("no epoch parent")?.to_owned(),
            diagnostic_agave_v1: Uuid::parse_str(
                self.path
                    .file_name()
                    .and_then(|name| name.to_str())
                    .context("not a UUID")?,
            )?,
            directory: self.workspace.directory.clone(),
            state: state.clone(),
            archive_name: self.archive.clone(),
            bootstrap_slot: self.slot,
        }))
        .map_err(Into::into)
    }
    fn unused(&self, manifest: &Manifest) -> Result<()> {
        let input = self.request(&manifest.0.first().context("no state")?.id)?;
        if unsafe { libc::geteuid() } == 0 {
            let (path, ids) = census_tree(&parse_request(&input)?, 0)?;
            scan_host(&path, &ids)
        } else {
            checked_helper(&input)
        }
    }

    // Full removal is separately authorized only at the end of the
    // workspace lifetime. The caller subsequently performs a link-free
    // census and ordinary Scratch::clear under its existing intent.
    pub(crate) fn prepare_final(&self, fence: impl Fn() -> Result<()>) -> Result<()> {
        self.prepare_final_checked(fence, |m| self.unused(m))
    }

    fn prepare_final_checked(
        &self,
        fence: impl Fn() -> Result<()>,
        census: impl FnMut(&Manifest) -> Result<()>,
    ) -> Result<()> {
        if !self.path.try_exists()? {
            return Ok(());
        }
        let parent = private_root(self.path.parent().context("no parent")?)?;
        let name = self
            .path
            .file_name()
            .and_then(|s| s.to_str())
            .context("no operation")?;
        let state = format!("{name}/state");
        if !present(&self.root()?, "state")? {
            return Ok(());
        }
        // No open workspace descriptor across the process scan.
        normalize_at(&parent, &state, &self.archive, self.slot, census, || {
            fence()?;
            ensure!(
                &Scratch::capture(self.path)? == self.workspace,
                "workspace moved"
            );
            Ok(())
        })?;
        Ok(())
    }

    pub(crate) fn prune(
        &self,
        previous: Option<&AccountSweep>,
        journal: impl FnMut(&AccountSweep) -> Result<()>,
        fence: impl FnMut() -> Result<()>,
    ) -> Result<AccountSweep> {
        self.prune_checked(previous, journal, fence, |m| self.unused(m))
    }

    fn prune_checked(
        &self,
        previous: Option<&AccountSweep>,
        mut journal: impl FnMut(&AccountSweep) -> Result<()>,
        mut fence: impl FnMut() -> Result<()>,
        unused: impl FnOnce(&Manifest) -> Result<()>,
    ) -> Result<AccountSweep> {
        fence()?;
        let layout = Layout::new(&self.archive, self.slot)?;
        let cache = || open_dir(&self.root()?, "state");
        let inventory = || Inventory::inspect(&cache()?, unsafe { libc::geteuid() }, &layout);
        let mut tree = inventory()?;
        let ledger = self.ledger()?;
        let (targets, mut progress) =
            self.targets(&tree, &layout, previous.is_some(), ledger.as_ref())?;
        let mut chain = vec![[0u8; 32]; targets.len() + 1];
        for (i, t) in targets.iter().enumerate().rev() {
            let mut entry = tree.manifest.0[t.file].clone();
            // The link count and ctime change once when the paired alias
            // disappears. Preserve every other field across that one step.
            if t.account {
                entry.changed = (0, 0);
            }
            let mut hash = Sha256::new();
            hash.update(chain[i + 1]);
            hash.update(serde_json::to_vec(&entry)?);
            chain[i] = hash.finalize().into();
        }
        if let Some(old) = previous {
            let offset = old
                .remaining
                .checked_sub(targets.len())
                .context("cache grew")?;
            ensure!(
                old.preserved == progress.preserved
                    && old.suffixes.get(offset) == Some(&hex::encode(chain[0])),
                "different diagnostic progress"
            );
            progress = old.clone();
        }
        fence()?;
        unused(&tree.manifest)?;
        let dir = cache()?;
        tree.revalidate(&dir, &layout)?;
        ensure!(
            self.ledger()? == ledger,
            "diagnostic ledger changed during census"
        );
        let mut dirty = BTreeMap::new();
        for (batch, chunk) in targets.chunks(BATCH).enumerate() {
            fence()?;
            ensure!(
                self.ledger()? == ledger,
                "diagnostic ledger changed during sweep"
            );
            let start = batch * BATCH;
            progress.remaining = targets.len() - start;
            progress.suffixes = chain[start..=start + chunk.len()]
                .iter()
                .map(hex::encode)
                .collect();
            journal(&progress)?;
            let r = (|| -> Result<()> {
                for (n, t) in chunk.iter().enumerate() {
                    if n % 128 == 0 {
                        fence()?;
                    }
                    let current = cache()?;
                    if let Some(alias) = t.alias {
                        tree.reduce(&current, &layout, alias, Some(t.file), &mut dirty)?;
                    }
                    tree.unlink_account(&current, t.file, &mut dirty)?;
                }
                Ok(())
            })();
            for d in dirty.values() {
                d.sync_all()?;
            }
            dirty.clear();
            r?;
        }
        drop(dir);
        drop(tree);
        fence()?;
        ensure!(
            self.ledger()? == ledger,
            "diagnostic ledger changed after sweep"
        );
        let (left, after) = self.targets(&inventory()?, &layout, true, ledger.as_ref())?;
        ensure!(
            left.is_empty() && after.preserved == progress.preserved,
            "diagnostic workspace changed during retirement"
        );
        for name in [ACCOUNTS, layout.farm.as_str(), INDEX] {
            open_dir(&cache()?, name)?.sync_all()?;
        }
        fence()?;
        progress.remaining = 0;
        progress.suffixes = vec![hex::encode([0u8; 32])];
        Ok(progress)
    }
}

impl Inventory {
    fn unlink_account(
        &mut self,
        cache: &File,
        i: usize,
        dirty: &mut BTreeMap<usize, File>,
    ) -> Result<()> {
        let item = &self.manifest.0[i];
        let (path, name) = item.path.rsplit_once('/').context("no account parent")?;
        ensure!(
            matches!(path, ACCOUNTS | INDEX) && self.links[i] == 1 && !item.directory,
            "not an exclusive account file"
        );
        self.check(0, &cache.metadata()?)?;
        let parent = open_dir(cache, path)?;
        let dir = self.dirs[path];
        self.check(dir, &parent.metadata()?)?;
        let fd = open(&parent, name, libc::O_PATH, 0)?;
        let leaf = component(name)?;
        self.check(i, &fd.metadata()?)?;
        // SAFETY: no path components, pinned parent and matching open leaf.
        if unsafe { libc::unlinkat(parent.as_raw_fd(), leaf.as_ptr(), 0) } != 0 {
            return Err(io::Error::last_os_error().into());
        }
        let m = dirty.entry(dir).or_insert(parent).metadata()?;
        ensure!(fd.metadata()?.nlink() == 0, "account still linked");
        let entry = &mut self.manifest.0[dir];
        entry.modified = (m.mtime(), m.mtime_nsec());
        entry.changed = (m.ctime(), m.ctime_nsec());
        entry.allocated = m.blocks() * 512;
        self.check(dir, &m)
    }
}

impl DiagnosticCache<'_> {
    // A private diagnostic has no registered output. Its destination is
    // <workspace>/ledger. Bind the node's receipt tree to that exact directory
    // without retaining an open handle across the process census.
    fn ledger(&self) -> Result<Option<Identity>> {
        let root = self.root()?;
        if !present(&root, "ledger")? {
            return Ok(None);
        }
        let ledger = open_dir(&root, "ledger")?;
        let m = ledger.metadata()?;
        ensure!(
            m.uid() == unsafe { libc::geteuid() }
                && m.gid() == root.metadata()?.gid()
                && m.mode() & 0o7777 == 0o700,
            "untrusted diagnostic ledger"
        );
        Ok(Some(identity(&ledger)?))
    }

    fn targets(
        &self,
        tree: &Inventory,
        layout: &Layout,
        resuming: bool,
        ledger: Option<&Identity>,
    ) -> Result<(Vec<Target>, AccountSweep)> {
        let mut done = AccountSweep {
            accounts: 0,
            indexes: 0,
            allocated: 0,
            preserved: String::new(),
            remaining: 0,
            suffixes: vec![],
        };
        let entries = &tree.manifest.0;
        let gid = entries[0].gid;
        let mut dirs = BTreeSet::from([
            "",
            "scratch",
            ACCOUNTS,
            RUN,
            "scratch/accounts-run/snapshot",
            &layout.farm,
            INDEX,
            &layout.extract,
            &layout.snapshots,
            &layout.bank,
        ]);
        let links = format!("{}/accounts_hardlinks", layout.bank);
        dirs.insert(&links);
        let mut proof = BTreeSet::from([
            "epoch-hashes.txt".to_owned(),
            layout.pointer.clone(),
            format!("{}/version", layout.extract),
            format!("{}/version", layout.bank),
            format!("{}/status_cache", layout.snapshots),
            format!("{}/status_cache", layout.bank),
            format!("{}/{}", layout.bank, self.slot),
            format!("{}/.stage_unpacked", layout.extract),
            format!("{}/.stage_meta_fixed", layout.extract),
        ]);
        let aliases: BTreeMap<_, _> = tree.redundant.iter().copied().collect();
        let mut targets = Vec::new();
        let mut alias_count = 0;
        let mut farm_count = 0;
        let mut preserved = Sha256::new();
        // private_epoch_scope creates these six directories and the empty
        // E1000 lease before restore. Never select any of them for removal.
        // A cache without a ledger must still pass the original exact layout.
        let mut scope_dirs = BTreeSet::new();
        let mut lease = None;
        if let Some(out) = ledger {
            let scope = format!(
                "destination-{:x}",
                Sha256::digest(self.path.join("ledger").as_os_str().as_bytes())
            );
            let batches = format!("{scope}/evidence/archive-batches");
            scope_dirs.extend([
                scope.clone(),
                format!("{scope}/locks"),
                format!("{scope}/work"),
                format!("{scope}/evidence"),
                format!("{batches}/destination-{:016x}-{:016x}", out.dev, out.inode),
                batches,
            ]);
            lease = Some(format!("{scope}/locks/epoch-1000.lock"));
            preserved.update(serde_json::to_vec(out)?);
        }
        let mut saw_restart = false;
        for (i, item) in entries.iter().enumerate() {
            let path = item.path.as_str();
            ensure!(item.gid == gid, "diagnostic group changed");
            if scope_dirs.remove(path) {
                ensure!(
                    item.directory && item.mode == 0o700,
                    "invalid diagnostic destination directory"
                );
                preserved.update(serde_json::to_vec(item)?);
                continue;
            }
            if lease.as_deref() == Some(path) {
                ensure!(
                    !item.directory
                        && item.mode == 0o600
                        && item.size == 0
                        && item.allocated == 0
                        && tree.links[i] == 1,
                    "invalid diagnostic epoch lease"
                );
                lease = None;
                preserved.update(serde_json::to_vec(item)?);
                continue;
            }
            if item.directory {
                let mode = if path == layout.snapshots || path == layout.bank {
                    0o755
                } else {
                    0o700
                };
                ensure!(
                    dirs.remove(path) && item.mode == mode,
                    "foreign diagnostic directory"
                );
                preserved.update(serde_json::to_vec(&(
                    path, &item.id, item.mode, item.uid, item.gid,
                ))?);
                continue;
            }
            if proof.remove(path) {
                let (mode, nlink) = if path == "epoch-hashes.txt" {
                    (0o400, 1)
                } else if path == layout.pointer {
                    (0o777, 1)
                } else if path.ends_with("/version") || path.ends_with("/status_cache") {
                    (0o600, 2)
                } else {
                    (0o600, 1)
                };
                ensure!(
                    item.mode == mode && tree.links[i] == nlink,
                    "unexpected diagnostic evidence"
                );
                preserved.update(serde_json::to_vec(item)?);
                continue;
            }
            let (base, name) = path.rsplit_once('/').context("unknown work file")?;
            ensure!(item.mode == 0o600, "unexpected diagnostic permissions");
            if base == layout.farm {
                ensure!(tree.links[i] == 2, "unpaired farm member");
                farm_count += 1;
                continue;
            }
            let account = base == ACCOUNTS;
            let alias = aliases.get(&i).copied();
            if account {
                let (slot, number) = name.split_once('.').context("unexpected appendvec")?;
                let slot_num = slot.parse::<u64>()?;
                ensure!(
                    slot_num <= self.slot
                        && slot_num.to_string() == slot
                        && number.parse::<u64>()?.to_string() == number,
                    "invalid appendvec"
                );
                if let Some(a) = alias {
                    ensure!(
                        tree.links[i] == 2 && entries[a].path == format!("{}/{name}", layout.farm),
                        "foreign account link"
                    );
                    alias_count += 1;
                } else {
                    // The only possible partial pair is the first remaining target.
                    ensure!(
                        resuming && targets.is_empty() && tree.links[i] == 1,
                        "unexpected single account"
                    );
                }
                done.accounts += 1;
            } else {
                ensure!(
                    base == INDEX
                        && tree.links[i] == 1
                        && alias.is_none()
                        && (name == "accounts_index_restart"
                            || name.parse::<u128>()?.to_string() == name),
                    "foreign diagnostic file"
                );
                saw_restart |= name == "accounts_index_restart";
                done.indexes += 1;
            }
            done.allocated = done
                .allocated
                .checked_add(item.allocated)
                .context("diagnostic allocation overflow")?;
            targets.push(Target {
                file: i,
                alias,
                account,
            });
        }
        ensure!(
            dirs.is_empty()
                && scope_dirs.is_empty()
                && lease.is_none()
                && proof.is_empty()
                && tree.pointer.is_some()
                && alias_count == farm_count
                && (resuming || (done.accounts > 0 && saw_restart && done.indexes > 1)),
            "incomplete diagnostic cache"
        );
        let dir = open_dir(&self.root()?, "state")?;
        let mut file = read_file(&dir, "epoch-hashes.txt")?;
        ensure!(
            file.metadata()?.len() == self.hashes.len() as u64,
            "checkpoint size"
        );
        let mut bytes = vec![0; self.hashes.len()];
        file.read_exact(&mut bytes)?;
        ensure!(
            bytes == self.hashes.as_bytes(),
            "different diagnostic checkpoints"
        );
        done.preserved = hex::encode(preserved.finalize());
        Ok((targets, done))
    }
}

#[cfg(test)]
mod tests;
