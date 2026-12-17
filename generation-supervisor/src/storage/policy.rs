//! Scheduling intent is distinct from physical custody. A repair may finish
//! while the encrypted transfer is in progress. Always finish or reconcile
//! that exact transfer before redirecting its input to a runnable job.
use super::*;
use crate::state::{self, Epoch, Phase as P, State, get};
use serde_json::{Value, json};

pub(crate) const REPAIR_SECONDS: i64 = 3 * 60 * 60;

#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(tag = "state", rename_all = "snake_case")]
pub(crate) enum Intent {
    Active,
    Protected { reason: &'static str },
    RepairLocal { until: i64 },
    Offload,
    Dispatch,
}

fn repair_deadline(db: &State, e: &Epoch) -> Result<Option<i64>> {
    // Persisted evidence, never the most recent provider heartbeat, retry,
    // replan time or controller generation. A new attempt gets its own budget.
    let started: Option<i64> = if e.imported {
        let Some(work) = get::<Value>(&db.conn, &format!("recovery:{}", e.epoch))? else {
            return Ok(None);
        };
        if !matches!(work["stage"].as_str(), Some("Queued" | "Coding" | "Retry"))
            || work["basis"].as_str().is_none_or(str::is_empty)
        {
            return Ok(None);
        }
        db.conn.query_row(
            "SELECT min(at) FROM events WHERE epoch=? AND kind='recovery_turn' AND json_extract(data,'$.basis')=?",
            params![e.epoch,work["basis"].as_str()], |r|r.get(0))?
    } else if matches!(e.phase, P::Repair | P::ValidateFix | P::Attention) {
        db.conn.query_row(
            "SELECT min(json_extract(request,'$.created')) FROM tickets WHERE epoch=?
            AND json_extract(request,'$.attempt')=?
            AND (result IS NULL OR json_type(result,'$.patch')='text')
            AND (json_extract(request,'$.class') IN ('reader','replay','code')
                OR (json_extract(request,'$.class')='unknown' AND json_extract(request,'$.failed_phase') IN ('warmup','generate')))",
            params![e.epoch,e.attempt], |r|r.get(0))?
    } else {
        None
    };
    let progress = crate::repair::resource_request(db, e)?.unwrap_or_default();
    Ok(started.map(|s| s.saturating_add(REPAIR_SECONDS).max(progress.until)))
}

pub(crate) fn intent(db: &State, e: &Epoch, t: i64) -> Result<Intent> {
    use Intent::*;
    if e.operation.is_some() || e.owner.as_ref().is_some_and(|o| o.matched) {
        return Ok(Active);
    }
    if e.owner.is_some() || e.held || (e.imported && e.status.is_some()) {
        return Ok(Protected {
            reason: "ownership or prior handoff unresolved",
        });
    }
    if let Some(until) = crate::recovery::lane::local_until(db, e, t)? {
        // Only a checked parking window returns zero. A scheduled agent
        // recheck never becomes offload authority when its time passes.
        return Ok(if until == 0 {
            Offload
        } else {
            RepairLocal { until }
        });
    }
    if let Some(until) = repair_deadline(db, e)?
        && t < until
    {
        return Ok(RepairLocal { until });
    }
    if !e.imported
        && e.landed.is_none()
        && e.restart_after <= t
        && matches!(
            e.phase,
            P::Planned | P::Preflight | P::Acquire | P::Warmup | P::LocalChecks
        )
        && crate::engine::ready_for_dispatch(db, e)?
    {
        return Ok(Dispatch);
    }
    Ok(Offload)
}

// This projection is persisted only on transitions. Per-artifact physical
// progress, including upload intents, stays in storage_journal.
#[allow(clippy::too_many_arguments)]
pub(crate) fn decisions(
    db: &State,
    epochs: &[Epoch],
    rows: &[StorageSummary],
    scratch: bool,
    allowed: Option<&BTreeSet<u64>>,
    portable: &BTreeMap<Uuid, Option<i64>>,
    cold: &BTreeMap<Uuid, u64>,
    blocked: &Value,
) -> Result<Value> {
    let t = now();
    let mut lanes = BTreeMap::new();
    let rotation = get::<Value>(&db.conn, "rotation_decisions")?.unwrap_or_default();
    for e in epochs {
        if e.phase == P::Landed && e.artifacts.is_empty() {
            continue;
        }
        let policy = intent(db, e, t)?;
        let request = crate::repair::resource_request(db, e)?;
        let mut items = BTreeMap::new();
        for row in rows.iter().filter(|r| r.epoch == e.epoch) {
            let id = row.id;
            let external = row.creator.starts_with("offload-");
            let authorized = scratch
                && if external {
                    portable.contains_key(&id)
                } else {
                    allowed.is_some_and(|a| a.contains(&e.epoch))
                };
            let refusal = blocked[&id.to_string()]["reason"].as_str();
            let pick = &rotation["items"][&id.to_string()];
            let (state, reason) = match row.phase {
                Removed => ("retired", "absence verified"),
                Removing => ("retiring", "removal intent"),
                Reserved | Uploading | Verifying
                    if rotation["generation"] == db.generation && pick.is_string() =>
                {
                    ("offloading", pick.as_str().unwrap())
                }
                Reserved | Uploading | Verifying | Parked | Evicting => (
                    "offloading",
                    "finish journaled upload, verification and eviction",
                ),
                Restoring | Installing | Restored | DeletePending | Deleting => {
                    ("restoring", "finish installation, acceptance and cleanup")
                }
                RemoteOnly
                    if authorized
                        && (policy == Intent::Dispatch
                            || portable
                                .get(&id)
                                .copied()
                                .flatten()
                                .is_some_and(|start| start <= t)) =>
                {
                    ("restore_queued", "awaiting verified fit and storage grant")
                }
                RemoteOnly
                    if authorized
                        && e.phase == P::Repair
                        && e.artifacts.first() == Some(&id)
                        && crate::storage::manage::repair::returning(&db.conn, id)? =>
                {
                    (
                        "restore_queued",
                        "waiting for full restore and diagnostic headroom",
                    )
                }
                RemoteOnly => ("parked", "remote custody, awaiting runnable consumer"),
                _ if refusal.is_some() => ("protected", refusal.unwrap_or_default()),
                _ if policy == Intent::Active => ("in_use", "active owner"),
                _ if matches!(policy, Intent::RepairLocal { .. }) => {
                    ("repair_local", "within active code repair budget")
                }
                _ if external && row.phase == Cleared => {
                    ("returned", "new handoff required for another rotation")
                }
                _ if !row.consumers.is_empty()
                    && e.phase == P::Repair
                    && crate::recovery::lane::local_until(db, e, t)? != Some(0) =>
                {
                    ("protected", "repair input held locally")
                }
                _ if !cold.contains_key(&id) => ("protected", row.reason.as_str()),
                _ if !authorized => ("protected", "missing scratch or assignment release"),
                _ if rotation["generation"] == db.generation && pick.is_string() => {
                    ("local", pick.as_str().unwrap())
                }
                _ => ("offload_queued", "eligible for next storage arbitration"),
            };
            items.insert(
                id,
                json!({"state":state,"reason":reason,"phase":row.phase,"bytes":row.bytes}),
            );
        }
        let unregistered = if !items.is_empty() {
            None
        } else if e.imported {
            Some("no reviewed directory handoff")
        } else {
            Some("no registered local data")
        };
        lanes.insert(
            e.epoch,
            json!({"intent":policy,"unregistered":unregistered,"artifacts":items,"resources":request}),
        );
    }
    Ok(json!(lanes))
}

pub(crate) fn persist(c: &Connection, current: &Value) -> Result<()> {
    // A maintenance thread can finish retirement between sampling the lanes
    // and taking this write transaction. Do not recreate the retired event.
    let mut current = current.clone();
    let mut stmt =
        c.prepare("SELECT epoch FROM landings WHERE json_extract(proof,'$.done') IS NOT NULL")?;
    for n in stmt.query_map([], |r| r.get::<_, u64>(0))? {
        current
            .as_object_mut()
            .context("lane policy")?
            .remove(&n?.to_string());
    }
    let current = &current;
    let old = get::<Value>(c, "lane_policy")?.unwrap_or_default();
    if old != *current {
        for (n, v) in current.as_object().context("lane policy")? {
            if old[n] != *v {
                state::event(c, Some(n.parse()?), "lane_policy", v)?;
            }
        }
        state::put(c, "lane_policy", current)?;
    }
    Ok(())
}
