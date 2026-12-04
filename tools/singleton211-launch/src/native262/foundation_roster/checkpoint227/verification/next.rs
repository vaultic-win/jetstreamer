//! Admit and account for epoch 227 verification through the next checkpoint.
use super::*;

pub(in super::super::super) const RAM: u64 = 8 << 30;
pub(in super::super::super) const DISK: u64 = 128 << 20;

const ORIGINAL_STATE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v1";
const RETRY_PREPARATION_SHA: Option<&str> =
    option_env!("JETSTREAMER_EPOCH227_98111185_RETRY_PREPARATION_SHA256");
const FAILED_INVOCATION: &str = "4bcdf404c72a4398b4842364beef47cd";
const READER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-current-reader-35844779b-qualification-v1/verify_archive",
    "9a6fe12fb2ead69d913d2d56ae247b51e8cc5224e54e7afeb2792a038a8b8995",
);

pub(in super::super::super) struct Route {
    pub(in super::super::super) unit: &'static str,
    pub(in super::super::super) schema: &'static str,
    pub(in super::super::super) quote: &'static str,
    pub(in super::super::super) dispatch: &'static str,
    pub(in super::super::super) verify: &'static str,
    pub(in super::super::super) cpus: &'static str,
    pub(in super::super::super) exclusive_cpus: &'static str,
    selected_cpus: &'static str,
    state: &'static str,
    image: &'static str,
    replay: &'static Scope,
    replay_invocation: &'static str,
    launch_sha: &'static str,
    preparation: (&'static str, &'static str),
    prior_last: u64,
    archive_cap: u64,
    overlap_command: &'static str,
    retained_poh: bool,
}

pub(in super::super::super) const NEXT_VERIFICATION: Route = Route {
    unit: "foundation-227-98111185-checkpoint-verification-v1.service",
    schema: "foundation-epoch227-98111185-checkpoint-verification-roster-v1",
    quote: "epoch227_98111185_verification_quote",
    dispatch: "--verify227-98111185-event",
    verify: "--verify227-98111185-run",
    cpus: CPUS,
    exclusive_cpus: EXCLUSIVE,
    selected_cpus: "18 19",
    state: if RETRY_PREPARATION_SHA.is_some() {
        "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v2"
    } else {
        ORIGINAL_STATE
    },
    image: if RETRY_PREPARATION_SHA.is_some() {
        "/var/lib/jetstreamer/horizon227-98111185-verification-roster-v3/horizon-native262-foundation-roster"
    } else {
        "/var/lib/jetstreamer/horizon227-98111185-verification-roster-v2/horizon-native262-foundation-roster"
    },
    replay: &NEXT,
    replay_invocation: "6cb53bb58a0449b2812ada8709d25689",
    launch_sha: "c509c23e22f09e1afd1e572600b2982abb36849306c49c115f3904857276ddfd",
    preparation: match RETRY_PREPARATION_SHA {
        Some(sha) => (
            "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-overlap-tools-v2/preparation.json",
            sha,
        ),
        None => (
            "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-overlap-tools-v1/preparation.json",
            "ffd3ca5d314492049c7774e15aba914980c543af0d833e30b8acfbc07cb7feed",
        ),
    },
    prior_last: REPAIR.last,
    archive_cap: 16 << 30,
    overlap_command: "compare-227-98111185-retained-overlap",
    retained_poh: RETRY_PREPARATION_SHA.is_some(),
};

pub(in super::super::super) const FOLLOWING_VERIFICATION: Route = Route {
    unit: "foundation-227-98118328-checkpoint-verification-v1.service",
    schema: "foundation-epoch227-98118328-checkpoint-verification-roster-v1",
    quote: "epoch227_98118328_verification_quote",
    dispatch: "--verify227-98118328-event",
    verify: "--verify227-98118328-run",
    cpus: "24-25",
    exclusive_cpus: "24-25,88-89",
    selected_cpus: "24 25",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98118328-private-verification-v1",
    image: "/var/lib/jetstreamer/horizon227-98118328-verification-roster-v3/horizon-native262-foundation-roster",
    replay: &FOLLOWING,
    replay_invocation: "f8987a38156a4d6d9401e47e88b8759c",
    launch_sha: "b4588c5995712d08ef1308e6582253c4cc7e9e1c26a0576770b9f995df2f4137",
    preparation: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98118328-overlap-tools-v1/verification-preparation.json",
        "89147358c87c634b310f5647133fc42e532b458c5ed1e2831740286cbbaf6273",
    ),
    prior_last: NEXT.last,
    archive_cap: 20 << 30,
    overlap_command: "compare-227-98118328-retained-overlap",
    retained_poh: false,
};

