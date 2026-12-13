//! Retained epoch 231 source, production-namespace and lifecycle contracts.
use super::*;

pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service";
pub(super) const GUARD: &str = "horizon-231-99958116-retained-protective-dec12-v1";
pub(super) const WATCHER: &str = "epoch231-99958116-retained-terminal-dec12-v1.service";
pub(super) const ROOT: &str = "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec12-v1";
pub(super) const FLAG: &str = "--retained231-99958116-quote";
pub(super) const PROFILE_SHA: &str = "591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313";
pub(super) const PREFLIGHT_SHA: &str = match option_env!("JETSTREAMER_EPOCH231_99958116_PREFLIGHT_SHA256") { Some(v)=>v,None=>"" };
pub(super) const SOURCE_SHA: &str = "42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7";
pub(super) const RAM: u64 = 192 << 30;
pub(super) const SCRATCH: u64 = 96 << 30;
pub(super) const TREE: u64 = 20 << 30;
pub(super) const RECEIPTS_AND_SAMPLING: u64 = (4 << 30)+(256 << 20);
pub(super) const STARTUP_RAM: u64 = 512 << 20;
pub(super) const TOTAL_RAM: u64 = RAM+(3 << 30)+STARTUP_RAM;
pub(super) const ALL_CPUS: &str = "16-19,26-27";
pub(super) const EXCLUSIVE: &str = "16-19,26-27,80-83,90-91";
const PARENT_VIEW: &str = "/var/lib/jetstreamer/horizon231-99958116-parent-exec-view-dec12-v3/verified-drain.json";
const PARENT_VIEW_SHA: &str = "850c859d2996cc6116d5f2c7e6dc51913bb7fe141878648824fb25277c2d7db1";
const CONTRACT: &[u8] = include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/profile-contract.json");

pub(super) fn profile_fields(profile: &Value) -> Result<()> {
    let expected: Value=serde_json::from_slice(CONTRACT)?;
    ensure!(*profile==expected,"retained231 deterministic source profile changed");
    ensure!(digest(CONTRACT)==PROFILE_SHA && profile["unit"]==UNIT && profile["run_root"]==ROOT
        && profile["source"]["sha256"]==SOURCE_SHA && profile["properties"]["MemoryMax"]==RAM.to_string()
        && profile["properties"]["MemorySwapMax"]=="0" && profile["properties"]["AllowedCPUs"]=="16-19"
        && profile["lifecycle"]["candidate_total_memory_bytes"]==TOTAL_RAM
        && profile["lifecycle"]["complete_future_home_bytes"]==TREE+RECEIPTS_AND_SAMPLING
        && profile["lifecycle"]["scratch_tmpfs_bytes"]==SCRATCH
        && profile["consumer_qualification_pending"]==true && profile["production_namespace_qualified"]==false
        && profile["terminal_metadata_authority"]["fresh_metadata_authenticated"]==false,
        "retained231 profile authority or complete accounting changed");
    Ok(())
}

fn closed_parent_view(view: &Value, profile: &Value) -> Result<()> {
    let verdict=&view["verdict"];
    ensure!(view["schema"]=="foundation-231-99958116-parent-exec-view-verified-drain-v1"
        && verdict["accepted"]==true && verdict["parent_view_exec_proven"]==true
        && verdict["production_actor_qualified"]==false && verdict["replay_started"]==false
        && verdict["profile"]==json!(Bound::new(Path::new(STATE).join("profile.json"),PROFILE_SHA))
        && verdict["source_mounts_noexec"]==true && verdict["producer_drained"]==true
        && verdict["guard_drained"]==true && verdict["mounts_drained"]==true
        && view["drain"]["all_tasks_absent"]==true && view["drain"]["private_namespace_absent"]==true
        && view["drain"]["scratch_mount_absent"]==true
        && view["drain"]["closure"]["producer_drained_monotonic_usec"].as_u64().is_some_and(|v|
            view["drain"]["closure"]["protection_retired_monotonic_usec"].as_u64().is_some_and(|t|t>=v))
        && verdict["node_exec_binding"]["sha256"]==profile["node"]["sha256"]
        && verdict["node_exec_binding"]["path"]==profile["node"]["path"]
        && verdict["node_exec_binding"]["uid"]==0 && verdict["node_exec_binding"]["gid"]==1000
        && verdict["node_exec_binding"]["mode"]==0o555 && view["publication_authorized"]==false,
        "retained231 parent-only proof changed or was promoted into production authority");
    Ok(())
}

