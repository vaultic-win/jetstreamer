//! Native admission and held launcher for the private epoch 169 bridge.

mod scope;

use anyhow::{Context, Result, ensure};
use scope::{OUTPUT_CAP, RECEIPTS, RUN, STATE, UNIT, WORKER_VMAS};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    io::{self, Read, Write},
    os::unix::{
        fs::{MetadataExt, OpenOptionsExt},
        process::CommandExt,
    },
    path::{Path, PathBuf},
    process::Command,
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

#[cfg(not(feature = "epoch169-short-repair"))]
const FIRST: u64 = 73_184_042;
const LAST: u64 = 73_238_440;
const SLOTS: u64 = LAST - FIRST + 1;
#[cfg(not(feature = "epoch169-short-repair"))]
const ALIAS: &str = "/run/horizon-169-bridge-73184041";
#[cfg(not(feature = "epoch169-short-repair"))]
const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch169-overlap-73184041-intake-20261202-v1/snapshot-73184041-jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ.tar.zst";
#[cfg(not(feature = "epoch169-short-repair"))]
const SNAPSHOT_SHA: &str = "2c2addcfa16d757ab6a885656e1a7e4da5ce1da6c39aa4d9de348cb348b03990";
#[cfg(not(feature = "epoch169-short-repair"))]
const CUSTODY_SHA: &str = "8a121f4c8d1f503193c8f4ecb08fa276535ca06b4b331cf164efcf3e1d2d60d3";
const GENESIS_SHA: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
#[cfg(not(feature = "epoch169-short-repair"))]
const PARENT_SHA: &str = "19f790e65be2247f4e5854e43823a4bbefb60e763dfd9cc8d03739c5b32ed278";
#[cfg(not(feature = "epoch169-short-repair"))]
const WORKER_SHA: &str = "f3b1b884640a57a18c9c4ddeb068f7ae8798d3f5e63c10ab8715197af1b7f987";
#[cfg(not(feature = "epoch169-short-repair"))]
const PARENT_SEAL: &str = "ea79e8561052f77f90f657a194a042795938a4c54ccbbc6c6f47c1afba61578d";
#[cfg(not(feature = "epoch169-short-repair"))]
const WORKER_SEAL: &str = "049883fbb33bf2c9ba2a4febef9b6454ae72f502c2e393414281c28c244cc482";
#[cfg(not(feature = "epoch169-short-repair"))]
const PREFIX_SOURCE: &str = "af9f54f33da5d4fed061ab696495a9067c42c76933ebcbad01b72942389a77e4";
#[cfg(not(feature = "epoch169-short-repair"))]
const BOOT_BANK: &str = "DrW7vcEKy19m4ymD5F7MnexqbKz4q4t3jLpqAApZ6v1E";
#[cfg(not(feature = "epoch169-short-repair"))]
const BOOT_ACCOUNTS: &str = "jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ";
#[cfg(not(feature = "epoch169-short-repair"))]
const BOOT_POH: &str = "3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz";
const OUT_NAME: &str = "epoch-169-through-73238440.jet";
#[cfg(not(feature = "epoch169-short-repair"))]
const GUARD: &str = "horizon-guard-169-bridge-73184041-20261202-v1.service";
#[cfg(not(feature = "epoch169-short-repair"))]
const TERMINAL_UNIT: &str = "horizon-bridge-terminal-73184041-20261202-v1.service";
#[cfg(not(feature = "epoch169-short-repair"))]
const GUARD_TIMER: &str = "horizon-guard-169-bridge-73184041-20261202-v1.timer";
const DONE: &str = "7ad2d189f7e94e70a38c781354912448";
#[cfg(not(feature = "epoch169-short-repair"))]
const STARTED: &str = "39f53479d3a045ac8e11786248231fbf";
const OUTPUT_CONTROL: u64 = 64 << 20;
const SCRATCH: u64 = 44 << 30;
const PRODUCER_RAM: u64 = 56 << 30;
const GUARD_RAM: u64 = 1 << 30;
const PRECHARGED_PRODUCER_RAM: u64 = 48 << 30;
#[cfg(not(feature = "epoch169-short-repair"))]
const PRECHARGED_RAM: u64 = PRECHARGED_PRODUCER_RAM + GUARD_RAM;
#[cfg(feature = "epoch169-short-repair")]
const PRECHARGED_RAM: u64 = PRODUCER_RAM + GUARD_RAM;
const BRIDGE_EXTRA_RAM: u64 = PRODUCER_RAM + GUARD_RAM - PRECHARGED_RAM;
const TAIL_UNIT: &str = "horizon-qualify-169-signed-final-tail-20261202-v1.service";
const TAIL_IID: &str = "cf8d31163712480f90f368774ead7d51";
const TAIL_LEASE_SHA: &str = "3db86882f9b7d8ba01839b5c5199bbf7a4214c33f5ec6b56fb075d26fb5dcd1a";
const TAIL_TERMINAL_SHA: &str = "ef048ce91ce4368399059a4b0a96eaf4fe711092d834e4bf04f4a57070fb4891";
const PROTECTED_RAM: u64 = (8 + 7) << 30;
const PRODUCER_CPU: u64 = 2_000_000;
const GUARD_CPU: u64 = 1_000_000;
#[cfg(not(feature = "epoch169-short-repair"))]
const RUNTIME: u64 = 16 * 3600;
#[cfg(not(feature = "epoch169-short-repair"))]
const ACCOUNT: &str = "epoch169_bridge_accounting";
#[cfg(not(feature = "epoch169-short-repair"))]
const SCRATCH_IMAGE: &str =
    "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1.scratch.ext4";
#[cfg(not(feature = "epoch169-short-repair"))]
const EPOCH_HASHES: &str = concat!(
    "snapshot-73184041-jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ.tar.zst\n",
    "snapshot-73238440-GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5.tar.zst\n",
);
#[cfg(feature = "epoch169-short-repair")]
use scope::*;
#[cfg(not(feature = "epoch169-short-repair"))]
const SNAPSHOT_BYTES: u64 = 2_069_409_395;
#[cfg(not(feature = "epoch169-short-repair"))]
const BOOT_SCHEMA: &str = "horizon-169-bridge-native-bootstrap-v1";
#[cfg(not(feature = "epoch169-short-repair"))]
const PARENT_DIR: &str = "parent-v1";
#[cfg(not(feature = "epoch169-short-repair"))]
const WORKER_DIR: &str = "worker-v1";
#[cfg(not(feature = "epoch169-short-repair"))]
const ADMISSION_DIR: &str = "guard-tools-v2";

const INDEXES: [(&str, u64); 3] = [
    (
        "168/epoch-168-bafyreigrdukjoi2647fzy7dbzbxcqygm54vogb6pbhhjhi6lowooruvnxa-mainnet-slot-to-cid.index",
        15_210_704,
    ),
    (
        "169/epoch-169-bafyreibnyugrtsptq5qsj6tdweurgpzl55f75t7ku5r7wpxtia6e7gojbm-mainnet-slot-to-cid.index",
        15_250_890,
    ),
    (
        "169/epoch-169-bafyreibnyugrtsptq5qsj6tdweurgpzl55f75t7ku5r7wpxtia6e7gojbm-mainnet-cid-to-offset-and-size.index",
        4_322_853_290,
    ),
];

#[derive(Clone, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(deny_unknown_fields)]
struct Pin {
    path: PathBuf,
    sha256: String,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Scope {
    schema: String,
    prefix: Pin,
    bootstrap: Pin,
    prefix_exit: Pin,
    bootstrap_exit: Pin,
}

#[cfg(not(feature = "epoch169-short-repair"))]
struct Proof {
    unit: &'static str,
    file: &'static str,
    exit: &'static str,
    booking: &'static str,
}

#[cfg(not(feature = "epoch169-short-repair"))]
const PREFIX: Proof = Proof {
    unit: "horizon-169-bridge-prefix-check-20261202-v1.service",
    file: "PREFIX_PROOF.json",
    exit: "PREFIX_PROOF_PID1.json",
    booking: "PREFIX_VERIFICATION_BOOKING.json",
};
#[cfg(not(feature = "epoch169-short-repair"))]
const BOOTSTRAP: Proof = Proof {
    unit: "horizon-169-bridge-bank-probe-disk-20261202-v3.service",
    file: "BOOTSTRAP_PROOF.json",
    exit: "BOOTSTRAP_PROOF_PID1.json",
    booking: "DISK_BANK_PROBE_PRECHARGED_BOOKING.json",
};

fn hex(value: &str, len: usize) -> bool {
    value.len() == len
        && value
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        && value.bytes().any(|b| b != b'0')
}

fn state(name: &str) -> PathBuf {
    Path::new(STATE).join(name)
}

fn dest() -> PathBuf {
    Path::new(RUN).join("v158")
}

fn asset(path: &Path, byte_limit: u64, sealed: bool) -> Result<Vec<u8>> {
    asset_with_custody(path, byte_limit, sealed.then_some(0o222))
}

fn asset_with_custody(path: &Path, byte_limit: u64, writable_mask: Option<u32>) -> Result<Vec<u8>> {
    let named = path.symlink_metadata()?;
    ensure!(
        path.is_absolute()
            && path.canonicalize()? == path
            && named.is_file()
            && named.nlink() == 1
            && named.len() > 0
            && named.len() <= byte_limit
            && writable_mask.is_none_or(|mask| named.uid() == 0 && named.mode() & mask == 0),
        "foreign bridge asset {}",
        path.display()
    );
    let fd = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let id = |m: &fs::Metadata| {
        (
            m.dev(),
            m.ino(),
            m.len(),
            m.mtime(),
            m.mtime_nsec(),
            m.ctime(),
            m.ctime_nsec(),
        )
    };
    ensure!(
        id(&named) == id(&fd.metadata()?),
        "asset changed before open"
    );
    let mut bytes = Vec::new();
    (&fd).take(byte_limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == named.len()
            && id(&named) == id(&fd.metadata()?)
            && id(&named) == id(&path.symlink_metadata()?),
        "asset changed during read"
    );
    Ok(bytes)
}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn frozen(path: PathBuf, limit: u64) -> Result<Pin> {
    Ok(Pin {
        sha256: digest(&asset(&path, limit, true)?),
        path,
    })
}

fn bound(pin: &Pin, max: u64) -> Result<Vec<u8>> {
    check_digest(pin, asset(&pin.path, max, true)?)
}

fn check_digest(pin: &Pin, bytes: Vec<u8>) -> Result<Vec<u8>> {
    ensure!(
        hex(&pin.sha256, 64) && digest(&bytes) == pin.sha256,
        "changed digest at {}",
        pin.path.display()
    );
    Ok(bytes)
}

fn fixed(path: PathBuf, hash: &str, max: u64) -> Result<Vec<u8>> {
    bound(
        &Pin {
            path,
            sha256: hash.to_owned(),
        },
        max,
    )
}

fn field<'a>(value: &'a Value, key: &str) -> Result<&'a str> {
    value[key]
        .as_str()
        .with_context(|| format!("missing text field {key}"))
}

