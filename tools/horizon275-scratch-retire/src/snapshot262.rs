//! Retire the reproducible bootstrap after the original epoch 262 replay drains.

use super::{snapshot296::evict_cache, *};

const CACHE: &str = "/home/ubuntu/.jetstreamer-private/epoch262-stock-bootstrap";
const NAME: &str = "snapshot-113182967-39EumnbfaaQdkf2ZMjL1uvVR9T9HcmE1RUP1xeCfpXVU.tar.zst";
const STATE: &str = "/var/lib/jetstreamer/horizon262-consumed-bootstrap-retirement-v1";
const PRODUCER: &str = "horizon-qualify-262-singleton-v1.service";
const TIMER: &str = "horizon-262-singleton-protective-v1.timer";
const GUARD: &str = "horizon-262-singleton-protective-v1.service";
const INVOCATION: &str = "de99f16b104046929862a90e77fd1d8f";
const RETAINED: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-262-singleton-v1/output/epoch-262.jet";
const SIZE: u64 = 15_858_223_025;
const GENERATION: u64 = 1_640_768_983_113_907;
const SHA: &str = "2f54e3ca459503fd903e037e1d3f073e672f870a6525633c1629147f7bb584b2";
const RESTORE_SHA: &str = "686f7a287e73fd5e6cb386f8a9fd4f7e1e346f30f35d05ebf0799c115d5e6d36";
const TERMINAL_SHA: &str = "210ff7eadffdb1a5b396a5dd6f6ac09f6c91ee8f1f917d4edb2e70966ada974b";
const LOCAL: &str = "/var/lib/jetstreamer/horizon262-current-reader-delivery-v1/playback/epoch-262-3533233-1795904132918582263/local-acceptance.json";
const LOCAL_SHA: &str = "41fe2a7fd4333f6d61c3b7366091c7eb01dd6ff27009831a96f486984032e8a7";

pub(super) fn local_verification_matches(local: &Value, archive: &Path, first: u64, last: u64) -> bool {
    let report = &local["local_playback"]["report"];
    local["schema"] == "horizon-current-reader-local-acceptance-v1"
        && local["full_exit_code"] == 0
        && local["full_invocation"][0] == json!(archive)
        && local["local_playback"]["process_exit_code"] == 0
        && report["expected_first_slot"] == first
        && report["expected_last_slot"] == last
        && report["full_epoch_verified"] == true
        && report["source"] == json!(archive.parent())
}

pub(super) fn retained_archive_matches(archive: &Value, path: &Path) -> Result<()> {
    let expected = &archive["identity"];
    let meta = open_regular(path)?.metadata()?;
    let name = path.file_name().and_then(|name| name.to_str()).context("archive filename")?;
    let sha = archive["sha256"].as_str().context("missing archive SHA-256")?;
    ensure!(
        expected["device"] == meta.dev()
            && expected["inode"] == meta.ino()
            && expected["length"] == meta.len()
            && expected["modified_seconds"] == meta.mtime()
            && expected["modified_nanoseconds"] == meta.mtime_nsec()
            && expected["changed_seconds"] == meta.ctime()
            && expected["changed_nanoseconds"] == meta.ctime_nsec()
            && meta.nlink() == 1
            && fs::read(path.with_extension("jet.sha256"))? == format!("{sha}  {name}\n").into_bytes(),
        "verified local archive or sidecar changed: {}", path.display()
    );
    Ok(())
}

fn closed_producer_references(cache: &Path, path: &Path) -> Result<(Value, Value)> {
    let fragment = PathBuf::from(format!("/run/systemd/system/{PRODUCER}"));
    let sealed = PathBuf::from(
        "/var/lib/jetstreamer/horizon262-full-profile-v1/horizon-qualify-262-singleton-v1.service",
    );
    let fields = Command::new("/usr/bin/systemctl")
        .args([
            "show", PRODUCER, "-p",
            "FragmentPath,DropInPaths,UnitFileState,Restart,NRestarts,RequiredBy,WantedBy,Triggers,TriggeredBy,InvocationID,Result",
        ])
        .output()?;
    ensure!(
        fields.status.success(),
        "epoch 262 producer dependency census failed"
    );
    let fields = std::str::from_utf8(&fields.stdout)?;
    for expected in [
        "DropInPaths=",
        "UnitFileState=linked-runtime",
        "Restart=no",
        "NRestarts=0",
        "RequiredBy=",
        "WantedBy=",
        "Triggers=",
        "TriggeredBy=",
        "InvocationID=",
        "Result=success",
    ] {
        ensure!(
            fields.lines().any(|line| line == expected),
            "epoch 262 producer binding changed: {expected}"
        );
    }
    ensure!(
        fields.lines().any(|line| line
            .strip_prefix("FragmentPath=")
            .is_some_and(|name| Path::new(name) == fragment))
            && fragment.canonicalize()? == sealed
            && digest(&mut open_regular(&sealed)?)?
                == "19db93484098968aa72135f8bb6e0be57724b7ba5b51fc82d1c6027c111b1b07",
        "epoch 262 terminal producer service recipe changed"
    );
    let report = scheduled_census(cache, path)?;
    ensure!(
        report["remaining"]
            == json!([
                {"origin":fragment, "chain":[], "targets":[path],
                 "sha256":"7314ac124f64cf0540435ecebc3db734ba90b0fa4acfd37cb996ec19b4c15a25"},
                {"origin":fragment, "chain":["/var/lib/jetstreamer/horizon262-singleton-manifest-v1/preflight-262-singleton.json"],
                 "targets":[path], "sha256":"7a65e183268fee3c2115b7a482609d5098c75cfc48ca76ee896933560a3bd273"}
            ]),
        "an epoch 262 bootstrap reader other than the exact completed producer is scheduled"
    );
    let consumers = process_references::scan(Path::new("/proc"), path)?;
    ensure!(
        consumers.inspected_processes > 0 && consumers.references.is_empty(),
        "epoch 262 bootstrap still has a live reference"
    );
    Ok((
        json!({"census":report, "original_producer":PRODUCER,
               "restore_required_before_producer_restart":true}),
        json!(consumers),
    ))
}

