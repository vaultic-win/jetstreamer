//! Disk-backed encrypted custody of the closed epoch 226 assembly prefix.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding226 as reservation;

#[path = "holding_foundation_prefix226/recovery.rs"]
mod recovery;

const CHECK: &str = "holding-foundation-226-prefix-check";
use reservation::{MEMORY as MEMORY_BYTES, PARK, ROOT, UNIT};
const FORMAT: &str = "openpgp-aes256-epoch226-closed-prefix";
const CLEAR_BYTES: u64 = 134_942_325_537;
const CLEAR_SHA: &str = "d677b99e071abb2034732efaa34f16a969030c9a0b31c0769eac97d9505ec102";
const SOURCE: &str = "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-226-extract-v3/output/epoch-226-prefix.jet";
const CIPHER_OVERHEAD: u64 = 128 << 20;
const FLOOR: u64 = 3_770_104_987_645;
const HANDOFF: (&str, &str) = (
    "/var/lib/jetstreamer/horizon226-suffix-v1/assembly-source-handoff.json",
    "0a3092438c7c4a521def4ebd8ffef42bf87299b01e587c94a14411a39f422a08",
);
const TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon226-assembly-v1/terminal.json",
    "f2e44c5824a7b13326ff26b5ce0102e9183c9bcd1acbf0cef4d6d74eac9cf7ec",
);
const MANIFEST: (&str, &str) = (
    "/var/lib/jetstreamer/horizon226-suffix-stage-evidence-v1/epoch-226-prefix.jet.segment.json",
    "bbe91bc8bc4af963d72fd138dab7e7babae00af084d73b7ff1ae12f263aad38b",
);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    roster: Option<Bound>,
}

fn binding((path, sha): (&str, &str)) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha.into(),
    }
}

fn source(handoff: &Value) -> Result<Stamp> {
    let path = Path::new(SOURCE);
    let meta = path.symlink_metadata()?;
    let stamp = Stamp::of(&meta);
    ensure!(
        path.canonicalize()? == path
            && meta.is_file()
            && stamp.links == 1
            && stamp.length == CLEAR_BYTES
            && stamp.uid == 1000
            && stamp.mode == 0o600
            && stamp_matches_handoff(&stamp, handoff),
        "epoch 226 prefix does not match its closed source identity"
    );
    Ok(stamp)
}

fn stamp_matches_handoff(stamp: &Stamp, handoff: &Value) -> bool {
    handoff["prefix_identity"]
        == json!([
            stamp.device,
            stamp.inode,
            stamp.length,
            libc::S_IFREG | stamp.mode,
            stamp.uid,
            stamp.links,
            stamp.mtime_ns,
            stamp.ctime_ns
        ])
}

fn closure_documents() -> Result<(Value, Value)> {
    let handoff = saved(&binding(HANDOFF))?;
    let terminal = saved(&binding(TERMINAL))?;
    let manifest = evidence_with_limit(&binding(MANIFEST), false, MAX_METADATA)?;
    ensure!(
        handoff["schema"] == "foundation-epoch226-private-assembly-source-v1"
            && handoff["epoch"] == 226
            && handoff["stage"]["operation"] == "assemble"
            && handoff["stage"]["prefix_archive"] == json!({"path":SOURCE,"sha256":CLEAR_SHA})
            && handoff["stage"]["prefix_manifest"] == json!(binding(MANIFEST))
            && manifest["epoch"] == 226
            && manifest["archive_sha256"] == CLEAR_SHA
            && terminal["schema"] == "foundation-epoch226-assembly-terminal-v1"
            && terminal["epoch"] == 226
            && terminal["guard_drained"] == true,
        "epoch 226 assembly closure or prefix manifest differs"
    );
    Ok((handoff, terminal))
}

fn assembled_retained(terminal: &Value, before: &Stamp) -> Result<()> {
    let expected = &terminal["scope"]["archive"];
    let path = Path::new(
        expected["path"]
            .as_str()
            .context("missing assembled archive path")?,
    );
    let assembled = regular_identity(path)?;
    ensure!(
        path.canonicalize()? == path
            && assembled.device == before.device
            && assembled.inode != before.inode
            && expected["identity"]["device"] == assembled.device
            && expected["identity"]["inode"] == assembled.inode
            && expected["identity"]["length"] == assembled.length,
        "epoch 226 assembled archive identity differs"
    );
    Ok(())
}

