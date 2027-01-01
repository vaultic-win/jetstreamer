//! The E1000 Proof executable rejects other epochs before opening the
//! snapshot. A qualified successor needs a separate operator review.
use super::*;

pub(super) const SCHEMA: &str = "generation-supervisor-backfill-extension-v2";
pub(super) const SCHEMA_V3: &str = "generation-supervisor-backfill-extension-v3";
pub(super) const SCHEMA_V4: &str = "generation-supervisor-backfill-extension-v4";
const LOCK: &str = "c3f363c0fe23e06f77303c27964200492e515573ca886d659fb5d53cf46ceee3";
const HASH: &str = "4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC";
const SLOT: u64 = 432_431_795;
const NEXT: u64 = FIRST + 1;
const ROUTE: &str = "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1001";
const E1002: u64 = NEXT + 1;
const HASH_1002: &str = "8zoT6PUrvg9siJ6jqmS4nXLL4Nd5pYb9K5qLuDiwVmui";
const SLOT_1002: u64 = 432_832_020;
const ROUTE_1002: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1002";
const MANIFEST_1002: &str =
    "sha256:27f0ed074f4520f279e46977d76275104d7c8aa666e0635f077ad25763100b85";
const E1003: u64 = E1002 + 1;
const HASH_1003: &str = "N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb";
const SLOT_1003: u64 = 433_284_232;
const ROUTE_1003: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1003";
// Reviewed E1003 manifest, including the E1002 terminal snapshot as its bootstrap.
const MANIFEST_1003: &str =
    "sha256:c5bd63c7de22811dc337a299e1651426f024e9fb91f79a769fff397732befe05";
const E1004: u64 = E1003 + 1;
const HASH_1004: &str = "2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS";
const SLOT_1004: u64 = 433_688_166;
const ROUTE_1004: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1004";
const MANIFEST_1004: &str =
    "sha256:16fc9871c5a20926532d17fd280da4da065a0caee60c509a13b52f35aeacc2d0";
const E1005: u64 = E1004 + 1;
const HASH_1005: &str = "2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8";
const SLOT_1005: u64 = 434_139_094;
const ROUTE_1005: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1005";
// Singleton rooted at the E1004 terminal, through the first SIMD-0337 epoch.
const MANIFEST_1005: &str =
    "sha256:7e405d49e6a165e9b6149114d757bdcd6ef7ba0efcee907da19c99414ab9f474";
const E1006: u64 = E1005 + 1;
const HASH_1006: &str = "2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov";
const SLOT_1006: u64 = 434_589_727;
const ROUTE_1006: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1006";
const MANIFEST_1006: &str =
    "sha256:c3330d1139f4fb5e3b0dbdb196c7cce05a705cb5849017b0d3c48e4c6a950041";
const E1007: u64 = E1006 + 1;
const HASH_1007: &str = "GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh";
const SLOT_1007: u64 = 434_990_666;
const ROUTE_1007: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1007";
const MANIFEST_1007: &str =
    "sha256:a6b4f4a80494073f96865cc15d77f31172e3bd8ed5c240b1fd8de8874c9ceeb7";
const E1008: u64 = E1007 + 1;
const HASH_1008: &str = "6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku";
const SLOT_1008: u64 = 435_441_013;
const ROUTE_1008: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1008";
const MANIFEST_1008: &str =
    "sha256:1fb508b35f7a07f68c04ec6f3f8fd64ad6f52580f9d638f9bd8fbd3ca5001779";
const E1009: u64 = E1008 + 1;
const HASH_1009: &str = "HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr";
const SLOT_1009: u64 = 435_841_528;
const ROUTE_1009: &str =
    "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1009";
