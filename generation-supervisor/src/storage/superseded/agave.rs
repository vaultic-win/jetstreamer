//! A failed singleton never produced an accepted Agave receipt. Reconstruct
//! only its scratch layout from its own order, not from the landed successor.
use super::*;
use crate::executor::Action;
use std::os::unix::fs::MetadataExt;
pub(crate) mod automatic;
mod reviewed;

const ACCOUNTS: &str = "scratch/accounts-run";
const RUN: &str = "scratch/accounts-run/run";
const INDEX: &str = "scratch/accounts-index";
const HASHES: &str = "epoch-hashes.txt";
const INTERRUPTED_AT: i64 = 1_798_442_982;

// node_job sets TMPDIR to the private cache. A killed replay can leave
// one empty top-level tempfile directory. It is never an account target.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Temporary {
    Forbidden,
    Interrupted,
    Future,
}

impl Temporary {
    fn policy(order: &Order) -> Result<Self> {
        if order.id.to_string() == interruption::OPERATION {
            ensure!(
                order.digest()? == interruption::ORDER,
                "different A6 cache owner"
            );
            return Ok(Self::Interrupted);
        }
        if order.issued > INTERRUPTED_AT
            && order.system_scope.is_some()
            && order.trace_sender.is_none()
            && order.plan.private_tail.is_none()
            && order.plan.bootstrap_handoff.is_none()
        {
            return Ok(Self::Future);
        }
        Ok(Self::Forbidden)
    }

    fn check(self, item: &local::Entry, seen: bool) -> Result<()> {
        ensure!(
            !seen
                && item.directory
                && item.mode == 0o700
                && item.size == 0
                && item.hash.is_empty()
                && item.parts.is_empty()
                && match self {
                    Self::Forbidden => false,
                    Self::Interrupted => item.path == ".tmpvcDGYq",
                    Self::Future => item.path.strip_prefix(".tmp").is_some_and(
                        |s| s.len() == 6 && s.bytes().all(|b| b.is_ascii_alphanumeric())
                    ),
                },
            "unexpected temporary cache member"
        );
        Ok(())
    }
}

pub(super) struct Cache<'a> {
    order: &'a Order,
    end: i64,
    archive: String,
    slot: u64,
    hashes: String,
    scope: String,
    receipts: String,
}

fn decimal(s: &str) -> bool {
    !s.is_empty() && (s.len() == 1 || !s.starts_with('0')) && s.bytes().all(|b| b.is_ascii_digit())
}

fn appendvec(name: &str, last_slot: u64) -> bool {
    name.split_once('.').is_some_and(|(slot, id)| {
        decimal(slot)
            && slot.parse::<u64>().is_ok_and(|n| n <= last_slot)
            && decimal(id)
            && id.parse::<u64>().is_ok()
    })
}

impl<'a> Cache<'a> {
    pub(super) fn from_order(order: &'a Order, end: i64, output: &Identity) -> Result<Self> {
        let plan = &order.plan;
        ensure!(
            matches!(order.action, Action::Replay)
                && plan.storage.is_some()
                && order.attempt > 0
                && order.issued <= end,
            "not a managed Agave replay"
        );
        let (slot, hashes) = plan.agave_cache_inputs()?;
        let archive = plan.snapshot_path();
        let archive = archive
            .file_name()
            .and_then(|n| n.to_str())
            .context("missing Agave bootstrap name")?
            .to_owned();
        let (scope, receipts) = destination(order, output)?;
        Ok(Self {
            scope,
            receipts,
            order,
            end,
            archive,
            slot,
            hashes,
        })
    }

    // During alias reduction the metadata inventory has no content hashes.
    // Bind the node's small control files directly, closing them before the
    // census. On recovery check the same bytes in the *full* frozen manifest.
    fn control(&self, item: &local::Entry, dir: Option<&File>, expected: &[u8]) -> Result<()> {
        ensure!(
            item.size == expected.len() as u64,
            "wrong Agave control length"
        );
        if let Some(dir) = dir {
            let mut file = local::read_file(dir, &item.path)?;
            let mut bytes = vec![0; expected.len()];
            scans::read(&mut file, &mut bytes)?;
            let m = file.metadata()?;
            ensure!(
                &local::identity(&file)? == item.identity()
                    && (self.order.issued..=self.end).contains(&m.ctime())
                    && m.len() == item.size
                    && bytes == expected,
                "changed or foreign Agave control"
            );
        } else {
            ensure!(item.hash == sha(expected), "wrong Agave control hash");
        }
        Ok(())
    }

