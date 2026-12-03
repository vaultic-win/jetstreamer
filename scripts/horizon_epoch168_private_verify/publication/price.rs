use super::*;

#[cfg(not(any(publication_epoch146, publication_epoch170)))]
const DRAIN: &str = "84f37a4cb4886968c932b624b47a7863fde5b115eff2bbd11a4255f4c5f4bee9";
#[cfg(not(any(publication_epoch146, publication_epoch170)))]
const ASSEMBLY: &str = "76196db58c045a44b3b910823a60ae16db769302c4bff681ccd1598eb3b856e9";
#[cfg(not(any(publication_epoch146, publication_epoch170)))]
const SHARES: [(&str, &str, u64, u64); 3] = [
    (
        "source_qualification",
        "ab8147b379d144a696b1d210127ea866",
        4 << 30,
        1_000_000,
    ),
    (
        "epoch168_classifier_build",
        "9ea5ace532d34416afe0a678ef51a437",
        768 << 20,
        500_000,
    ),
    (
        "checksum_read",
        "e88bd2815ad54ea4aef39c4f59adfcbb",
        128 << 20,
        250_000,
    ),
];

fn signed(q: &Value, k: &str) -> Result<i64> {
    q[k].as_i64().with_context(|| format!("missing {k}"))
}

#[cfg(not(any(publication_epoch146, publication_epoch170)))]
fn funded(q: &Value) -> Result<(u64, u64, Value)> {
    let s = &q["closed_167_suballocations"];
    ensure!(
        q.get(ALLOCATION).is_none()
            && q["resource_credit_bytes"] == 0
            && s["native_drain"]["sha256"] == DRAIN
            && s["retained_producer_ram"] == 42u64 << 30
            && s["retained_cpu_micros_per_second"] == 3_000_000
            && s["guard_ram_separate"] == 1u64 << 30
            && s["additional_ram"] == 0
            && s["additional_home"] == 0
            && q["epoch157_lanej_rotation"]["sublease"]["cpu_micros_per_second"] == 0
            && q["epoch157_lanej_rotation"]["sublease"]["ram_bytes"] == 0,
        "changed 167 or occupied 157 allocation"
    );
    #[cfg(publication_epoch167)]
    {
        let previous = &q["publication168_allocation"];
        let scan = &q["private_verification167"];
        let return_ = &q["post_assembly_167_ram_return"];
        ensure!(
            previous["charged"] == false
                && previous["owner"]["phase"] == "closed"
                && previous["owner"]["closure"]["sha256"] == OLD_CLOSURE_SHA
                && previous["additional_home"] == 0
                && previous["resource_credit_bytes"] == 0
                && scan["phase"] == "closed"
                && scan["accepted"]["sha256"] == SCAN_ACCEPTED
                && scan["for_exact_admitter"] == false
                && scan["reserved_scan_ram"] == 0
                && scan["reserved_scan_cpu_micros"] == 0
                && scan["receiver_ram"] == 0
                && q["epoch167_private_assembly"]["phase"] == "closed"
                && s["remaining_producer_ram"] == (10u64 << 30)
                && return_["publisher_slot"] == MEMORY
                && return_["scanner_slot"] == (2u64 << 30)
                && return_["publication_preparation"]["sha256"] == STATIC
                && return_["newly_freed_physical_ram"] == 0,
            "epoch 167 retained publisher slice or its prior owners changed"
        );
    }
    #[cfg(publication_epoch172)]
    {
        let old = &q["publication167_allocation"];
        ensure!(
            old["charged"] == false
                && old["owner"]["phase"] == "closed"
                && old["owner"]["closure"]
                    == json!(fixed(Path::new(RT).join(OLD_CLOSURE), OLD_CLOSURE_SHA))
                && old["unit"] == "horizon-retained-publish-167-20261129-v1.service"
                && old["operator"]["sha256"] == OLD_SEAL
                && old["epoch"] == 167
                && old["memory_max"] == MEMORY
                && old["cpu_micros_per_second"] == CPU
                && old["additional_home"] == 0
                && old["additional_ram"] == 0
                && old["resource_credit_bytes"] == 0
                && s["remaining_producer_ram"] == 10u64 << 30
                && q["post_assembly_167_ram_return"]["publisher_slot"] == MEMORY
                && q["original_172_accounting"]["phase"] == "committed"
                && q["original_172_accounting"]["invocation_id"]
                    == "0e17b745938546608b0bdc52815151d0"
                && q["epoch167_private_assembly"]["phase"] == "closed",
            "previous serial publisher has not returned the exact slot or the original 172 producer is still active"
        );
    }
    let assembly = &q["epoch167_private_assembly"];
    let assembly_cpu = match string(assembly, "phase")? {
        "booked" => {
            ensure!(
                assembly["booking"]["sha256"] == ASSEMBLY
                    && assembly["additional_compute_cpu"] == 0
                    && assembly["additional_compute_ram"] == 0
                    && assembly["output_cap"] == 137_506_062_336u64,
                "different active 167 reservation"
            );
            1_000_000
        }
        "closed" => {
            ensure!(
                assembly["terminal"]["sha256"]
                    .as_str()
                    .is_some_and(custody::is_digest)
                    && assembly["additional_home"] == 0,
                "different completed 167 reservation"
            );
            0
        }
        _ => bail!("167 assembly has no recognized booking or terminal"),
    };
    let mut returned = 0;
    let mut closed = json!({});
    for (name, iid, mem, quota) in SHARES {
        let phase = &s["phases"][name];
        ensure!(
            phase["phase"] == "terminal"
                && phase["invocation"] == iid
                && phase["manager_message"] == "7ad2d189f7e94e70a38c781354912448"
                && phase["cursor"].as_str().is_some_and(|v| !v.is_empty())
                && s[name]["cpu_micros_per_second"] == quota
                && s[name]["ram_bytes"] == mem,
            "unreconciled {name} sublease"
        );
        returned += quota;
        closed[name] = json!({"terminal":phase,"cpu_micros_per_second":quota});
    }
    let pool = &s["unassigned"];
    let cpu = num(pool, "cpu_micros_per_second")?;
    ensure!(
        cpu + returned + assembly_cpu == 3_000_000 && cpu + returned >= CPU,
        "167 CPU is already pledged"
    );
    let mem = num(pool, "ram_bytes")?
        .checked_sub(MEMORY)
        .context("insufficient retained RAM")?;
    Ok((mem, cpu + returned - CPU, closed))
}

