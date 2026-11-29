//! Derive a private, exact-width epoch 162 archive from a verified focused run.
mod private_epoch_prefix;

use anyhow::Result;
use private_epoch_prefix::{Scope, run};
use std::env;

const SCOPE: Scope<'static> = Scope {
    root: "/home/sol/.jetstreamer-private/epoch162-postboundary-replay-20261126-v1/private",
    epoch: 162,
    first: 69_984_000,
    terminal: 70_423_069,
    bootstrap: 69_983_760,
    bootstrap_hash: "3L1S15myC9s3LUY6yh6h5yMZhmC87miSMxvdrjXD85VP",
    terminal_hash: "7mxUref2z29aPMpsQvPnaqrMFqfih5kPchKu6m9recc6",
    worker_sha: "cf5fa883df75b23de82af52dc0e90c013f8e83397b445027e510a1137decc819",
    runtime: "solana-v1.5.6",
    runtime_revision: "01e4d0a1e9917701d1a148e1043b0ccf545c27f1",
};

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let [manifest_sha, allocation, floor] = args.as_slice() else {
        anyhow::bail!(
            "usage: jetstreamer-epoch162-prefix-extract MANIFEST_SHA256 MAX_OUTPUT_BYTES MIN_HOME_FREE_BYTES"
        );
    };
    println!(
        "{}",
        serde_json::to_string_pretty(&run(
            &SCOPE,
            manifest_sha,
            allocation.parse()?,
            floor.parse()?
        )?)?
    );
    Ok(())
}

#[test]
fn exact_epoch_prefix_excludes_every_private_verification_slot() -> Result<()> {
    private_epoch_prefix::check_exact_cut(&SCOPE, 7_070)
}
