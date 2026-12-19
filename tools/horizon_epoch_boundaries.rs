//! Collect independent finalized boundary expectations before archive delivery.
//! Reads public RPC metadata only; never opens an archive or mutates R2.
//! A modern v3 or v4 plan supplies the SHA-256 of the independently approved
//! encoded Agave provenance. RPC cannot establish a runtime identity.
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    time::{Duration, SystemTime, UNIX_EPOCH},
};

const ENDPOINT: &str = "https://api.mainnet-beta.solana.com";
const LINKED_PLAN: &str = "horizon-independent-epoch-boundary-plan-v4";
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    epoch: u64,
    output_directory: PathBuf,
    // Preserve the old schemas, including their rejection of explicit null.
    #[serde(default, deserialize_with = "provenance_pin")]
    provenance_sha256: Option<String>,
}
fn provenance_pin<'de, D: serde::Deserializer<'de>>(
    deserializer: D,
) -> std::result::Result<Option<String>, D::Error> {
    String::deserialize(deserializer).map(Some)
}
impl Plan {
    fn validate(&self) -> Result<()> {
        ensure!(
            match (self.schema.as_str(), self.provenance_sha256.as_deref()) {
                ("horizon-independent-epoch-boundary-plan-v1", None) =>
                    (201..=300).contains(&self.epoch),
                ("horizon-independent-epoch-boundary-plan-v2", None) =>
                    (101..=300).contains(&self.epoch),
                ("horizon-independent-epoch-boundary-plan-v3" | LINKED_PLAN, Some(hash)) =>
                    (1_000..=1_000_000).contains(&self.epoch)
                        && hash.len() == 64
                        && hash
                            .bytes()
                            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                        && hash.bytes().any(|b| b != b'0'),
                _ => false,
            },
            "invalid boundary plan, epoch or expected provenance"
        );
        Ok(())
    }
}
fn digest(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn private_directory(p: &Path) -> Result<()> {
    let m = fs::symlink_metadata(p)?;
    ensure!(
        p.is_absolute()
            && p.canonicalize()? == p
            && m.is_dir()
            && m.uid() == 0
            && m.mode() & 0o7777 == 0o700,
        "invalid private output directory"
    );
    Ok(())
}
fn plan_bytes(p: &Path) -> Result<Vec<u8>> {
    ensure!(
        p.is_absolute() && p.canonicalize()? == p,
        "noncanonical plan"
    );
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(p)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.mode() & 0o7777 == 0o444
            && m.len() <= 65536,
        "invalid plan custody"
    );
    let mut b = Vec::new();
    (&mut f).take(65537).read_to_end(&mut b)?;
    ensure!(
        b.len() <= 65536 && m.len() == b.len() as u64,
        "plan changed/oversize"
    );
    Ok(b)
}
fn save(p: &Path, b: &[u8]) -> Result<()> {
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .custom_flags(libc::O_NOFOLLOW)
        .open(p)?;
    f.write_all(b)?;
    f.sync_all()?;
    File::open(p.parent().context("output parent")?)?.sync_all()?;
    Ok(())
}
fn hash_text(v: &Value, field: &str) -> Result<String> {
    let s = v[field].as_str().context("missing blockhash")?;
    ensure!(
        bs58::decode(s)
            .into_vec()
            .map_err(|e| anyhow::anyhow!("{e}"))?
            .len()
            == 32,
        "invalid blockhash"
    );
    Ok(s.into())
}
fn first_slot(v: &Value, start: u64) -> Result<u64> {
    let rows = v.as_array().context("getBlocks result is not an array")?;
    ensure!(
        !rows.is_empty() && rows.len() <= 1024,
        "missing/bounded first epoch block"
    );
    let mut previous = None;
    for row in rows {
        let n = row.as_u64().context("noninteger slot")?;
        ensure!(
            (start..=start + 1023).contains(&n) && previous.is_none_or(|p| n > p),
            "invalid first-block census"
        );
        previous = Some(n);
    }
    rows[0].as_u64().context("first slot")
}
// Mirror generation-supervisor's landing_links.rs on the original bytes.
// Deserializing through Value first would discard duplicate fields.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reply<T> {
    jsonrpc: String,
    id: u64,
    result: T,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Header {
    block_height: u64,
    #[serde(rename = "blockTime")]
    _time: Option<i64>,
    #[serde(rename = "numRewardPartitions")]
    _reward_partitions: Option<u64>,
    parent_slot: u64,
    previous_blockhash: String,
    blockhash: String,
}

