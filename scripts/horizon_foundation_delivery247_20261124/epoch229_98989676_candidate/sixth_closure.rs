//! Sixth-generation terminal proof checked again before full PoH or strict comparison.
use anyhow::{Result, ensure};
use serde_json::Value;

pub(super) fn check(env: &Value, iid: &str, worker_digest: &str) -> Result<()> {
    ensure!(iid.len() == 32 && iid.bytes().all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c)),
            "invalid sixth invocation");
    let f = &env["sixth_causal_discriminator"];
    ensure!(env["worker_pid"].as_u64().is_some_and(|v| v > 1)
            && env["worker_executable"].as_str().is_some_and(|v| !v.is_empty())
            && worker_digest.len() == 64 && worker_digest.bytes().all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c))
            && env["worker_sha256"] == worker_digest
            && f["worker_sha256"] == worker_digest
            && f["worker_executable"] == env["worker_executable"]
            && f["worker_pid"] == env["worker_pid"] && f["producer_invocation_id"] == iid
            && f["schema"] == "foundation-229-bank98989675-causal-proof-v1"
            && f["source"]["sha256"] == "d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f"
            && f["stock_after_one_leaf_reinsertion"] == "Bov8UZcG4BrSCDhxuudgchSjVHa4zFQzy8xmwsSRwJ2x"
            && f["banks"].as_array().is_some_and(|b| b.len() == 2)
            && f["signed_sources"].as_array().is_some_and(|b| b.len() == 2)
            && f["independent_full_poh_required"] == true && f["publication_authorized"] == false,
            "missing sixth causal closure");
    for (i, slot, bank, poh) in [
        (0, 98989674, "AExXD7sF6mDBMoMs8VhhT9NY1FTJbKmHbEDV1sNdzKEx", "GAgrS8SnCJYskBPMvjHv4LGy3WVLCkmXTf85pYg3kStw"),
        (1, 98989675, "DT4qp8nTipZ3spEZp3v5xnQUs2exWbYVhegRSGF8yqfh", "C8i6MaXvDGPaPDYVMQGKfgLkSNaK8RA3TFt4EunzAS6d"),
    ] {
        let b = &f["banks"][i];
        ensure!(b["slot"] == slot && b["bank_hash"] == bank && b["last_blockhash"] == poh,
                "sixth Bank evidence differs");
    }
    let a = &f["signed_archive_witnesses"];
    for (i, name, slot, index, sha) in [
        (0, "token", 98989675, 469, "a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87"),
        (1, "vote", 98989676, 0, "25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697"),
    ] {
        let t = &a[name];
        ensure!(t["slot"] == slot && t["block_transaction_index"] == index
                && t["fee"] == 5000 && t["status"] == "success" && t["wire_sha256"] == sha
                && f["signed_sources"][i]["sha256"] == sha, "sixth signed transaction differs");
    }
    ensure!(a["entry_and_ordinal_within_entry"][1][0] == 98989676
            && a["entry_and_ordinal_within_entry"][1][1] == 3
            && a["entry_and_ordinal_within_entry"][1][2] == 0,
            "sixth vote entry differs");
    Ok(())
}
