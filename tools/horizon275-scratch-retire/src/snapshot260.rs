//! Retire the consumed epoch 260 bootstrap after authenticating its recovery source.
use super::{
    appendvec292::failed::no_readers,
    snapshot262::{local_verification_matches, retained_archive_matches},
    snapshot296::{BoundCache, evict_cache, evict_held_cache},
    *,
};

const CACHE: &str = "/home/ubuntu/.jetstreamer-private/epoch260-bootstrap-1640052082141103-v1";
const NAME: &str = "snapshot-112316757-7bFgHyuoXhyvqhxdZ9bog5i6MrQanLNakePzbmhCLivi.tar.zst";
const STATE: &str = "/var/lib/jetstreamer/horizon260-consumed-bootstrap-retirement-v1";
const HELD_STATE: &str = "/var/lib/jetstreamer/horizon260-held-bootstrap-retirement-v1";
const HOLDING_RECEIPTS: &str = "/var/lib/jetstreamer/horizon-foundation-closed-private-holding-v1/receipts";
const PARK_UNIT: &str = "foundation-260-bootstrap-custody-v1.service";
const PARK_LAUNCH: &str = "/var/lib/jetstreamer/horizon260-bootstrap-custody-v1/launch.json";
const RETRY_UNIT: &str = "foundation-260-bootstrap-custody-v2.service";
const RETRY_LAUNCH: &str = "/var/lib/jetstreamer/horizon260-bootstrap-custody-v2/launch.json";
const PARK_KEY: &str = "/var/lib/jetstreamer/horizon260-bootstrap-custody-v1/bootstrap-custody.key";
const HOLDING_OBJECT: &str = "foundation_node_01/closed-private-v1/encrypted-bootstrap260/13da2e1b74ae44e2e6fc154cc9a74a1252820b668a4c668c94e3e4710a700704.blob";
const BUCKET: &str = "solana-archive-with-accounts-data";
const PRODUCER: &str = "horizon-qualify-260-singleton-v1.service";
const TIMER: &str = "horizon-260-singleton-protective-v1.timer";
const GUARD: &str = "horizon-260-singleton-protective-v1.service";
const COPY: &str = "foundation-epoch260-bootstrap-stage-v1.service";
const INVOCATION: &str = "754e0feaf1f042779dddada28038de19";
const ARCHIVE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-260-singleton-v1/output/epoch-260.jet";
const SIZE: u64 = 15_521_275_444;
const GENERATION: u64 = 1_640_052_082_141_103;
const SHA: &str = "13da2e1b74ae44e2e6fc154cc9a74a1252820b668a4c668c94e3e4710a700704";
const RESTORE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-bootstrap-stage-v1/restore.json",
    "cb2c9f335337566d01441dbef55ae4afd51f4ca4432ca76e71cebbe89ce8ca23",
);
const TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1/producer-terminal.json",
    "dca4f07a036306d78089518f3884b4ace7cdca5b69810e3b90f84cde3a1ebcae",
);
const LOCAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-preparation-v1/playback/epoch-260-4034581-1795980663428494725/local-acceptance.json",
    "9ab244bf8dec505b305914fc139df185d79c65ae43d5141282d43016ba02aba2",
);
const PUBLISHED: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1/receipts/epoch-260.r2.json",
    "4ecf131f751cb70a5a7638f407935532fae0a0619412721a5b3a442fabbc25cc",
);

fn guard_drained() -> Result<()> {
    let result = Command::new("/usr/bin/systemctl")
        .args([
            "show", GUARD, "-p",
            "Id,ActiveState,MainPID,ControlPID,ControlGroup,Job,Restart,RequiredBy,WantedBy,Triggers,TriggeredBy",
        ])
        .output()?;
    ensure!(result.status.success(), "could not inspect epoch 260 guard");
    let text = std::str::from_utf8(&result.stdout)?;
    ensure!(
        text.lines().any(|line| matches!(line, "ActiveState=failed" | "ActiveState=inactive"))
            && ["MainPID=0", "ControlPID=0", "ControlGroup=", "Job=", "Restart=no",
                "RequiredBy=", "WantedBy=", "Triggers=", "TriggeredBy="]
                .into_iter().all(|field| text.lines().any(|line| line == field)),
        "epoch 260 guard has a live process or scheduled dependency"
    );
    Ok(())
}

