//! Validate the retained bootstrap and qualified predecessor without reading payloads.
//! This source candidate grants no replay or publication authority.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
};

const RETAINED: u64 = 99_919_374;
const FIRST: u64 = 99_934_489;
const LAST: u64 = 99_941_839;
const AUDIT: &str =
    "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-backfill-preparation";
const CANDIDATE: &str = "/home/ubuntu/.jetstreamer-private/epoch231-after-99934488-source.y0TYrpSU/finalized-source-candidate.json";
const PRIOR: &str = "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1";
const IID: &str = "e3ead194680a483497af7f9779cf7039";
const BOOT_HASH: &str = "GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT";
const END_HASH: &str = "6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi";
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn read(p: &Path) -> Result<Vec<u8>> {
    let mut f = File::open(p)?;
    let m = f.metadata()?;
    let id = |m: fs::Metadata| {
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
        p.is_absolute() && p.canonicalize()? == p && m.is_file() && m.len() <= 2 << 20,
        "metadata path/kind/size"
    );
    let before = id(m);
    let mut b = Vec::new();
    Read::by_ref(&mut f)
        .take((2 << 20) + 1)
        .read_to_end(&mut b)?;
    ensure!(
        b.len() <= 2 << 20 && before == id(f.metadata()?) && before == id(p.symlink_metadata()?),
        "metadata changed"
    );
    Ok(b)
}
fn bind(p: &Path, expected: &str) -> Result<(Value, Value)> {
    let b = read(p)?;
    ensure!(sha(&b) == expected, "metadata digest {}", p.display());
    Ok((
        json!({"path":p,"sha256":expected}),
        serde_json::from_slice(&b)?,
    ))
}
fn bound(r: &Value) -> Result<Value> {
    Ok(bind(
        Path::new(r["path"].as_str().context("reference path")?),
        r["sha256"].as_str().context("reference hash")?,
    )?
    .1)
}
fn metadata(v: &Value, slot: u64) -> Result<()> {
    let (accounts, generation, size, crc, md5, etag) = match slot {
        99_934_488 => (
            BOOT_HASH,
            "1633715440129852",
            10_260_966_233u64,
            "vSqP9g==",
            "cPqo8aakNIZIZTEl/D8C+Q==",
            "CLyu5KOwu/MCEAE=",
        ),
        LAST => (
            END_HASH,
            "1633715480659616",
            10_273_331_638u64,
            "I7Yemw==",
            "FUvM12pBKHItEjw47W6hjQ==",
            "CKCNjrewu/MCEAE=",
        ),
        _ => anyhow::bail!("foreign checkpoint"),
    };
    let bucket = "mainnet-beta-ledger-us-ny5";
    let name = format!("99791404/hourly/snapshot-{slot}-{accounts}.tar.zst");
    for (key,value) in json!({"bucket":bucket,"name":name,"generation":generation,"size":size,"crc32c_hash":crc,"md5_hash":md5,"etag":etag,"storage_url":format!("gs://{bucket}/{name}#{generation}")}).as_object().unwrap() {
        ensure!(v.get(key)==Some(value),"checkpoint {slot} {key} differs");
    }
    Ok(())
}
fn page(v: &Value, low: u64, high: u64) -> Result<Vec<u64>> {
    let req = &v["request"];
    let response = &v["response"];
    ensure!(
        req["jsonrpc"] == "2.0"
            && req["method"] == "getBlocks"
            && req["params"] == json!([low,high,{"commitment":"finalized"}])
            && response["id"] == req["id"]
            && response["jsonrpc"] == "2.0"
            && response.get("error").is_none(),
        "finalized range contract"
    );
    let out = response["result"]
        .as_array()
        .context("slots")?
        .iter()
        .map(|v| v.as_u64().context("integer slot"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        out.iter().all(|s| (low..=high).contains(s)) && out.windows(2).all(|s| s[0] < s[1]),
        "slot order/range"
    );
    Ok(out)
}
fn closed(t: &Value, c: &Value, d: &Value, overlap: &Value, tr: &Value, cr: &Value) -> Result<()> {
    ensure!(
        t["schema"] == "foundation-epoch231-hourly-terminal-v1"
            && t["epoch"] == 231
            && t["invocation_id"] == IID
            && t.get("failure").is_some_and(Value::is_null)
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["MainPID"] == "0"
            && t["producer"]["ControlGroup"] == ""
            && t["guard_drained"] == true
            && t["timer"]["ActiveState"] == "inactive",
        "predecessor closure"
    );
    ensure!(
        c["schema"] == "foundation-epoch231-99934488-retained-private-poh-completion-v1"
            && c["producer_invocation"] == IID
            && c["terminal"] == *tr
            && c["archive"] == t["private_output"]["archive"]
            && c["manifest"] == t["private_output"]["manifest"]
            && c["positions"] == 15_114
            && c["blocks"] == 13_900
            && c["verified"] == true
            && c["verifier_invocation"] == "403ecf6dcd3c497aaec61918a9dba8ac"
            && c["full_poh_verified"] == true
            && d["completion"] == *cr
            && d["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=")),
        "predecessor full PoH"
    );
    ensure!(
        overlap["schema"] == "foundation-epoch231-99934488-private-overlap-v1"
            && overlap["successor"] == *tr
            && overlap["successor_verification"] == *cr
            && overlap["successor_invocation"] == IID
            && overlap["successor_archive"] == t["private_output"]["archive"]
            && overlap["first"] == 99_919_375u64
            && overlap["last"] == 99_926_737u64
            && overlap["positions"] == 7363,
        "accepted prior overlap"
    );
    ensure!(
        [t, c, d, overlap]
            .iter()
            .all(|v| v["publication_authorized"] == false),
        "private-only evidence"
    );
    Ok(())
}

