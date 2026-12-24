//! Optional private result for the generation supervisor. Unlike historical
//! cohorts, Agave runs in-process and finalizes a single archive directly.
//! Only the ordinary full decode can supply the chain and file identities.
use {
    super::{
        ArchiveChainEvidence, BankHashExpectation, compatibility, effective_user_id,
        epoch_to_slot_range, parse_snapshot_archive_name, validated_epoch_archive,
    },
    anyhow::{Context, Result, anyhow, ensure},
    jetstreamer_horizon::archive::{
        ArchiveProvenance, ArchiveReader, BootstrapStateKind, encode_archive_provenance,
    },
    jetstreamer_node::{archive_checksum, segment_manifest::sha256_hex_string},
    serde_json::{Value, json},
    sha2::{Digest, Sha256},
    std::{
        collections::BTreeMap,
        fs::{self, File, Metadata, Permissions},
        io::{BufReader, Write},
        os::unix::fs::{MetadataExt, PermissionsExt},
        path::{Path, PathBuf},
    },
};

pub(super) struct Request {
    cache: PathBuf,
    epoch: u64,
    plan_sha256: String,
    bootstrap_slot: u64,
    bootstrap_hash: String,
    hashes_sha256: Option<String>,
}

fn private(path: &Path) -> Result<Metadata> {
    let meta = fs::symlink_metadata(path)?;
    ensure!(
        path.is_absolute()
            && path.canonicalize()? == path
            && meta.is_dir()
            && meta.uid() == effective_user_id()
            && meta.mode() & 0o7777 == 0o700,
        "Agave receipt requires a private directory"
    );
    Ok(meta)
}

pub(super) fn identity(meta: &Metadata) -> Result<Value> {
    ensure!(
        meta.is_file()
            && meta.nlink() == 1
            && meta.uid() == effective_user_id()
            && meta.mode() & 0o7022 == 0
            && meta.len() > 0,
        "unsafe Agave output"
    );
    Ok(json!({
        "device":meta.dev(), "inode":meta.ino(), "mode":meta.mode(),
        "uid":meta.uid(), "gid":meta.gid(), "link_count":meta.nlink(), "length":meta.len(),
        "modified_seconds":meta.mtime(), "modified_nanoseconds":meta.mtime_nsec(),
        "changed_seconds":meta.ctime(), "changed_nanoseconds":meta.ctime_nsec()
    }))
}

