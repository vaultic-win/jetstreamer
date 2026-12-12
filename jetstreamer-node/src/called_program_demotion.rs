//! Private called-program demotion replays through independently verified accounts roots.
use crate::{
    BankHashExpectation, QualificationPlan, ReadyEntry, compatibility as c, historical as h,
};
use jetstreamer_node::segment_manifest::sha256_hex_string;
use solana_hash::Hash;
use std::{
    collections::BTreeMap,
    ops::Range,
    os::unix::fs::MetadataExt,
    path::Path,
    sync::{
        OnceLock,
        atomic::{AtomicU8, Ordering},
    },
};

#[cfg(all(
    feature = "epoch229-called-program-demotion-qualification",
    feature = "epoch230-called-program-demotion-qualification",
))]
compile_error!("choose one called-program demotion qualification epoch");

#[cfg(all(
    feature = "epoch231-called-program-demotion-qualification",
    any(
        feature = "epoch229-called-program-demotion-qualification",
        feature = "epoch230-called-program-demotion-qualification",
    ),
))]
compile_error!("epoch 231 requires its own called-program demotion qualification build");

#[cfg(all(
    feature = "epoch229-hourly-window-98986209-bank98979572-qualification",
    feature = "epoch229-hourly-window-98947808-qualification"
))]
compile_error!("the cold 98978468 parent cannot use the retained 98939266 profile");

#[cfg_attr(
    all(
        feature = "epoch229-hourly-transaction-demotion-qualification",
        not(feature = "epoch229-hourly-window-98986209-bank98979572-qualification")
    ),
    path = "called_program_demotion/epoch229_hourly.rs"
)]
#[cfg_attr(
    feature = "epoch229-hourly-window-98986209-bank98979572-qualification",
    path = "called_program_demotion/epoch229_cold_98979572.rs"
)]
#[cfg_attr(
    feature = "epoch229-called-program-demotion-qualification",
    path = "called_program_demotion/epoch229.rs"
)]
#[cfg_attr(
    feature = "epoch231-called-program-demotion-qualification",
    path = "called_program_demotion/epoch231.rs"
)]
#[cfg_attr(
    feature = "epoch230-vote-boundary-demotion-qualification",
    path = "called_program_demotion/epoch230_vote_boundary.rs"
)]
#[cfg_attr(
    feature = "epoch230-hourly-transaction-demotion-qualification",
    path = "called_program_demotion/epoch230_hourly.rs"
)]
#[cfg_attr(
    not(any(
        feature = "epoch229-hourly-transaction-demotion-qualification",
        feature = "epoch229-called-program-demotion-qualification",
        feature = "epoch231-called-program-demotion-qualification",
        feature = "epoch230-vote-boundary-demotion-qualification",
        feature = "epoch230-hourly-transaction-demotion-qualification",
    )),
    path = "called_program_demotion/epoch230.rs"
)]
mod profile;
use profile::*;
pub(crate) use profile::{BACKEND, BOOTSTRAP, CAPABILITY_ARG, DIVERGENT_SLOT, EPOCH};
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
pub(crate) use profile::REPAIR_PARENT_SLOT;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
pub(crate) use profile::SECOND_REPAIR_PARENT_SLOT;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
pub(crate) use profile::THIRD_REPAIR_PARENT_SLOT;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
pub(crate) use profile::FOURTH_REPAIR_PARENT_SLOT;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
pub(crate) use profile::FIFTH_REPAIR_PARENT_SLOT;

const VOTE_BOUNDARY: bool = cfg!(feature = "epoch230-vote-boundary-demotion-qualification");
const HOURLY_230: bool = cfg!(feature = "epoch230-hourly-transaction-demotion-qualification");
#[cfg(not(feature = "epoch230-hourly-transaction-demotion-qualification"))]
const RETAINED_230: bool = false;
#[cfg(not(feature = "epoch230-hourly-transaction-demotion-qualification"))]
const EXTENDED_230: bool = false;
#[cfg(not(feature = "epoch230-hourly-transaction-demotion-qualification"))]
const NEXT_230: bool = false;
const SIGNED_HOURLY: bool = cfg!(feature = "epoch229-hourly-transaction-demotion-qualification") || HOURLY_230;
const SEPARATE_SCRATCH: bool = VOTE_BOUNDARY || SIGNED_HOURLY;
const BEFORE_SIGNED_TRANSACTION: u8 = if SIGNED_HOURLY { 2 } else { 1 };
const AFTER_DIVERGENT_BANK: u8 = BEFORE_SIGNED_TRANSACTION + 2;
const BEFORE_OVERLAP: u8 = AFTER_DIVERGENT_BANK + SIGNED_HOURLY as u8;
const AFTER_OVERLAP: u8 =
    BEFORE_OVERLAP + cfg!(feature = "epoch229-hourly-window-98947808-qualification") as u8;
const RETAINED_229: bool = cfg!(feature = "epoch229-hourly-window-98955115-retained-qualification");
const EXTENDED_229: bool = cfg!(feature = "epoch229-hourly-window-98962939-retained-qualification");
const FOLLOWING_229: bool = cfg!(feature = "epoch229-hourly-window-98970796-retained-qualification");
const AFTER_PREDECESSOR: u8 = AFTER_OVERLAP + RETAINED_229 as u8;
const AFTER_SECOND_PREDECESSOR: u8 = AFTER_PREDECESSOR + EXTENDED_229 as u8;
const AFTER_THIRD_PREDECESSOR: u8 = AFTER_SECOND_PREDECESSOR + FOLLOWING_229 as u8;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
const BEFORE_REPAIR_VOTE: u8 = AFTER_THIRD_PREDECESSOR + 1;
const AFTER_FIRST_REPAIR: u8 = AFTER_THIRD_PREDECESSOR
    + 2 * cfg!(feature = "epoch229-hourly-window-98970796-bank98965860-qualification") as u8;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
const BEFORE_SECOND_REPAIR_PARENT: u8 = AFTER_FIRST_REPAIR + 1;
#[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
const BEFORE_SECOND_REPAIR_VOTE: u8 = BEFORE_SECOND_REPAIR_PARENT + 1;
const AFTER_REPAIRS: u8 = AFTER_FIRST_REPAIR
    + 3 * cfg!(feature = "epoch229-hourly-window-98970796-bank98966282-qualification") as u8;

const NEXT_229: bool = cfg!(feature = "epoch229-hourly-window-98978468-retained-qualification");
const AFTER_FOURTH_PREDECESSOR: u8 = AFTER_REPAIRS + NEXT_229 as u8;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
const BEFORE_THIRD_REPAIR_PARENT: u8 = AFTER_FOURTH_PREDECESSOR + 1;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
const BEFORE_THIRD_REPAIR_VOTE: u8 = BEFORE_THIRD_REPAIR_PARENT + 1;
const AFTER_THIRD_REPAIR: u8 = AFTER_FOURTH_PREDECESSOR
    + 3 * cfg!(feature = "epoch229-hourly-window-98978468-bank98971814-qualification") as u8;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
const BEFORE_FOURTH_REPAIR_PARENT: u8 = AFTER_THIRD_REPAIR + 1;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
const BEFORE_FOURTH_REPAIR_VOTE: u8 = BEFORE_FOURTH_REPAIR_PARENT + 1;
const AFTER_FOURTH_REPAIR: u8 = AFTER_THIRD_REPAIR
    + 3 * cfg!(feature = "epoch229-hourly-window-98978468-bank98972164-qualification") as u8;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
const BEFORE_FIFTH_REPAIR_PARENT: u8 = AFTER_FOURTH_REPAIR + 1;
#[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
const BEFORE_FIFTH_REPAIR_VOTE: u8 = BEFORE_FIFTH_REPAIR_PARENT + 1;
const AFTER_FIRST_COLD: u8 = AFTER_FOURTH_REPAIR
    + 3 * cfg!(feature = "epoch229-hourly-window-98978468-bank98975264-qualification") as u8
    + RETAINED_230 as u8 + EXTENDED_230 as u8 + NEXT_230 as u8
    + cfg!(feature = "epoch229-hourly-window-98994104-retained-qualification") as u8;
const BEFORE_TERMINAL: u8 = AFTER_FIRST_COLD
    + cfg!(feature = "epoch229-hourly-window-99001853-retained-qualification") as u8;

fn ledger_dir(root: &Path) -> std::path::PathBuf {
    root.join(if SIGNED_HOURLY { "ledger" } else { "output" })
}

#[cfg(any(
    original_entry_replay,
    feature = "epoch136-actual-input-diagnostic",
    feature = "epoch163-first-output128-diagnostic",
    feature = "epoch169-v1-5-8-diagnostic",
    feature = "epoch140-native-restore-diagnostic",
    feature = "epoch144-checkpoint-continuation-diagnostic",
    feature = "epoch144-native-restore-diagnostic",
    feature = "epoch203-checkpoint-continuation-diagnostic",
    feature = "epoch203-native-restore-diagnostic",
    feature = "epoch205-native-restore-diagnostic",
    feature = "epoch207-singleton-qualification",
    feature = "epoch213-checkpoint-continuation-diagnostic",
    feature = "epoch223-v1-6-20-prefix-qualification",
    feature = "epoch223-v1-6-25-qualification",
    feature = "epoch224-account-delta-diagnostic",
    feature = "epoch224-v1-6-25-diagnostic",
    feature = "epoch224-v1-6-25-qualification",
    feature = "epoch225-v1-6-25-diagnostic",
    feature = "epoch225-v1-6-25-qualification",
    feature = "epoch226-checkpoint-continuation-diagnostic",
    feature = "epoch228-called-program-demotion-qualification",
    feature = "epochs209-212-singleton-qualification",
))]
compile_error!("called-program demotion requires its own private parent build");

pub(crate) fn validate_worker_digest(actual: [u8; 32]) -> Result<(), String> {
    if actual == [0; 32] || WORKER_SHA != Some(sha256_hex_string(&actual).as_str()) {
        return Err(format!(
            "epoch {EPOCH} requires the candidate worker SHA-256 pinned at build time"
        ));
    }
    Ok(())
}

pub(crate) fn selected(range: &Range<u64>) -> bool {
    range.end == END + 1 && [BOOTSTRAP + 1, FIRST].contains(&range.start)
}

