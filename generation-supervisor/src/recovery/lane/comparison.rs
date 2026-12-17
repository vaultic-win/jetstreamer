//! Optional public corroboration for a checked historical mismatch. The RPC
//! sees public slots and a fixed feature filter. No RPC input supplies a
//! production retry basis, executable path or handback.
mod activations;
mod boundary;
mod rewards;

use super::*;
use serde::de::{Deserializer, MapAccess, Visitor, value::MapAccessDeserializer};
use std::{io::Read, time::Duration};

// Derived structs also accept positional arrays. Require named fields for
// the JSON-RPC reply, block, rewards and feature accounts.
struct Object<T>(T);
impl<'de, T: Deserialize<'de>> Deserialize<'de> for Object<T> {
    fn deserialize<D: Deserializer<'de>>(d: D) -> std::result::Result<Self, D::Error> {
        struct Fields<T>(std::marker::PhantomData<T>);
        impl<'de, T: Deserialize<'de>> Visitor<'de> for Fields<T> {
            type Value = Object<T>;
            fn expecting(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
                f.write_str("a named RPC object")
            }
            fn visit_map<M: MapAccess<'de>>(
                self,
                map: M,
            ) -> std::result::Result<Object<T>, M::Error> {
                T::deserialize(MapAccessDeserializer::new(map)).map(Object)
            }
        }
        d.deserialize_map(Fields(std::marker::PhantomData))
    }
}

const KIND: &str = "diagnostic_finalized_position";
const LIMIT: u64 = 16 * 1024 * 1024;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Site {
    epoch: u64,
    operation: uuid::Uuid,
    // The drain authenticates the order, ticket and original result. Also
    // commit to the attempt and the exact checked projection for this lane.
    binding: String,
    slot: u64,
    transaction: usize,
    instruction: u8,
    signature_sha256: Option<String>,
}

impl Site {
    fn from_view(v: &V) -> Option<Self> {
        let m = &v["diagnostic"]["execution_mismatch"];
        if v["state"] != "failed" || v["production"] != false || m["expected"] != "Success" {
            return None;
        }
        let drain = v["receipt_sha256"].as_str()?;
        let order = v["spec_sha256"].as_str()?;
        let binding = sha(serde_json::to_vec(&(
            v["ticket"].as_str()?,
            v["attempt"].as_u64()?,
            order,
            drain,
            m,
        ))
        .ok()?);
        Some(Self {
            epoch: v["epoch"].as_u64()?,
            operation: v["operation"].as_str()?.parse().ok()?,
            binding,
            slot: m["slot"].as_u64()?,
            transaction: m["transaction"].as_u64()?.try_into().ok()?,
            instruction: m["actual"]["Error"]["InstructionError"]["instruction_index"]
                .as_u64()?
                .try_into()
                .ok()?,
            signature_sha256: m["signature_sha256"].as_str().map(str::to_owned),
        })
    }
    fn key(&self) -> String {
        format!("{KIND}:{}", self.operation)
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    site: Site,
    top_level_program: String,
    blockhash: String,
    parent_slot: u64,
    response_sha256: String,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "read_digest"
    )]
    instruction_data_sha256: Option<String>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "boundary::read_proof"
    )]
    predecessor_vote: Option<boundary::Proof>,
}

fn read_digest<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<String>, D::Error> {
    let v = V::deserialize(d)?;
    Ok(v.as_str()
        .filter(|s| s.len() == 64 && s.bytes().all(|b| matches!(b,b'0'..=b'9'|b'a'..=b'f')))
        .map(str::to_owned))
}

// Reuse the already fetched finalized transaction. Keep only a digest
// of the top-level instruction, never the base58 data or arbitrary logs.
fn instruction_digest(data: &V) -> Option<String> {
    let data = data.as_str()?;
    let mut decoded = [0u8; 1232]; // maximum transaction packet
    if data.len() > 2 * decoded.len() {
        return None;
    }
    let n = bs58::decode(data).onto(&mut decoded[..]).ok()?;
    Some(sha(&decoded[..n]))
}

fn valid_key(s: &str) -> bool {
    (32..=44).contains(&s.len()) && bs58::decode(s).onto(&mut [0; 32]).ok() == Some(32)
}