const MANIFEST_1009: &str =
    "sha256:7cca75a1832745addc34452642911555f7a734e19ee29385e1f88e5248189244";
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
        (n == NEXT
            || (n == E1002 && active.exclusive.last() == Some(&NEXT))
            || (n == E1003 && active.exclusive.last() == Some(&E1002))
            || (n == E1004
                && active.exclusive.last() == Some(&E1003)
                && proposed.exclusive.last() == Some(&E1004))
            || (matches!(n, E1005..=E1009)
                && active.exclusive.iter().copied().eq(FIRST..n)
                && proposed.exclusive.iter().copied().eq(FIRST..=n)))
            && digest(&active.source_revision, 40)
            && digest(&proposed.source_revision, 40)
            && active.source_revision != proposed.source_revision
            && digest(&node.sha256, 64)
            && prior.sha256 != node.sha256
            && prior.path != node.path,
        "expected a distinct, independently qualified E{n} producer and revision"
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
    #[serde(default, deserialize_with = "transcript_pin")]
    loader_transcript: Option<r2::Bound>,
    #[serde(default, deserialize_with = "transcript_pin")]
    vote_transcript: Option<r2::Bound>,
    #[serde(default, deserialize_with = "transcript_pin")]
    rewards_transcript: Option<r2::Bound>,
    #[serde(default, deserialize_with = "transcript_pin")]
    admission_transcript: Option<r2::Bound>,
    #[serde(default, deserialize_with = "transcript_pin")]
    ltds_transcript: Option<r2::Bound>,
    exit: i32,
    physically_drained: bool,
    production: bool,
}