fn production_acceptance(accepted: &Value, view: &Value, profile: &Value) -> Result<()> {
    ensure!(accepted["schema"]=="foundation-231-99958116-production-namespace-acceptance-v1"
        && accepted["accepted"]==true && accepted["production_actor_qualified"]==true
        && accepted["profile"]==json!(Bound::new(Path::new(STATE).join("profile.json"),PROFILE_SHA))
        && accepted["parent_view"]==json!(Bound::new(PARENT_VIEW,PARENT_VIEW_SHA))
        && accepted["node_exec_binding"]==view["verdict"]["node_exec_binding"]
        && accepted["source_mounts_noexec"]==true && accepted["parent_view_exec_proven"]==true
        && accepted["producer_drained"]==true && accepted["guard_drained"]==true
        && accepted["mounts_drained"]==true && accepted["replay_started"]==false
        && accepted["publication_authorized"]==false && accepted["same_production_actor"]==true
        && accepted["same_pid_exec"]==true && accepted["guard_kept_until_physical_drain"]==true
        && accepted["original_view_count"]==18 && accepted["guarded_profile"]==profile["lifecycle"]
        && accepted["actor"]["path"].as_str().is_some_and(|p|p.starts_with(STATE))
        && accepted["actor"]["sha256"].as_str().is_some_and(|h|hex(h,64))
        && accepted["invocation_id"].as_str().is_some_and(|i|hex(i,32)),
        "retained231 complete production actor qualification is missing or changed");
    Ok(())
}

const TERMINAL_METADATA_SHA: &str = "ef8362ca30698df516f5a365e4bbb74601a1d19928a251e522f6a8276f2d97dd";
fn terminal_metadata(proof: &Value, profile: &Value) -> Result<()> {
    let expected=&profile["terminal_metadata_authority"]["row"]["metadata"];
    let object=&proof["observed"];
    ensure!(proof["matched"]==true && proof["metadata_only"]==true
        && proof["expected"]==*object && proof["prior"]==profile["source"]
        && proof["url"]==profile["terminal_metadata_authority"]["row"]["url"]
        && proof["observed_at"]=="2026-12-12T23:37:19.231745+00:00",
        "retained231 exact authenticated metadata observation changed");
    for key in ["bucket","name","generation","crc32c","etag"] {
        ensure!(!object[key].is_null() && object[key]==expected[key],"retained231 terminal object identity {key} changed");
    }
    ensure!(object["md5"]==expected["md5Hash"] && object["size"]==10297474046u64
        && expected["size"]=="10297474046","retained231 terminal digest or length changed");
    Ok(())
}

pub(super) fn preflight(proof: &Bound, receipt: &Value, reference: &Bound, profile: &Value) -> Result<()> {
    profile_fields(profile)?;
    ensure!(proof.path==Path::new(STATE).join("production-preflight.json")
        && proof.sha256==PREFLIGHT_SHA && hex(PREFLIGHT_SHA,64)
        && *reference==Bound::new(Path::new(STATE).join("profile.json"),PROFILE_SHA)
        && receipt["schema"]=="foundation-231-99958116-production-preflight-v1"
        && receipt["profile"]==json!(reference) && receipt["replay_admitted"]==false
        && receipt["publication_authorized"]==false,"retained231 preflight binding changed");
    let source=binding(&profile["source"])?.sealed()?;
    ensure!(source["schema"]=="foundation-231-99958116-retained-source-candidate-v1"
        && source["positions"]==38742 && source["blocks"]==35600 && source["skips"]==3142
        && source["strict_overlap"]["positions"]==30675 && source["strict_overlap"]["blocks"]==28000
        && source["strict_overlap"]["skips"]==2675 && source["normalization_authorized"]==false
        && source["strict_overlap"]==profile["strict_overlap"],"retained231 source extent changed");
    let view=Bound::new(PARENT_VIEW,PARENT_VIEW_SHA).sealed()?;
    closed_parent_view(&view,profile)?;
    let accepted_ref=binding(&receipt["production_namespace_qualification"])?;
    let accepted=accepted_ref.sealed()?;
    production_acceptance(&accepted,&view,profile)?;
    binding(&accepted["actor"])?.artifact()?;
    let fresh_ref=binding(&receipt["terminal_metadata"])?;
    ensure!(fresh_ref==Bound::new(Path::new(STATE).join("fresh-terminal-metadata.json"),TERMINAL_METADATA_SHA),"foreign terminal metadata receipt");
    let fresh=fresh_ref.sealed()?;
    terminal_metadata(&fresh,profile)?;
    for key in ["parent_confirmation","workerless_fixture","zero_frame_eof_fixture","namespace_scope","predecessor_terminal","predecessor_composite"] {
        ensure!(receipt[key]==profile[key],"retained231 prerequisite binding {key} changed");
        binding(&profile[key])?.sealed()?;
    }
    let terminal=binding(&profile["predecessor_terminal"])?.sealed()?;
    let composite=binding(&profile["predecessor_composite"])?.sealed()?;
    ensure!(terminal["invocation_id"]=="5670c9bfb7a4471da5d00afa034563bb" && terminal["producer_drained"]==true
        && terminal["guard_drained"]==true && terminal["last_slot"]==99950049u64 && terminal["failure"].is_null()
        && terminal["private_output"]["archive"]==profile["predecessor_archive"]
        && composite["positions"]==30675 && composite["overlap_positions"]==22465
        && composite["original_unit_succeeded"]==false && composite["full_poh_verified"]==true
        && composite["strict_overlap_verified"]==true && composite["normalization_authorized"]==false
        && composite["collector_drained"]==true,"retained231 recovered predecessor closure changed");
    ensure!(profile["readonly_bindings"].as_array().is_some_and(|v|v.len()==18),"retained231 eighteen source views required");
    for key in ["node","worker","guard"] {binding(&profile[key])?.artifact()?;}
    Ok(())
}

