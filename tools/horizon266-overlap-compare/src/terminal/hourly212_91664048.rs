//! Complete retained epoch 212 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon212-91664048-retained-disk-dec11-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon212-91664048-retained-private-verification-v1";
const PROFILE: &str = "833e4d5dd584adae89c8f59811a2e4acc50709978a3309bddf95dae8aacf7ce8";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon212-91664048-retained-source-inputs-v1/source-prospect.json";
const SOURCE_SHA: &str = "55beec7127bd357e0e1815fbfec2a5e972680ee7d387e0b2383db23e23699b88";
const PRIOR_TERMINAL: &str = "6b59312cb3afc537157013502ed1a7cdd90a074704a1b923ea16e0515a0c3a56";
const PRIOR_POH: &str = "b31c2634a547b5f13d45d2a58755e4810ce1acc9ce0908eb85ad791bc5b1991a";
const PRIOR_DRAIN: &str = "41801ff211d83f689c5dd5bdea46a5f4bb4718b36b5d7d53bdc8a7dd15d54d5e";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1";
const FIRST: u64 = 91_635_542;
const END: u64 = 91_664_048;
const OVERLAP_END: u64 = 91_656_907;
const ANCHOR: &str = "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js";
const LAST: &str = "6Di3Q9EuiMQd7cr1DGqPf67UdHWSbRQ7poYw3kvd6opH";
const ACCOUNTS: &str = "HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz";
const PRIOR_COMPLETION: &str = "ed55817794dfd969f2f8ba2ba81fc28db892c11c25f8324e329394b4f21f2d71";
const PRIOR_STRICT: &str = "937ede356eeaab2743a6b701e1bdc0c9859fd2f542da614e6659f4bee1c7e5d5";
const RAW_START: u64 = 92_024_232_604;
const RAW_OVERLAP_END: u64 = 92_071_525_255;
const CHECKPOINTS: &str = concat!(
    "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst\n",
    "snapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst\n",
    "snapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst\n",
    "snapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst\n",
    "snapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst\n"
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
    value.as_str().is_some_and(|s| hex(s, 32) && s.bytes().any(|b| b != b'0'))
}