    pub(super) fn check(&self, m: &Manifest, dir: Option<&File>) -> Result<()> {
        let slot = self.slot.to_string();
        let extract = format!("scratch/.snapshot-extract-{}", self.archive);
        let snapshots = format!("{extract}/snapshots");
        let bank = format!("{snapshots}/{slot}");
        let links = format!("{bank}/accounts_hardlinks");
        let farm = format!("{ACCOUNTS}/snapshot/{slot}");
        let last = (self.order.plan.epoch + 1) * crate::planner::SLOTS - 1;
        let root = m.0.first().context("empty Agave inventory")?;
        ensure!(
            root.directory
                && root.path.is_empty()
                && root.mode == 0o700
                && root.uid == unsafe { libc::geteuid() }
                && root.gid == unsafe { libc::getegid() },
            "untrusted Agave root"
        );
        // Failures before private_epoch_scope may have no destination.
        // After creation, require the complete empty tree and its one lock.
        let scope = &self.scope;
        let mut dirs = BTreeSet::from([
            scope.clone(),
            format!("{scope}/evidence"),
            format!("{scope}/evidence/archive-batches"),
            format!("{scope}/{}", self.receipts),
            format!("{scope}/locks"),
            format!("{scope}/work"),
        ]);
        let mut lease = Some(format!(
            "{scope}/locks/epoch-{}.lock",
            self.order.plan.epoch
        ));
        let mut scoped = false;
        let mut hashes = false;
        let temporary = Temporary::policy(self.order)?;
        let mut seen_temp = false;
        for item in m.0.iter().skip(1) {
            let path = item.path.as_str();
            ensure!(
                item.uid == root.uid && item.gid == root.gid,
                "untrusted Agave cache owner"
            );
            if path.starts_with(".tmp") {
                // Applies to every descendant as well, so a nonempty
                // directory or another tempfile always fails closed.
                temporary.check(item, seen_temp)?;
                seen_temp = true;
                continue;
            }
            if path.starts_with("destination-") {
                scoped = true;
                if item.directory {
                    ensure!(
                        item.mode == 0o700 && dirs.remove(path),
                        "unexpected Agave destination directory"
                    );
                } else {
                    ensure!(
                        lease.as_deref() == Some(path) && item.mode == 0o600,
                        "unexpected Agave destination file"
                    );
                    self.control(item, dir, b"")?;
                    lease = None;
                }
                continue;
            }
            if item.directory {
                // Only these two directories can inherit the archive's
                // permissions. The node creates the other dirs privately.
                ensure!(
                    item.mode == 0o700
                        || (item.mode == 0o755 && (path == snapshots || path == bank)),
                    "untrusted Agave scratch directory mode"
                );
                ensure!(
                    matches!(
                        path,
                        "scratch" | ACCOUNTS | RUN | INDEX | "scratch/accounts-run/snapshot"
                    ) || path == farm
                        || path == extract
                        || path == snapshots
                        || path == bank
                        || path == links,
                    "unrecognized Agave scratch directory"
                );
                continue;
            }
            if path == HASHES {
                ensure!(!hashes && item.mode == 0o400, "unsealed Agave checkpoints");
                self.control(item, dir, self.hashes.as_bytes())?;
                hashes = true;
                continue;
            }
            let (parent, leaf) = path.rsplit_once('/').context("unknown Agave cache file")?;
            // Inventory::inspect verifies the type and absolute target.
            // No pointer is permitted in a disposal manifest.
            if parent == links {
                ensure!(
                    dir.is_some() && leaf == "account_path_0" && item.mode == 0o777,
                    "unexpected Agave snapshot pointer"
                );
                continue;
            }
            ensure!(item.mode == 0o600, "untrusted Agave scratch file mode");
            let known = match parent {
                ACCOUNTS => appendvec(leaf, self.slot),
                RUN => appendvec(leaf, last),
                INDEX => {
                    leaf == "accounts_index_restart"
                        || (decimal(leaf) && leaf.parse::<u128>().is_ok())
                }
                p if p == farm => appendvec(leaf, self.slot),
                p if p == extract => match leaf {
                    ".stage_unpacked" | ".stage_meta_fixed" => {
                        self.control(item, dir, b"ok\n")?;
                        true
                    }
                    "version" => true,
                    _ => false,
                },
                p if p == snapshots => matches!(leaf, "version" | "status_cache"),
                p if p == bank => leaf == slot || matches!(leaf, "version" | "status_cache"),
                _ => false,
            };
            ensure!(known, "unrecognized Agave scratch member");
        }
        ensure!(
            !scoped || (dirs.is_empty() && lease.is_none()),
            "incomplete Agave destination"
        );
        ensure!(
            temporary != Temporary::Interrupted || seen_temp,
            "missing interrupted replay temporary directory"
        );
        // An empty cache is possible if the child never started.
        ensure!(hashes || m.0.len() == 1, "missing Agave checkpoints");
        Ok(())
    }