impl Header {
    fn check(&self, slot: u64) -> Result<()> {
        ensure!(
            self.parent_slot < slot && self.block_height <= slot,
            "invalid finalized header order at {slot}"
        );
        for hash in [&self.blockhash, &self.previous_blockhash] {
            ensure!(
                hash.len() <= 44 && bs58::decode(hash).into_vec().is_ok_and(|b| b.len() == 32),
                "invalid finalized blockhash at {slot}"
            );
        }
        Ok(())
    }

    fn check_child(&self, slot: u64, child: &Self) -> Result<()> {
        ensure!(
            child.parent_slot == slot
                && child.previous_blockhash == self.blockhash
                && self.block_height.checked_add(1) == Some(child.block_height),
            "discontinuous finalized link from slot {slot}"
        );
        Ok(())
    }
}

fn linked_reply<T: serde::de::DeserializeOwned>(bytes: &[u8], id: u64) -> Result<T> {
    let reply: Reply<T> = serde_json::from_slice(bytes)?;
    ensure!(
        reply.jsonrpc == "2.0" && reply.id == id,
        "foreign finalized RPC response"
    );
    Ok(reply.result)
}

fn check_census(slots: &[u64], start: u64, end: u64) -> Result<()> {
    ensure!(
        !slots.is_empty()
            && slots.iter().all(|s| (start..=end).contains(s))
            && slots.windows(2).all(|w| w[0] < w[1]),
        "invalid finalized block census"
    );
    Ok(())
}

fn terminal_slots(slots: &[u64], next: u64) -> Result<(u64, u64, Option<u64>)> {
    check_census(slots, next - 1024, next + 1023)?;
    let cut = slots.partition_point(|s| *s < next);
    ensure!(
        cut > 0 && cut < slots.len(),
        "missing terminal or successor in finalized census"
    );
    let previous = cut.checked_sub(2).map(|i| slots[i]);
    Ok((slots[cut - 1], slots[cut], previous))
}

fn successor_binding(root: &Path, evidence: &[Value], slot: u64) -> Result<Value> {
    let bound = |name: &str| -> Result<&Value> {
        let path = root.join(name);
        evidence
            .iter()
            .find(|r| r["path"].as_str().map(Path::new) == Some(path.as_path()))
            .context("missing successor RPC binding")
    };
    Ok(
        json!({"slot":slot,"response":bound("successor-block.json")?,"request":bound("successor-block-request.json")?}),
    )
}
fn expectation(
    plan: &Plan,
    first: u64,
    a: &Value,
    parent: &Value,
    z: &Value,
    skipped_tail: Option<(u64, Value)>,
    evidence: Value,
) -> Result<Value> {
    plan.validate()?;
    let epoch = plan.epoch;
    let start = epoch.checked_mul(432000).context("epoch overflow")?;
    let end = start.checked_add(431999).context("terminal overflow")?;
    let terminal = match &skipped_tail {
        Some((slot, successor)) => {
            ensure!(
                (first..end).contains(slot) && successor["slot"].as_u64().is_some_and(|s| s > end),
                "invalid skipped tail interval"
            );
            *slot
        }
        None => end,
    };
    let parent_slot = a["parentSlot"].as_u64().context("first parent slot")?;
    ensure!(
        (start..=start + 1023).contains(&first) && parent_slot < start,
        "first block skips outside epoch boundary"
    );
    let parent_hash = hash_text(parent, "blockhash")?;
    ensure!(
        parent_hash == hash_text(a, "previousBlockhash")?,
        "independent first/parent blockhash disagreement"
    );
    hash_text(a, "blockhash")?;
    let terminal_parent = z["parentSlot"].as_u64().context("terminal parent slot")?;
    ensure!(
        terminal_parent >= first && terminal_parent < terminal,
        "terminal parent outside epoch"
    );
    hash_text(z, "previousBlockhash")?;
    let terminal_hash = hash_text(z, "blockhash")?;
    document(
        plan,
        parent_slot,
        &parent_hash,
        terminal,
        &terminal_hash,
        skipped_tail.map(|(_, link)| link),
        evidence,
    )
}

