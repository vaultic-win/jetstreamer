//! Strict retained264 prefix comparison. This helper is intentionally not a CLI route:
//! a separately qualified Hourly/runtime enrollment must call it with its sealed plan.
use super::*;

const FIRST: u64 = 114_128_537;
const SEAM: u64 = 114_135_306;
const LAST: u64 = 114_141_852;
const OLD_IID: &str = "d0e62b8e4f134aa8bed8fe99b4ca70af";
const OLD_POH_IID: &str = "2f6bd3019e7b4be6b687dc9384fc6d14";
const OLD_TERMINAL: &str = "b3eb2f08394cca24796c233f348e3dac25ce916f7e802474c47858c3bcc84128";
const OLD_POH: &str = "831730b0b5082f757c62fa4d652936eeedc2a86f2211d877f4222016110fb6f8";
const OLD_DRAIN: &str = "72aba5628f65c4701c8fa23e01f39aa1baa19ad07d5553a45ce3dc2439d9776a";
const OLD_STATE: &str = "/var/lib/jetstreamer/horizon264-114135306-standalone-disk-v1";
const NEW_STATE: &str = "/var/lib/jetstreamer/horizon264-114141852-retained-disk-v1";
const OLD_VERIFY: &str =
    "/var/lib/jetstreamer/horizon264-114135306-standalone-private-verification-v1";
const NEW_VERIFY: &str =
    "/var/lib/jetstreamer/horizon264-114141852-retained-private-verification-v1";