pub(super) fn run(
    apply: bool,
    self_sha: &str,
    proof_path: &Path,
    metadata_sha: &str,
) -> Result<()> {
    let state = Path::new(STATE);
    let meta = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state
            && meta.is_dir()
            && meta.uid() == 0
            && meta.mode() & 0o077 == 0
            && proof_path == state.join("generation-recheck.json"),
        "unsafe epoch 262 cache retirement receipts directory"
    );
    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let object = &proof["object"];
    let cache = Path::new(CACHE);
    let path = cache.join(NAME);
    let name = format!("113182967/{NAME}");
    let uri = format!("gs://mainnet-beta-ledger-us-ny5/{name}#{GENERATION}");
    let restore: Value = read_bound(&cache.join("restore.json"), RESTORE_SHA, JSON_LIMIT)?;
    ensure!(
        proof["schema"] == "foundation-epoch262-consumed-bootstrap-generation-recheck-v1"
            && proof["snapshot_sha256"] == SHA
            && object["bucket"] == "mainnet-beta-ledger-us-ny5"
            && object["name"] == name
            && object["generation"] == GENERATION.to_string()
            && object["size"] == SIZE
            && object["crc32c_hash"] == "DWP/pQ=="
            && object["md5_hash"] == "Ioeesei/m2n5lkHa+tzBbQ=="
            && object["etag"] == "CLPBluPUiPUCEAE="
            && restore["versioned_uri"] == uri
            && restore["generation"] == GENERATION
            && restore["snapshot_slot"] == 113_182_967
            && restore["destination"] == json!(path)
            && restore["file"]["size"] == SIZE
            && restore["file"]["sha256"] == SHA
            && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"],
        "epoch 262 bootstrap differs from the authenticated GCS generation"
    );
    let terminal: Value = read_bound(
        Path::new(
            "/var/lib/jetstreamer/horizon262-current-reader-delivery-v2/producer-terminal.json",
        ),
        TERMINAL_SHA,
        JSON_LIMIT,
    )?;
    let local: Value = read_bound(Path::new(LOCAL), LOCAL_SHA, JSON_LIMIT)?;
    let archive_path = Path::new(RETAINED);
    ensure!(
        terminal["state"] == "local-cohort-committed"
            && terminal["epoch"] == 262
            && terminal["unit"] == PRODUCER
            && terminal["invocation_id"] == INVOCATION
            && terminal["archive"]["path"] == RETAINED
            && local_verification_matches(&local, archive_path, 113_184_000, 113_615_999),
        "the exact epoch 262 archive lacks local full and plugin verification"
    );
    let exit = Command::new("/usr/bin/journalctl")
        .args([
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={PRODUCER}"),
            &format!("INVOCATION_ID={INVOCATION}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ])
        .output()?;
    ensure!(
        exit.status.success(),
        "epoch 262 original PID1 exit lookup failed"
    );
    let exit: Value = serde_json::from_slice(&exit.stdout)?;
    ensure!(
        exit["__CURSOR"] == terminal["terminal_journal_cursor"],
        "epoch 262 original PID1 exit changed"
    );
    let retained = || retained_archive_matches(&terminal["archive"], archive_path);
    retained()?;
    let observe = || -> Result<(Value, Value)> {
        terminal_unit(PRODUCER)?;
        terminal_unit(TIMER)?;
        ensure!(
            !Path::new("/sys/fs/cgroup/system.slice")
                .join(PRODUCER)
                .exists()
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(GUARD)
                    .exists(),
            "epoch 262 producer or original guard has a cgroup"
        );
        assert_no_nested_mount(&path)?;
        closed_producer_references(cache, &path)
    };
    evict_cache(
        snapshot296::BoundCache {
            apply,
            state,
            path: &path,
            size: SIZE,
            owner: 0,
            sha: SHA,
            restore: &restore,
            proof: &proof,
            metadata_sha,
            context: json!({"source": path, "source_sha256": SHA, "generation": object,
                "restore_sha256": RESTORE_SHA, "retained_terminal_sha256": TERMINAL_SHA,
                "retained_full_and_plugin_sha256": LOCAL_SHA, "tool_sha256": self_sha}),
        },
        observe,
        retained,
    )
}