impl Observation {
    fn instruction_comparison(&self, v: &V) -> Option<V> {
        let d = &v["diagnostic"];
        let w = &d["worker_execution"]["matched"];
        let digest = self.instruction_data_sha256.as_deref()?;
        if w["slot"] != self.site.slot
            || w["entry"] != d["execution_mismatch"]["entry"]
            || w["signature_sha256"].as_str()? != self.site.signature_sha256.as_deref()?
            || w["instruction_index"] != self.site.instruction
            || w["error"] != "ProgramFailedToComplete"
            || w["error"] != d["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"]
        {
            return None;
        }
        let program = hex::encode(bs58::decode(&self.top_level_program).into_vec().ok()?);
        Some(json!({
            "data_sha256": digest,
            "matches_worker_data": w["instruction_data_sha256"].as_str()? == digest,
            "matches_worker_program": w["program_id"].as_str()? == program,
        }))
    }

    fn valid(&self, site: &Site) -> bool {
        self.site == *site
            && self.parent_slot < site.slot
            && valid_key(&self.top_level_program)
            && valid_key(&self.blockhash)
            && self.response_sha256.len() == 64
            && self.response_sha256.bytes().all(|b| b.is_ascii_hexdigit())
    }

    fn parse(
        site: Site,
        data: &[u8],
        target: Option<boundary::Target>,
        parent: impl FnOnce(u64) -> Option<Vec<u8>>,
    ) -> Option<Self> {
        let reply = finalized(site.slot, data)?;
        let block = &reply["result"];
        let tx = block["transactions"].get(site.transaction)?;
        if !tx["meta"].get("err")?.is_null() {
            return None;
        }
        let tx = &tx["transaction"];
        let signature = tx["signatures"][0].as_str()?;
        let mut bytes = [0; 64];
        if signature.len() > 88
            || bs58::decode(signature).onto(&mut bytes).ok()? != 64
            || site
                .signature_sha256
                .as_ref()
                .is_some_and(|d| *d != sha(bytes))
        {
            return None;
        }
        let msg = &tx["message"];
        let instruction = &msg["instructions"][usize::from(site.instruction)];
        let idx = u8::try_from(instruction["programIdIndex"].as_u64()?).ok()?;
        // Top-level program IDs must be static keys. Never guess from
        // address tables, logs, inner instructions or a neighboring slot.
        if idx == 0 {
            return None;
        }
        let mut result = Self {
            top_level_program: msg["accountKeys"][usize::from(idx)].as_str()?.into(),
            blockhash: block["blockhash"].as_str()?.into(),
            parent_slot: block["parentSlot"].as_u64()?,
            response_sha256: sha(data),
            instruction_data_sha256: instruction_digest(&instruction["data"]),
            predecessor_vote: None,
            site,
        };
        if !result.valid(&result.site) {
            return None;
        }
        // Never let missing, conflicting or unreachable extra evidence
        // invalidate the position or schedule another position probe.
        result.predecessor_vote = target.and_then(|t| t.compare(&result, reply, parent));
        Some(result)
    }
}

fn finalized(slot: u64, data: &[u8]) -> Option<V> {
    if data.len() as u64 > LIMIT {
        return None;
    }
    let reply: V = serde_json::from_slice(data).ok()?;
    (reply["jsonrpc"] == "2.0" && reply["id"] == slot && reply.get("error").is_none())
        .then_some(reply)
}

const RPC: &str = "https://api.mainnet-beta.solana.com";

fn client(timeout: u64) -> Option<reqwest::blocking::Client> {
    reqwest::blocking::Client::builder()
        .https_only(true)
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .retry(reqwest::retry::never())
        .connect_timeout(Duration::from_secs(5))
        .timeout(Duration::from_secs(timeout))
        .build()
        .ok()
}

fn fetch(site: Site, target: Option<boundary::Target>) -> Option<Observation> {
    let client = client(15)?;
    let block = |slot: u64| {
        let response = client
            .post(RPC)
            .json(
                &json!({"jsonrpc":"2.0","id":slot,"method":"getBlock","params":[slot,
                {"commitment":"finalized","transactionDetails":"full","encoding":"json","rewards":false,
                "maxSupportedTransactionVersion":0}]}),
            )
            .send()
            .ok()?;
        if response.status() != reqwest::StatusCode::OK {
            return None;
        }
        let mut data = Vec::new();
        response.take(LIMIT + 1).read_to_end(&mut data).ok()?;
        Some(data)
    };
    let data = block(site.slot)?;
    Observation::parse(site, &data, target, block)
}

