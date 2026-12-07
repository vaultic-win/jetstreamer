//! Authenticated byte custody of the closed epoch 296 partial after the codec failure.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding296_codec as scope;
use std::os::unix::fs::DirBuilderExt;

pub(super) const CHECK: &str = "holding-foundation-296-codec-partial-check";
const FORMAT: &str = "openpgp-aes256-epoch296-codec-partial";
const KEY: &str = "partial-custody.key";
const MANIFEST: &str = "foundation-epoch296-codec-partial-manifest-v1";
const CUSTODY: &str = "foundation-epoch296-codec-partial-custody-v1";

#[path = "holding_foundation_failed296_codec_retire.rs"]
mod retire;
#[path = "holding_foundation_failed296_prefix_poh.rs"]
mod prefix_poh;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    admission: Option<Bound>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Source {
    path: PathBuf,
    device: u64,
    inode: u64,
    length: u64,
    mtime_ns: i128,
    ctime_ns: i128,
    allocated_bytes: u64,
}

impl Source {
    fn stamp(&self) -> Stamp {
        Stamp {
            device: self.device,
            inode: self.inode,
            length: self.length,
            uid: 1000,
            gid: 1000,
            mode: 0o600,
            links: 1,
            mtime_ns: self.mtime_ns,
            ctime_ns: self.ctime_ns,
        }
    }

    fn verify(&self) -> Result<Stamp> {
        let metadata = self.path.symlink_metadata()?;
        let observed = Stamp::of(&metadata);
        ensure!(
            self.path.canonicalize()? == self.path
                && metadata.is_file()
                && observed == self.stamp()
                && metadata.blocks().checked_mul(512) == Some(self.allocated_bytes),
            "epoch 296 partial identity changed"
        );
        Ok(observed)
    }
}

pub(super) fn prefix_poh_command(action: &str) -> bool {
    matches!(action, prefix_poh::CHECK | prefix_poh::ACTION | prefix_poh::RESTORE)
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | scope::PARK | prefix_poh::CHECK | prefix_poh::ACTION | prefix_poh::RESTORE) || retire::command(action)
}

fn evidence() -> Result<(Bound, Source, String)> {
    let binding = Bound {
        path: PathBuf::from(scope::EVIDENCE),
        sha256: scope::EVIDENCE_SHA
            .context("epoch 296 rehash evidence is unsealed")?
            .to_owned(),
    };
    let proof = saved(&binding)?;
    scope::validate_evidence(&proof)?;
    let source = serde_json::from_value(proof["source"].clone())?;
    let sha = proof["sha256"]
        .as_str()
        .context("missing epoch 296 partial digest")?
        .to_owned();
    Ok((binding, source, sha))
}

fn verify_failed_run() -> Result<()> {
    let terminal = saved(&Bound {
        path: PathBuf::from("/var/lib/jetstreamer/horizon296-full-retry-v2/terminal.json"),
        sha256: "09b6539ac6bdc157dbb42c7159be99df5515093011774b260ffa331c3966c243".into(),
    })?;
    let producer = closure::properties(scope::PRODUCER, scope::PRODUCER_ID, true)?;
    let failed = producer["ActiveState"] == "failed"
        && producer["Result"] == "exit-code"
        && producer["ExecMainStatus"] == "1"
        && producer["InvocationID"] == scope::PRODUCER_ID;
    ensure!(
        terminal["unit"] == scope::PRODUCER
            && terminal["invocation_id"] == scope::PRODUCER_ID
            && terminal["exit_status"] == 1
            && terminal["guard_drained"] == true
            && (failed || producer["LoadState"] == "not-found")
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(scope::PRODUCER)
                .try_exists()?,
        "epoch 296 failed producer is no longer drained"
    );
    for unit in [
        "horizon-296-full-retry-protective-v2.service",
        "horizon-296-full-retry-protective-v2.timer",
    ] {
        let state = closure::properties(unit, "", true)?;
        ensure!(
            state["ActiveState"] == "inactive",
            "epoch 296 protective unit is active: {unit}"
        );
    }
    closure::successful_drained_service(scope::REHASH, scope::REHASH_ID)?;
    Ok(())
}

fn object_key(sha: &str) -> String {
    format!("{SUBPREFIX}encrypted-codec-partial296/{sha}.blob")
}

fn intent(evidence: &Bound, key: &str, wire_sha: &str, length: u64) -> Result<(String, Value)> {
    ensure!(
        digest(wire_sha) && (scope::BYTES..=scope::BYTES + scope::OVERHEAD).contains(&length),
        "epoch 296 ciphertext is outside the qualified envelope"
    );
    Ok((
        format!("codec-partial296-intent-{wire_sha}.json"),
        json!({"schema":"foundation-epoch296-codec-partial-intent-v1", "evidence":evidence,
            "object_key":key, "ciphertext_sha256":wire_sha, "ciphertext_length":length, "format":FORMAT}),
    ))
}

