//! Read-only selection of the exact stopped epoch 170 interval through its signed checkpoint.
use super::{
    PrefixView,
    epoch167_assembly::{doc, open},
    invalid,
    selected_prefix::{self, Layout, Selected, hex},
};
use jetstreamer_horizon::archive::{ArchiveProvenance, ArchiveReader, BucketHeader};
use lencode::prelude::*;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::File,
    io::{self, Read, Seek, SeekFrom},
    os::unix::fs::MetadataExt,
    path::Path,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
pub(super) const FIRST: u64 = 73_746_883;
pub(super) const LAST: u64 = 73_760_367;
const PHYSICAL_END: u64 = 73_764_163;
const BYTES: u64 = 4_887_402_614;
const SHA: &str = "cfcf72316045bc240b8ee8b572ebdd6c3527dc4dd66e6948e062f0ae1e08752b";
const SOURCE: &str = concat!(
    "/home/sol/.jetstreamer-private/epoch170-standard-lane-20261109-v1/replacement-local3retry7-20261110-v1/",
    "replacement-local3retry10-20261121-v1/metered-hourly-20261124-v1/",
    "from-73746882-to-73766969-v1/ledger/epoch-170.diagnostic.jet"
);
const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const LEFT: (&str, &str) = (
    "epoch170-from-73746882-20261127-v1/CLOSED_PREDECESSOR_COMPARISON.json",
    "474e18d48d11cf0f82115cddf446ea57457cdb7dac236ed90b9410ea503240c8",
);
const RIGHT: (&str, &str) = (
    "epoch170-from-73766969-gap-20261128-v1/THIRD_CLOSED_COMPARISON.json",
    "d6b93f8deedb8110fa0011588c07a95dae5a50d2438f74df10966ab8c7b9f4ba",
);
const STOP: (&str, &str) = (
    "epoch170-from-73746882-20261127-v1/guard-receipts/stop-completion.json",
    "68148f92fdbad715b40200416efb1ac6dc040111bb167d0d5d5ceb33241ed680",
);
const PACKET: (&str, &str) = (
    "epoch170-from-73760367-20261128-v1/package/source-packet.json",
    "b7d63248b4e83a6ebfe04b9ee54e3fb9d40c71d8597e535f8a01526878f09061",
);
const VOTE: (&str, &str) = (
    "epoch170-from-73746882-20261127-v1/package/reference-73760367.json",
    "f30e1752318adbf5f697f1fd4d13969006452d9f42b17961964df4760ef45c2c",
);
const INVOCATION: &str = "c3ab30cfeb05428bb8f5c48a5a44822c";
const RAW_START: u64 = 54_785_435_040;
const RAW_END: u64 = 54_804_617_193;

fn require(pass: bool, message: &'static str) -> io::Result<()> {
    if pass { Ok(()) } else { Err(invalid(message)) }
}

fn evidence((name, sha): (&str, &str)) -> Result<Value> {
    doc(&Path::new(RT).join(name), sha, 0)
}

fn checkpoint_evidence() -> Result<(Value, Value, Value)> {
    let previous = evidence(LEFT)?;
    let next = evidence(RIGHT)?;
    let stop = evidence(STOP)?;
    let packet = evidence(PACKET)?;
    let vote = evidence(VOTE)?;
    let old = &previous["checkpoints"][1];
    let current = &next["checkpoints"][0];
    let log_pin = &packet["original_log"];
    let log_path = Path::new(
        log_pin["path"]
            .as_str()
            .ok_or("missing historical log path")?,
    );
    let mut log = open(log_path)?;
    let m = log.metadata()?;
    require(
        log_path
            == Path::new(SOURCE)
                .parent()
                .unwrap()
                .parent()
                .unwrap()
                .join("producer-attempt2.log")
            && m.uid() == 0
            && m.len() == 1_604_740
            && log_pin["device"] == m.dev()
            && log_pin["inode"] == m.ino()
            && log_pin["length"] == m.len(),
        "different stopped interval replay log",
    )?;
    let mut raw = Vec::new();
    log.by_ref().take(m.len() + 1).read_to_end(&mut raw)?;
    require(
        log_pin["sha256"] == hex(&Sha256::digest(&raw))
            && stop["producer_invocation_id"] == INVOCATION
            && stop["terminal"]["invocation_id"] == INVOCATION
            && stop["terminal"]["active"] == "inactive"
            && stop["terminal"]["pid"] == 0
            && stop["scratch_deleted"] == false
            && old["slot"] == FIRST - 1
            && current["slot"] == LAST
            && vote["slot"] == LAST
            && old["slot_complete"] == true
            && current["slot_complete"] == true
            && current["bank_hash"] == vote["bank_hash"]
            && current["last_blockhash"] == vote["last_blockhash"],
        "stopped interval does not bind exact drain and signed Bank",
    )?;
    let messages = std::str::from_utf8(&raw)?;
    let lines: Vec<_> = messages
        .lines()
        .filter(|line| line.contains("historical checkpoint slot="))
        .collect();
    let first = lines.first().ok_or("missing bootstrap log checkpoint")?;
    let final_line = log_pin["checkpoint_line"]
        .as_str()
        .ok_or("missing signed checkpoint log")?;
    require(
        lines.contains(&final_line),
        "signed checkpoint disappeared from stopped log",
    )?;
    let bindings = |line: &str, slot: u64, reference: &Value, next_raw: u64| {
        [
            ("slot", slot.to_string()),
            (
                "bank_hash",
                reference["bank_hash"].as_str().unwrap_or("").into(),
            ),
            (
                "accounts_hash",
                reference["accounts_hash"].as_str().unwrap_or("").into(),
            ),
            (
                "last_blockhash",
                reference["last_blockhash"].as_str().unwrap_or("").into(),
            ),
            ("capitalization", reference["capitalization"].to_string()),
            ("transactions", reference["transaction_count"].to_string()),
            ("tick_height", reference["tick_height"].to_string()),
            ("complete", "true".into()),
            ("next_write_version", next_raw.to_string()),
        ]
        .iter()
        .all(|(k, v)| {
            line.split_whitespace()
                .any(|word| word == format!("{k}={v}"))
        })
    };
    require(
        bindings(first, FIRST - 1, old, RAW_START) && bindings(final_line, LAST, current, RAW_END),
        "restored Bank and stopped source do not share checkpoint semantics",
    )?;
    let mut bootstrap = old.clone();
    bootstrap["next_write_version"] = RAW_START.into();
    let mut terminal = current.clone();
    terminal["next_write_version"] = RAW_END.into();
    Ok((bootstrap, terminal, next["checkpoints"][0].clone()))
}

