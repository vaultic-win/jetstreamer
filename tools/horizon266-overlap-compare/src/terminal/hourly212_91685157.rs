//! Complete retained epoch 212 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon212-91685157-retained-private-verification-v1";
const PROFILE: &str = "489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40";
const SOURCE: &str =
    "/home/ubuntu/.jetstreamer-private/epoch212-91685157-source-dec12-v1/source.json";
const SOURCE_SHA: &str = "b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10";
const PRIOR_TERMINAL: &str = "0642cfaa7efc89d6b263b4c113f5b9aa1d898339cd35b1d7a9275edfc264a007";
const PRIOR_POH: &str = "37b92009dd0388f034937de07a6322599c47119133b5452e97fd9388ded187fe";
const PRIOR_DRAIN: &str = "a935bceb7eb8ee6ff115e2bfe4ac21d5f0517323dc1c28672099f66b37db10f9";
const FIRST: u64 = 91_635_542;
const END: u64 = 91_685_157;
const OVERLAP_END: u64 = 91_677_935;
const ANCHOR: &str = "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js";
const LAST: &str = "5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS";
const ACCOUNTS: &str = "GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG";
const RAW_START: u64 = 92_024_232_604;
const RAW_OVERLAP_END: u64 = 92_118_811_955;
const CHECKPOINTS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/epoch-hashes.txt"
);
const BITMAP: &[u8] = include_bytes!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/finalized.bits"
);
const PREFIX_BITS: &[u8] = include_bytes!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_source/finalized.bits"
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
        profile["schema"] == "foundation-epoch212-91685157-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 212
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["bootstrap_slot"] == FIRST - 1
            && profile["expected_positions"] == 49616
            && profile["expected_poh_blocks"] == 43300
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["publication_authorized"] == false,
        "foreign retained profile"
    );
    let expected: Value = serde_json::from_slice(include_bytes!(
        "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/source-prospect.json"
    ))?;
    ensure!(
        src == &expected
            && src["schema"] == "foundation-212-91685157-retained-source-v1"
            && src["source_bounds"] == json!([FIRST, END])
            && src["new_bounds"] == json!([OVERLAP_END + 1, END])
            && src["full_positions"] == 49616
            && src["full_blocks"] == 43300
            && src["full_skips"] == 6316
            && src["new_positions"] == 7222
            && src["new_blocks"] == 6300
            && src["new_skips"] == 922
            && src["prefix_positions"] == 42394
            && src["prefix_blocks"] == 37000
            && src["prefix_skips"] == 5394
            && src["raw_cold_start"] == RAW_START
            && src["original_warm_cursor"] == 92000597123u64
            && src["all_exclusions"] == json!([91638123, 91647491, 91659980])
            && src["compact_only_new"] == json!([])
            && src["new_compact_hits"] == 6300
            && src["suspicious_order_pairs"] == json!([])
            && src["finalized"] == true
            && src["admitted"] == false
            && src["held_bank"] == profile["bootstrap_bank_witness"]
            && src["held_bootstrap"] == profile["bootstrap_custody"]
            && src["prefix_invocation"] == profile["verified_overlap"]["producer_invocation"]
            && src["checkpoint_names"]["sha256"] == profile["checkpoint_names"]["sha256"]
            && profile["normalized_history_accepted"] == false
            && profile["strict_overlap_required"]["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && src["metadata_freshly_authenticated"] == true
            && src["target"]["generation"] == "1629232332809949"
            && src["target"]["size"] == "8666033767"
            && src["obligations"] == profile["checkpoint_obligations"]
            && src["actual_91677935_checkpoint"] == profile["verified_overlap"]["checkpoint"]
            && src["old_full_poh_and_strict_drain"] == profile["predecessor_poh_drain"]
            && src["indexed_new_bytes"] == 4088594195u64
            && src["indexed_full_bytes"] == 28108978241u64
            && src["payload_bytes"] == 0
            && src["publication_authorized"] == false,
        "foreign retained source, strict prefix or compact-index exceptions"
    );
    ensure!(
        src["headers"]["91677936"]["parentSlot"] == OVERLAP_END
            && src["headers"]["91677936"]["previousBlockhash"]
                == EPOCH212_91677935_RETAINED_DISK.terminal_block
            && src["headers"]["91677935"]["blockhash"]
                == EPOCH212_91677935_RETAINED_DISK.terminal_block
            && src["headers"]["91685157"]["parentSlot"] == END - 2
            && src["headers"]["91685157"]["blockhash"] == LAST
            && src["headers"]["91685157"]["previousBlockhash"]
                == "9mLb1WUqjvg84h6vhZGh8fXBcpEYGFkyGRK5HMMeeLQU",
        "foreign finalized edges"
    );
    Ok(())
}

