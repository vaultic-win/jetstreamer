//! Book the strict epoch 227 comparison across Foundation observations.
use super::*;
use std::os::unix::fs::DirBuilderExt;

pub(super) const UNIT: &str = "foundation-227-98193743-private-overlap-v1.service";
pub(super) const CPUS: &str = "48-51";
pub(super) const EXCLUSIVE: &str = "48-51,112-115";
pub(super) const DISK: u64 = 64 << 20;
pub(super) const CHECK: &str = "--check-227-98193743-overlap";
pub(super) const DISPATCH: &str = "--dispatch-227-98193743-overlap";
pub(super) const FINISH: &str = "--finish-227-98193743-overlap";
const MEMORY: u64 = 12 << 30;
const STATE: &str = "/var/lib/jetstreamer/horizon227-98193743-overlap-production-v1";
const BUILD: &str = "/var/lib/jetstreamer/horizon227-98193743-overlap-build-v1";
const COMMAND: &str = "compare-227-98193743-retained-overlap";
const ADMISSION: &str = "foundation-epoch227-98193743-overlap-admission-v1";
const LAUNCH: &str = "foundation-epoch227-98193743-overlap-launch-v1";
const SCOPE_SHA: &str = "9b44f50268930d69654907b91f429f1208e516151c074cdf9c0a3a9636dd73da";
const COMPILER_SHA: &str = "84b1b15e5e4d8196318dbcb4702856b74d80d0faceec0247d031e220c0a3dedc";
pub(super) const NEXT_UNIT: &str = "foundation-227-98201772-private-overlap-v1.service";
pub(super) const CHECKPOINT_98209556_UNIT: &str =
    "foundation-227-98209556-private-overlap-v1.service";
pub(super) const COMPARISON_UNITS: [&str; 3] = [UNIT, NEXT_UNIT, CHECKPOINT_98209556_UNIT];
pub(super) const NEXT_DISK: u64 = 128 << 20;
pub(super) const NEXT_MEMORY: u64 = 16 << 30;

const WATCHER_UNIT: &str = "epoch231-99919374-retained-repair-terminal-v1.service";
const WATCHER_RECEIPT: &str =
    "/var/lib/jetstreamer/horizon231-99919374-retained-repair-runtime-v1/terminal-watcher.json";
const WATCHER_SHA: &str = "e65a07cdfc369a8e60c5faf34f3c5c6ca0bdfce799583eff91f5d03af6b5fda4";

struct Inputs {
    binary: Bound,
    scope: Value,
    terminal: Bound,
    verification: Bound,
    predecessor: Value,
    successor: Value,
}

impl Inputs {
    fn open() -> Result<Self> {
        let root = Path::new(BUILD);
        let compiler =
            Bound::new(root.join("compiler-qualification.json"), COMPILER_SHA).sealed()?;
        let binary = binding(&compiler["binary"])?;
        binary.artifact()?;
        let scope = Bound::new(root.join("scope.json"), SCOPE_SHA).sealed()?;
        let terminal = binding(&scope["terminal"])?;
        let verification = binding(&scope["verification"])?;
        let predecessor = binding(&scope["predecessor_terminal"])?.sealed()?;
        let successor = terminal.sealed()?;
        for (proof, terminal, closed, positions) in [
            (
                binding(&scope["predecessor_verification"])?,
                binding(&scope["predecessor_terminal"])?,
                &predecessor,
                30_178,
            ),
            (verification.clone(), terminal.clone(), &successor, 37_840),
        ] {
            let proof = proof.sealed()?;
            let archive = &proof["archive"];
            let source = identity(Path::new(text(archive, "path")?))?;
            ensure!(
                closed["epoch"] == 227
                    && closed["exit_status"] == 0
                    && closed["producer_drained"] == true
                    && closed["guard_drained"] == true
                    && closed["terminal_checkpoint_verified"] == true
                    && proof["full_poh_verified"] == true
                    && proof["verified"] == true
                    && proof["producer_invocation"] == closed["invocation_id"]
                    && proof["terminal"] == json!(terminal)
                    && proof["positions"] == positions
                    && proof["publication_authorized"] == false
                    && archive["path"] == closed["private_output"]["path"]
                    && archive["sha256"] == closed["private_output"]["sha256"]
                    && archive["identity"]["device"] == source.0
                    && archive["identity"]["inode"] == source.1
                    && archive["identity"]["bytes"] == source.2
                    && archive["identity"]["mtime_ns"].as_i64()
                        == source
                            .6
                            .checked_mul(1_000_000_000)
                            .and_then(|time| time.checked_add(source.7))
                    && archive["identity"]["ctime_ns"].as_i64()
                        == source
                            .8
                            .checked_mul(1_000_000_000)
                            .and_then(|time| time.checked_add(source.9)),
                "epoch 227 overlap archive or closed full-PoH evidence changed"
            );
        }
        Ok(Self {
            binary,
            scope,
            terminal,
            verification,
            predecessor,
            successor,
        })
    }

