//! Complete retained epoch 230 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v2";
const VERIFY: &str = "/var/lib/jetstreamer/horizon230-99689371-retained-private-verification-v2";
const PROFILE: &str = "9cea3795a897fa81481503a3e202b41b982b02fb5b67083f2dc03cf897a222f1";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon230-99689371-retained-workerless-dec12-v2/source-candidate.json";
const SOURCE_SHA: &str = "2b5adc8b755c6ba444ab132ba6cc8e173d47c7f367ed4828d13ecbe86e2f5518";
const PRIOR_TERMINAL: &str = "27748bdf2e6af2bd825bd9d70a88e866e9859eadc427e0d9c27be9f415132c34";
const PRIOR_POH: &str = "7baf75ce8d774cfaee78185823bdfa7d9980b87d3cb731972bc344edd71b7b5d";
const PRIOR_DRAIN: &str = "0bb714c34cecbef17ad100e417c137e191c6839f188ac458891806efb435ef20";
const OLD_VERIFY: &str = "/var/lib/jetstreamer/horizon230-99681184-retained-private-verification-v1";
const FIRST: u64 = 99_665_645;
const END: u64 = 99_689_371;
const OVERLAP_END: u64 = 99_681_184;
const ANCHOR: &str = "5RnP4tgWFkQpNGBH4E6DHgmtuioo7Px8Us4uXdnbrYf2";
const LAST: &str = "372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM";
const ACCOUNTS: &str = "2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN";
const RAW_START: u64 = 117_325_814_527;
const RAW_OVERLAP_END: u64 = 117_377_034_019;
const CHECKPOINTS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99689371_retained_retry/epoch-hashes.txt"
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
        profile["schema"] == "foundation-epoch230-99689371-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 230
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["expected_positions"] == 23727
            && profile["expected_poh_blocks"] == 22500
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["normalized_history_accepted"] == false
            && profile["publication_authorized"] == false,
        "foreign retained epoch 230 profile"
    );
    ensure!(
        src["schema"] == "foundation-230-99689371-retained-source-candidate-v1"
            && src["bootstrap_slot"] == FIRST - 1 && src["first_slot"] == FIRST
            && src["new_first_slot"] == OVERLAP_END + 1 && src["last_slot"] == END
            && src["full"] == json!({"positions":23727,"blocks":22500,"skips":1227,"indexed_bytes":19400465774u64})
            && src["overlap"] == json!({"positions":15540,"blocks":14700,"skips":840,"indexed_bytes":12646148222u64})
            && src["new"] == json!({"positions":8187,"blocks":7800,"skips":387,"indexed_bytes":6754317552u64})
            && src["strict_all_record_fields_required"] == true && src["raw_write_translation"] == false
            && src["target_blockhash"] == LAST && src["fresh_gcs_metadata"] == false
            && src["target_metadata"]["metadata"]["bucket"] == "mainnet-beta-ledger-europe-fr2"
            && src["target_metadata"]["metadata"]["generation"] == "1633495975910378"
            && src["snapshot_payload_bytes_to_transfer"] == 0 && src["publication_authorized"] == false
            && profile["intermediate_checkpoint"] == src["intermediate"]
            && profile["required_warm_seam"] == src["seam"]
            && profile["strict_overlap_required"]["raw_write_start"] == RAW_START
            && profile["strict_overlap_required"]["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && profile["bootstrap_custody"] == src["bootstrap_custody"]
            && !profile["bootstrap_bank_witness"].is_null()
            && profile["predecessor_terminal"] == src["closed_predecessor"]["terminal"]
            && profile["predecessor_poh_drain"] == src["closed_predecessor"]["drain"]
            && profile["predecessor_strict_overlap"] == src["closed_predecessor"]["strict_overlap"]
            && profile["predecessor_full_poh"] == src["closed_predecessor"]["full_poh"],
        "foreign retained source or overlap scope"
    );
    Ok(())
}

fn check_slots(q: &Value, low: u64, high: u64, blocks: usize) -> Result<()> {
    ensure!(
        q["first_slot"] == low
            && q["last_slot"] == high
            && q["finalized_blocks"] == blocks as u64
            && q["raw_index_census_verified"] == true
            && q["finalized_rpc_census_checked"] == true
            && q["fresh_gcs_metadata_authenticated"] == true,
        "unverified source proposal"
    );
    let mut slots = Vec::new();
    for first in (low..=high).step_by(256) {
        let last = (first + 255).min(high);
        let key = format!("slots-{first}-{last}.json");
        let page = evidence(&q["source_evidence"][key.as_str()], false)?;
        let batch = page["slots"].as_array().context("finalized page")?;
        ensure!(
            page["low"] == first && page["high"] == last && page["commitment"] == "finalized",
            "unexpected finalized page"
        );
        for item in batch {
            let slot = item.as_u64().context("slot number")?;
            ensure!(
                (first..=last).contains(&slot) && slots.last().is_none_or(|prior| *prior < slot),
                "unordered or out of range"
            );
            slots.push(slot);
        }
    }
    ensure!(
        slots.len() == blocks
            && slots.first() == Some(&low)
            && slots.last() == Some(&high)
            && json!(slots) == q["finalized_slots"],
        "finalized slots differ"
    );
    Ok(())
}

