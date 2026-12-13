//! Complete retained epoch 264 verification and strict replay-overlap acceptance.
//! No account-history exemption or cursor normalization is authorized by this route.
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon264-114156709-retained-private-verification-v1";
const PROFILE: &str = "32181df1e7e5ede8e8734421e221769acbe049bff10d9e5fec01b56ae09ba8e0";
const SOURCE: &str = "/var/lib/jetstreamer/horizon264-114156709-retained-v3-source-close-dec13-v1/output/source-candidate.json";
const SOURCE_SHA: &str = "e95089e3bc8784c735ef8e7cbdbc09de5ad0a4caffe8a138214b046d2713548b";
const PRIOR_TERMINAL: &str = "703276261a7fd4e8f138cf7cc9a11c31a7b43ebe93e2586d5c996a23936be2ab";
const PRIOR_POH: &str = "c5060a431e73c9c7c7b97e81fef714975432646b7b3be79eccd5bf8ddd16c951";
const PRIOR_DRAIN: &str = "b4f3f5e1691d7a3e44aef6b66c5514cbb7364b72d964d3114e30b1e9e6a8a29f";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon264-114149276-retained-private-verification-v3";
const FIRST: u64 = 114_128_537;
const END: u64 = 114_156_709;
const OVERLAP_END: u64 = 114_149_276;
const ANCHOR: &str = "77UZQxn3VSBPdcsfPmhML15PjotZcWx9KJzF6w5eMuxG";
const LAST: &str = "GcpAUFdRDDrsSrtuAR3iAvReQv9yD9fswMzHrBD8aUNp";
const ACCOUNTS: &str = "9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B";
const RAW_START: u64 = 182_944_945_730;
const RAW_OVERLAP_END: u64 = 183_047_151_723;
const CHECKPOINTS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/epoch-hashes.txt"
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

fn source_policy(profile:&Value,src:&Value)->Result<()> {
 ensure!(profile["schema"]=="foundation-epoch264-114156709-retained-disk-runtime-profile-v1"
  && profile["epoch"]==264 && profile["unit"]==EPOCH264_114156709_RETAINED_DISK.unit
  && profile["run_root"]==EPOCH264_114156709_RETAINED_DISK.root
  && profile["first_slot"]==FIRST && profile["last_slot"]==END
  && profile["expected_positions"]==28173 && profile["expected_poh_blocks"]==26800
  && profile["expected_terminal_blockhash"]==LAST && profile["expected_terminal_accounts_hash"]==ACCOUNTS
  && profile["publication_authorized"]==false && profile["normalized_history_accepted"]==false,"foreign complete successor profile");
 ensure!(src["schema"]=="foundation-264-114156709-retained-v3-source-candidate-v1"
  && src["source_inputs"]==json!({"path":"/var/lib/jetstreamer/horizon264-114156709-retained-v3-source-build-dec13-v2/output/static-source.json","sha256":"84b00689217f9a0c72c30a0c1131db5b56c2a47102185c4b06ff0ee57016af9c"})
  && src["epoch"]==264 && src["bootstrap_slot"]==FIRST-1 && src["first_slot"]==FIRST && src["last_slot"]==END
  && src["full"]==json!({"positions":28173,"blocks":26800,"skips":1373,"indexed_bytes":30951839983u64})
  && src["overlap"]==json!({"positions":20740,"blocks":19700,"skips":1040,"indexed_bytes":22880728035u64})
  && src["new"]==json!({"positions":7433,"blocks":7100,"skips":333,"indexed_bytes":8071111948u64})
  && src["new_first_slot"]==OVERLAP_END+1 && src["strict_all_record_fields_required"]==true && src["raw_write_translation"]==false
  && src["fresh_gcs_metadata"]==true && src["terminal_generation"]==1641253010123779u64 && src["terminal_size"]==15671678522u64
  && src["target_blockhash"]==LAST && src["terminal_accounts_hash"]==ACCOUNTS
  && src["successor_full_poh_verified"]==false && src["successor_strict_overlap_verified"]==false
  && src["replay_admitted"]==false && src["publication_authorized"]==false,"foreign source range or canonical input");
 for key in ["predecessor_full_poh_verified","predecessor_strict_overlap_verified","predecessor_pid1_and_physical_closure_verified"] {ensure!(src[key]==true,"unclosed predecessor");}
 ensure!(profile["expected_cold_bootstrap"]==src["cold"] && profile["older_intermediate"]==src["older_intermediate"]
  && profile["previous_intermediate"]==src["intermediate"] && profile["required_warm_seam"]==src["seam"]
  && profile["strict_overlap_required"]==json!({"positions":20740,"blocks":19700,"skips":1040,"indexed_bytes":22880728035u64,"raw_write_start":RAW_START,"raw_write_end_exclusive":RAW_OVERLAP_END})
  && profile["predecessor_poh_drain"]==src["closed_predecessor"]["drain"]
  && profile["bootstrap_bank_witness"]["sha256"]=="11ce6c2e0520f323b019766c2ea0ae2f65e27cb681ec02a3a49fe40271b11253","native checkpoint or strict overlap changed");
 let keys=["slot","bank_hash","accounts_hash","last_blockhash","capitalization","transaction_count","tick_height","slot_complete","next_write_version","write_count"].into_iter().collect::<std::collections::BTreeSet<_>>();
 for key in ["cold","older_intermediate","intermediate","seam"] {
  let cp=&src[key];ensure!(cp.as_object().context("checkpoint")?.keys().map(String::as_str).collect::<std::collections::BTreeSet<_>>()==keys && cp["slot_complete"]==true,"ten-field checkpoint required");
  ensure!(profile["checkpoint_obligations"][cp["slot"].as_u64().context("checkpoint slot")?.to_string()]==*cp,"all retained checkpoints required");
 }
 ensure!(profile["checkpoint_obligations"].as_object().context("checkpoint obligations")?.len()==4,"exact checkpoint obligations");Ok(())
}

