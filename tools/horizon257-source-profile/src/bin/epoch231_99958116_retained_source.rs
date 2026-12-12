//! Metadata-only source qualification for a retained-bootstrap epoch 231 successor.
//! This grants no runtime, snapshot, strict-overlap or publication authority.
#![recursion_limit = "256"]
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

const BOOT: u64 = 99_919_374;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 99_950_049;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 99_958_116;
const PACKET_SHA: &str = "ff7e21be8cf9435a9afa0206d0523507ad8fa182077d48e6aa5ab8c6e0647a36";
const PRODUCER: &str = "5670c9bfb7a4471da5d00afa034563bb";
const VERIFIER: &str = "ce2a5958bffe4d188f0219a43bf45cac";
const CHECKPOINT_KEYS: [&str; 10] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
    "next_write_version",
    "write_count",
];

fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn text<'a>(v: &'a Value, key: &str) -> Result<&'a str> {
    v[key]
        .as_str()
        .with_context(|| format!("missing string {key}"))
}
fn number(v: &Value, key: &str) -> Result<u64> {
    v[key]
        .as_u64()
        .with_context(|| format!("missing integer {key}"))
}
fn identity(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(), "inode":m.ino(), "bytes":m.len(), "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128, "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128})
}
fn same_identity(actual: &Value, expected: &Value) -> Result<()> {
    for k in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
        ensure!(
            actual[k].is_number() && expected[k].is_number() && actual[k] == expected[k],
            "identity drift: {k}"
        );
    }
    Ok(())
}
fn fingerprint(m: &fs::Metadata) -> Value {
    json!({"identity":identity(m),"uid":m.uid(),"gid":m.gid(),"mode":m.mode(),"nlink":m.nlink()})
}
#[derive(Default)]
struct Inputs {
    refs: BTreeMap<String, String>,
    identities: BTreeMap<String, Value>,
}
impl Inputs {
    fn bytes(&mut self, r: &Value) -> Result<Vec<u8>> {
        let p = Path::new(text(r, "path")?);
        ensure!(
            p.is_absolute() && p.canonicalize()? == p,
            "noncanonical input path"
        );
        let mut f = File::open(p)?;
        let before = f.metadata()?;
        ensure!(
            before.is_file() && before.nlink() == 1 && before.len() <= 32 << 20,
            "metadata file kind, links or size"
        );
        let mut b = Vec::new();
        (&mut f).take((32 << 20) + 1).read_to_end(&mut b)?;
        ensure!(b.len() <= 32 << 20, "metadata grew beyond bound");
        ensure!(
            fingerprint(&before) == fingerprint(&f.metadata()?)
                && fingerprint(&before) == fingerprint(&fs::symlink_metadata(p)?),
            "input changed while reading"
        );
        let digest = sha(&b);
        ensure!(
            digest == text(r, "sha256")?,
            "input digest: {}",
            p.display()
        );
        if let Some(prior) = self
            .refs
            .insert(p.to_string_lossy().into_owned(), digest.clone())
        {
            ensure!(prior == digest, "conflicting input references");
        }
        let key = p.to_string_lossy().into_owned();
        if let Some(prior) = self.identities.insert(key, fingerprint(&before)) {
            ensure!(
                prior == fingerprint(&before),
                "metadata identity changed between reads"
            );
        }
        Ok(b)
    }
    fn json(&mut self, r: &Value) -> Result<Value> {
        Ok(serde_json::from_slice(&self.bytes(r)?)?)
    }
    fn recheck(&self) -> Result<()> {
        let mut final_reads = Self::default();
        for (p, h) in &self.refs {
            final_reads.bytes(&json!({"path":p,"sha256":h}))?;
        }
        ensure!(
            final_reads.identities == self.identities,
            "metadata identity changed before write"
        );
        Ok(())
    }
}
fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn checkpoint(actual: &Value, expected: &Value) -> Result<()> {
    for k in CHECKPOINT_KEYS {
        ensure!(
            !expected[k].is_null() && !actual[k].is_null() && actual[k] == expected[k],
            "checkpoint field {k}"
        );
    }
    ensure!(actual["slot_complete"] == true, "incomplete checkpoint");
    Ok(())
}

#[link(name = "libxxhash.so.0", kind = "dylib", modifiers = "+verbatim")]
unsafe extern "C" {
    fn XXH64(data: *const u8, len: usize, seed: u64) -> u64;
}
fn xxh(b: &[u8]) -> u64 {
    unsafe { XXH64(b.as_ptr(), b.len(), 0) }
}

