//! Private replay of the next authenticated epoch 143 hourly window.
use super::{
    checkpoint_continuation::{
        Evidence, RestartProof, authenticate_service, available_bytes, checkpoint_matches, require,
        require_no_checksum, require_retained_input, sealed_bytes, sha,
    },
    *,
};
use jetstreamer_node::{
    archive_checksum::{
        archive_file_identity, open_regular_nofollow, path_matches_archive_identity,
    },
    segment_manifest::read_and_validate_segment_manifest_from,
};
use serde::Deserialize;
use std::os::unix::fs::MetadataExt;

const WORKER: &str = "/usr/local/lib/jetstreamer/deploy-epochs144-147-upgradeable-loader-20261016-v1/jetstreamer-historical-worker-v1-4-25";
const WORKER_SHA: &str = "2cca500106d274ebfbbc8c5bfa0e6e8343cd5e41003f9e82c93282800732d8c8";

pub(super) struct HourlyScope {
    bootstrap_slot: u64,
    terminal_slot: u64,
    bootstrap_hash: &'static str,
    terminal_hash: &'static str,
    snapshot: &'static str,
    snapshot_bytes: u64,
    snapshot_generation: u64,
    snapshot_crc32c: &'static str,
    snapshot_md5: &'static str,
    prefix_schema: &'static str,
    prefix_invocation: &'static str,
    prefix_archive: &'static str,
    prefix_start: u64,
    run: &'static str,
    unit: &'static str,
    plan_schema: &'static str,
    plan_argument: &'static str,
    digest_argument: &'static str,
    output_archive: &'static str,
}

impl HourlyScope {
    fn qualification(&self) -> QualificationPlan {
        QualificationPlan {
            epoch: 143,
            bootstrap_slot: self.bootstrap_slot,
            replay_start: self.bootstrap_slot + 1,
            output_slot_start: self.bootstrap_slot + 1,
            end_inclusive: self.terminal_slot,
        }
    }
}

const SECOND: HourlyScope = HourlyScope {
    bootstrap_slot: 61_787_631,
    terminal_slot: 61_794_627,
    bootstrap_hash: "2y3Q8vdnvB77rU4KHomsesrMWeTPrh9hsp9shn1uEwus",
    terminal_hash: "F5gLqfR7HTZm7ntqYzvLuy7NXPnXHLpJSWpeuDfTRqiZ",
    snapshot: "snapshot-61787631-2y3Q8vdnvB77rU4KHomsesrMWeTPrh9hsp9shn1uEwus.tar.zst",
    snapshot_bytes: 2_350_018_921,
    snapshot_generation: 1_634_786_651_485_428,
    snapshot_crc32c: "w7Xg4w==",
    snapshot_md5: "NMBdYE4IMm4fIxcYNVPdkg==",
    prefix_schema: "horizon-143-private-first-hourly-acceptance-v1",
    prefix_invocation: "4514e85834c34152ae0ecfde8a42001d",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-first-hourly-20261127-v1/epoch-143-first-hourly.jet",
    prefix_start: 61_776_000,
    run: "/home/sol/.jetstreamer-private/epoch143-second-hourly-20261128-v1",
    unit: "horizon-qualify-143-second-hourly-20261128-v2.service",
    plan_schema: "horizon-143-private-second-hourly-native-plan-v1",
    plan_argument: "--epoch143-hourly-plan=",
    digest_argument: "--epoch143-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61794627.jet",
};

const THIRD: HourlyScope = HourlyScope {
    bootstrap_slot: 61_794_627,
    terminal_slot: 61_801_662,
    bootstrap_hash: "F5gLqfR7HTZm7ntqYzvLuy7NXPnXHLpJSWpeuDfTRqiZ",
    terminal_hash: "3BhFc2Ga2gPdev2PoPzuErBNUSKPLG1bqgKReUVceMjo",
    snapshot: "snapshot-61794627-F5gLqfR7HTZm7ntqYzvLuy7NXPnXHLpJSWpeuDfTRqiZ.tar.zst",
    snapshot_bytes: 2_281_234_678,
    snapshot_generation: 1_634_786_652_729_645,
    snapshot_crc32c: "gyiB5A==",
    snapshot_md5: "+O+1pE1eCpUKoMMFeRd9Pw==",
    prefix_schema: "horizon-143-private-second-hourly-independent-acceptance-v1",
    prefix_invocation: "004593b7e31f4568b153befabbd4e0c9",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-second-hourly-20261128-v1/epoch-143-through-61794627.jet",
    prefix_start: 61_787_632,
    run: "/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1",
    unit: "horizon-qualify-143-third-hourly-20261128-v1.service",
    plan_schema: "horizon-143-private-third-hourly-native-plan-v1",
    plan_argument: "--epoch143-third-hourly-plan=",
    digest_argument: "--epoch143-third-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61801662.jet",
};

const FOURTH: HourlyScope = HourlyScope {
    bootstrap_slot: THIRD.terminal_slot,
    terminal_slot: 61_808_486,
    bootstrap_hash: THIRD.terminal_hash,
    terminal_hash: "5qhGfL5MJfRH29J3S5qaKJQCtZ9gdTA3PouBy97gAWoM",
    snapshot: "snapshot-61801662-3BhFc2Ga2gPdev2PoPzuErBNUSKPLG1bqgKReUVceMjo.tar.zst",
    snapshot_bytes: 2_500_844_205,
    snapshot_generation: 1_634_786_655_674_283,
    snapshot_crc32c: "peF9Cw==",
    snapshot_md5: "ILcvrZ7ihbc3jusrPcLjBQ==",
    prefix_schema: "horizon-143-private-third-hourly-independent-acceptance-v1",
    prefix_invocation: "41c5ecff798649b58ca2c8a2fdd9971e",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-third-hourly-20261128-v1/epoch-143-through-61801662.jet",
    prefix_start: THIRD.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1",
    unit: "horizon-qualify-143-fourth-hourly-20261128-v1.service",
    plan_schema: "horizon-143-private-fourth-hourly-native-plan-v1",
    plan_argument: "--epoch143-fourth-hourly-plan=",
    digest_argument: "--epoch143-fourth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61808486.jet",
};

const FIFTH: HourlyScope = HourlyScope {
    bootstrap_slot: FOURTH.terminal_slot,
    terminal_slot: 61_818_362,
    bootstrap_hash: FOURTH.terminal_hash,
    terminal_hash: "8KBaz3kPazQ7DtjFp9ppYQBLoGCST42KaMquSQN9FSnT",
    snapshot: "snapshot-61808486-5qhGfL5MJfRH29J3S5qaKJQCtZ9gdTA3PouBy97gAWoM.tar.zst",
    snapshot_bytes: 2_453_854_177,
    snapshot_generation: 1_634_786_654_834_209,
    snapshot_crc32c: "ViI60w==",
    snapshot_md5: "eTVGIXtbv29dA/zGvFoRag==",
    prefix_schema: "horizon-143-private-fourth-hourly-independent-acceptance-v1",
    prefix_invocation: "379ae43bb99f4d03bdd925547a831ab5",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-fourth-hourly-20261128-v1/epoch-143-through-61808486.jet",
    prefix_start: FOURTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-fifth-hourly-20261129-v1",
    unit: "horizon-qualify-143-fifth-hourly-20261129-v1.service",
    plan_schema: "horizon-143-private-fifth-hourly-native-plan-v1",
    plan_argument: "--epoch143-fifth-hourly-plan=",
    digest_argument: "--epoch143-fifth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61818362.jet",
};

