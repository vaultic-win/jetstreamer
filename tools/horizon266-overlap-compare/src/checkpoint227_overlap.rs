//! Compare the complete predecessor prefix with the guarded retained-bootstrap replay.
use super::*;
use retained_prefix::{Prefix, require_pid1_success};

const EPOCH: u64 = 227;
const FIRST: u64 = 98_064_000;
const PREDECESSOR_LAST: u64 = 98_095_759;
const SUCCESSOR_LAST: u64 = 98_103_492;
const ANCHOR: &str = "FwjV7At7SUUpNynvxka4otenHTc9jKY91z8pLdeuv5Z1";
const PREDECESSOR_BLOCK: &str = "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ";
const SUCCESSOR_BLOCK: &str = "7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT";
const SUCCESSOR_ACCOUNTS: &str = "BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB";
const PRIOR_INVOCATION: &str = "92b8bd7835be4dcbbb37211dc8b57597";
const VERIFY: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-private-verification-v1/verification.json";
const PRIOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1/output/epoch-227-through-98095759.jet";
const BOUNDARY_DIAGNOSTIC: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-98064000-boundary-diagnosis-v1/completion.json",
    "33bc6ac6730debce17abbbd17f0fb115fb6b1c1d23b275c7b2f363c100e45355",
);
const BOUNDARY_VERSIONS: [u64; 2] = [crate::boundary::EPOCH_227_FIRST_WRITE, 111_563_831_265];

struct Successor {
    state: &'static str,
    archive: &'static str,
    unit: &'static str,
    launch_schema: &'static str,
    result_schema: &'static str,
    profile_digest: &'static str,
}

const ORIGINAL: Successor = Successor {
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-production-v1",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1/output/epoch-227-through-98103492.jet",
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-v1.service",
    launch_schema: "foundation-epoch227-checkpoint-98103492-launch-v1",
    result_schema: "foundation-epoch227-98103492-retained-overlap-v1",
    profile_digest: "dc9cf4b3d5b8ed6d3eb0596a08f2fbb2dab94f18f681bf9741fd3449d34b1fe0",
};

const REPAIR: Successor = Successor {
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-production-v1",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-repair-v1/output/epoch-227-through-98103492.jet",
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-repair-v1.service",
    launch_schema: "foundation-epoch227-checkpoint-98103492-repair-launch-v1",
    result_schema: "foundation-epoch227-98103492-repair-retained-overlap-v1",
    profile_digest: "4b32c1bf882898da43a73d76e76edecf3cf3a2dd5df451f5e266a675cfa49175",
};

const PREFIX: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: PREDECESSOR_LAST,
    anchor: ANCHOR,
    blockhash: PREDECESSOR_BLOCK,
    archive_cap: 12 << 30,
};

pub(super) fn compare(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&ORIGINAL, prior_sha, successor_sha, false)
}

pub(super) fn compare_repair(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&REPAIR, prior_sha, successor_sha, false)
}

pub(super) fn compare_repair_boundary(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&REPAIR, prior_sha, successor_sha, true)
}

