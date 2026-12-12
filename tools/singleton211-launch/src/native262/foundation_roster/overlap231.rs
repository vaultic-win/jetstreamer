//! Account for the independent comparison after the epoch 231 producer drains.
use super::*;

pub(super) const UNIT: &str = "foundation-231-99819190-private-overlap-v1.service";
pub(super) const CPUS: &str = "48-49";
pub(super) const EXCLUSIVE: &str = "48-49,112-113";
const MEMORY: u64 = 4 << 30;
pub(super) const DISK: u64 = 16 << 20;
pub(super) const FLAG: &str = "--verify231-99819190-overlap-quote";
pub(super) const FOLLOWING_FLAG: &str = "--verify231-99826585-overlap-quote";
pub(super) const FOLLOWING_UNIT: &str = "foundation-231-99826585-private-overlap-v1.service";
pub(super) const THROUGH_FLAG: &str = "--verify231-99834333-overlap-quote";
pub(super) const THROUGH_UNIT: &str = "foundation-231-99834333-private-overlap-v1.service";
pub(super) const WINDOW_99841973_FLAG: &str = "--verify231-99841973-overlap-quote";
pub(super) const WINDOW_99841973_UNIT: &str = "foundation-231-99841973-private-overlap-v1.service";
pub(super) const REPAIR_FLAG: &str = "--verify231-99919374-repair-overlap-quote";
pub(super) const REPAIR_UNIT: &str = "qa-foundation-231-99919374-repair-strict-overlap-v1.service";
const REPAIR_STATE: &str = "/var/lib/jetstreamer/horizon231-99919374-retained-repair-runtime-v1/strict-overlap-run-v1";
const REPAIR_SCOPE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-99919374-repair-strict-overlap-preparation-v1/scope.json",
    "443fcded703969ee1d25033ad8214cda356fdb9d394255451e5f72cccac6630c",
);
const REPAIR_CPUS: &str = "0-3";
const REPAIR_EXCLUSIVE: &str = "0-3,64-67";
const REPAIR_MEMORY: u64 = 16 << 30;
const REPAIR_DISK: u64 = 128 << 20;
const REPAIR_ROSTER_SCHEMA: &str = "foundation-epoch231-99919374-repair-overlap-roster-v1";
const WINDOW_99841973_STATE: &str = "/var/lib/jetstreamer/horizon231-hourly-99841973-overlap-production-v1";
const THROUGH_STATE: &str = "/var/lib/jetstreamer/horizon231-hourly-99834333-overlap-production-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-production-v1";
const FOLLOWING_STATE: &str =
    "/var/lib/jetstreamer/horizon231-hourly-99826585-overlap-production-v1";

pub(super) fn cpu_group(unit: &str) -> (&'static str, &'static str) {
    if unit == REPAIR_UNIT { (REPAIR_CPUS, REPAIR_EXCLUSIVE) } else { (CPUS, EXCLUSIVE) }
}

pub(super) fn disk(unit: &str) -> u64 {
    if unit == REPAIR_UNIT { REPAIR_DISK } else { DISK }
}

