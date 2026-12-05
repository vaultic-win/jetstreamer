//! Encrypted byte custody for epoch 271's complete archive and unique epoch 272 tail.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding271_tail::{
    ADMISSION_SCHEMA, CPU_IDS, CPUS, DISK, FIRST_TAIL_SLOT, LAST_TAIL_SLOT, MEMORY, PARK,
    PLAN_SCHEMA, PROOF_SHA, QUOTE_KEY, ROOT, SCHEMA, SOURCE, SOURCE_BYTES, SOURCE_SHA,
    TAIL_POSITIONS, TMPFS_BYTES, UNIT,
};
use std::os::unix::fs::DirBuilderExt;

#[path = "holding_foundation_archive271_tail_retire.rs"]
mod retire;

const CHECK: &str = "holding-foundation-271-verification-tail-check";
const TMPFS: &str = "/tmp/foundation-271-verification-tail-custody";
// Packet overhead scales with the 195.9 GB source. This allowance still
// leaves more than 4 GiB inside the mounted scratch limit.
const OVERHEAD: u64 = 1 << 30;
const _: () = assert!(SOURCE_BYTES + OVERHEAD + (4 << 30) < TMPFS_BYTES);
const KEY_NAME: &str = "verification-tail-custody.key";
const FORMAT: &str = "openpgp-aes256-epoch271-verification-tail-v3";
const PRODUCER: &str = "horizon-perf-epoch271-v1814@tail-v3.service";
const PRODUCER_ID: &str = "94d458abbd614aa0a666b58d0225182a";
const EXTRACTOR: &str = "foundation-271-private-prefix-extraction-v1.service";
const EXTRACTOR_ID: &str = "97fe43afd20c4d36be1b1f40e37c7d28";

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

fn proof() -> Bound {
    Bound {
        path: Path::new(ROOT).join("closed-source.json"),
        sha256: PROOF_SHA.into(),
    }
}

fn checked_source(body: &Value) -> Result<Stamp> {
    let path = Path::new(SOURCE);
    let metadata = path.symlink_metadata()?;
    let stamp = Stamp::of(&metadata);
    let archive = &body["archive"];
    ensure!(
        body["schema"] == "foundation-epoch271-verification-tail-closed-source-v1"
            && body["publication_authorized"] == false
            && body["retirement_authorized"] == false
            && body["unique_retained_tail"]
                == json!({
                    "first_slot":FIRST_TAIL_SLOT,"last_slot":LAST_TAIL_SLOT,"positions":TAIL_POSITIONS
                })
            && metadata.is_file()
            && path.canonicalize()? == path
            && (stamp.length, stamp.uid, stamp.gid, stamp.mode, stamp.links)
                == (SOURCE_BYTES, 1000, 1000, 0o400, 1)
            && archive["path"] == SOURCE
            && archive["sha256"] == SOURCE_SHA
            && archive["identity"]
                == json!({
                    "device":stamp.device,"inode":stamp.inode,"bytes":stamp.length,
                    "mtime_ns":stamp.mtime_ns,"ctime_ns":stamp.ctime_ns,
                }),
        "epoch 271 verification tail differs from the sealed closed inode"
    );
    Ok(stamp)
}

fn verify_closed(body: &Value) -> Result<()> {
    verify_consumers(body, false)
}

fn verify_consumers(body: &Value, retirement: bool) -> Result<()> {
    for (unit, iid, event) in [
        (PRODUCER, PRODUCER_ID, "producer_pid1_success"),
        (EXTRACTOR, EXTRACTOR_ID, "extractor_pid1_success"),
    ] {
        ensure!(
            body[event]["UNIT"] == unit
                && body[event]["INVOCATION_ID"] == iid
                && body[event]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
            "missing exact epoch 271 closed consumer evidence"
        );
        closure::successful_drained_service(unit, iid)?;
    }
    for (unit, iid) in [
        (
            "horizon-271-v1814-tail-protective-v3.service",
            "60fc70becefe4715aacffed6b3ed7a76",
        ),
        ("horizon-271-v1814-tail-protective-v3.timer", ""),
    ] {
        let owner = closure::properties(unit, iid, true)?;
        let prior_state = &body["closed_units"][unit]["ActiveState"];
        // A collected obsolete guard is acceptable after the custody worker has
        // verified restoration and exited. Parking still uses the original state.
        let collected_guard = retirement
            && unit.ends_with(".service")
            && prior_state == "failed"
            && owner["LoadState"] == "not-found";
        ensure!(
            (owner["ActiveState"] == *prior_state || collected_guard)
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(unit)
                    .try_exists()?,
            "epoch 271 source guard changed: {unit}"
        );
    }
    let manifest: Bound = serde_json::from_value(body["manifest"].clone())?;
    ensure!(
        manifest.path == PathBuf::from(format!("{SOURCE}.segment.json"))
            && manifest.path.canonicalize()? == manifest.path,
        "foreign epoch 271 source manifest"
    );
    let bytes = read_stable_bounded(&manifest.path, MAX_METADATA, "epoch 271 source manifest")?;
    ensure!(
        manifest.sha256 == hex_lower(&Sha256::digest(&bytes)),
        "epoch 271 source manifest changed"
    );
    no_references(Path::new(SOURCE))?;
    Ok(())
}

