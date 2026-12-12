//! Restore the independently rooted checkpoint after the previous 231 interval.
use super::*;

#[cfg(feature = "epoch231-retained-99919374-diagnostic")]
mod retained_99919374;

#[cfg(not(feature = "epoch231-adjacent-99857650-diagnostic"))]
mod route {
    pub(super) const BOOTSTRAP: u64 = 99_841_973;
    pub(super) const END: u64 = 99_849_803;
    pub(super) const RUN_ROOT: &str =
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v2";
    pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99849803-v2.service";
    pub(super) const PREDECESSOR: &str = "b2d953092a7a4866a05316974373e7d5";
    pub(super) const PREDECESSOR_TERMINAL: &str =
        "/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-v1/terminal.json";
    pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
        "32fe2e67e94b6e2473072da2ef0c10ba1b23ec3cf8fe4f1554f57b4ff32ef788";
    pub(super) const SNAPSHOT_SHA: &str =
        "0555d680a9b36fdafb9353cc682d3b87b81c1193c62ede315af2d380e902148b";
    pub(super) const SNAPSHOT_BYTES: u64 = 10_027_485_774;
    pub(super) const SNAPSHOT_NAME: &str =
        "snapshot-99841973-kH5152L1DRogSe1eLrstDHduDELoVGfJ7bJC7bZrjxg.tar.zst";
    pub(super) const SOURCE_SHA: &str =
        "8ef650e620a5e8c1ba793a57fbff1dae90427debb276c28ef49c65d2d36e04c1";
    pub(super) const BOOTSTRAP_ACCOUNTS: &str = "kH5152L1DRogSe1eLrstDHduDELoVGfJ7bJC7bZrjxg";
    pub(super) const BOOTSTRAP_BLOCK: &str = "AF5MYwSA5siAYCqYtWsNDUBWq6Wt6PPrbmJihRrbxrnY";
    pub(super) const END_ACCOUNTS: &str = "H6KhKj1SsePc8xJDiAxE7RvXdXVSZVjQXBr5dpJFe6Gf";
    pub(super) const END_BLOCK: &str = "GxHc1MDzyQayE3ssvGbp4MUpcH8DBgk5T8E96PLFYpPo";
    pub(super) const WORKER_SHA: &str =
        match option_env!("JETSTREAMER_EPOCH231_99849803_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        };
    pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_overlap";
}

#[cfg(all(
    feature = "epoch231-adjacent-99857650-diagnostic",
    not(feature = "epoch231-adjacent-99865367-diagnostic")
))]
mod route {
    pub(super) const BOOTSTRAP: u64 = 99_849_803;
    pub(super) const END: u64 = 99_857_650;
    pub(super) const RUN_ROOT: &str =
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99857650-v1";
    pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99857650-v1.service";
    pub(super) const PREDECESSOR: &str = "445a23b1572e4217aa46029ef66d0d5b";
    pub(super) const PREDECESSOR_TERMINAL: &str =
        "/var/lib/jetstreamer/horizon231-adjacent-99849803-runtime-v2/terminal.json";
    pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
        "40d5191afdecee2d7135ce0dc41e9f598a7d13e02e17798418c5765bb1a3bba1";
    pub(super) const SNAPSHOT_SHA: &str =
        "c00d70d17e5fb8262be670fdc21882fe9bc9af148d903cc369128ef863b3b844";
    pub(super) const SNAPSHOT_BYTES: u64 = 10_045_935_618;
    pub(super) const SNAPSHOT_NAME: &str =
        "snapshot-99849803-H6KhKj1SsePc8xJDiAxE7RvXdXVSZVjQXBr5dpJFe6Gf.tar.zst";
    pub(super) const SOURCE_SHA: &str =
        "3be10335e80c86a700e0a7dfcd835b4b61bf5404e7e02cc4ca555f2ee273fc3d";
    pub(super) const BOOTSTRAP_ACCOUNTS: &str = "H6KhKj1SsePc8xJDiAxE7RvXdXVSZVjQXBr5dpJFe6Gf";
    pub(super) const BOOTSTRAP_BLOCK: &str = "GxHc1MDzyQayE3ssvGbp4MUpcH8DBgk5T8E96PLFYpPo";
    pub(super) const END_ACCOUNTS: &str = "4T5G1zFhYP9dub6dQbLmhEVeaMB6y4iE5rQnpz7fYw4f";
    pub(super) const END_BLOCK: &str = "BugHMTAJtiCmAqKSLLnGgDnfedqsLraJTW1GFDnDDMic";
    pub(super) const WORKER_SHA: &str =
        match option_env!("JETSTREAMER_EPOCH231_99857650_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        };
    pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_verification";
    pub(super) const PREDECESSOR_VERIFICATION_SHA: &str =
        "fa6c52396288b85352ac9ebe4851be076a6bcab7b80ef7352b8accbd8581909e";
    pub(super) const VERIFIED_POSITIONS: u64 = 7_830;
    pub(super) const VERIFIED_BLOCKS: u64 = 7_300;
}

#[cfg(all(
    feature = "epoch231-adjacent-99865367-diagnostic",
    not(feature = "epoch231-adjacent-99873490-diagnostic")
))]
mod route {
    pub(super) const BOOTSTRAP: u64 = 99_857_650;
    pub(super) const END: u64 = 99_865_367;
    pub(super) const RUN_ROOT: &str =
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99865367-v1";
    pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99865367-v1.service";
    pub(super) const PREDECESSOR: &str = "a7e049544006448f80f72bf1c3c31adf";
    pub(super) const PREDECESSOR_TERMINAL: &str =
        "/var/lib/jetstreamer/horizon231-adjacent-99857650-runtime-v1/terminal.json";
    pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
        "9f3554d5fbc827b3614b8164d22cf78a1e09021b020e9319a29374078fd6ab5a";
    pub(super) const SNAPSHOT_SHA: &str =
        "1c3567d70c11309d1314a91a737f9297ed15360d246b7c2863c72c29565492bd";
    pub(super) const SNAPSHOT_BYTES: u64 = 10_058_437_330;
    pub(super) const SNAPSHOT_NAME: &str =
        "snapshot-99857650-4T5G1zFhYP9dub6dQbLmhEVeaMB6y4iE5rQnpz7fYw4f.tar.zst";
    pub(super) const SOURCE_SHA: &str =
        "60a05a2ba8b6941860654acfdbe77f2270ae6d5b62cfd0ee36678cc5e313cebb";
    pub(super) const BOOTSTRAP_ACCOUNTS: &str = "4T5G1zFhYP9dub6dQbLmhEVeaMB6y4iE5rQnpz7fYw4f";
    pub(super) const BOOTSTRAP_BLOCK: &str = "BugHMTAJtiCmAqKSLLnGgDnfedqsLraJTW1GFDnDDMic";
    pub(super) const END_ACCOUNTS: &str = "H2bWXSzPL8uM7i1S95Ea3v48qRkqq19nFb2fu7ZKcze5";
    pub(super) const END_BLOCK: &str = "A5nnVtgs1Vc8gj8HbYToCkzPZ1BszSweErPgwrZDcajH";
    pub(super) const WORKER_SHA: &str =
        match option_env!("JETSTREAMER_EPOCH231_99865367_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        };
    pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_verification";
    pub(super) const PREDECESSOR_VERIFICATION_SHA: &str =
        "c89a67cf76191ab07fd68b7a5c7930a26a697a8101c85707b01a5eee276b8748";
    pub(super) const VERIFIED_POSITIONS: u64 = 7_847;
    pub(super) const VERIFIED_BLOCKS: u64 = 7_400;
}

#[cfg(all(
    feature = "epoch231-adjacent-99873490-diagnostic",
    not(feature = "epoch231-adjacent-99881173-diagnostic")
))]
mod route {
    pub(super) const BOOTSTRAP: u64 = 99_865_367;
    pub(super) const END: u64 = 99_873_490;
    pub(super) const RUN_ROOT: &str =
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99873490-v1";
    pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99873490-v1.service";
    pub(super) const PREDECESSOR: &str = "9d817ccab315430f87b0d94e179c4547";
    pub(super) const PREDECESSOR_TERMINAL: &str =
        "/var/lib/jetstreamer/horizon231-adjacent-99865367-runtime-v1/terminal.json";
    pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
        "e0bb88406f6bb178d6cae8ed555770e1bd121262b994051c770dfc384e24bd02";
    pub(super) const SNAPSHOT_SHA: &str =
        "3d5f1339f002d3f0a2ea96071561c8dddfa19dbfef1a6d1c7a367b7e87b4f107";
    pub(super) const SNAPSHOT_BYTES: u64 = 10_074_750_822;
    pub(super) const SNAPSHOT_NAME: &str =
        "snapshot-99865367-H2bWXSzPL8uM7i1S95Ea3v48qRkqq19nFb2fu7ZKcze5.tar.zst";
    pub(super) const SOURCE_SHA: &str =
        "1db57fcf26628e895e3dcc60c5cb39a81103e9ea8bed4980177c123b71df4371";
    pub(super) const BOOTSTRAP_ACCOUNTS: &str = "H2bWXSzPL8uM7i1S95Ea3v48qRkqq19nFb2fu7ZKcze5";
    pub(super) const BOOTSTRAP_BLOCK: &str = "A5nnVtgs1Vc8gj8HbYToCkzPZ1BszSweErPgwrZDcajH";
    pub(super) const END_ACCOUNTS: &str = "BL1WaHZQveZZBqBoVhmSQDSupEsaz6ZKNXb2vipJ18ZU";
    pub(super) const END_BLOCK: &str = "FVh4Az97VYjvKmqSNn1iLgcug11iVCofZQWK42hMtBuK";
    pub(super) const WORKER_SHA: &str =
        match option_env!("JETSTREAMER_EPOCH231_99873490_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        };
    pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_verification";
    pub(super) const PREDECESSOR_VERIFICATION_SHA: &str =
        "e882318a343480abf4519a6221565887d1536e4b3d37850dfc41c6dda7167781";
    pub(super) const VERIFIED_POSITIONS: u64 = 7_717;
    pub(super) const VERIFIED_BLOCKS: u64 = 7_200;
}

#[cfg(all(
    feature = "epoch231-adjacent-99881173-diagnostic",
    not(any(
        feature = "epoch231-retained-99934488-diagnostic",
        feature = "epoch231-retained-99941839-diagnostic",
        feature = "epoch231-retained-99950049-diagnostic",
        feature = "epoch231-retained-99958116-diagnostic",
    )),
))]
mod route {
    pub(super) const BOOTSTRAP: u64 = 99_873_490;
    const RETAINED: bool = cfg!(feature = "epoch231-retained-99888826-diagnostic");
    pub(super) const PRIOR_END: u64 = 99_881_173;
    const EXTENSION: bool = cfg!(feature = "epoch231-retained-99896114-diagnostic");
    const NEXT_EXTENSION: bool = cfg!(feature = "epoch231-retained-99904088-diagnostic");
    const RETAINED_99919374: bool = cfg!(feature = "epoch231-retained-99919374-diagnostic");
    pub(super) const END: u64 = if RETAINED_99919374 {
        99_919_374
    } else if NEXT_EXTENSION {
        99_904_088
    } else if EXTENSION {
        99_896_114
    } else if RETAINED {
        99_888_826
    } else {
        PRIOR_END
    };
    pub(super) const RUN_ROOT: &str = if RETAINED_99919374 {
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99919374-retained-repair-v1"
    } else if NEXT_EXTENSION {
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99904088-retained-v1"
    } else if EXTENSION {
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99896114-retained-v1"
    } else if RETAINED {
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99888826-retained-v1"
    } else {
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99881173-v1"
    };
    pub(super) const UNIT: &str = if RETAINED_99919374 {
        "horizon-qualify-checkpoint-continuation-231-99919374-retained-repair-v1.service"
    } else if NEXT_EXTENSION {
        "horizon-qualify-checkpoint-continuation-231-99904088-retained-v1.service"
    } else if EXTENSION {
        "horizon-qualify-checkpoint-continuation-231-99896114-retained-v1.service"
    } else if RETAINED {
        "horizon-qualify-checkpoint-continuation-231-99888826-retained-v1.service"
    } else {
        "horizon-qualify-checkpoint-continuation-231-99881173-v1.service"
    };
    pub(super) const PREDECESSOR: &str = "f254a59fc0b146eda27741823db6107e";
    pub(super) const PREDECESSOR_TERMINAL: &str =
        "/var/lib/jetstreamer/horizon231-adjacent-99873490-runtime-v1/terminal.json";
    pub(super) const PREDECESSOR_LAUNCH_SHA: &str =
        "fed14d476d82118e30499bb981ca86a341d58c66a8ed64c3031270097af4fe33";
    pub(super) const SNAPSHOT_SHA: &str =
        "4c64f0a5ac22627682f970f227252d6c9478f244664bcccd8cb97f466e71c04c";
    pub(super) const SNAPSHOT_BYTES: u64 = 10_090_595_532;
    pub(super) const SNAPSHOT_NAME: &str =
        "snapshot-99873490-BL1WaHZQveZZBqBoVhmSQDSupEsaz6ZKNXb2vipJ18ZU.tar.zst";
    pub(super) const SOURCE_SHA: &str = if RETAINED_99919374 {
        match option_env!("JETSTREAMER_EPOCH231_99919374_SOURCE_SHA256") {
            Some(digest) => digest,
            None => "",
        }
    } else if NEXT_EXTENSION {
        match option_env!("JETSTREAMER_EPOCH231_99904088_SOURCE_SHA256") {
            Some(digest) => digest,
            None => "",
        }
    } else if EXTENSION {
        "e3f67eaede8f9670be22256d37e76c836d61af26b9b9914cdf4e79b3c6526a2c"
    } else if RETAINED {
        "578cc1e962976790b10010b2011b6d2ac084695616cb58ff2f4e8166a61a1819"
    } else {
        "ef3cfd7f6564876c751c1b931c1895853d094f03f78abc69e593961001e93ce6"
    };
    pub(super) const BOOTSTRAP_ACCOUNTS: &str = "BL1WaHZQveZZBqBoVhmSQDSupEsaz6ZKNXb2vipJ18ZU";
    pub(super) const BOOTSTRAP_BLOCK: &str = "FVh4Az97VYjvKmqSNn1iLgcug11iVCofZQWK42hMtBuK";
    pub(super) const PRIOR_ACCOUNTS: &str = "HB5SzHYoA9XvqpFXhV8XvHJZZQ5NF8rhiaDcpqqSW5zp";
    pub(super) const END_ACCOUNTS: &str = if RETAINED_99919374 {
        "HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD"
    } else if NEXT_EXTENSION {
        "EtNMVsGMnozzPoxATKjUZxsicsDnzEa1eWHD2iELKZF6"
    } else if EXTENSION {
        "GPWEyGq49pm9FXR4CapPS8FjFePNnbyGqbUUymZumKPE"
    } else if RETAINED {
        "FNuNVHdKy9iKdN1LW21vn2WRn3XuHd8xDqoWVoV9Pig4"
    } else {
        PRIOR_ACCOUNTS
    };
    pub(super) const END_BLOCK: &str = if RETAINED_99919374 {
        "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV"
    } else if NEXT_EXTENSION {
        "8wGqHoLWinJYdJw8AdzLrZtFvrCFaXxGwmD6Xs4U51wF"
    } else if EXTENSION {
        "EWKXzpp8w7eRb8ag5J5EcVyoR5tuysVHnmAayb6MpVbN"
    } else if RETAINED {
        "3ABj4jbMYjH9oPBYQVCe9GoF2xmKyE7yycsPyiY9Aumg"
    } else {
        "GSWJJh5E1K5jEFZ2XVrvhjeq6MJbhGtGu8yAFQ3eEp9k"
    };
    pub(super) const WORKER_SHA: &str = if RETAINED_99919374 {
        match option_env!("JETSTREAMER_EPOCH231_99919374_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        }
    } else if NEXT_EXTENSION {
        match option_env!("JETSTREAMER_EPOCH231_99904088_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        }
    } else if EXTENSION {
        match option_env!("JETSTREAMER_EPOCH231_99896114_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        }
    } else {
        match option_env!("JETSTREAMER_EPOCH231_99881173_WORKER_SHA256") {
            Some(digest) => digest,
            None => "",
        }
    };
    pub(super) const PREDECESSOR_PROOF_FIELD: &str = "predecessor_verification";
    pub(super) const PREDECESSOR_VERIFICATION_SHA: &str =
        "5afb2491d3240fd27594e16db5d50873044255ce5a42a6fa53c04d5ae97a0174";
    pub(super) const VERIFIED_POSITIONS: u64 = 8_123;
    pub(super) const VERIFIED_BLOCKS: u64 = 7_700;
}

#[cfg(feature = "epoch231-retained-99934488-diagnostic")]
#[path = "adjacent/retained_99934488.rs"]
mod route;

#[cfg(feature = "epoch231-retained-99941839-diagnostic")]
#[path = "adjacent/retained_99941839.rs"]
mod route;

#[cfg(feature = "epoch231-retained-99950049-diagnostic")]
#[path = "adjacent/retained_99950049.rs"]
mod route;

#[cfg(feature = "epoch231-retained-99958116-diagnostic")]
#[path = "adjacent/retained_99958116.rs"]
mod route;

use route::*;
#[cfg(any(feature = "epoch231-retained-99941839-diagnostic", feature = "epoch231-retained-99950049-diagnostic", feature = "epoch231-retained-99958116-diagnostic"))]
use route::predecessor_checkpoint;

#[cfg(any(
    feature = "epoch231-retained-99934488-diagnostic",
    feature = "epoch231-retained-99941839-diagnostic",
    feature = "epoch231-retained-99950049-diagnostic",
    feature = "epoch231-retained-99958116-diagnostic",
))]
pub(crate) use route::verify_retained_checkpoint;

