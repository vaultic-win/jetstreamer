//! Second private epoch 229 window. The two checkpoint names and the frozen bootstrap
//! fields were measured independently of the signed transactions at the Bank boundary.
pub(crate) const EPOCH: u64 = 229;
pub(crate) const BOOTSTRAP: u64 = 98_939_266;
pub(super) const FIRST: u64 = BOOTSTRAP + 1;
#[cfg(not(feature = "epoch229-hourly-window-98947808-qualification"))]
pub(super) const END: u64 = 98_940_235;
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const END: u64 = if cfg!(feature = "epoch229-hourly-window-98978468-retained-qualification") {
    98_978_468
} else if cfg!(feature = "epoch229-hourly-window-98970796-retained-qualification") {
    98_970_796
} else if cfg!(feature = "epoch229-hourly-window-98962939-retained-qualification") {
    98_962_939
} else if cfg!(feature = "epoch229-hourly-window-98955115-retained-qualification") {
    98_955_115
} else {
    98_947_808
};
pub(crate) const DIVERGENT_SLOT: u64 = 98_939_329;
pub(super) const PRIOR_BANK: &str = "EW8d53xmLD8o6bu3yQzwLbKRk6V58czmynXdSUm55JJd";
pub(super) const DIVERGENT_BANK: &str = "35j3wjfKLtynBsnXzMAWFchW4bzpitDydoFzKWZKVJtS";
pub(crate) const BACKEND: &str = "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate";
pub(super) const WORKER_ENV: &str = "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION";
pub(super) const WORKER_SHA: Option<&str> = if cfg!(feature = "epoch229-hourly-window-98947808-scratch96-qualification") {
    Some("a3afca0a82dcb5f0ab0f189d157731229310979fd6b49d0381a5a073fb711f1c")
} else {
    option_env!("JETSTREAMER_EPOCH229_HOURLY_DEMOTION_WORKER_SHA256")
};
#[cfg(not(feature = "epoch229-hourly-window-98947808-qualification"))]
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1";
#[cfg(not(feature = "epoch229-hourly-window-98947808-qualification"))]
pub(super) const OUTPUT: &str = "epoch-229-98939267-98940235.jet";
pub(super) const BOOT_ACCOUNTS: &str = "61jJuhUUEDjQKbwocjURSWvzujFopxnh2hQetKKRcrp7";
pub(super) const BOOT_BANK: &str = "B8UndiApP3kKfEi5estMGN4Skfak9umc2VwxoRVtbBww";
pub(super) const BOOT_POH: &str = "B8hA6DwYsVhpTMryrbrQPQuM3ETUqSuBbZe6whyG3d1L";
pub(super) const BOOT_CAPITALIZATION: u64 = 505_326_725_593_465_448;
pub(super) const BOOT_TRANSACTIONS: u64 = 30_410_549_632;
pub(super) const BOOT_TICK_HEIGHT: u64 = 6_332_113_088;
pub(super) const BOOT_WRITE_VERSION: u64 = 114_679_923_454;
#[cfg(not(feature = "epoch229-hourly-window-98947808-qualification"))]
pub(super) const TERMINAL_ACCOUNTS: &str = "8DCd6h35NwJKhbAMuXSWAHMNHRPEcgLo2LSoUtECS6oT";
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const RUN_ROOT: &str = if cfg!(feature = "epoch229-hourly-window-98978468-retained-qualification") {
    if cfg!(feature = "epoch229-hourly-window-98978468-bank98978313-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98978313-v1"
    } else if cfg!(feature = "epoch229-hourly-window-98978468-bank98977565-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977565-v1"
    } else if cfg!(feature = "epoch229-hourly-window-98978468-bank98975264-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1"
    } else if cfg!(feature = "epoch229-hourly-window-98978468-bank98972164-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98972164-v1"
    } else if cfg!(feature = "epoch229-hourly-window-98978468-bank98971814-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98971814-v1"
    } else {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-retained-v1"
    }
} else if cfg!(feature = "epoch229-hourly-window-98970796-retained-qualification") {
    if cfg!(feature = "epoch229-hourly-window-98970796-bank98966282-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98966282-v1"
    } else if cfg!(feature = "epoch229-hourly-window-98970796-bank98965860-qualification") {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98965860-v1"
    } else {
        "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-retained-v1"
    }
} else if cfg!(feature = "epoch229-hourly-window-98962939-bank98957070-qualification") {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98957070-v1"
} else if cfg!(feature = "epoch229-hourly-window-98962939-bank98956025-qualification") {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98956025-v1"
} else if cfg!(feature = "epoch229-hourly-window-98962939-retained-qualification") {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-retained-v1"
} else if cfg!(feature = "epoch229-hourly-window-98955115-bank98949359-qualification") {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-bank98949359-v1"
} else if cfg!(feature = "epoch229-hourly-window-98955115-retained-qualification") {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-home-scratch-v1"
} else if cfg!(feature = "epoch229-hourly-window-98947808-scratch96-qualification") {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98944218-scratch96-v1"
} else {
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98944218-candidate-v1"
};
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OUTPUT: &str = if cfg!(feature = "epoch229-hourly-window-98978468-retained-qualification") {
    "epoch-229-98939267-98978468.jet"
} else if cfg!(feature = "epoch229-hourly-window-98970796-retained-qualification") {
    "epoch-229-98939267-98970796.jet"
} else if cfg!(feature = "epoch229-hourly-window-98962939-retained-qualification") {
    "epoch-229-98939267-98962939.jet"
} else if cfg!(feature = "epoch229-hourly-window-98955115-retained-qualification") {
    "epoch-229-98939267-98955115.jet"
} else {
    "epoch-229-98939267-98947808.jet"
};
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const TERMINAL_ACCOUNTS: &str = if cfg!(feature = "epoch229-hourly-window-98978468-retained-qualification") {
    "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU"
} else if cfg!(feature = "epoch229-hourly-window-98970796-retained-qualification") {
    "4dMLD1mDqT7RbpLzjKVUciZqJHWUj32DkqmDP21kFDoL"
} else if cfg!(feature = "epoch229-hourly-window-98962939-retained-qualification") {
    "8WpvrLN237ng5bWix13JhL26xdrsUEFh8PFqx1uY6Ktn"
} else if cfg!(feature = "epoch229-hourly-window-98955115-retained-qualification") {
    "Hae7ewNEj2ZAacYmnSD9C22S9xjGVBM5s2mqznqJnN55"
} else {
    "2Y6zpTZYqn8to4jgksRY7uXkqQpSAJh5nFo5xR8i5XgF"
};
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const TERMINAL_POH: &str = if cfg!(feature = "epoch229-hourly-window-98978468-retained-qualification") {
    "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ"
} else if cfg!(feature = "epoch229-hourly-window-98970796-retained-qualification") {
    "5XGTuYrwFqduLbHGUCEUmCvcwRYsvgx5srVuKZmwip2X"
} else if cfg!(feature = "epoch229-hourly-window-98962939-retained-qualification") {
    "6B3uiHHWqRRomCtCWGNgnt7fEZ6rz3mCsfyciMvNVtCY"
} else if cfg!(feature = "epoch229-hourly-window-98955115-retained-qualification") {
    "6ikk6nmUKUqMqDYrx6bCMk5bCudns8BZXTgpj38FaFWg"
} else {
    "GGfmpTrySUKhTh5H6cqwvGg8TQDddFMBPPi2cKrHM6Hd"
};
#[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
pub(super) const PREDECESSOR_SLOT: u64 = 98_947_808;
#[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
pub(super) const PREDECESSOR_ACCOUNTS: &str = "2Y6zpTZYqn8to4jgksRY7uXkqQpSAJh5nFo5xR8i5XgF";
#[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
pub(super) const PREDECESSOR_BANK: &str = "72PuV8PwFsK15TvB4gSE2my77H4WUgoLvfr2CVQjpQdk";
#[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
pub(super) const PREDECESSOR_POH: &str = "GGfmpTrySUKhTh5H6cqwvGg8TQDddFMBPPi2cKrHM6Hd";
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_SLOT: u64 = 98_955_115;
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_ACCOUNTS: &str = "Hae7ewNEj2ZAacYmnSD9C22S9xjGVBM5s2mqznqJnN55";
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_BANK: &str = "EBLBwcdeUy7PCgpokDeydFrHaAxXX8yommvENnXzMnw5";
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_POH: &str = "6ikk6nmUKUqMqDYrx6bCMk5bCudns8BZXTgpj38FaFWg";
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_CAPITALIZATION: u64 = 505_326_677_442_514_608;
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_TRANSACTIONS: u64 = 30_427_080_067;
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_TICK_HEIGHT: u64 = 6_333_127_424;
#[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
pub(super) const SECOND_PREDECESSOR_WRITE_VERSION: u64 = 114_731_751_483;
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_SLOT: u64 = 98_962_939;
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_ACCOUNTS: &str = "8WpvrLN237ng5bWix13JhL26xdrsUEFh8PFqx1uY6Ktn";
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_BANK: &str = "8xCj2fU61qSMzdDbn5aAHJDWacYVc4xeddLJk944PeeM";
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_POH: &str = "6B3uiHHWqRRomCtCWGNgnt7fEZ6rz3mCsfyciMvNVtCY";
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_CAPITALIZATION: u64 = 505_326_654_754_027_249;
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_TRANSACTIONS: u64 = 30_434_851_552;
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_TICK_HEIGHT: u64 = 6_333_628_160;
#[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
pub(super) const THIRD_PREDECESSOR_WRITE_VERSION: u64 = 114_756_427_983;
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_SLOT: u64 = 98_970_796;
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_ACCOUNTS: &str = "4dMLD1mDqT7RbpLzjKVUciZqJHWUj32DkqmDP21kFDoL";
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_BANK: &str = "9SM29w6VtAGam8HTAyXWVhR8MbuMBdpiaAADSGxRSZ6D";
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_POH: &str = "5XGTuYrwFqduLbHGUCEUmCvcwRYsvgx5srVuKZmwip2X";
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_CAPITALIZATION: u64 = 505_326_631_947_451_622;
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_TRANSACTIONS: u64 = 30_442_743_841;
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_TICK_HEIGHT: u64 = 6_334_131_008;
#[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
pub(super) const FOURTH_PREDECESSOR_WRITE_VERSION: u64 = 114_781_247_837;
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_SLOT: u64 = 98_940_235;
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_ACCOUNTS: &str = "8DCd6h35NwJKhbAMuXSWAHMNHRPEcgLo2LSoUtECS6oT";
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_BANK: &str = "7vktrG3AJxmQDv4TWdMc8MPCVEaEVa4YFiJrbaRP9Vwt";
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_POH: &str = "BMW7wBMdT91AwZmjeynnRzMWGnNsmv8ApjtbUxRfF6Wr";
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_CAPITALIZATION: u64 = 505_326_722_721_571_576;
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_TRANSACTIONS: u64 = 30_411_534_855;
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_TICK_HEIGHT: u64 = 6_332_175_104;
#[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
pub(super) const OVERLAP_WRITE_VERSION: u64 = 114_683_031_723;
pub(super) const SNAPSHOT_SHA: &str =
    "922cf4b44ca74f311890e040ddac76d63024fec5b11a14c71f00887a14c6bcf9";
