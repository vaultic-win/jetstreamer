//! Exact local scope for the independently assembled epoch 170 V5 archive.
#[allow(dead_code)]
#[path = "../horizon_epoch168_private_verify/custody.rs"]
mod custody;
#[allow(dead_code)]
#[path = "../horizon_epoch168_private_verify/scan.rs"]
mod scan;
#[allow(dead_code)]
#[path = "../horizon_epoch168_private_verify/scope.rs"]
mod scope;
mod verification170_scan;

use anyhow::{Context, Result, ensure};
use custody::{Bound, Opened, reference};
use serde_json::{Value, json};
use std::{fs, os::unix::fs::MetadataExt, path::Path, process::Command};

const ARCHIVE: &str = "/home/sol/.jetstreamer-private/epoch170-private-mixed-assembly-20261202-v1/output/epoch-170.private-v5.jet";
const ARCHIVE_SHA: &str = "122fc18c2b31949bbeb3e814de1e57fe5e23aa71745b24ebac652ad5e74afd9c";
const PROVENANCE: &str = "1b5c76e498e8e3463569fef690f8ead8a50071ec476bbdbfb2121257a69d269b";
const LENGTH: u64 = 118_963_571_025;
const DEVICE: u64 = 64512;
const INODE: u64 = 136195725;
const FIRST: u64 = 73_440_000;
const LAST: u64 = 73_871_999;
const PARENT: &str = "Hc5y2jk8Qtn2MPGvLg3ttWbq5F4ZpU2pDTSxJcJKceQw";
const TERMINAL: &str = "8TjaBurKTd1UA9pZ6rToZFAMLH211EnSy61o4ydiQ4ts";
const THREAD_STACK: u64 = 64 << 20;
const ASSEMBLY_UNIT: &str = "horizon-170-private-mixed-assembly-20261202-v1.service";
const ASSEMBLY_INVOCATION: &str = "688a25a90b594b53919c3b5fb32ef9d1";
const ASSEMBLY_REPORT: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-private-mixed-assembly-20261202-v1/ASSEMBLY.stdout";
const ASSEMBLY_REPORT_SHA: &str =
    "eecca947c79a977f35570721c4c20ff67512b714fe1dece7cba300b2fa5bfb15";
const ASSEMBLY_OBSERVER: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch170-private-mixed-assembly-20261202-v1/admission-tools-v1/assembly-170-admission";
const ASSEMBLY_OBSERVER_SHA: &str =
    "57547efc1e184261071fb4fc351da3ac21363b317423bd940f8595bccb5b9b33";
const PREPARATION: &str = "/home/sol/.jetstreamer-private/anza-epoch170-zero-copy-preflight-20261202.bOH6dLa6/proof/VERIFIER_COMMANDS.json";
const PREPARATION_SHA: &str = "dd13377685e546754727bee3d4fe6603357dcbe1826c281cdbfe0fa5a9c1a5ee";
const READER: &str = "35844779b046c2287edc90c0f60a72b2704d1573";
const ACCEPTANCE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/anza-current-reader-poh-20261202-v1/acceptance.json";
const ACCEPTANCE_SHA: &str = "6c907a85ed86ac43f8818e0bf35c78c95eef5f85feef03f18ae673d41e241f32";
const COMPILED: &str = "/var/lib/jetstreamer/horizon_runtime_data/anza-current-reader-poh-20261202-v1/reader-v1/COMPILED_INPUTS.json";
const COMPILED_SHA: &str = "3a716ebafc3082b400d048e381677d40a98c34b1e11f7ce9ee7ab7ff67bbd5b0";
const REPOSITORY: &str = "/home/sol/workspace/jetstreamer";
const BRANCH: &str = "refs/remotes/origin/account-updates";

fn fixed(path: &str, sha256: &str) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha256.into(),
    }
}

