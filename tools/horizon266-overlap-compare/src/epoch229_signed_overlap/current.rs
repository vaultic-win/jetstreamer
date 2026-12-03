//! Bind the third epoch 229 repair to the signed vote and fully verified prefix.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon229-98965860-repair-production-v1";
const UNIT: &str = "horizon-qualify-229-hourly-98970796-bank98965860-v1.service";
const INVOCATION: &str = "6b1a0c9ef6bb4358a9cf1bdce37829bf";
const LAUNCH_SHA: &str = "f4eef36480f2479a277c6e33e377b9b6fef7d4b5c1c9eaf24d8ec2b02fe1bb80";
const LAST: u64 = 98_970_796;
const CHILD: u64 = 98_965_861;
const BANK: &str = "Z9LrNHSfyrZyhWwBakQSFkFkCPYqkvgTrdrftAF8vAK";
const SIGNATURE: &str =
    "276N9N6icCPpX65SxLnHHstTsgKLW74dfBbz9KSm4rLe8zF49fuaSjWy5PRBprQ5QH2oq4LG8kqtRQ72ThV865SN";
const WITNESS: &str =
    "/home/ubuntu/.jetstreamer-private/epoch229-98965861-finalized.rbT5MwmP/signed-witness.json";
const WITNESS_SHA: &str = "249a34c9c7a194dd53ce336e8c325402cb7c6996de42f12fafd078f8693882a6";
const PRIOR_PROOF: &str = "/var/lib/jetstreamer/horizon229-98962939-second-repair-private-verification-v1/verification.json";
const PRIOR_PROOF_SHA: &str = "592690ffb8f8f7bd010339b3455da3958c48fc8cad2f0417ff573eeaf0a05d86";
const PRIOR_READY: &str = "/var/lib/jetstreamer/horizon229-98962939-second-repair-private-verification-v1/terminal-ready.json";
const PRIOR_READY_SHA: &str = "0e3cf951425a58b80114a748fd392350113120f90dae776b8e9ff4572e7bf134";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98965860-v1/output/epoch-229-98939267-98970796.jet";

const VERIFIED_PREFIX: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: REPAIR_LAST,
    anchor: PREFIX.anchor,
    blockhash: "6B3uiHHWqRRomCtCWGNgnt7fEZ6rz3mCsfyciMvNVtCY",
    archive_cap: PREFIX.archive_cap,
};

