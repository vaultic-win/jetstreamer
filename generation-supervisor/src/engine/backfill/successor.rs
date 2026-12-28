//! The E1000 Proof executable rejects other epochs before opening the
//! snapshot. A qualified successor needs a separate operator review.
use super::*;

pub(super) const SCHEMA: &str = "generation-supervisor-backfill-extension-v2";
pub(super) const PROOF_NODE: &str =
    "97ee7601546f0f4a0ff389b49a1220019721d34a4d69a21be1029a21aea9696b";
const LOCK: &str = "c3f363c0fe23e06f77303c27964200492e515573ca886d659fb5d53cf46ceee3";
const HASH: &str = "4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC";
const SLOT: u64 = 432_431_795;
const NEXT: u64 = FIRST + 1;
const ROUTE: &str = "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1001";
const RUSTC: &str = "rustc 1.98.0 (88d9e12ae 2026-08-18); commit-hash: 88d9e12ae178fab0fb5cc050a94da85685d449ea; host: x86_64-unknown-linux-gnu";

fn digest(s: &str, n: usize) -> bool {
    repair::digest(s, n) && s.bytes().any(|b| b != b'0')
}

pub(super) fn replacement(
    n: u64,
    active: &Release,
    proposed: &Release,
    prior: &replay::Bound,
    node: &replay::Bound,
) -> Result<()> {
    ensure!(
        n == NEXT
            && digest(&active.source_revision, 40)
            && digest(&proposed.source_revision, 40)
            && active.source_revision != proposed.source_revision
            && digest(&node.sha256, 64)
            && node.sha256 != PROOF_NODE
            && prior.sha256 != node.sha256
            && prior.path != node.path,
        "expected a distinct, independently qualified E1001 producer and revision"
    );
    Ok(())
}

// A v2 approval can never be used to copy the E1001-only binary to E1002.
// Check both persisted references. Older campaigns may predate extensions.
pub(super) fn check_prior(db: &State) -> Result<()> {
    let c = &db.conn;
    let pin = get::<String>(c, &key(NEXT))?;
    let mut rows = c.prepare(
        "SELECT sha,data FROM evidence WHERE epoch=0 AND kind='backfill_extension'
         AND json_extract(data,'$.extension.epoch')=1001",
    )?;
    let mut found = false;
    for row in rows.query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))? {
        let (id, raw) = row?;
        let doc: Review = serde_json::from_str(&raw)?;
        ensure!(
            !found
                && pin.as_ref() == Some(&id)
                && sha(&raw) == id
                && doc.schema_matches()
                && doc.approve_one_epoch
                && doc.extension.campaign == db.config.id
                && doc.extension.producer_qualification.is_none(),
            "missing or inconsistent prior review, or E1001-only producer"
        );
        found = true;
    }
    ensure!(found == pin.is_some(), "missing E1001 approval evidence");
    Ok(())
}

// The operator pins these independent inputs. No artifact or command in
// this document is executed. Actual acquisition and full Bank verification
// still run on the assigned host under the ordinary launch guards.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Qualification {
    schema: String,
    epoch: u64,
    source_revision: String,
    generation_profile: String,
    node_sha256: String,
    reader_plan_sha256: String,
    manifest_fingerprint: String,
    provenance_sha256: String,
    bootstrap: replay::Snapshot,
    metadata: r2::Bound,
    overlay_lock: r2::Bound,
    provenance_input: r2::Bound,
    provenance_output: r2::Bound,
    transcript: r2::Bound,
    exit: i32,
    physically_drained: bool,
    production: bool,
}

const SELECTORS: [&str; 9] = [
    "manifest::rooted_test::directory_loader_child",
    "manifest::rooted_test::restored_vote_graph_checks_all_four_mainnet_accounts",
    "manifest::rooted_test::restored_proof_program_pins_both_activations",
    "manifest::rooted_test::sbpf_v3_requires_the_exact_mainnet_activation",
    "manifest::successor::tests::check_the_stored_feature_and_bank_view_at_both_edges",
    "manifest::successor::tests::only_the_e1001_singleton_uses_the_successor_profile",
    "manifest::successor::tests::out_of_scope_live_bank_records_a_fatal_replay_error",
    "manifest::successor::tests::permit_skips_inside_epochs_only",
    "source::tests::e1001_only_image_refuses_the_live_transfer",
];

