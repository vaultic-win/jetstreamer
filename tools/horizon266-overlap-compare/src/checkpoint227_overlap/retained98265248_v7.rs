//! Exact retained-prefix comparison for the admitted 98265248 replay.
//! This route does not grant write-version translation or publication authority.
use super::*;
use std::collections::BTreeMap;

const FIRST_SLOT: u64 = 98_217_356;
const LAST_SLOT: u64 = 98_265_248;
const PRIOR_LAST_SLOT: u64 = 98_257_605;
const RAW_FIRST: u64 = 112_109_474_228;
const RAW_NEXT: u64 = 112_232_703_399;
const CURRENT_PROFILE_SHA: &str = match option_env!("JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256") {
    Some(value) => value,
    None => "unqualified E227 V4 profile",
};
const CURRENT_WORKER_SHA: &str = "4c58f250520a3da3b206cf0d08106a9fb0d0d7e0adc4a8dc22133d9e6b702c12";
const CURRENT_NODE_SHA: &str = "415e84de407be58b27a7466937d025ab2169e17ad77f8b376e4e659393601fbe";
const CURRENT_STATE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-production-v7";
const CURRENT_UNIT: &str = "horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service";
const CURRENT_VERIFY: &str = "/var/lib/jetstreamer/horizon227-98265248-private-verification-v7";
const CURRENT_VERIFY_UNIT: &str = "qa-foundation-227-98265248-private-verification-v7.service";
const CURRENT_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7/output/epoch-227-through-98265248.jet";
const CURRENT_ACCOUNTS: &str = "DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV";
const CURRENT_BLOCK: &str = "Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH";
const PRIOR_STATE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-production-v1";
const PRIOR_VERIFY: &str = "/var/lib/jetstreamer/horizon227-98257605-private-verification-v1";
const PRIOR_UNIT: &str = "horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service";
const PRIOR_ARCHIVE_PATH: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1/output/epoch-227-through-98257605.jet";
const PRIOR_TERMINAL_SHA: &str = "2362c26b6844161495018fcb61e32bfe420efdee700ad69c36cdc28ba9040578";
const PRIOR_PROOF_SHA: &str = "fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5";
const PRIOR_DRAIN_SHA: &str = "f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65";
const PRIOR_MANIFEST_SHA: &str = "f8a102d894f9c1b16d6f489ce884a5f5d5a76e0637a9a66052e1e7043df6181d";
const PRIOR_ARCHIVE_SHA: &str = "006f74d7ec2928b83b2f268298f8238997411f9a971c2f6ba2d55afc86125d15";
const PRIOR_REPLAY_IID: &str = "36826db1a4e547b29b2c6cffdab1bd7d";
const PRIOR_VERIFIER_IID: &str = "289cd7dce50f46ff893e279d781e5f6c";
const PRIOR_BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
const ANCHOR_HASH: &str = "94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F";
const PRIOR_BLOCK: &str = "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW";
const PLAN_SCHEMA: &str = "foundation-epoch227-98265248-retained-overlap-plan-v7";
const LOG_LIMIT: u64 = 64 << 20;

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    producer_invocation: String,
    launch_sha256: String,
    terminal_sha256: String,
    verification_sha256: String,
    verification_drain_sha256: String,
    producer_boot_id: String,
    publication_authorized: bool,
}

impl Plan {
    fn validate(&self) -> Result<()> {
        ensure!(
            self.schema == PLAN_SCHEMA
                && hex(&self.producer_invocation, 32)
                && self.producer_invocation != PRIOR_REPLAY_IID
                && self.producer_invocation != "0".repeat(32)
                && hex(&self.launch_sha256, 64)
                && self.launch_sha256 != "0".repeat(64)
                && hex(&self.terminal_sha256, 64)
                && hex(&self.verification_sha256, 64)
                && hex(&self.verification_drain_sha256, 64)
                && hex(&self.producer_boot_id, 32)
                && !self.publication_authorized,
            "foreign or incomplete retained 98265248 comparison plan"
        );
        Ok(())
    }
}

fn reference(path: &str, digest: &str) -> Value {
    json!({"path":path,"sha256":digest})
}

fn checkpoints() -> Result<BTreeMap<u64, SegmentCheckpointSummary>> {
    let expected: BTreeMap<u64, SegmentCheckpointSummary> = serde_json::from_str(include_str!(
        "../../../../jetstreamer-node/src/epoch227_checkpoint/retained_98265248-checkpoints.json"
    ))?;
    ensure!(
        expected.keys().copied().collect::<Vec<_>>()
            == [
                98_217_355, 98_225_281, 98_233_224, 98_241_655, 98_249_569, 98_257_605
            ],
        "retained checkpoint source differs"
    );
    Ok(expected)
}

fn checkpoint_equal(
    actual: &SegmentCheckpointSummary,
    expected: &SegmentCheckpointSummary,
) -> Result<()> {
    // Typed equality includes all ten fields; neither cursor is translated.
    ensure!(
        actual == expected,
        "retained checkpoint Bank/account/raw cursor differs at {}",
        expected.slot
    );
    Ok(())
}

