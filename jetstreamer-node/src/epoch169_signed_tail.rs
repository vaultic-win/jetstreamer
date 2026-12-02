//! Record the final private epoch 169 suffix from its independently verified cut.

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

const EPOCH: u64 = 169;
const BOOT: u64 = 73_437_750;
const END: u64 = 73_439_999;
const PREFIX_FIRST: u64 = 73_430_872;
const PREFIX_BYTES: u64 = 1_923_636_392;
const PREFIX_SHA: &str = "c381f3ca0189edb434eb2e399496861570eb088b22040047b917434b59bd441a";
const PREFIX_MANIFEST_SHA: &str =
    "7c1faa8b8299913edf25122bc6299b30f14ccaea1d7086bb4d58f935759dfe71";
const PREFIX_RECEIPT_SHA: &str = "17f4b4045f9a8f89fcb49c26b6430c2cd510fdaaa2dcf4aaa534e91c7db71ee1";
const BOOT_ACCOUNTS: &str = "3Mm57MKwtFi66tzvXnFqDx52i3gjhKGRKNvtD3b7VWcK";
const SNAPSHOT: &str = "snapshot-73437750-3Mm57MKwtFi66tzvXnFqDx52i3gjhKGRKNvtD3b7VWcK.tar.zst";
const SNAPSHOT_BYTES: u64 = 2_147_539_225;
const SNAPSHOT_SHA: &str = "c4a28ef40b97a9417f454420794493649c5100175e84a258046bcf2ce3c0898e";
const WORKER: &str = "/usr/local/lib/jetstreamer/horizon-independent169-singleton-package-20261109-v1/jetstreamer-historical-worker-v1-5-6";
const WORKER_SHA: &str = "cf5fa883df75b23de82af52dc0e90c013f8e83397b445027e510a1137decc819";
const VOTE_SHA: &str = "52deb7eb9a4a5f63761652d266ee883802fddbf3026cb93569b6fd25c8009887";
const END_BANK: &str = "6FaCX2TondsZRkJAH9HWdhsGhAC7dqguNSuTdL9DUUpM";
const END_POH: &str = "Hc5y2jk8Qtn2MPGvLg3ttWbq5F4ZpU2pDTSxJcJKceQw";
const ROOT: &str = "/home/sol/.jetstreamer-private/epoch169-signed-final-tail-20261202-v1";
const UNIT: &str = "horizon-qualify-169-signed-final-tail-20261202-v1.service";
const PLAN_SCHEMA: &str = "horizon-169-private-signed-final-tail-plan-v1";
const OUTPUT: &str = "epoch-169.signed-final-tail.jet";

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
    minimum_free_bytes: u64,
}

#[derive(Deserialize)]
struct Endpoint {
    slot: u64,
    bank_hash: String,
    last_blockhash: String,
}

pub(super) fn parse(args: &[String]) -> Result<Evidence, String> {
    let [epoch, root, verify, plan, digest] = args else {
        return Err(
            "expected 169 PRIVATE_ROOT --verify and the exact signed-tail plan and digest".into(),
        );
    };
    let path = PathBuf::from(
        plan.strip_prefix("--epoch169-tail-plan=")
            .ok_or("missing epoch 169 final-tail plan")?,
    );
    let digest = digest
        .strip_prefix("--epoch169-tail-plan-sha256=")
        .ok_or("missing epoch 169 final-tail plan digest")?;
    require(
        epoch == "169"
            && root == ROOT
            && verify == "--verify"
            && path.is_absolute()
            && sha(digest)? != [0; 32],
        "unexpected epoch 169 final-tail command",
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
        "epoch 169 final checkpoint differs from the independently authenticated Bank or PoH hash",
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
        "different epoch 169 terminal receipt",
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
            "retained epoch 169 manifest changed",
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
            && verified.archive_sha256 == sha(PREFIX_SHA)?
            && verified.worker_executable_sha256 == sha(WORKER_SHA)?
            && verified.runtime.runtime_profile == "solana-v1.5.6"
            && verified.runtime.genesis_hash == compatibility::MAINNET_GENESIS_HASH,
        "retained epoch 169 prefix differs from its accepted archive and terminal",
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
            "epoch 169 restart crossed its exact private replay interval",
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
            "different epoch 169 native worker, tick geometry, or local write cursor",
        )?;
        checkpoint_matches(&self.prefix_terminal, &current)?;
        info!("verified epoch 169's restored checkpoint at slot {BOOT} before accepting entries");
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
        "invalid epoch 169 private signed-tail plan or environment",
    )?;
    require(
        plan.signed_endpoint.sha256 == VOTE_SHA,
        "different signed epoch 169 endpoint receipt",
    )?;
    let signed: Endpoint = serde_json::from_slice(&sealed_bytes(&plan.signed_endpoint, 1 << 20)?)
        .map_err(|err| err.to_string())?;
    require(
        (
            signed.slot,
            signed.bank_hash.as_str(),
            signed.last_blockhash.as_str(),
        ) == (END, END_BANK, END_POH),
        "unexpected finalized epoch 169 Bank endpoint",
    )?;
    let snapshot = root.join("retained").join(SNAPSHOT);
    require_retained_input(&snapshot, SNAPSHOT_BYTES)?;
    require(
        configured_historical_worker_executable(&compatibility::SOLANA_V1_5_6_RUNTIME)?
            == Path::new(WORKER),
        "different sealed historical worker for epoch 169",
    )?;
    let proof = Restart {
        prefix_terminal: read_prefix(root, &plan.predecessor)?,
        snapshot,
        snapshot_sha: sha(SNAPSHOT_SHA)?,
    };
    require(
        !shutdown.load(Ordering::SeqCst) && available_bytes(root)? >= plan.minimum_free_bytes,
        "epoch 169 interrupted or capacity changed during prefix validation",
    )?;

    let output = root.join("ledger").join(OUTPUT);
    require_no_checksum(&output)?;
    let manifest = output.with_extension("jet.segment.json");
    require(
        [&output, &manifest].into_iter().all(|path| {
            fs::symlink_metadata(path).is_err_and(|err| err.kind() == std::io::ErrorKind::NotFound)
        }),
        "epoch 169 final tail requires empty archive and manifest paths",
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
        "epoch 169 final tail interrupted or replayed by another native worker",
    )?;
    let terminal = &result
        .historical_evidence
        .as_ref()
        .ok_or("missing epoch 169 native terminal checkpoint")?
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
        "epoch 169 private final suffix invocation {invocation} verified signed Bank at slot {END}"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn final_tail_has_only_its_private_entrypoint() {
        let mut args = ["169", ROOT, "--verify", "--epoch169-tail-plan=/run/final/plan",
            "--epoch169-tail-plan-sha256=52deb7eb9a4a5f63761652d266ee883802fddbf3026cb93569b6fd25c8009887"]
            .map(str::to_owned).to_vec();
        assert!(parse(&args).is_ok());
        args[1] = "/tmp/other".into();
        assert!(parse(&args).is_err());
        args[1] = ROOT.into();
        args.push("--root-checkpoint-cohort".into());
        assert!(parse(&args).is_err());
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