fn checkpoint_expectations() -> Result<BTreeMap<u64, BankHashExpectation>, String> {
    let endpoints = [(BOOTSTRAP, BOOTSTRAP_ACCOUNTS), (END, END_ACCOUNTS)];
    #[cfg(any(
        feature = "epoch231-retained-99888826-diagnostic",
        feature = "epoch231-retained-99896114-diagnostic",
        feature = "epoch231-retained-99904088-diagnostic",
        feature = "epoch231-retained-99919374-diagnostic",
    ))]
    let endpoints = endpoints.into_iter().chain([(PRIOR_END, PRIOR_ACCOUNTS)]);
    #[cfg(any(
        feature = "epoch231-retained-99896114-diagnostic",
        feature = "epoch231-retained-99904088-diagnostic",
        feature = "epoch231-retained-99919374-diagnostic",
    ))]
    let endpoints = endpoints.chain([(99_888_826, "FNuNVHdKy9iKdN1LW21vn2WRn3XuHd8xDqoWVoV9Pig4")]);
    #[cfg(any(
        feature = "epoch231-retained-99904088-diagnostic",
        feature = "epoch231-retained-99919374-diagnostic",
    ))]
    let endpoints = endpoints.chain([(99_896_114, "GPWEyGq49pm9FXR4CapPS8FjFePNnbyGqbUUymZumKPE")]);
    #[cfg(feature = "epoch231-retained-99919374-diagnostic")]
    let endpoints = endpoints.chain([
        (99_904_088, "EtNMVsGMnozzPoxATKjUZxsicsDnzEa1eWHD2iELKZF6"),
        (99_911_642, retained_99919374::INCUMBENT_ACCOUNTS),
    ]);
    #[cfg(any(
        feature = "epoch231-retained-99934488-diagnostic",
        feature = "epoch231-retained-99941839-diagnostic",
        feature = "epoch231-retained-99950049-diagnostic",
        feature = "epoch231-retained-99958116-diagnostic",
    ))]
    let endpoints = endpoints.into_iter().chain([(SEAM_SLOT, SEAM_ACCOUNTS)]);
    #[cfg(any(feature = "epoch231-retained-99941839-diagnostic", feature = "epoch231-retained-99950049-diagnostic", feature = "epoch231-retained-99958116-diagnostic"))]
    let endpoints = endpoints.chain([(PRIOR_SEAM_SLOT, PRIOR_SEAM_ACCOUNTS)]);
    #[cfg(any(feature = "epoch231-retained-99950049-diagnostic", feature = "epoch231-retained-99958116-diagnostic"))]
    let endpoints = endpoints.chain([(EARLIEST_SEAM_SLOT, EARLIEST_SEAM_ACCOUNTS)]);
    #[cfg(feature = "epoch231-retained-99958116-diagnostic")]
    let endpoints = endpoints.chain([(OLDER_SEAM_SLOT, OLDER_SEAM_ACCOUNTS)]);
    endpoints
        .into_iter()
        .map(|(slot, hash)| {
            hash.parse::<Hash>()
                .map(|hash| (slot, BankHashExpectation::LegacyAccountsHash(hash)))
                .map_err(|error| error.to_string())
        })
        .collect()
}

