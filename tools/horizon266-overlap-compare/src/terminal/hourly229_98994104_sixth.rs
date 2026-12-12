//! Strict retained229 prefix comparison. This helper is intentionally not a CLI route:
//! a separately qualified Hourly/runtime enrollment must call it with its sealed plan.
use super::*;

const FIRST: u64 = 98_978_469;
const SEAM: u64 = 98_986_209;
const LAST: u64 = 98_994_104;
const OLD_IID: &str = "3e8d70912987480bb7e8efec980faea3";
const OLD_POH_IID: &str = "ca3ecd0de9444ed5bb6e1c6055f443b8";
const OLD_TERMINAL: &str = "70abee6b51b979be8d72df3ed2b02c4821cb2157d3551760e8f65258ff44c4ff";
const OLD_POH: &str = "6353624d10961190d0e2848f29a4513942ca5c8cb9ceabd1e7f8895b69c3dbbb";
const OLD_DRAIN: &str = "76f6cab2be3bebe111401d5f82d0b3cc8a46be5722a1cdf58fd13e7a006c440f";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1";
const NEW_STATE: &str = "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon229-98986209-fourth-causal-private-verification-v1";
const NEW_VERIFY: &str =
    "/var/lib/jetstreamer/horizon229-98994104-bank98989675-private-verification-v1";
const NODE: &str = "74e8bc5758630e50f3500648b4b85530f28837f276e5d043f3edf9b442cef4e5";
const WORKER: &str = "331b03bead9584e86cbd3eea6e56ecdc43a5899636d9e9b25c0bfb438877aea8";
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
        before == (Some(114_826_385_320), Some(114_850_359_924)) && before == after,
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
                == "/var/lib/jetstreamer/horizon229-98994104-bank98989675-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20"
            && hex(next.worker_sha, 64)
            && next.node
                == "/var/lib/jetstreamer/horizon229-98994104-bank98989675-namespace-dec12-v1/jetstreamer-node"
            && prior.bootstrap_accounts == next.bootstrap_accounts
            && prior.bootstrap_block == next.bootstrap_block,
        "retained229 runtime scope"
    );
    ensure!(
        next.terminal_accounts == "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy"
            && next.terminal_block == "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW",
        "retained229 endpoint"
    );
    let plan = plan_ref.read()?;
    ensure!(
        plan["schema"] == "foundation-229-98994104-bank98989675-strict-prefix-plan-v1"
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
                "/var/lib/jetstreamer/horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json"
            )
            && source.sha256 == "8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b",
        "source receipt scope"
    );
    let src = source.read()?;
    ensure!(
        src["schema"] == "foundation-229-98994104-retained-source-candidate-v1"
            && src["source_inputs"]["sha256"]
                == "7e66611b926e36d053b28b693c948902fdbdca044de6b5a032e82150e871d6f8"
            && src["positions"] == 15636
            && src["blocks"] == 14500
            && src["skips"] == 1136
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
            "/var/lib/jetstreamer/horizon229-98994104-bank98989675-parent-build-dec12-v1/verified-drain.json",
        ),
    )?;
    let parent = parent_ref.read()?;
    ensure!(
        parent["schema"] == "foundation-epoch229-retained-98994104-bank98989675-parent-verified-drain-v1"
            && parent["source_revision"] == "2c41352a89e42f26d0ee0a344e36763aa760de70"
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
    completion_gate(&t, &c, &d, &ot, &oc, OLD_IID, 7741, 7200, 541)?;
    ensure!(
        c["verifier_invocation"] == OLD_POH_IID,
        "prior verifier changed"
    );
    completion_gate(&u, &v, &w, &nt, &nc, producer, 15636, 14500, 1136)?;
    ensure!(
        u["launch"] == json!(nr)
            && registration["unit"] == next.unit
            && registration["canonical_epoch_publication_authorized"] == false,
        "next admission binding"
    );
    ensure!(
        c["schema"] == "foundation-epoch229-98986209-independent-private-poh-v1"
            && v["schema"] == "foundation-epoch229-98994104-bank98989675-independent-private-poh-v1",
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
        next.intermediate.len() == 1
            && next.intermediate[0].0 == SEAM
            && next.intermediate[0].1 == message,
        "all ten seam checkpoint fields must be native gates"
    );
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
        before.blocks == 7200
            && after.blocks == 7200
            && before.range == (FIRST..SEAM + 1)
            && after.range == before.range
            && before_manifest.bootstrap == after_manifest.bootstrap,
        "strict complete7741 prefix"
    );
    raw_bounds(
        (before.versions.first_raw, before.versions.next_raw),
        (after.versions.first_raw, after.versions.next_raw),
    )?;
    let digest = normalized::compare("epoch229 retained7741 prefix", &before, &after)?;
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
        json!({"schema":"foundation-229-98994104-bank98989675-strict-prefix-completion-v1","epoch":229,"plan":plan_ref,"source":source,"predecessor":ot,"predecessor_full_poh":oc,"predecessor_drain":od,"successor":nt,"successor_full_poh":nc,"successor_drain":nd,"successor_registration":nr,"successor_invocation":producer,"first_slot":FIRST,"last_slot":SEAM,"positions":7741,"blocks":7200,"skips":541,"raw_write_start":before.versions.first_raw,"raw_write_end_exclusive":before.versions.next_raw,"checkpoint":src["overlap"]["checkpoint"],"normalized_sha256":sha256_hex_string(&digest),"strict_overlap_accepted":true,"normalized_history_accepted":false,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained229_rejects_cursor_translation_and_missing_boundary() {
        let good = (Some(114826385320), Some(114850359924));
        raw_bounds(good, good).unwrap();
        for b in [
            (None, good.1),
            (good.0, None),
            (Some(182940829740), good.1),
            (good.0, Some(114850359925)),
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
        let c = json!({"producer_invocation":OLD_IID,"verifier_invocation":OLD_POH_IID,"terminal":tr,"positions":7741,"blocks":7200,"skipped_slots":541,"full_poh_verified":true,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"launch":{"path":"/l","sha256":"z"},"publication_authorized":false});
        let d = json!({"verifier_invocation":OLD_POH_IID,"completion":cr,"launch":c["launch"],"guarded_producer_closed":true,"pid1_success_cursor":"success","publication_authorized":false});
        completion_gate(&t, &c, &d, &tr, &cr, OLD_IID, 7741, 7200, 541).unwrap();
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
            assert!(completion_gate(&t, &b, &d, &tr, &cr, OLD_IID, 7741, 7200, 541).is_err());
        }
        for (k, val) in [
            ("guarded_producer_closed", json!(false)),
            ("completion", json!({})),
            ("pid1_success_cursor", json!("")),
        ] {
            let mut b = d.clone();
            b[k] = val;
            assert!(completion_gate(&t, &c, &b, &tr, &cr, OLD_IID, 7741, 7200, 541).is_err());
        }
    }
}

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_closure.rs"]
mod fifth_closure;

#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs"]
mod sixth_closure;
