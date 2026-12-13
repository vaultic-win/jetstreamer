//! Native admission for the exact adjacent, private epoch 229 replay interval.
use super::*;

pub(super) const FLAG: &str = "--retained229-99001853-v5-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-229-99001853-retained-disk-v5.service";
pub(super) const GUARD: &str = "horizon-229-99001853-retained-disk-protective-v5";
pub(super) const TERMINAL: &str = "epoch229-99001853-retained-disk-terminal-v5.service";
pub(super) const MONITOR: &str = "monitor-hourly229-99001853-retained-v5-disk-terminal";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5";
pub(super) const KIND: &str = "epoch229-private-99001853-postincident-disk-window";
pub(super) const FIRST: u64 = 98_978_469;
pub(super) const LAST: u64 = 99_001_853;
pub(super) const CPUS: &str = "0-5";
pub(super) const ALL_CPUS: &str = "0-7";
pub(super) const EXCLUSIVE: &str = "0-7,64-71";
pub(super) const RAM: u64 = 192 << 30;
pub(super) const TREE: u64 = 384 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch229-99001853-retained-disk-roster-v5";
pub(super) const PREFLIGHT_SCHEMA: &str =
    "foundation-epoch229-99001853-retained-disk-preflight-v5";
pub(super) const PROFILE_SHA: &str =
    "19c7f6f5d6b8cab3aecf8ec1f3e3910b1d0789d9addd7fbabdb41d5afcae86c1";
pub(super) const PREFLIGHT_SHA: &str =
    "4e8dc9038c1e041eb8747d8d68f5a86b9ad956069ac736a76e7c7ce6b330aff4";

pub(super) const NODE_SHA: &str =
    "62ab70dd94d3936426185900690eaf8667692a441fb6b76b6994b69119be33c7";
pub(super) const WORKER_SHA: &str =
    "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017";
fn policy(p: &Value) -> Result<()> {
    ensure!(
        p["node"]["sha256"] == NODE_SHA
            && p["worker"]["sha256"] == WORKER_SHA
            && p["semantic_worker_changes"] == true
            && p["diagnostic_only"] == false
            && p["expected_old_failure_is_success"] == false
            && p["runtime_maximum_seconds"] == 14400
            && p["properties"]["RuntimeMaxSec"] == "14400"
            && p["environment"]["JETSTREAMER_HISTORICAL_TRACE"] == "1"
            && p["environment"]["JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE"] == "1"
            && p["environment"]["JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION"]
                == format!("{VISIBLE}/ledger/historical-worker")
            && p["trace_directory"]
                == "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v5"
            && p["trace_backing"] == format!("{ROOT}/trace")
            && p["trace_bytes_included_in_whole_tree"] == true,
        "causal epoch 229 policy or repaired executables changed"
    );
    Ok(())
}


pub(super) const VISIBLE: &str = retained229_99001853::ROOT;
const TRACE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v5";
const PARENT: &str =
    "/var/lib/jetstreamer/horizon229-99001853-parent-rehearsal-dec13-v5/verified-drain.json";
const PARENT_SHA: &str = "72fe87e62f71f024260a3975f8c1a6c4b2a484ff7b8848cd58563751671aa2d9";
const PRIOR_SHA: &str = "a3c09166343b16e7abda188720b8fc2d3c86f8c21be56c20526fa6200baacde8";
const PARENT_IID: &str = "4c57f55841d04f699c640c781c5849d8";
const GUARD_IID: &str = "7e5f5941ede04508a87fcbc0c8628e1b";