    fn argv(&self) -> Result<[&str; 4]> {
        Ok([
            self.binary.path.to_str().context("comparator path")?,
            COMMAND,
            &self.terminal.sha256,
            &self.verification.sha256,
        ])
    }

    fn check_result(&self, result: &Value) -> Result<()> {
        ensure!(
            result["schema"] == "foundation-epoch227-98193743-retained-overlap-v1"
                && result["epoch"] == 227
                && result["first_slot"] == 98_155_904
                && result["last_slot"] == 98_186_081
                && result["positions"] == 30_178
                && result["predecessor_verification"] == self.scope["predecessor_verification"]
                && result["successor_verification"] == json!(self.verification)
                && result["successor_terminal"] == json!(self.terminal)
                && result["predecessor_archive"] == self.predecessor["private_output"]
                && result["successor_archive"] == self.successor["private_output"]
                && result["successor_invocation"] == self.successor["invocation_id"]
                && result["terminal_overlap_blockhash"] == self.predecessor["terminal_blockhash"]
                && result["strict_overlap_accepted"] == true
                && result["publication_authorized"] == false
                && hex(text(result, "normalized_sha256")?, 64),
            "epoch 227 result does not prove the complete strict overlap"
        );
        Ok(())
    }
}

fn sealed(path: &Path) -> Result<Bound> {
    trusted_parents(path)?;
    let bound = Bound::new(path, hash(path)?);
    bound.sealed()?;
    Ok(bound)
}

fn idle(n: &mut Native) -> Result<()> {
    let state = n.show_fields(UNIT, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        state["ActiveState"] == "inactive"
            && state["MainPID"] == "0"
            && state["ControlGroup"] == ""
            && state["Job"] == "",
        "epoch 227 overlap is still live"
    );
    Ok(())
}