fn transcript(raw: &[u8]) -> Result<()> {
    let log = std::str::from_utf8(raw)?;
    for name in SELECTORS {
        let line = format!("test live_rooted::{name} ... ok");
        ensure!(
            log.lines().filter(|l| *l == line).count() == 1,
            "missing or duplicated {name}"
        );
    }
    // The directory restore test runs one libtest child in the same log.
    // Only the outer suite can report an unfiltered result.
    let results: Vec<_> = log
        .lines()
        .filter(|l| l.starts_with("test result:"))
        .collect();
    ensure!(
        matches!(results.as_slice(), [child, outer]
            if child.starts_with("test result: ok. 1 passed; 0 failed; 0 ignored;")
            && outer.starts_with("test result: ok.")
            && outer.contains(" passed; 0 failed;") && outer.contains("; 0 filtered out;")
            && log.trim_end().ends_with(*outer))
            && !log.lines().any(|l| l.ends_with(" ... FAILED")),
        "expected a complete passing node unit test transcript"
    );
    Ok(())
}

pub(super) fn verify(
    pin: &r2::Bound,
    previous: &ReplayPlan,
    plan: &ReplayPlan,
    proposed: &Release,
    edge: &Value,
) -> Result<()> {
    ensure!(
        enrollment(pin, previous, plan, proposed, edge)? == LOCK,
        "unexpected E1001 overlay lock"
    );
    Ok(())
}

fn enrollment(
    pin: &r2::Bound,
    previous: &ReplayPlan,
    plan: &ReplayPlan,
    proposed: &Release,
    edge: &Value,
) -> Result<String> {
    ensure!(
        previous.epoch == FIRST
            && plan.epoch == NEXT
            && plan.node == plan.worker
            && plan.bootstrap_handoff.is_none()
            && previous.last_agave_root()? == plan.snapshot
            && plan.snapshot.name == format!("{SLOT}/snapshot-{SLOT}-{HASH}.tar.zst")
            && plan.snapshot.size == 108_358_906_929
            && plan.snapshot.generation == "1784043085614708",
        "E1001 needs the exact versioned terminal E1000 root"
    );
    let (Some(left), Some(right)) = landing_links::finalized(edge, NEXT)? else {
        bail!("missing finalized E1001 boundaries")
    };
    ensure!(
        left["slot"] == 432_431_999
            && left["child_slot"] == 432_432_000
            && right["slot"] == 432_863_999
            && right["child_slot"] == 432_864_000,
        "unexpected E1001 boundaries"
    );
    let q: Qualification = serde_json::from_slice(&pin.read()?)?;
    let revision = &proposed.source_revision;
    ensure!(
        q.schema == "generation-supervisor-e1001-producer-v1"
            && q.epoch == NEXT
            && q.source_revision == *revision
            && digest(revision, 40)
            && q.generation_profile == format!("jetstreamer-node/0.9.0/{ROUTE}@{revision}")
            && q.node_sha256 == plan.node.sha256
            && q.reader_plan_sha256 == plan.reader.as_ref().context("missing E1001 reader")?.sha256
            && q.manifest_fingerprint == plan.manifest_fingerprint
            && q.bootstrap == plan.snapshot
            && digest(&q.provenance_sha256, 64)
            && edge["provenance_sha256"] == q.provenance_sha256
            && q.exit == 0
            && q.physically_drained
            && !q.production,
        "E1001 producer qualification differs from the proposed release"
    );
    let mut seen = BTreeSet::from([
        sha(""),
        pin.sha256.clone(),
        q.node_sha256,
        q.reader_plan_sha256,
    ]);
    for part in [
        &q.overlay_lock,
        &q.metadata,
        &q.transcript,
        &q.provenance_input,
        &q.provenance_output,
    ] {
        ensure!(
            seen.insert(part.sha256.clone()),
            "empty or repeated evidence"
        );
    }
    q.overlay_lock.verify()?;
    plan.snapshot.accept_metadata(&q.metadata.read()?)?;
    transcript(&q.transcript.read()?)?;
    let raw = q.provenance_input.read()?;
    ensure!(
        raw.len() <= 8192
            && serde_json::from_slice::<Value>(&raw)?
                == json!({
                    "schema":"tip-provenance-v1","epoch":NEXT,"node_version":"0.9.0",
                    "genesis_hash":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
                    "build_revision":revision,"build_rustc":RUSTC,"build_target":"x86_64-unknown-linux-gnu",
                    "origin":{"kind":"car-rooted-e1001","slot":SLOT,"snapshot_hash":HASH}
                })
            && q.provenance_output.read()? == format!("{}\n", q.provenance_sha256).as_bytes(),
        "wrong E1001 provenance recipe or output"
    );
    Ok(q.overlay_lock.sha256)
}

#[cfg(test)]
mod tests;