const SIXTH: HourlyScope = HourlyScope {
    bootstrap_slot: FIFTH.terminal_slot,
    terminal_slot: 61_819_933,
    bootstrap_hash: FIFTH.terminal_hash,
    terminal_hash: "GEFRxDwbhUyaUrr8VNnv3doxPkXG6HEEcR7qYSnXPYqY",
    snapshot: "snapshot-61818362-8KBaz3kPazQ7DtjFp9ppYQBLoGCST42KaMquSQN9FSnT.tar.zst",
    snapshot_bytes: 2_398_454_039,
    snapshot_generation: 1_634_786_434_962_169,
    snapshot_crc32c: "mBRz3A==",
    snapshot_md5: "vF5fi1BLYIBbAXqidR7ZcQ==",
    prefix_schema: "horizon-143-private-fifth-hourly-independent-acceptance-v1",
    prefix_invocation: "f88b3f1e2b1c48aeb4bc9e290f3fec60",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-fifth-hourly-20261129-v1/epoch-143-through-61818362.jet",
    prefix_start: FIFTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-sixth-hourly-20261130-v1",
    unit: "horizon-qualify-143-sixth-hourly-20261130-v1.service",
    plan_schema: "horizon-143-private-sixth-hourly-native-plan-v1",
    plan_argument: "--epoch143-sixth-hourly-plan=",
    digest_argument: "--epoch143-sixth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61819933.jet",
};

const SEVENTH: HourlyScope = HourlyScope {
    bootstrap_slot: SIXTH.terminal_slot,
    terminal_slot: 61_825_621,
    bootstrap_hash: SIXTH.terminal_hash,
    terminal_hash: "8VNYe67ypqhFGh2xqQR2ZTBsLioUeMvkuodDAxAyw6ca",
    snapshot: "snapshot-61819933-GEFRxDwbhUyaUrr8VNnv3doxPkXG6HEEcR7qYSnXPYqY.tar.zst",
    snapshot_bytes: 2_444_393_233,
    snapshot_generation: 1_634_786_656_630_013,
    snapshot_crc32c: "M1a0cA==",
    snapshot_md5: "C3O0Zc00xLqGnK2+NxWLWg==",
    prefix_schema: "horizon-143-private-sixth-hourly-independent-acceptance-v1",
    prefix_invocation: "448bccf8156c4cc38c74d3ef387bfbd5",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-sixth-hourly-20261130-v1/epoch-143-through-61819933.jet",
    prefix_start: SIXTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-seventh-hourly-20261130-v1",
    unit: "horizon-qualify-143-seventh-hourly-20261130-v1.service",
    plan_schema: "horizon-143-private-seventh-hourly-native-plan-v1",
    plan_argument: "--epoch143-seventh-hourly-plan=",
    digest_argument: "--epoch143-seventh-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61825621.jet",
};

const EIGHTH: HourlyScope = HourlyScope {
    bootstrap_slot: SEVENTH.terminal_slot,
    terminal_slot: 61_827_172,
    bootstrap_hash: SEVENTH.terminal_hash,
    terminal_hash: "FEpBYB8fVMcznbJddhJMHLvnQHfZb91Q9Qrdv8rNFPBG",
    snapshot: "snapshot-61825621-8VNYe67ypqhFGh2xqQR2ZTBsLioUeMvkuodDAxAyw6ca.tar.zst",
    snapshot_bytes: 2_576_338_171,
    snapshot_generation: 1_634_786_446_162_531,
    snapshot_crc32c: "NyvQKQ==",
    snapshot_md5: "i3M/bKZ7pwOarY0oz1j1kw==",
    prefix_schema: "horizon-143-private-seventh-hourly-independent-acceptance-v1",
    prefix_invocation: "5ae469a6ab704487ada61a5792e35081",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-seventh-hourly-20261130-v1/epoch-143-through-61825621.jet",
    prefix_start: SEVENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-eighth-hourly-20261130-v1",
    unit: "horizon-qualify-143-eighth-hourly-20261130-v1.service",
    plan_schema: "horizon-143-private-eighth-hourly-native-plan-v1",
    plan_argument: "--epoch143-eighth-hourly-plan=",
    digest_argument: "--epoch143-eighth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61827172.jet",
};

const NINTH: HourlyScope = HourlyScope {
    bootstrap_slot: EIGHTH.terminal_slot,
    terminal_slot: 61_832_751,
    bootstrap_hash: EIGHTH.terminal_hash,
    terminal_hash: "DdAjW4epdx8kDSdS2Pzgg8cJhU5b2Me7ryBBRErfGfz4",
    snapshot: "snapshot-61827172-FEpBYB8fVMcznbJddhJMHLvnQHfZb91Q9Qrdv8rNFPBG.tar.zst",
    snapshot_bytes: 2_195_818_006,
    snapshot_generation: 1_634_786_648_736_021,
    snapshot_crc32c: "eGYakw==",
    snapshot_md5: "kpZp0dgLS48h6QVoOF9Ptg==",
    prefix_schema: "horizon-143-private-eighth-hourly-independent-acceptance-v1",
    prefix_invocation: "77128216562c44cd8ed57f997e40fc41",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-eighth-hourly-20261130-v1/epoch-143-through-61827172.jet",
    prefix_start: EIGHTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-ninth-hourly-20261130-v1",
    unit: "horizon-qualify-143-ninth-hourly-20261130-v1.service",
    plan_schema: "horizon-143-private-ninth-hourly-native-plan-v1",
    plan_argument: "--epoch143-ninth-hourly-plan=",
    digest_argument: "--epoch143-ninth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61832751.jet",
};

const TENTH: HourlyScope = HourlyScope {
    bootstrap_slot: NINTH.terminal_slot,
    terminal_slot: 61_834_190,
    bootstrap_hash: NINTH.terminal_hash,
    terminal_hash: "3Eu9uUsdiGBTKNy6AL1qgQLAFNDGuBFkzKeQSgCSfxPH",
    snapshot: "snapshot-61832751-DdAjW4epdx8kDSdS2Pzgg8cJhU5b2Me7ryBBRErfGfz4.tar.zst",
    snapshot_bytes: 2_323_064_437,
    snapshot_generation: 1_634_786_439_941_465,
    snapshot_crc32c: "1B6Wng==",
    snapshot_md5: "bq3octFFM04q03KvJYbuFQ==",
    prefix_schema: "horizon-143-private-ninth-hourly-independent-acceptance-v1",
    prefix_invocation: "c3663fa6fd874553b298cdf18aca87b8",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-ninth-hourly-20261130-v1/epoch-143-through-61832751.jet",
    prefix_start: NINTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-tenth-hourly-20261130-v1",
    unit: "horizon-qualify-143-tenth-hourly-20261130-v1.service",
    plan_schema: "horizon-143-private-tenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-tenth-hourly-plan=",
    digest_argument: "--epoch143-tenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61834190.jet",
};

