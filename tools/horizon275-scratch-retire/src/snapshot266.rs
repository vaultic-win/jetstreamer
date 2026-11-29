//! Retire reproducible GCS intakes after their private epoch 266 replays close.

use super::{
    appendvec292::failed::{StoppedReference, no_readers},
    snapshot296::{BoundCache, evict_cache, stamp},
    *,
};

const STATE: &str = "/var/lib/jetstreamer/horizon266-bootstrap-114910768-retirement-v1";
const CACHE: &str = "/home/ubuntu/.jetstreamer-private/epoch266-predecessor-intake-v1";
const NAME: &str = "snapshot-114910768-HnePfSpTtWaPDFx9RrPeuamDZREhoUXa7xpK6fbtPGyK.tar.zst";
const SIZE: u64 = 16_826_334_350;
const GENERATION: u64 = 1_641_767_242_524_970;
const SHA: &str = "c3bfdbf63b7941a9c111a668bc03f71b197203eb52a45c9ea39e94797272babb";
const INTAKE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-predecessor-intake-stage-v1/custody.json",
    "afd03e2258229848a2878f1c2ff75b424ebf810b79fec65788c75ac5111a5959",
);
const RESTORE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-predecessor-intake-stage-v1/gcs-restore.json",
    "28eda0c04e4214768674b1f9966a9fae6d7a4f783ddf399806275982a3755439",
);
const SEAM: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-boundary-account-proof-runtime-v1/private-seam.json",
    "4abaa6a0a424ba2befb221dde64ed8afc107df66e474c5ca5542007c8507dadd",
);
const DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-original-predecessor-runtime-v1/failed-verification-drain.json",
    "ad2ca2388e3f1febb08a2c81548bba7e7b200bb46b5e4479b7b5f573b7ed5055",
);
const PRODUCER: &str = "horizon-qualify-266-original-predecessor-v1.service";
const TIMER: &str = "horizon-266-original-predecessor-protective-v1.timer";
const GUARD: &str = "horizon-266-original-predecessor-protective-v1.service";
const COLLECTOR: &str = "epoch266-boundary-account-proof-v1.service";

fn checked_archive(value: &Value) -> Result<(PathBuf, Value)> {
    let path = PathBuf::from(value["path"].as_str().context("missing archive path")?);
    let meta = open_regular(&path)?.metadata()?;
    let nanos = |sec, ns| i128::from(sec) * 1_000_000_000 + i128::from(ns);
    let expected = &value["identity"];
    ensure!(
        expected["device"] == meta.dev()
            && expected["inode"] == meta.ino()
            && expected["bytes"] == meta.len()
            && expected["mtime_ns"] == json!(nanos(meta.mtime(), meta.mtime_nsec()))
            && expected["ctime_ns"] == json!(nanos(meta.ctime(), meta.ctime_nsec())),
        "retained epoch 266 evidence changed: {}",
        path.display()
    );
    Ok((path, stamp(&meta)))
}

fn drained_guard(guard: &str, expected: &Value) -> Result<()> {
    let feedback = Command::new("/usr/bin/systemctl")
        .args(["show", guard, "-p", "Id,ActiveState,SubState,Result,InvocationID,MainPID,ControlPID,ControlGroup,Job,Restart,TriggeredBy"])
        .output()?;
    ensure!(
        feedback.status.success(),
        "could not inspect the recorded epoch 266 guard"
    );
    let status = std::str::from_utf8(&feedback.stdout)?;
    for (key, fixed) in [
        ("Id", guard),
        ("ActiveState", "failed"),
        ("SubState", "failed"),
        ("Result", "exit-code"),
        ("MainPID", "0"),
        ("ControlPID", "0"),
        ("ControlGroup", ""),
        ("Job", ""),
        ("Restart", "no"),
        ("TriggeredBy", ""),
    ] {
        ensure!(
            status.lines().any(|line| line == format!("{key}={fixed}")),
            "epoch 266 guard does not bind the drained {key} state"
        );
        if matches!(key, "ActiveState" | "Result" | "MainPID" | "ControlPID" | "ControlGroup" | "Job")
            || expected.get(key).is_some()
        {
            ensure!(
                expected[key] == fixed,
                "epoch 266 guard differs from its drain evidence"
            );
        }
    }
    let invocation = expected["InvocationID"]
        .as_str()
        .context("missing drained guard invocation")?;
    ensure!(
        invocation.len() == 32
            && invocation.bytes().all(|byte| byte.is_ascii_hexdigit())
            && status
                .lines()
                .any(|line| line == format!("InvocationID={invocation}"))
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(guard)
                .try_exists()?,
        "epoch 266 guard invocation changed or still owns a cgroup"
    );
    Ok(())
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
            && proof_path.parent() == Some(state)
            && proof_path
                .file_name()
                .and_then(|name| name.to_str())
                .is_some_and(
                    |name| name.starts_with("generation-recheck-") && name.ends_with(".json")
                ),
        "unsafe epoch 266 retirement evidence paths"
    );
    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let object = value(&proof["metadata"])?;
    let path = Path::new(CACHE).join(NAME);
    let name = format!("114910768/{NAME}");
    let uri = format!("gs://mainnet-beta-ledger-us-ny5/{name}#{GENERATION}");
    let restore: Value = read_bound(Path::new(RESTORE.0), RESTORE.1, JSON_LIMIT)?;
    let custody: Value = read_bound(Path::new(INTAKE.0), INTAKE.1, JSON_LIMIT)?;
    ensure!(
        proof["schema"] == "foundation-epoch266-bootstrap-114910768-generation-recheck-v1"
            && proof["snapshot_sha256"] == SHA
            && object["bucket"] == "mainnet-beta-ledger-us-ny5"
            && object["name"] == name
            && object["generation"] == GENERATION.to_string()
            && object["storage_url"] == uri
            && object["size"] == SIZE
            && object["crc32c_hash"] == "i85Rcw=="
            && object["md5_hash"] == "frRtvWbKEzOW/onIQa3MeQ=="
            && object["etag"] == "CKrSrcrbpfUCEAE="
            && restore["versioned_uri"] == uri
            && restore["destination"] == json!(path)
            && restore["snapshot_slot"] == 114_910_768
            && restore["generation"] == GENERATION
            && restore["file"]["size"] == SIZE
            && restore["file"]["sha256"] == SHA
            && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"]
            && custody["gcs_restore"] == json!({"path":RESTORE.0,"sha256":RESTORE.1})
            && custody["input"]["path"] == json!(path)
            && custody["input"]["sha256"] == SHA
            && custody["input"]["inode"] == restore["file"]["inode"]
            && custody["input"]["device"] == restore["file"]["device"]
            && custody["actual_readonly_projection_verified"] == true,
        "epoch 266 bootstrap differs from the independently restored generation"
    );
    let seam: Value = read_bound(Path::new(SEAM.0), SEAM.1, JSON_LIMIT)?;
    let drain: Value = read_bound(Path::new(DRAIN.0), DRAIN.1, JSON_LIMIT)?;
    let preceding = value(&seam["preceding_witness"])?;
    let following = value(&seam["following_terminal"])?;
    ensure!(
        drain["guard_drained"] == true
            && drain["invocation_id"] == preceding["invocation_id"]
            && preceding["producer_drained"] == true
            && preceding["native_manifest_complete_verified"] == true
            && preceding["terminal_consensus_fields_match"] == true
            && preceding["ordered_frames_excluding_boundary_batch_match"] == true
            && preceding["boundary_pre_account_histories"]["per_account_order_and_content_match"]
                == true
            && following["producer_drained"] == true
            && following["native_manifest_complete_verified"] == true
            && seam["retained_prefix"] == preceding["assembly_prefix"]
            && seam["following_archive"] == following["archive"]
            && seam["covered_slots"] == json!([114_912_000, 114_929_697])
            && seam["publication_authorized"] == false,
        "epoch 266 seam lacks bound drained replay evidence"
    );
    let retained_ref: Binding = serde_json::from_value(seam["retained_prefix"].clone())?;
    let mut retained = open_regular(&retained_ref.path)?;
    let retained_stamp = stamp(&retained.metadata()?);
    ensure!(
        digest(&mut retained)? == retained_ref.sha256,
        "retained prefix SHA-256 differs"
    );
    let archives = [
        checked_archive(&preceding["archive"])?,
        checked_archive(&preceding["segment_manifest"])?,
        checked_archive(&following["archive"])?,
        checked_archive(&following["segment_manifest"])?,
        (retained_ref.path, retained_stamp),
    ];
    let archive_state = || -> Result<()> {
        for (path, expected) in &archives {
            ensure!(
                stamp(&open_regular(path)?.metadata()?) == *expected,
                "retained input changed: {}",
                path.display()
            );
        }
        Ok(())
    };
    archive_state()?;
    let observe = || -> Result<(Value, Value)> {
        for unit in [PRODUCER, TIMER, COLLECTOR] {
            terminal_unit(unit)?;
        }
        drained_guard(GUARD, &drain["guard_after"])?;
        assert_no_nested_mount(&path)?;
        let report = no_readers(Path::new(CACHE), &path, &[])?;
        Ok((report["scheduled"].clone(), report["processes"].clone()))
    };
    evict_cache(
        BoundCache {
            apply,
            state,
            path: &path,
            size: SIZE,
            owner: 0,
            sha: SHA,
            restore: &restore,
            proof: &proof,
            metadata_sha,
            context: json!({"source":path,"source_sha256":SHA,"seam_sha256":SEAM.1,
            "drain_sha256":DRAIN.1,"restore_sha256":RESTORE.1,"tool_sha256":self_sha,"generation":object}),
        },
        observe,
        archive_state,
    )
}

