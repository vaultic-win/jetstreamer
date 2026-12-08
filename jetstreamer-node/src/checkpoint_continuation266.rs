//! Private replay from epoch 266's retained hourly checkpoint.

use super::checkpoint_continuation::{
    Evidence, RestartProof, authenticate_service, available_bytes, checkpoint_matches,
    create_private_dir, require, require_no_checksum, require_retained_input, sealed_bytes, sha,
    write_new,
};
use super::*;
use jetstreamer_horizon::archive::{ArchiveReader, SlotVisitor};
use jetstreamer_node::{
    archive_checksum::{
        measure_open_archive_cancellable, open_regular_nofollow, path_matches_archive_identity,
    },
    segment_manifest::{read_and_validate_segment_manifest_from, sha256_hex_string},
};
use serde_json::{Value, json};
use std::os::{fd::AsRawFd, unix::fs::MetadataExt as _};

const EPOCH: u64 = 266;
const FIRST: u64 = 114_912_000;
const SEAM: u64 = 114_923_430;
const BOOT: u64 = 114_929_697;
const END: u64 = 114_936_474;
const BOOT_ACCOUNTS: &str = "BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di";
const END_ACCOUNTS: &str = "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA";
const SNAPSHOT: &str = "6712b4359e3513c9fd76751e85e2fad23fb73bc55e034dec60bc77ade27c6d10";
const SNAPSHOT_BYTES: u64 = 15_514_070_431;
const WORKER: &str = "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220";
const GENESIS: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
const PREFIX: &str = "4567fbb6d2cf9aaa1d5286f165601f22a855eb04ebcc27904cdf3096dc93dd6f";
const PREDECESSOR: &str = "b154160e860730cf189de4edee4329d8a1796a29251b7b21380606063cae28ed";
const MANIFEST: &str = "41c8156de465034fb270ffa17f1baab18c1c68946a151238bc46c167f07b0211";
const TERMINAL: &str = "01a7855a952cd07179f08d2b44fd72dda9b5a3cde1f38c1a01ddc86ed96aa7e7";
const SCOPE: &str = "ec70d3ffac64780c46c8604896ffc0e393f4d9ba932108f979a600ee098e15e8";
const MIN_GUARD_FLOOR: u64 = 3_770_104_987_645;
const PRIVATE_ROOT: &str = "/home/ubuntu/.jetstreamer-private";

const WINDOW: QualificationPlan = QualificationPlan {
    epoch: EPOCH,
    bootstrap_slot: BOOT,
    replay_start: BOOT + 1,
    output_slot_start: BOOT + 1,
    end_inclusive: END,
};

struct RetainedSegment {
    first: u64,
    last: u64,
    accounts_hash: &'static str,
    bytes: u64,
    archive_digest: &'static str,
    manifest_digest: &'static str,
    terminal_digest: &'static str,
}

const OVERLAP: RetainedSegment = RetainedSegment {
    first: SEAM + 1,
    last: BOOT,
    accounts_hash: BOOT_ACCOUNTS,
    bytes: 2_645_271_492,
    archive_digest: PREDECESSOR,
    manifest_digest: MANIFEST,
    terminal_digest: TERMINAL,
};

struct SnapshotCustody {
    path: &'static str,
    schema: &'static str,
    generation: &'static str,
}

struct WindowSpec {
    bounds: QualificationPlan,
    source_digest: &'static str,
    bootstrap_accounts: &'static str,
    terminal_accounts: &'static str,
    snapshot_name: &'static str,
    snapshot_bytes: u64,
    predecessor: &'static RetainedSegment,
    custody: Option<SnapshotCustody>,
}

const FIRST_WINDOW: WindowSpec = WindowSpec {
    bounds: WINDOW,
    source_digest: SCOPE,
    bootstrap_accounts: BOOT_ACCOUNTS,
    terminal_accounts: END_ACCOUNTS,
    snapshot_name: "snapshot-114929697-BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di.tar.zst",
    snapshot_bytes: SNAPSHOT_BYTES,
    predecessor: &OVERLAP,
    custody: None,
};

const REPLAYED_WINDOW: RetainedSegment = RetainedSegment {
    first: BOOT + 1,
    last: END,
    accounts_hash: END_ACCOUNTS,
    bytes: 3_087_503_716,
    archive_digest: "692aa7415f995fa5a74b342dee2d5d977d0417f3af4d72f491a05393b48ee1a1",
    manifest_digest: "85f91782c4a0a604aa01c8a1963b415c253c239fb868016c88a5c1d44bd117df",
    terminal_digest: "bfba93cb5a22dc00a3d826c28348dc528e4f14b0e071072fb522630ad2235d54",
};

const SUCCESSOR_WINDOW: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: END,
        replay_start: END + 1,
        output_slot_start: END + 1,
        end_inclusive: 114_943_135,
    },
    source_digest: "7da6654f186299cd5911e89ecd84c026c87562c4e95d801d9cffab611529b36a",
    bootstrap_accounts: END_ACCOUNTS,
    terminal_accounts: "6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt",
    snapshot_name: "snapshot-114936474-GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA.tar.zst",
    snapshot_bytes: 15_568_220_095,
    predecessor: &REPLAYED_WINDOW,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114936475-114943135-static-inputs-v1/bootstrap-custody.json",
        schema: "foundation-epoch266-successor-bootstrap-private-custody-v1",
        generation: "1641767207323715",
    }),
};

const NEXT_BOOTSTRAP: u64 = 114_943_135;
const RETAINED_SUCCESSOR: RetainedSegment = RetainedSegment {
    first: END + 1,
    last: NEXT_BOOTSTRAP,
    accounts_hash: SUCCESSOR_WINDOW.terminal_accounts,
    bytes: 3_037_743_876,
    archive_digest: "53b8e98d9ed0a2713e561cf7b91bb256418ce9d133cee95857a4eab7298d0be9",
    manifest_digest: "e73a496e27f97c7256223a1a63eea0822098b572ce472cbeda22ba86a997eb22",
    terminal_digest: "7865f46557c5011ef282d9262fdc776d7b002293eafc13a1850005ed5bedf658",
};

const FOLLOWING_WINDOW: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: NEXT_BOOTSTRAP,
        replay_start: NEXT_BOOTSTRAP + 1,
        output_slot_start: NEXT_BOOTSTRAP + 1,
        end_inclusive: 114_949_777,
    },
    source_digest: "d7c016c6cd9c6de2e214c57f3cb1c2649a46a8eb47b1e39ec96eb2fb2cbb5e02",
    bootstrap_accounts: RETAINED_SUCCESSOR.accounts_hash,
    terminal_accounts: "2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd",
    snapshot_name: "snapshot-114943135-6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt.tar.zst",
    snapshot_bytes: 15_608_791_637,
    predecessor: &RETAINED_SUCCESSOR,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-next-114943135-intake-v1/custody.json",
        schema: "foundation-epoch266-following-bootstrap-private-custody-v1",
        generation: "1641767202392427",
    }),
};

const FOLLOWING_TERMINAL: u64 = 114_949_777;
const RETAINED_FOLLOWING: RetainedSegment = RetainedSegment {
    first: NEXT_BOOTSTRAP + 1,
    last: FOLLOWING_TERMINAL,
    accounts_hash: FOLLOWING_WINDOW.terminal_accounts,
    bytes: 3_199_856_195,
    archive_digest: "05916335ba2a4fe2e75ae905feb20e7a5123f67fa538657faf2923e02c241ff1",
    manifest_digest: "769ce0dfc10501fa602e94fe41314d77a39a2cfafe219fc9c548b885a8fc4d27",
    terminal_digest: "626c55244829ce4bb3cd47d024269f7418be8765e9b35fb5dbec72d0d73f632e",
};

const NEXT_HOURLY_WINDOW: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: FOLLOWING_TERMINAL,
        replay_start: FOLLOWING_TERMINAL + 1,
        output_slot_start: FOLLOWING_TERMINAL + 1,
        end_inclusive: NEXT_HOURLY_TERMINAL,
    },
    source_digest: "a35275605a0ddd49050274e801e60d021b6f28c6356b54e560925732576beb1a",
    bootstrap_accounts: RETAINED_FOLLOWING.accounts_hash,
    terminal_accounts: "CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa",
    snapshot_name: "snapshot-114949777-2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd.tar.zst",
    snapshot_bytes: 15_649_407_168,
    predecessor: &RETAINED_FOLLOWING,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114949778-114955253-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767200804610",
    }),
};

const NEXT_HOURLY_TERMINAL: u64 = 114_955_253;
const RETAINED_NEXT_HOURLY: RetainedSegment = RetainedSegment {
    first: FOLLOWING_TERMINAL + 1,
    last: NEXT_HOURLY_TERMINAL,
    accounts_hash: NEXT_HOURLY_WINDOW.terminal_accounts,
    bytes: 2_479_601_907,
    archive_digest: "a5b06a4f2a01634deaf319e857c0c7f384943e2e0397bf9c02ae1906c0097d87",
    manifest_digest: "c8a4b0f44f0a9835efd6cf67d394ffa58c001f8a633c29bd6664d6aa6fd44334",
    terminal_digest: "66db7e069a41c20c117bef85a58c815685178b2faffbdfdd15fafeb8c21d4885",
};

const WINDOW_114961313: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: NEXT_HOURLY_TERMINAL,
        replay_start: NEXT_HOURLY_TERMINAL + 1,
        output_slot_start: NEXT_HOURLY_TERMINAL + 1,
        end_inclusive: 114_961_313,
    },
    source_digest: "8841801043f82e5563f22af11bdc98d4239812799fa4c5f045db143d77b18c52",
    bootstrap_accounts: RETAINED_NEXT_HOURLY.accounts_hash,
    terminal_accounts: "DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB",
    snapshot_name: "snapshot-114955253-CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa.tar.zst",
    snapshot_bytes: 15_684_662_238,
    predecessor: &RETAINED_NEXT_HOURLY,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114955254-114961313-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767205254031",
    }),
};

const RETAINED_114961313: RetainedSegment = RetainedSegment {
    first: NEXT_HOURLY_TERMINAL + 1,
    last: WINDOW_114961313.bounds.end_inclusive,
    accounts_hash: WINDOW_114961313.terminal_accounts,
    bytes: 2772954832,
    archive_digest: "e9bc8958ca9a498ceb61439060ef651197b95946d4d6956702c14629b430d10a",
    manifest_digest: "f49a5f517632e459c3dbfa10803976ab1b40dbd99d94f312ccd842cc846f13bf",
    terminal_digest: "5c165b138e64b5b651896b27d18389a679ce1b68c8e01b31ca1228bb311859c1",
};

const WINDOW_114966869: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114961313.last,
        replay_start: RETAINED_114961313.last + 1,
        output_slot_start: RETAINED_114961313.last + 1,
        end_inclusive: 114_966_869,
    },
    source_digest: "67b9be01a6d2824b8b188eedb08507921a1a6a6802ca0b2c26bbdebbe29da4e4",
    bootstrap_accounts: RETAINED_114961313.accounts_hash,
    terminal_accounts: "HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d",
    snapshot_name: "snapshot-114961313-DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB.tar.zst",
    snapshot_bytes: 15_708_689_022,
    predecessor: &RETAINED_114961313,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114961314-114966869-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767203640998",
    }),
};

const RETAINED_114966869: RetainedSegment = RetainedSegment {
    first: RETAINED_114961313.last + 1,
    last: WINDOW_114966869.bounds.end_inclusive,
    accounts_hash: WINDOW_114966869.terminal_accounts,
    bytes: 2_439_211_124,
    archive_digest: "3870fb93173ca5d11d730cfcf73c5d624047583320529c3e43ef2f450095f050",
    manifest_digest: "c96c1cd8d0d3998de872641d376faa8652318be5969bd0a4e348f8d58352d8e1",
    terminal_digest: "7f695c6df7e618a770fcea6e73a9add967f5313f2ccb7b0d8a7ab856a59f5233",
};

