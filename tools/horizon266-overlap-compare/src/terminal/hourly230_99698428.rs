//! Complete retained epoch 230 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon230-99698428-retained-disk-dec12-v2";
const VERIFY: &str = "/var/lib/jetstreamer/horizon230-99698428-retained-private-verification-v2";
const PROFILE: &str = "5aaffe46184e6e7029c1b3931306f4fbc432b2623115731a6618d24e53cbf560";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon230-99698428-retained-workerless-dec12-v3/source-candidate.json";
const SOURCE_SHA: &str = "5fc6fedc9087bb816b967465f98f12b85d2bb1359a5fdded517fade0f436a67b";
const PRIOR_TERMINAL: &str = "d816138b1d69a80cbdd41ae99fe8eb394bc3a17a3c030399027f1faf5ed491c7";
const PRIOR_POH: &str = "2c93ee470e205540a1806f4f990db9f59aa964917c65e259e35f0f550c1d77a7";
const PRIOR_DRAIN: &str = "b26747a38d381d647ebace45f9abaf1781837cb9b8f65a69a2d53ef1cc7e494b";
const OLD_VERIFY: &str = "/var/lib/jetstreamer/horizon230-99689371-retained-private-verification-v2";
const FIRST: u64 = 99_665_645;
const END: u64 = 99_698_428;
const OVERLAP_END: u64 = 99_689_371;
const ANCHOR: &str = "5RnP4tgWFkQpNGBH4E6DHgmtuioo7Px8Us4uXdnbrYf2";
const LAST: &str = "a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX";
const ACCOUNTS: &str = "DCqUXsRBPb7XEmsXFNkCu737g1cbgKD5aN36rWvtQWiJ";
const RAW_START: u64 = 117_325_814_527;
const RAW_OVERLAP_END: u64 = 117_404_387_187;
const CHECKPOINTS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/epoch-hashes.txt"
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

fn checkpoint_policy(rows: &Value) -> Result<()> {
    let exact: Value = serde_json::from_str(include_str!(
        "../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/checkpoint-chain.json"
    ))?;
    ensure!(rows == &exact, "exact ten-field checkpoint chain changed");
    Ok(())
}