fn read_boundary(digest: &str, launch: &Value, launch_ref: &Value) -> Result<Value> {
    let path = format!("{STATE}/signed-bank-through-{CHILD}.json");
    let boundary = bound_json(&path, digest)?;
    let witness: Value = serde_json::from_slice(&bound_bytes(
        Path::new(WITNESS),
        WITNESS_SHA,
        4 << 20,
        false,
    )?)?;
    let vote = &witness["mismatch"];
    ensure!(
        boundary["schema"] == "foundation-epoch229-98965861-protected-repair-boundary-v1"
            && boundary["epoch"] == EPOCH
            && boundary["launch"] == *launch_ref
            && boundary["invocation_id"] == INVOCATION
            && boundary["publication_authorized"] == false
            && boundary["witness"] == json!({"path":WITNESS,"sha256":WITNESS_SHA})
            && boundary["vote_slot"] == CHILD
            && boundary["parent_bank_hash"] == BANK
            && boundary["signature"] == SIGNATURE
            && vote["block_slot"] == CHILD
            && vote["voted_slot"] == CHILD - 1
            && vote["entry"] == 254
            && vote["transaction"] == 286
            && vote["signature"] == SIGNATURE
            && vote["signed_bank_hash"] == BANK,
        "epoch 229 repair boundary does not match the sealed signed vote"
    );
    let rows = boundary["records"]
        .as_array()
        .context("boundary journal records")?;
    let worker = check_messages(rows, &launch["main_pid"])?;
    let guard_path = Path::new(boundary["guard"]["path"].as_str().context("guard path")?);
    let guard_dir = Path::new(STATE).join("guard-receipts");
    ensure!(
        guard_path.parent() == Some(guard_dir.as_path()),
        "foreign epoch 229 guard sample"
    );
    let info = guard_path.symlink_metadata()?;
    ensure!(
        info.uid() == 0 && info.mode() & 0o022 == 0,
        "guard custody differs"
    );
    let guard_sha = boundary["guard"]["sha256"]
        .as_str()
        .context("guard digest")?;
    let guard: Value =
        serde_json::from_slice(&bound_bytes(guard_path, guard_sha, JSON_LIMIT, false)?)?;
    let vote_time = rows[2]["__REALTIME_TIMESTAMP"]
        .as_str()
        .context("vote timestamp")?
        .parse::<u64>()?;
    let guard_time = guard["recorded_unix_seconds"]
        .as_u64()
        .context("guard timestamp")?;
    ensure!(
        guard["producer_invocation_id"] == INVOCATION
            && guard["plan_sha256"] == launch["guard_plan"]["sha256"]
            && guard["producer"]["pid"] == launch["main_pid"]
            && guard["producer"]["active"] == "active"
            && guard_time.abs_diff(vote_time / 1_000_000) <= 30
            && guard["workers"]
                .as_array()
                .is_some_and(|rows| rows.iter().any(|row| row[0] == worker))
            && [
                "trip_reason",
                "root_physical_observation_error",
                "worker_observation_error"
            ]
            .into_iter()
            .all(|key| guard.get(key).is_some_and(Value::is_null)),
        "epoch 229 signed vote is missing the matching protective sample"
    );
    Ok(json!({"path":path,"sha256":digest}))
}

fn check_messages(rows: &[Value], producer: &Value) -> Result<u64> {
    let producer = producer
        .as_u64()
        .context("epoch 229 producer PID")?
        .to_string();
    let prior = "8yD4J9jZTZGhtXAjjvTWrL1w8UiaWxbhq7hr5wsGwu1m";
    let hashes = format!(
        "epoch229_slot_hashes child={CHILD} prior_slot={} prior_hash=Some({prior}) parent_slot={} parent_hash=Some({BANK})",
        CHILD - 2,
        CHILD - 1,
    );
    let checkpoint = format!("historical checkpoint slot={} bank_hash={BANK} ", CHILD - 1);
    let vote = format!("epoch 229 verified exact signed transaction 286 at slot {CHILD}");
    ensure!(
        rows.len() == 3
            && rows
                .iter()
                .all(|row| row["_SYSTEMD_UNIT"] == UNIT
                    && row["_SYSTEMD_INVOCATION_ID"] == INVOCATION)
            && rows[0]["_PID"] == producer
            && rows[2]["_PID"] == producer
            && rows[0]["MESSAGE"]
                .as_str()
                .is_some_and(|line| line.contains(&checkpoint) && line.contains(" complete=true "))
            && rows[1]["MESSAGE"] == hashes
            && rows[2]["MESSAGE"]
                .as_str()
                .is_some_and(|line| line.ends_with(&vote)),
        "epoch 229 signed vote, parent Bank, or SlotHashes record differs"
    );
    let worker = rows[1]["_PID"].as_str().context("SlotHashes worker PID")?;
    ensure!(
        worker != producer,
        "SlotHashes did not come from the historical worker"
    );
    Ok(worker.parse()?)
}

