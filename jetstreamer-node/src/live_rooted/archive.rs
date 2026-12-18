//! Crash boundary for the append-only stream. Only fully written, fsynced
//! buckets enter the checkpoint. A restart replays the Bank independently
//! and validates the saved byte prefix and its terminal Bank before append.
//! The encoder resets at bucket boundaries, so no partial codec state or
//! AccountsDb is ever trusted across processes.
use super::*;
use jetstreamer_horizon::archive::{
    ArchiveProvenance, ArchiveReader, ArchiveStats, BucketHeader, BucketIndexEntry, Footer,
    MAX_BUCKET_STORED_BYTES, parse_file_header,
};
use jetstreamer_node::archive_checksum::{archive_checksum_path, measure_open_archive};
use lencode::{Decode, Encode};
use std::{
    ffi::CString,
    fs::OpenOptions,
    os::unix::{
        ffi::OsStrExt,
        fs::{FileExt, OpenOptionsExt},
    },
};
use xxhash_rust::xxh64::xxh64;

#[derive(Debug, Clone, Default, Deserialize, Serialize, PartialEq, Eq)]
struct Totals {
    blocks: u64,
    transactions: u64,
    account_updates: u64,
}

impl Totals {
    fn plus(&self, stats: ArchiveStats) -> Self {
        Self {
            blocks: self.blocks + stats.blocks,
            transactions: self.transactions + stats.transactions,
            account_updates: self.account_updates
                + stats.account_updates
                + stats.orphan_account_updates,
        }
    }
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Checkpoint {
    epoch: u64,
    plan_sha256: String,
    node_revision: String,
    dev: u64,
    ino: u64,
    parent: Anchor,
    first: Option<Anchor>,
    pub terminal: Anchor,
    pub next_slot: Slot,
    len: u64,
    sha256: String,
    totals: Totals,
    metadata_sha256: String,
}

impl Checkpoint {
    // Checksum the resume cursor (including the next account ordinal)
    // together with the inode, chain anchors and byte-prefix digest.
    fn save(&mut self, plan: &Plan) -> Result<()> {
        self.metadata_sha256.clear();
        self.metadata_sha256 = format!("{:x}", Sha256::digest(serde_json::to_vec(&*self)?));
        json(&plan.checkpoint(), self, true)
    }