fn closed_source() -> Result<(Value, Stamp)> {
    let (handoff, terminal) = closure_documents()?;
    let before = source(&handoff)?;
    assembled_retained(&terminal, &before)?;
    no_references(Path::new(SOURCE))?;
    Ok((handoff, before))
}

fn placement(roster: &Bound, stage: &Path, source: &Stamp, unit: &str) -> Result<u64> {
    let quote = saved(roster)?;
    let capacity = &quote["capacity"];
    let at = quote["recorded_unix_seconds"]
        .as_u64()
        .context("roster time missing")?;
    let protected = capacity["protected_existing_disk_bytes"]
        .as_u64()
        .context("roster disk reserve missing")?;
    let required = protected
        .checked_add(CLEAR_BYTES + CIPHER_OVERHEAD + METADATA_RESERVE)
        .context("epoch 226 custody disk budget overflow")?;
    let mut limit = std::mem::MaybeUninit::<libc::rlimit>::uninit();
    ensure!(
        unsafe { libc::getrlimit(libc::RLIMIT_FSIZE, limit.as_mut_ptr()) } == 0,
        "cannot read custody file-size cap"
    );
    let limit = unsafe { limit.assume_init() };
    ensure!(
        roster
            .path
            .file_name()
            .is_some_and(|name| name == "roster.json")
            && roster
                .path
                .parent()
                .and_then(Path::file_name)
                .and_then(|name| name.to_str())
                .is_some_and(|name| name.starts_with("horizon262-foundation-roster-"))
            && clock()?.checked_sub(at).is_some_and(|age| age <= 90)
            && quote["schema"] == reservation::SCHEMA
            && quote["epoch"] == 226
            && quote["prefix_226_holding_quote"]["unit"] == unit
            && capacity["fits"] == true
            && capacity["candidate_disk_bytes"] == reservation::DISK
            && capacity["candidate_total_memory_bytes"] == MEMORY_BYTES
            && capacity["guard_floor_bytes"] == FLOOR
            && protected >= FLOOR
            && capacity["available_disk_bytes"]
                .as_u64()
                .is_some_and(|free| free >= required)
            && available(stage)? >= required
            && fs::metadata(stage)?.dev() == source.device
            && limit.rlim_cur == CLEAR_BYTES + CIPHER_OVERHEAD
            && limit.rlim_max == limit.rlim_cur
            && fs::read_dir(stage)?.next().is_none(),
        "epoch 226 encrypted custody exceeds its admitted staging or memory scope"
    );
    Ok(protected)
}