    // The normalizer deliberately skips its callback on a link-free tree,
    // including after a crash following the last alias. Inspect the controls
    // and membership in that case too, before reading any account file.
    pub(super) fn freeze(&self, store: &Store<'_>, a: &Artifact) -> Result<Manifest> {
        let (parent, name) = store.location(a)?;
        local::portable_snapshot(&parent, &name, |m| {
            ensure!(
                m.0.first().map(local::Entry::identity) == a.dir.as_ref(),
                "failed Agave cache root changed"
            );
            self.check(m, Some(&local::open_dir(&parent, &name)?))?;
            store.fence()?;
            let path = store.disk_path(a);
            #[cfg(test)]
            if let Some(probe) = store.probe {
                return probe(&path);
            }
            local::check_processes(&path, m)
        })
    }

    pub(super) fn normalize(
        &self,
        store: &Store<'_>,
        a: &mut Artifact,
        permit: &Permit<'_>,
        supersession: &str,
        drain: &str,
    ) -> Result<()> {
        let proof = json!({"operation":self.order.id, "drain":drain, "superseded":supersession,
            "replacement":permit.id, "landing":permit.proof, "boundaries":permit.links});
        let removed = self.reduce(
            store,
            a,
            &proof.to_string(),
            || permit.confirm(true),
            || permit.fence(),
        )?;
        store.save(
            a,
            Writing,
            "superseded Agave cache aliases checked",
            &json!({"operation":self.order.id, "drain":drain, "redundant_names":removed})
                .to_string(),
        )
    }

    fn reduce(
        &self,
        store: &Store<'_>,
        a: &mut Artifact,
        proof: &str,
        confirm: impl Fn() -> Result<()>,
        fence: impl Fn() -> Result<()>,
    ) -> Result<u64> {
        let path = store.disk_path(a);
        ensure!(
            a.kind == Kind::Cache
                && a.phase == Writing
                && a.epoch == self.order.plan.epoch
                && a.creator == format!("e{}-a{}", a.epoch, self.order.attempt)
                && path == self.order.plan.cache_path()
                && a.epoch_dir.is_some()
                && a.consumers.len() == 1
                && a.consumers.contains(&a.creator)
                && a.released.is_empty()
                && a.proofs.is_empty()
                && a.manifest.0.is_empty()
                && a.lane.is_none()
                && a.checkout.is_none()
                && a.set.is_none(),
            "shared or changed failed Agave cache"
        );
        store.verify_dir(a)?;
        fence()?;
        store.save(a, Writing, "superseded Agave cache alias review", proof)?;
        let (parent, name) = store.location(a)?;
        let version = std::cell::RefCell::new(store.db.prepare(
            "SELECT EXISTS(SELECT 1 FROM storage_artifacts WHERE node=? AND id=? AND version=?)",
        )?);
        let check = || -> Result<()> {
            store.fence()?;
            fence()?;
            ensure!(
                !state::get::<bool>(store.db, "drain")?.unwrap_or(false)
                    && version
                        .borrow_mut()
                        .query_row::<bool, _, _>(params![store.node, name, a.version], |row| row
                            .get(0))?,
                "failed Agave cache retirement revoked"
            );
            store.verify_dir(a)
        };
        let removed = local::agave::normalize(
            &parent,
            &name,
            &self.archive,
            self.slot,
            |m| {
                check()?;
                ensure!(
                    m.0.first().map(local::Entry::identity) == a.dir.as_ref(),
                    "failed Agave cache replaced"
                );
                self.check(m, Some(&local::open_dir(&parent, &name)?))?;
                confirm()?;
                check()?;
                #[cfg(test)]
                if let Some(probe) = store.probe {
                    return probe(&path);
                }
                local::check_agave_processes(&path, m, &self.archive, self.slot)
            },
            check,
        )?;
        check()?;
        Ok(removed)
    }
}

#[cfg(test)]
mod tests;
