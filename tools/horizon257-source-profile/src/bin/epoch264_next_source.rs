//! Offline source binding for the next Foundation epoch 264 checkpoint.
//! This command grants neither payload intake nor replay/publication authority.
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

const FIRST: u64 = 114_114_099;
const LAST: u64 = 114_121_424;
const EPOCH_START: u64 = 114_048_000;
const INDEX_SHA: &str = "c3f2979e58799fae329aa06e4aa93633f08143299b833bbd90df6b1851395511";
const DEST: &str = "/var/lib/jetstreamer/horizon264-114121424-next-source-dec10-v1";
const BOOT_NAME: &str =
    "114047032/hourly/snapshot-114114098-EGxfCZYyjhD7q7HZPmkcHc2E9fFf7XnQ9BJ135wLeD9s.tar.zst";
const END_NAME: &str =
    "114047032/hourly/snapshot-114121424-AdESgWHHRTsCUR4XRXgBikx2EKdB5Y2e4fndizskxksK.tar.zst";

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn reference(path: &Path, bytes: &[u8]) -> Value {
    json!({"path":path,"sha256":hash(bytes)})
}
fn read_stable(path: &Path) -> Result<Vec<u8>> {
    let before = fs::symlink_metadata(path)?;
    ensure!(
        before.is_file() && path.canonicalize()? == path,
        "non-regular or indirect input {}",
        path.display()
    );
    ensure!(before.len() <= 16 << 20, "metadata input exceeds bound");
    let mut f = File::open(path)?;
    let opened = f.metadata()?;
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
    ensure!(
        identity(&opened) == identity(&before),
        "input changed during open"
    );
    let mut bytes = Vec::new();
    f.read_to_end(&mut bytes)?;
    ensure!(
        identity(&f.metadata()?) == identity(&before)
            && identity(&fs::symlink_metadata(path)?) == identity(&before),
        "input changed during read"
    );
    Ok(bytes)
}
fn save(path: &Path, bytes: &[u8]) -> Result<()> {
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(path)?;
    f.write_all(bytes)?;
    f.sync_all()?;
    Ok(())
}
fn encoded(value: &Value) -> Result<Vec<u8>> {
    let mut b = serde_json::to_vec_pretty(value)?;
    b.push(b'\n');
    Ok(b)
}

