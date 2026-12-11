//! Complete retained epoch 230 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon230-99681184-retained-disk-dec11-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon230-99681184-retained-private-verification-v1";
const PROFILE: &str = "2eeb45913c3429d3d3147aa1d222b0406851afe7326208a7a46ee2cd2ffb6a01";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon230-99681184-retained-workerless-dec11-v2/source-prospect.json";
const SOURCE_SHA: &str = "4de1499383079c9e817edc01d07e014d92599f3115a5fb4bcb7393d0affce72c";
const PRIOR_TERMINAL: &str = "efd9a1123f7ce0ace885df2bc3a5c7ec41097d36f457dac156fe5162ea83920d";
const PRIOR_POH: &str = "3f42ac95296a07381198f5543576d7d198937f750ce1c973c8ce75b16cb91906";
const PRIOR_DRAIN: &str = "08709794f562d7e551f5eba020f92b75fb1c08dfca494c465bdc1a91d5673c39";
const OLD_VERIFY: &str = "/var/lib/jetstreamer/horizon230-99673304-stock-private-verification-v1";
const FIRST: u64 = 99_665_645;
const END: u64 = 99_681_184;
const OVERLAP_END: u64 = 99_673_304;
const ANCHOR: &str = "5RnP4tgWFkQpNGBH4E6DHgmtuioo7Px8Us4uXdnbrYf2";
const LAST: &str = "E3EsRKtj9Wfj4YeABHrixz7nEnB52LGq1AekYxAbmfC2";
const ACCOUNTS: &str = "77V7YqjqZeNFv7YAvZb6e2MAbHuTErKYBc32ACLKTeo6";
const RAW_START: u64 = 117_325_814_527;
const RAW_OVERLAP_END: u64 = 117_351_168_029;
const CHECKPOINTS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99681184_retained/epoch-hashes.txt"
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
        profile["schema"] == "foundation-epoch230-99681184-retained-disk-runtime-profile-v1"
            && profile["epoch"] == 230
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == END
            && profile["expected_positions"] == 15540
            && profile["expected_poh_blocks"] == 14700
            && profile["expected_terminal_blockhash"] == LAST
            && profile["expected_terminal_accounts_hash"] == ACCOUNTS
            && profile["normalized_history_accepted"] == false
            && profile["publication_authorized"] == false,
        "foreign retained epoch 230 profile"
    );
    let strict = &src["strict_overlap"];
    let new = &src["new_interval"];
    ensure!(
        src["schema"] == "foundation-epoch230-retained-99681184-source-candidate-v1"
            && src["base_slot"] == FIRST - 1
            && src["seam_slot"] == OVERLAP_END
            && src["terminal_slot"] == END
            && src["full_window"]
                == json!({"positions":15540,"blocks":14700,"skips":840,"indexed_bytes":12646148222u64})
            && strict["first"] == FIRST
            && strict["last"] == OVERLAP_END
            && strict["positions"] == 7660
            && strict["blocks"] == 7200
            && strict["skips"] == 460
            && new["first"] == OVERLAP_END + 1
            && new["last"] == END
            && new["positions"] == 7880
            && new["blocks"] == 7500
            && new["skips"] == 380
            && profile["strict_overlap_required"]["raw_write_start"] == RAW_START
            && profile["strict_overlap_required"]["raw_write_end_exclusive"] == RAW_OVERLAP_END
            && profile["bootstrap_bank_witness"] == src["bootstrap_bank"]
            && profile["required_warm_seam"] == src["required_warm_seam"]
            && profile["predecessor_terminal"] == src["predecessor"]["terminal"]
            && profile["predecessor_poh_drain"] == src["predecessor"]["drain"]
            && src["target_snapshot_object"]["accounts_hash"] == ACCOUNTS
            && src["target_blockhash"] == LAST
            && src["snapshot_body_bytes_to_transfer"] == 0,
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
    let a = evidence(&src["prefix_source"], true)?;
    let b = evidence(&src["suffix_source"], true)?;
    check_slots(&a, FIRST, OVERLAP_END, 7200)?;
    check_slots(&b, OVERLAP_END + 1, END, 7500)?;
    ensure!(
        b["previous_source"] == src["prefix_source"]
            && a["raw_index"] == b["raw_index"]
            && a["edges"]["99673304"] == b["edges"]["99673304"]
            && b["edges"]["99673305"]["parentSlot"] == OVERLAP_END
            && b["edges"]["99673305"]["previousBlockhash"] == a["edges"]["99673304"]["blockhash"]
            && b["edges"]["99681184"]["blockhash"] == LAST,
        "source seam or terminal differs"
    );
    let names: Reference = serde_json::from_value(profile["checkpoint_names"].clone())?;
    ensure!(
        bound_bytes(&names.path, &names.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "checkpoint names"
    );
    let bank = evidence(&src["bootstrap_bank"], true)?;
    let cold = &bank["result"]["checkpoint"];
    let (_, prior, _, _, _) = prior_closure()?;
    ensure!(
        bank["result"]["comparison"]["consensus_match"] == true
            && bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && cold == &src["cold_bootstrap"]
            && cold == &prior["private_output"]["bootstrap_checkpoint"]
            && cold["next_write_version"] == RAW_START
            && cold["write_count"] == 0
            && src["required_warm_seam"] == prior["private_output"]["terminal_checkpoint"]
            && src["required_warm_seam"]["next_write_version"] == RAW_OVERLAP_END
            && src["required_warm_seam"]["write_count"] == 215,
        "cold restore or warm seam changed"
    );
    Ok(
        json!({"profile":profile_ref(),"source":sref,"positions":15540,"blocks":14700,"skipped_slots":840,
          "overlap_positions":7660,"new_positions":7880,"checkpoint_names":names,"publication_authorized":false}),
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
    let scope = &EPOCH230_99681184_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 15540)?;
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
    let scope = &EPOCH230_99673304_STOCK_DISK;
    let t = Reference::new(Path::new(scope.state).join("terminal.json"), PRIOR_TERMINAL);
    let p = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_POH);
    let d = Reference::new(
        Path::new(OLD_VERIFY).join("verified-drain.json"),
        PRIOR_DRAIN,
    );
    let terminal = t.read()?;
    let poh = p.read()?;
    let drain = d.read()?;
    terminal_policy(&terminal, scope, 7660)?;
    poh_policy(&t, &terminal, &poh, 7660, 7200, 460)?;
    ensure!(
        poh["schema"] == "foundation-epoch230-99673304-independent-private-poh-v1"
            && terminal["invocation_id"] == "380f095e155e45f68a1bccf2ebc10a98"
            && poh["verifier_invocation"] == "987b2ca7b38042b6b2a9aad6f22db720"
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
        full["schema"] == "foundation-epoch230-99681184-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 15540, 14700, 840)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH230_99673304_STOCK_DISK;
    let successor = &EPOCH230_99681184_RETAINED_DISK;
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
        normalized::compare("epoch230 retained 99673304 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch230-99681184-strict-retained-overlap-v1","epoch":230,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":7660,"blocks":7200,"skipped_slots":460,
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
        ("slots (blk+skipped)", 15540),
        ("slot frames visited", 15540),
        ("blocks", 14700),
        ("skipped slots", 840),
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
        .strip_prefix("full PoH verify: epoch=230 slot_start=99665645 slot_count=15540 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 14,700 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 14,700 blocks")?;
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
                "slot=99681184 parent_slot=99681183 parent_blockhash=7AQbQS8hDsMMS5m3EPGjTiPTNwJz69SJERNrmq6Wwdve blockhash={LAST}"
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
        json!({"positions":15540,"blocks":14700,"skipped_slots":840,"transcript_verified":true,"publication_authorized":false}),
    )
}
fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch230-99681184-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 7660
            && c["positions"] == 15540
            && c["blocks"] == 14700
            && c["skipped_slots"] == 840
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
        overlap["schema"] == "foundation-epoch230-99681184-strict-retained-overlap-v1"
            && overlap["epoch"] == 230
            && overlap["successor"] == c["terminal"]
            && overlap["successor_full_poh"] == c["full_poh"]
            && overlap["successor_invocation"] == c["producer_invocation"]
            && overlap["successor_archive"] == c["archive"]
            && overlap["predecessor"]["sha256"] == PRIOR_TERMINAL
            && overlap["predecessor_full_poh"]["sha256"] == PRIOR_POH
            && overlap["predecessor_verified_drain"]["sha256"] == PRIOR_DRAIN
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == OVERLAP_END
            && overlap["positions"] == 7660
            && overlap["blocks"] == 7200
            && overlap["skipped_slots"] == 460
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
    poh_policy(&terminal_ref, &t, &full, 15540, 14700, 840)?;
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
 "positions":15540,"overlap_positions":7660,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires sealed epoch 230 profile, actual source pages and completed predecessor"]
    fn retained_230_validates_the_complete_source_and_previous_full_poh() {
        let actual = source().unwrap();
        assert_eq!(actual["positions"], 15540);
        assert_eq!(actual["overlap_positions"], 7660);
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
                poh_policy(&prior, &terminal, &changed, 7660, 7200, 460).is_err(),
                "{field}"
            );
        }
    }

    #[test]
    fn retained_230_transcript_rejects_foreign_coverage_anchor_and_terminal() {
        let transcript = format!(
            "full PoH verify: epoch=230 slot_start=99665645 slot_count=15540 buckets=1 threads=2\n  slots (blk+skipped): 15,540\n  slot frames visited: 15,540\n  blocks: 14,700\n  skipped slots: 840\n  PoH recompute: 14,700 OK, 0 mismatched\n  blockhash chain intact across all 14,700 blocks\n  first block: slot=99665645 parent_slot=99665644 parent_blockhash={ANCHOR} blockhash=5sPKuR7RHbmqcLU3sFeZjneE3LL63LvwxGvKPbdGu2nP\n  last block: slot=99681184 parent_slot=99681183 parent_blockhash=7AQbQS8hDsMMS5m3EPGjTiPTNwJz69SJERNrmq6Wwdve blockhash={LAST}\n  chain anchor:        slot=99665644 blockhash={ANCHOR}\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nCANONICAL TERMINAL OK: expected slot={END} blockhash={LAST}, actual=Some(ChainPoint {{ slot: {END}, blockhash: {LAST} }})\n"
        );
        transcript_policy(&transcript).unwrap();
        for (original, replacement) in [
            ("actual=Some", "actual=None"),
            ("slots (blk+skipped): 15,540", "slots (blk+skipped): 7,660"),
            ("skipped slots: 840", "skipped slots: 841"),
            ("parent_slot=99681183", "parent_slot=99681182"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=3"),
            (ANCHOR, LAST),
        ] {
            assert!(transcript_policy(&transcript.replace(original, replacement)).is_err());
        }
    }
}