fn count(value: &Value, key: &str) -> Result<u64> {
    value[key]
        .as_u64()
        .with_context(|| format!("missing integer field {key}"))
}

fn is_bootstrap(value: &Value) -> bool {
    value["slot"] == FIRST - 1
        && value["bank_hash"] == BOOT_BANK
        && value["accounts_hash"] == BOOT_ACCOUNTS
        && value["last_blockhash"] == BOOT_POH
        && value["tick_height"] == (FIRST * 64)
        && value["slot_complete"] == true
        && value["write_count"] == 0
        && ["capitalization", "transaction_count", "next_write_version"]
            .into_iter()
            .all(|key| value[key].as_u64().is_some_and(|n| n > 0))
}

fn bootstrap_invariant(boot: &Value) -> bool {
    boot["schema"] == BOOT_SCHEMA
        && boot["worker_sha256"] == WORKER_SHA
        && boot["snapshot_sha256"] == SNAPSHOT_SHA
        && boot["custody_sha256"] == CUSTODY_SHA
        && boot["genesis_sha256"] == GENESIS_SHA
        && boot["entry_requests_sent"] == 0
        && boot["natural_worker_exit"] == true
        && is_bootstrap(&boot["checkpoint"])
        && exact_boot_counters(&boot["checkpoint"])
}

#[cfg(not(feature = "epoch169-short-repair"))]
fn prefix_invariant(prefix: &Value) -> bool {
    prefix["schema"] == "horizon-epoch169-private-selected-prefix-evidence-v1"
        && prefix["source_archive_sha256"] == PREFIX_SOURCE
        && prefix["first_slot"] == 73_008_000
        && prefix["last_slot"] == FIRST - 1
        && prefix["terminal_blockhash"] == BOOT_POH
        && prefix["raw_end_exclusive"] == 53_841_982_802u64
        && prefix["independently_decoded"] == true
        && prefix["physical_archive_bytes_written"] == 0
        && prefix["selected_archive_bytes"]
            .as_u64()
            .is_some_and(|n| 0 < n && n < 50_432_191_681)
        && ["selected_archive_sha256", "selected_semantic_sha256"]
            .into_iter()
            .all(|key| field(prefix, key).is_ok_and(|s| hex(s, 64)))
}

#[cfg(not(feature = "epoch169-short-repair"))]
fn closure(proof: &Proof, pin: &Pin, exit: &Pin) -> Result<()> {
    ensure!(
        exit.path == state(proof.exit) && pin.path == state(proof.file),
        "foreign proof or closure path"
    );
    let record: Value = serde_json::from_slice(&bound(exit, 32 << 10)?)?;
    let iid = field(&record, "invocation")?;
    let booking: Pin = serde_json::from_value(record["booking"].clone())?;
    let status = &record["pid1_success"];
    let start = &record["start"];
    ensure!(
        hex(iid, 32)
            && record["unit"] == proof.unit
            && record["proof"] == json!(pin)
            && record["publication_authorized"] == false
            && status
                == &json!({"Id":proof.unit,"InvocationID":iid,"ActiveState":"active","SubState":"exited",
                                "MainPID":"0","Result":"success","ExecMainStatus":"0"})
            && start["INVOCATION_ID"] == iid
            && start["UNIT"] == proof.unit
            && start["_PID"] == "1"
            && start["MESSAGE_ID"] == STARTED
            && booking.path == state(proof.booking),
        "unaccepted independent bridge proof invocation"
    );
    let booking: Value = serde_json::from_slice(&bound(&booking, 32 << 10)?)?;
    ensure!(
        booking["unit"] == proof.unit,
        "wrong booking for independent bridge proof"
    );
    if proof.unit == BOOTSTRAP.unit {
        ensure!(
            booking["kernel_swap_max"] == 0
                && booking["resource_credit_bytes"] == 0
                && booking["caps"]
                    == json!({"cpu":2_000_000,"memory":16u64<<30,
                "runtime_seconds":2_700,"scratch":SCRATCH})
                && booking["additional_memory_bytes"] == 0
                && booking["reused_reserved_memory_bytes"] == 16u64 << 30
                && booking["accounted_existing_producer_bytes"] == PRECHARGED_PRODUCER_RAM
                && booking["prior_reservation_lease"]["sha256"] == TAIL_LEASE_SHA
                && booking["prior_reservation_terminal"]["MESSAGE_ID"] == DONE
                && booking["prior_failure"]["InvocationID"] == "2ab4f8240f244b8ba55d34400ffce0b3"
                && booking["prior_failure"]["Result"] == "oom-kill"
                && booking["pins"]["worker"]
                    == json!({"path":state("worker-v1/v158-worker"),"sha256":WORKER_SHA})
                && booking["pins"]["probe"]["sha256"]
                    == "49d0310b94087efa628190d8aa7d19ed76488abd3de0d55fbc42582178726fea"
                && booking["pins"]["genesis"]["sha256"] == GENESIS_SHA,
            "wrong disk-backed Bank retry booking"
        );
    }
    Ok(())
}

#[cfg(not(feature = "epoch169-short-repair"))]
fn validate_proofs(scope: &Scope) -> Result<Value> {
    ensure!(
        scope.schema == "horizon-169-archive-bridge-scope-v1"
            && scope.prefix.path == state(PREFIX.file)
            && scope.bootstrap.path == state(BOOTSTRAP.file)
            && scope.prefix_exit.path == state(PREFIX.exit)
            && scope.bootstrap_exit.path == state(BOOTSTRAP.exit)
            && hex(&scope.prefix_exit.sha256, 64)
            && hex(&scope.bootstrap_exit.sha256, 64),
        "foreign bridge proof scope"
    );
    let prefix = serde_json::from_slice(&bound(&scope.prefix, 32 << 10)?)?;
    let boot: Value = serde_json::from_slice(&bound(&scope.bootstrap, 32 << 10)?)?;
    ensure!(
        prefix_invariant(&prefix) && bootstrap_invariant(&boot),
        "native bridge proof tuple changed"
    );
    Ok(boot["checkpoint"].clone())
}

#[cfg(not(feature = "epoch169-short-repair"))]
fn check_scope(scope: &Scope) -> Result<Value> {
    let bootstrap = validate_proofs(scope)?;
    closure(&PREFIX, &scope.prefix, &scope.prefix_exit)?;
    closure(&BOOTSTRAP, &scope.bootstrap, &scope.bootstrap_exit)?;
    Ok(bootstrap)
}

#[cfg(not(feature = "epoch169-short-repair"))]
fn create_scope() -> Result<Scope> {
    let scope = Scope {
        schema: "horizon-169-archive-bridge-scope-v1".into(),
        prefix: frozen(state(PREFIX.file), 32 << 10)?,
        bootstrap: frozen(state(BOOTSTRAP.file), 32 << 10)?,
        prefix_exit: frozen(state(PREFIX.exit), 32 << 10)?,
        bootstrap_exit: frozen(state(BOOTSTRAP.exit), 32 << 10)?,
    };
    check_scope(&scope)?;
    fixed(
        state(&format!("{PARENT_DIR}/deployment-seal-receipt.json")),
        PARENT_SEAL,
        32 << 10,
    )?;
    fixed(
        state(&format!("{WORKER_DIR}/deployment-seal-receipt.json")),
        WORKER_SEAL,
        32 << 10,
    )?;
    Ok(scope)
}

#[cfg(feature = "epoch169-short-repair")]
#[path = "repair_admission.rs"]
mod repair;

#[cfg(feature = "epoch169-short-repair")]
use repair::{check_scope, create_scope, exact_boot_counters, validate_projected_proofs};

#[cfg(not(feature = "epoch169-short-repair"))]
fn exact_boot_counters(_checkpoint: &Value) -> bool {
    true
}

#[cfg(not(feature = "epoch169-short-repair"))]
fn validate_projected_proofs(scope: &Scope) -> Result<Value> {
    validate_proofs(scope)
}

fn read_scope(hash: &str, path: PathBuf) -> Result<Scope> {
    Ok(serde_json::from_slice(&fixed(path, hash, 32 << 10)?)?)
}

fn node_args() -> Vec<String> {
    let dest = dest().display().to_string();
    vec![
        "169".into(),
        dest.clone(),
        "--verify".into(),
        format!("--qualification-end-slot={LAST}"),
        format!("--snapshot-archive={SNAPSHOT}"),
        format!("--epoch-hashes={dest}/epoch-hashes-169-bridge.txt"),
        format!("--horizon-output={dest}/{OUT_NAME}"),
        format!("--replay-scratch={dest}/scratch"),
    ]
}