pub(super) fn account(q: Value, operator: &Bound) -> Result<Value> {
    ensure!(
        q["package"]["path"].as_str().is_some() && q["fits"].is_boolean(),
        "incomplete provider quote"
    );
    let owner = super::lifecycle::owner()?;
    apply(q, operator, owner)
}

#[cfg(not(any(publication_epoch146, publication_epoch170)))]
fn apply(mut q: Value, operator: &Bound, owner: Value) -> Result<Value> {
    let (ram, cpu, closed) = funded(&q)?;
    let mut reservation = json!({"operator":operator,"epoch":EPOCH,"unit":UNIT,"workspace_sha256":WORKSPACE,
        "private_reconciliation_sha256":RECONCILED,"owner":owner,"closed_subleases":closed,
        "memory_max":MEMORY,"cpu_micros_per_second":CPU,"swap_max":0,"metadata_bytes":META,
        "additional_ram":0,"additional_cpu":0,"archive_scratch_bytes":0,"replay_lane":false,
        "resource_credit_bytes":0,"canonical_writes_authorized_by_account":false});
    if owner["phase"] != "closed" {
        let previous = signed(&q, "home_margin")?;
        q["required_home"] = json!(
            num(&q, "required_home")?
                .checked_add(META)
                .context("HOME overflow")?
        );
        q["guard_floor"] = json!(
            num(&q, "guard_floor")?
                .checked_add(META)
                .context("floor overflow")?
        );
        q["home_margin"] = json!(
            previous
                .checked_sub(META as i64)
                .context("HOME underflow")?
        );
        q["fits"] = json!(q["fits"] == true && signed(&q, "home_margin")? >= 0);
        let shares = &mut q["closed_167_suballocations"];
        shares["unassigned"]["ram_bytes"] = json!(ram);
        shares["unassigned"]["cpu_micros_per_second"] = json!(cpu);
        reservation["charged"] = json!(true);
        reservation["additional_home"] = json!(META);
    } else {
        reservation["charged"] = json!(false);
        reservation["additional_home"] = json!(0);
    }
    #[cfg(any(
        publication_epoch167,
        publication_epoch172,
        publication_epoch146,
        publication_epoch170
    ))]
    {
        q["epoch143_protected_runway_required_home"] = json!(
            num(&q, "epoch143_protected_runway_required_home")?.max(num(&q, "required_home")?)
        );
    }
    q[ALLOCATION] = reservation;
    Ok(q)
}

