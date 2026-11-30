//! Encrypted byte custody for the exact failed epoch 271 conversion.
use super::*;
use std::os::unix::fs::DirBuilderExt;

#[path = "holding_foundation_partial271_retire.rs"]
mod retire;

const CHECK: &str = "holding-foundation-271-partial-check";
const PARK: &str = "holding-foundation-271-partial-park";
const ROOT: &str = "/var/lib/jetstreamer/horizon271-partial-custody-v1";
const TMPFS: &str = "/tmp/foundation-271-closed-custody";
const UNIT: &str = "foundation-271-partial-custody-v1.service";
const MEMORY: u64 = 80 << 30;
const TMPFS_BYTES: u64 = 76 << 30;
const RECEIPTS: u64 = 64 << 20;
const OVERHEAD: u64 = 1 << 30;
const CPUS: &str = "40-41";
const KEY: &str = "partial-custody.key";
const FORMAT: &str = "openpgp-aes256-incomplete-epoch271-archive";
const CLEAR_BYTES: u64 = 77_747_979_507;
const CLEAR_SHA: &str = "856a7e3f60e00661067d61439e20252284030d722328a771fb7a9e6df3c6e1b3";
const FILE: &str = "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2/output/epoch-271-with-verification-tail.jet";
const PRODUCER: &str = "horizon-perf-epoch271-v1814@tail-v2.service";
const INVOCATION: &str = "8cb43975e90f46edb5e6f71a42180bc8";
const FAILURE_ROOT: &str = "/var/lib/jetstreamer/horizon271-v1814-tail-instruction-failure-v1";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    admission: Option<Bound>,
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | PARK) || retire::command(action)
}

fn binding(directory: &str, name: &str, sha: &str) -> Bound {
    Bound {
        path: Path::new(directory).join(name),
        sha256: sha.into(),
    }
}

fn source_proof() -> Bound {
    binding(
        FAILURE_ROOT,
        "closed-partial-archive-identity.json",
        "c2c0fd8f7087d94dcd3166deadc9b14b38cbbc8326c43344afd4639defe1baa8",
    )
}

fn source(proof: &Value) -> Result<Stamp> {
    let path = Path::new(FILE);
    let metadata = fs::symlink_metadata(path)?;
    let stamp = Stamp::of(&metadata);
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && stamp.links == 1
            && (stamp.uid, stamp.gid, stamp.mode) == (1000, 1000, 0o600)
            && stamp.length == CLEAR_BYTES
            && proof["schema"] == "foundation-epoch271-closed-incomplete-archive-identity-v1"
            && proof["epoch"] == 271
            && proof["invocation"] == INVOCATION
            && proof["complete_archive"] == false
            && proof["checkpoint_resume_qualified"] == false
            && proof["publication_authorized"] == false
            && proof["retirement_authorized"] == false
            && proof["source"]["path"] == FILE
            && proof["source"]["sha256"] == CLEAR_SHA
            && proof["source"]["identity"]
                == json!({
                    "device":stamp.device,"inode":stamp.inode,"bytes":stamp.length,
                    "blocks":metadata.blocks(),"uid":stamp.uid,"gid":stamp.gid,"links":stamp.links,
                    "mode":metadata.mode(),"mtime_ns":stamp.mtime_ns,"ctime_ns":stamp.ctime_ns
                }),
        "epoch 271 incomplete archive identity changed"
    );
    Ok(stamp)
}