fn exact_service() -> Result<String> {
    let invocation = env::var("INVOCATION_ID")?;
    let status = fs::metadata("/proc/self")?;
    ensure!(
        hex(&invocation, 32)
            && (status.uid(), status.gid()) == (1001, 1003)
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{UNIT}"),
        "gate requires the exact non-root PID 1 service"
    );
    Ok(invocation)
}

fn missing(path: &Path) -> Result<bool> {
    match path.symlink_metadata() {
        Ok(_) => Ok(false),
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(true),
        Err(e) => Err(e.into()),
    }
}

fn hold(hash: &str) -> Result<()> {
    let invocation = exact_service()?;
    let alias = Path::new(ALIAS);
    let scope = read_scope(hash, alias.join("scope.json"))?;
    validate_projected_proofs(&scope)?;
    let cgroup = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    for (property, value) in [
        ("cpu.max", "200000 100000".into()),
        ("memory.max", PRODUCER_RAM.to_string()),
        ("memory.high", (52u64 << 30).to_string()),
        ("memory.swap.max", "0".into()),
        ("pids.max", "1024".into()),
    ] {
        ensure!(
            fs::read_to_string(cgroup.join(property))?.trim() == value,
            "different bridge {property}"
        );
    }
    let node = alias.join("jetstreamer-node");
    let worker = alias.join("v158-worker");
    fixed(node.clone(), PARENT_SHA, 80 << 20)?;
    fixed(worker.clone(), WORKER_SHA, 10 << 20)?;
    let goal = dest();
    let snapshot = Path::new(SNAPSHOT);
    ensure!(
        snapshot.symlink_metadata()?.is_file() && snapshot.metadata()?.len() == SNAPSHOT_BYTES,
        "different bridge snapshot"
    );
    check_scratch_mount(&goal)?;
    let _indexes = check_inputs(&goal)?;
    for name in [
        OUT_NAME,
        "epoch-169-through-73238440.jet.segment.json",
        "epoch-169-through-73238440.jet.sha256",
        "genesis.bin",
    ] {
        ensure!(
            missing(&goal.join(name))?,
            "preexisting bridge member {name}"
        );
    }
    let permit = alias.join("barrier/allow");
    let deadline = Instant::now() + Duration::from_secs(600);
    eprintln!("epoch 169 bridge held for the exact first guard and postguard grant: {invocation}");
    while Instant::now() < deadline {
        if !missing(&permit)? {
            ensure!(
                asset(&permit, 32, true)? == invocation.as_bytes(),
                "stale bridge release"
            );
            let grant: Value =
                serde_json::from_slice(&asset(&alias.join("barrier/GRANT.json"), 32 << 10, true)?)?;
            ensure!(
                grant["schema"] == "horizon-169-archive-bridge-grant-v1"
                    && grant["unit"] == UNIT
                    && grant["iid"] == invocation
                    && grant["pid"] == std::process::id()
                    && grant["scope"]
                        == json!(parse_pin(state("SCOPE.json").to_str().unwrap(), hash))
                    && grant["publication_authorized"] == false
                    && grant["resource_credit_bytes"] == 0,
                "release does not bind the exact held producer and bridge scope"
            );
            validate_projected_proofs(&scope)?;
            return Err(Command::new(node)
                .args(node_args())
                .env_clear()
                .env("INVOCATION_ID", invocation)
                .env("PATH", "/usr/local/bin:/usr/bin")
                .env("HOME", "/home/sol")
                .env("JETSTREAMER_ARCHIVE_BACKEND", "http")
                .env(
                    "JETSTREAMER_HTTP_BASE_URL",
                    "https://files.old-faithful.net/",
                )
                .env(
                    "JETSTREAMER_COMPACT_INDEX_BASE_URL",
                    "https://files.old-faithful.net/",
                )
                .env("JETSTREAMER_NETWORK_CAPACITY_MB", "1024")
                .env("JETSTREAMER_CLEAR_ACCOUNTS_ON_START", "true")
                .env("JETSTREAMER_LOAD_FROM_DIR", "0")
                .env("JETSTREAMER_ENFORCE_ARCHIVE_HASH", "1")
                .env("JETSTREAMER_VERIFY_SNAPSHOTS", "1")
                .env("JETSTREAMER_SKIP_SNAPSHOT_VERIFY", "0")
                .env("JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS", "0")
                .env("JETSTREAMER_HISTORICAL_REAP_TIMEOUT_SECS", "600")
                .env("TMPDIR", goal.join("tmp"))
                .env("RUST_LOG", "info,solana_metrics=off")
                .envs(
                    [
                        "JETSTREAMER_THREADS",
                        "JETSTREAMER_RIPGET_THREADS",
                        "JETSTREAMER_HISTORICAL_POH_THREADS",
                        "SOLANA_RAYON_THREADS",
                        "RAYON_NUM_THREADS",
                        "TOKIO_WORKER_THREADS",
                    ]
                    .map(|name| (name, "2")),
                )
                .env("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME", "1")
                .env("JETSTREAMER_HISTORICAL_WORKER_V1_5_8", worker)
                .env("HORIZON169_BRIDGE_PREFIX_PROOF_SHA256", scope.prefix.sha256)
                .env(
                    "HORIZON169_BRIDGE_BOOTSTRAP_PROOF_SHA256",
                    scope.bootstrap.sha256,
                )
                .exec()
                .into());
        }
        thread::sleep(Duration::from_millis(200));
    }
    anyhow::bail!("epoch 169 bridge held gate expired")
}

fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}

fn profile() -> Value {
    json!({"unit": UNIT, "range":[FIRST,LAST], "positions":SLOTS, "root":RUN, "archive":dest().join(OUT_NAME),
        "producer":{"cpu_micros":PRODUCER_CPU,"memory_max_bytes":PRODUCER_RAM,"memory_high_bytes":52u64<<30,
                    "memory_swap_max_bytes":0,"tasks_max":1024,"runtime_seconds":RUNTIME},
        "guard":{"cpu_micros":GUARD_CPU,"memory_max_bytes":GUARD_RAM,"unit":GUARD,"timer":GUARD_TIMER,
                 "maximum_worker_vmas":WORKER_VMAS,"receipt_directory":RECEIPTS,"maximum_root_physical_bytes":OUTPUT_CAP},
        "scratch":{"bytes": SCRATCH, "path":dest().join("scratch"),"filesystem":"ext4"},
        "output_maximum_bytes":OUTPUT_CAP,"control_maximum_bytes":OUTPUT_CONTROL,"protected_auxiliary_ram":PROTECTED_RAM,
        "resource_credit_bytes":0,"publication_authorized":false})
}

fn command(binary: &str, args: &[&str]) -> Result<String> {
    let result = Command::new(binary).args(args).output()?;
    ensure!(
        result.status.success(),
        "{binary}: {}",
        String::from_utf8_lossy(&result.stderr)
    );
    Ok(String::from_utf8(result.stdout)?)
}

fn manager(unit: &str) -> Result<Value> {
    let rows = command(
        "/usr/bin/systemctl",
        &[
            "show",
            unit,
            "-pId,ActiveState,SubState,MainPID,ControlPID,InvocationID,ControlGroup,Job,Result,NRestarts,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec",
        ],
    )?;
    let mut value = serde_json::Map::new();
    for row in rows.lines() {
        let (key, field) = row.split_once('=').context("malformed unit property")?;
        ensure!(
            value.insert(key.into(), json!(field)).is_none(),
            "duplicated unit property"
        );
    }
    ensure!(value["Id"] == unit, "different unit manager identity");
    Ok(Value::Object(value))
}

fn drained(unit: &str, row: &Value) -> Result<()> {
    let events = Path::new("/sys/fs/cgroup/system.slice")
        .join(unit)
        .join("cgroup.events");
    let populated = match fs::read_to_string(events) {
        Ok(raw) => {
            ensure!(
                raw.lines().any(|line| line == "populated 0"),
                "{unit} cgroup is still populated"
            );
            false
        }
        Err(error) if error.kind() == io::ErrorKind::NotFound => false,
        Err(error) => return Err(error.into()),
    };
    ensure!(
        !populated
            && matches!(
                row["ActiveState"].as_str(),
                Some("inactive" | "failed" | "active")
            )
            && (row["ActiveState"] != "active" || row["SubState"] == "exited")
            && row["MainPID"]
                .as_str()
                .is_none_or(|s| matches!(s, "" | "0"))
            && row["ControlPID"]
                .as_str()
                .is_none_or(|s| matches!(s, "" | "0"))
            && row["Job"].as_str().is_none_or(str::is_empty),
        "{unit} is undrained"
    );
    Ok(())
}

