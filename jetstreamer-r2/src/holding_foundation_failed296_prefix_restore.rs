//! Single-copy seekable restore of the independently verified epoch 296 prefix.
use super::*;

pub(super) const ACTION: &str = "holding-foundation-296-codec-prefix-restore";
const STATE_ROOT: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-restore-v1";
const MOUNT_ROOT: &str = "/run/foundation-296-retained-prefix";
const UNIT: &str = "foundation-296-retained-prefix-restore-v1.service";
const MOUNT_BYTES: u64 = 128 << 30;
const RAM_BYTES: u64 = 144 << 30;
const HOME_BYTES: u64 = 128 << 20;
const CPUS: &str = "48-55";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RestorePlan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    prefix_drain: Bound,
    admission: Bound,
}

fn verified_prefix(plan: &RestorePlan) -> Result<Bound> {
    ensure!(
        plan.prefix_drain.path == Path::new(ROOT).join("verified-drain.json"),
        "foreign epoch 296 prefix closeout"
    );
    let drain = saved(&plan.prefix_drain)?;
    let proof: Bound = serde_json::from_value(drain["completion"].clone())?;
    let launch_ref: Bound = serde_json::from_value(drain["launch"].clone())?;
    ensure!(
        launch_ref.path == Path::new(ROOT).join("launch.json")
            && proof.path == Path::new(ROOT).join("result.json")
            && drain["pid1_success_cursor"]
                .as_str()
                .is_some_and(|value| !value.is_empty())
            && drain["publication_authorized"] == false,
        "prefix verification did not cleanly drain"
    );
    let launch = saved(&launch_ref)?;
    let outcome = saved(&proof)?;
    let request = anchored(REQUEST, REQUEST_SHA);
    ensure!(
        outcome["schema"] == "foundation-epoch296-prefix-stream-poh-v1"
            && outcome["invocation_id"] == launch["owner"]["InvocationID"]
            && outcome["admission"] == launch["admission"]
            && launch["owner"]["Id"] == super::UNIT
            && outcome["custody"] == json!(plan.custody)
            && outcome["request"] == json!(request)
            && outcome["remote_ciphertext_sha256_verified"] == true
            && outcome["retained_plaintext_sha256_verified"] == true
            && outcome["publication_authorized"] == false
            && report_matches(&outcome["proof"], &saved(&request)?),
        "prior prefix verification does not bind the complete restored input"
    );
    Ok(proof)
}

fn validate_admission(plan: &RestorePlan, mount: &Path) -> Result<()> {
    ensure!(
        plan.admission.path == Path::new(STATE_ROOT).join("admission.json"),
        "foreign epoch 296 restore admission"
    );
    let admission = saved(&plan.admission)?;
    let roster_ref: Bound = serde_json::from_value(admission["roster"].clone())?;
    let roster = saved(&roster_ref)?;
    let cap = &roster["capacity"];
    let fleet_ref: Bound = serde_json::from_value(roster["fleet"].clone())?;
    let fleet = evidence_with_limit(&fleet_ref, false, 8 << 20)?;
    let fixture = anchored(
        "/var/lib/jetstreamer/horizon296-single-copy-seekable-mount-fixture-v1/fixture.json",
        "c1aa11bace3af8f63c6a4b6277fb446a800b707323e23ff118dbd9a86e0300cd",
    );
    let qualification = saved(&fixture)?;
    let support_disk = admission["supplemental_home_bytes"]
        .as_u64()
        .context("missing support disk envelope")?;
    let support_ram = admission["supplemental_ram_bytes"]
        .as_u64()
        .context("missing support RAM envelope")?;
    let booked = admission["recorded_unix_seconds"]
        .as_u64()
        .context("missing restore admission time")?;
    let recorded = roster["recorded_unix_seconds"]
        .as_u64()
        .context("missing restore census time")?;
    let fs = mount.symlink_metadata()?;
    let state = Path::new(STATE_ROOT);
    let home_required = cap["required_disk_bytes"]
        .as_u64()
        .and_then(|bytes| bytes.checked_add(HOME_BYTES)?.checked_add(support_disk))
        .context("missing protected restore disk envelope")?;
    let hard_required = cap["required_hard_memory_bytes"]
        .as_u64()
        .and_then(|bytes| bytes.checked_add(RAM_BYTES)?.checked_add(support_ram))
        .context("missing protected restore RAM envelope")?;
    let live_required = cap["required_remaining_memory_bytes"]
        .as_u64()
        .and_then(|bytes| bytes.checked_add(RAM_BYTES)?.checked_add(support_ram))
        .context("missing protected cgroup growth")?;
    ensure!(
        admission["schema"] == "foundation-epoch296-prefix-restore-admission-v1"
            && admission["unit"] == UNIT
            && admission["prefix_drain"] == json!(plan.prefix_drain)
            && admission["custody"] == json!(plan.custody)
            && admission["mount"] == json!(mount)
            && admission["mount_device"] == fs.dev()
            && admission["mount_inode"] == fs.ino()
            && admission["mount_bytes"] == MOUNT_BYTES
            && admission["ram_bytes"] == RAM_BYTES
            && admission["home_bytes"] == HOME_BYTES
            && admission["cpus"] == CPUS
            && admission["publication_authorized"] == false
            && roster["schema"] == "foundation-active-capacity-census-v1"
            && fleet["first_epoch"] == 201
            && fleet["last_epoch"] == 300
            && admission["fixture"] == json!(fixture)
            && qualification["mount_drained"] == true
            && qualification["swap_max_bytes"] == 0
            && roster["admission_issued"] == false
            && roster["publication_authorized"] == false
            && cap["fits"] == true
            && cap["protected_226_suffix_state"] == "verified-closed"
            && cap["available_disk_bytes"]
                .as_u64()
                .is_some_and(|bytes| bytes >= home_required)
            && cap["host_total_memory_bytes"]
                .as_u64()
                .is_some_and(|bytes| bytes >= hard_required)
            && cap["available_memory_bytes"]
                .as_u64()
                .is_some_and(|bytes| bytes >= live_required)
            && recorded <= booked
            && clock()?.checked_sub(recorded).is_some_and(|age| age < 90)
            && roster["filesystem_device"] == state.metadata()?.dev()
            && fs.dev() != state.metadata()?.dev()
            && available(state)? >= home_required,
        "prefix restore requires fresh capacity through its exact mount and cgroup"
    );
    accounts229::admitted_scope(UNIT, RAM_BYTES)?;
    ensure!(
        fs::read_to_string("/proc/self/status")?
            .lines()
            .filter_map(|line| line.strip_prefix("Cpus_allowed_list:"))
            .any(|line| line.trim() == CPUS),
        "epoch 296 prefix restore escaped its assigned CPUs"
    );
    accounts229::tmpfs_scope(mount, MOUNT_BYTES, scope::BYTES)?;
    Ok(())
}

