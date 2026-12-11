//! Metadata-only source qualification for a retained-bootstrap epoch 229 successor.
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

const BOOT: u64 = 98_978_468;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 98_986_209;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 98_994_104;
const PACKET_SHA: &str = "7e66611b926e36d053b28b693c948902fdbdca044de6b5a032e82150e871d6f8";
const PRODUCER: &str = "3e8d70912987480bb7e8efec980faea3";
const VERIFIER: &str = "ca3ecd0de9444ed5bb6e1c6055f443b8";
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

#[link(name = "libxxhash.so.0", kind = "dylib", modifiers = "+verbatim")]
unsafe extern "C" {
    fn XXH64(data: *const u8, len: usize, seed: u64) -> u64;
}
fn xxh(b: &[u8]) -> u64 {
    unsafe { XXH64(b.as_ptr(), b.len(), 0) }
}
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
    json!({"accounts_hash":"GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW","bank_hash":"HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp","capitalization":505326587914831982u64,"last_blockhash":"7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ","next_write_version":114850359924u64,"slot":SEAM,"slot_complete":true,"tick_height":6335117440u64,"transaction_count":30458084060u64,"write_count":187})
}
fn cold() -> Value {
    json!({"accounts_hash":"45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU","bank_hash":"5jeraB8mDeYYYVp33DGUBWMMpqQEWvDfuH8b25be6Gp7","capitalization":505326609708191865u64,"last_blockhash":"Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ","next_write_version":114826385320u64,"slot":BOOT,"slot_complete":true,"tick_height":6334622016u64,"transaction_count":30450432023u64,"write_count":0})
}
fn closure(p: &Value, t: &Value, c: &Value, d: &Value) -> Result<()> {
    ensure!(
        t["state"] == "checkpoint-verified"
            && t["epoch"] == 229
            && t["first_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 7741,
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
            && c["positions"] == 7741
            && c["blocks"] == 7200
            && c["skipped_slots"] == 541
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
fn held_files(t: &Value, custody: &Value) -> Result<Vec<Value>> {
    let mut out = Vec::new();
    for kind in ["archive", "manifest"] {
        let r = &t["private_output"][kind];
        let path = Path::new(text(r, "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == 1000
                && m.gid() == 1000
                && m.mode() & 0o7777 == 0o600
                && path.canonicalize()? == path,
            "closed output custody"
        );
        same_identity(&identity(&m), &r["identity"])?;
        out.push(json!({"path":path,"fingerprint":fingerprint(&m)}));
    }
    let r = &custody["file"];
    let path = Path::new(text(r, "path")?);
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == 0
            && m.gid() == 1000
            && m.mode() & 0o7777 == 0o440
            && path.canonicalize()? == path,
        "bootstrap custody"
    );
    let mut expected = r.clone();
    expected["bytes"] = r["size"].clone();
    same_identity(&identity(&m), &expected)?;
    ensure!(
        r["size"] == 10_186_258_800u64
            && r["sha256"] == "6cd5b80906f67f5c81d19859374f3756e517978e52a97dfff77063a4357570eb"
            && custody["generation"] == "1633247235421525"
            && custody["slot"] == BOOT,
        "bootstrap exact identity"
    );
    out.push(json!({"path":path,"fingerprint":fingerprint(&m)}));
    Ok(out)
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
        first >= 229 * 432000 && first <= last && last < 230 * 432000,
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
fn page(p: &Value, r: &Value, low: u64, high: u64) -> Result<Vec<u64>> {
    ensure!(
        p["first"] == low
            && p["last"] == high
            && p["request"]["method"] == "getBlocks"
            && p["request"]["params"] == json!([low,high,{"commitment":"finalized"}]),
        "page scope or commitment"
    );
    ensure!(
        r["jsonrpc"] == "2.0"
            && r["id"] == p["request"]["id"]
            && !r["id"].is_null()
            && r.get("error").is_none(),
        "RPC response binding"
    );
    let s = slots(&r["result"])?;
    ensure!(
        s.iter().all(|n| (low..=high).contains(n))
            && s.windows(2).all(|w| w[0] < w[1])
            && p["count"] == s.len(),
        "page order or count"
    );
    Ok(s)
}
fn census(inputs: &mut Inputs, c: &Value, first: u64, last: u64, expected: &[u64]) -> Result<()> {
    ensure!(
        c["epoch"] == 229
            && c["first"] == first
            && c["last"] == last
            && c["commitment"] == "finalized"
            && c["positions"] == last - first + 1
            && c["produced"] == expected.len()
            && c["skipped"] == last - first + 1 - expected.len() as u64,
        "census totals"
    );
    let ranges = c["ranges"].as_array().context("census ranges")?;
    ensure!(
        ranges.len() == ((last - first + 256) / 256) as usize,
        "missing or duplicate pages"
    );
    let mut actual = Vec::new();
    for (p, low) in ranges.iter().zip((first..=last).step_by(256)) {
        actual.extend(page(
            p,
            &inputs.json(&p["response"])?,
            low,
            (low + 255).min(last),
        )?);
    }
    ensure!(actual == expected, "finalized and compact presence differ");
    Ok(())
}
fn listing_metadata(
    listing: &Value,
    slot: u64,
    accounts: &str,
    generation: &str,
    size: u64,
    md5: &str,
    crc: &str,
) -> Result<Value> {
    let name = format!("98928278/hourly/snapshot-{slot}-{accounts}.tar.zst");
    let rows = listing["items"]
        .as_array()
        .context("listing items")?
        .iter()
        .filter(|r| r["name"] == name)
        .collect::<Vec<_>>();
    ensure!(rows.len() == 1, "missing or duplicate listing checkpoint");
    let r = rows[0];
    ensure!(
        r["generation"] == generation
            && r["size"] == size.to_string()
            && r["md5Hash"] == md5
            && r["crc32c"] == crc,
        "retained listing identity"
    );
    Ok(r.clone())
}
fn run(packet: &Path, out: &Path) -> Result<()> {
    ensure!(
        out.is_absolute() && !out.exists(),
        "new absolute output path required"
    );
    let mut inputs = Inputs::default();
    let packet_ref = json!({"path":packet,"sha256":PACKET_SHA});
    let p = inputs.json(&packet_ref)?;
    ensure!(
        p["schema"] == "foundation-229-98994104-retained-source-inputs-v1"
            && p["epoch"] == 229
            && p["bootstrap"] == BOOT
            && p["first"] == FIRST
            && p["recorded_first"] == NEW_FIRST
            && p["last"] == LAST,
        "input scope"
    );
    ensure!(
        p["causal_repairs_preserved"] == json!([98979572, 98981869, 98984299, 98985338]),
        "preserve causal scopes"
    );
    let profile = inputs.json(&p["profile"])?;
    let t = inputs.json(&p["terminal"])?;
    let c = inputs.json(&p["completion"])?;
    let d = inputs.json(&p["drain"])?;
    closure(&p, &t, &c, &d)?;
    let custody = inputs.json(&p["custody"])?;
    let bank = inputs.json(&p["cold_bank"])?;
    ensure!(
        profile["bootstrap_custody"] == p["custody"]
            && profile["bootstrap_bank_witness"] == p["cold_bank"]
            && profile["finalized_source"] == p["old_source"]
            && profile["finalized_census"] == p["old_census"],
        "profile source and bootstrap bindings"
    );
    ensure!(
        profile["worker"]["sha256"]
            == "331b03bead9584e86cbd3eea6e56ecdc43a5899636d9e9b25c0bfb438877aea8"
            && profile["node"]["sha256"]
                == "74e8bc5758630e50f3500648b4b85530f28837f276e5d043f3edf9b442cef4e5",
        "causal worker/parent identities"
    );
    ensure!(
        bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["comparison"]["differing_consensus_fields"] == json!([])
            && bank["result"]["replay_entries_processed"] == 0,
        "cold Bank proof"
    );
    checkpoint(&bank["result"]["checkpoint"], &cold())?;
    for &k in &CHECKPOINT_KEYS[..8] {
        ensure!(
            bank["result"]["reference"][k] == cold()[k],
            "cold/warm consensus {k}"
        );
    }
    let held = held_files(&t, &custody)?;
    let old = inputs.json(&p["old_source"])?;
    let prospect = inputs.json(&p["compact_prospect"])?;
    let raw = inputs.bytes(&prospect["compact_index"])?;
    ensure!(
        prospect["compact_index"] == old["compact_slot_index"] && raw.len() == 15_762_430,
        "compact source binding"
    );
    let old_slots = compact_presence(&raw, FIRST, SEAM)?;
    let new_slots = compact_presence(&raw, NEW_FIRST, LAST)?;
    ensure!(
        old_slots.len() == 7200
            && new_slots.len() == 7300
            && old["compact_present_slots"] == json!(old_slots)
            && prospect["new_compact_present_slots"] == json!(new_slots),
        "compact known and new segment counts"
    );
    let old_census = inputs.json(&p["old_census"])?;
    census(&mut inputs, &old_census, FIRST, SEAM, &old_slots)?;
    let new_census = inputs.json(&p["new_census"])?;
    census(&mut inputs, &new_census, NEW_FIRST, LAST, &new_slots)?;
    let mut edges = BTreeMap::new();
    for (label, slot) in [("seam", SEAM), ("first", NEW_FIRST), ("last", LAST)] {
        let e = &new_census["edges"][label];
        ensure!(
            e["slot"] == slot
                && e["request"]["method"] == "getBlock"
                && e["request"]["params"]
                    == json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            "edge scope"
        );
        let response = inputs.json(&e["response"])?;
        ensure!(
            response["jsonrpc"] == "2.0"
                && response["id"] == e["request"]["id"]
                && response.get("error").is_none()
                && response["result"].is_object(),
            "edge response"
        );
        edges.insert(label.to_owned(), response["result"].clone());
    }
    ensure!(
        edges["seam"]["blockhash"] == seam()["last_blockhash"]
            && edges["seam"]["parentSlot"] == SEAM - 1
            && edges["seam"]["blockHeight"] == 88639500,
        "seam edge"
    );
    ensure!(
        edges["first"]["parentSlot"] == SEAM
            && edges["first"]["previousBlockhash"] == edges["seam"]["blockhash"]
            && edges["first"]["blockHeight"] == 88639501,
        "first disjoint edge"
    );
    ensure!(
        edges["last"]["blockhash"] == "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW"
            && edges["last"]["parentSlot"] == new_slots[new_slots.len() - 2]
            && edges["last"]["blockHeight"] == 88646800,
        "terminal edge"
    );
    let listing = inputs.json(&p["listing"])?;
    let bootstrap = listing_metadata(
        &listing,
        BOOT,
        "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
        "1633247235421525",
        10_186_258_800,
        "OVBIXwo/86HXIAth+YSGHQ==",
        "56YCpA==",
    )?;
    let direct = listing_metadata(
        &listing,
        SEAM,
        "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
        "1633247219411606",
        10_193_400_560,
        "Abmia1OFUYdyrfbMxF1cHw==",
        "sl6gbQ==",
    )?;
    let terminal = listing_metadata(
        &listing,
        LAST,
        "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy",
        "1633247229070471",
        10_214_443_118,
        "kwNfhkoLansi+xwaSjsgng==",
        "GX55/Q==",
    )?;
    let result = json!({"schema":"foundation-229-98994104-retained-source-candidate-v1","epoch":229,"bootstrap_slot":BOOT,"first_slot":FIRST,"recorded_first_slot":NEW_FIRST,"last_slot":LAST,"positions":15636,"blocks":14500,"skips":1136,"overlap":{"first":FIRST,"last":SEAM,"positions":7741,"blocks":7200,"skips":541,"strict_comparison_required":true,"comparison_scope":"all 7741 overlap positions and complete archive record semantics","checkpoint":seam(),"all_ten_checkpoint_fields_required":true},"new_segment":{"positions":7895,"blocks":7300,"skips":595},"source_inputs":packet_ref,"metadata_refs":inputs.refs,"compact_index":prospect["compact_index"],"finalized_edges":edges,"bootstrap_custody":p["custody"],"cold_bank":p["cold_bank"],"closed_predecessor":{"terminal":p["terminal"],"completion":p["completion"],"drain":p["drain"],"archive":c["archive"],"manifest":c["manifest"]},"held_identities":held,"causal_repairs_preserved":p["causal_repairs_preserved"],"prior_worker":profile["worker"],"prior_parent":profile["node"],"prior_runtime_must_not_be_reused_unchanged":true,"snapshot_metadata":{"bootstrap":bootstrap,"direct_alternative":direct,"terminal":terminal,"authority":"retained historical NY5 listing; exact payload custody authenticates retained bootstrap only","fresh_terminal_metadata_authenticated":false},"new_snapshot_payload_bytes":0,"archive_payload_read":false,"snapshot_payload_read":false,"current_replay_verified":false,"strict_overlap_verified":false,"new_runtime_qualified":false,"replay_admitted":false,"publication_authorized":false});
    // Rebind all receipt bytes and every held inode immediately before the no-clobber write.
    inputs.recheck()?;
    ensure!(
        held_files(&t, &custody)? == held,
        "held identities changed before candidate write"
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
    File::open(out.parent().context("output parent")?)?.sync_all()?;
    println!("{} {}", sha(&bytes), out.display());
    Ok(())
}
fn main() -> Result<()> {
    let a = std::env::args_os().skip(1).collect::<Vec<_>>();
    ensure!(
        a.len() == 2,
        "usage: epoch229_98994104_retained_source INPUTS_JSON NEW_OUTPUT_JSON"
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
    fn pages_reject_wrong_scope_commitment_response_order_and_duplicates() {
        let p = json!({"first":10,"last":13,"count":3,"request":{"method":"getBlocks","id":"page","params":[10,13,{"commitment":"finalized"}]}});
        let r = json!({"jsonrpc":"2.0","id":"page","result":[10,12,13]});
        assert_eq!(page(&p, &r, 10, 13).unwrap(), vec![10, 12, 13]);
        for bad in [
            json!([10, 10, 13]),
            json!([12, 10, 13]),
            json!([9, 12, 13]),
            json!([10, 12]),
        ] {
            let mut b = r.clone();
            b["result"] = bad;
            assert!(page(&p, &b, 10, 13).is_err());
        }
        let mut b = p.clone();
        b["request"]["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&b, &r, 10, 13).is_err());
        assert!(page(&p, &r, 11, 13).is_err());
        let mut b = r.clone();
        b["id"] = json!("foreign");
        assert!(page(&p, &b, 10, 13).is_err());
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
        let t = json!({"state":"checkpoint-verified","epoch":229,"first_slot":FIRST,"last_slot":SEAM,"recorded_positions":7741,"invocation_id":PRODUCER,"producer_drained":true,"guard_drained":true,"producer":{"Result":"success","ExecMainStatus":"0"},"publication_authorized":false,"private_output":{"terminal_checkpoint":seam(),"bootstrap_checkpoint":cold(),"archive":{"sha256":"a"},"manifest":{"sha256":"m"}}});
        let c = json!({"terminal":p["terminal"],"producer_invocation":PRODUCER,"verifier_invocation":VERIFIER,"launch":{"path":"l","sha256":"l"},"full_poh_verified":true,"positions":7741,"blocks":7200,"skipped_slots":541,"publication_authorized":false,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"]});
        let d = json!({"completion":p["completion"],"launch":c["launch"],"verifier_invocation":VERIFIER,"guarded_producer_closed":true,"pid1_success_cursor":"cursor","publication_authorized":false});
        closure(&p, &t, &c, &d).unwrap();
        for (k, v) in [
            ("full_poh_verified", json!(false)),
            ("positions", json!(7740)),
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
    fn compact_rejects_invalid_headers_and_scopes() {
        for bytes in [vec![], vec![0; 25], b"compiszd".to_vec()] {
            assert!(compact_presence(&bytes, FIRST, LAST).is_err());
        }
    }
    #[test]
    fn compact_lookup_reads_the_exact_bucket_and_rejects_out_of_bounds() {
        let mut bytes = vec![0u8; 85];
        bytes[..8].copy_from_slice(b"compiszd");
        bytes[8..12].copy_from_slice(&13u32.to_le_bytes());
        bytes[12..20].copy_from_slice(&36u64.to_le_bytes());
        bytes[20..24].copy_from_slice(&1u32.to_le_bytes());
        bytes[24] = 1;
        bytes[29..33].copy_from_slice(&1u32.to_le_bytes());
        bytes[33] = 8;
        bytes[35..41].copy_from_slice(&41u64.to_le_bytes()[..6]);
        let mut key = [0u8; 40];
        key[32..].copy_from_slice(&FIRST.to_le_bytes());
        bytes[41..49].copy_from_slice(&xxh(&key).to_le_bytes());
        assert_eq!(
            compact_presence(&bytes, FIRST, FIRST + 1).unwrap(),
            vec![FIRST]
        );
        bytes[35..41].copy_from_slice(&100u64.to_le_bytes()[..6]);
        assert!(compact_presence(&bytes, FIRST, FIRST).is_err());
    }
    #[test]
    fn census_rejects_gaps_and_inconsistent_totals_before_reading_pages() {
        let mut inputs = Inputs::default();
        let good = json!({"epoch":229,"first":10,"last":13,"commitment":"finalized","positions":4,"produced":3,"skipped":1,"ranges":[]});
        assert!(census(&mut inputs, &good, 10, 13, &[10, 12, 13]).is_err());
        for key in ["positions", "produced", "skipped", "epoch", "first", "last"] {
            let mut bad = good.clone();
            bad[key] = json!(999);
            assert!(census(&mut inputs, &bad, 10, 13, &[10, 12, 13]).is_err());
        }
    }
    #[test]
    fn count_and_cursor_domains_remain_distinct() {
        assert_eq!(SEAM - FIRST + 1, 7741);
        assert_eq!(LAST - NEW_FIRST + 1, 7895);
        assert_eq!(LAST - FIRST + 1, 15636);
        assert_eq!(7200 + 7300, 14500);
        assert_eq!(541 + 595, 1136);
        assert_ne!(cold()["next_write_version"], json!(114805666667u64));
        assert_ne!(seam()["next_write_version"], cold()["next_write_version"]);
    }
}