pub(in super::super::super) const EXTENSION_VERIFICATION: Route = Route {
    unit: "foundation-227-98125998-checkpoint-verification-v1.service",
    schema: "foundation-epoch227-98125998-checkpoint-verification-roster-v1",
    quote: "epoch227_98125998_verification_quote",
    dispatch: "--verify227-98125998-event",
    verify: "--verify227-98125998-run",
    cpus: "24-25",
    exclusive_cpus: "24-25,88-89",
    selected_cpus: "24 25",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98125998-private-verification-v1",
    image: "/var/lib/jetstreamer/horizon227-98125998-verification-roster-v1/horizon-native262-foundation-roster",
    replay: &EXTENSION,
    replay_invocation: "19c5b5ddc16541c1b3fc8da1696b880b",
    launch_sha: "e59aa6ec6c34901bfb5cc236d03d4aca7bd1c524775cb7ed8bbcca8d7c5c7b4d",
    preparation: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98125998-overlap-tools-v1/verification-preparation.json",
        "1c6f5eb3925bf2703a103faa2c50874b595dfa8c33d45a562098029580465541",
    ),
    prior_last: FOLLOWING.last,
    archive_cap: 24 << 30,
    overlap_command: "compare-227-98125998-retained-overlap",
    retained_poh: false,
};

pub(in super::super::super) const CHECKPOINT_98133478_VERIFICATION: Route = Route {
    unit: "foundation-227-98133478-checkpoint-verification-v1.service",
    schema: "foundation-epoch227-98133478-checkpoint-verification-roster-v1",
    quote: "epoch227_98133478_verification_quote",
    dispatch: "--verify227-98133478-event",
    verify: "--verify227-98133478-run",
    cpus: "24-25",
    exclusive_cpus: "24-25,88-89",
    selected_cpus: "24 25",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98133478-private-verification-v1",
    image: "/var/lib/jetstreamer/horizon227-98133478-verification-roster-v1/horizon-native262-foundation-roster",
    replay: &CHECKPOINT_98133478,
    replay_invocation: "de452402afdc45b59461c80bdff4cb6e",
    launch_sha: "1e46da8aec70729071c69392ff15aef64ece265ba5edc0610452b8c3005f086e",
    preparation: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98133478-overlap-tools-v1/verification-preparation.json",
        "f6c352641f6cecdba56c9b441bc659d64aa4cc4372d2bf4d1e532d34244e2c6a",
    ),
    prior_last: EXTENSION.last,
    archive_cap: 28 << 30,
    overlap_command: "compare-227-98133478-retained-overlap",
    retained_poh: false,
};

pub(in super::super::super) const CHECKPOINT_98140845_VERIFICATION: Route = Route {
    unit: "foundation-227-98140845-checkpoint-verification-v1.service",
    schema: "foundation-epoch227-98140845-checkpoint-verification-roster-v1",
    quote: "epoch227_98140845_verification_quote",
    dispatch: "--verify227-98140845-event",
    verify: "--verify227-98140845-run",
    cpus: "24-25",
    exclusive_cpus: "24-25,88-89",
    selected_cpus: "24 25",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98140845-private-verification-v1",
    image: "/var/lib/jetstreamer/horizon227-98140845-verification-roster-v1/horizon-native262-foundation-roster",
    replay: &CHECKPOINT_98140845,
    replay_invocation: "ce27572689594238b42b47d2cc5cef69",
    launch_sha: "c1313fe6a426af1076a49da7a053446c46fd23ed51b6359a9594e6342ab6d123",
    preparation: (
        "/var/lib/jetstreamer/horizon227-checkpoint-98140845-overlap-tools-v1/verification-preparation.json",
        "e4c6b7cac33e815818ccaf6ed3c8e1cd637139b9414f15c085d886b8060f4fa5",
    ),
    prior_last: CHECKPOINT_98133478.last,
    archive_cap: 32 << 30,
    overlap_command: "compare-227-98140845-retained-overlap",
    retained_poh: false,
};