// Earlier producers omit later suites. An explicit null is never a receipt.
fn transcript_pin<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<r2::Bound>, D::Error> {
    r2::Bound::deserialize(d).map(Some)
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
const FROZEN_PARENT: &str = "manifest::successor::tests::e1004_refuses_pending_commission_or_new_features_on_the_frozen_parent";
const SHRED_ACTIVATION: [&str; 2] = [
    "manifest::successor::tests::e1005_restore_accepts_absent_or_pending_request_only",
    "manifest::successor::tests::e1005_requires_exactly_one_canonical_request_on_the_frozen_parent",
];

const ADMISSION_ACTIVATION: [&str; 2] = [
    "manifest::successor::tests::e1006_restore_accepts_absent_or_pending_request_only",
    "manifest::successor::tests::e1006_requires_exactly_one_canonical_request_on_the_frozen_parent",
];

const RETAINED_ADMISSION: [&str; 2] = [
    "manifest::successor::tests::e1007_retains_admission_without_an_opening_activation",
    "manifest::successor::tests::e1007_requires_pending_ltds_at_the_frozen_terminal",
];

const LTDS_ACTIVATION: [&str; 3] = [
    "manifest::successor::tests::e1008_restore_accepts_absent_or_pending_request_only",
    "manifest::successor::tests::e1008_requires_exactly_one_canonical_request_on_the_frozen_parent",
    "manifest::successor::tests::e1008_activates_ltds_and_requires_pending_block_limit_at_the_frozen_terminal",
];

const BLOCK_LIMIT_ACTIVATION: [&str; 3] = [
    "manifest::successor::tests::e1009_restore_accepts_absent_or_pending_request_only",
    "manifest::successor::tests::e1009_requires_exactly_one_canonical_request_on_the_frozen_parent",
    "manifest::successor::tests::e1009_checks_cost_limits_from_restore_through_the_frozen_terminal",
];

fn transcript(raw: &[u8]) -> Result<()> {
    node_transcript(raw, NEXT)
}

fn node_transcript(raw: &[u8], epoch: u64) -> Result<()> {
    let log = std::str::from_utf8(raw)?;
    let extra: &[&str] = match epoch {
        E1004 => &[FROZEN_PARENT],
        E1005 => &SHRED_ACTIVATION,
        E1006 => &ADMISSION_ACTIVATION,
        E1007 => &RETAINED_ADMISSION,
        E1008 => &LTDS_ACTIVATION,
        E1009 => &BLOCK_LIMIT_ACTIVATION,
        NEXT..=E1003 => &[],
        _ => bail!("unknown node test policy for E{epoch}"),
    };
    for name in SELECTORS.iter().chain(extra) {
        let name = name.replace("e1001", &format!("e{epoch}"));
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
    if epoch >= E1002 {
        complete_node_suite(log, results[0], results[1])?;
    }
    Ok(())
}

// A selector list alone cannot distinguish a filtered run from the full suite.
// The ignored directory-loader child runs exactly once in its own process.
fn complete_node_suite(log: &str, child: &str, outer: &str) -> Result<()> {
    let total: usize = log
        .trim_start()
        .lines()
        .next()
        .and_then(|s| s.strip_prefix("running "))
        .and_then(|s| s.strip_suffix(" tests"))
        .context("missing node suite header")?
        .parse()?;
    let mut names = BTreeSet::new();
    let mut ignored = 0;
    for row in log.lines().filter_map(|l| l.strip_prefix("test ")) {
        if let Some((name, status)) = row.split_once(" ... ") {
            if status.starts_with("ignored") {
                ignored += 1;
            } else if name != "live_rooted::manifest::rooted_test::directory_loader_child" {
                ensure!(names.insert(name), "repeated node test");
            }
        }
    }
    ensure!(
        total == names.len() + ignored
            && ignored > 0
            && log.lines().filter(|s| *s == "running 1 test").count() == 1
            && passing_result(child, 1, 0, total - 1)
            && passing_result(outer, names.len(), ignored, 0),
        "inconsistent node suite counts"
    );
    Ok(())
}

fn passing_result(line: &str, passed: usize, ignored: usize, filtered: usize) -> bool {
    let prefix = format!(
        "test result: ok. {passed} passed; 0 failed; {ignored} ignored; 0 measured; {filtered} filtered out; finished in "
    );
    line.strip_prefix(&prefix)
        .and_then(|s| s.strip_suffix('s'))
        .and_then(|s| s.parse::<f64>().ok())
        .is_some_and(|elapsed| elapsed.is_finite() && elapsed >= 0.0)
}

const LOADER_TESTS: [&str; 6] = [
    "bank_registry_and_execution_use_the_same_feature",
    "minimum_counts_added_bytes_only_after_activation",
    "final_extension_must_fill_the_entire_account_including_metadata",
    "zero_and_overflow_keep_their_original_errors",
    "owner_and_program_link_are_checked_before_the_minimum",
    "minimum_precedes_clock_and_authority_checks",
];

const VOTE_TESTS: [&str; 8] = [
    "accepts_all_rates_and_only_changes_inflation_commission",
    "bounded_decoder_matches_fixed_enum_widths_and_trailing_byte_policy",
    "feature_registry_and_all_three_execution_gates",
    "legacy_percentage_getter_saturates_and_legacy_updates_still_multiply_by_100",
    "one_signature_bank_fee_and_default_vote_budget_are_unchanged",
    "owner_then_gates_then_vote_state_then_signer",
    "requires_authorized_withdrawer_anywhere_in_instruction_signers",
    "v3_conversion_uses_the_existing_v4_upgrade_and_collectors",
];

const REWARDS_TESTS: [&str; 9] = [
    "before_activation_preserve_legacy_percentages",
    "both_shares_round_down_independently",
    "first_active_bank_pays_previous_epoch_in_basis_points",
    "fractional_voter_payment_skips_credits_and_both_rewards",
    "missing_both_keys_uses_distribution_epoch",
    "missing_snapshot_key_uses_rewarded_epoch",
    "only_the_payout_is_capped",
    "recalculation_uses_the_same_historical_rate_and_distribution_credits",
    "without_delay_use_current_rate_at_full_precision",
];

const ADMISSION_TESTS: [&str; 3] = [
    "admission_uses_bank_rent_inclusively_and_requires_nonzero_stake",
    "an_overflowing_tie_can_exclude_every_vote_account",
    "pending_admission_filters_points_and_payouts_but_keeps_the_live_cache",
];

const LTDS_TESTS: [&str; 2] = [
    "fee_only_load_size_changes_at_pending_activation",
    "missing_request_keeps_rollback_size_after_boundary",
];

fn standalone_transcript(raw: &[u8], suite: &str, tests: &[&str]) -> Result<()> {
    let mut lines = std::str::from_utf8(raw)?.lines().filter(|s| !s.is_empty());
    let count = tests.len();
    let mut remaining: BTreeSet<_> = tests.iter().copied().collect();
    let header = format!("running {count} tests");
    ensure!(
        lines.next() == Some(header.as_str()),
        "expected {suite} suite"
    );
    for line in lines.by_ref().take(count) {
        let test = line
            .strip_prefix("test ")
            .and_then(|s| s.strip_suffix(" ... ok"));
        ensure!(
            test.is_some_and(|name| remaining.remove(name)),
            "unexpected {suite} test"
        );
    }
    ensure!(
        remaining.is_empty()
            && lines
                .next()
                .is_some_and(|line| passing_result(line, count, 0, 0))
            && lines.next().is_none(),
        "expected a complete passing {suite} test transcript"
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
        "unexpected E{} overlay lock",
        plan.epoch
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
    let n = plan.epoch;
    let (slot, hash, size, generation, route, manifest) = match n {
        NEXT => (SLOT, HASH, 108_358_906_929, "1784043085614708", ROUTE, None),
        E1002 => (
            SLOT_1002,
            HASH_1002,
            108_524_744_355,
            "1784222594075132",
            ROUTE_1002,
            Some(MANIFEST_1002),
        ),
        E1003 => (
            SLOT_1003,
            HASH_1003,
            108_284_812_129,
            "1784401069322364",
            ROUTE_1003,
            Some(MANIFEST_1003),
        ),
        E1004 => (
            SLOT_1004,
            HASH_1004,
            107_786_131_830,
            "1784581536008652",
            ROUTE_1004,
            Some(MANIFEST_1004),
        ),
        E1005 => (
            SLOT_1005,
            HASH_1005,
            107_948_746_293,
            "1784765304668982",
            ROUTE_1005,
            Some(MANIFEST_1005),
        ),
        E1006 => (
            SLOT_1006,
            HASH_1006,
            108_069_852_306,
            "1784945508367231",
            ROUTE_1006,
            Some(MANIFEST_1006),
        ),
        E1007 => (
            SLOT_1007,
            HASH_1007,
            108_201_030_476,
            "1785128434331578",
            ROUTE_1007,
            Some(MANIFEST_1007),
        ),
        E1008 => (
            SLOT_1008,
            HASH_1008,
            108_317_951_967,
            "1785310206786031",
            ROUTE_1008,
            Some(MANIFEST_1008),
        ),
        E1009 => (
            SLOT_1009,
            HASH_1009,
            108_485_662_072,
            "1785493349213869",
            ROUTE_1009,
            Some(MANIFEST_1009),
        ),
        _ => bail!("unsupported producer qualification for E{n}"),
    };
    if let Some(manifest) = manifest {
        ensure!(
            plan.manifest_fingerprint == manifest,
            "unexpected E{n} snapshot manifest"
        );
    }
    if n >= E1006 {
        ensure!(
            proposed.exclusive.iter().copied().eq(FIRST..=n),
            "expected exclusive assignments for E{FIRST} through E{n}"
        );
    }
    if n >= E1004 {
        ensure!(
            plan.private_tail.is_none()
                && proposed.exclusive.contains(&n)
                && previous.node.path != plan.node.path
                && previous.node.sha256 != plan.node.sha256,
            "expected an exclusive E{n} singleton with a distinct producer"
        );
    }
    ensure!(
        previous.epoch == n - 1
            && plan.node == plan.worker
            && plan.bootstrap_handoff.is_none()
            && previous.last_agave_root()? == plan.snapshot
            && plan.snapshot.name == format!("{slot}/snapshot-{slot}-{hash}.tar.zst")
            && plan.snapshot.size == size
            && plan.snapshot.generation == generation,
        "E{n} needs the exact versioned terminal E{} root",
        n - 1
    );
    let (Some(left), Some(right)) = landing_links::finalized(edge, n)? else {
        bail!("missing finalized E{n} boundaries")
    };
    let start = n * tip::SLOTS;
    let end = start + tip::SLOTS;
    ensure!(
        left["slot"] == start - 1
            && left["child_slot"] == start
            && right["slot"] == end - 1
            && right["child_slot"] == end,
        "unexpected E{n} boundaries"
    );
    let heights = match n {
        E1007 => Some((413_083_304, 413_514_974)),
        E1008 => Some((413_514_974, 413_946_422)),
        E1009 => Some((413_946_422, 414_376_871)),
        _ => None,
    };
    if let Some((opening, closing)) = heights {
        ensure!(
            left["height"] == opening && right["height"] == closing,
            "unexpected E{n} finalized block heights"
        );
    }
    let q: Qualification = serde_json::from_slice(&pin.read()?)?;
    let revision = &proposed.source_revision;
    ensure!(
        q.schema == format!("generation-supervisor-e{n}-producer-v1")
            && q.epoch == n
            && q.loader_transcript.is_some() == (n >= E1002)
            && q.vote_transcript.is_some() == (n >= E1003)
            && q.rewards_transcript.is_some() == (n >= E1003)
            && q.admission_transcript.is_some() == (n >= E1006)
            && q.ltds_transcript.is_some() == (n >= E1008)
            && q.source_revision == *revision
            && digest(revision, 40)
            && q.generation_profile == format!("jetstreamer-node/0.9.0/{route}@{revision}")
            && q.node_sha256 == plan.node.sha256
            && q.reader_plan_sha256
                == plan
                    .reader
                    .as_ref()
                    .context("missing successor reader")?
                    .sha256
            && q.manifest_fingerprint == plan.manifest_fingerprint
            && q.bootstrap == plan.snapshot
            && digest(&q.provenance_sha256, 64)
            && edge["provenance_sha256"] == q.provenance_sha256
            && q.exit == 0
            && q.physically_drained
            && !q.production,
        "E{n} producer qualification differs from the proposed release"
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
    ]
    .into_iter()
    .chain(q.loader_transcript.as_ref())
    .chain(q.vote_transcript.as_ref())
    .chain(q.rewards_transcript.as_ref())
    .chain(q.admission_transcript.as_ref())
    .chain(q.ltds_transcript.as_ref())
    {
        ensure!(
            seen.insert(part.sha256.clone()),
            "empty or repeated evidence"
        );
    }
    q.overlay_lock.verify()?;
    plan.snapshot.accept_metadata(&q.metadata.read()?)?;
    let node = q.transcript.read()?;
    if let Some(loader) = q.loader_transcript {
        node_transcript(&node, n)?;
        standalone_transcript(&loader.read()?, "loader", &LOADER_TESTS)?;
    } else {
        transcript(&node)?;
    }
    if let Some(vote) = q.vote_transcript {
        standalone_transcript(&vote.read()?, "vote", &VOTE_TESTS)?;
    }
    if let Some(rewards) = q.rewards_transcript {
        standalone_transcript(&rewards.read()?, "rewards", &REWARDS_TESTS)?;
    }
    if let Some(admission) = q.admission_transcript {
        standalone_transcript(&admission.read()?, "admission", &ADMISSION_TESTS)?;
    }
    if let Some(ltds) = q.ltds_transcript {
        standalone_transcript(&ltds.read()?, "LTDS", &LTDS_TESTS)?;
    }
    let raw = q.provenance_input.read()?;
    ensure!(
        raw.len() <= 8192
            && serde_json::from_slice::<Value>(&raw)?
                == json!({
                    "schema":"tip-provenance-v1","epoch":n,"node_version":"0.9.0",
                    "genesis_hash":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
                    "build_revision":revision,"build_rustc":RUSTC,"build_target":"x86_64-unknown-linux-gnu",
                    "origin":{"kind":format!("car-rooted-e{n}"),"slot":slot,"snapshot_hash":hash}
                })
            && q.provenance_output.read()? == format!("{}\n", q.provenance_sha256).as_bytes(),
        "wrong E{n} provenance recipe or output"
    );
    Ok(q.overlay_lock.sha256)
}

#[cfg(test)]
mod tests;
