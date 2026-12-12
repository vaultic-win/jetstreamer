// Shared by the roster and fleet. All input paths come from the pinned
// profile, preflight or another already authenticated document.
use anyhow::{ensure, Context, Result};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{fs, io::Read, os::unix::fs::MetadataExt, path::Path};
include!("verified_prefix.rs");
const STATE:&str="/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1";
const ROOT:&str="/home/ubuntu/.jetstreamer-private/qualification-212-91685157-retained-v1";
const UNIT:&str="horizon-qualify-212-91685157-retained-disk-v1.service";
pub(super) const PREFLIGHT:&str="13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d";

fn load(r:&Value) -> Result<Value>{
    let path=Path::new(r["path"].as_str().context("missing E212 control path")?);
    let mut file=fs::File::open(path)?;
    let a=file.metadata()?;
    ensure!(path.is_absolute() && fs::canonicalize(path)?==path && a.is_file() && a.nlink()==1
          && a.uid()==0 && a.mode()&0o222==0 && (1..=64<<20).contains(&a.len()),
          "unsafe E212 control {}",path.display());
    let mut b=Vec::new();
    (&mut file).take(a.len()+1).read_to_end(&mut b)?;
    let z=fs::symlink_metadata(path)?;
    let id=|m:&fs::Metadata|(m.dev(),m.ino(),m.len(),m.ctime(),m.ctime_nsec(),m.mtime(),m.mtime_nsec());
    ensure!(id(&a)==id(&z) && a.len()==b.len() as u64 &&
        r["sha256"]==format!("{:x}",Sha256::digest(&b)), "E212 control identity changed {}",path.display());
    Ok(serde_json::from_slice(&b)?)
}

fn static_control(name:&str, sha:&str)->Result<Value>{
    load(&json!({"path":format!("{STATE}/{name}"), "sha256":sha}))
}

pub(super) fn preflight()->Result<Value>{
    static_control("preflight.json", PREFLIGHT)
}

fn six_files(f:&Value,p:&Value)->Result<()>{
    let negative=f["fixture_inputs"].as_array().context("E212 six workerless inputs")?;
    let positive=f["positive_inputs"].as_array().context("E212 six EOF inputs")?;
    let held=p["readonly_bindings"].as_array().context("E212 four source files")?;
    ensure!(held.len()==4 && negative.len()==6 && positive.len()==6 &&
      &negative[..4]==held.as_slice() && &positive[..4]==held.as_slice()
      && negative[5]==positive[5] && negative[4]["inode"]!=positive[4]["inode"],
      "E212 six bindings or four predecessor inodes differ");
    for rows in [negative,positive] {
        for(i,name) in ["bootstrap","genesis","slot-to-cid","cid-to-offset-and-size","metadata","worker"].iter().enumerate(){
            ensure!(rows[i]["kind"]==*name && rows[i]["device"]==66305
                && rows[i]["inode"].as_u64().is_some_and(|x|x>0),"changed E212 mount {name}");
        }
        ensure!(rows[4]["destination"]==format!("{ROOT}/metadata/epoch-hashes.txt")
          && rows[4]["sha256"]==p["checkpoint_names"]["sha256"]
          && rows[5]["path"]==p["worker"]["path"] && rows[5]["destination"]==rows[5]["path"]
          && rows[5]["sha256"]==p["worker"]["sha256"] && rows[5]["size"]==8960000
          && rows[5]["uid"]==0 && rows[5]["gid"]==0 && rows[5]["mode"]==0o555,
          "E212 worker or checkpoint alias changed");
    }
    ensure!(negative[4]["path"]==p["checkpoint_names"]["path"]
       && p["argv"][5]==format!("--epoch-hashes={ROOT}/metadata/epoch-hashes.txt"),
       "E212 production metadata inode changed");
    Ok(())
}