impl Request {
    pub(super) fn parse(args: &[String]) -> Result<Option<Self>> {
        if !args.iter().any(|arg| arg.starts_with("--agave-receipt=")) {
            return Ok(None);
        }
        // Require the supervisor's exact shape. In particular no range
        // child, cohort, output override, recovery or qualification flags.
        let [number, out, verify, snapshot, hashes, scratch, receipt] = args else {
            anyhow::bail!("expected the verified Agave singleton arguments");
        };
        let epoch: u64 = number.parse()?;
        let plan = receipt
            .strip_prefix("--agave-receipt=")
            .context("missing Agave plan digest")?;
        let snapshot = Path::new(
            snapshot
                .strip_prefix("--snapshot-archive=")
                .context("missing snapshot")?,
        );
        let hashes = Path::new(
            hashes
                .strip_prefix("--epoch-hashes=")
                .context("missing epoch hashes")?,
        );
        let scratch = Path::new(
            scratch
                .strip_prefix("--replay-scratch=")
                .context("missing scratch")?,
        );
        let cache = hashes.parent().context("missing Agave cache")?;
        ensure!(
            (1_000..=1_000_000).contains(&epoch)
                && *number == epoch.to_string()
                && verify == "--verify"
                && snapshot.is_absolute()
                && hashes == cache.join("epoch-hashes.txt")
                && scratch == cache.join("scratch")
                && plan.len() == 64
                && plan.bytes().any(|b| b != b'0')
                && plan
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                && !super::env_truthy("JETSTREAMER_LOAD_FROM_DIR")
                && !super::env_truthy("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME"),
            "invalid Agave receipt inputs"
        );
        let output = Path::new(out);
        ensure!(
            private(cache)?.dev() == private(output)?.dev() && cache != output,
            "Agave cache and output must be private peers"
        );
        let name = snapshot
            .file_name()
            .and_then(|s| s.to_str())
            .context("invalid snapshot name")?;
        let (slot, hash) = parse_snapshot_archive_name(name).map_err(|e| anyhow!(e))?;
        ensure!(
            compatibility::AGAVE_V3_RUNTIME.accepts_bootstrap_archive_name(name)
                && (epoch_to_slot_range(epoch - 1).0..epoch_to_slot_range(epoch).0).contains(&slot),
            "invalid Agave predecessor"
        );
        for path in [
            cache.join("agave-receipt.json"),
            output.join(format!("epoch-{epoch}.jet")),
            output.join(format!("epoch-{epoch}.jet.sha256")),
        ] {
            ensure!(
                fs::symlink_metadata(path).is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound),
                "Agave receipt requires fresh output"
            );
        }
        Ok(Some(Self {
            cache: cache.to_owned(),
            epoch,
            plan_sha256: plan.to_owned(),
            bootstrap_slot: slot,
            bootstrap_hash: hash.0.to_string(),
            hashes_sha256: None,
        }))
    }

    // Bind the exact map consumed by SnapshotVerifier, never a later read
    // of the caller's hashes path. Use write_epoch_hashes_file's canonical
    // AccountsLtHash encoding regardless of source compression.
    pub(super) fn bind_checkpoints(
        &mut self,
        hashes: &BTreeMap<u64, BankHashExpectation>,
    ) -> Result<()> {
        let (start, end) = epoch_to_slot_range(self.epoch);
        let mut digest = Sha256::new();
        ensure!(
            hashes.first_key_value().is_some_and(|(&slot, hash)| {
                slot == self.bootstrap_slot && matches!(hash, BankHashExpectation::AccountsLtHash(h) if h.0.to_string() == self.bootstrap_hash)
            }) && hashes.last_key_value().is_some_and(|(&slot, _)| (start..=end).contains(&slot)),
            "Agave checkpoints must cover the bootstrap and output epoch"
        );
        for (slot, hash) in hashes {
            let BankHashExpectation::AccountsLtHash(hash) = hash else {
                anyhow::bail!("unexpected historical checkpoint in Agave replay");
            };
            digest.update(format!("snapshot-{slot}-{}.tar.zst\n", hash.0));
        }
        self.hashes_sha256 = Some(format!("{:x}", digest.finalize()));
        Ok(())
    }

    pub(super) fn finish(
        self,
        path: &Path,
        epoch: u64,
        selection: compatibility::RuntimeSelection,
    ) -> Result<()> {
        ensure!(
            epoch == self.epoch
                && selection.backend == compatibility::RuntimeBackend::AgaveV3
                && selection.admission == compatibility::AdmissionLevel::Verified,
            "unexpected runtime for Agave receipt"
        );
        let hashes = self
            .hashes_sha256
            .context("missing verified Agave checkpoint set")?;
        let output = path.parent().context("missing destination")?;
        let dest = private(output)?;
        private(&self.cache)?;
        let file = archive_checksum::open_regular_nofollow(path)?;
        let meta = file.metadata()?;
        ensure!(
            meta.uid() == dest.uid() && meta.nlink() == 1 && meta.dev() == dest.dev(),
            "foreign Agave archive"
        );
        archive_checksum::prepare_archive_permissions(&file, output)?;
        file.sync_all()?;
        let mut chain = ArchiveChainEvidence::default();
        let validated = validated_epoch_archive(path, epoch, selection, None, Some(&mut chain))
            .map_err(|e| anyhow!(e))?
            .context("missing completed Agave archive")?;
        let first = chain.first_block.context("missing first produced block")?;
        let terminal = chain.terminal_block.context("missing terminal block")?;
        ensure!(
            archive_checksum::archive_file_identity(&file)? == validated.identity,
            "archive changed"
        );
        let archive = identity(&file.metadata()?)?;
        let reader = ArchiveReader::open(BufReader::new(file))?;
        let recorded = reader.provenance()?.context("missing Agave provenance")?;
        let ArchiveProvenance::V1(ref provenance) = recorded else {
            anyhow::bail!("Agave must use in-process provenance");
        };
        ensure!(
            provenance.bootstrap_state_kind == BootstrapStateKind::SnapshotArchive
                && provenance.bootstrap_slot == self.bootstrap_slot
                && provenance.bootstrap_state_hash.to_string() == self.bootstrap_hash,
            "archive bootstrap differs from checkpoint plan"
        );
        let provenance_sha256 = format!(
            "{:x}",
            Sha256::digest(encode_archive_provenance(&recorded)?)
        );
        let checksum = archive_checksum::ensure_archive_checksum_for_validated(path, validated)?;
        let doc = json!({
            "schema":"jetstreamer-agave-singleton-receipt-v1",
            "epoch":epoch, "runtime":provenance.runtime_profile,
            "runtime_revision":provenance.runtime_revision, "plan_sha256":self.plan_sha256,
            "epoch_hashes_sha256":hashes, "provenance_sha256":provenance_sha256,
            "bootstrap_slot":self.bootstrap_slot, "bootstrap_hash":self.bootstrap_hash,
            "destination_device":dest.dev(), "destination_inode":dest.ino(),
            "archive_path":path, "archive_sha256":sha256_hex_string(&validated.sha256),
            "archive":archive, "checksum":identity(&fs::symlink_metadata(checksum)?)?,
            "parent_slot":first.parent_slot, "parent_blockhash":first.parent_blockhash.to_string(),
            "first_block_slot":first.slot, "terminal_slot":terminal.slot,
            "terminal_blockhash":terminal.blockhash.to_string(),
        });
        let mut stage = tempfile::NamedTempFile::new_in(&self.cache)?;
        stage.write_all(&serde_json::to_vec(&doc)?)?;
        stage
            .as_file()
            .set_permissions(Permissions::from_mode(0o400))?;
        stage.as_file().sync_all()?;
        ensure!(
            archive_checksum::path_matches_archive_identity(path, validated.identity)?,
            "archive changed"
        );
        stage.persist_noclobber(self.cache.join("agave-receipt.json"))?;
        File::open(self.cache)?.sync_all()?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const HASH: &str = "11111111111111111111111111111111";

    #[test]
    fn receipt_mode_is_an_explicit_verified_singleton_only() -> Result<()> {
        assert!(Request::parse(&["1001".into()])?.is_none());
        let tmp = tempfile::tempdir()?;
        let cache = tmp.path().join("cache");
        let out = tmp.path().join("out");
        for dir in [&cache, &out] {
            fs::create_dir(dir)?;
            fs::set_permissions(dir, Permissions::from_mode(0o700))?;
        }
        let start = epoch_to_slot_range(1001).0;
        let args = vec![
            "1001".into(),
            out.display().to_string(),
            "--verify".into(),
            format!(
                "--snapshot-archive=/snapshots/snapshot-{}-{HASH}.tar.lz4",
                start - 2
            ),
            format!("--epoch-hashes={}/epoch-hashes.txt", cache.display()),
            format!("--replay-scratch={}/scratch", cache.display()),
            format!("--agave-receipt={}", "1".repeat(64)),
        ];
        // Give each epoch its own valid predecessor to isolate the admission floor.
        for (epoch, admitted) in [(999, false), (1000, true)] {
            let mut boundary = args.clone();
            boundary[0] = epoch.to_string();
            boundary[3] = format!(
                "--snapshot-archive=/snapshots/snapshot-{}-{HASH}.tar.lz4",
                epoch_to_slot_range(epoch).0 - 2
            );
            assert_eq!(Request::parse(&boundary).is_ok(), admitted);
        }
        let mut request = Request::parse(&args)?.unwrap();
        let snapshot =
            parse_snapshot_archive_name(&format!("snapshot-{}-{HASH}.tar.zst", start - 2))
                .unwrap()
                .1;
        let cp = BankHashExpectation::AccountsLtHash(snapshot);
        let expected = BTreeMap::from([(start - 2, cp), (start + 1, cp)]);
        request.bind_checkpoints(&expected)?;
        let path = cache.join("roundtrip");
        crate::write_epoch_hashes_file(&path, &expected).unwrap();
        assert_eq!(
            request.hashes_sha256,
            Some(format!("{:x}", Sha256::digest(fs::read(path)?)))
        );
        for bad in [
            BTreeMap::from([(start - 2, cp)]),
            BTreeMap::from([(start + 1, cp)]),
            BTreeMap::from([
                (start - 2, cp),
                (
                    start + 1,
                    BankHashExpectation::LegacyAccountsHash(snapshot.0),
                ),
            ]),
        ] {
            assert!(request.bind_checkpoints(&bad).is_err());
        }
        for (idx, wrong) in [
            (0, "1000"), // The 1001 fixture snapshot is already inside epoch 1000.
            (0, "1001-1002"),
            (2, "--no-verify"),
            (3, "--snapshot-archive=/invalid"),
            (4, "--epoch-hashes=relative"),
            (5, "--range-info=1001-1002"),
            (6, "--agave-receipt=abc"),
        ] {
            let mut changed = args.clone();
            changed[idx] = wrong.into();
            assert!(Request::parse(&changed).is_err());
        }
        fs::write(out.join("epoch-1001.jet"), b"stale")?;
        assert!(Request::parse(&args).is_err());
        Ok(())
    }
}