fn root_capacity() -> Result<(u64, u64)> {
    let raw = fs::read_to_string("/proc/meminfo")?;
    let mem = raw
        .lines()
        .find_map(|line| line.strip_prefix("MemAvailable:"))
        .context("missing MemAvailable")?;
    let kib = mem
        .split_whitespace()
        .next()
        .context("empty MemAvailable")?
        .parse::<u64>()?;
    let mut info = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    // The literal is a NUL-terminated absolute pathname and the kernel initializes info on success.
    if unsafe { libc::statvfs(c"/home/sol".as_ptr(), info.as_mut_ptr()) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    let info = unsafe { info.assume_init() };
    Ok((
        info.f_bavail
            .checked_mul(info.f_frsize)
            .context("HOME overflow")?,
        kib.checked_mul(1024).context("RAM overflow")?,
    ))
}

fn retained_replay_allocation(roster: &Value) -> Result<()> {
    let tail = &roster["signed_tail_169_accounting"];
    let last = &tail["owner"];
    let cap = &roster["base_169"]["native"]["adjacent_169_effective_cap"];
    ensure!(
        tail["charged"] == true
            && tail["phase"] == "terminal"
            && tail["additional_ram"] == 0
            && tail["resident_bytes"] == 0
            && last["phase"] == "terminal"
            && last["invocation_id"] == TAIL_IID
            && last["unit"]["Id"] == TAIL_UNIT
            && last["unit"]["MainPID"] == "0"
            && last["unit"]["ControlGroup"] == ""
            && last["lease"]["sha256"] == TAIL_LEASE_SHA
            && last["signed_terminal"]["sha256"] == TAIL_TERMINAL_SHA
            && last["terminal"]["MESSAGE_ID"] == DONE
            && cap["selected"] == true
            && cap["producer_max"] == PRECHARGED_PRODUCER_RAM
            && cap["guard_max"] == GUARD_RAM
            && cap["resource_credit_bytes"] == 0,
        "epoch 169's prepaid replay allocation is not vacant and fully charged"
    );
    #[cfg(feature = "epoch169-short-repair")]
    repair::require_charged_original(roster)?;
    Ok(())
}

fn fit(payload: &Value, stamp: u64, free: (u64, u64), already_debited: bool) -> Result<Value> {
    let roster = &payload["roster"];
    retained_replay_allocation(roster)?;
    let physical = &payload["physical"];
    let cpu = &payload["cpu"];
    let probe_age = stamp as f64 + 1.0
        - roster["recorded_unix_seconds"]
            .as_f64()
            .context("missing native roster time")?;
    let actors = roster["base_169"]["native"]["observed_actors"]
        .as_array()
        .context("missing replay actors")?;
    let lanes = physical["lanes"]
        .as_array()
        .context("missing native disk lanes")?;
    let owner_keys =
        |rows: &[Value], key: &str| -> Result<std::collections::BTreeSet<(u64, String, String)>> {
            rows.iter()
                .map(|row| {
                    Ok((
                        count(row, "epoch")?,
                        field(row, "unit")?.to_owned(),
                        field(row, key)?.to_owned(),
                    ))
                })
                .collect()
        };
    let actor_ids = owner_keys(actors, "invocation_id")?;
    let bridge = &roster[ACCOUNT];
    ensure!(
        if already_debited {
            bridge["phase"] == "held" && bridge["unit"] == UNIT && bridge["booking"].is_object()
        } else {
            bridge.is_null() || bridge["phase"] == "vacant"
        },
        "bridge funding does not match its requested phase"
    );
    let budgeted_cpu = if already_debited {
        0
    } else {
        PRODUCER_CPU + GUARD_CPU
    };
    ensure!(
        (0.0..=90.0).contains(&probe_age)
            && roster["preparation_only"] == false
            && roster["resource_credit_bytes"] == 0
            && roster["signed_tail_169_accounting"]["phase"] == "terminal"
            && roster["signed_tail_169_accounting"]["owner"]["phase"] == "terminal"
            && actor_ids.len() == actors.len()
            && lanes.len() == actors.len()
            && owner_keys(lanes, "invocation")? == actor_ids
            && actor_ids.iter().all(|actor| actor.0 != 169)
            && roster["epoch170_private_assembly"].is_object()
            && cpu["logical_cpus"] == 64
            && cpu["candidate_micros"] == budgeted_cpu,
        "stale or incomplete native roster, or conflicting epoch 169 ownership"
    );
    let reserved_cpu = count(cpu, "guarded_and_prepared_micros")?;
    let total_cpu = count(cpu, "worst_busy_micros")?
        .checked_add(reserved_cpu)
        .context("CPU overflow")?
        .checked_add(budgeted_cpu)
        .context("CPU overflow")?;
    let disk_floor = count(physical, "required")?;
    let required_home = disk_floor
        .checked_add(if already_debited {
            0
        } else {
            OUTPUT_CAP + OUTPUT_CONTROL + SCRATCH
        })
        .context("HOME overflow")?;
    let required_ram = count(roster, "required_ram")?
        .checked_add(PROTECTED_RAM)
        .context("reserved RAM overflow")?
        .checked_add(if already_debited { 0 } else { BRIDGE_EXTRA_RAM })
        .context("RAM overflow")?;
    let available_home = free.0.min(count(roster, "available_home")?);
    let available_ram = free.1.min(count(roster, "available_ram")?);
    Ok(json!({
        "schema":"horizon-169-archive-bridge-fit-v1","unit":UNIT,"range":[FIRST,LAST],
        "scope":payload["scope"],"held_invocation":bridge["invocation"],"provider":roster["package"],"writer":roster["writer"],"fleet":roster["fleet"],
        "profile":profile(),"native_disk_floor_bytes":disk_floor,"required_home_bytes":required_home,
        "available_home_bytes":available_home,"required_ram_bytes":required_ram,"available_ram_bytes":available_ram,
        "precharged_replay_memory_bytes":PRECHARGED_RAM,"additional_replay_memory_bytes":BRIDGE_EXTRA_RAM,
        "complete_cpu_micros":total_cpu,"recorded_unix_seconds":stamp,"expires_unix_seconds":stamp + 120,
        "fits":disk_floor > 0 && available_home >= required_home && available_ram >= required_ram && total_cpu <= 64_000_000,
        "publication_authorized":false,"resource_credit_bytes":0
    }))
}

fn loaded(pin: &Pin) -> Result<Value> {
    Ok(serde_json::from_slice(&bound(pin, 4 << 20)?)?)
}

fn observed(pin: &Pin, maximum_bytes: u64) -> Result<Value> {
    let bytes = asset_with_custody(&pin.path, maximum_bytes, Some(0o022))?;
    Ok(serde_json::from_slice(&check_digest(pin, bytes)?)?)
}

fn parse_pin(path: &str, sha256: &str) -> Pin {
    Pin {
        path: path.into(),
        sha256: sha256.into(),
    }
}

fn record_pin(record: &Value, key: &str) -> Result<Pin> {
    serde_json::from_value(record[key].clone())
        .with_context(|| format!("missing {key} receipt pin"))
}

fn boot_id() -> Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .to_owned())
}

fn validate_binding(binding: &Value) -> Result<Scope> {
    ensure!(
        binding["unit"] == UNIT
            && binding["range"] == json!([FIRST, LAST])
            && binding["publication_authorized"] == false
            && binding["resource_credit_bytes"] == 0,
        "foreign bridge binding"
    );
    let scope = record_pin(binding, "scope")?;
    ensure!(scope.path == state("SCOPE.json"), "foreign scope path");
    read_scope(&scope.sha256, scope.path)
}

fn guard_sample(
    sample: &Value,
    guard: &Pin,
    plan: &Pin,
    iid: &str,
    pid: u64,
    at: u64,
) -> Result<()> {
    ensure!(
        sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
            && sample["guard_sha256"] == guard.sha256
            && sample["plan_sha256"] == plan.sha256
            && sample["plan"] == json!(plan.path)
            && sample["producer_invocation_id"] == iid
            && sample["producer"]["invocation_id"] == iid
            && sample["producer"]["pid"] == pid
            && sample["producer"]["restarts"] == 0
            && sample["producer"]["cgroup"] == format!("/system.slice/{UNIT}")
            && sample["producer_stop_enabled"] == true
            && sample["trip_reason"].is_null()
            && sample["worker_observation_error"].is_null()
            && sample["root_physical_observation_error"].is_null()
            && sample["root_physical_observation"]["maximum_physical_bytes"] == OUTPUT_CAP
            && sample["root_physical_observation"]["exceeds_budget"] == false
            && sample["maximum_worker_vmas"] == WORKER_VMAS
            && sample["remote_mutations"] == false
            && sample["r2_mutations"] == false
            && count(sample, "available_bytes")? >= count(sample, "minimum_free_bytes")?
            && at
                .checked_sub(count(sample, "recorded_unix_seconds")?)
                .is_some_and(|age| age <= 90),
        "no current invocation-bound guard protection"
    );
    Ok(())
}

fn live_producer(row: &Value, iid: &str, pid: u64) -> Result<()> {
    ensure!(
        hex(iid, 32)
            && pid > 1
            && row["InvocationID"] == iid
            && row["MainPID"] == pid.to_string()
            && row["Id"] == UNIT
            && row["ActiveState"] == "active"
            && row["SubState"] == "running"
            && row["ControlGroup"] == format!("/system.slice/{UNIT}")
            && row["Job"] == ""
            && row["NRestarts"] == "0"
            && row["MemoryMax"] == PRODUCER_RAM.to_string()
            && row["MemorySwapMax"] == "0"
            && row["CPUQuotaPerSecUSec"] == "2s",
        "foreign live guarded bridge invocation"
    );
    Ok(())
}

