//! Fifth-generation terminal proof checked again before full PoH or strict comparison.
use anyhow::{Result, ensure};
use serde_json::Value;

pub(super) fn check(env: &Value, iid: &str, worker_digest: &str) -> Result<()> {
    ensure!(iid.len() == 32 && iid.bytes().all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c)),
            "invalid fifth invocation");
    let f = &env["fifth_causal_discriminator"];
    ensure!(env["worker_pid"].as_u64().is_some_and(|v| v > 1)
            && env["worker_executable"].as_str().is_some_and(|v| !v.is_empty())
            && env["worker_sha256"] == worker_digest
            && f["worker_sha256"] == worker_digest
            && f["worker_executable"] == env["worker_executable"]
            && f["worker_pid"] == env["worker_pid"] && f["producer_invocation_id"] == iid
            && f["schema"] == "foundation-229-bank98989414-causal-proof-v1"
            && f["source"]["sha256"] == "daff47abdd40ef71c0bfcca094bd266ff1ea9e71d237546bddab54bb03678bec"
            && f["stock_after_one_leaf_reinsertion"] == "7qTbT7kUJeJUKwVos7cpAy7tjfvRQWvTgjANga84MirX"
            && f["banks"].as_array().is_some_and(|b| b.len() == 2)
            && f["signed_sources"].as_array().is_some_and(|b| b.len() == 2)
            && f["independent_full_poh_required"] == true && f["publication_authorized"] == false,
            "missing fifth causal closure");
    for (i, slot, bank, poh) in [
        (0, 98989413, "2pVMWmNKEhDqo3Pnr1oMuuaLyS7GiTVUUJ9ehcB6NgiC", "6Lutn9ScbWr1orRLdF2xMzbF7tTb96wGpQgbJs7XzuM5"),
        (1, 98989414, "7NDLPp5zZ4He23UEmFYivFb5Ke5iYyzjJ9NNuxukjZGW", "ARMKS2NqF8ZBeNQ71vbqfD2jZiX66BeUG7yeRtxWMsxz"),
    ] {
        let b = &f["banks"][i];
        ensure!(b["slot"] == slot && b["bank_hash"] == bank && b["last_blockhash"] == poh,
                "fifth Bank evidence differs");
    }
    let a = &f["signed_archive_witnesses"];
    for (i, name, slot, index, sha) in [
        (0, "token", 98989414, 97, "70096c28ed5b6a891619aa3e786f86af0c90309da6a057d8a2f47c694029c99d"),
        (1, "vote", 98989415, 342, "7e986047b403b15cb6f9afbe8e31f19654eb2e87b1fb324cdcf5f9b84aea8a49"),
    ] {
        let t = &a[name];
        ensure!(t["slot"] == slot && t["block_transaction_index"] == index
                && t["fee"] == 5000 && t["status"] == "success" && t["wire_sha256"] == sha
                && f["signed_sources"][i]["sha256"] == sha, "fifth signed transaction differs");
    }
    ensure!(a["entry_and_ordinal_within_entry"][1][0] == 98989415
            && a["entry_and_ordinal_within_entry"][1][1] == 231,
            "fifth vote entry differs");
    Ok(())
}