const SEGMENT: QualificationPlan = QualificationPlan {
    epoch: EPOCH,
    bootstrap_slot: BOOTSTRAP,
    replay_start: BOOTSTRAP + 1,
    output_slot_start: BOOTSTRAP + 1,
    end_inclusive: END,
};

pub(super) const SCOPE: ExecutionScope = ExecutionScope {
    bootstrap_slot: BOOTSTRAP,
    replay_start: BOOTSTRAP + 1,
    output_slot_start: BOOTSTRAP + 1,
    end_inclusive: END,
    verification_end_inclusive: Some(END),
    qualification: Some(SEGMENT),
    ..HOURLY_SCOPE
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct AdjacentPlan {
    schema: String,
    producer_unit: String,
    node_sha256: String,
    admission: Evidence,
    run_root: PathBuf,
    minimum_free_bytes: u64,
    predecessor_terminal: Evidence,
    #[cfg_attr(
        not(feature = "epoch231-adjacent-99857650-diagnostic"),
        serde(rename = "predecessor_overlap")
    )]
    predecessor_verification: Evidence,
    snapshot: Evidence,
    worker: Evidence,
    genesis: Evidence,
    index_projection: Evidence,
    hourly_source: Evidence,
}

#[cfg(any(
    feature = "epoch231-retained-99896114-diagnostic",
    feature = "epoch231-retained-99904088-diagnostic",
    feature = "epoch231-retained-99919374-diagnostic",
))]
const EXTENSION_SOURCE: &str = if cfg!(feature = "epoch231-retained-99919374-diagnostic") {
    "/var/lib/jetstreamer/horizon231-99919374-retained-static-v1/retained-source.json"
} else if cfg!(feature = "epoch231-retained-99904088-diagnostic") {
    "/var/lib/jetstreamer/horizon231-99904088-retained-static-v1/retained-source.json"
} else {
    "/var/lib/jetstreamer/horizon231-99896114-retained-static-v1/retained-source.json"
};

