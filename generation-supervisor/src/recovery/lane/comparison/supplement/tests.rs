use super::super::{
    boundary::tests::signed_for,
    failure::tests::signed,
    tests::{compare, ready, sample},
};
use super::*;

const TIP: u64 = 232 * crate::planner::SLOTS + 4;

fn vote() -> (V, V) {
    let (mut v, mut rpc) = sample();
    let target = signed_for(TIP, 14, 36, 53);
    let first = target["transaction"]["signatures"][0].as_str().unwrap();
    v["epoch"] = json!(232);
    let m = &mut v["diagnostic"]["execution_mismatch"];
    m["slot"] = json!(TIP + 1);
    m["actual"]["Error"]["InstructionError"]["instruction_index"] = json!(0);
    m["signature_sha256"] = json!(sha(bs58::decode(first).into_vec().unwrap()));
    rpc["id"] = m["slot"].clone();
    rpc["result"]["parentSlot"] = json!(TIP);
    rpc["result"]["transactions"] = json!([signed_for(TIP, 14, 37, 54), target]);
    (v, rpc)
}

fn privileges() -> (V, V) {
    let (mut v, mut rpc) = signed(json!("MissingAccount"), json!("PrivilegeEscalation"));
    v["epoch"] = json!(300);
    let slot = 300 * crate::planner::SLOTS + 7;
    let d = &mut v["diagnostic"];
    d["execution_mismatch"]["slot"] = json!(slot);
    let w = &mut d["worker_execution"]["matched"];
    w["slot"] = json!(slot);
    w["parent_slot"] = json!(slot - 1);
    w["bank_slot"] = json!(slot);
    rpc["id"] = json!(slot);
    rpc["result"]["parentSlot"] = json!(slot - 1);
    let rows = &mut rpc["result"]["transactions"];
    rows[0] = signed_for(slot - 1, 16, 40, 61);
    rows[1]["meta"]["innerInstructions"] = json!([
        {"index":0, "instructions":[]},
        {"index":1, "instructions":[{"programIdIndex":2,"accounts":[1,0,1],"data":"excluded"}]}
    ]);
    (v, rpc)
}

fn observe(v: &V, prior: &V, response: &V) -> Option<Proof> {
    let o = compare(v, prior)?;
    Query::new(&o, &sha(serde_json::to_vec(&o).ok()?), v)?
        .parse(&serde_json::to_vec(response).ok()?)
}

#[test]
fn both_supplements_survive_restart_without_changing_position_or_authority() -> Result<()> {
    let (_root, db, _, _) = engine::review_fixture(None)?;
    for ((v, rpc), field) in [
        (vote(), "signed_vote"),
        (privileges(), "account_privileges"),
    ] {
        ready(&v, &rpc)?.collect(&db, Some(&v))?;
        let site = Site::from_view(&v).unwrap();
        let mut prior = v.clone();
        attach(&db.conn, &mut prior)?;
        let position = &prior["finalized_position"];
        assert!(position.get(field).is_none());
        let q = query(&db.conn, &site, &prior, position)?.unwrap();
        let key = q.key();
        let proof = q.parse(&serde_json::to_vec(&rpc)?).unwrap();
        let raw = serde_json::to_string(&proof)?;
        assert!(!raw.contains("excluded"));
        assert!(
            !raw.contains(
                rpc["result"]["transactions"][1]["transaction"]["signatures"][0]
                    .as_str()
                    .unwrap()
            )
        );
        let handle = thread::spawn(move || Some(Measurement::Supplement(Box::new(proof))));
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
        .collect(&db, Some(&v))?;
        let mut current = v.clone();
        attach(&db.conn, &mut current)?;
        assert_eq!(current["diagnostic"], prior["diagnostic"]);
        let enriched = &current["finalized_position"];
        assert_eq!(enriched["receipt_sha256"], position["receipt_sha256"]);
        assert_eq!(enriched[field]["legacy_signatures_verified"], true);
        assert_eq!(enriched[field]["retry_authorized"], false);
        assert_ne!(marker(&current), marker(&prior));
        if site.epoch == 232 {
            assert_eq!(enriched[field]["last_voted_slot"], TIP);
            assert_eq!(enriched[field]["voted_bank_hash"], hex::encode([14u8; 32]));
            assert_eq!(enriched[field]["matches_distinct_signed_vote"], true);
            assert_eq!(enriched[field]["local_bank_hash_observed"], false);
            assert!(enriched.get("predecessor_vote").is_none());
            assert!(enriched.get("worker_link").is_none());
        } else {
            assert_eq!(enriched[field]["declared_signer_indices"], json!([0, 1]));
            assert_eq!(enriched[field]["declared_writable_indices"], json!([0]));
            assert_eq!(enriched[field]["repeated_indices"], json!([1]));
            assert_eq!(
                enriched[field]["ordered_account_indices"],
                json!(vec![1; 129])
            );
            assert_eq!(
                enriched[field]["rpc_inner_instructions"][0]["account_indices"],
                json!([1, 0, 1])
            );
            assert_eq!(enriched[field]["failing_inner_invocation_known"], false);
        }
        let pin: String = get(&db.conn, &key)?.unwrap();
        assert_eq!(pin, sha(raw));
        let proof = observe(&v, &rpc, &rpc).unwrap();
        proof.commit(&db.conn, &site, &v)?;
        assert_eq!(get::<String>(&db.conn, &key)?, Some(pin.clone()));
        db.conn.execute(
            "UPDATE evidence SET data='{}' WHERE kind=? AND sha=?",
            params![KIND, pin],
        )?;
        let mut broken = v.clone();
        attach(&db.conn, &mut broken)?;
        assert_eq!(broken, prior);
        proof.commit(&db.conn, &site, &v)?;
        assert!(has_pin(&db.conn, &key)?);
        assert!(pinned::<Proof>(&db.conn, site.epoch, KIND, &key)?.is_none());
    }
    Ok(())
}

