use super::super::{retirement, runner};
use super::*;

#[path = "holding_foundation_archive266_restored_predecessor.rs"]
mod restored_predecessor;

const CHECK: &str = if WINDOW_115063169 {
    "holding-foundation-266-115063169-check-retire"
} else if WINDOW_115057217 {
    "holding-foundation-266-115057217-check-retire"
} else if WINDOW_115052244 {
    "holding-foundation-266-115052244-check-retire"
} else if WINDOW_115034707 {
    "holding-foundation-266-115034707-check-retire"
} else if WINDOW_115046201 {
    "holding-foundation-266-115046201-check-retire"
} else {
    "holding-foundation-266-115040225-check-retire"
};
const APPLY: &str = if WINDOW_115063169 {
    "holding-foundation-266-115063169-retire"
} else if WINDOW_115057217 {
    "holding-foundation-266-115057217-retire"
} else if WINDOW_115052244 {
    "holding-foundation-266-115052244-retire"
} else if WINDOW_115034707 {
    "holding-foundation-266-115034707-retire"
} else if WINDOW_115046201 {
    "holding-foundation-266-115046201-retire"
} else {
    "holding-foundation-266-115040225-retire"
};
const PARK_IID: &str = if WINDOW_115063169 {
    match option_env!("JETSTREAMER_EPOCH266_115063169_PARK_INVOCATION") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115057217 {
    match option_env!("JETSTREAMER_EPOCH266_115057217_PARK_INVOCATION") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115052244 {
    match option_env!("JETSTREAMER_EPOCH266_115052244_PARK_INVOCATION") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115034707 {
    match option_env!("JETSTREAMER_EPOCH266_115034707_PARK_INVOCATION") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115046201 {
    match option_env!("JETSTREAMER_EPOCH266_115046201_PARK_INVOCATION") {
        Some(value) => value,
        None => "",
    }
} else {
    "df12bd7241a946148ab9fa03d92f245c"
};
const LAUNCH_SHA: &str = if WINDOW_115063169 {
    match option_env!("JETSTREAMER_EPOCH266_115063169_PARK_LAUNCH_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115057217 {
    match option_env!("JETSTREAMER_EPOCH266_115057217_PARK_LAUNCH_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115052244 {
    match option_env!("JETSTREAMER_EPOCH266_115052244_PARK_LAUNCH_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115034707 {
    match option_env!("JETSTREAMER_EPOCH266_115034707_PARK_LAUNCH_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115046201 {
    match option_env!("JETSTREAMER_EPOCH266_115046201_PARK_LAUNCH_SHA256") {
        Some(value) => value,
        None => "",
    }
} else {
    "56049399ee6502338856a395ecdd229ee40d63c3b50d8a61d596383fa3fdb30c"
};
const KEY_PROOF_SHA: &str = if WINDOW_115063169 {
    match option_env!("JETSTREAMER_EPOCH266_115063169_PARK_KEY_PROOF_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115057217 {
    match option_env!("JETSTREAMER_EPOCH266_115057217_PARK_KEY_PROOF_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115052244 {
    match option_env!("JETSTREAMER_EPOCH266_115052244_PARK_KEY_PROOF_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115034707 {
    match option_env!("JETSTREAMER_EPOCH266_115034707_PARK_KEY_PROOF_SHA256") {
        Some(value) => value,
        None => "",
    }
} else if WINDOW_115046201 {
    match option_env!("JETSTREAMER_EPOCH266_115046201_PARK_KEY_PROOF_SHA256") {
        Some(value) => value,
        None => "",
    }
} else {
    "2eff2231dce9acb0aa518ddd5db1f0e1c610c2ffc20725f27ef63d2bb6c1a3f4"
};

const RESTORE: &str = "holding-foundation-266-115063169-restore";
const RESTORE_UNIT: &str = "foundation-266-115063169-archive-restore-v1.service";
const BOOKED_RESTORE: &str = "holding-foundation-266-115063169-restore-booked";
const RANGED_RESTORE: &str = "holding-foundation-266-115063169-restore-ranged";
const DEADLINE_RESTORE: &str = "holding-foundation-266-115063169-restore-deadline";
const SUBRANGE_RESTORE: &str = "holding-foundation-266-115063169-restore-subrange";
const RESTORE_RAM: u64 = 4 << 30;
const RESTORE_EVIDENCE: u64 = 64 << 20;

#[derive(Clone, Copy)]
struct RestoreBooking {
    unit: &'static str,
    state: &'static str,
    destination: &'static str,
    memory: u64,
    concurrency: usize,
    retry: RemoteRangeRetry,
}

fn restore_booking(action: &str) -> Option<RestoreBooking> {
    match action {
        BOOKED_RESTORE => Some(RestoreBooking {
            unit: "foundation-266-115063169-archive-restore-booked-v1.service",
            state: "/var/lib/jetstreamer/horizon266-115063169-archive-restore-booked-v1",
            destination: "restores/archive266-115063169-booked-v1",
            memory: RESTORE_RAM,
            concurrency: 2,
            retry: RemoteRangeRetry::default(),
        }),
        RANGED_RESTORE => Some(RestoreBooking {
            unit: "foundation-266-115063169-archive-restore-ranged-v2.service",
            state: "/var/lib/jetstreamer/horizon266-115063169-archive-restore-ranged-v2",
            destination: "restores/archive266-115063169-ranged-v2",
            memory: 6 << 30,
            concurrency: 8,
            retry: RemoteRangeRetry {
                idle_timeout: Some(std::time::Duration::from_secs(75)),
                max_retries: 10,
                ..RemoteRangeRetry::default()
            },
        }),
        DEADLINE_RESTORE => Some(RestoreBooking {
            unit: "foundation-266-115063169-archive-restore-deadline-v3.service",
            state: "/var/lib/jetstreamer/horizon266-115063169-archive-restore-deadline-v3",
            destination: "restores/archive266-115063169-deadline-v3",
            memory: 6 << 30,
            concurrency: 8,
            retry: RemoteRangeRetry {
                idle_timeout: Some(std::time::Duration::from_secs(30)),
                total_timeout: Some(std::time::Duration::from_secs(100)),
                range_size_limit: Some(16 << 20),
                timeout_subrange_size: None,
                max_retries: 4,
            },
        }),
        SUBRANGE_RESTORE => Some(RestoreBooking {
            unit: "foundation-266-115063169-archive-restore-subrange-v4.service",
            state: "/var/lib/jetstreamer/horizon266-115063169-archive-restore-subrange-v4",
            destination: "restores/archive266-115063169-subrange-v4",
            memory: 6 << 30,
            concurrency: 8,
            retry: RemoteRangeRetry {
                idle_timeout: Some(std::time::Duration::from_secs(30)),
                total_timeout: Some(std::time::Duration::from_secs(100)),
                range_size_limit: Some(16 << 20),
                timeout_subrange_size: Some(1 << 20),
                max_retries: 4,
            },
        }),
        _ => None,
    }
}
const APPLY_UNIT: &str = if WINDOW_115063169 {
    "foundation-266-115063169-retirement-apply-v1.service"
} else {
    "foundation-266-115057217-retirement-apply-v5.service"
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    local_private_retirement_authorized: bool,
    restore_roster: Option<Bound>,
    restored_projection: Option<Bound>,
    restored_check_completion: Option<Bound>,
}

pub(super) fn command(action: &str) -> bool {
    (matches!(action, CHECK | APPLY)
        || (WINDOW_115063169 && matches!(action, restored_predecessor::CHECK_ACTION | restored_predecessor::APPLY_ACTION))
        || (WINDOW_115063169
            && matches!(action, RESTORE | BOOKED_RESTORE | RANGED_RESTORE | DEADLINE_RESTORE | SUBRANGE_RESTORE)))
        && is_lower_hex(PARK_IID, 32)
        && digest(LAUNCH_SHA)
        && digest(KEY_PROOF_SHA)
}

async fn booked_launch(spec: &Bound, roster: &Bound, booking: RestoreBooking) -> Result<Bound> {
    accounts229::admitted_scope(booking.unit, booking.memory)?;
    let root = Path::new(booking.state);
    private(root)?;
    let token = root.join("start.json");
    let deadline = tokio::time::Instant::now() + std::time::Duration::from_secs(25);
    while retirement::absent(&token)? {
        ensure!(tokio::time::Instant::now() < deadline, "epoch 266 booked restore start not released");
        tokio::time::sleep(std::time::Duration::from_millis(100)).await;
    }
    let token_sha = hex_lower(&Sha256::digest(read_stable_bounded(&token, 16 << 10, "restore start")?));
    let release = saved(&Bound { path: token, sha256: token_sha })?;
    let launch: Bound = serde_json::from_value(release["launch"].clone())?;
    ensure!(launch.path == root.join("launch.json"), "foreign epoch 266 restore launch");
    let owner = saved(&launch)?;
    let admission: Bound = serde_json::from_value(owner["admission"].clone())?;
    let terms = saved(&admission)?;
    let invocation = env::var("INVOCATION_ID")?;
    ensure!(
        admission.path == root.join("admission.json")
            && release["schema"] == "foundation-epoch266-booked-restore-start-v1"
            && release["invocation_id"] == invocation
            && release["publication_authorized"] == false
            && owner["schema"] == "foundation-epoch266-booked-restore-launch-v1"
            && owner["unit"] == booking.unit
            && owner["owner"]["InvocationID"] == invocation
            && owner["owner"]["MainPID"] == std::process::id().to_string()
            && owner["plan"] == json!(spec)
            && terms["schema"] == "foundation-epoch266-booked-restore-admission-v1"
            && terms["unit"] == booking.unit && terms["plan"] == json!(spec)
            && terms["roster"] == json!(roster)
            && terms["memory_bytes"] == booking.memory
            && terms["disk_bytes"] == CLEAR_BYTES + RESTORE_EVIDENCE
            && terms["publication_authorized"] == false,
        "epoch 266 restore is outside the accounted launch"
    );
    Ok(launch)
}

fn park_record(name: &str, digest: &str) -> Bound {
    Bound {
        path: Path::new(ROOT).join(name),
        sha256: digest.into(),
    }
}

fn verify_key(launch_ref: &Bound, launch: &Value, key_ref: &Bound) -> Result<()> {
    let proof = saved(key_ref)?;
    let path = openpgp::key_file(Path::new(ROOT), KEY_NAME, false)?;
    let stamp = Stamp::of(&path.symlink_metadata()?);
    let bytes = read_stable_bounded(&path, 65, "retained epoch 266 custody key")?;
    ensure!(
        proof["schema"] == format!("foundation-epoch266-{LAST_SLOT}-park-key-identity-v1")
            && proof["launch"] == json!(launch_ref)
            && proof["owner"] == launch["actual"]
            && proof["key"]["path"] == json!(path)
            && proof["key"]["sha256"] == hex_lower(&Sha256::digest(bytes))
            && proof["identity"]
                == json!({
                    "device":stamp.device, "inode":stamp.inode, "length":stamp.length,
                    "mode":stamp.mode, "mtime_ns":stamp.mtime_ns, "ctime_ns":stamp.ctime_ns,
                })
            && Stamp::of(&path.symlink_metadata()?) == stamp,
        "epoch 266 retained custody key changed"
    );
    Ok(())
}

fn park_terminal() -> Result<Value> {
    closure::successful_drained_service(UNIT, PARK_IID)
}

fn manifest_scope(custody: &Value, launch: &Value, expected: &Stamp) -> Result<()> {
    let manifest = &custody["manifest"];
    ensure!(
        custody["schema"] == "foundation-epoch266-encrypted-retained-archive-custody-v1"
            && custody["plan"] == launch["plan"]
            && custody["admission"] == launch["admission"]
            && custody["invocation_id"] == PARK_IID
            && custody["source_identity"] == json!(expected)
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["retirement_authorized"] == false
            && custody["publication_authorized"] == false
            && manifest["schema"] == "foundation-epoch266-encrypted-retained-archive-manifest-v1"
            && manifest["epoch"] == 266
            && manifest["first_slot"] == 114_988_961
            && manifest["last_slot"] == LAST_SLOT
            && manifest["object_key"] == object_key()
            && manifest["format"] == FORMAT
            && manifest["plaintext_length"] == CLEAR_BYTES
            && manifest["plaintext_sha256"] == CLEAR_SHA
            && manifest["source"] == json!(preparation())
            && manifest["canonical_archive"] == false,
        "epoch 266 custody lacks exact encrypted restoration evidence"
    );
    Ok(())
}

async fn authenticate(client: &Client, custody: &Value) -> Result<()> {
    let manifest = &custody["manifest"];
    let wire_sha = manifest["ciphertext_sha256"]
        .as_str()
        .filter(|sha| digest(sha))
        .context("invalid ciphertext SHA-256")?;
    let length = manifest["ciphertext_length"]
        .as_u64()
        .filter(|n| (CLEAR_BYTES..=CLEAR_BYTES + OVERHEAD).contains(n))
        .context("invalid ciphertext length")?;
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing ciphertext ETag")?;
    let (body, parts) = etag
        .split_once('-')
        .context("invalid ciphertext multipart ETag")?;
    ensure!(
        is_lower_hex(body, 32) && parts == length.div_ceil(DEFAULT_PART_SIZE).to_string(),
        "unexpected epoch 266 ciphertext multipart identity"
    );
    saved(&wire_intent_binding(wire_sha, length)?)?;
    openpgp::authenticated_head(client, custody, &object_key(), length, wire_sha, etag).await?;
    Ok(())
}

fn retained_manifest(candidate: &Value) -> Result<Bound> {
    let reference: Bound = serde_json::from_value(candidate["segment_manifest_copy"].clone())?;
    let manifest = saved(&reference)?;
    const FIRST: u64 = 114_988_961;
    ensure!(
        candidate["archive_segment_manifest"]["sha256"] == reference.sha256
            && manifest["epoch"] == 266
            && manifest["output_slot_start"] == FIRST
            && manifest["output_slot_count"] == LAST_SLOT - FIRST + 1
            && manifest["terminal"]["slot"] == LAST_SLOT
            && manifest["archive_sha256"] == CLEAR_SHA,
        "retained epoch 266 segment manifest differs"
    );
    Ok(reference)
}

async fn restore(
    client: &Client,
    custody: &Value,
    candidate: &Value,
    custody_ref: &Bound,
    roster: &Bound,
    spec: &Bound,
    booked: Option<RestoreBooking>,
) -> Result<()> {
    let manifest = retained_manifest(candidate)?;
    let booking = if let Some(booked) = booked {
        Some(booked_launch(spec, roster, booked).await?)
    } else {
        accounts229::admitted_scope(RESTORE_UNIT, RESTORE_RAM)?;
        None
    };
    let (cycle_lock, _local_lock) = retirement::retirement_locks()?;
    let root = Path::new(STATE).join(
        booked.map_or("restores/archive266-115063169", |booking| booking.destination)
    );
    private(&root)?;
    let fit = saved(roster)?;
    let capacity = &fit["capacity"];
    let floor = capacity["protected_existing_disk_bytes"]
        .as_u64()
        .context("missing protected restore floor")?;
    let sampled = fit["recorded_unix_seconds"]
        .as_u64()
        .context("missing protected restore census clock")?;
    let target = root.join(
        Path::new(SOURCE)
            .file_name()
            .context("missing epoch 266 file name")?,
    );
    let already_staged = !retirement::absent(&target)?;
    let archive_bytes = if already_staged { 0 } else { CLEAR_BYTES };
    let required = floor
        .checked_add(archive_bytes + RESTORE_EVIDENCE)
        .context("epoch 266 restore capacity overflow")?;
    ensure!(
        fit["schema"] == "foundation-active-capacity-census-v1"
            && fit["admission_issued"] == false
            && fit["publication_authorized"] == false
            && capacity["fits"] == true
            && capacity["protected_226_suffix_state"] == "verified-closed"
            && capacity["available_disk_bytes"]
                .as_u64()
                .is_some_and(|bytes| bytes >= required)
            && fit["filesystem_device"] == root.metadata()?.dev()
            && clock()?.checked_sub(sampled).is_some_and(|age| age <= 90)
            && available(&root)? >= required,
        "retained epoch 266 restore requires a fresh protected fit"
    );
    // The booked service is a counted native owner for the entire transfer.
    // Keep the local mutation lock through commit without delaying observations.
    let _cycle_lock = if booked.is_some() {
        drop(cycle_lock);
        None
    } else {
        Some(cycle_lock)
    };
    if !already_staged {
        let key = openpgp::key_file(Path::new(ROOT), KEY_NAME, false)?;
        let home = tempfile::Builder::new().prefix(".gpg-").tempdir_in(&root)?;
        let pending = tempfile::NamedTempFile::new_in(&root)?;
        let output = pending.reopen()?;
        let staging = root.clone();
        let wire = &custody["manifest"];
        openpgp::read_decrypted_with_retry(
            client,
            RemoteReadSpec {
                bucket: BUCKET,
                key: &object_key(),
                etag: wire["object_etag"]
                    .as_str()
                    .context("missing restore ETag")?,
                expected_length: wire["ciphertext_length"]
                    .as_u64()
                    .context("missing restore length")?,
                expected_sha256: wire["ciphertext_sha256"]
                    .as_str()
                    .context("missing restore wire digest")?,
                concurrency: booked.map_or(2, |booking| booking.concurrency),
            },
            booked.map_or_else(RemoteRangeRetry::default, |booking| booking.retry),
            openpgp::gpg(home.path(), &key)?,
            move |clear| {
                openpgp::copy_verified_plaintext(clear, &output, CLEAR_BYTES, CLEAR_SHA, || {
                    ensure!(
                        available(&staging)? >= floor,
                        "epoch 266 restore crossed protected floor"
                    );
                    Ok(())
                })?;
                output.sync_all()?;
                Ok(())
            },
        )
        .await?;
        let original = regular_identity(pending.path())?;
        ensure!(
            original.length == CLEAR_BYTES
                && hash_and_etag(pending.path(), original, DEFAULT_PART_SIZE)?.sha256_hex
                    == CLEAR_SHA,
            "epoch 266 staged restore changed"
        );
        authenticate(client, custody).await?;
        ensure!(
            available(&root)? >= floor,
            "epoch 266 restore crossed protected floor"
        );
        pending
            .as_file()
            .set_permissions(fs::Permissions::from_mode(0o400))?;
        pending.as_file().sync_all()?;
        pending.persist_noclobber(&target)?;
        File::open(&root)?.sync_all()?;
    } else {
        let metadata = target.symlink_metadata()?;
        let identity = regular_identity(&target)?;
        ensure!(
            metadata.uid() == 0
                && metadata.nlink() == 1
                && metadata.mode() & 0o7777 == 0o400
                && identity.length == CLEAR_BYTES
                && hash_and_etag(&target, identity, DEFAULT_PART_SIZE)?.sha256_hex == CLEAR_SHA,
            "existing retained epoch 266 restore differs"
        );
    }
    let mut completed = json!({
        "schema":"foundation-epoch266-115063169-encrypted-restore-completion-v1",
        "spec":spec,"custody":custody_ref,"roster":roster,"segment_manifest":manifest,
        "staged_output":target,"plaintext_bytes":CLEAR_BYTES,"plaintext_sha256":CLEAR_SHA,
        "remote_identity_and_plaintext_verified":true,"staging_only":true,
        "remote_mutations":false,"local_retirement_authorized":false,"publication_authorized":false
    });
    if let Some(booking) = booking {
        completed["launch"] = json!(booking);
        completed["invocation_id"] = json!(env::var("INVOCATION_ID")?);
    }
    let completion = receipt(
        &format!("archive266-{LAST_SLOT}-restore-{}.json", spec.sha256),
        &completed,
    )?;
    println!("{}", completion.display());
    Ok(())
}

fn expected_identity(candidate: &Value) -> Result<Stamp> {
    let archive = &candidate["archive"];
    let identity = &archive["identity"];
    ensure!(
        archive["path"] == SOURCE
            && archive["sha256"] == CLEAR_SHA
            && identity["bytes"] == CLEAR_BYTES,
        "invalid epoch 266 source identity"
    );
    Ok(serde_json::from_value(json!({
        "device":identity["device"], "inode":identity["inode"], "length":CLEAR_BYTES,
        "mtime_ns":identity["mtime_ns"], "ctime_ns":identity["ctime_ns"],
        "uid":1000, "gid":1000, "mode":0o644, "links":1,
    }))?)
}

fn retained_replacement(candidate: &Value) -> Result<Value> {
    let chain = candidate["verified_successor_chain"]
        .as_array()
        .context("missing epoch 266 successor overlap chain")?;
    let mut archive = candidate["archive"].clone();
    let mut drain = candidate["closed_terminal"].clone();
    let expected_last_slots: &[u64] = if WINDOW_115057217 {
        &[115_057_217]
    } else if WINDOW_115052244 {
        &[115_052_244]
    } else {
        &[115_034_707, 115_040_225, 115_046_201]
    };
    ensure!(
        chain.len() == expected_last_slots.len(),
        "incomplete epoch 266 overlap chain"
    );
    for (entry, last_slot) in chain.iter().zip(expected_last_slots.iter().copied()) {
        let completion_ref: Bound = serde_json::from_value(entry["completion"].clone())?;
        let completion = saved(&completion_ref)?;
        let result_ref: Bound = serde_json::from_value(entry["result"].clone())?;
        let result = saved(&result_ref)?;
        ensure!(
            completion["result"] == json!(result_ref)
                && completion["compared_slots"] == last_slot - 114_988_960
                && completion["publication_authorized"] == false
                && result["last_slot"] == last_slot
                && result["publication_authorized"] == false
                && result["previous_archive"] == archive
                && result["previous_drain"] == drain,
            "epoch 266 overlap chain changes archive identity or scope"
        );
        archive = result["current_archive"].clone();
        drain = result["current_drain"].clone();
        let terminal_ref: Bound = serde_json::from_value(drain.clone())?;
        let terminal = saved(&terminal_ref)?;
        let native_ref: Bound = serde_json::from_value(terminal["native_terminal"].clone())?;
        let native = saved(&native_ref)?;
        ensure!(
            terminal["guard_drained"] == true && native["archive"] == archive,
            "epoch 266 overlap successor differs from its committed archive"
        );
    }
    ensure!(
        archive == candidate["retained_replacement"]
            && drain == candidate["retained_replacement_drain"],
        "epoch 266 overlap chain does not reach the retained replacement"
    );
    Ok(archive)
}

fn verify_replacement(candidate: &Value) -> Result<()> {
    let comparison: Bound = serde_json::from_value(candidate["comparison_result"].clone())?;
    let comparison = saved(&comparison)?;
    let archive = if WINDOW_115034707 || WINDOW_115052244 || WINDOW_115057217 {
        retained_replacement(candidate)?
    } else {
        comparison["current_archive"].clone()
    };
    let path = Path::new(
        archive["path"]
            .as_str()
            .context("missing replacement archive")?,
    );
    let expected = if WINDOW_115057217 {
        concat!(
            "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115063169-extension-v1/",
            "output/epoch-266-slots-114988961-115063169.jet"
        )
    } else if WINDOW_115052244 {
        concat!(
            "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115057217-extension-v1/",
            "output/epoch-266-slots-114988961-115057217.jet"
        )
    } else if WINDOW_115034707 || WINDOW_115046201 {
        concat!(
            "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115052244-extension-v1/",
            "output/epoch-266-slots-114988961-115052244.jet"
        )
    } else {
        concat!(
            "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115046201-extension-v1/",
            "output/epoch-266-slots-114988961-115046201.jet"
        )
    };
    ensure!(
        path == Path::new(expected) && path.canonicalize()? == path,
        "unexpected retained epoch 266 replacement path"
    );
    let metadata = path.symlink_metadata()?;
    let stamp = Stamp::of(&metadata);
    ensure!(
        metadata.is_file()
            && archive["identity"]
                == json!({
                    "device":stamp.device, "inode":stamp.inode, "bytes":stamp.length,
                    "mtime_ns":stamp.mtime_ns, "ctime_ns":stamp.ctime_ns,
                }),
        "retained overlapping epoch 266 archive changed"
    );
    Ok(())
}

struct Native {
    client: Client,
    custody: Value,
    launch_ref: Bound,
    launch: Value,
    key_ref: Bound,
    candidate: Value,
    quarantine: PathBuf,
    expected: Stamp,
    stamp: Option<Stamp>,
    operation: Value,
    scoped_apply: bool,
    restored: Option<restored_predecessor::Restored>,
}

impl Native {
    fn source(&self) -> &'static Path {
        Path::new(if self.restored.is_some() { restored_predecessor::SOURCE } else { SOURCE })
    }

    fn phase_name(&self, phase: &str) -> String {
        if self.restored.is_some() {
            format!("archive266-{LAST_SLOT}-retire-restored-{phase}.json")
        } else if self.scoped_apply || WINDOW_115063169 {
            format!("archive266-{LAST_SLOT}-retire-sibling-{phase}.json")
        } else {
            format!("archive266-{LAST_SLOT}-retire-{phase}.json")
        }
    }

    fn phase_path(&self, phase: &str) -> PathBuf {
        Path::new(STATE)
            .join("receipts")
            .join(self.phase_name(phase))
    }

    fn phase(&self, phase: &str) -> Result<Value> {
        retirement::record_at(&self.phase_path(phase), &self.operation, 0)
    }

    fn save(&self, phase: &str, body: Value) -> Result<()> {
        let mut fields = body
            .as_object()
            .context("retirement receipt shape")?
            .clone();
        fields.insert("operation".into(), self.operation.clone());
        fields.insert("recorded_unix_seconds".into(), json!(clock()?));
        receipt(&self.phase_name(phase), &Value::Object(fields))?;
        Ok(())
    }

    fn inspect(&self) -> Result<()> {
        verify_predecessor(&self.candidate)?;
        if WINDOW_115063169 {
            retained_manifest(&self.candidate)?;
        } else {
            verify_replacement(&self.candidate)?;
        }
        if let Some(restored) = &self.restored {
            restored.recheck()?;
        }
        park_terminal()?;
        verify_key(&self.launch_ref, &self.launch, &self.key_ref)?;
        let source = self.source();
        ensure!(
            retirement::absent(&source.with_extension("jet.sha256"))?,
            "epoch 266 private window now has a checksum sidecar"
        );
        let run = source
            .parent()
            .and_then(Path::parent)
            .context("missing original run root")?;
        if self.scoped_apply {
            let apply = if self.restored.is_some() { restored_predecessor::APPLY_UNIT } else { APPLY_UNIT };
            retirement::require_no_scheduled_readers_for_archive266_apply(run, source, apply)?;
        } else {
            retirement::require_no_scheduled_readers(run, source)?;
        }
        for path in [source, &self.quarantine] {
            if !retirement::absent(path)? {
                no_references(path)?;
            }
        }
        Ok(())
    }

    fn verify_chain(&self) -> Result<()> {
        self.phase("intent")?;
        retirement::validate_chain(
            &self.expected,
            &self.phase("quarantine-verified")?,
            &self.phase("unlink-intent")?,
        )?;
        ensure!(
            retirement::absent(self.source())?,
            "original path reappeared"
        );
        Ok(())
    }

    fn stamp(&self) -> Result<&Stamp> {
        self.stamp
            .as_ref()
            .context("missing freshly verified epoch 266 inode")
    }

    fn directory(path: &Path) -> Result<File> {
        let parent = path.parent().context("missing archive parent")?;
        ensure!(parent.canonicalize()? == parent, "archive directory alias");
        Ok(OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW | libc::O_CLOEXEC)
            .open(parent)?)
    }
}

impl runner::RetireOperations for Native {
    fn state(&self) -> Result<runner::RetireState> {
        let exists = |phase| Ok::<_, anyhow::Error>(!retirement::absent(&self.phase_path(phase))?);
        Ok(runner::RetireState {
            source: !retirement::absent(self.source())?,
            quarantine: !retirement::absent(&self.quarantine)?,
            intent: exists("intent")?,
            verified: exists("quarantine-verified")?,
            unlink: exists("unlink-intent")?,
            complete: exists("completion")?,
        })
    }

    async fn step(&mut self, step: runner::RetireStep) -> Result<()> {
        use runner::RetireStep::*;
        let source = self.source();
        match step {
            Inspect => self.inspect()?,
            HashOriginal | HashQuarantine => {
                let original = step == HashOriginal;
                let path = if original { source } else { &self.quarantine };
                self.stamp = Some(retirement::body_at(
                    path,
                    &self.expected,
                    CLEAR_SHA,
                    original,
                )?);
            }
            CheckOnly => println!(
                "{}",
                json!({
                    "epoch":266, "status":"retirement-check-passed", "operation":self.operation,
                    "source_sha256_verified_this_check":self.stamp.is_some(),
                    "mutation_performed":false, "disk_credit_bytes":0
                })
            ),
            Intent => self.save("intent", json!({"source_stamp":self.stamp()?}))?,
            ReconcileIntent => ensure!(
                self.phase("intent")?["source_stamp"] == json!(self.expected),
                "epoch 266 intent inode differs"
            ),
            BeforeRename | BeforeUnlink => {
                authenticate(&self.client, &self.custody).await?;
                self.inspect()?;
            }
            Rename => {
                let from = Self::directory(source)?;
                let to = Self::directory(&self.quarantine)?;
                let original = if let Some(restored) = &self.restored {
                    restored.stamp()?
                } else {
                    super::source(&self.candidate["archive"])?
                };
                ensure!(
                    from.metadata()?.dev() == to.metadata()?.dev() && original == self.expected,
                    "epoch 266 rename crosses a filesystem or source identity changed"
                );
                retirement::rename_child(
                    &from,
                    source.file_name().unwrap(),
                    &to,
                    self.quarantine.file_name().unwrap(),
                )?;
                ensure!(
                    retirement::absent(source)?,
                    "original path remains after quarantine"
                );
            }
            QuarantineProof => {
                let stamp = self.stamp()?;
                if retirement::absent(&self.phase_path("quarantine-verified"))? {
                    self.save(
                        "quarantine-verified",
                        json!({
                            "source_body_identity":self.expected, "quarantine_stamp":stamp,
                            "complete_local_sha256_verified":true
                        }),
                    )?;
                } else {
                    ensure!(
                        self.phase("quarantine-verified")?["quarantine_stamp"] == json!(stamp),
                        "epoch 266 quarantine inode changed"
                    );
                }
            }
            UnlinkIntent => {
                if retirement::absent(&self.phase_path("unlink-intent"))? {
                    self.save(
                        "unlink-intent",
                        json!({"quarantine_verification":self.stamp()?}),
                    )?;
                }
                self.verify_chain()?;
            }
            Unlink => {
                self.verify_chain()?;
                let dir = Self::directory(&self.quarantine)?;
                ensure!(
                    Stamp::of(&self.quarantine.symlink_metadata()?) == *self.stamp()?,
                    "epoch 266 quarantine changed before unlink"
                );
                retirement::unlink_child(&dir, self.quarantine.file_name().unwrap())?;
            }
            VerifyChain => self.verify_chain()?,
            VerifyComplete | Complete => {
                self.verify_chain()?;
                ensure!(
                    retirement::absent(&self.quarantine)?,
                    "epoch 266 quarantine remains"
                );
                if step == Complete {
                    self.save("completion", json!({
                        "source_and_quarantine_absent":true, "requires_fresh_capacity_observation":true,
                        "publication_authorized":false, "remote_mutations":false
                    }))?;
                }
                ensure!(
                    self.phase("completion")?["source_and_quarantine_absent"] == true,
                    "epoch 266 completion differs"
                );
                println!("{}", self.phase_path("completion").display());
            }
        }
        Ok(())
    }
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    let plan: Plan = serde_json::from_value(value)?;
    let check = matches!(action,CHECK | restored_predecessor::CHECK_ACTION);
    let restored_action = matches!(action,restored_predecessor::CHECK_ACTION | restored_predecessor::APPLY_ACTION);
    let booked = restore_booking(action);
    let restoring = action == RESTORE || booked.is_some();
    let expected_schema = if restoring {
        "foundation-epoch266-115063169-encrypted-restore-plan-v1"
    } else if restored_action {
        "foundation-epoch266-restored-predecessor-retirement-plan-v1"
    } else {
        "foundation-epoch266-encrypted-retained-archive-retirement-plan-v1"
    };
    ensure!(
        command(action)
            && plan.schema == expected_schema
            && plan.restore_roster.is_some() == restoring
            && plan.restored_projection.is_some() == restored_action
            && plan.restored_check_completion.is_some() == (restored_action && !check)
            && (if restored_action { plan.local_private_retirement_authorized != check }
                else { check || plan.local_private_retirement_authorized != restoring }),
        "epoch 266 retirement requires the exact local plan"
    );
    let launch_ref = park_record("launch.json", LAUNCH_SHA);
    let key_ref = park_record("live-key-identity.json", KEY_PROOF_SHA);
    let launch = saved(&launch_ref)?;
    let park_plan: Bound = serde_json::from_value(launch["plan"].clone())?;
    let parked: super::Plan = serde_json::from_value(saved(&park_plan)?)?;
    ensure!(
        launch["schema"] == LAUNCH_SCHEMA
            && launch["actual"]["Id"] == UNIT
            && launch["actual"]["InvocationID"] == PARK_IID
            && launch["local_retirement_authorized"] == false
            && parked.schema == PLAN_SCHEMA
            && json!(parked.mapping) == json!(plan.mapping)
            && json!(parked.admission) == launch["admission"]
            && plan.custody.path
                == Path::new(STATE).join("receipts").join(format!(
                    "archive266-{LAST_SLOT}-custody-{}.json",
                    park_plan.sha256
                )),
        "foreign epoch 266 custody receipt or plan"
    );
    let candidate = saved(&preparation())?;
    let expected = expected_identity(&candidate)?;
    let custody = saved(&plan.custody)?;
    manifest_scope(&custody, &launch, &expected)?;
    ensure!(
        custody["qualification"] == json!(parked.qualification),
        "foreign park qualification"
    );
    let terminal = park_terminal()?;
    verify_key(&launch_ref, &launch, &key_ref)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 266 holding bucket");
    let client = s3_client(&config);
    authenticate(&client, &custody).await?;
    if let Some(roster) = &plan.restore_roster {
        return restore(&client, &custody, &candidate, &plan.custody, roster, spec, booked).await;
    }
    let restored = plan.restored_projection.map(restored_predecessor::Restored::new).transpose()?;
    let mut quarantine = Path::new(STATE)
        .join("quarantine")
        .join(format!("archive266-{LAST_SLOT}-{CLEAR_SHA}.blob"));
    let mut operation = json!({
        "schema":"foundation-epoch266-retained-archive-retirement-operation-v1", "epoch":266,
        "source":SOURCE, "source_identity":expected, "source_proof":preparation(),
        "sha256":CLEAR_SHA, "source_allocated_bytes":candidate["allocated_bytes"],
        "quarantine":quarantine, "custody":plan.custody, "park_launch":launch_ref,
        "park_key":key_ref, "park_pid1_exit":terminal["__CURSOR"], "canonical_archive":false
    });
    let _locks = retirement::retirement_locks()?;
    let scoped_apply = (WINDOW_115057217 || WINDOW_115063169) && !check;
    if WINDOW_115057217 && scoped_apply {
        let receipts = Path::new(STATE).join("receipts");
        let previous_intent = receipts.join(format!("archive266-{LAST_SLOT}-retire-intent.json"));
        let prior = retirement::record_at(&previous_intent, &operation, 0)?;
        ensure!(
            prior["source_stamp"] == json!(expected) && retirement::absent(&quarantine)?,
            "prior epoch 266 retirement changed the source or quarantine"
        );
        for phase in ["quarantine-verified", "unlink-intent", "completion"] {
            let previous_phase =
                receipts.join(format!("archive266-{LAST_SLOT}-retire-{phase}.json"));
            ensure!(
                retirement::absent(&previous_phase)?,
                "prior epoch 266 retirement advanced past its intent"
            );
        }
        // Separate systemd writable directory binds have distinct mount IDs, even on one device.
        quarantine = Path::new(SOURCE).with_file_name(format!(
            ".archive266-{LAST_SLOT}-{CLEAR_SHA}.retirement-quarantine"
        ));
        operation["quarantine"] = json!(quarantine);
        operation["previous_intent"] = json!({
            "path": previous_intent,
            "sha256": "d1b628f64aa0731e426ae9e2e14948c21089df7b657f80e602237c4d83679cd6"
        });
        saved(&serde_json::from_value(
            operation["previous_intent"].clone(),
        )?)?;
    }
    if WINDOW_115063169 {
        operation["segment_manifest"] = json!(retained_manifest(&candidate)?);
        operation["qualified_restore_command"] = json!(RESTORE);
        // Keep the atomic quarantine rename on the source directory mount.
        quarantine = Path::new(SOURCE).with_file_name(format!(
            ".archive266-{LAST_SLOT}-{CLEAR_SHA}.retirement-quarantine"
        ));
        operation["quarantine"] = json!(quarantine);
    }
    let expected = if let Some(copy) = &restored {
        let restored_source = Path::new(restored_predecessor::SOURCE);
        quarantine = restored_source.with_file_name(format!(".{}.keeper-retirement-quarantine", restored_source.file_name().unwrap().to_string_lossy()));
        let stamp = restored_predecessor::expected();
        operation["source"] = json!(restored_source);
        operation["source_identity"] = json!(stamp);
        operation["restored_inode_checked_against_keeper_scope"] = json!(true);
        operation["source_allocated_bytes"] = json!(copy.allocation());
        operation["quarantine"] = json!(quarantine);
        operation["keeper_projection"] = json!(copy.projection);
        if let Some(gate) = &plan.restored_check_completion {
            copy.complete_check(gate,&operation)?;
        }
        stamp
    } else {
        expected
    };
    runner::retire(
        &mut Native {
            client,
            custody,
            launch_ref,
            launch,
            key_ref,
            candidate,
            quarantine,
            expected,
            stamp: None,
            operation,
            scoped_apply,
            restored,
        },
        check,
    )
    .await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires Foundation's sealed overlapping epoch 266 archives"]
    fn verifies_the_sealed_replacement_archive() -> Result<()> {
        let candidate = saved(&preparation())?;
        verify_replacement(&candidate)?;
        if WINDOW_115034707 {
            let mut reordered = candidate.clone();
            reordered["verified_successor_chain"]
                .as_array_mut()
                .unwrap()
                .swap(1, 2);
            assert!(verify_replacement(&reordered).is_err());

            let mut wrong_replacement = candidate.clone();
            wrong_replacement["retained_replacement"] = candidate["archive"].clone();
            assert!(verify_replacement(&wrong_replacement).is_err());
        }
        Ok(())
    }

    #[test]
    #[ignore = "requires Foundation's sealed segment manifest"]
    fn verifies_the_retained_manifest_for_the_encrypted_restore() -> Result<()> {
        assert!(WINDOW_115063169);
        let mut candidate = saved(&preparation())?;
        retained_manifest(&candidate)?;
        candidate["archive_segment_manifest"]["sha256"] = json!("0".repeat(64));
        assert!(retained_manifest(&candidate).is_err());
        Ok(())
    }

    #[test]
    fn subrange_restore_uses_a_distinct_booking_and_preserves_range_deadlines() {
        let prior = restore_booking(DEADLINE_RESTORE).unwrap();
        let successor = restore_booking(SUBRANGE_RESTORE).unwrap();
        assert_ne!(prior.unit, successor.unit);
        assert_ne!(prior.state, successor.state);
        assert_ne!(prior.destination, successor.destination);
        assert_eq!(prior.memory, successor.memory);
        assert_eq!(prior.concurrency, successor.concurrency);
        assert_eq!(prior.retry.total_timeout, successor.retry.total_timeout);
        assert_eq!(prior.retry.range_size_limit, successor.retry.range_size_limit);
        assert_eq!(prior.retry.timeout_subrange_size, None);
        assert_eq!(successor.retry.timeout_subrange_size, Some(1 << 20));
    }

    #[test]
    fn retirement_rejects_unrestored_ciphertext_and_changed_archive_scope() -> Result<()> {
        let expected = Stamp {
            device: 1,
            inode: 2,
            length: CLEAR_BYTES,
            uid: 1000,
            gid: 1000,
            mode: 0o644,
            links: 1,
            mtime_ns: 3,
            ctime_ns: 4,
        };
        let launch =
            json!({"plan":{"sha256":"a".repeat(64)}, "admission":{"sha256":"b".repeat(64)}});
        let custody = json!({
            "schema":"foundation-epoch266-encrypted-retained-archive-custody-v1",
            "plan":launch["plan"], "admission":launch["admission"], "invocation_id":PARK_IID,
            "source_identity":expected, "remote_authenticated_decryption_verified":true,
            "restored_plaintext_reread_verified":true, "local_source_revalidated":true,
            "retirement_authorized":false, "publication_authorized":false,
            "manifest":{
                "schema":"foundation-epoch266-encrypted-retained-archive-manifest-v1",
                "epoch":266, "first_slot":114_988_961, "last_slot":LAST_SLOT,
                "object_key":object_key(), "format":FORMAT, "plaintext_length":CLEAR_BYTES,
                "plaintext_sha256":CLEAR_SHA, "source":preparation(), "canonical_archive":false
            }
        });
        manifest_scope(&custody, &launch, &expected)?;
        for (field, wrong) in [
            ("/restored_plaintext_reread_verified", json!(false)),
            ("/invocation_id", json!("a".repeat(32))),
            ("/manifest/canonical_archive", json!(true)),
            ("/manifest/last_slot", json!(LAST_SLOT - 1)),
            ("/source_identity/inode", json!(5)),
        ] {
            let mut invalid = custody.clone();
            *invalid.pointer_mut(field).unwrap() = wrong;
            assert!(
                manifest_scope(&invalid, &launch, &expected).is_err(),
                "{field}"
            );
        }
        Ok(())
    }
}
