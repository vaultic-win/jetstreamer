//! Complete retained epoch 266 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon266-115155416-retained-disk-dec12-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon266-115155416-retained-private-verification-v1";
const PROFILE: &str = "fb150aa1def9b73cfd7fbe3efcb8658954a5bb09b5cac0cce7c2047756290f37";
const SOURCE: &str = "/var/lib/jetstreamer/horizon266-115155416-retained-source-build-dec12-v1/output/source-candidate.json";
const SOURCE_SHA: &str = "f19c36ad4b9da942284dc7cf7d5efa66fc5e3d7e97168022e75916ec57f3eb5b";
const PRIOR_TERMINAL: &str = "56c4511c0c8dc09a06964c4f9de9ff0cf708e2c3bbcab8b699a62089cc1ec2d3";
const PRIOR_POH: &str = "00e8cc7c319bfea61e5e0d491b50550f967b6530c418a7258f2e62a1ace9574b";
const PRIOR_DRAIN: &str = "e9fa3d53402b1ee7a61bc3234ad3844002a0fd7d7a89cd70d87bbf9067b78ec3";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon266-115150480-retained-private-verification-v1";
const FIRST: u64 = 115_133_734;
const END: u64 = 115_155_416;
const OVERLAP_END: u64 = 115_150_480;
const ANCHOR: &str = "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd";
const LAST: &str = "CgFJ3J4szP84h7KfbEGKKduLAzPANWhpwBicSdhpLqrH";
const ACCOUNTS: &str = "HGTCpSDBsESkrGitfPv3rMkaXtWUV2RzKSWko425r2Qu";
const RAW_START: u64 = 188_195_934_302;
const RAW_OVERLAP_END: u64 = 188_252_779_262;
const CHECKPOINTS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_retained/epoch-hashes.txt"
);
fn evidence(reference: &Value, root: bool) -> Result<Value> {
    let r: Reference = serde_json::from_value(reference.clone())?;
    Ok(serde_json::from_slice(&bound_bytes(
        &r.path, &r.sha256, JSON_LIMIT, root,
    )?)?)
}
fn profile_ref() -> Reference {
    Reference::new(Path::new(STATE).join("profile.json"), PROFILE)
}
fn valid_iid(value: &Value) -> bool {
    value
        .as_str()
        .is_some_and(|s| hex(s, 32) && s.bytes().any(|b| b != b'0'))
}