fn checked_output(cmd: &mut Command) -> Result<Vec<u8>> {
    let out = cmd.output()?;
    ensure!(
        out.status.success(),
        "{cmd:?} failed: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    Ok(out.stdout)
}

fn git(words: &[&str]) -> Result<String> {
    Ok(String::from_utf8(checked_output(
        Command::new("/usr/bin/git")
            .args([
                "-c",
                &format!("safe.directory={REPOSITORY}"),
                "-C",
                REPOSITORY,
            ])
            .args(words),
    )?)?)
}

fn current_reader(manifest: &Bound) -> Result<Value> {
    let doc = manifest.json()?;
    let inputs = doc["compiled_inputs"]
        .as_object()
        .context("reader compile inputs")?;
    ensure!(
        doc["commit"] == READER && inputs.len() == 176,
        "different reader compilation manifest"
    );
    let tip = git(&["rev-parse", BRANCH])?.trim().to_owned();
    git(&["merge-base", "--is-ancestor", READER, &tip])?;
    let mut lookup = vec!["ls-tree", "-r", &tip, "--"];
    lookup.extend(inputs.keys().map(String::as_str));
    let listed = git(&lookup)?;
    let blobs: std::collections::BTreeMap<_, _> = listed
        .lines()
        .map(|line| {
            let (meta, path) = line.split_once('\t').context("Git tree path")?;
            let blob = meta
                .strip_prefix("100644 blob ")
                .or_else(|| meta.strip_prefix("100755 blob "))
                .context("compiled input is not a regular Git file")?;
            Ok((path, blob))
        })
        .collect::<Result<_>>()?;
    for (path, expected) in inputs {
        ensure!(
            blobs.get(path.as_str()).copied() == expected.as_str(),
            "compiled reader input changed: {path}"
        );
    }
    // Cargo can change code selection and dependencies without changing a Rust input.
    let mut manifests = vec![
        "Cargo.toml".to_owned(),
        "Cargo.lock".to_owned(),
        ".cargo/config".to_owned(),
        ".cargo/config.toml".to_owned(),
    ];
    for package in [
        "jetstreamer-firehose",
        "jetstreamer-horizon",
        "jetstreamer-plugin",
        "jetstreamer-utils",
        "historical-runtime/v1_0_8/worker",
        "vendor/solana-program-runtime",
        "vendor/solana-runtime-3.1.12",
        "vendor/solana-svm",
    ] {
        manifests.extend(
            ["Cargo.toml", "Cargo.lock", "build.rs"].map(|file| format!("{package}/{file}")),
        );
    }
    let mut args = vec!["diff", "--no-ext-diff", "--name-only", READER, &tip, "--"];
    args.extend(manifests.iter().map(String::as_str));
    let changed = git(&args)?;
    ensure!(
        changed.is_empty(),
        "reader Cargo resolution or configuration changed: {changed}"
    );
    ensure!(
        git(&["rev-parse", BRANCH])?.trim() == tip,
        "fetched reader branch moved during comparison"
    );
    Ok(
        json!({"compiled_from":READER,"fetched_commit":tip,"compiled_inputs":inputs.len(),"compiled_manifest":manifest}),
    )
}

fn assembly() -> Result<Value> {
    let observer = fixed(ASSEMBLY_OBSERVER, ASSEMBLY_OBSERVER_SHA);
    observer.binary()?;
    let status: Value = serde_json::from_slice(&checked_output(
        Command::new(&observer.path).arg("observe"),
    )?)?;
    observer.binary()?;
    ensure!(
        status["phase"] == "assembled"
            && status["unit"] == ASSEMBLY_UNIT
            && status["invocation"] == ASSEMBLY_INVOCATION
            && status["guard_drained"] == true
            && status["publication_authorized"] == false
            && status["resource_credit_bytes"] == 0
            && status["output"]
                == json!({"path":ARCHIVE,"bytes":LENGTH,"device":DEVICE,
                "inode":INODE,"sha256":ARCHIVE_SHA,"report":fixed(ASSEMBLY_REPORT,ASSEMBLY_REPORT_SHA)}),
        "different native assembly terminal or private archive"
    );
    Ok(status)
}

fn archive() -> Result<Opened> {
    let path = Path::new(ARCHIVE);
    let opened = Opened::open(path)?;
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.dev() == DEVICE && m.ino() == INODE && opened.start.len == LENGTH && m.mode() == 0o100400,
        "different assembled archive identity"
    );
    opened.unchanged()?;
    Ok(opened)
}

