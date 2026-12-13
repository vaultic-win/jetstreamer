//! Strict retained229 prefix comparison. This helper is intentionally not a CLI route:
//! a separately qualified Hourly/runtime enrollment must call it with its sealed plan.
use super::*;

const FIRST: u64 = 98_978_469;
const SEAM: u64 = 98_994_104;
const LAST: u64 = 99_001_853;
const OLD_IID: &str = "4e443ceac5174d4c891b2501ceae5f84";
const OLD_POH_IID: &str = "108ccdc5787343da9f968ada1337cbb8";
const OLD_TERMINAL: &str = "ed3a41713e4633fd2e50f35352c9422870d8bb287944d7456179fac7475d58d4";
const OLD_POH: &str = "93043b2030c6ccc670f21ac74a304b3598bbbe2df7de8a3f92dcf181b37d974b";
const OLD_DRAIN: &str = "f8ca3c1c459f52c2317d327f615c0a71ccfc019c48341c16914e59e8d95b24a4";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1";
const NEW_STATE: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon229-98994104-bank98989675-private-verification-v1";
const NEW_VERIFY: &str =
    "/var/lib/jetstreamer/horizon229-99001853-retained-private-verification-v1";
const NODE: &str = "e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27";
const WORKER: &str = "ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f";
const FIELDS: [&str; 10] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
    "next_write_version",
    "write_count",
];

fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn exact_checkpoint(a: &Value, b: &Value) -> Result<()> {
    for key in FIELDS {
        ensure!(
            !a[key].is_null() && !b[key].is_null() && a[key] == b[key],
            "229 checkpoint differs: {key}"
        );
    }
    Ok(())
}
fn raw_bounds(before: (Option<u64>, Option<u64>), after: (Option<u64>, Option<u64>)) -> Result<()> {
    ensure!(
        before == (Some(114_826_385_320), Some(114_874_997_569)) && before == after,
        "229 prefix raw write cursors differ"
    );
    Ok(())
}
fn completion_gate(
    t: &Value,
    c: &Value,
    d: &Value,
    terminal: &Reference,
    completion: &Reference,
    producer: &str,
    positions: u64,
    blocks: u64,
    skips: u64,
) -> Result<()> {
    ensure!(
        iid(&json!(producer))
            && t["invocation_id"] == producer
            && c["producer_invocation"] == producer,
        "229 producer identity"
    );
    ensure!(
        iid(&c["verifier_invocation"]) && d["verifier_invocation"] == c["verifier_invocation"],
        "229 verifier identity"
    );
    ensure!(
        t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0",
        "229 terminal not successfully closed"
    );
    ensure!(
        c["terminal"] == json!(terminal)
            && d["completion"] == json!(completion)
            && d["launch"] == c["launch"]
            && c["launch"].is_object(),
        "229 verifier receipt cross-binding"
    );
    ensure!(
        c["positions"] == positions
            && c["blocks"] == blocks
            && c["skipped_slots"] == skips
            && c["full_poh_verified"] == true
            && c["archive"] == t["private_output"]["archive"]
            && c["manifest"] == t["private_output"]["manifest"]
            && c["archive"].is_object()
            && c["manifest"].is_object(),
        "229 complete independent PoH required"
    );
    ensure!(
        d["guarded_producer_closed"] == true
            && d["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| !s.is_empty())
            && [t, c, d]
                .iter()
                .all(|r| r["publication_authorized"] == false),
        "229 physical drain/private scope"
    );
    Ok(())
}
fn referenced(v: &Value, expected: &Path) -> Result<Reference> {
    let r: Reference = serde_json::from_value(v.clone())?;
    ensure!(
        r.path == expected && hex(&r.sha256, 64),
        "foreign retained229 reference"
    );
    Ok(r)
}

/// Future caller must bind this plan's digest in its admission, preserving both immutable archives.
/// No checkpoint bypass, cursor translation, account-history exception or public sidecar is accepted.
pub(super) fn compare(prior: &Hourly, next: &Hourly, plan_ref: &Reference) -> Result<Value> {
    require_root()?;
    ensure!(
        prior.state == OLD_STATE
            && next.state == NEW_STATE
            && prior.epoch == 229
            && next.epoch == 229
            && prior.bootstrap == FIRST - 1
            && next.bootstrap == prior.bootstrap
            && prior.first_record == FIRST
            && next.first_record == FIRST
            && prior.last == SEAM
            && next.last == LAST
            && prior.worker_sha == WORKER
            && next.worker
                == "/var/lib/jetstreamer/horizon229-99001853-retained-worker-build-dec12-v2/handback/jetstreamer-historical-worker-v1-6-20"
            && hex(next.worker_sha, 64)
            && next.node
                == "/var/lib/jetstreamer/horizon229-99001853-retained-namespace-dec13-v1/jetstreamer-node"
            && prior.bootstrap_accounts == next.bootstrap_accounts
            && prior.bootstrap_block == next.bootstrap_block,
        "retained229 runtime scope"
    );
    ensure!(
        next.terminal_accounts == "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz"
            && next.terminal_block == "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh",
        "retained229 endpoint"
    );
    let plan = plan_ref.read()?;
    ensure!(
        plan["schema"] == "foundation-229-99001853-retained-strict-prefix-plan-v1"
            && plan["epoch"] == 229
            && plan["strict_overlap_required"] == true
            && plan["history_exception_allowed"] == false
            && plan["publication_authorized"] == false,
        "retained229 strict plan"
    );
    let source: Reference = serde_json::from_value(plan["source"].clone())?;
    ensure!(
        source.path
            == Path::new(
                "/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1/output/source-candidate.json"
            )
            && source.sha256 == "2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94",
        "source receipt scope"
    );
    let src = source.read()?;
    ensure!(
        src["schema"] == "foundation-229-99001853-retained-source-candidate-v1"
            && src["source_inputs"]["sha256"]
                == "bc6ace5cfa572fce3dc380b34eda0140058a9f24a0b0fda915d0303f45e0251b"
            && src["positions"] == 23385
            && src["blocks"] == 21800
            && src["skips"] == 1585
            && src["prior_parent"]["sha256"] == NODE
            && src["prior_worker"]["sha256"] == WORKER,
        "source proof"
    );
    let ot = Reference::new(Path::new(OLD_STATE).join("terminal.json"), OLD_TERMINAL);
    let oc = Reference::new(Path::new(OLD_VERIFY).join("completion.json"), OLD_POH);
    let od = Reference::new(Path::new(OLD_VERIFY).join("verified-drain.json"), OLD_DRAIN);
    ensure!(
        src["closed_predecessor"]["terminal"] == json!(ot)
            && src["closed_predecessor"]["completion"] == json!(oc)
            && src["closed_predecessor"]["drain"] == json!(od),
        "source predecessor binding"
    );
    let nt = referenced(
        &plan["terminal"],
        &Path::new(NEW_STATE).join("terminal.json"),
    )?;
    let nc = referenced(
        &plan["completion"],
        &Path::new(NEW_VERIFY).join("completion.json"),
    )?;
    let nd = referenced(
        &plan["drain"],
        &Path::new(NEW_VERIFY).join("verified-drain.json"),
    )?;
    let nr = referenced(
        &plan["registration"],
        &Path::new(NEW_STATE).join("cadence-registration.json"),
    )?;
    let (t, c, d) = (ot.read()?, oc.read()?, od.read()?);
    let (u, v, w) = (nt.read()?, nc.read()?, nd.read()?);
    let registration = nr.read()?;
    let profile_ref = Reference::new(Path::new(NEW_STATE).join("profile.json"), next.profile_sha);
    let profile = profile_ref.read()?;
    let parent_ref = referenced(
        &profile["compiler_drain"],
        Path::new(
            "/var/lib/jetstreamer/horizon229-99001853-retained-parent-build-dec12-v2/verified-drain.json",
        ),
    )?;
    let parent = parent_ref.read()?;
    ensure!(
        parent["schema"] == "foundation-epoch229-retained-99001853-parent-verified-drain-v1"
            && parent["source_revision"] == "020072ed000f238993ace34744ea21f4d6ef6195"
            && iid(&parent["invocation"])
            && parent["cgroup_drained"] == true
            && parent["mount_drained"] == true
            && parent["worker"] == profile["worker"]
            && profile["worker"]["sha256"] == next.worker_sha
            && parent["parent"]["sha256"] == profile["node"]["sha256"]
            && profile["node"]["path"] == next.node
            && profile["strict_overlap_required"] == src["overlap"],
        "actual successor runtime"
    );
    let producer = string(&registration, "invocation_id")?;
    completion_gate(&t, &c, &d, &ot, &oc, OLD_IID, 15636, 14500, 1136)?;
    ensure!(
        c["verifier_invocation"] == OLD_POH_IID,
        "prior verifier changed"
    );
    completion_gate(&u, &v, &w, &nt, &nc, producer, 23385, 21800, 1585)?;
    ensure!(
        u["launch"] == json!(nr)
            && registration["unit"] == next.unit
            && registration["canonical_epoch_publication_authorized"] == false,
        "next admission binding"
    );
    ensure!(
        c["schema"] == "foundation-epoch229-98994104-bank98989675-independent-private-poh-v1"
            && v["schema"] == "foundation-epoch229-99001853-retained-independent-private-poh-v1",
        "exact verifier schemas"
    );
    let old_launch = referenced(&c["launch"], &Path::new(OLD_VERIFY).join("launch.json"))?;
    let new_launch = referenced(&v["launch"], &Path::new(NEW_VERIFY).join("launch.json"))?;
    let old_launched = old_launch.read()?;
    let new_launched = new_launch.read()?;
    ensure!(
        old_launched["terminal"] == json!(ot)
            && old_launched["owner"]["InvocationID"] == c["verifier_invocation"]
            && new_launched["terminal"] == json!(nt)
            && new_launched["owner"]["InvocationID"] == v["verifier_invocation"],
        "actual PoH launches"
    );
    ensure!(
        t["private_output"]["archive"] == src["closed_predecessor"]["archive"]
            && t["private_output"]["manifest"] == src["closed_predecessor"]["manifest"],
        "closed source archive custody"
    );
    for row in [&t, &u] {
        let proof = &row["private_output"]["causal_229_evidence"];
        for key in [
            "archive_witnesses",
            "banks",
            "stock_after_one_leaf_reinsertion",
            "later_causal_discriminator",
            "third_causal_discriminator",
            "fourth_causal_discriminator",
        ] {
            ensure!(!proof[key].is_null(), "missing original causal proof {key}");
        }
    }
    fifth_closure::check(&t["private_output"]["causal_229_evidence"], OLD_IID, prior.worker_sha)?;
    sixth_closure::check(&t["private_output"]["causal_229_evidence"], OLD_IID, prior.worker_sha)?;
    fifth_closure::check(&u["private_output"]["causal_229_evidence"], string(&u, "invocation_id")?, next.worker_sha)?;
    sixth_closure::check(&u["private_output"]["causal_229_evidence"], string(&u, "invocation_id")?, next.worker_sha)?;
    let old_input = open_hourly_overlap(prior, &t["private_output"])?;
    let new_input = open_hourly_overlap(next, &u["private_output"])?;
    exact_checkpoint(
        &json!(old_input.manifest.bootstrap),
        &t["private_output"]["bootstrap_checkpoint"],
    )?;
    exact_checkpoint(
        &json!(new_input.manifest.bootstrap),
        &t["private_output"]["bootstrap_checkpoint"],
    )?;
    exact_checkpoint(
        &json!(old_input.manifest.terminal),
        &src["overlap"]["checkpoint"],
    )?;
    let seam: SegmentCheckpointSummary =
        serde_json::from_value(src["overlap"]["checkpoint"].clone())?;
    let message = checkpoint_message(&seam);
    ensure!(
        next.intermediate.len() == 2
            && prior.intermediate.len() == 1
            && prior.intermediate[0] == next.intermediate[0]
            && next.intermediate[0].0 == 98_986_209
            && next.intermediate[1].0 == SEAM
            && next.intermediate[1].1 == message,
        "all ten seam checkpoint fields must be native gates"
    );
    let early: SegmentCheckpointSummary = serde_json::from_value(profile["retained_checkpoints"][0].clone())?;
    ensure!(next.intermediate[0].1 == checkpoint_message(&early), "original checkpoint changed");
    exact_checkpoint(&profile["retained_checkpoints"][1], &src["overlap"]["checkpoint"])?;
    for (scope, row, input) in [(prior, &t, &old_input), (next, &u, &new_input)] {
        ensure!(
            row["schema"] == scope.terminal_schema
                && row["epoch"] == 229
                && row["unit"] == scope.unit
                && row["first_recorded_slot"] == FIRST
                && row["last_slot"] == scope.last
                && row["recorded_positions"] == scope.last - FIRST + 1
                && row["private_output"]["native_manifest_complete_verified"] == true,
            "native terminal scope"
        );
        let captured: UnitState = serde_json::from_value(row["producer"].clone())?;
        let invocation = string(row, "invocation_id")?;
        let pid = u32::try_from(row["producer_pid"].as_u64().context("producer PID")?)?;
        ensure!(
            row["producer"]["InvocationID"] == invocation
                && row["producer"]["ExecMainPID"] == pid.to_string(),
            "captured producer"
        );
        let actor = exit::Producer {
            unit: scope.unit,
            invocation,
            pid,
            node: Path::new(scope.node),
        };
        check_native_events(
            scope,
            row["private_output"]["native_events"]
                .as_array()
                .context("native events")?,
            &actor,
            string(row, "boot_id")?,
            &captured,
            &input.manifest,
            &input.manifest_path,
        )?;
    }
    // Both decoders select FIRST..=SEAM. Successor LAST belongs only to its envelope.
    // Passing next as the prefix window here would incorrectly include the disjoint new segment.
    let (before, before_manifest) =
        capture_bound_hourly_overlap(prior, prior, prior.bootstrap_block, old_input, None)?;
    let (after, after_manifest) =
        capture_bound_hourly_overlap(next, prior, prior.bootstrap_block, new_input, None)?;
    ensure!(
        before.blocks == 14500
            && after.blocks == 14500
            && before.range == (FIRST..SEAM + 1)
            && after.range == before.range
            && before_manifest.bootstrap == after_manifest.bootstrap,
        "strict complete15636 prefix"
    );
    raw_bounds(
        (before.versions.first_raw, before.versions.next_raw),
        (after.versions.first_raw, after.versions.next_raw),
    )?;
    let digest = normalized::compare("epoch229 retained15636 prefix", &before, &after)?;
    // Rebind small evidence after both full archive scans; source payload identities are checked by captures.
    for (r, value) in [
        (&ot, &t),
        (&oc, &c),
        (&od, &d),
        (&nt, &u),
        (&nc, &v),
        (&nd, &w),
        (&nr, &registration),
        (&source, &src),
        (&old_launch, &old_launched),
        (&new_launch, &new_launched),
        (&profile_ref, &profile),
        (&parent_ref, &parent),
        (plan_ref, &plan),
    ] {
        ensure!(
            r.read()? == *value,
            "receipt changed during strict comparison"
        );
    }
    Ok(
        json!({"schema":"foundation-229-99001853-retained-strict-prefix-completion-v1","epoch":229,"plan":plan_ref,"source":source,"predecessor":ot,"predecessor_full_poh":oc,"predecessor_drain":od,"successor":nt,"successor_full_poh":nc,"successor_drain":nd,"successor_registration":nr,"successor_invocation":producer,"first_slot":FIRST,"last_slot":SEAM,"positions":15636,"blocks":14500,"skips":1136,"raw_write_start":before.versions.first_raw,"raw_write_end_exclusive":before.versions.next_raw,"checkpoint":src["overlap"]["checkpoint"],"normalized_sha256":sha256_hex_string(&digest),"strict_overlap_accepted":true,"normalized_history_accepted":false,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained229_rejects_cursor_translation_and_missing_boundary() {
        let good = (Some(114826385320), Some(114874997569));
        raw_bounds(good, good).unwrap();
        for b in [
            (None, good.1),
            (good.0, None),
            (Some(182940829740), good.1),
            (good.0, Some(114874997570)),
        ] {
            assert!(raw_bounds(good, b).is_err());
            assert!(raw_bounds(b, b).is_err());
        }
    }
    #[test]
    fn retained229_rejects_missing_or_changed_checkpoint_fields() {
        let v = json!({"slot":SEAM,"bank_hash":"b","accounts_hash":"a","last_blockhash":"l","capitalization":1,"transaction_count":2,"tick_height":3,"slot_complete":true,"next_write_version":4,"write_count":5});
        exact_checkpoint(&v, &v).unwrap();
        for k in FIELDS {
            let mut b = v.clone();
            b.as_object_mut().unwrap().remove(k);
            assert!(exact_checkpoint(&b, &v).is_err());
            b[k] = json!("changed");
            assert!(exact_checkpoint(&b, &v).is_err());
        }
    }
    #[test]
    fn retained229_rejects_partial_poh_foreign_invocation_or_unclosed_output() {
        let tr = Reference::new("/t", "a");
        let cr = Reference::new("/c", "b");
        let t = json!({"invocation_id":OLD_IID,"state":"checkpoint-verified","producer_drained":true,"guard_drained":true,"producer":{"Result":"success","ExecMainStatus":"0"},"private_output":{"archive":{"sha256":"x"},"manifest":{"sha256":"y"}},"publication_authorized":false});
        let c = json!({"producer_invocation":OLD_IID,"verifier_invocation":OLD_POH_IID,"terminal":tr,"positions":15636,"blocks":14500,"skipped_slots":1136,"full_poh_verified":true,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"launch":{"path":"/l","sha256":"z"},"publication_authorized":false});
        let d = json!({"verifier_invocation":OLD_POH_IID,"completion":cr,"launch":c["launch"],"guarded_producer_closed":true,"pid1_success_cursor":"success","publication_authorized":false});
        completion_gate(&t, &c, &d, &tr, &cr, OLD_IID, 15636, 14500, 1136).unwrap();
        for (k, val) in [
            ("positions", json!(6769)),
            ("blocks", json!(6299)),
            ("skipped_slots", json!(471)),
            ("full_poh_verified", json!(false)),
            ("verifier_invocation", Value::Null),
            ("producer_invocation", json!(OLD_POH_IID)),
            ("manifest", json!({})),
        ] {
            let mut b = c.clone();
            b[k] = val;
            assert!(completion_gate(&t, &b, &d, &tr, &cr, OLD_IID, 15636, 14500, 1136).is_err());
        }
        for (k, val) in [
            ("guarded_producer_closed", json!(false)),
            ("completion", json!({})),
            ("pid1_success_cursor", json!("")),
        ] {
            let mut b = d.clone();
            b[k] = val;
            assert!(completion_gate(&t, &c, &b, &tr, &cr, OLD_IID, 15636, 14500, 1136).is_err());
        }
    }
}

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_closure.rs"]
mod fifth_closure;

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs"]
mod sixth_closure;