    fn load(plan: &Plan) -> Result<Self> {
        let mut point: Self = serde_json::from_slice(&bytes(&plan.checkpoint())?)?;
        let expected = std::mem::take(&mut point.metadata_sha256);
        ensure!(
            expected == format!("{:x}", Sha256::digest(serde_json::to_vec(&point)?)),
            "live checkpoint checksum mismatch"
        );
        point.metadata_sha256 = expected;
        Ok(point)
    }
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Receipt {
    schema: String,
    epoch: u64,
    plan_sha256: String,
    node_revision: String,
    archive_path: PathBuf,
    archive_sha256: String,
    provenance_sha256: String,
    archive_length: u64,
    archive_dev: u64,
    archive_ino: u64,
    archive_mtime: (i64, i64),
    first_slot: Slot,
    last_slot: Slot,
    parent_slot: Slot,
    parent_blockhash: String,
    first_block_slot: Slot,
    first_blockhash: String,
    pub terminal_slot: Slot,
    terminal_blockhash: String,
    terminal_bank_hash: String,
    terminal_snapshot_hash: String,
    terminal_height: u64,
    successor_slot: Option<Slot>,
    finalized_slot: Slot,
    blocks: u64,
    transactions: u64,
    account_updates: u64,
}

/// A separate supervisor can retire a verified, corroborated archive. This
/// producer has no delete or upload path and cannot issue that authority.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Retirement {
    schema: String,
    epoch: u64,
    plan_sha256: String,
    receipt_sha256: String,
    archive_sha256: String,
    verification_sha256: String,
    landing_sha256: String,
    corroboration_sha256: String,
}

fn sha(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        && s.bytes().any(|b| b != b'0')
}

fn immutable(path: &Path) -> Result<Vec<u8>> {
    let file = open_regular_nofollow(path)?;
    identity(&file)?;
    let m = file.metadata()?;
    ensure!(
        m.mode() & 0o222 == 0 && m.len() <= MAX_JSON,
        "expected immutable live metadata"
    );
    let mut data = Vec::new();
    file.take(MAX_JSON + 1).read_to_end(&mut data)?;
    ensure!(data.len() as u64 == m.len(), "changed live metadata");
    Ok(data)
}

fn present(path: &Path) -> Result<bool> {
    match path.symlink_metadata() {
        Ok(_) => Ok(true),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(false),
        Err(e) => Err(e.into()),
    }
}

const REVISION: &str = env!("JETSTREAMER_BUILD_REVISION");

fn identity(file: &File) -> Result<(u64, u64)> {
    let m = file.metadata()?;
    ensure!(
        m.is_file() && m.nlink() == 1 && m.uid() == unsafe { libc::geteuid() },
        "expected private producer file"
    );
    Ok((m.dev(), m.ino()))
}

fn digest(x: &Sha256) -> String {
    format!("{:x}", x.clone().finalize())
}

fn rename_new(from: &Path, to: &Path) -> Result<()> {
    let from = CString::new(from.as_os_str().as_bytes())?;
    let to = CString::new(to.as_os_str().as_bytes())?;
    // Never replace a preexisting path, even if it appears after preflight.
    // SAFETY: both names are NUL-terminated and valid for the syscall.
    let rc = unsafe {
        libc::renameat2(
            libc::AT_FDCWD,
            from.as_ptr(),
            libc::AT_FDCWD,
            to.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    };
    if rc != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    Ok(())
}

impl Receipt {
    pub fn check_successor(
        &self,
        point: Option<&Checkpoint>,
        parent: Anchor,
        next: Slot,
    ) -> Result<()> {
        let boundary = point.map_or(parent, |p| p.parent);
        let first = point.and_then(|p| p.first).map_or(next, |a| a.slot);
        ensure!(
            self.terminal_slot == boundary.slot
                && self.terminal_blockhash == boundary.blockhash.to_string()
                && self.terminal_bank_hash == boundary.bank_hash.to_string()
                && self.terminal_height == boundary.height
                && self.successor_slot.is_none_or(|slot| slot == first),
            "live epoch successor disagrees with previous receipt"
        );
        Ok(())
    }

    pub fn matches(&self, a: Anchor, state: Hash) -> bool {
        self.terminal_slot == a.slot
            && self.terminal_blockhash == a.blockhash.to_string()
            && self.terminal_bank_hash == a.bank_hash.to_string()
            && self.terminal_height == a.height
            && self.terminal_snapshot_hash == state.to_string()
    }

    fn check(&self, plan: &Plan, epoch: u64, digest: &str) -> Result<()> {
        let start = head(epoch)?;
        let last = start + SLOTS - 1;
        ensure!(
            self.schema == "jetstreamer-live-epoch-v1"
                && self.plan_sha256 == digest
                && self.node_revision == REVISION
                && self.epoch == epoch
                && self.first_slot == start
                && self.last_slot == last
                && self.parent_slot < start
                && (start..=self.terminal_slot).contains(&self.first_block_slot)
                && self.terminal_slot <= last
                && self.finalized_slot >= last
                && self.blocks > 0
                && self.blocks <= self.terminal_slot - self.first_block_slot + 1
                && self.blocks <= self.terminal_height
                && (self.blocks == 1) == (self.first_block_slot == self.terminal_slot)
                && (self.blocks > 1 || self.first_blockhash == self.terminal_blockhash)
                && self.archive_length > 0
                && self.archive_path == plan.closed(epoch)
                && sha(&self.archive_sha256)
                && sha(&self.provenance_sha256)
                && sha(&self.plan_sha256),
            "invalid producer receipt for epoch {epoch}"
        );
        match self.successor_slot {
            None => ensure!(self.terminal_slot == last, "unproven tail"),
            Some(s) => ensure!(
                self.terminal_slot < last && s > last && s <= self.finalized_slot,
                "unrooted tail edge"
            ),
        }
        for hash in [
            &self.parent_blockhash,
            &self.terminal_blockhash,
            &self.first_blockhash,
            &self.terminal_bank_hash,
            &self.terminal_snapshot_hash,
        ] {
            ensure!(
                hash.parse::<Hash>()? != Hash::default(),
                "missing live chain hash"
            );
        }
        Ok(())
    }

    fn sidecar(&self) -> String {
        format!("{}  epoch-{}.jet\n", self.archive_sha256, self.epoch)
    }

    fn same_file(&self, path: &Path) -> Result<File> {
        let f = open_regular_nofollow(path)?;
        let m = f.metadata()?;
        ensure!(
            identity(&f)? == (self.archive_dev, self.archive_ino)
                && m.len() == self.archive_length
                && (m.mtime(), m.mtime_nsec()) == self.archive_mtime,
            "live archive identity changed"
        );
        Ok(f)
    }

    pub fn validate(
        &self,
        plan: &Plan,
        epoch: u64,
        digest: &str,
        previous: Option<&Receipt>,
    ) -> Result<()> {
        self.check(plan, epoch, digest)?;
        if let Some(prev) = previous {
            ensure!(
                prev.terminal_slot == self.parent_slot
                    && prev.terminal_blockhash == self.parent_blockhash
                    && prev
                        .successor_slot
                        .is_none_or(|s| s == self.first_block_slot),
                "discontinuous saved live chain"
            );
        }
        let sidecar = archive_checksum_path(&self.archive_path)?;
        if !present(&self.archive_path)? {
            let retired: Retirement = serde_json::from_slice(&immutable(&plan.retired(epoch))?)?;
            ensure!(
                !present(&sidecar)?
                    && !present(&plan.partial(epoch))?
                    && retired.schema == "jetstreamer-live-retired-v1"
                    && retired.epoch == epoch
                    && retired.plan_sha256 == self.plan_sha256
                    && retired.archive_sha256 == self.archive_sha256
                    && retired.receipt_sha256
                        == format!("{:x}", Sha256::digest(immutable(&plan.receipt(epoch))?))
                    && sha(&retired.verification_sha256)
                    && sha(&retired.landing_sha256)
                    && sha(&retired.corroboration_sha256),
                "retired archive metadata mismatch"
            );
            return Ok(());
        }
        let file = self.same_file(&self.archive_path)?;
        ensure!(
            file.metadata()?.mode() & 0o222 == 0
                && immutable(&sidecar)? == self.sidecar().as_bytes(),
            "closed live pair changed"
        );
        Ok(())
    }

    fn commit(&self, plan: &Plan, recovering: bool) -> Result<()> {
        let staged = plan.partial(self.epoch);
        let closed = self.archive_path.try_exists()?;
        ensure!(closed != staged.try_exists()?, "ambiguous live close");
        let file = self.same_file(if closed { &self.archive_path } else { &staged })?;
        if recovering {
            let measured = measure_open_archive(&file)?;
            ensure!(
                jetstreamer_node::segment_manifest::sha256_hex_string(&measured.sha256)
                    == self.archive_sha256,
                "interrupted live close digest mismatch"
            );
        }
        file.set_permissions(fs::Permissions::from_mode(0o440))?;
        file.sync_all()?;
        if !closed {
            rename_new(&staged, &self.archive_path)?;
            File::open(&plan.output)?.sync_all()?;
        }
        let path = archive_checksum_path(&self.archive_path)?;
        let line = self.sidecar();
        if path.try_exists()? {
            ensure!(
                immutable(&path)? == line.as_bytes(),
                "conflicting live checksum"
            );
        } else {
            write(&path, line.as_bytes(), false)?;
        }
        json(&plan.receipt(self.epoch), self, false)?;
        plan.clear_progress()?;
        fs::remove_file(plan.pending(self.epoch))?;
        File::open(&plan.scratch)?.sync_all()?;
        Ok(())
    }
}

pub(super) fn resume_close(plan: &Plan, epoch: u64, digest: &str) -> Result<Option<Receipt>> {
    if plan.receipt(epoch).try_exists()? {
        let data = immutable(&plan.receipt(epoch))?;
        let receipt: Receipt = serde_json::from_slice(&data)?;
        if present(&plan.pending(epoch))? {
            ensure!(
                immutable(&plan.pending(epoch))? == data,
                "conflicting close receipts"
            );
            receipt.validate(plan, epoch, digest, None)?;
            plan.clear_progress()?;
            fs::remove_file(plan.pending(epoch))?;
            File::open(&plan.scratch)?.sync_all()?;
        }
        return Ok(Some(receipt));
    }
    if plan.pending(epoch).try_exists()? {
        let r: Receipt = serde_json::from_slice(&immutable(&plan.pending(epoch))?)?;
        r.check(plan, epoch, digest)?;
        r.commit(plan, true)?;
        return Ok(Some(r));
    }
    ensure!(
        !present(&plan.closed(epoch))?
            && !present(&archive_checksum_path(plan.closed(epoch))?)?
            && !present(&plan.retired(epoch))?,
        "unowned output for epoch {epoch}"
    );
    Ok(None)
}

pub(super) fn checkpoint(plan: &Plan, epoch: u64, digest: &str) -> Result<Option<Checkpoint>> {
    let partial = plan.partial(epoch);
    let point = if plan.checkpoint().try_exists()? {
        let c = Checkpoint::load(plan)?;
        ensure!(
            c.epoch <= epoch && c.plan_sha256 == digest && c.node_revision == REVISION,
            "unrelated checkpoint or earlier receipt missing"
        );
        (c.epoch == epoch).then_some(c)
    } else {
        None
    };
    let Some(point) = point else {
        if partial.try_exists()? {
            // No acknowledged prefix: preserve an interrupted header, never
            // truncate an unbound artifact or claim any slots from it.
            identity(&open_regular_nofollow(&partial)?)?;
            rename_new(
                &partial,
                &partial.with_extension(format!("interrupted-{}-{}", now()?, std::process::id())),
            )?;
            File::open(&plan.output)?.sync_all()?;
        }
        return Ok(None);
    };
    let start = head(epoch)?;
    ensure!(
        (start..start + SLOTS).contains(&point.next_slot)
            && point.next_slot.is_multiple_of(u64::from(WIDTH))
            && point.parent.slot < start
            && point.terminal.slot < point.next_slot
            && match point.first {
                None => point.totals == Totals::default() && point.parent == point.terminal,
                Some(first) =>
                    first.slot >= start
                        && first.slot <= point.terminal.slot
                        && (1..=point.terminal.slot - first.slot + 1).contains(&point.totals.blocks)
                        && point.parent.height.checked_add(point.totals.blocks)
                            == Some(point.terminal.height),
            },
        "invalid live checkpoint"
    );
    Ok(Some(point))
}

/// Accumulate the digest as bytes reach disk. Index entries use absolute
/// offsets, including any buckets retained from an earlier process.
struct Prefix {
    index: Vec<BucketIndexEntry>,
    provenance: ArchiveProvenance,
    digest: Sha256,
    len: u64,
    next: Slot,
}

impl Prefix {
    fn header(file: &File, epoch: u64) -> Result<Self> {
        let mut data = vec![0; file.metadata()?.len().min(MAX_JSON) as usize];
        file.read_exact_at(&mut data, 0)?;
        let (header, n) = parse_file_header(&data)?;
        ensure!(
            header.epoch == epoch
                && header.slot_start == head(epoch)?
                && header.slot_count == SLOTS
                && header.bucket_slots == WIDTH
                && header.format_version == 2,
            "different live header"
        );
        let provenance = header
            .meta
            .provenance()?
            .context("missing live provenance")?;
        provenance.validate_for_archive(header.slot_start, header.slot_count)?;
        let mut digest = Sha256::new();
        digest.update(&data[..n]);
        Ok(Self {
            index: Vec::new(),
            provenance,
            digest,
            len: n as u64,
            next: header.slot_start,
        })
    }

    fn extend(&mut self, file: &File, to: Slot) -> Result<()> {
        ensure!(
            to >= self.next && (to - self.next).is_multiple_of(u64::from(WIDTH)),
            "partial bucket extent"
        );
        let size = file.metadata()?.len();
        let mut raw = Vec::new();
        while self.next < to {
            let mut head = [0; 128];
            let n = size.saturating_sub(self.len).min(head.len() as u64) as usize;
            file.read_exact_at(&mut head[..n], self.len)?;
            let mut cur = lencode::io::Cursor::new(&head[..n]);
            let h = BucketHeader::decode_ext(&mut cur, None)?;
            ensure!(
                h.first_slot == self.next
                    && h.slot_count == u32::from(WIDTH)
                    && (1..=MAX_BUCKET_STORED_BYTES).contains(&h.stored_len)
                    && h.poh_start_hash != Hash::default(),
                "invalid live bucket at {}",
                self.next
            );
            let len = cur.position() as u64 + h.stored_len;
            ensure!(len <= size.saturating_sub(self.len), "short live bucket");
            raw.resize(len as usize, 0);
            file.read_exact_at(&mut raw, self.len)?;
            ensure!(
                xxh64(&raw[cur.position()..], 0) == h.xxh64,
                "live bucket checksum mismatch"
            );
            self.digest.update(&raw);
            self.index.push(BucketIndexEntry {
                first_slot: self.next,
                len,
                offset: self.len,
            });
            self.len += len;
            self.next += u64::from(WIDTH);
        }
        Ok(())
    }

    fn finish(mut self, file: &File, resumed: bool) -> Result<(u64, String)> {
        let mut index = Vec::new();
        (self.index.len() as u64).encode_ext(&mut index, None)?;
        for item in self.index {
            item.encode_ext(&mut index, None)?;
        }
        let footer = Footer {
            index_offset: self.len,
            index_len: index.len() as u64,
            bucket_count: SLOTS / u64::from(WIDTH),
            index_xxh64: xxh64(&index, 0),
        };
        index.extend_from_slice(&footer.to_bytes());
        let length = self.len + index.len() as u64;
        if resumed {
            // The new sparse writer counted only the suffix and a synthetic
            // header. Repair just its unpublished trailer, never a bucket.
            file.write_all_at(&index, self.len)?;
            file.set_len(length)?;
            file.sync_all()?;
        }
        let mut tail = vec![0; index.len()];
        file.read_exact_at(&mut tail, self.len)?;
        ensure!(
            index == tail && file.metadata()?.len() == length,
            "live trailer mismatch"
        );
        self.digest.update(&tail);
        Ok((length, digest(&self.digest)))
    }
}

pub(super) struct Active {
    file: File,
    path: PathBuf,
    prefix: Prefix,
    point: Checkpoint,
    base: Totals,
    totals: Totals,
    first: Option<Anchor>,
    resumed: bool,
}

impl Active {
    pub fn begin(
        plan: &Plan,
        digest: &str,
        epoch: u64,
        parent: Anchor,
        origin: (BootstrapStateKind, Slot, Hash),
        resume: Option<Checkpoint>,
    ) -> Result<Self> {
        let start = head(epoch)?;
        let path = plan.partial(epoch);
        ensure!(
            !plan.closed(epoch).try_exists()?
                && !plan.receipt(epoch).try_exists()?
                && !plan.pending(epoch).try_exists()?
                && !archive_checksum_path(plan.closed(epoch))?.try_exists()?,
            "unowned live output for {epoch}"
        );
        let selection = compatibility::select_runtime(start..start + SLOTS, false)
            .map_err(anyhow::Error::msg)?;
        ensure!(
            selection.backend == compatibility::RuntimeBackend::AgaveV3,
            "unqualified runtime"
        );
        let resumed = resume.is_some();
        let mut old = None;
        let append = if let Some(point) = &resume {
            let file = OpenOptions::new()
                .read(true)
                .write(true)
                .custom_flags(libc::O_NOFOLLOW)
                .open(&path)?;
            ensure!(
                identity(&file)? == (point.dev, point.ino) && parent == point.terminal,
                "live prefix identity mismatch"
            );
            let mut prefix = Prefix::header(&file, epoch)?;
            prefix.extend(&file, point.next_slot)?;
            ensure!(
                prefix.len == point.len && self::digest(&prefix.digest) == point.sha256,
                "changed live prefix or checkpoint"
            );
            // Any bytes after the durable watermark belong to an interrupted
            // bucket or close. Never touch a previously acknowledged byte.
            file.set_len(point.len)?;
            let mut tail = file.try_clone()?;
            std::io::Seek::seek(&mut tail, std::io::SeekFrom::End(0))?;
            old = Some((file, prefix));
            Some((tail, point.next_slot))
        } else {
            None
        };
        let provenance = if let Some((_, prefix)) = &old {
            // A restart may now use a newer verified snapshot. The stream
            // still began at its original bootstrap, recorded in its header.
            prefix.provenance.clone()
        } else {
            let value = build_archive_provenance(
                selection, None, origin.0, origin.1, origin.2, start, SLOTS,
            )
            .map_err(anyhow::Error::msg)?;
            let ArchiveProvenance::V1(mut base) = value else {
                bail!("unexpected live provenance")
            };
            base.generation_profile = format!(
                "jetstreamer-node/{}/rooted-blockstore-v1@{REVISION}",
                env!("CARGO_PKG_VERSION")
            );
            ArchiveProvenance::V1(base)
        };
        horizon::init_live(
            &path,
            epoch,
            start,
            SLOTS,
            presence(start),
            &provenance,
            (parent.slot, parent.blockhash),
            append,
        )
        .map_err(anyhow::Error::msg)?;
        let (file, prefix) = if let Some(old) = old {
            old
        } else {
            let file = open_regular_nofollow(&path)?;
            let prefix = Prefix::header(&file, epoch)?;
            file.sync_all()?;
            File::open(&plan.output)?.sync_all()?;
            (file, prefix)
        };
        let (dev, ino) = identity(&file)?;
        let mut point = resume.unwrap_or_else(|| Checkpoint {
            epoch,
            plan_sha256: digest.to_owned(),
            node_revision: REVISION.to_owned(),
            dev,
            ino,
            parent,
            terminal: parent,
            first: None,
            next_slot: start,
            len: prefix.len,
            sha256: self::digest(&prefix.digest),
            totals: Totals::default(),
            metadata_sha256: String::new(),
        });
        point.save(plan)?;
        Ok(Self {
            file,
            path,
            prefix,
            first: point.first,
            base: point.totals.clone(),
            totals: point.totals.clone(),
            point,
            resumed,
        })
    }

    pub fn skip(&self, from: Slot, until: Slot) {
        for slot in from.max(self.prefix.next)..until {
            horizon::note_chain_confirmed_skipped(slot);
        }
    }

    pub fn record(
        &mut self,
        plan: &Plan,
        parent: Anchor,
        child: Anchor,
        finalized: Slot,
        raw: std::ops::Range<u64>,
    ) -> Result<()> {
        let expected = raw
            .end
            .checked_sub(raw.start)
            .and_then(|n| self.totals.account_updates.checked_add(n))
            .context("live write counter overflow")?;
        let stats = horizon::recorder()
            .context("live recorder missing")?
            .emit_live_frozen(child.slot, raw, self.totals.account_updates)
            .map_err(anyhow::Error::msg)?;
        let totals = self.base.plus(stats);
        ensure!(
            totals.account_updates == expected,
            "live writer update count mismatch"
        );
        let next = child.slot - child.slot % u64::from(WIDTH);
        if next > self.prefix.next {
            self.file.sync_data()?;
            self.prefix.extend(&self.file, next)?;
            ensure!(
                self.prefix.len == self.file.metadata()?.len(),
                "live bucket watermark mismatch"
            );
            self.point.next_slot = next;
            self.point.len = self.prefix.len;
            self.point.sha256 = digest(&self.prefix.digest);
            self.point.terminal = parent;
            self.point.first = self.first;
            self.point.totals = self.totals.clone();
            self.point.save(plan)?;
        }
        self.first.get_or_insert(child);
        self.totals = totals;
        self.progress(plan, child.slot, finalized)
    }

    fn progress(&self, plan: &Plan, slot: Slot, finalized: Slot) -> Result<()> {
        json(
            &plan.scratch.join("live-progress.json"),
            &serde_json::json!({
                "schema": "jetstreamer-live-progress-v1", "epoch": self.point.epoch, "at": now()?,
                "plan_sha256": self.point.plan_sha256, "archive_path": self.path,
                "finalized_slot": finalized, "recorded_slot": slot, "flushed_slot": self.prefix.next - 1,
                "flushed_bytes": if self.prefix.index.is_empty() {0} else {self.prefix.len},
                "blocks": self.totals.blocks, "transactions": self.totals.transactions, "account_updates":self.totals.account_updates,
            }),
            true,
        )
    }

    pub fn finish(
        mut self,
        plan: &Plan,
        terminal: Anchor,
        state_hash: Hash,
        finalized: Slot,
        successor: Option<Slot>,
    ) -> Result<Receipt> {
        let epoch = self.point.epoch;
        let start = head(epoch)?;
        let end = start + SLOTS;
        ensure!(
            finalized >= end - 1
                && (terminal.slot == end - 1
                    || successor.is_some_and(|s| s >= end && s <= finalized)),
            "unproven live tail"
        );
        self.skip(terminal.slot + 1, end);
        let stats = horizon::finish()
            .map_err(anyhow::Error::msg)?
            .context("missing live writer")?;
        ensure!(
            self.base.plus(stats) == self.totals,
            "changed live counters"
        );
        self.prefix.extend(&self.file, end)?;
        let (length, sha256) = self.prefix.finish(&self.file, self.resumed)?;
        let mut reader =
            ArchiveReader::open(std::io::BufReader::new(open_regular_nofollow(&self.path)?))?;
        ensure!(
            reader.has_complete_slot_coverage()? && reader.provenance()?.is_some(),
            "incomplete live archive"
        );
        let provenance_sha256 = format!("{:x}", Sha256::digest(&reader.header().meta.reserved));
        let m = self.file.metadata()?;
        let first = self.first.context("empty live archive")?;
        let receipt = Receipt {
            schema: "jetstreamer-live-epoch-v1".into(),
            epoch,
            plan_sha256: self.point.plan_sha256,
            node_revision: REVISION.into(),
            archive_path: plan.closed(epoch),
            archive_sha256: sha256,
            provenance_sha256,
            archive_length: length,
            archive_dev: self.point.dev,
            archive_ino: self.point.ino,
            archive_mtime: (m.mtime(), m.mtime_nsec()),
            first_slot: start,
            last_slot: end - 1,
            parent_slot: self.point.parent.slot,
            parent_blockhash: self.point.parent.blockhash.to_string(),
            first_block_slot: first.slot,
            first_blockhash: first.blockhash.to_string(),
            terminal_slot: terminal.slot,
            terminal_blockhash: terminal.blockhash.to_string(),
            terminal_bank_hash: terminal.bank_hash.to_string(),
            terminal_snapshot_hash: state_hash.to_string(),
            terminal_height: terminal.height,
            successor_slot: successor,
            finalized_slot: finalized,
            blocks: stats.blocks + self.base.blocks,
            transactions: self.totals.transactions,
            account_updates: self.totals.account_updates,
        };
        receipt.check(plan, epoch, &receipt.plan_sha256)?;
        json(&plan.pending(epoch), &receipt, false)?;
        receipt.commit(plan, false)?;
        Ok(receipt)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use jetstreamer_horizon::archive::{EpochMeta, SlotVisitor};
    use solana_entry::entry::create_ticks;
    use solana_runtime::bank::KeyedRewardsAndNumPartitions;

    fn plan(home: &Path) -> Result<Plan> {
        let scratch = home.join("scratch");
        let output = home.join("output");
        for path in [&scratch, &output] {
            fs::DirBuilder::new().mode(0o700).create(path)?;
        }
        Ok(Plan {
            schema: "jetstreamer-live-rooted-v1".into(),
            scratch,
            output,
            first_epoch: 1001,
            last_epoch: None,
            poll_ms: 1000,
            stall_secs: 300,
            ledger: home.join("ledger"),
            snapshot: home.join("snapshot"),
        })
    }

    #[derive(Default)]
    struct EpochEvents {
        first_blocks: Vec<Slot>,
        writes: Vec<u64>,
    }
    impl SlotVisitor for EpochEvents {
        fn on_epoch(&mut self, meta: &EpochMeta) {
            self.first_blocks.push(meta.first_block_slot);
        }
        fn on_pre_account_update(
            &mut self,
            _: Slot,
            update: &jetstreamer_horizon::account_updates::AccountUpdateView<'_>,
        ) {
            self.writes.push(update.write_version);
        }
    }

    fn emit(
        active: &mut Active,
        plan: &Plan,
        parent: Anchor,
        slot: Slot,
        raw: u64,
        reverse: bool,
    ) -> Result<Anchor> {
        active.skip(parent.slot + 1, slot);
        let child = Anchor {
            slot,
            height: parent.height + 1,
            bank_hash: Hash::new_unique(),
            blockhash: create_ticks(1, 2, parent.blockhash)[0].hash,
        };
        let r = horizon::recorder().unwrap();
        for i in 0..2 {
            let key = solana_pubkey::Pubkey::new_from_array([i + 1; 32]);
            let account = solana_account::AccountSharedData::new(child.height, 16, &key);
            r.record_account_update(
                slot,
                &key,
                &account,
                None,
                raw + u64::from(if reverse { 1 - i } else { i }),
            );
        }
        r.record_block_meta(
            slot,
            parent.slot,
            &parent.blockhash.to_string(),
            &child.blockhash.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            Some(1_700_000_000),
            Some(child.height),
            0,
            1,
        );
        r.record_committed_entry(slot, 0, 2, vec![]);
        active.record(plan, parent, child, slot + 10, raw..raw + 2)?;
        Ok(child)
    }

    #[test]
    fn restart_preserves_published_buckets_and_seals_dense_epoch() -> Result<()> {
        // Horizon's bounded transaction scratch is larger than the default
        // Rust unit-test stack.
        std::thread::Builder::new()
            .stack_size(32 << 20)
            .spawn(restart)?
            .join()
            .unwrap()
    }

    fn restart() -> Result<()> {
        let _lock = RECORDING_TEST.lock().unwrap();
        let tmp = tempfile::tempdir()?;
        let control_home = tempfile::tempdir()?;
        let control = plan(control_home.path())?;
        let plan = plan(tmp.path())?;
        let epoch = plan.first_epoch;
        let digest = "a".repeat(64);
        let start = head(epoch)?;
        let end = start + SLOTS;
        let origin = (
            BootstrapStateKind::SnapshotArchive,
            start - 10,
            Hash::new_unique(),
        );
        let anchor = Anchor {
            slot: start - 1,
            height: 12,
            bank_hash: Hash::new_unique(),
            blockhash: Hash::new_unique(),
        };
        let mut open = Active::begin(&plan, &digest, epoch, anchor, origin, None)?;
        let header = fs::read(plan.partial(epoch))?;
        let first = emit(&mut open, &plan, anchor, start + 1, 120, false)?;
        let p: serde_json::Value =
            serde_json::from_slice(&bytes(&plan.scratch.join("live-progress.json"))?)?;
        assert_eq!(p["flushed_bytes"], 0);
        assert_eq!(p["flushed_slot"], start - 1);
        let interrupted = emit(&mut open, &plan, first, start + 9, 122, false)?;
        let p: serde_json::Value =
            serde_json::from_slice(&bytes(&plan.scratch.join("live-progress.json"))?)?;
        assert_eq!(p["flushed_slot"], start + 7);
        assert_eq!(p["recorded_slot"], start + 9);
        let partial = plan.partial(epoch);
        let published = fs::read(&partial)?;
        assert_eq!(p["flushed_bytes"], published.len());
        let ino = open.file.metadata()?.ino();
        drop(open);
        horizon::interrupt_live_test();
        let resume = || checkpoint(&plan, epoch, &digest);
        assert!(checkpoint(&plan, epoch, &"b".repeat(64)).is_err());
        let original_point = bytes(&plan.checkpoint())?;
        let mut corrupted = resume()?.unwrap();
        assert_eq!(corrupted.totals.account_updates, 2);
        corrupted.totals.account_updates += 1;
        json(&plan.checkpoint(), &corrupted, true)?;
        assert!(resume().is_err());
        write(&plan.checkpoint(), &original_point, true)?;
        let wrong_origin = (
            BootstrapStateKind::SnapshotArchive,
            first.slot,
            Hash::new_unique(),
        );
        assert!(
            Active::begin(&plan, &digest, epoch, interrupted, wrong_origin, resume()?).is_err()
        );
        let mut file = OpenOptions::new().write(true).open(&partial)?;
        file.write_all_at(b"X", 0)?;
        assert!(Active::begin(&plan, &digest, epoch, first, wrong_origin, resume()?).is_err());
        file.write_all(&published)?;
        file.write_all(b"interrupted bucket")?;
        drop(file);
        let mut open = Active::begin(&plan, &digest, epoch, first, wrong_origin, resume()?)?;
        assert_eq!(fs::read(&partial)?, published);
        // New snapshot origin and a different scheduling order.
        let second = emit(&mut open, &plan, first, start + 9, 0, true)?;
        let last = emit(&mut open, &plan, second, end - 2, 2, false)?;
        let state = Hash::new_unique();
        let r = open.finish(&plan, last, state, end + 4, Some(end + 3))?;
        assert!(r.matches(last, state));
        assert_eq!(r.blocks, 3);
        assert_eq!(r.account_updates, 6);
        r.check_successor(None, last, end + 3)?;
        assert!(r.check_successor(None, last, end + 4).is_err());
        assert!(r.check_successor(None, second, end + 3).is_err());
        assert_eq!(r.archive_ino, ino);
        assert!(!partial.exists());
        let data = fs::read(&r.archive_path)?;
        assert!(data.starts_with(&published));
        assert_eq!(r.archive_sha256, format!("{:x}", Sha256::digest(&data)));
        let mut stream = ArchiveReader::open(std::io::Cursor::new(&data))?;
        assert_eq!(
            stream
                .provenance()?
                .unwrap()
                .single_runtime_v1()
                .unwrap()
                .bootstrap_slot,
            origin.1
        );
        assert_eq!(
            r.provenance_sha256,
            format!("{:x}", Sha256::digest(&stream.header().meta.reserved))
        );
        let mut epochs = EpochEvents::default();
        assert_eq!(stream.read_slots(start, 32, &mut epochs)?, 32);
        assert_eq!(epochs.first_blocks, vec![first.slot]);
        assert_eq!(stream.read_slots(end - 16, 16, &mut epochs)?, 16);
        assert_eq!(epochs.writes, vec![0, 1, 2, 3, 4, 5]);

        // Fork the test at archive creation. A fresh writer uses wall time
        // in the header, so seed the unbroken run with the same exact header
        // before either version of the first bucket is written to this file.
        let mut baseline = Active::begin(&control, &digest, epoch, anchor, origin, None)?;
        assert_eq!(baseline.prefix.len, header.len() as u64);
        let opening = OpenOptions::new().write(true).open(&baseline.path)?;
        opening.write_all_at(&header, 0)?;
        opening.sync_all()?;
        baseline.prefix = Prefix::header(&baseline.file, epoch)?;
        baseline.point.sha256 = self::digest(&baseline.prefix.digest);
        baseline.point.save(&control)?;
        let a = emit(&mut baseline, &control, anchor, start + 1, 120, false)?;
        let b = emit(&mut baseline, &control, a, start + 9, 122, false)?;
        let c = emit(&mut baseline, &control, b, end - 2, 124, true)?;
        let unbroken = baseline.finish(&control, c, state, end + 4, Some(end + 3))?;
        assert_eq!(unbroken.archive_sha256, r.archive_sha256);
        assert!(fs::read(unbroken.archive_path)? == data);
        assert!(!plan.scratch.join("live-progress.json").exists());
        r.validate(&plan, epoch, &digest, None)?;
        // Power loss between the rename and sidecar write.
        let sidecar = archive_checksum_path(&r.archive_path)?;
        fs::remove_file(&sidecar)?;
        fs::rename(plan.receipt(epoch), plan.pending(epoch))?;
        let recovered = resume_close(&plan, epoch, &digest)?.unwrap();
        recovered.validate(&plan, epoch, &digest, None)?;
        let receipt = immutable(&plan.receipt(epoch))?;
        write(&plan.pending(epoch), &receipt, false)?;
        let _ = resume_close(&plan, epoch, &digest)?.unwrap();
        assert!(!plan.pending(epoch).exists());
        fs::remove_file(&r.archive_path)?;
        assert!(r.validate(&plan, epoch, &digest, None).is_err());
        let mut marker = serde_json::json!({
            "schema":"jetstreamer-live-retired-v1","epoch":epoch,
            "plan_sha256":digest, "archive_sha256":r.archive_sha256,
            "receipt_sha256":format!("{:x}", Sha256::digest(&receipt)),
            "verification_sha256":"1".repeat(64), "landing_sha256":"2".repeat(64),
            "corroboration_sha256":"3".repeat(64)
        });
        json(&plan.retired(epoch), &marker, false)?;
        assert!(r.validate(&plan, epoch, &digest, None).is_err());
        fs::remove_file(&sidecar)?;
        r.validate(&plan, epoch, &digest, None)?;
        fs::remove_file(plan.retired(epoch))?;
        marker["receipt_sha256"] = serde_json::json!("f".repeat(64));
        json(&plan.retired(epoch), &marker, false)?;
        assert!(r.validate(&plan, epoch, &digest, None).is_err());
        Ok(())
    }

    #[test]
    fn rejects_orphan_close_and_preserves_unacknowledged_file() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let plan = plan(tmp.path())?;
        let epoch = plan.first_epoch;
        let digest = "a".repeat(64);
        fs::write(plan.partial(epoch), b"unowned")?;
        assert!(checkpoint(&plan, epoch, &digest)?.is_none());
        let interrupted = fs::read_dir(&plan.output)?.next().unwrap()?.path();
        assert_eq!(fs::read(interrupted)?, b"unowned");
        fs::write(plan.closed(epoch), b"unowned")?;
        assert!(resume_close(&plan, epoch, &digest).is_err());
        assert_eq!(fs::read(plan.closed(epoch))?, b"unowned");
        Ok(())
    }
}
