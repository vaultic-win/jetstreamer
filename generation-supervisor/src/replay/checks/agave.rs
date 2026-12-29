//! Counterpart to jetstreamer-node/src/agave_receipt.rs. A successful node
//! has fully decoded its archive and verified the supplied AccountsLtHash
//! checkpoints. Bind the observed chain edges to the independent reader
//! plan here, before even offering the pair to the publisher. Full PoH and
//! plugin playback by the approved reader are still separate delivery gates.
use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct AgaveReceipt {
    schema: String,
    epoch: u64,
    runtime: String,
    runtime_revision: String,
    plan_sha256: String,
    epoch_hashes_sha256: String,
    provenance_sha256: String,
    bootstrap_slot: u64,
    bootstrap_hash: String,
    destination_device: u64,
    destination_inode: u64,
    archive_path: PathBuf,
    archive_sha256: String,
    archive: Identity,
    checksum: Identity,
    parent_slot: u64,
    parent_blockhash: String,
    first_block_slot: u64,
    terminal_slot: u64,
    terminal_blockhash: String,
}

impl ReplayPlan {
    pub(super) fn finish_agave(
        &self,
        guard: &mut dyn FnMut(u64, u64, u64) -> Result<()>,
    ) -> Result<Archive> {
        let cache = self.cache_path();
        files::ensure_private(&cache, false)?;
        let path = cache.join("agave-receipt.json");
        ensure!(
            files::identity(&path)?.mode & 0o7777 == 0o400,
            "Agave receipt must be sealed"
        );
        let bytes = files::small(&path, 16 << 10)?;
        let receipt = Bound {
            path,
            sha256: files::digest(&bytes),
        };
        let archive = self.checked_agave(receipt, &bytes, Verification::Contents(guard))?;
        ensure!(
            files::small(&self.agave_hashes_path(), 1 << 20)?
                == self.cohort()?.agave_hashes()?.as_bytes(),
            "checkpoint file changed during Agave replay"
        );
        Ok(archive)
    }

    pub(super) fn checked_agave(
        &self,
        receipt: Bound,
        bytes: &[u8],
        mode: Verification<'_>,
    ) -> Result<Archive> {
        ensure!(bytes.len() <= 16 << 10, "oversized Agave receipt");
        let r: AgaveReceipt = serde_json::from_slice(bytes)?;
        let cohort = self.cohort()?;
        ensure!(
            r.schema == "jetstreamer-agave-singleton-receipt-v1"
                && r.epoch == self.epoch
                && r.runtime == source::AGAVE_V3
                && !r.runtime_revision.is_empty()
                && r.plan_sha256 == self.agave_plan_digest()?
                && r.epoch_hashes_sha256 == files::digest(cohort.agave_hashes()?.as_bytes())
                && r.bootstrap_slot == cohort.slot
                && source::hash32(&r.bootstrap_hash)? == cohort.hash,
            "Agave runtime, epoch or verified checkpoint plan mismatch"
        );

        // Inputs were fully checked on enrollment and at launch. On a
        // controller poll, rebind only the two immutable metadata documents.
        let reader: Reader = ReaderUse::Local
            .document(self.reader.as_ref().context("missing Agave reader plan")?)?;
        let pin = reader
            .epoch_expectations
            .get(&self.epoch)
            .context("missing Agave expectation")?;
        let edge = match &mode {
            Verification::Contents(_) => self.reader_expectation(&ReaderUse::Local, &reader)?,
            Verification::Identities | Verification::Relocated(_) => {
                ReaderUse::Local.document(pin)?
            }
        };
        ensure!(
            edge.epoch == self.epoch
                && edge.provenance_sha256.as_ref() == Some(&r.provenance_sha256)
                && edge.parent_slot == r.parent_slot
                && edge.parent_blockhash == r.parent_blockhash
                && (self.epoch * SLOTS..=edge.terminal_slot).contains(&r.first_block_slot)
                && edge.terminal_slot == r.terminal_slot
                && edge.terminal_blockhash == r.terminal_blockhash,
            "Agave provenance or observed block boundaries differ from the approved reader"
        );
        let dir = match &mode {
            Verification::Relocated(out) => out.to_path_buf(),
            _ => self.output_dir(),
        };
        let current = dir.join(format!("epoch-{}.jet", self.epoch));
        files::ensure_private(&dir, false)?;
        let dest = fs::metadata(&dir)?;
        let checksum = current.with_extension("jet.sha256");
        let sidecar = format!("{}  epoch-{}.jet\n", r.archive_sha256, self.epoch);
        let check = || -> Result<()> {
            ensure!(
                r.archive_path == self.archive_path()
                    && (dest.dev(), dest.ino()) == (r.destination_device, r.destination_inode)
                    && (1..=reader.maximum_archive_bytes).contains(&r.archive.length)
                    && r.archive.mode & 0o7777 == 0o440
                    && r.archive == files::identity(&current)?
                    && r.checksum == files::identity(&checksum)?
                    && files::sha(&r.archive_sha256)
                    && files::small(&checksum, 128)? == sidecar.as_bytes(),
                "Agave archive pair or destination changed"
            );
            Ok(())
        };
        check()?;
        if let Verification::Contents(guard) = mode {
            let actual = files::measure_progress(&r.archive_path, None, |read| {
                guard(self.epoch, read, r.archive.length)
            })?;
            ensure!(
                actual.identity == r.archive && actual.sha256 == r.archive_sha256,
                "Agave archive checksum mismatch"
            );
            check()?;
        }
        ensure!(
            files::small(&receipt.path, 16 << 10)? == bytes,
            "Agave receipt changed"
        );
        Ok(Archive {
            epoch: self.epoch,
            path: r.archive_path,
            bytes: r.archive.length,
            sha256: r.archive_sha256,
            identity: r.archive,
            transaction_id: receipt.sha256.clone(),
            receipt,
            terminal_slot: r.terminal_slot,
            terminal_blockhash: r.terminal_blockhash,
            manifest_fingerprint: self.manifest_fingerprint.clone(),
        })
    }
}
