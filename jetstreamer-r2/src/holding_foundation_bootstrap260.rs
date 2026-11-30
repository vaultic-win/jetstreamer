//! Private custody of the consumed epoch 260 input, independently of its GCS availability.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding260::{
    self as roster, CPUS, DISK, MEMORY, PARK, ROOT, TMPFS_BYTES, UNIT,
};
use std::os::unix::fs::DirBuilderExt;

#[path = "holding_foundation_bootstrap260_recheck.rs"]
mod recheck;
#[path = "holding_foundation_bootstrap260_retry.rs"]
mod retry;

#[derive(Clone, Copy, PartialEq, Eq)]
struct Scope {
    root: &'static str,
    unit: &'static str,
}

const ORIGINAL: Scope = Scope {
    root: ROOT,
    unit: UNIT,
};
const RETRY: Scope = Scope {
    root: roster::RETRY_ROOT,
    unit: roster::RETRY_UNIT,
};

const CHECK: &str = "holding-foundation-260-bootstrap-check";
const TMPFS: &str = "/tmp/foundation-260-bootstrap-custody";
const PRODUCER: &str = "horizon-qualify-260-singleton-v1.service";
const PRODUCER_IID: &str = "754e0feaf1f042779dddada28038de19";
const STAGER: &str = "foundation-epoch260-bootstrap-stage-v1.service";
const STAGER_IID: &str = "95b427031cad41de84b301a4ff675b2b";
const GUARD: &str = "horizon-260-singleton-protective-v1.service";
const TIMER: &str = "horizon-260-singleton-protective-v1.timer";

const FILE: &str = "/home/ubuntu/.jetstreamer-private/epoch260-bootstrap-1640052082141103-v1/snapshot-112316757-7bFgHyuoXhyvqhxdZ9bog5i6MrQanLNakePzbmhCLivi.tar.zst";
const URI: &str = "gs://mainnet-beta-ledger-europe-fr2/111887310/hourly/snapshot-112316757-7bFgHyuoXhyvqhxdZ9bog5i6MrQanLNakePzbmhCLivi.tar.zst#1640052082141103";
const ARCHIVE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-260-singleton-v1/output/epoch-260.jet";
const SLOT: u64 = 112_316_757;
const GENERATION: u64 = 1_640_052_082_141_103;
const BYTES: u64 = 15_521_275_444;
const SHA: &str = "13da2e1b74ae44e2e6fc154cc9a74a1252820b668a4c668c94e3e4710a700704";
const OVERHEAD: u64 = 1 << 30;
const FORMAT: &str = "openpgp-aes256-consumed-epoch260-bootstrap";
const KEY_FILE: &str = "bootstrap-custody.key";

const STAGED: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-bootstrap-stage-v1/completion.json",
    "e5c61d796c684f6d71c41873cf7b9720c0eb877ca44a729fbd5cf57d752cf024",
);
const RESTORE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-bootstrap-stage-v1/restore.json",
    "cb2c9f335337566d01441dbef55ae4afd51f4ca4432ca76e71cebbe89ce8ca23",
);
const TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1/producer-terminal.json",
    "dca4f07a036306d78089518f3884b4ace7cdca5b69810e3b90f84cde3a1ebcae",
);
const DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-full-replay-runtime-v1/committed-guard-drain.json",
    "749eacd8888d70da1c002059cc972e2d0d321ef144d27ac701d28cbbde0146f5",
);
const LOCAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-preparation-v1/playback/epoch-260-4034581-1795980663428494725/local-acceptance.json",
    "9ab244bf8dec505b305914fc139df185d79c65ae43d5141282d43016ba02aba2",
);
const PUBLISHED: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1/receipts/epoch-260.r2.json",
    "4ecf131f751cb70a5a7638f407935532fae0a0619412721a5b3a442fabbc25cc",
);

fn binding((path, sha): (&str, &str)) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha.into(),
    }
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | PARK | recheck::ACTION | retry::ACTION)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    admission: Option<Bound>,
}