#[cfg(any(
    feature = "epoch231-retained-99896114-diagnostic",
    feature = "epoch231-retained-99904088-diagnostic",
    feature = "epoch231-retained-99919374-diagnostic",
))]
pub(crate) fn verify_retained_checkpoint(
    checkpoint: &historical_replay::HistoricalCheckpointSummary,
) -> Result<(), String> {
    let index: usize = match checkpoint.slot {
        PRIOR_END => 0,
        99_888_826 => 1,
        99_896_114
            if cfg!(any(
                feature = "epoch231-retained-99904088-diagnostic",
                feature = "epoch231-retained-99919374-diagnostic",
            )) =>
        {
            2
        }
        99_904_088 if cfg!(feature = "epoch231-retained-99919374-diagnostic") => 3,
        99_911_642 if cfg!(feature = "epoch231-retained-99919374-diagnostic") => 4,
        _ => return Ok(()),
    };
    let source = json_evidence(&Evidence {
        path: PathBuf::from(EXTENSION_SOURCE),
        sha256: SOURCE_SHA.to_owned(),
    })?;
    let expected: SegmentCheckpointSummary =
        serde_json::from_value(source["intermediate_checkpoints"][index].clone())
            .map_err(|error| error.to_string())?;
    let actual = segment_checkpoint_summary(checkpoint);
    require(
        actual == expected,
        &format!(
            "epoch 231 retained checkpoint {} differs from the sealed prior Bank: expected {expected:?}, actual {actual:?}",
            actual.slot,
        ),
    )
}

