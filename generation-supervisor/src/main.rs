use anyhow::{Context, Result, ensure};
use clap::{Parser, Subcommand};
use generation_supervisor::{auth, engine, foundation, planner, replay, state::*, storage, ui};
use std::{
    fs,
    io::IsTerminal,
    path::PathBuf,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
};

use generation_supervisor::open_files;

fn parse_review(hash: &str) -> std::result::Result<String, String> {
    if hash.len() == 64
        && hash
            .bytes()
            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
    {
        Ok(hash.to_owned())
    } else {
        Err("expected a lowercase SHA-256 digest".into())
    }
}

fn parse_trace_revision(revision: &str) -> std::result::Result<String, String> {
    if revision.len() == 40
        && revision
            .bytes()
            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
    {
        Ok(revision.to_owned())
    } else {
        Err("expected a full lowercase Git commit ID".into())
    }
}

#[derive(Parser)]
#[command(version, about = "Durable Jetstreamer epoch orchestration")]
struct Cli {
    #[arg(long, env = "GENERATION_SUPERVISOR_STATE", global = true)]
    state: Option<PathBuf>,
    #[command(subcommand)]
    command: Cmd,
}
#[derive(clap::Args)]
struct QualifyTraceArgs {
    #[arg(long)]
    config: PathBuf,
    #[arg(long, value_parser=parse_review)]
    config_sha256: String,
    #[arg(long)]
    node: PathBuf,
    #[arg(long, value_parser=parse_review)]
    sha256: String,
    #[arg(long, value_parser=parse_trace_revision)]
    revision: String,
    /// Optional observer for isolated v1.8.11 diagnostics only.
    #[arg(long, requires_all = ["worker_sha256", "worker_revision"])]
    worker: Option<PathBuf>,
    #[arg(long, requires = "worker", value_parser=parse_review)]
    worker_sha256: Option<String>,
    #[arg(long, requires = "worker", value_parser=parse_trace_revision)]
    worker_revision: Option<String>,
    /// Additional v1.8.11 diagnostic worker with epoch-transition evidence.
    #[arg(long, requires_all = ["worker", "boundary_worker_sha256", "boundary_worker_revision"])]
    boundary_worker: Option<PathBuf>,
    #[arg(long, requires = "boundary_worker", value_parser=parse_review)]
    boundary_worker_sha256: Option<String>,
    #[arg(long, requires = "boundary_worker", value_parser=parse_trace_revision)]
    boundary_worker_revision: Option<String>,
    /// Additional v1.8.11 diagnostic worker with frozen Bank hash inputs.
    #[arg(long, requires_all = ["boundary_worker", "freeze_worker_sha256", "freeze_worker_revision"])]
    freeze_worker: Option<PathBuf>,
    #[arg(long, requires = "freeze_worker", value_parser=parse_review)]
    freeze_worker_sha256: Option<String>,
    #[arg(long, requires = "freeze_worker", value_parser=parse_trace_revision)]
    freeze_worker_revision: Option<String>,
    /// Additional v1.8.11 diagnostic worker with sanitized ELF loader errors.
    #[arg(long, requires_all = ["freeze_worker", "elf_worker_sha256", "elf_worker_revision"])]
    elf_worker: Option<PathBuf>,
    #[arg(long, requires = "elf_worker", value_parser=parse_review)]
    elf_worker_sha256: Option<String>,
    #[arg(long, requires = "elf_worker", value_parser=parse_trace_revision)]
    elf_worker_revision: Option<String>,
    /// Additional v1.8.11 diagnostic worker for mainnet turbine activation.
    #[arg(long, requires_all = ["elf_worker", "turbine_worker_sha256", "turbine_worker_revision"])]
    turbine_worker: Option<PathBuf>,
    #[arg(long, requires = "turbine_worker", value_parser=parse_review)]
    turbine_worker_sha256: Option<String>,
    #[arg(long, requires = "turbine_worker", value_parser=parse_trace_revision)]
    turbine_worker_revision: Option<String>,
    /// Isolated E294 turbine diagnostic with passive loader evidence.
    #[arg(long, requires_all = ["turbine_worker", "turbine_loader_worker_sha256", "turbine_loader_worker_revision"])]
    turbine_loader_worker: Option<PathBuf>,
    #[arg(long, requires = "turbine_loader_worker", value_parser=parse_review)]
    turbine_loader_worker_sha256: Option<String>,
    #[arg(long, requires = "turbine_loader_worker", value_parser=parse_trace_revision)]
    turbine_loader_worker_revision: Option<String>,
    /// Additional v1.8.11 observer for loader validation failures.
    #[arg(long, requires_all = ["elf_worker", "loader_worker_sha256", "loader_worker_revision"])]
    loader_worker: Option<PathBuf>,
    #[arg(long, requires = "loader_worker", value_parser=parse_review)]
    loader_worker_sha256: Option<String>,
    #[arg(long, requires = "loader_worker", value_parser=parse_trace_revision)]
    loader_worker_revision: Option<String>,
    /// Isolated return-data diagnostic worker for deployment (281, 290, 298) and VM (295) failures.
    #[arg(long, requires_all = ["loader_worker", "return_data_worker_sha256", "return_data_worker_revision"])]
    return_data_worker: Option<PathBuf>,
    #[arg(long, requires = "return_data_worker", value_parser=parse_review)]
    return_data_worker_sha256: Option<String>,
    #[arg(long, requires = "return_data_worker", value_parser=parse_trace_revision)]
    return_data_worker_revision: Option<String>,
    /// Isolated E295 Ed25519 diagnostic with the return-data worker retained.
    #[arg(long, requires_all = ["return_data_worker", "ed25519_worker_sha256", "ed25519_worker_revision"])]
    ed25519_worker: Option<PathBuf>,
    #[arg(long, requires = "ed25519_worker", value_parser=parse_review)]
    ed25519_worker_sha256: Option<String>,
    #[arg(long, requires = "ed25519_worker", value_parser=parse_trace_revision)]
    ed25519_worker_revision: Option<String>,
    /// Explicitly allow the combined observer in a single checked epoch 273 diagnostic.
    #[arg(long = "opening-273", requires = "ed25519_worker")]
    opening_273: bool,
    /// Allow the combined observer in an isolated E281 attempt 1 diagnostic.
    #[arg(long = "ed25519-281", requires = "ed25519_worker")]
    ed25519_281: bool,
    /// Isolated E294 return-data experiment retaining the turbine loader control.
    #[arg(long, requires_all = ["turbine_loader_worker", "turbine_return_data_worker_sha256", "turbine_return_data_worker_revision"])]
    turbine_return_data_worker: Option<PathBuf>,
    #[arg(long, requires = "turbine_return_data_worker", value_parser=parse_review)]
    turbine_return_data_worker_sha256: Option<String>,
    #[arg(long, requires = "turbine_return_data_worker", value_parser=parse_trace_revision)]
    turbine_return_data_worker_revision: Option<String>,
    /// E294 attempt 1 Ed25519 comparison retaining the turbine return-data control.
    #[arg(long, requires_all = ["turbine_return_data_worker", "turbine_ed25519_worker_sha256", "turbine_ed25519_worker_revision"])]
    turbine_ed25519_worker: Option<PathBuf>,
    #[arg(long, requires = "turbine_ed25519_worker", value_parser=parse_review)]
    turbine_ed25519_worker_sha256: Option<String>,
    #[arg(long, requires = "turbine_ed25519_worker", value_parser=parse_trace_revision)]
    turbine_ed25519_worker_revision: Option<String>,
    /// Isolated E282 Ed25519 diagnostic with the passive loader control.
    #[arg(long, requires_all = ["loader_worker", "ed25519_only_worker_sha256", "ed25519_only_worker_revision"])]
    ed25519_only_worker: Option<PathBuf>,
    #[arg(long, requires = "ed25519_only_worker", value_parser=parse_review)]
    ed25519_only_worker_sha256: Option<String>,
    #[arg(long, requires = "ed25519_only_worker", value_parser=parse_trace_revision)]
    ed25519_only_worker_revision: Option<String>,
}

#[derive(clap::Args)]
struct DiagnosticArgs {
    /// Admit only the first private reproduction of this exact Agave repair ticket.
    #[arg(long, requires_all=["campaign","execute"], conflicts_with_all=["once","follow","range","recover","resume","offload","live_plan"])]
    diagnose_ticket: Option<String>,
    /// Stop the private diagnostic after observing post-snapshot applied work.
    #[arg(long, requires = "diagnose_ticket")]
    stop_after_restore: bool,
    /// Reviewed, one-time private observation of an expired local incident.
    #[arg(long,requires_all=["stop_after_restore","restore_sha256"])]
    restore_request: Option<PathBuf>,
    #[arg(long,requires="restore_request",value_parser=parse_review)]
    restore_sha256: Option<String>,
}

