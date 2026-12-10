//! Bind independently closed PoH and single-copy custody before the next cold Bank probe.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};
const KIT: &str = "/var/lib/jetstreamer/horizon266-115139016-following-handoff-dec10-v1";
const PRIOR: &str = "/var/lib/jetstreamer/horizon266-115133733-recorder-disk-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon266-115133733-recorder-private-verification-v1";
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon266-115133733-direct-bootstrap-intake-dec10-v1/custody.json";
const IID: &str = "d9284dd9ac8a4f2a8437c207a5192236";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon266-115139016-next-source-dec10-v1/source-proposal.json";
const UNIT: &str = "horizon-qualify-266-115133733-recorder-disk-v1.service";
const VERIFIER: &str = "qa-foundation-266-115133733-recorder-private-verification-v1.service";
const REG_SHA: &str = "defea80e89f7e2ab8d3b19946be98ad2a61a2b154a6b19a3318bda6a48e0ba00";
fn lower_hex(value: &str, len: usize) -> bool {
    value.len() == len
        && value
            .bytes()
            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
}
fn valid_invocation(value: &Value) -> bool {
    value.as_str().is_some_and(|s| lower_hex(s, 32))
}
fn valid_cursor(value: &Value) -> bool {
    value.as_str().is_some_and(|s| {
        s.split(';')
            .next()
            .and_then(|v| v.strip_prefix("s="))
            .is_some_and(|v| lower_hex(v, 32))
    })
}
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
            && m.nlink() == 1
            && m.mode() & 0o222 == 0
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
        t["schema"] == "foundation-epoch266-115133733-recorder-disk-terminal-v1"
            && t["epoch"] == 266
            && t["bootstrap_slot"] == 115_127_248u64
            && t["first_recorded_slot"] == 115_127_249u64
            && t["recorded_positions"] == 6485
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true,
        "not a closed producer"
    );
    ensure!(
        t["unit"] == "horizon-qualify-266-115133733-recorder-disk-v1.service"
            && t["invocation_id"] == IID
            && c["producer_invocation"] == IID
            && t["last_slot"] == 115_133_733u64,
        "foreign producer or boundary"
    );
    ensure!(
        t["producer"]["Id"] == UNIT
            && t["producer"]["InvocationID"] == IID
            && t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0"
            && t["private_output"]["native_manifest_complete_verified"] == true,
        "producer did not complete"
    );
    ensure!(
        c["schema"] == "foundation-epoch266-115133733-independent-private-poh-v1"
            && c["full_poh_verified"] == true
            && c["positions"] == 6485
            && c["blocks"] == 5700
            && c["skipped_slots"] == 785
            && c["terminal"] == *tr
            && c["archive"] == t["private_output"]["archive"]
            && c["manifest"] == t["private_output"]["manifest"],
        "full PoH coverage or archive binding"
    );
    ensure!(
        d["completion"] == *cr
            && d["guarded_producer_closed"] == true
            && valid_invocation(&c["verifier_invocation"])
            && d["verifier_invocation"] == c["verifier_invocation"]
            && d["launch"] == c["launch"]
            && c["launch"]["path"] == format!("{VERIFY}/launch.json")
            && c["launch"]["sha256"]
                .as_str()
                .is_some_and(|s| lower_hex(s, 64))
            && valid_cursor(&d["pid1_success_cursor"]),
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
#[derive(Clone, Debug)]
struct OutputObservation {
    path: PathBuf,
    regular: bool,
    uid: u32,
    gid: u32,
    mode: u32,
    links: u64,
    identity: Value,
}
fn output_observation(path: &Path) -> Result<OutputObservation> {
    let m = path.symlink_metadata()?;
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "closed output path"
    );
    Ok(OutputObservation {
        path: path.to_owned(),
        regular: m.is_file(),
        uid: m.uid(),
        gid: m.gid(),
        mode: m.mode(),
        links: m.nlink(),
        identity: json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),
            "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,
            "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128}),
    })
}
fn checked_output_identity(
    key: &str,
    observed: &OutputObservation,
    expected: &Value,
) -> Result<Value> {
    let archive = "/home/ubuntu/.jetstreamer-private/qualification-266-115133733-recorder-v1/output/epoch-266-slots-115127249-115133733.jet";
    let path = match key {
        "archive" => archive.to_owned(),
        "manifest" => format!("{archive}.segment.json"),
        _ => anyhow::bail!("foreign closed output role"),
    };
    // These exact outputs remain owner-private. Never chmod verified data.
    ensure!(
        observed.path == Path::new(&path)
            && expected["path"] == path
            && observed.regular
            && observed.uid == 1000
            && observed.gid == 1000
            && observed.mode & 0o7777 == 0o600
            && observed.links == 1,
        "closed output custody"
    );
    ensure!(
        expected["sha256"]
            .as_str()
            .is_some_and(|s| lower_hex(s, 64))
            && observed.identity == expected["identity"],
        "closed output inode changed"
    );
    Ok(observed.identity.clone())
}
fn check_outputs(terminal: &Value) -> Result<Value> {
    let mut result = json!({});
    for key in ["archive", "manifest"] {
        let expected = &terminal["private_output"][key];
        let path = Path::new(expected["path"].as_str().context("closed output path")?);
        result[key] = checked_output_identity(key, &output_observation(path)?, expected)?;
    }
    Ok(result)
}
fn source_shape(s: &Value) -> Result<()> {
    let blocks = s["finalized_blocks"]
        .as_u64()
        .context("next finalized block count")?;
    let skips = s["skipped_slots"]
        .as_u64()
        .context("next skipped slot count")?;
    ensure!(
        s["schema"] == "foundation-next-checkpoint-source-proposal-v1"
            && s["epoch"] == 266
            && s["bootstrap_slot"] == 115_133_733u64
            && s["first_slot"] == 115_133_734u64
            && s["last_slot"] == 115_139_016u64
            && s["positions"] == 5_283
            && blocks == 4_000
            && skips == 1_283
            && blocks.checked_add(skips) == Some(5_283)
            && s["raw_index_census_verified"] == true
            && s["fresh_gcs_metadata_authenticated"] == true
            && s["finalized_rpc_census_checked"] == true
            && s["replay_admitted"] == false
            && s["publication_authorized"] == false,
        "next source"
    );
    Ok(())
}
fn custody_shape(v: &Value, s: &Value, sr: &Value) -> Result<()> {
    let m = &s["input_metadata"]["bootstrap"];
    ensure!(
        sr["sha256"].as_str().is_some_and(|s| lower_hex(s, 64))
            && v["schema"] == "foundation-epoch266-115133733-direct-bootstrap-custody-v1"
            && v["source"]["sha256"] == sr["sha256"]
            && v["epoch"] == 266
            && v["slot"] == 115_133_733u64,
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
        v["generation"] == 1_641_767_236_403_795u64
            && v["bytes"] == 16_462_310_613u64
            && m["generation"] == "1641767236403795"
            && m["size"] == v["bytes"]
            && v["crc32c_base64"] == "limEYw=="
            && v["md5_base64"] == "iIUcX5sF/bGZVm9Occrhjg=="
            && v["crc32c_base64"] == m["crc32c_hash"]
            && v["md5_base64"] == m["md5_hash"]
            && m["accounts_hash"] == "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR"
            && v["sha256"].as_str().is_some_and(|s| lower_hex(s, 64)),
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
    ensure!(plan["source"]["path"] == SOURCE, "foreign next source path");
    source_shape(&source)?;
    let terminal = Path::new(PRIOR).join("terminal.json");
    let drain = Path::new(VERIFY).join("verified-drain.json");
    let completion = Path::new(VERIFY).join("completion.json");
    let mut pending = Vec::new();
    for path in [
        terminal.as_path(),
        drain.as_path(),
        completion.as_path(),
        Path::new(CUSTODY),
    ] {
        match path.symlink_metadata() {
            Ok(meta) => ensure!(meta.is_file(), "prerequisite is not a regular file"),
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                pending.push(path.display().to_string())
            }
            Err(error) => return Err(error.into()),
        }
    }
    if !pending.is_empty() {
        println!(
            "{}",
            json!({"pending":pending,"production_admitted":false,"replay_admitted":false,"publication_authorized":false})
        );
        return Ok(());
    }
    let (tr, t) = bind(&terminal)?;
    let (dr, d) = bind(&drain)?;
    let cr = json!({"path":format!("{VERIFY}/completion.json"),"sha256":d["completion"]["sha256"]});
    let c = bound(&cr)?;
    closed(&t, &c, &d, &tr, &cr)?;
    let output_identities = check_outputs(&t)?;
    let verifier_launch = bound(&c["launch"])?;
    ensure!(
        verifier_launch["owner"]["Id"] == VERIFIER
            && verifier_launch["owner"]["InvocationID"] == c["verifier_invocation"]
            && verifier_launch["terminal"] == tr,
        "verifier launch binding"
    );

    let (rr, r) = bind(&Path::new(PRIOR).join("cadence-registration.json"))?;
    ensure!(
        rr["sha256"] == REG_SHA
            && r["invocation_id"] == IID
            && r["unit"] == UNIT
            && t["launch"] == rr,
        "registration identity"
    );
    let (ir, intake) = bind(Path::new(CUSTODY))?;
    custody_shape(&intake, &source, &plan["source"])?;
    ensure!(
        bound(&intake["source"])? == source,
        "copied custody source changed"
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
            && valid_cursor(&td["pid1_success"])
            && valid_cursor(&intake["readback_pid1_success"]),
        "intake process drains"
    );
    let bank = &t["private_output"]["terminal_checkpoint"];
    ensure!(
        bank["slot"] == 115_133_733u64
            && bank["slot_complete"] == true
            && bank["accounts_hash"] == source["input_metadata"]["bootstrap"]["accounts_hash"]
            && bank["last_blockhash"] == source["edges"]["115133733"]["blockhash"],
        "Bank reference boundary"
    );
    let receipt = json!({"schema":"foundation-266-115139016-bank-prerequisites-v1","source":plan["source"],"registration":rr,"predecessor_terminal":tr,"predecessor_poh":dr,"predecessor_completion":cr,"custody":ir,"snapshot_identity":id,"closed_output_identities":output_identities,"bank_reference":bank,"cold_bank_witness_required":true,"noexec_namespace_is_not_bank_witness":true,"cold_bank_witness_verified":false,"namespace_verified":false,"intake_admitted":false,"replay_admitted":false,"publication_authorized":false});
    let mut bytes = serde_json::to_vec_pretty(&receipt)?;
    bytes.push(b'\n');
    // Bind the same closed metadata and both owner-private output identities at
    // publication. The caller still owns serialization with any later mutation.
    ensure!(
        bound(&tr)? == t
            && bound(&dr)? == d
            && bound(&cr)? == c
            && bound(&rr)? == r
            && bound(&ir)? == intake
            && bound(&plan["source"])? == source
            && bound(&c["launch"])? == verifier_launch,
        "prerequisite metadata changed before commit"
    );
    ensure!(
        identity(snap)? == id,
        "snapshot changed before prerequisite commit"
    );
    ensure!(
        check_outputs(&t)? == output_identities,
        "closed outputs changed before prerequisite commit"
    );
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
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "root prerequisite binder required"
    );
    let a: Vec<_> = std::env::args().skip(1).collect();
    ensure!(
        a.len() == 1,
        "usage: epoch266_115139016_handoff PLAN_SHA256"
    );
    run(&a[0])
}