fn finalized_page_end(request: &Value, next: u64) -> Result<u64> {
    let end = request["params"][1]
        .as_u64()
        .context("finalized page end")?;
    ensure!(
        request["method"] == "getBlocks"
            && request["params"][0] == next
            && next <= end
            && end <= END
            && end - next < 1000
            && request["params"][2]["commitment"] == "finalized",
        "foreign finalized page bounds"
    );
    Ok(end)
}

// Only these recorded RPC receipts are UID 1000. The root-owned source packet
// authenticates the immutable capture and its per-file digests.
fn recorded_capture(reference: &Value, file_name: &str) -> Result<Value> {
    use std::os::unix::fs::MetadataExt;
    let root = Path::new(
        "/home/ubuntu/.jetstreamer-private/epoch212-91685157-header-capture-v1010-dec12-v1",
    );
    let item: Reference = serde_json::from_value(reference.clone())?;
    ensure!(
        item.path == root.join(file_name) && !file_name.contains('/'),
        "foreign finalized evidence path"
    );
    let (file, id) = crate::open(&item.path)?;
    let m = file.metadata()?;
    ensure!(
        m.uid() == 1000 && m.gid() == 1000 && m.nlink() == 1 && m.mode() & 0o7777 == 0o400,
        "finalized response custody changed"
    );
    let body = bound_bytes(&item.path, &item.sha256, 128 << 10, false)?;
    unchanged(&item.path, &file, id)?;
    Ok(serde_json::from_slice(&body)?)
}

fn slots(bits:&[u8], last:u64) -> Result<Vec<Value>> {
    let count=(last-FIRST+1) as usize;
    ensure!(bits.len()==count.div_ceil(8) &&
        (count%8==0 || bits[bits.len()-1]>>(count%8)==0), "finalized bitmap length");
    Ok((0..count).filter(|&i| bits[i/8] & (1u8 << (i%8)) != 0)
        .map(|i| json!(FIRST+i as u64)).collect())
}

fn append_finalized(
    finalized: &mut Vec<Value>,
    capture: &Value,
    stop: u64,
) -> Result<()> {
    let offset = finalized.len();
    let mut next = finalized
        .last()
        .and_then(Value::as_u64)
        .context("missing finalized prefix")?
        + 1;
    ensure!(
        capture["network_metadata_only"] == true
            && capture["payload_read"] == false
            && capture["source"] == "https://api.mainnet-beta.solana.com",
        "invalid finalized metadata source"
    );
    for page in capture["pages"].as_array().context("finalized pages")? {
        let end = (next + 499).min(stop);
        let name = format!("blocks-{next}-{end}");
        let read = |key: &str| -> Result<Value> {
            recorded_capture(&page[key], &format!("{name}.{key}.json"))
        };
        let request = read("request")?;
        let response = read("response")?;
        ensure!(
            finalized_page_end(&request, next)? == end
                && request["id"] == name
                && request["params"] == json!([next,end,{"commitment":"finalized"}])
                && request["jsonrpc"] == "2.0"
                && response["jsonrpc"] == "2.0"
                && response["id"] == request["id"]
                && response.get("error").is_none(),
            "foreign finalized response or truncated page"
        );
        let values = response["result"]
            .as_array()
            .context("finalized page result")?;
        ensure!(
            values
                .iter()
                .all(|v| v.as_u64().is_some_and(|s| next <= s && s <= end)),
            "out-of-range finalized slot"
        );
        finalized.extend(values.iter().cloned());
        next = end + 1;
    }
    ensure!(
        next == stop + 1
            && finalized.last() == Some(&json!(stop))
            && capture["finalized_slots"] == json!(finalized[offset..]),
        "finalized page union changed"
    );
    Ok(())
}