fn validate_input(staged: &Value, restore: &Value, stamp: &Stamp) -> Result<()> {
    let file = &restore["file"];
    ensure!(
        staged["schema"] == "foundation-epoch260-pinned-bootstrap-stage-completion-v1"
            && staged["epoch"] == 260
            && staged["unit"] == STAGER
            && staged["invocation_id"] == STAGER_IID
            && staged["ready_for_input_binding"] == true
            && staged["restore"] == json!(binding(RESTORE))
            && staged["snapshot"]["path"] == FILE
            && staged["snapshot"]["bytes"] == BYTES
            && staged["snapshot"]["sha256"] == SHA
            && restore["schema"] == "jetstreamer-bound-gcs-snapshot-restore-v1"
            && restore["snapshot_slot"] == SLOT
            && restore["generation"] == GENERATION
            && restore["versioned_uri"] == URI
            && restore["destination"] == FILE
            && file["crc32c_base64"] == "qHQB1g=="
            && file["md5_base64"] == "W/thl4rRRd22+BnPn5jUwA=="
            && file["sha256"] == SHA
            && file["size"] == BYTES
            && stamp.length == BYTES
            && file["device"] == stamp.device
            && file["inode"] == stamp.inode
            && file["mtime_ns"].as_i64().map(i128::from) == Some(stamp.mtime_ns)
            && (stamp.uid, stamp.gid, stamp.mode, stamp.links) == (1000, 1000, 0o600, 1),
        "epoch 260 bootstrap does not match its generation, staged bytes and original inode"
    );
    Ok(())
}

fn stamp() -> Result<Stamp> {
    let path = Path::new(FILE);
    let meta = path.symlink_metadata()?;
    ensure!(
        meta.is_file() && path.canonicalize()? == path,
        "aliased epoch 260 bootstrap"
    );
    Ok(Stamp::of(&meta))
}

fn closed_source() -> Result<Stamp> {
    let before = stamp()?;
    validate_input(
        &saved(&binding(STAGED))?,
        &saved(&binding(RESTORE))?,
        &before,
    )?;
    let terminal = saved(&binding(TERMINAL))?;
    let drain = saved(&binding(DRAIN))?;
    let local = saved(&binding(LOCAL))?;
    // The canonical uploader's fsynced receipt is root-owned mode 0600.
    let published = evidence_with_limit(&binding(PUBLISHED), false, MAX_METADATA)?;
    let archive = &terminal["archive"];
    let canonical = read_local_archive(Path::new(ARCHIVE).parent().unwrap(), 260)?;
    let expected = &archive["identity"];
    ensure!(
        terminal["state"] == "local-cohort-committed"
            && terminal["epoch"] == 260
            && terminal["unit"] == PRODUCER
            && terminal["invocation_id"] == PRODUCER_IID,
        "epoch 260 replay terminal or producer invocation changed"
    );
    ensure!(
        drain["schema"] == "foundation-epoch260-committed-guard-drain-v1"
            && drain["producer"]["invocation_id"] == PRODUCER_IID
            && drain["producer"]["state"] == "inactive"
            && drain["producer"]["result"] == "success"
            && drain["timer"]["state"] == "inactive"
            && drain["guard"]["main_pid"] == 0,
        "epoch 260 replay guard or timer drain changed"
    );
    ensure!(
        archive["path"] == ARCHIVE
            && archive["sha256"] == canonical.sha256_hex
            && expected["device"] == canonical.identity.device
            && expected["inode"] == canonical.identity.inode
            && expected["length"] == canonical.identity.length
            && expected["modified_seconds"] == canonical.identity.modified_seconds
            && expected["modified_nanoseconds"] == canonical.identity.modified_nanoseconds,
        "epoch 260 retained canonical archive or sidecar identity changed"
    );
    ensure!(
        local["full_exit_code"] == 0
            && local["full_invocation"][0] == ARCHIVE
            && local["local_playback"]["process_exit_code"] == 0
            && local["local_playback"]["report"]["full_epoch_verified"] == true,
        "epoch 260 full or plugin verification receipt changed"
    );
    ensure!(
        published["schema"] == "jetstreamer-horizon-r2-receipt-v1"
            && published["epoch"] == 260
            && published["remote_sha256_readback"] == true
            && published["archive_length"] == canonical.identity.length
            && published["archive_sha256"] == archive["sha256"],
        "epoch 260 canonical publication receipt changed"
    );
    for (unit, iid) in [
        (PRODUCER, PRODUCER_IID),
        (STAGER, STAGER_IID),
        (GUARD, "ba16bc62dbd54d08bf3bea9081b4ed78"),
        (TIMER, "ed46ef3970d04fcfa06681ee651c22a5"),
    ] {
        closure::properties(unit, iid, true)
            .with_context(|| format!("epoch 260 consumer {unit} has not drained"))?;
    }
    no_references(Path::new(FILE))?;
    ensure!(
        stamp()? == before,
        "epoch 260 bootstrap changed during closure check"
    );
    Ok(before)
}

