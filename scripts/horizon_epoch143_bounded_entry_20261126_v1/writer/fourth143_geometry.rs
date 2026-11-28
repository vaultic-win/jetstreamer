//! Substitute the fourth 143 runway at the end of the complete hourly roster.
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::io::{self, Read};

const GIB: i64 = 1 << 30;
const TREE: i64 = 60 * GIB;
const EVIDENCE: i64 = 64 << 20;
const DRAWDOWN: i64 = 20_011_974_656;
const MIN_GUARD: i64 = 9_470_567_509_909;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    available: i64,
    protected: i64,
    incumbent_floor: i64,
    installed_fourth_floor: Option<i64>,
    prior_runway: i64,
    occupied: i64,
    sibling_runways: [i64; 3],
    margin: i64,
    ram_margin: i64,
    parent_fits: bool,
}

#[derive(Serialize)]
struct Quote {
    sibling_floor: i64,
    minimum_free: i64,
    required_home: i64,
    home_margin: i64,
    remaining_runway: i64,
    future_sibling_output: i64,
    added_home: i64,
    evidence: i64,
    drawdown: i64,
    fits: bool,
}

fn project(i: &Input) -> Result<Quote> {
    ensure!(i.available > 0 && i.protected >= i.incumbent_floor && i.incumbent_floor >= MIN_GUARD,
            "missing incumbent floors");
    ensure!((1..TREE).contains(&i.occupied) && (0..TREE).contains(&i.prior_runway),
            "unknown occupation or prior 143 budget");
    let [r162, r169, r170] = i.sibling_runways;
    ensure!((0..=3*GIB).contains(&r162) && (0..=4*GIB).contains(&r169)
            && [8*GIB, 36*GIB].contains(&r170), "unexpected peer runway");
    let peer = r162 + r169 + r170;
    let runway = TREE - i.occupied;
    // Each upstream amount already includes the old 143 runway. Preserve every
    // independent constraint when replacing it, even if the old tree grows.
    let addition = (runway - i.prior_runway).max(0) + EVIDENCE;
    let protected = i.protected.max(i.available - i.margin);
    let ordinary = protected.checked_add(addition).context("overflow charging fourth output")?;
    let sibling_floor = i.incumbent_floor.max(protected - i.prior_runway - peer) + EVIDENCE;
    // The drawdown belongs to all concurrently growing producers. It is applied
    // once regardless of whether the candidate has acquired its guard.
    let floor = i.installed_fourth_floor.unwrap_or(sibling_floor);
    ensure!(floor >= MIN_GUARD, "unsafe installed fourth floor");
    let simultaneous = floor.max(sibling_floor).checked_add(peer + runway + DRAWDOWN)
        .context("overflow composing simultaneous guard floors")?;
    let required = ordinary.max(simultaneous);
    let margin = (i.margin - addition).min(i.available - required);
    Ok(Quote { sibling_floor, minimum_free:floor, required_home:required, home_margin:margin,
        remaining_runway:runway, future_sibling_output:peer, added_home:addition,
        evidence:EVIDENCE, drawdown:DRAWDOWN,
        fits:i.parent_fits && i.ram_margin > 0 && margin > 0 && floor >= sibling_floor })
}

fn main() -> Result<()> {
    ensure!(std::env::args_os().len() == 1, "unexpected arguments");
    let mut data = Vec::new();
    io::stdin().take(8193).read_to_end(&mut data)?;
    ensure!(data.len() <= 8192, "oversized resource input");
    let reply = project(&serde_json::from_slice(&data)?)?;
    serde_json::to_writer(io::stdout().lock(), &reply)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn candidate() -> Input {
        Input { available:10_000_000_000_000, protected:9_800_000_000_000,
            incumbent_floor:9_740_000_000_000, installed_fourth_floor:None,
            prior_runway:54_786_424_832, occupied:65_536, sibling_runways:[3*GIB,4*GIB,8*GIB],
            margin:199_000_000_000, ram_margin:GIB, parent_fits:true }
    }
    #[test]
    fn held_and_prospective_preserve_predecessor_and_peers() {
        let mut i = candidate();
        let a = project(&i).unwrap();
        assert!(a.fits);
        assert_eq!(a.added_home, TREE-i.occupied-i.prior_runway+EVIDENCE);
        assert_eq!(a.future_sibling_output, 15*GIB);
        i.installed_fourth_floor = Some(a.sibling_floor);
        assert_eq!(project(&i).unwrap().required_home,a.required_home);
        i.installed_fourth_floor = Some(a.sibling_floor+GIB);
        assert!(project(&i).unwrap().required_home >= a.sibling_floor+GIB+15*GIB+a.remaining_runway+DRAWDOWN);
        i.installed_fourth_floor = Some(a.sibling_floor-1);
        assert!(!project(&i).unwrap().fits);
    }
    #[test]
    fn failures_keep_hard_limits_and_all_simultaneous_growth() {
        let mut i = candidate();
        i.parent_fits=false;
        assert!(!project(&i).unwrap().fits);
        i.parent_fits=true;
        i.ram_margin=0;
        assert!(!project(&i).unwrap().fits);
        i.ram_margin=GIB;
        let required = project(&i).unwrap().required_home;
        i.available=required-1;
        assert!(!project(&i).unwrap().fits);
        i.sibling_runways[1]=4*GIB+1;
        assert!(project(&i).is_err());
    }
}