fn remounted(remount:&Value,rows:&Value,positive:bool)->Result<()> {
    let inputs=rows.as_array().context("E212 remount inputs")?;
    let after=remount["after"].as_array().context("E212 input remounts")?;
    ensure!(inputs.len()==6 && after.len()==6
        && remount["schema"]=="foundation-212-91685157-private-bind-remount-v1"
        && remount["root_propagation_private"]==true
        && remount["host_mount_namespace"]!=remount["private_mount_namespace"]
        && remount["exec_child"]["target"]==format!("{ROOT}/scratch")
        && remount["exec_child"]["filesystem"]=="ext4"
        && remount["exec_child"]["flags"].as_array().is_some_and(|flags| flags.contains(&json!("rw"))
           && flags.contains(&json!("nodev")) && flags.contains(&json!("nosuid"))
           && !flags.contains(&json!("ro")) && flags.contains(&json!("noexec"))!=positive),
        "E212 private namespace or scratch policy changed");
    for(i,row)in inputs.iter().enumerate(){
        let mounted=&after[i];
        ensure!(mounted["target"]==row["destination"] &&
           mounted["flags"].as_array().is_some_and(|flags|
             ["ro","nosuid","nodev","noexec"].iter().all(|k| flags.contains(&json!(k)))),
           "E212 read-only bind mount changed");
        for field in ["device","inode","size","mtime_ns","ctime_ns","uid","gid","mode"] {
           ensure!(remount["identities"][i][field]==row[field],"E212 bind {i} {field} changed");
        }
    }
    Ok(())
}

fn probe(q:&Value,p:&Value,rows:&Value,parent:&Value,iid:&Value,pid:&Value)->Result<()>{
    let identity=&q["copy"]["identity"];
    ensure!(q["schema"]=="foundation-212-91685157-guarded-worker-copy-exec-v1"
        && q["parent_confirmation"]==parent["confirmation"] && q["source_candidate"]==parent["source"]
        && q["producer_invocation"]==*iid && q["producer_pid"]==*pid && q["child_parent_pid"]==*pid
        && q["child_pid"].as_u64().is_some_and(|n| n>1) && q["child_pid"]!=*pid
        && q["child_start_ticks"].as_u64().is_some_and(|n| n>0)
        && q["child_cgroup"]==format!("0::/system.slice/{}",q["unit"].as_str().context("E212 probe unit")?)
        && q["child_uids"]==json!([1000,1000,1000,1000]) && q["child_uids"]==q["child_gids"]
        && q["child_groups"]==json!([]) && q["child_no_new_privileges"]==1
        && ["CapInh","CapPrm","CapEff","CapBnd","CapAmb"].iter().all(|name| q["child_capabilities"][*name]==0)
        && q["producer_mount_namespace"]==q["child_mount_namespace"]
        && q["worker_execution_route"]==p["worker_execution_route"] && q["source_binding"]==rows[5]
        && q["source_mount_flags"]==json!(["ro","nosuid","nodev","noexec"])
        && q["copy"]["sha256"]==p["worker"]["sha256"]
        && q["copy"]["path"]==format!("{ROOT}/scratch/worker-execution-proof/bound-worker/historical-worker")
        && *identity==q["child_executable_identity"] && identity["size"]==8960000
        && identity["uid"]==1000 && identity["gid"]==1000 && identity["mode"]==0o555
        && identity["device"]==66305 && identity["inode"].as_u64().is_some_and(|v|v>0)
        && identity["inode"]!=rows[5]["inode"] && q["stdin_bytes_sent"]==0
        && q["initialize_request_sent"]==false && q["replay_requested"]==false
        && q["returncode"]==0 && q["stdout_bytes"]==0 && q["stderr_bytes"]==0
        && q["child_reaped"]==true && q["elapsed_seconds"].as_f64().is_some_and(|n|(0.0..=5.).contains(&n))
        && q["publication_authorized"]==false,"E212 worker copy or EOF exit differs");
    Ok(())
}

