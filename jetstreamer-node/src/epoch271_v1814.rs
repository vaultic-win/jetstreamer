//! Private comparison of the epoch 271 boundary with the snapshot producer runtime.
use crate::compatibility::{
    EPOCH271_V1814_BOOTSTRAP as BOOTSTRAP, EPOCH271_V1814_OUTPUT_START as OUTPUT_START,
    EPOCH271_V1814_TERMINAL as TERMINAL,
};
use crate::{BankHashExpectation, QualificationPlan, require_existing_private_directory};
use std::{collections::BTreeMap, path::Path};

const BOOTSTRAP_HASH: &str = "EifesC7yYAkAU5AmJHXCh2oz7jjVo3SEzntLSsCYep8k";
const TERMINAL_HASH: &str = "3nLkvBtttXLPHijHcqJsxCXjB8Vs59GjAwvpMv4cE1jA";
const OUTPUT: &str = "epoch-271-v1-8-14-diagnostic.jet";

pub(crate) fn validate_entrypoint(args: &[String]) -> Result<(), String> {
    if matches!(args, [help] if matches!(help.as_str(), "-h" | "--help")) {
        return Ok(());
    }
    let [epoch, ledger, options @ ..] = args else {
        return Err("the epoch 271 v1.8.14 diagnostic requires an epoch and ledger".into());
    };
    if epoch != "271" || !Path::new(ledger).is_absolute() {
        return Err("the v1.8.14 diagnostic requires epoch 271 and an absolute ledger path".into());
    }

    let mut supplied = [false; 6];
    for option in options {
        let index = match option.split_once('=') {
            None if option == "--verify" => 0,
            Some(("--qualification-end-slot", "117081376")) => 1,
            Some(("--snapshot-archive", path)) if Path::new(path).is_absolute() => 2,
            Some(("--epoch-hashes", path)) if Path::new(path).is_absolute() => 3,
            Some(("--horizon-output", path)) if Path::new(path).is_absolute() => 4,
            Some(("--replay-scratch", path)) if Path::new(path).is_absolute() => 5,
            _ => return Err(format!("unsupported epoch 271 v1.8.14 argument {option}")),
        };
        if std::mem::replace(&mut supplied[index], true) {
            return Err("duplicate epoch 271 v1.8.14 option".into());
        }
    }
    if !supplied.into_iter().all(|present| present) {
        return Err("the epoch 271 v1.8.14 diagnostic requires its exact verified window, explicit checkpoints, private output and scratch".into());
    }
    Ok(())
}

pub(crate) fn validate_launch(
    qualification: Option<QualificationPlan>,
    ledger: &Path,
    output: Option<&Path>,
    scratch: Option<&Path>,
) -> Result<QualificationPlan, String> {
    let plan = qualification.ok_or("the epoch 271 diagnostic requires a qualification span")?;
    let scratch = scratch.ok_or("the epoch 271 diagnostic requires private scratch")?;
    if output != Some(ledger.join(OUTPUT).as_path()) || scratch == ledger {
        return Err(
            "the epoch 271 diagnostic requires its named private output and separate scratch"
                .into(),
        );
    }
    for directory in [ledger, scratch] {
        require_existing_private_directory(directory)?;
        if directory
            .canonicalize()
            .map_err(|error| error.to_string())?
            != directory
        {
            return Err(format!(
                "private directory must be canonical: {}",
                directory.display()
            ));
        }
    }
    Ok(plan)
}

pub(crate) fn validate_expectations(
    plan: QualificationPlan,
    expected: &BTreeMap<u64, BankHashExpectation>,
) -> Result<(), String> {
    if plan.epoch != 271
        || plan.bootstrap_slot != BOOTSTRAP
        || plan.replay_start != BOOTSTRAP + 1
        || plan.output_runtime_range() != (OUTPUT_START..TERMINAL + 1)
    {
        return Err(
            "the epoch 271 diagnostic requires the exact cold bootstrap and replay window".into(),
        );
    }
    for (slot, hash) in [(BOOTSTRAP, BOOTSTRAP_HASH), (TERMINAL, TERMINAL_HASH)] {
        let expectation =
            BankHashExpectation::LegacyAccountsHash(hash.parse().expect("fixed accounts hash"));
        if expected.get(&slot) != Some(&expectation) {
            return Err(format!(
                "the epoch 271 accounts checkpoint at slot {slot} differs from the pinned hash"
            ));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::compatibility;

    #[test]
    fn only_the_exact_private_span_selects_the_upstream_worker() {
        let span = OUTPUT_START..TERMINAL + 1;
        let selected = compatibility::select_focused_qualification_runtime_with_snapshot_warmup(
            BOOTSTRAP + 1,
            span.clone(),
            true,
        )
        .unwrap();
        assert_eq!(selected.descriptor.identity.name, "solana-v1.8.14");
        assert_eq!(
            compatibility::select_runtime(span.clone(), true)
                .unwrap()
                .descriptor
                .identity
                .name,
            "solana-v1.8.11"
        );
        assert!(
            compatibility::select_focused_qualification_runtime_with_snapshot_warmup(
                BOOTSTRAP + 2,
                span.clone(),
                true,
            )
            .is_err()
        );
        assert!(compatibility::select_focused_qualification_runtime(span, false).is_err());
    }

    #[test]
    fn rejects_ordinary_replay_and_unbounded_recovery() {
        let mut args = [
            "271",
            "/ledger",
            "--verify",
            "--qualification-end-slot=117081376",
            "--snapshot-archive=/snapshot",
            "--epoch-hashes=/hashes",
            "--horizon-output=/ledger/archive",
            "--replay-scratch=/scratch",
        ]
        .map(str::to_owned)
        .to_vec();
        assert!(validate_entrypoint(&args).is_ok());
        assert!(validate_entrypoint(&args[..2]).is_err());
        args.push("--recover-staged-only".into());
        assert!(validate_entrypoint(&args).is_err());
        args.pop();
        args[3] = "--qualification-end-slot=117081377".into();
        assert!(validate_entrypoint(&args).is_err());
    }
}
