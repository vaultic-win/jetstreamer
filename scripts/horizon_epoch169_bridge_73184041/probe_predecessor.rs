//! Bind the two generation-restored predecessor Banks and their scoped workers.
use super::{Identity, Result, Scope, identity, open_bound, require, run_probe};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::{Read, Seek, SeekFrom},
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
};

const STATE: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch169-predecessor-checkpoint-replay-preview-20261203-v1";
const PREVIEW_SHA: &str = "973ce639efd0f342e6541f4cb13fcec182bab80cac6fd69ec4ee1f27041a1116";
const RESTORER_SHA: &str = "38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a";
const WORKER_SOURCE: &str = "a2a83f8c64a3e120ec829b016715325607f26481";
const SEALER_SHA: &str = "e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3";
const PID1_SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";
const SOL: u32 = 1001;

struct Route {
    slot: u64,
    last: u64,
    accounts: &'static str,
    bank: &'static str,
    poh: &'static str,
    generation: u64,
    bytes: u64,
    generation_sha: &'static str,
    vote_sha: &'static str,
}

fn route(mode: &str) -> Result<Route> {
    Ok(match mode {
        "predecessor-73177185" => Route {
            slot: 73_177_185,
            last: 73_184_041,
            accounts: "wC4g7nSnbLf5yctdtQvojyEWZNe3Mb3s7jDtFBpLL6t",
            bank: "8GL3e11XxDxnSURJGHBjmcDNbDdF7AejVsGJA16A3DH2",
            poh: "GBp48aaxF2EmrZL7h5tnSd4ehKi8FDNUFRRnsMABDyno",
            generation: 1_634_787_422_161_612,
            bytes: 2_067_439_913,
            generation_sha: "49ae1a0fc3f59dbfb85847bcc490af54cb494eed6e0c87bbca0b53e57fadb995",
            vote_sha: "e8695d3c9660a6338bb99a8e346522a2ec5130b920ac861e2f7d418d6a65d22a",
        },
        "predecessor-73224757" => Route {
            slot: 73_224_757,
            last: 73_231_504,
            accounts: "8U98BfmEcTwZrfqpK5SjrvQru6pWsz7Lp67kxsP6dTri",
            bank: "B4rYm22c9f7qqqKQTc3U75YqKsLfAefzwCgWcFQRhojy",
            poh: "9uaPwKJkSBFYCMJzfCSAKt7sZgK825K6BdFLiZscuNZ3",
            generation: 1_634_787_432_633_552,
            bytes: 2_088_267_089,
            generation_sha: "db9ec7083d76b4a97a8cfe09f65d2d932e634b9e6a6d910f28717d78eed977f5",
            vote_sha: "857c95eb0178844119f7b846733ec659d0e2c61437e18cadae79f1dc14ac9185",
        },
        _ => return Err("unregistered epoch 169 predecessor probe".into()),
    })
}