const WINDOW_114971743: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114966869.last,
        replay_start: RETAINED_114966869.last + 1,
        output_slot_start: RETAINED_114966869.last + 1,
        end_inclusive: 114_971_743,
    },
    source_digest: "45c193785735a8cd89f528890eb050ea38a1d42d73cffb958e3c09bf97d754b6",
    bootstrap_accounts: RETAINED_114966869.accounts_hash,
    terminal_accounts: "7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU",
    snapshot_name: "snapshot-114966869-HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d.tar.zst",
    snapshot_bytes: 15_758_365_841,
    predecessor: &RETAINED_114966869,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114966870-114971743-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767217378506",
    }),
};

const RETAINED_114971743: RetainedSegment = RetainedSegment {
    first: RETAINED_114966869.last + 1,
    last: WINDOW_114971743.bounds.end_inclusive,
    accounts_hash: WINDOW_114971743.terminal_accounts,
    bytes: 2_099_856_087,
    archive_digest: "664ac547a0c40128c43bb534f69867fd240d62f265037a17965b1748cbd01b77",
    manifest_digest: "a75fe2538c1caa5db62b0f1cb7fccd8430209d9613ea9639c8781bf1c64803c7",
    terminal_digest: "0b608edf84acb303646317e71a5381a516547e57b53895f182aafab9ef20948d",
};

const WINDOW_114977106: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114971743.last,
        replay_start: RETAINED_114971743.last + 1,
        output_slot_start: RETAINED_114971743.last + 1,
        end_inclusive: 114_977_106,
    },
    source_digest: "4e315f8f0bc424279689f68424ffbf7a44e17bc78956235633173e2106e9eeec",
    bootstrap_accounts: RETAINED_114971743.accounts_hash,
    terminal_accounts: "AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU",
    snapshot_name: "snapshot-114971743-7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU.tar.zst",
    snapshot_bytes: 15_769_535_089,
    predecessor: &RETAINED_114971743,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114971744-114977106-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767208210212",
    }),
};

const RETAINED_114977106: RetainedSegment = RetainedSegment {
    first: RETAINED_114971743.last + 1,
    last: WINDOW_114977106.bounds.end_inclusive,
    accounts_hash: WINDOW_114977106.terminal_accounts,
    bytes: 2_176_188_194,
    archive_digest: "3424906d68c264332623a38f2184b9dd69f8ec73aea2e95a33e792352471da94",
    manifest_digest: "cfebc9474a82379b50a986e880496aa90c8bee563db595faae9f26ded0e336e5",
    terminal_digest: "9424b4a954d49f0029079cfeae3a1aac306144a23211abf29c7e1c9e8b9dda59",
};

const WINDOW_114982600: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114977106.last,
        replay_start: RETAINED_114977106.last + 1,
        output_slot_start: RETAINED_114977106.last + 1,
        end_inclusive: 114_982_600,
    },
    source_digest: "859a52bc94e20d0a6ec6ecc769ac8c24f32ad59d0734237dc149d5d7d117e126",
    bootstrap_accounts: RETAINED_114977106.accounts_hash,
    terminal_accounts: "98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T",
    snapshot_name: "snapshot-114977106-AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU.tar.zst",
    snapshot_bytes: 15_803_588_060,
    predecessor: &RETAINED_114977106,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114977107-114982600-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767208933713",
    }),
};

const RETAINED_114982600: RetainedSegment = RetainedSegment {
    first: RETAINED_114977106.last + 1,
    last: WINDOW_114982600.bounds.end_inclusive,
    accounts_hash: WINDOW_114982600.terminal_accounts,
    bytes: 2_535_108_929,
    archive_digest: "71184a61c3f8e7f7e0b3990bda3c9b1f7a643c41d14d54be5cce034dd6b42725",
    manifest_digest: "0eccefef9af656131ac8b4de70e97d6d01e1edae1b4ecf215cd42d90103187f0",
    terminal_digest: "79a5eca8e7c0f50c72a979943b8869c83c7c4944a196f923e425895e163e7a71",
};

const WINDOW_114988960: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114982600.last,
        replay_start: RETAINED_114982600.last + 1,
        output_slot_start: RETAINED_114982600.last + 1,
        end_inclusive: 114_988_960,
    },
    source_digest: "0874deaa0faa1dea1f135746e0d9de3e3f72c5e56a8f6c2cef098af3266f56a7",
    bootstrap_accounts: RETAINED_114982600.accounts_hash,
    terminal_accounts: "D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ",
    snapshot_name: "snapshot-114982600-98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T.tar.zst",
    snapshot_bytes: 15_842_297_251,
    predecessor: &RETAINED_114982600,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114982601-114988960-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767214660434",
    }),
};

const RETAINED_114988960: RetainedSegment = RetainedSegment {
    first: RETAINED_114982600.last + 1,
    last: WINDOW_114988960.bounds.end_inclusive,
    accounts_hash: WINDOW_114988960.terminal_accounts,
    bytes: 3_050_287_789,
    archive_digest: "8aef6f202736a77a2a85f37a11c683ed584d9250ad087df16fa43c7da483c0c4",
    manifest_digest: "a3cdd6c75f6ecd070e3c2fcc885ba577d5a1b3812a837008f19f99044befe4d6",
    terminal_digest: "c5b0aabcf938b5ca3ec58dc00720995e1c9463c09fbe15062e92bf45a29e67d7",
};

const WINDOW_114995346: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114988960.last,
        replay_start: RETAINED_114988960.last + 1,
        output_slot_start: RETAINED_114988960.last + 1,
        end_inclusive: 114_995_346,
    },
    source_digest: "02d008664f47fd94258d54a78878d01f6e5bee9cace66309c889d7c572761e47",
    bootstrap_accounts: RETAINED_114988960.accounts_hash,
    terminal_accounts: "2MfRz5YBXrBQweAQxe6jRG3hxwdgiToAvTJCiMJ8ecYC",
    snapshot_name: "snapshot-114988960-D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ.tar.zst",
    snapshot_bytes: 15_874_347_369,
    predecessor: &RETAINED_114988960,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-114988961-114995346-static-inputs-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767218592431",
    }),
};

const RETAINED_114995346: RetainedSegment = RetainedSegment {
    first: RETAINED_114988960.last + 1,
    last: WINDOW_114995346.bounds.end_inclusive,
    accounts_hash: WINDOW_114995346.terminal_accounts,
    bytes: 3_118_217_881,
    archive_digest: "6f3d6e9948fce69dffaa5cf5df0f5bb51114d7874be4d80ddd6e2cc9dcef7576",
    manifest_digest: "5910d361a3aa03f4f8bf28a4b22fd76b89f5c78f5229926bfdbc623cf1414368",
    terminal_digest: "be8902241925acb41facb64abc1c5e9c6735ed648c1ed90156d6495870163c81",
};

const WINDOW_115002263: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_114995346.last,
        replay_start: RETAINED_114995346.last + 1,
        output_slot_start: RETAINED_114995346.last + 1,
        end_inclusive: 115_002_263,
    },
    source_digest: "465973c5f2c5ca820e19bdf448ddb79d3d843c8c0671a9f6ac8ddd5ee19a7232",
    bootstrap_accounts: RETAINED_114995346.accounts_hash,
    terminal_accounts: "7kSP4Ua3n39nQpXxsgTUBtx8YeN2Reg1fvCdXp4ApWhv",
    snapshot_name: "snapshot-114995346-2MfRz5YBXrBQweAQxe6jRG3hxwdgiToAvTJCiMJ8ecYC.tar.zst",
    snapshot_bytes: 15_897_994_428,
    predecessor: &RETAINED_114995346,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-115002263-bootstrap-custody-v1/custody.json",
        schema: "foundation-epoch266-next-window-bootstrap-private-custody-v1",
        generation: "1641767216635998",
    }),
};

// Reuse the previous immutable snapshot if the immediate bootstrap is
// unavailable. Reverify the old terminal checkpoint while replaying through it.
const BRIDGE_115002263: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: WINDOW_115002263.bounds.end_inclusive,
        ..WINDOW_114995346.bounds
    },
    source_digest: "8cae98b7a332a6d10be23334ddacbfb38091506479b6e6bd50720c945d36a289",
    terminal_accounts: WINDOW_115002263.terminal_accounts,
    ..WINDOW_114995346
};

const EXTENSION_115008107: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_008_107,
        ..WINDOW_114995346.bounds
    },
    source_digest: "9555485ea2724c4fb1ccff9c489cbbb50a6cd5d3af8cfa1c8882e4b8119a38fb",
    terminal_accounts: "82YD1gpGGGyRAjTnZSrjMjFDmqGEcXprd68MXQbiMPPF",
    ..WINDOW_114995346
};
const EXTENSION_115008107_BLOCKHASH: &str = "DxEMDkNdKUcsw5TJrPyA7uy4NiHcheMvEb87iZvCXpkG";

const EXTENSION_115013869: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_013_869,
        ..WINDOW_114995346.bounds
    },
    source_digest: "2e9cfa5ddf806e6f091375824b4acb24d70023c691138d36f5030e9dc626f2a4",
    terminal_accounts: "AkwU15QTVV3SPLkY4d2Vhv8TUo9JwVm5uWnAbqZxRq7N",
    ..WINDOW_114995346
};
const EXTENSION_115013869_BLOCKHASH: &str = "7SN26rrs9vCKeZZjtmBvuxG4GzTREz4aXFpkrA1bQhPF";

const EXTENSION_115021104: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_021_104,
        ..WINDOW_114995346.bounds
    },
    source_digest: "a58642f699970d9e4f71637ed0cbd812496edd11fabc488c7c163a5c765ff246",
    terminal_accounts: "7DLvNhGzDpx9Hn2pLCDoHrBVxKjcbcbofB8rGt8aD1cW",
    ..WINDOW_114995346
};
const EXTENSION_115021104_BLOCKHASH: &str = "9s7QCuWefayTZw6SPLt6qKsGmN3iLEHTeeMWV9wqBKuY";

const EXTENSION_115028054: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_028_054,
        ..WINDOW_114995346.bounds
    },
    source_digest: "052511df0cb44390e6e0408b8c53a32d6921d9990124c2c0f063ac911c117b80",
    terminal_accounts: "2CN83zaBHyFn6NKwXovnvHJNstYg5hi1wFhWFf6C9ZJ3",
    ..WINDOW_114995346
};
const EXTENSION_115028054_BLOCKHASH: &str = "CFzohmTnBMzvLnE4A39ELaW9LoHia3GCVHt4uJRAZiop";

const EXTENSION_115034707: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_034_707,
        ..WINDOW_114995346.bounds
    },
    source_digest: "5b162c07b67863433506d59c744effc7ad8c0ff42928fe163721b5db7284e324",
    terminal_accounts: "BqzFyofZnK3d4qCC66QmyUMXK4M5pa4jdUGbKgB4bDa3",
    ..WINDOW_114995346
};
const EXTENSION_115034707_BLOCKHASH: &str = "CMuXMxiLpwyopf2eMcsHDD4rgj4BpGcGwB1sJfsqCmZy";

const EXTENSION_115040225: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_040_225,
        ..WINDOW_114995346.bounds
    },
    source_digest: "d3819095be171c461023392fdbe23d20f7c0e1b7dad05dc91ac0a3f5782d59e0",
    terminal_accounts: "4pPEm81HaDTPpFra9M2E5YSVFPth8jsQoDuJ7zYCrNU1",
    ..WINDOW_114995346
};
const EXTENSION_115040225_BLOCKHASH: &str = "CwZaGAQrvfAZUq5NP9PvaLDDxcX1VqvZW2Tz9WNgsfHz";

const EXTENSION_115046201: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_046_201,
        ..WINDOW_114995346.bounds
    },
    source_digest: "545ab2f43acb94dfffaee14bd25999fad8645cf02236da51fbd52156fb9749c2",
    terminal_accounts: "4z9rJiohpdsxBn5YedwmuWu5kWrTcMjLD8EZo7fGCDxG",
    ..WINDOW_114995346
};
const EXTENSION_115046201_BLOCKHASH: &str = "G6gANYCNbyjJALjQT8x2NqDhYcAghvECATZwwS66GULw";

