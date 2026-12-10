//! Verify the finalized census for the Foundation interval ending at 114,135,306.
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

const FIRST: u64 = 114_128_537;
const LAST: u64 = 114_135_306;
const START: u64 = 264 * 432_000;
const STATE: &str = "/var/lib/jetstreamer/horizon264-114128536-standalone-disk-v1";
const DEST: &str = "/var/lib/jetstreamer/horizon264-114135306-next-source-dec10-v1";
const BOOT_HASH: &str = "8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2";
const END_HASH: &str = "3tqEN2Quk6piSnbj3fdYbr5eMb6RziP5ghp27gy9qHHi";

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
    let mut previous_end = None;
    for slot in first..=last {
        let o = (slot - START) as usize * 12;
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
            "1641252998165930",
            15_549_422_023u64,
            "vsZ2GQ==",
            "Dhe6fzL8zcFMvJ/h8PK+OQ==",
            "CKrrxO/flvUCEAE=",
        ),
        LAST => (
            END_HASH,
            "1641252996925313",
            15_585_947_122u64,
            "Zv+y3A==",
            "7UU3VrH6ChfxzwH+G8Lyqg==",
            "CIGP+e7flvUCEAE=",
        ),
        _ => anyhow::bail!("unexpected checkpoint"),
    };
    let bucket = "mainnet-beta-ledger-us-ny5";
    let name = format!("114047032/hourly/snapshot-{slot}-{accounts}.tar.zst");
    let identity = json!({"bucket":bucket,"name":name,"generation":generation,"size":size,"crc32c_hash":crc,"md5_hash":md5,"etag":etag,"storage_url":format!("gs://{bucket}/{name}#{generation}")});
    for (k, v) in identity.as_object().unwrap() {
        ensure!(p.get(k) == Some(v), "checkpoint {slot} field {k} differs");
    }
    let mut result = identity;
    result["slot"] = json!(slot);
    result["accounts_hash"] = json!(accounts);
    Ok(result)
}

