//! Single-copy seekable restore of the independently verified epoch 296 prefix.
use super::*;

pub(super) const ACTION: &str = "holding-foundation-296-codec-prefix-restore";
const STATE_ROOT: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-restore-v1";
const MOUNT_ROOT: &str = "/run/foundation-296-retained-prefix";
const UNIT: &str = "foundation-296-retained-prefix-restore-v1.service";
const RETRY_STATE_ROOT: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-restore-v2";
const RETRY_MOUNT_ROOT: &str = "/run/foundation-296-retained-prefix-v2";
const RETRY_UNIT: &str = "foundation-296-retained-prefix-restore-v2.service";

struct Route {
    state: &'static str,
    mount: &'static str,
    unit: &'static str,
}

fn route(spec_path: &Path) -> Result<Route> {
    for (state, mount, unit) in [
        (STATE_ROOT, MOUNT_ROOT, UNIT),
        (RETRY_STATE_ROOT, RETRY_MOUNT_ROOT, RETRY_UNIT),
    ] {
        if spec_path == Path::new(state).join("restore.json") {
            return Ok(Route { state, mount, unit });
        }
    }
    anyhow::bail!("foreign epoch 296 restore plan path")
}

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
    prerequisite: PrefixPrerequisite,
    admission: Bound,
}

#[derive(Deserialize, Serialize)]
#[serde(tag = "state", rename_all = "kebab-case", deny_unknown_fields)]
enum PrefixPrerequisite {
    Verified { drain: Bound },
    TimedOut { closure: Bound },
}

fn timed_out_prefix(plan: &RestorePlan, evidence: &Bound) -> Result<()> {
    ensure!(
        evidence.path == Path::new(ROOT).join("timed-out.json"),
        "foreign epoch 296 prefix timeout"
    );
    let closure = saved(evidence)?;
    let launch: Bound = serde_json::from_value(closure["launch"].clone())?;
    ensure!(
        launch.path == Path::new(ROOT).join("launch.json"),
        "foreign prefix stream launch"
    );
    let original = saved(&launch)?;
    let scope: Bound = serde_json::from_value(original["plan"].clone())?;
    let old_plan = saved(&scope)?;
    let observed = Command::new("/usr/bin/systemctl")
        .args([
            "show",
            "--property=ActiveState,ControlGroup,InvocationID,MainPID,Result",
            super::UNIT,
        ])
        .output()?;
    ensure!(
        observed.status.success(),
        "prefix PID 1 properties unavailable"
    );
    let body = String::from_utf8(observed.stdout)?;
    let fields: std::collections::BTreeMap<_, _> = body
        .lines()
        .filter_map(|line| line.split_once('='))
        .collect();
    let invocation = original["owner"]["InvocationID"]
        .as_str()
        .context("missing previous prefix invocation")?;
    ensure!(
        closure["schema"] == "foundation-epoch296-prefix-stream-timeout-v1"
            && closure["unit"] == super::UNIT
            && closure["invocation_id"] == invocation
            && closure["pid1_timeout_cursor"]
                .as_str()
                .is_some_and(|cursor| !cursor.is_empty())
            && closure["publication_authorized"] == false
            && original["owner"]["Id"] == super::UNIT
            && old_plan["custody"] == json!(plan.custody)
            && fields.get("ActiveState") == Some(&"failed")
            && fields.get("InvocationID") == Some(&invocation)
            && fields.get("MainPID") == Some(&"0")
            && fields.get("ControlGroup") == Some(&"")
            && fields.get("Result") == Some(&"timeout")
            && !Path::new(ROOT).join("result.json").try_exists()?
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(super::UNIT)
                .try_exists()?,
        "the original prefix verifier lacks an exact drained timeout"
    );
    Ok(())
}

fn verify_restored_prefix(input: File) -> Result<Value> {
    let reader_path = Path::new(VERIFIER);
    let reader = regular_identity(reader_path)?;
    ensure!(
        hash_and_etag(reader_path, reader, DEFAULT_PART_SIZE)?.sha256_hex == VERIFIER_SHA,
        "retained prefix verifier image changed"
    );
    let request = saved(&anchored(REQUEST, REQUEST_SHA))?;
    let output = Command::new(VERIFIER)
        .arg(REQUEST)
        .env("RAYON_NUM_THREADS", "8")
        .env("RUST_MIN_STACK", "67108864")
        .stdin(Stdio::from(input))
        .stderr(Stdio::inherit())
        .output()?;
    ensure!(
        output.status.success() && output.stdout.len() < 64 << 10,
        "restored prefix PoH verifier failed or returned excessive evidence"
    );
    let report: Value = serde_json::from_slice(&output.stdout)?;
    ensure!(
        report_matches(&report, &request),
        "restored prefix PoH scope differs"
    );
    Ok(report)
}