pub(super) fn retire_overlap(
    apply: bool,
    self_sha: &str,
    proof_path: &Path,
    metadata_sha: &str,
) -> Result<()> {
    const SLOT: u64 = 114_923_430;
    const SIZE: u64 = 15_477_812_146;
    const GENERATION: u64 = 1_641_767_192_954_871;
    const SHA: &str = "2eb5ef470f76a742907165d6c72d4e543c513294dc3ca6200fa3d560705fd023";
    const HASH: &str = "CerCifViM5MVzUYPWQm4jRk5zt1dHdFciiR7jrzSjyPj";
    const CACHE: &str = "/var/lib/jetstreamer/horizon266-checkpoint-114923430-stage-v1";
    const STATE: &str = "/var/lib/jetstreamer/horizon266-bootstrap-114923430-retirement-v1";
    const INTAKE_SHA: &str = "8e9029573fe834d9ed22feb8a2fa7e800bbd33a6ed2f83d2da0e8b28c40ee0b7";
    const RESTORE_SHA: &str = "5af08900903b413e243d3a2d236cc4b2be63d13b3eb00a418adf0be796876644";
    const DRAIN: (&str, &str) = (
        "/var/lib/jetstreamer/horizon266-hourly-overlap-114929697-runtime-v1/terminal.json",
        "f212852add14ad5161588619551d3c64b879dc5e763808b14e4ed6d1174769ca",
    );
    const PRODUCER: &str = "horizon-qualify-266-hourly-overlap-114929697-v1.service";
    const TIMER: &str = "horizon-266-hourly-overlap-114929697-protective-v1.timer";
    const GUARD: &str = "horizon-266-hourly-overlap-114929697-protective-v1.service";
    const NAME: &str = "snapshot-114923430-CerCifViM5MVzUYPWQm4jRk5zt1dHdFciiR7jrzSjyPj.tar.zst";

    let state = Path::new(STATE);
    let state_meta = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state
            && state_meta.is_dir() && state_meta.uid() == 0 && state_meta.mode() & 0o077 == 0
            && proof_path.parent() == Some(state)
            && proof_path.file_name().and_then(|name| name.to_str())
                .is_some_and(|name| name.starts_with("generation-recheck-") && name.ends_with(".json")),
        "unsafe epoch 266 overlap retirement evidence paths"
    );
    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let object = value(&proof["metadata"])?;
    let cache = Path::new(CACHE);
    let path = cache.join("payload").join(NAME);
    let name = format!("114910768/hourly/{NAME}");
    let uri = format!("gs://mainnet-beta-ledger-us-ny5/{name}#{GENERATION}");
    let restore: Value = read_bound(&state.join("gcs-restore.json"), RESTORE_SHA, JSON_LIMIT)?;
    let intake: Value = read_bound(&cache.join("sealed-input.json"), INTAKE_SHA, JSON_LIMIT)?;
    ensure!(
        proof["schema"] == "foundation-epoch266-bootstrap-114923430-generation-recheck-v1"
            && proof["snapshot_sha256"] == SHA
            && object["bucket"] == "mainnet-beta-ledger-us-ny5"
            && object["name"] == name && object["generation"] == GENERATION.to_string()
            && object["storage_url"] == uri && object["size"] == SIZE
            && object["crc32c_hash"] == "7paorw==" && object["md5_hash"] == "x/QdCzH1xPqfMt4c+4xJRg=="
            && object["etag"] == "CPeP3LLbpfUCEAE="
            && restore["versioned_uri"] == uri && restore["generation"] == GENERATION
            && restore["snapshot_slot"] == SLOT && restore["file"]["size"] == SIZE
            && restore["file"]["sha256"] == SHA && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"]
            && intake["schema"] == "foundation-epoch266-checkpoint-sealed-input-v1"
            && intake["slot"] == SLOT && intake["generation"] == GENERATION
            && intake["download"]["sha256"] == RESTORE_SHA
            && intake["snapshot"]["path"] == json!(path) && intake["snapshot"]["sha256"] == SHA
            && intake["snapshot"]["identity"]["device"] == restore["file"]["device"]
            && intake["snapshot"]["identity"]["inode"] == restore["file"]["inode"],
        "epoch 266 overlap bootstrap differs from its authenticated generation"
    );

    let seam: Value = read_bound(Path::new(SEAM.0), SEAM.1, JSON_LIMIT)?;
    let drain: Value = read_bound(Path::new(DRAIN.0), DRAIN.1, JSON_LIMIT)?;
    let following = value(&seam["following_terminal"])?;
    ensure!(
        drain["schema"] == "foundation-epoch266-private-overlap-drain-v1"
            && drain["guard_drained"] == true && drain["state"] == "local-segment-committed"
            && drain["unit"] == PRODUCER && drain["timer_after"]["Id"] == TIMER
            && drain["native_terminal"] == seam["following_terminal"]
            && drain["invocation_id"] == following["producer_invocation"]
            && following["producer_drained"] == true && following["native_manifest_complete_verified"] == true
            && following["bootstrap_checkpoint"]["slot"] == SLOT
            && following["bootstrap_checkpoint"]["accounts_hash"] == HASH
            && following["terminal_checkpoint"]["slot"] == 114_929_697
            && seam["following_archive"] == following["archive"]
            && seam["covered_slots"] == json!([114_912_000, 114_929_697])
            && seam["publication_authorized"] == false,
        "epoch 266 overlap lacks matched drained replay and seam evidence"
    );
    let archives = [checked_archive(&following["archive"])?, checked_archive(&following["segment_manifest"])?];
    let archive_state = || -> Result<()> {
        for (path, expected) in &archives {
            ensure!(
                stamp(&open_regular(path)?.metadata()?) == *expected,
                "retained input changed: {}", path.display()
            );
        }
        Ok(())
    };
    archive_state()?;
    let observe = || -> Result<(Value, Value)> {
        terminal_unit(PRODUCER)?;
        terminal_unit(TIMER)?;
        drained_guard(GUARD, &drain["guard_after"])?;
        assert_no_nested_mount(&path)?;
        let report = no_readers(cache, &path, &[])?;
        Ok((report["scheduled"].clone(), report["processes"].clone()))
    };
    evict_cache(
        BoundCache {
            apply, state, path: &path, size: SIZE, owner: 0, sha: SHA, restore: &restore,
            proof: &proof, metadata_sha,
            context: json!({"source":path,"source_sha256":SHA,"seam_sha256":SEAM.1,
                "drain_sha256":DRAIN.1,"restore_sha256":RESTORE_SHA,"tool_sha256":self_sha,"generation":object}),
        },
        observe, archive_state,
    )
}