pub(super) fn compare_98111185(terminal_sha: &str) -> Result<Value> {
    const LAST: u64 = 98_111_185;
    const UNIT: &str = "horizon-qualify-227-v1625-checkpoint-98111185-v1.service";
    const INVOCATION: &str = "6cb53bb58a0449b2812ada8709d25689";
    const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98111185-v1/output/epoch-227-through-98111185.jet";
    const STATE: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98111185-production-v1";
    const LAUNCH_SHA: &str = "c509c23e22f09e1afd1e572600b2982abb36849306c49c115f3904857276ddfd";
    const PRIOR_VERIFICATION: (&str, &str) = (
        "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-private-verification-v1/verification.json",
        "f8afd97bc29ab189d7d8573afe66e314857cbe6b467141570cf0cb64e51061c5",
    );
    let terminal_path = format!("{STATE}/terminal.json");
    let launch_path = format!("{STATE}/launch.json");
    let pid1_path = format!("{STATE}/pid1.jsonl");
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, LAUNCH_SHA)?;
    ensure!(
        launch["schema"] == "foundation-epoch227-checkpoint-98111185-launch-v1"
            && launch["epoch"] == EPOCH
            && launch["unit"] == UNIT
            && launch["invocation_id"] == INVOCATION
            && launch["publication_authorized"] == false
            && terminal["schema"] == "foundation-epoch227-checkpoint-98111185-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == UNIT
            && terminal["invocation_id"] == INVOCATION
            && terminal["launch"] == json!({"path":launch_path,"sha256":LAUNCH_SHA})
            && terminal["exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["terminal_accounts_hash"] == "9xe79aZqFEQHSMhPH6AGjxoPzmmCBvRPCmJ8vWUqKdhV"
            && terminal["terminal_blockhash"] == "6AWbGaBSDZngx78WNTxakdPvZyz66CJbt2CxtjkAGxNz"
            && terminal["publication_authorized"] == false,
        "epoch 227 successor lacks its exact successful drained checkpoint"
    );
    require_pid1_success(&terminal["pid1"], &pid1_path, UNIT, INVOCATION)?;
    let prior = bound_json(PRIOR_VERIFICATION.0, PRIOR_VERIFICATION.1)?;
    ensure!(
        prior["schema"] == "foundation-epoch227-98103492-repair-private-full-and-overlap-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == "488789e733f24e8483d59219a5a49d9a"
            && prior["slots"] == json!([FIRST, SUCCESSOR_LAST])
            && prior["positions"] == SUCCESSOR_LAST - FIRST + 1
            && prior["terminal_blockhash"] == SUCCESSOR_BLOCK
            && prior["publication_authorized"] == false,
        "epoch 227 predecessor lacks exact full PoH and overlap qualification"
    );
    let prior_overlap_binding = &prior["normalized_overlap"];
    let prior_overlap = bound_json(
        prior_overlap_binding["path"]
            .as_str()
            .context("prior overlap path")?,
        prior_overlap_binding["sha256"]
            .as_str()
            .context("prior overlap digest")?,
    )?;
    let boundary = &prior_overlap["boundary_account_histories"];
    let boundary_digest = boundary["sha256"]
        .as_str()
        .context("boundary account histories digest")?;
    ensure!(
        boundary["slot"] == FIRST
            && boundary["retained_order_preserved_for_assembly"] == true
            && prior_overlap["successor_archive"] == prior["archive"],
        "epoch 227 predecessor lacks the retained first-slot account histories"
    );
    let prefix = Prefix {
        epoch: EPOCH,
        first: FIRST,
        last: SUCCESSOR_LAST,
        anchor: ANCHOR,
        blockhash: SUCCESSOR_BLOCK,
        archive_cap: 16 << 30,
    };
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let old = scope.spawn(|| {
            prefix.capture_with_boundary(
                REPAIR.archive,
                &prior["archive"],
                SUCCESSOR_LAST,
                Some(crate::boundary::EPOCH_227),
            )
        });
        let new = prefix.capture_with_boundary(
            ARCHIVE,
            &terminal["private_output"],
            LAST,
            Some(crate::boundary::EPOCH_227),
        );
        let old = old
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 227 predecessor reader panicked"))??;
        Ok((old, new?))
    })?;
    let histories = old
        .boundary_account_digest()
        .context("missing prior account histories")?;
    ensure!(
        sha256_hex_string(&histories) == boundary_digest
            && new.boundary_account_digest() == Some(histories)
            && old.versions.first_raw == Some(crate::boundary::EPOCH_227_FIRST_WRITE)
            && new.versions.first_raw == old.versions.first_raw,
        "epoch 227 first-slot account histories or first write version changed"
    );
    let digest = normalized::compare("epoch 227 repaired checkpoint through 98103492", &old, &new)?;
    Ok(json!({
        "schema":"foundation-epoch227-98111185-retained-overlap-v1", "epoch":EPOCH,
        "first_slot":FIRST, "last_slot":SUCCESSOR_LAST, "positions":SUCCESSOR_LAST - FIRST + 1,
        "terminal_overlap_blockhash":SUCCESSOR_BLOCK, "normalized_sha256":sha256_hex_string(&digest),
        "boundary_account_histories":boundary, "predecessor_overlap":prior_overlap_binding,
        "predecessor_verification":{"path":PRIOR_VERIFICATION.0,"sha256":PRIOR_VERIFICATION.1},
        "predecessor_archive":prior["archive"], "successor_archive":terminal["private_output"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "successor_invocation":INVOCATION, "publication_authorized":false
    }))
}

