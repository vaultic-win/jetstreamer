fn verified_91671049_prefix(
    profile: &serde_json::Value,
    terminal: &serde_json::Value,
    full: &serde_json::Value,
    completion: &serde_json::Value,
    drain: &serde_json::Value,
    strict: &serde_json::Value,
) -> anyhow::Result<()> {
    let r = &profile["verified_overlap"];
    let t = &profile["predecessor_terminal"];
    anyhow::ensure!(
        r["terminal"] == *t
            && t["sha256"] == "4ca63f8facb21a7b6d56ad5a4afe004ec354b8bbfad0d9479726716e98d72daf"
            && r["full_poh"]["sha256"]
                == "6cae9a4c7f7d0a736740caac62d53e58332f9eb94c7741a942145830e60a2dbf"
            && r["completion"]["sha256"]
                == "7a20dcffd1ead56f47d79ef80c2f5e97daf71a171050a275f6da56d5f9d4be6f"
            && r["drain"] == profile["predecessor_poh_drain"]
            && r["drain"]["sha256"]
                == "e8d21661b5d661b77a21fa17e897170190b43e34ba80376d2d28341746ee9284"
            && r["prior_strict_overlap"]["sha256"]
                == "fb4527436d551e445874d5d9d94b35d333ebc2a77ab9abc17b6295f1b42e865b",
        "prior retained receipt identity changed"
    );
    anyhow::ensure!(
        profile["predecessor_original_unit_succeeded"] == true
            && r["original_unit_succeeded"] == true
            && r["producer_invocation"] == "ea8dbdfa155647869c998f9666a76744"
            && r["full_poh_invocation"] == "84591dd139134e7d89751a006b09bab9"
            && r["overlap_invocation"] == r["full_poh_invocation"]
            && terminal["launch"]["sha256"]
                == "cfe0980a3244368f9dee51c78906167fcdef0758cedf77ae48dd494bac5df363"
            && terminal["invocation_id"] == r["producer_invocation"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 91671049
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["failure"].is_null()
            && terminal["private_output"]["terminal_checkpoint"] == r["checkpoint"]
            && r["checkpoint"]["next_write_version"] == 92103290853u64
            && r["checkpoint"]["bank_hash"] == "D7TFENa6r2TqXGtbCwhUVxwaWR5TMqR1s3zbfuqJoTR9"
            && r["checkpoint"]["accounts_hash"] == "32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR"
            && r["checkpoint"]["last_blockhash"] == "7x5nFEx6fbqx6ysMANxSvbbnci4vabY3xp4T94JoHenh"
            && r["checkpoint"]["slot"] == 91671049
            && r["checkpoint"]["slot_complete"] == true
            && r["checkpoint"]["tick_height"] == 5866947200u64
            && r["checkpoint"]["write_count"] == 168
            && r["checkpoint"]["capitalization"] == 501828370998159762u64
            && r["checkpoint"]["transaction_count"] == 24012347723u64
            && r["checkpoint"].as_object().is_some_and(|m| m.len() == 10),
        "prior retained replay or warm checkpoint changed"
    );
    anyhow::ensure!(
        full["producer_invocation"] == r["producer_invocation"]
            && full["verifier_invocation"] == r["full_poh_invocation"]
            && full["terminal"] == *t
            && full["full_poh_verified"] == true
            && full["positions"] == 35508
            && full["blocks"] == 31000
            && full["skipped_slots"] == 4508
            && full["publication_authorized"] == false
            && completion["full_poh"] == r["full_poh"]
            && completion["strict_overlap"] == r["prior_strict_overlap"]
            && completion["strict_overlap_verified"] == true
            && completion["overlap_positions"] == 28507
            && drain["completion"] == r["completion"]
            && drain["launch"] == full["launch"]
            && drain["verifier_invocation"] == full["verifier_invocation"]
            && drain["guarded_producer_closed"] == true
            && drain["pid1_success_cursor"]
                .as_str()
                .is_some_and(|v| v.starts_with("s=") && v.contains(";b="))
            && drain["publication_authorized"] == false,
        "missing prior full PoH or actual drain"
    );
    for (key, value) in full
        .as_object()
        .ok_or_else(|| anyhow::anyhow!("full PoH document"))?
    {
        if key != "schema" {
            anyhow::ensure!(
                completion.get(key) == Some(value),
                "changed prior PoH {key}"
            );
        }
    }
    anyhow::ensure!(
        strict["strict_overlap_accepted"] == true
            && strict["predecessor"]["sha256"]
                == "b3ed1a715b0984118562e1181a36f22446ff36658a2cc8c49e7a8a0477dff500"
            && strict["predecessor_full_poh"]["sha256"]
                == "3029d5e75b98fc250173d219fbb0e32f8499bd751d08e42cdd9c2542e0be011f"
            && strict["predecessor_verified_drain"]["sha256"]
                == "c9cb93fb9241fe012c4a1b211d0a6faf432cdad099dbdac84ff07b96ac2107fb"
            && strict["successor"] == *t
            && strict["successor_full_poh"] == r["full_poh"]
            && strict["successor_invocation"] == r["producer_invocation"]
            && strict["first_slot"] == 91635542
            && strict["last_slot"] == 91664048
            && strict["positions"] == 28507
            && strict["blocks"] == 24900
            && strict["skipped_slots"] == 3607
            && strict["raw_write_start"] == 92024232604u64
            && strict["raw_write_end_exclusive"] == 92087357381u64
            && strict["successor_archive"] == terminal["private_output"]["archive"]
            && strict["publication_authorized"] == false,
        "prior strict prefix changed"
    );
    for key in ["archive", "manifest"] {
        anyhow::ensure!(
            full[key] == terminal["private_output"][key],
            "prior output identity changed"
        );
    }
    for q in [r, &profile["strict_overlap_required"]] {
        anyhow::ensure!(
            q["first"] == 91635542
                && q["last"] == 91671049
                && q["positions"] == 35508
                && q["blocks"] == 31000
                && q["skips"] == 4508
                && q["raw_write_start"] == 92024232604u64
                && q["raw_write_end_exclusive"] == 92103290853u64,
            "new strict extent or cursor changed"
        );
    }
    anyhow::ensure!(
        r["archive"] == terminal["private_output"]["archive"]
            && profile["strict_overlap_required"]["archive"] == r["archive"],
        "prior archive changed"
    );
    let expected: serde_json::Value = serde_json::from_slice(include_bytes!(
        "../../../jetstreamer-node/src/epoch212_presence/91677935-source-prospect.json"
    ))?;
    let mut cp = expected["known_checkpoints"].clone();
    cp["91671049"] = r["checkpoint"].clone();
    anyhow::ensure!(
        profile["checkpoint_obligations"] == cp
            && cp.as_object().is_some_and(|m| m.len() == 6
                && m.values()
                    .all(|row| row.as_object().is_some_and(|x| x.len() == 10)))
            && profile["strict_overlap_required"]["raw_write_end_exclusive"]
                == cp["91671049"]["next_write_version"]
            && profile["strict_overlap_required"]["raw_write_start"]
                == cp["91635541"]["next_write_version"]
            && r["strict_overlap_comparison_pending"] == true,
        "lost a checkpoint obligation or raw interval"
    );
    Ok(())
}
