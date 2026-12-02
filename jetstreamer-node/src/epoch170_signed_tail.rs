//! Record the final private epoch 170 suffix from its independently verified cut.

use super::{
    checkpoint_continuation::{
        Evidence, RestartProof, authenticate_service, available_bytes, checkpoint_matches, require,
        require_no_checksum, require_retained_input, sealed_bytes, sha,
    },
    *,
};
use jetstreamer_node::{
    archive_checksum::{
        archive_file_identity, open_regular_nofollow, path_matches_archive_identity,
    },
    segment_manifest::read_and_validate_segment_manifest_from,
};
use serde::Deserialize;
use std::{io::Read, os::unix::fs::MetadataExt};

const EPOCH: u64 = 170;
const BOOT: u64 = 73_871_796;
const END: u64 = 73_871_999;
const PREFIX_FIRST: u64 = 73_868_048;
const PREFIX_BYTES: u64 = 1_020_327_040;
const PREFIX_SHA: &str = "c4ff5ed4d8293b0c229989763ec2fb916465f586cd14ff6bdb8d722ffec9de12";
const PREFIX_MANIFEST_SHA: &str =
    "12143b75eb6582400843f60c2fc757f2375f6b008be097598f5862fd6c6b2b93";
const PREFIX_RECEIPT_SHA: &str = "c46a7e07fc037f00af7cd8bed5a7b1eb781586da1c76286829d603f4a2f1c5b4";
const BOOT_ACCOUNTS: &str = "29vpNnumVyQE5dpygpinJJWj7UHXe8zU2H3Z71ojXhke";
const SNAPSHOT: &str = "snapshot-73871796-29vpNnumVyQE5dpygpinJJWj7UHXe8zU2H3Z71ojXhke.tar.zst";
const SNAPSHOT_BYTES: u64 = 2_174_332_007;
const SNAPSHOT_GENERATION: u64 = 1_634_787_497_096_150;
const SNAPSHOT_URI: &str = "gs://mainnet-beta-ledger-us-ny5/73871796/snapshot-73871796-29vpNnumVyQE5dpygpinJJWj7UHXe8zU2H3Z71ojXhke.tar.zst#1634787497096150";
const RESTORE_TOOL_SHA: &str = "38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a";
const BOOT_BANK: &str = "GYpMLeAodw8kM9sr2Tg3kCP8SYt3oC6yN19Z7xFn4U9y";
const BOOT_POH: &str = "C37WrRdvyvoBp4iQKM9eFaLucULsQvfgNVnjai23uJGg";
const WORKER: &str = "/run/horizon-170-signed-final-tail-v1/historical-worker-v1-5-6";
const WORKER_SHA: &str = "b0219574172b54b251b4f2feda6285ca3b6bee5f2830a0d46e69ee8ea2275541";
const VOTE_SHA: &str = "82aa09e55c529b3ded13005210cbe5eaa75abb4829b6365e040669f35e8fea19";
const END_BANK: &str = "8KwWYZ5W7vLVPrW9UyLdk8wN7xWTWk5o8Rgq5Rd9U8az";
const END_POH: &str = "8TjaBurKTd1UA9pZ6rToZFAMLH211EnSy61o4ydiQ4ts";
const ROOT: &str = "/home/sol/.jetstreamer-private/epoch170-signed-final-tail-20261202-v1";
const UNIT: &str = "horizon-qualify-170-signed-final-tail-20261202-v1.service";
const PLAN_SCHEMA: &str = "horizon-170-private-signed-final-tail-plan-v1";
const OUTPUT: &str = "epoch-170.signed-final-tail.jet";

const QUALIFICATION: QualificationPlan = QualificationPlan {
    epoch: EPOCH,
    bootstrap_slot: BOOT,
    replay_start: BOOT + 1,
    output_slot_start: BOOT + 1,
    end_inclusive: END,
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    predecessor: Evidence,
    signed_endpoint: Evidence,
    restored_bootstrap: Evidence,
    minimum_free_bytes: u64,
}

#[derive(Deserialize)]
struct Endpoint {
    slot: u64,
    bank_hash: String,
    last_blockhash: String,
}

#[derive(Deserialize)]
struct SnapshotCustody {
    schema: String,
    snapshot_slot: u64,
    generation: u64,
    versioned_uri: String,
    script_sha256: String,
    file: SnapshotFile,
    remote_mutations: bool,
    r2_mutations: bool,
}

#[derive(Deserialize)]
struct SnapshotFile {
    size: u64,
    sha256: String,
    crc32c_base64: String,
    md5_base64: String,
}

