//! Private v1.6.25 replay from the retained epoch 227 bootstrap to its hourly checkpoint.

use std::{env, fs, os::unix::fs::MetadataExt, path::Path};

use jetstreamer_node::segment_manifest::sha256_hex_string;
use solana_hash::Hash;

use crate::{compatibility, historical, historical::HistoricalCheckpoint};

#[cfg(any(
    feature = "epoch227-v1-6-25-adjacent-98148166",
    feature = "epoch227-v1-6-25-adjacent-98155903",
    feature = "epoch227-v1-6-25-adjacent-98163407",
    feature = "epoch227-v1-6-25-retained-98170549",
    feature = "epoch227-v1-6-25-retained-98178132",
    feature = "epoch227-v1-6-25-retained-98186081",
    feature = "epoch227-v1-6-25-retained-98233224",
    feature = "epoch227-v1-6-25-retained-98241655",
    feature = "epoch227-v1-6-25-retained-98249569",
    feature = "epoch227-v1-6-25-retained-98257605",
    feature = "epoch227-v1-6-25-retained-98265248",
))]
pub(crate) mod adjacent;

#[cfg(any(feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
mod retained_98249569;
#[cfg(feature = "epoch227-v1-6-25-retained-98257605")]
mod retained_98257605;
#[cfg(feature = "epoch227-v1-6-25-retained-98265248")]
mod retained_98265248;

#[cfg(all(any(feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"), any(
    feature = "epoch227-v1-6-25-checkpoint-98103492",
    feature = "epoch227-v1-6-25-checkpoint-98103492-repair",
    feature = "epoch227-v1-6-25-checkpoint-98111185",
    feature = "epoch227-v1-6-25-checkpoint-98118328",
    feature = "epoch227-v1-6-25-checkpoint-98125998",
    feature = "epoch227-v1-6-25-checkpoint-98133478",
    feature = "epoch227-v1-6-25-checkpoint-98140845",
    feature = "epoch227-v1-6-25-adjacent-98148166",
    feature = "epoch227-v1-6-25-adjacent-98155903",
    feature = "epoch227-v1-6-25-adjacent-98163407",
    feature = "epoch227-v1-6-25-retained-98170549",
    feature = "epoch227-v1-6-25-retained-98178132",
    feature = "epoch227-v1-6-25-retained-98186081",
    feature = "epoch227-v1-6-25-retained-98233224",
    feature = "epoch227-v1-6-25-retained-98241655",
)))]
compile_error!("select only one epoch227 endpoint feature");
#[cfg(all(feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605"))]
compile_error!("select only one retained epoch227 endpoint");
#[cfg(all(feature = "epoch227-v1-6-25-retained-98265248", any(feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98249569")))]
compile_error!("select only one retained epoch227 endpoint");

