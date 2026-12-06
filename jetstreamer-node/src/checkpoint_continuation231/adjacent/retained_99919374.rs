//! Verify the exact sealed source for the retained 99,919,374 checkpoint.
use super::*;

pub(super) const INCUMBENT_ACCOUNTS: &str = "FxfAxVKz7bQm3Cp6xeQooUR3uuL9fmyMLdZMd5niFExt";
const BANKS: [(u64, &str, &str); 5] = [
    (
        99_881_173,
        "HB5SzHYoA9XvqpFXhV8XvHJZZQ5NF8rhiaDcpqqSW5zp",
        "GSWJJh5E1K5jEFZ2XVrvhjeq6MJbhGtGu8yAFQ3eEp9k",
    ),
    (
        99_888_826,
        "FNuNVHdKy9iKdN1LW21vn2WRn3XuHd8xDqoWVoV9Pig4",
        "3ABj4jbMYjH9oPBYQVCe9GoF2xmKyE7yycsPyiY9Aumg",
    ),
    (
        99_896_114,
        "GPWEyGq49pm9FXR4CapPS8FjFePNnbyGqbUUymZumKPE",
        "EWKXzpp8w7eRb8ag5J5EcVyoR5tuysVHnmAayb6MpVbN",
    ),
    (
        99_904_088,
        "EtNMVsGMnozzPoxATKjUZxsicsDnzEa1eWHD2iELKZF6",
        "8wGqHoLWinJYdJw8AdzLrZtFvrCFaXxGwmD6Xs4U51wF",
    ),
    (
        99_911_642,
        INCUMBENT_ACCOUNTS,
        "CJJrWPmae6s4qSLxJpGUY7UmtwRayCW1bTJgeqTMYFJC",
    ),
];

const PREPARATION_SHA: &str = "a4681c1e47db2e79a4cfc6acf7ae7a0410560f08b2970b4a69ddc4e30c571d51";
const FINALIZED_EXTENSION_SHA: &str =
    "a6ee6032234da33b391ca7433188a6b1714bb2a4fd2d5153721dd0e73192dcbb";
const CHECKPOINT_NAMES_SHA: &str =
    "6327cded00970450ede9d5ae71e2fc8e13165e93d628e64cb2768af945224e7a";
const INCUMBENT_STATE: &str = "/var/lib/jetstreamer/horizon231-99911642-retained-runtime-v1";