pub(super) async fn run(value: Value, spec: &Bound) -> Result<()> {
    let plan: RestorePlan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == "foundation-epoch296-prefix-restore-plan-v1",
        "foreign epoch 296 prefix restore plan"
    );
    let verified = verified_prefix(&plan)?;
    let (key, custody) = key_and_custody(&Plan {
        schema: "foundation-epoch296-prefix-poh-plan-v1".into(),
        mapping: plan.mapping.clone(),
        custody: plan.custody.clone(),
        admission: None,
    })?;
    let mount = Path::new(MOUNT_ROOT);
    let state = Path::new(STATE_ROOT);
    private(state)?;
    validate_admission(&plan, mount)?;
    let pending = tempfile::NamedTempFile::new_in(mount)?;
    let destination = mount.join("epoch-296-retained-prefix.jet");
    let clear = pending.reopen()?;
    let evidence = state.join("restored.json");
    ensure!(!evidence.try_exists()?, "restore evidence already exists");
    let manifest = &custody["manifest"];
    let remote_key = object_key(CLEAR_SHA);
    let wire = manifest["ciphertext_sha256"]
        .as_str()
        .context("missing prefix ciphertext digest")?;
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing prefix ETag")?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 296 holding bucket");
    let client = s3_client(&config);
    openpgp::authenticated_head(&client, &custody, &remote_key, WIRE_BYTES, wire, etag).await?;
    let home = tempfile::tempdir_in(state)?;
    let gpg_path = home.path().join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&gpg_path)?;
    let mount_before = mount.symlink_metadata()?;
    openpgp::read_decrypted_with_retry(
        &client,
        RemoteReadSpec {
            bucket: BUCKET,
            key: &remote_key,
            etag,
            expected_length: WIRE_BYTES,
            expected_sha256: wire,
            concurrency: 8,
        },
        RemoteRangeRetry {
            idle_timeout: Some(Duration::from_secs(40)),
            total_timeout: Some(Duration::from_secs(180)),
            range_size_limit: Some(32 << 20),
            timeout_subrange_size: Some(4 << 20),
            ..RemoteRangeRetry::default()
        },
        openpgp::gpg(&gpg_path, &key)?,
        move |plaintext| {
            openpgp::copy_verified_plaintext(
                plaintext,
                &clear,
                scope::BYTES,
                CLEAR_SHA,
                || Ok(()),
            )?;
            clear.sync_all()?;
            Ok(())
        },
    )
    .await?;
    let incoming = regular_identity(pending.path())?;
    ensure!(
        incoming.length == scope::BYTES
            && hash_and_etag(pending.path(), incoming, DEFAULT_PART_SIZE)?.sha256_hex == CLEAR_SHA,
        "restored prefix local reread differs from the sealed plaintext"
    );
    openpgp::authenticated_head(&client, &custody, &remote_key, WIRE_BYTES, wire, etag).await?;
    let mount_after = mount.symlink_metadata()?;
    ensure!(
        (mount_before.dev(), mount_before.ino()) == (mount_after.dev(), mount_after.ino())
            && pending.as_file().metadata()?.dev() == mount_after.dev()
            && !destination.try_exists()?,
        "epoch 296 persistent output mount or destination changed"
    );
    pending
        .as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    pending.as_file().sync_all()?;
    pending.persist_noclobber(&destination)?;
    File::open(mount)?.sync_all()?;
    let metadata = destination.symlink_metadata()?;
    ensure!(
        metadata.is_file()
            && metadata.nlink() == 1
            && metadata.len() == scope::BYTES
            && metadata.dev() == mount_after.dev(),
        "committed prefix lost its exact private scope"
    );
    persist_with_limit(
        &evidence,
        &json!({
            "schema":"foundation-epoch296-prefix-restore-completion-v1",
            "epoch":296,"plan":spec,"admission":plan.admission,"custody":plan.custody,
            "prefix_drain":plan.prefix_drain,"prefix_verification":verified,
            "invocation_id":env::var("INVOCATION_ID")?,
            "archive":{"path":destination,"length":scope::BYTES,"sha256":CLEAR_SHA,
                       "identity":Stamp::of(&metadata)},
            "mount":{"path":mount,"device":mount_after.dev(),"inode":mount_after.ino(),"bytes":MOUNT_BYTES},
            "ciphertext_staged":false,"plaintext_copies":1,
            "authenticated_ciphertext_and_plaintext_verified":true,"independent_local_reread_verified":true,
            "publication_authorized":false,
        }),
        1 << 20,
    )?;
    File::open(state)?.sync_all()?;
    println!("{}", evidence.display());
    Ok(())
}