fn source_policy(profile: &Value, src: &Value) -> Result<()> {
    ensure!(
        profile["schema"] == "foundation-epoch266-115155416-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 266
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["expected_positions"] == 21683
            && profile["expected_poh_blocks"] == 17200
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["normalization_authorized"] == false
            && profile["publication_authorized"] == false,
        "foreign retained epoch 266 profile"
    );
    let strict = &src["overlap"];
    let new = &src["new_segment"];
    ensure!(
        src["schema"] == "foundation-266-115155416-retained-source-candidate-v1"
            && src["source_inputs"]["sha256"]
                == "d48ff17c9ef3a4de5b10761ffdf978412dca470292c3537e8a2da66deeb2ce1c"
            && src["positions"] == 21683
            && src["blocks"] == 17200
            && src["skips"] == 4483
            && src["indexed_bytes"] == 15_702_463_289u64
            && src["first_slot"] == FIRST
            && src["last_slot"] == END
            && strict["first"] == FIRST
            && strict["last"] == OVERLAP_END
            && strict["positions"] == 16747
            && strict["blocks"] == 13200
            && strict["skips"] == 3547
            && strict["strict_comparison_required"] == true
            && src["cursor_policy"]["historical_delta_may_be_applied"] == false
            && strict["all_ten_checkpoint_fields_required"] == true
            && src["cursor_policy"]["normalize"] == false
            && profile["strict_overlap_reference"] == strict["checkpoint"]
            && strict["checkpoint"] == src["cursor_policy"]["seam"]
            && strict["intermediate_checkpoint"] == src["cursor_policy"]["intermediate"]
            && strict["older_intermediate_checkpoint"]
                == src["cursor_policy"]["older_intermediate"]
            && profile["older_intermediate_checkpoint"] == strict["older_intermediate_checkpoint"]
            && profile["intermediate_checkpoint"] == strict["intermediate_checkpoint"]
            && profile["strict_overlap_first_slot"] == FIRST
            && profile["strict_overlap_last_slot"] == OVERLAP_END
            && profile["strict_overlap_positions"] == 16747
            && profile["strict_overlap_blocks"] == 13200
            && profile["strict_overlap_skips"] == 3547
            && src["cursor_policy"]["cold"]["next_write_version"] == RAW_START
            && profile["strict_overlap_reference"]["next_write_version"] == RAW_OVERLAP_END
            && profile["bootstrap_bank_witness"] == src["cold_bank"]
            && profile["predecessor_poh_drain"] == src["closed_predecessor"]["drain"]
            && new["positions"] == 4936
            && new["blocks"] == 4000
            && new["skips"] == 936
            && new["last"] == END
            && new["first"] == OVERLAP_END + 1
            && src["target_snapshot"]["row"]["metadata"]["name"]
                .as_str()
                .is_some_and(|name| name.ends_with(&format!("snapshot-{END}-{ACCOUNTS}.tar.zst")))
            && src["finalized_edges"][END.to_string()]["blockhash"] == LAST
            && src["target_snapshot"]["fresh_metadata_authenticated"] == false
            && src["snapshot_payload_read"] == false,
        "foreign retained source or seam"
    );
    Ok(())
}
pub(crate) fn source() -> Result<Value> {
    let profile = profile_ref().read()?;
    let sref = Reference::new(SOURCE, SOURCE_SHA);
    ensure!(profile["source"] == json!(sref), "foreign source path");
    let src = sref.read()?;
    source_policy(&profile, &src)?;
    let slots = src["finalized_new_slots"]
        .as_array()
        .context("finalized slots")?
        .iter()
        .map(|v| v.as_u64().context("slot number"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        slots.len() == 4000
            && slots.first() == Some(&(OVERLAP_END + 1))
            && slots.last() == Some(&END)
            && slots.windows(2).all(|p| p[0] < p[1])
            && src["new_segment"]["blocks"] == 4000
            && src["finalized_edges"]["115150481"]["parentSlot"] == OVERLAP_END
            && src["finalized_edges"]["115150481"]["previousBlockhash"]
                == src["overlap"]["checkpoint"]["last_blockhash"],
        "invalid finalized slot set or seam"
    );
    let names: Reference = serde_json::from_value(profile["checkpoint_names"].clone())?;
    ensure!(
        bound_bytes(&names.path, &names.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "checkpoint names"
    );
    let bank = evidence(&src["cold_bank"], true)?;
    let cold = &bank["result"]["checkpoint"];
    let (_, prior, _, _, _) = prior_closure()?;
    ensure!(
        bank["result"]["comparison"]["consensus_match"] == true
            && bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && cold == &src["cursor_policy"]["cold"]
            && cold == &prior["private_output"]["bootstrap_checkpoint"]
            && cold["next_write_version"] == RAW_START
            && cold["write_count"] == 0
            && src["overlap"]["checkpoint"] == prior["private_output"]["terminal_checkpoint"]
            && src["overlap"]["checkpoint"]["next_write_version"] == RAW_OVERLAP_END
            && src["overlap"]["checkpoint"]["write_count"] == 1606,
        "cold restore or warm seam changed"
    );
    Ok(
        json!({"profile":profile_ref(),"source":sref,"positions":21683,"blocks":17200,"skipped_slots":4483,
          "overlap_positions":16747,"new_positions":4936,"checkpoint_names":names,"publication_authorized":false}),
    )
}

fn terminal_policy(t: &Value, scope: &Hourly, count: u64) -> Result<()> {
    ensure!(
        t["schema"] == scope.terminal_schema
            && t["epoch"] == 266
            && t["unit"] == scope.unit
            && valid_iid(&t["invocation_id"])
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["bootstrap_slot"] == scope.bootstrap
            && t["first_recorded_slot"] == scope.first_record
            && t["last_slot"] == scope.last
            && t["recorded_positions"] == count
            && t["publication_authorized"] == false
            && t["producer"]["Id"] == scope.unit
            && t["producer"]["InvocationID"] == t["invocation_id"]
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["Result"] == "success",
        "unclosed or foreign retained terminal"
    );
    let p = &t["private_output"];
    ensure!(
        p["native_manifest_complete_verified"] == true
            && p["archive"]["path"] == format!("{}/{}", scope.root, scope.archive)
            && p["manifest"]["path"] == format!("{}/{}.segment.json", scope.root, scope.archive)
            && p["terminal_checkpoint"]["slot"] == scope.last
            && p["terminal_checkpoint"]["slot_complete"] == true
            && p["terminal_checkpoint"]["last_blockhash"] == scope.terminal_block
            && p["terminal_checkpoint"]["accounts_hash"] == scope.terminal_accounts,
        "foreign retained output"
    );
    Ok(())
}

fn recheck_outputs(t: &Value) -> Result<()> {
    for key in ["archive", "manifest"] {
        let row = &t["private_output"][key];
        let path = Path::new(string(row, "path")?);
        let (f, id) = open_source(path)?;
        let metadata = f.metadata()?;
        ensure!(
            metadata.uid() == 1000
                && metadata.gid() == 1000
                && metadata.mode() & 0o7777 == 0o600
                && metadata.nlink() == 1,
            "retained output custody changed"
        );
        ensure!(
            json!(id) == row["identity"],
            "retained output identity drift"
        );
        unchanged(path, &f, id)?;
    }
    Ok(())
}

pub(crate) fn terminal(sha: &str) -> Result<Value> {
    let scope = &EPOCH266_115155416_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 21683)?;
    source()?;
    let launch = evidence(&t["launch"], true)?;
    ensure!(
        launch["unit"] == scope.unit
            && launch["invocation_id"] == t["invocation_id"]
            && launch["profile"] == json!(profile_ref()),
        "foreign retained registration"
    );
    let exit = evidence(&t["pid1_exit"], true)?;
    ensure!(
        exit["launch"] == t["launch"] && exit["producer_invocation"] == t["invocation_id"],
        "foreign retained PID1 exit"
    );
    let input = open_hourly_overlap(scope, &t["private_output"])?;
    let profile = profile_ref().read()?;
    let bank = evidence(&profile["bootstrap_bank_witness"], true)?;
    ensure!(
        json!(input.manifest.bootstrap) == bank["result"]["checkpoint"],
        "restored raw cursor changed"
    );
    recheck_outputs(&t)?;
    Ok(t)
}

fn poh_policy(
    tref: &Reference,
    t: &Value,
    poh: &Value,
    positions: u64,
    blocks: u64,
    skips: u64,
) -> Result<()> {
    ensure!(
        poh["terminal"] == json!(tref)
            && poh["producer_invocation"] == t["invocation_id"]
            && valid_iid(&poh["verifier_invocation"])
            && poh["archive"] == t["private_output"]["archive"]
            && poh["manifest"] == t["private_output"]["manifest"]
            && poh["full_poh_verified"] == true
            && poh["positions"] == positions
            && poh["blocks"] == blocks
            && poh["skipped_slots"] == skips
            && poh["publication_authorized"] == false,
        "incomplete or foreign full PoH"
    );
    Ok(())
}
fn prior_closure() -> Result<(Reference, Value, Reference, Value, Reference)> {
    let scope = &EPOCH266_115150480_RETAINED_DISK;
    let t = Reference::new(Path::new(scope.state).join("terminal.json"), PRIOR_TERMINAL);
    let p = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_POH);
    let d = Reference::new(
        Path::new(OLD_VERIFY).join("verified-drain.json"),
        PRIOR_DRAIN,
    );
    let terminal = t.read()?;
    let poh = p.read()?;
    let drain = d.read()?;
    terminal_policy(&terminal, scope, 16747)?;
    poh_policy(&t, &terminal, &poh, 16747, 13200, 3547)?;
    ensure!(
        poh["schema"] == "foundation-epoch266-115150480-independent-private-full-and-overlap-v1"
            && terminal["invocation_id"] == "d94a38175527494da9d1b778b4ed5f74"
            && poh["verifier_invocation"] == "27625e970ce7413d8a3ef6115dea55fa"
            && drain["verifier_invocation"] == poh["verifier_invocation"]
            && drain["completion"] == json!(p)
            && drain["launch"] == poh["launch"]
            && drain["guarded_producer_closed"] == true
            && drain["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s="))
            && drain["publication_authorized"] == false,
        "foreign closed predecessor"
    );
    let prior_full = Reference::new(
        Path::new(OLD_VERIFY).join("poh-completion.json"),
        "130afd0b882028606301189257e9a74f18834b3613056189b9755b50f30f424c",
    );
    let prior_strict = Reference::new(
        Path::new(OLD_VERIFY).join("strict-overlap.json"),
        "8ab52f09ff43414352fb1ed86e4126dab56bb9e916000e693d5c1e8456a98150",
    );
    let strict = prior_strict.read()?;
    poh_policy(&t, &terminal, &prior_full.read()?, 16747, 13200, 3547)?;
    ensure!(
        poh["strict_overlap_verified"] == true
            && poh["full_poh"] == json!(prior_full)
            && poh["strict_overlap"] == json!(prior_strict)
            && strict["strict_overlap_accepted"] == true
            && strict["successor"] == json!(t)
            && strict["successor_full_poh"] == json!(prior_full)
            && strict["positions"] == 10029
            && strict["blocks"] == 7400
            && strict["skipped_slots"] == 2629
            && strict["raw_write_start"] == RAW_START
            && strict["raw_write_end_exclusive"] == 188_224_526_877u64,
        "predecessor strict overlap or full PoH differs"
    );
    recheck_outputs(&terminal)?;
    Ok((t, terminal, p, poh, d))
}