#[cfg(test)]
mod tests {
    use super::*;

    fn output(key: &str) -> (OutputObservation, Value) {
        let archive = "/home/ubuntu/.jetstreamer-private/qualification-266-115133733-recorder-v1/output/epoch-266-slots-115127249-115133733.jet";
        let path = if key == "archive" {
            archive.to_owned()
        } else {
            format!("{archive}.segment.json")
        };
        let observed = OutputObservation {
            path: PathBuf::from(&path),
            regular: true,
            uid: 1000,
            gid: 1000,
            mode: 0o100600,
            links: 1,
            identity: json!({"device":1,"inode":2,"bytes":3,"ctime_ns":4,"mtime_ns":5}),
        };
        let expected = json!({"path":path,"sha256":"a".repeat(64),"identity":observed.identity});
        (observed, expected)
    }

    #[test]
    fn output_identity_mutations_use_the_production_checker() {
        for key in ["archive", "manifest"] {
            let (observed, expected) = output(key);
            checked_output_identity(key, &observed, &expected).unwrap();
            for field in ["device", "inode", "bytes", "ctime_ns", "mtime_ns"] {
                let mut wrong_expected = expected.clone();
                wrong_expected["identity"][field] = json!(99);
                assert!(
                    checked_output_identity(key, &observed, &wrong_expected).is_err(),
                    "{field}"
                );
                let mut changed_after_closure = observed.clone();
                changed_after_closure.identity[field] = json!(99);
                assert!(
                    checked_output_identity(key, &changed_after_closure, &expected).is_err(),
                    "{field}"
                );
            }
        }
    }