struct WindowCache {
    slot: u64,
    end: u64,
    size: u64,
    generation: u64,
    sha: &'static str,
    accounts: &'static str,
    end_accounts: &'static str,
    name: &'static str,
    crc32c: &'static str,
    md5: &'static str,
    etag: &'static str,
    cache: &'static str,
    state: &'static str,
    intake: (&'static str, &'static str),
    restore: (&'static str, &'static str),
    drain: &'static str,
    terminal: &'static str,
    terminal_digests: Option<(&'static str, &'static str)>,
    producer: &'static str,
    timer: &'static str,
    guard: &'static str,
    invocation: &'static str,
}

const WINDOW: WindowCache = WindowCache {
    slot: 114_929_697,
    end: 114_936_474,
    size: 15_514_070_431,
    generation: 1_641_767_198_731_933,
    sha: "6712b4359e3513c9fd76751e85e2fad23fb73bc55e034dec60bc77ade27c6d10",
    accounts: "BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di",
    end_accounts: "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA",
    name: "snapshot-114929697-BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di.tar.zst",
    crc32c: "exIgJw==",
    md5: "8VhGHIp7ijX7haXULetQ0A==",
    etag: "CJ3dvLXbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-next-114929697-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114929697-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-next-114929697-intake-v2/custody.json",
        "98c28740a2bdb0f707624a07046fa8a316dd37ea225f31770cf410d5fd0b7001",
    ),
    restore: (
        "/var/lib/jetstreamer/horizon266-next-114929697-intake-v2/gcs-restore.json",
        "e6f87aa491d8ffa7ee9ed9eee7a031cf705cd52dea97f8b619f0526e28800ca6",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114929698-114936474-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-terminal-collector-v1/evidence/terminal-evidence.json",
    terminal_digests: Some((
        "ec1433f0a7055e5aff543e988cbf7837317761d9a846a9e41a0498a830c61a24",
        "bfba93cb5a22dc00a3d826c28348dc528e4f14b0e071072fb522630ad2235d54",
    )),
    producer: "horizon-qualify-checkpoint-continuation-266-window-114936474-v1.service",
    timer: "horizon-266-window-114936474-protective-v1.timer",
    guard: "horizon-266-window-114936474-protective-v1.service",
    invocation: "b092a57c368a46a6bb367359b9fd7aae",
};

const SUCCESSOR: WindowCache = WindowCache {
    slot: 114_936_474,
    end: 114_943_135,
    size: 15_568_220_095,
    generation: 1_641_767_207_323_715,
    sha: "95acb06384414d38adb6d576a4de1e4f5233a654521fc0f18b5c1a530af6d444",
    accounts: "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA",
    end_accounts: "6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt",
    name: "snapshot-114936474-GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA.tar.zst",
    crc32c: "6Y4RtQ==",
    md5: "/rST1KqnZcalFjgY/Dz72A==",
    etag: "CMOQybnbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-next-114936474-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114936474-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-next-114936474-intake-v1/custody.json",
        "9d5a46a8e72e3de25c2031c3debe3e0e28ad7fe6d67e2b1d860e0b6479189a3a",
    ),
    restore: (
        "/var/lib/jetstreamer/horizon266-next-114936474-intake-v1/gcs-restore-v424.json",
        "32dacba3f73c90c5e2f3eb3c38815bd935effcdef8499535e506a55b7571a640",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114936475-114943135-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-successor-window-terminal-collector-v1/evidence/terminal-evidence.json",
    terminal_digests: None,
    producer: "horizon-qualify-checkpoint-continuation-266-window-114943135-v1.service",
    timer: "horizon-266-window-114943135-protective-v1.timer",
    guard: "horizon-266-window-114943135-protective-v1.service",
    invocation: "30d5c22c2aeb486f9936264b89c33008",
};