fn document(
    plan: &Plan,
    parent_slot: u64,
    parent_hash: &str,
    terminal: u64,
    terminal_hash: &str,
    successor: Option<Value>,
    evidence: Value,
) -> Result<Value> {
    let epoch = plan.epoch;
    let mut value = json!({"schema":"horizon-current-reader-epoch-expectation-v1","epoch":epoch,"parent_slot":parent_slot,"parent_blockhash":parent_hash,"terminal_slot":terminal,"terminal_blockhash":terminal_hash,"provenance_sha256":plan.provenance_sha256,"independent_evidence":evidence});
    if let Some(successor) = successor {
        ensure!(
            plan.schema != "horizon-independent-epoch-boundary-plan-v1",
            "v1 plan cannot represent a skipped tail"
        );
        value["schema"] = json!("horizon-current-reader-epoch-expectation-v2");
        value["successor"] = successor;
    }
    Ok(value)
}
struct Rpc {
    client: reqwest::Client,
    root: PathBuf,
    next_id: u64,
    evidence: Vec<Value>,
}
impl Rpc {
    async fn capture(
        &mut self,
        label: &str,
        method: &str,
        params: Value,
    ) -> Result<(Vec<u8>, u64, u64)> {
        self.next_id += 1;
        let request = json!({"jsonrpc":"2.0","id":self.next_id,"method":method,"params":params});
        let started = now()?;
        let mut response = self
            .client
            .post(ENDPOINT)
            .json(&request)
            .send()
            .await?
            .error_for_status()?;
        let mut body = Vec::new();
        while let Some(chunk) = response.chunk().await? {
            ensure!(
                body.len() + chunk.len() <= 1 << 20,
                "RPC response exceeds bound"
            );
            body.extend_from_slice(&chunk);
        }
        let received = now()?;
        let path = self.root.join(format!("{label}.json"));
        save(&path, &body)?;
        self.evidence
            .push(json!({"path":path,"sha256":digest(&body)}));
        let request_path = self.root.join(format!("{label}-request.json"));
        let request_bytes = serde_json::to_vec_pretty(
            &json!({"endpoint":ENDPOINT,"request":request,"started_unix_seconds":started,"received_unix_seconds":received,"response_sha256":digest(&body)}),
        )?;
        save(&request_path, &request_bytes)?;
        self.evidence
            .push(json!({"path":request_path,"sha256":digest(&request_bytes)}));
        Ok((body, started, received))
    }
    async fn call(&mut self, label: &str, method: &str, params: Value) -> Result<Value> {
        let (body, _, received) = self.capture(label, method, params).await?;
        let v: Value = serde_json::from_slice(&body)?;
        ensure!(
            v["jsonrpc"] == "2.0"
                && v["id"] == self.next_id
                && v.get("error").is_none()
                && !v["result"].is_null(),
            "RPC returned missing/error/foreign result: {label}"
        );
        eprintln!("finalized boundary source: {label} complete at {received}");
        Ok(v["result"].clone())
    }
    async fn block(&mut self, label: &str, slot: u64) -> Result<Value> {
        self.call(label, "getBlock", block_params(slot)).await
    }
}
fn block_params(slot: u64) -> Value {
    json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
}

trait LinkedRpc {
    async fn query<T: serde::de::DeserializeOwned>(
        &mut self,
        label: &str,
        method: &str,
        params: Value,
    ) -> Result<T>;
    fn evidence(&self) -> &[Value];

    async fn header(&mut self, label: &str, slot: u64) -> Result<Header> {
        let header: Header = self.query(label, "getBlock", block_params(slot)).await?;
        header.check(slot)?;
        Ok(header)
    }
}

impl LinkedRpc for Rpc {
    async fn query<T: serde::de::DeserializeOwned>(
        &mut self,
        label: &str,
        method: &str,
        params: Value,
    ) -> Result<T> {
        let (body, started, received) = self.capture(label, method, params).await?;
        ensure!(started > 0 && received >= started, "invalid RPC times");
        let result = linked_reply(&body, self.next_id)
            .with_context(|| format!("invalid finalized {label}"))?;
        eprintln!("finalized boundary source: {label} complete at {received}");
        Ok(result)
    }
    fn evidence(&self) -> &[Value] {
        &self.evidence
    }
}