fn fixtures(f:&Value,p:&Value,parent:&Value)->Result<()>{
    six_files(f,p)?;
    for (phase,key,scope,output,proof,inputs,iid) in [
      ("workerless","exact_disk_namespace_fixture","fixture_scope","qualified_namespace_stdout","negative_remount","fixture_inputs","5039179bae374f70b93f76e81a92332c"),
      ("worker-eof","copied_worker_fixture","copied_worker_scope","copied_worker_stdout","positive_remount","positive_inputs","d23f804118c04623be4fc1f9f89f1d7d")
    ]{
        let d=load(&f[key])?;
        let s=load(&f[scope])?;
        let result=load(&f[output])?;
        let m=load(&f[proof])?;
        let positive=phase=="worker-eof";
        ensure!(d["schema"]=="foundation-212-91685157-namespace-drain-v1"
           && d["phase"]==phase && result["phase"]==phase && d["unit"]==result["unit"]
           && d["unit"]==format!("horizon-qualify-212-91685157-{phase}-joint-dec12-v1.service")
           && d["scope"]==f[scope] && d["stdout"]==f[output] && d["remount_proof"]==f[proof]
           && d["ready"]["privileges_dropped"]==true && result["privileges_dropped"]==true
           && d["producer_drained"]==true && d["guard_drained"]==true && d["scratch_drained"]==true
           && d["replay_admitted"]==false && d["publication_authorized"]==false
           && d["producer"]["InvocationID"]==iid && result["invocation"]==iid && d["ready"]["pid"]==result["pid"]
           && d["guard_invocation"]!=iid && d["pid1_success_cursor"]!=d["guard_pid1_success_cursor"]
           && ["pid1_success_cursor","guard_pid1_success_cursor"].iter().all(|k|d[*k].as_str().is_some_and(|s|s.starts_with("s=")))
           && s["profile"]["file_bindings"]==f[inputs] && s["profile"]["parent"]==*parent
           && s["profile"]["unit"]==d["unit"] && result["parent"]==*parent
           && result["scope"]==d["scope"] && result["protocol_frames_sent"]==0
           && result["replay_started"]==false && result["worker_started"]==positive
           && result["parent_cli_started"]== !positive && result["uid1000_input_opens"]==true
           && result["worker_source_sha256"]==p["worker"]["sha256"]
           && m["scope_sha256"]==f[scope]["sha256"] && m["invocation"]==iid
           && m["exec_child"]==result["scratch_mount"],"E212 {phase} proof or PID1 drain differs");
        remounted(&m,&f[inputs],positive)?;
        if positive {
           let q=&result["worker_exec_proof"];
           probe(q,p,&f[inputs],parent,&result["invocation"],&result["pid"])?;
           ensure!(d["negative"]==f["exact_disk_namespace_fixture"] && q["unit"]==d["unit"]
              && d["retained_worker_copy"]["identity"]==q["copy"]["identity"]
              && q["guard_release"]==d["guard_copy"]["original"] && q["copy_mount"]==m["exec_child"],
              "E212 positive proof lacks the guarded copy or predecessor denial");
        }else{
           ensure!(result["kernel_worker_execve_errno"]=="EACCES" && result["bound_worker_noexec"]==true
              && result["returncode"]==1 && result["exec_trace_sha256"]==d["trace"]["sha256"]
              && d["trace"]==f["denied_exec_trace"],"E212 noexec proof differs");
        }
    }
    Ok(())
}
fn parent_contract(p:&Value,parent:&Value,confirmed:&Value,drained:&Value)->Result<()>{
    ensure!(parent["revision"]=="1a4654620ee1be8a5e1ba1470328d5c0a778e616"
        && parent["confirmation"]==p["parent_confirmation"] && parent["verified_drain"]==p["parent_verified_drain"]
        && parent["node"]==p["recovered_parent"] && parent["node"]["sha256"]==p["node"]["sha256"]
        && parent["node"]["sha256"]=="0ca9d54a664e14f952919204e94f0587d654e557c8cb9ba27af5a3791f486d4c"
        && parent["worker"]==p["worker"] && parent["source"]==p["source"]
        && parent["historical_sha256"]=="b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6"
        && parent["worker"]["sha256"]=="3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"
        && confirmed["schema"]=="foundation-212-91685157-parent-confirmation-v1"
        && confirmed["verified_drain"]==parent["verified_drain"] && confirmed["parent"]==parent["node"]
        && confirmed["copy_pid1_success"]==parent["copy_cursor"] && confirmed["readback_pid1_success"]==parent["readback_cursor"]
        && drained["schema"]=="foundation-212-91685157-parent-verified-drain-v1"
        && drained["parent"]==parent["node"] && drained["source_revision"]==parent["revision"]
        && drained["invocation"]==parent["compiler_invocation"] && drained["pid1_success_cursor"]==parent["compiler_cursor"]
        && drained["cgroup_drained"]==true && drained["mount_drained"]==true && drained["tests_passed"]==true
        && drained["worker"]==p["worker"] && drained["worker_binding"]==parent["worker_binding"]
        && drained["test_transcripts"]==parent["test_transcripts"] && parent["exact"]==22 && parent["ignored"]==6
        && parent["test_transcripts"].as_array().is_some_and(|x| x.len()==22)
        && drained["source_manifest"]==parent["manifest"] && parent["manifest_count"]==3669
        && drained["effective_node_features"]==json!([]) && drained["cargo_artifact_readback"]["all_declared_files_verified"]==true
        && [confirmed,drained].iter().all(|v| v["publication_authorized"]==false && v["replay_admitted"]==false),
        "E212 parent proof, worker or compiler closure changed");
    Ok(())
}