fn source_policy(profile: &Value, src: &Value) -> Result<()> {
    ensure!(
        profile["schema"] == "foundation-epoch212-91664048-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 212
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["bootstrap_slot"] == FIRST - 1
            && profile["expected_positions"] == 28507
            && profile["expected_poh_blocks"] == 24900
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["publication_authorized"] == false,
        "foreign retained profile"
    );
    let slots = src["finalized_slots"]
        .as_array()
        .context("finalized slots")?;
    let slots = slots
        .iter()
        .map(|v| v.as_u64().context("numeric slot"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        src["schema"] == "foundation-212-91664048-readonly-source-prospect-v1"
            && src["epoch"] == 212
            && src["first"] == FIRST
            && src["last"] == END
            && src["positions"] == 28507
            && src["total_blocks"] == 24900
            && src["total_skips"] == 3607
            && src["overlap_positions"] == 21366
            && src["new_positions"] == 7141
            && src["new_blocks"] == 6200
            && src["new_skips"] == 941
            && src["overlap_blocks"] == 18700 && src["overlap_skips"] == 2666
            && src["required_new_strict_overlap"]["first"] == FIRST
            && src["required_new_strict_overlap"]["last"] == OVERLAP_END
            && src["required_new_strict_overlap"]["positions"] == 21366
            && src["required_new_strict_overlap"]["blocks"] == 18700
            && src["required_new_strict_overlap"]["skips"] == 2666
            && src["required_new_strict_overlap"]["raw_write_start"] == RAW_START
            && src["required_new_strict_overlap"]["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && profile["strict_overlap_required"] == src["required_new_strict_overlap"]
            && profile["normalized_history_accepted"] == false
            && src["compact_only"] == json!([91638123, 91647491, 91659980])
            && src["finalized_only"] == json!([])
            && slots.len() == 24900
            && slots.first() == Some(&FIRST)
            && slots.last() == Some(&END)
            && slots.windows(2).all(|p| p[0] < p[1])
            && !slots.contains(&91638123)
            && !slots.contains(&91647491)
            && !slots.contains(&91659980),
        "incomplete corrected retained source"
    );
    ensure!(
        src["new_first_block"]["parentSlot"] == OVERLAP_END
            && src["new_first_block"]["previousBlockhash"]
                == EPOCH212_91656907_RETAINED_DISK.terminal_block
            && src["terminal_block"]["parentSlot"] == END - 1
            && src["terminal_block"]["blockhash"] == LAST
            && src["terminal_block"]["previousBlockhash"]
                == "BFMPkkUc6V56KZ7WUsL36BmVL35pkgL9w3oN3J2CNARu",
        "foreign retained edge"
    );
    Ok(())
}

fn finalized_page_end(request: &Value, next: u64) -> Result<u64> {
    let end = request["params"][1].as_u64().context("finalized page end")?;
    ensure!(request["method"] == "getBlocks"
        && request["params"][0] == next
        && next <= end && end <= END && end - next < 1000
        && request["params"][2]["commitment"] == "finalized",
        "foreign finalized page bounds");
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
    let old = evidence(&src["prior_source"], true)?;
    let mut finalized = old["finalized_slots"]
        .as_array()
        .context("prior finalized slots")?
        .clone();
    ensure!(
        finalized.len() == 18700 && finalized.last() == Some(&json!(OVERLAP_END)),
        "prior finalized range"
    );
    let mut next = OVERLAP_END + 1;
    for page in src["pages"].as_array().context("finalized pages")? {
        let request = evidence(&page["request"], false)?;
        let response = evidence(&page["response"], false)?;
        let end = finalized_page_end(&request, next)?;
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
        next == END + 1 && Value::Array(finalized) == src["finalized_slots"],
        "finalized pages do not reproduce source"
    );
    let checkpoints: Reference = serde_json::from_value(profile["checkpoint_names"].clone())?;
    ensure!(
        bound_bytes(&checkpoints.path, &checkpoints.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "all five checkpoint hashes required"
    );
    let bank = evidence(&profile["bootstrap_bank_witness"], true)?;
    let cold = &bank["result"]["checkpoint"];
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["result"]["comparison"]["consensus_match"] == true
            && cold["slot"] == FIRST - 1
            && cold["accounts_hash"] == EPOCH212_91656907_RETAINED_DISK.bootstrap_accounts
            && cold["last_blockhash"] == ANCHOR
            && cold["next_write_version"] == 92_024_232_604u64
            && cold["write_count"] == 0,
        "changed retained bootstrap Bank"
    );
    let (_, prior, _, poh, _) = prior_closure()?;
    ensure!(
        prior["first_recorded_slot"] == FIRST && poh["positions"] == 21366,
        "foreign verified overlap"
    );
    Ok(
        json!({"profile":profile_ref(),"source":Reference::new(SOURCE,SOURCE_SHA),"positions":28507,"blocks":24900,"skipped_slots":3607,
  "overlap_positions":21366,"new_positions":7141,"checkpoint_names":checkpoints,"publication_authorized":false}),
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
    let scope = &EPOCH212_91664048_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 28507)?;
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
fn recovery_fields(
    c: &Value,
    t: &Value,
    done: &Value,
    d: &Value,
    p: &Value,
    s: &Value,
    a: &Value,
) -> bool {
    done["schema"] == "foundation-epoch212-91656907-recovered-full-and-overlap-v1"
        && d["schema"] == "foundation-epoch212-91656907-recovered-verification-drain-v1"
        && a["schema"] == "foundation-epoch212-91656907-recovery-acceptance-v1"
        && valid_iid(&c["producer_invocation"])
        && valid_iid(&c["full_poh_invocation"])
        && valid_iid(&c["overlap_invocation"])
        && c["full_poh_invocation"] != c["overlap_invocation"]
        && t["invocation_id"] == c["producer_invocation"]
        && p["producer_invocation"] == c["producer_invocation"]
        && p["verifier_invocation"] == c["full_poh_invocation"]
        && [done, d, a].iter().all(|x| {
            x["full_poh_invocation"] == c["full_poh_invocation"]
                && x["overlap_invocation"] == c["overlap_invocation"]
                && x["original_unit_succeeded"] == false
        })
        && [done, a].iter().all(|x| {
            x["full_poh"] == c["full_poh"]
                && x["strict_overlap"] == c["strict_overlap"]
                && x["full_poh_verified"] == true
                && x["strict_overlap_verified"] == true
        })
        && a["positions"] == 21366
        && a["overlap_positions"] == 14222
        && done["overlap_positions"] == 14222
        && a["completion"] == c["completion"]
        && a["recovery_drain"] == c["recovery_drain"]
        && d["completion"] == c["completion"]
        && d["overlap_unit_succeeded"] == true
        && d["producer_closed"] == true
        && d["recovery_cgroup_gone"] == true
        && d["pid1_success_cursor"]
            .as_str()
            .is_some_and(|x| !x.is_empty())
        && t["state"] == "checkpoint-verified"
        && t["producer_drained"] == true
        && t["guard_drained"] == true
        && done["terminal"] == c["terminal"]
        && p["terminal"] == c["terminal"]
        && s["successor"] == c["terminal"]
        && [done, p].iter().all(|x| {
            x["positions"] == 21366
                && x["blocks"] == 18700
                && x["skipped_slots"] == 2666
                && x["archive"] == t["private_output"]["archive"]
                && x["manifest"] == t["private_output"]["manifest"]
        })
        && p["full_poh_verified"] == true
        && s["strict_overlap_accepted"] == true
        && s["positions"] == 14222
        && s["blocks"] == 12500
        && s["skipped_slots"] == 1722
        && s["raw_write_start"] == 92024232604_u64
        && s["raw_write_end_exclusive"] == 92055904684_u64
        && s["successor_archive"] == t["private_output"]["archive"]
        && s["successor_full_poh"] == c["full_poh"]
        && s["successor_invocation"] == c["producer_invocation"]
        && [t, done, d, p, s, a]
            .iter()
            .all(|x| x["publication_authorized"] == false)
}
fn prior_closure() -> Result<(Reference, Value, Reference, Value, Reference)> {
    let scope = &EPOCH212_91656907_RETAINED_DISK;
    let src = Reference::new(SOURCE, SOURCE_SHA).read()?;
    let refs = &src["completed_predecessor"];
    let t = Reference::new(Path::new(scope.state).join("terminal.json"), PRIOR_TERMINAL);
    let p = Reference::new("/var/lib/jetstreamer/horizon212-91656907-retained-private-verification-v1/poh-completion.json", PRIOR_POH);
    let d = Reference::new(Path::new(OLD_VERIFY).join("verified-drain.json"), PRIOR_DRAIN);
    let c = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_COMPLETION);
    let o = Reference::new(Path::new(OLD_VERIFY).join("strict-overlap.json"), PRIOR_STRICT);
    let a = Reference::new("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-strict-accepted-dec11-v1/composite-acceptance.json", "dc6586198296216164877d22347027278d775a5cdf2c2f057a21be67db7c5583");
    ensure!(refs["terminal"] == json!(t) && refs["full_poh"] == json!(p)
        && refs["recovery_drain"] == json!(d) && refs["completion"] == json!(c)
        && refs["strict_overlap"] == json!(o) && refs["composite_acceptance"] == json!(a)
        && refs["original_unit_succeeded"] == false,
        "foreign recovered predecessor bindings");
    let terminal = t.read()?;
    let poh = p.read()?;
    let drain = d.read()?;
    let completion = c.read()?;
    let prior_overlap = o.read()?;
    let composite = a.read()?;
    terminal_policy(&terminal, scope, 21366)?;
    poh_policy(&t, &terminal, &poh, 21366, 18700, 2666)?;
    ensure!(recovery_fields(refs, &terminal, &completion, &drain, &poh, &prior_overlap, &composite),
        "recovered predecessor lost its separate full PoH and overlap invocation");
    ensure!(poh["schema"] == "foundation-epoch212-91656907-independent-private-poh-v1"
        && terminal["private_output"]["terminal_checkpoint"] == src["checkpoint_obligations"]["91656907"]
        && terminal["private_output"]["archive"] == src["required_new_strict_overlap"]["archive"]
        && prior_overlap["first_slot"] == FIRST && prior_overlap["last_slot"] == 91649763
        && drain["pid1_success_cursor"].as_str().is_some_and(|v|v.starts_with("s=")),
        "recovered predecessor checkpoint or exact earlier strict prefix changed");
    recheck_outputs(&terminal)?;
    // Every receipt remains immutable; the original failed verification invocation is never relabeled successful.
    for (r, v) in [(&t,&terminal),(&p,&poh),(&d,&drain),(&c,&completion),(&o,&prior_overlap),(&a,&composite)] {
        ensure!(r.read()? == *v, "recovered predecessor receipt changed");
    }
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
        full["schema"] == "foundation-epoch212-91664048-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 28507, 24900, 3607)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH212_91656907_RETAINED_DISK;
    let successor = &EPOCH212_91664048_RETAINED_DISK;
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
        normalized::compare("epoch212 retained 91656907 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch212-91664048-strict-retained-overlap-v1","epoch":212,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":21366,"blocks":18700,"skipped_slots":2666,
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
        ("slots (blk+skipped)", 28507),
        ("slot frames visited", 28507),
        ("blocks", 24900),
        ("skipped slots", 3607),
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
        .strip_prefix("full PoH verify: epoch=212 slot_start=91635542 slot_count=28507 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 24,900 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 24,900 blocks")?;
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
        format!("CANONICAL TERMINAL OK: expected slot=91664048 blockhash={LAST}, actual=");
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
                "slot=91664048 parent_slot=91664047 parent_blockhash=BFMPkkUc6V56KZ7WUsL36BmVL35pkgL9w3oN3J2CNARu blockhash={LAST}"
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
        json!({"positions":28507,"blocks":24900,"skipped_slots":3607,"transcript_verified":true,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained212_91664048_recovery_rejects_false_original_success_and_identity_drift() {
        let source:Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_source/prepared/source-prospect.json")).unwrap();
        let fixture:Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_source/prepared/predecessor-evidence.json")).unwrap();
        let check=|x:&Value| recovery_fields(&source["completed_predecessor"],&x["terminal"],&x["completion"],&x["drain"],&x["full_poh"],&x["strict_overlap"],&x["composite"]);
        assert!(check(&fixture));
        for (row, field) in [
            ("completion", "original_unit_succeeded"), ("drain", "original_unit_succeeded"),
            ("composite", "original_unit_succeeded"), ("full_poh", "verifier_invocation"),
            ("completion", "full_poh_invocation"), ("drain", "overlap_invocation"),
            ("terminal", "invocation_id"), ("terminal", "producer_drained"),
            ("drain", "recovery_cgroup_gone"), ("completion", "strict_overlap"),
            ("strict_overlap", "raw_write_end_exclusive"), ("strict_overlap", "successor_archive"),
            ("completion", "manifest"), ("full_poh", "positions"),
            ("composite", "recovery_drain"), ("drain", "pid1_success_cursor"),
        ] {
            let mut bad=fixture.clone(); bad[row][field]=Value::Null;
            assert!(!check(&bad),"{row}/{field}");
        }
        let mut bad=fixture.clone();bad["completion"]["original_unit_succeeded"]=json!(true);
        assert!(!check(&bad));
        let mut bad_source=source.clone();bad_source["completed_predecessor"]["overlap_invocation"]=source["completed_predecessor"]["full_poh_invocation"].clone();
        assert!(!recovery_fields(&bad_source["completed_predecessor"],&fixture["terminal"],&fixture["completion"],&fixture["drain"],&fixture["full_poh"],&fixture["strict_overlap"],&fixture["composite"]));
    }
    fn full_transcript() -> String {
        format!(
            "full PoH verify: epoch=212 slot_start=91635542 slot_count=28507 buckets=12 threads=2\n  slots (blk+skipped): 28,507\n  slot frames visited: 28,507\n  blocks: 24,900\n  skipped slots: 3,607\n  PoH recompute: 24,900 OK, 0 mismatched\n  blockhash chain intact across all 24,900 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=91635541 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=91664048 blockhash={LAST}, actual=Some(expected)\nfirst block: slot=91635542 parent_slot=91635541 parent_blockhash={ANCHOR} blockhash=5sHW4YZBG6Kj92RdiZ3UezNxoMvsCkgABYs64MUhTv8L\nlast block: slot=91664048 parent_slot=91664047 parent_blockhash=BFMPkkUc6V56KZ7WUsL36BmVL35pkgL9w3oN3J2CNARu blockhash={LAST}\n"
        )
    }
    #[test]
    fn retained212_91664048_full_poh_requires_every_count_and_edge() {
        let text = full_transcript();
        transcript_policy(&text).unwrap();
        for (a, b) in [
            ("28,507", "21,365"),
            ("24,900", "18,699"),
            ("3,607", "2,665"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=1"),
            ("epoch=212", "epoch=213"),
            ("parent_slot=91664047", "parent_slot=91649761"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(a, b)).is_err(), "{a}");
        }
        assert!(transcript_policy(&(text.clone() + &text)).is_err());
    }
    #[test]
    fn retained212_91664048_poh_rejects_foreign_invocation_and_partial_overlap() {
        let tref = Reference::new("/fixture/terminal.json", &"a".repeat(64));
        let t = json!({"invocation_id":"1234567890abcdef1234567890abcdef","private_output":{"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let p = json!({"terminal":tref,"producer_invocation":t["invocation_id"],"verifier_invocation":"abcdef1234567890abcdef1234567890","archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"full_poh_verified":true,"positions":28507,"blocks":24900,"skipped_slots":3607,"publication_authorized":false});
        poh_policy(&tref, &t, &p, 28507, 24900, 3607).unwrap();
        for (key, value) in [
            ("positions", json!(21366)),
            ("blocks", json!(18700)),
            ("skipped_slots", json!(2666)),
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
                poh_policy(&tref, &t, &bad, 28507, 24900, 3607).is_err(),
                "{key}"
            );
        }
    }
    #[test]
    fn retained212_91664048_terminal_requires_same_successful_producer_and_full_extent() {
        let s = &EPOCH212_91664048_RETAINED_DISK;
        let t = json!({"schema":s.terminal_schema,"epoch":212,"unit":s.unit,"invocation_id":"1234567890abcdef1234567890abcdef","state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"bootstrap_slot":s.bootstrap,"first_recorded_slot":s.first_record,"last_slot":s.last,"recorded_positions":28507,"publication_authorized":false,"producer":{"Id":s.unit,"InvocationID":"1234567890abcdef1234567890abcdef","ExecMainStatus":"0","Result":"success"},"private_output":{"native_manifest_complete_verified":true,"archive":{"path":format!("{}/{}",s.root,s.archive)},"manifest":{"path":format!("{}/{}.segment.json",s.root,s.archive)},"terminal_checkpoint":{"slot":s.last,"slot_complete":true,"last_blockhash":s.terminal_block,"accounts_hash":s.terminal_accounts}}});
        terminal_policy(&t, s, 28507).unwrap();
        for (key, v) in [
            ("recorded_positions", json!(21366)),
            ("last_slot", json!(91656907)),
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", Value::Null),
            ("failure", json!("failed")),
        ] {
            let mut bad = t.clone();
            bad[key] = v;
            assert!(terminal_policy(&bad, s, 28507).is_err(), "{key}");
        }
        let mut bad = t.clone();
        bad["producer"]["InvocationID"] = json!("abcdef1234567890abcdef1234567890");
        assert!(terminal_policy(&bad, s, 28507).is_err());
    }
    #[test]
    fn retained212_91664048_final_completion_requires_both_full_poh_and_strict_overlap() {
        let t = json!({"path":format!("{STATE}/terminal.json"),"sha256":"a".repeat(64)});
        let f = json!({"path":format!("{VERIFY}/poh-completion.json"),"sha256":"b".repeat(64)});
        let p = json!({"launch":{"path":"launch","sha256":"launch"},"terminal":t,"producer_invocation":"1234567890abcdef1234567890abcdef","verifier_invocation":"abcdef1234567890abcdef1234567890","reader":{"sha256":"reader"},"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"},"stdout":{"path":"stdout","sha256":"out"},"stderr":{"path":"stderr","sha256":"err"},"positions":28507,"blocks":24900,"skipped_slots":3607,"full_poh_verified":true,"publication_authorized":false});
        let mut c = p.clone();
        c["schema"] = json!("foundation-epoch212-91664048-independent-private-full-and-overlap-v1");
        c["full_poh"] = f.clone();
        c["strict_overlap_verified"] = json!(true);
        c["overlap_positions"] = json!(21366);
        let o = json!({"schema":"foundation-epoch212-91664048-strict-retained-overlap-v1","epoch":212,"successor":t,"successor_full_poh":f,"successor_invocation":p["producer_invocation"],"successor_archive":p["archive"],"predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},"predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,"last_slot":OVERLAP_END,"positions":21366,"blocks":18700,"skipped_slots":2666,"strict_overlap_accepted":true,"normalized_sha256":"f".repeat(64),"raw_write_start":RAW_START,"raw_write_end_exclusive":RAW_OVERLAP_END,"publication_authorized":false});
        completion_policy(&c, &p, &o).unwrap();
        for (key, value) in [
            ("strict_overlap_accepted", json!(false)),
            ("positions", json!(14221)),
            ("last_slot", json!(END)),
            ("normalized_sha256", Value::Null),
            ("raw_write_start", json!(RAW_START+1)),
            ("raw_write_end_exclusive", json!(RAW_OVERLAP_END-1)),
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
    fn retained212_91664048_finalized_pages_allow_bounded_contiguous_chunks() {
        let next = OVERLAP_END + 1;
        for width in [1, 500, 1000] {
            let request = json!({"method":"getBlocks","params":[next,next+width-1,{"commitment":"finalized"}]});
            assert_eq!(finalized_page_end(&request,next).unwrap(),next+width-1);
        }
        let request = json!({"method":"getBlocks","params":[END-114,END,{"commitment":"finalized"}]});
        assert_eq!(finalized_page_end(&request,END-114).unwrap(),END);
        for (start,end) in [(next+1,next+500),(next-1,next+500),(next,next-1),(next,next+1000),(END,END+1)] {
            let request=json!({"method":"getBlocks","params":[start,end,{"commitment":"finalized"}]});
            assert!(finalized_page_end(&request,if start==END {END} else {next}).is_err());
        }
        let mut request=json!({"method":"getBlocks","params":[next,next+499,{"commitment":"finalized"}]});
        request["params"][2]["commitment"]=json!("confirmed");
        assert!(finalized_page_end(&request,next).is_err());
        request["params"][2]["commitment"]=json!("finalized");
        request["method"]=json!("getBlock");
        assert!(finalized_page_end(&request,next).is_err());
        request["method"]=json!("getBlocks"); request["params"][1]=Value::Null;
        assert!(finalized_page_end(&request,next).is_err());
    }

    #[test]
    #[ignore = "requires sealed actual profile and prior accepted receipts; no replay or payload scan"]
    fn retained212_91664048_actual_source_and_prior_closure_revalidate() {
        source().unwrap();
        let p = profile_ref().read().unwrap();
        let s = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        source_policy(&p, &s).unwrap();
        for (key, v) in [
            ("positions", json!(21366)),
            ("total_blocks", json!(18699)),
            ("total_skips", json!(2665)),
            ("compact_only", json!([])),
            ("finalized_only", json!([91647491])),
            ("overlap_positions", json!(14221)),
            ("new_positions", json!(7143)),
        ] {
            let mut bad = s.clone();
            bad[key] = v;
            assert!(source_policy(&p, &bad).is_err(), "{key}");
        }
        for (key, v) in [
            ("last_slot", json!(OVERLAP_END)),
            ("expected_positions", json!(21366)),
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
        c["schema"] == "foundation-epoch212-91664048-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 21366
            && c["positions"] == 28507
            && c["blocks"] == 24900
            && c["skipped_slots"] == 3607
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
        overlap["schema"] == "foundation-epoch212-91664048-strict-retained-overlap-v1"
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
            && overlap["positions"] == 21366
            && overlap["blocks"] == 18700
            && overlap["skipped_slots"] == 2666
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
    poh_policy(&terminal_ref, &t, &full, 28507, 24900, 3607)?;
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
 "positions":28507,"overlap_positions":21366,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}