fn snapshot_digest(restored: &SnapshotCustody) -> Result<[u8; 32], String> {
    let digest = sha(&restored.file.sha256)?;
    require(
        restored.schema == "jetstreamer-bound-gcs-snapshot-restore-v1"
            && restored.snapshot_slot == BOOT
            && restored.generation == SNAPSHOT_GENERATION
            && restored.versioned_uri == SNAPSHOT_URI
            && restored.script_sha256 == RESTORE_TOOL_SHA
            && restored.file.size == SNAPSHOT_BYTES
            && restored.file.crc32c_base64 == "vcl+tA=="
            && restored.file.md5_base64 == "P8GC2ShEi6AWeJgsbmopIQ=="
            && digest != [0; 32]
            && !restored.remote_mutations
            && !restored.r2_mutations,
        "epoch 170 bootstrap differs from its generation-pinned restore",
    )?;
    Ok(digest)
}

pub(super) fn parse(args: &[String]) -> Result<Evidence, String> {
    let [epoch, root, verify, plan, digest] = args else {
        return Err(
            "expected 170 PRIVATE_ROOT --verify and the exact signed-tail plan and digest".into(),
        );
    };
    let path = PathBuf::from(
        plan.strip_prefix("--epoch170-tail-plan=")
            .ok_or("missing epoch 170 final-tail plan")?,
    );
    let digest = digest
        .strip_prefix("--epoch170-tail-plan-sha256=")
        .ok_or("missing epoch 170 final-tail plan digest")?;
    require(
        epoch == "170"
            && root == ROOT
            && verify == "--verify"
            && path.is_absolute()
            && sha(digest)? != [0; 32],
        "unexpected epoch 170 final-tail command",
    )?;
    Ok(Evidence {
        path,
        sha256: digest.into(),
    })
}

fn require_terminal(
    slot: u64,
    bank_hash: [u8; 32],
    last_blockhash: [u8; 32],
    complete: bool,
) -> Result<(), String> {
    require(
        slot == END
            && complete
            && Hash::new_from_array(bank_hash).to_string() == END_BANK
            && Hash::new_from_array(last_blockhash).to_string() == END_POH,
        "epoch 170 final checkpoint differs from the independently authenticated Bank or PoH hash",
    )
}

pub(super) fn verify_checkpoint(
    checkpoint: &historical::HistoricalCheckpoint,
) -> Result<(), String> {
    if checkpoint.slot != END {
        return Ok(());
    }
    require_terminal(
        checkpoint.slot,
        checkpoint.bank_hash,
        checkpoint.last_blockhash,
        checkpoint.slot_complete,
    )
}

fn read_prefix(root: &Path, evidence: &Evidence) -> Result<SegmentCheckpointSummary, String> {
    require(
        evidence.sha256 == PREFIX_RECEIPT_SHA,
        "different epoch 170 terminal receipt",
    )?;
    sealed_bytes(evidence, 1 << 20)?;
    let archive = root.join("retained/prefix.jet");
    let manifest = archive.with_extension("jet.segment.json");
    require_retained_input(&archive, PREFIX_BYTES)?;
    require_no_checksum(&archive)?;
    let fd = open_regular_nofollow(&archive).map_err(|err| err.to_string())?;
    let identity = archive_file_identity(&fd).map_err(|err| err.to_string())?;
    let check_manifest = || -> Result<(), String> {
        let input = open_regular_nofollow(&manifest).map_err(|err| err.to_string())?;
        let mut bytes = Vec::new();
        input
            .take((1 << 20) + 1)
            .read_to_end(&mut bytes)
            .map_err(|err| err.to_string())?;
        require(
            bytes.len() <= 1 << 20
                && <[u8; 32]>::from(Sha256::digest(&bytes)) == sha(PREFIX_MANIFEST_SHA)?,
            "retained epoch 170 manifest changed",
        )
    };
    check_manifest()?;
    let verified = read_and_validate_segment_manifest_from(&archive, &manifest)
        .map_err(|err| err.to_string())?;
    check_manifest()?;
    require(
        path_matches_archive_identity(&archive, identity).map_err(|err| err.to_string())?
            && verified.epoch == EPOCH
            && verified.output_slot_start == PREFIX_FIRST
            && verified.output_slot_count == BOOT - PREFIX_FIRST + 1
            && verified.terminal.slot == BOOT
            && verified.terminal.accounts_hash == BOOT_ACCOUNTS
            && verified.terminal.bank_hash == BOOT_BANK
            && verified.terminal.last_blockhash == BOOT_POH
            && verified.archive_sha256 == sha(PREFIX_SHA)?
            && verified.worker_executable_sha256 == sha(WORKER_SHA)?
            && verified.runtime.runtime_profile == "solana-v1.5.6"
            && verified.runtime.genesis_hash == compatibility::MAINNET_GENESIS_HASH,
        "retained epoch 170 prefix differs from its accepted archive and terminal",
    )?;
    Ok(verified.terminal)
}