const NODE: &str = "4e33c2fc4564f08eed5631211527dc6de02ffc492e225806a5df3680df43eef0";
const WORKER: &str = "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486";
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
            "264 checkpoint differs: {key}"
        );
    }
    Ok(())
}
fn raw_bounds(before: (Option<u64>, Option<u64>), after: (Option<u64>, Option<u64>)) -> Result<()> {
    ensure!(
        before == (Some(182_944_945_730), Some(182_977_348_015)) && before == after,
        "264 prefix raw write cursors differ"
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
        "264 producer identity"
    );
    ensure!(
        iid(&c["verifier_invocation"]) && d["verifier_invocation"] == c["verifier_invocation"],
        "264 verifier identity"
    );
    ensure!(
        t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0",
        "264 terminal not successfully closed"
    );
    ensure!(
        c["terminal"] == json!(terminal)
            && d["completion"] == json!(completion)
            && d["launch"] == c["launch"]
            && c["launch"].is_object(),
        "264 verifier receipt cross-binding"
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
        "264 complete independent PoH required"
    );
    ensure!(
        d["guarded_producer_closed"] == true
            && d["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| !s.is_empty())
            && [t, c, d]
                .iter()
                .all(|r| r["publication_authorized"] == false),
        "264 physical drain/private scope"
    );
    Ok(())
}
fn referenced(v: &Value, expected: &Path) -> Result<Reference> {
    let r: Reference = serde_json::from_value(v.clone())?;
    ensure!(
        r.path == expected && hex(&r.sha256, 64),
        "foreign retained264 reference"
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
            && prior.epoch == 264
            && next.epoch == 264
            && prior.bootstrap == FIRST - 1
            && next.bootstrap == prior.bootstrap
            && prior.first_record == FIRST
            && next.first_record == FIRST
            && prior.last == SEAM
            && next.last == LAST
            && prior.worker_sha == WORKER
            && next.worker_sha == WORKER
            && prior.node == next.node
            && prior.bootstrap_accounts == next.bootstrap_accounts
            && prior.bootstrap_block == next.bootstrap_block,
        "retained264 runtime scope"
    );
    ensure!(
        next.terminal_accounts == "LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd"
            && next.terminal_block == "A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM",
        "retained264 endpoint"
    );
    let plan = plan_ref.read()?;
    ensure!(
        plan["schema"] == "foundation-264-114141852-strict-prefix-plan-v1"
            && plan["epoch"] == 264
            && plan["strict_overlap_required"] == true
            && plan["history_exception_allowed"] == false
            && plan["publication_authorized"] == false,
        "retained264 strict plan"
    );
    let source: Reference = serde_json::from_value(plan["source"].clone())?;
    let src = source.read()?;
    ensure!(
        src["schema"] == "foundation-264-114141852-retained-source-candidate-v1"
            && src["source_inputs"]["sha256"]
                == "f87b565ef7953b3102f7b9eaad7ecedb5ced6aa0c568cf37219cd3ea6cfe2d86"
            && src["positions"] == 13316
            && src["blocks"] == 12600
            && src["skips"] == 716
            && src["prior_node"]["sha256"] == NODE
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
    let producer = string(&registration, "invocation_id")?;
    completion_gate(&t, &c, &d, &ot, &oc, OLD_IID, 6770, 6300, 470)?;
    ensure!(
        c["verifier_invocation"] == OLD_POH_IID,
        "prior verifier changed"
    );
    completion_gate(&u, &v, &w, &nt, &nc, producer, 13316, 12600, 716)?;
    ensure!(
        u["launch"] == json!(nr)
            && registration["unit"] == next.unit
            && registration["canonical_epoch_publication_authorized"] == false,
        "next admission binding"
    );
    ensure!(
        c["schema"] == "foundation-epoch264-114135306-independent-private-poh-v1"
            && v["schema"] == "foundation-epoch264-114141852-independent-private-poh-v1",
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
    let old_input = open_hourly_overlap(prior, &t["private_output"])?;
    let new_input = open_hourly_overlap(next, &u["private_output"])?;
    exact_checkpoint(
        &json!(old_input.manifest.bootstrap),
        &src["bootstrap_checkpoint"],
    )?;
    exact_checkpoint(
        &json!(new_input.manifest.bootstrap),
        &src["bootstrap_checkpoint"],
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
                && row["epoch"] == 264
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
        before.blocks == 6300
            && after.blocks == 6300
            && before.range == (FIRST..SEAM + 1)
            && after.range == before.range
            && before_manifest.bootstrap == after_manifest.bootstrap,
        "strict complete6770 prefix"
    );
    raw_bounds(
        (before.versions.first_raw, before.versions.next_raw),
        (after.versions.first_raw, after.versions.next_raw),
    )?;
    let digest = normalized::compare("epoch264 retained6770 prefix", &before, &after)?;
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
        (plan_ref, &plan),
    ] {
        ensure!(
            r.read()? == *value,
            "receipt changed during strict comparison"
        );
    }
    Ok(
        json!({"schema":"foundation-264-114141852-strict-prefix-completion-v1","epoch":264,"plan":plan_ref,"source":source,"predecessor":ot,"predecessor_full_poh":oc,"predecessor_drain":od,"successor":nt,"successor_full_poh":nc,"successor_drain":nd,"successor_registration":nr,"successor_invocation":producer,"first_slot":FIRST,"last_slot":SEAM,"positions":6770,"blocks":6300,"skips":470,"raw_write_start":before.versions.first_raw,"raw_write_end_exclusive":before.versions.next_raw,"checkpoint":src["overlap"]["checkpoint"],"normalized_sha256":sha256_hex_string(&digest),"strict_overlap_accepted":true,"normalized_history_accepted":false,"publication_authorized":false}),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained264_rejects_cursor_translation_and_missing_boundary() {
        let good = (Some(182944945730), Some(182977348015));
        raw_bounds(good, good).unwrap();
        for b in [
            (None, good.1),
            (good.0, None),
            (Some(182940829740), good.1),
            (good.0, Some(182977348016)),
        ] {
            assert!(raw_bounds(good, b).is_err());
            assert!(raw_bounds(b, b).is_err());
        }
    }
    #[test]
    fn retained264_rejects_missing_or_changed_checkpoint_fields() {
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
    fn retained264_rejects_partial_poh_foreign_invocation_or_unclosed_output() {
        let tr = Reference::new("/t", "a");
        let cr = Reference::new("/c", "b");
        let t = json!({"invocation_id":OLD_IID,"state":"checkpoint-verified","producer_drained":true,"guard_drained":true,"producer":{"Result":"success","ExecMainStatus":"0"},"private_output":{"archive":{"sha256":"x"},"manifest":{"sha256":"y"}},"publication_authorized":false});
        let c = json!({"producer_invocation":OLD_IID,"verifier_invocation":OLD_POH_IID,"terminal":tr,"positions":6770,"blocks":6300,"skipped_slots":470,"full_poh_verified":true,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"launch":{"path":"/l","sha256":"z"},"publication_authorized":false});
        let d = json!({"verifier_invocation":OLD_POH_IID,"completion":cr,"launch":c["launch"],"guarded_producer_closed":true,"pid1_success_cursor":"success","publication_authorized":false});
        completion_gate(&t, &c, &d, &tr, &cr, OLD_IID, 6770, 6300, 470).unwrap();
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
            assert!(completion_gate(&t, &b, &d, &tr, &cr, OLD_IID, 6770, 6300, 470).is_err());
        }
        for (k, val) in [
            ("guarded_producer_closed", json!(false)),
            ("completion", json!({})),
            ("pid1_success_cursor", json!("")),
        ] {
            let mut b = d.clone();
            b[k] = val;
            assert!(completion_gate(&t, &c, &b, &tr, &cr, OLD_IID, 6770, 6300, 470).is_err());
        }
    }
}
