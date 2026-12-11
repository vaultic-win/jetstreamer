//! Consume a separate retained-parent recovery receipt without promoting its failed compiler.
//! All Bank identity and scope decisions live here; the operator adapter only transports JSON.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::{self, Read},
    os::unix::fs::MetadataExt,
    path::Path,
};
const V: &str = "/var/lib/jetstreamer";
const KIT: &str = "/var/lib/jetstreamer/horizon212-91642648-frozen-bank-dec11-v1";
const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-212-91642648-frozen-bank-dec11-v1";
const UNIT: &str = "horizon-qualify-212-91642648-frozen-bank-dec11-v1.service";
const RECOVERY: &str =
    "/var/lib/jetstreamer/horizon212-91642648-parent-requalification-dec11-v2/verified-drain.json";
const ORIGINAL: &str = "7454fd9d61914f82916931ab73ea1189";
const PARENT: &str = "50b73ad8fea4d7270cb90e6ac9d045b07ae0b0986850f17b23a9c7afc4983127";
const WORKER: &str = "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8";
const TESTS: [&str; 4] = [
    "epoch212_presence::tests::only_the_bound_212_windows_enable_the_correction",
    "epoch212_presence::tests::proven_collision_does_not_change_adjacent_presence",
    "compatibility::tests::bounded_historical_envelopes_route_to_checkpoint_gated_exact_candidates",
    "early_snapshot_tests::focused_qualification_filters_and_requires_canonical_checkpoints",
];
const PROBES: [&str; 4] = [
    "help",
    "illegal-end",
    "no-verify",
    "actual_bounded_candidate",
];
const HARNESS_SHA: &str = "456edb55fee984d87736674509cd57c67257cf30643615b8d6daca4749b1cd43";
const WORKER_SHA: &str = "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a";
const ACTOR_SHA: &str = "8a0512451a57e99ac0165b2853d6787264859be41acd90646046cce73d20639c";
const ROUTE_TEST: &str = "native262::foundation_roster::frozen_bank::tests::recovered_212_bank_binds_exact_new_parent_and_bootstrap";
const CONSENSUS: [&str; 8] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
];
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn reference(path: impl AsRef<Path>, digest: &str) -> Value {
    json!({"path":path.as_ref(),"sha256":digest})
}
fn id(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(),"inode":m.ino(),"bytes":m.len(),"ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128,"mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128})
}
fn metadata(path: &Path, readonly: bool) -> Result<fs::Metadata> {
    let m = path.symlink_metadata()?;
    ensure!(
        path.is_absolute() && path.canonicalize()? == path && m.is_file() && m.nlink() == 1,
        "noncanonical file {}",
        path.display()
    );
    if readonly {
        ensure!(
            m.uid() == 0 && m.mode() & 0o222 == 0,
            "mutable sealed file {}",
            path.display()
        );
    }
    Ok(m)
}
fn bound(r: &Value) -> Result<Value> {
    let p = Path::new(r["path"].as_str().context("reference path")?);
    let m = metadata(p, true)?;
    ensure!(m.len() <= 32 << 20, "oversized metadata");
    let b = fs::read(p)?;
    ensure!(
        sha(&b) == r["sha256"] && id(&m) == id(&p.symlink_metadata()?),
        "changed metadata {}",
        p.display()
    );
    Ok(serde_json::from_slice(&b)?)
}
fn artifact(r: &Value) -> Result<()> {
    let p = Path::new(r["path"].as_str().context("artifact path")?);
    let m = metadata(p, true)?;
    let mut f = File::open(p)?;
    ensure!(id(&m) == id(&f.metadata()?), "artifact open race");
    let mut h = Sha256::new();
    io::copy(&mut f, &mut h)?;
    ensure!(
        format!("{:x}", h.finalize()) == r["sha256"]
            && id(&m) == id(&f.metadata()?)
            && id(&m) == id(&p.symlink_metadata()?),
        "changed artifact"
    );
    Ok(())
}
fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s != "00000000000000000000000000000000"
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn cursor(v: &Value) -> bool {
    v.as_str()
        .is_some_and(|s| s.starts_with("s=") && s.contains(";b="))
}
fn recovery_fields(d: &Value) -> Result<()> {
    ensure!(
        d["schema"] == "foundation-212-91642648-parent-artifact-requalified-drain-v1",
        "explicit recovery schema required"
    );
    ensure!(
        d["original_compilation_invocation"] == ORIGINAL
            && d["original_compiler_result"] == "exit-code"
            && d["original_compiler_success_claimed"] == false
            && d["cargo_compilation_repeated"] == false,
        "original failed compiler was promoted"
    );
    ensure!(
        iid(&d["qualification_invocation"])
            && d["qualification_invocation"] != ORIGINAL
            && d["unit"] == "qa-foundation-212-91642648-parent-requalification-dec11-v2.service"
            && cursor(&d["pid1_success_cursor"]),
        "new qualification identity"
    );
    ensure!(
        d["parent"]
            == reference(
                format!(
                    "{V}/horizon212-91642648-parent-requalification-dec11-v2/output/jetstreamer-node"
                ),
                PARENT
            )
            && d["worker"] == reference(WORKER, WORKER_SHA),
        "different retained parent or worker"
    );
    ensure!(
        d["effective_node_features"] == json!([])
            && d["locked_registry_packages"] == 1171
            && d["cargo_artifact_readback"]["all_declared_files_verified"] == true,
        "incomplete independent compiler input readback"
    );
    for k in [
        "cgroup_drained",
        "mount_drained",
        "image_unchanged",
        "original_metadata_unchanged",
        "cold_bank_pending",
        "exact_runtime_namespace_preflight_pending",
    ] {
        ensure!(d[k] == true, "missing {k}");
    }
    ensure!(
        d["consumer_check"]["loops"] == 0 && d["consumer_check"]["matching_consumers"] == 0,
        "image consumer survived"
    );
    ensure!(
        d["tests"]
            .as_object()
            .is_some_and(|o| o.len() == 4 && TESTS.iter().all(|k| o.contains_key(*k)))
            && d["probes"]
                .as_object()
                .is_some_and(|o| o.len() == 4 && PROBES.iter().all(|k| o.contains_key(*k))),
        "native tests or CLI probes absent"
    );
    ensure!(
        d["replay_admitted"] == false && d["publication_authorized"] == false,
        "recovery overclaims runtime"
    );
    Ok(())
}
fn transcript(row: &Value, name: &str, test: bool, invocation: &Value) -> Result<()> {
    let root = "/tmp/epoch212-probe-private/run";
    let (argv, code, markers, executable, digest, cwd) = if test {
        ensure!(TESTS.contains(&name), "foreign native test");
        (
            json!([name, "--exact", "--test-threads=1"]),
            0,
            vec![
                "running 1 test".to_owned(),
                format!("test {name} ... ok"),
                "test result: ok. 1 passed; 0 failed; 0 ignored;".to_owned(),
            ],
            "/work/target/release/deps/jetstreamer_node-8d028d5c94a235f2",
            HARNESS_SHA,
            "/tmp",
        )
    } else {
        let (argv, code, markers) = match name {
            "help" => (json!(["--help"]),0,vec!["--qualification-end-slot runs a focused qualification".to_owned()]),
            "illegal-end" => (json!(["212","/tmp","--verify","--qualification-end-slot=bad"]),2,vec!["invalid --qualification-end-slot".to_owned()]),
            "no-verify" => (json!(["212","/tmp","--qualification-end-slot=91642648"]),2,vec!["requires an explicit --verify".to_owned()]),
            "actual_bounded_candidate" => (json!(["212",root,"--verify","--qualification-end-slot=91642648",format!("--snapshot-archive={root}/snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst"),"--epoch-hashes=/var/lib/jetstreamer/horizon212-91642648-static-inputs-v1/epoch-hashes.txt",format!("--horizon-output={root}/archive.jet"),format!("--replay-scratch={root}/scratch")]),1,vec!["focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91642648".to_owned(),"solana-v1.6.16-epochs-203-213-focused-qualification-candidate".to_owned(),"is candidate-only".to_owned()]),
            _ => anyhow::bail!("foreign CLI probe"),
        };
        (
            argv,
            code,
            markers,
            "/work/target/release/jetstreamer-node",
            PARENT,
            root,
        )
    };
    ensure!(
        iid(invocation)
            && row["invocation"] == *invocation
            && row["timed_out"] == false
            && row["argv"] == argv
            && row["exit_code"] == code
            && row["executable"] == executable
            && row["executable_sha256"] == digest
            && row["cwd"] == cwd
            && row["environment"]
                == json!({"PATH":"/usr/bin:/bin","LANG":"C","RUST_MIN_STACK":"67108864"}),
        "native transcript identity"
    );
    let stdout = row["stdout"].as_str().context("stdout")?;
    let text = format!("{}{}", stdout, row["stderr"].as_str().context("stderr")?);
    ensure!(
        markers.iter().all(|m| text.contains(m)),
        "native transcript pass markers"
    );
    if test {
        ensure!(
            stdout
                .lines()
                .filter(|l| *l == format!("test {name} ... ok"))
                .count()
                == 1,
            "native test ran other than once"
        );
    }
    Ok(())
}
fn worker_mask(row: &Value) -> Result<()> {
    ensure!(
        row["path"] == WORKER
            && row["regular"] == true
            && row["bytes"] == 0
            && row["permission_bits"] == 0
            && row["read_bytes"] == 0
            && row["exec_errno"] == 13
            && row["identity_unchanged"] == true,
        "masked executable was not denied by kernel"
    );
    Ok(())
}
fn observation_path(r: &Value) -> Result<()> {
    let p = Path::new(r["path"].as_str().context("observation path")?);
    let parent = p.parent().context("observation parent")?;
    let name = parent
        .file_name()
        .and_then(|s| s.to_str())
        .context("observation directory")?;
    let suffix = name
        .strip_prefix("horizon-foundation-seven-lane-v")
        .context("canonical observation generation")?;
    ensure!(
        p.file_name().is_some_and(|s| s == "completion.json")
            && parent.parent() == Some(Path::new("/home/ubuntu/.codex/diagnostics"))
            && !suffix.is_empty()
            && suffix.bytes().all(|b| b.is_ascii_digit()),
        "canonical observation path"
    );
    Ok(())
}
fn ensure_same_ref(a: &Value, b: &Value) -> Result<()> {
    ensure!(a == b, "mismatched reference");
    Ok(())
}
fn verify_recovery(r: &Value) -> Result<Value> {
    ensure!(r["path"] == RECOVERY, "recovery generation changed");
    let d = bound(r)?;
    recovery_fields(&d)?;
    let a = bound(&d["admission"])?;
    let l = bound(&d["launch"])?;
    let q = bound(&d["qualification"])?;
    ensure!(
        q["schema"] == "foundation-212-parent-artifact-requalification-result-v1"
            && q["original_failure"] == d["original_failure"]
            && q["original_compiler_result"] == "exit-code"
            && q["worker_mask"] == d["worker_mask"]
            && q["qualification_invocation"] == d["qualification_invocation"]
            && l["owner"]["InvocationID"] == d["qualification_invocation"]
            && q["original_compilation_invocation"] == ORIGINAL,
        "qualification chain differs"
    );
    ensure_same_ref(&l["admission"], &d["admission"])?;
    ensure_same_ref(&q["admission"], &d["admission"])?;
    ensure!(
        a["cargo_rerun"] == false
            && a["image_readonly"] == true
            && a["unit"] == d["unit"]
            && a["actor"]["path"]
                == format!(
                    "{V}/horizon212-91642648-parent-requalification-dec11-v2/controls/qualify.py"
                ),
        "qualification admission differs"
    );
    ensure!(
        q["tests"] == d["tests"]
            && q["probes"] == d["probes"]
            && q["retained_cargo"] == d["retained_cargo"]
            && q["cargo_rerun"] == false,
        "independent readback differs"
    );
    for (group, names) in [("tests", TESTS.as_slice()), ("probes", PROBES.as_slice())] {
        for name in names {
            let t = bound(&d[group][*name])?;
            transcript(&t, name, group == "tests", &d["qualification_invocation"])?;
        }
    }
    worker_mask(&bound(&d["worker_mask"])?)?;
    let f = bound(&d["original_failure"])?;
    ensure!(
        f["invocation"] == ORIGINAL
            && f["systemd"]["Result"] == "exit-code"
            && f["parent_qualified"] == false,
        "original failure lost"
    );
    artifact(&d["parent"])?;
    artifact(&d["worker"])?;
    Ok(d)
}
fn closed_fields(t: &Value, c: &Value, d: &Value, tr: &Value, cr: &Value) -> Result<()> {
    ensure!(
        t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["invocation_id"] == "1c9ce45593334e12b4c276f89346e30e"
            && t["last_slot"] == 91635541,
        "predecessor not closed"
    );
    ensure!(
        c["full_poh_verified"] == true
            && c["closure"]["terminal"] == *tr
            && c["expected"]["positions"] == 51542
            && c["expected"]["blocks"] == 44574
            && c["expected"]["skipped_slots"] == 6968
            && c["expected"]["last_slot"] == 91635541,
        "predecessor full PoH absent"
    );
    ensure!(
        d["completion"] == *cr && iid(&d["verifier_invocation"]) && cursor(&d["pid1_success"]),
        "predecessor PoH drain absent"
    );
    for v in [t, c, d] {
        ensure!(
            v["publication_authorized"] == false,
            "private predecessor changed"
        );
    }
    Ok(())
}
fn compare_fields(result: &Value, scope: &Value, invocation: &Value) -> Result<Value> {
    ensure!(
        iid(invocation)
            && result["invocation_id"] == *invocation
            && result["schema"] == "foundation-historical-bootstrap-bank-probe-v1"
            && result["publication_authorized"] == false
            && result["replay_entries_processed"] == 0,
        "wrong Bank invocation or entries"
    );
    let h = &result["worker_handshake"];
    ensure!(
        h["backend_id"] == "solana-v1.6.16"
            && h["solana_tag"] == "v1.6.16"
            && h["solana_commit"] == "86c26f843276581509c3434acc2efbf4202c44e0"
            && h["rust_toolchain"] == "rustc 1.51.0 (2fd73fabe 2021-03-23)"
            && h["target"] == "x86_64-unknown-linux-gnu",
        "wrong retained worker handshake"
    );
    let a = &scope["reference"];
    let b = &result["checkpoint"];
    ensure!(
        result["reference"] == *a && a["slot"] == 91635541,
        "foreign Bank checkpoint"
    );
    for k in CONSENSUS {
        ensure!(!a[k].is_null() && a[k] == b[k], "cold Bank differs in {k}");
    }
    ensure!(
        b["write_count"] == 0
            && b["next_write_version"].as_u64().is_some()
            && a["next_write_version"].as_u64().is_some(),
        "invalid cold cursor or emitted writes"
    );
    ensure!(
        result["comparison"]
            == json!({"consensus_match":true,"differing_consensus_fields":[],"write_version_cursor_match":a["next_write_version"]==b["next_write_version"]}),
        "independent comparison differs"
    );
    Ok(
        json!({"warm_next_write_version":a["next_write_version"],"cold_next_write_version":b["next_write_version"],"cold_minus_warm":b["next_write_version"].as_u64().unwrap() as i128-a["next_write_version"].as_u64().unwrap() as i128,"consensus_fields_compared":CONSENSUS,"verified_normalized_history":false}),
    )
}
fn scope(input: &Value) -> Result<Value> {
    let binding = &input["binding"];
    ensure!(
        binding["schema"] == "foundation-212-91642648-recovered-bank-binding-v1",
        "binding schema"
    );
    let recovery = verify_recovery(&binding["parent_requalification"])?;
    let static_ref = reference(
        format!("{V}/horizon212-91642648-static-inputs-v1/inputs.json"),
        "e79351f9191bdce0ffabc9a213d2ba54bc9366c07573a48ba547aa483efe9af3",
    );
    let static_inputs = bound(&static_ref)?;
    let source = bound(&static_inputs["source"])?;
    ensure!(
        source["first_slot"] == 91635542
            && source["last_slot"] == 91642648
            && source["positions"] == 7107
            && source["finalized_blocks"] == 6200,
        "source extent"
    );
    let tr = static_inputs["predecessor_terminal"].clone();
    let t = bound(&tr)?;
    let cr = reference(
        format!("{V}/horizon212-91635541-private-verification-v1/completion.json"),
        "c805a77551882302e5d1182bdc2f86f54d27cb34189ea844f91e753b3b67522b",
    );
    let c = bound(&cr)?;
    let dr = reference(
        format!("{V}/horizon212-91635541-private-verification-v1/verified-drain.json"),
        "4946c9945bf33e86a5a08b9211d5c7cc90fab899ed7ca959f100808191829bd9",
    );
    let d = bound(&dr)?;
    closed_fields(&t, &c, &d, &tr, &cr)?;
    let bank = static_inputs["required_bank"].clone();
    ensure!(
        bank == t["private_output"]["terminal_checkpoint"]
            && bank["accounts_hash"] == "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
        "reference Bank changed"
    );
    let custody_ref = reference(
        format!("{V}/horizon212-91635541-successor-bootstrap-intake-v1/custody.json"),
        "005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b",
    );
    let custody = bound(&custody_ref)?;
    ensure!(
        custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true
            && custody["bootstrap_slot"] == 91635541
            && custody["source"] == static_inputs["source"],
        "custody chain"
    );
    let held = &custody["input"];
    ensure!(
        held["generation"] == "1629232349262936"
            && held["bytes"] == 8615654334u64
            && held["sha256"] == "8bb6912db78f09d25c05184fefa0d80434a97c71cbc53450e3d6e01318990b10"
            && held["crc32c"] == "nhIyuw=="
            && held["md5"] == "EWCDVnSuRohQ5QCPfSqOyA==",
        "held snapshot metadata"
    );
    let hp = Path::new(held["path"].as_str().context("held path")?);
    let hm = metadata(hp, true)?;
    for k in ["device", "inode", "bytes", "ctime_ns", "mtime_ns"] {
        ensure!(id(&hm)[k] == held[k], "held snapshot changed in {k}");
    }
    ensure!(
        (hm.gid() == 1000 && hm.mode() & 0o040 != 0) || hm.mode() & 0o004 != 0,
        "UID1000 cannot read held snapshot"
    );
    let native = bound(&binding["native_release"])?;
    let build = bound(&native["build"])?;
    artifact(&native["roster"])?;
    ensure!(
        build["tests_passed"] == true
            && build["artifact"] == native["roster"]
            && build["source_revision"] == native["source_revision"],
        "native release changed"
    );
    let test = build["additional_exact_tests"][ROUTE_TEST]
        .as_str()
        .context("new212 Bank route not qualified")?;
    ensure!(
        test.contains(&format!("test {ROUTE_TEST} ... ok")) && test.contains("1 passed; 0 failed"),
        "new Bank route test did not pass"
    );
    observation_path(&input["accepted_observation"])?;
    let completed = bound(&input["accepted_observation"])?;
    let observer = bound(&completed["observer"])?;
    let fleet = bound(&completed["fleet"])?;
    ensure!(
        fleet["observer_sha256"] == completed["observer"]["sha256"]
            && observer["recorded_at_utc"].is_string(),
        "accepted observation pairing"
    );
    let probe = reference(
        format!(
            "{V}/horizon-foundation-historical-bootstrap-bank-tools-v2/probe-historical-bootstrap"
        ),
        "1fd051d81692a6a5a17261f3e78afaa639bedf2ec8a1d42f142cadff3238307c",
    );
    let guard = reference(
        format!("{V}/horizon229-98947168-scratch96-guard-v1/guard"),
        "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9",
    );
    let mount = reference(
        format!("{V}/horizon230-99633916-disk-actors-v2/disk_layout.py"),
        "844e0de64832a271200cd73caa1110f3263625a3375dcadf61f7c72e4f937c1b",
    );
    let genesis = &static_inputs["genesis"];
    artifact(genesis)?;
    artifact(&probe)?;
    artifact(&guard)?;
    artifact(&mount)?;
    let gm = metadata(Path::new(genesis["path"].as_str().unwrap()), true)?;
    let input_row = |kind: &str, r: &Value, m: &fs::Metadata, dest: String| json!({"kind":kind,"path":r["path"],"sha256":r["sha256"],"device":m.dev(),"inode":m.ino(),"size":m.len(),"ctime_ns":id(m)["ctime_ns"],"mtime_ns":id(m)["mtime_ns"],"destination":dest});
    let actor = reference(format!("{KIT}/probe.py"), ACTOR_SHA);
    artifact(&actor)?;
    let preparer = reference(
        format!("{KIT}/prepare_scope.py"),
        binding["scope_preparer_sha256"]
            .as_str()
            .context("adapter SHA")?,
    );
    artifact(&preparer)?;
    let rust = bound(&reference(
        format!("{KIT}/rust-consumer.json"),
        binding["rust_consumer_binding_sha256"]
            .as_str()
            .context("consumer bindingSHA")?,
    ))?;
    artifact(&rust)?;
    ensure!(
        rust == reference(
            std::env::current_exe()?,
            rust["sha256"].as_str().context("consumer SHA")?
        ),
        "scope consumer executable changed"
    );
    // Rebind all small evidence and held identity after validation; no payload-sized read.
    ensure_same_ref(
        &verify_recovery(&binding["parent_requalification"])?["parent"],
        &recovery["parent"],
    )?;
    ensure!(
        bound(&custody_ref)? == custody
            && id(&metadata(hp, true)?) == id(&hm)
            && bound(&tr)? == t
            && bound(&cr)? == c
            && bound(&dr)? == d,
        "evidence changed before scope publication"
    );
    Ok(
        json!({"schema":"foundation-historical-bootstrap-bank-scope-v1","backend":"solana-v1.6.16","tag":"v1.6.16","solana_commit":"86c26f843276581509c3434acc2efbf4202c44e0","toolchain":"rustc 1.51.0 (2fd73fabe 2021-03-23)","root":ROOT,"unit":UNIT,"ledger":format!("{ROOT}/ledger"),"scratch":format!("{ROOT}/scratch"),"snapshot":format!("{ROOT}/input/{}",hp.file_name().unwrap().to_string_lossy()),"worker_source":WORKER,"worker_sha256":WORKER_SHA,"worker":format!("{ROOT}/historical-worker"),"probe":probe,"guard":guard,"mount_helper":mount,"reference":bank,"threads":4,"producer_cpus":"40-43","guard_cpu":44,"producer_ram_bytes":144u64<<30,"guard_ram_bytes":1u64<<30,"whole_tree_cap_bytes":104u64<<30,"evidence_cap_bytes":64u64<<20,"bindings":[input_row("bootstrap",held,&hm,format!("{ROOT}/input/{}",hp.file_name().unwrap().to_string_lossy())),input_row("genesis",genesis,&gm,format!("{ROOT}/ledger/genesis.tar.bz2"))],"actor":actor,"scope_preparer":preparer,"check_bank_output":preparer,"native_release":binding["native_release"],"accepted_observation":input["accepted_observation"],"source_revision":binding["source_revision"],"protected_inputs":{"parent_requalification":binding["parent_requalification"],"static_inputs":static_ref,"source":static_inputs["source"],"intake":custody_ref,"terminal":tr,"completion":cr,"drain":dr,"predecessor_boundary":static_inputs["predecessor_boundary"]},"replay_authorized":false,"publication_authorized":false,"normalized_history_accepted":false}),
    )
}
fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().collect();
    ensure!(args.len() == 2, "expected scope or compare; JSON on stdin");
    let mut b = Vec::new();
    io::stdin().take((32 << 20) + 1).read_to_end(&mut b)?;
    ensure!(b.len() <= 32 << 20, "input too large");
    let input: Value = serde_json::from_slice(&b)?;
    let out = match args[1].as_str() {
        "scope" => scope(&input)?,
        "compare" => compare_fields(&input["result"], &input["scope"], &input["invocation"])?,
        _ => anyhow::bail!("unknown command"),
    };
    println!("{}", serde_json::to_string(&out)?);
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    fn recovery() -> Value {
        json!({"schema":"foundation-212-91642648-parent-artifact-requalified-drain-v1","original_compilation_invocation":ORIGINAL,"original_compiler_result":"exit-code","original_compiler_success_claimed":false,"cargo_compilation_repeated":false,"qualification_invocation":"11111111111111111111111111111111","unit":"qa-foundation-212-91642648-parent-requalification-dec11-v2.service","pid1_success_cursor":"s=example;b=example","parent":reference(format!("{V}/horizon212-91642648-parent-requalification-dec11-v2/output/jetstreamer-node"),PARENT),"worker":reference(WORKER,WORKER_SHA),"effective_node_features":[],"locked_registry_packages":1171,"cargo_artifact_readback":{"all_declared_files_verified":true},"cgroup_drained":true,"mount_drained":true,"image_unchanged":true,"original_metadata_unchanged":true,"cold_bank_pending":true,"exact_runtime_namespace_preflight_pending":true,"consumer_check":{"loops":0,"matching_consumers":0},"tests":TESTS.into_iter().map(|k|(k.to_owned(),json!(1))).collect::<serde_json::Map<String,Value>>(),"probes":PROBES.into_iter().map(|k|(k.to_owned(),json!(1))).collect::<serde_json::Map<String,Value>>(),"replay_admitted":false,"publication_authorized":false})
    }
    #[test]
    fn retained_recovery_is_distinct_from_failed_compilation() {
        recovery_fields(&recovery()).unwrap();
        for key in [
            "schema",
            "original_compilation_invocation",
            "original_compiler_result",
            "original_compiler_success_claimed",
            "cargo_compilation_repeated",
            "qualification_invocation",
            "unit",
            "pid1_success_cursor",
            "parent",
            "worker",
            "effective_node_features",
            "locked_registry_packages",
            "cargo_artifact_readback",
            "cgroup_drained",
            "mount_drained",
            "image_unchanged",
            "original_metadata_unchanged",
            "cold_bank_pending",
            "exact_runtime_namespace_preflight_pending",
            "consumer_check",
            "tests",
            "probes",
            "replay_admitted",
            "publication_authorized",
        ] {
            let mut x = recovery();
            x[key] = Value::Null;
            assert!(recovery_fields(&x).is_err(), "{key}");
        }
        let mut x = recovery();
        x["qualification_invocation"] = json!(ORIGINAL);
        assert!(recovery_fields(&x).is_err());
    }
    fn sample() -> (Value, Value, Value) {
        let bank = json!({"slot":91635541,"bank_hash":"bank","accounts_hash":"accounts","last_blockhash":"last","capitalization":10,"transaction_count":20,"tick_height":30,"slot_complete":true,"next_write_version":100,"write_count":982});
        let scope = json!({"reference":bank});
        let result = json!({"schema":"foundation-historical-bootstrap-bank-probe-v1","invocation_id":"11111111111111111111111111111111","publication_authorized":false,"replay_entries_processed":0,"worker_handshake":{"backend_id":"solana-v1.6.16","solana_tag":"v1.6.16","solana_commit":"86c26f843276581509c3434acc2efbf4202c44e0","rust_toolchain":"rustc 1.51.0 (2fd73fabe 2021-03-23)","target":"x86_64-unknown-linux-gnu"},"reference":bank,"checkpoint":{ "slot":91635541,"bank_hash":"bank","accounts_hash":"accounts","last_blockhash":"last","capitalization":10,"transaction_count":20,"tick_height":30,"slot_complete":true,"next_write_version":90,"write_count":0},"comparison":{"consensus_match":true,"differing_consensus_fields":[],"write_version_cursor_match":false}});
        (scope, result, json!("11111111111111111111111111111111"))
    }
    #[test]
    fn cold_cursor_is_recorded_separately() {
        let (s, r, i) = sample();
        let c = compare_fields(&r, &s, &i).unwrap();
        assert_eq!(c["cold_minus_warm"], -10);
        assert_eq!(c["verified_normalized_history"], false);
    }
    #[test]
    fn cold_bank_rejects_each_consensus_drift_and_wrong_invocation() {
        let (s, r, i) = sample();
        for k in CONSENSUS {
            let mut x = r.clone();
            x["checkpoint"][k] = Value::Null;
            assert!(compare_fields(&x, &s, &i).is_err(), "{k}");
        }
        for k in [
            "schema",
            "invocation_id",
            "publication_authorized",
            "replay_entries_processed",
            "worker_handshake",
            "reference",
            "comparison",
        ] {
            let mut x = r.clone();
            x[k] = Value::Null;
            assert!(compare_fields(&x, &s, &i).is_err(), "{k}");
        }
        let mut x = r.clone();
        x["checkpoint"]["write_count"] = json!(1);
        assert!(compare_fields(&x, &s, &i).is_err());
    }
    #[test]
    fn native_transcript_requires_the_exact_test_execution() {
        let name = TESTS[0];
        let invocation = json!("11111111111111111111111111111111");
        let row = json!({"invocation":invocation,"timed_out":false,"argv":[name,"--exact","--test-threads=1"],"exit_code":0,
          "executable":"/work/target/release/deps/jetstreamer_node-8d028d5c94a235f2","executable_sha256":HARNESS_SHA,"cwd":"/tmp",
          "environment":{"PATH":"/usr/bin:/bin","LANG":"C","RUST_MIN_STACK":"67108864"},
          "stdout":format!("running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;"),"stderr":""});
        transcript(&row, name, true, &invocation).unwrap();
        for key in [
            "invocation",
            "timed_out",
            "argv",
            "exit_code",
            "executable",
            "executable_sha256",
            "cwd",
            "environment",
            "stdout",
            "stderr",
        ] {
            let mut wrong = row.clone();
            wrong[key] = Value::Null;
            assert!(
                transcript(&wrong, name, true, &invocation).is_err(),
                "{key}"
            );
        }
        let mut duplicate = row.clone();
        duplicate["stdout"] = json!(format!(
            "{}\ntest {name} ... ok",
            row["stdout"].as_str().unwrap()
        ));
        assert!(transcript(&duplicate, name, true, &invocation).is_err());
        assert!(transcript(&row, "foreign", true, &invocation).is_err());
    }
    #[test]
    fn cli_negative_probe_requires_its_expected_nonzero_result() {
        let invocation = json!("11111111111111111111111111111111");
        let row = json!({"invocation":invocation,"timed_out":false,"argv":["212","/tmp","--verify","--qualification-end-slot=bad"],"exit_code":2,
          "executable":"/work/target/release/jetstreamer-node","executable_sha256":PARENT,"cwd":"/tmp/epoch212-probe-private/run",
          "environment":{"PATH":"/usr/bin:/bin","LANG":"C","RUST_MIN_STACK":"67108864"},"stdout":"","stderr":"invalid --qualification-end-slot"});
        transcript(&row, "illegal-end", false, &invocation).unwrap();
        for key in [
            "invocation",
            "timed_out",
            "argv",
            "exit_code",
            "executable",
            "executable_sha256",
            "cwd",
            "environment",
            "stderr",
        ] {
            let mut wrong = row.clone();
            wrong[key] = Value::Null;
            assert!(
                transcript(&wrong, "illegal-end", false, &invocation).is_err(),
                "{key}"
            );
        }
        let mut wrong = row;
        wrong["exit_code"] = json!(0);
        assert!(transcript(&wrong, "illegal-end", false, &invocation).is_err());
    }
    #[test]
    fn mask_requires_actual_kernel_denial_and_empty_placeholder() {
        let row = json!({"path":WORKER,"regular":true,"bytes":0,"permission_bits":0,"read_bytes":0,"exec_errno":13,"identity_unchanged":true});
        worker_mask(&row).unwrap();
        for key in [
            "path",
            "regular",
            "bytes",
            "permission_bits",
            "read_bytes",
            "exec_errno",
            "identity_unchanged",
        ] {
            let mut wrong = row.clone();
            wrong[key] = Value::Null;
            assert!(worker_mask(&wrong).is_err(), "{key}");
        }
        let mut wrong = row;
        wrong["exec_errno"] = json!(2);
        assert!(worker_mask(&wrong).is_err());
    }
    #[test]
    fn only_canonical_foundation_observations_can_anchor_scope() {
        observation_path(&reference(
            "/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v931/completion.json",
            "a",
        ))
        .unwrap();
        for path in [
            "/tmp/horizon-foundation-seven-lane-v931/completion.json",
            "/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v/completion.json",
            "/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1x/completion.json",
            "/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v931/other.json",
        ] {
            assert!(observation_path(&reference(path, "a")).is_err(), "{path}");
        }
    }
    #[test]
    #[ignore = "requires the actual new recovery receipt and copied artifacts, never the retained image"]
    fn actual_recovery_preserves_failed_compilation_and_new_qualification() {
        let r = reference(
            RECOVERY,
            "7ce8ab32d3badd0a376bf52bdb735d79aca3eb3c6072afae277ca5e38868dfb7",
        );
        let d = verify_recovery(&r).unwrap();
        assert_eq!(
            d["qualification_invocation"],
            "f7d41657571a400aae760b9c9bf16956"
        );
        assert_eq!(d["original_compiler_success_claimed"], false);
    }
    #[test]
    fn valid_iid_is_not_null_zero_or_uppercase() {
        for v in [
            Value::Null,
            json!(""),
            json!("00000000000000000000000000000000"),
            json!("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"),
        ] {
            assert!(!iid(&v));
        }
        assert!(iid(&json!("1234567890abcdef1234567890abcdef")));
    }
}
