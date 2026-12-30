//! Corroborate different instruction errors at the same signed legacy site.
//! The signature authenticates the message. Only the finalized RPC reports
//! its outcome. Neither result establishes the failing inner invocation.
use super::*;
use ring::signature::{ED25519, UnparsedPublicKey};

pub(super) fn expected(m: &V, instruction: u8) -> Option<InstructionError> {
    hex32(&m["signature_sha256"])?;
    m["entry"].as_u64()?;
    let at_site = |outcome: &V| {
        let error: InstructionError =
            serde_json::from_value(outcome["Error"]["InstructionError"]["error"].clone()).ok()?;
        (outcome == &json!({"Error":{"InstructionError":{"instruction_index":instruction,"error":error}}}))
            .then_some(error)
    };
    let expected = at_site(&m["expected"])?;
    (at_site(&m["actual"])? != expected).then_some(expected)
}

const PACKET: usize = 1232;

fn byte(v: &V) -> Option<u8> {
    v.as_u64()?.try_into().ok()
}

fn decode<const N: usize>(v: &V) -> Option<[u8; N]> {
    let text = v.as_str()?;
    let mut bytes = [0; N];
    (text.len() <= 2 * N && bs58::decode(text).onto(&mut bytes[..]).ok()? == N).then_some(bytes)
}

// Canonical ShortU16. A transaction fitting a packet cannot need a third byte.
fn count(out: &mut Vec<u8>, n: usize) -> Option<()> {
    if n > PACKET || out.len() > PACKET {
        return None;
    }
    if n >= 128 {
        out.push(n as u8 | 0x80);
        out.push((n >> 7) as u8);
    } else {
        out.push(n as u8);
    }
    Some(())
}

pub(super) fn verify(row: &V, instruction: u8, error: &InstructionError) -> Option<String> {
    let expected = json!({"InstructionError":[instruction,error]});
    let meta = &row["meta"];
    if row["version"] != "legacy"
        || meta["err"] != expected
        || meta
            .get("status")
            .is_some_and(|s| s != &json!({"Err":expected}))
    {
        return None;
    }
    verified_message(row, instruction)
}

pub(super) fn verified_message(row: &V, instruction: u8) -> Option<String> {
    if row["version"] != "legacy" {
        return None;
    }
    let tx = &row["transaction"];
    let msg = &tx["message"];
    let keys = msg["accountKeys"].as_array()?;
    let signatures = tx["signatures"].as_array()?;
    let header = &msg["header"];
    let n = byte(&header["numRequiredSignatures"])?;
    let ro = byte(&header["numReadonlySignedAccounts"])?;
    let unsigned = byte(&header["numReadonlyUnsignedAccounts"])?;
    let instructions = msg["instructions"].as_array()?;
    if signatures.len() != usize::from(n)
        || ro >= n
        || usize::from(n) + usize::from(unsigned) > keys.len()
        || keys.len() > PACKET / 32
        || msg.get("addressTableLookups").is_some_and(|v| !v.is_null())
        || usize::from(instruction) >= instructions.len()
    {
        return None;
    }
    let mut bytes = vec![n, ro, unsigned];
    count(&mut bytes, keys.len())?;
    for key in keys {
        bytes.extend(decode::<32>(key)?);
    }
    bytes.extend(decode::<32>(&msg["recentBlockhash"])?);
    count(&mut bytes, instructions.len())?;
    let index = |v: &V| {
        let i = byte(v)?;
        (usize::from(i) < keys.len()).then_some(i)
    };
    for ix in instructions {
        let program = index(&ix["programIdIndex"])?;
        if program == 0 {
            return None;
        }
        bytes.push(program);
        let accounts = ix["accounts"].as_array()?;
        count(&mut bytes, accounts.len())?;
        for account in accounts {
            bytes.push(index(account)?);
        }
        let encoded = ix["data"].as_str()?;
        if encoded.len() > PACKET * 2 {
            return None;
        }
        let mut data = [0; PACKET];
        let used = bs58::decode(encoded).onto(&mut data[..]).ok()?;
        count(&mut bytes, used)?;
        bytes.extend(&data[..used]);
        if bytes.len() + 1 + 64 * signatures.len() > PACKET {
            return None;
        }
    }
    for (key, signature) in keys.iter().zip(signatures) {
        UnparsedPublicKey::new(&ED25519, decode::<32>(key)?)
            .verify(&bytes, &decode::<64>(signature)?)
            .ok()?;
    }
    Some(sha(&bytes))
}

