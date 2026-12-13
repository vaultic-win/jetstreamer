//! Compare the complete predecessor prefix with the guarded retained-bootstrap replay.
use super::*;
use retained_prefix::{Prefix, require_pid1_success};
mod retained98249569;
pub(super) use retained98249569::compare as compare_98249569;
mod retained98257605;
pub(super) use retained98257605::compare as compare_98257605;
mod retained98265248;
pub(super) use retained98265248::compare as compare_98265248;
mod retained98265248_v7;
pub(super) use retained98265248_v7::compare as compare_98265248_v7;

const EPOCH: u64 = 227;
const FIRST: u64 = 98_064_000;
const PREDECESSOR_LAST: u64 = 98_095_759;
const SUCCESSOR_LAST: u64 = 98_103_492;
const ANCHOR: &str = "FwjV7At7SUUpNynvxka4otenHTc9jKY91z8pLdeuv5Z1";
const PREDECESSOR_BLOCK: &str = "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ";
const SUCCESSOR_BLOCK: &str = "7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT";
const SUCCESSOR_ACCOUNTS: &str = "BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB";
const PRIOR_INVOCATION: &str = "92b8bd7835be4dcbbb37211dc8b57597";
const VERIFY: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-private-verification-v1/verification.json";
const PRIOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1/output/epoch-227-through-98095759.jet";
const BOUNDARY_DIAGNOSTIC: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-98064000-boundary-diagnosis-v1/completion.json",
    "33bc6ac6730debce17abbbd17f0fb115fb6b1c1d23b275c7b2f363c100e45355",
);
const BOUNDARY_VERSIONS: [u64; 2] = [crate::boundary::EPOCH_227_FIRST_WRITE, 111_563_831_265];

struct Successor {
    state: &'static str,
    archive: &'static str,
    unit: &'static str,
    launch_schema: &'static str,
    result_schema: &'static str,
    profile_digest: &'static str,
}

const ORIGINAL: Successor = Successor {
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-production-v1",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1/output/epoch-227-through-98103492.jet",
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-v1.service",
    launch_schema: "foundation-epoch227-checkpoint-98103492-launch-v1",
    result_schema: "foundation-epoch227-98103492-retained-overlap-v1",
    profile_digest: "dc9cf4b3d5b8ed6d3eb0596a08f2fbb2dab94f18f681bf9741fd3449d34b1fe0",
};

const REPAIR: Successor = Successor {
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-production-v1",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-repair-v1/output/epoch-227-through-98103492.jet",
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-repair-v1.service",
    launch_schema: "foundation-epoch227-checkpoint-98103492-repair-launch-v1",
    result_schema: "foundation-epoch227-98103492-repair-retained-overlap-v1",
    profile_digest: "4b32c1bf882898da43a73d76e76edecf3cf3a2dd5df451f5e266a675cfa49175",
};

const PREFIX: Prefix = Prefix {
    epoch: EPOCH,
    first: FIRST,
    last: PREDECESSOR_LAST,
    anchor: ANCHOR,
    blockhash: PREDECESSOR_BLOCK,
    archive_cap: 12 << 30,
};

pub(super) fn compare(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&ORIGINAL, prior_sha, successor_sha, false)
}

pub(super) fn compare_repair(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&REPAIR, prior_sha, successor_sha, false)
}

pub(super) fn compare_repair_boundary(prior_sha: &str, successor_sha: &str) -> Result<Value> {
    compare_successor(&REPAIR, prior_sha, successor_sha, true)
}

struct RetainedCheckpoint {
    last: u64,
    unit: &'static str,
    invocation: &'static str,
    archive: &'static str,
    state: &'static str,
    launch_sha: &'static str,
    accounts: &'static str,
    blockhash: &'static str,
    archive_cap: u64,
    prior_last: u64,
    prior_blockhash: &'static str,
    prior_archive: &'static str,
    prior_schema: &'static str,
    prior_invocation: &'static str,
    prior_verification: (&'static str, &'static str),
    comparison_label: &'static str,
}