fn mount_policy(mountinfo: &str, destination: &str, executable: bool) -> Result<()> {
    let rows=mountinfo.lines().filter_map(|line| {
        let (left,right)=line.split_once(" - ")?;
        let fields=left.split_whitespace().collect::<Vec<_>>();
        (fields.get(4)==Some(&destination)).then_some((fields,right))
    }).collect::<Vec<_>>();
    ensure!(rows.len()==1,"retained231 view missing or duplicated: {destination}");
    let flags=rows[0].0[5].split(',').collect::<BTreeSet<_>>();
    ensure!(["ro","nosuid","nodev"].iter().all(|v| flags.contains(v))
        && flags.contains("noexec")!=executable
        && rows[0].0.iter().skip(6).all(|v|!v.starts_with("shared:")&&!v.starts_with("master:")&&!v.starts_with("propagate_from:")),
        "retained231 view permissions or propagation changed: {destination}");
    Ok(())
}
pub(super) fn live_views(profile:&Value, launch:&Value, admission:&Value, guard:&Value, pid:u64)->Result<()> {
    profile_fields(profile)?;
    focused::Focused::verify_live_readonly_inputs(profile,pid)?;
    let process=PathBuf::from(format!("/proc/{pid}"));
    let mounts=fs::read_to_string(process.join("mountinfo"))?;
    for row in profile["readonly_bindings"].as_array().context("source views")? {
        mount_policy(&mounts,text(row,"destination")?,false)?;
    }
    mount_policy(&mounts,text(&profile["node"],"path")?,true)?;
    let proof=binding(&admission["production_namespace_qualification"])?;
    let preflight=Bound::new(Path::new(STATE).join("production-preflight.json"),PREFLIGHT_SHA).sealed()?;
    ensure!(json!(proof)==preflight["production_namespace_qualification"],"foreign production actor qualification");
    let bootstrap=binding(&launch["startup_bootstrap_proof"])?;
    ensure!(bootstrap.path==Path::new(STATE).join("bootstrap-proof").join(format!("{}.json",text(launch,"invocation_id")?)),"foreign startup proof path");
    let b=bootstrap.sealed()?;
    let q=proof.sealed()?;
    ensure!(b["invocation"]==launch["invocation_id"] && b["pid"]==pid
        && b["node_exec_binding"]==q["node_exec_binding"]
        && b["guarded_token"]==launch["launch_token"]
        && b["scope_sha256"]==launch["startup_scope"]["sha256"],"production startup proof changed");
    let startup=binding(&launch["startup_scope"])?.sealed()?;
    ensure!(startup["production_namespace_qualification"]==json!(proof)
        && startup["admission"]==launch["admission"] && startup["node_plan"]==launch["node_plan"]
        && startup["production_profile"]==launch["profile"]
        && startup["actor"]==q["actor"],"production startup actor or authority changed");
    let node=&q["node_exec_binding"];
    let actual=fs::metadata(process.join("root").join(text(node,"destination")?.trim_start_matches('/')))?;
    ensure!(actual.dev()==num(node,"device")? && actual.ino()==num(node,"inode")?
        && actual.len()==num(node,"size")? && actual.uid()==0 && actual.gid()==1000
        && actual.mode()&0o7777==0o555,"parent execution view inode changed");
    let controls=fs::read_to_string(format!("/sys/fs/cgroup/system.slice/{UNIT}/memory.swap.max"))?;
    ensure!(controls.trim()=="0" && guard["filesystem"]=="/home/ubuntu"
        && guard["worker_root"]==ROOT && guard["maximum_root_physical_bytes"]==TREE,
        "retained231 noswap or HOME guard changed");
    let scratch=format!("{ROOT}/scratch");
    let row=mounts.lines().find(|line|line.split_whitespace().nth(4)==Some(scratch.as_str())).context("scratch mount")?;
    let (left,right)=row.split_once(" - ").context("scratch separator")?;
    let flags=left.split_whitespace().nth(5).context("scratch flags")?.split(',').collect::<BTreeSet<_>>();
    let parts=right.split_whitespace().collect::<Vec<_>>();
    ensure!(parts.len()==3 && parts[0]=="tmpfs" && flags.contains("rw") && !flags.contains("noexec"),"scratch mount kind or exec changed");
    let superflags=parts[2].split(',').collect::<BTreeSet<_>>();
    ensure!(superflags.contains("noswap") && superflags.contains("size=100663296k"),"exact96GiB noswap scratch changed");
    Ok(())
}

