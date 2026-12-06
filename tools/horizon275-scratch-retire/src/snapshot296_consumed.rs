//! Retire the consumed 128157157 bootstrap after exact replay and verification closure.
use super::{
    appendvec292::failed::{StoppedReference, no_readers},
    snapshot296::{BoundCache, evict_cache},
    *,
};

const STATE: &str = "/var/lib/jetstreamer/horizon296-128157157-bootstrap-retirement-v1";
const WINDOW: &str = "/var/lib/jetstreamer/horizon296-codec-window-128164853-v1";
const CACHE: &str =
    "/home/ubuntu/.jetstreamer-private/epoch296-after-128157157-source.xxWAqSsU/bootstrap-intake";
const NAME: &str = "snapshot-128157157-GqYXkPe1DMx5UZC8YzvqNjC1vEHAW8eUBvfdHqHrHwQp.tar.zst";
const SIZE: u64 = 21_614_181_825;
const GENERATION: u64 = 1_649_156_945_303_993;
const SHA: &str = "8190a91cf07782eb184a2eef169c74a4c96b46206a9ef869ca3f947261fa6c15";
const RESTORE_SHA: &str = "0b97af84ef9a424a5506681e0ed1dea8a0c3895ca4148e77283c6b741dda827a";
const PROFILE_SHA: &str = "6cbf2da008309c4c2a9ebc653e560a7bb5253ae54fa31e5706c8ce166e85d6b8";
const TERMINAL_SHA: &str = "36ed51b5d5decc08ceb4a986846a456dfbce8a5d45e26c218ec4e60a25bb0448";
const POH_SHA: &str = "0dee110dfcd01be84ea3518ecaa07b4c25027f2097cf75f4507206d5f96ea2bf";
const PRODUCER: &str = "horizon-qualify-296-codec-window-128164853-v1.service";
const GUARD: &str = "horizon-296-codec-window-128164853-protective-v1.service";
const TIMER: &str = "horizon-296-codec-window-128164853-protective-v1.timer";
const WATCHER: &str = "epoch296-codec-128164853-terminal-v1.service";
const VERIFIER: &str = "qa-foundation-296-128164853-private-verification-v1.service";
const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const STOPPED_FIXTURE: [(&str, &str, StoppedReference); 1] = [(
    "qa-foundation-296-128164853-namespace-v1.service",
    "22cdc746185241d0b24ba8d5435bb6bd",
    StoppedReference::Direct("4acab2416c81c22179907ee017cc179bf26eb441a29fc890d0a2a974d78b50de"),
)];

fn pid1_success(unit: &str, invocation: &str) -> Result<Value> {
    let result = Command::new("/usr/bin/journalctl")
        .args([
            "-b",
            "--no-pager",
            "-n",
            "1",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={invocation}"),
            &format!("MESSAGE_ID={SUCCESS}"),
        ])
        .output()?;
    ensure!(
        result.status.success(),
        "cannot check PID 1 success for {unit}"
    );
    let event: Value = serde_json::from_slice(&result.stdout)?;
    ensure!(
        event["UNIT"] == unit
            && event["INVOCATION_ID"] == invocation
            && event["MESSAGE_ID"] == SUCCESS
            && event["_PID"] == "1"
            && event["_UID"] == "0",
        "foreign PID 1 success event for {unit}"
    );
    Ok(event["__CURSOR"].clone())
}

