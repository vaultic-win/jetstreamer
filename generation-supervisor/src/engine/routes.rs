//! Execution approval and storage availability are independent of the import
//! checker. No file discovered in a legacy tree is a claim on that tree.
use super::*;
use std::{io::Read, os::fd::AsRawFd};

const PIN: &str = "execution-binding.json";

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Binding {
    campaign: Uuid,
    config: r2::Bound,
}

impl Binding {
    fn read(db: &State) -> Result<Option<Self>> {
        let path = db.dir.join(PIN);
        let inode = match OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_PATH | libc::O_NOFOLLOW)
            .open(&path)
        {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            r => r?,
        };
        let stamp = inode.metadata()?;
        ensure!(
            stamp.is_file()
                && stamp.nlink() == 1
                && stamp.uid() == unsafe { libc::geteuid() }
                && stamp.mode() & 0o077 == 0
                && (1..16384).contains(&stamp.len()),
            "unsafe execution binding"
        );
        let mut bytes = Vec::new();
        File::open(format!("/proc/self/fd/{}", inode.as_raw_fd()))?
            .take(16384)
            .read_to_end(&mut bytes)?;
        ensure!(
            bytes.len() as u64 == stamp.len()
                && bytes.trim_ascii_start().starts_with(b"{")
                && inode.metadata()?.nlink() == 1,
            "changed execution binding"
        );
        let pin: Self = serde_json::from_slice(&bytes).context("invalid execution binding")?;
        ensure!(pin.campaign == db.config.id, "foreign campaign binding");
        pin.config.validate()?;
        Ok(Some(pin))
    }
    fn config(&self) -> Result<Config> {
        serde_json::from_slice(&self.config.read()?).context("invalid execution configuration")
    }
}

/// The operator's ordinary account owns the private state directory. Publish
/// the exact config pin atomically, never an in-place editable manifest.
pub fn bind(db: &State, path: PathBuf, sha256: String) -> Result<()> {
    let pin = Binding {
        campaign: db.config.id,
        config: r2::Bound { path, sha256 },
    };
    let cfg = pin.config()?;
    reviewed(db, &cfg)?;
    executable_volume(&db.config.root)?;
    // Each replay still verifies its own inputs immediately before dispatch.
    // One unresolved assignment must not strand another healthy lane.
    ensure!(
        cfg.assigned
            .iter()
            .any(|&n| cfg.plan(n).and_then(|p| p.verify_enrollment()).is_ok()),
        "no assigned epoch has qualified input bindings"
    );
    let generation = controller(&db.conn)?.context("controller offline")?;
    ensure!(
        get::<i64>(&db.conn, "follow")? == Some(generation),
        "controller does not follow releases"
    );
    let next = db.dir.join(format!(".binding-{}", Uuid::new_v4()));
    publish(&next, &serde_json::to_vec(&pin)?)?;
    fs::rename(next, db.dir.join(PIN))?;
    File::open(&db.dir)?.sync_all()?;
    Ok(())
}

pub(super) struct Runtime {
    pub cfg: Config,
    pub release: Release,
    pub client: r2::LiveR2,
    _locks: Vec<File>,
    binding: Option<Binding>,
}

// These fields only affect subsequent placements. Every running order
// keeps its original CPU set, memory ceiling, source and destination.
fn same_running_policy(mut old: Value, mut new: Value) -> bool {
    for value in [&mut old, &mut new] {
        value["ownership"] = Value::Null;
        value["limits"]["max_lanes"] = Value::Null;
        value["limits"]["initial_lanes"] = Value::Null;
    }
    old == new
}

#[test]
fn renewal_only_retunes_the_next_lane_count() {
    let cfg = json!({"assigned":[201],"ownership":"a","limits":{"max_lanes":5,"ram_per_lane":10,"floor":4}});
    let mut next = cfg.clone();
    next["ownership"] = json!("b");
    next["limits"]["max_lanes"] = json!(8);
    next["limits"]["initial_lanes"] = json!(5);
    assert!(same_running_policy(cfg.clone(), next.clone()));
    for key in ["ram_per_lane", "floor", "cpu_per_lane"] {
        let mut edited = next.clone();
        edited["limits"][key] = json!(99);
        assert!(!same_running_policy(cfg.clone(), edited));
    }
    next["assigned"] = json!([202]);
    assert!(!same_running_policy(cfg, next));
}