fn provider(ref_: &Bound) -> Result<Value> {
    let family = Path::new(RT).join("epoch162-first-hourly-completion-20261127-v2");
    let dir = ref_.path.parent().context("no provider dir")?;
    let parse = |v: &str| {
        v.strip_prefix("issued-price-v")
            .and_then(|s| s.parse::<u32>().ok())
    };
    let ver = dir
        .file_name()
        .and_then(|s| s.to_str())
        .and_then(parse)
        .context("unrecognized provider")?;
    ensure!(
        ref_.path
            .file_name()
            .is_some_and(|v| v == "deployment-seal-receipt.json")
            && dir.parent() == Some(&family)
            && ver >= 38,
        "unregistered publication provider"
    );
    let latest = fs::read_dir(&family)?
        .collect::<std::io::Result<Vec<_>>>()?
        .into_iter()
        .filter_map(|e| {
            parse(e.file_name().to_str()?)
                .filter(|_| e.path().join("deployment-seal-receipt.json").is_file())
        })
        .max();
    ensure!(
        latest == Some(ver),
        "use the latest completely issued provider"
    );
    let seal = ref_.json()?;
    ensure!(
        seal["destination"] == dir.to_str().unwrap(),
        "different provider directory"
    );
    let member = seal["members"]
        .as_array()
        .context("provider members")?
        .iter()
        .find(|m| m["name"] == "capacity.py")
        .context("missing capacity")?;
    let entry = dir.join("capacity.py");
    fixed(&entry, string(member, "sha256")?).binary()?;
    #[cfg(publication_epoch167_resume)]
    let roster = "publication167_resume_roster";
    #[cfg(not(any(
        publication_epoch167_resume,
        publication_epoch146,
        publication_epoch170
    )))]
    let roster = "whole_roster";
    #[cfg(publication_epoch146)]
    let roster = "publication146_roster";
    #[cfg(publication_epoch170)]
    let roster = "publication170_roster";
    let output = command(&[
        "/usr/bin/python3",
        "-IB",
        "-c",
        "import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])[sys.argv[2]]()))",
        entry.to_str().unwrap(),
        roster,
    ])?;
    let w: Value = serde_json::from_str(&output)?;
    let time = w["recorded_unix_seconds"]
        .as_f64()
        .context("roster observation time")?;
    ensure!(
        w["package"] == serde_json::to_value(ref_)?
            && (0.0..=180.0).contains(&(nanos()? as f64 / 1e9 - time))
            && w["preparation_only"] == false
            && w["resource_credit_bytes"] == 0
            && w[ALLOCATION]["operator"] == serde_json::to_value(own_seal()?)?
            && super::lifecycle::root_snapshot(&reference(&w, "fleet")?)?["owner"] == "/root",
        "changed provider or fleet"
    );
    let writer = super::lifecycle::root_snapshot(&reference(&w, "writer")?)?;
    #[cfg(not(any(
        publication_epoch167,
        publication_epoch172,
        publication_epoch146,
        publication_epoch170
    )))]
    let _ = writer;
    #[cfg(any(
        publication_epoch167,
        publication_epoch172,
        publication_epoch146,
        publication_epoch170
    ))]
    {
        let ready = reference(&writer, "ready")?.json()?;
        let registration = &ready[format!("publication{EPOCH}")];
        ensure!(
            registration["operator"] == serde_json::to_value(own_seal()?)?
                && registration["verified_inputs"]
                    == serde_json::to_value(fixed(root().join(workspace_name()), WORKSPACE))?
                && registration["verified_scan"]
                    == serde_json::to_value(fixed(Path::new(RT).join(RECON), RECONCILED))?,
            "active writer did not enroll this epoch {EPOCH} publisher"
        );
    }
    Ok(w)
}