const EXTENSION_115052244: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_052_244,
        ..WINDOW_114995346.bounds
    },
    source_digest: "74f894d5a971055bfe58926d803cdc65263e14710f2000b94a85a30af13aaa29",
    terminal_accounts: "6vMEqAEPs5so4MwwToiRDmbYgBN7wDioU45FuebXt96L",
    ..WINDOW_114995346
};
const EXTENSION_115052244_BLOCKHASH: &str = "ETXoDW3q2GwH9JYijaFzC3kwy13GDnmjjZegTFt2bHuA";

const EXTENSION_115057217: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_057_217,
        ..WINDOW_114995346.bounds
    },
    source_digest: "cd368a57ddc551cf484bc95534331b3a76297b7bb5b9cb719a9c1bc2a34cdd87",
    terminal_accounts: "AAsk2zpcxJvoXpFj1gZFZqYbAyEDKTBcZuZCqtwg2YyQ",
    ..WINDOW_114995346
};
const EXTENSION_115057217_BLOCKHASH: &str = "5gXCnKR5XZg8UFTgxjLibeff43TQE95EyfATCGDGh1rH";

const EXTENSION_115063169: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_063_169,
        ..WINDOW_114995346.bounds
    },
    source_digest: "c2acf005fc9a66d530cea58528c7e812663eeae27185b9d076a61be2442dca90",
    terminal_accounts: "6VJt67hSp1TgfuqSSHriXqsx484zVRW1gaEygACScBUP",
    ..WINDOW_114995346
};
const EXTENSION_115063169_BLOCKHASH: &str = "7i9mkA1yZ4HgjUW3u6N146R1idp7pEztNkicJsoFPHQ8";

const RETAINED_115063169: RetainedSegment = RetainedSegment {
    first: 114_988_961,
    last: 115_063_169,
    accounts_hash: EXTENSION_115063169.terminal_accounts,
    bytes: 34_576_650_598,
    archive_digest: "9c364c4b8b87cca079b0ba2423d6d03b599631a57a54c461b693f62a29f429ff",
    manifest_digest: "a0fb02206e0ed70a2710a9590f51bed7fb913ec7fe8e11a64ab1f15ad89e424c",
    terminal_digest: "059f0e6a7ad0826b9336ad0df6e8b9f8004cab892f8b90912ed641f0502aced8",
};

const ADJACENT_115069270: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        epoch: EPOCH,
        bootstrap_slot: RETAINED_115063169.last,
        replay_start: RETAINED_115063169.last + 1,
        output_slot_start: RETAINED_115063169.last + 1,
        end_inclusive: 115_069_270,
    },
    source_digest: "49e60c8e9c800353f353418dec7b43de563030eb2ebdd53c7ba6ca32cd3c6935",
    bootstrap_accounts: RETAINED_115063169.accounts_hash,
    terminal_accounts: "9mTEB3aJ8iY92cyEHXHBBBza5dzRPAM2wz133aSZqA2L",
    snapshot_name: "snapshot-115063169-6VJt67hSp1TgfuqSSHriXqsx484zVRW1gaEygACScBUP.tar.zst",
    snapshot_bytes: 16_176_477_435,
    predecessor: &RETAINED_115063169,
    custody: Some(SnapshotCustody {
        path: "/var/lib/jetstreamer/horizon266-window-115063170-115069270-static-inputs-v1/bootstrap-custody.json",
        schema: "foundation-epoch266-adjacent-bootstrap-custody-v1",
        generation: "1641767226621553",
    }),
};
const ADJACENT_115069270_BLOCKHASH: &str = "GtrfqDK6S37KTu9kPeRt3eqbnVgXSC4w1a57LFGFVCuM";
const ADJACENT_115069270_CUSTODY_SHA: &str =
    "b6fb8b6223e90bf498a8d00574a4ee551459ef79edfa4a613995642f5803ed11";
const ADJACENT_115069270_SOURCE_PREPARATION_SHA: &str =
    "6b7148c44c9cc9423a2ee88ad842218f4894526ce52334e85b1da40bd87e4838";

const OVERLAP_115075012: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_075_012,
        ..ADJACENT_115069270.bounds
    },
    source_digest: "4f560f676b1fb61ce4245dad260ecb59e3bd0f790b67b21a72b7085685531dfb",
    terminal_accounts: "33HtF4Qcx1mXxxYHJAknoeCcZhnS4qVjLTcav7opedde",
    ..ADJACENT_115069270
};
const OVERLAP_115075012_BLOCKHASH: &str = "8cQpPxyJty6Xtz9Wmf7r7vXW7uwWKXGGSyT33GkKhyGW";

const OVERLAP_115080914: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_080_914,
        ..OVERLAP_115075012.bounds
    },
    source_digest: "a0cdced06b5070a4948fd0bc082f1af0b92f3f954ded1b44e476301eeb2d91c4",
    terminal_accounts: "DutJzuPYENNpPkk8eMXmhaniAq8pyTENs7X9d8cKDcLB",
    ..OVERLAP_115075012
};
const OVERLAP_115080914_BLOCKHASH: &str = "76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR";

const OVERLAP_115087500: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_087_500,
        ..OVERLAP_115080914.bounds
    },
    source_digest: match option_env!("JETSTREAMER_EPOCH266_115087500_SOURCE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    terminal_accounts: "H9JrEP4Yj2ZJkFYax2NCyL5iDevku1kBhbpdCCiXuKEL",
    ..OVERLAP_115080914
};
const OVERLAP_115087500_BLOCKHASH: &str = "2L27MZ48DCt6P4W61WC7cGhWNLeNV19t8h66VjXUJKW6";

const OVERLAP_115093827: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_093_827,
        ..OVERLAP_115087500.bounds
    },
    source_digest: match option_env!("JETSTREAMER_EPOCH266_115093827_SOURCE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    terminal_accounts: "CvhcXBJCoZLFrCQX4tCHNv9Lp1SdkvqrQH3hvediUJ1u",
    ..OVERLAP_115087500
};
const OVERLAP_115093827_BLOCKHASH: &str = "3o1nrL11aX77tGafVefEFdpRyp2ip7RaySsmcVM98MJz";

const OVERLAP_115100605: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_100_605,
        ..OVERLAP_115093827.bounds
    },
    source_digest: match option_env!("JETSTREAMER_EPOCH266_115100605_SOURCE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    terminal_accounts: "9WWMXJLpgsQDFGjze976udJC9P87FAT2YBTfHNRFhBW9",
    ..OVERLAP_115093827
};
const OVERLAP_115100605_BLOCKHASH: &str = "14EDVz8W5joz3SMe1o5ewVaS96oyuS8X2YS2rmCtoBVd";

const OVERLAP_115107409: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_107_409,
        ..OVERLAP_115100605.bounds
    },
    source_digest: match option_env!("JETSTREAMER_EPOCH266_115107409_SOURCE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    terminal_accounts: "E4Pf9jT1ZA4tdMd4V44MmNQim9PDpM1gyFDYg7tnnout",
    ..OVERLAP_115100605
};
const OVERLAP_115107409_BLOCKHASH: &str = "5WkDNSC6fveh5BTfoB4RQb6savEffJQ4pabBeweg2UHv";

