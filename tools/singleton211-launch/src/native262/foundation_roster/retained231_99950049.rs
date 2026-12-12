//! Exact retained 231 namespace and closed-predecessor evidence; no archive scan.
use super::*;
const STATE: &str = "/var/lib/jetstreamer/horizon231-99950049-retained-runtime-dec12-v1";
const NS: &str = "/var/lib/jetstreamer/horizon231-99950049-retained-namespace-dec12-v1";
const NAMESPACE_SHA: &str = "63a738e658894074a731b63cf69c780c410bd60179f4b1a084ace131bc5f9934";
const SOURCE_SHA: &str = "4e8ba6d9002d41bfbada5395b140bff1901d339cf40007778f2b9c3a5dc5b77c";
const PARENT_DRAIN_SHA: &str = "a0b8a7b0d7948c819e75aea209fbb36bbf2b07f75078d57a996e2e878f4f3860";
const PRIVATE_METADATA: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99950049-actual-ready-candidate-v982";
const READY_SHA: &str = "e725b2b090536c39a6b88389385cbfd562283e9ef1a526654e72e19e77b3b51c";
const CANDIDATE_SHA: &str = "514b4e41677cae55c99f2c1b8fc7a5996f0cda9ffb57efb7b8ad75fc8f95eafd";

fn private_binding(reference: &Bound) -> Result<()> {
    ensure!(
        [("candidate-ready.json", READY_SHA), ("profile-candidate.json", CANDIDATE_SHA)]
            .iter().any(|(name, sha)| reference.path == Path::new(PRIVATE_METADATA).join(name) && reference.sha256 == *sha),
        "foreign retained231 private metadata binding"
    );
    Ok(())
}
fn private_custody(owner: u32, group: u32, mode: u32, links: u64,
                   parent_owner: u32, parent_group: u32, parent_mode: u32) -> Result<()> {
    ensure!(owner == 0 && group == 0 && mode & 0o7777 == 0o444 && links == 1
        && parent_owner == 0 && parent_group == 0 && parent_mode & 0o7777 == 0o700,
        "retained231 private metadata custody changed");
    Ok(())
}
fn private_metadata(reference: &Bound) -> Result<Value> {
    // These two genuine root-owned receipts predate the canonical runtime seal.
    // Keep the generic /var-only sealed() contract unchanged for all other refs.
    private_binding(reference)?;
    let parent = Path::new(PRIVATE_METADATA);
    let before_parent = fs::symlink_metadata(parent)?;
    let before_file = fs::symlink_metadata(&reference.path)?;
    ensure!(parent.canonicalize()? == parent && before_parent.is_dir(), "private metadata parent");
    private_custody(before_file.uid(), before_file.gid(), before_file.mode(), before_file.nlink(),
                    before_parent.uid(), before_parent.gid(), before_parent.mode())?;
    let bytes = reference.bytes(true)?;
    ensure!(metadata_identity(&fs::symlink_metadata(parent)?) == metadata_identity(&before_parent)
        && metadata_identity(&fs::symlink_metadata(&reference.path)?) == metadata_identity(&before_file),
        "retained231 private metadata or parent changed while read");
    Ok(serde_json::from_slice(&bytes)?)
}