pub(super) fn run(apply: bool, self_sha: &str, metadata: &Path, metadata_sha: &str) -> Result<()> {
    let state = Path::new(STATE);
    let directory = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state
            && directory.is_dir()
            && directory.uid() == 0
            && directory.mode() & 0o077 == 0
            && metadata.parent() == Some(state),
        "foreign epoch 296 retirement state"
    );
    let path = Path::new(CACHE).join(NAME);
    let restore_path = Path::new(CACHE).join("restore.json");
    let restore: Value = read_bound(&restore_path, RESTORE_SHA, JSON_LIMIT)?;
    let proof: Value = read_bound(metadata, metadata_sha, JSON_LIMIT)?;
    let object = &proof["object"];
    let uri = format!("gs://mainnet-beta-ledger-us-ny5/127870084/hourly/{NAME}#{GENERATION}");
    ensure!(
        proof["schema"] == "foundation-epoch296-128157157-bootstrap-generation-recheck-v1"
            && proof["restore"] == json!({"path":restore_path,"sha256":RESTORE_SHA})
            && proof["downloaded_bytes"] == 0
            && object["bucket"] == "mainnet-beta-ledger-us-ny5"
            && object["name"] == format!("127870084/hourly/{NAME}")
            && object["generation"] == GENERATION.to_string()
            && object["size"] == SIZE
            && object["crc32c_hash"] == "OmVrxw=="
            && object["md5_hash"] == "1Mzi6NtvGrDsF5fISvdPNw=="
            && object["etag"] == "CLmzna/k/PYCEAE="
            && object["storage_url"] == uri
            && restore["destination"] == json!(path)
            && restore["snapshot_slot"] == 128_157_157
            && restore["generation"] == GENERATION
            && restore["versioned_uri"] == uri
            && restore["file"]["size"] == SIZE
            && restore["file"]["sha256"] == SHA
            && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"],
        "epoch 296 restore and rechecked object identities differ"
    );
    let window = Path::new(WINDOW);
    let terminal_path = window.join("terminal.json");
    let profile: Value = read_bound(&window.join("profile.json"), PROFILE_SHA, JSON_LIMIT)?;
    let terminal: Value = read_bound(&terminal_path, TERMINAL_SHA, JSON_LIMIT)?;
    let poh: Value = read_bound(
        &window.join("verification-run-v1/completion.json"),
        POH_SHA,
        JSON_LIMIT,
    )?;
    let archive = &poh["archive"];
    let archive_path = Path::new(
        archive["path"]
            .as_str()
            .context("missing verified archive path")?,
    );
    ensure!(
        profile["unit"] == PRODUCER
            && profile["guard_unit"] == GUARD
            && profile["guard_timer"] == TIMER
            && profile["readonly_bindings"][0]["path"] == json!(path)
            && profile["readonly_bindings"][0]["sha256"] == SHA
            && terminal["schema"] == "foundation-epoch296-128164853-adjacent-terminal-v1"
            && terminal["invocation_id"] == "4d301ce9c5ad4dd080ab95d845231121"
            && terminal["state"] == "checkpoint-verified"
            && terminal["guard_drained"] == true
            && terminal["verified"]["_SYSTEMD_INVOCATION_ID"] == terminal["invocation_id"]
            && terminal["checkpoint"]["slot"] == 128_164_853
            && terminal["canonical_epoch_publication_authorized"] == false
            && poh["schema"] == "foundation-epoch296-adjacent-private-verification-completion-v1"
            && poh["terminal"] == json!({"path":terminal_path,"sha256":TERMINAL_SHA})
            && poh["producer_invocation"] == terminal["invocation_id"]
            && poh["verifier_invocation"] == "bd7dce91d95c43b1865bb89eb8757958"
            && poh["verified"] == true
            && poh["positions"] == 7_696
            && poh["blocks"] == 7_500
            && poh["publication_authorized"] == false
            && archive["sha256"]
                == "2c6c5d558193414a2a2c61082a5bd47c7a45be8dd8e415389df92eca0b7d2fbb",
        "consuming epoch 296 window lacks its exact terminal or full PoH proof"
    );
    let archive_state = || -> Result<()> {
        let metadata = open_regular(archive_path)?.metadata()?;
        let stamp = &archive["identity"];
        ensure!(
            archive_path.canonicalize()? == archive_path
                && stamp["device"] == metadata.dev()
                && stamp["inode"] == metadata.ino()
                && stamp["bytes"] == metadata.len()
                && metadata.nlink() == 1
                && stamp["mtime_ns"]
                    == json!(
                        i128::from(metadata.mtime()) * 1_000_000_000
                            + i128::from(metadata.mtime_nsec())
                    )
                && stamp["ctime_ns"]
                    == json!(
                        i128::from(metadata.ctime()) * 1_000_000_000
                            + i128::from(metadata.ctime_nsec())
                    ),
            "verified output changed"
        );
        Ok(())
    };
    archive_state()?;
    let closure = json!({
        "producer":pid1_success(PRODUCER, "4d301ce9c5ad4dd080ab95d845231121")?,
        "watcher":pid1_success(WATCHER, "620dbcb66380475699d6f853b9d6a7d1")?,
        "verifier":pid1_success(VERIFIER, "bd7dce91d95c43b1865bb89eb8757958")?,
    });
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
            context: json!({"epoch":296,"slot":128157157,"archive":archive,"closure":closure,
                "tool":self_sha,"profile_sha256":PROFILE_SHA,"terminal_sha256":TERMINAL_SHA,
                "poh_sha256":POH_SHA,"restore_sha256":RESTORE_SHA}),
        },
        || {
            for unit in [PRODUCER, GUARD, TIMER, WATCHER, VERIFIER] {
                terminal_unit(unit)?;
            }
            assert_no_nested_mount(&path)?;
            let schedule = no_readers(Path::new(CACHE), &path, &STOPPED_FIXTURE)?;
            let readers = process_references::scan(Path::new("/proc"), &path)?;
            ensure!(
                readers.inspected_processes > 0 && readers.references.is_empty(),
                "live bootstrap references"
            );
            Ok((schedule, json!(readers)))
        },
        archive_state,
    )
}