fn fit(n: &mut Native, roster: &Value) -> Result<Value> {
    let caps = &roster["capacity"];
    ensure!(
        roster["schema"] == "foundation-active-capacity-census-v1"
            && caps["protected_226_suffix_state"] == "verified-closed",
        "epoch 227 overlap requires a complete native roster and protected epoch 226"
    );
    let exclusive = units::parse_cpu_list(EXCLUSIVE)?;
    replay296::verify_cpu_group(CPUS, &exclusive)?;
    let mut accounted = BTreeSet::new();
    for (unit, owner) in roster["owners"].as_object().context("native owners")? {
        require_disjoint_cpus(227, &exclusive, unit, &owner["systemd"])?;
        accounted.insert(unit.as_str());
    }
    for guard in roster["periodic_guards"]
        .as_object()
        .context("native guards")?
        .values()
    {
        let unit = text(guard, "unit")?;
        let current = n.show_fields(unit, "AllowedCPUs,CPUQuotaPerSecUSec")?;
        ensure!(
            !text(&current, "AllowedCPUs")?.is_empty()
                || (unit == replay296::GUARD_SERVICE && current["CPUQuotaPerSecUSec"] == "1s"),
            "epoch 227 overlap guard CPU placement is unbound: {unit}"
        );
        require_disjoint_cpus(227, &exclusive, unit, &current)?;
        accounted.insert(unit);
    }
    let watchers = n.run(
        "/usr/bin/systemctl",
        &[
            "list-units",
            "--type=service",
            "--state=running,activating",
            "--plain",
            "--no-pager",
            "--no-legend",
        ],
    )?;
    let mut support = Value::Null;
    for unit in std::str::from_utf8(&watchers)?
        .lines()
        .filter_map(|line| line.split_whitespace().next())
    {
        if accounted.contains(unit)
            || ![
                "qa-",
                "epoch",
                "horizon-",
                "foundation-",
                "archive-",
                "jetstreamer-",
            ]
            .iter()
            .any(|prefix| unit.starts_with(prefix))
        {
            continue;
        }
        ensure!(unit == WATCHER_UNIT, "unbooked overlap watcher {unit}");
        let receipt = Bound::new(WATCHER_RECEIPT, WATCHER_SHA).sealed()?;
        let current = n.show_fields(unit, OWNER_FIELDS)?;
        ensure!(
            receipt["unit"] == unit
                && current["Id"] == unit
                && current["InvocationID"] == receipt["watcher"]["InvocationID"]
                && current["MainPID"] == receipt["watcher"]["MainPID"]
                && current["ActiveState"] == "active"
                && current["SubState"] == "running"
                && current["NRestarts"] == "0"
                && current["Restart"] == "on-failure"
                && current["Job"] == ""
                && current["KillMode"] == "control-group"
                && current["Delegate"] == "no"
                && current["ControlGroup"] == format!("/system.slice/{unit}")
                && current["MemoryMax"] == (2_u64 << 30).to_string()
                && current["MemorySwapMax"] == "0",
            "epoch 231 watcher changed"
        );
        live::kernel_memory(&current, unit, 2 << 30)?;
        require_disjoint_cpus(227, &exclusive, unit, &current)?;
        support = current;
    }
    let receipts = DISK + u64::from(!support.is_null()) * (64 << 20);
    let memory = MEMORY + u64::from(!support.is_null()) * (2 << 30);
    let (total, available, free) = live::resources_at(Path::new(FILESYSTEM))?;
    let free = free.min(num(caps, "available_disk_bytes")?);
    let total = total.min(num(caps, "host_total_memory_bytes")?);
    let available = available.min(num(caps, "available_memory_bytes")?);
    let disk_shortfall =
        capacity::add(num(caps, "protected_existing_disk_bytes")?, receipts)?.saturating_sub(free);
    let hard_memory_shortfall =
        capacity::add(num(caps, "required_hard_memory_bytes")?, memory)?.saturating_sub(total);
    let live_memory_shortfall =
        capacity::add(num(caps, "required_remaining_memory_bytes")?, memory)?
            .saturating_sub(available);
    Ok(json!({
        "fits":disk_shortfall == 0 && hard_memory_shortfall == 0 && live_memory_shortfall == 0,
        "disk_shortfall_bytes":disk_shortfall,"hard_memory_shortfall_bytes":hard_memory_shortfall,
        "live_memory_shortfall_bytes":live_memory_shortfall,"candidate_disk_bytes":DISK,
        "candidate_memory_bytes":MEMORY,"supplemental_watcher":support,
        "combined_disk_bytes":receipts,"combined_memory_bytes":memory
    }))
}

fn live_process(n: &mut Native, inputs: &Inputs) -> Result<(Value, u64, u64)> {
    live_comparison(n, UNIT, MEMORY, &inputs.binary, inputs.argv()?)
}