const EXTENDED: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98103492");
const BOUND_REPAIR: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98103492-repair");
const NEXT_WINDOW: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98111185");
const FOLLOWING_WINDOW: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98118328");
const WINDOW_98125998: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98125998");
const WINDOW_98133478: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98133478");
const ADJACENT: bool = cfg!(feature = "epoch227-v1-6-25-adjacent-98148166");
const ADJACENT_98155903: bool = cfg!(feature = "epoch227-v1-6-25-adjacent-98155903");
const ADJACENT_98163407: bool = cfg!(feature = "epoch227-v1-6-25-adjacent-98163407");
const RETAINED_98170549: bool = cfg!(feature = "epoch227-v1-6-25-retained-98170549");
const RETAINED_98178132: bool = cfg!(feature = "epoch227-v1-6-25-retained-98178132");
const RETAINED_98186081: bool = cfg!(feature = "epoch227-v1-6-25-retained-98186081");
const RETAINED_98233224: bool = cfg!(feature = "epoch227-v1-6-25-retained-98233224");
const RETAINED_98241655: bool = cfg!(feature = "epoch227-v1-6-25-retained-98241655");
const RETAINED_98249569: bool = cfg!(feature = "epoch227-v1-6-25-retained-98249569");
const RETAINED_98257605: bool = cfg!(feature = "epoch227-v1-6-25-retained-98257605");
const RETAINED_98265248: bool = cfg!(feature = "epoch227-v1-6-25-retained-98265248");
const BOOTSTRAP_98217355: bool = RETAINED_98233224 || RETAINED_98241655 || RETAINED_98249569 || RETAINED_98257605 || RETAINED_98265248;
const ACCOUNTS_HASH_98233224: &str = "B7eSQFEBXvV4nFWLG3jGo4413P4BKayVjiRxz1Xd5tnc";
const BLOCKHASH_98233224: &str = "AhZdV3aaCZAtWjjpNM3GEy3EmMjkfzSYHR35rPewrfXB";
const BOOTSTRAP_98155903: bool = ADJACENT_98163407 || RETAINED_98170549 || RETAINED_98178132 || RETAINED_98186081;
#[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
const OVERLAP_SLOT: u64 = if RETAINED_98265248 {
    98_257_605
} else if RETAINED_98257605 {
    98_249_569
} else if RETAINED_98249569 {
    98_241_655
} else if RETAINED_98241655 {
    98_233_224
} else if RETAINED_98233224 {
    98_225_281
} else if RETAINED_98186081 {
    98_178_132
} else if RETAINED_98178132 {
    98_170_549
} else {
    98_163_407
};
const WINDOW_98140845: bool = cfg!(feature = "epoch227-v1-6-25-checkpoint-98140845");
pub(crate) const CAPABILITY_ARG: &str = if RETAINED_98265248 {
    "--epoch227-98265248-retained-capability"
} else if RETAINED_98257605 {
    "--epoch227-98257605-retained-capability"
} else if RETAINED_98249569 {
    "--epoch227-98249569-retained-capability"
} else if RETAINED_98241655 {
    "--epoch227-98241655-retained-capability"
} else if RETAINED_98233224 {
    "--epoch227-98233224-retained-capability"
} else if RETAINED_98186081 {
    "--epoch227-98186081-capability"
} else if RETAINED_98178132 {
    "--epoch227-98178132-capability"
} else if RETAINED_98170549 {
    "--epoch227-98170549-capability"
} else if ADJACENT_98163407 {
    "--epoch227-98163407-capability"
} else if ADJACENT_98155903 {
    "--epoch227-98155903-capability"
} else if ADJACENT {
    "--epoch227-98148166-capability"
} else if WINDOW_98140845 {
    "--epoch227-98140845-capability"
} else if WINDOW_98133478 {
    "--epoch227-98133478-capability"
} else if WINDOW_98125998 {
    "--epoch227-98125998-capability"
} else if FOLLOWING_WINDOW {
    "--epoch227-98118328-capability"
} else if NEXT_WINDOW {
    "--epoch227-98111185-capability"
} else if BOUND_REPAIR {
    "--epoch227-98103492-repair-capability"
} else if EXTENDED {
    "--epoch227-98103492-capability"
} else {
    "--epoch227-98095759-capability"
};
const BOOTSTRAP: u64 = if BOOTSTRAP_98217355 {
    98_217_355
} else if BOOTSTRAP_98155903 {
    98_155_903
} else if ADJACENT_98155903 {
    98_148_166
} else if ADJACENT {
    98_140_845
} else {
    98_063_464
};
const FIRST_ARCHIVE_SLOT: u64 = if BOOTSTRAP_98217355 || ADJACENT || ADJACENT_98155903 || BOOTSTRAP_98155903 {
    BOOTSTRAP + 1
} else {
    98_064_000
};
const PRIOR_END: u64 = 98_095_759;
const PRIOR_ACCOUNTS_HASH: &str = "4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg";
const PRIOR_BLOCKHASH: &str = "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ";
const REPAIR_END: u64 = 98_103_492;
const REPAIR_ACCOUNTS_HASH: &str = "BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB";
const REPAIR_BLOCKHASH: &str = "7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT";
const NEXT_END: u64 = 98_111_185;
const NEXT_ACCOUNTS_HASH: &str = "9xe79aZqFEQHSMhPH6AGjxoPzmmCBvRPCmJ8vWUqKdhV";
const NEXT_BLOCKHASH: &str = "6AWbGaBSDZngx78WNTxakdPvZyz66CJbt2CxtjkAGxNz";
const FOLLOWING_END: u64 = 98_118_328;
const FOLLOWING_ACCOUNTS_HASH: &str = "9XbkdN33j5DFHWZjLXw1uDQkh6fxHAgMdfsL3Mc7X6sh";
const FOLLOWING_BLOCKHASH: &str = "7LA8VSJbkSdM7UPNL4W2e8LovzXZxxmdeEahocwUsHjK";
const PREVIOUS_END: u64 = 98_125_998;
const PREVIOUS_ACCOUNTS_HASH: &str = "3tts4nryVCV8MQbmVcJbgyGyJtGENeX4MtATaunDJG6q";
const PREVIOUS_BLOCKHASH: &str = "9CZypmwoMpuxQCM3z3bQHSnGparSs4dKBW1BHykcjxD3";
const WINDOW_98133478_END: u64 = 98_133_478;
const WINDOW_98133478_ACCOUNTS_HASH: &str = "3dKNe3J9L62WvNP5n99p1iUF4XYusHX14iNEkg7SMEKw";
const WINDOW_98133478_BLOCKHASH: &str = "8CdRdVgEThoGb1krwjumGrKbBCu6N9MnK2DrWCju4F6E";
const END: u64 = if RETAINED_98265248 {
    98_265_248
} else if RETAINED_98257605 {
    98_257_605
} else if RETAINED_98249569 {
    98_249_569
} else if RETAINED_98241655 {
    98_241_655
} else if RETAINED_98233224 {
    98_233_224
} else if RETAINED_98186081 {
    98_186_081
} else if RETAINED_98178132 {
    98_178_132
} else if RETAINED_98170549 {
    98_170_549
} else if ADJACENT_98163407 {
    98_163_407
} else if ADJACENT_98155903 {
    98_155_903
} else if ADJACENT {
    98_148_166
} else if WINDOW_98140845 {
    98_140_845
} else if WINDOW_98133478 {
    WINDOW_98133478_END
} else if WINDOW_98125998 {
    PREVIOUS_END
} else if FOLLOWING_WINDOW {
    FOLLOWING_END
} else if NEXT_WINDOW {
    NEXT_END
} else if EXTENDED {
    REPAIR_END
} else {
    PRIOR_END
};
const ACCOUNTS_HASH: &str = if RETAINED_98265248 {
    "DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV"
} else if RETAINED_98257605 {
    "F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs"
} else if RETAINED_98249569 {
    "BGVNXimwHteg8gfuhQmLK3nDcx3364kpkEV2tTKYDnds"
} else if RETAINED_98241655 {
    "13vB72uCUtzSN123HA2EGt9foP3Y8hMfd7YtUxL2bQuB"
} else if RETAINED_98233224 {
    ACCOUNTS_HASH_98233224
} else if RETAINED_98186081 {
    "A6cjhemhtY3vWHZ1BHAsuHVC6zRzkv4yQT8gYwV2ARu3"
} else if RETAINED_98178132 {
    "5XJeWShpdaYFHRvLb6PsmTqMQ1aRrfRKvFo1FxQW8vt"
} else if RETAINED_98170549 {
    "2PPjavsUQk7jCz8xbJiGFG3AGxgcut5TYyLaUrXSVrnL"
} else if ADJACENT_98163407 {
    "2imhM9KbgYLnChgraFHUkgXUUBPfnRxCWbgDFSCy5xrq"
} else if ADJACENT_98155903 {
    "DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D"
} else if ADJACENT {
    "EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH"
} else if WINDOW_98140845 {
    "5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH"
} else if WINDOW_98133478 {
    WINDOW_98133478_ACCOUNTS_HASH
} else if WINDOW_98125998 {
    PREVIOUS_ACCOUNTS_HASH
} else if FOLLOWING_WINDOW {
    FOLLOWING_ACCOUNTS_HASH
} else if NEXT_WINDOW {
    NEXT_ACCOUNTS_HASH
} else if EXTENDED {
    REPAIR_ACCOUNTS_HASH
} else {
    PRIOR_ACCOUNTS_HASH
};
const BLOCKHASH: &str = if RETAINED_98265248 {
    "Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH"
} else if RETAINED_98257605 {
    "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW"
} else if RETAINED_98249569 {
    "3BPcKjXbmZPqUN7F9kd8htd27XwxYZJmGena9mFU2nPT"
} else if RETAINED_98241655 {
    "HJfPTKk9VGiecEovDuhY7KQ9HjwHKyLy2thwyWTMmzk7"
} else if RETAINED_98233224 {
    BLOCKHASH_98233224
} else if RETAINED_98186081 {
    "BBm6d8qvQ8BobBRhwbfTov6eVakF3aYPxY365AeQycr7"
} else if RETAINED_98178132 {
    "GA24ijbYeKZLK2sL45Xd5ysbFUwifHEPxmBD2gXEHjL3"
} else if RETAINED_98170549 {
    "CkCu7X1NfBQXnUX2nRaLDpbpH926QLMSX9Ndmti4nxt1"
} else if ADJACENT_98163407 {
    "97Z8wnRB8KSLkJ8xjecvnM5LsFktyx5yCNFjWivf2DWw"
} else if ADJACENT_98155903 {
    "CxG5PttMyQBJHUMsPDuqAFPZMDt8i7g7EHtHFZ1StrEQ"
} else if ADJACENT {
    "8QQPKgUTmoeFHspPQCMH81K7bnS17enPH8bzs9oqA1vV"
} else if WINDOW_98140845 {
    "7bvf5y6jqGRc2XPpUA2CjcLjuZpw9TzzByxoZTh3Ghdi"
} else if WINDOW_98133478 {
    WINDOW_98133478_BLOCKHASH
} else if WINDOW_98125998 {
    PREVIOUS_BLOCKHASH
} else if FOLLOWING_WINDOW {
    FOLLOWING_BLOCKHASH
} else if NEXT_WINDOW {
    NEXT_BLOCKHASH
} else if EXTENDED {
    REPAIR_BLOCKHASH
} else {
    PRIOR_BLOCKHASH
};
const ROOT: &str = if RETAINED_98265248 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1"
} else if RETAINED_98257605 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1"
} else if RETAINED_98249569 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1"
} else if RETAINED_98241655 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1"
} else if RETAINED_98233224 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98233224-v1"
} else if RETAINED_98186081 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98186081-v1"
} else if RETAINED_98178132 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98178132-v1"
} else if RETAINED_98170549 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98170549-v1"
} else if ADJACENT_98163407 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98163407-v1"
} else if ADJACENT_98155903 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98155903-v1"
} else if ADJACENT {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98148166-v1"
} else if WINDOW_98140845 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98140845-v1"
} else if WINDOW_98133478 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98133478-v1"
} else if WINDOW_98125998 {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98125998-v1"
} else if FOLLOWING_WINDOW {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98118328-v1"
} else if NEXT_WINDOW {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98111185-v1"
} else if BOUND_REPAIR {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-repair-v1"
} else if EXTENDED {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1"
} else {
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1"
};
const SNAPSHOT: &str = if BOOTSTRAP_98217355 {
    "/home/ubuntu/.jetstreamer-private/epoch227-98217355-single-copy-bootstrap-intake-v1/snapshot-98217355-GMLRDt8rv3XhPHMeYmPq1d2pvHR3sKHz7MRfig37v9Wx.tar.zst"
} else if BOOTSTRAP_98155903 {
    concat!(
        "/home/ubuntu/.jetstreamer-private/epoch227-98163407-metadata.esacruta/227-intake/",
        "snapshot-98155903-DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D.tar.zst"
    )
} else if ADJACENT_98155903 {
    concat!(
        "/home/ubuntu/.jetstreamer-private/foundation-227-post98148166-source.Uz5UXEIp/227-intake/",
        "snapshot-98148166-EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH.tar.zst"
    )
} else if ADJACENT {
    concat!(
        "/home/ubuntu/.jetstreamer-private/foundation-227-266-successor-source.mb2z2zhf/227-intake/",
        "snapshot-98140845-5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH.tar.zst"
    )
} else {
    concat!(
        "/var/lib/jetstreamer/horizon-stage227-bootstrap-dcaafc6-v1/",
        "snapshot-98063464-4TaJaC5esCEWtHp5Fay2aMS9XjA1o9bwQthcvBeSyYbR.tar.zst"
    )
};
const SNAPSHOT_BYTES: u64 = if BOOTSTRAP_98217355 {
    10_215_888_051
} else if BOOTSTRAP_98155903 {
    10_022_518_890
} else if ADJACENT_98155903 {
    10_001_342_477
} else if ADJACENT {
    9_983_573_234
} else {
    10_261_480_487
};
const CHECKPOINTS: &str = if RETAINED_98265248 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98257605 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98249569 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98241655 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98233224 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98186081 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98186081-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98178132 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98178132-runtime-inputs-v1/epoch-hashes.txt"
} else if RETAINED_98170549 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98170549-runtime-inputs-v1/epoch-hashes.txt"
} else if ADJACENT_98163407 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98163407-runtime-inputs-v1/epoch-hashes.txt"
} else if ADJACENT_98155903 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98155903-runtime-inputs-v1/epoch-hashes.txt"
} else if ADJACENT {
    "/var/lib/jetstreamer/horizon227-checkpoint-98148166-runtime-inputs-v1/epoch-hashes.txt"
} else if WINDOW_98140845 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98140845-runtime-inputs-v1/epoch-hashes.txt"
} else if WINDOW_98133478 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98133478-runtime-inputs-v1/epoch-hashes.txt"
} else if WINDOW_98125998 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98125998-runtime-inputs-v1/epoch-hashes.txt"
} else if FOLLOWING_WINDOW {
    "/var/lib/jetstreamer/horizon227-checkpoint-98118328-runtime-inputs-v1/epoch-hashes.txt"
} else if NEXT_WINDOW {
    "/var/lib/jetstreamer/horizon227-checkpoint-98111185-runtime-inputs-v1/epoch-hashes.txt"
} else if EXTENDED {
    "/var/lib/jetstreamer/horizon227-checkpoint-98103492-runtime-inputs-v1/epoch-hashes.txt"
} else {
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-inputs-v1/epoch-hashes.txt"
};
const CHECKPOINT_CONTENT: &str = concat!(
    "snapshot-98063464-4TaJaC5esCEWtHp5Fay2aMS9XjA1o9bwQthcvBeSyYbR.tar.zst\n",
    "snapshot-98095759-4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg.tar.zst\n"
);
const CHECKPOINT_TAIL: &str =
    "snapshot-98103492-BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB.tar.zst\n";