fn source_policy(profile: &Value, src: &Value) -> Result<()> {
    let chain=&profile["required_checkpoint_chain"];
    checkpoint_policy(chain)?;
    ensure!(chain==&src["required_checkpoint_chain"]
        && chain[0]==src["cold"] && chain[2]==src["intermediate"] && chain[3]==src["seam"]
        && src["required_strict_scope"]==profile["required_strict_scope"]
        && src["required_strict_scope"]==json!({"first_slot":FIRST,"last_slot":OVERLAP_END,
            "positions":23727,"blocks":22500,"skips":1227,"raw_write_start":RAW_START,
            "raw_write_end_exclusive":RAW_OVERLAP_END,"raw_write_translation":false,
            "all_record_fields_required":true}),"incorrect retained 230 strict scope");
    ensure!(
        profile["schema"] == "foundation-epoch230-99698428-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 230
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["expected_positions"] == 32784
            && profile["expected_poh_blocks"] == 31100
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["normalized_history_accepted"] == false
            && profile["publication_authorized"] == false,
        "foreign retained epoch 230 profile"
    );
    ensure!(
        src["schema"] == "foundation-230-99698428-retained-source-candidate-v2"
            && src["bootstrap_slot"] == FIRST - 1 && src["first_slot"] == FIRST
            && src["new_first_slot"] == OVERLAP_END + 1 && src["last_slot"] == END
            && src["full"] == json!({"positions":32784,"blocks":31100,"skips":1684,"indexed_bytes":26682150578u64})
            && src["overlap"] == json!({"positions":23727,"blocks":22500,"skips":1227,"indexed_bytes":19400465774u64})
            && src["new"] == json!({"positions":9057,"blocks":8600,"skips":457,"indexed_bytes":7281684804u64})
            && src["strict_all_record_fields_required"] == true && src["raw_write_translation"] == false
            && src["target_blockhash"] == LAST && src["fresh_gcs_metadata"] == false
            && src["target_metadata"]["metadata"]["bucket"] == "mainnet-beta-ledger-europe-fr2"
            && src["target_metadata"]["metadata"]["generation"] == "1633495975401790"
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

fn check_pages(suffix: &Value, low: u64, high: u64, expected_pages: usize, expected_blocks: usize, indexed: u64) -> Result<()> {
    ensure!(suffix["first_slot"]==low && suffix["last_slot"]==high && suffix["blocks"]==expected_blocks as u64
        && suffix["skips"]==high+1-low-expected_blocks as u64 && suffix["indexed_bytes"]==indexed,
        "foreign retained census range");
    let pages = suffix["pages"].as_array().context("missing finalized pages")?;
    ensure!(pages.len() == expected_pages, "incomplete terminal census");
    let mut count = 0;
    for (i, page) in pages.iter().enumerate() {
        let first = low+i as u64*256;
        let last = (first+255).min(high);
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
    ensure!(count == expected_blocks, "changed new-block count");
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
        && build["build_checkout_revision"] == "00772fc1abd87b84096bec1c5669fb6912291cb1"
        && build["proposal"]["sha256"] == SOURCE_SHA && packet["bank"] == profile["bootstrap_bank_witness"]
        && packet["target"] == src["target_metadata"], "foreign Rust source qualification");
    let a = evidence(&packet["prefix_source"], true)?;
    let b = evidence(&packet["suffix_source"], true)?;
    check_slots(&a, FIRST, 99_673_304, 7200)?;
    check_slots(&b, 99_673_305, 99_681_184, 7500)?;
    let previous = evidence(&packet["prior_packet"], true)?;
    let mid = evidence(&previous["census"], true)?;
    let suffix = evidence(&packet["census"], true)?;
    ensure!(
        packet["checkpoint_chain"] == src["required_checkpoint_chain"]
            && packet["next_strict_scope"] == src["required_strict_scope"]
            && packet["accepted_predecessor"] == src["closed_predecessor"]
            && previous["prefix_source"] == packet["prefix_source"]
            && previous["suffix_source"] == packet["suffix_source"]
            && b["previous_source"] == packet["prefix_source"]
            && a["raw_index"] == b["raw_index"] && b["raw_index"] == mid["raw_index"]
            && mid["raw_index"] == suffix["raw_index"] && suffix["raw_index"] == packet["index"]
            && suffix["predecessor_source"]["sha256"] == packet["prior_prospect"]["sha256"]
            && a["edges"]["99673304"] == b["edges"]["99673304"]
            && b["edges"]["99673305"]["parentSlot"] == 99_673_304
            && b["edges"]["99673305"]["previousBlockhash"] == a["edges"]["99673304"]["blockhash"]
            && a["edges"]["99673304"]["blockhash"] == src["required_checkpoint_chain"][1]["last_blockhash"]
            && b["edges"]["99681184"]["blockhash"] == src["intermediate"]["last_blockhash"]
            && mid["edges"]["99681184"]["blockhash"] == b["edges"]["99681184"]["blockhash"]
            && mid["edges"]["99681185"]["previousBlockhash"] == b["edges"]["99681184"]["blockhash"]
            && mid["edges"]["99681185"]["parentSlot"] == 99_681_184
            && mid["edges"]["99689371"]["blockhash"] == src["seam"]["last_blockhash"]
            && suffix["edges"]["99689371"]["blockhash"] == src["seam"]["last_blockhash"]
            && suffix["edges"]["99689372"]["parentSlot"] == OVERLAP_END
            && suffix["edges"]["99689372"]["previousBlockhash"] == src["seam"]["last_blockhash"]
            && suffix["edges"]["99698428"]["parentSlot"] == END-1
            && suffix["edges"]["99698428"]["previousBlockhash"] == "HKadYHKA75jLN3Zq9kVn7rWuD1dAgvdPMp5KkgxTtPDR"
            && suffix["edges"]["99698428"]["blockhash"] == LAST,
        "finalized source seams differ"
    );
    check_pages(&mid, 99_681_185, OVERLAP_END, 32, 7800, 6_754_317_552)?;
    check_pages(&suffix, OVERLAP_END+1, END, 36, 8600, 7_281_684_804)?;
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
            && src["seam"]["write_count"] == 662,
        "cold restore or warm seam changed"
    );
    Ok(
        json!({"profile":profile_ref(),"source":sref,"positions":32784,"blocks":31100,"skipped_slots":1684,
          "overlap_positions":23727,"new_positions":9057,"checkpoint_names":names,"publication_authorized":false}),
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
    let scope = &EPOCH230_99698428_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 32784)?;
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
    let scope = &EPOCH230_99689371_RETRY_RETAINED_DISK;
    let t = Reference::new(Path::new(scope.state).join("terminal.json"), PRIOR_TERMINAL);
    let p = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_POH);
    let d = Reference::new(
        Path::new(OLD_VERIFY).join("verified-drain.json"),
        PRIOR_DRAIN,
    );
    let terminal = t.read()?;
    let poh = p.read()?;
    let drain = d.read()?;
    terminal_policy(&terminal, scope, 23727)?;
    poh_policy(&t, &terminal, &poh, 23727, 22500, 1227)?;
    ensure!(
        poh["schema"] == "foundation-epoch230-99689371-independent-private-full-and-overlap-v1"
            && terminal["invocation_id"] == "721f54b9866d4322bd4a0555b10ba887"
            && poh["verifier_invocation"] == "f5f31215664b4961afed22c28202f677"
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
        && old_strict["positions"] == 15540 && old_strict["blocks"] == 14700 && old_strict["skipped_slots"] == 840
        && old_strict["raw_write_start"] == RAW_START && old_strict["raw_write_end_exclusive"] == 117_377_034_019u64,
        "prior strict overlap differs");
    poh_policy(&t, &terminal, &f_ref.read()?, 23727,22500,1227)?;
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
        full["schema"] == "foundation-epoch230-99698428-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 32784, 31100, 1684)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH230_99689371_RETRY_RETAINED_DISK;
    let successor = &EPOCH230_99698428_RETAINED_DISK;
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
    ensure!(successor.intermediate.len() == 3 && prior.intermediate.len() == 2
        && &successor.intermediate[..2] == prior.intermediate && successor.intermediate[2].0 == prior.last, "intermediate checkpoint sequence differs");
    let normalized =
        normalized::compare("epoch230 retained 99689371 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch230-99698428-strict-retained-overlap-v1","epoch":230,
  "predecessor":old_ref,"predecessor_completion":old_poh,"predecessor_full_poh":profile_ref().read()?["predecessor_full_poh"],"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":23727,"blocks":22500,"skipped_slots":1227,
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
        ("slots (blk+skipped)", 32784),
        ("slot frames visited", 32784),
        ("blocks", 31100),
        ("skipped slots", 1684),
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
        .strip_prefix("full PoH verify: epoch=230 slot_start=99665645 slot_count=32784 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 31,100 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 31,100 blocks")?;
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
                "slot=99698428 parent_slot=99698427 parent_blockhash=HKadYHKA75jLN3Zq9kVn7rWuD1dAgvdPMp5KkgxTtPDR blockhash={LAST}"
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
        json!({"positions":32784,"blocks":31100,"skipped_slots":1684,"transcript_verified":true,"publication_authorized":false}),
    )
}
fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch230-99698428-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 23727
            && c["positions"] == 32784
            && c["blocks"] == 31100
            && c["skipped_slots"] == 1684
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
        overlap["schema"] == "foundation-epoch230-99698428-strict-retained-overlap-v1"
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
            && overlap["positions"] == 23727
            && overlap["blocks"] == 22500
            && overlap["skipped_slots"] == 1227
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
    poh_policy(&terminal_ref, &t, &full, 32784, 31100, 1684)?;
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
 "positions":32784,"overlap_positions":23727,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires sealed epoch 230 profile, actual source pages and completed predecessor"]
    fn retained_230_validates_the_complete_source_and_previous_full_poh() {
        let actual = source().unwrap();
        assert_eq!(actual["positions"], 32784);
        assert_eq!(actual["overlap_positions"], 23727);
        let profile = profile_ref().read().unwrap();
        let source = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        for field in [
            "required_warm_seam",
            "required_checkpoint_chain",
            "required_strict_scope",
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
                poh_policy(&prior, &terminal, &changed, 23727, 22500, 1227).is_err(),
                "{field}"
            );
        }
    }

    #[test]
    fn retained_230_99698428_requires_all_ten_checkpoint_fields() {
        let chain: Value = serde_json::from_str(include_str!(
            "../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/checkpoint-chain.json"
        )).unwrap();
        checkpoint_policy(&chain).unwrap();
        for i in 0..4 {
            assert_eq!(chain[i].as_object().unwrap().len(),10);
            for key in chain[i].as_object().unwrap().keys() {
                let mut missing=chain.clone();
                missing[i].as_object_mut().unwrap().remove(key);
                assert!(checkpoint_policy(&missing).is_err());
            }
        }
        let mut swapped=chain.clone();
        swapped.as_array_mut().unwrap().swap(1,2);
        assert!(checkpoint_policy(&swapped).is_err());
    }

    #[test]
    fn retained_230_transcript_rejects_foreign_coverage_anchor_and_terminal() {
        let transcript = format!(
            "full PoH verify: epoch=230 slot_start=99665645 slot_count=32784 buckets=1 threads=2\n  slots (blk+skipped): 32,784\n  slot frames visited: 32,784\n  blocks: 31,100\n  skipped slots: 1,684\n  PoH recompute: 31,100 OK, 0 mismatched\n  blockhash chain intact across all 31,100 blocks\n  first block: slot=99665645 parent_slot=99665644 parent_blockhash={ANCHOR} blockhash=5sPKuR7RHbmqcLU3sFeZjneE3LL63LvwxGvKPbdGu2nP\n  last block: slot=99698428 parent_slot=99698427 parent_blockhash=HKadYHKA75jLN3Zq9kVn7rWuD1dAgvdPMp5KkgxTtPDR blockhash={LAST}\n  chain anchor:        slot=99665644 blockhash={ANCHOR}\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nCANONICAL TERMINAL OK: expected slot={END} blockhash={LAST}, actual=Some(ChainPoint {{ slot: {END}, blockhash: {LAST} }})\n"
        );
        transcript_policy(&transcript).unwrap();
        for (original, replacement) in [
            ("actual=Some", "actual=None"),
            ("slots (blk+skipped): 32,784", "slots (blk+skipped): 15,540"),
            ("skipped slots: 1,684", "skipped slots: 841"),
            ("parent_slot=99698427", "parent_slot=99698426"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=3"),
            (ANCHOR, LAST),
        ] {
            assert!(transcript_policy(&transcript.replace(original, replacement)).is_err());
        }
    }
}
