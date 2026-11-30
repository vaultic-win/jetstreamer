//! Release authenticated epoch 230 bootstrap caches after their consumers and guards close.
use super::{
    appendvec292::failed::{StoppedReference, no_readers},
    snapshot296::{BoundCache, evict_cache},
    *,
};

pub(super) struct Window {
    slot: u64,
    end: u64,
    cache: &'static str,
    name: &'static str,
    size: u64,
    owner: u32,
    sha: &'static str,
    generation: u64,
    bucket: &'static str,
    prefix: &'static str,
    crc32c: &'static str,
    md5: &'static str,
    etag: &'static str,
    restore_sha: &'static str,
    closure: (&'static str, &'static str, &'static str),
    native: Option<(&'static str, &'static str)>,
    playback: &'static str,
    archive_sha: &'static str,
    unit: &'static str,
    timer: &'static str,
}

const ADJACENT: Window = Window {
    slot: 99_445_304,
    end: 99_461_591,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-adjacent-input-99445304-v1",
    name: "snapshot-99445304-2pNDSLmCHAnK2eLvMHmEBnfUmjnSDfqcQ45zak3VR9kc.tar.zst",
    size: 10_310_927_058,
    owner: 0,
    sha: "7d800626402ab248da37cda34f4b4c2bd8e6e9301f04ad2a999f8de89be0f20b",
    generation: 1_633_495_970_251_676,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    crc32c: "5gcBCg==",
    md5: "M2BJKcmEIRupKTRT/LhO6Q==",
    etag: "CJyHstj+tPMCEAE=",
    restore_sha: "f3130a8a60ee815ce503877cceba8eb1eb88594398ce097a330ce00135e6ab0c",
    closure: (
        "/var/lib/jetstreamer/horizon230-adjacent-99445304-runtime-v1/terminal.json",
        "db282c37da8fe4dae091a3047dc4e7020bdf60e93905bc2bfc738b0dd4dd3ba7",
        "foundation-epoch230-adjacent-verified-drain-v1",
    ),
    native: Some((
        "/var/lib/jetstreamer/horizon230-adjacent-terminal-collector-state-v1/evidence/terminal-evidence.json",
        "e1c9499b94eb0845d1310bb571a1c641bfb42a709d5f2a070e8a37dffb425d5b",
    )),
    playback: "/var/lib/jetstreamer/horizon230-adjacent-poh-readback-v1/receipt.json",
    archive_sha: "774a9963277be674f9c3f1f20da6f0bc90a5506c058caab192d06b8c9cc62b39",
    unit: "horizon-qualify-230-adjacent-99445304-v1.service",
    timer: "horizon-230-adjacent-99445304-protective-v1.timer",
};

const V1627: Window = Window {
    slot: 99_461_591,
    end: 99_468_089,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-v1627-intake.HlU7mFu7",
    name: "snapshot-99461591-9Hgyrxkc5h5mkAwPL7rUGASHZFMByNzE1TYmCPb4z4e7.tar.zst",
    size: 10_317_931_499,
    owner: 0,
    sha: "8d151ada8340711fc20b47a7f3d80e092a41137ef87d4525dd8398def106d8b7",
    generation: 1_633_485_613_712_596,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "99360309/hourly",
    crc32c: "rOWSpA==",
    md5: "r2Gw+vGr2hWcjdHpQmK9zA==",
    etag: "CNSJgY7YtPMCEAE=",
    restore_sha: "fff5a46baf3be1bb524a3e9584519378a87748ab2f439d41f1b8cb41da9d40d8",
    closure: (
        "/var/lib/jetstreamer/horizon230-v1627-replay-runtime-v1/terminal.json",
        "db618cf906b39ffe64f80b7a0c90febaa4d54054cac4a74e2fed12cea772846e",
        "foundation-epoch230-v1627-private-drain-v1",
    ),
    native: Some((
        "/var/lib/jetstreamer/horizon230-v1627-terminal-collector-state-v1/evidence/terminal-evidence.json",
        "f040aafc2b2d182e11f6baf2df911957ecc301609fc329932fa724a56c344f56",
    )),
    playback: "/var/lib/jetstreamer/horizon230-v1627-poh-readback-v1/receipt.json",
    archive_sha: "605ce4e8f9568a136f463864a7db881882bd3664e1f0c3dfec8f829e882e4ded",
    unit: "horizon-qualify-230-v1627-window-v1.service",
    timer: "horizon-230-v1627-window-protective-v1.timer",
};
const RETRY: Window = Window {
    slot: 99_468_089,
    end: 99_476_782,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-next-v1627.tgZPOmPP/bootstrap-intake-v2",
    name: "snapshot-99468089-5kWV3NT4f15DCB3XkmiYSLu9a1H88XK4GYGEV54nimcQ.tar.zst",
    size: 10_339_812_734,
    owner: 0,
    sha: "a1dcd477a8bd99c7ff52876e8b268d4392b31207bc99f2799f46c732644fb45d",
    generation: 1_633_487_072_511_006,
    bucket: "mainnet-beta-ledger-asia-sg1",
    prefix: "99360209/hourly",
    crc32c: "0ytaXA==",
    md5: "xGz6AqdYdlwtnUrgbLgeyA==",
    etag: "CJ6Iz8XdtPMCEAE=",
    restore_sha: "61757b6c214626971341c293396e670f2df4eef2d2f1af6d54bfb9d4f3d1b49e",
    closure: (
        "/var/lib/jetstreamer/horizon230-next-v1627-retry-runtime-v2/terminal.json",
        "5655121e77fdff95edf304705d035afc14cc12f598272af89e2e694f2f0c1cf0",
        "foundation-epoch230-next-v1627-retry-drain-v2",
    ),
    native: Some((
        "/var/lib/jetstreamer/horizon230-next-v1627-retry-terminal-collector-v2/evidence/terminal-evidence.json",
        "9274fff35b66cf777d124950f2edebfeedce172ef40fd30a4d4a73135a9546ca",
    )),
    playback: "/var/lib/jetstreamer/horizon230-next-v1627-retry-poh-readback-v2/receipt.json",
    archive_sha: "b1ee3bb4d487b67db309a9fa43004077301ee169c573d476db4e94d9fa4c8da5",
    unit: "horizon-qualify-230-next-v1627-99468089-v2.service",
    timer: "horizon-230-next-v1627-99468089-protective-v2.timer",
};
const SECOND: Window = Window {
    slot: 99_476_782,
    end: 99_516_304,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-checkpoint-99476782-generation-1633495975351467-v1",
    name: "snapshot-99476782-26wibqVauVjaet3eM6o8hssvaXi4awt7ndjwCaYJZyPK.tar.zst",
    size: 10_387_606_500,
    owner: 1000,
    sha: "82e04448803996e9d2924d177acd6c66998bfaf183f29aaf43af3026669b8114",
    generation: 1_633_495_975_351_467,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    crc32c: "3L5Fxg==",
    md5: "0xxB7JSGFBjmkid/adDPqQ==",
    etag: "CKup6dr+tPMCEAE=",
    restore_sha: "fcc255cae73653fee3763fee08897bc82d1c45b3750a86342f1c884762c19e9a",
    closure: (
        "/var/lib/jetstreamer/horizon230-middle-hourly-second-runtime-v1/terminal.json",
        "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56",
        "foundation-epoch230-middle-hourly-second-terminal-v1",
    ),
    native: None,
    playback: "/var/lib/jetstreamer/horizon230-hourly-second-poh-readback-v1/receipt.json",
    archive_sha: "c81f2f9afa04c7ee2f03205ce351d4d1a852c46ff93e3063c895ff3facfb4ba3",
    unit: "horizon-qualify-230-middle-hourly-second-v1.service",
    timer: "horizon-230-middle-hourly-second-protective-v1.timer",
};

const SUCCESSOR: Window = Window {
    slot: 99_516_304,
    end: 99_524_336,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-successor-99516304-intake-v1",
    name: "snapshot-99516304-CCpNXjpMvVkXW2xNzBHSfNSRc8efttNr3bB3ejex4Q8u.tar.zst",
    size: 10_454_341_019,
    owner: 0,
    sha: "9b5ea5d2a2af304e68f226361387cd51551a836510705a34481e1f1c764ee392",
    generation: 1_633_495_975_217_451,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    crc32c: "O2WeJw==",
    md5: "UVcwfYXNlTpu7RU9Ok6cOA==",
    etag: "CKuS4dr+tPMCEAE=",
    restore_sha: "d4eba1130e4a2cad844337a26268a22d2c208500412868886ff12b6ffebe7dbf",
    closure: (
        "/var/lib/jetstreamer/horizon230-successor-99516304-runtime-v1/terminal.json",
        "bfbe32883090db61ddefdd7965b3a5ec0b1f5f719510f3f9abb5da45c6f08b5f",
        "foundation-epoch230-successor-drain-v1",
    ),
    native: Some((
        "/var/lib/jetstreamer/horizon230-successor-terminal-collector-v1/evidence/terminal-evidence.json",
        "6eeb47b14c7551e17a108b57cfd9f6f0eb3f996df097549aef42dcdb5ee94672",
    )),
    playback: "/var/lib/jetstreamer/horizon230-successor-99524336-poh-readback-v1/receipt.json",
    archive_sha: "9809d792b14f61c6d3293af41e474903fe50ede936d34f9cee99cd904a3275a2",
    unit: "horizon-qualify-230-successor-99516304-v1.service",
    timer: "horizon-230-successor-99516304-protective-v1.timer",
};
const SUCCESSOR_NEXT_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-window-99524337-99532078-source-metadata-v1/source-metadata.json",
    "6edf90ede023650d28c5989645321654aeab17ec3f944dbebdb7ae1303abe878",
);