fn await_release(spec: &Bound, roster: &Bound, unit: &str) -> Result<()> {
    let (leaf, schema) = match unit {
        UNIT => ("park-launch.json", reservation::LAUNCH_SCHEMA),
        reservation::RESTORE_UNIT => ("restore-launch.json", reservation::RESTORE_LAUNCH_SCHEMA),
        _ => bail!("foreign prefix custody release unit"),
    };
    let path = Path::new(ROOT).join(leaf);
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(25);
    while !path.try_exists()? {
        ensure!(
            std::time::Instant::now() < deadline,
            "epoch 226 custody release missing"
        );
        std::thread::sleep(std::time::Duration::from_millis(200));
    }
    let bytes = read_stable_bounded(&path, MAX_METADATA, "epoch 226 custody release")?;
    let launch = saved(&Bound {
        path,
        sha256: hex_lower(&Sha256::digest(bytes)),
    })?;
    ensure!(
        launch["schema"] == schema
            && launch["unit"] == unit
            && launch["invocation_id"] == env::var("INVOCATION_ID")?
            && launch["pid"] == std::process::id().to_string()
            && launch["plan"] == json!(spec)
            && launch["roster"] == json!(roster)
            && launch["stage_disk_bytes"] == reservation::DISK,
        "epoch 226 custody release differs from the live invocation"
    );
    Ok(())
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | PARK) || recovery::command(action)
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if recovery::command(action) {
        return recovery::run(action, value, spec).await;
    }
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == "foundation-epoch226-prefix-holding-plan-v1"
            && (action == PARK) == plan.roster.is_some(),
        "foreign epoch 226 prefix custody plan"
    );
    mapping(&plan.mapping)?;
    let (handoff, before) = closed_source()?;
    let Some(roster) = plan.roster else {
        println!(
            "{}",
            json!({"epoch":226,"prefix":before,"source_sha256":CLEAR_SHA,
            "assembly_terminal":binding(TERMINAL),"source_handoff":binding(HANDOFF),
            "stage_bytes":CLEAR_BYTES + CIPHER_OVERHEAD + METADATA_RESERVE,
            "memory_bytes":MEMORY_BYTES,"retirement_authorized":false})
        );
        return Ok(());
    };
    accounts229::admitted_scope(UNIT, MEMORY_BYTES)?;
    let root = Path::new(ROOT);
    let stage = root.join("stage");
    private(root)?;
    private(&stage)?;
    await_release(spec, &roster, UNIT)?;
    placement(&roster, &stage, &before, UNIT)?;
    let home = tempfile::Builder::new().prefix("gpg-").tempdir_in(root)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 226 custody bucket");
    let client = s3_client(&config);
    let key = format!("{SUBPREFIX}encrypted-prefix226/{CLEAR_SHA}.blob");
    let intent = |sha: &str, length: u64| {
        let name = format!("prefix226-intent-{sha}.json");
        let value = json!({"schema":"foundation-epoch226-encrypted-prefix-intent-v1",
            "object_key":key,"ciphertext_sha256":sha,"ciphertext_length":length,
            "plaintext_sha256":CLEAR_SHA,"plaintext_length":CLEAR_BYTES});
        (name, value)
    };
    let (remote, wire_sha) = openpgp::park(
        &client,
        openpgp::Park {
            object_key: &key,
            source_path: Path::new(SOURCE),
            before: &before,
            clear_sha: CLEAR_SHA,
            cipher_overhead: CIPHER_OVERHEAD,
            key_root: root,
            key_name: "prefix-custody.key",
            tmpfs: &stage,
            format: FORMAT,
        },
        home.path(),
        |sha, length| {
            let (name, value) = intent(sha, length);
            receipt(&name, &value)?;
            Ok(())
        },
        |sha, length| {
            let (name, value) = intent(sha, length);
            let mut bytes = serde_json::to_vec_pretty(&value)?;
            bytes.push(b'\n');
            Ok(Bound {
                path: Path::new(STATE).join("receipts").join(name),
                sha256: hex_lower(&Sha256::digest(bytes)),
            })
        },
        || source(&handoff),
    )
    .await?;
    ensure!(
        closed_source()?.1 == before,
        "epoch 226 prefix changed during custody"
    );
    let manifest = json!({"schema":"foundation-epoch226-encrypted-prefix-manifest-v1","epoch":226,
        "format":FORMAT,"object_key":key,"object_etag":remote.etag,
        "ciphertext_sha256":wire_sha,"ciphertext_length":remote.length,
        "plaintext_sha256":CLEAR_SHA,"plaintext_length":CLEAR_BYTES,
        "segment_manifest_sha256":MANIFEST.1,"canonical_archive":false});
    let bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&manifest_sha)?;
    small_create(&client, &marker, &bytes).await?;
    let result = receipt(
        &format!("prefix226-custody-{}.json", spec.sha256),
        &json!({
        "schema":"foundation-epoch226-encrypted-prefix-custody-v1","epoch":226,
        "plan":spec,"unit":UNIT,"invocation_id":env::var("INVOCATION_ID")?,
        "source_identity":before,"source_handoff":binding(HANDOFF),"assembly_terminal":binding(TERMINAL),
        "segment_manifest":binding(MANIFEST),"manifest":manifest,
        "manifest_key":marker,"manifest_sha256":manifest_sha,
        "remote_authenticated_decryption_verified":true,"restored_plaintext_reread_verified":true,
        "publication_authorized":false,"local_retirement_authorized":false}),
    )?;
    println!("{}", result.display());
    Ok(())
}