const ELEVENTH: HourlyScope = HourlyScope {
    bootstrap_slot: TENTH.terminal_slot,
    terminal_slot: 61_841_193,
    bootstrap_hash: TENTH.terminal_hash,
    terminal_hash: "4LyzhPqfRw1nLdMKh7JQPdCqEWXTJqjJ4SLCNe3aYE7f",
    snapshot: "snapshot-61834190-3Eu9uUsdiGBTKNy6AL1qgQLAFNDGuBFkzKeQSgCSfxPH.tar.zst",
    snapshot_bytes: 2_315_228_280,
    snapshot_generation: 1_634_786_655_306_285,
    snapshot_crc32c: "7vorYw==",
    snapshot_md5: "Gv6iq887ybHZZ5KlcG/5oQ==",
    prefix_schema: "horizon-143-private-tenth-hourly-independent-acceptance-v1",
    prefix_invocation: "394b22fcab374b158d6f32da17ab5213",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-tenth-hourly-20261130-v1/epoch-143-through-61834190.jet",
    prefix_start: TENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-eleventh-hourly-20261201-v1",
    unit: "horizon-qualify-143-eleventh-hourly-20261201-v1.service",
    plan_schema: "horizon-143-private-eleventh-hourly-native-plan-v1",
    plan_argument: "--epoch143-eleventh-hourly-plan=",
    digest_argument: "--epoch143-eleventh-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61841193.jet",
};

const TWELFTH: HourlyScope = HourlyScope {
    bootstrap_slot: ELEVENTH.terminal_slot,
    terminal_slot: 61_848_377,
    bootstrap_hash: ELEVENTH.terminal_hash,
    terminal_hash: "AyZrx2cckLaEziiGF56azVNugdvMaW4ZEPFkCKStcWqV",
    snapshot: "snapshot-61841193-4LyzhPqfRw1nLdMKh7JQPdCqEWXTJqjJ4SLCNe3aYE7f.tar.zst",
    snapshot_bytes: 2_795_213_789,
    snapshot_generation: 1_634_786_669_995_438,
    snapshot_crc32c: "aASuzA==",
    snapshot_md5: "VVaR1FdTH4Bh6u879tUiDg==",
    prefix_schema: "horizon-143-private-eleventh-hourly-independent-acceptance-v1",
    prefix_invocation: "58bba2e94cfe4ad38c04b9a17295c5a1",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-eleventh-hourly-20261201-v1/epoch-143-through-61841193.jet",
    prefix_start: ELEVENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-twelfth-hourly-20261201-v1",
    unit: "horizon-qualify-143-twelfth-hourly-20261201-v1.service",
    plan_schema: "horizon-143-private-twelfth-hourly-native-plan-v1",
    plan_argument: "--epoch143-twelfth-hourly-plan=",
    digest_argument: "--epoch143-twelfth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61848377.jet",
};
const THIRTEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: TWELFTH.terminal_slot,
    terminal_slot: 61_855_654,
    bootstrap_hash: TWELFTH.terminal_hash,
    terminal_hash: "rwGcUChvCWus8BAd632SSWpLetc8rM4AUD2ATTnoSnH",
    snapshot: "snapshot-61848377-AyZrx2cckLaEziiGF56azVNugdvMaW4ZEPFkCKStcWqV.tar.zst",
    snapshot_bytes: 2_675_632_083,
    snapshot_generation: 1_634_786_664_614_142,
    snapshot_crc32c: "tFtykg==",
    snapshot_md5: "G1GugTkyHyjklJAJfZeaiQ==",
    prefix_schema: "horizon-143-private-twelfth-hourly-independent-acceptance-v1",
    prefix_invocation: "4228143b5bc4439981f1ac2fa13b95f9",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-twelfth-hourly-20261201-v1/epoch-143-through-61848377.jet",
    prefix_start: TWELFTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-thirteenth-hourly-20261201-v1",
    unit: "horizon-qualify-143-thirteenth-hourly-20261201-v1.service",
    plan_schema: "horizon-143-private-thirteenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-thirteenth-hourly-plan=",
    digest_argument: "--epoch143-thirteenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61855654.jet",
};
const FOURTEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: THIRTEENTH.terminal_slot,
    terminal_slot: 61_862_719,
    bootstrap_hash: THIRTEENTH.terminal_hash,
    terminal_hash: "VWtZnmGgAS3WpPaW1csAh4aNXZfVfKHsrRfws8rjK4n",
    snapshot: "snapshot-61855654-rwGcUChvCWus8BAd632SSWpLetc8rM4AUD2ATTnoSnH.tar.zst",
    snapshot_bytes: 2_751_360_112,
    snapshot_generation: 1_634_786_666_739_272,
    snapshot_crc32c: "cIezFg==",
    snapshot_md5: "OQw7GgkmFUeSE8C4qO0npQ==",
    prefix_schema: "horizon-143-private-thirteenth-hourly-independent-acceptance-v1",
    prefix_invocation: "60377bad1727454a85377fc9915c2e0d",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-thirteenth-hourly-20261201-v1/epoch-143-through-61855654.jet",
    prefix_start: THIRTEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-fourteenth-hourly-20261201-v1",
    unit: "horizon-qualify-143-fourteenth-hourly-20261201-v1.service",
    plan_schema: "horizon-143-private-fourteenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-fourteenth-hourly-plan=",
    digest_argument: "--epoch143-fourteenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61862719.jet",
};

const FIFTEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: FOURTEENTH.terminal_slot,
    terminal_slot: 61_869_844,
    bootstrap_hash: FOURTEENTH.terminal_hash,
    terminal_hash: "8ghnBweXjzUCnmtt7SdYZeFqodB3pfKkQFCfc8GZMVgw",
    snapshot: "snapshot-61862719-VWtZnmGgAS3WpPaW1csAh4aNXZfVfKHsrRfws8rjK4n.tar.zst",
    snapshot_bytes: 3_034_973_666,
    snapshot_generation: 1_634_786_692_815_510,
    snapshot_crc32c: "2kUgLA==",
    snapshot_md5: "YQg05/I7hUBZT2igukEg/A==",
    prefix_schema: "horizon-143-private-fourteenth-hourly-independent-acceptance-v1",
    prefix_invocation: "fce105014f814f18bf81058b1ddb211f",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-fourteenth-hourly-20261201-v1/epoch-143-through-61862719.jet",
    prefix_start: FOURTEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-fifteenth-hourly-20261202-v1",
    unit: "horizon-qualify-143-fifteenth-hourly-20261202-v1.service",
    plan_schema: "horizon-143-private-fifteenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-fifteenth-hourly-plan=",
    digest_argument: "--epoch143-fifteenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61869844.jet",
};
const SIXTEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: FIFTEENTH.terminal_slot,
    terminal_slot: 61_877_090,
    bootstrap_hash: FIFTEENTH.terminal_hash,
    terminal_hash: "FRQ347GUgNcvea85t9ZthtPMKTjacHMFtXRhMh2RKWyX",
    snapshot: "snapshot-61869844-8ghnBweXjzUCnmtt7SdYZeFqodB3pfKkQFCfc8GZMVgw.tar.zst",
    snapshot_bytes: 3_096_848_288,
    snapshot_generation: 1_634_786_676_620_921,
    snapshot_crc32c: "WRESDg==",
    snapshot_md5: "SlEYVb7Y7rr0da0Fz4jn3w==",
    prefix_schema: "horizon-143-private-fifteenth-hourly-independent-acceptance-v1",
    prefix_invocation: "c77d1e6fe2994fd8b113d87e4e3deed6",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-fifteenth-hourly-20261202-v1/epoch-143-through-61869844.jet",
    prefix_start: FIFTEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-sixteenth-hourly-20261202-v1",
    unit: "horizon-qualify-143-sixteenth-hourly-20261202-v1.service",
    plan_schema: "horizon-143-private-sixteenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-sixteenth-hourly-plan=",
    digest_argument: "--epoch143-sixteenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61877090.jet",
};
const SEVENTEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: SIXTEENTH.terminal_slot,
    terminal_slot: 61_884_019,
    bootstrap_hash: SIXTEENTH.terminal_hash,
    terminal_hash: "6it7R87gAQD1Mvh4cTeyXznvzKZ4N4gV4T2yRKkuGbsW",
    snapshot: "snapshot-61877090-FRQ347GUgNcvea85t9ZthtPMKTjacHMFtXRhMh2RKWyX.tar.zst",
    snapshot_bytes: 3_129_247_050,
    snapshot_generation: 1_634_786_678_089_008,
    snapshot_crc32c: "TTLSAw==",
    snapshot_md5: "WT1L1bEGlvMOqV7zSUvrBQ==",
    prefix_schema: "horizon-143-private-sixteenth-hourly-independent-acceptance-v1",
    prefix_invocation: "03cf8bcd1ee24d39947348026fa3f5d3",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-sixteenth-hourly-20261202-v1/epoch-143-through-61877090.jet",
    prefix_start: SIXTEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-seventeenth-hourly-20261202-v1",
    unit: "horizon-qualify-143-seventeenth-hourly-20261202-v1.service",
    plan_schema: "horizon-143-private-seventeenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-seventeenth-hourly-plan=",
    digest_argument: "--epoch143-seventeenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61884019.jet",
};
const EIGHTEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: SEVENTEENTH.terminal_slot,
    terminal_slot: 61_891_315,
    bootstrap_hash: SEVENTEENTH.terminal_hash,
    terminal_hash: "GWyaC5zTJ1CdkBddtg87pEHHzG3gTMErDgdbNx2wfoaR",
    snapshot: "snapshot-61884019-6it7R87gAQD1Mvh4cTeyXznvzKZ4N4gV4T2yRKkuGbsW.tar.zst",
    snapshot_bytes: 3_401_838_726,
    snapshot_generation: 1_634_786_675_901_966,
    snapshot_crc32c: "qGVqGA==",
    snapshot_md5: "VhlwKx/v573PchFhN3i2Xw==",
    prefix_schema: "horizon-143-private-seventeenth-hourly-independent-acceptance-v1",
    prefix_invocation: "51480f87c8ab488abd70d6eb566ce2d1",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-seventeenth-hourly-20261202-v1/epoch-143-through-61884019.jet",
    prefix_start: SEVENTEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-eighteenth-hourly-20261203-v1",
    unit: "horizon-qualify-143-eighteenth-hourly-20261203-v1.service",
    plan_schema: "horizon-143-private-eighteenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-eighteenth-hourly-plan=",
    digest_argument: "--epoch143-eighteenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61891315.jet",
};
const NINETEENTH: HourlyScope = HourlyScope {
    bootstrap_slot: EIGHTEENTH.terminal_slot,
    terminal_slot: 61_898_774,
    bootstrap_hash: EIGHTEENTH.terminal_hash,
    terminal_hash: "3jXL6aoqMtZeG1DuDe6FLCjHrVDhJFmDqwWjZHsL4QCF",
    snapshot: "snapshot-61891315-GWyaC5zTJ1CdkBddtg87pEHHzG3gTMErDgdbNx2wfoaR.tar.zst",
    snapshot_bytes: 3_216_406_939,
    snapshot_generation: 1_634_786_674_955_808,
    snapshot_crc32c: "DliClQ==",
    snapshot_md5: "OfuhmeqBHFnxhFM8HzcHjw==",
    prefix_schema: "horizon-143-private-eighteenth-hourly-independent-acceptance-v1",
    prefix_invocation: "9378e9d5ef9647fe9e3f6f346377f4d3",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-eighteenth-hourly-20261203-v1/epoch-143-through-61891315.jet",
    prefix_start: EIGHTEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-nineteenth-hourly-20261203-v1",
    unit: "horizon-qualify-143-nineteenth-hourly-20261203-v1.service",
    plan_schema: "horizon-143-private-nineteenth-hourly-native-plan-v1",
    plan_argument: "--epoch143-nineteenth-hourly-plan=",
    digest_argument: "--epoch143-nineteenth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61898774.jet",
};

const TWENTIETH: HourlyScope = HourlyScope {
    bootstrap_slot: NINETEENTH.terminal_slot,
    terminal_slot: 61_906_103,
    bootstrap_hash: NINETEENTH.terminal_hash,
    terminal_hash: "7aBzXSJMi4VT9fEqNS1pgDC72yoJGidnZLFZU8CCaQ4S",
    snapshot: "snapshot-61898774-3jXL6aoqMtZeG1DuDe6FLCjHrVDhJFmDqwWjZHsL4QCF.tar.zst",
    snapshot_bytes: 3_477_456_358,
    snapshot_generation: 1_634_786_681_657_202,
    snapshot_crc32c: "M5e2Og==",
    snapshot_md5: "HPU5Gkm+YheR6yT6X6v+MA==",
    prefix_schema: "horizon-143-private-nineteenth-hourly-independent-acceptance-v1",
    prefix_invocation: "8274fb939f2f440daf0df7b84400c1b4",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-nineteenth-hourly-20261203-v1/epoch-143-through-61898774.jet",
    prefix_start: NINETEENTH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-twentieth-hourly-20261203-v1",
    unit: "horizon-qualify-143-twentieth-hourly-20261203-v1.service",
    plan_schema: "horizon-143-private-twentieth-hourly-native-plan-v1",
    plan_argument: "--epoch143-twentieth-hourly-plan=",
    digest_argument: "--epoch143-twentieth-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61906103.jet",
};

const TWENTYFIRST: HourlyScope = HourlyScope {
    bootstrap_slot: TWENTIETH.terminal_slot,
    terminal_slot: 61_913_346,
    bootstrap_hash: TWENTIETH.terminal_hash,
    terminal_hash: "Fwe3VnuTyJgAX1EVmisheHCkWSA27tkgh4bK7NcBJWog",
    snapshot: "snapshot-61906103-7aBzXSJMi4VT9fEqNS1pgDC72yoJGidnZLFZU8CCaQ4S.tar.zst",
    snapshot_bytes: 3_483_932_251,
    snapshot_generation: 1_634_786_715_111_023,
    snapshot_crc32c: "dS1CYQ==",
    snapshot_md5: "/Wb67JMuvHf23e4Rm/dwKg==",
    prefix_schema: "horizon-143-private-twentieth-hourly-independent-acceptance-v1",
    prefix_invocation: "b1b3781d84c645489aa5d99af687c67d",
    prefix_archive: "/home/sol/.jetstreamer-private/epoch143-twentieth-hourly-20261203-v1/epoch-143-through-61906103.jet",
    prefix_start: TWENTIETH.bootstrap_slot + 1,
    run: "/home/sol/.jetstreamer-private/epoch143-twentyfirst-hourly-20261204-v1",
    unit: "horizon-qualify-143-twentyfirst-hourly-20261204-v1.service",
    plan_schema: "horizon-143-private-twentyfirst-hourly-native-plan-v1",
    plan_argument: "--epoch143-twentyfirst-hourly-plan=",
    digest_argument: "--epoch143-twentyfirst-hourly-plan-sha256=",
    output_archive: "epoch-143-through-61913346.jet",
};

