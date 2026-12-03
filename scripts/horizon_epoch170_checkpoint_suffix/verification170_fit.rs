//! Verify the measured filesystem projection for this one bounded, read-only scanner.
use super::{CPU, EVIDENCE, RESERVATION};
use crate::custody::{num, reference, string};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs::File, os::fd::AsRawFd, path::Path};

pub(super) const ADMISSION: &str = "horizon-170-private-current-verification-admission-v2";
const PROJECTION: &str = "horizon-170-bounded-physical-verification-fit-v1";
const COMPILER: &str = "compiler_funding_146.py";

pub(super) fn available_home(dir: &Path) -> Result<u64> {
    let file = File::open(dir)?;
    let mut info = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    if unsafe { libc::fstatvfs(file.as_raw_fd(), info.as_mut_ptr()) } != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    let info = unsafe { info.assume_init() };
    info.f_bavail
        .checked_mul(info.f_frsize)
        .context("available verification filesystem bytes overflow")
}

pub(super) fn compiler(quote: &Value) -> Result<()> {
    let seal = reference(quote, "provider")?;
    let pin = reference(quote, "physical_compiler")?;
    let root = seal.path.parent().context("sealed provider directory")?;
    let provider = seal.json()?;
    ensure!(
        provider["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && provider["destination"] == json!(root)
            && pin.path == root.join(COMPILER),
        "different physical pricing provider"
    );
    let mut members = provider["members"]
        .as_array()
        .context("sealed provider members")?
        .iter()
        .filter(|entry| entry["name"] == COMPILER);
    let member = members.next().context("sealed physical compiler")?;
    ensure!(
        members.next().is_none() && member["sha256"] == pin.sha256,
        "different sealed physical compiler"
    );
    pin.binary()
}

fn required_home(roster: &Value, disk: &Value) -> Result<u64> {
    let actors = roster["base_169"]["native"]["observed_actors"]
        .as_array()
        .context("native replay owners")?;
    let guards = roster["held_guard_floor_comparisons"]["observed"]
        .as_object()
        .context("native replay guards")?;
    let lanes = disk["lanes"].as_array().context("physical replay owners")?;
    let mut by_unit = BTreeMap::new();
    let floor = num(&disk["inventory"], "minimum")?;
    let mut live_floor = floor;
    let mut growth = 0u128;
    for lane in lanes {
        let unit = string(lane, "unit")?;
        let lane_floor = num(lane, "minimum_free")?;
        let lane_growth = num(lane, "remaining_cap")?;
        ensure!(
            by_unit.insert(unit, lane).is_none()
                && lane_growth <= num(lane, "cap")?
                && num(lane, "overlap_growth")? == lane_growth,
            "duplicate or undercharged physical replay owner"
        );
        live_floor = live_floor.max(lane_floor);
        growth += u128::from(lane_growth);
    }
    ensure!(
        actors.len() == lanes.len(),
        "incomplete physical replay census"
    );
    for actor in actors {
        let unit = string(actor, "unit")?;
        let lane = by_unit
            .remove(unit)
            .context("missing physical replay owner")?;
        ensure!(
            lane["invocation"] == actor["invocation_id"] && lane["epoch"] == actor["epoch"],
            "different physical replay invocation"
        );
        if let Some(guard) = guards.get(unit) {
            ensure!(
                guard["invocation"] == lane["invocation"]
                    && guard["epoch"] == lane["epoch"]
                    && guard["installed"] == lane["minimum_free"],
                "physical projection lowered a live guard"
            );
        } else {
            ensure!(
                lane["guard"].is_null(),
                "unregistered physical replay guard"
            );
        }
    }
    ensure!(
        guards
            .keys()
            .all(|unit| lanes.iter().any(|lane| lane["unit"] == *unit))
            && num(disk, "live_floor")? == live_floor,
        "physical projection omitted an installed guard"
    );
    let writes = disk["writes"]
        .as_object()
        .context("physical auxiliary writes")?;
    ensure!(
        num(&disk["writes"], RESERVATION)? == EVIDENCE
            && num(&disk["writes"], "background_drawdown")? > 0
            && num(&disk["writes"], "audit_and_control")? > 0,
        "physical projection omitted bounded evidence or protected writes"
    );
    let auxiliary = writes.values().try_fold(0u128, |total, bytes| {
        Ok::<_, anyhow::Error>(
            total + u128::from(bytes.as_u64().context("physical auxiliary bytes")?),
        )
    })?;
    // The sealed compiler charges every owner's full remaining cap over the
    // overlap. The maximum live guard is at least the century floor.
    let computed = u128::from(live_floor) + growth + auxiliary;
    let reported = num(disk, "required")?;
    ensure!(
        computed == u128::from(reported),
        "wrong physical HOME requirement"
    );
    Ok(reported)
}

pub(super) fn validate(
    roster: &Value,
    quote: &Value,
    claim: &Value,
    current_home: u64,
) -> Result<()> {
    let home = roster["home_margin"]
        .as_i64()
        .context("raw legacy HOME margin")?;
    let ram = roster["ram_margin"]
        .as_i64()
        .context("raw native RAM margin")?;
    let legacy_fit = home >= 0 && ram >= 0;
    ensure!(
        roster["fits"] == legacy_fit
            && roster["resource_credit_bytes"] == 0
            && quote["schema"] == PROJECTION
            && quote["legacy"] == json!({"fits":legacy_fit,"home_margin":home,"ram_margin":ram})
            && quote["fleet"] == roster["fleet"]
            && quote["provider"] == roster["package"]
            && quote["writer"] == roster["writer"]
            && quote["claim"] == *claim,
        "physical fit is outside the exact native booking"
    );
    let required = required_home(roster, &quote["disk"])?;
    let available = num(quote, "observed_home")?.min(num(roster, "available_home")?);
    let cpu = &quote["cpu"];
    ensure!(
        num(cpu, "candidate_micros")? == CPU,
        "wrong scanner CPU booking"
    );
    let cpu_margin = i128::from(num(cpu, "logical_cpus")?) * 1_000_000
        - i128::from(num(cpu, "worst_busy_micros")?)
        - i128::from(num(cpu, "guarded_and_prepared_micros")?)
        - i128::from(CPU);
    let home_margin = i128::from(available) - i128::from(required);
    ensure!(
        home_margin >= 0
            && current_home >= required
            && ram >= 0
            && cpu_margin >= 0
            && quote["fits"] == true
            && quote["margin"]
                == json!({"home":i64::try_from(home_margin)?,
                                          "ram":ram,"cpu":i64::try_from(cpu_margin)?}),
        "insufficient or different measured HOME, RAM, or CPU margin"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn case() -> (Value, Value, Value, u64) {
        let claim = json!({"unit":"scanner","evidence_bytes":EVIDENCE});
        let roster = json!({
            "fits":false,"home_margin":-200,"ram_margin":100,"resource_credit_bytes":0,
            "available_home":100_000_000,"fleet":{"sha256":"fleet"},
            "package":{"sha256":"provider"},"writer":{"sha256":"writer"},
            "base_169":{"native":{"observed_actors":[{"unit":"peer","epoch":169,"invocation_id":"original"}]}},
            "held_guard_floor_comparisons":{"observed":{"peer":{"epoch":169,"invocation":"original","installed":300}}},
        });
        let required = EVIDENCE + 300 + 700 + 1 + 2;
        let quote = json!({
            "schema":PROJECTION,"fits":true,
            "legacy":{"fits":false,"home_margin":-200,"ram_margin":100},
            "observed_home":90_000_000,"claim":claim,
            "fleet":roster["fleet"],"provider":roster["package"],"writer":roster["writer"],
            "cpu":{"logical_cpus":64,"worst_busy_micros":60_000_000,
                   "guarded_and_prepared_micros":2_000_000,"candidate_micros":CPU},
            "disk":{"required":required,"live_floor":300,"inventory":{"minimum":100},
                    "lanes":[{"unit":"peer","epoch":169,"invocation":"original","minimum_free":300,
                              "cap":900,"remaining_cap":700,"overlap_growth":700}],
                    "writes":{RESERVATION:EVIDENCE,"background_drawdown":1,"audit_and_control":2}},
            "margin":{"home":90_000_000-required,"ram":100,"cpu":1_000_000},
        });
        (roster, quote, claim, required)
    }

    #[test]
    fn physical_home_replaces_only_the_legacy_home_decision() {
        let (mut roster, quote, claim, required) = case();
        validate(&roster, &quote, &claim, required).unwrap();
        assert!(validate(&roster, &quote, &claim, required - 1).is_err());
        roster["ram_margin"] = json!(-1);
        let mut quote = quote;
        quote["legacy"]["ram_margin"] = json!(-1);
        quote["margin"]["ram"] = json!(-1);
        assert!(validate(&roster, &quote, &claim, required).is_err());
    }

    #[test]
    fn rejects_changed_guards_bookings_and_arithmetic() {
        let (roster, quote, claim, required) = case();
        for (path, change) in [
            ("/disk/live_floor", json!(299)),
            ("/disk/required", json!(required - 1)),
            ("/disk/lanes/0/minimum_free", json!(299)),
            ("/disk/lanes/0/invocation", json!("other")),
            ("/disk/lanes/0/overlap_growth", json!(0)),
            ("/disk/writes/private_verification170", json!(0)),
            ("/cpu/candidate_micros", json!(0)),
            ("/cpu/worst_busy_micros", json!(62_000_000)),
            ("/margin/home", json!(0)),
            ("/writer/sha256", json!("other")),
        ] {
            let mut tampered = quote.clone();
            *tampered.pointer_mut(path).unwrap() = change;
            assert!(
                validate(&roster, &tampered, &claim, required).is_err(),
                "{path}"
            );
        }
        let mut inconsistent = roster.clone();
        inconsistent["fits"] = json!(true);
        assert!(validate(&inconsistent, &quote, &claim, required).is_err());
        let mut hidden_constraint = roster;
        hidden_constraint["home_margin"] = json!(1);
        let mut quote = quote;
        quote["legacy"]["home_margin"] = json!(1);
        assert!(validate(&hidden_constraint, &quote, &claim, required).is_err());
    }
}