const NEXT_CHECKPOINT_TAIL: &str =
    "snapshot-98111185-9xe79aZqFEQHSMhPH6AGjxoPzmmCBvRPCmJ8vWUqKdhV.tar.zst\n";
const FOLLOWING_CHECKPOINT_TAIL: &str =
    "snapshot-98118328-9XbkdN33j5DFHWZjLXw1uDQkh6fxHAgMdfsL3Mc7X6sh.tar.zst\n";
const CHECKPOINT_98125998: &str =
    "snapshot-98125998-3tts4nryVCV8MQbmVcJbgyGyJtGENeX4MtATaunDJG6q.tar.zst\n";
const CHECKPOINT_98133478: &str =
    "snapshot-98133478-3dKNe3J9L62WvNP5n99p1iUF4XYusHX14iNEkg7SMEKw.tar.zst\n";
const CHECKPOINT_98140845: &str =
    "snapshot-98140845-5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH.tar.zst\n";
const EXPECTED_WORKER: Option<&str> = option_env!("JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256");

fn arguments() -> [String; 8] {
    [
        "227".into(),
        format!("{ROOT}/ledger"),
        "--verify".into(),
        format!("--qualification-end-slot={END}"),
        format!("--snapshot-archive={SNAPSHOT}"),
        format!("--epoch-hashes={CHECKPOINTS}"),
        format!("--horizon-output={ROOT}/output/epoch-227-through-{END}.jet"),
        format!("--replay-scratch={ROOT}/scratch"),
    ]
}

