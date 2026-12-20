//! Optional opening-block corroboration for an already checked vote mismatch.
//! The old position receipt stays immutable, so an existing lane can gain
//! evidence without redoing the diagnostic or refetching the transaction.
mod aggregate;

use super::*;
use aggregate::Aggregate;
use sha2::{Digest, Sha256};
use std::io::{self, BufReader};

const KIND: &str = "diagnostic_opening_rewards";
// Historical epoch openings can have hundreds of thousands of rewards.
// Stream directly into checked totals instead of materializing the RPC tree.
const MAX_BYTES: u64 = 128 * 1024 * 1024;

pub(super) fn key(site: &Site) -> String {
    format!("{KIND}:{}", site.operation)
}

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Query {
    position_sha256: String,
    slot: u64,
    parent_slot: u64,
    last_blockhash: String,
}

impl Query {
    // position is always the projection of the digest-checked receipt.
    // The predecessor proof binds the complete matched worker observation.
    pub(super) fn new(view: &V, position: &V) -> Option<Self> {
        let prior = position.get("predecessor_vote")?;
        let link = position.get("worker_link")?;
        let b = &view["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"];
        let t = &b["transition"];
        if t["parent_epoch"].as_u64()? >= t["epoch"].as_u64()?
            || !t["rewards"].is_object()
            || position["parent_slot"] != b["slot"]
            || prior["slot"] != b["parent_slot"]
            || link["previous_blockhash_hex"] != b["last_blockhash"]
        {
            return None;
        }
        Some(Self {
            position_sha256: position["receipt_sha256"].as_str()?.into(),
            slot: b["slot"].as_u64()?,
            parent_slot: b["parent_slot"].as_u64()?,
            last_blockhash: b["last_blockhash"].as_str()?.into(),
        })
    }

    pub(super) fn fetch(self) -> Option<Check> {
        let response = client(45)?
            .post(RPC)
            .json(&json!({"jsonrpc":"2.0","id":self.slot,"method":"getBlock",
                "params":[self.slot,{"commitment":"finalized","transactionDetails":"none",
                "rewards":true,"maxSupportedTransactionVersion":0}]}))
            .send()
            .ok()?;
        if response.status() != reqwest::StatusCode::OK
            || response.content_length().is_some_and(|len| len > MAX_BYTES)
        {
            return None;
        }
        self.parse(response, MAX_BYTES)
    }

    fn parse(self, input: impl Read, limit: u64) -> Option<Check> {
        let mut feed = Feed {
            inner: input.take(limit + 1),
            hash: Sha256::new(),
        };
        let Object(response) =
            serde_json::from_reader::<_, Object<Reply>>(BufReader::new(&mut feed)).ok()?;
        let Object(block) = response.result;
        let mut hash = [0; 32];
        if feed.inner.limit() == 0
            || response.jsonrpc != "2.0"
            || response.id != self.slot
            || block.parent_slot != self.parent_slot
            || block.num_reward_partitions.is_some()
            || block.blockhash.len() > 44
            || bs58::decode(block.blockhash).onto(&mut hash[..]).ok()? != 32
            || hex::encode(hash) != self.last_blockhash
        {
            return None;
        }
        Some(Check {
            query: self,
            response_sha256: hex::encode(feed.hash.finalize()),
            totals: block.rewards.totals,
            records_sha256: Some(block.rewards.records_sha256),
        })
    }
}

struct Feed<R> {
    inner: R,
    hash: Sha256,
}