fn production_layout(p:&Value, previous:&Value)->Result<()> {
    policy(p)?;
    let mut env=previous["environment"].clone();
    env["JETSTREAMER_EPOCH229_BANK_TRACE_DIR"]=json!(TRACE);
    ensure!(p["unit"]==UNIT && p["compiled_run_root"]==VISIBLE && p["run_root"]==ROOT
        && p["state_root"]==STATE && p["guard_unit"]==GUARD && p["terminal_unit"]==TERMINAL
        && p["argv"]==previous["argv"] && p["environment"]==env
        && p["archive"]==format!("{ROOT}/output/epoch-229-slots-98978469-99001853.jet")
        && p["guard_alias_required"]==true && p["identity_translation_allowed"]==false
        && p["parent_rehearsal"]==json!(Bound::new(PARENT,PARENT_SHA))
        && p["previous_verified_drain"]["sha256"]==PRIOR_SHA
        && p["previous_runtime"]["sha256"]==retained229_99001853::PROFILE_SHA,
        "V5 physical root, compiled argv, environment or guard changed");
    for key in ["readonly_bindings","node","worker","guard","bootstrap_custody","strict_overlap_required",
        "retained_checkpoints","causal_repairs_preserved","required_signed_repair_count","signed_registry_sha256",
        "disk_bytes_whole_tree","placement_home_bytes","runtime_maximum_seconds","total_candidate_hard_memory_bytes",
        "cpu_selection","exclusive_cpus","properties","publication_authorized","production_admitted","replay_admitted"] {
        ensure!(!p[key].is_null() && p[key]==previous[key],"retained V5 profile differs at {key}");
    }
    Ok(())
}

fn rejected_parent(d:&Value,p:&Value)->Result<()> {
    ensure!(d["schema"]=="foundation-229-parent-rehearsal-verified-drain-v5"
        && d["prior"]==p["previous_verified_drain"] && d["prior"]["sha256"]==PRIOR_SHA
        && d["actor_hashes"]==p["actor_hashes"] && d["owner"]["InvocationID"]==PARENT_IID
        && d["terminal"]["InvocationID"]==PARENT_IID && d["terminal"]["ExecMainStatus"]=="2"
        && d["guard_invocation"]==GUARD_IID && d["guard_count"]==1
        && d["producer_drained"]==true && d["guard_drained"]==true
        && d["parent_rejection_verified"]==true && d["worker_started"]==false
        && d["initialize_sent"]==false && d["protocol_frames"]==0 && d["production_authorized"]==false
        && d["publication_authorized"]==false && d["replay_admitted"]==false
        && d["rejection"]["exit_status"]==2 && d["rejection"]["stdout_bytes"]==0
        && d["rejection"]["argument"]=="--postincident-229-rejected-argv"
        && d["rejection"]["parent_sha256"]==NODE_SHA
        && d["rejection"]["stderr_sha256"]=="29fb206f3082c1f5eb6a867cc212c34e2a07dc5c727e54f80d5f642933eed4e8"
        && !text(d,"pid1_success_cursor")?.is_empty() && !text(d,"guard_success_cursor")?.is_empty(),
        "V5 parent rejection changed");
    Ok(())
}