const FOLLOWING: WindowCache = WindowCache {
    slot: 114_943_135,
    end: 114_949_777,
    size: 15_608_791_637,
    generation: 1_641_767_202_392_427,
    sha: "7ea9fcd83d72dc205719ecc683c2394076746505795227bec1312216590d07c2",
    accounts: "6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt",
    end_accounts: "2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd",
    name: "snapshot-114943135-6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt.tar.zst",
    crc32c: "rypupg==",
    md5: "CVazUKA/x1Ts2GJ6bkvrHA==",
    etag: "COuSnLfbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-next-114943135-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114943135-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-next-114943135-intake-v1/custody.json",
        "2e3e0c35c5775bd5efea97e282e5cfccb7b3374c6529646db76e029d8248ff0a",
    ),
    restore: (
        "/var/lib/jetstreamer/horizon266-next-114943135-intake-v1/gcs-restore.json",
        "57435709249eaea881cfc6118bc4932ec992ead749d763f5ed538b751437c8ec",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114943136-114949777-runtime-v2/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-following-window-terminal-collector-v2/evidence/terminal-evidence.json",
    terminal_digests: Some((
        "9f94ec7c857052a5ad5d1772d469851434be066eb98b0631f875c82caa435600",
        "626c55244829ce4bb3cd47d024269f7418be8765e9b35fb5dbec72d0d73f632e",
    )),
    producer: "horizon-qualify-checkpoint-continuation-266-window-114949777-v2.service",
    timer: "horizon-266-window-114949777-protective-v2.timer",
    guard: "horizon-266-window-114949777-protective-v2.service",
    invocation: "668494c0315b4be4b0ca87038ac3b90d",
};

const HOURLY: WindowCache = WindowCache {
    slot: 114_949_777,
    end: 114_955_253,
    size: 15_649_407_168,
    generation: 1_641_767_200_804_610,
    sha: "b55ba753ce5df507099fcb8c5871e198d6e6103e66c9b933b15aba27fbf78e8e",
    accounts: "2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd",
    end_accounts: "CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa",
    name: "snapshot-114949777-2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd.tar.zst",
    crc32c: "eyp7MQ==",
    md5: "fvLt7FWwBlggc3W86H1osw==",
    etag: "CIKeu7bbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114949777-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114949777-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114949778-114955253-static-inputs-v1/custody.json",
        "cfc9225d68a20e6c83e8c2f2b09fcbf3b88c4c6f1a0fd7536efa2ac9bc1b983b",
    ),
    restore: (
        "/var/lib/jetstreamer/horizon266-bootstrap-114949777-retirement-v1/gcs-restore.json",
        "4bb65f31ae31e299aea05b98171b347a22250b531383f42447c744e6493dcac7",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114949778-114955253-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-next-hourly-terminal-collector-v1/evidence/terminal-evidence.json",
    terminal_digests: Some((
        "230c8e53c0000a60da401c556df9228a0d61628f58fbff2101d769215c471959",
        "66db7e069a41c20c117bef85a58c815685178b2faffbdfdd15fafeb8c21d4885",
    )),
    producer: "horizon-qualify-checkpoint-continuation-266-window-114955253-v1.service",
    timer: "horizon-266-window-114955253-protective-v1.timer",
    guard: "horizon-266-window-114955253-protective-v1.service",
    invocation: "43d0badea84e4a57b828bcd109378729",
};

const THROUGH_114961313: WindowCache = WindowCache {
    slot: 114_955_253,
    end: 114_961_313,
    size: 15_684_662_238,
    generation: 1_641_767_205_254_031,
    sha: "eb1d35f9c47154c0f5edfcf8639d17078b5dcd703c257226f623e42873547360",
    accounts: "CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa",
    end_accounts: "DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB",
    name: "snapshot-114955253-CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa.tar.zst",
    crc32c: "r9WrbA==",
    md5: "IDhmAGchQ+XUkDTtzQrRCQ==",
    etag: "CI/nyrjbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114955253-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114955253-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114955254-114961313-static-inputs-v1/custody.json",
        "0f7a2e761150b42b2d229b8b06911e312599f82e88cedd219e931a7dbbd61c26",
    ),
    restore: (
        "/var/lib/jetstreamer/horizon266-bootstrap-114955253-retirement-v1/gcs-restore.json",
        "c00a89dc8b423e8caf36a566dd96c0ede5f5f1ecfeb688e1d0cedd48abe9f3cc",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114955254-114961313-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114961313-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: Some((
        "0c155c8a84efe5d82d5ec9beaff393b1ddbc06303fa35b19fb5f3c673caf8f47",
        "5c165b138e64b5b651896b27d18389a679ce1b68c8e01b31ca1228bb311859c1",
    )),
    producer: "horizon-qualify-checkpoint-continuation-266-window-114961313-v1.service",
    timer: "horizon-266-window-114961313-protective-v1.timer",
    guard: "horizon-266-window-114961313-protective-v1.service",
    invocation: "4fd84585538e4e1aa643b73b0b574be9",
};

const THROUGH_114966869: WindowCache = WindowCache {
    slot: 114_961_313,
    end: 114_966_869,
    size: 15_708_689_022,
    generation: 1_641_767_203_640_998,
    sha: "9e871daa0dfe55aa6b0b74dbd8142cd71ac94d7244ac86d14c01caca9c8dd800",
    accounts: "DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB",
    end_accounts: "HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d",
    name: "snapshot-114961313-DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB.tar.zst",
    crc32c: "qGbshA==",
    md5: "E8tjbMYS1GiDR17Ob0Wf7A==",
    etag: "CKat6LfbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114961313-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114961313-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114961314-114966869-static-inputs-v1/custody.json",
        "086934ca89edf6cfb0908b98afc849c120afaa77545901c2bac27ece82b39a84",
    ),
    restore: (
        "/home/ubuntu/.jetstreamer-private/epoch266-114961313-intake-v1/gcs-restore.json",
        "a4de99e54877df4d703bfb9048c75736fe795154dc126748dc7712e21c883df0",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114961314-114966869-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114966869-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: None,
    producer: "horizon-qualify-checkpoint-continuation-266-window-114966869-v1.service",
    timer: "horizon-266-window-114966869-protective-v1.timer",
    guard: "horizon-266-window-114966869-protective-v1.service",
    invocation: "2d4a37604c694c1fa301efee59c8d3e6",
};