#[derive(Debug, PartialEq, Eq)]
struct DiskLimits {
    entry: u64,
    guard: u64,
}
impl DiskLimits {
    fn check_entry(&self, free: u64) -> Result<()> {
        ensure!(
            free >= self.entry,
            "epoch 260 admission has {free} free bytes, below the complete fleet requirement {}",
            self.entry
        );
        Ok(())
    }
    fn check_completion(&self, free: u64) -> Result<()> {
        ensure!(
            free >= self.guard,
            "epoch 260 completion has {free} free bytes, below the recorded guard floor {}",
            self.guard
        );
        Ok(())
    }
}

fn check_fit(fit: &Value, source: &Stamp, now: u64, scope: Scope) -> Result<DiskLimits> {
    let quote = &fit["epoch260_bootstrap_custody_quote"];
    let cap = &fit["capacity"];
    ensure!(
        fit["schema"] == roster::SCHEMA
            && fit["epoch"] == 260
            && fit["filesystem_device"] == source.device
            && fit["recorded_unix_seconds"]
                .as_u64()
                .and_then(|t| now.checked_sub(t))
                .is_some_and(|age| age <= 110)
            && quote["unit"] == scope.unit
            && quote["source"] == json!(binding(STAGED))
            && quote["tmpfs_bytes"] == TMPFS_BYTES
            && quote["candidate_cpus"] == json!([8, 9])
            && quote["exclusive_online_cpus"] == json!([8, 9, 72, 73])
            && cap["candidate_total_memory_bytes"] == MEMORY
            && cap["candidate_disk_bytes"] == DISK
            && cap["disk_shortfall_bytes"] == 0
            && cap["memory_shortfall_bytes"] == 0
            && cap["fits"] == true,
        "epoch 260 park requires a fresh fit for the exact bootstrap, CPUs, memory and receipt space"
    );
    let protected = cap["protected_existing_disk_bytes"]
        .as_u64()
        .filter(|floor| *floor > 0)
        .context("missing positive protected disk budget")?;
    let entry = protected
        .checked_add(DISK)
        .context("epoch 260 admission budget overflow")?;
    let guard = cap["guard_floor_bytes"]
        .as_u64()
        .filter(|floor| *floor > 0 && *floor <= protected)
        .context("invalid recorded physical guard floor")?;
    ensure!(
        cap["required_disk_bytes"] == entry,
        "native roster full entry budget differs from peer commitments plus receipts"
    );
    Ok(DiskLimits { entry, guard })
}

fn check_launch(
    launch: &Value,
    spec: &Bound,
    admission: &Bound,
    iid: &str,
    pid: u32,
    scope: Scope,
) -> Result<()> {
    let actual = &launch["actual"];
    ensure!(
        launch["schema"] == roster::LAUNCH_SCHEMA
            && launch["plan"] == json!(spec)
            && launch["admission"] == json!(admission)
            && actual["Id"] == scope.unit
            && actual["InvocationID"] == iid
            && actual["MainPID"] == pid.to_string()
            && actual["AllowedCPUs"] == CPUS
            && actual["MemoryMax"] == MEMORY.to_string()
            && actual["MemorySwapMax"] == "0",
        "epoch 260 registration does not bind this park invocation and resource scope"
    );
    Ok(())
}

