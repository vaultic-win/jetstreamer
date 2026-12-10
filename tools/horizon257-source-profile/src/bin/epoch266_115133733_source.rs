//! Verify the finalized census for the Foundation interval ending at 115,133,733.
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

const FIRST: u64 = 115_127_249;
const LAST: u64 = 115_133_733;
const START: u64 = 266 * 432_000;
const STATE: &str = "/var/lib/jetstreamer/horizon266-115127248-recorder-disk-v1";
const DEST: &str = "/var/lib/jetstreamer/horizon266-115133733-next-source-dec10-v1";
const BOOT_HASH: &str = "5tZqhNWEPBdAyW1NTFu41vjCnjJQ9tuEBQ2FvtBXgTt8";
const END_HASH: &str = "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR";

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
            "1641767235435625",
            16_442_948_464u64,
            "copsSQ==",
            "fe+NrQ9GlCJ/0C3mDx53Sg==",
            "COn4/MbbpfUCEAE=",
        ),
        LAST => (
            END_HASH,
            "1641767236403795",
            16_462_310_613u64,
            "limEYw==",
            "iIUcX5sF/bGZVm9Occrhjg==",
            "CNOEuMfbpfUCEAE=",
        ),
        _ => anyhow::bail!("unexpected checkpoint"),
    };
    let bucket = "mainnet-beta-ledger-us-ny5";
    let name = format!("114910768/hourly/snapshot-{slot}-{accounts}.tar.zst");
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
        hash(&prospect) == "8dfe55f4a51b54cdf3aa9b6463f8c25fa68dba8dc4f1700ac72c6934fbc92883",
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
        hash(&raw) == "9a78c74ecedbaf592c7650a32148b478a1ef937eb9c19fc7b4e70435d6759b75",
        "raw index SHA-256"
    );
    let (indexed, nbytes) = index_rows(&raw, FIRST, LAST, 396_186_095_544)?;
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
            && slots.len() == 5700
            && nbytes == 6_000_595_720
            && p["finalized_slots"] == json!(slots),
        "raw and finalized census differ"
    );
    let old = Path::new(
        "/var/lib/jetstreamer/horizon266-115127248-next-source-dec10-v1/source-proposal.json",
    );
    let old_bytes = read(old)?;
    let previous: Value = serde_json::from_slice(&old_bytes)?;
    ensure!(
        hash(&old_bytes) == "5c15ec8246f98ffe39b6480099848121dbc72b5cb6041ed79da63bdb04897f4a"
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
            && boot["blockhash"] == "6jTjazZULHXJ3Ue3JRdnTpoBmsR4R92deBfrqMEkBn9G"
            && child["blockHeight"] == 103_845_901
            && end["parentSlot"] == slots[slots.len() - 2]
            && end["blockhash"] == "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd"
            && end["blockHeight"] == 103_851_600
            && boot["blockHeight"] == 103_845_900,
        "checkpoint edge continuity"
    );
    let verify =
        Path::new("/var/lib/jetstreamer/horizon266-115127248-recorder-private-verification-v1");
    let sealed = |p: &Path, sha: &str| -> Result<(Value, Value)> {
        let bytes = read(p)?;
        ensure!(
            hash(&bytes) == sha,
            "predecessor receipt identity at {}",
            p.display()
        );
        Ok((reference(p, &bytes), serde_json::from_slice(&bytes)?))
    };
    let (drain_ref, drain) = sealed(
        &verify.join("verified-drain.json"),
        "051e33ebfec574eace91ad51394a5b1232c4900a9e44f7dc337c1ffd040c9569",
    )?;
    let (completion_ref, completion) = sealed(
        &verify.join("completion.json"),
        "c299c6bf4042fa3873dbabe3e583b08dc3a15fe6e37f559035d2756ad74e21e9",
    )?;
    let (terminal_ref, terminal) = sealed(
        &state.join("terminal.json"),
        "a195151c5a5b91fbc9380982160c4e5ac48d70d4a4606ca748e9e84cd320fdd4",
    )?;
    let bank = &terminal["private_output"]["terminal_checkpoint"];
    ensure!(
        drain["completion"] == completion_ref
            && completion["terminal"] == terminal_ref
            && drain["guarded_producer_closed"] == true
            && completion["full_poh_verified"] == true
            && completion["verifier_invocation"] == drain["verifier_invocation"]
            && completion["producer_invocation"] == terminal["invocation_id"]
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["state"] == "checkpoint-verified"
            && bank["slot"] == FIRST - 1
            && bank["slot_complete"] == true
            && bank["accounts_hash"] == BOOT_HASH
            && bank["last_blockhash"] == boot["blockhash"]
            && completion["positions"] == 5347
            && completion["blocks"] == 4500
            && completion["skipped_slots"] == 847
            && [&drain, &completion, &terminal]
                .iter()
                .all(|r| r["publication_authorized"] == false),
        "preceding private replay or terminal Bank binding differs"
    );
    ensure!(
        p["schema"] == "foundation-epoch266-following-metadata-and-census-prospect-v1"
            && p["first_slot"] == FIRST
            && p["last_slot"] == LAST
            && p["bootstrap_slot"] == FIRST - 1
            && p["positions"] == LAST - FIRST + 1
            && p["blocks"] == slots.len()
            && p["skips"] == 785
            && child["blockhash"] == "85yWNd3qvHj4u59wioUfLt1hbPr9uWNMeCXNK5vcQFPr"
            && slots.first() == Some(&FIRST)
            && slots.last() == Some(&LAST),
        "prospect coverage or initial edge differs"
    );
    let names = format!("{}\n{}\n", names[0], names[1]).into_bytes();
    let checkpoint = reference(&dest.join("epoch-hashes.txt"), &names);
    refs.insert("epoch-hashes.txt".into(), checkpoint.clone());
    members.insert("epoch-hashes.txt".to_owned(), names);
    let exe = std::env::current_exe()?.canonicalize()?;
    let source = include_bytes!("epoch266_115133733_source.rs");
    let executable = read(&exe)?;
    let proof = json!({
        "schema": "foundation-next-checkpoint-source-proposal-v1", "epoch": 266,
        "bootstrap_slot": FIRST - 1, "first_slot": FIRST, "last_slot": LAST,
        "positions": LAST - FIRST + 1, "finalized_blocks": slots.len(),
        "skipped_slots": LAST - FIRST + 1 - slots.len() as u64,
        "indexed_bytes": nbytes, "finalized_slots": slots, "edges": edges,
        "raw_index": reference(&dest.join("slot-ranges.raw"), &raw),
        "raw_index_origin": "https://files.old-faithful.net/266/epoch-266-slot-ranges.raw",
        "raw_index_census_verified": true, "raw_index_used_for_runtime": false,
        "source_evidence": refs, "checkpoint_names": checkpoint, "prospect": reference(&pp, &prospect),
        "previous_source": reference(old, &old_bytes), "predecessor_replay_verified": true,
        "predecessor_verification_drain": drain_ref, "predecessor_terminal": terminal_ref,
        "predecessor_verification_completion": completion_ref,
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
    members.insert("slot-ranges.raw".to_owned(), raw);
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
        "usage: epoch266_115133733_source INDEX_PATH NEW_OUTPUT_DIRECTORY"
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
