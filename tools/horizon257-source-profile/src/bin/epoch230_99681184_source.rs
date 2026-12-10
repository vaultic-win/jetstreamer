//! Verify the finalized census for the Foundation interval ending at 99,681,184.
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

const FIRST: u64 = 99_673_305;
const LAST: u64 = 99_681_184;
const START: u64 = 230 * 432_000;
const STATE: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-following-99673304-preparation";
const DEST: &str = "/var/lib/jetstreamer/horizon230-99681184-next-source-dec10-v1";
const INDEX: &str =
    "/home/ubuntu/.jetstreamer-private/epoch230-source-transport.2CDXkBBv/230-slot-ranges.raw";
const BOOT_HASH: &str = "9YHP4eDpztXcQ6XxSMxFPy8oJRHMViSatj8hZemybPtw";
const END_HASH: &str = "77V7YqjqZeNFv7YAvZb6e2MAbHuTErKYBc32ACLKTeo6";

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn reference(path: &Path, bytes: &[u8]) -> Value {
    json!({"path":path,"sha256":hash(bytes)})
}
fn read(path: &Path) -> Result<Vec<u8>> {
    let mut f = File::open(path).with_context(|| path.display().to_string())?;
    let identity = |m: &fs::Metadata| {
        (
            m.dev(),
            m.ino(),
            m.len(),
            m.mtime(),
            m.mtime_nsec(),
            m.ctime(),
            m.ctime_nsec(),
        )
    };
    let before = f.metadata()?;
    ensure!(
        path.canonicalize()? == path && before.is_file() && before.len() <= 32 << 20,
        "unexpected source kind, size or path"
    );
    let mut bytes = Vec::new();
    f.read_to_end(&mut bytes)?;
    ensure!(
        identity(&before) == identity(&f.metadata()?)
            && identity(&before) == identity(&fs::symlink_metadata(path)?),
        "source changed during inspection"
    );
    Ok(bytes)
}
fn save(path: &Path, bytes: &[u8]) -> Result<()> {
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .open(path)?;
    f.write_all(bytes)?;
    f.sync_all()?;
    Ok(())
}
fn json_bytes(value: &Value) -> Result<Vec<u8>> {
    let mut b = serde_json::to_vec_pretty(value)?;
    b.push(b'\n');
    Ok(b)
}

