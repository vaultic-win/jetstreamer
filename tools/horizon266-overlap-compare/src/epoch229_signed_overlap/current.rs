//! Bind each epoch 229 repair to its signed vote and fully verified prefix.
use super::*;

struct Repair {
    state: &'static str,
    unit: &'static str,
    invocation: &'static str,
    launch_sha: &'static str,
    bank: &'static str,
    signature: &'static str,
    witness: &'static str,
    witness_sha: &'static str,
    archive: &'static str,
    child: u64,
    prior_bank: &'static str,
    parent_poh: Option<&'static str>,
    entry: u64,
    transaction: u64,
    label: &'static str,
}

const THIRD: Repair = Repair {
    state: "/var/lib/jetstreamer/horizon229-98965860-repair-production-v1",
    unit: "horizon-qualify-229-hourly-98970796-bank98965860-v1.service",
    invocation: "6b1a0c9ef6bb4358a9cf1bdce37829bf",
    launch_sha: "f4eef36480f2479a277c6e33e377b9b6fef7d4b5c1c9eaf24d8ec2b02fe1bb80",
    bank: "Z9LrNHSfyrZyhWwBakQSFkFkCPYqkvgTrdrftAF8vAK",
    signature: "276N9N6icCPpX65SxLnHHstTsgKLW74dfBbz9KSm4rLe8zF49fuaSjWy5PRBprQ5QH2oq4LG8kqtRQ72ThV865SN",
    witness: "/home/ubuntu/.jetstreamer-private/epoch229-98965861-finalized.rbT5MwmP/signed-witness.json",
    witness_sha: "249a34c9c7a194dd53ce336e8c325402cb7c6996de42f12fafd078f8693882a6",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98965860-v1/output/epoch-229-98939267-98970796.jet",
    child: 98965861,
    prior_bank: "8yD4J9jZTZGhtXAjjvTWrL1w8UiaWxbhq7hr5wsGwu1m",
    parent_poh: None,
    entry: 254,
    transaction: 286,
    label: "third",
};

const FOURTH: Repair = Repair {
    state: "/var/lib/jetstreamer/horizon229-98966282-repair-production-v1",
    unit: "horizon-qualify-229-hourly-98970796-bank98966282-v1.service",
    invocation: "e57d6ed0b3f246e9ba0a734b0bbdf294",
    launch_sha: "8b864d7b815547eb869b45616d42af20e54a1ed2c81accc77ae0af87850bc45f",
    bank: "9kfe9yVJaKtgC7HK2sqMf1fFQ4KZbCYEQ55iHJzQt7Ts",
    signature: "3eTpHmoR3BHxtH2QsT9kX37Zat9c3XQa5DWSJsm8yrrNo9guAWzJoYBiTriXtcp82xoC2YSpkmKHm3QKyAEb95bC",
    witness: "/var/lib/jetstreamer/horizon229-98966282-repair-source-v1/signed-witness.json",
    witness_sha: "3ec5602999fac858c158399de7338a60730fc579ab56dcc9894ac84b8608a290",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98966282-v1/output/epoch-229-98939267-98970796.jet",
    child: 98966283,
    prior_bank: "CJ8pmXm3nwDeFY7Wj73hRXrJJinnzr68qUkaj4UG5SGz",
    parent_poh: Some("CeDNkkpgFz8WmoK6NN3CkUSyNeWLSwXLtb9TYnWtjaHg"),
    entry: 78,
    transaction: 71,
    label: "fourth",
};

const LAST: u64 = 98_970_796;
const PRIOR_PROOF: &str = "/var/lib/jetstreamer/horizon229-98962939-second-repair-private-verification-v1/verification.json";
const PRIOR_PROOF_SHA: &str = "592690ffb8f8f7bd010339b3455da3958c48fc8cad2f0417ff573eeaf0a05d86";
const PRIOR_READY: &str = "/var/lib/jetstreamer/horizon229-98962939-second-repair-private-verification-v1/terminal-ready.json";
const PRIOR_READY_SHA: &str = "0e3cf951425a58b80114a748fd392350113120f90dae776b8e9ff4572e7bf134";

const VERIFIED_PREFIX: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: REPAIR_LAST,
    anchor: PREFIX.anchor,
    blockhash: "6B3uiHHWqRRomCtCWGNgnt7fEZ6rz3mCsfyciMvNVtCY",
    archive_cap: PREFIX.archive_cap,
};

