//! Automatic custody applies only to complete known data directories. A
//! qualification root is a search boundary, never a disposition unit.
use super::*;
use crate::r2::{self, InventoryEntry, InventoryState};
use std::{
    fs,
    io::Read,
    os::{fd::AsRawFd, unix::fs::MetadataExt},
};

const BASE: &str = "/home/ubuntu/.jetstreamer-private";
#[cfg(test)]
mod tests;
const SCHEMA: &str = "generation-supervisor-discovered-lane-v1";

mod migration;
pub use migration::migrate_lanes;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Custody {
    node: String,
    campaign: Uuid,
    cut: String,
    destination: Destination,
    source: BTreeMap<String, String>,
    migration: String,
}

fn one(c: &Connection, epoch: u64, kind: &str) -> Result<(String, String)> {
    let mut q = c.prepare("SELECT sha,data FROM evidence WHERE epoch=? AND kind=?")?;
    let mut rows = q.query(params![epoch, kind])?;
    let row = rows.next()?.context("missing import evidence")?;
    let (digest, bytes): (String, String) = (row.get(0)?, row.get(1)?);
    ensure!(
        rows.next()?.is_none() && state::sha(&bytes) == digest,
        "ambiguous or changed import evidence"
    );
    Ok((digest, bytes))
}

// Do not synthesize a drain for a prior owner. Automatic registration is
// for unclaimed imports only. Explicit owner handoffs stay on the old path.
fn evidence(
    c: &Connection,
    e: &state::Epoch,
    cut: &str,
) -> Result<(BTreeMap<String, String>, InventoryEntry)> {
    let epoch = e.epoch;
    ensure!(
        idle(e) && e.landed.is_none() && e.private_tail.is_none(),
        "not an idle imported epoch"
    );
    unclaimed(c, epoch)?;
    ensure!(
        state::get::<String>(c, "import")?.as_deref() == Some(cut)
            && one(c, 0, "legacy_cut")?.0 == cut,
        "changed imported cut"
    );
    let staged: bool = c.query_row(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind IN
         ('external_pending_review','post_cut','diagnostics','pipelines','fresh_replay_handoff'))
         OR EXISTS(SELECT 1 FROM settings WHERE k IN ('retired_legacy_owner:'||?1,'legacy_drain:'||?1))",
        [epoch], |r|r.get(0))?;
    ensure!(!staged, "prior owner, pipeline or staged evidence");
    let (pred, raw) = one(c, epoch, "predecessor")?;
    let p: Value = serde_json::from_str(&raw)?;
    let (inv, raw) = one(c, epoch, "inventory")?;
    let entry: InventoryEntry = serde_json::from_str(&raw)?;
    entry.validate()?;
    ensure!(
        entry.epoch == epoch
            && p["epoch"] == epoch
            && p["gate_evidence"].is_array()
            && p["owner"].is_null()
            && p["producer"].is_null()
            && p["active_delivery_claim"].is_null()
            && p["staged_users"]
                .as_array()
                .map_or_else(|| p["staged_users"].is_null(), Vec::is_empty)
            && matches!(
                (
                    entry.state,
                    p["state"].as_str(),
                    e.phase,
                    e.inventory.as_str()
                ),
                (
                    InventoryState::ReadyPair,
                    Some("remote-ready"),
                    state::Phase::ReadyPair,
                    "ready-pair"
                ) | (
                    InventoryState::Missing,
                    Some("not-yet-staged"),
                    state::Phase::Reconcile,
                    "missing"
                )
            ),
        "unqualified source or changed inventory state"
    );
    let mut source = BTreeMap::from([
        ("predecessor".to_owned(), pred),
        ("inventory".to_owned(), inv),
    ]);
    if c.query_row(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='measurement')",
        [epoch],
        |r| r.get::<_, bool>(0),
    )? {
        let (digest, raw) = one(c, epoch, "measurement")?;
        let m: Value = serde_json::from_str(&raw)?;
        ensure!(
            m["key"].as_str() == Some(epoch.to_string().as_str())
                && [
                    "active_delivery_claim",
                    "terminal_watcher",
                    "verifier_scope"
                ]
                .iter()
                .all(|k| m[*k].is_null()),
            "staged measurement owner"
        );
        source.insert("measurement".to_owned(), digest);
    }
    Ok((source, entry))
}