#[cfg(any(
    publication_epoch167,
    publication_epoch172,
    publication_epoch146,
    publication_epoch170
))]
fn workspace_name() -> &'static str {
    #[cfg(publication_epoch146)]
    return "CURRENT_READER_PLAN.json";
    #[cfg(publication_epoch170)]
    return "VERIFIED_INPUTS_FOR_ADMISSION.json";
    #[cfg(not(any(publication_epoch146, publication_epoch170)))]
    "VERIFIED_INPUTS_FOR_ADMISSION.json"
}

pub(super) fn quote(provider_: &Bound) -> Result<Value> {
    let complete = provider(provider_)?;
    let booking = &complete[ALLOCATION];
    ensure!(
        booking["charged"] == true
            && booking["memory_max"] == MEMORY
            && booking["cpu_micros_per_second"] == CPU
            && booking["additional_ram"] == additional_ram()
            && booking["additional_home"] == META,
        "publication allocation is closed or missing"
    );
    let (free, ram) = actual()?;
    let (floor, booked) = home_budget(&complete)?;
    let avail = free.min(num(&complete, "available_home")?);
    let available_ram = ram.min(num(&complete, "available_ram")?);
    let need_ram = num(&complete, "required_ram")?;
    #[cfg(any(publication_epoch146, publication_epoch170))]
    let (need_ram, booked) = {
        let geometry = &complete[HOME_GEOMETRY];
        let observed = num(geometry, "complete_cpu_micros")?;
        let shared = num(geometry, "shared_memory_allowance_bytes")?;
        ensure!(
            (CPU..=64_000_000).contains(&observed) && shared == (3008 << 20),
            "invalid independent publication resource envelope"
        );
        (
            need_ram
                .checked_add(shared)
                .context("publication RAM overflow")?,
            booked,
        )
    };
    Ok(
        json!({"schema":format!("horizon-{EPOCH}-native-publication-quote-v1"),"provider":provider_,"whole_roster":complete,
        "fits":booked && avail>=floor && available_ram>=need_ram,
        "home_available":avail,"minimum_free_bytes":floor,"home_margin":i128::from(avail)-i128::from(floor),
        "ram_available":available_ram,"required_ram":need_ram,"ram_margin":i128::from(available_ram)-i128::from(need_ram),
        "resource_credit_bytes":0,"additional_ram":additional_ram(),"additional_home":META,"boot":boot()?}),
    )
}

#[cfg(not(any(
    publication_epoch167_resume,
    publication_epoch172,
    publication_epoch146,
    publication_epoch170
)))]
fn home_budget(complete: &Value) -> Result<(u64, bool)> {
    let floor = num(complete, "required_home")?
        .max(num(complete, "guard_floor")?)
        .max(u64::try_from(
            i128::from(num(complete, "available_home")?)
                - i128::from(signed(complete, "home_margin")?),
        )?);
    Ok((floor, complete["fits"] == true))
}

