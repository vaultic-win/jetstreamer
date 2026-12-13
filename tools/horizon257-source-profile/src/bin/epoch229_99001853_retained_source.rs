//! Retained 98,978,468 bootstrap to 99,001,853. Verify all three finalized segments.
//! Recheck the signed predecessor lineage before consulting the compact slot index.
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
const PRIOR: u64 = 98_986_209;
const SEAM: u64 = 98_994_104;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 99_001_853;
const PACKET_SHA: &str = "bc6ace5cfa572fce3dc380b34eda0140058a9f24a0b0fda915d0303f45e0251b";
const PRODUCER: &str = "4e443ceac5174d4c891b2501ceae5f84";
const VERIFIER: &str = "108ccdc5787343da9f968ada1337cbb8";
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
fn prior() -> Value {
    json!({"accounts_hash":"GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW","bank_hash":"HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp","capitalization":505326587914831982u64,"last_blockhash":"7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ","next_write_version":114850359924u64,"slot":PRIOR,"slot_complete":true,"tick_height":6335117440u64,"transaction_count":30458084060u64,"write_count":187})
}
fn cold() -> Value {
    json!({"accounts_hash":"45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU","bank_hash":"5jeraB8mDeYYYVp33DGUBWMMpqQEWvDfuH8b25be6Gp7","capitalization":505326609708191865u64,"last_blockhash":"Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ","next_write_version":114826385320u64,"slot":BOOT,"slot_complete":true,"tick_height":6334622016u64,"transaction_count":30450432023u64,"write_count":0})
}
const BINDING_SHA: &str = "9678503af08820e08201078a9adde23642f1648de506ac94b54c773c72fd831d";
const STRICT: &str = "b04c4ec5093448b9a0eb6862a26a7250";
const GUARD: &str = "81a804f0c5854ecbb4b735f7aaf5f8d0";
const WORKER: &str = "ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f";
const NODE: &str = "e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27";
const SITES: [u64; 6] = [98979572, 98981869, 98984299, 98985338, 98989414, 98989675];
const NEW_BLOCKS: usize = 7300;
const TERMINAL_HASH: &str = "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh";
const TERMINAL_ACCOUNTS: &str = "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz";
const URL: &str = "https://api.mainnet-beta.solana.com";
fn seam() -> Value {
    json!({"accounts_hash":"EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy","bank_hash":"5NoZrt3kFiHrzChWqkahDGUwttFa215NZepXcAgZPw5a","capitalization":505326565343253045u64,"last_blockhash":"Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW","next_write_version":114874997569u64,"slot":SEAM,"slot_complete":true,"tick_height":6335622720u64,"transaction_count":30466012075u64,"write_count":881})
}