#[cfg(test)]
pub(super) mod tests {
    use super::super::tests::{compare, ready, sample};
    use super::*;
    use ring::signature::{Ed25519KeyPair, KeyPair};

    pub(in super::super) fn signed(expected: V, actual: V) -> (V, V) {
        let (mut view, mut rpc) = sample();
        let a = Ed25519KeyPair::from_seed_unchecked(&[71; 32]).unwrap();
        let b = Ed25519KeyPair::from_seed_unchecked(&[72; 32]).unwrap();
        let program = [73; 32];
        let public = [
            a.public_key().as_ref(),
            b.public_key().as_ref(),
            &program[..],
        ];
        let mut raw = vec![2, 1, 1, 3];
        for key in public {
            raw.extend(key);
        }
        raw.extend([74; 32]);
        // Two independent short-vector lengths over 127 and repeated accounts.
        raw.extend([2, 2, 0, 0, 2, 129, 1]);
        raw.extend([1; 129]);
        raw.extend([128, 1]);
        raw.extend([75; 128]);
        let signature = a.sign(&raw);
        let digest = sha(signature.as_ref());
        let accounts = sha([1u8]
            .into_iter()
            .chain(b.public_key().as_ref().iter().copied())
            .cycle()
            .take(129 * 33)
            .collect::<Vec<_>>());
        let d = &mut view["diagnostic"];
        let m = &mut d["execution_mismatch"];
        m["signature_sha256"] = json!(digest);
        let outcome =
            |error: &V| json!({"Error":{"InstructionError":{"instruction_index":1,"error":error}}});
        m["expected"] = outcome(&expected);
        m["actual"] = outcome(&actual);
        d["worker_execution"] = json!({"matched":{
            "slot":127008001,"entry":3,"bank_slot":127008001,"parent_slot":127008000,
            "instruction_index":1,"signature_sha256":digest,"error":actual,
            "instruction_data_sha256":sha([75;128]),"program_id":hex::encode(program),"accounts_sha256":accounts
        }});
        let enc = |data: &[u8]| bs58::encode(data).into_string();
        let err = json!({"InstructionError":[1,expected]});
        rpc["result"]["transactions"][1] = json!({"version":"legacy",
            "meta":{"err":err,"status":{"Err":err},"logMessages":["excluded"]},
            "transaction":{
                "signatures":[enc(signature.as_ref()),enc(b.sign(&raw).as_ref())],
                "message":{
                    "header":{"numRequiredSignatures":2,"numReadonlySignedAccounts":1,"numReadonlyUnsignedAccounts":1},
                    "accountKeys":public.map(enc),"recentBlockhash":enc(&[74;32]),
                    "instructions":[{"programIdIndex":2,"accounts":[],"data":""},
                        {"programIdIndex":2,"accounts":vec![1;129],"data":enc(&[75;128])}]
                }
            }
        });
        (view, rpc)
    }

