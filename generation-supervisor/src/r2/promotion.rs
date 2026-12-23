//! Independent receipt acceptance, including the *entire* local and public
//! plugin envelopes. The read-only adapter cannot create a ready marker.
use super::*;
mod archived;
mod hash;
mod tail_peers;
pub(crate) use archived::{checked_saved, save_delivery_evidence, saved_documents};
pub(crate) use tail_peers::TailPeers;

type Documents<'a> = dyn Fn(&Bound) -> Result<Vec<u8>> + 'a;
fn document(resolve: &Documents<'_>, pin: &Bound) -> Result<Value> {
    Ok(serde_json::from_slice(&resolve(pin)?)?)
}
use base64::{Engine, engine::general_purpose::STANDARD};
use md5::Md5;
use serde_json::{Value, json};

#[derive(Debug, Clone, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct ArchiveReceipt {
    pub schema: String,
    pub bucket: String,
    pub epoch: u64,
    pub archive_key: String,
    pub checksum_key: String,
    pub archive_length: u64,
    pub archive_sha256: String,
    pub archive_etag: String,
    pub multipart_part_size: u64,
    pub r2_composite_sha256: Option<String>,
    pub remote_sha256_readback: bool,
    pub current_reader_playback: Bound,
    pub verified_unix_seconds: u64,
}

pub fn parse_archive_receipt(bytes: &[u8], epoch: u64) -> Result<ArchiveReceipt> {
    ensure!(bytes.len() < 1024 * 1024, "oversized delivery receipt");
    let r: ArchiveReceipt = serde_json::from_slice(bytes)?;
    ensure!(
        serde_json::from_slice::<Value>(bytes)? == json!(r),
        "missing receipt field"
    );
    ensure!(
        r.schema == "jetstreamer-horizon-r2-receipt-v1"
            && r.bucket == BUCKET
            && r.epoch == epoch
            && r.archive_key == archive_key(epoch)?
            && r.checksum_key == checksum_key(epoch)?
            && r.archive_length > 0
            && lower_hex(&r.archive_sha256, 64)
            && r.remote_sha256_readback
            && r.verified_unix_seconds > 0
            && (5 << 20..=5120u64 << 20).contains(&r.multipart_part_size)
            && r.archive_length.div_ceil(r.multipart_part_size) <= 10_000,
        "invalid R2 archive receipt"
    );
    etag(&r.archive_etag)?;
    r.current_reader_playback.validate()?;
    Ok(r)
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct VerifiedDelivery {
    pub epoch: u64,
    pub destination: Destination,
    pub receipt: Bound,
    pub local: Bound,
    pub remote: Bound,
    pub reader_plan: Bound,
    pub pair: Pair,
    pub archive_sha256: String,
    pub sidecar_body_sha256: String,
    pub stream_digest: String,
    pub verified_unix_seconds: u64,
}

fn bound(v: &Value) -> Result<Bound> {
    Ok(serde_json::from_value(v.clone())?)
}
fn read(b: &Bound) -> Result<Value> {
    Ok(serde_json::from_slice(&b.read()?)?)
}
#[cfg(test)]
fn evidence(v: &Value) -> Result<Value> {
    read(&bound(v)?)
}
fn checked_list(v: &Value) -> Result<()> {
    let list = v.as_array().context("proof references missing")?;
    ensure!(!list.is_empty(), "empty proof list");
    for item in list {
        bound(item)?.verify()?;
    }
    Ok(())
}
fn pin(path: PathBuf) -> Result<Bound> {
    let f = open_file(&path)?;
    let mut bytes = Vec::new();
    f.take(1_048_577).read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= 1_048_576, "oversized acceptance");
    Ok(Bound {
        path,
        sha256: digest(&bytes),
    })
}

fn blockhash(v: &Value) -> Result<&str> {
    let value = v.as_str().context("missing blockhash")?;
    ensure!(
        value.len() <= 44 && bs58::decode(value).into_vec()?.len() == 32,
        "invalid blockhash"
    );
    Ok(value)
}

// Archived landings move six receipt files into the journal. Their plans,
// qualifications and finalized RPC inputs must still resolve on disk. Only
// the sealed historical neighbor packet owns private copies of those inputs.
#[derive(Clone, Copy)]
enum Reader<'a> {
    Running,
    Historical,
    Tail(&'a TailPeers),
}

impl Reader<'_> {
    fn read(self, pin: &Bound) -> Result<Value> {
        match self {
            Self::Tail(packet) => serde_json::from_slice(&packet.read(pin)?).map_err(Into::into),
            _ => read(pin),
        }
    }

    fn check_refs(self, refs: &Value) -> Result<()> {
        let Self::Tail(packet) = self else {
            return checked_list(refs);
        };
        let list = refs.as_array().context("missing peer RPC inputs")?;
        ensure!(list.len() == 8, "wrong peer RPC inputs");
        for entry in list {
            packet.read(&bound(entry)?)?;
        }
        Ok(())
    }
}

fn verifier_args(d: &Delivery, plan: &Value, threads: u64) -> Result<Vec<String>> {
    full_args(d, plan, threads, Reader::Running)
}

fn full_args(d: &Delivery, plan: &Value, threads: u64, reader: Reader<'_>) -> Result<Vec<String>> {
    let n = d.epoch;
    let expected = reader.read(&bound(&plan["epoch_expectations"][n.to_string()])?)?;
    let first = n * SLOTS;
    let last = first + SLOTS - 1;
    let parent = expected["parent_slot"].as_u64().context("parent")?;
    let terminal = expected["terminal_slot"].as_u64().context("terminal")?;
    ensure!(
        expected["epoch"] == n && parent < first && (first..=last).contains(&terminal),
        "wrong parent or terminal"
    );
    let parent_hash = blockhash(&expected["parent_blockhash"])?;
    let tail_hash = blockhash(&expected["terminal_blockhash"])?;
    let refs = &expected["independent_evidence"];
    reader.check_refs(refs)?;
    let mut args = vec![
        absolute(&d.directory.join(archive_key(n)?))?.into(),
        "--full".into(),
        "--threads".into(),
        threads.to_string(),
        "--anchor".into(),
        parent.to_string(),
        parent_hash.into(),
        "--expected-terminal".into(),
        terminal.to_string(),
        tail_hash.into(),
    ];
    let s = &expected["successor"];
    if terminal == last {
        ensure!(
            expected["schema"] == "horizon-current-reader-epoch-expectation-v1" && s.is_null(),
            "unexpected boundary evidence"
        );
    } else {
        let slot = s["slot"].as_u64().context("unproved skipped tail")?;
        let req = reader.read(&bound(&s["request"])?)?;
        let response = reader.read(&bound(&s["response"])?)?;
        let members = refs.as_array().context("boundary evidence")?;
        ensure!(
            expected["schema"] == "horizon-current-reader-epoch-expectation-v2"
                && slot > last
                && members.contains(&s["request"])
                && members.contains(&s["response"])
                && req["endpoint"] == "https://api.mainnet-beta.solana.com"
                && req["response_sha256"] == s["response"]["sha256"]
                && req["request"]["jsonrpc"] == "2.0"
                && req["request"]["method"] == "getBlock"
                && req["request"]["params"]
                    == json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
                && response["jsonrpc"] == "2.0"
                && response["id"].is_u64()
                && response["id"] == req["request"]["id"]
                && response.get("error").is_none()
                && response["result"]["parentSlot"] == terminal
                && response["result"]["previousBlockhash"] == tail_hash,
            "invalid finalized successor evidence"
        );
        blockhash(&response["result"]["blockhash"])?;
        args.extend([
            "--expected-successor".into(),
            slot.to_string(),
            terminal.to_string(),
            tail_hash.into(),
        ]);
    }
    if !expected["provenance_sha256"].is_null() {
        let hash = expected["provenance_sha256"]
            .as_str()
            .context("provenance")?;
        ensure!(lower_hex(hash, 64), "invalid provenance");
        args.extend(["--expected-provenance-sha256".into(), hash.into()]);
    }
    Ok(args)
}

pub fn validate_plugin(
    report: &Value,
    epoch: u64,
    source: &str,
    argv: &[String],
    workers: u64,
) -> Result<()> {
    campaign(epoch)?;
    let first = epoch * SLOTS;
    let last = first + SLOTS - 1;
    let r = &report["report"];
    ensure!(
        report["schema"] == "jetstreamer-horizon-plugin-playback-v1"
            && report["full_epoch_verified"] == true
            && report["source"] == source
            && report["invocation"] == json!(argv)
            && report["expected_first_slot"] == first
            && report["expected_last_slot"] == last
            && r["epoch"] == epoch
            && r["first_slot"] == first
            && r["last_slot"] == last
            && r["slots"] == SLOTS
            && workers > 0
            && r["worker_count"] == workers
            && r["blocks"]
                .as_u64()
                .zip(r["skipped"].as_u64())
                .and_then(|(a, b)| a.checked_add(b))
                == Some(SLOTS),
        "playback did not finalize the exact epoch and invocation"
    );
    for k in [
        "entries",
        "transactions",
        "transaction_updates",
        "orphan_updates",
        "epoch_updates",
        "account_data_bytes",
    ] {
        ensure!(r[k].is_u64(), "missing or invalid plugin counter {k}");
    }
    let _: [u8; 32] = serde_json::from_value(r["stream_digest"].clone())?;
    Ok(())
}

