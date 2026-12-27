//! Remove reviewed account data from a stopped production cache. The caller
//! owns the storage lock, review, generation fence and durable journal. The
//! same cache, including its Bank and hardlink farm, remains in custody.
use super::*;

const RUN: &str = "scratch/accounts-run/run";
const INDEX: &str = "scratch/accounts-index";
const BATCH: usize = 1024;
type Directories = [Option<String>; 4];

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(crate) struct SweepPlan {
    pub accounts: u64,
    pub indexes: u64,
    pub names: u64,
    pub allocated: u64,
    pub targets: String,
    pub preserved: String,
    pub directories: String,
}

// The hash after each possible prefix of one batch. An interrupted unlink
// changes the parent stamps and can change the ctime of one surviving inode.
#[derive(Serialize, Deserialize, Clone, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Prefix {
    hash: String,
    partial: bool,
    touched: u8,
}

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(crate) struct Cursor {
    pub plan: SweepPlan,
    remaining: u64,
    directories: Directories,
    first_changed: Option<(i64, i64)>,
    prefixes: Vec<Prefix>,
}

impl Cursor {
    pub fn finished(&self) -> bool {
        self.remaining == 0
            && self.first_changed.is_none()
            && matches!(self.prefixes.as_slice(), [p] if !p.partial && p.touched == 0 && p.hash == self.plan.targets)
    }

    fn resume(&self, expected: &SweepPlan, s: &Scan) -> Result<Prefix> {
        ensure!(
            self.plan == *expected
                && self.remaining <= expected.names
                && self.prefixes.len() == 1 + self.remaining.min(BATCH as u64) as usize,
            "invalid account sweep cursor"
        );
        let skipped = self
            .remaining
            .checked_sub(s.plan.names)
            .context("account cache grew")?;
        let mut prefix = self
            .prefixes
            .get(usize::try_from(skipped)?)
            .context("account sweep exceeded its journaled batch")?
            .clone();
        if skipped == 0 {
            ensure!(
                self.first_changed == s.first_changed(),
                "account changed after journal"
            );
        }
        for (n, stamp) in s.directories()?.iter().enumerate() {
            ensure!(
                prefix.touched & (1 << n) != 0 || stamp == &self.directories[n],
                "untouched account directory changed"
            );
        }
        prefix.touched = 0;
        Ok(prefix)
    }
}

struct Target {
    victim: usize,
    // Always the last name in the group. Inventory::reduce refreshes
    // this single survivor's metadata after removing any other name.
    last: usize,
    links: u64,
    parent: u8,
}

impl Prefix {
    fn initial() -> Self {
        Self {
            hash: sha(b"agave-reviewed-accounts-v1"),
            partial: false,
            touched: 0,
        }
    }

    fn advance(&mut self, tree: &Inventory, t: &Target) -> Result<()> {
        let mut entry = tree.manifest.0[t.victim].clone();
        // The first name binds the original ctime and full link count.
        // Later names bind the decremented count and every stable field.
        if self.partial {
            entry.changed = (0, 0);
        }
        self.hash = sha(&serde_json::to_vec(&(
            &self.hash,
            self.partial,
            t.links,
            t.parent,
            entry,
        ))?);
        self.partial = t.links > 1;
        self.touched |= 1 << t.parent;
        Ok(())
    }
}

struct Scan {
    tree: Inventory,
    plan: SweepPlan,
    targets: Vec<Target>,
    parents: [Option<usize>; 4],
}