fn live_comparison(
    n: &mut Native,
    unit: &str,
    ram: u64,
    image: &Bound,
    argv: [&str; 4],
) -> Result<(Value, u64, u64)> {
    let owner = n.show_fields(unit, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    let memory = live::finite_owner(&owner, unit, text(&owner, "InvocationID")?, ram)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let argv = argv
        .into_iter()
        .flat_map(|arg| arg.bytes().chain([0]))
        .collect::<Vec<_>>();
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && fs::read_link(proc.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?)
                == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == argv
            && process_ticks(pid)? == ticks,
        "epoch 227 overlap process or booking changed"
    );
    Ok((owner, ticks, memory))
}

pub(super) fn check(n: &mut Native) -> Result<Bound> {
    let inputs = Inputs::open()?;
    let roster = measure(n, None, Some(Quote::Census))?;
    let receipt = save_json(&n.root, "roster.json", &roster)?;
    let fit = fit(n, &roster)?;
    save_json(
        &n.root,
        "comparison-check.json",
        &json!({
            "schema":"foundation-epoch227-98193743-overlap-check-v1","roster":receipt,
            "fit":fit,"scope_sha256":SCOPE_SHA,"binary":inputs.binary,
            "admitted":false,"publication_authorized":false
        }),
    )
}

pub(super) fn dispatch(n: &mut Native) -> Result<Bound> {
    let root = Path::new(STATE);
    if root.join("completion.json").try_exists()? {
        return sealed(&root.join("completion.json"));
    }
    if root.join("launch.json").try_exists()? {
        return Ok(active(n)?.launch);
    }
    absent(root)?;
    idle(n)?;
    let inputs = Inputs::open()?;
    let roster = measure(n, None, Some(Quote::Census))?;
    let receipt = save_json(&n.root, "roster.json", &roster)?;
    let fit = fit(n, &roster)?;
    save_json(&n.root, "comparison-fit.json", &fit)?;
    ensure!(
        fit["fits"] == true && roster["capacity"]["fits"] == true,
        "epoch 227 overlap does not fit protected disk or RAM"
    );
    fs::DirBuilder::new().mode(0o700).create(root)?;
    let admission = save_json(
        root,
        "admission.json",
        &json!({
        "schema":ADMISSION,"unit":UNIT,"binary":inputs.binary,"roster":receipt,
        "fit":fit,"disk_bytes":DISK,"memory_bytes":MEMORY,
            "scope_sha256":SCOPE_SHA,"publication_authorized":false
        }),
    )?;
    let args = [
        "--quiet".into(),
        format!("--unit={UNIT}"),
        "--property=Type=exec".into(),
        "--property=Restart=no".into(),
        "--property=KillMode=control-group".into(),
        "--property=UMask=0077".into(),
        format!("--property=AllowedCPUs={CPUS}"),
        format!("--property=CPUAffinity={CPUS}"),
        format!("--property=MemoryMax={MEMORY}"),
        "--property=MemorySwapMax=0".into(),
        "--property=RuntimeMaxSec=3600".into(),
        "--property=LimitFSIZE=8M".into(),
        "--property=NoNewPrivileges=yes".into(),
        "--property=ProtectControlGroups=yes".into(),
        "--property=ProtectSystem=strict".into(),
        "--property=ProtectHome=read-only".into(),
        "--property=PrivateNetwork=yes".into(),
        "--property=PrivateTmp=yes".into(),
        format!("--property=ReadWritePaths={STATE}"),
        format!("--property=StandardOutput=append:{STATE}/overlap.json"),
        "--property=StandardError=journal".into(),
        "--setenv=RUST_MIN_STACK=67108864".into(),
    ];
    n.run(
        "/usr/bin/systemd-run",
        &args
            .iter()
            .map(String::as_str)
            .chain(inputs.argv()?)
            .collect::<Vec<_>>(),
    )?;
    let (owner, ticks, _) = live_process(n, &inputs)?;
    save_json(
        root,
        "launch.json",
        &json!({
            "schema":LAUNCH,"admission":admission,"owner":owner,
            "process_start_ticks":ticks,"publication_authorized":false
        }),
    )
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(STATE);
    let launch = sealed(&root.join("launch.json"))?;
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "epoch 227 overlap admission path changed"
    );
    let admitted = admission.sealed()?;
    let inputs = Inputs::open()?;
    let roster = binding(&admitted["roster"])?.sealed()?;
    let (owner, ticks, memory) = live_process(n, &inputs)?;
    ensure!(
        registration["schema"] == LAUNCH
            && registration["publication_authorized"] == false
            && admitted["schema"] == ADMISSION
            && admitted["unit"] == UNIT
            && admitted["publication_authorized"] == false
            && admitted["scope_sha256"] == SCOPE_SHA
            && admitted["binary"] == json!(inputs.binary)
            && admitted["disk_bytes"] == DISK
            && admitted["memory_bytes"] == MEMORY
            && roster["capacity"]["fits"] == true
            && num(&roster["capacity"], "disk_margin_bytes")? >= DISK
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|k| owner[k] == registration["owner"][k]),
        "epoch 227 overlap lacks its exact native admission"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

