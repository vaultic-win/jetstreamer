//! Authenticated encrypted custody of retired checkpoint inputs for epoch 227.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding227::{self, Route};
use std::os::unix::fs::DirBuilderExt;

const OVERHEAD: u64 = 32 << 20;
const KEY_NAME: &str = "archive-custody.key";

#[path = "holding_foundation_archive227_retire.rs"]
mod retire;

fn object_key(archive: &Bound) -> String {
    format!("{SUBPREFIX}encrypted-archive227/{}.blob", archive.sha256)
}

fn format_name(route: &Route) -> String {
    format!("openpgp-aes256-epoch227-checkpoint-{}", route.last)
}

fn wire_intent(route: &Route, archive: &Bound, sha: &str, length: u64) -> (String, Value) {
    (
        format!("archive227-{}-intent-{sha}.json", route.last),
        json!({"schema":"foundation-epoch227-encrypted-retained-archive-intent-v1",
            "archive":archive,"object_key":object_key(archive),
            "ciphertext_sha256":sha,"ciphertext_length":length}),
    )
}

fn wire_intent_binding(route: &Route, archive: &Bound, sha: &str, length: u64) -> Result<Bound> {
    let (name, value) = wire_intent(route, archive, sha, length);
    let mut bytes = serde_json::to_vec_pretty(&value)?;
    bytes.push(b'\n');
    Ok(Bound {
        path: Path::new(STATE).join("receipts").join(name),
        sha256: hex_lower(&Sha256::digest(bytes)),
    })
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    qualification: Bound,
    admission: Option<Bound>,
    existing_ciphertext: Option<openpgp::ExistingCiphertext>,
}

fn route(action: &str) -> Option<&'static Route> {
    holding227::ROUTES
        .iter()
        .find(|route| [route.check, route.park].contains(&action))
}

pub(super) fn command(action: &str) -> bool {
    route(action).is_some() || retire::route(action).is_some()
}

fn qualified(
    route: &Route,
    qualification: &Bound,
    candidate: &Value,
    archive: &Bound,
) -> Result<()> {
    ensure!(
        qualification.path == Path::new(route.qualification.0)
            && qualification.sha256 == route.qualification.1,
        "foreign epoch 227 custody fixture"
    );
    let proof = saved(qualification)?;
    let prepared: Bound = serde_json::from_value(proof["preparation"].clone())?;
    let fixture = &proof["roundtrip"];
    let bytes = candidate["identity"]["bytes"]
        .as_u64()
        .context("archive length")?;
    let ciphertext = fixture["ciphertext_bytes"]
        .as_u64()
        .context("fixture ciphertext length")?;
    ensure!(
        prepared.path == Path::new(route.preparation.0)
            && prepared.sha256 == route.preparation.1
            && proof["schema"] == "foundation-epoch227-local-openpgp-qualification-v1"
            && proof["cgroup_drained"] == true
            && fixture["plaintext_sha256"] == archive.sha256
            && fixture["plaintext_bytes"] == bytes
            && (bytes..=bytes + OVERHEAD).contains(&ciphertext)
            && fixture["staged_ciphertext_verified"] == true
            && fixture["source_unchanged"] == true
            && fixture["truncated_ciphertext_rejected"] == true
            && fixture["r2_mutations"] == false
            && proof["gpg_sha256"] == hex_lower(&Sha256::digest(fs::read("/usr/bin/gpg")?)),
        "epoch 227 custody does not match the closed OpenPGP fixture"
    );
    Ok(())
}

fn current_source(route: &Route, candidate: &Value, source: &Path) -> Result<Stamp> {
    ensure!(
        route.source()? == *candidate,
        "epoch 227 custody source changed"
    );
    Ok(Stamp::of(&fs::symlink_metadata(source)?))
}

fn check_closed(candidate: &Value, archive: &Path) -> Result<()> {
    let terminal: Bound = serde_json::from_value(candidate["closed_terminal"].clone())?;
    let terminal = saved(&terminal)?;
    let producer = terminal["unit"]
        .as_str()
        .context("closed epoch 227 owner")?;
    let invocation = terminal["invocation_id"]
        .as_str()
        .context("closed epoch 227 invocation")?;
    let owner = closure::properties(producer, invocation, true)?;
    ensure!(
        owner["ActiveState"] == "inactive"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(producer)
                .try_exists()?,
        "epoch 227 custody source still has a live producer"
    );
    no_references(archive)?;
    Ok(())
}

