//! Compare the complete predecessor prefix with the guarded retained-bootstrap replay.
use super::*;
use std::io::BufReader;

const EPOCH: u64 = 227;
const FIRST: u64 = 98_064_000;
const PREDECESSOR_LAST: u64 = 98_095_759;
const SUCCESSOR_LAST: u64 = 98_103_492;
const ANCHOR: &str = "FwjV7At7SUUpNynvxka4otenHTc9jKY91z8pLdeuv5Z1";
const PREDECESSOR_BLOCK: &str = "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ";
const SUCCESSOR_BLOCK: &str = "7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT";
const SUCCESSOR_ACCOUNTS: &str = "BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB";
const PRIOR_INVOCATION: &str = "92b8bd7835be4dcbbb37211dc8b57597";
const VERIFY: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-private-verification-v1/verification.json";
const PRIOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1/output/epoch-227-through-98095759.jet";

struct Successor {
    state: &'static str,
    archive: &'static str,
    unit: &'static str,
    launch_schema: &'static str,
    result_schema: &'static str,
    profile_digest: &'static str,
}

const ORIGINAL: Successor = Successor {
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-production-v1",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1/output/epoch-227-through-98103492.jet",
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-v1.service",
    launch_schema: "foundation-epoch227-checkpoint-98103492-launch-v1",
    result_schema: "foundation-epoch227-98103492-retained-overlap-v1",
    profile_digest: "dc9cf4b3d5b8ed6d3eb0596a08f2fbb2dab94f18f681bf9741fd3449d34b1fe0",
};

const REPAIR: Successor = Successor {
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-production-v1",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-repair-v1/output/epoch-227-through-98103492.jet",
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-repair-v1.service",
    launch_schema: "foundation-epoch227-checkpoint-98103492-repair-launch-v1",
    result_schema: "foundation-epoch227-98103492-repair-retained-overlap-v1",
    profile_digest: "4b32c1bf882898da43a73d76e76edecf3cf3a2dd5df451f5e266a675cfa49175",
};

fn capture(expected: &str, reference: &Value, last: u64) -> Result<Overlap> {
    let path = Path::new(expected);
    let sha = reference["sha256"].as_str().context("archive SHA-256")?;
    ensure!(
        reference["path"] == expected && hex(sha, 64),
        "foreign epoch 227 archive"
    );
    let (file, identity) = open(path)?;
    let metadata = file.metadata()?;
    ensure!(
        metadata.uid() == 0
            && metadata.mode() & 0o222 == 0
            && (1..=12u64 << 30).contains(&identity.bytes),
        "epoch 227 archive custody or byte cap differs"
    );
    let mut stream = BufReader::new(&file);
    let mut hash = Sha256::new();
    let mut buffer = vec![0; 1 << 20];
    loop {
        let length = stream.read(&mut buffer)?;
        if length == 0 {
            break;
        }
        hash.update(&buffer[..length]);
    }
    ensure!(
        sha256_hex_string(&hash.finalize().into()) == sha,
        "epoch 227 archive SHA-256 differs"
    );
    stream.rewind()?;
    let mut reader = ArchiveReader::open(stream)?;
    let header = reader.header();
    ensure!(
        header.epoch == EPOCH
            && header.slot_start == FIRST
            && header.slot_count == last - FIRST + 1,
        "epoch 227 archive bounds differ"
    );
    reader.verify_chain = true;
    let prefix = FIRST..PREDECESSOR_LAST + 1;
    let mut comparison = Overlap::new(EPOCH, prefix.clone(), ANCHOR, Some(FIRST..last + 1));
    let visited = reader.read_slots(prefix.start, prefix.end - prefix.start, &mut comparison)?;
    comparison.validate(visited, true)?;
    ensure!(
        comparison.parent_hash == PREDECESSOR_BLOCK,
        "epoch 227 overlap checkpoint differs"
    );
    unchanged(path, &file, identity)?;
    Ok(comparison)
}