fn identity_matches(expected: &Value, actual: &Value) -> bool {
    ["device", "inode", "bytes", "mtime_ns", "ctime_ns"]
        .iter()
        .all(|k| expected[*k].as_u64().is_some() && expected[*k] == actual[*k])
}
fn stat_only(path: &Path) -> Result<Value> {
    let m = fs::symlink_metadata(path)?;
    ensure!(
        path.is_absolute() && path.canonicalize()? == path && m.is_file() && m.nlink() == 1,
        "retained file path/type/link count"
    );
    Ok(json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),
        "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128,
        "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128}))
}
fn output_identities(t: &Value) -> Result<()> {
    for kind in ["archive", "manifest"] {
        let e = &t["private_output"][kind];
        let path = Path::new(e["path"].as_str().context("closed output path")?);
        ensure!(
            identity_matches(&e["identity"], &stat_only(path)?),
            "closed {kind} identity changed"
        );
    }
    Ok(())
}
fn retained_custody(c: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch231-99919374-successor-bootstrap-custody-v1"
            && c["bootstrap_slot"] == RETAINED
            && c["copy_drained"] == true
            && c["whole_file_sha256_verified_by_restore"] == true
            && c["replay_admitted"] == false
            && c["publication_authorized"] == false,
        "retained custody closure"
    );
    let i = &c["input"];
    let path = Path::new(
        "/home/ubuntu/.jetstreamer-private/epoch231-99919374-single-copy-bootstrap-intake-v1/snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst",
    );
    ensure!(
        i["path"] == path.to_str().unwrap()
            && i["bytes"] == 10_205_180_990u64
            && i["generation"] == "1633715441825988"
            && i["sha256"] == "4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1"
            && i["crc32c"] == "DcbMdA=="
            && i["md5"] == "vQRNPxA6/zvIRAPF3sQSjg==",
        "retained snapshot identity"
    );
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.uid() == 0
            && m.gid() == 1000
            && m.mode() & 0o777 == 0o440
            && identity_matches(i, &stat_only(path)?),
        "retained snapshot custody changed"
    );
    Ok(())
}