fn verify_failed_run(proof: &Value) -> Result<()> {
    let fence = binding(
        FAILURE_ROOT,
        "stale-extraction-closed.json",
        "86cce34fe3c6a4245f9fc1b2e2d10ad128d15bedb2b0b15cd35cd3acbcfe3cbd",
    );
    let fence = saved(&fence)?;
    let drain: Bound = serde_json::from_value(proof["guard_drain"].clone())?;
    let drain = saved(&drain)?;
    let previous = closure::properties(PRODUCER, INVOCATION, false)?;
    ensure!(
        drain["unit"] == PRODUCER
            && drain["invocation"] == INVOCATION
            && drain["completed_archive"] == false
            && fence["partial"] == json!(source_proof())
            && fence["retired_bytes"] == 0
            && previous["ActiveState"] == "failed"
            && previous["Result"] == "exit-code"
            && previous["ExecMainStatus"] == "1"
            && previous["InvocationID"] == INVOCATION
            && previous["Restart"] == "no"
            && previous["NRestarts"] == "0"
            && previous["Job"] == ""
            && previous["MainPID"] == "0"
            && previous["ControlPID"] == "0",
        "epoch 271 original failed incarnation is no longer closed"
    );
    for unit in [
        "horizon-271-v1814-tail-protective-v2.service",
        "horizon-271-v1814-tail-protective-v2.timer",
        "foundation-271-extraction-source-v2.path",
        "foundation-271-extraction-source-v2.service",
        "foundation-271-extraction-quote-v1.path",
        "foundation-271-extraction-quote-v1.service",
    ] {
        let state = closure::properties(unit, "", true)?;
        ensure!(
            state["ActiveState"] == "inactive"
                && state["Job"].as_str().is_none_or(str::is_empty)
                && state["MainPID"].as_str().is_none_or(|s| s == "0")
                && state["ControlPID"].as_str().is_none_or(|s| s == "0"),
            "epoch 271 old guard or extraction consumer is live: {unit}"
        );
    }
    Ok(())
}

fn verify_closed(proof: &Value) -> Result<()> {
    verify_failed_run(proof)?;
    no_references(Path::new(FILE))?;
    Ok(())
}

fn park_floor(admission: &Bound, source: &Stamp) -> Result<u64> {
    ensure!(
        admission.path == Path::new(ROOT).join("admission.json"),
        "foreign epoch 271 park admission"
    );
    let admission = saved(admission)?;
    let roster: Bound = serde_json::from_value(admission["roster"].clone())?;
    let fit = saved(&roster)?;
    let sampled = fit["recorded_unix_seconds"]
        .as_u64()
        .context("missing custody clock")?;
    let capacity = &fit["capacity"];
    let custody = &fit["epoch271_partial_custody_quote"];
    ensure!(
        admission["schema"] == "foundation-epoch271-partial-custody-admission-v1"
            && admission["unit"] == UNIT
            && admission["source"] == json!(source_proof())
            && admission["retirement_authorized"] == false
            && admission["publication_authorized"] == false
            && fit["schema"] == "foundation-epoch271-partial-custody-roster-v1"
            && custody["source"] == json!(source_proof())
            && custody["unit"] == UNIT
            && custody["tmpfs_bytes"] == TMPFS_BYTES
            && fit["filesystem_device"] == source.device
            && clock()?.checked_sub(sampled).is_some_and(|age| age <= 110)
            && capacity["fits"] == true
            && capacity["candidate_total_memory_bytes"] == MEMORY
            && capacity["candidate_disk_bytes"] == RECEIPTS,
        "epoch 271 park requires a fresh fit for the pinned source and tmpfs"
    );
    capacity["protected_existing_disk_bytes"]
        .as_u64()
        .filter(|floor| *floor > 0)
        .context("missing protected disk budget")
}

fn object_key() -> String {
    format!("{SUBPREFIX}encrypted-partial271/{CLEAR_SHA}.blob")
}