fn repair_scope() -> Result<Value> {
    let reference = Bound::new(REPAIR_SCOPE.0, REPAIR_SCOPE.1);
    let evidence = reference.sealed()?;
    let terminal = binding(&evidence["terminal"])?;
    let closed = terminal.sealed()?;
    let registration = binding(&evidence["registration"])?;
    let producer = registration.sealed()?;
    let verification = binding(&evidence["verification"])?;
    let verified = verification.sealed()?;
    let predecessor = binding(&evidence["predecessor_verification"])?;
    let previous = predecessor.sealed()?;
    let image = binding(&evidence["collector"])?;
    image.artifact()?;
    let argv = vec![
        image.path.display().to_string(), "compare-hourly231-99919374-repair-overlap".into(),
        terminal.sha256.clone(), registration.sha256.clone(), verification.sha256.clone(),
    ];
    ensure!(
        evidence["schema"] == "foundation-epoch231-99919374-repair-strict-overlap-scope-v1"
            && evidence["unit"] == REPAIR_UNIT && evidence["cpus"] == REPAIR_CPUS
            && evidence["memory_bytes"] == REPAIR_MEMORY && evidence["home_bytes"] == REPAIR_DISK
            && evidence["publication_authorized"] == false && evidence["admitted"] == false
            && evidence["expected_first"] == 99_873_491 && evidence["expected_last"] == 99_911_642
            && evidence["expected_overlap_positions"] == 38_152 && evidence["argv"] == json!(argv)
            && closed["guard_drained"] == true && closed["failure"].is_null()
            && closed["invocation_id"] == producer["invocation_id"]
            && closed["launch"] == json!(registration) && closed["publication_authorized"] == false
            && verified["full_poh_verified"] == true && verified["terminal"] == json!(terminal)
            && verified["producer_invocation"] == closed["invocation_id"]
            && verified["archive"] == closed["private_output"]["archive"]
            && verified["positions"] == 45_884 && verified["publication_authorized"] == false
            && previous["verified"] == true && previous["positions"] == 38_152
            && previous["terminal"] == evidence["predecessor_terminal"]
            && previous["publication_authorized"] == false,
        "epoch 231 repair overlap lacks its exact archive and verifier bindings"
    );
    Ok(json!({
        "unit": REPAIR_UNIT, "binary": image, "terminal": terminal, "source_qualification": reference,
        "verification": verification, "predecessor_verification": predecessor,
        "roster_schema": REPAIR_ROSTER_SCHEMA, "argv": argv,
        "cpus": REPAIR_CPUS, "exclusive_cpus": REPAIR_EXCLUSIVE,
        "memory_bytes": REPAIR_MEMORY, "disk_bytes": REPAIR_DISK,
        "first_slot": 99_873_491, "last_slot": 99_911_642, "positions": 38_152,
        "publication_authorized": false,
    }))
}
struct Producer {
    terminal: &'static str,
    producer: &'static str,
    invocation: &'static str,
    watcher: &'static str,
    guard: &'static str,
    timer: &'static str,
    command: &'static str,
    image: (&'static str, &'static str),
    launch: Option<(&'static str, &'static str)>,
    last: u64,
}