#[test]
fn signature_must_be_pinned_unique_and_valid_across_the_entire_message() {
    for (v, rpc) in [vote(), privileges()] {
        assert!(observe(&v, &rpc, &rpc).is_some());
        for signature in [V::Null, json!(sha("not the original"))] {
            let mut stale = v.clone();
            stale["diagnostic"]["execution_mismatch"]["signature_sha256"] = signature;
            assert!(observe(&stale, &rpc, &rpc).is_none());
        }
        let mut duplicate = rpc.clone();
        duplicate["result"]["transactions"][0] = rpc["result"]["transactions"][1].clone();
        assert!(observe(&v, &rpc, &duplicate).is_none());
        for (path, value) in [
            (
                "/result/blockhash",
                json!(bs58::encode([5; 32]).into_string()),
            ),
            ("/result/parentSlot", json!(5)),
            ("/result/transactions/1/version", json!(0)),
            (
                "/result/transactions/1/transaction/message/recentBlockhash",
                json!(bs58::encode([15; 32]).into_string()),
            ),
            (
                "/result/transactions/1/transaction/message/header/numReadonlySignedAccounts",
                json!(2),
            ),
            (
                "/result/transactions/1/transaction/signatures/0",
                json!(bs58::encode([18; 64]).into_string()),
            ),
            (
                "/result/transactions/1/meta/err",
                json!({"InstructionError":[0,"InvalidArgument"]}),
            ),
        ] {
            let mut other = rpc.clone();
            *other.pointer_mut(path).unwrap() = value;
            assert!(observe(&v, &rpc, &other).is_none(), "{path}");
        }
    }
}

#[test]
fn only_disjoint_signed_votes_can_compare_and_conflicts_are_unknown() {
    let (v, rpc) = vote();
    let peer = |rows: Vec<V>| {
        let mut reply = rpc.clone();
        reply["result"]["transactions"] = json!(rows);
        let p = observe(&v, &rpc, &reply).unwrap();
        let Fact::Vote { peer, .. } = p.observation else {
            panic!()
        };
        peer
    };
    let target = &rpc["result"]["transactions"][1];
    for row in [
        signed_for(TIP, 14, 36, 61),
        signed_for(TIP, 14, 58, 53),
        signed_for(TIP - 1, 14, 58, 61),
    ] {
        assert!(peer(vec![row, target.clone()]).is_none());
    }
    let other = signed_for(TIP, 88, 58, 61);
    assert_eq!(peer(vec![other.clone(), target.clone()]), Some([88; 32]));
    assert!(peer(vec![other, target.clone(), signed_for(TIP, 14, 59, 62)]).is_none());
}

#[test]
fn unknown_or_unbounded_inner_metadata_never_replaces_signed_privileges() {
    let (v, rpc) = privileges();
    for groups in [
        V::Null,
        json!([]),
        json!([{"index":1,"instructions":[]},{"index":1,"instructions":[]}]),
        json!([{"index":1,"instructions":[{"programIdIndex":2,"accounts":[3]}]}]),
        json!([{"index":1,"instructions":[{"programIdIndex":2,"accounts":vec![0;129]}]}]),
        json!([{"index":1,"instructions":vec![json!({"programIdIndex":1,"accounts":[]});17]}]),
    ] {
        let mut other = rpc.clone();
        other["result"]["transactions"][1]["meta"]["innerInstructions"] = groups;
        let p = observe(&v, &rpc, &other).unwrap();
        let Fact::Privileges(p) = p.observation else {
            panic!()
        };
        assert!(p.rpc_inner.is_none());
        assert_eq!(p.indices, vec![1; 129]);
    }
    let mut different = v.clone();
    different["diagnostic"]["worker_execution"]["matched"]["accounts_sha256"] = json!(sha("wrong"));
    assert!(observe(&different, &rpc, &rpc).is_none());
}

#[test]
fn dormant_for_other_sites_and_never_promotes_a_missing_worker_packet() {
    for (mut v, rpc) in [vote(), privileges()] {
        v["diagnostic"]["worker_execution"] = V::Null;
        assert!(observe(&v, &rpc, &rpc).is_some());
        let original = v["epoch"].clone();
        v["epoch"] = json!(281);
        assert!(observe(&v, &rpc, &rpc).is_none());
        v["epoch"] = original;
        let mut mismatched = v.clone();
        mismatched["diagnostic"]["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"] =
            json!("InvalidArgument");
        assert!(observe(&mismatched, &rpc, &rpc).is_none());
        v["diagnostic"]["execution_mismatch"]["slot"] = json!(127);
        assert!(!candidate(&Site::from_view(&v).unwrap(), &v));
    }
}

#[test]
fn current_site_and_original_digest_are_rechecked_at_commit() -> Result<()> {
    let (_root, db, _, _) = engine::review_fixture(None)?;
    for (v, rpc) in [vote(), privileges()] {
        let site = Site::from_view(&v).unwrap();
        let mut p = observe(&v, &rpc, &rpc).unwrap();
        p.commit(&db.conn, &site, &v)?;
        ready(&v, &rpc)?.collect(&db, Some(&v))?;
        let mut stale = v.clone();
        stale["receipt_sha256"] = json!(sha("later"));
        p.commit(&db.conn, &site, &stale)?;
        p.query.position_sha256 = sha("other position");
        p.commit(&db.conn, &site, &v)?;
        assert!(!has_pin(&db.conn, &p.query.key())?);
    }
    Ok(())
}
