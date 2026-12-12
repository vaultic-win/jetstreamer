//! Complete retained epoch 212 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon212-91671049-retained-disk-dec12-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon212-91671049-retained-private-verification-v1";
const PROFILE: &str = "011eb997909c78fcd089bb49a5a580bc4da6ac589ac85e15fd8d5b203014d65a";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon212-91671049-retained-source-inputs-v1/source-prospect.json";
const SOURCE_SHA: &str = "43795134029e03af5e14b118a6c809c1d21ec5411df26db6c832d67a904976aa";
const PRIOR_TERMINAL: &str = "b3ed1a715b0984118562e1181a36f22446ff36658a2cc8c49e7a8a0477dff500";
const PRIOR_POH: &str = "3029d5e75b98fc250173d219fbb0e32f8499bd751d08e42cdd9c2542e0be011f";
const PRIOR_DRAIN: &str = "c9cb93fb9241fe012c4a1b211d0a6faf432cdad099dbdac84ff07b96ac2107fb";
const FIRST: u64 = 91_635_542;
const END: u64 = 91_671_049;
const OVERLAP_END: u64 = 91_664_048;
const ANCHOR: &str = "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js";
const LAST: &str = "7x5nFEx6fbqx6ysMANxSvbbnci4vabY3xp4T94JoHenh";
const ACCOUNTS: &str = "32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR";
const RAW_START: u64 = 92_024_232_604;
const RAW_OVERLAP_END: u64 = 92_087_357_381;
const CHECKPOINTS: &str = "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\nsnapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\nsnapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\nsnapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst\nsnapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst\nsnapshot-91671049-32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR.tar.zst\n";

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
        profile["schema"] == "foundation-epoch212-91671049-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 212
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["bootstrap_slot"] == FIRST - 1
            && profile["expected_positions"] == 35508
            && profile["expected_poh_blocks"] == 31000
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["publication_authorized"] == false,
        "foreign retained profile"
    );
    ensure!(
        src["schema"] == "foundation-212-91671049-source-prospect-v1"
            && src["epoch"] == 212
            && src["start_slot"] == FIRST
            && src["end_slot"] == END
            && src["new_first"] == OVERLAP_END + 1
            && src["full_positions"] == 35508
            && src["full_blocks"] == 31000
            && src["full_skips"] == 4508
            && src["new_positions"] == 7001
            && src["new_blocks"] == 6100
            && src["new_skips"] == 901
            && src["strict_prefix"]
                == json!({"first": FIRST,"last": OVERLAP_END,"positions":28507,"blocks":24900,"skips":3607,"raw_start":RAW_START})
            && src["proven_compact_only"] == json!([91638123, 91647491, 91659980])
            && src["new_compact_only"] == json!([])
            && src["corrected_compact_equals_all_finalized"] == true
            && profile["normalized_history_accepted"] == false
            && profile["strict_overlap_required"]["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && src["current_closure_claimed"] == false
            && src["publication_authorized"] == false,
        "foreign retained source, strict prefix or compact-index exceptions"
    );
    ensure!(
        src["edges"]["91664049"]["parentSlot"] == OVERLAP_END
            && src["edges"]["91664049"]["previousBlockhash"]
                == EPOCH212_91664048_RETAINED_DISK.terminal_block
            && src["edges"]["91671049"]["parentSlot"] == END - 1
            && src["edges"]["91671049"]["blockhash"] == LAST
            && src["edges"]["91671049"]["previousBlockhash"]
                == "HCXU3ThZvoeLDKueKcvjd8GgsPMuxeGfAWfpHv5quus8",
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

pub(crate) fn source() -> Result<Value> {
    let profile = profile_ref().read()?;
    ensure!(
        profile["source"] == json!(Reference::new(SOURCE, SOURCE_SHA)),
        "foreign source reference"
    );
    let src = Reference::new(SOURCE, SOURCE_SHA).read()?;
    source_policy(&profile, &src)?;
    let old = evidence(&src["current_source"], true)?;
    let mut finalized = old["finalized_slots"]
        .as_array()
        .context("prior finalized slots")?
        .clone();
    ensure!(
        finalized.len() == 24900 && finalized.last() == Some(&json!(OVERLAP_END)),
        "prior finalized range"
    );
    let mut next = OVERLAP_END + 1;
    let capture = evidence(&src["source_blocks"], true)?;
    for page in capture["pages"].as_array().context("finalized pages")? {
        let request = evidence(&page["request"], false)?;
        let response = evidence(&page["response"], false)?;
        let end = finalized_page_end(&request, next)?;
        ensure!(
            end == (next + 499).min(END)
                && request["id"] == format!("blocks-{next}-{end}")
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
        next == END + 1
            && finalized.len() == 31000
            && finalized.first() == Some(&json!(FIRST))
            && finalized.last() == Some(&json!(END))
            && finalized.iter().all(Value::is_u64)
            && finalized.windows(2).all(|s| s[0].as_u64() < s[1].as_u64())
            && capture["finalized_slots"] == json!(finalized[24900..])
            && [91638123, 91647491, 91659980]
                .iter()
                .all(|slot| !finalized.contains(&json!(slot))),
        "finalized pages do not reproduce source"
    );
    let checkpoints: Reference = serde_json::from_value(profile["checkpoint_names"].clone())?;
    ensure!(
        bound_bytes(&checkpoints.path, &checkpoints.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "all six checkpoint hashes required"
    );
    let bank = evidence(&profile["bootstrap_bank_witness"], true)?;
    let cold = &bank["result"]["checkpoint"];
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && cold["slot"] == FIRST - 1
            && cold["accounts_hash"] == EPOCH212_91664048_RETAINED_DISK.bootstrap_accounts
            && cold["last_blockhash"] == ANCHOR
            && cold["next_write_version"] == 92_024_232_604u64
            && cold["write_count"] == 0,
        "changed retained bootstrap Bank"
    );
    let (_, prior, _, poh, _) = prior_closure()?;
    ensure!(
        prior["first_recorded_slot"] == FIRST && poh["positions"] == 28507,
        "foreign verified overlap"
    );
    Ok(
        json!({"profile":profile_ref(),"source":Reference::new(SOURCE,SOURCE_SHA),"positions":35508,"blocks":31000,"skipped_slots":4508,
  "overlap_positions":28507,"new_positions":7001,"checkpoint_names":checkpoints,"publication_authorized":false}),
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
    let scope = &EPOCH212_91671049_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 35508)?;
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
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91671049_retained/verified_prefix.rs"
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
    verified_91664048_prefix(&profile, &terminal, &full, &done, &drain, &strict)?;
    terminal_policy(&terminal, &EPOCH212_91664048_RETAINED_DISK, 28507)?;
    poh_policy(&t, &terminal, &full, 28507, 24900, 3607)?;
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
        full["schema"] == "foundation-epoch212-91671049-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 35508, 31000, 4508)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH212_91664048_RETAINED_DISK;
    let successor = &EPOCH212_91671049_RETAINED_DISK;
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
        normalized::compare("epoch212 retained 91664048 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch212-91671049-strict-retained-overlap-v1","epoch":212,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":28507,"blocks":24900,"skipped_slots":3607,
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
        ("slots (blk+skipped)", 35508),
        ("slot frames visited", 35508),
        ("blocks", 31000),
        ("skipped slots", 4508),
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
        .strip_prefix("full PoH verify: epoch=212 slot_start=91635542 slot_count=35508 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 31,000 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 31,000 blocks")?;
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
        format!("CANONICAL TERMINAL OK: expected slot=91671049 blockhash={LAST}, actual=");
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
                "slot=91671049 parent_slot=91671048 parent_blockhash=HCXU3ThZvoeLDKueKcvjd8GgsPMuxeGfAWfpHv5quus8 blockhash={LAST}"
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
        json!({"positions":35508,"blocks":31000,"skipped_slots":4508,"transcript_verified":true,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained212_91671049_rejects_prior_completion_and_cursor_drift() {
        let sample: Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91671049_retained/verified-prefix-example.json")).unwrap();
        let check = |v: &Value| {
            verified_91664048_prefix(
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
            "full PoH verify: epoch=212 slot_start=91635542 slot_count=35508 buckets=12 threads=2\n  slots (blk+skipped): 35,508\n  slot frames visited: 35,508\n  blocks: 31,000\n  skipped slots: 4,508\n  PoH recompute: 31,000 OK, 0 mismatched\n  blockhash chain intact across all 31,000 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=91635541 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=91671049 blockhash={LAST}, actual=Some(expected)\nfirst block: slot=91635542 parent_slot=91635541 parent_blockhash={ANCHOR} blockhash=5sHW4YZBG6Kj92RdiZ3UezNxoMvsCkgABYs64MUhTv8L\nlast block: slot=91671049 parent_slot=91671048 parent_blockhash=HCXU3ThZvoeLDKueKcvjd8GgsPMuxeGfAWfpHv5quus8 blockhash={LAST}\n"
        )
    }
    #[test]
    fn retained212_91671049_full_poh_requires_every_count_and_edge() {
        let text = full_transcript();
        transcript_policy(&text).unwrap();
        for (a, b) in [
            ("35,508", "21,365"),
            ("31,000", "18,699"),
            ("4,508", "2,665"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=1"),
            ("epoch=212", "epoch=213"),
            ("parent_slot=91671048", "parent_slot=91649761"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(a, b)).is_err(), "{a}");
        }
        assert!(transcript_policy(&(text.clone() + &text)).is_err());
    }
    #[test]
    fn retained212_91671049_poh_rejects_foreign_invocation_and_partial_overlap() {
        let tref = Reference::new("/fixture/terminal.json", &"a".repeat(64));
        let t = json!({"invocation_id":"1234567890abcdef1234567890abcdef","private_output":{"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let p = json!({"terminal":tref,"producer_invocation":t["invocation_id"],"verifier_invocation":"abcdef1234567890abcdef1234567890","archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"full_poh_verified":true,"positions":35508,"blocks":31000,"skipped_slots":4508,"publication_authorized":false});
        poh_policy(&tref, &t, &p, 35508, 31000, 4508).unwrap();
        for (key, value) in [
            ("positions", json!(28507)),
            ("blocks", json!(24900)),
            ("skipped_slots", json!(3607)),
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
                poh_policy(&tref, &t, &bad, 35508, 31000, 4508).is_err(),
                "{key}"
            );
        }
    }
    #[test]
    fn retained212_91671049_terminal_requires_same_successful_producer_and_full_extent() {
        let s = &EPOCH212_91671049_RETAINED_DISK;
        let t = json!({"schema":s.terminal_schema,"epoch":212,"unit":s.unit,"invocation_id":"1234567890abcdef1234567890abcdef","state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"bootstrap_slot":s.bootstrap,"first_recorded_slot":s.first_record,"last_slot":s.last,"recorded_positions":35508,"publication_authorized":false,"producer":{"Id":s.unit,"InvocationID":"1234567890abcdef1234567890abcdef","ExecMainStatus":"0","Result":"success"},"private_output":{"native_manifest_complete_verified":true,"archive":{"path":format!("{}/{}",s.root,s.archive)},"manifest":{"path":format!("{}/{}.segment.json",s.root,s.archive)},"terminal_checkpoint":{"slot":s.last,"slot_complete":true,"last_blockhash":s.terminal_block,"accounts_hash":s.terminal_accounts}}});
        terminal_policy(&t, s, 35508).unwrap();
        for (key, v) in [
            ("recorded_positions", json!(28507)),
            ("last_slot", json!(91664048)),
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", Value::Null),
            ("failure", json!("failed")),
        ] {
            let mut bad = t.clone();
            bad[key] = v;
            assert!(terminal_policy(&bad, s, 35508).is_err(), "{key}");
        }
        let mut bad = t.clone();
        bad["producer"]["InvocationID"] = json!("abcdef1234567890abcdef1234567890");
        assert!(terminal_policy(&bad, s, 35508).is_err());
    }
    #[test]
    fn retained212_91671049_final_completion_requires_both_full_poh_and_strict_overlap() {
        let t = json!({"path":format!("{STATE}/terminal.json"),"sha256":"a".repeat(64)});
        let f = json!({"path":format!("{VERIFY}/poh-completion.json"),"sha256":"b".repeat(64)});
        let p = json!({"launch":{"path":"launch","sha256":"launch"},"terminal":t,"producer_invocation":"1234567890abcdef1234567890abcdef","verifier_invocation":"abcdef1234567890abcdef1234567890","reader":{"sha256":"reader"},"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"},"stdout":{"path":"stdout","sha256":"out"},"stderr":{"path":"stderr","sha256":"err"},"positions":35508,"blocks":31000,"skipped_slots":4508,"full_poh_verified":true,"publication_authorized":false});
        let mut c = p.clone();
        c["schema"] = json!("foundation-epoch212-91671049-independent-private-full-and-overlap-v1");
        c["full_poh"] = f.clone();
        c["strict_overlap_verified"] = json!(true);
        c["overlap_positions"] = json!(28507);
        let o = json!({"schema":"foundation-epoch212-91671049-strict-retained-overlap-v1","epoch":212,"successor":t,"successor_full_poh":f,"successor_invocation":p["producer_invocation"],"successor_archive":p["archive"],"predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},"predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,"last_slot":OVERLAP_END,"positions":28507,"blocks":24900,"skipped_slots":3607,"strict_overlap_accepted":true,"normalized_sha256":"f".repeat(64),"raw_write_start":RAW_START,"raw_write_end_exclusive":RAW_OVERLAP_END,"publication_authorized":false});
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
    fn retained212_91671049_finalized_pages_allow_bounded_contiguous_chunks() {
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
    fn retained212_91671049_actual_source_and_prior_closure_revalidate() {
        source().unwrap();
        let p = profile_ref().read().unwrap();
        let s = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        source_policy(&p, &s).unwrap();
        for (key, v) in [
            ("full_positions", json!(28507)),
            ("full_blocks", json!(18699)),
            ("full_skips", json!(2665)),
            ("proven_compact_only", json!([])),
            ("new_compact_only", json!([91647491])),
            ("new_blocks", json!(1)),
            ("new_positions", json!(7143)),
        ] {
            let mut bad = s.clone();
            bad[key] = v;
            assert!(source_policy(&p, &bad).is_err(), "{key}");
        }
        for (key, v) in [
            ("last_slot", json!(OVERLAP_END)),
            ("expected_positions", json!(28507)),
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
        c["schema"] == "foundation-epoch212-91671049-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 28507
            && c["positions"] == 35508
            && c["blocks"] == 31000
            && c["skipped_slots"] == 4508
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
        overlap["schema"] == "foundation-epoch212-91671049-strict-retained-overlap-v1"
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
            && overlap["positions"] == 28507
            && overlap["blocks"] == 24900
            && overlap["skipped_slots"] == 3607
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
    poh_policy(&terminal_ref, &t, &full, 35508, 31000, 4508)?;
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
 "positions":35508,"overlap_positions":28507,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}