const FOLLOWING_TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-following-terminal-collector-v1/evidence/terminal-evidence.json",
    "621233fa8fc99f90172bad26d67e8ee8597bfeab7332b422aa8a7b5875ca6618",
);
const FOLLOWING: Window = Window {
    slot: 99_524_336,
    end: 99_532_078,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-99524336-intake-v1",
    name: "snapshot-99524336-3kQLrCXHhgpA1LvzMW8rFiGpy1C6eNojUUy15j8yNuys.tar.zst",
    size: 10_448_771_471,
    owner: 0,
    sha: "343a95227470a4220fbd98e730645e3d71349bf56b635193dd0e3fce16f1fef5",
    generation: 1_633_495_978_410_053,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    crc32c: "d5z/XA==",
    md5: "rILfLH4RIs6sFLfbMnCbjQ==",
    etag: "CMWApNz+tPMCEAE=",
    restore_sha: "3a4b3ba7c4c0890a9278043684e946e30170e1b05ebe6075389035c1390da876",
    closure: (
        "/var/lib/jetstreamer/horizon230-following-99524336-runtime-v1/terminal.json",
        "3c62214494c97a80882901e62b2a0728ed9de6d0d7b2486159aa725801ac89e6",
        "foundation-epoch230-following-drain-v1",
    ),
    native: Some(FOLLOWING_TERMINAL),
    playback: "/var/lib/jetstreamer/horizon230-through-99532078-full-poh-v1/receipt.json",
    archive_sha: "f0aa7ae16b486ae354ef2f981d6e0a8be7b0b9264b9a7132787c385bc1c434e7",
    unit: "horizon-qualify-230-following-99524336-v1.service",
    timer: "horizon-230-following-99524336-protective-v1.timer",
};
const FOLLOWING_NEXT_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-window-99532079-99540161-source-preparation-v1/source-preparation.json",
    "abe7130fc9573f8eb51f37395dc5b11012ebd24f26714494957a8dc5dc4905c1",
);
const FOLLOWING_VERIFIER: &str = "foundation-230-through-99532078-full-poh-v1.service";

