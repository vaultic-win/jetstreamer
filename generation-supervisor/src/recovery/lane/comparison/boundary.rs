//! A vote hash is a Bank hash. Blockhashes serve only to link RPC blocks.
//! This is a local comparison, never a verdict on the cause of divergence.
use super::*;
use ring::signature::{ED25519, UnparsedPublicKey};

pub(super) const PROGRAM: &str = "Vote111111111111111111111111111111111111111";

fn decode<const N: usize>(v: &V) -> Option<[u8; N]> {
    let text = v.as_str()?;
    let mut out = [0; N];
    (text.len() <= 2 * N && bs58::decode(text).onto(&mut out[..]).ok()? == N).then_some(out)
}

pub(super) struct Target {
    slot: u64,
    parent_slot: u64,
    parent_hash: String,
    last_blockhash: String,
    instruction_sha256: String,
    matched_sha256: String,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Proof {
    matched_sha256: String,
    source_slot: u64,
    response_sha256: String,
    bank_hash: [u8; 32],
}

// The receipt digest covers both fields. Even a malformed optional field
// in a digest-checked receipt must not suppress the primary evidence.
pub(super) fn read_proof<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<Proof>, D::Error> {
    Ok(serde_json::from_value(V::deserialize(d)?).ok())
}

impl Target {
    pub(super) fn from_view(view: &V, site: &Site) -> Option<Self> {
        // checked_failure has already required a unique correlated worker
        // observation and validated the complete boundary wire contract.
        let d = &view["diagnostic"];
        let m = &d["execution_mismatch"];
        let w = &d["worker_execution"]["matched"];
        let vote = &w["vote"];
        let b = vote.get("boundary")?;
        let slot = b["slot"].as_u64()?;
        let parent_slot = b["parent_slot"].as_u64()?;
        if parent_slot >= slot
            || slot >= site.slot
            || m["actual"]["Error"]["InstructionError"]["error"] != json!({"Custom":2})
            || w["error"] != json!({"Custom":2})
            || w["program_id"] != hex::encode(bs58::decode(PROGRAM).into_vec().ok()?)
            || w["slot"] != site.slot
            || w["bank_slot"] != site.slot
            || w["entry"] != m["entry"]
            || w["signature_sha256"].as_str()? != site.signature_sha256.as_deref()?
            || w["instruction_index"] != site.instruction
            || w["parent_slot"] != slot
            || vote["status"] != "Mismatch"
            || vote["slots"].as_array()?.last()? != slot
            || vote["slot_hash"] != b["bank_hash"]
            || w["parent_hash"] != b["bank_hash"]
        {
            return None;
        }
        Some(Self {
            slot,
            parent_slot,
            parent_hash: b["parent_hash"].as_str()?.into(),
            last_blockhash: b["last_blockhash"].as_str()?.into(),
            instruction_sha256: w["instruction_data_sha256"].as_str()?.into(),
            matched_sha256: sha(serde_json::to_vec(w).ok()?),
        })
    }

