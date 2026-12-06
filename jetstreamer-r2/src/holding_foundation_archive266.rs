//! Encrypted holding for a build-bound closed epoch 266 private archive.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding266::{
    ADMISSION_SCHEMA, CPUS, DISK, LAST_SLOT, LAUNCH_SCHEMA, MEMORY as RAM, PARK, PLAN_SCHEMA,
    PREPARATION, ROOT, SCHEMA, SOURCE_BYTES as CLEAR_BYTES, SOURCE_PATH as SOURCE,
    SOURCE_SHA as CLEAR_SHA, TMPFS_BYTES as SCRATCH, UNIT, WINDOW_115034707,
    WINDOW_115034707_FIXTURE, WINDOW_115046201, WINDOW_115046201_FIXTURE, WINDOW_115052244,
    WINDOW_115052244_FIXTURE, WINDOW_115057217, WINDOW_115057217_FIXTURE, WINDOW_115063169,
    WINDOW_115063169_FIXTURE,
};
use std::os::unix::fs::DirBuilderExt;

#[path = "holding_foundation_archive266_retire.rs"]
mod retire;

const CHECK: &str = if WINDOW_115063169 {
    "holding-foundation-266-115063169-check"
} else if WINDOW_115057217 {
    "holding-foundation-266-115057217-check"
} else if WINDOW_115052244 {
    "holding-foundation-266-115052244-check"
} else if WINDOW_115034707 {
    "holding-foundation-266-115034707-check"
} else if WINDOW_115046201 {
    "holding-foundation-266-115046201-check"
} else {
    "holding-foundation-266-115040225-check"
};
const TMPFS: &str = if WINDOW_115063169 {
    "/tmp/foundation-266-115063169-custody"
} else if WINDOW_115057217 {
    "/tmp/foundation-266-115057217-custody"
} else if WINDOW_115052244 {
    "/tmp/foundation-266-115052244-custody"
} else if WINDOW_115034707 {
    "/tmp/foundation-266-115034707-custody"
} else if WINDOW_115046201 {
    "/tmp/foundation-266-115046201-custody"
} else {
    "/tmp/foundation-266-115040225-custody"
};
const OVERHEAD: u64 = 32 << 20;
const KEY_NAME: &str = "archive-custody.key";
const FORMAT: &str = if WINDOW_115063169 {
    "openpgp-aes256-epoch266-window-115063169"
} else if WINDOW_115057217 {
    "openpgp-aes256-epoch266-window-115057217"
} else if WINDOW_115052244 {
    "openpgp-aes256-epoch266-window-115052244"
} else if WINDOW_115034707 {
    "openpgp-aes256-epoch266-window-115034707"
} else if WINDOW_115046201 {
    "openpgp-aes256-epoch266-window-115046201"
} else {
    "openpgp-aes256-epoch266-window-115040225"
};
const PRODUCER: &str = if WINDOW_115063169 {
    "horizon-qualify-checkpoint-continuation-266-window-115063169-extension-v1.service"
} else if WINDOW_115057217 {
    "horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service"
} else if WINDOW_115052244 {
    "horizon-qualify-checkpoint-continuation-266-window-115052244-extension-v1.service"
} else if WINDOW_115034707 {
    "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service"
} else if WINDOW_115046201 {
    "horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service"
} else {
    "horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service"
};
const PRODUCER_ID: &str = if WINDOW_115063169 {
    "3887c96017b3459d933fe442be4fb799"
} else if WINDOW_115057217 {
    "052f051b7cec4deaa7faa595cf1c0cae"
} else if WINDOW_115052244 {
    "9b996881bf5045e881860cecf909c5b9"
} else if WINDOW_115034707 {
    "11175d0381fb42f5899bede3c1a3f77d"
} else if WINDOW_115046201 {
    "78f17cb0f3824b11b5320e8dd23504fa"
} else {
    "1bea57bb91ee4756a0d32eb34f4d48c8"
};
const FIXTURE: &str = if WINDOW_115063169 {
    "/var/lib/jetstreamer/horizon266-115063169-openpgp-fixture-v1/qualification.json"
} else if WINDOW_115057217 {
    "/var/lib/jetstreamer/horizon266-115057217-openpgp-fixture-v1/qualification.json"
} else if WINDOW_115052244 {
    "/var/lib/jetstreamer/horizon266-115052244-openpgp-fixture-v1/qualification.json"
} else if WINDOW_115034707 {
    "/var/lib/jetstreamer/horizon266-115034707-openpgp-fixture-v1/qualification.json"
} else if WINDOW_115046201 {
    "/var/lib/jetstreamer/horizon266-115046201-openpgp-fixture-v1/qualification.json"
} else {
    "/var/lib/jetstreamer/horizon266-115040225-openpgp-fixture-v2/qualification.json"
};
const FIXTURE_SHA: &str = if let Some(sha) = WINDOW_115063169_FIXTURE {
    sha
} else {
    match (
        WINDOW_115057217_FIXTURE,
        WINDOW_115052244_FIXTURE,
        WINDOW_115034707_FIXTURE,
        WINDOW_115046201_FIXTURE,
    ) {
        (Some(sha), _, _, _)
        | (_, Some(sha), _, _)
        | (_, _, Some(sha), _)
        | (_, _, _, Some(sha)) => sha,
        (None, None, None, None) => {
            "2ba4e36a9f34705b813c44716d25aab24297b949fef613dd73b64099672ff436"
        }
    }
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    qualification: Bound,
    admission: Option<Bound>,
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | PARK) || (!WINDOW_115063169 && retire::command(action))
}