#[cfg(any(
    publication_epoch167_resume,
    publication_epoch172,
    publication_epoch146,
    publication_epoch170
))]
fn home_budget(complete: &Value) -> Result<(u64, bool)> {
    let evidence = &complete[HOME_GEOMETRY];
    let model = &evidence["physical"];
    let charged = num(evidence, "charged_metadata_bytes")?;
    let required = num(model, "required")?;
    let observed = model["writes"][UNIT].as_u64().unwrap_or(0);
    let ram_ok = signed(complete, "ram_margin")? >= 0;
    let legacy_disk_ok = signed(complete, "home_margin")? >= 0;
    ensure!(
        evidence["schema"] == format!("horizon-{EPOCH}-retained-physical-home-v1")
            && ["package", "fleet", "writer"]
                .into_iter()
                .all(|field| evidence[field] == complete[field])
            && complete["fits"] == (legacy_disk_ok && ram_ok)
            && required >= num(model, "live_floor")?
            && num(model, "live_floor")? > 0
            && [0, META].contains(&charged)
            && observed == charged,
        "unbound staged publication HOME geometry"
    );
    let floor = required
        .checked_add(META - charged)
        .context("staged publication HOME overflow")?;
    ensure!(
        num(evidence, "minimum_free_bytes")? == floor,
        "staged publication metadata omitted from the physical floor"
    );
    Ok((floor, ram_ok))
}

#[cfg(publication_epoch167_resume)]
const HOME_GEOMETRY: &str = "publication167_resume_geometry";
#[cfg(publication_epoch172)]
const HOME_GEOMETRY: &str = "publication172_geometry";

#[cfg(publication_epoch146)]
const HOME_GEOMETRY: &str = "publication146_geometry";
#[cfg(publication_epoch170)]
const HOME_GEOMETRY: &str = "publication170_geometry";

fn additional_ram() -> u64 {
    if cfg!(any(publication_epoch146, publication_epoch170)) {
        MEMORY
    } else {
        0
    }
}

#[cfg(any(publication_epoch146, publication_epoch170))]
fn apply(mut q: Value, operator: &Bound, owner: Value) -> Result<Value> {
    ensure!(
        q.get(ALLOCATION).is_none()
            && q["resource_credit_bytes"] == 0
            && q["preparation_only"] == false
            && q["fits"] == (signed(&q, "home_margin")? >= 0 && signed(&q, "ram_margin")? >= 0),
        "duplicate or foreign independent epoch {EPOCH} funding"
    );
    let charged = owner["phase"] != "closed";
    let (ram, home, cpu) = if charged {
        (MEMORY, META, CPU)
    } else {
        (0, 0, 0)
    };
    for (required, margin, contribution) in [
        ("required_home", "home_margin", home),
        ("required_ram", "ram_margin", ram),
    ] {
        q[required] = json!(
            num(&q, required)?
                .checked_add(contribution)
                .context("resource overflow")?
        );
        q[margin] = json!(
            signed(&q, margin)?
                .checked_sub(contribution as i64)
                .context("resource underflow")?
        );
    }
    q["guard_floor"] = json!(
        num(&q, "guard_floor")?
            .checked_add(home)
            .context("floor overflow")?
    );
    q["fits"] = json!(signed(&q, "home_margin")? >= 0 && signed(&q, "ram_margin")? >= 0);
    q[ALLOCATION] = json!({"operator":operator,"epoch":EPOCH,"unit":UNIT,"owner":owner,
        "memory_max":MEMORY,"cpu_micros_per_second":CPU,"swap_max":0,"metadata_bytes":META,
        "additional_ram":ram,"additional_cpu":cpu,"additional_home":home,"archive_scratch_bytes":0,
        "charged":charged,"replay_lane":false,"resource_credit_bytes":0,
        "canonical_writes_authorized_by_account":false});
    Ok(q)
}

#[cfg(all(test, not(any(publication_epoch146, publication_epoch170))))]
mod tests {
    use super::*;