fn validate_plan(plan: &AdjacentPlan, args: &Invocation) -> Result<(), String> {
    #[cfg(any(
        feature = "epoch231-retained-99896114-diagnostic",
        feature = "epoch231-retained-99904088-diagnostic",
        feature = "epoch231-retained-99919374-diagnostic",
    ))]
    require(
        plan.hourly_source.path == Path::new(EXTENSION_SOURCE),
        "epoch 231 retained replay requires its sealed extension source",
    )?;
    #[cfg(any(
        feature = "epoch231-retained-99934488-diagnostic",
        feature = "epoch231-retained-99941839-diagnostic",
        feature = "epoch231-retained-99950049-diagnostic",
        feature = "epoch231-retained-99958116-diagnostic",
    ))]
    route::validate_paths(plan)?;
    require(
        plan.schema == "jetstreamer-private-epoch231-adjacent-plan-v1"
            && plan.run_root == Path::new(RUN_ROOT)
            && args.destination == plan.run_root.join("ledger")
            && !args.plan.path.starts_with(&plan.run_root)
            && plan.producer_unit == UNIT
            && plan.minimum_free_bytes > 0
            && sha(&plan.node_sha256)? != [0; 32]
            && plan.predecessor_terminal.path == Path::new(PREDECESSOR_TERMINAL)
            && plan.snapshot.path.file_name() == Some(OsStr::new(SNAPSHOT_NAME)),
        "wrong epoch 231 adjacent invocation, owner or bootstrap",
    )?;
    for (input, expected) in [
        (&plan.admission, plan.admission.sha256.as_str()),
        (
            &plan.predecessor_terminal,
            plan.predecessor_terminal.sha256.as_str(),
        ),
        (
            &plan.predecessor_verification,
            plan.predecessor_verification.sha256.as_str(),
        ),
        (&plan.snapshot, SNAPSHOT_SHA),
        (&plan.worker, WORKER_SHA),
        (&plan.genesis, GENESIS),
        (&plan.index_projection, INDEX_PROJECTION),
        (&plan.hourly_source, SOURCE_SHA),
    ] {
        require(
            input.sha256 == expected
                && sha(expected)? != [0; 32]
                && input.path.is_absolute()
                && !input.path.starts_with(&plan.run_root),
            "epoch 231 adjacent input differs from its pinned path scope or digest",
        )?;
    }
    Ok(())
}

fn validate_admission(plan: &AdjacentPlan) -> Result<(), String> {
    let record = json_evidence(&plan.admission)?;
    let age = record["recorded_unix_seconds"].as_u64().and_then(|at| {
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .ok()?
            .as_secs()
            .checked_sub(at)
    });
    require(
        record["schema"] == "jetstreamer-epoch231-adjacent-admission-v1"
            && record["epochs"] == json!([EPOCH])
            && record["first_slot"] == BOOTSTRAP + 1
            && record["last_slot"] == END
            && record["hourly_source_sha256"] == SOURCE_SHA
            && record["snapshot_sha256"] == SNAPSHOT_SHA
            && record["worker_sha256"] == WORKER_SHA
            && record["index_projection_sha256"] == INDEX_PROJECTION
            && record["predecessor_terminal"] == json!(&plan.predecessor_terminal)
            && record[PREDECESSOR_PROOF_FIELD] == json!(&plan.predecessor_verification)
            && record["scratch_mount_bytes"] == HOURLY_SCRATCH_BYTES
            && record["node_sha256"] == plan.node_sha256
            && record["producer_unit"] == UNIT
            && record["run_root"] == RUN_ROOT
            && record["minimum_free_bytes"] == plan.minimum_free_bytes
            && record["admitted"] == true
            && record["complete_fleet_and_century_floor_bound"] == true
            && record["actual_guard_and_owner_qualified"] == true
            && record["publication_authorized"] == false
            && age.is_some_and(|seconds| seconds <= 900)
            && available_bytes(&plan.run_root)? >= plan.minimum_free_bytes,
        "epoch 231 adjacent replay requires fresh admission binding the predecessor and guarded scope",
    )
}

#[cfg(not(any(feature = "epoch231-retained-99941839-diagnostic", feature = "epoch231-retained-99950049-diagnostic", feature = "epoch231-retained-99958116-diagnostic")))]
fn predecessor_checkpoint(plan: &AdjacentPlan) -> Result<SegmentCheckpointSummary, String> {
    let terminal = json_evidence(&plan.predecessor_terminal)?;
    let verification = json_evidence(&plan.predecessor_verification)?;
    require(
        terminal["schema"] == "foundation-epoch231-hourly-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["invocation_id"] == PREDECESSOR
            && terminal["launch"]["sha256"] == PREDECESSOR_LAUNCH_SHA
            && terminal.get("failure").is_some_and(Value::is_null)
            && terminal["producer"]["ExecMainStatus"] == "0"
            && terminal["guard_drained"] == true
            && terminal["timer"]["ActiveState"] == "inactive"
            && terminal["publication_authorized"] == false
            && predecessor_verification_matches(plan, &terminal, &verification),
        "previous epoch 231 replay must have closed, drained and passed its exact private verification",
    )?;
    let checkpoint: SegmentCheckpointSummary =
        serde_json::from_value(terminal["private_output"]["terminal_checkpoint"].clone())
            .map_err(|error| error.to_string())?;
    require(
        checkpoint.slot == BOOTSTRAP
            && checkpoint.slot_complete
            && checkpoint.accounts_hash == BOOTSTRAP_ACCOUNTS
            && checkpoint.last_blockhash == BOOTSTRAP_BLOCK,
        "previous epoch 231 checkpoint differs from the independently pinned bootstrap",
    )?;
    Ok(checkpoint)
}