fn authorize(scope_hash: &str, payload: &Value) -> Result<Value> {
    let scope = read_scope(scope_hash, state("SCOPE.json"))?;
    check_scope(&scope)?;
    let at = now()?;
    let approved = record_pin(payload, "postguard")?;
    let fresh = loaded(&approved)?;
    let booking = loaded(&record_pin(payload, "booking")?)?;
    let scope_pin = parse_pin(state("SCOPE.json").to_str().unwrap(), scope_hash);
    ensure!(
        fresh["scope"] == json!(scope_pin) && booking["scope"] == json!(scope_pin),
        "booking scope changed"
    );
    for snapshot in [&booking, &fresh] {
        validate_binding(snapshot)?;
        ensure!(
            snapshot["schema"] == "horizon-169-archive-bridge-fit-v1"
                && snapshot["fits"] == true
                && snapshot["profile"] == profile(),
            "native admission refused the bridge profile"
        );
    }
    ensure!(
        count(&fresh, "expires_unix_seconds")? >= at
            && booking["provider"] == fresh["provider"]
            && booking["writer"] == fresh["writer"],
        "price, cadence or freshness changed during release"
    );
    let iid = field(payload, "invocation")?;
    let pid = count(payload, "pid")?;
    ensure!(
        fresh["held_invocation"] == iid,
        "postguard fit has a different held invocation"
    );
    let row = manager(UNIT)?;
    live_producer(&row, iid, pid)?;
    let guard = record_pin(payload, "guard")?;
    let plan = record_pin(payload, "guard_plan")?;
    let first = record_pin(payload, "first_guard")?;
    let plan_obj = loaded(&plan)?;
    let guard_digest = frozen(state("guard-tools-v3/guard"), 16 << 20)?;
    ensure!(
        guard == guard_digest
            && first.path.parent() == Some(Path::new(RECEIPTS))
            && plan.path == state("GUARD_PLAN.json")
            && plan_obj["unit"] == UNIT
            && plan_obj["invocation_id"] == iid
            && plan_obj["minimum_free_bytes"] == payload["guard_floor"]
            && plan_obj["worker_root"] == RUN
            && plan_obj["receipt_directory"] == RECEIPTS,
        "guard plan differs from bridge grant"
    );
    let result = loaded(&first)?;
    guard_sample(&result, &guard, &plan, iid, pid, at)?;
    let timer = manager(GUARD_TIMER)?;
    ensure!(
        timer["ActiveState"] == "active"
            && matches!(timer["SubState"].as_str(), Some("waiting" | "running"))
            && result["minimum_free_bytes"] == plan_obj["minimum_free_bytes"]
            && result["workers"] == json!([])
            && manager(UNIT)? == row,
        "guard timer or held producer changed before grant"
    );
    Ok(
        json!({"schema":"horizon-169-archive-bridge-grant-v1","unit":UNIT,"range":[FIRST,LAST],
        "scope":scope_pin,"boot_id":boot_id()?,"iid":iid,"pid":pid,"booking":payload["booking"],
        "postguard":approved,"guard":guard,"guard_plan":plan,"first_guard":first,
        "guard_timer_invocation":timer["InvocationID"],
        "publication_authorized":false,"resource_credit_bytes":0}),
    )
}

fn validate_manifest(manifest: &Value, bootstrap: &Value) -> Result<()> {
    let terminal = &manifest["terminal"];
    ensure!(
        manifest["schema_version"] == 1
            && manifest["epoch"] == 169
            && manifest["output_slot_start"] == FIRST
            && manifest["output_slot_count"] == SLOTS
            && manifest["worker_executable_sha256"] == WORKER_SHA
            && manifest["bootstrap_archive_sha256"] == SNAPSHOT_SHA
            && manifest["bootstrap"] == *bootstrap
            && terminal["slot"] == LAST
            && terminal["bank_hash"] == "GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCFZLvNrGXSA9"
            && terminal["accounts_hash"] == "GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5"
            && terminal["last_blockhash"] == "8YjG7mYyW8jrDt566potF63gYupcckkcQ71dzL1GmfCu"
            && terminal["capitalization"] == 492_831_400_788_665_367u64
            && terminal["transaction_count"] == 15_190_102_167u64
            && terminal["tick_height"] == 4_687_260_224u64
            && terminal["slot_complete"] == true
            && count(terminal, "next_write_version")? >= count(bootstrap, "next_write_version")?
            && hex(field(manifest, "archive_sha256")?, 64),
        "bridge manifest or exact seam tuple changed"
    );
    Ok(())
}

fn terminal(grant: Pin) -> Result<Value> {
    ensure!(grant.path == state("GRANT.json"), "foreign terminal grant");
    let grant_obj = loaded(&grant)?;
    let scope = validate_binding(&grant_obj)?;
    let bootstrap = check_scope(&scope)?;
    let iid = field(&grant_obj, "iid")?;
    let boot = boot_id()?;
    ensure!(
        grant_obj["schema"] == "horizon-169-archive-bridge-grant-v1"
            && grant_obj["boot_id"] == boot
            && hex(iid, 32),
        "foreign bridge grant invocation"
    );
    let before = manager(UNIT)?;
    drained(UNIT, &before)?;
    ensure!(
        (before["InvocationID"] == iid || before["InvocationID"] == "")
            && before["Result"] == "success",
        "bridge exited unsuccessfully or changed invocation"
    );
    let event = pid1_success(iid, &boot)?;
    for unit in [GUARD_TIMER, GUARD] {
        drained(unit, &manager(unit)?)?;
    }
    let archive = dest().join(OUT_NAME);
    let named = archive.symlink_metadata()?;
    ensure!(
        archive.canonicalize()? == archive
            && named.is_file()
            && named.nlink() == 1
            && named.uid() == 1001
            && 0 < named.len()
            && named.len() < OUTPUT_CAP,
        "unexpected private bridge archive"
    );
    let manifest_path = archive.with_extension("jet.segment.json");
    let bytes = asset(&manifest_path, 1 << 20, false)?;
    let manifest = serde_json::from_slice(&bytes)?;
    validate_manifest(&manifest, &bootstrap)?;
    ensure!(
        manager(UNIT)? == before,
        "bridge manager changed during terminal collection"
    );
    Ok(
        json!({"schema":"horizon-169-archive-bridge-terminal-v1","unit":UNIT,"range":[FIRST,LAST],
        "grant":grant,"invocation":iid,"pid1_success":event,"archive":archive,
        "archive_identity":[named.dev(),named.ino(),named.len()],
        "archive_sha256_to_verify":manifest["archive_sha256"],
        "manifest":{"path":manifest_path,"sha256":digest(&bytes)},
        "bootstrap":bootstrap,"terminal":manifest["terminal"],
        "guard_drained":true,"strict_independent_read_required":true,
        "publication_authorized":false,"resource_credit_bytes":0}),
    )
}

fn pid1_success(iid: &str, boot: &str) -> Result<Value> {
    let lines = command(
        "/usr/bin/journalctl",
        &[
            "--no-pager",
            "-o",
            "json",
            "-b",
            "_PID=1",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={iid}"),
            &format!("MESSAGE_ID={DONE}"),
        ],
    )?;
    let events = lines
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let [event] = events.as_slice() else {
        anyhow::bail!("expected one authenticated PID 1 bridge exit")
    };
    ensure!(
        event["_PID"] == "1"
            && event["MESSAGE_ID"] == DONE
            && event["UNIT"] == UNIT
            && event["INVOCATION_ID"] == iid
            && event["_BOOT_ID"] == boot.replace('-', ""),
        "foreign PID 1 terminal event"
    );
    Ok(event.clone())
}

fn close() -> Result<Value> {
    let myself = fs::metadata("/proc/self")?;
    ensure!(
        myself.uid() == 0
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{TERMINAL_UNIT}"),
        "terminal closer requires its dedicated service"
    );
    let grant = frozen(state("GRANT.json"), 32 << 10)?;
    let release = loaded(&grant)?;
    validate_binding(&release)?;
    let iid = field(&release, "iid")?;
    let boot = boot_id()?;
    let row = manager(UNIT)?;
    drained(UNIT, &row)?;
    ensure!(
        hex(iid, 32)
            && release["boot_id"] == boot
            && row["Result"] == "success"
            && (row["InvocationID"] == iid || row["InvocationID"] == ""),
        "bridge has no authenticated clean shutdown"
    );
    pid1_success(iid, &boot)?;
    let timer = manager(GUARD_TIMER)?;
    if timer["ActiveState"] == "active" {
        ensure!(
            timer["InvocationID"] == release["guard_timer_invocation"]
                && manager(UNIT)? == row
                && timer["Job"] == "",
            "guard timer changed before terminal closure"
        );
        command("/usr/bin/systemctl", &["stop", GUARD_TIMER])?;
    }
    let deadline = Instant::now() + Duration::from_secs(30);
    while drained(GUARD, &manager(GUARD)?).is_err() {
        ensure!(
            Instant::now() < deadline,
            "bridge guard service did not naturally drain"
        );
        thread::sleep(Duration::from_millis(250));
    }
    let accepted = terminal(grant)?;
    let mut receipt = tempfile::NamedTempFile::new_in(STATE)?;
    use std::os::unix::fs::PermissionsExt;
    receipt
        .as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    serde_json::to_writer_pretty(receipt.as_file_mut(), &accepted)?;
    receipt.write_all(b"\n")?;
    receipt.as_file().sync_all()?;
    receipt.persist_noclobber(state("TERMINAL.json"))?;
    fs::File::open(STATE)?.sync_all()?;
    Ok(accepted)
}

fn input() -> Result<Value> {
    Ok(serde_json::from_reader(io::stdin().lock())?)
}

