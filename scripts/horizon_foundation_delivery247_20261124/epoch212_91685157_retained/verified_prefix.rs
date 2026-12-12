fn verified_91677935_prefix(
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
            && t["sha256"] == "0642cfaa7efc89d6b263b4c113f5b9aa1d898339cd35b1d7a9275edfc264a007"
            && r["full_poh"]["sha256"]
                == "37b92009dd0388f034937de07a6322599c47119133b5452e97fd9388ded187fe"
            && r["completion"]["sha256"]
                == "1fef24ae229985529c662d98673e6cc227179e9081dbec30ac03b9e460501961"
            && r["drain"] == profile["predecessor_poh_drain"]
            && r["drain"]["sha256"]
                == "a935bceb7eb8ee6ff115e2bfe4ac21d5f0517323dc1c28672099f66b37db10f9"
            && r["prior_strict_overlap"]["sha256"]
                == "779f8212811ef69388520439fc95166497db079e0c59e68b4269f8282bea9492",
        "prior retained receipt identity changed"
    );
    anyhow::ensure!(
        profile["predecessor_original_unit_succeeded"] == true
            && r["original_unit_succeeded"] == true
            && r["producer_invocation"] == "024f341b6d3f4cd8a813d94616f2e1c8"
            && r["full_poh_invocation"] == "58064d3f30da4758ab6b499da56705c2"
            && r["overlap_invocation"] == r["full_poh_invocation"]
            && terminal["launch"]["sha256"]
                == "59069e235162f889ebfd4c89349137520ea6dcd5f16bd80f6ec7b0fe03c8d3b6"
            && terminal["invocation_id"] == r["producer_invocation"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 91677935
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["failure"].is_null()
            && terminal["private_output"]["terminal_checkpoint"] == r["checkpoint"]
            && r["checkpoint"]["next_write_version"] == 92118811955u64
            && r["checkpoint"] == profile["checkpoint_obligations"]["91677935"]
            && r["checkpoint"]["slot"] == 91677935
            && r["checkpoint"]["slot_complete"] == true
            && r["checkpoint"].as_object().is_some_and(|m| m.len() == 10),
        "prior retained replay or warm checkpoint changed"
    );
    anyhow::ensure!(
        full["producer_invocation"] == r["producer_invocation"]
            && full["verifier_invocation"] == r["full_poh_invocation"]
            && full["terminal"] == *t
            && full["full_poh_verified"] == true
            && full["positions"] == 42394
            && full["blocks"] == 37000
            && full["skipped_slots"] == 5394
            && full["publication_authorized"] == false
            && completion["full_poh"] == r["full_poh"]
            && completion["strict_overlap"] == r["prior_strict_overlap"]
            && completion["strict_overlap_verified"] == true
            && completion["overlap_positions"] == 35508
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
                == "4ca63f8facb21a7b6d56ad5a4afe004ec354b8bbfad0d9479726716e98d72daf"
            && strict["predecessor_full_poh"]["sha256"]
                == "6cae9a4c7f7d0a736740caac62d53e58332f9eb94c7741a942145830e60a2dbf"
            && strict["predecessor_verified_drain"]["sha256"]
                == "e8d21661b5d661b77a21fa17e897170190b43e34ba80376d2d28341746ee9284"
            && strict["successor"] == *t
            && strict["successor_full_poh"] == r["full_poh"]
            && strict["successor_invocation"] == r["producer_invocation"]
            && strict["first_slot"] == 91635542
            && strict["last_slot"] == 91671049
            && strict["positions"] == 35508
            && strict["blocks"] == 31000
            && strict["skipped_slots"] == 4508
            && strict["raw_write_start"] == 92024232604u64
            && strict["raw_write_end_exclusive"] == 92103290853u64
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
                && q["last"] == 91677935
                && q["positions"] == 42394
                && q["blocks"] == 37000
                && q["skips"] == 5394
                && q["raw_write_start"] == 92024232604u64
                && q["raw_write_end_exclusive"] == 92118811955u64,
            "new strict extent or cursor changed"
        );
    }
    anyhow::ensure!(
        r["archive"] == terminal["private_output"]["archive"]
            && profile["strict_overlap_required"]["archive"] == r["archive"],
        "prior archive changed"
    );
    let expected: serde_json::Value = serde_json::from_slice(include_bytes!(
        "../epoch212_91685157_source/source-prospect.json"
    ))?;
    let mut cp = expected["known_checkpoints"].clone();
    cp["91677935"] = r["checkpoint"].clone();
    anyhow::ensure!(
        profile["checkpoint_obligations"] == cp && cp == expected["obligations"]
            && cp.as_object().is_some_and(|m| m.len() == 7
                && m.values()
                    .all(|row| row.as_object().is_some_and(|x| x.len() == 10)))
            && profile["strict_overlap_required"]["raw_write_end_exclusive"]
                == cp["91677935"]["next_write_version"]
            && profile["strict_overlap_required"]["raw_write_start"]
                == cp["91635541"]["next_write_version"]
            && r["strict_overlap_comparison_pending"] == true,
        "lost a checkpoint obligation or raw interval"
    );
    Ok(())
}