pub(super) fn validate(p:&Value, f:&Value)->Result<()>{
    let profile=static_control("profile.json","489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40")?;
    ensure!(*p==profile && *f==preflight()? && p["unit"]==UNIT && p["run_root"]==ROOT
        && f["profile"]["path"]==format!("{STATE}/profile.json") && f["profile"]["sha256"]=="489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40"
        && f["native_mount_and_cli_preflight_passed"]==true && f["negative_worker_started"]==false
        && f["positive_worker_eof_reaped"]==true && f["protocol_frames_sent"]==0
        && p["production_admitted"]==false && p["publication_authorized"]==false
        && p["normalized_history_accepted"]==false && p["overlap_comparison_required"]==true
        && p["expected_restored_write_cursor"]==92024232604u64 && p["retained_predecessor_write_cursor"]==92000597123u64
        && p["disk_bytes_whole_tree"]==160u64<<30 && p["placement_home_bytes"]==182670327808u64
        && p["properties"]["AllowedCPUs"]=="20-23" && p["guard_cpu"]==24 && p["terminal_cpu"]==25,
        "E212 runtime or preflight not the exact qualified generation");
    let compiled=load(&p["compiled_source"])?;
    let src=load(&p["source"])?;
    let expected:Value=serde_json::from_slice(include_bytes!("../epoch212_91685157_source/source-prospect.json"))?;
    let prospective=load(&p["prospective_inputs"])?;
    let extent=load(&p["extent"])?;
    ensure!(src==expected && src["held_bank"]==p["bootstrap_bank_witness"]
        && src["held_bootstrap"]==p["bootstrap_custody"] && p["checkpoint_obligations"]==src["obligations"]
        && src["headers"]["91685157"]["blockhash"]==p["expected_terminal_blockhash"]
        && src["metadata_freshly_authenticated"]==true && src["new_bounds"]==json!([91677936,91685157])
        && src["source_bounds"]==json!([91635542,91685157])
        && extent["recorded_positions"]==49616 && extent["recorded_poh_blocks"]==43300 && extent["recorded_skips"]==6316
        && extent["source"]==p["source"] && prospective["reservation_issued"]==false
        && compiled["source"]==p["source"] && compiled["worker"]==p["worker"]
        && p["source"]["sha256"]=="b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10"
        && p["compiled_source"]["sha256"]=="478257fb01e818fbb4058968973e5533051829f504a2322f65b23bf7dc1e1e37" && p["extent"]["sha256"]=="71088835e6dad4f7646f546531b0d9de628a443958206c77431161c25388b0b0"
        && p["prospective_inputs"]["sha256"]=="ab5e10a8cab7a047a79ab657ab2de69eb81b257afd168789b017b62e389bf714","E212 source boundaries differ");
    for k in ["argv","checkpoint_names","checkpoint_obligations","environment","guard","metadata_aliases","node",
        "worker","worker_execution_route","verified_overlap","strict_overlap_required","source","exact_disk_namespace_fixture",
        "copied_worker_fixture","parent_verified_drain","parent_confirmation","production_admitted","publication_authorized"]{
        ensure!(prospective[k]==p[k],"E212 prospective {k} changed");
    }
    let parent=&compiled["parent"];
    parent_contract(p,parent,&load(&p["parent_confirmation"])?,&load(&p["parent_verified_drain"])?)?;
    fixtures(f,p,parent)?;
    let r=&p["verified_overlap"];
    verified_91677935_prefix(p,&load(&r["terminal"])?,&load(&r["full_poh"])?,&load(&r["completion"])?,
        &load(&r["drain"])?,&load(&r["prior_strict_overlap"])?)?;
    let bank=load(&p["bootstrap_bank_witness"])?;
    let custody=load(&p["bootstrap_custody"])?;
    let result=&bank["result"];
    ensure!(bank["guard_drained"]==true && bank["producer_drained"]==true && result["replay_entries_processed"]==0
        && result["comparison"]["consensus_match"]==true && result["comparison"]["differing_consensus_fields"]==json!([])
        && result["checkpoint"]==p["checkpoint_obligations"]["91635541"]
        && result["checkpoint"]["next_write_version"]==92024232604u64 && result["reference"]["next_write_version"]==92000597123u64
        && bank["cursor_comparison"]["verified_normalized_history"]==false
        && custody["copy_drained"]==true && custody["whole_file_sha256_verified_by_restore"]==true
        && custody["input"]["sha256"]==p["readonly_bindings"][0]["sha256"]
        && custody["input"]["inode"]==p["readonly_bindings"][0]["inode"],"E212 cold Bank or held bootstrap differs");
    Ok(())
}

