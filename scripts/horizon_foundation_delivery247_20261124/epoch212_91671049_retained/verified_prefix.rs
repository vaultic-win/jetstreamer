fn verified_91664048_prefix(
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
            && t["sha256"] == "b3ed1a715b0984118562e1181a36f22446ff36658a2cc8c49e7a8a0477dff500"
            && r["full_poh"]["sha256"]
                == "3029d5e75b98fc250173d219fbb0e32f8499bd751d08e42cdd9c2542e0be011f"
            && r["completion"]["sha256"]
                == "15ea65b1164ec2d5f22cb3d50c899b64b56a7be1586211671aac5c049f779397"
            && r["drain"] == profile["predecessor_poh_drain"]
            && r["drain"]["sha256"]
                == "c9cb93fb9241fe012c4a1b211d0a6faf432cdad099dbdac84ff07b96ac2107fb"
            && r["prior_strict_overlap"]["sha256"]
                == "833b0c4b1fb91f0564f990f82e35fed4d7f24645d919f7316fb75e766e080e9e",
        "prior retained receipt identity changed"
    );
    anyhow::ensure!(
        profile["predecessor_original_unit_succeeded"] == true
            && r["original_unit_succeeded"] == true
            && r["producer_invocation"] == "35163de6748c444593bfbac6e7449cc6"
            && r["full_poh_invocation"] == "dca29350101f44bdbfb8fe3927cc94c2"
            && r["overlap_invocation"] == r["full_poh_invocation"]
            && terminal["invocation_id"] == r["producer_invocation"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == 91664048
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["failure"].is_null()
            && terminal["private_output"]["terminal_checkpoint"] == r["checkpoint"]
            && r["checkpoint"]["next_write_version"] == 92087357381u64,
        "prior retained replay or warm checkpoint changed"
    );
    anyhow::ensure!(
        full["producer_invocation"] == r["producer_invocation"]
            && full["verifier_invocation"] == r["full_poh_invocation"]
            && full["terminal"] == *t
            && full["full_poh_verified"] == true
            && full["positions"] == 28507
            && full["blocks"] == 24900
            && full["skipped_slots"] == 3607
            && full["publication_authorized"] == false
            && completion["full_poh"] == r["full_poh"]
            && completion["strict_overlap"] == r["prior_strict_overlap"]
            && completion["strict_overlap_verified"] == true
            && completion["overlap_positions"] == 21366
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
            && strict["successor"] == *t
            && strict["successor_full_poh"] == r["full_poh"]
            && strict["successor_invocation"] == r["producer_invocation"]
            && strict["first_slot"] == 91635542
            && strict["last_slot"] == 91656907
            && strict["positions"] == 21366
            && strict["blocks"] == 18700
            && strict["skipped_slots"] == 2666
            && strict["raw_write_start"] == 92024232604u64
            && strict["raw_write_end_exclusive"] == 92071525255u64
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
                && q["last"] == 91664048
                && q["positions"] == 28507
                && q["blocks"] == 24900
                && q["skips"] == 3607
                && q["raw_write_start"] == 92024232604u64
                && q["raw_write_end_exclusive"] == 92087357381u64,
            "new strict extent or cursor changed"
        );
    }
    anyhow::ensure!(
        r["archive"] == terminal["private_output"]["archive"]
            && profile["strict_overlap_required"]["archive"] == r["archive"],
        "prior archive changed"
    );
    Ok(())
}