pub(in super::super::super) const ROUTES: &[Route] = &[
    NEXT_VERIFICATION,
    FOLLOWING_VERIFICATION,
    EXTENSION_VERIFICATION,
    CHECKPOINT_98133478_VERIFICATION,
    CHECKPOINT_98140845_VERIFICATION,
];

impl Route {
    fn launch_ref(&self) -> Bound {
        Bound::new(
            Path::new(self.replay.state).join("launch.json"),
            self.launch_sha,
        )
    }

    fn archive_identity(&self, archive: &Bound) -> Result<Value> {
        let path = Path::new(self.replay.run_root)
            .join(format!("output/epoch-227-through-{}.jet", self.replay.last));
        archive_identity_in(archive, &path, self.archive_cap)
    }

    fn positions(&self) -> u64 {
        self.replay.last - FIRST_ARCHIVE + 1
    }

    fn shared(&self) -> u64 {
        self.prior_last - FIRST_ARCHIVE + 1
    }

    fn full_poh_matches(&self, log: &str) -> bool {
        log.lines().any(|line| {
            line.trim()
                .strip_prefix("slot frames visited: ")
                .and_then(|count| count.replace(',', "").parse::<u64>().ok())
                == Some(self.positions())
        }) && log.lines().any(|line| {
            line.trim().starts_with("PoH recompute: ") && line.ends_with(" OK, 0 mismatched")
        }) && log.contains(&format!(
            "CANONICAL TERMINAL OK: expected slot={} blockhash={}",
            self.replay.last, self.replay.blockhash
        ))
    }

    fn schema_for(&self, phase: &str) -> String {
        format!("foundation-epoch227-{}-{phase}-v1", self.replay.last)
    }
}

fn retained_poh(n: &mut Native, terminal: &Bound, archive: &Bound, stamp: &Value) -> Result<Bound> {
    let state = Path::new(ORIGINAL_STATE);
    let plan = Bound::new(
        state.join("admission.json"),
        "02af096d2b7cbd8fa14e1ccc8678ead4f3274167544df274de4df9fda505da1d",
    );
    let launch = Bound::new(
        state.join("launch.json"),
        "3d003cb5ee1e3ea7c4492fdf65fb0d531f09db668fe9abd2e9fd30c4329cf5dd",
    )
    .sealed()?;
    let fit = binding(&plan.sealed()?["roster"])?.sealed()?;
    let original = &fit[NEXT_VERIFICATION.quote];
    ensure!(
        launch["admission"] == json!(plan)
            && launch["owner"]["InvocationID"] == FAILED_INVOCATION
            && launch["owner"]["Id"] == NEXT_VERIFICATION.unit
            && original["terminal"] == json!(terminal)
            && original["archive"] == json!(archive)
            && original["archive_identity"] == *stamp,
        "epoch 227 retained PoH is outside the original admitted archive scope"
    );
    let exit = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", NEXT_VERIFICATION.unit),
            &format!("INVOCATION_ID={FAILED_INVOCATION}"),
            "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15",
        ],
    )?;
    let exit: Value =
        serde_json::from_slice(&exit).context("epoch 227 overlap failure PID 1 exit")?;
    ensure!(
        exit["UNIT"] == NEXT_VERIFICATION.unit
            && exit["INVOCATION_ID"] == FAILED_INVOCATION
            && exit["EXIT_CODE"] == "exited"
            && exit["EXIT_STATUS"] == "1",
        "epoch 227 retained overlap failure has a different PID 1 exit"
    );
    let poh = Bound::new(
        state.join("full-poh.log"),
        "2318cad5b456d2c92e2e17e80863f18c71c66a667cc5966b27d0b27cdf798c7a",
    );
    poh.artifact()?;
    Ok(poh)
}

