//! Verify an original CAR extent before repairing a single missing slot-table row.
use anyhow::{Context, Result, bail, ensure};
use serde_cbor::Value as Cbor;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};
const SLOT: u64 = 99_661_337;
const FIRST: u64 = 99_657_574;
const LAST: u64 = 99_665_644;
const START: u64 = 241_812_082_048;
const BLOCK_START: u64 = 241_813_645_302;
const END: u64 = 241_813_724_041;
const CAR_BYTES: u64 = 346_845_649_691;
const BLOCK_CID: &str = "017112205451240b93fd06030dc4e76afc37604e41edc74159e96f5b5938d7e519d5c701";
const RAW: &str =
    "/home/ubuntu/.jetstreamer-private/epoch230-source-transport.2CDXkBBv/230-slot-ranges.raw";
const RAW_SHA: &str = "85365e2a340ffcf3c6403ed04f022df4abb2c832860077d34eb938a71b775514";
const PROSPECT: &str =
    "/var/lib/jetstreamer/horizon230-99657573-stock-disk-v1/following-source-prospect.json";
const PROSPECT_SHA: &str = "baab369ccfd610684f98b37e544fbb372ee6de043bbc1ac91f3232b5ed122f71";
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn hex(b: &[u8]) -> String {
    b.iter().map(|n| format!("{n:02x}")).collect()
}
fn read(p: &Path, cap: u64) -> Result<Vec<u8>> {
    let mut f = File::open(p)?;
    let info = f.metadata()?;
    let id = |m: std::fs::Metadata| {
        (
            m.dev(),
            m.ino(),
            m.len(),
            m.ctime(),
            m.ctime_nsec(),
            m.mtime(),
            m.mtime_nsec(),
        )
    };
    ensure!(
        p.is_absolute() && p.canonicalize()? == p && info.is_file() && info.len() <= cap,
        "input identity at {}",
        p.display()
    );
    let size = info.len();
    let before = id(info);
    let mut bytes = Vec::new();
    Read::by_ref(&mut f).take(cap + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == size
            && before == id(f.metadata()?)
            && before == id(p.symlink_metadata()?),
        "input changed"
    );
    Ok(bytes)
}
fn save(p: &Path, data: &[u8]) -> Result<()> {
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(p)?;
    f.write_all(data)?;
    f.sync_all()?;
    File::open(p.parent().context("output parent")?)?.sync_all()?;
    Ok(())
}
fn array(v: &Cbor) -> Result<&[Cbor]> {
    if let Cbor::Array(a) = v {
        Ok(a)
    } else {
        bail!("expected CBOR array")
    }
}
fn uint(v: &Cbor) -> Result<u64> {
    if let Cbor::Integer(i) = v {
        Ok((*i).try_into()?)
    } else {
        bail!("expected unsigned integer")
    }
}
fn links(v: &Cbor) -> Result<Vec<Vec<u8>>> {
    array(v)?
        .iter()
        .map(|link| {
            let value = if let Cbor::Tag(42, x) = link {
                x.as_ref()
            } else {
                link
            };
            if let Cbor::Bytes(b) = value {
                ensure!(
                    b.len() == 37 && b[..5] == [0, 1, 0x71, 0x12, 0x20],
                    "invalid CID link"
                );
                Ok(b[1..].to_vec())
            } else {
                bail!("bad DAG-CBOR link")
            }
        })
        .collect()
}
fn decode(body: &[u8]) -> Result<Value> {
    ensure!(
        body.len() as u64 == END - START,
        "incomplete candidate range"
    );
    let mut pos = 0usize;
    let mut entries = BTreeMap::new();
    let mut txs = BTreeSet::new();
    let mut parsed = 0u64;
    let mut kinds = BTreeMap::new();
    let mut result = None;
    while pos < body.len() {
        let off = pos;
        let mut section = 0usize;
        for i in 0..4 {
            let b = *body.get(pos).context("truncated length")?;
            pos += 1;
            section |= usize::from(b & 127) << (i * 7);
            if b & 128 == 0 {
                ensure!(i == 0 || b != 0, "noncanonical section length");
                break;
            }
            ensure!(i < 3, "oversized length");
        }
        ensure!(
            section > 36 && section <= body.len() - pos,
            "section bounds"
        );
        let end = pos + section;
        let cid = &body[pos..pos + 36];
        let payload = &body[pos + 36..end];
        ensure!(
            cid[..4] == [1, 0x71, 0x12, 0x20] && cid[4..] == Sha256::digest(payload)[..],
            "section CID mismatch at {}",
            off
        );
        let node: Cbor = serde_cbor::from_slice(payload)?;
        let row = array(&node)?;
        let kind = uint(row.first().context("node kind")?)?;
        *kinds.entry(kind).or_insert(0u64) += 1;
        parsed += 1;
        match kind {
            0 => {
                ensure!(
                    uint(row.get(3).context("transaction slot")?)? == SLOT,
                    "foreign transaction slot"
                );
                txs.insert(cid.to_vec());
            }
            1 => {
                entries.insert(cid.to_vec(), links(row.get(3).context("entry tx links")?)?);
            }
            2 => {
                ensure!(
                    result.is_none()
                        && end == body.len()
                        && START + off as u64 == BLOCK_START
                        && hex(cid) == BLOCK_CID,
                    "block identity or section boundary"
                );
                let actual = uint(row.get(1).context("block slot")?)?;
                let meta = array(row.get(4).context("block metadata")?)?;
                let parent = uint(meta.first().context("block parent")?)?;
                ensure!(
                    actual == SLOT && parent == SLOT - 2,
                    "decoded slot or parent"
                );
                let block_entries = links(row.get(3).context("entry list")?)?;
                let expected: BTreeSet<_> = block_entries.iter().cloned().collect();
                ensure!(
                    !expected.is_empty() && expected == entries.keys().cloned().collect(),
                    "entry DAG coverage"
                );
                let mut linked_tx = BTreeSet::new();
                let mut transaction_links = 0usize;
                for c in &block_entries {
                    for tx in &entries[c] {
                        linked_tx.insert(tx.clone());
                        transaction_links += 1
                    }
                }
                ensure!(linked_tx == txs, "transaction DAG coverage");
                result = Some(
                    json!({"slot":actual,"parent":parent,"block_cid_hex":hex(cid),"block_section_offset":START+off as u64,"block_section_bytes":end-off,"entry_links":block_entries.len(),"distinct_transaction_cids":txs.len(),"transaction_links":transaction_links,"block_time":meta.get(1).map(uint).transpose()?,"block_height":meta.get(2).map(uint).transpose()?}),
                );
            }
            5 | 6 => {}
            _ => bail!("unexpected node kind {kind} in block extent"),
        }
        pos = end;
    }
    let mut value = result.context("no terminal block")?;
    value["section_count"] = json!(parsed);
    value["section_kinds"] = json!(kinds);
    value["every_section_sha256_verified"] = json!(true);
    Ok(value)
}
fn field(raw: &[u8], slot: u64) -> &[u8] {
    let at = ((slot - 230 * 432_000) as usize) * 12;
    &raw[at..at + 12]
}
fn extent(raw: &[u8], slot: u64) -> (u64, u32) {
    let r = field(raw, slot);
    (
        u64::from_le_bytes(r[..8].try_into().unwrap()),
        u32::from_le_bytes(r[8..].try_into().unwrap()),
    )
}
fn run(dir: &Path) -> Result<()> {
    let transfer = read(&dir.join("car-range-transport.json"), 16 << 10)?;
    ensure!(
        sha(&transfer) == "bdf17d414cbf4c92b80fb970bfca3adf947340cb732d4b2614a43f9a13ae5b35",
        "transport receipt"
    );
    let receipt: Value = serde_json::from_slice(&transfer)?;
    let body = read(&dir.join("car-range.bin"), 2 << 20)?;
    ensure!(
        receipt["body"]["sha256"] == sha(&body)
            && receipt["length"] == body.len()
            && receipt["status"] == 206
            && receipt["car_bytes"] == CAR_BYTES,
        "transport extent binding"
    );
    let verified = decode(&body)?;
    let mut bad = body.to_vec();
    let index = bad.len() - 1;
    bad[index] ^= 1;
    ensure!(
        decode(&bad).is_err() && decode(&body[..index]).is_err(),
        "changed or truncated extent accepted"
    );
    let raw = read(Path::new(RAW), 6 << 20)?;
    ensure!(
        sha(&raw) == RAW_SHA && raw.len() == 432000 * 12,
        "original table identity"
    );
    let (prior, len) = extent(&raw, SLOT - 2);
    ensure!(
        prior + u64::from(len) == START
            && extent(&raw, SLOT) == (0, 0)
            && extent(&raw, SLOT - 1) == (0, 0)
            && extent(&raw, SLOT + 1).0 == END,
        "flanking original rows"
    );
    let offset = ((SLOT - 230 * 432000) * 12) as usize;
    let mut corrected = raw.clone();
    corrected[offset..offset + 8].copy_from_slice(&START.to_le_bytes());
    corrected[offset + 8..offset + 12].copy_from_slice(&((END - START) as u32).to_le_bytes());
    ensure!(
        corrected[..offset] == raw[..offset] && corrected[offset + 12..] == raw[offset + 12..],
        "unrelated row changed"
    );
    let prospect_raw = read(Path::new(PROSPECT), 2 << 20)?;
    ensure!(sha(&prospect_raw) == PROSPECT_SHA, "prospect identity");
    let prospect: Value = serde_json::from_slice(&prospect_raw)?;
    let slots: Vec<u64> = serde_json::from_value(prospect["finalized_slots"].clone())?;
    let mut verified_slots = Vec::new();
    let mut bytes = 0u64;
    let mut previous_end = None;
    for slot in FIRST..=LAST {
        let (start, length) = extent(&corrected, slot);
        if length == 0 {
            continue;
        }
        let e = start
            .checked_add(u64::from(length))
            .context("range overflow")?;
        ensure!(e <= CAR_BYTES, "extent outside CAR at {slot}");
        ensure!(
            previous_end.is_none_or(|last| start >= last),
            "overlapping extents at {slot}"
        );
        previous_end = Some(e);
        verified_slots.push(slot);
        bytes += u64::from(length);
    }
    ensure!(
        verified_slots == slots
            && slots.len() == 7700
            && slots.contains(&SLOT)
            && !slots.contains(&(SLOT - 1))
            && bytes == 6_739_770_052 + (END - START),
        "full corrected census mismatch"
    );
    let corrected_sha = sha(&corrected);
    let evidence = json!({"schema":"foundation-230-slot-99661337-cid-repair-v1","source_prospect":{"path":PROSPECT,"sha256":PROSPECT_SHA},"transport_receipt":{"path":dir.join("car-range-transport.json"),"sha256":sha(&transfer)},"body_sha256":sha(&body),"verified_block":verified,"byte_start_inclusive":START,"byte_end_exclusive":END,"original_table":{"path":RAW,"sha256":RAW_SHA},"corrected_raw_sha256":corrected_sha,"changed_row_count":1,"slot":SLOT,"first_slot":FIRST,"last_slot":LAST,"positions":LAST-FIRST+1,"blocks":slots.len(),"skips":LAST-FIRST+1-slots.len() as u64,"indexed_bytes":bytes,"all_corrected_rows_match_finalized":true,"negative_payload_and_truncation_rejected":true,"production_admitted":false,"publication_authorized":false});
    save(
        &dir.join("230-slot-ranges-repaired-99661337.raw"),
        &corrected,
    )?;
    let mut document = serde_json::to_vec_pretty(&evidence)?;
    document.push(b'\n');
    save(&dir.join("car-gap-proof.json"), &document)?;
    println!("{}", serde_json::to_string(&evidence)?);
    Ok(())
}

