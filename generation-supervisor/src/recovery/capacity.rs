//! Price the complete retained cohort, including any already published or
//! private look-ahead output. This screen never reserves space or admits a job.
use crate::{
    planner::{self, GB, GIB, Plan},
    state::{Epoch, now},
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

#[derive(Clone, Debug, Deserialize, Serialize)]
pub(super) struct Budget {
    pub plan: i64,
    pub available: u64,
    pub needed: u64,
    pub shortfall: u64,
    pub inputs: Value,
}

pub(crate) fn group(n: u64) -> Option<(u64, u64)> {
    Some(match n {
        232 => (231, 232),
        254 | 255 => (252, 256),
        259 => (259, 260),
        267..=270 => (267, 270),
        272..=274 => (271, 274),
        276..=277 => (275, 277),
        278..=280 => (278, 280),
        281..=282 => (281, 282),
        283..=287 => (283, 287),
        289..=291 => (288, 291),
        293..=295 => (292, 295),
        297 => (296, 297),
        // Account for the last private output but never create a job for 301.
        298..=300 => (298, 301),
        _ => return None,
    })
}

pub(super) fn record(n: u64, path: &str) -> bool {
    let Some((first, last)) = group(n) else {
        return false;
    };
    match n {
        232 => {
            path.contains("/horizon231-232-restore-space-") && path.ends_with("/assessment.json")
        }
        254 | 255 => path.ends_with("/horizon-gcs-live-preflight-251-256-20261118-v1.json"),
        259 => path.ends_with("/preflight-fr2-259-260-private-tail.json"),
        293..=300 => path.ends_with(&format!("/controls-{first}.json")),
        _ => {
            path.contains(&format!("/horizon{first}-{last}-workspace-"))
                && path.ends_with("/assessment.json")
        }
    }
}

pub(super) fn terms(n: u64, v: &Value) -> Result<Value> {
    let (first, last) = group(n).context("unrecognized group")?;
    if n == 259 {
        let m = &v["manifest"];
        let c = &m["verification_cohorts"][0];
        ensure!(
            m["schema"] == "jetstreamer-gcs-snapshot-preflight-v4"
                && m["first_epoch"] == first
                && m["last_epoch"] == last
                && m["publication_boundary_epoch"] == n
                && m["verification_cohorts"]
                    .as_array()
                    .is_some_and(|all| all.len() == 1)
                && c["first_epoch"] == first
                && c["last_epoch"] == last
                && c["publish_through_epoch"] == n
                && c["bootstrap"]["size"] == v["selected_bootstrap_bytes"]
                && c["publication_gate"] == "all-archives-validated-and-final-root-verified",
            "wrong private tail scope"
        );
    } else if !matches!(n, 254 | 255) {
        ensure!(v["range"] == json!([first, last]), "scope mismatch")
    }
    let (input, extra) = match n {
        232 => (v["restore_payload"].as_u64(), 0),
        254 | 255 | 259 => (v["selected_bootstrap_bytes"].as_u64(), 0),
        293..=300 => (v["bootstrap"]["size"].as_u64(), 0),
        _ => {
            let row = &v["phases"][last.to_string()]["terms"];
            let fields = row.as_object().context("cohort terms")?;
            let index = fields
                .iter()
                .filter(|(k, _)| k.ends_with("_private_slot_index_copies"))
                .collect::<Vec<_>>();
            ensure!(index.len() == 1, "index terms");
            let idx = index[0].1.as_u64().context("index charge")?;
            let logs = row["host_control_logs_and_metadata"]
                .as_u64()
                .context("log charge")?;
            (
                row["private_bootstrap_copy"].as_u64(),
                idx.checked_add(logs).context("oversize extras")?,
            )
        }
    };
    let bytes = input
        .filter(|i| *i > 0)
        .context("missing bootstrap estimate")?;
    Ok(json!({"first":first,"through":last,"input_bytes":bytes,"index_and_logs":extra}))
}

pub(super) fn price(
    n: u64,
    metadata: &Value,
    plan: Option<&Plan>,
    rows: &[Epoch],
    obs: &[planner::Observation],
) -> Result<Option<Budget>> {
    let Some((first, last)) = group(n) else {
        return Ok(None);
    };
    let p = plan.context("missing capacity forecast")?;
    ensure!(
        (0..=180).contains(&(now() - p.at)),
        "outdated capacity forecast"
    );
    let available = p.free.saturating_sub(p.floor).saturating_sub(p.growth);
    let input = metadata["input_bytes"].as_u64().unwrap_or(0);
    let extra = metadata["index_and_logs"].as_u64().unwrap_or(0);
    // Missing physical inputs give only a lower bound. Never attribute a
    // capacity failure to an invented snapshot or index size.
    let mut outputs = 0_u64;
    let mut by_epoch = std::collections::BTreeMap::new();
    let mut cache = 0;
    for i in first..=last {
        let (jet, scratch) = rows
            .iter()
            .find(|e| e.epoch == i)
            .map(|e| planner::estimate(e, obs))
            .unwrap_or((250 * GB, 850 * GB));
        outputs = outputs
            .checked_add(jet)
            .context("oversize archive estimate")?;
        by_epoch.insert(i, jet);
        cache = cache.max(scratch);
    }
    let needed = [outputs, cache, input, extra]
        .into_iter()
        .try_fold(0u64, u64::checked_add)
        .context("oversize workspace")?;
    Ok(Some(Budget {
        plan: p.id,
        available,
        needed,
        shortfall: needed.saturating_sub(available),
        inputs: json!({"first":first,"through":last,"outputs":last-first+1,
            "jet_bytes_by_epoch":by_epoch,"total_jet_bytes":outputs,"cache_bytes":cache,
            "input_bytes":input,"index_and_logs":extra,"input_measured":input>0,
            "index_and_logs_included":extra>0,"estimated_total_bytes":needed,"admission":false}),
    }))
}
impl Budget {
    pub fn summary(&self) -> String {
        let extra = if self.inputs["index_and_logs_included"] == true {
            ""
        } else {
            " · index/logs pending"
        };
        format!(
            "{} outputs total {:.1} GB · workspace before staging {:.1} GB{extra}.",
            self.inputs["outputs"],
            self.inputs["total_jet_bytes"].as_u64().unwrap_or(0) as f64 / GB as f64,
            self.needed as f64 / GB as f64
        )
    }
    pub fn reason(&self) -> String {
        format!(
            "{} private outputs · {} GiB before staging, {} GiB available after reserves · at least {} GiB short. Repricing every minute.",
            self.inputs["outputs"],
            self.needed.div_ceil(GIB),
            self.available / GIB,
            self.shortfall.div_ceil(GIB)
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn example() -> Plan {
        Plan {
            id: 3,
            at: now(),
            p10: 0,
            eta: 0,
            p90: 0,
            previous: None,
            assumed_release: 0,
            slots: 1,
            free: 1766 * GB,
            floor: 232 * GB,
            growth: 10 * GB,
            epochs: vec![],
            bottleneck: String::new(),
            conditional: true,
        }
    }
    #[test]
    fn private_tail_consumes_space_even_if_already_published() -> Result<()> {
        let mut v = json!({"selected_bootstrap_bytes":14769815917u64,"manifest":{
            "schema":"jetstreamer-gcs-snapshot-preflight-v4","first_epoch":259,"last_epoch":260,
            "publication_boundary_epoch":259,"verification_cohorts":[{"first_epoch":259,"last_epoch":260,
            "publish_through_epoch":259,"bootstrap":{"size":14769815917u64},
            "publication_gate":"all-archives-validated-and-final-root-verified"}]}});
        let b = price(259, &terms(259, &v)?, Some(&example()), &[], &[])?.unwrap();
        assert_eq!(b.needed, 1_364_769_815_917);
        assert_eq!(b.inputs["admission"], false);
        assert!(group(260).is_none());
        v["manifest"]["publication_boundary_epoch"] = json!(260);
        assert!(terms(259, &v).is_err());
        Ok(())
    }
    #[test]
    fn full_group_switches_on_current_budget() -> Result<()> {
        let mut p = example();
        let v = terms(
            281,
            &json!({"range":[281,282],"phases":{"282":{"terms":{"private_bootstrap_copy":19_289_697_256u64,"three_private_slot_index_copies":47382528,"host_control_logs_and_metadata":1073741824}}}}),
        )?;
        let b = price(281, &v, Some(&p), &[], &[])?.unwrap();
        assert_eq!(b.needed, 1_370_410_821_608);
        assert_eq!(b.shortfall, 0);
        p.growth = p.free - p.floor - b.needed + 1;
        assert_eq!(price(282, &v, Some(&p), &[], &[])?.unwrap().shortfall, 1);
        p.at -= 181;
        assert!(price(281, &v, Some(&p), &[], &[]).is_err());
        Ok(())
    }
    #[test]
    fn estimated_jet_bytes_are_group_totals_not_per_file() -> Result<()> {
        let p = example();
        let inputs = terms(
            297,
            &json!({"range":[296,297],"bootstrap":{"size":21_559_522_913_u64}}),
        )?;
        let b = price(297, &inputs, Some(&p), &[], &[])?.unwrap();
        assert_eq!(
            b.inputs["jet_bytes_by_epoch"],
            json!({"296":250*GB,"297":250*GB})
        );
        assert_eq!(b.inputs["total_jet_bytes"], 500 * GB);
        assert_eq!(b.inputs["estimated_total_bytes"], 1_371_559_522_913_u64);
        assert_eq!(b.shortfall, 0);
        assert!(b.summary().contains("2 outputs total 500.0 GB"));
        assert!(b.summary().contains("index/logs pending"));
        Ok(())
    }

    #[test]
    fn exact_scope_no_false_admission_or_shortfall() -> Result<()> {
        let p = example();
        assert!(price(231, &Value::Null, None, &[], &[])?.is_none());
        for (n, outputs) in [(232, 2), (254, 5), (267, 4), (276, 3), (297, 2), (300, 4)] {
            let b = price(n, &Value::Null, Some(&p), &[], &[])?.unwrap();
            assert_eq!(b.inputs["outputs"], outputs);
            assert_eq!(b.inputs["admission"], false);
            assert_eq!(b.inputs["input_measured"], false);
            assert_eq!(b.shortfall > 0, outputs > 2);
        }
        assert!(terms(297, &json!({"range":[296,300],"bootstrap":{"size":17}})).is_err());
        assert!(terms(281, &json!({"range":[281,282]})).is_err());
        assert!(group(301).is_none());
        Ok(())
    }
}