const VOTE: Window = Window {
    slot: 99_430_284,
    end: 99_437_433,
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-mismatch-99430284-v1.OjKV2hXf",
    name: "snapshot-99430284-BNZTcU9y17US1ucG9dMqKdL2PgUpQou2PPDArWKrBoWu.tar.zst",
    size: 10_243_100_016,
    owner: 1000,
    sha: "4b0b16de74ba067d18eeec76326390c767d5fa0389083e5e837c27d5c37befeb",
    generation: 1_633_485_628_677_598,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "99360309/hourly",
    crc32c: "vDpQxg==",
    md5: "2Tz0guFk4bbzOj88Yo+j6w==",
    etag: "CN67kpXYtPMCEAE=",
    restore_sha: "e9663e5eaeae578acbaec85f32fe1b6da0d07a0043b75c0294fd99b17a74de82",
    closure: (
        "/var/lib/jetstreamer/horizon230-vote-boundary-runtime-v1/terminal.json",
        "6ba3d174d03109316e58b7e043d7daa9fa0e4ae29bfb1ab7b6424601bc96cdea",
        "foundation-epoch230-vote-boundary-terminal-v1",
    ),
    native: None,
    playback: "/var/lib/jetstreamer/horizon230-vote-boundary-poh-readback-v1/receipt.json",
    archive_sha: "72e506f3cd9f5db0c0d932bc9ce32e6547c64058305d1a3d3d7cae577ecf8f73",
    unit: "horizon-perf-epoch230-vote-boundary@v1.service",
    timer: "horizon-230-vote-boundary-protective-v1.timer",
};