fn check_identity(file: &File) -> io::Result<()> {
    let m = file.metadata()?;
    let stamp = (1795825286, 3859549);
    require(
        m.is_file()
            && m.nlink() == 1
            && (m.uid(), m.gid()) == (1001, 1003)
            && (m.dev(), m.ino(), m.len()) == (64512, 115474509, BYTES)
            && (m.mtime(), m.mtime_nsec()) == stamp
            && (m.ctime(), m.ctime_nsec()) == stamp,
        "changed stopped epoch 170 interval archive",
    )
}

pub(super) fn selected(input: &mut File) -> Result<(Layout, Value, Value, Value)> {
    let (bootstrap, terminal, next) = checkpoint_evidence()?;
    check_identity(input)?;
    let (original, provenance, entries) = {
        let reader = ArchiveReader::open(PrefixView::open(&mut *input, 170, FIRST, PHYSICAL_END)?)?;
        let header = reader.header().clone();
        let Some(ArchiveProvenance::V2(provenance)) = reader.provenance()? else {
            return Err("missing original V2 provenance".into());
        };
        require(
            header.slot_count == 20_087
                && provenance.base.bootstrap_slot == FIRST - 1
                && provenance.base.bootstrap_state_hash.to_string() == bootstrap["accounts_hash"]
                && hex(&provenance.worker_executable_sha256)
                    == "b0219574172b54b251b4f2feda6285ca3b6bee5f2830a0d46e69ee8ea2275541",
            "different stopped interval provenance",
        )?;
        let index = reader.bucket_index();
        (
            header,
            provenance,
            index[..index.partition_point(|x| x.first_slot <= LAST)].to_vec(),
        )
    };
    input.seek(SeekFrom::Start(entries[0].offset))?;
    let start = BucketHeader::decode_ext(input, None)?;
    require(
        start.poh_start_hash.to_string() == bootstrap["last_blockhash"],
        "different stopped interval initial PoH",
    )?;
    let layout = selected_prefix::cut(
        input,
        &original,
        ArchiveProvenance::V2(provenance),
        &entries,
        LAST + 1,
    )?;
    selected_prefix::boundaries(input, &original, &entries, &layout, LAST + 1)?;
    Ok((layout, bootstrap, terminal, next))
}

pub(super) fn source() -> Result<File> {
    let file = open(Path::new(SOURCE))?;
    check_identity(&file)?;
    Ok(file)
}

pub(super) fn run() -> Result<()> {
    let mut input = source()?;
    let (layout, bootstrap, terminal, successor) = selected(&mut input)?;
    let (physical, selected, bytes) = selected_prefix::hashes(&mut input, &layout)?;
    require(
        bytes == BYTES && hex(&physical) == SHA,
        "changed stopped interval digest",
    )?;
    let seen = selected_prefix::semantic_read(Selected::new(&mut input, &layout), LAST + 1)?;
    require(
        seen.last_block == Some(LAST)
            && bs58::encode(seen.last_hash).into_string() == terminal["last_blockhash"]
            && seen.first_raw == Some(RAW_START)
            && seen.next_raw == Some(RAW_END),
        "selected interval missed signed PoH or raw cursor",
    )?;
    check_identity(&input)?;
    source()?;
    println!(
        "{}",
        json!({
            "schema":"horizon-170-stopped-middle-selection-v1", "epoch":170, "first":FIRST, "last":LAST,
            "source":SOURCE, "source_bytes":BYTES, "source_sha256":SHA,
            "selected_bytes":layout.len(), "selected_sha256":hex(&selected), "semantic_sha256":hex(&seen.semantic),
            "bootstrap":bootstrap, "terminal":terminal, "successor_bootstrap":successor,
            "physical_archive_bytes_written":0, "publication_authorized":false
        })
    );
    Ok(())
}
