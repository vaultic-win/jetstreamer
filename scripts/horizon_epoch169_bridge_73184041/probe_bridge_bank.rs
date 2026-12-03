//! Independently restore and freeze the authenticated epoch 169 bridge Bank.
#[path = "probe_predecessor.rs"]
mod predecessor;

use jetstreamer_historical_protocol_current::{
    InitialState, InitializedSource, MAINNET_GENESIS_HASH, PROTOCOL_VERSION, Request, RequestBody,
    Response, ResponseBody, read_frame, write_frame,
};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    env,
    fs::File,
    io::{self, BufReader},
    os::unix::fs::MetadataExt,
    path::Path,
    process::{Command, Stdio},
};

const BOOTSTRAP: u64 = 73_184_041;
const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch169-overlap-73184041-intake-20261202-v1/snapshot-73184041-jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ.tar.zst";
const SNAPSHOT_SHA: &str = "2c2addcfa16d757ab6a885656e1a7e4da5ce1da6c39aa4d9de348cb348b03990";
const CUSTODY_SHA: &str = "8a121f4c8d1f503193c8f4ecb08fa276535ca06b4b331cf164efcf3e1d2d60d3";
const GENESIS_SHA: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
const BANK: &str = "DrW7vcEKy19m4ymD5F7MnexqbKz4q4t3jLpqAApZ6v1E";
const ACCOUNTS: &str = "jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ";
const POH: &str = "3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz";

struct Scope<'a> {
    slot: u64,
    snapshot: &'a str,
    snapshot_sha: &'a str,
    snapshot_identity: Option<Identity>,
    custody: &'a str,
    custody_sha: &'a str,
    bank: Option<&'static str>,
    accounts: &'static str,
    poh: &'static str,
    schema: &'static str,
}

const ORIGINAL: Scope<'static> = Scope {
    slot: BOOTSTRAP,
    snapshot: SNAPSHOT,
    snapshot_sha: SNAPSHOT_SHA,
    snapshot_identity: None,
    custody: "/home/sol/.jetstreamer-private/epoch169-overlap-73184041-intake-20261202-v1/BOOTSTRAP_CUSTODY.json",
    custody_sha: CUSTODY_SHA,
    bank: Some(BANK),
    accounts: ACCOUNTS,
    poh: POH,
    schema: "horizon-169-bridge-native-bootstrap-v1",
};

const REPAIR: Scope<'static> = Scope {
    slot: 73_231_504,
    snapshot: "/home/sol/.jetstreamer-private/epoch169-repair-73231504-intake-20261203-v1/snapshot/snapshot-73231504-4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is.tar.zst",
    snapshot_sha: "ed23f0ff43a0926ac9ca305025fbb7080c7cf17797c06ba48a78deedc491e95a",
    snapshot_identity: None,
    custody: "/home/sol/.jetstreamer-private/anza-169-retained-poh-run-20261203-v1/VERIFIED_REPAIR_SNAPSHOT.json",
    custody_sha: "fca3d5212f3e04aad0645531ebb46cc9a4a09d25b55d94139a1bbf3d457b8767",
    // The worker verifies the Bank loaded from the pinned snapshot. Record
    // that Bank hash for the replay parent to check on its own restore.
    bank: None,
    accounts: "4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is",
    poh: "HSvQHXmWMcawS1qrHNYqGLkU2Ukx7JzJFAJ9T1LB55HW",
    schema: "horizon-169-repair-native-bootstrap-v1",
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Identity = (u64, u64, u64, i64, i64, i64, i64);

fn require(condition: bool, cause: &'static str) -> Result<()> {
    if condition {
        Ok(())
    } else {
        Err(io::Error::new(io::ErrorKind::InvalidData, cause).into())
    }
}

fn identity(file: &File) -> Result<Identity> {
    let info = file.metadata()?;
    require(
        info.is_file() && info.nlink() == 1,
        "expected singly linked file",
    )?;
    Ok((
        info.dev(),
        info.ino(),
        info.len(),
        info.mtime(),
        info.mtime_nsec(),
        info.ctime(),
        info.ctime_nsec(),
    ))
}