const ORIGINAL: Producer = Producer {
    terminal: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v1/terminal.json",
    producer: "horizon-qualify-checkpoint-continuation-231-99819190-v1.service",
    invocation: "3778f57ff60c4c6eb38739497e3deac1",
    watcher: "epoch231-hourly-99819190-terminal-v1.service",
    guard: "horizon-231-hourly-99819190-protective-v1.service",
    timer: "horizon-231-hourly-99819190-protective-v1.timer",
    command: "compare-hourly231-retained-overlap",
    image: (
        "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-build-v2/output/horizon266-overlap-compare",
        "6596c6d43fe0f0284650db5e7e0df328e96c55e1a539ccfea50839937f52780a",
    ),
    launch: None,
    last: 99_819_190,
};
const RETRY_LAUNCH: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v2/cadence-registration.json",
    "ea3cf5a639d3b4bfddff362859e536d4d51855055d4e8b2a131210997c10483f",
);
const RETRY: Producer = Producer {
    terminal: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v2/terminal.json",
    producer: "horizon-qualify-checkpoint-continuation-231-99819190-v2.service",
    invocation: "9f21ac54cbeb4dc68cc0e875928bb990",
    watcher: "epoch231-hourly-99819190-terminal-v2.service",
    guard: "horizon-231-hourly-99819190-protective-v2.service",
    timer: "horizon-231-hourly-99819190-protective-v2.timer",
    command: "compare-hourly231-retry-overlap",
    image: (
        "/var/lib/jetstreamer/horizon231-99819190-retry-overlap-build-v1/output/horizon266-overlap-compare",
        "154ddf006aa749a229e2a9a047b7ebddcf626c1ea7baad07c388fa5bc212224f",
    ),
    launch: Some(RETRY_LAUNCH),
    last: 99_819_190,
};
const FOLLOWING: Producer = Producer {
    terminal: "/var/lib/jetstreamer/horizon231-hourly-99826585-runtime-v1/terminal.json",
    producer: "horizon-qualify-checkpoint-continuation-231-99826585-v1.service",
    invocation: "7f3559730e3545eb915253f51f1cce72",
    watcher: "epoch231-hourly-99826585-terminal-v1.service",
    guard: "horizon-231-hourly-99826585-protective-v1.service",
    timer: "horizon-231-hourly-99826585-protective-v1.timer",
    command: "compare-hourly231-following-overlap",
    image: (
        "/var/lib/jetstreamer/horizon231-99826585-terminal-build-v1/output/horizon266-overlap-compare",
        "b5c844bc98ae6f46cba2d48ef863ebced6ef32516fb930f469e0cd31e61510cd",
    ),
    launch: Some((
        "/var/lib/jetstreamer/horizon231-hourly-99826585-runtime-v1/cadence-registration.json",
        "7e421e886650d5da55357023550e0e8c83a09ddad1cd4d23cea7a38b92b30064",
    )),
    last: 99_826_585,
};
const THROUGH: Producer = Producer {
    terminal: "/var/lib/jetstreamer/horizon231-hourly-99834333-runtime-v1/terminal.json",
    producer: "horizon-qualify-checkpoint-continuation-231-99834333-v1.service",
    invocation: "2261468b005e43d7919b5e48ea77e317",
    watcher: "epoch231-hourly-99834333-terminal-v1.service",
    guard: "horizon-231-hourly-99834333-protective-v1.service",
    timer: "horizon-231-hourly-99834333-protective-v1.timer",
    command: "compare-hourly231-99834333-overlap",
    image: (
        "/var/lib/jetstreamer/horizon231-99834333-overlap-build-v2/output/horizon266-overlap-compare",
        "00c34e9e7f9c4920e593ecf52fc2966bdf6fbd5e8a5b7ae4473a24de7f4fe821",
    ),
    launch: Some((
        "/var/lib/jetstreamer/horizon231-hourly-99834333-runtime-v1/cadence-registration.json",
        "7b93e05c6844cf7ececb362b4cb547659757f18f1b8503c49e2daa1543176886",
    )),
    last: 99_834_333,
};
const WINDOW_99841973: Producer = Producer {
    terminal: "/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-v1/terminal.json",
    producer: "horizon-qualify-checkpoint-continuation-231-99841973-v1.service",
    invocation: "b2d953092a7a4866a05316974373e7d5",
    watcher: "epoch231-hourly-99841973-terminal-v1.service",
    guard: "horizon-231-hourly-99841973-protective-v1.service",
    timer: "horizon-231-hourly-99841973-protective-v1.timer",
    command: "compare-hourly231-99841973-overlap",
    image: (
        "/var/lib/jetstreamer/horizon231-99841973-terminal-build-v1/output/horizon266-overlap-compare",
        "b3297894b49a6d0da261e216522fbacb264324c52f270676404f6a5bc2d3f2b1",
    ),
    launch: Some((
        "/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-v1/cadence-registration.json",
        "32fe2e67e94b6e2473072da2ef0c10ba1b23ec3cf8fe4f1554f57b4ff32ef788",
    )),
    last: 99_841_973,
};
const WINDOW_99841973_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99834333-overlap-production-v1/completion.json",
    "3cb52015ab89c9af09b8443989467d24770cfac4c6b4b2505cbb6cf1c17f58cb",
);
const PRODUCERS: [&Producer; 5] = [&ORIGINAL, &RETRY, &FOLLOWING, &THROUGH, &WINDOW_99841973];
const SOURCE_QUALIFICATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-source-v2/source-qualification.json",
    "cbc08097d42e2c464dd3d44cb5590cded3ae7f00fe19e297a9a0301ea671c963",
);
const FOLLOWING_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99819190-overlap-production-v1/completion.json",
    "5ca9e7021704afe03d62a6d768ea5b6c7f7a125311e73ef376052a54e6cd519e",
);

const THROUGH_SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon231-hourly-99826585-overlap-production-v1/completion.json",
    "ebe4998e0977bba769ca79c44291cc210a0013f8173c2272a245daae16e493f3",
);

struct Comparison {
    unit: &'static str,
    state: &'static str,
    checkpoint: &'static str,
    overlap_last: u64,
    memory: u64,
    source: (&'static str, &'static str),
}

impl Comparison {
    fn schema(&self, kind: &str) -> String {
        format!("foundation-epoch231-{}-overlap-{kind}-v1", self.checkpoint)
    }
}

fn comparison(unit: &str) -> Result<Comparison> {
    match unit {
        UNIT => Ok(Comparison {
            unit: UNIT,
            state: STATE,
            checkpoint: "99819190",
            overlap_last: 99_811_168,
            memory: MEMORY,
            source: SOURCE_QUALIFICATION,
        }),
        FOLLOWING_UNIT => Ok(Comparison {
            unit: FOLLOWING_UNIT,
            state: FOLLOWING_STATE,
            checkpoint: "99826585",
            overlap_last: 99_819_190,
            memory: MEMORY,
            source: FOLLOWING_SOURCE,
        }),
        THROUGH_UNIT => Ok(Comparison {
            unit: THROUGH_UNIT,
            state: THROUGH_STATE,
            checkpoint: "99834333",
            overlap_last: FOLLOWING.last,
            memory: 8 << 30,
            source: THROUGH_SOURCE,
        }),
        WINDOW_99841973_UNIT => Ok(Comparison {
            unit: WINDOW_99841973_UNIT,
            state: WINDOW_99841973_STATE,
            checkpoint: "99841973",
            overlap_last: THROUGH.last,
            memory: 8 << 30,
            source: WINDOW_99841973_SOURCE,
        }),
        _ => bail!("unknown epoch 231 overlap unit {unit}"),
    }
}