fn preparation() -> Bound {
    Bound {
        path: PREPARATION.0.into(),
        sha256: PREPARATION.1.into(),
    }
}

fn object_key() -> String {
    format!("{SUBPREFIX}encrypted-archive266/{CLEAR_SHA}.blob")
}

fn wire_intent(sha: &str, length: u64) -> (String, Value) {
    (
        format!("archive266-{LAST_SLOT}-intent-{sha}.json"),
        json!({"schema":"foundation-epoch266-encrypted-retained-archive-intent-v1",
            "source":preparation(),"object_key":object_key(),
            "ciphertext_sha256":sha,"ciphertext_length":length}),
    )
}

fn wire_intent_binding(sha: &str, length: u64) -> Result<Bound> {
    let (name, value) = wire_intent(sha, length);
    let mut bytes = serde_json::to_vec_pretty(&value)?;
    bytes.push(b'\n');
    Ok(Bound {
        path: Path::new(STATE).join("receipts").join(name),
        sha256: hex_lower(&Sha256::digest(bytes)),
    })
}

fn source(archive: &Value) -> Result<Stamp> {
    let path = Path::new(SOURCE);
    let metadata = path.symlink_metadata()?;
    let stamp = Stamp::of(&metadata);
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && (stamp.uid, stamp.gid, stamp.mode, stamp.links) == (1000, 1000, 0o644, 1)
            && archive["path"] == SOURCE
            && archive["sha256"] == CLEAR_SHA
            && stamp.length == CLEAR_BYTES
            && archive["identity"]
                == json!({
                    "device":stamp.device,"inode":stamp.inode,"bytes":stamp.length,
                    "mtime_ns":stamp.mtime_ns,"ctime_ns":stamp.ctime_ns,
                }),
        "epoch 266 archive inode differs from the verified private window"
    );
    Ok(stamp)
}