impl Runtime {
    pub fn new(db: &State, cfg: Config) -> Result<Self> {
        let release = reviewed(db, &cfg)?;
        let client = r2::LiveR2::from_env(&cfg.destination)?;
        let locks = leases(db, &cfg.destination)?;
        put(
            &db.conn,
            "destination",
            &sha(serde_json::to_vec(&cfg.destination)?),
        )?;
        Ok(Self {
            cfg,
            release,
            client,
            _locks: locks,
            binding: None,
        })
    }

    // A renewal must not change the executable, storage identities, or
    // resource policy underneath a worker. A changed pin always revalidates.
    pub fn follow(db: &State, slot: &mut Option<Self>) -> Result<bool> {
        let Some(pin) = Binding::read(db)? else {
            ensure!(slot.is_none(), "bound execution pin is missing");
            return Ok(false);
        };
        if slot.as_ref().and_then(|r| r.binding.as_ref()) == Some(&pin) {
            pin.config.verify()?;
            slot.as_ref().unwrap().cfg.ownership.verify()?;
            return Ok(false);
        }
        let cfg = pin.config()?;
        if let Some(prior) = slot {
            let release = reviewed(db, &cfg)?;
            ensure!(
                cfg.destination == prior.cfg.destination && cfg.scratch == prior.cfg.scratch,
                "cannot replace an active destination or scratch binding"
            );
            if db.epochs()?.iter().any(|e| e.operation.is_some()) || repair::active(db) > 0 {
                ensure!(
                    same_running_policy(
                        serde_json::to_value(&prior.cfg)?,
                        serde_json::to_value(&cfg)?
                    ) && release.source_revision == prior.release.source_revision,
                    "changed runtime deferred until existing jobs drain"
                );
            }
            prior.release = release;
            prior.cfg = cfg;
        } else {
            *slot = Some(Self::new(db, cfg)?);
        }
        db.transaction(|c| event(c, None, "release_bound", &pin.config.sha256))?;
        slot.as_mut().unwrap().binding = Some(pin);
        Ok(true)
    }
}

fn reviewed(db: &State, c: &Config) -> Result<Release> {
    let active = c.validate(db)?;
    if let Some(reviewed) = get::<String>(&db.conn, "approved_runtime")? {
        ensure!(
            reviewed == c.runtime_hash(&active)?,
            "superseded or unreviewed runtime, restore the approved repair release"
        );
    }
    for e in db.epochs()? {
        if !e.imported
            && (e.operation.is_some()
                || e.status.is_some()
                || matches!(e.phase, Phase::Repair | Phase::ValidateFix))
        {
            ensure!(
                c.assigned.contains(&e.epoch),
                "release omits unsettled epoch {}",
                e.epoch
            );
        }
    }
    if let Some(previous) = get::<String>(&db.conn, "destination")? {
        ensure!(
            previous == sha(serde_json::to_vec(&c.destination)?),
            "campaign destination changed"
        )
    }
    Ok(active)
}