const RETAINED_98111185: RetainedCheckpoint = RetainedCheckpoint {
    last: 98_111_185,
    unit: "horizon-qualify-227-v1625-checkpoint-98111185-v1.service",
    invocation: "6cb53bb58a0449b2812ada8709d25689",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98111185-v1/output/epoch-227-through-98111185.jet",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98111185-production-v1",
    launch_sha: "c509c23e22f09e1afd1e572600b2982abb36849306c49c115f3904857276ddfd",
    accounts: "9xe79aZqFEQHSMhPH6AGjxoPzmmCBvRPCmJ8vWUqKdhV",
    blockhash: "6AWbGaBSDZngx78WNTxakdPvZyz66CJbt2CxtjkAGxNz",
    archive_cap: 16 << 30,
    prior_last: SUCCESSOR_LAST,
    prior_blockhash: SUCCESSOR_BLOCK,
    prior_archive: REPAIR.archive,
    prior_schema: "foundation-epoch227-98103492-repair-private-full-and-overlap-v1",
    prior_invocation: "488789e733f24e8483d59219a5a49d9a",
    prior_verification: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-private-verification-v1/verification.json",
        "f8afd97bc29ab189d7d8573afe66e314857cbe6b467141570cf0cb64e51061c5",
    ),
    comparison_label: "epoch 227 repaired checkpoint through 98103492",
};

const RETAINED_98118328: RetainedCheckpoint = RetainedCheckpoint {
    last: 98_118_328,
    unit: "horizon-qualify-227-v1625-checkpoint-98118328-v1.service",
    invocation: "f8987a38156a4d6d9401e47e88b8759c",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98118328-v1/output/epoch-227-through-98118328.jet",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98118328-production-v1",
    launch_sha: "b4588c5995712d08ef1308e6582253c4cc7e9e1c26a0576770b9f995df2f4137",
    accounts: "9XbkdN33j5DFHWZjLXw1uDQkh6fxHAgMdfsL3Mc7X6sh",
    blockhash: "7LA8VSJbkSdM7UPNL4W2e8LovzXZxxmdeEahocwUsHjK",
    archive_cap: 20 << 30,
    prior_last: RETAINED_98111185.last,
    prior_blockhash: RETAINED_98111185.blockhash,
    prior_archive: RETAINED_98111185.archive,
    prior_schema: "foundation-epoch227-98111185-private-full-and-overlap-v1",
    prior_invocation: RETAINED_98111185.invocation,
    prior_verification: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v2/verification.json",
        "ca3b306e703a25254bb6d102af3ed7a2f850ce6cf831e152b36d625f05bdec0e",
    ),
    comparison_label: "epoch 227 retained checkpoint through 98111185",
};

pub(super) fn compare_98111185(terminal_sha: &str) -> Result<Value> {
    compare_retained(&RETAINED_98111185, terminal_sha)
}

pub(super) fn compare_98118328(terminal_sha: &str) -> Result<Value> {
    compare_retained(&RETAINED_98118328, terminal_sha)
}

const RETAINED_98125998: RetainedCheckpoint = RetainedCheckpoint {
    last: 98_125_998,
    unit: "horizon-qualify-227-v1625-checkpoint-98125998-v1.service",
    invocation: "19c5b5ddc16541c1b3fc8da1696b880b",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98125998-v1/output/epoch-227-through-98125998.jet",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98125998-production-v1",
    launch_sha: "e59aa6ec6c34901bfb5cc236d03d4aca7bd1c524775cb7ed8bbcca8d7c5c7b4d",
    accounts: "3tts4nryVCV8MQbmVcJbgyGyJtGENeX4MtATaunDJG6q",
    blockhash: "9CZypmwoMpuxQCM3z3bQHSnGparSs4dKBW1BHykcjxD3",
    archive_cap: 24 << 30,
    prior_last: RETAINED_98118328.last,
    prior_blockhash: RETAINED_98118328.blockhash,
    prior_archive: RETAINED_98118328.archive,
    prior_schema: "foundation-epoch227-98118328-private-full-and-overlap-v1",
    prior_invocation: RETAINED_98118328.invocation,
    prior_verification: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98118328-private-verification-v1/verification.json",
        "d767c9a99b7d60f48334666abb2f45d7a4175031d6f5772b8fd4a62945236250",
    ),
    comparison_label: "epoch 227 retained checkpoint through 98118328",
};

pub(super) fn compare_98125998(terminal_sha: &str) -> Result<Value> {
    compare_retained(&RETAINED_98125998, terminal_sha)
}