fn playback(
    d: &Delivery,
    dir: &Path,
    plan: &Value,
    run: &Value,
    inventory: Option<&Bound>,
    resolve: &Documents<'_>,
) -> Result<()> {
    let t = plan["threads"].as_u64().context("reader threads")?;
    let local = inventory.is_none();
    let source = if local {
        absolute(&d.directory)?
    } else {
        PUBLIC_ORIGIN
    };
    let report = bound(&run["report_binding"])?;
    ensure!(
        report.path
            == dir.join(if local {
                "local-plugin.json"
            } else {
                "remote-plugin.json"
            })
            && run["pipeline"] == plan["pipeline"]
            && run["process_exit_code"] == 0
            && document(resolve, &report)? == run["report"],
        "plugin artifact, exit or result changed"
    );
    let mut argv = vec![
        absolute(&bound(&plan["pipeline"])?.path)?.into(),
        d.epoch.to_string(),
        source.into(),
        "--verify-only".into(),
        "--threads".into(),
        t.to_string(),
        "--verification-report".into(),
        absolute(&report.path)?.into(),
    ];
    if let Some(inv) = inventory {
        argv.extend(["--archive-inventory".into(), absolute(&inv.path)?.into()]);
    }
    ensure!(run["invocation"] == json!(argv), "wrong plugin invocation");
    validate_plugin(&run["report"], d.epoch, source, &argv, t)
}

/// Bind a live public reader to its uploader and completed local run. This
/// projection never reads archive bytes, walks parts or accepts a delivery.
/// It returns the local report's transaction count for an estimated rate.
pub(crate) fn public_playback_inputs(
    plan: &SupervisorPlan,
    verify: bool,
    uploader: u32,
    dir: &Path,
    scratch: &Path,
) -> Result<u64> {
    playback_inputs(plan, verify, uploader, dir, Some(scratch), None)
}

/// Readback has no reader argv. Require a unique scratch directory for
/// this uploader, with its creation nonce inside this operation's window.
pub(crate) fn readback_transactions(
    plan: &SupervisorPlan,
    verify: bool,
    uploader: u32,
    dir: &Path,
) -> Result<u64> {
    playback_inputs(plan, verify, uploader, dir, None, None)
}

/// Establish local PoH confidence independently of the later upload, byte
/// readback, public playback, checksum commit and delivery receipt.
pub(crate) fn local_verified(
    plan: &SupervisorPlan,
    verify: bool,
    uploader: u32,
    dir: &Path,
) -> Result<Value> {
    let mut local = Value::Null;
    playback_inputs(plan, verify, uploader, dir, None, Some(&mut local))?;
    ensure!(local.is_object(), "missing local evidence");
    Ok(local)
}