const THROUGH_114971743: WindowCache = WindowCache {
    slot: 114_966_869,
    end: 114_971_743,
    size: 15_758_365_841,
    generation: 1_641_767_217_378_506,
    sha: "02ed73f3cd963a3b1e15fc2aa5df4427e63c03d10013512ce1ab543a21fb0299",
    accounts: "HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d",
    end_accounts: "7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU",
    name: "snapshot-114966869-HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d.tar.zst",
    crc32c: "OI1U8g==",
    md5: "cIqpJSZuNmfIiYKxLSwckQ==",
    etag: "CMrprr7bpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114966869-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114966869-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114966870-114971743-static-inputs-v1/custody.json",
        "6d730a84664d5a55fdfd048225e14db97010f032fbb38349a574f7a3d142d63d",
    ),
    restore: (
        "/home/ubuntu/.jetstreamer-private/epoch266-114966869-intake-v1/gcs-restore.json",
        "73b811c059add8afe28ce67bde8aa8c990cee000304d271f7e808c1b3eca2c48",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114966870-114971743-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114971743-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: None,
    producer: "horizon-qualify-checkpoint-continuation-266-window-114971743-v1.service",
    timer: "horizon-266-window-114971743-protective-v1.timer",
    guard: "horizon-266-window-114971743-protective-v1.service",
    invocation: "a438e6f29a764d66ae0eb8de2535fe25",
};

const THROUGH_114977106: WindowCache = WindowCache {
    slot: 114_971_743,
    end: 114_977_106,
    size: 15_769_535_089,
    generation: 1_641_767_208_210_212,
    sha: "ae83b82249930aed5c29e3d6af3b0094ba70d42987a13e567d86855859aa3803",
    accounts: "7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU",
    end_accounts: "AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU",
    name: "snapshot-114971743-7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU.tar.zst",
    crc32c: "+WTUMw==",
    md5: "mWu612zKgK/7uCKUVf7E5g==",
    etag: "CKSe/7nbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114971743-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114971743-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114971744-114977106-static-inputs-v1/custody.json",
        "56394d9b043c42e685616d7eddf7d61138c1c7eb546e396a8f0699771b89736f",
    ),
    restore: (
        "/home/ubuntu/.jetstreamer-private/epoch266-114971743-intake-v1/gcs-restore.json",
        "002c57578cd5098c535e77d599e12d220d52f29123d46f948727ed0a6ca30263",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114971744-114977106-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114977106-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: None,
    producer: "horizon-qualify-checkpoint-continuation-266-window-114977106-v1.service",
    timer: "horizon-266-window-114977106-protective-v1.timer",
    guard: "horizon-266-window-114977106-protective-v1.service",
    invocation: "e2bcd8f434dd4b9db4eed0af249d4c3e",
};

const THROUGH_114982600: WindowCache = WindowCache {
    slot: 114_977_106,
    end: 114_982_600,
    size: 15_803_588_060,
    generation: 1_641_767_208_933_713,
    sha: "205d4c9adebee255e2e82b67ca3e5ff5347c18c5896aa01e8c723769a599c988",
    accounts: "AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU",
    end_accounts: "98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T",
    name: "snapshot-114977106-AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU.tar.zst",
    crc32c: "rFaZCg==",
    md5: "VmPToTMr0iDr03m1T25I5Q==",
    etag: "CNGyq7rbpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114977106-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114977106-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114977107-114982600-static-inputs-v1/custody.json",
        "55ed1aade63355cfc7bc9bd2945b422e995f642bd8fd0d6de1e17569184ab1dd",
    ),
    restore: (
        "/home/ubuntu/.jetstreamer-private/epoch266-114977106-intake-v1/gcs-restore.json",
        "69776d4147af73f7cd12ca336a55a45630d5eb2c4295935ce6d7d1052474f83e",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114977107-114982600-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114982600-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: None,
    producer: "horizon-qualify-checkpoint-continuation-266-window-114982600-v1.service",
    timer: "horizon-266-window-114982600-protective-v1.timer",
    guard: "horizon-266-window-114982600-protective-v1.service",
    invocation: "2ba0e0eca3bc460aa03142e2403ee432",
};

const THROUGH_114988960: WindowCache = WindowCache {
    slot: 114_982_600,
    end: 114_988_960,
    size: 15_842_297_251,
    generation: 1_641_767_214_660_434,
    sha: "61a52a5ddf37c40aa826f0c2d32df9baf4d4d883be56bc94770188b99c114716",
    accounts: "98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T",
    end_accounts: "D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ",
    name: "snapshot-114982600-98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T.tar.zst",
    crc32c: "TSrH9w==",
    md5: "UcLJyvbG5YnIu0uOxXNpBw==",
    etag: "CNL2iL3bpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114982600-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114982600-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114982601-114988960-static-inputs-v1/custody.json",
        "87b8dfe4f00a887db695222f3769bb136f6032c4e2212c95fe3c96de3326a02c",
    ),
    restore: (
        "/home/ubuntu/.jetstreamer-private/epoch266-114982600-intake-v1/gcs-restore.json",
        "94aa0228fe325159fd53b84aad1c65ecc89fd03c475b6f259653974223a0e9c3",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114982601-114988960-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114988960-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: None,
    producer: "horizon-qualify-checkpoint-continuation-266-window-114988960-v1.service",
    timer: "horizon-266-window-114988960-protective-v1.timer",
    guard: "horizon-266-window-114988960-protective-v1.service",
    invocation: "338fe2f129364577983017806c0c84ec",
};