const OVERLAP_115114663: WindowSpec = WindowSpec {
    bounds: QualificationPlan {
        end_inclusive: 115_114_663,
        ..OVERLAP_115107409.bounds
    },
    source_digest: match option_env!("JETSTREAMER_EPOCH266_115114663_SOURCE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    terminal_accounts: "FMwq43eoQ74Ypx6fnMvjiR5cafxeiQWU2pzZgtEsNMPd",
    ..OVERLAP_115107409
};
const OVERLAP_115114663_BLOCKHASH: &str = "7Wdon3qSjz7Ln6WHTY6s1hpLYqShdAGeYtiHoTMrhTkm";
const RETAINED_115063169_CHECKPOINTS: [(u64, &str); 7] = [
    (
        ADJACENT_115069270.bounds.end_inclusive,
        ADJACENT_115069270.terminal_accounts,
    ),
    (
        OVERLAP_115075012.bounds.end_inclusive,
        OVERLAP_115075012.terminal_accounts,
    ),
    (
        OVERLAP_115080914.bounds.end_inclusive,
        OVERLAP_115080914.terminal_accounts,
    ),
    (
        OVERLAP_115087500.bounds.end_inclusive,
        OVERLAP_115087500.terminal_accounts,
    ),
    (
        OVERLAP_115093827.bounds.end_inclusive,
        OVERLAP_115093827.terminal_accounts,
    ),
    (
        OVERLAP_115100605.bounds.end_inclusive,
        OVERLAP_115100605.terminal_accounts,
    ),
    (
        OVERLAP_115107409.bounds.end_inclusive,
        OVERLAP_115107409.terminal_accounts,
    ),
];

impl WindowSpec {
    fn requires_live_disk_admission(&self) -> bool {
        self.bounds.end_inclusive == OVERLAP_115114663.bounds.end_inclusive
    }

    fn uses_115063169_custody(&self) -> bool {
        self.source_digest == ADJACENT_115069270.source_digest
            || self.source_digest == OVERLAP_115075012.source_digest
            || self.source_digest == OVERLAP_115080914.source_digest
            || self.source_digest == OVERLAP_115087500.source_digest
            || self.source_digest == OVERLAP_115093827.source_digest
            || self.source_digest == OVERLAP_115100605.source_digest
            || self.source_digest == OVERLAP_115107409.source_digest
            || self.source_digest == OVERLAP_115114663.source_digest
    }

    fn custody_source_digest(&self) -> &'static str {
        match self.source_digest {
            digest
                if digest == BRIDGE_115002263.source_digest
                    || digest == EXTENSION_115008107.source_digest
                    || digest == EXTENSION_115013869.source_digest
                    || digest == EXTENSION_115021104.source_digest
                    || digest == EXTENSION_115028054.source_digest
                    || digest == EXTENSION_115034707.source_digest
                    || digest == EXTENSION_115040225.source_digest
                    || digest == EXTENSION_115046201.source_digest
                    || digest == EXTENSION_115052244.source_digest
                    || digest == EXTENSION_115057217.source_digest
                    || digest == EXTENSION_115063169.source_digest =>
            {
                WINDOW_114995346.source_digest
            }
            digest => digest,
        }
    }

    fn intermediate_accounts(&self) -> &'static [(u64, &'static str)] {
        const FIRST: (u64, &str) = (RETAINED_114995346.last, RETAINED_114995346.accounts_hash);
        const SECOND: (u64, &str) = (
            WINDOW_115002263.bounds.end_inclusive,
            WINDOW_115002263.terminal_accounts,
        );
        const THIRD: (u64, &str) = (
            EXTENSION_115008107.bounds.end_inclusive,
            EXTENSION_115008107.terminal_accounts,
        );
        const FOURTH: (u64, &str) = (
            EXTENSION_115013869.bounds.end_inclusive,
            EXTENSION_115013869.terminal_accounts,
        );
        const FIFTH: (u64, &str) = (
            EXTENSION_115021104.bounds.end_inclusive,
            EXTENSION_115021104.terminal_accounts,
        );
        const SIXTH: (u64, &str) = (
            EXTENSION_115028054.bounds.end_inclusive,
            EXTENSION_115028054.terminal_accounts,
        );
        const SEVENTH: (u64, &str) = (
            EXTENSION_115034707.bounds.end_inclusive,
            EXTENSION_115034707.terminal_accounts,
        );
        const EIGHTH: (u64, &str) = (
            EXTENSION_115040225.bounds.end_inclusive,
            EXTENSION_115040225.terminal_accounts,
        );
        const NINTH: (u64, &str) = (
            EXTENSION_115046201.bounds.end_inclusive,
            EXTENSION_115046201.terminal_accounts,
        );
        const TENTH: (u64, &str) = (
            EXTENSION_115052244.bounds.end_inclusive,
            EXTENSION_115052244.terminal_accounts,
        );
        const ELEVENTH: (u64, &str) = (
            EXTENSION_115057217.bounds.end_inclusive,
            EXTENSION_115057217.terminal_accounts,
        );
        match self.source_digest {
            digest if digest == BRIDGE_115002263.source_digest => &[FIRST],
            digest if digest == OVERLAP_115114663.source_digest
                && self.bounds.end_inclusive == OVERLAP_115114663.bounds.end_inclusive =>
            {
                &RETAINED_115063169_CHECKPOINTS
            }
            digest if digest == OVERLAP_115107409.source_digest
                && self.bounds.end_inclusive == OVERLAP_115107409.bounds.end_inclusive =>
            {
                &RETAINED_115063169_CHECKPOINTS[..6]
            }
            digest if digest == OVERLAP_115100605.source_digest => &[
                (ADJACENT_115069270.bounds.end_inclusive, ADJACENT_115069270.terminal_accounts),
                (OVERLAP_115075012.bounds.end_inclusive, OVERLAP_115075012.terminal_accounts),
                (OVERLAP_115080914.bounds.end_inclusive, OVERLAP_115080914.terminal_accounts),
                (OVERLAP_115087500.bounds.end_inclusive, OVERLAP_115087500.terminal_accounts),
                (OVERLAP_115093827.bounds.end_inclusive, OVERLAP_115093827.terminal_accounts),
            ],
            digest if digest == OVERLAP_115093827.source_digest => &[
                (ADJACENT_115069270.bounds.end_inclusive, ADJACENT_115069270.terminal_accounts),
                (OVERLAP_115075012.bounds.end_inclusive, OVERLAP_115075012.terminal_accounts),
                (OVERLAP_115080914.bounds.end_inclusive, OVERLAP_115080914.terminal_accounts),
                (OVERLAP_115087500.bounds.end_inclusive, OVERLAP_115087500.terminal_accounts),
            ],
            digest if digest == OVERLAP_115087500.source_digest => &[
                (ADJACENT_115069270.bounds.end_inclusive, ADJACENT_115069270.terminal_accounts),
                (OVERLAP_115075012.bounds.end_inclusive, OVERLAP_115075012.terminal_accounts),
                (OVERLAP_115080914.bounds.end_inclusive, OVERLAP_115080914.terminal_accounts),
            ],
            digest if digest == OVERLAP_115080914.source_digest => &[
                (ADJACENT_115069270.bounds.end_inclusive, ADJACENT_115069270.terminal_accounts),
                (OVERLAP_115075012.bounds.end_inclusive, OVERLAP_115075012.terminal_accounts),
            ],
            digest if digest == OVERLAP_115075012.source_digest => &[(
                ADJACENT_115069270.bounds.end_inclusive,
                ADJACENT_115069270.terminal_accounts,
            )],
            digest if digest == EXTENSION_115008107.source_digest => &[FIRST, SECOND],
            digest if digest == EXTENSION_115013869.source_digest => &[FIRST, SECOND, THIRD],
            digest if digest == EXTENSION_115021104.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH]
            }
            digest if digest == EXTENSION_115028054.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH, FIFTH]
            }
            digest if digest == EXTENSION_115034707.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH]
            }
            digest if digest == EXTENSION_115040225.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH, SEVENTH]
            }
            digest if digest == EXTENSION_115046201.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH, SEVENTH, EIGHTH]
            }
            digest if digest == EXTENSION_115052244.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH, SEVENTH, EIGHTH, NINTH]
            }
            digest if digest == EXTENSION_115057217.source_digest => {
                &[FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH, SEVENTH, EIGHTH, NINTH, TENTH]
            }
            digest if digest == EXTENSION_115063169.source_digest => &[
                FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH, SEVENTH, EIGHTH, NINTH, TENTH, ELEVENTH,
            ],
            _ => &[],
        }
    }

    fn verify_finalized_blockhash(&self, actual: &str) -> Result<(), String> {
        let expected = match self.source_digest {
            digest if digest == OVERLAP_115114663.source_digest
                && self.bounds.end_inclusive == OVERLAP_115114663.bounds.end_inclusive => OVERLAP_115114663_BLOCKHASH,
            digest if digest == EXTENSION_115008107.source_digest => EXTENSION_115008107_BLOCKHASH,
            digest if digest == EXTENSION_115013869.source_digest => EXTENSION_115013869_BLOCKHASH,
            digest if digest == EXTENSION_115021104.source_digest => EXTENSION_115021104_BLOCKHASH,
            digest if digest == EXTENSION_115028054.source_digest => EXTENSION_115028054_BLOCKHASH,
            digest if digest == EXTENSION_115034707.source_digest => EXTENSION_115034707_BLOCKHASH,
            digest if digest == EXTENSION_115040225.source_digest => EXTENSION_115040225_BLOCKHASH,
            digest if digest == EXTENSION_115046201.source_digest => EXTENSION_115046201_BLOCKHASH,
            digest if digest == EXTENSION_115052244.source_digest => EXTENSION_115052244_BLOCKHASH,
            digest if digest == EXTENSION_115057217.source_digest => EXTENSION_115057217_BLOCKHASH,
            digest if digest == EXTENSION_115063169.source_digest => EXTENSION_115063169_BLOCKHASH,
            digest if digest == ADJACENT_115069270.source_digest => ADJACENT_115069270_BLOCKHASH,
            digest if digest == OVERLAP_115075012.source_digest => OVERLAP_115075012_BLOCKHASH,
            digest if digest == OVERLAP_115080914.source_digest => OVERLAP_115080914_BLOCKHASH,
            digest if digest == OVERLAP_115087500.source_digest => OVERLAP_115087500_BLOCKHASH,
            digest if digest == OVERLAP_115093827.source_digest => OVERLAP_115093827_BLOCKHASH,
            digest if digest == OVERLAP_115107409.source_digest
                && self.bounds.end_inclusive == OVERLAP_115107409.bounds.end_inclusive => OVERLAP_115107409_BLOCKHASH,
            digest if digest == OVERLAP_115100605.source_digest => OVERLAP_115100605_BLOCKHASH,
            _ => return Ok(()),
        };
        require(
            actual == expected,
            "epoch 266 terminal blockhash differs from the independently finalized blockhash",
        )
    }
}

fn validate_115114663_retained_source(source: &Value) -> Result<(), String> {
    let endpoint = &source["terminal_snapshot_identity"];
    require(
        source["schema"] == "foundation-epoch266-115114663-retained-overlap-source-v1"
            && source["positions"] == 51_494
            && source["expected_poh_blocks"] == 45_400
            && source["overlap_positions"] == 44_240
            && source["fresh_gcs_metadata_authenticated"] == true
            && source["additional_bootstrap_payload_bytes"] == 0
            && source["publication_authorized"] == false
            && source["placement_admitted"] == false
            && source["finalized_terminal_blockhash"] == OVERLAP_115114663_BLOCKHASH
            && source["terminal_accounts_hash"] == OVERLAP_115114663.terminal_accounts
            && endpoint["bucket"] == "mainnet-beta-ledger-us-ny5"
            && endpoint["generation"] == "1641767228317273"
            && endpoint["name"] == "114910768/hourly/snapshot-115114663-FMwq43eoQ74Ypx6fnMvjiR5cafxeiQWU2pzZgtEsNMPd.tar.zst"
            && endpoint["size"] == "16380915122"
            && endpoint["crc32c"] == "zFnK0w=="
            && endpoint["md5Hash"] == "WRfT8E5ErF/LO4nebY1B/g=="
            && endpoint["etag"] == "CNm8ysPbpfUCEAE="
            && source["terminal_gcs_metadata"]["sha256"]
                == "f67400dbbc151dc4342007c913ec00e73cc06b0ad7e08652b604b8aae15c7b44"
            && source["previous_native_terminal"]["sha256"]
                == "e89bc214bab1e9281a2c5b241f6e4b9cc962114a28274fa5263a86fd0fda2a43"
            && source["previous_verification"]["sha256"]
                == "8d8be7eea4d90d4df140af851acbc89ec640ce0bfa419120391dd90274dc2c4c"
            && source["strict_overlap_completion"]["sha256"]
                == "03731fe35a4e22cce4f1f5c5d02b6fa9f18da5bb56b96c51c4649e7063093a12",
        "epoch 266 retained successor differs from the authenticated source and verified seam",
    )?;
    let banks: Vec<SegmentCheckpointSummary> =
        serde_json::from_value(source["full_intermediate_checkpoints"].clone())
            .map_err(|error| error.to_string())?;
    require(
        banks.len() == RETAINED_115063169_CHECKPOINTS.len()
            && banks.iter().zip(RETAINED_115063169_CHECKPOINTS).all(|(bank, (slot, accounts))| {
                bank.slot == slot && bank.slot_complete && bank.accounts_hash == accounts
            }),
        "epoch 266 successor is missing a complete retained Bank",
    )?;
    let seam = &banks[6];
    require(
        seam.last_blockhash == OVERLAP_115107409_BLOCKHASH
            && seam.bank_hash == "AyoirxVx8tRsgLBesBbP7E6NnDfrPgPKYeDGbAVorK4i"
            && seam.next_write_version == 188_031_972_056
            && seam.capitalization == 512_822_714_296_859_483
            && seam.transaction_count == 49_998_272_342
            && seam.tick_height == 7_366_874_240
            && seam.write_count == 1_568,
        "epoch 266 retained 115,107,409 Bank differs from the verified seam",
    )
}

const RETAINED_ANCESTORS: [(&RetainedSegment, &str, &str); 11] = [
    (
        &OVERLAP,
        "/home/ubuntu/.jetstreamer-private/qualification-266-hourly-overlap-114929697-v1/work/output/epoch-266-slots-114923431-114929697.jet",
        "/var/lib/jetstreamer/horizon266-window-114929698-114936474-static-inputs-v1",
    ),
    (
        &REPLAYED_WINDOW,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114936474-v1/output/epoch-266-slots-114929698-114936474.jet",
        "/var/lib/jetstreamer/horizon266-window-114936475-114943135-static-inputs-v1",
    ),
    (
        &RETAINED_SUCCESSOR,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114943135-v1/output/epoch-266-slots-114936475-114943135.jet",
        "/var/lib/jetstreamer/horizon266-window-114943136-114949777-sources-v1",
    ),
    (
        &RETAINED_FOLLOWING,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v2/output/epoch-266-slots-114943136-114949777.jet",
        "/var/lib/jetstreamer/horizon266-window-114949778-114955253-static-inputs-v1",
    ),
    (
        &RETAINED_NEXT_HOURLY,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114955253-v1/output/epoch-266-slots-114949778-114955253.jet",
        "/var/lib/jetstreamer/horizon266-window-114955254-114961313-static-inputs-v1",
    ),
    (
        &RETAINED_114961313,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114961313-v1/output/epoch-266-slots-114955254-114961313.jet",
        "/var/lib/jetstreamer/horizon266-window-114961314-114966869-static-inputs-v1",
    ),
    (
        &RETAINED_114966869,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114966869-v1/output/epoch-266-slots-114961314-114966869.jet",
        "/var/lib/jetstreamer/horizon266-window-114966870-114971743-static-inputs-v1",
    ),
    (
        &RETAINED_114971743,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114971743-v1/output/epoch-266-slots-114966870-114971743.jet",
        "/var/lib/jetstreamer/horizon266-window-114971744-114977106-static-inputs-v1",
    ),
    (
        &RETAINED_114977106,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114977106-v1/output/epoch-266-slots-114971744-114977106.jet",
        "/var/lib/jetstreamer/horizon266-window-114977107-114982600-static-inputs-v1",
    ),
    (
        &RETAINED_114982600,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114982600-v1/output/epoch-266-slots-114977107-114982600.jet",
        "/var/lib/jetstreamer/horizon266-window-114982601-114988960-static-inputs-v1",
    ),
    (
        &RETAINED_114988960,
        "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114988960-v1/output/epoch-266-slots-114982601-114988960.jet",
        "/var/lib/jetstreamer/horizon266-window-114988961-114995346-static-inputs-v1",
    ),
];