fn run(ip: &Path, output: &Path) -> Result<()> {
    let state = Path::new(STATE);
    let dest = Path::new(DEST);
    ensure!(
        ip.is_absolute() && output.is_absolute() && !output.exists(),
        "supply the held raw index and a new private output directory"
    );
    let pp = state.join("following-source-prospect.json");
    let prospect = read(&pp)?;
    ensure!(
        hash(&prospect) == "df33fb908096dac51c46547158c4e960e541ee73f5612c4999c62f0e7adbdd5f",
        "prospect identity"
    );
    let p: Value = serde_json::from_slice(&prospect)?;
    let mut refs = BTreeMap::new();
    let mut members = BTreeMap::new();
    let mut endpoints = Vec::new();
    let mut names = Vec::new();
    for (label, slot) in [("bootstrap", FIRST - 1), ("terminal", LAST)] {
        let bytes = read(
            &state
                .join("following-metadata")
                .join(format!("{slot}.json")),
        )?;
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
    let raw = read(ip)?;
    ensure!(
        hash(&raw) == "c3f2979e58799fae329aa06e4aa93633f08143299b833bbd90df6b1851395511",
        "raw index SHA-256"
    );
    let (indexed, nbytes) = index_rows(&raw, FIRST, LAST, 459_422_737_957)?;
    let mut slots = Vec::new();
    for low in (FIRST..=LAST).step_by(256) {
        let high = (low + 255).min(LAST);
        let name = format!("slots-{low}-{high}.json");
        let path = state.join("following-metadata").join(&name);
        let bytes = read(&path)?;
        slots.extend(page(&serde_json::from_slice(&bytes)?, low, high)?);
        refs.insert(name, reference(&path, &bytes));
    }
    ensure!(
        slots == indexed
            && slots.len() == 6300
            && nbytes == 7_206_820_982
            && p["finalized_slots"] == json!(slots),
        "raw and finalized census differ"
    );
    let old = Path::new(
        "/var/lib/jetstreamer/horizon264-114128536-next-source-dec10-v1/source-proposal.json",
    );
    let old_bytes = read(old)?;
    let previous: Value = serde_json::from_slice(&old_bytes)?;
    ensure!(
        hash(&old_bytes) == "ea0add97da06a99ac679881709c740845d8cc3fb1ceeb6d4fb2f910608f0aad7"
            && p["predecessor_source"] == reference(old, &old_bytes)
            && metadata(&previous["input_metadata"]["terminal"], FIRST - 1)? == endpoints[0]
            && previous["raw_index"] == reference(ip, &raw),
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
            && boot["blockhash"] == "77UZQxn3VSBPdcsfPmhML15PjotZcWx9KJzF6w5eMuxG"
            && child["blockHeight"] == 102_927_701
            && end["parentSlot"] == slots[slots.len() - 2]
            && end["blockhash"] == "3c8GE9nYzyGf825MSDvTwSJsghvnUUThRFrL6ywFRqCc"
            && end["blockHeight"] == 102_934_000
            && boot["blockHeight"] == 102_927_700,
        "checkpoint edge continuity"
    );
    let prior_profile_path = state.join("profile.json");
    let profile_bytes = read(&prior_profile_path)?;
    ensure!(
        hash(&profile_bytes) == "4a6f83dd39037a42af0e0103ebc6f5466a8b610d7941d2d87aaf4b57e16ad79f",
        "prior native profile identity"
    );
    let prior_profile: Value = serde_json::from_slice(&profile_bytes)?;
    let raw_ref = reference(ip, &raw);
    let matching = prior_profile["readonly_bindings"]
        .as_array()
        .context("prior input bindings")?
        .iter()
        .filter(|r| {
            r["kind"] == "raw-slot-range"
                && r["path"] == raw_ref["path"]
                && r["sha256"] == raw_ref["sha256"]
                && r["size"] == raw.len()
        })
        .count();
    ensure!(matching == 1, "prior runtime raw index is different");
    // Source qualification can finish while its predecessor is running. The
    // separate prerequisite handoff binds genuine closure, full PoH and custody.
    ensure!(
        p["schema"] == "foundation-epoch264-following-metadata-and-census-prospect-v1"
            && p["first_slot"] == FIRST
            && p["last_slot"] == LAST
            && p["bootstrap_slot"] == FIRST - 1
            && p["positions"] == LAST - FIRST + 1
            && p["blocks"] == slots.len()
            && p["skips"] == 470
            && child["blockhash"] == "DriNgxdVTBhx29iKuCrwDfvjqdkArcqNj1medXCw1c9D"
            && slots.first() == Some(&FIRST)
            && slots.last() == Some(&LAST),
        "prospect coverage or initial edge differs"
    );
    let names = format!("{}\n{}\n", names[0], names[1]).into_bytes();
    let checkpoint = reference(&dest.join("epoch-hashes.txt"), &names);
    refs.insert("epoch-hashes.txt".into(), checkpoint.clone());
    members.insert("epoch-hashes.txt".to_owned(), names);
    let exe = std::env::current_exe()?.canonicalize()?;
    let source = include_bytes!("epoch264_114135306_source.rs");
    let executable = read(&exe)?;
    let proof = json!({
        "schema": "foundation-next-checkpoint-source-proposal-v1", "epoch": 264,
        "bootstrap_slot": FIRST - 1, "first_slot": FIRST, "last_slot": LAST,
        "positions": LAST - FIRST + 1, "finalized_blocks": slots.len(),
        "skipped_slots": LAST - FIRST + 1 - slots.len() as u64,
        "indexed_bytes": nbytes, "finalized_slots": slots, "edges": edges,
        "raw_index": reference(ip, &raw),
        "raw_index_origin": "https://files.old-faithful.net/264/epoch-264-slot-ranges.raw",
        "raw_index_census_verified": true, "predecessor_runtime_raw_index_matches": true,
        "predecessor_runtime_profile": reference(&prior_profile_path, &profile_bytes),
        "source_evidence": refs, "checkpoint_names": checkpoint, "prospect": reference(&pp, &prospect),
        "previous_source": reference(old, &old_bytes), "predecessor_replay_verified": false,
        "native_predecessor_checkpoint_match": false, "independent_predecessor_poh_bound": false,
        "closed_predecessor_handoff_required": true,
        "input_metadata": {"bootstrap": endpoints[0], "terminal": endpoints[1]},
        "fresh_gcs_metadata_authenticated": true, "gcs_metadata_observed_at": p["utc"],
        "pinned_gcs_metadata_identity_checked": true, "finalized_rpc_census_checked": true,
        "bootstrap_payload_in_custody": false, "payload_bytes_transferred": 0,
        "intake_admitted": false, "replay_admitted": false, "publication_authorized": false,
        "builder": {"binary": reference(&dest.join("source-validator"), &executable),
                   "source": reference(&dest.join("source-validator.rs"), source),
                   "compiled_source_sha256": hash(source),
                   "cargo_lock_sha256": hash(include_bytes!("../../Cargo.lock"))}
    });
    members.insert("source-proposal.json".into(), json_bytes(&proof)?);

    members.insert("source-validator".to_owned(), executable);
    members.insert("source-validator.rs".to_owned(), source.to_vec());
    fs::create_dir(output)?;
    let mut plan = Vec::new();
    for (name, bytes) in members {
        let path = output.join(&name);
        save(&path, &bytes)?;
        plan.push(json!({"name":name,"source":path,"sha256":hash(&bytes),"mode":if name == "source-validator" {365} else {292}}));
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
        "usage: epoch264_114135306_source INDEX_PATH NEW_OUTPUT_DIRECTORY"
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
        raw[12..20].copy_from_slice(&8_u64.to_le_bytes());
        assert!(index_rows(&raw, START, START + 1, 10).is_err());
        raw[20..24].copy_from_slice(&2_u32.to_le_bytes());
        assert!(index_rows(&raw, START, START + 1, 10).is_err());
        raw[12..20].copy_from_slice(&5_u64.to_le_bytes());
        assert_eq!(
            index_rows(&raw, START, START + 1, 7).unwrap(),
            (vec![START, START + 1], 7)
        );
        raw[0..8].copy_from_slice(&u64::MAX.to_le_bytes());
        assert!(index_rows(&raw, START, START, 5).is_err());
    }
}