pub(super) fn preflight()->Result<Bound> {
    // Replay the original cold-Bank, executable, signed-source, readback,
    // raw-cursor and closed predecessor checks before checking the new view.
    let prior=retained229_99001853::preflight()?;
    let reference=focused::POSTINCIDENT_99001853_DISK_229.profile();
    let profile=reference.sealed()?;
    let old=focused::RETAINED_99001853_DISK_229.profile();
    ensure!(profile["previous_runtime"]==json!(old), "V5 predecessor profile");
    let previous=old.sealed()?;
    production_layout(&profile,&previous)?;
    let check=Bound::new(Path::new(STATE).join("preflight.json"),PREFLIGHT_SHA);
    let proof=check.sealed()?;
    let d=Bound::new(PARENT,PARENT_SHA).sealed()?;
    rejected_parent(&d,&profile)?;
    let old_drain=binding(&d["prior"])?.sealed()?;
    let closure=binding(&d["closure_ref"])?.sealed()?;
    let ready=binding(&d["ready"])?.sealed()?;
    let attempt=binding(&d["attempt"])?.sealed()?;
    let token=binding(&d["release"])?.sealed()?;
    let alias=binding(&token["alias"])?.sealed()?;
    ensure!(proof["schema"]==PREFLIGHT_SCHEMA && proof["profile"]==json!(reference)
        && proof["previous_preflight"]==json!(prior) && proof["parent_rehearsal"]==profile["parent_rehearsal"]
        && proof["rehearsal_ready"]==d["ready"] && proof["rehearsal_attempt"]==d["attempt"]
        && proof["rehearsal_guard"]==d["release"] && proof["rehearsal_closure"]==d["closure_ref"]
        && proof["rejection"]==d["rejection"] && proof["production_admitted"]==false
        && proof["publication_authorized"]==false && proof["replay_admitted"]==false
        && d["closure"]==closure && closure["held_terminal"]==d["terminal"]
        && old_drain["producer_drained"]==true && old_drain["guard_drained"]==true
        && old_drain["fixture_drained"]==true && old_drain["guards"].as_array().is_some_and(|a|a.len()==2)
        && token["ready"]==ready && token["sample"]["sha256"]==d["initial_sample"]["sha256"]
        && alias["invocation"]==GUARD_IID && alias["view"]["root"]["root"]==ROOT
        && alias["view"]["root"]["target"]==VISIBLE && ready["invocation"]==PARENT_IID
        && ready["private_network"]==true && ready["dropped"]==true
        && ready["view"]["files"].as_array().is_some_and(|a|a.len()==6)
        && ready["view"]["root"]["root"]==ROOT && ready["view"]["root"]["target"]==VISIBLE
        && ready["view"]["trace"]["target"]==TRACE && ready["view"]["trace"]["root"]==format!("{ROOT}/trace")
        && attempt["invocation"]==PARENT_IID && attempt["node"]==profile["node"]
        && attempt["release"]==d["release"] && attempt["pid"]==ready["pid"]
        && attempt["ticks"]==ready["ticks"] && attempt["scope_sha256"]==d["scope"]["sha256"]
        && attempt["argv"]==json!([profile["node"]["path"],"--postincident-229-rejected-argv"])
        && num(&attempt,"recorded_usec")?<num(&attempt,"deadline_usec")?,
        "V4/V5 post-incident provenance or closure changed");
    for file in ["actor.py","contract.py","lifecycle.py","history.py","mount_namespace.py","operator_io.py"] {
        let pin=Bound::new(Path::new(STATE).join(file),text(&d["actor_hashes"],file)?);
        pin.artifact()?;
    }
    Ok(check)
}

fn member(key:&str)->Result<(Bound, Value)> {
    let path=Path::new(STATE).join(key);
    let pin=Bound::new(&path,hash(&path)?);
    let value=pin.sealed()?;
    Ok((pin,value))
}

fn alias_view(a:&Value,identity:&Value)->Result<()> {
    let root=&a["view"]["root"];
    let flags=root["flags"].as_array().context("V5 alias flags")?;
    ensure!(a["view"]["host_identity"]==*identity && root["target"]==VISIBLE && root["root"]==ROOT
        && root["filesystem"]=="ext4" && flags.contains(&json!("ro")) && !flags.contains(&json!("rw"))
        && a["unit"]==format!("{GUARD}.service"), "guard alias changed");
    Ok(())
}