fn qualification(name: &str) -> Option<u64> {
    let rest = name.strip_prefix("qualification-")?;
    let (number, suffix) = rest.split_once('-').unwrap_or((rest, ""));
    let epoch = number.parse::<u64>().ok()?;
    (number == epoch.to_string()
        && (r2::FIRST..=r2::LAST).contains(&epoch)
        && (rest == number
            || (!suffix.is_empty()
                && suffix
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b == b'-'))))
    .then_some(epoch)
}

fn trusted_dir(dir: &File) -> Result<()> {
    let m = dir.metadata()?;
    ensure!(
        m.is_dir()
            && (m.uid() == 0 || m.uid() == unsafe { libc::geteuid() })
            && m.mode() & 0o7022 == 0,
        "untrusted qualification ancestor"
    );
    Ok(())
}

fn overlaps(a: &Path, b: &Path) -> bool {
    a.starts_with(b) || b.starts_with(a)
}

#[derive(Debug)]
struct Candidate {
    epoch: u64,
    kind: Kind,
    path: PathBuf,
    bytes: u64,
}

fn names(dir: &File) -> Result<impl Iterator<Item = Result<String>>> {
    Ok(
        fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))?.map(|e| {
            e?.file_name()
                .into_string()
                .map_err(|_| anyhow::anyhow!("invalid directory name"))
        }),
    )
}

fn discover(base: &Path, first: u64, last: u64, protected: &[PathBuf]) -> Result<Vec<Candidate>> {
    let root = local::private_root(base)?;
    let mut result = Vec::new();
    for name in names(&root)?.flatten() {
        let Some(epoch) = qualification(&name).filter(|e| (first..=last).contains(e)) else {
            continue;
        };
        let Ok(q) = local::open_dir(&root, &name) else {
            continue;
        };
        if trusted_dir(&q).is_err() {
            continue;
        }
        for work in ["", "work"] {
            let parent = if work.is_empty() {
                q.try_clone()?
            } else {
                let Ok(dir) = local::open_dir(&q, work) else {
                    continue;
                };
                if trusted_dir(&dir).is_err() {
                    continue;
                }
                dir
            };
            for leaf in [
                "output",
                "ledger",
                "snapshots",
                "snapshot",
                "compact-indexes",
            ] {
                let Ok(dir) = local::open_dir(&parent, leaf) else {
                    continue;
                };
                if trusted_dir(&dir).is_err() {
                    continue;
                }
                let path = base.join(&name).join(work).join(leaf);
                let mut consider = |kind, path: PathBuf, dir: &File| {
                    if protected.iter().any(|p| overlaps(p, &path)) {
                        return;
                    }
                    if let Ok(bytes) = shape_hint(dir, epoch, kind) {
                        result.push(Candidate {
                            epoch,
                            kind,
                            path,
                            bytes,
                        });
                    }
                };
                match leaf {
                    "output" => consider(Kind::Archive, path.clone(), &dir),
                    "ledger" => consider(Kind::Ledger, path.clone(), &dir),
                    "snapshots" | "snapshot" => consider(Kind::Snapshot, path.clone(), &dir),
                    _ => {}
                }
                let indexes = match leaf {
                    "output" | "ledger" => local::open_dir(&dir, "compact-indexes"),
                    "compact-indexes" => Ok(dir),
                    _ => continue,
                };
                if let Ok(indexes) = indexes
                    && let Ok(cache) = local::open_dir(&indexes, &epoch.to_string())
                {
                    let p = if leaf == "compact-indexes" {
                        path
                    } else {
                        path.join("compact-indexes")
                    };
                    consider(Kind::Cache, p.join(epoch.to_string()), &cache);
                }
            }
        }
    }
    result.sort_by_key(|item| (std::cmp::Reverse(item.bytes), item.path.clone()));
    Ok(result)
}