fn producer_for_terminal(path: &Path) -> Result<&'static Producer> {
    PRODUCERS
        .into_iter()
        .find(|route| path == Path::new(route.terminal))
        .context("foreign epoch 231 terminal")
}

fn checked_argv<'a>(route: &'a Producer, terminal: &'a Bound) -> Result<Vec<&'a str>> {
    let closed = terminal.sealed()?;
    ensure!(
        terminal.path == Path::new(route.terminal)
            && closed["schema"] == "foundation-epoch231-hourly-terminal-v1"
            && closed["epoch"] == 231
            && closed["unit"] == route.producer
            && closed["invocation_id"] == route.invocation
            && closed["guard_drained"] == true
            && closed["publication_authorized"] == false
            && closed["private_output"]["terminal_checkpoint"]["slot"] == route.last
            && closed.get("failure").is_some_and(Value::is_null),
        "epoch 231 overlap lacks the verified producer terminal"
    );
    let mut argv = vec![route.image.0, route.command, terminal.sha256.as_str()];
    if let Some((path, sha)) = route.launch {
        let launch = Bound::new(path, sha);
        ensure!(
            binding(&closed["launch"])? == launch
                && launch.sealed()?["invocation_id"] == route.invocation,
            "epoch 231 overlap does not bind the retry launch"
        );
        argv.push(sha);
    }
    Ok(argv)
}

fn drained(n: &mut Native, route: &Producer) -> Result<Bound> {
    let path = Path::new(route.terminal);
    trusted_parents(path)?;
    let terminal = Bound::new(
        path,
        hash(path).context("epoch 231 terminal receipt is pending")?,
    );
    checked_argv(route, &terminal)?;
    for unit in [route.producer, route.watcher, route.guard] {
        let owner = n.show_fields(unit, "ActiveState,MainPID,ControlGroup,Job")?;
        ensure!(
            matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed"))
                && owner["MainPID"] == "0"
                && owner["ControlGroup"] == ""
                && owner["Job"] == "",
            "epoch 231 verification is waiting for {unit} drain"
        );
    }
    let timer = n.show_fields(route.timer, "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "epoch 231 verification is waiting for guard timer drain"
    );
    Ok(terminal)
}

pub(super) fn prepare(n: &mut Native, unit: &str) -> Result<Value> {
    if unit == REPAIR_UNIT {
        return repair_scope();
    }
    let comparison = comparison(unit)?;
    let route = match unit {
        WINDOW_99841973_UNIT => &WINDOW_99841973,
        THROUGH_UNIT => &THROUGH,
        FOLLOWING_UNIT => &FOLLOWING,
        _ if Path::new(RETRY_LAUNCH.0).try_exists()? => &RETRY,
        _ => &ORIGINAL,
    };
    let terminal = drained(n, route)?;
    let argv = checked_argv(route, &terminal)?;
    let source = Bound::new(comparison.source.0, comparison.source.1);
    source.sealed()?;
    let image = Bound::new(route.image.0, route.image.1);
    image.artifact()?;
    let first = 99_803_090;
    Ok(json!({
        "unit": unit, "binary": image, "terminal": terminal, "source_qualification": source,
        "roster_schema": comparison.schema("roster"),
        "argv": argv,
        "cpus": CPUS, "exclusive_cpus": EXCLUSIVE, "memory_bytes": comparison.memory, "disk_bytes": DISK,
        "first_slot": first, "last_slot": comparison.overlap_last, "positions": comparison.overlap_last - first + 1,
        "publication_authorized": false,
    }))
}

const FAILED_99926737_TERMINAL_SHA: &str =
    "22ea1763f4271c20c958c7a985a1b4129876df7090fdceafa83e34f0c5f32bc9";