pub(in super::super::super) fn prepare(route: &Route, n: &mut Native) -> Result<Value> {
    let terminal = state_binding(route.replay, "terminal.json")?;
    let result = terminal.sealed()?;
    let replay = registration(route.replay, &route.launch_ref())?;
    ensure!(
        replay["invocation_id"] == route.replay_invocation
            && check_terminal(route.replay, &result, &replay, &route.launch_ref())? == 0
            && result["terminal_checkpoint_verified"] == true,
        "epoch 227 needs its exact verified checkpoint at {}",
        route.replay.last
    );
    require_guard_drained(n, route.replay)?;
    for unit in [route.replay.unit, route.replay.controller, super::UNIT]
        .into_iter()
        .chain(ROUTES.iter().map(|stage| stage.unit))
    {
        let owner = n.show_fields(unit, "Id,ActiveState,InvocationID,ControlGroup,MainPID,Job")?;
        ensure!(
            drained(&owner, unit),
            "epoch 227 verification conflicts with {unit}"
        );
    }
    let pid1 = binding(&result["pid1"])?;
    let events = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", route.replay.unit),
            &format!("INVOCATION_ID={}", route.replay_invocation),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&events).context("epoch 227 next replay PID 1 exit")?;
    ensure!(
        pid1.path == Path::new(route.replay.state).join("pid1.jsonl")
            && pid1
                .bytes(true)?
                .split(|byte| *byte == b'\n')
                .any(|line| serde_json::from_slice::<Value>(line).is_ok_and(|row| row == event)),
        "epoch 227 next replay PID 1 evidence differs"
    );
    let preparation = Bound::new(route.preparation.0, route.preparation.1);
    let prepared = preparation.sealed()?;
    let predecessor = binding(&prepared["predecessor"])?;
    if let Some(previous) = ROUTES
        .iter()
        .find(|previous| previous.replay.last == route.prior_last)
    {
        require_completed(previous, n, &predecessor)?;
    } else {
        super::require_completed(n, &predecessor)?;
    }
    let image = installed(route.image)?;
    let current = std::env::current_exe()?;
    if current != image.path {
        // The current fleet needs a new dispatch image while the already
        // qualified verifier remains bound to its original executable.
        const DISPATCH_98133478: &str =
            "/var/lib/jetstreamer/horizon227-98133478-current-dispatch-build-v1/output/horizon-native262-foundation-roster";
        const COLD_DISPATCH_98133478: &str =
            "/var/lib/jetstreamer/horizon227-cold-verifier-dispatch-build-v1/output/horizon-native262-foundation-roster";
        const LIVE_231_DISPATCH_98133478: &str =
            "/var/lib/jetstreamer/horizon227-cold-verifier-live-231-build-v1/output/horizon-native262-foundation-roster";
        const LIVE_266_CUSTODY_DISPATCH_98133478: &str =
            "/var/lib/jetstreamer/horizon227-cold-verifier-live-231-and-266-holding-build-v1/output/horizon-native262-foundation-roster";
        let dispatcher = [
            DISPATCH_98133478,
            COLD_DISPATCH_98133478,
            LIVE_231_DISPATCH_98133478,
            LIVE_266_CUSTODY_DISPATCH_98133478,
        ]
        .into_iter()
        .find(|path| current == Path::new(path))
        .context("foreign epoch 227 verification dispatcher")?;
        ensure!(route.replay.last == CHECKPOINT_98133478.last, "foreign epoch 227 verification route");
        installed(dispatcher)?;
    }
    ensure!(
        prepared["launch"] == json!(route.launch_ref())
            && prepared["full_poh_positions"] == route.positions()
            && prepared["overlap_positions"] == route.shared()
            && prepared["publication_authorized"] == false,
        "epoch 227 next verification preparation differs"
    );
    let compare = binding(&prepared["image"])?;
    let reader = Bound::new(READER.0, READER.1);
    if route.replay.last >= FOLLOWING.last {
        ensure!(
            prepared["schema"] == route.schema_for("verification-preparation")
                && prepared["reader"] == json!(reader)
                && prepared["overlap_command"] == route.overlap_command
                && prepared["replay_invocation"] == route.replay_invocation,
            "epoch 227 following verification preparation differs"
        );
    }
    if route.replay.last == EXTENSION.last {
        ensure!(
            prepared["terminal"] == json!(terminal),
            "epoch 227 extension verification terminal changed after preparation"
        );
    }
    compare.artifact()?;
    reader.artifact()?;
    let archive = binding(&result["private_output"])?;
    let stamp = route.archive_identity(&archive)?;
    let mut scope = json!({
        "unit":route.unit,"replay_launch":route.launch_ref(),"terminal":terminal,"archive":archive,
        "archive_identity":stamp,"reader":reader,"comparator":compare,"image":image,
        "preparation":preparation,"positions":route.positions(),"shared_positions":route.shared(),
        "archive_copy_bytes":0,"publication_authorized":false
    });
    if route.retained_poh {
        let poh = retained_poh(n, &terminal, &archive, &stamp)?;
        ensure!(
            prepared["schema"]
                == "foundation-epoch227-98111185-private-overlap-retry-preparation-v2"
                && prepared["retained_full_poh"] == json!(poh),
            "epoch 227 retry preparation differs from its retained PoH"
        );
        scope["retained_full_poh"] = json!(poh);
    }
    Ok(scope)
}

