//! One reviewed transition from the drained Vote program mismatch to A5.
//! Keep every earlier attempt and its independently authenticated disposition.
#[path = "proof.rs"]
pub(in crate::engine::diagnostic::approval) mod proof;
use super::super::*;
use super::{
    BYTES, DiagnosticHandoff, GENERATION, N, Replacement, SLOT, SNAPSHOT, offline, release,
    retained,
};
use crate::engine::{
    sbpf_dump,
    vote_dump::{self, AFTER_SHA, BEFORE_SHA, DRAIN, DUMP, FAILURE, ORDER, RESULT},
};

const NODE: &str = "adfd6484de694851477f79b9800f46832a76e6dde76d9d159f9c1b93d42e4a7d";
const SOURCE: &str = "ad4223bd8486068f6ab60d0a9680ac6a8af58493";
const CONFIG: &str = "17d1506959fd30da735280b2d13dad3bf49ca48fe0071e55f91a1cf5753e89c0";
const OWNERSHIP: &str = "67b039bd4fa274e595001a3ea2c0a557effc2e72c1f0ed280a84807f7aab0c91";
const TICKET: &str = "E1000-A4-d00f437c-46cf-41a1-b368-a450832612fa";
const INCIDENT: &str = "00478f9c13aa7c97134cd8887d4195308aae39fb1b828ceda16733c3ed0fef68";
const REPAIR: &str = "2e7ac3bc35bed5beaddfe4243fd2278c4424ba2ed82249dbecdc998b284a9778";
const STDERR: &str = "0d3a71fb8545b080c9dc60e6b13b06e4037363b9ddee900536bc1a6bcaea6c8e";
const REQUEST: &str = "bfe8077d7bb770c132b6389926a61e0c79bf0794f9625c4ebd09e4302f37036f";
const SBPF_RETRY: &str = "8ce8fd85ef11f58d4a7bea3d3d7e4959572c5e97ba4aa128865a6352fc81ea6f";
const OPERATION: &str = "91660a75-b983-4acb-9d1d-ea62278a937b";
const INVOCATION: &str = "b892d9bb698d45a6866a16c5bfb8c8c7";
const OUTPUT: &str = "16c3eab5-881a-4aaa-9f38-006606416db1";
const TRANSACTION: &str = "d580ae63ec3c893fcb1c1428b7655cbdea320f979dd45d51e11728fa7e90d292";
const INSTRUCTION: &str = "12cbc8a99b105e8f4060ff18c9cbd48fd2f357ce7712d589b59dcd5f78d08104";
const APPROVAL: &str = "generation-supervisor-vote-restore-approval-v1";
const VIEW: &str = "generation-supervisor-vote-restore-observation-v1";

#[derive(Serialize, Deserialize, Clone, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct History {
    handoff_sha256: String,
    migration_sha256: String,
    original: Uuid,
    diagnostic: Uuid,
    first_artifacts: [Uuid; 3],
    rooted_review: String,
    rooted_retry: String,
    second: Uuid,
    second_artifacts: [Uuid; 3],
    sbpf_review: String,
    sbpf_retry: String,
    third: Uuid,
    third_artifacts: [Uuid; 3],
}

#[derive(Serialize, Deserialize, Clone, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Observation<H = History> {
    schema: String,
    campaign: Uuid,
    boot: String,
    generation: i64,
    epoch: u64,
    attempt: u64,
    ticket: String,
    ticket_sha256: String,
    config_sha256: String,
    history: H,
    replay_failure_sha256: String,
    dump_sha256: String,
    artifacts: [Uuid; 3],
    operation: Uuid,
    order_sha256: String,
    result_sha256: String,
    drain_sha256: String,
    failure: String,
    observed_at: i64,
    node_sha256: String,
    snapshot_slot: u64,
    snapshot_bytes: u64,
    snapshot_generation: String,
    snapshot_sha256: String,
    snapshot_identity: replay::Identity,
    predecessor_sha256: String,
    replacement: Replacement,
    retry_authorized: bool,
}

#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Review<H = History> {
    schema: String,
    campaign: Uuid,
    boot: String,
    generation: i64,
    epoch: u64,
    ticket: String,
    original: r2::Bound,
    replacement: r2::Bound,
    qualification: r2::Bound,
    observation: Observation<H>,
    one_time_handback: bool,
    issued_at: i64,
    valid_until: i64,
}

// These are independent, digest-pinned operator attestations about the
// isolated compatibility qualification. No transcript is executed or parsed
// as a command, and no simulated diagnostic or test exit is a landed bank.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Qualification {
    schema: String,
    source_revision: String,
    node_sha256: String,
    reader_plan_sha256: String,
    provenance_sha256: String,
    header: r2::Bound,
    transcript: r2::Bound,
    old_vote: r2::Bound,
    new_vote: r2::Bound,
    independent: r2::Bound,
    old_error: String,
    new_vote_verified: bool,
    independent_agreement: bool,
    bls_activation_slot: u64,
    vote_v4_activation_slot: u64,
    compute_units: u64,
    instruction_sha256: String,
    transaction_sha256: String,
    tests_passed: bool,
    tests_run: u64,
    exit: i32,
    physically_drained: bool,
    command_nofile_max: u64,
    epoch: u64,
    snapshot_sha256: String,
    snapshot_slot: u64,
    snapshot_bytes: u64,
    snapshot_generation: String,
    runtime: String,
    runtime_revision: String,
    rooted_runtime_verified: bool,
    bank_epoch: u64,
    rent_collector_epoch: u64,
    rent_collector_all_zero: bool,
    production: bool,
}