fn hex(value: &str, bytes: usize) -> bool {
    value.len() == bytes * 2
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn text(value: &Value) -> Result<&str> {
    value
        .as_str()
        .ok_or_else(|| "missing string in predecessor evidence".into())
}

fn reference(path: &Path, sha: &str) -> Value {
    json!({"path": path, "sha256": sha})
}

#[derive(Default)]
struct Evidence(Vec<(PathBuf, File, Identity)>);

impl Evidence {
    fn open(&mut self, path: &Path, digest: &str, owner: u32, cap: u64) -> Result<&mut File> {
        require(hex(digest, 32), "invalid predecessor evidence digest")?;
        let meta = fs::symlink_metadata(path)?;
        require(
            meta.is_file() && meta.size() <= cap,
            "invalid predecessor evidence file size",
        )?;
        let (file, stamp) = open_bound(path, digest)?;
        let info = file.metadata()?;
        require(
            info.uid() == owner
                && info.size() <= cap
                && if owner == 0 {
                    info.mode() & 0o222 == 0
                } else {
                    info.mode() & 0o777 == 0o600
                },
            "different predecessor evidence custody",
        )?;
        self.0.push((path.to_owned(), file, stamp));
        Ok(&mut self.0.last_mut().unwrap().1)
    }

    fn json(&mut self, path: &Path, digest: &str, owner: u32) -> Result<Value> {
        const LIMIT: u64 = 1 << 20;
        let file = self.open(path, digest, owner, LIMIT)?;
        file.seek(SeekFrom::Start(0))?;
        let mut bytes = Vec::new();
        file.take(LIMIT + 1).read_to_end(&mut bytes)?;
        require(
            bytes.len() as u64 <= LIMIT && format!("{:x}", Sha256::digest(&bytes)) == digest,
            "predecessor evidence bytes changed while parsing",
        )?;
        Ok(serde_json::from_slice(&bytes)?)
    }

    fn recheck(&self) -> Result<()> {
        for (path, file, stamp) in &self.0 {
            require(
                path.canonicalize()? == *path
                    && identity(file)? == *stamp
                    && identity(&File::open(path)?)? == *stamp,
                "predecessor evidence changed during the probe",
            )?;
        }
        Ok(())
    }
}

fn require_restore(
    route: &Route,
    restore: &Value,
    generation: &Value,
    vote: &Value,
    custody: &Value,
    archive: &Path,
) -> Result<()> {
    let uri = format!(
        "gs://mainnet-beta-ledger-us-ny5/73007829/hourly/{}#{}",
        archive.file_name().unwrap().to_string_lossy(),
        route.generation,
    );
    require(
        restore["schema"] == "horizon-169-generation-bootstrap-restored-v1"
            && restore["epoch"] == 169
            && restore["slot"] == route.slot
            && restore["path"] == json!(archive)
            && restore["replay_admitted"] == false
            && restore["publication_authorized"] == false
            && hex(text(&restore["invocation"])?, 16)
            && text(&restore["invocation"])? != "00000000000000000000000000000000"
            && text(&restore["exit_cursor"])?.starts_with("s="),
        "different generation restore acceptance",
    )?;
    require(
        generation["generation"] == route.generation.to_string()
            && generation["size"] == route.bytes
            && generation["storage_url"] == uri
            && vote["slot"] == route.slot
            && vote["bank_hash"] == route.bank
            && vote["last_blockhash"] == route.poh,
        "different generation or signed predecessor Bank witness",
    )?;
    require(
        custody["schema"] == "jetstreamer-bound-gcs-snapshot-restore-v1"
            && custody["snapshot_slot"] == route.slot
            && custody["generation"] == route.generation
            && custody["versioned_uri"] == uri
            && custody["destination"] == json!(archive)
            && custody["script_sha256"] == RESTORER_SHA
            && custody["remote_mutations"] == false
            && custody["r2_mutations"] == false
            && custody["file"] == restore["snapshot"]
            && custody["file"]["size"] == route.bytes
            && custody["file"]["uid"] == SOL
            && custody["file"]["mode"] == 0o600
            && custody["file"]["crc32c_base64"] == generation["crc32c_hash"]
            && custody["file"]["md5_base64"] == generation["md5_hash"]
            && hex(text(&custody["file"]["sha256"])?, 32),
        "different restored archive custody",
    )
}

fn deployment_member<'a>(deployment: &'a Value, name: &str) -> Result<&'a Value> {
    let members = deployment["members"]
        .as_array()
        .ok_or("missing sealed worker members")?;
    let mut matches = members.iter().filter(|member| member["name"] == name);
    let member = matches.next().ok_or("missing predecessor worker member")?;
    require(
        matches.next().is_none(),
        "duplicate predecessor worker member",
    )?;
    Ok(member)
}

fn require_worker(route: &Route, built: &Value, closed: &Value, sha: &str) -> Result<()> {
    require(
        built["source"] == WORKER_SOURCE
            && built["feature"] == format!("epoch169-v1-5-8-predecessor-{}", route.slot)
            && built["slot"] == route.slot
            && built["last"] == route.last
            && built["snapshot_loaded"] == false
            && built["replay_entries_sent"] == 0
            && built["release"]["sha256"] == sha
            && closed["terminal"]["UNIT"] == built["unit"]
            && closed["terminal"]["INVOCATION_ID"] == built["invocation"]
            && hex(text(&built["invocation"])?, 16)
            && closed["terminal"]["_PID"] == "1"
            && closed["terminal"]["_UID"] == "0"
            && closed["terminal"]["MESSAGE_ID"] == PID1_SUCCESS
            && closed["cgroup_drained"] == true
            && closed["replay_authorized"] == false
            && closed["publication_authorized"] == false,
        "different scoped native predecessor worker or build acceptance",
    )
}