const THROUGH_114995346: WindowCache = WindowCache {
    slot: 114_988_960,
    end: 114_995_346,
    size: 15_874_347_369,
    generation: 1_641_767_218_592_431,
    sha: "f86d64d3ec95a25ae5b138c789eb54f85c46306abc78ac013c6edf30054bcd0e",
    accounts: "D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ",
    end_accounts: "2MfRz5YBXrBQweAQxe6jRG3hxwdgiToAvTJCiMJ8ecYC",
    name: "snapshot-114988960-D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ.tar.zst",
    crc32c: "KxmD8w==",
    md5: "5Y6TKNaUu4tFnqzgei/vRg==",
    etag: "CK/1+L7bpfUCEAE=",
    cache: "/home/ubuntu/.jetstreamer-private/epoch266-114988960-intake-v1",
    state: "/var/lib/jetstreamer/horizon266-bootstrap-114988960-retirement-v1",
    intake: (
        "/var/lib/jetstreamer/horizon266-window-114988961-114995346-static-inputs-v1/custody.json",
        "d7f79f19e9266fc168c962609cced75e93772bcb6c5824b8b5ce621a6c881e0f",
    ),
    restore: (
        "/home/ubuntu/.jetstreamer-private/epoch266-114988960-intake-v1/gcs-restore.json",
        "653285505cfc762cb7c07966f2ebeb031ca8ca8be198cd6a9ea0ffb3300bd7fa",
    ),
    drain: "/var/lib/jetstreamer/horizon266-window-114988961-114995346-runtime-v1/terminal.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114995346-terminal-v1/evidence/terminal-evidence.json",
    terminal_digests: Some((
        "469ce6ba4dd92824bc4b115903d3f3bfca2fd04590e989732757a4804c72f132",
        "be8902241925acb41facb64abc1c5e9c6735ed648c1ed90156d6495870163c81",
    )),
    producer: "horizon-qualify-checkpoint-continuation-266-window-114995346-v1.service",
    timer: "horizon-266-window-114995346-protective-v1.timer",
    guard: "horizon-266-window-114995346-protective-v1.service",
    invocation: "98ab6241ad0d480c987d038fd044e98c",
};