const RETAINED_98133478: RetainedCheckpoint = RetainedCheckpoint {
    last: 98_133_478,
    unit: "horizon-qualify-227-v1625-checkpoint-98133478-v1.service",
    invocation: "de452402afdc45b59461c80bdff4cb6e",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98133478-v1/output/epoch-227-through-98133478.jet",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98133478-production-v1",
    launch_sha: "1e46da8aec70729071c69392ff15aef64ece265ba5edc0610452b8c3005f086e",
    accounts: "3dKNe3J9L62WvNP5n99p1iUF4XYusHX14iNEkg7SMEKw",
    blockhash: "8CdRdVgEThoGb1krwjumGrKbBCu6N9MnK2DrWCju4F6E",
    archive_cap: 28 << 30,
    prior_last: RETAINED_98125998.last,
    prior_blockhash: RETAINED_98125998.blockhash,
    prior_archive: RETAINED_98125998.archive,
    prior_schema: "foundation-epoch227-98125998-private-full-and-overlap-v1",
    prior_invocation: RETAINED_98125998.invocation,
    prior_verification: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98125998-private-verification-v1/verification.json",
        "4d000707470c6cbcf771e21517bd56d2036f4e14e8b077fee0d135a9f7d383ac",
    ),
    comparison_label: "epoch 227 retained checkpoint through 98125998",
};

pub(super) fn compare_98133478(terminal_sha: &str) -> Result<Value> {
    compare_retained(&RETAINED_98133478, terminal_sha)
}

const RETAINED_98140845: RetainedCheckpoint = RetainedCheckpoint {
    last: 98_140_845,
    unit: "horizon-qualify-227-v1625-checkpoint-98140845-v1.service",
    invocation: "ce27572689594238b42b47d2cc5cef69",
    archive: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98140845-v1/output/epoch-227-through-98140845.jet",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98140845-production-v1",
    launch_sha: "c1313fe6a426af1076a49da7a053446c46fd23ed51b6359a9594e6342ab6d123",
    accounts: "5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH",
    blockhash: "7bvf5y6jqGRc2XPpUA2CjcLjuZpw9TzzByxoZTh3Ghdi",
    archive_cap: 32 << 30,
    prior_last: RETAINED_98133478.last,
    prior_blockhash: RETAINED_98133478.blockhash,
    prior_archive: RETAINED_98133478.archive,
    prior_schema: "foundation-epoch227-98133478-private-full-and-overlap-v1",
    prior_invocation: RETAINED_98133478.invocation,
    prior_verification: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98133478-private-verification-v1/verification.json",
        "8509bbae88ddddc14911222870b4e4c5cbd9ca840f825da4a08b556eb6645fde",
    ),
    comparison_label: "epoch 227 retained checkpoint through 98133478",
};

pub(super) fn compare_98140845(terminal_sha: &str) -> Result<Value> {
    compare_retained(&RETAINED_98140845, terminal_sha)
}

struct FullOverlap227 {
    last: u64,
    blockhash: &'static str,
    accounts_hash: &'static str,
    invocation: &'static str,
    launch_sha: &'static str,
    blocks: u64,
    cap: u64,
    prior_last: u64,
    prior_hash: &'static str,
    prior_invocation: &'static str,
    prior_terminal_sha: &'static str,
    prior_proof_sha: &'static str,
    prior_blocks: u64,
    adjacent_snapshot_layout: bool,
    prior_retained: bool,
}

pub(super) fn compare_98193743(terminal_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_full_overlap227(&FullOverlap227 {
        last: 98_193_743,
        blockhash: "7whYRyrqF1SdvU5F4gGbKqw6ocPiG8ZTdwgoYM5D7wRQ",
        accounts_hash: "2mWsk6GaQiwa1uMd15hMJo4XMZ15JNkV9j8w3gZ7dd8v",
        invocation: "664f64098bf44b96bf5c300bb5b67413",
        launch_sha: "3452f069870b4cff285ebc0e5c5bec7476d79786da9a4d7bd9c7e49c8e709a65",
        blocks: 34_800,
        cap: 12 << 30,
        prior_last: 98_186_081,
        prior_hash: "BBm6d8qvQ8BobBRhwbfTov6eVakF3aYPxY365AeQycr7",
        prior_invocation: "4a82c7779f044ae98be711f88f99d547",
        prior_terminal_sha: "2ed00f867e1e7af0cba550dbd68dff1876d22f8e7cefc803eabd6be05d3c3016",
        prior_proof_sha: "1832d5b1e9bcf61dd718130ce362f7484628d1c98ea26266b699c32c35f3783d",
        prior_blocks: 27_600,
        adjacent_snapshot_layout: false,
        prior_retained: false,
    }, terminal_sha, verification_sha)
}