fn verify_predecessor(candidate: &Value) -> Result<()> {
    let terminal_ref: Bound = serde_json::from_value(candidate["closed_terminal"].clone())?;
    let terminal = saved(&terminal_ref)?;
    let native_ref: Bound = serde_json::from_value(terminal["native_terminal"].clone())?;
    let native = saved(&native_ref)?;
    ensure!(
        candidate["schema"] == "foundation-epoch266-retained-overlap-holding-preparation-v1"
            && candidate["custody_confirmed"] == false
            && candidate["retirement_authorized"] == false
            && terminal["unit"] == PRODUCER
            && terminal["invocation_id"] == PRODUCER_ID
            && terminal["state"] == "local-segment-committed"
            && terminal["guard_drained"] == true
            && native["last_slot"] == LAST_SLOT
            && native["archive"] == candidate["archive"],
        "epoch 266 custody source is not the exact drained window"
    );
    let key = if WINDOW_115063169 {
        "incoming_overlap"
    } else {
        "successor_overlap"
    };
    let overlap_ref: Bound = serde_json::from_value(candidate[key].clone())?;
    let overlap = saved(&overlap_ref)?;
    let result_ref: Bound = serde_json::from_value(overlap["result"].clone())?;
    let result = saved(&result_ref)?;
    ensure!(
        candidate["comparison_result"] == json!(result_ref)
            && result["publication_authorized"] == false,
        "epoch 266 holding source lacks the exact overlap"
    );
    if WINDOW_115063169 {
        // This archive is the retained side of the 115063169 seam. Its earlier
        // prefix was compared through 115057217, and its tail remains unique.
        ensure!(
            candidate["native_terminal"] == json!(native_ref)
                && native["first_slot"] == 114_988_961
                && native["producer_exit_status"] == 0
                && native["producer_drained"] == true
                && native["native_manifest_complete_verified"] == true
                && native["publication_authorized"] == false
                && overlap["publication_authorized"] == false
                && overlap["original_epoch_root_still_required"] == true
                && overlap["compared_slots"] == 68_257
                && result["schema"]
                    == "foundation-epoch266-retained-bootstrap-115063169-overlap-v1"
                && result["first_slot"] == 114_988_961
                && result["last_slot"] == 115_057_217
                && result["slot_count"] == 68_257
                && result["normalized_sha256"] == overlap["normalized_sha256"]
                && result["current_drain"] == json!(terminal_ref)
                && result["current_archive"] == candidate["archive"],
            "epoch 266 retained seam archive does not match its incoming overlap"
        );
    } else {
        ensure!(
            overlap["compared_slots"] == LAST_SLOT - 114_988_961 + 1
                && result["previous_drain"] == json!(terminal_ref)
                && result["previous_archive"] == candidate["archive"]
                && result["last_slot"] == LAST_SLOT,
            "epoch 266 holding source is not superseded by the verified overlap"
        );
    }
    let owner = closure::properties(PRODUCER, PRODUCER_ID, true)?;
    ensure!(
        owner["ActiveState"] == "inactive"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(PRODUCER)
                .try_exists()?,
        "the epoch 266 holding source has a live producer"
    );
    Ok(())
}

fn check_closed(candidate: &Value) -> Result<()> {
    verify_predecessor(candidate)?;
    no_references(Path::new(SOURCE))?;
    Ok(())
}

fn scratch_qualified(qualification: &Bound) -> Result<()> {
    ensure!(
        qualification.path == Path::new(FIXTURE) && qualification.sha256 == FIXTURE_SHA,
        "foreign epoch 266 holding fixture"
    );
    let proof = saved(qualification)?;
    let fixture = &proof["roundtrip"];
    let ciphertext = fixture["ciphertext_bytes"]
        .as_u64()
        .context("missing ciphertext size")?;
    ensure!(
        proof["schema"] == "foundation-epoch266-local-openpgp-qualification-v1"
            && proof["candidate"] == json!(preparation())
            && proof["cgroup_drained"] == true
            && fixture["plaintext_sha256"] == CLEAR_SHA
            && fixture["plaintext_bytes"] == CLEAR_BYTES
            && (CLEAR_BYTES..=CLEAR_BYTES + OVERHEAD).contains(&ciphertext)
            && fixture["staged_ciphertext_verified"] == true
            && fixture["truncated_ciphertext_rejected"] == true
            && fixture["source_unchanged"] == true
            && proof["gpg_sha256"] == hex_lower(&Sha256::digest(fs::read("/usr/bin/gpg")?)),
        "epoch 266 exact local crypto fixture differs"
    );
    Ok(())
}