pub(crate) fn select(
    range: Range<u64>,
    focused: bool,
    allow: bool,
) -> Result<c::RuntimeSelection, String> {
    if !focused || !allow || !selected(&range) {
        return Err(format!(
            "epoch {EPOCH} demotion requires the exact focused replay range"
        ));
    }
    static DESCRIPTOR: OnceLock<c::RuntimeDescriptor> = OnceLock::new();
    let descriptor = DESCRIPTOR.get_or_init(|| {
        let mut value = c::SOLANA_V1_6_20_RUNTIME;
        value.identity.name = BACKEND;
        value.worker = Some(c::WorkerExecutable {
            identity: "jetstreamer-historical-worker-v1-6-20",
            environment_override: WORKER_ENV,
            default_manifest_relative_path: "/nonexistent/demotion-requires-bound-worker",
        });
        value
    });
    Ok(c::RuntimeSelection {
        backend: c::RuntimeBackend::SolanaV1_6_20,
        descriptor,
        admission: c::AdmissionLevel::Candidate,
    })
}

pub(crate) fn worker_profile(
    descriptor: &c::RuntimeDescriptor,
) -> Result<h::WorkerProfile, String> {
    if descriptor.identity.name != BACKEND
        || descriptor.identity.revision != c::SOLANA_V1_6_20_REVISION
        || descriptor
            .worker
            .is_none_or(|worker| worker.environment_override != WORKER_ENV)
    {
        return Err(format!("epoch {EPOCH} candidate worker identity differs"));
    }
    Ok(h::WorkerProfile {
        backend_id: BACKEND,
        ..h::SOLANA_V1_6_20_CANDIDATE
    })
}

pub(crate) fn entrypoint(args: &[String]) -> Result<(), String> {
    if args.len() == 1 && matches!(args[0].as_str(), "-h" | "--help" | CAPABILITY_ARG) {
        return Ok(());
    }
    if !args
        .first()
        .is_some_and(|epoch| EPOCH_ARGS.contains(&epoch.as_str()))
        || args.iter().filter(|arg| arg.starts_with("--")).any(|arg| {
            [
                "recover",
                "cohort",
                "continuation",
                "handoff",
                "inherited",
                "range-info",
                "epoch223",
                "epoch227",
                "epoch228",
                "export",
            ]
            .iter()
            .any(|option| arg.contains(option))
        })
    {
        return Err(format!(
            "epoch {EPOCH} requires its focused private entrypoint"
        ));
    }
    Ok(())
}

pub(crate) fn launch(
    first: u64,
    last: u64,
    qualification: Option<QualificationPlan>,
    incompatible_mode: bool,
    paths: Option<(&Path, &Path, &Path)>,
) -> Result<(), String> {
    let exact_plan = qualification.is_some_and(|p| {
        (
            p.epoch,
            p.bootstrap_slot,
            p.replay_start,
            p.output_slot_start,
            p.end_inclusive,
        ) == (EPOCH, BOOTSTRAP, BOOTSTRAP + 1, FIRST, END)
    });
    if (first, last) != (EPOCH, EPOCH) || !exact_plan || incompatible_mode {
        return Err(format!(
            "epoch {EPOCH} candidate requires its exact cold-through-root invocation"
        ));
    }
    let (ledger, output, scratch) =
        paths.ok_or_else(|| format!("explicit private epoch {EPOCH} paths required"))?;
    let root = Path::new(RUN_ROOT);
    let ledger_path = ledger_dir(root);
    let scratch_path = if SEPARATE_SCRATCH {
        root.join("scratch")
    } else {
        ledger_path.clone()
    };
    if ledger != ledger_path
        || scratch != scratch_path
        || output != root.join("output").join(OUTPUT)
    {
        return Err(format!(
            "epoch {EPOCH} requires the guarded ledger, scratch and output"
        ));
    }
    Ok(())
}

pub(crate) fn fresh_filesystem(ledger: &Path) -> Result<(), String> {
    let root = Path::new(RUN_ROOT);
    let state = root.join("state");
    if std::env::var_os(crate::PRIVATE_RUN_ROOT_ENV).as_deref() != Some(state.as_os_str()) {
        return Err(format!(
            "epoch {EPOCH} requires the guarded private run state"
        ));
    }
    let indexes = ledger.join("compact-indexes");
    let index_epochs = if VOTE_BOUNDARY || HOURLY_230 || cfg!(feature = "epoch229-hourly-window-98986209-bank98979572-qualification") {
        EPOCH..=EPOCH
    } else if cfg!(feature = "epoch230-final-tail-demotion-qualification") {
        EPOCH..=EPOCH + 1
    } else {
        EPOCH - 1..=EPOCH
    };
    let scratch = root.join("scratch");
    let output = root.join("output");
    let index_dirs = index_epochs.map(|epoch| indexes.join(epoch.to_string()));
    let dirs = [root, ledger, state.as_path(), indexes.as_path()]
        .into_iter()
        .map(Path::to_path_buf)
        .chain(index_dirs)
        .chain(SEPARATE_SCRATCH.then(|| scratch.clone()))
        .chain(SIGNED_HOURLY.then(|| output.clone()));
    for path in dirs {
        let metadata = std::fs::symlink_metadata(&path).map_err(|error| error.to_string())?;
        let owner = unsafe { libc::geteuid() };
        let private = metadata.uid() == owner && metadata.mode() & 0o077 == 0;
        // The hourly split guard binds the root-owned index tree read-only under a
        // private run root. Its ledger and index directories may be searchable.
        let hourly_input = SIGNED_HOURLY
            && metadata.mode() & 0o022 == 0
            && ((path == ledger && metadata.uid() == owner)
                || (path.starts_with(&indexes) && metadata.uid() == 0));
        if !metadata.is_dir()
            || !(private || hourly_input)
            || path.canonicalize().map_err(|error| error.to_string())? != path
        {
            return Err(format!(
                "epoch {EPOCH} requires a protected directory at {}",
                path.display()
            ));
        }
    }
    let genesis = ledger.join("genesis.tar.bz2");
    let metadata = std::fs::symlink_metadata(&genesis).map_err(|error| error.to_string())?;
    if !metadata.is_file() || metadata.mode() & 0o222 != 0 {
        return Err(format!(
            "epoch {EPOCH} requires the prebound read-only genesis"
        ));
    }
    #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
    let hourly_inputs = [
        ledger.join(format!("snapshot-{BOOTSTRAP}-{BOOT_ACCOUNTS}.tar.zst")),
        ledger.join("historical-worker"),
    ];
    #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
    for input in &hourly_inputs {
        let metadata = std::fs::symlink_metadata(input).map_err(|error| error.to_string())?;
        if !metadata.is_file() || metadata.mode() & 0o222 != 0 {
            return Err(format!(
                "epoch {EPOCH} requires a prebound read-only {}",
                input.display()
            ));
        }
    }
    for entry in std::fs::read_dir(ledger).map_err(|error| error.to_string())? {
        let entry = entry.map_err(|error| error.to_string())?;
        #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
        if hourly_inputs.contains(&entry.path()) {
            continue;
        }
        if entry.path() != genesis && entry.path() != indexes {
            return Err(format!(
                "epoch {EPOCH} refuses existing output {}",
                entry.path().display()
            ));
        }
    }
    if std::fs::read_dir(state)
        .map_err(|error| error.to_string())?
        .next()
        .is_some()
    {
        return Err(format!("epoch {EPOCH} refuses occupied private run state"));
    }
    if SIGNED_HOURLY
        && std::fs::read_dir(output)
            .map_err(|error| error.to_string())?
            .next()
            .is_some()
    {
        return Err(format!("epoch {EPOCH} refuses occupied output"));
    }
    if SEPARATE_SCRATCH
        && std::fs::read_dir(scratch)
            .map_err(|error| error.to_string())?
            .next()
            .is_some()
    {
        return Err(format!("epoch {EPOCH} refuses occupied replay scratch"));
    }
    Ok(())
}