fn validate_arguments(args: &[String]) -> Result<(), String> {
    if args != arguments() {
        return Err(format!(
            "epoch 227 checkpoint requires its exact private {END} replay command"
        ));
    }
    Ok(())
}

pub(crate) fn validate_launch(args: &[String]) -> Result<(), String> {
    validate_arguments(args)?;
    if !crate::env_truthy("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME")
        || crate::env_truthy("JETSTREAMER_LOAD_FROM_DIR")
        || env::var_os("JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR").is_some()
    {
        return Err("epoch 227 checkpoint requires the private candidate archive path".into());
    }
    verify_inputs()?;
    #[cfg(any(
        feature = "epoch227-v1-6-25-adjacent-98148166",
        feature = "epoch227-v1-6-25-adjacent-98155903",
        feature = "epoch227-v1-6-25-adjacent-98163407",
        feature = "epoch227-v1-6-25-retained-98170549",
        feature = "epoch227-v1-6-25-retained-98178132",
        feature = "epoch227-v1-6-25-retained-98186081",
        feature = "epoch227-v1-6-25-retained-98233224",
        feature = "epoch227-v1-6-25-retained-98241655",
        feature = "epoch227-v1-6-25-retained-98249569",
        feature = "epoch227-v1-6-25-retained-98257605",
        feature = "epoch227-v1-6-25-retained-98265248",
    ))]
    adjacent::predecessor_checkpoint()?;
    #[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
    adjacent::overlap_checkpoint()?;
    crate::epoch225_qualification::validate_filesystem(&Path::new(ROOT).join("ledger"))
}