fn main() -> Result<()> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    let action = args.first().context("missing bridge action")?;
    let value = match (action.as_str(), &args[1..]) {
        ("profile", []) => profile(),
        ("scope", []) => serde_json::to_value(create_scope()?)?,
        #[cfg(feature = "epoch169-short-repair")]
        ("static-plan", []) => repair::static_plan()?,
        ("hold", [hash]) => return hold(hash),
        ("quote" | "quote-held", [hash]) => {
            let scope = read_scope(hash, state("SCOPE.json"))?;
            check_scope(&scope)?;
            let payload = input()?;
            ensure!(
                payload["scope"] == json!(parse_pin(state("SCOPE.json").to_str().unwrap(), hash)),
                "native quote scope changed"
            );
            fit(&payload, now()?, root_capacity()?, action == "quote-held")?
        }
        ("observe", []) => status()?,
        ("account", []) => {
            let mut roster = input()?;
            debit(&mut roster, status()?)?;
            roster
        }
        ("physical", []) => {
            let mut writes = input()?;
            physical_projection(&mut writes, status()?)?;
            writes
        }
        ("guard-plan", [hash, invocation]) => guard_plan(hash, invocation, &input()?)?,
        ("guard-inventory", [hash]) => {
            let booking = loaded(&parse_pin(state("BOOKING.json").to_str().unwrap(), hash))?;
            validate_binding(&booking)?;
            let (pin, floor) = guard_inventory(&booking)?;
            json!({"archive_inventory":pin,"minimum_free_bytes":floor,"replay_launch_authorized":false})
        }
        ("launch-plan", [hash]) => launch_plan(hash)?,
        ("grant", [hash]) => authorize(hash, &input()?)?,
        ("terminal", [hash]) => terminal(parse_pin(state("GRANT.json").to_str().unwrap(), hash))?,
        ("close", []) => close()?,
        _ => anyhow::bail!("invalid epoch 169 bridge admission action"),
    };
    serde_json::to_writer_pretty(io::stdout().lock(), &value)?;
    io::stdout().write_all(b"\n")?;
    Ok(())
}

fn check_scratch_mount(goal: &Path) -> Result<()> {
    let scratch = goal.join("scratch");
    let entries = fs::read_to_string("/proc/self/mountinfo")?;
    let record = entries
        .lines()
        .find_map(|line| {
            let (before, after) = line.split_once(" - ")?;
            let mut columns = before.split_whitespace();
            let mountpoint = columns.nth(4)?;
            let options = columns.next()?;
            (Path::new(mountpoint) == scratch).then_some((after, options))
        })
        .context("scratch is not a private mount")?;
    let options: Vec<_> = record.1.split(',').collect();
    ensure!(
        record.0.starts_with("ext4 /dev/loop")
            && options.contains(&"rw")
            && options.contains(&"nosuid")
            && options.contains(&"nodev")
            && !options.contains(&"noexec")
            && scratch.metadata()?.dev() != goal.metadata()?.dev(),
        "bridge requires disk-backed bounded exec scratch"
    );
    for entry in scratch.read_dir()? {
        let entry = entry?;
        let meta = entry.path().symlink_metadata()?;
        ensure!(
            entry.file_name() == "lost+found" && meta.uid() == 0 && meta.is_dir(),
            "bridge scratch was used before this invocation"
        );
    }
    Ok(())
}

fn check_inputs(goal: &Path) -> Result<Vec<fs::File>> {
    let genesis = goal.join("genesis.tar.bz2");
    ensure!(
        digest(&asset(&genesis, 10 << 20, false)?) == GENESIS_SHA,
        "different bridge genesis"
    );
    ensure!(
        asset(&goal.join("epoch-hashes-169-bridge.txt"), 4096, true)? == EPOCH_HASHES.as_bytes(),
        "different bridge snapshot registry"
    );
    INDEXES
        .into_iter()
        .map(|(name, bytes)| {
            let path = goal.join("compact-indexes").join(name);
            let named = path.symlink_metadata()?;
            let mut file = fs::OpenOptions::new()
                .read(true)
                .custom_flags(libc::O_NOFOLLOW)
                .open(&path)?;
            let opened = file.metadata()?;
            let mut header = [0; 8];
            file.read_exact(&mut header)?;
            ensure!(
                named.is_file()
                    && named.len() == bytes
                    && (named.dev(), named.ino()) == (opened.dev(), opened.ino())
                    && &header == b"compiszd",
                "unexpected held compact index {}",
                path.display()
            );
            Ok(file)
        })
        .collect()
}

fn provisioned() -> Result<()> {
    let image = Path::new(SCRATCH_IMAGE);
    let meta = image.symlink_metadata()?;
    ensure!(
        image.canonicalize()? == image
            && meta.is_file()
            && meta.nlink() == 1
            && (meta.uid(), meta.mode() & 0o7777) == (0, 0o600)
            && meta.len() == SCRATCH
            && meta.blocks().saturating_mul(512) >= SCRATCH
            && meta.dev() == fs::metadata("/home/sol")?.dev(),
        "bridge disk image is sparse, foreign or unbounded"
    );
    Ok(())
}

fn current_guard(grant: &Value, iid: &str, pid: u64) -> Result<(Pin, Value)> {
    let directory = Path::new(RECEIPTS);
    let guard = record_pin(grant, "guard")?;
    let plan = record_pin(grant, "guard_plan")?;
    let mut samples = directory
        .read_dir()?
        .filter_map(|entry| {
            let entry = entry.ok()?;
            let path = entry.path();
            let name = path.file_name()?.to_str()?;
            let iid = name.strip_prefix("sample-")?.strip_suffix(".json")?;
            if !hex(iid, 32) {
                return None;
            }
            let mtime = entry.metadata().ok()?.modified().ok()?;
            Some((mtime, path))
        })
        .collect::<Vec<_>>();
    samples.sort_unstable_by(|a, b| b.cmp(a));
    for (_, path) in samples.into_iter().take(8) {
        let reference = frozen(path, 64 << 10)?;
        let sample = loaded(&reference)?;
        if sample["producer_invocation_id"] == iid {
            guard_sample(&sample, &guard, &plan, iid, pid, now()?)?;
            return Ok((reference, sample));
        }
    }
    anyhow::bail!("no current bridge guard sample")
}

fn status() -> Result<Value> {
    let manager_row = manager(UNIT)?;
    let mut row = json!({"unit": UNIT, "range":[FIRST,LAST],"phase":"vacant",
        "remaining_home_bytes":0,"active_memory_bytes":0,"active_cpu_micros":0,
        "transaction_replay_claimed":false,"resource_credit_bytes":0,"publication_authorized":false});
    if missing(&state("BOOKING.json"))? {
        drained(UNIT, &manager_row)?;
        return Ok(row);
    }
    let booking = frozen(state("BOOKING.json"), 1 << 20)?;
    let booking_obj = loaded(&booking)?;
    validate_binding(&booking_obj)?;
    ensure!(
        booking_obj["profile"] == profile()
            && booking_obj["fits"] == true
            && booking_obj["precharged_replay_memory_bytes"] == PRECHARGED_RAM
            && booking_obj["additional_replay_memory_bytes"] == BRIDGE_EXTRA_RAM,
        "foreign bridge booking to project"
    );
    row["booking"] = json!(booking);
    if !missing(&state("TERMINAL.json"))? {
        let terminal = frozen(state("TERMINAL.json"), 1 << 20)?;
        let exit = loaded(&terminal)?;
        validate_binding(&loaded(&record_pin(&exit, "grant")?)?)?;
        drained(UNIT, &manager_row)?;
        ensure!(
            exit["unit"] == UNIT
                && exit["range"] == json!([FIRST, LAST])
                && exit["schema"] == "horizon-169-archive-bridge-terminal-v1"
                && exit["guard_drained"] == true
                && exit["resource_credit_bytes"] == 0,
            "different bridge terminal"
        );
        row["phase"] = json!("closed");
        row["terminal"] = json!(terminal);
        return Ok(row);
    }
    let scratch_unreserved = if missing(Path::new(SCRATCH_IMAGE))? {
        SCRATCH
    } else {
        provisioned()?;
        0
    };
    row["phase"] = json!("booked");
    row["remaining_home_bytes"] = json!(OUTPUT_CAP + OUTPUT_CONTROL + scratch_unreserved);
    row["active_memory_bytes"] = json!(PRODUCER_RAM + GUARD_RAM);
    row["active_cpu_micros"] = json!(PRODUCER_CPU + GUARD_CPU);
    if manager_row["ActiveState"] != "active" {
        drained(UNIT, &manager_row)?;
        if !missing(&state("GRANT.json"))? {
            row["phase"] = json!("awaiting-terminal");
        }
        return Ok(row);
    }
    let iid = field(&manager_row, "InvocationID")?;
    let pid: u64 = field(&manager_row, "MainPID")?.parse()?;
    live_producer(&manager_row, iid, pid)?;
    row["pid"] = json!(pid);
    row["native_unit"] = manager_row.clone();
    row["actor"] = json!({"producer_pid":pid,"producer_invocation_id":iid,"producer_unit":UNIT});
    row["worker_count"] = json!(0);
    row["observer_config"] = json!({"range":"169","producer_unit":UNIT,"controller_unit":UNIT,
        "expected_producer_invocation_id":iid,"expected_controller_invocation_id":iid});

    row["invocation"] = json!(iid);
    let proc = Path::new("/proc").join(pid.to_string());
    let args = fs::read(proc.join("cmdline"))?;
    let words = args
        .strip_suffix(&[0])
        .context("unterminated bridge argv")?
        .split(|byte| *byte == 0)
        .map(std::str::from_utf8)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    if missing(&state("GRANT.json"))? {
        let hash = record_pin(&booking_obj, "scope")?.sha256;
        ensure!(
            words == [format!("{ALIAS}/admission").as_str(), "hold", &hash],
            "bridge producer ran before its guard grant"
        );
        row["phase"] = json!("held");
    } else {
        let grant = frozen(state("GRANT.json"), 32 << 10)?;
        let release = loaded(&grant)?;
        validate_binding(&release)?;
        ensure!(
            release["iid"] == iid
                && release["pid"] == pid
                && release["boot_id"] == boot_id()?
                && release["booking"] == json!(booking),
            "foreign live bridge grant"
        );
        let (guard, sample) = current_guard(&release, iid, pid)?;
        let mut expected = vec![format!("{ALIAS}/jetstreamer-node")];
        expected.extend(node_args());
        let held = [
            format!("{ALIAS}/admission"),
            "hold".into(),
            record_pin(&booking_obj, "scope")?.sha256,
        ];
        ensure!(
            words == held || words == expected,
            "different admitted bridge command line"
        );
        row["phase"] = json!(if words == held { "held" } else { "replaying" });
        row["grant"] = json!(grant);
        row["guard"] = json!(guard);
        let timer = manager(GUARD_TIMER)?;
        ensure!(
            timer["ActiveState"] == "active"
                && timer["InvocationID"] == release["guard_timer_invocation"],
            "bridge lost its exact protective timer"
        );

        row["worker_count"] = json!(
            sample["workers"]
                .as_array()
                .context("missing guard worker census")?
                .len()
        );
        if words == expected && row["worker_count"] == 1 {
            row["progress"] = guard_progress(iid, pid, count(&sample, "recorded_unix_seconds")?)?;
            row["transaction_replay_claimed"] = json!(row["progress"].is_object());
        }
    }
    ensure!(
        manager(UNIT)? == manager_row,
        "bridge owner changed during cadence"
    );
    Ok(row)
}