pub(super) fn active_retained(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    let (checkpoint, invocation, compiler_sha, positions, blocks) = match unit {
        NEXT_UNIT => (
            98_201_772,
            "1a8fdab87b674db38de1b2d253511154",
            "2d441e6a69d11cdb7ead71b1ce6a7d336cb779e77d8077c0fb36c7d7975155ee",
            45_869,
            42_400,
        ),
        CHECKPOINT_98209556_UNIT => (
            98_209_556,
            "fbc86692d15c44fe8c374b9ddb1de747",
            "66a1f7e8ece2b0d7869784e2ba495158728e3447db564b9678b9aa91e8937032",
            53_653,
            49_600,
        ),
        _ => anyhow::bail!("unknown epoch 227 retained overlap unit {unit}"),
    };
    let root = PathBuf::from(format!(
        "/var/lib/jetstreamer/horizon227-{checkpoint}-overlap-production-v1"
    ));
    let launch = sealed(&root.join("launch.json"))?;
    let registered = launch.sealed()?;
    let admission = binding(&registered["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "epoch 227 overlap admission path changed"
    );
    let admitted = admission.sealed()?;
    let compiler = Bound::new(
        format!(
            "/var/lib/jetstreamer/horizon227-{checkpoint}-strict-overlap-build-v1/output/build.json"
        ),
        compiler_sha,
    );
    let binary = binding(&compiler.sealed()?["binary"])?;
    binary.artifact()?;
    let producer = PathBuf::from(format!(
        "/var/lib/jetstreamer/horizon227-checkpoint-{checkpoint}-production-v1"
    ));
    let terminal = binding(&admitted["terminal"])?;
    let verification = binding(&admitted["verification"])?;
    ensure!(
        terminal.path == producer.join("terminal.json")
            && verification.path == producer.join("verification-run-v1/completion.json"),
        "epoch 227 overlap requires the exact terminal and whole-segment verification paths"
    );
    let closed = terminal.sealed()?;
    let proof = verification.sealed()?;
    let roster = binding(&admitted["roster"])?.sealed()?;
    ensure!(
        registered["schema"] == format!("foundation-epoch227-{checkpoint}-overlap-launch-v1")
            && registered["publication_authorized"] == false
            && admitted["schema"] == format!("foundation-epoch227-{checkpoint}-overlap-admission-v1")
            && admitted["unit"] == unit
            && admitted["publication_authorized"] == false
            && admitted["compiler"] == json!(compiler)
            && admitted["binary"] == json!(binary)
            && admitted["disk_bytes"] == NEXT_DISK
            && admitted["memory_bytes"] == NEXT_MEMORY
            && admitted["fit"]["fits"] == true
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["protected_226_suffix_state"] == "verified-closed"
            && closed["invocation_id"] == invocation
            && closed["epoch"] == 227
            && closed["exit_status"] == 0
            && closed["producer_drained"] == true
            && closed["guard_drained"] == true
            && closed["terminal_checkpoint_verified"] == true
            && closed["publication_authorized"] == false
            && proof["terminal"] == json!(terminal)
            && proof["producer_invocation"] == invocation
            && proof["positions"] == positions
            && proof["blocks"] == blocks
            && proof["full_poh_verified"] == true
            && proof["verified"] == true
            && proof["publication_authorized"] == false,
        "epoch 227 overlap lacks its exact native admission or predecessor closure"
    );
    let command = format!("compare-227-{checkpoint}-retained-overlap");
    let argv = [
        binary.path.to_str().context("comparator path")?,
        &command,
        &terminal.sha256,
        &verification.sha256,
    ];
    let (owner, ticks, memory) = live_comparison(n, unit, NEXT_MEMORY, &binary, argv)?;
    ensure!(
        registered["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|key| owner[key] == registered["owner"][key]),
        "epoch 227 strict comparator identity changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

pub(super) fn finish(n: &mut Native) -> Result<Bound> {
    let root = Path::new(STATE);
    let completion = root.join("completion.json");
    if completion.try_exists()? {
        return sealed(&completion);
    }
    idle(n)?;
    let launch = sealed(&root.join("launch.json"))?;
    let record = launch.sealed()?;
    let invocation = text(&record["owner"], "InvocationID")?;
    ensure!(
        record["schema"] == LAUNCH && record["owner"]["Id"] == UNIT && hex(invocation, 32),
        "epoch 227 overlap launch identity differs"
    );
    let events = n.run(
        "/usr/bin/journalctl",
        &[
            "--no-pager",
            "-b",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={invocation}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let mut lines = std::str::from_utf8(&events)?.lines();
    let event: Value = serde_json::from_str(
        lines
            .next()
            .context("overlap successful PID 1 closure is missing")?,
    )?;
    ensure!(
        lines.next().is_none() && event["UNIT"] == UNIT && event["INVOCATION_ID"] == invocation,
        "epoch 227 overlap PID 1 closure differs"
    );
    let path = root.join("overlap.json");
    let output = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&path)?;
    let metadata = output.metadata()?;
    ensure!(
        metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o022 == 0
            && metadata.len() <= 8 << 20,
        "invalid overlap output custody"
    );
    output.set_permissions(fs::Permissions::from_mode(0o400))?;
    output.sync_all()?;
    let result = sealed(&path)?;
    let inputs = Inputs::open()?;
    inputs.check_result(&result.sealed()?)?;
    save_json(
        root,
        "completion.json",
        &json!({
            "schema":"foundation-epoch227-98193743-overlap-completion-v1","launch":launch,
            "result":result,"verification":inputs.verification,"verifier_invocation":invocation,
            "pid1_success_cursor":event["__CURSOR"],"compared_positions":30178,
            "strict_overlap_accepted":true,"publication_authorized":false
        }),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires the sealed Foundation epoch 227 archive and comparison custody"]
    fn exact_inputs_and_strict_result() {
        let inputs = Inputs::open().unwrap();
        assert_eq!(inputs.argv().unwrap()[1], COMMAND);
        let mut result = json!({
            "schema":"foundation-epoch227-98193743-retained-overlap-v1",
            "epoch":227,"first_slot":98_155_904,"last_slot":98_186_081,"positions":30_178,
            "predecessor_verification":inputs.scope["predecessor_verification"],
            "successor_verification":inputs.verification,
            "successor_terminal":inputs.terminal,
            "predecessor_archive":inputs.predecessor["private_output"],
            "successor_archive":inputs.successor["private_output"],
            "successor_invocation":inputs.successor["invocation_id"],
            "terminal_overlap_blockhash":inputs.predecessor["terminal_blockhash"],
            "strict_overlap_accepted":true,"publication_authorized":false,
            "normalized_sha256":"a".repeat(64)
        });
        inputs.check_result(&result).unwrap();
        result["positions"] = json!(30_177);
        assert!(inputs.check_result(&result).is_err());
        result["positions"] = json!(30_178);
        result["successor_invocation"] = json!("b".repeat(32));
        assert!(inputs.check_result(&result).is_err());
    }
}