const NINETEENTH_BOOTSTRAP: (u64, &str, &str) = (
    NINETEENTH.bootstrap_slot,
    "Ei5XT7W5Cx6eJ3gWSB5XcUab8ZKhS7hMXUTCihceQEpn",
    "G9r11vCpLzDX6cnjrjWBTwzA14Ls4smHAukhQsR3Bt3g",
);
const NINETEENTH_TERMINAL: (u64, &str, &str) = (
    NINETEENTH.terminal_slot,
    "8Nw4gMAxbqa1nvU5XTAFTBF8cBtp6eQUaPCTSiDDBk6j",
    "3AiKmwH1yPYst4T9fqdZGWKUYzs4ckn8DqVaivXC4QvT",
);

const TWENTIETH_TERMINAL: SignedEndpoint = (
    TWENTIETH.terminal_slot,
    "EjjvseQoFh4aVXfwTe7dkroXkwJuoZQExv5vP9idUWRT",
    "3tMdExhVzjUjRS4nn7CJDPfBWgg8NA2kcYr9ivSaDfzm",
);

const TWENTYFIRST_TERMINAL: SignedEndpoint = (
    TWENTYFIRST.terminal_slot,
    "3cBX5ggb7i2eqcMr64knsU7gF3ntxLvLt8ZYugU5ucWv",
    "HgbpYcCBNoM5SEQsJ7Y94nhQdtNn8o7U7inbPQbN78V4",
);

type SignedEndpoint = (u64, &'static str, &'static str);

