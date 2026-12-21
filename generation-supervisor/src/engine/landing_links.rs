//! Recheck the independent finalized RPC observations pinned by the accepted
//! reader. A terminal alone (as in the original epoch 259 capture) is not a
//! link to the next epoch.
use crate::{planner::SLOTS, r2::Bound};
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

const MAINNET: &str = "https://api.mainnet-beta.solana.com";
const WINDOW: u64 = 1024;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Capture {
    endpoint: String,
    started_unix_seconds: u64,
    received_unix_seconds: u64,
    request: Request,
    response_sha256: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    jsonrpc: String,
    method: String,
    params: Value,
    id: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Response<T> {
    jsonrpc: String,
    id: u64,
    result: T,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Block {
    block_height: u64,
    #[serde(rename = "blockTime")]
    _time: Option<i64>,
    // Epoch-opening headers can include this count even with rewards disabled.
    #[serde(rename = "numRewardPartitions")]
    _reward_partitions: Option<u64>,
    parent_slot: u64,
    previous_blockhash: String,
    blockhash: String,
}

struct Evidence<'a> {
    files: BTreeMap<String, Bound>,
    read: &'a dyn Fn(&Bound) -> Result<Vec<u8>>,
}

fn pair<'a>(files: &'a Evidence<'_>, name: &str) -> Result<Option<(&'a Bound, &'a Bound)>> {
    match (
        files.files.get(&format!("{name}-request.json")),
        files.files.get(&format!("{name}.json")),
    ) {
        (None, None) => Ok(None),
        (Some(request), Some(response)) => Ok(Some((request, response))),
        _ => anyhow::bail!("incomplete {name} RPC pair"),
    }
}

fn rpc<T: serde::de::DeserializeOwned>(
    files: &Evidence<'_>,
    name: &str,
    method: &str,
    params: Value,
) -> Result<T> {
    let (request, response) = pair(files, name)?.context("missing finalized RPC pair")?;
    let capture: Capture = serde_json::from_slice(&(files.read)(request)?)?;
    let reply: Response<T> = serde_json::from_slice(&(files.read)(response)?)?;
    let call = capture.request;
    ensure!(
        capture.endpoint == MAINNET
            && capture.started_unix_seconds > 0
            && capture.started_unix_seconds <= capture.received_unix_seconds
            && capture.response_sha256 == response.sha256
            && call.jsonrpc == "2.0"
            && call.method == method
            && call.params == params
            && reply.jsonrpc == "2.0"
            && reply.id == call.id,
        "wrong finalized {name} RPC binding"
    );
    Ok(reply.result)
}

fn census(files: &Evidence<'_>, name: &str, start: u64, end: u64) -> Result<Vec<u64>> {
    let slots: Vec<u64> = rpc(
        files,
        name,
        "getBlocks",
        json!([start, end, {"commitment":"finalized"}]),
    )?;
    ensure!(
        !slots.is_empty()
            && slots.iter().all(|s| (start..=end).contains(s))
            && slots.windows(2).all(|w| w[0] < w[1]),
        "invalid finalized {name}"
    );
    Ok(slots)
}

fn block(files: &Evidence<'_>, name: &str, slot: u64) -> Result<Block> {
    let header: Block = rpc(
        files,
        name,
        "getBlock",
        json!([slot, {
            "commitment":"finalized", "transactionDetails":"none", "rewards":false,
            "maxSupportedTransactionVersion":0
        }]),
    )?;
    ensure!(
        header.parent_slot < slot && header.block_height <= slot,
        "invalid {name} order"
    );
    for hash in [&header.blockhash, &header.previous_blockhash] {
        ensure!(
            hash.len() <= 44 && bs58::decode(hash).into_vec()?.len() == 32,
            "invalid {name} blockhash"
        );
    }
    Ok(header)
}