fn read_boundary(
    repair: &Repair,
    digest: &str,
    launch: &Value,
    launch_ref: &Value,
) -> Result<Value> {
    let path = format!("{}/signed-bank-through-{}.json", repair.state, repair.child);
    let boundary = bound_json(&path, digest)?;
    let witness: Value = serde_json::from_slice(&bound_bytes(
        Path::new(repair.witness),
        repair.witness_sha,
        4 << 20,
        false,
    )?)?;
    let vote = &witness["mismatch"];
    ensure!(
        boundary["schema"]
            == format!(
                "foundation-epoch229-{}-protected-repair-boundary-v1",
                repair.child
            )
            && boundary["epoch"] == EPOCH
            && boundary["launch"] == *launch_ref
            && boundary["invocation_id"] == repair.invocation
            && boundary["publication_authorized"] == false
            && boundary["witness"] == json!({"path":repair.witness,"sha256":repair.witness_sha})
            && boundary["vote_slot"] == repair.child
            && boundary["parent_bank_hash"] == repair.bank
            && boundary["signature"] == repair.signature
            && vote["block_slot"] == repair.child
            && vote["voted_slot"] == repair.child - 1
            && vote["entry"] == repair.entry
            && vote["transaction"] == repair.transaction
            && vote["signature"] == repair.signature
            && vote["signed_bank_hash"] == repair.bank,
        "epoch 229 repair boundary does not match the sealed signed vote"
    );
    let rows = boundary["records"]
        .as_array()
        .context("boundary journal records")?;
    let worker = check_messages(repair, rows, &launch["main_pid"])?;
    let guard_path = Path::new(boundary["guard"]["path"].as_str().context("guard path")?);
    let guard_dir = Path::new(repair.state).join("guard-receipts");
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
    let vote_time = rows.last().context("missing vote")?["__REALTIME_TIMESTAMP"]
        .as_str()
        .context("vote timestamp")?
        .parse::<u64>()?;
    let guard_time = guard["recorded_unix_seconds"]
        .as_u64()
        .context("guard timestamp")?;
    ensure!(
        guard["producer_invocation_id"] == repair.invocation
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

fn check_messages(repair: &Repair, rows: &[Value], producer: &Value) -> Result<u64> {
    let producer = producer
        .as_u64()
        .context("epoch 229 producer PID")?
        .to_string();
    let child = repair.child;
    let hashes = format!(
        "epoch229_slot_hashes child={child} prior_slot={} prior_hash=Some({}) parent_slot={} parent_hash=Some({})",
        child - 2,
        repair.prior_bank,
        child - 1,
        repair.bank,
    );
    let checkpoint = format!(
        "historical checkpoint slot={} bank_hash={} ",
        child - 1,
        repair.bank
    );
    let vote = format!(
        "epoch 229 verified exact signed transaction {} at slot {child}",
        repair.transaction
    );
    ensure!(
        rows.iter().all(|row| row["_SYSTEMD_UNIT"] == repair.unit
            && row["_SYSTEMD_INVOCATION_ID"] == repair.invocation),
        "epoch 229 boundary has a foreign invocation"
    );
    let (expected_poh, steps) = if let Some(poh) = repair.parent_poh {
        let (prior, steps) = rows
            .split_first()
            .context("missing prior Bank checkpoint")?;
        ensure!(
            prior["_PID"] == producer
                && prior["MESSAGE"]
                    .as_str()
                    .is_some_and(|line| line.contains(&format!(
                        "historical checkpoint slot={} bank_hash={} ",
                        child - 2,
                        repair.prior_bank
                    )) && line.contains(" complete=true ")),
            "epoch 229 preceding signed Bank differs"
        );
        (Some(format!("last_blockhash={poh} ")), steps)
    } else {
        (None, rows)
    };
    let [bank, slot_hashes, vote_record] = steps else {
        anyhow::bail!("epoch 229 boundary lacks its exact Bank, SlotHashes and vote records");
    };
    ensure!(
        bank["_PID"] == producer
            && vote_record["_PID"] == producer
            && bank["MESSAGE"]
                .as_str()
                .is_some_and(|line| line.contains(&checkpoint)
                    && line.contains(" complete=true ")
                    && expected_poh.as_ref().is_none_or(|poh| line.contains(poh)))
            && slot_hashes["MESSAGE"] == hashes
            && vote_record["MESSAGE"]
                .as_str()
                .is_some_and(|line| line.ends_with(&vote)),
        "epoch 229 signed vote, parent Bank, or SlotHashes record differs"
    );
    let worker = slot_hashes["_PID"]
        .as_str()
        .context("SlotHashes worker PID")?;
    ensure!(
        worker != producer,
        "SlotHashes did not come from the historical worker"
    );
    Ok(worker.parse()?)
}

pub(in super::super) fn compare_current_repair(terminal: &str, boundary: &str) -> Result<Value> {
    compare_repair(&THIRD, terminal, boundary)
}

pub(in super::super) fn compare_fourth_repair(terminal: &str, boundary: &str) -> Result<Value> {
    compare_repair(&FOURTH, terminal, boundary)
}

fn compare_repair(repair: &Repair, terminal_sha: &str, boundary_sha: &str) -> Result<Value> {
    let terminal_path = format!("{}/terminal.json", repair.state);
    let launch_path = format!("{}/cadence-registration.json", repair.state);
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, repair.launch_sha)?;
    let launch_ref = json!({"path":launch_path,"sha256":repair.launch_sha});
    ensure!(
        terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["launch"] == launch_ref
            && terminal["invocation_id"] == repair.invocation
            && terminal["exit_status"] == 0
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["guard_drained"] == true
            && terminal["producer"]["ActiveState"] == "inactive"
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["publication_authorized"] == false
            && launch["unit"] == repair.unit
            && launch["epoch"] == EPOCH
            && launch["invocation_id"] == repair.invocation
            && launch["first_replay_slot"] == FIRST
            && launch["terminal_slot"] == LAST
            && launch["canonical_epoch_publication_authorized"] == false,
        "epoch 229 repair lacks its exact successful drained terminal"
    );
    require_pid1_success(
        &terminal["pid1"],
        &format!("{}/pid1.jsonl", repair.state),
        repair.unit,
        repair.invocation,
    )?;
    let boundary = read_boundary(repair, boundary_sha, &launch, &launch_ref)?;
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
        let current = VERIFIED_PREFIX.capture(repair.archive, &terminal["private_output"], LAST);
        let previous = previous
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 229 prefix reader panicked"))??;
        Ok((previous, current?))
    })?;
    let digest = normalized::compare("epoch 229 retained overlap", &old, &new)?;
    Ok(json!({
        "schema":format!("foundation-epoch229-98970796-{}-repair-retained-overlap-v1", repair.label),
        "epoch":EPOCH,"first_slot":FIRST,"last_slot":REPAIR_LAST,"positions":positions,
        "terminal_overlap_blockhash":VERIFIED_PREFIX.blockhash,"normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":PRIOR_PROOF,"sha256":PRIOR_PROOF_SHA},
        "predecessor_archive":prior["archive"],"successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "successor_archive":terminal["private_output"],"protected_signed_vote":boundary,
        "successor_invocation":repair.invocation,"original_epoch_root_still_required":true,"publication_authorized":false,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_distinct_producer_and_worker_with_exact_repair_messages() -> Result<()> {
        let bank = THIRD.bank;
        let mut rows = [
            ("100", format!("historical checkpoint slot=98965860 bank_hash={bank} accounts_hash=test complete=true writes=0")),
            ("101", format!("epoch229_slot_hashes child=98965861 prior_slot=98965859 prior_hash=Some(8yD4J9jZTZGhtXAjjvTWrL1w8UiaWxbhq7hr5wsGwu1m) parent_slot=98965860 parent_hash=Some({bank})")),
            ("100", "epoch 229 verified exact signed transaction 286 at slot 98965861".to_owned()),
        ].map(|(pid, line)| json!({"_PID":pid,"_SYSTEMD_UNIT":THIRD.unit,"_SYSTEMD_INVOCATION_ID":THIRD.invocation,"MESSAGE":line}));
        assert_eq!(check_messages(&THIRD, &rows, &json!(100))?, 101);
        rows[1]["_PID"] = json!("100");
        assert!(check_messages(&THIRD, &rows, &json!(100)).is_err());
        rows[1]["_PID"] = json!("101");
        rows[2]["_SYSTEMD_INVOCATION_ID"] = json!(REPAIR_INVOCATION);
        assert!(check_messages(&THIRD, &rows, &json!(100)).is_err());
        Ok(())
    }

    #[test]
    fn fourth_repair_requires_the_preceding_bank_and_finalized_poh() -> Result<()> {
        let repair = &FOURTH;
        let child = repair.child;
        let prior = repair.prior_bank;
        let bank = repair.bank;
        let poh = repair.parent_poh.unwrap();
        let mut rows = [
            ("100", format!("historical checkpoint slot={} bank_hash={prior} complete=true x", child - 2)),
            ("100", format!("historical checkpoint slot={} bank_hash={bank} last_blockhash={poh} complete=true x", child - 1)),
            ("101", format!("epoch229_slot_hashes child={child} prior_slot={} prior_hash=Some({prior}) parent_slot={} parent_hash=Some({bank})", child - 2, child - 1)),
            ("100", format!("epoch 229 verified exact signed transaction 71 at slot {child}")),
        ].map(|(pid, line)| json!({"_PID":pid,"_SYSTEMD_UNIT":repair.unit,
            "_SYSTEMD_INVOCATION_ID":repair.invocation,"MESSAGE":line}));
        assert_eq!(check_messages(repair, &rows, &json!(100))?, 101);
        assert!(check_messages(repair, &rows[1..], &json!(100)).is_err());
        rows[1]["MESSAGE"] = json!(format!(
            "historical checkpoint slot={} bank_hash={bank} last_blockhash=wrong complete=true x",
            child - 1
        ));
        assert!(check_messages(repair, &rows, &json!(100)).is_err());
        Ok(())
    }
}
