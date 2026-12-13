// Shared by the roster and fleet. All input paths come from the pinned
// profile, preflight or another already authenticated document.
use anyhow::{ensure, Context, Result};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{fs, io::Read, os::unix::fs::MetadataExt, path::Path};

const STATE:&str="/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v2";
const ROOT:&str="/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2";
const UNIT:&str="horizon-qualify-212-91692166-retained-disk-v2.service";
pub(super) const PREFLIGHT:&str="971a7730557cf87e3ef7664c7b515aaeefb84812983d0f84f8d2aff63702a4b1";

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
        && remount["schema"]=="foundation-212-91692166-private-bind-remount-v1"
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
    ensure!(q["schema"]=="foundation-212-91692166-guarded-worker-copy-exec-v1"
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

fn basis()->Result<Value>{Ok(serde_json::from_slice(include_bytes!("basis.json"))?)}
pub(super) fn exact_documents(p:&Value,f:&Value)->Result<()> {
 let b=basis()?;
 ensure!(*p==b["documents"]["profile.json"] && *f==b["documents"]["preflight.json"],"foreign E212 candidate documents");
 ensure!(p["unit"]==UNIT && p["run_root"]==ROOT && p["production_admitted"]==false && p["publication_authorized"]==false
   && f["positive_worker_eof_reaped"]==true && f["negative_worker_started"]==false && f["protocol_frames_sent"]==0
   && p["expected_positions"]==56625 && p["expected_poh_blocks"]==49400
   && p["normalized_history_accepted"]==false && p["overlap_comparison_required"]==true,"E212 candidate or privilege contract");
 Ok(())
}
pub(super) fn validate(p:&Value,f:&Value)->Result<()> {
 exact_documents(p,f)?;
 let b=basis()?;
 for (name,expected) in b["documents"].as_object().context("candidate documents")? {
   ensure!(static_control(name,b["metadata_pins"][name].as_str().context("candidate hash")?)?==*expected,"changed E212 candidate {name}");
 }
 for row in b["retained_documents"].as_array().context("retained E212 evidence")? {
   ensure!(load(&row["reference"])?==row["document"],"changed E212 retained proof");
 }
 six_files(f,p)?;
 remounted(&load(&f["negative_remount"])?,&f["fixture_inputs"],false)?;
 remounted(&load(&f["positive_remount"])?,&f["positive_inputs"],true)?;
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
    let helpers:Value=serde_json::from_str(r#"{"disk_layout": "844e0de64832a271200cd73caa1110f3263625a3375dcadf61f7c72e4f937c1b", "epoch227_split_startup": "c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5", "epoch229_demotion_startup": "6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf", "mount_namespace": "bf3f0e981dbee5b9fbec23dc9b5767e8f0cbcb9ae7163c934c68be754fe595a6", "worker_exec_probe": "22548410597fef75018aa7d3da3f64f393491f79d9346e59e1b2b9bb8aaae3c2"}"#)?;
    ensure!(ready["asset_hashes"]==helpers, "E212 startup helper set changed");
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