// This inexpensive scan does not open files in unknown trees. Recheck the
// entire manifest with openat2 and the physical owner census before hashing.
fn shape_hint(dir: &File, epoch: u64, kind: Kind) -> Result<u64> {
    let archive = r2::archive_key(epoch)?;
    let side = r2::checksum_key(epoch)?;
    let mut bytes = 0u64;
    let mut count = 0;
    let mut jet = false;
    let mut checksum = false;
    for name in names(dir)? {
        let name = name?;
        count += 1;
        ensure!(count <= 16, "too many direct entries");
        match kind {
            Kind::Archive if name == "compact-indexes" => {
                local::open_dir(dir, &name)?;
                continue;
            }
            Kind::Archive if name == archive => jet = true,
            Kind::Archive if name == side => checksum = true,
            Kind::Archive if name == "genesis.tar.bz2" => {}
            Kind::Ledger if name == format!("epoch-{epoch}.car") => {}
            Kind::Cache if index_name(epoch, &name).is_some() => {}
            Kind::Snapshot if name.starts_with("snapshot-") && name.ends_with(".tar.zst") => {}
            _ => bail!("unknown qualification member"),
        }
        let m = fs::symlink_metadata(format!("/proc/self/fd/{}/{}", dir.as_raw_fd(), name))?;
        ensure!(m.is_file() && m.nlink() == 1, "not a private file");
        bytes = bytes
            .checked_add(m.len())
            .context("input length overflow")?;
    }
    ensure!(
        bytes > 0
            && (kind != Kind::Archive || (jet && checksum))
            && (kind != Kind::Cache || count == 2),
        "empty or incomplete dataset"
    );
    Ok(bytes)
}

pub(in crate::storage) fn index_name(epoch: u64, name: &str) -> Option<(&str, &str)> {
    let body = name
        .strip_prefix(&format!("epoch-{epoch}-"))?
        .strip_suffix(".index")?;
    let (cid, kind) = body.split_once("-mainnet-")?;
    (cid.len() == 59
        && cid.starts_with("bafyrei")
        && matches!(kind, "slot-to-cid" | "cid-to-offset-and-size"))
    .then_some((cid, kind))
}

// Compact index envelope from the existing mainnet source checker. Bind
// the binary metadata to the exact advertised root CID and index name.
fn compact(mut f: File, epoch: u64, cid: &str, kind: &str, size: u64) -> Result<()> {
    let mut prefix = [0u8; 25];
    f.read_exact(&mut prefix)?;
    let width = u64::from_le_bytes(prefix[12..20].try_into()?);
    let end = 12 + u32::from_le_bytes(prefix[8..12].try_into()?) as usize;
    let buckets = u32::from_le_bytes(prefix[20..24].try_into()?);
    ensure!(
        &prefix[..8] == b"compiszd"
            && prefix[24] == 1
            && buckets > 0
            && end as u64 + u64::from(buckets) * 16 < size
            && matches!(
                (kind, end, width),
                ("slot-to-cid", 119, 36) | ("cid-to-offset-and-size", 130, 9)
            ),
        "bad compact index envelope"
    );
    let mut raw_cid = Vec::new();
    let (mut bits, mut n) = (0u32, 0);
    for c in cid.bytes().skip(1) {
        let d = match c {
            b'a'..=b'z' => c - b'a',
            b'2'..=b'7' => c - b'2' + 26,
            _ => bail!("bad compact CID"),
        };
        bits = bits << 5 | u32::from(d);
        n += 5;
        if n >= 8 {
            n -= 8;
            raw_cid.push((bits >> n) as u8);
            bits &= (1 << n) - 1;
        }
    }
    ensure!(
        n == 2 && bits == 0 && raw_cid.len() == 36 && raw_cid[..4] == [1, 0x71, 0x12, 0x20],
        "bad compact CID encoding"
    );
    let mut fields = BTreeMap::new();
    let mut meta = vec![0u8; end - 25];
    f.read_exact(&mut meta)?;
    let mut rest = &meta[1..];
    fn field<'a>(bytes: &mut &'a [u8]) -> Result<&'a [u8]> {
        let (&n, tail) = bytes.split_first().context("short field length")?;
        let (value, next) = tail.split_at_checked(n as usize).context("short field")?;
        *bytes = next;
        Ok(value)
    }
    for _ in 0..meta[0] {
        ensure!(
            fields
                .insert(field(&mut rest)?, field(&mut rest)?)
                .is_none(),
            "duplicate compact metadata"
        );
    }
    ensure!(
        fields.len() == 4
            && rest.is_empty()
            && fields.get(b"network".as_slice()).copied() == Some(b"mainnet".as_slice())
            && fields.get(b"kind".as_slice()).copied() == Some(kind.as_bytes())
            && fields.get(b"epoch".as_slice()).copied() == Some(epoch.to_le_bytes().as_slice())
            && fields.get(b"rootCid".as_slice()).copied() == Some(raw_cid.as_slice()),
        "compact metadata mismatch"
    );
    Ok(())
}