const VOTE_FAILED_READER: &str = "horizon-perf-epoch230-bounded-mismatch@v2.service";
const VOTE_FAILED_RECIPE_SHA: &str =
    "2ad8d278829a46aa2d4ed58c24c3987f08bdefccf3c04a1eec9f35bed81136f9";
const VOTE_FAILED_SCAN_SHA: &str =
    "90cbe85747a5f86227651fb474285d71dde6a3dcb4941132f3a9f192c0dbc411";

pub(super) fn for_command(command: &str) -> Option<&'static Window> {
    match command {
        "--check-bootstrap-230-99430284" | "--retire-bootstrap-230-99430284" => Some(&VOTE),
        "--check-bootstrap-230-99445304" | "--retire-bootstrap-230-99445304" => Some(&ADJACENT),
        "--check-bootstrap-230-99461591" | "--retire-bootstrap-230-99461591" => Some(&V1627),
        "--check-bootstrap-230-99468089" | "--retire-bootstrap-230-99468089" => Some(&RETRY),
        "--check-bootstrap-230-99476782" | "--retire-bootstrap-230-99476782" => Some(&SECOND),
        "--check-bootstrap-230-99516304" | "--retire-bootstrap-230-99516304" => Some(&SUCCESSOR),
        "--check-bootstrap-230-99524336" | "--retire-bootstrap-230-99524336" => Some(&FOLLOWING),
        _ => None,
    }
}

fn vote_terminal(closed: &Value, played: &Value) -> Result<(Value, Value)> {
    const INVOCATION: &str = "5c3f5abbfd8048f39f61fe9bbc73c1f5";
    const ARCHIVE: &str = "/var/lib/jetstreamer/horizon230-vote-boundary-sealed-segment-v1/epoch-230-vote-boundary-demotion-diagnostic.jet";
    const END_HASH: &str = "FPZQp7MtEYAgjjbWHtJGnbf9biFai7GDndKejnQXgPFP";
    let exit: Binding = serde_json::from_value(closed["manager_exit"].clone())?;
    let exit: Value = read_bound(&exit.path, &exit.sha256, JSON_LIMIT)?;
    let validation: Binding = serde_json::from_value(closed["validation"].clone())?;
    let validation: Value = read_bound(&validation.path, &validation.sha256, JSON_LIMIT)?;
    ensure!(
        closed["invocation_id"] == INVOCATION
            && closed["canonical_slots"] == json!([VOTE.slot + 1, VOTE.end])
            && closed["archive"]["path"] == ARCHIVE
            && closed["archive"]["sha256"] == VOTE.archive_sha
            && exit["_PID"] == "1"
            && exit["UNIT"] == VOTE.unit
            && exit["INVOCATION_ID"] == INVOCATION
            && exit["MESSAGE"] == format!("{}: Deactivated successfully.", VOTE.unit)
            && validation["validation"] == "pass"
            && validation["output_slot_start"] == VOTE.slot + 1
            && validation["output_slot_count"] == VOTE.end - VOTE.slot
            && validation["terminal_slot"] == VOTE.end
            && validation["archive_sha256"] == VOTE.archive_sha
            && validation["archive_bytes"] == closed["archive_bytes"]
            && played["archive_identity"]["length"] == closed["archive_bytes"]
            && played["closure_sha256"] == VOTE.closure.1,
        "vote-boundary segment or manager exit does not match the sealed run"
    );
    let mut archive = closed["archive"].clone();
    archive["identity"] = played["archive_identity"].clone();
    Ok((archive, json!({"slot":VOTE.end,"last_blockhash":END_HASH})))
}