impl Review {
    fn check(&self, current: &Observation, at: i64) -> Result<()> {
        let o = &self.observation;
        let next = &o.replacement;
        ensure!(
            self.schema == APPROVAL
                && self.one_time_handback
                && self.campaign == o.campaign
                && self.epoch == N
                && o.epoch == N
                && self.boot == o.boot
                && !self.boot.is_empty()
                && self.generation > 0
                && self.generation == o.generation
                && self.ticket == o.ticket
                && self.ticket == TICKET
                && o.schema == VIEW
                && o.attempt == 4
                && o.ticket_sha256 == REQUEST
                && o.operation.to_string() == OPERATION
                && o.history.sbpf_retry == SBPF_RETRY
                && o.config_sha256 == CONFIG
                && o.node_sha256 == NODE
                && o.order_sha256 == ORDER
                && o.failure == REPAIR
                && o.result_sha256 == RESULT
                && o.drain_sha256 == DRAIN
                && o.replay_failure_sha256 == FAILURE
                && o.dump_sha256 == DUMP
                && !o.retry_authorized
                && o == current
                && self.original.sha256 == o.config_sha256
                && self.original.sha256 != self.replacement.sha256
                && self.original.path != self.replacement.path
                && o.snapshot_slot == SLOT
                && o.snapshot_bytes == BYTES
                && o.snapshot_generation == GENERATION
                && o.snapshot_sha256 == SNAPSHOT
                && next.attempt == 5
                && next.handoff == "gcs"
                && next.node_sha256 != NODE
                && next.node_sha256 != super::OLD_NODE
                && next.node_sha256 != super::NODE
                && next.source_revision != super::SOURCE
                && next.source_revision != SOURCE
                && repair::digest(&next.node_sha256, 64)
                && next.node_sha256.bytes().any(|b| b != b'0')
                && next.source_revision.bytes().any(|b| b != b'0')
                && repair::digest(&next.source_revision, 40)
                && repair::digest(&next.reader_plan_sha256, 64)
                && next.reader_plan_sha256.bytes().any(|b| b != b'0')
                && repair::digest(&next.provenance_sha256, 64)
                && next.provenance_sha256.bytes().any(|b| b != b'0'),
            "wrong E1000 Vote review subject"
        );
        ensure!(
            0 < o.observed_at
                && o.observed_at <= self.issued_at
                && self.issued_at <= at
                && at < self.valid_until
                && self.valid_until - self.issued_at <= 3600,
            "expired or future Vote restore review"
        );
        let q: Qualification = serde_json::from_slice(&self.qualification.read()?)?;
        ensure!(
            q.schema == "generation-supervisor-vote-restore-qualification-v1"
                && q.source_revision == next.source_revision
                && q.node_sha256 == next.node_sha256
                && q.epoch == N
                && q.snapshot_slot == SLOT
                && q.snapshot_bytes == BYTES
                && q.snapshot_sha256 == SNAPSHOT
                && q.snapshot_generation == GENERATION
                && q.runtime == replay::AGAVE_V3
                && q.runtime_revision == next.source_revision
                && q.reader_plan_sha256 == next.reader_plan_sha256
                && q.provenance_sha256 == next.provenance_sha256
                && q.bank_epoch == 999
                && q.rent_collector_epoch == 0
                && q.rent_collector_all_zero
                && q.rooted_runtime_verified
                && !q.production
                && q.tests_passed
                && q.tests_run > 0
                && q.exit == 0
                && q.physically_drained
                && q.command_nofile_max == crate::open_files::maximum()?
                && q.old_error == "InvalidInstructionData"
                && q.old_vote.sha256 == BEFORE_SHA
                && q.new_vote.sha256 == AFTER_SHA
                && q.new_vote_verified
                && q.independent_agreement
                && q.bls_activation_slot == 431_568_000
                && q.vote_v4_activation_slot == 409_968_000
                && q.compute_units == 36_600
                && q.instruction_sha256 == INSTRUCTION
                && q.transaction_sha256 == TRANSACTION,
            "missing independent rooted runtime and Vote qualification"
        );
        let mut seen = BTreeSet::from([
            sha(""),
            self.qualification.sha256.clone(),
            o.failure.clone(),
            o.order_sha256.clone(),
            o.result_sha256.clone(),
            o.drain_sha256.clone(),
            o.dump_sha256.clone(),
            o.replay_failure_sha256.clone(),
            o.history.sbpf_review.clone(),
            sbpf_dump::DRAIN.to_owned(),
            sbpf_dump::DUMP.to_owned(),
            sbpf_dump::FAILURE.to_owned(),
            o.history.rooted_review.clone(),
        ]);
        for pin in [
            &q.header,
            &q.old_vote,
            &q.new_vote,
            &q.independent,
            &q.transcript,
        ] {
            ensure!(
                seen.insert(pin.sha256.clone()),
                "reused or empty qualification evidence"
            );
            pin.verify()?;
        }
        // Independent test qualification, plus an observation of the real A4
        // archive by this image. This observation must never claim validation
        // of the Bank. Only the fresh replay can do that.
        let header: Value = serde_json::from_slice(&q.header.read()?)?;
        ensure!(
            header
                == json!({
                    "schema":"jetstreamer-rooted-snapshot-header-v1",
                    "source_revision":next.source_revision,
                    "generation_profile":format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1@{}",next.source_revision),
                    "slot":SLOT, "accounts_hash":"CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY",
                    "storage_slots":421_344, "stored_epoch":0, "scheduled_epoch":999,
                    "retired":true, "zero_rent":true, "snapshot":o.snapshot_identity,
                    "bank_verified":false
                }),
            "different A4 snapshot or incompatible historical loader"
        );
        Ok(())
    }
}

fn failed_warmup(v: &Value) -> bool {
    let diagnostic = &v["diagnostic"];
    let frame = &diagnostic["trace"]["last"];
    v["epoch"] == N
        && v["attempt"] == 4
        && v["class"] == "unknown"
        && v["phase"] == "warmup"
        && v["exit"] == 1
        && v["failure_sha256"] == REPAIR
        && v["result_sha256"] == RESULT
        && v["drain_sha256"] == DRAIN
        && v["parent_sha256"] == NODE
        && v["worker_sha256"] == NODE
        && v.get("guard_reported") == Some(&Value::Null)
        && v.get("exhausted") == Some(&Value::Null)
        && v["capture"]["generic_engine_exit"] == true
        && v["capture"]["action"]["spec_sha"] == ORDER
        && v["capture"]["action"]["guard_safe"] == false
        && v["capture"]["replay_failure"] == "checked_v2"
        && diagnostic["spec_sha256"] == ORDER
        && diagnostic["exit"] == 1
        && diagnostic.get("signal") == Some(&Value::Null)
        && diagnostic["phase"] == "warmup"
        && diagnostic["stderr_hint"] == "transaction_mismatch"
        && diagnostic["trace"]["missing_frames"] == 0
        && diagnostic["trace"]["rejected_frames"] == 0
        && frame["seq"] == 17_119_669
        && frame["stage"] == "failure"
        && frame["activity"] == "execute"
        && frame["current"] == json!({"slot":431988464,"entry":0,"tx_start":0,"tx_count":1})
        && frame["applied"] == json!({"slot":431988463,"entry":563,"tx_start":1071,"tx_count":0})
        && diagnostic["resources"]["memory_oom_events"] == 0
        && diagnostic["resources"]["memory_oom_kill_events"] == 0
        && diagnostic["resources"]["pids_max_events"] == 0
}

