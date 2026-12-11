//! Accept a composite completion without reclassifying the original failed verifier.
use super::*;
#[path = "../../../horizon257-source-profile/src/strict212_recovery_policy.rs"]
mod policy;
pub(crate) fn completion(drain_sha: &str) -> Result<Value> {
    require_root()?;
    let state = Path::new(policy::STATE);
    let dr = Reference::new(state.join("verified-drain.json"), drain_sha);
    let d = dr.read()?;
    let cr: Reference = serde_json::from_value(d["completion"].clone())?;
    let lr: Reference = serde_json::from_value(d["recovery_launch"].clone())?;
    ensure!(
        cr.path == state.join("completion.json") && lr.path == state.join("launch.json"),
        "foreign recovery receipt paths"
    );
    let c = cr.read()?;
    let l = lr.read()?;
    let or: Reference = serde_json::from_value(c["strict_overlap"].clone())?;
    ensure!(
        or.path == state.join("strict-overlap.json"),
        "foreign strict receipt path"
    );
    let o = or.read()?;
    let pr: Reference = serde_json::from_value(l["plan"].clone())?;
    let ar: Reference = serde_json::from_value(l["admission"].clone())?;
    ensure!(
        pr.path == state.join("plan.json") && ar.path == state.join("admission.json"),
        "foreign plan/admission paths"
    );
    let plan = pr.read()?;
    let admission = ar.read()?;
    policy::receipt_links(&c, &l, &admission, &plan, &json!(pr), &json!(ar))?;
    let stdout: Reference = serde_json::from_value(c["comparison_stdout"].clone())?;
    let stderr: Reference = serde_json::from_value(c["comparison_stderr"].clone())?;
    ensure!(
        stdout.read()? == o,
        "comparison stdout differs from strict receipt"
    );
    bound_bytes(&stderr.path, &stderr.sha256, 24 << 20, true)?;
    let acceptance = Reference::new(policy::ACCEPTANCE, policy::ACCEPTANCE_SHA).read()?;
    ensure!(
        acceptance["tests_passed"] == true && acceptance["artifact"] == plan["comparator"],
        "foreign comparator acceptance"
    );
    let p = Reference::new(
        Path::new(policy::OLD).join("poh-completion.json"),
        policy::POH,
    )
    .read()?;
    let failure = Reference::new(policy::FAILURE_PATH, policy::FAILURE).read()?;
    policy::failure_policy(&failure)?;
    let t = retained212_91656907_poh::terminal(policy::TERMINAL)?;
    policy::poh_policy(&t, &p)?;
    policy::completion_policy(&c, &p, &o, &l)?;
    policy::drain_policy(&d, &c, &json!(cr), &json!(lr))?;
    let out: Reference = serde_json::from_value(p["stdout"].clone())?;
    retained212_91656907_poh::transcript(&out.path, &out.sha256)?;
    let e: Reference = serde_json::from_value(d["pid1_success"].clone())?;
    ensure!(
        e.path == state.join("pid1-success.json"),
        "foreign recovery PID1 evidence"
    );
    let events = e.read()?;
    policy::pid1_policy(&events, &d, &l)?;
    ensure!(
        dr.read()? == d
            && cr.read()? == c
            && lr.read()? == l
            && or.read()? == o
            && e.read()? == events
            && pr.read()? == plan
            && ar.read()? == admission
            && stdout.read()? == o,
        "recovery receipts changed"
    );
    Ok(
        json!({"schema":"foundation-epoch212-91656907-recovery-acceptance-v1","recovery_drain":dr,"completion":cr,"full_poh":c["full_poh"],"strict_overlap":or,"full_poh_invocation":policy::OLD_IID,"overlap_invocation":c["overlap_invocation"],"original_unit_succeeded":false,"full_poh_verified":true,"strict_overlap_verified":true,"positions":21366,"overlap_positions":14222,"publication_authorized":false}),
    )
}