pub(crate) fn overlap(terminal_sha: &str, poh_sha: &str) -> Result<Value> {
    require_root()?;
    let next_ref = Reference::new(Path::new(STATE).join("terminal.json"), terminal_sha);
    let next = terminal(terminal_sha)?;
    let full_ref = Reference::new(Path::new(VERIFY).join("poh-completion.json"), poh_sha);
    let full = full_ref.read()?;
    let verifier = evidence(&full["launch"], true)?;
    ensure!(
        verifier["owner"]["InvocationID"] == full["verifier_invocation"]
            && valid_iid(&full["verifier_invocation"])
            && verifier["terminal"] == json!(next_ref),
        "foreign running verifier launch"
    );
    ensure!(
        full["schema"] == "foundation-epoch266-115155416-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 21683, 17200, 4483)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH266_115150480_RETAINED_DISK;
    let successor = &EPOCH266_115155416_RETAINED_DISK;
    // Same capture implementation as prior qualified overlap: hash exact archives, then
    // compare every normalized slot/account/transaction/entry in the selected prefix.
    // Raw boundaries must also match; no boundary history or reordered-leaf exception.
    let src = Reference::new(SOURCE, SOURCE_SHA).read()?;
    let old_input = open_hourly_overlap(prior, &old["private_output"])?;
    let new_input = open_hourly_overlap(successor, &next["private_output"])?;
    ensure!(
        json!(old_input.manifest.bootstrap) == src["cursor_policy"]["cold"]
            && json!(new_input.manifest.bootstrap) == src["cursor_policy"]["cold"]
            && json!(old_input.manifest.terminal) == src["overlap"]["checkpoint"],
        "foreign checkpoint"
    );
    let seam: SegmentCheckpointSummary =
        serde_json::from_value(src["overlap"]["checkpoint"].clone())?;
    let message = checkpoint_message(&seam);
    ensure!(
        successor.intermediate.len() == 3
            && &successor.intermediate[..2] == prior.intermediate
            && successor.intermediate[2].0 == OVERLAP_END
            && successor.intermediate[2].1 == message,
        "all ten seam checkpoint fields must be native gates"
    );
    for (scope, row, input) in [(prior, &old, &old_input), (successor, &next, &new_input)] {
        ensure!(
            row["schema"] == scope.terminal_schema
                && row["epoch"] == 266
                && row["unit"] == scope.unit
                && row["first_recorded_slot"] == FIRST
                && row["last_slot"] == scope.last
                && row["recorded_positions"] == scope.last - FIRST + 1
                && row["private_output"]["native_manifest_complete_verified"] == true,
            "native terminal scope"
        );
        let captured: UnitState = serde_json::from_value(row["producer"].clone())?;
        let invocation = string(row, "invocation_id")?;
        let pid = u32::try_from(row["producer_pid"].as_u64().context("producer PID")?)?;
        ensure!(
            row["producer"]["InvocationID"] == invocation
                && row["producer"]["ExecMainPID"] == pid.to_string(),
            "captured producer"
        );
        let actor = exit::Producer {
            unit: scope.unit,
            invocation,
            pid,
            node: Path::new(scope.node),
        };
        check_native_events(
            scope,
            row["private_output"]["native_events"]
                .as_array()
                .context("native events")?,
            &actor,
            string(row, "boot_id")?,
            &captured,
            &input.manifest,
            &input.manifest_path,
        )?;
    }
    let (before, before_manifest) =
        capture_bound_hourly_overlap(prior, prior, ANCHOR, old_input, None)?;
    let (after, after_manifest) =
        capture_bound_hourly_overlap(successor, prior, ANCHOR, new_input, None)?;
    ensure!(
        before_manifest.bootstrap == after_manifest.bootstrap
            && before.versions.first_raw == Some(RAW_START)
            && before.versions.next_raw == Some(RAW_OVERLAP_END)
            && before.versions.first_raw == after.versions.first_raw
            && before.versions.next_raw == after.versions.next_raw,
        "retained overlap bootstrap or raw write-version boundaries changed"
    );
    let normalized =
        normalized::compare("epoch266 retained 115150480 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch266-115155416-strict-retained-overlap-v1","epoch":266,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":16747,"blocks":13200,"skipped_slots":3547,
  "raw_write_start":before.versions.first_raw,"raw_write_end_exclusive":before.versions.next_raw,
  "normalized_sha256":sha256_hex_string(&normalized),"strict_overlap_accepted":true,"publication_authorized":false}),
    )
}