fn terminal_facts(value: &Value, current: bool, plan: &Plan) -> Result<()> {
    let (state, unit, iid, last, launch_sha, accounts, block, archive) = if current {
        (
            CURRENT_STATE,
            CURRENT_UNIT,
            plan.producer_invocation.as_str(),
            LAST_SLOT,
            plan.launch_sha256.as_str(),
            CURRENT_ACCOUNTS,
            CURRENT_BLOCK,
            CURRENT_ARCHIVE,
        )
    } else {
        (
            PRIOR_STATE,
            PRIOR_UNIT,
            PRIOR_REPLAY_IID,
            PRIOR_LAST_SLOT,
            "f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b",
            "F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs",
            PRIOR_BLOCK,
            PRIOR_ARCHIVE_PATH,
        )
    };
    ensure!(
        value["schema"] == format!("foundation-epoch227-checkpoint-{last}-terminal-v1")
            && value["epoch"] == 227
            && value["unit"] == unit
            && value["invocation_id"] == iid
            && value["launch"] == reference(&format!("{state}/launch.json"), launch_sha)
            && value["producer_drained"] == true
            && value["guard_drained"] == true
            && value["exit_status"] == 0
            && value.get("protective_stop").is_some_and(Value::is_null)
            && value["terminal_checkpoint_verified"] == true
            && value["terminal_accounts_hash"] == accounts
            && value["terminal_blockhash"] == block
            && value["private_output"]["path"] == archive
            && value["private_output"]["sha256"]
                .as_str()
                .is_some_and(|s| hex(s, 64))
            && value["publication_authorized"] == false,
        "retained 98265248 comparison lacks exact drained terminal"
    );
    if !current {
        ensure!(
            value["private_output"]["sha256"] == PRIOR_ARCHIVE_SHA,
            "foreign predecessor archive"
        );
    }
    Ok(())
}