fn verify_incident(order: &Order, v: &Value) -> Result<()> {
    ensure!(
        failed_warmup(v)
            && order.id.to_string() == v["operation"]
            && order.digest()? == ORDER
            && order.boot == boot()?
            && order.id.to_string() == OPERATION
            && order.generation == 16
            && order.attempt == 4
            && order.trace_sender.is_none()
            && order.plan.node.sha256 == NODE
            && order.plan.worker == order.plan.node
            && order.plan.bootstrap_handoff.is_none()
            && order.plan.snapshot.generation == GENERATION
            && order.plan.snapshot.size == BYTES
            && v["diagnostic"]["stderr_excerpt"]
                .as_str()
                .is_some_and(|s| s.len() == 117 && sha(s) == STDERR),
        "not the authenticated A4 warmup mismatch"
    );
    let bound = |name: &str, hash: &str| r2::Bound {
        path: order.dir.join(name),
        sha256: hash.into(),
    };
    bound("order.json", ORDER).verify()?;
    bound("drain.json", DRAIN).verify()?;
    let result: ResultFile = serde_json::from_slice(&bound("result.json", RESULT).read()?)?;
    let failure = bound("replay-failure.json", FAILURE).read()?;
    ensure!(
        result.owner.iid == INVOCATION
            && executor::checked_failure(&result, order)? == v["diagnostic"]
            && result.replay_failure.as_ref() == Some(&serde_json::from_slice::<Value>(&failure)?),
        "different replay failure sidecar"
    );
    vote_dump::verify(&order.plan.root)
}

// The consumed A3 review links the exact A4 reader, image and config to
// the earlier diagnostic migration and rooted restore. Recheck its durable
// evidence without reactivating a spent grant or extending its validity.
fn history(
    db: &State,
    pin: &r2::Bound,
    order: &Order,
    handoff: DiagnosticHandoff<'_>,
) -> Result<History> {
    let c = &db.conn;
    let third = retained(c, 3)?;
    let retry = third["retry"].as_str().context("missing A3 retry")?;
    let row = receipt(c, N, "lane_retry", retry)?;
    let review = row["grant"]["operator_review"]
        .as_str()
        .context("missing A3 review")?;
    let doc: super::Review = serde_json::from_value(receipt(c, N, "restore_review", review)?)?;
    let o = &doc.observation;
    let prior = effect(db, o.operation)?;
    sbpf_dump::committed(db, &prior)?;
    sbpf_dump::verify(&prior.plan.root)?;
    let h = super::rooted_history(db, &doc.original, &prior, handoff)?;
    ensure!(
        retry == SBPF_RETRY
            && prior.digest()? == sbpf_dump::ORDER
            && prior.boot == order.boot
            && prior.generation <= doc.generation
            && doc.generation < order.generation
            && doc.original.sha256 == super::CONFIG
            && doc.replacement == *pin
            && !o.retry_authorized
            && o.node_sha256 == super::NODE
            && o.config_sha256 == super::CONFIG
            && o.snapshot_sha256 == SNAPSHOT
            && o.history == h
            && o.replacement.node_sha256 == NODE
            && o.replacement.source_revision == SOURCE
            && order
                .plan
                .reader
                .as_ref()
                .is_some_and(|r| r.sha256 == o.replacement.reader_plan_sha256),
        "different A3 review, A4 replacement or earlier history"
    );
    Ok(History {
        handoff_sha256: h.handoff_sha256,
        migration_sha256: h.migration_sha256,
        original: h.original,
        diagnostic: h.diagnostic,
        first_artifacts: h.first_artifacts,
        rooted_review: h.rooted_review,
        rooted_retry: h.rooted_retry,
        second: h.second,
        second_artifacts: h.second_artifacts,
        sbpf_review: review.into(),
        sbpf_retry: retry.into(),
        third: o.operation,
        third_artifacts: o.artifacts,
    })
}

// Status replacement remains the responsibility of the ordinary conditional
// publication path. The same predecessor must survive this entire handback.
fn predecessor(proof: &Value) -> Result<String> {
    let drain = &proof["drain"];
    ensure!(
        proof["attempt"] == 4
            && proof["drain_sha256"] == DRAIN
            && drain["id"] == OPERATION
            && drain["epoch"] == N
            && drain["owner"]["iid"] == INVOCATION
            && drain["result_sha256"] == RESULT
            && drain["physically_drained"] == true,
        "different A4 status predecessor"
    );
    Ok(sha(serde_json::to_vec(proof)?))
}

// The failed output is still a claimed, empty file. Recheck it under
// the storage lock as well as during stopped inspection.
fn empty_output(order: &Order) -> Result<()> {
    let root = order.plan.output_dir();
    let dir = fs::symlink_metadata(&root)?;
    let archive = fs::symlink_metadata(order.plan.archive_path())?;
    ensure!(
        dir.is_dir()
            && fs::canonicalize(&root)?.as_os_str() == root.as_os_str()
            && dir.ino() == 177_471_514
            && dir.mode() & 0o7777 == 0o700
            && dir.uid() == 1000
            && dir.gid() == 1001
            && archive.is_file()
            && archive.dev() == dir.dev()
            && archive.nlink() == 1
            && archive.ino() == 177_471_527
            && archive.mode() & 0o7777 == 0o600
            && archive.uid() == 1000
            && archive.gid() == 1001
            && archive.len() == 0,
        "changed failed A4 output"
    );
    Ok(())
}

// Internal evidence of the stopped failure. It contains no replacement
// and cannot serve as a Vote review observation.
struct FailedAttempt {
    epoch: Epoch,
    cfg: Config,
    ticket_sha256: String,
    order: Order,
    file: replay::FileProof,
    history: History,
    artifacts: [Uuid; 3],
    predecessor_sha256: String,
    observed_at: i64,
}