fn signed_endpoints(scope: &HourlyScope) -> Option<(SignedEndpoint, SignedEndpoint)> {
    if scope.plan_schema == NINETEENTH.plan_schema {
        Some((NINETEENTH_BOOTSTRAP, NINETEENTH_TERMINAL))
    } else if scope.plan_schema == TWENTIETH.plan_schema {
        Some((NINETEENTH_TERMINAL, TWENTIETH_TERMINAL))
    } else if scope.plan_schema == TWENTYFIRST.plan_schema {
        Some((TWENTIETH_TERMINAL, TWENTYFIRST_TERMINAL))
    } else {
        None
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    prefix_acceptance: Evidence,
    snapshot_custody: Evidence,
    minimum_free_bytes: u64,
}

#[derive(Deserialize)]
struct Acceptance {
    schema: String,
    producer_invocation_id: String,
    archive: Evidence,
    archive_bytes: u64,
    segment_manifest: Evidence,
    terminal_slot: u64,
    output_slot_start: u64,
    output_slot_count: u64,
    publication_authorized: bool,
    resource_credit_bytes: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Custody {
    schema: String,
    generation: u64,
    slot: u64,
    bytes: u64,
    snapshot: Evidence,
    crc32c: String,
    md5: String,
}

pub(super) fn parse(args: &[String]) -> Result<(&'static HourlyScope, Evidence), String> {
    let [epoch, root, verify, plan, digest] = args else {
        return Err(
            "expected 143 PRIVATE_ROOT --verify and the exact hourly plan and digest flags".into(),
        );
    };
    let scope = [
        &SECOND,
        &THIRD,
        &FOURTH,
        &FIFTH,
        &SIXTH,
        &SEVENTH,
        &EIGHTH,
        &NINTH,
        &TENTH,
        &ELEVENTH,
        &TWELFTH,
        &THIRTEENTH,
        &FOURTEENTH,
        &FIFTEENTH,
        &SIXTEENTH,
        &SEVENTEENTH,
        &EIGHTEENTH,
        &NINETEENTH,
        &TWENTIETH,
        &TWENTYFIRST,
    ]
    .into_iter()
    .find(|scope| root == scope.run)
    .ok_or("unexpected epoch 143 hourly command")?;
    let path = PathBuf::from(
        plan.strip_prefix(scope.plan_argument)
            .ok_or("missing plan")?,
    );
    let digest = digest
        .strip_prefix(scope.digest_argument)
        .ok_or("missing plan digest")?;
    require(
        epoch == "143" && verify == "--verify" && path.is_absolute() && sha(digest)? != [0; 32],
        "unexpected epoch 143 hourly command",
    )?;
    Ok((
        scope,
        Evidence {
            path,
            sha256: digest.into(),
        },
    ))
}

struct Restart {
    scope: &'static HourlyScope,
    terminal: SegmentCheckpointSummary,
    snapshot: PathBuf,
    snapshot_sha: [u8; 32],
}

impl RestartProof for Restart {
    fn snapshot_sha256(&self) -> [u8; 32] {
        self.snapshot_sha
    }

    fn snapshot_size(&self) -> u64 {
        self.scope.snapshot_bytes
    }

    fn restored_verification(&self) -> Result<historical_replay::RestoredCheckpointTrust, String> {
        Ok(
            historical_replay::RestoredCheckpointTrust::LocalBootstrapWithCanonicalTerminal(
                self.scope.terminal_slot,
            ),
        )
    }

    fn covers_trusted_root(&self, _: u64, _: u64, _: u64, _: u64) -> bool {
        false
    }

    fn validate_invocation(
        &self,
        epoch: u64,
        bootstrap: &ReplayBootstrap,
        plan: Option<QualificationPlan>,
        carried: bool,
        audited: bool,
        retain: bool,
    ) -> Result<(), String> {
        require(
            epoch == 143
                && plan == Some(self.scope.qualification())
                && !carried
                && !audited
                && !retain
                && bootstrap.snapshot_archive() == Some(self.snapshot.as_path()),
            "hourly restart proof crossed its exact runtime window",
        )
    }

    fn verify_native_checkpoint(
        &self,
        worker_cut: &historical::HistoricalCheckpoint,
        worker: [u8; 32],
        cursor: u64,
        ticks_per_slot: u64,
    ) -> Result<(), String> {
        let current = segment_checkpoint_summary(
            &historical_replay::HistoricalCheckpointSummary::try_from(worker_cut)?,
        );
        require(
            worker == sha(WORKER_SHA)?
                && ticks_per_slot == 64
                && current.next_write_version == cursor,
            "unexpected epoch 143 worker or native write cursor",
        )?;
        checkpoint_matches(&self.terminal, &current)?;
        info!(
            "epoch 143 verified the same worker's full restored checkpoint at slot {} before replay entries",
            self.scope.bootstrap_slot
        );
        Ok(())
    }
}

fn verify_signed_endpoint(
    checkpoint: &SegmentCheckpointSummary,
    (slot, bank_hash, last_blockhash): (u64, &str, &str),
) -> Result<(), String> {
    require(
        checkpoint.slot == slot
            && checkpoint.bank_hash == bank_hash
            && checkpoint.last_blockhash == last_blockhash,
        "epoch 143 checkpoint differs from the signed Bank or finalized blockhash",
    )
}

fn validated_prefix(
    scope: &HourlyScope,
    accepted: Acceptance,
) -> Result<SegmentCheckpointSummary, String> {
    let archive = &accepted.archive.path;
    let manifest = &accepted.segment_manifest.path;
    require(
        accepted.schema == scope.prefix_schema
            && accepted.producer_invocation_id == scope.prefix_invocation
            && archive == Path::new(scope.prefix_archive)
            && manifest == &archive.with_extension("jet.segment.json")
            && accepted.terminal_slot == scope.bootstrap_slot
            && accepted.output_slot_start == scope.prefix_start
            && accepted.output_slot_count == scope.bootstrap_slot - scope.prefix_start + 1
            && !accepted.publication_authorized
            && accepted.resource_credit_bytes == 0,
        "foreign epoch 143 prefix acceptance",
    )?;
    require_retained_input(archive, accepted.archive_bytes)?;
    require_no_checksum(archive)?;
    let fd = open_regular_nofollow(archive).map_err(|err| err.to_string())?;
    let archive_id = archive_file_identity(&fd).map_err(|err| err.to_string())?;
    let bound_manifest = || -> Result<(), String> {
        let raw = fs::read(manifest).map_err(|err| err.to_string())?;
        require(
            raw.len() <= 1 << 20
                && <[u8; 32]>::from(Sha256::digest(&raw))
                    == sha(&accepted.segment_manifest.sha256)?,
            "epoch 143 prefix manifest changed",
        )
    };
    bound_manifest()?;
    let verified = read_and_validate_segment_manifest_from(archive, manifest)
        .map_err(|err| err.to_string())?;
    bound_manifest()?;
    require(
        path_matches_archive_identity(archive, archive_id).map_err(|err| err.to_string())?
            && verified.epoch == 143
            && verified.terminal.slot == scope.bootstrap_slot
            && verified.terminal.accounts_hash == scope.bootstrap_hash
            && verified.archive_sha256 == sha(&accepted.archive.sha256)?
            && verified.worker_executable_sha256 == sha(WORKER_SHA)?
            && verified.runtime.runtime_profile == "solana-v1.4.25"
            && verified.runtime.genesis_hash == compatibility::MAINNET_GENESIS_HASH,
        "independently reread epoch 143 prefix differs",
    )?;
    if let Some((bootstrap, _)) = signed_endpoints(scope) {
        verify_signed_endpoint(&verified.terminal, bootstrap)?;
    }
    Ok(verified.terminal)
}

pub(super) async fn run(
    requested: (&'static HourlyScope, Evidence),
    shutdown: Arc<AtomicBool>,
    cursor: Arc<ReplayCursor>,
    tracker: Arc<RestartTracker>,
) -> Result<(), String> {
    let (scope, evidence) = requested;
    let invocation = authenticate_service(scope.unit)?;
    let root = Path::new(scope.run);
    let plan: Plan = serde_json::from_slice(&sealed_bytes(&evidence, 1 << 20)?)
        .map_err(|err| err.to_string())?;
    let metadata = fs::symlink_metadata(root).map_err(|err| err.to_string())?;
    require(
        plan.schema == scope.plan_schema
            && plan.minimum_free_bytes > 0
            && available_bytes(root)? >= plan.minimum_free_bytes
            && metadata.is_dir()
            && metadata.mode() & 0o077 == 0
            && metadata.uid() == unsafe { libc::geteuid() }
            && metadata.uid() != 0
            && fs::canonicalize(root).map_err(|err| err.to_string())? == root
            && !inherited_epoch_lease_authorized()
            && !env_truthy("JETSTREAMER_LOAD_FROM_DIR")
            && env::var_os("JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR").is_none()
            && strict_opt_in("JETSTREAMER_ALLOW_CANDIDATE_RUNTIME")?,
        "invalid epoch 143 private hourly plan, environment, or capacity",
    )?;
    let custody: Custody = serde_json::from_slice(&sealed_bytes(&plan.snapshot_custody, 1 << 20)?)
        .map_err(|err| err.to_string())?;
    require(
        custody.schema == "horizon-143-hourly-custody-v1"
            && custody.generation == scope.snapshot_generation
            && custody.slot == scope.bootstrap_slot
            && custody.bytes == scope.snapshot_bytes
            && custody.crc32c == scope.snapshot_crc32c
            && custody.md5 == scope.snapshot_md5
            && custody
                .snapshot
                .path
                .file_name()
                .and_then(|name| name.to_str())
                == Some(scope.snapshot),
        "foreign epoch 143 GCS generation or payload",
    )?;
    require_retained_input(&custody.snapshot.path, scope.snapshot_bytes)?;
    let worker = configured_historical_worker_executable(&compatibility::SOLANA_V1_4_25_RUNTIME)?;
    require(
        worker == Path::new(WORKER),
        "unexpected epoch 143 worker path",
    )?;
    let proof = Restart {
        scope,
        terminal: validated_prefix(
            scope,
            serde_json::from_slice(&sealed_bytes(&plan.prefix_acceptance, 1 << 20)?)
                .map_err(|err| err.to_string())?,
        )?,
        snapshot: custody.snapshot.path,
        snapshot_sha: sha(&custody.snapshot.sha256)?,
    };
    require(
        !shutdown.load(Ordering::SeqCst) && available_bytes(root)? >= plan.minimum_free_bytes,
        "epoch 143 interrupted or capacity changed while validating prefix",
    )?;
    let anchors = [
        (scope.bootstrap_slot, scope.bootstrap_hash),
        (scope.terminal_slot, scope.terminal_hash),
    ]
    .into_iter()
    .map(|(slot, hash)| {
        Ok((
            slot,
            BankHashExpectation::LegacyAccountsHash(
                hash.parse::<Hash>().map_err(|err| err.to_string())?,
            ),
        ))
    })
    .collect::<Result<BTreeMap<_, _>, String>>()?;
    let verifier = Arc::new(SnapshotVerifier::new(anchors, Some(shutdown.clone())));
    let output = root.join(scope.output_archive);
    require_no_checksum(&output)?;
    let manifest_path = output.with_extension("jet.segment.json");
    require(
        [&output, &manifest_path].into_iter().all(|path| {
            fs::symlink_metadata(path).is_err_and(|err| err.kind() == std::io::ErrorKind::NotFound)
        }),
        "epoch 143 hourly continuation needs empty output paths",
    )?;
    let qualification = scope.qualification();
    let result = run_geyser_replay(
        143,
        true,
        &root.join("ledger"),
        &root.join("scratch"),
        &ReplayBootstrap::SnapshotArchive(proof.snapshot.clone()),
        shutdown.clone(),
        cursor,
        tracker,
        Some(verifier.clone()),
        output.clone(),
        Some(qualification),
        None,
        None,
        None,
        None,
        Some(scope.terminal_slot),
        None,
        false,
        Some(&proof),
        epoch223_qualification::TailMode::Disabled,
    )
    .await?
    .completed()?;
    verifier.finish()?;
    require(
        !shutdown.load(Ordering::SeqCst)
            && result.historical_worker_executable_sha256 == Some(sha(WORKER_SHA)?),
        "interrupted epoch 143 continuation or different native worker",
    )?;
    if let Some((_, terminal)) = signed_endpoints(scope) {
        let evidence = result
            .historical_evidence
            .as_ref()
            .ok_or("epoch 143 signed terminal has no native checkpoint evidence")?;
        verify_signed_endpoint(&segment_checkpoint_summary(&evidence.terminal), terminal)?;
    }
    publish_historical_segment_manifest(143, qualification, &output, &result)?;
    require_no_checksum(&output)?;
    info!(
        "epoch 143 private hourly continuation invocation {invocation} closed at slot {}: {}",
        scope.terminal_slot,
        manifest_path.display()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn private_entrypoint_rejects_another_epoch_or_extra_arguments() {
        let args = [
            "143",
            SECOND.run,
            "--verify",
            "--epoch143-hourly-plan=/run/next/plan.json",
            "--epoch143-hourly-plan-sha256=105f7fbf58843f7475eae951ec5d482cc7372204401036db01d4ef4fdbbfe95d",
        ];
        let mut args = args.into_iter().map(str::to_string).collect::<Vec<_>>();
        assert!(parse(&args).is_ok());
        args[0] = "142".into();
        assert!(parse(&args).is_err());
        args[0] = "143".into();
        args.push("--root-checkpoint-cohort".into());
        assert!(parse(&args).is_err());
    }

    #[test]
    fn third_interval_cannot_reuse_the_second_interval_plan_or_root() {
        let mut args = [
            "143".to_string(),
            THIRD.run.into(),
            "--verify".into(),
            "--epoch143-third-hourly-plan=/run/epoch143/plan.json".into(),
            format!("--epoch143-third-hourly-plan-sha256={}", "a".repeat(64)),
        ];
        let (scope, _) = parse(&args).unwrap();
        assert_eq!(scope.qualification().replay_start, 61_794_628);
        assert_eq!(scope.qualification().end_inclusive, 61_801_662);
        args[1] = SECOND.run.into();
        assert!(parse(&args).is_err());
        args[1] = THIRD.run.into();
        args[3] = "--epoch143-hourly-plan=/run/epoch143/plan.json".into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn fourth_interval_binds_its_own_plan_and_the_third_terminal() {
        let mut args = [
            "143".to_string(),
            FOURTH.run.into(),
            "--verify".into(),
            "--epoch143-fourth-hourly-plan=/run/epoch143/plan.json".into(),
            format!("--epoch143-fourth-hourly-plan-sha256={}", "c".repeat(64)),
        ];
        let (scope, _) = parse(&args).unwrap();
        assert_eq!(scope.qualification().replay_start, 61_801_663);
        assert_eq!(scope.qualification().end_inclusive, 61_808_486);
        assert_eq!(scope.bootstrap_hash, THIRD.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(THIRD.run).join(THIRD.output_archive)
        );
        args[4] = format!("{}{}", THIRD.digest_argument, "c".repeat(64));
        assert!(parse(&args).is_err());
        args[1] = THIRD.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn fifth_interval_binds_its_own_plan_and_the_fourth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            FIFTH.run.into(),
            "--verify".into(),
            format!("{}{}", FIFTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", FIFTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_808_487);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_818_362);
        assert_eq!(scope.bootstrap_hash, FOURTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(FOURTH.run).join(FOURTH.output_archive)
        );
        args[3] = format!("{}{}", FOURTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", FIFTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", FOURTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", FIFTH.digest_argument);
        args[1] = FOURTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn sixth_interval_binds_its_own_plan_and_the_fifth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            SIXTH.run.into(),
            "--verify".into(),
            format!("{}{}", SIXTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", SIXTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_818_363);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_819_933);
        assert_eq!(scope.bootstrap_hash, FIFTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(FIFTH.run).join(FIFTH.output_archive)
        );
        args[3] = format!("{}{}", FIFTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", SIXTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", FIFTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", SIXTH.digest_argument);
        args[1] = FIFTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn seventh_interval_binds_its_own_plan_and_the_sixth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            SEVENTH.run.into(),
            "--verify".into(),
            format!("{}{}", SEVENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", SEVENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_819_934);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_825_621);
        assert_eq!(scope.bootstrap_hash, SIXTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(SIXTH.run).join(SIXTH.output_archive)
        );
        args[3] = format!("{}{}", SIXTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", SEVENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", SIXTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", SEVENTH.digest_argument);
        args[1] = SIXTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn eighth_interval_binds_its_own_plan_and_the_seventh_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            EIGHTH.run.into(),
            "--verify".into(),
            format!("{}{}", EIGHTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", EIGHTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_825_622);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_827_172);
        assert_eq!(scope.bootstrap_hash, SEVENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(SEVENTH.run).join(SEVENTH.output_archive)
        );
        args[3] = format!("{}{}", SEVENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", EIGHTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", SEVENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", EIGHTH.digest_argument);
        args[1] = SEVENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn ninth_interval_binds_its_own_plan_and_the_eighth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            NINTH.run.into(),
            "--verify".into(),
            format!("{}{}", NINTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", NINTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_827_173);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_832_751);
        assert_eq!(scope.bootstrap_hash, EIGHTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(EIGHTH.run).join(EIGHTH.output_archive)
        );
        args[3] = format!("{}{}", EIGHTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", NINTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", EIGHTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", NINTH.digest_argument);
        args[1] = EIGHTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn tenth_interval_binds_its_own_plan_and_the_ninth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            TENTH.run.into(),
            "--verify".into(),
            format!("{}{}", TENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", TENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_832_752);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_834_190);
        assert_eq!(scope.bootstrap_hash, NINTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(NINTH.run).join(NINTH.output_archive)
        );
        args[3] = format!("{}{}", NINTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", TENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", NINTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", TENTH.digest_argument);
        args[1] = NINTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn eleventh_interval_binds_its_own_plan_and_the_tenth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            ELEVENTH.run.into(),
            "--verify".into(),
            format!("{}{}", ELEVENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", ELEVENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_834_191);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_841_193);
        assert_eq!(scope.bootstrap_hash, TENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(TENTH.run).join(TENTH.output_archive)
        );
        args[3] = format!("{}{}", TENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", ELEVENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", TENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", ELEVENTH.digest_argument);
        args[1] = TENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn twelfth_interval_binds_its_own_plan_and_the_eleventh_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            TWELFTH.run.into(),
            "--verify".into(),
            format!("{}{}", TWELFTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", TWELFTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_841_194);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_848_377);
        assert_eq!(scope.bootstrap_hash, ELEVENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(ELEVENTH.run).join(ELEVENTH.output_archive)
        );
        args[3] = format!("{}{}", ELEVENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", TWELFTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", ELEVENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", TWELFTH.digest_argument);
        args[1] = ELEVENTH.run.into();
        assert!(parse(&args).is_err());
    }
    #[test]
    fn thirteenth_interval_binds_its_own_plan_and_the_twelfth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            THIRTEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", THIRTEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", THIRTEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_848_378);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_855_654);
        assert_eq!(scope.bootstrap_hash, TWELFTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(TWELFTH.run).join(TWELFTH.output_archive)
        );
        args[3] = format!("{}{}", TWELFTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", THIRTEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", TWELFTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", THIRTEENTH.digest_argument);
        args[1] = TWELFTH.run.into();
        assert!(parse(&args).is_err());
    }
    #[test]
    fn fourteenth_interval_binds_its_own_plan_and_the_thirteenth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            FOURTEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", FOURTEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", FOURTEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_855_655);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_862_719);
        assert_eq!(scope.bootstrap_hash, THIRTEENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(THIRTEENTH.run).join(THIRTEENTH.output_archive)
        );
        args[3] = format!("{}{}", THIRTEENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", FOURTEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", THIRTEENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", FOURTEENTH.digest_argument);
        args[1] = THIRTEENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn fifteenth_interval_binds_its_own_plan_and_the_fourteenth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            FIFTEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", FIFTEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", FIFTEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_862_720);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_869_844);
        assert_eq!(scope.bootstrap_hash, FOURTEENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(FOURTEENTH.run).join(FOURTEENTH.output_archive)
        );
        args[3] = format!("{}{}", FOURTEENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", FIFTEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", FOURTEENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", FIFTEENTH.digest_argument);
        args[1] = FOURTEENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn sixteenth_interval_binds_its_own_plan_and_the_fifteenth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            SIXTEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", SIXTEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", SIXTEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_869_845);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_877_090);
        assert_eq!(scope.bootstrap_hash, FIFTEENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(FIFTEENTH.run).join(FIFTEENTH.output_archive)
        );
        args[3] = format!("{}{}", FIFTEENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", SIXTEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", FIFTEENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", SIXTEENTH.digest_argument);
        args[1] = FIFTEENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn seventeenth_interval_binds_its_own_plan_and_the_sixteenth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            SEVENTEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", SEVENTEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", SEVENTEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_877_091);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_884_019);
        assert_eq!(scope.bootstrap_hash, SIXTEENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(SIXTEENTH.run).join(SIXTEENTH.output_archive)
        );
        args[3] = format!("{}{}", SIXTEENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", SEVENTEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", SIXTEENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", SEVENTEENTH.digest_argument);
        args[1] = SIXTEENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn eighteenth_interval_binds_its_own_plan_and_the_seventeenth_terminal() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            EIGHTEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", EIGHTEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", EIGHTEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_884_020);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_891_315);
        assert_eq!(scope.bootstrap_hash, SEVENTEENTH.terminal_hash);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(SEVENTEENTH.run).join(SEVENTEENTH.output_archive)
        );
        args[3] = format!("{}{}", SEVENTEENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", EIGHTEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", SEVENTEENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", EIGHTEENTH.digest_argument);
        args[1] = SEVENTEENTH.run.into();
        assert!(parse(&args).is_err());
    }

    #[test]
    fn nineteenth_interval_binds_its_own_plan_and_signed_endpoints() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            NINETEENTH.run.into(),
            "--verify".into(),
            format!("{}{}", NINETEENTH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", NINETEENTH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_891_316);
        assert_eq!(plan.output_slot_start, plan.replay_start);
        assert_eq!(plan.end_inclusive, 61_898_774);
        assert_eq!(scope.bootstrap_hash, EIGHTEENTH.terminal_hash);
        assert_eq!(scope.snapshot_generation, 1_634_786_674_955_808);
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(EIGHTEENTH.run).join(EIGHTEENTH.output_archive)
        );
        args[3] = format!("{}{}", EIGHTEENTH.plan_argument, "/run/epoch143/plan.json");
        assert!(parse(&args).is_err());
        args[3] = format!("{}{}", NINETEENTH.plan_argument, "/run/epoch143/plan.json");
        args[4] = format!("{}{digest}", EIGHTEENTH.digest_argument);
        assert!(parse(&args).is_err());
        args[4] = format!("{}{digest}", NINETEENTH.digest_argument);
        args[1] = EIGHTEENTH.run.into();
        assert!(parse(&args).is_err());

        let (slot, bank_hash, last_blockhash) = NINETEENTH_TERMINAL;
        let terminal = SegmentCheckpointSummary {
            slot,
            bank_hash: bank_hash.into(),
            accounts_hash: scope.terminal_hash.into(),
            last_blockhash: last_blockhash.into(),
            capitalization: 0,
            transaction_count: 0,
            tick_height: 0,
            slot_complete: true,
            write_count: 0,
            next_write_version: 0,
        };
        assert!(verify_signed_endpoint(&terminal, NINETEENTH_TERMINAL).is_ok());
        assert!(verify_signed_endpoint(&terminal, NINETEENTH_BOOTSTRAP).is_err());
        let mut different = terminal;
        different.bank_hash = scope.terminal_hash.into();
        assert!(verify_signed_endpoint(&different, NINETEENTH_TERMINAL).is_err());
        different.bank_hash = bank_hash.into();
        different.last_blockhash = bank_hash.into();
        assert!(verify_signed_endpoint(&different, NINETEENTH_TERMINAL).is_err());
    }

    #[test]
    fn twentieth_interval_binds_the_released_predecessor_and_signed_endpoint() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            TWENTIETH.run.into(),
            "--verify".into(),
            format!("{}{}", TWENTIETH.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", TWENTIETH.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_898_775);
        assert_eq!(plan.end_inclusive, 61_906_103);
        assert_eq!(scope.bootstrap_hash, NINETEENTH.terminal_hash);
        assert_eq!(scope.snapshot_generation, 1_634_786_681_657_202);
        assert_eq!(scope.prefix_invocation, "8274fb939f2f440daf0df7b84400c1b4");
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(NINETEENTH.run).join(NINETEENTH.output_archive)
        );
        assert_eq!(
            signed_endpoints(scope),
            Some((NINETEENTH_TERMINAL, TWENTIETH_TERMINAL))
        );
        args[4] = format!("{}{digest}", NINETEENTH.digest_argument);
        assert!(parse(&args).is_err());
    }

    #[test]
    fn twentyfirst_interval_binds_the_released_predecessor_and_signed_endpoint() {
        let digest = "d".repeat(64);
        let mut args = [
            "143".to_string(),
            TWENTYFIRST.run.into(),
            "--verify".into(),
            format!("{}{}", TWENTYFIRST.plan_argument, "/run/epoch143/plan.json"),
            format!("{}{digest}", TWENTYFIRST.digest_argument),
        ];
        let (scope, _) = parse(&args).unwrap();
        let plan = scope.qualification();
        assert_eq!(plan.replay_start, 61_906_104);
        assert_eq!(plan.end_inclusive, 61_913_346);
        assert_eq!(scope.bootstrap_hash, TWENTIETH.terminal_hash);
        assert_eq!(scope.snapshot_generation, 1_634_786_715_111_023);
        assert_eq!(scope.prefix_invocation, "b1b3781d84c645489aa5d99af687c67d");
        assert_eq!(
            Path::new(scope.prefix_archive),
            Path::new(TWENTIETH.run).join(TWENTIETH.output_archive)
        );
        assert_eq!(
            signed_endpoints(scope),
            Some((TWENTIETH_TERMINAL, TWENTYFIRST_TERMINAL))
        );
        args[4] = format!("{}{digest}", TWENTIETH.digest_argument);
        assert!(parse(&args).is_err());
    }
}