pub(crate) fn source() -> Result<Value> {
    let profile = profile_ref().read()?;
    ensure!(
        profile["source"] == json!(Reference::new(SOURCE, SOURCE_SHA)),
        "foreign source reference"
    );
    let src = Reference::new(SOURCE, SOURCE_SHA).read()?;
    source_policy(&profile, &src)?;
    // Re-execute the complete previous receipt and RPC gate. Its result fixes
    // the historical pages and the bitmap pins their ordered slot membership.
    let prev = retained212_91677935_poh::source()?;
    ensure!(prev["source"] == src["source"] && prev["positions"] == 42394
        && prev["blocks"] == 37000 && prev["skipped_slots"] == 5394,
        "previous finalized capture changed");
    let mut finalized = slots(PREFIX_BITS, OVERLAP_END)?;
    ensure!(finalized.len()==37000 && finalized.last()==Some(&json!(OVERLAP_END)),
        "verified prefix membership");
    let gcs = recorded_capture(&src["authenticated_snapshot"], "gcs-retrieval.json")?;
    let object = recorded_capture(&gcs["metadata"], "gcs-metadata.json")?;
    let target = format!("gs://mainnet-beta-ledger-us-ny5/91583512/hourly/snapshot-{END}-{ACCOUNTS}.tar.zst#1629232332809949");
    ensure!(gcs["payload_bytes_read"] == 0 && gcs["authenticated"] == true
        && gcs["target"] == target && object["storage_url"] == target,
        "authenticated checkpoint metadata");
    for (key, field) in [("name","name"),("bucket","bucket"),("generation","generation"),
         ("size","size"),("crc32c","crc32c_hash"),("md5Hash","md5_hash"),("etag","etag")] {
        let raw = &object[field];
        let actual = if let Some(n)=raw.as_u64() {n.to_string()} else {
            raw.as_str().context("checkpoint metadata field")?.to_owned()
        };
        ensure!(src["target"][key] == actual, "checkpoint field {key}");
    }
    let capture = recorded_capture(&src["finalized_capture"], "retrieval.json")?;
    ensure!(
        capture["schema"] == "foundation-212-91685157-finalized-capture-v1",
        "capture schema"
    );
    for slot in [OVERLAP_END, OVERLAP_END + 1, END] {
        let key = slot.to_string();
        let edge = &capture["boundaries"][key.as_str()];
        let id = format!("block-{slot}");
        let request = recorded_capture(&edge["request"], &format!("{id}.request.json"))?;
        let response = recorded_capture(&edge["response"], &format!("{id}.response.json"))?;
        ensure!(
            request
                == json!({"jsonrpc":"2.0","id":id,"method":"getBlock","params":[slot,
                         {"commitment":"finalized","maxSupportedTransactionVersion":0,"rewards":false,"transactionDetails":"none"}]})
                && response["jsonrpc"] == "2.0"
                && response["id"] == id
                && response.get("error").is_none()
                && response["result"] == src["headers"][key.as_str()],
            "foreign finalized header"
        );
    }
    append_finalized(&mut finalized, &capture, END)?;
    ensure!(
        finalized.len() == 43300 && finalized == slots(BITMAP,END)?
            && finalized.first() == Some(&json!(FIRST))
            && finalized.last() == Some(&json!(END))
            && finalized.iter().all(Value::is_u64)
            && finalized.windows(2).all(|s| s[0].as_u64() < s[1].as_u64())
            && [91638123, 91647491, 91659980]
                .iter()
                .all(|slot| !finalized.contains(&json!(slot))),
        "finalized pages do not reproduce source"
    );
    let checkpoints: Reference = serde_json::from_value(profile["checkpoint_names"].clone())?;
    ensure!(
        bound_bytes(&checkpoints.path, &checkpoints.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "all eight checkpoint hashes required"
    );
    let bank = evidence(&profile["bootstrap_bank_witness"], true)?;
    let cold = &bank["result"]["checkpoint"];
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && cold["slot"] == FIRST - 1
            && cold["accounts_hash"] == EPOCH212_91677935_RETAINED_DISK.bootstrap_accounts
            && cold["last_blockhash"] == ANCHOR
            && cold["next_write_version"] == 92_024_232_604u64
            && cold["write_count"] == 0,
        "changed retained bootstrap Bank"
    );
    let (_, prior, _, poh, _) = prior_closure()?;
    ensure!(
        prior["first_recorded_slot"] == FIRST && poh["positions"] == 42394,
        "foreign verified overlap"
    );
    Ok(
        json!({"profile":profile_ref(),"source":Reference::new(SOURCE,SOURCE_SHA),"positions":49616,"blocks":43300,"skipped_slots":6316,
  "overlap_positions":42394,"new_positions":7222,"checkpoint_names":checkpoints,"publication_authorized":false}),
    )
}