fn archive(m: &Manifest, inv: &InventoryEntry, frozen: bool) -> Result<()> {
    let epoch = inv.epoch;
    let jet = r2::archive_key(epoch)?;
    let side = r2::checksum_key(epoch)?;
    let digest = inv.sidecar_sha256.as_ref().context("not a ready archive")?;
    let expected = r2::checksum_bytes(epoch, digest)?;
    let mut seen = (false, false);
    let mut indexes = BTreeMap::new();
    ensure!(
        inv.state == InventoryState::ReadyPair && epoch > 0,
        "canonical archive unavailable"
    );
    for e in &m.0 {
        ensure!(e.gid == unsafe { libc::getegid() }, "group differs");
        let name = e.path.as_str();
        if e.directory {
            ensure!(
                e.mode == 0o700
                    && (matches!(name, "" | "compact-indexes")
                        || name == format!("compact-indexes/{epoch}")
                        || name == format!("compact-indexes/{}", epoch - 1)),
                "unexpected archive directory"
            );
        } else if name == jet || name == side {
            ensure!(
                matches!(e.mode, 0o400 | 0o440 | 0o600),
                "unrestorable archive mode"
            );
            if name == jet {
                ensure!(
                    Some(e.size) == inv.archive_length && (!frozen || e.hash == *digest),
                    "archive differs from imported pair"
                );
                seen.0 = true;
            } else {
                ensure!(
                    e.size == expected.len() as u64 && (!frozen || e.hash == sha(&expected)),
                    "sidecar differs from imported pair"
                );
                seen.1 = true;
            }
        } else {
            ensure!(matches!(e.mode, 0o400 | 0o600), "unexpected filler mode");
            if name == "genesis.tar.bz2" {
                ensure!(e.size == 0, "unexpected genesis bytes");
                continue;
            }
            let (p, leaf) = name.rsplit_once('/').context("unexpected archive member")?;
            let n = if p == format!("compact-indexes/{epoch}") {
                epoch
            } else {
                ensure!(
                    p == format!("compact-indexes/{}", epoch - 1) && e.size == 0,
                    "unexpected nonlocal index"
                );
                epoch - 1
            };
            let (cid, _) = index_name(n, leaf).context("unrecognized index name")?;
            ensure!(
                *indexes.entry(n).or_insert(cid) == cid,
                "conflicting compact CIDs"
            );
        }
    }
    ensure!(seen == (true, true), "incomplete canonical pair");
    Ok(())
}

fn allowed(m: &Manifest, inv: &InventoryEntry, kind: Kind, frozen: bool) -> Result<()> {
    if kind == Kind::Archive {
        return archive(m, inv, frozen);
    }
    portable(inv.epoch, kind, m)?;
    let start = inv.epoch * 432_000;
    for e in m.0.iter().skip(1) {
        match kind {
            Kind::Cache => ensure!(
                index_name(inv.epoch, &e.path).is_some(),
                "not a compact pair"
            ),
            Kind::Snapshot => {
                let (slot, _) = e
                    .path
                    .strip_prefix("snapshot-")
                    .and_then(|v| v.split_once('-'))
                    .context("bad snapshot name")?;
                let slot = slot.parse::<u64>()?;
                ensure!(
                    (start - 432_000..start + 432_000).contains(&slot),
                    "unrelated snapshot slot"
                );
            }
            Kind::Ledger => {}
            _ => bail!("not an automatic input"),
        }
    }
    Ok(())
}