    pub(super) fn compare(
        self,
        o: &Observation,
        reply: V,
        fetch: impl FnOnce(u64) -> Option<Vec<u8>>,
    ) -> Option<Proof> {
        let block = &reply["result"];
        let link = &block["previousBlockhash"];
        if o.top_level_program != PROGRAM
            || o.parent_slot != self.slot
            || hex::encode(decode::<32>(link)?) != self.last_blockhash
        {
            return None;
        }
        let instruction = &block["transactions"][o.site.transaction]["transaction"]["message"]["instructions"]
            [usize::from(o.site.instruction)];
        let data = vote_data(instruction)?;
        if sha(&data) != self.instruction_sha256 || vote_hash(&data, self.slot).is_none() {
            return None;
        }
        let excluded = o.site.signature_sha256.as_deref()?;
        let (source_slot, response_sha256, bank_hash) =
            if let Some(hash) = scan(block, self.parent_slot, excluded)? {
                (o.site.slot, o.response_sha256.clone(), hash)
            } else {
                let link = link.as_str()?.to_owned();
                // Don't keep two expanded JSON blocks in the controller.
                drop(reply);
                let raw = fetch(self.slot)?;
                let reply = finalized(self.slot, &raw)?;
                let previous = &reply["result"];
                if previous["blockhash"] != link || previous["parentSlot"] != self.parent_slot {
                    return None;
                }
                (
                    self.slot,
                    sha(&raw),
                    scan(previous, self.parent_slot, excluded)??,
                )
            };
        Some(Proof {
            matched_sha256: self.matched_sha256,
            source_slot,
            response_sha256,
            bank_hash,
        })
    }
}

impl Proof {
    pub(super) fn summary(&self, o: &Observation, view: &V) -> Option<(V, V)> {
        let t = Target::from_view(view, &o.site)?;
        if t.matched_sha256 != self.matched_sha256
            || o.parent_slot != t.slot
            || o.top_level_program != PROGRAM
            || !(self.source_slot == t.slot
                || (self.source_slot == o.site.slot && self.response_sha256 == o.response_sha256))
            || self.response_sha256.len() != 64
            || !self.response_sha256.bytes().all(|c| c.is_ascii_hexdigit())
        {
            return None;
        }
        let hash = hex::encode(self.bank_hash);
        Some((
            json!({"source_slot":self.source_slot,"response_sha256":self.response_sha256,
            "slot":t.parent_slot,"bank_hash":hash,"matches_local_parent_hash":hash == t.parent_hash}),
            // Both were mandatory comparisons in Target::compare even for
            // older proofs. The previous blockhash links PoH, not Bank state.
            json!({"instruction_data_sha256":t.instruction_sha256,"matches_worker_instruction_data":true,
            "previous_blockhash_hex":t.last_blockhash,"matches_local_last_blockhash":true}),
        ))
    }
}

// v1.8.11 bincode: fixed LE enum and Vec length, nonempty ascending
// lockouts, hash, Option<i64> timestamp, then only VoteSwitch has a proof.
const MAX_DATA: usize = 4 + 8 + 32 * 8 + 32 + 1 + 8 + 32;

fn vote_data(ix: &V) -> Option<Vec<u8>> {
    let text = ix["data"].as_str()?;
    if text.len() > 2 * MAX_DATA {
        return None;
    }
    let mut data = vec![0; MAX_DATA];
    let n = bs58::decode(text).onto(&mut data[..]).ok()?;
    data.truncate(n);
    Some(data)
}

fn vote_hash(data: &[u8], slot: u64) -> Option<[u8; 32]> {
    let (last, hash) = vote_tip(data)?;
    (last == slot).then_some(hash)
}

fn vote_tip(data: &[u8]) -> Option<(u64, [u8; 32])> {
    let proof = match u32::from_le_bytes(data.get(..4)?.try_into().ok()?) {
        2 => 0,
        6 => 32,
        _ => return None,
    };
    let count = u64::from_le_bytes(data.get(4..12)?.try_into().ok()?);
    if !(1..=32).contains(&count) {
        return None;
    }
    let end = 12 + count as usize * 8;
    let mut last = None;
    for word in data.get(12..end)?.as_chunks::<8>().0 {
        let next = u64::from_le_bytes(*word);
        if last.is_some_and(|previous| previous >= next) {
            return None;
        }
        last = Some(next);
    }
    let timestamp = match data.get(end + 32)? {
        0 => 0,
        1 => 8,
        _ => return None,
    };
    if data.len() != end + 33 + timestamp + proof {
        return None;
    }
    Some((last?, data[end..end + 32].try_into().ok()?))
}

// A narrow subset suffices: a legacy message containing one direct vote,
// signed by its voter and, if different, its fee payer. Reconstruct its
// short-vector encoding and verify the actual signatures before using it.
fn signed_vote(row: &V, slot: u64, excluded: &str, checks: &mut usize) -> Option<[u8; 32]> {
    if !row["meta"].get("err")?.is_null() || row.get("version").is_some_and(|v| v != "legacy") {
        return None;
    }
    let tx = &row["transaction"];
    let msg = &tx["message"];
    let [ix] = msg["instructions"].as_array()?.as_slice() else {
        return None;
    };
    let keys = msg["accountKeys"].as_array()?;
    let index = |v: &V| u8::try_from(v.as_u64()?).ok();
    let program = index(&ix["programIdIndex"])?;
    if keys.get(program as usize)? != PROGRAM {
        return None;
    }
    let signatures = tx["signatures"].as_array()?;
    let header = &msg["header"];
    let n = index(&header["numRequiredSignatures"])?;
    let ro = index(&header["numReadonlySignedAccounts"])?;
    let unsigned = index(&header["numReadonlyUnsignedAccounts"])?;
    let [vote, history, clock, voter] = ix["accounts"].as_array()?.as_slice() else {
        return None;
    };
    let accounts = [index(vote)?, index(history)?, index(clock)?, index(voter)?];
    if !(1..=2).contains(&n)
        || signatures.len() != n as usize
        || ro >= n
        || unsigned != 3
        || keys.len() != n as usize + 4
        || accounts[3] >= n
        || accounts[0] != n
        || keys.get(accounts[1] as usize)? != "SysvarS1otHashes111111111111111111111111111"
        || keys.get(accounts[2] as usize)? != "SysvarC1ock11111111111111111111111111111111"
        || program <= n
        || accounts[1] <= n
        || accounts[2] <= n
    {
        return None;
    }
    let data = vote_data(ix)?;
    let hash = vote_hash(&data, slot)?;
    let mut bytes = vec![n, ro, unsigned, keys.len() as u8];
    for key in keys {
        bytes.extend(decode::<32>(key)?);
    }
    bytes.extend(decode::<32>(&msg["recentBlockhash"])?);
    bytes.extend([1, program, 4]);
    bytes.extend(accounts);
    if data.len() >= 128 {
        bytes.extend([data.len() as u8 | 128, (data.len() >> 7) as u8]);
    } else {
        bytes.push(data.len() as u8);
    }
    bytes.extend(data);
    for (key, sig) in keys.iter().zip(signatures) {
        let sig = decode::<64>(sig)?;
        if sha(sig) == excluded {
            return None;
        }
        *checks += 1;
        if *checks > MAX_CHECKS {
            return None;
        }
        UnparsedPublicKey::new(&ED25519, decode::<32>(key)?)
            .verify(&bytes, &sig)
            .ok()?;
    }
    Some(hash)
}

// Bound signature work even for many syntactically valid but forged votes.
// Do not present a partial scan as unanimous corroboration.
const MAX_CHECKS: usize = 1024;

// The older worker has no local Bank observation. Verify the target vote
// itself and, separately, other direct votes for that same tip in its block.
// No inference about the worker's SlotHashes follows from either hash.
pub(super) fn direct_vote(rows: &[V], site: &Site) -> Option<(u64, [u8; 32], Option<[u8; 32]>)> {
    let target = rows.get(site.transaction)?;
    let msg = &target["transaction"]["message"];
    let (slot, hash) = vote_tip(&vote_data(&msg["instructions"][0])?)?;
    if signed_vote(target, slot, "", &mut 0)? != hash {
        return None;
    }
    let keys = msg["accountKeys"].as_array()?;
    let mine = &keys[..=target["transaction"]["signatures"].as_array()?.len()];
    let mut found = None;
    let mut checks = 0;
    for row in rows {
        let other = &row["transaction"];
        let Some(n @ 1..=2) = other["signatures"].as_array().map(Vec::len) else {
            continue;
        };
        // signed_vote requires the first n keys to sign and key n to vote.
        let Some(keys) = other["message"]["accountKeys"].as_array() else {
            continue;
        };
        if keys.len() != n + 4 || keys[..=n].iter().any(|k| mine.contains(k)) {
            continue;
        }
        if let Some(peer) = signed_vote(row, slot, site.signature_sha256.as_deref()?, &mut checks) {
            if found.is_some_and(|previous| previous != peer) {
                return Some((slot, hash, None));
            }
            found = Some(peer);
        }
        if checks > MAX_CHECKS {
            return Some((slot, hash, None));
        }
    }
    Some((slot, hash, found))
}

// A conflict suppresses comparison altogether, including the fallback.
// Only an empty result permits a single linked parent request.
fn scan(block: &V, slot: u64, excluded: &str) -> Option<Option<[u8; 32]>> {
    let transactions = block["transactions"].as_array()?;
    if transactions.len() > 10_000 {
        return None;
    }
    let mut found = None;
    let mut checks = 0;
    for row in transactions {
        if let Some(hash) = signed_vote(row, slot, excluded, &mut checks) {
            if found.is_some_and(|previous| previous != hash) {
                return None;
            }
            found = Some(hash);
        }
        if checks > MAX_CHECKS {
            return None;
        }
    }
    Some(found)
}

#[cfg(test)]
pub(super) mod tests {
    use super::*;
    use ring::signature::{Ed25519KeyPair, KeyPair};