struct Restart {
    prefix_terminal: SegmentCheckpointSummary,
    snapshot: PathBuf,
    snapshot_sha: [u8; 32],
}

impl RestartProof for Restart {
    fn snapshot_sha256(&self) -> [u8; 32] {
        self.snapshot_sha
    }
    fn snapshot_size(&self) -> u64 {
        SNAPSHOT_BYTES
    }

    fn covers_trusted_root(&self, epoch: u64, bootstrap: u64, first: u64, end: u64) -> bool {
        (epoch, bootstrap, first, end) == (EPOCH, BOOT, BOOT + 1, END)
    }

    fn validate_invocation(
        &self,
        epoch: u64,
        bootstrap: &ReplayBootstrap,
        plan: Option<QualificationPlan>,
        carried: bool,
        audited: bool,
        retain: bool,
    ) -> Result<(), String> {
        require(
            epoch == EPOCH
                && plan == Some(QUALIFICATION)
                && !carried
                && !audited
                && !retain
                && bootstrap.snapshot_archive() == Some(self.snapshot.as_path()),
            "epoch 170 restart crossed its exact private replay interval",
        )
    }

    fn verify_native_checkpoint(
        &self,
        checkpoint: &historical::HistoricalCheckpoint,
        worker: [u8; 32],
        cursor: u64,
        ticks_per_slot: u64,
    ) -> Result<(), String> {
        let current = segment_checkpoint_summary(
            &historical_replay::HistoricalCheckpointSummary::try_from(checkpoint)?,
        );
        require(
            worker == sha(WORKER_SHA)?
                && ticks_per_slot == 64
                && cursor == current.next_write_version,
            "different epoch 170 native worker, tick geometry, or local write cursor",
        )?;
        checkpoint_matches(&self.prefix_terminal, &current)?;
        info!("verified epoch 170's restored checkpoint at slot {BOOT} before accepting entries");
        Ok(())
    }
}

