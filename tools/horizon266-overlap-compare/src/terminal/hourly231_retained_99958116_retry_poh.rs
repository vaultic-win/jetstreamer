//! Full retained epoch 231 PoH and strict overlap; no cursor/history exceptions.
use super::hourly231::{self, RETAINED_99934488, RETAINED_99941839, RETAINED_99950049, RETAINED_99958116_RETRY};
use super::*;

const STATE: &str = "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec13-v2";
const VERIFY: &str = "/var/lib/jetstreamer/horizon231-99958116-retained-private-verification-dec13-v2";
const PROFILE: &str = "5310d21b66eec20380c791e77283716160de967428300f872a19784a62b54e02";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json";
const SOURCE_SHA: &str = "42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7";
const PRIOR_TERMINAL: &str = "cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9";
const PRIOR_POH: &str = "3269e8b25801efc418ca2567a32e4402253773d9b68aa72ca5f1bd09949f017d";
const PRIOR_DRAIN: &str = "242aa535fa39bc517e94e91d3cdc0e5af18026a9786ac57c40e35dbad21cae6d";
const FIRST: u64 = 99_919_375;
const END: u64 = 99_958_116;
const OVERLAP_END: u64 = 99_950_049;
const ANCHOR: &str = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV";
const LAST: &str = "HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU";
const ACCOUNTS: &str = "EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY";
const CHECKPOINTS: &str = "snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst
snapshot-99926737-BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU.tar.zst
snapshot-99934488-GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT.tar.zst
snapshot-99941839-6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi.tar.zst
snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst
snapshot-99958116-EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY.tar.zst
";
const FINALIZED: &str = "/home/ubuntu/.jetstreamer-private/231-successor-v999-evidence-dec12/finalized/finalized.json";
const FINALIZED_SEALED: &str =
    "/var/lib/jetstreamer/horizon231-99958116-finalized-evidence-dec13-v1/finalized.json";
const FINALIZED_SHA: &str =
    "51c5c37fc6316bcf175b96c6552c062c741f0dd3117c070bc7841638eb25dd02";

// The RPC capture is an input to the seal. Neither file may replace the other.
// Pin dev, ino, nlink, size, uid, gid, type and mode, mtime_ns and ctime_ns.
type FinalizedStamp = [u64; 9];
const CAPTURE: FinalizedStamp = [
    66305, 71040897, 1, 114908, 1000, 1000, 0o100664, 1797079704217988251, 1797079704217988251,
];
const SEAL: FinalizedStamp = [
    66305, 87864531, 1, 114908, 0, 0, 0o100444, 1797129475729507563, 1797129475729507563,
];

fn finalized_stamp(path: &str) -> Result<FinalizedStamp> {
    use std::os::unix::fs::MetadataExt;
    let m = std::fs::symlink_metadata(path)?;
    Ok([
        m.dev(),
        m.ino(),
        m.nlink(),
        m.size(),
        u64::from(m.uid()),
        u64::from(m.gid()),
        u64::from(m.mode()),
        (m.mtime() * 1_000_000_000 + m.mtime_nsec()).try_into()?,
        (m.ctime() * 1_000_000_000 + m.ctime_nsec()).try_into()?,
    ])
}

fn finalized_pair_policy(
    reference: &Value,
    original: FinalizedStamp,
    sealed: FinalizedStamp,
    bytes: &[u8],
    copy: &[u8],
) -> Result<()> {
    ensure!(
        reference.as_str() == Some(FINALIZED_SHA) && original == CAPTURE && sealed == SEAL && bytes == copy,
        "finalized capture, seal or source binding changed"
    );
    Ok(())
}