// Broken optional receipts neither mask the diagnostic nor authorize
// overwriting an existing pin. Actual SQLite errors still propagate.
fn has_pin(c: &Connection, key: &str) -> Result<bool> {
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM settings WHERE k=?)",
        [key],
        |row| row.get(0),
    )?)
}

fn pinned<T: serde::de::DeserializeOwned>(
    c: &Connection,
    epoch: u64,
    kind: &str,
    key: &str,
) -> Result<Option<(String, T)>> {
    let pin: Option<String> = c
        .query_row("SELECT v FROM settings WHERE k=?", [key], |row| row.get(0))
        .optional()?;
    let Some(digest) = pin.and_then(|s| serde_json::from_str::<String>(&s).ok()) else {
        return Ok(None);
    };
    let raw: Option<String> = c
        .query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
            params![epoch, kind, digest],
            |r| r.get(0),
        )
        .optional()?;
    Ok(raw
        .filter(|s| sha(s) == digest)
        .and_then(|s| serde_json::from_str(&s).ok())
        .map(|data| (digest, data)))
}

// Invalid optional evidence is never shown, and cannot make an otherwise
// valid diagnostic unavailable. Keep the original checked result unchanged.
pub(super) fn attach(c: &Connection, v: &mut V) -> Result<()> {
    let Some(site) = Site::from_view(v) else {
        return Ok(());
    };
    if let Some((digest, o)) = pinned::<Observation>(c, site.epoch, KIND, &site.key())?
        && o.valid(&site)
    {
        let mut extra = json!({"slot":site.slot,"transaction":site.transaction,"instruction":site.instruction,
            "top_level_program":o.top_level_program, "blockhash":o.blockhash, "parent_slot":o.parent_slot,
            "chain_success":true, "signature_matched":site.signature_sha256.is_some(),
            "receipt_sha256":digest,"retry_authorized":false});
        let used = serde_json::to_vec(v)?.len() + serde_json::to_vec(&extra)?.len() + 32;
        if used <= DIAGNOSTIC_LIMIT {
            if let Some(comparison) = o.instruction_comparison(v)
                && used + serde_json::to_vec(&comparison)?.len() + 40 <= DIAGNOSTIC_LIMIT
            {
                extra["instruction_comparison"] = comparison;
            }
            if let Some(proof) = &o.predecessor_vote
                && let Some((summary, link)) = proof.summary(&o, v)
                && used + serde_json::to_vec(&summary)?.len() + 32 <= DIAGNOSTIC_LIMIT
            {
                // Budget the existing evidence first, even if neither
                // addition fits the agent's diagnostic envelope.
                let with_link = used
                    + serde_json::to_vec(&summary)?.len()
                    + serde_json::to_vec(&link)?.len()
                    + 64;
                extra["predecessor_vote"] = summary;
                if with_link <= DIAGNOSTIC_LIMIT {
                    extra["worker_link"] = link;
                    if let Some(opening) = rewards::summary(c, &site, v, &extra)?
                        && with_link + serde_json::to_vec(&opening)?.len() + 32 <= DIAGNOSTIC_LIMIT
                    {
                        let with_rewards = with_link + serde_json::to_vec(&opening)?.len() + 32;
                        extra["opening_rewards"] = opening;
                        if let Some(features) = activations::summary(c, &site, &extra)?
                            && with_rewards + serde_json::to_vec(&features)?.len() + 32
                                <= DIAGNOSTIC_LIMIT
                        {
                            extra["feature_activations"] = features;
                        }
                    }
                }
            }
            v["finalized_position"] = extra;
        }
    }
    Ok(())
}

enum Measurement {
    Position(Box<Observation>),
    Rewards(rewards::Check),
    Activations(activations::Check),
}

struct Pending {
    site: Site,
    handle: JoinHandle<Option<Measurement>>,
}

#[derive(Default)]
pub(super) struct Probes {
    pending: Option<Pending>,
    retry: BTreeMap<String, i64>,
}