fn after_exit(t: &Value) -> Result<()> {
    let p = &t["producer"];
    let g = &t["guard"];
    ensure!(
        t["guard_drained"] == true
            && t["producer_drained"] == true
            && t["failure"] == Value::Null
            && t.get("failure").is_some(),
        "unclosed replay"
    );
    for u in [p, g] {
        ensure!(
            u["MainPID"] == "0"
                && u["ControlPID"] == "0"
                && u["ControlGroup"] == ""
                && u["Job"] == "",
            "undrained unit"
        );
    }
    ensure!(
        p["InvocationID"] == PRODUCER
            && p["Result"] == "success"
            && p["ExecMainStatus"] == "0"
            && p["ActiveState"] == "inactive"
            && p["Id"] == t["unit"],
        "producer exit"
    );
    ensure!(
        g["InvocationID"] == GUARD
            && g["ActiveState"] == "failed"
            && g["Result"] == "exit-code"
            && g["ExecMainStatus"] == "1"
            && g["Id"] == "horizon-229-98994104-bank98989675-disk-protective-v1.service",
        "postexit guard failure must be retained"
    );
    let end = text(p, "ExecMainExitTimestampMonotonic")?.parse::<u64>()?;
    let start = text(g, "ExecMainStartTimestampMonotonic")?.parse::<u64>()?;
    ensure!(end > 0 && start > end, "guard chronology");
    Ok(())
}
fn signed_sites(t: &Value) -> Result<()> {
    let out = &t["private_output"];
    let ce = &out["causal_229_evidence"];
    let mut seen = Vec::<u64>::new();
    for (i, k) in ["", "later", "third", "fourth", "fifth", "sixth"]
        .iter()
        .enumerate()
    {
        let site = SITES[i];
        let e = if i == 0 {
            ce
        } else {
            &ce[format!("{k}_causal_discriminator")]
        };
        ensure!(
            e["worker_sha256"] == WORKER
                && e["worker_pid"] == ce["worker_pid"]
                && e["publication_authorized"] == false,
            "causal worker or publication at {site}"
        );
        let banks = e["banks"].as_array().context("causal Banks")?;
        let last = banks.last().context("missing causal Bank")?;
        ensure!(
            last["slot"] == site
                && text(last, "bank_hash")? != text(e, "stock_after_one_leaf_reinsertion")?,
            "causal leaf discriminator at {site}"
        );
        if i == 0 {
            let tx = &e["archive_witnesses"]["transactions"];
            ensure!(
                tx[0][0] == site
                    && tx[0][1] == 1060
                    && tx[0][4] == true
                    && tx[1][0] == site + 1
                    && tx[1][1] == 38
                    && tx[1][4] == true,
                "initial signed pair"
            );
        } else {
            ensure!(
                e["producer_invocation_id"] == PRODUCER
                    && e["preserved_prior_causal_slots"] == json!(seen),
                "causal continuity at {site}"
            );
            let tx = &e["signed_archive_witnesses"];
            ensure!(
                tx["archive_identity"] == out["archive"]["identity"],
                "causal archive identity"
            );
            for (which, n, ordinal) in [
                ("token", site, [0, 116, 267, 481, 97, 469][i]),
                ("vote", site + 1, [0, 151, 1, 272, 342, 0][i]),
            ] {
                let wire = &tx[which];
                ensure!(
                    wire["slot"] == n
                        && wire["status"] == "success"
                        && wire["block_transaction_index"] == ordinal
                        && text(wire, "wire_sha256")?.len() == 64
                        && !text(wire, "signature")?.is_empty(),
                    "signed {which} at {n}"
                );
            }
        }
        for bank in banks {
            seen.push(number(bank, "slot")?);
        }
    }
    Ok(())
}
fn strict(refs: &Value, d: &Value) -> Result<()> {
    let p = &d["plan"];
    let l = &d["strict"];
    let b = &d["accepted"];
    let o = &d["output"];
    ensure!(
        p["strict_overlap_required"] == true
            && p["history_exception_allowed"] == false
            && p["source"] == refs["source"]
            && p["collector"] == d["watcher"]["artifact"],
        "comparator policy"
    );
    for k in ["registration", "terminal", "completion", "drain"] {
        ensure!(p[k] == refs[k], "strict plan {k}");
    }
    ensure!(
        l["plan"] == refs["plan"]
            && l["owner"]["InvocationID"] == STRICT
            && l["boot"] == d["terminal"]["boot_id"]
            && l["owner"]["Id"] == "foundation-229-98994104-bank98989675-strict-prefix-v1.service",
        "strict launch"
    );
    ensure!(
        b["launch"] == refs["strict"]
            && b["output"] == refs["output"]
            && b["result"] == *o
            && b["strict_overlap_verified"] == true
            && !text(b, "pid1_success_cursor")?.is_empty(),
        "strict drain"
    );
    ensure!(
        o["schema"] == "foundation-229-98994104-bank98989675-strict-prefix-completion-v1"
            && o["epoch"] == 229
            && o["strict_overlap_accepted"] == true
            && o["normalized_history_accepted"] == false
            && o["successor_invocation"] == PRODUCER
            && o["plan"] == refs["plan"]
            && o["source"] == refs["source"]
            && o["normalized_sha256"]
                == "e82bb1050d325be07ade6958a622df5093c1b95e0b1114e7fb7bcbe028895543",
        "strict acceptance or domain"
    );
    for (dst, src) in [
        ("successor", "terminal"),
        ("successor_registration", "registration"),
        ("successor_full_poh", "completion"),
        ("successor_drain", "drain"),
    ] {
        ensure!(o[dst] == refs[src], "strict successor {src}");
    }
    for (dst, src) in [
        ("predecessor", "terminal"),
        ("predecessor_full_poh", "completion"),
        ("predecessor_drain", "drain"),
    ] {
        ensure!(
            o[dst] == d["source"]["closed_predecessor"][src],
            "strict predecessor {src}"
        );
    }
    ensure!(
        o["first_slot"] == FIRST
            && o["last_slot"] == PRIOR
            && o["positions"] == 7741
            && o["blocks"] == 7200
            && o["skips"] == 541
            && o["raw_write_start"] == cold()["next_write_version"]
            && o["raw_write_end_exclusive"] == prior()["next_write_version"],
        "prior strict raw prefix"
    );
    checkpoint(&o["checkpoint"], &prior())?;
    Ok(())
}
fn closure(refs: &Value, d: &Value) -> Result<()> {
    let r = &d["registration"];
    let w = &d["watcher"];
    let s = &d["scope"];
    let a = &d["admission"];
    let dispatch = &d["dispatch"];
    let l = &d["launch"];
    let t = &d["terminal"];
    let c = &d["completion"];
    let v = &d["drain"];
    for k in [
        "terminal",
        "scope",
        "admission",
        "dispatch",
        "watcher",
        "installation",
        "completion",
        "drain",
        "plan",
        "strict",
        "accepted",
        "output",
    ] {
        ensure!(d[k]["publication_authorized"] == false, "non-private {k}");
    }
    ensure!(
        r["invocation_id"] == PRODUCER
            && r["epoch"] == 229
            && r["profile"] == refs["profile"]
            && r["terminal_slot"] == SEAM
            && r["bootstrap_slot"] == BOOT
            && r["unit"] == t["unit"]
            && w["registration"] == refs["registration"]
            && w["watcher"]["InvocationID"] == "03e90d0f15134d5db347af036dba49d9"
            && d["installation"]["watcher"] == refs["watcher"]
            && d["installation"]["automatic_full_poh_installed"] == true,
        "producer or watcher"
    );
    ensure!(
        t["schema"] == "foundation-epoch229-98994104-bank98989675-disk-terminal-v1"
            && t["state"] == "checkpoint-verified"
            && t["epoch"] == 229
            && t["launch"] == refs["registration"]
            && t["invocation_id"] == PRODUCER
            && t["first_recorded_slot"] == FIRST
            && t["first_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 15636
            && t["warmup_positions"] == 0
            && t["private_output"]["native_manifest_complete_verified"] == true,
        "terminal scope"
    );
    after_exit(t)?;
    signed_sites(t)?;
    checkpoint(&t["private_output"]["bootstrap_checkpoint"], &cold())?;
    checkpoint(&t["private_output"]["terminal_checkpoint"], &seam())?;
    ensure!(
        s["guarded_replay_profile"] == refs["profile"]
            && dispatch["scope"] == refs["scope"]
            && dispatch["owner"]["InvocationID"] == "110b41afbc3f4532961d9113b5098531"
            && a["dispatch"] == refs["dispatch"]
            && a["closure"] == dispatch["closure"]
            && a["terminal"] == refs["terminal"]
            && a["scope"] == refs["scope"]
            && a["actor"] == s["actor"]
            && a["verifier"] == s["reader"]
            && l["admission"] == refs["admission"]
            && l["terminal"] == refs["terminal"]
            && l["owner"]["InvocationID"] == VERIFIER,
        "verification launch"
    );
    for k in ["terminal", "registration", "watcher"] {
        ensure!(dispatch["closure"][k] == refs[k], "closure {k}");
    }
    ensure!(
        c["terminal"] == refs["terminal"]
            && c["launch"] == refs["launch"]
            && c["reader"] == s["reader"]
            && c["producer_invocation"] == PRODUCER
            && iid(&c["verifier_invocation"])
            && c["verifier_invocation"] == VERIFIER
            && c["full_poh_verified"] == true
            && c["positions"] == 15636
            && c["blocks"] == 14500
            && c["skipped_slots"] == 1136,
        "full independent PoH"
    );
    ensure!(
        v["completion"] == refs["completion"]
            && v["launch"] == refs["launch"]
            && v["verifier_invocation"] == VERIFIER
            && v["guarded_producer_closed"] == true
            && !text(v, "pid1_success_cursor")?.is_empty(),
        "full PoH drain"
    );
    for k in ["archive", "manifest"] {
        ensure!(
            c[k] == t["private_output"][k] && text(&c[k], "sha256")?.len() == 64,
            "output identity"
        );
    }
    ensure!(
        c["archive"]["identity"]["bytes"] == 4_761_982_125u64,
        "archive size"
    );
    strict(refs, d)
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
        if first == NEW_FIRST {
            ensure!(
                p["request"]["jsonrpc"] == "2.0"
                    && inputs.json(&p["request_ref"])? == p["request"]
                    && p["request"]["id"]
                        == format!("foundation229-next-blocks-{low}-{}", (low + 255).min(last)),
                "new page request"
            );
        }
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
fn terminal_metadata(g: &Value) -> Result<Value> {
    let bucket = "mainnet-beta-ledger-us-ny5";
    let name = format!("98928278/hourly/snapshot-{LAST}-{TERMINAL_ACCOUNTS}.tar.zst");
    let generation = "1633247237292305";
    let row = json!({"bucket":bucket,"name":name,"generation":generation,"size":10239022235u64,
  "etag":"CJGCo4vgrfMCEAE=", "md5":"dqDkwPNWG9uo8omAqno8rw==","crc32c":"J0PiRQ=="});
    ensure!(
        g["observed"] == row
            && g["expected"] == row
            && g["matched"] == true
            && g["metadata_only"] == true
            && g["url"] == format!("gs://{bucket}/{name}#{generation}")
            && g["prior"]["sha256"]
                == "53598bcbb0685e3c660c107816f5822370b41bbef52c7459c033acdd6c514b36",
        "fresh pinned GCS object identity"
    );
    Ok(row)
}

fn packet_fields(p: &Value) -> Result<()> {
    ensure!(
        p["schema"] == "foundation-229-99001853-retained-source-inputs-v1"
            && p["epoch"] == 229
            && p["bootstrap"] == BOOT
            && p["first"] == FIRST
            && p["recorded_first"] == NEW_FIRST
            && p["last"] == LAST
            && p["positions"] == LAST - BOOT
            && p["blocks"] == 21800
            && p["skips"] == 1585,
        "full scope"
    );
    ensure!(
        p["overlap"]
            == json!({"first":FIRST,"last":SEAM,"positions":15636,"blocks":14500,"skips":1136,
    "raw_write_start":cold()["next_write_version"],"raw_write_end_exclusive":seam()["next_write_version"],
    "strict_comparison_required":true,"all_ten_checkpoint_fields_required":true,"history_exception_allowed":false})
            && p["new_segment"]
                == json!({"first":NEW_FIRST,"last":LAST,"positions":7749,"blocks":NEW_BLOCKS,"skips":449}),
        "strict and new scopes"
    );
    ensure!(
        p["causal_repairs_preserved"] == json!(SITES)
            && p["required_signed_repair_count"] == 21
            && p["terminal_accounts_hash"] == TERMINAL_ACCOUNTS
            && p["terminal_blockhash"] == TERMINAL_HASH,
        "causal or endpoint identity"
    );
    for k in [
        "archive_payload_read",
        "snapshot_payload_read",
        "production_admitted",
        "publication_authorized",
    ] {
        ensure!(p[k] == false, "unexpected authority: {k}");
    }
    Ok(())
}

fn edges(inputs: &mut Inputs, c: &Value, s: &[u64], old: &Value) -> Result<Value> {
    ensure!(
        s.len() == NEW_BLOCKS
            && s[0] == NEW_FIRST
            && s[s.len() - 1] == LAST
            && s[s.len() - 2] == LAST - 1,
        "endpoints"
    );
    let mut data = json!({});
    for (label, slot) in [
        ("seam", SEAM),
        ("first", s[0]),
        ("parent", s[s.len() - 2]),
        ("last", LAST),
    ] {
        let e = &c["edges"][label];
        let req = json!({"jsonrpc":"2.0","id":format!("foundation229-next-block-{label}-{slot}"),"method":"getBlock",
    "params":[slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]});
        ensure!(
            e["slot"] == slot && e["request"] == req && inputs.json(&e["request_ref"])? == req,
            "edge request {label}"
        );
        let x = inputs.json(&e["response"])?;
        ensure!(
            x["jsonrpc"] == "2.0"
                && x["id"] == req["id"]
                && x.get("error").is_none()
                && x["result"].is_object(),
            "edge RPC"
        );
        data[label] = x["result"].clone();
    }
    ensure!(
        data["seam"] == old["finalized_edges"]["last"]
            && data["seam"]["blockhash"] == seam()["last_blockhash"]
            && data["seam"]["parentSlot"] == SEAM - 1
            && data["seam"]["blockHeight"] == 88646800,
        "seam edge"
    );
    ensure!(
        data["first"]["parentSlot"] == SEAM
            && data["first"]["previousBlockhash"] == data["seam"]["blockhash"]
            && data["first"]["blockHeight"] == 88646801
            && data["first"]["blockhash"] == "FDLDEUZd5daikc5mSMKywwcuw4fsG8tPRKwjEN24537B",
        "first edge"
    );
    ensure!(
        data["last"]["blockhash"] == TERMINAL_HASH
            && data["last"]["parentSlot"] == s[s.len() - 2]
            && data["last"]["previousBlockhash"] == data["parent"]["blockhash"]
            && data["parent"]["parentSlot"] == s[s.len() - 3]
            && data["parent"]["blockHeight"] == 88654099
            && data["last"]["blockHeight"] == 88654100,
        "last edge"
    );
    Ok(data)
}

fn metadata(
    inputs: &mut Inputs,
    packet: &Path,
    closure_file: &Path,
) -> Result<(Value, Value, Value)> {
    let p = inputs.json(&json!({"path":packet,"sha256":PACKET_SHA}))?;
    packet_fields(&p)?;
    ensure!(
        p["closure_binding"] == json!({"path":closure_file,"sha256":BINDING_SHA}),
        "closure reference"
    );
    let binding = inputs.json(&p["closure_binding"])?;
    ensure!(
        binding["schema"] == "foundation-229-99001853-predecessor-closure-v1"
            && binding["epoch"] == 229
            && binding["first"] == FIRST
            && binding["last"] == SEAM
            && binding["producer"] == PRODUCER
            && binding["verifier"] == VERIFIER
            && binding["comparator"] == STRICT
            && binding["postexit_guard_failure"] == GUARD
            && binding["full_positions"] == 15636
            && binding["strict_positions"] == 7741
            && binding["publication_authorized"] == false,
        "closure binding"
    );
    let refs = &binding["refs"];
    let records = refs.as_object().context("closure receipts")?;
    ensure!(records.len() == 16, "closure receipts");
    let mut d = json!({});
    for (name, r) in records {
        d[name.as_str()] = inputs.json(r)?;
    }
    closure(refs, &d)?;
    Ok((p, binding, d))
}

fn qualify(packet: &Path, closure_file: &Path) -> Result<Value> {
    let mut inputs = Inputs::default();
    let (p, binding, d) = metadata(&mut inputs, packet, closure_file)?;
    let refs = &binding["refs"];
    let old = &d["source"];
    let profile = &d["profile"];
    let t = &d["terminal"];
    let c = &d["completion"];
    let q = inputs.json(&p["predecessor_inputs"])?;
    ensure!(
        old["source_inputs"] == p["predecessor_inputs"]
            && profile["finalized_source"] == refs["source"]
            && profile["prior_finalized_source"] == q["old_source"]
            && profile["finalized_census_segments"] == json!([q["old_census"], q["new_census"]])
            && profile["bootstrap_custody"] == q["custody"]
            && profile["bootstrap_bank_witness"] == q["cold_bank"]
            && old["cold_bank"] == q["cold_bank"]
            && old["bootstrap_custody"] == q["custody"],
        "source and custody chain"
    );
    ensure!(
        profile["worker"]["sha256"] == WORKER
            && profile["node"]["sha256"] == NODE
            && profile["source_revision"] == "2c41352a89e42f26d0ee0a344e36763aa760de70"
            && profile["parent_source_revision"] == profile["source_revision"],
        "private worker and parent identity"
    );
    let custody = inputs.json(&q["custody"])?;
    let bank = inputs.json(&q["cold_bank"])?;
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
            "cold consensus {k}"
        );
    }
    let held = held_files(t, &custody)?;
    let first = inputs.json(&q["old_source"])?;
    let previous = inputs.json(&q["compact_prospect"])?;
    ensure!(
        first["compact_slot_index"] == old["compact_index"]
            && previous["compact_index"] == old["compact_index"],
        "retained compact binding"
    );
    let raw = inputs.bytes(&old["compact_index"])?;
    ensure!(
        raw.len() == 15_762_430
            && old["compact_index"]["sha256"]
                == "bafcab83f395901ae90679ca79e30d09c1d6ace25746a143061c2de9fc3697a1",
        "compact digest or size"
    );
    let initial = compact_presence(&raw, FIRST, PRIOR)?;
    let middle = compact_presence(&raw, PRIOR + 1, SEAM)?;
    let new = compact_presence(&raw, NEW_FIRST, LAST)?;
    ensure!(
        initial.len() == 7200
            && middle.len() == 7300
            && new.len() == NEW_BLOCKS
            && first["compact_present_slots"] == json!(initial)
            && previous["new_compact_present_slots"] == json!(middle),
        "compact slot sets"
    );
    let x = inputs.json(&q["old_census"])?;
    let y = inputs.json(&q["new_census"])?;
    let z = inputs.json(&p["new_census"])?;
    ensure!(
        z["schema"] == "foundation-229-99001853-finalized-census-v1"
            && z["source"] == URL
            && z["payload_bytes_read"] == 0
            && z["publication_authorized"] == false
            && z["replay_admitted"] == false,
        "successor RPC origin"
    );
    census(&mut inputs, &x, FIRST, PRIOR, &initial)?;
    census(&mut inputs, &y, PRIOR + 1, SEAM, &middle)?;
    census(&mut inputs, &z, NEW_FIRST, LAST, &new)?;
    let finalized = edges(&mut inputs, &z, &new, old)?;
    let listing = inputs.json(&q["listing"])?;
    let bootstrap = listing_metadata(
        &listing,
        BOOT,
        "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
        "1633247235421525",
        10186258800,
        "OVBIXwo/86HXIAth+YSGHQ==",
        "56YCpA==",
    )?;
    let direct = listing_metadata(
        &listing,
        SEAM,
        "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy",
        "1633247229070471",
        10214443118,
        "kwNfhkoLansi+xwaSjsgng==",
        "GX55/Q==",
    )?;
    ensure!(
        bootstrap == old["snapshot_metadata"]["bootstrap"]
            && direct == old["snapshot_metadata"]["terminal"],
        "retained listing drift"
    );
    let terminal = terminal_metadata(&inputs.json(&p["terminal_metadata"])?)?;
    let mut overlap = p["overlap"].clone();
    overlap["checkpoint"] = seam();
    overlap["comparison_scope"] =
        json!("All 15636 overlap positions with complete record semantics and raw cursors");
    inputs.recheck()?;
    ensure!(held_files(t, &custody)? == held, "final custody changed");
    let mut result = json!({
      "schema":"foundation-229-99001853-retained-source-candidate-v1","epoch":229,"bootstrap_slot":BOOT,
      "first_slot":FIRST,"recorded_first_slot":NEW_FIRST,"last_slot":LAST,"positions":23385,"blocks":21800,"skips":1585,
      "overlap":overlap,"new_segment":p["new_segment"],"source_inputs":{"path":packet,"sha256":PACKET_SHA},
      "closure_binding":p["closure_binding"],"metadata_refs":inputs.refs,"compact_index":old["compact_index"],
      "finalized_census_segments":[q["old_census"],q["new_census"],p["new_census"]],"finalized_edges":finalized,
      "bootstrap_custody":q["custody"],"cold_bank":q["cold_bank"],"held_identities":held,
      "causal_repairs_preserved":SITES,"required_signed_repair_count":21,
      "prior_worker":profile["worker"],"prior_parent":profile["node"],"prior_runtime_must_not_be_reused_unchanged":true
    });
    result["closed_predecessor"] = json!({"terminal":refs["terminal"],"completion":refs["completion"],"drain":refs["drain"],
  "archive":c["archive"],"manifest":c["manifest"],"strict_plan":refs["plan"],"strict_launch":refs["strict"],
  "strict_output":refs["output"],"strict_drain":refs["accepted"],"postexit_guard_failure":t["guard"],"source":refs["source"]});
    result["snapshot_metadata"] = json!({"bootstrap":bootstrap,"direct_alternative":direct,"terminal":terminal,
  "fresh_terminal_metadata_authenticated":true,"terminal_receipt":p["terminal_metadata"],"authority":"NY5 object metadata only. Retained bootstrap is the sole input with custody and a cold Bank witness."});
    result["new_snapshot_payload_bytes"] = json!(0);
    for k in [
        "archive_payload_read",
        "snapshot_payload_read",
        "current_replay_verified",
        "strict_overlap_verified",
        "new_runtime_qualified",
        "replay_admitted",
        "publication_authorized",
    ] {
        result[k] = json!(false);
    }
    Ok(result)
}
fn main() -> Result<()> {
    let a = std::env::args_os().skip(1).collect::<Vec<_>>();
    ensure!(
        a.len() == 4 && a[2].to_str() == Some(BINDING_SHA),
        "usage: epoch229_99001853_retained_source PACKET CLOSURE CLOSURE_SHA NEW_OUTPUT"
    );
    let out = PathBuf::from(&a[3]);
    ensure!(
        out.is_absolute() && !out.exists(),
        "new output path required"
    );
    let result = qualify(Path::new(&a[0]), Path::new(&a[1]))?;
    let mut bytes = serde_json::to_vec_pretty(&result)?;
    bytes.push(b'\n');
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(&out)?;
    f.write_all(&bytes)?;
    f.sync_all()?;
    File::open(out.parent().context("output parent")?)?.sync_all()?;
    println!("{} {}", sha(&bytes), out.display());
    Ok(())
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
        assert_eq!(PRIOR - FIRST + 1, 7741);
        assert_eq!(SEAM - PRIOR, 7895);
        assert_eq!(SEAM - FIRST + 1, 15636);
        assert_eq!(LAST - NEW_FIRST + 1, 7749);
        assert_eq!(LAST - FIRST + 1, 23385);
        assert_eq!(7200 + 7300 + NEW_BLOCKS, 21800);
        assert_eq!(541 + 595 + 449, 1585);
        assert_ne!(cold()["next_write_version"], json!(114805666667u64));
        assert_ne!(prior()["next_write_version"], seam()["next_write_version"]);
    }
    #[test]
    fn preserve_failed_guard_only_after_successful_exit() {
        let p = json!({"MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","InvocationID":PRODUCER,
    "ActiveState":"inactive","Result":"success","ExecMainStatus":"0","Id":"p","ExecMainExitTimestampMonotonic":"3"});
        let g = json!({"MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","InvocationID":GUARD,
    "ActiveState":"failed","Result":"exit-code","ExecMainStatus":"1","ExecMainStartTimestampMonotonic":"4",
    "Id":"horizon-229-98994104-bank98989675-disk-protective-v1.service"});
        let t = json!({"unit":"p","guard":g,"producer":p,"guard_drained":true,"producer_drained":true,"failure":null});
        after_exit(&t).unwrap();
        for (who, key, drift) in [
            ("guard", "ExecMainStartTimestampMonotonic", "3"),
            ("guard", "ExecMainStartTimestampMonotonic", "2"),
            ("guard", "ExecMainStatus", "0"),
            ("guard", "Result", "success"),
            ("guard", "InvocationID", PRODUCER),
            ("producer", "ExecMainStatus", "1"),
            ("producer", "ControlGroup", "x"),
            ("guard", "MainPID", "8"),
        ] {
            let mut b = t.clone();
            b[who][key] = json!(drift);
            assert!(after_exit(&b).is_err());
        }
    }
    #[test]
    fn strict_domain_rejects_wrong_archive_or_raw_history() {
        let refs = json!({"source":"S","registration":"R","terminal":"T","completion":"C","drain":"D","plan":"P","strict":"L","output":"O"});
        let o = json!({"schema":"foundation-229-98994104-bank98989675-strict-prefix-completion-v1","epoch":229,
   "strict_overlap_accepted":true,"normalized_history_accepted":false,"successor_invocation":PRODUCER,"plan":"P","source":"S",
   "normalized_sha256":"e82bb1050d325be07ade6958a622df5093c1b95e0b1114e7fb7bcbe028895543","first_slot":FIRST,"last_slot":PRIOR,
   "positions":7741,"blocks":7200,"skips":541,"raw_write_start":cold()["next_write_version"],"raw_write_end_exclusive":prior()["next_write_version"],
   "checkpoint":prior(),"successor":"T","successor_registration":"R","successor_full_poh":"C","successor_drain":"D",
   "predecessor":"prior","predecessor_full_poh":"old","predecessor_drain":"old_drain"});
        let d = json!({"watcher":{"artifact":"A"},"terminal":{"boot_id":"B"},
   "source":{"closed_predecessor":{"terminal":"prior","completion":"old","drain":"old_drain"}},
   "plan":{"strict_overlap_required":true,"history_exception_allowed":false,"source":"S","collector":"A","registration":"R","terminal":"T","completion":"C","drain":"D"},
   "strict":{"plan":"P","boot":"B","owner":{"InvocationID":STRICT,"Id":"foundation-229-98994104-bank98989675-strict-prefix-v1.service"}},
   "accepted":{"launch":"L","output":"O","result":o,"strict_overlap_verified":true,"pid1_success_cursor":"cursor"},"output":o});
        strict(&refs, &d).unwrap();
        for (k, v) in [
            ("normalized_history_accepted", json!(true)),
            ("positions", json!(15636)),
            ("raw_write_start", json!(114805666667u64)),
            (
                "raw_write_end_exclusive",
                seam()["next_write_version"].clone(),
            ),
            ("successor_full_poh", json!("old")),
            ("successor_drain", Value::Null),
            ("checkpoint", seam()),
        ] {
            let mut b = d.clone();
            b["output"][k] = v.clone();
            b["accepted"]["result"][k] = v;
            assert!(strict(&refs, &b).is_err());
        }
    }
    #[test]
    fn reject_mismatched_gcs_metadata_even_with_matched_flag() {
        let name = format!("98928278/hourly/snapshot-{LAST}-{TERMINAL_ACCOUNTS}.tar.zst");
        let r = json!({"bucket":"mainnet-beta-ledger-us-ny5","name":name,"generation":"1633247237292305","size":10239022235u64,
     "etag":"CJGCo4vgrfMCEAE=","md5":"dqDkwPNWG9uo8omAqno8rw==","crc32c":"J0PiRQ=="});
        let g = json!({"url":format!("gs://mainnet-beta-ledger-us-ny5/{name}#1633247237292305"),"metadata_only":true,"matched":true,
   "prior":{"sha256":"53598bcbb0685e3c660c107816f5822370b41bbef52c7459c033acdd6c514b36"},"expected":r,"observed":r});
        assert_eq!(terminal_metadata(&g).unwrap(), r);
        for k in [
            "bucket",
            "name",
            "generation",
            "size",
            "etag",
            "md5",
            "crc32c",
        ] {
            let mut b = g.clone();
            b["observed"][k] = json!("x");
            b["expected"][k] = json!("x");
            assert!(terminal_metadata(&b).is_err());
        }
    }
    #[test]
    #[ignore = "requires exact private predecessor receipts and authenticated source metadata"]
    fn actual_source_metadata() {
        let root = Path::new(
            "/home/ubuntu/.jetstreamer-private/foundation229-successor-v1018-dec12/scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained_source",
        );
        let mut inputs = Inputs::default();
        let (p, b, d) = metadata(
            &mut inputs,
            &root.join("source-prospect.json"),
            &root.join("closure-binding.json"),
        )
        .unwrap();
        terminal_metadata(&inputs.json(&p["terminal_metadata"]).unwrap()).unwrap();
        let refs = &b["refs"];
        for (who, key, drift) in [
            ("completion", "full_poh_verified", json!(false)),
            ("completion", "positions", json!(7741)),
            ("completion", "verifier_invocation", Value::Null),
            ("drain", "completion", json!({})),
            ("drain", "verifier_invocation", json!(PRODUCER)),
            ("accepted", "strict_overlap_verified", json!(false)),
            ("strict", "plan", Value::Null),
            ("plan", "history_exception_allowed", json!(true)),
            ("terminal", "invocation_id", json!(GUARD)),
        ] {
            let mut bad = d.clone();
            bad[who][key] = drift;
            assert!(closure(refs, &bad).is_err());
        }
        for k in ["later", "third", "fourth", "fifth", "sixth"] {
            let mut bad = d.clone();
            bad["terminal"]["private_output"]["causal_229_evidence"]
                [format!("{k}_causal_discriminator")]["signed_archive_witnesses"]["vote"]["status"] =
                json!("failed");
            assert!(closure(refs, &bad).is_err());
        }
        for k in [
            "new_segment",
            "overlap",
            "causal_repairs_preserved",
            "required_signed_repair_count",
            "terminal_blockhash",
        ] {
            let mut bad = p.clone();
            bad[k] = Value::Null;
            assert!(packet_fields(&bad).is_err());
        }
        inputs.recheck().unwrap();
    }
}