struct Inputs {
    route: Route,
    snapshot: String,
    snapshot_sha: String,
    snapshot_identity: Identity,
    custody: String,
    custody_sha: String,
    worker: String,
    worker_sha: String,
    bindings: Value,
    evidence: Evidence,
}

fn inputs(mode: &str, restore_sha: &str, deployment_sha: &str) -> Result<Inputs> {
    let route = route(mode)?;
    let slot = route.slot;
    let state = Path::new(STATE);
    let restore_path = state.join(format!("BOOTSTRAP_RESTORED_{slot}.json"));
    let generation_path = state.join(format!("GENERATION_{slot}.json"));
    let vote_path = state.join(format!("BOOTSTRAP_VOTE_{slot}.json"));
    let staging =
        format!("/home/sol/.jetstreamer-private/epoch169-predecessor-snapshot-{slot}-20261203-v1");
    let custody = format!("{staging}/BOOTSTRAP_CUSTODY.json");
    let snapshot = format!("{staging}/snapshot-{slot}-{}.tar.zst", route.accounts);
    let archive = Path::new(&snapshot);
    let mut evidence = Evidence::default();

    let restore = evidence.json(&restore_path, restore_sha, 0)?;
    let generation_ref = reference(&generation_path, route.generation_sha);
    let vote_ref = reference(&vote_path, route.vote_sha);
    let custody_sha = text(&restore["custody"]["sha256"])?;
    require(
        restore["preview"]
            == reference(&state.join("PREDECESSOR_REPLAY_PREVIEW.json"), PREVIEW_SHA)
            && restore["generation"] == generation_ref
            && restore["signed_vote"] == vote_ref
            && restore["custody"] == reference(Path::new(&custody), custody_sha),
        "predecessor restore references do not match the signed source",
    )?;
    let generation = evidence.json(&generation_path, route.generation_sha, 0)?;
    let vote = evidence.json(&vote_path, route.vote_sha, 0)?;
    let custody_record = evidence.json(Path::new(&custody), custody_sha, SOL)?;
    require_restore(
        &route,
        &restore,
        &generation,
        &vote,
        &custody_record,
        archive,
    )?;

    let booking_path = Path::new(text(&restore["booking"]["path"])?);
    let booking_suffix = booking_path
        .file_name()
        .and_then(|name| name.to_str())
        .and_then(|name| name.strip_prefix(&format!("BOOTSTRAP_BOOKING_{slot}_")))
        .and_then(|name| name.strip_suffix(".json"));
    require(
        booking_path.parent() == Some(state)
            && booking_suffix.is_some_and(|name| {
                !name.is_empty() && name.bytes().all(|byte| byte.is_ascii_digit())
            }),
        "foreign predecessor restore booking path",
    )?;
    let booking = evidence.json(booking_path, text(&restore["booking"]["sha256"])?, 0)?;
    require(
        booking["preview"] == restore["preview"]
            && booking["archive"] == generation
            && booking["target"] == restore["path"]
            && booking["unit"] == restore["unit"]
            && booking["exclusive_lock_through_exit"] == true
            && booking["quote"]["fits"] == true
            && booking["replay_admitted"] == false
            && booking["publication_authorized"] == false,
        "different completed predecessor restore booking",
    )?;

    let snap = File::open(archive)?;
    let snapshot_identity = identity(&snap)?;
    let info = snap.metadata()?;
    let accepted = &restore["snapshot"];
    require(
        archive.canonicalize()? == archive
            && info.uid() == SOL
            && info.mode() & 0o777 == 0o600
            && accepted["device"] == info.dev()
            && accepted["inode"] == info.ino()
            && accepted["size"] == info.size()
            && accepted["mtime_ns"].as_i64().map(i128::from)
                == Some(i128::from(info.mtime()) * 1_000_000_000 + i128::from(info.mtime_nsec())),
        "local predecessor archive differs from the accepted generation inode",
    )?;

    let deployment = PathBuf::from(format!(
        "/var/lib/jetstreamer/horizon_runtime_data/epoch169-predecessor-{slot}-worker-20261203-v1"
    ));
    let seal_path = deployment.join("deployment-seal-receipt.json");
    let seal = evidence.json(&seal_path, deployment_sha, 0)?;
    require(
        seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && seal["destination"] == json!(deployment)
            && seal["sealer_sha256"] == SEALER_SHA
            && [
                "publication_authorized",
                "replay_launch_authorized",
                "remote_mutations",
                "r2_mutations",
            ]
            .iter()
            .all(|name| seal[*name] == false),
        "foreign predecessor worker deployment",
    )?;
    let built_member = deployment_member(&seal, "BUILT.json")?;
    let built_sha = text(&built_member["sha256"])?;
    let closed_sha = text(&deployment_member(&seal, "BUILD_ACCEPTED.json")?["sha256"])?;
    let worker_member = deployment_member(&seal, "v158-worker")?;
    let worker_sha = text(&worker_member["sha256"])?;
    let built = evidence.json(&deployment.join("BUILT.json"), built_sha, 0)?;
    let closed = evidence.json(&deployment.join("BUILD_ACCEPTED.json"), closed_sha, 0)?;
    require(
        closed["built"] == json!({"path": built_member["source"], "sha256": built_sha})
            && built["release"] == json!({"path": worker_member["source"], "sha256": worker_sha})
            && worker_member["mode"] == "0555",
        "worker seal names a different native build",
    )?;
    require_worker(&route, &built, &closed, worker_sha)?;
    let worker = deployment.join("v158-worker");
    require(
        evidence
            .open(&worker, worker_sha, 0, 64 << 20)?
            .metadata()?
            .mode()
            & 0o777
            == 0o555,
        "different predecessor worker executable mode",
    )?;

    Ok(Inputs {
        route,
        snapshot,
        snapshot_sha: text(&accepted["sha256"])?.to_owned(),
        snapshot_identity,
        custody,
        custody_sha: custody_sha.to_owned(),
        worker: worker
            .into_os_string()
            .into_string()
            .map_err(|_| "invalid scoped worker path")?,
        worker_sha: worker_sha.to_owned(),
        bindings: json!({
            "restore": reference(&restore_path, restore_sha),
            "generation": generation_ref,
            "signed_vote": vote_ref,
            "worker_deployment": reference(&seal_path, deployment_sha),
            "worker_build": reference(&deployment.join("BUILT.json"), built_sha),
        }),
        evidence,
    })
}