pub(super) const SNAPSHOT_BYTES: u64 = 10_116_745_902;
pub(super) const WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98939329-tx392.bin");
pub(super) const TRANSACTION_INDEX: usize = 392;
pub(super) const VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98939330-tx468.bin");
pub(super) const VOTE_ENTRY: usize = 259;
pub(super) const VOTE_INDEX: usize = 468;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
pub(crate) const REPAIR_PARENT_SLOT: u64 = 98_965_860;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
pub(super) const REPAIR_PARENT_BANK: &str = "Z9LrNHSfyrZyhWwBakQSFkFkCPYqkvgTrdrftAF8vAK";
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
pub(super) const REPAIR_VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98965861-tx286.bin");
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
pub(super) const REPAIR_VOTE_ENTRY: usize = 254;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
pub(super) const REPAIR_VOTE_INDEX: usize = 286;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(crate) const SECOND_REPAIR_PARENT_SLOT: u64 = 98_966_282;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(super) const SECOND_REPAIR_PRIOR_BANK: &str = "CJ8pmXm3nwDeFY7Wj73hRXrJJinnzr68qUkaj4UG5SGz";
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(super) const SECOND_REPAIR_PARENT_BANK: &str = "9kfe9yVJaKtgC7HK2sqMf1fFQ4KZbCYEQ55iHJzQt7Ts";
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(super) const SECOND_REPAIR_PARENT_POH: &str = "CeDNkkpgFz8WmoK6NN3CkUSyNeWLSwXLtb9TYnWtjaHg";
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(super) const SECOND_REPAIR_VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98966283-tx71.bin");
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(super) const SECOND_REPAIR_VOTE_ENTRY: usize = 78;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(super) const SECOND_REPAIR_VOTE_INDEX: usize = 71;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(crate) const THIRD_REPAIR_PARENT_SLOT: u64 = 98_971_814;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(super) const THIRD_REPAIR_PRIOR_BANK: &str = "5gPEaNZkMrMJPYkUzJeabsozQ6VPUfRLpAyft8b5dcFz";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(super) const THIRD_REPAIR_PARENT_BANK: &str = "6j53tc24FZpKbvvHJWawFBcrTFtPLASAbnx3NftSmqXi";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(super) const THIRD_REPAIR_PARENT_POH: &str = "FgkNpL5Xp2KDVQiekbCnQKMzPY99nF1G42pT48rVqKjE";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(super) const THIRD_REPAIR_VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98971815-tx225.bin");
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(super) const THIRD_REPAIR_VOTE_ENTRY: usize = 181;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(super) const THIRD_REPAIR_VOTE_INDEX: usize = 225;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(crate) const FOURTH_REPAIR_PARENT_SLOT: u64 = 98_972_164;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(super) const FOURTH_REPAIR_PRIOR_BANK: &str = "3Nns9uyuqJVkkfWR6xYVmq4kkMFwGzGofdqjZ5kYoHrm";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(super) const FOURTH_REPAIR_PARENT_BANK: &str = "8SpdvE8QJqkHhq89NR4muJNUdetV9nFdX795QKhwVP19";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(super) const FOURTH_REPAIR_PARENT_POH: &str = "Gg3rs95WUgaMf6bYMVYcsx1BgQ91oijCSdCvhfKvZnVH";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(super) const FOURTH_REPAIR_VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98972165-tx133.bin");
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(super) const FOURTH_REPAIR_VOTE_ENTRY: usize = 101;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(super) const FOURTH_REPAIR_VOTE_INDEX: usize = 133;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(crate) const FIFTH_REPAIR_PARENT_SLOT: u64 = 98_975_264;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(super) const FIFTH_REPAIR_PRIOR_BANK: &str = "85Z3b7pfy4FmXBq77KFtK2ybA7Y3WhMYJ4yjSdq2SthD";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(super) const FIFTH_REPAIR_PARENT_BANK: &str = "7Xu7KUvZ8hcqqsuYnbM3i3YQRKEtMkFafNP56MGDmrBB";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(super) const FIFTH_REPAIR_PARENT_POH: &str = "BW8wgfDs9zm9TsKevsQJthM53jM9Ra2rQBgSCrLZruHD";
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(super) const FIFTH_REPAIR_VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98975265-tx295.bin");
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(super) const FIFTH_REPAIR_VOTE_ENTRY: usize = 188;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(super) const FIFTH_REPAIR_VOTE_INDEX: usize = 295;
pub(super) const EPOCH_ARGS: [&str; 2] = ["229", "229-229"];
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-hourly-transaction-demotion-capability";
pub(super) const CAPABILITY_SCHEMA: &str =
    "jetstreamer-private-epoch229-hourly-transaction-demotion-parent-capability-v1";