pub(in super::super) fn completed_predecessor(
    route: &Route,
    expected_replay: &Bound,
) -> Result<Bound> {
    ensure!(
        *expected_replay == route.launch_ref(),
        "epoch 227 predecessor invocation changed"
    );
    let terminal_ref = state_binding(route.replay, "terminal.json")?;
    let terminal = terminal_ref.sealed()?;
    let replay = registration(route.replay, expected_replay)?;
    ensure!(
        check_terminal(route.replay, &terminal, &replay, expected_replay)? == 0
            && terminal["terminal_checkpoint_verified"] == true,
        "epoch 227 predecessor did not reach the verified checkpoint"
    );
    let state = Path::new(route.state);
    let path = state.join("verification.json");
    let reference = Bound::new(&path, hash(&path)?);
    let proof = reference.sealed()?;
    let launched_ref = binding(&proof["launch"])?;
    ensure!(
        launched_ref.path == state.join("launch.json"),
        "foreign epoch 227 verifier launch"
    );
    let launched = launched_ref.sealed()?;
    let scope = checked_admission(route, &binding(&launched["admission"])?)?;
    let archive = binding(&terminal["private_output"])?;
    ensure!(
        proof["schema"] == route.schema_for("private-full-and-overlap")
            && proof["replay_invocation"] == route.replay_invocation
            && proof["verification_invocation"] == launched["owner"]["InvocationID"]
            && launched["owner"]["Id"] == route.unit
            && proof["positions"] == route.positions()
            && proof["overlap_positions"] == route.shared()
            && proof["slots"] == json!([FIRST_ARCHIVE, route.replay.last])
            && proof["terminal"] == json!(terminal_ref)
            && proof["archive"] == json!(archive)
            && proof["terminal_blockhash"] == route.replay.blockhash
            && proof["publication_authorized"] == false
            && scope["terminal"] == json!(terminal_ref)
            && scope["archive"] == json!(archive),
        "epoch 227 full PoH and overlap proof does not match the retained predecessor"
    );
    match fs::symlink_metadata(&archive.path) {
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
            holding227::retired_archive(route.replay.last, &archive, &reference, &scope["archive_identity"])?;
        }
        _ => ensure!(scope["archive_identity"] == route.archive_identity(&archive)?,
            "epoch 227 retained predecessor archive identity changed"),
    }
    let poh = binding(&proof["full_poh"])?;
    let overlap = binding(&proof["normalized_overlap"])?;
    let retained_poh_matches = if route.retained_poh {
        poh.path == Path::new(ORIGINAL_STATE).join("full-poh.log")
            && scope["retained_full_poh"] == json!(poh)
    } else {
        poh.path == state.join("full-poh.log")
    };
    ensure!(
        retained_poh_matches && overlap.path == state.join("overlap.json"),
        "foreign epoch 227 verification transcripts"
    );
    poh.artifact()?;
    overlap.artifact()?;
    Ok(reference)
}