fn terminal(window: &Window, played: &Value) -> Result<(Value, Value)> {
    let (path, sha, schema) = window.closure;
    let closed: Value = read_bound(Path::new(path), sha, JSON_LIMIT)?;
    ensure!(
        closed["schema"] == schema
            && closed["guard_drained"] == true
            && closed["publication_authorized"] == false,
        "epoch 230 window is not closed"
    );
    if window.slot == VOTE.slot {
        return vote_terminal(&closed, played);
    }
    ensure!(
        closed["unit"] == window.unit && closed["state"] == "local-segment-committed",
        "epoch 230 window did not commit a local segment"
    );
    let (body, checkpoint) = if let Some((path, sha)) = window.native {
        ensure!(
            closed["native_terminal"] == json!({"path":path,"sha256":sha}),
            "foreign epoch 230 native result"
        );
        let native: Value = read_bound(Path::new(path), sha, JSON_LIMIT)?;
        ensure!(
            native["native_manifest_complete_verified"] == true
                && native["producer_drained"] == true
                && native["producer_exit_status"] == 0
                && native["invocation_id"] == closed["invocation_id"]
                && native["bootstrap_checkpoint"]["slot"] == window.slot
                && native["archive"]["sha256"] == window.archive_sha,
            "epoch 230 native terminal differs from the closed window"
        );
        (native, "terminal_checkpoint")
    } else {
        ensure!(
            closed["archive"]["native_sha256"] == window.archive_sha,
            "epoch 230 closed archive digest changed"
        );
        (closed, "checkpoint")
    };
    ensure!(
        body["first_slot"] == window.slot + 1
            && body["last_slot"] == window.end
            && body[checkpoint]["slot"] == window.end,
        "foreign epoch 230 playback range"
    );
    Ok((body["archive"].clone(), body[checkpoint].clone()))
}