// Only after the entire set passes the name, ownership and census checks.
fn check_signatures(dir: &File, m: &Manifest, epoch: u64, inv: &InventoryEntry) -> Result<()> {
    for e in m.0.iter().filter(|e| !e.directory && e.size > 0) {
        let name = e.path.rsplit('/').next().context("empty member")?;
        let mut file = local::read_file(dir, &e.path)?;
        ensure!(
            local::identity(&file)? == *e.identity(),
            "file replaced before inspection"
        );
        if let Some((cid, kind)) = index_name(epoch, name) {
            compact(file, epoch, cid, kind, e.size)?;
        } else if name == r2::checksum_key(epoch)? {
            let mut bytes = vec![0; e.size as usize];
            file.read_exact(&mut bytes)?;
            ensure!(
                bytes
                    == r2::checksum_bytes(
                        epoch,
                        inv.sidecar_sha256.as_ref().context("missing checksum")?
                    )?,
                "canonical sidecar mismatch"
            );
        } else if name.ends_with(".zst") {
            let mut magic = [0u8; 4];
            file.read_exact(&mut magic)?;
            ensure!(magic == [0x28, 0xb5, 0x2f, 0xfd], "invalid zstd snapshot");
        } else if name.ends_with(".car") {
            // Single-root CARv1 canonical CBOR header.
            let mut header = [0u8; 59];
            file.read_exact(&mut header)?;
            ensure!(
                &header[..14] == b"\x3a\xa2\x65roots\x81\xd8\x2a\x58\x25\x00"
                    && &header[50..] == b"\x67version\x01",
                "unknown ledger format"
            );
        } else {
            ensure!(name == r2::archive_key(epoch)?, "unknown input");
        }
    }
    Ok(())
}

fn stable_id(bytes: &[u8]) -> Uuid {
    let mut id = [0; 16];
    id.copy_from_slice(&Sha256::digest(bytes)[..16]);
    // Custom UUIDv8, derived from the full, domain-separated binding.
    id[6] = (id[6] & 0x0f) | 0x80;
    id[8] = (id[8] & 0x3f) | 0x80;
    Uuid::from_bytes(id)
}

impl Registration {
    fn receipt(&self) -> Result<Vec<u8>> {
        let input = &self.input;
        serde_json::to_vec(&json!({
            "schema":SCHEMA,"source":self.automatic.as_ref().context("not automatic")?,
            "parent":self.parent,"directory":input.directory,"epoch":input.epoch,
            "kind":input.kind,"manifest_sha256":input.manifest_sha256,
            "restore":"all-members-by-content-to-original-private-parent",
            "retirement":"controller-only-after-authenticated-encrypted-readback"
        }))
        .map_err(Into::into)
    }
}

impl Artifact {
    pub(in crate::storage) fn is_automatic_lane(&self) -> bool {
        self.lane.as_ref().is_some_and(|r| r.automatic.is_some())
    }
    pub(in crate::storage) fn auto_archive(&self) -> bool {
        self.kind == Kind::Archive
            && (self.is_automatic_lane()
                || (self.lane.is_none()
                    && self.epoch_dir.is_some()
                    && self.proofs.contains_key(&Gate::Yielded)
                    && self.proofs.get(&Gate::Yielded) == self.proofs.get(&Gate::RestartQualified)))
    }
}

