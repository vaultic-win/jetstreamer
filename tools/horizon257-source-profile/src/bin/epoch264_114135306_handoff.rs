//! Bind independently closed PoH and single-copy custody before the next cold Bank probe.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
};
const KIT: &str = "/var/lib/jetstreamer/horizon264-114135306-following-handoff-dec10-v1";
const PRIOR: &str = "/var/lib/jetstreamer/horizon264-114128536-standalone-disk-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon264-114128536-standalone-private-verification-v1";
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon264-114128536-direct-bootstrap-intake-dec10-v1/custody.json";
const IID: &str = "eec444d1c1c14dfab5c7d8fc1191ea67";
const REG_SHA: &str = "a653a1e83cfda21819ec0377fc321b929326c69a9e81823a3a6860c03a3db158";
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn read(p: &Path) -> Result<Vec<u8>> {
    let mut f = File::open(p)?;
    let m = f.metadata()?;
    ensure!(
        p.is_absolute()
            && p.canonicalize()? == p
            && m.is_file()
            && m.uid() == 0
            && m.mode() & 0o022 == 0
            && m.len() <= 32 << 20,
        "untrusted metadata path {}",
        p.display()
    );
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
    let before = id(m);
    let mut b = Vec::new();
    Read::by_ref(&mut f)
        .take((32 << 20) + 1)
        .read_to_end(&mut b)?;
    ensure!(
        b.len() <= 32 << 20 && before == id(f.metadata()?) && before == id(p.symlink_metadata()?),
        "changed metadata"
    );
    Ok(b)
}
fn bind(p: &Path) -> Result<(Value, Value)> {
    let b = read(p)?;
    Ok((
        json!({"path":p,"sha256":sha(&b)}),
        serde_json::from_slice(&b)?,
    ))
}
fn bound(r: &Value) -> Result<Value> {
    let p = Path::new(r["path"].as_str().context("reference path")?);
    let (actual, d) = bind(p)?;
    ensure!(actual == *r, "reference changed");
    Ok(d)
}
fn closed(t: &Value, c: &Value, d: &Value, tr: &Value, cr: &Value) -> Result<()> {
    ensure!(
        t["schema"] == "foundation-epoch264-114128536-standalone-disk-terminal-v1"
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true,
        "not a closed producer"
    );
    ensure!(
        t["unit"] == "horizon-qualify-264-114128536-standalone-disk-v1.service"
            && t["invocation_id"] == IID
            && c["producer_invocation"] == IID
            && t["last_slot"] == 114_128_536u64,
        "foreign producer or boundary"
    );
    ensure!(
        t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0"
            && t["private_output"]["native_manifest_complete_verified"] == true,
        "producer did not complete"
    );
    ensure!(
        c["full_poh_verified"] == true
            && c["positions"] == 7112
            && c["blocks"] == 6700
            && c["skipped_slots"] == 412
            && c["terminal"] == *tr
            && c["archive"] == t["private_output"]["archive"]
            && c["manifest"] == t["private_output"]["manifest"],
        "full PoH coverage or archive binding"
    );
    ensure!(
        d["completion"] == *cr
            && d["guarded_producer_closed"] == true
            && c["verifier_invocation"]
                .as_str()
                .is_some_and(|s| s.len() == 32
                    && s.bytes()
                        .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)))
            && d["verifier_invocation"] == c["verifier_invocation"]
            && d["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=")),
        "verifier drain"
    );
    ensure!(
        [t, c, d]
            .iter()
            .all(|v| v["publication_authorized"] == false),
        "private scope changed"
    );
    Ok(())
}
fn identity(p: &Path) -> Result<Value> {
    let m = p.symlink_metadata()?;
    ensure!(
        p.canonicalize()? == p
            && m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.mode() & 0o222 == 0,
        "mutable held file"
    );
    Ok(
        json!({"device":m.dev(),"inode":m.ino(),"size":m.len(),"ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,"mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128}),
    )
}
fn closed_output_custody(
    key: &str,
    path: &Path,
    uid: u32,
    gid: u32,
    mode: u32,
    links: u64,
) -> Result<()> {
    let base = "/home/ubuntu/.jetstreamer-private/qualification-264-114128536-standalone-v1/output/epoch-264-slots-114121425-114128536.jet";
    let expected = match key {
        "archive" => base.to_owned(),
        "manifest" => format!("{base}.segment.json"),
        _ => anyhow::bail!("foreign closed output role"),
    };
    // The accepted terminal and full-PoH verifier retain owner-private 0600
    // outputs. Their complete device/inode/size/mtime/ctime identity is checked
    // below after genuine producer/guard/verifier closure; do not chmod them.
    ensure!(
        path == Path::new(&expected)
            && uid == 1000
            && gid == 1000
            && mode & 0o7777 == 0o600
            && links == 1,
        "closed output custody"
    );
    Ok(())
}
fn closed_output_identity(observed: &Value, expected: &Value) -> Result<()> {
    ensure!(
        ["device", "inode", "bytes", "ctime_ns", "mtime_ns"]
            .iter()
            .all(|key| observed[key].is_number() && expected[key].is_number())
            && observed == expected,
        "closed output inode changed"
    );
    Ok(())
}
fn closed_outputs(t: &Value) -> Result<()> {
    for key in ["archive", "manifest"] {
        let value = &t["private_output"][key];
        let path = Path::new(value["path"].as_str().context("closed output path")?);
        let m = path.symlink_metadata()?;
        ensure!(
            path.canonicalize()? == path && m.is_file(),
            "closed output path"
        );
        closed_output_custody(key, path, m.uid(), m.gid(), m.mode(), m.nlink())?;
        let observed = json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),
            "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,
            "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128});
        closed_output_identity(&observed, &value["identity"])?;
    }
    Ok(())
}
fn custody_shape(v: &Value, s: &Value, sr: &Value) -> Result<()> {
    let m = &s["input_metadata"]["bootstrap"];
    ensure!(
        v["schema"] == "foundation-epoch264-114128536-direct-bootstrap-custody-v1"
            && v["source"]["sha256"] == sr["sha256"]
            && v["epoch"] == 264
            && v["slot"] == 114_128_536u64,
        "foreign custody"
    );
    ensure!(
        v["producer_drained"] == true
            && v["readback_drained"] == true
            && v["single_copy"] == true
            && v["mounts_created"] == false
            && v["replay_admitted"] == false
            && v["publication_authorized"] == false,
        "custody not independently closed"
    );
    ensure!(
        v["generation"] == 1_641_252_998_165_930u64
            && v["bytes"] == 15_549_422_023u64
            && m["generation"] == "1641252998165930"
            && m["size"] == v["bytes"]
            && v["crc32c_base64"] == m["crc32c_hash"]
            && v["md5_base64"] == m["md5_hash"],
        "snapshot generation or checksums"
    );
    Ok(())
}
fn run(digest: &str) -> Result<()> {
    ensure!(
        digest.len() == 64
            && digest
                .bytes()
                .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase()),
        "plan digest"
    );
    let kit = Path::new(KIT);
    let p = kit.join("plan.json");
    let raw = read(&p)?;
    ensure!(sha(&raw) == digest, "plan hash");
    let plan: Value = serde_json::from_slice(&raw)?;
    let exe = std::env::current_exe()?.canonicalize()?;
    ensure!(
        plan["actor"]["path"] == exe.to_str().unwrap()
            && plan["actor"]["sha256"] == sha(&read(&exe)?),
        "actor identity"
    );
    let source = bound(&plan["source"])?;
    ensure!(
        source["epoch"] == 264
            && source["bootstrap_slot"] == 114_128_536u64
            && source["first_slot"] == 114_128_537u64
            && source["last_slot"] == 114_135_306u64
            && source["finalized_blocks"] == 6300
            && source["skipped_slots"] == 470
            && source["raw_index_census_verified"] == true
            && source["fresh_gcs_metadata_authenticated"] == true
            && source["finalized_rpc_census_checked"] == true
            && source["replay_admitted"] == false,
        "next source"
    );
    let terminal = Path::new(PRIOR).join("terminal.json");
    let drain = Path::new(VERIFY).join("verified-drain.json");
    let pending: Vec<_> = [terminal.as_path(), drain.as_path(), Path::new(CUSTODY)]
        .into_iter()
        .filter(|p| !p.is_file())
        .map(|p| p.display().to_string())
        .collect();
    if !pending.is_empty() {
        println!("{}", json!({"pending":pending,"production_admitted":false}));
        return Ok(());
    }
    let (tr, t) = bind(&terminal)?;
    let (dr, d) = bind(&drain)?;
    let cr = json!({"path":format!("{VERIFY}/completion.json"),"sha256":d["completion"]["sha256"]});
    let c = bound(&cr)?;
    closed(&t, &c, &d, &tr, &cr)?;
    closed_outputs(&t)?;

    let (rr, r) = bind(&Path::new(PRIOR).join("cadence-registration.json"))?;
    ensure!(
        rr["sha256"] == REG_SHA && r["invocation_id"] == IID,
        "registration identity"
    );
    let (ir, intake) = bind(Path::new(CUSTODY))?;
    custody_shape(&intake, &source, &plan["source"])?;
    ensure!(
        bound(&intake["source"])? == source,
        "custody source contents differ"
    );
    let restore = bound(&intake["restore"])?;
    let snap = Path::new(intake["path"].as_str().context("snapshot")?);
    let id = identity(snap)?;
    for k in ["device", "inode", "ctime_ns", "mtime_ns"] {
        ensure!(id[k] == intake[k], "custody inode changed");
    }
    ensure!(
        id["size"] == intake["bytes"]
            && restore["destination"] == intake["path"]
            && restore["file"]["sha256"] == intake["sha256"]
            && restore["versioned_uri"] == source["input_metadata"]["bootstrap"]["storage_url"],
        "restore binding"
    );
    let rb = read(Path::new(
        intake["independent_readback"]["path"]
            .as_str()
            .context("readback")?,
    ))?;
    ensure!(
        sha(&rb) == intake["independent_readback"]["sha256"]
            && String::from_utf8(rb)?.trim()
                == format!(
                    "{}  {}",
                    intake["sha256"].as_str().context("snapshot sha")?,
                    snap.display()
                ),
        "independent SHA readback"
    );
    let td = bound(&intake["intake_drain"])?;
    ensure!(
        td["producer_drained"] == true
            && td["restore"] == intake["restore"]
            && td["launch"] == intake["intake"]
            && td["pid1_success"]
                .as_str()
                .is_some_and(|s| s.starts_with("s="))
            && intake["readback_pid1_success"]
                .as_str()
                .is_some_and(|s| s.starts_with("s=")),
        "intake process drains"
    );
    let bank = &t["private_output"]["terminal_checkpoint"];
    ensure!(
        bank["slot"] == 114_128_536u64
            && bank["slot_complete"] == true
            && bank["accounts_hash"] == source["input_metadata"]["bootstrap"]["accounts_hash"]
            && bank["last_blockhash"] == source["edges"]["114128536"]["blockhash"],
        "Bank reference boundary"
    );
    let receipt = json!({"schema":"foundation-264-114135306-bank-prerequisites-v1","source":plan["source"],"registration":rr,"predecessor_terminal":tr,"predecessor_poh":dr,"predecessor_completion":cr,"custody":ir,"snapshot_identity":id,"bank_reference":bank,"cold_bank_witness_required":true,"noexec_namespace_is_not_bank_witness":true,"cold_bank_witness_verified":false,"namespace_verified":false,"intake_admitted":false,"replay_admitted":false,"publication_authorized":false});
    let mut bytes = serde_json::to_vec_pretty(&receipt)?;
    bytes.push(b'\n');
    // Owner-private outputs remain writable: rebind genuine closure receipts and
    // restat both exact outputs immediately before publishing prerequisites.
    let final_t = bound(&tr)?;
    let final_c = bound(&cr)?;
    let final_d = bound(&dr)?;
    closed(&final_t, &final_c, &final_d, &tr, &cr)?;
    closed_outputs(&final_t)?;
    let out = kit.join("bank-prerequisites.json");
    if out.exists() {
        ensure!(
            read(&out)? == bytes,
            "existing prerequisite receipt differs"
        );
    } else {
        let mut f = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o400)
            .open(&out)?;
        f.write_all(&bytes)?;
        f.sync_all()?;
        File::open(kit)?.sync_all()?;
    }
    println!("{}", json!({"path":out,"sha256":sha(&bytes)}));
    Ok(())
}
fn main() -> Result<()> {
    let a: Vec<_> = std::env::args().skip(1).collect();
    ensure!(
        a.len() == 1,
        "usage: epoch264_114135306_handoff PLAN_SHA256"
    );
    run(&a[0])
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore]
    fn actual_closed_terminal_poh_and_output_identities_match() {
        let (tr, t) = bind(&Path::new(PRIOR).join("terminal.json")).unwrap();
        let (_, d) = bind(&Path::new(VERIFY).join("verified-drain.json")).unwrap();
        let cr = d["completion"].clone();
        let c = bound(&cr).unwrap();
        closed(&t, &c, &d, &tr, &cr).unwrap();
        for key in ["archive", "manifest"] {
            let value = &t["private_output"][key];
            let path = Path::new(value["path"].as_str().unwrap());
            let m = path.symlink_metadata().unwrap();
            assert_eq!(path.canonicalize().unwrap(), path);
            closed_output_custody(key, path, m.uid(), m.gid(), m.mode(), m.nlink()).unwrap();
            let actual = json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),
                "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,
                "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128});
            closed_output_identity(&actual, &value["identity"]).unwrap();
            for field in ["device", "inode", "bytes", "ctime_ns", "mtime_ns"] {
                let mut wrong = actual.clone();
                wrong[field] = json!(0);
                assert!(closed_output_identity(&wrong, &value["identity"]).is_err());
            }
        }
    }
    #[test]
    fn accepted_owner_private_outputs_require_exact_paths_permissions_and_links() {
        let base = "/home/ubuntu/.jetstreamer-private/qualification-264-114128536-standalone-v1/output/epoch-264-slots-114121425-114128536.jet";
        for (key, name) in [
            ("archive", base.to_owned()),
            ("manifest", format!("{base}.segment.json")),
        ] {
            let path = Path::new(&name);
            closed_output_custody(key, path, 1000, 1000, 0o100600, 1).unwrap();
            for (uid, gid, mode, links) in [
                (0, 1000, 0o600, 1),
                (1000, 0, 0o600, 1),
                (1000, 1000, 0o640, 1),
                (1000, 1000, 0o660, 1),
                (1000, 1000, 0o600, 2),
                (1000, 1000, 0o4600, 1),
            ] {
                assert!(closed_output_custody(key, path, uid, gid, mode, links).is_err());
            }
            assert!(
                closed_output_custody(key, Path::new("/tmp/foreign"), 1000, 1000, 0o600, 1)
                    .is_err()
            );
            assert!(closed_output_custody("foreign", path, 1000, 1000, 0o600, 1).is_err());
        }
    }
    fn closure() -> (Value, Value, Value, Value, Value) {
        let tr = json!({"path":"terminal","sha256":"t"});
        let cr = json!({"path":"completion","sha256":"c"});
        let t = json!({"schema":"foundation-epoch264-114128536-standalone-disk-terminal-v1","state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,"unit":"horizon-qualify-264-114128536-standalone-disk-v1.service","invocation_id":IID,"last_slot":114128536,"producer":{"Result":"success","ExecMainStatus":"0"},"private_output":{"native_manifest_complete_verified":true,"archive":{"sha256":"a"},"manifest":{"sha256":"m"}},"publication_authorized":false});
        let c = json!({"producer_invocation":IID,"full_poh_verified":true,"positions":7112,"blocks":6700,"skipped_slots":412,"terminal":tr,"archive":{"sha256":"a"},"manifest":{"sha256":"m"},"verifier_invocation":"25ee80ae3b734b7ea7ec3a1057ac4388","publication_authorized":false});
        let d = json!({"completion":cr,"guarded_producer_closed":true,"verifier_invocation":"25ee80ae3b734b7ea7ec3a1057ac4388","pid1_success_cursor":"s=success","publication_authorized":false});
        (t, c, d, tr, cr)
    }
    #[test]
    fn closure_rejects_partial_foreign_or_unverified_output() {
        let (t, c, d, tr, cr) = closure();
        closed(&t, &c, &d, &tr, &cr).unwrap();
        for (k, v) in [
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", json!("foreign")),
            ("last_slot", json!(114128535)),
            ("failure", json!("error")),
        ] {
            let mut x = t.clone();
            x[k] = v;
            assert!(closed(&x, &c, &d, &tr, &cr).is_err());
        }
        for (k, v) in [
            ("full_poh_verified", json!(false)),
            ("positions", json!(8070)),
            ("blocks", json!(7699)),
            ("skipped_slots", json!(370)),
            ("archive", json!({"sha256":"foreign"})),
            ("publication_authorized", json!(true)),
        ] {
            let mut x = c.clone();
            x[k] = v;
            assert!(closed(&t, &x, &d, &tr, &cr).is_err());
        }
    }
    #[test]
    fn verifier_invocation_requires_present_exact_lowercase_hex_pair() {
        let (t, c, d, tr, cr) = closure();
        closed(&t, &c, &d, &tr, &cr).unwrap();
        for invalid in [
            Value::Null,
            json!(""),
            json!("v"),
            json!("25EE80ae3b734b7ea7ec3a1057ac4388"),
            json!("zg000000000000000000000000000000"),
            json!(42),
        ] {
            let mut cc = c.clone();
            let mut dd = d.clone();
            cc["verifier_invocation"] = invalid.clone();
            dd["verifier_invocation"] = invalid;
            assert!(closed(&t, &cc, &dd, &tr, &cr).is_err());
        }
        for side in 0..3 {
            let mut cc = c.clone();
            let mut dd = d.clone();
            if side != 1 {
                cc.as_object_mut().unwrap().remove("verifier_invocation");
            }
            if side != 0 {
                dd.as_object_mut().unwrap().remove("verifier_invocation");
            }
            assert!(closed(&t, &cc, &dd, &tr, &cr).is_err());
        }
        let mut wrong = d.clone();
        wrong["verifier_invocation"] = json!("00000000000000000000000000000000");
        assert!(closed(&t, &c, &wrong, &tr, &cr).is_err());
    }
    #[test]
    fn production_identity_predicate_rejects_all_five_drifts() {
        let expected = json!({"device":1,"inode":2,"bytes":3,"ctime_ns":4,"mtime_ns":5});
        closed_output_identity(&expected, &expected).unwrap();
        for field in ["device", "inode", "bytes", "ctime_ns", "mtime_ns"] {
            let mut wrong = expected.clone();
            wrong[field] = json!(99);
            assert!(closed_output_identity(&wrong, &expected).is_err());
            wrong.as_object_mut().unwrap().remove(field);
            assert!(closed_output_identity(&wrong, &expected).is_err());
        }
        assert!(closed_output_identity(&Value::Null, &Value::Null).is_err());
    }
    #[test]
    fn custody_requires_independent_generation_pinned_single_copy() {
        let sr = json!({"sha256":"source"});
        let s = json!({"input_metadata":{"bootstrap":{"generation":"1641252998165930","size":15549422023u64,"crc32c_hash":"c","md5_hash":"m"}}});
        let v = json!({"schema":"foundation-epoch264-114128536-direct-bootstrap-custody-v1","source":sr,"epoch":264,"slot":114128536,"producer_drained":true,"readback_drained":true,"single_copy":true,"mounts_created":false,"replay_admitted":false,"publication_authorized":false,"generation":1641252998165930u64,"bytes":15549422023u64,"crc32c_base64":"c","md5_base64":"m"});
        custody_shape(&v, &s, &sr).unwrap();
        for (k, x) in [
            ("generation", json!(1641252998165931u64)),
            ("slot", json!(114128535)),
            ("bytes", json!(15549422022u64)),
            ("readback_drained", json!(false)),
            ("single_copy", json!(false)),
            ("mounts_created", json!(true)),
            ("crc32c_base64", json!("wrong")),
        ] {
            let mut w = v.clone();
            w[k] = x;
            assert!(custody_shape(&w, &s, &sr).is_err());
        }
    }
}
