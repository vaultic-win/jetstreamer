//! Compare epoch 229 after the repaired Bank boundary and verified terminal.
use super::*;
use retained_prefix::{Prefix, require_pid1_success};
mod current;
mod retained_checkpoint;
pub(super) use current::{compare_current_repair, compare_fourth_repair};
pub(super) use retained_checkpoint::{
    compare_98971814, compare_98977566_trace, compare_98978313_token, compare_98978468,
};

const EPOCH: u64 = 229;
const FIRST: u64 = 98_939_267;
const PRIOR_LAST: u64 = 98_947_808;
const TERMINAL_SLOT: u64 = 98_955_115;
const UNIT: &str = "horizon-qualify-229-hourly-98955115-bank98949359-v1.service";
const INVOCATION: &str = "224a2094ac964cf29052ccd5291396dd";
const PRIOR_INVOCATION: &str = "4dc3793b68e4424294ed36d786fed202";
const PRIOR: &str = "/var/lib/jetstreamer/horizon229-98947168-scratch96-overlap-tools-v1/verification/verification.json";
const PRIOR_SHA: &str = "06dd4c9f57aa8ccd6a016f98c406bdb8f9fb701769de78ff34b73e59e50fddb4";
const PRIOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98947168-scratch96-v1/output/epoch-229-98939267-98947808.jet";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-bank98949359-v1/output/epoch-229-98939267-98955115.jet";
const STATE: &str = "/var/lib/jetstreamer/horizon229-98955115-bank98949359-production-v1";
const LAUNCH_SHA: &str = "eb4118fff73b182a00481a49b1c1476b0b5a968b2ce7318b2ed7195ec007722f";
const SIGNED_SHA: &str = "21ec0b216aa1976d3a200e38dada49b431ef3755a847f6b64fdd04ded63cf638";

const PREFIX: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: PRIOR_LAST,
    anchor: "B8hA6DwYsVhpTMryrbrQPQuM3ETUqSuBbZe6whyG3d1L",
    blockhash: "GGfmpTrySUKhTh5H6cqwvGg8TQDddFMBPPi2cKrHM6Hd",
    archive_cap: 216 << 30,
};

pub(super) fn compare(terminal_sha: &str) -> Result<Value> {
    let prior = bound_json(PRIOR, PRIOR_SHA)?;
    ensure!(
        prior["schema"] == "foundation-epoch229-private-full-and-overlap-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == PRIOR_INVOCATION
            && prior["slots"] == json!([FIRST, PRIOR_LAST])
            && prior["positions"] == PRIOR_LAST - FIRST + 1
            && prior["terminal_blockhash"] == PREFIX.blockhash
            && prior["publication_authorized"] == false,
        "epoch 229 predecessor lacks the exact full PoH and overlap qualification"
    );

    let terminal_path = format!("{STATE}/terminal.json");
    let launch_path = format!("{STATE}/cadence-registration.json");
    let signed_path = format!("{STATE}/signed-boundary-98949360.json");
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, LAUNCH_SHA)?;
    let signed = bound_json(&signed_path, SIGNED_SHA)?;
    let launch_ref = json!({"path":launch_path,"sha256":LAUNCH_SHA});
    ensure!(
        terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["invocation_id"] == INVOCATION
            && terminal["launch"] == launch_ref
            && terminal["exit_status"] == 0
            && terminal["guard_drained"] == true
            && terminal["terminal_checkpoint_verified"] == true
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["producer"]["ActiveState"] == "inactive"
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal["publication_authorized"] == false
            && launch["epoch"] == EPOCH
            && launch["unit"] == UNIT
            && launch["invocation_id"] == INVOCATION
            && launch["first_replay_slot"] == FIRST
            && launch["terminal_slot"] == TERMINAL_SLOT
            && launch["canonical_epoch_publication_authorized"] == false
            && signed["schema"] == "foundation-epoch229-signed-boundary-98949360-v1"
            && signed["epoch"] == EPOCH
            && signed["child_slot"] == 98_949_360
            && signed["invocation_id"] == INVOCATION
            && signed["launch"] == launch_ref
            && signed["archive_publication_authorized"] == false,
        "epoch 229 successor lacks exact signed boundary and successful drained terminal evidence"
    );
    require_pid1_success(
        &terminal["pid1"],
        &format!("{STATE}/pid1.jsonl"),
        UNIT,
        INVOCATION,
    )?;

    let old = PREFIX.capture(PRIOR_ARCHIVE, &prior["archive"], PRIOR_LAST)?;
    let new = PREFIX.capture(ARCHIVE, &terminal["private_output"], TERMINAL_SLOT)?;
    let digest = normalized::compare("epoch 229 verified retained prefix", &old, &new)?;
    Ok(json!({
        "schema":"foundation-epoch229-98955115-signed-retained-overlap-v1", "epoch":EPOCH,
        "first_slot":FIRST,"last_slot":PRIOR_LAST,"positions":PRIOR_LAST-FIRST+1,
        "terminal_overlap_blockhash":PREFIX.blockhash,"normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":PRIOR,"sha256":PRIOR_SHA}, "predecessor_archive":prior["archive"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha}, "successor_archive":terminal["private_output"],
        "signed_bank_comparison":{"path":signed_path,"sha256":SIGNED_SHA},
        "successor_invocation":INVOCATION, "publication_authorized":false,
    }))
}