impl Store<'_> {
    pub(super) fn automatic_fence(&self, a: &Artifact) -> Result<()> {
        let reg = a.lane.as_ref().context("missing lane")?;
        let prior = reg
            .automatic
            .as_ref()
            .context("missing automatic registration")?;
        let input = &reg.input;
        let raw: String =
            self.db
                .query_row("SELECT data FROM epochs WHERE epoch=?", [a.epoch], |r| {
                    r.get(0)
                })?;
        let e: state::Epoch = serde_json::from_str(&raw)?;
        let (source, inv) = evidence(self.db, &e, &prior.cut)?;
        migration::check_record(self.db, &self.root, reg, prior)?;
        let receipt = reg.receipt()?;
        ensure!(
            e.epoch == a.epoch
                && input.epoch == a.epoch
                && input.kind == a.kind
                && prior.node == self.node
                && prior.source == source
                && stable_id(&receipt) == a.id
                && reg.restart == sha(&receipt)
                && reg.restart == input.handoff.sha256
                && input.handoff.read()? == receipt,
            "automatic custody changed"
        );
        allowed(&a.manifest, &inv, a.kind, true)?;
        if !matches!(a.phase, Restored | DeletePending | Deleting | Cleared) {
            ensure!(
                a.manifest.digest()? == input.manifest_sha256
                    && a.proofs.get(&Gate::RestartQualified) == Some(&reg.restart)
                    && [Gate::SafeForScratch, Gate::NoStagedUsers, Gate::Drained]
                        .iter()
                        .all(|g| a.proofs.get(g) == Some(&input.handoff.sha256)),
                "registration proof mismatch"
            );
        }
        self.location(a)?;
        Ok(())
    }

    pub(super) fn reopen_automatic(
        &self,
        db: &State,
        release: &Offload,
        a: &Artifact,
    ) -> Result<()> {
        let r = a.lane.as_ref().context("missing registration")?;
        let auth = r.automatic.as_ref().context("missing automatic proof")?;
        ensure!(
            release.automatic()
                && release.campaign == auth.campaign
                && auth.node == release.node
                && auth.cut == release.cut
                && auth.destination == release.destination
                && r.input.handoff.path == db.dir.join(format!("offload-auto-{}.json", a.id))
                && r.input.directory.parent()
                    == Some(self.root.join(format!("epoch-{}", a.epoch)).as_path()),
            "different automatic release or parent"
        );
        self.automatic_fence(a)?;
        if matches!(a.phase, Retained | Cleared) {
            self.check_tree(a)?
        }
        Ok(())
    }

    fn inspect_candidate(
        &self,
        parent: &File,
        path: &Path,
        name: &str,
        inv: &InventoryEntry,
        moved: &migration::Record,
    ) -> Result<Manifest> {
        let kind = moved.kind;
        let manifest = local::portable_snapshot(parent, name, |m| {
            moved.verify_after(m)?;
            allowed(m, inv, kind, false)?;
            #[cfg(test)]
            if let Some(probe) = self.probe {
                probe(path)?
            } else {
                local::check_lane_processes(path, m, false)?
            }
            #[cfg(not(test))]
            local::check_lane_processes(path, m, false)?;
            let dir = local::open_dir(parent, name)?;
            ensure!(
                *m.0[0].identity() == local::identity(&dir)?,
                "candidate changed"
            );
            check_signatures(&dir, m, inv.epoch, inv)
        })?;
        allowed(&manifest, inv, kind, true)?;
        Ok(manifest)
    }

    fn register_import(
        &self,
        db: &State,
        release: &Offload,
        moved: &migration::Record,
    ) -> Result<Uuid> {
        let epoch = moved.epoch;
        let kind = moved.kind;
        let e = db.epoch(epoch)?;
        let (source, inv) = evidence(self.db, &e, &release.cut)?;
        ensure!(
            moved.bound_to(release, &source)
                && policy::intent(db, &e, now())? == policy::Intent::Offload,
            "import changed or reserved"
        );
        let path = moved.destination(&db.config.root)?;
        let parent = local::private_root(path.parent().context("missing epoch directory")?)?;
        ensure!(
            local::identity(&parent)? == moved.target_parent,
            "different import root"
        );
        let manifest = self.inspect_candidate(&parent, &path, &moved.name()?, &inv, moved)?;
        let custody = Custody {
            node: release.node.clone(),
            campaign: release.campaign,
            cut: release.cut.clone(),
            destination: release.destination.clone(),
            source,
            migration: state::sha(serde_json::to_vec(moved)?),
        };
        let mut registration = Registration {
            input: Input {
                epoch,
                kind,
                directory: path,
                manifest_sha256: manifest.digest()?,
                handoff: Bound {
                    path: PathBuf::new(),
                    sha256: String::new(),
                },
            },
            parent: local::identity(&parent)?,
            automatic: Some(custody),
            restart: String::new(),
        };
        let receipt = registration.receipt()?;
        let id = stable_id(&receipt);
        ensure!(
            !release.lanes.contains_key(&id),
            "conflicting explicit lane"
        );
        registration.restart = sha(&receipt);
        registration.input.handoff = Bound {
            path: db.dir.join(format!("offload-auto-{id}.json")),
            sha256: registration.restart.clone(),
        };
        // A crash after no-replace publication and before save is idempotent:
        // reinspection of the same physical set produces the exact same bytes.
        self.fence()?;
        release.validate(db)?;
        ensure!(!paused(self.db)?, "storage paused");
        state::publish(&registration.input.handoff.path, &receipt)?;
        self.register_lane(release, id, registration, manifest)?;
        Ok(id)
    }

    pub(super) fn automatic_lanes(
        &self,
        db: &State,
        release: &Offload,
        eligible: &mut BTreeMap<Uuid, Option<i64>>,
        blocked: &mut BTreeMap<Uuid, Value>,
        defer_discovery: bool,
    ) -> Result<()> {
        self.fence()?;
        ensure!(release.automatic(), "automatic discovery not released");
        let mut protected = release
            .lanes
            .values()
            .map(|l| l.input.directory.clone())
            .collect::<Vec<_>>();
        let mut pending = false;
        let mut outbound = BTreeSet::new();
        // Journal first, including remote-only and partially removed trees.
        // Never rediscover a returned directory under its new inode.
        let mut q = self
            .db
            .prepare("SELECT data FROM storage_artifacts WHERE node=?")?;
        for row in q.query_map([&self.node], |r| r.get::<_, String>(0))? {
            let a: Artifact = serde_json::from_str(&row?)?;
            match a.phase {
                Reserved | Uploading | Verifying
                    if a.set
                        .as_ref()
                        .context("missing outbound set")?
                        .controller()?
                        .is_some() =>
                {
                    outbound.insert(a.epoch);
                }
                Retained | RemoteOnly | Cleared | Removed | Allocated | Writing => {}
                _ => pending = true,
            }
            let Some(r) = a.lane.as_ref() else { continue };
            protected.push(r.input.directory.clone());
            if r.automatic.is_none()
                || release.lanes.contains_key(&a.id)
                || (a.phase == Cleared && a.consumers.is_empty())
            {
                continue;
            }
            match self.reopen_automatic(db, release, &a) {
                Ok(()) => {
                    eligible.insert(a.id, None);
                }
                Err(err) => {
                    blocked.insert(a.id, json!({"epoch":a.epoch,"reason":err.to_string()}));
                }
            }
        }
        drop(q);
        if defer_discovery
            || pending
            || outbound.len() >= archive::BATCH
            || paused(self.db)?
            || eligible.values().any(Option::is_some)
        {
            return Ok(());
        }
        // A first fingerprint can read hundreds of GB while holding the
        // storage lock. Let a new wave finish its short startup actions first.
        // This fence never delays in-flight transfers or actual pressure relief.
        let t = now();
        if state::get::<bool>(self.db, "pressure")? != Some(true)
            && db.epochs()?.iter().any(|e| {
                !e.imported
                    && !e.held
                    && (0..300).contains(&(t - e.since))
                    && ((e.operation.is_some()
                        && matches!(e.phase, state::Phase::Preflight | state::Phase::Acquire))
                        || (e.operation.is_none()
                            && e.phase == state::Phase::Warmup
                            && e.restart_after <= t))
            })
        {
            return Ok(());
        }
        // Discover at most one fresh epoch each pass. An automatic outbound
        // transfer may share its next batch with another epoch, but never
        // hold a pending return, cleanup or manual intent behind a new hash.
        // No filesystem search outside epoch-N after the one-time migration.
        for item in migration::records(self.db)? {
            let path = item.destination(&self.root)?;
            if !item.complete
                || outbound.contains(&item.epoch)
                || protected.iter().any(|p| overlaps(p, &path))
            {
                continue;
            }
            let id = stable_id(&serde_json::to_vec(&item)?);
            match self.register_import(db, release, &item) {
                Ok(registered) => {
                    eligible.insert(registered, None);
                    break;
                }
                Err(err) => {
                    blocked.insert(
                        id,
                        json!({"epoch":item.epoch,"directory":path,"reason":err.to_string()}),
                    );
                }
            }
        }
        Ok(())
    }
}