impl Probes {
    pub(super) fn finished(&self) -> Option<u64> {
        let p = self.pending.as_ref()?;
        p.handle.is_finished().then_some(p.site.epoch)
    }

    pub(super) fn join(&mut self) {
        if let Some(task) = self.pending.take() {
            let _ = task.handle.join();
        }
    }

    // Only commit on the controller thread, after revalidating the current
    // diagnostic. Do not change evidence underneath an active agent turn.
    pub(super) fn collect(&mut self, db: &State, current: Option<&V>) -> Result<()> {
        let Some(p) = self.pending.as_ref() else {
            return Ok(());
        };
        if !p.handle.is_finished() {
            return Ok(());
        }
        let p = self.pending.take().unwrap();
        if let Ok(Some(result)) = p.handle.join()
            && let Some(current) = current
            && Site::from_view(current).as_ref() == Some(&p.site)
        {
            db.transaction(|c| {
                match result {
                    Measurement::Position(obs)
                        if obs.valid(&p.site) && !has_pin(c, &p.site.key())? =>
                    {
                        let digest = crate::state::evidence(c, p.site.epoch, KIND, &obs)?;
                        put(c, &p.site.key(), &digest)?;
                    }
                    Measurement::Rewards(check) => check.commit(c, &p.site, current)?,
                    Measurement::Activations(check) => check.commit(c, &p.site, current)?,
                    _ => {}
                }
                Ok(())
            })?;
        }
        Ok(())
    }