fn park_floors(admission: &Bound, before: &Stamp) -> Result<(u64, u64)> {
    ensure!(
        admission.path == Path::new(ROOT).join("admission.json"),
        "foreign archive admission"
    );
    let admission = saved(admission)?;
    let quote: Bound = serde_json::from_value(admission["roster"].clone())?;
    let fit = saved(&quote)?;
    let capacity = &fit["capacity"];
    let scope = &fit["epoch266_retained_archive_custody_quote"];
    let measured = fit["recorded_unix_seconds"]
        .as_u64()
        .context("missing roster clock")?;
    ensure!(
        admission["schema"] == ADMISSION_SCHEMA
            && admission["unit"] == UNIT
            && admission["source"] == json!(preparation())
            && admission["retirement_authorized"] == false
            && fit["schema"] == SCHEMA
            && scope["unit"] == UNIT
            && scope["source"] == json!(preparation())
            && scope["tmpfs_bytes"] == SCRATCH
            && fit["filesystem_device"] == before.device
            && clock()?.checked_sub(measured).is_some_and(|age| age <= 90)
            && capacity["fits"] == true
            && capacity["candidate_disk_bytes"] == DISK
            && capacity["candidate_total_memory_bytes"] == RAM,
        "epoch 266 park requires a fresh full-roster fit"
    );
    let physical_floor = capacity["guard_floor_bytes"]
        .as_u64()
        .filter(|v| *v > 0)
        .context("missing epoch 266 physical disk floor")?;
    let protected_at_start = capacity["protected_existing_disk_bytes"]
        .as_u64()
        .filter(|v| *v >= physical_floor)
        .context("missing epoch 266 protected disk budget")?;
    Ok((protected_at_start, physical_floor))
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if !WINDOW_115063169 && retire::command(action) {
        return retire::run(action, value).await;
    }
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(plan.schema == PLAN_SCHEMA, "foreign epoch 266 custody plan");
    mapping(&plan.mapping)?;
    let candidate = saved(&preparation())?;
    scratch_qualified(&plan.qualification)?;
    let before = source(&candidate["archive"])?;
    check_closed(&candidate)?;
    if action == CHECK {
        println!(
            "{}",
            json!({"epoch":266,"source":preparation(),"identity":before,
            "tmpfs_bytes":SCRATCH,"ram_bytes":RAM,"retirement_authorized":false,
            "remote_mutations":false})
        );
        return Ok(());
    }
    ensure!(action == PARK, "unknown epoch 266 archive custody action");
    let admission = plan.admission.context("epoch 266 park admission missing")?;
    let (protected_at_start, physical_floor) = park_floors(&admission, &before)?;
    accounts229::admitted_scope(UNIT, RAM)?;
    let process = fs::read_to_string("/proc/self/status")?;
    ensure!(
        process.lines().any(|line| line
            .strip_prefix("Cpus_allowed_list:")
            .is_some_and(|list| list.trim() == CPUS)),
        "epoch 266 park escaped its admitted CPUs"
    );
    let tmpfs = Path::new(TMPFS);
    accounts229::tmpfs_scope(tmpfs, SCRATCH, CLEAR_BYTES + OVERHEAD)?;
    let path = Path::new(SOURCE);
    ensure!(
        available(path)?
            >= protected_at_start
                .checked_add(DISK)
                .context("custody budget overflow")?,
        "epoch 266 park would cross the protected disk budget"
    );
    let home = tmpfs.join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&home)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 266 holding bucket");
    let client = s3_client(&config);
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
            key_name: KEY_NAME,
            tmpfs,
            format: FORMAT,
        },
        &home,
        |sha, length| {
            let (name, value) = wire_intent(sha, length);
            receipt(&name, &value)?;
            Ok(())
        },
        wire_intent_binding,
        || source(&candidate["archive"]),
    )
    .await?;
    ensure!(
        source(&candidate["archive"])? == before && available(path)? >= physical_floor,
        "epoch 266 source or protected capacity changed during custody"
    );
    check_closed(&candidate)?;
    let manifest = json!({"schema":"foundation-epoch266-encrypted-retained-archive-manifest-v1",
        "epoch":266,"first_slot":114_988_961,"last_slot":LAST_SLOT,
        "object_key":key,"object_etag":remote.etag,"ciphertext_length":remote.length,
        "ciphertext_sha256":wire_sha,"format":FORMAT,"plaintext_length":CLEAR_BYTES,
        "plaintext_sha256":CLEAR_SHA,"source":preparation(),"canonical_archive":false});
    let manifest_bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&manifest_bytes));
    let marker = manifest_key(&manifest_sha)?;
    small_create(&client, &marker, &manifest_bytes).await?;
    let result = receipt(
        &format!("archive266-{LAST_SLOT}-custody-{}.json", spec.sha256),
        &json!({
        "schema":"foundation-epoch266-encrypted-retained-archive-custody-v1",
        "plan":spec,"admission":admission,"qualification":plan.qualification,"source_identity":before,
        "manifest":manifest,"manifest_key":marker,"manifest_sha256":manifest_sha,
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
    #[ignore = "requires Foundation's retained seam archive and producer closure"]
    fn verifies_the_retained_seam_without_a_successor_copy() -> Result<()> {
        assert!(WINDOW_115063169);
        let candidate = saved(&preparation())?;
        verify_predecessor(&candidate)?;
        assert!(command(CHECK) && command(PARK));
        assert!(!command("holding-foundation-266-115040225-retire"));

        let mut wrong_archive = candidate.clone();
        wrong_archive["archive"]["sha256"] = json!("f".repeat(64));
        assert!(verify_predecessor(&wrong_archive).is_err());
        let mut wrong_comparison = candidate;
        wrong_comparison["comparison_result"] = wrong_comparison["incoming_overlap"].clone();
        assert!(verify_predecessor(&wrong_comparison).is_err());
        Ok(())
    }
}