async fn linked_expectation(p: &Plan, rpc: &mut impl LinkedRpc) -> Result<Value> {
    p.validate()?;
    ensure!(p.schema == LINKED_PLAN, "expected a linked boundary plan");
    let start = p.epoch * 432000;
    let next = start + 432000;
    let slots: Vec<u64> = rpc
        .query(
            "first-block-census",
            "getBlocks",
            json!([start,start+1023,{"commitment":"finalized"}]),
        )
        .await?;
    check_census(&slots, start, start + 1023)?;
    let first_slot = slots[0];
    let first = rpc.header("first-block", first_slot).await?;
    ensure!(first.parent_slot < start, "first parent inside epoch");
    let parent = rpc.header("parent-block", first.parent_slot).await?;
    parent.check_child(first.parent_slot, &first)?;

    // Choose adjacent produced slots around the boundary, even when the
    // final slot itself was produced. No failed exact-slot lookup is needed.
    let slots: Vec<u64> = rpc
        .query(
            "terminal-block-census",
            "getBlocks",
            json!([next-1024,next+1023,{"commitment":"finalized"}]),
        )
        .await?;
    let (last, child, previous) = terminal_slots(&slots, next)?;
    let terminal = rpc.header("terminal-block", last).await?;
    ensure!(
        terminal.parent_slot >= first_slot
            && previous.map_or(terminal.parent_slot < next - 1024, |s| terminal.parent_slot
                == s),
        "terminal parent disagrees with census"
    );
    let successor = rpc.header("successor-block", child).await?;
    terminal.check_child(last, &successor)?;
    let evidence = rpc.evidence();
    let link = (last < next - 1)
        .then(|| successor_binding(&p.output_directory, evidence, child))
        .transpose()?;
    document(
        p,
        first.parent_slot,
        &parent.blockhash,
        last,
        &terminal.blockhash,
        link,
        json!(evidence),
    )
}