fn le(b: &[u8]) -> u64 {
    let mut a = [0; 8];
    a[..b.len()].copy_from_slice(b);
    u64::from_le_bytes(a)
}
fn bucket_number(key: &[u8], count: usize) -> usize {
    let n = count as u64;
    let h = xxh(key);
    let mut u = h % n;
    if (h - u) / n < u {
        u ^= u >> 33;
        u = u.wrapping_mul(0xff51afd7ed558ccd);
        u ^= u >> 33;
        u = u.wrapping_mul(0xc4ceb9fe1a85ec53);
        u ^= u >> 33;
    }
    (u % n) as usize
}
fn compact_presence(bytes: &[u8], first: u64, last: u64) -> Result<Vec<u64>> {
    ensure!(
        bytes.len() >= 25 && &bytes[..8] == b"compiszd" && bytes[24] == 1,
        "compact header"
    );
    let header = 12 + le(&bytes[8..12]) as usize;
    let value = le(&bytes[12..20]) as usize;
    let buckets = le(&bytes[20..24]) as usize;
    ensure!(
        value == 36
            && buckets > 0
            && header >= 25
            && header
                .checked_add(buckets * 16)
                .is_some_and(|n| n <= bytes.len()),
        "compact layout"
    );
    ensure!(
        first >= 231 * 432000 && first <= last && last < 232 * 432000,
        "compact epoch bounds"
    );
    let mut slots = Vec::new();
    for slot in first..=last {
        let key = slot.to_le_bytes();
        let o = header + 16 * bucket_number(&key, buckets);
        let d = &bytes[o..o + 16];
        let count = le(&d[4..8]) as usize;
        let width = d[8] as usize;
        let offset = le(&d[10..16]) as usize;
        ensure!(
            (1..=8).contains(&width) && d[9] == 0 && count > 0,
            "compact bucket"
        );
        let stride = value + width;
        let end = offset
            .checked_add(count.checked_mul(stride).context("bucket overflow")?)
            .context("bucket end overflow")?;
        ensure!(
            offset >= header + buckets * 16 && end <= bytes.len(),
            "compact bucket bounds"
        );
        let mut prefix = [0; 40];
        prefix[..4].copy_from_slice(&d[..4]);
        prefix[32..].copy_from_slice(&key);
        let hash = xxh(&prefix) & (u64::MAX >> (64 - width * 8));
        let mut i = 0;
        while i < count {
            let at = offset + i * stride;
            let actual = le(&bytes[at..at + width]);
            if actual == hash {
                slots.push(slot);
                break;
            }
            i = 2 * i + 1 + usize::from(actual < hash);
        }
    }
    Ok(slots)
}
fn slots(v: &Value) -> Result<Vec<u64>> {
    v.as_array()
        .context("missing slot list")?
        .iter()
        .map(|x| x.as_u64().context("noninteger slot"))
        .collect()
}
fn seam() -> Value {
    json!({"accounts_hash":"DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz","bank_hash":"Ci5coJWKwPJM5rZA8Xy5mCBELeZZN19HxVVtHsh4Dpww","capitalization":505735577199918949u64,"last_blockhash":"Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF","next_write_version":118376056735u64,"slot":99950049,"slot_complete":true,"tick_height":6396803200u64,"transaction_count":31446097689u64,"write_count":1101})
}

