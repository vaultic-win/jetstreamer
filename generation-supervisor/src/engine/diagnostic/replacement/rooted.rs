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
    checked_reader(db, current, proposed, attempt, retained, allowed)
}

// The original rooted remedy is deliberately unavailable after attempt 2.
// Match the deployed third attempt before permitting a distinct VM and provenance.
const ROOTED: &str = "3cb082d777e5f9601df51aa4c21559defd3ae70b61f766ffec0925a88b5bda85";
const ROOTED_SBPF: &str = "adfd6484de694851477f79b9800f46832a76e6dde76d9d159f9c1b93d42e4a7d";
const VOTE_NODE: &str = "0d02dc04809f59aba7fc99f914268987bf38a1ea18608c1dcf6316b6d76d5e4a";
const INITIAL: &str = "31c34f689866ab6d6c16201836a536908d477e56d6ae945291be076900b4e74c";

#[derive(Clone, Copy)]
enum Upgrade {
    Interrupted,
    Proof,
    Sbpf,
    Vote,
}

impl Upgrade {
    fn source(self) -> (u64, &'static str, &'static str) {
        match self {
            Self::Interrupted => (
                6,
                crate::engine::interruption::NODE,
                crate::engine::interruption::REVISION,
            ),
            Self::Sbpf => (3, ROOTED, "95cf9e73f867d858f449cf39829cee60c767e999"),
            Self::Proof => (5, VOTE_NODE, "84ae5f19428f6e533f177647f421a688d102a9e1"),
            Self::Vote => (4, ROOTED_SBPF, "ad4223bd8486068f6ab60d0a9680ac6a8af58493"),
        }
    }

    fn reader(self, current: &Config, next: &Config, n: u64, attempt: u64) -> Result<Config> {
        let (expected, node, _) = self.source();
        ensure!(
            n == EPOCH
                && attempt == expected
                && current.assigned == BTreeSet::from([EPOCH])
                && !current.repairs.enabled
                && current
                    .replay
                    .nodes
                    .get(&n)
                    .is_some_and(|b| b.sha256 == node)
                && current.replay.readers.contains_key(&n)
                && !current.replay.bootstrap_handoffs.contains_key(&n)
                && !next.replay.bootstrap_handoffs.contains_key(&n),
            "expected the approved E1000 GCS predecessor"
        );
        let mut allowed = current.clone();
        let reader = next
            .replay
            .readers
            .get(&n)
            .context("missing E1000 replacement reader plan")?;
        allowed.replay.readers.insert(n, reader.clone());
        if matches!(self, Self::Interrupted) {
            ensure!(
                current.limits.ram_per_lane == 196 << 30
                    && next.limits.ram_per_lane == crate::engine::interruption::NEXT_RAM,
                "wrong interrupted replay memory policy"
            );
            allowed.limits.ram_per_lane = next.limits.ram_per_lane;
        }
        if matches!(self, Self::Vote | Self::Proof | Self::Interrupted) {
            let fresh = next
                .replay
                .nodes
                .get(&n)
                .context("missing E1000 replacement runtime")?;
            ensure!(
                ![INITIAL, ROOTED, ROOTED_SBPF, &current.replay.node.sha256]
                    .contains(&fresh.sha256.as_str())
                    && (!matches!(self, Self::Proof | Self::Interrupted)
                        || fresh.sha256 != VOTE_NODE),
                "previous E1000 image cannot be reused"
            );
        }
        Ok(allowed)
    }

    fn validate(
        self,
        db: &State,
        current: &Config,
        proposed: &r2::Bound,
        n: u64,
        attempt: u64,
        retained: &replay::FileProof,
    ) -> Result<Value> {
        let next: Config = serde_json::from_slice(&proposed.read()?)?;
        let allowed = self.reader(current, &next, n, attempt)?;
        let old: Release = serde_json::from_slice(&current.ownership.read()?)?;
        ensure!(
            old.source_revision == self.source().2
                && get::<String>(&db.conn, "approved_runtime")?
                    == Some(current.runtime_hash(&old)?),
            "expected the approved predecessor runtime"
        );
        let doc = checked_reader(db, current, proposed, attempt, retained, allowed)?;
        ensure!(
            doc["attempt"] == attempt + 1
                && doc["handoff"] == "gcs"
                && doc["node_sha256"] != INITIAL,
            "expected a fresh E1000 runtime"
        );
        Ok(doc)
    }
}

pub(in crate::engine::diagnostic) fn check_sbpf(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    n: u64,
    attempt: u64,
    retained: &replay::FileProof,
) -> Result<Value> {
    Upgrade::Sbpf.validate(db, current, proposed, n, attempt, retained)
}

pub(in crate::engine::diagnostic) fn check_vote(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    n: u64,
    attempt: u64,
    retained: &replay::FileProof,
) -> Result<Value> {
    Upgrade::Vote.validate(db, current, proposed, n, attempt, retained)
}

pub(in crate::engine::diagnostic) fn check_proof(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    n: u64,
    attempt: u64,
    retained: &replay::FileProof,
) -> Result<Value> {
    Upgrade::Proof.validate(db, current, proposed, n, attempt, retained)
}

pub(in crate::engine) fn check_interruption(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    retained: &replay::FileProof,
) -> Result<Value> {
    Upgrade::Interrupted.validate(db, current, proposed, EPOCH, 6, retained)
}

fn checked_reader(
    db: &State,
    current: &Config,
    proposed: &r2::Bound,
    attempt: u64,
    retained: &replay::FileProof,
    allowed: Config,
) -> Result<Value> {
    let n = EPOCH;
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