fn guard_progress(iid: &str, pid: u64, guard_time: u64) -> Result<Value> {
    // These are the parent's invocation-bound, cumulative three-second progress pulses.
    // Search only the current guard window so old output cannot count after a stall.
    let result = command(
        "/usr/bin/journalctl",
        &[
            "--no-pager",
            "-o",
            "json",
            "-b",
            "--since",
            &format!("@{}", guard_time.saturating_sub(90)),
            "--until",
            &format!("@{guard_time}"),
            "-n",
            "256",
            &format!("_SYSTEMD_UNIT={UNIT}"),
            &format!("_SYSTEMD_INVOCATION_ID={iid}"),
            &format!("_PID={pid}"),
        ],
    )?;
    let mut prior = None;
    let mut newest = Value::Null;
    for line in result.lines() {
        let event: Value = serde_json::from_str(line)?;
        let parsed = field(&event, "MESSAGE").ok().and_then(progress_line);
        if let Some((slot, tx)) = parsed {
            if prior.is_some_and(|(before_slot, before_tx)| slot > before_slot && tx > before_tx) {
                newest = json!({"slot":slot,"transactions":tx,"journal_cursor":event["__CURSOR"]});
            }
            prior = Some((slot, tx));
        }
    }
    Ok(newest)
}

fn progress_line(line: &str) -> Option<(u64, u64)> {
    let body = line
        .split_once(" INFO  jetstreamer_node] progress slot ")?
        .1;
    let (slot, end) = body.split_whitespace().next()?.split_once('/')?;
    if end.parse::<u64>().ok()? != LAST {
        return None;
    }
    let slot = slot.parse().ok()?;
    let tx = body
        .split_once(" txs=")?
        .1
        .split_whitespace()
        .next()?
        .parse()
        .ok()?;
    ((FIRST..=LAST).contains(&slot) && tx > 0).then_some((slot, tx))
}

fn debit(roster: &mut Value, row: Value) -> Result<()> {
    ensure!(
        roster.get(ACCOUNT).is_none()
            && roster["resource_credit_bytes"] == 0
            && row["unit"] == UNIT
            && row["resource_credit_bytes"] == 0,
        "duplicate or foreign bridge booking debit"
    );
    retained_replay_allocation(roster)?;
    let active_ram = count(&row, "active_memory_bytes")?;
    ensure!(
        active_ram == 0 || active_ram == PRODUCER_RAM + GUARD_RAM,
        "bridge cgroup caps differ from the priced profile"
    );
    for (cost, need, margin) in [
        (
            count(&row, "remaining_home_bytes")?,
            "required_home",
            "home_margin",
        ),
        (
            active_ram.saturating_sub(PRECHARGED_RAM),
            "required_ram",
            "ram_margin",
        ),
    ] {
        roster[need] = json!(
            count(roster, need)?
                .checked_add(cost)
                .context("allocation debit overflow")?
        );
        let slack = roster[margin]
            .as_i64()
            .context("missing roster fit margin")?;
        roster[margin] = json!(
            slack
                .checked_sub(i64::try_from(cost)?)
                .context("allocation margin overflow")?
        );
    }
    roster["fits"] = json!(
        roster["fits"] == true
            && ["home_margin", "ram_margin"]
                .into_iter()
                .all(|k| roster[k].as_i64().is_some_and(|n| n >= 0))
    );
    roster[ACCOUNT] = row;
    Ok(())
}

fn physical_projection(writes: &mut Value, row: Value) -> Result<()> {
    ensure!(
        row["resource_credit_bytes"] == 0
            && row["unit"] == UNIT
            && writes.is_object()
            && writes.get(UNIT).is_none(),
        "foreign or duplicate bridge disk claim"
    );
    let remaining = count(&row, "remaining_home_bytes")?;
    if remaining > 0 {
        writes[UNIT] = json!(remaining);
    }
    Ok(())
}

fn guard_plan(hash: &str, iid: &str, inventory: &Value) -> Result<Value> {
    let booking = loaded(&parse_pin(state("BOOKING.json").to_str().unwrap(), hash))?;
    validate_binding(&booking)?;
    ensure!(
        booking["profile"] == profile()
            && booking["fits"] == true
            && hex(iid, 32)
            && count(&booking, "expires_unix_seconds")? >= now()?,
        "guard lacks a fresh admitted bridge"
    );
    let (pin, floor) = guard_inventory(&booking)?;
    ensure!(
        *inventory == json!(pin),
        "guard inventory differs from native quote"
    );
    let row = manager(UNIT)?;
    let pid = field(&row, "MainPID")?.parse()?;
    live_producer(&row, iid, pid)?;
    Ok(
        json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1","unit":UNIT,"invocation_id":iid,
        "filesystem":"/home/sol","minimum_free_bytes":floor,"worker_root":RUN,"maximum_worker_vmas":WORKER_VMAS,
        "maximum_root_physical_bytes":OUTPUT_CAP,"receipt_directory":RECEIPTS, "archive_inventory":pin}),
    )
}

