//! Exact retained 231 namespace and closed-predecessor evidence; no archive scan.
use super::*;
const STATE: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1";
const NS: &str = "/var/lib/jetstreamer/horizon231-99941839-retained-namespace-dec11-v1";
const NAMESPACE_SHA: &str = "e70f08d3c850087c519e2ca4a75cd93bc766d507740cc8fa9bb3de8fcd14ab93";
const SOURCE_SHA: &str = "8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25";
const PARENT_DRAIN_SHA: &str = "e28a7978b6f4488d7ebe624025dbe950db4e23fad9e2834a5af76eef90a46d2d";
const PRIVATE_METADATA: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-runtime-profile-actual-dec11-v1";
const READY_SHA: &str = "ff9a303ea8991226c4a86cf35c17771686e02c3e6ff75fc6c0380d94ab445ff1";
const CANDIDATE_SHA: &str = "a7a9e6ff75363c0c68f2431e25449e49188e66905fce7d9c491023519653bfa7";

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
    ensure!(p["epoch"] == 231 && p["first_slot"] == 99_919_375u64 && p["last_slot"] == 99_941_839u64
        && p["positions"] == 22_465 && p["blocks"] == 20_700 && p["skips"] == 1_765
        && p["strict_overlap_required_positions"] == 15_114
        && p["checkpoint_slots"] == json!([99919374,99926737,99934488,99941839])
        && p["node"]["sha256"] == "e184dd609af9b989fa214a5b0bd3bfb76da819fc91aaf4f5c13df213637102fa"
        && p["worker"]["sha256"] == "2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2"
        && p["source"]["sha256"] == SOURCE_SHA
        && p["parent_drain"]["sha256"] == PARENT_DRAIN_SHA
        && p["namespace"]["sha256"] == NAMESPACE_SHA
        && p["node_plan_inputs"]["predecessor_terminal"]["sha256"] == "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269"
        && p["node_plan_inputs"]["predecessor_verification"]["sha256"] == "cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b"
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
    let scope=&focused::RETAINED_99941839_231;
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
    let prior_drain=binding(&small["predecessor_drain"])?.sealed()?;
    let overlap=binding(&small["predecessor_overlap"])?.sealed()?;
    let parent=binding(&p["parent_drain"])?.sealed()?;
    let helper=binding(&p["helper_acceptance"])?.sealed()?;
    ensure!(proof.path == Path::new(STATE).join("preflight.json") && r["schema"]==scope.preflight_schema
        && r["profile"]==json!(profile_ref) && r["worker_execution"]==false && r["production_admission"]==false && r["publication_authorized"]==false
        && nsref.path==Path::new(NS).join("completion.json") && nsref.sha256==NAMESPACE_SHA
        && layout_ref.path==Path::new(NS).join("layout.json") && layout_ref.sha256=="72517455d3917915f808b7a8362bc01adbe0853b30270015cf1f598e8424aac4"
        && request_ref.path==Path::new(NS).join("request.json") && request_ref.sha256=="ddc5ae3a7fe3d3e0bb5208e6ca2628fb32c97705736f886f146f48b1d0060b3c"
        && request["layout"]==l && ns["request"]==json!(request_ref) && ns["layout"]==json!(layout_ref)
        && ns["cgroup_drained"]==true && ns["mount_drained"]==true && ns["pid1_success_cursor"].as_str().is_some_and(|v|!v.is_empty())
        && ns["fixture"]["invocation_id"]=="55895df23e0e4133856c20dc730f59b3" && ns["fixture"]["uid"]==1000
        && ns["fixture"]["indices"]==3 && ns["fixture"]["metadata_aliases"]==l["metadata_aliases"]
        && ns["fixture"]["kernel_exec_denials"]==json!({"node":13,"worker":13})
        && ns["fixture"]["interfaces"]==json!(["lo"]) && ns["fixture"]["worker_execution"]==false && ns["fixture"]["replay_started"]==false
        && ns["fixture"]["images"]==l["images"] && ns["fixture"]["scratch_no_swap_bytes"]==(96u64<<30)
        && ready["namespace"]==json!(nsref) && ready["request"]==json!(request_ref) && ready["namespace_verified"]==true
        && p["candidate_ready"]==json!(ready_ref) && p["runtime_candidate"]==json!(candidate_ref)
        && ready["checked"]["verified"]==true && ready["checked"]["strict_overlap_positions"]==15114
        && ready["checked"]["source"]==p["source"] && ready["checked"]["parent"]==l["image_sources"]["node"]
        && helper["artifact"]==p["helper"] && helper["tests_passed"]==true && parent["parent"]==l["image_sources"]["node"],
        "retained231 actual namespace/helper/parent provenance changed");
    ensure!(p["schema"]=="foundation-epoch231-adjacent-runtime-profile-v1" && p["unit"]==scope.unit && p["run_root"]==scope.root
        && p["state_dir"]==STATE && p["properties"]["MemoryMax"]==(192u64<<30).to_string() && p["properties"]["MemorySwapMax"]=="0"
        && p["properties"]["AllowedCPUs"]=="0-5" && p["properties"]["RuntimeMaxSec"]=="32400"
        && p["scratch_tmpfs_bytes"]==(96u64<<30) && p["guarded_whole_tree_cap_bytes"]==scope.scratch_cap
        && p["receipt_disk_bytes"]==scope.receipt_disk && p["guard_ram_bytes"]==(1u64<<30) && p["control_memory_bytes"]==(2u64<<30)
        && p["guard_cpu"]==7 && p["watcher_cpu"]==6 && p["exclusive_cpus"]=="0-7,64-71" && p["readonly_bindings"]==l["indices"]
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
        && predecessor["private_output"]["terminal_checkpoint"]["slot"]==99934488u64 && predecessor["guard_drained"]==true && predecessor["failure"].is_null()
        && verified["producer_invocation"]==predecessor["invocation_id"] && verified["terminal"]==inputs["predecessor_terminal"]
        && verified["archive"]==predecessor["private_output"]["archive"] && verified["full_poh_verified"]==true && verified["verified"]==true
        && verified["positions"]==15114 && verified["blocks"]==13900
        && prior_drain["completion"]==inputs["predecessor_verification"] && overlap["positions"]==7363
        && small["predecessor_overlap"]["sha256"]=="12b5f4152f4439dd055c5fc1cf7d0eb76fffba47853b5fd1b31353dfd367458a"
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
    fn retained_231_99941839_revalidates_actual_namespace_and_predecessor() {
        focused::RETAINED_99941839_231.preflight().unwrap();
    }
    #[test]
    fn retained_231_99941839_rejects_extent_and_predecessor_substitution() {
        let mut p=json!({"epoch":231,"first_slot":99919375u64,"last_slot":99941839u64,"positions":22465,"blocks":20700,"skips":1765,"strict_overlap_required_positions":15114,
            "checkpoint_slots":[99919374,99926737,99934488,99941839],"node":{"sha256":"e184dd609af9b989fa214a5b0bd3bfb76da819fc91aaf4f5c13df213637102fa"},
            "worker":{"sha256":"2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2"},"source":{"sha256":SOURCE_SHA},"parent_drain":{"sha256":PARENT_DRAIN_SHA},"namespace":{"sha256":NAMESPACE_SHA},
            "node_plan_inputs":{"predecessor_terminal":{"sha256":"a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269"},"predecessor_verification":{"sha256":"cce5b609bf1231058f9a1fdb87bffc866c8ac726d74a7a230f8d61dfc36c7d0b"}},"candidate_only":true,"namespace_verified":true,"replay_admitted":false,"publication_authorized":false});
        extent(&p).unwrap();
        for key in ["positions","blocks","skips","strict_overlap_required_positions","checkpoint_slots","namespace","node","worker","source","parent_drain","node_plan_inputs"] {
            let mut v=p.clone();v[key]=Value::Null;assert!(extent(&v).is_err(),"{key}");
        }
        p["node_plan_inputs"]["predecessor_terminal"]["sha256"]=json!("ba529c1e8601c121d296f83bf9b953d77c2b0b05b5037c6653ab093056840792");
        assert!(extent(&p).is_err());
    }
}