fn compare_successor(
    route: &Successor,
    prior_sha: &str,
    successor_sha: &str,
    compare_account_histories: bool,
) -> Result<Value> {
    let launch_path = format!("{}/launch.json", route.state);
    let terminal_path = format!("{}/terminal.json", route.state);
    let pid1_path = format!("{}/pid1.jsonl", route.state);
    let prior = bound_json(VERIFY, prior_sha)?;
    ensure!(
        prior["schema"] == "foundation-epoch227-98095759-private-full-poh-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == PRIOR_INVOCATION
            && prior["slots"] == json!([FIRST, PREDECESSOR_LAST])
            && prior["positions"] == PREDECESSOR_LAST - FIRST + 1
            && prior["full_poh_verified"] == true
            && prior["terminal_blockhash"] == PREDECESSOR_BLOCK
            && prior["publication_authorized"] == false,
        "epoch 227 predecessor lacks full PoH qualification"
    );
    let terminal = bound_json(&terminal_path, successor_sha)?;
    let invocation = terminal["invocation_id"]
        .as_str()
        .context("successor invocation")?;
    let launch_sha = terminal["launch"]["sha256"]
        .as_str()
        .context("successor launch digest")?;
    ensure!(
        terminal["launch"]["path"] == launch_path
            && hex(invocation, 32)
            && invocation != PRIOR_INVOCATION,
        "epoch 227 successor launch binding differs"
    );
    let launch = bound_json(&launch_path, launch_sha)?;
    ensure!(
        terminal["schema"] == "foundation-epoch227-checkpoint-98103492-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == route.unit
            && terminal["exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["protective_stop"].is_null()
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["terminal_accounts_hash"] == SUCCESSOR_ACCOUNTS
            && terminal["terminal_blockhash"] == SUCCESSOR_BLOCK
            && terminal["publication_authorized"] == false
            && launch["schema"] == route.launch_schema
            && launch["epoch"] == EPOCH
            && launch["unit"] == route.unit
            && launch["invocation_id"] == invocation
            && launch["publication_authorized"] == false
            && launch["profile"]["sha256"] == route.profile_digest
            && terminal["pid1"]["path"] == pid1_path,
        "epoch 227 successor lacks its successful drained checkpoint"
    );
    require_pid1_success(&terminal["pid1"], &pid1_path, route.unit, invocation)?;
    let boundary = if compare_account_histories {
        let proof = bound_json(BOUNDARY_DIAGNOSTIC.0, BOUNDARY_DIAGNOSTIC.1)?;
        let report = &proof["report"];
        ensure!(
            proof["schema"] == "foundation-epoch227-boundary-diagnostic-completion-v1"
                && proof["guarded_diagnostic_complete"] == true
                && proof["successor_authorized"] == false
                && report["slot"] == FIRST
                && report["predecessor"]["archive"] == prior["archive"]
                && report["successor"]["archive"] == terminal["private_output"]
                && report["same_block_metadata_entries_and_ordered_rewards"] == true
                && report["same_ordered_normalized_updates"] == false
                && report["same_per_account_write_histories"] == true
                && ["predecessor", "successor"].iter().all(|member| {
                    let row = &report[*member];
                    row["raw_write_versions"] == json!(BOUNDARY_VERSIONS)
                        && row["raw_write_versions_contiguous_and_unique"] == true
                        && row["block"]["executed_transactions"] == 0
                        && row["post_account_writes"] == 0
                }),
            "the exact epoch 227 boundary reordering evidence differs"
        );
        Some(crate::boundary::EPOCH_227)
    } else {
        None
    };
    let old = PREFIX.capture_with_boundary(
        PRIOR_ARCHIVE,
        &prior["archive"],
        PREDECESSOR_LAST,
        boundary,
    )?;
    let new = PREFIX.capture_with_boundary(
        route.archive,
        &terminal["private_output"],
        SUCCESSOR_LAST,
        boundary,
    )?;
    let first_slot_history = if boundary.is_some() {
        let retained = old
            .boundary_account_digest()
            .context("missing retained boundary histories")?;
        ensure!(
            new.boundary_account_digest() == Some(retained)
                && old.versions.first_raw == Some(BOUNDARY_VERSIONS[0])
                && new.versions.first_raw == Some(BOUNDARY_VERSIONS[0]),
            "epoch 227 account histories or first write version differ"
        );
        Some(
            json!({"slot": FIRST, "sha256": sha256_hex_string(&retained),
            "diagnostic": {"path": BOUNDARY_DIAGNOSTIC.0, "sha256": BOUNDARY_DIAGNOSTIC.1},
            "retained_order_preserved_for_assembly": true}),
        )
    } else {
        None
    };
    let digest = normalized::compare("epoch 227 retained bootstrap", &old, &new)?;
    let mut result = json!({
        "schema":route.result_schema, "epoch":EPOCH,
        "first_slot":FIRST, "last_slot":PREDECESSOR_LAST, "positions":PREDECESSOR_LAST - FIRST + 1,
        "terminal_overlap_blockhash":PREDECESSOR_BLOCK, "normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":VERIFY,"sha256":prior_sha}, "predecessor_archive":prior["archive"],
        "successor_terminal":{"path":terminal_path,"sha256":successor_sha}, "successor_archive":terminal["private_output"],
        "successor_invocation":invocation, "publication_authorized":false,
    });
    if let Some(history) = first_slot_history {
        result["boundary_account_histories"] = history;
    }
    Ok(result)
}