#[cfg(not(feature = "epoch231-adjacent-99857650-diagnostic"))]
fn predecessor_verification_matches(
    plan: &AdjacentPlan,
    terminal: &Value,
    overlap: &Value,
) -> bool {
    overlap["schema"] == "foundation-epoch231-99841973-private-overlap-v1"
        && overlap["epoch"] == EPOCH
        && overlap["successor_invocation"] == PREDECESSOR
        && overlap["successor"] == json!(&plan.predecessor_terminal)
        && overlap["successor_archive"] == terminal["private_output"]["archive"]
        && overlap["first"] == 99_803_090
        && overlap["last"] == 99_834_333
        && overlap["positions"] == 31_244
        && overlap["terminal_overlap_blockhash"] == THROUGH_BLOCKHASH
        && overlap["normalized_sha256"]
            .as_str()
            .is_some_and(|value| sha(value).is_ok())
        && overlap["publication_authorized"] == false
}

#[cfg(all(
    feature = "epoch231-adjacent-99857650-diagnostic",
    not(any(
        feature = "epoch231-retained-99934488-diagnostic",
        feature = "epoch231-retained-99941839-diagnostic",
        feature = "epoch231-retained-99950049-diagnostic",
        feature = "epoch231-retained-99958116-diagnostic",
    )),
))]
fn predecessor_verification_matches(
    plan: &AdjacentPlan,
    terminal: &Value,
    verification: &Value,
) -> bool {
    plan.predecessor_verification.sha256 == PREDECESSOR_VERIFICATION_SHA
        && verification["schema"]
            == "foundation-epoch231-adjacent-private-verification-completion-v1"
        && verification["epoch"] == EPOCH
        && verification["producer_invocation"] == PREDECESSOR
        && verification["terminal"] == json!(&plan.predecessor_terminal)
        && verification["archive"] == terminal["private_output"]["archive"]
        && verification["manifest"]["path"] == terminal["private_output"]["manifest"]["path"]
        && verification["manifest"]["sha256"] == terminal["private_output"]["manifest"]["sha256"]
        && verification["positions"] == VERIFIED_POSITIONS
        && verification["blocks"] == VERIFIED_BLOCKS
        && verification["verified"] == true
        && verification["publication_authorized"] == false
}

struct AdjacentRestart {
    expected: SegmentCheckpointSummary,
    snapshot: PathBuf,
    invocation: String,
    receipt: PathBuf,
}

impl RestartProof for AdjacentRestart {
    fn snapshot_sha256(&self) -> [u8; 32] {
        sha(SNAPSHOT_SHA).expect("fixed adjacent snapshot digest")
    }

    fn snapshot_size(&self) -> u64 {
        SNAPSHOT_BYTES
    }

    fn restored_verification(&self) -> Result<historical_replay::RestoredCheckpointTrust, String> {
        Ok(historical_replay::RestoredCheckpointTrust::LocalBootstrapWithCanonicalTerminal(END))
    }

    fn covers_trusted_root(&self, _: u64, _: u64, _: u64, _: u64) -> bool {
        false
    }

    fn validate_invocation(
        &self,
        epoch: u64,
        bootstrap: &ReplayBootstrap,
        qualification: Option<QualificationPlan>,
        carried: bool,
        audited: bool,
        retain: bool,
    ) -> Result<(), String> {
        require(
            epoch == EPOCH
                && bootstrap.snapshot_archive() == Some(self.snapshot.as_path())
                && qualification == Some(SEGMENT)
                && !carried
                && !audited
                && !retain,
            "adjacent restart proof applies only to the pinned hour and snapshot",
        )
    }

    fn verify_native_checkpoint(
        &self,
        checkpoint: &historical::HistoricalCheckpoint,
        worker: [u8; 32],
        initialized_cursor: u64,
        ticks_per_slot: u64,
    ) -> Result<(), String> {
        let actual = segment_checkpoint_summary(
            &historical_replay::HistoricalCheckpointSummary::try_from(checkpoint)?,
        );
        require(
            worker == sha(WORKER_SHA)?
                && ticks_per_slot == 64
                && actual.next_write_version == initialized_cursor,
            "adjacent worker digest, tick unit or initialized cursor differs",
        )?;
        checkpoint_matches(&self.expected, &actual)?;
        save(
            &self.receipt,
            json!({
                "schema": "jetstreamer-private-epoch231-adjacent-restart-v1",
                "invocation_id": self.invocation,
                "worker_sha256": WORKER_SHA,
                "snapshot_sha256": SNAPSHOT_SHA,
                "expected_predecessor": self.expected,
                "actual_native_bootstrap": actual,
                "replay_entries_sent": 0,
                "publication_authorized": false,
            }),
        )
    }
}