fn matches_quote_scope(scope: &Value) -> bool {
    scope["unit"] == UNIT
        && scope["source"] == json!(proof())
        && scope["candidate_cpus"] == json!(CPU_IDS)
        && scope["tmpfs_bytes"] == TMPFS_BYTES
}

fn admissible(admission: &Bound, before: &Stamp) -> Result<(u64, u64)> {
    let root = Path::new(ROOT);
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 271 custody admission"
    );
    let admitted = saved(admission)?;
    let roster: Bound = serde_json::from_value(admitted["roster"].clone())?;
    let fit = saved(&roster)?;
    let capacity = &fit["capacity"];
    let scope = &fit[QUOTE_KEY];
    let measured = fit["recorded_unix_seconds"]
        .as_u64()
        .context("missing roster clock")?;
    ensure!(
        admitted["schema"] == ADMISSION_SCHEMA
            && admitted["unit"] == UNIT
            && admitted["source"] == json!(proof())
            && admitted["retirement_authorized"] == false
            && fit["schema"] == SCHEMA
            && matches_quote_scope(scope)
            && fit["filesystem_device"] == before.device
            && clock()?.checked_sub(measured).is_some_and(|age| age <= 90)
            && capacity["fits"] == true
            && capacity["candidate_disk_bytes"] == DISK
            && capacity["candidate_total_memory_bytes"] == MEMORY,
        "epoch 271 private tail custody requires a fresh complete roster fit"
    );
    let floor = capacity["guard_floor_bytes"]
        .as_u64()
        .filter(|v| *v > 0)
        .context("missing epoch 271 disk floor")?;
    let protected = capacity["protected_existing_disk_bytes"]
        .as_u64()
        .filter(|v| *v >= floor)
        .context("missing epoch 271 protected roster budget")?;
    Ok((protected, floor))
}

fn intent(key: &str, sha: &str, length: u64) -> Result<(String, Value)> {
    ensure!(
        digest(sha) && (SOURCE_BYTES..=SOURCE_BYTES + OVERHEAD).contains(&length),
        "foreign epoch 271 ciphertext identity"
    );
    Ok((
        format!("archive271-verification-tail-intent-{sha}.json"),
        json!({"schema":"foundation-epoch271-verification-tail-wire-intent-v1",
            "source":proof(),"object_key":key,"format":FORMAT,
            "ciphertext_sha256":sha,"ciphertext_length":length}),
    ))
}