pub(super) fn run(
    window: &Window,
    apply: bool,
    self_sha: &str,
    proof_path: &Path,
    metadata_sha: &str,
) -> Result<()> {
    let state = PathBuf::from(format!(
        "/var/lib/jetstreamer/horizon230-bootstrap-{}-retirement-v1",
        window.slot
    ));
    let meta = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state
            && meta.is_dir()
            && meta.uid() == 0
            && meta.mode() & 0o077 == 0
            && proof_path.parent() == Some(&state)
            && proof_path
                .file_name()
                .and_then(|name| name.to_str())
                .is_some_and(
                    |name| name.starts_with("generation-recheck-") && name.ends_with(".json")
                ),
        "unsafe epoch 230 retirement evidence paths"
    );
    let path = Path::new(window.cache).join(window.name);
    let proof: Value = read_bound(proof_path, metadata_sha, JSON_LIMIT)?;
    let object = &proof["object"];
    ensure!(
        proof["schema"] == "foundation-epoch230-closed-bootstrap-generation-recheck-v1"
            && proof["snapshot_sha256"] == window.sha
            && object["bucket"] == window.bucket
            && object["name"] == format!("{}/{}", window.prefix, window.name)
            && object["generation"] == window.generation.to_string()
            && object["size"] == window.size
            && object["crc32c"] == window.crc32c
            && object["md5"] == window.md5
            && object["etag"] == window.etag,
        "epoch 230 GCS restore identity differs"
    );
    let restore: Value = read_bound(
        &state.join("prior-restore.json"),
        window.restore_sha,
        JSON_LIMIT,
    )?;
    ensure!(
        restore["snapshot_slot"] == window.slot
            && restore["generation"] == window.generation
            && restore["destination"] == json!(path)
            && restore["file"]["sha256"] == window.sha
            && restore["file"]["size"] == window.size
            && restore["file"]["crc32c_base64"] == window.crc32c
            && restore["file"]["md5_base64"] == window.md5,
        "prior restore differs from the pinned epoch 230 generation"
    );
    let reader: Binding = serde_json::from_value(proof["playback"].clone())?;
    ensure!(
        reader.path == Path::new(window.playback),
        "foreign epoch 230 playback path"
    );
    let played: Value = read_bound(&reader.path, &reader.sha256, JSON_LIMIT)?;
    let (archive, edge) = terminal(window, &played)?;
    let retry = window.slot == RETRY.slot;
    let playback_schema = if retry {
        ensure!(
            played["adjacent_consensus_fields_match"] == true,
            "epoch 230 retry playback lacks the verified next checkpoint"
        );
        "foundation-epoch230-next-v1627-retry-poh-readback-v2"
    } else {
        "foundation-epoch230-closed-window-full-poh-v1"
    };
    ensure!(
        played["schema"] == playback_schema
            && played["first_slot"] == window.slot + 1
            && played["last_slot"] == window.end
            && played["slots"] == window.end - window.slot
            && played["archive_sha256"] == window.archive_sha
            && played["archive_path"] == archive["path"]
            && played["terminal_blockhash"] == edge["last_blockhash"]
            && played["producer_exit_status"] == 0
            && played["all_positions_read"] == true
            && played["full_poh_verified"] == true
            && played["publication_authorized"] == false,
        "independent epoch 230 playback is incomplete"
    );
    if window.slot == SUCCESSOR.slot || window.slot == FOLLOWING.slot {
        let (next_source, schema, next_generation) = if window.slot == FOLLOWING.slot {
            ensure!(
                played["unit"] == FOLLOWING_VERIFIER
                    && played["native_terminal"] == json!({
                        "path":FOLLOWING_TERMINAL.0,"sha256":FOLLOWING_TERMINAL.1
                    }),
                "foreign epoch 230 following-window verification receipt"
            );
            (
                FOLLOWING_NEXT_SOURCE,
                "foundation-epoch230-next-window-source-preparation-v1",
                "1633495977633831",
            )
        } else {
            (
                SUCCESSOR_NEXT_SOURCE,
                "foundation-epoch230-next-hourly-source-metadata-v1",
                "1633495978410053",
            )
        };
        let next: Value = read_bound(Path::new(next_source.0), next_source.1, JSON_LIMIT)?;
        let bootstrap = &next["bootstrap"];
        let closure = window.closure;
        ensure!(
            next["schema"] == schema
                && next["epoch"] == 230
                && next["first_slot"] == window.end + 1
                && next["predecessor_drain"] == json!({"path":closure.0, "sha256":closure.1})
                && bootstrap["slot"] == window.end
                && bootstrap["generation"] == next_generation
                && bootstrap["accounts_hash"] == edge["accounts_hash"]
                && bootstrap["finalized_blockhash"] == edge["last_blockhash"]
                && next["publication_authorized"] == false,
            "epoch 230 following window does not bind a distinct authenticated bootstrap"
        );
    } else {
        let (replacement_path, replacement_sha, binding_count) = if retry {
            (
                "/var/lib/jetstreamer/horizon230-middle-hourly-second-runtime-v1/profile.json",
                "76787b9a49ef39f2ae2e7cb6053abdc4e1d075301527e72b1878f9165c9cfe38",
                2,
            )
        } else if window.slot == ADJACENT.slot {
            (
                "/var/lib/jetstreamer/horizon230-next-v1627-window-runtime-v1/profile.json",
                "f289cdf8e6c6d85f387a2deac22c2c7ef19fcb1b4b98bc75230162a2cbf71447",
                4,
            )
        } else {
            (
                "/var/lib/jetstreamer/horizon230-adjacent-99445304-runtime-v1/profile.json",
                "d01cf1c1a583c41e885ea74f57aea21a5e5178554e94bca16d01674a5bff1d1b",
                4,
            )
        };
        let replacement: Value = read_bound(Path::new(replacement_path), replacement_sha, JSON_LIMIT)?;
        ensure!(
            replacement["readonly_bindings"]
                .as_array()
                .is_some_and(|rows| rows.len() == binding_count
                    && rows
                        .iter()
                        .all(|row| row["path"].as_str().is_some_and(|p| Path::new(p) != path))),
            "the replacement epoch 230 replay needs this bootstrap"
        );
    }
    let archive_path = Path::new(archive["path"].as_str().context("archive path")?);
    let archive_state = || -> Result<()> {
        let meta = open_regular(archive_path)?.metadata()?;
        let id = &archive["identity"];
        let nanos = |s: i64, f: i64| i128::from(s) * 1_000_000_000 + i128::from(f);
        let timestamps_match = if window.native.is_some() {
            id["bytes"] == meta.len()
                && id["mtime_ns"] == json!(nanos(meta.mtime(), meta.mtime_nsec()))
                && id["ctime_ns"] == json!(nanos(meta.ctime(), meta.ctime_nsec()))
        } else {
            id["length"] == meta.len()
                && id["modified_seconds"] == meta.mtime()
                && id["modified_nanoseconds"] == meta.mtime_nsec()
                && id["changed_seconds"] == meta.ctime()
                && id["changed_nanoseconds"] == meta.ctime_nsec()
        };
        ensure!(
            id["device"] == meta.dev() && id["inode"] == meta.ino() && timestamps_match,
            "epoch 230 retained archive changed after playback"
        );
        Ok(())
    };
    archive_state()?;
    let observe = || -> Result<(Value, Value)> {
        terminal_unit(window.unit)?;
        terminal_unit(window.timer)?;
        if window.slot == FOLLOWING.slot {
            terminal_unit("foundation-230-following-99524336-intake-v1.service")?;
            terminal_unit("horizon-230-following-99524336-protective-v1.service")?;
            terminal_unit(FOLLOWING_VERIFIER)?;
        }
        assert_no_nested_mount(&path)?;
        let stopped: &[(&str, &str, StoppedReference)] = if window.slot == VOTE.slot {
            terminal_unit("horizon-230-bounded-mismatch-protective-v2.timer")?;
            let fragment = Path::new("/run/systemd/transient").join(VOTE_FAILED_READER);
            if fragment.try_exists()? {
                let mut recipe = open_regular(&fragment)?;
                let meta = recipe.metadata()?;
                ensure!(
                    meta.uid() == 0
                        && meta.mode() & 0o022 == 0
                        && digest(&mut recipe)? == VOTE_FAILED_RECIPE_SHA
                        && identity(&meta) == identity(&fragment.symlink_metadata()?),
                    "changed failed vote-boundary reader definition"
                );
            }
            &[(
                VOTE_FAILED_READER,
                "b02e106a069b4cc080bdc5b8a948fe55",
                StoppedReference::Direct(VOTE_FAILED_SCAN_SHA),
            )]
        } else if retry {
            const OLD_UNIT: &str = "horizon-qualify-230-next-v1627-99468089-v1.service";
            terminal_unit("horizon-230-next-v1627-99468089-protective-v1.timer")?;
            let fragment = Path::new("/run/systemd/transient").join(OLD_UNIT);
            if fragment.try_exists()? {
                let mut recipe = open_regular(&fragment)?;
                let meta = recipe.metadata()?;
                ensure!(
                    meta.uid() == 0
                        && meta.mode() & 0o022 == 0
                        && digest(&mut recipe)? == "e2e01cc9d108560f0e1e34968297b0cc6229d696caec1b0d2b4e128c61936027"
                        && identity(&meta) == identity(&fragment.symlink_metadata()?),
                    "changed failed epoch 230 retry reader definition"
                );
            }
            &[(
                OLD_UNIT,
                "f6cc2515791d43f9991ef0247dbc3e9d",
                StoppedReference::Direct("c2f9dfa6b4a488a7d9058895e0cb98cb1448b72a297952b889d1a123a711c03c"),
            )]
        } else if window.slot == SUCCESSOR.slot {
            terminal_unit("horizon-230-successor-99516304-protective-v1.service")?;
            &[(
                "foundation-230-successor-99516304-input-stage-v1.service",
                "8e6ac1ba83f045bb98a6812907c45e9a",
                StoppedReference::CompletedCopy {
                    recipe_sha256: "0a9ea8865e599abde0433b414fcd76d334bf23604cb2d9ffaf0330d8637bbfdc",
                    direct_sha256: "2294461f2a3a2ea18b5e442933805bbbf8474ef176b64b0d6626ae71b35a23ae",
                    restore_path: "/home/ubuntu/.jetstreamer-private/epoch230-successor-99516304-intake-v1/gcs-restore.json",
                    restore_sha256: SUCCESSOR.restore_sha,
                },
            )]
        } else {
            &[]
        };
        let report = no_readers(Path::new(window.cache), &path, stopped)?;
        Ok((report["scheduled"].clone(), report["processes"].clone()))
    };
    let context = json!({"source":path,"source_sha256":window.sha,"terminal_sha256":window.closure.1,
        "verified_archive_sha256":reader.sha256,"restore_sha256":window.restore_sha,
        "tool_sha256":self_sha,"generation":object});
    evict_cache(
        BoundCache {
            apply,
            state: &state,
            path: &path,
            size: window.size,
            owner: window.owner,
            sha: window.sha,
            restore: &restore,
            proof: &proof,
            metadata_sha,
            context,
        },
        observe,
        archive_state,
    )
}