pub(super) async fn run(
    args: Invocation,
    shutdown: Arc<AtomicBool>,
    cursor: Arc<ReplayCursor>,
    tracker: Arc<RestartTracker>,
) -> Result<(), String> {
    let plan: AdjacentPlan = serde_json::from_slice(&sealed_bytes(&args.plan, 1 << 20)?)
        .map_err(|error| error.to_string())?;
    validate_plan(&plan, &args)?;
    require(
        unsafe { libc::geteuid() } == 1000,
        "epoch 231 adjacent replay requires isolated UID 1000",
    )?;
    let invocation = authenticate_service(UNIT)?;
    verify_node(&plan.node_sha256)?;
    validate_admission(&plan)?;
    check_namespace(&plan.run_root, &args.destination, &plan.index_projection)?;
    let expected = predecessor_checkpoint(&plan)?;
    #[cfg(feature = "epoch231-retained-99919374-diagnostic")]
    retained_99919374::validate_source(&json_evidence(&plan.hourly_source)?)?;
    #[cfg(any(
        feature = "epoch231-retained-99934488-diagnostic",
        feature = "epoch231-retained-99941839-diagnostic",
        feature = "epoch231-retained-99950049-diagnostic",
        feature = "epoch231-retained-99958116-diagnostic",
    ))]
    route::validate_source(&json_evidence(&plan.hourly_source)?)?;
    #[cfg(not(any(
        feature = "epoch231-retained-99919374-diagnostic",
        feature = "epoch231-retained-99934488-diagnostic",
        feature = "epoch231-retained-99941839-diagnostic",
        feature = "epoch231-retained-99950049-diagnostic",
        feature = "epoch231-retained-99958116-diagnostic",
    )))]
    json_evidence(&plan.hourly_source)?;
    require_retained_input(&plan.snapshot.path, SNAPSHOT_BYTES)?;
    sealed_bytes(&plan.worker, 32 << 20)?;
    let genesis = sealed_bytes(&plan.genesis, 1 << 20)?;
    require(
        configured_historical_worker_executable(descriptor())? == plan.worker.path
            && !shutdown.load(Ordering::SeqCst),
        "configured worker differs from the exact adjacent build or shutdown requested",
    )?;
    validate_admission(&plan)?;
    for leaf in ["output", "receipts"] {
        create_private_dir(&plan.run_root.join(leaf))?;
    }
    write_new(&args.destination.join("genesis.tar.bz2"), &genesis)?;
    let receipts = plan.run_root.join("receipts");
    let proof = AdjacentRestart {
        expected,
        snapshot: plan.snapshot.path.clone(),
        invocation: invocation.clone(),
        receipt: receipts.join("live-restart.json"),
    };
    let verifier = Arc::new(SnapshotVerifier::new(
        checkpoint_expectations()?,
        Some(shutdown.clone()),
    ));
    let output = plan.run_root.join(format!(
        "output/epoch-{EPOCH}-slots-{}-{END}.jet",
        BOOTSTRAP + 1
    ));
    let result = run_geyser_replay(
        EPOCH,
        true,
        &args.destination,
        &plan.run_root.join("scratch"),
        &ReplayBootstrap::SnapshotArchive(plan.snapshot.path),
        shutdown.clone(),
        cursor,
        tracker,
        Some(verifier.clone()),
        output.clone(),
        Some(SEGMENT),
        None,
        None,
        None,
        None,
        Some(END),
        None,
        false,
        Some(&proof),
        epoch223_qualification::TailMode::Disabled,
    )
    .await?
    .completed()?;
    let state = result
        .historical_evidence
        .as_ref()
        .ok_or("adjacent replay lacks native terminal evidence")?;
    require(
        std::ptr::eq(result.execution.descriptor, descriptor())
            && result.historical_worker_executable_sha256 == Some(sha(WORKER_SHA)?)
            && state.terminal.slot == END
            && state.terminal.slot_complete
            && Hash::new_from_array(state.terminal.last_blockhash).to_string() == END_BLOCK
            && !state.emitted_write_versions.is_empty()
            && result.carried_state.is_none()
            && proof.receipt.is_file()
            && !shutdown.load(Ordering::SeqCst),
        "adjacent replay did not reach its exact native checkpoint",
    )?;
    verifier.finish()?;
    let (manifest, evidence) = publish_recording(SEGMENT, &output, &result)?;
    save(
        &receipts.join("hourly-replay-complete.json"),
        json!({
            "schema": "jetstreamer-private-epoch231-hourly-replay-complete-v1",
            "epoch": EPOCH,
            "invocation_id": invocation,
            "plan": args.plan,
            "private_output": evidence,
            "first_slot": BOOTSTRAP + 1,
            "last_slot": END,
            "positions": manifest.output_slot_count,
            "terminal": manifest.terminal,
            "publication_authorized": false,
        }),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay() {
        let restart = AdjacentRestart {
            expected: SegmentCheckpointSummary {
                slot: BOOTSTRAP,
                bank_hash: String::new(),
                accounts_hash: BOOTSTRAP_ACCOUNTS.into(),
                last_blockhash: BOOTSTRAP_BLOCK.into(),
                capitalization: 0,
                transaction_count: 0,
                tick_height: 0,
                slot_complete: true,
                write_count: 0,
                next_write_version: 0,
            },
            snapshot: PathBuf::from(SNAPSHOT_NAME),
            invocation: String::new(),
            receipt: PathBuf::new(),
        };
        assert!(matches!(
            restart.restored_verification().unwrap(),
            historical_replay::RestoredCheckpointTrust::LocalBootstrapWithCanonicalTerminal(END)
        ));
    }

    #[cfg(all(
        feature = "epoch231-adjacent-99857650-diagnostic",
        not(any(
            feature = "epoch231-retained-99934488-diagnostic",
            feature = "epoch231-retained-99941839-diagnostic",
            feature = "epoch231-retained-99950049-diagnostic",
            feature = "epoch231-retained-99958116-diagnostic",
        )),
    ))]
    #[test]
    fn adjacent_dispatch_binds_the_verified_predecessor() {
        let evidence = Evidence {
            path: PathBuf::from("/sealed/input"),
            sha256: "1".repeat(64),
        };
        let mut plan = AdjacentPlan {
            schema: "jetstreamer-private-epoch231-adjacent-plan-v1".into(),
            producer_unit: UNIT.into(),
            node_sha256: "2".repeat(64),
            admission: evidence.clone(),
            run_root: PathBuf::from(RUN_ROOT),
            minimum_free_bytes: 1,
            predecessor_terminal: evidence.clone(),
            predecessor_verification: Evidence {
                path: PathBuf::from("/sealed/verification.json"),
                sha256: PREDECESSOR_VERIFICATION_SHA.into(),
            },
            snapshot: evidence.clone(),
            worker: evidence.clone(),
            genesis: evidence.clone(),
            index_projection: evidence.clone(),
            hourly_source: evidence,
        };
        let terminal = json!({"private_output": {
            "archive": {"path":"/archive", "sha256":"content"},
            "manifest": {"path":"/manifest", "sha256":"contents"}
        }});
        let mut verification = json!({
            "schema":"foundation-epoch231-adjacent-private-verification-completion-v1",
            "epoch":EPOCH,
            "producer_invocation":PREDECESSOR,
            "terminal":plan.predecessor_terminal,
            "archive":terminal["private_output"]["archive"],
            "manifest":terminal["private_output"]["manifest"],
            "positions":VERIFIED_POSITIONS,"blocks":VERIFIED_BLOCKS,"verified":true,"publication_authorized":false
        });
        assert!(predecessor_verification_matches(
            &plan,
            &terminal,
            &verification
        ));
        verification["blocks"] = json!(VERIFIED_BLOCKS - 1);
        assert!(!predecessor_verification_matches(
            &plan,
            &terminal,
            &verification
        ));
        verification["blocks"] = json!(VERIFIED_BLOCKS);
        plan.predecessor_verification.sha256 = "3".repeat(64);
        assert!(!predecessor_verification_matches(
            &plan,
            &terminal,
            &verification
        ));
    }

    #[test]
    fn adjacent_dispatch_requires_exact_scope() {
        assert!(select_execution(SCOPE).is_ok());
        assert!(select_execution(HOURLY_SCOPE).is_err());
        assert!(
            select_execution(ExecutionScope {
                bootstrap_slot: BOOTSTRAP - 1,
                ..SCOPE
            })
            .is_err()
        );
        assert!(
            select_execution(ExecutionScope {
                end_inclusive: END + 1,
                ..SCOPE
            })
            .is_err()
        );
        assert!(
            select_execution(ExecutionScope {
                has_restart_proof: false,
                ..SCOPE
            })
            .is_err()
        );
        assert_eq!(
            SEGMENT.slot_count(),
            if cfg!(feature = "epoch231-retained-99958116-diagnostic") {
                38_742
            } else if cfg!(feature = "epoch231-retained-99950049-diagnostic") {
                30_675
            } else if cfg!(feature = "epoch231-retained-99941839-diagnostic") {
                22_465
            } else if cfg!(feature = "epoch231-retained-99934488-diagnostic") {
                15_114
            } else if cfg!(feature = "epoch231-retained-99919374-diagnostic") {
                45_884
            } else if cfg!(feature = "epoch231-retained-99904088-diagnostic") {
                30_598
            } else if cfg!(feature = "epoch231-retained-99896114-diagnostic") {
                22_624
            } else if cfg!(feature = "epoch231-retained-99888826-diagnostic") {
                15_336
            } else if cfg!(feature = "epoch231-adjacent-99881173-diagnostic") {
                7_683
            } else if cfg!(feature = "epoch231-adjacent-99873490-diagnostic") {
                8_123
            } else if cfg!(feature = "epoch231-adjacent-99865367-diagnostic") {
                7_717
            } else if cfg!(feature = "epoch231-adjacent-99857650-diagnostic") {
                7_847
            } else {
                7_830
            }
        );
    }

    #[cfg(feature = "epoch231-retained-99904088-diagnostic")]
    #[test]
    fn next_extension_requires_all_retained_checkpoints() {
        assert_eq!(END, 99_904_088);
        let verifier = SnapshotVerifier::new(checkpoint_expectations().unwrap(), None);
        verifier.verify_legacy_accounts_hash(BOOTSTRAP, BOOTSTRAP_ACCOUNTS.parse().unwrap());
        verifier.verify_legacy_accounts_hash(END, END_ACCOUNTS.parse().unwrap());
        for (slot, accounts) in [
            (PRIOR_END, PRIOR_ACCOUNTS),
            (99_888_826, "FNuNVHdKy9iKdN1LW21vn2WRn3XuHd8xDqoWVoV9Pig4"),
            (99_896_114, "GPWEyGq49pm9FXR4CapPS8FjFePNnbyGqbUUymZumKPE"),
        ] {
            assert!(verifier.finish().is_err());
            verifier.verify_legacy_accounts_hash(slot, accounts.parse().unwrap());
        }
        assert!(verifier.finish().is_ok());
    }

    #[cfg(feature = "epoch231-retained-99896114-diagnostic")]
    #[test]
    fn extension_requires_both_retained_checkpoints() {
        assert_eq!(END, 99_896_114);
        let verifier = SnapshotVerifier::new(checkpoint_expectations().unwrap(), None);
        verifier.verify_legacy_accounts_hash(BOOTSTRAP, BOOTSTRAP_ACCOUNTS.parse().unwrap());
        verifier.verify_legacy_accounts_hash(END, END_ACCOUNTS.parse().unwrap());
        assert!(verifier.finish().is_err());
        verifier.verify_legacy_accounts_hash(PRIOR_END, PRIOR_ACCOUNTS.parse().unwrap());
        assert!(verifier.finish().is_err());
        verifier.verify_legacy_accounts_hash(
            99_888_826,
            "FNuNVHdKy9iKdN1LW21vn2WRn3XuHd8xDqoWVoV9Pig4".parse().unwrap(),
        );
        assert!(verifier.finish().is_ok());
    }

    #[cfg(feature = "epoch231-retained-99888826-diagnostic")]
    #[test]
    fn retained_checkpoint_is_required_before_terminal() {
        assert_eq!(BOOTSTRAP, 99_873_490);
        assert_eq!(END, 99_888_826);
        assert!(
            select_execution(ExecutionScope {
                end_inclusive: PRIOR_END,
                verification_end_inclusive: Some(PRIOR_END),
                ..SCOPE
            })
            .is_err()
        );
        let verifier = SnapshotVerifier::new(checkpoint_expectations().unwrap(), None);
        verifier.verify_legacy_accounts_hash(BOOTSTRAP, BOOTSTRAP_ACCOUNTS.parse().unwrap());
        verifier.verify_legacy_accounts_hash(END, END_ACCOUNTS.parse().unwrap());
        assert!(verifier.finish().is_err());
        verifier.verify_legacy_accounts_hash(PRIOR_END, PRIOR_ACCOUNTS.parse().unwrap());
        assert!(verifier.finish().is_ok());
    }
}