fn finalized_pair(s: &Value) -> Result<Value> {
    let reference = &s["metadata_refs"][FINALIZED];
    let original = finalized_stamp(FINALIZED)?;
    let sealed = finalized_stamp(FINALIZED_SEALED)?;
    let bytes = bound_bytes(Path::new(FINALIZED), FINALIZED_SHA, JSON_LIMIT, false)?;
    let copy = bound_bytes(Path::new(FINALIZED_SEALED), FINALIZED_SHA, JSON_LIMIT, true)?;
    finalized_pair_policy(reference, original, sealed, &bytes, &copy)?;
    finalized_pair_policy(
        reference,
        finalized_stamp(FINALIZED)?,
        finalized_stamp(FINALIZED_SEALED)?,
        &bytes,
        &copy,
    )?;
    Ok(serde_json::from_slice(&copy)?)
}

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
fn predecessor_refs() -> Value { json!({"predecessor_terminal": {"path": "/var/lib/jetstreamer/horizon231-99950049-retained-runtime-dec12-v1/terminal.json", "sha256": "cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9"}, "predecessor_verification": {"path": "/var/lib/jetstreamer/horizon231-99950049-strict-recovery-dec12-v1/root-accepted-composite.json", "sha256": "1d040182389e40b8939487b4b8bf5b38e578245271a7504cd77cc84491eea503"}, "full_poh": {"path": "/var/lib/jetstreamer/horizon231-99950049-retained-private-verification-v1/poh-completion.json", "sha256": "3269e8b25801efc418ca2567a32e4402253773d9b68aa72ca5f1bd09949f017d"}, "predecessor_drain": {"path": "/var/lib/jetstreamer/horizon231-99950049-strict-recovery-dec12-v1/verified-drain.json", "sha256": "242aa535fa39bc517e94e91d3cdc0e5af18026a9786ac57c40e35dbad21cae6d"}, "predecessor_overlap": {"path": "/var/lib/jetstreamer/horizon231-99950049-strict-recovery-dec12-v1/strict-overlap.json", "sha256": "6087e9e63f905af6c7b074e312ef7ee7623d426f544513bd7a7ab450a2973917"}, "recovery_completion": {"path": "/var/lib/jetstreamer/horizon231-99950049-strict-recovery-dec12-v1/completion.json", "sha256": "60c486ce5a96c2cd0894c9b383eb207d6614a5350087893d62afe74e6f0bcca0"}}) }
fn source_fields(s: &Value, c: &Value, t: &Value) -> Result<()> {
    ensure!(s["schema"]=="foundation-231-99958116-retained-source-candidate-v1" && s["epoch"]==231
        && s["bootstrap_slot"]==99919374 && s["first_slot"]==99919375 && s["last_slot"]==99958116
        && s["positions"]==38742 && s["blocks"]==35600 && s["skips"]==3142, "source interval");
    ensure!(s["new_segment"]==json!({"first":99950050,"last":99958116,"positions":8067,"blocks":7600,"skips":467}),"new segment");
    let o=&s["strict_overlap"];
    ensure!(o["positions"]==30675 && o["blocks"]==28000 && o["skips"]==2675
        && o["all_record_fields_required"]==true && o["all_ten_checkpoint_fields_required"]==true
        && o["cursor_normalization_authorized"]==false && o["raw_write_start"]==118278697028_u64
        && o["raw_write_end_exclusive"]==118376056735_u64,"strict prior interval");
    let output=&t["private_output"];
    let seams=o["intermediate_checkpoints"].as_array().context("source seams")?;
    ensure!(seams.len()==3 && output["intermediate_checkpoints"].as_array().is_some_and(|v|v.len()==3),"prior seams");
    for (expected, observed, slot) in [
        (&seams[0],&output["intermediate_checkpoints"][0]["checkpoint"],99926737),
        (&seams[1],&output["intermediate_checkpoints"][1]["checkpoint"],99934488),
        (&seams[2],&output["intermediate_checkpoints"][2]["checkpoint"],99941839),
        (&o["checkpoint"],&output["terminal_checkpoint"],99950049)] {
        ensure!(expected["slot"]==slot && expected["slot_complete"]==true && expected.as_object().is_some_and(|v|v.len()==10)
            && expected==observed,"checkpoint including raw cursor at {slot}");
    }
    let target=&s["target_snapshot"]["row"]["metadata"];
    ensure!(target["name"]=="99791404/hourly/snapshot-99958116-EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY.tar.zst"
        && target["generation"]=="1633715442173132" && target["size"]=="10297474046","target object");
    ensure!(s["replay_admitted"]==false && s["publication_authorized"]==false && c["original_unit_succeeded"]==false
        && c["full_poh_verified"]==true && c["strict_overlap_verified"]==true && c["positions"]==30675
        && c["overlap_positions"]==22465 && s["predecessor_composite"]==predecessor_refs()["predecessor_verification"],"source/closure authority");
    Ok(())
}