fn closure(p: &Value, m: &BTreeMap<String, Value>) -> Result<()> {
    let t = m.get("terminal").context("missing terminal")?;
    let f = m.get("full_poh").context("missing full PoH")?;
    let c = m.get("completion").context("missing completion")?;
    let d = m.get("recovery_drain").context("missing recovery drain")?;
    let a = m.get("composite").context("missing root composite")?;
    let o = m.get("strict_overlap").context("missing strict overlap")?;
    let refs = &p["metadata"];
    ensure!(
        t["epoch"] == 231
            && t["state"] == "checkpoint-verified"
            && t["bootstrap_slot"] == BOOT
            && t["first_recorded_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 30675
            && t.get("failure").is_some_and(Value::is_null),
        "predecessor terminal scope"
    );
    ensure!(
        iid(&t["invocation_id"])
            && t["invocation_id"] == PRODUCER
            && f["producer_invocation"] == PRODUCER
            && c["producer_invocation"] == PRODUCER
            && iid(&f["verifier_invocation"])
            && f["verifier_invocation"] == VERIFIER,
        "predecessor producer/PoH identities"
    );
    ensure!(
        t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["MainPID"] == "0"
            && t["producer"]["ControlPID"] == "0"
            && t["producer"]["ControlGroup"] == ""
            && t["guard"]["MainPID"] == "0"
            && t["guard"]["ControlPID"] == "0"
            && t["guard"]["ControlGroup"] == "",
        "producer closure"
    );
    for v in [f, c] {
        ensure!(
            v["positions"] == 30675
                && v["blocks"] == 28000
                && v["skipped_slots"] == 2675
                && v["full_poh_verified"] == true
                && v["terminal"] == refs["terminal"],
            "full previous interval"
        );
        for k in ["archive", "manifest"] {
            ensure!(v[k] == t["private_output"][k], "previous output identity");
        }
    }
    ensure!(
        a["schema"] == "foundation-epoch231-99950049-recovery-acceptance-v1"
            && a["full_poh_verified"] == true
            && a["strict_overlap_verified"] == true
            && a["positions"] == 30675
            && a["overlap_positions"] == 22465
            && a["terminal"] == refs["terminal"]
            && a["completion"] == refs["completion"]
            && a["recovery_drain"] == refs["recovery_drain"]
            && a["full_poh"] == refs["full_poh"]
            && a["strict_overlap"] == refs["strict_overlap"],
        "accepted composite"
    );
    for v in [a, c, d] {
        ensure!(
            v["normalization_authorized"] == false
                && v["original_unit_succeeded"] == false
                && v["full_poh_invocation"] == VERIFIER
                && iid(&v["overlap_invocation"])
                && v["overlap_invocation"] == "e20f7c36408148048816956df0ca4781",
            "distinct original/recovery identity"
        );
    }
    ensure!(
        c["full_poh"] == refs["full_poh"]
            && c["strict_overlap"] == refs["strict_overlap"]
            && c["verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 22465
            && d["completion"] == refs["completion"]
            && d["full_poh"] == refs["full_poh"]
            && d["strict_overlap"] == refs["strict_overlap"]
            && d["verifier_drained"] == true
            && d["overlap_unit_succeeded"] == true
            && d["recovery_cgroup_gone"] == true
            && d["guarded_producer_closed"] == true
            && !text(d, "pid1_success_cursor")?.is_empty(),
        "recovery closure"
    );
    ensure!(
        o["strict_overlap_accepted"] == true
            && o["epoch"] == 231
            && o["first_slot"] == FIRST
            && o["last_slot"] == 99941839
            && o["positions"] == 22465
            && o["blocks"] == 20700
            && o["skipped_slots"] == 1765
            && o["successor"] == refs["terminal"]
            && o["successor_full_poh"] == refs["full_poh"]
            && o["successor_invocation"] == PRODUCER
            && o["successor_archive"] == t["private_output"]["archive"]
            && o["raw_write_start"] == 118278697028u64
            && o["raw_write_end_exclusive"] == 118351150055u64,
        "previous raw overlap"
    );
    for v in [a, c, d, f, t, o] {
        ensure!(v["publication_authorized"] == false, "private evidence");
    }
    checkpoint(&t["private_output"]["terminal_checkpoint"], &seam())?;
    checkpoint(&p["expected_seam"], &seam())?;
    let stages = t["private_output"]["intermediate_checkpoints"]
        .as_array()
        .context("prior checkpoints")?;
    let expected = p["intermediate_checkpoints"]
        .as_array()
        .context("packet checkpoints")?;
    ensure!(
        stages.len() == 3 && expected.len() == 3,
        "prior checkpoint count"
    );
    for (i, slot) in [99926737u64, 99934488, 99941839].into_iter().enumerate() {
        ensure!(expected[i]["slot"] == slot, "checkpoint slot");
        checkpoint(&stages[i]["checkpoint"], &expected[i])?;
    }
    let recovered = c["checkpoints"]
        .as_array()
        .context("recovered checkpoint chain")?;
    ensure!(recovered.len() == 4, "complete recovered checkpoint chain");
    for (actual, expected) in recovered
        .iter()
        .zip(expected.iter().chain(std::iter::once(&p["expected_seam"])))
    {
        checkpoint(actual, expected)?;
    }
    Ok(())
}
fn held(p: &Value, m: &BTreeMap<String, Value>) -> Result<Vec<Value>> {
    let c = &m["custody"];
    let t = &m["terminal"];
    ensure!(
        c["bootstrap_slot"] == BOOT
            && c["copy_drained"] == true
            && c["whole_file_sha256_verified_by_restore"] == true
            && c["input"]["bytes"] == 10_205_180_990u64
            && c["input"]["generation"] == "1633715441825988"
            && c["input"]["sha256"]
                == "4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1",
        "retained bootstrap"
    );
    let rows = p["held_inputs"].as_array().context("held inputs")?;
    ensure!(rows.len() == 9, "held count");
    let mut out = Vec::new();
    for row in rows {
        let path = Path::new(text(row, "path")?);
        let s = fs::symlink_metadata(path)?;
        ensure!(
            path.is_absolute()
                && path.canonicalize()? == path
                && s.is_file()
                && s.nlink() == 1
                && u64::from(s.uid()) == number(row, "uid")?
                && u64::from(s.gid()) == number(row, "gid")?
                && u64::from(s.mode() & 0o7777) == number(row, "mode")?,
            "held custody"
        );
        same_identity(&identity(&s), &row["identity"])?;
        match text(row, "kind")? {
            "archive" | "manifest" => {
                let r = &t["private_output"][text(row, "kind")?];
                ensure!(
                    row["path"] == r["path"] && row["sha256"] == r["sha256"],
                    "output binding"
                );
                same_identity(&row["identity"], &r["identity"])?;
            }
            "snapshot" => {
                ensure!(
                    row["path"] == c["input"]["path"]
                        && row["sha256"] == c["input"]["sha256"]
                        && row["mode"] == 0o440
                        && row["uid"] == 0,
                    "snapshot binding"
                );
                same_identity(&row["identity"], &c["input"])?;
            }
            "index" | "node" | "worker" | "genesis" => ensure!(
                s.mode() & 0o222 == 0 && s.uid() == 0,
                "immutable dependency"
            ),
            _ => anyhow::bail!("unknown held kind"),
        }
        out.push(json!({"path":path,"fingerprint":fingerprint(&s)}));
    }
    Ok(out)
}
fn rpc(q: &Value, r: &Value) -> Result<()> {
    ensure!(
        q["jsonrpc"] == "2.0"
            && r["jsonrpc"] == "2.0"
            && !q["id"].is_null()
            && q["id"] == r["id"]
            && r.get("error").is_none(),
        "RPC binding"
    );
    Ok(())
}
fn page(v: &Value, q: &Value, r: &Value, low: u64, high: u64) -> Result<Vec<u64>> {
    rpc(q, r)?;
    ensure!(
        v["first"] == low
            && v["last"] == high
            && q["method"] == "getBlocks"
            && q["params"] == json!([low,high,{"commitment":"finalized"}]),
        "page scope"
    );
    let s = slots(&r["result"])?;
    ensure!(
        v["count"] == s.len()
            && s.windows(2).all(|w| w[0] < w[1])
            && s.iter().all(|s| (low..=high).contains(s)),
        "page membership"
    );
    Ok(s)
}
fn finalized(inputs: &mut Inputs, v: &Value, expected: &[u64]) -> Result<()> {
    ensure!(
        v["epoch"] == 231
            && v["first"] == NEW_FIRST
            && v["last"] == LAST
            && v["positions"] == 8067
            && v["blocks"] == 7600
            && v["skips"] == 467
            && v["commitment"] == "finalized"
            && v["finalized_slots"] == json!(expected),
        "new census"
    );
    let rows = v["pages"].as_array().context("pages")?;
    ensure!(rows.len() == 9, "page count");
    let mut actual = Vec::new();
    for (row, low) in rows.iter().zip((NEW_FIRST..=LAST).step_by(1000)) {
        actual.extend(page(
            row,
            &inputs.json(&row["request"])?,
            &inputs.json(&row["response"])?,
            low,
            (low + 999).min(LAST),
        )?);
    }
    ensure!(actual == expected, "compact/finalized membership");
    let edges = v["edges"].as_object().context("edges")?;
    ensure!(edges.len() == 4, "seam/child/parent/terminal headers");
    for (slot, row) in edges {
        let slot: u64 = slot.parse()?;
        let (q, r) = (
            inputs.json(&row["request"])?,
            inputs.json(&row["response"])?,
        );
        rpc(&q, &r)?;
        ensure!(
            q["method"] == "getBlock"
                && q["params"][0] == slot
                && q["params"][1]["commitment"] == "finalized"
                && r["result"] == row["block"],
            "edge binding"
        );
    }
    let s = &edges[&SEAM.to_string()]["block"];
    let first = &edges[&expected[0].to_string()]["block"];
    let last = &edges[&LAST.to_string()]["block"];
    let parent = &edges[&expected[expected.len() - 2].to_string()]["block"];
    ensure!(
        s["blockhash"] == seam()["last_blockhash"]
            && first["parentSlot"] == SEAM
            && first["previousBlockhash"] == s["blockhash"]
            && number(first, "blockHeight")? == number(s, "blockHeight")? + 1
            && last["parentSlot"] == expected[expected.len() - 2]
            && last["previousBlockhash"] == parent["blockhash"]
            && number(last, "blockHeight")? == number(parent, "blockHeight")? + 1
            && number(last, "blockHeight")? == number(s, "blockHeight")? + 7600
            && last["blockhash"] == "HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU"
            && last["blockHeight"] == 89547100,
        "edge continuity"
    );
    Ok(())
}
fn run(packet: &Path, out: &Path) -> Result<()> {
    ensure!(
        out.is_absolute()
            && !out.exists()
            && out.parent().context("parent")?.canonicalize()? == out.parent().unwrap(),
        "new output"
    );
    let mut inputs = Inputs::default();
    let pr = json!({"path":packet,"sha256":PACKET_SHA});
    let p = inputs.json(&pr)?;
    ensure!(
        p["schema"] == "foundation-231-99958116-retained-source-inputs-v1"
            && p["epoch"] == 231
            && p["bootstrap"] == BOOT
            && p["first"] == FIRST
            && p["seam"] == SEAM
            && p["new_first"] == NEW_FIRST
            && p["last"] == LAST
            && p["raw_write_start"] == 118278697028u64
            && p["overlap_raw_write_end_exclusive"] == 118376056735u64
            && p["cursor_normalization_authorized"] == false
            && p["fresh_target_metadata_authenticated"] == false
            && p["new_snapshot_payload_bytes"] == 0
            && p["replay_admitted"] == false
            && p["publication_authorized"] == false,
        "packet scope/cursor/authority"
    );
    let mut m = BTreeMap::new();
    for (k, r) in p["metadata"].as_object().context("metadata")? {
        if k == "checkpoint_table" {
            inputs.bytes(r)?;
        } else {
            m.insert(k.clone(), inputs.json(r)?);
        }
    }
    closure(&p, &m)?;
    let drain = &m["recovery_drain"];
    let pid1 = inputs.bytes(&drain["pid1"])?;
    let events = std::str::from_utf8(&pid1)?
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let unit = text(drain, "recovery_unit")?;
    let success = events
        .iter()
        .filter(|v| v["MESSAGE"] == format!("{unit}: Deactivated successfully."))
        .collect::<Vec<_>>();
    ensure!(
        success.len() == 1
            && success[0]["_PID"] == "1"
            && success[0]["UNIT"] == unit
            && success[0]["INVOCATION_ID"] == "e20f7c36408148048816956df0ca4781"
            && success[0]["__CURSOR"] == drain["pid1_success_cursor"],
        "actual recovered PID1 proof"
    );
    let accepted = &m["composite"];
    let event = &accepted["collector_pid1_success"];
    ensure!(
        accepted["collector_drained"] == true
            && event["_PID"] == "1"
            && event["UNIT"] == accepted["collector_owner"]["Id"]
            && event["INVOCATION_ID"] == accepted["collector_owner"]["InvocationID"]
            && event["MESSAGE"]
                == format!(
                    "{}: Deactivated successfully.",
                    text(&accepted["collector_owner"], "Id")?
                ),
        "actual composite collector proof"
    );
    let profile = &m["profile"];
    let parent = &m["parent_drain"];
    let worker = &m["worker_drain"];
    ensure!(
        profile["last_slot"] == SEAM
            && profile["source"] == p["metadata"]["prior_source"]
            && profile["parent_drain"] == p["metadata"]["parent_drain"]
            && profile["worker_drain"] == p["metadata"]["worker_drain"]
            && profile["node"]["sha256"] == parent["parent"]["sha256"]
            && profile["worker"]["sha256"] == worker["worker"]["sha256"]
            && parent["build"] == p["metadata"]["parent_build"]
            && worker["receipt"] == p["metadata"]["worker_build"]
            && parent["cgroup_drained"] == true
            && parent["mount_drained"] == true
            && worker["producer_cgroup_drained"] == true
            && worker["compiler_private_work_tmpfs_drained"] == true
            && m["worker_build"]["features"] == json!(["epoch231-retained-99950049"])
            && m["worker_build"]["worker_sha256"] == profile["worker"]["sha256"]
            && m["parent_build"]["source_packet"] == profile["source"]
            && m["runtime_reuse_review"]["runtime_binary_reuse_permitted"] == false
            && m["runtime_reuse_review"]["new_worker_parent_required"] == true,
        "bound previous runtime images, no reuse authority"
    );
    let held_before = held(&p, &m)?;
    let raw = inputs.bytes(&p["compact_index"])?;
    ensure!(
        raw.len() == 15722065
            && p["compact_index"]["sha256"]
                == "e912147bf269471999173ed2874e0e8fca2e63aaa443c679a56b9894ae393dbe",
        "compact index"
    );
    let prior = compact_presence(&raw, FIRST, SEAM)?;
    let new = compact_presence(&raw, NEW_FIRST, LAST)?;
    ensure!(
        prior.len() == 28000
            && new.len() == 7600
            && m["compact_prospect"]["prior_slots"] == json!(prior)
            && m["compact_prospect"]["new_slots"] == json!(new),
        "compact counts"
    );
    finalized(&mut inputs, &m["finalized"], &new)?;
    let rows = m["cached_listing"].as_array().context("listing")?;
    let mut next = Vec::new();
    for r in rows {
        let name = text(&r["metadata"], "name")?;
        if let Some(t) = name
            .rsplit('/')
            .next()
            .and_then(|n| n.strip_prefix("snapshot-"))
        {
            let slot: u64 = t.split('-').next().context("snapshot slot")?.parse()?;
            if slot > SEAM {
                next.push((slot, r));
            }
        }
    }
    next.sort_by_key(|v| v.0);
    ensure!(
        !next.is_empty() && next[0].0 == LAST && *next[0].1 == p["cached_endpoint"],
        "nearest endpoint"
    );
    let end = &p["cached_endpoint"]["metadata"];
    ensure!(
        end["generation"] == "1633715442173132"
            && end["size"] == "10297474046"
            && end["name"]
                == "99791404/hourly/snapshot-99958116-EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY.tar.zst"
            && end["md5Hash"] == "dgrlAft/fe1PTdVr3RBruw=="
            && end["crc32c"] == "HKFHYg==",
        "historical target identity"
    );
    let names = inputs.bytes(&p["checkpoint_table"])?;
    let prior_names = inputs.bytes(&p["metadata"]["checkpoint_table"])?;
    let names = std::str::from_utf8(&names)?.lines().collect::<Vec<_>>();
    let previous = std::str::from_utf8(&prior_names)?
        .lines()
        .collect::<Vec<_>>();
    ensure!(
        names.len() == 6
            && names[..5] == previous
            && names[5] == "snapshot-99958116-EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY.tar.zst",
        "six exact checkpoint names"
    );
    let result = json!({"schema":"foundation-231-99958116-retained-source-candidate-v1","checkpoint_table":p["checkpoint_table"],"epoch":231,"bootstrap_slot":BOOT,"first_slot":FIRST,"recorded_first_slot":FIRST,"last_slot":LAST,"positions":38742,"blocks":35600,"skips":3142,"new_segment":{"first":NEW_FIRST,"last":LAST,"positions":8067,"blocks":7600,"skips":467},"strict_overlap":{"positions":30675,"blocks":28000,"skips":2675,"raw_write_start":118278697028u64,"raw_write_end_exclusive":118376056735u64,"all_record_fields_required":true,"all_ten_checkpoint_fields_required":true,"cursor_normalization_authorized":false,"checkpoint":seam(),"intermediate_checkpoints":p["intermediate_checkpoints"]},"source_inputs":pr,"metadata_refs":inputs.refs,"predecessor_composite":p["metadata"]["composite"],"full_poh_invocation":VERIFIER,"overlap_invocation":"e20f7c36408148048816956df0ca4781","normalization_authorized":false,"original_unit_succeeded":false,"held_identities":held_before,"finalized_new_slots":new,"target_snapshot":{"row":p["cached_endpoint"],"authority":"historical NY5 listing; not newly authenticated","fresh_metadata_authenticated":false},"new_snapshot_payload_bytes":0,"runtime_binary_reuse_permitted":false,"new_worker_parent_required":true,"namespace_qualified":false,"new_replay_verified":false,"new_full_poh_verified":false,"new_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false});
    inputs.recheck()?;
    ensure!(held(&p, &m)? == held_before, "held changed before write");
    let mut b = serde_json::to_vec_pretty(&result)?;
    b.push(b'\n');
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(out)?;
    f.write_all(&b)?;
    f.sync_all()?;
    File::open(out.parent().context("parent")?)?.sync_all()?;
    println!("{} {}", sha(&b), out.display());
    Ok(())
}
fn main() -> Result<()> {
    let a = std::env::args_os().skip(1).collect::<Vec<_>>();
    ensure!(
        a.len() == 2,
        "usage: epoch231_99958116_retained_source INPUTS_JSON NEW_OUTPUT_JSON"
    );
    run(&PathBuf::from(&a[0]), &PathBuf::from(&a[1]))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn every_seam_field_is_required() {
        let a = seam();
        checkpoint(&a, &a).unwrap();
        for k in CHECKPOINT_KEYS {
            let mut b = a.clone();
            b[k] = json!("changed");
            assert!(checkpoint(&b, &a).is_err());
            b.as_object_mut().unwrap().remove(k);
            assert!(checkpoint(&b, &a).is_err());
        }
    }
    #[test]
    fn every_inode_identity_field_is_required() {
        let a = json!({"device":1,"inode":2,"bytes":3,"ctime_ns":4,"mtime_ns":5});
        same_identity(&a, &a).unwrap();
        for k in ["device", "inode", "bytes", "ctime_ns", "mtime_ns"] {
            let mut b = a.clone();
            b[k] = json!(0);
            assert!(same_identity(&b, &a).is_err());
            b.as_object_mut().unwrap().remove(k);
            assert!(same_identity(&b, &a).is_err());
        }
    }
    #[test]
    fn pages_reject_duplicates_scope_id_and_commitment() {
        let p = json!({"first":10,"last":13,"count":2});
        let q = json!({"jsonrpc":"2.0","id":"p","method":"getBlocks","params":[10,13,{"commitment":"finalized"}]});
        let r = json!({"jsonrpc":"2.0","id":"p","result":[10,13]});
        page(&p, &q, &r, 10, 13).unwrap();
        for s in [
            json!([10, 10]),
            json!([13, 10]),
            json!([9, 13]),
            json!([10]),
        ] {
            let mut b = r.clone();
            b["result"] = s;
            assert!(page(&p, &q, &b, 10, 13).is_err());
        }
        let mut b = q.clone();
        b["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&p, &b, &r, 10, 13).is_err());
        b = q.clone();
        b["id"] = Value::Null;
        assert!(page(&p, &b, &r, 10, 13).is_err());
        assert!(page(&p, &q, &r, 11, 13).is_err());
    }
    #[test]
    fn identities_and_intervals_remain_distinct() {
        assert!(iid(&json!(VERIFIER)));
        assert_ne!(VERIFIER, "e20f7c36408148048816956df0ca4781");
        assert_eq!(LAST - BOOT, 38742);
        assert_eq!(SEAM - BOOT, 30675);
        assert_eq!(LAST - SEAM, 8067);
        assert_eq!(28000 + 7600, 35600);
        assert_eq!(2675 + 467, 3142);
        assert_eq!(seam()["next_write_version"], 118376056735u64);
        assert_eq!(seam()["write_count"], 1101);
        for v in [
            Value::Null,
            json!(""),
            json!("A".repeat(32)),
            json!("z".repeat(32)),
        ] {
            assert!(!iid(&v));
        }
    }
    #[test]
    fn compact_header_and_bounds_fail_closed() {
        for b in [vec![], vec![0; 25], b"compiszd".to_vec()] {
            assert!(compact_presence(&b, FIRST, LAST).is_err());
        }
    }

    // Synthetic metadata invokes the production predicate and conveys no authority.
    fn closure_fixture() -> (Value, BTreeMap<String, Value>) {
        let mut refs = json!({});
        for key in [
            "terminal",
            "full_poh",
            "completion",
            "recovery_drain",
            "composite",
            "strict_overlap",
        ] {
            refs[key] = json!({"path":format!("/synthetic/{key}"),"sha256":"0".repeat(64)});
        }
        let mut earlier = seam();
        earlier["slot"] = json!(99926737);
        let mut middle = seam();
        middle["slot"] = json!(99934488);
        let mut later = seam();
        later["slot"] = json!(99941839);
        let p = json!({"metadata":refs,"expected_seam":seam(),"intermediate_checkpoints":[earlier,middle,later]});
        let archive = json!({"path":"/synthetic/archive","sha256":"1".repeat(64),"identity":{"device":1,"inode":2,"bytes":3,"mtime_ns":4,"ctime_ns":5}});
        let manifest = json!({"path":"/synthetic/manifest","sha256":"2".repeat(64),"identity":{"device":1,"inode":3,"bytes":4,"mtime_ns":5,"ctime_ns":6}});
        let t = json!({"epoch":231,"state":"checkpoint-verified","bootstrap_slot":BOOT,"first_recorded_slot":FIRST,"last_slot":SEAM,"recorded_positions":30675,"failure":null,"invocation_id":PRODUCER,"producer_drained":true,"guard_drained":true,"producer":{"ExecMainStatus":"0","MainPID":"0","ControlPID":"0","ControlGroup":""},"guard":{"MainPID":"0","ControlPID":"0","ControlGroup":""},"private_output":{"archive":archive,"manifest":manifest,"terminal_checkpoint":seam(),"intermediate_checkpoints":[{"checkpoint":earlier},{"checkpoint":middle},{"checkpoint":later}]},"publication_authorized":false});
        let f = json!({"producer_invocation":PRODUCER,"verifier_invocation":VERIFIER,"positions":30675,"blocks":28000,"skipped_slots":2675,"full_poh_verified":true,"terminal":refs["terminal"],"archive":archive,"manifest":manifest,"publication_authorized":false});
        let mut c = json!({"normalization_authorized":false,"original_unit_succeeded":false,"full_poh_invocation":VERIFIER,"overlap_invocation":"e20f7c36408148048816956df0ca4781","positions":30675,"blocks":28000,"skipped_slots":2675,"full_poh_verified":true,"terminal":refs["terminal"],"archive":archive,"manifest":manifest,"full_poh":refs["full_poh"],"strict_overlap":refs["strict_overlap"],"strict_overlap_verified":true,"overlap_positions":22465,"publication_authorized":false});
        let mut d = json!({"normalization_authorized":false,"original_unit_succeeded":false,"full_poh_invocation":VERIFIER,"overlap_invocation":"e20f7c36408148048816956df0ca4781","completion":refs["completion"],"overlap_unit_succeeded":true,"recovery_cgroup_gone":true,"guarded_producer_closed":true,"pid1_success_cursor":"synthetic-cursor","publication_authorized":false});
        let mut a = json!({"schema":"foundation-epoch231-99950049-recovery-acceptance-v1","normalization_authorized":false,"original_unit_succeeded":false,"full_poh_invocation":VERIFIER,"overlap_invocation":"e20f7c36408148048816956df0ca4781","full_poh_verified":true,"strict_overlap_verified":true,"positions":30675,"overlap_positions":22465,"completion":refs["completion"],"recovery_drain":refs["recovery_drain"],"full_poh":refs["full_poh"],"strict_overlap":refs["strict_overlap"],"publication_authorized":false});
        c["producer_invocation"] = json!(PRODUCER);
        c["verified"] = json!(true);
        c["checkpoints"] = json!([earlier, middle, later, seam()]);
        d["full_poh"] = refs["full_poh"].clone();
        d["strict_overlap"] = refs["strict_overlap"].clone();
        d["verifier_drained"] = json!(true);
        a["terminal"] = refs["terminal"].clone();
        let o = json!({"strict_overlap_accepted":true,"epoch":231,"first_slot":FIRST,"last_slot":99941839,"positions":22465,"blocks":20700,"skipped_slots":1765,"successor":refs["terminal"],"successor_full_poh":refs["full_poh"],"successor_invocation":PRODUCER,"successor_archive":archive,"raw_write_start":118278697028u64,"raw_write_end_exclusive":118351150055u64,"publication_authorized":false});
        (
            p,
            BTreeMap::from([
                ("terminal".into(), t),
                ("full_poh".into(), f),
                ("completion".into(), c),
                ("recovery_drain".into(), d),
                ("composite".into(), a),
                ("strict_overlap".into(), o),
            ]),
        )
    }

    #[test]
    fn composite_requires_distinct_recovery_without_rewriting_failed_unit() {
        let (p, m) = closure_fixture();
        closure(&p, &m).unwrap();
        for key in ["composite", "completion", "recovery_drain"] {
            for (field, value) in [
                ("original_unit_succeeded", json!(true)),
                ("full_poh_invocation", Value::Null),
                ("overlap_invocation", json!(VERIFIER)),
            ] {
                let mut bad = m.clone();
                bad.get_mut(key).unwrap()[field] = value;
                assert!(closure(&p, &bad).is_err(), "{key}:{field}");
            }
        }
        for key in m.keys() {
            let mut bad = m.clone();
            bad.remove(key);
            assert!(closure(&p, &bad).is_err(), "missing {key}");
        }
    }

    #[test]
    fn composite_rejects_wrong_links_coverage_cursor_and_live_owner() {
        let (p, m) = closure_fixture();
        for (key, pointer, value) in [
            ("composite", "/full_poh/sha256", json!("foreign")),
            ("composite", "/terminal/sha256", json!("foreign")),
            ("completion", "/producer_invocation", json!(VERIFIER)),
            ("completion", "/verified", json!(false)),
            ("completion", "/checkpoints/3/write_count", json!(0)),
            ("recovery_drain", "/full_poh/sha256", json!("foreign")),
            ("recovery_drain", "/verifier_drained", json!(false)),
            ("completion", "/strict_overlap/sha256", json!("foreign")),
            ("recovery_drain", "/completion/sha256", json!("foreign")),
            ("recovery_drain", "/recovery_cgroup_gone", json!(false)),
            ("recovery_drain", "/pid1_success_cursor", json!("")),
            ("full_poh", "/verifier_invocation", Value::Null),
            ("full_poh", "/positions", json!(22465)),
            ("full_poh", "/archive/identity/inode", json!(99)),
            ("strict_overlap", "/positions", json!(30675)),
            (
                "strict_overlap",
                "/raw_write_end_exclusive",
                json!(118376056735u64),
            ),
            ("terminal", "/producer/ControlPID", json!("42")),
            ("terminal", "/guard/MainPID", json!("42")),
            (
                "terminal",
                "/private_output/terminal_checkpoint/next_write_version",
                json!(118351150055u64),
            ),
            (
                "terminal",
                "/private_output/terminal_checkpoint/write_count",
                json!(0),
            ),
        ] {
            let mut bad = m.clone();
            *bad.get_mut(key).unwrap().pointer_mut(pointer).unwrap() = value;
            assert!(closure(&p, &bad).is_err(), "{key}:{pointer}");
        }
    }

    #[test]
    #[ignore = "Requires the exact retained root-accepted metadata; no payload reads"]
    fn actual_root_composite_and_held_identities_match() {
        let path = Path::new(
            "/home/ubuntu/.jetstreamer-private/231-successor-v999-evidence-dec12/source-inputs.json",
        );
        let mut inputs = Inputs::default();
        let p = inputs
            .json(&json!({"path":path,"sha256":PACKET_SHA}))
            .unwrap();
        let mut m = BTreeMap::new();
        for key in [
            "terminal",
            "full_poh",
            "completion",
            "recovery_drain",
            "composite",
            "strict_overlap",
            "custody",
        ] {
            m.insert(key.into(), inputs.json(&p["metadata"][key]).unwrap());
        }
        closure(&p, &m).unwrap();
        let before = held(&p, &m).unwrap();
        inputs.recheck().unwrap();
        assert_eq!(held(&p, &m).unwrap(), before);
    }
}