pub(crate) fn expectations(
    expected: BTreeMap<u64, BankHashExpectation>,
    plan: QualificationPlan,
    snapshot: &Path,
    bootstrap: c::BootstrapState,
) -> Result<BTreeMap<u64, BankHashExpectation>, String> {
    let boot = BankHashExpectation::LegacyAccountsHash(
        BOOT_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
    );
    let terminal = BankHashExpectation::LegacyAccountsHash(
        TERMINAL_ACCOUNTS
            .parse()
            .map_err(|error| format!("{error}"))?,
    );
    #[cfg(feature = "epoch230-final-tail-demotion-qualification")]
    {
        let canonical = BankHashExpectation::LegacyAccountsHash(
            EPOCH230_ROOT
                .1
                .parse()
                .map_err(|error| format!("{error}"))?,
        );
        if expected.get(&EPOCH230_ROOT.0) != Some(&canonical) {
            return Err(
                "epoch 230 requires its registered checkpoint during final-tail replay".into(),
            );
        }
    }
    #[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
    {
        let overlap = BankHashExpectation::LegacyAccountsHash(
            OVERLAP_ACCOUNTS
                .parse()
                .map_err(|error| format!("{error}"))?,
        );
        if expected.get(&OVERLAP_SLOT) != Some(&overlap) {
            return Err("epoch 229 requires its verified overlap checkpoint".into());
        }
    }
    let root_count = if cfg!(any(
        feature = "epoch230-final-tail-demotion-qualification",
        feature = "epoch229-hourly-window-98947808-qualification",
    )) {
        3
    } else {
        2
    };
    #[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
    {
        let predecessor = BankHashExpectation::LegacyAccountsHash(
            PREDECESSOR_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&PREDECESSOR_SLOT) != Some(&predecessor) {
            return Err("epoch 229 requires its verified predecessor checkpoint".into());
        }
    }
    #[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
    {
        let predecessor = BankHashExpectation::LegacyAccountsHash(
            SECOND_PREDECESSOR_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&SECOND_PREDECESSOR_SLOT) != Some(&predecessor) {
            return Err("epoch 229 requires its second verified predecessor checkpoint".into());
        }
    }
    #[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
    {
        let predecessor = BankHashExpectation::LegacyAccountsHash(
            THIRD_PREDECESSOR_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&THIRD_PREDECESSOR_SLOT) != Some(&predecessor) {
            return Err("epoch 229 requires its third verified predecessor checkpoint".into());
        }
    }
    #[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
    {
        let predecessor = BankHashExpectation::LegacyAccountsHash(
            FOURTH_PREDECESSOR_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&FOURTH_PREDECESSOR_SLOT) != Some(&predecessor) {
            return Err("epoch 229 requires its fourth verified predecessor checkpoint".into());
        }
    }
    #[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
    {
        let retained = BankHashExpectation::LegacyAccountsHash(
            RETAINED_COLD_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&RETAINED_COLD_CHECKPOINT) != Some(&retained) {
            return Err("epoch 229 requires its verified checkpoint at 98986209".into());
        }
    }
    #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
    {
        let retained = BankHashExpectation::LegacyAccountsHash(
            SECOND_COLD_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&SECOND_COLD_CHECKPOINT) != Some(&retained) {
            return Err("epoch 229 requires its verified checkpoint at 98994104".into());
        }
    }
    let root_count = root_count
        + usize::from(cfg!(feature = "epoch229-hourly-window-98994104-retained-qualification"))
        + usize::from(cfg!(feature = "epoch229-hourly-window-99001853-retained-qualification"))
        + usize::from(RETAINED_229) + usize::from(EXTENDED_229)
        + usize::from(FOLLOWING_229) + usize::from(NEXT_229)
        + usize::from(RETAINED_230) + usize::from(EXTENDED_230) + usize::from(NEXT_230);
    #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
    if RETAINED_230 {
        let predecessor =
            BankHashExpectation::LegacyAccountsHash(RETAINED_ACCOUNTS.parse().map_err(|error| format!("{error}"))?);
        if expected.get(&RETAINED_CHECKPOINT) != Some(&predecessor) {
            return Err("epoch 230 requires its verified retained checkpoint".into());
        }
    }
    #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
    if EXTENDED_230 {
        let predecessor = BankHashExpectation::LegacyAccountsHash(
            SECOND_RETAINED_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&SECOND_RETAINED_CHECKPOINT) != Some(&predecessor) {
            return Err("epoch 230 requires its verified checkpoint at 99618434".into());
        }
    }
    #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
    if NEXT_230 {
        let predecessor = BankHashExpectation::LegacyAccountsHash(
            THIRD_RETAINED_ACCOUNTS.parse().map_err(|error| format!("{error}"))?,
        );
        if expected.get(&THIRD_RETAINED_CHECKPOINT) != Some(&predecessor) {
            return Err("epoch 230 requires its verified checkpoint at 99625903".into());
        }
    }
    if (plan.bootstrap_slot, plan.end_inclusive) != (BOOTSTRAP, END)
        || crate::snapshot_path_expectation(snapshot, bootstrap)? != (BOOTSTRAP, boot)
        || expected.len() != root_count
        || expected.get(&BOOTSTRAP) != Some(&boot)
        || expected.get(&END) != Some(&terminal)
    {
        return Err(format!(
            "epoch {EPOCH} requires the {root_count} independently pinned snapshot roots"
        ));
    }
    Ok(expected)
}

pub(crate) fn bind_initialization(
    mut initialization: h::HistoricalInitialization,
) -> Result<h::HistoricalInitialization, String> {
    let h::HistoricalInitialization::SnapshotArchive(snapshot) = &mut initialization else {
        return Err(format!("epoch {EPOCH} requires the exact cold snapshot"));
    };
    if snapshot.expected_slot != BOOTSTRAP
        || Hash::new_from_array(snapshot.expected_accounts_hash).to_string() != BOOT_ACCOUNTS
    {
        return Err(format!("epoch {EPOCH} cold snapshot commitment differs"));
    }
    let mut sha256 = [0; 32];
    for (index, byte) in sha256.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&SNAPSHOT_SHA[index * 2..index * 2 + 2], 16)
            .map_err(|error| error.to_string())?;
    }
    snapshot.expected_archive_sha256 = Some(sha256);
    snapshot.expected_archive_size = Some(SNAPSHOT_BYTES);
    Ok(initialization)
}

pub(crate) fn validate_initialized(client: &h::HistoricalRuntimeClient) -> Result<(), String> {
    validate_worker_digest(client.executable_sha256())?;
    let initialization = client.initialized();
    if initialization.source != h::HistoricalInitializedSource::SnapshotArchive
        || initialization.slot != BOOTSTRAP
        || initialization.ticks_per_slot != 64
        || initialization.next_write_version != BOOT_WRITE_VERSION
    {
        return Err(format!("epoch {EPOCH} cold worker initialization differs"));
    }
    Ok(())
}

#[derive(Default)]
pub(crate) struct Verification {
    stage: AtomicU8,
}

impl Verification {
    fn advance(&self, previous: u8, next: u8) -> Result<(), String> {
        self.stage
            .compare_exchange(previous, next, Ordering::SeqCst, Ordering::SeqCst)
            .map(|_| ())
            .map_err(|actual| {
                format!(
                    "epoch {EPOCH} qualification stage {actual} differs from expected {previous}"
                )
            })
    }

    pub(crate) fn outcomes(
        &self,
        entry: &ReadyEntry,
        outcomes: &[h::HistoricalTransactionOutcome],
    ) -> Result<(), String> {
        #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
        let vote = (entry.slot == DIVERGENT_SLOT + 1 && entry.entry_index == VOTE_ENTRY)
            .then_some((VOTE_INDEX, VOTE_WIRE, AFTER_DIVERGENT_BANK));
        #[cfg(not(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification")))]
        let vote = None;
        #[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
        let vote = vote.or_else(|| {
            (entry.slot == REPAIR_PARENT_SLOT + 1 && entry.entry_index == REPAIR_VOTE_ENTRY)
                .then_some((REPAIR_VOTE_INDEX, REPAIR_VOTE_WIRE, BEFORE_REPAIR_VOTE))
        });
        #[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
        let vote = vote.or_else(|| {
            (entry.slot == SECOND_REPAIR_PARENT_SLOT + 1 && entry.entry_index == SECOND_REPAIR_VOTE_ENTRY)
                .then_some((
                    SECOND_REPAIR_VOTE_INDEX,
                    SECOND_REPAIR_VOTE_WIRE,
                    BEFORE_SECOND_REPAIR_VOTE,
                ))
        });
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
        let vote = vote.or_else(|| {
            (entry.slot == THIRD_REPAIR_PARENT_SLOT + 1 && entry.entry_index == THIRD_REPAIR_VOTE_ENTRY)
                .then_some((
                    THIRD_REPAIR_VOTE_INDEX,
                    THIRD_REPAIR_VOTE_WIRE,
                    BEFORE_THIRD_REPAIR_VOTE,
                ))
        });
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
        let vote = vote.or_else(|| {
            (entry.slot == FOURTH_REPAIR_PARENT_SLOT + 1 && entry.entry_index == FOURTH_REPAIR_VOTE_ENTRY)
                .then_some((
                    FOURTH_REPAIR_VOTE_INDEX,
                    FOURTH_REPAIR_VOTE_WIRE,
                    BEFORE_FOURTH_REPAIR_VOTE,
                ))
        });
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
        let vote = vote.or_else(|| {
            (entry.slot == FIFTH_REPAIR_PARENT_SLOT + 1 && entry.entry_index == FIFTH_REPAIR_VOTE_ENTRY)
                .then_some((
                    FIFTH_REPAIR_VOTE_INDEX,
                    FIFTH_REPAIR_VOTE_WIRE,
                    BEFORE_FIFTH_REPAIR_VOTE,
                ))
        });
        let Some((index, wire, stage)) = vote.or_else(|| {
            (entry.slot == DIVERGENT_SLOT).then_some((
                TRANSACTION_INDEX,
                WIRE,
                BEFORE_SIGNED_TRANSACTION,
            ))
        }) else {
            return Ok(());
        };
        let Some(offset) = index.checked_sub(entry.start_index) else {
            return Ok(());
        };
        let Some(transaction) = entry.txs.get(offset) else {
            return Ok(());
        };
        let actual = outcomes
            .get(offset)
            .ok_or("called-program demotion outcome missing")?;
        if transaction.expected_status != Some(Ok(()))
            || actual.signature
                != transaction
                    .tx
                    .signatures
                    .first()
                    .map(|signature| *signature.as_array())
            || actual.error.is_some()
            || actual.fee != 5_000
            || bincode::serialize(&transaction.tx).map_err(|error| error.to_string())? != wire
        {
            return Err(format!(
                "epoch {EPOCH} transaction {index} differs from its signed successful record"
            ));
        }
        self.advance(stage, stage + 1)?;
        log::info!(
            "epoch {EPOCH} verified exact signed transaction {index} at slot {}",
            entry.slot
        );
        Ok(())
    }