fn check_sample_lineage(row: &Value, terminal: &Value, exit: &Value, failed: bool) -> Result<()> {
    let owner = &row["producer"];
    let unit = text(terminal, "unit")?;
    ensure!(
        row["epoch"] == 231
            && row["phase"] == "diagnostic-qualification"
            && row["ordinary_replay_claim"] == false
            && owner["Id"] == unit
            && owner["ControlGroup"] == format!("/system.slice/{unit}")
            && owner["InvocationID"] == terminal["invocation_id"]
            && terminal["producer"] == exit["properties"]
            && terminal["launch"] == exit["launch"]
            && exit["producer_invocation"] == owner["InvocationID"]
            && exit["properties"]["InvocationID"] == owner["InvocationID"]
            && exit["properties"]["Id"] == unit
            && text(owner, "MainPID")?.parse::<u64>()? == num(exit, "producer_pid")?
            && exit["properties"]["ExecMainPID"] == owner["MainPID"]
            && if failed {
                unit == RETAINED_99926737_231.unit
                    && terminal["private_output"].is_null()
                    && terminal["failure"].as_str().is_some_and(|message| !message.is_empty())
                    && exit["properties"]["ActiveState"] == "failed"
                    && exit["properties"]["Result"] == "exit-code"
                    && exit["properties"]["ExecMainCode"] == "1"
                    && exit["properties"]["ExecMainStatus"] == "1"
            } else {
                exit["properties"]["Result"] == "success"
                    && exit["properties"]["ExecMainStatus"] == "0"
            },
        "epoch 231 terminal does not bind the sampled private producer"
    );
    Ok(())
}