fn held_proof(proof: &Value, uri: &str) -> Result<Value> {
    let reference: Binding = serde_json::from_value(proof["custody"].clone())?;
    ensure!(
        reference.path.parent() == Some(Path::new(HOLDING_RECEIPTS))
            && reference.path.file_name().and_then(|name| name.to_str()).is_some_and(|name|
                name.starts_with("bootstrap260-custody-") && name.ends_with(".json")),
        "foreign epoch 260 custody receipt"
    );
    let custody: Value = read_bound(&reference.path, &reference.sha256, JSON_LIMIT)?;
    let manifest = &custody["manifest"];
    let head = &proof["head"];
    let size = manifest["ciphertext_length"].as_u64().context("missing ciphertext length")?;
    let park = &proof["park_terminal"];
    let unit = park_unit(proof)?;
    let launch = value(&proof["launch"])?;
    ensure!(
        proof["schema"] == "foundation-epoch260-consumed-bootstrap-holding-recheck-v1"
            && proof["epoch"] == 260
            && proof["restore"] == json!({"path":RESTORE.0,"sha256":RESTORE.1})
            && proof["authenticated_manifest_and_object_match"] == true
            && proof["remote_mutations"] == false
            && proof["local_retirement_authorized"] == false
            && proof["publication_authorized"] == false
            && proof["park_cgroup_absent"] == true
            && proof["launch"] == custody["launch"]
            && launch["actual"]["Id"] == unit
            && launch["actual"]["InvocationID"] == custody["invocation_id"]
            && park["UNIT"] == unit
            && park["INVOCATION_ID"] == custody["invocation_id"]
            && park["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && park["_PID"] == "1" && park["_UID"] == "0"
            && custody["schema"] == "foundation-epoch260-encrypted-bootstrap-custody-v1"
            && custody["epoch"] == 260 && custody["remote_bucket"] == BUCKET
            && custody["published"] == json!({"path":PUBLISHED.0,"sha256":PUBLISHED.1})
            && custody["remote_ciphertext_sha256_verified"] == true
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["local_retirement_authorized"] == false
            && proof["source_identity"] == custody["source_identity"]
            && custody["source_identity"]["inode"] == 101_859_592
            && custody["source_identity"]["length"] == SIZE
            && proof["retained_key"] == custody["retained_key"]
            && proof["manifest"] == *manifest
            && proof["manifest_key"] == custody["manifest_key"]
            && proof["manifest_sha256"] == custody["manifest_sha256"]
            && manifest["schema"] == "foundation-epoch260-encrypted-bootstrap-manifest-v1"
            && manifest["epoch"] == 260 && manifest["snapshot_slot"] == 112_316_757
            && manifest["generation"] == GENERATION && manifest["versioned_uri"] == uri
            && manifest["plaintext_length"] == SIZE && manifest["plaintext_sha256"] == SHA
            && (SIZE..=SIZE + (1 << 30)).contains(&size)
            && manifest["object_key"] == HOLDING_OBJECT
            && head["bucket"] == BUCKET && head["key"] == HOLDING_OBJECT
            && head["length"] == size
            && head["etag"] == manifest["object_etag"]
            && head["metadata_sha256"] == manifest["ciphertext_sha256"],
        "epoch 260 holding recheck differs from the authenticated recovery and exact park"
    );
    Ok(custody)
}

fn retained_holding(custody: &Value) -> Result<()> {
    let expected = &custody["retained_key"];
    let path = Path::new(PARK_KEY);
    let mut file = open_regular(path)?;
    let before = file.metadata()?;
    ensure!(
        expected["path"] == PARK_KEY && before.uid() == 0 && before.mode() & 0o7777 == 0o400
            && before.len() == 65 && expected["identity"]["length"] == before.len()
            && expected["identity"]["device"] == before.dev()
            && expected["identity"]["inode"] == before.ino()
            && expected["sha256"] == digest(&mut file)?
            && identity(&file.metadata()?) == identity(&before)
            && identity(&path.symlink_metadata()?) == identity(&before),
        "epoch 260 retained decryption key changed"
    );
    Ok(())
}

fn park_unit(proof: &Value) -> Result<&'static str> {
    match proof["launch"]["path"].as_str() {
        Some(PARK_LAUNCH) => Ok(PARK_UNIT),
        Some(RETRY_LAUNCH) => Ok(RETRY_UNIT),
        _ => anyhow::bail!("foreign epoch 260 custody launch"),
    }
}

fn park_drained(proof: &Value) -> Result<()> {
    let unit = park_unit(proof)?;
    terminal_unit(unit)?;
    ensure!(
        !Path::new("/sys/fs/cgroup/system.slice").join(unit).try_exists()?,
        "epoch 260 park still has a cgroup"
    );
    let original = &proof["park_terminal"];
    let invocation = original["INVOCATION_ID"].as_str().context("park invocation")?;
    let output = Command::new("/usr/bin/journalctl").args([
        "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        &format!("UNIT={unit}"), &format!("INVOCATION_ID={invocation}"),
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
    ]).output()?;
    ensure!(output.status.success(), "epoch 260 custody PID1 exit lookup failed");
    let actual: Value = serde_json::from_slice(&output.stdout)?;
    ensure!(
        original["__CURSOR"].as_str().is_some() && actual["__CURSOR"] == original["__CURSOR"],
        "epoch 260 custody PID1 exit changed"
    );
    Ok(())
}