impl<R: Read> Read for Feed<R> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        let n = self.inner.read(buf)?;
        self.hash.update(&buf[..n]);
        Ok(n)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reply {
    jsonrpc: String,
    id: u64,
    result: Object<Block>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Block {
    blockhash: String,
    parent_slot: u64,
    num_reward_partitions: Option<u64>,
    #[serde(deserialize_with = "aggregate::read_rows")]
    rewards: aggregate::Scanned,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Check {
    query: Query,
    response_sha256: String,
    totals: Aggregate,
    // Historical totals-only receipts keep their original encoding.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    records_sha256: Option<String>,
}

impl Check {
    pub(super) fn commit(&self, c: &Connection, site: &Site, current: &V) -> Result<()> {
        let key = key(site);
        if has_pin(c, &key)? {
            return Ok(());
        }
        // Reopen the original evidence when the task finishes. A stale or
        // replaced worker match, position or ticket invalidates this result.
        let mut view = current.clone();
        if let Some(obj) = view.as_object_mut() {
            obj.remove("finalized_position");
        }
        attach(c, &mut view)?;
        if Query::new(&view, &view["finalized_position"]).as_ref() == Some(&self.query) {
            let digest = crate::state::evidence(c, site.epoch, KIND, self)?;
            put(c, &key, &digest)?;
        }
        Ok(())
    }
}

fn valid_digest(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}

pub(super) fn summary(c: &Connection, site: &Site, v: &V, position: &V) -> Result<Option<V>> {
    let Some(query) = Query::new(v, position) else {
        return Ok(None);
    };
    if let Some((digest, check)) = pinned::<Check>(c, site.epoch, KIND, &key(site))?
        && check.query == query
        && check.response_sha256.len() == 64
        && check.response_sha256.bytes().all(|b| b.is_ascii_hexdigit())
    {
        let boundary = &v["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"];
        let totals = serde_json::to_value(check.totals)?;
        let mut summary = json!({"slot":query.slot,"parent_slot":query.parent_slot,
            "response_sha256":check.response_sha256,"receipt_sha256":digest,
            "totals":totals,"matches_local_totals":totals==boundary["transition"]["rewards"]});
        if let Some(records) = check.records_sha256
            && valid_digest(&records)
            && let Some(local) = boundary["freeze"]["reward_records_sha256"].as_str()
            && valid_digest(local)
        {
            summary["records_sha256"] = json!(records);
            summary["matches_local_records"] = json!(records == local);
        }
        return Ok(Some(summary));
    }
    Ok(None)
}

#[cfg(test)]
mod tests {
    use super::super::boundary::tests::{sample, sample_at, signed, signed_at};
    use super::*;

    fn reply() -> V {
        json!({"jsonrpc":"2.0","id":41,"result":{
        "blockhash":bs58::encode([9;32]).into_string(),"parentSlot":40,"rewards":[
            {"pubkey":bs58::encode([3;32]).into_string(),"rewardType":"Staking","lamports":10,"postBalance":20},
            {"pubkey":bs58::encode([4;32]).into_string(),"rewardType":"Voting","lamports":7,"postBalance":9},
        ]}})
    }

    const RECORDS: &str = "49865ae1b2654ac26b9c01318a39bb668016b81e82f30536232f54ae6531d8c5";

    #[test]
    fn canonical_records_distinguish_equal_totals_without_storing_accounts() {
        let scan = |rpc: V| -> Check {
            Query {
                position_sha256: sha("first"),
                slot: 41,
                parent_slot: 40,
                last_blockhash: hex::encode([9; 32]),
            }
            .parse(rpc.to_string().as_bytes(), MAX_BYTES)
            .unwrap()
        };
        let reference = scan(reply());
        assert_eq!(reference.records_sha256.as_deref(), Some(RECORDS));
        let mut reordered = reply();
        let rows = reordered["result"]["rewards"].as_array_mut().unwrap();
        rows.reverse();
        rows.push(json!({"pubkey":bs58::encode([4;32]).into_string(),"rewardType":"Rent","lamports":-1,"postBalance":2}));
        let same = scan(reordered);
        assert_ne!(reference.response_sha256, same.response_sha256);
        assert_eq!(reference.records_sha256, same.records_sha256);
        for (key, value) in [
            ("postBalance", json!(21)),
            ("pubkey", json!(bs58::encode([7; 32]).into_string())),
        ] {
            let mut rpc = reply();
            rpc["result"]["rewards"][0][key] = value;
            let changed = scan(rpc);
            assert_eq!(changed.totals, reference.totals);
            assert_ne!(changed.records_sha256, reference.records_sha256);
        }
        let mut prior = serde_json::to_value(reference).unwrap();
        prior.as_object_mut().unwrap().remove("records_sha256");
        let old: Check = serde_json::from_value(prior.clone()).unwrap();
        assert!(old.records_sha256.is_none());
        assert_eq!(serde_json::to_value(old).unwrap(), prior);
    }

    #[test]
    fn rejects_wrong_links_partitions_truncation_and_trailing_data() {
        let query = || Query {
            position_sha256: sha("first"),
            slot: 41,
            parent_slot: 40,
            last_blockhash: hex::encode([9; 32]),
        };
        let raw = serde_json::to_vec(&reply()).unwrap();
        let check = query().parse(&raw[..], raw.len() as u64).unwrap();
        assert_eq!(check.response_sha256, sha(&raw));
        assert_eq!(check.totals.staking_lamports, 10);
        assert!(!serde_json::to_string(&check).unwrap().contains("pubkey"));
        assert!(query().parse(&raw[..], raw.len() as u64 - 1).is_none());
        assert!(query().parse(&raw[..raw.len() - 1], MAX_BYTES).is_none());
        for suffix in [b" ".as_slice(), b"{}"] {
            let input = [raw.as_slice(), suffix].concat();
            assert!(query().parse(&input[..], raw.len() as u64).is_none());
        }
        for (path, bad) in [
            ("/jsonrpc", json!("1.0")),
            ("/id", json!(42)),
            ("/result/parentSlot", json!(39)),
            (
                "/result/blockhash",
                json!(bs58::encode([6; 32]).into_string()),
            ),
            ("/result/rewards", V::Null),
        ] {
            let mut v = reply();
            *v.pointer_mut(path).unwrap() = bad;
            assert!(
                query().parse(v.to_string().as_bytes(), MAX_BYTES).is_none(),
                "{path}"
            );
        }
        let mut partition = reply();
        partition["result"]["numRewardPartitions"] = json!(2);
        let mut error = reply();
        error["error"] = V::Null;
        let positional = json!(["2.0", 41, reply()["result"]]);
        for v in [partition, error, positional] {
            assert!(query().parse(v.to_string().as_bytes(), MAX_BYTES).is_none());
        }
    }

    fn ready(site: &Site, result: Measurement) -> Probes {
        let handle = thread::spawn(move || Some(result));
        while !handle.is_finished() {
            thread::yield_now();
        }
        Probes {
            pending: Some(Pending {
                site: site.clone(),
                handle,
            }),
            ..Default::default()
        }
    }

    const SLOTS273: [u64; 3] = [117_935_999, 117_936_008, 117_936_009];
    const FEATURES273: [&str; 3] = [
        "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX",
        "6uaHcKPGUy4J7emLBgUTeufhJdiwhngW6a1R9B7c2ob9",
        "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB",
    ];

    // Feed synthetic RPC responses through all three normal receipt writers.
    // Each invocation has a distinct operation, even for the same epoch.
    fn opening_chain(
        db: &State,
        epoch: u64,
        [previous, opening, child]: [u64; 3],
        keys: &[&str],
    ) -> Result<V> {
        let (mut view, mut rpc) = sample_at(previous, opening, child);
        view["epoch"] = json!(epoch);
        let boundary = &mut view["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"];
        boundary["transition"] = json!({"epoch":epoch,"parent_epoch":epoch-1,"rewards":{
            "staking_count":1,"staking_lamports":10,"voting_count":1,"voting_lamports":7
        }});
        boundary["freeze"] = json!({"reward_records_sha256":RECORDS});
        rpc["result"]["transactions"][0] = signed_at(previous, 8);
        let site = Site::from_view(&view).unwrap();
        let position = Observation::parse(
            site.clone(),
            &serde_json::to_vec(&rpc)?,
            boundary::Target::from_view(&view, &site),
            |_| panic!("predecessor vote already present"),
        )
        .unwrap();
        ready(&site, Measurement::Position(Box::new(position))).collect(db, Some(&view))?;
        let projected = reattach_comparison(&db.conn, &view)?;
        let query = Query::new(&view, &projected["finalized_position"]).unwrap();
        let mut block = reply();
        block["id"] = json!(opening);
        block["result"]["parentSlot"] = json!(previous);
        let rewards = query
            .parse(block.to_string().as_bytes(), MAX_BYTES)
            .unwrap();
        ready(&site, Measurement::Rewards(rewards)).collect(db, Some(&view))?;
        let projected = reattach_comparison(&db.conn, &view)?;
        let query = activations::Query::new(&projected["finalized_position"]).unwrap();
        let mut accounts = activations::tests::reply(opening);
        let template = accounts["result"]["value"][0].clone();
        accounts["result"]["value"] = V::Array(
            keys.iter()
                .map(|key| {
                    let mut row = template.clone();
                    row["pubkey"] = json!(key);
                    row
                })
                .collect(),
        );
        let check = query.parse(&serde_json::to_vec(&accounts)?).unwrap();
        ready(&site, Measurement::Activations(check)).collect(db, Some(&view))?;
        let projected = reattach_comparison(&db.conn, &view)?;
        assert!(projected["finalized_position"]["feature_activations"].is_object());
        Ok(view)
    }

    #[test]
    fn opening273_requires_all_pins_and_ignores_supplied_projection() -> Result<()> {
        let (_root, db, _, _) = engine::review_fixture(None)?;
        let view = opening_chain(&db, 273, SLOTS273, &FEATURES273)?;
        let site = Site::from_view(&view).unwrap();
        assert!(opening273_activations(&db.conn, &view)?);
        assert!(!turbine_activation(&db.conn, &view)?);
        let projected = reattach_comparison(&db.conn, &view)?;
        assert_eq!(projected["finalized_position"]["retry_authorized"], false);
        for pin in [site.key(), key(&site), activations::key(&site)] {
            let digest = get::<String>(&db.conn, &pin)?.unwrap();
            db.conn.execute("DELETE FROM settings WHERE k=?", [&pin])?;
            assert!(!opening273_activations(&db.conn, &projected)?, "{pin}");
            put(&db.conn, &pin, &digest)?;
            assert!(opening273_activations(&db.conn, &projected)?);
        }
        for path in [
            "/ticket",
            "/attempt",
            "/operation",
            "/receipt_sha256",
            "/spec_sha256",
            "/diagnostic/execution_mismatch/signature_sha256",
            "/diagnostic/worker_execution/matched/vote/boundary/freeze/reward_records_sha256",
            "/diagnostic/worker_execution/matched/vote/boundary/transition/rewards/voting_count",
        ] {
            let mut forged = projected.clone();
            *forged.pointer_mut(path).unwrap() = V::Null;
            assert!(!opening273_activations(&db.conn, &forged)?, "{path}");
        }
        let features = &projected["finalized_position"]["feature_activations"];
        db.conn.execute(
            "UPDATE evidence SET data='{}' WHERE sha=?",
            [features["receipt_sha256"].as_str().unwrap()],
        )?;
        assert!(!opening273_activations(&db.conn, &projected)?);
        Ok(())
    }

    #[test]
    fn opening273_rejects_other_authenticated_boundaries_and_feature_sets() -> Result<()> {
        let (_root, db, _, _) = engine::review_fixture(None)?;
        let [previous, opening, child] = SLOTS273;
        for (epoch, slots) in [
            (274, SLOTS273),
            (273, [previous - 1, opening, child]),
            (273, [previous, opening - 1, child]),
            (273, [previous, opening, child + 1]),
        ] {
            let view = opening_chain(&db, epoch, slots, &FEATURES273)?;
            assert!(
                !opening273_activations(&db.conn, &view)?,
                "{epoch} {slots:?}"
            );
        }
        let [a, b, c] = FEATURES273;
        let other = "4VvpgRD6UsHvkXwpuQhtR5NG1G4esMaExeWuSEpsYRUa";
        for keys in [vec![a, b], vec![a, b, other], vec![a, b, c, other]] {
            let view = opening_chain(&db, 273, SLOTS273, &keys)?;
            assert!(!opening273_activations(&db.conn, &view)?, "{keys:?}");
        }
        Ok(())
    }

    #[test]
    fn enriches_existing_position_once_without_changing_retry_or_original_proof() -> Result<()> {
        for (local_vote, records, agrees) in [
            (7, None, None),
            (9, None, None),
            (7, Some(RECORDS), Some(true)),
            (
                7,
                Some("0000000000000000000000000000000000000000000000000000000000000000"),
                Some(false),
            ),
        ] {
            let (_root, db, n, id) = engine::review_fixture(None)?;
            let (mut v, mut rpc) = sample();
            v["epoch"] = json!(n);
            v["ticket"] = json!(id);
            let path = "/diagnostic/worker_execution/matched/vote/boundary";
            v.pointer_mut(path).unwrap()["transition"] = json!({"epoch":n,"parent_epoch":n-1,"rewards":{
                "staking_count":1,"staking_lamports":10,"voting_count":1,"voting_lamports":local_vote
            }});
            if let Some(local) = records {
                v.pointer_mut(path).unwrap()["freeze"] = json!({"reward_records_sha256":local});
            }
            rpc["result"]["transactions"][0] = signed(8);
            let site = Site::from_view(&v).unwrap();
            let obs = Observation::parse(
                site.clone(),
                &serde_json::to_vec(&rpc)?,
                boundary::Target::from_view(&v, &site),
                |_| None,
            )
            .unwrap();
            let before = db.epoch(n)?.version;
            let position = sha(serde_json::to_vec(&obs)?);
            ready(&site, Measurement::Position(Box::new(obs))).collect(&db, Some(&v))?;
            let view = || -> Result<V> {
                let mut out = v.clone();
                attach(&db.conn, &mut out)?;
                Ok(out)
            };
            let prior = view()?;
            let p = &prior["finalized_position"];
            assert_eq!(p["receipt_sha256"], position);
            let mut tight = v.clone();
            let mut compact = prior.clone();
            compact["finalized_position"]
                .as_object_mut()
                .unwrap()
                .remove("worker_link");
            tight["padding"] =
                json!("x".repeat(DIAGNOSTIC_LIMIT - serde_json::to_vec(&compact)?.len() - 96));
            attach(&db.conn, &mut tight)?;
            assert_eq!(tight["finalized_position"], compact["finalized_position"]);
            assert!(serde_json::to_vec(&tight)?.len() <= DIAGNOSTIC_LIMIT);
            let query = || Query::new(&prior, p).unwrap();
            let raw = serde_json::to_vec(&reply())?;
            let result = || Measurement::Rewards(query().parse(&raw[..], MAX_BYTES).unwrap());
            let mut s = Session::default();
            s.wake(Some(&prior));
            s.due = 900;
            let mut stale = v.clone();
            stale.pointer_mut(path).unwrap()["transition"]["rewards"]["voting_lamports"] =
                json!(88);
            ready(&site, result()).collect(&db, Some(&stale))?;
            ready(&site, result()).collect(&db, None)?;
            assert!(get::<String>(&db.conn, &key(&site))?.is_none());
            assert_eq!(view()?, prior);
            for _ in 0..2 {
                ready(&site, result()).collect(&db, Some(&v))?;
            }
            let after = view()?;
            let checked = &after["finalized_position"];
            assert_eq!(checked["receipt_sha256"], position);
            assert_eq!(
                checked["opening_rewards"]["matches_local_totals"],
                local_vote == 7
            );
            assert_eq!(checked["opening_rewards"]["totals"]["voting_lamports"], 7);
            let opening = &checked["opening_rewards"];
            assert_eq!(
                opening
                    .get("matches_local_records")
                    .map(|v| v.as_bool().unwrap()),
                agrees
            );
            assert_eq!(
                opening.get("records_sha256").and_then(V::as_str),
                agrees.map(|_| RECORDS)
            );
            assert_eq!(checked["retry_authorized"], false);
            assert_eq!(after["diagnostic"], v["diagnostic"]);
            assert_eq!(db.epoch(n)?.version, before);
            assert!(repair::provider::safe(&after.to_string()));
            s.wake(Some(&after));
            assert_eq!(s.due, 0);
            s.due = 1000;
            s.wake(Some(&view()?));
            assert_eq!(s.due, 1000);
            if agrees == Some(true) {
                let query = activations::Query::new(checked).unwrap();
                let activations = || {
                    let reply = activations::tests::reply(41);
                    Measurement::Activations(
                        query
                            .clone()
                            .parse(&serde_json::to_vec(&reply).unwrap())
                            .unwrap(),
                    )
                };
                assert!(!turbine_activation(&db.conn, &v)?);
                let mut forged = after.clone();
                forged["finalized_position"]["feature_activations"] =
                    json!({"turbine_peers_shuffle":true});
                assert!(!turbine_activation(&db.conn, &forged)?);
                ready(&site, activations()).collect(&db, Some(&stale))?;
                assert_eq!(view()?, after);
                ready(&site, activations()).collect(&db, Some(&v))?;
                let with_features = view()?;
                let features = &with_features["finalized_position"]["feature_activations"];
                assert_eq!(features["slot"], 41);
                assert_eq!(features["turbine_peers_shuffle"], true);
                assert_eq!(
                    with_features["finalized_position"]["retry_authorized"],
                    false
                );
                assert!(turbine_activation(&db.conn, &v)?);
                assert!(!turbine_activation(&db.conn, &stale)?);
                assert_eq!(before, db.epoch(n)?.version);
                assert!(repair::provider::safe(&with_features.to_string()));
                s.wake(Some(&with_features));
                assert_eq!(s.due, 0);
                s.due = 500;
                ready(&site, activations()).collect(&db, Some(&v))?;
                s.wake(Some(&view()?));
                assert_eq!(s.due, 500);
                db.conn.execute(
                    "UPDATE evidence SET data='{}' WHERE sha=?",
                    [features["receipt_sha256"].as_str().unwrap()],
                )?;
                assert!(!turbine_activation(&db.conn, &v)?);
                assert_eq!(view()?, after);
            } else {
                assert!(activations::Query::new(checked).is_none());
            }
            let mut restarted = Probes::default();
            restarted.start(&db.conn, &after)?;
            assert!(restarted.pending.is_none());
            db.conn
                .execute("UPDATE evidence SET data='{}' WHERE kind=?", [KIND])?;
            assert_eq!(view()?, prior);
            put(&db.conn, &key(&site), &json!({}))?;
            let p = view()?;
            assert_eq!(p, prior);
            restarted.start(&db.conn, &p)?;
            assert!(restarted.pending.is_none());
        }
        Ok(())
    }
}
