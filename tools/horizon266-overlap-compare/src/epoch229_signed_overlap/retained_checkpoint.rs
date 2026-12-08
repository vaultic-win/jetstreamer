//! Check the 98,978,468 private archive against the verified 98,970,796 prefix.
use super::*;

const PREDECESSOR_LAST: u64 = 98_970_796;
const PREDECESSOR_INVOCATION: &str = "e57d6ed0b3f246e9ba0a734b0bbdf294";
const PREDECESSOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98966282-v1/output/epoch-229-98939267-98970796.jet";
const PREDECESSOR_PROOF: &str = "/var/lib/jetstreamer/horizon229-98970796-fourth-repair-private-verification-v1/verification.json";
const PREDECESSOR_SHA: &str = "f3d4af84faa200b03f90e52c46f3eb5157e038dcc6ad9d9768b088889d037adf";
const LAST: u64 = 98_978_468;
struct RetainedReplay {
    state: &'static str,
    unit: &'static str,
    invocation: &'static str,
    launch_sha: &'static str,
    archive: &'static str,
    result_schema: &'static str,
    signed_vote: Option<&'static str>,
}

const ORIGINAL: RetainedReplay = RetainedReplay {
    state: "/var/lib/jetstreamer/horizon229-98978468-retained-production-v1",
    unit: "horizon-qualify-229-hourly-98978468-retained-v1.service",
    invocation: "623d48d41c2048a48062020ae428c3b4",
    launch_sha: "9af8c0c4f770b06e35a135e9ffc788e6677b4ab5aa5b065ddbf18e670e07a225",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-retained-v1/output/epoch-229-98939267-98978468.jet",
    result_schema: "foundation-epoch229-98978468-private-retained-overlap-v1",
    signed_vote: None,
};

const BANK_98971814: RetainedReplay = RetainedReplay {
    state: "/var/lib/jetstreamer/horizon229-98971814-repair-production-v1",
    unit: "horizon-qualify-229-hourly-98978468-bank98971814-v1.service",
    invocation: "5bcf46e87f4846109ac447c0014d9208",
    launch_sha: "e20ae18197e82631782a4a4be1475d5d96cbd20d5878f23fcf8e2e80f2500fa9",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98971814-v1/output/epoch-229-98939267-98978468.jet",
    result_schema: "foundation-epoch229-98971814-private-retained-overlap-v1",
    signed_vote: Some("verified exact signed transaction 225 at slot 98971815"),
};

const TRACE: RetainedReplay = RetainedReplay {
    state: "/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1",
    unit: "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service",
    invocation: "f39d7f526fbd4eac9e1645fa4a9df383",
    launch_sha: "5ea62080061c590356387113fbfff8c68a4aac5c4474d7bdddc66f67186f543b",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1/output/epoch-229-98939267-98978468.jet",
    result_schema: "foundation-epoch229-98977566-trace-private-retained-overlap-v1",
    signed_vote: None,
};
const TRACE_VERIFICATION: &str = "/var/lib/jetstreamer/horizon229-98977566-trace-verification-v1";
const TRACE_VERIFIER: &str = "qa-foundation-229-98977566-private-verification-v1.service";

const ACCOUNTS: &str = "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU";
const BLOCKHASH: &str = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ";
const OVERLAP: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: PREDECESSOR_LAST,
    anchor: PREFIX.anchor,
    blockhash: "5XGTuYrwFqduLbHGUCEUmCvcwRYsvgx5srVuKZmwip2X",
    archive_cap: 136 << 30,
};

fn sealed_journal(
    replay: &RetainedReplay,
    reference: &Value,
    name: &str,
    limit: u64,
) -> Result<String> {
    let path = format!("{}/{name}", replay.state);
    ensure!(reference["path"] == path, "foreign epoch 229 journal");
    let sha = reference["sha256"].as_str().context("journal digest")?;
    Ok(String::from_utf8(bound_bytes(
        Path::new(&path),
        sha,
        limit,
        true,
    )?)?)
}