fn verified_prefix(plan: &RestorePlan, drain_ref: &Bound) -> Result<Bound> {
    ensure!(
        drain_ref.path == Path::new(ROOT).join("verified-drain.json"),
        "foreign epoch 296 prefix closeout"
    );
    let drain = saved(drain_ref)?;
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

fn suffix_226_closed(roster: &Value, fleet: &Value) -> bool {
    let cap = &roster["capacity"];
    if cap["protected_226_suffix_state"] == "verified-closed" {
        return true;
    }
    if cap["protected_226_suffix_state"] != "outside-quote"
        || cap["pending_suffix226_disk_bytes"] != 0
        || cap["pending_suffix226_memory_bytes"] != 0
        || [
            "active_delivery_226_claim",
            "active_suffix_226_registration",
            "active_assembly_226_registration",
            "active_verification_226_launch",
            "active_holding_226_launch",
        ]
        .into_iter()
        .any(|key| roster.get(key) != Some(&Value::Null))
    {
        return false;
    }
    let Some(entries) = fleet["inventory"]["entries"].as_array() else {
        return false;
    };
    let mut rows = entries.iter().filter(|entry| entry["epoch"] == 226);
    let Some(pair) = rows.next() else {
        return false;
    };
    rows.next().is_none()
        && pair["state"] == "ready-pair"
        && pair["sidecar_sha256"]
            .as_str()
            .is_some_and(|digest| digest.len() == 64 && pair["archive_metadata_sha256"] == digest)
}

fn validate_admission(plan: &RestorePlan, route: &Route) -> Result<()> {
    let mount = Path::new(route.mount);
    ensure!(
        plan.admission.path == Path::new(route.state).join("admission.json"),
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
    let namespace_fixture = anchored(
        "/var/lib/jetstreamer/horizon296-prefix-private-namespace-fixture-v4/fixture.json",
        "0819d72cff284f8ad6aac284181f1a4ee7fc176a53b2e02b8b44a7032b1fe984",
    );
    let namespace_qualification = saved(&namespace_fixture)?;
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
    let state = Path::new(route.state);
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
            && admission["unit"] == route.unit
            && admission["prerequisite"] == json!(plan.prerequisite)
            && admission["custody"] == json!(plan.custody)
            && admission["mount"] == json!(mount)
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
            && admission["namespace_fixture"] == json!(namespace_fixture)
            && namespace_qualification["holder_drained_after_consumer"] == true
            && namespace_qualification["namespace_mounts_absent"] == true
            && namespace_qualification["read_only_consumer"]["write_refused"] == true
            && namespace_qualification["read_only_consumer"]["consumer_uid"] == 1000
            && roster["admission_issued"] == false
            && roster["publication_authorized"] == false
            && cap["fits"] == true
            && suffix_226_closed(&roster, &fleet)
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
    accounts229::admitted_scope(route.unit, RAM_BYTES)?;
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
    let prior_verification = match &plan.prerequisite {
        PrefixPrerequisite::Verified { drain } => Some(verified_prefix(&plan, drain)?),
        PrefixPrerequisite::TimedOut { closure } => {
            timed_out_prefix(&plan, closure)?;
            None
        }
    };
    let (key, custody) = key_and_custody(&Plan {
        schema: "foundation-epoch296-prefix-poh-plan-v1".into(),
        mapping: plan.mapping.clone(),
        custody: plan.custody.clone(),
        admission: None,
    })?;
    let route = route(&spec.path)?;
    let mount = Path::new(route.mount);
    let state = Path::new(route.state);
    private(state)?;
    validate_admission(&plan, &route)?;
    let mount_before = mount.symlink_metadata()?;
    let mount_witness = state.join("mount.json");
    let pid = std::process::id();
    let host_mount = PathBuf::from(format!("/proc/{pid}/root")).join(mount.strip_prefix("/")?);
    let host_stamp = host_mount.metadata()?;
    ensure!(
        (mount_before.dev(), mount_before.ino()) == (host_stamp.dev(), host_stamp.ino()),
        "prefix restore mount identity is not visible through PID 1 scope"
    );
    persist_with_limit(
        &mount_witness,
        &json!({
            "schema":"foundation-epoch296-prefix-restore-mount-v1",
            "admission":plan.admission,"plan":spec,"producer_pid":pid,
            "invocation_id":env::var("INVOCATION_ID")?,"mount":mount,"host_view":host_mount,
            "device":mount_before.dev(),"inode":mount_before.ino(),"mount_bytes":MOUNT_BYTES,
            "publication_authorized":false,
        }),
        1 << 20,
    )?;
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
            range_size_limit: Some(16 << 20),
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
    let restored_proof = if prior_verification.is_none() {
        Some(verify_restored_prefix(pending.reopen()?)?)
    } else {
        None
    };
    openpgp::authenticated_head(&client, &custody, &remote_key, WIRE_BYTES, wire, etag).await?;
    drop(home);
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
            "prerequisite":plan.prerequisite,"prior_prefix_verification":prior_verification,
            "restored_prefix_verification":restored_proof,"full_poh_verified":true,
            "invocation_id":env::var("INVOCATION_ID")?,
            "archive":{"path":destination,"host_view":host_mount.join("epoch-296-retained-prefix.jet"),
                       "length":scope::BYTES,"sha256":CLEAR_SHA,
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
    std::io::stdout().flush()?;
    // PID 1 owns the private mount for the lifetime of this invocation.
    // The assembly controller stops this holder after its read-only consumer drains.
    std::future::pending::<Result<()>>().await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn outside_quote_requires_a_ready_226_pair_and_no_pending_or_live_work() {
        let digest = "a".repeat(64);
        let fleet = json!({"inventory":{"entries":[{"epoch":226,"state":"ready-pair",
            "sidecar_sha256":digest,"archive_metadata_sha256":digest}]}});
        let mut roster = json!({
            "capacity":{"protected_226_suffix_state":"outside-quote",
                        "pending_suffix226_disk_bytes":0,"pending_suffix226_memory_bytes":0},
            "active_delivery_226_claim":null,"active_suffix_226_registration":null,
            "active_assembly_226_registration":null,"active_verification_226_launch":null,
            "active_holding_226_launch":null,
        });
        assert!(suffix_226_closed(&roster, &fleet));
        assert!(!suffix_226_closed(
            &roster,
            &json!({"inventory":{"entries":[]}})
        ));
        roster["active_suffix_226_registration"] = json!({"unit":"active"});
        assert!(!suffix_226_closed(&roster, &fleet));
        roster["active_suffix_226_registration"] = Value::Null;
        roster["capacity"]["pending_suffix226_disk_bytes"] = json!(1);
        assert!(!suffix_226_closed(&roster, &fleet));
    }
}
