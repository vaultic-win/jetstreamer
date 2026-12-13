//! Compile only into the private, source-pinned stock diagnostic overlay.
//! Observe the existing delta vector before accumulation, without changing it.
use crate::accounts_db::AccountsDb;
use solana_sdk::{account::AccountSharedData, genesis_config::ClusterType, hash::Hash, pubkey::Pubkey};
use std::{fs::{self, OpenOptions}, io::Write, os::unix::fs::OpenOptionsExt, path::Path};

pub const PRIOR: u64 = 99_695_959;
pub const PARENT: u64 = 99_695_960;
pub const CHILD: u64 = 99_695_961;
pub const TOKEN: &str = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-230-99698428-stock-diagnostic-v1047/trace";

pub fn save(slot: u64, kind: &str, bytes: &[u8]) {
    let cap = match (slot, kind) {
        (PRIOR, "leaves") | (PARENT, "leaves") => 1 << 25,
        (PARENT, "wire-hashes") => 3858 * 32,
        (CHILD, "wire-hashes") => 384 * 32,
        (PRIOR, "bank") | (PARENT, "bank") | (PARENT, "transaction") |
        (CHILD, "transaction") | (CHILD, "slot-hashes") => 4096,
        (99_665_644, "checkpoint") | (99_673_304, "checkpoint") |
        (99_681_184, "checkpoint") | (99_689_371, "checkpoint") => 4096,
        _ => panic!("unrecognized diagnostic output"),
    };
    assert!(!bytes.is_empty() && bytes.len() <= cap);
    let root = Path::new(ROOT);
    assert_eq!(root.canonicalize().unwrap(), root);
    let mut file = OpenOptions::new().create_new(true).write(true).mode(0o400)
        .open(root.join(format!("{}-{}", slot, kind))).unwrap();
    file.write_all(bytes).unwrap();
    file.sync_all().unwrap();
    fs::File::open(root).unwrap().sync_all().unwrap();
}

pub(crate) fn leaves(slot: u64, rows: &[(Pubkey, Hash)]) {
    if slot != PRIOR && slot != PARENT {
        return;
    }
    assert!(rows.len() <= (1 << 19));
    let mut ordered = rows.to_vec();
    ordered.sort_unstable_by_key(|r| r.0);
    assert!(ordered.windows(2).all(|w| w[0].0 < w[1].0));
    let mut data = Vec::with_capacity(ordered.len() * 64);
    for (key, h) in ordered {
        data.extend_from_slice(key.as_ref());
        data.extend_from_slice(h.as_ref());
    }
    save(slot, "leaves", &data);
}

// Use the same nominal parent slot for both state samples. The actual last
// modified slot is independent evidence and must not be substituted here.
pub(crate) fn nominal(account: &AccountSharedData, key: &Pubkey) -> Hash {
    AccountsDb::hash_account(PARENT, account, key, &ClusterType::MainnetBeta)
}