pub(super) fn startup(started:&Value,p:&Value,iid:&str,pid:u64,ns:u64)->Result<()>{
    let f=preflight()?;
    let ready=load(&started["verified_ready"])?;
    let m=load(&started["verified_remount"])?;
    let q=load(&started["worker_execution_proof"])?;
    let parent=load(&p["compiled_source"])?;
    for (key,file) in [("verified_ready","startup-ready-attested.json"),("verified_remount","startup-remount-attested.json"),
            ("worker_execution_proof","worker-execution-proof.json")]{
        ensure!(started[key]["path"]==format!("{STATE}/{file}"),"E212 startup evidence path");
    }
    let approval=load(&started["worker_execution_approval"])?;
    ensure!(started["privileges_dropped"]==true && ready["privileges_dropped"]==true
        && ready["producer_invocation_id"]==iid && ready["main_pid"]==pid && ready["mount_namespace_inode"]==ns
        && ready["unit"]==UNIT && ready["worker_started"]==false && ready["remount_proof"]==started["remount_proof"]
        && m["invocation"]==iid && m["pid"]==pid && m["private_mount_namespace"]["inode"]==ns
        && m["scope_sha256"]==ready["runner_plan_sha256"] && q["runner_plan_sha256"]==m["scope_sha256"]
        && q["producer_mount_namespace"]==m["private_mount_namespace"] && q["unit"]==UNIT
        && q["copy_mount"]==m["exec_child"] && q["guard_release"]==started["published_sample"]
        && approval["schema"]=="foundation-212-worker-execution-approval-v1" && approval["unit"]==UNIT
        && approval["approved"]==true && approval["producer_invocation"]==iid
        && approval["runner_plan_sha256"]==m["scope_sha256"] && approval["source_proof"]==started["worker_execution_source"],
        "E212 startup guard or approval changed");
    remounted(&m,&f["fixture_inputs"],true)?;
    probe(&q,p,&f["fixture_inputs"],&parent["parent"],&json!(iid),&json!(pid))?;
    Ok(())
}