fn check_terminal(
    replay: &RetainedReplay,
    terminal: &Value,
    launch: &Value,
    launch_path: &str,
) -> Result<()> {
    ensure!(
        launch["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && launch["epoch"] == EPOCH
            && launch["unit"] == replay.unit
            && launch["invocation_id"] == replay.invocation
            && launch["bootstrap_slot"] == FIRST - 1
            && launch["first_replay_slot"] == FIRST
            && launch["terminal_slot"] == LAST
            && launch["canonical_epoch_publication_authorized"] == false
            && terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["invocation_id"] == replay.invocation
            && terminal["launch"] == json!({"path":launch_path,"sha256":replay.launch_sha})
            && terminal["exit_status"] == 0
            && terminal["guard_drained"] == true
            && terminal["producer"]["ActiveState"] == "inactive"
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["publication_authorized"] == false
            && terminal["private_output"]["path"] == replay.archive,
        "epoch 229 retained replay lacks its exact successful drained terminal"
    );
    Ok(())
}

fn check_checkpoint(journal: &str) -> Result<()> {
    let slot = format!("historical checkpoint slot={LAST} ");
    let checkpoint = format!("accounts_hash={ACCOUNTS} last_blockhash={BLOCKHASH} ");
    ensure!(
        journal.lines().any(|line| line.contains(&slot)
            && line.contains(&checkpoint)
            && line.contains(" complete=true ")),
        "epoch 229 terminal accounts hash or blockhash differs"
    );
    Ok(())
}

pub(crate) fn compare_98978468(terminal_sha: &str) -> Result<Value> {
    compare_retained(&ORIGINAL, terminal_sha)
}

pub(crate) fn compare_98971814(terminal_sha: &str) -> Result<Value> {
    compare_retained(&BANK_98971814, terminal_sha)
}

fn trace_receipt(state: &str, receipt: &Value, name: &str) -> Result<Value> {
    let path = format!("{state}/{name}");
    ensure!(receipt["path"] == path, "foreign epoch 229 {name}");
    bound_json(&path, receipt["sha256"].as_str().context("receipt digest")?)
}

pub(crate) fn compare_98977566_trace(terminal_sha: &str, drain_sha: &str) -> Result<Value> {
    let replay = &TRACE;
    let terminal = closed_terminal(replay, terminal_sha)?;
    let terminal_ref =
        json!({"path":format!("{}/terminal.json", replay.state),"sha256":terminal_sha});
    let drain_path = format!("{TRACE_VERIFICATION}/verified-drain.json");
    let drain = bound_json(&drain_path, drain_sha)?;
    let completion = trace_receipt(TRACE_VERIFICATION, &drain["completion"], "completion.json")?;
    let launch = trace_receipt(TRACE_VERIFICATION, &drain["launch"], "launch.json")?;
    let admission = trace_receipt(TRACE_VERIFICATION, &launch["admission"], "admission.json")?;
    check_trace_verification(
        &terminal_ref,
        &terminal,
        &drain,
        &completion,
        &launch,
        &admission,
    )?;
    let trace = &terminal["vote_boundary_trace"];
    sealed_journal(replay, trace, "vote-boundary-trace.log", 4 << 20)?;
    let mut result = compare_archives(replay, terminal_sha, &terminal)?;
    result["successor_verification"] = drain["completion"].clone();
    result["successor_verifier_drain"] = json!({"path":drain_path,"sha256":drain_sha});
    result["vote_boundary_trace"] = trace.clone();
    Ok(result)
}

fn check_trace_verification(
    terminal_ref: &Value,
    terminal: &Value,
    drain: &Value,
    completion: &Value,
    launch: &Value,
    admission: &Value,
) -> Result<()> {
    let closure = &admission["closure"];
    let archive = &completion["archive"];
    let output = &terminal["private_output"];
    ensure!(
        drain["producer_terminal"] == *terminal_ref
            && drain["full_poh_verified"] == true
            && drain["pid1_success"]
                .as_str()
                .is_some_and(|s| !s.is_empty())
            && drain["publication_authorized"] == false
            && completion["launch"] == drain["launch"]
            && completion["positions"] == LAST - FIRST + 1
            && completion["full_poh_verified"] == true
            && completion["publication_authorized"] == false
            && launch["owner"]["Id"] == TRACE_VERIFIER
            && launch["owner"]["InvocationID"]
                .as_str()
                .is_some_and(|s| !s.is_empty())
            && launch["publication_authorized"] == false
            && admission["publication_authorized"] == false
            && closure["terminal"] == *terminal_ref
            && closure["archive"] == *archive
            && archive["path"] == output["path"]
            && archive["sha256"] == output["sha256"]
            && archive["identity"]["bytes"] == terminal["output_bytes"],
        "epoch 229 trace lacks a matching drained full PoH receipt"
    );
    Ok(())
}

fn closed_terminal(replay: &RetainedReplay, terminal_sha: &str) -> Result<Value> {
    let terminal_path = format!("{}/terminal.json", replay.state);
    let launch_path = format!("{}/cadence-registration.json", replay.state);
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, replay.launch_sha)?;
    check_terminal(replay, &terminal, &launch, &launch_path)?;
    require_pid1_success(
        &terminal["pid1"],
        &format!("{}/pid1.jsonl", replay.state),
        replay.unit,
        replay.invocation,
    )?;
    check_checkpoint(&sealed_journal(
        replay,
        &terminal["terminal_journal_tail"],
        "worker.journal",
        2 << 20,
    )?)?;
    Ok(terminal)
}

fn compare_retained(replay: &RetainedReplay, terminal_sha: &str) -> Result<Value> {
    let terminal = closed_terminal(replay, terminal_sha)?;
    let boundary = sealed_journal(
        replay,
        &terminal["protected_repair_boundary"],
        "verified-repair-boundary.journal",
        JSON_LIMIT,
    )?;
    ensure!(
        boundary
            .lines()
            .any(|line| line.ends_with("verified exact signed transaction 71 at slot 98966283"))
            && boundary
                .lines()
                .any(|line| line.contains("historical checkpoint slot=98970796 ")
                    && line.contains(OVERLAP.blockhash))
            && replay
                .signed_vote
                .is_none_or(|vote| boundary.lines().any(|line| line.ends_with(vote))),
        "epoch 229 retained replay lacks the repaired vote and prior checkpoint"
    );
    let mut result = compare_archives(replay, terminal_sha, &terminal)?;
    result["protected_repair_boundary"] = terminal["protected_repair_boundary"].clone();
    Ok(result)
}