pub(super) fn compare_98201772(terminal_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_full_overlap227(&FullOverlap227 {
        last: 98_201_772,
        blockhash: "GnLycogaJQF7mbXdBo6EEnu1f9CtnhYa1gFh2birtfSH",
        accounts_hash: "4T75rrrnH2La2jZVAvQuESV9WqLvphYCnAGVpS34FsM2",
        invocation: "1a8fdab87b674db38de1b2d253511154",
        launch_sha: "828bb49ff592178dcd4f0db75420da2c345870d4f8686c55635e7b19d579eff1",
        blocks: 42_400,
        cap: 16 << 30,
        prior_last: 98_193_743,
        prior_hash: "7whYRyrqF1SdvU5F4gGbKqw6ocPiG8ZTdwgoYM5D7wRQ",
        prior_invocation: "664f64098bf44b96bf5c300bb5b67413",
        prior_terminal_sha: "545713438bb92e39df3ed5f0af1785d738a62fbd6af0511d17ecaec26eadb70a",
        prior_proof_sha: "e2a3953a0c92b17647ba3af8a7506fa0e99898a9635161b0cff354a045c2ac6a",
        prior_blocks: 34_800,
        adjacent_snapshot_layout: false,
        prior_retained: false,
    }, terminal_sha, verification_sha)
}

pub(super) fn compare_98209556(terminal_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_full_overlap227(&FullOverlap227 {
        last: 98_209_556,
        blockhash: "BQP6HGzHpXbTraah2hEqsraRVZbwoWBBjEDyN9upTWY2",
        accounts_hash: "BZ9RjNr5F4UWUdwNxyvAtKMsiSt4E6Rn2h8A7ho32s16",
        invocation: "fbc86692d15c44fe8c374b9ddb1de747",
        launch_sha: "edc8262c9de8bbdbe87af250d193d51552bb160bcadfe20a4a5812caa62e01ef",
        blocks: 49_600,
        cap: 18 << 30,
        prior_last: 98_201_772,
        prior_hash: "GnLycogaJQF7mbXdBo6EEnu1f9CtnhYa1gFh2birtfSH",
        prior_invocation: "1a8fdab87b674db38de1b2d253511154",
        prior_terminal_sha: "1376a9b3240ee0439df1c0f0371de45899924cda31d4cda7c5cbe6c3cfc8a4a5",
        prior_proof_sha: "049d54033a63e480892057460f55cd0b8baf6548d018999330826607410effc2",
        prior_blocks: 42_400,
        adjacent_snapshot_layout: false,
        prior_retained: false,
    }, terminal_sha, verification_sha)
}

pub(super) fn compare_98233224(terminal_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_full_overlap227(&FullOverlap227 {
        last: 98_233_224,
        blockhash: "AhZdV3aaCZAtWjjpNM3GEy3EmMjkfzSYHR35rPewrfXB",
        accounts_hash: "B7eSQFEBXvV4nFWLG3jGo4413P4BKayVjiRxz1Xd5tnc",
        invocation: "f8d008845b574f0ca4c0bfd2f296273c",
        launch_sha: "509e4a7af01b0b207b71a5a4057e99da49ce2e4c0c3165520e3c07a31acacd79",
        blocks: 14_800,
        cap: 5 << 30,
        prior_last: 98_225_281,
        prior_hash: "88zJQRufYCP1NV2hDmKRqT63SqDobR9GTNuqhz4dKZw3",
        prior_invocation: "e792da87314f4f1288c3c83a9fa81fd7",
        prior_terminal_sha: "d354432e27d381569a9a66ad27d706e4104672ab0ce989b82f56ac06a593a930",
        prior_proof_sha: "c7c075ceb6439da23122cb76ea2b98ca4e77cc5f8eef7c5a3bdacee74197f8ae",
        prior_blocks: 7_300,
        adjacent_snapshot_layout: true,
        prior_retained: false,
    }, terminal_sha, verification_sha)
}

const RETAINED_98241655: FullOverlap227 = FullOverlap227 {
    last: 98_241_655,
    blockhash: "HJfPTKk9VGiecEovDuhY7KQ9HjwHKyLy2thwyWTMmzk7",
    accounts_hash: "13vB72uCUtzSN123HA2EGt9foP3Y8hMfd7YtUxL2bQuB",
    invocation: "a4071d4c9d0a4058909efd97c773ad4c",
    launch_sha: "a399d73cc64ab5b2f4f89d5719e3ed5ec64a48131178b608fba5f11f233bf71e",
    blocks: 22_800,
    cap: 10 << 30,
    prior_last: 98_233_224,
    prior_hash: "AhZdV3aaCZAtWjjpNM3GEy3EmMjkfzSYHR35rPewrfXB",
    prior_invocation: "f8d008845b574f0ca4c0bfd2f296273c",
    prior_terminal_sha: "9bcc4e7c2e03a21b0f1b5bf8d84c945a5613477945728ade58f1f5d1af9b1777",
    prior_proof_sha: "9defe9e054cab83ea6f11f8d50c6a7ffa348b6465481feaf1b81ddf37249a3eb",
    prior_blocks: 14_800,
    adjacent_snapshot_layout: true,
    prior_retained: true,
};

