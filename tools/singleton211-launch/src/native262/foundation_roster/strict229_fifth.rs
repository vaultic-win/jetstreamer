//! Accounting for the independently admitted raw-cursor/normalized-record prefix check.
use super::*;

pub(super) const UNIT: &str="foundation-229-98994104-bank98989414-strict-prefix-v1.service";
const COMMAND: &str="compare-fifth229-98994104-bank98989414-strict-prefix";
const STATE: &str=fifth229_98994104::STATE;
fn plan_policy(p:&Value)->Result<()> {
    ensure!(p["schema"]=="foundation-229-98994104-bank98989414-strict-prefix-plan-v1"
        && p["epoch"]==229 && p["strict_overlap_required"]==true && p["history_exception_allowed"]==false
        && p["publication_authorized"]==false && p["memory_bytes"]==(6u64<<30)
        && p["cpus"]==json!([0,1]) && p["siblings"]==json!([64,65])
        && p["evidence_bytes"]==(64u64<<20) && p["maximum_seconds"]==1800 && p["source"]["sha256"]=="8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b","strict229 plan");
    Ok(())
}
pub(super) fn active(n:&mut Native)->Result<(AuxiliaryOwner,BTreeSet<u64>,u64)> {
    let path=Path::new(STATE).join("strict-overlap-plan.json");
    let bound=Bound::new(&path,hash(&path)?);let plan=bound.sealed()?;plan_policy(&plan)?;
    let actor=binding(&plan["collector"])?;actor.artifact()?;
    let release=binding(&plan["dispatch_release"])?;
    ensure!(release.path==Path::new(STATE).join(format!("dispatch-release-{}.json",release.sha256)),"foreign dispatch release");
    let v=release.sealed()?;
    ensure!(v["fifth229_98994104"]["collector"]==json!(actor) && v["fifth229_98994104"]["profile"]["sha256"]==fifth229_98994104::PROFILE_SHA,"foreign strict229 executable");
    let owner=n.show_fields(UNIT,OWNER_FIELDS)?;let iid=text(&owner,"InvocationID")?;
    let resource=live::finite_owner(&owner,UNIT,iid,6<<30)?;
    let pid=text(&owner,"MainPID")?.parse::<u64>()?;let ticks=process_ticks(pid)?;
    let proc=PathBuf::from(format!("/proc/{pid}"));
    ensure!(owner["AllowedCPUs"]=="0-1" && owner["MemorySwapMax"]=="0"
        && metadata_identity(&fs::metadata(proc.join("exe"))?)==metadata_identity(&fs::metadata(&actor.path)?)
        && fs::read(proc.join("cmdline"))?==format!("{}\0{}\0{}\0",actor.path.display(),COMMAND,bound.sha256).as_bytes()
        && process_ticks(pid)?==ticks,"foreign strict229 owner");
    let limits=n.show_fields(UNIT,"Type,RuntimeMaxUSec,KillMode,Restart,PrivateNetwork,NoNewPrivileges,TasksMax,LimitFSIZE")?;
    ensure!(limits["Type"]=="exec" && limits["RuntimeMaxUSec"]=="30min" && limits["KillMode"]=="control-group" && limits["Restart"]=="no"
        && limits["PrivateNetwork"]=="yes" && limits["NoNewPrivileges"]=="yes" && limits["TasksMax"]=="128" && limits["LimitFSIZE"]=="8388608","strict229 limits");
    let cpus=units::parse_cpu_list("0-1,64-65")?;replay296::verify_cpu_group("0-1",&cpus)?;
    Ok((AuxiliaryOwner{launch:bound,owner,memory:resource,ticks},cpus,64<<20))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn strict229_plan_requires_private_exact_bounds() {
        let p=json!({"schema":"foundation-229-98994104-bank98989414-strict-prefix-plan-v1","epoch":229,"strict_overlap_required":true,"history_exception_allowed":false,
        "publication_authorized":false,"memory_bytes":6u64<<30,"cpus":[0,1],"siblings":[64,65],"evidence_bytes":64u64<<20,"maximum_seconds":1800,
        "source":{"sha256":"8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b"}});
        plan_policy(&p).unwrap();
        for key in ["schema","epoch","strict_overlap_required","history_exception_allowed","publication_authorized","memory_bytes","cpus","siblings","evidence_bytes","maximum_seconds","source"] {
            let mut bad=p.clone();bad[key]=Value::Null; assert!(plan_policy(&bad).is_err(),"{key}");
        }
    }
}