    fn vote(kind: u32, slot: u64, bank: u8, timestamp: bool) -> Vec<u8> {
        vote_slots(kind, slot - 1, slot, bank, timestamp)
    }

    fn vote_slots(kind: u32, previous: u64, slot: u64, bank: u8, timestamp: bool) -> Vec<u8> {
        let mut data = kind.to_le_bytes().to_vec();
        data.extend(2u64.to_le_bytes());
        data.extend(previous.to_le_bytes());
        data.extend(slot.to_le_bytes());
        data.extend([bank; 32]);
        data.push(timestamp as u8);
        if timestamp {
            data.extend((-42i64).to_le_bytes());
        }
        if kind == 6 {
            data.extend([99; 32]);
        }
        data
    }

    #[test]
    fn legacy_vote_layout_checks_entire_payload() {
        for kind in [2, 6] {
            for timestamp in [true, false] {
                let bytes = vote(kind, 40, 8, timestamp);
                assert_eq!(vote_hash(&bytes, 40), Some([8; 32]));
                assert_eq!(vote_hash(&bytes, 39), None);
                for n in 0..bytes.len() {
                    assert!(vote_hash(&bytes[..n], 40).is_none());
                }
                for (pos, value) in [(0, 5), (4, 0), (11, 255), (12, 40), (60, 2)] {
                    let mut bad = bytes.clone();
                    bad[pos] = value;
                    assert!(vote_hash(&bad, 40).is_none());
                }
                assert!(vote_hash(&[bytes, vec![0]].concat(), 40).is_none());
            }
        }
    }