fn window_for(source_digest: &str) -> Result<&'static WindowSpec, String> {
    [
        &FIRST_WINDOW,
        &SUCCESSOR_WINDOW,
        &FOLLOWING_WINDOW,
        &NEXT_HOURLY_WINDOW,
        &WINDOW_114961313,
        &WINDOW_114966869,
        &WINDOW_114971743,
        &WINDOW_114977106,
        &WINDOW_114982600,
        &WINDOW_114988960,
        &WINDOW_114995346,
        &WINDOW_115002263,
        &BRIDGE_115002263,
        &EXTENSION_115008107,
        &EXTENSION_115013869,
        &EXTENSION_115021104,
        &EXTENSION_115028054,
        &EXTENSION_115034707,
        &EXTENSION_115040225,
        &EXTENSION_115046201,
        &EXTENSION_115052244,
        &EXTENSION_115057217,
        &EXTENSION_115063169,
        &ADJACENT_115069270,
        &OVERLAP_115075012,
        &OVERLAP_115080914,
        &OVERLAP_115087500,
        &OVERLAP_115093827,
        &OVERLAP_115100605,
        &OVERLAP_115107409,
        &OVERLAP_115114663,
    ]
    .into_iter()
    .find(|spec| !spec.source_digest.is_empty() && spec.source_digest == source_digest)
    .ok_or_else(|| "epoch 266 source is outside the pinned windows".to_owned())
}

const INDEXES: [(&str, &str, u64); 3] = [
    (
        "265/epoch-265-bafyreibgf4smruua7seioyolngrziiqsgeae3d4zmcvptg7m4xwzyafqwu-mainnet-slot-to-cid.index",
        "b7728d6947e43869b78118fe46109f8d5670af6d58ad3f0a1e2bc3261bc25f06",
        15_484_110,
    ),
    (
        "266/epoch-266-bafyreihxdx3dwzmgzbfpzo7z4n744c6cjnn63j3mg2mewkauxoa2tgxxqu-mainnet-slot-to-cid.index",
        "9be621a54768e2d22aafd0d639bbf7ae546e7e4eb6610c3dbf2723cf06c8a0b6",
        14_576_860,
    ),
    (
        "266/epoch-266-bafyreihxdx3dwzmgzbfpzo7z4n744c6cjnn63j3mg2mewkauxoa2tgxxqu-mainnet-cid-to-offset-and-size.index",
        "41c9792e0c142984a28f8f653f970223c5525d3c22bfef0df01cd3f7150ac915",
        9_348_706_694,
    ),
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    producer_unit: String,
    node_sha256: String,
    run_root: PathBuf,
    minimum_free_bytes: u64,
    admission: Evidence,
    source_window: Evidence,
    prefix: Evidence,
    predecessor: Evidence,
    predecessor_manifest: Evidence,
    predecessor_terminal: Evidence,
    snapshot: Evidence,
    #[serde(default)]
    bootstrap_custody: Option<Evidence>,
    worker: Evidence,
    genesis: Evidence,
}

pub(crate) fn validate_entrypoint(args: &[String]) -> Result<(), String> {
    if args.is_empty() || matches!(args, [one] if one == "-h" || one == "--help") {
        return Ok(());
    }
    require(
        matches!(args, [epoch, dest, verify, plan, digest]
            if epoch == "266" && Path::new(dest).is_absolute() && verify == "--verify"
                && plan.starts_with("--checkpoint-continuation-plan=")
                && digest.starts_with("--checkpoint-continuation-plan-sha256=")),
        "private epoch 266 window requires: 266 DEST --verify --checkpoint-continuation-plan=PATH --checkpoint-continuation-plan-sha256=HEX",
    )
}

pub(crate) fn validate_cli(
    epochs: (u64, u64),
    verify: Option<bool>,
    verify_count: usize,
    destination: bool,
    forbidden: bool,
) -> Result<(), String> {
    require(
        epochs == (EPOCH, EPOCH)
            && verify == Some(true)
            && verify_count == 1
            && destination
            && !forbidden,
        "private epoch 266 window requires its exact plan, destination and explicit verification",
    )
}

fn validate_plan(plan: &Plan, spec: &WindowSpec, destination: &Path) -> Result<(), String> {
    let leaf = plan
        .run_root
        .file_name()
        .and_then(|name| name.to_str())
        .unwrap_or("");
    let minimum_free_bytes = if spec.requires_live_disk_admission() { 1 } else { MIN_GUARD_FLOOR };
    require(
        plan.schema == "foundation-epoch266-private-window-plan-v1"
            && plan.run_root.parent() == Some(Path::new(PRIVATE_ROOT))
            && leaf.starts_with("checkpoint-continuation-266-")
            && leaf.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
            && plan.producer_unit == format!("horizon-qualify-{leaf}.service")
            && destination == plan.run_root.join("ledger")
            && sha(&plan.node_sha256)? != [0; 32]
            && plan.minimum_free_bytes >= minimum_free_bytes
            && plan.bootstrap_custody.is_some() == spec.custody.is_some(),
        "epoch 266 plan has a foreign runtime, root or reserve floor",
    )?;
    for (input, expected) in [
        (&plan.source_window, spec.source_digest),
        (&plan.prefix, PREFIX),
        (&plan.predecessor, spec.predecessor.archive_digest),
        (&plan.predecessor_manifest, spec.predecessor.manifest_digest),
        (&plan.predecessor_terminal, spec.predecessor.terminal_digest),
        (&plan.worker, WORKER),
        (&plan.genesis, GENESIS),
    ] {
        require(
            input.path.is_absolute()
                && !input.path.starts_with(&plan.run_root)
                && input.sha256 == expected,
            "epoch 266 plan contains a foreign input path or digest",
        )?;
    }
    require(
        plan.snapshot
            .path
            .file_name()
            .and_then(|name| name.to_str())
            == Some(spec.snapshot_name)
            && plan.snapshot.path.is_absolute()
            && !plan.snapshot.path.starts_with(&plan.run_root)
            && if spec.custody.is_some() {
                sha(&plan.snapshot.sha256)? != [0; 32]
            } else {
                plan.snapshot.sha256 == SNAPSHOT
            },
        "epoch 266 snapshot identity does not match the authenticated hourly checkpoint",
    )
}

fn read_json(evidence: &Evidence) -> Result<Value, String> {
    serde_json::from_slice(&sealed_bytes(evidence, 1 << 20)?).map_err(|err| err.to_string())
}

fn validate_admission(plan: &Plan, spec: &WindowSpec) -> Result<(), String> {
    let receipt = read_json(&plan.admission)?;
    let disk_scope = if spec.requires_live_disk_admission() {
        "complete_live_disk_roster_bound"
    } else {
        "complete_fleet_and_century_floor_bound"
    };
    let age = receipt["recorded_unix_seconds"].as_u64().and_then(|at| {
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .ok()?
            .as_secs()
            .checked_sub(at)
    });
    require(
        receipt["schema"] == "foundation-epoch266-private-window-admission-v1"
            && receipt["epoch"] == EPOCH
            && receipt["admitted"] == true
            && receipt["node_sha256"] == plan.node_sha256
            && receipt["producer_unit"] == plan.producer_unit
            && receipt["run_root"] == json!(plan.run_root)
            && receipt["source_window_sha256"] == spec.source_digest
            && receipt["minimum_free_bytes"] == plan.minimum_free_bytes
            && receipt[disk_scope] == true
            && receipt["startup_guard_qualified"] == true
            && receipt["publication_authorized"] == false
            && age.is_some_and(|seconds| seconds <= 900)
            && available_bytes(&plan.run_root)? >= plan.minimum_free_bytes,
        "epoch 266 window requires fresh guarded admission",
    )
}

fn check_readonly(file: &std::fs::File) -> Result<(), String> {
    let meta = file.metadata().map_err(|err| err.to_string())?;
    let mut stats = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    if unsafe { libc::fstatvfs(file.as_raw_fd(), stats.as_mut_ptr()) } != 0 {
        return Err(std::io::Error::last_os_error().to_string());
    }
    let stats = unsafe { stats.assume_init() };
    require(
        meta.uid() == 0 && meta.mode() & 0o222 == 0 && stats.f_flag & libc::ST_RDONLY != 0,
        "epoch 266 runtime input is not sealed and projected read-only",
    )
}

fn validate_snapshot(plan: &Plan, spec: &WindowSpec) -> Result<[u8; 32], String> {
    require_retained_input(&plan.snapshot.path, spec.snapshot_bytes)?;
    let snapshot = open_regular_nofollow(&plan.snapshot.path).map_err(|err| err.to_string())?;
    check_readonly(&snapshot)?;
    if let Some(expected) = &spec.custody {
        let custody_ref = plan
            .bootstrap_custody
            .as_ref()
            .ok_or("epoch 266 successor is missing its custody receipt")?;
        require(
            custody_ref.path == Path::new(expected.path),
            "epoch 266 successor uses a foreign custody receipt",
        )?;
        let custody = read_json(custody_ref)?;
        let input = &custody["input"];
        let metadata = snapshot.metadata().map_err(|err| err.to_string())?;
        let nanos = |sec, frac| i128::from(sec) * 1_000_000_000 + i128::from(frac);
        let custody_matches = if spec.uses_115063169_custody() {
            custody_ref.sha256 == ADJACENT_115069270_CUSTODY_SHA
                && custody["source_preparation"]["sha256"] == ADJACENT_115069270_SOURCE_PREPARATION_SHA
                && custody["whole_file_sha256_verified_by_restore"] == true
                && custody["replay_admitted"] == false
        } else {
            custody["source_window"]["sha256"] == spec.custody_source_digest()
                && custody["whole_file_sha256_rechecked"] == true
        };
        require(
            custody["schema"] == expected.schema
                && custody["epoch"] == EPOCH
                && custody["bootstrap_slot"] == spec.bounds.bootstrap_slot
                && custody_matches
                && custody["copy_drained"] == true
                && custody["publication_authorized"] == false
                && input["sha256"] == plan.snapshot.sha256
                && input["generation"] == expected.generation
                && input["bytes"] == metadata.len()
                && input["device"] == metadata.dev()
                && input["inode"] == metadata.ino()
                && input["mtime_ns"] == json!(nanos(metadata.mtime(), metadata.mtime_nsec()))
                && input["ctime_ns"] == json!(nanos(metadata.ctime(), metadata.ctime_nsec())),
            "epoch 266 successor snapshot does not match its authenticated custody",
        )?;
    }
    sha(&plan.snapshot.sha256)
}

fn validate_indexes(ledger: &Path, shutdown: &AtomicBool) -> Result<(), String> {
    for (name, digest, size) in INDEXES {
        let path = ledger.join("compact-indexes").join(name);
        require_retained_input(&path, size)?;
        let file = open_regular_nofollow(&path).map_err(|err| err.to_string())?;
        check_readonly(&file)?;
        let measured =
            measure_open_archive_cancellable(&file, shutdown).map_err(|err| err.to_string())?;
        require(
            measured.sha256 == sha(digest)?
                && path_matches_archive_identity(&path, measured.identity)
                    .map_err(|err| err.to_string())?,
            "epoch 266 compact index bytes changed",
        )?;
    }
    Ok(())
}

struct PrefixVisitor {
    next: u64,
    ordered: bool,
}

impl SlotVisitor for PrefixVisitor {
    fn on_slot_start(&mut self, slot: u64, _: jetstreamer_horizon::archive::SlotKind) {
        self.ordered &= slot == self.next;
        self.next += 1;
    }
}