fn park_floors(
    route: &Route,
    candidate: &Value,
    admission: &Bound,
    before: &Stamp,
) -> Result<(u64, u64)> {
    ensure!(
        admission.path == route.root().join("admission.json"),
        "foreign epoch 227 custody admission"
    );
    let admission = saved(admission)?;
    let quote: Bound = serde_json::from_value(admission["roster"].clone())?;
    let fit = saved(&quote)?;
    let capacity = &fit["capacity"];
    let scope = &fit[holding227::QUOTE];
    let measured = fit["recorded_unix_seconds"]
        .as_u64()
        .context("epoch 227 roster clock")?;
    ensure!(
        admission["schema"] == holding227::ADMISSION_SCHEMA
            && admission["unit"] == route.unit
            && admission["candidate"] == *candidate
            && admission["retirement_authorized"] == false
            && fit["schema"] == holding227::SCHEMA
            && fit["filesystem_device"] == before.device
            && scope["unit"] == route.unit
            && scope["candidate"] == *candidate
            && scope["tmpfs_bytes"] == route.tmpfs_bytes
            && scope["last_slot"] == route.last
            && clock()?.checked_sub(measured).is_some_and(|age| age <= 90)
            && capacity["fits"] == true
            && capacity["candidate_disk_bytes"] == holding227::DISK
            && capacity["candidate_total_memory_bytes"] == route.memory(),
        "epoch 227 park requires a fresh full-roster fit"
    );
    let floor = capacity["guard_floor_bytes"]
        .as_u64()
        .filter(|floor| *floor > 0)
        .context("protected disk floor")?;
    let protected = capacity["protected_existing_disk_bytes"]
        .as_u64()
        .filter(|size| *size >= floor)
        .context("protected disk commitments")?;
    Ok((protected, floor))
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if let Some((route, check)) = retire::route(action) {
        return retire::run(route, check, value).await;
    }
    let route = route(action).context("unknown epoch 227 custody action")?;
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == holding227::PLAN_SCHEMA,
        "foreign epoch 227 custody plan"
    );
    mapping(&plan.mapping)?;
    let candidate = route.source()?;
    let archive: Bound = serde_json::from_value(candidate["artifact"].clone())?;
    let source = &archive.path;
    qualified(route, &plan.qualification, &candidate, &archive)?;
    let before = current_source(route, &candidate, source)?;
    check_closed(&candidate, source)?;
    if action == route.check {
        ensure!(
            plan.admission.is_none() && plan.existing_ciphertext.is_none(),
            "read-only custody inspection cannot carry admission or a retry identity"
        );
        println!(
            "{}",
            json!({"epoch":227,"last_slot":route.last,"archive":archive,"source_identity":before,
            "tmpfs_bytes":route.tmpfs_bytes,"ram_bytes":route.memory(),"remote_mutations":false,
            "retirement_authorized":false})
        );
        return Ok(());
    }
    let admission = plan.admission.context("epoch 227 park admission missing")?;
    let (protected, floor) = park_floors(route, &candidate, &admission, &before)?;
    accounts229::admitted_scope(route.unit, route.memory())?;
    let status = fs::read_to_string("/proc/self/status")?;
    ensure!(
        status.lines().any(|line| line
            .strip_prefix("Cpus_allowed_list:")
            .is_some_and(|cpus| cpus.trim() == holding227::CPUS)),
        "epoch 227 park escaped its admitted CPUs"
    );
    let tmpfs = PathBuf::from(format!("/tmp/foundation-227-{}-custody", route.last));
    accounts229::tmpfs_scope(&tmpfs, route.tmpfs_bytes, before.length + OVERHEAD)?;
    ensure!(
        available(source)?
            >= protected
                .checked_add(holding227::DISK)
                .context("custody budget overflow")?,
        "epoch 227 park would cross protected disk commitments"
    );

    let home = tmpfs.join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&home)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 227 holding bucket");
    let store = s3_client(&config);
    let key = object_key(&archive);
    let format = format_name(route);
    ensure!(
        route.last == 98_178_132 || plan.existing_ciphertext.is_none(),
        "foreign epoch 227 ciphertext recovery pin"
    );
    let readback = if route.last == 98_178_132 {
        openpgp::ParkReadback {
            concurrency: 1,
            retry: RemoteRangeRetry {
                idle_timeout: Some(std::time::Duration::from_secs(30)),
                total_timeout: Some(std::time::Duration::from_secs(100)),
                range_size_limit: Some(64 << 20),
                timeout_subrange_size: Some(8 << 20),
                max_retries: 4,
            },
            existing: plan.existing_ciphertext,
        }
    } else {
        openpgp::ParkReadback::default()
    };
    let (remote, encrypted_sha) = openpgp::park_with_readback(
        &store,
        openpgp::Park {
            object_key: &key,
            source_path: source,
            before: &before,
            clear_sha: &archive.sha256,
            cipher_overhead: OVERHEAD,
            key_root: &route.root(),
            key_name: KEY_NAME,
            tmpfs: &tmpfs,
            format: &format,
        },
        &home,
        readback,
        |sha, length| {
            let (name, value) = wire_intent(route, &archive, sha, length);
            receipt(&name, &value)?;
            Ok(())
        },
        |sha, length| wire_intent_binding(route, &archive, sha, length),
        || current_source(route, &candidate, source),
    )
    .await?;
    ensure!(
        current_source(route, &candidate, source)? == before && available(source)? >= floor,
        "epoch 227 source or protected floor changed during custody"
    );
    check_closed(&candidate, source)?;
    let manifest = json!({"schema":"foundation-epoch227-encrypted-retained-archive-manifest-v1",
        "epoch":227,"first_slot":route.first,"last_slot":route.last,
        "object_key":key,"object_etag":remote.etag,"ciphertext_length":remote.length,
        "ciphertext_sha256":encrypted_sha,"format":format,"plaintext_length":before.length,
        "plaintext_sha256":archive.sha256,"archive":archive,"canonical_archive":false});
    let manifest_bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&manifest_bytes));
    let marker = manifest_key(&manifest_sha)?;
    small_create(&store, &marker, &manifest_bytes).await?;
    let result = receipt(
        &format!("archive227-{}-custody-{}.json", route.last, spec.sha256),
        &json!({"schema":"foundation-epoch227-encrypted-retained-archive-custody-v1",
            "plan":spec,"admission":admission,"qualification":plan.qualification,"source_identity":before,
            "manifest":manifest,"manifest_key":marker,"manifest_sha256":manifest_sha,
            "invocation_id":env::var("INVOCATION_ID")?,"remote_authenticated_decryption_verified":true,
            "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
            "retirement_authorized":false,"publication_authorized":false}),
    )?;
    println!("{}", result.display());
    Ok(())
}
