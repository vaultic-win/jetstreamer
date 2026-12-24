//! Attempt 3 changes the in-process node's archive provenance. Keep the
//! qualified reader and independent boundary proof, including any successor.
use super::*;

const EPOCH: u64 = 1000;

fn document(pin: &replay::Bound) -> Result<Value> {
    pin.validate()?;
    let bytes = r2::Bound {
        path: pin.path.clone(),
        sha256: pin.sha256.clone(),
    }
    .read()?;
    ensure!(bytes.len() <= 1 << 20, "oversized reader metadata");
    Ok(serde_json::from_slice(&bytes)?)
}

fn provenance(edge: &Value) -> Result<&str> {
    edge["provenance_sha256"]
        .as_str()
        .filter(|s| repair::digest(s, 64) && s.bytes().any(|b| b != b'0'))
        .context("missing E1000 provenance pin")
}

// Both plans must pass the ordinary typed enrollment checks independently.
// Compare the documents too, so the allowance cannot change a qualification,
// release new evidence, or silently discard fields when deserializing.
fn reader_change(old: &replay::Bound, next: &replay::Bound) -> Result<String> {
    ensure!(
        old.path != next.path && old.sha256 != next.sha256,
        "expected a separate rooted reader plan"
    );
    let mut before = document(old)?;
    let after = document(next)?;
    let expectation = |plan: &Value| -> Result<replay::Bound> {
        let entries = plan["epoch_expectations"]
            .as_object()
            .context("missing reader expectations")?;
        ensure!(
            plan["schema"] == "horizon-current-reader-plan-v1"
                && entries
                    .keys()
                    .all(|s| s.parse::<u64>().is_ok_and(|n| n.to_string() == *s)),
            "invalid reader plan or ambiguous epoch"
        );
        Ok(serde_json::from_value(
            entries
                .get("1000")
                .context("missing E1000 expectation")?
                .clone(),
        )?)
    };
    let original = expectation(&before)?;
    let replacement = expectation(&after)?;
    before["epoch_expectations"]["1000"] = json!(replacement);
    ensure!(
        before == after
            && original.path != replacement.path
            && original.sha256 != replacement.sha256,
        "changed reader qualification or unrelated expectation"
    );
    let mut prior = document(&original)?;
    let edge = document(&replacement)?;
    let digest = provenance(&edge)?;
    ensure!(
        edge["epoch"] == EPOCH && digest != provenance(&prior)?,
        "expected changed E1000 provenance"
    );
    prior["provenance_sha256"] = json!(digest);
    ensure!(prior == edge, "changed E1000 boundaries or evidence");
    Ok(digest.into())
}

fn with_reader(current: &Config, next: &Config, n: u64, attempt: u64) -> Result<Config> {
    ensure!(
        n == EPOCH
            && attempt == 2
            && current.assigned == BTreeSet::from([EPOCH])
            && !current.repairs.enabled
            && !current.replay.bootstrap_handoffs.contains_key(&n)
            && !next.replay.bootstrap_handoffs.contains_key(&n),
        "rooted replacement requires the E1000 attempt 2 GCS failure"
    );
    let reader = next
        .replay
        .readers
        .get(&n)
        .context("missing E1000 reader override")?;
    let mut allowed = current.clone();
    allowed.replay.readers.insert(n, reader.clone());
    Ok(allowed)
}

pub(in crate::engine::diagnostic) fn check_rooted(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    n: u64,
    attempt: u64,
    retained: &replay::FileProof,
) -> Result<Value> {
    let next: Config = serde_json::from_slice(&proposed.read()?)?;
    // Give the ordinary replacement check exactly one extra permitted field.
    // Its config, expanded plan, release and executable checks still apply.
    let allowed = with_reader(current, &next, n, attempt)?;
    let mut replacement = check(db, &allowed, proposed, n, attempt, retained)?;
    let old = current.plan(n)?;
    old.verify_enrollment()?;
    let prior = old.reader.as_ref().context("missing installed reader")?;
    let reader = &allowed.replay.readers[&n];
    replacement["reader_plan_sha256"] = json!(reader.sha256);
    replacement["provenance_sha256"] = json!(reader_change(prior, reader)?);
    Ok(replacement)
}

#[cfg(test)]
mod tests;