fn compare_archives(
    replay: &RetainedReplay,
    terminal_sha: &str,
    terminal: &Value,
) -> Result<Value> {
    let terminal_path = format!("{}/terminal.json", replay.state);
    let prior = bound_json(PREDECESSOR_PROOF, PREDECESSOR_SHA)?;
    let ready = &prior["ready"];
    let positions = PREDECESSOR_LAST - FIRST + 1;
    ensure!(
        prior["schema"] == "foundation-epoch229-fourth-repair-private-full-and-overlap-v1"
            && prior["epoch"] == EPOCH
            && prior["positions"] == positions
            && prior["publication_authorized"] == false
            && ready["first_slot"] == FIRST
            && ready["last_slot"] == PREDECESSOR_LAST
            && ready["replay_invocation"] == PREDECESSOR_INVOCATION
            && ready["publication_authorized"] == false,
        "epoch 229 predecessor lacks its exact full PoH and overlap proof"
    );
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let old = scope
            .spawn(|| OVERLAP.capture(PREDECESSOR_ARCHIVE, &ready["archive"], PREDECESSOR_LAST));
        let new = OVERLAP.capture(replay.archive, &terminal["private_output"], LAST);
        let old = old
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 229 prefix reader panicked"))??;
        Ok((old, new?))
    })?;
    let digest = normalized::compare("epoch 229 overlap through 98970796", &old, &new)?;
    Ok(json!({
        "schema":replay.result_schema,
        "epoch":EPOCH,"first_slot":FIRST,"last_slot":PREDECESSOR_LAST,"positions":positions,
        "terminal_overlap_blockhash":OVERLAP.blockhash,"normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":PREDECESSOR_PROOF,"sha256":PREDECESSOR_SHA},
        "predecessor_archive":ready["archive"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "successor_archive":terminal["private_output"],"successor_invocation":replay.invocation,
        "original_epoch_root_still_required":true,"publication_authorized":false,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn trace_verification_binds_the_successor_bytes_and_terminal() {
        let terminal_ref = json!({"path":"terminal.json","sha256":"terminal"});
        let artifact = json!({"path":TRACE.archive,"sha256":"archive"});
        let terminal = json!({"private_output":artifact,"output_bytes":42});
        let archive = json!({"path":TRACE.archive,"sha256":"archive","identity":{"bytes":42}});
        let launch_ref = json!({"path":"launch.json","sha256":"launch"});
        let launch = json!({
            "owner":{"Id":TRACE_VERIFIER,"InvocationID":"invocation"},
            "publication_authorized":false,
        });
        let drain = json!({
            "producer_terminal":terminal_ref,"launch":launch_ref,"pid1_success":"cursor",
            "full_poh_verified":true,"publication_authorized":false,
        });
        let admission = json!({
            "closure":{"terminal":terminal_ref,"archive":archive},"publication_authorized":false,
        });
        let completion = json!({
            "launch":launch_ref,"positions":LAST - FIRST + 1,"archive":archive,
            "full_poh_verified":true,"publication_authorized":false,
        });
        let check = |terminal: &Value, completion: &Value, drain: &Value| {
            check_trace_verification(
                &terminal_ref,
                terminal,
                drain,
                completion,
                &launch,
                &admission,
            )
        };
        assert!(check(&terminal, &completion, &drain).is_ok());

        let mut foreign = drain.clone();
        foreign["producer_terminal"]["sha256"] = json!("foreign");
        assert!(check(&terminal, &completion, &foreign).is_err());
        foreign = drain.clone();
        foreign["pid1_success"] = Value::Null;
        assert!(check(&terminal, &completion, &foreign).is_err());

        let mut incomplete = completion.clone();
        incomplete["positions"] = json!(LAST - FIRST);
        assert!(check(&terminal, &incomplete, &drain).is_err());
        let mut changed = terminal.clone();
        changed["private_output"]["sha256"] = json!("different archive");
        assert!(check(&changed, &completion, &drain).is_err());
    }

    #[test]
    fn terminal_checkpoint_requires_a_single_complete_matching_record() {
        let prefix = format!("historical checkpoint slot={LAST} bank_hash=bank");
        let accounts = format!("accounts_hash={ACCOUNTS} last_blockhash={BLOCKHASH}");
        assert!(check_checkpoint(&format!("{prefix} {accounts} complete=true x")).is_ok());
        assert!(check_checkpoint(&format!("{prefix} {accounts} complete=false x")).is_err());
        assert!(check_checkpoint(&format!("{prefix}\n{accounts} complete=true x")).is_err());
        assert!(
            check_checkpoint(&format!(
                "historical checkpoint slot={PREDECESSOR_LAST} {accounts} complete=true x"
            ))
            .is_err()
        );
    }
}