fn transcript_policy(text: &str) -> Result<()> {
    let lines = text.lines().collect::<Vec<_>>();
    let once = |expected: &str| -> Result<()> {
        ensure!(
            lines.iter().filter(|line| **line == expected).count() == 1,
            "missing or repeated transcript line {expected}"
        );
        Ok(())
    };
    for (label, expected) in [
        ("slots (blk+skipped)", 21683),
        ("slot frames visited", 21683),
        ("blocks", 17200),
        ("skipped slots", 4483),
    ] {
        let prefix = format!("  {label}:");
        let values = lines
            .iter()
            .filter_map(|s| s.strip_prefix(&prefix))
            .collect::<Vec<_>>();
        ensure!(
            values.len() == 1 && values[0].trim().replace(',', "").parse::<u64>()? == expected,
            "wrong {label}"
        );
    }
    let headers = lines
        .iter()
        .filter(|s| s.starts_with("full PoH verify:"))
        .collect::<Vec<_>>();
    ensure!(headers.len() == 1, "missing or duplicate PoH header");
    let buckets = headers[0]
        .strip_prefix("full PoH verify: epoch=266 slot_start=115133734 slot_count=21683 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 17,200 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 17,200 blocks")?;
    once(
        "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
    )?;
    ensure!(
        lines
            .iter()
            .filter(|s| s.trim_start()
                == format!("chain anchor:        slot=115133733 blockhash={ANCHOR}"))
            .count()
            == 1,
        "wrong chain anchor"
    );
    once(&format!(
        "CANONICAL TERMINAL OK: expected slot={END} blockhash={LAST}, actual=Some(ChainPoint {{ slot: {END}, blockhash: {LAST} }})"
    ))?;
    for (label, expected) in [
        (
            "first block:",
            format!(
                "slot=115133734 parent_slot=115133733 parent_blockhash={ANCHOR} blockhash=A8EXjvFf1X62yhqk3ixLb7eBSsKEA5dVCk3FWBjXByXG"
            ),
        ),
        (
            "last block:",
            format!(
                "slot=115155416 parent_slot=115155415 parent_blockhash=4C8Tqj8Dd4DAwpg98rt1FruU5ocrZo36Po5p4ggfo99r blockhash={LAST}"
            ),
        ),
    ] {
        let found = lines
            .iter()
            .filter_map(|s| s.trim_start().strip_prefix(label))
            .collect::<Vec<_>>();
        ensure!(
            found.len() == 1 && found[0].trim() == expected,
            "foreign block edge"
        );
    }
    Ok(())
}
pub(crate) fn transcript(path: &Path, sha: &str) -> Result<Value> {
    let bytes = bound_bytes(path, sha, 24 << 20, true)?;
    transcript_policy(std::str::from_utf8(&bytes)?)?;
    Ok(
        json!({"positions":21683,"blocks":17200,"skipped_slots":4483,"transcript_verified":true,"publication_authorized":false}),
    )
}
fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch266-115155416-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 16747
            && c["positions"] == 21683
            && c["blocks"] == 17200
            && c["skipped_slots"] == 4483
            && valid_iid(&c["producer_invocation"])
            && valid_iid(&c["verifier_invocation"])
            && c["publication_authorized"] == false,
        "incomplete retained verification completion"
    );
    for key in [
        "launch",
        "terminal",
        "verifier_invocation",
        "producer_invocation",
        "reader",
        "archive",
        "manifest",
        "stdout",
        "stderr",
        "positions",
        "blocks",
        "skipped_slots",
        "full_poh_verified",
        "publication_authorized",
    ] {
        ensure!(
            !c[key].is_null() && c[key] == poh[key],
            "retained PoH completion changed: {key}"
        );
    }
    ensure!(
        overlap["schema"] == "foundation-epoch266-115155416-strict-retained-overlap-v1"
            && overlap["epoch"] == 266
            && overlap["successor"] == c["terminal"]
            && overlap["successor_full_poh"] == c["full_poh"]
            && overlap["successor_invocation"] == c["producer_invocation"]
            && overlap["successor_archive"] == c["archive"]
            && overlap["predecessor"]["sha256"] == PRIOR_TERMINAL
            && overlap["predecessor_full_poh"]["sha256"] == PRIOR_POH
            && overlap["predecessor_verified_drain"]["sha256"] == PRIOR_DRAIN
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == OVERLAP_END
            && overlap["positions"] == 16747
            && overlap["blocks"] == 13200
            && overlap["skipped_slots"] == 3547
            && overlap["strict_overlap_accepted"] == true
            && overlap["normalized_sha256"]
                .as_str()
                .is_some_and(|v| hex(v, 64))
            && overlap["raw_write_start"] == RAW_START
            && overlap["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && overlap["publication_authorized"] == false,
        "strict retained overlap missing or foreign"
    );
    Ok(())
}