#[derive(Subcommand)]
enum Cmd {
    /// Attach the local dashboard to a running supervisor over OpenSSH.
    Connect(ui::connect::Connect),
    #[command(name = "__connect", hide = true)]
    Endpoint,
    /// Manage one persistent systemd user service per campaign.
    Service(generation_supervisor::service::Service),
    /// Create a paused campaign. Repeating with the same arguments is safe.
    Init {
        #[arg(long)]
        range: String,
        #[arg(long)]
        node: Option<String>,
        #[arg(long)]
        artifacts: Option<PathBuf>,
    },
    /// Import an accepted Foundation cut into a new paused campaign.
    Import {
        #[arg(long)]
        from: PathBuf,
        #[arg(long)]
        sha256: String,
        #[arg(long)]
        sudo_read: bool,
        #[arg(long)]
        artifacts: Option<PathBuf>,
    },
    /// Retire an imported resource claim with proof of exit. Never starts work.
    RecordDrain {
        #[arg(long)]
        epoch: u64,
        #[arg(long)]
        handoff: PathBuf,
        #[arg(long)]
        sha256: String,
    },
    /// Print a copyable, read-only investigation prompt for a confirmed R2 alert.
    #[command(name = "r2-handoff")]
    R2Handoff {
        #[arg(long)]
        epoch: u64,
    },
    /// Inspect an epoch and the retained evidence references.
    Explain {
        #[arg(long)]
        epoch: u64,
        #[arg(long)]
        evidence: bool,
    },
    /// Fingerprint an exact, private, portable input directory without enrolling it.
    InspectLane {
        #[arg(long)]
        epoch: u64,
        #[arg(long,value_parser=["snapshot","cache","ledger"])]
        kind: String,
        #[arg(long)]
        directory: PathBuf,
    },
    /// Move idle imports into private epoch directories. Dry run unless --apply.
    MigrateLanes {
        #[arg(long)]
        offload: PathBuf,
        #[arg(long)]
        sha256: String,
        #[arg(long)]
        apply: bool,
        #[arg(long)]
        sudo_read: bool,
    },
    /// Reserve private storage for held JETs, or confirm the reviewed physical moves.
    ImportHeldJets {
        #[arg(long)]
        plan: PathBuf,
        #[arg(long, value_parser = parse_review)]
        sha256: String,
        #[arg(long, value_enum)]
        step: storage::JetImportStep,
        /// Use the existing read-only receipt observer for stale external owners.
        #[arg(long)]
        sudo_read: bool,
    },
    /// Reserve private storage for held snapshots and compact indexes, or confirm the reviewed physical moves.
    ImportHeldInputs {
        #[arg(long)]
        plan: PathBuf,
        #[arg(long, value_parser = parse_review)]
        sha256: String,
        #[arg(long, value_enum)]
        step: storage::JetImportStep,
        /// Use the existing read-only receipt observer for stale external owners.
        #[arg(long)]
        sudo_read: bool,
    },
    /// Select all qualified missing epochs inside the imported campaign.
    Catalog {
        #[arg(long)]
        template: PathBuf,
        #[arg(long)]
        sha256: String,
    },
    /// Remove independently reviewed duplicate indexes and known non-archive fixtures.
    CompactHeld {
        #[arg(long)]
        plan: PathBuf,
        #[arg(long, value_parser = parse_review)]
        sha256: String,
        #[arg(long)]
        apply: bool,
        #[arg(long)]
        sudo_read: bool,
    },
    /// Physical disk use including every diagnostic, agent and unassigned tree.
    DiskInventory {
        /// Scan both roots now without changing the controller or its journal.
        #[arg(long)]
        scan: bool,
    },
    /// Inspect managed artifacts, retirement gates and scratch copies.
    ExplainStorage {
        #[arg(long)]
        node: Option<String>,
    },
    /// Explain a landed cohort against saved inventory and receipts, without writes.
    ExplainPrivateTail {
        #[arg(long)]
        epoch: u64,
    },
    /// Show sampled cgroup bytes by epoch and stage, or export replay statistics.
    MemoryHistory {
        #[arg(long)]
        epoch: Option<u64>,
        /// Emit the portable production replay baseline without operation identifiers.
        #[arg(long)]
        baseline: bool,
    },
    /// Render the latest persisted schedule.
    Plan,
    /// Inspect the current lanes without making any external calls.
    Status {
        #[arg(long)]
        all: bool,
    },
    /// Attach a read-only terminal to the controller. Ctrl+C detaches.
    Tui,
    /// Inspect import checks, replay diagnostics and the latest advice.
    #[command(name = "diagnose", alias = "recovery")]
    Recovery {
        #[arg(long)]
        epoch: u64,
        /// Print only the locked Codex resume command for an agent awaiting operator intervention.
        #[arg(long)]
        resume_command: bool,
    },
    /// Show chain and CAR coverage, rooted capture, verification and audit states.
    Tip,
    /// Run the scheduler. N-tip also reads public finalized mainnet and CAR metadata.
    Run {
        /// Serve a private local dashboard socket for connect.
        #[arg(long, conflicts_with = "once")]
        listen: bool,
        /// Bind an independent local rooted capture plan to a paused tip campaign.
        #[arg(long,requires="live_sha256",conflicts_with_all=["once","offload"])]
        live_plan: Option<PathBuf>,
        #[arg(long,requires="live_plan",value_parser=parse_review)]
        live_sha256: Option<String>,
        /// Refuse a different campaign in the configured directory.
        #[arg(long)]
        campaign: Option<uuid::Uuid>,
        #[arg(long)]
        range: Option<String>,
        #[arg(long)]
        once: bool,
        #[arg(long)]
        headless: bool,
        #[arg(long)]
        sudo_read: bool,
        #[arg(long, group = "release", requires = "sha256")]
        execute: Option<PathBuf>,
        /// Run storage only, with no replay or publication authority.
        #[arg(long, group="release", requires="sha256", conflicts_with_all=["execute","follow","recover","range"])]
        offload: Option<PathBuf>,
        /// Follow operator-approved releases supplied with bind, including after restart.
        #[arg(long, conflicts_with_all=["once","execute"])]
        follow: bool,
        /// Accept exactly one prepared E1000 diagnostic handoff and stay paused.
        #[arg(long, requires_all=["campaign","follow"], conflicts_with_all=["range","recover","offload","live_plan","diagnose_ticket","resume","probe_idle_restore","review_status_request"],value_parser=parse_review)]
        accept_diagnostic_handoff: Option<String>,
        /// Migrate the already-consumed v1 E1000 handoff to ordinary GCS acquisition.
        #[arg(long, requires_all=["campaign","follow"], conflicts_with_all=["range","recover","offload","live_plan","diagnose_ticket","resume","probe_idle_restore","review_status_request","accept_diagnostic_handoff"],value_parser=parse_review)]
        migrate_diagnostic_follow: Option<String>,
        /// Review one unresolved status replacement by its exact request.json SHA-256.
        #[arg(long, requires = "follow", value_parser = parse_review)]
        review_status_request: Option<String>,
        /// Check imported holds and run isolated repair turns alongside other work.
        #[arg(long="repair-source", alias="recover", conflicts_with_all=["once","range"],requires_all=["revision","codex"])]
        recover: Option<PathBuf>,
        /// Automatically investigate drained replay failures using isolated, read-only agents.
        #[arg(long, requires = "recover")]
        investigate_replay: bool,
        /// Continue isolated, resumable Codex goals for failed lanes with checked handbacks.
        #[arg(long, requires = "recover", conflicts_with = "investigate_replay")]
        repair_lanes: bool,
        /// Reproduce local failures privately. Stop after 30 minutes without progress.
        #[arg(long, requires = "repair_lanes")]
        diagnostic_replays: bool,
        /// Allow one private early restore probe if this sole historical assignment aborts.
        #[arg(long, requires_all=["campaign","follow"], conflicts_with_all=["range","recover","offload","live_plan","diagnose_ticket","resume"])]
        probe_idle_restore: Option<std::num::NonZeroU64>,
        #[command(flatten)]
        diagnostic: Box<DiagnosticArgs>,
        /// Exact source commit to analyze.
        #[arg(long, requires = "recover")]
        revision: Option<String>,
        /// Trusted Codex CLI executable.
        #[arg(long, requires = "recover")]
        codex: Option<PathBuf>,
        /// Check the pinned GCS generations with the existing personal login.
        #[arg(long, requires = "recover")]
        probe_gcs: bool,
        /// Set a Requester Pays project for GCS metadata (implies --probe-gcs).
        #[arg(long, requires = "recover")]
        billing_project: Option<String>,
        #[arg(long, requires = "release")]
        sha256: Option<String>,
        #[arg(long, requires = "release")]
        resume: bool,
    },
    /// Draft worker entries for explicit, related repair tickets after a verified
    /// landing. Read-only. Does not approve, bind or start any work.
    PlanWorkerRepairs {
        /// Digest of the execution config already adopted by this controller.
        #[arg(long, value_parser = parse_review)]
        config_sha256: String,
        /// Previously enrolled epoch whose worker the operator reviewed.
        #[arg(long)]
        source_epoch: u64,
        /// Digest stored in the source epoch's compact landing proof.
        #[arg(long, value_parser = parse_review)]
        landing_sha256: String,
        /// Independently identified related failures, one entry per epoch.
        #[arg(long, required = true, value_delimiter = ',')]
        epochs: Vec<u64>,
    },
    /// Queue an approved release for the running --follow controller.
    Bind {
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        sha256: String,
    },
    /// Show capacity and admission decisions from the last planning cycle.
    Routes,
    /// Probe a sealed trace sender without starting replay. Prints the optional release field.
    QualifyTrace(Box<QualifyTraceArgs>),
    /// Inspect one epoch's replay inputs offline, even before a release exists.
    CheckInputs {
        #[arg(long)]
        template: PathBuf,
        #[arg(long)]
        epoch: u64,
    },
    /// Audit pinned producer inputs and adjacent expectations for one whole joint cohort offline.
    AuditCohort {
        #[arg(long)]
        inputs: PathBuf,
        #[arg(long)]
        sha256: String,
    },
    /// Print an editable enrollment scaffold without discovering credentials.
    Template,
    /// Print a disabled release for local review. Does not authorize execution.
    ReleaseTemplate {
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        revision: String,
    },
    /// Authenticate a pinned GCS generation using an existing personal login.
    Setup {
        /// Check the first login on a paused shadow without enrolling or taking the writer lock.
        #[arg(long)]
        check_only: bool,
        #[arg(long)]
        template: PathBuf,
        #[arg(long)]
        epoch: u64,
        #[arg(long)]
        account: Option<String>,
        /// Supply only when the bucket requires an explicit Requester Pays project.
        #[arg(long)]
        billing_project: Option<String>,
        #[arg(long, default_value = "/home/linuxbrew/.linuxbrew/bin/gcloud")]
        gcloud: PathBuf,
        #[arg(long)]
        sdk_config: Option<PathBuf>,
    },
    /// Confirm execution policy, destinations and all assigned replay source bindings, offline.
    Check {
        /// Verify the existing singleton binding and drained ticket without reserving work.
        #[arg(long)]
        diagnose_ticket: Option<String>,
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        sha256: String,
    },
    /// Bind the current paused E1000 diagnostic controller and failed drain for review.
    PrepareDiagnosticHandoff {
        #[arg(long)]
        config: PathBuf,
        #[arg(long, value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        ticket: String,
    },
    /// Read-only preflight for the exact consumed E1000 v1 diagnostic handoff.
    CheckDiagnosticMigration {
        #[arg(long)]
        campaign: uuid::Uuid,
        #[arg(long, value_parser=parse_review)]
        sha256: String,
    },
    /// Prepare or check a private restore observation request. No reservation or execution.
    PlanRestore {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        ticket: String,
        #[arg(long, requires = "restore_sha256")]
        restore_request: Option<PathBuf>,
        #[arg(long,requires="restore_request",value_parser=parse_review)]
        restore_sha256: Option<String>,
    },
    /// Verify a drained restore probe and optionally check a proposed retry input set. Read-only.
    InspectRestore {
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        sha256: String,
        #[arg(long)]
        ticket: String,
        #[arg(long, requires = "replacement_sha256")]
        replacement: Option<PathBuf>,
        #[arg(long, requires = "replacement")]
        replacement_sha256: Option<String>,
    },
    /// Offline, paused E1000. Release only a superseded private restore's accounts and indexes.
    RetireDiagnosticAccounts {
        #[arg(long)]
        config: PathBuf,
        #[arg(long, value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        operation: uuid::Uuid,
        #[arg(long, value_parser=parse_review)]
        drain_sha256: String,
    },
    /// Inspect a stopped historical follower and its next assignment without writing state.
    InspectBackfillExtension {
        /// Separate qualification for the proposed historical producer (V2 through V5).
        #[arg(long, requires = "producer_qualification_sha256")]
        producer_qualification: Option<PathBuf>,
        #[arg(long, requires = "producer_qualification", value_parser=parse_review)]
        producer_qualification_sha256: Option<String>,
        /// Last approved configuration, if its ownership lease has since been renewed.
        #[arg(long)]
        approved_config: Option<PathBuf>,
        #[arg(long)]
        config: PathBuf,
        #[arg(long, value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        replacement: PathBuf,
        #[arg(long, value_parser=parse_review)]
        replacement_sha256: String,
    },
    /// Bind one reviewed successor after checking prior replays and landings. Remain paused.
    ApproveBackfillExtension {
        #[arg(long)]
        review: PathBuf,
        #[arg(long, value_parser=parse_review)]
        sha256: String,
        /// Finish only the exact committed, interrupted binding.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Check a proposed rooted E1000 loader against the drained second attempt. Read-only.
    InspectRootedRestore {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        ticket: String,
        #[arg(long)]
        replacement: PathBuf,
        #[arg(long,value_parser=parse_review)]
        replacement_sha256: String,
    },
    /// Apply a reviewed E1000 second-attempt handback offline. Remain paused.
    ApproveRootedRestore {
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        /// Finish only the matching interrupted binding.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Inspect the E1000 third-attempt execution mismatch and a proposed SBPF v3 correction. Read-only.
    InspectSbpfRestore {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        ticket: String,
        #[arg(long)]
        replacement: PathBuf,
        #[arg(long,value_parser=parse_review)]
        replacement_sha256: String,
    },
    /// Apply a reviewed E1000 third-attempt SBPF handback offline. Remain paused.
    ApproveSbpfRestore {
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        /// Finish only the matching interrupted binding.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Inspect the E1000 fourth-attempt execution mismatch and a proposed Vote program correction. Read-only.
    InspectVoteRestore {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        ticket: String,
        #[arg(long)]
        replacement: PathBuf,
        #[arg(long,value_parser=parse_review)]
        replacement_sha256: String,
    },
    /// Apply a reviewed E1000 fourth-attempt Vote program handback offline. Remain paused.
    ApproveVoteRestore {
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        /// Finish only the matching interrupted binding.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Inspect the E1000 interrupted sixth attempt and proposed memory fix. Read-only.
    InspectInterruption {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        replacement: PathBuf,
        #[arg(long,value_parser=parse_review)]
        replacement_sha256: String,
    },
    /// Apply a reviewed E1000 sixth-attempt interruption disposition offline. Remain paused.
    ApproveInterruption {
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        /// Finish only the matching interrupted binding.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Census A6 account scratch with the writer lease. Advances generation, removes nothing.
    PlanInterruptedCache {
        /// Already committed interruption review.
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Retire only the reviewed superseded A6 account scratch, while stopped and paused.
    RetireInterruptedCache {
        /// Separate short-lived approval bound to plan-interrupted-cache output.
        #[arg(long)]
        approval: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Census A6 partial JET with the writer lease. Advances generation, removes nothing.
    PlanInterruptedOutput {
        /// Already committed interruption review.
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Retire only the reviewed superseded A6 partial JET, while stopped and paused.
    RetireInterruptedOutput {
        /// Separate short-lived approval bound to plan-interrupted-output output.
        #[arg(long)]
        approval: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Inspect the E1000 closed fifth-attempt execution mismatch and a proposed proof program correction. Read-only.
    InspectProofRestore {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        ticket: String,
        #[arg(long)]
        replacement: PathBuf,
        #[arg(long,value_parser=parse_review)]
        replacement_sha256: String,
    },
    /// Apply a reviewed E1000 closed fifth-attempt proof program handback offline. Remain paused.
    ApproveProofRestore {
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        /// Finish only the matching interrupted binding.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Census A4 production account scratch with the writer lease. Advances generation, removes nothing.
    PlanVoteCache {
        /// Committed A6 interruption review, after both A6 cleanups.
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Retire only the reviewed superseded A4 production account scratch, while stopped and paused.
    RetireVoteCache {
        /// Separate short-lived approval bound to plan-vote-cache output.
        #[arg(long)]
        approval: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Census A5 account scratch with the writer lease. Advances generation, removes nothing.
    PlanProofCache {
        /// Already committed proof restore review.
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Retire only the reviewed superseded A5 account scratch, while stopped and paused.
    RetireProofCache {
        /// Separate short-lived approval bound to plan-proof-cache output.
        #[arg(long)]
        approval: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Apply one independently reviewed restore handback offline. Leaves the campaign paused.
    ApproveRestore {
        #[arg(long)]
        review: PathBuf,
        #[arg(long)]
        sha256: String,
        /// Finish only a previously committed binding interrupted by a crash.
        #[arg(long)]
        finish_binding: bool,
    },
    /// Verify conditional writes on one encrypted disposable object under the exact node prefix.
    ProbeCampaign {
        #[arg(long)]
        template: PathBuf,
        #[arg(long)]
        sha256: String,
        #[arg(long)]
        prefix: String,
    },
    /// Test a disposable scratch key after separate explicit authorization.
    ProbeScratch {
        #[arg(long)]
        scope: PathBuf,
        #[arg(long)]
        authority: String,
    },
    /// Show or update intake within this campaign, e.g. range 201-235,251-300.
    Range {
        /// Inclusive intervals, a single epoch, or all. Omit to show current policy.
        epochs: Option<String>,
        #[arg(long, requires = "epochs")]
        preview: bool,
        /// Hand off fully parked, resumable snapshots to this campaign UUID.
        #[arg(long, requires = "epochs")]
        handoff_to: Option<uuid::Uuid>,
    },
    /// Queue a target-bound, private scratch ticket. No workers are started by this command.
    AcceptHandoff {
        #[arg(long)]
        file: PathBuf,
        #[arg(long)]
        sha256: String,
    },
    /// Submit a generation-bound UI request.
    Control {
        #[arg(value_parser=["pause","resume","drain","replan","recheck"])]
        action: String,
    },
    /// Inspect a retained local archive after an entered pre-upload failure.
    InspectDeliveryRetry {
        #[arg(long)]
        config: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
        #[arg(long)]
        epoch: u64,
        #[arg(long)]
        ticket: String,
    },
    /// Commit a single reviewed pre-upload retry. Requires a paused, offline writer.
    ApproveDeliveryRetry {
        #[arg(long)]
        review: PathBuf,
        #[arg(long,value_parser=parse_review)]
        sha256: String,
    },
    /// Accept a separately qualified and reviewed code repair.
    Approve {
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        sha256: String,
        #[arg(long)]
        epoch: u64,
        #[arg(long)]
        ticket: String,
        #[arg(long)]
        patch: String,
        #[arg(long)]
        proof: String,
    },
    /// Last health gates, import details and durable controller state.
    Doctor,
    #[command(hide = true)]
    Executor {
        dir: PathBuf,
        #[arg(long)]
        system_channel: Option<String>,
    },
    /// Restore missing statistics for a retired epoch from this campaign's private backup.
    RestoreStats {
        #[arg(long)]
        epoch: u64,
        #[arg(long)]
        backup: PathBuf,
    },
    /// Show archive, cache and stage timing statistics by CAR size band.
    Stats,
    /// Save and integrity-check a fresh SQLite snapshot. Preserve operation files separately.
    Backup {
        #[arg(long)]
        out: PathBuf,
    },
}
fn range(s: &str) -> Result<(u64, u64, bool)> {
    let (l, r) = s.split_once('-').unwrap_or((s, s));
    ensure!(
        !l.is_empty() && l.bytes().all(|c| c.is_ascii_digit()),
        "expected EPOCH, FIRST-LAST or FIRST-tip"
    );
    let n: u64 = l.parse()?;
    let tip = r == "tip";
    ensure!(
        tip || !r.is_empty() && r.bytes().all(|c| c.is_ascii_digit()),
        "invalid upper bound"
    );
    let last = if tip { n } else { r.parse()? };
    ensure!(
        n > 0 && n <= last && last <= generation_supervisor::tip::MAX_EPOCH,
        "invalid range"
    );
    Ok((n, last, tip))
}
fn print(x: &impl serde::Serialize) -> Result<()> {
    println!("{}", serde_json::to_string_pretty(x)?);
    Ok(())
}
fn main() -> Result<()> {
    unsafe {
        libc::umask(0o077);
    }
    let cli = Cli::parse();
    if let Cmd::Executor {
        ref dir,
        ref system_channel,
    } = cli.command
    {
        if let Some(channel) = system_channel {
            return generation_supervisor::executor::enter(dir, channel);
        }
        return executor_entry(dir);
    }
    if matches!(cli.command, Cmd::Template) {
        return print(&serde_json::json!({
        "destination":{"bucket":generation_supervisor::r2::BUCKET,"account":"<32 lowercase hex account id>","public_origin":generation_supervisor::r2::PUBLIC_ORIGIN},
        "replay":replay::example_template(),"assigned":[253],"rules":{"path":"/absolute/path/to/SKILL.md","sha256":"<approved digest>"},
        "ownership":{"path":"/absolute/path/to/release.json","sha256":"<approved digest>"},
        "uploader":{"path":"/absolute/path/to/jetstreamer-r2","sha256":"<qualified digest>"},
        "limits":planner::Limits::default(),"repairs":generation_supervisor::repair::Config::default(),"scratch":"production","dashboard":null,"existing_proofs":{}
        }));
    }
    if let Cmd::Connect(opts) = cli.command {
        let stop = Arc::new(AtomicBool::new(false));
        let sig = stop.clone();
        ctrlc::set_handler(move || sig.store(true, Ordering::Release))?;
        return ui::connect::run(opts, &stop);
    }
    if matches!(cli.command, Cmd::Endpoint) {
        return ui::connect::helper();
    }
    let dir = cli
        .state
        .context("pass --state /absolute/path or export GENERATION_SUPERVISOR_STATE")?;
    let stop = Arc::new(AtomicBool::new(false));
    let interrupt = stop.clone();
    // A disconnected PTY can leave crossterm inside its poll loop forever.
    // A standalone viewer has no writer duties. Keep normal hangup handling
    // there, even if the invoking shell has ignored SIGHUP.
    if matches!(cli.command, Cmd::Tui) {
        // SAFETY: restore a default disposition before starting any threads.
        ensure!(
            unsafe { libc::signal(libc::SIGHUP, libc::SIG_DFL) } != libc::SIG_ERR,
            "cannot restore monitor hangup handling"
        );
    } else {
        ctrlc::set_handler(move || interrupt.store(true, Ordering::SeqCst))?;
    }
    let create = |first, last, track_tip, node: String, root: Option<PathBuf>| -> Result<State> {
        let root = root.unwrap_or_else(|| {
            dir.with_file_name(format!(
                "{}-artifacts",
                dir.file_name().unwrap_or_default().to_string_lossy()
            ))
        });
        let mut campaign = Campaign::new(node, first, last, root)?;
        campaign.track_tip = track_tip;
        State::open(&dir, Some(campaign), true)
    };
    match cli.command {
        Cmd::Service(service) => {
            let db = State::open(&dir, None, false)?;
            service.apply(&db,|args|{
                let parsed=Cli::try_parse_from(std::iter::once("gs").chain(args.iter().map(String::as_str)))?;
                ensure!(parsed.state.as_deref()==Some(&dir) && matches!(parsed.command,Cmd::Run{range:None,follow:true,listen:true,campaign:Some(id),headless:true,resume:false,review_status_request:None,..} if id==db.config.id),"invalid persistent run options");
                Ok(())
            })
        }
        Cmd::RestoreStats { epoch, backup } => {
            let db = State::open(&dir, None, true)?;
            let restored = engine::restore_stats(&db, epoch, &backup)?;
            print(&serde_json::json!({"epoch":epoch, "restored":restored}))
        }
        Cmd::Init {
            range: s,
            node: name,
            artifacts,
        } => {
            let (first, last, track_tip) = range(&s)?;
            let db = create(first, last, track_tip, name.unwrap_or(node()?), artifacts)?;
            planner::replan(&db, &Default::default())?;
            print(&db.config)
        }
        Cmd::Import {
            from,
            sha256,
            sudo_read,
            artifacts,
        } => {
            let bytes = fs::read(from)?;
            ensure!(
                sha(&bytes) == sha256,
                "import manifest digest does not match"
            );
            let cut: foundation::Cut = serde_json::from_slice(&bytes)?;
            let db = create(201, 300, false, node()?, artifacts)?;
            let initial = get::<String>(&db.conn, "import")?.is_none();
            let report = cut.import(&db, sudo_read)?;
            if initial || planner::latest(&db.conn)?.is_none() {
                planner::replan(&db, &Default::default())?;
            }
            print(&report)
        }
        Cmd::Setup {
            check_only,
            template,
            epoch,
            account,
            billing_project,
            gcloud,
            sdk_config,
        } => {
            let db = State::open(&dir, None, !check_only)?;
            if check_only {
                engine::check_setup_idle(&db)?;
            }
            ensure!(
                (db.config.first..=db.config.last).contains(&epoch),
                "outside campaign"
            );
            open_files::report(epoch, open_files::Launcher::Shell);
            storage::report_census_installation();
            let sdk = sdk_config.unwrap_or(
                PathBuf::from(std::env::var_os("HOME").context("home")?).join(".config/gcloud"),
            );
            let json: serde_json::Value = serde_json::from_slice(&fs::read(template)?)?;
            let t: replay::ReplayTemplate =
                serde_json::from_value(json.get("replay").cloned().unwrap_or(json))?;
            let p = t
                .expand(epoch, epoch)?
                .pop()
                .context("no pinned generation")?;
            let accounts = auth::discover(&gcloud, &sdk)?;
            let selected = match account {
                Some(name) => name,
                None if accounts.len() == 1 => accounts[0].clone(),
                None if accounts.is_empty() => anyhow::bail!(
                    "Use your existing personal login. Run {}",
                    auth::login_hint(&gcloud, &sdk, None)?
                ),
                None => anyhow::bail!("Multiple personal logins. Select one with --account."),
            };
            let g = replay::Gcloud {
                executable: gcloud,
                config: sdk,
                account: selected,
                billing_project,
            };
            if check_only {
                auth::refresh(&g, &p)?;
                engine::check_setup_idle(&db)?;
                println!(
                    "Personal login and object generation confirmed for epoch {epoch}. No enrollment saved."
                );
                return Ok(());
            }
            engine::setup(&db, &g, &p)?;
            println!("Personal login and object generation confirmed for epoch {epoch}.");
            Ok(())
        }
        Cmd::InspectDeliveryRetry {
            config,
            sha256,
            epoch,
            ticket,
        } => {
            let db = State::open(&dir, None, false)?;
            print(&engine::inspect_delivery_retry(
                &db,
                &generation_supervisor::r2::Bound {
                    path: config,
                    sha256,
                },
                epoch,
                &ticket,
            )?)
        }
        Cmd::ApproveDeliveryRetry { review, sha256 } => engine::approve_delivery_retry(
            &dir,
            &generation_supervisor::r2::Bound {
                path: review,
                sha256,
            },
        ),
        Cmd::RecordDrain {
            epoch,
            handoff,
            sha256,
        } => {
            let db = State::open(&dir, None, true)?;
            engine::record_drain(
                &db,
                epoch,
                generation_supervisor::r2::Bound {
                    path: handoff,
                    sha256,
                },
            )
        }
        Cmd::Approve {
            config,
            sha256,
            epoch,
            ticket,
            patch,
            proof,
        } => {
            let db = State::open(&dir, None, true)?;
            let c = engine::load_config(&db, &config, &sha256)?;
            engine::approve(&db, &c, &sha256, epoch, &ticket, &patch, &proof)
        }
        Cmd::QualifyTrace(args) => {
            let QualifyTraceArgs {
                config,
                config_sha256,
                node,
                sha256,
                revision,
                worker,
                worker_sha256,
                worker_revision,
                boundary_worker,
                boundary_worker_sha256,
                boundary_worker_revision,
                freeze_worker,
                freeze_worker_sha256,
                freeze_worker_revision,
                elf_worker,
                elf_worker_sha256,
                elf_worker_revision,
                turbine_worker,
                turbine_worker_sha256,
                turbine_worker_revision,
                turbine_loader_worker,
                turbine_loader_worker_sha256,
                turbine_loader_worker_revision,
                loader_worker,
                loader_worker_sha256,
                loader_worker_revision,
                return_data_worker,
                return_data_worker_sha256,
                return_data_worker_revision,
                ed25519_worker,
                ed25519_worker_sha256,
                ed25519_worker_revision,
                opening_273,
                ed25519_281,
                turbine_return_data_worker,
                turbine_return_data_worker_sha256,
                turbine_return_data_worker_revision,
                turbine_ed25519_worker,
                turbine_ed25519_worker_sha256,
                turbine_ed25519_worker_revision,
                ed25519_only_worker,
                ed25519_only_worker_sha256,
                ed25519_only_worker_revision,
            } = *args;
            let db = State::open(&dir, None, false)?;
            let cfg = engine::load_config(&db, &config, &config_sha256)?;
            cfg.verify_inputs(&db)?;
            let mut sender = generation_supervisor::executor::TraceSender::qualify(
                &cfg.replay,
                replay::Bound { path: node, sha256 },
                revision,
            )?;
            if let (Some(path), Some(sha256), Some(revision)) =
                (worker, worker_sha256, worker_revision)
            {
                sender =
                    sender.with_worker(&cfg.replay, replay::Bound { path, sha256 }, revision)?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                boundary_worker,
                boundary_worker_sha256,
                boundary_worker_revision,
            ) {
                sender = sender.with_boundary_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) =
                (freeze_worker, freeze_worker_sha256, freeze_worker_revision)
            {
                sender = sender.with_freeze_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) =
                (elf_worker, elf_worker_sha256, elf_worker_revision)
            {
                sender = sender.with_elf_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                turbine_worker,
                turbine_worker_sha256,
                turbine_worker_revision,
            ) {
                sender = sender.with_turbine_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) =
                (loader_worker, loader_worker_sha256, loader_worker_revision)
            {
                sender = sender.with_loader_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                return_data_worker,
                return_data_worker_sha256,
                return_data_worker_revision,
            ) {
                sender = sender.with_return_data_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                ed25519_worker,
                ed25519_worker_sha256,
                ed25519_worker_revision,
            ) {
                sender = sender.with_ed25519_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                turbine_loader_worker,
                turbine_loader_worker_sha256,
                turbine_loader_worker_revision,
            ) {
                sender = sender.with_turbine_loader_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                turbine_return_data_worker,
                turbine_return_data_worker_sha256,
                turbine_return_data_worker_revision,
            ) {
                sender = sender.with_turbine_return_data_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                turbine_ed25519_worker,
                turbine_ed25519_worker_sha256,
                turbine_ed25519_worker_revision,
            ) {
                sender = sender.with_turbine_ed25519_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            if opening_273 {
                sender = sender.with_opening_273(&cfg.replay)?;
            }
            if ed25519_281 {
                sender = sender.with_ed25519_281(&cfg.replay)?;
            }
            if let (Some(path), Some(sha256), Some(revision)) = (
                ed25519_only_worker,
                ed25519_only_worker_sha256,
                ed25519_only_worker_revision,
            ) {
                sender = sender.with_ed25519_only_worker(
                    &cfg.replay,
                    replay::Bound { path, sha256 },
                    revision,
                )?;
            }
            print(&sender)
        }
        Cmd::RetireDiagnosticAccounts {
            config,
            sha256,
            operation,
            drain_sha256,
        } => print(&engine::retire_diagnostic_accounts(
            &dir,
            &generation_supervisor::r2::Bound {
                path: config,
                sha256,
            },
            operation,
            &drain_sha256,
        )?),
        Cmd::InspectBackfillExtension {
            producer_qualification,
            producer_qualification_sha256,
            approved_config,
            config,
            sha256,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let producer = producer_qualification
                .zip(producer_qualification_sha256)
                .map(|(path, sha256)| Bound { path, sha256 });
            print(&engine::inspect_backfill_producer(
                &db,
                &Bound {
                    path: config,
                    sha256,
                },
                &Bound {
                    path: replacement,
                    sha256: replacement_sha256,
                },
                approved_config.as_deref(),
                producer.as_ref(),
            )?)
        }
        Cmd::ApproveBackfillExtension {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_backfill_extension(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Backfill extension bound. Verify the paused follower before resuming.");
            Ok(())
        }
        Cmd::InspectRootedRestore {
            config,
            sha256,
            ticket,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let observation = engine::inspect_rooted_restore(
                &db,
                &Bound {
                    path: config,
                    sha256,
                },
                &ticket,
                &Bound {
                    path: replacement,
                    sha256: replacement_sha256,
                },
            )?;
            print(&observation)
        }
        Cmd::ApproveRootedRestore {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_rooted_restore(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Reviewed E1000 replacement bound. Campaign paused. Verify before resuming.");
            Ok(())
        }
        Cmd::InspectSbpfRestore {
            config,
            sha256,
            ticket,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let observation = engine::inspect_sbpf_restore(
                &db,
                &Bound {
                    path: config,
                    sha256,
                },
                &ticket,
                &Bound {
                    path: replacement,
                    sha256: replacement_sha256,
                },
            )?;
            print(&observation)
        }
        Cmd::ApproveSbpfRestore {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_sbpf_restore(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Reviewed E1000 replacement bound. Campaign paused. Verify before resuming.");
            Ok(())
        }
        Cmd::InspectVoteRestore {
            config,
            sha256,
            ticket,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let observation = engine::inspect_vote_restore(
                &db,
                &Bound {
                    path: config,
                    sha256,
                },
                &ticket,
                &Bound {
                    path: replacement,
                    sha256: replacement_sha256,
                },
            )?;
            print(&observation)
        }
        Cmd::ApproveVoteRestore {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_vote_restore(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Reviewed E1000 replacement bound. Campaign paused. Verify before resuming.");
            Ok(())
        }
        Cmd::InspectInterruption {
            config,
            sha256,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let observation = engine::inspect_interruption(
                &db,
                &Bound {
                    path: config,
                    sha256,
                },
                &Bound {
                    path: replacement,
                    sha256: replacement_sha256,
                },
            )?;
            print(&observation)
        }
        Cmd::PlanInterruptedCache { review, sha256 } => print(&engine::plan_interrupted_cache(
            &dir,
            &generation_supervisor::r2::Bound {
                path: review,
                sha256,
            },
        )?),
        Cmd::RetireInterruptedCache { approval, sha256 } => {
            print(&engine::retire_interrupted_cache(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: approval,
                    sha256,
                },
            )?)
        }
        Cmd::PlanInterruptedOutput { review, sha256 } => print(&engine::plan_interrupted_output(
            &dir,
            &generation_supervisor::r2::Bound {
                path: review,
                sha256,
            },
        )?),
        Cmd::RetireInterruptedOutput { approval, sha256 } => {
            print(&engine::retire_interrupted_output(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: approval,
                    sha256,
                },
            )?)
        }
        Cmd::ApproveInterruption {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_interruption(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Reviewed E1000 replacement bound. Campaign paused. Verify before resuming.");
            Ok(())
        }
        Cmd::InspectProofRestore {
            config,
            sha256,
            ticket,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let observation = engine::inspect_proof_restore(
                &db,
                &Bound {
                    path: config,
                    sha256,
                },
                &ticket,
                &Bound {
                    path: replacement,
                    sha256: replacement_sha256,
                },
            )?;
            print(&observation)
        }
        Cmd::PlanVoteCache { review, sha256 } => print(&engine::plan_vote_cache(
            &dir,
            &generation_supervisor::r2::Bound {
                path: review,
                sha256,
            },
        )?),
        Cmd::RetireVoteCache { approval, sha256 } => print(&engine::retire_vote_cache(
            &dir,
            &generation_supervisor::r2::Bound {
                path: approval,
                sha256,
            },
        )?),
        Cmd::PlanProofCache { review, sha256 } => print(&engine::plan_proof_cache(
            &dir,
            &generation_supervisor::r2::Bound {
                path: review,
                sha256,
            },
        )?),
        Cmd::RetireProofCache { approval, sha256 } => print(&engine::retire_proof_cache(
            &dir,
            &generation_supervisor::r2::Bound {
                path: approval,
                sha256,
            },
        )?),
        Cmd::ApproveProofRestore {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_proof_restore(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Reviewed E1000 replacement bound. Campaign paused. Verify before resuming.");
            Ok(())
        }
        Cmd::ApproveRestore {
            review,
            sha256,
            finish_binding,
        } => {
            engine::approve_restore(
                &dir,
                &generation_supervisor::r2::Bound {
                    path: review,
                    sha256,
                },
                finish_binding,
            )?;
            println!("Reviewed replacement bound. Campaign paused. Verify before resuming.");
            Ok(())
        }
        Cmd::CheckDiagnosticMigration { campaign, sha256 } => {
            let db = State::open(&dir, None, false)?;
            print(&engine::check_diagnostic_migration(&db, campaign, &sha256)?)
        }
        Cmd::PrepareDiagnosticHandoff {
            config,
            sha256,
            ticket,
        } => {
            let db = State::open(&dir, None, false)?;
            let pin = generation_supervisor::r2::Bound {
                path: config,
                sha256,
            };
            print(&engine::prepare_diagnostic_handoff(&db, &pin, &ticket)?)
        }
        Cmd::PlanRestore {
            config,
            sha256,
            ticket,
            restore_request,
            restore_sha256,
        } => {
            let db = State::open(&dir, None, false)?;
            let pin = generation_supervisor::r2::Bound {
                path: config,
                sha256,
            };
            if let Some((path, sha256)) = restore_request.zip(restore_sha256) {
                engine::check_restore_request(
                    &db,
                    &pin,
                    &ticket,
                    &generation_supervisor::r2::Bound { path, sha256 },
                    false,
                )?;
                println!("Private request matches. No reservation made.");
                Ok(())
            } else {
                print(&engine::plan_restore(&db, &pin, &ticket)?)
            }
        }
        Cmd::InspectRestore {
            config,
            sha256,
            ticket,
            replacement,
            replacement_sha256,
        } => {
            use generation_supervisor::r2::Bound;
            let db = State::open(&dir, None, false)?;
            let pin = Bound {
                path: config,
                sha256,
            };
            let next = replacement
                .zip(replacement_sha256)
                .map(|(path, sha256)| Bound { path, sha256 });
            let snapshot = db.conn.unchecked_transaction()?;
            let observation = engine::inspect_restore(&db, &pin, &ticket, next.as_ref())?;
            snapshot.commit()?;
            print(&observation)
        }
        Cmd::Check {
            config,
            sha256,
            diagnose_ticket,
        } => {
            let db = State::open(&dir, None, false)?;
            open_files::report(db.config.first, open_files::Launcher::Shell);
            storage::report_census_installation();
            let (count, previews) = engine::check_config(&db, &config, &sha256)?;
            if let Some(ticket) = diagnose_ticket {
                let pin = generation_supervisor::r2::Bound {
                    path: config,
                    sha256,
                };
                engine::check_diagnostic_ticket(&db, &pin, &ticket)?;
                println!("Private diagnostic inputs match. Live admission is still required.");
            }
            println!("{count} source assignments passed offline enrollment checks.");
            if !previews.is_empty() {
                println!("Preview only, awaiting reader qualification for epochs {previews:?}.");
            }
            Ok(())
        }
        Cmd::ImportHeldJets {
            plan,
            sha256,
            step,
            sudo_read,
        } => {
            let pin = generation_supervisor::r2::Bound { path: plan, sha256 };
            let db = State::open(&dir, None, true)?;
            print(&storage::import_held_jets(&db, &pin, step, sudo_read)?)
        }
        Cmd::CompactHeld {
            plan,
            sha256,
            apply,
            sudo_read,
        } => {
            let pin = generation_supervisor::r2::Bound { path: plan, sha256 };
            let db = State::open(&dir, None, true)?;
            print(&storage::compact_held(&db, &pin, apply, sudo_read)?)
        }
        Cmd::ImportHeldInputs {
            plan,
            sha256,
            step,
            sudo_read,
        } => {
            let pin = generation_supervisor::r2::Bound { path: plan, sha256 };
            let db = State::open(&dir, None, true)?;
            print(&storage::import_held_inputs(&db, &pin, step, sudo_read)?)
        }
        Cmd::MigrateLanes {
            offload,
            sha256,
            apply,
            sudo_read,
        } => {
            let db = State::open(&dir, None, true)?;
            print(&storage::Offload::migrate(
                &db,
                &generation_supervisor::r2::Bound {
                    path: offload,
                    sha256,
                },
                apply,
                sudo_read,
            )?)
        }
        Cmd::ProbeCampaign {
            template,
            sha256,
            prefix,
        } => {
            let db = State::open(&dir, None, true)?;
            let pinned = generation_supervisor::r2::Bound {
                path: template,
                sha256,
            };
            let c: engine::Config = serde_json::from_slice(&pinned.read()?)?;
            ensure!(
                c.production_prefix(&db).as_deref() == Some(&prefix),
                "production scratch scope mismatch"
            );
            print(&storage::probe_campaign(&db, &c.destination, &prefix)?)
        }
        Cmd::ProbeScratch { scope, authority } => {
            let db = State::open(&dir, None, true)?;
            print(&storage::probe(
                &db,
                &serde_json::from_slice(&fs::read(scope)?)?,
                &authority,
            )?)
        }
        Cmd::Run {
            listen,
            campaign,
            live_plan,
            live_sha256,
            range: s,
            once,
            headless,
            sudo_read,
            execute,
            offload,
            follow,
            accept_diagnostic_handoff,
            migrate_diagnostic_follow,
            review_status_request,
            recover,
            investigate_replay,
            repair_lanes,
            diagnostic_replays,
            probe_idle_restore,
            diagnostic,
            revision,
            codex,
            probe_gcs,
            billing_project,
            sha256,
            resume,
        } => {
            let DiagnosticArgs {
                diagnose_ticket,
                stop_after_restore,
                restore_request,
                restore_sha256,
            } = *diagnostic;
            ensure!(
                execute.is_some() || offload.is_some() || (!resume && sha256.is_none()),
                "resume and sha256 require an execution or storage release"
            );
            if let Some(id) = campaign {
                ensure!(
                    State::open(&dir, None, false)?.config.id == id,
                    "campaign identity changed"
                );
            }
            let probe_idle_restore = probe_idle_restore.map(std::num::NonZeroU64::get);
            if let Some(n) = probe_idle_restore {
                let current = State::open(&dir, None, false)?;
                ensure!(
                    generation_supervisor::replay::modern_epoch(n)
                        && (current.config.first..=current.config.last).contains(&n),
                    "restore probe requires an enrolled Agave epoch"
                );
            }
            let restore_request = restore_request
                .zip(restore_sha256)
                .map(|(path, sha256)| generation_supervisor::r2::Bound { path, sha256 });
            let target = if let Some(ticket) = diagnose_ticket {
                let pin = generation_supervisor::r2::Bound {
                    path: execute.clone().context("missing diagnostic release")?,
                    sha256: sha256.clone().context("missing diagnostic digest")?,
                };
                let current = State::open(&dir, None, false)?;
                if let Some(bound) = &restore_request {
                    engine::check_restore_request(&current, &pin, &ticket, bound, false)?;
                } else {
                    engine::check_diagnostic_ticket(&current, &pin, &ticket)?;
                }
                Some((pin, ticket))
            } else {
                None
            };
            let db = if let Some(hash) = migrate_diagnostic_follow {
                engine::open_migrated_follow_state(
                    &dir,
                    campaign.context("missing campaign")?,
                    &hash,
                )?
            } else if follow
                && (accept_diagnostic_handoff.is_some() || dir.join("state.db").is_file())
            {
                engine::open_follow_state(&dir, campaign, accept_diagnostic_handoff)?
            } else if dir.join("state.db").is_file() {
                State::open(&dir, None, true)?
            } else {
                let (first, last, track_tip) =
                    range(s.as_deref().context("new state requires --range")?)?;
                create(first, last, track_tip, node()?, None)?
            };
            ensure!(
                campaign.is_none_or(|id| db.config.id == id),
                "different campaign"
            );
            open_files::report(db.config.first, open_files::Launcher::Controller);
            storage::report_census_installation();
            let _listener = if listen {
                Some(ui::connect::listen(&db)?)
            } else {
                None
            };
            if let Some(s) = s {
                ensure!(
                    range(&s)?
                        == (
                            db.config.first,
                            if db.config.track_tip {
                                db.config.first
                            } else {
                                db.config.last
                            },
                            db.config.track_tip
                        ),
                    "different range already enrolled"
                )
            }
            if let Some(request) = review_status_request {
                db.transaction(|c| {
                    let review = (db.generation, request);
                    put(c, "review_status_request", &review)?;
                    event(c, None, "status_request_reviewed", &review)
                })?;
            }
            let config = execute
                .map(|path| engine::load_config(&db, &path, sha256.as_deref().unwrap_or_default()))
                .transpose()?;
            let recovery = match recover {
                Some(repository) => Some(generation_supervisor::recovery::Options {
                    repository,
                    investigate_replay,
                    repair_lanes,
                    revision: revision.context("missing revision")?,
                    codex: codex.context("missing Codex")?,
                    probe_gcs,
                    billing_project,
                }),
                None => None,
            };
            let opt = engine::Options {
                live_plan: live_plan.map(|path| generation_supervisor::r2::Bound {
                    path,
                    sha256: live_sha256.unwrap_or_default(),
                }),
                daemon: listen,
                diagnostic_replays,
                probe_idle_restore,
                stop_after_restore,
                restore_request,
                target,
                follow,
                recovery,
                offload: offload.map(|path| generation_supervisor::r2::Bound {
                    path,
                    sha256: sha256.unwrap_or_default(),
                }),
                config,
                once,
                sudo_read,
                resume,
            };
            if once
                || headless
                || !std::io::stdout().is_terminal()
                || !std::io::stdin().is_terminal()
            {
                engine::run(&db, opt, &stop)?;
                if once {
                    print!("{}", ui::text(&db, false)?)
                }
                Ok(())
            } else {
                let view = State::open(&dir, None, false)?;
                let shutdown = stop.clone();
                let handle = std::thread::spawn(move || {
                    let res = engine::run(&db, opt, &shutdown);
                    shutdown.store(true, Ordering::SeqCst);
                    res
                });
                let display = ui::run(&view, &stop, false);
                stop.store(true, Ordering::SeqCst);
                handle
                    .join()
                    .map_err(|_| anyhow::anyhow!("controller thread interrupted"))??;
                display
            }
        }
        cmd => {
            let db = State::open(&dir, None, false)?;
            match cmd {
                Cmd::Tip => print(&generation_supervisor::tip::report(&db)?),
                Cmd::Catalog { template, sha256 } => {
                    let pin = generation_supervisor::r2::Bound {
                        path: template,
                        sha256,
                    };
                    let cfg: engine::Config = serde_json::from_slice(&pin.read()?)?;
                    print(&cfg.catalog(&db)?)
                }
                Cmd::ReleaseTemplate { config, revision } => {
                    let cfg: engine::Config = serde_json::from_slice(&fs::read(config)?)?;
                    ensure!(
                        revision.len() == 40 && revision.bytes().all(|b| b.is_ascii_hexdigit()),
                        "provide the full reviewed Git commit"
                    );
                    ensure!(
                        !cfg.assigned.is_empty()
                            && cfg
                                .assigned
                                .iter()
                                .all(|e| (db.config.first..=db.config.last).contains(e)),
                        "assignment outside campaign"
                    );
                    print(&engine::Release {
                        schema: "generation-supervisor-owner-v1".to_string(),
                        campaign: db.config.id,
                        node: db.config.node.clone(),
                        boot: boot()?,
                        scratch_cleanup_prefix: cfg.production_prefix(&db),
                        destination: cfg.destination,
                        exclusive: cfg.assigned,
                        rules_sha256: cfg.rules.sha256,
                        uploader_sha256: cfg.uploader.sha256,
                        source_revision: revision,
                        prior_writer_drained: false,
                        conditional_writes_verified: false,
                        valid_until: 0,
                        transfers: Default::default(),
                        offload: None,
                        trace_sender: None,
                        tip: None,
                        worker_policy: None,
                        private_tail_obsolete_sha256: None,
                    })
                }
                Cmd::PlanWorkerRepairs {
                    config_sha256,
                    source_epoch,
                    landing_sha256,
                    epochs,
                } => print(&engine::plan_worker_repairs(
                    &db,
                    &config_sha256,
                    source_epoch,
                    &landing_sha256,
                    &epochs,
                )?),
                Cmd::Bind { config, sha256 } => {
                    engine::bind(&db, config, sha256)?;
                    println!("Release queued. Check routes for validation and pause state.");
                    Ok(())
                }
                Cmd::InspectLane {
                    epoch,
                    kind,
                    directory,
                } => {
                    let kind = match kind.as_str() {
                        "snapshot" => storage::Kind::Snapshot,
                        "cache" => storage::Kind::Cache,
                        _ => storage::Kind::Ledger,
                    };
                    print(&storage::inspect_lane(&db, epoch, kind, &directory)?)
                }
                Cmd::Routes => print(&get::<serde_json::Value>(&db.conn, "routes")?),
                Cmd::AuditCohort { inputs, sha256 } => print(&replay::audit_cohort(
                    &replay::Bound {
                        path: inputs,
                        sha256,
                    },
                    db.config.first..=db.config.last,
                )?),
                Cmd::CheckInputs { template, epoch } => {
                    ensure!(
                        (db.config.first..=db.config.last).contains(&epoch),
                        "outside campaign"
                    );
                    let data: serde_json::Value = serde_json::from_slice(&fs::read(template)?)?;
                    let source: replay::ReplayTemplate =
                        serde_json::from_value(data.get("replay").cloned().unwrap_or(data))?;
                    let p = source
                        .expand(epoch, epoch)?
                        .pop()
                        .context("missing epoch plan")?;
                    ensure!(p.reader.is_some(), "current reader plan required");
                    p.verify_enrollment()?;
                    if let Some(pin) = &p.bootstrap_handoff {
                        pin.verify_staged(&db.config.root)?;
                    }
                    print(
                        &serde_json::json!({"epoch":epoch,"runtime":replay::runtime(epoch)?,
                        "transaction_warning":generation_supervisor::tip::transaction_warning(epoch),
                        "replay_through":p.through(),"private_tail":p.private_tail,
                        "index_and_log_bytes":source.private_tails.get(&epoch).map(|t|t.index_and_log_bytes),
                        "snapshot_bytes":p.snapshot.size,"inputs_checked":true,"admission":false}),
                    )
                }
                Cmd::Recovery {
                    epoch,
                    resume_command,
                } => {
                    let report = generation_supervisor::recovery::explain(&db, epoch)?;
                    if resume_command {
                        println!(
                            "{}",
                            report["repair_agent"]["operator_resume"]
                                .as_str()
                                .context("no session awaiting operator intervention")?
                        );
                        Ok(())
                    } else {
                        print(&report)
                    }
                }
                Cmd::R2Handoff { epoch } => {
                    println!("{}", ui::r2_handoff(&db, epoch)?);
                    Ok(())
                }
                Cmd::Explain { epoch, evidence } => {
                    let row = db.epoch(epoch)?;
                    print(&row)?;
                    if evidence {
                        let mut stm = db.conn.prepare(
                            "SELECT kind,sha,data FROM evidence WHERE epoch=? ORDER BY kind",
                        )?;
                        for row in stm.query_map([epoch], |row| {
                            Ok((
                                row.get::<_, String>(0)?,
                                row.get::<_, String>(1)?,
                                row.get::<_, String>(2)?,
                            ))
                        })? {
                            let (key, sha, v) = row?;
                            println!("{key} {sha} {v}");
                        }
                    }
                    Ok(())
                }
                Cmd::DiskInventory { scan } => {
                    use generation_supervisor::accounting;
                    let report = if scan {
                        accounting::scan(&db)?
                    } else {
                        accounting::latest(&db.conn)?.context(
                            "inventory pending, use --scan for an immediate read-only scan",
                        )?
                    };
                    print(&report)
                }
                Cmd::ExplainPrivateTail { epoch } => {
                    print(&engine::explain_private_tail(&db, epoch)?)
                }
                Cmd::ExplainStorage { node } => print(&storage::explain(
                    &db.conn,
                    node.as_ref().unwrap_or(&db.config.node),
                )?),
                Cmd::Status { all } => {
                    print!("{}", ui::text(&db, all)?);
                    Ok(())
                }
                Cmd::AcceptHandoff { file, sha256 } => {
                    print(&engine::accept_handoff(&db, &file, &sha256)?)
                }
                Cmd::Range {
                    epochs,
                    preview,
                    handoff_to,
                } => print(&engine::range_to(
                    &db,
                    epochs.as_deref(),
                    preview,
                    handoff_to,
                )?),
                Cmd::Control { action } => engine::request(&db, &action),
                Cmd::MemoryHistory { epoch, baseline } => {
                    use generation_supervisor::memory::history;
                    if baseline {
                        print(&history::baseline(&db.conn, epoch)?)
                    } else {
                        print(&history::report(&db.conn, epoch)?)
                    }
                }
                Cmd::Plan => print(&planner::latest(&db.conn)?.context("no plan yet")?),
                Cmd::Tui => ui::run(&db, &stop, true),
                Cmd::Doctor => {
                    print(&db.config)?;
                    if let Some(id) = get::<String>(&db.conn, "import")? {
                        let raw: String = db.conn.query_row(
                            "SELECT data FROM imports WHERE hash=?",
                            [id],
                            |row| row.get(0),
                        )?;
                        let cut: foundation::Summary = serde_json::from_str(&raw)?;
                        let sampled = chrono::DateTime::from_timestamp(cut.sampled, 0)
                            .context("invalid import timestamp")?;
                        println!(
                            "Imported snapshot from {sampled}, board revision {}",
                            cut.board_revision
                        );
                        println!(
                            "{} pairs, {} missing, {} statuses, {} playback audits, {} held at import",
                            cut.pairs, cut.missing, cut.statuses, cut.historical_audits, cut.held
                        );
                    }
                    let mut s=db.conn.prepare("SELECT k,v FROM settings WHERE k IN ('mode','pause','drain','generation','import','next_report','inventory_at','status_failures','pressure','gcloud_error','gcloud_checked') OR k LIKE 'gate:%' ORDER BY k")?;
                    for r in
                        s.query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))?
                    {
                        let (k, v) = r?;
                        println!("{k} = {v}");
                    }
                    let count: i64 = db.conn.query_row(
                        "SELECT count(*) FROM effects WHERE result IS NULL",
                        [],
                        |r| r.get(0),
                    )?;
                    println!("{count} outstanding effects");
                    for e in db
                        .epochs()?
                        .into_iter()
                        .filter(|e| e.held || e.operation.is_some())
                    {
                        println!("{} {:?} {}", e.epoch, e.phase, e.reason)
                    }
                    Ok(())
                }
                Cmd::Stats => print(&planner::statistics(&db.conn)?),
                Cmd::Backup { out } => db.backup(&out),
                _ => unreachable!(),
            }
        }
    }
}

fn executor_entry(dir: &std::path::Path) -> Result<()> {
    generation_supervisor::executor::worker(dir)
}

#[cfg(test)]
mod commands {
    use super::*;

    #[test]
    fn shared_worker_plan_requires_pinned_inputs_and_explicit_peers() {
        let hash = "a".repeat(64);
        let args = [
            "gs",
            "plan-worker-repairs",
            "--config-sha256",
            &hash,
            "--source-epoch",
            "298",
            "--landing-sha256",
            &hash,
            "--epochs",
            "280,290,295,273",
        ];
        assert!(matches!(
            Cli::try_parse_from(args).unwrap().command,
            Cmd::PlanWorkerRepairs { source_epoch: 298, epochs, .. } if epochs == [280,290,295,273]
        ));
        assert!(Cli::try_parse_from(&args[..8]).is_err());
        for i in [3, 7, 9] {
            let mut bad = args;
            bad[i] = "unknown";
            assert!(Cli::try_parse_from(bad).is_err());
        }
        for flag in ["--bind", "--resume", "--execute", "--approve"] {
            assert!(Cli::try_parse_from(args.into_iter().chain([flag])).is_err());
        }
    }

    #[test]
    fn fixed_and_tip_ranges_are_distinct() {
        assert_eq!(range("1000-tip").unwrap(), (1000, 1000, true));
        assert_eq!(range("1001-tip").unwrap(), (1001, 1001, true));
        assert_eq!(range("1001").unwrap(), (1001, 1001, false));
        assert_eq!(range("201-300").unwrap(), (201, 300, false));
        for s in [
            "0-tip",
            "1--tip",
            "1-tip-3",
            "tip",
            "1000001-tip",
            "10-9",
            "10-+11",
            "-1",
            "1-",
        ] {
            assert!(range(s).is_err(), "{s}");
        }
    }

    #[test]
    fn elf_qualification_requires_all_four_observer_pins() {
        for count in 0..=4 {
            check_observer_pins(count, false, false, false);
        }
    }

    #[test]
    fn turbine_qualification_requires_all_five_observer_pins() {
        check_observer_pins(5, false, false, false);
    }

    #[test]
    fn turbine_loader_qualification_requires_turbine_and_preserves_loader_siblings() {
        check_observer_pins(6, false, false, false);
        check_observer_pins(6, true, false, false);
        check_observer_pins(6, true, true, false);
        check_observer_pins(6, true, true, true);
    }

    #[test]
    fn turbine_return_data_qualification_requires_both_turbine_controls() {
        check_observer_pins(7, false, false, false);
        check_observer_pins(7, true, false, false);
        check_observer_pins(7, true, true, false);
        check_observer_pins(7, true, true, true);
    }

    #[test]
    fn turbine_ed25519_qualification_requires_all_three_turbine_controls() {
        check_observer_pins(8, false, false, false);
        check_observer_pins(8, true, false, false);
        check_observer_pins(8, true, true, false);
        check_observer_pins(8, true, true, true);
    }

    #[test]
    fn loader_qualification_requires_elf_and_allows_a_separate_turbine_pin() {
        check_observer_pins(4, true, false, false);
        check_observer_pins(5, true, false, false);
    }

    #[test]
    fn return_data_qualification_requires_loader_with_or_without_turbine() {
        check_observer_pins(4, true, true, false);
        check_observer_pins(5, true, true, false);
    }

    #[test]
    fn ed25519_qualification_requires_return_data_with_or_without_turbine() {
        check_observer_pins(4, true, true, true);
        check_observer_pins(5, true, true, true);
    }

    fn check_observer_pins(count: usize, loader: bool, return_data: bool, ed25519: bool) {
        let digest = "1".repeat(64);
        let revision = "a".repeat(40);
        let base: [&str; 12] = [
            "gs",
            "qualify-trace",
            "--config",
            "/config",
            "--config-sha256",
            &digest,
            "--node",
            "/node",
            "--sha256",
            &digest,
            "--revision",
            &revision,
        ];
        let pins: [[&str; 2]; 24] = [
            ["--worker", "/worker"],
            ["--worker-sha256", &digest],
            ["--worker-revision", &revision],
            ["--boundary-worker", "/boundary"],
            ["--boundary-worker-sha256", &digest],
            ["--boundary-worker-revision", &revision],
            ["--freeze-worker", "/freeze"],
            ["--freeze-worker-sha256", &digest],
            ["--freeze-worker-revision", &revision],
            ["--elf-worker", "/elf"],
            ["--elf-worker-sha256", &digest],
            ["--elf-worker-revision", &revision],
            ["--turbine-worker", "/turbine"],
            ["--turbine-worker-sha256", &digest],
            ["--turbine-worker-revision", &revision],
            ["--turbine-loader-worker", "/turbine-loader"],
            ["--turbine-loader-worker-sha256", &digest],
            ["--turbine-loader-worker-revision", &revision],
            ["--turbine-return-data-worker", "/turbine-return-data"],
            ["--turbine-return-data-worker-sha256", &digest],
            ["--turbine-return-data-worker-revision", &revision],
            ["--turbine-ed25519-worker", "/turbine-ed25519"],
            ["--turbine-ed25519-worker-sha256", &digest],
            ["--turbine-ed25519-worker-revision", &revision],
        ];
        let parse = |args: &[[&str; 2]]| {
            Cli::try_parse_from(base.into_iter().chain(args.iter().flatten().copied()))
        };
        let mut chain = pins[..3 * count].to_vec();
        if loader {
            chain.extend([
                ["--loader-worker", "/loader"],
                ["--loader-worker-sha256", &digest],
                ["--loader-worker-revision", &revision],
            ]);
        }
        if return_data {
            chain.extend([
                ["--return-data-worker", "/return-data"],
                ["--return-data-worker-sha256", &digest],
                ["--return-data-worker-revision", &revision],
            ]);
        }
        if ed25519 {
            chain.extend([
                ["--ed25519-worker", "/ed25519"],
                ["--ed25519-worker-sha256", &digest],
                ["--ed25519-worker-revision", &revision],
            ]);
        }
        // Each comparison requires the combined worker. Both permissions
        // may share a release, independently of the E282 and turbine pins.
        let comparisons = |pins: &[[&str; 2]], valid_pins: bool| {
            for flags in [
                &[][..],
                &["--opening-273"][..],
                &["--ed25519-281"][..],
                &["--opening-273", "--ed25519-281"][..],
            ] {
                let cli = Cli::try_parse_from(
                    base.into_iter()
                        .chain(pins.iter().flatten().copied())
                        .chain(flags.iter().copied()),
                );
                if !valid_pins || (!flags.is_empty() && !ed25519) {
                    assert!(cli.is_err(), "incomplete pins with {flags:?}");
                    continue;
                }
                let Cmd::QualifyTrace(args) = cli.unwrap().command else {
                    panic!("expected qualify-trace");
                };
                assert_eq!(args.opening_273, flags.contains(&"--opening-273"));
                assert_eq!(args.ed25519_281, flags.contains(&"--ed25519-281"));
            }
        };
        comparisons(&chain, true);
        let mut only = chain.clone();
        only.extend([
            ["--ed25519-only-worker", "/ed-only"],
            ["--ed25519-only-worker-sha256", &digest],
            ["--ed25519-only-worker-revision", &revision],
        ]);
        comparisons(&only, loader);
        for i in chain.len()..only.len() {
            let mut partial = only.clone();
            partial.remove(i);
            assert!(parse(&partial).is_err(), "missing {}", only[i][0]);
            if i > chain.len() {
                let mut bad = only.clone();
                bad[i][1] = "bad";
                assert!(parse(&bad).is_err(), "invalid {}", only[i][0]);
            }
        }
        for (i, pin) in chain.iter().enumerate() {
            let mut partial = chain.clone();
            partial.remove(i);
            assert!(parse(&partial).is_err(), "missing {}", pin[0]);
        }
        for start in (0..chain.len().saturating_sub(3)).step_by(3) {
            let mut skipped = chain.clone();
            skipped.drain(start..start + 3);
            assert_eq!(
                parse(&skipped).is_ok(),
                // Only the tip of the turbine branch is optional when
                // the independent loader branch follows it.
                count >= 5 && start + 3 == 3 * count,
                "skipped {}",
                chain[start][0]
            );
        }
        for index in (2..chain.len()).step_by(3) {
            let mut invalid = chain.clone();
            invalid[index][1] = "A123456789012345678901234567890123456789";
            assert!(parse(&invalid).is_err(), "invalid {}", chain[index][0]);
            invalid[index][1] = "abc";
            assert!(parse(&invalid).is_err(), "short {}", chain[index][0]);
        }
        for index in (1..chain.len()).step_by(3) {
            let mut invalid = chain.clone();
            invalid[index][1] = "not-a-sha256";
            assert!(parse(&invalid).is_err(), "invalid {}", chain[index][0]);
        }
    }

    #[test]
    fn sbpf_inspection_never_binds_or_resumes() {
        let hash = "a".repeat(64);
        let command = [
            "gs",
            "inspect-sbpf-restore",
            "--config",
            "/config",
            "--sha256",
            &hash,
            "--ticket",
            "id",
            "--replacement",
            "/new",
            "--replacement-sha256",
            &hash,
        ];
        let approve = [
            "gs",
            "approve-sbpf-restore",
            "--review",
            "/review",
            "--sha256",
            &hash,
        ];
        assert!(matches!(
            Cli::try_parse_from(command).unwrap().command,
            Cmd::InspectSbpfRestore { .. }
        ));
        assert!(matches!(
            Cli::try_parse_from(approve).unwrap().command,
            Cmd::ApproveSbpfRestore {
                finish_binding: false,
                ..
            }
        ));
        assert!(Cli::try_parse_from(approve.into_iter().chain(["--finish-binding"])).is_ok());
        for args in [&command[..], &approve[..]] {
            assert!(Cli::try_parse_from(&args[..args.len() - 1]).is_err());
            assert!(Cli::try_parse_from(args.iter().copied().chain(["--resume"])).is_err());
        }
        assert!(Cli::try_parse_from(command.into_iter().chain(["--finish-binding"])).is_err());
    }

    #[test]
    fn vote_inspection_never_binds_or_resumes() {
        let hash = "a".repeat(64);
        let command = [
            "gs",
            "inspect-vote-restore",
            "--config",
            "/config",
            "--sha256",
            &hash,
            "--ticket",
            "id",
            "--replacement",
            "/new",
            "--replacement-sha256",
            &hash,
        ];
        let approve = [
            "gs",
            "approve-vote-restore",
            "--review",
            "/review",
            "--sha256",
            &hash,
        ];
        assert!(matches!(
            Cli::try_parse_from(command).unwrap().command,
            Cmd::InspectVoteRestore { .. }
        ));
        assert!(matches!(
            Cli::try_parse_from(approve).unwrap().command,
            Cmd::ApproveVoteRestore {
                finish_binding: false,
                ..
            }
        ));
        assert!(Cli::try_parse_from(approve.into_iter().chain(["--finish-binding"])).is_ok());
        for args in [&command[..], &approve[..]] {
            assert!(Cli::try_parse_from(&args[..args.len() - 1]).is_err());
            assert!(Cli::try_parse_from(args.iter().copied().chain(["--resume"])).is_err());
        }
        assert!(Cli::try_parse_from(command.into_iter().chain(["--finish-binding"])).is_err());
    }

    #[test]
    fn proof_cache_plan_and_disposal_need_separate_pins() {
        let hash = "a".repeat(64);
        for (command, flag, other) in [
            ("plan-vote-cache", "--review", "--approval"),
            ("retire-vote-cache", "--approval", "--review"),
            ("plan-proof-cache", "--review", "--approval"),
            ("retire-proof-cache", "--approval", "--review"),
        ] {
            let args = ["gs", command, flag, "/private", "--sha256", &hash];
            assert!(Cli::try_parse_from(args).is_ok());
            assert!(Cli::try_parse_from(&args[..5]).is_err());
            assert!(Cli::try_parse_from(args.into_iter().chain(["--resume"])).is_err());
            assert!(
                Cli::try_parse_from(["gs", command, other, "/private", "--sha256", &hash]).is_err()
            );
        }
    }

    #[test]
    fn proof_inspection_never_binds_or_resumes() {
        let hash = "a".repeat(64);
        let command = [
            "gs",
            "inspect-proof-restore",
            "--config",
            "/config",
            "--sha256",
            &hash,
            "--ticket",
            "id",
            "--replacement",
            "/new",
            "--replacement-sha256",
            &hash,
        ];
        let approve = [
            "gs",
            "approve-proof-restore",
            "--review",
            "/review",
            "--sha256",
            &hash,
        ];
        assert!(matches!(
            Cli::try_parse_from(command).unwrap().command,
            Cmd::InspectProofRestore { .. }
        ));
        assert!(matches!(
            Cli::try_parse_from(approve).unwrap().command,
            Cmd::ApproveProofRestore {
                finish_binding: false,
                ..
            }
        ));
        assert!(Cli::try_parse_from(approve.into_iter().chain(["--finish-binding"])).is_ok());
        for args in [&command[..], &approve[..]] {
            assert!(Cli::try_parse_from(&args[..args.len() - 1]).is_err());
            assert!(Cli::try_parse_from(args.iter().copied().chain(["--resume"])).is_err());
        }
        assert!(Cli::try_parse_from(command.into_iter().chain(["--finish-binding"])).is_err());
    }

    #[test]
    fn inspect_restore_accepts_only_paired_inputs_and_never_execution() {
        let args = [
            "gs",
            "inspect-restore",
            "--config",
            "/current",
            "--sha256",
            "hash",
            "--ticket",
            "ticket",
        ];
        let parse = |more: &[&str]| Cli::try_parse_from(args.iter().chain(more.iter()));
        assert!(parse(&[]).is_ok());
        assert!(parse(&["--replacement", "/new", "--replacement-sha256", "hash"]).is_ok());
        for k in [
            "--replacement",
            "--replacement-sha256",
            "--execute",
            "--resume",
            "--apply",
        ] {
            assert!(parse(&[k, "value"]).is_err());
        }
    }

    #[test]
    fn idle_probe_requires_explicit_follow_campaign_and_no_other_recovery() {
        let base = [
            "gs",
            "run",
            "--follow",
            "--campaign",
            "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627",
            "--probe-idle-restore",
            "1000",
        ];
        assert!(Cli::try_parse_from(base).is_ok());
        for indices in [2..3, 3..5, 6..7] {
            let mut broken = base.to_vec();
            broken.drain(indices);
            assert!(Cli::try_parse_from(broken).is_err());
        }
        for extra in [
            &["--once"][..],
            &["--resume"],
            &["--stop-after-restore"],
            &["--live-plan", "/plan", "--live-sha256", &"a".repeat(64)],
            &["--diagnose-ticket", "ticket"],
            &["--range", "1000-tip"],
            &[
                "--repair-source",
                "/repo",
                "--revision",
                "rev",
                "--codex",
                "/cli",
            ],
        ] {
            assert!(Cli::try_parse_from(base.iter().chain(extra)).is_err());
        }
    }

    #[test]
    fn expired_observation_requires_paired_pins_and_private_stop() {
        let digest = &"b".repeat(64);
        let plan = [
            "gs",
            "plan-restore",
            "--config",
            "/cfg",
            "--sha256",
            digest,
            "--ticket",
            "a",
        ];
        let run = [
            "gs",
            "run",
            "--campaign",
            "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627",
            "--execute",
            "/cfg",
            "--sha256",
            digest,
            "--diagnose-ticket",
            "a",
        ];
        let extra = ["--restore-request", "/proof", "--restore-sha256", digest];
        assert!(Cli::try_parse_from(plan).is_ok());
        assert!(Cli::try_parse_from(plan.iter().chain(extra.iter())).is_ok());
        assert!(Cli::try_parse_from(run.iter().chain(extra.iter())).is_err());
        let parse = |a: &[&str]| {
            Cli::try_parse_from(
                run.iter()
                    .copied()
                    .chain(["--stop-after-restore"])
                    .chain(a.iter().copied()),
            )
        };
        assert!(parse(&extra).is_ok());
        for bad in [
            &extra[..2],
            &extra[2..],
            &["--restore-request", "/proof", "--restore-sha256", "short"],
        ] {
            assert!(parse(bad).is_err());
            assert!(Cli::try_parse_from(plan.iter().chain(bad.iter())).is_err());
        }
        for flag in [
            "--resume",
            "--follow",
            "--once",
            "--repair-lanes",
            "--diagnostic-replays",
        ] {
            assert!(parse(&[&extra[..], &[flag]].concat()).is_err());
        }
    }
    #[test]
    fn diagnostic_follow_migration_is_explicit_and_exclusive() {
        let digest = "a".repeat(64);
        let id = "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627";
        let flag = "--migrate-diagnostic-follow";
        let args = ["gs", "run", "--campaign", id, "--follow", flag, &digest];
        assert!(Cli::try_parse_from(args).is_ok());
        for bad in [
            &["--once"][..],
            &["--resume"],
            &["--probe-idle-restore", "1000"],
            &["--review-status-request", &digest],
            &["--accept-diagnostic-handoff", &digest],
            &["--range", "1000-tip"],
            &["--live-plan", "/plan", "--live-sha256", &digest],
            &[
                "--repair-source",
                "/repo",
                "--revision",
                "abc",
                "--codex",
                "/bin/codex",
            ],
        ] {
            assert!(Cli::try_parse_from(args.iter().chain(bad)).is_err());
        }
        assert!(Cli::try_parse_from(["gs", "run", "--follow", flag, &digest]).is_err());
        assert!(Cli::try_parse_from(["gs", "run", "--campaign", id, flag, &digest]).is_err());
        let check = [
            "gs",
            "check-diagnostic-migration",
            "--campaign",
            id,
            "--sha256",
            &digest,
        ];
        assert!(Cli::try_parse_from(check).is_ok());
        assert!(Cli::try_parse_from(&check[..4]).is_err());
    }

    #[test]
    fn diagnostic_handoff_is_an_explicit_paused_follow_only() {
        let digest = "a".repeat(64);
        let id = "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627";
        let args = [
            "gs",
            "run",
            "--campaign",
            id,
            "--follow",
            "--accept-diagnostic-handoff",
            &digest,
        ];
        let parse = |extra: &[&str]| Cli::try_parse_from(args.iter().chain(extra));
        assert!(parse(&[]).is_ok());
        for bad in [
            &["--once"][..],
            &["--resume"],
            &["--probe-idle-restore", "1000"],
            &["--diagnose-ticket", "ticket"],
            &["--review-status-request", &digest],
            &["--range", "1000-tip"],
            &["--live-plan", "/plan", "--live-sha256", &digest],
            &[
                "--repair-source",
                "/repo",
                "--revision",
                "abc",
                "--codex",
                "/bin/codex",
            ],
        ] {
            assert!(parse(bad).is_err());
        }
        for bad in [
            vec![
                "gs",
                "run",
                "--campaign",
                id,
                "--accept-diagnostic-handoff",
                &digest,
            ],
            vec![
                "gs",
                "run",
                "--follow",
                "--accept-diagnostic-handoff",
                &digest,
            ],
            vec![
                "gs",
                "run",
                "--campaign",
                id,
                "--follow",
                "--accept-diagnostic-handoff",
                "short",
            ],
        ] {
            assert!(Cli::try_parse_from(bad).is_err());
        }
        let prepare = [
            "gs",
            "prepare-diagnostic-handoff",
            "--config",
            "/cfg",
            "--sha256",
            &digest,
            "--ticket",
            "case",
        ];
        assert!(Cli::try_parse_from(prepare).is_ok());
        assert!(Cli::try_parse_from(&prepare[..6]).is_err());
    }

    #[test]
    fn named_diagnostic_requires_a_single_pinned_controller_without_recovery() {
        let args = [
            "gs",
            "run",
            "--campaign",
            "9ea9d6a9-6ac6-4b65-8da4-a81579d8e627",
            "--execute",
            "/cfg",
            "--sha256",
            "hash",
            "--diagnose-ticket",
            "ticket",
        ];
        assert!(Cli::try_parse_from(["gs", "run", "--follow", "--stop-after-restore"]).is_err());
        assert!(Cli::try_parse_from(args.iter().chain(["--stop-after-restore"].iter())).is_ok());
        assert!(Cli::try_parse_from(args).is_ok());
        for start in [2, 4, 6] {
            let mut broken = args.to_vec();
            broken.drain(start..start + 2);
            assert!(Cli::try_parse_from(broken).is_err());
        }
        for flags in [
            &["--once"][..],
            &["--follow"],
            &["--resume"],
            &["--range", "1000-tip"],
            &["--live-plan", "/plan", "--live-sha256", &"a".repeat(64)],
            &[
                "--repair-source",
                "/repo",
                "--revision",
                "rev",
                "--codex",
                "/cli",
                "--repair-lanes",
                "--diagnostic-replays",
            ],
        ] {
            assert!(Cli::try_parse_from(args.iter().chain(flags)).is_err());
        }
    }

    #[test]
    fn backfill_producer_options_are_an_optional_pair() {
        let sha = "a".repeat(64);
        let args = [
            "gs",
            "inspect-backfill-extension",
            "--config",
            "/original",
            "--sha256",
            &sha,
            "--replacement",
            "/next",
            "--replacement-sha256",
            &sha,
        ];
        let parse = |extra: &[&str]| Cli::try_parse_from(args.iter().chain(extra));
        let path = "--producer-qualification";
        let digest = "--producer-qualification-sha256";
        assert!(parse(&[]).is_ok());
        assert!(parse(&[path, "/qualification"]).is_err());
        assert!(parse(&[digest, &sha]).is_err());
        assert!(parse(&[path, "/qualification", digest, "invalid"]).is_err());
        assert!(parse(&[path, "/qualification", digest, &sha]).is_ok());
    }

    #[test]
    fn checks_can_run_during_execution_and_follow_never_implies_resume() {
        let common = [
            "gs",
            "run",
            "--repair-source",
            "/repo",
            "--revision",
            "abc",
            "--codex",
            "/bin/codex",
        ];
        let parse = |extra: &[&str]| Cli::try_parse_from(common.iter().chain(extra));
        assert!(parse(&["--follow"]).is_ok());
        assert!(parse(&["--follow", "--diagnostic-replays"]).is_err());
        assert!(parse(&["--follow", "--repair-lanes", "--diagnostic-replays"]).is_ok());
        assert!(parse(&["--execute", "/plan", "--sha256", "hash"]).is_ok());
        assert!(parse(&["--follow", "--resume"]).is_err());
        assert!(parse(&["--follow", "--once"]).is_err());
        let portable = [
            "gs",
            "run",
            "--offload",
            "/release",
            "--sha256",
            "digest",
            "--resume",
        ];
        assert!(Cli::try_parse_from(portable).is_ok());
        for other in [
            vec!["--follow"],
            vec!["--execute", "/other"],
            vec!["--range", "201-300"],
        ] {
            assert!(Cli::try_parse_from(portable.into_iter().chain(other)).is_err());
        }
        assert!(Cli::try_parse_from(["gs", "run", "--resume"]).is_err());
        assert!(Cli::try_parse_from(["gs", "run", "--offload", "/release"]).is_err());
        assert!(parse(&["--offload", "/release", "--sha256", "digest"]).is_err());
        assert!(parse(&["--follow", "--execute", "/plan", "--sha256", "hash"]).is_err());
        assert!(
            Cli::try_parse_from([
                "gs",
                "run",
                "--recover",
                "/repo",
                "--revision",
                "abc",
                "--codex",
                "/bin/codex"
            ])
            .is_ok()
        );
    }
}