#[cfg(test)] mod tests {
    use super::*;
    #[test]
    fn retained_231_99958116_view_policy_rejects_source_exec_and_parent_noexec() {
        let good="1 2 3:4 / /fixture ro,nosuid,nodev,noexec - ext4 /dev/root rw\n";
        mount_policy(good,"/fixture",false).unwrap();
        assert!(mount_policy(good,"/fixture",true).is_err());
        let executable=good.replace(",noexec","");
        mount_policy(&executable,"/fixture",true).unwrap();
        assert!(mount_policy(&executable,"/fixture",false).is_err());
        for bad in [good.replace("ro,","rw,"),good.replace(",nodev",""),good.replace(" - "," shared:1 - "),format!("{good}{good}")] {
            assert!(mount_policy(&bad,"/fixture",false).is_err());
        }
    }
    #[test]
    fn retained_231_99958116_preserves_exact_source_profile_and_complete_cost() {
        let p: Value=serde_json::from_slice(CONTRACT).unwrap();profile_fields(&p).unwrap();
        assert_eq!(TOTAL_RAM,(195<<30)+(512<<20));
        assert_eq!(TREE+RECEIPTS_AND_SAMPLING,26_038_239_232);
        for key in ["readonly_bindings","source","node","worker","strict_overlap","lifecycle","terminal_metadata_authority","candidate_only"] {
            let mut changed=p.clone();changed[key]=Value::Null;assert!(profile_fields(&changed).is_err(),"{key}");
        }
    }
    #[test]
    fn retained_231_99958116_genuine_parent_view_is_only_parent_authority() {
        let p:Value=serde_json::from_slice(CONTRACT).unwrap();
        let v:Value=serde_json::from_slice(include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/parent-view-fixture.json")).unwrap();
        closed_parent_view(&v,&p).unwrap();
        assert!(production_acceptance(&v,&v,&p).is_err());
        for key in ["accepted","parent_view_exec_proven","production_actor_qualified","replay_started","source_mounts_noexec","producer_drained","guard_drained","mounts_drained"] {
            let mut bad=v.clone();bad["verdict"][key]=json!(!bad["verdict"][key].as_bool().unwrap());
            assert!(closed_parent_view(&bad,&p).is_err(),"{key}");
        }
    }
    #[test] #[ignore="requires root sealed real production actor acceptance and preflight, no payload scan"]
    fn retained_231_99958116_actual_preflight_requires_production_qualification() {
        focused::RETAINED_99958116_231.preflight().unwrap();
    }
    #[test]
    fn retained_231_99958116_rejects_parent_view_as_production_acceptance() {
        let p:Value=serde_json::from_slice(CONTRACT).unwrap();
        assert!(production_acceptance(&json!({"accepted":true,"production_actor_qualified":false}),&json!({}),&p).is_err());
        assert!(production_acceptance(&json!({"accepted":true,"production_actor_qualified":true}),&json!({}),&p).is_err());
    }
    #[test]
    fn retained_231_99958116_metadata_requires_exact_authenticated_generation() {
        let p:Value=serde_json::from_slice(CONTRACT).unwrap();
        let good:Value=serde_json::from_slice(include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/terminal-metadata-fixture.json")).unwrap();
        terminal_metadata(&good,&p).unwrap();
        for key in ["bucket","name","generation","size","crc32c","md5","etag"] {
            let mut bad=good.clone();bad["observed"][key]=json!("foreign");assert!(terminal_metadata(&bad,&p).is_err(),"{key}");
        }
        for key in ["matched","metadata_only"] {
            let mut bad=good.clone();bad[key]=json!(false);assert!(terminal_metadata(&bad,&p).is_err());
        }
    }
}
