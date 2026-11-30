//! Derive the private epoch 271 archive without its epoch 272 verification tail.
mod private_epoch_prefix;

use anyhow::{Result, ensure};
use private_epoch_prefix::{Scope, run};
use std::env;

const ORIGINAL_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-full-v1/output";
const TAIL_V2_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2/output";
const TAIL_V3_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3/output";

fn scope<'a>(root: &'static str, worker_sha: &'a str) -> Scope<'a> {
    Scope {
        root,
        epoch: 271,
        first: 117_072_000,
        terminal: 117_515_824,
        bootstrap: 117_070_995,
        bootstrap_hash: "EifesC7yYAkAU5AmJHXCh2oz7jjVo3SEzntLSsCYep8k",
        terminal_hash: "7tSMYJiQq4tsgVWiSL8UmCjCfXJ2uuwoBwdHQfm3qGCb",
        worker_sha,
        runtime: "solana-v1.8.14",
        runtime_revision: "9c01d90c709cc2208dbbfedb12705bbaee320c91",
    }
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let (root, operands) = match args.as_slice() {
        [mode, rest @ ..] if mode == "--tail-v2" => (TAIL_V2_ROOT, rest),
        [mode, rest @ ..] if mode == "--tail-v3" => (TAIL_V3_ROOT, rest),
        rest => (ORIGINAL_ROOT, rest),
    };
    let [manifest_sha, worker_sha, allocation, floor] = operands else {
        anyhow::bail!(
            "usage: jetstreamer-epoch271-prefix-extract [--tail-v2|--tail-v3] MANIFEST_SHA256 WORKER_SHA256 MAX_OUTPUT_BYTES MIN_HOME_FREE_BYTES"
        );
    };
    ensure!(
        worker_sha.len() == 64
            && worker_sha
                .bytes()
                .all(|byte| byte.is_ascii_digit() || matches!(byte, b'a'..=b'f')),
        "supply the sealed replay worker SHA-256"
    );
    let evidence = run(
        &scope(root, worker_sha),
        manifest_sha,
        allocation.parse()?,
        floor.parse()?,
    )?;
    println!("{}", serde_json::to_string_pretty(&evidence)?);
    Ok(())
}

#[test]
fn exact_epoch_prefix_excludes_all_epoch_272_slots() -> Result<()> {
    private_epoch_prefix::check_exact_cut(
        &scope(TAIL_V3_ROOT, "unused in the archive fixture"),
        11_825,
    )
}