    pub(in super::super) fn signed(bank: u8) -> V {
        signed_at(40, bank)
    }

    pub(in super::super) fn signed_at(slot: u64, bank: u8) -> V {
        signed_for(slot, bank, bank, 77)
    }

    pub(in super::super) fn signed_for(slot: u64, bank: u8, signer: u8, voter: u8) -> V {
        let key = Ed25519KeyPair::from_seed_unchecked(&[signer; 32]).unwrap();
        let data = vote(6, slot, bank, true);
        let keys = json!([
            bs58::encode(key.public_key().as_ref()).into_string(),
            bs58::encode([voter; 32]).into_string(),
            "SysvarS1otHashes111111111111111111111111111",
            "SysvarC1ock11111111111111111111111111111111",
            PROGRAM
        ]);
        let mut msg = vec![1, 0, 3, 5];
        for k in keys.as_array().unwrap() {
            msg.extend(bs58::decode(k.as_str().unwrap()).into_vec().unwrap());
        }
        msg.extend([3; 32]);
        msg.extend([1, 4, 4, 1, 2, 3, 0, data.len() as u8]);
        msg.extend(&data);
        json!({"meta":{"err":null},"version":"legacy","transaction":{
            "signatures":[bs58::encode(key.sign(&msg).as_ref()).into_string()],
            "message":{"accountKeys":keys,"header":{"numRequiredSignatures":1,"numReadonlySignedAccounts":0,
                "numReadonlyUnsignedAccounts":3},"recentBlockhash":bs58::encode([3;32]).into_string(),
                "instructions":[{"programIdIndex":4,"accounts":[1,2,3,0],"data":bs58::encode(data).into_string()}]}}})
    }

    pub(in super::super) fn sample() -> (V, V) {
        sample_at(40, 41, 42)
    }

    pub(in super::super) fn sample_at(previous: u64, opening: u64, child: u64) -> (V, V) {
        let (mut v, mut rpc) = super::super::tests::sample();
        let d = &mut v["diagnostic"];
        let m = &mut d["execution_mismatch"];
        m["slot"] = json!(child);
        m["signature_sha256"] = json!(sha([42; 64]));
        let data = vote_slots(2, previous, opening, 7, false);
        d["worker_execution"] = json!({"matched":{
            "program_id":hex::encode(bs58::decode(PROGRAM).into_vec().unwrap()),
            "instruction_data_sha256":sha(&data),"slot":child,"bank_slot":child,"entry":3,
            "parent_slot":opening,"parent_hash":hex::encode([6;32]),"instruction_index":1,
            "signature_sha256":sha([42;64]),"error":{"Custom":2},"vote":{
                "slots":[previous,opening],"hash":hex::encode([7;32]),"slot_hash":hex::encode([6;32]),"status":"Mismatch",
                "boundary":{"slot":opening,"parent_slot":previous,"bank_hash":hex::encode([6;32]),
                    "parent_hash":hex::encode([8;32]),"last_blockhash":hex::encode([9;32])}}}});
        rpc["id"] = json!(child);
        let block = &mut rpc["result"];
        block["parentSlot"] = json!(opening);
        block["previousBlockhash"] = json!(bs58::encode([9; 32]).into_string());
        block["transactions"][1]["transaction"]["message"]["instructions"][1]["data"] =
            json!(bs58::encode(data).into_string());
        (v, rpc)
    }

    fn compare(v: &V, rpc: &V, fetch: impl FnOnce(u64) -> Option<Vec<u8>>) -> Observation {
        let site = Site::from_view(v).unwrap();
        let target = Target::from_view(v, &site);
        Observation::parse(site, &serde_json::to_vec(rpc).unwrap(), target, fetch).unwrap()
    }