fn proof_facts(proof: &Value, terminal: &Value, current: bool, plan: &Plan) -> Result<()> {
    let (state, iid, digest, positions, blocks, block) = if current {
        (
            CURRENT_STATE,
            plan.producer_invocation.as_str(),
            plan.terminal_sha256.as_str(),
            47_893,
            44_900,
            CURRENT_BLOCK,
        )
    } else {
        (
            PRIOR_STATE,
            PRIOR_REPLAY_IID,
            PRIOR_TERMINAL_SHA,
            40_250,
            37_800,
            PRIOR_BLOCK,
        )
    };
    ensure!(
        proof["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
            && proof["epoch"] == 227
            && proof["producer_invocation"] == iid
            && proof["terminal"] == reference(&format!("{state}/terminal.json"), digest)
            && proof["full_poh_verified"] == true
            && proof["verified"] == true
            && proof["positions"] == positions
            && proof["blocks"] == blocks
            && proof["terminal_blockhash"] == block
            && proof["archive"]["path"] == terminal["private_output"]["path"]
            && proof["archive"]["sha256"] == terminal["private_output"]["sha256"]
            && proof["verifier_invocation"]
                .as_str()
                .is_some_and(|s| hex(s, 32))
            && proof["publication_authorized"] == false,
        "both exact complete PoH proofs are required"
    );
    if current {
        ensure!(
            proof["skipped_slots"] == 2993,
            "current full PoH skip count differs"
        );
    }
    if !current {
        ensure!(
            proof["verifier_invocation"] == PRIOR_VERIFIER_IID && proof["skipped_slots"] == 2450,
            "foreign prior verifier invocation"
        );
    }
    Ok(())
}

fn drain_facts(drain: &Value, proof: &Value, current: bool, plan: &Plan) -> Result<()> {
    let (state, digest, boot) = if current {
        (
            CURRENT_STATE,
            plan.verification_sha256.as_str(),
            plan.producer_boot_id.as_str(),
        )
    } else {
        (PRIOR_STATE, PRIOR_PROOF_SHA, PRIOR_BOOT)
    };
    let cursor = drain["pid1_success_cursor"]
        .as_str()
        .context("missing verifier PID 1 cursor")?;
    ensure!(
        drain["completion"]
            == reference(
                &format!("{state}/verification-run-v1/completion.json"),
                digest
            )
            && drain["launch"] == proof["launch"]
            && drain["verifier_invocation"] == proof["verifier_invocation"]
            && drain["verifier_invocation"]
                .as_str()
                .is_some_and(|s| hex(s, 32))
            && cursor
                .split(';')
                .filter(|part| *part == format!("b={boot}"))
                .count()
                == 1
            && drain["publication_authorized"] == false,
        "foreign verifier drain, invocation, or recorded boot"
    );
    if current {
        ensure!(
            drain["verifier_drained"] == true
                && drain["guarded_producer_closed"] == true
                && drain["boot_id"] == boot,
            "current verifier must have physically drained on its recorded boot"
        );
    }
    Ok(())
}

fn verifier_launch_facts(proof: &Value, launch: &Value, current: bool) -> Result<()> {
    let (state, unit) = if current {
        (CURRENT_VERIFY, CURRENT_VERIFY_UNIT)
    } else {
        (
            PRIOR_VERIFY,
            "qa-foundation-227-98257605-private-verification-v1.service",
        )
    };
    ensure!(
        proof["launch"]["path"] == format!("{state}/launch.json")
            && proof["launch"]["sha256"]
                .as_str()
                .is_some_and(|s| hex(s, 64))
            && launch["owner"]["Id"] == unit
            && launch["owner"]["ControlGroup"] == format!("/system.slice/{unit}")
            && launch["owner"]["InvocationID"] == proof["verifier_invocation"]
            && launch["publication_authorized"] == false,
        "full PoH proof does not bind its exact admitted verifier"
    );
    Ok(())
}

fn pid1_events(
    bytes: &[u8],
    unit: &str,
    invocation: &str,
    boot: &str,
    cursor: Option<&str>,
) -> Result<()> {
    ensure!(
        hex(invocation, 32) && hex(boot, 32),
        "invalid PID 1 invocation or boot"
    );
    let rows = std::str::from_utf8(bytes)?
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<Result<Vec<_>, _>>()?;
    let events = rows
        .iter()
        .filter(|row| {
            row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["UNIT"] == unit
                && row["INVOCATION_ID"] == invocation
                && row["_BOOT_ID"] == boot
                && row["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
        })
        .collect::<Vec<_>>();
    ensure!(
        events.len() == 1 && cursor.is_none_or(|c| events[0]["__CURSOR"] == c),
        "missing, duplicate, or foreign recorded-boot PID 1 success"
    );
    Ok(())
}

fn bound_pid1(
    reference: &Value,
    path: &str,
    unit: &str,
    iid: &str,
    boot: &str,
    cursor: Option<&str>,
) -> Result<()> {
    ensure!(reference["path"] == path, "foreign PID 1 evidence path");
    let digest = reference["sha256"]
        .as_str()
        .context("PID 1 evidence digest")?;
    pid1_events(
        &bound_bytes(Path::new(path), digest, JSON_LIMIT, true)?,
        unit,
        iid,
        boot,
        cursor,
    )
}

fn manifest(path: &str, digest: &str) -> Result<(HistoricalSegmentManifest, FileIdentity)> {
    let (file, identity) = open(Path::new(path))?;
    let meta = file.metadata()?;
    ensure!(
        meta.uid() == 1000 && meta.gid() == 1000 && meta.mode() & 0o7777 == 0o600,
        "manifest custody differs"
    );
    let parsed = serde_json::from_slice(&bound_bytes(Path::new(path), digest, JSON_LIMIT, false)?)?;
    unchanged(Path::new(path), &file, identity)?;
    Ok((parsed, identity))
}

fn manifests(
    old: &HistoricalSegmentManifest,
    new: &HistoricalSegmentManifest,
    old_proof: &Value,
    new_proof: &Value,
) -> Result<()> {
    old.validate()?;
    new.validate()?;
    let expected = checkpoints()?;
    ensure!(
        old.epoch == 227
            && new.epoch == 227
            && old.output_slot_start == FIRST_SLOT
            && new.output_slot_start == FIRST_SLOT
            && old.output_slot_count == 40_250
            && new.output_slot_count == 47_893
            && sha256_hex_string(&old.archive_sha256) == PRIOR_ARCHIVE_SHA
            && sha256_hex_string(&new.archive_sha256)
                == new_proof["archive"]["sha256"]
                    .as_str()
                    .context("new archive digest")?
            && sha256_hex_string(&old.archive_sha256)
                == old_proof["archive"]["sha256"]
                    .as_str()
                    .context("old archive digest")?
            && sha256_hex_string(&new.worker_executable_sha256) == CURRENT_WORKER_SHA
            && new.runtime.runtime_profile == "solana-v1.6.25"
            && new.runtime.runtime_admission == SegmentRuntimeAdmission::Candidate
            && new.runtime.runtime_target == "x86_64-unknown-linux-gnu"
            && new.runtime.genesis_hash == "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"
            && old.bootstrap_archive_sha256.is_none()
            && new.bootstrap_archive_sha256.is_none()
            && old.emitted_raw_write_versions == (RAW_FIRST..RAW_NEXT)
            && new.emitted_raw_write_versions.start == RAW_FIRST
            && new.emitted_raw_write_versions.end > RAW_NEXT
            && new.terminal.slot == LAST_SLOT
            && new.terminal.slot_complete
            && new.terminal.accounts_hash == CURRENT_ACCOUNTS
            && new.terminal.last_blockhash == CURRENT_BLOCK
            && new.terminal.next_write_version == new.emitted_raw_write_versions.end,
        "retained manifests differ in scope, archive, worker, or raw range"
    );
    checkpoint_equal(&old.bootstrap, &expected[&98_217_355])?;
    checkpoint_equal(&old.terminal, &expected[&PRIOR_LAST_SLOT])?;
    checkpoint_equal(&new.bootstrap, &old.bootstrap)?;
    Ok(())
}

fn parse_checkpoint(message: &str) -> Result<SegmentCheckpointSummary> {
    let fields = message
        .split_whitespace()
        .map(|part| part.split_once('=').context("malformed checkpoint field"))
        .collect::<Result<Vec<_>>>()?;
    let row: BTreeMap<_, _> = fields.iter().copied().collect();
    ensure!(
        fields.len() == 10 && row.len() == 10,
        "checkpoint fields duplicated or omitted"
    );
    let text = |key: &str| {
        row.get(key)
            .copied()
            .with_context(|| format!("missing {key}"))
    };
    let number = |key: &str| -> Result<u64> { Ok(text(key)?.parse()?) };
    Ok(SegmentCheckpointSummary {
        slot: number("slot")?,
        bank_hash: text("bank_hash")?.into(),
        accounts_hash: text("accounts_hash")?.into(),
        last_blockhash: text("last_blockhash")?.into(),
        capitalization: number("capitalization")?,
        transaction_count: number("transactions")?,
        tick_height: number("tick_height")?,
        slot_complete: text("complete")?.parse()?,
        write_count: number("writes")?,
        next_write_version: number("next_write_version")?,
    })
}

fn replay_checkpoints(
    bytes: &[u8],
    terminal: &SegmentCheckpointSummary,
) -> Result<BTreeMap<u64, SegmentCheckpointSummary>> {
    let expected = checkpoints()?;
    let mut observed = BTreeMap::new();
    for line in std::str::from_utf8(bytes)?.lines() {
        let Some((_, message)) = line.split_once("historical checkpoint ") else {
            continue;
        };
        let checkpoint = parse_checkpoint(message)?;
        if expected.contains_key(&checkpoint.slot) || checkpoint.slot == LAST_SLOT {
            ensure!(
                observed.insert(checkpoint.slot, checkpoint).is_none(),
                "duplicate retained checkpoint observation"
            );
        }
    }
    ensure!(
        observed.len() == expected.len() + 1,
        "missing actual retained or final checkpoint observation"
    );
    for (slot, wanted) in &expected {
        checkpoint_equal(
            observed.get(slot).context("missing retained checkpoint")?,
            wanted,
        )?;
    }
    checkpoint_equal(
        observed
            .get(&LAST_SLOT)
            .context("missing terminal checkpoint")?,
        terminal,
    )?;
    Ok(observed)
}

fn raw_boundaries(
    first: Option<u64>,
    next: Option<u64>,
    event: Option<u64>,
    other_first: Option<u64>,
    other_next: Option<u64>,
    other_event: Option<u64>,
) -> Result<()> {
    ensure!(
        first == Some(RAW_FIRST)
            && next == Some(RAW_NEXT)
            && other_first == first
            && other_next == next
            && event.is_some()
            && event == other_event,
        "strict retained prefix requires exact raw interval and first event; cursor translation is forbidden"
    );
    Ok(())
}

fn compare_captures(old: &Overlap, new: &Overlap) -> Result<[u8; 32]> {
    ensure!(
        old.range == (FIRST_SLOT..PRIOR_LAST_SLOT + 1)
            && new.range == old.range
            && old.blocks == 37_800
            && new.blocks == 37_800,
        "strict overlap must include all 40250 positions and 37800 blocks"
    );
    old.validate(PRIOR_LAST_SLOT - FIRST_SLOT + 1, true)?;
    new.validate(PRIOR_LAST_SLOT - FIRST_SLOT + 1, true)?;
    raw_boundaries(
        old.versions.first_raw,
        old.versions.next_raw,
        old.versions.first_event,
        new.versions.first_raw,
        new.versions.next_raw,
        new.versions.first_event,
    )?;
    Ok(normalized::compare(
        "epoch 227 retained checkpoint through 98257605",
        old,
        new,
    )?)
}

pub(crate) fn compare(plan_path: &Path, plan_sha: &str) -> Result<Value> {
    ensure!(hex(CURRENT_PROFILE_SHA,64), "compile the collector with the genuinely qualified E227 V4 profile");
    terminal::require_root()?;
    let plan_bytes = bound_bytes(plan_path, plan_sha, JSON_LIMIT, true)?;
    let plan: Plan = serde_json::from_slice(&plan_bytes)?;
    plan.validate()?;
    let current_terminal_path = format!("{CURRENT_STATE}/terminal.json");
    let current_proof_path = format!("{CURRENT_STATE}/verification-run-v1/completion.json");
    let current_drain_path = format!("{CURRENT_VERIFY}/verified-drain.json");
    let previous_terminal_path = format!("{PRIOR_STATE}/terminal.json");
    let previous_proof_path = format!("{PRIOR_STATE}/verification-run-v1/completion.json");
    let previous_drain_path = format!("{PRIOR_VERIFY}/verified-drain.json");
    let refs = [
        (
            format!("{CURRENT_STATE}/launch.json"),
            plan.launch_sha256.as_str(),
        ),
        (format!("{CURRENT_STATE}/profile.json"), CURRENT_PROFILE_SHA),
        (current_terminal_path.clone(), plan.terminal_sha256.as_str()),
        (
            current_proof_path.clone(),
            plan.verification_sha256.as_str(),
        ),
        (
            current_drain_path.clone(),
            plan.verification_drain_sha256.as_str(),
        ),
        (previous_terminal_path.clone(), PRIOR_TERMINAL_SHA),
        (previous_proof_path.clone(), PRIOR_PROOF_SHA),
        (previous_drain_path.clone(), PRIOR_DRAIN_SHA),
    ];
    let documents = refs
        .iter()
        .map(|(path, digest)| bound_json(path, digest))
        .collect::<Result<Vec<_>>>()?;
    let [
        launch,
        profile,
        current,
        current_proof,
        current_drain,
        previous,
        prior_proof,
        prior_drain,
    ] = documents.as_slice()
    else {
        unreachable!()
    };
    ensure!(
        launch["schema"] == "foundation-epoch227-checkpoint-98265248-launch-v7"
            && launch["invocation_id"] == plan.producer_invocation.as_str()
            && launch["unit"] == CURRENT_UNIT
            && launch["profile"]
                == reference(
                    &format!("{CURRENT_STATE}/profile.json"),
                    CURRENT_PROFILE_SHA
                )
            && launch["executable"]["sha256"] == CURRENT_NODE_SHA
            && launch["publication_authorized"] == false
            && profile["worker"]["sha256"] == CURRENT_WORKER_SHA,
        "foreign admitted replay or worker"
    );
    ensure!(
        profile["predecessor_terminal"] == reference(&previous_terminal_path, PRIOR_TERMINAL_SHA)
            && profile["predecessor_verification"]
                == reference(&previous_proof_path, PRIOR_PROOF_SHA)
            && profile["predecessor_poh_drain"] == reference(&previous_drain_path, PRIOR_DRAIN_SHA)
            && profile["previous_recovery"]["original_strict_unit_succeeded"] == false
            && profile["predecessor_strict_drain"]["sha256"]
                == "6f11885de17fcc5ad1b8d28e40cda30b35fd543de507012484eb6eced46d9fca"
            && profile["translation_authorized"] == false,
        "prior independently recovered strict proof is mandatory"
    );
    terminal_facts(current, true, &plan)?;
    terminal_facts(previous, false, &plan)?;
    proof_facts(current_proof, current, true, &plan)?;
    proof_facts(prior_proof, previous, false, &plan)?;
    drain_facts(current_drain, current_proof, true, &plan)?;
    drain_facts(prior_drain, prior_proof, false, &plan)?;
    bound_pid1(
        &current["pid1"],
        &format!("{CURRENT_STATE}/pid1.jsonl"),
        CURRENT_UNIT,
        plan.producer_invocation.as_str(),
        &plan.producer_boot_id,
        None,
    )?;
    bound_pid1(
        &previous["pid1"],
        &format!("{PRIOR_STATE}/pid1.jsonl"),
        PRIOR_UNIT,
        PRIOR_REPLAY_IID,
        PRIOR_BOOT,
        None,
    )?;
    bound_pid1(
        &current_drain["pid1"],
        &format!("{CURRENT_VERIFY}/pid1.jsonl"),
        CURRENT_VERIFY_UNIT,
        current_proof["verifier_invocation"]
            .as_str()
            .context("verifier IID")?,
        &plan.producer_boot_id,
        current_drain["pid1_success_cursor"].as_str(),
    )?;
    let verifier_refs = [
        (
            format!("{CURRENT_VERIFY}/launch.json"),
            current_proof["launch"]["sha256"]
                .as_str()
                .context("current verifier launch digest")?,
        ),
        (
            format!("{PRIOR_VERIFY}/launch.json"),
            prior_proof["launch"]["sha256"]
                .as_str()
                .context("prior verifier launch digest")?,
        ),
    ];
    let verifier_launches = verifier_refs
        .iter()
        .map(|(path, digest)| bound_json(path, digest))
        .collect::<Result<Vec<_>>>()?;
    verifier_launch_facts(current_proof, &verifier_launches[0], true)?;
    verifier_launch_facts(prior_proof, &verifier_launches[1], false)?;
    let current_manifest_path = format!("{CURRENT_ARCHIVE}.segment.json");
    let previous_manifest_path = format!("{PRIOR_ARCHIVE_PATH}.segment.json");
    let current_manifest_sha = current_proof["manifest"]["sha256"]
        .as_str()
        .context("current manifest digest")?;
    ensure!(
        current_proof["manifest"]["path"] == current_manifest_path
            && prior_proof["manifest"] == reference(&previous_manifest_path, PRIOR_MANIFEST_SHA),
        "foreign retained manifest path"
    );
    let (old_manifest, old_manifest_identity) =
        manifest(&previous_manifest_path, PRIOR_MANIFEST_SHA)?;
    let (new_manifest, new_manifest_identity) =
        manifest(&current_manifest_path, current_manifest_sha)?;
    manifests(&old_manifest, &new_manifest, prior_proof, current_proof)?;
    let log_path = format!("{CURRENT_STATE}/replay.log");
    ensure!(
        current["replay_log"]["path"] == log_path && launch["append_log"]["path"] == log_path,
        "foreign replay log"
    );
    let log_sha = current["replay_log"]["sha256"]
        .as_str()
        .context("replay log digest")?;
    let (log_file, log_identity) = open(Path::new(&log_path))?;
    ensure!(
        launch["append_log"]["device"] == log_identity.device
            && launch["append_log"]["inode"] == log_identity.inode,
        "replaced replay log"
    );
    let observed = replay_checkpoints(
        &bound_bytes(Path::new(&log_path), log_sha, LOG_LIMIT, true)?,
        &new_manifest.terminal,
    )?;
    let prefix = Prefix {
        epoch: 227,
        first: FIRST_SLOT,
        last: PRIOR_LAST_SLOT,
        anchor: ANCHOR_HASH,
        blockhash: PRIOR_BLOCK,
        archive_cap: 16 << 30,
    };
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let old = scope.spawn(|| {
            prefix.capture(
                PRIOR_ARCHIVE_PATH,
                &previous["private_output"],
                PRIOR_LAST_SLOT,
            )
        });
        let new = prefix.capture(CURRENT_ARCHIVE, &current["private_output"], LAST_SLOT);
        Ok((
            old.join()
                .map_err(|_| anyhow::anyhow!("prior retained capture panicked"))??,
            new?,
        ))
    })?;
    let digest = compare_captures(&old, &new)?;
    // Rebind all receipts, writable manifests, and exact output identities immediately before returning.
    for ((path, sha), expected) in refs.iter().zip(&documents) {
        ensure!(
            bound_json(path, sha)? == *expected,
            "receipt changed during comparison"
        );
    }
    for ((path, digest), expected) in verifier_refs.iter().zip(&verifier_launches) {
        ensure!(
            bound_json(path, digest)? == *expected,
            "verifier launch changed during comparison"
        );
    }
    bound_pid1(
        &current["pid1"],
        &format!("{CURRENT_STATE}/pid1.jsonl"),
        CURRENT_UNIT,
        plan.producer_invocation.as_str(),
        &plan.producer_boot_id,
        None,
    )?;
    bound_pid1(
        &previous["pid1"],
        &format!("{PRIOR_STATE}/pid1.jsonl"),
        PRIOR_UNIT,
        PRIOR_REPLAY_IID,
        PRIOR_BOOT,
        None,
    )?;
    bound_pid1(
        &current_drain["pid1"],
        &format!("{CURRENT_VERIFY}/pid1.jsonl"),
        CURRENT_VERIFY_UNIT,
        current_proof["verifier_invocation"]
            .as_str()
            .context("verifier IID")?,
        &plan.producer_boot_id,
        current_drain["pid1_success_cursor"].as_str(),
    )?;
    ensure!(
        bound_bytes(plan_path, plan_sha, JSON_LIMIT, true)? == plan_bytes,
        "comparison plan changed"
    );
    ensure!(
        manifest(&previous_manifest_path, PRIOR_MANIFEST_SHA)?.1 == old_manifest_identity
            && manifest(&current_manifest_path, current_manifest_sha)?.1 == new_manifest_identity,
        "manifest identity changed"
    );
    unchanged(Path::new(&log_path), &log_file, log_identity)?;
    for (path, proof) in [
        (PRIOR_ARCHIVE_PATH, prior_proof),
        (CURRENT_ARCHIVE, current_proof),
    ] {
        let expected: FileIdentity = serde_json::from_value(proof["archive"]["identity"].clone())?;
        ensure!(
            open(Path::new(path))?.1 == expected,
            "closed archive identity changed"
        );
    }
    Ok(
        json!({"schema":"foundation-epoch227-98265248-retained-overlap-v7","epoch":227,
        "plan":reference(plan_path.to_str().context("plan path encoding")?,plan_sha),
        "first_slot":FIRST_SLOT,"last_slot":PRIOR_LAST_SLOT,"positions":40250,"blocks":37800,"skips":2450,
        "full_positions":47893,"full_blocks":44900,"full_skips":2993,
        "raw_write_versions":{"start":RAW_FIRST,"end":RAW_NEXT},"normalization_authorized":false,
        "retained_checkpoints":observed,"terminal_overlap_blockhash":PRIOR_BLOCK,"normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":reference(&previous_proof_path,PRIOR_PROOF_SHA),
        "successor_verification":reference(&current_proof_path,&plan.verification_sha256),
        "predecessor_drain":reference(&previous_drain_path,PRIOR_DRAIN_SHA),
        "successor_drain":reference(&current_drain_path,&plan.verification_drain_sha256),
        "predecessor_archive":previous["private_output"],"successor_archive":current["private_output"],
        "successor_terminal":reference(&current_terminal_path,&plan.terminal_sha256),
        "successor_invocation":plan.producer_invocation.as_str(),"strict_overlap_accepted":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plan() -> Plan {
        Plan {
            schema: PLAN_SCHEMA.into(),
            producer_invocation: "a".repeat(32),
            launch_sha256: "b".repeat(64),
            terminal_sha256: "1".repeat(64),
            verification_sha256: "2".repeat(64),
            verification_drain_sha256: "3".repeat(64),
            producer_boot_id: "4".repeat(32),
            publication_authorized: false,
        }
    }

    #[test]
    fn retained_98265248_v7_plan_rejects_foreign_launch_and_incomplete_receipts() {
        let good = plan();
        good.validate().unwrap();
        for field in [
            "schema",
            "producer_invocation",
            "launch_sha256",
            "terminal_sha256",
            "verification_sha256",
            "verification_drain_sha256",
            "producer_boot_id",
        ] {
            for invalid in [Value::Null, json!(""), json!("A".repeat(64))] {
                let mut bad = serde_json::to_value(&good).unwrap();
                bad[field] = invalid;
                assert!(
                    serde_json::from_value::<Plan>(bad)
                        .map(|p| p.validate().is_err())
                        .unwrap_or(true),
                    "{field}"
                );
            }
        }
        for iid in ["0".repeat(32), PRIOR_REPLAY_IID.into()] {
            let mut bad = good.clone();
            bad.producer_invocation = iid;
            assert!(bad.validate().is_err());
        }
        let mut bad = good.clone();
        bad.launch_sha256 = "0".repeat(64);
        assert!(bad.validate().is_err());
        let mut bad = good.clone();
        bad.publication_authorized = true;
        assert!(bad.validate().is_err());
        let mut extra = serde_json::to_value(good).unwrap();
        extra["cursor_offset"] = json!(3158681);
        assert!(serde_json::from_value::<Plan>(extra).is_err());
    }

    #[test]
    fn retained_98265248_v7_checks_every_checkpoint_field_and_rejects_missing_rows() {
        let expected = checkpoints().unwrap();
        for row in expected.values() {
            checkpoint_equal(row, row).unwrap();
            let encoded = serde_json::to_value(row).unwrap();
            for key in encoded.as_object().unwrap().keys() {
                let mut bad = encoded.clone();
                bad[key] = match &encoded[key] {
                    Value::Number(n) => json!(n.as_u64().unwrap() + 1),
                    Value::Bool(v) => json!(!v),
                    Value::String(s) => json!(format!("{s}x")),
                    _ => panic!(),
                };
                assert!(
                    checkpoint_equal(&serde_json::from_value(bad).unwrap(), row).is_err(),
                    "{key}"
                );
            }
        }
        assert!(replay_checkpoints(b"", &expected[&PRIOR_LAST_SLOT]).is_err());
    }

    #[test]
    fn retained_98265248_v7_rejects_any_raw_boundary_or_event_translation() {
        raw_boundaries(
            Some(RAW_FIRST),
            Some(RAW_NEXT),
            Some(RAW_FIRST + 3),
            Some(RAW_FIRST),
            Some(RAW_NEXT),
            Some(RAW_FIRST + 3),
        )
        .unwrap();
        for (a, b, c, d, e, f) in [
            (
                None,
                Some(RAW_NEXT),
                Some(RAW_FIRST),
                Some(RAW_FIRST),
                Some(RAW_NEXT),
                Some(RAW_FIRST),
            ),
            (
                Some(RAW_FIRST + 3158681),
                Some(RAW_NEXT + 3158681),
                Some(RAW_FIRST + 3158681),
                Some(RAW_FIRST + 3158681),
                Some(RAW_NEXT + 3158681),
                Some(RAW_FIRST + 3158681),
            ),
            (
                Some(RAW_FIRST),
                Some(RAW_NEXT),
                Some(RAW_FIRST),
                Some(RAW_FIRST),
                Some(RAW_NEXT - 1),
                Some(RAW_FIRST),
            ),
            (
                Some(RAW_FIRST),
                Some(RAW_NEXT),
                Some(RAW_FIRST),
                Some(RAW_FIRST),
                Some(RAW_NEXT),
                Some(RAW_FIRST + 1),
            ),
        ] {
            assert!(raw_boundaries(a, b, c, d, e, f).is_err());
        }
    }

    #[test]
    fn retained_98265248_v7_pid1_requires_recorded_boot_iid_and_unique_success() {
        let event = json!({"_PID":"1","_UID":"0","UNIT":PRIOR_UNIT,"INVOCATION_ID":PRIOR_REPLAY_IID,
            "_BOOT_ID":PRIOR_BOOT,"MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448","__CURSOR":"cursor"});
        let bytes = serde_json::to_vec(&event).unwrap();
        pid1_events(
            &bytes,
            PRIOR_UNIT,
            PRIOR_REPLAY_IID,
            PRIOR_BOOT,
            Some("cursor"),
        )
        .unwrap();
        for key in [
            "_PID",
            "_UID",
            "UNIT",
            "INVOCATION_ID",
            "_BOOT_ID",
            "MESSAGE_ID",
            "__CURSOR",
        ] {
            let mut bad = event.clone();
            bad[key] = json!("foreign");
            assert!(
                pid1_events(
                    &serde_json::to_vec(&bad).unwrap(),
                    PRIOR_UNIT,
                    PRIOR_REPLAY_IID,
                    PRIOR_BOOT,
                    Some("cursor")
                )
                .is_err(),
                "{key}"
            );
        }
        let repeated = format!(
            "{}\n{}",
            String::from_utf8(bytes.clone()).unwrap(),
            String::from_utf8(bytes).unwrap()
        );
        assert!(
            pid1_events(
                repeated.as_bytes(),
                PRIOR_UNIT,
                PRIOR_REPLAY_IID,
                PRIOR_BOOT,
                None
            )
            .is_err()
        );
    }

    #[test]
    fn retained_98265248_v7_proof_drain_binds_exact_counts_invocations_and_cursor() {
        let plan = plan();
        let terminal = json!({"private_output":{"path":CURRENT_ARCHIVE,"sha256":"5".repeat(64)}});
        let proof = json!({"schema":"foundation-epoch227-adjacent-private-verification-completion-v1","epoch":227,
            "producer_invocation":plan.producer_invocation.as_str(),"terminal":reference(&format!("{CURRENT_STATE}/terminal.json"),&plan.terminal_sha256),
            "full_poh_verified":true,"verified":true,"positions":47893,"blocks":44900,"skipped_slots":2993,"terminal_blockhash":CURRENT_BLOCK,
            "archive":terminal["private_output"],"verifier_invocation":"6".repeat(32),"publication_authorized":false,
            "launch":reference(&format!("{CURRENT_VERIFY}/launch.json"),&"7".repeat(64))});
        proof_facts(&proof, &terminal, true, &plan).unwrap();
        for (key, value) in [
            ("positions", json!(40250)),
            ("blocks", json!(37800)),
            ("skipped_slots", json!(2450)),
            ("verifier_invocation", Value::Null),
            ("producer_invocation", json!(PRIOR_REPLAY_IID)),
            ("full_poh_verified", json!(false)),
            ("terminal", Value::Null),
        ] {
            let mut bad = proof.clone();
            bad[key] = value;
            assert!(proof_facts(&bad, &terminal, true, &plan).is_err(), "{key}");
        }
        let drain = json!({"completion":reference(&format!("{CURRENT_STATE}/verification-run-v1/completion.json"),&plan.verification_sha256),
            "launch":proof["launch"],"verifier_invocation":proof["verifier_invocation"],"publication_authorized":false,
            "pid1_success_cursor":format!("s=test;b={};i=1",plan.producer_boot_id),"boot_id":plan.producer_boot_id,"verifier_drained":true,"guarded_producer_closed":true});
        drain_facts(&drain, &proof, true, &plan).unwrap();
        for (key, value) in [
            ("completion", Value::Null),
            ("launch", Value::Null),
            ("verifier_invocation", Value::Null),
            ("boot_id", json!(PRIOR_BOOT)),
            ("pid1_success_cursor", json!("missing-boot")),
            ("verifier_drained", json!(false)),
            ("guarded_producer_closed", json!(false)),
        ] {
            let mut bad = drain.clone();
            bad[key] = value;
            assert!(drain_facts(&bad, &proof, true, &plan).is_err(), "{key}");
        }
    }

    #[test]
    fn retained_98265248_v7_terminal_and_verifier_owner_refuse_foreign_receipts() {
        let plan = plan();
        let good = json!({"schema":"foundation-epoch227-checkpoint-98265248-terminal-v1","epoch":227,
            "unit":CURRENT_UNIT,"invocation_id":plan.producer_invocation.as_str(),"launch":reference(&format!("{CURRENT_STATE}/launch.json"),plan.launch_sha256.as_str()),
            "producer_drained":true,"guard_drained":true,"exit_status":0,"protective_stop":null,
            "terminal_checkpoint_verified":true,"terminal_accounts_hash":CURRENT_ACCOUNTS,"terminal_blockhash":CURRENT_BLOCK,
            "private_output":{"path":CURRENT_ARCHIVE,"sha256":"5".repeat(64)},"publication_authorized":false});
        terminal_facts(&good, true, &plan).unwrap();
        for key in ["producer_invocation", "launch_sha256"] {
            let mut changed = serde_json::to_value(&plan).unwrap();
            changed[key] = json!("c".repeat(if key == "producer_invocation" { 32 } else { 64 }));
            let other: Plan = serde_json::from_value(changed).unwrap();
            other.validate().unwrap();
            assert!(terminal_facts(&good, true, &other).is_err());
        }
        for (key, value) in [
            ("unit", json!(PRIOR_UNIT)),
            ("invocation_id", json!(PRIOR_REPLAY_IID)),
            ("launch", Value::Null),
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("exit_status", json!(1)),
            ("protective_stop", json!({})),
            ("terminal_checkpoint_verified", json!(false)),
            ("terminal_accounts_hash", json!("foreign")),
            ("terminal_blockhash", json!(PRIOR_BLOCK)),
            ("publication_authorized", json!(true)),
        ] {
            let mut bad = good.clone();
            bad[key] = value;
            assert!(terminal_facts(&bad, true, &plan).is_err(), "{key}");
        }
        let iid = "6".repeat(32);
        let proof = json!({"launch":reference(&format!("{CURRENT_VERIFY}/launch.json"),&"7".repeat(64)),"verifier_invocation":iid});
        let launch = json!({"owner":{"Id":CURRENT_VERIFY_UNIT,"ControlGroup":format!("/system.slice/{CURRENT_VERIFY_UNIT}"),"InvocationID":iid},"publication_authorized":false});
        verifier_launch_facts(&proof, &launch, true).unwrap();
        for field in ["Id", "ControlGroup", "InvocationID"] {
            let mut bad = launch.clone();
            bad["owner"][field] = json!("foreign");
            assert!(
                verifier_launch_facts(&proof, &bad, true).is_err(),
                "{field}"
            );
        }
        let mut bad = proof;
        bad["launch"]["path"] = json!(format!("{PRIOR_VERIFY}/launch.json"));
        assert!(verifier_launch_facts(&bad, &launch, true).is_err());
    }

    fn checkpoint_line(row: &SegmentCheckpointSummary) -> String {
        format!(
            "historical checkpoint slot={} bank_hash={} accounts_hash={} last_blockhash={} capitalization={} transactions={} tick_height={} complete={} writes={} next_write_version={}\n",
            row.slot,
            row.bank_hash,
            row.accounts_hash,
            row.last_blockhash,
            row.capitalization,
            row.transaction_count,
            row.tick_height,
            row.slot_complete,
            row.write_count,
            row.next_write_version
        )
    }

    #[test]
    fn retained_98265248_v7_log_requires_all_six_prior_checkpoints_and_exact_terminal() {
        let expected = checkpoints().unwrap();
        let mut terminal = expected[&PRIOR_LAST_SLOT].clone();
        terminal.slot = LAST_SLOT;
        terminal.accounts_hash = CURRENT_ACCOUNTS.into();
        terminal.last_blockhash = CURRENT_BLOCK.into();
        terminal.next_write_version += 100;
        let prefix = expected.values().map(checkpoint_line).collect::<String>();
        let text = format!("{prefix}{}", checkpoint_line(&terminal));
        assert_eq!(
            replay_checkpoints(text.as_bytes(), &terminal)
                .unwrap()
                .len(),
            7
        );
        assert!(replay_checkpoints(prefix.as_bytes(), &terminal).is_err());
        let repeated = format!("{text}{}", checkpoint_line(&terminal));
        assert!(replay_checkpoints(repeated.as_bytes(), &terminal).is_err());
        for row in expected.values() {
            let mut changed = row.clone();
            changed.next_write_version += 3158681;
            let bad = text.replacen(&checkpoint_line(row), &checkpoint_line(&changed), 1);
            assert!(replay_checkpoints(bad.as_bytes(), &terminal).is_err());
        }
        let bad = text.replacen("writes=0 ", "writes=0 writes=0 ", 1);
        assert!(replay_checkpoints(bad.as_bytes(), &terminal).is_err());
    }

    #[test]
    fn retained_98265248_v7_manifests_keep_complete_prior_and_raw_cursor_lineage() {
        let old:HistoricalSegmentManifest=serde_json::from_str(include_str!(
            "../../../../jetstreamer-node/src/epoch227_checkpoint/retained_98265248-predecessor.json")).unwrap();
        let mut value = serde_json::to_value(&old).unwrap();
        value["output_slot_count"] = json!(47893);
        value["worker_executable_sha256"] = json!(CURRENT_WORKER_SHA);
        value["archive_sha256"] = json!("5".repeat(64));
        value["terminal"]["slot"] = json!(LAST_SLOT);
        value["terminal"]["accounts_hash"] = json!(CURRENT_ACCOUNTS);
        value["terminal"]["last_blockhash"] = json!(CURRENT_BLOCK);
        value["terminal"]["next_write_version"] = json!(RAW_NEXT + 100);
        value["emitted_raw_write_versions"]["end"] = json!(RAW_NEXT + 100);
        let new: HistoricalSegmentManifest = serde_json::from_value(value.clone()).unwrap();
        let prior = json!({"archive":{"sha256":PRIOR_ARCHIVE_SHA}});
        let proof = json!({"archive":{"sha256":"5".repeat(64)}});
        manifests(&old, &new, &prior, &proof).unwrap();
        for (path, changed) in [
            ("/output_slot_count", json!(40250)),
            ("/worker_executable_sha256", json!("0".repeat(64))),
            (
                "/emitted_raw_write_versions/start",
                json!(RAW_FIRST + 3158681),
            ),
            ("/emitted_raw_write_versions/end", json!(RAW_NEXT)),
            ("/bootstrap/next_write_version", json!(RAW_FIRST + 3158681)),
            ("/terminal/slot", json!(PRIOR_LAST_SLOT)),
            ("/terminal/next_write_version", json!(RAW_NEXT + 99)),
        ] {
            let mut bad = value.clone();
            *bad.pointer_mut(path).unwrap() = changed;
            assert!(
                manifests(&old, &serde_json::from_value(bad).unwrap(), &prior, &proof).is_err(),
                "{path}"
            );
        }
        let mut shortened = old.clone();
        shortened.output_slot_count = 24300;
        assert!(manifests(&shortened, &new, &prior, &proof).is_err());
    }

    #[test]
    fn retained_98265248_v7_semantic_comparison_rejects_transaction_or_event_order_drift() {
        use jetstreamer_horizon::{
            account_updates::AccountUpdateView,
            archive::{BlockNotification, SlotKind, SlotVisitor},
            transactions::Transaction,
        };
        fn capture(fee: u64, reverse: bool) -> Overlap {
            let mut visitor = Overlap::new(227, FIRST_SLOT..FIRST_SLOT + 1, ANCHOR_HASH, None);
            visitor.on_slot_start(FIRST_SLOT, SlotKind::Skipped);
            let mut tx = Transaction::new_boxed();
            tx.fee = fee;
            let mut updates = [(RAW_FIRST, [1]), (RAW_FIRST + 1, [2])];
            if reverse {
                updates.reverse();
            }
            for (raw, data) in &updates {
                tx.push_account_update(&AccountUpdateView {
                    pubkey: Default::default(),
                    owner: Default::default(),
                    lamports: 1,
                    executable: false,
                    rent_epoch: 0,
                    write_version: *raw,
                    data,
                })
                .unwrap();
            }
            visitor.on_transaction(FIRST_SLOT, 0, &tx);
            let mut block = BlockNotification::new_boxed();
            if let BlockNotification::Skipped(row) = block.as_mut() {
                row.slot = FIRST_SLOT;
            }
            visitor.on_block(&block, &[]);
            visitor
        }
        let good = capture(5000, false);
        normalized::compare("synthetic event predicate", &good, &capture(5000, false)).unwrap();
        assert!(
            normalized::compare("synthetic event predicate", &good, &capture(5001, false)).is_err()
        );
        assert!(
            normalized::compare("synthetic event predicate", &good, &capture(5000, true)).is_err()
        );
        // The same synthetic one-frame fixture cannot qualify the real strict route.
        assert!(compare_captures(&good, &capture(5000, false)).is_err());
    }
}