fn run(out: &Path) -> Result<()> {
    ensure!(
        out.is_absolute() && !out.exists(),
        "new absolute output required"
    );
    let (prospect, p) = bind(
        Path::new(CANDIDATE),
        "b90636435e5956bfd114bd3d9d4cb74f984058a246f4bf92e92539e593fa839b",
    )?;
    ensure!(
        p["epoch"] == 231
            && p["first_new_slot"] == FIRST
            && p["terminal_slot"] == LAST
            && p["new_positions"] == 7351
            && p["new_finalized_blocks"] == 6800
            && p["production_admitted"] == false
            && p["publication_authorized"] == false,
        "source range"
    );
    let refs = p["range_proofs"].as_array().context("range proofs")?;
    ensure!(refs.len() == 25, "range page count");
    let mut slots = Vec::new();
    for (i, low) in (FIRST..=LAST).step_by(300).enumerate() {
        slots.extend(page(&bound(&refs[i])?, low, (low + 299).min(LAST))?);
    }
    ensure!(
        slots.len() == 6800 && p["finalized_slots"] == json!(slots),
        "finalized census differs"
    );
    let mut metadata_refs = Vec::new();
    let mut endpoints = Vec::new();
    for (slot, digest) in [
        (
            FIRST - 1,
            "c18aea77d4007133c5a1ace4f3f1fd0c1a227882ee022c79add57f30fd50779f",
        ),
        (
            LAST,
            "4a9b291a13cc65ccaf92f707b22c744322aa6a6b47f99ce9a3e5f21d1fa3b87b",
        ),
    ] {
        let path = Path::new(AUDIT).join(format!("authenticated-metadata/{slot}.json"));
        let (r, v) = bind(&path, digest)?;
        metadata(&v, slot)?;
        metadata_refs.push(r);
        endpoints.push(v);
    }
    let prior = Path::new(PRIOR);
    let (tr, t) = bind(
        &prior.join("terminal.json"),
        "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269",
    )?;
    let (cr, c) = bind(
        &prior.join("verification-run-v1/completion.json"),
        "cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b",
    )?;
    let (dr, d) = bind(
        &prior.join("verification-run-v1/verified-drain.json"),
        "8042c52888655e878aa79be942c68a843bec6bbd17ac7541cc85557d9433307c",
    )?;
    let (orr, overlap) = bind(
        &prior.join("strict-overlap-run-v1/completion.json"),
        "12b5f4152f4439dd055c5fc1cf7d0eb76fffba47853b5fd1b31353dfd367458a",
    )?;
    closed(&t, &c, &d, &overlap, &tr, &cr)?;
    let blocks = p["block_proofs"].as_array().context("block proofs")?;
    ensure!(blocks.len() == 3, "endpoint proof count");
    let mut edges = Vec::new();
    for (r, slot) in blocks.iter().zip([FIRST - 1, FIRST, LAST]) {
        let proof = bound(r)?;
        let request = &proof["request"];
        let response = &proof["response"];
        ensure!(
            request["method"] == "getBlock"
                && request["params"][0] == slot
                && request["params"][1]["commitment"] == "finalized"
                && request["id"] == response["id"]
                && response.get("error").is_none(),
            "endpoint RPC contract"
        );
        edges.push(response["result"].clone());
    }
    let bank = &t["private_output"]["terminal_checkpoint"];
    ensure!(
        bank["slot"] == FIRST - 1
            && bank["slot_complete"] == true
            && bank["accounts_hash"] == BOOT_HASH
            && bank["last_blockhash"] == edges[0]["blockhash"]
            && edges[1]["parentSlot"] == FIRST - 1
            && edges[1]["previousBlockhash"] == edges[0]["blockhash"]
            && edges[2]["blockhash"] == p["terminal_blockhash"],
        "seam and finalized child"
    );
    let (old_ref, old) = bind(
        Path::new("/var/lib/jetstreamer/horizon231-99934488-retained-static-v1/source.json"),
        "1b5f4087c090532c94b4d789566cebc93e15ad5bcf55c3b3b50ad8456328a9d3",
    )?;
    ensure!(
        old["schema"] == "foundation-epoch231-99934488-retained-source-candidate-v1"
            && old["retained_bootstrap_slot"] == RETAINED
            && old["last_slot"] == FIRST - 1
            && old["total_recorded_blocks"] == 13_900
            && old["checkpoint"]
                == t["private_output"]["intermediate_checkpoints"][0]["checkpoint"]
            && old["checkpoint"]["slot"] == 99_926_737u64
            && old["publication_authorized"] == false
            && old["replay_admitted"] == false,
        "previous source and intermediate Bank"
    );
    let (custody_ref, custody) = bind(
        Path::new(
            "/var/lib/jetstreamer/horizon231-99919374-direct-bootstrap-intake-v1/custody.json",
        ),
        "5377a6282896fcfc902106565769136f2ecebb166b050eef6365987c67a84b69",
    )?;
    retained_custody(&custody)?;
    output_identities(&t)?;
    let packet = json!({
        "schema":"foundation-epoch231-99941839-retained-source-candidate-v1",
        "epoch":231, "retained_bootstrap_slot":RETAINED, "first_slot":RETAINED+1,
        "last_slot":LAST, "positions":LAST-RETAINED, "total_recorded_blocks":20_700,
        "skipped_slots":1765, "extension_first_slot":FIRST,"extension_positions":7351,
        "extension_blocks":6800,"extension_skips":551,"overlap_positions":15_114,
        "prior_checkpoint":old["checkpoint"], "checkpoint":bank,
        "blocks":{"bootstrap":edges[0],"first_child":edges[1],"terminal":edges[2]},
        "expected_end_accounts_hash":END_HASH,
        "cached_endpoints":{"bootstrap":endpoints[0],"terminal":endpoints[1]},
        "source_candidate":prospect, "previous_source":old_ref,
        "finalized_slots":slots,"range_proofs":refs,"block_proofs":blocks,
        "metadata":metadata_refs, "retained_bootstrap_custody":custody_ref,
        "predecessor_terminal":tr,"predecessor_verification":cr,
        "predecessor_verified_drain":dr,"predecessor_accepted_overlap":orr,
        "download_bytes_required_for_retained_root":0,
        "strict_overlap_required_positions":15_114,
        "namespace_verified":false,"normalized_history_verified":false,
        "replay_admitted":false,"publication_authorized":false
    });
    // The known closed archive remains owner-writable. Bind metadata again immediately
    // before publishing; this does not rescan its already verified contents.
    ensure!(
        bound(&tr)? == t
            && bound(&cr)? == c
            && bound(&dr)? == d
            && bound(&orr)? == overlap
            && bound(&custody_ref)? == custody
            && bound(&old_ref)? == old,
        "predecessor or custody metadata changed before source publication"
    );
    retained_custody(&custody)?;
    output_identities(&t)?;
    let mut bytes = serde_json::to_vec_pretty(&packet)?;
    bytes.push(b'\n');
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(out)?;
    f.write_all(&bytes)?;
    f.sync_all()?;
    File::open(out.parent().context("parent")?)?.sync_all()?;
    println!("{}", json!({"path":out,"sha256":sha(&bytes)}));
    Ok(())
}
fn main() -> Result<()> {
    let a = std::env::args().skip(1).collect::<Vec<_>>();
    ensure!(
        a.len() == 1,
        "usage: epoch231_99941839_retained_source NEW_OUTPUT_JSON"
    );
    run(Path::new(&a[0]))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn census_rejects_nonfinalized_duplicate_and_foreign_slots() {
        let p = json!({"request":{"jsonrpc":"2.0","id":"r","method":"getBlocks","params":[FIRST,FIRST+2,{"commitment":"finalized"}]},"response":{"jsonrpc":"2.0","id":"r","result":[FIRST,FIRST+2]}});
        assert!(page(&p, FIRST, FIRST + 2).is_ok());
        for bad in [
            json!([FIRST, FIRST]),
            json!([FIRST - 1]),
            json!([FIRST + 3]),
            json!([FIRST + 2, FIRST]),
        ] {
            let mut v = p.clone();
            v["response"]["result"] = bad;
            assert!(page(&v, FIRST, FIRST + 2).is_err());
        }
        let mut v = p;
        v["request"]["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&v, FIRST, FIRST + 2).is_err());
    }
    #[test]
    fn all_five_file_identity_fields_are_required() {
        let good = json!({"device":1,"inode":2,"bytes":3,"mtime_ns":4,"ctime_ns":5});
        assert!(identity_matches(&good, &good));
        for k in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
            let mut wrong = good.clone();
            wrong[k] = json!(99);
            assert!(!identity_matches(&good, &wrong));
            wrong[k] = Value::Null;
            assert!(!identity_matches(&good, &wrong));
            assert!(!identity_matches(&wrong, &wrong));
        }
    }
    #[test]
    #[ignore]
    fn actual_metadata_and_predecessor_receipts_match() {
        for slot in [FIRST - 1, LAST] {
            let b = read(&Path::new(AUDIT).join(format!("authenticated-metadata/{slot}.json")))
                .unwrap();
            let value: Value = serde_json::from_slice(&b).unwrap();
            metadata(&value, slot).unwrap();
            for field in [
                "bucket",
                "name",
                "generation",
                "size",
                "crc32c_hash",
                "md5_hash",
                "etag",
                "storage_url",
            ] {
                let mut wrong = value.clone();
                wrong[field] = Value::Null;
                assert!(metadata(&wrong, slot).is_err());
            }
        }
        let p: Value = serde_json::from_slice(&read(Path::new(CANDIDATE)).unwrap()).unwrap();
        let mut n = 0;
        for (i, low) in (FIRST..=LAST).step_by(300).enumerate() {
            n += page(
                &bound(&p["range_proofs"][i]).unwrap(),
                low,
                (low + 299).min(LAST),
            )
            .unwrap()
            .len();
        }
        assert_eq!(n, 6800);
        let prior = Path::new(PRIOR);
        let (tr, t) = bind(
            &prior.join("terminal.json"),
            "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269",
        )
        .unwrap();
        let (cr, c) = bind(
            &prior.join("verification-run-v1/completion.json"),
            "cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b",
        )
        .unwrap();
        let (_, d) = bind(
            &prior.join("verification-run-v1/verified-drain.json"),
            "8042c52888655e878aa79be942c68a843bec6bbd17ac7541cc85557d9433307c",
        )
        .unwrap();
        let (_, o) = bind(
            &prior.join("strict-overlap-run-v1/completion.json"),
            "12b5f4152f4439dd055c5fc1cf7d0eb76fffba47853b5fd1b31353dfd367458a",
        )
        .unwrap();
        closed(&t, &c, &d, &o, &tr, &cr).unwrap();
        output_identities(&t).unwrap();
        let (_, custody) = bind(
            Path::new(
                "/var/lib/jetstreamer/horizon231-99919374-direct-bootstrap-intake-v1/custody.json",
            ),
            "5377a6282896fcfc902106565769136f2ecebb166b050eef6365987c67a84b69",
        )
        .unwrap();
        retained_custody(&custody).unwrap();
        for key in [
            "copy_drained",
            "whole_file_sha256_verified_by_restore",
            "bootstrap_slot",
        ] {
            let mut wrong = custody.clone();
            wrong[key] = Value::Null;
            assert!(retained_custody(&wrong).is_err());
        }
        for field in [
            "positions",
            "blocks",
            "producer_invocation",
            "terminal",
            "archive",
            "manifest",
            "full_poh_verified",
        ] {
            let mut wrong = c.clone();
            wrong[field] = Value::Null;
            assert!(closed(&t, &wrong, &d, &o, &tr, &cr).is_err());
        }
        let mut wrong = d.clone();
        wrong["completion"] = Value::Null;
        assert!(closed(&t, &c, &wrong, &o, &tr, &cr).is_err());
        let mut wrong = o.clone();
        wrong["positions"] = json!(7362);
        assert!(closed(&t, &c, &d, &wrong, &tr, &cr).is_err());
    }
}