pub(super) fn validate_source(source: &Value) -> Result<(), String> {
    let terminal = &source["terminal_metadata"];
    require(
        source["schema"] == "foundation-epoch231-99919374-retained-source-v1"
            && source["epoch"] == EPOCH
            && source["bootstrap_slot"] == BOOTSTRAP
            && source["bootstrap"]["sha256"] == SNAPSHOT_SHA
            && source["bootstrap"]["bytes"] == SNAPSHOT_BYTES
            && source["first_slot"] == BOOTSTRAP + 1
            && source["terminal_slot"] == END
            && source["replay_positions"] == SEGMENT.slot_count()
            && source["expected_blocks"] == 42_500
            && source["overlap_positions"] == 38_152
            && source["new_positions"] == 7_732
            && source["source_review"]["sha256"] == PREPARATION_SHA
            && source["finalized_extension"]["sha256"] == FINALIZED_EXTENSION_SHA
            && source["checkpoint_names"]["sha256"] == CHECKPOINT_NAMES_SHA
            && source["terminal_finalized"]["blockhash"] == END_BLOCK
            && source["terminal_finalized"]["blockHeight"] == 89_511_500
            && terminal["bucket"] == "mainnet-beta-ledger-us-ny5"
            && terminal["generation"] == "1633715441825988"
            && terminal["size"] == "10205180990"
            && terminal["crc32c"] == "DcbMdA=="
            && terminal["md5Hash"] == "vQRNPxA6/zvIRAPF3sQSjg=="
            && terminal["name"] == format!("99791404/hourly/snapshot-{END}-{END_ACCOUNTS}.tar.zst")
            && source["prior_terminal"]["path"] == format!("{INCUMBENT_STATE}/terminal.json")
            && source["publication_authorized"] == false
            && source["replay_admitted"] == false,
        "epoch 231 retained extension source differs from its prepared checkpoint and bounds",
    )?;
    // The source sealer checks the PID 1 closure, finalized Bank, independent PoH
    // verification and strict comparison before recording these receipt bindings.
    for key in ["prior_terminal", "prior_verification", "strict_overlap"] {
        let evidence: Evidence =
            serde_json::from_value(source[key].clone()).map_err(|error| error.to_string())?;
        require(
            evidence.path.starts_with(Path::new(INCUMBENT_STATE))
                && sha(&evidence.sha256)? != [0; 32],
            "epoch 231 retained extension lacks its incumbent verification receipts",
        )?;
    }
    let banks: Vec<SegmentCheckpointSummary> =
        serde_json::from_value(source["intermediate_checkpoints"].clone())
            .map_err(|error| error.to_string())?;
    require(
        banks.len() == BANKS.len(),
        "epoch 231 retained extension requires five complete predecessor Banks",
    )?;
    for (bank, (slot, accounts, blockhash)) in banks.iter().zip(BANKS) {
        require(
            bank.slot == slot
                && bank.slot_complete
                && bank.accounts_hash == accounts
                && bank.last_blockhash == blockhash
                && bank.bank_hash.parse::<Hash>().is_ok(),
            &format!(
                "epoch 231 retained predecessor Bank {slot} differs from its verified anchors"
            ),
        )?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_99919374_requires_all_registered_accounts() {
        let verifier = SnapshotVerifier::new(checkpoint_expectations().unwrap(), None);
        assert_eq!(END, 99_919_374);
        for (slot, accounts) in [(BOOTSTRAP, BOOTSTRAP_ACCOUNTS), (END, END_ACCOUNTS)]
            .into_iter()
            .chain(BANKS.map(|(slot, accounts, _)| (slot, accounts)))
        {
            assert!(verifier.finish().is_err());
            verifier.verify_legacy_accounts_hash(slot, accounts.parse().unwrap());
        }
        assert!(verifier.finish().is_ok());
    }

    #[test]
    fn retained_99919374_source_requires_the_closed_incumbent_bank() {
        if let Some(path) = std::env::var_os("JETSTREAMER_EPOCH231_99919374_SOURCE_FIXTURE") {
            let sealed = std::fs::read(path).unwrap();
            let source: Value = serde_json::from_slice(&sealed).unwrap();
            assert!(validate_source(&source).is_ok());
        }
        let banks: Vec<_> = BANKS
            .iter()
            .map(|(slot, accounts, blockhash)| {
                json!({
                    "slot": slot, "slot_complete": true,
                    "bank_hash": blockhash, "accounts_hash": accounts, "last_blockhash": blockhash,
                    "capitalization": 1, "transaction_count": 1, "tick_height": 64,
                    "write_count": 1, "next_write_version": 1,
                })
            })
            .collect();
        let receipt = |name| {
            json!({
                "path": format!("{INCUMBENT_STATE}/{name}"), "sha256": "a".repeat(64),
            })
        };
        let mut source = json!({
            "schema": "foundation-epoch231-99919374-retained-source-v1",
            "epoch": EPOCH, "bootstrap_slot": BOOTSTRAP, "first_slot": BOOTSTRAP + 1,
            "bootstrap": {"sha256": SNAPSHOT_SHA, "bytes": SNAPSHOT_BYTES},
            "terminal_slot": END, "replay_positions": 45_884, "expected_blocks": 42_500,
            "overlap_positions": 38_152, "new_positions": 7_732,
            "source_review": {"sha256": PREPARATION_SHA},
            "finalized_extension": {"sha256": FINALIZED_EXTENSION_SHA},
            "checkpoint_names": {"sha256": CHECKPOINT_NAMES_SHA},
            "terminal_finalized": {"blockhash": END_BLOCK, "blockHeight": 89_511_500},
            "terminal_metadata": {
                "bucket": "mainnet-beta-ledger-us-ny5", "generation": "1633715441825988",
                "size": "10205180990", "crc32c": "DcbMdA==", "md5Hash": "vQRNPxA6/zvIRAPF3sQSjg==",
                "name": format!("99791404/hourly/snapshot-{END}-{END_ACCOUNTS}.tar.zst"),
            },
            "prior_terminal": receipt("terminal.json"),
            "prior_verification": receipt("verification-run-v1/completion.json"),
            "strict_overlap": receipt("overlap-comparison-v1/completion.json"),
            "publication_authorized": false, "replay_admitted": false,
            "intermediate_checkpoints": banks,
        });
        assert!(validate_source(&source).is_ok());
        source["finalized_extension"]["sha256"] = json!(PREPARATION_SHA);
        assert!(validate_source(&source).is_err());
        source["finalized_extension"]["sha256"] = json!(FINALIZED_EXTENSION_SHA);
        source["intermediate_checkpoints"][4]["slot_complete"] = json!(false);
        assert!(validate_source(&source).is_err());
        source["intermediate_checkpoints"][4]["slot_complete"] = json!(true);
        source["intermediate_checkpoints"][4]["last_blockhash"] = json!(END_BLOCK);
        assert!(validate_source(&source).is_err());
        source["intermediate_checkpoints"]
            .as_array_mut()
            .unwrap()
            .pop();
        assert!(validate_source(&source).is_err());
    }
}
