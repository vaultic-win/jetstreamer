//! Complete retained epoch 212 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon212-91677935-retained-private-verification-v1";
const PROFILE: &str = "30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon212-91677935-replay-preparation-dec12-v1/source-prospect.json";
const SOURCE_SHA: &str = "ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34";
const PRIOR_TERMINAL: &str = "4ca63f8facb21a7b6d56ad5a4afe004ec354b8bbfad0d9479726716e98d72daf";
const PRIOR_POH: &str = "6cae9a4c7f7d0a736740caac62d53e58332f9eb94c7741a942145830e60a2dbf";
const PRIOR_DRAIN: &str = "e8d21661b5d661b77a21fa17e897170190b43e34ba80376d2d28341746ee9284";
const FIRST: u64 = 91_635_542;
const END: u64 = 91_677_935;
const OVERLAP_END: u64 = 91_671_049;
const ANCHOR: &str = "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js";
const LAST: &str = "7g8r7adSscK8sCLKHQRGqgmyxsz9ScJs8Adq8exfS65B";
const ACCOUNTS: &str = "3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe";
const RAW_START: u64 = 92_024_232_604;
const RAW_OVERLAP_END: u64 = 92_103_290_853;
const CHECKPOINTS: &str = "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\nsnapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\nsnapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\nsnapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst\nsnapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst\nsnapshot-91671049-32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR.tar.zst\nsnapshot-91677935-3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe.tar.zst\n";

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
        profile["schema"] == "foundation-epoch212-91677935-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 212
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["bootstrap_slot"] == FIRST - 1
            && profile["expected_positions"] == 42394
            && profile["expected_poh_blocks"] == 37000
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["publication_authorized"] == false,
        "foreign retained profile"
    );
    let expected: Value = serde_json::from_slice(include_bytes!(
        "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_source/source-prospect.json"
    ))?;
    ensure!(
        src == &expected
            && src["schema"] == "foundation-212-91677935-retained-source-v1"
            && src["source_bounds"] == json!([FIRST, END])
            && src["new_bounds"] == json!([OVERLAP_END + 1, END])
            && src["full_positions"] == 42394
            && src["full_blocks"] == 37000
            && src["full_skips"] == 5394
            && src["new_positions"] == 6886
            && src["new_blocks"] == 6000
            && src["new_skips"] == 886
            && src["prefix_positions"] == 35508
            && src["prefix_blocks"] == 31000
            && src["prefix_skips"] == 4508
            && src["raw_cold_start"] == RAW_START
            && src["original_warm_cursor"] == 92000597123u64
            && src["all_exclusions"] == json!([91638123, 91647491, 91659980])
            && src["compact_only_new"] == json!([])
            && src["new_compact_hits"] == 6000
            && src["suspicious_order_pairs"] == json!([])
            && src["finalized"] == true
            && src["admitted"] == false
            && src["held_bank"] == profile["bootstrap_bank_witness"]
            && src["held_bootstrap"] == profile["bootstrap_custody"]
            && src["prefix_invocation"] == profile["verified_overlap"]["producer_invocation"]
            && src["checkpoint_names"]["sha256"] == profile["checkpoint_names"]["sha256"]
            && profile["normalized_history_accepted"] == false
            && profile["strict_overlap_required"]["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && src["metadata_freshly_authenticated"] == false
            && src["publication_authorized"] == false,
        "foreign retained source, strict prefix or compact-index exceptions"
    );
    ensure!(
        src["headers"]["91671050"]["parentSlot"] == OVERLAP_END
            && src["headers"]["91671050"]["previousBlockhash"]
                == EPOCH212_91671049_RETAINED_DISK.terminal_block
            && src["headers"]["91671049"]["blockhash"]
                == EPOCH212_91671049_RETAINED_DISK.terminal_block
            && src["headers"]["91677935"]["parentSlot"] == END - 1
            && src["headers"]["91677935"]["blockhash"] == LAST
            && src["headers"]["91677935"]["previousBlockhash"]
                == "4rvAVLgUyBJUV4hgiLora2EGkcVU6gcE1axsyxnUcvLZ",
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
        "/home/ubuntu/.jetstreamer-private/epoch212-91677935-header-capture-v994-dec12-v1",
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

fn append_finalized(
    finalized: &mut Vec<Value>,
    capture: &Value,
    stop: u64,
    extension: bool,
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
            if extension {
                recorded_capture(&page[key], &format!("{name}.{key}.json"))
            } else {
                evidence(&page[key], true)
            }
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
    let prev = evidence(&src["source"], true)?;
    let old = evidence(&prev["current_source"], true)?;
    let mut finalized = old["finalized_slots"]
        .as_array()
        .context("prior finalized slots")?
        .clone();
    ensure!(
        finalized.len() == 24900 && finalized.last() == Some(&json!(91664048)),
        "prior finalized range"
    );
    append_finalized(
        &mut finalized,
        &evidence(&prev["source_blocks"], true)?,
        OVERLAP_END,
        false,
    )?;
    ensure!(
        finalized.len() == 31000 && prev["edges"]["91671049"] == src["headers"]["91671049"],
        "prior checkpoint slot or finalized range changed"
    );
    let capture = recorded_capture(&src["finalized_capture"], "retrieval.json")?;
    ensure!(
        capture["schema"] == "foundation-212-91677935-finalized-capture-v1",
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
    append_finalized(&mut finalized, &capture, END, true)?;
    ensure!(
        finalized.len() == 37000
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
        "all seven checkpoint hashes required"
    );
    let bank = evidence(&profile["bootstrap_bank_witness"], true)?;
    let cold = &bank["result"]["checkpoint"];
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && cold["slot"] == FIRST - 1
            && cold["accounts_hash"] == EPOCH212_91671049_RETAINED_DISK.bootstrap_accounts
            && cold["last_blockhash"] == ANCHOR
            && cold["next_write_version"] == 92_024_232_604u64
            && cold["write_count"] == 0,
        "changed retained bootstrap Bank"
    );
    let (_, prior, _, poh, _) = prior_closure()?;
    ensure!(
        prior["first_recorded_slot"] == FIRST && poh["positions"] == 35508,
        "foreign verified overlap"
    );
    Ok(
        json!({"profile":profile_ref(),"source":Reference::new(SOURCE,SOURCE_SHA),"positions":42394,"blocks":37000,"skipped_slots":5394,
  "overlap_positions":35508,"new_positions":6886,"checkpoint_names":checkpoints,"publication_authorized":false}),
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
    let scope = &EPOCH212_91677935_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 42394)?;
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
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verified_prefix.rs"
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
    verified_91671049_prefix(&profile, &terminal, &full, &done, &drain, &strict)?;
    terminal_policy(&terminal, &EPOCH212_91671049_RETAINED_DISK, 35508)?;
    poh_policy(&t, &terminal, &full, 35508, 31000, 4508)?;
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
        full["schema"] == "foundation-epoch212-91677935-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 42394, 37000, 5394)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH212_91671049_RETAINED_DISK;
    let successor = &EPOCH212_91677935_RETAINED_DISK;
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
        normalized::compare("epoch212 retained 91671049 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch212-91677935-strict-retained-overlap-v1","epoch":212,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":35508,"blocks":31000,"skipped_slots":4508,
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
        ("slots (blk+skipped)", 42394),
        ("slot frames visited", 42394),
        ("blocks", 37000),
        ("skipped slots", 5394),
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
        .strip_prefix("full PoH verify: epoch=212 slot_start=91635542 slot_count=42394 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 37,000 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 37,000 blocks")?;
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
        format!("CANONICAL TERMINAL OK: expected slot=91677935 blockhash={LAST}, actual=");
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
                "slot=91677935 parent_slot=91677934 parent_blockhash=4rvAVLgUyBJUV4hgiLora2EGkcVU6gcE1axsyxnUcvLZ blockhash={LAST}"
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
        json!({"positions":42394,"blocks":37000,"skipped_slots":5394,"transcript_verified":true,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained212_91677935_rejects_prior_completion_and_cursor_drift() {
        let sample: Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verified-prefix-example.json")).unwrap();
        let check = |v: &Value| {
            verified_91671049_prefix(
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
    fn full_transcript() -> String {
        format!(
            "full PoH verify: epoch=212 slot_start=91635542 slot_count=42394 buckets=12 threads=2\n  slots (blk+skipped): 42,394\n  slot frames visited: 42,394\n  blocks: 37,000\n  skipped slots: 5,394\n  PoH recompute: 37,000 OK, 0 mismatched\n  blockhash chain intact across all 37,000 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=91635541 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=91677935 blockhash={LAST}, actual=Some(expected)\nfirst block: slot=91635542 parent_slot=91635541 parent_blockhash={ANCHOR} blockhash=5sHW4YZBG6Kj92RdiZ3UezNxoMvsCkgABYs64MUhTv8L\nlast block: slot=91677935 parent_slot=91677934 parent_blockhash=4rvAVLgUyBJUV4hgiLora2EGkcVU6gcE1axsyxnUcvLZ blockhash={LAST}\n"
        )
    }
    #[test]
    fn retained212_91677935_full_poh_requires_every_count_and_edge() {
        let text = full_transcript();
        transcript_policy(&text).unwrap();
        for (a, b) in [
            ("42,394", "21,365"),
            ("37,000", "18,699"),
            ("5,394", "2,665"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=1"),
            ("epoch=212", "epoch=213"),
            ("parent_slot=91677934", "parent_slot=91649761"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(a, b)).is_err(), "{a}");
        }
        assert!(transcript_policy(&(text.clone() + &text)).is_err());
    }
    #[test]
    fn retained212_91677935_poh_rejects_foreign_invocation_and_partial_overlap() {
        let tref = Reference::new("/fixture/terminal.json", &"a".repeat(64));
        let t = json!({"invocation_id":"1234567890abcdef1234567890abcdef","private_output":{"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let p = json!({"terminal":tref,"producer_invocation":t["invocation_id"],"verifier_invocation":"abcdef1234567890abcdef1234567890","archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"full_poh_verified":true,"positions":42394,"blocks":37000,"skipped_slots":5394,"publication_authorized":false});
        poh_policy(&tref, &t, &p, 42394, 37000, 5394).unwrap();
        for (key, value) in [
            ("positions", json!(35508)),
            ("blocks", json!(31000)),
            ("skipped_slots", json!(4508)),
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
                poh_policy(&tref, &t, &bad, 42394, 37000, 5394).is_err(),
                "{key}"
            );
        }
    }
    #[test]
    fn retained212_91677935_terminal_requires_same_successful_producer_and_full_extent() {
        let s = &EPOCH212_91677935_RETAINED_DISK;
        let t = json!({"schema":s.terminal_schema,"epoch":212,"unit":s.unit,"invocation_id":"1234567890abcdef1234567890abcdef","state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"bootstrap_slot":s.bootstrap,"first_recorded_slot":s.first_record,"last_slot":s.last,"recorded_positions":42394,"publication_authorized":false,"producer":{"Id":s.unit,"InvocationID":"1234567890abcdef1234567890abcdef","ExecMainStatus":"0","Result":"success"},"private_output":{"native_manifest_complete_verified":true,"archive":{"path":format!("{}/{}",s.root,s.archive)},"manifest":{"path":format!("{}/{}.segment.json",s.root,s.archive)},"terminal_checkpoint":{"slot":s.last,"slot_complete":true,"last_blockhash":s.terminal_block,"accounts_hash":s.terminal_accounts}}});
        terminal_policy(&t, s, 42394).unwrap();
        for (key, v) in [
            ("recorded_positions", json!(35508)),
            ("last_slot", json!(91671049)),
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", Value::Null),
            ("failure", json!("failed")),
        ] {
            let mut bad = t.clone();
            bad[key] = v;
            assert!(terminal_policy(&bad, s, 42394).is_err(), "{key}");
        }
        let mut bad = t.clone();
        bad["producer"]["InvocationID"] = json!("abcdef1234567890abcdef1234567890");
        assert!(terminal_policy(&bad, s, 42394).is_err());
    }
    #[test]
    fn retained212_91677935_final_completion_requires_both_full_poh_and_strict_overlap() {
        let t = json!({"path":format!("{STATE}/terminal.json"),"sha256":"a".repeat(64)});
        let f = json!({"path":format!("{VERIFY}/poh-completion.json"),"sha256":"b".repeat(64)});
        let p = json!({"launch":{"path":"launch","sha256":"launch"},"terminal":t,"producer_invocation":"1234567890abcdef1234567890abcdef","verifier_invocation":"abcdef1234567890abcdef1234567890","reader":{"sha256":"reader"},"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"},"stdout":{"path":"stdout","sha256":"out"},"stderr":{"path":"stderr","sha256":"err"},"positions":42394,"blocks":37000,"skipped_slots":5394,"full_poh_verified":true,"publication_authorized":false});
        let mut c = p.clone();
        c["schema"] = json!("foundation-epoch212-91677935-independent-private-full-and-overlap-v1");
        c["full_poh"] = f.clone();
        c["strict_overlap_verified"] = json!(true);
        c["overlap_positions"] = json!(35508);
        let o = json!({"schema":"foundation-epoch212-91677935-strict-retained-overlap-v1","epoch":212,"successor":t,"successor_full_poh":f,"successor_invocation":p["producer_invocation"],"successor_archive":p["archive"],"predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},"predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,"last_slot":OVERLAP_END,"positions":35508,"blocks":31000,"skipped_slots":4508,"strict_overlap_accepted":true,"normalized_sha256":"f".repeat(64),"raw_write_start":RAW_START,"raw_write_end_exclusive":RAW_OVERLAP_END,"publication_authorized":false});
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
    fn retained212_91677935_finalized_pages_allow_bounded_contiguous_chunks() {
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
    fn retained212_91677935_actual_source_and_prior_closure_revalidate() {
        source().unwrap();
        let p = profile_ref().read().unwrap();
        let s = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        source_policy(&p, &s).unwrap();
        for (key, v) in [
            ("full_positions", json!(35508)),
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
            ("expected_positions", json!(35508)),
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
        c["schema"] == "foundation-epoch212-91677935-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 35508
            && c["positions"] == 42394
            && c["blocks"] == 37000
            && c["skipped_slots"] == 5394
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
        overlap["schema"] == "foundation-epoch212-91677935-strict-retained-overlap-v1"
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
            && overlap["positions"] == 35508
            && overlap["blocks"] == 31000
            && overlap["skipped_slots"] == 4508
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
    poh_policy(&terminal_ref, &t, &full, 42394, 37000, 5394)?;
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
 "positions":42394,"overlap_positions":35508,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}