    #[cfg(any(publication_epoch167_resume, publication_epoch172))]
    #[test]
    fn retained_quote_counts_metadata_once_and_preserves_other_obligations() {
        let mut quote = json!({
            "fits":false, "home_margin":-100, "ram_margin":1,
            "package":{"sha256":"price"}, "writer":{"sha256":"writer"}, "fleet":{"sha256":"fleet"},
            (HOME_GEOMETRY):{
                "schema":format!("horizon-{EPOCH}-retained-physical-home-v1"),
                "package":{"sha256":"price"}, "writer":{"sha256":"writer"}, "fleet":{"sha256":"fleet"},
                "physical":{"required":1000, "live_floor":900, "writes":{}},
                "charged_metadata_bytes":0, "minimum_free_bytes":1000+META
            }
        });
        assert_eq!(home_budget(&quote).unwrap(), (1000 + META, true));
        quote["ram_margin"] = json!(-1);
        assert_eq!(home_budget(&quote).unwrap(), (1000 + META, false));
        quote["ram_margin"] = json!(1);
        let geometry = &mut quote[HOME_GEOMETRY];
        geometry["physical"]["writes"][UNIT] = json!(META);
        geometry["physical"]["required"] = json!(1000 + META);
        geometry["charged_metadata_bytes"] = json!(META);
        assert_eq!(home_budget(&quote).unwrap(), (1000 + META, true));
        quote[HOME_GEOMETRY]["minimum_free_bytes"] = json!(1000);
        assert!(home_budget(&quote).is_err());
        quote[HOME_GEOMETRY]["minimum_free_bytes"] = json!(1000 + META);
        quote[HOME_GEOMETRY]["writer"]["sha256"] = json!("foreign");
        assert!(home_budget(&quote).is_err());
    }