pub(super) fn drained_sample(n: &mut Native, row: &Value) -> Result<Value> {
    let unit = text(&row["producer"], "Id")?;
    let adjacent = if unit == ADJACENT_RETRY_231.unit {
        Some((&ADJACENT_RETRY_231, "epoch231-adjacent-99849803-terminal-v2.service"))
    } else if unit == ADJACENT_99857650_231.unit {
        Some((&ADJACENT_99857650_231, "epoch231-adjacent-99857650-terminal-v1.service"))
    } else if unit == ADJACENT_99865367_231.unit {
        Some((&ADJACENT_99865367_231, "epoch231-adjacent-99865367-terminal-v1.service"))
    } else if unit == ADJACENT_99873490_231.unit {
        Some((&ADJACENT_99873490_231, "epoch231-adjacent-99873490-terminal-v1.service"))
    } else if unit == ADJACENT_99881173_231.unit {
        Some((&ADJACENT_99881173_231, "epoch231-adjacent-99881173-terminal-v1.service"))
    } else if unit == RETAINED_99888826_231.unit {
        Some((&RETAINED_99888826_231, "epoch231-99888826-retained-terminal-v1.service"))
    } else if unit == RETAINED_99888826_RETRY_231.unit {
        Some((&RETAINED_99888826_RETRY_231, "epoch231-99888826-retained-retry-terminal-v2.service"))
    } else if unit == RETAINED_99896114_231.unit {
        Some((&RETAINED_99896114_231, "epoch231-99896114-retained-terminal-v1.service"))
    } else if unit == RETAINED_99904088_231.unit {
        Some((&RETAINED_99904088_231, "epoch231-99904088-retained-terminal-v1.service"))
    } else if unit == RETAINED_99911642_231.unit {
        Some((&RETAINED_99911642_231, "epoch231-99911642-retained-terminal-v1.service"))
    } else if unit == RETAINED_99919374_231.unit {
        Some((&RETAINED_99919374_231, "epoch231-99919374-retained-terminal-v1.service"))
    } else if unit == DIRECT_99926737_231.unit {
        Some((&DIRECT_99926737_231, "epoch231-99926737-direct-terminal-v1.service"))
    } else if unit == RETAINED_99941839_231.unit {
        Some((&RETAINED_99941839_231, "epoch231-99941839-retained-terminal-dec11-v1.service"))
    } else if unit == RETAINED_99950049_231.unit {
        Some((&RETAINED_99950049_231, "epoch231-99950049-retained-terminal-dec12-v1.service"))
    } else if unit == RETAINED_99934488_231.unit {
        Some((&RETAINED_99934488_231, "epoch231-99934488-retained-terminal-v1.service"))
    } else if unit == RETAINED_99926737_231.unit {
        Some((&RETAINED_99926737_231, "epoch231-99926737-retained-terminal-v1.service"))
    } else if unit == RETAINED_99919374_REPAIR_231.unit {
        Some((
            &RETAINED_99919374_REPAIR_231,
            "epoch231-99919374-retained-repair-terminal-v1.service",
        ))
    } else {
        None
    };
    let reference = if let Some((route, watcher)) = adjacent {
        let profile = route.profile();
        let state = profile.path.parent().context("epoch 231 adjacent state directory missing")?;
        let path = state.join("terminal.json");
        trusted_parents(&path)?;
        let reference = Bound::new(&path, hash(&path)?);
        let terminal = reference.sealed()?;
        let launch_ref = binding(&terminal["launch"])?;
        let failed = unit == RETAINED_99926737_231.unit && reference.sha256 == FAILED_99926737_TERMINAL_SHA;
        let checkpoint = terminal.get("failure").is_some_and(Value::is_null)
            && terminal["private_output"]["terminal_checkpoint"]["slot"] == route.last
            && terminal["private_output"]["terminal_checkpoint"]["slot_complete"] == true;
        ensure!(
            launch_ref.path == state.join("cadence-registration.json"),
            "epoch 231 adjacent terminal refers to a different launch"
        );
        let launch = launch_ref.sealed()?;
        let invocation = text(&row["producer"], "InvocationID")?;
        ensure!(
            terminal["schema"] == "foundation-epoch231-hourly-terminal-v1"
                && terminal["unit"] == route.unit
                && terminal["invocation_id"] == invocation
                && terminal["epoch"] == route.epoch
                && terminal["guard_drained"] == true
                && terminal["publication_authorized"] == false
                && (checkpoint || failed)
                && launch["unit"] == route.unit
                && launch["invocation_id"] == invocation
                && launch["profile"] == json!(route.profile()),
            "epoch 231 adjacent replay did not reach its admitted private checkpoint"
        );
        if failed {
            ensure!(
                row["launch_receipt_sha256"] == launch_ref.sha256
                    && binding(&terminal["pid1_exit"])?.path == state.join("exit/pid1-exit.json"),
                "epoch 231 failed checkpoint does not bind the sampled launch and PID 1 exit"
            );
            let timer = n.show_fields(&format!("{}.timer", route.guard), "ActiveState,Job")?;
            ensure!(timer["ActiveState"] == "inactive" && timer["Job"] == "", "epoch 231 timer still active");
            let guard = format!("{}.service", route.guard);
            let producer_status = n.show_fields(
                route.unit, "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result",
            )?;
            for (owner, status) in [
                (route.unit, producer_status.clone()),
                (guard.as_str(), n.show_fields(&guard, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?),
            ] {
                ensure!(
                    matches!(status["ActiveState"].as_str(), Some("inactive" | "failed"))
                        && status["MainPID"] == "0" && status["ControlPID"] == "0"
                        && status["ControlGroup"] == "" && status["Job"] == ""
                        && !Path::new("/sys/fs/cgroup/system.slice").join(owner).exists(),
                    "epoch 231 failed checkpoint owner {owner} has not drained"
                );
            }
            ensure!(
                producer_status["ActiveState"] == "failed" && producer_status["Result"] == "exit-code"
                    && producer_status["InvocationID"] == invocation,
                "epoch 231 failed checkpoint PID 1 invocation changed"
            );
        } else {
            focused::drained(n, route.unit, route.guard, invocation)?;
        }
        let owner = n.show_fields(watcher, "ActiveState,MainPID,ControlGroup,Job")?;
        ensure!(
            owner["ActiveState"] == "inactive" && owner["MainPID"] == "0"
                && owner["ControlGroup"] == "" && owner["Job"] == "",
            "epoch 231 adjacent terminal watcher has not drained"
        );
        reference
    } else {
        let route = PRODUCERS
            .into_iter()
            .find(|route| route.producer == unit)
            .context("foreign sampled epoch 231 producer")?;
        drained(n, route)?
    };
    let terminal = reference.sealed()?;
    let exit = binding(&terminal["pid1_exit"])?.sealed()?;
    let failed = reference.sha256 == FAILED_99926737_TERMINAL_SHA;
    if failed {
        let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim().replace('-', "");
        ensure!(
            exit["schema"] == "foundation-epoch231-hourly-pid1-exit-v1" && exit["boot_id"] == boot,
            "epoch 231 failed checkpoint PID 1 boot identity changed"
        );
    }
    check_sample_lineage(row, &terminal, &exit, failed)?;
    Ok(
        json!({"terminal":reference,"pid1_exit":terminal["pid1_exit"],
              "sampled_owner":row["producer"]}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sampled_drain_requires_the_exact_private_producer_and_exit() {
        let properties = json!({
            "Id": RETRY.producer, "InvocationID": RETRY.invocation, "ExecMainPID": "104",
            "Result": "success", "ExecMainStatus": "0",
        });
        let launch = json!({"path": "/sealed/launch.json"});
        let terminal = json!({"unit": RETRY.producer, "invocation_id": RETRY.invocation,
                              "producer": properties, "launch": launch});
        let exit = json!({"producer_invocation": RETRY.invocation, "producer_pid": 104,
                          "properties": properties, "launch": launch});
        let mut row = json!({
            "epoch": 231, "phase": "diagnostic-qualification", "ordinary_replay_claim": false,
            "producer": {"Id": RETRY.producer, "InvocationID": RETRY.invocation, "MainPID": "104",
                         "ControlGroup": format!("/system.slice/{}", RETRY.producer)}
        });
        assert!(check_sample_lineage(&row, &terminal, &exit, false).is_ok());
        row["producer"]["MainPID"] = json!("105");
        assert!(check_sample_lineage(&row, &terminal, &exit, false).is_err());
        row["producer"]["MainPID"] = json!("104");
        row["producer"]["InvocationID"] = json!("another-invocation");
        assert!(check_sample_lineage(&row, &terminal, &exit, false).is_err());
    }

    #[test]
    fn failed_checkpoint_releases_owner_without_accepting_output() {
        let unit = RETAINED_99926737_231.unit;
        let invocation = "5fccca6c072549e5831d2ea1a91a272a";
        let properties = json!({
            "Id": unit, "ActiveState": "failed", "InvocationID": invocation, "ExecMainPID": "104",
            "Result": "exit-code", "ExecMainCode": "1", "ExecMainStatus": "1",
        });
        let launch = json!({"path": "/sealed/launch.json"});
        let mut terminal = json!({
            "unit": unit, "invocation_id": invocation, "producer": properties, "launch": launch,
            "failure": "worker failed", "private_output": null,
        });
        let exit = json!({"producer_invocation": invocation, "producer_pid": 104,
                          "properties": properties, "launch": launch});
        let row = json!({
            "epoch": 231, "phase": "diagnostic-qualification", "ordinary_replay_claim": false,
            "producer": {"Id": unit, "InvocationID": invocation, "MainPID": "104",
                         "ControlGroup": format!("/system.slice/{unit}")}
        });
        assert!(check_sample_lineage(&row, &terminal, &exit, true).is_ok());
        assert!(check_sample_lineage(&row, &terminal, &exit, false).is_err());
        terminal["private_output"] = json!({"path": "/partial.jet"});
        assert!(check_sample_lineage(&row, &terminal, &exit, true).is_err());
    }

    #[test]
    fn through_comparison_binds_the_admitted_successor_and_prior_coverage() {
        let overlap = comparison(THROUGH_UNIT).unwrap();
        let route = producer_for_terminal(Path::new(THROUGH.terminal)).unwrap();
        assert_eq!(route.last, overlap.checkpoint.parse::<u64>().unwrap());
        assert_eq!(overlap.overlap_last, FOLLOWING.last);
        assert_eq!(overlap.overlap_last - 99_803_090 + 1, 23_496);
        assert_eq!(overlap.memory, 8 << 30);
        assert_eq!(comparison(FOLLOWING_UNIT).unwrap().memory, 4 << 30);
        assert_eq!(overlap.source, THROUGH_SOURCE);
    }

    #[test]
    fn window_99841973_compares_all_retained_predecessor_positions() {
        let overlap = comparison(WINDOW_99841973_UNIT).unwrap();
        let route = producer_for_terminal(Path::new(WINDOW_99841973.terminal)).unwrap();
        assert_eq!(route.command, "compare-hourly231-99841973-overlap");
        assert_eq!(route.last, 99_841_973);
        assert_eq!(overlap.overlap_last - 99_803_090 + 1, 31_244);
        assert_eq!(overlap.memory, 8 << 30);
        assert_eq!(overlap.source, WINDOW_99841973_SOURCE);
    }

    #[test]
    fn following_comparison_extends_through_the_previous_terminal() {
        let comparison = comparison(FOLLOWING_UNIT).unwrap();
        assert_eq!(comparison.overlap_last, RETRY.last);
        assert_eq!(comparison.overlap_last - 99_803_090 + 1, 16_101);
        let route = producer_for_terminal(Path::new(FOLLOWING.terminal)).unwrap();
        assert_eq!(route.invocation, FOLLOWING.invocation);
        assert_ne!(route.last, comparison.overlap_last);
        assert_ne!(comparison.source, SOURCE_QUALIFICATION);
    }
}

pub(super) fn active(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    if unit == REPAIR_UNIT {
        return active_repair(n);
    }
    let comparison = comparison(unit)?;
    let owner = n.show_fields(unit, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, unit, iid, comparison.memory)?;
    let root = Path::new(comparison.state);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 231 overlap admission"
    );
    let admitted = admission.sealed()?;
    let image = binding(&admitted["binary"])?;
    let terminal = binding(&admitted["terminal"])?;
    let source = binding(&admitted["source_qualification"])?;
    let route = producer_for_terminal(&terminal.path)?;
    let argv = checked_argv(route, &terminal)?;
    ensure!(
        comparison.checkpoint.parse::<u64>()? == route.last
            && image == Bound::new(route.image.0, route.image.1)
            && source == Bound::new(comparison.source.0, comparison.source.1),
        "foreign epoch 231 overlap executable, terminal, or source qualification"
    );
    source.sealed()?;
    let fit = binding(&admitted["roster"])?.sealed()?;
    let capacity = &fit["capacity"];
    let scope = &fit["epoch231_overlap_quote"];
    ensure!(
        registration["schema"] == comparison.schema("launch")
            && registration["publication_authorized"] == false
            && admitted["schema"] == comparison.schema("admission")
            && admitted["unit"] == unit
            && admitted["memory_bytes"] == comparison.memory
            && admitted["disk_bytes"] == DISK
            && admitted["publication_authorized"] == false
            && fit["schema"] == comparison.schema("roster")
            && capacity["fits"] == true
            && capacity["candidate_total_memory_bytes"] == comparison.memory
            && capacity["candidate_disk_bytes"] == DISK
            && scope["unit"] == comparison.unit
            && scope["cpus"] == CPUS
            && scope["binary"] == admitted["binary"]
            && scope["terminal"] == admitted["terminal"]
            && scope["source_qualification"] == admitted["source_qualification"]
            && scope["argv"] == json!(argv),
        "epoch 231 overlap lacks its verified producer terminal and complete admission"
    );
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let argv = argv
        .into_iter()
        .flat_map(|arg| arg.bytes().chain([0]))
        .collect::<Vec<_>>();
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|key| owner[key] == registration["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == argv
            && process_ticks(pid)? == ticks,
        "epoch 231 overlap process identity or booking changed"
    );
    image.artifact()?;
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

fn active_repair(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(REPAIR_UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, REPAIR_UNIT, iid, REPAIR_MEMORY)?;
    let root = Path::new(REPAIR_STATE);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(admission.path == root.join("admission.json"), "foreign epoch 231 repair overlap admission");
    let admitted = admission.sealed()?;
    let fit = binding(&admitted["roster"])?.sealed()?;
    let scope = repair_scope()?;
    let image = binding(&scope["binary"])?;
    let argv: Vec<String> = serde_json::from_value(scope["argv"].clone())?;
    let expected_cmdline = argv.iter().flat_map(|arg| arg.bytes().chain([0])).collect::<Vec<_>>();
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    ensure!(
        registration["schema"] == "foundation-epoch231-99919374-repair-overlap-launch-v1"
            && admitted["schema"] == "foundation-epoch231-99919374-repair-overlap-admission-v1"
            && admitted["scope"] == scope && admitted["unit"] == REPAIR_UNIT
            && registration["publication_authorized"] == false && admitted["publication_authorized"] == false
            && fit["schema"] == REPAIR_ROSTER_SCHEMA && fit["epoch231_overlap_quote"] == scope
            && fit["capacity"]["fits"] == true
            && fit["capacity"]["candidate_total_memory_bytes"] == REPAIR_MEMORY
            && fit["capacity"]["candidate_disk_bytes"] == REPAIR_DISK
            && owner["AllowedCPUs"] == REPAIR_CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string() && owner["PrivateNetwork"] == "yes"
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter().all(|key| owner[key] == registration["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == expected_cmdline
            && process_ticks(pid)? == ticks,
        "epoch 231 repair overlap process or booking changed"
    );
    Ok(AuxiliaryOwner { launch, owner, memory, ticks })
}