pub(super) fn compare_98241655(terminal_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_full_overlap227(&RETAINED_98241655, terminal_sha, verification_sha)
}

fn predecessor_paths(scope: &FullOverlap227, first: u64) -> (String, String) {
    let last = scope.prior_last;
    let (prefix, suffix) = if scope.prior_retained { ("retained-", "-retained") } else { ("", "") };
    let state = format!("/var/lib/jetstreamer/horizon227-checkpoint-{last}{suffix}-production-v1");
    let basename = if scope.adjacent_snapshot_layout && !scope.prior_retained {
        format!("epoch-227-slots-{first}-{last}.jet")
    } else {
        format!("epoch-227-through-{last}.jet")
    };
    let archive = format!("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{prefix}{last}-v1/output/{basename}");
    (state, archive)
}

fn compare_full_overlap227(
    scope: &FullOverlap227,
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    terminal::require_root()?;
    let last = scope.last;
    let prior_last = scope.prior_last;
    let (first, anchor, retained, state_suffix) = if scope.adjacent_snapshot_layout {
        (98_217_356, "94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F", "retained-", "-retained")
    } else {
        (98_155_904, "CxG5PttMyQBJHUMsPDuqAFPZMDt8i7g7EHtHFZ1StrEQ", "", "")
    };
    let unit = format!("horizon-qualify-227-v1625-checkpoint-{retained}{last}-v1.service");
    let state = format!("/var/lib/jetstreamer/horizon227-checkpoint-{last}{state_suffix}-production-v1");
    let archive = format!("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{retained}{last}-v1/output/epoch-227-through-{last}.jet");
    let (prior_state, prior_archive) = predecessor_paths(scope, first);
    let terminal_path = format!("{state}/terminal.json");
    let verification_path = format!("{state}/verification-run-v1/completion.json");
    let launch_path = format!("{state}/launch.json");
    let previous_terminal_path = format!("{prior_state}/terminal.json");
    let previous_verification_path = format!("{prior_state}/verification-run-v1/completion.json");
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, scope.launch_sha)?;
    let previous = bound_json(&previous_terminal_path, scope.prior_terminal_sha)?;
    let current_proof = bound_json(&verification_path, verification_sha)?;
    let prior_proof = bound_json(&previous_verification_path, scope.prior_proof_sha)?;
    ensure!(
        launch["invocation_id"] == scope.invocation
            && launch["unit"] == unit
            && launch["publication_authorized"] == false
            && terminal["schema"] == format!("foundation-epoch227-checkpoint-{last}-terminal-v1")
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == unit
            && terminal["invocation_id"] == scope.invocation
            && terminal["launch"] == json!({"path":launch_path,"sha256":scope.launch_sha})
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["exit_status"] == 0
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["terminal_accounts_hash"] == scope.accounts_hash
            && terminal["terminal_blockhash"] == scope.blockhash
            && terminal["publication_authorized"] == false,
        "epoch 227 slot {last} lacks its successful drained checkpoint",
    );
    require_pid1_success(
        &terminal["pid1"],
        &format!("{state}/pid1.jsonl"),
        &unit,
        scope.invocation,
    )?;
    ensure!(
        previous["invocation_id"] == scope.prior_invocation
            && previous["terminal_blockhash"] == scope.prior_hash
            && previous["producer_drained"] == true
            && previous["guard_drained"] == true
            && previous["terminal_checkpoint_verified"] == true
            && previous["exit_status"] == 0
            && previous["publication_authorized"] == false,
        "epoch 227 slot {prior_last} lacks its retained terminal",
    );
    for (proof, path, digest, replay, recorded, blocks, hash, archive) in [
        (
            &prior_proof,
            previous_terminal_path.as_str(),
            scope.prior_terminal_sha,
            scope.prior_invocation,
            prior_last - first + 1,
            scope.prior_blocks,
            scope.prior_hash,
            &previous["private_output"],
        ),
        (
            &current_proof,
            terminal_path.as_str(),
            terminal_sha,
            scope.invocation,
            last - first + 1,
            scope.blocks,
            scope.blockhash,
            &terminal["private_output"],
        ),
    ] {
        ensure!(
            proof["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
                && proof["epoch"] == EPOCH
                && proof["producer_invocation"] == replay
                && proof["terminal"] == json!({"path":path,"sha256":digest})
                && proof["full_poh_verified"] == true
                && proof["verified"] == true
                && proof["positions"] == recorded
                && proof["blocks"] == blocks
                && proof["terminal_blockhash"] == hash
                && proof["archive"]["path"] == archive["path"]
                && proof["archive"]["sha256"] == archive["sha256"]
                && proof["publication_authorized"] == false,
            "epoch 227 retained overlap requires both exact full PoH receipts",
        );
    }
    let prefix = Prefix {
        epoch: EPOCH,
        first,
        last: prior_last,
        anchor,
        blockhash: scope.prior_hash,
        archive_cap: scope.cap,
    };
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let old =
            scope.spawn(|| prefix.capture(&prior_archive, &previous["private_output"], prior_last));
        let new = prefix.capture(&archive, &terminal["private_output"], last);
        let old = old
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 227 predecessor capture panicked"))??;
        Ok((old, new?))
    })?;
    ensure!(
        old.versions.first_raw == new.versions.first_raw
            && old.versions.next_raw == new.versions.next_raw,
        "epoch 227 retained write-version boundaries differ",
    );
    let normalized =
        normalized::compare(&format!("epoch 227 retained checkpoint through {prior_last}"), &old, &new)?;
    Ok(json!({
        "schema":format!("foundation-epoch227-{last}-retained-overlap-v1"),
        "epoch":EPOCH,"first_slot":first,"last_slot":prior_last,"positions":prior_last-first+1,
        "terminal_overlap_blockhash":scope.prior_hash,"normalized_sha256":sha256_hex_string(&normalized),
        "predecessor_verification":{"path":previous_verification_path,"sha256":scope.prior_proof_sha},
        "successor_verification":{"path":verification_path,"sha256":verification_sha},
        "predecessor_archive":previous["private_output"],"successor_archive":terminal["private_output"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "successor_invocation":scope.invocation,"strict_overlap_accepted":true,"publication_authorized":false
    }))
}