fn check_successor(edge: &Value) -> Result<()> {
    let request = &edge["request"];
    let response = &edge["response"];
    ensure!(
        request["method"] == "getBlock"
            && request["id"] == LAST + 1
            && request["params"][0] == LAST + 1
            && request["params"][1]["commitment"] == "finalized"
            && response["id"] == request["id"]
            && response.get("error").is_none()
            && response["result"]["parentSlot"] == LAST
            && response["result"]["previousBlockhash"] == TERMINAL,
        "different finalized successor edge"
    );
    Ok(())
}

fn inspect_scope() -> Result<Value> {
    let opened = archive()?;
    let prep = fixed(PREPARATION, PREPARATION_SHA);
    let prepared = prep.json()?;
    let accepted = fixed(ACCEPTANCE, ACCEPTANCE_SHA);
    let receipt = accepted.json()?;
    let manifest = fixed(COMPILED, COMPILED_SHA);
    let verifier = reference(&receipt, "full_verifier")?;
    let pipeline = reference(&receipt, "pipeline")?;
    let successor = reference(&prepared, "right_boundary_rpc")?;
    ensure!(
        prepared["epoch"] == 170
            && prepared["assembly_invocation"] == ASSEMBLY_INVOCATION
            && prepared["launch_authorized"] == false
            && prepared["publication_authorized"] == false
            && prepared["reader_commit"] == READER
            && receipt["reader_commit"] == READER
            && receipt["full_and_plugin_capabilities_accepted"] == true
            && receipt["source_artifact_correspondence_accepted"] == true
            && receipt["minimum_thread_stack_bytes"] == THREAD_STACK
            && reference(&prepared, "verifier")? == verifier
            && reference(&prepared, "pipeline")? == pipeline
            && receipt["source_build_evidence"]
                .as_array()
                .context("reader sources")?
                .contains(&json!(manifest)),
        "different accepted reader or verification preparation"
    );
    check_successor(&successor.json()?)?;
    let native = assembly()?;
    verifier.binary()?;
    pipeline.binary()?;
    let branch = current_reader(&manifest)?;
    opened.unchanged()?;
    Ok(json!({
        "schema":"horizon-170-private-v5-native-verification-scope-v1","epoch":170,
        "scope_preparation":prep,"assembly":native,"archive_stamp":opened.start,"archive_sha256":ARCHIVE_SHA,
        "expected_provenance_sha256":PROVENANCE,"reader_acceptance":accepted,"reader_branch":branch,
        "pipeline":pipeline,"verifier":verifier,"minimum_thread_stack_bytes":THREAD_STACK,
        "first_slot":FIRST,"last_slot":LAST,"parent":{"slot":FIRST-1,"blockhash":PARENT},
        "terminal":{"slot":LAST,"blockhash":TERMINAL,"finalized_successor":successor},
        "archive_digest_recomputed":false,"full_verification_completed":false,
        "launch_authorized":false,"publication_authorized":false,
    }))
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let value = match args
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>()
        .as_slice()
    {
        ["scope"] => inspect_scope()?,
        ["run", admission, sha] => verification170_scan::run(fixed(admission, sha))?,
        ["review", scan, sha] => verification170_scan::review(fixed(scan, sha))?,
        _ => anyhow::bail!(
            "usage: verification170 scope | run ADMISSION SHA256 | review SCAN SHA256"
        ),
    };
    println!("{}", serde_json::to_string_pretty(&value)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_only_the_exact_finalized_successor() {
        let mut edge = json!({
            "request":{"method":"getBlock","id":LAST+1,"params":[LAST+1,{"commitment":"finalized"}]},
            "response":{"id":LAST+1,"result":{"parentSlot":LAST,"previousBlockhash":TERMINAL}},
        });
        check_successor(&edge).unwrap();
        edge["request"]["params"][1]["commitment"] = json!("confirmed");
        assert!(check_successor(&edge).is_err());
        edge["request"]["params"][1]["commitment"] = json!("finalized");
        edge["response"]["result"]["parentSlot"] = json!(LAST - 1);
        assert!(check_successor(&edge).is_err());
        edge["response"]["result"]["parentSlot"] = json!(LAST);
        edge["response"]["result"]["previousBlockhash"] = json!(PARENT);
        assert!(check_successor(&edge).is_err());
    }
}
