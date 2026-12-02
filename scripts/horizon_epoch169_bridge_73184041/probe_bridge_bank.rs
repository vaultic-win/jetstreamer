//! Independently restore and freeze the authenticated epoch 169 bridge Bank.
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

fn probe(worker: &Path, ledger: &str, scratch: &str) -> Result<Value> {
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
                    archive_path: SNAPSHOT.into(),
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
            archive_path == SNAPSHOT
                && hash_text(&expected_accounts_hash)? == ACCOUNTS
                && initialized.genesis_hash == MAINNET_GENESIS_HASH
                && initialized.slot == BOOTSTRAP
                && initialized.ticks_per_slot == 64
                && hash_text(&initialized.last_blockhash)? == POH,
            "initialized Bank does not match the archive and left seam",
        )?;
        let ResponseBody::Checkpoint(checkpoint) =
            exchange(3, RequestBody::FreezeCheckpoint { slot: BOOTSTRAP })?
        else {
            return Err("unexpected worker checkpoint response".into());
        };
        require(
            checkpoint.slot == BOOTSTRAP
                && hash_text(&checkpoint.bank_hash)? == BANK
                && hash_text(&checkpoint.accounts_hash)? == ACCOUNTS
                && hash_text(&checkpoint.last_blockhash)? == POH
                && checkpoint.tick_height == (BOOTSTRAP + 1) * initialized.ticks_per_slot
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
            "bank_hash": BANK,
            "accounts_hash": ACCOUNTS,
            "last_blockhash": POH,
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

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let [worker, worker_sha, ledger, scratch] = args.as_slice() else {
        return Err("usage: probe-bridge-bank WORKER WORKER_SHA256 LEDGER EMPTY_SCRATCH".into());
    };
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
    let custody = Path::new(SNAPSHOT).with_file_name("BOOTSTRAP_CUSTODY.json");
    let sources = [
        (worker, worker_sha.as_str()),
        (Path::new(SNAPSHOT), SNAPSHOT_SHA),
        (custody.as_path(), CUSTODY_SHA),
        (genesis.as_path(), GENESIS_SHA),
    ];
    let opened = sources
        .iter()
        .map(|(path, sha)| open_bound(path, sha))
        .collect::<Result<Vec<_>>>()?;
    let checkpoint = probe(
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
    println!(
        "{}",
        json!({
            "schema": "horizon-169-bridge-native-bootstrap-v1",
            "snapshot_sha256": SNAPSHOT_SHA,
            "custody_sha256": CUSTODY_SHA,
            "genesis_sha256": GENESIS_SHA,
            "worker_sha256": worker_sha,
            "entry_requests_sent": 0,
            "natural_worker_exit": true,
            "checkpoint": checkpoint
        })
    );
    Ok(())
}