impl Scan {
    fn read(
        root: &File,
        name: &str,
        archive: &str,
        slot: u64,
        layout: &Layout,
        check: &impl Fn(&Manifest) -> Result<()>,
    ) -> Result<Self> {
        component(name)?;
        let tree = Inventory::inspect(&open_dir(root, name)?, unsafe { libc::geteuid() }, layout)?;
        // No cache descriptors across the caller's host process census.
        check(&tree.manifest)?;
        tree.revalidate(&open_dir(root, name)?, layout)?;

        let dirs: [&str; 4] = [ACCOUNTS, RUN, &layout.farm, INDEX];
        let parents = dirs.map(|p| tree.dirs.get(p).copied());
        let entries = &tree.manifest.0;
        let mut preserved = Sha256::new();
        preserved.update(serde_json::to_vec(&(name, archive, slot))?);
        let mut targets = Vec::new();
        for (i, e) in entries.iter().enumerate() {
            if e.directory && parents.contains(&Some(i)) {
                // Unlink can change only these directories' times and blocks.
                // Pin the other metadata and check full stamps separately.
                preserved.update(serde_json::to_vec(&(
                    &e.path,
                    &e.id,
                    e.mode,
                    e.uid,
                    e.gid,
                    tree.links[i],
                ))?);
                continue;
            }
            if !e.directory
                && let Some((base, leaf)) = e.path.rsplit_once('/')
                && let Some(parent) = dirs.iter().position(|d| *d == base)
            {
                ensure!(
                    e.mode == 0o600 && e.gid == entries[0].gid,
                    "untrusted account scratch"
                );
                if base == INDEX {
                    ensure!(
                        tree.links[i] == 1
                            && (leaf == "accounts_index_restart"
                                || leaf.parse::<u128>().is_ok_and(|v| v.to_string() == leaf)),
                        "invalid account index"
                    );
                } else {
                    let (part, id) = leaf.split_once('.').context("unknown appendvec")?;
                    let number = part.parse::<u64>()?;
                    ensure!(
                        number.to_string() == part
                            && (base == RUN || number <= slot)
                            && id.parse::<u64>()?.to_string() == id,
                        "invalid appendvec"
                    );
                }
                targets.push(Target {
                    victim: i,
                    last: i,
                    links: 1,
                    parent: parent as u8,
                });
                continue;
            }
            preserved.update(serde_json::to_vec(&(e, tree.links[i]))?);
        }

        // Stable under every removal, including a loader copy with exactly
        // the same basename but a different inode. Delete aliases before
        // the lexically first member of each group.
        targets.sort_unstable_by_key(|t| (entries[t.victim].id.inode, std::cmp::Reverse(t.victim)));
        let mut plan = SweepPlan {
            accounts: 0,
            indexes: 0,
            allocated: 0,
            names: targets.len() as u64,
            targets: String::new(),
            preserved: hex::encode(preserved.finalize()),
            directories: String::new(),
        };
        for group in targets.chunk_by_mut(|a, b| entries[a.victim].id == entries[b.victim].id) {
            let last = group.last().unwrap().victim;
            let count = group.len() as u64;
            for (n, t) in group.iter_mut().enumerate() {
                ensure!(
                    tree.links[t.victim] == count
                        && entries[t.victim].allocated == entries[last].allocated,
                    "account aliases disagree"
                );
                t.last = last;
                t.links = count - n as u64;
            }
            if entries[last].path.starts_with("scratch/accounts-index/") {
                plan.indexes += 1;
            } else {
                plan.accounts += 1;
            }
            plan.allocated = plan
                .allocated
                .checked_add(entries[last].allocated)
                .context("account allocation overflow")?;
        }
        let mut scan = Self {
            tree,
            plan,
            targets,
            parents,
        };
        scan.plan.directories = sha(&serde_json::to_vec(&scan.directories()?)?);
        Ok(scan)
    }

    fn first_changed(&self) -> Option<(i64, i64)> {
        self.targets
            .first()
            .map(|t| self.tree.manifest.0[t.victim].changed)
    }

    fn directories(&self) -> Result<Directories> {
        let mut stamps = Directories::default();
        for (n, dir) in self.parents.iter().enumerate() {
            if let Some(i) = dir {
                stamps[n] = Some(sha(&serde_json::to_vec(&self.tree.manifest.0[*i])?));
            }
        }
        Ok(stamps)
    }

    fn complete(&mut self, mut prefix: Prefix) -> Result<()> {
        for t in &self.targets {
            prefix.advance(&self.tree, t)?;
        }
        ensure!(!prefix.partial, "missing account survivor");
        self.plan.targets = prefix.hash;
        Ok(())
    }

    fn sync(&self, cache: &File) -> Result<()> {
        self.tree.check(0, &cache.metadata()?)?;
        for i in self.parents.into_iter().flatten() {
            let dir = open_dir(cache, &self.tree.manifest.0[i].path)?;
            self.tree.check(i, &dir.metadata()?)?;
            dir.sync_all()?;
            self.tree.check(i, &dir.metadata()?)?;
        }
        Ok(())
    }
}

pub(in crate::storage) fn inspect(
    root: &File,
    name: &str,
    archive: &str,
    slot: u64,
    check: impl Fn(&Manifest) -> Result<()>,
) -> Result<SweepPlan> {
    let mut scan = Scan::read(
        root,
        name,
        archive,
        slot,
        &Layout::new(archive, slot)?,
        &check,
    )?;
    scan.complete(Prefix::initial())?;
    Ok(scan.plan)
}