const REPAIR_LAST: u64 = 98_962_939;
const REPAIR_STATE: &str = "/var/lib/jetstreamer/horizon229-98962939-bank98957070-production-v1";
const REPAIR_UNIT: &str = "horizon-qualify-229-hourly-98962939-bank98957070-v1.service";
const REPAIR_INVOCATION: &str = "5310c515ab184bef888e05a5cb95b463";
const REPAIR_LAUNCH_SHA: &str = "d996d2223f0203152c4cfdd00502aaf0f038ea720f70a607093eefb46d2c792a";
const REPAIR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98957070-v1/output/epoch-229-98939267-98962939.jet";
const RETAINED_VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon229-98955115-signed-private-verification-v1/verification.json";
const RETAINED_SHA: &str = "42909794f2af12b84ffd3673917c4a19289a2227ec64a284ad72446d1abb95a8";
const OLD_VOTE: &str = "/home/ubuntu/.jetstreamer-private/epoch229-98956026-protected-vote.52kvtnnz/matched-signed-vote.json";
const OLD_VOTE_SHA: &str = "9a8fb764ffe917f01e04922b61297a6b838ef8970c6c85702e0cac081d662ee7";
const NEW_VOTE: &str =
    "/var/lib/jetstreamer/horizon229-98962939-bank98957070-source-v1/signed-witness.json";
const NEW_VOTE_SHA: &str = "c2bf155ef80c02045b6cd313bbf0de4bc11c262cefecbe20d4813de19b08107d";

struct Vote {
    child: u64,
    bank: &'static str,
    prior: &'static str,
    entry: u64,
    transaction: u64,
    signature: &'static str,
    source: &'static str,
    source_sha: &'static str,
}

const REPAIR_VOTES: [Vote; 2] = [
    Vote {
        child: 98_956_026,
        bank: "FodwHTnkxpuUXiKgNK6JWh1oY3raexCBVNsTLTa1yvnm",
        prior: "D5R4k21S9sMpLXu24fbRpYmm43iWSaAWbY1wQpyJMBcD",
        entry: 70,
        transaction: 64,
        signature: "5UCmev3HtQjHCm7s4HGzRtmTjji3k9hoJ3KFtuXYrniA8QscTrwB3x3JKuBEY5Hj98r9Hhb2kJNExJ3EKvMi4fbo",
        source: OLD_VOTE,
        source_sha: OLD_VOTE_SHA,
    },
    Vote {
        child: 98_957_071,
        bank: "CeBXTRVNvrXNMgoWQJcy2wiBSDzPyYYmWJxbhLWdtKwo",
        prior: "2155HUAnxfYUaezhaw7HXpV8EcgE9L65JR1DTMc1oCjS",
        entry: 432,
        transaction: 469,
        signature: "35TV7DZotiuWPaoxD7zM5wHj2WYbAER86xUBZ9rkLQEuA6wMeAcGBucTVaLqaoAzEkMN5uwP7rAynbMzZmQVvpuz",
        source: NEW_VOTE,
        source_sha: NEW_VOTE_SHA,
    },
];