fn read_prefix(
    plan: &Plan,
    spec: &WindowSpec,
    shutdown: &AtomicBool,
) -> Result<SegmentCheckpointSummary, String> {
    require_retained_input(&plan.prefix.path, 5_060_736_774)?;
    require_no_checksum(&plan.prefix.path)?;
    let prefix = open_regular_nofollow(&plan.prefix.path).map_err(|err| err.to_string())?;
    let measured =
        measure_open_archive_cancellable(&prefix, shutdown).map_err(|err| err.to_string())?;
    require(
        measured.sha256 == sha(PREFIX)?,
        "epoch 266 retained prefix digest changed",
    )?;
    let mut reader = ArchiveReader::open(prefix).map_err(|err| err.to_string())?;
    let count = SEAM - FIRST + 1;
    require(
        reader.header().epoch == EPOCH
            && reader.header().slot_start == FIRST
            && reader.header().slot_count == count
            && reader
                .has_complete_slot_coverage()
                .map_err(|err| err.to_string())?,
        "epoch 266 retained prefix coverage changed",
    )?;
    let mut visitor = PrefixVisitor {
        next: FIRST,
        ordered: true,
    };
    let decoded = reader
        .read_slots(FIRST, count, &mut visitor)
        .map_err(|err| err.to_string())?;
    require(
        !shutdown.load(Ordering::Relaxed)
            && decoded == count
            && visitor.ordered
            && visitor.next == SEAM + 1
            && path_matches_archive_identity(&plan.prefix.path, measured.identity)
                .map_err(|err| err.to_string())?,
        "epoch 266 retained prefix failed its independent dense reread",
    )?;

    let prior = read_segment(
        &plan.predecessor,
        &plan.predecessor_manifest,
        &plan.predecessor_terminal,
        spec.predecessor,
    )?;
    let mut previous = None;
    for (ancestor, archive, evidence_dir) in RETAINED_ANCESTORS {
        if ancestor.last >= spec.predecessor.last {
            break;
        }
        let evidence_dir = Path::new(evidence_dir);
        let segment = read_segment(
            &Evidence {
                path: archive.into(),
                sha256: ancestor.archive_digest.into(),
            },
            &Evidence {
                path: evidence_dir.join("prior-segment.json"),
                sha256: ancestor.manifest_digest.into(),
            },
            &Evidence {
                path: evidence_dir.join("prior-terminal.json"),
                sha256: ancestor.terminal_digest.into(),
            },
            ancestor,
        )?;
        if let Some(checkpoint) = previous.as_ref() {
            checkpoint_matches(checkpoint, &segment.bootstrap)?;
        }
        previous = Some(segment.terminal);
    }
    if let Some(checkpoint) = previous.as_ref() {
        checkpoint_matches(checkpoint, &prior.bootstrap)?;
    }
    Ok(prior.terminal)
}

fn read_segment(
    archive: &Evidence,
    manifest: &Evidence,
    terminal: &Evidence,
    spec: &RetainedSegment,
) -> Result<HistoricalSegmentManifest, String> {
    require_retained_input(&archive.path, spec.bytes)?;
    require_no_checksum(&archive.path)?;
    let sealed: HistoricalSegmentManifest =
        serde_json::from_slice(&sealed_bytes(manifest, 1 << 20)?).map_err(|err| err.to_string())?;
    let validated = read_and_validate_segment_manifest_from(&archive.path, &manifest.path)
        .map_err(|err| err.to_string())?;
    let terminal = read_json(terminal)?;
    require(
        validated == sealed
            && validated.epoch == EPOCH
            && validated.output_slot_start == spec.first
            && validated.output_slot_count == spec.last - spec.first + 1
            && validated.archive_sha256 == sha(spec.archive_digest)?
            && validated.worker_executable_sha256 == sha(WORKER)?
            && validated.terminal.slot == spec.last
            && validated.terminal.accounts_hash == spec.accounts_hash
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["terminal_checkpoint"] == json!(validated.terminal),
        "epoch 266 predecessor no longer matches its verified terminal",
    )?;
    Ok(validated)
}

struct VerifiedRestart {
    terminal: SegmentCheckpointSummary,
    snapshot: PathBuf,
    snapshot_digest: [u8; 32],
    spec: &'static WindowSpec,
    verified: AtomicBool,
}

impl RestartProof for VerifiedRestart {
    fn snapshot_sha256(&self) -> [u8; 32] {
        self.snapshot_digest
    }

    fn snapshot_size(&self) -> u64 {
        self.spec.snapshot_bytes
    }

    fn covers_trusted_root(&self, _: u64, _: u64, _: u64, _: u64) -> bool {
        false
    }

    fn restored_verification(&self) -> Result<historical_replay::RestoredCheckpointTrust, String> {
        // Verify the restored accounts and keep the independently authenticated
        // future accounts checkpoint pending until this worker reaches it.
        Ok(
            historical_replay::RestoredCheckpointTrust::LocalBootstrapWithCanonicalTerminal(
                self.spec.bounds.end_inclusive,
            ),
        )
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
                && !carried
                && !audited
                && !retain
                && bootstrap.snapshot_archive() == Some(self.snapshot.as_path())
                && qualification.is_some_and(|p| {
                    (
                        p.epoch,
                        p.bootstrap_slot,
                        p.replay_start,
                        p.output_slot_start,
                        p.end_inclusive,
                    ) == (
                        EPOCH,
                        self.spec.bounds.bootstrap_slot,
                        self.spec.bounds.replay_start,
                        self.spec.bounds.output_slot_start,
                        self.spec.bounds.end_inclusive,
                    )
                }),
            "epoch 266 native restart is confined to its exact private window",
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
            worker == sha(WORKER)?
                && ticks_per_slot == 64
                && actual.next_write_version == initialized_cursor,
            "epoch 266 restored worker, tick unit or initial cursor differs",
        )?;
        checkpoint_matches(&self.terminal, &actual)?;
        require(
            !self.verified.swap(true, Ordering::SeqCst),
            "epoch 266 restart checked twice",
        )?;
        info!(
            "verified epoch 266 native restart at slot {} before replay entries",
            self.spec.bounds.bootstrap_slot
        );
        Ok(())
    }
}