pub(super) async fn run(
    request: Evidence,
    shutdown: Arc<AtomicBool>,
    cursor: Arc<ReplayCursor>,
    tracker: Arc<RestartTracker>,
) -> Result<(), String> {
    let invocation = authenticate_service(UNIT)?;
    let root = Path::new(ROOT);
    let plan: Plan =
        serde_json::from_slice(&sealed_bytes(&request, 1 << 20)?).map_err(|err| err.to_string())?;
    let metadata = fs::symlink_metadata(root).map_err(|err| err.to_string())?;
    require(
        plan.schema == PLAN_SCHEMA
            && plan.minimum_free_bytes > 0
            && available_bytes(root)? >= plan.minimum_free_bytes
            && metadata.is_dir()
            && metadata.mode() & 0o077 == 0
            && metadata.uid() == unsafe { libc::geteuid() }
            && metadata.uid() != 0
            && fs::canonicalize(root).map_err(|err| err.to_string())? == root
            && !inherited_epoch_lease_authorized()
            && !env_truthy("JETSTREAMER_LOAD_FROM_DIR")
            && env::var_os("JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR").is_none()
            && strict_opt_in("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME")?,
        "invalid epoch 170 private signed-tail plan or environment",
    )?;
    require(
        plan.signed_endpoint.sha256 == VOTE_SHA,
        "different signed epoch 170 endpoint receipt",
    )?;
    let signed: Endpoint = serde_json::from_slice(&sealed_bytes(&plan.signed_endpoint, 1 << 20)?)
        .map_err(|err| err.to_string())?;
    require(
        (
            signed.slot,
            signed.bank_hash.as_str(),
            signed.last_blockhash.as_str(),
        ) == (END, END_BANK, END_POH),
        "unexpected finalized epoch 170 Bank endpoint",
    )?;
    let retained = root.join("retained");
    require(
        plan.restored_bootstrap.path == retained.join("snapshot-custody.json"),
        "unexpected epoch 170 bootstrap custody projection",
    )?;
    let restored: SnapshotCustody =
        serde_json::from_slice(&sealed_bytes(&plan.restored_bootstrap, 1 << 20)?)
            .map_err(|err| err.to_string())?;
    let snapshot = retained.join(SNAPSHOT);
    require_retained_input(&snapshot, SNAPSHOT_BYTES)?;
    require(
        configured_historical_worker_executable(&compatibility::SOLANA_V1_5_6_RUNTIME)?
            == Path::new(WORKER),
        "different sealed historical worker for epoch 170",
    )?;
    let proof = Restart {
        prefix_terminal: read_prefix(root, &plan.predecessor)?,
        snapshot,
        snapshot_sha: snapshot_digest(&restored)?,
    };
    require(
        !shutdown.load(Ordering::SeqCst) && available_bytes(root)? >= plan.minimum_free_bytes,
        "epoch 170 interrupted or capacity changed during prefix validation",
    )?;

    let output = root.join("ledger").join(OUTPUT);
    require_no_checksum(&output)?;
    let manifest = output.with_extension("jet.segment.json");
    require(
        [&output, &manifest].into_iter().all(|path| {
            fs::symlink_metadata(path).is_err_and(|err| err.kind() == std::io::ErrorKind::NotFound)
        }),
        "epoch 170 final tail requires empty archive and manifest paths",
    )?;
    let verifier = Arc::new(SnapshotVerifier::new(
        BTreeMap::from([(
            BOOT,
            BankHashExpectation::LegacyAccountsHash(
                BOOT_ACCOUNTS
                    .parse::<Hash>()
                    .map_err(|err| err.to_string())?,
            ),
        )]),
        Some(shutdown.clone()),
    ));
    let result = run_geyser_replay(
        EPOCH,
        true,
        &root.join("ledger"),
        &root.join("scratch"),
        &ReplayBootstrap::SnapshotArchive(proof.snapshot.clone()),
        shutdown.clone(),
        cursor,
        tracker,
        Some(verifier.clone()),
        output.clone(),
        Some(QUALIFICATION),
        None,
        None,
        None,
        None,
        Some(END),
        None,
        false,
        Some(&proof),
        epoch223_qualification::TailMode::Disabled,
    )
    .await?
    .completed()?;
    verifier.finish()?;
    require(
        !shutdown.load(Ordering::SeqCst)
            && result.historical_worker_executable_sha256 == Some(sha(WORKER_SHA)?),
        "epoch 170 final tail interrupted or replayed by another native worker",
    )?;
    let terminal = &result
        .historical_evidence
        .as_ref()
        .ok_or("missing epoch 170 native terminal checkpoint")?
        .terminal;
    require_terminal(
        terminal.slot,
        terminal.bank_hash,
        terminal.last_blockhash,
        terminal.slot_complete,
    )?;
    publish_historical_segment_manifest(EPOCH, QUALIFICATION, &output, &result)?;
    require_no_checksum(&output)?;
    info!(
        "epoch 170 private final suffix invocation {invocation} verified signed Bank at slot {END}"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn final_tail_has_only_its_private_entrypoint() {
        let mut args = ["170", ROOT, "--verify", "--epoch170-tail-plan=/run/final/plan",
            "--epoch170-tail-plan-sha256=82aa09e55c529b3ded13005210cbe5eaa75abb4829b6365e040669f35e8fea19"]
            .map(str::to_owned).to_vec();
        assert!(parse(&args).is_ok());
        args[1] = "/tmp/other".into();
        assert!(parse(&args).is_err());
        args[1] = ROOT.into();
        args.push("--root-checkpoint-cohort".into());
        assert!(parse(&args).is_err());
    }

    #[test]
    fn bootstrap_receipt_is_exactly_generation_bound() {
        let mut restored = SnapshotCustody {
            schema: "jetstreamer-bound-gcs-snapshot-restore-v1".into(),
            snapshot_slot: BOOT,
            generation: SNAPSHOT_GENERATION,
            versioned_uri: SNAPSHOT_URI.into(),
            script_sha256: RESTORE_TOOL_SHA.into(),
            file: SnapshotFile {
                size: SNAPSHOT_BYTES,
                sha256: PREFIX_SHA.into(),
                crc32c_base64: "vcl+tA==".into(),
                md5_base64: "P8GC2ShEi6AWeJgsbmopIQ==".into(),
            },
            remote_mutations: false,
            r2_mutations: false,
        };
        assert!(snapshot_digest(&restored).is_ok());
        restored.generation -= 1;
        assert!(snapshot_digest(&restored).is_err());
        restored.generation = SNAPSHOT_GENERATION;
        restored.file.crc32c_base64 = "wxN1AA==".into();
        assert!(snapshot_digest(&restored).is_err());
    }

    #[test]
    fn terminal_needs_both_exact_hashes_and_a_complete_final_slot() {
        let bank = END_BANK.parse::<Hash>().unwrap().to_bytes();
        let poh = END_POH.parse::<Hash>().unwrap().to_bytes();
        assert!(require_terminal(END, bank, poh, true).is_ok());
        assert!(require_terminal(END - 1, bank, poh, true).is_err());
        assert!(require_terminal(END, bank, poh, false).is_err());
        assert!(require_terminal(END, [0; 32], poh, true).is_err());
        assert!(require_terminal(END, bank, [0; 32], true).is_err());
    }
}
