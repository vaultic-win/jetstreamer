const APP: &str = "/var/lib/jetstreamer/horizon256-git-identity-controls-v1004-dec12-v1-native/output/horizon-native262-foundation-roster";
const OLD: &str = "/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-native/output/horizon-native262-foundation-roster";
const OLD_SHA: &str = "abdd80a091dc2efc7f3b788d54f3e9e40d8aab0c2d3f5993bbdd19ffbce50efd";
const OLD_RELEASE: &str = "/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-native/native-roster-release.json";
const OLD_SHA_RELEASE: &str = "c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634";
const FLEET: &str =
    "/var/lib/jetstreamer/horizon256-delivery-controls-v1002-dec12-v1-fleet/accepted-build.json";
const FLEET_SHA: &str = "08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a";
const DONOR: &str = "/var/lib/jetstreamer/horizon266-115161723-controls-production-v1003-dec12-v1-native/accepted-build.json";
const DONOR_SHA: &str = "44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63";
const DONOR_REV: &str = "2aff9ff02acea8985b1e385402c757bffba634d4";
const ORIGINAL: &str = "7bf98ddd9a94565b1984548363c472847bb3de4d";
const PRIOR_SOURCE: &str = "8a54a92abcba72e0e8a7205221c589e0c53c6d4257b92108adec84371657d1c9";
const RETRY_COPY: &str =
    "tools/singleton211-launch/src/native262/foundation_roster/publication256_git_dispatch.rs";
const EXTRA: [&str; 2] = [
    "scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/main.rs",
    "scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/paths.rs",
];
const REPORT: &str =
    "/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1004/completion.json";
const REPORT_SHA: &str = "25805be2526f45136a919f22abdb7e4e2dc5997fdc2f257643698d27530c919c";
const FAILURE: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-git-failure-65956c0b-v1003-dec12-v1/failed-drain.json";
const FAILURE_SHA: &str = "5614e0c5e276daec210336cb9d0aa4c4f4511cba55822561900ad8dfa7b902b8";
const HANDOFF_SHA: &str = "ad61591d1780379956da3e696801c7ecb2dbeec8e49f016f3d29c1d6cc73bf9b";
const FAILED: &str = "65956c0ba37e47dfa167a0e83d3ebc34";
const ARCHIVED: &str =
    "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1-retained-failed-65956c0b";
const PROOF: &str = "/var/lib/jetstreamer/horizon256-current-reader-delivery-v1/identity";
const LEDGER: &str = "/var/lib/jetstreamer/horizon256-git-failure-retention-dec12-v1";
const SSH: &str = "/usr/bin/ssh -o BatchMode=yes -o StrictHostKeyChecking=yes";
const OLD_MEMBERS: [(&str, &str, u64, u32); 4] = [
    (
        "admission.json",
        "ac9e03b5c4d64d80ab8fff97072e80604f3045a3b6ad996379c14458344d8612",
        73544655,
        0o400,
    ),
    (
        "launch.json",
        "6bbed7cd1bf501775af0997fab52a865f3aa65b65e3bf5927e7570f8bbf9f365",
        73544663,
        0o400,
    ),
    (
        "operation.log",
        "66134144b68debd9bde3e19e82bf32a71cdabc9df98787715a8b756e8375bde4",
        73544658,
        0o600,
    ),
    (
        "pipeline-claim.json",
        "39d84542f9bde0acd9fec1d0a616c9a674922be23c26a2640554025ace5311ab",
        73544664,
        0o400,
    ),
];
const SELECTED: [&str; 7] = [
    "allows_only_new_service_identity",
    "requires_working_reader_login",
    "rejects_bad_socket_spellings",
    "binds_original_failure",
    "rejects_partial_retry_proof",
    "only_exact_retry_sources",
    "rejects_lost_test_or_wrong_map",
];