fn checkpoint_content() -> String {
    if RETAINED_98265248 {
        return include_str!("../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_source/checkpoint-names-retained.txt").to_owned();
    }
    if RETAINED_98257605 {
        return include_str!("../../scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained_source/checkpoint-names.txt").to_owned();
    }
    let mut checkpoint_content = if BOOTSTRAP_98217355 {
        concat!(
            "snapshot-98217355-GMLRDt8rv3XhPHMeYmPq1d2pvHR3sKHz7MRfig37v9Wx.tar.zst\n",
            "snapshot-98225281-2HCeDH3SU3imgarsF5A8KgrzKrHfVhWdM2cyWZmPnpBU.tar.zst\n",
            "snapshot-98233224-B7eSQFEBXvV4nFWLG3jGo4413P4BKayVjiRxz1Xd5tnc.tar.zst\n",
        ).to_owned()
    } else if RETAINED_98170549 || RETAINED_98178132 || RETAINED_98186081 {
        concat!(
            "snapshot-98155903-DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D.tar.zst\n",
            "snapshot-98163407-2imhM9KbgYLnChgraFHUkgXUUBPfnRxCWbgDFSCy5xrq.tar.zst\n",
            "snapshot-98170549-2PPjavsUQk7jCz8xbJiGFG3AGxgcut5TYyLaUrXSVrnL.tar.zst\n"
        ).to_owned()
    } else if ADJACENT_98163407 {
        concat!(
            "snapshot-98155903-DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D.tar.zst\n",
            "snapshot-98163407-2imhM9KbgYLnChgraFHUkgXUUBPfnRxCWbgDFSCy5xrq.tar.zst\n"
        ).to_owned()
    } else if ADJACENT_98155903 {
        concat!(
            "snapshot-98148166-EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH.tar.zst\n",
            "snapshot-98155903-DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D.tar.zst\n"
        ).to_owned()
    } else if ADJACENT {
        concat!(
            "snapshot-98140845-5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH.tar.zst\n",
            "snapshot-98148166-EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH.tar.zst\n"
        ).to_owned()
    } else if WINDOW_98125998 {
        [
            CHECKPOINT_CONTENT,
            CHECKPOINT_TAIL,
            NEXT_CHECKPOINT_TAIL,
            FOLLOWING_CHECKPOINT_TAIL,
            CHECKPOINT_98125998,
        ]
        .concat()
    } else if FOLLOWING_WINDOW {
        [
            CHECKPOINT_CONTENT,
            CHECKPOINT_TAIL,
            NEXT_CHECKPOINT_TAIL,
            FOLLOWING_CHECKPOINT_TAIL,
        ]
        .concat()
    } else if NEXT_WINDOW {
        [CHECKPOINT_CONTENT, CHECKPOINT_TAIL, NEXT_CHECKPOINT_TAIL].concat()
    } else if EXTENDED {
        [CHECKPOINT_CONTENT, CHECKPOINT_TAIL].concat()
    } else {
        CHECKPOINT_CONTENT.to_owned()
    };
    if RETAINED_98241655 || RETAINED_98249569 {
        checkpoint_content.push_str(
            "snapshot-98241655-13vB72uCUtzSN123HA2EGt9foP3Y8hMfd7YtUxL2bQuB.tar.zst\n",
        );
    }
    if RETAINED_98249569 {
        checkpoint_content.push_str("snapshot-98249569-BGVNXimwHteg8gfuhQmLK3nDcx3364kpkEV2tTKYDnds.tar.zst\n");
    }
    if RETAINED_98178132 || RETAINED_98186081 {
        checkpoint_content.push_str(
            "snapshot-98178132-5XJeWShpdaYFHRvLb6PsmTqMQ1aRrfRKvFo1FxQW8vt.tar.zst\n",
        );
    }
    if RETAINED_98186081 {
        checkpoint_content.push_str(
            "snapshot-98186081-A6cjhemhtY3vWHZ1BHAsuHVC6zRzkv4yQT8gYwV2ARu3.tar.zst\n",
        );
    }
    if WINDOW_98133478 {
        checkpoint_content.push_str(CHECKPOINT_98133478);
    }
    if WINDOW_98140845 {
        checkpoint_content.push_str(CHECKPOINT_98140845);
    }
    checkpoint_content
}

