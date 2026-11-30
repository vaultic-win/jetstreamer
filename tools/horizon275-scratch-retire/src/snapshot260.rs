//! Retire the consumed epoch 260 bootstrap after the pinned generation is rechecked.
use super::{
    appendvec292::failed::no_readers,
    snapshot262::{local_verification_matches, retained_archive_matches},
    snapshot296::{BoundCache, evict_cache},
    *,
};

const CACHE: &str = "/home/ubuntu/.jetstreamer-private/epoch260-bootstrap-1640052082141103-v1";
const NAME: &str = "snapshot-112316757-7bFgHyuoXhyvqhxdZ9bog5i6MrQanLNakePzbmhCLivi.tar.zst";
const STATE: &str = "/var/lib/jetstreamer/horizon260-consumed-bootstrap-retirement-v1";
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

pub(super) fn run(apply: bool, self_sha: &str, proof_path: &Path, metadata_sha: &str) -> Result<()> {
    let state = Path::new(STATE);
    let meta = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state && meta.is_dir() && meta.uid() == 0 && meta.mode() & 0o077 == 0
            && proof_path.parent() == Some(state)
            && proof_path.file_name().and_then(|name| name.to_str()).is_some_and(|name|
                name.starts_with("generation-recheck-") && name.ends_with(".json")),
        "unsafe epoch 260 bootstrap retirement receipts directory"
    );
    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let restore: Value = read_bound(Path::new(RESTORE.0), RESTORE.1, JSON_LIMIT)?;
    let object = &proof["object"];
    let name = format!("111887310/hourly/{NAME}");
    let uri = format!("gs://mainnet-beta-ledger-europe-fr2/{name}#{GENERATION}");
    let cache = Path::new(CACHE);
    let path = cache.join(NAME);
    ensure!(
        proof["schema"] == "foundation-epoch260-consumed-bootstrap-generation-recheck-v1"
            && proof["snapshot_sha256"] == SHA
            && object["bucket"] == "mainnet-beta-ledger-europe-fr2"
            && object["name"] == name
            && object["generation"] == GENERATION.to_string()
            && object["size"] == SIZE
            && object["crc32c_hash"] == "qHQB1g=="
            && object["md5_hash"] == "W/thl4rRRd22+BnPn5jUwA=="
            && restore["versioned_uri"] == uri
            && restore["generation"] == GENERATION
            && restore["snapshot_slot"] == 112_316_757
            && restore["destination"] == json!(path)
            && restore["file"]["size"] == SIZE
            && restore["file"]["sha256"] == SHA
            && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"],
        "epoch 260 bootstrap differs from the authenticated GCS generation"
    );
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
    let retained = || retained_archive_matches(archive, archive_path);
    retained()?;
    let observe = || -> Result<(Value, Value)> {
        terminal_unit(PRODUCER)?;
        terminal_unit(TIMER)?;
        terminal_unit(COPY)?;
        guard_drained()?;
        assert_no_nested_mount(&path)?;
        let report = no_readers(cache, &path, &[])?;
        Ok((report["scheduled"].clone(), report["processes"].clone()))
    };
    evict_cache(
        BoundCache {
            apply, state, path: &path, size: SIZE, owner: 1000, sha: SHA,
            restore: &restore, proof: &proof, metadata_sha,
            context: json!({"source":path,"source_sha256":SHA,"generation":object,
                "restore_sha256":RESTORE.1,"retained_terminal_sha256":TERMINAL.1,
                "retained_full_and_plugin_sha256":LOCAL.1,"published_receipt_sha256":PUBLISHED.1,
                "tool_sha256":self_sha}),
        },
        observe,
        retained,
    )
}