    #[test]
    fn output_custody_rejects_foreign_roles_paths_permissions_and_links() {
        for key in ["archive", "manifest"] {
            let (observed, expected) = output(key);
            checked_output_identity(key, &observed, &expected).unwrap();
            for (uid, gid, mode, links, regular) in [
                (0, 1000, 0o600, 1, true),
                (1000, 0, 0o600, 1, true),
                (1000, 1000, 0o640, 1, true),
                (1000, 1000, 0o660, 1, true),
                (1000, 1000, 0o4600, 1, true),
                (1000, 1000, 0o600, 2, true),
                (1000, 1000, 0o600, 1, false),
            ] {
                let changed = OutputObservation {
                    uid,
                    gid,
                    mode,
                    links,
                    regular,
                    ..observed.clone()
                };
                assert!(checked_output_identity(key, &changed, &expected).is_err());
            }
            let mut wrong_path = observed.clone();
            wrong_path.path = PathBuf::from("/tmp/foreign");
            assert!(checked_output_identity(key, &wrong_path, &expected).is_err());
            assert!(checked_output_identity("foreign", &observed, &expected).is_err());
            let other_role = if key == "archive" {
                "manifest"
            } else {
                "archive"
            };
            assert!(checked_output_identity(other_role, &observed, &expected).is_err());
        }
    }