async fn await_admission(
    spec: &Bound,
    admission: &Bound,
    source: &Stamp,
    scope: Scope,
) -> Result<(DiskLimits, Bound)> {
    let root = Path::new(scope.root);
    ensure!(
        spec.path == root.join("park.json") && admission.path == root.join("admission.json"),
        "foreign epoch 260 park plan or admission"
    );
    let record = saved(admission)?;
    let binary: Bound = serde_json::from_value(record["binary"].clone())?;
    // The common holding entry point verified argv[6] against /proc/self/exe.
    ensure!(
        record["schema"] == roster::ADMISSION_SCHEMA
            && record["source"] == json!(binding(STAGED))
            && record["unit"] == scope.unit
            && env::current_exe()? == binary.path
            && regular_identity(&binary.path)? == identity(&fs::metadata("/proc/self/exe")?)
            && env::args().nth(6).as_deref() == Some(binary.sha256.as_str())
            && record["publication_authorized"] == false
            && record["retirement_authorized"] == false,
        "epoch 260 park admission or executing image differs"
    );
    let roster: Bound = serde_json::from_value(record["roster"].clone())?;
    let path = root.join("launch.json");
    let deadline = Instant::now() + Duration::from_secs(45);
    while !path.try_exists()? {
        ensure!(
            Instant::now() < deadline,
            "epoch 260 custody registration missing"
        );
        tokio::time::sleep(Duration::from_millis(200)).await;
    }
    let bytes = read_stable_bounded(&path, MAX_METADATA, "epoch 260 custody registration")?;
    let launch = Bound {
        path,
        sha256: hex_lower(&Sha256::digest(bytes)),
    };
    check_launch(
        &saved(&launch)?,
        spec,
        admission,
        &env::var("INVOCATION_ID")?,
        std::process::id(),
        scope,
    )?;
    Ok((
        check_fit(&saved(&roster)?, source, clock()?, scope)?,
        launch,
    ))
}

fn object_key() -> String {
    format!("{SUBPREFIX}encrypted-bootstrap260/{SHA}.blob")
}

fn intent(wire_sha: &str, bytes: u64) -> Result<(String, Value)> {
    ensure!(
        digest(wire_sha) && (BYTES..=BYTES + OVERHEAD).contains(&bytes),
        "invalid epoch 260 bootstrap ciphertext identity"
    );
    Ok((
        format!("bootstrap260-wire-intent-{wire_sha}.json"),
        json!({"schema":"foundation-epoch260-encrypted-bootstrap-intent-v1","source":binding(STAGED),
               "object_key":object_key(),"format":FORMAT,"versioned_uri":URI,
               "ciphertext_sha256":wire_sha,"ciphertext_length":bytes}),
    ))
}

fn intent_binding(sha: &str, length: u64) -> Result<Bound> {
    let (name, document) = intent(sha, length)?;
    let mut bytes = serde_json::to_vec_pretty(&document)?;
    bytes.push(b'\n');
    Ok(Bound {
        path: Path::new(STATE).join("receipts").join(name),
        sha256: hex_lower(&Sha256::digest(bytes)),
    })
}

fn retained_key() -> Result<Value> {
    let key = openpgp::key_file(Path::new(ROOT), KEY_FILE, false)?;
    let before = Stamp::of(&key.symlink_metadata()?);
    let bytes = read_stable_bounded(&key, 65, "epoch 260 retained custody key")?;
    ensure!(
        before == Stamp::of(&key.symlink_metadata()?),
        "epoch 260 retained key changed during read"
    );
    Ok(json!({"path":key,"identity":before,"sha256":hex_lower(&Sha256::digest(bytes))}))
}