pub(super) fn guard_command(sample:&Value, plan:&Bound, guard:&Bound)->Result<String> {
    let (scope,s)=member("scope.json")?;
    let invocation=text(sample,"guard_invocation_id")?;
    ensure!(hex(invocation,32),"invalid private guard IID");
    let (_,a)=member(&format!("guard-alias/{invocation}.json"))?;
    alias_view(&a,&s["host_identity"])?;
    let meta=fs::metadata(ROOT)?;
    ensure!(a["invocation"]==invocation && a["scope_sha256"]==scope.sha256
        && s["phase"]=="production" && s["host_identity"]==json!({"inode":meta.ino(),"device":meta.dev()})
        && s["profile"]["guard"]==json!(guard) && guard.sha256=="12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
        && s["runtime_profile"]==json!(focused::POSTINCIDENT_99001853_DISK_229.profile())
        && plan.path==Path::new(STATE).join("guard-plan.json") && a["plan"]==json!(plan)
        && plan.sealed()?["worker_root"]==VISIBLE, "V5 guard invocation, alias or binary differs");
    Ok(format!("{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {STATE}/actor.py guard {} {} ; ignore_errors=no",
               scope.sha256,plan.sha256))
}

pub(super) fn live_startup(launch:&Value,startup:&Value,p:&Value,iid:&str,pid:u64,ns:u64)->Result<()> {
    let (scope,s)=member("scope.json")?;
    let (ready_ref,ready)=member("ready-attested.json")?;
    let (token_ref,token)=member("guard-admission.json")?;
    let (attempt_ref,attempt)=member("attempt-attested.json")?;
    let alias=binding(&token["alias"])?.sealed()?;
    let sample=binding(&token["sample"])?.sealed()?;
    let cold=binding(&s["admission"])?.sealed()?;
    let root=fs::metadata(ROOT)?;
    let visible=fs::metadata(format!("/proc/{pid}/root{VISIBLE}"))?;
    let trace=fs::metadata(format!("{ROOT}/trace"))?;
    let projected=fs::metadata(format!("/proc/{pid}/root{TRACE}"))?;
    alias_view(&alias,&s["host_identity"])?;
    ensure!(root.is_dir() && root.dev()==fs::metadata(FILESYSTEM)?.dev()
        && (root.dev(),root.ino())==(visible.dev(),visible.ino())
        && (root.dev(),root.ino())!=(fs::metadata(VISIBLE)?.dev(),fs::metadata(VISIBLE)?.ino())
        && (trace.dev(),trace.ino())==(projected.dev(),projected.ino())
        && s["host_identity"]==json!({"device":root.dev(),"inode":root.ino()})
        && launch["runner_plan"]==json!(scope) && startup["scope"]==json!(scope)
        && startup["ready"]==json!(ready_ref) && startup["guard_admission"]==json!(token_ref)
        && startup["attempt"]==json!(attempt_ref) && startup["cold_admission"]==s["admission"]
        && cold["phase"]=="production" && cold["admitted"]==true && cold["replay_admitted"]==true
        && cold["runtime_profile"]==launch["profile"] && cold["parent_rehearsal"]==p["parent_rehearsal"]
        && cold["fit"]==s["fit"] && cold["argv"]==p["argv"] && cold["inputs"]==p["readonly_bindings"]
        && s["phase"]=="production" && s["runtime_profile"]==launch["profile"] && s["argv"]==p["argv"]
        && s["release"]==launch["release"] && s["actor_hashes"]==p["actor_hashes"]
        && s["profile"]["environment"]==p["environment"] && s["profile"]["argv"]==p["argv"]
        && ready["scope_sha256"]==scope.sha256 && ready["namespace"]["inode"]==ns
        && ready["invocation"]==iid && ready["pid"]==pid && ready["ticks"]==process_ticks(pid)?
        && ready["private_network"]==false && ready["dropped"]==true
        && ready["view"]["host_identity"]==s["host_identity"] && ready["view"]["trace"]["target"]==TRACE
        && ready["view"]["files"].as_array().is_some_and(|v|v.len()==6)
        && token["ready"]==ready && token["plan"]==launch["guard_plan"] && token["admission"]==s["admission"]
        && token["sample"]["sha256"]==startup["source_sample"]["sha256"]
        && sample["guard_invocation_id"]==alias["invocation"] && sample["producer_invocation_id"]==iid
        && sample["trip_reason"].is_null() && sample["producer_stop_enabled"]==true
        && alias["scope_sha256"]==scope.sha256 && alias["plan"]==launch["guard_plan"]
        && token["timer"]["InvocationID"]==startup["timer"]["InvocationID"]
        && attempt["invocation"]==iid && attempt["scope_sha256"]==scope.sha256 && attempt["node"]==p["node"]
        && attempt["release"]==json!(token_ref) && attempt["argv"]==p["argv"] && attempt["namespace"]==ready["namespace"]
        && attempt["pid"]==pid && attempt["ticks"]==ready["ticks"]
        && num(&attempt,"recorded_usec")?<num(&attempt,"deadline_usec")?,
        "V5 cold admission, private alias, post-drop attempt or monitor token changed");
    Ok(())
}