    #[test]
    fn finalized_failure_is_an_observation_only() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let (mut v, rpc) = signed(json!("MissingAccount"), json!("PrivilegeEscalation"));
        v["epoch"] = json!(n);
        v["ticket"] = json!(id);
        let version = db.epoch(n)?.version;
        let mut proof = v.clone();
        ready(&v, &rpc)?.collect(&db, Some(&v))?;
        attach(&db.conn, &mut proof)?;
        let position = &proof["finalized_position"];
        assert_eq!(position["chain_success"], false);
        assert_eq!(
            position["chain_error"],
            json!({"InstructionError":[1,"MissingAccount"]})
        );
        assert_eq!(position["signature_matched"], true);
        assert_eq!(position["legacy_signatures_verified"], true);
        assert_eq!(position["retry_authorized"], false);
        assert!(position.get("loader").is_none());
        assert!(position.get("predecessor_vote").is_none());
        let comparison = &position["instruction_comparison"];
        for k in [
            "matches_worker_program",
            "matches_worker_data",
            "matches_worker_accounts",
        ] {
            assert_eq!(comparison[k], true);
        }
        assert_eq!(proof["diagnostic"], v["diagnostic"]);
        assert_eq!(db.epoch(n)?.version, version);
        let raw = serde_json::to_string(&compare(&v, &rpc).unwrap())?;
        assert!(!raw.contains("excluded"));
        assert!(
            !raw.contains(
                rpc["result"]["transactions"][1]["transaction"]["signatures"][0]
                    .as_str()
                    .unwrap()
            )
        );
        for field in ["accounts_sha256", "program_id", "instruction_data_sha256"] {
            let mut other = v.clone();
            other["diagnostic"]["worker_execution"]["matched"][field] = json!(sha("wrong"));
            attach(&db.conn, &mut other)?;
            assert!(
                other["finalized_position"]["instruction_comparison"]
                    .as_object()
                    .unwrap()
                    .values()
                    .any(|v| v == false)
            );
        }
        let mut changed = v.clone();
        changed["diagnostic"]["execution_mismatch"]["expected"]["Error"]["InstructionError"]["error"] =
            json!("InvalidArgument");
        attach(&db.conn, &mut changed)?;
        assert!(changed.get("finalized_position").is_none());
        let mut probes = Probes::default();
        probes.start(&db.conn, &proof)?;
        assert!(probes.pending.is_none());
        Ok(())
    }

    #[test]
    fn reject_different_status_site_or_any_unsigned_instruction() {
        let (v, rpc) = signed(json!("MissingAccount"), json!("PrivilegeEscalation"));
        assert!(compare(&v, &rpc).is_some());
        for (path, value) in [
            ("/meta/err", V::Null),
            (
                "/meta/err",
                json!({"InstructionError":[1,"MissingAccount"],"logs":"untrusted"}),
            ),
            ("/meta/err/InstructionError/0", json!(0)),
            ("/meta/err/InstructionError/1", json!("PrivilegeEscalation")),
            ("/meta/status", json!({"Ok":null})),
            ("/version", json!(0)),
            (
                "/transaction/signatures/1",
                json!(bs58::encode([88; 64]).into_string()),
            ),
            ("/transaction/message/instructions/0/data", json!("1")),
            (
                "/transaction/message/instructions/1/programIdIndex",
                json!(1),
            ),
            ("/transaction/message/instructions/1/accounts/0", json!(0)),
            (
                "/transaction/message/instructions/1/data",
                json!("1".repeat(PACKET + 1)),
            ),
            (
                "/transaction/message/header/numRequiredSignatures",
                json!(1),
            ),
            (
                "/transaction/message/accountKeys/2",
                json!(bs58::encode([81; 32]).into_string()),
            ),
        ] {
            let mut edited = rpc.clone();
            *edited["result"]["transactions"][1]
                .pointer_mut(path)
                .unwrap() = value;
            assert!(compare(&v, &edited).is_none(), "{path}");
        }
        for (path, value) in [
            ("/signature_sha256", V::Null),
            ("/signature_sha256", json!(sha("unrelated"))),
            ("/entry", V::Null),
            ("/transaction", json!(0)),
            (
                "/actual/Error/InstructionError/error",
                json!("MissingAccount"),
            ),
            (
                "/expected/Error/InstructionError/error",
                json!({"MissingAccount":null}),
            ),
            (
                "/expected/Error/InstructionError/instruction_index",
                json!(0),
            ),
            (
                "/actual/Error/InstructionError/error",
                json!("unrecognized"),
            ),
        ] {
            let mut edited = v.clone();
            *edited["diagnostic"]["execution_mismatch"]
                .pointer_mut(path)
                .unwrap() = value;
            assert!(compare(&edited, &rpc).is_none(), "{path}");
        }
    }

    #[test]
    fn chain_failure_never_counts_as_a_successful_vm_call() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let (mut v, rpc) = signed(
            json!({"Custom":4294967295_u32}),
            json!("ProgramFailedToComplete"),
        );
        v["epoch"] = json!(n);
        v["ticket"] = json!(id);
        ready(&v, &rpc)?.collect(&db, Some(&v))?;
        assert!(!confirmed_vm_call(&db.conn, &v)?);
        assert!(!confirmed_deploy(&db.conn, &v)?);
        assert!(!confirmed_ed25519(&db.conn, &v)?);
        attach(&db.conn, &mut v)?;
        assert_eq!(v["finalized_position"]["chain_success"], false);
        Ok(())
    }
}