fn intent_binding(key: &str, sha: &str, length: u64) -> Result<Bound> {
    let (name, value) = intent(key, sha, length)?;
    let mut bytes = serde_json::to_vec_pretty(&value)?;
    bytes.push(b'\n');
    Ok(Bound {
        path: Path::new(STATE).join("receipts").join(name),
        sha256: hex_lower(&Sha256::digest(bytes)),
    })
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if retire::command(action) {
        return retire::run(action, value, spec).await;
    }
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == PLAN_SCHEMA,
        "foreign epoch 271 verification tail custody plan"
    );
    mapping(&plan.mapping)?;
    let body = saved(&proof())?;
    ensure!(
        body["mapping"] == json!(plan.mapping),
        "epoch 271 approved mapping changed"
    );
    let before = checked_source(&body)?;
    verify_closed(&body)?;
    if action == CHECK {
        ensure!(
            plan.admission.is_none(),
            "archive check requires an unadmitted plan"
        );
        println!(
            "{}",
            json!({"epoch":271,"source":proof(),"identity":before,
            "tmpfs_bytes":TMPFS_BYTES,"memory_bytes":MEMORY,"retirement_authorized":false,
            "remote_mutations":false})
        );
        return Ok(());
    }
    let root = Path::new(ROOT);
    ensure!(
        action == PARK && spec.path == root.join("park.json"),
        "foreign epoch 271 custody action"
    );
    let admission = plan
        .admission
        .context("epoch 271 custody admission missing")?;
    let (protected, floor) = admissible(&admission, &before)?;
    accounts229::admitted_scope(UNIT, MEMORY)?;
    let status = fs::read_to_string("/proc/self/status")?;
    ensure!(
        status.lines().any(|line| line
            .strip_prefix("Cpus_allowed_list:")
            .is_some_and(|list| list.trim() == CPUS)),
        "epoch 271 custody escaped its admitted CPUs"
    );
    let tmpfs = Path::new(TMPFS);
    accounts229::tmpfs_scope(tmpfs, TMPFS_BYTES, SOURCE_BYTES + OVERHEAD)?;
    let source = Path::new(SOURCE);
    ensure!(
        available(source)?
            >= protected
                .checked_add(DISK)
                .context("custody budget overflow")?,
        "epoch 271 custody would cross the protected disk budget"
    );

    let home = tmpfs.join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&home)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 271 holding bucket");
    let client = s3_client(&config);
    let key = format!("{SUBPREFIX}encrypted-archive271-verification-tail/{SOURCE_SHA}.blob");
    let (remote, wire_sha) = openpgp::park(
        &client,
        openpgp::Park {
            object_key: &key,
            source_path: source,
            before: &before,
            clear_sha: SOURCE_SHA,
            cipher_overhead: OVERHEAD,
            key_root: root,
            key_name: KEY_NAME,
            tmpfs,
            format: FORMAT,
        },
        &home,
        |sha, length| {
            let (name, value) = intent(&key, sha, length)?;
            receipt(&name, &value)?;
            Ok(())
        },
        |sha, length| intent_binding(&key, sha, length),
        || checked_source(&body),
    )
    .await?;
    ensure!(
        checked_source(&body)? == before && available(source)? >= floor,
        "epoch 271 source or protected capacity changed during custody"
    );
    verify_closed(&body)?;
    let manifest = json!({"schema":"foundation-epoch271-encrypted-verification-tail-manifest-v1",
        "epoch":271,"retained_tail":body["unique_retained_tail"],
        "object_key":key,"object_etag":remote.etag,"ciphertext_length":remote.length,
        "ciphertext_sha256":wire_sha,"format":FORMAT,"plaintext_length":SOURCE_BYTES,
        "plaintext_sha256":SOURCE_SHA,"source_manifest_sha256":body["manifest"]["sha256"],
        "canonical_archive":false});
    let bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&bytes));
    let manifest_object = manifest_key(&manifest_sha)?;
    small_create(&client, &manifest_object, &bytes).await?;
    let result = receipt(
        &format!("archive271-verification-tail-custody-{}.json", spec.sha256),
        &json!({"schema":"foundation-epoch271-encrypted-verification-tail-custody-v1",
        "plan":spec,"admission":admission,"source":proof(),"source_identity":before,
        "manifest":manifest,"manifest_key":manifest_object,"manifest_sha256":manifest_sha,
        "invocation_id":env::var("INVOCATION_ID")?,"remote_authenticated_decryption_verified":true,
        "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
        "retirement_authorized":false,"publication_authorized":false}),
    )?;
    println!("{}", result.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_native_cpu_array_and_rejects_changed_scope() {
        let quote = json!({
            "unit": UNIT,
            "source": proof(),
            "candidate_cpus": [20, 21],
            "tmpfs_bytes": TMPFS_BYTES
        });
        assert!(matches_quote_scope(&quote));

        for (field, value) in [
            ("candidate_cpus", json!("20-21")),
            ("candidate_cpus", json!([20, 22])),
            ("tmpfs_bytes", json!(TMPFS_BYTES - 1)),
            ("source", json!(null)),
        ] {
            let mut changed = quote.clone();
            changed[field] = value;
            assert!(!matches_quote_scope(&changed), "{field}");
        }
    }
}