fn park_floors(admission: &Bound, evidence: &Bound, before: &Stamp) -> Result<(u64, u64)> {
    ensure!(
        admission.path == Path::new(scope::ROOT).join("admission.json"),
        "foreign epoch 296 park admission"
    );
    let admitted = saved(admission)?;
    let roster: Bound = serde_json::from_value(admitted["roster"].clone())?;
    let fit = saved(&roster)?;
    let capacity = &fit["capacity"];
    let amount = |field: &str| {
        capacity[field]
            .as_u64()
            .with_context(|| format!("missing {field}"))
    };
    let measured = fit["recorded_unix_seconds"]
        .as_u64()
        .context("epoch 296 roster clock")?;
    let disk = amount("required_disk_bytes")?;
    let floor = amount("guard_floor_bytes")?;
    let hard = amount("required_hard_memory_bytes")?;
    let remaining = amount("required_remaining_memory_bytes")?;
    let total = amount("host_total_memory_bytes")?;
    let available_memory = amount("available_memory_bytes")?;
    let supplemental = admitted["supplemental_memory_bytes"]
        .as_u64()
        .context("missing supplemental booking")?;
    let memory = scope::MEMORY
        .checked_add(supplemental)
        .context("epoch 296 memory overflow")?;
    ensure!(
        admitted["schema"] == scope::ADMISSION_SCHEMA
            && admitted["unit"] == scope::UNIT
            && admitted["evidence"] == json!(evidence)
            && admitted["retirement_authorized"] == false
            && admitted["tmpfs_bytes"] == scope::SCRATCH
            && admitted["disk_bytes"] == scope::DISK
            && fit["schema"] == "foundation-active-capacity-census-v1"
            && fit["filesystem_device"] == before.device
            && fit["admission_issued"] == false
            && capacity["fits"] == true
            && capacity["protected_226_suffix_state"] == "verified-closed"
            && clock()?.checked_sub(measured).is_some_and(|age| age <= 90)
            && floor > 0
            && disk >= floor
            && hard.checked_add(memory).is_some_and(|n| n <= total)
            && remaining
                .checked_add(memory)
                .is_some_and(|n| n <= available_memory),
        "epoch 296 park requires a fresh protected fleet fit"
    );
    Ok((
        disk.checked_add(scope::DISK)
            .context("epoch 296 disk overflow")?,
        floor,
    ))
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if retire::command(action) {
        return retire::run(action, value).await;
    }
    if matches!(action, prefix_poh::CHECK | prefix_poh::ACTION | prefix_poh::RESTORE) {
        return prefix_poh::run(action, value, spec).await;
    }
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == scope::PLAN_SCHEMA,
        "foreign epoch 296 codec custody plan"
    );
    mapping(&plan.mapping)?;
    let (evidence, source, sha) = evidence()?;
    verify_failed_run()?;
    let before = source.verify()?;
    ensure!(
        retirement::absent(&source.path.with_extension("jet.sha256"))?,
        "epoch 296 partial has a checksum sidecar"
    );
    no_references(&source.path)?;
    if action == CHECK {
        ensure!(
            plan.admission.is_none(),
            "inspection cannot carry park admission"
        );
        println!(
            "{}",
            json!({"epoch":296,"evidence":evidence,"source_identity":before,
            "tmpfs_bytes":scope::SCRATCH,"ram_bytes":scope::MEMORY,"remote_mutations":false,
            "retirement_authorized":false})
        );
        return Ok(());
    }
    let admission = plan.admission.context("missing epoch 296 park admission")?;
    let (disk, floor) = park_floors(&admission, &evidence, &before)?;
    accounts229::admitted_scope(scope::UNIT, scope::MEMORY)?;
    ensure!(
        fs::read_to_string("/proc/self/status")?
            .lines()
            .any(|line| line
                .strip_prefix("Cpus_allowed_list:")
                .is_some_and(|cpus| cpus.trim() == scope::CPUS)),
        "epoch 296 custody escaped its booked CPUs"
    );
    let tmpfs = Path::new(scope::TMPFS);
    accounts229::tmpfs_scope(tmpfs, scope::SCRATCH, scope::BYTES + scope::OVERHEAD)?;
    ensure!(
        available(&source.path)? >= disk,
        "epoch 296 custody would cross the disk reserve"
    );
    let home = tmpfs.join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&home)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 296 bucket");
    let client = s3_client(&config);
    let key = object_key(&sha);
    let (remote, wire_sha) = openpgp::park(
        &client,
        openpgp::Park {
            object_key: &key,
            source_path: &source.path,
            before: &before,
            clear_sha: &sha,
            cipher_overhead: scope::OVERHEAD,
            key_root: Path::new(scope::ROOT),
            key_name: KEY,
            tmpfs,
            format: FORMAT,
        },
        &home,
        |wire_sha, length| {
            let (name, value) = intent(&evidence, &key, wire_sha, length)?;
            receipt(&name, &value)?;
            Ok(())
        },
        |wire_sha, length| {
            let (name, value) = intent(&evidence, &key, wire_sha, length)?;
            let mut bytes = serde_json::to_vec_pretty(&value)?;
            bytes.push(b'\n');
            Ok(Bound {
                path: Path::new(STATE).join("receipts").join(name),
                sha256: hex_lower(&Sha256::digest(bytes)),
            })
        },
        || source.verify(),
    )
    .await?;
    ensure!(
        source.verify()? == before && available(&source.path)? >= floor,
        "epoch 296 partial or protected floor changed during custody"
    );
    verify_failed_run()?;
    no_references(&source.path)?;
    let manifest = json!({"schema":MANIFEST,"epoch":296,"object_key":key,"object_etag":remote.etag,
        "ciphertext_length":remote.length,"ciphertext_sha256":wire_sha,"format":FORMAT,
        "plaintext_length":scope::BYTES,"plaintext_sha256":sha,"evidence":evidence,
        "canonical_archive":false,"resumable_checkpoint":false});
    let bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&manifest_sha)?;
    small_create(&client, &marker, &bytes).await?;
    let result = receipt(
        &format!("codec-partial296-custody-{}.json", spec.sha256),
        &json!({"schema":CUSTODY,"epoch":296,"plan":spec,"admission":admission,"evidence":evidence,
            "invocation_id":env::var("INVOCATION_ID")?,"manifest":manifest,"manifest_key":marker,
            "manifest_sha256":manifest_sha,"remote_authenticated_decryption_verified":true,
            "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
            "publication_authorized":false,"local_retirement_authorized":false}),
    )?;
    println!("{}", result.display());
    Ok(())
}