pub(super) fn report(
    db: &State,
    runtime: Option<&Runtime>,
    plan: &planner::Plan,
    follow: bool,
    binding_valid: bool,
) -> Result<()> {
    let paused = db.paused()?;
    let cfg = runtime.map(|r| &r.cfg);
    let staging = cfg.map_or_else(|| Limits::default().staging, |c| c.limits.staging);
    let scratch = cfg.and_then(|c| c.scratch.as_ref());
    let inventory = storage::explain(&db.conn, &db.config.node)?;
    let epochs = db.epochs()?;
    let intake = Intake::load(&db.conn, &db.config)?;
    let pressure = get::<bool>(&db.conn, "pressure")?.unwrap_or_default();
    let mut grouped = BTreeMap::new();
    let mut audited_tail = None;
    let overlap = get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default();
    let headroom = plan
        .free
        .saturating_sub(plan.floor)
        .saturating_sub(plan.growth)
        .saturating_sub(overlap);
    for e in epochs
        .iter()
        .filter(|e| intake.includes(e.epoch) && crate::recovery::eligible(e))
    {
        let Some(w) = get::<Value>(&db.conn, &format!("recovery:{}", e.epoch))? else {
            continue;
        };
        let b = &w["budget"];
        if e.epoch == 259
            && w["generation"] == db.generation
            && w["private_tail_check"]["private_epoch"] == 260
            && w["private_tail_check"]["admission"] == false
            && w["checked"]
                .as_i64()
                .is_some_and(|at| (0..=180).contains(&(now() - at)))
        {
            audited_tail = Some(w["private_tail_check"].clone());
        }
        if let (Some(first), Some(last), Some(needed)) = (
            b["inputs"]["first"].as_u64(),
            b["inputs"]["through"].as_u64(),
            b["needed"].as_u64(),
        ) {
            // The import review prices the source workspace. A concurrent
            // replay also needs staging, just like a singleton forecast.
            let included = b["inputs"]["index_and_logs"].as_u64().unwrap_or(0);
            let index = cfg
                .and_then(|c| c.replay.private_tails.get(&first))
                .filter(|t| t.through == last)
                .map_or(included, |t| t.index_and_log_bytes.max(included));
            let workspace = needed.saturating_add(index - included);
            let peak = workspace.saturating_add(staging);
            grouped
                .entry(first)
                .or_insert(json!({"first":first,"through":last,
                "workspace_bytes":workspace,"staging_bytes":staging,
                "index_and_log_bytes":(index > 0).then_some(index),
                "estimated_bytes":peak,"shortfall_bytes":peak.saturating_sub(headroom),
                "measured_input":b["inputs"]["input_measured"],"admission":false}));
        }
    }
    let mut cohorts: Vec<_> = grouped.into_values().collect();
    cohorts.sort_by_key(|v| v["estimated_bytes"].as_u64());
    let storage_only = get::<String>(&db.conn, "mode")?.as_deref() == Some("storage");
    let storage_pause = if storage_only {
        get::<bool>(&db.conn, "offload_paused")?.unwrap_or(true)
    } else {
        paused
    };
    let released = if storage_only {
        get::<String>(&db.conn, "offload_release")?
    } else {
        runtime.and_then(|r| r.release.offload.as_ref().map(|p| p.sha256.clone()))
    };
    let until = if storage_only {
        get::<i64>(&db.conn, "offload_until")?
    } else if let Some(r) = runtime {
        if let Some(pin) = &r.release.offload {
            storage::Offload::load(db, pin)
                .ok()
                .map(|s| s.valid_until.min(r.release.valid_until))
        } else {
            Some(r.release.valid_until)
        }
    } else {
        None
    };
    let mut portable =
        get::<(i64, BTreeMap<Uuid, Option<i64>>, i64)>(&db.conn, "offload_eligible")?
            .filter(|(generation, _, expiry)| {
                *generation == db.generation && released.is_some() && *expiry > now()
            })
            .map(|(_, m, _)| m)
            .unwrap_or_default();
    let admission = get::<Value>(&db.conn, "admission_intent")?
        .filter(|a| !storage_only && a["generation"] == db.generation);
    if let Some(ref resume) = admission
        && let Some(id) = resume["choice"]["artifact"]
            .as_str()
            .and_then(|s| Uuid::parse_str(s).ok())
        && let Some(start) = portable.get_mut(&id)
    {
        *start = Some(0);
    }
    let blocked = if released.is_some() {
        get::<Value>(&db.conn, "offload_blockers")?.unwrap_or_default()
    } else {
        Value::Null
    };
    let mut cold = storage::cold_candidates(&db.conn, &db.config.node, &epochs)?;
    cold.retain(|id, _| {
        inventory.iter().any(|r| {
            r.id == *id && (!r.creator.starts_with("offload-") || portable.contains_key(id))
        })
    });
    let lanes = storage::policy::decisions(
        db,
        &epochs,
        &inventory,
        binding_valid
            && (storage_only || scratch.is_some())
            && until.is_some_and(|expiry| expiry > now())
            && !storage_pause
            && !epochs.iter().any(|e| {
                e.operation.is_none()
                    && e.owner.as_ref().is_some_and(|o| !o.remote)
                    && !crate::legacy_exit::idle_claim(db, e)
            }),
        cfg.map(|c| &c.assigned),
        &portable,
        &cold,
        &blocked,
    )?;
    cold.retain(|id, _| {
        inventory.iter().any(|r| {
            r.id == *id
                && lanes[r.epoch.to_string()]["artifacts"][id.to_string()]["state"]
                    == "offload_queued"
        })
    });
    let cold_bytes = cold.values().copied().fold(0u64, u64::saturating_add);
    // These numbers identify useful qualifications and spill targets. They
    // never fund a reservation, split a cohort, or confer ownership.
    let mut singles = Vec::new();
    let mut joint = Vec::new();
    let mut held = Vec::new();
    let mut peaks = Vec::new();
    for e in epochs
        .iter()
        .filter(|e| intake.includes(e.epoch) && e.imported && e.inventory == "missing")
    {
        if e.held || e.owner.is_some() || e.status.is_some() || e.operation.is_some() {
            held.push(e.epoch);
        } else if let Some((first, last)) = crate::recovery::group(e.epoch) {
            joint.push(e.epoch);
            // Only count one peak per complete, distinct cohort.
            if let Some(row) = cohorts
                .iter()
                .find(|c| c["first"] == first && c["through"] == last)
            {
                peaks.push((first, last, row["estimated_bytes"].as_u64().unwrap()));
            }
        } else if let Some(f) = plan.epochs.iter().find(|f| f.epoch == e.epoch) {
            singles.push(
                json!({"epoch":e.epoch,"runtime":replay::runtime(e.epoch).ok(),
                "estimated_bytes":f.reserve,"shortfall_bytes":f.reserve.saturating_sub(headroom),
                "needs_input_qualification":true, "admission":false}),
            );
            peaks.push((e.epoch, e.epoch, f.reserve));
        }
    }
    peaks.sort_by_key(|&(first, last, peak)| (peak, first, last));
    peaks.dedup();
    let mut relief = Vec::new();
    let mut total = 0u64;
    for &(first, last, peak) in &peaks {
        total = total.saturating_add(peak);
        let gap = total.saturating_sub(headroom);
        relief.push(json!({"lanes":relief.len()+1,"adding":[first,last],"total_bytes":total,
            "shortfall_bytes":gap,"shortfall_even_after_all_candidates":gap.saturating_sub(cold_bytes)}));
    }
    let legacy = epochs
        .iter()
        .filter(|e| {
            e.imported
                && e.owner.as_ref().is_some_and(|o| !o.remote)
                && !crate::legacy_exit::idle_claim(db, e)
        })
        .map(|e| e.epoch)
        .collect::<Vec<_>>();
    let active = binding_valid && runtime.is_some_and(|r| r.release.valid_until > now());
    let bound = if storage_only {
        if !binding_valid {
            "storage release rejected"
        } else if storage_pause {
            "storage paused"
        } else if !legacy.is_empty() {
            "storage waiting for legacy drain"
        } else {
            "storage only"
        }
    } else if !binding_valid {
        "execution binding rejected"
    } else if runtime.is_none() {
        "no execution release"
    } else if !active {
        "release expired"
    } else if paused {
        "admissions paused"
    } else if !legacy.is_empty() {
        "legacy resources unbounded"
    } else if pressure {
        "storage pressure"
    } else {
        "execution enabled"
    };
    let (bucket, location) = match scratch {
        Some(ScratchLocation::Legacy(s)) => {
            let ready = ["GS_SCRATCH_ACCESS_KEY_ID", "GS_SCRATCH_SECRET_ACCESS_KEY"]
                .iter()
                .all(|k| std::env::var_os(k).is_some_and(|v| !v.is_empty()));
            (
                s.bucket.as_str(),
                if ready {
                    "legacy scratch configured"
                } else {
                    "legacy scratch login missing"
                },
            )
        }
        Some(ScratchLocation::Production) => (r2::BUCKET, "R2 scratch configured"),
        None if storage_only => (r2::BUCKET, "R2 scratch only"),
        None if cfg.is_some() => (r2::BUCKET, "scratch disabled"),
        None => (r2::BUCKET, "R2 scratch unbound"),
    };
    let prefix = runtime
        .and_then(|r| r.release.scratch_cleanup_prefix.clone())
        .unwrap_or_else(|| storage::ScratchScope::SHARED_PREFIX.to_owned());
    let mut summary = format!(
        "{bound} · {location} · {} cold sets ({} GB) · {} legacy claims",
        cold.len(),
        cold_bytes / planner::GB,
        legacy.len()
    );
    if let Some(first) = singles.first() {
        summary.push_str(&format!(" · check E{}", first["epoch"]));
    } else if !joint.is_empty() {
        summary.push_str(&format!(" · {} need joint replay", joint.len()));
        if audited_tail.is_some() && joint.contains(&259) {
            summary.push_str(" · E259 manifest checked");
        }
    }
    let storage_mode = json!({"only":storage_only,"paused":storage_pause,"offload_release":released,
        "valid_until":until,
        "blockers":blocked,"repair_budget_seconds":storage::policy::REPAIR_SECONDS});
    let mut data = json!({"storage_mode":storage_mode,"lane_policy":lanes,
        "admission_intent":admission,
        "plan":plan.id,"at":now(),"plan_at":plan.at,"follow":follow,"paused":paused,"execution_release_current":active,
        "binding_valid": binding_valid, "controller_generation":db.generation, "release_sha256":runtime.map(|r| &r.cfg.ownership.sha256),
        "release_valid_until":runtime.map(|r|r.release.valid_until),"scratch_prefix":prefix,
        "scratch_bucket":bucket,"scratch_path":format!("s3://{bucket}/{prefix}"),
        "assigned":cfg.map(|c|&c.assigned),"legacy_local_claims":legacy,"after_reserves_bytes":headroom,
        "managed_artifacts":inventory.len(),"scratch":location,"candidate_bytes_before_census":cold_bytes,
        "cold_sets_before_census":cold,"pressure":pressure,
        "storage_plan":get::<Value>(&db.conn,"storage_plan")?, "storage_overlap_bytes":overlap,
        "last_storage_choice":get::<Value>(&db.conn,"storage_choice")?,
        "import_holds":held, "joint_inputs":joint, "independent_input_checks":singles,
        "replay_adapter":"singleton+private-tail", "joint_replay_supported":false,
        "private_tail_adapter":{"epoch":259,"through":260,"publish_through":259,
            "manifest_check":audited_tail,"requires_index_and_log_budget":true,
            "configured":cfg.is_some_and(|c|c.replay.private_tails.contains_key(&259)),
            "enrolled":epochs.iter().any(|e|e.epoch==259 && !e.imported && e.private_tail.is_some()),
            "admission":false},
        "disk_only_projection":relief, "cohort_estimates":cohorts,"summary":summary});
    data["active_range"] = json!(intake.label());
    data["continuing"] = json!(intake.carry);
    data["range_revision"] = json!(intake.revision);
    data["admissible_assignment"] = json!(cfg.map(|c| {
        c.assigned
            .iter()
            .filter(|&&n| intake.includes(n))
            .collect::<Vec<_>>()
    }));
    db.transaction(|c| {
        storage::policy::persist(c, &lanes)?;
        put(c, "route_summary", &summary)?;
        put(c, "routes", &data)
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::{PermissionsExt, symlink};
    #[test]
    fn follow_rejects_a_foreign_or_unsafe_pin_and_retries_without_mutation() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, 259, 259, tmp.path().join("data"))?),
            true,
        )?;
        let mut slot = None;
        assert!(!Runtime::follow(&db, &mut slot)?);
        let cfg = tmp.path().join("config");
        publish(&cfg, b"{}")?;
        let mut pin = Binding {
            campaign: Uuid::new_v4(),
            config: r2::Bound {
                path: cfg.clone(),
                sha256: sha("{}"),
            },
        };
        let path = db.dir.join(PIN);
        publish(&path, &serde_json::to_vec(&pin)?)?;
        assert!(Binding::read(&db).is_err());
        pin.campaign = db.config.id;
        fs::write(&path, serde_json::to_vec(&pin)?)?;
        assert_eq!(Binding::read(&db)?.as_ref(), Some(&pin));
        assert!(Runtime::follow(&db, &mut slot).is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o644))?;
        assert!(Binding::read(&db).is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        fs::write(&path, vec![b' '; 16384])?;
        assert!(Binding::read(&db).is_err());
        fs::remove_file(&path)?;
        symlink(&cfg, &path)?;
        assert!(Binding::read(&db).is_err());
        fs::remove_file(&path)?;
        fs::hard_link(&cfg, &path)?;
        assert!(Binding::read(&db).is_err());
        fs::remove_file(&path)?;
        publish(&path, &serde_json::to_vec(&pin)?)?;
        fs::write(&cfg, b"changed")?;
        assert!(Runtime::follow(&db, &mut slot).is_err());
        assert!(slot.is_none() && db.paused()?);
        assert!(get::<String>(&db.conn, "destination")?.is_none());
        Ok(())
    }
}