fn require_vote_messages(records: &[Value], vote: &Vote) -> Result<()> {
    let parent = vote.child - 1;
    let prior = vote.child - 2;
    let bank = format!(
        "epoch229_bank_hash slot={parent} parent_slot={prior} parent_hash={} bank_hash={} ",
        vote.prior, vote.bank
    );
    let hashes = format!(
        "epoch229_slot_hashes child={} prior_slot={prior} prior_hash=Some({}) parent_slot={parent} parent_hash=Some({})",
        vote.child, vote.prior, vote.bank
    );
    let success = format!(
        "epoch229_verified_vote slot={} entry={} transaction={} signature={}",
        vote.child, vote.entry, vote.transaction, vote.signature
    );
    ensure!(
        records.len() == 3
            && records
                .iter()
                .all(|entry| entry["_SYSTEMD_UNIT"] == REPAIR_UNIT
                    && entry["_SYSTEMD_INVOCATION_ID"] == REPAIR_INVOCATION)
            && records[0]["MESSAGE"]
                .as_str()
                .is_some_and(|value| value.starts_with(&bank))
            && records[1]["MESSAGE"] == hashes
            && records[2]["MESSAGE"]
                .as_str()
                .is_some_and(|value| value.ends_with(&success)),
        "protected signed vote does not match the canonical Bank, SlotHashes or successful transaction"
    );
    Ok(())
}

fn repaired_vote(vote: &Vote, sha: &str, launch_ref: &Value, launch: &Value) -> Result<Value> {
    let path = format!("{REPAIR_STATE}/signed-bank-through-{}.json", vote.child);
    let receipt = bound_json(&path, sha)?;
    ensure!(
        receipt["schema"] == "foundation-epoch229-protected-signed-vote-match-v1"
            && receipt["invocation_id"] == REPAIR_INVOCATION
            && receipt["launch"] == *launch_ref
            && receipt["vote_slot"] == vote.child
            && receipt["parent_bank_hash"] == vote.bank
            && receipt["signature"] == vote.signature
            && receipt["witness"] == json!({"path":vote.source,"sha256":vote.source_sha})
            && receipt["publication_authorized"] == false,
        "sealed signed vote binding differs"
    );
    let messages = receipt["records"]
        .as_array()
        .context("signed vote journal records")?;
    require_vote_messages(messages, vote)?;
    let _canonical_source = bound_bytes(Path::new(vote.source), vote.source_sha, 4 << 20, false)?;
    let guard_path = receipt["guard"]["path"]
        .as_str()
        .context("signed vote guard path")?;
    let guard_sha = receipt["guard"]["sha256"]
        .as_str()
        .context("signed vote guard digest")?;
    ensure!(
        Path::new(guard_path).parent()
            == Some(Path::new(REPAIR_STATE).join("guard-receipts").as_path()),
        "foreign signed vote guard receipt"
    );
    let metadata = Path::new(guard_path).symlink_metadata()?;
    ensure!(
        metadata.uid() == 0 && metadata.mode() & 0o022 == 0,
        "signed vote guard receipt is not protected from other writers"
    );
    // The native guard writes its periodic files at 0600. The sealed signed
    // vote receipt pins the exact content digest and bound_bytes rechecks the inode.
    let guard: Value = serde_json::from_slice(&bound_bytes(
        Path::new(guard_path),
        guard_sha,
        JSON_LIMIT,
        false,
    )?)?;
    let worker_pid: u64 = messages[0]["_PID"]
        .as_str()
        .context("signed vote worker PID")?
        .parse()?;
    ensure!(
        guard["producer_invocation_id"] == REPAIR_INVOCATION
            && guard["plan_sha256"] == launch["guard_plan"]["sha256"]
            && guard["producer"]["pid"] == launch["main_pid"]
            && guard["workers"]
                .as_array()
                .is_some_and(|workers| workers.iter().any(|entry| entry[0] == worker_pid))
            && [
                "trip_reason",
                "root_physical_observation_error",
                "worker_observation_error"
            ]
            .into_iter()
            .all(|key| guard.get(key).is_some_and(Value::is_null)),
        "signed vote lacks a healthy guard for the repaired invocation"
    );
    Ok(json!({"path":path,"sha256":sha}))
}

