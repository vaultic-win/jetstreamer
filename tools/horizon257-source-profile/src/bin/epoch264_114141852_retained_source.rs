#![recursion_limit = "512"]
//! Metadata-only source qualification for a retained-bootstrap epoch 264 successor.
//! This grants no runtime, snapshot, strict-overlap or publication authority.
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

const BOOT: u64 = 114_128_536;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 114_135_306;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 114_141_852;
const PACKET_SHA: &str = "f87b565ef7953b3102f7b9eaad7ecedb5ced6aa0c568cf37219cd3ea6cfe2d86";
const PRODUCER: &str = "d0e62b8e4f134aa8bed8fe99b4ca70af";
const VERIFIER: &str = "2f6bd3019e7b4be6b687dc9384fc6d14";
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
        f.read_to_end(&mut b)?;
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
fn seam() -> Value {
    json!({"accounts_hash":"3tqEN2Quk6piSnbj3fdYbr5eMb6RziP5ghp27gy9qHHi","bank_hash":"Ebn8gQP68o8Y8pWzSi8yJZ5Ty1HC8VbgVDkibzqGcfa6","capitalization":512421756803099552u64,"last_blockhash":"3c8GE9nYzyGf825MSDvTwSJsghvnUUThRFrL6ywFRqCc","next_write_version":182977348015u64,"slot":SEAM,"slot_complete":true,"tick_height":7304659648u64,"transaction_count":48718848124u64,"write_count":1533})
}
fn cold() -> Value {
    json!({"accounts_hash":"8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2","bank_hash":"3FrriEngT5vXaDkqs3dB7a9kqW4WE4SKDehSZmAD5JjE","capitalization":512421784524866357u64,"last_blockhash":"77UZQxn3VSBPdcsfPmhML15PjotZcWx9KJzF6w5eMuxG","next_write_version":182944945730u64,"slot":BOOT,"slot_complete":true,"tick_height":7304226368u64,"transaction_count":48709734772u64,"write_count":0})
}
fn closure(p: &Value, t: &Value, c: &Value, d: &Value) -> Result<()> {
    ensure!(
        t["state"] == "checkpoint-verified"
            && t["epoch"] == 264
            && t["first_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 6770,
        "terminal scope"
    );
    ensure!(
        t["invocation_id"] == PRODUCER && c["producer_invocation"] == PRODUCER,
        "producer identity"
    );
    ensure!(
        iid(&c["verifier_invocation"])
            && c["verifier_invocation"] == VERIFIER
            && d["verifier_invocation"] == c["verifier_invocation"],
        "verifier identity"
    );
    ensure!(
        t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0",
        "producer closure"
    );
    ensure!(
        c["terminal"] == p["terminal"]
            && d["completion"] == p["completion"]
            && d["launch"] == c["launch"]
            && !c["launch"].is_null(),
        "closed receipt bindings"
    );
    ensure!(
        c["full_poh_verified"] == true
            && c["positions"] == 6770
            && c["blocks"] == 6300
            && c["skipped_slots"] == 470
            && d["guarded_producer_closed"] == true
            && !text(d, "pid1_success_cursor")?.is_empty(),
        "full PoH or physical drain"
    );
    ensure!(
        c["publication_authorized"] == false
            && d["publication_authorized"] == false
            && t["publication_authorized"] == false,
        "private scope"
    );
    checkpoint(&t["private_output"]["terminal_checkpoint"], &seam())?;
    checkpoint(&t["private_output"]["bootstrap_checkpoint"], &cold())?;
    for k in ["archive", "manifest"] {
        ensure!(
            c[k] == t["private_output"][k] && !c[k]["sha256"].is_null(),
            "output identity cross-binding"
        );
    }
    Ok(())
}

fn held_files(profile: &Value, t: &Value, custody: &Value, packet: &Value) -> Result<Vec<Value>> {
    let bindings = profile["readonly_bindings"]
        .as_array()
        .context("seven held inputs")?;
    ensure!(bindings.len() == 7, "seven exact held bindings required");
    let mut result = Vec::new();
    let mut unique = std::collections::BTreeSet::new();
    for r in bindings {
        let path = Path::new(text(r, "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            path.is_absolute()
                && path.canonicalize()? == path
                && m.is_file()
                && m.nlink() == 1
                && unique.insert(path.to_owned()),
            "input file custody"
        );
        let mut expected = r.clone();
        expected["bytes"] = r["size"].clone();
        same_identity(&identity(&m), &expected)?;
        ensure!(
            r["uid"] == m.uid() && r["gid"] == m.gid() && r["mode"] == m.mode() & 0o7777,
            "input mode/owner changed"
        );
        if r["kind"] == "bootstrap" {
            ensure!(
                text(custody, "path")? == text(r, "path")? && custody["sha256"] == r["sha256"],
                "held bootstrap binding"
            );
            same_identity(&identity(&m), custody)?;
        }
        result.push(json!({"path":path,"fingerprint":fingerprint(&m)}));
    }
    for k in ["archive", "manifest"] {
        let r = &t["private_output"][k];
        let path = Path::new(text(r, "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            path.canonicalize()? == path
                && m.is_file()
                && m.nlink() == 1
                && m.uid() == 1000
                && m.gid() == 1000
                && m.mode() & 0o7777 == 0o600,
            "closed output custody"
        );
        same_identity(&identity(&m), &r["identity"])?;
        result.push(json!({"path":path,"fingerprint":fingerprint(&m)}));
    }
    // Existing executable identities are inherited from the accepted predecessor. No artifact scan.
    for k in ["node", "worker"] {
        let r = &packet["artifacts_stat_only"][k];
        ensure!(r["reference"] == profile[k], "artifact reference changed");
        let path = Path::new(text(&profile[k], "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            path.canonicalize()? == path && m.is_file() && m.nlink() == 1,
            "artifact kind"
        );
        same_identity(&identity(&m), &r["identity"])?;
        ensure!(
            r["identity"]["uid"] == m.uid()
                && r["identity"]["gid"] == m.gid()
                && r["identity"]["mode"] == m.mode() & 0o7777,
            "artifact metadata drift"
        );
        result.push(json!({"path":path,"fingerprint":fingerprint(&m)}));
    }
    Ok(result)
}
fn index_rows(raw: &[u8], first: u64, last: u64, car_bytes: u64) -> Result<(Vec<u64>, u64)> {
    ensure!(
        raw.len() == 432_000 * 12
            && first >= (264 * 432_000)
            && first <= last
            && last < (264 * 432_000) + 432_000,
        "index interval"
    );
    let mut slots = Vec::new();
    let mut total = 0;
    let mut previous_end = None;
    for slot in first..=last {
        let o = (slot - (264 * 432_000)) as usize * 12;
        let offset = u64::from_le_bytes(raw[o..o + 8].try_into()?);
        let len = u32::from_le_bytes(raw[o + 8..o + 12].try_into()?) as u64;
        if len != 0 {
            ensure!(
                offset.checked_add(len).is_some_and(|end| end <= car_bytes),
                "out-of-bounds extent at {slot}"
            );
            if let Some(end) = previous_end {
                ensure!(offset == end, "noncontiguous raw extents at {slot}");
            }
            previous_end = offset.checked_add(len);
            slots.push(slot);
            total += len;
        } else {
            ensure!(offset == 0, "skipped row has a nonzero offset at {slot}");
        }
    }
    Ok((slots, total))
}

fn slots(v: &Value) -> Result<Vec<u64>> {
    v.as_array()
        .context("slot list")?
        .iter()
        .map(|x| x.as_u64().context("noninteger slot"))
        .collect()
}
fn rpc(q: &Value, r: &Value, method: &str, params: Value) -> Result<()> {
    ensure!(
        q["jsonrpc"] == "2.0"
            && q["method"] == method
            && q["params"] == params
            && !q["id"].is_null(),
        "RPC request scope"
    );
    ensure!(
        r["jsonrpc"] == "2.0" && r["id"] == q["id"] && r.get("error").is_none(),
        "RPC response binding"
    );
    Ok(())
}
fn page(q: &Value, r: &Value, low: u64, high: u64) -> Result<Vec<u64>> {
    rpc(
        q,
        r,
        "getBlocks",
        json!([low,high,{"commitment":"finalized"}]),
    )?;
    let a = slots(&r["result"])?;
    ensure!(
        a.iter().all(|x| (low..=high).contains(x)) && a.windows(2).all(|w| w[0] < w[1]),
        "page order/range/duplicates"
    );
    Ok(a)
}
fn listing_name(v: &Value, slot: u64, accounts: &str) -> Result<String> {
    ensure!(
        v["time"] == "2026-12-10T09:59:54.284210+00:00"
            && v["uri"] == "gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-114*",
        "historical listing scope/time"
    );
    let name = format!("snapshot-{slot}-{accounts}.tar.zst");
    let uri = format!("gs://mainnet-beta-ledger-us-ny5/114047032/hourly/{name}");
    let prefix = format!("gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-{slot}-");
    let rows = v["rows"].as_array().context("listing rows")?;
    let matches = rows
        .iter()
        .filter_map(Value::as_str)
        .filter(|s| s.starts_with(&prefix))
        .collect::<Vec<_>>();
    ensure!(
        matches.len() == 1 && matches[0] == uri,
        "missing, duplicate or conflicting snapshot name"
    );
    Ok(name)
}
fn bank_proof(b: &Value) -> Result<()> {
    ensure!(
        b["producer_drained"] == true
            && b["guard_drained"] == true
            && b["publication_authorized"] == false
            && !text(b, "pid1_success_cursor")?.is_empty(),
        "cold Bank closure"
    );
    let r = &b["result"];
    ensure!(
        r["comparison"]["consensus_match"] == true
            && r["comparison"]["differing_consensus_fields"] == json!([])
            && r["replay_entries_processed"] == 0
            && r["publication_authorized"] == false
            && r["invocation_id"] == "e0930740b81b4fe29c17240448504212",
        "exact cold Bank result"
    );
    checkpoint(&r["checkpoint"], &cold())?;
    for k in &CHECKPOINT_KEYS[..8] {
        ensure!(r["reference"][*k] == cold()[*k], "cold Bank consensus {k}");
    }
    ensure!(
        b["cursor_comparison"]["cold_next_write_version"] == 182944945730u64
            && b["cursor_comparison"]["warm_next_write_version"] == 182940829740u64
            && b["cursor_comparison"]["cold_minus_warm"] == 4115990
            && b["cursor_comparison"]["verified_normalized_history"] == false,
        "keep cold and warm cursor evidence distinct"
    );
    Ok(())
}
fn run(packet: &Path, out: &Path) -> Result<()> {
    ensure!(
        out.is_absolute() && !out.exists(),
        "new absolute output required"
    );
    let mut inputs = Inputs::default();
    let pr = json!({"path":packet,"sha256":PACKET_SHA});
    let p = inputs.json(&pr)?;
    ensure!(
        p["schema"] == "foundation-264-114141852-retained-source-inputs-v1"
            && p["epoch"] == 264
            && p["bootstrap"] == BOOT
            && p["first"] == FIRST
            && p["seam"] == SEAM
            && p["new_first"] == NEW_FIRST
            && p["last"] == LAST,
        "packet scope"
    );
    let profile = inputs.json(&p["profile"])?;
    let t = inputs.json(&p["terminal"])?;
    let c = inputs.json(&p["completion"])?;
    let d = inputs.json(&p["drain"])?;
    closure(&p, &t, &c, &d)?;
    ensure!(
        profile["source"] == p["old_source"]
            && profile["bootstrap_custody"] == p["custody"]
            && profile["bootstrap_bank_witness"] == p["cold_bank"]
            && profile["epoch"] == 264
            && profile["bootstrap_slot"] == BOOT,
        "prior runtime bindings"
    );
    ensure!(
        profile["node"]["sha256"]
            == "4e33c2fc4564f08eed5631211527dc6de02ffc492e225806a5df3680df43eef0"
            && profile["worker"]["sha256"]
                == "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486",
        "stock artifact identities"
    );
    let custody = inputs.json(&p["custody"])?;
    ensure!(
        custody["epoch"] == 264
            && custody["slot"] == BOOT
            && custody["generation"] == 1641252998165930u64
            && custody["bytes"] == 15549422023u64
            && custody["sha256"]
                == "a56c59035e28bcc06b0b834ff1cf0d00268de6a03a6d64da91f3a4dfa01f100a"
            && custody["source"] == p["old_source"]
            && custody["single_copy"] == true
            && custody["producer_drained"] == true
            && custody["readback_drained"] == true
            && !text(&custody, "readback_pid1_success")?.is_empty(),
        "exact retained bootstrap custody"
    );
    bank_proof(&inputs.json(&p["cold_bank"])?)?;
    let held = held_files(&profile, &t, &custody, &p)?;
    let old = inputs.json(&p["old_source"])?;
    let new = inputs.json(&p["new_census"])?;
    ensure!(
        old["epoch"] == 264
            && old["first_slot"] == FIRST
            && old["last_slot"] == SEAM
            && old["positions"] == 6770
            && old["finalized_blocks"] == 6300
            && old["skipped_slots"] == 470
            && old["finalized_rpc_census_checked"] == true
            && old["raw_index_census_verified"] == true,
        "accepted prior census"
    );
    ensure!(
        new["epoch"] == 264
            && new["first_slot"] == NEW_FIRST
            && new["last_slot"] == LAST
            && new["blocks"] == 6300
            && new["skips"] == 246
            && new["indexed_bytes"] == 7424156075u64
            && new["raw_index"] == old["raw_index"]
            && new["candidate_sha256"] == p["offline_candidate"]["sha256"],
        "new census binding"
    );
    let raw = inputs.bytes(&old["raw_index"])?;
    ensure!(
        sha(&raw) == "c3f2979e58799fae329aa06e4aa93633f08143299b833bbd90df6b1851395511",
        "raw index digest"
    );
    let (prior_slots, prior_bytes) = index_rows(&raw, FIRST, SEAM, 459422737957)?;
    let (new_slots, new_bytes) = index_rows(&raw, NEW_FIRST, LAST, 459422737957)?;
    let (all_slots, all_bytes) = index_rows(&raw, FIRST, LAST, 459422737957)?;
    ensure!(
        prior_slots.len() == 6300
            && new_slots.len() == 6300
            && all_slots.len() == 12600
            && prior_bytes == 7206820982
            && new_bytes == 7424156075
            && all_bytes == 14630977057
            && old["finalized_slots"] == json!(prior_slots),
        "raw interval census"
    );
    // Re-read the already retained prior page evidence. No new RPC requests.
    let mut prior_rpc = Vec::new();
    for low in (FIRST..=SEAM).step_by(256) {
        let high = (low + 255).min(SEAM);
        let name = format!("slots-{low}-{high}.json");
        let v = inputs.json(&old["source_evidence"][&name])?;
        ensure!(
            v["commitment"] == "finalized" && v["low"] == low && v["high"] == high,
            "prior page scope"
        );
        let ss = slots(&v["slots"])?;
        ensure!(
            ss.iter().all(|x| (low..=high).contains(x)) && ss.windows(2).all(|a| a[0] < a[1]),
            "prior page order"
        );
        prior_rpc.extend(ss);
    }
    ensure!(prior_rpc == prior_slots, "prior RPC/raw mismatch");
    let pages = new["rpc_evidence"].as_array().context("new pages")?;
    ensure!(pages.len() == 29, "26 pages and three edges required");
    for (row, slot) in pages[26..].iter().zip([SEAM, NEW_FIRST, LAST]) {
        ensure!(
            *row == p["edges"][slot.to_string()],
            "edge reference ordering"
        );
    }
    let mut actual = Vec::new();
    for (row, low) in pages.iter().zip((NEW_FIRST..=LAST).step_by(256)) {
        let q = inputs.json(&row["request"])?;
        let r = inputs.json(&row["response"])?;
        actual.extend(page(&q, &r, low, (low + 255).min(LAST))?);
    }
    ensure!(actual == new_slots, "new RPC/raw mismatch");
    let mut edges = BTreeMap::new();
    for slot in [SEAM, NEW_FIRST, LAST] {
        let rr = &p["edges"][slot.to_string()];
        let q = inputs.json(&rr["request"])?;
        let r = inputs.json(&rr["response"])?;
        rpc(
            &q,
            &r,
            "getBlock",
            json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
        )?;
        ensure!(r["result"].is_object(), "missing edge");
        edges.insert(slot.to_string(), r["result"].clone());
    }
    ensure!(
        edges[&SEAM.to_string()] == old["edges"][SEAM.to_string()]
            && edges[&SEAM.to_string()]["blockhash"] == seam()["last_blockhash"]
            && edges[&SEAM.to_string()]["blockHeight"] == 102934000,
        "seam edge"
    );
    ensure!(
        edges[&NEW_FIRST.to_string()]["parentSlot"] == SEAM
            && edges[&NEW_FIRST.to_string()]["previousBlockhash"] == seam()["last_blockhash"]
            && edges[&NEW_FIRST.to_string()]["blockhash"]
                == "EQJvYhTApoyLKJoe4Eq9jmB9GaJV2JEppdnV6vEyeKBQ"
            && edges[&NEW_FIRST.to_string()]["blockHeight"] == 102934001,
        "first edge"
    );
    ensure!(
        edges[&LAST.to_string()]["blockhash"] == "A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM"
            && edges[&LAST.to_string()]["parentSlot"] == 114141851
            && edges[&LAST.to_string()]["blockHeight"] == 102940300,
        "terminal edge"
    );
    let list = inputs.json(&p["listing"])?;
    let linkage = inputs.json(&p["historical_listing_describe_link"])?;
    ensure!(
        linkage["listing_sha256"] == p["listing"]["sha256"] && linkage["metadata_only"] == true,
        "historical listing cross-reference"
    );
    let names = [
        listing_name(&list, BOOT, text(&cold(), "accounts_hash")?)?,
        listing_name(&list, SEAM, text(&seam(), "accounts_hash")?)?,
        listing_name(&list, LAST, "LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd")?,
    ];
    let result = json!({"schema":"foundation-264-114141852-retained-source-candidate-v1","epoch":264,"bootstrap_slot":BOOT,"first_slot":FIRST,"recorded_first_slot":FIRST,"last_slot":LAST,"positions":13316,"blocks":12600,"skips":716,"indexed_bytes":all_bytes,"overlap":{"first":FIRST,"last":SEAM,"positions":6770,"blocks":6300,"skips":470,"checkpoint":seam(),"strict_comparison_required":true,"all_ten_checkpoint_fields_required":true,"raw_write_cursors_must_match":true,"history_exception_allowed":false},"new_segment":{"first":NEW_FIRST,"last":LAST,"positions":6546,"blocks":6300,"skips":246,"indexed_bytes":new_bytes},"source_inputs":pr,"metadata_refs":inputs.refs,"raw_index":old["raw_index"],"finalized_slots":all_slots,"edges":edges,"bootstrap_checkpoint":cold(),"bootstrap_custody":p["custody"],"cold_bank":p["cold_bank"],"closed_predecessor":{"terminal":p["terminal"],"completion":p["completion"],"drain":p["drain"],"archive":c["archive"],"manifest":c["manifest"]},"held_identities":held,"readonly_bindings":profile["readonly_bindings"],"prior_node":profile["node"],"prior_worker":profile["worker"],"checkpoint_names":names,"terminal_accounts_hash":"LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd","terminal_blockhash":"A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM","terminal_generation":null,"terminal_size":null,"terminal_crc32c":null,"terminal_md5":null,"listing_provenance":p["listing_provenance"],"terminal_name_from_historical_listing":true,"fresh_terminal_metadata_authenticated":false,"terminal_object_custody_claimed":false,"new_snapshot_payload_bytes":0,"archive_payload_read":false,"snapshot_payload_read":false,"artifact_payload_read":false,"strict_overlap_verified":false,"new_runtime_qualified":false,"replay_admitted":false,"publication_authorized":false});
    inputs.recheck()?;
    ensure!(
        held_files(&profile, &t, &custody, &p)? == held,
        "held identity drift before write"
    );
    let mut bytes = serde_json::to_vec_pretty(&result)?;
    bytes.push(b'\n');
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(out)?;
    f.write_all(&bytes)?;
    f.sync_all()?;
    File::open(out.parent().context("parent")?)?.sync_all()?;
    println!("{} {}", sha(&bytes), out.display());
    Ok(())
}
fn main() -> Result<()> {
    let a = std::env::args_os().skip(1).collect::<Vec<_>>();
    ensure!(
        a.len() == 2,
        "usage: epoch264_114141852_retained_source INPUTS_JSON NEW_OUTPUT_JSON"
    );
    run(&PathBuf::from(&a[0]), &PathBuf::from(&a[1]))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn checkpoint_rejects_every_missing_or_changed_seam_field() {
        let a = seam();
        checkpoint(&a, &a).unwrap();
        for k in CHECKPOINT_KEYS {
            let mut b = a.clone();
            b.as_object_mut().unwrap().remove(k);
            assert!(checkpoint(&b, &a).is_err());
            b[k] = json!("changed");
            assert!(checkpoint(&b, &a).is_err());
        }
    }
    #[test]
    fn identity_rejects_all_five_drifts_and_absence() {
        let a = json!({"device":1,"inode":2,"bytes":3,"mtime_ns":4,"ctime_ns":5});
        same_identity(&a, &a).unwrap();
        for k in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
            let mut b = a.clone();
            b[k] = json!(999);
            assert!(same_identity(&b, &a).is_err());
            b.as_object_mut().unwrap().remove(k);
            assert!(same_identity(&b, &a).is_err());
        }
    }
    #[test]
    fn verifier_id_rejects_absent_short_uppercase_and_nonhex() {
        assert!(iid(&json!(VERIFIER)));
        for x in [
            Value::Null,
            json!(""),
            json!("a".repeat(31)),
            json!("A".repeat(32)),
            json!("z".repeat(32)),
        ] {
            assert!(!iid(&x));
        }
    }
    #[test]
    fn closure_rejects_foreign_or_partial_receipts() {
        let p =
            json!({"terminal":{"path":"t","sha256":"t"},"completion":{"path":"c","sha256":"c"}});
        let t = json!({"state":"checkpoint-verified","epoch":264,"first_slot":FIRST,"last_slot":SEAM,"recorded_positions":6770,"invocation_id":PRODUCER,"producer_drained":true,"guard_drained":true,"producer":{"Result":"success","ExecMainStatus":"0"},"publication_authorized":false,"private_output":{"terminal_checkpoint":seam(),"bootstrap_checkpoint":cold(),"archive":{"sha256":"a"},"manifest":{"sha256":"m"}}});
        let c = json!({"terminal":p["terminal"],"producer_invocation":PRODUCER,"verifier_invocation":VERIFIER,"launch":{"path":"l","sha256":"l"},"full_poh_verified":true,"positions":6770,"blocks":6300,"skipped_slots":470,"publication_authorized":false,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"]});
        let d = json!({"completion":p["completion"],"launch":c["launch"],"verifier_invocation":VERIFIER,"guarded_producer_closed":true,"pid1_success_cursor":"cursor","publication_authorized":false});
        closure(&p, &t, &c, &d).unwrap();
        for (k, v) in [
            ("full_poh_verified", json!(false)),
            ("positions", json!(6769)),
            ("producer_invocation", json!("a".repeat(32))),
            ("verifier_invocation", Value::Null),
            ("terminal", json!({})),
        ] {
            let mut bad = c.clone();
            bad[k] = v;
            assert!(closure(&p, &t, &bad, &d).is_err());
        }
        let mut bad = d.clone();
        bad["completion"] = json!({});
        assert!(closure(&p, &t, &c, &bad).is_err());
    }
    #[test]
    fn page_rejects_wrong_scope_commitment_id_duplicates_and_order() {
        let q = json!({"jsonrpc":"2.0","id":1,"method":"getBlocks","params":[10,13,{"commitment":"finalized"}]});
        let r = json!({"jsonrpc":"2.0","id":1,"result":[10,12,13]});
        assert_eq!(page(&q, &r, 10, 13).unwrap(), vec![10, 12, 13]);
        for v in [json!([10, 10, 13]), json!([12, 10, 13]), json!([9, 12, 13])] {
            let mut b = r.clone();
            b["result"] = v;
            assert!(page(&q, &b, 10, 13).is_err());
        }
        let mut b = q.clone();
        b["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&b, &r, 10, 13).is_err());
        assert!(page(&q, &r, 11, 13).is_err());
        let mut b = r.clone();
        b["id"] = json!(2);
        assert!(page(&q, &b, 10, 13).is_err());
    }
    #[test]
    fn raw_table_rejects_extent_skip_and_boundary_corruption() {
        let mut b = vec![0u8; 432000 * 12];
        let at = ((FIRST - 264 * 432000) * 12) as usize;
        b[at..at + 8].copy_from_slice(&10u64.to_le_bytes());
        b[at + 8..at + 12].copy_from_slice(&5u32.to_le_bytes());
        assert_eq!(
            index_rows(&b, FIRST, FIRST + 1, 20).unwrap(),
            (vec![FIRST], 5)
        );
        assert!(index_rows(&b, FIRST, FIRST + 1, 14).is_err());
        b[at + 12..at + 20].copy_from_slice(&1u64.to_le_bytes());
        assert!(index_rows(&b, FIRST, FIRST + 1, 20).is_err());
        b[at + 20..at + 24].copy_from_slice(&1u32.to_le_bytes());
        assert!(index_rows(&b, FIRST, FIRST + 1, 20).is_err());
        assert!(index_rows(&b, 0, 1, 20).is_err());
        assert!(index_rows(&b[..100], FIRST, FIRST, 20).is_err());
    }
    #[test]
    fn listing_rejects_conflicts_without_fabricating_object_metadata() {
        let row = "gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-114141852-LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd.tar.zst";
        let v = json!({"time":"2026-12-10T09:59:54.284210+00:00","uri":"gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-114*","rows":[row]});
        let h = "LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd";
        assert!(listing_name(&v, LAST, h).is_ok());
        for rows in [
            json!([]),
            json!([row, row]),
            json!([
                row,
                "gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-114141852-other.tar.zst"
            ]),
        ] {
            let mut b = v.clone();
            b["rows"] = rows;
            assert!(listing_name(&b, LAST, h).is_err());
        }
        assert!(listing_name(&v, LAST, "other").is_err());
    }
    #[test]
    fn count_and_cursor_domains_remain_distinct() {
        assert_eq!(SEAM - FIRST + 1, 6770);
        assert_eq!(LAST - NEW_FIRST + 1, 6546);
        assert_eq!(LAST - FIRST + 1, 13316);
        assert_eq!(6300 + 6300, 12600);
        assert_eq!(470 + 246, 716);
        assert_ne!(cold()["next_write_version"], json!(182940829740u64));
        assert_ne!(seam()["next_write_version"], cold()["next_write_version"]);
    }
}