fn source_policy(p: &Value, s: &Value) -> Result<()> {
    let contract:Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_dec13/profile-contract.json"))?;
    ensure!(*p==contract && p["source"]==json!(Reference::new(SOURCE,SOURCE_SHA)),"exact retained231 candidate profile changed");
    let (t,terminal,_,_,_)=prior_closure()?;
    ensure!(json!(t)==predecessor_refs()["predecessor_terminal"],"foreign terminal");
    let c=evidence(&predecessor_refs()["predecessor_verification"],true)?;
    source_fields(s,&c,&terminal)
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
fn rpc_proof(s: &Value, row: &Value) -> Result<Value> {
    if let Some(r) = row.get("existing_proof") {
        return evidence(r, false);
    }
    let mut proof=json!({});
    for key in ["request","response"] {
        let r=&row[key];
        let path=string(r,"path")?;
        ensure!(s["metadata_refs"][path]==r["sha256"],"unbound finalized RPC {key}");
        proof[key]=evidence(r, false)?;
    }
    Ok(proof)
}
pub(crate) fn source() -> Result<Value> {
    let p = profile_ref().read()?;
    let s = Reference::new(SOURCE,SOURCE_SHA).read()?;
    source_policy(&p,&s)?;
    let finalized=finalized_pair(&s)?;
    let mut next=OVERLAP_END+1;
    let mut slots=Vec::new();
    for row in finalized["pages"].as_array().context("finalized pages")? {
        let proof=rpc_proof(&s,row)?;
        let (end, values)=finalized_page(&proof,next)?;
        ensure!(row["first"]==next && row["last"]==end && row["count"]==values.len(),"page boundaries or count");
        slots.extend(values);
        next=end+1;
    }
    let slots:Vec<u64>=serde_json::from_value(json!(slots))?;
    ensure!(next==END+1 && slots.first()==Some(&(OVERLAP_END+1)) && slots.last()==Some(&END)
        && slots.len()==7600 && slots.windows(2).all(|v|v[0]<v[1])
        && json!(slots)==s["finalized_new_slots"] && json!(slots)==finalized["finalized_slots"],"new finalized slot coverage");
    for slot in [OVERLAP_END,OVERLAP_END+1,END-1,END] {
        let row=&finalized["edges"][slot.to_string()];
        let proof=rpc_proof(&s,row)?;
        let q=&proof["request"];let r=&proof["response"];
        ensure!(q["method"]=="getBlock" && q["params"][0]==slot && q["params"][1]["commitment"]=="finalized"
            && q["id"]==r["id"] && r.get("error").is_none() && r["result"]==row["block"],"finalized edge {slot}");
    }
    let edges=&finalized["edges"];
    ensure!(edges["99950049"]["block"]["blockhash"]==RETAINED_99950049.terminal_blockhash
        && edges["99950050"]["block"]["previousBlockhash"]==RETAINED_99950049.terminal_blockhash
        && edges["99950050"]["block"]["parentSlot"]==OVERLAP_END && edges["99958116"]["block"]["blockhash"]==LAST
        && edges["99958116"]["block"]["parentSlot"]==END-1 && edges["99958116"]["block"]["previousBlockhash"]==edges["99958115"]["block"]["blockhash"],"changed finalized edge");
    let table:Reference=serde_json::from_value(s["checkpoint_table"].clone())?;
    ensure!(bound_bytes(&table.path,&table.sha256,4096,false)?==CHECKPOINTS.as_bytes(),"six checkpoint accounts hashes");
    Ok(json!({"profile":profile_ref(),"source":Reference::new(SOURCE,SOURCE_SHA),"positions":38742,"blocks":35600,"skipped_slots":3142,"overlap_positions":30675,"checkpoint_names":table,"publication_authorized":false}))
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
    let s = &RETAINED_99958116_RETRY;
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
            && t["recorded_positions"] == 38742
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
    let s = &RETAINED_99958116_RETRY;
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
            && m.output_slot_count == 38742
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
        .context("four retained intermediate checkpoints")?;
    ensure!(
        checkpoints.len() == 4,
        "exact intermediate checkpoint count"
    );
    for (row, (window, digest)) in checkpoints.iter().zip([
        (
            &hourly231::DIRECT_99926737,
            "d3536fedf8d8ba560b5a27ce20b0882f7c109da6b9d1cb4ef3961d2a44280214",
        ),
        (&RETAINED_99934488, "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269"),
        (&RETAINED_99941839, "ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d"),
        (&RETAINED_99950049, PRIOR_TERMINAL),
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
    let refs=predecessor_refs();
    let t:Reference=serde_json::from_value(refs["predecessor_terminal"].clone())?;
    let p:Reference=serde_json::from_value(refs["full_poh"].clone())?;
    let d:Reference=serde_json::from_value(refs["predecessor_drain"].clone())?;
    let verified=evidence(&refs["predecessor_verification"],true)?;
    let drain=d.read()?;
    let closed=evidence(&refs["recovery_completion"],true)?;
    let overlap=evidence(&refs["predecessor_overlap"],true)?;
    ensure!(verified["schema"]=="foundation-epoch231-99950049-recovery-acceptance-v1"
        && verified["original_unit_succeeded"]==false && verified["normalization_authorized"]==false
        && verified["full_poh_verified"]==true && verified["strict_overlap_verified"]==true
        && verified["positions"]==30675 && verified["overlap_positions"]==22465
        && verified["collector_drained"]==true && verified["terminal"]==json!(t)
        && verified["full_poh"]==json!(p) && verified["strict_overlap"]==refs["predecessor_overlap"]
        && verified["completion"]==refs["recovery_completion"] && verified["recovery_drain"]==json!(d)
        && verified["full_poh_invocation"]=="ce2a5958bffe4d188f0219a43bf45cac"
        && verified["overlap_invocation"]=="e20f7c36408148048816956df0ca4781"
        && drain["completion"]==refs["recovery_completion"] && drain["strict_overlap"]==refs["predecessor_overlap"]
        && drain["original_unit_succeeded"]==false && drain["normalization_authorized"]==false
        && drain["recovery_cgroup_gone"]==true && drain["verifier_drained"]==true
        && drain["overlap_unit_succeeded"]==true && drain["overlap_invocation"]==verified["overlap_invocation"]
        && closed["strict_overlap"]==refs["predecessor_overlap"] && closed["full_poh"]==json!(p)
        && overlap["strict_overlap_accepted"]==true && overlap["positions"]==22465
        && overlap["raw_write_start"]==118278697028u64 && overlap["raw_write_end_exclusive"]==118351150055u64,
        "foreign or relabelled recovered closure");
    let event=&verified["collector_pid1_success"];
    ensure!(event["UNIT"]=="foundation-231-99950049-strict-recovery-collect-v1.service"
        && event["INVOCATION_ID"]==verified["collector_owner"]["InvocationID"]
        && event["_PID"]=="1" && event["_UID"]=="0"
        && event["MESSAGE_ID"]=="7ad2d189f7e94e70a38c781354912448","recovery collector PID1 proof changed");
    let terminal=t.read()?;let full=p.read()?;
    ensure!(full["producer_invocation"]==terminal["invocation_id"] && full["terminal"]==json!(t)
        && full["archive"]==terminal["private_output"]["archive"],"recovered full PoH terminal");
    Ok((t,terminal,p,full,d))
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
                == "qa-foundation-231-99958116-retained-private-verification-dec13-v2.service"
            && verifier["terminal"] == json!(next_ref)
            && full["schema"] == "foundation-epoch231-99958116-independent-private-poh-v1",
        "foreign current verifier"
    );
    poh_policy(&next_ref, &next, &full, 38742, 35600, 3142)?;
    let (old_ref, old, old_poh, _, old_drain) = prior_closure()?;
    let (before, _, _, old_boot) = hourly231::capture_overlap(
        &RETAINED_99950049,
        PRIOR_TERMINAL,
        string(&old["launch"], "sha256")?,
        &RETAINED_99950049,
    )?;
    let (after, _, _, new_boot) = hourly231::capture_overlap(
        &RETAINED_99958116_RETRY,
        terminal_sha,
        string(&next["launch"], "sha256")?,
        &RETAINED_99950049,
    )?;
    ensure!(before.versions.first_raw==Some(118278697028u64) && before.versions.next_raw==Some(118376056735u64),"original raw prefix boundaries");
    strict_boundaries(
        &old_boot,
        &new_boot,
        before.versions.first_raw,
        before.versions.next_raw,
        after.versions.first_raw,
        after.versions.next_raw,
    )?;
    let semantic =
        normalized::compare("epoch231 retained 99950049 exact overlap", &before, &after)?;
    ensure!(
        next_ref.read()? == next && old_ref.read()? == old && full_ref.read()? == full,
        "closure receipt drift during overlap"
    );
    recheck_outputs(&next)?;
    recheck_outputs(&old)?;
    Ok(
        json!({"schema":"foundation-epoch231-99958116-strict-retained-overlap-v1","epoch":231,
        "predecessor":old_ref,"predecessor_full_poh":old_poh,"predecessor_verified_drain":old_drain,
        "successor":next_ref,"successor_full_poh":full_ref,"successor_invocation":next["invocation_id"],
        "predecessor_archive":old["private_output"]["archive"],"successor_archive":next["private_output"]["archive"],
        "first_slot":FIRST,"last_slot":OVERLAP_END,"positions":30675,"blocks":28000,"skipped_slots":2675,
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
        ("slots (blk+skipped)", 38742),
        ("slot frames visited", 38742),
        ("blocks", 35600),
        ("skipped slots", 3142),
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
        .strip_prefix("full PoH verify: epoch=231 slot_start=99919375 slot_count=38742 buckets=")
        .and_then(|s| s.strip_suffix(" threads=4"))
        .context("foreign PoH header")?;
    ensure!(buckets.parse::<u64>()? > 0, "empty buckets");
    once("  PoH recompute: 35,600 OK, 0 mismatched")?;
    once("  blockhash chain intact across all 35,600 blocks")?;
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
        "CANONICAL TERMINAL OK: expected slot=99958116 blockhash={LAST}, actual=Some(ChainPoint {{ slot: 99958116, blockhash: {LAST} }})"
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
                "slot=99958116 parent_slot=99958115 parent_blockhash=E8MzqDPUV1vQKZcKARqsy2gtJYxx1ebt58G8yMLxpssw blockhash={LAST}"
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
        json!({"positions":38742,"blocks":35600,"skipped_slots":3142,"transcript_verified":true,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    fn full_transcript() -> String {
        format!(
            "full PoH verify: epoch=231 slot_start=99919375 slot_count=38742 buckets=12 threads=4\n  slots (blk+skipped): 38,742\n  slot frames visited: 38,742\n  blocks: 35,600\n  skipped slots: 3,142\n  PoH recompute: 35,600 OK, 0 mismatched\n  blockhash chain intact across all 35,600 blocks\nRESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor.\nchain anchor:        slot=99919374 blockhash={ANCHOR}\nCANONICAL TERMINAL OK: expected slot=99958116 blockhash={LAST}, actual=Some(ChainPoint {{ slot: 99958116, blockhash: {LAST} }})\nfirst block: slot=99919375 parent_slot=99919374 parent_blockhash={ANCHOR} blockhash=DA1qCoBu1X9xbCDM9SzMd1Q5WQVEmUYPXiv2V2vTMbf5\nlast block: slot=99958116 parent_slot=99958115 parent_blockhash=E8MzqDPUV1vQKZcKARqsy2gtJYxx1ebt58G8yMLxpssw blockhash={LAST}\n"
        )
    }
    #[test]
    fn retained231_full_poh_requires_every_count_and_edge() {
        let text = full_transcript();
        transcript_policy(&text).unwrap();
        for (a, b) in [
            ("38,742", "14,221"),
            ("35,600", "12,499"),
            ("3,142", "1,721"),
            ("0 mismatched", "1 mismatched"),
            ("threads=4", "threads=1"),
            ("epoch=231", "epoch=213"),
            ("parent_slot=99958115", "parent_slot=91649761"),
            (ANCHOR, LAST),
            ("RESULT: OK", "RESULT: FAILED"),
        ] {
            assert!(transcript_policy(&text.replace(a, b)).is_err(), "{a}");
        }
        assert!(transcript_policy(&(text.clone() + &text)).is_err());
    }
    #[test]
    fn retained231_99958116_poh_rejects_foreign_invocation_and_partial_overlap() {
        let tref = Reference::new("/fixture/terminal.json", &"a".repeat(64));
        let t = json!({"invocation_id":"1234567890abcdef1234567890abcdef","private_output":{"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let p = json!({"terminal":tref,"producer_invocation":t["invocation_id"],"verifier_invocation":"abcdef1234567890abcdef1234567890","archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"full_poh_verified":true,"positions":38742,"blocks":35600,"skipped_slots":3142,"publication_authorized":false});
        poh_policy(&tref, &t, &p, 38742, 35600, 3142).unwrap();
        for (key, value) in [
            ("positions", json!(30675)),
            ("blocks", json!(28000)),
            ("skipped_slots", json!(2675)),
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
                poh_policy(&tref, &t, &bad, 38742, 35600, 3142).is_err(),
                "{key}"
            );
        }
    }
    #[test]
    fn retained231_final_completion_requires_both_full_poh_and_strict_overlap() {
        let t = json!({"path":format!("{STATE}/terminal.json"),"sha256":"a".repeat(64)});
        let f = json!({"path":format!("{VERIFY}/poh-completion.json"),"sha256":"b".repeat(64)});
        let p = json!({"launch":{"path":"launch","sha256":"launch"},"terminal":t,"producer_invocation":"1234567890abcdef1234567890abcdef","verifier_invocation":"abcdef1234567890abcdef1234567890","reader":{"sha256":"reader"},"archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"},"stdout":{"path":"stdout","sha256":"out"},"stderr":{"path":"stderr","sha256":"err"},"positions":38742,"blocks":35600,"skipped_slots":3142,"full_poh_verified":true,"publication_authorized":false});
        let mut c = p.clone();
        c["schema"] = json!("foundation-epoch231-99958116-independent-private-full-and-overlap-v1");
        c["full_poh"] = f.clone();
        c["strict_overlap_verified"] = json!(true);
        c["overlap_positions"] = json!(30675);
        let o = json!({"schema":"foundation-epoch231-99958116-strict-retained-overlap-v1","epoch":231,"successor":t,"successor_full_poh":f,"successor_invocation":p["producer_invocation"],"successor_archive":p["archive"],"predecessor":{"sha256":PRIOR_TERMINAL},"predecessor_full_poh":{"sha256":PRIOR_POH},"predecessor_verified_drain":{"sha256":PRIOR_DRAIN},"first_slot":FIRST,"last_slot":OVERLAP_END,"positions":30675,"blocks":28000,"skipped_slots":2675,"strict_overlap_accepted":true,"normalized_sha256":"f".repeat(64),"raw_write_start":118278697028u64,"raw_write_end_exclusive":118376056735u64,"publication_authorized":false});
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
        let s = &RETAINED_99958116_RETRY;
        let t = json!({"schema":"foundation-epoch231-hourly-terminal-v1","epoch":231,"unit":s.unit,"invocation_id":"a".repeat(32),"boot_id":"b".repeat(32),"producer_pid":42,"state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"bootstrap_slot":FIRST-1,"first_recorded_slot":FIRST,"last_slot":END,"recorded_positions":38742,"publication_authorized":false,"producer":{"Id":s.unit,"InvocationID":"a".repeat(32),"ExecMainStatus":"0","Result":"success"},"guard":{"Id":s.guard},"timer":{"Id":s.timer,"ActiveState":"inactive"},"private_output":{"archive":{"path":format!("{}/output/epoch-231-slots-{FIRST}-{END}.jet",s.root)},"manifest":{"path":format!("{}/output/epoch-231-slots-{FIRST}-{END}.jet.segment.json",s.root)},"terminal_checkpoint":{"slot":END,"slot_complete":true,"last_blockhash":LAST,"accounts_hash":ACCOUNTS}}});
        terminal_policy(&t).unwrap();
        for (key, v) in [
            ("recorded_positions", json!(30675)),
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
    fn retained231_finalized_pair_rejects_identity_digest_and_file_drift() {
        let reference = json!(FINALIZED_SHA);
        let valid = |a, b| finalized_pair_policy(&reference, a, b, b"abc", b"abc");
        valid(CAPTURE, SEAL).unwrap();
        assert!(valid(CAPTURE, CAPTURE).is_err());
        assert!(valid(SEAL, SEAL).is_err());
        assert!(valid(SEAL, CAPTURE).is_err());
        for i in 0..CAPTURE.len() {
            let mut capture = CAPTURE;
            capture[i] ^= 1;
            assert!(valid(capture, SEAL).is_err());
            let mut seal = SEAL;
            seal[i] ^= 1;
            assert!(valid(CAPTURE, seal).is_err());
        }
        for bad in [Value::Null, json!(PROFILE)] {
            assert!(finalized_pair_policy(&bad, CAPTURE, SEAL, b"abc", b"abc").is_err());
        }
        assert!(finalized_pair_policy(&reference, CAPTURE, SEAL, b"abc", b"abd").is_err());
    }
    #[test]
    #[ignore = "requires sealed actual profile and prior closure, metadata only"]
    fn retained231_actual_source_and_prior_closure_revalidate() {
        source().unwrap();
        let p = profile_ref().read().unwrap();
        let s = Reference::new(SOURCE, SOURCE_SHA).read().unwrap();
        source_policy(&p, &s).unwrap();
        for (key, v) in [
            ("positions", json!(30675)),
            ("blocks", json!(27999)),
            ("skips", json!(2674)),
            ("strict_overlap", Value::Null),
            ("new_segment", Value::Null),
        ] {
            let mut bad = s.clone();
            bad[key] = v;
            assert!(source_policy(&p, &bad).is_err(), "{key}");
        }
        for (key, v) in [
            ("last_slot", json!(OVERLAP_END)),
            ("positions", json!(30675)),
            ("checkpoint_slots", json!([99919374, 99934488, 99950049, 99958116])),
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
        c["schema"] == "foundation-epoch231-99958116-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 30675
            && c["positions"] == 38742
            && c["blocks"] == 35600
            && c["skipped_slots"] == 3142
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
        overlap["schema"] == "foundation-epoch231-99958116-strict-retained-overlap-v1"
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
            && overlap["positions"] == 30675
            && overlap["blocks"] == 28000
            && overlap["skipped_slots"] == 2675
            && overlap["strict_overlap_accepted"] == true
            && overlap["normalized_sha256"]
                .as_str()
                .is_some_and(|v| hex(v, 64))
            && overlap["raw_write_start"] == 118278697028u64
            && overlap["raw_write_end_exclusive"] == 118376056735u64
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
        full["schema"] == "foundation-epoch231-99958116-independent-private-poh-v1"
            && full["launch"]["path"] == format!("{VERIFY}/launch.json"),
        "foreign full PoH launch"
    );
    let verifier = evidence(&full["launch"], true)?;
    ensure!(
        verifier["owner"]["InvocationID"] == c["verifier_invocation"]
            && verifier["owner"]["Id"]
                == "qa-foundation-231-99958116-retained-private-verification-dec13-v2.service"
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
    poh_policy(&terminal_ref, &t, &full, 38742, 35600, 3142)?;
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
 "positions":38742,"overlap_positions":30675,"full_poh_verified":true,"strict_overlap_verified":true,"publication_authorized":false}),
    )
}