    fn closure() -> (Value, Value, Value, Value, Value) {
        let tr = json!({"path":format!("{PRIOR}/terminal.json"),"sha256":"a".repeat(64)});
        let cr = json!({"path":format!("{VERIFY}/completion.json"),"sha256":"b".repeat(64)});
        let launch = json!({"path":format!("{VERIFY}/launch.json"),"sha256":"c".repeat(64)});
        let verifier = "0123456789abcdef0123456789abcdef";
        let t = json!({"schema":"foundation-epoch266-115133733-recorder-disk-terminal-v1",
            "epoch":266,"bootstrap_slot":115127248,"first_recorded_slot":115127249,"recorded_positions":6485,
            "state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,
            "unit":UNIT,"invocation_id":IID,"last_slot":115133733,
            "producer":{"Id":UNIT,"InvocationID":IID,"Result":"success","ExecMainStatus":"0"},
            "private_output":{"native_manifest_complete_verified":true,"archive":output("archive").1,"manifest":output("manifest").1},
            "publication_authorized":false});
        let c = json!({"schema":"foundation-epoch266-115133733-independent-private-poh-v1",
            "producer_invocation":IID,"full_poh_verified":true,"positions":6485,"blocks":5700,"skipped_slots":785,
            "terminal":tr,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],
            "launch":launch,"verifier_invocation":verifier,"publication_authorized":false});
        let d = json!({"completion":cr,"launch":launch,"guarded_producer_closed":true,
            "verifier_invocation":verifier,"pid1_success_cursor":format!("s={verifier};i=1;b={verifier}"),
            "publication_authorized":false});
        (t, c, d, tr, cr)
    }

    #[test]
    fn closure_rejects_partial_foreign_or_unverified_output() {
        let (t, c, d, tr, cr) = closure();
        closed(&t, &c, &d, &tr, &cr).unwrap();
        for (key, value) in [
            ("producer_drained", json!(false)),
            ("guard_drained", json!(false)),
            ("invocation_id", json!("foreign")),
            ("last_slot", json!(115133732)),
            ("failure", json!("error")),
            ("publication_authorized", json!(true)),
        ] {
            let mut changed = t.clone();
            changed[key] = value;
            assert!(closed(&changed, &c, &d, &tr, &cr).is_err(), "{key}");
        }
        for (key, value) in [
            ("full_poh_verified", json!(false)),
            ("positions", json!(6484)),
            ("blocks", json!(5699)),
            ("skipped_slots", json!(784)),
            ("terminal", json!({})),
            ("archive", json!({"sha256":"foreign"})),
            ("manifest", json!({"sha256":"foreign"})),
            ("publication_authorized", json!(true)),
        ] {
            let mut changed = c.clone();
            changed[key] = value;
            assert!(closed(&t, &changed, &d, &tr, &cr).is_err(), "{key}");
        }
        for (key, value) in [
            ("completion", json!({})),
            ("guarded_producer_closed", json!(false)),
            ("verifier_invocation", json!("f".repeat(32))),
            ("pid1_success_cursor", json!("s=")),
            ("launch", json!({})),
            ("publication_authorized", json!(true)),
        ] {
            let mut changed = d.clone();
            changed[key] = value;
            assert!(closed(&t, &c, &changed, &tr, &cr).is_err(), "{key}");
        }
    }

    #[test]
    fn closure_rejects_missing_or_malformed_shared_verifier_invocation() {
        let (t, c, d, tr, cr) = closure();
        for invalid in [
            Value::Null,
            json!(""),
            json!("v"),
            json!("A".repeat(32)),
            json!("g".repeat(32)),
            json!("a".repeat(31)),
        ] {
            let mut c = c.clone();
            let mut d = d.clone();
            c["verifier_invocation"] = invalid.clone();
            d["verifier_invocation"] = invalid;
            assert!(closed(&t, &c, &d, &tr, &cr).is_err());
        }
        let mut c = c;
        let mut d = d;
        c.as_object_mut().unwrap().remove("verifier_invocation");
        d.as_object_mut().unwrap().remove("verifier_invocation");
        assert!(closed(&t, &c, &d, &tr, &cr).is_err());
    }

    #[test]
    fn custody_requires_generation_pinned_single_copy_and_independent_readback() {
        let sr = json!({"path":SOURCE,"sha256":"d".repeat(64)});
        let s = json!({"input_metadata":{"bootstrap":{"generation":"1641767236403795","size":16462310613u64,
            "crc32c_hash":"limEYw==","md5_hash":"iIUcX5sF/bGZVm9Occrhjg==",
            "accounts_hash":"SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR"}}});
        let v = json!({"schema":"foundation-epoch266-115133733-direct-bootstrap-custody-v1",
            "source":{"path":"/var/lib/jetstreamer/receiver/source-proposal.json","sha256":sr["sha256"]},
            "epoch":266,"slot":115133733,"producer_drained":true,"readback_drained":true,
            "single_copy":true,"mounts_created":false,"replay_admitted":false,"publication_authorized":false,
            "generation":1641767236403795u64,"bytes":16462310613u64,
            "crc32c_base64":"limEYw==","md5_base64":"iIUcX5sF/bGZVm9Occrhjg==","sha256":"e".repeat(64)});
        custody_shape(&v, &s, &sr).unwrap();
        for (key, value) in [
            ("generation", json!(1641767236403796u64)),
            ("slot", json!(115133732)),
            ("bytes", json!(16462310612u64)),
            ("readback_drained", json!(false)),
            ("producer_drained", json!(false)),
            ("single_copy", json!(false)),
            ("mounts_created", json!(true)),
            ("crc32c_base64", json!("wrong")),
            ("md5_base64", json!("wrong")),
            ("source", json!({"sha256":"f".repeat(64)})),
            ("publication_authorized", json!(true)),
        ] {
            let mut wrong = v.clone();
            wrong[key] = value;
            assert!(custody_shape(&wrong, &s, &sr).is_err(), "{key}");
        }
    }

    #[test]
    fn source_requires_the_exact_following_extent_and_complete_census() {
        // Synthetic metadata fixture with the source validator's exact finalized census.
        let s = json!({"schema":"foundation-next-checkpoint-source-proposal-v1","epoch":266,
            "bootstrap_slot":115133733,"first_slot":115133734,"last_slot":115139016,
            "positions":5283,"finalized_blocks":4000,"skipped_slots":1283,
            "raw_index_census_verified":true,"fresh_gcs_metadata_authenticated":true,
            "finalized_rpc_census_checked":true,"replay_admitted":false,"publication_authorized":false});
        source_shape(&s).unwrap();
        for (key, value) in [
            ("bootstrap_slot", json!(115133732)),
            ("first_slot", json!(115133735)),
            ("last_slot", json!(115139017)),
            ("positions", json!(5282)),
            ("finalized_blocks", json!(3999)),
            ("skipped_slots", json!(1282)),
            ("raw_index_census_verified", json!(false)),
            ("fresh_gcs_metadata_authenticated", json!(false)),
            ("finalized_rpc_census_checked", json!(false)),
            ("replay_admitted", json!(true)),
            ("publication_authorized", json!(true)),
        ] {
            let mut wrong = s.clone();
            wrong[key] = value;
            assert!(source_shape(&wrong).is_err(), "{key}");
        }
    }
}