    pub(crate) fn checkpoint(&self, checkpoint: &h::HistoricalCheckpoint) -> Result<(), String> {
        let accounts = Hash::new_from_array(checkpoint.accounts_hash);
        let bank = Hash::new_from_array(checkpoint.bank_hash);
        match checkpoint.slot {
            BOOTSTRAP => {
                if !checkpoint.slot_complete
                    || !checkpoint.writes.is_empty()
                    || accounts.to_string() != BOOT_ACCOUNTS
                    || bank.to_string() != BOOT_BANK
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != BOOT_POH
                    || checkpoint.capitalization != BOOT_CAPITALIZATION
                    || checkpoint.transaction_count != BOOT_TRANSACTIONS
                    || checkpoint.tick_height != BOOT_TICK_HEIGHT
                    || checkpoint.next_write_version != BOOT_WRITE_VERSION
                {
                    return Err(format!(
                        "epoch {EPOCH} candidate differs from the pinned cold checkpoint"
                    ));
                }
                self.advance(0, 1)?;
            }
            #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
            slot if slot == DIVERGENT_SLOT - 1 => {
                if !checkpoint.slot_complete || bank.to_string() != PRIOR_BANK {
                    return Err(format!(
                        "epoch {EPOCH} prior Bank {slot} is {bank}, expected {PRIOR_BANK}"
                    ));
                }
                #[cfg(any(feature = "epoch230-hourly-transaction-demotion-qualification", feature = "epoch229-hourly-window-98986209-bank98979572-qualification"))]
                if Hash::new_from_array(checkpoint.last_blockhash).to_string() != PRIOR_POH {
                    return Err(format!("epoch {EPOCH} predecessor PoH differs from the finalized block"));
                }
                self.advance(1, BEFORE_SIGNED_TRANSACTION)?;
            }
            DIVERGENT_SLOT => {
                if !checkpoint.slot_complete || bank.to_string() != DIVERGENT_BANK {
                    return Err(format!(
                        "epoch {EPOCH} bank hash at {DIVERGENT_SLOT} is {bank}, expected {DIVERGENT_BANK}"
                    ));
                }
                #[cfg(any(feature = "epoch230-hourly-transaction-demotion-qualification", feature = "epoch229-hourly-window-98986209-bank98979572-qualification"))]
                if Hash::new_from_array(checkpoint.last_blockhash).to_string() != DIVERGENT_POH {
                    return Err(format!("epoch {EPOCH} repaired Bank PoH differs from the finalized block"));
                }
                self.advance(BEFORE_SIGNED_TRANSACTION + 1, AFTER_DIVERGENT_BANK)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
            OVERLAP_SLOT => {
                if !checkpoint.slot_complete
                    || accounts.to_string() != OVERLAP_ACCOUNTS
                    || bank.to_string() != OVERLAP_BANK
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != OVERLAP_POH
                    || checkpoint.capitalization != OVERLAP_CAPITALIZATION
                    || checkpoint.transaction_count != OVERLAP_TRANSACTIONS
                    || checkpoint.tick_height != OVERLAP_TICK_HEIGHT
                    || checkpoint.next_write_version != OVERLAP_WRITE_VERSION
                {
                    return Err("epoch 229 candidate differs from the verified overlap checkpoint".into());
                }
                self.advance(BEFORE_OVERLAP, AFTER_OVERLAP)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
            PREDECESSOR_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != PREDECESSOR_BANK
                    || accounts.to_string() != PREDECESSOR_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != PREDECESSOR_POH
                    || checkpoint.capitalization != 505_326_699_565_731_273
                    || checkpoint.transaction_count != 30_419_491_007
                    || checkpoint.tick_height != 6_332_659_776
                    || checkpoint.next_write_version != 114_707_838_428
                {
                    return Err("epoch 229 retained replay differs from its verified predecessor".into());
                }
                self.advance(AFTER_OVERLAP, AFTER_PREDECESSOR)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
            SECOND_PREDECESSOR_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != SECOND_PREDECESSOR_BANK
                    || accounts.to_string() != SECOND_PREDECESSOR_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != SECOND_PREDECESSOR_POH
                    || checkpoint.capitalization != SECOND_PREDECESSOR_CAPITALIZATION
                    || checkpoint.transaction_count != SECOND_PREDECESSOR_TRANSACTIONS
                    || checkpoint.tick_height != SECOND_PREDECESSOR_TICK_HEIGHT
                    || checkpoint.next_write_version != SECOND_PREDECESSOR_WRITE_VERSION
                {
                    return Err("epoch 229 retained replay differs from its second verified predecessor".into());
                }
                self.advance(AFTER_PREDECESSOR, AFTER_SECOND_PREDECESSOR)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
            THIRD_PREDECESSOR_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != THIRD_PREDECESSOR_BANK
                    || accounts.to_string() != THIRD_PREDECESSOR_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != THIRD_PREDECESSOR_POH
                    || checkpoint.capitalization != THIRD_PREDECESSOR_CAPITALIZATION
                    || checkpoint.transaction_count != THIRD_PREDECESSOR_TRANSACTIONS
                    || checkpoint.tick_height != THIRD_PREDECESSOR_TICK_HEIGHT
                    || checkpoint.next_write_version != THIRD_PREDECESSOR_WRITE_VERSION
                {
                    return Err("epoch 229 retained replay differs from its third verified predecessor".into());
                }
                self.advance(AFTER_SECOND_PREDECESSOR, AFTER_THIRD_PREDECESSOR)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
            REPAIR_PARENT_SLOT => {
                if !checkpoint.slot_complete || bank.to_string() != REPAIR_PARENT_BANK {
                    return Err(format!(
                        "epoch 229 repair Bank at {REPAIR_PARENT_SLOT} is {bank}, expected {REPAIR_PARENT_BANK}"
                    ));
                }
                self.advance(AFTER_THIRD_PREDECESSOR, BEFORE_REPAIR_VOTE)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
            slot if slot == SECOND_REPAIR_PARENT_SLOT - 1 => {
                if !checkpoint.slot_complete || bank.to_string() != SECOND_REPAIR_PRIOR_BANK {
                    return Err(format!(
                        "epoch 229 Bank before the second repair at {slot} is {bank}, expected {SECOND_REPAIR_PRIOR_BANK}"
                    ));
                }
                self.advance(AFTER_FIRST_REPAIR, BEFORE_SECOND_REPAIR_PARENT)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
            SECOND_REPAIR_PARENT_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != SECOND_REPAIR_PARENT_BANK
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != SECOND_REPAIR_PARENT_POH
                {
                    return Err(format!(
                        "epoch 229 second repair checkpoint at {SECOND_REPAIR_PARENT_SLOT} does not match its signed Bank and finalized PoH, Bank {bank}"
                    ));
                }
                self.advance(BEFORE_SECOND_REPAIR_PARENT, BEFORE_SECOND_REPAIR_VOTE)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
            FOURTH_PREDECESSOR_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != FOURTH_PREDECESSOR_BANK
                    || accounts.to_string() != FOURTH_PREDECESSOR_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != FOURTH_PREDECESSOR_POH
                    || checkpoint.capitalization != FOURTH_PREDECESSOR_CAPITALIZATION
                    || checkpoint.transaction_count != FOURTH_PREDECESSOR_TRANSACTIONS
                    || checkpoint.tick_height != FOURTH_PREDECESSOR_TICK_HEIGHT
                    || checkpoint.next_write_version != FOURTH_PREDECESSOR_WRITE_VERSION
                {
                    return Err("epoch 229 retained replay differs from its fourth verified predecessor".into());
                }
                self.advance(AFTER_REPAIRS, AFTER_FOURTH_PREDECESSOR)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
            slot if slot == THIRD_REPAIR_PARENT_SLOT - 1 => {
                if !checkpoint.slot_complete || bank.to_string() != THIRD_REPAIR_PRIOR_BANK {
                    return Err(format!(
                        "epoch 229 Bank before the third repair at {slot} is {bank}, expected {THIRD_REPAIR_PRIOR_BANK}"
                    ));
                }
                self.advance(AFTER_FOURTH_PREDECESSOR, BEFORE_THIRD_REPAIR_PARENT)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
            THIRD_REPAIR_PARENT_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != THIRD_REPAIR_PARENT_BANK
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != THIRD_REPAIR_PARENT_POH
                {
                    return Err(format!(
                        "epoch 229 third repair checkpoint at {THIRD_REPAIR_PARENT_SLOT} does not match its signed Bank and finalized PoH, Bank {bank}"
                    ));
                }
                self.advance(BEFORE_THIRD_REPAIR_PARENT, BEFORE_THIRD_REPAIR_VOTE)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
            slot if slot == FOURTH_REPAIR_PARENT_SLOT - 1 => {
                if !checkpoint.slot_complete || bank.to_string() != FOURTH_REPAIR_PRIOR_BANK {
                    return Err(format!(
                        "epoch 229 Bank before the fourth repair at {slot} is {bank}, expected {FOURTH_REPAIR_PRIOR_BANK}"
                    ));
                }
                self.advance(AFTER_THIRD_REPAIR, BEFORE_FOURTH_REPAIR_PARENT)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
            FOURTH_REPAIR_PARENT_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != FOURTH_REPAIR_PARENT_BANK
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != FOURTH_REPAIR_PARENT_POH
                {
                    return Err(format!(
                        "epoch 229 fourth repair checkpoint at {FOURTH_REPAIR_PARENT_SLOT} does not match its signed Bank and finalized PoH, Bank {bank}"
                    ));
                }
                self.advance(BEFORE_FOURTH_REPAIR_PARENT, BEFORE_FOURTH_REPAIR_VOTE)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
            slot if slot == FIFTH_REPAIR_PARENT_SLOT - 1 => {
                if !checkpoint.slot_complete || bank.to_string() != FIFTH_REPAIR_PRIOR_BANK {
                    return Err(format!(
                        "epoch 229 Bank before the fifth repair at {slot} is {bank}, expected {FIFTH_REPAIR_PRIOR_BANK}"
                    ));
                }
                self.advance(AFTER_FOURTH_REPAIR, BEFORE_FIFTH_REPAIR_PARENT)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
            FIFTH_REPAIR_PARENT_SLOT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != FIFTH_REPAIR_PARENT_BANK
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != FIFTH_REPAIR_PARENT_POH
                {
                    return Err(format!(
                        "epoch 229 fifth repair checkpoint at {FIFTH_REPAIR_PARENT_SLOT} does not match its signed Bank and finalized PoH, Bank {bank}"
                    ));
                }
                self.advance(BEFORE_FIFTH_REPAIR_PARENT, BEFORE_FIFTH_REPAIR_VOTE)?;
            }
            #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
            RETAINED_CHECKPOINT if RETAINED_230 => {
                if !checkpoint.slot_complete
                    || bank.to_string() != RETAINED_BANK
                    || accounts.to_string() != RETAINED_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != RETAINED_POH
                    || checkpoint.capitalization != RETAINED_CAPITALIZATION
                    || checkpoint.transaction_count != RETAINED_TRANSACTIONS
                    || checkpoint.tick_height != RETAINED_TICK_HEIGHT
                    || checkpoint.writes.len() != RETAINED_WRITE_COUNT
                    || checkpoint.next_write_version != RETAINED_NEXT_WRITE_VERSION
                {
                    return Err("epoch 230 retained replay differs at checkpoint 99610874".into());
                }
                let next = BEFORE_TERMINAL - EXTENDED_230 as u8 - NEXT_230 as u8;
                self.advance(next - 1, next)?;
            }
            #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
            SECOND_RETAINED_CHECKPOINT if EXTENDED_230 => {
                if !checkpoint.slot_complete
                    || bank.to_string() != SECOND_RETAINED_BANK
                    || accounts.to_string() != SECOND_RETAINED_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != SECOND_RETAINED_POH
                    || checkpoint.capitalization != SECOND_RETAINED_CAPITALIZATION
                    || checkpoint.transaction_count != SECOND_RETAINED_TRANSACTIONS
                    || checkpoint.tick_height != SECOND_RETAINED_TICK_HEIGHT
                    || checkpoint.writes.len() != SECOND_RETAINED_WRITE_COUNT
                    || checkpoint.next_write_version != SECOND_RETAINED_NEXT_WRITE_VERSION
                {
                    return Err("epoch 230 retained replay differs at checkpoint 99618434".into());
                }
                let next = BEFORE_TERMINAL - NEXT_230 as u8;
                self.advance(next - 1, next)?;
            }
            #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
            THIRD_RETAINED_CHECKPOINT if NEXT_230 => {
                if !checkpoint.slot_complete
                    || bank.to_string() != THIRD_RETAINED_BANK
                    || accounts.to_string() != THIRD_RETAINED_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != THIRD_RETAINED_POH
                    || checkpoint.capitalization != THIRD_RETAINED_CAPITALIZATION
                    || checkpoint.transaction_count != THIRD_RETAINED_TRANSACTIONS
                    || checkpoint.tick_height != THIRD_RETAINED_TICK_HEIGHT
                    || checkpoint.writes.len() != THIRD_RETAINED_WRITE_COUNT
                    || checkpoint.next_write_version != THIRD_RETAINED_NEXT_WRITE_VERSION
                {
                    return Err("epoch 230 retained replay differs at checkpoint 99625903".into());
                }
                self.advance(BEFORE_TERMINAL - 1, BEFORE_TERMINAL)?;
            }
            #[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
            RETAINED_COLD_CHECKPOINT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != RETAINED_COLD_BANK
                    || accounts.to_string() != RETAINED_COLD_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != RETAINED_COLD_POH
                    || checkpoint.capitalization != RETAINED_COLD_CAPITALIZATION
                    || checkpoint.transaction_count != RETAINED_COLD_TRANSACTIONS
                    || checkpoint.tick_height != RETAINED_COLD_TICK_HEIGHT
                    || checkpoint.writes.len() != RETAINED_COLD_WRITE_COUNT
                    || checkpoint.next_write_version != RETAINED_COLD_NEXT_WRITE_VERSION
                {
                    return Err("epoch 229 retained replay differs at checkpoint 98986209".into());
                }
                self.advance(AFTER_FIRST_COLD - 1, AFTER_FIRST_COLD)?;
            }
            #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
            SECOND_COLD_CHECKPOINT => {
                if !checkpoint.slot_complete
                    || bank.to_string() != SECOND_COLD_BANK
                    || accounts.to_string() != SECOND_COLD_ACCOUNTS
                    || Hash::new_from_array(checkpoint.last_blockhash).to_string() != SECOND_COLD_POH
                    || checkpoint.capitalization != SECOND_COLD_CAPITALIZATION
                    || checkpoint.transaction_count != SECOND_COLD_TRANSACTIONS
                    || checkpoint.tick_height != SECOND_COLD_TICK_HEIGHT
                    || checkpoint.writes.len() != SECOND_COLD_WRITE_COUNT
                    || checkpoint.next_write_version != SECOND_COLD_NEXT_WRITE_VERSION
                {
                    return Err("epoch 229 retained replay differs at checkpoint 98994104".into());
                }
                self.advance(AFTER_FIRST_COLD, BEFORE_TERMINAL)?;
            }
            END => {
                #[cfg(any(feature = "epoch229-hourly-window-98947808-qualification", feature = "epoch230-hourly-transaction-demotion-qualification", feature = "epoch229-hourly-window-98986209-bank98979572-qualification"))]
                if Hash::new_from_array(checkpoint.last_blockhash).to_string() != TERMINAL_POH {
                    return Err(format!("epoch {EPOCH} terminal PoH differs from the finalized block"));
                }
                if !checkpoint.slot_complete || accounts.to_string() != TERMINAL_ACCOUNTS {
                    return Err(format!(
                        "epoch {EPOCH} candidate differs from the pinned terminal root"
                    ));
                }
                self.advance(BEFORE_TERMINAL, BEFORE_TERMINAL + 1)?;
            }
            _ => {}
        }
        Ok(())
    }

    pub(crate) fn require_natural_close(
        &self,
        outcome: h::HistoricalShutdownOutcome,
    ) -> Result<(), String> {
        if self.stage.load(Ordering::SeqCst) != BEFORE_TERMINAL + 1 {
            return Err(format!(
                "epoch {EPOCH} qualification ended before the terminal root passed"
            ));
        }
        match outcome {
            h::HistoricalShutdownOutcome::Reaped { forced: false, .. } => Ok(()),
            other => Err(format!(
                "epoch {EPOCH} candidate did not exit naturally: {other:?}"
            )),
        }
    }
}

pub(crate) fn capability() -> Result<serde_json::Value, String> {
    let selection = select(FIRST..END + 1, true, true)?;
    worker_profile(selection.descriptor)?;
    let executable = crate::configured_historical_worker_executable(selection.descriptor)?;
    let actual = h::measure_executable_sha256(&executable).map_err(|error| error.to_string())?;
    validate_worker_digest(actual)?;
    Ok(serde_json::json!({
        "schema": CAPABILITY_SCHEMA,
        "epoch": EPOCH,
        "runtime_profile": BACKEND,
        "worker_executable": executable,
        "worker_sha256": WORKER_SHA,
        "bootstrap_slot": BOOTSTRAP,
        "output_slot_start": FIRST,
        "bank_hash_slot": DIVERGENT_SLOT,
        "terminal_slot": END,
        "run_root": RUN_ROOT,
        "output_leaf": OUTPUT,
        "worker_spawned": false,
        "publication_authorized": false,
        "runtime_promotion_authorized": false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_foreign_cli_and_mismatched_work_paths() {
        assert!(entrypoint(&["--help".into()]).is_ok());
        assert!(entrypoint(&[CAPABILITY_ARG.into()]).is_ok());
        assert!(entrypoint(&["201".into()]).is_err());
        assert!(entrypoint(&[EPOCH.to_string(), "--checkpoint-export=anything".into()]).is_err());

        let expected = QualificationPlan {
            epoch: EPOCH,
            bootstrap_slot: BOOTSTRAP,
            replay_start: BOOTSTRAP + 1,
            output_slot_start: FIRST,
            end_inclusive: END,
        };
        let ledger = ledger_dir(Path::new(RUN_ROOT));
        let output = Path::new(RUN_ROOT).join("output").join(OUTPUT);
        let scratch = if SEPARATE_SCRATCH {
            Path::new(RUN_ROOT).join("scratch")
        } else {
            ledger.clone()
        };
        let paths = Some((ledger.as_path(), output.as_path(), scratch.as_path()));
        assert!(launch(EPOCH, EPOCH, Some(expected), false, paths).is_ok());
        assert!(launch(EPOCH, EPOCH + 1, Some(expected), false, paths).is_err());
        assert!(launch(EPOCH, EPOCH, Some(expected), true, paths).is_err());
        let earlier_end = QualificationPlan {
            end_inclusive: DIVERGENT_SLOT,
            ..expected
        };
        assert!(launch(EPOCH, EPOCH, Some(earlier_end), false, paths).is_err());
        assert!(
            launch(
                EPOCH,
                EPOCH,
                Some(expected),
                false,
                Some((&ledger, &output, Path::new("/tmp")))
            )
            .is_err()
        );
        assert!(select(FIRST..END + 1, true, true).is_ok());
        assert!(select(FIRST..END + 1, false, true).is_err());
        assert!(select(FIRST..END + 1, true, false).is_err());
        assert!(worker_profile(&c::SOLANA_V1_6_20_RUNTIME).is_err());
    }

    #[cfg(feature = "epoch230-final-tail-demotion-qualification")]
    #[test]
    fn final_tail_scope_covers_230_and_requires_its_registered_root() {
        assert!(entrypoint(&["230".into()]).is_ok());
        assert!(entrypoint(&["231".into()]).is_err());
        let name = format!("snapshot-{BOOTSTRAP}-{BOOT_ACCOUNTS}.tar.zst");
        let snapshot = Path::new(&name);
        let q = crate::qualification_plan(
            230,
            230,
            Some(END),
            Some(true),
            Some(snapshot),
            Some(Path::new("epoch-hashes.txt")),
            Some(Path::new(OUTPUT)),
        )
        .unwrap()
        .unwrap();
        assert_eq!(q.output_slot_start, 99_791_405);
        assert_eq!(99_791_999 - q.output_slot_start + 1, 595);
        assert_eq!(q.end_inclusive, 99_803_089);
        let roots = [
            (BOOTSTRAP, BOOT_ACCOUNTS),
            EPOCH230_ROOT,
            (END, TERMINAL_ACCOUNTS),
        ]
        .into_iter()
        .map(|(slot, hash)| {
            (
                slot,
                BankHashExpectation::LegacyAccountsHash(hash.parse().unwrap()),
            )
        })
        .collect::<BTreeMap<_, _>>();
        let bootstrap = c::SOLANA_V1_6_20_RUNTIME.bootstrap;
        assert!(expectations(roots.clone(), q, snapshot, bootstrap).is_ok());
        let mut incomplete = roots;
        incomplete.remove(&EPOCH230_ROOT.0);
        assert!(expectations(incomplete, q, snapshot, bootstrap).is_err());
    }

    #[cfg(feature = "epoch229-hourly-window-98986209-bank98979572-qualification")]
    #[test]
    fn cold_98979572_requires_the_exact_checkpoint_pair() {
        let snapshot = format!("snapshot-{BOOTSTRAP}-{BOOT_ACCOUNTS}.tar.zst");
        let plan = QualificationPlan {
            epoch: EPOCH,
            bootstrap_slot: BOOTSTRAP,
            replay_start: FIRST,
            output_slot_start: FIRST,
            end_inclusive: END,
        };
        let roots = [
            (BOOTSTRAP, BOOT_ACCOUNTS),
            #[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
            (RETAINED_COLD_CHECKPOINT, RETAINED_COLD_ACCOUNTS),
            #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
            (SECOND_COLD_CHECKPOINT, SECOND_COLD_ACCOUNTS),
            (END, TERMINAL_ACCOUNTS),
        ]
            .into_iter()
            .map(|(slot, hash)| (slot, BankHashExpectation::LegacyAccountsHash(hash.parse().unwrap())))
            .collect::<BTreeMap<_, _>>();
        let bootstrap = c::SOLANA_V1_6_20_RUNTIME.bootstrap;
        assert!(expectations(roots.clone(), plan, Path::new(&snapshot), bootstrap).is_ok());
        for &slot in roots.keys() {
            let mut missing = roots.clone();
            missing.remove(&slot);
            assert!(expectations(missing, plan, Path::new(&snapshot), bootstrap).is_err());
        }
        let mut wrong = roots.clone();
        wrong.insert(END, roots[&BOOTSTRAP]);
        assert!(expectations(wrong, plan, Path::new(&snapshot), bootstrap).is_err());
        let mut extra = roots.clone();
        extra.insert(DIVERGENT_SLOT, roots[&END]);
        assert!(expectations(extra, plan, Path::new(&snapshot), bootstrap).is_err());
        assert!(!selected(&(FIRST - 1..END + 1)));
        assert!(!selected(&(FIRST..END)));
    }

    #[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
    #[test]
    fn longer_epoch229_window_requires_the_exact_overlap_registry() {
        let snapshot = format!("snapshot-{BOOTSTRAP}-{BOOT_ACCOUNTS}.tar.zst");
        let plan = QualificationPlan {
            epoch: EPOCH,
            bootstrap_slot: BOOTSTRAP,
            replay_start: FIRST,
            output_slot_start: FIRST,
            end_inclusive: END,
        };
        let roots = [
            (BOOTSTRAP, BOOT_ACCOUNTS),
            (OVERLAP_SLOT, OVERLAP_ACCOUNTS),
            #[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
            (PREDECESSOR_SLOT, PREDECESSOR_ACCOUNTS),
            #[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
            (SECOND_PREDECESSOR_SLOT, SECOND_PREDECESSOR_ACCOUNTS),
            #[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
            (THIRD_PREDECESSOR_SLOT, THIRD_PREDECESSOR_ACCOUNTS),
            #[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
            (FOURTH_PREDECESSOR_SLOT, FOURTH_PREDECESSOR_ACCOUNTS),
            (END, TERMINAL_ACCOUNTS),
        ]
        .into_iter()
        .map(|(slot, hash)| {
            (
                slot,
                BankHashExpectation::LegacyAccountsHash(hash.parse().unwrap()),
            )
        })
        .collect::<BTreeMap<_, _>>();
        let bootstrap = c::SOLANA_V1_6_20_RUNTIME.bootstrap;
        assert!(expectations(roots.clone(), plan, Path::new(&snapshot), bootstrap).is_ok());
        #[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
        {
            let mut missing = roots.clone();
            missing.remove(&PREDECESSOR_SLOT);
            assert!(expectations(missing, plan, Path::new(&snapshot), bootstrap).is_err());
        }
        #[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
        {
            let mut missing = roots.clone();
            missing.remove(&SECOND_PREDECESSOR_SLOT);
            assert!(expectations(missing, plan, Path::new(&snapshot), bootstrap).is_err());
        }
        #[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
        {
            let mut missing = roots.clone();
            missing.remove(&THIRD_PREDECESSOR_SLOT);
            assert!(expectations(missing, plan, Path::new(&snapshot), bootstrap).is_err());
        }
        #[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
        {
            let mut missing = roots.clone();
            missing.remove(&FOURTH_PREDECESSOR_SLOT);
            assert!(expectations(missing, plan, Path::new(&snapshot), bootstrap).is_err());
        }
        let mut wrong = roots;
        wrong.insert(OVERLAP_SLOT, wrong[&BOOTSTRAP]);
        assert!(expectations(wrong, plan, Path::new(&snapshot), bootstrap).is_err());
    }

    #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
    fn retained_99001853_checkpoints() -> [h::HistoricalCheckpoint; 2] {
        let raw = |hash: &str| hash.parse::<Hash>().unwrap().to_bytes();
        [
            (
                RETAINED_COLD_CHECKPOINT, RETAINED_COLD_BANK, RETAINED_COLD_ACCOUNTS,
                RETAINED_COLD_POH, RETAINED_COLD_CAPITALIZATION, RETAINED_COLD_TRANSACTIONS,
                RETAINED_COLD_TICK_HEIGHT, RETAINED_COLD_NEXT_WRITE_VERSION, RETAINED_COLD_WRITE_COUNT,
            ),
            (
                SECOND_COLD_CHECKPOINT, SECOND_COLD_BANK, SECOND_COLD_ACCOUNTS,
                SECOND_COLD_POH, SECOND_COLD_CAPITALIZATION, SECOND_COLD_TRANSACTIONS,
                SECOND_COLD_TICK_HEIGHT, SECOND_COLD_NEXT_WRITE_VERSION, SECOND_COLD_WRITE_COUNT,
            ),
        ]
        .map(|(slot, bank, accounts, poh, capitalization, transaction_count, tick_height,
               next_write_version, write_count)| h::HistoricalCheckpoint {
            slot,
            bank_hash: raw(bank),
            accounts_hash: raw(accounts),
            last_blockhash: raw(poh),
            capitalization,
            transaction_count,
            tick_height,
            next_write_version,
            slot_complete: true,
            writes: (0..write_count)
                .map(|i| h::HistoricalAccountWrite {
                    slot,
                    write_version: next_write_version - write_count as u64 + i as u64,
                    transaction_signature: None,
                    pubkey: [0; 32],
                    lamports: 0,
                    owner: [0; 32],
                    executable: false,
                    rent_epoch: 0,
                    data: Vec::new(),
                    stored_hash: [0; 32],
                })
                .collect(),
        })
    }

    #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
    #[test]
    fn retained_99001853_checks_both_checkpoints_in_order_and_all_ten_fields() {
        let gate = Verification { stage: AtomicU8::new(AFTER_FIRST_COLD - 1) };
        let [first, second] = retained_99001853_checkpoints();
        assert!(gate.checkpoint(&second).is_err());
        for expected in [first, second] {
            let previous = gate.stage.load(Ordering::SeqCst);
            for field in 0..10 {
                let mut changed = expected.clone();
                match field {
                    0 => changed.slot += 1,
                    1 => changed.bank_hash[0] ^= 1,
                    2 => changed.accounts_hash[0] ^= 1,
                    3 => changed.last_blockhash[0] ^= 1,
                    4 => changed.capitalization += 1,
                    5 => changed.transaction_count -= 1,
                    6 => changed.tick_height -= 1,
                    7 => changed.slot_complete = false,
                    8 => changed.writes.clear(),
                    _ => changed.next_write_version += 1,
                }
                // Unrelated slots may be observed but cannot advance a mandatory checkpoint.
                let result = gate.checkpoint(&changed);
                assert!(field == 0 || result.is_err());
                assert_eq!(gate.stage.load(Ordering::SeqCst), previous);
            }
            gate.checkpoint(&expected).unwrap();
            assert!(gate.checkpoint(&expected).is_err());
        }
        assert_eq!(gate.stage.load(Ordering::SeqCst), BEFORE_TERMINAL);
    }

    #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
    #[test]
    fn retained_99001853_binds_the_longer_range_and_rejects_previous_generation() {
        assert_eq!(FIRST, 98_978_469);
        assert_eq!(END, 99_001_853);
        assert_eq!(SECOND_COLD_CHECKPOINT + 1 - FIRST, 15_636);
        assert_eq!(END - SECOND_COLD_CHECKPOINT, 7_749);
        assert_eq!(END + 1 - FIRST, 23_385);
        assert!(selected(&(FIRST..END + 1)));
        assert!(!selected(&(FIRST..SECOND_COLD_CHECKPOINT + 1)));
        assert!(!selected(&(SECOND_COLD_CHECKPOINT + 1..END + 1)));
        assert!(!selected(&(FIRST..END + 2)));
        assert_eq!(OUTPUT, "epoch-229-slots-98978469-99001853.jet");
        assert_eq!(RUN_ROOT, "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1");
        assert!(entrypoint(&["--epoch229-retained-98994104-bank98989675-capability".into()]).is_err());
        assert_ne!(WORKER_SHA, Some("ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f"));
        assert_eq!(WORKER_SHA, Some(env!("JETSTREAMER_EPOCH229_99001853_WORKER_SHA256")));
        assert_eq!(TERMINAL_ACCOUNTS, "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz");
        assert_eq!(TERMINAL_POH, "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh");
    }

    #[test]
    fn exact_transaction_and_real_root_are_required_before_natural_completion() {
        let raw = |hash: &str| hash.parse::<Hash>().unwrap().to_bytes();
        let mut checkpoint = h::HistoricalCheckpoint {
            slot: BOOTSTRAP,
            bank_hash: raw(BOOT_BANK),
            accounts_hash: raw(BOOT_ACCOUNTS),
            last_blockhash: raw(BOOT_POH),
            capitalization: BOOT_CAPITALIZATION,
            transaction_count: BOOT_TRANSACTIONS,
            tick_height: BOOT_TICK_HEIGHT,
            slot_complete: true,
            writes: vec![],
            next_write_version: BOOT_WRITE_VERSION,
        };
        let gate = Verification::default();
        let clean = h::HistoricalShutdownOutcome::Reaped {
            worker_pid: 42,
            forced: false,
        };
        assert!(gate.require_natural_close(clean.clone()).is_err());
        #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
        {
            checkpoint.next_write_version =
                if cfg!(feature = "epoch230-hourly-99641735-qualification") {
                    117_191_783_242
                } else {
                    117_087_048_792
                };
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.next_write_version = BOOT_WRITE_VERSION;
        }
        #[cfg(feature = "epoch229-hourly-window-98986209-bank98979572-qualification")]
        {
            checkpoint.next_write_version = 114_805_666_667;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.next_write_version = BOOT_WRITE_VERSION;
        }
        gate.checkpoint(&checkpoint).unwrap();
        #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
        {
            checkpoint.slot = DIVERGENT_SLOT - 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.bank_hash = raw(PRIOR_BANK);
            #[cfg(any(feature = "epoch230-hourly-transaction-demotion-qualification", feature = "epoch229-hourly-window-98986209-bank98979572-qualification"))]
            {
                assert!(gate.checkpoint(&checkpoint).is_err());
                checkpoint.last_blockhash = raw(PRIOR_POH);
            }
            gate.checkpoint(&checkpoint).unwrap();
        }
        checkpoint.slot = DIVERGENT_SLOT;
        checkpoint.bank_hash = raw(DIVERGENT_BANK);
        assert!(gate.checkpoint(&checkpoint).is_err());

        let tx = bincode::deserialize::<solana_transaction::versioned::VersionedTransaction>(WIRE)
            .unwrap();
        let signature = Some(*tx.signatures[0].as_array());
        let mut entry = ReadyEntry {
            slot: DIVERGENT_SLOT,
            entry_index: 0,
            start_index: TRANSACTION_INDEX,
            num_hashes: 1,
            hash: Hash::default(),
            tx_count: 1,
            txs: vec![crate::ScheduledTransaction {
                tx,
                expected_status: None,
                reconstruct_fee: false,
                status_meta: Default::default(),
            }],
        };
        let actual = [h::HistoricalTransactionOutcome {
            signature,
            error: None,
            fee: 5_000,
        }];
        assert!(gate.outcomes(&entry, &actual).is_err());
        entry.txs[0].expected_status = Some(Ok(()));
        assert!(
            gate.outcomes(
                &entry,
                &[h::HistoricalTransactionOutcome {
                    signature: None,
                    ..actual[0].clone()
                }]
            )
            .is_err()
        );
        gate.outcomes(&entry, &actual).unwrap();
        assert!(gate.outcomes(&entry, &actual).is_err());

        checkpoint.bank_hash = raw("8GjmZbxnM16oTkXDz3b3HpNiFbEi7hLusdBYCq5xQoyG");
        assert!(gate.checkpoint(&checkpoint).is_err());
        checkpoint.bank_hash = raw(DIVERGENT_BANK);
        #[cfg(any(feature = "epoch230-hourly-transaction-demotion-qualification", feature = "epoch229-hourly-window-98986209-bank98979572-qualification"))]
        {
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.last_blockhash = raw(DIVERGENT_POH);
        }
        gate.checkpoint(&checkpoint).unwrap();
        assert!(gate.require_natural_close(clean.clone()).is_err());

        #[cfg(any(feature = "epoch229-hourly-transaction-demotion-qualification", feature = "epoch230-hourly-transaction-demotion-qualification"))]
        {
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            assert!(gate.checkpoint(&checkpoint).is_err());
            entry.slot = DIVERGENT_SLOT + 1;
            entry.entry_index = VOTE_ENTRY;
            entry.start_index = VOTE_INDEX;
            assert!(gate.outcomes(&entry, &actual).is_err());
            entry.txs[0].tx = bincode::deserialize(VOTE_WIRE).unwrap();
            let vote_actual = [h::HistoricalTransactionOutcome {
                signature: Some(*entry.txs[0].tx.signatures[0].as_array()),
                ..actual[0].clone()
            }];
            gate.outcomes(&entry, &vote_actual).unwrap();
            checkpoint.accounts_hash = raw(BOOT_ACCOUNTS);
        }
        #[cfg(feature = "epoch229-hourly-window-98947808-qualification")]
        {
            checkpoint.slot = OVERLAP_SLOT;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.accounts_hash = raw(OVERLAP_ACCOUNTS);
            checkpoint.bank_hash = raw(OVERLAP_BANK);
            checkpoint.last_blockhash = raw(OVERLAP_POH);
            checkpoint.capitalization = OVERLAP_CAPITALIZATION;
            checkpoint.transaction_count = OVERLAP_TRANSACTIONS;
            checkpoint.tick_height = OVERLAP_TICK_HEIGHT;
            checkpoint.next_write_version = OVERLAP_WRITE_VERSION;
            gate.checkpoint(&checkpoint).unwrap();
            checkpoint.last_blockhash = raw(TERMINAL_POH);
        }
        #[cfg(feature = "epoch229-hourly-window-98955115-retained-qualification")]
        {
            checkpoint.slot = PREDECESSOR_SLOT;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.accounts_hash = raw(PREDECESSOR_ACCOUNTS);
            checkpoint.bank_hash = raw(PREDECESSOR_BANK);
            checkpoint.last_blockhash = raw(PREDECESSOR_POH);
            checkpoint.capitalization = 505_326_699_565_731_273;
            checkpoint.transaction_count = 30_419_491_007;
            checkpoint.tick_height = 6_332_659_776;
            checkpoint.next_write_version = 114_707_838_428;
            gate.checkpoint(&checkpoint).unwrap();
            checkpoint.last_blockhash = raw(TERMINAL_POH);
        }
        #[cfg(feature = "epoch229-hourly-window-98962939-retained-qualification")]
        {
            checkpoint.slot = SECOND_PREDECESSOR_SLOT;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.accounts_hash = raw(SECOND_PREDECESSOR_ACCOUNTS);
            checkpoint.bank_hash = raw(SECOND_PREDECESSOR_BANK);
            checkpoint.last_blockhash = raw(SECOND_PREDECESSOR_POH);
            checkpoint.capitalization = SECOND_PREDECESSOR_CAPITALIZATION;
            checkpoint.transaction_count = SECOND_PREDECESSOR_TRANSACTIONS;
            checkpoint.tick_height = SECOND_PREDECESSOR_TICK_HEIGHT;
            checkpoint.next_write_version = SECOND_PREDECESSOR_WRITE_VERSION;
            gate.checkpoint(&checkpoint).unwrap();
            checkpoint.last_blockhash = raw(TERMINAL_POH);
        }
        #[cfg(feature = "epoch229-hourly-window-98970796-retained-qualification")]
        {
            checkpoint.slot = THIRD_PREDECESSOR_SLOT;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.accounts_hash = raw(THIRD_PREDECESSOR_ACCOUNTS);
            checkpoint.bank_hash = raw(THIRD_PREDECESSOR_BANK);
            checkpoint.last_blockhash = raw(THIRD_PREDECESSOR_POH);
            checkpoint.capitalization = THIRD_PREDECESSOR_CAPITALIZATION;
            checkpoint.transaction_count = THIRD_PREDECESSOR_TRANSACTIONS;
            checkpoint.tick_height = THIRD_PREDECESSOR_TICK_HEIGHT;
            checkpoint.next_write_version = THIRD_PREDECESSOR_WRITE_VERSION;
            gate.checkpoint(&checkpoint).unwrap();
            checkpoint.last_blockhash = raw(TERMINAL_POH);
        }
        #[cfg(feature = "epoch229-hourly-window-98970796-bank98965860-qualification")]
        {
            checkpoint.slot = REPAIR_PARENT_SLOT;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.bank_hash = raw(REPAIR_PARENT_BANK);
            gate.checkpoint(&checkpoint).unwrap();
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.accounts_hash = raw(THIRD_PREDECESSOR_ACCOUNTS);
            entry.slot = REPAIR_PARENT_SLOT + 1;
            entry.entry_index = REPAIR_VOTE_ENTRY;
            entry.start_index = REPAIR_VOTE_INDEX;
            assert!(gate.outcomes(&entry, &actual).is_err());
            entry.txs[0].tx = bincode::deserialize(REPAIR_VOTE_WIRE).unwrap();
            let vote_actual = [h::HistoricalTransactionOutcome {
                signature: Some(*entry.txs[0].tx.signatures[0].as_array()),
                ..actual[0].clone()
            }];
            gate.outcomes(&entry, &vote_actual).unwrap();
        }
        #[cfg(feature = "epoch229-hourly-window-98970796-bank98966282-qualification")]
        {
            checkpoint.slot = SECOND_REPAIR_PARENT_SLOT - 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.bank_hash = raw(SECOND_REPAIR_PRIOR_BANK);
            gate.checkpoint(&checkpoint).unwrap();

            checkpoint.slot = SECOND_REPAIR_PARENT_SLOT;
            checkpoint.bank_hash = raw(SECOND_REPAIR_PARENT_BANK);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.last_blockhash = raw(SECOND_REPAIR_PARENT_POH);
            gate.checkpoint(&checkpoint).unwrap();

            entry.slot = SECOND_REPAIR_PARENT_SLOT + 1;
            entry.entry_index = SECOND_REPAIR_VOTE_ENTRY;
            entry.start_index = SECOND_REPAIR_VOTE_INDEX;
            entry.txs[0].tx = bincode::deserialize(SECOND_REPAIR_VOTE_WIRE).unwrap();
            assert!(gate.outcomes(&entry, &actual).is_err());
            let signed_vote = [h::HistoricalTransactionOutcome {
                signature: Some(*entry.txs[0].tx.signatures[0].as_array()),
                ..actual[0].clone()
            }];
            checkpoint.slot = END;
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            assert!(gate.checkpoint(&checkpoint).is_err());
            gate.outcomes(&entry, &signed_vote).unwrap();
            checkpoint.accounts_hash = raw(THIRD_PREDECESSOR_ACCOUNTS);
        }
        #[cfg(feature = "epoch229-hourly-window-98978468-retained-qualification")]
        {
            checkpoint.slot = FOURTH_PREDECESSOR_SLOT;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.accounts_hash = raw(FOURTH_PREDECESSOR_ACCOUNTS);
            checkpoint.bank_hash = raw(FOURTH_PREDECESSOR_BANK);
            checkpoint.last_blockhash = raw(FOURTH_PREDECESSOR_POH);
            checkpoint.capitalization = FOURTH_PREDECESSOR_CAPITALIZATION;
            checkpoint.transaction_count = FOURTH_PREDECESSOR_TRANSACTIONS;
            checkpoint.tick_height = FOURTH_PREDECESSOR_TICK_HEIGHT;
            checkpoint.next_write_version = FOURTH_PREDECESSOR_WRITE_VERSION;
            gate.checkpoint(&checkpoint).unwrap();
            checkpoint.last_blockhash = raw(TERMINAL_POH);
        }
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98971814-qualification")]
        {
            checkpoint.slot = THIRD_REPAIR_PARENT_SLOT - 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.bank_hash = raw(THIRD_REPAIR_PRIOR_BANK);
            gate.checkpoint(&checkpoint).unwrap();

            checkpoint.slot = THIRD_REPAIR_PARENT_SLOT;
            checkpoint.bank_hash = raw(THIRD_REPAIR_PARENT_BANK);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.last_blockhash = raw(THIRD_REPAIR_PARENT_POH);
            gate.checkpoint(&checkpoint).unwrap();

            entry.slot = THIRD_REPAIR_PARENT_SLOT + 1;
            entry.entry_index = THIRD_REPAIR_VOTE_ENTRY;
            entry.start_index = THIRD_REPAIR_VOTE_INDEX;
            entry.txs[0].tx = bincode::deserialize(THIRD_REPAIR_VOTE_WIRE).unwrap();
            assert!(gate.outcomes(&entry, &actual).is_err());
            let signed_vote = [h::HistoricalTransactionOutcome {
                signature: Some(*entry.txs[0].tx.signatures[0].as_array()),
                ..actual[0].clone()
            }];
            checkpoint.slot = END;
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            assert!(gate.checkpoint(&checkpoint).is_err());
            gate.outcomes(&entry, &signed_vote).unwrap();
            checkpoint.accounts_hash = raw(FOURTH_PREDECESSOR_ACCOUNTS);
        }
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98972164-qualification")]
        {
            checkpoint.slot = FOURTH_REPAIR_PARENT_SLOT - 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.bank_hash = raw(FOURTH_REPAIR_PRIOR_BANK);
            gate.checkpoint(&checkpoint).unwrap();

            checkpoint.slot = FOURTH_REPAIR_PARENT_SLOT;
            checkpoint.bank_hash = raw(FOURTH_REPAIR_PARENT_BANK);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.last_blockhash = raw(FOURTH_REPAIR_PARENT_POH);
            gate.checkpoint(&checkpoint).unwrap();

            entry.slot = FOURTH_REPAIR_PARENT_SLOT + 1;
            entry.entry_index = FOURTH_REPAIR_VOTE_ENTRY;
            entry.start_index = FOURTH_REPAIR_VOTE_INDEX;
            entry.txs[0].tx = bincode::deserialize(FOURTH_REPAIR_VOTE_WIRE).unwrap();
            assert!(gate.outcomes(&entry, &actual).is_err());
            let signed_vote = [h::HistoricalTransactionOutcome {
                signature: Some(*entry.txs[0].tx.signatures[0].as_array()),
                ..actual[0].clone()
            }];
            checkpoint.slot = END;
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            assert!(gate.checkpoint(&checkpoint).is_err());
            gate.outcomes(&entry, &signed_vote).unwrap();
            checkpoint.accounts_hash = raw(FOURTH_PREDECESSOR_ACCOUNTS);
        }
        #[cfg(feature = "epoch229-hourly-window-98978468-bank98975264-qualification")]
        {
            checkpoint.slot = FIFTH_REPAIR_PARENT_SLOT - 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.bank_hash = raw(FIFTH_REPAIR_PRIOR_BANK);
            gate.checkpoint(&checkpoint).unwrap();

            checkpoint.slot = FIFTH_REPAIR_PARENT_SLOT;
            checkpoint.bank_hash = raw(FIFTH_REPAIR_PARENT_BANK);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.last_blockhash = raw(FIFTH_REPAIR_PARENT_POH);
            gate.checkpoint(&checkpoint).unwrap();

            entry.slot = FIFTH_REPAIR_PARENT_SLOT + 1;
            entry.entry_index = FIFTH_REPAIR_VOTE_ENTRY;
            entry.start_index = FIFTH_REPAIR_VOTE_INDEX;
            entry.txs[0].tx = bincode::deserialize(FIFTH_REPAIR_VOTE_WIRE).unwrap();
            assert!(gate.outcomes(&entry, &actual).is_err());
            let signed_vote = [h::HistoricalTransactionOutcome {
                signature: Some(*entry.txs[0].tx.signatures[0].as_array()),
                ..actual[0].clone()
            }];
            checkpoint.slot = END;
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            assert!(gate.checkpoint(&checkpoint).is_err());
            gate.outcomes(&entry, &signed_vote).unwrap();
            checkpoint.accounts_hash = raw(FOURTH_PREDECESSOR_ACCOUNTS);
        }
        #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
        if RETAINED_230 {
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            assert!(gate.checkpoint(&checkpoint).is_err());

            checkpoint.slot = RETAINED_CHECKPOINT;
            checkpoint.bank_hash = raw(RETAINED_BANK);
            checkpoint.accounts_hash = raw(RETAINED_ACCOUNTS);
            checkpoint.last_blockhash = raw(RETAINED_POH);
            checkpoint.capitalization = RETAINED_CAPITALIZATION;
            checkpoint.transaction_count = RETAINED_TRANSACTIONS;
            checkpoint.tick_height = RETAINED_TICK_HEIGHT;
            checkpoint.next_write_version = RETAINED_NEXT_WRITE_VERSION;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.writes = vec![h::HistoricalAccountWrite {
                slot: RETAINED_CHECKPOINT,
                write_version: RETAINED_NEXT_WRITE_VERSION - 1,
                transaction_signature: None,
                pubkey: [0; 32],
                lamports: 0,
                owner: [0; 32],
                executable: false,
                rent_epoch: 0,
                data: Vec::new(),
                stored_hash: [0; 32],
            }; RETAINED_WRITE_COUNT];
            gate.checkpoint(&checkpoint).unwrap();
        }
        #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
        if EXTENDED_230 {
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            assert!(gate.checkpoint(&checkpoint).is_err());

            checkpoint.slot = SECOND_RETAINED_CHECKPOINT;
            checkpoint.accounts_hash = raw(SECOND_RETAINED_ACCOUNTS);
            checkpoint.last_blockhash = raw(SECOND_RETAINED_POH);
            checkpoint.capitalization = SECOND_RETAINED_CAPITALIZATION;
            checkpoint.transaction_count = SECOND_RETAINED_TRANSACTIONS;
            checkpoint.tick_height = SECOND_RETAINED_TICK_HEIGHT;
            checkpoint.next_write_version = SECOND_RETAINED_NEXT_WRITE_VERSION;
            checkpoint.writes.truncate(SECOND_RETAINED_WRITE_COUNT);
            assert!(gate.checkpoint(&checkpoint).is_err());

            checkpoint.bank_hash = raw(SECOND_RETAINED_BANK);
            gate.checkpoint(&checkpoint).unwrap();
        }
        #[cfg(feature = "epoch230-hourly-transaction-demotion-qualification")]
        if NEXT_230 {
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            assert!(gate.checkpoint(&checkpoint).is_err());

            checkpoint.slot = THIRD_RETAINED_CHECKPOINT;
            checkpoint.bank_hash = raw(THIRD_RETAINED_BANK);
            checkpoint.accounts_hash = raw(THIRD_RETAINED_ACCOUNTS);
            checkpoint.last_blockhash = raw(THIRD_RETAINED_POH);
            checkpoint.capitalization = THIRD_RETAINED_CAPITALIZATION;
            checkpoint.transaction_count = THIRD_RETAINED_TRANSACTIONS;
            checkpoint.tick_height = THIRD_RETAINED_TICK_HEIGHT;
            checkpoint.next_write_version = THIRD_RETAINED_NEXT_WRITE_VERSION;
            assert!(gate.checkpoint(&checkpoint).is_err());
            let mut write = checkpoint.writes[0].clone();
            write.slot = THIRD_RETAINED_CHECKPOINT;
            write.write_version = THIRD_RETAINED_NEXT_WRITE_VERSION - 1;
            checkpoint.writes.resize(THIRD_RETAINED_WRITE_COUNT, write);
            checkpoint.next_write_version -= 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.next_write_version += 1;
            gate.checkpoint(&checkpoint).unwrap();
        }
        #[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
        {
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            assert!(gate.checkpoint(&checkpoint).is_err());

            checkpoint.slot = RETAINED_COLD_CHECKPOINT;
            checkpoint.bank_hash = raw(RETAINED_COLD_BANK);
            checkpoint.accounts_hash = raw(RETAINED_COLD_ACCOUNTS);
            checkpoint.last_blockhash = raw(RETAINED_COLD_POH);
            checkpoint.capitalization = RETAINED_COLD_CAPITALIZATION;
            checkpoint.transaction_count = RETAINED_COLD_TRANSACTIONS;
            checkpoint.tick_height = RETAINED_COLD_TICK_HEIGHT;
            checkpoint.next_write_version = RETAINED_COLD_NEXT_WRITE_VERSION;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.writes = vec![h::HistoricalAccountWrite {
                slot: RETAINED_COLD_CHECKPOINT,
                write_version: RETAINED_COLD_NEXT_WRITE_VERSION - 1,
                transaction_signature: None,
                pubkey: [0; 32],
                lamports: 0,
                owner: [0; 32],
                executable: false,
                rent_epoch: 0,
                data: Vec::new(),
                stored_hash: [0; 32],
            }; RETAINED_COLD_WRITE_COUNT];
            checkpoint.next_write_version -= 1;
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.next_write_version += 1;
            gate.checkpoint(&checkpoint).unwrap();
        }
        #[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
        {
            checkpoint.slot = END;
            checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
            checkpoint.last_blockhash = raw(TERMINAL_POH);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint = retained_99001853_checkpoints()[1].clone();
            gate.checkpoint(&checkpoint).unwrap();
            assert!(gate.checkpoint(&checkpoint).is_err());
        }
        checkpoint.slot = END;
        assert!(gate.checkpoint(&checkpoint).is_err());
        checkpoint.accounts_hash = raw(TERMINAL_ACCOUNTS);
        #[cfg(any(feature = "epoch230-hourly-transaction-demotion-qualification", feature = "epoch229-hourly-window-98986209-bank98979572-qualification"))]
        {
            checkpoint.last_blockhash = raw(BOOT_POH);
            assert!(gate.checkpoint(&checkpoint).is_err());
            checkpoint.last_blockhash = raw(TERMINAL_POH);
        }
        gate.checkpoint(&checkpoint).unwrap();
        assert!(
            gate.require_natural_close(h::HistoricalShutdownOutcome::Reaped {
                worker_pid: 42,
                forced: true
            })
            .is_err()
        );
        gate.require_natural_close(clean).unwrap();
    }
}