pub(crate) fn source()->Result<Value> {
 let profile=profile_ref().read()?;let sref=Reference::new(SOURCE,SOURCE_SHA);let src=sref.read()?;
 ensure!(profile["source"]==json!(sref),"bound source");source_policy(&profile,&src)?;
 let packet=evidence(&src["source_inputs"],true)?;
 ensure!(packet["original_entry_source_verified"]==true && packet["fresh_endpoint_metadata_verified"]==true
  && packet["publication_authorized"]==false && packet["successor_replay_admitted"]==false,"qualified original index packet");
 let names:Reference=serde_json::from_value(profile["checkpoint_names"].clone())?;
 ensure!(bound_bytes(&names.path,&names.sha256,4096,true)?==CHECKPOINTS.as_bytes(),"all five exact checkpoint names");
 let bank=evidence(&profile["bootstrap_bank_witness"],true)?;let (_,prior,_,_,_)=prior_closure()?;
 ensure!(bank["result"]["checkpoint"]==src["cold"] && src["cold"]==prior["private_output"]["bootstrap_checkpoint"]
  && src["seam"]==prior["private_output"]["terminal_checkpoint"] && src["seam"]["next_write_version"]==RAW_OVERLAP_END
  && src["seam"]["write_count"]==1587 && src["verified_archive"]==prior["private_output"]["archive"]
  && src["verified_manifest"]==prior["private_output"]["manifest"],"closed native checkpoint and retained output");
 Ok(json!({"profile":profile_ref(),"source":sref,"positions":28173,"blocks":26800,"skipped_slots":1373,"overlap_positions":20740,"new_positions":7433,"checkpoint_names":names,"publication_authorized":false}))
}