fn failed_attempt(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    generation: i64,
    handoff: DiagnosticHandoff<'_>,
) -> Result<FailedAttempt> {
    offline(db)?;
    follow::settled(db)?;
    let c = &db.conn;
    let (cfg, current) = routes::ticket_config(db, pin)?;
    let e = db.epoch(N)?;
    ensure!(
        generation >= 16 && ticket == TICKET && pin.sha256 == CONFIG
            && cfg.ownership.sha256 == OWNERSHIP && current.source_revision == SOURCE
            && get::<String>(c, "approved_runtime")? == Some(cfg.runtime_hash(&current)?)
            && get::<i64>(c, "follow")?.is_some_and(|g| g > 0 && g <= generation)
            && target::single_epoch(&cfg, &current)? == N && follow::restricted(db)?
            && get::<String>(c, "approved_config")?.as_ref() == Some(&pin.sha256)
            && get::<Gcloud>(c, "gcloud")?.is_some_and(|g| auth::personal(&g.account))
            && get::<u32>(c, "gcloud_failures")?.unwrap_or_default() == 0
            && get::<i64>(c, "gcloud_retry")?.unwrap_or_default() <= now()
            && eligible(&e) && e.attempt == 4 && e.private_tail.is_none()
            && e.restart_after <= now() && ready_for_dispatch(db, &e)?
            && !storage::repair_in_transit(c, N, ticket)?
            && load(c, &e)?.is_none()
            && c.query_row::<bool,_,_>(
                "SELECT (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='diagnostic')=1
                    AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='warmup')=4
                    AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND
                        (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt') NOT IN (1,2,3,4)))
                    AND (SELECT count(*) FROM turns WHERE epoch=?1 AND ticket=?2)=1
                    AND (SELECT count(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
                    AND (SELECT count(*) FROM tickets WHERE epoch=?1 AND incident=?3)<=?4
                    AND EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND id=?2 AND incident=?3
                        AND result IS NULL AND rowid=(SELECT max(rowid) FROM tickets WHERE epoch=?1))",
                params![N,ticket,INCIDENT,cfg.repairs.max_failures],|r|r.get(0))?,
        "requires the untouched E1000 attempt 4 failure with remaining incident budget"
    );
    let ticket_sha256 = request::ticket_digest(db, N, ticket)?;
    ensure!(ticket_sha256 == REQUEST, "different A4 ticket request");
    let view = repair::lane_incident(db, N, ticket)?.context("missing fourth failure")?;
    let order = repair::diagnostic_source(db, &e, ticket)?.context("unconfirmed fourth replay")?;
    ensure!(
        order.generation <= generation
            && order.dir == db.dir.join("ops").join(order.id.to_string()),
        "foreign operation"
    );
    verify_incident(&order, &view)?;
    target::check_inputs(db, &cfg, &e, &order)?;
    let file = acquired_snapshot(db, &e, &order)?;
    ensure!(
        file.sha256 == SNAPSHOT
            && file.bytes == BYTES
            && file.identity.link_count == 1
            && file.identity.inode == 177_471_516,
        "different bootstrap image"
    );

    empty_output(&order)?;
    let history = history(db, pin, &order, handoff)?;
    let artifacts: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    ensure!(
        artifacts[2].to_string() == OUTPUT,
        "foreign A4 output assignment"
    );
    check_assignments(
        &storage::explain(&db.conn, &db.config.node)?,
        &history,
        &artifacts,
        order.id,
    )?;
    let predecessor_sha256 = predecessor(&r2::export_predecessor(db, &e)?)?;
    Ok(FailedAttempt {
        epoch: e,
        cfg,
        ticket_sha256,
        order,
        file,
        history,
        artifacts,
        predecessor_sha256,
        observed_at: view["exited_at"].as_i64().context("missing exit time")?,
    })
}

fn subject(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    next: &r2::Bound,
    generation: i64,
) -> Result<(Epoch, Observation)> {
    let FailedAttempt {
        epoch,
        cfg,
        ticket_sha256,
        order,
        file,
        history,
        artifacts,
        predecessor_sha256,
        observed_at,
    } = failed_attempt(db, pin, ticket, generation, DiagnosticHandoff::Complete)?;
    let replacement: Replacement =
        serde_json::from_value(replacement::check_vote(db, &cfg, next, N, 4, &file)?)?;
    ensure!(
        replacement.attempt == 5 && replacement.handoff == "gcs",
        "requires fresh A5 GCS acquisition"
    );
    let observation = Observation {
        schema: VIEW.into(),
        campaign: db.config.id,
        boot: order.boot.clone(),
        generation,
        epoch: N,
        attempt: 4,
        ticket: ticket.into(),
        ticket_sha256,
        config_sha256: pin.sha256.clone(),
        history,
        replay_failure_sha256: FAILURE.into(),
        dump_sha256: DUMP.into(),
        artifacts,
        operation: order.id,
        order_sha256: ORDER.into(),
        result_sha256: RESULT.into(),
        drain_sha256: DRAIN.into(),
        failure: REPAIR.into(),
        observed_at,
        node_sha256: order.plan.node.sha256,
        snapshot_slot: SLOT,
        snapshot_bytes: file.bytes,
        snapshot_generation: GENERATION.into(),
        snapshot_sha256: file.sha256,
        snapshot_identity: file.identity,
        predecessor_sha256,
        replacement,
        retry_authorized: false,
    };
    Ok((epoch, observation))
}

fn disjoint(h: &History, current: &[Uuid; 3], id: Uuid) -> bool {
    BTreeSet::from([h.original, h.diagnostic, h.second, h.third, id]).len() == 5
        && h.first_artifacts
            .iter()
            .chain(&h.second_artifacts)
            .chain(&h.third_artifacts)
            .chain(current)
            .collect::<BTreeSet<_>>()
            .len()
            == 12
}

fn check_assignments(
    rows: &[storage::StorageSummary],
    h: &History,
    current: &[Uuid; 3],
    id: Uuid,
) -> Result<()> {
    ensure!(
        disjoint(h, current, id) && !rows.iter().any(|r| r.epoch == N && r.creator == "e1000-a5"),
        "overlapping artifacts or preallocated A5"
    );
    for (attempt, ids) in [
        (1, h.first_artifacts),
        (2, h.second_artifacts),
        (3, h.third_artifacts),
        (4, *current),
    ] {
        let roles = retirement::assignment(rows, N, attempt, ids)?;
        ensure!(
            roles[2].kind == Kind::Archive
                && roles.iter().all(|r| !r.consumers.is_empty()
                    && matches!(
                        r.phase,
                        storage::Phase::Writing
                            | storage::Phase::Retained
                            | storage::Phase::Cleared
                    )),
            "unprotected attempt {attempt} storage"
        );
    }
    Ok(())
}

pub fn inspect_vote_restore(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    next: &r2::Bound,
) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let (_, observation) = subject(db, pin, ticket, next, db.generation)?;
    release(db, &serde_json::from_slice(&next.read()?)?)?;
    tx.commit()?;
    Ok(serde_json::to_value(observation)?)
}

fn stopped_accounts(
    db: &State,
    pin: &r2::Bound,
    operation: Uuid,
    drain: &str,
) -> Result<FailedAttempt> {
    failed_attempt(
        db,
        pin,
        TICKET,
        db.generation,
        DiagnosticHandoff::A4Accounts { operation, drain },
    )
}

pub(in crate::engine::diagnostic) fn check_stopped_accounts(
    db: &State,
    pin: &r2::Bound,
    operation: Uuid,
    drain: &str,
) -> Result<()> {
    stopped_accounts(db, pin, operation, drain)?;
    Ok(())
}