fn index_rows(raw: &[u8], first: u64, last: u64, car_bytes: u64) -> Result<(Vec<u64>, u64)> {
    ensure!(
        raw.len() == 432_000 * 12 && first >= START && first <= last && last < START + 432_000,
        "index interval"
    );
    let mut slots = Vec::new();
    let mut total = 0;
    for slot in first..=last {
        let o = (slot - START) as usize * 12;
        let offset = u64::from_le_bytes(raw[o..o + 8].try_into()?);
        let len = u32::from_le_bytes(raw[o + 8..o + 12].try_into()?) as u64;
        if len != 0 {
            ensure!(
                offset.checked_add(len).is_some_and(|end| end <= car_bytes),
                "out-of-bounds extent at {slot}"
            );
            slots.push(slot);
            total += len;
        }
    }
    Ok((slots, total))
}
fn page(p: &Value, low: u64, high: u64) -> Result<Vec<u64>> {
    ensure!(
        p["commitment"] == "finalized" && p["low"] == low && p["high"] == high,
        "RPC range or commitment differs"
    );
    let slots = p["slots"]
        .as_array()
        .context("missing finalized slots")?
        .iter()
        .map(|n| n.as_u64().context("noninteger slot"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        slots.iter().all(|s| (low..=high).contains(s)) && slots.windows(2).all(|a| a[0] < a[1]),
        "invalid finalized slot order"
    );
    Ok(slots)
}
fn metadata(p: &Value, slot: u64) -> Result<Value> {
    let (accounts, generation, size, crc, md5, etag) = match slot {
        s if s == FIRST - 1 => (
            BOOT_HASH,
            "1633495975239384",
            10_507_933_577u64,
            "jKplWw==",
            "XOFv5cFUi0TRb20gt+DRIQ==",
            "CNi94tr+tPMCEAE=",
        ),
        LAST => (
            END_HASH,
            "1633495976457947",
            10_505_608_976u64,
            "wsemVg==",
            "9xUnDOu3Aw/ZSLDTNIJwww==",
            "CNvtrNv+tPMCEAE=",
        ),
        _ => anyhow::bail!("unexpected checkpoint"),
    };
    let bucket = "mainnet-beta-ledger-europe-fr2";
    let name = format!("99359376/hourly/snapshot-{slot}-{accounts}.tar.zst");
    let identity = json!({"bucket":bucket,"name":name,"generation":generation,"size":size,"crc32c_hash":crc,"md5_hash":md5,"etag":etag,"storage_url":format!("gs://{bucket}/{name}#{generation}")});
    for (k, v) in identity.as_object().unwrap() {
        ensure!(p.get(k) == Some(v), "checkpoint {slot} field {k} differs");
    }
    let mut result = identity;
    result["slot"] = json!(slot);
    result["accounts_hash"] = json!(accounts);
    Ok(result)
}

fn run(fresh: &Path, output: &Path) -> Result<()> {
    let state = Path::new(STATE);
    let dest = Path::new(DEST);
    ensure!(
        fresh.is_absolute() && output.is_absolute() && !output.exists(),
        "supply fresh descriptions and a new private output directory"
    );
    let pp = state.join("following-source-prospect.json");
    let prospect = read(&pp)?;
    ensure!(
        hash(&prospect) == "64db570f0f96990ef2576fcd41963a74e95dc5ddb4009d4277971e39a6d8d05f",
        "prospect identity"
    );
    let p: Value = serde_json::from_slice(&prospect)?;
    let mut refs = BTreeMap::new();
    let mut members = BTreeMap::new();
    let mut endpoints = Vec::new();
    let mut names = Vec::new();
    for (label, slot) in [("bootstrap", FIRST - 1), ("terminal", LAST)] {
        let bytes = read(&fresh.join(format!("fresh-{slot}.json")))?;
        let identity = metadata(&serde_json::from_slice(&bytes)?, slot)?;
        ensure!(
            metadata(&p["pinned_metadata"][slot.to_string()], slot)? == identity,
            "prior and current checkpoint differ"
        );
        names.push(
            identity["name"]
                .as_str()
                .unwrap()
                .rsplit('/')
                .next()
                .unwrap()
                .to_owned(),
        );
        let name = format!("{label}.json");
        refs.insert(name.clone(), reference(&dest.join(&name), &bytes));
        members.insert(name, bytes);
        endpoints.push(identity);
    }
    let ip = Path::new(INDEX);
    let raw = read(ip)?;
    ensure!(
        hash(&raw) == "85365e2a340ffcf3c6403ed04f022df4abb2c832860077d34eb938a71b775514",
        "raw index SHA-256"
    );
    let (indexed, nbytes) = index_rows(&raw, FIRST, LAST, 346_845_649_691)?;
    let mut slots = Vec::new();
    for low in (FIRST..=LAST).step_by(256) {
        let high = (low + 255).min(LAST);
        let name = format!("slots-{low}-{high}.json");
        let path = state.join("metadata").join(&name);
        let bytes = read(&path)?;
        slots.extend(page(&serde_json::from_slice(&bytes)?, low, high)?);
        refs.insert(name, reference(&path, &bytes));
    }
    ensure!(
        slots == indexed
            && slots.len() == 7500
            && nbytes == 6_402_069_923
            && p["finalized_slots"] == json!(slots),
        "raw and finalized census differ"
    );
    let old = Path::new(
        "/var/lib/jetstreamer/horizon230-99673304-next-source-dec10-v1/source-proposal.json",
    );
    let old_bytes = read(old)?;
    let previous: Value = serde_json::from_slice(&old_bytes)?;
    ensure!(
        hash(&old_bytes) == "c08365132bc36a9fde0b05734a112d0a287ae96ed840542b0825b05d1c11d138"
            && p["predecessor_source"] == reference(old, &old_bytes)
            && previous["input_metadata"]["terminal"] == endpoints[0],
        "previous checkpoint source binding"
    );
    let edges = &p["edges"];
    let boot = &edges[(FIRST - 1).to_string()];
    let child = &edges[FIRST.to_string()];
    let end = &edges[LAST.to_string()];
    ensure!(
        previous["edges"][(FIRST - 1).to_string()] == *boot
            && child["parentSlot"] == FIRST - 1
            && child["previousBlockhash"] == boot["blockhash"]
            && boot["blockhash"] == "9FmfhTBaom8DWuoF6F9KeU8LMjZaqpGSABkdFMEpicaH"
            && child["blockHeight"] == 89283601
            && end["parentSlot"] == slots[slots.len() - 2]
            && end["blockhash"] == "E3EsRKtj9Wfj4YeABHrixz7nEnB52LGq1AekYxAbmfC2"
            && end["blockHeight"] == 89291100
            && boot["blockHeight"] == 89283600,
        "checkpoint edge continuity"
    );
    let names = format!("{}\n{}\n", names[0], names[1]).into_bytes();
    let checkpoint = reference(&dest.join("epoch-hashes.txt"), &names);
    refs.insert("epoch-hashes.txt".into(), checkpoint.clone());
    members.insert("epoch-hashes.txt".to_owned(), names);
    let exe = std::env::current_exe()?.canonicalize()?;
    let proof = json!({"schema":"foundation-next-checkpoint-source-proposal-v1","epoch":230,"bootstrap_slot":FIRST-1,"first_slot":FIRST,"last_slot":LAST,"positions":LAST-FIRST+1,"finalized_blocks":slots.len(),"skipped_slots":LAST-FIRST+1-slots.len() as u64,"indexed_bytes":nbytes,"finalized_slots":slots,"raw_index":reference(ip,&raw),"source_evidence":refs,"checkpoint_names":checkpoint,"prospect":reference(&pp,&prospect),"previous_source":reference(old,&old_bytes),"edges":edges,"input_metadata":{"bootstrap":endpoints[0],"terminal":endpoints[1]},"raw_index_census_verified":true,"raw_index_used_for_runtime":false,"fresh_gcs_metadata_authenticated":true,"finalized_rpc_census_checked":true,"bootstrap_payload_in_custody":false,"payload_bytes_transferred":0,"intake_admitted":false,"predecessor_replay_verified":false,"replay_admitted":false,"publication_authorized":false,"builder":{"binary":reference(&exe,&read(&exe)?),"compiled_source_sha256":hash(include_bytes!("epoch230_99681184_source.rs")),"cargo_lock_sha256":hash(include_bytes!("../../Cargo.lock"))}});
    members.insert("source-proposal.json".into(), json_bytes(&proof)?);
    fs::create_dir(output)?;
    let mut plan = Vec::new();
    for (name, bytes) in members {
        let path = output.join(&name);
        save(&path, &bytes)?;
        plan.push(json!({"name":name,"source":path,"sha256":hash(&bytes),"mode":292}));
    }
    let plan = json_bytes(
        &json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":DEST,"members":plan}),
    )?;
    save(&output.join("deployment-plan.json"), &plan)?;
    File::open(output)?.sync_all()?;
    println!(
        "{}",
        reference(&output.join("source-proposal.json"), &json_bytes(&proof)?)
    );
    Ok(())
}
fn main() -> Result<()> {
    let args = std::env::args_os()
        .skip(1)
        .map(PathBuf::from)
        .collect::<Vec<_>>();
    ensure!(
        args.len() == 2,
        "usage: epoch230_next_source FRESH_DESCRIPTIONS NEW_OUTPUT_DIRECTORY"
    );
    run(&args[0], &args[1])
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn finalized_pages_reject_wrong_bookends_commitment_and_duplicates() {
        let p = json!({"commitment":"finalized","low":10,"high":12,"slots":[10,12]});
        assert_eq!(page(&p, 10, 12).unwrap(), vec![10, 12]);
        assert!(page(&p, 10, 13).is_err());
        for (key, value) in [
            ("commitment", json!("confirmed")),
            ("slots", json!([10, 10])),
            ("slots", json!([9, 12])),
        ] {
            let mut wrong = p.clone();
            wrong[key] = value;
            assert!(page(&wrong, 10, 12).is_err());
        }
    }
    #[test]
    fn ranges_reject_foreign_and_overflowing_extents() {
        let mut raw = vec![0; 432_000 * 12];
        raw[8..12].copy_from_slice(&5_u32.to_le_bytes());
        assert_eq!(
            index_rows(&raw, START, START + 1, 5).unwrap(),
            (vec![START], 5)
        );
        assert!(index_rows(&raw, START - 1, START, 5).is_err());
        raw[0..8].copy_from_slice(&u64::MAX.to_le_bytes());
        assert!(index_rows(&raw, START, START, 5).is_err());
    }
}