    pub(super) fn start(&mut self, c: &Connection, v: &V) -> Result<()> {
        if self.pending.is_some() {
            return Ok(());
        }
        let Some(site) = Site::from_view(v) else {
            return Ok(());
        };
        // One bounded background task at a time. After a restart the
        // transaction can already be committed but the opening block absent.
        enum Task {
            Position(Option<boundary::Target>),
            Rewards(rewards::Query),
            Activations(activations::Query),
        }
        let (key, task) = match v.get("finalized_position") {
            Some(position) if position.get("opening_rewards").is_some() => {
                let Some(query) = activations::Query::new(position) else {
                    return Ok(());
                };
                (activations::key(&site), Task::Activations(query))
            }
            Some(position) => {
                let Some(query) = rewards::Query::new(v, position) else {
                    return Ok(());
                };
                (rewards::key(&site), Task::Rewards(query))
            }
            None => (
                site.key(),
                Task::Position(boundary::Target::from_view(v, &site)),
            ),
        };
        if self.retry.get(&key).is_some_and(|t| *t > now()) || has_pin(c, &key)? {
            return Ok(());
        }
        self.retry.insert(key, now() + 3600);
        let query = site.clone();
        if let Ok(handle) = thread::Builder::new()
            .name("finalized-position".into())
            .spawn(move || match task {
                Task::Activations(q) => q.fetch().map(Measurement::Activations),
                Task::Rewards(q) => q.fetch().map(Measurement::Rewards),
                Task::Position(target) => fetch(query, target)
                    .map(Box::new)
                    .map(Measurement::Position),
            })
        {
            self.pending = Some(Pending { site, handle });
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const PROGRAM: &str = "Vote111111111111111111111111111111111111111";
    pub(super) fn sample() -> (V, V) {
        let view = json!({
            "epoch":294, "attempt":1, "operation":uuid::Uuid::new_v4(), "ticket":"T",
            "production":false, "state":"failed", "spec_sha256":sha("order"), "receipt_sha256":sha("drain"),
            "diagnostic":{"execution_mismatch":{"slot":127008001,"entry":3,"transaction":1,
                "expected":"Success","actual":{"Error":{"InstructionError":{"instruction_index":1,"error":{"Custom":2}}}}}}
        });
        let rpc = json!({"jsonrpc":"2.0","id":127008001,"result":{"blockhash":bs58::encode([13;32]).into_string(),
        "parentSlot":127008000, "transactions":[null,{
            "meta":{"err":null,"logMessages":["excluded"]},
            "transaction":{"signatures":[bs58::encode([42;64]).into_string()],
                 "message":{"accountKeys":["payer", PROGRAM], "instructions":[null,{"programIdIndex":1}]}}
        }]}});
        (view, rpc)
    }

    fn compare(v: &V, data: &V) -> Option<Observation> {
        let site = Site::from_view(v)?;
        let target = boundary::Target::from_view(v, &site);
        Observation::parse(site, &serde_json::to_vec(data).ok()?, target, |_| None)
    }

    #[test]
    fn compare_only_finalized_success_at_checked_offsets() {
        let (view, reply) = sample();
        let proof = compare(&view, &reply).unwrap();
        assert_eq!(proof.top_level_program, PROGRAM);
        assert!(proof.site.signature_sha256.is_none());
        assert!(!serde_json::to_string(&proof).unwrap().contains("excluded"));
        for (path, bad) in [
            ("/id", json!(127008002)),
            ("/jsonrpc", json!(1)),
            ("/result/parentSlot", json!(127008001)),
            ("/result/blockhash", json!("unknown")),
            ("/result/transactions/1/meta", json!({})),
            ("/result/transactions/1/meta/err", json!("failure")),
            (
                "/result/transactions/1/transaction/message/instructions/1/programIdIndex",
                json!(2),
            ),
            (
                "/result/transactions/1/transaction/message/accountKeys/1",
                json!("untrusted"),
            ),
            (
                "/result/transactions/1/transaction/signatures/0",
                json!("bad"),
            ),
        ] {
            let mut bad_reply = reply.clone();
            *bad_reply.pointer_mut(path).unwrap() = bad;
            assert!(compare(&view, &bad_reply).is_none(), "{path}");
        }
        for (path, bad) in [
            ("/state", json!("running")),
            ("/production", json!(true)),
            ("/diagnostic/execution_mismatch/transaction", json!(0)),
            ("/diagnostic/execution_mismatch/expected", json!("Error")),
            (
                "/diagnostic/execution_mismatch/actual/Error/InstructionError/instruction_index",
                json!(0),
            ),
            ("/diagnostic/execution_mismatch", V::Null),
            ("/receipt_sha256", V::Null),
        ] {
            let mut bad_view = view.clone();
            *bad_view.pointer_mut(path).unwrap() = bad;
            assert!(compare(&bad_view, &reply).is_none(), "{path}");
        }
        let mut with_error = reply.clone();
        with_error["error"] = json!({"message":"ignored"});
        assert!(compare(&view, &with_error).is_none());
        let mut with_hash = view;
        with_hash["diagnostic"]["execution_mismatch"]["signature_sha256"] = json!(sha([42; 64]));
        assert!(compare(&with_hash, &reply).is_some());
        with_hash["diagnostic"]["execution_mismatch"]["signature_sha256"] = json!(sha([43; 64]));
        assert!(compare(&with_hash, &reply).is_none());
    }

    fn ready(v: &V, reply: &V) -> Result<Probes> {
        let obs = compare(v, reply).unwrap();
        let site = obs.site.clone();
        let handle = thread::spawn(move || Some(Measurement::Position(Box::new(obs))));
        while !handle.is_finished() {
            thread::yield_now();
        }
        Ok(Probes {
            pending: Some(Pending { site, handle }),
            ..Default::default()
        })
    }

    #[test]
    fn finalized_instruction_compares_only_the_signature_bound_program_and_data() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let (mut view, mut rpc) = sample();
        view["epoch"] = json!(n);
        view["ticket"] = json!(id);
        let mismatch = &mut view["diagnostic"]["execution_mismatch"];
        mismatch["signature_sha256"] = json!(sha([42; 64]));
        mismatch["actual"]["Error"]["InstructionError"]["error"] = json!("ProgramFailedToComplete");
        let bytes = [0, 0, 7, 42, 99];
        let site = Site::from_view(&view).unwrap();
        let legacy = compare(&view, &rpc).unwrap();
        assert!(
            serde_json::to_value(&legacy)?
                .get("instruction_data_sha256")
                .is_none()
        );
        let worker = json!({"slot":site.slot,"entry":3,"signature_sha256":sha([42;64]),
            "program_id":hex::encode(bs58::decode(PROGRAM).into_vec()?),"instruction_index":1,
            "instruction_data_sha256":sha(bytes),"error":"ProgramFailedToComplete"});
        view["diagnostic"]["worker_execution"] = json!({"matched":worker});
        let data = "/result/transactions/1/transaction/message/instructions/1/data";
        for invalid in [
            json!(false),
            json!("?!"),
            json!("1".repeat(1233)),
            json!("2".repeat(3000)),
        ] {
            rpc.pointer_mut(data.trim_end_matches("/data")).unwrap()["data"] = invalid;
            assert!(
                compare(&view, &rpc)
                    .unwrap()
                    .instruction_comparison(&view)
                    .is_none()
            );
        }
        *rpc.pointer_mut(data).unwrap() = json!(bs58::encode(bytes).into_string());
        let obs = compare(&view, &rpc).unwrap();
        for field in [
            "slot",
            "entry",
            "instruction_index",
            "signature_sha256",
            "error",
        ] {
            let mut other = view.clone();
            other["diagnostic"]["worker_execution"]["matched"][field] = V::Null;
            assert!(obs.instruction_comparison(&other).is_none());
        }
        let mut different = view.clone();
        different["diagnostic"]["worker_execution"]["matched"]["program_id"] = json!(sha("other"));
        different["diagnostic"]["worker_execution"]["matched"]["instruction_data_sha256"] =
            json!(sha("wrong"));
        let flags = obs.instruction_comparison(&different).unwrap();
        assert_eq!(flags["matches_worker_data"], false);
        assert_eq!(flags["matches_worker_program"], false);
        ready(&view, &rpc)?.collect(&db, Some(&view))?;
        attach(&db.conn, &mut view)?;
        let f = &view["finalized_position"];
        assert_eq!(f["retry_authorized"], false);
        assert_eq!(
            f["instruction_comparison"],
            json!({"data_sha256":sha(bytes),
            "matches_worker_program":true,"matches_worker_data":true})
        );
        Ok(())
    }

    #[test]
    fn evidence_is_bound_to_one_drained_attempt_and_never_grants_retry() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let (mut view, reply) = sample();
        view["epoch"] = json!(n);
        view["ticket"] = json!(id);
        let before = db.epoch(n)?.version;
        let count = || {
            db.conn
                .query_row("SELECT count(*) FROM evidence WHERE kind=?", [KIND], |r| {
                    r.get::<_, i64>(0)
                })
        };
        ready(&view, &reply)?.collect(&db, None)?;
        assert_eq!(count()?, 0);
        for field in [
            "receipt_sha256",
            "spec_sha256",
            "ticket",
            "attempt",
            "epoch",
            "operation",
        ] {
            let mut other = view.clone();
            other[field] = json!("changed");
            ready(&view, &reply)?.collect(&db, Some(&other))?;
            assert_eq!(count()?, 0);
        }
        for _ in 0..2 {
            ready(&view, &reply)?.collect(&db, Some(&view))?;
            assert_eq!(count()?, 1);
        }
        let mut session = Session::default();
        session.wake(Some(&view));
        session.due = 1000;
        let mut enriched = view.clone();
        attach(&db.conn, &mut enriched)?;
        let extra = &enriched["finalized_position"];
        assert_eq!(extra["top_level_program"], PROGRAM);
        assert_eq!(extra["signature_matched"], false);
        assert_eq!(extra["retry_authorized"], false);
        assert!(extra.get("retry_basis").is_none());
        assert_eq!(db.epoch(n)?.version, before);
        assert_eq!(view["diagnostic"], enriched["diagnostic"]);
        assert!(!same_diagnostic(
            Some(&enriched),
            &json!({"diagnostic_replay":view})
        ));
        session.wake(Some(&enriched));
        assert_eq!(session.due, 0);
        session.due = 1000;
        session.wake(Some(&enriched));
        assert_eq!(session.due, 1000);
        let mut restarted = Probes::default();
        restarted.start(&db.conn, &view)?;
        assert!(restarted.pending.is_none());
        let mut stale = view.clone();
        stale["receipt_sha256"] = json!(sha("different"));
        attach(&db.conn, &mut stale)?;
        assert!(stale.get("finalized_position").is_none());
        db.conn
            .execute("UPDATE evidence SET data='{}' WHERE kind=?", [KIND])?;
        attach(&db.conn, &mut view)?;
        assert!(view.get("finalized_position").is_none());
        Ok(())
    }
}