fn playback_inputs(
    plan: &SupervisorPlan,
    verify: bool,
    uploader: u32,
    dir: &Path,
    public: Option<&Path>,
    local_proof: Option<&mut Value>,
) -> Result<u64> {
    journal::private_dir(dir)?;
    let d = &plan.delivery;
    let expected = plan.body(verify)?.1;
    // Read each small, privately committed document once per observation.
    let committed = |path: &Path| -> Result<Vec<u8>> {
        let mut f = open_file(path)?;
        let m = f.metadata()?;
        ensure!(
            m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o777 == 0o400
                && m.len() <= 1 << 20,
            "unsafe playback input"
        );
        let mut bytes = vec![0; m.len() as usize];
        f.read_exact(&mut bytes)?;
        ensure!(
            stamp(&m) == stamp(&f.metadata()?) && stamp(&m) == stamp(&open_file(path)?.metadata()?),
            "playback input changed"
        );
        Ok(bytes)
    };
    ensure!(
        uploader > 1
            && (!verify || plan.staged_etag.is_some())
            && committed(&dir.join("plan.json"))? == expected,
        "wrong playback operation"
    );
    let hash = digest(&expected);
    let mut last = 0;
    let mut event = |name: &str| -> Result<(u64, Value)> {
        let bytes = committed(&dir.join(format!("{name}.json")))?;
        let v: Value = serde_json::from_slice(&bytes)?;
        let at = v["at_unix_millis"].as_u64().context("missing event time")?;
        ensure!(
            v["event"] == name && v["plan_sha256"] == hash && at > 0 && at >= last,
            "unbound or unordered playback event"
        );
        last = at;
        Ok((at, v["detail"].clone()))
    };
    let (started, owner) = event("started")?;
    ensure!(owner["pid"] == uploader, "different uploader");
    let (accepted_at, accepted) = event("local-accepted")?;
    let key = archive_key(plan.epoch)?;
    let checksum = checksum_key(plan.epoch)?;
    ensure!(
        accepted["sha256"] == plan.archive_sha256
            && accepted["archive"]["length"] == plan.archive_length,
        "different accepted archive"
    );
    for (field, name) in [("archive", &key), ("checksum", &checksum)] {
        let m = open_file(&d.directory.join(name))?.metadata()?;
        ensure!(
            accepted[field]
                == json!({"device":m.dev(),"inode":m.ino(),"length":m.len(),
                "modified_seconds":m.mtime(),"modified_nanoseconds":m.mtime_nsec()}),
            "accepted local file changed"
        );
    }
    let absent = |path: PathBuf| -> Result<()> {
        ensure!(
            matches!(path.symlink_metadata(), Err(e) if e.kind() == std::io::ErrorKind::NotFound),
            "unexpected playback artifact"
        );
        Ok(())
    };
    let reader = read(&d.reader_plan)?;
    let threads = reader["threads"].as_u64().context("reader threads")?;
    let prefix = format!("epoch-{}-{uploader}-", plan.epoch);
    let root = Path::new(
        reader["scratch_directory"]
            .as_str()
            .context("missing reader scratch")?,
    );
    journal::private_dir(root)?;
    let matched;
    let scratch = if let Some(path) = public {
        path
    } else {
        let mut candidate = None;
        for (i, item) in std::fs::read_dir(root)?.enumerate() {
            ensure!(i < 64, "reader scratch listing too large");
            let entry = item?;
            if entry
                .file_name()
                .as_encoded_bytes()
                .starts_with(prefix.as_bytes())
            {
                ensure!(candidate.is_none(), "ambiguous reader scratch");
                candidate = Some(entry.path());
            }
        }
        matched = candidate.context("missing reader scratch")?;
        matched.as_path()
    };
    journal::private_dir(scratch)?;
    let nonce = scratch
        .file_name()
        .and_then(|n| n.to_str())
        .and_then(|n| n.strip_prefix(&prefix))
        .context("wrong reader scratch")?
        .parse::<std::num::NonZeroU128>()?;
    let created = u64::try_from(nonce.get() / 1_000_000)?;
    ensure!(
        reader["schema"] == "horizon-current-reader-plan-v1"
            && (1..=32).contains(&threads)
            && scratch == root.join(format!("{prefix}{nonce}"))
            && (started..=accepted_at).contains(&created)
            && reader["maximum_archive_bytes"]
                .as_u64()
                .is_some_and(|n| n >= plan.archive_length),
        "different public reader"
    );
    let local: Value = serde_json::from_slice(&committed(&scratch.join("local-acceptance.json"))?)?;
    // The final landing checks the boundary proof. Here we need only the
    // archive and thread binding, without reopening independent RPC records.
    let full = &local["full_invocation"];
    ensure!(
        local["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local["reader_plan"] == json!(d.reader_plan)
            && local["full_verifier"] == reader["full_verifier"]
            && local["full_exit_code"] == 0
            && full[0] == json!(d.directory.join(&key))
            && full[1] == "--full"
            && full[2] == "--threads"
            && full[3].as_str() == Some(threads.to_string().as_str())
            && full[4] == "--anchor"
            && full[7] == "--expected-terminal",
        "different local acceptance"
    );
    playback(d, scratch, &reader, &local["local_playback"], None, &|b| {
        let bytes = committed(&b.path)?;
        ensure!(digest(&bytes) == b.sha256, "local plugin report changed");
        Ok(bytes)
    })?;
    if let Some(proof) = local_proof {
        ensure!(
            full == &json!(verifier_args(d, &reader, threads)?),
            "different PoH boundaries"
        );
        absent(dir.join("disarmed"))?;
        let sha = digest(&serde_json::to_vec(&json!([hash, accepted, local]))?);
        *proof = json!({"archive_sha256":plan.archive_sha256, "operation":plan.operation_id,
                      "at":accepted_at/1000,"verification_sha256":sha});
        return Ok(0);
    }
    let staged_tag = if let Some(tag) = &plan.staged_etag {
        for name in ["create-intent", "upload-id", "part-1", "complete-intent"] {
            absent(dir.join(format!("{name}.json")))?;
        }
        tag.clone()
    } else {
        let part = d.part_size_mib << 20;
        let (_, create) = event("create-intent")?;
        let (_, complete) = event("complete-intent")?;
        ensure!(
            create == plan.create_intent()?
                && complete["key"] == key
                && complete["parts"] == plan.archive_length.div_ceil(part)
                && plan.completion_matches(&complete),
            "different multipart intent"
        );
        complete["etag"]
            .as_str()
            .context("missing ETag")?
            .to_owned()
    };
    etag(&staged_tag)?;
    let (_, staged) = event("staged")?;
    ensure!(
        staged["etag"] == staged_tag && staged["length"] == plan.archive_length,
        "different staged object"
    );
    let verified_at = if public.is_some() {
        let (at, verified) = event("bytes-verified")?;
        ensure!(
            verified
                == json!({"etag":staged_tag,
                "length":plan.archive_length,"sha256":plan.archive_sha256}),
            "different verified object"
        );
        Some(at)
    } else {
        None
    };

    let inventory_path = scratch.join("public-archive-inventory.json");
    if let Some(at) = verified_at {
        let inventory: Value = serde_json::from_slice(&committed(&inventory_path)?)?;
        let observed = inventory["observed_at"]
            .as_u64()
            .context("inventory time")?;
        ensure!(
            observed > 0
                && observed >= at / 1000
                && inventory
                    == json!({"schema":"horizon-r2-chronological-audit-inventory-v1",
                "bucket":BUCKET,"observed_at":observed,
                "objects":[{"epoch":plan.epoch,"key":key,"bytes":plan.archive_length,
                    "etag":format!("\"{staged_tag}\"")}]}),
            "different public inventory"
        );
    } else {
        absent(inventory_path)?;
        absent(dir.join("bytes-verified.json"))?;
    }
    for name in [
        "disarmed",
        "playback-verified.json",
        "commit-intent.json",
        "marker-response.json",
        "receipt.json",
    ] {
        absent(dir.join(name))?;
    }
    absent(scratch.join("remote-playback-acceptance.json"))?;
    absent(scratch.join("remote-plugin.json"))?;
    local["local_playback"]["report"]["report"]["transactions"]
        .as_u64()
        .context("missing local transaction count")
}

// Both sets are used by the upstream qualified reader. The narrow set is
// permitted only with the full utility-library input inventory.
const COMMON_INPUTS: &[&str] = &[
    "Cargo.toml",
    "Cargo.lock",
    ".cargo",
    "build.rs",
    "rust-toolchain",
    "rust-toolchain.toml",
    "vendor",
    "src",
    "jetstreamer-horizon",
    "jetstreamer-firehose",
    "jetstreamer-plugin",
    "historical-runtime/v1_0_8/worker/src/poh_backend.rs",
];
const UTILITY_INPUTS: &[&str] = &[
    "Cargo.toml",
    "build.rs",
    "build_support",
    "src/lib.rs",
    "src/clickhouse.rs",
    "src/horizon_legacy_shred.rs",
    "src/horizon_legacy_entry.rs",
    "src/horizon_legacy_poh.rs",
    "src/horizon_legacy_source.rs",
    "src/horizon_legacy_bundle.rs",
    "src/horizon_legacy_acquisition.rs",
    "src/horizon_legacy_byte_diagnostic.rs",
    "src/horizon_legacy_recovery.rs",
    "src/horizon_legacy_v1_5_6.rs",
    "src/horizon_ledger_tar.rs",
    "src/horizon_ledger_bzip.rs",
];

pub(super) fn validate_acceptances(
    d: &Delivery,
    receipt: &ArchiveReceipt,
    remote: &Value,
    dir: &Path,
    local: &Value,
) -> Result<()> {
    validate_documents(
        d,
        receipt,
        remote,
        dir,
        local,
        Reader::Running,
        &Bound::read,
    )
}

fn validate_documents(
    d: &Delivery,
    receipt: &ArchiveReceipt,
    remote: &Value,
    dir: &Path,
    local: &Value,
    reader: Reader<'_>,
    resolve: &Documents<'_>,
) -> Result<()> {
    let plan = reader.read(&d.reader_plan)?;
    let q = reader.read(&bound(&plan["qualification"])?)?;
    let commit = plan["reader_commit"].as_str().context("reader commit")?;
    let threads = plan["threads"].as_u64().context("reader threads")?;
    ensure!(
        plan["schema"] == "horizon-current-reader-plan-v1"
            && lower_hex(commit, 40)
            && (1..=32).contains(&threads)
            && plan["minimum_free_bytes"].as_u64().is_some_and(|n| n > 0)
            && plan["origin_url"]
                .as_str()
                .is_some_and(|v| v.starts_with("git@") || v.starts_with("ssh://"))
            && plan["repository"]
                .as_str()
                .is_some_and(|v| absolute(Path::new(v)).is_ok())
            && (q["minimum_thread_stack_bytes"].is_null()
                || q["minimum_thread_stack_bytes"]
                    .as_u64()
                    .is_some_and(|n| (2 << 20..=64 << 20).contains(&n)))
            && plan["maximum_archive_bytes"]
                .as_u64()
                .is_some_and(|n| n >= receipt.archive_length)
            && q["schema"] == "horizon-current-reader-main-acceptance-v1"
            && q["reader_commit"] == commit
            && q["full_verifier"] == plan["full_verifier"]
            && q["pipeline"] == plan["pipeline"]
            && q["source_artifact_correspondence_accepted"] == true
            && q["full_and_plugin_capabilities_accepted"] == true,
        "reader qualification mismatch"
    );
    for field in ["cargo_features", "rustc_flags"] {
        ensure!(
            q[field]
                .as_array()
                .is_some_and(|a| a.iter().all(|v| v.as_str().is_some_and(|s| !s.is_empty()))),
            "missing reader build flags"
        );
    }
    let scratch = Path::new(
        plan["scratch_directory"]
            .as_str()
            .context("missing reader scratch")?,
    );
    ensure!(
        dir.parent() == Some(scratch)
            && dir
                .file_name()
                .and_then(|s| s.to_str())
                .is_some_and(|s| s.starts_with(&format!("epoch-{}-", d.epoch))),
        "evidence outside bound epoch scratch"
    );
    // A historical boundary reuses already accepted executable pins.
    // Rehash those binaries for real acceptance and retirement.
    if matches!(reader, Reader::Running) {
        checked_list(&q["source_build_evidence"])?;
        for key in ["full_verifier", "pipeline"] {
            let b = bound(&q[key])?;
            b.verify()?;
            ensure!(
                b.path.metadata()?.mode() & 0o111 != 0,
                "reader is not executable"
            );
        }
    }
    ensure!(
        local["schema"] == "horizon-current-reader-local-acceptance-v1"
            && local["reader_plan"] == json!(d.reader_plan)
            && local["full_verifier"] == plan["full_verifier"]
            && local["full_exit_code"] == 0
            && local["full_invocation"] == json!(full_args(d, &plan, threads, reader)?)
            && local["minimum_thread_stack_bytes"] == q["minimum_thread_stack_bytes"],
        "local verification mismatch"
    );
    ensure!(
        remote["schema"] == "horizon-r2-current-reader-playback-acceptance-v1"
            && remote["epoch"] == d.epoch
            && remote["reader_commit"] == commit
            && remote["reader_plan"] == json!(d.reader_plan)
            && remote["qualification"] == plan["qualification"]
            && remote["minimum_thread_stack_bytes"] == q["minimum_thread_stack_bytes"]
            && remote["readiness_sidecar_committed"] == false
            && remote["verified_unix_seconds"]
                .as_u64()
                .is_some_and(|n| n > 0 && n <= receipt.verified_unix_seconds)
            && remote["local_playback"] == local["local_playback"],
        "remote verification mismatch"
    );
    match reader {
        Reader::Tail(packet) => packet.review(d.epoch, local, remote)?,
        Reader::Running | Reader::Historical => check_reader_scope(local, remote)?,
    }
    let public = &remote["remote_playback"];
    ensure!(
        public["public_origin"] == PUBLIC_ORIGIN
            && public["object"]
                == json!({
                    "bucket":BUCKET,"key":receipt.archive_key,"length":receipt.archive_length,
                    "etag":receipt.archive_etag,"sha256":receipt.archive_sha256
                }),
        "wrong public archive identity"
    );
    let inv = bound(&public["archive_inventory"])?;
    let inventory = document(resolve, &inv)?;
    ensure!(
        inv.path == dir.join("public-archive-inventory.json")
            && inventory["schema"] == "horizon-r2-chronological-audit-inventory-v1"
            && inventory["bucket"] == BUCKET
            && inventory["observed_at"]
                .as_u64()
                .is_some_and(|n| n > 0 && n <= receipt.verified_unix_seconds)
            && inventory["objects"]
                == json!([{"epoch":d.epoch,"key":receipt.archive_key,"bytes":receipt.archive_length,
            "etag":format!("\"{}\"",receipt.archive_etag)}]),
        "playback not pinned to this object"
    );
    playback(d, dir, &plan, &local["local_playback"], None, resolve)?;
    playback(d, dir, &plan, &public["playback"], Some(&inv), resolve)?;
    ensure!(
        local["local_playback"]["report"]["report"] == public["playback"]["report"]["report"],
        "plugin counters or stream digest differ"
    );
    Ok(())
}

fn check_reader_scope(local: &Value, remote: &Value) -> Result<()> {
    let compared = &remote["compared_reader_paths"];
    let paths = compared
        .as_array()
        .context("missing reader recheck scope")?;
    ensure!(
        COMMON_INPUTS.iter().all(|p| paths.contains(&json!(p)))
            && (paths.contains(&json!("jetstreamer-utils"))
                || UTILITY_INPUTS
                    .iter()
                    .all(|p| paths.contains(&json!(format!("jetstreamer-utils/{p}"))))),
        "incomplete reader recheck"
    );
    for (proof, field) in [
        (local, "fetched_branch_commit"),
        (remote, "fetched_branch_commit_before_sidecar"),
    ] {
        ensure!(
            proof[field].as_str().is_some_and(|s| lower_hex(s, 40))
                && proof["source_equivalence"]["schema"]
                    == "horizon-reader-byte-identical-source-v1"
                && proof["source_equivalence"]["compared_paths"] == *compared,
            "reader inputs changed or require independent qualification"
        );
    }
    Ok(())
}

/// Read a boundary from an already committed controller delivery. This does
/// not grant landing credit, execute a reader or require an archive inode.
/// Both peers must be undisputed and in the same enrolled destination.
pub fn checked_boundary(proof: &Value, epoch: u64) -> Result<Value> {
    checked_output(proof, epoch, None)
}

pub(crate) fn checked_output(proof: &Value, epoch: u64, archive: Option<&Path>) -> Result<Value> {
    checked_documents(proof, epoch, archive, &Bound::read)
}

fn checked_documents(
    proof: &Value,
    epoch: u64,
    archive: Option<&Path>,
    resolve: &Documents<'_>,
) -> Result<Value> {
    check_with_reader(proof, epoch, archive, resolve, Reader::Historical)
}

fn check_with_reader(
    proof: &Value,
    epoch: u64,
    archive: Option<&Path>,
    resolve: &Documents<'_>,
    reader: Reader<'_>,
) -> Result<Value> {
    campaign(epoch)?;
    let destination: Destination = serde_json::from_value(proof["destination"].clone())?;
    destination.validate()?;
    let pair: Pair = serde_json::from_value(proof["pair"].clone())?;
    let receipt = bound(&proof["receipt"])?;
    let r = parse_archive_receipt(&resolve(&receipt)?, epoch)?;
    verify_remote(&r, &pair)?;
    let local = bound(&proof["local"])?;
    let remote = document(resolve, &r.current_reader_playback)?;
    let reports = r
        .current_reader_playback
        .path
        .parent()
        .context("reader evidence")?;
    ensure!(
        proof["epoch"] == epoch
            && proof["archive_sha256"] == r.archive_sha256
            && proof["verified_unix_seconds"] == r.verified_unix_seconds
            && proof["sidecar_body_sha256"] == digest(&checksum_bytes(epoch, &r.archive_sha256)?)
            && proof["remote"] == json!(r.current_reader_playback)
            && receipt.path.file_name().and_then(|v| v.to_str())
                == Some(&format!("epoch-{epoch}.r2.json"))
            && local.path == reports.join("local-acceptance.json")
            && r.current_reader_playback.path == reports.join("remote-playback-acceptance.json"),
        "foreign delivery or changed receipt"
    );
    let local = document(resolve, &local)?;
    let d = Delivery {
        epoch,
        directory: local["local_playback"]["report"]["source"]
            .as_str()
            .context("missing archive directory")?
            .into(),
        receipt_directory: receipt.path.parent().context("receipt directory")?.into(),
        reader_plan: bound(&proof["reader_plan"])?,
        part_size_mib: r.multipart_part_size >> 20,
        concurrency: 1,
    };
    ensure!(
        archive.is_none_or(|p| p == d.directory.join(&r.archive_key)),
        "local verification was for a different output"
    );
    d.args(true)?;
    validate_documents(&d, &r, &remote, reports, &local, reader, resolve)?;
    let stream: [u8; 32] = serde_json::from_value(
        local["local_playback"]["report"]["report"]["stream_digest"].clone(),
    )?;
    ensure!(
        proof["stream_digest"] == hex::encode(stream),
        "changed delivery digest"
    );
    let plan = reader.read(&d.reader_plan)?;
    reader.read(&bound(&plan["epoch_expectations"][epoch.to_string()])?)
}

fn verify_local(
    d: &Delivery,
    r: &ArchiveReceipt,
    guard: &mut dyn FnMut() -> Result<()>,
) -> Result<String> {
    let path = d.directory.join(&r.archive_key);
    let checksum = d.directory.join(&r.checksum_key);
    let mut file = open_file(&path)?;
    let original = stamp(&file.metadata()?);
    let mut marker = open_file(&checksum)?;
    let stamp_marker = stamp(&marker.metadata()?);
    let body = checksum_bytes(r.epoch, &r.archive_sha256)?;
    ensure!(
        original.2 == r.archive_length && stamp_marker.2 == body.len() as u64,
        "local identity mismatch"
    );
    let mut stored = vec![0; body.len()];
    marker.read_exact(&mut stored)?;
    ensure!(body == stored, "local checksum differs");
    let sums = hash::archive(&mut file, r.archive_length, r.multipart_part_size, guard)?;
    let pieces = r.archive_length.div_ceil(r.multipart_part_size);
    let native = STANDARD.encode(sums.composite);
    ensure!(
        r.archive_sha256 == hex::encode(sums.whole)
            && r.archive_etag == format!("{:x}-{pieces}", sums.tags)
            && r.r2_composite_sha256
                .as_ref()
                .is_none_or(|value| value == &native || value == &format!("{native}-{pieces}"))
            && stamp(&open_file(&path)?.metadata()?) == original
            && stamp(&file.metadata()?) == original
            && stamp(&open_file(&checksum)?.metadata()?) == stamp_marker,
        "changed archive, ETag or composite SHA-256"
    );
    Ok(native)
}

pub(super) fn verify_remote(r: &ArchiveReceipt, pair: &Pair) -> Result<()> {
    let row = pair.classify()?;
    ensure!(
        row.state == InventoryState::ReadyPair
            && row.epoch == r.epoch
            && row.sidecar_sha256.as_ref() == Some(&r.archive_sha256),
        "mismatched ready pair"
    );
    let head = pair.archive.as_ref().context("archive absent")?;
    ensure!(
        head.etag == r.archive_etag
            && head.length == r.archive_length
            && head.content_type == "application/octet-stream"
            && head.metadata.get("sha256") == Some(&r.archive_sha256)
            && head
                .metadata
                .get("horizon-format")
                .is_some_and(|v| v == "jet")
            && head.metadata.get("multipart-part-size") == Some(&r.multipart_part_size.to_string())
            && head.checksum_sha256 == r.r2_composite_sha256
            && head.checksum_type.as_deref() == r.r2_composite_sha256.as_ref().map(|_| "COMPOSITE"),
        "archive metadata, checksum or version mismatch"
    );
    Ok(())
}

/// Local artifact and proof validation is deliberately separate from the live
/// acceptance entry point. A fixture cannot produce a live VerifiedDelivery.
fn verify_chain(
    d: &Delivery,
    guard: &mut dyn FnMut() -> Result<()>,
) -> Result<(ArchiveReceipt, Bound, Bound, Value, String)> {
    d.args(true)?;
    let receipt = pin(d
        .receipt_directory
        .join(format!("epoch-{}.r2.json", d.epoch)))?;
    let r = parse_archive_receipt(&receipt.read()?, d.epoch)?;
    ensure!(
        r.multipart_part_size == d.part_size_mib * 1024 * 1024,
        "unapproved part size"
    );
    let dir = r
        .current_reader_playback
        .path
        .parent()
        .context("missing acceptance directory")?;
    ensure!(
        r.current_reader_playback.path == dir.join("remote-playback-acceptance.json"),
        "wrong playback receipt name"
    );
    let local = pin(dir.join("local-acceptance.json"))?;
    let remote = read(&r.current_reader_playback)?;
    validate_acceptances(d, &r, &remote, dir, &read(&local)?)?;
    let composite = verify_local(d, &r, guard)?;
    Ok((r, receipt, local, remote, composite))
}

impl LiveR2 {
    pub fn verify_delivery(&self, d: &Delivery) -> Result<VerifiedDelivery> {
        Ok(self.verify_with_composite(d, &mut || Ok(()))?.0)
    }

    pub(super) fn verify_with_composite(
        &self,
        d: &Delivery,
        guard: &mut dyn FnMut() -> Result<()>,
    ) -> Result<(VerifiedDelivery, String)> {
        guard()?;
        let before = self.pair(d.epoch)?;
        ensure!(
            before.classify()?.state == InventoryState::ReadyPair,
            "missing marker or disputed pair"
        );
        let (r, receipt, local, remote, composite) = verify_chain(d, guard)?;
        let pair = self.pair(d.epoch)?;
        guard()?;
        ensure!(before == pair, "R2 pair changed during verification");
        verify_remote(&r, &pair)?;
        let stream: [u8; 32] = serde_json::from_value(
            remote["local_playback"]["report"]["report"]["stream_digest"].clone(),
        )?;
        let delivery = VerifiedDelivery {
            epoch: d.epoch,
            destination: self.destination.clone(),
            receipt,
            local,
            remote: r.current_reader_playback,
            archive_sha256: r.archive_sha256,
            sidecar_body_sha256: digest(&pair.checksum.as_ref().context("missing marker")?.bytes),
            reader_plan: d.reader_plan.clone(),
            pair,
            stream_digest: hex::encode(stream),
            verified_unix_seconds: r.verified_unix_seconds,
        };
        Ok((delivery, composite))
    }
}

#[cfg(test)]
pub(crate) use tests::{test_landing, test_peer_landing};

#[cfg(test)]
mod tests {
    use super::super::{
        journal::commit,
        tests::{head, object, tmp},
    };
    use super::*;
    use std::{fs, os::unix::fs::PermissionsExt};

    // Standalone fixtures skip the first slot. Linked peers produce every slot
    // so each terminal and successor also match the next parent and first block.
    fn finalized_links(
        root: &Path,
        first: u64,
        last: u64,
        linked: bool,
    ) -> Result<(u64, String, Vec<Bound>)> {
        let (parent, parent_key, opening, terminal_height) = if linked {
            (first - 1, 4u8, first, last)
        } else {
            (first - 2, 1u8, first + 1, last - 2)
        };
        let mut refs = Vec::new();
        let mut capture = |name: &str, method: &str, params: Value, result: Value| -> Result<()> {
            let id = refs.len() + 1;
            let response = commit(
                root,
                &format!("{name}.json"),
                &serde_json::to_vec(&json!({"jsonrpc":"2.0","id":id,"result":result}))?,
            )?;
            let request = commit(
                root,
                &format!("{name}-request.json"),
                &serde_json::to_vec(&json!({
                    "endpoint":"https://api.mainnet-beta.solana.com",
                    "started_unix_seconds":1,"received_unix_seconds":2,
                    "request":{"jsonrpc":"2.0","id":id,"method":method,"params":params},
                    "response_sha256":response.sha256
                }))?,
            )?;
            refs.extend([request, response]);
            Ok(())
        };
        capture(
            "first-block-census",
            "getBlocks",
            json!([first,first+1023,{"commitment":"finalized"}]),
            json!((opening..=first + 1023).collect::<Vec<_>>()),
        )?;
        capture(
            "terminal-block-census",
            "getBlocks",
            json!([last-1023,last+1024,{"commitment":"finalized"}]),
            json!((last - 1023..=last + 1024).collect::<Vec<_>>()),
        )?;
        for (name, slot, parent, height, key) in [
            ("parent-block", parent, parent - 1, parent, parent_key),
            ("first-block", opening, parent, parent + 1, parent_key + 1),
            ("terminal-block", last, last - 1, terminal_height, 4),
            ("successor-block", last + 1, last, terminal_height + 1, 5),
        ] {
            capture(
                name,
                "getBlock",
                json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
                json!({
                    "blockhash":bs58::encode([key; 32]).into_string(),
                    "previousBlockhash":bs58::encode([key - 1; 32]).into_string(),
                    "blockHeight":height,"parentSlot":parent,"blockTime":1
                }),
            )?;
        }
        Ok((parent, bs58::encode([parent_key; 32]).into_string(), refs))
    }

    fn fixture(root: &Path) -> Result<(Delivery, Pair)> {
        let directory = root.join("output");
        fs::create_dir(&directory)?;
        fs::set_permissions(&directory, fs::Permissions::from_mode(0o700))?;
        fixture_in(root, directory, 227, b"example bytes")
    }

    fn fixture_in(
        root: &Path,
        directory: PathBuf,
        epoch: u64,
        bytes: &[u8],
    ) -> Result<(Delivery, Pair)> {
        ensure!((1..=64 << 20).contains(&bytes.len()), "expected one part");
        let linked = (259..=261).contains(&epoch);
        let skipped = u64::from(!linked);
        let first = epoch * SLOTS;
        let last = first + SLOTS - 1;
        let receipt_directory = root.join("receipts");
        let scratch = root.join("reports");
        let reports = scratch.join(format!("epoch-{epoch}-42-41000000000"));
        for d in [&receipt_directory, &scratch, &reports] {
            fs::create_dir(d)?;
            fs::set_permissions(d, fs::Permissions::from_mode(0o700))?;
        }
        let sha = digest(bytes);
        let tag = format!("{:x}-1", Md5::digest(Md5::digest(bytes)));
        let composite = STANDARD.encode(Sha256::digest(Sha256::digest(bytes)));
        let key = archive_key(epoch)?;
        let checksum = checksum_bytes(epoch, &sha)?;
        commit(&directory, &key, bytes)?;
        commit(&directory, &checksum_key(epoch)?, &checksum)?;
        let mut archive = head();
        archive.length = bytes.len() as u64;
        archive.etag = tag.clone();
        archive.metadata.extend([
            ("sha256".into(), sha.clone()),
            ("horizon-format".into(), "jet".into()),
            ("multipart-part-size".into(), (64 << 20).to_string()),
        ]);
        archive.checksum_sha256 = Some(composite.clone());
        archive.checksum_type = Some("COMPOSITE".into());
        let pair = Pair {
            epoch,
            archive: Some(archive),
            checksum: Some(object(checksum)),
        };
        let writer = |dir: &Path, name: &str, v: Value| commit(dir, name, &serde_json::to_vec(&v)?);
        let pipeline = commit(root, "pipeline", b"fixture pipeline")?;
        let full = commit(root, "verifier", b"fixture full")?;
        for b in [&pipeline, &full] {
            fs::set_permissions(&b.path, fs::Permissions::from_mode(0o500))?;
        }
        let evidence = commit(root, "build", b"fixture build")?;
        let revision = "b".repeat(40);
        let q = writer(
            root,
            "qualified.json",
            json!({
                "schema":"horizon-current-reader-main-acceptance-v1","reader_commit":revision,
                "source_artifact_correspondence_accepted":true,"full_and_plugin_capabilities_accepted":true,
                "pipeline":pipeline,"full_verifier":full,"source_build_evidence":[evidence],
                "cargo_features":[],"rustc_flags":[],"minimum_thread_stack_bytes":null
            }),
        )?;
        let (parent, parent_hash, refs) = finalized_links(root, first, last, linked)?;
        let terminal_hash = bs58::encode([4; 32]).into_string();
        let boundary = writer(
            root,
            "boundary.json",
            json!({
                "schema":"horizon-current-reader-epoch-expectation-v1","epoch":epoch,
                "parent_slot":parent,"parent_blockhash":parent_hash,"terminal_slot":last,"terminal_blockhash":terminal_hash,
                "independent_evidence":refs,"provenance_sha256":null
            }),
        )?;
        let plan = writer(
            root,
            "plan.json",
            json!({"schema":"horizon-current-reader-plan-v1","reader_commit":revision,
            "origin_url":"git@example.invalid:owner/test.git","repository":root,"threads":4,
            "minimum_free_bytes":100,"maximum_archive_bytes":bytes.len().max(1000),"pipeline":pipeline,"full_verifier":full,"qualification":q,
            "epoch_expectations":{(epoch.to_string()):boundary},"scratch_directory":scratch}),
        )?;
        let inventory = writer(
            &reports,
            "public-archive-inventory.json",
            json!({
                "schema":"horizon-r2-chronological-audit-inventory-v1","observed_at":42,"bucket":BUCKET,
                "objects":[{"epoch":epoch,"key":key,"bytes":bytes.len(),"etag":format!("\"{tag}\"")}]
            }),
        )?;
        let run = |label: &str, source: &str, public: bool| -> Result<Value> {
            let filename = format!("{label}-plugin.json");
            let mut argv = json!([
                pipeline.path,
                epoch.to_string(),
                source,
                "--verify-only",
                "--threads",
                "4",
                "--verification-report",
                reports.join(&filename)
            ]);
            if public {
                argv.as_array_mut()
                    .unwrap()
                    .extend([json!("--archive-inventory"), json!(inventory.path)]);
            }
            let report = json!({"schema":"jetstreamer-horizon-plugin-playback-v1","expected_first_slot":first,
                "expected_last_slot":last,"source":source,"invocation":argv,"full_epoch_verified":true,
                "report":{"epoch":epoch,"worker_count":4,"first_slot":first,"last_slot":last,"slots":SLOTS,
                "blocks":SLOTS-skipped,"skipped":skipped,"entries":10,"transactions":11,"transaction_updates":12,"orphan_updates":0,
                "epoch_updates":3,"account_data_bytes":5,"stream_digest":vec![7;32]}});
            let reference = writer(&reports, &filename, report.clone())?;
            Ok(
                json!({"pipeline":pipeline,"invocation":argv,"process_exit_code":0,"report_binding":reference,"report":report}),
            )
        };
        let local = run("local", absolute(&directory)?, false)?;
        let public = run("remote", PUBLIC_ORIGIN, true)?;
        let mut paths = json!(COMMON_INPUTS);
        paths
            .as_array_mut()
            .unwrap()
            .push(json!("jetstreamer-utils"));
        let equivalence =
            json!({"schema":"horizon-reader-byte-identical-source-v1","compared_paths":paths});
        writer(
            &reports,
            "local-acceptance.json",
            json!({
                "schema":"horizon-current-reader-local-acceptance-v1","fetched_branch_commit":revision,
                "reader_plan":plan,"full_verifier":full,"full_exit_code":0,"source_equivalence":equivalence,
                "minimum_thread_stack_bytes":null,"local_playback":local,
                "full_invocation":[directory.join(&key),"--full","--threads","4","--anchor",parent.to_string(),parent_hash,"--expected-terminal",last.to_string(),terminal_hash]
            }),
        )?;
        let remote = writer(
            &reports,
            "remote-playback-acceptance.json",
            json!({
                "schema":"horizon-r2-current-reader-playback-acceptance-v1","epoch":epoch,"reader_plan":plan,
                "reader_commit":revision,"qualification":q,"readiness_sidecar_committed":false,"verified_unix_seconds":43,
                "minimum_thread_stack_bytes":null,"source_equivalence":equivalence,"compared_reader_paths":paths,
                "fetched_branch_commit_before_sidecar":revision,"local_playback":local,
                "remote_playback":{"public_origin":PUBLIC_ORIGIN,"playback":public,"archive_inventory":inventory,
                "object":{"bucket":BUCKET,"key":key,"length":bytes.len(),"etag":tag,"sha256":sha}}
            }),
        )?;
        writer(
            &receipt_directory,
            &format!("epoch-{epoch}.r2.json"),
            json!({
                "schema":"jetstreamer-horizon-r2-receipt-v1","bucket":BUCKET,"epoch":epoch,"archive_key":key,
                "checksum_key":checksum_key(epoch)?,"archive_length":bytes.len(),"archive_sha256":sha,
                "archive_etag":tag,"multipart_part_size":64<<20,"r2_composite_sha256":composite,
                "remote_sha256_readback":true,"current_reader_playback":remote,"verified_unix_seconds":44
            }),
        )?;
        Ok((
            Delivery {
                epoch,
                directory,
                receipt_directory,
                reader_plan: plan,
                part_size_mib: 64,
                concurrency: 4,
            },
            pair,
        ))
    }
    pub(crate) fn test_landing(base: &Path, output: &Path) -> Result<Value> {
        test_peer_landing(base, output, 296, b"example bytes")
    }

    pub(crate) fn test_peer_landing(
        base: &Path,
        output: &Path,
        epoch: u64,
        bytes: &[u8],
    ) -> Result<Value> {
        let root = base.join(format!("landing-{epoch}"));
        fs::create_dir_all(&root)?;
        fs::set_permissions(&root, fs::Permissions::from_mode(0o700))?;
        let (_, proof, _) = assemble(fixture_in(&root, output.to_owned(), epoch, bytes)?)?;
        let proof = json!(proof);
        checked_boundary(&proof, epoch)?;
        Ok(proof)
    }

    fn assembled(root: &Path) -> Result<(Delivery, VerifiedDelivery, String)> {
        assemble(fixture(root)?)
    }

    fn assemble((d, pair): (Delivery, Pair)) -> Result<(Delivery, VerifiedDelivery, String)> {
        let (r, receipt, local, _, composite) = verify_chain(&d, &mut || Ok(()))?;
        verify_remote(&r, &pair)?;
        let proof = VerifiedDelivery {
            epoch: d.epoch,
            destination: super::super::tests::dest(),
            receipt,
            local,
            remote: r.current_reader_playback,
            reader_plan: d.reader_plan.clone(),
            pair,
            archive_sha256: r.archive_sha256.clone(),
            sidecar_body_sha256: digest(&checksum_bytes(d.epoch, &r.archive_sha256)?),
            stream_digest: hex::encode([7; 32]),
            verified_unix_seconds: r.verified_unix_seconds,
        };
        Ok((d, proof, composite))
    }

    #[test]
    fn public_playback_requires_matching_in_progress_reader_and_journal() -> Result<()> {
        let root = tmp();
        let (d, pair) = fixture(root.path())?;
        let scratch = root.path().join("reports/epoch-227-42-41000000000");
        for file in ["remote-plugin.json", "remote-playback-acceptance.json"] {
            fs::remove_file(scratch.join(file))?;
        }
        let archive = pair.archive.unwrap();
        let p = SupervisorPlan {
            epoch: d.epoch,
            generation: 2,
            attempt_id: "227-1".into(),
            operation_id: "operation".into(),
            destination: super::super::tests::dest(),
            archive_length: archive.length,
            archive_sha256: archive.metadata["sha256"].clone(),
            staged_etag: None,
            replace_archive: None,
            uploader_sha256: "b".repeat(64),
            delivery: d,
        };
        let journal = tmp();
        let dir = journal.path();
        let args = p.prepare(dir)?;
        let event = |name: &str, at: u64, detail: Value| -> Result<Bound> {
            let v = json!({"plan_sha256":args.last().unwrap(), "event":name,
                "detail":detail, "at_unix_millis":at});
            commit(dir, &format!("{name}.json"), &serde_json::to_vec(&v)?)
        };
        let identity = |key: &str| -> Result<Value> {
            let m = p.delivery.directory.join(key).metadata()?;
            Ok(json!({"device":m.dev(),"inode":m.ino(),"length":m.len(),
                "modified_seconds":m.mtime(),"modified_nanoseconds":m.mtime_nsec()}))
        };
        let key = archive_key(p.epoch)?;
        event("started", 40_000, json!({"pid":42}))?;
        event(
            "local-accepted",
            41_100,
            json!({"archive":identity(&key)?,
            "checksum":identity(&checksum_key(p.epoch)?)?, "sha256":p.archive_sha256}),
        )?;
        let proof = local_verified(&p, false, 42, dir)?;
        assert_eq!(proof["archive_sha256"], p.archive_sha256);
        assert_eq!(proof["operation"], p.operation_id);
        assert!(local_verified(&p, false, 43, dir).is_err());
        assert!(readback_transactions(&p, false, 42, dir).is_err());
        event(
            "create-intent",
            41_200,
            json!({"key":key,"length":p.archive_length,
            "sha256":p.archive_sha256,"part_size":64<<20}),
        )?;
        event(
            "complete-intent",
            41_300,
            json!({"key":key,"parts":1,"etag":archive.etag,
            "composite_sha256":archive.checksum_sha256,"if_none_match":"*"}),
        )?;
        event(
            "staged",
            41_400,
            json!({"length":p.archive_length,
            "etag":archive.etag,"native_composite_sha256":null}),
        )?;
        let sample = || public_playback_inputs(&p, false, 42, dir, &scratch);
        assert!(sample().is_err());
        let inv = "public-archive-inventory.json";
        let inventory = fs::read(scratch.join(inv))?;
        fs::remove_file(scratch.join(inv))?;
        let readback = || readback_transactions(&p, false, 42, dir);
        assert_eq!(readback()?, 11);
        let duplicate = scratch.with_file_name("epoch-227-42-41000000001");
        fs::create_dir(&duplicate)?;
        assert!(readback().is_err());
        fs::remove_dir(duplicate)?;
        event(
            "bytes-verified",
            42_001,
            json!({"length":p.archive_length,
            "etag":archive.etag,"sha256":p.archive_sha256}),
        )?;
        assert!(readback().is_err());
        assert!(sample().is_err());
        commit(&scratch, inv, &inventory)?;
        assert_eq!(sample()?, 11);
        assert!(public_playback_inputs(&p, true, 42, dir, &scratch).is_err());
        assert!(public_playback_inputs(&p, false, 43, dir, &scratch).is_err());
        for (base, file, field, change) in [
            (dir, "started.json", "/detail/pid", json!(43)),
            (dir, "started.json", "/at_unix_millis", json!(41_050)),
            (
                dir,
                "local-accepted.json",
                "/detail/archive/inode",
                json!(0),
            ),
            (
                dir,
                "local-accepted.json",
                "/detail/checksum/length",
                json!(0),
            ),
            (dir, "complete-intent.json", "/detail/etag", json!("other")),
            (dir, "staged.json", "/plan_sha256", json!("0".repeat(64))),
            (dir, "bytes-verified.json", "/at_unix_millis", json!(1)),
            (dir, "bytes-verified.json", "/detail/sha256", json!("bad")),
            (&scratch, inv, "/objects/0/etag", json!(archive.etag)),
            (&scratch, inv, "/objects/0/bytes", json!(100)),
            (&scratch, inv, "/observed_at", json!(41)),
            (
                &scratch,
                "local-plugin.json",
                "/report/transactions",
                json!(0),
            ),
            (
                &scratch,
                "local-acceptance.json",
                "/full_exit_code",
                json!(1),
            ),
            (
                &scratch,
                "local-acceptance.json",
                "/reader_plan/sha256",
                json!("bad"),
            ),
            (
                &scratch,
                "local-acceptance.json",
                "/local_playback/invocation/1",
                json!("228"),
            ),
        ] {
            let path = base.join(file);
            let old = fs::read(&path)?;
            let mut changed: Value = serde_json::from_slice(&old)?;
            *changed.pointer_mut(field).unwrap() = change;
            fs::remove_file(&path)?;
            commit(base, file, &serde_json::to_vec(&changed)?)?;
            assert!(sample().is_err(), "{file} {field}");
            fs::remove_file(&path)?;
            commit(base, file, &old)?;
        }
        for (base, file) in [
            (dir, "disarmed"),
            (dir, "playback-verified.json"),
            (dir, "commit-intent.json"),
            (dir, "receipt.json"),
            (&scratch, "remote-plugin.json"),
        ] {
            commit(base, file, b"{}")?;
            assert!(sample().is_err(), "{file}");
            fs::remove_file(base.join(file))?;
        }
        assert_eq!(sample()?, 11);
        Ok(())
    }

    #[test]
    fn original_timeline_recovers_only_matching_events_and_composite() -> Result<()> {
        delivery_timeline(None, false)
    }

    #[test]
    fn matching_archive_requires_readback_to_reconcile_a_marker_without_upload() -> Result<()> {
        delivery_timeline(None, true)
    }

    #[test]
    fn replacement_timeline_requires_verified_predecessor_and_conditional_completion() -> Result<()>
    {
        delivery_timeline(
            Some(ArchiveReplacement {
                etag: format!("{}-3", "a".repeat(32)),
                length: 117,
                sha256: "8".repeat(64),
            }),
            false,
        )
    }

    fn delivery_timeline(replace_archive: Option<ArchiveReplacement>, reuse: bool) -> Result<()> {
        let root = tmp();
        let journal = tmp();
        let dir = journal.path();
        let (d, proof, composite) = assembled(root.path())?;
        let archive = proof.pair.archive.as_ref().unwrap();
        let marker = proof.pair.checksum.as_ref().unwrap();
        let n = proof.epoch;
        let p = SupervisorPlan {
            epoch: n,
            generation: 2,
            attempt_id: "227-1".into(),
            operation_id: "operation".into(),
            destination: proof.destination.clone(),
            delivery: d,
            archive_length: archive.length,
            archive_sha256: proof.archive_sha256.clone(),
            staged_etag: reuse.then(|| archive.etag.clone()),
            replace_archive,
            uploader_sha256: "b".repeat(64),
        };
        let args = p.prepare(dir)?;
        let missing = Pair {
            epoch: n,
            archive: None,
            checksum: None,
        }
        .classify()?;
        if let Some(old) = &p.replace_archive {
            assert!(p.predecessor(dir, false, &missing).is_err());
            let mut prior = InventoryEntry {
                state: InventoryState::ArchiveOnly,
                archive_etag: Some(old.etag.clone()),
                archive_length: Some(old.length),
                archive_metadata_sha256: Some(old.sha256.clone()),
                ..missing.clone()
            };
            assert_eq!(p.predecessor(dir, false, &prior)?, (false, false));
            prior.archive_length = Some(old.length + 1);
            assert!(p.predecessor(dir, false, &prior).is_err());
        } else if reuse {
            assert!(p.predecessor(dir, false, &missing).is_err());
        } else {
            assert_eq!(p.predecessor(dir, false, &missing)?, (false, false));
        }
        let event = |name: &str, detail: Value| -> Result<Bound> {
            let v = json!({
                "plan_sha256":args.last().unwrap(),"event":name,"detail":detail,
                "at_unix_millis":43_000
            });
            commit(dir, &format!("{name}.json"), &serde_json::to_vec(&v)?)
        };
        let identity = |key: &str| -> Result<Value> {
            let m = p.delivery.directory.join(key).metadata()?;
            Ok(json!({"device":m.dev(), "inode":m.ino(), "length":m.len(),
                "modified_seconds":m.mtime(), "modified_nanoseconds":m.mtime_nsec()}))
        };
        let key = archive_key(n)?;
        let checksum = checksum_key(n)?;
        let tag = hex::encode(Md5::digest(fs::read(p.delivery.directory.join(&key))?));
        event("started", json!({"pid":42}))?;
        assert!(p.prepare(dir).is_err());
        event(
            "local-accepted",
            json!({
                "archive":identity(&key)?, "checksum":identity(&checksum)?, "sha256":p.archive_sha256
            }),
        )?;
        if !reuse {
            let mut creation = json!({
                "key":key, "length":archive.length, "sha256":p.archive_sha256, "part_size":64 << 20
            });
            if let Some(old) = &p.replace_archive {
                creation["replacement_verified"] = json!(old);
            }
            event("create-intent", creation)?;
            assert!(p.predecessor(dir, false, &missing).is_err());
            event("upload-id", json!({"key":key, "upload_id":"own"}))?;
            event(
                "part-1",
                json!({
                    "number":1,"length":archive.length,"etag":tag,"md5":tag,"sha256":p.archive_sha256
                }),
            )?;
            let mut completion = json!({
                "key":key,"parts":1,"etag":archive.etag,"composite_sha256":composite
            });
            if let Some(old) = &p.replace_archive {
                completion["if_match"] = json!(old.etag);
            } else {
                completion["if_none_match"] = json!("*");
            }
            event("complete-intent", completion)?;
        }
        event(
            "staged",
            json!({
                "length":archive.length,"etag":archive.etag,"native_composite_sha256":archive.checksum_sha256
            }),
        )?;
        event(
            "bytes-verified",
            json!({
                "length":archive.length,"etag":archive.etag,"sha256":p.archive_sha256
            }),
        )?;
        let staged = Pair {
            epoch: n,
            archive: Some(archive.clone()),
            checksum: None,
        }
        .classify()?;
        assert_eq!(p.predecessor(dir, false, &staged)?, (!reuse, false));
        event("playback-verified", json!(proof.remote))?;
        event(
            "commit-intent",
            json!({
                "key":checksum,"if_none_match":"*","body":marker.bytes,
                "archive_etag":archive.etag,"playback":proof.remote
            }),
        )?;
        event("marker-response", json!({"confirmed":false}))?;
        assert!(p.events(dir, &proof, &composite, &mut || Ok(())).is_err());
        event(
            "marker-observed",
            json!({
                "key":checksum,"sha256":proof.sidecar_body_sha256,
                "etag":marker.etag,"version":marker.version,"modified_unix_seconds":42
            }),
        )?;
        // The native receipt exists but the final journal acknowledgement
        // may have been lost. Reopening never appends to this event log.
        let mut polls = 0;
        let stopped = p
            .events(dir, &proof, &composite, &mut || {
                polls += 1;
                ensure!(polls != 5, "part guard stopped");
                Ok(())
            })
            .unwrap_err();
        assert_eq!(stopped.to_string(), "part guard stopped");
        assert_eq!(polls, 5);
        let mut polls = 0;
        let log = p.events(dir, &proof, &composite, &mut || {
            polls += 1;
            Ok(())
        })?;
        assert_eq!(polls, log.1.len());
        assert_eq!(p.events(dir, &proof, &composite, &mut || Ok(()))?, log);
        let expected_events = if reuse { 8 } else { 12 };
        assert_eq!(log.1.len(), expected_events);
        if p.replace_archive.is_some() {
            for (file, field, value) in [
                ("create-intent.json", "replacement_verified", Value::Null),
                ("complete-intent.json", "if_match", json!(archive.etag)),
                ("complete-intent.json", "if_none_match", json!("*")),
            ] {
                let path = dir.join(file);
                let bytes = fs::read(&path)?;
                let mut changed: Value = serde_json::from_slice(&bytes)?;
                changed["detail"][field] = value;
                fs::remove_file(&path)?;
                commit(dir, file, &serde_json::to_vec(&changed)?)?;
                assert!(p.events(dir, &proof, &composite, &mut || Ok(())).is_err());
                assert!(p.predecessor(dir, false, &proof.pair.classify()?).is_err());
                fs::remove_file(&path)?;
                commit(dir, file, &bytes)?;
            }
        }
        if !reuse {
            assert!(
                p.events(dir, &proof, "different-local-composite", &mut || Ok(()))
                    .is_err()
            );
        }
        let mut wrong = p.clone();
        wrong.generation += 1;
        assert!(
            wrong
                .events(dir, &proof, &composite, &mut || Ok(()))
                .is_err()
        );
        assert!(p.predecessor(dir, false, &staged).is_err());
        let row = proof.pair.classify()?;
        assert_eq!(p.predecessor(dir, false, &row)?, (!reuse, true));
        assert!(wrong.predecessor(dir, false, &row).is_err());
        let mut wrapper = json!({"schema":"generation-supervisor-landing-v1","identity":digest(&serde_json::to_vec(&json!([p.destination,proof.pair]))?),"epoch":n,"attempt_id":p.attempt_id,"operation_id":p.operation_id,"writer_generation":p.generation,"plan":log.0,"events":log.1,"delivery":proof});
        p.check_landing(dir, &wrapper, &json!(proof))?;
        wrapper["identity"] = json!("renamed");
        assert!(p.check_landing(dir, &wrapper, &json!(proof)).is_err());
        event("receipt", json!(proof.receipt))?;
        assert_eq!(
            p.events(dir, &proof, &composite, &mut || Ok(()))?.1.len(),
            expected_events + 1
        );
        if reuse {
            fs::remove_file(dir.join("bytes-verified.json"))?;
            assert!(p.predecessor(dir, false, &row).is_err());
        } else {
            fs::remove_file(dir.join("part-1.json"))?;
        }
        assert!(p.events(dir, &proof, &composite, &mut || Ok(())).is_err());
        Ok(())
    }

    #[test]
    fn historical_boundary_requires_real_pins_after_local_retirement() -> Result<()> {
        let root = tmp();
        let (d, delivery, _) = assembled(root.path())?;
        let proof = json!(delivery);
        fs::remove_file(d.directory.join(archive_key(227)?))?;
        let end = checked_boundary(&proof, 227)?;
        assert_eq!(end["terminal_slot"], 228 * SLOTS - 1);
        assert_eq!(end["parent_slot"], 227 * SLOTS - 2);
        assert!(checked_boundary(&proof, 228).is_err());
        for key in [
            "/reader_plan/sha256",
            "/pair/archive/etag",
            "/receipt/sha256",
            "/stream_digest",
            "/sidecar_body_sha256",
            "/local/sha256",
            "/remote/sha256",
        ] {
            let mut changed = proof.clone();
            *changed.pointer_mut(key).unwrap() = json!("f".repeat(64));
            assert!(checked_boundary(&changed, 227).is_err(), "{key}");
        }
        Ok(())
    }
    #[test]
    fn checked_chain_propagates_cancellation_and_rebinds_the_archive() -> Result<()> {
        let root = tmp();
        let (d, _) = fixture(root.path())?;
        let mut polls = 0;
        let error = verify_chain(&d, &mut || {
            polls += 1;
            ensure!(polls < 2, "verification cancelled");
            Ok(())
        })
        .unwrap_err();
        assert_eq!(error.to_string(), "verification cancelled");

        let path = d.directory.join(archive_key(d.epoch)?);
        let mut polls = 0;
        let error = verify_chain(&d, &mut || {
            polls += 1;
            if polls == 2 {
                let old = root.path().join("old.jet");
                fs::rename(&path, &old)?;
                fs::copy(old, &path)?;
            }
            Ok(())
        })
        .unwrap_err();
        assert_eq!(polls, 2);
        assert!(error.to_string().contains("changed archive"));
        Ok(())
    }

    #[test]
    fn complete_chain_and_changed_source_or_archive() -> Result<()> {
        let root = tmp();
        let (d, pair) = fixture(root.path())?;
        let (r, b, _, _, _) = verify_chain(&d, &mut || Ok(()))?;
        verify_remote(&r, &pair)?;
        assert_eq!(parse_archive_receipt(&b.read()?, 227)?, r);
        let mut bad = d.clone();
        bad.part_size_mib = 32;
        assert!(verify_chain(&bad, &mut || Ok(())).is_err());
        for key in [
            "r2_composite_sha256",
            "remote_sha256_readback",
            "current_reader_playback",
            "archive_etag",
            "verified_unix_seconds",
        ] {
            let mut v = json!(r);
            v.as_object_mut().unwrap().remove(key);
            assert!(parse_archive_receipt(&serde_json::to_vec(&v)?, 227).is_err());
        }
        for (field, value) in [
            ("checksum_type", json!("FULL_OBJECT")),
            ("etag", json!("wrong-1")),
            ("length", json!(99)),
            ("checksum_sha256", json!("wrong")),
        ] {
            let mut v = json!(pair);
            v["archive"][field] = value;
            assert!(verify_remote(&r, &serde_json::from_value(v)?).is_err());
        }
        let path = d.directory.join(&r.archive_key);
        let old = fs::read(&path)?;
        fs::remove_file(&path)?;
        let mut changed = old.clone();
        changed[3] ^= 1;
        fs::write(&path, changed)?;
        assert!(verify_chain(&d, &mut || Ok(())).is_err());
        fs::write(&path, &old)?;
        let build = root.path().join("build");
        fs::remove_file(&build)?;
        fs::write(&build, b"different")?;
        assert!(verify_chain(&d, &mut || Ok(())).is_err());
        Ok(())
    }
    #[test]
    fn reject_unproved_tail_exit_mismatch_or_different_plugin_semantics() -> Result<()> {
        let root = tmp();
        let (d, _) = fixture(root.path())?;
        let (receipt, _, local, remote, _) = verify_chain(&d, &mut || Ok(()))?;
        let reports = local.path.parent().unwrap();
        let local = read(&local)?;
        for (key, change) in [
            ("/remote_playback/playback/process_exit_code", json!(1)),
            (
                "/remote_playback/playback/pipeline/sha256",
                json!("0".repeat(64)),
            ),
            (
                "/remote_playback/public_origin",
                json!("https://example.invalid/"),
            ),
            ("/remote_playback/object/etag", json!("other-1")),
            ("/reader_commit", json!("f".repeat(40))),
            ("/readiness_sidecar_committed", json!(true)),
            ("/compared_reader_paths", json!(["src"])),
        ] {
            let mut changed = remote.clone();
            *changed.pointer_mut(key).unwrap() = change;
            assert!(
                validate_acceptances(&d, &receipt, &changed, reports, &local).is_err(),
                "{key}"
            );
        }
        let mut failed = local.clone();
        failed["full_exit_code"] = json!(1);
        assert!(validate_acceptances(&d, &receipt, &remote, reports, &failed).is_err());
        let orig = &remote["remote_playback"]["playback"];
        let path = bound(&orig["report_binding"])?.path;
        for (key, change) in [
            ("/report/stream_digest/0", json!(2)),
            ("/report/worker_count", json!(3)),
            ("/report/entries", json!(15)),
            ("/report/last_slot", json!(227 * SLOTS + 1)),
            ("/report/blocks", json!(0)),
            ("/full_epoch_verified", json!(false)),
            ("/invocation/3", json!("--diagnostic")),
            ("/source", json!("/local")),
            ("/report/epoch_updates", json!(-1)),
        ] {
            let mut changed = remote.clone();
            let run = &mut changed["remote_playback"]["playback"];
            *run["report"].pointer_mut(key).unwrap() = change;
            fs::remove_file(&path)?;
            run["report_binding"] = json!(commit(
                reports,
                "remote-plugin.json",
                &serde_json::to_vec(&run["report"])?
            )?);
            assert!(
                validate_acceptances(&d, &receipt, &changed, reports, &local).is_err(),
                "{key}"
            );
        }
        let mut plan = read(&d.reader_plan)?;
        let mut boundary = evidence(&plan["epoch_expectations"]["227"])?;
        boundary["terminal_slot"] = json!(228 * SLOTS - 2);
        plan["epoch_expectations"]["227"] = json!(commit(
            root.path(),
            "skipped.json",
            &serde_json::to_vec(&boundary)?
        )?);
        assert!(verifier_args(&d, &plan, 4).is_err());
        Ok(())
    }
}