pub(super) fn check(mode: &str, restore_sha: &str, deployment_sha: &str) -> Result<Value> {
    let inputs = inputs(mode, restore_sha, deployment_sha)?;
    inputs.evidence.recheck()?;
    Ok(json!({
        "schema": "horizon-169-predecessor-probe-preflight-v1",
        "slot": inputs.route.slot,
        "evidence": inputs.bindings,
        "snapshot_sha256": inputs.snapshot_sha,
        "worker_sha256": inputs.worker_sha,
        "probe_started": false,
        "replay_authorized": false,
    }))
}

pub(super) fn run(
    mode: &str,
    restore_sha: &str,
    deployment_sha: &str,
    ledger: &str,
    scratch: &str,
) -> Result<Value> {
    let inputs = inputs(mode, restore_sha, deployment_sha)?;
    let scope = Scope {
        slot: inputs.route.slot,
        snapshot: &inputs.snapshot,
        snapshot_sha: &inputs.snapshot_sha,
        snapshot_identity: Some(inputs.snapshot_identity),
        custody: &inputs.custody,
        custody_sha: &inputs.custody_sha,
        bank: Some(inputs.route.bank),
        accounts: inputs.route.accounts,
        poh: inputs.route.poh,
        schema: "horizon-169-predecessor-native-bootstrap-v1",
    };
    let mut result = run_probe(&scope, &inputs.worker, &inputs.worker_sha, ledger, scratch)?;
    inputs.evidence.recheck()?;
    result["evidence"] = inputs.bindings;
    result["replay_authorized"] = json!(false);
    result["publication_authorized"] = json!(false);
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_restores_bind_their_generation_and_signed_bank() {
        for mode in ["predecessor-73177185", "predecessor-73224757"] {
            let route = route(mode).unwrap();
            let archive = PathBuf::from(format!(
                "snapshot-{}-{}.tar.zst",
                route.slot, route.accounts
            ));
            let uri = format!(
                "gs://mainnet-beta-ledger-us-ny5/73007829/hourly/{}#{}",
                archive.display(),
                route.generation
            );
            let generation = json!({
                "generation": route.generation.to_string(), "size": route.bytes, "storage_url": uri,
                "crc32c_hash": "AAAAAA==", "md5_hash": "AAAAAAAAAAAAAAAAAAAAAA=="
            });
            let vote =
                json!({"slot": route.slot, "bank_hash": route.bank, "last_blockhash": route.poh});
            let snapshot = json!({
                "size": route.bytes, "uid": SOL, "mode": 0o600, "sha256": "a".repeat(64),
                "crc32c_base64": "AAAAAA==", "md5_base64": "AAAAAAAAAAAAAAAAAAAAAA=="
            });
            let restore = json!({
                "schema": "horizon-169-generation-bootstrap-restored-v1", "epoch": 169,
                "slot": route.slot, "path": archive, "replay_admitted": false, "publication_authorized": false,
                "invocation": "1".repeat(32), "exit_cursor": "s=sealed", "snapshot": snapshot,
            });
            let custody = json!({
                "schema": "jetstreamer-bound-gcs-snapshot-restore-v1", "snapshot_slot": route.slot,
                "generation": route.generation, "versioned_uri": uri, "destination": archive,
                "script_sha256": RESTORER_SHA, "remote_mutations": false, "r2_mutations": false,
                "file": snapshot,
            });
            let accepts = |restore: &Value, generation: &Value, vote: &Value, custody: &Value| {
                require_restore(&route, restore, generation, vote, custody, &archive).is_ok()
            };
            assert!(accepts(&restore, &generation, &vote, &custody));
            for key in ["generation", "size", "storage_url"] {
                let mut wrong = generation.clone();
                wrong[key] = json!("foreign");
                assert!(!accepts(&restore, &wrong, &vote, &custody));
            }
            for key in ["slot", "bank_hash", "last_blockhash"] {
                let mut wrong = vote.clone();
                wrong[key] = json!("foreign");
                assert!(!accepts(&restore, &generation, &wrong, &custody));
            }
            let mut wrong = custody.clone();
            wrong["file"]["sha256"] = json!("b".repeat(64));
            assert!(!accepts(&restore, &generation, &vote, &wrong));
            let mut wrong = restore.clone();
            wrong["replay_admitted"] = json!(true);
            assert!(!accepts(&wrong, &generation, &vote, &custody));
        }
    }

    #[test]
    fn predecessor_workers_are_exactly_scoped_and_pid1_closed() {
        let left = route("predecessor-73177185").unwrap();
        let right = route("predecessor-73224757").unwrap();
        assert!(route("repair-73231504").is_err());
        assert!(route("predecessor-73184041").is_err());
        assert!(crate::ORIGINAL.snapshot_identity.is_none());
        assert!(crate::REPAIR.snapshot_identity.is_none());
        let sha = "a".repeat(64);
        let unit = "horizon-169-predecessor-worker-build-frozen.service";
        let iid = "1".repeat(32);
        let closed = json!({
            "terminal": {
                "UNIT": unit, "INVOCATION_ID": iid, "MESSAGE_ID": PID1_SUCCESS, "_PID": "1", "_UID": "0",
            },
            "cgroup_drained": true, "replay_authorized": false, "publication_authorized": false,
        });
        for (route, other) in [(&left, &right), (&right, &left)] {
            let built = json!({
                "source": WORKER_SOURCE, "feature": format!("epoch169-v1-5-8-predecessor-{}", route.slot),
                "slot": route.slot, "last": route.last, "snapshot_loaded": false, "replay_entries_sent": 0,
                "release": {"sha256": sha}, "unit": unit, "invocation": iid,
            });
            assert!(require_worker(route, &built, &closed, &sha).is_ok());
            assert!(require_worker(other, &built, &closed, &sha).is_err());
            assert!(require_worker(route, &built, &closed, &"b".repeat(64)).is_err());
            let mut wrong = closed.clone();
            wrong["terminal"]["INVOCATION_ID"] = json!("2".repeat(32));
            assert!(require_worker(route, &built, &wrong, &sha).is_err());
            let mut wrong = built.clone();
            wrong["last"] = json!(route.last + 1);
            assert!(require_worker(route, &wrong, &closed, &sha).is_err());
        }
    }
}