fn open_bound(path: &Path, expected: &str) -> Result<(File, Identity)> {
    require(
        path.is_absolute() && path.canonicalize()? == path,
        "non-canonical file",
    )?;
    let mut input = File::open(path)?;
    let before = identity(&input)?;
    let mut sha = Sha256::new();
    io::copy(&mut input, &mut sha)?;
    require(
        format!("{:x}", sha.finalize()) == expected,
        "input SHA-256 mismatch",
    )?;
    require(
        identity(&input)? == before && identity(&File::open(path)?)? == before,
        "input changed while hashing",
    )?;
    Ok((input, before))
}

fn hash_text(bytes: &[u8]) -> Result<String> {
    require(bytes.len() == 32, "unexpected native hash length")?;
    Ok(bs58::encode(bytes).into_string())
}

fn probe(scope: &Scope<'_>, worker: &Path, ledger: &str, scratch: &str) -> Result<Value> {
    let mut child = Command::new(worker)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("LANG", "C")
        .env("RAYON_NUM_THREADS", "2")
        .env("SOLANA_RAYON_THREADS", "2")
        .env("JETSTREAMER_HISTORICAL_POH_THREADS", "2")
        .env("TMPDIR", scratch)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit())
        .spawn()?;
    let result = (|| -> Result<Value> {
        let mut input = child.stdin.take().ok_or("missing worker stdin")?;
        let mut output = BufReader::new(child.stdout.take().ok_or("missing worker stdout")?);
        let mut exchange = |id, body| -> Result<ResponseBody> {
            write_frame(&mut input, &Request { id, body })?;
            let response: Response = read_frame(&mut output)?.ok_or("worker IPC ended")?;
            require(
                response.request_id == id,
                "worker reply is for another request",
            )?;
            match response.body {
                ResponseBody::Error(error) => Err(format!("worker refused: {error:?}").into()),
                body => Ok(body),
            }
        };
        let ResponseBody::Handshake(handshake) = exchange(
            1,
            RequestBody::Hello {
                protocol_version: PROTOCOL_VERSION,
            },
        )?
        else {
            return Err("unexpected worker handshake response".into());
        };
        require(
            handshake.protocol_version == PROTOCOL_VERSION
                && handshake.backend_id == "solana-v1.5.8"
                && handshake.solana_tag == "v1.5.8"
                && handshake.solana_commit == "460c643f8e549d22c09a9cddc3b0f5be9c7b2204"
                && handshake.rust_toolchain == "rustc 1.49.0 (e1884a8e3 2020-12-29)"
                && handshake.target == "x86_64-unknown-linux-gnu"
                && handshake.required_genesis_hash == MAINNET_GENESIS_HASH,
            "unexpected worker build or protocol",
        )?;
        let ResponseBody::Initialized(initialized) = exchange(
            2,
            RequestBody::Initialize {
                ledger_path: ledger.into(),
                initial_state: InitialState::SnapshotArchive {
                    archive_path: scope.snapshot.into(),
                },
                scratch_root: Some(scratch.into()),
            },
        )?
        else {
            return Err("unexpected worker initialization response".into());
        };
        let InitializedSource::SnapshotArchive {
            archive_path,
            expected_accounts_hash,
        } = initialized.source
        else {
            return Err("worker opened another state source".into());
        };
        require(
            archive_path == scope.snapshot
                && hash_text(&expected_accounts_hash)? == scope.accounts
                && initialized.genesis_hash == MAINNET_GENESIS_HASH
                && initialized.slot == scope.slot
                && initialized.ticks_per_slot == 64
                && hash_text(&initialized.last_blockhash)? == scope.poh,
            "initialized Bank does not match the archive and left seam",
        )?;
        let ResponseBody::Checkpoint(checkpoint) =
            exchange(3, RequestBody::FreezeCheckpoint { slot: scope.slot })?
        else {
            return Err("unexpected worker checkpoint response".into());
        };
        let bank_hash = hash_text(&checkpoint.bank_hash)?;
        require(
            checkpoint.slot == scope.slot
                && checkpoint.bank_hash.iter().any(|&byte| byte != 0)
                && scope.bank.is_none_or(|expected| bank_hash == expected)
                && hash_text(&checkpoint.accounts_hash)? == scope.accounts
                && hash_text(&checkpoint.last_blockhash)? == scope.poh
                && checkpoint.tick_height == (scope.slot + 1) * initialized.ticks_per_slot
                && checkpoint.slot_complete
                && checkpoint.writes.is_empty()
                && checkpoint.next_write_version == initialized.next_write_version
                && checkpoint.capitalization > 0
                && checkpoint.transaction_count > 0,
            "frozen Bank does not match its checkpoint, PoH, or account commitments",
        )?;
        require(
            matches!(
                exchange(4, RequestBody::Shutdown)?,
                ResponseBody::ShuttingDown
            ),
            "worker failed to acknowledge shutdown",
        )?;
        Ok(json!({
            "slot": checkpoint.slot,
            "bank_hash": bank_hash,
            "accounts_hash": scope.accounts,
            "last_blockhash": scope.poh,
            "capitalization": checkpoint.capitalization,
            "transaction_count": checkpoint.transaction_count,
            "tick_height": checkpoint.tick_height,
            "slot_complete": checkpoint.slot_complete,
            "write_count": checkpoint.writes.len(),
            "next_write_version": checkpoint.next_write_version
        }))
    })();
    if result.is_err() {
        let _ = child.kill();
    }
    let status = child.wait()?;
    let checkpoint = result?;
    require(status.success(), "worker failed to shut down cleanly")?;
    Ok(checkpoint)
}