    pub fn roster() -> Value {
        let mut q = json!({"resource_credit_bytes":0,"epoch157_lanej_rotation":{"sublease":{"ram_bytes":0,"cpu_micros_per_second":0}},
            "epoch167_private_assembly":{"phase":"booked","booking":{"sha256":ASSEMBLY},"additional_compute_cpu":0,"additional_compute_ram":0,"output_cap":137506062336u64},
            "closed_167_suballocations":{"retained_producer_ram":42u64<<30,"retained_cpu_micros_per_second":3000000,"native_drain":{"sha256":DRAIN},
            "guard_ram_separate":1u64<<30,"additional_ram":0,"additional_home":0,"unassigned":{"ram_bytes":31272730624u64,"cpu_micros_per_second":250000}}});
        for (n, id, m, c) in SHARES {
            q["closed_167_suballocations"][n] = json!({"ram_bytes":m,"cpu_micros_per_second":c});
            q["closed_167_suballocations"]["phases"][n] = json!({"phase":"terminal","invocation":id,"manager_message":"7ad2d189f7e94e70a38c781354912448","cursor":"fixture"});
        }
        #[cfg(publication_epoch167)]
        {
            q["epoch167_private_assembly"] =
                json!({"phase":"closed","terminal":{"sha256":ASSEMBLY},"additional_home":0});
            q["publication168_allocation"] = json!({
                "charged":false,"owner":{"phase":"closed","closure":{"sha256":OLD_CLOSURE_SHA}},
                "additional_home":0,"resource_credit_bytes":0
            });
            q["private_verification167"] = json!({
                "phase":"closed","accepted":{"sha256":SCAN_ACCEPTED},"for_exact_admitter":false,
                "reserved_scan_ram":0,"reserved_scan_cpu_micros":0,"receiver_ram":0
            });
            q["post_assembly_167_ram_return"] = json!({
                "publisher_slot":MEMORY,"scanner_slot":2u64<<30,
                "publication_preparation":{"sha256":STATIC},"newly_freed_physical_ram":0
            });
            q["closed_167_suballocations"]["remaining_producer_ram"] = json!(10u64 << 30);
            q["closed_167_suballocations"]["unassigned"] =
                json!({"ram_bytes":10u64<<30,"cpu_micros_per_second":1_250_000});
            q["epoch143_protected_runway_required_home"] = json!(5u64 << 40);
        }
        #[cfg(publication_epoch172)]
        {
            q["epoch167_private_assembly"] =
                json!({"phase":"closed","terminal":{"sha256":ASSEMBLY},"additional_home":0});
            q["publication167_allocation"] = json!({"charged":false,"epoch":167,
                "owner":{"phase":"closed","closure":fixed(Path::new(RT).join(OLD_CLOSURE),OLD_CLOSURE_SHA)},
                "unit":"horizon-retained-publish-167-20261129-v1.service","operator":{"sha256":OLD_SEAL},
                "memory_max":MEMORY,"cpu_micros_per_second":CPU,"additional_home":0,"additional_ram":0,"resource_credit_bytes":0});
            q["post_assembly_167_ram_return"] = json!({"publisher_slot":MEMORY});
            q["original_172_accounting"] =
                json!({"phase":"committed","invocation_id":"0e17b745938546608b0bdc52815151d0"});
            q["closed_167_suballocations"]["remaining_producer_ram"] = json!(10u64 << 30);
            q["closed_167_suballocations"]["unassigned"] =
                json!({"ram_bytes":10u64<<30,"cpu_micros_per_second":1_250_000});
            q["epoch143_protected_runway_required_home"] = json!(5u64 << 40);
        }
        q
    }
    #[cfg(publication_epoch172)]
    #[test]
    fn requires_previous_native_publisher_release() {
        let q = roster();
        assert_eq!(funded(&q).unwrap().0, 2u64 << 30);
        for (key, replacement) in [
            (
                "/publication167_allocation/owner/phase",
                json!("awaiting_verified_receipt"),
            ),
            ("/publication167_allocation/charged", json!(true)),
            (
                "/publication167_allocation/owner/closure/sha256",
                json!(DRAIN),
            ),
            ("/original_172_accounting/phase", json!("running")),
        ] {
            let mut changed = q.clone();
            *changed.pointer_mut(key).unwrap() = replacement;
            assert!(funded(&changed).is_err(), "wrong ownership {key}");
        }
    }
    #[test]
    fn keep_the_full_charge_through_start_failure_and_receipt_handoff() {
        let mut q = roster();
        q["fits"] = json!(true);
        q["required_home"] = json!(5u64 << 40);
        q["guard_floor"] = json!(4u64 << 40);
        q["home_margin"] = json!(2u64 << 30);
        q["required_ram"] = json!(700u64 << 30);
        let seal = fixed("/fixture", DRAIN);
        for phase in [
            "reserved",
            "transition",
            "starting",
            "running",
            "failed_drained",
            "awaiting_verified_receipt",
            "closed",
        ] {
            let w = apply(q.clone(), &seal, json!({"phase":phase})).unwrap();
            assert_eq!(w["required_ram"], q["required_ram"]);
            let charged = phase != "closed";
            assert_eq!(w[ALLOCATION]["charged"], charged);
            assert_eq!(
                w["required_home"],
                (5u64 << 40) + if charged { META } else { 0 }
            );
            assert_eq!(
                w["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"],
                if charged {
                    if EPOCH == 168 { 0 } else { 1_000_000 }
                } else {
                    q["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"]
                        .as_u64()
                        .unwrap()
                }
            );
            assert_eq!(
                w["epoch167_private_assembly"],
                q["epoch167_private_assembly"]
            );
            assert!(apply(w, &seal, json!({"phase":phase})).is_err());
        }
    }