fn intent(key: &str, wire_sha: &str, wire_bytes: u64) -> Result<(String, Value)> {
    ensure!(
        key == object_key()
            && digest(wire_sha)
            && (CLEAR_BYTES..=CLEAR_BYTES + OVERHEAD).contains(&wire_bytes),
        "unexpected epoch 271 ciphertext identity"
    );
    Ok((
        format!("partial271-wire-intent-{wire_sha}.json"),
        json!({
            "schema":"foundation-epoch271-encrypted-partial-intent-v1",
            "source":source_proof(),"object_key":key,"format":FORMAT,
            "ciphertext_sha256":wire_sha,"ciphertext_length":wire_bytes,
        }),
    ))
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if retire::command(action) {
        return retire::run(action, value).await;
    }
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        command(action) && plan.schema == "foundation-epoch271-partial-custody-plan-v1",
        "foreign epoch 271 custody plan"
    );
    mapping(&plan.mapping)?;
    let closed = saved(&source_proof())?;
    let before = source(&closed)?;
    verify_closed(&closed)?;
    if action == CHECK {
        println!(
            "{}",
            json!({
                "epoch":271,"source":source_proof(),"identity_matches":true,
                "producer_invocation_id":INVOCATION,"archive_complete":false,
                "remote_mutations":false,"retirement_authorized":false
            })
        );
        return Ok(());
    }
    let admission = plan.admission.context("missing epoch 271 park admission")?;
    let floor = park_floor(&admission, &before)?;
    accounts229::admitted_scope(UNIT, MEMORY)?;
    let status = fs::read_to_string("/proc/self/status")?;
    ensure!(
        status.lines().any(|line| line
            .strip_prefix("Cpus_allowed_list:")
            .is_some_and(|value| value.trim() == CPUS)),
        "epoch 271 park escaped its admitted CPUs"
    );
    let tmpfs = Path::new(TMPFS);
    accounts229::tmpfs_scope(tmpfs, TMPFS_BYTES, CLEAR_BYTES + OVERHEAD)?;
    let path = Path::new(FILE);
    ensure!(
        available(path)?
            >= floor
                .checked_add(RECEIPTS)
                .context("custody budget overflow")?,
        "epoch 271 park would cross the protected disk budget"
    );
    let home = tmpfs.join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&home)?;
    let r2 = r2_config_from_env()?;
    ensure!(r2.bucket == BUCKET, "foreign epoch 271 holding bucket");
    let client = s3_client(&r2);
    let key = object_key();
    let (remote, wire_sha) = openpgp::park(
        &client,
        openpgp::Park {
            object_key: &key,
            source_path: path,
            before: &before,
            clear_sha: CLEAR_SHA,
            cipher_overhead: OVERHEAD,
            key_root: Path::new(ROOT),
            key_name: KEY,
            tmpfs,
            format: FORMAT,
        },
        &home,
        |sha, length| {
            let (name, value) = intent(&key, sha, length)?;
            receipt(&name, &value)?;
            Ok(())
        },
        |sha, length| {
            let (name, value) = intent(&key, sha, length)?;
            let mut bytes = serde_json::to_vec_pretty(&value)?;
            bytes.push(b'\n');
            Ok(binding(
                &format!("{STATE}/receipts"),
                &name,
                &hex_lower(&Sha256::digest(bytes)),
            ))
        },
        || source(&closed),
    )
    .await?;
    ensure!(
        source(&closed)? == before,
        "epoch 271 archive changed during transfer"
    );
    verify_closed(&closed)?;
    ensure!(
        available(path)? >= floor,
        "epoch 271 protected disk budget crossed"
    );
    let manifest = json!({
        "schema":"foundation-epoch271-encrypted-partial-manifest-v1","epoch":271,
        "object_key":key,"object_etag":remote.etag,"ciphertext_length":remote.length,
        "ciphertext_sha256":wire_sha,"format":FORMAT,"plaintext_length":CLEAR_BYTES,
        "plaintext_sha256":CLEAR_SHA,"source":source_proof(),"archive_complete":false,
        "resumable_checkpoint":false
    });
    let bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&manifest_sha)?;
    small_create(&client, &marker, &bytes).await?;
    let result = receipt(
        &format!("partial271-custody-{}.json", spec.sha256),
        &json!({
            "schema":"foundation-epoch271-encrypted-partial-custody-v1","epoch":271,
            "plan":spec,"admission":admission,"remote_bucket":BUCKET,
            "manifest":manifest,"manifest_key":marker,"manifest_sha256":manifest_sha,
            "invocation_id":env::var("INVOCATION_ID")?,
            "remote_ciphertext_sha256_verified":true,"remote_authenticated_decryption_verified":true,
            "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
            "publication_authorized":false,"local_retirement_authorized":false
        }),
    )?;
    println!("{}", result.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn wire_intent_is_bound_to_the_exact_private_epoch_271_source() -> Result<()> {
        let key = object_key();
        let digest = "a".repeat(64);
        let (_, record) = intent(&key, &digest, CLEAR_BYTES + 65_536)?;
        assert_eq!(record["source"], json!(source_proof()));
        assert_eq!(record["object_key"], key);
        assert!(intent("epoch-271.jet", &digest, CLEAR_BYTES).is_err());
        assert!(intent(&key, &digest, CLEAR_BYTES - 1).is_err());
        assert!(intent(&key, &digest, CLEAR_BYTES + OVERHEAD + 1).is_err());
        Ok(())
    }
}