fn metadata(v: &Value, bootstrap: bool) -> Result<Value> {
    let (slot, name, generation, size, crc, md5, etag, accounts) = if bootstrap {
        (
            FIRST - 1,
            BOOT_NAME,
            "1641252988151781",
            15_478_222_408_u64,
            "bevkkg==",
            "lyNQuX3W6D08B6OYiKo3uw==",
            "COXP4erflvUCEAE=",
            "EGxfCZYyjhD7q7HZPmkcHc2E9fFf7XnQ9BJ135wLeD9s",
        )
    } else {
        (
            LAST,
            END_NAME,
            "1641253009367276",
            15_514_603_581_u64,
            "POGArA==",
            "dy3J6pgV2sFUo252OeFdkQ==",
            "COzB8PTflvUCEAE=",
            "AdESgWHHRTsCUR4XRXgBikx2EKdB5Y2e4fndizskxksK",
        )
    };
    ensure!(
        v["bucket"] == "mainnet-beta-ledger-us-ny5"
            && v["name"] == name
            && v["generation"] == generation
            && v["size"] == size
            && v["crc32c_hash"] == crc
            && v["md5_hash"] == md5
            && v["storage_url"] == format!("gs://mainnet-beta-ledger-us-ny5/{name}#{generation}")
            && (etag.is_empty() || v["etag"] == etag),
        "pinned snapshot identity differs"
    );
    let mut result = v.clone();
    result["slot"] = json!(slot);
    result["accounts_hash"] = json!(accounts);
    Ok(result)
}
fn rpc(v: &Value, id: u64) -> Result<&Value> {
    ensure!(
        v["jsonrpc"] == "2.0" && v["id"] == id && v.get("error").is_none(),
        "RPC identity or error"
    );
    v.get("result")
        .filter(|r| !r.is_null())
        .context("missing RPC result")
}
fn census(v: &Value, first: u64, last: u64) -> Result<Vec<u64>> {
    let slots = rpc(v, first)?
        .as_array()
        .context("RPC census is not an array")?
        .iter()
        .map(|s| s.as_u64().context("non-integer finalized slot"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        slots.iter().all(|s| first <= *s && *s <= last) && slots.windows(2).all(|p| p[0] < p[1]),
        "unordered, repeated or out-of-range finalized slot"
    );
    Ok(slots)
}
fn index_census(index: &[u8], start: u64, first: u64, last: u64) -> Result<(Vec<u64>, u64)> {
    ensure!(
        index.len() % 12 == 0
            && first >= start
            && last >= first
            && last - start < (index.len() / 12) as u64,
        "raw index bounds"
    );
    let mut slots = Vec::new();
    let mut total = 0_u64;
    for slot in first..=last {
        let i = (slot - start) as usize * 12;
        let offset = u64::from_le_bytes(index[i..i + 8].try_into()?);
        let len = u32::from_le_bytes(index[i + 8..i + 12].try_into()?) as u64;
        offset.checked_add(len).context("entry extent overflow")?;
        if len > 0 {
            slots.push(slot);
            total = total.checked_add(len).context("indexed bytes overflow")?;
        }
    }
    Ok((slots, total))
}
fn edge(v: &Value, slot: u64, blockhash: &str) -> Result<Value> {
    let e = rpc(v, slot)?;
    ensure!(
        e["blockhash"] == blockhash
            && e["parentSlot"].as_u64().is_some_and(|p| p < slot)
            && e["previousBlockhash"]
                .as_str()
                .is_some_and(|h| !h.is_empty()),
        "finalized edge differs"
    );
    Ok(e.clone())
}

fn run(input: &Path, index_path: &Path, output: &Path) -> Result<()> {
    ensure!(
        input.is_absolute() && index_path.is_absolute() && output.is_absolute(),
        "absolute paths required"
    );
    ensure!(!output.exists(), "output already exists");
    let executable = std::env::current_exe()?.canonicalize()?;
    let builder = json!({"executable":reference(&executable,&read_stable(&executable)?),
        "compiled_source_sha256":hash(include_bytes!("epoch264_next_source.rs")),
        "cargo_lock_sha256":hash(include_bytes!("../../Cargo.lock")),
        "operational_authority":"offline-source-comparison-only"});
    let index = read_stable(index_path)?;
    ensure!(
        index.len() == 432_000 * 12 && hash(&index) == INDEX_SHA,
        "held raw index hash/length differs"
    );
    let mut inputs = BTreeMap::<String, Vec<u8>>::new();
    let mut load = |name: String| -> Result<Value> {
        let bytes = read_stable(&input.join(&name))?;
        let value = serde_json::from_slice(&bytes)?;
        inputs.insert(name, bytes);
        Ok(value)
    };
    let boot = load("bootstrap-pinned.json".into())?;
    let end = load("terminal-pinned.json".into())?;
    ensure!(
        boot == load("bootstrap-metadata.json".into())?
            && end == load("terminal-metadata.json".into())?,
        "pinned and unpinned metadata differ"
    );
    let boot = metadata(&boot, true)?;
    let end = metadata(&end, false)?;
    let mut slots = Vec::new();
    for first in (FIRST..=LAST).step_by(256) {
        let last = (first + 255).min(LAST);
        slots.extend(census(
            &load(format!("slots-{first}-{last}.json"))?,
            first,
            last,
        )?);
    }
    let (indexed, bytes) = index_census(&index, EPOCH_START, FIRST, LAST)?;
    ensure!(
        slots == indexed
            && slots.len() == 7000
            && bytes == 8_126_850_839
            && slots.first() == Some(&FIRST)
            && slots.last() == Some(&LAST),
        "finalized census and raw index differ"
    );
    let mut edges = BTreeMap::new();
    for (slot, blockhash) in [
        (FIRST - 1, "ApL6Cx25zjP5uKZVRPwaK53z6CRKhGeAAqSFcR6BrUyB"),
        (FIRST, "Z4E5tukaUPj1aae4ZYA5K6d7urWenuKBsJLj1coNbpW"),
        (LAST, "AJ4FKuD8tyze7qrPKiCNoxnnZ314LV7GWLVZFZLQgvDm"),
    ] {
        edges.insert(
            slot.to_string(),
            edge(&load(format!("edge-{slot}.json"))?, slot, blockhash)?,
        );
    }
    ensure!(
        edges[&FIRST.to_string()]["parentSlot"] == FIRST - 1
            && edges[&FIRST.to_string()]["previousBlockhash"]
                == edges[&(FIRST - 1).to_string()]["blockhash"]
            && edges[&LAST.to_string()]["parentSlot"] == LAST - 1,
        "checkpoint parent edge differs"
    );
    let checkpoints = format!(
        "{}\n{}\n",
        BOOT_NAME.rsplit('/').next().unwrap(),
        END_NAME.rsplit('/').next().unwrap()
    );
    inputs.insert("epoch-hashes.txt".into(), checkpoints.into_bytes());
    let refs: BTreeMap<_, _> = inputs
        .iter()
        .map(|(name, b)| (name.clone(), reference(&Path::new(DEST).join(name), b)))
        .collect();
    let packet = json!({"schema":"foundation-next-checkpoint-source-proposal-v1","epoch":264,"builder":builder,
        "bootstrap_slot":FIRST-1,"first_slot":FIRST,"last_slot":LAST,"positions":LAST-FIRST+1,
        "finalized_blocks":slots.len(),"skipped_slots":LAST-FIRST+1-slots.len() as u64,
        "indexed_bytes":bytes,"finalized_slots":slots,"input_metadata":{"bootstrap":boot,"terminal":end},
        "edges":edges,"source_evidence":refs,"raw_index":reference(index_path,&index),
        "checkpoint_names":refs["epoch-hashes.txt"],"finalized_rpc_census_checked":true,
        "raw_index_census_verified":true,"pinned_gcs_metadata_identity_checked":true,
        "original_entry_payload_rehashed_in_this_invocation":false,
        "bootstrap_payload_in_custody":false,"payload_bytes_transferred":0,
        "intake_admitted":false,"replay_admitted":false,"publication_authorized":false,
        "remaining_gates":["authenticated pinned bootstrap single-copy intake and whole-file checks",
        "current interval terminal and independent full-PoH acceptance",
        "bootstrap frozen Bank witness and exact worker namespace qualification",
        "fresh full-roster admission, guard binding and automatic independent verification"]});
    inputs.insert("source-proposal.json".into(), encoded(&packet)?);
    // Recheck every original read before emitting evidence. No consumer may treat this as intake.
    for (name, bytes) in &inputs {
        if name != "epoch-hashes.txt" && name != "source-proposal.json" {
            ensure!(
                &read_stable(&input.join(name))? == bytes,
                "source changed before output"
            );
        }
    }
    ensure!(
        read_stable(index_path)? == index,
        "index changed before output"
    );
    fs::create_dir(output)?;
    let mut members = Vec::new();
    for (name, bytes) in &inputs {
        let path = output.join(name);
        save(&path, bytes)?;
        members.push(json!({"source":path,"name":name,"sha256":hash(bytes),"mode":292}));
    }
    let plan = json!({"schema":"jetstreamer-sealed-deployment-plan-v1","destination":DEST,"members":members});
    save(&output.join("deployment-plan.json"), &encoded(&plan)?)?;
    File::open(output)?.sync_all()?;
    println!(
        "{}",
        json!({"proposal":reference(&output.join("source-proposal.json"),&inputs["source-proposal.json"]),
        "deployment_plan":reference(&output.join("deployment-plan.json"),&encoded(&plan)?),"positions":7326,"blocks":7000,"skips":326,"intake_admitted":false})
    );
    Ok(())
}
fn main() -> Result<()> {
    let args: Vec<_> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    match args.as_slice() {
        [input, index, output] => run(input, index, output),
        _ => bail!("usage: epoch264_next_source INPUT_DIRECTORY RAW_INDEX NEW_OUTPUT_DIRECTORY"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn finalized_census_rejects_identity_error_duplicates_order_and_foreign_slots() {
        let good = json!({"jsonrpc":"2.0","id":100,"result":[100,102,104]});
        assert_eq!(census(&good, 100, 104).unwrap(), vec![100, 102, 104]);
        for changed in [
            json!({"id":101,"jsonrpc":"2.0","result":[100]}),
            json!({"id":100,"jsonrpc":"2.0","result":[100,100]}),
            json!({"id":100,"jsonrpc":"2.0","result":[102,100]}),
            json!({"id":100,"jsonrpc":"2.0","result":[99]}),
            json!({"id":100,"jsonrpc":"2.0","result":[105]}),
            json!({"id":100,"jsonrpc":"2.0","result":[100],"error":{}}),
        ] {
            assert!(census(&changed, 100, 104).is_err());
        }
    }
    #[test]
    fn raw_census_keeps_genuine_skips_and_rejects_bad_extents() {
        let mut bytes = vec![0; 36];
        bytes[8..12].copy_from_slice(&12u32.to_le_bytes());
        bytes[24..32].copy_from_slice(&12u64.to_le_bytes());
        bytes[32..36].copy_from_slice(&8u32.to_le_bytes());
        assert_eq!(
            index_census(&bytes, 100, 100, 102).unwrap(),
            (vec![100, 102], 20)
        );
        assert!(index_census(&bytes, 100, 99, 102).is_err());
        assert!(index_census(&bytes, 100, 100, 103).is_err());
        bytes[0..8].copy_from_slice(&u64::MAX.to_le_bytes());
        assert!(index_census(&bytes, 100, 100, 102).is_err());
    }
    #[test]
    fn metadata_requires_exact_generation_length_and_checksums() {
        let good = json!({"bucket":"mainnet-beta-ledger-us-ny5","name":BOOT_NAME,"generation":"1641252988151781","size":15_478_222_408_u64,"crc32c_hash":"bevkkg==","md5_hash":"lyNQuX3W6D08B6OYiKo3uw==","etag":"COXP4erflvUCEAE=","storage_url":format!("gs://mainnet-beta-ledger-us-ny5/{BOOT_NAME}#1641252988151781")});
        assert!(metadata(&good, true).is_ok());
        for key in [
            "bucket",
            "name",
            "generation",
            "size",
            "crc32c_hash",
            "md5_hash",
            "etag",
            "storage_url",
        ] {
            let mut changed = good.clone();
            changed[key] = json!("different");
            assert!(metadata(&changed, true).is_err(), "{key}");
        }
        assert!(metadata(&good, false).is_err());
    }
}