fn guard_inventory(booking: &Value) -> Result<(Pin, u64)> {
    let fleet_pin = record_pin(booking, "fleet")?;
    let runtime = Path::new(STATE)
        .parent()
        .context("missing bridge runtime")?;
    let directory = fleet_pin.path.parent().context("missing fleet directory")?;
    ensure!(
        directory.parent() == Some(runtime)
            && directory
                .file_name()
                .and_then(|name| name.to_str())
                .is_some_and(|name| name.starts_with("root"))
            && fleet_pin
                .path
                .file_name()
                .is_some_and(|name| name == "ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
        "guard needs the exact operational fleet receipt"
    );
    let fleet = observed(&fleet_pin, 32 << 20)?;
    let pin = record_pin(&fleet, "authenticated_inventory")?;
    ensure!(
        pin.path == directory.join("AUTHENTICATED_DELIVERY_INVENTORY.json"),
        "guard inventory is outside its operational fleet directory"
    );
    let rows = observed(&pin, 1 << 20)?;
    let entries = rows["entries"]
        .as_array()
        .context("missing Anza inventory")?;
    ensure!(
        rows["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && rows["first_epoch"] == 101
            && rows["last_epoch"] == 200
            && rows["anomalies"] == 0
            && entries.len() == 100,
        "unexpected Anza inventory"
    );
    let mut total = 0_u128;
    let mut ready = 0_u64;
    for (epoch, row) in (101..=200).zip(entries) {
        ensure!(row["epoch"] == epoch, "unordered Anza inventory");
        match field(row, "state")? {
            "ready-pair" => {
                let len = count(row, "archive_length")?;
                let sha = field(row, "sidecar_sha256")?;
                ensure!(
                    len > 0 && hex(sha, 64) && row["archive_metadata_sha256"] == sha,
                    "inconsistent ready pair"
                );
                total += u128::from(len);
                ready += 1;
            }
            "missing" | "archive-only" => {}
            _ => anyhow::bail!("foreign inventory entry"),
        }
    }
    ensure!(
        ready > 0 && rows["ready_pairs"] == ready,
        "wrong ready inventory count"
    );
    Ok((pin, u64::try_from((2 * total).div_ceil(u128::from(ready)))?))
}

fn launch_plan(sha: &str) -> Result<Value> {
    let booking = loaded(&parse_pin(state("BOOKING.json").to_str().unwrap(), sha))?;
    let scope = validate_binding(&booking)?;
    check_scope(&scope)?;
    ensure!(
        booking["profile"] == profile()
            && booking["fits"] == true
            && count(&booking, "expires_unix_seconds")? >= now()?,
        "launch lacks a fresh admitted bridge"
    );
    for unit in [UNIT, GUARD, GUARD_TIMER] {
        drained(unit, &manager(unit)?)?;
    }
    provisioned()?;
    Ok(json!({"schema":"horizon-169-archive-bridge-launch-plan-v1",
        "argv":launch_argv(&record_pin(&booking, "scope")?.sha256),"profile":profile(),
        "fleet":booking["fleet"],"provider":booking["provider"],"writer":booking["writer"],
        "publication_authorized":false,"resource_credit_bytes":0}))
}

fn launch_argv(scope_sha: &str) -> Vec<String> {
    let alias = Path::new(ALIAS);
    let target = dest();
    let policy = Path::new("/home/sol/.jetstreamer-private");
    let ledger = policy.join("epoch169-focused-diagnostic-20261117-v1/v158");
    let standard = policy.join("epoch169-standard-lane-20261109-v1/output");
    let mut binds = vec![
        (
            state(&format!("{ADMISSION_DIR}/epoch169-bridge-admission")),
            alias.join("admission"),
        ),
        (
            state(&format!("{PARENT_DIR}/jetstreamer-node")),
            alias.join("jetstreamer-node"),
        ),
        (
            state(&format!("{WORKER_DIR}/v158-worker")),
            alias.join("v158-worker"),
        ),
        (state("SCOPE.json"), alias.join("scope.json")),
        (state("barrier"), alias.join("barrier")),
        (
            state("epoch-hashes-169-bridge.txt"),
            target.join("epoch-hashes-169-bridge.txt"),
        ),
        (
            ledger.join("genesis.tar.bz2"),
            target.join("genesis.tar.bz2"),
        ),
        (PathBuf::from(SNAPSHOT), PathBuf::from(SNAPSHOT)),
    ];
    for (index, _) in INDEXES {
        let root = if index.starts_with("168/") {
            &ledger
        } else {
            &standard
        };
        let partial = Path::new("compact-indexes").join(index);
        binds.push((root.join(&partial), target.join(partial)));
    }
    #[cfg(not(feature = "epoch169-short-repair"))]
    binds.extend([
        (state(PREFIX.file), state(PREFIX.file)),
        (state(BOOTSTRAP.file), state(BOOTSTRAP.file)),
    ]);
    #[cfg(feature = "epoch169-short-repair")]
    binds.extend([
        (
            state("projection/RETAINED_FULL_POH.json"),
            alias.join("RETAINED_FULL_POH.json"),
        ),
        (
            state("projection/BOOTSTRAP_PROOF.json"),
            alias.join("BOOTSTRAP_PROOF.json"),
        ),
    ]);
    let scratch = target.join("scratch");
    let mut properties = vec![
        "User=sol".to_owned(),
        "Group=horizon".into(),
        "Restart=no".into(),
        "KillMode=control-group".into(),
        "ProtectSystem=strict".into(),
        "ProtectHome=read-only".into(),
        "NoNewPrivileges=yes".into(),
        "PrivateTmp=yes".into(),
        "PrivateNetwork=no".into(),
        "CPUQuota=200%".into(),
        "CPUQuotaPeriodSec=100ms".into(),
        "MemoryHigh=52G".into(),
        "MemoryMax=56G".into(),
        "MemorySwapMax=0".into(),
        "TasksMax=1024".into(),
        format!("RuntimeMaxSec={RUNTIME}s"),
        "LimitSTACK=64M".into(),
        "LimitCORE=0".into(),
        format!("LimitFSIZE={OUTPUT_CAP}"),
        "UMask=0077".into(),
        format!("ReadWritePaths={}", target.display()),
        format!(
            "MountImages={SCRATCH_IMAGE}:{}:rw,nosuid,nodev,exec",
            scratch.display()
        ),
    ];
    #[cfg(feature = "epoch169-short-repair")]
    properties.push(format!("ReadWritePaths={RUN}/.jetstreamer-private"));
    // The proof paths are read-only projections under the state directory.
    // The service needs traversal to these named proofs.
    for (src, dst) in binds {
        properties.push(format!(
            "BindReadOnlyPaths={}:{}",
            src.display(),
            dst.display()
        ));
    }
    let mut argv = vec![
        "/usr/bin/systemd-run".into(),
        "--no-block".into(),
        "--service-type=exec".into(),
        format!("--unit={UNIT}"),
        format!("--property=OnSuccess={TERMINAL_UNIT}"),
    ];
    argv.extend(properties.into_iter().map(|v| format!("--property={v}")));
    argv.extend([
        "--".to_owned(),
        format!("{ALIAS}/admission"),
        "hold".into(),
        scope_sha.into(),
    ]);
    argv
}

#[cfg(all(test, not(feature = "epoch169-short-repair")))]
mod tests {
    use super::*;

    fn bootstrap() -> Value {
        json!({"slot":FIRST-1,"bank_hash":BOOT_BANK,"accounts_hash":BOOT_ACCOUNTS,
            "last_blockhash":BOOT_POH,"tick_height":FIRST*64,"slot_complete":true,"write_count":0,
            "capitalization":492_000_000_000_000_000u64,"transaction_count":15_000_000_000u64,
            "next_write_version":53_200_000_000u64})
    }

    #[test]
    fn seam_proofs_require_the_exact_private_bank_cursor_and_source() {
        let bank = json!({"schema":"horizon-169-bridge-native-bootstrap-v1","worker_sha256":WORKER_SHA,
            "snapshot_sha256":SNAPSHOT_SHA,"custody_sha256":CUSTODY_SHA,"genesis_sha256":GENESIS_SHA,
            "entry_requests_sent":0,"natural_worker_exit":true,"checkpoint":bootstrap()});
        assert!(bootstrap_invariant(&bank));
        for (key, value) in [
            ("entry_requests_sent", json!(1)),
            ("worker_sha256", json!(PARENT_SHA)),
            ("natural_worker_exit", json!(false)),
        ] {
            let mut changed = bank.clone();
            changed[key] = value;
            assert!(!bootstrap_invariant(&changed));
        }
        let left = json!({"schema":"horizon-epoch169-private-selected-prefix-evidence-v1",
            "source_archive_sha256":PREFIX_SOURCE,"first_slot":73_008_000,"last_slot":FIRST-1,
            "terminal_blockhash":BOOT_POH,"raw_end_exclusive":53_841_982_802u64,
            "independently_decoded":true,"physical_archive_bytes_written":0,
            "selected_archive_bytes":32_000_000_000u64,"selected_archive_sha256":"a".repeat(64),
            "selected_semantic_sha256":"b".repeat(64)});
        assert!(prefix_invariant(&left));
        let mut changed = left.clone();
        changed["raw_end_exclusive"] = json!(53_841_982_803u64);
        assert!(!prefix_invariant(&changed));
        changed = left;
        changed["last_slot"] = json!(FIRST);
        assert!(!prefix_invariant(&changed));
    }

    #[test]
    fn profile_binds_the_exact_interval_and_current_journal_progress() {
        let args = node_args();
        assert_eq!(&args[..3], &["169", &format!("{RUN}/v158"), "--verify"]);
        assert_eq!(args[3], "--qualification-end-slot=73238440");
        assert_eq!(profile()["positions"], 54_399);
        let line = "[2026-12-02T09:00:51.052743409Z INFO  jetstreamer_node] progress slot 73190527/73238440 (11.92%) txs=1210287 accounts=4025611";
        assert_eq!(progress_line(line), Some((73_190_527, 1_210_287)));
        assert_eq!(progress_line(&line.replace("73238440", "73238441")), None);
        assert_eq!(progress_line(&line.replace("1210287", "0")), None);
    }

    #[test]
    fn bridge_is_charged_once_without_retirement_credit() {
        let mut roster = json!({"required_home":100,"required_ram":200,"home_margin":250,"ram_margin":200,
            "fits":true,"resource_credit_bytes":0,
            "signed_tail_169_accounting":{"charged":true,"phase":"terminal","additional_ram":0,"resident_bytes":0,
                "owner":{"phase":"terminal","invocation_id":TAIL_IID,
                    "unit":{"Id":TAIL_UNIT,"MainPID":"0","ControlGroup":""},
                    "lease":{"sha256":TAIL_LEASE_SHA},"signed_terminal":{"sha256":TAIL_TERMINAL_SHA},
                    "terminal":{"MESSAGE_ID":DONE}}},
            "base_169":{"native":{"adjacent_169_effective_cap":{"selected":true,
                "producer_max":PRECHARGED_PRODUCER_RAM,"guard_max":GUARD_RAM,"resource_credit_bytes":0}}}});
        let active = json!({"unit":UNIT,"resource_credit_bytes":0,"remaining_home_bytes":100,
                           "active_memory_bytes":PRODUCER_RAM+GUARD_RAM});
        let mut live_donor = roster.clone();
        live_donor["signed_tail_169_accounting"]["phase"] = json!("worker");
        assert!(debit(&mut live_donor, active.clone()).is_err());
        debit(&mut roster, active.clone()).unwrap();
        assert_eq!(roster["required_home"], 200);
        assert_eq!(roster["required_ram"], 200 + BRIDGE_EXTRA_RAM);
        assert_eq!(roster["home_margin"], 150);
        assert_eq!(roster["ram_margin"], 200 - BRIDGE_EXTRA_RAM as i64);
        assert_eq!(roster["fits"], false);
        assert!(debit(&mut roster, active.clone()).is_err());
        let mut disk = json!({"incumbent":4096});
        physical_projection(&mut disk, active.clone()).unwrap();
        assert_eq!(disk[UNIT], 100);
        assert!(physical_projection(&mut disk, active).is_err());
    }

    #[test]
    fn terminal_requires_exact_right_bank_and_independent_probe_tuple() {
        let bootstrap = bootstrap();
        let mut manifest = json!({"schema_version":1,"epoch":169,"output_slot_start":FIRST,"output_slot_count":SLOTS,
            "archive_sha256":"a".repeat(64),"worker_executable_sha256":WORKER_SHA,
            "bootstrap_archive_sha256":SNAPSHOT_SHA,"bootstrap":bootstrap,"terminal":{
                "slot":LAST, "bank_hash":"GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCFZLvNrGXSA9",
                "accounts_hash":"GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5",
                "last_blockhash":"8YjG7mYyW8jrDt566potF63gYupcckkcQ71dzL1GmfCu","slot_complete":true,
                "capitalization":492_831_400_788_665_367u64,"transaction_count":15_190_102_167u64,
                "tick_height":4_687_260_224u64,"next_write_version":53_965_552_635u64}});
        validate_manifest(&manifest, &bootstrap).unwrap();
        manifest["terminal"]["slot"] = json!(LAST + 1);
        assert!(validate_manifest(&manifest, &bootstrap).is_err());
        manifest["terminal"]["slot"] = json!(LAST);
        manifest["bootstrap"]["next_write_version"] = json!(53_200_000_001u64);
        assert!(validate_manifest(&manifest, &bootstrap).is_err());
    }
}