pub(crate) fn completion(sha: &str) -> Result<Value> {
    let reference = Reference::new(Path::new(VERIFY).join("completion.json"), sha);
    let c = reference.read()?;
    let full_ref: Reference = serde_json::from_value(c["full_poh"].clone())?;
    let overlap_ref: Reference = serde_json::from_value(c["strict_overlap"].clone())?;
    ensure!(
        full_ref.path == Path::new(VERIFY).join("poh-completion.json")
            && overlap_ref.path == Path::new(VERIFY).join("strict-overlap.json"),
        "foreign retained proof locations"
    );
    let full = full_ref.read()?;
    let overlap = overlap_ref.read()?;
    completion_policy(&c, &full, &overlap)?;
    let t = terminal(string(&c["terminal"], "sha256")?)?;
    let terminal_ref: Reference = serde_json::from_value(c["terminal"].clone())?;
    poh_policy(&terminal_ref, &t, &full, 21683, 17200, 4483)?;
    let out: Reference = serde_json::from_value(c["stdout"].clone())?;
    transcript(&out.path, &out.sha256)?;
    let (_, old, _, _, _) = prior_closure()?;
    ensure!(
        overlap["predecessor_archive"] == old["private_output"]["archive"],
        "old retained archive changed"
    );
    recheck_outputs(&t)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"completion":reference,"full_poh":full_ref,"strict_overlap":overlap_ref,
 "positions":21683,"overlap_positions":16747,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires sealed epoch 266 profile, actual source pages and completed predecessor"]
    fn retained_266_validates_the_complete_source_and_previous_full_poh() {
        let actual = source().unwrap();
        assert_eq!(actual["positions"], 21683);
        assert_eq!(actual["overlap_positions"], 16747);
        let profile = profile_ref().read().unwrap();
        let source = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        for field in [
            "strict_overlap_reference",
            "intermediate_checkpoint",
            "older_intermediate_checkpoint",
            "normalization_authorized",
            "bootstrap_bank_witness",
            "predecessor_poh_drain",
            "expected_terminal_accounts_hash",
        ] {
            let mut changed = profile.clone();
            changed[field] = Value::Null;
            assert!(source_policy(&changed, &source).is_err(), "{field}");
        }
        for field in [
            "slot",
            "bank_hash",
            "accounts_hash",
            "last_blockhash",
            "capitalization",
            "transaction_count",
            "tick_height",
            "slot_complete",
            "write_count",
            "next_write_version",
        ] {
            for checkpoint in [
                "checkpoint",
                "intermediate_checkpoint",
                "older_intermediate_checkpoint",
            ] {
                let mut changed = source.clone();
                changed["overlap"][checkpoint][field] = Value::Null;
                assert!(
                    source_policy(&profile, &changed).is_err(),
                    "{checkpoint}.{field}"
                );
            }
        }
        for field in ["normalize", "historical_delta_may_be_applied"] {
            let mut changed = source.clone();
            changed["cursor_policy"][field] = json!(true);
            assert!(source_policy(&profile, &changed).is_err(), "{field}");
        }
        let (prior, terminal, _, poh, _) = prior_closure().unwrap();
        for field in [
            "archive",
            "manifest",
            "producer_invocation",
            "verifier_invocation",
            "terminal",
            "full_poh_verified",
            "positions",
            "blocks",
            "skipped_slots",
        ] {
            let mut changed = poh.clone();
            changed[field] = Value::Null;
            assert!(
                poh_policy(&prior, &terminal, &changed, 16747, 13200, 3547).is_err(),
                "{field}"
            );
        }
    }

    #[test]
    fn retained_266_completion_rejects_partial_or_foreign_full_and_strict_evidence() {
        let reference =
            |label: &str| json!({"path":format!("/synthetic/{label}"),"sha256":"a".repeat(64)});
        let mut c = json!({
            "schema":"foundation-epoch266-115155416-independent-private-full-and-overlap-v1",
            "full_poh_verified":true,"strict_overlap_verified":true,"overlap_positions":16747,
            "positions":21683,"blocks":17200,"skipped_slots":4483,
            "producer_invocation":"b".repeat(32),"verifier_invocation":"c".repeat(32),
            "full_poh":reference("poh"),"publication_authorized":false
        });
        for key in [
            "launch", "terminal", "reader", "archive", "manifest", "stdout", "stderr",
        ] {
            c[key] = reference(key);
        }
        let poh = c.clone();
        let overlap = json!({
            "schema":"foundation-epoch266-115155416-strict-retained-overlap-v1","epoch":266,
            "successor":c["terminal"],"successor_full_poh":c["full_poh"],
            "successor_invocation":c["producer_invocation"],"successor_archive":c["archive"],
            "predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},
            "predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,
            "last_slot":OVERLAP_END,"positions":16747,"blocks":13200,"skipped_slots":3547,
            "strict_overlap_accepted":true,"normalized_sha256":"d".repeat(64),
            "raw_write_start":RAW_START,"raw_write_end_exclusive":RAW_OVERLAP_END,
            "publication_authorized":false
        });
        completion_policy(&c, &poh, &overlap).unwrap();
        for key in [
            "schema",
            "full_poh_verified",
            "strict_overlap_verified",
            "overlap_positions",
            "positions",
            "blocks",
            "skipped_slots",
            "producer_invocation",
            "verifier_invocation",
            "launch",
            "terminal",
            "reader",
            "archive",
            "manifest",
            "stdout",
            "stderr",
        ] {
            let mut changed = c.clone();
            changed[key] = Value::Null;
            assert!(
                completion_policy(&changed, &poh, &overlap).is_err(),
                "completion {key}"
            );
        }
        for key in [
            "positions",
            "blocks",
            "skipped_slots",
            "launch",
            "terminal",
            "reader",
            "archive",
            "manifest",
            "stdout",
            "stderr",
            "producer_invocation",
            "verifier_invocation",
        ] {
            let mut changed = poh.clone();
            changed[key] = Value::Null;
            assert!(
                completion_policy(&c, &changed, &overlap).is_err(),
                "PoH {key}"
            );
        }
        for key in [
            "schema",
            "epoch",
            "successor",
            "successor_full_poh",
            "successor_invocation",
            "successor_archive",
            "predecessor",
            "predecessor_full_poh",
            "predecessor_verified_drain",
            "first_slot",
            "last_slot",
            "positions",
            "blocks",
            "skipped_slots",
            "raw_write_start",
            "raw_write_end_exclusive",
            "normalized_sha256",
            "strict_overlap_accepted",
        ] {
            let mut changed = overlap.clone();
            changed[key] = Value::Null;
            assert!(
                completion_policy(&c, &poh, &changed).is_err(),
                "overlap {key}"
            );
        }
        let mut translated = overlap.clone();
        translated["raw_write_end_exclusive"] = json!(188_224_526_877u64);
        assert!(completion_policy(&c, &poh, &translated).is_err());
        let mut published = c.clone();
        published["publication_authorized"] = json!(true);
        assert!(completion_policy(&published, &poh, &overlap).is_err());
    }

    #[test]
    fn retained_266_transcript_rejects_foreign_coverage_anchor_and_terminal() {
        let transcript = format!(
            "full PoH verify: epoch=266 slot_start=115133734 slot_count=21683 buckets=1 threads=2\n  slots (blk+skipped): 21,683\n  slot frames visited: 21,683\n  blocks: 17,200\n  skipped slots: 4483\n  PoH recompute: 17,200 OK, 0 mismatched\n  blockhash chain intact across all 17,200 blocks\n  first block: slot=115133734 parent_slot=115133733 parent_blockhash={ANCHOR} blockhash=A8EXjvFf1X62yhqk3ixLb7eBSsKEA5dVCk3FWBjXByXG\n  last block: slot=115155416 parent_slot=115155415 parent_blockhash=4C8Tqj8Dd4DAwpg98rt1FruU5ocrZo36Po5p4ggfo99r blockhash={LAST}\n  chain anchor:        slot=115133733 blockhash={ANCHOR}\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nCANONICAL TERMINAL OK: expected slot={END} blockhash={LAST}, actual=Some(ChainPoint {{ slot: {END}, blockhash: {LAST} }})\n"
        );
        transcript_policy(&transcript).unwrap();
        for (original, replacement) in [
            ("actual=Some", "actual=None"),
            ("slots (blk+skipped): 21,683", "slots (blk+skipped): 16,747"),
            ("skipped slots: 4483", "skipped slots: 841"),
            ("parent_slot=115155415", "parent_slot=115155414"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=3"),
            (ANCHOR, LAST),
        ] {
            assert!(transcript_policy(&transcript.replace(original, replacement)).is_err());
        }
    }
}