pub(crate) fn source() -> Result<Value> {
    let profile = profile_ref().read()?;
    let sref = Reference::new(SOURCE, SOURCE_SHA);
    ensure!(profile["source"] == json!(sref), "foreign source path");
    let src = sref.read()?;
    source_policy(&profile, &src)?;
    let packet = evidence(&src["source_inputs"], true)?;
    let build = evidence(&profile["source_compiler_acceptance"], true)?;
    ensure!(build["actual_source_validation_succeeded"] == true && build["cgroup_drained"] == true
        && build["normal_test_count"] == 6 && build["tests_passed"] == true
        && build["build_checkout_revision"] == "4ff9d75e4e691486fedec1b594c40f473f41527f"
        && build["proposal"]["sha256"] == SOURCE_SHA && packet["bank"] == profile["bootstrap_bank_witness"]
        && packet["target"] == src["target_metadata"], "foreign Rust source qualification");
    let a = evidence(&packet["prefix_source"], true)?;
    let b = evidence(&packet["suffix_source"], true)?;
    check_slots(&a, FIRST, 99_673_304, 7200)?;
    check_slots(&b, 99_673_305, OVERLAP_END, 7500)?;
    let suffix = evidence(&packet["census"], true)?;
    ensure!(b["previous_source"] == packet["prefix_source"] && a["raw_index"] == b["raw_index"]
        && b["raw_index"] == suffix["raw_index"] && a["edges"]["99673304"] == b["edges"]["99673304"]
        && b["edges"]["99673305"]["parentSlot"] == 99_673_304
        && b["edges"]["99673305"]["previousBlockhash"] == a["edges"]["99673304"]["blockhash"]
        && suffix["edges"]["99681185"]["previousBlockhash"] == b["edges"]["99681184"]["blockhash"]
        && suffix["edges"]["99681185"]["parentSlot"] == OVERLAP_END
        && suffix["edges"]["99689371"]["blockhash"] == LAST
        && suffix["first_slot"] == OVERLAP_END+1 && suffix["last_slot"] == END
        && suffix["blocks"] == 7800 && suffix["skips"] == 387, "finalized source seams differ");
    let pages = suffix["pages"].as_array().context("missing finalized pages")?;
    ensure!(pages.len() == 32, "incomplete terminal census");
    let mut count = 0;
    for (i, page) in pages.iter().enumerate() {
        let first = OVERLAP_END+1+i as u64*256;
        let last = (first+255).min(END);
        let req = evidence(&page["request"], false)?;
        let res = evidence(&page["response"], false)?;
        ensure!(page["first"] == first && page["last"] == last && req["method"] == "getBlocks"
            && req["params"] == json!([first,last,{"commitment":"finalized"}])
            && req["id"] == res["id"] && res.get("error").is_none(), "foreign finalized request");
        let slots = res["result"].as_array().context("missing finalized slots")?;
        ensure!(page["count"] == slots.len() as u64, "changed finalized page count");
        let mut prev = first - 1;
        for value in slots {
            let slot = value.as_u64().context("invalid finalized slot")?;
            ensure!(slot > prev && slot <= last, "unexpected slot ordering");
            prev = slot;
        }
        count += slots.len();
    }
    ensure!(count == 7800, "changed new-block count");
    let names: Reference = serde_json::from_value(profile["checkpoint_names"].clone())?;
    ensure!(
        bound_bytes(&names.path, &names.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "checkpoint names"
    );
    let bank = evidence(&packet["bank"], true)?;
    let cold = &bank["result"]["checkpoint"];
    let (_, prior, _, _, _) = prior_closure()?;
    ensure!(
        bank["result"]["comparison"]["consensus_match"] == true
            && bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && cold == &src["cold"]
            && cold == &prior["private_output"]["bootstrap_checkpoint"]
            && cold["next_write_version"] == RAW_START
            && cold["write_count"] == 0
            && src["seam"] == prior["private_output"]["terminal_checkpoint"]
            && src["seam"]["next_write_version"] == RAW_OVERLAP_END
            && src["seam"]["write_count"] == 653,
        "cold restore or warm seam changed"
    );
    Ok(
        json!({"profile":profile_ref(),"source":sref,"positions":23727,"blocks":22500,"skipped_slots":1227,
          "overlap_positions":15540,"new_positions":8187,"checkpoint_names":names,"publication_authorized":false}),
    )
}

fn terminal_policy(t: &Value, scope: &Hourly, count: u64) -> Result<()> {
    ensure!(
        t["schema"] == scope.terminal_schema
            && t["epoch"] == 230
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
    let scope = &EPOCH230_99689371_RETRY_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 23727)?;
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
    let scope = &EPOCH230_99681184_RETAINED_DISK;
    let t = Reference::new(Path::new(scope.state).join("terminal.json"), PRIOR_TERMINAL);
    let p = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_POH);
    let d = Reference::new(
        Path::new(OLD_VERIFY).join("verified-drain.json"),
        PRIOR_DRAIN,
    );
    let terminal = t.read()?;
    let poh = p.read()?;
    let drain = d.read()?;
    terminal_policy(&terminal, scope, 15540)?;
    poh_policy(&t, &terminal, &poh, 15540, 14700, 840)?;
    ensure!(
        poh["schema"] == "foundation-epoch230-99681184-independent-private-full-and-overlap-v1"
            && terminal["invocation_id"] == "8ab03553a9ef475a992dacff1e46aaad"
            && poh["verifier_invocation"] == "ab2164141ea34fb78f7de09d85305eb5"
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
    let src = Reference::new(SOURCE, SOURCE_SHA).read()?;
    let f_ref: Reference = serde_json::from_value(src["closed_predecessor"]["full_poh"].clone())?;
    let old_strict = evidence(&src["closed_predecessor"]["strict_overlap"], true)?;
    ensure!(f_ref.path == Path::new(OLD_VERIFY).join("poh-completion.json")
        && poh["full_poh"] == json!(f_ref) && poh["strict_overlap"] == src["closed_predecessor"]["strict_overlap"]
        && poh["strict_overlap_verified"] == true && old_strict["strict_overlap_accepted"] == true
        && old_strict["successor"] == json!(t) && old_strict["successor_full_poh"] == json!(f_ref)
        && old_strict["positions"] == 7660 && old_strict["blocks"] == 7200 && old_strict["skipped_slots"] == 460
        && old_strict["raw_write_start"] == RAW_START && old_strict["raw_write_end_exclusive"] == 117_351_168_029u64,
        "prior strict overlap differs");
    poh_policy(&t, &terminal, &f_ref.read()?, 15540,14700,840)?;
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
        full["schema"] == "foundation-epoch230-99689371-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 23727, 22500, 1227)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH230_99681184_RETAINED_DISK;
    let successor = &EPOCH230_99689371_RETRY_RETAINED_DISK;
    // Same capture implementation as prior qualified overlap: hash exact archives, then
    // compare every normalized slot/account/transaction/entry in the selected prefix.
    // Raw boundaries must also match; no boundary history or reordered-leaf exception.
    let (before, before_manifest) = capture_bound_hourly_overlap(
        prior,
        prior,
        ANCHOR,
        open_hourly_overlap(prior, &old["private_output"])?,
        None,
    )?;
    let (after, after_manifest) = capture_bound_hourly_overlap(
        successor,
        prior,
        ANCHOR,
        open_hourly_overlap(successor, &next["private_output"])?,
        None,
    )?;
    ensure!(
        before_manifest.bootstrap == after_manifest.bootstrap
            && before.versions.first_raw == Some(RAW_START)
            && before.versions.next_raw == Some(RAW_OVERLAP_END)
            && before.versions.first_raw == after.versions.first_raw
            && before.versions.next_raw == after.versions.next_raw,
        "retained overlap bootstrap or raw write-version boundaries changed"
    );
    ensure!(successor.intermediate.len() == 2 && prior.intermediate.len() == 1
        && successor.intermediate[0] == prior.intermediate[0] && successor.intermediate[1].0 == prior.last, "intermediate checkpoint sequence differs");
    let normalized =
        normalized::compare("epoch230 retained 99681184 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch230-99689371-strict-retained-overlap-v1","epoch":230,
  "predecessor":old_ref,"predecessor_completion":old_poh,"predecessor_full_poh":profile_ref().read()?["predecessor_full_poh"],"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":15540,"blocks":14700,"skipped_slots":840,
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
        ("slots (blk+skipped)", 23727),
        ("slot frames visited", 23727),
        ("blocks", 22500),
        ("skipped slots", 1227),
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
        .strip_prefix("full PoH verify: epoch=230 slot_start=99665645 slot_count=23727 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 22,500 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 22,500 blocks")?;
    once(
        "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
    )?;
    ensure!(
        lines
            .iter()
            .filter(|s| s.trim_start()
                == format!("chain anchor:        slot=99665644 blockhash={ANCHOR}"))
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
                "slot=99665645 parent_slot=99665644 parent_blockhash={ANCHOR} blockhash=5sPKuR7RHbmqcLU3sFeZjneE3LL63LvwxGvKPbdGu2nP"
            ),
        ),
        (
            "last block:",
            format!(
                "slot=99689371 parent_slot=99689370 parent_blockhash=9CWyZVqq9vQG2YDGLsmfPedDZJcGbt2mhSSk4jWhVBP3 blockhash={LAST}"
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
        json!({"positions":23727,"blocks":22500,"skipped_slots":1227,"transcript_verified":true,"publication_authorized":false}),
    )
}
fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch230-99689371-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 15540
            && c["positions"] == 23727
            && c["blocks"] == 22500
            && c["skipped_slots"] == 1227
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
        overlap["schema"] == "foundation-epoch230-99689371-strict-retained-overlap-v1"
            && overlap["epoch"] == 230
            && overlap["successor"] == c["terminal"]
            && overlap["successor_full_poh"] == c["full_poh"]
            && overlap["successor_invocation"] == c["producer_invocation"]
            && overlap["successor_archive"] == c["archive"]
            && overlap["predecessor"]["sha256"] == PRIOR_TERMINAL
            && overlap["predecessor_completion"]["sha256"] == PRIOR_POH
            && overlap["predecessor_full_poh"] == profile_ref().read()?["predecessor_full_poh"]
            && overlap["predecessor_verified_drain"]["sha256"] == PRIOR_DRAIN
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == OVERLAP_END
            && overlap["positions"] == 15540
            && overlap["blocks"] == 14700
            && overlap["skipped_slots"] == 840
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
    poh_policy(&terminal_ref, &t, &full, 23727, 22500, 1227)?;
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
 "positions":23727,"overlap_positions":15540,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires sealed epoch 230 profile, actual source pages and completed predecessor"]
    fn retained_230_validates_the_complete_source_and_previous_full_poh() {
        let actual = source().unwrap();
        assert_eq!(actual["positions"], 23727);
        assert_eq!(actual["overlap_positions"], 15540);
        let profile = profile_ref().read().unwrap();
        let source = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        for field in [
            "required_warm_seam",
            "strict_overlap_required",
            "bootstrap_bank_witness",
            "predecessor_poh_drain",
            "expected_terminal_accounts_hash",
        ] {
            let mut changed = profile.clone();
            changed[field] = Value::Null;
            assert!(source_policy(&changed, &source).is_err(), "{field}");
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
                poh_policy(&prior, &terminal, &changed, 15540, 14700, 840).is_err(),
                "{field}"
            );
        }
    }

    #[test]
    fn retained_230_transcript_rejects_foreign_coverage_anchor_and_terminal() {
        let transcript = format!(
            "full PoH verify: epoch=230 slot_start=99665645 slot_count=23727 buckets=1 threads=2\n  slots (blk+skipped): 23,727\n  slot frames visited: 23,727\n  blocks: 22,500\n  skipped slots: 1,227\n  PoH recompute: 22,500 OK, 0 mismatched\n  blockhash chain intact across all 22,500 blocks\n  first block: slot=99665645 parent_slot=99665644 parent_blockhash={ANCHOR} blockhash=5sPKuR7RHbmqcLU3sFeZjneE3LL63LvwxGvKPbdGu2nP\n  last block: slot=99689371 parent_slot=99689370 parent_blockhash=9CWyZVqq9vQG2YDGLsmfPedDZJcGbt2mhSSk4jWhVBP3 blockhash={LAST}\n  chain anchor:        slot=99665644 blockhash={ANCHOR}\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nCANONICAL TERMINAL OK: expected slot={END} blockhash={LAST}, actual=Some(ChainPoint {{ slot: {END}, blockhash: {LAST} }})\n"
        );
        transcript_policy(&transcript).unwrap();
        for (original, replacement) in [
            ("actual=Some", "actual=None"),
            ("slots (blk+skipped): 23,727", "slots (blk+skipped): 15,540"),
            ("skipped slots: 1,227", "skipped slots: 841"),
            ("parent_slot=99689370", "parent_slot=99689369"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=3"),
            (ANCHOR, LAST),
        ] {
            assert!(transcript_policy(&transcript.replace(original, replacement)).is_err());
        }
    }
}