#[cfg(test)]
#[test]
fn retained_98241655_uses_the_verified_retained_predecessor_paths() {
    let scope = &RETAINED_98241655;
    let (state, archive) = predecessor_paths(scope, 98_217_356);
    assert_eq!(state, "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-production-v1");
    assert_eq!(archive, "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98233224-v1/output/epoch-227-through-98233224.jet");
    assert_eq!(scope.prior_last - 98_217_356 + 1, 15_869);
}

fn compare_retained(checkpoint: &RetainedCheckpoint, terminal_sha: &str) -> Result<Value> {
    let terminal_path = format!("{}/terminal.json", checkpoint.state);
    let launch_path = format!("{}/launch.json", checkpoint.state);
    let pid1_path = format!("{}/pid1.jsonl", checkpoint.state);
    let terminal = bound_json(&terminal_path, terminal_sha)?;
    let launch = bound_json(&launch_path, checkpoint.launch_sha)?;
    ensure!(
        launch["schema"] == format!("foundation-epoch227-checkpoint-{}-launch-v1", checkpoint.last)
            && launch["epoch"] == EPOCH
            && launch["unit"] == checkpoint.unit
            && launch["invocation_id"] == checkpoint.invocation
            && launch["publication_authorized"] == false
            && terminal["schema"]
                == format!("foundation-epoch227-checkpoint-{}-terminal-v1", checkpoint.last)
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == checkpoint.unit
            && terminal["invocation_id"] == checkpoint.invocation
            && terminal["launch"] == json!({"path":launch_path,"sha256":checkpoint.launch_sha})
            && terminal["exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal.get("protective_stop").is_some_and(Value::is_null)
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["terminal_accounts_hash"] == checkpoint.accounts
            && terminal["terminal_blockhash"] == checkpoint.blockhash
            && terminal["publication_authorized"] == false,
        "epoch 227 successor lacks its exact successful drained checkpoint"
    );
    require_pid1_success(&terminal["pid1"], &pid1_path, checkpoint.unit, checkpoint.invocation)?;
    let prior = bound_json(checkpoint.prior_verification.0, checkpoint.prior_verification.1)?;
    ensure!(
        prior["schema"] == checkpoint.prior_schema
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == checkpoint.prior_invocation
            && prior["slots"] == json!([FIRST, checkpoint.prior_last])
            && prior["positions"] == checkpoint.prior_last - FIRST + 1
            && prior["terminal_blockhash"] == checkpoint.prior_blockhash
            && prior["publication_authorized"] == false,
        "epoch 227 predecessor lacks exact full PoH and overlap qualification"
    );
    let prior_overlap_binding = &prior["normalized_overlap"];
    let prior_overlap = bound_json(
        prior_overlap_binding["path"]
            .as_str()
            .context("prior overlap path")?,
        prior_overlap_binding["sha256"]
            .as_str()
            .context("prior overlap digest")?,
    )?;
    let boundary = &prior_overlap["boundary_account_histories"];
    let boundary_digest = boundary["sha256"]
        .as_str()
        .context("boundary account histories digest")?;
    ensure!(
        boundary["slot"] == FIRST
            && boundary["retained_order_preserved_for_assembly"] == true
            && prior_overlap["successor_archive"] == prior["archive"],
        "epoch 227 predecessor lacks the retained first-slot account histories"
    );
    let prefix = Prefix {
        epoch: EPOCH,
        first: FIRST,
        last: checkpoint.prior_last,
        anchor: ANCHOR,
        blockhash: checkpoint.prior_blockhash,
        archive_cap: checkpoint.archive_cap,
    };
    let (old, new) = std::thread::scope(|scope| -> Result<_> {
        let old = scope.spawn(|| {
            prefix.capture_with_boundary(
                checkpoint.prior_archive,
                &prior["archive"],
                checkpoint.prior_last,
                Some(crate::boundary::EPOCH_227),
            )
        });
        let new = prefix.capture_with_boundary(
            checkpoint.archive,
            &terminal["private_output"],
            checkpoint.last,
            Some(crate::boundary::EPOCH_227),
        );
        let old = old
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 227 predecessor reader panicked"))??;
        Ok((old, new?))
    })?;
    let histories = old
        .boundary_account_digest()
        .context("missing prior account histories")?;
    ensure!(
        sha256_hex_string(&histories) == boundary_digest
            && new.boundary_account_digest() == Some(histories)
            && old.versions.first_raw == Some(crate::boundary::EPOCH_227_FIRST_WRITE)
            && new.versions.first_raw == old.versions.first_raw,
        "epoch 227 first-slot account histories or first write version changed"
    );
    let digest = normalized::compare(checkpoint.comparison_label, &old, &new)?;
    Ok(json!({
        "schema":format!("foundation-epoch227-{}-retained-overlap-v1", checkpoint.last), "epoch":EPOCH,
        "first_slot":FIRST, "last_slot":checkpoint.prior_last, "positions":checkpoint.prior_last - FIRST + 1,
        "terminal_overlap_blockhash":checkpoint.prior_blockhash, "normalized_sha256":sha256_hex_string(&digest),
        "boundary_account_histories":boundary, "predecessor_overlap":prior_overlap_binding,
        "predecessor_verification":{"path":checkpoint.prior_verification.0,"sha256":checkpoint.prior_verification.1},
        "predecessor_archive":prior["archive"], "successor_archive":terminal["private_output"],
        "successor_terminal":{"path":terminal_path,"sha256":terminal_sha},
        "successor_invocation":checkpoint.invocation, "publication_authorized":false
    }))
}

fn compare_successor(
    route: &Successor,
    prior_sha: &str,
    successor_sha: &str,
    compare_account_histories: bool,
) -> Result<Value> {
    let launch_path = format!("{}/launch.json", route.state);
    let terminal_path = format!("{}/terminal.json", route.state);
    let pid1_path = format!("{}/pid1.jsonl", route.state);
    let prior = bound_json(VERIFY, prior_sha)?;
    ensure!(
        prior["schema"] == "foundation-epoch227-98095759-private-full-poh-v1"
            && prior["epoch"] == EPOCH
            && prior["replay_invocation"] == PRIOR_INVOCATION
            && prior["slots"] == json!([FIRST, PREDECESSOR_LAST])
            && prior["positions"] == PREDECESSOR_LAST - FIRST + 1
            && prior["full_poh_verified"] == true
            && prior["terminal_blockhash"] == PREDECESSOR_BLOCK
            && prior["publication_authorized"] == false,
        "epoch 227 predecessor lacks full PoH qualification"
    );
    let terminal = bound_json(&terminal_path, successor_sha)?;
    let invocation = terminal["invocation_id"]
        .as_str()
        .context("successor invocation")?;
    let launch_sha = terminal["launch"]["sha256"]
        .as_str()
        .context("successor launch digest")?;
    ensure!(
        terminal["launch"]["path"] == launch_path
            && hex(invocation, 32)
            && invocation != PRIOR_INVOCATION,
        "epoch 227 successor launch binding differs"
    );
    let launch = bound_json(&launch_path, launch_sha)?;
    ensure!(
        terminal["schema"] == "foundation-epoch227-checkpoint-98103492-terminal-v1"
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == route.unit
            && terminal["exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["protective_stop"].is_null()
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["terminal_accounts_hash"] == SUCCESSOR_ACCOUNTS
            && terminal["terminal_blockhash"] == SUCCESSOR_BLOCK
            && terminal["publication_authorized"] == false
            && launch["schema"] == route.launch_schema
            && launch["epoch"] == EPOCH
            && launch["unit"] == route.unit
            && launch["invocation_id"] == invocation
            && launch["publication_authorized"] == false
            && launch["profile"]["sha256"] == route.profile_digest
            && terminal["pid1"]["path"] == pid1_path,
        "epoch 227 successor lacks its successful drained checkpoint"
    );
    require_pid1_success(&terminal["pid1"], &pid1_path, route.unit, invocation)?;
    let boundary = if compare_account_histories {
        let proof = bound_json(BOUNDARY_DIAGNOSTIC.0, BOUNDARY_DIAGNOSTIC.1)?;
        let report = &proof["report"];
        ensure!(
            proof["schema"] == "foundation-epoch227-boundary-diagnostic-completion-v1"
                && proof["guarded_diagnostic_complete"] == true
                && proof["successor_authorized"] == false
                && report["slot"] == FIRST
                && report["predecessor"]["archive"] == prior["archive"]
                && report["successor"]["archive"] == terminal["private_output"]
                && report["same_block_metadata_entries_and_ordered_rewards"] == true
                && report["same_ordered_normalized_updates"] == false
                && report["same_per_account_write_histories"] == true
                && ["predecessor", "successor"].iter().all(|member| {
                    let row = &report[*member];
                    row["raw_write_versions"] == json!(BOUNDARY_VERSIONS)
                        && row["raw_write_versions_contiguous_and_unique"] == true
                        && row["block"]["executed_transactions"] == 0
                        && row["post_account_writes"] == 0
                }),
            "the exact epoch 227 boundary reordering evidence differs"
        );
        Some(crate::boundary::EPOCH_227)
    } else {
        None
    };
    let old = PREFIX.capture_with_boundary(
        PRIOR_ARCHIVE,
        &prior["archive"],
        PREDECESSOR_LAST,
        boundary,
    )?;
    let new = PREFIX.capture_with_boundary(
        route.archive,
        &terminal["private_output"],
        SUCCESSOR_LAST,
        boundary,
    )?;
    let first_slot_history = if boundary.is_some() {
        let retained = old
            .boundary_account_digest()
            .context("missing retained boundary histories")?;
        ensure!(
            new.boundary_account_digest() == Some(retained)
                && old.versions.first_raw == Some(BOUNDARY_VERSIONS[0])
                && new.versions.first_raw == Some(BOUNDARY_VERSIONS[0]),
            "epoch 227 account histories or first write version differ"
        );
        Some(
            json!({"slot": FIRST, "sha256": sha256_hex_string(&retained),
            "diagnostic": {"path": BOUNDARY_DIAGNOSTIC.0, "sha256": BOUNDARY_DIAGNOSTIC.1},
            "retained_order_preserved_for_assembly": true}),
        )
    } else {
        None
    };
    let digest = normalized::compare("epoch 227 retained bootstrap", &old, &new)?;
    let mut result = json!({
        "schema":route.result_schema, "epoch":EPOCH,
        "first_slot":FIRST, "last_slot":PREDECESSOR_LAST, "positions":PREDECESSOR_LAST - FIRST + 1,
        "terminal_overlap_blockhash":PREDECESSOR_BLOCK, "normalized_sha256":sha256_hex_string(&digest),
        "predecessor_verification":{"path":VERIFY,"sha256":prior_sha}, "predecessor_archive":prior["archive"],
        "successor_terminal":{"path":terminal_path,"sha256":successor_sha}, "successor_archive":terminal["private_output"],
        "successor_invocation":invocation, "publication_authorized":false,
    });
    if let Some(history) = first_slot_history {
        result["boundary_account_histories"] = history;
    }
    Ok(result)
}