fn verify_inputs() -> Result<(), String> {
    let snapshot = Path::new(SNAPSHOT);
    let checkpoints = Path::new(CHECKPOINTS);
    let checkpoint_content = checkpoint_content();
    for (path, length) in [
        (snapshot, SNAPSHOT_BYTES),
        (checkpoints, checkpoint_content.len() as u64),
    ] {
        let metadata = fs::symlink_metadata(path).map_err(|error| error.to_string())?;
        if !metadata.is_file()
            || metadata.uid() != 0
            || metadata.mode() & 0o222 != 0
            || metadata.len() != length
            || path.canonicalize().map_err(|error| error.to_string())? != path
        {
            return Err(format!(
                "epoch 227 sealed input differs: {}",
                path.display()
            ));
        }
    }
    if fs::read_to_string(checkpoints).map_err(|error| error.to_string())? != checkpoint_content {
        return Err("epoch 227 checkpoint names differ from the pinned inventory".into());
    }
    Ok(())
}

pub(crate) fn capability() -> Result<serde_json::Value, String> {
    verify_inputs()?;
    #[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
    let overlap = {
        adjacent::predecessor_checkpoint()?;
        adjacent::overlap_checkpoint()?
    };
    let route = compatibility::select_focused_qualification_runtime(BOOTSTRAP + 1..END + 1, true)?;
    crate::historical_worker_profile(route.descriptor)?;
    let name = route.descriptor.identity.name;
    let worker = route
        .descriptor
        .worker
        .as_ref()
        .ok_or("missing epoch 227 worker")?;
    if name != "solana-v1.6.25"
        || worker.environment_override != "JETSTREAMER_HISTORICAL_WORKER_V1_6_25"
    {
        return Err("epoch 227 checkpoint did not select its historical v1.6.25 route".into());
    }
    let executable =
        env::var_os(worker.environment_override).ok_or("missing pinned worker path")?;
    let executable = Path::new(&executable);
    let digest =
        historical::measure_executable_sha256(executable).map_err(|error| error.to_string())?;
    verify_worker(digest)?;
    let capability = serde_json::json!({
        "schema": format!("jetstreamer-private-epoch227-{END}-capability-v1"),
        "epoch": 227, "runtime": name, "bootstrap_slot": BOOTSTRAP,
        "first_archive_slot": FIRST_ARCHIVE_SLOT, "terminal_slot": END,
        "terminal_accounts_hash": ACCOUNTS_HASH, "terminal_blockhash": BLOCKHASH,
        "worker_path": executable, "worker_sha256": sha256_hex_string(&digest),
        "argv": arguments(), "worker_started": false, "publication_authorized": false,
    });
    #[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
    let capability = {
        let mut capability = capability;
        capability["overlap_checkpoint"] =
            serde_json::to_value(overlap).map_err(|error| error.to_string())?;
        capability
    };
    Ok(capability)
}

pub(crate) fn verify_worker(actual: [u8; 32]) -> Result<(), String> {
    if actual == [0; 32] || EXPECTED_WORKER != Some(sha256_hex_string(&actual).as_str()) {
        return Err("epoch 227 checkpoint requires its build-pinned historical worker".into());
    }
    Ok(())
}