fn terminal_policy(t: &Value, scope: &Hourly, count: u64) -> Result<()> {
    ensure!(
        t["schema"] == scope.terminal_schema
            && t["epoch"] == 212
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
        ensure!(
            json!(id) == row["identity"],
            "retained output identity drift"
        );
        unchanged(path, &f, id)?;
    }
    Ok(())
}

pub(crate) fn terminal(sha: &str) -> Result<Value> {
    let scope = &EPOCH212_91685157_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 49616)?;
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
include!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/verified_prefix.rs"
);
fn prior_closure() -> Result<(Reference, Value, Reference, Value, Reference)> {
    let profile = profile_ref().read()?;
    let r = &profile["verified_overlap"];
    let reference =
        |name: &str| -> Result<Reference> { Ok(serde_json::from_value(r[name].clone())?) };
    let t = reference("terminal")?;
    let p = reference("full_poh")?;
    let d = reference("drain")?;
    let c = reference("completion")?;
    let s = reference("prior_strict_overlap")?;
    let terminal = t.read()?;
    let full = p.read()?;
    let done = c.read()?;
    let drain = d.read()?;
    let strict = s.read()?;
    verified_91677935_prefix(&profile, &terminal, &full, &done, &drain, &strict)?;
    terminal_policy(&terminal, &EPOCH212_91677935_RETAINED_DISK, 42394)?;
    poh_policy(&t, &terminal, &full, 42394, 37000, 5394)?;
    recheck_outputs(&terminal)?;
    for (r, value) in [
        (&t, &terminal),
        (&p, &full),
        (&d, &drain),
        (&c, &done),
        (&s, &strict),
    ] {
        ensure!(r.read()? == *value, "prior verified document changed");
    }
    Ok((t, terminal, p, full, d))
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
        full["schema"] == "foundation-epoch212-91685157-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 49616, 43300, 6316)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH212_91677935_RETAINED_DISK;
    let successor = &EPOCH212_91685157_RETAINED_DISK;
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
    let normalized =
        normalized::compare("epoch212 retained 91677935 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch212-91685157-strict-retained-overlap-v1","epoch":212,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":42394,"blocks":37000,"skipped_slots":5394,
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
        ("slots (blk+skipped)", 49616),
        ("slot frames visited", 49616),
        ("blocks", 43300),
        ("skipped slots", 6316),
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
        .strip_prefix("full PoH verify: epoch=212 slot_start=91635542 slot_count=49616 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 43,300 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 43,300 blocks")?;
    once(
        "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
    )?;
    ensure!(
        lines
            .iter()
            .filter(|s| s.trim_start()
                == format!("chain anchor:        slot=91635541 blockhash={ANCHOR}"))
            .count()
            == 1,
        "wrong chain anchor"
    );
    let canonical =
        format!("CANONICAL TERMINAL OK: expected slot=91685157 blockhash={LAST}, actual=");
    ensure!(
        lines.iter().filter(|s| s.starts_with(&canonical)).count() == 1,
        "wrong canonical terminal"
    );
    for (label, expected) in [
        (
            "first block:",
            format!(
                "slot=91635542 parent_slot=91635541 parent_blockhash={ANCHOR} blockhash=5sHW4YZBG6Kj92RdiZ3UezNxoMvsCkgABYs64MUhTv8L"
            ),
        ),
        (
            "last block:",
            format!(
                "slot=91685157 parent_slot=91685155 parent_blockhash=9mLb1WUqjvg84h6vhZGh8fXBcpEYGFkyGRK5HMMeeLQU blockhash={LAST}"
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
        json!({"positions":49616,"blocks":43300,"skipped_slots":6316,"transcript_verified":true,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires exact sealed profile and verified predecessor documents"]
    fn retained212_91685157_rejects_prior_completion_and_cursor_drift() {
        let p = profile_ref().read().unwrap();
        let r=&p["verified_overlap"];
        let sample=json!({"profile":p,"terminal":evidence(&r["terminal"],true).unwrap(),
            "full_poh":evidence(&r["full_poh"],true).unwrap(),
            "completion":evidence(&r["completion"],true).unwrap(),
            "drain":evidence(&r["drain"],true).unwrap(),
            "prior_strict_overlap":evidence(&r["prior_strict_overlap"],true).unwrap()});
        let check = |v: &Value| {
            verified_91677935_prefix(
                &v["profile"],
                &v["terminal"],
                &v["full_poh"],
                &v["completion"],
                &v["drain"],
                &v["prior_strict_overlap"],
            )
        };
        check(&sample).unwrap();
        for (row, key) in [
            ("completion", "strict_overlap_verified"),
            ("completion", "full_poh"),
            ("drain", "verifier_invocation"),
            ("full_poh", "positions"),
            ("terminal", "invocation_id"),
            ("prior_strict_overlap", "raw_write_end_exclusive"),
        ] {
            let mut bad = sample.clone();
            bad[row][key] = Value::Null;
            assert!(check(&bad).is_err(), "{row}/{key}");
        }
    }
    #[test]
    fn retained212_91685157_bitmap_proves_the_entire_prefix_and_extension() {
        let prefix=slots(PREFIX_BITS,OVERLAP_END).unwrap();
        let current=slots(BITMAP,END).unwrap();
        assert_eq!(prefix.len(),37000);
        assert_eq!(current.len(),43300);
        assert_eq!(current[..prefix.len()],prefix[..]);
        assert_eq!(current[prefix.len()],OVERLAP_END+1);
        assert_eq!(current[43298],END-2);
        assert_eq!(current[43299],END);
        assert!(slots(&BITMAP[1..],END).is_err());
        let mut bad=PREFIX_BITS.to_vec();
        *bad.last_mut().unwrap() |= 0x80;
        assert!(slots(&bad,OVERLAP_END).is_err());
    }
    fn full_transcript() -> String {
        format!(
            "full PoH verify: epoch=212 slot_start=91635542 slot_count=49616 buckets=12 threads=2\n  slots (blk+skipped): 49,616\n  slot frames visited: 49,616\n  blocks: 43,300\n  skipped slots: 6,316\n  PoH recompute: 43,300 OK, 0 mismatched\n  blockhash chain intact across all 43,300 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=91635541 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=91685157 blockhash={LAST}, actual=Some(expected)\nfirst block: slot=91635542 parent_slot=91635541 parent_blockhash={ANCHOR} blockhash=5sHW4YZBG6Kj92RdiZ3UezNxoMvsCkgABYs64MUhTv8L\nlast block: slot=91685157 parent_slot=91685155 parent_blockhash=9mLb1WUqjvg84h6vhZGh8fXBcpEYGFkyGRK5HMMeeLQU blockhash={LAST}\n"
        )
    }
    #[test]
    fn retained212_91685157_full_poh_requires_every_count_and_edge() {
        let text = full_transcript();
        transcript_policy(&text).unwrap();
        for (a, b) in [
            ("49,616", "21,365"),
            ("43,300", "18,699"),
            ("6,316", "2,665"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=1"),
            ("epoch=212", "epoch=213"),
            ("parent_slot=91685155", "parent_slot=91649761"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(a, b)).is_err(), "{a}");
        }
        assert!(transcript_policy(&(text.clone() + &text)).is_err());
    }
    #[test]
    fn retained212_91685157_poh_rejects_foreign_invocation_and_partial_overlap() {
        let tref = Reference::new("/fixture/terminal.json", &"a".repeat(64));
        let t = json!({"invocation_id":"1234567890abcdef1234567890abcdef","private_output":{"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let p = json!({"terminal":tref,"producer_invocation":t["invocation_id"],"verifier_invocation":"abcdef1234567890abcdef1234567890","archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"full_poh_verified":true,"positions":49616,"blocks":43300,"skipped_slots":6316,"publication_authorized":false});
        poh_policy(&tref, &t, &p, 49616, 43300, 6316).unwrap();
        for (key, value) in [
            ("positions", json!(42394)),
            ("blocks", json!(37000)),
            ("skipped_slots", json!(5394)),
            ("producer_invocation", json!("foreign")),
            ("verifier_invocation", Value::Null),
            ("verifier_invocation", json!("0".repeat(32))),
            ("full_poh_verified", json!(false)),
            ("publication_authorized", json!(true)),
            ("archive", json!({"sha256":"foreign"})),
            ("manifest", json!({"sha256":"foreign"})),
        ] {
            let mut bad = p.clone();
            bad[key] = value;
            assert!(
                poh_policy(&tref, &t, &bad, 49616, 43300, 6316).is_err(),
                "{key}"
            );
        }
    }
    #[test]
    fn retained212_91685157_terminal_requires_same_successful_producer_and_full_extent() {
        let s = &EPOCH212_91685157_RETAINED_DISK;
        let t = json!({"schema":s.terminal_schema,"epoch":212,"unit":s.unit,"invocation_id":"1234567890abcdef1234567890abcdef","state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"bootstrap_slot":s.bootstrap,"first_recorded_slot":s.first_record,"last_slot":s.last,"recorded_positions":49616,"publication_authorized":false,"producer":{"Id":s.unit,"InvocationID":"1234567890abcdef1234567890abcdef","ExecMainStatus":"0","Result":"success"},"private_output":{"native_manifest_complete_verified":true,"archive":{"path":format!("{}/{}",s.root,s.archive)},"manifest":{"path":format!("{}/{}.segment.json",s.root,s.archive)},"terminal_checkpoint":{"slot":s.last,"slot_complete":true,"last_blockhash":s.terminal_block,"accounts_hash":s.terminal_accounts}}});
        terminal_policy(&t, s, 49616).unwrap();
        for (key, v) in [
            ("recorded_positions", json!(42394)),
            ("last_slot", json!(91677935)),
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", Value::Null),
            ("failure", json!("failed")),
        ] {
            let mut bad = t.clone();
            bad[key] = v;
            assert!(terminal_policy(&bad, s, 49616).is_err(), "{key}");
        }
        let mut bad = t.clone();
        bad["producer"]["InvocationID"] = json!("abcdef1234567890abcdef1234567890");
        assert!(terminal_policy(&bad, s, 49616).is_err());
    }
    #[test]
    fn retained212_91685157_final_completion_requires_both_full_poh_and_strict_overlap() {
        let t = json!({"path":format!("{STATE}/terminal.json"),"sha256":"a".repeat(64)});
        let f = json!({"path":format!("{VERIFY}/poh-completion.json"),"sha256":"b".repeat(64)});
        let p = json!({"launch":{"path":"launch","sha256":"launch"},"terminal":t,"producer_invocation":"1234567890abcdef1234567890abcdef","verifier_invocation":"abcdef1234567890abcdef1234567890","reader":{"sha256":"reader"},"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"},"stdout":{"path":"stdout","sha256":"out"},"stderr":{"path":"stderr","sha256":"err"},"positions":49616,"blocks":43300,"skipped_slots":6316,"full_poh_verified":true,"publication_authorized":false});
        let mut c = p.clone();
        c["schema"] = json!("foundation-epoch212-91685157-independent-private-full-and-overlap-v1");
        c["full_poh"] = f.clone();
        c["strict_overlap_verified"] = json!(true);
        c["overlap_positions"] = json!(42394);
        let o = json!({"schema":"foundation-epoch212-91685157-strict-retained-overlap-v1","epoch":212,"successor":t,"successor_full_poh":f,"successor_invocation":p["producer_invocation"],"successor_archive":p["archive"],"predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},"predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,"last_slot":OVERLAP_END,"positions":42394,"blocks":37000,"skipped_slots":5394,"strict_overlap_accepted":true,"normalized_sha256":"f".repeat(64),"raw_write_start":RAW_START,"raw_write_end_exclusive":RAW_OVERLAP_END,"publication_authorized":false});
        completion_policy(&c, &p, &o).unwrap();
        for (key, value) in [
            ("strict_overlap_accepted", json!(false)),
            ("positions", json!(14221)),
            ("last_slot", json!(END)),
            ("normalized_sha256", Value::Null),
            ("raw_write_start", json!(RAW_START + 1)),
            ("raw_write_end_exclusive", json!(RAW_OVERLAP_END - 1)),
            ("successor_invocation", json!("foreign")),
            ("successor_full_poh", Value::Null),
            ("predecessor_verified_drain", Value::Null),
            ("successor_archive", json!({"sha256":"foreign"})),
        ] {
            let mut bad = o.clone();
            bad[key] = value;
            assert!(completion_policy(&c, &p, &bad).is_err(), "{key}");
        }
        let mut bad = c.clone();
        bad["full_poh_verified"] = json!(false);
        assert!(completion_policy(&bad, &p, &o).is_err());
        bad = c.clone();
        bad["strict_overlap_verified"] = json!(false);
        assert!(completion_policy(&bad, &p, &o).is_err());
    }

    #[test]
    fn retained212_91685157_finalized_pages_allow_bounded_contiguous_chunks() {
        let next = OVERLAP_END + 1;
        for width in [1, 500, 1000] {
            let request = json!({"method":"getBlocks","params":[next,next+width-1,{"commitment":"finalized"}]});
            assert_eq!(
                finalized_page_end(&request, next).unwrap(),
                next + width - 1
            );
        }
        let request =
            json!({"method":"getBlocks","params":[END-114,END,{"commitment":"finalized"}]});
        assert_eq!(finalized_page_end(&request, END - 114).unwrap(), END);
        for (start, end) in [
            (next + 1, next + 500),
            (next - 1, next + 500),
            (next, next - 1),
            (next, next + 1000),
            (END, END + 1),
        ] {
            let request =
                json!({"method":"getBlocks","params":[start,end,{"commitment":"finalized"}]});
            assert!(finalized_page_end(&request, if start == END { END } else { next }).is_err());
        }
        let mut request =
            json!({"method":"getBlocks","params":[next,next+499,{"commitment":"finalized"}]});
        request["params"][2]["commitment"] = json!("confirmed");
        assert!(finalized_page_end(&request, next).is_err());
        request["params"][2]["commitment"] = json!("finalized");
        request["method"] = json!("getBlock");
        assert!(finalized_page_end(&request, next).is_err());
        request["method"] = json!("getBlocks");
        request["params"][1] = Value::Null;
        assert!(finalized_page_end(&request, next).is_err());
    }

    #[test]
    #[ignore = "requires sealed actual profile and prior accepted receipts; no replay or payload scan"]
    fn retained212_91685157_actual_source_and_prior_closure_revalidate() {
        source().unwrap();
        let p = profile_ref().read().unwrap();
        let s = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        source_policy(&p, &s).unwrap();
        for (key, v) in [
            ("full_positions", json!(42394)),
            ("full_blocks", json!(18699)),
            ("full_skips", json!(2665)),
            ("all_exclusions", json!([])),
            ("compact_only_new", json!([91647491])),
            ("new_blocks", json!(1)),
            ("new_positions", json!(7143)),
        ] {
            let mut bad = s.clone();
            bad[key] = v;
            assert!(source_policy(&p, &bad).is_err(), "{key}");
        }
        for (key, v) in [
            ("last_slot", json!(OVERLAP_END)),
            ("expected_positions", json!(42394)),
            ("expected_terminal_accounts_hash", json!("foreign")),
            ("expected_terminal_blockhash", json!("foreign")),
        ] {
            let mut bad = p.clone();
            bad[key] = v;
            assert!(source_policy(&bad, &s).is_err(), "{key}");
        }
    }
}

fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch212-91685157-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 42394
            && c["positions"] == 49616
            && c["blocks"] == 43300
            && c["skipped_slots"] == 6316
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
        overlap["schema"] == "foundation-epoch212-91685157-strict-retained-overlap-v1"
            && overlap["epoch"] == 212
            && overlap["successor"] == c["terminal"]
            && overlap["successor_full_poh"] == c["full_poh"]
            && overlap["successor_invocation"] == c["producer_invocation"]
            && overlap["successor_archive"] == c["archive"]
            && overlap["predecessor"]["sha256"] == PRIOR_TERMINAL
            && overlap["predecessor_full_poh"]["sha256"] == PRIOR_POH
            && overlap["predecessor_verified_drain"]["sha256"] == PRIOR_DRAIN
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == OVERLAP_END
            && overlap["positions"] == 42394
            && overlap["blocks"] == 37000
            && overlap["skipped_slots"] == 5394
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
    poh_policy(&terminal_ref, &t, &full, 49616, 43300, 6316)?;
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
 "positions":49616,"overlap_positions":42394,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}