pub(in crate::engine::diagnostic) fn locked_stopped_accounts<'a>(
    db: &'a State,
    pin: &r2::Bound,
    operation: Uuid,
    drain: &str,
) -> Result<Store<'a>> {
    let failed = stopped_accounts(db, pin, operation, drain)?;
    lock_retained(
        db,
        &failed.history,
        failed.artifacts,
        &failed.order.boot,
        &failed.file.identity,
    )
}

// The read-only inspection never opens Store (its lease updates the storage
// generation). Reconfirm every retained inode and all four production drains on
// the writer side, keeping this lease through the disposition transaction.
fn locked<'a>(db: &'a State, o: &Observation) -> Result<Store<'a>> {
    ensure!(
        o.operation.to_string() == OPERATION && o.drain_sha256 == DRAIN && o.order_sha256 == ORDER,
        "different A4 observation"
    );
    lock_retained(db, &o.history, o.artifacts, &o.boot, &o.snapshot_identity)
}

fn lock_retained<'a>(
    db: &'a State,
    history: &History,
    artifacts: [Uuid; 3],
    boot: &str,
    snapshot_identity: &replay::Identity,
) -> Result<Store<'a>> {
    let prior: super::Review = serde_json::from_value(receipt(
        &db.conn,
        N,
        "restore_review",
        &history.sbpf_review,
    )?)?;
    let storage = super::locked(db, &prior.observation)?;
    for artifact in artifacts {
        storage.path(artifact)?;
    }
    let (order, result, drain) = retirement::terminal_with_store(db, N, 4, &artifacts, &storage)?;
    ensure!(
        order.id.to_string() == OPERATION
            && drain == DRAIN
            && order.digest()? == ORDER
            && order.boot == boot
            && matches!(order.action, Action::Replay)
            && order.trace_sender.is_none()
            && order.system_scope.is_some()
            && order.plan.node.sha256 == NODE
            && order.plan.bootstrap_handoff.is_none()
            && result.owner.iid == INVOCATION
            && !executor::is_live(&result.owner)
            && !Path::new("/sys/fs/cgroup")
                .join(result.owner.cgroup.trim_start_matches('/'))
                .try_exists()?,
        "A4 order or physical drain changed"
    );
    empty_output(&order)?;
    vote_dump::verify(&order.plan.root)?;
    // This older handoff can also be rechecked from a later attempt.
    let mut epoch = db.epoch(N)?;
    epoch.attempt = 4;
    epoch.artifacts = artifacts.to_vec();
    epoch.snapshot_bytes = BYTES;
    let held = acquired_snapshot(db, &epoch, &order)?;
    ensure!(
        held.sha256 == SNAPSHOT
            && held.bytes == BYTES
            && &held.identity == snapshot_identity
            && held.identity == (&fs::symlink_metadata(&held.path)?).into(),
        "different A4 GCS acquisition"
    );
    Ok(storage)
}

fn committed(db: &State, pin: &r2::Bound, doc: &Review, cfg: &Config) -> Result<()> {
    let c = &db.conn;
    offline(db)?;
    let e = db.epoch(N)?;
    let retry = repair::pending_retry(c, N)?.context("missing retry")?;
    let stored = receipt(c, N, "lane_retry", &retry)?;
    let review = sha(serde_json::to_vec(doc)?);
    let archived = retained(c, 4)?;
    ensure!(
        get::<r2::Bound>(c, routes::RESTORE_PENDING)?.as_ref() == Some(pin)
            && doc.schema == APPROVAL
            && doc.ticket == TICKET
            && doc.observation.failure == REPAIR
            && doc.campaign == db.config.id
            && doc.epoch == N
            && doc.boot == boot()?
            && e.phase == Phase::Reconcile
            && e.attempt == 4
            && predecessor(&r2::export_predecessor(db, &e)?)? == doc.observation.predecessor_sha256
            && e.artifacts.is_empty()
            && !e.held
            && !e.imported
            && stored["grant"]["operator_review"] == review
            && stored["ticket"] == doc.ticket
            && stored["failure"] == doc.observation.failure
            && stored["generation"]
                .as_i64()
                .is_some_and(|g| doc.generation.checked_add(1) == Some(g))
            && receipt(c, N, "restore_review", &review)? == serde_json::to_value(doc)?
            && archived["approval"] == CONFIG
            && archived["artifacts"] == json!(doc.observation.artifacts)
            && archived["retry"] == retry
            && archived["reason"] == repair::RETRY
            && get::<bool>(c, &format!("preserve-retry:{retry}"))? == Some(true),
        "different pending Vote restore handback"
    );
    repair::replay_restart(db, &e, &retry)?;
    let r = cfg.validate(db)?;
    ensure!(follow::restricted(db)?, "lost E1000 restriction");
    follow::check_release(db, cfg, &r)?;
    repair::check_retry_dispatch(c, &e, cfg, &r.source_revision, None)
}