fn expected_checkpoint(slot: u64) -> Option<(&'static str, &'static str)> {
    if slot == END {
        Some((ACCOUNTS_HASH, BLOCKHASH))
    } else if RETAINED_98265248 && slot == 98_257_605 {
        Some(("F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs", "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW"))
    } else if (RETAINED_98257605 || RETAINED_98265248) && slot == 98_249_569 {
        Some(("BGVNXimwHteg8gfuhQmLK3nDcx3364kpkEV2tTKYDnds", "3BPcKjXbmZPqUN7F9kd8htd27XwxYZJmGena9mFU2nPT"))
    } else if (RETAINED_98249569 || RETAINED_98257605 || RETAINED_98265248) && slot == 98_241_655 {
        Some(("13vB72uCUtzSN123HA2EGt9foP3Y8hMfd7YtUxL2bQuB", "HJfPTKk9VGiecEovDuhY7KQ9HjwHKyLy2thwyWTMmzk7"))
    } else if (RETAINED_98241655 || RETAINED_98249569 || RETAINED_98257605 || RETAINED_98265248) && slot == 98_233_224 {
        Some((ACCOUNTS_HASH_98233224, BLOCKHASH_98233224))
    } else if BOOTSTRAP_98217355 && slot == 98_225_281 {
        Some((
            "2HCeDH3SU3imgarsF5A8KgrzKrHfVhWdM2cyWZmPnpBU",
            "88zJQRufYCP1NV2hDmKRqT63SqDobR9GTNuqhz4dKZw3",
        ))
    } else if WINDOW_98140845 && slot == WINDOW_98133478_END {
        Some((
            WINDOW_98133478_ACCOUNTS_HASH,
            WINDOW_98133478_BLOCKHASH,
        ))
    } else if WINDOW_98133478 && slot == PREVIOUS_END {
        Some((PREVIOUS_ACCOUNTS_HASH, PREVIOUS_BLOCKHASH))
    } else if WINDOW_98125998 && slot == FOLLOWING_END {
        Some((FOLLOWING_ACCOUNTS_HASH, FOLLOWING_BLOCKHASH))
    } else if FOLLOWING_WINDOW && slot == NEXT_END {
        Some((NEXT_ACCOUNTS_HASH, NEXT_BLOCKHASH))
    } else if NEXT_WINDOW && slot == REPAIR_END {
        Some((REPAIR_ACCOUNTS_HASH, REPAIR_BLOCKHASH))
    } else if EXTENDED && slot == PRIOR_END {
        Some((PRIOR_ACCOUNTS_HASH, PRIOR_BLOCKHASH))
    } else {
        None
    }
}

#[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
fn verify_overlap(
    expected: &jetstreamer_node::segment_manifest::SegmentCheckpointSummary,
    actual: &jetstreamer_node::segment_manifest::SegmentCheckpointSummary,
) -> Result<(), String> {
    if actual != expected {
        return Err(format!(
            "epoch 227 retained checkpoint {OVERLAP_SLOT} differs from the sealed prior Bank: expected {expected:?}, actual {actual:?}"
        ));
    }
    Ok(())
}