pub(crate) async fn run(
    plan_path: PathBuf,
    plan_sha: String,
    destination: PathBuf,
    shutdown: Arc<AtomicBool>,
    cursor: Arc<ReplayCursor>,
    tracker: Arc<RestartTracker>,
) -> Result<(), String> {
    let plan_evidence = Evidence {
        path: plan_path,
        sha256: plan_sha,
    };
    let plan: Plan = serde_json::from_slice(&sealed_bytes(&plan_evidence, 1 << 20)?)
        .map_err(|err| err.to_string())?;
    let spec = window_for(&plan.source_window.sha256)?;
    let bounds = spec.bounds;
    let boot = bounds.bootstrap_slot;
    let end = bounds.end_inclusive;
    validate_plan(&plan, spec, &destination)?;
    require(
        unsafe { libc::geteuid() } == 1000,
        "epoch 266 requires isolated UID 1000",
    )?;
    let invocation = authenticate_service(&plan.producer_unit)?;
    let root = fs::symlink_metadata(&plan.run_root).map_err(|err| err.to_string())?;
    require(
        plan.run_root
            .canonicalize()
            .map_err(|err| err.to_string())?
            == plan.run_root
            && root.is_dir()
            && root.uid() == 1000
            && root.mode() & 0o077 == 0,
        "epoch 266 run root is not private",
    )?;
    let ledger_children = fs::read_dir(&destination)
        .map_err(|err| err.to_string())?
        .map(|item| item.map(|entry| entry.file_name()))
        .collect::<Result<Vec<_>, _>>()
        .map_err(|err| err.to_string())?;
    require(
        ledger_children == [std::ffi::OsString::from("compact-indexes")],
        "epoch 266 ledger must contain only the projected indexes",
    )?;
    sealed_bytes(
        &Evidence {
            path: fs::read_link("/proc/self/exe").map_err(|err| err.to_string())?,
            sha256: plan.node_sha256.clone(),
        },
        256 << 20,
    )?;
    validate_admission(&plan, spec)?;
    let scope = read_json(&plan.source_window)?;
    require(
        scope["bootstrap_slot"] == boot
            && scope["first_slot"] == bounds.replay_start
            && scope["last_slot"] == end
            && scope["original_epoch_root_still_required"] == true,
        "epoch 266 source window or root obligation differs",
    )?;
    if end == OVERLAP_115114663.bounds.end_inclusive {
        validate_115114663_retained_source(&scope)?;
    }
    let snapshot_digest = validate_snapshot(&plan, spec)?;
    validate_indexes(&destination, &shutdown)?;
    let terminal = read_prefix(&plan, spec, &shutdown)?;
    sealed_bytes(&plan.worker, 128 << 20)?;
    let genesis = sealed_bytes(&plan.genesis, 1 << 20)?;
    let execution = select_runtime_with_snapshot_warmup_for_invocation(
        bounds.replay_start,
        bounds.output_runtime_range(),
        true,
        true,
    )?;
    require(
        execution.backend == compatibility::RuntimeBackend::SolanaV1_8_11
            && configured_historical_worker_executable(execution.descriptor)? == plan.worker.path,
        "epoch 266 requires its exact qualified v1.8.11 worker",
    )?;
    require(
        available_bytes(&plan.run_root)? >= plan.minimum_free_bytes,
        "epoch 266 protected free space changed during input reread",
    )?;
    create_private_dir(&plan.run_root.join("output"))?;
    create_private_dir(&plan.run_root.join("receipts"))?;
    write_new(&destination.join("genesis.tar.bz2"), &genesis)?;
    let proof = VerifiedRestart {
        terminal,
        snapshot: plan.snapshot.path,
        snapshot_digest,
        spec,
        verified: AtomicBool::new(false),
    };
    let intermediate = spec.intermediate_accounts();
    let hashes = [
        (boot, spec.bootstrap_accounts),
        (end, spec.terminal_accounts),
    ]
    .into_iter()
    .chain(intermediate.iter().copied())
    .map(|(slot, hash)| {
        hash.parse::<Hash>()
            .map(|hash| (slot, BankHashExpectation::LegacyAccountsHash(hash)))
            .map_err(|err| err.to_string())
    })
    .collect::<Result<BTreeMap<_, _>, _>>()?;
    let verifier = Arc::new(SnapshotVerifier::new(hashes, Some(shutdown.clone())));
    let output = plan.run_root.join(format!(
        "output/epoch-266-slots-{}-{end}.jet",
        bounds.output_slot_start
    ));
    let replay = run_geyser_replay(
        EPOCH,
        true,
        &destination,
        &plan.run_root.join("scratch"),
        &ReplayBootstrap::SnapshotArchive(proof.snapshot.clone()),
        shutdown.clone(),
        cursor,
        tracker,
        Some(verifier.clone()),
        output.clone(),
        Some(bounds),
        None,
        None,
        None,
        None,
        None,
        None,
        false,
        Some(&proof),
        epoch223_qualification::TailMode::Disabled,
    )
    .await?
    .completed()?;
    require(
        !shutdown.load(Ordering::Relaxed) && proof.verified.load(Ordering::SeqCst),
        "epoch 266 replay interrupted or missed the actual native restart barrier",
    )?;
    verifier.finish()?;
    let terminal = &replay
        .historical_evidence
        .as_ref()
        .ok_or("epoch 266 replay completed without native terminal evidence")?
        .terminal;
    spec.verify_finalized_blockhash(&segment_checkpoint_summary(terminal).last_blockhash)?;
    let segment = publish_historical_segment_manifest(EPOCH, bounds, &output, &replay)?;
    require(
        segment.bootstrap_archive_sha256 == Some(snapshot_digest)
            && segment.terminal.slot == end
            && segment.terminal.accounts_hash == spec.terminal_accounts
            && segment.worker_executable_sha256 == sha(WORKER)?,
        "epoch 266 completed manifest differs from the verified scope",
    )?;
    checkpoint_matches(&proof.terminal, &segment.bootstrap)?;
    require_no_checksum(&output)?;
    let mut receipt = json!({
        "schema":"foundation-epoch266-private-window-result-v1", "epoch":EPOCH,
        "invocation_id":invocation, "plan":plan_evidence, "first_slot":bounds.output_slot_start, "last_slot":end,
        "archive":output, "archive_sha256":sha256_hex_string(&segment.archive_sha256),
        "predecessor_terminal":proof.terminal, "native_bootstrap":segment.bootstrap,
        "native_terminal":segment.terminal, "whole_prefix_reread":true,
        "actual_native_restart_verified":true, "canonical_terminal_verified":true,
        "original_epoch_root_still_required":true, "publication_authorized":false
    });
    if let [(slot, accounts_hash)] = intermediate {
        receipt["verified_intermediate_accounts_checkpoint"] =
            json!({"slot":slot,"accounts_hash":accounts_hash});
    } else if !intermediate.is_empty() {
        receipt["verified_intermediate_accounts_checkpoints"] = json!(
            intermediate
                .iter()
                .map(|(slot, accounts_hash)| json!({"slot":slot,"accounts_hash":accounts_hash}))
                .collect::<Vec<_>>()
        );
    }
    if intermediate.len() > 1 || spec.uses_115063169_custody() {
        receipt["verified_finalized_terminal_blockhash"] = json!(segment.terminal.last_blockhash);
    }
    write_new(
        &plan.run_root.join("receipts/window.json"),
        &serde_json::to_vec_pretty(&receipt).map_err(|err| err.to_string())?,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_bootstrap_extension_pins_both_intermediate_accounts_hashes_and_terminal() {
        let spec = window_for(EXTENSION_115008107.source_digest).unwrap();
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_008_107);
        assert_eq!(
            spec.intermediate_accounts(),
            &[
                (114_995_346, RETAINED_114995346.accounts_hash),
                (115_002_263, WINDOW_115002263.terminal_accounts),
            ]
        );
        assert_eq!(
            BRIDGE_115002263.intermediate_accounts(),
            &spec.intermediate_accounts()[..1]
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115008107_BLOCKHASH)
                .is_ok()
        );
        assert!(spec.verify_finalized_blockhash("unexpected").is_err());
        assert!(
            BRIDGE_115002263
                .verify_finalized_blockhash("legacy behavior")
                .is_ok()
        );
    }

    #[test]
    fn retained_bootstrap_carries_all_three_verified_accounts_checkpoints() {
        let spec = window_for(EXTENSION_115013869.source_digest).unwrap();
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_013_869);
        assert_eq!(spec.intermediate_accounts().len(), 3);
        assert_eq!(&spec.intermediate_accounts()[..2], EXTENSION_115008107.intermediate_accounts());
        assert_eq!(spec.intermediate_accounts()[2], (115_008_107, EXTENSION_115008107.terminal_accounts));
        assert!(spec.verify_finalized_blockhash(EXTENSION_115013869_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(EXTENSION_115008107_BLOCKHASH).is_err());
    }

    #[test]
    fn retained_bootstrap_carries_all_four_verified_accounts_checkpoints() {
        let spec = window_for(EXTENSION_115021104.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_021_104);
        assert_eq!(spec.intermediate_accounts().len(), 4);
        assert_eq!(
            &spec.intermediate_accounts()[..3],
            EXTENSION_115013869.intermediate_accounts()
        );
        assert_eq!(
            spec.intermediate_accounts()[3],
            (115_013_869, EXTENSION_115013869.terminal_accounts)
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115021104_BLOCKHASH)
                .is_ok()
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115013869_BLOCKHASH)
                .is_err()
        );
    }

    #[test]
    fn retained_bootstrap_carries_all_five_verified_accounts_checkpoints() {
        let spec = window_for(EXTENSION_115028054.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_028_054);
        assert_eq!(
            spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1,
            39_094
        );
        assert_eq!(spec.intermediate_accounts().len(), 5);
        assert_eq!(
            &spec.intermediate_accounts()[..4],
            EXTENSION_115021104.intermediate_accounts()
        );
        assert_eq!(
            spec.intermediate_accounts()[4],
            (115_021_104, EXTENSION_115021104.terminal_accounts)
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115028054_BLOCKHASH)
                .is_ok()
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115021104_BLOCKHASH)
                .is_err()
        );
    }

    #[test]
    fn retained_bootstrap_carries_all_six_verified_accounts_checkpoints() {
        let spec = window_for(EXTENSION_115034707.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_034_707);
        assert_eq!(
            spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1,
            45_747
        );
        assert_eq!(spec.intermediate_accounts().len(), 6);
        assert_eq!(
            &spec.intermediate_accounts()[..5],
            EXTENSION_115028054.intermediate_accounts()
        );
        assert_eq!(
            spec.intermediate_accounts()[5],
            (115_028_054, EXTENSION_115028054.terminal_accounts)
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115034707_BLOCKHASH)
                .is_ok()
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115028054_BLOCKHASH)
                .is_err()
        );
    }

    #[test]
    fn retained_bootstrap_checks_the_immediate_predecessor_before_the_new_terminal() {
        let spec = window_for(EXTENSION_115040225.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_040_225);
        assert_eq!(
            spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1,
            51_265
        );
        let (prev, earlier) = spec.intermediate_accounts().split_last().unwrap();
        assert_eq!(earlier, EXTENSION_115034707.intermediate_accounts());
        assert_eq!(*prev, (115_034_707, EXTENSION_115034707.terminal_accounts));
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115040225_BLOCKHASH)
                .is_ok()
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115034707_BLOCKHASH)
                .is_err()
        );
    }

    #[test]
    fn retained_266_window_through_115046201_requires_all_predecessor_checkpoints() {
        let spec = window_for(EXTENSION_115046201.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.replay_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_046_201);
        assert_eq!(
            spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1,
            57_241
        );
        let (prev, earlier) = spec.intermediate_accounts().split_last().unwrap();
        assert_eq!(earlier, EXTENSION_115040225.intermediate_accounts());
        assert_eq!(*prev, (115_040_225, EXTENSION_115040225.terminal_accounts));
        assert!(spec
            .verify_finalized_blockhash(EXTENSION_115046201_BLOCKHASH)
            .is_ok());
        assert!(spec
            .verify_finalized_blockhash(EXTENSION_115040225_BLOCKHASH)
            .is_err());
    }

    #[test]
    fn retained_266_window_through_115052244_requires_the_verified_115046201_checkpoint() {
        let spec = window_for(EXTENSION_115052244.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_052_244);
        assert_eq!(spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1, 63_284);
        let (latest, earlier) = spec.intermediate_accounts().split_last().unwrap();
        assert_eq!(earlier, EXTENSION_115046201.intermediate_accounts());
        assert_eq!(*latest, (115_046_201, EXTENSION_115046201.terminal_accounts));
        assert!(spec.verify_finalized_blockhash(EXTENSION_115052244_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(EXTENSION_115046201_BLOCKHASH).is_err());
    }

    #[test]
    fn retained_266_window_through_115057217_requires_the_verified_115052244_checkpoint() {
        let spec = window_for(EXTENSION_115057217.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_057_217);
        assert_eq!(spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1, 68_257);
        let (latest, earlier) = spec.intermediate_accounts().split_last().unwrap();
        assert_eq!(earlier, EXTENSION_115052244.intermediate_accounts());
        assert_eq!(*latest, (115_052_244, EXTENSION_115052244.terminal_accounts));
        assert!(spec.verify_finalized_blockhash(EXTENSION_115057217_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(EXTENSION_115052244_BLOCKHASH).is_err());
    }

    #[test]
    fn retained_266_window_through_115063169_requires_the_verified_115057217_checkpoint() {
        let spec = window_for(EXTENSION_115063169.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert_eq!(spec.custody_source_digest(), WINDOW_114995346.source_digest);
        assert_eq!(spec.bounds.bootstrap_slot, 114_988_960);
        assert_eq!(spec.bounds.output_slot_start, 114_988_961);
        assert_eq!(spec.bounds.end_inclusive, 115_063_169);
        assert_eq!(
            spec.bounds.end_inclusive - spec.bounds.output_slot_start + 1,
            74_209
        );
        let (latest, earlier) = spec.intermediate_accounts().split_last().unwrap();
        assert_eq!(earlier, EXTENSION_115057217.intermediate_accounts());
        assert_eq!(
            *latest,
            (115_057_217, EXTENSION_115057217.terminal_accounts)
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115063169_BLOCKHASH)
                .is_ok()
        );
        assert!(
            spec.verify_finalized_blockhash(EXTENSION_115057217_BLOCKHASH)
                .is_err()
        );
    }

    #[test]
    fn adjacent_266_window_starts_from_verified_115063169_and_requires_115069270() {
        let spec = window_for(ADJACENT_115069270.source_digest).unwrap();
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.replay_start, 115_063_170);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_069_270);
        assert_eq!(spec.predecessor.last, spec.bounds.bootstrap_slot);
        assert_eq!(spec.predecessor.accounts_hash, spec.bootstrap_accounts);
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert!(spec.intermediate_accounts().is_empty());
        assert!(spec.verify_finalized_blockhash(ADJACENT_115069270_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(EXTENSION_115063169_BLOCKHASH).is_err());
    }

    #[test]
    fn retained_266_overlap_reuses_115063169_custody_and_requires_the_prior_checkpoint() {
        let spec = window_for(OVERLAP_115075012.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert!(spec.uses_115063169_custody());
        assert_eq!(
            spec.custody.as_ref().unwrap().generation,
            "1641767226621553"
        );
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_075_012);
        assert_eq!(
            spec.intermediate_accounts(),
            &[(115_069_270, ADJACENT_115069270.terminal_accounts)]
        );
        assert!(
            spec.verify_finalized_blockhash(OVERLAP_115075012_BLOCKHASH)
                .is_ok()
        );
        assert!(
            spec.verify_finalized_blockhash(ADJACENT_115069270_BLOCKHASH)
                .is_err()
        );
    }

    #[test]
    fn retained_266_115080914_requires_both_verified_intermediate_checkpoints() {
        let spec = window_for(OVERLAP_115080914.source_digest).unwrap();
        assert!(sha(spec.source_digest).is_ok());
        assert!(spec.uses_115063169_custody());
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_080_914);
        assert_eq!(
            spec.intermediate_accounts(),
            &[(115_069_270, ADJACENT_115069270.terminal_accounts),
              (115_075_012, OVERLAP_115075012.terminal_accounts)],
        );
        assert!(spec.verify_finalized_blockhash(OVERLAP_115080914_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(OVERLAP_115075012_BLOCKHASH).is_err());
    }

    #[test]
    fn retained_266_115087500_pins_the_extended_checkpoint_chain() {
        let spec = &OVERLAP_115087500;
        assert!(spec.uses_115063169_custody());
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_087_500);
        assert_eq!(
            spec.intermediate_accounts(),
            &[
                (115_069_270, ADJACENT_115069270.terminal_accounts),
                (115_075_012, OVERLAP_115075012.terminal_accounts),
                (115_080_914, OVERLAP_115080914.terminal_accounts),
            ],
        );
        assert!(spec.verify_finalized_blockhash(OVERLAP_115087500_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(OVERLAP_115080914_BLOCKHASH).is_err());
        assert!(window_for("").is_err());
        if !spec.source_digest.is_empty() {
            assert!(sha(spec.source_digest).is_ok());
            assert_eq!(window_for(spec.source_digest).unwrap().bounds.end_inclusive, 115_087_500);
        }
    }

    #[test]
    fn retained_266_115093827_pins_the_extended_checkpoint_chain() {
        let spec = &OVERLAP_115093827;
        assert!(spec.uses_115063169_custody());
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_093_827);
        assert_eq!(
            spec.intermediate_accounts(),
            &[
                (115_069_270, ADJACENT_115069270.terminal_accounts),
                (115_075_012, OVERLAP_115075012.terminal_accounts),
                (115_080_914, OVERLAP_115080914.terminal_accounts),
                (115_087_500, OVERLAP_115087500.terminal_accounts),
            ],
        );
        assert!(spec.verify_finalized_blockhash(OVERLAP_115093827_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(OVERLAP_115087500_BLOCKHASH).is_err());
        assert!(window_for("").is_err());
        if !spec.source_digest.is_empty() {
            assert!(sha(spec.source_digest).is_ok());
            assert_eq!(window_for(spec.source_digest).unwrap().bounds.end_inclusive, 115_093_827);
        }
    }

    #[test]
    fn retained_266_115100605_pins_the_extended_checkpoint_chain() {
        let spec = &OVERLAP_115100605;
        assert!(spec.uses_115063169_custody());
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_100_605);
        assert_eq!(
            spec.intermediate_accounts(),
            &[
                (115_069_270, ADJACENT_115069270.terminal_accounts),
                (115_075_012, OVERLAP_115075012.terminal_accounts),
                (115_080_914, OVERLAP_115080914.terminal_accounts),
                (115_087_500, OVERLAP_115087500.terminal_accounts),
                (115_093_827, OVERLAP_115093827.terminal_accounts),
            ],
        );
        assert!(spec.verify_finalized_blockhash(OVERLAP_115100605_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(OVERLAP_115093827_BLOCKHASH).is_err());
        assert!(window_for("").is_err());
        if !spec.source_digest.is_empty() {
            assert!(sha(spec.source_digest).is_ok());
            assert_eq!(window_for(spec.source_digest).unwrap().bounds.end_inclusive, 115_100_605);
        }
    }

    #[test]
    fn retained_266_115107409_pins_all_six_intermediate_checkpoints() {
        let spec = &OVERLAP_115107409;
        assert!(spec.uses_115063169_custody());
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_107_409);
        assert_eq!(
            spec.intermediate_accounts(),
            &[
                (115_069_270, ADJACENT_115069270.terminal_accounts),
                (115_075_012, OVERLAP_115075012.terminal_accounts),
                (115_080_914, OVERLAP_115080914.terminal_accounts),
                (115_087_500, OVERLAP_115087500.terminal_accounts),
                (115_093_827, OVERLAP_115093827.terminal_accounts),
                (115_100_605, OVERLAP_115100605.terminal_accounts),
            ],
        );
        assert!(spec.verify_finalized_blockhash(OVERLAP_115107409_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(OVERLAP_115100605_BLOCKHASH).is_err());
        if !spec.source_digest.is_empty() {
            assert!(sha(spec.source_digest).is_ok());
            assert_eq!(window_for(spec.source_digest).unwrap().bounds.end_inclusive, 115_107_409);
        }
    }

    #[test]
    fn retained_266_115114663_reuses_the_original_bootstrap_and_pins_seven_banks() {
        let spec = &OVERLAP_115114663;
        assert!(spec.uses_115063169_custody());
        assert_eq!(spec.bounds.bootstrap_slot, 115_063_169);
        assert_eq!(spec.bounds.output_slot_start, 115_063_170);
        assert_eq!(spec.bounds.end_inclusive, 115_114_663);
        assert_eq!(spec.custody.as_ref().unwrap().generation, "1641767226621553");
        assert_eq!(spec.intermediate_accounts(), &RETAINED_115063169_CHECKPOINTS);
        assert!(spec.verify_finalized_blockhash(OVERLAP_115114663_BLOCKHASH).is_ok());
        assert!(spec.verify_finalized_blockhash(OVERLAP_115107409_BLOCKHASH).is_err());
        if let Some(path) = std::env::var_os("JETSTREAMER_EPOCH266_115114663_SOURCE_FIXTURE") {
            let mut source: Value = serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
            assert!(validate_115114663_retained_source(&source).is_ok());
            source["strict_overlap_completion"] = Value::Null;
            assert!(validate_115114663_retained_source(&source).is_err());
        }
    }

    #[test]
    fn exact_window_requires_both_bootstrap_and_native_terminal() {
        assert!(validate_cli((266, 266), Some(true), 1, true, false).is_ok());
        assert!(validate_cli((266, 267), Some(true), 1, true, false).is_err());
        assert!(validate_cli((266, 266), Some(true), 1, true, true).is_err());
        let native = historical::HistoricalCheckpoint {
            slot: BOOT,
            bank_hash: [42; 32],
            accounts_hash: [43; 32],
            last_blockhash: [44; 32],
            capitalization: 512_823_354_377_505_714,
            transaction_count: 49_794_308_850,
            tick_height: 7_355_500_672,
            slot_complete: true,
            writes: vec![],
            next_write_version: 187_154_775_110,
        };
        let mut predecessor = segment_checkpoint_summary(&(&native).try_into().unwrap());
        predecessor.next_write_version = 187_154_774_783;
        predecessor.write_count = 1616;
        let proof = VerifiedRestart {
            terminal: predecessor,
            snapshot: "/tmp/snapshot.tar.zst".into(),
            snapshot_digest: sha(SNAPSHOT).unwrap(),
            spec: &FIRST_WINDOW,
            verified: AtomicBool::new(false),
        };
        let archive = ReplayBootstrap::SnapshotArchive(proof.snapshot.clone());
        assert!(
            proof
                .validate_invocation(EPOCH, &archive, Some(WINDOW), false, false, false)
                .is_ok()
        );
        assert!(
            proof
                .validate_invocation(
                    EPOCH,
                    &archive,
                    Some(QualificationPlan {
                        end_inclusive: END - 1,
                        ..WINDOW
                    }),
                    false,
                    false,
                    false
                )
                .is_err()
        );
        let successor = VerifiedRestart {
            terminal: proof.terminal.clone(),
            snapshot: proof.snapshot.clone(),
            snapshot_digest: [3; 32],
            spec: window_for(SUCCESSOR_WINDOW.source_digest).unwrap(),
            verified: AtomicBool::new(false),
        };
        assert!(
            successor
                .validate_invocation(
                    EPOCH,
                    &archive,
                    Some(SUCCESSOR_WINDOW.bounds),
                    false,
                    false,
                    false
                )
                .is_ok()
        );
        assert!(
            successor
                .validate_invocation(EPOCH, &archive, Some(WINDOW), false, false, false)
                .is_err()
        );
        assert_eq!(successor.snapshot_sha256(), [3; 32]);
        let following = VerifiedRestart {
            terminal: successor.terminal,
            snapshot: successor.snapshot,
            snapshot_digest: [4; 32],
            spec: window_for(FOLLOWING_WINDOW.source_digest).unwrap(),
            verified: AtomicBool::new(false),
        };
        let archive = ReplayBootstrap::SnapshotArchive(following.snapshot.clone());
        assert!(
            following
                .validate_invocation(
                    EPOCH,
                    &archive,
                    Some(FOLLOWING_WINDOW.bounds),
                    false,
                    false,
                    false
                )
                .is_ok()
        );
        assert!(
            following
                .validate_invocation(
                    EPOCH,
                    &archive,
                    Some(SUCCESSOR_WINDOW.bounds),
                    false,
                    false,
                    false
                )
                .is_err()
        );
        assert!(matches!(
            following.restored_verification().unwrap(),
            historical_replay::RestoredCheckpointTrust::LocalBootstrapWithCanonicalTerminal(
                114_949_777
            )
        ));
        let next = window_for(NEXT_HOURLY_WINDOW.source_digest).unwrap();
        assert_eq!(
            next.bounds.replay_start,
            FOLLOWING_WINDOW.bounds.end_inclusive + 1
        );
        assert_eq!(next.bounds.replay_start, next.predecessor.last + 1);
        assert_eq!(
            next.bounds.end_inclusive - next.bounds.replay_start + 1,
            5476
        );
        assert_eq!(next.bootstrap_accounts, FOLLOWING_WINDOW.terminal_accounts);
        let following = window_for(WINDOW_114961313.source_digest).unwrap();
        assert_eq!(following.bounds.bootstrap_slot, next.bounds.end_inclusive);
        assert_eq!(
            following.bounds.replay_start,
            following.predecessor.last + 1
        );
        assert_eq!(
            following.bounds.end_inclusive - following.bounds.replay_start + 1,
            6060
        );
        assert_eq!(following.bootstrap_accounts, next.terminal_accounts);
        let mut first = SEAM + 1;
        for (ancestor, _, _) in RETAINED_ANCESTORS {
            assert_eq!(ancestor.first, first);
            first = ancestor.last + 1;
        }
        let next = window_for(WINDOW_114966869.source_digest).unwrap();
        assert_eq!(next.bounds.bootstrap_slot, following.bounds.end_inclusive);
        assert_eq!(next.bounds.replay_start, next.predecessor.last + 1);
        assert_eq!(
            next.bounds.end_inclusive - next.bounds.replay_start + 1,
            5_556
        );
        assert_eq!(next.bootstrap_accounts, following.terminal_accounts);
        let successor = window_for(WINDOW_114971743.source_digest).unwrap();
        assert_eq!(successor.bounds.end_inclusive + 1, RETAINED_114977106.first);
        assert_eq!(successor.predecessor.first, next.bounds.replay_start);
        assert_eq!(successor.bounds.bootstrap_slot, next.bounds.end_inclusive);
        assert_eq!(
            successor.bounds.replay_start,
            successor.predecessor.last + 1
        );
        assert_eq!(
            successor.bounds.end_inclusive - successor.bounds.replay_start + 1,
            4_874
        );
        assert_eq!(successor.bootstrap_accounts, next.terminal_accounts);
        let next = window_for(WINDOW_114977106.source_digest).unwrap();
        assert_eq!(next.bounds.replay_start, RETAINED_114977106.first);
        assert_eq!(next.predecessor.first, successor.bounds.replay_start);
        assert_eq!(next.bounds.bootstrap_slot, successor.bounds.end_inclusive);
        assert_eq!(next.bounds.replay_start, next.predecessor.last + 1);
        assert_eq!(
            next.bounds.end_inclusive - next.bounds.replay_start + 1,
            5_363
        );
        assert_eq!(next.bootstrap_accounts, successor.terminal_accounts);
        let successor = window_for(WINDOW_114982600.source_digest).unwrap();
        assert_eq!(successor.predecessor.first, next.bounds.replay_start);
        assert_eq!(successor.bounds.bootstrap_slot, next.bounds.end_inclusive);
        assert_eq!(
            successor.bounds.replay_start,
            successor.predecessor.last + 1
        );
        assert_eq!(
            successor.bounds.end_inclusive - successor.bounds.replay_start + 1,
            5_494
        );
        assert_eq!(successor.bootstrap_accounts, next.terminal_accounts);
        let next = window_for(WINDOW_114988960.source_digest).unwrap();
        assert_eq!(next.predecessor.first, successor.bounds.replay_start);
        assert_eq!(next.bounds.bootstrap_slot, successor.bounds.end_inclusive);
        assert_eq!(next.bounds.replay_start, next.bounds.bootstrap_slot + 1);
        assert_eq!(
            next.bounds.end_inclusive - next.bounds.replay_start + 1,
            6_360
        );
        assert_eq!(next.bootstrap_accounts, successor.terminal_accounts);
        let successor = window_for(WINDOW_114995346.source_digest).unwrap();
        assert_eq!(successor.bounds.replay_start, first);
        assert_eq!(successor.predecessor.first, next.bounds.replay_start);
        assert_eq!(successor.bounds.bootstrap_slot, next.bounds.end_inclusive);
        assert_eq!(successor.bounds.replay_start, next.bounds.end_inclusive + 1);
        assert_eq!(
            successor.bounds.end_inclusive - successor.bounds.replay_start + 1,
            6_386
        );
        assert_eq!(successor.bootstrap_accounts, next.terminal_accounts);
        let next = window_for(WINDOW_115002263.source_digest).unwrap();
        assert_eq!(next.predecessor.first, successor.bounds.replay_start);
        assert_eq!(next.bounds.bootstrap_slot, successor.bounds.end_inclusive);
        assert_eq!(next.bounds.replay_start, next.bounds.bootstrap_slot + 1);
        assert_eq!(
            next.bounds.end_inclusive - next.bounds.replay_start + 1,
            6_917
        );
        assert_eq!(next.bootstrap_accounts, successor.terminal_accounts);
        let bridge = window_for(BRIDGE_115002263.source_digest).unwrap();
        assert_eq!(
            bridge.bounds.bootstrap_slot,
            successor.bounds.bootstrap_slot
        );
        assert_eq!(
            bridge.bounds.output_slot_start,
            successor.bounds.output_slot_start
        );
        assert_eq!(bridge.bounds.end_inclusive, next.bounds.end_inclusive);
        assert_eq!(bridge.terminal_accounts, next.terminal_accounts);
        assert_eq!(
            bridge.bounds.end_inclusive - bridge.bounds.replay_start + 1,
            13_303
        );
        assert!(window_for(&"0".repeat(64)).is_err());
        assert!(!proof.covers_trusted_root(EPOCH, BOOT, BOOT + 1, END));
        assert!(matches!(
            proof.restored_verification().unwrap(),
            historical_replay::RestoredCheckpointTrust::LocalBootstrapWithCanonicalTerminal(END)
        ));
        let mut different = native.clone();
        different.bank_hash[0] ^= 1;
        let worker = sha(WORKER).unwrap();
        assert!(
            proof
                .verify_native_checkpoint(&different, worker, native.next_write_version, 64)
                .is_err()
        );
        assert!(!proof.verified.load(Ordering::SeqCst));
        assert!(
            proof
                .verify_native_checkpoint(&native, worker, native.next_write_version, 64)
                .is_ok()
        );
        assert!(
            proof
                .verify_native_checkpoint(&native, worker, native.next_write_version, 64)
                .is_err()
        );
    }
}