    #[test]
    fn compare_signed_vote_tips_without_confusing_blockhashes() {
        let (v, mut rpc) = sample();
        for bank in [8, 9] {
            rpc["result"]["transactions"][0] = signed(bank);
            let o = compare(&v, &rpc, |_| panic!("unnecessary request"));
            let proof = o.predecessor_vote.as_ref().unwrap();
            let (summary, link) = proof.summary(&o, &v).unwrap();
            assert_eq!(summary["source_slot"], 42);
            assert_eq!(summary["slot"], 40);
            assert_eq!(link["instruction_data_sha256"], sha(vote(2, 41, 7, false)));
            assert_eq!(link["previous_blockhash_hex"], hex::encode([9; 32]));
            assert_eq!(link["matches_worker_instruction_data"], true);
            assert_eq!(link["matches_local_last_blockhash"], true);
            let mut wrong = v.clone();
            wrong["diagnostic"]["worker_execution"]["matched"]["instruction_data_sha256"] =
                json!(sha("wrong"));
            assert!(proof.summary(&o, &wrong).is_none());
            assert!(compare(&wrong, &rpc, |_| None).predecessor_vote.is_none());
            assert_eq!(summary["bank_hash"], hex::encode([bank; 32]));
            assert_eq!(summary["matches_local_parent_hash"], bank == 8);
            assert!(
                !serde_json::to_string(&o).unwrap().contains(
                    rpc["result"]["transactions"][0]["transaction"]["signatures"][0]
                        .as_str()
                        .unwrap()
                )
            );
        }
        let mut broken = rpc.clone();
        broken["result"]["previousBlockhash"] = json!(bs58::encode([6; 32]).into_string());
        assert!(
            compare(&v, &broken, |_| panic!("wrong chain"))
                .predecessor_vote
                .is_none()
        );
        let mut checks = MAX_CHECKS;
        assert!(signed_vote(&signed(8), 40, "", &mut checks).is_none());
        assert_eq!(checks, MAX_CHECKS + 1);
        rpc["result"]["transactions"]
            .as_array_mut()
            .unwrap()
            .push(signed(8));
        assert!(
            compare(&v, &rpc, |_| panic!("conflicting votes"))
                .predecessor_vote
                .is_none()
        );
    }

    #[test]
    fn linked_fallback_requires_both_slots_and_the_exact_blockhash() {
        let (v, rpc) = sample();
        let parent = json!({"jsonrpc":"2.0","id":41,"result":{"blockhash":rpc["result"]["previousBlockhash"],
            "parentSlot":40,"transactions":[signed(8)]}});
        let probe = |reply: &V| {
            compare(&v, &rpc, |slot| {
                assert_eq!(slot, 41);
                serde_json::to_vec(reply).ok()
            })
        };
        assert_eq!(probe(&parent).predecessor_vote.unwrap().source_slot, 41);
        for (path, bad) in [
            ("/id", json!(40)),
            ("/result/parentSlot", json!(39)),
            (
                "/result/blockhash",
                json!(bs58::encode([8; 32]).into_string()),
            ),
            ("/result/transactions/0/meta/err", json!("failed")),
            (
                "/result/transactions/0/transaction/signatures/0",
                json!(bs58::encode([42; 64]).into_string()),
            ),
            (
                "/result/transactions/0/transaction/message/recentBlockhash",
                json!(bs58::encode([4; 32]).into_string()),
            ),
        ] {
            let mut reply = parent.clone();
            *reply.pointer_mut(path).unwrap() = bad;
            assert!(probe(&reply).predecessor_vote.is_none(), "{path}");
        }
        assert!(compare(&v, &rpc, |_| None).predecessor_vote.is_none());
    }

    #[test]
    fn original_position_receipt_is_unchanged_when_ineligible() {
        let (mut v, rpc) = sample();
        let primary = compare(&v, &rpc, |_| None);
        let raw = serde_json::to_string(&primary).unwrap();
        assert!(!raw.contains("predecessor_vote"));
        let mut malformed = serde_json::to_value(&primary).unwrap();
        malformed["predecessor_vote"] = json!({"unexpected":"ignore"});
        let decoded = serde_json::from_value::<Observation>(malformed).unwrap();
        assert_eq!(raw, serde_json::to_string(&decoded).unwrap());
        assert_eq!(
            raw,
            serde_json::to_string(&serde_json::from_str::<Observation>(&raw).unwrap()).unwrap()
        );
        v["diagnostic"]["worker_execution"]["matched"]["vote"]
            .as_object_mut()
            .unwrap()
            .remove("boundary");
        let old = compare(&v, &rpc, |_| {
            panic!("old workers must not query the parent")
        });
        assert_eq!(raw, serde_json::to_string(&old).unwrap());
    }
}