pub(super) fn compare(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&ORIGINAL, prior_sha, successor_sha)
}

pub(super) fn compare_repair(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&REPAIR, prior_sha, successor_sha)
}

fn compare_successor(route: &Successor, prior_sha: &str, successor_sha: &str) -> Result<Value> {
    let launch_path = format!("{}/launch.json", route.state);
    let terminal_path = format!("{}/terminal.json", route.state);
    let pid1_path = format!("{}/pid1.jsonl", route.state);
    let prior = bound_json(VERIFY, prior_sha)?;
    ensure!(
        prior["schema"] == "foundation-epoch227-98095759-private-full-poh-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == PRIOR_INVOCATION
            && prior["slots"] == json!([FIRST, PREDECESSOR_LAST])
            && prior["positions"] == PREDECESSOR_LAST - FIRST + 1
            && prior["full_poh_verified"] == true
            && prior["terminal_blockhash"] == PREDECESSOR_BLOCK
            && prior["publication_authorized"] == false,
        "epoch 227 predecessor lacks full PoH qualification"
    );
    let terminal = bound_json(&terminal_path, successor_sha)?;
    let invocation = terminal["invocation_id"]
        .as_str()
        .context("successor invocation")?;
    let launch_sha = terminal["launch"]["sha256"]
        .as_str()
        .context("successor launch digest")?;
    ensure!(
        terminal["launch"]["path"] == launch_path
            && hex(invocation, 32)
            && invocation != PRIOR_INVOCATION,
        "epoch 227 successor launch binding differs"
    );
    let launch = bound_json(&launch_path, launch_sha)?;
    ensure!(
        terminal["schema"] == "foundation-epoch227-checkpoint-98103492-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == route.unit
            && terminal["exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["protective_stop"].is_null()
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["terminal_accounts_hash"] == SUCCESSOR_ACCOUNTS
            && terminal["terminal_blockhash"] == SUCCESSOR_BLOCK
            && terminal["publication_authorized"] == false
            && launch["schema"] == route.launch_schema
            && launch["epoch"] == EPOCH
            && launch["unit"] == route.unit
            && launch["invocation_id"] == invocation
            && launch["publication_authorized"] == false
            && launch["profile"]["sha256"] == route.profile_digest
            && terminal["pid1"]["path"] == pid1_path,
        "epoch 227 successor lacks its successful drained checkpoint"
    );
    let pid1_digest = terminal["pid1"]["sha256"]
        .as_str()
        .context("PID 1 receipt digest")?;
    let pid1 = bound_bytes(Path::new(&pid1_path), pid1_digest, JSON_LIMIT, true)?;
    let events = std::str::from_utf8(&pid1)?
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<Result<Vec<_>, _>>()?;
    ensure!(
        events
            .iter()
            .filter(|row| row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["UNIT"] == route.unit
                && row["INVOCATION_ID"] == invocation
                && row["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448")
            .count()
            == 1,
        "epoch 227 successor lacks a unique PID 1 success event"
    );
    let old = capture(PRIOR_ARCHIVE, &prior["archive"], PREDECESSOR_LAST)?;
    let new = capture(route.archive, &terminal["private_output"], SUCCESSOR_LAST)?;
    let digest = normalized::compare("epoch 227 retained bootstrap", &old, &new)?;
    Ok(json!({
        "schema":route.result_schema, "epoch":EPOCH,
        "first_slot":FIRST, "last_slot":PREDECESSOR_LAST, "positions":PREDECESSOR_LAST - FIRST + 1,
        "terminal_overlap_blockhash":PREDECESSOR_BLOCK, "normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":VERIFY,"sha256":prior_sha}, "predecessor_archive":prior["archive"],
        "successor_terminal":{"path":terminal_path,"sha256":successor_sha}, "successor_archive":terminal["private_output"],
        "successor_invocation":invocation, "publication_authorized":false,
    }))
}