#[cfg(test)]
mod alias_tests {
    use super::*;
    #[test]
    fn private_guard_alias_must_be_read_only_and_point_to_new_backing() {
        let ident=json!({"device":66305,"inode":456});
        let good=json!({"unit":format!("{GUARD}.service"),"view":{"host_identity":ident,"root":{
            "target":VISIBLE,"root":ROOT,"filesystem":"ext4","flags":["ro","nosuid"]}}});
        alias_view(&good,&ident).unwrap();
        for (k,v) in [("root",json!(VISIBLE)),("target",json!(ROOT)),("filesystem",json!("tmpfs")),
                      ("flags",json!(["rw"])),("flags",json!(["rw","ro"]))] {
            let mut wrong=good.clone();
            wrong["view"]["root"][k]=v;
            assert!(alias_view(&wrong,&ident).is_err());
        }
        assert!(alias_view(&good,&json!({})).is_err());
    }
}
pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let backing = fs::metadata(Path::new(ROOT).join("trace"))?;
    let visible = fs::metadata(format!(
        "/proc/{pid}/root/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v5"
    ))?;
    ensure!(
        backing.is_dir()
            && visible.is_dir()
            && backing.dev() == fs::metadata(FILESYSTEM)?.dev()
            && (backing.dev(), backing.ino()) == (visible.dev(), visible.ino()),
        "causal trace escaped guarded whole tree"
    );
    disk230::live_ext4(
        n,
        &focused::POSTINCIDENT_99001853_DISK_229,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_causal_policy_rejects_stock_worker_failure_shortcut_and_unaccounted_trace() {
        let p = json!({"node":{"sha256":NODE_SHA},"worker":{"sha256":WORKER_SHA},
            "semantic_worker_changes":true,"diagnostic_only":false,"expected_old_failure_is_success":false,
            "runtime_maximum_seconds":14400,"properties":{"RuntimeMaxSec":"14400"},
            "environment":{"JETSTREAMER_HISTORICAL_TRACE":"1","JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE":"1",
            "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION":format!("{VISIBLE}/ledger/historical-worker")},
            "trace_directory":"/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-evidence-v5",
            "trace_backing":format!("{ROOT}/trace"),"trace_bytes_included_in_whole_tree":true});
        policy(&p).unwrap();
        for (key, value) in [
            (
                "worker",
                json!({"sha256":"f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c"}),
            ),
            ("expected_old_failure_is_success", json!(true)),
            ("semantic_worker_changes", json!(false)),
            ("trace_backing", json!("/unaccounted")),
            ("trace_bytes_included_in_whole_tree", json!(false)),
            ("runtime_maximum_seconds", json!(1800)),
            ("environment", json!({})),
        ] {
            let mut bad = p.clone();
            bad[key] = value;
            assert!(policy(&bad).is_err(), "accepted {key}");
        }
    }
    #[test]
    #[ignore = "requires Foundation's sealed epoch 229 Bank and workerless namespace artifacts"]
    fn recorded_229_retained_causal_ext4_fixture_passes_preflight() {
        super::preflight().expect("epoch 229 standalone ext4 preflight");
    }
}