pub(super) fn retire_window(
    slot: u64,
    apply: bool,
    self_sha: &str,
    proof_path: &Path,
    metadata_sha: &str,
) -> Result<()> {
    let scope = match slot {
        114_929_697 => &WINDOW,
        114_936_474 => &SUCCESSOR,
        114_943_135 => &FOLLOWING,
        114_949_777 => &HOURLY,
        114_955_253 => &THROUGH_114961313,
        114_961_313 => &THROUGH_114966869,
        114_966_869 => &THROUGH_114971743,
        114_971_743 => &THROUGH_114977106,
        114_977_106 => &THROUGH_114982600,
        114_982_600 => &THROUGH_114988960,
        114_988_960 => &THROUGH_114995346,
        _ => anyhow::bail!("no retirement profile for epoch 266 bootstrap slot {slot}"),
    };
    let state = Path::new(scope.state);
    let metadata = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state && metadata.is_dir() && metadata.uid() == 0
            && metadata.mode() & 0o077 == 0
            && proof_path == state.join(format!("generation-recheck-{}.json", scope.slot)),
        "unsafe epoch 266 checkpoint retirement evidence paths"
    );

    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let object = &proof["object"];
    let cache = Path::new(scope.cache);
    let path = cache.join(scope.name);
    let name = format!("114910768/hourly/{}", scope.name);
    let uri = format!("gs://mainnet-beta-ledger-us-ny5/{name}#{}", scope.generation);
    let restore: Value = read_bound(Path::new(scope.restore.0), scope.restore.1, JSON_LIMIT)?;
    let intake: Value = read_bound(Path::new(scope.intake.0), scope.intake.1, JSON_LIMIT)?;
    let bound_restore = if slot == HOURLY.slot {
        let transfer = value(&intake["transfer"])?;
        ensure!(
            intake["schema"] == "foundation-epoch266-next-window-bootstrap-private-custody-v1"
                && transfer["slot"] == slot
                && transfer["generation"] == scope.generation.to_string(),
            "epoch 266 hourly bootstrap custody differs"
        );
        let original = cache.join("gcs-restore.json");
        transfer["restore"] == json!({"path":original, "sha256":scope.restore.1})
    } else if slot == THROUGH_114961313.slot {
        let transfer = &intake["transfer"];
        let transfer_path = Path::new("/var/lib/jetstreamer/horizon266-hourly-114955253-custody-v1/custody.json");
        let transfer_sha = "e0b12f9cea8d46bbbd719364fee8f1e6bfb500f49ee3e94b4d0dbe2dc328130f";
        ensure!(
            *transfer == json!({"path":transfer_path,"sha256":transfer_sha}),
            "epoch 266 transfer custody binding differs"
        );
        let transfer: Value = read_bound(transfer_path, transfer_sha, JSON_LIMIT)?;
        transfer["schema"] == "foundation-epoch266-next-window-bootstrap-private-custody-v1"
            && transfer["bootstrap_slot"] == slot
            && transfer["copy_drained"] == true
            && transfer["whole_file_sha256_rechecked"] == true
            && transfer["input"]["path"] == json!(path)
            && transfer["input"]["sha256"] == scope.sha
            && transfer["input"]["inode"] == restore["file"]["inode"]
            && transfer["input"]["device"] == restore["file"]["device"]
            && transfer["transfer"] == json!({"path":cache.join("gcs-restore.json"),"sha256":scope.restore.1})
    } else if matches!(slot, 114_961_313 | 114_966_869 | 114_971_743 | 114_977_106 | 114_982_600 | 114_988_960) {
        intake["schema"] == "foundation-epoch266-next-window-bootstrap-private-custody-v1"
            && intake["bootstrap_slot"] == slot
            && intake["input"]["generation"] == scope.generation.to_string()
            && intake["transfer"] == json!({"path":scope.restore.0,"sha256":scope.restore.1})
    } else {
        intake["restore"] == json!({"path":scope.restore.0,"sha256":scope.restore.1})
    };
    ensure!(
        proof["schema"] == format!("foundation-epoch266-bootstrap-{}-generation-recheck-v1", scope.slot)
            && proof["snapshot_sha256"] == scope.sha
            && object["bucket"] == "mainnet-beta-ledger-us-ny5"
            && object["name"] == name && object["generation"] == scope.generation.to_string()
            && object["size"] == scope.size && object["crc32c_hash"] == scope.crc32c
            && object["md5_hash"] == scope.md5
            && object["etag"] == scope.etag
            && restore["versioned_uri"] == uri && restore["generation"] == scope.generation
            && restore["snapshot_slot"] == scope.slot && restore["destination"] == json!(path)
            && restore["file"]["size"] == scope.size && restore["file"]["sha256"] == scope.sha
            && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"]
            && intake["copy_drained"] == true && intake["whole_file_sha256_rechecked"] == true
            && bound_restore
            && intake["input"]["path"] == json!(path) && intake["input"]["sha256"] == scope.sha
            && intake["input"]["device"] == restore["file"]["device"]
            && intake["input"]["inode"] == restore["file"]["inode"],
        "epoch 266 closed window bootstrap differs from its authenticated generation"
    );

    let (drain_sha, terminal_sha) = if let Some((drain_sha, terminal_sha)) = scope.terminal_digests {
        (drain_sha, terminal_sha)
    } else {
        (
            proof["drain_sha256"].as_str().context("missing successor drain digest")?,
            proof["native_terminal_sha256"].as_str().context("missing successor terminal digest")?,
        )
    };
    let drain: Value = read_bound(Path::new(scope.drain), drain_sha, JSON_LIMIT)?;
    let terminal: Value = read_bound(Path::new(scope.terminal), terminal_sha, JSON_LIMIT)?;
    ensure!(
        drain["schema"] == "foundation-epoch266-private-window-drain-v1"
            && drain["state"] == "local-segment-committed"
            && drain["guard_drained"] == true && drain["unit"] == scope.producer
            && drain["timer_after"]["Id"] == scope.timer && drain["guard_after"]["Id"] == scope.guard
            && drain["launch"] == terminal["launch"] && drain["pid1_exit"] == terminal["pid1_exit"]
            && drain["native_terminal"] == json!({"path":scope.terminal, "sha256":terminal_sha})
            && drain["invocation_id"] == scope.invocation
            && terminal["invocation_id"] == scope.invocation
            && terminal["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
            && terminal["unit"] == scope.producer && terminal["producer_drained"] == true
            && terminal["producer_exit_status"] == 0
            && terminal["native_manifest_complete_verified"] == true
            && terminal["predecessor_consensus_fields_match"] == true
            && terminal["first_slot"] == scope.slot + 1 && terminal["last_slot"] == scope.end
            && terminal["slot_count"] == scope.end - scope.slot
            && terminal["bootstrap_checkpoint"]["slot"] == scope.slot
            && terminal["bootstrap_checkpoint"]["accounts_hash"] == scope.accounts
            && terminal["terminal_checkpoint"]["slot"] == scope.end
            && terminal["terminal_checkpoint"]["accounts_hash"] == scope.end_accounts
            && terminal["publication_authorized"] == false,
        "epoch 266 closed window lacks full native segment and drain evidence"
    );
    let inputs = [checked_archive(&terminal["archive"])?, checked_archive(&terminal["segment_manifest"])?];
    let archive_state = || -> Result<()> {
        for (path, expected) in &inputs {
            ensure!(stamp(&open_regular(path)?.metadata()?) == *expected,
                    "retained epoch 266 window changed: {}", path.display());
        }
        Ok(())
    };
    let observe = || -> Result<(Value, Value)> {
        terminal_unit(scope.producer)?;
        terminal_unit(scope.timer)?;
        if drain["guard_after"]["ActiveState"] == "failed" {
            drained_guard(scope.guard, &drain["guard_after"])?;
        } else {
            terminal_unit(scope.guard)?;
        }
        assert_no_nested_mount(&path)?;
        if scope.slot != 114_929_697 {
            let known: &[(&str, &str, StoppedReference)] = match scope.slot {
                114_943_135 => &[
                    (
                        "horizon-qualify-checkpoint-continuation-266-window-114949777-v1.service",
                        "dd879627f7954f799d862df1abf6e41b",
                        StoppedReference::Direct("f9fc4bdc0e658c488262d4160ad4cde9b300a00e089efe0ecfeaf51607c7080f"),
                    ),
                    (
                        "foundation-266-following-114943135-input-stage-v1.service",
                        "bd85209124b243b79b92ce06a49a821f",
                        StoppedReference::CompletedCopy {
                            recipe_sha256: "8cb2f6573782c0aabc496f0a021dfcb18aefd06c971b4d62cc96351b93e75799",
                            direct_sha256: "173dc2a83d996ef6d70e87afe88e0cf721f2d12ad2b7633e785bed368ed56a88",
                            restore_path: "/home/ubuntu/.jetstreamer-private/epoch266-next-114943135-intake-v1/gcs-restore.json",
                            restore_sha256: FOLLOWING.restore.1,
                        },
                    ),
                ],
                114_949_777 => &[(
                    "foundation-266-114949777-bootstrap-intake-v1.service",
                    "45db856903ff4cdf94d2ca6c2ef57df4",
                    StoppedReference::CompletedCopy {
                        recipe_sha256: "5c26500bdc0a92bed404ede738ffee9ffadb76848b59582647eefe5a36a66d49",
                        direct_sha256: "453c896c16b7753813706f3f720dfbd1a18a6a5d0ff7c264c697ad1020e81901",
                        restore_path: "/home/ubuntu/.jetstreamer-private/epoch266-114949777-intake-v1/gcs-restore.json",
                        restore_sha256: HOURLY.restore.1,
                    },
                )],
                114_955_253 => &[(
                    "foundation-266-hourly-114955253-intake-v1.service",
                    "644d8cbf823143e1b8f77f2248c12d1d",
                    StoppedReference::CompletedCopy {
                        recipe_sha256: "3326f9da92fa5841714970e95ebdd706aa85041c49110d4177146a0288756033",
                        direct_sha256: "506aa5c81f8fa20d4f45c6d57ccd542fea64821f67bd01edd024c860c4fded29",
                        restore_path: "/home/ubuntu/.jetstreamer-private/epoch266-114955253-intake-v1/gcs-restore.json",
                        restore_sha256: THROUGH_114961313.restore.1,
                    },
                )],
                114_961_313 => &[(
                    "foundation-266-hourly-114961313-intake-v1.service",
                    "4532d2c67f8e4a93b6aa958a7c7746a8",
                    StoppedReference::CompletedCopy {
                        recipe_sha256: "55c7a181881279775fa23259a2a62aa2f8678bfebc75ea71bee57ccac279d399",
                        direct_sha256: "4d4ea097446b6bcef9d776a575f8835e43802de4f1508d266ee36b800d6a094c",
                        restore_path: THROUGH_114966869.restore.0,
                        restore_sha256: THROUGH_114966869.restore.1,
                    },
                )],
                114_966_869 => &[(
                    "foundation-266-hourly-114966869-intake-v1.service",
                    "a7a1508e2e6f434791b75a13bc907fe4",
                    StoppedReference::CompletedCopy {
                        recipe_sha256: "93e663354f4df7e4bd5f36800a531a28600ff2ce6c4c88043f52bf74821984a9",
                        direct_sha256: "6690005c0b0358748f3b18212eba52cb1fe5b19a5170a599684a4b6ac595ef3d",
                        restore_path: THROUGH_114971743.restore.0,
                        restore_sha256: THROUGH_114971743.restore.1,
                    },
                )],
                114_971_743 => &[
                    (
                        "foundation-266-hourly-114971743-intake-v1.service",
                        "d955803465bd4e6f88b77edc8d6371ec",
                        StoppedReference::CompletedCopy {
                            recipe_sha256: "c085baa42150d94a850b906c31c13f909ba2b8f86e7b966abf221c5c42651517",
                            direct_sha256: "428e10f1d394179844c1ab717f0ba7e7156f3f1bd2b60f318b57f9e7326955ab",
                            restore_path: THROUGH_114977106.restore.0,
                            restore_sha256: THROUGH_114977106.restore.1,
                        },
                    ),
                    (
                        "epoch266-window-114977106-token-missing-v1.service",
                        "e06733352eeb4235b4c12a73d5cf4ac0",
                        StoppedReference::Direct("936e18f1b7f52514b1bd2f59a546c3c9ed3aff36eb277e933b420d051448097f"),
                    ),
                    (
                        "epoch266-window-114977106-token-stale-v1.service",
                        "bd248a7f1941405e8e9b9b3e87b09988",
                        StoppedReference::Direct("936e18f1b7f52514b1bd2f59a546c3c9ed3aff36eb277e933b420d051448097f"),
                    ),
                ],
                114_977_106 => &[
                    (
                        "foundation-266-hourly-114977106-intake-v1.service",
                        "fce624935b6d4b7e81d68d4c10a2e698",
                        StoppedReference::CompletedCopy {
                            recipe_sha256: "f599835ee193d7f04c82681c6a22ba111191e863d14b012281a23de19d8f9a65",
                            direct_sha256: "ae5e90e241b23f5de2b9d02d645d5912f5c1dc489d33537bc33f9c18d7daf471",
                            restore_path: THROUGH_114982600.restore.0,
                            restore_sha256: THROUGH_114982600.restore.1,
                        },
                    ),
                    (
                        "epoch266-window-114982600-token-missing-v1.service",
                        "a2700ae01fe748ffb8ada93a154b24f1",
                        StoppedReference::Direct("fce032a0fe14261f5af5e2e4c6716070306993fe803923a9c70bd62e33c1c52d"),
                    ),
                    (
                        "epoch266-window-114982600-token-stale-v1.service",
                        "8204c03fe4dd45cfbe40f8929243665b",
                        StoppedReference::Direct("fce032a0fe14261f5af5e2e4c6716070306993fe803923a9c70bd62e33c1c52d"),
                    ),
                ],
                114_982_600 => &[
                    (
                        "foundation-266-hourly-114982600-intake-v1.service",
                        "d968390e16d34cf9a754e2aba48ad8e3",
                        StoppedReference::CompletedCopy {
                            recipe_sha256: "97f5590440296a61a2ce274634b5a8101b7e8a408474bc039662f8693f0a1a86",
                            direct_sha256: "920d1424fe2463884416f92f2cb592ce011758d5b749be40947c266ebd5f008b",
                            restore_path: THROUGH_114988960.restore.0,
                            restore_sha256: THROUGH_114988960.restore.1,
                        },
                    ),
                    (
                        "epoch266-window-114988960-token-missing-v1.service",
                        "343ab54f69864f41859febddad9d45d2",
                        StoppedReference::Direct("c97f04c5ffae5524cea4a45238a799ede7284c3c025fefde3250fa2cb86527cb"),
                    ),
                    (
                        "epoch266-window-114988960-token-stale-v1.service",
                        "d0eb61a6815e47acae6bde98adae28ab",
                        StoppedReference::Direct("c97f04c5ffae5524cea4a45238a799ede7284c3c025fefde3250fa2cb86527cb"),
                    ),
                ],
                114_988_960 => &[(
                    "foundation-266-hourly-114988960-intake-v1.service",
                    "38e9173a244841b2bffb48805414a4d2",
                    StoppedReference::CompletedCopy {
                        recipe_sha256: "9b1b8bb870358ea94023ea985f6b7f762aa08a8b144580e0630bd9c996643f43",
                        direct_sha256: "309ab9134f8b07049c9de3476d26bdba1182e73ef87120e320cd1833b606738c",
                        restore_path: THROUGH_114995346.restore.0,
                        restore_sha256: THROUGH_114995346.restore.1,
                    },
                )],
                _ => &[],
            };
            let report = no_readers(cache, &path, known)?;
            return Ok((report["scheduled"].clone(), report["processes"].clone()));
        }
        // The first intake's failed transient definition still names this path.
        // Bind that one drained attempt without allowing new scheduled references.
        const FAILED_COPY: &str = "foundation-266-next-114929697-input-stage-v1.service";
        const FAILED_COPY_IID: &str = "e38ce913300d4a96b69997c774df4cca";
        const RECIPE_SHA: &str =
            "516fd17668acac454f59a695b6123e4628d305003e01442fea85978dc5c11d04";
        let fragment = Path::new("/run/systemd/transient").join(FAILED_COPY);
        if fragment.try_exists()? {
            let mut recipe = open_regular(&fragment)?;
            let metadata = recipe.metadata()?;
            ensure!(
                metadata.uid() == 0 && metadata.mode() & 0o022 == 0
                    && digest(&mut recipe)? == RECIPE_SHA
                    && identity(&metadata) == identity(&fragment.symlink_metadata()?),
                "changed failed epoch 266 intake definition"
            );
        }
        let report = no_readers(cache, &path, &[
            (
                FAILED_COPY, FAILED_COPY_IID,
                StoppedReference::Direct("5664449ca595dc92e91e2ac0db017ee68fc4ea65d323e624e05b16eabc90b609"),
            ),
            (
                FAILED_COPY, FAILED_COPY_IID,
                StoppedReference::GuardPlan {
                    recipe_sha256: RECIPE_SHA,
                    path: "/home/ubuntu/.jetstreamer-private/epoch266-next-114929697-intake-v1/restore.json",
                    plan_sha256: scope.restore.1,
                },
            ),
        ])?;
        Ok((report["scheduled"].clone(), report["processes"].clone()))
    };
    archive_state()?;
    evict_cache(
        BoundCache {
            apply, state, path: &path, size: scope.size, owner: 0, sha: scope.sha, restore: &restore,
            proof: &proof, metadata_sha,
            context: json!({"source":path,"source_sha256":scope.sha,"drain_sha256":drain_sha,
                "native_terminal_sha256":terminal_sha,"restore_sha256":scope.restore.1,
                "tool_sha256":self_sha,"generation":object}),
        },
        observe, archive_state,
    )
}