pub(in super::super::super) fn require_completed(
    route: &Route,
    n: &mut Native,
    reference: &Bound,
) -> Result<()> {
    ensure!(
        *reference == completed_predecessor(route, &route.launch_ref())?,
        "epoch 227 verification changed"
    );
    let verified = reference.sealed()?;
    // A historical receipt can revalidate ancestry. A fresh comparison still
    // needs its immediate predecessor's bytes on the replay filesystem.
    route.archive_identity(&binding(&verified["archive"])?)?;
    let iid = text(&verified, "verification_invocation")?;
    ensure!(hex(iid, 32), "invalid epoch 227 verification invocation");
    require_guard_drained(n, route.replay)?;
    for unit in [route.unit, route.replay.unit, route.replay.controller] {
        let owner = n.show_fields(unit, "Id,ActiveState,InvocationID,MainPID,ControlGroup,Job")?;
        ensure!(
            drained(&owner, unit),
            "epoch 227 predecessor still owns {unit}"
        );
    }
    let journal = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", route.unit),
            &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&journal).context("epoch 227 verifier PID 1 success")?;
    ensure!(
        event["INVOCATION_ID"] == iid && event["UNIT"] == route.unit,
        "foreign epoch 227 verifier terminal"
    );
    Ok(())
}

fn checked_admission(route: &Route, reference: &Bound) -> Result<Value> {
    ensure!(
        reference.path == Path::new(route.state).join("admission.json"),
        "foreign epoch 227 plan"
    );
    let admission = reference.sealed()?;
    let fit = binding(&admission["roster"])?.sealed()?;
    let scope = &fit[route.quote];
    ensure!(
        admission["schema"] == route.schema_for("private-verifier-admission")
            && admission["publication_authorized"] == false
            && fit["schema"] == route.schema
            && fit["capacity"]["fits"] == true
            && fit["capacity"]["cpus"] == route.selected_cpus
            && fit["capacity"]["candidate_total_memory_bytes"] == RAM
            && fit["capacity"]["candidate_disk_bytes"] == DISK
            && scope["unit"] == route.unit
            && scope["replay_launch"] == json!(route.launch_ref())
            && scope["publication_authorized"] == false
            && scope["positions"] == route.positions()
            && scope["shared_positions"] == route.shared(),
        "epoch 227 next verifier exceeds its admitted scope"
    );
    Ok(scope.clone())
}

fn owner_for(route: &Route, n: &mut Native, admission: &Bound) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(route.unit, OWNER_FIELDS)?;
    let memory = live::finite_owner(&owner, route.unit, text(&owner, "InvocationID")?, RAM)?;
    let pid: u64 = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let command = [route.image, route.verify, &admission.sha256].join("\0") + "\0";
    ensure!(
        owner["AllowedCPUs"] == route.cpus
            && fs::read_link(proc.join("exe"))? == Path::new(route.image)
            && fs::read(proc.join("cmdline"))? == command.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 227 next verifier invocation or process changed"
    );
    Ok(AuxiliaryOwner {
        launch: admission.clone(),
        owner,
        memory,
        ticks,
    })
}

pub(in super::super::super) fn active(route: &Route, n: &mut Native) -> Result<AuxiliaryOwner> {
    let state = Path::new(route.state);
    let admission = Bound::new(
        state.join("admission.json"),
        hash(&state.join("admission.json"))?,
    );
    checked_admission(route, &admission)?;
    let launch = Bound::new(state.join("launch.json"), hash(&state.join("launch.json"))?);
    let proof = launch.sealed()?;
    let mut active = owner_for(route, n, &admission)?;
    ensure!(
        proof["schema"] == route.schema_for("private-verifier-launch")
            && proof["admission"] == json!(admission)
            && proof["process_start_ticks"] == active.ticks,
        "epoch 227 next verifier launch binding changed"
    );
    live::same_owner(&proof["owner"], &active.owner)?;
    active.launch = launch;
    Ok(active)
}

