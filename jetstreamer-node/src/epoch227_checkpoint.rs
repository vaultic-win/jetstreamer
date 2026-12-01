//! Private v1.6.25 replay from the retained epoch 227 bootstrap to its hourly checkpoint.

use std::{env, fs, os::unix::fs::MetadataExt, path::Path};

use jetstreamer_node::segment_manifest::sha256_hex_string;
use solana_hash::Hash;

use crate::{compatibility, historical, historical::HistoricalCheckpoint};

pub(crate) const CAPABILITY_ARG: &str = "--epoch227-98095759-capability";
const BOOTSTRAP: u64 = 98_063_464;
const FIRST_ARCHIVE_SLOT: u64 = 98_064_000;
const END: u64 = 98_095_759;
const ACCOUNTS_HASH: &str = "4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg";
const BLOCKHASH: &str = "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1";
const SNAPSHOT: &str = concat!(
    "/var/lib/jetstreamer/horizon-stage227-bootstrap-dcaafc6-v1/",
    "snapshot-98063464-4TaJaC5esCEWtHp5Fay2aMS9XjA1o9bwQthcvBeSyYbR.tar.zst"
);
const CHECKPOINTS: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-inputs-v1/epoch-hashes.txt";
const CHECKPOINT_CONTENT: &str = concat!(
    "snapshot-98063464-4TaJaC5esCEWtHp5Fay2aMS9XjA1o9bwQthcvBeSyYbR.tar.zst\n",
    "snapshot-98095759-4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg.tar.zst\n"
);
const EXPECTED_WORKER: Option<&str> = option_env!("JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256");

fn arguments() -> [String; 8] {
    [
        "227".into(),
        format!("{ROOT}/ledger"),
        "--verify".into(),
        format!("--qualification-end-slot={END}"),
        format!("--snapshot-archive={SNAPSHOT}"),
        format!("--epoch-hashes={CHECKPOINTS}"),
        format!("--horizon-output={ROOT}/output/epoch-227-through-{END}.jet"),
        format!("--replay-scratch={ROOT}/scratch"),
    ]
}

fn validate_arguments(args: &[String]) -> Result<(), String> {
    if args != arguments() {
        return Err(
            "epoch 227 checkpoint requires its exact private 98095759 replay command".into(),
        );
    }
    Ok(())
}

pub(crate) fn validate_launch(args: &[String]) -> Result<(), String> {
    validate_arguments(args)?;
    if !crate::env_truthy("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME")
        || crate::env_truthy("JETSTREAMER_LOAD_FROM_DIR")
        || env::var_os("JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR").is_some()
    {
        return Err("epoch 227 checkpoint requires the private candidate archive path".into());
    }
    verify_inputs()?;
    crate::epoch225_qualification::validate_filesystem(&Path::new(ROOT).join("ledger"))
}

fn verify_inputs() -> Result<(), String> {
    let snapshot = Path::new(SNAPSHOT);
    let checkpoints = Path::new(CHECKPOINTS);
    for (path, length) in [
        (snapshot, 10_261_480_487),
        (checkpoints, CHECKPOINT_CONTENT.len() as u64),
    ] {
        let metadata = fs::symlink_metadata(path).map_err(|error| error.to_string())?;
        if !metadata.is_file()
            || metadata.uid() != 0
            || metadata.mode() & 0o222 != 0
            || metadata.len() != length
            || path.canonicalize().map_err(|error| error.to_string())? != path
        {
            return Err(format!(
                "epoch 227 sealed input differs: {}",
                path.display()
            ));
        }
    }
    if fs::read_to_string(checkpoints).map_err(|error| error.to_string())? != CHECKPOINT_CONTENT {
        return Err("epoch 227 checkpoint names differ from the pinned inventory".into());
    }
    Ok(())
}

pub(crate) fn capability() -> Result<serde_json::Value, String> {
    verify_inputs()?;
    let route = compatibility::select_focused_qualification_runtime(BOOTSTRAP + 1..END + 1, true)?;
    crate::historical_worker_profile(route.descriptor)?;
    let name = route.descriptor.identity.name;
    let worker = route
        .descriptor
        .worker
        .as_ref()
        .ok_or("missing epoch 227 worker")?;
    if name != "solana-v1.6.25"
        || worker.environment_override != "JETSTREAMER_HISTORICAL_WORKER_V1_6_25"
    {
        return Err("epoch 227 checkpoint did not select its historical v1.6.25 route".into());
    }
    let executable =
        env::var_os(worker.environment_override).ok_or("missing pinned worker path")?;
    let executable = Path::new(&executable);
    let digest =
        historical::measure_executable_sha256(executable).map_err(|error| error.to_string())?;
    verify_worker(digest)?;
    Ok(serde_json::json!({
        "schema": "jetstreamer-private-epoch227-98095759-capability-v1",
        "epoch": 227, "runtime": name, "bootstrap_slot": BOOTSTRAP,
        "first_archive_slot": FIRST_ARCHIVE_SLOT, "terminal_slot": END,
        "terminal_accounts_hash": ACCOUNTS_HASH, "terminal_blockhash": BLOCKHASH,
        "worker_path": executable, "worker_sha256": sha256_hex_string(&digest),
        "argv": arguments(), "worker_started": false, "publication_authorized": false,
    }))
}

pub(crate) fn verify_worker(actual: [u8; 32]) -> Result<(), String> {
    if actual == [0; 32] || EXPECTED_WORKER != Some(sha256_hex_string(&actual).as_str()) {
        return Err("epoch 227 checkpoint requires its build-pinned historical worker".into());
    }
    Ok(())
}

pub(crate) fn verify_checkpoint(checkpoint: &HistoricalCheckpoint) -> Result<(), String> {
    if checkpoint.slot == END
        && (!checkpoint.slot_complete
            || Hash::new_from_array(checkpoint.accounts_hash).to_string() != ACCOUNTS_HASH
            || Hash::new_from_array(checkpoint.last_blockhash).to_string() != BLOCKHASH)
    {
        return Err(
            "epoch 227 checkpoint 98095759 differs from the canonical accounts or block hash"
                .into(),
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_exact_private_window_is_accepted() {
        let good = arguments();
        validate_arguments(&good).unwrap();
        for (index, value) in [
            (0, "227-228"),
            (2, "--no-verify"),
            (3, "--qualification-end-slot=98095760"),
            (5, "--epoch-hashes=/tmp/alternate"),
            (6, "--horizon-output=/home/ubuntu/horizon/epoch-227.jet"),
        ] {
            let mut changed = good.clone();
            changed[index] = value.into();
            assert!(validate_arguments(&changed).is_err(), "accepted {value}");
        }
        assert!(validate_arguments(&good[..7]).is_err());
    }
}