fn extent(p: &Value) -> Result<()> {
    ensure!(p["epoch"] == 231 && p["first_slot"] == 99_919_375u64 && p["last_slot"] == 99_950_049u64
        && p["positions"] == 30_675 && p["blocks"] == 28_000 && p["skips"] == 2_675
        && p["strict_overlap_required_positions"] == 22_465
        && p["checkpoint_slots"] == json!([99919374,99926737,99934488,99941839,99950049])
        && p["node"]["sha256"] == "2fcba9f437b1cb3a12e06424dceb1620180fa6a71105c77a97cb6ced59b6a4d0"
        && p["worker"]["sha256"] == "51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e"
        && p["source"]["sha256"] == SOURCE_SHA
        && p["parent_drain"]["sha256"] == PARENT_DRAIN_SHA
        && p["namespace"]["sha256"] == NAMESPACE_SHA
        && p["node_plan_inputs"]["predecessor_terminal"]["sha256"] == "ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d"
        && p["node_plan_inputs"]["predecessor_verification"]["sha256"] == "bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d"
        && p["candidate_only"] == true && p["namespace_verified"] == true
        && p["replay_admitted"] == false && p["publication_authorized"] == false,
        "retained231 exact extent, images, predecessor or non-admission authority changed");
    Ok(())
}
fn held(path: &Path, stamp: &Value) -> Result<()> {
    let s=fs::symlink_metadata(path)?;
    ensure!(s.is_file() && path.canonicalize()? == path && s.uid()==0 && s.nlink()==1 && s.mode() & 0o022==0
        && s.dev()==num(stamp,"device")? && s.ino()==num(stamp,"inode")? && s.len()==num(stamp,"bytes")?
        && i128::from(s.ctime())*1_000_000_000+i128::from(s.ctime_nsec()) == i128::from(num(stamp,"ctime_ns")?)
        && i128::from(s.mtime())*1_000_000_000+i128::from(s.mtime_nsec()) == i128::from(num(stamp,"mtime_ns")?),
        "retained231 held input identity changed: {}",path.display());
    Ok(())
}
pub(super) fn preflight(proof: &Bound, r: &Value, profile_ref: &Bound, p: &Value) -> Result<()> {
    extent(p)?;
    let scope=&focused::RETAINED_99950049_231;
    let nsref=binding(&r["namespace"])?; let ns=nsref.sealed()?;
    let layout_ref=binding(&r["layout"])?; let l=layout_ref.sealed()?;
    let request_ref=binding(&r["request"])?; let request=request_ref.sealed()?;
    let ready_ref=binding(&r["candidate_ready"])?;
    let ready=private_metadata(&ready_ref)?;
    let candidate_ref=binding(&ready["candidate_profile"])?;
    let candidate=private_metadata(&candidate_ref)?;
    extent(&candidate)?;
    let guard_prep=binding(&r["guard_qualification"])?.sealed()?;
    let guard=binding(&guard_prep["guard_validation"])?.sealed()?;
    let plan=binding(&guard_prep["guard_plan"])?.sealed()?;
    let source=binding(&p["source"])?.sealed()?;
    let inputs=&p["node_plan_inputs"];
    let predecessor=binding(&inputs["predecessor_terminal"])?.sealed()?;
    let verified=binding(&inputs["predecessor_verification"])?.sealed()?;
    let small=&l["small_inputs"];
    let full=binding(&small["full_poh"])?.sealed()?;
    let prior_drain=binding(&small["predecessor_drain"])?.sealed()?;
    let overlap=binding(&small["predecessor_overlap"])?.sealed()?;
    let parent=binding(&p["parent_drain"])?.sealed()?;
    let helper=binding(&p["helper_acceptance"])?.sealed()?;
    ensure!(proof.path == Path::new(STATE).join("preflight.json") && r["schema"]==scope.preflight_schema
        && r["profile"]==json!(profile_ref) && r["worker_execution"]==false && r["production_admission"]==false && r["publication_authorized"]==false
        && nsref.path==Path::new(NS).join("completion.json") && nsref.sha256==NAMESPACE_SHA
        && layout_ref.path==Path::new(NS).join("layout.json") && layout_ref.sha256=="cc0e86b15ce814d66dd56ef46ab87d0afc030955e4cde371904e9b0a0033b013"
        && request_ref.path==Path::new(NS).join("request.json") && request_ref.sha256=="fd54dca21efddcc745961220dd94b9224f5c570ed1e244f46bcb49d2388452a5"
        && request["layout"]==l && ns["request"]==json!(request_ref) && ns["layout"]==json!(layout_ref)
        && ns["cgroup_drained"]==true && ns["mount_drained"]==true && ns["pid1_success_cursor"].as_str().is_some_and(|v|!v.is_empty())
        && ns["fixture"]["invocation_id"]=="bddad73eae6242f59e8023d83d26d8df" && ns["fixture"]["uid"]==1000
        && ns["fixture"]["indices"]==3 && ns["fixture"]["metadata_aliases"]==l["metadata_aliases"]
        && ns["fixture"]["kernel_exec_denials"]==json!({"node":13,"worker":13})
        && ns["fixture"]["interfaces"]==json!(["lo"]) && ns["fixture"]["worker_execution"]==false && ns["fixture"]["replay_started"]==false
        && ns["fixture"]["images"]==l["images"] && ns["fixture"]["scratch_no_swap_bytes"]==(96u64<<30)
        && ready["namespace"]==json!(nsref) && ready["request"]==json!(request_ref) && ready["namespace_verified"]==true
        && p["candidate_ready"]==json!(ready_ref) && p["runtime_candidate"]==json!(candidate_ref)
        && ready["checked"]["verified"]==true && ready["checked"]["strict_overlap_positions"]==22465
        && ready["checked"]["source"]==p["source"] && ready["checked"]["parent"]==l["image_sources"]["node"]
        && helper["artifact"]==p["helper"] && helper["tests_passed"]==true && parent["parent"]==l["image_sources"]["node"],
        "retained231 actual namespace/helper/parent provenance changed");
    ensure!(p["schema"]=="foundation-epoch231-adjacent-runtime-profile-v1" && p["unit"]==scope.unit && p["run_root"]==scope.root
        && p["state_dir"]==STATE && p["properties"]["MemoryMax"]==(192u64<<30).to_string() && p["properties"]["MemorySwapMax"]=="0"
        && p["properties"]["AllowedCPUs"]=="38-43" && p["properties"]["RuntimeMaxSec"]=="32400"
        && p["scratch_tmpfs_bytes"]==(96u64<<30) && p["guarded_whole_tree_cap_bytes"]==scope.scratch_cap
        && p["receipt_disk_bytes"]==scope.receipt_disk && p["guard_ram_bytes"]==(1u64<<30) && p["control_memory_bytes"]==(2u64<<30)
        && p["guard_cpu"]==45 && p["watcher_cpu"]==44 && p["exclusive_cpus"]=="38-45,102-109" && p["readonly_bindings"]==l["indices"]
        && p["metadata_aliases"]==l["metadata_aliases"] && p["metadata_overlay_roots"]==l["metadata_overlay_roots"]
        && p["adjacent_layout"]==json!(layout_ref) && p["namespace"]==json!(nsref)
        && p["runtime_guard"]==r["guard_qualification"] && p["guard"]==guard_prep["guard"] && p["static_guard_plan"]==guard_prep["guard_plan"]
        && guard_prep["namespace"]==json!(nsref) && guard_prep["layout"]==json!(layout_ref) && guard_prep["replay_admitted"]==false
        && plan["unit"]==scope.unit && plan["worker_root"]==scope.root && plan["maximum_root_physical_bytes"]==scope.scratch_cap
        && guard["validated"]==true && guard["unit"]==scope.unit && guard["self_sha256"]==p["guard"]["sha256"]
        && guard["plan_sha256"]==p["static_guard_plan"]["sha256"] && guard["resource_samples_taken"]==0 && guard["producer_signaled"]==false,
        "retained231 envelope or static guard changed");
    ensure!(inputs==&json!({"genesis":small["genesis"],"hourly_source":small["source"],"index_projection":small["projection"],
        "predecessor_terminal":small["predecessor_terminal"],"predecessor_verification":small["predecessor_verification"],
        "snapshot":{"path":l["snapshot"]["target"],"sha256":l["snapshot"]["identity"]["sha256"]},"worker":l["images"]["worker"]})
        && l["images"]["node"]==p["node"] && l["images"]["worker"]==p["worker"] && l["run_root"]==scope.root
        && predecessor["private_output"]["terminal_checkpoint"]["slot"]==99941839u64
        && predecessor["guard_drained"]==true && predecessor["failure"].is_null()
        && predecessor["invocation_id"]=="cc1a437b05264bc69f133e5add316fd5"
        && verified["original_unit_succeeded"]==false && verified["full_poh_verified"]==true && verified["strict_overlap_verified"]==true
        && verified["full_poh"]==small["full_poh"] && verified["recovery_drain"]==small["predecessor_drain"]
        && verified["strict_overlap"]==small["predecessor_overlap"] && verified["completion"]==small["recovery_completion"]
        && full["terminal"]==inputs["predecessor_terminal"] && full["producer_invocation"]==predecessor["invocation_id"]
        && full["archive"]==predecessor["private_output"]["archive"] && full["full_poh_verified"]==true
        && full["positions"]==22465 && full["blocks"]==20700 && full["skipped_slots"]==1765
        && full["verifier_invocation"]==verified["full_poh_invocation"]
        && prior_drain["completion"]==small["recovery_completion"] && prior_drain["recovery_cgroup_gone"]==true
        && prior_drain["overlap_invocation"]==verified["overlap_invocation"]
        && overlap["successor_invocation"]==predecessor["invocation_id"] && overlap["positions"]==15114 && overlap["strict_overlap_accepted"]==true
        && source["strict_overlap"]["checkpoint"]==predecessor["private_output"]["terminal_checkpoint"]
        && source["first_slot"]==scope.first && source["last_slot"]==scope.last,
        "retained231 predecessor and node plan differ");
    for key in ["node","worker","guard","helper"] {binding(&p[key])?.artifact()?;}
    for item in l["small_inputs"].as_object().context("small inputs")?.values() {binding(item)?.artifact()?;}
    for row in l["metadata_aliases"].as_array().context("aliases")? {
        ensure!(row["copy"]["sha256"]==row["original"]["sha256"],"metadata alias mismatch");
        binding(&row["copy"])?.artifact()?; binding(&row["original"])?.artifact()?;
    }
    held(Path::new(text(&l["snapshot"],"target")?),&l["snapshot"]["identity"])?;
    for row in l["indices"].as_array().context("indices")? {held(Path::new(text(row,"source")?),&row["identity"])?;}
    Ok(())
}
#[cfg(test)] mod tests {
    use super::*;
    #[test]
    fn retained_231_private_metadata_requires_exact_binding_and_custody() {
        for (name, sha) in [("candidate-ready.json", READY_SHA), ("profile-candidate.json", CANDIDATE_SHA)] {
            let good = Bound::new(Path::new(PRIVATE_METADATA).join(name), sha);
            private_binding(&good).unwrap();
            for bad in [Bound::new(good.path.with_file_name("foreign.json"), sha),
                        Bound::new(Path::new("/tmp").join(name), sha),
                        Bound::new(&good.path, "0".repeat(64)),
                        Bound::new(&good.path, if sha == READY_SHA { CANDIDATE_SHA } else { READY_SHA })] {
                assert!(private_binding(&bad).is_err());
            }
        }
        private_custody(0,0,0o100444,1,0,0,0o40700).unwrap();
        for (uid,gid,mode,nlink,puid,pgid,pmode) in [
            (1000,0,0o444,1,0,0,0o700),(0,1000,0o444,1,0,0,0o700),
            (0,0,0o644,1,0,0,0o700),(0,0,0o440,1,0,0,0o700),
            (0,0,0o444,2,0,0,0o700),(0,0,0o444,1,1000,0,0o700),
            (0,0,0o444,1,0,1000,0o700),(0,0,0o444,1,0,0,0o770),
            (0,0,0o444,1,0,0,0o2700)] {
            assert!(private_custody(uid,gid,mode,nlink,puid,pgid,pmode).is_err());
        }
    }
    #[test] #[ignore="requires root sealed actual231 runtime metadata, no payload scan"]
    fn retained_231_99950049_revalidates_actual_namespace_and_predecessor() {
        focused::RETAINED_99950049_231.preflight().unwrap();
    }
    #[test]
    fn retained_231_99950049_rejects_extent_and_predecessor_substitution() {
        let mut p=json!({"epoch":231,"first_slot":99919375u64,"last_slot":99950049u64,"positions":30675,"blocks":28000,"skips":2675,"strict_overlap_required_positions":22465,
            "checkpoint_slots":[99919374,99926737,99934488,99941839,99950049],"node":{"sha256":"2fcba9f437b1cb3a12e06424dceb1620180fa6a71105c77a97cb6ced59b6a4d0"},
            "worker":{"sha256":"51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e"},"source":{"sha256":SOURCE_SHA},"parent_drain":{"sha256":PARENT_DRAIN_SHA},"namespace":{"sha256":NAMESPACE_SHA},
            "node_plan_inputs":{"predecessor_terminal":{"sha256":"ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d"},"predecessor_verification":{"sha256":"bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d"}},"candidate_only":true,"namespace_verified":true,"replay_admitted":false,"publication_authorized":false});
        extent(&p).unwrap();
        for key in ["positions","blocks","skips","strict_overlap_required_positions","checkpoint_slots","namespace","node","worker","source","parent_drain","node_plan_inputs"] {
            let mut v=p.clone();v[key]=Value::Null;assert!(extent(&v).is_err(),"{key}");
        }
        p["node_plan_inputs"]["predecessor_terminal"]["sha256"]=json!("ba529c1e8601c121d296f83bf9b953d77c2b0b05b5037c6653ab093056840792");
        assert!(extent(&p).is_err());
    }
}