pub(in super::super) fn compare_current_repair(
    terminal_sha: &str,
    boundary_sha: &str,
) -> Result<Value> {
    let terminal_path = format!("{STATE}/terminal.json");
    let launch_path = format!("{STATE}/cadence-registration.json");
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, LAUNCH_SHA)?;
    let launch_ref = json!({"path":launch_path,"sha256":LAUNCH_SHA});
    ensure!(
        terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["launch"] == launch_ref
            && terminal["invocation_id"] == INVOCATION
            && terminal["exit_status"] == 0
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["guard_drained"] == true
            && terminal["producer"]["ActiveState"] == "inactive"
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["publication_authorized"] == false
            && launch["unit"] == UNIT
            && launch["epoch"] == EPOCH
            && launch["invocation_id"] == INVOCATION
            && launch["first_replay_slot"] == FIRST
            && launch["terminal_slot"] == LAST
            && launch["canonical_epoch_publication_authorized"] == false,
        "epoch 229 third repair lacks its exact successful drained terminal"
    );
    require_pid1_success(
        &terminal["pid1"],
        &format!("{STATE}/pid1.jsonl"),
        UNIT,
        INVOCATION,
    )?;
    let boundary = read_boundary(boundary_sha, &launch, &launch_ref)?;
    let prior = bound_json(PRIOR_PROOF, PRIOR_PROOF_SHA)?;
    let ready = bound_json(PRIOR_READY, PRIOR_READY_SHA)?;
    let positions = REPAIR_LAST - FIRST + 1;
    ensure!(
        prior["schema"] == "foundation-epoch229-second-repair-private-full-and-overlap-v1"
            && prior["epoch"] == EPOCH
            && prior["slots"] == json!([FIRST, REPAIR_LAST])
            && prior["positions"] == positions
            && prior["publication_authorized"] == false
            && prior["terminal_ready"] == json!({"path":PRIOR_READY,"sha256":PRIOR_READY_SHA})
            && prior["archive"] == ready["archive"]
            && ready["replay_invocation"] == REPAIR_INVOCATION,
        "epoch 229 previous archive lacks the full private verification"
    );
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let previous =
            scope.spawn(|| VERIFIED_PREFIX.capture(REPAIR_ARCHIVE, &prior["archive"], REPAIR_LAST));
        let current = VERIFIED_PREFIX.capture(ARCHIVE, &terminal["private_output"], LAST);
        let previous = previous
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 229 prefix reader panicked"))??;
        Ok((previous, current?))
    })?;
    let digest = normalized::compare("epoch 229 third repair retained overlap", &old, &new)?;
    Ok(json!({
        "schema":"foundation-epoch229-98970796-third-repair-retained-overlap-v1",
        "epoch":EPOCH,"first_slot":FIRST,"last_slot":REPAIR_LAST,"positions":positions,
        "terminal_overlap_blockhash":VERIFIED_PREFIX.blockhash,"normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":PRIOR_PROOF,"sha256":PRIOR_PROOF_SHA},
        "predecessor_archive":prior["archive"],"successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "successor_archive":terminal["private_output"],"protected_signed_vote":boundary,
        "successor_invocation":INVOCATION,"original_epoch_root_still_required":true,"publication_authorized":false,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_distinct_producer_and_worker_with_exact_repair_messages() -> Result<()> {
        let mut rows = [
            ("100", format!("historical checkpoint slot=98965860 bank_hash={BANK} accounts_hash=test complete=true writes=0")),
            ("101", format!("epoch229_slot_hashes child=98965861 prior_slot=98965859 prior_hash=Some(8yD4J9jZTZGhtXAjjvTWrL1w8UiaWxbhq7hr5wsGwu1m) parent_slot=98965860 parent_hash=Some({BANK})")),
            ("100", "epoch 229 verified exact signed transaction 286 at slot 98965861".to_owned()),
        ].map(|(pid, line)| json!({"_PID":pid,"_SYSTEMD_UNIT":UNIT,"_SYSTEMD_INVOCATION_ID":INVOCATION,"MESSAGE":line}));
        assert_eq!(check_messages(&rows, &json!(100))?, 101);
        rows[1]["_PID"] = json!("100");
        assert!(check_messages(&rows, &json!(100)).is_err());
        rows[1]["_PID"] = json!("101");
        rows[2]["_SYSTEMD_INVOCATION_ID"] = json!(REPAIR_INVOCATION);
        assert!(check_messages(&rows, &json!(100)).is_err());
        Ok(())
    }
}