fn unlink_last(
    tree: &mut Inventory,
    cache: &File,
    i: usize,
    dirty: &mut BTreeMap<usize, File>,
) -> Result<()> {
    let e = &tree.manifest.0[i];
    ensure!(
        !e.directory && tree.pointer != Some(i) && tree.links[i] == 1,
        "not a final account name"
    );
    let (path, leaf) = e.path.rsplit_once('/').context("missing account parent")?;
    let parent = open_dir(cache, path)?;
    let index = tree.dirs[path];
    tree.check(0, &cache.metadata()?)?;
    tree.check(index, &parent.metadata()?)?;
    let victim = open(&parent, leaf, libc::O_PATH, 0)?;
    let leaf = component(leaf)?;
    tree.check(i, &victim.metadata()?)?;
    // SAFETY: single checked component relative to the open, verified parent.
    if unsafe { libc::unlinkat(parent.as_raw_fd(), leaf.as_ptr(), 0) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    let m = dirty.entry(index).or_insert(parent).metadata()?;
    ensure!(victim.metadata()?.nlink() == 0, "account still linked");
    let dir = &mut tree.manifest.0[index];
    dir.modified = (m.mtime(), m.mtime_nsec());
    dir.changed = (m.ctime(), m.ctime_nsec());
    dir.allocated = m.blocks() * 512;
    tree.check(index, &m)
}

#[allow(clippy::too_many_arguments)]
pub(in crate::storage) fn sweep(
    root: &File,
    name: &str,
    archive: &str,
    slot: u64,
    expected: &SweepPlan,
    prior: Option<&Cursor>,
    window: std::ops::Range<i64>,
    check: impl Fn(&Manifest) -> Result<()>,
    fence: impl Fn() -> Result<()>,
    mut journal: impl FnMut(&Cursor) -> Result<()>,
) -> Result<Cursor> {
    fence()?;
    let layout = Layout::new(archive, slot)?;
    let read = || Scan::read(root, name, archive, slot, &layout, &check);
    let mut s = read()?;
    let mut prefix = match prior {
        Some(old) => old.resume(expected, &s)?,
        None => Prefix::initial(),
    };
    s.complete(prefix.clone())?;
    ensure!(
        s.plan.targets == expected.targets
            && s.plan.preserved == expected.preserved
            && ((prior.is_some() && s.plan.names < expected.names) || s.plan == *expected),
        "changed account sweep inventory"
    );
    fence()?;
    // Recover an interrupted sync before replacing its write-ahead cursor,
    // even if the final unlink already happened.
    if prior.is_some() {
        s.sync(&open_dir(root, name)?)?;
    }

    for (batch, chunk) in s.targets.chunks(BATCH).enumerate() {
        let mut cursor = Cursor {
            plan: expected.clone(),
            remaining: s.plan.names - (batch * BATCH) as u64,
            directories: s.directories()?,
            first_changed: Some(s.tree.manifest.0[chunk[0].last].changed),
            prefixes: vec![prefix.clone()],
        };
        for t in chunk {
            prefix.advance(&s.tree, t)?;
            cursor.prefixes.push(prefix.clone());
        }
        prefix.touched = 0;
        fence()?;
        journal(&cursor)?;
        let mut dirty = BTreeMap::new();
        let result = (|| -> Result<()> {
            for (n, t) in chunk.iter().enumerate() {
                if n % 128 == 0 {
                    fence()?;
                }
                ensure!(
                    window.contains(&crate::state::now()),
                    "account sweep authority expired"
                );
                let cache = open_dir(root, name)?;
                if t.victim == t.last {
                    unlink_last(&mut s.tree, &cache, t.victim, &mut dirty)?;
                } else {
                    s.tree
                        .reduce(&cache, &layout, t.victim, Some(t.last), &mut dirty)?;
                }
            }
            Ok(())
        })();
        // Also flush a partial batch on refusal. A failed flush leaves its
        // cursor in force, so recovery must sync again before progressing.
        for parent in dirty.values() {
            parent.sync_all()?;
        }
        result?;
        s.sync(&open_dir(root, name)?)?;
    }

    let directories = s.directories()?;
    drop(s);
    fence()?;
    let after = read()?;
    ensure!(
        after.targets.is_empty()
            && after.plan.preserved == expected.preserved
            && after.directories()? == directories,
        "changed cache after account sweep"
    );
    let done = Cursor {
        plan: expected.clone(),
        remaining: 0,
        directories,
        first_changed: None,
        prefixes: vec![prefix],
    };
    ensure!(done.finished(), "incomplete account sweep");
    fence()?;
    if prior != Some(&done) {
        journal(&done)?;
    }
    Ok(done)
}

#[cfg(test)]
mod tests;
