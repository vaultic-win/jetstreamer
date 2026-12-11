//! Full retained epoch 231 PoH and strict overlap; no cursor/history exceptions.
use super::hourly231::{self, RETAINED_99934488, RETAINED_99941839};
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1";
const PROFILE: &str = "8e5483b90cd1ae12e90c15ef53057bfd617bc094cc5a9f6aac23dd5f8cfd3cab";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json";
const SOURCE_SHA: &str = "8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25";
const PRIOR_TERMINAL: &str = "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269";
const PRIOR_POH: &str = "cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b";
const PRIOR_DRAIN: &str = "8042c52888655e878aa79be942c68a843bec6bbd17ac7541cc85557d9433307c";
const PRIOR_OVERLAP: &str = "12b5f4152f4439dd055c5fc1cf7d0eb76fffba47853b5fd1b31353dfd367458a";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1/verification-run-v1";
const FIRST: u64 = 99_919_375;
const END: u64 = 99_941_839;
const OVERLAP_END: u64 = 99_934_488;
const ANCHOR: &str = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV";
const LAST: &str = "HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf";
const ACCOUNTS: &str = "6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi";
const CHECKPOINTS: &str = concat!(
    "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst\n",
    "snapshot-99926737-BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU.tar.zst\n",
    "snapshot-99934488-GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT.tar.zst\n",
    "snapshot-99941839-6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi.tar.zst\n"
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
fn valid_iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| hex(s, 32))
}
fn source_policy(p: &Value, s: &Value) -> Result<()> {
    ensure!(
        p["schema"] == "foundation-epoch231-adjacent-runtime-profile-v1"
            && p["epoch"] == 231
            && p["first_slot"] == FIRST
            && p["last_slot"] == END
            && p["positions"] == 22465
            && p["blocks"] == 20700
            && p["skips"] == 1765
            && p["strict_overlap_required_positions"] == 15114
            && p["checkpoint_slots"] == json!([99919374, 99926737, 99934488, 99941839])
            && p["expected_terminal_blockhash"] == LAST
            && p["expected_terminal_accounts_hash"] == ACCOUNTS
            && p["node"]["path"] == RETAINED_99941839.node
            && p["node"]["sha256"]
                == "e184dd609af9b989fa214a5b0bd3bfb76da819fc91aaf4f5c13df213637102fa"
            && p["worker"]["sha256"] == hourly231::worker_sha(&RETAINED_99941839)
            && p["source"] == json!(Reference::new(SOURCE, SOURCE_SHA))
            && p["namespace_verified"] == true
            && p["publication_authorized"] == false,
        "foreign retained 231 profile"
    );
    let slots = s["finalized_slots"]
        .as_array()
        .context("finalized slots")?
        .iter()
        .map(|v| v.as_u64().context("numeric slot"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        s["schema"] == "foundation-epoch231-99941839-retained-source-candidate-v1"
            && s["epoch"] == 231
            && s["retained_bootstrap_slot"] == FIRST - 1
            && s["first_slot"] == FIRST
            && s["last_slot"] == END
            && s["positions"] == 22465
            && s["total_recorded_blocks"] == 20700
            && s["skipped_slots"] == 1765
            && s["overlap_positions"] == 15114
            && s["strict_overlap_required_positions"] == 15114
            && s["extension_first_slot"] == OVERLAP_END + 1
            && s["extension_positions"] == 7351
            && s["extension_blocks"] == 6800
            && s["extension_skips"] == 551
            && s["expected_end_accounts_hash"] == ACCOUNTS
            && s["download_bytes_required_for_retained_root"] == 0
            && s["blocks"]["bootstrap"]["blockhash"] == RETAINED_99934488.terminal_blockhash
            && s["blocks"]["first_child"]["parentSlot"] == OVERLAP_END
            && s["blocks"]["first_child"]["previousBlockhash"]
                == RETAINED_99934488.terminal_blockhash
            && s["blocks"]["terminal"]["blockhash"] == LAST
            && s["blocks"]["terminal"]["parentSlot"] == END - 1
            && s["blocks"]["terminal"]["previousBlockhash"]
                == "5kGrcggjoKaiK9qZSSQCVEkEvsi2SvTYPGGGfFaKvvJm"
            && slots.len() == 6800
            && slots.first() == Some(&(OVERLAP_END + 1))
            && slots.last() == Some(&END)
            && slots.windows(2).all(|p| p[0] < p[1])
            && s["publication_authorized"] == false,
        "incomplete retained 231 source"
    );
    Ok(())
}
fn finalized_page(proof: &Value, next: u64) -> Result<(u64, Vec<Value>)> {
    let q = &proof["request"];
    let r = &proof["response"];
    let end = q["params"][1].as_u64().context("page end")?;
    ensure!(
        q["method"] == "getBlocks"
            && q["params"][0] == next
            && next <= end
            && end <= END
            && end - next < 1000
            && q["params"][2]["commitment"] == "finalized"
            && q["id"] == r["id"]
            && r.get("error").is_none(),
        "foreign finalized page"
    );
    let rows = r["result"].as_array().context("page rows")?.clone();
    ensure!(
        rows.iter()
            .all(|v| v.as_u64().is_some_and(|s| next <= s && s <= end)),
        "out-of-range finalized slot"
    );
    Ok((end, rows))
}
pub(crate) fn source() -> Result<Value> {
    let p = profile_ref().read()?;
    let s = Reference::new(SOURCE, SOURCE_SHA).read()?;
    source_policy(&p, &s)?;
    let mut next = OVERLAP_END + 1;
    let mut slots = Vec::new();
    for r in s["range_proofs"].as_array().context("finalized proofs")? {
        let proof = evidence(r, false)?;
        let (end, rows) = finalized_page(&proof, next)?;
        slots.extend(rows);
        next = end + 1;
    }
    ensure!(
        next == END + 1 && json!(slots) == s["finalized_slots"],
        "source finalized proof coverage"
    );
    let proofs = s["block_proofs"].as_array().context("edge proofs")?;
    ensure!(proofs.len() == 3, "exact edge proof count");
    for (r, (slot, key)) in proofs.iter().zip([
        (OVERLAP_END, "bootstrap"),
        (OVERLAP_END + 1, "first_child"),
        (END, "terminal"),
    ]) {
        let proof = evidence(r, false)?;
        let q = &proof["request"];
        let r = &proof["response"];
        ensure!(
            q["method"] == "getBlock"
                && q["params"][0] == slot
                && q["params"][1]["commitment"] == "finalized"
                && q["id"] == r["id"]
                && r.get("error").is_none()
                && r["result"] == s["blocks"][key],
            "source edge proof mismatch"
        );
    }
    let table: Reference = serde_json::from_value(p["checkpoint_table"].clone())?;
    ensure!(
        bound_bytes(&table.path, &table.sha256, 4096, true)? == CHECKPOINTS.as_bytes(),
        "all four checkpoint accounts hashes required"
    );
    let (t, prior, full, _, drain) = prior_closure()?;
    ensure!(
        s["predecessor_terminal"] == json!(t)
            && s["predecessor_verification"] == json!(full)
            && s["predecessor_verified_drain"] == json!(drain)
            && s["checkpoint"] == prior["private_output"]["terminal_checkpoint"],
        "foreign predecessor checkpoint including raw cursor"
    );
    let earlier = Reference::new(
        Path::new(hourly231::DIRECT_99926737.state).join("terminal.json"),
        "d3536fedf8d8ba560b5a27ce20b0882f7c109da6b9d1cb4ef3961d2a44280214",
    )
    .read()?;
    ensure!(
        s["prior_checkpoint"] == earlier["private_output"]["terminal_checkpoint"],
        "changed earlier raw checkpoint"
    );
    Ok(
        json!({"profile":profile_ref(),"source":Reference::new(SOURCE,SOURCE_SHA),"positions":22465,"blocks":20700,"skipped_slots":1765,"overlap_positions":15114,"checkpoint_names":table,"publication_authorized":false}),
    )
}
fn recheck_outputs(t: &Value) -> Result<()> {
    for key in ["archive", "manifest"] {
        let r = &t["private_output"][key];
        let path = Path::new(string(r, "path")?);
        let (f, id) = open_source(path)?;
        ensure!(json!(id) == r["identity"], "retained output identity drift");
        unchanged(path, &f, id)?;
    }
    Ok(())
}
fn manifest(t: &Value) -> Result<HistoricalSegmentManifest> {
    let r = &t["private_output"]["manifest"];
    let path = Path::new(string(r, "path")?);
    let (f, id) = open_source(path)?;
    ensure!(json!(id) == r["identity"], "manifest identity drift");
    let bytes = read_small(&f, id)?;
    ensure!(
        digest(&bytes) == string(r, "sha256")?,
        "manifest digest drift"
    );
    unchanged(path, &f, id)?;
    Ok(serde_json::from_slice(&bytes)?)
}
fn terminal_policy(t: &Value) -> Result<()> {
    let s = &RETAINED_99941839;
    ensure!(
        t["schema"] == "foundation-epoch231-hourly-terminal-v1"
            && t["epoch"] == 231
            && t["unit"] == s.unit
            && valid_iid(&t["invocation_id"])
            && valid_iid(&t["boot_id"])
            && t["producer_pid"].as_u64().is_some_and(|p| p > 1)
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["bootstrap_slot"] == FIRST - 1
            && t["first_recorded_slot"] == FIRST
            && t["last_slot"] == END
            && t["recorded_positions"] == 22465
            && t["producer"]["Id"] == s.unit
            && t["producer"]["InvocationID"] == t["invocation_id"]
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["Result"] == "success"
            && t["guard"]["Id"] == s.guard
            && t["timer"]["Id"] == s.timer
            && t["timer"]["ActiveState"] == "inactive"
            && t["publication_authorized"] == false,
        "unclosed or foreign retained 231 terminal"
    );
    let p = &t["private_output"];
    ensure!(
        p["archive"]["path"] == format!("{}/output/epoch-231-slots-{FIRST}-{END}.jet", s.root)
            && p["manifest"]["path"]
                == format!(
                    "{}/output/epoch-231-slots-{FIRST}-{END}.jet.segment.json",
                    s.root
                )
            && p["terminal_checkpoint"]["slot"] == END
            && p["terminal_checkpoint"]["slot_complete"] == true
            && p["terminal_checkpoint"]["last_blockhash"] == LAST
            && p["terminal_checkpoint"]["accounts_hash"] == ACCOUNTS,
        "foreign retained 231 output"
    );
    Ok(())
}
pub(crate) fn terminal(sha: &str) -> Result<Value> {
    source()?;
    let s = &RETAINED_99941839;
    let t = Reference::new(Path::new(STATE).join("terminal.json"), sha).read()?;
    terminal_policy(&t)?;
    let launch_ref: Reference = serde_json::from_value(t["launch"].clone())?;
    let (lref, launch, pid) = hourly231::launch(s, &launch_ref.sha256)?;
    ensure!(
        launch_ref == lref
            && launch["profile"] == json!(profile_ref())
            && launch["invocation_id"] == t["invocation_id"]
            && t["producer_pid"] == pid,
        "foreign producer registration"
    );
    let exit_ref: Reference = serde_json::from_value(t["pid1_exit"].clone())?;
    ensure!(
        exit_ref.path == Path::new(STATE).join("exit/pid1-exit.json"),
        "foreign PID1 path"
    );
    let status = exit::read_hourly231(
        s,
        &exit_ref,
        &lref,
        string(&t, "invocation_id")?,
        pid,
        string(&t, "boot_id")?,
    )?;
    ensure!(
        json!(status) == t["producer"],
        "foreign captured PID1 status"
    );
    clean_exit(
        &status,
        Some(&status),
        s.unit,
        string(&t, "invocation_id")?,
        pid,
        true,
    )?;
    let m = manifest(&t)?;
    let (_, prior, _, _, _) = prior_closure()?;
    let old = manifest(&prior)?;
    ensure!(
        m.epoch == 231
            && m.output_slot_start == FIRST
            && m.output_slot_count == 22465
            && m.bootstrap == old.bootstrap
            && m.bootstrap.slot == FIRST - 1
            && m.bootstrap.last_blockhash == ANCHOR
            && m.terminal.slot == END
            && json!(m.terminal) == t["private_output"]["terminal_checkpoint"]
            && sha256_hex_string(&m.worker_executable_sha256) == hourly231::worker_sha(s)
            && sha256_hex_string(&m.archive_sha256)
                == string(&t["private_output"]["archive"], "sha256")?,
        "retained manifest or raw bootstrap changed"
    );
    let checkpoints = t["private_output"]["intermediate_checkpoints"]
        .as_array()
        .context("two retained intermediate checkpoints")?;
    ensure!(
        checkpoints.len() == 2,
        "exact intermediate checkpoint count"
    );
    for (row, (window, digest)) in checkpoints.iter().zip([
        (
            &hourly231::DIRECT_99926737,
            "d3536fedf8d8ba560b5a27ce20b0882f7c109da6b9d1cb4ef3961d2a44280214",
        ),
        (&RETAINED_99934488, PRIOR_TERMINAL),
    ]) {
        let r = Reference::new(Path::new(window.state).join("terminal.json"), digest);
        let old = r.read()?;
        let cp: SegmentCheckpointSummary =
            serde_json::from_value(old["private_output"]["terminal_checkpoint"].clone())?;
        let e = &row["native_event"];
        let (_, body) = string(e, "MESSAGE")?
            .split_once("] ")
            .context("native message prefix")?;
        ensure!(
            row["predecessor_terminal"] == json!(r)
                && row["checkpoint"] == json!(cp)
                && body == checkpoint_message(&cp)
                && e["_SYSTEMD_UNIT"] == s.unit
                && e["_SYSTEMD_INVOCATION_ID"] == t["invocation_id"]
                && e["_SYSTEMD_CGROUP"] == format!("/system.slice/{}", s.unit)
                && e["_PID"] == pid.to_string()
                && e["_UID"] == "1000"
                && e["_EXE"] == s.node
                && e["_BOOT_ID"] == t["boot_id"]
                && state_timestamp(&status, "ExecMainStartTimestampMonotonic")? < timestamp(e)?
                && timestamp(e)? < state_timestamp(&status, "ExecMainExitTimestampMonotonic")?,
            "intermediate raw checkpoint or native event changed"
        );
    }
    recheck_outputs(&t)?;
    Ok(t)
}
fn poh_policy(
    tref: &Reference,
    t: &Value,
    p: &Value,
    positions: u64,
    blocks: u64,
    skips: u64,
) -> Result<()> {
    ensure!(
        p["terminal"] == json!(tref)
            && p["producer_invocation"] == t["invocation_id"]
            && valid_iid(&p["verifier_invocation"])
            && p["archive"] == t["private_output"]["archive"]
            && p["manifest"] == t["private_output"]["manifest"]
            && p["full_poh_verified"] == true
            && p["positions"] == positions
            && p["blocks"] == blocks
            && p["skipped_slots"] == skips
            && p["publication_authorized"] == false,
        "incomplete or foreign full PoH"
    );
    Ok(())
}
fn prior_closure() -> Result<(Reference, Value, Reference, Value, Reference)> {
    let t = Reference::new(
        Path::new(RETAINED_99934488.state).join("terminal.json"),
        PRIOR_TERMINAL,
    );
    let p = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), PRIOR_POH);
    let d = Reference::new(
        Path::new(OLD_VERIFY).join("verified-drain.json"),
        PRIOR_DRAIN,
    );
    let terminal = t.read()?;
    let poh = p.read()?;
    let drain = d.read()?;
    ensure!(
        hourly231::verified_close(&RETAINED_99934488, &t, PRIOR_DRAIN, 13900)? == p
            && poh["schema"] == "foundation-epoch231-99934488-retained-private-poh-completion-v1"
            && valid_iid(&poh["verifier_invocation"])
            && terminal["guard_drained"] == true
            && terminal["failure"].is_null()
            && valid_iid(&terminal["invocation_id"])
            && drain["completion"] == json!(p)
            && drain["publication_authorized"] == false,
        "foreign prior full PoH closure"
    );
    let overlap = Reference::new(
        Path::new(RETAINED_99934488.state).join("strict-overlap-run-v1/completion.json"),
        PRIOR_OVERLAP,
    )
    .read()?;
    ensure!(
        overlap["successor"] == json!(t)
            && overlap["successor_verification"] == json!(p)
            && overlap["positions"] == 7363
            && overlap["first"] == FIRST
            && overlap["last"] == 99926737
            && overlap["successor_archive"] == terminal["private_output"]["archive"]
            && overlap["publication_authorized"] == false,
        "prior strict overlap mismatch"
    );
    Ok((t, terminal, p, poh, d))
}
pub(crate) fn overlap(terminal_sha: &str, poh_sha: &str) -> Result<Value> {
    require_root()?;
    let next_ref = Reference::new(Path::new(STATE).join("terminal.json"), terminal_sha);
    let next = terminal(terminal_sha)?;
    let full_ref = Reference::new(Path::new(VERIFY).join("poh-completion.json"), poh_sha);
    let full = full_ref.read()?;
    ensure!(
        full["launch"]["path"] == format!("{VERIFY}/launch.json"),
        "foreign verifier launch path"
    );
    let verifier = evidence(&full["launch"], true)?;
    ensure!(
        verifier["owner"]["InvocationID"] == full["verifier_invocation"]
            && verifier["owner"]["Id"]
                == "qa-foundation-231-99941839-retained-private-verification-v1.service"
            && verifier["terminal"] == json!(next_ref)
            && full["schema"] == "foundation-epoch231-99941839-independent-private-poh-v1",
        "foreign current verifier"
    );
    poh_policy(&next_ref, &next, &full, 22465, 20700, 1765)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let (before, _, _, old_boot) = hourly231::capture_overlap(
        &RETAINED_99934488,
        PRIOR_TERMINAL,
        string(&old["launch"], "sha256")?,
        &RETAINED_99934488,
    )?;
    let (after, _, _, new_boot) = hourly231::capture_overlap(
        &RETAINED_99941839,
        terminal_sha,
        string(&next["launch"], "sha256")?,
        &RETAINED_99934488,
    )?;
    strict_boundaries(
        &old_boot,
        &new_boot,
        before.versions.first_raw,
        before.versions.next_raw,
        after.versions.first_raw,
        after.versions.next_raw,
    )?;
    let semantic =
        normalized::compare("epoch231 retained 99934488 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipt drift during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch231-99941839-strict-retained-overlap-v1","epoch":231,
        "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
        "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
        "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
        "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":15114,"blocks":13900,"skipped_slots":1214,
        "raw_write_start":before.versions.first_raw,"raw_write_end_exclusive":before.versions.next_raw,
        "normalized_sha256":sha256_hex_string(&semantic),"strict_overlap_accepted":true,"publication_authorized":false}),
    )
}
fn strict_boundaries(
    old: &SegmentCheckpointSummary,
    new: &SegmentCheckpointSummary,
    old_first: Option<u64>,
    old_next: Option<u64>,
    new_first: Option<u64>,
    new_next: Option<u64>,
) -> Result<()> {
    ensure!(
        old == new
            && old_first.zip(old_next).is_some_and(|(a, b)| a < b)
            && old_first == new_first
            && old_next == new_next,
        "retained overlap bootstrap or raw write-version boundaries changed"
    );
    Ok(())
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
        ("slots (blk+skipped)", 22465),
        ("slot frames visited", 22465),
        ("blocks", 20700),
        ("skipped slots", 1765),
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
        .strip_prefix("full PoH verify: epoch=231 slot_start=99919375 slot_count=22465 buckets=")
        .and_then(|s| s.strip_suffix(" threads=4"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 20,700 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 20,700 blocks")?;
    once(
        "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.",
    )?;
    ensure!(
        lines
            .iter()
            .filter(|s| s.trim_start()
                == format!("chain anchor:        slot=99919374 blockhash={ANCHOR}"))
            .count()
            == 1,
        "wrong chain anchor"
    );
    once(&format!(
        "CANONICAL TERMINAL OK: expected slot=99941839 blockhash={LAST}, actual=Some(ChainPoint {{ slot: 99941839, blockhash: {LAST} }})"
    ))?;
    for (label, expected) in [
        (
            "first block:",
            format!(
                "slot=99919375 parent_slot=99919374 parent_blockhash={ANCHOR} blockhash=DA1qCoBu1X9xbCDM9SzMd1Q5WQVEmUYPXiv2V2vTMbf5"
            ),
        ),
        (
            "last block:",
            format!(
                "slot=99941839 parent_slot=99941838 parent_blockhash=5kGrcggjoKaiK9qZSSQCVEkEvsi2SvTYPGGGfFaKvvJm blockhash={LAST}"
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
        json!({"positions":22465,"blocks":20700,"skipped_slots":1765,"transcript_verified":true,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    fn full_transcript() -> String {
        format!(
            "full PoH verify: epoch=231 slot_start=99919375 slot_count=22465 buckets=12 threads=4\n  slots (blk+skipped): 22,465\n  slot frames visited: 22,465\n  blocks: 20,700\n  skipped slots: 1,765\n  PoH recompute: 20,700 OK, 0 mismatched\n  blockhash chain intact across all 20,700 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=99919374 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=99941839 blockhash={LAST}, actual=Some(ChainPoint {{ slot: 99941839, blockhash: {LAST} }})\nfirst block: slot=99919375 parent_slot=99919374 parent_blockhash={ANCHOR} blockhash=DA1qCoBu1X9xbCDM9SzMd1Q5WQVEmUYPXiv2V2vTMbf5\nlast block: slot=99941839 parent_slot=99941838 parent_blockhash=5kGrcggjoKaiK9qZSSQCVEkEvsi2SvTYPGGGfFaKvvJm blockhash={LAST}\n"
        )
    }
    #[test]
    fn retained231_full_poh_requires_every_count_and_edge() {
        let text = full_transcript();
        transcript_policy(&text).unwrap();
        for (a, b) in [
            ("22,465", "14,221"),
            ("20,700", "12,499"),
            ("1,765", "1,721"),
            ("0 mismatched", "1 mismatched"),
            ("threads=4", "threads=1"),
            ("epoch=231", "epoch=213"),
            ("parent_slot=99941838", "parent_slot=91649761"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(a, b)).is_err(), "{a}");
        }
        assert!(transcript_policy(&(text.clone() + &text)).is_err());
    }
    #[test]
    fn retained231_poh_rejects_foreign_invocation_and_partial_overlap() {
        let tref = Reference::new("/fixture/terminal.json", &"a".repeat(64));
        let t = json!({"invocation_id":"1234567890abcdef1234567890abcdef","private_output":{"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let p = json!({"terminal":tref,"producer_invocation":t["invocation_id"],"verifier_invocation":"abcdef1234567890abcdef1234567890","archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"full_poh_verified":true,"positions":22465,"blocks":20700,"skipped_slots":1765,"publication_authorized":false});
        poh_policy(&tref, &t, &p, 22465, 20700, 1765).unwrap();
        for (key, value) in [
            ("positions", json!(15114)),
            ("blocks", json!(13900)),
            ("skipped_slots", json!(1214)),
            ("producer_invocation", json!("foreign")),
            ("verifier_invocation", Value::Null),
            ("full_poh_verified", json!(false)),
            ("publication_authorized", json!(true)),
            ("archive", json!({"sha256":"foreign"})),
            ("manifest", json!({"sha256":"foreign"})),
        ] {
            let mut bad = p.clone();
            bad[key] = value;
            assert!(
                poh_policy(&tref, &t, &bad, 22465, 20700, 1765).is_err(),
                "{key}"
            );
        }
    }
    #[test]
    fn retained231_final_completion_requires_both_full_poh_and_strict_overlap() {
        let t = json!({"path":format!("{STATE}/terminal.json"),"sha256":"a".repeat(64)});
        let f = json!({"path":format!("{VERIFY}/poh-completion.json"),"sha256":"b".repeat(64)});
        let p = json!({"launch":{"path":"launch","sha256":"launch"},"terminal":t,"producer_invocation":"1234567890abcdef1234567890abcdef","verifier_invocation":"abcdef1234567890abcdef1234567890","reader":{"sha256":"reader"},"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"},"stdout":{"path":"stdout","sha256":"out"},"stderr":{"path":"stderr","sha256":"err"},"positions":22465,"blocks":20700,"skipped_slots":1765,"full_poh_verified":true,"publication_authorized":false});
        let mut c = p.clone();
        c["schema"] = json!("foundation-epoch231-99941839-independent-private-full-and-overlap-v1");
        c["full_poh"] = f.clone();
        c["strict_overlap_verified"] = json!(true);
        c["overlap_positions"] = json!(15114);
        let o = json!({"schema":"foundation-epoch231-99941839-strict-retained-overlap-v1","epoch":231,"successor":t,"successor_full_poh":f,"successor_invocation":p["producer_invocation"],"successor_archive":p["archive"],"predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},"predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,"last_slot":OVERLAP_END,"positions":15114,"blocks":13900,"skipped_slots":1214,"strict_overlap_accepted":true,"normalized_sha256":"f".repeat(64),"raw_write_start":10,"raw_write_end_exclusive":20,"publication_authorized":false});
        completion_policy(&c, &p, &o).unwrap();
        for (key, value) in [
            ("strict_overlap_accepted", json!(false)),
            ("positions", json!(7106)),
            ("last_slot", json!(END)),
            ("normalized_sha256", Value::Null),
            ("raw_write_end_exclusive", json!(9)),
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
    fn retained231_exact_bootstrap_and_raw_overlap_boundaries_are_required() {
        let cp:SegmentCheckpointSummary=serde_json::from_value(json!({"slot":99919374,"bank_hash":"bank","accounts_hash":"accounts","last_blockhash":ANCHOR,"capitalization":100,"transaction_count":200,"tick_height":300,"slot_complete":true,"write_count":0,"next_write_version":400})).unwrap();
        strict_boundaries(&cp, &cp, Some(400), Some(500), Some(400), Some(500)).unwrap();
        for (key, value) in [
            ("slot", json!(99919375)),
            ("bank_hash", json!("other")),
            ("accounts_hash", json!("other")),
            ("last_blockhash", json!(LAST)),
            ("capitalization", json!(101)),
            ("transaction_count", json!(201)),
            ("tick_height", json!(301)),
            ("slot_complete", json!(false)),
            ("write_count", json!(1)),
            ("next_write_version", json!(401)),
        ] {
            let mut changed = json!(cp);
            changed[key] = value;
            let changed: SegmentCheckpointSummary = serde_json::from_value(changed).unwrap();
            assert!(
                strict_boundaries(&cp, &changed, Some(400), Some(500), Some(400), Some(500))
                    .is_err(),
                "{key}"
            );
        }
        for (start, end) in [
            (None, Some(500)),
            (Some(401), Some(500)),
            (Some(400), Some(501)),
            (None, None),
        ] {
            assert!(strict_boundaries(&cp, &cp, Some(400), Some(500), start, end).is_err());
        }
    }
    #[test]
    fn retained231_terminal_rejects_partial_extent_and_foreign_owner() {
        let s = &RETAINED_99941839;
        let t = json!({"schema":"foundation-epoch231-hourly-terminal-v1","epoch":231,"unit":s.unit,"invocation_id":"a".repeat(32),"boot_id":"b".repeat(32),"producer_pid":42,"state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"bootstrap_slot":FIRST-1,"first_recorded_slot":FIRST,"last_slot":END,"recorded_positions":22465,"publication_authorized":false,"producer":{"Id":s.unit,"InvocationID":"a".repeat(32),"ExecMainStatus":"0","Result":"success"},"guard":{"Id":s.guard},"timer":{"Id":s.timer,"ActiveState":"inactive"},"private_output":{"archive":{"path":format!("{}/output/epoch-231-slots-{FIRST}-{END}.jet",s.root)},"manifest":{"path":format!("{}/output/epoch-231-slots-{FIRST}-{END}.jet.segment.json",s.root)},"terminal_checkpoint":{"slot":END,"slot_complete":true,"last_blockhash":LAST,"accounts_hash":ACCOUNTS}}});
        terminal_policy(&t).unwrap();
        for (key, v) in [
            ("recorded_positions", json!(15114)),
            ("last_slot", json!(OVERLAP_END)),
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", Value::Null),
            ("producer_pid", json!(1)),
            ("failure", json!("failure")),
            ("state", json!("partial")),
        ] {
            let mut bad = t.clone();
            bad[key] = v;
            assert!(terminal_policy(&bad).is_err(), "{key}");
        }
        let mut bad = t.clone();
        bad["producer"]["InvocationID"] = json!("c".repeat(32));
        assert!(terminal_policy(&bad).is_err());
        bad = t.clone();
        bad["private_output"]["terminal_checkpoint"]["accounts_hash"] = json!("foreign");
        assert!(terminal_policy(&bad).is_err());
    }
    #[test]
    fn retained231_finalized_pages_require_contiguous_finalized_bounds() {
        let next = OVERLAP_END + 1;
        let valid = json!({"request":{"id":"p","method":"getBlocks","params":[next,next+299,{"commitment":"finalized"}]},"response":{"id":"p","result":[next,next+299]}});
        assert_eq!(finalized_page(&valid, next).unwrap().0, next + 299);
        for (start, end) in [
            (next + 1, next + 299),
            (next - 1, next + 299),
            (next, next - 1),
            (next, next + 1000),
            (next, END + 1),
        ] {
            let mut bad = valid.clone();
            bad["request"]["params"][0] = json!(start);
            bad["request"]["params"][1] = json!(end);
            assert!(finalized_page(&bad, next).is_err());
        }
        let mut bad = valid.clone();
        bad["request"]["params"][2]["commitment"] = json!("confirmed");
        assert!(finalized_page(&bad, next).is_err());
        bad = valid.clone();
        bad["response"]["id"] = json!("other");
        assert!(finalized_page(&bad, next).is_err());
        bad = valid.clone();
        bad["response"]["result"] = json!([next - 1]);
        assert!(finalized_page(&bad, next).is_err());
    }
    #[test]
    #[ignore = "requires sealed actual profile and prior closure, metadata only"]
    fn retained231_actual_source_and_prior_closure_revalidate() {
        source().unwrap();
        let p = profile_ref().read().unwrap();
        let s = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        source_policy(&p, &s).unwrap();
        for (key, v) in [
            ("positions", json!(15114)),
            ("total_recorded_blocks", json!(20699)),
            ("skipped_slots", json!(1764)),
            ("strict_overlap_required_positions", json!(15113)),
            ("extension_positions", json!(7350)),
        ] {
            let mut bad = s.clone();
            bad[key] = v;
            assert!(source_policy(&p, &bad).is_err(), "{key}");
        }
        for (key, v) in [
            ("last_slot", json!(OVERLAP_END)),
            ("positions", json!(15114)),
            ("checkpoint_slots", json!([99919374, 99934488, 99941839])),
            ("worker", json!({"sha256":"foreign"})),
        ] {
            let mut bad = p.clone();
            bad[key] = v;
            assert!(source_policy(&bad, &s).is_err(), "{key}");
        }
    }
}

fn completion_policy(c: &Value, poh: &Value, overlap: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch231-99941839-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 15114
            && c["positions"] == 22465
            && c["blocks"] == 20700
            && c["skipped_slots"] == 1765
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
        overlap["schema"] == "foundation-epoch231-99941839-strict-retained-overlap-v1"
            && overlap["epoch"] == 231
            && overlap["successor"] == c["terminal"]
            && overlap["successor_full_poh"] == c["full_poh"]
            && overlap["successor_invocation"] == c["producer_invocation"]
            && overlap["successor_archive"] == c["archive"]
            && overlap["predecessor"]["sha256"] == PRIOR_TERMINAL
            && overlap["predecessor_full_poh"]["sha256"] == PRIOR_POH
            && overlap["predecessor_verified_drain"]["sha256"] == PRIOR_DRAIN
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == OVERLAP_END
            && overlap["positions"] == 15114
            && overlap["blocks"] == 13900
            && overlap["skipped_slots"] == 1214
            && overlap["strict_overlap_accepted"] == true
            && overlap["normalized_sha256"]
                .as_str()
                .is_some_and(|v| hex(v, 64))
            && overlap["raw_write_start"]
                .as_u64()
                .zip(overlap["raw_write_end_exclusive"].as_u64())
                .is_some_and(|(start, end)| start < end)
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
    ensure!(
        full["schema"] == "foundation-epoch231-99941839-independent-private-poh-v1"
            && full["launch"]["path"] == format!("{VERIFY}/launch.json"),
        "foreign full PoH launch"
    );
    let verifier = evidence(&full["launch"], true)?;
    ensure!(
        verifier["owner"]["InvocationID"] == c["verifier_invocation"]
            && verifier["owner"]["Id"]
                == "qa-foundation-231-99941839-retained-private-verification-v1.service"
            && verifier["terminal"] == c["terminal"],
        "foreign verifier completion owner"
    );
    ensure!(
        c["stdout"]["path"] == format!("{VERIFY}/{}.stdout", string(&c, "verifier_invocation")?)
            && c["stderr"]["path"]
                == format!("{VERIFY}/{}.stderr", string(&c, "verifier_invocation")?),
        "foreign verifier transcripts"
    );
    ensure!(
        c["terminal"]["path"] == format!("{STATE}/terminal.json"),
        "foreign terminal location"
    );
    let t = terminal(string(&c["terminal"], "sha256")?)?;
    let terminal_ref: Reference = serde_json::from_value(c["terminal"].clone())?;
    poh_policy(&terminal_ref, &t, &full, 22465, 20700, 1765)?;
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
 "positions":22465,"overlap_positions":15114,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}