pub fn approve_vote_restore(path: &Path, pin: &r2::Bound, finish_only: bool) -> Result<()> {
    let doc: Review = serde_json::from_slice(&pin.read()?)?;
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another bind is in progress")?;
    let cfg: Config = serde_json::from_slice(&doc.replacement.read()?)?;
    let check = |db: &State| -> Result<(Epoch, Release)> {
        let (e, observed) = subject(
            db,
            &doc.original,
            &doc.ticket,
            &doc.replacement,
            doc.generation,
        )?;
        doc.check(&observed, now())?;
        Ok((e, release(db, &cfg)?))
    };
    let mut destination_locks = Vec::new();
    let db = State::open_checked(path, None, true, |db| {
        if finish_only {
            committed(db, pin, &doc, &cfg)?;
        } else {
            ensure!(doc.generation == db.generation, "stale Vote restore review");
            check(db)?;
        }
        destination_locks = leases(db, &cfg.destination)?;
        if !finish_only {
            locked(db, &doc.observation)?;
        }
        pin.verify()
    })?;
    if !finish_only {
        let _storage = locked(&db, &doc.observation)?;
        db.transaction(|_| {
            ensure!(
                doc.generation.checked_add(1) == Some(db.generation),
                "different writer"
            );
            let (mut e, r) = check(&db)?;
            disposition(
                &db,
                pin,
                (&cfg, &r),
                &mut e,
                &doc.ticket,
                &doc.replacement,
                &doc,
            )?;
            ensure!(
                now() < doc.valid_until,
                "approval expired during verification"
            );
            Ok(())
        })?;
    }
    // Recovery completes only the already committed binding. It mints no
    // new grant and cannot convert a stale pre-commit review into authority.
    committed(&db, pin, &doc, &cfg)?;
    pin.verify()?;
    routes::finish_restore_binding(&db, &directory, &doc.original, &doc.replacement)?;
    db.transaction(|c| {
        committed(&db, pin, &doc, &cfg)?;
        c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
        event(
            c,
            Some(N),
            "restore_binding_complete",
            &doc.replacement.sha256,
        )
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;

    fn pin(root: &Path, name: &str, body: &str) -> Result<r2::Bound> {
        let path = root.join(name);
        fs::write(&path, body)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        Ok(r2::Bound {
            path,
            sha256: sha(body),
        })
    }

    fn fixture(root: &Path) -> Result<(Review, Value)> {
        fs::set_permissions(root, fs::Permissions::from_mode(0o700))?;
        let mut qualification = json!({
            "schema":"generation-supervisor-vote-restore-qualification-v1",
            "source_revision":"b".repeat(40),"node_sha256":sha("new node"),
            "reader_plan_sha256":sha("new reader plan"),
            "provenance_sha256":sha("independent rooted provenance"),
            "transcript":pin(root,"transcript","independently checked")?,
            "old_vote":pin(root,"old-vote",include_str!("vote/before.json"))?,
            "new_vote":pin(root,"new-vote",include_str!("vote/after.json"))?,
            "independent":pin(root,"independent","independent result")?,
            "compute_units":36600, "old_error":"InvalidInstructionData",
            "new_vote_verified":true,"independent_agreement":true,
            "bls_activation_slot":431568000,"vote_v4_activation_slot":409968000,
            "instruction_sha256":INSTRUCTION,"transaction_sha256":TRANSACTION,
            "tests_passed":true,"tests_run":3,"exit":0,"physically_drained":true,
            "command_nofile_max":crate::open_files::maximum()?,
            "epoch":N,"snapshot_sha256":SNAPSHOT,"snapshot_slot":SLOT,"snapshot_bytes":BYTES,
            "snapshot_generation":GENERATION,"runtime":"agave-v3","runtime_revision":"b".repeat(40),
            "rooted_runtime_verified":true,"bank_epoch":999,"rent_collector_epoch":0,
            "rent_collector_all_zero":true,"production":false
        });
        let observation = Observation {
            schema: VIEW.into(),
            campaign: Uuid::new_v4(),
            boot: "boot".into(),
            generation: 16,
            epoch: N,
            attempt: 4,
            ticket: TICKET.into(),
            ticket_sha256: REQUEST.into(),
            config_sha256: CONFIG.into(),
            dump_sha256: DUMP.into(),
            replay_failure_sha256: FAILURE.into(),
            history: History {
                second: Uuid::new_v4(),
                third: Uuid::new_v4(),
                sbpf_review: sha("spent sbpf review"),
                sbpf_retry: SBPF_RETRY.into(),
                third_artifacts: std::array::from_fn(|_| Uuid::new_v4()),
                second_artifacts: std::array::from_fn(|_| Uuid::new_v4()),
                rooted_review: sha("spent review"),
                rooted_retry: sha("spent retry"),
                handoff_sha256: sha("v1"),
                migration_sha256: sha("migration"),
                original: Uuid::new_v4(),
                diagnostic: Uuid::new_v4(),
                first_artifacts: std::array::from_fn(|_| Uuid::new_v4()),
            },
            artifacts: std::array::from_fn(|_| Uuid::new_v4()),
            operation: Uuid::parse_str(OPERATION)?,
            order_sha256: ORDER.into(),
            result_sha256: RESULT.into(),
            drain_sha256: DRAIN.into(),
            failure: REPAIR.into(),
            observed_at: 50,
            node_sha256: NODE.into(),
            snapshot_slot: SLOT,
            snapshot_bytes: BYTES,
            snapshot_generation: GENERATION.into(),
            snapshot_sha256: SNAPSHOT.into(),
            snapshot_identity: (&fs::symlink_metadata(root.join("transcript"))?).into(),
            predecessor_sha256: sha("predecessor"),
            replacement: Replacement {
                attempt: 5,
                source_revision: "b".repeat(40),
                node_sha256: sha("new node"),
                reader_plan_sha256: sha("new reader plan"),
                provenance_sha256: sha("independent rooted provenance"),
                handoff: "gcs".into(),
            },
            retry_authorized: false,
        };
        let header = json!({
            "schema":"jetstreamer-rooted-snapshot-header-v1",
            "source_revision":"b".repeat(40),
            "generation_profile":format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1@{}", "b".repeat(40)),
            "slot":431981560, "accounts_hash":"CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY",
            "storage_slots":421344, "stored_epoch":0, "scheduled_epoch":999,
            "retired":true, "zero_rent":true, "snapshot":observation.snapshot_identity,
            "bank_verified":false
        });
        qualification["header"] = json!(pin(root, "header", &header.to_string())?);
        let doc = Review {
            schema: APPROVAL.into(),
            campaign: observation.campaign,
            boot: observation.boot.clone(),
            generation: 16,
            epoch: N,
            ticket: observation.ticket.clone(),
            original: r2::Bound {
                path: root.join("old"),
                sha256: CONFIG.into(),
            },
            replacement: pin(root, "new", "new")?,
            qualification: pin(root, "qualification", &qualification.to_string())?,
            observation,
            one_time_handback: true,
            issued_at: 60,
            valid_until: 3660,
        };
        Ok((doc, qualification))
    }

    #[test]
    fn exact_handoff_and_fresh_approval_required() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        let o = &doc.observation;
        doc.check(o, 60)?;
        doc.check(o, 3659)?;
        for at in [59, 3660, i64::MAX] {
            assert!(doc.check(o, at).is_err());
        }
        for alter in [
            |d: &mut Review| d.schema = "generation-supervisor-restore-approval-v1".into(),
            |d: &mut Review| d.epoch += 1,
            |d: &mut Review| d.boot.clear(),
            |d: &mut Review| d.generation += 1,
            |d: &mut Review| d.one_time_handback = false,
            |d: &mut Review| d.issued_at = i64::MIN,
            |d: &mut Review| d.valid_until += 1,
            |d: &mut Review| d.observation.attempt = 3,
            |d: &mut Review| d.observation.history.migration_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.artifacts.swap(0, 1),
            |d: &mut Review| d.observation.history.first_artifacts.swap(0, 1),
            |d: &mut Review| d.observation.predecessor_sha256.clear(),
            |d: &mut Review| d.observation.replacement.handoff = "staged".into(),
            |d: &mut Review| d.observation.replacement.reader_plan_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.replacement.provenance_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.replacement.attempt = 3,
            |d: &mut Review| d.observation.history.second_artifacts.swap(0, 1),
            |d: &mut Review| d.observation.history.third_artifacts.swap(0, 1),
            |d: &mut Review| d.observation.history.sbpf_retry = sha("wrong"),
            |d: &mut Review| d.observation.history.sbpf_review = sha("wrong"),
            |d: &mut Review| d.observation.history.third = Uuid::new_v4(),
            |d: &mut Review| d.observation.ticket_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.history.rooted_retry = sha("wrong"),
            |d: &mut Review| d.observation.history.rooted_review = sha("wrong"),
            |d: &mut Review| d.observation.dump_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.replay_failure_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.failure = sha("wrong"),
            |d: &mut Review| d.observation.drain_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.order_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.retry_authorized = true,
        ] {
            let mut changed = doc.clone();
            alter(&mut changed);
            assert!(changed.check(o, 60).is_err());
        }
        let mut wrong = serde_json::to_value(doc)?;
        wrong["observation"]["test_only"] = json!(true);
        assert!(serde_json::from_value::<Review>(wrong).is_err());
        Ok(())
    }

    #[test]
    fn qualification_requires_independent_vote_probes_exact_instruction_and_signed_transaction()
    -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, q) = fixture(root.path())?;
        for (key, wrong) in [
            (
                "schema",
                json!("generation-supervisor-rooted-restore-qualification-v1"),
            ),
            ("old_vote", q["new_vote"].clone()),
            ("new_vote", q["transcript"].clone()),
            ("independent", q["new_vote"].clone()),
            ("old_vote", json!(pin(root.path(), "unrelated", "foreign")?)),
            ("new_vote", json!(pin(root.path(), "other", "unverified")?)),
            ("independent_agreement", json!(false)),
            ("old_error", json!("UnsupportedSBPFVersion")),
            ("vote_v4_activation_slot", json!(431568000)),
            ("bls_activation_slot", json!(0)),
            ("compute_units", json!(2100)),
            ("new_vote_verified", json!(false)),
            ("instruction_sha256", json!(sha("different instruction"))),
            ("transaction_sha256", json!(sha("different tx"))),
            ("node_sha256", json!(NODE)),
            ("runtime_revision", json!(SOURCE)),
            ("reader_plan_sha256", json!(sha("old reader"))),
            ("provenance_sha256", json!(sha("old provenance"))),
            ("transcript", json!(pin(root.path(), "empty", "")?)),
            ("tests_passed", json!(false)),
            ("tests_run", json!(0)),
            ("exit", json!(1)),
            ("production", json!(true)),
            ("physically_drained", json!(false)),
            ("rooted_runtime_verified", json!(false)),
            ("command_nofile_max", json!(0)),
            ("snapshot_sha256", json!(sha("substitute"))),
            ("bank_epoch", json!(1000)),
            ("rent_collector_all_zero", json!(false)),
            ("extra", Value::Null),
        ] {
            let mut changed = q.clone();
            changed[key] = wrong;
            doc.qualification = pin(root.path(), "qualification", &changed.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{key}");
        }
        doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
        doc.check(&doc.observation, 60)?;
        for item in [
            "new-vote",
            "old-vote",
            "independent",
            "transcript",
            "header",
        ] {
            let path = root.path().join(item);
            let bytes = fs::read(&path)?;
            fs::write(&path, "changed")?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{item}");
            fs::write(&path, bytes)?;
        }
        Ok(())
    }

    #[test]
    fn rooted_header_must_include_new_profile_on_same_real_archive() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, mut q) = fixture(root.path())?;
        let original: Value = serde_json::from_slice(&fs::read(root.path().join("header"))?)?;
        for (path, bad) in [
            (
                "/generation_profile",
                json!(format!(
                    "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1@{}",
                    "b".repeat(40)
                )),
            ),
            ("/snapshot/inode", json!(0)),
            ("/stored_epoch", json!(999)),
            ("/scheduled_epoch", json!(1000)),
            ("/retired", json!(false)),
            ("/zero_rent", json!(false)),
            ("/bank_verified", json!(true)),
        ] {
            let mut changed = original.clone();
            *changed.pointer_mut(path).unwrap() = bad;
            q["header"] = json!(pin(root.path(), "header", &changed.to_string())?);
            doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{path}");
        }
        Ok(())
    }

    #[test]
    fn only_authenticated_fourth_warmup_exit_can_be_reviewed() {
        let view = json!({"epoch":N,"attempt":4,"class":"unknown","phase":"warmup","exit":1,
            "failure_sha256":REPAIR,"result_sha256":RESULT,"drain_sha256":DRAIN,
            "parent_sha256":NODE,"worker_sha256":NODE,"guard_reported":null,"exhausted":null,
            "capture":{"generic_engine_exit":true,"action":{"spec_sha":ORDER,"guard_safe":false},"replay_failure":"checked_v2"},
            "diagnostic":{"spec_sha256":ORDER,"exit":1,"signal":null,"phase":"warmup","stderr_hint":"transaction_mismatch",
                "trace":{"missing_frames":0,"rejected_frames":0,"last":{"seq":17119669,"stage":"failure","activity":"execute",
                    "current":{"slot":431988464,"entry":0,"tx_start":0,"tx_count":1},
                    "applied":{"slot":431988463,"entry":563,"tx_start":1071,"tx_count":0}}},
                "resources":{"memory_oom_events":0,"memory_oom_kill_events":0,"pids_max_events":0}}});
        assert!(failed_warmup(&view));
        for (path, wrong) in [
            ("/epoch", json!(999)),
            ("/attempt", json!(3)),
            ("/class", json!("capacity")),
            ("/guard_reported", json!("measurement failed")),
            ("/exhausted", json!("disk")),
            ("/failure_sha256", json!(FAILURE)),
            ("/drain_sha256", json!(RESULT)),
            ("/result_sha256", json!(sha("result"))),
            ("/parent_sha256", json!(super::super::NODE)),
            ("/capture/generic_engine_exit", json!(false)),
            ("/capture/action/spec_sha", json!(sha("changed"))),
            ("/capture/action/guard_safe", json!(true)),
            ("/capture/replay_failure", json!("absent")),
            ("/diagnostic/stderr_hint", json!("unknown")),
            ("/diagnostic/exit", json!(101)),
            ("/diagnostic/phase", json!("generate")),
            ("/diagnostic/signal", json!(libc::SIGKILL)),
            ("/diagnostic/trace/last/current/tx_start", json!(94)),
            ("/diagnostic/trace/last/current/slot", json!(431988474)),
            ("/diagnostic/trace/last/current/tx_count", json!(4)),
            ("/diagnostic/trace/last/applied/slot", json!(431988464)),
            ("/diagnostic/trace/last/seq", json!(17119668)),
            ("/diagnostic/trace/missing_frames", json!(1)),
            ("/diagnostic/trace/rejected_frames", json!(1)),
            ("/diagnostic/trace/last/applied/entry", json!(45)),
            ("/diagnostic/trace/last/applied/tx_start", json!(1)),
            ("/diagnostic/trace/last/applied/tx_count", json!(1)),
            ("/diagnostic/trace/last/stage", json!("sample")),
            ("/diagnostic/trace/last/activity", json!("verify")),
            ("/diagnostic/resources/memory_oom_events", json!(1)),
            ("/diagnostic/resources/memory_oom_kill_events", json!(1)),
            ("/diagnostic/resources/pids_max_events", Value::Null),
        ] {
            let mut changed = view.clone();
            *changed.pointer_mut(path).unwrap() = wrong;
            assert!(!failed_warmup(&changed), "{path}");
        }
    }

    #[test]
    fn require_retained_a4_status_with_exact_physical_drain() -> Result<()> {
        let proof = json!({"attempt":4, "receipt":"old", "drain_sha256":DRAIN, "drain":{
            "id":OPERATION, "epoch":N, "owner":{"iid":INVOCATION}, "result_sha256":RESULT,
            "physically_drained":true
        }});
        let original = predecessor(&proof)?;
        let mut changed = proof.clone();
        changed["receipt"] = json!("substitute");
        assert_ne!(predecessor(&changed)?, original);
        assert!(predecessor(&Value::Null).is_err());
        for (path, bad) in [
            ("/attempt", json!(3)),
            ("/drain_sha256", json!(sbpf_dump::DRAIN)),
            ("/drain/id", json!(Uuid::new_v4())),
            ("/drain/owner/iid", json!("foreign")),
            ("/drain/physically_drained", json!(false)),
            ("/drain/result_sha256", json!(sbpf_dump::RESULT)),
        ] {
            let mut changed = proof.clone();
            *changed.pointer_mut(path).unwrap() = bad;
            assert!(predecessor(&changed).is_err(), "{path}");
        }
        Ok(())
    }

    #[test]
    fn operation_and_storage_cannot_overlap_previous_attempts() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        let o = doc.observation;
        let h = &o.history;
        assert!(disjoint(h, &o.artifacts, o.operation));
        for id in [h.diagnostic, h.original, h.second, h.third] {
            assert!(!disjoint(h, &o.artifacts, id));
        }
        for prior in h
            .first_artifacts
            .iter()
            .chain(&h.second_artifacts)
            .chain(&h.third_artifacts)
        {
            let mut duplicate = o.artifacts;
            duplicate[1] = *prior;
            assert!(!disjoint(h, &duplicate, o.operation));
        }
        Ok(())
    }

    #[test]
    fn every_historical_role_must_remain_protected_and_a5_unallocated() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        let o = &doc.observation;
        let h = &o.history;
        let check = |rows: &[storage::StorageSummary]| {
            check_assignments(rows, h, &o.artifacts, o.operation)
        };
        let mut rows = Vec::new();
        for (attempt, ids) in [
            (1, h.first_artifacts),
            (2, h.second_artifacts),
            (3, h.third_artifacts),
            (4, o.artifacts),
        ] {
            let creator = format!("e1000-a{attempt}");
            for (id, kind) in ids
                .into_iter()
                .zip([Kind::Snapshot, Kind::Cache, Kind::Archive])
            {
                rows.push(storage::StorageSummary {
                    id,
                    kind,
                    node: "fixture".into(),
                    epoch: N,
                    creator: creator.clone(),
                    phase: storage::Phase::Writing,
                    bytes: 0,
                    reason: String::new(),
                    age_secs: 0,
                    consumers: vec![creator.clone()],
                    measured_free: None,
                    scratch_set: None,
                    controller_restore: false,
                    scratch_objects: None,
                });
            }
        }
        check(&rows)?;
        assert!(check(&rows[..11]).is_err());
        for i in 0..rows.len() {
            let kind = rows[i].kind;
            rows[i].kind = Kind::Failure;
            assert!(check(&rows).is_err());
            rows[i].kind = kind;
            rows[i].phase = storage::Phase::Removing;
            assert!(check(&rows).is_err());
            rows[i].phase = storage::Phase::Writing;
            let consumers = std::mem::take(&mut rows[i].consumers);
            assert!(check(&rows).is_err());
            rows[i].consumers.push("replay-1000-5".into());
            assert!(check(&rows).is_err());
            rows[i].consumers = consumers;
        }
        check(&rows)?;
        let mut allocated: storage::StorageSummary = serde_json::from_value(json!(rows[0]))?;
        allocated.creator = "e1000-a5".into();
        allocated.id = Uuid::new_v4();
        rows.push(allocated);
        assert!(check(&rows).is_err());
        Ok(())
    }

    #[test]
    fn unrelated_attempt_and_running_controller_cannot_open_handback() -> Result<()> {
        let (_root, db, e, id) = crate::engine::abort_fixture()?;
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        put(&db.conn, "pause", &true)?;
        let owner = crate::engine::register(&db, true)?;
        assert!(offline(&db).is_err());
        drop(owner);
        offline(&db)?;
        assert!(inspect_vote_restore(&db, &doc.original, &id, &doc.replacement).is_err());
        assert_eq!(db.epoch(e.epoch)?, e);
        assert!(repair::pending_retry(&db.conn, e.epoch)?.is_none());
        Ok(())
    }

    #[test]
    fn account_checks_refuse_a_live_or_unrelated_campaign_without_taking_storage() -> Result<()> {
        let (_root, db, e, _) = crate::engine::abort_fixture()?;
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        let id = doc.observation.history.diagnostic;
        let drain = sha("diagnostic");
        put(&db.conn, "pause", &true)?;
        let rejected = || -> Result<()> {
            let changes = db.conn.total_changes();
            assert!(check_stopped_accounts(&db, &doc.original, id, &drain).is_err());
            assert!(locked_stopped_accounts(&db, &doc.original, id, &drain).is_err());
            assert_eq!(db.conn.total_changes(), changes);
            assert_eq!(db.epoch(e.epoch)?, e);
            assert!(repair::pending_retry(&db.conn, e.epoch)?.is_none());
            Ok(())
        };
        let owner = crate::engine::register(&db, true)?;
        rejected()?;
        drop(owner);
        rejected()
    }
}