const DEST: &str = "/var/lib/jetstreamer/horizon230-99665644-next-source-dec10-v1";
fn bytes(v: &Value) -> Result<Vec<u8>> {
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    Ok(b)
}
fn reference(p: &Path, body: &[u8]) -> Value {
    json!({"path":p,"sha256":sha(body)})
}
fn packet(dir: &Path) -> Result<()> {
    let dest = Path::new(DEST);
    let state = Path::new(PROSPECT).parent().unwrap();
    let capture = read(Path::new(PROSPECT), 2 << 20)?;
    ensure!(sha(&capture) == PROSPECT_SHA, "prospect changed");
    let p: Value = serde_json::from_slice(&capture)?;
    let previous = Path::new(
        "/var/lib/jetstreamer/horizon230-99657573-next-source-dec10-v1/source-proposal.json",
    );
    let prev_raw = read(previous, 2 << 20)?;
    let prior: Value = serde_json::from_slice(&prev_raw)?;
    ensure!(
        p["predecessor_source"] == reference(previous, &prev_raw)
            && sha(&prev_raw) == "0b240535b25b6d92b4470ac6d87b927137937ceec5396b91848c3bd793f8368f",
        "predecessor source"
    );
    let mut members: BTreeMap<String, PathBuf> = BTreeMap::new();
    for (name, file) in [
        ("slot-ranges.raw", "230-slot-ranges-repaired-99661337.raw"),
        ("car-99661337.bin", "car-range.bin"),
        ("car-transport.json", "car-range-transport.json"),
        ("car-proof.json", "car-gap-proof.json"),
        ("source-validator", "source-gap-proof"),
        ("source-validator.rs", "source_gap.rs"),
    ] {
        members.insert(name.to_string(), dir.join(file));
    }
    let bounded = read(&members["car-99661337.bin"], 2 << 20)?;
    let verify = decode(&bounded)?;
    let raw = read(&members["slot-ranges.raw"], 6 << 20)?;
    let old = read(Path::new(RAW), 6 << 20)?;
    let ev = read(&members["car-proof.json"], 32 << 10)?;
    let e: Value = serde_json::from_slice(&ev)?;
    ensure!(
        sha(&old) == RAW_SHA
            && e["verified_block"] == verify
            && e["body_sha256"] == sha(&bounded)
            && e["corrected_raw_sha256"] == sha(&raw),
        "independent CAR/table proof"
    );
    let o = ((SLOT - 230 * 432000) * 12) as usize;
    ensure!(
        raw.len() == old.len()
            && old[..o] == raw[..o]
            && old[o + 12..] == raw[o + 12..]
            && extent(&raw, SLOT) == (START, (END - START) as u32),
        "unexpected changed table bytes"
    );
    let compact = dir.parent().unwrap().join("compact-inspection.stdout");
    let pins = read(&compact, 4096)?;
    ensure!(std::str::from_utf8(&pins)?.lines().any(|l|l==format!("slot={SLOT} cid={BLOCK_CID} block_section_offset={BLOCK_START} block_section_bytes={}",END-BLOCK_START)),"compact diagnostic mismatch");
    members.insert("compact-lookup.txt".into(), compact);
    let mut slots = Vec::new();
    let mut evidence = BTreeMap::new();
    for first in (FIRST..=LAST).step_by(256) {
        let last = (first + 255).min(LAST);
        let name = format!("slots-{first}-{last}.json");
        let path = state.join("following-metadata").join(&name);
        let doc = read(&path, 64 << 10)?;
        let page: Value = serde_json::from_slice(&doc)?;
        ensure!(
            page["commitment"] == "finalized" && page["low"] == first && page["high"] == last,
            "incorrect finalized page interval"
        );
        let values: Vec<u64> = serde_json::from_value(page["slots"].clone())?;
        ensure!(
            values.iter().all(|s| (first..=last).contains(s))
                && values.windows(2).all(|w| w[0] < w[1]),
            "invalid page slots"
        );
        slots.extend(values);
        evidence.insert(name, reference(&path, &doc));
    }
    let mut all = Vec::new();
    let mut indexed_bytes = 0;
    for s in FIRST..=LAST {
        let (off, len) = extent(&raw, s);
        if len > 0 {
            ensure!(
                off.checked_add(u64::from(len))
                    .is_some_and(|v| v <= CAR_BYTES),
                "invalid extent"
            );
            all.push(s);
            indexed_bytes += u64::from(len);
        }
    }
    ensure!(
        all == slots
            && json!(slots) == p["finalized_slots"]
            && slots.len() == 7700
            && indexed_bytes == 6_741_412_045u64
            && e["indexed_bytes"] == indexed_bytes,
        "finalized census mismatch"
    );
    let idx = slots
        .binary_search(&SLOT)
        .map_err(|_| anyhow::anyhow!("missing repaired finalized slot"))?;
    ensure!(
        idx > 0
            && slots[idx - 1] == SLOT - 2
            && slots.get(idx + 1) == Some(&(SLOT + 1))
            && verify["parent"] == slots[idx - 1],
        "true parent against finalized census"
    );
    let mut endpoints = BTreeMap::new();
    let mut names = Vec::new();
    for (label, slot, accounts, generation, size, crc, md5, etag) in [
        (
            "bootstrap",
            FIRST - 1,
            "ABFku71jd9F7tkWVLo6y1y3ydkdX7J3MSuhymRG4x8vd",
            "1633495974977569",
            10_486_035_623u64,
            "XTnCOQ==",
            "1pfydX0GejEecf0lHWsXmQ==",
            "CKHA0tr+tPMCEAE=",
        ),
        (
            "terminal",
            LAST,
            "2RzhQHYnDqtmBU96L9AZWXyqQvueaKanehcNhYZNGJTZ",
            "1633495976349826",
            10_500_982_787,
            "hdbiCw==",
            "UimJtK/62cOGkZ0d5MspMA==",
            "CIKhptv+tPMCEAE=",
        ),
    ] {
        let path = state
            .join("following-metadata")
            .join(format!("{slot}.json"));
        let data = read(&path, 8192)?;
        let desc: Value = serde_json::from_slice(&data)?;
        let bucket = "mainnet-beta-ledger-europe-fr2";
        let name = format!("99359376/hourly/snapshot-{slot}-{accounts}.tar.zst");
        let mut expected = json!({"bucket":bucket,"name":name,"generation":generation,"size":size,"crc32c_hash":crc,"md5_hash":md5,"etag":etag,"storage_url":format!("gs://{bucket}/{name}#{generation}")});
        ensure!(
            expected == desc && p["pinned_metadata"][slot.to_string()] == desc,
            "held authenticated metadata changed"
        );
        expected["slot"] = json!(slot);
        expected["accounts_hash"] = json!(accounts);
        if label == "bootstrap" {
            ensure!(
                prior["input_metadata"]["terminal"] == expected,
                "successor bootstrap continuity"
            );
        }
        endpoints.insert(label.to_owned(), expected);
        names.push(name.split('/').next_back().unwrap().to_owned());
        let file = format!("{label}.json");
        evidence.insert(file.clone(), reference(&dest.join(&file), &data));
        members.insert(file, path);
    }
    let edges = &p["edges"];
    let bootstrap = &edges[(FIRST - 1).to_string()];
    let first = &edges[FIRST.to_string()];
    let last = &edges[LAST.to_string()];
    ensure!(
        bootstrap == &prior["edges"][(FIRST - 1).to_string()]
            && first["parentSlot"] == FIRST - 1
            && first["previousBlockhash"] == bootstrap["blockhash"]
            && last["parentSlot"] == slots[slots.len() - 2]
            && bootstrap["blockHeight"] == 89_268_700
            && first["blockHeight"] == 89_268_701
            && last["blockHeight"] == 89_276_400
            && last["blockhash"] == "5RnP4tgWFkQpNGBH4E6DHgmtuioo7Px8Us4uXdnbrYf2",
        "edge continuity"
    );
    let pkg = dir.join("packet");
    std::fs::create_dir(&pkg)?;
    let checkpoints = format!("{}\n{}\n", names[0], names[1]).into_bytes();
    save(&pkg.join("epoch-hashes.txt"), &checkpoints)?;
    members.insert("epoch-hashes.txt".into(), pkg.join("epoch-hashes.txt"));
    let chk = reference(&dest.join("epoch-hashes.txt"), &checkpoints);
    evidence.insert("epoch-hashes.txt".into(), chk.clone());
    let validator = read(&members["source-validator"], 16 << 20)?;
    let code = read(&members["source-validator.rs"], 256 << 10)?;
    let proof = json!({"schema":"foundation-next-checkpoint-source-proposal-v1","epoch":230,"bootstrap_slot":FIRST-1,"first_slot":FIRST,"last_slot":LAST,"positions":LAST-FIRST+1,"finalized_blocks":slots.len(),"skipped_slots":LAST-FIRST+1-slots.len() as u64,"indexed_bytes":indexed_bytes,"finalized_slots":slots,"raw_index":reference(&dest.join("slot-ranges.raw"),&raw),"original_raw_index":reference(Path::new(RAW),&old),"repaired_slot":SLOT,"original_car_proof":reference(&dest.join("car-proof.json"),&ev),"verified_car_extent":reference(&dest.join("car-99661337.bin"),&bounded),"compact_lookup":reference(&dest.join("compact-lookup.txt"),&pins),"source_evidence":evidence,"checkpoint_names":chk,"prospect":reference(Path::new(PROSPECT),&capture),"previous_source":reference(previous,&prev_raw),"edges":edges,"input_metadata":endpoints,"raw_index_census_verified":true,"raw_index_used_for_runtime":false,"fresh_gcs_metadata_authenticated":true,"pinned_gcs_metadata_identity_checked":true,"finalized_rpc_census_checked":true,"bootstrap_payload_in_custody":false,"payload_bytes_transferred":0,"car_diagnostic_bytes_read":bounded.len(),"predecessor_replay_verified":false,"intake_admitted":false,"replay_admitted":false,"publication_authorized":false,"builder":{"binary":reference(&dest.join("source-validator"),&validator),"source":reference(&dest.join("source-validator.rs"),&code)}});
    let encoded = bytes(&proof)?;
    save(&pkg.join("source-proposal.json"), &encoded)?;
    members.insert(
        "source-proposal.json".into(),
        pkg.join("source-proposal.json"),
    );
    let mut plan = Vec::new();
    for (name, path) in members {
        let d = read(&path, 16 << 20)?;
        plan.push(json!({"name":name,"source":path,"sha256":sha(&d),"mode":if name=="source-validator"{365}else{292}}));
    }
    save(
        &pkg.join("deployment-plan.json"),
        &bytes(
            &json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":DEST,"members":plan}),
        )?,
    )?;
    println!(
        "{}",
        reference(&dest.join("source-proposal.json"), &encoded)
    );
    Ok(())
}
fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let action = args.next().context("mode")?;
    let d = PathBuf::from(args.next().context("private directory")?);
    ensure!(
        args.next().is_none() && d.canonicalize()? == d,
        "invalid private directory"
    );
    if action == "prove" {
        run(&d)
    } else if action == "packet" {
        packet(&d)
    } else {
        bail!("expected prove or packet")
    }
}