pub(crate) fn verify_checkpoint(checkpoint: &HistoricalCheckpoint) -> Result<(), String> {
    #[cfg(feature = "epoch227-v1-6-25-retained-98265248")]
    retained_98265248::verify_expected_checkpoint(checkpoint)?;
    #[cfg(any(feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
    retained_98249569::verify_prior_checkpoint(checkpoint)?;
    #[cfg(any(
        feature = "epoch227-v1-6-25-adjacent-98148166",
        feature = "epoch227-v1-6-25-adjacent-98155903",
        feature = "epoch227-v1-6-25-adjacent-98163407",
        feature = "epoch227-v1-6-25-retained-98170549",
        feature = "epoch227-v1-6-25-retained-98178132",
        feature = "epoch227-v1-6-25-retained-98186081",
        feature = "epoch227-v1-6-25-retained-98233224",
        feature = "epoch227-v1-6-25-retained-98241655",
        feature = "epoch227-v1-6-25-retained-98249569",
        feature = "epoch227-v1-6-25-retained-98257605",
        feature = "epoch227-v1-6-25-retained-98265248",
    ))]
    if checkpoint.slot == BOOTSTRAP {
        let expected = adjacent::predecessor_checkpoint()?;
        let actual = crate::segment_checkpoint_summary(
            &crate::historical_replay::HistoricalCheckpointSummary::try_from(checkpoint)?,
        );
        crate::checkpoint_continuation::checkpoint_matches(&expected, &actual)?;
    }
    #[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
    if checkpoint.slot == OVERLAP_SLOT {
        let expected = adjacent::overlap_checkpoint()?;
        let actual = crate::segment_checkpoint_summary(
            &crate::historical_replay::HistoricalCheckpointSummary::try_from(checkpoint)?,
        );
        verify_overlap(&expected, &actual)?;
    }
    let Some((accounts, block)) = expected_checkpoint(checkpoint.slot) else {
        return Ok(());
    };
    if !checkpoint.slot_complete
        || Hash::new_from_array(checkpoint.accounts_hash).to_string() != accounts
        || Hash::new_from_array(checkpoint.last_blockhash).to_string() != block
    {
        return Err(format!(
            "epoch 227 checkpoint {} differs from the canonical accounts or block hash",
            checkpoint.slot
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[cfg(feature = "epoch227-v1-6-25-retained-98233224")]
    #[test]
    fn retained_98233224_requires_the_exact_bounds_and_overlap() {
        assert_eq!(BOOTSTRAP, 98_217_355);
        assert_eq!(FIRST_ARCHIVE_SLOT, BOOTSTRAP + 1);
        assert_eq!(OVERLAP_SLOT, 98_225_281);
        assert_eq!(END, 98_233_224);
        assert_eq!(
            expected_checkpoint(OVERLAP_SLOT),
            Some((
                "2HCeDH3SU3imgarsF5A8KgrzKrHfVhWdM2cyWZmPnpBU",
                "88zJQRufYCP1NV2hDmKRqT63SqDobR9GTNuqhz4dKZw3"
            ))
        );
        assert_eq!(expected_checkpoint(END), Some((ACCOUNTS_HASH, BLOCKHASH)));
        assert_eq!(expected_checkpoint(END - 1), None);
        let mut args = arguments();
        validate_arguments(&args).unwrap();
        args[3] = "--qualification-end-slot=98233225".into();
        assert!(validate_arguments(&args).is_err());
        let mut args = arguments();
        args[4] = "--snapshot-archive=/tmp/snapshot-98225281.tar.zst".into();
        assert!(validate_arguments(&args).is_err());
    }

    #[cfg(any(feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569"))]
    #[test]
    fn retained_98241655_keeps_the_held_bootstrap_and_checks_both_prior_checkpoints() {
        assert_eq!(BOOTSTRAP, 98_217_355);
        assert_eq!(FIRST_ARCHIVE_SLOT, 98_217_356);
        assert_eq!(OVERLAP_SLOT, if RETAINED_98249569 { 98_241_655 } else { 98_233_224 });
        assert_eq!(END, if RETAINED_98249569 { 98_249_569 } else { 98_241_655 });
        assert_eq!(
            expected_checkpoint(98_233_224),
            Some((ACCOUNTS_HASH_98233224, BLOCKHASH_98233224))
        );
        assert!(expected_checkpoint(98_225_281).is_some());
        assert_eq!(expected_checkpoint(END), Some((ACCOUNTS_HASH, BLOCKHASH)));
        assert_eq!(expected_checkpoint(END + 1), None);
        let mut args = arguments();
        validate_arguments(&args).unwrap();
        args[3] = format!("--qualification-end-slot={}", END + 1);
        assert!(validate_arguments(&args).is_err());
    }

    #[cfg(feature = "epoch227-v1-6-25-checkpoint-98103492")]
    #[test]
    fn extension_requires_both_canonical_checkpoint_pairs() {
        assert_eq!(
            expected_checkpoint(PRIOR_END),
            Some((PRIOR_ACCOUNTS_HASH, PRIOR_BLOCKHASH))
        );
        assert_eq!(expected_checkpoint(END), Some((ACCOUNTS_HASH, BLOCKHASH)));
        assert_ne!(expected_checkpoint(PRIOR_END), expected_checkpoint(END));
        assert_eq!(expected_checkpoint(END - 1), None);
        if NEXT_WINDOW {
            assert_eq!(
                expected_checkpoint(REPAIR_END),
                Some((REPAIR_ACCOUNTS_HASH, REPAIR_BLOCKHASH))
            );
        }
        if WINDOW_98125998 {
            assert_eq!(
                expected_checkpoint(FOLLOWING_END),
                Some((FOLLOWING_ACCOUNTS_HASH, FOLLOWING_BLOCKHASH))
            );
        }
        if WINDOW_98140845 {
            assert_eq!(
                expected_checkpoint(98_133_478),
                Some((
                    "3dKNe3J9L62WvNP5n99p1iUF4XYusHX14iNEkg7SMEKw",
                    "8CdRdVgEThoGb1krwjumGrKbBCu6N9MnK2DrWCju4F6E",
                ))
            );
        }
        if WINDOW_98133478 {
            assert_eq!(
                expected_checkpoint(PREVIOUS_END),
                Some((PREVIOUS_ACCOUNTS_HASH, PREVIOUS_BLOCKHASH))
            );
        }
        if FOLLOWING_WINDOW {
            assert_eq!(
                expected_checkpoint(NEXT_END),
                Some((NEXT_ACCOUNTS_HASH, NEXT_BLOCKHASH))
            );
        }
    }

    #[test]
    fn only_the_exact_private_window_is_accepted() {
        let good = arguments();
        validate_arguments(&good).unwrap();
        for (index, value) in [
            (0, "227-228"),
            (2, "--no-verify"),
            (3, "--qualification-end-slot=98095760"),
            (5, "--epoch-hashes=/tmp/alternate"),
            (6, "--horizon-output=/home/ubuntu/horizon/epoch-227.jet"),
        ] {
            let mut changed = good.clone();
            changed[index] = value.into();
            assert!(validate_arguments(&changed).is_err(), "accepted {value}");
        }
        assert!(validate_arguments(&good[..7]).is_err());
        if BOUND_REPAIR {
            let mut original_path = good;
            original_path[1] =
                "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1/ledger"
                    .into();
            assert!(validate_arguments(&original_path).is_err());
        }
    }
}