fn link(
    files: &Evidence<'_>,
    names: [&str; 3],
    right: u64,
    slot: u64,
    hash: &Value,
    child_slot: u64,
    previous_slots: &[u64],
) -> Result<Value> {
    let parent = block(files, names[1], slot)?;
    let child = block(files, names[2], child_slot)?;
    ensure!(
        slot < right * SLOTS
            && child_slot >= right * SLOTS
            && hash.as_str() == Some(parent.blockhash.as_str())
            && child.parent_slot == slot
            && child.previous_blockhash == parent.blockhash
            && parent.block_height.checked_add(1) == Some(child.block_height),
        "finalized RPC link disagrees with reader at epoch {right}"
    );
    // On the right, the terminal header also names its own predecessor.
    // If observed by getBlocks, it must be the immediately preceding entry.
    if let Some(previous) = previous_slots.last() {
        ensure!(
            parent.parent_slot == *previous,
            "terminal parent disagrees with census"
        );
    }
    let mut evidence = BTreeMap::new();
    for name in names {
        let (request, response) = pair(files, name)?.context("missing link evidence")?;
        evidence.insert(
            name,
            json!({"request":request.sha256,"response":response.sha256}),
        );
    }
    Ok(json!({
        "schema":"generation-supervisor-finalized-link-v1",
        "left":right-1,"right":right,"slot":slot,"hash":parent.blockhash,"height":parent.block_height,
        "child_slot":child_slot,"child_hash":child.blockhash,"child_height":child.block_height,
        "evidence":evidence
    }))
}

/// `endpoint` comes from `r2::checked_boundary`. Only the reader's own pinned
/// captures can establish these facts. Unavailable sides still need a peer.
pub(super) fn finalized(endpoint: &Value, n: u64) -> Result<(Option<Value>, Option<Value>)> {
    finalized_with(endpoint, n, &Bound::read)
}