fn terminal_policy(t: &Value, scope: &Hourly, count: u64) -> Result<()> {
    ensure!(
        t["schema"] == scope.terminal_schema
            && t["epoch"] == 264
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
    let scope = &EPOCH264_114156709_RETAINED_DISK;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t, scope, 28173)?;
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
    let scope = &EPOCH264_114149276_STARTUP3_RETAINED_DISK;
    let t = Reference::new(Path::new(scope.state).join("terminal.json"), PRIOR_TERMINAL);
    let p = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_POH);
    let d = Reference::new(
        Path::new(OLD_VERIFY).join("verified-drain.json"),
        PRIOR_DRAIN,
    );
    let terminal = t.read()?;
    let poh = p.read()?;
    let full=evidence(&poh["full_poh"],true)?;
    let strict=evidence(&poh["strict_overlap"],true)?;
    ensure!(full["archive"] == poh["archive"] && full["manifest"] == poh["manifest"]
        && full["producer_invocation"] == poh["producer_invocation"]
        && full["verifier_invocation"] == poh["verifier_invocation"]
        && strict["strict_overlap_accepted"] == true && strict["successor_full_poh"] == poh["full_poh"]
        && strict["successor"] == json!(t),"prior independent overlap proof");
    poh_policy(&t,&terminal,&full,20740,19700,1040)?;
    let drain = d.read()?;
    terminal_policy(&terminal, scope, 20740)?;
    poh_policy(&t, &terminal, &poh, 20740, 19700, 1040)?;
    ensure!(
        poh["schema"] == "foundation-epoch264-114149276-independent-private-full-and-overlap-v1"
            && poh["full_poh"]["sha256"] == "ac0cd34906c1431ca0c4634e4106b79a658f8f5a5fe8032af84c358a5d8b2731"
            && poh["strict_overlap"]["sha256"] == "9a1df719584d351217d66abe6e4f7fd2352cff399a5144d12f39cc8d3ddcc77b"
            && poh["strict_overlap_verified"] == true && poh["overlap_positions"] == 13316
            && terminal["invocation_id"] == "b89da0d1590444719e8a5f9fd574f6a4"
            && poh["verifier_invocation"] == "1f0b9c2e96ae4369badddcd31ab389c1"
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
        full["schema"] == "foundation-epoch264-114156709-independent-private-poh-v1",
        "foreign current PoH schema"
    );
    poh_policy(&next_ref, &next, &full, 28173, 26800, 1373)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let prior = &EPOCH264_114149276_STARTUP3_RETAINED_DISK;
    let successor = &EPOCH264_114156709_RETAINED_DISK;
    // Same capture implementation as prior qualified overlap: hash exact archives, then
    // compare every normalized slot/account/transaction/entry in the selected prefix.
    // Raw boundaries must also match; no boundary history or reordered-leaf exception.
    let src = Reference::new(SOURCE, SOURCE_SHA).read()?;
    let old_input = open_hourly_overlap(prior, &old["private_output"])?;
    let new_input = open_hourly_overlap(successor, &next["private_output"])?;
    ensure!(
        json!(old_input.manifest.bootstrap) == src["cold"]
            && json!(new_input.manifest.bootstrap) == src["cold"]
            && json!(old_input.manifest.terminal) == src["seam"],
        "foreign checkpoint"
    );
    let seam: SegmentCheckpointSummary =
        serde_json::from_value(src["seam"].clone())?;
    let message = checkpoint_message(&seam);
    ensure!(
        successor.intermediate.len()==3 && prior.intermediate.len()==2
            && successor.intermediate[..2]==prior.intermediate[..]
            && successor.intermediate[0].1==checkpoint_message(&serde_json::from_value::<SegmentCheckpointSummary>(src["older_intermediate"].clone())?)
            && successor.intermediate[1].1==checkpoint_message(&serde_json::from_value::<SegmentCheckpointSummary>(src["intermediate"].clone())?)
            && successor.intermediate[2].0==OVERLAP_END && successor.intermediate[2].1==message,
        "all ten seam checkpoint fields must be native gates"
    );
    for (scope, row, input) in [(prior, &old, &old_input), (successor, &next, &new_input)] {
        ensure!(
            row["schema"] == scope.terminal_schema
                && row["epoch"] == 264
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
        normalized::compare("epoch264 retained 114149276 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipts changed during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch264-114156709-strict-retained-overlap-v1","epoch":264,
  "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
  "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
  "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
  "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":20740,"blocks":19700,"skipped_slots":1040,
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
        ("slots (blk+skipped)", 28173),
        ("slot frames visited", 28173),
        ("blocks", 26800),
        ("skipped slots", 1373),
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
        .strip_prefix("full PoH verify: epoch=264 slot_start=114128537 slot_count=28173 buckets=")
        .and_then(|s| s.strip_suffix(" threads=2"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 26,800 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 26,800 blocks")?;
    once(
        "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
    )?;
    ensure!(
        lines
            .iter()
            .filter(|s| s.trim_start()
                == format!("chain anchor:        slot=114128536 blockhash={ANCHOR}"))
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
                "slot=114128537 parent_slot=114128536 parent_blockhash={ANCHOR} blockhash=DriNgxdVTBhx29iKuCrwDfvjqdkArcqNj1medXCw1c9D"
            ),
        ),
        (
            "last block:",
            format!(
                "slot=114156709 parent_slot=114156708 parent_blockhash=CvybSZSDbPzNJUZMzpCZa2XrhtmYjg7yZjgzmiEsDju7 blockhash={LAST}"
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
        json!({"positions":28173,"blocks":26800,"skipped_slots":1373,"transcript_verified":true,"publication_authorized":false}),
    )
}
fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch264-114156709-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 20740
            && c["positions"] == 28173
            && c["blocks"] == 26800
            && c["skipped_slots"] == 1373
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
        overlap["schema"] == "foundation-epoch264-114156709-strict-retained-overlap-v1"
            && overlap["epoch"] == 264
            && overlap["successor"] == c["terminal"]
            && overlap["successor_full_poh"] == c["full_poh"]
            && overlap["successor_invocation"] == c["producer_invocation"]
            && overlap["successor_archive"] == c["archive"]
            && overlap["predecessor"]["sha256"] == PRIOR_TERMINAL
            && overlap["predecessor_full_poh"]["sha256"] == PRIOR_POH
            && overlap["predecessor_verified_drain"]["sha256"] == PRIOR_DRAIN
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == OVERLAP_END
            && overlap["positions"] == 20740
            && overlap["blocks"] == 19700
            && overlap["skipped_slots"] == 1040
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
    poh_policy(&terminal_ref, &t, &full, 28173, 26800, 1373)?;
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
 "positions":28173,"overlap_positions":20740,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}

#[cfg(test)]
mod tests {
    #[test]
    fn retry_264_rejects_failed_and_foreign_generation_terminal() {
        use super::*;
        let scope=&EPOCH264_114156709_RETAINED_DISK;
        let failed=json!({"schema":scope.terminal_schema,"epoch":264,"unit":EPOCH264_114156709_RETAINED_DISK.unit,"invocation_id":"51bc42829c2a405aaee31939f6417dc9","state":"failed-needs-repair","private_output":null});
        assert!(terminal_policy(&failed,scope,28173).is_err());
        let mut forged=failed;forged["state"]=json!("checkpoint-verified");
        assert!(terminal_policy(&forged,scope,28173).is_err());
    }

    use super::*;

    #[test]
    #[ignore = "requires sealed epoch 264 profile, actual source pages and completed predecessor"]
    fn retained_264_validates_the_complete_source_and_previous_full_poh() {
        let actual = source().unwrap();
        assert_eq!(actual["positions"], 28173);
        assert_eq!(actual["overlap_positions"], 20740);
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
                poh_policy(&prior, &terminal, &changed, 20740, 19700, 1040).is_err(),
                "{field}"
            );
        }
    }

    #[test]
    fn retained_264_transcript_rejects_foreign_coverage_anchor_and_terminal() {
        let transcript = format!(
            "full PoH verify: epoch=264 slot_start=114128537 slot_count=28173 buckets=1 threads=2\n  slots (blk+skipped): 28,173\n  slot frames visited: 28,173\n  blocks: 26,800\n  skipped slots: 1373\n  PoH recompute: 26,800 OK, 0 mismatched\n  blockhash chain intact across all 26,800 blocks\n  first block: slot=114128537 parent_slot=114128536 parent_blockhash={ANCHOR} blockhash=DriNgxdVTBhx29iKuCrwDfvjqdkArcqNj1medXCw1c9D\n  last block: slot=114156709 parent_slot=114156708 parent_blockhash=CvybSZSDbPzNJUZMzpCZa2XrhtmYjg7yZjgzmiEsDju7 blockhash={LAST}\n  chain anchor:        slot=114128536 blockhash={ANCHOR}\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nCANONICAL TERMINAL OK: expected slot={END} blockhash={LAST}, actual=Some(ChainPoint {{ slot: {END}, blockhash: {LAST} }})\n"
        );
        transcript_policy(&transcript).unwrap();
        for (original, replacement) in [
            ("actual=Some", "actual=None"),
            ("slots (blk+skipped): 28,173", "slots (blk+skipped): 20,740"),
            ("skipped slots: 1373", "skipped slots: 841"),
            ("parent_slot=114156708", "parent_slot=114156707"),
            ("0 mismatched", "1 mismatched"),
            ("threads=2", "threads=3"),
            (ANCHOR, LAST),
        ] {
            assert!(transcript_policy(&transcript.replace(original, replacement)).is_err());
        }
    }
}
