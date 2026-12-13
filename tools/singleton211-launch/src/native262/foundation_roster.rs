//! Bind the live Foundation cohort for replay funding and guard qualification.
use super::*;
mod allocation;
pub mod assembly226;
mod assembly296;
mod verification296;
mod verification_handoff;
mod bank_handoff230;
mod following230;
mod strict212_recovery;
mod strict229_prefix;
mod strict229_fifth;
mod strict229_sixth;
mod strict229_99001853;
mod strict229_99001853_v5;
mod strict231_recovery;
mod following266;
mod following264;
mod bank_handoff264;
mod frozen_bank;
mod publication296;
mod publication256;
mod publication256_recovery_v1;
mod publication253;
mod publication253_staged_v3;
mod boundary263;
mod bootstrap296;
mod capture266;
mod overlap266_115114663;
mod poh266_115114663;
mod overlap230_99633916;
mod cohort_drain;
mod delivery226;
use crate::delivery226_stage as staged226;
mod delivery252;
mod delivery258;
mod delivery260;
mod delivery262;
mod delivery263;
mod delivery271;
mod focused;
mod retained231_99941839;
mod retained231_99950049;
mod retained231_99958116;
mod retained231_99958116_retry;
mod holding296;
pub mod holding296_codec;
mod holding296_prefix_poh;
mod holding296_prefix_selection;
pub mod holding226;
pub mod holding260;
pub mod holding227;
pub mod holding266;
pub mod holding271_tail;
pub mod holding288;
mod restore263;
mod restore266;
mod keeper266;
mod retired261;
mod interval141;
mod replay253;
mod replay256;
mod reaped230;
mod replay258;
mod replay260;
mod replay263;
mod replay296;
use focused::{
    RETAINED_99571829_230, RETAINED_99571829_230_FLAG, RETAINED_99579782_230, RETAINED_99579782_230_FLAG,
    RETAINED_99579782_RETRY_230, RETAINED_99579782_RETRY_230_FLAG,
    ADJACENT_99587581_230, ADJACENT_99587581_230_FLAG, ADJACENT_99587581_230_GUARD,
    ADJACENT_99595323_230, ADJACENT_99595323_230_FLAG, ADJACENT_99595323_230_GUARD,
    ADJACENT_99603083_230, ADJACENT_99603083_230_FLAG, ADJACENT_99603083_230_GUARD,
    ADJACENT_99610874_230, ADJACENT_99610874_230_FLAG, ADJACENT_99610874_230_GUARD,
    TRACE_99610874_230, TRACE_99610874_230_FLAG, TRACE_99610874_230_GUARD,
    REPAIR_99610874_230, REPAIR_99610874_230_FLAG, REPAIR_99610874_230_GUARD,
    COLD_CURSOR_RETRY_99610874_230, COLD_CURSOR_RETRY_99610874_230_FLAG, COLD_CURSOR_RETRY_99610874_230_GUARD,
    SCRATCH_RETRY_99610874_230, SCRATCH_RETRY_99610874_230_FLAG, SCRATCH_RETRY_99610874_230_GUARD,
    SCRATCH_RETRY_V4_99610874_230, SCRATCH_RETRY_V4_99610874_230_FLAG, SCRATCH_RETRY_V4_99610874_230_GUARD,
    RETAINED_99618434_230, RETAINED_99618434_230_FLAG, RETAINED_99618434_230_GUARD,
    RETAINED_99625903_230, RETAINED_99625903_230_FLAG, RETAINED_99625903_230_GUARD,
    RETAINED_128245311_296, RETAINED_128245311_296_FLAG, RETAINED_128245311_296_GUARD,
    RETAINED_128258593_296, RETAINED_128258593_296_FLAG, RETAINED_128258593_296_GUARD,
    DIRECT_128273877_296, DIRECT_128273877_296_FLAG, DIRECT_128273877_296_GUARD,
    DIRECT_128287189_296, DIRECT_128287189_296_FLAG, DIRECT_128287189_296_GUARD,
    DIRECT_128301969_296, DIRECT_128301969_296_FLAG, DIRECT_128301969_296_GUARD,
    DIRECT_128311552_296, DIRECT_128311552_296_FLAG, DIRECT_128311552_296_GUARD,
    DIRECT_128311552_296_RETRY, DIRECT_128311552_296_RETRY_FLAG, DIRECT_128311552_296_RETRY_GUARD,
    CHECKPOINT_264, CHECKPOINT_264_FLAG, CHECKPOINT_264_GUARD,
    CHECKPOINT_264_RETRY, CHECKPOINT_264_RETRY_FLAG, CHECKPOINT_264_RETRY_GUARD,
    CHECKPOINT_264_LARGER, CHECKPOINT_264_LARGER_FLAG, CHECKPOINT_264_LARGER_GUARD,
    CHECKPOINT_264_ADJACENT, CHECKPOINT_264_ADJACENT_FLAG, CHECKPOINT_264_ADJACENT_GUARD,
    CHECKPOINT_264_114079612, CHECKPOINT_264_114079612_FLAG, CHECKPOINT_264_114079612_GUARD,
    CHECKPOINT_264_114079612_OOM_RETRY, CHECKPOINT_264_114079612_OOM_RETRY_FLAG, CHECKPOINT_264_114079612_OOM_RETRY_GUARD,
    CHECKPOINT_264_RETAINED, CHECKPOINT_264_RETAINED_FLAG, CHECKPOINT_264_RETAINED_GUARD,
    CHECKPOINT_264_SCRATCH384, CHECKPOINT_264_SCRATCH384_FLAG, CHECKPOINT_264_SCRATCH384_GUARD,
    ADJACENT_128193392_296, ADJACENT_128193392_296_FLAG, ADJACENT_128199943_296, ADJACENT_128199943_296_FLAG, ADJACENT_128207919_296, ADJACENT_128207919_296_FLAG, ADJACENT_128215124_296, ADJACENT_128215124_296_FLAG, ADJACENT_128221989_296, ADJACENT_128221989_296_FLAG, ADJACENT_128229757_296, ADJACENT_128229757_296_FLAG, ADJACENT_128237150_296, ADJACENT_128237150_296_FLAG, FIRST_HOURLY, HELD_128186873_296, HELD_128186873_296_FLAG, HOURLY_212, HOURLY_212_FLAG, HOURLY_212_OVERLAP, HOURLY_212_OVERLAP_FLAG,
    HOURLY_212_91607497, HOURLY_212_91607497_FLAG,
    HOURLY_212_91614338, HOURLY_212_91614338_FLAG,
    HOURLY_212_91621382, HOURLY_212_91621382_FLAG, HOURLY_212_91628579, HOURLY_212_91628579_FLAG,
    HOURLY_212_91635541, HOURLY_212_91635541_FLAG, HOURLY_212_91635541_RETRY, HOURLY_212_91635541_RETRY_FLAG,
    HOURLY_224, HOURLY_224_FLAG, HOURLY_224_OVERLAP, HOURLY_224_OVERLAP_FLAG,
    HOURLY_224_96804790, HOURLY_224_96804790_FLAG, HOURLY_224_96804790_RETRY, HOURLY_224_96804790_RETRY_FLAG,
    HOURLY_224_96813270, HOURLY_224_96813270_FLAG,
    HOURLY_224_96821478, HOURLY_224_96821478_FLAG,
    BRIDGE_115002263, EXTENSION_115008107, EXTENSION_115013869, EXTENSION_115021104, EXTENSION_115028054, EXTENSION_115034707, EXTENSION_115040225, EXTENSION_115046201, EXTENSION_115052244, EXTENSION_115057217, EXTENSION_115063169, ADJACENT_115069270, ADJACENT_115069270_GUARD, ADJACENT_115069270_EXCLUSIVE,
    RETAINED_115114663, RETAINED_115114663_PLACEMENT, RETAINED_115114663_EXCLUSIVE,
    RETAINED_115107409, RETRY_RETAINED_115107409, RETAINED_115100605, RETAINED_115093827, RETAINED_115087500, RETAINED_115080914, RETAINED_115075012, RETAINED_115075012_PLACEMENT, RETAINED_115075012_EXCLUSIVE, RETAINED_115075012_GUARD,
    DIRECT_99926737_231, DIRECT_99926737_231_FLAG,
    RETAINED_99934488_231, RETAINED_99934488_231_FLAG,
    RETAINED_99941839_231, RETAINED_99941839_231_FLAG,
    RETAINED_99950049_231, RETAINED_99950049_231_FLAG,
    RETAINED_99958116_231, RETAINED_99958116_231_FLAG,
    RETAINED_99958116_RETRY_231, RETAINED_99958116_RETRY_231_FLAG,
    ADJACENT_230, EXTENSION_231, EXTENSION_231_FLAG, RETRY_EXTENSION_231, RETRY_EXTENSION_231_FLAG, FOLLOWING_231, FOLLOWING_231_FLAG, HOURLY_99834333_231, HOURLY_99834333_231_FLAG, HOURLY_99841973_231, HOURLY_99841973_231_FLAG, ADJACENT_99849803_231, ADJACENT_99849803_231_FLAG, ADJACENT_RETRY_231, ADJACENT_RETRY_231_FLAG, ADJACENT_99857650_231, ADJACENT_99857650_231_FLAG, ADJACENT_99865367_231, ADJACENT_99865367_231_FLAG, ADJACENT_99873490_231, ADJACENT_99873490_231_FLAG, ADJACENT_99881173_231, ADJACENT_99881173_231_FLAG, RETAINED_99888826_231, RETAINED_99888826_231_FLAG, RETAINED_99888826_RETRY_231, RETAINED_99888826_RETRY_231_FLAG, RETAINED_99896114_231, RETAINED_99896114_231_FLAG, RETAINED_99904088_231, RETAINED_99904088_231_FLAG, RETAINED_99911642_231, RETAINED_99911642_231_FLAG, RETAINED_99919374_231, RETAINED_99919374_231_FLAG, RETAINED_99919374_REPAIR_231, RETAINED_99919374_REPAIR_231_FLAG, RETAINED_99926737_231, RETAINED_99926737_231_FLAG, RETAINED_99896114_231_CPUS, RETAINED_99896114_231_EXCLUSIVE, RETAINED_99888826_231_CPUS, RETAINED_99888826_231_EXCLUSIVE, FEATURE_296, CODEC_WINDOW_296, CODEC_WINDOW_296_FLAG, ADJACENT_CODEC_296, ADJACENT_CODEC_296_FLAG, NEXT_CODEC_296, NEXT_CODEC_296_FLAG, CODEC_128129775_296, CODEC_128129775_296_FLAG, CODEC_128136138_296, CODEC_128136138_296_FLAG, CODEC_128143444_296, CODEC_128143444_296_FLAG, CODEC_128157157_296, CODEC_128157157_296_FLAG, CODEC_128164853_296, CODEC_128164853_296_FLAG, CODEC_128179866_296, CODEC_128179866_296_FLAG, FIRST_7871_230, FOLLOWING_REPLAY_230, FOLLOWING_REPLAY_230_EXCLUSIVE, FOLLOWING_99532078_230, FOLLOWING_99532078_230_FLAG, FOLLOWING_99540161_230, FOLLOWING_99540161_230_FLAG, FOLLOWING_99547701_230, FOLLOWING_99547701_230_FLAG, FOLLOWING_99556007_230, FOLLOWING_99556007_230_FLAG, FOLLOWING_WINDOW_266, FOLLOWING_WINDOW_266_RETRY, GAP_230, HOURLY_230, HOURLY_231, HOURLY_231_ALL_CPUS, HOURLY_231_EXCLUSIVE, HOURLY_231_FLAG, LOADER_296, NEXT_V1627_230, OVERLAP_266,
    NEXT_HOURLY_266, NEXT_HOURLY_266_EXCLUSIVE, OVERLAP_266_EXCLUSIVE, PREDECESSOR_266, RESTORE_258, RESTORE_260, RETRY_NEXT_V1627_230, SCOPES, SECOND_HOURLY_230,
    SUCCESSOR_REPLAY_230, SUCCESSOR_WINDOW_266, WINDOW_266,
    TRACE_296, V1627_230, WINDOW_114961313, WINDOW_114966869, WINDOW_114971743, WINDOW_114977106, WINDOW_114982600, WINDOW_114988960, WINDOW_114995346,
};
mod suffix226;
#[doc(hidden)]
pub mod checkpoint227;
use checkpoint227::verification as verification227;
mod split227;
mod demotion229;
mod disk229_standalone;
mod causal229_98986209;
mod later229_98986209;
mod third229_98986209;
mod fourth229_98986209;
mod retained229_98994104;
mod fifth229_98994104;
mod sixth229_98994104;
mod retained229_99001853;
mod retained229_99001853_v5;
mod disk229_trace;
mod disk230_corrected;
mod standalone264_114128536;
mod retained264_114149276_retry;
mod retained264_114149276_startup3;
mod retained264_114156709;
mod retained264_114149276;
mod retained264_114141852;
mod standalone264_114135306;
mod standalone264_114121424;
mod recovered212_91642648;
mod retained212_91649763;
mod retained212_91656907;
mod retained212_91664048;
mod retained212_91671049;
mod retained212_91685157;
mod retained212_91692166;
mod retained212_91692166_v2;
mod retained212_91677935;
mod retained230_99689371;
mod retained230_99689371_retry;
mod retained230_99698428;
mod retained230_99681184;
mod stock230_99673304;
mod stock230_99665644;
mod stock230_99657573;
mod stock230_99649822;
mod disk230;
mod disk264;
mod disk264_standalone;
mod disk266;
mod recorder266_115127248;
mod recorder266_115133733;
mod retained266_115155416;
#[path = "foundation_roster/retained266_115161723.rs"]
mod retained266_115161723;
#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/contract.rs"]
mod contract266_115161723;
#[path = "foundation_roster/retained266_115167580.rs"]
mod retained266_115167580;
#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/contract.rs"]
mod contract266_115167580;
#[path = "foundation_roster/retained266_115174703.rs"]
mod retained266_115174703;
#[path = "../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/contract.rs"]
mod contract266_115174703;
mod retained266_115150480;
mod retained266_115143762;
mod recorder266_115139016;
mod vote_boundary;
mod capitalization271;
mod extraction271;
mod poh230;
mod overlap212;
mod overlap212_91635541;
mod overlap227;
mod overlap229;
mod trace_overlap229;
mod overlap231;
mod window266_next;

struct AuxiliaryOwner {
    launch: Bound,
    owner: Value,
    memory: u64,
    ticks: u64,
}

const FLEET_ROOT: &str = "/home/ubuntu/.codex/diagnostics";
const FLEET_PREFIX: &str = "horizon-foundation-seven-lane-v";
const REPLAY_BOOKING: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-native-bootstrap-build-v1/cold-fit-v342.json",
    "9ff35b7b5902e65b23bf2e862692cce959948183fefd42537e2a9fa63107f36c",
);
const INITIAL_DELIVERY_257_BOOKING: (&str, &str) = (
    "/var/lib/jetstreamer/horizon257-current-reader-delivery-v1/booking.json",
    "21b843967e66a8fc1c36c0da86f03e13b1c7eb1a265f95ce0f9e0608cc72c7d3",
);
const FINAL_TAIL_230_UNIT: &str = "horizon-qualify-230-final-tail-v1.service";
const FINAL_TAIL_230_TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-final-tail-v1/terminal.json",
    "a06096b58c2f6e7a5f873d60047000cfab2212232a4980f580646d40e50ee73f",
);
const PUBLICATION_WORKSPACE_DISK: u64 = 5 << 30;
const DELIVERY_BOOKING: (&str, &str) = (
    "/var/lib/jetstreamer/horizon257-current-reader-delivery-v2/booking.json",
    "fe90d6ab3c352bf4f6f903457b16edb48c8a10d1a836941df5c8aa9544f51d13",
);
const UPLOAD_257: &str = "horizon-upload-257-current-reader-v2.service";
const TERMINAL_UPLOAD_257: (&str, &str) = (
    "/var/lib/jetstreamer/horizon257-current-reader-delivery-v2/publication/completion.json",
    "ac5480340fabbafd8b80244ef95b7d3ad4a0ee1bbc51ad9bf5abb6de8bd29775",
);
const HANDOFF_UPLOAD_257: (&str, &str) = (
    "/var/lib/jetstreamer/horizon257-current-reader-delivery-v2/publication/handoff-intent.json",
    "be7f556c4871522139f33c1c16b678e34a3b2871d1e098c20300e52b311c3e2e",
);
const OWNER_FIELDS: &str = "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,NRestarts,Result,Job,Restart,KillMode,Delegate,ControlGroup,MemoryMax,MemorySwapMax,ExecStart,AllowedCPUs";
const GUARD_FIELDS: &str =
    "Id,LoadState,ActiveState,SubState,InvocationID,Unit,MemoryMax,ExecStart";
const KNOWN_GUARDS: [(u64, &str); 13] = [
    (226, "horizon-guard-226-checkpoint-continuation-extract-v3"),
    (230, "horizon-230-middle-protective-v1"),
    (252, "horizon-252-regional-singleton-protective-v1"),
    (253, replay253::GUARD),
    (256, replay256::GUARD),
    (258, replay258::GUARD),
    (260, replay260::GUARD),
    (261, "horizon-261-singleton-protective-v1"),
    (262, "horizon-262-singleton-protective-v1"),
    (263, replay263::GUARD),
    (266, OVERLAP_266.guard),
    (288, "horizon-288-full-shrink-debt-protective-v1"),
    (296, "horizon-296-full-retry-protective-v1"),
];
const AUXILIARY: [&str; 2] = [
    BROKER_226,
    "foundation-public-audit-epoch148-256-cap1-v1.service",
];
const EXTRACT_226: &str = "horizon-qualify-226-checkpoint-continuation-extract-v3.service";
const BROKER_226: &str = "foundation-226-original225-broker-v3.service";
const GUARD_226: &str = "horizon-guard-226-checkpoint-continuation-extract-v3.service";
const TIMER_226: &str = "horizon-guard-226-checkpoint-continuation-extract-v3.timer";
const DRAIN_226: &str =
    "/var/lib/jetstreamer/horizon226-extract-v3/control/success-drain-completion.json";
const LAUNCH_226: (&str, &str) = (
    "/var/lib/jetstreamer/horizon226-extract-v3/fleet-launch.json",
    "30f1fd1a0009ff63c22f1aac39438caf570acaddfaf90bd656331e2895294df8",
);
const SUFFIX_226_ROOT: &str = "/var/lib/jetstreamer/horizon226-suffix-v1";
const SUFFIX_226_CAP: u64 = 160 << 30;
const REPLAY_230: &str = "horizon-qualify-230-middle-v1.service";
const TERMINAL_230: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-middle-fit-v1/terminal-execution-mismatch.json",
    "bd5e40f2c612b5e20cb9607379b2a8511983c4a7d9c71409ed3ed0fa3472882b",
);
const CADENCE_LOCK: &str =
    "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const STANDARD_GUARD: &str =
    "/var/lib/jetstreamer/horizon251-published-guard-20261118-v1/horizon251-standalone-guard";
const GUARD_288: &str = "/var/lib/jetstreamer/horizon288-shrink-debt-comparison-tools-v327/guard";
const REPLAY_288: &str = "horizon-qualify-288-root-shrink-debt-v1.service";
const STOP_288: (&str, &str) = (
    "/var/lib/jetstreamer/horizon288-full-shrink-debt-v1/physical-budget-stop-v1/terminal.json",
    "fe0895438e423135c37541fcfab74452e75be1d0661d7fa8bc25899f1515c6a6",
);
const GUARD_ENV_261: &str = "/var/lib/jetstreamer/horizon261-full-guard-v1/guard.env";
const GUARD_ENV_262: &str = "/var/lib/jetstreamer/horizon262-full-guard-v1/guard.env";
const GUARD_ENV_296: &str = "/var/lib/jetstreamer/horizon296-full-retry-guard-v1/guard.env";
const FULL_REPLAY_INPUTS: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-full-node-b9b95b02-v1/replay-inputs.json",
    "4375f4e590dc98d3f37ba6c646fa2c93cc65680267c7c920ba5d3255b67661d2",
);
const SIZING_REFERENCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-full-profile-v226-a1/profile.json",
    "6b27a27ff1596fe6688f207d460566c51d5c9552cef47817358d2008b484f281",
);
const FOUNDATION_RANGE_HANDOFF: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-foundation-roster-range-boundary-v399/roster.json",
    "5a8d5ec38bed4757a509eaca413b42de3c60c5144213a7b7e48ce8dadb6f2bd5",
);
const WITHDRAWN_AUDIT_INVOCATION: &str = "3375be6466ee4a8090e8e82e0fff5bcc";
const REPLAY_261: &str = "horizon-qualify-261-singleton-v1.service";
const GUARD_261: &str = "horizon-261-singleton-protective-v1.service";
const TIMER_261: &str = "horizon-261-singleton-protective-v1.timer";
const TERMINAL_261_COLLECTOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-cohort-commit-source-v1/horizon-epoch257-commit-source",
    "805646f57ba9b5262e17541e3f940390a5996138b4b4ddee4887915df0605499",
);
const DELIVERY_261_PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-current-reader-preparation-v1/preparation.json",
    "1d20967729c44e166611dd9df86e919b5ae0df4af337ed2d3cc0b5b4268d6a61",
);
const UPLOAD_261: &str = "horizon-upload-261-current-reader-v1.service";
const CLAIM_261: (&str, &str) = (
    "/var/lib/jetstreamer/horizon261-current-reader-delivery-v1/pipeline-claim.json",
    "c7082008cc50a19a622ac49de4f47f6fcf6d9f936625aca5b22a2b1d4337273a",
);
const UPLOAD_261_MEMORY: u64 = 64 << 30;
const UPLOAD_261_DISK: u64 = 1 << 30;
const REGISTERED_REPLAYS: [ReplayRegistration; 9] = [
    replay253::REGISTRATION,
    replay256::REGISTRATION,
    replay258::REGISTRATION,
    replay260::REGISTRATION,
    replay263::REGISTRATION,
    replay296::REGISTRATION,
    replay296::CODEC_REGISTRATION,
    ReplayRegistration {
        epoch: 262,
        unit: "horizon-qualify-262-singleton-v1.service",
        receipt: (
            "/var/lib/jetstreamer/horizon262-full-guard-v1/cadence-registration.json",
            "1d509e8cf8217b6bff3d911cc340bb9d68b919450c5d29ab9a6f103c6581ca35",
        ),
        schema: "foundation-epoch262-replay-cadence-registration-v1",
        node_key: "replay_node",
        receipt_disk: 256 << 20,
    },
    ReplayRegistration {
        epoch: 296,
        unit: "horizon-qualify-296-full-retry-v1.service",
        receipt: (
            "/var/lib/jetstreamer/horizon296-full-retry-guard-v1/cadence-registration.json",
            "237a6a85b3325572e86f432b1277d7f1febbce80238adc94a6b604d623300164",
        ),
        schema: "foundation-epoch296-full-retry-cadence-registration-v1",
        node_key: "node",
        receipt_disk: 64 << 20,
    },
];
const RECOVERY_296: (&str, &str) = (
    "/var/lib/jetstreamer/horizon296-unbounded-worker-build-v1/full-fit-v341.json",
    "1fb5f9af69d405b32a0098bde182ac105e853b877572c7285eaf4be494453281",
);

struct FullReplayQuote {
    epoch: u64,
    reference: Bound,
    inputs: Bound,
    working_disk: u64,
    producer_memory: u64,
}

const CENSUS_FLAG: &str = "--active-census";
const CENSUS_READY_226_FLAG: &str = "--active-census-ready-226";
const CENSUS_SCHEMA: &str = "foundation-active-capacity-census-v1";

enum Quote {
    Census,
    CensusReady226,
    Verify231(Value),
    FullReplay(FullReplayQuote),
    Interval141(u8),
    Suffix226(Bound),
    Suffix226Preview,
    Assembly226(Bound),
    Verify226(Bound),
    Verify227(Value, Option<&'static verification227::next::Route>),
    Holding226(Bound, bool),
    Checkpoint227(&'static checkpoint227::Scope, Value),
    Split227(Value),
    Demotion229(&'static demotion229::Scope, Value),
    Holding260(Bound, &'static str),
    Holding227(&'static holding227::Route, Value),
    Holding266(Bound),
    Holding271Tail(Bound),
    Holding288(Bound),
    Accounts288(Bound),
    Stream288(Bound),
    TailBootstrap288(Bound),
    TailReplay288(Bound),
    Delivery226(Bound),
    Delivery252,
    Delivery261(Bound),
    Delivery260(Bound),
    Delivery262(Bound),
    Delivery263(Value),
    Delivery271(Value),
    Delivery258(Bound, delivery258::Route),
    Bootstrap263(Bound),
    Restore263(Bound),
    AdjacentIntake230(Bound),
    SuccessorIntake230(Bound),
    FollowingIntake230(Bound),
    FollowingPoh230(Bound),
    ClosedPoh230(Value),
    NextIntake266(Bound),
    SuccessorIntake266(Bound),
    FollowingIntake266(Bound),
    HourlyIntake266(&'static Hourly266Intake, Bound),
    NextWindow266Preview(Bound),
    Extension266Preview(Bound),
    VerifyBridge266(Bound),
    VerifyExtension266(Bound),
    VerifyNextExtension266(Bound),
    VerifySuccessorOverlap266(Bound),
    VerifyOverlap115028054(Bound),
    VerifyOverlap115034707(Bound),
    VerifyOverlap115040225(Bound),
    VerifyOverlap115046201(Bound),
    VerifyOverlap115052244(Bound),
    VerifyOverlap115057217(Bound),
    VerifyOverlap115063169(Bound),
    RuntimeComparison271(&'static capitalization271::Scope, Bound),
    VerificationTailBuild271(Bound),
    VerificationTailCustody271(Bound),
    VerificationTailReplay271 {
        predecessor: Bound,
        failed_retry: Option<Bound>,
    },
    Extraction271(extraction271::Candidate),
    Replay296(Replay296Quote),
    Focused(&'static focused::Focused, Bound),
}

const ADJACENT_230_SLOT: u64 = 99_445_304;
const ADJACENT_230_BYTES: u64 = 10_310_927_058;
const BOOTSTRAP_COPY_OVERHEAD: u64 = 16 << 20;
const BOOTSTRAP_COPY_MEMORY: u64 = 2 << 30;

const BOOTSTRAP_263_SLOT: u64 = 113_615_476;
const BOOTSTRAP_263_BYTES: u64 = 16_066_569_549;
const BOOTSTRAP_263_CPU: &str = "8";
const BOOTSTRAP_263_EXCLUSIVE: &str = "8,72";
const TAIL_BOOTSTRAP_288_BYTES: u64 = 20_455_188_332;
const TAIL_REPLAY_288_CPUS: &str = "64-71";
const TAIL_REPLAY_288_EXCLUSIVE: &str = "0-7,64-71";
const TAIL_REPLAY_288_TRIAL_TREE_BYTES: u64 = 256 << 30;
const TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES: u64 = 501_073_741_824;
const TAIL_REPLAY_288_PRODUCER_BYTES: u64 = 225_000_000_000;
const TAIL_REPLAY_288_SAMPLE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon288-tail-replay-placement-v1/historical-guard-sample.json",
    "f6d29e615d01ca3df0aa83128b39851f1ca20aaff5e03778d39fdc1149a5ae1d",
);
const TAIL_REPLAY_288_SAMPLE_BYTES: u64 = 186_672_242_688;
const TAIL_REPLAY_288_PREDECESSOR_PROFILE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon288-full-shrink-debt-v1/profile.json",
    "d9e6fabb8b0a859ea375e160edd9299999c328ae25eca5f094daae58200ba026",
);

fn tail_bootstrap_288_intake() -> Result<Bound> {
    let qualification = Bound::new(
        "/var/lib/jetstreamer/horizon288-tail-static-qualification-v1/qualification.json",
        "d02cb0e702fb56e15ebbf87f43ce527c90551aed30e679dd18026b683d52a231",
    );
    let receipt = qualification.sealed()?;
    let source = binding(&receipt["source"])?.sealed()?;
    let cut = binding(&receipt["retained_cut"])?.sealed()?;
    let bootstrap_bytes = TAIL_BOOTSTRAP_288_BYTES.to_string();
    ensure!(
        receipt["schema"] == "foundation-epoch288-bounded-tail-static-qualification-v1"
            && receipt["epoch"] == 288
            && source["epoch"] == 288
            && receipt["bootstrap_slot"] == 124_791_514
            && source["bootstrap"]["slot"] == receipt["bootstrap_slot"]
            && receipt["bootstrap_generation"] == "1647637021378013"
            && source["bootstrap"]["generation"] == receipt["bootstrap_generation"]
            && source["bootstrap"]["size"] == bootstrap_bytes
            && receipt["bootstrap_bytes"] == TAIL_BOOTSTRAP_288_BYTES
            && receipt["verification_end_slot"] == 124_854_441
            && source["terminal"]["slot"] == receipt["verification_end_slot"]
            && source["terminal"]["generation"] == "1647661345210844"
            && source["checkpoint_names"] == receipt["checkpoints"]
            && cut["source_metadata"] == receipt["source"]
            && cut["retained_stream_drained"] == true
            && cut["overlap_positions"] == receipt["overlap_positions"]
            && receipt["bootstrap_payload_verified"] == false
            && receipt["worker_started"] == false
            && receipt["resources_reserved"] == false
            && receipt["publication_authorized"] == false,
        "epoch 288 intake differs from the static tail qualification"
    );
    Ok(qualification)
}

fn tail_replay_288_historical_sample() -> Result<Bound> {
    let reference = Bound::new(TAIL_REPLAY_288_SAMPLE.0, TAIL_REPLAY_288_SAMPLE.1);
    let observed = reference.sealed()?;
    let previous = Bound::new(TAIL_REPLAY_288_PREDECESSOR_PROFILE.0, TAIL_REPLAY_288_PREDECESSOR_PROFILE.1).sealed()?;
    let qualification = tail_bootstrap_288_intake()?.sealed()?;
    ensure!(
        observed["producer_invocation_id"] == "88edf4dd09f343c9ac90cfff907c7b18"
            && previous["worker"] == qualification["previous_worker"]
            && previous["memory_max_bytes"] == TAIL_REPLAY_288_PRODUCER_BYTES
            && previous["disk_cap_bytes"] == TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES
            && observed["maximum_root_physical_bytes"] == TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES
            && observed["root_physical_observation"]["conservative_physical_bytes"]
                == TAIL_REPLAY_288_SAMPLE_BYTES
            && observed["recorded_unix_seconds"] == 1795655664,
        "epoch 288 original replay growth sample changed"
    );
    Ok(reference)
}

fn tail_replay_288_disk(tree: u64) -> Result<u64> {
    // The compressed bootstrap is retained outside the mutable tree. The
    // sandbox's snapshot/index/ledger/output allocations all use the tree cap.
    capacity::add(
        tree,
        capacity::add(
            capacity::add(TAIL_BOOTSTRAP_288_BYTES, BOOTSTRAP_COPY_OVERHEAD)?,
            DISK_RECEIPTS,
        )?,
    )
}

fn bootstrap_263_intake() -> Result<Bound> {
    let receipt = Bound::new(
        "/var/lib/jetstreamer/horizon263-source-qualified-v1/source-receipt.json",
        "53e53a29844452d6ff49fe0390c51024d06dc413f314b6956cb09ed930559dd4",
    );
    let source = receipt.sealed()?;
    let preflight = Bound::new(
        "/var/lib/jetstreamer/horizon263-source-qualified-v1/preflight-263-singleton.json",
        "74959609a0105b1519eb6bb5144376b63bab6572c898da18f6ad8b298458d685",
    )
    .sealed()?;
    let slot_ranges = Bound::new(
        "/var/lib/jetstreamer/horizon263-source-qualified-v1/replay-slot-ranges-override.json",
        "d27b914c801f8b32a39aa4f965fe1babb9af6e4f5b686b0d65d54880d034ea61",
    )
    .sealed()?;
    let bootstrap = &source["bootstrap"];
    ensure!(
        source["schema"] == "horizon-foundation-epoch263-source-qualification-v1"
            && source["epoch"] == 263
            && source["runtime"] == "solana-v1.7.15"
            && source["admission_issued"] == false
            && source["publication_authorized"] == false
            && source["verified_raw_rows"] == 432_000
            && preflight["manifest_fingerprint"] == source["manifest_fingerprint"]
            && preflight["manifest"]["epochs"][0]["bootstrap"] == *bootstrap
            && slot_ranges["entries"][1]["epoch"] == 263
            && slot_ranges["entries"][1]["sha256"] == source["candidate_sha256"]
            && bootstrap["slot"] == BOOTSTRAP_263_SLOT
            && bootstrap["size"] == BOOTSTRAP_263_BYTES
            && bootstrap["generation"] == 1_641_012_878_403_786_u64
            && bootstrap["crc32c"] == "ggT7HA=="
            && bootstrap["md5_hash"] == "HgYempdQck0/2yCF456I7w==",
        "epoch 263 immutable bootstrap or source index differs from its qualification"
    );
    Ok(receipt)
}

fn adjacent_230_intake() -> Result<Bound> {
    let readiness = Bound::new(
        "/home/ubuntu/.jetstreamer-private/epoch230-adjacent-sources.20261127T221352Z.gZgDWf/adjacent-replay-readiness.json",
        "21c5f57015042eb21e7a38f7b54e73fd9efc87ab44bdb3bfa4790f6774060bc0",
    );
    let source = readiness.json()?;
    let route = &source["routes"][0];
    let metadata_ref = binding(&route["bootstrap_metadata"])?;
    let metadata = metadata_ref.json()?;
    ensure!(
        source["epoch"] == 230
            && source["publication_authorized"] == false
            && route["bootstrap_slot"] == ADJACENT_230_SLOT
            && route["first_slot"] == ADJACENT_230_SLOT + 1
            && route["last_slot"] == 99_461_591
            && route["bootstrap_payload_bytes"] == ADJACENT_230_BYTES
            && route["bootstrap_uri"] == metadata["storage_url"]
            && metadata["size"] == ADJACENT_230_BYTES
            && metadata["generation"] == "1633495970251676"
            && metadata["crc32c_hash"] == "5gcBCg=="
            && metadata["md5_hash"] == "M2BJKcmEIRupKTRT/LhO6Q==",
        "epoch 230 adjacent bootstrap metadata differs from the pinned copy"
    );
    Ok(readiness)
}

const SUCCESSOR_230_BOOTSTRAP: u64 = 99_516_304;
const SUCCESSOR_230_LAST: u64 = 99_524_336;
const SUCCESSOR_230_BYTES: u64 = 10_454_341_019;
const SUCCESSOR_230_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-window-99516305-99524336-sources-v1/source-window.json",
    "86649e1e3b8de66dadae5e1a97bf18d561f06f99c717ccdaebb7d8b8d7951dc9",
);
const SUCCESSOR_230_METADATA: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-window-99516305-99524336-sources-v1/bootstrap.json",
    "a3e9ec23ec3137d94101c1f61f31d5703e863bc753de779a0d9a1b7981b6de8e",
);

fn successor_230_intake() -> Result<Bound> {
    let source_ref = Bound::new(SUCCESSOR_230_SOURCE.0, SUCCESSOR_230_SOURCE.1);
    let source = source_ref.sealed()?;
    let metadata_ref = Bound::new(SUCCESSOR_230_METADATA.0, SUCCESSOR_230_METADATA.1);
    let bootstrap = metadata_ref.sealed()?;
    let terminal = binding(&source["terminal_metadata"])?.sealed()?;
    let prior = binding(&source["retained_predecessor"])?.sealed()?;
    let poh = binding(&source["retained_predecessor_poh"])?.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch230-successor-hourly-source-window-v1"
            && source["epoch"] == 230
            && source["bootstrap_slot"] == SUCCESSOR_230_BOOTSTRAP
            && source["first_slot"] == SUCCESSOR_230_BOOTSTRAP + 1
            && source["last_slot"] == SUCCESSOR_230_LAST
            && source["slot_positions"] == SUCCESSOR_230_LAST - SUCCESSOR_230_BOOTSTRAP
            && source["original_epoch_root_still_required"] == true
            && source["publication_authorized"] == false
            && source["bootstrap_metadata"] == json!(metadata_ref)
            && prior["guard_drained"] == true && prior["snapshot_verified"] == true
            && prior["last_slot"] == SUCCESSOR_230_BOOTSTRAP
            && prior["checkpoint"] == source["bootstrap_checkpoint"]
            && poh["archive_sha256"] == prior["archive"]["native_sha256"]
            && poh["last_slot"] == SUCCESSOR_230_BOOTSTRAP
            && poh["terminal_blockhash"] == prior["checkpoint"]["last_blockhash"]
            && poh["all_positions_read"] == true && poh["full_poh_verified"] == true
            && bootstrap["bucket"] == "mainnet-beta-ledger-europe-fr2"
            && bootstrap["name"] == "99359376/hourly/snapshot-99516304-CCpNXjpMvVkXW2xNzBHSfNSRc8efttNr3bB3ejex4Q8u.tar.zst"
            && bootstrap["generation"] == "1633495975217451"
            && bootstrap["size"] == SUCCESSOR_230_BYTES
            && bootstrap["crc32c_hash"] == "O2WeJw=="
            && bootstrap["md5_hash"] == "UVcwfYXNlTpu7RU9Ok6cOA=="
            && bootstrap["etag"] == "CKuS4dr+tPMCEAE="
            && terminal["bucket"] == bootstrap["bucket"]
            && terminal["generation"] == "1633495978410053",
        "epoch 230 successor intake differs from the verified predecessor and pinned objects"
    );
    Ok(source_ref)
}

const FOLLOWING_230_BOOTSTRAP: u64 = 99_524_336;
const FOLLOWING_230_LAST: u64 = 99_532_078;
const FOLLOWING_230_BYTES: u64 = 10_448_771_471;
const FOLLOWING_230_POH_RECEIPT_BYTES: u64 = 64 << 20;
const FOLLOWING_230_CPU: &str = "10";
const FOLLOWING_230_EXCLUSIVE: &str = "10,74";
const FOLLOWING_230_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-window-99524337-99532078-source-metadata-v1/source-metadata.json",
    "6edf90ede023650d28c5989645321654aeab17ec3f944dbebdb7ae1303abe878",
);

fn following_230_intake() -> Result<Bound> {
    let reference = Bound::new(FOLLOWING_230_SOURCE.0, FOLLOWING_230_SOURCE.1);
    let source = reference.sealed()?;
    let bootstrap = &source["bootstrap"];
    let terminal = &source["terminal"];
    ensure!(
        source["schema"] == "foundation-epoch230-next-hourly-source-metadata-v1"
            && source["epoch"] == 230
            && source["first_slot"] == FOLLOWING_230_BOOTSTRAP + 1
            && source["last_slot"] == FOLLOWING_230_LAST
            && source["positions"] == FOLLOWING_230_LAST - FOLLOWING_230_BOOTSTRAP
            && source["input_intake_admitted"] == false
            && source["replay_launch_authorized"] == false
            && source["publication_authorized"] == false
            && bootstrap["slot"] == FOLLOWING_230_BOOTSTRAP
            && bootstrap["bucket"] == "mainnet-beta-ledger-europe-fr2"
            && bootstrap["generation"] == "1633495978410053"
            && bootstrap["size"] == FOLLOWING_230_BYTES
            && terminal["slot"] == FOLLOWING_230_LAST
            && terminal["bucket"] == bootstrap["bucket"]
            && terminal["generation"] == "1633495977633831",
        "epoch 230 following intake differs from the authenticated source scope"
    );
    let prior = binding(&source["previous_source"])?.sealed()?;
    let bound_bootstrap = binding(&bootstrap["metadata"])?.sealed()?;
    let bound_terminal = binding(&terminal["metadata"])?.sealed()?;
    for field in ["bucket", "name", "generation", "size", "crc32c_hash", "md5_hash", "etag"] {
        ensure!(
            bootstrap[field] == bound_bootstrap[field] && terminal[field] == bound_terminal[field],
            "epoch 230 source metadata field changed: {field}"
        );
        if field == "size" {
            ensure!(
                prior[field].as_u64().or_else(|| prior[field].as_str()?.parse().ok()) == Some(FOLLOWING_230_BYTES),
                "epoch 230 preceding source length changed"
            );
        } else {
            ensure!(prior[field] == bootstrap[field], "epoch 230 preceding source field changed: {field}");
        }
    }
    Ok(reference)
}

const NEXT_266_BOOTSTRAP: u64 = 114_929_697;
const NEXT_266_PAYLOAD: u64 = 15_514_070_431;
const NEXT_266_CPU: &str = "32";
const NEXT_266_EXCLUSIVE: &str = "32,96";
const NEXT_266_METADATA: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-next-input-metadata-v1/gcs-metadata.json",
    "1403b662c15e1d33b558f77c4f2e7da18b268b005b0ea23d684b57001bb34008",
);

fn next_266_intake() -> Result<Bound> {
    let seam_ref = Bound::new(
        "/var/lib/jetstreamer/horizon266-boundary-account-proof-runtime-v1/private-seam.json",
        "4abaa6a0a424ba2befb221dde64ed8afc107df66e474c5ca5542007c8507dadd",
    );
    let seam = seam_ref.sealed()?;
    let following = binding(&seam["following_terminal"])?.sealed()?;
    let metadata = Bound::new(NEXT_266_METADATA.0, NEXT_266_METADATA.1)
        .sealed()
        .context("read the sealed epoch 266 bootstrap metadata")?;
    let name = "114910768/hourly/snapshot-114929697-BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di.tar.zst";
    let bucket = "mainnet-beta-ledger-us-ny5";
    let generation = "1641767198731933";
    ensure!(
        seam["schema"] == "foundation-epoch266-private-predecessor-overlap-seam-v1"
            && seam["epoch"] == 266
            && seam["publication_authorized"] == false
            && seam["covered_slots"] == json!([114_912_000, NEXT_266_BOOTSTRAP])
            && seam["first_uncovered_slot"] == NEXT_266_BOOTSTRAP + 1
            && following["schema"] == "foundation-epoch266-private-overlap-terminal-evidence-v1"
            && following["producer_drained"] == true
            && following["native_manifest_complete_verified"] == true
            && following["terminal_checkpoint"]["slot"] == NEXT_266_BOOTSTRAP
            && following["terminal_checkpoint"]["accounts_hash"] == "BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di"
            && metadata["bucket"] == bucket && metadata["name"] == name
            && metadata["generation"] == generation
            && metadata["storage_url"] == format!("gs://{bucket}/{name}#{generation}")
            && metadata["size"] == NEXT_266_PAYLOAD && metadata["crc32c_hash"] == "exIgJw=="
            && metadata["md5_hash"] == "8VhGHIp7ijX7haXULetQ0A==" && metadata["etag"] == "CJ3dvLXbpfUCEAE=",
        "epoch 266 next bootstrap metadata differs from the verified private handoff"
    );
    Ok(seam_ref)
}

const SUCCESSOR_266_BOOTSTRAP: u64 = 114_936_474;
const SUCCESSOR_266_LAST: u64 = 114_943_135;
const SUCCESSOR_266_PAYLOAD: u64 = 15_568_220_095;
const SUCCESSOR_266_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114936475-114943135-sources-v1/source-window.json",
    "7da6654f186299cd5911e89ecd84c026c87562c4e95d801d9cffab611529b36a",
);
const SUCCESSOR_266_METADATA: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114936475-114943135-sources-v1/bootstrap-114936474.json",
    "dda3aa43c81acbfb39a11421fda9f0610440f18e005b0e95818919a40dae9f75",
);

fn successor_266_intake() -> Result<Bound> {
    let source_ref = Bound::new(SUCCESSOR_266_SOURCE.0, SUCCESSOR_266_SOURCE.1);
    let source = source_ref.sealed()?;
    let metadata_ref = Bound::new(SUCCESSOR_266_METADATA.0, SUCCESSOR_266_METADATA.1);
    let metadata = metadata_ref.sealed()?;
    let terminal_ref = binding(&source["predecessor_terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let drain = binding(&source["predecessor_drain"])?.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch266-contiguous-private-window-source-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == SUCCESSOR_266_BOOTSTRAP
            && source["first_slot"] == SUCCESSOR_266_BOOTSTRAP + 1
            && source["last_slot"] == SUCCESSOR_266_LAST
            && source["slot_positions"] == SUCCESSOR_266_LAST - SUCCESSOR_266_BOOTSTRAP
            && source["original_epoch_root_still_required"] == true
            && source["publication_authorized"] == false
            && source["bootstrap_metadata"] == json!(metadata_ref)
            && source["bootstrap_generation"] == 1_641_767_207_323_715_u64
            && source["terminal_generation"] == 1_641_767_202_392_427_u64
            && drain["native_terminal"] == json!(terminal_ref)
            && drain["guard_drained"] == true && drain["state"] == "local-segment-committed"
            && terminal["invocation_id"] == drain["invocation_id"]
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["terminal_checkpoint"]["slot"] == SUCCESSOR_266_BOOTSTRAP
            && terminal["terminal_checkpoint"]["accounts_hash"] == "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA"
            && metadata["bucket"] == "mainnet-beta-ledger-us-ny5"
            && metadata["name"] == "114910768/hourly/snapshot-114936474-GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA.tar.zst"
            && metadata["generation"] == "1641767207323715"
            && metadata["size"] == SUCCESSOR_266_PAYLOAD
            && metadata["crc32c_hash"] == "6Y4RtQ==" && metadata["md5_hash"] == "/rST1KqnZcalFjgY/Dz72A=="
            && metadata["etag"] == "CMOQybnbpfUCEAE=",
        "epoch 266 successor intake differs from its verified window and pinned source"
    );
    Ok(source_ref)
}

const FOLLOWING_266_BOOTSTRAP: u64 = 114_943_135;
const FOLLOWING_266_LAST: u64 = 114_949_777;
const FOLLOWING_266_PAYLOAD: u64 = 15_608_791_637;
const FOLLOWING_266_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114943136-114949777-source-prep-v1/source-preparation.json",
    "096832ce48255fd5c05e62d0d3b60b49f7393e4b824b15b9ddefafe80c4f60e9",
);
const FOLLOWING_266_METADATA: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114943136-114949777-source-prep-v1/slot-114943135.json",
    "f3a92c34260bc9e67be3750418e1c55ddb69fa6943596474dd52e2388b694245",
);

fn following_266_intake() -> Result<Bound> {
    let source_ref = Bound::new(FOLLOWING_266_SOURCE.0, FOLLOWING_266_SOURCE.1);
    let source = source_ref.sealed()?;
    let metadata_ref = Bound::new(FOLLOWING_266_METADATA.0, FOLLOWING_266_METADATA.1);
    let metadata = metadata_ref.sealed()?;
    let terminal = binding(&source["terminal_metadata"])?.sealed()?;
    ensure!(
        source["schema"] == "foundation-epoch266-following-window-source-preparation-v1"
            && source["epoch"] == 266
            && source["bootstrap_slot"] == FOLLOWING_266_BOOTSTRAP
            && source["first_slot"] == FOLLOWING_266_BOOTSTRAP + 1
            && source["last_slot"] == FOLLOWING_266_LAST
            && source["positions"] == FOLLOWING_266_LAST - FOLLOWING_266_BOOTSTRAP
            && source["original_epoch_root_still_required"] == true
            && source["publication_authorized"] == false
            && source["bootstrap_metadata"] == json!(metadata_ref)
            && source["prior_registration"]["sha256"] == focused::SUCCESSOR_WINDOW_266_LAUNCH_SHA
            && metadata["bucket"] == "mainnet-beta-ledger-us-ny5"
            && metadata["name"] == "114910768/hourly/snapshot-114943135-6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt.tar.zst"
            && metadata["generation"] == "1641767202392427"
            && metadata["size"] == FOLLOWING_266_PAYLOAD
            && metadata["crc32c_hash"] == "rypupg=="
            && metadata["md5_hash"] == "CVazUKA/x1Ts2GJ6bkvrHA=="
            && metadata["etag"] == "COuSnLfbpfUCEAE="
            && terminal["bucket"] == metadata["bucket"]
            && terminal["name"] == "114910768/hourly/snapshot-114949777-2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd.tar.zst"
            && terminal["generation"] == "1641767200804610",
        "epoch 266 following intake differs from the pinned adjacent source"
    );
    Ok(source_ref)
}

struct Hourly266Intake {
    source_path: &'static str,
    source_sha256: Option<&'static str>,
    predecessor: &'static focused::Focused,
    last: u64,
    payload: u64,
    bootstrap_generation: &'static str,
    terminal_generation: &'static str,
}

const HOURLY_INTAKE_114961313: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114955254-114961313-source-prep-v2/source-preparation.json",
    source_sha256: Some("50e3fb56324d1afa11ec2c82e483ae48fe8de600078c67dc833ffdaad6f5264e"),
    predecessor: &NEXT_HOURLY_266,
    last: 114_961_313,
    payload: 15_684_662_238,
    bootstrap_generation: "1641767205254031",
    terminal_generation: "1641767203640998",
};

const HOURLY_INTAKE_114966869: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114961314-114966869-source-prep-v1/source-preparation.json",
    source_sha256: Some("a275949ee01dbc8e4983feec6c2dac9b34e93d0d30f2946c809f0f9f3b96dc22"),
    predecessor: &WINDOW_114961313,
    last: 114_966_869,
    payload: 15_708_689_022,
    bootstrap_generation: "1641767203640998",
    terminal_generation: "1641767217378506",
};

const HOURLY_INTAKE_114971743: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114966870-114971743-source-prep-v1/packet/source-preparation.json",
    source_sha256: Some("6c92c7bbbc0c0dd6b6573680b6a033c00a9a8c2ecb94ee884ae66c7f727bc01d"),
    predecessor: &WINDOW_114966869,
    last: 114_971_743,
    payload: 15_758_365_841,
    bootstrap_generation: "1641767217378506",
    terminal_generation: "1641767208210212",
};

const HOURLY_INTAKE_114977106: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114971744-114977106-source-prep-v1/packet/source-preparation.json",
    source_sha256: None,
    predecessor: &WINDOW_114971743,
    last: 114_977_106,
    payload: 15_769_535_089,
    bootstrap_generation: "1641767208210212",
    terminal_generation: "1641767208933713",
};

const HOURLY_INTAKE_114982600: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114977107-114982600-source-prep-v1/packet/source-preparation.json",
    source_sha256: None,
    predecessor: &WINDOW_114977106,
    last: 114_982_600,
    payload: 15_803_588_060,
    bootstrap_generation: "1641767208933713",
    terminal_generation: "1641767214660434",
};

const HOURLY_INTAKE_114988960: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114982601-114988960-source-prep-v1/packet/source-preparation.json",
    source_sha256: None,
    predecessor: &WINDOW_114982600,
    last: 114_988_960,
    payload: 15_842_297_251,
    bootstrap_generation: "1641767214660434",
    terminal_generation: "1641767218592431",
};

const HOURLY_INTAKE_114995346: Hourly266Intake = Hourly266Intake {
    source_path: "/var/lib/jetstreamer/horizon266-window-114988961-114995346-source-prep-v1/packet/source-preparation.json",
    source_sha256: None,
    predecessor: &WINDOW_114988960,
    last: 114_995_346,
    payload: 15_874_347_369,
    bootstrap_generation: "1641767218592431",
    terminal_generation: "1641767216635998",
};

fn hourly_266_intake(spec: &Hourly266Intake, observed_sha256: Option<&str>) -> Result<Bound> {
    let source_sha256 = spec.source_sha256.or(observed_sha256)
        .context("provide the sealed epoch 266 source packet SHA-256")?;
    let source = Bound::new(spec.source_path, source_sha256);
    let packet = source.sealed()?;
    let bootstrap = &packet["bootstrap"];
    let terminal = &packet["terminal"];
    let metadata = binding(&bootstrap["metadata"])?.sealed()?;
    let terminal_metadata = binding(&terminal["metadata"])?.sealed()?;
    ensure!(
        packet["schema"] == "foundation-epoch266-sequential-source-preparation-v1"
            && packet["epoch"] == 266
            && packet["first_slot"] == spec.predecessor.last + 1
            && packet["last_slot"] == spec.last
            && packet["original_epoch_root_still_required"] == true
            && packet["publication_authorized"] == false
            && bootstrap["size"] == spec.payload
            && bootstrap["slot"] == spec.predecessor.last
            && terminal["slot"] == spec.last
            && metadata["generation"] == spec.bootstrap_generation
            && terminal_metadata["generation"] == spec.terminal_generation
            && metadata["size"] == spec.payload,
        "epoch 266 hourly intake does not bind the pinned bootstrap and terminal"
    );
    Ok(source)
}

// Use two physical cores from the epoch 271 replay placement. The full
// roster comparison still requires those cores and their siblings to be free.
const BUILD_271_CPUS: &str = "40-41";
const BUILD_271_EXCLUSIVE: &str = "40-41,104-105";
const BUILD_271_DISK: u64 = 6 << 30;
const BUILD_271_MEMORY: u64 = 7 << 30;
const CUSTODY_271_MEMORY: u64 = 80 << 30;
const CUSTODY_271_TMPFS: u64 = 76 << 30;
const CUSTODY_271_DISK: u64 = 64 << 20;
const CUSTODY_271_UNIT: &str = "foundation-271-partial-custody-v1.service";
const CUSTODY_271_ROOT: &str = "/var/lib/jetstreamer/horizon271-partial-custody-v1";

fn verification_tail_build_271() -> Result<Bound> {
    let witness = Bound::new(
        "/var/lib/jetstreamer/horizon271-v1814-signed-boundary-v1/signed-bank-receipt.json",
        "3ff4852e7aacd40f4df4dd155136a4ca25bc46864fce8a6e9ef9f4436dc2ea0e",
    );
    let comparison = witness.sealed()?;
    ensure!(
        comparison["schema"] == "foundation-epoch271-v1814-signed-bank-receipt-v1"
            && comparison["epoch"] == 271
            && comparison["slot"] == 117_072_004
            && comparison["bank_hash_matches"] == true
            && comparison["publication_authorized"] == false,
        "epoch 271 build does not bind the verified feature activation"
    );
    Ok(witness)
}

fn verification_tail_custody_271(n: &mut Native) -> Result<Bound> {
    let drain = capitalization271::codec_retry_drain(n)?;
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon271-v1814-tail-instruction-failure-v1/closed-partial-archive-identity.json",
        "c2c0fd8f7087d94dcd3166deadc9b14b38cbbc8326c43344afd4639defe1baa8",
    );
    let evidence = source.sealed()?;
    let fields = &evidence["source"]["identity"];
    let path = Path::new(text(&evidence["source"], "path")?);
    let (device, inode, bytes, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) =
        identity(path)?;
    ensure!(
        evidence["schema"] == "foundation-epoch271-closed-incomplete-archive-identity-v1"
            && evidence["epoch"] == 271
            && evidence["guard_drain"] == json!(drain)
            && evidence["complete_archive"] == false
            && evidence["checkpoint_resume_qualified"] == false
            && evidence["retirement_authorized"] == false
            && evidence["publication_authorized"] == false
            && path == Path::new(capitalization271::TAIL_RETRY_ROOT)
                .join("output/epoch-271-with-verification-tail.jet")
            && fields["device"] == device && fields["inode"] == inode
            && fields["uid"] == uid && fields["links"] == links
            && fields["mode"] == mode && fields["bytes"] == bytes
            && fields["mtime_ns"].as_i64().map(i128::from)
                == Some(i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns))
            && fields["ctime_ns"].as_i64().map(i128::from)
                == Some(i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns)),
        "epoch 271 custody requires the sealed closed archive inode and exact failure drain"
    );
    Ok(source)
}

fn live_tail_custody_271(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(CUSTODY_271_UNIT, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, CUSTODY_271_UNIT, iid, CUSTODY_271_MEMORY)?;
    let root = Path::new(CUSTODY_271_ROOT);
    let launch_path = root.join("launch.json");
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let launched = launch.sealed()?;
    let admission = binding(&launched["admission"])?;
    let plan = binding(&launched["plan"])?;
    let admitted = admission.sealed()?;
    let image = binding(&admitted["binary"])?;
    let body = plan.sealed()?;
    ensure!(
        launched["schema"] == "foundation-epoch271-partial-custody-launch-v1"
            && owner["AllowedCPUs"] == BUILD_271_CPUS
            && owner["MemorySwapMax"] == "0"
            && admission.path == root.join("admission.json")
            && plan.path == root.join("park.json")
            && admitted["schema"] == "foundation-epoch271-partial-custody-admission-v1"
            && admitted["unit"] == CUSTODY_271_UNIT
            && admitted["source"] == json!(verification_tail_custody_271(n)?)
            && admitted["retirement_authorized"] == false
            && admitted["publication_authorized"] == false
            && body["schema"] == "foundation-epoch271-partial-custody-plan-v1"
            && body["admission"] == json!(admission),
        "epoch 271 private custody admission or plan changed"
    );
    for field in ["Id", "InvocationID", "MainPID", "AllowedCPUs", "MemoryMax", "MemorySwapMax"] {
        ensure!(
            !owner[field].is_null() && launched["actual"][field] == owner[field],
            "epoch 271 custody incarnation changed {field}"
        );
    }
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let expected = [
        image.path.to_str().context("invalid epoch 271 custody executable")?,
        "holding-foundation-271-partial-park",
        plan.path.to_str().context("invalid epoch 271 custody plan path")?,
        "--spec-sha256",
        &plan.sha256,
        "--self-sha256",
        &image.sha256,
    ].join("\0") + "\0";
    ensure!(
        fs::read_link(proc.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 271 custody executable or arguments differ from the admitted invocation"
    );
    Ok(AuxiliaryOwner { launch, owner, memory, ticks })
}

struct Replay296Quote {
    placement: replay296::Placement,
    prior_fit: Bound,
    worker: Bound,
    checkpoint: Bound,
    disk: u64,
    memory: u64,
}

struct ReplayRegistration {
    epoch: u64,
    unit: &'static str,
    receipt: (&'static str, &'static str),
    schema: &'static str,
    node_key: &'static str,
    receipt_disk: u64,
}

struct LiveReplay {
    reference: Bound,
    unit: &'static str,
    owner: Value,
    memory: u64,
    ticks: u64,
    guard_booking: Value,
    receipt_disk: u64,
}

fn full_replay_quote() -> Result<FullReplayQuote> {
    let reference = Bound::new(SIZING_REFERENCE.0, SIZING_REFERENCE.1);
    let profile = reference.sealed()?;
    let inputs = Bound::new(FULL_REPLAY_INPUTS.0, FULL_REPLAY_INPUTS.1);
    let plan = inputs.sealed()?;
    let terminal = binding(&plan["native_bootstrap_terminal"])?.sealed()?;
    ensure!(
        plan["schema"] == "foundation-epoch262-full-replay-input-envelope-v1"
            && plan["epoch"] == EPOCH
            && plan["full_replay_admitted"] == false
            && terminal["epoch"] == EPOCH
            && terminal["native_input_qualified"] == true
            && profile["unit"] == REPLAY_261,
        "epoch 262 full-replay quote inputs changed"
    );
    binding(&plan["replay_node"])?.artifact()?;
    Ok(FullReplayQuote {
        epoch: EPOCH,
        reference,
        inputs,
        working_disk: num(&profile, "maximum_root_physical_bytes")?,
        producer_memory: num(&profile, "maximum_memory_bytes")?,
    })
}

fn replay_296_quote(n: &mut Native, codec: bool) -> Result<Replay296Quote> {
    let placement = if codec {
        replay296::codec_placement()?
    } else {
        replay296::placement()?
    };
    replay296::verify_topology(&placement)?;
    let (worker, checkpoint) = focused::feature_296_terminal(n)?;
    let prior_fit = Bound::new(RECOVERY_296.0, RECOVERY_296.1);
    let prior = prior_fit.sealed()?;
    let sizing = binding(&prior["earlier_full_booking"])?.sealed()?;
    let sizing = &sizing["quote"];
    let disk = num(&prior, "required_disk_bytes")?;
    let memory = num(&prior, "required_memory_bytes")?;
    ensure!(
        prior["epoch"] == 296
            && prior["replay_admitted"] == false
            && disk
                == capacity::add(
                    num(sizing, "maximum_whole_tree_bytes")?,
                    num(sizing, "staging_reserve_bytes")?
                )?
            && memory
                == capacity::add(
                    num(sizing, "memory_max_bytes")?,
                    num(sizing, "guard_memory_bytes")?
                )?,
        "epoch 296 replay sizing or worker evidence changed"
    );
    Ok(Replay296Quote {
        placement,
        prior_fit,
        worker,
        checkpoint,
        disk,
        memory,
    })
}

fn withdrawn_audit(n: &mut Native, booking: &Value) -> Result<Bound> {
    let reference = Bound::new(FOUNDATION_RANGE_HANDOFF.0, FOUNDATION_RANGE_HANDOFF.1);
    let handoff = reference.sealed()?;
    let unit = AUXILIARY[1];
    let reservation = &booking["owners"][unit];
    let owners = handoff["owners"].as_object().context("range handoff owners")?;
    let guards = handoff["periodic_guards"].as_object().context("range handoff guards")?;
    ensure!(
        handoff["schema"] == "foundation-epoch226-suffix-roster-binding-v1"
            && handoff["booking"] == json!(Bound::new(REPLAY_BOOKING.0, REPLAY_BOOKING.1))
            && !owners.contains_key(unit)
            && !guards.contains_key("148")
            && reservation["Id"] == unit
            && reservation["InvocationID"] == WITHDRAWN_AUDIT_INVOCATION
            && reservation["ControlGroup"] == format!("/system.slice/{unit}")
            && reservation["MemoryMax"] == "17179869184",
        "withdrawn auxiliary differs from the original booking or Foundation range handoff"
    );
    let current = n.show_fields(
        unit,
        "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,NRestarts,Triggers,TriggeredBy",
    )?;
    let cgroup = Path::new("/sys/fs/cgroup/system.slice").join(unit);
    check_withdrawn_audit(&current, cgroup.try_exists()?)?;
    Ok(reference)
}

fn check_withdrawn_audit(current: &Value, cgroup_present: bool) -> Result<()> {
    ensure!(
        current["Id"] == AUXILIARY[1]
            && matches!(current["LoadState"].as_str(), Some("loaded" | "not-found"))
            && current["ActiveState"] == "inactive"
            && current["SubState"] == "dead"
            && matches!(current["InvocationID"].as_str(), Some("" | WITHDRAWN_AUDIT_INVOCATION))
            && current["MainPID"] == "0"
            && current["ControlPID"] == "0"
            && current["NRestarts"] == "0"
            && current["Job"] == ""
            && current["ControlGroup"] == ""
            && current["Triggers"] == ""
            && current["TriggeredBy"] == ""
            && !cgroup_present,
        "withdrawn auxiliary still has a process, cgroup, trigger, job, or changed identity"
    );
    Ok(())
}

fn delivery_261_preparation() -> Result<Bound> {
    let reference = Bound::new(DELIVERY_261_PREPARATION.0, DELIVERY_261_PREPARATION.1);
    let preparation = reference.sealed()?;
    let reader_plan = binding(&preparation["reader_plan"])?.sealed()?;
    ensure!(
        preparation["schema"] == "foundation-epoch261-current-reader-preparation-v1"
            && preparation["epoch"] == 261
            && preparation["publication_authorized"] == false
            && reader_plan["schema"] == "horizon-current-reader-plan-v1"
            && reader_plan["threads"] == 8
            && preparation["independent_boundary"] == reader_plan["epoch_expectations"]["261"],
        "epoch 261 delivery preparation changed"
    );
    binding(&preparation["uploader"])?.artifact()?;
    Ok(reference)
}

fn live_delivery(n: &mut Native, epoch: u64, successor: bool, route_258: delivery258::Route) -> Result<(Bound, Value, u64, u64)> {
    let staged_226 = epoch == 226 && successor;
    let (unit, reference) = match epoch {
        226 => (delivery226::unit(staged_226), delivery226::claim(staged_226)?),
        258 => (route_258.unit(), route_258.claim()?),
        252 => (
            delivery252::UPLOADER,
            Bound::new(delivery252::CLAIM, hash(Path::new(delivery252::CLAIM))?),
        ),
        261 => (UPLOAD_261, Bound::new(CLAIM_261.0, CLAIM_261.1)),
        260 => (delivery260::UNIT, delivery260::claim()?),
        262 => (delivery262::UNIT, delivery262::claim()?),
        263 => (delivery263::UNIT, delivery263::claim()?),
        271 => (delivery271::UNIT, delivery271::claim()?),
        _ => bail!("unsupported current-reader delivery epoch {epoch}"),
    };
    let (cpu, memory_cap) = match epoch {
        226 => (delivery226::CPU, delivery226::MEMORY),
        258 => (delivery258::CPUS, delivery258::MEMORY),
        260 => (delivery260::CPUS, delivery260::MEMORY),
        262 => (delivery262::CPUS, delivery262::MEMORY),
        263 => (delivery263::CPUS, delivery263::MEMORY),
        271 => (delivery271::CPUS, delivery271::MEMORY),
        _ => ("24-31", UPLOAD_261_MEMORY),
    };
    let read = |reference: &Bound, leaf| {
        if epoch == 226 {
            delivery226::publication_json(reference, leaf, staged_226)
        } else {
            reference.sealed()
        }
    };
    let claim = read(&reference, "pipeline-claim.json")?;
    let evidence = claim["evidence"]
        .as_array()
        .context("current-reader delivery evidence")?;
    ensure!(evidence.len() == 2, "epoch {epoch} delivery evidence count");
    let booking_ref = binding(&evidence[0])?;
    let booking = read(&booking_ref, "booking.json")?;
    let launch_ref = binding(&evidence[1])?;
    let launch = read(&launch_ref, "launch.json")?;
    let booked_fit = binding(&booking["storage_quote"])?.sealed()?;
    let owner = n.show_fields(unit, OWNER_FIELDS)?;
    let launched = &launch["owner"];
    let invocation = text(&claim, "invocation_id")?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let command = text(&owner, "ExecStart")?;
    let expected_command = text(&claim, "expected_exec_start")?;
    let command_matches = if staged_226 || matches!(epoch, 263 | 271) || (epoch == 258 && route_258 != delivery258::Route::Initial) {
        delivery226::same_live_command(command, expected_command)?
    } else {
        command == expected_command
    };
    ensure!(
        claim["epoch"] == epoch
            && claim["unit"] == unit
            && claim["phase"] == "upload-readback"
            && booking["schema"] == format!("foundation-epoch{epoch}-delivery-booking-v1")
            && booking["epoch"] == epoch
            && booking["unit"] == unit
            && booked_fit["capacity"]["fits"] == true
            && (match epoch {
                226 => delivery226::booked(&booking, &booked_fit, &launch, staged_226)?,
                258 => delivery258::booked(&booking, &booked_fit, &launch, route_258)?,
                260 => delivery260::booked(&booking, &booked_fit, &launch)?,
                262 => delivery262::booked(&booking, &booked_fit, &launch)?,
                263 => delivery263::booked(&booking, &booked_fit, &launch)?,
                271 => delivery271::booked(&booking, &booked_fit, &launch)?,
                _ => {
                    booking["staging_copy_required"] == false
                        && booked_fit["capacity"]["candidate_disk_bytes"] == UPLOAD_261_DISK
                        && booked_fit["delivery_quote"]["delivery_memory_max_bytes"] == memory_cap
                }
            })
            && launch["schema"]
                == format!("foundation-epoch{epoch}-current-reader-delivery-launch-v1")
            && (epoch == 261
                || (booking_ref.path == reference.path.with_file_name("booking.json")
                    && launch_ref.path == reference.path.with_file_name("launch.json")))
            && binding(&launch["booking"])? == booking_ref
            && launch["process_start_ticks"] == ticks
            && owner["AllowedCPUs"] == cpu
            && launched["ExecStart"] == expected_command
            && command_matches,
        "epoch {epoch} delivery booking or live invocation changed"
    );
    for field in [
        "Id",
        "InvocationID",
        "MainPID",
        "ControlGroup",
    ] {
        ensure!(
            owner[field] == launched[field],
            "epoch {epoch} delivery changed {field}"
        );
    }
    if epoch == 226 {
        // The launch receipt records the process identity after checking its
        // kernel limits. Its capacity booking supplies the expected limits.
        let cg = Path::new("/sys/fs/cgroup/system.slice").join(unit);
        ensure!(
            units::parse_cpu_list(&fs::read_to_string(cg.join("cpuset.cpus.effective"))?)?
                == units::parse_cpu_list(cpu)?,
            "epoch 226 effective uploader CPUs changed"
        );
    } else {
        for field in ["AllowedCPUs", "MemoryMax"] {
            ensure!(
                owner[field] == launched[field],
                "epoch {epoch} delivery changed {field}"
            );
        }
    }
    if epoch == 263 {
        delivery263::active_mount(pid, &booking)?;
    }
    if epoch == 271 {
        delivery271::active_mount(pid, &booking)?;
    }
    let memory = live::finite_owner(&owner, unit, invocation, memory_cap)?;
    Ok((reference, owner, memory, ticks))
}

fn live_replay(n: &mut Native, spec: &ReplayRegistration) -> Result<LiveReplay> {
    let ReplayRegistration {
        epoch,
        unit,
        receipt,
        schema,
        node_key,
        receipt_disk,
    } = *spec;
    let reference = if receipt.1.is_empty() {
        let path = Path::new(receipt.0);
        trusted_parents(path)?;
        Bound::new(path, hash(path)?)
    } else {
        Bound::new(receipt.0, receipt.1)
    };
    let registered = reference.sealed()?;
    let profile_ref = binding(&registered["profile"])?;
    let profile = profile_ref.sealed()?;
    let admission = binding(&registered["admission"])?.sealed()?;
    let handoff = binding(&registered["handoff"])?.sealed()?;
    let admitted_fit = binding(&admission["roster"])?.sealed()?;
    let (node, root, cap, memory_cap, cpus) = if matches!(unit, replay296::UNIT | replay296::CODEC_UNIT) {
        replay296::check_live_binding(
            n,
            &registered,
            &admission,
            &admitted_fit,
            &profile_ref,
            &profile,
        )?;
        (
            binding(&profile["node"])?,
            &profile["run_root"],
            num(&profile["requested_cap"], "whole_tree_bytes")?,
            num(&profile["requested_cap"], "producer_memory_bytes")?,
            replay296::CPUS,
        )
    } else {
        let inputs_ref = binding(&profile["inputs"])?;
        match epoch {
            253 | 256 => ensure!(
                profile_ref.sha256 == (if epoch == 253 { replay253::PROFILE_SHA } else { replay256::PROFILE_SHA })
                    && admitted_fit["schema"] == (if epoch == 253 { replay253::ROSTER_SCHEMA } else { replay256::ROSTER_SCHEMA })
                    && admitted_fit["full_replay_quote"]["inputs"] == json!(inputs_ref)
                    && registered["profile"] == admission["profile"],
                "epoch {epoch} registered profile or quote differs"
            ),
            replay258::EPOCH => replay258::check_live_binding(
                &registered,
                &profile,
                &admission,
                &admitted_fit,
                &inputs_ref,
            )?,
            replay260::EPOCH => {
                replay260::check_live_binding(&registered, &admission, &admitted_fit, &inputs_ref)?
            }
            _ => {}
        }
        let node = if epoch == replay263::EPOCH {
            replay263::check_live_binding(
                &registered,
                &profile_ref,
                &profile,
                &admission,
                &admitted_fit,
                &inputs_ref,
            )?
        } else {
            let inputs = inputs_ref.sealed()?;
            binding(if epoch == replay258::EPOCH {
                &inputs["inputs"][node_key]
            } else {
                &inputs[node_key]
            })?
        };
        (
            node,
            &profile["worker_root"],
            num(&profile, "maximum_root_physical_bytes")?,
            num(&profile, "maximum_memory_bytes")?,
            text(&profile, "allowed_cpus")?,
        )
    };
    node.artifact()?;
    let owner = n.show_fields(unit, OWNER_FIELDS)?;
    let invocation = text(&registered, "invocation_id")?;
    let pid: u64 = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let running = fs::metadata(format!("/proc/{pid}/exe"))?;
    let sealed = fs::metadata(&node.path)?;
    let sample_ref = binding(&registered["active_guard"])?;
    let sample = sample_ref.json()?;
    let guard_plan_ref = Bound::new(text(&sample, "plan")?, text(&sample, "plan_sha256")?);
    let guard_plan = guard_plan_ref.sealed()?;
    if matches!(unit, replay253::UNIT | replay256::UNIT | replay263::UNIT | replay296::UNIT | replay296::CODEC_UNIT) {
        let cg = Path::new("/sys/fs/cgroup/system.slice").join(unit);
        ensure!(
            units::parse_cpu_list(&fs::read_to_string(cg.join("cpuset.cpus.effective"))?)?
                == units::parse_cpu_list(cpus)?,
            "epoch {epoch} effective producer CPUs changed"
        );
        let argv = profile["argv"]
            .as_array()
            .with_context(|| format!("epoch {epoch} replay arguments"))?;
        let mut expected_argv = Vec::new();
        for argument in argv {
            expected_argv
                .extend_from_slice(argument.as_str().context("replay argument")?.as_bytes());
            expected_argv.push(0);
        }
        ensure!(
            fs::read(format!("/proc/{pid}/cmdline"))? == expected_argv
                && handoff["admission"] == registered["admission"]
                && handoff["guard_plan"] == json!(guard_plan_ref),
            "epoch {epoch} replay command or handoff differs from the bound invocation"
        );
    }
    let floor = num(&admission, "guard_minimum_free_bytes")?;
    ensure!(
        registered["schema"] == schema
            && registered["epoch"] == epoch
            && registered["unit"] == unit
            && registered["main_pid"] == pid
            && registered["run_root"] == *root
            && registered["run_root"] == guard_plan["worker_root"]
            && handoff["ready"] == false
            && handoff["producer"] == unit
            && handoff["invocation_id"] == invocation
            && admission["schema"] == format!("foundation-epoch{epoch}-full-replay-admission-v1")
            && admission["epoch"] == epoch
            && admission["publication_authorized"] == false
            && (if matches!(epoch, 253 | 256) {
                &admitted_fit["full_replay_quote"]["guard_minimum_free_bytes"]
            } else {
                &admitted_fit["capacity"]["guard_floor_bytes"]
            }) == &json!(floor)
            && admitted_fit["capacity"]["fits"] == true
            && admitted_fit["capacity"]["candidate_disk_bytes"]
                == capacity::add(cap, receipt_disk)?
            && admitted_fit["capacity"]["candidate_total_memory_bytes"]
                == capacity::add(memory_cap, capacity::add(CONTROLLER_MEMORY, 1 << 30)?)?
            && owner["AllowedCPUs"] == cpus
            && (running.dev(), running.ino()) == (sealed.dev(), sealed.ino()),
        "epoch {epoch} replay booking or live invocation changed"
    );
    let memory = live::finite_owner(&owner, unit, invocation, memory_cap)?;
    Ok(LiveReplay {
        reference,
        unit,
        owner,
        memory,
        ticks,
        guard_booking: json!({"sample":sample_ref,"floor_bytes":floor,"cap_bytes":cap}),
        receipt_disk,
    })
}

fn latest_completion() -> Result<Bound> {
    let mut latest = None;
    for entry in fs::read_dir(FLEET_ROOT)? {
        let entry = entry?;
        let name = entry.file_name();
        let Some(generation) = name
            .to_str()
            .and_then(|name| name.strip_prefix(FLEET_PREFIX))
        else {
            continue;
        };
        let Ok(generation) = generation.parse::<u64>() else {
            continue;
        };
        let completion = entry.path().join("completion.json");
        if completion.try_exists()? && latest.as_ref().is_none_or(|(last, _)| generation > *last) {
            latest = Some((generation, completion));
        }
    }
    let (_, path) = latest.context("Foundation cadence has no accepted fleet")?;
    Ok(Bound::new(&path, hash(&path)?))
}

fn replay_261_guard_drained(n: &mut Native) -> Result<()> {
    let timer = n.show_fields(TIMER_261, "ActiveState,Job")?;
    let service = n.show_fields(GUARD_261, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(service["ActiveState"].as_str(), Some("inactive" | "failed"))
            && service["MainPID"] == "0"
            && service["ControlGroup"] == ""
            && service["Job"] == "",
        "epoch 261 protective timer and service have not drained"
    );
    Ok(())
}

fn terminal_replay_261(n: &mut Native, booking: &Value) -> Result<Option<Value>> {
    let current = n.show_fields(REPLAY_261, "ActiveState")?;
    if current["ActiveState"] == "active" {
        return Ok(None);
    }
    let (collector, terminal) = if let Some(custody) = retired261::terminal()? {
        custody
    } else {
        let collector = Bound::new(TERMINAL_261_COLLECTOR.0, TERMINAL_261_COLLECTOR.1);
        collector.artifact()?;
        let terminal = serde_json::from_slice(&n.run(TERMINAL_261_COLLECTOR.0, &["--epoch261"])?)?;
        collector.artifact()?;
        (collector, terminal)
    };
    ensure!(
        terminal["schema"] == "foundation-epoch261-committed-cohort-source-v1"
            && terminal["state"] == "local-cohort-committed"
            && terminal["epoch"] == 261
            && terminal["unit"] == REPLAY_261
            && terminal["invocation_id"] == booking["owners"][REPLAY_261]["InvocationID"]
            && terminal["publication_authorized"] == false,
        "epoch 261 terminal does not match the booked replay"
    );
    replay_261_guard_drained(n)?;
    Ok(Some(json!({"collector":collector,"terminal":terminal})))
}

fn terminal_extract_226(n: &mut Native, booking: &Value, proof: &Bound) -> Result<()> {
    ensure!(
        proof.path == Path::new(DRAIN_226),
        "foreign extraction drain"
    );
    let terminal = proof.sealed()?;
    let launch_ref = Bound::new(LAUNCH_226.0, LAUNCH_226.1);
    let launch = launch_ref.sealed()?;
    let handoff = binding(&terminal["handoff"])?.sealed()?;
    ensure!(
        terminal["schema"] == "foundation-epoch226-extraction-success-drain-v1"
            && terminal["epoch"] == 226
            && terminal["prefix_retained"] == true
            && terminal["suffix_started"] == false
            && terminal["producer"]["Id"] == EXTRACT_226
            && terminal["producer"]["Result"] == "success"
            && terminal["after"]["broker"]["Id"] == BROKER_226
            && handoff["launch"] == json!(launch_ref)
            && launch["invocation_id"] == booking["owners"][EXTRACT_226]["InvocationID"]
            && launch["broker_invocation_id"] == booking["owners"][BROKER_226]["InvocationID"],
        "epoch 226 drain is outside the booked extraction"
    );
    let timer = n.show_fields(TIMER_226, "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "epoch 226 extraction timer has not drained"
    );
    for unit in [EXTRACT_226, BROKER_226, GUARD_226] {
        let state = n.show_fields(
            unit,
            "ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result",
        )?;
        ensure!(
            matches!(state["ActiveState"].as_str(), Some("inactive" | "failed"))
                && state["MainPID"] == "0"
                && state["ControlPID"] == "0"
                && state["ControlGroup"] == ""
                && state["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
            "epoch 226 extraction owner {unit} has not drained"
        );
        if unit == EXTRACT_226 || unit == BROKER_226 {
            ensure!(
                state["InvocationID"] == ""
                    || state["InvocationID"] == booking["owners"][unit]["InvocationID"],
                "epoch 226 extraction owner {unit} was replaced"
            );
        }
    }
    Ok(())
}

fn terminal_replay_230(n: &mut Native, booking: &Value) -> Result<Option<Bound>> {
    let producer = n.show_fields(
        REPLAY_230,
        "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,NRestarts,Result,ExecMainStatus",
    )?;
    if producer["ActiveState"] == "active" {
        return Ok(None);
    }
    let proof = Bound::new(TERMINAL_230.0, TERMINAL_230.1);
    let closed = proof.sealed()?;
    let invocation = &booking["owners"][REPLAY_230]["InvocationID"];
    let timer = n.show_fields("horizon-230-middle-protective-v1.timer", "Id,LoadState,ActiveState,SubState,InvocationID,Job")?;
    let guard = n.show_fields(
        "horizon-230-middle-protective-v1.service",
        "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job",
    )?;
    let exact_failure = reaped230::failed(&producer, invocation);
    let removed_after_reboot = if producer["LoadState"] == "not-found" {
        let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
        let system_slice = Path::new("/sys/fs/cgroup/system.slice");
        reaped230::matches(&closed, invocation, &producer, &guard, &timer, boot.trim())
            && !system_slice.join(REPLAY_230).try_exists()?
            && !system_slice.join("horizon-230-middle-protective-v1.service").try_exists()?
    } else {
        false
    };
    ensure!(
        closed["schema"] == "foundation-epoch230-middle-execution-mismatch-terminal-v1"
            && closed["epoch"] == 230
            && closed["producer"]["Id"] == REPLAY_230
            && &closed["producer"]["InvocationID"] == invocation
            && &closed["manager_event"]["INVOCATION_ID"] == invocation
            && closed["diagnostics_retained"] == true
            && closed["physical_reclamation_bytes"] == 0
            && (exact_failure || removed_after_reboot)
            && timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(guard["ActiveState"].as_str(), Some("inactive" | "failed"))
            && guard["MainPID"] == "0"
            && guard["ControlGroup"] == ""
            && guard["Job"] == "",
        "epoch 230 failed replay and protective guard do not match the recorded drain"
    );
    Ok(Some(proof))
}

// A producer can finish between the accepted observation and a new admission.
// Credit only this exact, closed diagnostic on the original observation's chain.
fn drain_first_7871(n: &mut Native, fleet: &mut Value) -> Result<Option<Bound>> {
    const TERMINAL: (&str, &str) = (
        "/var/lib/jetstreamer/horizon230-first-7871-runtime-v1/terminal.json",
        "16d546332a37fccd20a7b2609908288b426276a01908c6e255db886aba6ea8d2",
    );
    const REGISTRATION: (&str, &str) = (
        "/var/lib/jetstreamer/horizon230-first-7871-runtime-v1/cadence-registration.json",
        "837bca79f370c14e6345fa1f36af77ec43e8575c111bdacbfab111b1a96d7b0e",
    );
    const IID: &str = "02b7dd1683d24efbabf6b5c2f8ff6a43";
    let rows = fleet["active"].as_array_mut().context("Foundation active roster")?;
    let Some(index) = rows.iter().position(|row| {
        row["epoch"] == 230 && row["producer"]["Id"] == FIRST_7871_230.unit
    }) else {
        return Ok(None);
    };
    if !Path::new(TERMINAL.0).try_exists()? {
        return Ok(None);
    }
    let terminal_ref = Bound::new(TERMINAL.0, TERMINAL.1);
    let terminal = terminal_ref.sealed()?;
    let row = &rows[index];
    let invocation = &row["producer"]["InvocationID"];
    ensure!(
        row["phase"] == "diagnostic-qualification"
            && invocation == IID
            && row["launch_receipt"] == REGISTRATION.0
            && row["launch_receipt_sha256"] == REGISTRATION.1
            && terminal["schema"] == "foundation-epoch230-first-7871-terminal-v1"
            && terminal["unit"] == FIRST_7871_230.unit
            && terminal["invocation_id"] == IID
            && terminal["manager_event"]["INVOCATION_ID"] == IID
            && terminal["state"] == "local-segment-committed"
            && terminal["guard_drained"] == true
            && terminal["first_slot"] == 99_437_434_u64
            && terminal["last_slot"] == 99_445_304_u64
            && terminal["archive"]["independent_sha256"]
                == terminal["archive"]["native_sha256"],
        "the epoch 230 terminal phase does not bind the sampled producer"
    );
    let archived = &terminal["archive"];
    let path = Path::new(text(archived, "path")?);
    let metadata = fs::symlink_metadata(path)?;
    ensure!(
        metadata.is_file()
            && metadata.len() == num(&archived["identity"], "length")?
            && metadata.ino() == num(&archived["identity"], "inode")?
            && metadata.dev() == num(&archived["identity"], "device")?,
        "the retained epoch 230 segment changed after terminal verification"
    );
    let fields = "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job";
    let producer = n.show_fields(FIRST_7871_230.unit, fields)?;
    let guard = n.show_fields(FIRST_7871_230.guard, fields)?;
    let timer = format!("{}.timer", FIRST_7871_230.guard.trim_end_matches(".service"));
    let timer = n.show_fields(&timer, "ActiveState,Job")?;
    for (name, state) in [(FIRST_7871_230.unit, &producer), (FIRST_7871_230.guard, &guard)] {
        ensure!(
            matches!(state["ActiveState"].as_str(), Some("inactive" | "failed"))
                && state["MainPID"] == "0"
                && state["ControlPID"] == "0"
                && state["ControlGroup"] == ""
                && state["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice").join(name).try_exists()?,
            "the closed epoch 230 scope still has a live unit or cgroup: {name}"
        );
    }
    ensure!(
        producer["ActiveState"] == "inactive"
            && matches!(producer["InvocationID"].as_str(), Some("" | IID))
            && timer["ActiveState"] == "inactive"
            && timer["Job"] == "",
        "the recorded epoch 230 producer or timer changed"
    );
    rows.remove(index);
    Ok(Some(terminal_ref))
}

fn historical_non_guard_disk(booking: &Value, total_field: &str) -> Result<u64> {
    let guards = booking["guard_growth"].as_object().context("prior growth reservations")?;
    let (floor, growth) = guards.values().try_fold((0_u64, 0_u64), |(floor, growth), row| {
        Ok::<_, anyhow::Error>((
            floor.max(num(row, "floor_bytes")?),
            capacity::add(growth, num(row, "remaining_growth_bytes")?)?,
        ))
    })?;
    ensure!(floor >= checkpoint227::MINIMUM_FREE, "historical Foundation floor missing");
    num(booking, total_field)?
        .checked_sub(capacity::add(floor, growth)?)
        .context("prior protection arithmetic changed")
}

fn inherited_disk_parts(booking: &Value, initial: &Value, delivery: &Value) -> Result<(u64, u64)> {
    // The first delivery booking held the old epoch 230 tail's whole
    // tmpfs cap. v342 carried the occupied part after replacing its growth.
    let tail = &initial["guard_growth"]["230"];
    let tail_allocated = num(tail, "allocated_bytes")?;
    let delivery_reserve = num(delivery, "receipt_scratch_maximum_bytes")?;
    let previous = historical_non_guard_disk(initial, "protected_disk_bytes")?;
    ensure!(
        num(tail, "cap_bytes")? == capacity::add(tail_allocated, num(tail, "remaining_growth_bytes")?)?
            && previous == capacity::add(PUBLICATION_WORKSPACE_DISK, tail_allocated)?
            && historical_non_guard_disk(booking, "full_protection_bytes")?
                == capacity::add(previous, delivery_reserve)?,
        "historical Foundation disk reservations no longer decompose into their exact owners"
    );
    Ok((tail_allocated, delivery_reserve))
}

#[test]
fn historical_inherited_disk_keeps_publication_workspace_and_distinguishes_delivery() {
    let floor = checkpoint227::MINIMUM_FREE;
    let old_tail = 68_637_569_024_u64;
    let old_remaining = 81_362_430_976_u64;
    let receipt_scratch = 1_u64 << 30;
    let mut initial = json!({
        "protected_disk_bytes": floor + 10 + 150_000_000_000_u64 + PUBLICATION_WORKSPACE_DISK,
        "guard_growth": {
            "226": {"floor_bytes":floor,"remaining_growth_bytes":10},
            "230": {"floor_bytes":2_u64 << 30,"cap_bytes":150_000_000_000_u64,
                "allocated_bytes":old_tail,"remaining_growth_bytes":old_remaining},
        }
    });
    let booking = json!({
        "full_protection_bytes": floor + 20 + PUBLICATION_WORKSPACE_DISK + old_tail + receipt_scratch,
        "guard_growth": {"226":{"floor_bytes":floor,"remaining_growth_bytes":20}}
    });
    let delivery = json!({"receipt_scratch_maximum_bytes":receipt_scratch});
    assert_eq!(
        inherited_disk_parts(&booking, &initial, &delivery).unwrap(),
        (old_tail, receipt_scratch),
    );
    initial["guard_growth"]["230"]["allocated_bytes"] = json!(old_tail - 1);
    assert!(inherited_disk_parts(&booking, &initial, &delivery).is_err());
}

fn final_tail_230_closed(n: &mut Native, initial: &Value) -> Result<Bound> {
    let terminal = Bound::new(FINAL_TAIL_230_TERMINAL.0, FINAL_TAIL_230_TERMINAL.1);
    let closed = terminal.sealed()?;
    let sample = binding(&initial["guard_growth"]["230"]["sample"])?.json()?;
    let invocation = text(&sample, "producer_invocation_id")?;
    ensure!(
        closed["schema"] == "foundation-epoch230-final-tail-terminal-v1"
            && closed["epoch"] == 230
            && closed["invocation_id"] == invocation
            && closed["manager_exit"]["INVOCATION_ID"] == invocation
            && closed["manager_exit"]["UNIT"] == FINAL_TAIL_230_UNIT
            && closed["producer"]["ActiveState"] == "inactive"
            && closed["producer"]["Result"] == "success"
            && closed["producer"]["ExecMainStatus"] == "0"
            && closed["guard_timer"]["ActiveState"] == "inactive"
            && closed["publication_authorized"] == false
            && sample["producer"]["cgroup"] == format!("/system.slice/{FINAL_TAIL_230_UNIT}")
            && sample["root_physical_observation"]["first"]["physical_bytes"]
                == initial["guard_growth"]["230"]["allocated_bytes"],
        "epoch 230 final-tail closure differs from the historical disk booking"
    );
    for unit in [FINAL_TAIL_230_UNIT, "horizon-230-final-tail-protective-v1.service"] {
        let current = n.show_fields(unit, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?;
        ensure!(
            matches!(current["ActiveState"].as_str(), Some("inactive" | "failed"))
                && current["MainPID"] == "0"
                && current["ControlPID"] == "0"
                && current["ControlGroup"] == ""
                && current["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice").join(unit).try_exists()?,
            "the historical epoch 230 final-tail scope still has a live actor: {unit}"
        );
    }
    let timer = n.show_fields("horizon-230-final-tail-protective-v1.timer", "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "the historical epoch 230 final-tail timer is not drained"
    );
    Ok(terminal)
}

fn terminal_delivery_257(n: &mut Native, booking: &Value, fleet: &Value) -> Result<Option<Bound>> {
    let state = n.show_fields(
        UPLOAD_257,
        "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,NRestarts,Result",
    )?;
    if state["ActiveState"] == "active" {
        return Ok(None);
    }
    let terminal = Bound::new(TERMINAL_UPLOAD_257.0, TERMINAL_UPLOAD_257.1);
    if !terminal.path.try_exists()? {
        return Ok(None);
    }
    let completion = terminal.sealed()?;
    let claim = binding(&completion["claim"])?.sealed()?;
    let handoff = Bound::new(HANDOFF_UPLOAD_257.0, HANDOFF_UPLOAD_257.1).sealed()?;
    let finished = &handoff["terminal"]["finished"];
    // The uploader and status verifier write root-private 0600 receipts.
    let archive = binding(&completion["archive"])?.json()?;
    let deletion = binding(&completion["deletion"])?.json()?;
    let invocation = text(&booking["owners"][UPLOAD_257], "InvocationID")?;
    let entry = fleet["inventory"]["entries"]
        .as_array()
        .context("Foundation inventory")?
        .iter()
        .find(|row| row["epoch"] == 257)
        .context("missing epoch 257 inventory row")?;
    ensure!(
        state["ActiveState"] == "inactive"
            && matches!(state["InvocationID"].as_str(), Some(id) if id.is_empty() || id == invocation)
            && state["MainPID"] == "0"
            && state["ControlPID"] == "0"
            && state["ControlGroup"] == ""
            && state["Job"] == ""
            && state["NRestarts"] == "0"
            && state["Result"] == "success"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UPLOAD_257)
                .exists(),
        "epoch 257 delivery owner has not drained"
    );
    ensure!(
        completion["ready"] == true
            && completion["capacity_released"] == false
            && completion["local_retirement_authorized"] == false
            && claim["epoch"] == 257
            && claim["unit"] == UPLOAD_257
            && claim["invocation_id"] == invocation
            && handoff["claim"] == completion["claim"]
            && handoff["archive"] == completion["archive"]
            && finished["UNIT"] == UPLOAD_257
            && finished["INVOCATION_ID"] == invocation
            && finished["_PID"] == "1"
            && finished["_UID"] == "0"
            && finished["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && archive["epoch"] == 257
            && archive["remote_sha256_readback"] == true
            && deletion["binding"]["archive_receipt"] == completion["archive"]
            && deletion["authenticated_ready_pair_after"] == true
            && deletion["authenticated_status_absent_after"] == true
            && entry["state"] == "ready-pair"
            && entry["archive_length"] == archive["archive_length"]
            && entry["archive_etag"] == archive["archive_etag"]
            && entry["archive_metadata_sha256"] == archive["archive_sha256"]
            && entry["sidecar_sha256"] == archive["archive_sha256"],
        "epoch 257 completion does not match the booked upload and ready pair"
    );
    Ok(Some(terminal))
}

/// The fleet records a guarded root-cohort singleton as a qualification while its
/// node is warming or replaying. Both reported owners must be the actual node.
fn sampled_singleton_qualification(row: &Value, epoch: u64, unit: &str, owner: &Value) -> Result<bool> {
    let root = match (epoch, unit) {
        (253, replay253::UNIT) => replay253::ROOT,
        (256, replay256::UNIT) => replay256::ROOT,
        _ => return Ok(false),
    };
    if row["phase"] != "qualification" {
        return Ok(false);
    }
    ensure!(row["scratch_path"] == root, "singleton fleet scratch path differs");
    live::same_owner(&row["controller"], owner)?;
    live::same_owner(&row["producer"], owner)?;
    Ok(true)
}

fn fleet_roster<'a>(
    fleet: &'a Value,
    booking: &Value,
    released: &BTreeMap<u64, &str>,
    deliveries: &BTreeMap<u64, (Bound, Value, u64, u64)>,
    live_replays: &BTreeMap<u64, LiveReplay>,
) -> Result<BTreeMap<u64, &'a Value>> {
    let rows = fleet["active"]
        .as_array()
        .context("Foundation active roster")?;
    let booked = booking["owners"]
        .as_object()
        .context("Foundation booked owners")?;
    let mut roster = BTreeMap::new();
    let mut observed_deliveries = BTreeSet::new();
    let mut observed_replays = BTreeSet::new();
    for row in rows {
        let epoch = num(row, "epoch")?;
        if matches!(epoch, 226 | 252 | 258 | 260 | 261 | 262 | 263 | 271) && row["phase"] == "upload-readback" {
            let (_, owner, _, _) = deliveries
                .get(&epoch)
                .with_context(|| format!("unbooked epoch {epoch} delivery in fleet"))?;
            ensure!(
                observed_deliveries.insert(epoch),
                "duplicate epoch {epoch} delivery in fleet"
            );
            live::same_owner(&row["unit"], owner)?;
            continue;
        }
        if let Some(replay) = live_replays.get(&epoch) {
            let phase = if sampled_singleton_qualification(row, epoch, replay.unit, &replay.owner)? {
                "qualification"
            } else if replay.unit == split227::UNIT {
                ensure!(
                    epoch == 227 && row["ordinary_replay_claim"] == false,
                    "split epoch 227 must remain a bounded private replay"
                );
                "bounded-replay"
            } else if checkpoint227::by_unit(replay.unit).is_some() {
                ensure!(
                    epoch == 227 && row["ordinary_replay_claim"] == false,
                    "epoch 227 checkpoint must remain a private qualification"
                );
                "diagnostic-qualification"
            } else if demotion229::by_unit(replay.unit).is_some() {
                ensure!(epoch == 229 && row["ordinary_replay_claim"] == false,
                    "epoch 229 demotion must remain a bounded private replay");
                "diagnostic-qualification"
            } else if matches!(epoch, 226 | 230) || capitalization271::SCOPES.iter().any(|scope| scope.unit == replay.unit)
                || SCOPES.iter().any(|spec| spec.unit == replay.unit)
            {
                "diagnostic-qualification"
            } else {
                "replay"
            };
            ensure!(
                row["phase"] == phase
                    && (focused::first_hourly(replay.unit).is_none() || row["ordinary_replay_claim"] == false)
                    && observed_replays.insert(epoch),
                "unexpected or duplicate epoch {epoch} phase in fleet"
            );
            live::same_owner(&row["producer"], &replay.owner)?;
            continue;
        }
        let owner = match (epoch, text(row, "phase")?) {
            (226, "private-held-extraction")
            | (230, "diagnostic-qualification")
            | (252 | 261 | 288, "replay") => &row["producer"],
            (257, "upload-readback") => &row["unit"],
            _ => bail!("unregistered Foundation peer {epoch}"),
        };
        let unit = text(owner, "Id")?;
        let previous = booked
            .get(unit)
            .context("unbooked Foundation fleet owner")?;
        ensure!(
            owner["InvocationID"] == previous["InvocationID"]
                && owner["MainPID"] == previous["MainPID"]
                && owner["ControlGroup"] == previous["ControlGroup"]
                && roster.insert(epoch, owner).is_none(),
            "Foundation owner changed or duplicated for epoch {epoch}"
        );
    }
    ensure!(
        observed_deliveries
            .iter()
            .all(|epoch| !roster.contains_key(epoch)),
        "duplicate current-reader delivery phases in fleet"
    );
    ensure!(
        !live_replays
            .get(&230)
            .is_some_and(|replay| replay.unit == vote_boundary::UNIT)
            || observed_replays.contains(&230),
        "epoch 230 diagnostic is missing from the accepted fleet"
    );
    ensure!(
        !live_replays.contains_key(&226) || observed_replays.contains(&226),
        "epoch 226 suffix is missing from the accepted fleet"
    );
    let missing: BTreeMap<_, _> = released
        .iter()
        .filter_map(|(&epoch, &unit)| (!roster.contains_key(&epoch)).then_some((epoch, unit)))
        .collect();
    ensure!(
        roster.keys().copied().eq([226, 230, 252, 257, 261, 288]
            .into_iter()
            .filter(|epoch| !missing.contains_key(epoch))),
        "incomplete Foundation live roster"
    );
    let selected: BTreeSet<_> = roster
        .values()
        .map(|owner| text(owner, "Id"))
        .collect::<Result<_>>()?;
    ensure!(
        selected.len() == roster.len()
            && booked.keys().map(String::as_str).collect::<BTreeSet<_>>()
                == selected
                    .into_iter()
                    .chain(AUXILIARY)
                    .chain(missing.into_values())
                    .collect(),
        "missing or duplicate Foundation capacity booking"
    );
    Ok(roster)
}

fn physical_stop_288(n: &mut Native, booking: &Value) -> Result<Option<Bound>> {
    if !Path::new(STOP_288.0).try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(STOP_288.0, STOP_288.1);
    let stopped = reference.sealed()?;
    let launch = binding(&stopped["launch"])?.sealed()?;
    let trip = binding(&stopped["guard_trip"])?.sealed()?;
    let invocation = text(&stopped, "invocation_id")?;
    let pid = text(&booking["owners"][REPLAY_288], "MainPID")?.parse::<u64>()?;
    ensure!(
        stopped["schema"] == "foundation-epoch288-physical-budget-stop-v1"
            && stopped["epoch"] == 288 && stopped["unit"] == REPLAY_288
            && stopped["guard_drained"] == true && stopped["publication_authorized"] == false
            && launch["unit"] == REPLAY_288 && launch["invocation_id"] == invocation
            && booking["owners"][REPLAY_288]["InvocationID"] == invocation
            && trip["producer_invocation_id"] == invocation && trip["producer"]["pid"] == pid
            && trip["trip_reason"] == "root-physical-budget" && trip["producer_stop_enabled"] == true
            && trip["root_physical_observation"]["exceeds_budget"] == true
            && trip["plan_sha256"] == launch["guard_plan"]["sha256"]
            && stopped["pid1_stop"]["UNIT"] == REPLAY_288
            && stopped["pid1_stop"]["INVOCATION_ID"] == invocation
            && stopped["pid1_stop"]["_PID"] == "1",
        "epoch 288 stop does not match the booked invocation and guard"
    );
    focused::drained(n, REPLAY_288, "horizon-288-full-shrink-debt-protective-v1", invocation)?;
    Ok(Some(reference))
}

// The quote and its regression test share this production resource calculation.
fn retained264_114156709_quote_resources(spec: &focused::Focused) -> Result<(u64, u64)> {
    ensure!(spec.unit == retained264_114156709::UNIT, "foreign E264 successor quote");
    Ok((retained264_114156709::TREE + retained264_114156709::SAMPLING + disk230::RECEIPTS,
        retained264_114156709::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY))
}

#[cfg(test)]
mod roster_tests {
    #[test]
    fn retained264_114156709_production_cli_reaches_the_exact_scope() -> Result<()> {
        use super::*;
        let flag = std::ffi::OsStr::new("--retained264-114156709-disk-quote");
        assert_eq!(flag, std::ffi::OsStr::new(retained264_114156709::FLAG));
        assert!(controller_for_command(Some(flag), &mut std::iter::empty())?.is_none());
        let scope = focused_for_command(flag).context("successor production dispatch missing")?;
        assert_eq!(scope.unit, retained264_114156709::UNIT);
        assert_eq!(scope.profile().sha256, retained264_114156709::PROFILE_SHA);
        assert_eq!(scope.guard, retained264_114156709::GUARD);
        assert_eq!(scope.cpus, "28-33");
        assert!(six_cpu_hourly_producer(scope.unit));
        assert!(sampled_ext4_guard(scope.guard));
        let hourly = focused::first_hourly(scope.unit).context("successor terminal owner missing")?;
        assert_eq!(hourly.terminal_unit, retained264_114156709::TERMINAL);
        assert_eq!((hourly.guard_cpu, hourly.terminal_cpu), (34, 35));
        check_first_hourly_placement(hourly, "28-35")?;
        assert!(check_first_hourly_placement(hourly, "28-34").is_err());
        for old in [retained264_114149276_retry::FLAG, retained264_114149276_startup3::FLAG] {
            let old = std::ffi::OsStr::new(old);
            assert!(controller_for_command(Some(old), &mut std::iter::empty())?.is_none());
            assert_ne!(focused_for_command(old).context("retained old route")?.unit, scope.unit);
        }
        for wrong in ["--retained264-114156708-disk-quote", "--retained264-114156709-startup3-disk-quote"] {
            let wrong = std::ffi::OsStr::new(wrong);
            assert!(controller_for_command(Some(wrong), &mut std::iter::empty()).is_err());
            assert!(focused_for_command(wrong).is_none());
        }
        Ok(())
    }

    #[test]
    fn retained264_114156709_production_quote_charges_all_lifecycle_owners() -> Result<()> {
        use super::*;
        let scope = focused_for_command(std::ffi::OsStr::new(retained264_114156709::FLAG))
            .context("successor production dispatch missing")?;
        let (disk, memory) = retained264_114156709_quote_resources(scope)?;
        assert_eq!(disk, (714_u64 << 30) + (128_u64 << 20));
        assert_eq!(memory, 175_556_788_224_u64);
        assert_eq!(scope.producer_memory, 160_u64 << 30);
        assert_eq!(scope.control_memory(), 2_u64 << 30);
        assert_eq!(disk230::CONTROLLER_MEMORY, 512_u64 << 20);
        assert_ne!(memory, 174_483_046_400_u64);
        assert!(retained264_114156709_quote_resources(&focused::RETAINED_114149276_STARTUP3_264).is_err());
        assert!(retained264_114156709_quote_resources(&focused::RETAINED_114149276_RETRY_264).is_err());
        Ok(())
    }
    #[test]
    fn retained231_99958116_quote_charges_the_four_producers_guard_and_watcher() -> Result<()> {
        use super::*;
        let flag = std::ffi::OsStr::new("--retained231-99958116-quote");
        assert!(controller_for_command(Some(flag), &mut std::iter::empty())?.is_none());
        let spec = focused_for_command(flag).context("retained epoch 231 quote")?;
        let watcher = &focused::RETAINED_99958116_231_WATCHER;
        assert_eq!(spec.unit, retained231_99958116::UNIT);
        assert_eq!(watcher.replay.unit, spec.unit);
        assert!(spec.is_hourly_231() && focused::first_hourly(spec.unit).is_none());
        assert_eq!(spec.cpus, "16-19");
        assert_eq!((watcher.guard_cpu, watcher.terminal_cpu), (26, 27));
        let mut reserved = units::parse_cpu_list(spec.cpus)?;
        assert!(reserved.insert(26) && reserved.insert(27));
        assert_eq!(reserved, units::parse_cpu_list(watcher.all_cpus)?);
        let quote = json!({"cpu_affinity": reserved});
        let width = retained_231_quote_width(spec.unit);
        assert_eq!(width, 6);
        assert_eq!(units::affinity_width(&quote, width)?, "16 17 18 19 26 27");
        assert!(units::affinity_width(&quote, 8).is_err());
        assert!(units::affinity_width(&json!({"cpu_affinity":[16,17,18,19,26]}), width).is_err());
        let physical = units::parse_cpu_list(watcher.exclusive)?;
        assert_eq!(physical, units::parse_cpu_list("16-19,26-27,80-83,90-91")?);
        replay296::verify_cpu_group(watcher.all_cpus, &physical)?;
        for cpu in &physical {
            assert!(require_disjoint_cpus(231, &physical, "other", &json!({"AllowedCPUs":cpu.to_string()})).is_err());
        }
        let old = &focused::RETAINED_99950049_231_WATCHER;
        let old_width = retained_231_quote_width(old.replay.unit);
        assert_eq!(old_width, 8);
        let old_quote = json!({"cpu_affinity":units::parse_cpu_list(old.all_cpus)?});
        units::affinity_width(&old_quote, old_width)?;
        assert!(units::affinity_width(&old_quote, width).is_err());
        assert!(units::affinity_width(&quote, old_width).is_err());
        Ok(())
    }

    #[test]
    fn retry231_99958116_quote_charges_the_four_producers_guard_and_watcher() -> Result<()> {
        use super::*;
        let flag = std::ffi::OsStr::new("--retained231-99958116-retry-quote");
        assert!(controller_for_command(Some(flag), &mut std::iter::empty())?.is_none());
        let spec = focused_for_command(flag).context("retained epoch 231 quote")?;
        let watcher = &focused::RETAINED_99958116_RETRY_231_WATCHER;
        assert_eq!(spec.unit, retained231_99958116_retry::UNIT);
        assert_eq!(watcher.replay.unit, spec.unit);
        assert!(spec.is_hourly_231() && focused::first_hourly(spec.unit).is_none());
        assert_eq!(spec.cpus, "16-19");
        assert_eq!((watcher.guard_cpu, watcher.terminal_cpu), (26, 27));
        let mut reserved = units::parse_cpu_list(spec.cpus)?;
        assert!(reserved.insert(26) && reserved.insert(27));
        assert_eq!(reserved, units::parse_cpu_list(watcher.all_cpus)?);
        let quote = json!({"cpu_affinity": reserved});
        let width = retained_231_quote_width(spec.unit);
        assert_eq!(width, 6);
        assert_eq!(units::affinity_width(&quote, width)?, "16 17 18 19 26 27");
        assert!(units::affinity_width(&quote, 8).is_err());
        assert!(units::affinity_width(&json!({"cpu_affinity":[16,17,18,19,26]}), width).is_err());
        let physical = units::parse_cpu_list(watcher.exclusive)?;
        assert_eq!(physical, units::parse_cpu_list("16-19,26-27,80-83,90-91")?);
        replay296::verify_cpu_group(watcher.all_cpus, &physical)?;
        for cpu in &physical {
            assert!(require_disjoint_cpus(231, &physical, "other", &json!({"AllowedCPUs":cpu.to_string()})).is_err());
        }
        let old = &focused::RETAINED_99950049_231_WATCHER;
        let old_width = retained_231_quote_width(old.replay.unit);
        assert_eq!(old_width, 8);
        let old_quote = json!({"cpu_affinity":units::parse_cpu_list(old.all_cpus)?});
        units::affinity_width(&old_quote, old_width)?;
        assert!(units::affinity_width(&old_quote, width).is_err());
        assert!(units::affinity_width(&quote, old_width).is_err());
        Ok(())
    }

    #[test]
    fn startup264_production_cli_dispatch_preserves_retry_and_rejects_unknown() -> Result<()> {
        use super::*;
        let production = std::ffi::OsStr::new("--retained264-114149276-startup3-disk-quote");
        assert_eq!(production, std::ffi::OsStr::new(retained264_114149276_startup3::FLAG));
        assert!(controller_for_command(Some(production), &mut std::iter::empty())?.is_none());
        let actual = focused_for_command(production).context("missing production quote dispatch")?;
        assert_eq!(actual.unit, retained264_114149276_startup3::UNIT);
        assert_eq!(actual.profile().sha256, retained264_114149276_startup3::PROFILE_SHA);
        assert_eq!(actual.cpus, "28-33");
        assert_eq!(actual.guard, retained264_114149276_startup3::GUARD);
        let retry = std::ffi::OsStr::new(retained264_114149276_retry::FLAG);
        assert!(controller_for_command(Some(retry), &mut std::iter::empty())?.is_none());
        assert_eq!(focused_for_command(retry).context("retry route missing")?.unit, retained264_114149276_retry::UNIT);
        let bad = std::ffi::OsStr::new("--retained264-114149276-startup4-disk-quote");
        assert!(controller_for_command(Some(bad), &mut std::iter::empty()).is_err());
        assert!(focused_for_command(bad).is_none());
        Ok(())
    }


    #[test]
    fn sixth_229_98994104_production_cpu_quote_and_guard_route_are_exact() -> Result<()> {
        use super::*;
        let scope = focused::first_hourly(sixth229_98994104::UNIT).context("sixth 229 scope")?;
        let selected = units::parse_cpu_list(scope.replay.cpus)?;
        assert!(six_cpu_hourly_producer(scope.replay.unit));
        assert_eq!(selected, units::parse_cpu_list("0-5")?);
        units::affinity_width(&json!({"cpu_affinity":selected}), 6)?;
        assert!(units::affinity_width(&json!({"cpu_affinity":selected}), 4).is_err());
        check_first_hourly_placement(scope, scope.all_cpus)?;
        assert!(check_first_hourly_placement(scope, "0-5").is_err());
        assert_eq!(scope.all_cpus, "0-7");
        assert_eq!(scope.guard_cpu, 6);
        assert_eq!(scope.terminal_cpu, 7);
        assert_eq!(scope.terminal_cores, "7,71");
        assert!(sampled_ext4_guard(scope.replay.guard));
        assert_eq!(scope.replay.scratch_cap, 256 << 30);
        assert_eq!(scope.replay.producer_memory, 192 << 30);
        assert_eq!(scope.replay.receipt_disk, 128 << 20);
        assert_eq!(sixth229_98994104::SAMPLING, 10 << 30);
        let physical = units::parse_cpu_list(scope.exclusive)?;
        assert_eq!(physical, units::parse_cpu_list("0-7,64-71")?);
        replay296::verify_cpu_group(scope.all_cpus, &physical)?;
        for cpu in ["0", "5", "6", "7", "64", "69", "70", "71"] {
            let owner = json!({"AllowedCPUs":cpu});
            assert!(require_disjoint_cpus(229, &physical, "other", &owner).is_err());
        }
        require_disjoint_cpus(229, &physical, "other", &json!({"AllowedCPUs":"8-15,72-79"}))?;
        let old = focused::first_hourly(fifth229_98994104::UNIT).context("fifth 229 scope")?;
        assert!(!six_cpu_hourly_producer(old.replay.unit));
        assert!(!six_cpu_hourly_producer("foreign"));
        assert_eq!(old.replay.cpus, "0-3");
        check_first_hourly_placement(old, "0-5")?;
        assert!(check_first_hourly_placement(old, scope.all_cpus).is_err());
        Ok(())
    }
    #[test]
    fn retained_229_99001853_production_cpu_quote_and_guard_route_are_exact() -> Result<()> {
        use super::*;
        let scope = focused::first_hourly(retained229_99001853::UNIT).context("retained 99001853 scope")?;
        let selected = units::parse_cpu_list(scope.replay.cpus)?;
        assert!(six_cpu_hourly_producer(scope.replay.unit));
        assert_eq!(selected, units::parse_cpu_list("0-5")?);
        units::affinity_width(&json!({"cpu_affinity":selected}), 6)?;
        assert!(units::affinity_width(&json!({"cpu_affinity":selected}), 4).is_err());
        check_first_hourly_placement(scope, scope.all_cpus)?;
        assert!(check_first_hourly_placement(scope, "0-5").is_err());
        assert_eq!(scope.all_cpus, "0-7");
        assert_eq!(scope.guard_cpu, 6);
        assert_eq!(scope.terminal_cpu, 7);
        assert_eq!(scope.terminal_cores, "7,71");
        assert!(sampled_ext4_guard(scope.replay.guard));
        assert_eq!(scope.replay.scratch_cap, 384 << 30);
        assert_eq!(scope.replay.producer_memory, 192 << 30);
        assert_eq!(scope.replay.receipt_disk, 128 << 20);
        assert_eq!(retained229_99001853::SAMPLING, 10 << 30);
        let physical = units::parse_cpu_list(scope.exclusive)?;
        assert_eq!(physical, units::parse_cpu_list("0-7,64-71")?);
        replay296::verify_cpu_group(scope.all_cpus, &physical)?;
        for cpu in ["0", "5", "6", "7", "64", "69", "70", "71"] {
            let owner = json!({"AllowedCPUs":cpu});
            assert!(require_disjoint_cpus(229, &physical, "other", &owner).is_err());
        }
        require_disjoint_cpus(229, &physical, "other", &json!({"AllowedCPUs":"8-15,72-79"}))?;
        let old = focused::first_hourly(fifth229_98994104::UNIT).context("fifth 229 scope")?;
        assert!(!six_cpu_hourly_producer(old.replay.unit));
        assert!(!six_cpu_hourly_producer("foreign"));
        assert_eq!(old.replay.cpus, "0-3");
        check_first_hourly_placement(old, "0-5")?;
        assert!(check_first_hourly_placement(old, scope.all_cpus).is_err());
        Ok(())
    }
    #[test]
    fn postincident_229_99001853_production_cpu_quote_and_guard_route_are_exact() -> Result<()> {
        use super::*;
        let scope = focused::first_hourly(retained229_99001853_v5::UNIT).context("retained 99001853 scope")?;
        let selected = units::parse_cpu_list(scope.replay.cpus)?;
        assert!(six_cpu_hourly_producer(scope.replay.unit));
        assert_eq!(selected, units::parse_cpu_list("0-5")?);
        units::affinity_width(&json!({"cpu_affinity":selected}), 6)?;
        assert!(units::affinity_width(&json!({"cpu_affinity":selected}), 4).is_err());
        check_first_hourly_placement(scope, scope.all_cpus)?;
        assert!(check_first_hourly_placement(scope, "0-5").is_err());
        assert_eq!(scope.all_cpus, "0-7");
        assert_eq!(scope.guard_cpu, 6);
        assert_eq!(scope.terminal_cpu, 7);
        assert_eq!(scope.terminal_cores, "7,71");
        assert!(sampled_ext4_guard(scope.replay.guard));
        assert_eq!(scope.replay.scratch_cap, 384 << 30);
        assert_eq!(scope.replay.producer_memory, 192 << 30);
        assert_eq!(scope.replay.receipt_disk, 128 << 20);
        assert_eq!(retained229_99001853_v5::SAMPLING, 10 << 30);
        let physical = units::parse_cpu_list(scope.exclusive)?;
        assert_eq!(physical, units::parse_cpu_list("0-7,64-71")?);
        replay296::verify_cpu_group(scope.all_cpus, &physical)?;
        for cpu in ["0", "5", "6", "7", "64", "69", "70", "71"] {
            let owner = json!({"AllowedCPUs":cpu});
            assert!(require_disjoint_cpus(229, &physical, "other", &owner).is_err());
        }
        require_disjoint_cpus(229, &physical, "other", &json!({"AllowedCPUs":"8-15,72-79"}))?;
        let old = focused::first_hourly(fifth229_98994104::UNIT).context("fifth 229 scope")?;
        assert!(!six_cpu_hourly_producer(old.replay.unit));
        assert!(!six_cpu_hourly_producer("foreign"));
        assert_eq!(old.replay.cpus, "0-3");
        check_first_hourly_placement(old, "0-5")?;
        assert!(check_first_hourly_placement(old, scope.all_cpus).is_err());
        Ok(())
    }

    #[test]
    fn retained_266_115161723_production_cpu_quote_and_guard_route_are_exact() -> Result<()> {
        use super::*;
        let scope = focused::first_hourly(retained266_115161723::UNIT).context("registered scope")?;
        let selected = units::parse_cpu_list(fixed_266_producer_cpus(scope.replay.unit).context("producer CPUs")?)?;
        assert!(six_cpu_hourly_producer(scope.replay.unit));
        units::affinity_width(&json!({"cpu_affinity":selected}), 6)?;
        assert_eq!(selected, units::parse_cpu_list("56-61")?);
        check_first_hourly_placement(scope, scope.all_cpus)?;
        let physical = units::parse_cpu_list(scope.exclusive)?;
        replay296::verify_cpu_group(scope.all_cpus, &physical)?;
        assert_eq!(scope.all_cpus, "56-63");
        assert_eq!(scope.guard_cpu, 62);
        assert_eq!(scope.terminal_cpu, 63);
        assert!(sampled_ext4_guard(scope.replay.guard));
        assert!(!sampled_ext4_guard("foreign"));
        assert_eq!(scope.replay.scratch_cap, 160 << 30);
        assert_eq!(scope.replay.producer_memory, 192 << 30);
        assert_eq!(retained266_115161723::SAMPLING, 10 << 30);
        assert_eq!(fixed_266_producer_cpus(retained266_115155416::UNIT), Some(retained266_115155416::CPUS));
        assert!(fixed_266_producer_cpus("foreign").is_none());
        assert!(units::affinity_width(&json!({"cpu_affinity":selected}), 10).is_err());
        assert!(check_first_hourly_placement(scope, "56-65").is_err());
        Ok(())
    }
    #[test]
    fn retained_266_115167580_production_cpu_quote_and_guard_route_are_exact() -> Result<()> {
        use super::*;
        let scope = focused::first_hourly(retained266_115167580::UNIT).context("registered scope")?;
        let selected = units::parse_cpu_list(fixed_266_producer_cpus(scope.replay.unit).context("producer CPUs")?)?;
        assert!(six_cpu_hourly_producer(scope.replay.unit));
        units::affinity_width(&json!({"cpu_affinity":selected}), 6)?;
        assert_eq!(selected, units::parse_cpu_list("56-61")?);
        check_first_hourly_placement(scope, scope.all_cpus)?;
        let physical = units::parse_cpu_list(scope.exclusive)?;
        replay296::verify_cpu_group(scope.all_cpus, &physical)?;
        assert_eq!(scope.all_cpus, "56-63");
        assert_eq!(scope.guard_cpu, 62);
        assert_eq!(scope.terminal_cpu, 63);
        assert!(sampled_ext4_guard(scope.replay.guard));
        assert!(!sampled_ext4_guard("foreign"));
        assert_eq!(scope.replay.scratch_cap, 208 << 30);
        assert_eq!(scope.replay.producer_memory, 192 << 30);
        assert_eq!(retained266_115167580::SAMPLING, 10 << 30);
        assert_eq!(fixed_266_producer_cpus(retained266_115161723::UNIT), Some(retained266_115161723::CPUS));
        assert!(fixed_266_producer_cpus("foreign").is_none());
        assert!(units::affinity_width(&json!({"cpu_affinity":selected}), 10).is_err());
        assert!(check_first_hourly_placement(scope, "56-65").is_err());
        Ok(())
    }
    #[test]
    fn retained_266_115174703_production_cpu_quote_and_guard_route_are_exact() -> Result<()> {
        use super::*;
        let scope = focused::first_hourly(retained266_115174703::UNIT).context("registered scope")?;
        let selected = units::parse_cpu_list(fixed_266_producer_cpus(scope.replay.unit).context("producer CPUs")?)?;
        assert!(six_cpu_hourly_producer(scope.replay.unit));
        units::affinity_width(&json!({"cpu_affinity":selected}), 6)?;
        assert_eq!(selected, units::parse_cpu_list("56-61")?);
        check_first_hourly_placement(scope, scope.all_cpus)?;
        let physical = units::parse_cpu_list(scope.exclusive)?;
        replay296::verify_cpu_group(scope.all_cpus, &physical)?;
        assert_eq!(scope.all_cpus, "56-63");
        assert_eq!(scope.guard_cpu, 62);
        assert_eq!(scope.terminal_cpu, 63);
        assert!(sampled_ext4_guard(scope.replay.guard));
        assert!(!sampled_ext4_guard("foreign"));
        assert_eq!(scope.replay.scratch_cap, 272 << 30);
        assert_eq!(scope.replay.producer_memory, 224 << 30);
        assert_eq!(retained266_115174703::SAMPLING, 10 << 30);
        assert_eq!(fixed_266_producer_cpus(retained266_115167580::UNIT), Some(retained266_115167580::CPUS));
        assert!(fixed_266_producer_cpus("foreign").is_none());
        assert!(units::affinity_width(&json!({"cpu_affinity":selected}), 10).is_err());
        assert!(check_first_hourly_placement(scope, "56-65").is_err());
        Ok(())
    }

    #[test]
    fn root_singleton_qualification_requires_both_matching_owners_and_scratch() {
        use super::*;
        let owner = json!({"Id":replay256::UNIT,"InvocationID":"b".repeat(32),"MainPID":"123",
            "ControlGroup":format!("/system.slice/{}",replay256::UNIT),"NRestarts":"0","Result":"success",
            "LoadState":"loaded","ActiveState":"active","SubState":"running",
            "ExecStart":"{ path=/node ; argv[]=/node 256 ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=123 ; code=(null) ; status=0/0 }"});
        let row = json!({"phase":"qualification","scratch_path":replay256::ROOT,"controller":owner,"producer":owner});
        assert!(sampled_singleton_qualification(&row, 256, replay256::UNIT, &owner).unwrap());
        for key in ["controller", "producer"] {
            let mut changed = row.clone();
            changed[key]["InvocationID"] = json!("c".repeat(32));
            assert!(sampled_singleton_qualification(&changed, 256, replay256::UNIT, &owner).is_err());
        }
        let mut foreign = row.clone();
        foreign["scratch_path"] = json!(replay253::ROOT);
        assert!(sampled_singleton_qualification(&foreign, 256, replay256::UNIT, &owner).is_err());
        assert!(!sampled_singleton_qualification(&row, 253, replay256::UNIT, &owner).unwrap());
    }
    #[test]
    fn epoch_288_tail_charges_bootstrap_copy_and_tree_together() {
        use super::*;

        let outside_tree = TAIL_BOOTSTRAP_288_BYTES + BOOTSTRAP_COPY_OVERHEAD + DISK_RECEIPTS;
        assert_eq!(
            tail_replay_288_disk(TAIL_REPLAY_288_TRIAL_TREE_BYTES).unwrap(),
            TAIL_REPLAY_288_TRIAL_TREE_BYTES + outside_tree
        );
        assert_eq!(
            tail_replay_288_disk(TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES).unwrap(),
            TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES + outside_tree
        );
    }
    use super::*;

    #[test]
    fn withdrawn_audit_requires_the_booked_unit_fully_drained() {
        let mut terminal = json!({
            "Id": AUXILIARY[1], "LoadState": "not-found", "ActiveState": "inactive",
            "SubState": "dead", "InvocationID": "", "ControlGroup": "", "Job": "",
            "ControlPID": "0", "MainPID": "0", "NRestarts": "0", "Triggers": "", "TriggeredBy": "",
        });
        assert!(check_withdrawn_audit(&terminal, false).is_ok());
        terminal["LoadState"] = json!("loaded");
        terminal["InvocationID"] = json!(WITHDRAWN_AUDIT_INVOCATION);
        assert!(check_withdrawn_audit(&terminal, false).is_ok());
        assert!(check_withdrawn_audit(&terminal, true).is_err());
        for (field, value) in [
            ("Id", "another.service"),
            ("InvocationID", "another-invocation"),
            ("MainPID", "123"),
            ("ControlPID", "234"),
            ("ControlGroup", "/system.slice/stale"),
            ("Job", "12"),
            ("NRestarts", "1"),
            ("ActiveState", "activating"),
            ("TriggeredBy", "handoff.timer"),
            ("Triggers", "guard.service"),
        ] {
            let mut changed = terminal.clone();
            changed[field] = json!(value);
            assert!(check_withdrawn_audit(&changed, false).is_err(), "{field}");
        }
    }

    #[test]
    #[ignore = "requires the Foundation range handoff and local systemd"]
    fn withdrawn_audit_uses_the_pinned_foundation_handoff() -> Result<()> {
        let root = tempfile::tempdir()?;
        let mut native = Native { root: root.path().to_owned(), counter: 0, deadline: None };
        let booking = Bound::new(REPLAY_BOOKING.0, REPLAY_BOOKING.1).sealed()?;
        assert_eq!(
            withdrawn_audit(&mut native, &booking)?,
            Bound::new(FOUNDATION_RANGE_HANDOFF.0, FOUNDATION_RANGE_HANDOFF.1),
        );
        Ok(())
    }

    #[test]
    fn epoch258_cpu_selection_respects_booked_replay_and_delivery_owners() {
        let cpus = units::parse_cpu_list(replay258::CPUS).unwrap();
        assert_eq!(cpus.len(), 8);
        let live260 = json!({"AllowedCPUs": "56-63"});
        assert!(require_disjoint_cpus(258, &cpus, replay260::UNIT, &live260).is_ok());
        let stale_template = units::parse_cpu_list("56-63").unwrap();
        let overlap = require_disjoint_cpus(258, &stale_template, replay260::UNIT, &live260)
            .unwrap_err()
            .to_string();
        assert!(overlap.contains(replay260::UNIT));
        assert!(
            require_disjoint_cpus(
                258,
                &cpus,
                "another-owner",
                &json!({"AllowedCPUs": "47-48"})
            )
            .is_err()
        );
        assert!(require_disjoint_cpus(258, &cpus, "unknown-owner", &json!({})).is_err());
    }

    #[test]
    fn funded_replay_can_leave_the_observer_only_after_validated_terminal() {
        let mut owners = serde_json::Map::new();
        let mut rows = Vec::new();
        for (epoch, phase) in [
            (226, "private-held-extraction"),
            (230, "diagnostic-qualification"),
            (252, "replay"),
            (257, "upload-readback"),
            (261, "replay"),
            (288, "replay"),
        ] {
            let unit = match epoch {
                226 => EXTRACT_226.to_owned(),
                252 => delivery252::REPLAY.to_owned(),
                257 => UPLOAD_257.to_owned(),
                261 => REPLAY_261.to_owned(),
                _ => format!("test-{epoch}.service"),
            };
            let owner = json!({"Id":unit,"InvocationID":format!("invocation-{epoch}"),
                "MainPID":epoch.to_string(),"ControlGroup":format!("/test/{epoch}")});
            owners.insert(unit, owner.clone());
            rows.push(json!({"epoch":epoch,"phase":phase,"producer":owner,"unit":owner}));
        }
        for unit in AUXILIARY {
            owners.insert(unit.to_owned(), Value::Null);
        }
        let booking = json!({"owners": owners});
        let before = json!({"active":rows});
        let none = BTreeMap::new();
        let first = BTreeMap::from([(261, REPLAY_261)]);
        let both = BTreeMap::from([(226, EXTRACT_226), (261, REPLAY_261)]);
        let live_replays = BTreeMap::new();
        let deliveries = BTreeMap::new();
        assert!(fleet_roster(&before, &booking, &none, &deliveries, &live_replays).is_ok());
        assert!(fleet_roster(&before, &booking, &both, &deliveries, &live_replays).is_ok());

        for (epoch, unit) in [(260, delivery260::UNIT), (263, delivery263::UNIT)] {
            let delivery = json!({
                "Id": unit,
                "LoadState": "loaded",
                "InvocationID": format!("delivery-{epoch}-invocation"),
                "MainPID": epoch.to_string(),
                "ActiveState": "active",
                "SubState": "running",
                "NRestarts": "0",
                "Result": "success",
                "ControlGroup": format!("/test/delivery-{epoch}"),
                "ExecStart": format!("{{ path=/uploader ; argv[]=/uploader {epoch} ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid={epoch} ; code=(null) ; status=0/0 }}"),
            });
            let mut delivery_sample = before.clone();
            delivery_sample["active"].as_array_mut().unwrap().push(json!({
                "epoch": epoch, "phase": "upload-readback", "unit": delivery,
            }));
            let booked_delivery = BTreeMap::from([(
                epoch,
                (Bound::new(format!("/test/delivery-{epoch}.json"), "test"), delivery, 0, 0),
            )]);
            assert!(fleet_roster(&delivery_sample, &booking, &none, &booked_delivery, &live_replays).is_ok());
            assert!(fleet_roster(&delivery_sample, &booking, &none, &deliveries, &live_replays).is_err());
            delivery_sample["active"].as_array_mut().unwrap().last_mut().unwrap()["unit"]["InvocationID"] =
                json!("changed-invocation");
            assert!(fleet_roster(&delivery_sample, &booking, &none, &booked_delivery, &live_replays).is_err());
        }

        rows.retain(|row| row["epoch"] != 261);
        let after = json!({"active":rows});
        assert!(fleet_roster(&after, &booking, &none, &deliveries, &live_replays).is_err());
        assert!(fleet_roster(&after, &booking, &first, &deliveries, &live_replays).is_ok());

        rows.retain(|row| row["epoch"] != 226);
        let after = json!({"active":rows});
        assert!(fleet_roster(&after, &booking, &first, &deliveries, &live_replays).is_err());
        assert!(fleet_roster(&after, &booking, &both, &deliveries, &live_replays).is_ok());

        rows.retain(|row| row["epoch"] != 257);
        let after = json!({"active":rows});
        assert!(fleet_roster(&after, &booking, &both, &deliveries, &live_replays).is_err());
        let after_delivery =
            BTreeMap::from([(226, EXTRACT_226), (257, UPLOAD_257), (261, REPLAY_261)]);
        assert!(
            fleet_roster(
                &after,
                &booking,
                &after_delivery,
                &deliveries,
                &live_replays
            )
            .is_ok()
        );

        rows.retain(|row| row["epoch"] != 252);
        let after = json!({"active":rows});
        assert!(
            fleet_roster(
                &after,
                &booking,
                &after_delivery,
                &deliveries,
                &live_replays
            )
            .is_err()
        );
        let mut all_released = after_delivery;
        all_released.insert(252, delivery252::REPLAY);
        assert!(fleet_roster(&after, &booking, &all_released, &deliveries, &live_replays).is_ok());

        let successor = json!({"Id":suffix226::UNIT,"InvocationID":"suffix-invocation",
            "MainPID":"1226","ControlGroup":"/test/226-suffix","NRestarts":"0","Result":"success",
            "LoadState":"loaded","ActiveState":"active","SubState":"running",
            "ExecStart":"{ path=/node ; argv[]=/node 226 ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=1226 ; code=(null) ; status=0/0 }"});
        let live_suffix = BTreeMap::from([(
            226,
            LiveReplay {
                reference: Bound::new("/test/226-suffix.json", "test"),
                unit: suffix226::UNIT,
                owner: successor.clone(),
                memory: 0,
                ticks: 0,
                guard_booking: Value::Null,
                receipt_disk: DISK_RECEIPTS,
            },
        )]);
        assert!(fleet_roster(&after, &booking, &all_released, &deliveries, &live_suffix).is_err());
        rows.push(json!({"epoch":226,"phase":"diagnostic-qualification","producer":successor}));
        let handoff = json!({"active":rows});
        assert!(fleet_roster(&handoff, &booking, &all_released, &deliveries, &live_suffix).is_ok());
        all_released.remove(&226);
        assert!(
            fleet_roster(&handoff, &booking, &all_released, &deliveries, &live_suffix).is_err()
        );

        let mut split = live_suffix[&226].owner.clone();
        split["Id"] = json!(split227::UNIT);
        split["InvocationID"] = json!("epoch227-split-invocation");
        let registered = BTreeMap::from([(
            227,
            LiveReplay {
                reference: Bound::new("/test/227-split.json", "test"),
                unit: split227::UNIT,
                owner: split.clone(),
                memory: 0,
                ticks: 0,
                guard_booking: Value::Null,
                receipt_disk: split227::EXTERNAL_EVIDENCE,
            },
        )]);
        let mut split_sample = before.clone();
        let rows = split_sample["active"].as_array_mut().unwrap();
        rows.push(json!({
            "epoch":227,"phase":"bounded-replay","ordinary_replay_claim":false,"producer":split
        }));
        assert!(fleet_roster(&split_sample, &booking, &none, &deliveries, &registered).is_ok());
        assert!(fleet_roster(&split_sample, &booking, &none, &deliveries, &live_replays).is_err());
        split_sample["active"].as_array_mut().unwrap().last_mut().unwrap()["phase"] = json!("replay");
        assert!(fleet_roster(&split_sample, &booking, &none, &deliveries, &registered).is_err());
    }
}

// The retained quote includes the producer, guard and terminal watcher.
fn retained_231_quote_width(unit: &str) -> usize {
    if [retained231_99958116::UNIT, retained231_99958116_retry::UNIT].contains(&unit) { 6 } else { 8 }
}

fn check_first_hourly_placement(scope: &focused::FirstHourly, all_cpus: &str) -> Result<()> {
    let placement = units::parse_cpu_list(all_cpus)?;
    let width = if scope.replay.unit == disk230::UNIT {
        11
    } else if six_cpu_hourly_producer(scope.replay.unit) {
        8
    } else if scope.replay.is_checkpoint264() || [disk264::UNIT, disk264::successor::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, standalone264_114135306::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, retained229_98994104::UNIT, fifth229_98994104::UNIT, disk229_trace::UNIT, recovered212_91642648::UNIT, retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&scope.replay.unit) || focused::corrected_212(scope.replay.unit) {
        6
    } else {
        10
    };
    units::affinity_width(&json!({"cpu_affinity":placement}), width)?;
    Ok(())
}

fn fixed_266_producer_cpus(unit: &str) -> Option<&'static str> {
    match unit {
        disk266::UNIT => Some(disk266::CPUS),
        disk266::recorder::UNIT => Some(disk266::recorder::CPUS),
        recorder266_115127248::UNIT => Some(recorder266_115127248::CPUS),
        recorder266_115133733::UNIT => Some(recorder266_115133733::CPUS),
        retained266_115155416::UNIT => Some(retained266_115155416::CPUS),
        retained266_115161723::UNIT => Some(retained266_115161723::CPUS),
        retained266_115167580::UNIT => Some(retained266_115167580::CPUS),
        retained266_115174703::UNIT => Some(retained266_115174703::CPUS),
        retained266_115150480::UNIT => Some(retained266_115150480::CPUS),
        retained266_115143762::UNIT => Some(retained266_115143762::CPUS),
        recorder266_115139016::UNIT => Some(recorder266_115139016::CPUS),
        _ => None,
    }
}

fn six_cpu_hourly_producer(unit: &str) -> bool {
    [
        sixth229_98994104::UNIT,
        retained229_99001853::UNIT,
        retained229_99001853_v5::UNIT,
        disk230::stock::UNIT,
        disk266::UNIT,
        disk266::recorder::UNIT,
        recorder266_115127248::UNIT,
        recorder266_115133733::UNIT,
        retained266_115155416::UNIT,
        retained266_115161723::UNIT,
        retained266_115167580::UNIT,
        retained266_115174703::UNIT,
        retained266_115150480::UNIT,
        retained266_115143762::UNIT,
        recorder266_115139016::UNIT,
        disk230_corrected::UNIT,
        stock230_99649822::UNIT,
        stock230_99657573::UNIT,
        stock230_99665644::UNIT,
        retained230_99689371::UNIT,
        retained230_99689371_retry::UNIT,
        retained230_99698428::UNIT,
        retained230_99681184::UNIT,
        stock230_99673304::UNIT,
        retained264_114149276_retry::UNIT,
        retained264_114149276_startup3::UNIT,
        retained264_114156709::UNIT,
        retained264_114149276::UNIT,
        retained264_114141852::UNIT,
    ].contains(&unit)
}

fn require_disjoint_cpus(
    epoch: u64,
    selected: &BTreeSet<u64>,
    unit: &str,
    owner: &Value,
) -> Result<()> {
    ensure!(
        selected.is_disjoint(&units::parse_cpu_list(text(owner, "AllowedCPUs")?)?),
        "epoch {epoch} CPUs overlap {unit}"
    );
    Ok(())
}

fn terminal_control_scopes() -> impl Iterator<Item = &'static focused::FirstHourly> {
    FIRST_HOURLY.iter().chain(std::iter::once(&focused::RETAINED_99941839_231_WATCHER)).chain(std::iter::once(&focused::RETAINED_99950049_231_WATCHER)).chain(std::iter::once(&focused::RETAINED_99958116_231_WATCHER)).chain(std::iter::once(&focused::RETAINED_99958116_RETRY_231_WATCHER))
}

fn listed_owners(n: &mut Native) -> Result<BTreeSet<String>> {
    let raw = n.run(
        "/usr/bin/systemctl",
        &[
            "list-units",
            "--type=service",
            "--state=running,activating",
            "--plain",
            "--no-legend",
            "--no-pager",
        ],
    )?;
    Ok(std::str::from_utf8(&raw)?
        .lines()
        .filter_map(|line| {
            let unit = line.split_whitespace().next()?;
            let scoped = verification_handoff::route(unit).is_some() || matches!(unit, overlap212::UNIT | overlap212::BOUNDARY_UNIT | overlap212_91635541::UNIT | overlap212_91635541::WITNESS_UNIT | overlap230_99633916::UNIT | overlap231::REPAIR_UNIT | window266_next::RETAINED_OVERLAP_UNIT | overlap266_115114663::UNIT)
                || terminal_control_scopes().any(|scope| scope.terminal_unit == unit)
                || ["horizon-", "foundation-", "archive-", "jetstreamer-"]
                    .iter()
                    .any(|prefix| unit.starts_with(prefix));
            (scoped
                && !frozen_bank::guard_service(unit)
                && unit != restore263::GUARD_UNIT
                && unit != vote_boundary::GUARD_SERVICE
                && !checkpoint227::ROUTES.iter().any(|route| route.guard_service == unit)
                && unit != split227::GUARD_SERVICE
                && !demotion229::SCOPES.iter().any(|route| unit == route.guard_service)
                && !capitalization271::SCOPES.iter().any(|scope| scope.guard_service == unit)
                && unit != suffix226::GUARD_SERVICE
                && unit != assembly226::GUARD_SERVICE
                && !matches!(unit, replay296::GUARD_SERVICE | replay296::CODEC_GUARD_SERVICE)
                && !interval141::is_guard(unit)
                && !SCOPES
                    .iter()
                    .any(|spec| unit == format!("{}.service", spec.guard))
                && !KNOWN_GUARDS
                    .iter()
                    .any(|(_, guard)| unit == format!("{guard}.service")))
            .then(|| unit.to_owned())
        })
        .collect())
}

fn latest_guard_invocation(n: &Native, plan: &Value) -> Result<String> {
    let directory = Path::new(text(plan, "receipt_directory")?);
    trusted_parents(&directory.join("sample.json"))?;
    let mut latest = None;
    for entry in fs::read_dir(directory)? {
        n.check()?;
        let entry = entry?;
        let name = entry.file_name();
        let Some(iid) = name.to_str().and_then(|name| {
            name.strip_prefix("sample-")
                .and_then(|name| name.strip_suffix(".json"))
        }) else {
            continue;
        };
        if hex(iid, 32) && entry.file_type()?.is_file() {
            let candidate = (entry.metadata()?.modified()?, iid.to_owned());
            if latest.as_ref().is_none_or(|prior| candidate > *prior) {
                latest = Some(candidate);
            }
        }
    }
    Ok(latest.context("no completed Foundation guard sample")?.1)
}

fn sampled_ext4_guard(guard: &str) -> bool {
    [disk230::GUARD, disk230::stock::GUARD, disk264::GUARD, disk264::successor::GUARD, disk264_standalone::GUARD, disk264_standalone::RETRY_GUARD, standalone264_114121424::GUARD, standalone264_114128536::GUARD, retained264_114149276_retry::GUARD, retained264_114149276_startup3::GUARD, retained264_114156709::GUARD, retained264_114149276::GUARD, retained264_114141852::GUARD, standalone264_114135306::GUARD, disk266::GUARD, disk266::recorder::GUARD, recorder266_115127248::GUARD, recorder266_115133733::GUARD, retained266_115155416::GUARD, retained266_115161723::GUARD, retained266_115167580::GUARD, retained266_115174703::GUARD, retained266_115150480::GUARD, retained266_115143762::GUARD, recorder266_115139016::GUARD, disk229_standalone::GUARD, causal229_98986209::GUARD, later229_98986209::GUARD, third229_98986209::GUARD, fourth229_98986209::GUARD, retained229_98994104::GUARD, fifth229_98994104::GUARD, sixth229_98994104::GUARD, retained229_99001853::GUARD, retained229_99001853_v5::GUARD, disk229_trace::GUARD, disk230_corrected::GUARD, stock230_99649822::GUARD, stock230_99657573::GUARD, stock230_99665644::GUARD, retained230_99689371::GUARD, retained230_99689371_retry::GUARD, retained230_99698428::GUARD, retained230_99681184::GUARD, stock230_99673304::GUARD, recovered212_91642648::GUARD, retained212_91649763::GUARD, retained212_91656907::GUARD, retained212_91664048::GUARD, retained212_91671049::GUARD, retained212_91677935::GUARD, retained212_91685157::GUARD, retained212_91692166::GUARD, retained212_91692166_v2::GUARD].contains(&guard)
}

fn guard_binding(
    n: &mut Native,
    epoch: u64,
    guard: &str,
    booking: &Value,
    owner: &Value,
    device: u64,
) -> Result<Value> {
    let proof = binding(&booking["sample"])?;
    let sample = proof.json()?;
    let guard_unit = format!("{guard}.service");
    let timer_unit = format!("{guard}.timer");
    let service = n.show_fields(&guard_unit, GUARD_FIELDS)?;
    if let Some(hourly) = FIRST_HOURLY.iter().find(|scope| scope.replay.guard == guard) {
        let limits = n.show_fields(&guard_unit, "AllowedCPUs,MemorySwapMax")?;
        ensure!(limits["AllowedCPUs"] == hourly.guard_cpu.to_string()
                && limits["MemorySwapMax"] == "0",
            "first-hourly guard CPU or swap limit changed");
    }
    if [retained231_99958116::GUARD,retained231_99958116_retry::GUARD].contains(&guard) {
        let limits=n.show_fields(&guard_unit,"AllowedCPUs,MemorySwapMax")?;
        ensure!(limits["AllowedCPUs"]=="26" && limits["MemorySwapMax"]=="0","retained231 guard CPU or swap changed");
    }
    if let Some(route) = checkpoint227::ROUTES.iter().find(|route| route.guard == guard) {
        let limits = n.show_fields(&guard_unit, "AllowedCPUs,MemorySwapMax")?;
        ensure!(limits["AllowedCPUs"] == route.guard_cpu().to_string() && limits["MemorySwapMax"] == "0",
            "epoch 227 checkpoint guard CPU or swap limit changed");
    }
    if demotion229::SUPERVISED_DISK_ROUTES.iter().any(|route| route.guard == guard) {
        let limits = n.show_fields(&guard_unit, "AllowedCPUs,MemorySwapMax")?;
        ensure!(limits["AllowedCPUs"] == "11" && limits["MemorySwapMax"] == "0",
            "epoch 229 guard CPU or swap limit changed");
    }
    let timer = n.show_fields(&timer_unit, GUARD_FIELDS)?;
    let plan = Bound::new(text(&sample, "plan")?, text(&sample, "plan_sha256")?);
    let body = plan.sealed()?;
    let command = text(&service, "ExecStart")?;
    // Systemd appends changing execution timestamps after the stable argument framing.
    let guard_pin = Bound::new(
        if frozen_bank::ROUTES.iter().any(|scope| scope.guard == guard) {
            frozen_bank::GUARD
        } else if [retained231_99958116::GUARD,retained231_99958116_retry::GUARD].contains(&guard) {
            "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard"
        } else if guard == vote_boundary::GUARD {
            vote_boundary::GUARD_BINARY
        } else if let Some(route) = checkpoint227::ROUTES.iter().find(|route| route.guard == guard) {
            route.guard_binary
        } else if guard == split227::GUARD {
            split227::GUARD_BINARY
        } else if guard == ADJACENT_99587581_230.guard {
            ADJACENT_99587581_230_GUARD
        } else if guard == ADJACENT_99595323_230.guard {
            ADJACENT_99595323_230_GUARD
        } else if guard == ADJACENT_99603083_230.guard {
            ADJACENT_99603083_230_GUARD
        } else if guard == ADJACENT_99610874_230.guard {
            ADJACENT_99610874_230_GUARD
        } else if guard == COLD_CURSOR_RETRY_99610874_230.guard {
            COLD_CURSOR_RETRY_99610874_230_GUARD
        } else if guard == RETAINED_128245311_296.guard {
            RETAINED_128245311_296_GUARD
        } else if guard == RETAINED_128258593_296.guard {
            RETAINED_128258593_296_GUARD
        } else if guard == DIRECT_128287189_296.guard {
            DIRECT_128287189_296_GUARD
        } else if guard == DIRECT_128301969_296.guard {
            DIRECT_128301969_296_GUARD
        } else if guard == DIRECT_128311552_296.guard {
            DIRECT_128311552_296_GUARD
        } else if guard == DIRECT_128311552_296_RETRY.guard {
            DIRECT_128311552_296_RETRY_GUARD
        } else if guard == DIRECT_128273877_296.guard {
            DIRECT_128273877_296_GUARD
        } else if guard == CHECKPOINT_264.guard {
            CHECKPOINT_264_GUARD
        } else if guard == CHECKPOINT_264_ADJACENT.guard {
            CHECKPOINT_264_ADJACENT_GUARD
        } else if guard == CHECKPOINT_264_114079612.guard {
            CHECKPOINT_264_114079612_GUARD
        } else if guard == CHECKPOINT_264_114079612_OOM_RETRY.guard {
            CHECKPOINT_264_114079612_OOM_RETRY_GUARD
        } else if guard == CHECKPOINT_264_RETAINED.guard {
            CHECKPOINT_264_RETAINED_GUARD
        } else if guard == CHECKPOINT_264_SCRATCH384.guard {
            CHECKPOINT_264_SCRATCH384_GUARD
        } else if guard == CHECKPOINT_264_LARGER.guard {
            CHECKPOINT_264_LARGER_GUARD
        } else if guard == CHECKPOINT_264_RETRY.guard {
            CHECKPOINT_264_RETRY_GUARD
        } else if guard == SCRATCH_RETRY_99610874_230.guard {
            SCRATCH_RETRY_99610874_230_GUARD
        } else if guard == SCRATCH_RETRY_V4_99610874_230.guard {
            SCRATCH_RETRY_V4_99610874_230_GUARD
        } else if guard == RETAINED_99618434_230.guard {
            RETAINED_99618434_230_GUARD
        } else if sampled_ext4_guard(guard) {
            disk230::GUARD_IMAGE
        } else if guard == RETAINED_99625903_230.guard {
            RETAINED_99625903_230_GUARD
        } else if guard == REPAIR_99610874_230.guard {
            REPAIR_99610874_230_GUARD
        } else if guard == TRACE_99610874_230.guard {
            TRACE_99610874_230_GUARD
        } else if let Some(route) = demotion229::SCOPES.iter().find(|route| route.guard == guard) {
            route.guard_binary
        } else if let Some(scope) = capitalization271::SCOPES.iter().find(|scope| scope.guard == guard) {
            scope.guard_binary
        } else if epoch == 288 {
            GUARD_288
        } else {
            STANDARD_GUARD
        },
        text(&sample, "guard_sha256")?,
    );
    guard_pin.artifact()?;
    let guard_environment = match epoch {
        261 => Some((
            GUARD_ENV_261,
            "HORIZON261_GUARD_PLAN_SHA256",
            "${HORIZON261_GUARD_PLAN_SHA256}",
        )),
        262 => Some((
            GUARD_ENV_262,
            "HORIZON262_GUARD_PLAN_SHA256",
            "${HORIZON262_GUARD_PLAN_SHA256}",
        )),
        296 if !matches!(guard, replay296::GUARD | replay296::CODEC_GUARD)
            && !SCOPES.iter().any(|scope| guard == scope.guard) => {
            Some((
                GUARD_ENV_296,
                "HORIZON296_GUARD_PLAN_SHA256",
                "${HORIZON296_GUARD_PLAN_SHA256}",
            ))
        }
        _ => None,
    };
    let plan_arg = if let Some((path, variable, argument)) = guard_environment {
        let env = n.show_fields(
            &guard_unit,
            "Environment,EnvironmentFiles,PassEnvironment,UnsetEnvironment",
        )?;
        ensure!(
            env["EnvironmentFiles"] == format!("{path} (ignore_errors=no)")
                && ["Environment", "PassEnvironment", "UnsetEnvironment"]
                    .iter()
                    .all(|key| env[*key] == ""),
            "epoch {epoch} guard environment changed"
        );
        let path = Path::new(path);
        let source = Bound::new(path, hash(path)?);
        trusted_parents(path)?;
        let bytes = source.bytes(true)?;
        ensure!(
            bytes == format!("{variable}={}\n", plan.sha256).as_bytes(),
            "epoch {epoch} guard plan environment differs"
        );
        argument
    } else {
        &plan.sha256
    };
    let expected = format!(
        "{{ path={} ; argv[]={0} {} --plan-sha256 {} --self-sha256 {} ; ignore_errors=no",
        guard_pin.path.display(),
        plan.path.display(),
        plan_arg,
        guard_pin.sha256
    );
    let expected = if guard == retained229_99001853_v5::GUARD {
        retained229_99001853_v5::guard_command(&sample, &plan, &guard_pin)?
    } else { expected };
    ensure!(
        service["Id"] == guard_unit
            && service["LoadState"] == "loaded"
            && service["MemoryMax"] == "1073741824"
            && periodic::stable_command(command)? == expected
            && timer["Id"] == timer_unit
            && timer["LoadState"] == "loaded"
            && timer["ActiveState"] == "active"
            && timer["Unit"] == guard_unit
            && hex(text(&timer, "InvocationID")?, 32),
        "Foundation peer guard or timer changed: {guard}"
    );
    ensure!(
        sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
            && sample["producer_invocation_id"] == owner["InvocationID"]
            && sample["producer"]["pid"].as_u64() == Some(text(owner, "MainPID")?.parse()?)
            && sample["producer"]["cgroup"] == owner["ControlGroup"]
            && sample["producer_stop_enabled"] == true
            && sample["trip_reason"].is_null()
            && body["unit"] == owner["Id"]
            && body["invocation_id"] == owner["InvocationID"]
            && body["minimum_free_bytes"] == booking["floor_bytes"]
            && body["maximum_root_physical_bytes"] == booking["cap_bytes"]
            && fs::metadata(text(&body, "filesystem")?)?.dev() == device,
        "Foundation guard plan differs from booked peer {guard}"
    );
    let latest_iid = latest_guard_invocation(n, &body)?;
    let latest_proof = peer_window::guard_sample_ref(&body, &latest_iid)?;
    let latest =
        peer_window::validate_guard_sample(&latest_proof, &plan, &guard_pin, &body, &latest_iid)?;
    ensure!(
        latest["producer"] == sample["producer"],
        "Foundation guard changed producer identity: {guard}"
    );
    Ok(
        json!({"unit":guard_unit,"timer":timer_unit,"timer_invocation_id":timer["InvocationID"],
        "plan":plan,"executable":guard_pin,"retained_guard_sample":proof,"latest_guard_sample":latest_proof,
        "guard_command":expected,"producer":owner,
        "minimum_free_bytes":body["minimum_free_bytes"],"maximum_root_physical_bytes":body["maximum_root_physical_bytes"]}),
    )
}

#[derive(Clone, Copy)]
pub(super) struct Controller<'a> {
    pub unit: &'a str,
    pub invocation: &'a str,
    pub held: bool,
}

impl Controller<'_> {
    fn check(&self, n: &mut Native, restore_263: bool, extraction_event: bool) -> Result<Value> {
        let extraction = extraction_event && extraction271::quote_unit(self.unit) && !self.held;
        let epoch = if extraction { 271 } else if restore_263 { 263 } else { 262 };
        ensure!(
            (extraction || self.unit.starts_with(&format!("horizon-native{epoch}-controller-")))
                && self.unit.ends_with(".service")
                && self
                    .unit
                    .bytes()
                    .all(|c| c.is_ascii_alphanumeric() || b"-_.".contains(&c))
                && fs::read_to_string("/proc/self/cgroup")?.trim()
                    == format!("0::/system.slice/{}", self.unit),
            "capacity check is outside epoch {epoch}'s booked controller"
        );
        let row = n.show_fields(self.unit, &format!("{OWNER_FIELDS},Type"))?;
        ensure!(
            row["Type"] == "exec"
                && text(&row, "MainPID")?.parse::<u32>()? == std::process::id()
                && (!restore_263 || row["AllowedCPUs"] == "6")
                && (!extraction || row["AllowedCPUs"] == extraction271::QUOTE_CPU),
            "epoch {epoch} capacity checker does not match the booked main process and CPUs"
        );
        let cap = if extraction { extraction271::QUOTE_MEMORY } else { CONTROLLER_MEMORY };
        live::finite_owner(&row, self.unit, self.invocation, cap)?;
        Ok(row)
    }
}

fn held_owner(n: &mut Native, restore_263: bool) -> Result<(Value, u64)> {
    let (unit, memory, harness) = if restore_263 {
        (restore263::UNIT, restore263::PRODUCER_MEMORY, restore263::HARNESS)
    } else {
        (UNIT, MEMORY, HARNESS)
    };
    let held = n.show_fields(unit, OWNER_FIELDS)?;
    let iid = text(&held, "InvocationID")?;
    let pid = text(&held, "MainPID")?.parse()?;
    live::finite_owner(&held, unit, iid, memory)?;
    gate::held_image(pid, iid, unit, harness)?;
    if restore_263 {
        ensure!(held["AllowedCPUs"] == restore263::CPUS, "epoch 263 held affinity changed");
    }
    Ok((held, process_ticks(pid)?))
}

pub(super) fn receipt(n: &mut Native, controller: Option<Controller<'_>>) -> Result<Value> {
    measure(n, controller, None)
}

fn measure(
    n: &mut Native,
    controller: Option<Controller<'_>>,
    quote: Option<Quote>,
) -> Result<Value> {
    let census = matches!(&quote, Some(Quote::Census | Quote::CensusReady226));
    let first_7871_candidate = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == FIRST_7871_230.unit);
    let successor_230_replay =
        matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == SUCCESSOR_REPLAY_230.unit);
    let following_replay_230 =
        matches!(&quote, Some(Quote::Focused(scope, _)) if scope.is_following_230());
    let v1627_candidate = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == V1627_230.unit);
    let adjacent_replay_candidate = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == ADJACENT_230.unit);
    let retry_next_v1627 = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == RETRY_NEXT_V1627_230.unit);
    let next_v1627_candidate = retry_next_v1627
        || matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == NEXT_V1627_230.unit);
    let failed_predecessor = retry_next_v1627
        .then(|| focused::next_v1627_failed_start_drained(n))
        .transpose()?;
    let checkpoint_predecessor = (v1627_candidate || adjacent_replay_candidate)
        .then(|| focused::first_7871_drained(n))
        .transpose()?;
    let next_predecessor = next_v1627_candidate
        .then(|| focused::next_v1627_predecessor(n))
        .transpose()?;
    let following_266_replay =
        matches!(&quote, Some(Quote::Focused(scope, _)) if scope.is_following_window_266());
    let hourly_replay_predecessor = match &quote {
        Some(Quote::Focused(scope, _)) if scope.unit == NEXT_HOURLY_266.unit => {
            Some(&FOLLOWING_WINDOW_266_RETRY)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114961313.unit => {
            Some(&NEXT_HOURLY_266)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114966869.unit => {
            Some(&WINDOW_114961313)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114971743.unit => {
            Some(&WINDOW_114966869)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114977106.unit => {
            Some(&WINDOW_114971743)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114982600.unit => {
            Some(&WINDOW_114977106)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114988960.unit => {
            Some(&WINDOW_114982600)
        }
        Some(Quote::Focused(scope, _)) if scope.unit == WINDOW_114995346.unit => {
            Some(&WINDOW_114988960)
        }
        _ => None,
    };
    let hourly_replay_266_drain = hourly_replay_predecessor
        .map(|predecessor| {
            focused::window_266_drained(n, predecessor, None)?
                .context("epoch 266 preceding hourly replay has not verified and drained")
        })
        .transpose()?;
    let hourly_intake_266_drain = if let Some(Quote::HourlyIntake266(spec, source)) = &quote {
        let drain = focused::window_266_drained(n, spec.predecessor, None)?
            .context("epoch 266 hourly predecessor has not verified and drained")?;
        ensure!(
            source.sealed()?["predecessor_drain"] == json!(drain),
            "epoch 266 source binds a different predecessor drain"
        );
        Some(drain)
    } else {
        None
    };
    let next_window_266_drain = match &quote {
        Some(Quote::NextWindow266Preview(source)) => Some(window266_next::predecessor(n, source)?),
        Some(Quote::Extension266Preview(source)) => Some(window266_next::next_extension_predecessor(n, source)?),
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115013869.unit =>
            Some(window266_next::next_extension_predecessor(n, &window266_next::next_extension_source()?)?),
        _ => None,
    };
    let successor_extension_266_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115021104.unit =>
            Some(window266_next::extension_115021104_predecessor(n)?),
        _ => None,
    };
    let extension_115028054_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115028054.unit =>
            Some(window266_next::extension_115028054_predecessor(n)?),
        _ => None,
    };
    let extension_115034707_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115034707.unit =>
            Some(window266_next::extension_115034707_predecessor(n)?),
        _ => None,
    };
    let extension_115040225_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115040225.unit =>
            Some(window266_next::extension_115040225_predecessor(n)?),
        _ => None,
    };
    let extension_115046201_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115046201.unit =>
            Some(window266_next::extension_115046201_predecessor(n)?),
        _ => None,
    };
    let extension_115052244_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115052244.unit =>
            Some(window266_next::extension_115052244_predecessor(n)?),
        _ => None,
    };
    let extension_115057217_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115057217.unit =>
            Some(window266_next::extension_115057217_predecessor(n)?),
        _ => None,
    };
    let adjacent_115069270_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == ADJACENT_115069270.unit =>
            Some(window266_next::adjacent_115069270_predecessor(n)?),
        _ => None,
    };
    let retained_115075012_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115075012.unit =>
            Some(window266_next::retained_115075012_predecessor(n)?),
        _ => None,
    };
    let retained_115080914_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115080914.unit =>
            Some(window266_next::retained_115080914_predecessor(n)?),
        _ => None,
    };
    let retained_115087500_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115087500.unit =>
            Some(window266_next::retained_115087500_predecessor(n)?),
        _ => None,
    };
    let retained_115093827_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115093827.unit =>
            Some(window266_next::retained_115093827_predecessor(n)?),
        _ => None,
    };
    let retained_115100605_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115100605.unit =>
            Some(window266_next::retained_115100605_predecessor(n)?),
        _ => None,
    };
    let retained_115107409_drain = match &quote {
        Some(Quote::Focused(spec, _))
            if [RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&spec.unit) =>
            Some(window266_next::retained_115107409_predecessor(n)?),
        _ => None,
    };
    let retained_115114663 = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115114663.unit =>
            Some(window266_next::retained_115114663_inputs(n)?),
        _ => None,
    };
    let retained_115107409_restore = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == RETRY_RETAINED_115107409.unit =>
            Some(window266_next::retained_115107409_retry_archive(n)?),
        _ => None,
    };
    let extension_115063169_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115063169.unit =>
            Some(window266_next::extension_115063169_predecessor(n)?),
        _ => None,
    };
    let bridge_266_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == BRIDGE_115002263.unit => {
            Some(window266_next::predecessor(n, &window266_next::bridge_source()?)?)
        }
        _ => None,
    };
    let extension_266_drain = match &quote {
        Some(Quote::Focused(spec, _)) if spec.unit == EXTENSION_115008107.unit => {
            Some(window266_next::extension_predecessor(n)?)
        }
        _ => None,
    };
    let tail_build_271 = matches!(&quote, Some(Quote::VerificationTailBuild271(_)));
    let tail_custody_271 = matches!(&quote, Some(Quote::VerificationTailCustody271(_)));
    let following_266_drain = if following_266_replay
        || matches!(&quote, Some(Quote::FollowingIntake266(_)))
    {
        Some(
            focused::window_266_drained(n, &SUCCESSOR_WINDOW_266, None)?
                .context("epoch 266 current window has not verified and drained")?,
        )
    } else {
        None
    };
    let completion = latest_completion()?;
    let done = completion.json()?;
    let fleet_ref = binding(&done["fleet"])?;
    let observer_ref = binding(&done["observer"])?;
    ensure!(
        fleet_ref.path == completion.path.with_file_name("fleet.json"),
        "Foundation fleet path"
    );
    let fleet = fleet_ref.json()?;
    let observer = observer_ref.json()?;
    fresh(num(&fleet, "recorded_unix_seconds")?, now()?, 1800)?;
    ensure!(
        fleet["schema"] == "jetstreamer-horizon-campaign-fleet-v1"
            && fleet["first_epoch"] == 201
            && fleet["last_epoch"] == 300
            && fleet["inventory"]["anomalies"] == 0
            && fleet["observer_receipt"] == json!(observer_ref.path)
            && fleet["observer_sha256"] == observer_ref.sha256
            && observer["schema"] == "jetstreamer-horizon-live-resource-sample-v2"
            && fleet["sampled_at_utc"] == observer["recorded_at_utc"],
        "Foundation fleet and observation differ"
    );
    let booking_ref = Bound::new(REPLAY_BOOKING.0, REPLAY_BOOKING.1);
    let booking = booking_ref.sealed()?;
    let mut released_replays = BTreeMap::new();
    let extraction_drain = match &quote {
        Some(Quote::Suffix226(proof)) => Some(proof.clone()),
        Some(Quote::Suffix226Preview) | None => None,
        Some(_) if Path::new(DRAIN_226).try_exists()? => {
            Some(Bound::new(DRAIN_226, hash(Path::new(DRAIN_226))?))
        }
        _ => None,
    };
    if let Some(proof) = &extraction_drain {
        terminal_extract_226(n, &booking, proof)?;
        released_replays.insert(226, EXTRACT_226);
    }
    let suffix = match &quote {
        Some(Quote::Suffix226(proof)) => Some(proof),
        _ => None,
    };
    let closed_replay252 = if quote.is_some() {
        delivery252::terminal(n, &booking)?
    } else {
        None
    };
    let delivery_252 = matches!(&quote, Some(Quote::Delivery252));
    ensure!(
        !delivery_252 || closed_replay252.is_some(),
        "epoch 252 delivery requires a committed archive and drained replay guard"
    );
    if closed_replay252.is_some() {
        released_replays.insert(252, delivery252::REPLAY);
    }
    let closed_replay = if quote.is_some() {
        terminal_replay_261(n, &booking)?
    } else {
        None
    };
    let delivery_261 = matches!(&quote, Some(Quote::Delivery261(_)));
    ensure!(
        !delivery_261 || closed_replay.is_some(),
        "epoch 261 delivery requires a committed archive and drained replay guard"
    );
    if closed_replay.is_some() {
        released_replays.insert(261, REPLAY_261);
    }
    let before = listed_owners(n)?;
    let delivery_258 = matches!(&quote, Some(Quote::Delivery258(..)));
    let mut live_258 = before.iter().filter_map(|unit| delivery258::Route::from_unit(unit));
    let route_258 = live_258.next().unwrap_or(delivery258::Route::Initial);
    ensure!(live_258.next().is_none(), "overlapping epoch 258 uploaders");
    let live_258_unit = route_258.unit();
    let drained_delivery258 = if quote.is_some() && !before.contains(live_258_unit) {
        delivery258::drained_sample(n, &fleet)?
    } else {
        None
    };
    let closed_delivery258 = if delivery_258 || before.contains(live_258_unit) {
        ensure!(!before.contains(replay258::UNIT), "epoch 258 delivery overlaps replay");
        Some(delivery258::input(n)?)
    } else {
        None
    };
    if let Some(Quote::Delivery258(handoff, route)) = &quote {
        ensure!(closed_delivery258.as_ref() == Some(handoff), "epoch 258 handoff changed");
        if route.is_staged() {
            ensure!(!before.contains(live_258_unit), "epoch 258 recovery overlaps a live publisher");
            delivery258::check_recovery_predecessor(n, *route)?;
        }
    }
    let delivery_260 = matches!(&quote, Some(Quote::Delivery260(_)));
    let closed_replay260 = if delivery_260 || before.contains(delivery260::UNIT) {
        ensure!(
            !before.contains(delivery260::REPLAY)
                && !fleet["active"]
                    .as_array()
                    .context("Foundation active roster")?
                    .iter()
                    .any(|row| row["producer"]["Id"] == delivery260::REPLAY),
            "epoch 260 delivery requires a post-drain fleet sample"
        );
        Some(delivery260::closed(n)?)
    } else {
        None
    };
    if let Some(Quote::Delivery260(handoff)) = &quote {
        ensure!(closed_replay260.as_ref() == Some(handoff), "epoch 260 handoff changed");
    }
    let sampled_262 = fleet["active"]
        .as_array()
        .context("Foundation active roster")?
        .iter()
        .any(|row| row["producer"]["Id"] == delivery262::REPLAY);
    let closed_replay262 = if matches!(&quote, Some(Quote::Delivery262(_)))
        || before.contains(delivery262::UNIT)
        || (quote.is_some() && sampled_262 && !before.contains(delivery262::REPLAY))
    {
        delivery262::closed(n)?
    } else {
        None
    };
    if let Some(Quote::Delivery262(handoff)) = &quote {
        ensure!(
            closed_replay262.as_ref() == Some(handoff),
            "epoch 262 delivery requires a committed archive and drained replay guard"
        );
    }
    let closed_230 = if quote.is_some() {
        terminal_replay_230(n, &booking)?
    } else {
        None
    };
    if closed_230.is_some() {
        released_replays.insert(230, REPLAY_230);
    }
    let closed_257 = if quote.is_some() {
        terminal_delivery_257(n, &booking, &fleet)?
    } else {
        None
    };
    if closed_257.is_some() {
        released_replays.insert(257, UPLOAD_257);
    }
    let closed_288 = if quote.is_some() {
        physical_stop_288(n, &booking)?
    } else {
        None
    };
    if closed_288.is_some() {
        released_replays.insert(288, REPLAY_288);
    }
    let (holding_296_unit, active_holding_296, holding_296_reserve) = if before.contains(holding296_codec::UNIT) {
        ensure!(!before.contains(holding296::UNIT), "epoch 296 custody stages overlap");
        (holding296_codec::UNIT, Some(holding296_codec::active(n)?), holding296_codec::DISK)
    } else {
        (holding296::UNIT, before.contains(holding296::UNIT).then(|| holding296::active(n)).transpose()?, holding296::RECEIPT_DISK)
    };
    let holding_226_unit = if before.contains(holding226::RESTORE_UNIT) {
        ensure!(!before.contains(holding226::UNIT), "epoch 226 park and restore overlap");
        holding226::RESTORE_UNIT
    } else {
        holding226::UNIT
    };
    let active_holding_226 = before
        .contains(holding_226_unit)
        .then(|| holding226::active(n, holding_226_unit))
        .transpose()?;
    ensure!(
        active_holding_226.is_none() || !matches!(&quote, Some(Quote::Holding226(..))),
        "epoch 226 prefix holding is already running"
    );
    let active_holding_288 = before
        .contains(holding288::UNIT)
        .then(|| holding288::active(n))
        .transpose()?;
    let active_holding_271 = before
        .contains(CUSTODY_271_UNIT)
        .then(|| live_tail_custody_271(n))
        .transpose()?;
    ensure!(
        !(before.contains(holding260::UNIT) && before.contains(holding260::RETRY_UNIT)),
        "epoch 260 bootstrap custody scopes overlap"
    );
    let holding_260_unit = if before.contains(holding260::RETRY_UNIT) {
        holding260::RETRY_UNIT
    } else {
        holding260::UNIT
    };
    let active_holding_260 = before
        .contains(holding_260_unit)
        .then(|| holding260::active(n, holding_260_unit))
        .transpose()?;
    ensure!(
        active_holding_260.is_none() || !matches!(&quote, Some(Quote::Holding260(..))),
        "epoch 260 bootstrap custody is already running"
    );
    let holding_227_candidate = match &quote {
        Some(Quote::Holding227(route, _)) => Some(*route),
        _ => None,
    };
    let mut active_227_custody = holding227::ROUTES.iter().filter(|route| before.contains(route.unit));
    let holding_227_route = active_227_custody.next();
    ensure!(active_227_custody.next().is_none(), "epoch 227 checkpoint custody must be serial");
    ensure!(holding_227_route.is_none() || holding_227_candidate.is_none(), "epoch 227 checkpoint custody already owns the lane");
    let active_holding_227 = holding_227_route.map(|route| route.active(n)).transpose()?;
    let active_holding_266 = before
        .contains(holding266::UNIT)
        .then(|| holding266::active(n))
        .transpose()?;
    ensure!(
        active_holding_266.is_none() || !matches!(&quote, Some(Quote::Holding266(_))),
        "epoch 266 archive custody is already running"
    );
    let active_holding_271_tail = before
        .contains(holding271_tail::UNIT)
        .then(|| holding271_tail::active(n))
        .transpose()?;
    ensure!(
        active_holding_271_tail.is_none() || !matches!(&quote, Some(Quote::Holding271Tail(_))),
        "epoch 271 verification tail custody already owns its slot"
    );
    ensure!(
        !tail_custody_271 || active_holding_271.is_none(),
        "epoch 271 partial custody is already running"
    );
    let active_accounts_288 = before
        .contains(holding288::ACCOUNTS_UNIT)
        .then(|| holding288::active_accounts(n))
        .transpose()?;
    ensure!(
        active_holding_288.is_none() || active_accounts_288.is_none(),
        "epoch 288 custody stages overlap"
    );
    ensure!(
        !matches!(&quote, Some(Quote::Holding288(_) | Quote::Accounts288(_)))
            || (active_holding_288.is_none() && active_accounts_288.is_none()),
        "epoch 288 custody is already running"
    );
    let active_stream_288 = before
        .contains(holding288::stream::UNIT)
        .then(|| holding288::stream::active(n))
        .transpose()?;
    ensure!(
        !matches!(&quote, Some(Quote::Stream288(_))) || active_stream_288.is_none(),
        "epoch 288 retained-stream verifier is already running"
    );
    let active_verifier_226 = before
        .contains(assembly226::VERIFY_UNIT)
        .then(|| assembly226::verification::live(n))
        .transpose()?;
    ensure!(
        active_verifier_226.is_none()
            || !matches!(&quote, Some(Quote::Suffix226(_) | Quote::Suffix226Preview | Quote::Assembly226(_) | Quote::Verify226(_) | Quote::Delivery226(_))),
        "epoch 226 verification is already running"
    );
    let mut retained_verifiers = verification227::next::ROUTES
        .iter()
        .filter(|route| before.contains(route.unit));
    let retained_verifier = retained_verifiers.next();
    ensure!(
        retained_verifiers.next().is_none()
            && (retained_verifier.is_none() || !before.contains(verification227::UNIT)),
        "epoch 227 verifier stages overlap"
    );
    let (verify_227_unit, active_verifier_227, verify_227_disk) = if let Some(route) = retained_verifier {
        (route.unit, Some(verification227::next::active(route, n)?), verification227::next::DISK)
    } else {
        (verification227::UNIT,
         before.contains(verification227::UNIT).then(|| verification227::active(n)).transpose()?,
         verification227::DISK)
    };
    ensure!(
        active_verifier_227.is_none()
            || !matches!(&quote, Some(Quote::Verify227(..) | Quote::Checkpoint227(..) | Quote::Split227(_))),
        "epoch 227 checkpoint verification is already running"
    );
    let active_restore_266 = before
        .contains(restore266::UNIT)
        .then(|| restore266::active(n))
        .transpose()?;
    let mut archive_restores_266 = restore266::ARCHIVE_UNITS
        .into_iter()
        .filter(|unit| before.contains(*unit));
    let archive_restore_266 = archive_restores_266.next();
    ensure!(
        archive_restores_266.next().is_none(),
        "epoch 266 archive restore generations overlap"
    );
    let (active_archive_restore_266, archive_restore_266_output) = archive_restore_266
        .map(|unit| restore266::active_archive(n, unit))
        .transpose()?
        .map(|(owner, output)| (Some(owner), output))
        .unwrap_or_default();
    let archive_restore_266_unit = archive_restore_266.unwrap_or(restore266::ARCHIVE_UNIT);
    let active_bootstrap_296 = before
        .contains(bootstrap296::UNIT)
        .then(|| bootstrap296::active(n))
        .transpose()?;
    let active_capture_266 = before
        .contains(capture266::UNIT)
        .then(|| capture266::active(n))
        .transpose()?;
    let active_verifier_266 = before.contains(poh266_115114663::UNIT)
        .then(|| poh266_115114663::active(n)).transpose()?;
    let mut overlap_units = [
        window266_next::EXTENSION_OVERLAP_UNIT,
        window266_next::NEXT_EXTENSION_OVERLAP_UNIT,
        window266_next::SUCCESSOR_OVERLAP_UNIT,
        window266_next::OVERLAP_115028054_UNIT,
        window266_next::OVERLAP_115034707_UNIT,
        window266_next::OVERLAP_115040225_UNIT,
        window266_next::OVERLAP_115046201_UNIT,
        window266_next::OVERLAP_115052244_UNIT,
        window266_next::OVERLAP_115057217_UNIT,
        window266_next::OVERLAP_115063169_UNIT,
        window266_next::RETAINED_OVERLAP_UNIT,
        overlap266_115114663::UNIT,
    ].into_iter().filter(|unit| before.contains(*unit));
    let overlap_266_unit = overlap_units.next().unwrap_or(window266_next::EXTENSION_OVERLAP_UNIT);
    ensure!(overlap_units.next().is_none(), "epoch 266 extension comparisons overlap");
    let active_overlap_266 = before
        .contains(overlap_266_unit)
        .then(|| match overlap_266_unit {
            window266_next::RETAINED_OVERLAP_UNIT => window266_next::active_retained_overlap(n),
            overlap266_115114663::UNIT => overlap266_115114663::active(n),
            _ => window266_next::active_extension_overlap(n, overlap_266_unit),
        })
        .transpose()?;
    let mut overlap_231_units = [overlap231::UNIT, overlap231::FOLLOWING_UNIT, overlap231::THROUGH_UNIT, overlap231::WINDOW_99841973_UNIT, overlap231::REPAIR_UNIT]
        .into_iter().filter(|unit| before.contains(*unit));
    let overlap_231_unit = overlap_231_units.next().unwrap_or(overlap231::UNIT);
    ensure!(overlap_231_units.next().is_none(), "epoch 231 comparisons overlap");
    let active_overlap_231 = before.contains(overlap_231_unit)
        .then(|| overlap231::active(n, overlap_231_unit))
        .transpose()?;
    let mut overlap_212_units = [overlap212::UNIT, overlap212::BOUNDARY_UNIT, overlap212_91635541::UNIT, overlap212_91635541::WITNESS_UNIT]
        .into_iter().filter(|unit| before.contains(*unit));
    let overlap_212_unit = overlap_212_units.next().unwrap_or(overlap212::UNIT);
    ensure!(overlap_212_units.next().is_none(), "epoch 212 comparisons overlap");
    let active_overlap_212 = before.contains(overlap_212_unit)
        .then(|| match overlap_212_unit {
            overlap212_91635541::UNIT | overlap212_91635541::WITNESS_UNIT => overlap212_91635541::active(n, overlap_212_unit),
            _ => overlap212::active(n, overlap_212_unit),
        })
        .transpose()?;
    let mut overlap_229_units = [overlap229::UNIT, trace_overlap229::UNIT, trace_overlap229::token_trial::UNIT]
        .into_iter().filter(|unit| before.contains(*unit));
    let overlap_229_unit = overlap_229_units.next().unwrap_or("");
    ensure!(overlap_229_units.next().is_none(), "epoch 229 comparisons overlap");
    let active_overlap_229 = match overlap_229_unit {
        overlap229::UNIT => Some(overlap229::active(n)?),
        trace_overlap229::UNIT => {
            ensure!(!before.contains(demotion229::TRACE98977566.unit)
                && !before.contains(demotion229::TOKEN98977565.unit)
                && !before.contains(demotion229::TOKEN98978313.unit), "epoch 229 trace replay and comparison overlap");
            Some(trace_overlap229::active(n)?)
        }
        trace_overlap229::token_trial::UNIT => {
            ensure!(!before.contains(demotion229::TOKEN98978313.unit),
                "epoch 229 token trial and its retained comparison overlap");
            Some(trace_overlap229::token_trial::active(n)?)
        }
        _ => None,
    };
    let active_overlap_230 = before
        .contains(overlap230_99633916::UNIT)
        .then(|| overlap230_99633916::active(n))
        .transpose()?;
    let mut overlap_227_units = overlap227::COMPARISON_UNITS
        .into_iter()
        .filter(|unit| before.contains(*unit));
    let overlap_227_unit = overlap_227_units.next().unwrap_or("");
    ensure!(overlap_227_units.next().is_none(), "epoch 227 comparisons overlap");
    let active_overlap_227 = match overlap_227_unit {
        "" => None,
        overlap227::UNIT => Some(overlap227::active(n)?),
        unit => Some(overlap227::active_retained(n, unit)?),
    };
    let active_prefix_296 = before.contains(holding296_prefix_poh::UNIT)
        .then(|| holding296_prefix_poh::active(n)).transpose()?;
    let mut restore_units = [holding296_prefix_poh::RESTORE_UNIT, holding296_prefix_poh::RETRY_RESTORE_UNIT]
        .into_iter().filter(|unit| before.contains(*unit));
    let restore_unit = restore_units.next().unwrap_or("");
    ensure!(
        restore_units.next().is_none() && (restore_unit.is_empty() || active_prefix_296.is_none()),
        "epoch 296 prefix verifier and restore owners overlap"
    );
    let active_prefix_restore_296 = (!restore_unit.is_empty())
        .then(|| holding296_prefix_poh::active_restore(n, restore_unit)).transpose()?;
    let active_prefix_selection_296 = before.contains(holding296_prefix_selection::UNIT)
        .then(|| {
            let holder = active_prefix_restore_296.as_ref().context("epoch 296 selector lacks a live holder")?;
            holding296_prefix_selection::active(n, holder)
        }).transpose()?;
    let mut assembly_296_units = [assembly296::UNIT, assembly296::RETRY_UNIT]
        .into_iter().filter(|unit| before.contains(*unit));
    let assembly_296_unit = assembly_296_units.next().unwrap_or("");
    ensure!(assembly_296_units.next().is_none(), "epoch 296 assemblers overlap");
    let active_assembly_296 = (!assembly_296_unit.is_empty())
        .then(|| {
            ensure!(active_prefix_selection_296.is_none(), "epoch 296 selector and assembly overlap");
            let holder = active_prefix_restore_296.as_ref().context("epoch 296 assembly lacks a live holder")?;
            assembly296::active(n, holder, assembly_296_unit)
        }).transpose()?;
    let active_verifier_296 = before.contains(verification296::UNIT)
        .then(|| {
            ensure!(
                active_prefix_selection_296.is_none() && active_assembly_296.is_none(),
                "epoch 296 final verification overlaps production"
            );
            verification296::active(n)
        }).transpose()?;
    let mut resume_units = [publication296::RESUME_UNIT, publication296::RESUME_RETRY_UNIT]
        .into_iter().filter(|unit| before.contains(*unit));
    let resume_unit = resume_units.next();
    ensure!(resume_units.next().is_none(), "epoch 296 multipart resume owners overlap");
    let resume_296 = resume_unit.is_some();
    let publication_296_unit = resume_unit.unwrap_or(publication296::UNIT);
    let active_publication_296 = before.contains(publication_296_unit)
        .then(|| {
            ensure!(
                active_prefix_selection_296.is_none() && active_assembly_296.is_none()
                    && active_verifier_296.is_none()
                    && !(resume_296 && before.contains(publication296::UNIT)),
                "epoch 296 delivery overlaps assembly, verification or another publisher"
            );
            if resume_296 {
                publication296::active_resume(n, publication_296_unit)
            } else {
                publication296::active(n)
            }
        }).transpose()?;
    let active_publication_256 = before.contains(publication256::UNIT).then(|| {
        ensure!(!before.contains(replay256::UNIT)
            && !matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 256),
            "epoch 256 delivery overlaps replay");
        publication256::active(n)
    }).transpose()?;
    let active_publication_253 = before.contains(publication253::UNIT).then(|| {
        ensure!(active_publication_256.is_none() && !before.contains(replay253::UNIT)
            && !matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 253),
            "epoch 253 delivery overlaps replay");
        publication253::active(n)
    }).transpose()?;
    let active_publication_253_staged = before.contains(publication253_staged_v3::UNIT).then(|| {
        ensure!(active_publication_253.is_none() && active_publication_256.is_none()
            && !before.contains(replay253::UNIT)
            && !matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 253),
            "staged epoch 253 delivery overlaps an original publisher or replay");
        publication253_staged_v3::active(n)
    }).transpose()?;
    let active_publication_256_recovery = before.contains(publication256_recovery_v1::UNIT).then(|| {
        ensure!(active_publication_256.is_none() && active_publication_253.is_none()
            && !before.contains(replay256::UNIT)
            && !matches!(&quote, Some(Quote::FullReplay(full)) if full.epoch == 256),
            "epoch 256 retry overlaps an original publisher or replay");
        publication256_recovery_v1::active(n)
    }).transpose()?;
    let active_keeper_266 = before.contains(keeper266::UNIT)
        .then(|| keeper266::active(n)).transpose()?;
    let extraction_271 = extraction271::active(n, before.contains(extraction271::UNIT))?;
    let auxiliary = [
        (extraction271::UNIT, extraction_271.as_ref().map(|(owner, _)| owner)),
        (holding_226_unit, active_holding_226.as_ref()),
        (holding_260_unit, active_holding_260.as_ref()),
        (holding_227_route.map_or("", |route| route.unit), active_holding_227.as_ref()),
        (holding266::UNIT, active_holding_266.as_ref()),
        (holding271_tail::UNIT, active_holding_271_tail.as_ref()),
        (CUSTODY_271_UNIT, active_holding_271.as_ref()),
        (holding_296_unit, active_holding_296.as_ref()),
        (holding296_prefix_poh::UNIT, active_prefix_296.as_ref()),
        (restore_unit, active_prefix_restore_296.as_ref()),
        (holding296_prefix_selection::UNIT, active_prefix_selection_296.as_ref().map(|(owner, _)| owner)),
        (assembly_296_unit, active_assembly_296.as_ref().map(|assembly| &assembly.owner)),
        (verification296::UNIT, active_verifier_296.as_ref()),
        (publication_296_unit, active_publication_296.as_ref()),
        (publication256::UNIT, active_publication_256.as_ref()),
        (publication256_recovery_v1::UNIT, active_publication_256_recovery.as_ref()),
        (publication253::UNIT, active_publication_253.as_ref()),
        (publication253_staged_v3::UNIT, active_publication_253_staged.as_ref()),
        (holding288::UNIT, active_holding_288.as_ref()),
        (holding288::ACCOUNTS_UNIT, active_accounts_288.as_ref()),
        (holding288::stream::UNIT, active_stream_288.as_ref()),
        (assembly226::VERIFY_UNIT, active_verifier_226.as_ref()),
        (verify_227_unit, active_verifier_227.as_ref()),
        (overlap_212_unit, active_overlap_212.as_ref()),
        (overlap_227_unit, active_overlap_227.as_ref()),
        (overlap_229_unit, active_overlap_229.as_ref()),
        (overlap230_99633916::UNIT, active_overlap_230.as_ref()),
        (overlap_231_unit, active_overlap_231.as_ref()),
        (restore266::UNIT, active_restore_266.as_ref()),
        (keeper266::UNIT, active_keeper_266.as_ref()),
        (archive_restore_266_unit, active_archive_restore_266.as_ref()),
        (bootstrap296::UNIT, active_bootstrap_296.as_ref()),
        (capture266::UNIT, active_capture_266.as_ref()),
        (overlap_266_unit, active_overlap_266.as_ref()),
        (poh266_115114663::UNIT, active_verifier_266.as_ref()),
    ];
    let device = fs::metadata(FILESYSTEM)?.dev();
    let frozen_banks = frozen_bank::ROUTES.iter().filter(|route| before.contains(route.unit))
        .map(|route| route.active(n, device)).collect::<Result<Vec<_>>>()?;
    let mut verification_handoffs = before.iter().filter_map(|unit| {
        verification_handoff::route(unit).map(|(scope, stage)| {
            Ok((unit.clone(), scope.active(n, stage)?))
        })
    }).collect::<Result<BTreeMap<_, _>>>()?;
    for unit in [bank_handoff230::UNIT, bank_handoff230::NEXT_UNIT] {
        if before.contains(unit) {
            ensure!(verification_handoffs.insert(unit.to_owned(), bank_handoff230::active(n, unit)?).is_none(),
                    "duplicate epoch 230 Bank handoff owner");
        }
    }
    if before.contains(strict229_prefix::UNIT) {
        ensure!(verification_handoffs.insert(strict229_prefix::UNIT.to_owned(),strict229_prefix::active(n)?).is_none(),"duplicate strict 229 owner");
    }
    if before.contains(strict229_fifth::UNIT) {
        ensure!(verification_handoffs.insert(strict229_fifth::UNIT.to_owned(),strict229_fifth::active(n)?).is_none(),"duplicate strict 229 owner");
    }
    if before.contains(strict229_sixth::UNIT) {
        ensure!(verification_handoffs.insert(strict229_sixth::UNIT.to_owned(),strict229_sixth::active(n)?).is_none(),"duplicate strict 229 owner");
    }
    if before.contains(strict229_99001853::UNIT) {
        ensure!(verification_handoffs.insert(strict229_99001853::UNIT.to_owned(),strict229_99001853::active(n)?).is_none(),"duplicate strict 229 owner");
    }
    if before.contains(strict229_99001853_v5::UNIT) {
        ensure!(verification_handoffs.insert(strict229_99001853_v5::UNIT.to_owned(),strict229_99001853_v5::active(n)?).is_none(),"duplicate strict 229 owner");
    }
    for unit in [strict212_recovery::UNIT, strict212_recovery::COLLECT] {
        if before.contains(unit) {
            ensure!(verification_handoffs.insert(unit.to_owned(), strict212_recovery::active(n, unit)?).is_none(),
                "strict-only recovery owner booked twice");
        }
    }
    for unit in [strict231_recovery::UNIT, strict231_recovery::COLLECT] {
        if before.contains(unit) {
            ensure!(verification_handoffs.insert(unit.to_owned(), strict231_recovery::active(n, unit)?).is_none(),
                "strict-only recovery owner booked twice");
        }
    }
    if before.contains(following230::UNIT) {
        ensure!(verification_handoffs.insert(following230::UNIT.to_owned(), following230::active(n)?).is_none(),
            "following epoch 230 prerequisite owner booked twice");
    }
    if before.contains(following266::UNIT) {
        ensure!(verification_handoffs.insert(following266::UNIT.to_owned(), following266::active(n)?).is_none(),
            "following epoch 266 prerequisite owner booked twice");
    }
    if before.contains(following264::UNIT) {
        ensure!(verification_handoffs.insert(following264::UNIT.to_owned(), following264::active(n)?).is_none(),
            "following epoch 264 prerequisite owner booked twice");
    }
    if before.contains(bank_handoff264::UNIT) {
        ensure!(verification_handoffs.insert(bank_handoff264::UNIT.to_owned(), bank_handoff264::active(n)?).is_none(),
            "Bank handoff controller booked twice");
    }
    let active_interval_141 = interval141::enrolled(n, &before)?;
    let private_141 = match &quote {
        Some(Quote::Interval141(ordinal)) => Some(interval141::candidate(*ordinal, &before)?),
        _ => None,
    };
    let mut active_deliveries = BTreeMap::new();
    let delivery_263 = matches!(&quote, Some(Quote::Delivery263(_)));
    if before.contains(delivery263::UNIT) {
        ensure!(!delivery_263 && !before.contains(replay263::UNIT), "epoch 263 delivery overlaps another owner");
        active_deliveries.insert(263, live_delivery(n, 263, false, route_258)?);
    }
    let delivery_271 = matches!(&quote, Some(Quote::Delivery271(_)));
    if before.contains(delivery271::UNIT) {
        ensure!(!delivery_271 && extraction_271.is_none(), "epoch 271 delivery already owns its archive");
        active_deliveries.insert(271, live_delivery(n, 271, false, route_258)?);
    }
    let staged_226_candidate =
        matches!(&quote, Some(Quote::Delivery226(handoff)) if delivery226::is_staged(handoff));
    let staged_226_active = before.contains(staged226::UNIT);
    if before.contains(delivery226::UNIT) || staged_226_active {
        ensure!(
            !(staged_226_active && before.contains(delivery226::UNIT))
                && active_verifier_226.is_none()
                && !before.contains(assembly226::UNIT)
                && !before.contains(suffix226::UNIT)
                && !before.contains(EXTRACT_226)
                && !matches!(&quote, Some(Quote::Suffix226(_) | Quote::Suffix226Preview | Quote::Assembly226(_) | Quote::Verify226(_) | Quote::Delivery226(_))),
            "epoch 226 delivery overlaps another epoch 226 phase"
        );
        active_deliveries.insert(226, live_delivery(n, 226, staged_226_active, route_258)?);
    }
    for (epoch, unit, candidate, closed) in [
        (
            252,
            delivery252::UPLOADER,
            delivery_252,
            closed_replay252.is_some(),
        ),
        (258, live_258_unit, delivery_258, closed_delivery258.is_some()),
        (260, delivery260::UNIT, delivery_260, closed_replay260.is_some()),
        (261, UPLOAD_261, delivery_261, closed_replay.is_some()),
        (
            262,
            delivery262::UNIT,
            matches!(&quote, Some(Quote::Delivery262(_))),
            closed_replay262.is_some(),
        ),
    ] {
        if quote.is_some() && before.contains(unit) {
            ensure!(
                !candidate && closed,
                "epoch {epoch} delivery overlaps its candidate or replay"
            );
            active_deliveries.insert(epoch, live_delivery(n, epoch, false, route_258)?);
        }
    }
    let epoch = match &quote {
        Some(Quote::Census | Quote::CensusReady226) => 0,
        Some(Quote::Interval141(_)) => 141,
        Some(Quote::FullReplay(full)) => full.epoch,
        Some(Quote::Suffix226(_) | Quote::Suffix226Preview | Quote::Assembly226(_) | Quote::Verify226(_) | Quote::Delivery226(_) | Quote::Holding226(..)) => 226,
        Some(Quote::Checkpoint227(..) | Quote::Split227(_) | Quote::Verify227(..) | Quote::Holding227(..)) => 227,
        Some(Quote::Demotion229(..)) => 229,
        Some(Quote::Verify231(_)) => 231,
        Some(Quote::Holding288(_) | Quote::Accounts288(_) | Quote::Stream288(_) | Quote::TailBootstrap288(_) | Quote::TailReplay288(_)) => 288,
        Some(Quote::Delivery252) => 252,
        Some(Quote::Delivery258(..)) => 258,
        Some(Quote::Delivery261(_)) => 261,
        Some(Quote::Delivery260(_) | Quote::Holding260(..)) => 260,
        Some(Quote::Holding266(_)) => 266,
        Some(Quote::Delivery262(_)) => 262,
        Some(Quote::Delivery271(_) | Quote::Holding271Tail(_)) => 271,
        Some(Quote::Bootstrap263(_) | Quote::Restore263(_) | Quote::Delivery263(_)) => 263,
        Some(Quote::AdjacentIntake230(_) | Quote::SuccessorIntake230(_) | Quote::FollowingIntake230(_) | Quote::FollowingPoh230(_) | Quote::ClosedPoh230(_)) => 230,
        Some(Quote::NextIntake266(_) | Quote::SuccessorIntake266(_) | Quote::FollowingIntake266(_) | Quote::HourlyIntake266(..) | Quote::NextWindow266Preview(_) | Quote::Extension266Preview(_) | Quote::VerifyBridge266(_) | Quote::VerifyExtension266(_) | Quote::VerifyNextExtension266(_) | Quote::VerifySuccessorOverlap266(_) | Quote::VerifyOverlap115028054(_) | Quote::VerifyOverlap115034707(_) | Quote::VerifyOverlap115040225(_) | Quote::VerifyOverlap115046201(_) | Quote::VerifyOverlap115052244(_) | Quote::VerifyOverlap115057217(_) | Quote::VerifyOverlap115063169(_)) => 266,
        Some(Quote::Replay296(_)) => 296,
        Some(Quote::RuntimeComparison271(..) | Quote::VerificationTailBuild271(_) | Quote::VerificationTailCustody271(_) | Quote::VerificationTailReplay271 { .. } | Quote::Extraction271(_)) => 271,
        Some(Quote::Focused(spec, _)) => spec.epoch,
        _ => EPOCH,
    };
    let first_hourly_quote = match &quote {
        Some(Quote::Focused(scope, _)) => focused::first_hourly(scope.unit),
        _ => None,
    };
    let hourly_231 = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.is_hourly_231());
    let extension_231 = matches!(&quote, Some(Quote::Focused(scope, _)) if [RETAINED_99896114_231.unit, RETAINED_99904088_231.unit, RETAINED_99911642_231.unit, RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit, DIRECT_99926737_231.unit, RETAINED_99934488_231.unit, RETAINED_99941839_231.unit, RETAINED_99950049_231.unit, RETAINED_99958116_231.unit,RETAINED_99958116_RETRY_231.unit].contains(&scope.unit));
    let retained_231 = matches!(&quote, Some(Quote::Focused(scope, _)) if [RETAINED_99888826_231.unit, RETAINED_99888826_RETRY_231.unit].contains(&scope.unit));
    let mut live_replays = BTreeMap::new();
    let mut hourly_controls = BTreeMap::new();
    let mut monitored_epochs = BTreeSet::new();
    for scope in terminal_control_scopes() {
        if before.contains(scope.terminal_unit) {
            ensure!(scope.replay.epoch != epoch, "first-hourly terminal watcher placement is occupied");
            ensure!(monitored_epochs.insert(scope.replay.epoch), "duplicate hourly terminal watchers");
            hourly_controls.insert(scope.terminal_unit, focused::first_hourly_live_control(n, scope)?);
        }
    }
    if before.contains(suffix226::UNIT) {
        ensure!(
            extraction_drain.is_some() && epoch != 226,
            "epoch 226 suffix overlaps an existing booking"
        );
        live_replays.insert(226, suffix226::live(n)?);
    }
    if before.contains(assembly226::UNIT) {
        ensure!(
            extraction_drain.is_some() && epoch != 226 && !live_replays.contains_key(&226),
            "epoch 226 assembly overlaps another booking"
        );
        live_replays.insert(226, assembly226::live(n)?);
    }
    for spec in &REGISTERED_REPLAYS {
        if before.contains(spec.unit) {
            ensure!(
                quote.is_some() && spec.epoch != epoch,
                "epoch {} full replay already owns its lane",
                spec.epoch
            );
            ensure!(
                !live_replays.contains_key(&spec.epoch),
                "epoch {} has duplicate replay owners",
                spec.epoch
            );
            live_replays.insert(spec.epoch, live_replay(n, spec)?);
        }
    }
    for scope in capitalization271::SCOPES {
        if before.contains(scope.unit) {
            ensure!((epoch != 271 || tail_build_271) && !live_replays.contains_key(&271), "epoch 271 already has a live diagnostic");
            live_replays.insert(271, capitalization271::live(n, scope)?);
        }
    }
    if before.contains(vote_boundary::UNIT) {
        ensure!(
            closed_230.is_some() && epoch != 230,
            "another epoch 230 owner has not drained"
        );
        live_replays.insert(230, vote_boundary::live(n)?);
    }
    if before.contains(split227::UNIT) {
        ensure!(epoch != 227 || holding_227_candidate.is_some(), "epoch 227 split producer already owns the lane");
        live_replays.insert(227, split227::live(n)?);
    } else if Path::new(split227::STATE).exists() {
        split227::require_guard_drained(n)?;
    }
    let checkpoint_227_candidate = match &quote {
        Some(Quote::Checkpoint227(route, _)) => Some(*route),
        _ => None,
    };
    let mut checkpoint_227_controllers = Vec::new();
    for &route in checkpoint227::ROUTES {
        let live = before.contains(route.unit);
        let candidate = checkpoint_227_candidate.is_some_and(|selected| selected.unit == route.unit);
        if live || candidate || Path::new(route.state).exists() {
            let controller = checkpoint227::active_controller(n, route)?;
            checkpoint_227_controllers.push((route, live, candidate, controller));
        }
        if live {
            ensure!((epoch != 227 || holding_227_candidate.is_some()) && !live_replays.contains_key(&227),
                "epoch 227 checkpoint already owns the same replay lane");
            live_replays.insert(227, checkpoint227::live(n, route)?);
        } else if Path::new(route.state).join("guard-plan.json").exists() {
            checkpoint227::require_guard_drained(n, route)?;
        }
    }
    ensure!(
        checkpoint_227_controllers.iter().filter(|(_, _, _, controller)| controller.is_some()).count() <= 1,
        "epoch 227 has concurrent checkpoint supervisors"
    );
    let disk_230_candidate = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == disk230::UNIT);
    let disk_230_controller = disk230::active_controller(n)?;
    let disk_264_turnover = matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == disk264::UNIT)
        .then(|| disk264::require_turnover(n)).transpose()?;
    let mut demotion229_controllers = Vec::new();
    for route in demotion229::SUPERVISED_DISK_ROUTES {
        let candidate = matches!(&quote, Some(Quote::Demotion229(selected, _)) if selected.unit == route.unit);
        let live = before.contains(route.unit);
        if candidate || live || Path::new(route.state).exists() {
            let controller = demotion229::active_controller(n, route)?;
            ensure!(!live || controller.is_some(), "epoch 229 supervisor absent");
            demotion229_controllers.push((route, live, candidate, controller));
        }
    }
    ensure!(
        demotion229_controllers.iter().filter(|(_, _, _, controller)| controller.is_some()).count() <= 1,
        "epoch 229 has concurrent supervisors"
    );
    for route in demotion229::SCOPES {
        if before.contains(route.unit) {
            ensure!(
                epoch != 229 && !live_replays.contains_key(&229),
                "epoch 229 already has an active private replay"
            );
            live_replays.insert(229, demotion229::live(n, route)?);
        } else if Path::new(route.state).join("guard-plan.json").exists() {
            demotion229::require_guard_drained(n, route)?;
        }
    }
    for spec in SCOPES {
        if before.contains(spec.unit) {
            let closed_266_custody = spec.epoch == 266
                && (holding266::WINDOW_115046201
                    || holding266::WINDOW_115052244
                    || holding266::WINDOW_115057217)
                && matches!(&quote, Some(Quote::Holding266(_)));
            ensure!(
                quote.is_some()
                    && (epoch != spec.epoch || closed_266_custody)
                    && !live_replays.contains_key(&spec.epoch),
                "epoch {} already has a live replay or diagnostic",
                spec.epoch
            );
            live_replays.insert(spec.epoch, spec.live(n)?);
        }
    }
    let mut admission_fleet = fleet.clone();
    let closed_first_7871 = if quote.is_some() {
        drain_first_7871(n, &mut admission_fleet)?
    } else {
        None
    };
    let mut closed_v1627_230 = None;
    let mut closed_retry_next_v1627_230 = None;
    let mut closed_successor_230 = None;
    let mut closed_following_230 = None;
    let mut closed_adjacent_230 = None;
    let mut closed_overlap_266 = None;
    let mut closed_predecessor_266 = None;
    let mut closed_window_266 = None;
    let rows = admission_fleet["active"].as_array_mut().context("Foundation active roster")?;
    let mut closed_hourlies = Vec::new();
    for scope in FIRST_HOURLY {
        if !live_replays.contains_key(&scope.replay.epoch)
            && let Some(index) = rows.iter().position(|row| {
                row["epoch"] == scope.replay.epoch && row["producer"]["Id"] == scope.replay.unit
            })
        {
            let proof = focused::first_hourly_drained(n, scope, &rows[index])?;
            closed_hourlies.push((scope, rows.remove(index), proof));
        }
    }
    let closed_window_231 = if !live_replays.contains_key(&231)
        && let Some(index) = rows.iter().position(|row| row["epoch"] == 231 && row["producer"]["Id"].is_string())
    {
        let proof = overlap231::drained_sample(n, &rows[index])?;
        Some((rows.remove(index), proof))
    } else {
        None
    };
    let closed_codec_window_296 = if !live_replays.contains_key(&296)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 296
                && row["producer"]["Id"]
                    .as_str()
                    .and_then(focused::by_unit)
                    .is_some_and(|scope| scope.is_codec_window_296())
        })
    {
        let proof = focused::codec_window_296_drained_sample(n, &rows[index])?;
        Some((rows.remove(index), proof))
    } else {
        None
    };
    let mut closed_cohorts = Vec::new();
    if quote.is_some() {
        for scope in &cohort_drain::SCOPES {
            let unit = scope.registration.unit;
            if !before.contains(unit)
                && let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == unit)
            {
                let proof = scope.closed(n, Some(&rows[index]))?;
                closed_cohorts.push((scope, rows.remove(index), proof));
            }
        }
    }
    let mut closed_271 = Vec::new();
    for scope in capitalization271::SCOPES {
        if !before.contains(scope.unit)
            && let Some(terminal) = capitalization271::release_observation(n, rows, scope)?
        {
            closed_271.push(terminal);
        }
    }
    let closed_227 = if before.contains(split227::UNIT) {
        None
    } else {
        split227::release_observation(n, rows)?
    };
    let mut closed_checkpoint_227 = Vec::new();
    for &route in checkpoint227::ROUTES {
        if !before.contains(route.unit)
            && let Some(terminal) = checkpoint227::release_observation(n, rows, route)?
        {
            closed_checkpoint_227.push(terminal);
        }
    }
    let mut closed_229 = Vec::new();
    for route in demotion229::SCOPES {
        if !before.contains(route.unit)
            && let Some(terminal) = demotion229::release_observation(n, rows, route)?
        {
            closed_229.push(terminal);
        }
    }
    let closed_256 = if !before.contains(replay256::UNIT) {
        publication256::release_observation(n, rows)?
    } else { None };
    let closed_253 = if !before.contains(replay253::UNIT) {
        publication253::release_observation(n, rows)?
    } else { None };
    if let Some(handoff) = &closed_replay262 {
        delivery262::release_sample(rows, handoff)?;
    }
    holding288::account_observation(rows, active_holding_288.as_ref(), active_accounts_288.as_ref(), n)?;
    assembly226::verification::account_observation(n, rows, active_verifier_226.as_ref())?;
    if quote.is_some()
        && !live_replays.contains_key(&226)
        && let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == assembly226::UNIT)
    {
        let closure = assembly226::closed(n)?;
        assembly226::match_observed_exit(&closure, &rows[index])?;
        rows.remove(index);
    }
    if let Some(reference) = &closed_288 {
        let stopped = reference.sealed()?;
        if let Some(index) = rows.iter().position(|row| row["epoch"] == 288) {
            ensure!(
                rows[index]["producer"]["Id"] == REPLAY_288
                    && rows[index]["producer"]["InvocationID"] == stopped["invocation_id"],
                "epoch 288 fleet owner differs from the physical stop"
            );
            rows.remove(index);
        }
    }
    let suffix_226_transition = if let Some(replay) = live_replays.get(&226)
        && replay.unit == suffix226::UNIT
        && !rows.iter().any(|row| row["epoch"] == 226)
    {
        let drain = extraction_drain.as_ref().context("epoch 226 extraction drain missing")?;
        let reference =
            suffix226::launched_since_sample(replay, &fleet_ref, &observer_ref, &booking_ref, drain)?;
        rows.push(json!({"epoch":226,"phase":"diagnostic-qualification","producer":replay.owner}));
        Some(reference)
    } else {
        None
    };
    let assembly_226_transition = if let Some(replay) = live_replays.get(&226)
        && replay.unit == assembly226::UNIT
        && !rows.iter().any(|row| row["epoch"] == 226)
    {
        let transition = assembly226::launched_since_sample(replay, &fleet_ref, &observer_ref, &booking_ref)?;
        rows.push(json!({"epoch":226,"phase":"diagnostic-qualification","producer":replay.owner}));
        Some(transition)
    } else {
        None
    };
    if quote.is_some() && !live_replays.contains_key(&230)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 230 && row["producer"]["Id"] == V1627_230.unit
        })
        && let Some(proof) = focused::v1627_230_drained(n, &rows[index])?
    {
        closed_v1627_230 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&230)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 230 && row["producer"]["Id"] == RETRY_NEXT_V1627_230.unit
        })
        && let Some(proof) = focused::window_230_drained(n, &rows[index])?
    {
        closed_retry_next_v1627_230 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&230)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 230 && row["producer"]["Id"] == SUCCESSOR_REPLAY_230.unit
        })
        && let Some(proof) = focused::window_230_drained(n, &rows[index])?
    {
        closed_successor_230 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&230)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 230 && [FOLLOWING_REPLAY_230.unit, FOLLOWING_99532078_230.unit, FOLLOWING_99540161_230.unit, FOLLOWING_99547701_230.unit, FOLLOWING_99556007_230.unit]
                .iter().any(|unit| row["producer"]["Id"] == *unit)
        })
        && let Some(proof) = focused::window_230_drained(n, &rows[index])?
    {
        closed_following_230 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&230)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 230 && row["producer"]["Id"] == ADJACENT_230.unit
        })
        && let Some(proof) = focused::adjacent_230_drained(n, &rows[index])?
    {
        closed_adjacent_230 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&266)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 266 && row["producer"]["Id"] == OVERLAP_266.unit
        })
        && let Some(proof) = focused::overlap_266_drained(n, &rows[index])?
    {
        closed_overlap_266 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&266)
        && let Some(index) = rows.iter().position(|row| {
            row["epoch"] == 266 && row["producer"]["Id"] == PREDECESSOR_266.unit
        })
        && let Some(proof) = focused::predecessor_266_drained(n, &rows[index])?
    {
        closed_predecessor_266 = Some((rows.remove(index), proof));
    }
    if quote.is_some() && !live_replays.contains_key(&266) {
        for spec in [&WINDOW_266, &SUCCESSOR_WINDOW_266, &FOLLOWING_WINDOW_266_RETRY, &NEXT_HOURLY_266, &WINDOW_114961313, &WINDOW_114966869, &WINDOW_114971743, &WINDOW_114977106, &WINDOW_114982600, &WINDOW_114988960, &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107, &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054, &EXTENSION_115034707, &EXTENSION_115040225, &EXTENSION_115046201, &EXTENSION_115052244, &EXTENSION_115057217, &EXTENSION_115063169, &ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500, &RETAINED_115093827, &RETAINED_115100605, &RETAINED_115107409, &RETRY_RETAINED_115107409, &RETAINED_115114663] {
            if let Some(index) = rows.iter().position(|row| {
                row["epoch"] == 266 && row["producer"]["Id"] == spec.unit
            }) && let Some(proof) = focused::window_266_drained(n, spec, Some(&rows[index]))?
            {
                closed_window_266 = Some((spec, rows.remove(index), proof));
                break;
            }
        }
    }
    if drained_delivery258.is_some() {
        admission_fleet["active"].as_array_mut().context("Foundation active roster")?
            .retain(|row| row["epoch"] != 258 || row["phase"] != "upload-readback");
    }
    publication296::reconcile_fleet(&mut admission_fleet, active_publication_296.as_ref())?;
    publication256_recovery_v1::reconcile_fleet(n, &mut admission_fleet, active_publication_256_recovery.as_ref())?;
    publication256::reconcile_fleet(n, &mut admission_fleet, active_publication_256.as_ref())?;
    publication253_staged_v3::reconcile_fleet(n, &mut admission_fleet, active_publication_253_staged.as_ref())?;
    publication253::reconcile_fleet(n, &mut admission_fleet, active_publication_253.as_ref())?;
    let roster = fleet_roster(
        &admission_fleet,
        &booking,
        &released_replays,
        &active_deliveries,
        &live_replays,
    )?;
    if !census && private_141.is_none() {
        let epoch_inventory: Vec<_> = fleet["inventory"]["entries"]
            .as_array()
            .context("Foundation inventory")?
            .iter()
            .filter(|row| row["epoch"] == epoch)
            .collect();
        if staged_226_candidate {
            ensure!(
                epoch_inventory.len() == 1 && staged226::archive_identity_matches(epoch_inventory[0]),
                "epoch 226 accepted inventory does not match the staged archive pin"
            );
        } else if matches!(&quote, Some(Quote::Holding260(..))) {
            ensure!(
                epoch_inventory.len() == 1 && holding260::archive_matches(epoch_inventory[0])?,
                "epoch 260 accepted inventory does not match its verified publication"
            );
        } else if matches!(&quote, Some(Quote::Holding271Tail(_))) {
            ensure!(
                epoch_inventory.len() == 1 && holding271_tail::ready_archive(epoch_inventory[0]),
                "epoch 271 verification tail requires the exact canonical ready pair"
            );
        } else if let Some(Quote::Delivery258(handoff, route)) = &quote
            && route.is_staged()
        {
            ensure!(
                epoch_inventory.len() == 1
                    && delivery258::recovery_inventory_matches(handoff, epoch_inventory[0], *route)?,
                "epoch 258 accepted inventory does not match its recovery target"
            );
        } else {
            ensure!(
                epoch_inventory.len() == 1 && (epoch_inventory[0]["state"] == "missing"
                    || matches!(&quote, Some(Quote::Holding226(_, true)))
                        && matches!(epoch_inventory[0]["state"].as_str(), Some("ready-pair" | "archive-only"))),
                "epoch {epoch} inventory no longer missing"
            );
        }
    }
    let booked: BTreeSet<String> = booking["owners"]
        .as_object()
        .context("booked owners")?
        .keys()
        .cloned()
        .collect();
    let mut released_units: BTreeSet<_> = released_replays.into_values().collect();
    if extraction_drain.is_some() {
        released_units.insert(BROKER_226);
    }
    let closed_audit = quote
        .as_ref()
        .map(|_| withdrawn_audit(n, &booking))
        .transpose()?;
    if closed_audit.is_some() {
        released_units.insert(AUXILIARY[1]);
    }
    let mut expected = booked.clone();
    for bank in &frozen_banks {
        ensure!(expected.insert(bank.route.unit.to_owned()), "frozen Bank already booked");
    }
    for unit in verification_handoffs.keys() {
        ensure!(expected.insert(unit.clone()), "verifier handoff {unit} already booked");
    }
    for unit in &released_units {
        ensure!(
            expected.remove(*unit),
            "released Foundation reservation {unit} is missing"
        );
    }
    let restore_263 = matches!(&quote, Some(Quote::Restore263(_)));
    let launch_fit_263 = restore_263 && controller.is_some();
    let extraction_event = matches!(&quote, Some(Quote::Extraction271(_))) && controller.is_some();
    let controller_owner = controller
        .as_ref()
        .map(|c| c.check(n, launch_fit_263, extraction_event))
        .transpose()?;
    let held = if controller.as_ref().is_some_and(|c| c.held) {
        Some(held_owner(n, launch_fit_263)?)
    } else {
        None
    };
    if let Some(c) = &controller {
        ensure!(
            expected.insert(c.unit.to_owned()),
            "epoch 262 controller already booked as a peer"
        );
    }
    if let Some((held, _)) = &held {
        ensure!(
            expected.insert(text(held, "Id")?.to_owned()),
            "held owner already booked as a peer"
        );
    }
    for (unit, owner) in auxiliary {
        if owner.is_some() {
            ensure!(expected.insert(unit.to_owned()), "{unit} booked twice");
        }
    }
    for interval in &active_interval_141 {
        ensure!(expected.insert(interval.unit.to_owned()), "epoch 141 replay booked twice");
    }
    for (_, owner, _, _) in active_deliveries.values() {
        let unit = text(owner, "Id")?;
        ensure!(
            expected.insert(unit.to_owned()),
            "delivery {unit} booked twice"
        );
    }
    for scope in terminal_control_scopes() {
        if hourly_controls.contains_key(scope.terminal_unit) {
            ensure!(expected.insert(scope.terminal_unit.to_owned()),
                "first-hourly terminal watcher booked twice");
        }
    }
    for replay in live_replays.values() {
        ensure!(
            expected.insert(replay.unit.to_owned()),
            "replay {} booked twice",
            replay.unit
        );
    }
    ensure!(
        before == expected,
        "unaccounted or missing Foundation owners: {:?}",
        before.symmetric_difference(&expected).collect::<Vec<_>>()
    );
    ensure!(
        fs::metadata(text(&observer["filesystem"], "path")?)?.dev() == device,
        "Foundation filesystem changed"
    );
    let mount = if restore_263 {
        restore263::scratch(launch_fit_263, device)?
    } else if quote.is_some() {
        ensure!(
            fs::metadata("/home/ubuntu/.jetstreamer-private")?.dev() == device,
            "Foundation replay output filesystem changed"
        );
        Value::Null
    } else {
        pristine(device)?
    };
    let following_230_source = match &quote {
        Some(Quote::FollowingIntake230(source) | Quote::FollowingPoh230(source)) => Some(source.clone()),
        Some(Quote::Focused(spec, _)) if spec.unit == FOLLOWING_99540161_230.unit =>
            Some(focused::following_99540161_230_source()?),
        Some(Quote::Focused(spec, _)) if spec.unit == FOLLOWING_99547701_230.unit =>
            Some(focused::following_99547701_230_source()?),
        Some(Quote::Focused(spec, _)) if spec.unit == FOLLOWING_99556007_230.unit =>
            Some(focused::following_99556007_230_source()?),
        Some(Quote::Focused(spec, _)) if spec.unit == FOLLOWING_99532078_230.unit =>
            Some(focused::following_99532078_230_source()?),
        _ if following_replay_230 => Some(following_230_intake()?),
        _ => None,
    };
    let following_230_drain = following_230_source
        .as_ref()
        .map(|source| focused::following_230_predecessor(n, &source.sealed()?))
        .transpose()?;
    let resources_before = live::resources_at(Path::new(FILESYSTEM))?;
    let bootstrap_263 = matches!(&quote, Some(Quote::Bootstrap263(_)));
    let tail_bootstrap_288 = matches!(&quote, Some(Quote::TailBootstrap288(_)));
    let tail_replay_288 = matches!(&quote, Some(Quote::TailReplay288(_)));
    let verify_266_overlap = matches!(&quote, Some(Quote::VerifyBridge266(_) | Quote::VerifyExtension266(_) | Quote::VerifyNextExtension266(_) | Quote::VerifySuccessorOverlap266(_) | Quote::VerifyOverlap115028054(_) | Quote::VerifyOverlap115034707(_) | Quote::VerifyOverlap115040225(_) | Quote::VerifyOverlap115046201(_) | Quote::VerifyOverlap115052244(_) | Quote::VerifyOverlap115057217(_) | Quote::VerifyOverlap115063169(_)));
    let verify_231_overlap = matches!(&quote, Some(Quote::Verify231(_)));
    let adjacent_230 = matches!(&quote, Some(Quote::AdjacentIntake230(_)));
    let copy_230 = adjacent_230 || matches!(&quote, Some(Quote::SuccessorIntake230(_) | Quote::FollowingIntake230(_)));
    let verify_230 = matches!(&quote, Some(Quote::FollowingPoh230(_) | Quote::ClosedPoh230(_)));
    let next_266 = matches!(&quote, Some(Quote::NextIntake266(_) | Quote::SuccessorIntake266(_) | Quote::FollowingIntake266(_) | Quote::HourlyIntake266(..)));
    let verify_227_route = match &quote {
        Some(Quote::Verify227(_, route)) => *route,
        _ => None,
    };
    let verify_227_cpus = verify_227_route.map_or(verification227::CPUS, |route| route.cpus);
    let (verify_231_cpus, verify_231_siblings) = match &quote {
        Some(Quote::Verify231(scope)) => overlap231::cpu_group(text(scope, "unit")?),
        _ => overlap231::cpu_group(overlap231::UNIT),
    };
    let selected = if census {
        BTreeSet::new()
    } else if let Some(candidate) = &private_141 {
        candidate.cpus()
    } else {
        units::parse_cpu_list(match epoch {
        212 | 224 | 229 | 264 | 296 if first_hourly_quote.is_some() => first_hourly_quote.unwrap().replay.cpus,
        226 if matches!(&quote, Some(Quote::Holding226(..))) => holding226::CPUS,
        226 => "16-23",
        227 if holding_227_candidate.is_some() => holding227::CPUS,
        227 if let Some(route) = checkpoint_227_candidate => route.cpu_group().0,
        227 if matches!(&quote, Some(Quote::Verify227(..))) => verify_227_cpus,
        227 => split227::CPUS,
        229 => match &quote {
            Some(Quote::Demotion229(route, _)) => route.cpu_group().0,
            _ => demotion229::CPUS,
        },
        230 => match &quote {
            Some(Quote::AdjacentIntake230(_) | Quote::SuccessorIntake230(_)) => "48",
            Some(Quote::FollowingIntake230(_) | Quote::FollowingPoh230(_) | Quote::ClosedPoh230(_)) => FOLLOWING_230_CPU,
            Some(Quote::Focused(spec, _)) => spec.cpus,
            _ => GAP_230.cpus,
        },
        231 if verify_231_overlap => verify_231_cpus,
        231 if matches!(&quote,Some(Quote::Focused(scope,_)) if scope.unit==RETAINED_99941839_231.unit) => focused::RETAINED_99941839_231_WATCHER.all_cpus,
        231 if matches!(&quote,Some(Quote::Focused(scope,_)) if scope.unit==RETAINED_99958116_231.unit) => focused::RETAINED_99958116_231_WATCHER.all_cpus,
        231 if matches!(&quote,Some(Quote::Focused(scope,_)) if scope.unit==RETAINED_99958116_RETRY_231.unit) => focused::RETAINED_99958116_RETRY_231_WATCHER.all_cpus,
        231 if matches!(&quote,Some(Quote::Focused(scope,_)) if scope.unit==RETAINED_99950049_231.unit) => focused::RETAINED_99950049_231_WATCHER.all_cpus,
        231 if extension_231 => RETAINED_99896114_231_CPUS,
        231 if retained_231 => RETAINED_99888826_231_CPUS,
        231 if hourly_231 => HOURLY_231_ALL_CPUS,
        253 => replay253::CPUS,
        256 => replay256::CPUS,
        258 if matches!(&quote, Some(Quote::FullReplay(_))) => replay258::CPUS,
        258 if delivery_258 => delivery258::CPUS,
        258 => RESTORE_258.cpus,
        260 if delivery_260 => delivery260::CPUS,
        260 if matches!(&quote, Some(Quote::Holding260(..))) => holding260::CPUS,
        260 => RESTORE_260.cpus,
        263 if matches!(&quote, Some(Quote::FullReplay(_))) => restore263::CPUS,
        263 if matches!(&quote, Some(Quote::Restore263(_))) => restore263::CPUS,
        263 if delivery_263 => delivery263::CPUS,
        263 => BOOTSTRAP_263_CPU,
        266 if let Some(cpus) = first_hourly_quote.and_then(|scope| fixed_266_producer_cpus(scope.replay.unit)) => cpus,
        266 if matches!(&quote, Some(Quote::Holding266(_))) => holding266::CPUS,
        266 if verify_266_overlap => window266_next::OVERLAP_CPU,
        266 if next_266 => NEXT_266_CPU,
        266 if matches!(&quote, Some(Quote::Focused(spec, _)) if spec.uses_retained_bootstrap_266())
            || next_window_266_drain.is_some() => window266_next::CPUS,
        266 if adjacent_115069270_drain.is_some() => ADJACENT_115069270.cpus,
        266 if retained_115080914_drain.is_some() => RETAINED_115080914.cpus,
        266 if retained_115087500_drain.is_some() => RETAINED_115087500.cpus,
        266 if retained_115093827_drain.is_some() => RETAINED_115093827.cpus,
        266 if retained_115100605_drain.is_some() => RETAINED_115100605.cpus,
        266 if retained_115114663.is_some() => RETAINED_115114663.cpus,
        266 if retained_115107409_drain.is_some() => RETAINED_115107409.cpus,
        266 if retained_115075012_drain.is_some() => RETAINED_115075012.cpus,
        266 => OVERLAP_266.cpus,
        271 if matches!(&quote, Some(Quote::Holding271Tail(_))) => holding271_tail::CPUS,
        271 if delivery_271 => delivery271::CPUS,
        271 if tail_build_271 || tail_custody_271 => BUILD_271_CPUS,
        271 => capitalization271::CPUS,
        288 if matches!(&quote, Some(Quote::Stream288(_))) => holding288::stream::CPUS,
        288 if tail_bootstrap_288 => BOOTSTRAP_263_CPU,
        288 if tail_replay_288 => TAIL_REPLAY_288_CPUS,
        288 => holding288::CPUS,
        252 | 261 => "24-31",
        262 if matches!(&quote, Some(Quote::Delivery262(_))) => delivery262::CPUS,
        296 if matches!(&quote, Some(Quote::Replay296(_))) => replay296::CPUS,
        296 => match &quote {
            Some(Quote::Focused(spec, _)) if spec.is_codec_window_296() => spec.cpus,
            _ => "56-63",
        },
        _ => "40-47",
        })?
    };
    let cpu_width = if census { 0 }
        else if copy_230 || verify_230 || next_266 || bootstrap_263 || tail_bootstrap_288 || verify_266_overlap { 1 } else if private_141.is_some() { 3 }
        else if retained_231 || extension_231 {
            let Some(Quote::Focused(scope, _)) = &quote else {
                bail!("retained epoch 231 requires its focused quote")
            };
            retained_231_quote_width(scope.unit)
        }
        else if hourly_231 { 7 }
        else if first_hourly_quote.is_some_and(|scope| six_cpu_hourly_producer(scope.replay.unit)) { 6 }
        else if first_hourly_quote.is_some_and(|scope| scope.replay.is_checkpoint264() || [disk264::UNIT, disk264::successor::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, standalone264_114135306::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, retained229_98994104::UNIT, fifth229_98994104::UNIT, disk229_trace::UNIT, recovered212_91642648::UNIT, retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&scope.replay.unit) || focused::corrected_212(scope.replay.unit)) { 4 }
        else if let Some(route) = checkpoint_227_candidate { route.quote_width() }
        else if verify_231_overlap { units::parse_cpu_list(verify_231_cpus)?.len() }
        else if matches!(&quote, Some(Quote::Verify227(..))) { 2 }
        else if holding_227_candidate.is_some() { 2 }
        else if matches!(&quote, Some(Quote::Demotion229(route, _)) if route.is_stderr_trace()) { 10 }
        else if matches!(epoch, 227 | 229) { 9 }
        else if tail_build_271 || tail_custody_271 || matches!(&quote, Some(Quote::Holding226(..) | Quote::Holding260(..) | Quote::Holding266(_) | Quote::Holding271Tail(_) | Quote::Holding288(_) | Quote::Accounts288(_) | Quote::Stream288(_))) { 2 } else { 8 };
    let cpus = units::affinity_width(&json!({"cpu_affinity":selected}), cpu_width)?;
    let private_exclusive = private_141.as_ref().map(interval141::Candidate::exclusive).transpose()?;
    let assembly_exclusive = units::parse_cpu_list(assembly226::EXCLUSIVE)?;
    let checkpoint_227_exclusive = checkpoint_227_candidate
        .map(|route| units::parse_cpu_list(route.cpu_group().1))
        .transpose()?;
    let verify_227_exclusive = units::parse_cpu_list(
        verify_227_route.map_or(verification227::EXCLUSIVE, |route| route.exclusive_cpus),
    )?;
    let verify_231_exclusive = units::parse_cpu_list(verify_231_siblings)?;
    let split_227_exclusive = units::parse_cpu_list(split227::EXCLUSIVE)?;
    let demotion_229_exclusive = match &quote {
        Some(Quote::Demotion229(route, _)) => units::parse_cpu_list(route.cpu_group().1)?,
        _ => units::parse_cpu_list(demotion229::EXCLUSIVE)?,
    };
    let delivery_226_exclusive = units::parse_cpu_list(delivery226::EXCLUSIVE)?;
    let delivery_260_exclusive = units::parse_cpu_list(delivery260::EXCLUSIVE)?;
    let delivery_262_exclusive = units::parse_cpu_list(delivery262::EXCLUSIVE)?;
    let delivery_263_exclusive = units::parse_cpu_list(delivery263::EXCLUSIVE)?;
    let delivery_271_exclusive = units::parse_cpu_list(delivery271::EXCLUSIVE)?;
    let delivery_258_exclusive = units::parse_cpu_list(delivery258::EXCLUSIVE)?;
    let holding_exclusive = units::parse_cpu_list(holding288::EXCLUSIVE)?;
    let stream_288_exclusive = units::parse_cpu_list(holding288::stream::EXCLUSIVE)?;
    let holding_226_exclusive = units::parse_cpu_list(holding226::EXCLUSIVE)?;
    let holding_260_exclusive = units::parse_cpu_list(holding260::EXCLUSIVE)?;
    let holding_227_exclusive = units::parse_cpu_list(holding227::EXCLUSIVE)?;
    let holding_266_exclusive = units::parse_cpu_list(holding266::EXCLUSIVE)?;
    let holding_271_tail_exclusive = units::parse_cpu_list(holding271_tail::EXCLUSIVE)?;
    let overlap_exclusive = units::parse_cpu_list(OVERLAP_266_EXCLUSIVE)?;
    let adjacent_266_group = units::parse_cpu_list(ADJACENT_115069270_EXCLUSIVE)?;
    let retained_115114663_group = units::parse_cpu_list(RETAINED_115114663_EXCLUSIVE)?;
    let retained_115075012_group = units::parse_cpu_list(RETAINED_115075012_EXCLUSIVE)?;
    let next_hourly_266_exclusive = units::parse_cpu_list(NEXT_HOURLY_266_EXCLUSIVE)?;
    let guarded_singleton = match &quote {
        Some(Quote::FullReplay(full)) if full.epoch == 253 => Some((253, replay253::CPUS, replay253::EXCLUSIVE)),
        Some(Quote::FullReplay(full)) if full.epoch == 256 => Some((256, replay256::CPUS, replay256::EXCLUSIVE)),
        _ => None,
    };
    let singleton_placement = guarded_singleton.map(|(epoch, cpu, exclusive)|
        units::parse_cpu_list(exclusive).map(|cores| (epoch, cpu, cores))).transpose()?;
    let first_hourly_quote_group = first_hourly_quote
        .map(|scope| units::parse_cpu_list(scope.exclusive)).transpose()?;
    let hourly_231_group = units::parse_cpu_list(HOURLY_231_EXCLUSIVE)?;
    let retained_99941839_group = units::parse_cpu_list(focused::RETAINED_99941839_231_WATCHER.exclusive)?;
    let retained_99958116_group = units::parse_cpu_list(focused::RETAINED_99958116_231_WATCHER.exclusive)?;
    let retained_99950049_group = units::parse_cpu_list(focused::RETAINED_99950049_231_WATCHER.exclusive)?;
    let extension_231_group = units::parse_cpu_list(RETAINED_99896114_231_EXCLUSIVE)?;
    let retained_231_group = units::parse_cpu_list(RETAINED_99888826_231_EXCLUSIVE)?;
    let bridge_group = units::parse_cpu_list("48-55,112-119")?;
    let adjacent_copy_group = units::parse_cpu_list("48,112")?;
    let following_230_group = units::parse_cpu_list(FOLLOWING_230_EXCLUSIVE)?;
    let following_replay_group = units::parse_cpu_list(FOLLOWING_REPLAY_230_EXCLUSIVE)?;
    let bootstrap_263_group = units::parse_cpu_list(BOOTSTRAP_263_EXCLUSIVE)?;
    let tail_replay_288_group = units::parse_cpu_list(TAIL_REPLAY_288_EXCLUSIVE)?;
    let restore_263_group = units::parse_cpu_list(restore263::EXCLUSIVE)?;
    let next_266_group = units::parse_cpu_list(NEXT_266_EXCLUSIVE)?;
    let next_window_266_group = units::parse_cpu_list(window266_next::EXCLUSIVE_CPUS)?;
    let bridge_overlap_group = units::parse_cpu_list(window266_next::OVERLAP_EXCLUSIVE)?;
    let build_271_group = units::parse_cpu_list(BUILD_271_EXCLUSIVE)?;
    let runtime_comparison_271_exclusive = matches!(&quote, Some(Quote::RuntimeComparison271(..) | Quote::VerificationTailReplay271 { .. } | Quote::Extraction271(_)))
        .then(capitalization271::exclusive)
        .transpose()?;
    let (codec_window_296_group, codec_window_296_guard) =
        if matches!(&quote, Some(Quote::Focused(spec, _)) if spec.is_codec_window_296() && spec.cpus == "40-47") {
            (units::parse_cpu_list("40-47,104-111")?, 104)
        } else {
            (units::parse_cpu_list("32-39,96-103")?, 96)
        };
    let exclusive = match &quote {
        Some(Quote::FullReplay(_)) if let Some((_, cpu, cores)) = &singleton_placement => {
            replay296::verify_cpu_group(cpu, cores)?;
            cores
        }
        Some(Quote::Demotion229(route, _)) => {
            replay296::verify_cpu_group(route.cpu_group().0, &demotion_229_exclusive)?;
            &demotion_229_exclusive
        }
        Some(Quote::Checkpoint227(route, _)) => {
            let exclusive = checkpoint_227_exclusive.as_ref().context("missing epoch 227 CPU group")?;
            replay296::verify_cpu_group(route.cpu_group().0, exclusive)?;
            exclusive
        }
        Some(Quote::Split227(_)) => {
            replay296::verify_cpu_group(split227::CPUS, &split_227_exclusive)?;
            &split_227_exclusive
        }
        Some(Quote::Verify227(..)) => {
            replay296::verify_cpu_group(verify_227_cpus, &verify_227_exclusive)?;
            &verify_227_exclusive
        }
        Some(Quote::Verify231(_)) => {
            replay296::verify_cpu_group(verify_231_cpus, &verify_231_exclusive)?;
            &verify_231_exclusive
        }
        Some(Quote::Assembly226(_) | Quote::Verify226(_)) => {
            replay296::verify_cpu_group("14,16-23", &assembly_exclusive)?;
            &assembly_exclusive
        }
        Some(Quote::Delivery226(_)) => {
            replay296::verify_cpu_group(assembly226::CPUS, &delivery_226_exclusive)?;
            &delivery_226_exclusive
        }
        Some(Quote::Delivery260(_)) => {
            replay296::verify_cpu_group(delivery260::CPUS, &delivery_260_exclusive)?;
            &delivery_260_exclusive
        }
        Some(Quote::Delivery262(_)) => {
            replay296::verify_cpu_group(delivery262::CPUS, &delivery_262_exclusive)?;
            &delivery_262_exclusive
        }
        Some(Quote::Delivery263(_)) => {
            replay296::verify_cpu_group(delivery263::CPUS, &delivery_263_exclusive)?;
            &delivery_263_exclusive
        }
        Some(Quote::Delivery271(_)) => {
            replay296::verify_cpu_group(delivery271::CPUS, &delivery_271_exclusive)?;
            &delivery_271_exclusive
        }
        Some(Quote::Delivery258(..)) => {
            replay296::verify_cpu_group(delivery258::CPUS, &delivery_258_exclusive)?;
            &delivery_258_exclusive
        }
        Some(Quote::Holding226(..)) => {
            replay296::verify_cpu_group(holding226::CPUS, &holding_226_exclusive)?;
            &holding_226_exclusive
        }
        Some(Quote::Holding260(..)) => {
            replay296::verify_cpu_group(holding260::CPUS, &holding_260_exclusive)?;
            &holding_260_exclusive
        }
        Some(Quote::Holding227(..)) => {
            replay296::verify_cpu_group(holding227::CPUS, &holding_227_exclusive)?;
            &holding_227_exclusive
        }
        Some(Quote::Holding266(_)) => {
            replay296::verify_cpu_group(holding266::CPUS, &holding_266_exclusive)?;
            &holding_266_exclusive
        }
        Some(Quote::Holding271Tail(_)) => {
            replay296::verify_cpu_group(holding271_tail::CPUS, &holding_271_tail_exclusive)?;
            &holding_271_tail_exclusive
        }
        Some(Quote::Stream288(_)) => {
            replay296::verify_cpu_group(holding288::stream::CPUS, &stream_288_exclusive)?;
            &stream_288_exclusive
        }
        Some(Quote::Holding288(_) | Quote::Accounts288(_)) => {
            replay296::verify_cpu_group(holding288::CPUS, &holding_exclusive)?;
            &holding_exclusive
        }
        Some(Quote::NextIntake266(_) | Quote::SuccessorIntake266(_) | Quote::FollowingIntake266(_) | Quote::HourlyIntake266(..)) => {
            replay296::verify_cpu_group(NEXT_266_CPU, &next_266_group)?;
            &next_266_group
        }
        Some(Quote::NextWindow266Preview(_) | Quote::Extension266Preview(_)) => {
            replay296::verify_cpu_group(window266_next::CPUS, &next_window_266_group)?;
            &next_window_266_group
        }
        Some(Quote::Restore263(_) | Quote::FullReplay(FullReplayQuote {epoch: 263, ..})) => {
            replay296::verify_cpu_group(restore263::CPUS, &restore_263_group)?;
            &restore_263_group
        }
        Some(Quote::Bootstrap263(_) | Quote::TailBootstrap288(_)) => {
            replay296::verify_cpu_group(BOOTSTRAP_263_CPU, &bootstrap_263_group)?;
            &bootstrap_263_group
        }
        Some(Quote::TailReplay288(_)) => {
            replay296::verify_cpu_group(TAIL_REPLAY_288_CPUS, &tail_replay_288_group)?;
            &tail_replay_288_group
        }
        Some(Quote::AdjacentIntake230(_) | Quote::SuccessorIntake230(_)) => {
            replay296::verify_cpu_group("48", &adjacent_copy_group)?;
            &adjacent_copy_group
        }
        Some(Quote::FollowingIntake230(_) | Quote::FollowingPoh230(_) | Quote::ClosedPoh230(_)) => {
            replay296::verify_cpu_group(FOLLOWING_230_CPU, &following_230_group)?;
            &following_230_group
        }
        Some(Quote::Focused(_, _)) if let Some(scope) = first_hourly_quote => {
            check_first_hourly_placement(scope, scope.all_cpus)?;
            let group = first_hourly_quote_group.as_ref().context("first-hourly physical cores")?;
            replay296::verify_cpu_group(scope.all_cpus, group)?;
            group
        }
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_99941839_231.unit => {
            replay296::verify_cpu_group(focused::RETAINED_99941839_231_WATCHER.all_cpus, &retained_99941839_group)?;
            &retained_99941839_group
        }
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_99958116_231.unit => {
            replay296::verify_cpu_group(focused::RETAINED_99958116_231_WATCHER.all_cpus, &retained_99958116_group)?;
            &retained_99958116_group
        }
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_99958116_RETRY_231.unit => {
            replay296::verify_cpu_group(focused::RETAINED_99958116_RETRY_231_WATCHER.all_cpus, &retained_99958116_group)?;
            &retained_99958116_group
        }
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_99950049_231.unit => {
            replay296::verify_cpu_group(focused::RETAINED_99950049_231_WATCHER.all_cpus, &retained_99950049_group)?;
            &retained_99950049_group
        }
        Some(Quote::Focused(spec, _)) if [RETAINED_99896114_231.unit, RETAINED_99904088_231.unit, RETAINED_99911642_231.unit, RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit, DIRECT_99926737_231.unit, RETAINED_99934488_231.unit, RETAINED_99941839_231.unit, RETAINED_99950049_231.unit, RETAINED_99958116_231.unit,RETAINED_99958116_RETRY_231.unit].contains(&spec.unit) => {
            replay296::verify_cpu_group(RETAINED_99896114_231_CPUS, &extension_231_group)?;
            &extension_231_group
        }
        Some(Quote::Focused(spec, _)) if [RETAINED_99888826_231.unit, RETAINED_99888826_RETRY_231.unit].contains(&spec.unit) => {
            replay296::verify_cpu_group(RETAINED_99888826_231_CPUS, &retained_231_group)?;
            &retained_231_group
        }
        Some(Quote::Focused(_, _)) if hourly_231 => {
            replay296::verify_cpu_group(HOURLY_231_ALL_CPUS, &hourly_231_group)?;
            &hourly_231_group
        }
        Some(Quote::Focused(spec, _)) if following_replay_230 => {
            replay296::verify_cpu_group(spec.cpus, &following_replay_group)?;
            &following_replay_group
        }
        Some(Quote::Focused(_, _)) if first_7871_candidate || successor_230_replay => {
            focused::second_hourly_drained(n)?;
            replay296::verify_cpu_group(FIRST_7871_230.cpus, &bridge_group)?;
            &bridge_group
        }
        Some(Quote::Focused(spec, _)) if v1627_candidate || adjacent_replay_candidate || next_v1627_candidate => {
            replay296::verify_cpu_group(spec.cpus, &bridge_group)?;
            &bridge_group
        }
        Some(Quote::VerifyBridge266(_) | Quote::VerifyExtension266(_) | Quote::VerifyNextExtension266(_) | Quote::VerifySuccessorOverlap266(_) | Quote::VerifyOverlap115028054(_) | Quote::VerifyOverlap115034707(_) | Quote::VerifyOverlap115040225(_) | Quote::VerifyOverlap115046201(_) | Quote::VerifyOverlap115052244(_) | Quote::VerifyOverlap115057217(_) | Quote::VerifyOverlap115063169(_)) => {
            replay296::verify_cpu_group(window266_next::OVERLAP_CPU, &bridge_overlap_group)?;
            &bridge_overlap_group
        }
        Some(Quote::Focused(spec, _)) if spec.uses_retained_bootstrap_266() => {
            ensure!(
                selected == units::parse_cpu_list(spec.cpus)?,
                "epoch 266 retained-bootstrap quote selected a foreign producer CPU set"
            );
            replay296::verify_cpu_group(spec.cpus, &next_window_266_group)?;
            &next_window_266_group
        }
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115114663.unit => {
            replay296::verify_cpu_group(RETAINED_115114663_PLACEMENT, &retained_115114663_group)?;
            &retained_115114663_group
        }
        Some(Quote::Focused(spec, _)) if spec.unit == ADJACENT_115069270.unit => {
            replay296::verify_cpu_group(spec.cpus, &adjacent_266_group)?;
            &adjacent_266_group
        }
        Some(Quote::Focused(spec, _)) if [RETAINED_115075012.unit, RETAINED_115080914.unit, RETAINED_115087500.unit, RETAINED_115093827.unit, RETAINED_115100605.unit, RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&spec.unit) => {
            replay296::verify_cpu_group(RETAINED_115075012_PLACEMENT, &retained_115075012_group)?;
            &retained_115075012_group
        }
        Some(Quote::Focused(spec, _)) if spec.is_sibling_guard_window_266() => {
            replay296::verify_cpu_group(spec.cpus, &next_hourly_266_exclusive)?;
            &next_hourly_266_exclusive
        }
        Some(Quote::Focused(spec, _)) if spec.epoch == 266 => {
            replay296::verify_cpu_group("30,32-39", &overlap_exclusive)?;
            &overlap_exclusive
        }
        Some(Quote::Focused(spec, _)) if spec.is_codec_window_296() => {
            replay296::verify_cpu_group(spec.cpus, &codec_window_296_group)?;
            &codec_window_296_group
        }
        Some(Quote::Replay296(replay)) => &replay.placement.exclusive_cpus,
        Some(Quote::RuntimeComparison271(..) | Quote::VerificationTailReplay271 { .. } | Quote::Extraction271(_)) =>
            runtime_comparison_271_exclusive.as_ref().context("missing epoch 271 physical cores")?,
        Some(Quote::VerificationTailBuild271(_) | Quote::VerificationTailCustody271(_)) => {
            replay296::verify_cpu_group(BUILD_271_CPUS, &build_271_group)?;
            &build_271_group
        }
        _ => private_exclusive.as_ref().unwrap_or(&selected),
    };
    let mut recorded = BTreeMap::new();
    for bank in &frozen_banks {
        ensure!(exclusive.is_disjoint(&bank.physical), "epoch {epoch} overlaps the frozen Bank probe or guard");
        let aux = &bank.owner;
        recorded.insert(bank.route.unit.to_owned(), (aux.owner.clone(), aux.memory, aux.ticks));
    }
    for (unit, (aux, physical, _)) in &verification_handoffs {
        ensure!(exclusive.is_disjoint(physical), "epoch {epoch} overlaps verifier handoff {unit}");
        recorded.insert(unit.clone(), (aux.owner.clone(), aux.memory, aux.ticks));
    }
    for scope in terminal_control_scopes() {
        if let Some(control) = hourly_controls.get(scope.terminal_unit) {
            let group = units::parse_cpu_list(scope.terminal_cores)?;
            replay296::verify_cpu_group(&scope.terminal_cpu.to_string(), &group)?;
            ensure!(exclusive.is_disjoint(&group),
                "epoch {epoch} overlaps the epoch {} terminal watcher physical core", scope.replay.epoch);
            recorded.insert(scope.terminal_unit.to_owned(), control.clone());
        }
    }
    for unit in booked
        .iter()
        .filter(|unit| !released_units.contains(unit.as_str()))
    {
        let owner = n.show_fields(unit, OWNER_FIELDS)?;
        let recorded_owner = &booking["owners"][unit];
        for field in [
            "MainPID",
            "InvocationID",
            "ControlGroup",
            "AllowedCPUs",
            "MemoryMax",
        ] {
            ensure!(
                owner[field] == recorded_owner[field] && !owner[field].is_null(),
                "booked owner {unit} changed {field}"
            );
        }
        if let Some(prior) = roster.values().find(|prior| prior["Id"] == *unit) {
            live::same_owner(prior, &owner)?;
        }
        let cap = text(&owner, "MemoryMax")?.parse()?;
        require_disjoint_cpus(epoch, exclusive, unit, &owner)?;
        let memory = live::finite_owner(&owner, unit, text(&owner, "InvocationID")?, cap)?;
        let process_start_ticks = process_ticks(text(&owner, "MainPID")?.parse()?)?;
        recorded.insert(unit.clone(), (owner, memory, process_start_ticks));
    }
    for (unit, owner) in auxiliary {
        if let Some(aux) = owner {
            require_disjoint_cpus(epoch, exclusive, unit, &aux.owner)?;
            recorded.insert(unit.to_owned(), (aux.owner.clone(), aux.memory, aux.ticks));
        }
    }
    if active_holding_226.is_some() {
        replay296::verify_cpu_group(holding226::CPUS, &holding_226_exclusive)?;
        ensure!(exclusive.is_disjoint(&holding_226_exclusive),
            "epoch {epoch} overlaps the epoch 226 prefix custody physical cores");
    }
    if active_holding_260.is_some() {
        replay296::verify_cpu_group(holding260::CPUS, &holding_260_exclusive)?;
        ensure!(exclusive.is_disjoint(&holding_260_exclusive),
            "epoch {epoch} overlaps the epoch 260 bootstrap custody physical cores");
    }
    if active_holding_227.is_some() {
        replay296::verify_cpu_group(holding227::CPUS, &holding_227_exclusive)?;
        ensure!(exclusive.is_disjoint(&holding_227_exclusive),
            "epoch {epoch} overlaps the epoch 227 archive custody physical cores");
    }
    if active_holding_266.is_some() {
        replay296::verify_cpu_group(holding266::CPUS, &holding_266_exclusive)?;
        ensure!(exclusive.is_disjoint(&holding_266_exclusive),
            "epoch {epoch} overlaps the epoch 266 archive custody physical cores");
    }
    if active_holding_271_tail.is_some() {
        replay296::verify_cpu_group(holding271_tail::CPUS, &holding_271_tail_exclusive)?;
        ensure!(exclusive.is_disjoint(&holding_271_tail_exclusive),
            "epoch {epoch} overlaps the epoch 271 verification tail custody physical cores");
    }
    if extraction_271.is_some() {
        let cores = units::parse_cpu_list(extraction271::EXCLUSIVE)?;
        replay296::verify_cpu_group(extraction271::CPUS, &cores)?;
        ensure!(
            exclusive.is_disjoint(&cores),
            "epoch {epoch} overlaps the epoch 271 extractor's physical cores"
        );
    }
    if active_holding_271.is_some() {
        ensure!(
            exclusive.is_disjoint(&build_271_group),
            "epoch {epoch} overlaps the epoch 271 custody physical cores"
        );
    }
    if active_holding_288.is_some() || active_accounts_288.is_some() {
        ensure!(
            exclusive.is_disjoint(&holding_exclusive),
            "epoch {epoch} overlaps the epoch 288 custody physical cores"
        );
    }
    if active_stream_288.is_some() {
        replay296::verify_cpu_group(holding288::stream::CPUS, &stream_288_exclusive)?;
        ensure!(exclusive.is_disjoint(&stream_288_exclusive),
            "epoch {epoch} overlaps the epoch 288 retained-stream physical cores");
    }
    if active_verifier_226.is_some() {
        replay296::verify_cpu_group("14,16-23", &assembly_exclusive)?;
        ensure!(
            exclusive.is_disjoint(&assembly_exclusive),
            "epoch {epoch} overlaps epoch 226 verification physical cores"
        );
    }
    if active_verifier_227.is_some() {
        let (cpus, siblings) = retained_verifier.map_or(
            (verification227::CPUS, verification227::EXCLUSIVE),
            |route| (route.cpus, route.exclusive_cpus),
        );
        let online = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &online)?;
        ensure!(exclusive.is_disjoint(&online), "epoch {epoch} overlaps epoch 227 verification physical cores");
    }
    if active_overlap_212.is_some() {
        let (cpus, siblings) = if matches!(overlap_212_unit, overlap212_91635541::UNIT | overlap212_91635541::WITNESS_UNIT) {
            (overlap212_91635541::CPUS, overlap212_91635541::EXCLUSIVE)
        } else {
            (overlap212::CPUS, overlap212::EXCLUSIVE)
        };
        let cores = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 212 comparison physical cores");
    }
    if active_overlap_231.is_some() {
        let (cpus, siblings) = overlap231::cpu_group(overlap_231_unit);
        let cores = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 231 comparison physical cores");
    }
    if active_overlap_229.is_some() {
        let (cpus, siblings) = match overlap_229_unit {
            trace_overlap229::UNIT => (trace_overlap229::CPUS, trace_overlap229::EXCLUSIVE),
            trace_overlap229::token_trial::UNIT => (trace_overlap229::token_trial::CPUS, trace_overlap229::token_trial::EXCLUSIVE),
            _ => (overlap229::CPUS, overlap229::EXCLUSIVE),
        };
        let cores = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 229 comparison physical cores");
    }
    if active_overlap_230.is_some() {
        let cores = units::parse_cpu_list(overlap230_99633916::EXCLUSIVE)?;
        replay296::verify_cpu_group(overlap230_99633916::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 230 comparison physical cores");
    }
    if active_overlap_227.is_some() {
        let cores = units::parse_cpu_list(overlap227::EXCLUSIVE)?;
        replay296::verify_cpu_group(overlap227::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 227 comparison physical cores");
    }
    if active_restore_266.is_some() {
        ensure!(exclusive.is_disjoint(&units::parse_cpu_list("32-39,96-103")?),
            "epoch {epoch} overlaps the epoch 266 checkpoint's physical cores");
    }
    if active_keeper_266.is_some() {
        let cores = units::parse_cpu_list(keeper266::EXCLUSIVE)?;
        replay296::verify_cpu_group(keeper266::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps the epoch 266 keeper");
    }
    if active_archive_restore_266.is_some() {
        let cores = units::parse_cpu_list(restore266::ARCHIVE_EXCLUSIVE)?;
        replay296::verify_cpu_group(restore266::ARCHIVE_CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps the epoch 266 archive restore");
    }
    if active_prefix_296.is_some() || active_prefix_restore_296.is_some() {
        let cores = units::parse_cpu_list(holding296_prefix_poh::EXCLUSIVE)?;
        replay296::verify_cpu_group(holding296_prefix_poh::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps the epoch 296 prefix holder");
    }
    if active_prefix_selection_296.is_some() {
        let cores = units::parse_cpu_list(holding296_prefix_selection::EXCLUSIVE)?;
        replay296::verify_cpu_group(holding296_prefix_selection::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps the epoch 296 prefix selector");
    }
    let active_post_replay_296 = active_assembly_296.as_ref()
        .map(|assembly| &assembly.owner).or(active_verifier_296.as_ref())
        .or(active_publication_296.as_ref());
    let assembly_296_cores = active_post_replay_296.map(|_| -> Result<_> {
        let (cpus, siblings) = if resume_296 {
            (publication296::RESUME_CPUS, publication296::RESUME_EXCLUSIVE)
        } else {
            (assembly296::CPUS, assembly296::EXCLUSIVE)
        };
        let cores = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps an epoch 296 assembly, verification or delivery owner");
        ensure!(!live_replays.contains_key(&296), "epoch 296 replay overlaps assembly, verification or delivery");
        Ok(cores)
    }).transpose()?;
    if active_bootstrap_296.is_some() {
        let cores = units::parse_cpu_list(bootstrap296::EXCLUSIVE)?;
        replay296::verify_cpu_group(bootstrap296::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 296 bootstrap intake");
    }
    if active_verifier_266.is_some() {
        let cores = units::parse_cpu_list(poh266_115114663::EXCLUSIVE)?;
        replay296::verify_cpu_group(poh266_115114663::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores) && active_overlap_266.is_none()
            && !live_replays.contains_key(&266),
            "epoch {epoch} overlaps the retained epoch 266 PoH verifier");
    }
    if active_overlap_266.is_some() {
        let (cpus, cores) = match overlap_266_unit {
            window266_next::RETAINED_OVERLAP_UNIT => (window266_next::RETAINED_OVERLAP_CPUS,
                units::parse_cpu_list(window266_next::RETAINED_OVERLAP_EXCLUSIVE)?),
            overlap266_115114663::UNIT => {
                ensure!(!live_replays.contains_key(&266), "epoch 266 replay overlaps its retained comparison");
                (overlap266_115114663::CPUS, units::parse_cpu_list(overlap266_115114663::EXCLUSIVE)?)
            }
            _ => (window266_next::OVERLAP_CPU, bridge_overlap_group.clone()),
        };
        replay296::verify_cpu_group(cpus, &cores)?;
        ensure!(exclusive.is_disjoint(&cores),
            "epoch {epoch} overlaps the epoch 266 comparison physical cores");
    }
    for interval in &active_interval_141 {
        interval.require_disjoint(exclusive)?;
        recorded.insert(
            interval.unit.to_owned(),
            (interval.owner.clone(), interval.memory, interval.ticks),
        );
    }
    for (delivery_epoch, (_, owner, memory, ticks)) in &active_deliveries {
        let unit = text(owner, "Id")?;
        require_disjoint_cpus(epoch, exclusive, unit, owner)?;
        if *delivery_epoch == 226 {
            let delivery_cores = units::parse_cpu_list(delivery226::EXCLUSIVE)?;
            replay296::verify_cpu_group(delivery226::CPU, &delivery_cores)?;
            ensure!(
                exclusive.is_disjoint(&delivery_cores),
                "epoch {epoch} overlaps epoch 226 upload physical cores"
            );
        }
        if *delivery_epoch == 260 {
            replay296::verify_cpu_group(delivery260::CPUS, &delivery_260_exclusive)?;
            ensure!(
                exclusive.is_disjoint(&delivery_260_exclusive),
                "epoch {epoch} overlaps epoch 260 upload physical cores"
            );
        }
        if *delivery_epoch == 262 {
            replay296::verify_cpu_group(delivery262::CPUS, &delivery_262_exclusive)?;
            ensure!(
                exclusive.is_disjoint(&delivery_262_exclusive),
                "epoch {epoch} overlaps epoch 262 upload physical cores"
            );
        }
        if *delivery_epoch == 263 {
            replay296::verify_cpu_group(delivery263::CPUS, &delivery_263_exclusive)?;
            ensure!(exclusive.is_disjoint(&delivery_263_exclusive),
                "epoch {epoch} overlaps epoch 263 upload physical cores");
        }
        if *delivery_epoch == 271 {
            replay296::verify_cpu_group(delivery271::CPUS, &delivery_271_exclusive)?;
            ensure!(exclusive.is_disjoint(&delivery_271_exclusive),
                "epoch {epoch} overlaps epoch 271 upload physical cores");
        }
        if *delivery_epoch == 258 {
            replay296::verify_cpu_group(delivery258::CPUS, &delivery_258_exclusive)?;
            ensure!(
                exclusive.is_disjoint(&delivery_258_exclusive),
                "epoch {epoch} overlaps epoch 258 upload physical cores"
            );
        }
        recorded.insert(unit.to_owned(), (owner.clone(), *memory, *ticks));
    }
    let bridge_windows = [
        FIRST_7871_230.unit, SUCCESSOR_REPLAY_230.unit, V1627_230.unit, ADJACENT_230.unit,
        NEXT_V1627_230.unit, RETRY_NEXT_V1627_230.unit,
    ];
    if let Some(owner) = &disk_230_controller
        && !disk_230_candidate
    {
        let cores = units::parse_cpu_list("63,127")?;
        replay296::verify_cpu_group(disk230::CONTROLLER_CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores) && owner["AllowedCPUs"] == disk230::CONTROLLER_CPUS,
            "epoch {epoch} overlaps the epoch 230 disk controller");
    }
    for (route, _, _, _) in demotion229_controllers.iter()
        .filter(|(_, live, candidate, controller)| !live && !candidate && controller.is_some()) {
        let (cpus, siblings) = route.controller_cpu();
        let group = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &group)?;
        ensure!(exclusive.is_disjoint(&group), "epoch {epoch} overlaps the epoch 229 supervisor");
    }
    for (route, _, _, _) in checkpoint_227_controllers.iter()
        .filter(|(_, live, candidate, controller)| !live && !candidate && controller.is_some()) {
        let (cpus, siblings) = route.controller_cpu();
        let group = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpus, &group)?;
        ensure!(exclusive.is_disjoint(&group), "epoch {epoch} overlaps the checkpoint 227 supervisor");
    }
    for replay in live_replays.values() {
        require_disjoint_cpus(epoch, exclusive, replay.unit, &replay.owner)?;
        if let Some(route) = checkpoint227::by_unit(replay.unit) {
            let (placement, siblings) = route.cpu_group();
            let siblings = units::parse_cpu_list(siblings)?;
            replay296::verify_cpu_group(placement, &siblings)?;
            ensure!(exclusive.is_disjoint(&siblings),
                "epoch {epoch} overlaps epoch 227 checkpoint physical cores");
        }
        if replay.unit == split227::UNIT {
            let cores = units::parse_cpu_list(split227::EXCLUSIVE)?;
            replay296::verify_cpu_group(split227::CPUS, &cores)?;
            ensure!(exclusive.is_disjoint(&cores), "epoch {epoch} overlaps epoch 227 physical cores");
        }
        if let Some(route) = demotion229::by_unit(replay.unit) {
            let (cpus, siblings) = route.cpu_group();
            let siblings = units::parse_cpu_list(siblings)?;
            replay296::verify_cpu_group(cpus, &siblings)?;
            ensure!(exclusive.is_disjoint(&siblings),
                "epoch {epoch} overlaps epoch 229 physical cores");
        }
        if let Some(scope) = focused::first_hourly(replay.unit) {
            let group = units::parse_cpu_list(scope.exclusive)?;
            replay296::verify_cpu_group(scope.all_cpus, &group)?;
            ensure!(exclusive.is_disjoint(&group),
                "epoch {epoch} overlaps the epoch {} hourly replay physical cores", scope.replay.epoch);
        }
        if focused::by_unit(replay.unit).is_some_and(focused::Focused::is_hourly_231) {
            let (cpus, group) = if replay.unit == RETAINED_99941839_231.unit {
                (focused::RETAINED_99941839_231_WATCHER.all_cpus, &retained_99941839_group)
            } else if replay.unit == RETAINED_99958116_231.unit {
                (focused::RETAINED_99958116_231_WATCHER.all_cpus, &retained_99958116_group)
            } else if replay.unit == RETAINED_99958116_RETRY_231.unit {
                (focused::RETAINED_99958116_RETRY_231_WATCHER.all_cpus, &retained_99958116_group)
            } else if replay.unit == RETAINED_99950049_231.unit {
                (focused::RETAINED_99950049_231_WATCHER.all_cpus, &retained_99950049_group)
            } else if [RETAINED_99896114_231.unit, RETAINED_99904088_231.unit, RETAINED_99911642_231.unit, RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit, DIRECT_99926737_231.unit, RETAINED_99934488_231.unit, RETAINED_99941839_231.unit, RETAINED_99950049_231.unit, RETAINED_99958116_231.unit,RETAINED_99958116_RETRY_231.unit].contains(&replay.unit) {
                (RETAINED_99896114_231_CPUS, &extension_231_group)
            } else if [RETAINED_99888826_231.unit, RETAINED_99888826_RETRY_231.unit].contains(&replay.unit) {
                (RETAINED_99888826_231_CPUS, &retained_231_group)
            } else {
                (HOURLY_231_ALL_CPUS, &hourly_231_group)
            };
            replay296::verify_cpu_group(cpus, group)?;
            ensure!(exclusive.is_disjoint(group),
                "epoch {epoch} overlaps the epoch 231 hourly replay's physical cores");
        }
        if [FOLLOWING_REPLAY_230.unit, FOLLOWING_99532078_230.unit, FOLLOWING_99540161_230.unit, FOLLOWING_99547701_230.unit, FOLLOWING_99556007_230.unit].contains(&replay.unit) {
            replay296::verify_cpu_group(FOLLOWING_REPLAY_230.cpus, &following_replay_group)?;
            ensure!(
                exclusive.is_disjoint(&following_replay_group),
                "epoch {epoch} overlaps the active epoch 230 following replay physical cores"
            );
        }
        if [NEXT_HOURLY_266.unit, WINDOW_114961313.unit, WINDOW_114966869.unit, WINDOW_114971743.unit, WINDOW_114977106.unit, WINDOW_114982600.unit, WINDOW_114988960.unit, WINDOW_114995346.unit].contains(&replay.unit) {
            replay296::verify_cpu_group(NEXT_HOURLY_266.cpus, &next_hourly_266_exclusive)?;
            ensure!(
                exclusive.is_disjoint(&next_hourly_266_exclusive),
                "epoch {epoch} overlaps the epoch 266 next hourly window's physical cores"
            );
        }
        if replay.unit == RETAINED_115114663.unit {
            replay296::verify_cpu_group(RETAINED_115114663_PLACEMENT, &retained_115114663_group)?;
            ensure!(exclusive.is_disjoint(&retained_115114663_group),
                "epoch {epoch} overlaps the active epoch 266 keeper-backed replay");
        }
        if replay.unit == ADJACENT_115069270.unit {
            replay296::verify_cpu_group(ADJACENT_115069270.cpus, &adjacent_266_group)?;
            ensure!(
                exclusive.is_disjoint(&adjacent_266_group),
                "epoch {epoch} overlaps the active adjacent epoch 266 physical cores"
            );
        }
        if [RETAINED_115075012.unit, RETAINED_115080914.unit, RETAINED_115087500.unit, RETAINED_115093827.unit, RETAINED_115100605.unit, RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&replay.unit) {
            replay296::verify_cpu_group(RETAINED_115075012_PLACEMENT, &retained_115075012_group)?;
            ensure!(
                exclusive.is_disjoint(&retained_115075012_group),
                "epoch {epoch} overlaps the active epoch 266 retained replay, guard or watcher physical cores"
            );
        }
        if SCOPES.iter().any(|spec| spec.unit == replay.unit && spec.uses_retained_bootstrap_266()) {
            replay296::verify_cpu_group(BRIDGE_115002263.cpus, &next_window_266_group)?;
            ensure!(
                exclusive.is_disjoint(&next_window_266_group),
                "epoch {epoch} overlaps the active epoch 266 bridge physical cores"
            );
        }
        if [OVERLAP_266.unit, PREDECESSOR_266.unit, WINDOW_266.unit, SUCCESSOR_WINDOW_266.unit, FOLLOWING_WINDOW_266.unit, FOLLOWING_WINDOW_266_RETRY.unit]
            .contains(&replay.unit)
        {
            replay296::verify_cpu_group("30,32-39", &overlap_exclusive)?;
            ensure!(
                exclusive.is_disjoint(&overlap_exclusive),
                "epoch {epoch} overlaps the epoch 266 diagnostic's physical cores"
            );
        }
        if bridge_windows.contains(&replay.unit) {
            replay296::verify_cpu_group(V1627_230.cpus, &bridge_group)?;
            ensure!(exclusive.is_disjoint(&bridge_group), "epoch {epoch} overlaps the running epoch 230 physical cores");
        }
        if replay.unit == replay296::UNIT {
            ensure!(
                selected.is_disjoint(&replay296::placement()?.exclusive_cpus),
                "epoch {epoch} CPUs overlap the running epoch 296 physical cores"
            );
        }
        if capitalization271::SCOPES.iter().any(|scope| scope.unit == replay.unit) {
            ensure!(
                exclusive.is_disjoint(&capitalization271::exclusive()?),
                "epoch {epoch} overlaps the epoch 271 diagnostic physical cores"
            );
        }
        if replay.unit == assembly226::UNIT {
            replay296::verify_cpu_group("14,16-23", &assembly_exclusive)?;
            ensure!(
                exclusive.is_disjoint(&assembly_exclusive),
                "epoch {epoch} overlaps epoch 226 assembly physical cores"
            );
        }
        recorded.insert(
            replay.unit.to_owned(),
            (replay.owner.clone(), replay.memory, replay.ticks),
        );
    }
    let mut guards = BTreeMap::new();
    for (guard_epoch, guard) in KNOWN_GUARDS {
        if guard_epoch == 226 && extraction_drain.is_some() {
            if let Some(replay) = live_replays.get(&226) {
                let guard = if replay.unit == assembly226::UNIT {
                    assembly226::GUARD
                } else {
                    suffix226::GUARD
                };
                guards.insert(
                    226,
                    guard_binding(
                        n,
                        226,
                        guard,
                        &replay.guard_booking,
                        &replay.owner,
                        device,
                    )?,
                );
            }
            continue;
        }
        let focused = SCOPES.into_iter().find(|spec| {
            live_replays
                .get(&guard_epoch)
                .is_some_and(|row| row.unit == spec.unit)
        });
        if (guard_epoch == 230 && closed_230.is_some() && focused.is_none())
            || (guard_epoch == 252 && closed_replay252.is_some())
            || (guard_epoch == 261 && closed_replay.is_some())
            || (guard_epoch == 288 && closed_288.is_some())
        {
            continue;
        }
        let (owner, guard_booking) = if let Some(replay) = live_replays.get(&guard_epoch) {
            (&replay.owner, &replay.guard_booking)
        } else {
            if matches!(guard_epoch, 258 | 260 | 266)
                || REGISTERED_REPLAYS
                    .iter()
                    .any(|spec| spec.epoch == guard_epoch)
            {
                continue;
            }
            let unit = text(roster[&guard_epoch], "Id")?;
            (
                &recorded[unit].0,
                &booking["guard_growth"][guard_epoch.to_string()],
            )
        };
        let guard = if live_replays
            .get(&guard_epoch)
            .is_some_and(|row| row.unit == replay296::UNIT)
        {
            replay296::GUARD
        } else {
            focused.map_or(guard, |spec| spec.guard)
        };
        guards.insert(
            guard_epoch,
            guard_binding(n, guard_epoch, guard, guard_booking, owner, device)?,
        );
    }
    if let Some(replay) = live_replays.get(&271) {
        let scope = capitalization271::SCOPES.iter().find(|scope| scope.unit == replay.unit)
            .context("unknown epoch 271 diagnostic guard")?;
        guards.insert(271, guard_binding(
            n, 271, scope.guard, &replay.guard_booking, &replay.owner, device,
        )?);
    }
    if let Some(replay) = live_replays.get(&227) {
        let guard = checkpoint227::by_unit(replay.unit).map_or(split227::GUARD, |route| route.guard);
        guards.insert(227, guard_binding(n, 227, guard, &replay.guard_booking, &replay.owner, device)?);
    }
    if let Some(replay) = live_replays.get(&229) {
        if let Some(guard) = demotion229::distinct_guard(replay.unit)? {
            guards.insert(229, guard_binding(n, 229, guard,
                &replay.guard_booking, &replay.owner, device)?);
        }
    }
    for (epoch, replay) in &live_replays {
        if let Some(scope) = focused::first_hourly(replay.unit) {
            guards.insert(*epoch, guard_binding(
                n, *epoch, scope.replay.guard, &replay.guard_booking, &replay.owner, device,
            )?);
        }
    }
    if let Some(replay) = live_replays.get(&231) {
        guards.insert(231, guard_binding(
            n, 231, focused::by_unit(replay.unit).context("missing epoch 231 scope")?.guard,
            &replay.guard_booking, &replay.owner, device,
        )?);
    }
    if let Some(group) = &first_hourly_quote_group {
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let limits = n.show_fields(unit, "AllowedCPUs")?;
            let assigned = units::parse_cpu_list(text(&limits, "AllowedCPUs")?)?;
            ensure!(
                !assigned.is_empty() && group.is_disjoint(&assigned),
                "first-hourly replay overlaps the incumbent guard {unit}"
            );
        }
    }
    for bank in &frozen_banks {
        ensure!(guards.insert(bank.route.epoch, bank.guard.clone()).is_none(), "duplicate epoch guard during frozen Bank");
    }
    let allocation = allocation::measure(n, &guards, device)?;
    if let Some(diagnostic) = live_replays
        .get(&230)
        .filter(|row| row.unit == vote_boundary::UNIT)
    {
        guards.insert(230, vote_boundary::guard(n, diagnostic, device)?);
    }
    if let (Some(cores), Some(post_replay)) = (&assembly_296_cores, active_post_replay_296) {
        for (unit, (owner, _, _)) in &recorded {
            if unit != text(&post_replay.owner, "Id")? {
                require_disjoint_cpus(296, cores, unit, owner)?;
            }
        }
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let owner = n.show_fields(unit, "AllowedCPUs")?;
            require_disjoint_cpus(296, cores, unit, &owner)?;
        }
    }
    if active_publication_256.is_some() {
        let cores = units::parse_cpu_list(publication256::EXCLUSIVE)?;
        replay296::verify_cpu_group(publication256::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "candidate overlaps epoch 256 delivery");
        for (unit, (owner, _, _)) in &recorded {
            if unit != publication256::UNIT {
                require_disjoint_cpus(256, &cores, unit, owner)?;
            }
        }
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let owner = n.show_fields(unit, "AllowedCPUs")?;
            require_disjoint_cpus(256, &cores, unit, &owner)?;
        }
    }
    if active_publication_256_recovery.is_some() {
        let cores = units::parse_cpu_list(publication256_recovery_v1::EXCLUSIVE)?;
        replay296::verify_cpu_group(publication256_recovery_v1::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "candidate overlaps epoch 256 delivery");
        for (unit, (owner, _, _)) in &recorded {
            if unit != publication256_recovery_v1::UNIT {
                require_disjoint_cpus(256, &cores, unit, owner)?;
            }
        }
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let owner = n.show_fields(unit, "AllowedCPUs")?;
            require_disjoint_cpus(256, &cores, unit, &owner)?;
        }
    }
    if active_publication_253.is_some() {
        let cores = units::parse_cpu_list(publication253::EXCLUSIVE)?;
        replay296::verify_cpu_group(publication253::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "candidate overlaps epoch 253 delivery");
        for (unit, (owner, _, _)) in &recorded {
            if unit != publication253::UNIT {
                require_disjoint_cpus(253, &cores, unit, owner)?;
            }
        }
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let owner = n.show_fields(unit, "AllowedCPUs")?;
            require_disjoint_cpus(253, &cores, unit, &owner)?;
        }
    }
    if active_publication_253_staged.is_some() {
        let cores = units::parse_cpu_list(publication253_staged_v3::EXCLUSIVE)?;
        replay296::verify_cpu_group(publication253_staged_v3::CPUS, &cores)?;
        ensure!(exclusive.is_disjoint(&cores), "candidate overlaps epoch 253 delivery");
        for (unit, (owner, _, _)) in &recorded {
            if unit != publication253_staged_v3::UNIT {
                require_disjoint_cpus(253, &cores, unit, owner)?;
            }
        }
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let owner = n.show_fields(unit, "AllowedCPUs")?;
            require_disjoint_cpus(253, &cores, unit, &owner)?;
        }
    }
    if let Some((singleton_epoch, _, cores)) = &singleton_placement {
        for guard in guards.values() {
            let unit = text(guard, "unit")?;
            let actual = n.show_fields(unit, "AllowedCPUs")?;
            require_disjoint_cpus(*singleton_epoch, cores, unit, &actual)?;
        }
    }
    let live_guard_floor = guards.iter().filter(|(epoch, _)| !frozen_banks.iter().any(|bank| bank.route.epoch == **epoch)).map(|(_, guard)| guard).try_fold(0, |floor, guard| {
        Ok::<_, anyhow::Error>(floor.max(num(guard, "minimum_free_bytes")?))
    })?;
    // Keep the floor required by the legacy 227 executable only when quoting
    // that exact candidate. It owns no capacity in a general fleet census.
    let disk_floor = match &quote {
        Some(Quote::Split227(_)) => live_guard_floor.max(checkpoint227::MINIMUM_FREE),
        Some(Quote::Checkpoint227(route, _)) if !route.uses_live_floor() => {
            live_guard_floor.max(checkpoint227::MINIMUM_FREE)
        }
        Some(Quote::Focused(spec, _)) if spec.unit == RETAINED_115114663.unit => live_guard_floor.max(1),
        _ => live_guard_floor,
    };
    for (unit, (owner, memory, start_ticks)) in &mut recorded {
        let after = n.show_fields(unit, OWNER_FIELDS)?;
        live::same_owner(owner, &after)?;
        ensure!(
            owner["MemoryMax"] == after["MemoryMax"]
                && owner["AllowedCPUs"] == after["AllowedCPUs"]
                && *start_ticks == process_ticks(text(&after, "MainPID")?.parse()?)?,
            "owner cap, CPUs or process changed for {unit}"
        );
        *memory = (*memory).min(live::finite_owner(
            &after,
            unit,
            text(owner, "InvocationID")?,
            text(owner, "MemoryMax")?.parse()?,
        )?);
    }
    ensure!(
        listed_owners(n)? == before && latest_completion()? == completion,
        "Foundation cohort changed during roster binding"
    );
    if let Some(reference) = &closed_audit {
        ensure!(
            &withdrawn_audit(n, &booking)? == reference,
            "Foundation range handoff changed"
        );
    }
    if closed_replay.is_some() {
        ensure!(
            terminal_replay_261(n, &booking)? == closed_replay,
            "epoch 261 terminal changed during roster binding"
        );
    }
    if let Some(closed) = &closed_replay260 {
        ensure!(
            &delivery260::closed(n)? == closed,
            "epoch 260 terminal handoff changed during fit"
        );
    }
    if closed_replay262.is_some() {
        ensure!(
            delivery262::closed(n)? == closed_replay262,
            "epoch 262 terminal changed during roster binding"
        );
    }
    for (scope, row, proof) in &closed_cohorts {
        ensure!(
            scope.closed(n, Some(row))? == *proof,
            "epoch {} terminal changed during roster binding", scope.registration.epoch
        );
    }
    if let Some(closed) = &closed_delivery258 {
        ensure!(&delivery258::input(n)? == closed, "epoch 258 delivery handoff changed during fit");
    }
    if closed_230.is_some() {
        ensure!(
            terminal_replay_230(n, &booking)? == closed_230,
            "epoch 230 terminal changed during roster binding"
        );
    }
    if let Some(expected) = &closed_288 {
        ensure!(
            physical_stop_288(n, &booking)?.as_ref() == Some(expected),
            "epoch 288 stop changed during roster binding"
        );
    }
    for (scope, row, proof) in &closed_hourlies {
        ensure!(focused::first_hourly_drained(n, scope, row)? == *proof,
            "epoch {} terminal changed during roster binding", scope.replay.epoch);
    }
    if let Some((row, proof)) = &closed_v1627_230 {
        ensure!(
            focused::v1627_230_drained(n, row)?.as_ref() == Some(proof),
            "epoch 230 v1.6.27 terminal changed during roster binding"
        );
    }
    for (row, proof) in [&closed_retry_next_v1627_230, &closed_successor_230, &closed_following_230]
        .into_iter()
        .flatten()
    {
        ensure!(
            focused::window_230_drained(n, row)?.as_ref() == Some(proof),
            "epoch 230 window terminal changed during roster binding"
        );
    }
    if let Some((row, proof)) = &closed_adjacent_230 {
        ensure!(
            focused::adjacent_230_drained(n, row)?.as_ref() == Some(proof),
            "epoch 230 adjacent terminal changed during roster binding"
        );
    }
    if let Some((row, proof)) = &closed_overlap_266 {
        ensure!(
            focused::overlap_266_drained(n, row)?.as_ref() == Some(proof),
            "epoch 266 terminal changed during roster binding"
        );
    }
    if let Some((row, proof)) = &closed_predecessor_266 {
        ensure!(
            focused::predecessor_266_drained(n, row)?.as_ref() == Some(proof),
            "epoch 266 predecessor terminal changed during roster binding"
        );
    }
    if let Some((spec, row, proof)) = &closed_window_266 {
        ensure!(
            focused::window_266_drained(n, spec, Some(row))?.as_ref() == Some(proof),
            "epoch 266 checkpoint window terminal changed during roster binding"
        );
    }
    if let Some((row, proof)) = &closed_window_231 {
        ensure!(&overlap231::drained_sample(n, row)? == proof,
            "epoch 231 checkpoint terminal changed during roster binding");
    }
    if let Some((row, proof)) = &closed_codec_window_296 {
        ensure!(&focused::codec_window_296_drained_sample(n, row)? == proof,
            "epoch 296 codec terminal changed during roster binding");
    }
    if let Some(proof) = &extraction_drain {
        terminal_extract_226(n, &booking, proof)?;
    }
    if first_7871_candidate || successor_230_replay {
        focused::second_hourly_drained(n)?;
    }
    if let Some(expected) = &checkpoint_predecessor {
        ensure!(&focused::first_7871_drained(n)? == expected, "epoch 230 predecessor changed");
    }
    if let Some(expected) = &failed_predecessor {
        ensure!(&focused::next_v1627_failed_start_drained(n)? == expected, "epoch 230 failed-start evidence changed");
    }
    if let Some(expected) = &next_predecessor {
        ensure!(&focused::next_v1627_predecessor(n)? == expected, "epoch 230 v1.6.27 predecessor changed");
    }
    if let Some(Quote::Replay296(full)) = &quote {
        let checkpoint = full.checkpoint.sealed()?;
        focused::feature_296_drained(n, text(&checkpoint, "invocation_id")?)?;
    }
    for guard in guards.values() {
        let timer = n.show_fields(text(guard, "timer")?, "ActiveState,InvocationID,Unit")?;
        ensure!(
            timer["ActiveState"] == "active"
                && timer["InvocationID"] == guard["timer_invocation_id"]
                && timer["Unit"] == guard["unit"],
            "Foundation guard timer changed during roster binding"
        );
    }
    ensure!(disk230::active_controller(n)? == disk_230_controller,
        "epoch 230 disk controller changed during roster measurement");
    for (route, _, _, controller) in &demotion229_controllers {
        ensure!(demotion229::active_controller(n, route)? == *controller,
            "epoch 229 supervisor changed during the roster fit");
    }
    for (route, _, _, controller) in &checkpoint_227_controllers {
        ensure!(
            checkpoint227::active_controller(n, route)? == *controller,
            "epoch 227 checkpoint supervisor changed during the roster fit"
        );
    }
    if let (Some(controller), Some(prior)) = (&controller, &controller_owner) {
        live::same_owner(prior, &controller.check(n, launch_fit_263, extraction_event)?)?;
    }
    if let Some((prior, start)) = &held {
        let (after, new_start) = held_owner(n, launch_fit_263)?;
        live::same_owner(prior, &after)?;
        ensure!(*start == new_start, "held process was replaced");
    }
    let resources_after = live::resources_at(Path::new(FILESYSTEM))?;
    ensure!(
        resources_before.0 == resources_after.0
            && if restore_263 {
                mount == restore263::scratch(launch_fit_263, device)?
            } else if quote.is_some() {
                fs::metadata("/home/ubuntu/.jetstreamer-private")?.dev() == device
            } else {
                mount == pristine(device)?
            },
        "epoch {epoch} resources or scratch mount changed"
    );
    let delivery_ref = Bound::new(DELIVERY_BOOKING.0, DELIVERY_BOOKING.1);
    let delivery = delivery_ref.sealed()?;
    let historical_non_guard = historical_non_guard_disk(&booking, "full_protection_bytes")?;
    let initial_booking = Bound::new(INITIAL_DELIVERY_257_BOOKING.0, INITIAL_DELIVERY_257_BOOKING.1);
    let initial = initial_booking.sealed()?;
    let (tail_230_residue, delivery_257_receipts) = inherited_disk_parts(&booking, &initial, &delivery)?;
    let closed_tail_230 = quote.is_some().then(|| final_tail_230_closed(n, &initial)).transpose()?;
    // Current filesystem availability already reflects retained archives and
    // receipts. Their legacy bookings are audit evidence, not future writes.
    let growth = allocation["roots"]
        .as_object()
        .context("allocation roots")?
        .values()
        .try_fold(0, |sum, row| {
            capacity::add(sum, num(row, "remaining_upper_bound_bytes")?)
        })?;
    let delivery_226_disk = active_deliveries.get(&226).map_or(0, |_| delivery226::RECEIPTS);
    let delivery_252_disk = active_deliveries.get(&252).map_or(0, |_| UPLOAD_261_DISK);
    let delivery_258_disk = active_deliveries.get(&258).map_or(0, |_| delivery258::RECEIPTS);
    let delivery_260_disk = active_deliveries.get(&260).map_or(0, |_| delivery260::RECEIPTS);
    let delivery_261_disk = active_deliveries.get(&261).map_or(0, |_| UPLOAD_261_DISK);
    let delivery_256_disk = capacity::add(
        active_publication_256.as_ref().map_or(0, |_| publication256::EVIDENCE),
        active_publication_256_recovery.as_ref().map_or(0, |_| publication256_recovery_v1::EVIDENCE))?;
    let delivery_253_disk = capacity::add(
        active_publication_253.as_ref().map_or(0, |_| publication253::EVIDENCE),
        active_publication_253_staged.as_ref().map_or(0, |_| publication253_staged_v3::EVIDENCE))?;
    let delivery_262_disk = active_deliveries.get(&262).map_or(0, |_| delivery262::RECEIPTS);
    let delivery_263_disk = active_deliveries.get(&263).map_or(0, |_| delivery263::RECEIPTS);
    let delivery_271_disk = active_deliveries.get(&271).map_or(0, |_| delivery271::RECEIPTS);
    let terminal_disk = terminal_control_scopes()
        .filter(|scope| {
            hourly_controls.contains_key(scope.terminal_unit)
                && !live_replays.get(&scope.replay.epoch).is_some_and(|replay| replay.unit == scope.replay.unit)
        })
        .try_fold(0, |total, scope| capacity::add(total, scope.replay.receipt_disk))?;
    let replay_disk = live_replays.values().try_fold(terminal_disk, |total, replay| {
        capacity::add(total, replay.receipt_disk)
    })?;
    let (assembly_296_disk, assembly_296_output) = active_assembly_296
        .as_ref().map_or(Ok((0, None)), |assembly| assembly.reserve(&allocation["roots"]))?;
    let holding_296_disk = capacity::add(
        active_holding_296.as_ref().map_or(0, |_| holding_296_reserve),
        capacity::add(
            active_prefix_296.as_ref().or(active_prefix_restore_296.as_ref()).map_or(0, |_| holding296_prefix_poh::DISK),
            capacity::add(
                active_prefix_selection_296.as_ref().map_or(0, |_| holding296_prefix_selection::DISK),
                capacity::add(
                    capacity::add(assembly_296_disk, active_verifier_296.as_ref().map_or(0, |_| verification296::EVIDENCE))?,
                    active_publication_296.as_ref().map_or(0, |_| publication296::EVIDENCE),
                )?,
            )?,
        )?,
    )?;
    // Keep the complete phase reserve through the ciphertext-to-readback
    // turnover. The staging inode disappears before readback grows its own.
    let holding_226_disk = active_holding_226.as_ref().map_or(0, |_| holding226::DISK);
    let holding_260_disk = active_holding_260.as_ref().map_or(0, |_| holding260::DISK);
    let holding_227_disk = active_holding_227.as_ref().map_or(0, |_| holding227::DISK);
    let holding_266_disk = active_holding_266.as_ref().map_or(0, |_| holding266::DISK);
    let holding_271_disk = active_holding_271.as_ref().map_or(0, |_| CUSTODY_271_DISK);
    let holding_271_tail_disk = active_holding_271_tail.as_ref().map_or(0, |_| holding271_tail::DISK);
    let (extraction_271_disk, extraction_271_output) = extraction_271.as_ref()
        .map_or(Ok((0, None)), |(_, output)| output.reserve(&allocation["roots"]))?;
    let holding_288_disk = capacity::add(
        active_holding_288.as_ref().or(active_accounts_288.as_ref()).map_or(0, |_| holding288::RECEIPT_BYTES),
        active_stream_288.as_ref().map_or(0, |_| holding288::stream::DISK),
    )?;
    let verification_226_disk = active_verifier_226.as_ref().map_or(0, |_| assembly226::RECEIPTS);
    let verification_227_disk = active_verifier_227.as_ref().map_or(0, |_| verify_227_disk);
    let overlap_227_disk = active_overlap_227.as_ref().map_or(0, |_| {
        if overlap_227_unit == overlap227::UNIT {
            overlap227::DISK
        } else {
            overlap227::NEXT_DISK
        }
    });
    let overlap_212_disk = active_overlap_212.as_ref().map_or(0, |_| overlap212::DISK);
    let verification_229_disk = active_overlap_229.as_ref().map_or(0, |_| {
        if matches!(overlap_229_unit, trace_overlap229::UNIT | trace_overlap229::token_trial::UNIT) {
            trace_overlap229::DISK
        } else {
            overlap229::DISK
        }
    });
    let overlap_230_disk = active_overlap_230.as_ref().map_or(0, |_| overlap230_99633916::DISK);
    let verification_231_disk = active_overlap_231.as_ref().map_or(0, |_| overlap231::disk(overlap_231_unit));
    let archive_restore_266_disk = active_archive_restore_266.as_ref().map_or(0, |_| restore266::ARCHIVE_DISK);
    let archive_restore_266_allocation = archive_restore_266_output.as_ref().and_then(|output| {
        output.recheck(&allocation["roots"], restore266::ARCHIVE_BYTES.next_multiple_of(4096)).ok()
    });
    let archive_restore_266_allocated = archive_restore_266_allocation.as_ref()
        .map_or(Ok(0), |proof| num(proof, "allocated_data_bytes"))?;
    // Extents retained across the resource samples already reduce filesystem
    // availability. Keep the remaining file growth and the full evidence cap.
    let archive_restore_266_remaining = archive_restore_266_disk
        - archive_restore_266_allocated.min(restore266::ARCHIVE_BYTES);
    let bootstrap_296_disk = active_bootstrap_296.as_ref().map_or(0, |_| bootstrap296::DISK);
    let restore_266_disk = active_restore_266.as_ref().map_or(0, |_| restore266::RECEIPT_DISK);
    let keeper_266_disk = active_keeper_266.as_ref().map_or(0, |_| keeper266::DISK);
    let all_restore_266_disk = capacity::add(capacity::add(restore_266_disk, archive_restore_266_remaining)?, keeper_266_disk)?;
    let overlap_266_disk = active_overlap_266.as_ref().map_or(0, |_| match overlap_266_unit {
        window266_next::RETAINED_OVERLAP_UNIT => window266_next::RETAINED_OVERLAP_DISK,
        overlap266_115114663::UNIT => overlap266_115114663::DISK,
        _ => window266_next::OVERLAP_RECEIPTS,
    });
    let verifier_266_disk = active_verifier_266.as_ref().map_or(0, |_| poh266_115114663::DISK);
    let interval_141_disk = active_interval_141.len() as u64 * interval141::DISK;
    let shares_suffix = copy_230 || verify_230 || following_replay_230 || next_266 || tail_bootstrap_288 || tail_replay_288
        || matches!(&quote, Some(Quote::Split227(_) | Quote::Checkpoint227(..) | Quote::Demotion229(..) | Quote::Restore263(_) | Quote::Extension266Preview(_) | Quote::FullReplay(FullReplayQuote {epoch: 263, ..})))
        || matches!(&quote, Some(Quote::Focused(scope, _))
            if bridge_windows.contains(&scope.unit) || scope.epoch == 266 || scope.is_codec_window_296() || scope.is_following_230())
        || live_replays.get(&230).is_some_and(|replay| {
            [FOLLOWING_REPLAY_230.unit, FOLLOWING_99532078_230.unit, FOLLOWING_99540161_230.unit, FOLLOWING_99547701_230.unit, FOLLOWING_99556007_230.unit].contains(&replay.unit) || bridge_windows.contains(&replay.unit)
        })
        || first_hourly_quote.is_some() || FIRST_HOURLY.iter().any(|scope| live_replays.contains_key(&scope.replay.epoch))
        || hourly_231 || live_replays.contains_key(&231)
        || live_replays.contains_key(&266) || live_replays.contains_key(&227)
        || live_replays.get(&296).is_some_and(|replay| {
            focused::SCOPES.iter().any(|scope| scope.unit == replay.unit && scope.is_codec_window_296())
        });
    let suffix_quote = matches!(&quote, Some(Quote::Suffix226(_) | Quote::Suffix226Preview));
    let suffix_active = live_replays.get(&226).is_some_and(|lane| lane.unit == suffix226::UNIT);
    let census_ready_226 = matches!(&quote, Some(Quote::CensusReady226)) && !shares_suffix;
    if census_ready_226 {
        ensure!(
            ![EXTRACT_226, BROKER_226, GUARD_226].into_iter().any(|unit| before.contains(unit))
                && !live_replays.contains_key(&226)
                && !active_deliveries.contains_key(&226)
                && active_verifier_226.is_none()
                && active_holding_226.is_none()
                && suffix226::ready_pair_in_fleet(&fleet),
            "active census lacks an authenticated ready epoch 226 pair with no live 226 work"
        );
    }
    let (pending_suffix_disk, pending_suffix_memory) = if suffix226::reserve_for_overlap(shares_suffix, suffix_quote, suffix_active) {
        ensure!(before.contains(EXTRACT_226) || extraction_drain.is_some(),
            "epoch 226 extraction or exact drain is required for the protected suffix");
        suffix226::pending_reservation(n)?
    } else {
        (0, 0)
    };
    let verification_handoff_disk = verification_handoffs.values()
        .try_fold(0, |sum, (_, _, disk)| capacity::add(sum, *disk))?;
    let protected = capacity::add(
        capacity::add(
            capacity::add(capacity::add(disk_floor, verification_handoff_disk)?, frozen_banks.len() as u64 * frozen_bank::EVIDENCE)?,
            capacity::add(
                capacity::add(
                    capacity::add(capacity::add(delivery_226_disk, delivery_252_disk)?, capacity::add(capacity::add(delivery_253_disk, delivery_256_disk)?, delivery_258_disk)?)?,
                    capacity::add(capacity::add(delivery_260_disk, delivery_271_disk)?, capacity::add(delivery_261_disk, capacity::add(delivery_262_disk, delivery_263_disk)?)?)?,
                )?,
                capacity::add(
                    capacity::add(capacity::add(replay_disk, all_restore_266_disk)?,
                        capacity::add(overlap_266_disk, verifier_266_disk)?)?,
                    capacity::add(
                        capacity::add(capacity::add(holding_296_disk, bootstrap_296_disk)?, interval_141_disk)?,
                        capacity::add(
                            capacity::add(overlap_212_disk, overlap_230_disk)?,
                            capacity::add(verification_229_disk, verification_231_disk)?,
                        )?,
                    )?,
                )?,
            )?,
        )?,
        capacity::add(growth, capacity::add(
            capacity::add(capacity::add(holding_226_disk, holding_271_disk)?, capacity::add(extraction_271_disk, holding_271_tail_disk)?)?,
            capacity::add(capacity::add(holding_288_disk, capacity::add(capacity::add(verification_226_disk, verification_227_disk)?, overlap_227_disk)?)?,
                capacity::add(holding_227_disk, capacity::add(holding_260_disk, holding_266_disk)?)?)?,
        )?)?,
    )?;
    let protected = frozen_bank::protected_space(protected, &frozen_banks, &allocation)?;
    let (candidate_disk, candidate) = match &quote {
        Some(Quote::Census | Quote::CensusReady226) => (0, 0),
        Some(Quote::Verify231(scope)) => (num(scope, "disk_bytes")?, num(scope, "memory_bytes")?),
        Some(Quote::Demotion229(route, _)) => (route.disk(), route.memory()),
        Some(Quote::Checkpoint227(route, _)) => (route.disk(), route.memory()),
        Some(Quote::Split227(_)) => (
            capacity::add(split227::HOME_BYTES, split227::EXTERNAL_EVIDENCE)?,
            capacity::add(split227::PRODUCER_MEMORY, split227::GUARD_MEMORY)?,
        ),
        Some(Quote::Interval141(_)) => private_141.as_ref().context("private 141 inputs")?.resources()?,
        Some(Quote::FullReplay(quote)) => (
            capacity::add(quote.working_disk, DISK_RECEIPTS)?,
            capacity::add(
                quote.producer_memory,
                capacity::add(CONTROLLER_MEMORY, 1 << 30)?,
            )?,
        ),
        Some(Quote::Suffix226(_) | Quote::Suffix226Preview) => (
            capacity::add(SUFFIX_226_CAP, DISK_RECEIPTS)?,
            capacity::add(SUFFIX_226_CAP, capacity::add(CONTROLLER_MEMORY, 1 << 30)?)?,
        ),
        Some(Quote::Assembly226(_)) => (
            capacity::add(assembly226::CAP, assembly226::RECEIPTS)?,
            capacity::add(assembly226::MEMORY, capacity::add(CONTROLLER_MEMORY, 1 << 30)?)?,
        ),
        Some(Quote::Verify226(_)) => (assembly226::RECEIPTS, assembly226::VERIFY_MEMORY),
        Some(Quote::Verify227(_, Some(_))) => (verification227::next::DISK, verification227::next::RAM),
        Some(Quote::Verify227(_, None)) => (verification227::DISK, verification227::RAM),
        Some(Quote::Delivery226(_)) => (delivery226::RECEIPTS, delivery226::MEMORY),
        Some(Quote::Holding226(..)) => (holding226::DISK, holding226::MEMORY),
        Some(Quote::Holding288(_) | Quote::Accounts288(_)) => (holding288::RECEIPT_BYTES, holding288::MEMORY_BYTES),
        Some(Quote::Stream288(_)) => (holding288::stream::DISK, holding288::stream::MEMORY),
        Some(Quote::Delivery252) => (
            UPLOAD_261_DISK,
            capacity::add(UPLOAD_261_MEMORY, CONTROLLER_MEMORY)?,
        ),
        Some(Quote::Delivery261(_)) => (
            num(&delivery, "receipt_scratch_maximum_bytes")?,
            capacity::add(
                num(&delivery, "memory_max_bytes")?,
                capacity::add(CONTROLLER_MEMORY, num(&delivery, "guard_memory_allowance")?)?,
            )?,
        ),
        Some(Quote::Delivery260(_)) => (delivery260::RECEIPTS, delivery260::MEMORY),
        Some(Quote::Delivery262(_)) => (delivery262::RECEIPTS, delivery262::MEMORY),
        Some(Quote::Delivery263(_)) => (delivery263::RECEIPTS, delivery263::MEMORY),
        Some(Quote::Delivery271(_)) => (delivery271::RECEIPTS, delivery271::MEMORY),
        Some(Quote::Delivery258(..)) => (delivery258::RECEIPTS, delivery258::MEMORY),
        Some(Quote::NextIntake266(_)) => (
            capacity::add(NEXT_266_PAYLOAD, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::SuccessorIntake266(_)) => (
            capacity::add(SUCCESSOR_266_PAYLOAD, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::FollowingIntake266(_)) => (
            capacity::add(FOLLOWING_266_PAYLOAD, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::HourlyIntake266(spec, _)) => (
            capacity::add(spec.payload, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::NextWindow266Preview(source)) => window266_next::resources(source)?,
        Some(Quote::Extension266Preview(_)) => (
            capacity::add(EXTENSION_115008107.scratch_cap, EXTENSION_115008107.receipt_disk)?,
            capacity::add(EXTENSION_115008107.producer_memory, capacity::add(EXTENSION_115008107.control_memory(), 1 << 30)?)?,
        ),
        Some(Quote::VerifyBridge266(_) | Quote::VerifyExtension266(_) | Quote::VerifyNextExtension266(_)) => (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_MEMORY),
        Some(Quote::VerifySuccessorOverlap266(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::SUCCESSOR_OVERLAP_MEMORY),
        Some(Quote::VerifyOverlap115028054(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115028054_MEMORY),
        Some(Quote::VerifyOverlap115034707(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115034707_MEMORY),
        Some(Quote::VerifyOverlap115040225(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115040225_MEMORY),
        Some(Quote::VerifyOverlap115046201(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115046201_MEMORY),
        Some(Quote::VerifyOverlap115052244(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115052244_MEMORY),
        Some(Quote::VerifyOverlap115057217(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115057217_MEMORY),
        Some(Quote::VerifyOverlap115063169(_)) =>
            (window266_next::OVERLAP_RECEIPTS, window266_next::OVERLAP_115063169_MEMORY),
        Some(Quote::Restore263(_)) => (
            restore263::RECEIPT_DISK,
            capacity::add(
                capacity::add(restore263::PRODUCER_MEMORY, restore263::GUARD_MEMORY)?,
                CONTROLLER_MEMORY,
            )?,
        ),
        Some(Quote::Bootstrap263(_)) => (
            capacity::add(BOOTSTRAP_263_BYTES, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::TailBootstrap288(_)) => (
            capacity::add(TAIL_BOOTSTRAP_288_BYTES, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::TailReplay288(_)) => (
            tail_replay_288_disk(TAIL_REPLAY_288_TRIAL_TREE_BYTES)?,
            capacity::add(TAIL_REPLAY_288_PRODUCER_BYTES, capacity::add(CONTROLLER_MEMORY, 1 << 30)?)?,
        ),
        Some(Quote::AdjacentIntake230(_)) => (
            capacity::add(ADJACENT_230_BYTES, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::SuccessorIntake230(_)) => (
            capacity::add(SUCCESSOR_230_BYTES, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::FollowingPoh230(_) | Quote::ClosedPoh230(_)) => (FOLLOWING_230_POH_RECEIPT_BYTES, BOOTSTRAP_COPY_MEMORY),
        Some(Quote::FollowingIntake230(_)) => (
            capacity::add(FOLLOWING_230_BYTES, BOOTSTRAP_COPY_OVERHEAD)?,
            BOOTSTRAP_COPY_MEMORY,
        ),
        Some(Quote::Replay296(quote)) => {
            (quote.disk, capacity::add(quote.memory, CONTROLLER_MEMORY)?)
        }
        Some(Quote::RuntimeComparison271(..)) => (
            capitalization271::CANDIDATE_DISK,
            capitalization271::CANDIDATE_MEMORY,
        ),
        Some(Quote::VerificationTailBuild271(_)) => (BUILD_271_DISK, BUILD_271_MEMORY),
        Some(Quote::VerificationTailCustody271(_)) => (CUSTODY_271_DISK, CUSTODY_271_MEMORY),
        Some(Quote::Holding260(..)) => (holding260::DISK, holding260::MEMORY),
        Some(Quote::Holding227(route, _)) => (holding227::DISK, route.memory()),
        Some(Quote::Holding266(_)) => (holding266::DISK, holding266::MEMORY),
        Some(Quote::Holding271Tail(_)) => (holding271_tail::DISK, holding271_tail::MEMORY),
        Some(Quote::Extraction271(candidate)) => {
            let (bytes, memory) = candidate.resources()?;
            let control = controller.as_ref().filter(|c| extraction271::quote_unit(c.unit))
                .map_or(0, |_| extraction271::QUOTE_MEMORY);
            (bytes, capacity::add(memory, control)?)
        },
        Some(Quote::VerificationTailReplay271 { .. }) => (
            capacity::add(capitalization271::TAIL_REPLAY_DISK, capitalization271::TAIL_REPLAY_RECEIPTS)?,
            capitalization271::CANDIDATE_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained231_99958116::UNIT => (
            retained231_99958116::TREE + retained231_99958116::RECEIPTS_AND_SAMPLING,
            retained231_99958116::TOTAL_RAM,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained231_99958116_retry::UNIT => (
            retained231_99958116_retry::TREE + retained231_99958116_retry::RECEIPTS_AND_SAMPLING,
            retained231_99958116_retry::TOTAL_RAM,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114149276_retry::UNIT => (
            retained264_114149276_retry::TREE + retained264_114149276_retry::SAMPLING + disk230::RECEIPTS,
            retained264_114149276_retry::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114149276_startup3::UNIT => (
            retained264_114149276_startup3::TREE + retained264_114149276_startup3::SAMPLING + disk230::RECEIPTS,
            retained264_114149276_startup3::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114156709::UNIT => retained264_114156709_quote_resources(spec)?,
        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114149276::UNIT => (
            retained264_114149276::TREE + retained264_114149276::SAMPLING + disk230::RECEIPTS,
            retained264_114149276::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained264_114141852::UNIT => (
            retained264_114141852::TREE + retained264_114141852::SAMPLING + disk230::RECEIPTS,
            retained264_114141852::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == standalone264_114135306::UNIT => (
            standalone264_114135306::TREE + standalone264_114135306::SAMPLING + disk230::RECEIPTS,
            standalone264_114135306::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == standalone264_114128536::UNIT => (
            standalone264_114128536::TREE + standalone264_114128536::SAMPLING + disk230::RECEIPTS,
            standalone264_114128536::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == standalone264_114121424::UNIT => (
            standalone264_114121424::TREE + standalone264_114121424::SAMPLING + disk230::RECEIPTS,
            standalone264_114121424::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == recovered212_91642648::UNIT => (
            recovered212_91642648::TREE + recovered212_91642648::SAMPLING + disk230::RECEIPTS,
            recovered212_91642648::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91649763::UNIT => (
            retained212_91649763::TREE + retained212_91649763::SAMPLING + disk230::RECEIPTS,
            retained212_91649763::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91656907::UNIT => (
            retained212_91656907::TREE + retained212_91656907::SAMPLING + disk230::RECEIPTS,
            retained212_91656907::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91664048::UNIT => (
            retained212_91664048::TREE + retained212_91664048::SAMPLING + disk230::RECEIPTS,
            retained212_91664048::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91685157::UNIT => (
            retained212_91685157::TREE + retained212_91685157::SAMPLING + disk230::RECEIPTS,
            retained212_91685157::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91692166::UNIT => (
            retained212_91692166::TREE + retained212_91692166::SAMPLING + disk230::RECEIPTS,
            retained212_91692166::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91692166_v2::UNIT => (
            retained212_91692166_v2::TREE + retained212_91692166_v2::SAMPLING + disk230::RECEIPTS,
            retained212_91692166_v2::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91677935::UNIT => (
            retained212_91677935::TREE + retained212_91677935::SAMPLING + disk230::RECEIPTS,
            retained212_91677935::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained212_91671049::UNIT => (
            retained212_91671049::TREE + retained212_91671049::SAMPLING + disk230::RECEIPTS,
            retained212_91671049::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained230_99689371::UNIT => (
            retained230_99689371::TREE + retained230_99689371::SAMPLING + disk230::RECEIPTS,
            retained230_99689371::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained230_99689371_retry::UNIT => (
            retained230_99689371_retry::TREE + retained230_99689371_retry::SAMPLING + disk230::RECEIPTS,
            retained230_99689371_retry::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained230_99698428::UNIT => (
            retained230_99698428::TREE + retained230_99698428::SAMPLING + disk230::RECEIPTS,
            retained230_99698428::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained230_99681184::UNIT => (
            retained230_99681184::TREE + retained230_99681184::SAMPLING + disk230::RECEIPTS,
            retained230_99681184::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == stock230_99673304::UNIT => (
            stock230_99673304::TREE + stock230_99673304::SAMPLING + disk230::RECEIPTS,
            stock230_99673304::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == stock230_99665644::UNIT => (
            stock230_99665644::TREE + stock230_99665644::SAMPLING + disk230::RECEIPTS,
            stock230_99665644::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == stock230_99657573::UNIT => (
            stock230_99657573::TREE + stock230_99657573::SAMPLING + disk230::RECEIPTS,
            stock230_99657573::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == stock230_99649822::UNIT => (
            stock230_99649822::TREE + stock230_99649822::SAMPLING + disk230::RECEIPTS,
            stock230_99649822::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk230_corrected::UNIT => (
            disk230_corrected::TREE + disk230_corrected::SAMPLING + disk230::RECEIPTS,
            disk230_corrected::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk229_standalone::UNIT => (
            disk229_standalone::TREE + disk229_standalone::SAMPLING + disk230::RECEIPTS,
            disk229_standalone::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == causal229_98986209::UNIT => (
            causal229_98986209::TREE + causal229_98986209::SAMPLING + disk230::RECEIPTS,
            causal229_98986209::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == later229_98986209::UNIT => (
            later229_98986209::TREE + later229_98986209::SAMPLING + disk230::RECEIPTS,
            later229_98986209::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == third229_98986209::UNIT => (
            third229_98986209::TREE + third229_98986209::SAMPLING + disk230::RECEIPTS,
            third229_98986209::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == fourth229_98986209::UNIT => (
            fourth229_98986209::TREE + fourth229_98986209::SAMPLING + disk230::RECEIPTS,
            fourth229_98986209::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained229_98994104::UNIT => (
            retained229_98994104::TREE + retained229_98994104::SAMPLING + disk230::RECEIPTS,
            retained229_98994104::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == fifth229_98994104::UNIT => (
            fifth229_98994104::TREE + fifth229_98994104::SAMPLING + disk230::RECEIPTS,
            fifth229_98994104::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == sixth229_98994104::UNIT => (
            sixth229_98994104::TREE + sixth229_98994104::SAMPLING + disk230::RECEIPTS,
            sixth229_98994104::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained229_99001853::UNIT => (
            retained229_99001853::TREE + retained229_99001853::SAMPLING + disk230::RECEIPTS,
            retained229_99001853::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained229_99001853_v5::UNIT => (
            retained229_99001853_v5::TREE + retained229_99001853_v5::SAMPLING + disk230::RECEIPTS,
            retained229_99001853_v5::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk229_trace::UNIT => (
            disk229_trace::TREE + disk229_trace::SAMPLING + disk230::RECEIPTS,
            disk229_trace::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if matches!(spec.unit, disk264_standalone::UNIT | disk264_standalone::RETRY_UNIT) => (
            spec.scratch_cap + disk264_standalone::SAMPLING + disk264_standalone::RECEIPTS,
            disk264_standalone::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk266::recorder::UNIT => (
            disk266::recorder::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == recorder266_115127248::UNIT => (
            recorder266_115127248::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == recorder266_115133733::UNIT => (
            recorder266_115133733::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115155416::UNIT => (
            retained266_115155416::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115161723::UNIT => (
            retained266_115161723::TREE + retained266_115161723::SAMPLING + disk266::RECEIPTS,
            retained266_115161723::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115167580::UNIT => (
            retained266_115167580::TREE + retained266_115167580::SAMPLING + disk266::RECEIPTS,
            retained266_115167580::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115174703::UNIT => (
            retained266_115174703::TREE + retained266_115174703::SAMPLING + disk266::RECEIPTS,
            retained266_115174703::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115150480::UNIT => (
            retained266_115150480::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == retained266_115143762::UNIT => (
            retained266_115143762::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == recorder266_115139016::UNIT => (
            recorder266_115139016::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk266::UNIT => (
            disk266::TREE + disk266::SAMPLING + disk266::RECEIPTS,
            disk266::RAM + (1 << 30) + spec.control_memory() + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk230::stock::UNIT => (
            disk230::TREE + disk230::SAMPLING + disk230::RECEIPTS,
            disk230::stock::RAM + (1 << 30) + disk230::TERMINAL_MEMORY + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if spec.unit == disk230::UNIT => (
            disk230::TREE + disk230::SAMPLING + disk230::RECEIPTS,
            disk230::PRODUCER_MEMORY + (1 << 30) + disk230::TERMINAL_MEMORY + disk230::CONTROLLER_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) if [disk264::UNIT, disk264::successor::UNIT].contains(&spec.unit) => (
            disk264::TREE + disk264::SAMPLING + disk264::RECEIPTS,
            disk264::MEMORY + (1 << 30) + spec.control_memory() + disk264::STARTUP_MEMORY,
        ),
        Some(Quote::Focused(spec, _)) => (
            capacity::add(spec.scratch_cap, spec.receipt_disk)?,
            capacity::add(
                spec.producer_memory,
                capacity::add(spec.control_memory(), 1 << 30)?,
            )?,
        ),
        None => (
            DISK_RECEIPTS,
            capacity::add(MEMORY, capacity::add(CONTROLLER_MEMORY, GUARD_MEMORY)?)?,
        ),
    };
    let required = capacity::add(protected, candidate_disk)?;
    let free = num(&allocation, "conservative_available_bytes")?
        .min(resources_before.2)
        .min(resources_after.2);
    let periodic_reserve = capacity::add(
        num(&delivery, "guard_memory_allowance")?,
        capacity::add(
            (live_replays.len() as u64) << 30,
            FIRST_HOURLY.iter()
                .filter(|scope| {
                    live_replays.get(&scope.replay.epoch).is_some_and(|replay| replay.unit == scope.replay.unit)
                        && !hourly_controls.contains_key(scope.terminal_unit)
                })
                .map(|scope| scope.replay.control_memory()).sum::<u64>()
                + u64::from(live_replays.get(&230).is_some_and(|replay| focused::first_hourly(replay.unit).is_none())) * CONTROLLER_MEMORY
                + live_replays.get(&231).and_then(|replay| focused::by_unit(replay.unit))
                    .filter(|scope| scope.unit != RETAINED_99941839_231.unit || !hourly_controls.contains_key(focused::RETAINED_99941839_231_WATCHER.terminal_unit))
                    .filter(|scope| scope.unit != RETAINED_99950049_231.unit || !hourly_controls.contains_key(focused::RETAINED_99950049_231_WATCHER.terminal_unit))
                    .filter(|scope| scope.unit != RETAINED_99958116_231.unit || !hourly_controls.contains_key(focused::RETAINED_99958116_231_WATCHER.terminal_unit))
                    .filter(|scope| scope.unit != RETAINED_99958116_RETRY_231.unit || !hourly_controls.contains_key(focused::RETAINED_99958116_RETRY_231_WATCHER.terminal_unit))
                    .map_or(0, focused::Focused::control_memory),
        )?,
    )?;
    let periodic_reserve = capacity::add(
        periodic_reserve,
        live_replays.get(&266).map_or(0, |_| {
            // The watcher is part of the control allowance. Its exact cgroup
            // cap is already included in recorded owners when it is running.
            OVERLAP_266.control_memory()
                - active_capture_266.as_ref().map_or(0, |_| capture266::MEMORY)
        }),
    )?;
    let periodic_reserve = capacity::add(periodic_reserve,
        if let Some(route) = live_replays.get(&229).and_then(|replay| demotion229::by_unit(replay.unit)) {
            route.controller_memory()
        } else {
            demotion229_controllers.iter()
                .filter(|(_, _, candidate, controller)| !candidate && controller.is_some())
                .map(|(route, _, _, _)| route.controller_memory()).sum()
        })?;
    let periodic_reserve = capacity::add(periodic_reserve,
        if checkpoint_227_controllers.iter().any(|(_, live, candidate, controller)| !candidate && (*live || controller.is_some())) {
            checkpoint227::CONTROLLER_MEMORY
        } else {
            0
        })?;
    let periodic_reserve = capacity::add(periodic_reserve,
        u64::from(disk_230_controller.is_some() && !disk_230_candidate) * disk230::CONTROLLER_MEMORY)?;
    let periodic_reserve = capacity::add(periodic_reserve, frozen_banks.len() as u64 * frozen_bank::GUARD_MEMORY)?;
    let guard_141_memory = active_interval_141.len() as u64 * interval141::GUARD_MEMORY;
    let restore_allowance = active_restore_266.as_ref().map_or(0, |_| restore266::ADDITIONAL_MEMORY);
    let guarded_memory = capacity::add(guard_141_memory, restore_allowance)?;
    let headroom = capacity::add(resources_before.0 / 10, pending_suffix_memory)?;
    let reserve = capacity::add(headroom, capacity::add(periodic_reserve, guarded_memory)?)?;
    let base_memory = capacity::add(reserve, candidate)?;
    let (hard, growth_memory) = recorded.values().try_fold(
        (base_memory, base_memory),
        |(hard, growth), (owner, current, _)| {
            let cap: u64 = text(owner, "MemoryMax")?.parse()?;
            Ok::<_, anyhow::Error>((
                capacity::add(hard, cap)?,
                capacity::add(
                    growth,
                    cap.checked_sub(*current)
                        .context("owner current exceeds cap")?,
                )?,
            ))
        },
    )?;
    let available_memory = resources_before.1.min(resources_after.1);
    let mut fit = json!({"guard_floor_bytes":disk_floor,"live_guard_floor_bytes":live_guard_floor,
        "inherited_non_guard_disk_bytes":0,
        "historical_non_guard_disk_bytes":historical_non_guard,
        "publication_workspace_disk_bytes":0,
        "closed_final_tail_230":closed_tail_230,
        "retired_final_tail_230_reservation_bytes":if closed_tail_230.is_some() { tail_230_residue } else { 0 },
        "drained_delivery_257_receipt_reservation_bytes":if closed_257.is_some() { delivery_257_receipts } else { 0 },
        "active_delivery_226_disk_bytes":delivery_226_disk,
        "active_delivery_252_disk_bytes":delivery_252_disk,"active_delivery_261_disk_bytes":delivery_261_disk,
        "active_delivery_260_disk_bytes":delivery_260_disk,
        "active_delivery_262_disk_bytes":delivery_262_disk,
        "active_delivery_263_disk_bytes":delivery_263_disk,
        "active_delivery_271_disk_bytes":delivery_271_disk,
        "active_holding_226_disk_bytes":holding_226_disk,
        "active_holding_260_disk_bytes":holding_260_disk,
        "active_holding_227_disk_bytes":holding_227_disk,
        "active_holding_266_disk_bytes":holding_266_disk,
        "active_holding_271_disk_bytes":holding_271_disk,
        "active_holding_271_tail_disk_bytes":holding_271_tail_disk,
        "active_extraction_271_disk_bytes":extraction_271_disk,
        "active_holding_296_disk_bytes":holding_296_disk,
        "active_holding_288_disk_bytes":holding_288_disk,
        "active_restore_266_receipt_bytes":restore_266_disk,
        "active_overlap_266_receipt_bytes":overlap_266_disk,
        "active_verification_266_receipt_bytes":verifier_266_disk,
        "active_overlap_212_receipt_bytes":overlap_212_disk,
        "active_verification_227_receipt_bytes":verification_227_disk,
        "active_verification_231_receipt_bytes":verification_231_disk,
        "active_restore_266_additional_memory_bytes":restore_allowance,
        "active_interval_141_disk_bytes":interval_141_disk,
        "verification_handoff_disk_bytes":verification_handoff_disk,
        "active_diagnostic_230_receipt_disk_bytes":live_replays.get(&230).map_or(0, |lane| lane.receipt_disk),
        "active_replay_262_receipt_disk_bytes":live_replays.get(&262).map_or(0, |lane| lane.receipt_disk),
        "active_replay_296_receipt_disk_bytes":live_replays.get(&296).map_or(0, |lane| lane.receipt_disk),
        "protected_226_suffix_state":if !shares_suffix && !census_ready_226 {"outside-quote"} else if suffix_quote {"candidate"}
            else if suffix_active {"live"} else if pending_suffix_disk > 0 {"pending"} else {"verified-closed"},
        "pending_suffix226_disk_bytes":0,"pending_suffix226_memory_bytes":pending_suffix_memory,
        "remaining_guard_growth_bytes":growth,"protected_existing_disk_bytes":protected,
        "candidate_disk_bytes":candidate_disk,"required_disk_bytes":required,"available_disk_bytes":free,
        "disk_shortfall_bytes":required.saturating_sub(free),"disk_margin_bytes":free.saturating_sub(required),
        "combined_host_and_periodic_memory_reserve_bytes":reserve,"candidate_total_memory_bytes":candidate,
        "required_hard_memory_bytes":hard,"host_total_memory_bytes":resources_before.0,
        "required_remaining_memory_bytes":growth_memory,"available_memory_bytes":available_memory,
        "memory_shortfall_bytes":hard.saturating_sub(resources_before.0).max(growth_memory.saturating_sub(available_memory)),
        "fits":required<=free && hard<=resources_before.0 && growth_memory<=available_memory,
        "cpus":cpus,"candidate_mount":mount,"delivery_booking":delivery_ref});
    if active_keeper_266.is_some() {
        fit["active_keeper_266_receipt_bytes"] = json!(keeper_266_disk);
    }
    if verification_229_disk > 0 {
        fit["active_verification_229_receipt_bytes"] = json!(verification_229_disk);
    }
    let on_host_owners: BTreeMap<_, _> = recorded
        .into_iter()
        .map(|(unit, (owner, memory, ticks))| {
            (
                unit,
                json!({"systemd":owner,"memory_current_bytes":memory,"process_start_ticks":ticks}),
            )
        })
        .collect();
    let private_schema = private_141.as_ref().map(interval141::Candidate::schema);
    let schema = match epoch {
        0 if census => CENSUS_SCHEMA,
        231 if verify_231_overlap => match &quote {
            Some(Quote::Verify231(scope)) => text(scope, "roster_schema")?,
            _ => unreachable!("a verification quote is present"),
        },
        141 => private_schema.as_deref().context("private 141 schema")?,
        212 | 224 | 229 | 230 | 264 | 266 | 296 if first_hourly_quote.is_some() => first_hourly_quote.unwrap().roster_schema,
        226 if matches!(&quote, Some(Quote::Holding226(..))) => holding226::SCHEMA,
        226 if matches!(&quote, Some(Quote::Assembly226(_))) => assembly226::ROSTER_SCHEMA,
        226 if matches!(&quote, Some(Quote::Verify226(_))) => assembly226::VERIFY_SCHEMA,
        226 if matches!(&quote, Some(Quote::Delivery226(_))) => delivery226::schema(staged_226_candidate),
        226 => "foundation-epoch226-suffix-roster-binding-v1",
        227 if matches!(&quote, Some(Quote::Verify227(..))) => {
            match &quote {
                Some(Quote::Verify227(_, Some(route))) => route.schema,
                _ => verification227::SCHEMA,
            }
        },
        227 if holding_227_candidate.is_some() => holding227::SCHEMA,
        227 if checkpoint_227_candidate.is_some() => checkpoint_227_candidate.unwrap().roster_schema,
        227 => split227::SCHEMA,
        229 => match &quote {
            Some(Quote::Demotion229(route, _)) => route.schema,
            _ => bail!("missing epoch 229 candidate route"),
        },
        260 if delivery_260 => delivery260::SCHEMA,
        260 if matches!(&quote, Some(Quote::Holding260(..))) => holding260::SCHEMA,
        266 if matches!(&quote, Some(Quote::Holding266(_))) => holding266::SCHEMA,
        262 if matches!(&quote, Some(Quote::Delivery262(_))) => delivery262::SCHEMA,
        258 if delivery_258 => delivery258::SCHEMA,
        288 if matches!(&quote, Some(Quote::Accounts288(_))) => holding288::ACCOUNTS_ROSTER_SCHEMA,
        288 if matches!(&quote, Some(Quote::Stream288(_))) => holding288::stream::SCHEMA,
        288 if tail_bootstrap_288 => "foundation-epoch288-tail-bootstrap-intake-roster-binding-v1",
        288 if tail_replay_288 => "foundation-epoch288-tail-replay-placement-quote-v1",
        288 => holding288::ROSTER_SCHEMA,
        230 if adjacent_230 => "foundation-epoch230-adjacent-intake-roster-binding-v1",
        230 if matches!(&quote, Some(Quote::FollowingIntake230(_))) =>
            "foundation-epoch230-following-intake-roster-binding-v1",
        230 if matches!(&quote, Some(Quote::ClosedPoh230(_))) => poh230::SCHEMA,
        230 if verify_230 => "foundation-epoch230-following-poh-roster-binding-v1",
        230 if copy_230 => "foundation-epoch230-successor-intake-roster-binding-v1",
        230 if matches!(&quote, Some(Quote::Focused(spec, _)) if spec.unit == HOURLY_230.unit) => {
            "foundation-epoch230-hourly-first-roster-binding-v1"
        }
        230 if matches!(&quote, Some(Quote::Focused(spec, _)) if spec.unit == SECOND_HOURLY_230.unit) => {
            "foundation-epoch230-hourly-second-roster-binding-v1"
        }
        230 if following_replay_230 => "foundation-epoch230-following-replay-roster-binding-v1",
        230 if successor_230_replay => "foundation-epoch230-successor-replay-roster-binding-v1",
        230 if first_7871_candidate => "foundation-epoch230-first-7871-roster-binding-v1",
        230 if adjacent_replay_candidate => "foundation-epoch230-adjacent-replay-roster-binding-v1",
        230 if v1627_candidate => "foundation-epoch230-v1627-window-roster-binding-v1",
        230 if retry_next_v1627 => "foundation-epoch230-next-v1627-retry-roster-binding-v2",
        230 if next_v1627_candidate => "foundation-epoch230-next-v1627-roster-binding-v1",
        230 => "foundation-epoch230-short-gap-roster-binding-v1",
        252 => "foundation-epoch252-delivery-roster-binding-v1",
        253 => replay253::ROSTER_SCHEMA,
        256 => replay256::ROSTER_SCHEMA,
        258 if matches!(&quote, Some(Quote::FullReplay(_))) => replay258::ROSTER_SCHEMA,
        258 => "foundation-epoch258-native-restore-roster-binding-v1",
        260 if matches!(&quote, Some(Quote::FullReplay(_))) => replay260::ROSTER_SCHEMA,
        260 => "foundation-epoch260-native-restore-roster-binding-v1",
        263 if matches!(&quote, Some(Quote::FullReplay(_))) => replay263::ROSTER_SCHEMA,
        263 if matches!(&quote, Some(Quote::Restore263(_))) => restore263::SCHEMA,
        263 if delivery_263 => delivery263::SCHEMA,
        263 => "foundation-epoch263-bootstrap-intake-roster-binding-v1",
        261 => "foundation-epoch261-delivery-roster-binding-v1",
        266 if matches!(&quote, Some(Quote::SuccessorIntake266(_))) =>
            "foundation-epoch266-successor-bootstrap-intake-roster-binding-v1",
        266 if matches!(&quote, Some(Quote::FollowingIntake266(_))) =>
            "foundation-epoch266-following-bootstrap-intake-roster-binding-v1",
        266 if matches!(&quote, Some(Quote::HourlyIntake266(..))) =>
            "foundation-epoch266-hourly-bootstrap-intake-roster-binding-v1",
        266 if next_266 => "foundation-epoch266-next-bootstrap-intake-roster-binding-v1",
        266 if matches!(&quote, Some(Quote::VerifyExtension266(_) | Quote::VerifyNextExtension266(_) | Quote::VerifySuccessorOverlap266(_) | Quote::VerifyOverlap115028054(_) | Quote::VerifyOverlap115034707(_) | Quote::VerifyOverlap115040225(_) | Quote::VerifyOverlap115046201(_) | Quote::VerifyOverlap115052244(_) | Quote::VerifyOverlap115057217(_) | Quote::VerifyOverlap115063169(_))) =>
            "foundation-epoch266-extension-overlap-roster-v1",
        266 if matches!(&quote, Some(Quote::Extension266Preview(_))) =>
            "foundation-epoch266-retained-extension-turnover-preview-v1",
        266 if verify_266_overlap => "foundation-epoch266-bridge-overlap-roster-v1",
        266 if matches!(&quote, Some(Quote::NextWindow266Preview(_))) => "foundation-epoch266-next-window-placement-preview-v1",
        266 if matches!(&quote, Some(Quote::Focused(spec, _)) if spec.is_window_266()) =>
            "foundation-epoch266-private-window-roster-binding-v1",
        266 if matches!(&quote, Some(Quote::Focused(spec, _)) if spec.unit == PREDECESSOR_266.unit) =>
            "foundation-epoch266-original-predecessor-roster-binding-v1",
        266 => "foundation-epoch266-hourly-overlap-roster-binding-v1",
        271 if matches!(&quote, Some(Quote::Extraction271(_))) => extraction271::SCHEMA,
        271 if delivery_271 => delivery271::SCHEMA,
        271 if tail_build_271 => "foundation-epoch271-verification-tail-build-roster-binding-v1",
        271 if tail_custody_271 => "foundation-epoch271-partial-custody-roster-v1",
        271 if matches!(&quote, Some(Quote::Holding271Tail(_))) => holding271_tail::SCHEMA,
        271 if matches!(&quote, Some(Quote::VerificationTailReplay271 { .. })) =>
            "foundation-epoch271-v1814-tail-replay-roster-binding-v1",
        271 => capitalization271::ROSTER_SCHEMA,
        231 if hourly_231 => "foundation-epoch231-hourly-roster-binding-v1",
        296 => "foundation-epoch296-replay-roster-binding-v1",
        _ => "foundation-epoch262-roster-binding-v1",
    };
    let mut evidence = json!({"schema":schema,"epoch":(!census).then_some(epoch),
        "recorded_unix_seconds":now()?,"fleet":fleet_ref,"observer":observer_ref,
        "completion":completion,"booking":booking_ref,"filesystem_device":device,
        "owners":on_host_owners,"periodic_guards":guards,"local_allocation":allocation,"capacity":fit,
        "controller":controller_owner,"candidate_held":held.is_some(),"admission_issued":false,
        "closed_middle_replay":closed_230,
        "closed_physical_288":closed_288,
        "closed_first_7871_replay":closed_first_7871,
        "closed_v1627_230_replay":closed_v1627_230.map(|(_, proof)| proof),
        "closed_retry_next_v1627_230_replay":closed_retry_next_v1627_230.map(|(_, proof)| proof),
        "closed_successor_230_replay":closed_successor_230.map(|(_, proof)| proof),
        "closed_following_230_replay":closed_following_230.map(|(_, proof)| proof),
        "closed_adjacent_230_replay":closed_adjacent_230.map(|(_, proof)| proof),
        "closed_overlap_266_replay":closed_overlap_266.map(|(_, proof)| proof),
        "closed_predecessor_266_replay":closed_predecessor_266.map(|(_, proof)| proof),
        "closed_window_266_replay":closed_window_266.map(|(_, _, proof)| proof),
        "closed_window_231_replay":closed_window_231.map(|(_, proof)| proof),
        "closed_extraction_226":extraction_drain,
        "active_suffix_226_registration":live_replays.get(&226).filter(|r| r.unit == suffix226::UNIT).map(|r| &r.reference),
        "active_verification_226_launch":active_verifier_226.as_ref().map(|r| &r.launch),
        "active_verification_227_launch":active_verifier_227.as_ref().map(|r| &r.launch),
        "active_verification_231_launch":active_overlap_231.as_ref().map(|r| &r.launch),
        "active_verification_266_launch":active_verifier_266.as_ref().map(|r| &r.launch),
        "active_holding_226_launch":active_holding_226.as_ref().map(|r| &r.launch),
        "active_assembly_226_registration":live_replays.get(&226).filter(|r| r.unit == assembly226::UNIT).map(|r| &r.reference),
        "accepted_suffix_226_transition":suffix_226_transition,
        "accepted_assembly_226_transition":assembly_226_transition,
        "active_diagnostic_271_registration":live_replays.get(&271).map(|replay| &replay.reference),
        "closed_diagnostics_271":closed_271,
        "active_diagnostic_230_registration":live_replays.get(&230).map(|replay| &replay.reference),
        "active_hourly_231_registration":live_replays.get(&231).map(|replay| &replay.reference),
        "active_restore_258_registration":live_replays.get(&258).filter(|r| r.unit == RESTORE_258.unit).map(|r| &r.reference),
        "active_replay_258_registration":live_replays.get(&258).filter(|r| r.unit == replay258::UNIT).map(|r| &r.reference),
        "active_restore_260_registration":live_replays.get(&260).filter(|r| r.unit == RESTORE_260.unit).map(|r| &r.reference),
        "active_replay_260_registration":live_replays.get(&260).filter(|r| r.unit == replay260::UNIT).map(|r| &r.reference),
        "active_replay_263_registration":live_replays.get(&263).filter(|r| r.unit == replay263::UNIT).map(|r| &r.reference),
        "closed_delivery_257":closed_257,
        "active_holding_296_launch":active_holding_296.as_ref().map(|holding| &holding.launch),
        "active_accounts_288_launch":active_accounts_288.as_ref().map(|row| &row.launch),
        "active_holding_288_launch":active_holding_288.as_ref().map(|holding| &holding.launch),
        "active_holding_260_launch":active_holding_260.as_ref().map(|holding| &holding.launch),
        "active_holding_271_launch":active_holding_271.as_ref().map(|holding| &holding.launch),
        "active_extraction_271_launch":extraction_271.as_ref().map(|(owner, _)| &owner.launch),
        "active_extraction_271_output_allocation":extraction_271_output,
        "active_stream_288_launch":active_stream_288.as_ref().map(|holding| &holding.launch),
        "active_restore_266_launch":active_restore_266.as_ref().map(|restore| &restore.launch),
        "active_capture_266_producer":active_capture_266.as_ref().map(|capture| &capture.launch),
        "active_overlap_266_registration":live_replays.get(&266).filter(|replay| replay.unit == OVERLAP_266.unit).map(|replay| &replay.reference),
        "active_predecessor_266_registration":live_replays.get(&266).filter(|replay| replay.unit == PREDECESSOR_266.unit).map(|replay| &replay.reference),
        "active_window_266_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_266.unit).map(|replay| &replay.reference),
        "active_successor_window_266_registration":live_replays.get(&266).filter(|replay| replay.unit == SUCCESSOR_WINDOW_266.unit).map(|replay| &replay.reference),
        "active_next_hourly_266_registration":live_replays.get(&266).filter(|replay| replay.unit == NEXT_HOURLY_266.unit).map(|replay| &replay.reference),
        "active_window_114961313_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114961313.unit).map(|replay| &replay.reference),
        "active_window_114966869_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114966869.unit).map(|replay| &replay.reference),
        "active_window_114971743_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114971743.unit).map(|replay| &replay.reference),
        "active_window_114977106_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114977106.unit).map(|replay| &replay.reference),
        "active_window_114982600_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114982600.unit).map(|replay| &replay.reference),
        "active_window_114988960_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114988960.unit).map(|replay| &replay.reference),
        "active_window_114995346_registration":live_replays.get(&266).filter(|replay| replay.unit == WINDOW_114995346.unit).map(|replay| &replay.reference),
        "active_window_115002263_bridge_registration":live_replays.get(&266).filter(|replay| replay.unit == BRIDGE_115002263.unit).map(|replay| &replay.reference),
        "active_window_115008107_extension_registration":live_replays.get(&266).filter(|replay| replay.unit == EXTENSION_115008107.unit).map(|replay| &replay.reference),
        "active_following_window_266_registration":live_replays.get(&266).filter(|replay| [FOLLOWING_WINDOW_266.unit, FOLLOWING_WINDOW_266_RETRY.unit].contains(&replay.unit)).map(|replay| &replay.reference),
        "frozen_bank_probes":frozen_banks.iter().map(|bank| (bank.route.unit, &bank.owner.launch)).collect::<BTreeMap<_,_>>(),
        "verification_handoffs":verification_handoffs.iter().map(|(unit,(aux,_,_))| (unit,&aux.launch)).collect::<BTreeMap<_,_>>(),
        "active_interval_141_launch":active_interval_141.iter().find(|interval| interval.ordinal() <= 3).map(|interval| &interval.launch),
        "active_interval_141_fourth_launch":active_interval_141.iter().find(|interval| interval.ordinal() == 4).map(|interval| &interval.launch),
        "active_interval_141_fifth_launch":active_interval_141.iter().find(|interval| interval.ordinal() == 5).map(|interval| &interval.launch),
        "active_interval_141_sixth_launch":active_interval_141.iter().find(|interval| interval.ordinal() == 6).map(|interval| &interval.launch),
        "active_interval_141_seventh_launch":active_interval_141.iter().find(|interval| interval.ordinal() == 7).map(|interval| &interval.launch),
        "active_replay_262_registration":live_replays.get(&262).map(|replay| &replay.reference),
        "active_replay_296_registration":live_replays.get(&296).map(|replay| &replay.reference)});
    for epoch in [226, 252, 260, 261, 262, 263] {
        evidence[format!("active_delivery_{epoch}_claim")] =
            json!(active_deliveries.get(&epoch).map(|(claim, _, _, _)| claim));
    }
    if let Some(keeper) = active_keeper_266.as_ref() {
        evidence["active_keeper_266_launch"] = json!(&keeper.launch);
    }
    evidence["active_overlap_212_launch"] = json!(active_overlap_212.as_ref().map(|r| &r.launch));
    if let Some(restore) = active_prefix_restore_296.as_ref() {
        evidence["active_prefix_restore_296_launch"] = json!(&restore.launch);
    }
    if let Some((selector, progress)) = active_prefix_selection_296.as_ref() {
        evidence["active_prefix_selection_296_launch"] = json!(&selector.launch);
        evidence["active_prefix_selection_296_progress"] = json!(progress);
    }
    if let Some(assembly) = active_assembly_296.as_ref() {
        evidence["active_assembly_296_launch"] = json!(&assembly.owner.launch);
        evidence["active_assembly_296_output_allocation"] = json!(assembly_296_output);
        evidence["capacity"]["active_assembly_296_remaining_disk_bytes"] = json!(assembly_296_disk);
    }
    if let Some(verifier) = active_verifier_296.as_ref() {
        evidence["active_verification_296_launch"] = json!(&verifier.launch);
        evidence["active_verification_296_progress"] = verification296::progress(verifier)?;
        evidence["capacity"]["active_verification_296_evidence_bytes"] = json!(verification296::EVIDENCE);
    }
    if let Some(proof) = closed_256 {
        evidence["closed_replay_256"] = json!(proof);
    }
    if let Some(publisher) = active_publication_256.as_ref().or(active_publication_256_recovery.as_ref()) {
        evidence["active_delivery_256_launch"] = json!(&publisher.launch);
        evidence["capacity"]["active_delivery_256_evidence_bytes"] = json!(delivery_256_disk);
    }
    if let Some(proof) = closed_253 {
        evidence["closed_replay_253"] = json!(proof);
    }
    if let Some(publisher) = active_publication_253.as_ref() {
        evidence["active_delivery_253_launch"] = json!(&publisher.launch);
        evidence["capacity"]["active_delivery_253_evidence_bytes"] = json!(delivery_253_disk);
    }
    if let Some(publisher) = active_publication_296.as_ref() {
        evidence["active_delivery_296_launch"] = json!(&publisher.launch);
        evidence["capacity"]["active_delivery_296_evidence_bytes"] = json!(publication296::EVIDENCE);
    }
    evidence["active_archive_restore_266_disk_bytes"] = json!(archive_restore_266_disk);
    if active_archive_restore_266.is_some() {
        evidence["active_archive_restore_266_remaining_disk_bytes"] = json!(archive_restore_266_remaining);
        evidence["active_archive_restore_266_output_allocation"] = json!(archive_restore_266_allocation);
    }
    evidence["active_archive_restore_266_launch"] =
        json!(active_archive_restore_266.as_ref().map(|restore| &restore.launch));
    if let Some(intake) = active_bootstrap_296 {
        evidence["active_bootstrap_intake_296_launch"] = json!(intake.launch);
        evidence["capacity"]["active_bootstrap_intake_296_bytes"] = json!(bootstrap_296_disk);
    }
    for scope in FIRST_HOURLY {
        let epoch = scope.replay.epoch;
        evidence[format!("active_hourly_{epoch}_registration")] =
            json!(live_replays.get(&epoch).map(|replay| &replay.reference));
        evidence[format!("closed_hourly_{epoch}_terminal")] =
            json!(closed_hourlies.iter().find(|(closed, _, _)| closed.replay.epoch == epoch).map(|(_, _, proof)| proof));
    }
    if let Some((_, proof)) = closed_codec_window_296 {
        evidence["closed_codec_window_296_replay"] = proof;
    }
    if let Some(overlap) = active_overlap_229 {
        evidence["active_verification_229_launch"] = json!(overlap.launch);
    }
    if let Some(overlap) = active_overlap_230 {
        evidence["active_overlap_230_launch"] = json!(overlap.launch);
        evidence["capacity"]["active_overlap_230_receipt_bytes"] = json!(overlap_230_disk);
    }
    if overlap_266_unit == overlap266_115114663::UNIT {
        evidence["active_overlap_266_launch"] = json!(active_overlap_266.as_ref().map(|overlap| &overlap.launch));
    }
    if let Some(overlap) = active_overlap_227 {
        evidence["active_overlap_227_launch"] = json!(overlap.launch);
        evidence["capacity"]["active_overlap_227_receipt_bytes"] = json!(overlap_227_disk);
    }
    if let Some(replay) = live_replays.get(&227) {
        evidence["active_diagnostic_227_registration"] = json!(replay.reference);
    }
    if let Some(terminal) = closed_227 {
        evidence["closed_diagnostic_227"] = json!(terminal);
    }
    // Surface the already-priced checkpoint supervisor for exact deferred
    // verification installation. This is evidence only: reserve accounting above
    // and the ordinary owner map are unchanged.
    evidence["checkpoint_227_controllers"] = json!(checkpoint_227_controllers.iter()
        .filter_map(|(_, _, _, owner)| owner.as_ref())
        .collect::<Vec<_>>());
    evidence["capacity"]["checkpoint_227_controller_memory_bytes"] = json!(
        if checkpoint_227_controllers.iter().any(|(_, live, candidate, controller)| !candidate && (*live || controller.is_some())) {
            checkpoint227::CONTROLLER_MEMORY
        } else { 0 });
    if let Some(terminal) = closed_checkpoint_227.last() {
        evidence["closed_epoch227_checkpoint"] = json!(terminal);
    }
    if let Some(terminal) = closed_229.first() {
        evidence["closed_diagnostic_229"] = json!(terminal);
    }
    for (scope, _, proof) in &closed_cohorts {
        evidence[format!("closed_replay_{}", scope.registration.epoch)] = json!(proof);
    }
    if let Some(closed) = drained_delivery258 {
        evidence["drained_delivery_258"] = closed;
    }
    if let Some((claim, _, _, _)) = active_deliveries.get(&258) {
        evidence["active_delivery_258_claim"] = json!(claim);
    }
    if let Some(Quote::Delivery258(handoff, route)) = &quote {
        evidence["delivery_quote"] = delivery258::quote(handoff, *route)?;
    }
    if let Some(Quote::Delivery263(prepared)) = &quote {
        ensure!(&delivery263::prepare(n)? == prepared, "epoch 263 delivery inputs changed during fit");
        evidence["delivery_quote"] = prepared.clone();
    }
    if let Some(Quote::Delivery271(prepared)) = &quote {
        ensure!(&delivery271::prepare(n)? == prepared, "epoch 271 delivery inputs changed during fit");
        evidence["delivery_quote"] = prepared.clone();
    }
    if let Some((claim, _, _, _)) = active_deliveries.get(&271) {
        evidence["active_delivery_271_claim"] = json!(claim);
    }
    if let Some(candidate) = &private_141 {
        evidence["private_interval_141_candidate"] = candidate.inputs.clone();
    }
    if let Some(replay) = live_replays.get(&229) {
        evidence["active_diagnostic_229_registration"] = json!(replay.reference);
    }
    for (route, _, _, controller) in demotion229_controllers {
        if let Some(control) = controller {
            let key = if demotion229::is_disk_backed(route) {
                "epoch229_home_scratch_supervisor"
            } else {
                "epoch229_scratch96_supervisor"
            };
            evidence[key] = control;
        }
    }
    if let Some(owner) = disk_230_controller {
        evidence["epoch230_disk_supervisor"] = owner;
    }
    if let Some(Quote::Demotion229(route, prepared)) = &quote {
        let worker_floor = route.candidate_guard_floor(protected, disk_floor)?;
        evidence["epoch229_hourly_demotion_quote"] = demotion229::quote(route, prepared, worker_floor)?;
    }
    if matches!(&quote, Some(Quote::Focused(scope, _)) if scope.unit == CHECKPOINT_264_114079612_OOM_RETRY.unit) {
        // Bind the retry guard to the maximum live floor or remaining write
        // commitments, with its own receipt allowance. No idle legacy floor is booked.
        let worker_floor = disk_floor.max(capacity::add(
            protected - disk_floor, CHECKPOINT_264_114079612_OOM_RETRY.receipt_disk,
        )?);
        evidence["capacity"]["checkpoint_264_worker_guard_floor_bytes"] = json!(worker_floor);
    }
    if let Some(Quote::Checkpoint227(route, prepared)) = &quote {
        let worker_floor = if route.uses_live_floor() {
            // A successor inherits live write commitments, while admission still
            // accounts for an incumbent's effective guard threshold.
            capacity::add(protected - disk_floor, route.evidence_bytes())?
        } else {
            disk_floor
        };
        evidence["capacity"]["checkpoint_227_worker_guard_floor_bytes"] = json!(worker_floor);
        evidence[checkpoint227::QUOTE] = checkpoint227::quote(route, prepared, worker_floor)?;
    }
    if let Some(Quote::Split227(prepared)) = &quote {
        evidence["epoch227_split_comparison_quote"] = split227::quote(prepared, disk_floor)?;
    }
    if let Some(Quote::Holding226(crypto, restore)) = &quote {
        let unit = if *restore { holding226::RESTORE_UNIT } else { holding226::UNIT };
        evidence["prefix_226_holding_quote"] = json!({"crypto":crypto,"unit":unit,
            "candidate_cpus":selected,"exclusive_online_cpus":holding_226_exclusive,
            "stage_disk_bytes":holding226::DISK,"memory_bytes":holding226::MEMORY});
    }
    if let Some(Quote::Assembly226(preflight)) = &quote {
        evidence["assembly_226_quote"] = json!({
            "preflight":preflight,
            "sources":Bound::new(assembly226::SOURCES.0,assembly226::SOURCES.1),
            "producer_unit":assembly226::UNIT,"assembly_only_no_replay":true,
            "candidate_cap_bytes":assembly226::CAP,"candidate_memory_max_bytes":assembly226::MEMORY,
            "candidate_cpus":selected,"exclusive_online_cpus":assembly_exclusive,
        });
    }
    if let Some(Quote::Verify227(verification, route)) = &quote {
        let (scope, key) = if let Some(route) = route {
            (verification227::next::prepare(route, n)?, route.quote)
        } else {
            (verification227::prepare(n)?, verification227::QUOTE)
        };
        ensure!(&scope == verification, "epoch 227 verification inputs changed during fit");
        evidence[key] = verification.clone();
    }
    if let Some(Quote::Verify226(terminal)) = &quote {
        evidence["assembly_226_verification_quote"] = json!({
            "terminal":terminal,"producer_unit":assembly226::VERIFY_UNIT,
            "candidate_cpus":selected,"exclusive_online_cpus":assembly_exclusive,
            "archive_copy_bytes":0,"candidate_memory_max_bytes":assembly226::VERIFY_MEMORY,
        });
    }
    if let Some(Quote::Delivery226(handoff)) = &quote {
        evidence["assembly_226_delivery_quote"] = json!({
            "handoff":handoff,"producer_unit":delivery226::unit(staged_226_candidate),
            "candidate_cpus":selected,"exclusive_online_cpus":delivery_226_exclusive,
            "archive_copy_bytes":0,"receipt_scratch_maximum_bytes":delivery226::RECEIPTS,
            "candidate_memory_max_bytes":delivery226::MEMORY,
        });
    }
    if let Some(Quote::Holding288(source)) = &quote {
        evidence["partial_288_custody_quote"] = json!({
            "source":source,"terminal":closed_288,
            "producer_unit":holding288::UNIT,"candidate_cpus":selected,
            "exclusive_online_cpus":holding_exclusive,"tmpfs_bytes":holding288::TMPFS_BYTES,
        });
    }
    if let Some(Quote::Stream288(preparation)) = &quote {
        evidence["retained_288_stream_quote"] = json!({
            "preparation":preparation,"producer_unit":holding288::stream::UNIT,
            "candidate_cpus":selected,"exclusive_online_cpus":stream_288_exclusive,
            "local_archive_copy_bytes":0,"receipt_disk_bytes":holding288::stream::DISK,
        });
    }
    if let Some(Quote::Accounts288(source)) = &quote {
        evidence["accounts_288_custody_quote"] = json!({
            "source":source,"terminal":closed_288,"producer_unit":holding288::ACCOUNTS_UNIT,
            "candidate_cpus":selected,"exclusive_online_cpus":holding_exclusive,"tmpfs_bytes":holding288::TMPFS_BYTES,
        });
    }
    if let Some(Quote::FullReplay(quote)) = &quote {
        evidence["full_replay_quote"] = json!({"sizing_reference":quote.reference,"inputs":quote.inputs,
            "whole_tree_bytes":quote.working_disk,"producer_memory_bytes":quote.producer_memory,
            "receipt_disk_bytes":DISK_RECEIPTS,"control_memory_bytes":CONTROLLER_MEMORY,
            "guard_memory_bytes":1u64 << 30,"closed_audit":closed_audit,
            "reserved_audit_memory_bytes":0,"closed_replay":closed_replay});
        if let Some((_, _, cores)) = &singleton_placement {
            evidence["full_replay_quote"]["exclusive_online_cpus"] = json!(cores);
            evidence["full_replay_quote"]["guard_minimum_free_bytes"] =
                json!(replay256::guard_floor(protected, disk_floor)?);
        }
        if quote.epoch == 263 {
            evidence["full_replay_quote"]["bootstrap_restore"] = json!(replay263::restore_receipt());
        }
    }
    if let Some(proof) = suffix {
        evidence["suffix_quote"] = json!({
            "completion":proof,"candidate_cap_bytes":SUFFIX_226_CAP,
            "candidate_memory_max_bytes":SUFFIX_226_CAP,"candidate_cpus":selected,
            "closed_audit":closed_audit,"reserved_audit_memory_bytes":0,"closed_replay":closed_replay,
        });
    }
    if matches!(&quote, Some(Quote::Suffix226Preview)) {
        ensure!(
            before.contains(EXTRACT_226),
            "epoch 226 preview requires live extraction"
        );
        evidence["suffix_preview"] = json!({
            "extraction_reservation_retained":true,
            "candidate_cap_bytes":SUFFIX_226_CAP,"candidate_memory_max_bytes":SUFFIX_226_CAP,
            "candidate_cpus":selected,
        });
    }
    if let Some(Quote::Delivery261(preparation)) = &quote {
        evidence["delivery_quote"] = json!({
            "preparation":preparation,"delivery_memory_max_bytes":num(&delivery, "memory_max_bytes")?,
            "receipt_scratch_maximum_bytes":candidate_disk,"candidate_cpus":selected,
            "closed_audit":closed_audit,"reserved_audit_memory_bytes":0,"closed_replay":closed_replay,
        });
    }
    if let Some(Quote::Delivery260(handoff)) = &quote {
        evidence["delivery_quote"] = json!({
            "handoff":handoff,"producer_unit":delivery260::UNIT,"archive_copy_bytes":0,
            "delivery_memory_max_bytes":delivery260::MEMORY,"receipt_scratch_maximum_bytes":candidate_disk,
            "candidate_cpus":selected,"exclusive_online_cpus":delivery_260_exclusive,
        });
    }
    if let Some(Quote::Delivery262(handoff)) = &quote {
        evidence["delivery_quote"] = json!({
            "handoff":handoff,"producer_unit":delivery262::UNIT,"archive_copy_bytes":0,
            "delivery_memory_max_bytes":delivery262::MEMORY,"receipt_scratch_maximum_bytes":candidate_disk,
            "candidate_cpus":selected,"exclusive_online_cpus":delivery_262_exclusive,
        });
    }
    if delivery_252 {
        evidence["delivery_quote"] = json!({"handoff":closed_replay252,
            "delivery_memory_max_bytes":UPLOAD_261_MEMORY,"receipt_scratch_maximum_bytes":candidate_disk,
            "candidate_cpus":selected,"closed_replay":closed_replay252});
    }
    if let Some(Quote::Replay296(quote)) = &quote {
        evidence["replay_296_quote"] = json!({
            "prior_fit":quote.prior_fit,"repaired_worker":quote.worker,
            "checkpoint_qualification":quote.checkpoint,"placement":quote.placement.reference,
            "candidate_cpus":selected,"exclusive_online_cpus":quote.placement.exclusive_cpus,
            "candidate_disk_bytes":quote.disk,"candidate_memory_bytes":candidate,
            "closed_audit":closed_audit,"reserved_audit_memory_bytes":0,"closed_replay":closed_replay,
        });
    }
    if let Some(Quote::Focused(spec, preflight)) = &quote {
        evidence[spec.quote_key()] = json!({
            "preflight":preflight,"candidate_disk_bytes":candidate_disk,
            "candidate_memory_bytes":candidate,"candidate_cpus":selected,
        });
        if let Some(scope) = first_hourly_quote {
            let binding = &mut evidence[spec.quote_key()];
            binding["exclusive_online_cpus"] = json!(first_hourly_quote_group);
            binding["guard_cpu"] = json!(scope.guard_cpu);
            binding["control_cpu"] = json!(scope.terminal_cpu);
            binding["first_slot"] = json!(spec.first);
            binding["first_recorded_slot"] = json!(scope.first_recorded);
            binding["last_slot"] = json!(spec.last);
        }
        if focused::corrected_212(spec.unit) {
            let worker_floor = disk_floor.max(capacity::add(protected - disk_floor, spec.receipt_disk)?);
            evidence[spec.quote_key()]["minimum_free_bytes"] = json!(worker_floor);
        }
        bind_focused_ext4_quote(&mut evidence, spec, protected, disk_floor)?;
        if spec.unit == disk230::stock::UNIT {
            let profile = spec.profile().sealed()?;
            let binding = &mut evidence[spec.quote_key()];
            binding["profile"] = json!(spec.profile());
            binding["predecessor_terminal"] = profile["predecessor_terminal"].clone();
            binding["predecessor_poh_drain"] = profile["predecessor_poh_drain"].clone();
            binding["bootstrap_bank_witness"] = profile["bootstrap_bank_witness"].clone();
            binding["sampled_tree_cap_bytes"] = json!(disk230::TREE);
            binding["filesystem_guard_sampling_allowance_bytes"] = json!(disk230::SAMPLING);
            binding["minimum_free_bytes"] = json!(disk230::worker_floor(protected, disk_floor)?);
            binding["workspace_filesystem"] = json!("ext4");
            binding["kernel_filesystem_quota"] = json!(false);
        }
        if spec.unit == disk230::UNIT {
            let binding = &mut evidence[spec.quote_key()];
            binding["profile"] = json!(spec.profile());
            binding["controller_cpu"] = json!(63);
            binding["sampled_tree_cap_bytes"] = json!(disk230::TREE);
            binding["filesystem_guard_sampling_allowance_bytes"] = json!(disk230::SAMPLING);
            binding["minimum_free_bytes"] = json!(disk230::worker_floor(protected, disk_floor)?);
            binding["workspace_filesystem"] = json!("ext4");
            binding["kernel_filesystem_quota"] = json!(false);
        }
        if [disk264::UNIT, disk264::successor::UNIT].contains(&spec.unit) {
            let binding = &mut evidence[spec.quote_key()];
            binding["profile"] = json!(spec.profile());
            if let Some((terminal_230, release_296)) = disk_264_turnover {
                binding["turnover_230"] = json!(terminal_230);
                binding["turnover_296_prefix_release"] = json!(release_296);
            } else {
                let profile = spec.profile().sealed()?;
                binding["predecessor_terminal"] = profile["predecessor_terminal"].clone();
                binding["predecessor_poh_drain"] = profile["predecessor_poh_drain"].clone();
            }
            binding["sampled_tree_cap_bytes"] = json!(disk264::TREE);
            binding["filesystem_guard_sampling_allowance_bytes"] = json!(disk264::SAMPLING);
            binding["minimum_free_bytes"] = json!(disk230::worker_floor(protected, disk_floor)?);
            binding["workspace_filesystem"] = json!("ext4");
            binding["kernel_filesystem_quota"] = json!(false);
        }
        if spec.is_codec_window_296() {
            evidence[spec.quote_key()]["exclusive_online_cpus"] = json!(codec_window_296_group);
            evidence[spec.quote_key()]["guard_cpu"] = json!(codec_window_296_guard);
        }
    }
    if let Some(Quote::NextIntake266(seam)) = &quote {
        evidence["next_266_intake_quote"] = json!({
            "seam":seam,"metadata":Bound::new(NEXT_266_METADATA.0,NEXT_266_METADATA.1),
            "bootstrap_slot":NEXT_266_BOOTSTRAP,"payload_bytes":NEXT_266_PAYLOAD,
            "stage_peak_bytes":candidate_disk,"memory_bytes":candidate,"candidate_cpu":32,
            "exclusive_online_cpus":next_266_group,"single_payload_copy":true,
        });
    }
    if let Some(Quote::SuccessorIntake266(source)) = &quote {
        evidence["successor_266_intake_quote"] = json!({
            "source_window":source,"metadata":Bound::new(SUCCESSOR_266_METADATA.0,SUCCESSOR_266_METADATA.1),
            "bootstrap_slot":SUCCESSOR_266_BOOTSTRAP,"last_slot":SUCCESSOR_266_LAST,
            "payload_bytes":SUCCESSOR_266_PAYLOAD,"stage_peak_bytes":candidate_disk,
            "memory_bytes":candidate,"candidate_cpu":32,"exclusive_online_cpus":next_266_group,
            "single_payload_copy":true,
        });
    }
    if let Some(Quote::Restore263(proof)) = &quote {
        ensure!(
            restore263::preparation()? == *proof,
            "epoch 263 static restore qualification changed during the fit"
        );
        evidence["restore_263_quote"] = json!({
            "preflight":proof, "bootstrap_slot":BOOTSTRAP_263_SLOT,
            "bootstrap_payload_bytes":BOOTSTRAP_263_BYTES, "snapshot_staging_bytes":0,
            "receipt_disk_bytes":candidate_disk, "memory_bytes":candidate,
            "producer_memory_bytes":restore263::PRODUCER_MEMORY,
            "guard_memory_bytes":restore263::GUARD_MEMORY, "guard_cpu":restore263::GUARD_CPU,
            "exclusive_online_cpus":restore_263_group, "tmpfs_bytes":restore263::TMPFS,
            "maximum_root_physical_bytes":restore263::ROOT_CAP,
            "tmpfs_charged_within_producer_cgroup":true, "entry_replay":false,
        });
    }
    if let Some(Quote::Bootstrap263(source)) = &quote {
        evidence["bootstrap_263_intake_quote"] = json!({
            "source":source,"bootstrap_slot":BOOTSTRAP_263_SLOT,"payload_bytes":BOOTSTRAP_263_BYTES,
            "stage_peak_bytes":candidate_disk,"memory_bytes":candidate,"candidate_cpu":8,
            "exclusive_online_cpus":bootstrap_263_group,"single_payload_copy":true,
        });
    }
    if let Some(Quote::TailBootstrap288(qualification)) = &quote {
        let source = binding(&qualification.sealed()?["source"])?.sealed()?;
        evidence["tail_bootstrap_288_intake_quote"] = json!({
            "qualification":qualification,"bootstrap":source["bootstrap"],
            "stage_peak_bytes":candidate_disk,"memory_bytes":candidate,"candidate_cpu":8,
            "exclusive_online_cpus":bootstrap_263_group,"single_payload_copy":true,
        });
    }
    if let Some(Quote::TailReplay288(qualification)) = &quote {
        let predecessor_disk = tail_replay_288_disk(TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES)?;
        let predecessor_required = capacity::add(protected, predecessor_disk)?;
        evidence["tail_replay_288_quote"] = json!({
            "qualification":qualification,"bootstrap_slot":124791514,"first_slot":124791515,
            "verification_end_slot":124854441,"positions":62927,
            "comparable_original_growth_sample":tail_replay_288_historical_sample()?,
            "comparable_original_growth_bytes":TAIL_REPLAY_288_SAMPLE_BYTES,
            "trial_tree_cap_bytes":TAIL_REPLAY_288_TRIAL_TREE_BYTES,
            "retained_compressed_bootstrap_bytes":TAIL_BOOTSTRAP_288_BYTES,
            "trial_peak_disk_bytes":candidate_disk,
            "original_tree_cap_bytes":TAIL_REPLAY_288_PREDECESSOR_TREE_BYTES,
            "original_cap_peak_disk_bytes":predecessor_disk,
            "original_cap_disk_shortfall_bytes":predecessor_required.saturating_sub(free),
            "producer_memory_bytes":TAIL_REPLAY_288_PRODUCER_BYTES,
            "combined_memory_bytes":candidate,"exclusive_online_cpus":tail_replay_288_group,
            "previous_profile":Bound::new(TAIL_REPLAY_288_PREDECESSOR_PROFILE.0,TAIL_REPLAY_288_PREDECESSOR_PROFILE.1),
            "tail_restore_qualified":false,"tail_growth_qualified":false,
            "replay_launch_authorized":false,
        });
    }
    if let Some(Quote::FollowingIntake266(source)) = &quote {
        let drain = following_266_drain.as_ref().context("missing verified epoch 266 predecessor drain")?;
        ensure!(
            focused::window_266_drained(n, &SUCCESSOR_WINDOW_266, None)?.as_ref() == Some(drain),
            "epoch 266 predecessor drain changed during following intake fit"
        );
        evidence["following_266_intake_quote"] = json!({
            "source_window":source,"metadata":Bound::new(FOLLOWING_266_METADATA.0,FOLLOWING_266_METADATA.1),
            "predecessor_drain":drain,"bootstrap_slot":FOLLOWING_266_BOOTSTRAP,
            "last_slot":FOLLOWING_266_LAST,"payload_bytes":FOLLOWING_266_PAYLOAD,
            "stage_peak_bytes":candidate_disk,"memory_bytes":candidate,"candidate_cpu":32,
            "exclusive_online_cpus":next_266_group,"single_payload_copy":true,
        });
    }
    if let (Some(Quote::HourlyIntake266(spec, source)), Some(drain)) = (&quote, hourly_intake_266_drain) {
        ensure!(
            focused::window_266_drained(n, spec.predecessor, None)?.as_ref() == Some(&drain),
            "epoch 266 hourly predecessor changed during intake fit"
        );
        evidence["hourly_266_intake_quote"] = json!({
            "source_window":source,"predecessor_drain":drain,
            "bootstrap_slot":spec.predecessor.last,"last_slot":spec.last,
            "payload_bytes":spec.payload,"stage_peak_bytes":candidate_disk,
            "memory_bytes":candidate,"candidate_cpu":32,
            "exclusive_online_cpus":next_266_group,"single_payload_copy":true,
        });
    }
    if let (Some(Quote::NextWindow266Preview(source)), Some(drain)) = (&quote, &next_window_266_drain) {
        ensure!(
            &window266_next::predecessor(n, source)? == drain,
            "epoch 266 preceding window changed during placement"
        );
        let bridge = window266_next::is_bridge(source);
        let bootstrap = if bridge { window266_next::RETAINED_BOOTSTRAP } else { window266_next::BOOTSTRAP };
        evidence["next_window_266_preview"] = json!({
            "source":source,"predecessor_drain":drain,
            "bootstrap_slot":bootstrap,
            "first_slot":bootstrap + 1,
            "last_slot":window266_next::TERMINAL,
            "bootstrap_intake_bytes":if bridge { 0 } else { window266_next::SNAPSHOT_BYTES },
            "retained_bootstrap_already_local":bridge,
            "guarded_whole_tree_cap_bytes":WINDOW_114995346.scratch_cap,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "producer_cpus":selected,"guard_cpu":window266_next::GUARD_CPU,
            "exclusive_online_cpus":next_window_266_group,
            "gcs_metadata_refresh_required":!bridge,"runtime_qualified":false,
        });
    }
    if let (Some(Quote::Extension266Preview(source)), Some(drain)) = (&quote, &next_window_266_drain) {
        ensure!(
            &window266_next::next_extension_predecessor(n, source)? == drain,
            "epoch 266 extension predecessor changed during placement"
        );
        evidence["epoch266_retained_extension_preview"] = json!({
            "source_window":source, "previous_drain":drain,
            "bootstrap_slot":window266_next::RETAINED_BOOTSTRAP,
            "first_slot":window266_next::RETAINED_BOOTSTRAP + 1,
            "last_slot":window266_next::NEXT_EXTENSION_LAST,
            "bootstrap_intake_bytes":0,
            "guarded_whole_tree_cap_bytes":EXTENSION_115008107.scratch_cap,
            "candidate_disk_bytes":candidate_disk, "candidate_memory_bytes":candidate,
            "producer_cpus":selected, "guard_cpu":window266_next::GUARD_CPU,
            "exclusive_online_cpus":next_window_266_group,
            "runtime_qualified":false, "publication_authorized":false,
        });
    }
    if let Some(Quote::VerificationTailBuild271(witness)) = &quote {
        evidence["epoch271_tail_build_quote"] = json!({
            "signed_bank_comparison":witness,"candidate_disk_bytes":candidate_disk,
            "candidate_memory_bytes":candidate,"candidate_cpus":selected,
            "exclusive_online_cpus":build_271_group,
        });
    }
    if let Some(Quote::VerificationTailCustody271(source)) = &quote {
        ensure!(
            &verification_tail_custody_271(n)? == source,
            "epoch 271 custody source changed during the roster fit"
        );
        evidence["epoch271_partial_custody_quote"] = json!({
            "source":source,"unit":CUSTODY_271_UNIT,"tmpfs_bytes":CUSTODY_271_TMPFS,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "candidate_cpus":selected,"exclusive_online_cpus":build_271_group,
            "local_retirement_authorized":false,"publication_authorized":false
        });
    }
    if let Some(Quote::Holding260(source, unit)) = &quote {
        ensure!(&holding260::source()? == source, "epoch 260 custody source changed during fit");
        evidence["epoch260_bootstrap_custody_quote"] = json!({
            "source":source,"unit":unit,"tmpfs_bytes":holding260::TMPFS_BYTES,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "candidate_cpus":selected,"exclusive_online_cpus":holding_260_exclusive,
            "local_retirement_authorized":false,"publication_authorized":false
        });
    }
    if let Some(Quote::Holding227(route, source)) = &quote {
        ensure!(&route.source()? == source, "epoch 227 custody source changed during fit");
        evidence[holding227::QUOTE] = json!({
            "candidate":source,"unit":route.unit,"first_slot":route.first,
            "last_slot":route.last,"tmpfs_bytes":route.tmpfs_bytes,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "candidate_cpus":selected,"exclusive_online_cpus":holding_227_exclusive,
            "local_retirement_authorized":false,"publication_authorized":false
        });
    }
    if let Some(holding) = &active_holding_227 {
        evidence["active_holding_227_launch"] = json!(holding.launch);
    }
    if let Some(Quote::Holding266(source)) = &quote {
        ensure!(&holding266::source()? == source, "epoch 266 custody source changed during fit");
        evidence["epoch266_retained_archive_custody_quote"] = json!({
            "source":source,"unit":holding266::UNIT,"tmpfs_bytes":holding266::TMPFS_BYTES,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "candidate_cpus":selected,"exclusive_online_cpus":holding_266_exclusive,
            "local_retirement_authorized":false,"publication_authorized":false
        });
    }
    if let Some(holding) = &active_holding_266 {
        evidence["active_holding_266_launch"] = json!(holding.launch);
    }
    if let Some(Quote::Holding271Tail(source)) = &quote {
        ensure!(&holding271_tail::source()? == source, "epoch 271 verification tail changed during fit");
        evidence[holding271_tail::QUOTE_KEY] = json!({
            "source":source,"unit":holding271_tail::UNIT,"tmpfs_bytes":holding271_tail::TMPFS_BYTES,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "candidate_cpus":selected,"exclusive_online_cpus":holding_271_tail_exclusive,
            "local_retirement_authorized":false,"publication_authorized":false
        });
    }
    if let Some(holding) = &active_holding_271_tail {
        evidence["active_holding_271_tail_launch"] = json!(holding.launch);
    }
    if let Some(Quote::VerifyBridge266(bridge)) = &quote {
        evidence["epoch266_bridge_overlap_quote"] = window266_next::bridge_overlap_evidence(n, bridge)?;
    }
    if let Some(Quote::Verify231(scope)) = &quote {
        ensure!(&overlap231::prepare(n, text(scope, "unit")?)? == scope, "epoch 231 overlap scope changed during fit");
        evidence["epoch231_overlap_quote"] = scope.clone();
    }
    if let Some(Quote::VerifyExtension266(extension)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::extension_overlap_evidence(n, extension)?;
    }
    if let Some(Quote::VerifyNextExtension266(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::next_extension_overlap_evidence(n, current)?;
    }
    if let Some(Quote::VerifySuccessorOverlap266(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::successor_overlap_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115028054(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115028054_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115034707(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115034707_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115040225(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115040225_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115046201(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115046201_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115052244(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115052244_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115057217(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115057217_evidence(n, current)?;
    }
    if let Some(Quote::VerifyOverlap115063169(current)) = &quote {
        evidence["epoch266_extension_overlap_quote"] = window266_next::overlap_115063169_evidence(n, current)?;
    }
    if let Some(Quote::Extraction271(candidate)) = &quote {
        ensure!(
            &extraction271::prepare(n, candidate.codec)? == candidate,
            "epoch 271 extraction inputs changed during the complete roster fit"
        );
        evidence["epoch271_extraction_quote"] =
            candidate.evidence(capacity::add(protected, extraction271::RECEIPTS)?)?;
    }
    if let Some(Quote::VerificationTailReplay271 { predecessor, failed_retry }) = &quote {
        ensure!(
            &capitalization271::tail_replay_predecessor(n)? == predecessor,
            "epoch 271 hourly drain changed during full replay fit"
        );
        let inputs = if let Some(drain) = failed_retry {
            ensure!(
                &capitalization271::codec_retry_drain(n)? == drain,
                "epoch 271 failed invocation changed during codec retry fit"
            );
            capitalization271::codec_retry_inputs()?
        } else {
            capitalization271::tail_replay_inputs()?
        };
        evidence["epoch271_tail_replay_quote"] = json!({
            "predecessor_drain":predecessor,"inputs":inputs,
            "first_output_slot":117_072_000u64,"last_epoch_slot":117_503_999u64,
            "terminal_checkpoint_slot":117_515_824u64,
            "whole_tree_cap_bytes":capitalization271::TAIL_REPLAY_DISK,
            "candidate_disk_bytes":candidate_disk,"candidate_memory_bytes":candidate,
            "candidate_cpus":selected,"exclusive_online_cpus":runtime_comparison_271_exclusive,
            "extraction_requires_separate_admission":true,
        });
        if let Some(drain) = failed_retry {
            evidence["epoch271_tail_replay_quote"]["failed_retry_drain"] = json!(drain);
        }
    }
    if let Some(Quote::RuntimeComparison271(scope, predecessor)) = &quote {
        ensure!(
            &capitalization271::runtime_comparison_predecessor(n, scope)? == predecessor,
            "epoch 271 predecessor changed during the runtime comparison fit"
        );
        evidence["runtime_comparison_271_quote"] = json!({
            "predecessor_drain":predecessor,
            "exclusive_online_cpus":runtime_comparison_271_exclusive,
            "producer_unit":scope.unit,
            "candidate_cpus":selected,
            "candidate_disk_bytes":candidate_disk,
            "candidate_memory_bytes":candidate,
        });
    }
    if let Some(Quote::AdjacentIntake230(source)) = &quote {
        evidence["adjacent_230_intake_quote"] = json!({
            "readiness":source,"bootstrap_slot":ADJACENT_230_SLOT,"payload_bytes":ADJACENT_230_BYTES,
            "stage_peak_bytes":candidate_disk,"memory_bytes":candidate,"candidate_cpu":48,
            "exclusive_online_cpus":adjacent_copy_group,"single_payload_copy":true,
        });
    }
    if let Some(Quote::SuccessorIntake230(source)) = &quote {
        evidence["successor_230_intake_quote"] = json!({
            "source_window":source,"metadata":Bound::new(SUCCESSOR_230_METADATA.0,SUCCESSOR_230_METADATA.1),
            "bootstrap_slot":SUCCESSOR_230_BOOTSTRAP,"last_slot":SUCCESSOR_230_LAST,
            "payload_bytes":SUCCESSOR_230_BYTES,"stage_peak_bytes":candidate_disk,
            "memory_bytes":candidate,"candidate_cpu":48,
            "exclusive_online_cpus":adjacent_copy_group,"single_payload_copy":true,
        });
    }
    if let Some(Quote::ClosedPoh230(verification)) = &quote {
        ensure!(&poh230::prepare(n)? == verification, "epoch 230 verification inputs changed during fit");
        evidence["closed_230_poh_quote"] = verification.clone();
    }
    if let (Some(Quote::FollowingIntake230(source) | Quote::FollowingPoh230(source)), Some(drain)) = (&quote, &following_230_drain) {
        let document = source.sealed()?;
        ensure!(
            &focused::following_230_predecessor(n, &document)? == drain,
            "epoch 230 preceding replay changed during intake fit"
        );
        let candidate_cpu = FOLLOWING_230_CPU.parse::<u64>()?;
        if verify_230 {
            let terminal = binding(&document["predecessor_terminal"])?.sealed()?;
            evidence["following_230_poh_quote"] = json!({
                "predecessor_drain":drain, "predecessor_terminal":document["predecessor_terminal"],
                "archive":terminal["archive"], "anchor":terminal["bootstrap_checkpoint"],
                "terminal":terminal["terminal_checkpoint"], "receipt_bytes":candidate_disk,
                "memory_bytes":candidate, "candidate_cpu":candidate_cpu,
                "exclusive_online_cpus":following_230_group, "read_only":true,
            });
        } else {
            evidence["following_230_intake_quote"] = json!({
                "source_window":source, "predecessor_drain":drain,
                "bootstrap_slot":FOLLOWING_230_BOOTSTRAP, "last_slot":FOLLOWING_230_LAST,
                "payload_bytes":FOLLOWING_230_BYTES, "stage_peak_bytes":candidate_disk,
                "memory_bytes":candidate, "candidate_cpu":candidate_cpu,
                "exclusive_online_cpus":following_230_group, "single_payload_copy":true,
            });
        }
    }
    if let Some(Quote::Focused(spec, _)) = &quote
        && spec.epoch == 266
    {
        let binding = &mut evidence[spec.quote_key()];
        binding["exclusive_online_cpus"] = json!(exclusive);
        if spec.unit == PREDECESSOR_266.unit {
            binding["bootstrap_custody"] = json!(spec.predecessor_custody()?);
        } else if spec.is_window_266() {
            binding["bootstrap_custody"] = json!(spec.window_266_custody()?);
            if let Some(drain) = &bridge_266_drain {
                ensure!(
                    &window266_next::predecessor(n, &window266_next::bridge_source()?)? == drain,
                    "epoch 266 bridge checkpoints changed during admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_266_drain {
                ensure!(
                    &window266_next::extension_predecessor(n)? == drain,
                    "epoch 266 extension checkpoints changed during admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if spec.unit == EXTENSION_115013869.unit {
                let source = window266_next::next_extension_source()?;
                let drain = window266_next::next_extension_predecessor(n, &source)?;
                ensure!(next_window_266_drain.as_ref() == Some(&drain),
                    "epoch 266 next extension changed during complete admission pricing");
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(source);
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &successor_extension_266_drain {
                ensure!(
                    &window266_next::extension_115021104_predecessor(n)? == drain,
                    "epoch 266 successor extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115021104_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_115028054_drain {
                ensure!(
                    &window266_next::extension_115028054_predecessor(n)? == drain,
                    "epoch 266 115028054 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115028054_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_115034707_drain {
                ensure!(
                    &window266_next::extension_115034707_predecessor(n)? == drain,
                    "epoch 266 115034707 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115034707_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_115040225_drain {
                ensure!(
                    &window266_next::extension_115040225_predecessor(n)? == drain,
                    "epoch 266 115040225 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115040225_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_115046201_drain {
                ensure!(
                    &window266_next::extension_115046201_predecessor(n)? == drain,
                    "epoch 266 115046201 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115046201_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_115052244_drain {
                ensure!(
                    &window266_next::extension_115052244_predecessor(n)? == drain,
                    "epoch 266 115052244 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115052244_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &extension_115057217_drain {
                ensure!(
                    &window266_next::extension_115057217_predecessor(n)? == drain,
                    "epoch 266 115057217 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115057217_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if let Some(drain) = &adjacent_115069270_drain {
                ensure!(
                    &window266_next::adjacent_115069270_predecessor(n)? == drain,
                    "epoch 266 adjacent checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["source_window"] = json!(window266_next::adjacent_115069270_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(ADJACENT_115069270_GUARD);
            }
            if let Some(drain) = &retained_115075012_drain {
                ensure!(
                    &window266_next::retained_115075012_predecessor(n)? == drain,
                    "epoch 266 overlap checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["source_window"] = json!(window266_next::retained_115075012_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(drain) = &retained_115080914_drain {
                ensure!(
                    &window266_next::retained_115080914_predecessor(n)? == drain,
                    "epoch 266 overlap checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["strict_overlap"] = json!(window266_next::retained_115080914_overlap());
                binding["source_window"] = json!(window266_next::retained_115080914_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(drain) = &retained_115087500_drain {
                ensure!(
                    &window266_next::retained_115087500_predecessor(n)? == drain,
                    "epoch 266 overlap checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["strict_overlap"] = json!(window266_next::retained_115087500_overlap());
                binding["source_window"] = json!(window266_next::retained_115087500_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(drain) = &retained_115093827_drain {
                ensure!(
                    &window266_next::retained_115093827_predecessor(n)? == drain,
                    "epoch 266 overlap checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["strict_overlap"] = json!(window266_next::retained_115093827_overlap());
                binding["source_window"] = json!(window266_next::retained_115093827_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(drain) = &retained_115100605_drain {
                ensure!(
                    &window266_next::retained_115100605_predecessor(n)? == drain,
                    "epoch 266 overlap checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["strict_overlap"] = json!(window266_next::retained_115100605_overlap());
                binding["source_window"] = json!(window266_next::retained_115100605_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(drain) = &retained_115107409_drain {
                ensure!(
                    &window266_next::retained_115107409_predecessor(n)? == drain,
                    "epoch 266 overlap checkpoint changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["strict_overlap"] = json!(window266_next::retained_115107409_overlap());
                binding["source_window"] = json!(window266_next::retained_115107409_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(inputs) = &retained_115114663 {
                let rechecked = window266_next::retained_115114663_inputs(n)?;
                ensure!(rechecked.drain == inputs.drain && rechecked.comparison == inputs.comparison
                        && rechecked.keeper == inputs.keeper,
                    "epoch 266 keeper-backed continuation changed while pricing");
                binding["predecessor_drain"] = json!(&inputs.drain);
                binding["strict_overlap"] = json!(&inputs.comparison);
                binding["keeper_projection"] = json!(&inputs.keeper);
                binding["source_window"] = json!(window266_next::retained_115114663_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(RETAINED_115075012_GUARD);
            }
            if let Some(restore) = &retained_115107409_restore {
                ensure!(
                    &window266_next::retained_115107409_retry_archive(n)? == restore,
                    "epoch 266 restored custody changed during admission pricing"
                );
                binding["restored_archive_custody"] = json!(restore);
            }
            if let Some(drain) = &extension_115063169_drain {
                ensure!(
                    &window266_next::extension_115063169_predecessor(n)? == drain,
                    "epoch 266 115063169 extension changed during complete admission pricing"
                );
                binding["predecessor_drain"] = json!(drain);
                binding["retained_source_window"] = json!(window266_next::extension_115063169_source());
                binding["producer_unit"] = json!(spec.unit);
                binding["guard_cpu"] = json!(window266_next::GUARD_CPU);
            }
            if following_266_replay {
                let drain = following_266_drain.as_ref().context("missing following window predecessor")?;
                ensure!(
                    focused::window_266_drained(n, &SUCCESSOR_WINDOW_266, None)?.as_ref() == Some(drain),
                    "epoch 266 predecessor changed during the following replay fit"
                );
                binding["predecessor_drain"] = json!(drain);
            }
            if let (Some(predecessor), Some(drain)) = (hourly_replay_predecessor, &hourly_replay_266_drain) {
                ensure!(
                    focused::window_266_drained(n, predecessor, None)?.as_ref() == Some(drain),
                    "epoch 266 preceding hourly replay changed during the fit"
                );
                binding["predecessor_drain"] = json!(drain);
            }
        }
    }
    if first_7871_candidate || successor_230_replay {
        evidence[FIRST_7871_230.quote_key()]["exclusive_online_cpus"] = json!(bridge_group);
        evidence[FIRST_7871_230.quote_key()]["predecessor_terminal"] = json!(Bound::new(
            Path::new("/var/lib/jetstreamer/horizon230-middle-hourly-second-runtime-v1/terminal.json"),
            "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56"));
    }
    if let (Some(Quote::Focused(spec, _)), Some(predecessor)) = (&quote, checkpoint_predecessor.or(next_predecessor)) {
        let binding = &mut evidence[spec.quote_key()];
        binding["exclusive_online_cpus"] = json!(bridge_group);
        binding["predecessor_terminal"] = json!(predecessor);
        if let Some(failed) = failed_predecessor {
            binding["failed_predecessor_terminal"] = json!(failed);
        }
    }
    if following_replay_230 {
        let source = following_230_source.context("missing epoch 230 following replay source")?;
        let predecessor = following_230_drain.context("missing epoch 230 following replay predecessor")?;
        ensure!(
            focused::following_230_predecessor(n, &source.sealed()?)? == predecessor,
            "epoch 230 predecessor changed during the following replay fit"
        );
        let binding = &mut evidence[FOLLOWING_REPLAY_230.quote_key()];
        binding["exclusive_online_cpus"] = json!(following_replay_group);
        binding["source_window"] = json!(source);
        binding["predecessor_terminal"] = json!(predecessor);
        binding["guard_cpu"] = json!(120);
    }
    deny_authority(&mut evidence);
    Ok(evidence)
}

fn bind_focused_ext4_quote(
    evidence: &mut Value,
    spec: &focused::Focused,
    protected: u64,
    disk_floor: u64,
) -> Result<()> {
    if [disk266::UNIT, disk266::recorder::UNIT, recorder266_115127248::UNIT, recorder266_115133733::UNIT, retained266_115155416::UNIT, retained266_115161723::UNIT, retained266_115167580::UNIT, retained266_115174703::UNIT, retained266_115150480::UNIT, retained266_115143762::UNIT, recorder266_115139016::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, retained264_114149276_retry::UNIT, retained264_114149276_startup3::UNIT, retained264_114156709::UNIT, retained264_114149276::UNIT, retained264_114141852::UNIT, standalone264_114135306::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, retained229_98994104::UNIT, fifth229_98994104::UNIT, sixth229_98994104::UNIT, retained229_99001853::UNIT, retained229_99001853_v5::UNIT, disk229_trace::UNIT, disk230_corrected::UNIT, stock230_99649822::UNIT, stock230_99657573::UNIT, stock230_99665644::UNIT, retained230_99689371::UNIT, retained230_99689371_retry::UNIT, retained230_99698428::UNIT, retained230_99681184::UNIT, stock230_99673304::UNIT, recovered212_91642648::UNIT, retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&spec.unit) {
        let (tree, sampling) = if spec.unit == retained266_115161723::UNIT {
            (retained266_115161723::TREE, retained266_115161723::SAMPLING)
        } else if spec.unit == retained266_115167580::UNIT {
            (retained266_115167580::TREE, retained266_115167580::SAMPLING)
        } else if spec.unit == retained266_115174703::UNIT {
            (retained266_115174703::TREE, retained266_115174703::SAMPLING)
        } else if spec.unit == retained266_115155416::UNIT {
            (retained266_115155416::TREE, disk266::SAMPLING)
        } else if spec.unit == retained266_115150480::UNIT {
            (retained266_115150480::TREE, disk266::SAMPLING)
        } else if spec.unit == retained266_115143762::UNIT {
            (retained266_115143762::TREE, disk266::SAMPLING)
        } else if spec.unit == recorder266_115139016::UNIT {
            (recorder266_115139016::TREE, disk266::SAMPLING)
        } else if spec.unit == recorder266_115133733::UNIT {
            (recorder266_115133733::TREE, disk266::SAMPLING)
        } else if spec.unit == recorder266_115127248::UNIT {
            (recorder266_115127248::TREE, disk266::SAMPLING)
        } else if spec.unit == disk266::recorder::UNIT {
            (disk266::recorder::TREE, disk266::SAMPLING)
        } else if spec.unit == disk266::UNIT {
            (disk266::TREE, disk266::SAMPLING)
        } else if spec.unit == retained212_91664048::UNIT {
            (retained212_91664048::TREE, retained212_91664048::SAMPLING)
        } else if spec.unit == retained212_91685157::UNIT {
            (retained212_91685157::TREE, retained212_91685157::SAMPLING)
        } else if spec.unit == retained212_91692166::UNIT {
            (retained212_91692166::TREE, retained212_91692166::SAMPLING)
        } else if spec.unit == retained212_91692166_v2::UNIT {
            (retained212_91692166_v2::TREE, retained212_91692166_v2::SAMPLING)
        } else if spec.unit == retained212_91677935::UNIT {
            (retained212_91677935::TREE, retained212_91677935::SAMPLING)
        } else if spec.unit == retained212_91671049::UNIT {
            (retained212_91671049::TREE, retained212_91671049::SAMPLING)
        } else if spec.unit == retained212_91656907::UNIT {
            (retained212_91656907::TREE, retained212_91656907::SAMPLING)
        } else if spec.unit == retained212_91649763::UNIT {
            (retained212_91649763::TREE, retained212_91649763::SAMPLING)
        } else if spec.unit == recovered212_91642648::UNIT {
            (recovered212_91642648::TREE, recovered212_91642648::SAMPLING)
        } else if spec.unit == retained230_99689371::UNIT {
            (retained230_99689371::TREE, retained230_99689371::SAMPLING)
        } else if spec.unit == retained230_99689371_retry::UNIT {
            (retained230_99689371_retry::TREE, retained230_99689371_retry::SAMPLING)
        } else if spec.unit == retained230_99698428::UNIT {
            (retained230_99698428::TREE, retained230_99698428::SAMPLING)
        } else if spec.unit == retained230_99681184::UNIT {
            (retained230_99681184::TREE, retained230_99681184::SAMPLING)
        } else if spec.unit == stock230_99673304::UNIT {
            (stock230_99673304::TREE, stock230_99673304::SAMPLING)
        } else if spec.unit == stock230_99665644::UNIT {
            (stock230_99665644::TREE, stock230_99665644::SAMPLING)
        } else if spec.unit == stock230_99657573::UNIT {
            (stock230_99657573::TREE, stock230_99657573::SAMPLING)
        } else if spec.unit == stock230_99649822::UNIT {
            (stock230_99649822::TREE, stock230_99649822::SAMPLING)
        } else if spec.unit == disk230_corrected::UNIT {
            (disk230_corrected::TREE, disk230_corrected::SAMPLING)
        } else if spec.unit == disk229_trace::UNIT {
            (disk229_trace::TREE, disk229_trace::SAMPLING)
        } else if spec.unit == disk229_standalone::UNIT {
            (disk229_standalone::TREE, disk229_standalone::SAMPLING)
        } else if spec.unit == later229_98986209::UNIT {
            (later229_98986209::TREE, later229_98986209::SAMPLING)
        } else if spec.unit == third229_98986209::UNIT {
            (third229_98986209::TREE, third229_98986209::SAMPLING)
        } else if spec.unit == fourth229_98986209::UNIT {
            (fourth229_98986209::TREE, fourth229_98986209::SAMPLING)
        } else if spec.unit == retained229_98994104::UNIT {
            (retained229_98994104::TREE, retained229_98994104::SAMPLING)
        } else if spec.unit == fifth229_98994104::UNIT {
            (fifth229_98994104::TREE, fifth229_98994104::SAMPLING)
        } else if spec.unit == sixth229_98994104::UNIT {
            (sixth229_98994104::TREE, sixth229_98994104::SAMPLING)
        } else if spec.unit == retained229_99001853::UNIT {
            (retained229_99001853::TREE, retained229_99001853::SAMPLING)
        } else if spec.unit == retained229_99001853_v5::UNIT {
            (retained229_99001853_v5::TREE, retained229_99001853_v5::SAMPLING)
        } else if spec.unit == causal229_98986209::UNIT {
            (causal229_98986209::TREE, causal229_98986209::SAMPLING)
        } else {
            (spec.scratch_cap, disk264_standalone::SAMPLING)
        };
        let profile = spec.profile().sealed()?;
        let binding = &mut evidence[spec.quote_key()];
        binding["profile"] = json!(spec.profile());
        binding["predecessor_terminal"] = profile["predecessor_terminal"].clone();
        binding["predecessor_poh_drain"] = profile["predecessor_poh_drain"].clone();
        binding["bootstrap_bank_witness"] = profile["bootstrap_bank_witness"].clone();
        binding["sampled_tree_cap_bytes"] = json!(tree);
        binding["filesystem_guard_sampling_allowance_bytes"] = json!(sampling);
        binding["minimum_free_bytes"] = json!(disk230::worker_floor(protected, disk_floor)?);
        binding["workspace_filesystem"] = json!("ext4");
        binding["kernel_filesystem_quota"] = json!(false);
    }
    Ok(())
}

/// Price the layered Foundation suffix while the caller holds the fleet cadence lock.
fn witness_226(root: &Path) -> Result<Native> {
    use std::os::unix::fs::DirBuilderExt;
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "epoch 226 quote requires the Foundation operator"
    );
    let root = root.join(format!(
        "capacity-witness-{}-{}",
        std::process::id(),
        mono()?
    ));
    trusted_parents(&root)?;
    fs::DirBuilder::new().mode(0o700).create(&root)?;
    Ok(Native {
        root,
        counter: 0,
        deadline: Some(capacity::add(mono()?, 60_000_000)?),
    })
}

/// The operator holds the shared cadence lock from measurement through admission.
pub fn quote_226_assembly() -> Result<Value> {
    let mut native = witness_226(Path::new(assembly226::STATE))?;
    let preparation = assembly226::preparation(&mut native)?;
    measure(&mut native, None, Some(Quote::Assembly226(preparation)))
}

/// Price the closed epoch 226 verifier while the caller holds the cadence lock.
pub fn quote_226_verification() -> Result<Value> {
    let mut native = witness_226(Path::new(assembly226::STATE))?;
    let terminal = assembly226::closed(&mut native)?;
    measure(&mut native, None, Some(Quote::Verify226(terminal)))
}

/// Price the prepared epoch 258 singleton while the caller holds the cadence lock.
pub fn quote_258_full() -> Result<Value> {
    let mut native = witness_226(Path::new("/var/lib/jetstreamer/horizon258-full-replay-runtime-v1"))?;
    measure(&mut native, None, Some(Quote::FullReplay(replay258::quote()?)))
}

/// Price the selected epoch 288 shard while the caller holds the cadence lock.
pub fn quote_288_accounts() -> Result<Value> {
    let mut native = witness_226(Path::new(holding288::ACCOUNTS_ROOT))?;
    let proof = holding288::shard_preparation()?;
    measure(&mut native, None, Some(Quote::Accounts288(proof)))
}

pub fn quote_226_suffix(drain_path: &Path, drain_sha256: &str) -> Result<Value> {
    ensure!(drain_path == Path::new(DRAIN_226), "epoch 226 suffix quote scope");
    let proof = Bound::new(drain_path, drain_sha256);
    let mut native = witness_226(Path::new(SUFFIX_226_ROOT))?;
    let roster = measure(&mut native, None, Some(Quote::Suffix226(proof.clone())))?;
    let fit = &roster["capacity"];
    let suffix = &roster["suffix_quote"];
    Ok(json!({
        "epoch":226,"resource_fit":fit["fits"],
        "disk_shortfall_bytes":fit["disk_shortfall_bytes"],
        "memory_shortfall_bytes":fit["memory_shortfall_bytes"],
        "protected_disk_bytes":fit["protected_existing_disk_bytes"],
        "required_disk_bytes":fit["required_disk_bytes"],
        "candidate_cap_bytes":suffix["candidate_cap_bytes"],
        "candidate_memory_max_bytes":suffix["candidate_memory_max_bytes"],
        "candidate_cpus":suffix["candidate_cpus"],
        "extraction226_terminal":{"completion":proof},
        "capacity_witness":native.root,"roster":roster,"publication_authorized":false,
    }))
}

pub(crate) fn cadence_lock() -> Result<File> {
    take_cadence_lock(false)
}

fn take_cadence_lock(wait: bool) -> Result<File> {
    let path = Path::new(CADENCE_LOCK);
    trusted_parents(path)?;
    let lock = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let metadata = lock.metadata()?;
    ensure!(
        metadata.is_file() && metadata.uid() == 0 && metadata.mode() & 0o022 == 0,
        "Foundation cadence lock custody"
    );
    use std::os::fd::AsRawFd;
    let operation = libc::LOCK_EX | if wait { 0 } else { libc::LOCK_NB };
    ensure!(
        unsafe { libc::flock(lock.as_raw_fd(), operation) } == 0,
        "Foundation cadence lock is busy"
    );
    Ok(lock)
}

fn qualify_restore263_guards(n: &mut Native, fit: &Bound) -> Result<Value> {
    ensure!(
        fit.path.starts_with(FILESYSTEM)
            && fit.path.file_name().is_some_and(|name| name == "roster.json"),
        "epoch 263 mounted-fit evidence path"
    );
    trusted_parents(&fit.path)?;
    let roster = fit.json()?;
    let completion = latest_completion()?;
    let owners: BTreeSet<_> = roster["owners"]
        .as_object()
        .context("epoch 263 mounted fit has no owners")?
        .keys()
        .cloned()
        .collect();
    ensure!(
        roster["schema"] == restore263::SCHEMA
            && roster["epoch"] == 263
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["candidate_mount"].is_object()
            && roster["controller"].is_object()
            && roster["candidate_held"] == false
            && roster["admission_issued"] == false
            && roster["completion"] == json!(completion)
            && listed_owners(n)? == owners,
        "epoch 263 mounted fit and current Foundation census differ"
    );
    let proof = peer_window::qualify_restore263_rollover(n, &roster, fit)?;
    ensure!(
        latest_completion()? == completion && listed_owners(n)? == owners,
        "Foundation owner census changed during guard qualification"
    );
    Ok(proof)
}

// Shared by the production CLI and pure routing tests; no host observation.
fn controller_for_command(
    command: Option<&std::ffi::OsStr>,
    args: &mut impl Iterator<Item = std::ffi::OsString>,
) -> Result<Option<String>> {
    let retained_verification = verification227::next::ROUTES.iter()
        .find(|route| command.is_some_and(|flag| flag == route.dispatch));
    let result = match command {
        None => None,
        Some(flag) if flag == delivery263::QUOTE || flag == delivery263::START => None,
        Some(flag) if flag == delivery271::FLAG || flag == delivery271::START => None,
        Some(flag) if flag.to_str().and_then(holding227::by_flag).is_some() => None,
        Some(flag) if flag == holding266::FLAG || flag == holding271_tail::FLAG => None,
        Some(flag) if flag.to_str().and_then(checkpoint227::by_flag).is_some() => None,
        Some(flag) if matches!(flag.to_str(), Some(overlap227::CHECK | overlap227::DISPATCH | overlap227::FINISH)) => None,
        Some(flag) if flag == CENSUS_FLAG || flag == CENSUS_READY_226_FLAG || flag == overlap229::DISPATCH || flag == overlap229::FINISH || flag == overlap231::FLAG || flag == overlap231::FOLLOWING_FLAG || flag == overlap231::THROUGH_FLAG || flag == overlap231::WINDOW_99841973_FLAG || flag == overlap231::REPAIR_FLAG || flag == verification227::DISPATCH || retained_verification.is_some() || flag == verification227::PENDING => None,
        Some(flag)
            if matches!(
                flag.to_str(),
                Some(
                    "--split227-replay-quote"
                        | "--demotion229-replay-quote"
                        | "--demotion229-window-98947808-quote"
                        | "--demotion229-window-98947808-replacement-quote"
                        | "--demotion229-window-98947808-trace-quote"
                        | "--demotion229-window-98947808-capture-quote"
                        | "--demotion229-window-98947808-corrected-quote"
                        | "--demotion229-window-98947808-capped-quote"
                        | "--demotion229-window-98947808-third-candidate-quote"
                        | "--demotion229-window-98947808-fourth-candidate-quote"
                        | demotion229::SCRATCH96_FLAG | demotion229::HOME_SCRATCH_FLAG | demotion229::BANK98949359_FLAG
                        | demotion229::RETAINED98962939_FLAG
                        | demotion229::BANK98956025_FLAG
                        | demotion229::BANK98957070_FLAG
                        | demotion229::RETAINED98970796_FLAG
                        | demotion229::BANK98965860_FLAG
                        | demotion229::BANK98966282_FLAG | demotion229::RETAINED98978468_FLAG | demotion229::REPAIR98971814_FLAG | demotion229::REPAIR98972164_FLAG | demotion229::REPAIR98975264_FLAG | demotion229::TRACE98977566_FLAG | demotion229::TOKEN98977565_FLAG | demotion229::TOKEN98978313_FLAG
                        | "--full-replay-quote"
                        | "--full253-quote" | "--full256-quote"
                        | "--full258-quote"
                        | "--full260-quote"
                        | "--full263-quote"
                        | "--delivery252-quote"
                        | "--delivery261-quote"
                        | "--delivery260-quote"
                        | "--delivery262-quote"
                        | "--delivery258-quote"
                        | "--delivery258-recovery-quote"
                        | "--delivery258-current-recovery-quote"
                        | "--delivery258-retained-recovery-quote"
                        | "--replay296-quote"
                        | replay296::CODEC_QUOTE
                        | HOURLY_212_FLAG | HOURLY_212_OVERLAP_FLAG | HOURLY_212_91607497_FLAG | HOURLY_212_91614338_FLAG | HOURLY_212_91621382_FLAG | HOURLY_212_91628579_FLAG | HOURLY_212_91635541_FLAG | HOURLY_212_91635541_RETRY_FLAG | HOURLY_224_FLAG | HOURLY_224_OVERLAP_FLAG | HOURLY_224_96804790_FLAG | HOURLY_224_96804790_RETRY_FLAG | HOURLY_224_96813270_FLAG | HOURLY_224_96821478_FLAG
                        | "--focused230-quote"
                        | HOURLY_231_FLAG | EXTENSION_231_FLAG | RETRY_EXTENSION_231_FLAG | FOLLOWING_231_FLAG | HOURLY_99834333_231_FLAG | HOURLY_99841973_231_FLAG | ADJACENT_99849803_231_FLAG | ADJACENT_RETRY_231_FLAG | ADJACENT_99857650_231_FLAG | ADJACENT_99865367_231_FLAG | ADJACENT_99873490_231_FLAG | ADJACENT_99881173_231_FLAG | RETAINED_99888826_231_FLAG | RETAINED_99888826_RETRY_231_FLAG | RETAINED_99896114_231_FLAG | RETAINED_99904088_231_FLAG | RETAINED_99911642_231_FLAG | RETAINED_99919374_231_FLAG | RETAINED_99919374_REPAIR_231_FLAG | RETAINED_99926737_231_FLAG | DIRECT_99926737_231_FLAG | RETAINED_99934488_231_FLAG | RETAINED_99941839_231_FLAG | RETAINED_99950049_231_FLAG | RETAINED_99958116_231_FLAG | RETAINED_99958116_RETRY_231_FLAG
                        | "--hourly230-quote"
                        | "--hourly230-second-quote"
                        | "--first7871-230-quote"
                        | "--v1627-230-quote"
                        | "--next-v1627-230-quote"
                        | "--retry-next-v1627-230-quote"
                        | "--focused258-quote"
                        | "--focused260-quote"
                        | "--overlap266-quote"
                        | "--window266-quote"
                        | "--successor266-replay-quote"
                        | "--following266-replay-quote"
                        | "--following266-retry-quote"
                        | "--next-hourly266-quote"
                        | "--window-114961313-quote"
                        | "--window-114966869-quote"
                        | "--window-114971743-quote"
                        | "--window-114977106-quote"
                        | "--window-114982600-quote"
                        | "--window-114988960-quote"
                        | "--window-114995346-quote"
                        | "--window-115002263-bridge-quote"
                        | "--window-115008107-extension-quote"
                        | "--window-115013869-extension-quote"
                        | "--window-115021104-extension-quote"
                        | "--window-115028054-extension-quote"
                        | "--window-115034707-extension-quote"
                        | "--window-115040225-extension-quote"
                        | "--window-115046201-extension-quote"
                        | "--window-115052244-extension-quote"
                        | "--window-115057217-extension-quote"
                        | "--window-115063169-extension-quote"
                        | "--window-115069270-adjacent-quote"
                        | "--window-115075012-retained-quote"
                        | "--window-115080914-retained-quote"
                        | "--window-115087500-retained-quote"
                        | "--window-115093827-retained-quote"
                        | "--window-115100605-retained-quote"
                        | "--window-115107409-retained-quote"
                        | "--window-115107409-retained-retry-quote"
                        | "--window-115114663-retained-quote"
                        | "--verify266-bridge-overlap-quote"
                        | "--verify266-extension-overlap-quote"
                        | "--verify266-115013869-overlap-quote"
                        | "--verify266-115021104-overlap-quote"
                        | "--verify266-115028054-overlap-quote"
                        | "--verify266-115034707-overlap-quote"
                        | "--verify266-115040225-overlap-quote"
                        | "--verify266-115046201-overlap-quote"
                        | "--verify266-115052244-overlap-quote"
                        | "--verify266-115057217-overlap-quote"
                        | "--verify266-115063169-overlap-quote"
                        | "--window-115002263-preview"
                        | "--window-115002263-local-preview"
                        | "--window-115013869-local-preview"
                        | "--predecessor266-quote"
                        | "--bootstrap263-intake-quote"
                        | "--tail288-intake-quote"
                        | "--tail288-replay-quote"
                        | "--restore263-quote"
                        | "--restore263-qualify-guards"
                        | "--adjacent230-intake-quote"
                        | "--successor230-intake-quote"
                        | "--following230-intake-quote"
                        | "--following230-poh-quote"
                        | "--closed230-poh-quote"
                        | "--next266-intake-quote"
                        | "--successor266-intake-quote"
                        | "--following266-intake-quote"
                        | "--hourly266-intake-quote"
                        | "--window-114966869-intake-quote"
                        | "--window-114971743-intake-quote"
                        | "--window-114977106-intake-quote"
                        | "--window-114982600-intake-quote"
                        | "--window-114988960-intake-quote"
                        | "--window-114995346-intake-quote"
                        | "--tail271-build-quote"
                        | "--tail271-partial-custody-quote"
                        | "--bootstrap260-custody-quote"
                        | "--bootstrap260-custody-retry-quote"
                        | "--tail271-replay-quote"
                        | "--tail271-codec-retry-quote"
                        | "--extraction271-quote"
                        | "--extraction271-codec-quote"
                        | "--runtime-comparison271-quote"
                        | "--runtime-streaming271-quote"
                        | "--adjacent230-replay-quote"
                        | "--successor230-replay-quote"
                        | "--following230-replay-quote" | FOLLOWING_99532078_230_FLAG | FOLLOWING_99540161_230_FLAG | FOLLOWING_99547701_230_FLAG | FOLLOWING_99556007_230_FLAG | RETAINED_99571829_230_FLAG | RETAINED_99579782_230_FLAG | RETAINED_99579782_RETRY_230_FLAG | ADJACENT_99587581_230_FLAG | ADJACENT_99595323_230_FLAG | ADJACENT_99603083_230_FLAG | ADJACENT_99610874_230_FLAG | TRACE_99610874_230_FLAG | REPAIR_99610874_230_FLAG | COLD_CURSOR_RETRY_99610874_230_FLAG | SCRATCH_RETRY_99610874_230_FLAG | SCRATCH_RETRY_V4_99610874_230_FLAG | RETAINED_99618434_230_FLAG | RETAINED_99625903_230_FLAG | disk230::FLAG | disk230::stock::FLAG | disk264::FLAG | disk264::successor::FLAG | disk264_standalone::RETRY_FLAG | disk264_standalone::FLAG | disk229_standalone::FLAG | causal229_98986209::FLAG | later229_98986209::FLAG | third229_98986209::FLAG | fourth229_98986209::FLAG | retained229_98994104::FLAG | fifth229_98994104::FLAG | sixth229_98994104::FLAG | retained229_99001853::FLAG | retained229_99001853_v5::FLAG | disk229_trace::FLAG | standalone264_114128536::FLAG | retained264_114149276_retry::FLAG | retained264_114156709::FLAG | retained264_114149276_startup3::FLAG | retained264_114149276::FLAG | retained264_114141852::FLAG | standalone264_114135306::FLAG | standalone264_114121424::FLAG | recovered212_91642648::FLAG | retained212_91649763::FLAG | retained212_91656907::FLAG | retained212_91664048::FLAG | retained212_91671049::FLAG | retained212_91677935::FLAG | retained212_91685157::FLAG | retained212_91692166::FLAG | retained212_91692166_v2::FLAG | retained230_99689371::FLAG | retained230_99689371_retry::FLAG | retained230_99698428::FLAG | retained230_99681184::FLAG | stock230_99673304::FLAG | stock230_99665644::FLAG | stock230_99657573::FLAG | stock230_99649822::FLAG | disk230_corrected::FLAG | disk266::FLAG | disk266::recorder::FLAG | recorder266_115127248::FLAG | recorder266_115133733::FLAG | retained266_115155416::FLAG | retained266_115161723::FLAG | retained266_115167580::FLAG | retained266_115174703::FLAG | retained266_115150480::FLAG | retained266_115143762::FLAG | recorder266_115139016::FLAG
                        | "--focused296-quote"
                        | "--trace296-quote"
                        | "--feature296-quote"
                        | CODEC_WINDOW_296_FLAG | ADJACENT_CODEC_296_FLAG | NEXT_CODEC_296_FLAG | CODEC_128129775_296_FLAG | CODEC_128136138_296_FLAG | CODEC_128143444_296_FLAG | CODEC_128157157_296_FLAG | CODEC_128164853_296_FLAG | CODEC_128179866_296_FLAG | HELD_128186873_296_FLAG | ADJACENT_128193392_296_FLAG | ADJACENT_128199943_296_FLAG | ADJACENT_128207919_296_FLAG | ADJACENT_128215124_296_FLAG | ADJACENT_128221989_296_FLAG | ADJACENT_128229757_296_FLAG | ADJACENT_128237150_296_FLAG | RETAINED_128245311_296_FLAG | RETAINED_128258593_296_FLAG | DIRECT_128273877_296_FLAG | DIRECT_128287189_296_FLAG | DIRECT_128301969_296_FLAG | DIRECT_128311552_296_FLAG | DIRECT_128311552_296_RETRY_FLAG | CHECKPOINT_264_FLAG | CHECKPOINT_264_RETRY_FLAG | CHECKPOINT_264_LARGER_FLAG | CHECKPOINT_264_SCRATCH384_FLAG | CHECKPOINT_264_ADJACENT_FLAG | CHECKPOINT_264_RETAINED_FLAG | CHECKPOINT_264_114079612_FLAG | CHECKPOINT_264_114079612_OOM_RETRY_FLAG
                        | "--suffix226-preview"
                        | "--assembly226-quote"
                        | "--verify226-quote"
                        | "--delivery226-quote"
                        | "--staged-delivery226-quote"
                        | "--partial288-custody-quote"
                        | "--partial288-stream-quote"
                        | "--accounts288-custody-quote"
                        | "--prefix226-holding-quote"
                        | "--prefix226-restore-quote"
                        | "--interval141-third-quote"
                        | "--interval141-fourth-quote"
                        | "--interval141-fifth-quote"
                        | "--interval141-sixth-quote"
                        | "--interval141-seventh-quote"
                )
            ) =>
        {
            None
        }
        Some(flag) if flag == "--extraction271-event" => Some(extraction271::QUOTE_UNIT.to_owned()),
        Some(flag) if flag == "--extraction271-codec-event" => Some(extraction271::CODEC_QUOTE_UNIT.to_owned()),
        Some(flag) if flag == "--as-controller" || flag == "--restore263-launch-fit" || flag == "--restore263-first-fire" || flag == "--restore263-run" => Some(
            args.next()
                .context("controller unit")?
                .into_string()
                .map_err(|_| anyhow::anyhow!("invalid controller name"))?,
        ),
        Some(_) => bail!(
            "use --as-controller UNIT, --full-replay-quote, --full253-quote, --full256-quote, --full258-quote, --full260-quote, --delivery226-quote, --staged-delivery226-quote, --delivery252-quote, --delivery261-quote, --replay296-quote, --replay296-codec-quote, --hourly212-91593602-quote, --hourly224-96779826-quote, --focused230-quote, --hourly230-quote, --hourly230-second-quote, --first7871-230-quote, --v1627-230-quote, --next-v1627-230-quote, --retry-next-v1627-230-quote, --focused258-quote, --focused260-quote, --overlap266-quote, --focused296-quote, --trace296-quote, --feature296-quote, --codec-window296-quote, --suffix226-preview, --interval141-third-quote, --interval141-fourth-quote, --interval141-fifth-quote, --interval141-sixth-quote or --interval141-seventh-quote"
        ),
    };
    Ok(result)
}

// This is the actual focused production dispatch, shared with its CLI regression.
fn focused_for_command(flag: &std::ffi::OsStr) -> Option<&'static focused::Focused> {
    if matches!(
                flag.to_str(),
                Some(
                    HOURLY_212_FLAG | HOURLY_212_OVERLAP_FLAG | HOURLY_212_91607497_FLAG | HOURLY_212_91614338_FLAG | HOURLY_212_91621382_FLAG | HOURLY_212_91628579_FLAG | HOURLY_212_91635541_FLAG | HOURLY_212_91635541_RETRY_FLAG | HOURLY_224_FLAG | HOURLY_224_OVERLAP_FLAG | HOURLY_224_96804790_FLAG | HOURLY_224_96804790_RETRY_FLAG | HOURLY_224_96813270_FLAG | HOURLY_224_96821478_FLAG
                        | "--focused230-quote"
                        | HOURLY_231_FLAG | EXTENSION_231_FLAG | RETRY_EXTENSION_231_FLAG | FOLLOWING_231_FLAG | HOURLY_99834333_231_FLAG | HOURLY_99841973_231_FLAG | ADJACENT_99849803_231_FLAG | ADJACENT_RETRY_231_FLAG | ADJACENT_99857650_231_FLAG | ADJACENT_99865367_231_FLAG | ADJACENT_99873490_231_FLAG | ADJACENT_99881173_231_FLAG | RETAINED_99888826_231_FLAG | RETAINED_99888826_RETRY_231_FLAG | RETAINED_99896114_231_FLAG | RETAINED_99904088_231_FLAG | RETAINED_99911642_231_FLAG | RETAINED_99919374_231_FLAG | RETAINED_99919374_REPAIR_231_FLAG | RETAINED_99926737_231_FLAG | DIRECT_99926737_231_FLAG | RETAINED_99934488_231_FLAG | RETAINED_99941839_231_FLAG | RETAINED_99950049_231_FLAG | RETAINED_99958116_231_FLAG | RETAINED_99958116_RETRY_231_FLAG
                        | "--hourly230-quote"
                        | "--hourly230-second-quote"
                        | "--first7871-230-quote"
                        | "--v1627-230-quote"
                        | "--next-v1627-230-quote"
                        | "--retry-next-v1627-230-quote"
                        | "--adjacent230-replay-quote"
                        | "--successor230-replay-quote"
                        | "--following230-replay-quote" | FOLLOWING_99532078_230_FLAG | FOLLOWING_99540161_230_FLAG | FOLLOWING_99547701_230_FLAG | FOLLOWING_99556007_230_FLAG | RETAINED_99571829_230_FLAG | RETAINED_99579782_230_FLAG | RETAINED_99579782_RETRY_230_FLAG | ADJACENT_99587581_230_FLAG | ADJACENT_99595323_230_FLAG | ADJACENT_99603083_230_FLAG | ADJACENT_99610874_230_FLAG | TRACE_99610874_230_FLAG | REPAIR_99610874_230_FLAG | COLD_CURSOR_RETRY_99610874_230_FLAG | SCRATCH_RETRY_99610874_230_FLAG | SCRATCH_RETRY_V4_99610874_230_FLAG | RETAINED_99618434_230_FLAG | RETAINED_99625903_230_FLAG | disk230::FLAG | disk230::stock::FLAG | disk264::FLAG | disk264::successor::FLAG | disk264_standalone::RETRY_FLAG | disk264_standalone::FLAG | disk229_standalone::FLAG | causal229_98986209::FLAG | later229_98986209::FLAG | third229_98986209::FLAG | fourth229_98986209::FLAG | retained229_98994104::FLAG | fifth229_98994104::FLAG | sixth229_98994104::FLAG | retained229_99001853::FLAG | retained229_99001853_v5::FLAG | disk229_trace::FLAG | standalone264_114128536::FLAG | retained264_114149276_retry::FLAG | retained264_114156709::FLAG | retained264_114149276_startup3::FLAG | retained264_114149276::FLAG | retained264_114141852::FLAG | standalone264_114135306::FLAG | standalone264_114121424::FLAG | recovered212_91642648::FLAG | retained212_91649763::FLAG | retained212_91656907::FLAG | retained212_91664048::FLAG | retained212_91671049::FLAG | retained212_91677935::FLAG | retained212_91685157::FLAG | retained212_91692166::FLAG | retained212_91692166_v2::FLAG | retained230_99689371::FLAG | retained230_99689371_retry::FLAG | retained230_99698428::FLAG | retained230_99681184::FLAG | stock230_99673304::FLAG | stock230_99665644::FLAG | stock230_99657573::FLAG | stock230_99649822::FLAG | disk230_corrected::FLAG | disk266::FLAG | disk266::recorder::FLAG | recorder266_115127248::FLAG | recorder266_115133733::FLAG | retained266_115155416::FLAG | retained266_115161723::FLAG | retained266_115167580::FLAG | retained266_115174703::FLAG | retained266_115150480::FLAG | retained266_115143762::FLAG | recorder266_115139016::FLAG
                        | "--focused258-quote"
                        | "--focused260-quote"
                        | "--overlap266-quote"
                        | "--window266-quote"
                        | "--successor266-replay-quote"
                        | "--following266-replay-quote"
                        | "--following266-retry-quote"
                        | "--next-hourly266-quote"
                        | "--window-114961313-quote"
                        | "--window-114966869-quote"
                        | "--window-114971743-quote"
                        | "--window-114977106-quote"
                        | "--window-114982600-quote"
                        | "--window-114988960-quote"
                        | "--window-114995346-quote"
                        | "--window-115002263-bridge-quote"
                        | "--window-115008107-extension-quote"
                        | "--window-115013869-extension-quote"
                        | "--window-115021104-extension-quote"
                        | "--window-115028054-extension-quote"
                        | "--window-115034707-extension-quote"
                        | "--window-115040225-extension-quote"
                        | "--window-115046201-extension-quote"
                        | "--window-115052244-extension-quote"
                        | "--window-115057217-extension-quote"
                        | "--window-115063169-extension-quote"
                        | "--window-115069270-adjacent-quote"
                        | "--window-115075012-retained-quote"
                        | "--window-115080914-retained-quote"
                        | "--window-115087500-retained-quote"
                        | "--window-115093827-retained-quote"
                        | "--window-115100605-retained-quote"
                        | "--window-115107409-retained-quote"
                        | "--window-115107409-retained-retry-quote"
                        | "--window-115114663-retained-quote"
                        | "--predecessor266-quote"
                        | "--focused296-quote"
                        | "--trace296-quote"
                        | "--feature296-quote"
                        | CODEC_WINDOW_296_FLAG | ADJACENT_CODEC_296_FLAG | NEXT_CODEC_296_FLAG | CODEC_128129775_296_FLAG | CODEC_128136138_296_FLAG | CODEC_128143444_296_FLAG | CODEC_128157157_296_FLAG | CODEC_128164853_296_FLAG | CODEC_128179866_296_FLAG | HELD_128186873_296_FLAG | ADJACENT_128193392_296_FLAG | ADJACENT_128199943_296_FLAG | ADJACENT_128207919_296_FLAG | ADJACENT_128215124_296_FLAG | ADJACENT_128221989_296_FLAG | ADJACENT_128229757_296_FLAG | ADJACENT_128237150_296_FLAG | RETAINED_128245311_296_FLAG | RETAINED_128258593_296_FLAG | DIRECT_128273877_296_FLAG | DIRECT_128287189_296_FLAG | DIRECT_128301969_296_FLAG | DIRECT_128311552_296_FLAG | DIRECT_128311552_296_RETRY_FLAG | CHECKPOINT_264_FLAG | CHECKPOINT_264_RETRY_FLAG | CHECKPOINT_264_LARGER_FLAG | CHECKPOINT_264_SCRATCH384_FLAG | CHECKPOINT_264_ADJACENT_FLAG | CHECKPOINT_264_RETAINED_FLAG | CHECKPOINT_264_114079612_FLAG | CHECKPOINT_264_114079612_OOM_RETRY_FLAG
                )
            ) {
        let spec = match flag.to_str() {
                Some(HOURLY_212_FLAG) => &HOURLY_212,
                Some(HOURLY_212_OVERLAP_FLAG) => &HOURLY_212_OVERLAP,
                Some(HOURLY_212_91607497_FLAG) => &HOURLY_212_91607497,
                Some(HOURLY_212_91614338_FLAG) => &HOURLY_212_91614338,
                Some(HOURLY_212_91621382_FLAG) => &HOURLY_212_91621382,
                Some(HOURLY_212_91628579_FLAG) => &HOURLY_212_91628579,
                Some(HOURLY_212_91635541_FLAG) => &HOURLY_212_91635541,
                Some(HOURLY_212_91635541_RETRY_FLAG) => &HOURLY_212_91635541_RETRY,
                Some(HOURLY_224_FLAG) => &HOURLY_224,
                Some(HOURLY_224_OVERLAP_FLAG) => &HOURLY_224_OVERLAP,
                Some(HOURLY_224_96804790_FLAG) => &HOURLY_224_96804790,
                Some(HOURLY_224_96804790_RETRY_FLAG) => &HOURLY_224_96804790_RETRY,
                Some(HOURLY_224_96813270_FLAG) => &HOURLY_224_96813270,
                Some(HOURLY_224_96821478_FLAG) => &HOURLY_224_96821478,
                Some("--focused230-quote") => &GAP_230,
                Some(HOURLY_231_FLAG) => &HOURLY_231,
                Some(EXTENSION_231_FLAG) => &EXTENSION_231,
                Some(RETRY_EXTENSION_231_FLAG) => &RETRY_EXTENSION_231,
                Some(FOLLOWING_231_FLAG) => &FOLLOWING_231,
                Some(HOURLY_99834333_231_FLAG) => &HOURLY_99834333_231,
                Some(HOURLY_99841973_231_FLAG) => &HOURLY_99841973_231,
                Some(ADJACENT_99849803_231_FLAG) => &ADJACENT_99849803_231,
                Some(ADJACENT_RETRY_231_FLAG) => &ADJACENT_RETRY_231,
                Some(ADJACENT_99857650_231_FLAG) => &ADJACENT_99857650_231,
                Some(ADJACENT_99865367_231_FLAG) => &ADJACENT_99865367_231,
                Some(ADJACENT_99873490_231_FLAG) => &ADJACENT_99873490_231,
                Some(ADJACENT_99881173_231_FLAG) => &ADJACENT_99881173_231,
                Some(RETAINED_99888826_231_FLAG) => &RETAINED_99888826_231,
                Some(RETAINED_99888826_RETRY_231_FLAG) => &RETAINED_99888826_RETRY_231,
                Some(RETAINED_99896114_231_FLAG) => &RETAINED_99896114_231,
                Some(RETAINED_99904088_231_FLAG) => &RETAINED_99904088_231,
                Some(RETAINED_99911642_231_FLAG) => &RETAINED_99911642_231,
                Some(RETAINED_99919374_231_FLAG) => &RETAINED_99919374_231,
                Some(RETAINED_99919374_REPAIR_231_FLAG) => &RETAINED_99919374_REPAIR_231,
                Some(RETAINED_99926737_231_FLAG) => &RETAINED_99926737_231,
                Some(DIRECT_99926737_231_FLAG) => &DIRECT_99926737_231,
                Some(RETAINED_99934488_231_FLAG) => &RETAINED_99934488_231,
                Some(RETAINED_99941839_231_FLAG) => &RETAINED_99941839_231,
                Some(RETAINED_99950049_231_FLAG) => &RETAINED_99950049_231,
                Some(RETAINED_99958116_231_FLAG) => &RETAINED_99958116_231,
                Some(RETAINED_99958116_RETRY_231_FLAG) => &RETAINED_99958116_RETRY_231,
                Some("--hourly230-quote") => &HOURLY_230,
                Some("--hourly230-second-quote") => &SECOND_HOURLY_230,
                Some("--first7871-230-quote") => &FIRST_7871_230,
                Some("--v1627-230-quote") => &V1627_230,
                Some("--next-v1627-230-quote") => &NEXT_V1627_230,
                Some("--retry-next-v1627-230-quote") => &RETRY_NEXT_V1627_230,
                Some("--adjacent230-replay-quote") => &ADJACENT_230,
                Some("--successor230-replay-quote") => &SUCCESSOR_REPLAY_230,
                Some("--following230-replay-quote") => &FOLLOWING_REPLAY_230,
                Some(FOLLOWING_99532078_230_FLAG) => &FOLLOWING_99532078_230,
                Some(FOLLOWING_99540161_230_FLAG) => &FOLLOWING_99540161_230,
                Some(FOLLOWING_99547701_230_FLAG) => &FOLLOWING_99547701_230,
                Some(RETAINED_99571829_230_FLAG) => &RETAINED_99571829_230,
                Some(RETAINED_99579782_230_FLAG) => &RETAINED_99579782_230,
                Some(RETAINED_99579782_RETRY_230_FLAG) => &RETAINED_99579782_RETRY_230,
                Some(ADJACENT_99587581_230_FLAG) => &ADJACENT_99587581_230,
                Some(ADJACENT_99595323_230_FLAG) => &ADJACENT_99595323_230,
                Some(ADJACENT_99603083_230_FLAG) => &ADJACENT_99603083_230,
                Some(ADJACENT_99610874_230_FLAG) => &ADJACENT_99610874_230,
                Some(TRACE_99610874_230_FLAG) => &TRACE_99610874_230,
                Some(REPAIR_99610874_230_FLAG) => &REPAIR_99610874_230,
                Some(COLD_CURSOR_RETRY_99610874_230_FLAG) => &COLD_CURSOR_RETRY_99610874_230,
                Some(SCRATCH_RETRY_99610874_230_FLAG) => &SCRATCH_RETRY_99610874_230,
                Some(SCRATCH_RETRY_V4_99610874_230_FLAG) => &SCRATCH_RETRY_V4_99610874_230,
                Some(RETAINED_99618434_230_FLAG) => &RETAINED_99618434_230,
                Some(RETAINED_99625903_230_FLAG) => &RETAINED_99625903_230,
                Some(disk230::FLAG) => &focused::RETAINED_DISK_230,
                Some(disk266::FLAG) => &focused::STANDALONE_DISK_266,
                Some(disk266::recorder::FLAG) => &focused::RECORDER_DISK_266,
                Some(recorder266_115127248::FLAG) => &focused::ADJACENT_RECORDER_266,
                Some(recorder266_115133733::FLAG) => &focused::NEXT_RECORDER_266,
                Some(retained266_115155416::FLAG) => &focused::RETAINED_115155416_266,
                Some(retained266_115161723::FLAG) => &focused::RETAINED_115161723_266,
                Some(retained266_115167580::FLAG) => &focused::RETAINED_115167580_266,
                Some(retained266_115174703::FLAG) => &focused::RETAINED_115174703_266,
                Some(retained266_115150480::FLAG) => &focused::RETAINED_115150480_266,
                Some(retained266_115143762::FLAG) => &focused::RETAINED_115143762_266,
                Some(recorder266_115139016::FLAG) => &focused::FOLLOWING_RECORDER_266,
                Some(disk230::stock::FLAG) => &focused::STOCK_DISK_230,
                Some(disk264::FLAG) => &focused::RETAINED_DISK_264,
                Some(disk264::successor::FLAG) => &focused::RETAINED_DISK_264_SUCCESSOR,
                Some(standalone264_114128536::FLAG) => &focused::STANDALONE_114128536_264,
                Some(retained264_114149276_retry::FLAG) => &focused::RETAINED_114149276_RETRY_264,
                Some(retained264_114149276_startup3::FLAG) => &focused::RETAINED_114149276_STARTUP3_264,
                Some(retained264_114156709::FLAG) => &focused::RETAINED_114156709_264,
                Some(retained264_114149276::FLAG) => &focused::RETAINED_114149276_264,
                Some(retained264_114141852::FLAG) => &focused::RETAINED_114141852_264,
                Some(standalone264_114135306::FLAG) => &focused::STANDALONE_114135306_264,
                Some(standalone264_114121424::FLAG) => &focused::STANDALONE_114121424_264,
                Some(recovered212_91642648::FLAG) => &focused::RECOVERED_91642648_212,
                Some(retained212_91649763::FLAG) => &focused::RETAINED_91649763_212,
                Some(retained212_91656907::FLAG) => &focused::RETAINED_91656907_212,
                Some(retained212_91664048::FLAG) => &focused::RETAINED_91664048_212,
                Some(retained212_91685157::FLAG) => &focused::RETAINED_91685157_212,
                Some(retained212_91692166::FLAG) => &focused::RETAINED_91692166_212,
                Some(retained212_91692166_v2::FLAG) => &focused::RETAINED_91692166_212_V2,
                Some(retained212_91677935::FLAG) => &focused::RETAINED_91677935_212,
                Some(retained212_91671049::FLAG) => &focused::RETAINED_91671049_212,
                Some(retained230_99689371::FLAG) => &focused::RETAINED_99689371_230,
                Some(retained230_99689371_retry::FLAG) => &focused::RETAINED_99689371_RETRY_230,
                Some(retained230_99698428::FLAG) => &focused::RETAINED_99698428_230,
                Some(retained230_99681184::FLAG) => &focused::RETAINED_99681184_230,
                Some(stock230_99673304::FLAG) => &focused::STOCK_99673304_230,
                Some(stock230_99665644::FLAG) => &focused::STOCK_99665644_230,
                Some(stock230_99657573::FLAG) => &focused::STOCK_99657573_230,
                Some(stock230_99649822::FLAG) => &focused::STOCK_99649822_230,
                Some(disk230_corrected::FLAG) => &focused::CORRECTED_DISK_230,
                Some(disk229_standalone::FLAG) => &focused::STANDALONE_DISK_229,
                Some(causal229_98986209::FLAG) => &focused::CAUSAL_DISK_229,
                Some(later229_98986209::FLAG) => &focused::LATER_CAUSAL_DISK_229,
                Some(third229_98986209::FLAG) => &focused::THIRD_CAUSAL_DISK_229,
                Some(fourth229_98986209::FLAG) => &focused::FOURTH_CAUSAL_DISK_229,
                Some(retained229_98994104::FLAG) => &focused::RETAINED_DISK_229,
                Some(fifth229_98994104::FLAG) => &focused::FIFTH_DISK_229,
                Some(sixth229_98994104::FLAG) => &focused::SIXTH_DISK_229,
                Some(retained229_99001853::FLAG) => &focused::RETAINED_99001853_DISK_229,
                Some(retained229_99001853_v5::FLAG) => &focused::POSTINCIDENT_99001853_DISK_229,
                Some(disk229_trace::FLAG) => &focused::TRACE_DISK_229,
                Some(disk264_standalone::RETRY_FLAG) => &focused::RETRY_DISK_264,
                Some(disk264_standalone::FLAG) => &focused::STANDALONE_DISK_264,
                Some(FOLLOWING_99556007_230_FLAG) => &FOLLOWING_99556007_230,
                Some("--focused258-quote") => &RESTORE_258,
                Some("--focused260-quote") => &RESTORE_260,
                Some("--overlap266-quote") => &OVERLAP_266,
                Some("--window266-quote") => &WINDOW_266,
                Some("--successor266-replay-quote") => &SUCCESSOR_WINDOW_266,
                Some("--following266-replay-quote") => &FOLLOWING_WINDOW_266,
                Some("--following266-retry-quote") => &FOLLOWING_WINDOW_266_RETRY,
                Some("--next-hourly266-quote") => &NEXT_HOURLY_266,
                Some("--window-114961313-quote") => &WINDOW_114961313,
                Some("--window-114966869-quote") => &WINDOW_114966869,
                Some("--window-114971743-quote") => &WINDOW_114971743,
                Some("--window-114977106-quote") => &WINDOW_114977106,
                Some("--window-114982600-quote") => &WINDOW_114982600,
                Some("--window-114988960-quote") => &WINDOW_114988960,
                Some("--window-114995346-quote") => &WINDOW_114995346,
                Some("--window-115002263-bridge-quote") => &BRIDGE_115002263,
                Some("--window-115008107-extension-quote") => &EXTENSION_115008107,
                Some("--window-115013869-extension-quote") => &EXTENSION_115013869,
                Some("--window-115021104-extension-quote") => &EXTENSION_115021104,
                Some("--window-115028054-extension-quote") => &EXTENSION_115028054,
                Some("--window-115034707-extension-quote") => &EXTENSION_115034707,
                Some("--window-115040225-extension-quote") => &EXTENSION_115040225,
                Some("--window-115046201-extension-quote") => &EXTENSION_115046201,
                Some("--window-115052244-extension-quote") => &EXTENSION_115052244,
                Some("--window-115057217-extension-quote") => &EXTENSION_115057217,
                Some("--window-115063169-extension-quote") => &EXTENSION_115063169,
                Some("--window-115069270-adjacent-quote") => &ADJACENT_115069270,
                Some("--window-115080914-retained-quote") => &RETAINED_115080914,
                Some("--window-115087500-retained-quote") => &RETAINED_115087500,
                Some("--window-115093827-retained-quote") => &RETAINED_115093827,
                Some("--window-115100605-retained-quote") => &RETAINED_115100605,
                Some("--window-115114663-retained-quote") => &RETAINED_115114663,
                Some("--window-115107409-retained-quote") => &RETAINED_115107409,
                Some("--window-115107409-retained-retry-quote") => &RETRY_RETAINED_115107409,
                Some("--window-115075012-retained-quote") => &RETAINED_115075012,
                Some("--predecessor266-quote") => &PREDECESSOR_266,
                Some("--trace296-quote") => &TRACE_296,
                Some("--feature296-quote") => &FEATURE_296,
                Some(CODEC_WINDOW_296_FLAG) => &CODEC_WINDOW_296,
                Some(ADJACENT_CODEC_296_FLAG) => &ADJACENT_CODEC_296,
                Some(NEXT_CODEC_296_FLAG) => &NEXT_CODEC_296,
                Some(CODEC_128129775_296_FLAG) => &CODEC_128129775_296,
                Some(CODEC_128136138_296_FLAG) => &CODEC_128136138_296,
                Some(CODEC_128143444_296_FLAG) => &CODEC_128143444_296,
                Some(CODEC_128157157_296_FLAG) => &CODEC_128157157_296,
                Some(CODEC_128164853_296_FLAG) => &CODEC_128164853_296,
                Some(CODEC_128179866_296_FLAG) => &CODEC_128179866_296,
                Some(HELD_128186873_296_FLAG) => &HELD_128186873_296,
                Some(ADJACENT_128193392_296_FLAG) => &ADJACENT_128193392_296,
                Some(ADJACENT_128199943_296_FLAG) => &ADJACENT_128199943_296,
                Some(ADJACENT_128207919_296_FLAG) => &ADJACENT_128207919_296,
                Some(ADJACENT_128215124_296_FLAG) => &ADJACENT_128215124_296,
                Some(ADJACENT_128221989_296_FLAG) => &ADJACENT_128221989_296,
                Some(ADJACENT_128229757_296_FLAG) => &ADJACENT_128229757_296,
                Some(ADJACENT_128237150_296_FLAG) => &ADJACENT_128237150_296,
                Some(RETAINED_128245311_296_FLAG) => &RETAINED_128245311_296,
                Some(RETAINED_128258593_296_FLAG) => &RETAINED_128258593_296,
                Some(DIRECT_128273877_296_FLAG) => &DIRECT_128273877_296,
                Some(DIRECT_128287189_296_FLAG) => &DIRECT_128287189_296,
                Some(DIRECT_128301969_296_FLAG) => &DIRECT_128301969_296,
                Some(DIRECT_128311552_296_FLAG) => &DIRECT_128311552_296,
                Some(DIRECT_128311552_296_RETRY_FLAG) => &DIRECT_128311552_296_RETRY,
                Some(CHECKPOINT_264_FLAG) => &CHECKPOINT_264,
                Some(CHECKPOINT_264_RETRY_FLAG) => &CHECKPOINT_264_RETRY,
                Some(CHECKPOINT_264_LARGER_FLAG) => &CHECKPOINT_264_LARGER,
                Some(CHECKPOINT_264_ADJACENT_FLAG) => &CHECKPOINT_264_ADJACENT,
                Some(CHECKPOINT_264_RETAINED_FLAG) => &CHECKPOINT_264_RETAINED,
                Some(CHECKPOINT_264_114079612_FLAG) => &CHECKPOINT_264_114079612,
                Some(CHECKPOINT_264_114079612_OOM_RETRY_FLAG) => &CHECKPOINT_264_114079612_OOM_RETRY,
                Some(CHECKPOINT_264_SCRATCH384_FLAG) => &CHECKPOINT_264_SCRATCH384,
                _ => &LOADER_296,
            };
        Some(spec)
    } else {
        None
    }
}

pub fn run() -> Result<()> {
    use std::os::unix::fs::DirBuilderExt;
    let mut args = std::env::args_os().skip(1);
    let root = PathBuf::from(
        args.next()
            .context("provide a new Foundation roster evidence directory")?,
    );
    if publication256_recovery_v1::action(&root) {
        return publication256_recovery_v1::run(&root, args.collect());
    }
    if publication256::action(&root) {
        return publication256::run(&root, args.collect());
    }
    if publication253_staged_v3::action(&root) {
        return publication253_staged_v3::run(&root, args.collect());
    }
    if publication253::action(&root) {
        return publication253::run(&root, args.collect());
    }
    if root == Path::new(boundary263::EVENT) {
        ensure!(args.next().is_none(), "unexpected epoch 263 boundary argument");
        return boundary263::run();
    }
    let event271 = root == Path::new(delivery271::EVENT);
    if root == Path::new(delivery263::CHECK_VIEW) {
        let sha = args.next().context("missing epoch 263 booking digest")?;
        ensure!(args.next().is_none() && unsafe { libc::geteuid() } == 0,
            "invalid epoch 263 prestart arguments");
        return delivery263::check_view(sha.to_str().context("invalid booking digest")?);
    }
    if root == Path::new(delivery271::CHECK_VIEW) {
        let sha = args.next().context("missing epoch 271 booking digest")?;
        ensure!(args.next().is_none() && unsafe { libc::geteuid() } == 0,
            "invalid epoch 271 prestart arguments");
        return delivery271::check_view(sha.to_str().context("invalid booking digest")?);
    }
    let retained_verifier = verification227::next::ROUTES
        .iter()
        .find(|route| root == Path::new(route.verify));
    if root == Path::new(verification227::VERIFY) || retained_verifier.is_some() {
        let sha = args.next().context("missing epoch 227 verification plan digest")?;
        ensure!(args.next().is_none(), "unexpected epoch 227 verification argument");
        let sha = sha.to_str().context("invalid plan digest")?;
        let receipt = if let Some(route) = retained_verifier {
            verification227::next::execute(route, sha)?
        } else {
            verification227::execute(sha)?
        };
        println!("{receipt}");
        return Ok(());
    }
    let (root, command) = if event271 {
        let invocation = std::env::var("INVOCATION_ID").context("epoch 271 delivery dispatch invocation")?;
        let cgroup = fs::read_to_string("/proc/self/cgroup")?;
        ensure!(hex(&invocation, 32)
            && cgroup.trim() == format!("0::/system.slice/{}", delivery271::DISPATCH_UNIT),
            "epoch 271 delivery event must run in its booked systemd scope");
        (Path::new(FILESYSTEM).join(format!("horizon262-foundation-roster-271-delivery-event-{invocation}")),
         Some(std::ffi::OsString::from(delivery271::START)))
    } else {
        (root, args.next())
    };
    let retained_verification = verification227::next::ROUTES
        .iter()
        .find(|route| command.as_deref().is_some_and(|flag| flag == route.dispatch));
    let qualify_restore263 = command.as_deref().is_some_and(|flag| flag == "--restore263-qualify-guards");
    let restore263_fit = if qualify_restore263 {
        let path = args.next().context("provide the epoch 263 mounted-fit receipt")?;
        let sha = args.next().context("provide the epoch 263 mounted-fit SHA-256")?;
        Some(Bound::new(path, sha.into_string().map_err(|_| anyhow::anyhow!("invalid mounted-fit SHA-256"))?))
    } else {
        None
    };
    let delivery263_start = command.as_deref().is_some_and(|flag| flag == delivery263::START);
    let delivery271_start = command.as_deref().is_some_and(|flag| flag == delivery271::START);
    let controller_unit = controller_for_command(command.as_deref(), &mut args)?;
    let checkpoint_227_route = command.as_deref().and_then(|flag| flag.to_str()).and_then(checkpoint227::by_flag);
    let checkpoint_227_profile = if checkpoint_227_route.is_some() {
        let path = args.next().context("provide the epoch 227 checkpoint profile path")?;
        let sha = args.next().context("provide the epoch 227 checkpoint profile SHA-256")?;
        Some(Bound::new(path, sha.into_string().map_err(|_| anyhow::anyhow!("invalid epoch 227 profile SHA-256"))?))
    } else {
        None
    };
    let source_packet_sha256 = if matches!(
        command.as_deref().and_then(|flag| flag.to_str()),
        Some("--window-114977106-intake-quote" | "--window-114982600-intake-quote" | "--window-114988960-intake-quote" | "--window-114995346-intake-quote")
    ) {
        let digest = args.next().context("provide the sealed epoch 266 source packet SHA-256")?;
        let digest = digest.into_string().map_err(|_| anyhow::anyhow!("invalid epoch 266 source packet SHA-256"))?;
        ensure!(digest.len() == 64 && digest.bytes().all(|byte| byte.is_ascii_hexdigit()),
            "invalid epoch 266 source packet SHA-256");
        Some(digest)
    } else {
        None
    };
    let synchronize = match args.next() {
        None => false,
        Some(flag) if flag == "--synchronize-peer-guards"
            && command.as_deref().is_some_and(|cmd| cmd == "--as-controller") => true,
        Some(_) => bail!("guard synchronization requires the booked controller"),
    };
    ensure!(
        args.next().is_none()
            && unsafe { libc::geteuid() } == 0
            && root.parent() == Some(Path::new(FILESYSTEM))
            && root
                .file_name()
                .and_then(|name| name.to_str())
                .is_some_and(|name| name.starts_with("horizon262-foundation-roster-")),
        "Foundation roster evidence directory scope"
    );
    trusted_parents(&root)?;
    // The terminal collector can emit the receipt while holding this lock.
    // The systemd-bounded handoff waits for it to release the lock.
    let _lock = take_cadence_lock(
        command.as_deref().is_some_and(|flag| flag == "--extraction271-codec-event" || flag == verification227::DISPATCH || retained_verification.is_some()),
    )?;
    fs::DirBuilder::new().mode(0o700).create(&root)?;
    let mut native = Native {
        root,
        counter: 0,
        deadline: Some(capacity::add(mono()?, if qualify_restore263 { 90_000_000 } else { 60_000_000 })?),
    };
    let compare: Option<fn(&mut Native) -> Result<Bound>> = match command.as_deref().and_then(|flag| flag.to_str()) {
        Some(overlap227::CHECK) => Some(overlap227::check),
        Some(overlap227::DISPATCH) => Some(overlap227::dispatch),
        Some(overlap227::FINISH) => Some(overlap227::finish),
        Some(overlap229::DISPATCH) => Some(overlap229::dispatch),
        Some(overlap229::FINISH) => Some(overlap229::finish),
        _ => None,
    };
    if let Some(compare) = compare {
        let result = compare(&mut native);
        match result {
            Ok(receipt) => println!("{}", serde_json::to_string(&receipt)?),
            Err(error) => {
                save_json(&native.root, "verification-failure.json", &json!({"error":format!("{error:#}")}))?;
                return Err(error);
            }
        }
        return Ok(());
    }
    if delivery263_start {
        let attempt = (|| {
            let scope = delivery263::prepare(&mut native)?;
            let roster = measure(&mut native, None, Some(Quote::Delivery263(scope)))?;
            let fit = save_json(&native.root, "roster.json", &roster)?;
            let claim = delivery263::dispatch(&mut native, &fit)?;
            Ok::<_, anyhow::Error>(json!({"fit":fit,"claim":claim}))
        })();
        match attempt {
            Ok(receipt) => println!("{receipt}"),
            Err(error) => {
                save_json(&native.root, "delivery-dispatch-failure.json", &json!({"error":format!("{error:#}")}))?;
                return Err(error);
            }
        }
        return Ok(());
    }
    if delivery271_start {
        let attempt = (|| {
            let inventory = delivery271::preflight(&mut native)?;
            let scope = delivery271::prepare(&mut native)?;
            let roster = measure(&mut native, None, Some(Quote::Delivery271(scope)))?;
            let fit = save_json(&native.root, "roster.json", &roster)?;
            let claim = delivery271::dispatch(&mut native, &fit, &inventory)?;
            Ok::<_, anyhow::Error>(json!({"fit":fit,"claim":claim}))
        })();
        match attempt {
            Ok(receipt) => println!("{receipt}"),
            Err(error) => {
                save_json(&native.root, "delivery-dispatch-failure.json", &json!({"error":format!("{error:#}")}))?;
                return Err(error);
            }
        }
        return Ok(());
    }
    if command.as_deref().is_some_and(|flag| flag == verification227::PENDING) {
        let result = verification227::check_pending(&mut native)?;
        println!("{}", save_json(&native.root, "pending.json", &result)?.sealed()?);
        return Ok(());
    }
    if let Some(fit) = restore263_fit {
        let result = qualify_restore263_guards(&mut native, &fit);
        let (name, record) = match &result {
            Ok(proof) => ("peer-guard-rollover.json", proof.clone()),
            Err(error) => ("failure.json", json!({"error":format!("{error:#}"),"admission_issued":false})),
        };
        let evidence = save_json(&native.root, name, &record)?;
        result?;
        println!("{}", serde_json::to_string(&evidence)?);
        return Ok(());
    }
    let invocation = controller_unit
        .as_ref()
        .map(|_| std::env::var("INVOCATION_ID"))
        .transpose()?;
    let controller =
        controller_unit
            .as_deref()
            .zip(invocation.as_deref())
            .map(|(unit, invocation)| Controller {
                unit,
                invocation,
                held: false,
            });
    if matches!(command.as_deref().and_then(|cmd| cmd.to_str()), Some("--restore263-first-fire" | "--restore263-run")) {
        let controller = controller.context("epoch 263 first fire requires the booked controller")?;
        let restore = command.as_deref().is_some_and(|cmd| cmd == "--restore263-run");
        let result = restore263::execute(&mut native, controller, restore);
        let (name, record) = match &result {
            Ok(proof) => (if restore { "restore-completion.json" } else { "first-fire.json" }, proof.clone()),
            Err(error) => ("failure.json", json!({"error":format!("{error:#}"),"admission_issued":false})),
        };
        let evidence = save_json(&native.root, name, &record)?;
        result?;
        println!("{}", serde_json::to_string(&evidence)?);
        return Ok(());
    }
    let result = match command.as_deref() {
        Some(flag) if matches!(flag.to_str(), Some(
            "--demotion229-replay-quote" | "--demotion229-window-98947808-quote"
            | "--demotion229-window-98947808-replacement-quote"
            | "--demotion229-window-98947808-trace-quote"
            | "--demotion229-window-98947808-capture-quote"
            | "--demotion229-window-98947808-corrected-quote"
            | "--demotion229-window-98947808-capped-quote"
            | "--demotion229-window-98947808-third-candidate-quote"
            | "--demotion229-window-98947808-fourth-candidate-quote"
            | demotion229::SCRATCH96_FLAG | demotion229::HOME_SCRATCH_FLAG | demotion229::BANK98949359_FLAG
            | demotion229::RETAINED98962939_FLAG | demotion229::BANK98956025_FLAG
            | demotion229::BANK98957070_FLAG | demotion229::RETAINED98970796_FLAG
            | demotion229::BANK98965860_FLAG
            | demotion229::BANK98966282_FLAG | demotion229::RETAINED98978468_FLAG | demotion229::REPAIR98971814_FLAG | demotion229::REPAIR98972164_FLAG | demotion229::REPAIR98975264_FLAG | demotion229::TRACE98977566_FLAG | demotion229::TOKEN98977565_FLAG | demotion229::TOKEN98978313_FLAG)) => {
            let route = match flag.to_str() {
                Some("--demotion229-replay-quote") => &demotion229::PRIOR,
                Some("--demotion229-window-98947808-quote") => &demotion229::WINDOW_98947808,
                Some("--demotion229-window-98947808-trace-quote") => &demotion229::TRACE_98940329,
                Some("--demotion229-window-98947808-capture-quote") => &demotion229::CAPTURE_98940329,
                Some("--demotion229-window-98947808-corrected-quote") => &demotion229::CORRECTED_98940329,
                Some("--demotion229-window-98947808-capped-quote") => &demotion229::CAPPED_98940329,
                Some("--demotion229-window-98947808-third-candidate-quote") => &demotion229::THIRD_98941808,
                Some("--demotion229-window-98947808-fourth-candidate-quote") => &demotion229::FOURTH_98944218,
                Some(demotion229::SCRATCH96_FLAG) => &demotion229::SCRATCH96,
                Some(demotion229::HOME_SCRATCH_FLAG) => &demotion229::HOME_SCRATCH,
                Some(demotion229::BANK98949359_FLAG) => &demotion229::BANK98949359,
                Some(demotion229::RETAINED98962939_FLAG) => &demotion229::RETAINED98962939,
                Some(demotion229::BANK98956025_FLAG) => &demotion229::BANK98956025,
                Some(demotion229::BANK98957070_FLAG) => &demotion229::BANK98957070,
                Some(demotion229::RETAINED98970796_FLAG) => &demotion229::RETAINED98970796,
                Some(demotion229::BANK98965860_FLAG) => &demotion229::BANK98965860,
                Some(demotion229::BANK98966282_FLAG) => &demotion229::BANK98966282,
                Some(demotion229::RETAINED98978468_FLAG) => &demotion229::RETAINED98978468,
                Some(demotion229::REPAIR98971814_FLAG) => &demotion229::REPAIR98971814,
                Some(demotion229::REPAIR98972164_FLAG) => &demotion229::REPAIR98972164,
                Some(demotion229::REPAIR98975264_FLAG) => &demotion229::REPAIR98975264,
                Some(demotion229::TRACE98977566_FLAG) => &demotion229::TRACE98977566,
                Some(demotion229::TOKEN98977565_FLAG) => &demotion229::TOKEN98977565,
                Some(demotion229::TOKEN98978313_FLAG) => &demotion229::TOKEN98978313,
                _ => &demotion229::REPLACEMENT_98947808,
            };
            demotion229::inputs(route)
                .and_then(|inputs| measure(&mut native, None, Some(Quote::Demotion229(route, inputs))))
        }
        Some(flag) if flag.to_str().and_then(checkpoint227::by_flag).is_some() => {
            let route = checkpoint_227_route.context("missing epoch 227 checkpoint route")?;
            checkpoint227::inputs(route, &checkpoint_227_profile.context("missing epoch 227 checkpoint profile")?)
                .and_then(|inputs| {
                    if route.unit == checkpoint227::RETAINED_98265248_V7.unit {
                        checkpoint227::retained98265248_v7::require_predecessor(&mut native, &inputs)?;
                    } else if route.unit == checkpoint227::RETAINED_98265248.unit {
                        checkpoint227::retained98265248::require_predecessor(&mut native, &inputs)?;
                    } else if route.unit == checkpoint227::RETAINED_98257605.unit {
                        checkpoint227::retained98257605::require_predecessor(&mut native, &inputs)?;
                    } else if route.unit == checkpoint227::RETAINED_98249569.unit {
                        checkpoint227::retained98249569::require_predecessor(&mut native, &inputs)?;
                    } else if route.unit == checkpoint227::RETAINED_98241655.unit {
                        checkpoint227::retained98241655::require_predecessor(&mut native, &inputs)?;
                    } else if route.unit == checkpoint227::RETAINED_98233224.unit {
                        checkpoint227::retained98233224::require_predecessor(&mut native, &inputs)?;
                    } else if [
                        checkpoint227::CHECKPOINT_98155903.unit,
                        checkpoint227::CHECKPOINT_98163407.unit,
                        checkpoint227::CHECKPOINT_98170549.unit,
                        checkpoint227::CHECKPOINT_98178132.unit,
                        checkpoint227::CHECKPOINT_98186081.unit,
                        checkpoint227::CHECKPOINT_98193743.unit,
                        checkpoint227::CHECKPOINT_98201772.unit,
                        checkpoint227::CHECKPOINT_98209556.unit,
                        checkpoint227::CHECKPOINT_98217355.unit,
                        checkpoint227::CHECKPOINT_98225281.unit,
                    ].contains(&route.unit) {
                        checkpoint227::require_disjoint_predecessor(&mut native, route, &binding(&inputs["predecessor_full_poh"])?)?;
                    } else if route.unit == checkpoint227::CHECKPOINT_98148166.unit {
                        verification227::next::require_completed(&verification227::next::CHECKPOINT_98140845_VERIFICATION,
                            &mut native, &binding(&inputs["predecessor_full_poh"])?)?;
                    } else if route.unit == checkpoint227::CHECKPOINT_98140845.unit {
                        verification227::next::require_completed(&verification227::next::CHECKPOINT_98133478_VERIFICATION,
                            &mut native, &binding(&inputs["predecessor_full_poh"])?)?;
                    } else if route.unit == checkpoint227::CHECKPOINT_98133478.unit {
                        verification227::next::require_completed(&verification227::next::EXTENSION_VERIFICATION,
                            &mut native, &binding(&inputs["predecessor_full_poh"])?)?;
                    } else if route.unit == checkpoint227::EXTENSION.unit {
                        verification227::next::require_completed(&verification227::next::FOLLOWING_VERIFICATION,
                            &mut native, &binding(&inputs["predecessor_full_poh"])?)?;
                    } else if route.unit == checkpoint227::FOLLOWING.unit {
                        verification227::next::require_completed(&verification227::next::NEXT_VERIFICATION,
                            &mut native, &binding(&inputs["predecessor_full_poh"])?)?;
                    } else if route.unit == checkpoint227::NEXT.unit {
                        verification227::require_completed(&mut native, &binding(&inputs["predecessor_full_poh"])?)?;
                    }
                    Ok(inputs)
                })
                .and_then(|inputs| measure(&mut native, None, Some(Quote::Checkpoint227(route, inputs))))
        },
        Some(flag) if flag == "--split227-replay-quote" => split227::inputs()
            .and_then(|inputs| measure(&mut native, None, Some(Quote::Split227(inputs)))),
        Some(flag) if flag == CENSUS_FLAG => measure(&mut native, None, Some(Quote::Census)),
        Some(flag) if flag == CENSUS_READY_226_FLAG => measure(&mut native, None, Some(Quote::CensusReady226)),
        Some(flag) if flag == overlap231::FLAG => overlap231::prepare(&mut native, overlap231::UNIT)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Verify231(scope)))),
        Some(flag) if flag == overlap231::FOLLOWING_FLAG => overlap231::prepare(&mut native, overlap231::FOLLOWING_UNIT)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Verify231(scope)))),
        Some(flag) if flag == overlap231::THROUGH_FLAG => overlap231::prepare(&mut native, overlap231::THROUGH_UNIT)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Verify231(scope)))),
        Some(flag) if flag == overlap231::WINDOW_99841973_FLAG => overlap231::prepare(&mut native, overlap231::WINDOW_99841973_UNIT)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Verify231(scope)))),
        Some(flag) if flag == overlap231::REPAIR_FLAG => overlap231::prepare(&mut native, overlap231::REPAIR_UNIT)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Verify231(scope)))),
        Some(flag) if flag == "--full-replay-quote" => full_replay_quote()
            .and_then(|quote| measure(&mut native, None, Some(Quote::FullReplay(quote)))),
        Some(flag) if flag == "--full253-quote" => replay253::quote()
            .and_then(|quote| measure(&mut native, None, Some(Quote::FullReplay(quote)))),
        Some(flag) if flag == "--full256-quote" => replay256::quote()
            .and_then(|quote| measure(&mut native, None, Some(Quote::FullReplay(quote)))),
        Some(flag) if flag == "--full258-quote" => replay258::quote()
            .and_then(|quote| measure(&mut native, None, Some(Quote::FullReplay(quote)))),
        Some(flag) if flag == "--full260-quote" => replay260::quote()
            .and_then(|quote| measure(&mut native, None, Some(Quote::FullReplay(quote)))),
        Some(flag) if flag == "--full263-quote" => replay263::quote()
            .and_then(|quote| measure(&mut native, None, Some(Quote::FullReplay(quote)))),
        Some(flag) if flag == "--delivery252-quote" => {
            measure(&mut native, None, Some(Quote::Delivery252))
        }
        Some(flag) if flag == "--delivery261-quote" => delivery_261_preparation()
            .and_then(|prep| measure(&mut native, None, Some(Quote::Delivery261(prep)))),
        Some(flag) if flag == "--delivery260-quote" => {
            measure(&mut native, None, Some(Quote::Delivery260(delivery260::handoff())))
        }
        Some(flag) if flag == "--delivery262-quote" => delivery262::handoff()
            .and_then(|proof| measure(&mut native, None, Some(Quote::Delivery262(proof)))),
        Some(flag) if flag == delivery263::QUOTE => delivery263::prepare(&mut native)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Delivery263(scope)))),
        Some(flag) if flag == delivery271::FLAG => delivery271::prepare(&mut native)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Delivery271(scope)))),
        Some(flag) if matches!(flag.to_str(), Some("--delivery258-quote" | "--delivery258-recovery-quote" | "--delivery258-current-recovery-quote" | "--delivery258-retained-recovery-quote")) => {
            let route = match flag.to_str() {
                Some("--delivery258-recovery-quote") => delivery258::Route::Recovery,
                Some("--delivery258-current-recovery-quote") => delivery258::Route::CurrentRecovery,
                Some("--delivery258-retained-recovery-quote") => delivery258::Route::RetainedRecovery,
                _ => delivery258::Route::Retry,
            };
            delivery258::input(&mut native)
                .and_then(|proof| measure(&mut native, None, Some(Quote::Delivery258(proof, route))))
        }
        Some(flag) if flag == "--replay296-quote" || flag == replay296::CODEC_QUOTE =>
            replay_296_quote(&mut native, flag == replay296::CODEC_QUOTE)
            .and_then(|quote| measure(&mut native, None, Some(Quote::Replay296(quote)))),
        Some(flag) if flag == "--restore263-quote" => restore263::preparation()
            .and_then(|proof| measure(&mut native, None, Some(Quote::Restore263(proof)))),
        Some(flag) if flag == "--restore263-launch-fit" => restore263::preparation()
            .and_then(|proof| measure(&mut native, controller, Some(Quote::Restore263(proof)))),
        Some(flag) if flag == "--bootstrap263-intake-quote" => bootstrap_263_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::Bootstrap263(source)))),
        Some(flag) if flag == "--tail288-intake-quote" => tail_bootstrap_288_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::TailBootstrap288(source)))),
        Some(flag) if flag == "--tail288-replay-quote" => tail_bootstrap_288_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::TailReplay288(source)))),
        Some(flag) if flag == "--next266-intake-quote" => next_266_intake()
            .and_then(|seam| measure(&mut native, None, Some(Quote::NextIntake266(seam)))),
        Some(flag) if flag == "--successor266-intake-quote" => successor_266_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::SuccessorIntake266(source)))),
        Some(flag) if flag == "--following266-intake-quote" => following_266_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::FollowingIntake266(source)))),
        Some(flag) if flag == "--verify266-extension-overlap-quote" => window266_next::extension_overlap_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyExtension266(proof)))),
        Some(flag) if flag == "--verify266-115013869-overlap-quote" => window266_next::next_extension_overlap_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyNextExtension266(proof)))),
        Some(flag) if flag == "--verify266-115021104-overlap-quote" => window266_next::successor_overlap_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifySuccessorOverlap266(proof)))),
        Some(flag) if flag == "--verify266-115028054-overlap-quote" => window266_next::overlap_115028054_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115028054(proof)))),
        Some(flag) if flag == "--verify266-115034707-overlap-quote" => window266_next::overlap_115034707_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115034707(proof)))),
        Some(flag) if flag == "--verify266-115040225-overlap-quote" => window266_next::overlap_115040225_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115040225(proof)))),
        Some(flag) if flag == "--verify266-115046201-overlap-quote" => window266_next::overlap_115046201_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115046201(proof)))),
        Some(flag) if flag == "--verify266-115052244-overlap-quote" => window266_next::overlap_115052244_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115052244(proof)))),
        Some(flag) if flag == "--verify266-115057217-overlap-quote" => window266_next::overlap_115057217_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115057217(proof)))),
        Some(flag) if flag == "--verify266-115063169-overlap-quote" => window266_next::overlap_115063169_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyOverlap115063169(proof)))),
        Some(flag) if flag == "--verify266-bridge-overlap-quote" => window266_next::bridge_overlap_input(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::VerifyBridge266(proof)))),
        Some(flag) if flag == "--window-115002263-preview" => window266_next::source()
            .and_then(|source| measure(&mut native, None, Some(Quote::NextWindow266Preview(source)))),
        Some(flag) if flag == "--window-115002263-local-preview" => window266_next::bridge_source()
            .and_then(|source| measure(&mut native, None, Some(Quote::NextWindow266Preview(source)))),
        Some(flag) if flag == "--window-115013869-local-preview" => window266_next::next_extension_source()
            .and_then(|source| measure(&mut native, None, Some(Quote::Extension266Preview(source)))),
        Some(flag) if matches!(
            flag.to_str(),
            Some("--hourly266-intake-quote" | "--window-114966869-intake-quote" | "--window-114971743-intake-quote"
                | "--window-114977106-intake-quote" | "--window-114982600-intake-quote" | "--window-114988960-intake-quote" | "--window-114995346-intake-quote")
        ) => {
            let spec = match flag.to_str() {
                Some("--hourly266-intake-quote") => &HOURLY_INTAKE_114961313,
                Some("--window-114966869-intake-quote") => &HOURLY_INTAKE_114966869,
                Some("--window-114971743-intake-quote") => &HOURLY_INTAKE_114971743,
                Some("--window-114977106-intake-quote") => &HOURLY_INTAKE_114977106,
                Some("--window-114982600-intake-quote") => &HOURLY_INTAKE_114982600,
                Some("--window-114988960-intake-quote") => &HOURLY_INTAKE_114988960,
                _ => &HOURLY_INTAKE_114995346,
            };
            hourly_266_intake(spec, source_packet_sha256.as_deref())
                .and_then(|source| measure(&mut native, None, Some(Quote::HourlyIntake266(spec, source))))
        }
        Some(flag) if flag == "--tail271-build-quote" => verification_tail_build_271()
            .and_then(|witness| measure(&mut native, None, Some(Quote::VerificationTailBuild271(witness)))),
        Some(flag) if flag == "--tail271-partial-custody-quote" => verification_tail_custody_271(&mut native)
            .and_then(|source| measure(&mut native, None, Some(Quote::VerificationTailCustody271(source)))),
        Some(flag) if flag == "--bootstrap260-custody-quote" || flag == "--bootstrap260-custody-retry-quote" => {
            let unit = if flag == "--bootstrap260-custody-retry-quote" {
                holding260::RETRY_UNIT
            } else {
                holding260::UNIT
            };
            holding260::source().and_then(|source| measure(&mut native, None, Some(Quote::Holding260(source, unit))))
        }
        Some(flag) if flag.to_str().and_then(holding227::by_flag).is_some() => {
            let route = flag.to_str().and_then(holding227::by_flag).context("epoch 227 custody route")?;
            route.source().and_then(|source| measure(&mut native, None, Some(Quote::Holding227(route, source))))
        }
        Some(flag) if flag == holding266::FLAG => holding266::source()
            .and_then(|source| measure(&mut native, None, Some(Quote::Holding266(source)))),
        Some(flag) if flag == holding271_tail::FLAG => holding271_tail::source()
            .and_then(|source| measure(&mut native, None, Some(Quote::Holding271Tail(source)))),
        Some(flag) if flag == "--extraction271-event" || flag == "--extraction271-codec-event" => {
            let codec = flag == "--extraction271-codec-event";
            let controller = controller.context("epoch 271 event needs its booked quote service")?;
            controller.check(&mut native, false, true)
                .and_then(|_| {
                    if codec {
                        extraction271::freeze_codec(&mut native)?;
                    }
                    extraction271::prepare(&mut native, codec)
                })
                .and_then(|candidate| measure(&mut native, Some(controller), Some(Quote::Extraction271(candidate))))
        }
        Some(flag) if flag == "--extraction271-quote" || flag == "--extraction271-codec-quote" => {
            extraction271::prepare(&mut native, flag == "--extraction271-codec-quote")
                .and_then(|candidate| measure(&mut native, None, Some(Quote::Extraction271(candidate))))
        }
        Some(flag) if flag == "--tail271-replay-quote" || flag == "--tail271-codec-retry-quote" => {
            let predecessor = capitalization271::tail_replay_predecessor(&mut native)?;
            let failed_retry = (flag == "--tail271-codec-retry-quote")
                .then(|| capitalization271::codec_retry_drain(&mut native))
                .transpose()?;
            measure(&mut native, None, Some(Quote::VerificationTailReplay271 { predecessor, failed_retry }))
        }
        Some(flag) if flag == "--adjacent230-intake-quote" => adjacent_230_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::AdjacentIntake230(source)))),
        Some(flag) if flag == "--successor230-intake-quote" => successor_230_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::SuccessorIntake230(source)))),
        Some(flag) if flag == "--following230-intake-quote" => following_230_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::FollowingIntake230(source)))),
        Some(flag) if flag == "--closed230-poh-quote" => poh230::prepare(&mut native)
            .and_then(|candidate| measure(&mut native, None, Some(Quote::ClosedPoh230(candidate)))),
        Some(flag) if flag == "--following230-poh-quote" => following_230_intake()
            .and_then(|source| measure(&mut native, None, Some(Quote::FollowingPoh230(source)))),
        Some(flag) if focused_for_command(flag).is_some() => {
            let spec = focused_for_command(flag).context("focused CLI route disappeared")?;
            spec.preflight()
                .and_then(|receipt| measure(&mut native, None, Some(Quote::Focused(spec, receipt))))
        }
        Some(flag) if flag == "--suffix226-preview" => {
            measure(&mut native, None, Some(Quote::Suffix226Preview))
        }
        Some(flag) if flag == "--assembly226-quote" => assembly226::preparation(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::Assembly226(proof)))),
        Some(flag) if matches!(flag.to_str(), Some("--delivery226-quote" | "--staged-delivery226-quote")) => delivery226::preparation(&mut native, flag == "--staged-delivery226-quote")
            .and_then(|proof| measure(&mut native, None, Some(Quote::Delivery226(proof)))),
        Some(flag) if flag == verification227::DISPATCH => verification227::prepare(&mut native)
            .and_then(|scope| measure(&mut native, None, Some(Quote::Verify227(scope, None)))),
        Some(_) if retained_verification.is_some() => {
            let route = retained_verification.context("missing retained epoch 227 verification route")?;
            verification227::next::prepare(route, &mut native)
                .and_then(|scope| measure(&mut native, None, Some(Quote::Verify227(scope, Some(route)))))
        },
        Some(flag) if flag == "--verify226-quote" => assembly226::closed(&mut native)
            .and_then(|proof| measure(&mut native, None, Some(Quote::Verify226(proof)))),
        Some(flag) if matches!(flag.to_str(), Some("--runtime-comparison271-quote" | "--runtime-streaming271-quote")) => {
            let scope = if flag == "--runtime-streaming271-quote" {
                &capitalization271::RUNTIME_STREAMING
            } else {
                &capitalization271::RUNTIME_COMPARISON
            };
            capitalization271::runtime_comparison_predecessor(&mut native, scope)
                .and_then(|proof| measure(&mut native, None, Some(Quote::RuntimeComparison271(scope, proof))))
        }
        Some(flag) if flag == "--partial288-stream-quote" => holding288::stream::preparation()
            .and_then(|proof| measure(&mut native, None, Some(Quote::Stream288(proof)))),
        Some(flag) if flag == "--partial288-custody-quote" => holding288::preparation()
            .and_then(|proof| measure(&mut native, None, Some(Quote::Holding288(proof)))),
        Some(flag) if flag == "--accounts288-custody-quote" => holding288::shard_preparation()
            .and_then(|proof| measure(&mut native, None, Some(Quote::Accounts288(proof)))),
        Some(flag) if flag == "--prefix226-holding-quote" || flag == "--prefix226-restore-quote" => holding226::preparation()
            .and_then(|proof| measure(&mut native, None, Some(Quote::Holding226(proof, flag == "--prefix226-restore-quote")))),
        Some(flag) if flag == "--interval141-third-quote" => measure(&mut native, None, Some(Quote::Interval141(3))),
        Some(flag) if flag == "--interval141-fourth-quote" => measure(&mut native, None, Some(Quote::Interval141(4))),
        Some(flag) if flag == "--interval141-fifth-quote" => measure(&mut native, None, Some(Quote::Interval141(5))),
        Some(flag) if flag == "--interval141-sixth-quote" => measure(&mut native, None, Some(Quote::Interval141(6))),
        Some(flag) if flag == "--interval141-seventh-quote" => measure(&mut native, None, Some(Quote::Interval141(7))),
        _ => receipt(&mut native, controller),
    };
    match result {
        Ok(evidence) => {
            let fit = save_json(&native.root, "roster.json", &evidence)?;
            if let Some(route) = retained_verification {
                println!("{}", serde_json::to_string(&verification227::next::dispatch(route, &mut native, &fit)?)?);
            } else if command.as_deref().is_some_and(|cmd| cmd == verification227::DISPATCH) {
                println!("{}", serde_json::to_string(&verification227::dispatch(&mut native, &fit)?)?);
            } else if command.as_deref().is_some_and(|cmd| cmd == "--as-controller") {
                let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
                let review = json!({"fleet":evidence["fleet"],"observer":evidence["observer"],"boot_id":boot.trim(),
                    "synchronize_peer_guards":synchronize});
                let review_ref = save_json(&native.root, "controller-check-review.json", &review)?;
                let context = json!({"review":review_ref,"foundation_roster":fit});
                let result = if synchronize {
                    peer_window::capture(&mut native, &review, &context)
                } else {
                    peer_window::select_minimum(&mut native, &review, &context, 1)
                };
                let window = match result {
                    Ok(window) => window,
                    Err(error) => {
                        save_json(
                            &native.root,
                            "peer-window-failure.json",
                            &json!({"fit":fit,"error":format!("{error:#}"),"admission_issued":false}),
                        )?;
                        return Err(error);
                    }
                };
                println!(
                    "{}",
                    json!({"fit":fit,"peer_window":window.receipt,"admission_issued":false})
                );
            } else {
                println!("{}", serde_json::to_string(&fit)?);
            }
        }
        Err(error) => {
            save_json(
                &native.root,
                "failure.json",
                &json!({"error":format!("{error:#}"),"admission_issued":false}),
            )?;
            return Err(error);
        }
    }
    Ok(())
}


/// Run the epoch 256 dispatcher, using the existing native admission lock and roster.
pub fn epoch256_singleton() -> Result<()> {
    replay256::dispatch::run()
}

/// Run the epoch 253 singleton under the shared native admission lock.
pub fn epoch253_singleton() -> Result<()> {
    replay253::dispatch::run()
}
