//! Restore one sealed historical snapshot and report its frozen Bank.
use jetstreamer_historical_protocol_current::{
    Handshake, InitialState, InitializedSource, MAINNET_GENESIS_HASH, PROTOCOL_VERSION, Request,
    RequestBody, Response, ResponseBody, read_frame, write_frame,
};
use serde_json::{Value, json};
use std::{
    env, fs,
    io::{BufReader, Error, ErrorKind},
    path::Path,
    process::{Command, Stdio},
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn require(condition: bool, message: &'static str) -> Result<()> {
    if !condition {
        return Err(Error::new(ErrorKind::InvalidData, message).into());
    }
    Ok(())
}

fn hash(bytes: &[u8]) -> Result<String> {
    require(bytes.len() == 32, "worker returned an invalid hash length")?;
    Ok(bs58::encode(bytes).into_string())
}

fn summarize(probe: &Value, reference: &Value) -> Value {
    let consensus_fields = [
        "slot",
        "bank_hash",
        "accounts_hash",
        "last_blockhash",
        "capitalization",
        "transaction_count",
        "tick_height",
        "slot_complete",
    ];
    let differences: Vec<_> = consensus_fields
        .into_iter()
        .filter(|field| probe[field] != reference[field])
        .collect();
    json!({
        "consensus_match": differences.is_empty(),
        "differing_consensus_fields": differences,
        "write_version_cursor_match": probe["next_write_version"] == reference["next_write_version"],
    })
}

fn probe(scope: &Value) -> Result<(Handshake, Value)> {
    let worker = scope["worker"].as_str().ok_or("missing worker path")?;
    let ledger = scope["ledger"].as_str().ok_or("missing ledger path")?;
    let scratch = scope["scratch"].as_str().ok_or("missing scratch path")?;
    let snapshot = scope["snapshot"].as_str().ok_or("missing snapshot path")?;
    let reference = &scope["reference"];
    let slot = reference["slot"].as_u64().ok_or("missing Bank slot")?;
    require(
        Path::new(ledger).join("genesis.tar.bz2").is_file()
            && !Path::new(ledger).join("genesis.bin").exists()
            && Path::new(scratch).read_dir()?.next().is_none(),
        "expected sealed genesis and empty scratch",
    )?;
    let threads = scope["threads"]
        .as_u64()
        .ok_or("missing thread bound")?
        .to_string();
    let mut child = Command::new(worker)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("LANG", "C")
        .env("RAYON_NUM_THREADS", &threads)
        .env("SOLANA_RAYON_THREADS", &threads)
        .env("JETSTREAMER_HISTORICAL_POH_THREADS", &threads)
        .env("TMPDIR", scratch)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit())
        .spawn()?;
    let result = (|| -> Result<_> {
        let mut input = child.stdin.take().ok_or("worker stdin unavailable")?;
        let mut output = BufReader::new(child.stdout.take().ok_or("worker stdout unavailable")?);
        let mut exchange = |id, body| -> Result<ResponseBody> {
            write_frame(&mut input, &Request { id, body })?;
            let response: Response =
                read_frame(&mut output)?.ok_or("worker exited without reply")?;
            require(response.request_id == id, "worker response ID differed")?;
            match response.body {
                ResponseBody::Error(error) => Err(format!("worker error: {error:?}").into()),
                body => Ok(body),
            }
        };
        let ResponseBody::Handshake(hello) = exchange(
            1,
            RequestBody::Hello {
                protocol_version: PROTOCOL_VERSION,
            },
        )?
        else {
            return Err("expected worker handshake".into());
        };
        require(
            hello.protocol_version == PROTOCOL_VERSION
                && hello.backend_id == scope["backend"]
                && hello.solana_tag == scope["tag"]
                && hello.solana_commit == scope["solana_commit"]
                && hello.rust_toolchain == scope["toolchain"]
                && hello.target == "x86_64-unknown-linux-gnu"
                && hello.required_genesis_hash == MAINNET_GENESIS_HASH,
            "worker handshake differed from its build binding",
        )?;
        let ResponseBody::Initialized(initial) = exchange(
            2,
            RequestBody::Initialize {
                ledger_path: ledger.into(),
                initial_state: InitialState::SnapshotArchive {
                    archive_path: snapshot.into(),
                },
                scratch_root: Some(scratch.into()),
            },
        )?
        else {
            return Err("expected restored Bank identity".into());
        };
        let InitializedSource::SnapshotArchive {
            archive_path,
            expected_accounts_hash,
        } = initial.source
        else {
            return Err("worker restored another source type".into());
        };
        require(
            archive_path == snapshot
                && hash(&expected_accounts_hash)? == reference["accounts_hash"]
                && initial.genesis_hash == MAINNET_GENESIS_HASH
                && initial.slot == slot
                && initial.ticks_per_slot == 64,
            "worker initialized from another snapshot or chain",
        )?;
        eprintln!("restored Bank at slot {slot}; requesting independent freeze");
        let ResponseBody::Checkpoint(bank) = exchange(3, RequestBody::FreezeCheckpoint { slot })?
        else {
            return Err("expected frozen Bank checkpoint".into());
        };
        require(
            bank.slot == slot
                && bank.writes.is_empty()
                && bank.slot_complete
                && bank.last_blockhash == initial.last_blockhash
                && bank.next_write_version == initial.next_write_version,
            "restored Bank changed before its freeze",
        )?;
        require(
            matches!(
                exchange(4, RequestBody::Shutdown)?,
                ResponseBody::ShuttingDown
            ),
            "worker did not acknowledge shutdown",
        )?;
        Ok((
            hello,
            json!({
                "slot": bank.slot,
                "bank_hash": hash(&bank.bank_hash)?,
                "accounts_hash": hash(&bank.accounts_hash)?,
                "last_blockhash": hash(&bank.last_blockhash)?,
                "capitalization": bank.capitalization,
                "transaction_count": bank.transaction_count,
                "tick_height": bank.tick_height,
                "slot_complete": bank.slot_complete,
                "next_write_version": bank.next_write_version,
                "write_count": bank.writes.len(),
            }),
        ))
    })();
    if result.is_err() {
        let _ = child.kill();
    }
    let status = child.wait()?;
    let (hello, bank) = result?;
    require(
        status.success(),
        "worker did not exit cleanly after shutdown",
    )?;
    Ok((hello, bank))
}

fn main() -> Result<()> {
    let [program, scope_path]: [String; 2] = env::args()
        .collect::<Vec<_>>()
        .try_into()
        .map_err(|_| "expected a single bound scope path")?;
    let _ = program;
    let scope: Value = serde_json::from_slice(&fs::read(scope_path)?)?;
    let (hello, bank) = probe(&scope)?;
    println!(
        "{}",
        json!({
            "schema": "foundation-historical-bootstrap-bank-probe-v1",
            "invocation_id": env::var("INVOCATION_ID")?,
            "worker_handshake": hello,
            "comparison": summarize(&bank, &scope["reference"]),
            "checkpoint": bank,
            "reference": scope["reference"],
            "replay_entries_processed": 0,
            "publication_authorized": false,
        })
    );
    Ok(())
}