    #[cfg(not(any(
        publication_epoch167,
        publication_epoch172,
        publication_epoch146,
        publication_epoch170
    )))]
    #[test]
    fn shares_while_167_runs() {
        let q = roster();
        let (m, c, _) = funded(&q).unwrap();
        assert_eq!((m, c), (22682796032, 0));
    }
    #[cfg(publication_epoch167)]
    #[test]
    fn publication_uses_only_the_retained_publisher_slice() {
        let q = roster();
        let (ram, cpu, _) = funded(&q).unwrap();
        assert_eq!((ram, cpu), (2u64 << 30, 1_000_000));
        for (key, replacement) in [
            ("/publication168_allocation/owner/phase", json!("running")),
            ("/private_verification167/phase", json!("active")),
            ("/private_verification167/receiver_ram", json!(64u64 << 20)),
            ("/post_assembly_167_ram_return/publisher_slot", json!(0)),
            (
                "/closed_167_suballocations/unassigned/ram_bytes",
                json!(MEMORY - 1),
            ),
            (
                "/closed_167_suballocations/unassigned/cpu_micros_per_second",
                json!(0),
            ),
        ] {
            let mut wrong = q.clone();
            *wrong.pointer_mut(key).unwrap() = replacement;
            assert!(funded(&wrong).is_err(), "accepted occupied slice {key}");
        }
    }
    #[test]
    fn terminal_and_competing_bookings() {
        let q = roster();
        for name in [SHARES[0].0, SHARES[1].0, SHARES[2].0] {
            let mut v = q.clone();
            v["closed_167_suballocations"]["phases"][name]["phase"] = json!("active");
            assert!(funded(&v).is_err());
        }
        let mut v = q.clone();
        v["epoch157_lanej_rotation"]["sublease"]["cpu_micros_per_second"] = json!(250000);
        assert!(funded(&v).is_err());
        let mut v = q;
        v["epoch167_private_assembly"] =
            json!({"phase":"closed","terminal":{"sha256":ASSEMBLY},"additional_home":0});
        v["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"] = json!(1250000);
        assert_eq!(funded(&v).unwrap().1, 1000000);
    }
}

#[cfg(all(test, any(publication_epoch146, publication_epoch170)))]
mod independent_tests {
    use super::*;

    #[test]
    fn publisher_debits_independent_resources_until_clean_close() -> Result<()> {
        let operator = fixed("/tmp/unused-seal", "unused-fixture");
        let roster = json!({
            "required_home": 1000, "home_margin": 4 * META, "guard_floor": 2000,
            "required_ram": 3000, "ram_margin": 2 * MEMORY,
            "resource_credit_bytes": 0, "preparation_only": false, "fits": true,
            "publication172_allocation": {"charged": true, "metadata_bytes": META},
            "closed_167_suballocations": {"unassigned": {"ram_bytes": 0, "cpu_micros_per_second": 0}},
            "current_private170_mixed_assembly": {"phase": "running", "remaining_home_bytes": 100}
        });
        for phase in [
            "reserved",
            "transition",
            "starting",
            "running",
            "failed_drained",
            "awaiting_verified_receipt",
            "closed",
        ] {
            let charged = phase != "closed";
            let result = apply(roster.clone(), &operator, json!({"phase":phase}))?;
            assert_eq!(result[ALLOCATION]["charged"], charged);
            assert_eq!(
                result[ALLOCATION]["additional_cpu"],
                if charged { CPU } else { 0 }
            );
            assert_eq!(
                num(&result, "required_home")?,
                1000 + if charged { META } else { 0 }
            );
            assert_eq!(
                num(&result, "required_ram")?,
                3000 + if charged { MEMORY } else { 0 }
            );
            for peer in [
                "publication172_allocation",
                "closed_167_suballocations",
                "current_private170_mixed_assembly",
            ] {
                assert_eq!(result[peer], roster[peer]);
            }
            assert!(apply(result, &operator, json!({"phase":phase})).is_err());
        }
        Ok(())
    }

    #[test]
    fn home_quote_charges_metadata_once_and_keeps_other_obligations() -> Result<()> {
        let mut roster = json!({"package":"p","fleet":"f","writer":"w","fits":true,
            "home_margin":2000,"ram_margin":100,
            HOME_GEOMETRY: {"schema":format!("horizon-{EPOCH}-retained-physical-home-v1"),
                "package":"p","fleet":"f","writer":"w","charged_metadata_bytes":0,
                "physical":{"required":3000,"live_floor":1000,"writes":{}},
                "minimum_free_bytes":3000 + META}});
        assert_eq!(home_budget(&roster)?, (3000 + META, true));
        let model = &mut roster[HOME_GEOMETRY];
        model["charged_metadata_bytes"] = json!(META);
        model["physical"]["writes"][UNIT] = json!(META);
        model["physical"]["required"] = json!(3000 + META);
        assert_eq!(home_budget(&roster)?, (3000 + META, true));
        roster[HOME_GEOMETRY]["writer"] = json!("foreign");
        assert!(home_budget(&roster).is_err());
        Ok(())
    }
}