pub(in super::super::super) fn dispatch(
    route: &Route,
    n: &mut Native,
    fit: &Bound,
) -> Result<Bound> {
    let measured = fit.sealed()?;
    ensure!(
        measured["schema"] == route.schema
            && measured["capacity"]["fits"] == true
            && latest_completion()? == binding(&measured["completion"])?
            && prepare(route, n)? == measured[route.quote],
        "epoch 227 next verification requires a fresh complete fit"
    );
    let state = Path::new(route.state);
    fs::DirBuilder::new().mode(0o700).create(state)?;
    let admission = save_json(
        state,
        "admission.json",
        &json!({
            "schema":route.schema_for("private-verifier-admission"),"roster":fit,"publication_authorized":false
        }),
    )?;
    checked_admission(route, &admission)?;
    n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            "--no-block",
            "--service-type=exec",
            &format!("--unit={}", route.unit),
            "--property=MemoryMax=8G",
            "--property=MemorySwapMax=0",
            &format!("--property=AllowedCPUs={}", route.cpus),
            "--property=KillMode=control-group",
            "--property=Restart=no",
            "--property=RuntimeMaxSec=9000",
            "--property=LimitFSIZE=16M",
            "--property=LimitCORE=0",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
            "--property=ProtectControlGroups=yes",
            "--property=NoNewPrivileges=yes",
            "--property=PrivateNetwork=yes",
            "--property=UMask=0077",
            &format!("--property=ReadWritePaths={}", route.state),
            "--setenv=RUST_MIN_STACK=67108864",
            "--",
            route.image,
            route.verify,
            &admission.sha256,
        ],
    )?;
    for _ in 0..50 {
        let owner = n.show_fields(route.unit, "Id,ActiveState,InvocationID,MainPID")?;
        if owner["ActiveState"] == "active"
            && owner["MainPID"].as_str().is_some_and(|pid| pid != "0")
        {
            let actual = owner_for(route, n, &admission)?;
            return save_json(
                state,
                "launch.json",
                &json!({
                    "schema":route.schema_for("private-verifier-launch"),"admission":admission,"owner":actual.owner,
                    "process_start_ticks":actual.ticks,"publication_authorized":false
                }),
            );
        }
        ensure!(
            owner["ActiveState"] != "failed",
            "epoch 227 verifier failed at startup"
        );
        std::thread::sleep(std::time::Duration::from_millis(150));
    }
    bail!("epoch 227 verifier did not return a live invocation");
}