pub(super) fn run(apply: bool, held: bool, self_sha: &str, proof_path: &Path, metadata_sha: &str) -> Result<()> {
    let (state, receipts, prefix) = if held {
        (HELD_STATE, HOLDING_RECEIPTS, "bootstrap260-recheck-")
    } else {
        (STATE, STATE, "generation-recheck-")
    };
    let state = Path::new(state);
    let meta = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state && meta.is_dir() && meta.uid() == 0 && meta.mode() & 0o077 == 0
            && proof_path.parent() == Some(Path::new(receipts))
            && proof_path.file_name().and_then(|name| name.to_str()).is_some_and(|name|
                name.starts_with(prefix) && name.ends_with(".json")),
        "unsafe epoch 260 bootstrap retirement receipts directory"
    );
    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let restore: Value = read_bound(Path::new(RESTORE.0), RESTORE.1, JSON_LIMIT)?;
    let name = format!("111887310/hourly/{NAME}");
    let uri = format!("gs://mainnet-beta-ledger-europe-fr2/{name}#{GENERATION}");
    let cache = Path::new(CACHE);
    let path = cache.join(NAME);
    ensure!(
        proof["snapshot_sha256"] == SHA
            && restore["versioned_uri"] == uri
            && restore["generation"] == GENERATION
            && restore["snapshot_slot"] == 112_316_757
            && restore["destination"] == json!(path)
            && restore["file"]["size"] == SIZE
            && restore["file"]["sha256"] == SHA
            && restore["file"]["crc32c_base64"] == "qHQB1g=="
            && restore["file"]["md5_base64"] == "W/thl4rRRd22+BnPn5jUwA==",
        "epoch 260 bootstrap differs from its original pinned generation"
    );
    let holding = if held {
        Some(held_proof(&proof, &uri)?)
    } else {
        let object = &proof["object"];
        ensure!(
            proof["schema"] == "foundation-epoch260-consumed-bootstrap-generation-recheck-v1"
                && object["bucket"] == "mainnet-beta-ledger-europe-fr2"
                && object["name"] == name
                && object["generation"] == GENERATION.to_string()
                && object["size"] == SIZE
                && object["crc32c_hash"] == restore["file"]["crc32c_base64"]
                && object["md5_hash"] == restore["file"]["md5_base64"],
            "epoch 260 bootstrap differs from the authenticated GCS generation"
        );
        None
    };
    let terminal: Value = read_bound(Path::new(TERMINAL.0), TERMINAL.1, JSON_LIMIT)?;
    let local: Value = read_bound(Path::new(LOCAL.0), LOCAL.1, JSON_LIMIT)?;
    let published: Value = read_bound(Path::new(PUBLISHED.0), PUBLISHED.1, JSON_LIMIT)?;
    let archive = &terminal["archive"];
    let archive_path = Path::new(ARCHIVE);
    ensure!(
        terminal["state"] == "local-cohort-committed" && terminal["epoch"] == 260
            && terminal["unit"] == PRODUCER && terminal["invocation_id"] == INVOCATION
            && archive["path"] == ARCHIVE
            && local_verification_matches(&local, archive_path, 112_320_000, 112_751_999)
            && published["schema"] == "jetstreamer-horizon-r2-receipt-v1"
            && published["epoch"] == 260
            && published["archive_sha256"] == archive["sha256"]
            && published["archive_length"] == archive["identity"]["length"]
            && published["remote_sha256_readback"] == true,
        "epoch 260 lacks verified retained output from the exact producer"
    );
    let exit = Command::new("/usr/bin/journalctl")
        .args([
            "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
            &format!("UNIT={PRODUCER}"), &format!("INVOCATION_ID={INVOCATION}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ])
        .output()?;
    ensure!(exit.status.success(), "epoch 260 original PID1 exit lookup failed");
    let exit: Value = serde_json::from_slice(&exit.stdout)?;
    ensure!(
        exit["__CURSOR"] == terminal["terminal_journal_cursor"],
        "epoch 260 original PID1 exit changed"
    );
    let retained = || {
        if let Some(custody) = &holding {
            retained_holding(custody)?;
        }
        retained_archive_matches(archive, archive_path)
    };
    retained()?;
    let observe = || -> Result<(Value, Value)> {
        terminal_unit(PRODUCER)?;
        terminal_unit(TIMER)?;
        terminal_unit(COPY)?;
        guard_drained()?;
        if held {
            park_drained(&proof)?;
        }
        assert_no_nested_mount(&path)?;
        let report = no_readers(cache, &path, &[])?;
        Ok((report["scheduled"].clone(), report["processes"].clone()))
    };
    let mut context = json!({"source":path,"source_sha256":SHA,"generation":proof["object"],
        "restore_sha256":RESTORE.1,"retained_terminal_sha256":TERMINAL.1,
        "retained_full_and_plugin_sha256":LOCAL.1,"published_receipt_sha256":PUBLISHED.1,
        "tool_sha256":self_sha});
    if held {
        context.as_object_mut().context("retirement scope")?.remove("generation");
        context["authenticated_holding"] = proof["custody"].clone();
    }
    let scope = BoundCache {apply, state, path: &path, size: SIZE, owner: 1000, sha: SHA,
        restore: &restore, proof: &proof, metadata_sha, context};
    if held {
        evict_held_cache(scope, observe, retained)
    } else {
        evict_cache(scope, observe, retained)
    }
}