pub(super) fn finalized_with(
    endpoint: &Value,
    n: u64,
    read: &dyn Fn(&Bound) -> Result<Vec<u8>>,
) -> Result<(Option<Value>, Option<Value>)> {
    let start = n.checked_mul(SLOTS).context("epoch overflow")?;
    let next = start.checked_add(SLOTS).context("epoch overflow")?;
    let parent = endpoint["parent_slot"]
        .as_u64()
        .context("missing parent slot")?;
    let terminal = endpoint["terminal_slot"]
        .as_u64()
        .context("missing terminal slot")?;
    ensure!(
        endpoint["epoch"] == n && parent < start && (start..next).contains(&terminal),
        "wrong reader boundary"
    );
    let refs: Vec<Bound> = serde_json::from_value(endpoint["independent_evidence"].clone())?;
    let mut files = Evidence {
        files: BTreeMap::new(),
        read,
    };
    for pin in refs {
        let name = pin
            .path
            .file_name()
            .and_then(|s| s.to_str())
            .context("invalid evidence name")?
            .to_owned();
        ensure!(
            files.files.insert(name, pin).is_none(),
            "ambiguous RPC evidence name"
        );
    }
    let has = |name| Ok::<_, anyhow::Error>(pair(&files, name)?.is_some());
    let left = if has("first-block-census")? && has("first-block")? && has("parent-block")? {
        let first = census(&files, "first-block-census", start, start + WINDOW - 1)?[0];
        ensure!(first <= terminal, "first block after reader terminal");
        Some(link(
            &files,
            ["first-block-census", "parent-block", "first-block"],
            n,
            parent,
            &endpoint["parent_blockhash"],
            first,
            &[],
        )?)
    } else {
        None
    };

    let right =
        if has("terminal-block-census")? && has("terminal-block")? && has("successor-block")? {
            // The combined census covers the final and initial windows of two
            // epochs. Choose adjacent produced slots, allowing skips on both sides.
            let slots = census(
                &files,
                "terminal-block-census",
                next - WINDOW,
                next.checked_add(WINDOW - 1).context("census overflow")?,
            )?;
            let cut = slots.partition_point(|s| *s < next);
            ensure!(
                cut > 0 && cut < slots.len() && slots[cut - 1] == terminal,
                "finalized terminal census disagrees with reader"
            );
            let successor = slots[cut];
            if terminal == next - 1 {
                ensure!(
                    endpoint["schema"] == "horizon-current-reader-epoch-expectation-v1"
                        && endpoint["successor"].is_null(),
                    "unexpected reader successor"
                );
            } else {
                let (req, res) = pair(&files, "successor-block")?.context("missing successor")?;
                ensure!(
                    endpoint["schema"] == "horizon-current-reader-epoch-expectation-v2"
                        && endpoint["successor"]
                            == json!({"slot":successor,"request":req,"response":res}),
                    "skipped-tail successor differs from reader"
                );
            }
            Some(link(
                &files,
                ["terminal-block-census", "terminal-block", "successor-block"],
                n + 1,
                terminal,
                &endpoint["terminal_blockhash"],
                successor,
                &slots[..cut - 1],
            )?)
        } else {
            None
        };
    Ok((left, right))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::sha;
    use std::{fs, os::unix::fs::PermissionsExt, path::Path};

    const EPOCH: u64 = 289;
    const FIRST: u64 = EPOCH * SLOTS;
    const NEXT: u64 = FIRST + SLOTS;

    fn hash(x: u8) -> String {
        bs58::encode([x; 32]).into_string()
    }

    fn save(dir: &Path, name: &str, doc: &Value) -> Result<Bound> {
        let path = dir.join(format!("{name}.json"));
        let bytes = serde_json::to_vec(doc)?;
        fs::write(&path, &bytes)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        Ok(Bound {
            path,
            sha256: sha(bytes),
        })
    }

    // Compute both pins *after* mutating a capture. An internally inconsistent
    // pair should fail even if every byte matches the reader's manifest.
    fn fixture(dir: &Path, skipped: bool, mutate: impl Fn(&str, &mut Value)) -> Result<Value> {
        let last = NEXT - if skipped { 4 } else { 1 };
        let mut refs = Vec::new();
        let mut successor = Value::Null;
        let mut add = |name: &str, method: &str, params: Value, result: Value| -> Result<()> {
            let id = refs.len() + 1;
            let mut reply = json!({"jsonrpc":"2.0","id":id,"result":result});
            mutate(name, &mut reply);
            let response = save(dir, name, &reply)?;
            let label = format!("{name}-request");
            let mut capture = json!({
                "endpoint": MAINNET, "started_unix_seconds":1, "received_unix_seconds":2,
                "request":{"jsonrpc":"2.0","id":id,"method":method,"params":params},
                "response_sha256":response.sha256
            });
            mutate(&label, &mut capture);
            let request = save(dir, &label, &capture)?;
            if skipped && name == "successor-block" {
                successor = json!({"request":request,"response":response,"slot":NEXT+8});
            }
            refs.extend([response, request]);
            Ok(())
        };
        add(
            "first-block-census",
            "getBlocks",
            json!([FIRST,FIRST+1023,{"commitment":"finalized"}]),
            json!([FIRST + 4, FIRST + 8]),
        )?;
        add(
            "terminal-block-census",
            "getBlocks",
            json!([NEXT-1024,NEXT+1023,{"commitment":"finalized"}]),
            json!([last - 1, last, NEXT + 8]),
        )?;
        for (name, slot, parent, height, key) in [
            ("first-block", FIRST + 4, FIRST - 1, 101, 2),
            ("parent-block", FIRST - 1, FIRST - 2, 100, 1),
            ("terminal-block", last, last - 1, 300, 4),
            ("successor-block", NEXT + 8, last, 301, 5),
        ] {
            add(
                name,
                "getBlock",
                json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
                json!({"blockhash":hash(key),"previousBlockhash":hash(key-1),"blockHeight":height,"parentSlot":parent,"blockTime":1}),
            )?;
        }
        let version = if skipped { 2 } else { 1 };
        Ok(json!({
            "schema":format!("horizon-current-reader-epoch-expectation-v{version}"),
            "epoch":EPOCH,"parent_slot":FIRST-1,"parent_blockhash":hash(1),
            "terminal_slot":last,"terminal_blockhash":hash(4),"successor":successor,
            "independent_evidence":refs
        }))
    }

    #[test]
    fn accepts_finalized_links_across_skips_and_pins_the_evidence() -> Result<()> {
        let dir = tempfile::tempdir()?;
        for skipped in [false, true] {
            let mut e = fixture(dir.path(), skipped, |_, _| {})?;
            let (left, right) = finalized(&e, EPOCH)?;
            let left = left.unwrap();
            let right = right.unwrap();
            assert_eq!(left["slot"], FIRST - 1);
            assert_eq!(left["child_slot"], FIRST + 4);
            assert_eq!(right["slot"], e["terminal_slot"]);
            assert_eq!(right["child_slot"], NEXT + 8);
            assert_eq!(
                left["evidence"]["first-block-census"]["response"],
                e["independent_evidence"][0]["sha256"]
            );
            assert_eq!(
                right["evidence"]["successor-block"]["request"],
                e["independent_evidence"][11]["sha256"]
            );
            if skipped {
                e["successor"]["slot"] = json!(NEXT + 7);
                assert!(finalized(&e, EPOCH).is_err());
            }
        }
        Ok(())
    }

    #[test]
    fn accepts_optional_reward_partition_counts_on_both_epoch_edges() -> Result<()> {
        let dir = tempfile::tempdir()?;
        for skipped in [false, true] {
            let e = fixture(dir.path(), skipped, |name, doc| match name {
                "first-block" => doc["result"]["numRewardPartitions"] = json!(300),
                "successor-block" => doc["result"]["numRewardPartitions"] = json!(299),
                "parent-block" => doc["result"]["numRewardPartitions"] = Value::Null,
                _ => {}
            })?;
            let (left, right) = finalized(&e, EPOCH)?;
            assert_eq!(left.unwrap()["child_hash"], hash(2));
            assert_eq!(right.unwrap()["child_hash"], hash(5));
        }
        Ok(())
    }

    #[test]
    fn reward_partition_metadata_keeps_header_and_link_checks_strict() -> Result<()> {
        let dir = tempfile::tempdir()?;
        for (field, value) in [
            ("numRewardPartitions", json!(-1)),
            ("numRewardPartitions", json!(1.5)),
            ("numRewardPartitions", json!("300")),
            ("rewards", json!([])),
            ("blockHeight", json!(102)),
        ] {
            let e = fixture(dir.path(), false, |name, doc| {
                if name == "first-block" {
                    doc["result"]["numRewardPartitions"] = json!(300);
                    doc["result"][field] = value.clone();
                }
            })?;
            assert!(finalized(&e, EPOCH).is_err(), "{field}={value}");
        }
        Ok(())
    }

    #[test]
    fn terminal_without_a_successor_does_not_establish_a_right_link() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let mut e = fixture(dir.path(), false, |_, _| {})?;
        let refs = e["independent_evidence"].as_array_mut().unwrap();
        refs.truncate(10);
        refs.drain(2..4);
        let (left, right) = finalized(&e, EPOCH)?;
        assert!(left.is_some() && right.is_none());
        e["independent_evidence"] = json!([save(dir.path(), "other", &json!({}))?]);
        assert_eq!(finalized(&e, EPOCH)?, (None, None));
        Ok(())
    }

    #[test]
    fn rejects_changed_captures_and_inconsistent_finalized_observations() -> Result<()> {
        let dir = tempfile::tempdir()?;
        for (name, path, value) in [
            (
                "first-block-request",
                "/endpoint",
                json!("https://api.devnet.solana.com"),
            ),
            (
                "parent-block-request",
                "/request/method",
                json!("getBlocks"),
            ),
            (
                "terminal-block-request",
                "/request/params/0",
                json!(NEXT - 2),
            ),
            (
                "successor-block-request",
                "/request/params/1/commitment",
                json!("confirmed"),
            ),
            (
                "first-block-request",
                "/response_sha256",
                json!("00".repeat(32)),
            ),
            ("parent-block", "/id", json!(500)),
            ("first-block", "/result/blockHeight", json!(102)),
            ("first-block", "/result/parentSlot", json!(FIRST - 2)),
            ("parent-block", "/result/blockhash", json!(hash(9))),
            (
                "successor-block",
                "/result/previousBlockhash",
                json!(hash(8)),
            ),
            ("successor-block", "/result/blockhash", json!("short")),
            ("terminal-block", "/result/parentSlot", json!(NEXT - 1)),
            ("terminal-block", "/result/parentSlot", json!(NEXT - 3)),
            (
                "first-block-census",
                "/result",
                json!([FIRST + 4, FIRST + 4]),
            ),
            (
                "first-block-census",
                "/result",
                json!([FIRST + 4, FIRST + 1024]),
            ),
            ("first-block-census", "/result", json!([FIRST, FIRST + 4])),
            (
                "terminal-block-census",
                "/result",
                json!([NEXT - 2, NEXT + 8]),
            ),
            (
                "terminal-block-census",
                "/result",
                json!([NEXT - 1, NEXT + 7, NEXT + 8]),
            ),
            ("terminal-block-census", "/result", json!([NEXT - 1])),
        ] {
            let e = fixture(dir.path(), false, |role, doc| {
                if role == name {
                    *doc.pointer_mut(path).unwrap() = value.clone();
                }
            })?;
            assert!(finalized(&e, EPOCH).is_err(), "{name}{path}");
        }
        let e = fixture(dir.path(), false, |_, _| {})?;
        for field in ["parent_blockhash", "terminal_blockhash"] {
            let mut changed = e.clone();
            changed[field] = json!(hash(33));
            assert!(finalized(&changed, EPOCH).is_err());
        }
        let mut duplicate = e.clone();
        duplicate["independent_evidence"][1] = e["independent_evidence"][0].clone();
        assert!(finalized(&duplicate, EPOCH).is_err());
        let mut orphan = e.clone();
        orphan["independent_evidence"].as_array_mut().unwrap().pop();
        assert!(finalized(&orphan, EPOCH).is_err());
        fs::write(dir.path().join("first-block.json"), b"{}")?;
        assert!(finalized(&e, EPOCH).is_err());
        Ok(())
    }
}