fn run_probe(
    scope: &Scope<'_>,
    worker: &str,
    worker_sha: &str,
    ledger: &str,
    scratch: &str,
) -> Result<Value> {
    let worker = Path::new(worker);
    let ledger = Path::new(ledger);
    require(
        ledger.is_absolute() && ledger.canonicalize()? == ledger,
        "ledger directory must be canonical",
    )?;
    require(
        matches!(ledger.join("genesis.bin").symlink_metadata(), Err(e) if e.kind() == io::ErrorKind::NotFound),
        "a pre-extracted genesis could override the bound genesis archive",
    )?;
    let genesis = ledger.join("genesis.tar.bz2");
    let scratch_path = Path::new(scratch);
    require(
        scratch_path.is_absolute()
            && scratch_path.canonicalize()? == scratch_path
            && scratch_path.read_dir()?.next().is_none(),
        "scratch must be canonical and empty",
    )?;
    let sources = [
        (worker, worker_sha),
        (Path::new(scope.snapshot), scope.snapshot_sha),
        (Path::new(scope.custody), scope.custody_sha),
        (genesis.as_path(), GENESIS_SHA),
    ];
    let opened = sources
        .iter()
        .map(|(path, sha)| open_bound(path, sha))
        .collect::<Result<Vec<_>>>()?;
    require(
        scope
            .snapshot_identity
            .is_none_or(|expected| opened[1].1 == expected),
        "opened snapshot differs from the generation restore identity",
    )?;
    let checkpoint = probe(
        scope,
        worker,
        ledger.to_str().ok_or("non-UTF-8 ledger path")?,
        scratch,
    )?;
    for ((path, _), (file, original)) in sources.into_iter().zip(opened) {
        require(
            identity(&file)? == original && identity(&File::open(path)?)? == original,
            "probe input changed",
        )?;
    }
    require(
        scratch_path.read_dir()?.next().is_none(),
        "worker scratch did not drain",
    )?;
    Ok(json!({
        "schema": scope.schema,
        "snapshot_sha256": scope.snapshot_sha,
        "custody_sha256": scope.custody_sha,
        "genesis_sha256": GENESIS_SHA,
        "worker_sha256": worker_sha,
        "entry_requests_sent": 0,
        "natural_worker_exit": true,
        "checkpoint": checkpoint
    }))
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let result = match args.as_slice() {
        [check, mode, restore, worker] if check == "check-predecessor" => {
            predecessor::check(mode, restore, worker)?
        }
        [worker, worker_sha, ledger, scratch] => {
            run_probe(&ORIGINAL, worker, worker_sha, ledger, scratch)?
        }
        [mode, worker, worker_sha, ledger, scratch] if mode == "repair-73231504" => {
            run_probe(&REPAIR, worker, worker_sha, ledger, scratch)?
        }
        [mode, restore, worker, ledger, scratch] => {
            predecessor::run(mode, restore, worker, ledger, scratch)?
        }
        _ => return Err(concat!(
            "usage: probe-bridge-bank [repair-73231504] WORKER WORKER_SHA256 LEDGER EMPTY_SCRATCH\n",
            "       probe-bridge-bank predecessor-SLOT RESTORE_SHA256 WORKER_SEAL_SHA256 LEDGER EMPTY_SCRATCH\n",
            "       probe-bridge-bank check-predecessor predecessor-SLOT RESTORE_SHA256 WORKER_SEAL_SHA256",
        )
        .into()),
    };
    println!("{result}");
    Ok(())
}