pub(in super::super::super) fn execute(route: &Route, sha: &str) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0 && std::env::current_exe()? == Path::new(route.image),
        "foreign epoch 227 next verifier image"
    );
    let state = Path::new(route.state);
    let admission = Bound::new(state.join("admission.json"), sha);
    let scope = checked_admission(route, &admission)?;
    let invocation = std::env::var("INVOCATION_ID")?;
    ensure!(
        hex(&invocation, 32)
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{}", route.unit),
        "epoch 227 next verification is outside its admitted cgroup"
    );
    let launch_file = state.join("launch.json");
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(12);
    while !launch_file.is_file() {
        ensure!(
            std::time::Instant::now() < deadline,
            "awaiting epoch 227 verification launch"
        );
        std::thread::sleep(std::time::Duration::from_millis(100));
    }
    let launch = Bound::new(&launch_file, hash(&launch_file)?);
    let owner = launch.sealed()?;
    ensure!(
        owner["schema"] == route.schema_for("private-verifier-launch")
            && owner["admission"] == json!(admission)
            && owner["owner"]["InvocationID"] == invocation
            && owner["owner"]["MainPID"] == std::process::id().to_string(),
        "epoch 227 next verification launch changed"
    );
    let archive = binding(&scope["archive"])?;
    let terminal = binding(&scope["terminal"])?;
    ensure!(
        route.archive_identity(&archive)? == scope["archive_identity"],
        "epoch 227 archive changed"
    );
    let full = if route.retained_poh {
        let full = binding(&scope["retained_full_poh"])?;
        ensure!(
            full.path == Path::new(ORIGINAL_STATE).join("full-poh.log"),
            "foreign retained epoch 227 full PoH"
        );
        full
    } else {
        step(
            state,
            "full-poh.log",
            &binding(&scope["reader"])?,
            &[
                archive.path.to_str().context("archive path")?,
                "--full",
                "--anchor",
                &(FIRST_ARCHIVE - 1).to_string(),
                ANCHOR,
                "--expected-terminal",
                &route.replay.last.to_string(),
                route.replay.blockhash,
                "--threads",
                "2",
            ],
        )?
    };
    let log = String::from_utf8(full.bytes(true)?)?;
    ensure!(
        route.full_poh_matches(&log),
        "epoch 227 full PoH did not certify all slots through {}",
        route.replay.last
    );
    let overlap = step(
        state,
        "overlap.json",
        &binding(&scope["comparator"])?,
        &[route.overlap_command, &terminal.sha256],
    )?;
    let result = overlap.sealed()?;
    ensure!(
        result["schema"] == route.schema_for("retained-overlap")
            && result["positions"] == route.shared()
            && result["successor_terminal"] == json!(terminal)
            && result["successor_archive"] == json!(archive)
            && result["successor_invocation"] == route.replay_invocation
            && result["publication_authorized"] == false
            && route.archive_identity(&archive)? == scope["archive_identity"],
        "epoch 227 normalized overlap does not bind the admitted checkpoint"
    );
    terminal.sealed()?;
    Ok(json!(save_json(
        state,
        "verification.json",
        &json!({
            "schema":route.schema_for("private-full-and-overlap"),
            "epoch":227,"verification_invocation":invocation,"replay_invocation":route.replay_invocation,
            "launch":launch,"terminal":terminal,"archive":archive,"slots":[FIRST_ARCHIVE,route.replay.last],
            "positions":route.positions(),"overlap_positions":route.shared(),"full_poh":full,"normalized_overlap":overlap,
            "terminal_blockhash":route.replay.blockhash,"publication_authorized":false
        })
    )?))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn full_poh_is_bound_to_the_routes_coverage_and_terminal() {
        let log = |positions, route: &Route| {
            format!(
                "slot frames visited: {positions}\nPoH recompute: 228 OK, 0 mismatched\nCANONICAL TERMINAL OK: expected slot={} blockhash={}\n",
                route.replay.last, route.replay.blockhash
            )
        };
        assert!(NEXT_VERIFICATION.full_poh_matches(&log("47,186", &NEXT_VERIFICATION)));
        assert!(FOLLOWING_VERIFICATION.full_poh_matches(&log("54,329", &FOLLOWING_VERIFICATION)));
        assert!(EXTENSION_VERIFICATION.full_poh_matches(&log("61,999", &EXTENSION_VERIFICATION)));
        let checkpoint = &CHECKPOINT_98133478_VERIFICATION;
        assert!(checkpoint.full_poh_matches(&log("69,479", checkpoint)));
        assert!(!checkpoint.full_poh_matches(&log("61,999", checkpoint)));
        assert_eq!(checkpoint.shared(), EXTENSION_VERIFICATION.positions());
        let next = &CHECKPOINT_98140845_VERIFICATION;
        assert!(next.full_poh_matches(&log("76,846", next)));
        assert!(!next.full_poh_matches(&log("69,479", next)));
        assert_eq!(next.shared(), checkpoint.positions());
        assert!(!EXTENSION_VERIFICATION.full_poh_matches(&log("54,329", &EXTENSION_VERIFICATION)));
        assert!(!FOLLOWING_VERIFICATION.full_poh_matches(&log("47,186", &FOLLOWING_VERIFICATION)));
        assert!(!FOLLOWING_VERIFICATION.full_poh_matches(&log("54,329", &NEXT_VERIFICATION)));
    }
}