async fn run(args: Vec<String>) -> Result<()> {
    ensure!(
        args.len() == 5 && args[1] == "--plan-sha256" && args[3] == "--self-sha256",
        "usage: horizon-epoch-boundaries PLAN --plan-sha256 HEX --self-sha256 HEX"
    );
    ensure!(unsafe { libc::geteuid() } == 0, "root required");
    ensure!(
        digest(&fs::read("/proc/self/exe")?) == args[4],
        "running image differs"
    );
    let raw = plan_bytes(Path::new(&args[0]))?;
    ensure!(digest(&raw) == args[2], "plan digest differs");
    let p: Plan = serde_json::from_slice(&raw)?;
    p.validate()?;
    private_directory(&p.output_directory)?;
    ensure!(
        fs::read_dir(&p.output_directory)?.next().is_none(),
        "use a fresh evidence directory; preserve earlier attempts"
    );
    save(
        &p.output_directory.join("intent.json"),
        &serde_json::to_vec_pretty(
            &json!({"schema":"horizon-independent-epoch-boundary-intent-v1","plan":args[0],"plan_sha256":args[2],"tool_sha256":args[4],"epoch":p.epoch,"started_unix_seconds":now()?,"remote_mutations":false,"publication_authorized":false}),
        )?,
    )?;
    let mut rpc = Rpc {
        client: reqwest::Client::builder()
            .timeout(Duration::from_secs(30))
            .redirect(reqwest::redirect::Policy::none())
            .build()?,
        root: p.output_directory.clone(),
        next_id: p.epoch * 100,
        evidence: Vec::new(),
    };
    let v = if p.schema == LINKED_PLAN {
        linked_expectation(&p, &mut rpc).await?
    } else {
        legacy_expectation(&p, &mut rpc).await?
    };
    private_directory(&p.output_directory)?;
    ensure!(plan_bytes(Path::new(&args[0]))? == raw, "plan changed");
    let bytes = serde_json::to_vec_pretty(&v)?;
    let path = p.output_directory.join(format!("epoch-{}.json", p.epoch));
    save(&path, &bytes)?;
    println!(
        "{}",
        json!({"expectation":path,"sha256":digest(&bytes),"completed_unix_seconds":now()?,"archive_verified":false,"publication_authorized":false,"remote_mutations":false})
    );
    Ok(())
}
async fn legacy_expectation(p: &Plan, rpc: &mut Rpc) -> Result<Value> {
    let start = p.epoch * 432000;
    let slots = rpc
        .call(
            "first-block-census",
            "getBlocks",
            json!([start,start+1023,{"commitment":"finalized"}]),
        )
        .await?;
    let first = first_slot(&slots, start)?;
    let a = rpc.block("first-block", first).await?;
    let parent_slot = a["parentSlot"].as_u64().context("first parent slot")?;
    ensure!(
        parent_slot < start,
        "first block does not establish epoch parent"
    );
    let parent = rpc.block("parent-block", parent_slot).await?;
    let (terminal, skipped_tail) = match rpc.block("terminal-block", start + 431999).await {
        Ok(v) => (v, None),
        Err(original) => {
            // A failed exact-terminal lookup is not proof of a skipped tail.
            // Collect the ordered tail and successor, but do not emit a v1
            // expectation: that consumer cannot yet validate a skipped tail.
            let tail = rpc
                .call(
                    "tail-block-census",
                    "getBlocks",
                    json!([start+430976,start+431999,{"commitment":"finalized"}]),
                )
                .await?;
            first_slot(&tail, start + 430976)?;
            let last = tail.as_array().unwrap().last().unwrap().as_u64().unwrap();
            ensure!(
                last < start + 431999,
                "terminal exists in census; investigate RPC inconsistency"
            );
            let next = rpc
                .call(
                    "successor-block-census",
                    "getBlocks",
                    json!([start+432000,start+433023,{"commitment":"finalized"}]),
                )
                .await?;
            let next_slot = first_slot(&next, start + 432000)?;
            let last_block = rpc.block("last-produced-block", last).await?;
            let successor = rpc.block("successor-block", next_slot).await?;
            validate_tail_link(start + 431999, last, &last_block, next_slot, &successor)?;
            save(
                &p.output_directory.join("skipped-tail-evidence.json"),
                &serde_json::to_vec_pretty(
                    &json!({"schema":"horizon-independent-skipped-tail-evidence-v1","epoch":p.epoch,"epoch_end_slot":start+431999,"last_produced_slot":last,"last_produced_blockhash":hash_text(&last_block,"blockhash")?,"successor_slot":next_slot,"successor_parent_slot":successor["parentSlot"],"successor_previous_blockhash":hash_text(&successor,"previousBlockhash")?,"independent_evidence":rpc.evidence,"completed_unix_seconds":now()?,"current_reader_skipped_tail_support_required":true,"archive_verified":false,"publication_authorized":false}),
                )?,
            )?;
            if p.schema == "horizon-independent-epoch-boundary-plan-v1" {
                return Err(original.context("independent successor proves skipped tail; current reader v1 expectation cannot represent it"));
            }
            let link = successor_binding(&p.output_directory, &rpc.evidence, next_slot)?;
            (last_block, Some((last, link)))
        }
    };
    expectation(
        p,
        first,
        &a,
        &parent,
        &terminal,
        skipped_tail,
        json!(rpc.evidence),
    )
}
fn validate_tail_link(
    end: u64,
    last: u64,
    block: &Value,
    next: u64,
    successor: &Value,
) -> Result<()> {
    ensure!(
        last < end && next > end && successor["parentSlot"].as_u64() == Some(last),
        "successor does not directly bridge skipped tail"
    );
    ensure!(
        hash_text(block, "blockhash")? == hash_text(successor, "previousBlockhash")?,
        "successor hash does not bridge skipped tail"
    );
    hash_text(successor, "blockhash")?;
    Ok(())
}
fn main() {
    let result = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .unwrap()
        .block_on(run(std::env::args().skip(1).collect()));
    if let Err(e) = result {
        eprintln!("boundary collection rejected: {e:#}");
        std::process::exit(1)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn plan(version: u8, epoch: u64) -> Plan {
        Plan {
            schema: format!("horizon-independent-epoch-boundary-plan-v{version}"),
            epoch,
            output_directory: "/unused".into(),
            provenance_sha256: matches!(version, 3 | 4).then(|| "ab".repeat(32)),
        }
    }

    #[test]
    fn modern_plan_requires_its_own_range_and_independent_digest() {
        for (version, first, last) in [
            (1, 201, 300),
            (2, 101, 300),
            (3, 1000, 1_000_000),
            (4, 1000, 1_000_000),
        ] {
            assert!(plan(version, first - 1).validate().is_err());
            assert!(plan(version, first).validate().is_ok());
            assert!(plan(version, last).validate().is_ok());
            assert!(plan(version, last + 1).validate().is_err());
            let mut p = plan(version, first);
            p.provenance_sha256 = if version >= 3 {
                None
            } else {
                Some("a".repeat(64))
            };
            assert!(p.validate().is_err());
        }
        let mut v = json!({"schema":"horizon-independent-epoch-boundary-plan-v3","epoch":1001,
            "output_directory":"/unused","provenance_sha256":"ab".repeat(32)});
        serde_json::from_value::<Plan>(v.clone())
            .unwrap()
            .validate()
            .unwrap();
        for bad in [
            json!("0".repeat(64)),
            json!("ab".repeat(31)),
            json!("A".repeat(64)),
            json!("z".repeat(64)),
        ] {
            v["provenance_sha256"] = bad;
            assert!(
                serde_json::from_value::<Plan>(v.clone())
                    .unwrap()
                    .validate()
                    .is_err()
            );
        }
        v["provenance_sha256"] = Value::Null;
        assert!(serde_json::from_value::<Plan>(v).is_err());
    }

    const START: u64 = 1000 * 432000;
    const NEXT: u64 = START + 432000;

    fn hash(n: u8) -> String {
        bs58::encode([n; 32]).into_string()
    }

    // Exercise the collector's real request sequence and parser without a
    // network client, archive, writable evidence directory or root privileges.
    struct Fixture {
        last: u64,
        change: Option<(&'static str, &'static str, Value)>,
        evidence: Vec<Value>,
    }

    impl LinkedRpc for Fixture {
        async fn query<T: serde::de::DeserializeOwned>(
            &mut self,
            label: &str,
            method: &str,
            params: Value,
        ) -> Result<T> {
            let id = self.evidence.len() / 2 + 1;
            let block = |slot: u64, parent: u64, height: u64, key: u8| {
                assert_eq!(method, "getBlock");
                assert_eq!(
                    params,
                    json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}])
                );
                json!({"parentSlot":parent,"blockHeight":height,"blockhash":hash(key),"previousBlockhash":hash(key-1)})
            };
            let mut result = match (id, label) {
                (1, "first-block-census") => {
                    assert_eq!(method, "getBlocks");
                    assert_eq!(params, json!([START,START+1023,{"commitment":"finalized"}]));
                    json!([START + 3, START + 5])
                }
                (2, "first-block") => block(START + 3, START - 2, 101, 2),
                (3, "parent-block") => block(START - 2, START - 4, 100, 1),
                (4, "terminal-block-census") => {
                    assert_eq!(method, "getBlocks");
                    assert_eq!(
                        params,
                        json!([NEXT-1024,NEXT+1023,{"commitment":"finalized"}])
                    );
                    json!([NEXT - 12, NEXT - 9, self.last, NEXT + 7, NEXT + 8])
                }
                (5, "terminal-block") => block(self.last, NEXT - 9, 300, 4),
                (6, "successor-block") => block(NEXT + 7, self.last, 301, 5),
                _ => panic!("unexpected call {id} {label}"),
            };
            if id == 2 || id == 6 {
                result["numRewardPartitions"] = json!(300);
                result["blockTime"] = Value::Null;
            }
            let mut reply = json!({"jsonrpc":"2.0","id":id,"result":result});
            if let Some((name, pointer, value)) = &self.change
                && label == *name
            {
                *reply.pointer_mut(pointer).unwrap() = value.clone();
            }
            let bytes = serde_json::to_vec(&reply)?;
            self.evidence
                .push(json!({"path":format!("/unused/{label}.json"),"sha256":digest(&bytes)}));
            self.evidence.push(json!({"path":format!("/unused/{label}-request.json"),"sha256":digest(&serde_json::to_vec(&params)?)}));
            linked_reply(&bytes, id as u64)
        }
        fn evidence(&self) -> &[Value] {
            &self.evidence
        }
    }

    fn collect(last: u64, change: Option<(&'static str, &'static str, Value)>) -> Result<Value> {
        let mut fixture = Fixture {
            last,
            change,
            evidence: Vec::new(),
        };
        tokio::runtime::Builder::new_current_thread()
            .build()?
            .block_on(linked_expectation(&plan(4, 1000), &mut fixture))
    }

    #[test]
    fn linked_plan_pins_both_edges_even_when_the_final_slot_is_produced() -> Result<()> {
        for last in [NEXT - 1, NEXT - 5] {
            let doc = collect(last, None)?;
            assert_eq!(doc["parent_slot"], START - 2);
            assert_eq!(doc["parent_blockhash"], hash(1));
            assert_eq!(doc["terminal_slot"], last);
            assert_eq!(doc["terminal_blockhash"], hash(4));
            assert_eq!(doc["provenance_sha256"], "ab".repeat(32));
            let pins = doc["independent_evidence"].as_array().unwrap();
            assert_eq!(pins.len(), 12);
            assert_eq!(pins[10]["path"], "/unused/successor-block.json");
            assert_eq!(pins[11]["path"], "/unused/successor-block-request.json");
            if last == NEXT - 1 {
                assert_eq!(doc["schema"], "horizon-current-reader-epoch-expectation-v1");
                assert!(doc.get("successor").is_none());
            } else {
                assert_eq!(doc["schema"], "horizon-current-reader-epoch-expectation-v2");
                assert_eq!(
                    doc["successor"],
                    json!({"slot":NEXT+7,"response":pins[10],"request":pins[11]})
                );
            }
        }
        Ok(())
    }

    #[test]
    fn linked_plan_rejects_broken_or_malformed_observations() {
        for (label, pointer, value) in [
            ("first-block-census", "/result", json!([START + 1024])),
            ("first-block", "/result/parentSlot", json!(START)),
            ("first-block", "/result/previousBlockhash", json!(hash(8))),
            ("first-block", "/result/numRewardPartitions", json!("300")),
            ("parent-block", "/result/parentSlot", json!(START - 2)),
            ("parent-block", "/result/blockHeight", json!(101)),
            ("parent-block", "/result/previousBlockhash", json!("short")),
            ("terminal-block-census", "/id", json!(100)),
            ("terminal-block-census", "/result", json!([NEXT - 1])),
            ("terminal-block-census", "/result", json!([NEXT + 1])),
            ("terminal-block", "/result/parentSlot", json!(NEXT - 12)),
            ("terminal-block", "/result/blockHeight", json!(NEXT + 1)),
            ("successor-block", "/result/blockhash", json!("short")),
            (
                "successor-block",
                "/result/previousBlockhash",
                json!(hash(1)),
            ),
            ("successor-block", "/result/parentSlot", json!(NEXT - 2)),
            ("successor-block", "/result/blockHeight", json!(302)),
            ("successor-block", "/result", Value::Null),
        ] {
            for last in [NEXT - 1, NEXT - 5] {
                assert!(
                    collect(last, Some((label, pointer, value.clone()))).is_err(),
                    "{label}{pointer}"
                );
            }
        }
        assert!(
            linked_reply::<Vec<u64>>(br#"{"jsonrpc":"2.0","id":1,"id":1,"result":[1]}"#, 1)
                .is_err()
        );
        assert!(
            linked_reply::<Vec<u64>>(br#"{"jsonrpc":"2.0","id":1,"result":[1],"error":null}"#, 1)
                .is_err()
        );
    }

    #[test]
    fn terminal_census_requires_adjacent_produced_slots_on_opposite_sides() {
        assert_eq!(
            terminal_slots(&[NEXT - 1024, NEXT + 1023], NEXT).unwrap(),
            (NEXT - 1024, NEXT + 1023, None)
        );
        assert_eq!(
            terminal_slots(&[NEXT - 5, NEXT - 1, NEXT, NEXT + 2], NEXT).unwrap(),
            (NEXT - 1, NEXT, Some(NEXT - 5))
        );
        for bad in [
            vec![],
            vec![NEXT - 1025, NEXT],
            vec![NEXT - 1, NEXT + 1024],
            vec![NEXT - 1, NEXT - 1, NEXT],
            vec![NEXT, NEXT - 1],
            vec![NEXT - 2, NEXT - 1],
            vec![NEXT, NEXT + 1],
        ] {
            assert!(terminal_slots(&bad, NEXT).is_err());
        }
    }

    #[test]
    fn modern_expectations_bind_provenance_for_exact_or_skipped_terminal() {
        let p = plan(3, 1000);
        let start = p.epoch * 432000;
        let h = bs58::encode([1u8; 32]).into_string();
        let first = json!({"parentSlot":start-1,"previousBlockhash":h,"blockhash":h});
        let parent = json!({"blockhash":h});
        let terminal = json!({"parentSlot":start+431990,"previousBlockhash":h,"blockhash":h});
        for tail in [None, Some((start + 431998, json!({"slot":start+432000})))] {
            let expected = if tail.is_some() {
                "horizon-current-reader-epoch-expectation-v2"
            } else {
                "horizon-current-reader-epoch-expectation-v1"
            };
            let doc = expectation(&p, start, &first, &parent, &terminal, tail, json!([])).unwrap();
            assert_eq!(doc["schema"], expected);
            assert_eq!(doc["provenance_sha256"], "ab".repeat(32));
            assert_eq!(doc["epoch"], 1000);
        }
    }
    #[test]
    fn skipped_tail_requires_exact_successor_parent_and_hash() {
        let h = bs58::encode([1u8; 32]).into_string();
        let other = bs58::encode([2u8; 32]).into_string();
        let b = json!({"blockhash":h});
        let s = json!({"parentSlot":98,"previousBlockhash":h,"blockhash":other});
        validate_tail_link(99, 98, &b, 101, &s).unwrap();
        assert!(validate_tail_link(99, 98, &b, 99, &s).is_err());
        let mut wrong = s.clone();
        wrong["parentSlot"] = json!(97);
        assert!(validate_tail_link(99, 98, &b, 101, &wrong).is_err());
        wrong = s;
        wrong["previousBlockhash"] = json!(other);
        assert!(validate_tail_link(99, 98, &b, 101, &wrong).is_err());
    }
    #[test]
    fn ordered_first_block_census() {
        assert_eq!(first_slot(&json!([1001, 1004]), 1000).unwrap(), 1001);
        for bad in [
            json!([]),
            json!([999]),
            json!([1001, 1001]),
            json!([1002, 1001]),
            json!([2024]),
            json!(["1000"]),
        ] {
            assert!(first_slot(&bad, 1000).is_err());
        }
    }
    #[test]
    fn independent_parent_and_terminal_must_agree() {
        let p = plan(2, 247);
        let start = 247 * 432000;
        let hash = bs58::encode([1u8; 32]).into_string();
        let other = bs58::encode([2u8; 32]).into_string();
        let a = json!({"parentSlot":start-1,"previousBlockhash":hash,"blockhash":other});
        let parent = json!({"blockhash":hash});
        let z = json!({"parentSlot":start+431998,"previousBlockhash":other,"blockhash":hash});
        let exact = expectation(&p, start, &a, &parent, &z, None, json!([])).unwrap();
        assert!(exact["provenance_sha256"].is_null());
        assert!(
            expectation(
                &p,
                start,
                &a,
                &json!({"blockhash":other}),
                &z,
                None,
                json!([])
            )
            .is_err()
        );
        let link = json!({"slot": start + 432002, "request":{"path":"r"}, "response":{"path":"b"}});
        let skipped = json!({"parentSlot":start+431990,"previousBlockhash":other,"blockhash":hash});
        let value = expectation(
            &p,
            start,
            &a,
            &parent,
            &skipped,
            Some((start + 431995, link.clone())),
            json!([]),
        )
        .unwrap();
        assert_eq!(
            value["schema"],
            "horizon-current-reader-epoch-expectation-v2"
        );
        assert_eq!(value["terminal_slot"], start + 431995);
        assert_eq!(value["successor"], link);
        assert!(
            expectation(
                &p,
                start,
                &a,
                &parent,
                &skipped,
                Some((start + 432000, link)),
                json!([])
            )
            .is_err()
        );
        let mut bad = a.clone();
        bad["parentSlot"] = json!(start);
        assert!(expectation(&p, start, &bad, &parent, &z, None, json!([])).is_err());
        let mut bad = z.clone();
        bad["parentSlot"] = json!(start + 431999);
        assert!(expectation(&p, start, &a, &parent, &bad, None, json!([])).is_err());
        let mut bad = z.clone();
        bad["blockhash"] = json!("invalid");
        assert!(expectation(&p, start, &a, &parent, &bad, None, json!([])).is_err());
    }
}