pub(super) fn compare_second_repair(
    terminal_sha: &str,
    first_vote_sha: &str,
    second_vote_sha: &str,
) -> Result<Value> {
    let terminal_path = format!("{REPAIR_STATE}/terminal.json");
    let launch_path = format!("{REPAIR_STATE}/cadence-registration.json");
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, REPAIR_LAUNCH_SHA)?;
    let launch_ref = json!({"path": launch_path, "sha256": REPAIR_LAUNCH_SHA});
    ensure!(
        terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["invocation_id"] == REPAIR_INVOCATION
            && terminal["launch"] == launch_ref
            && terminal["exit_status"] == 0
            && terminal["guard_drained"] == true
            && terminal["terminal_checkpoint_verified"] == true
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["producer"]["ActiveState"] == "inactive"
            && terminal["producer"]["MainPID"] == "0"
            && terminal["producer"]["ControlGroup"] == ""
            && terminal["producer"]["Job"] == ""
            && terminal["publication_authorized"] == false
            && launch["unit"] == REPAIR_UNIT
            && launch["epoch"] == EPOCH
            && launch["invocation_id"] == REPAIR_INVOCATION
            && launch["first_replay_slot"] == FIRST
            && launch["terminal_slot"] == REPAIR_LAST
            && launch["canonical_epoch_publication_authorized"] == false,
        "epoch 229 repair lacks its exact successful drained terminal"
    );
    let votes = [
        repaired_vote(&REPAIR_VOTES[0], first_vote_sha, &launch_ref, &launch)?,
        repaired_vote(&REPAIR_VOTES[1], second_vote_sha, &launch_ref, &launch)?,
    ];
    require_pid1_success(
        &terminal["pid1"],
        &format!("{REPAIR_STATE}/pid1.jsonl"),
        REPAIR_UNIT,
        REPAIR_INVOCATION,
    )?;
    let prefix = Prefix {
        epoch: EPOCH,
        first: FIRST,
        last: TERMINAL_SLOT,
        anchor: PREFIX.anchor,
        blockhash: "6ikk6nmUKUqMqDYrx6bCMk5bCudns8BZXTgpj38FaFWg",
        archive_cap: PREFIX.archive_cap,
    };
    let prior = bound_json(RETAINED_VERIFICATION, RETAINED_SHA)?;
    ensure!(
        prior["schema"] == "foundation-epoch229-98955115-private-full-and-overlap-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == INVOCATION
            && prior["slots"] == json!([FIRST, prefix.last])
            && prior["positions"] == prefix.last - FIRST + 1
            && prior["terminal_blockhash"] == prefix.blockhash
            && prior["publication_authorized"] == false,
        "retained repaired prefix lacks its exact private verification"
    );
    // The archive readers are independent. Use both admitted CPUs while keeping
    // each stream's full digest, write cursor and chain checks intact.
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let old = scope.spawn(|| prefix.capture(ARCHIVE, &prior["archive"], prefix.last));
        let new = prefix.capture(REPAIR_ARCHIVE, &terminal["private_output"], REPAIR_LAST);
        let old = old
            .join()
            .map_err(|_| anyhow::anyhow!("retained prefix reader panicked"))??;
        Ok((old, new?))
    })?;
    let digest = normalized::compare("epoch 229 retained checkpoint through 98955115", &old, &new)?;
    Ok(json!({
        "schema":"foundation-epoch229-98962939-second-repair-retained-overlap-v1", "epoch":EPOCH,
        "first_slot":FIRST, "last_slot":prefix.last, "positions":prefix.last-FIRST+1,
        "terminal_overlap_blockhash":prefix.blockhash, "normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":RETAINED_VERIFICATION,"sha256":RETAINED_SHA},
        "predecessor_archive":prior["archive"], "successor_archive":terminal["private_output"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "protected_signed_votes":votes, "successor_invocation":REPAIR_INVOCATION,
        "publication_authorized":false
    }))
}

#[cfg(test)]
mod repair_tests {
    use super::*;

    #[test]
    fn second_repair_requires_its_own_bank_vote_and_invocation() -> Result<()> {
        let vote = &REPAIR_VOTES[1];
        let mut records: Vec<_> = [
            format!("epoch229_bank_hash slot=98957070 parent_slot=98957069 parent_hash={} bank_hash={} accounts_delta_hash=test", vote.prior, vote.bank),
            format!("epoch229_slot_hashes child=98957071 prior_slot=98957069 prior_hash=Some({}) parent_slot=98957070 parent_hash=Some({})", vote.prior, vote.bank),
            format!("[fixture] epoch229_verified_vote slot=98957071 entry=432 transaction=469 signature={}", vote.signature),
        ]
        .into_iter()
        .map(|message| json!({"_SYSTEMD_UNIT":REPAIR_UNIT,"_SYSTEMD_INVOCATION_ID":REPAIR_INVOCATION,"MESSAGE":message}))
        .collect();
        require_vote_messages(&records, vote)?;
        assert!(require_vote_messages(&records, &REPAIR_VOTES[0]).is_err());
        assert!(require_vote_messages(&records[..2], vote).is_err());
        records[2]["_SYSTEMD_INVOCATION_ID"] = json!(INVOCATION);
        assert!(require_vote_messages(&records, vote).is_err());
        Ok(())
    }
}