fn encrypted_manifest(etag: &str, length: u64, wire_sha: &str) -> Value {
    json!({"schema":"foundation-epoch260-encrypted-bootstrap-manifest-v1","epoch":260,
        "snapshot_slot":SLOT,"generation":GENERATION,"versioned_uri":URI,"source":binding(STAGED),
        "format":FORMAT,"plaintext_length":BYTES,"plaintext_sha256":SHA,
        "object_key":object_key(),"object_etag":etag,"ciphertext_length":length,"ciphertext_sha256":wire_sha})
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if action == recheck::ACTION {
        return recheck::run(value, spec).await;
    }
    let scope = if action == retry::ACTION {
        RETRY
    } else {
        ORIGINAL
    };
    let plan: Plan = serde_json::from_value(value)?;
    ensure!(
        command(action)
            && plan.schema == roster::PLAN_SCHEMA
            && (action != CHECK) == plan.admission.is_some(),
        "foreign epoch 260 bootstrap plan or admission"
    );
    mapping(&plan.mapping)?;
    let before = closed_source()?;
    if action == CHECK {
        println!(
            "{}",
            json!({"epoch":260,"source":binding(STAGED),"generation":GENERATION,"identity":before,
            "producer_invocation_id":PRODUCER_IID,"remote_mutations":false,"retirement_authorized":false})
        );
        return Ok(());
    }
    let admission = plan
        .admission
        .context("missing epoch 260 custody admission")?;
    accounts229::admitted_scope(scope.unit, MEMORY)?;
    ensure!(
        fs::read_to_string("/proc/self/status")?
            .lines()
            .any(|line| line
                .strip_prefix("Cpus_allowed_list:")
                .is_some_and(|v| v.trim() == CPUS)),
        "epoch 260 park escaped its admitted CPUs"
    );
    let (disk, launch) = await_admission(spec, &admission, &before, scope).await?;
    let tmpfs = Path::new(TMPFS);
    accounts229::tmpfs_scope(tmpfs, TMPFS_BYTES, BYTES + OVERHEAD)?;
    ensure!(
        fs::metadata(scope.root)?.dev() == before.device,
        "epoch 260 park control state is on an unquoted filesystem"
    );
    ensure!(
        fs::metadata(Path::new(STATE).join("receipts"))?.dev() == before.device,
        "epoch 260 custody receipts are on an unquoted filesystem"
    );
    disk.check_entry(available(Path::new(FILE))?)?;
    let predecessor_key = if scope == RETRY {
        Some(retry::original_key()?)
    } else {
        None
    };
    let home = tmpfs.join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&home)?;
    let r2 = r2_config_from_env()?;
    ensure!(r2.bucket == BUCKET, "foreign Foundation holding bucket");
    let client = s3_client(&r2);
    let key = object_key();
    let (remote, wire_sha) = if scope == RETRY {
        retry::restore_existing(&client, &home, tmpfs).await?
    } else {
        openpgp::park(
            &client,
            openpgp::Park {
                object_key: &key,
                source_path: Path::new(FILE),
                before: &before,
                clear_sha: SHA,
                cipher_overhead: OVERHEAD,
                key_root: Path::new(ROOT),
                key_name: KEY_FILE,
                tmpfs,
                format: FORMAT,
            },
            &home,
            |sha, len| {
                let (name, doc) = intent(sha, len)?;
                receipt(&name, &doc)?;
                Ok(())
            },
            intent_binding,
            stamp,
        )
        .await?
    };
    let retained_key = retained_key().context("epoch 260 closing key inspection failed")?;
    if let Some(key) = predecessor_key {
        ensure!(
            retained_key == key,
            "epoch 260 original v1 decryption key changed during retry readback"
        );
    }
    ensure!(
        closed_source().context("epoch 260 post-readback source closure")? == before,
        "epoch 260 bootstrap inode identity changed across the transfer"
    );
    let final_free = available(Path::new(FILE))?;
    disk.check_completion(final_free)?;
    let manifest = encrypted_manifest(&remote.etag, remote.length, &wire_sha);
    let bytes = serde_json::to_vec(&manifest)?;
    let manifest_sha = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&manifest_sha)?;
    small_create(&client, &marker, &bytes).await?;
    let mut custody = json!({
        "schema":"foundation-epoch260-encrypted-bootstrap-custody-v1","epoch":260,"plan":spec,
        "admission":admission,"launch":launch,"source_identity":before,"remote_bucket":BUCKET,"manifest":manifest,
        "manifest_key":marker,"manifest_sha256":manifest_sha,"invocation_id":env::var("INVOCATION_ID")?,
        "retained_key":retained_key,
        "retained_terminal":binding(TERMINAL),"guard_drain":binding(DRAIN),"published":binding(PUBLISHED),
        "remote_ciphertext_sha256_verified":true,"remote_authenticated_decryption_verified":true,
        "restored_plaintext_reread_verified":true,"local_source_revalidated":true,
        "publication_authorized":false,"local_retirement_authorized":false,
        "admission_required_free_bytes":disk.entry,"guard_floor_bytes":disk.guard,"completion_free_bytes":final_free,
    });
    if scope == RETRY {
        custody["retry"] = retry::evidence()?;
    }
    let result = receipt(
        &format!("bootstrap260-custody-{}.json", spec.sha256),
        &custody,
    )?;
    println!("{}", result.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn source_fixture() -> (Value, Value, Stamp) {
        let raw = Stamp {
            device: 66305,
            inode: 101859592,
            length: BYTES,
            uid: 1000,
            gid: 1000,
            mode: 0o600,
            links: 1,
            mtime_ns: 1795742300237452678,
            ctime_ns: 1795742335249261728,
        };
        let staged = json!({"schema":"foundation-epoch260-pinned-bootstrap-stage-completion-v1",
            "epoch":260,"unit":STAGER,"invocation_id":STAGER_IID,"ready_for_input_binding":true,
            "restore":binding(RESTORE),"snapshot":{"path":FILE,"bytes":BYTES,"sha256":SHA}});
        let restored = json!({"schema":"jetstreamer-bound-gcs-snapshot-restore-v1","snapshot_slot":SLOT,
            "generation":GENERATION,"versioned_uri":URI,"destination":FILE,"file":{"size":BYTES,
            "device":raw.device,"inode":raw.inode,"mtime_ns":raw.mtime_ns,"sha256":SHA,
            "crc32c_base64":"qHQB1g==","md5_base64":"W/thl4rRRd22+BnPn5jUwA=="}});
        (staged, restored, raw)
    }

    #[test]
    fn rejects_a_different_generation_payload_or_inode() {
        let (stage, restore, stamp) = source_fixture();
        validate_input(&stage, &restore, &stamp).unwrap();
        for (pointer, replacement) in [
            ("/generation", json!(GENERATION + 1)),
            ("/snapshot_slot", json!(SLOT + 1)),
            ("/destination", json!(ARCHIVE)),
            ("/file/sha256", json!("0".repeat(64))),
            ("/file/crc32c_base64", json!("AAAAAA==")),
            ("/file/mtime_ns", json!(0)),
        ] {
            let mut wrong = restore.clone();
            *wrong.pointer_mut(pointer).unwrap() = replacement;
            assert!(validate_input(&stage, &wrong, &stamp).is_err(), "{pointer}");
        }
        let mut wrong = stamp.clone();
        wrong.inode += 1;
        assert!(validate_input(&stage, &restore, &wrong).is_err());
        wrong = stamp;
        wrong.links = 2;
        assert!(validate_input(&stage, &restore, &wrong).is_err());
    }

    #[test]
    fn park_requires_the_exact_fresh_roster_with_tmpfs_charged_once() {
        let (_, _, source) = source_fixture();
        let fit = json!({"schema":roster::SCHEMA,"epoch":260,
            "filesystem_device":source.device,"recorded_unix_seconds":1000,
            "epoch260_bootstrap_custody_quote":{"source":binding(STAGED),"unit":UNIT,
                "tmpfs_bytes":TMPFS_BYTES,"candidate_cpus":[8,9],"exclusive_online_cpus":[8,9,72,73]},
            "capacity":{"fits":true,"candidate_disk_bytes":DISK,
                "candidate_total_memory_bytes":MEMORY,"protected_existing_disk_bytes":123,
                "disk_shortfall_bytes":0,"memory_shortfall_bytes":0,"guard_floor_bytes":100,"required_disk_bytes":123 + DISK}});
        assert_eq!(
            check_fit(&fit, &source, 1110, ORIGINAL).unwrap(),
            DiskLimits {
                entry: 123 + DISK,
                guard: 100
            }
        );
        assert!(check_fit(&fit, &source, 1111, ORIGINAL).is_err());
        assert!(check_fit(&fit, &source, 999, ORIGINAL).is_err());
        assert!(check_fit(&fit, &source, 1000, RETRY).is_err());
        for (pointer, replacement) in [
            ("/capacity/fits", json!(false)),
            ("/capacity/candidate_disk_bytes", json!(0)),
            ("/capacity/candidate_total_memory_bytes", json!(4u64 << 30)),
            ("/capacity/protected_existing_disk_bytes", json!(0)),
            ("/capacity/guard_floor_bytes", json!(0)),
            ("/capacity/guard_floor_bytes", json!(124)),
            ("/capacity/required_disk_bytes", json!(DISK)),
            ("/capacity/disk_shortfall_bytes", json!(1)),
            ("/capacity/memory_shortfall_bytes", json!(1)),
            ("/filesystem_device", json!(0)),
            (
                "/epoch260_bootstrap_custody_quote/tmpfs_bytes",
                json!(8u64 << 30),
            ),
            (
                "/epoch260_bootstrap_custody_quote/candidate_cpus",
                json!([40, 41]),
            ),
            (
                "/epoch260_bootstrap_custody_quote/exclusive_online_cpus",
                json!([8, 9]),
            ),
            (
                "/epoch260_bootstrap_custody_quote/source",
                json!(binding(TERMINAL)),
            ),
        ] {
            let mut wrong = fit.clone();
            *wrong.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                check_fit(&wrong, &source, 1001, ORIGINAL).is_err(),
                "{pointer}"
            );
        }
    }

    #[test]
    fn already_consumed_peer_growth_is_only_a_commitment_at_entry() {
        let limits = DiskLimits {
            entry: 1200,
            guard: 1000,
        };
        assert!(limits.check_entry(1200).is_ok());
        assert!(limits.check_entry(1100).is_err());
        assert!(limits.check_completion(1100).is_ok());
        assert!(limits.check_completion(1000).is_ok());
        assert!(limits.check_completion(999).is_err());
    }

    #[test]
    fn live_release_binds_the_exact_plan_process_and_limits() {
        let plan = Bound {
            path: Path::new(ROOT).join("park.json"),
            sha256: "b".repeat(64),
        };
        let admission = Bound {
            path: Path::new(ROOT).join("admission.json"),
            sha256: "c".repeat(64),
        };
        let iid = "e31f39d8077c4302ba3fcbc9795be2ad";
        let launch = json!({"schema":roster::LAUNCH_SCHEMA,"plan":plan,"admission":admission,
            "actual":{"Id":UNIT,"MainPID":"2712","InvocationID":iid,"AllowedCPUs":CPUS,
                      "MemoryMax":MEMORY.to_string(),"MemorySwapMax":"0"}});
        check_launch(&launch, &plan, &admission, iid, 2712, ORIGINAL).unwrap();
        for (pointer, replacement) in [
            ("/schema", json!(roster::ADMISSION_SCHEMA)),
            ("/plan/sha256", json!("0".repeat(64))),
            ("/admission/path", json!("/tmp/admission.json")),
            ("/actual/Id", json!(PRODUCER)),
            ("/actual/InvocationID", json!(PRODUCER_IID)),
            ("/actual/MainPID", json!("2713")),
            ("/actual/AllowedCPUs", json!("8-11")),
            ("/actual/MemoryMax", json!("max")),
            ("/actual/MemorySwapMax", json!("max")),
        ] {
            let mut wrong = launch.clone();
            *wrong.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                check_launch(&wrong, &plan, &admission, iid, 2712, ORIGINAL).is_err(),
                "{pointer}"
            );
        }
    }

    #[test]
    fn encrypted_intent_binds_the_private_object_and_exact_generation() {
        let wire = "a".repeat(64);
        let (name, entry) = intent(&wire, BYTES + 40_000).unwrap();
        assert_eq!(name, format!("bootstrap260-wire-intent-{wire}.json"));
        assert_eq!(
            entry["object_key"],
            format!("{SUBPREFIX}encrypted-bootstrap260/{SHA}.blob")
        );
        assert_eq!(entry["versioned_uri"], URI);
        assert_eq!(entry["source"], json!(binding(STAGED)));
        assert!(intent(&wire, BYTES - 1).is_err());
        assert!(intent(&wire, BYTES + OVERHEAD + 1).is_err());
        assert!(intent("bad", BYTES).is_err());
        assert!(!command("holding-foundation-260-bootstrap-retire"));
    }
}
