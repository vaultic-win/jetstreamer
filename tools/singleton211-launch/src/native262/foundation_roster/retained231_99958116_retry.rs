//! Retained epoch 231 source, production-namespace and lifecycle contracts.
use super::*;

pub(super) const UNIT: &str = "horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service";
pub(super) const GUARD: &str = "horizon-231-99958116-retained-protective-dec13-v2";
pub(super) const WATCHER: &str = "epoch231-99958116-retained-terminal-dec13-v2.service";
pub(super) const ROOT: &str = "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec13-v2";
pub(super) const FLAG: &str = "--retained231-99958116-retry-quote";
pub(super) const PROFILE_SHA: &str = "5310d21b66eec20380c791e77283716160de967428300f872a19784a62b54e02";
pub(super) const PREFLIGHT_SHA: &str = "65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f";
pub(super) const SOURCE_SHA: &str = "42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7";
pub(super) const RAM: u64 = 192 << 30;
pub(super) const SCRATCH: u64 = 96 << 30;
pub(super) const TREE: u64 = 20 << 30;
pub(super) const RECEIPTS_AND_SAMPLING: u64 = (4 << 30)+(256 << 20);
pub(super) const STARTUP_RAM: u64 = 512 << 20;
pub(super) const TOTAL_RAM: u64 = RAM+(3 << 30)+STARTUP_RAM;
pub(super) const ALL_CPUS: &str = "16-19,26-27";
pub(super) const EXCLUSIVE: &str = "16-19,26-27,80-83,90-91";
const PARENT_VIEW: &str = "/var/lib/jetstreamer/horizon231-99958116-parent-view-retry-dec13-v2/verified-drain.json";
const PARENT_VIEW_SHA: &str = "be922aaaa76c28d0ce425ae416f1658dafb8ebec938f4b87c72a1450e16a3a22";
const CONTRACT: &[u8] = include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_dec13/profile-contract.json");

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
    let node=&view["node_exec_binding"];
    ensure!(view["schema"]=="foundation-231-99958116-retry-exec-verdict-v2"
        && view["phase"]=="parent-view"
        && view["accepted"]==true && view["parent_view_exec_proven"]==true
        && view["production_actor_qualified"]==false && view["replay_started"]==false
        && view["producer_drained"]==true && view["guard_drained"]==true
        && view["mounts_drained"]==true && view["guard_kept_until_physical_drain"]==true
        && view["same_pid_exec"]==true && view["source_mounts_noexec"]==true
        && view["original_view_count"]==18 && view["parser_exit"]==2
        && view["profile"]==json!(Bound::new(Path::new(STATE).join("profile.json"),PROFILE_SHA))
        && view["scope_confirmation"]==profile["scope_confirmation"]
        && view["rejection_source"]["sha256"]=="ad29e133eed40c0b7139faeb6f688c89a0d864d087f864c9eb83e60f45e4e8a0"
        && view["guarded_profile"]==profile["lifecycle"]
        && view["parent_sha256"]==profile["node"]["sha256"]
        && node["path"]==profile["node"]["path"] && node["destination"]==node["path"]
        && node["sha256"]==view["parent_sha256"] && node["kind"]=="node-exec"
        && node["device"]==66305 && node["inode"]==113147459 && node["size"]==49777536
        && node["uid"]==0 && node["gid"]==1000 && node["mode"]==365,
        "retained231 requires the held parent-view proof");
    Ok(())
}

const REHEARSAL: &str = "/var/lib/jetstreamer/horizon231-99958116-actor-rehearsal-retry-dec13-v3/accepted-actor.json";
const ORIGINAL: &str = "/var/lib/jetstreamer/horizon231-99958116-actor-rehearsal-retry-dec13-v2/accepted-actor.json";
const ORIGINAL_SHA: &str = "2699501406da5ea36609dd77c66576c2e29bf43d5451c4188ca2b875f165ebfe";
const ACTOR_SHA: &str = "658e0fcb8cc4c7c922b14c4fad3092e11056c47099e1c7fd888615eeea803483";

fn production_acceptance(accepted:&Value,view:&Value,profile:&Value)->Result<()> {
    closed_parent_view(view,profile)?;
    let route=&accepted["parent_route"];
    ensure!(accepted["schema"]=="foundation-231-99958116-retry-exec-verdict-v3"
        && accepted["phase"]=="actor-rehearsal"
        && accepted["accepted"]==true && accepted["production_actor_qualified"]==true
        && accepted["unit"]=="horizon-qualify-231-99958116-actor-rehearsal-retry-dec13-v3.service"
        && accepted["profile"]==view["profile"] && accepted["same_pid_exec"]==true
        && accepted["scope_confirmation"]==profile["scope_confirmation"]
        && accepted["rejection_source"]==view["rejection_source"]
        && accepted["parent_view"]==json!(Bound::new(PARENT_VIEW,PARENT_VIEW_SHA))
        && accepted["previous_actor"]==json!(Bound::new(ORIGINAL,ORIGINAL_SHA))
        && accepted["actor"]==json!(Bound::new(Path::new(STATE).join("production-v3/startup.py"),ACTOR_SHA))
        && accepted["production_sources"]["startup.py"]==ACTOR_SHA
        && accepted["node_exec_binding"]==view["node_exec_binding"]
        && accepted["image_seal"]==view["image_seal"] && accepted["parent_sha256"]==view["parent_sha256"]
        && accepted["source_mounts_noexec"]==true && accepted["parent_view_exec_proven"]==true
        && accepted["producer_drained"]==true && accepted["guard_drained"]==true
        && accepted["mounts_drained"]==true && accepted["replay_started"]==false
        && accepted["worker_started"]==false && accepted["replay_admitted"]==false
        && accepted["publication_authorized"]==false && accepted["parser_exit"]==2
        && accepted["guard_kept_until_physical_drain"]==true
        && accepted["original_view_count"]==18 && accepted["guarded_profile"]==profile["lifecycle"]
        && accepted["invocation_id"].as_str().is_some_and(|i|hex(i,32))
        && accepted["invocation_id"]!=view["invocation_id"]
        && route["parent"]==profile["node"] && route["fields"].as_array().is_some_and(|x|x.len()==13)
        && route["plan_schema"]=="jetstreamer-private-epoch231-adjacent-plan-v1"
        && route["admission_schema"]=="jetstreamer-epoch231-adjacent-admission-v1"
        && route["execution_authorized"]==false && route["plan_opened"]==false,
        "retained231 requires the executed adjacent startup qualification");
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
    ensure!(proof.path==Path::new(STATE).join("preflight.json")
        && proof.sha256==PREFLIGHT_SHA && hex(PREFLIGHT_SHA,64)
        && *reference==Bound::new(Path::new(STATE).join("profile.json"),PROFILE_SHA)
        && receipt["schema"]=="foundation-231-99958116-production-preflight-retry-v3"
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
    ensure!(accepted_ref.path==Path::new(REHEARSAL) && accepted_ref.sha256=="3070b24df3896994e3b025f4e2f1d54ce5013264153fe8f16ea4794476431d42","foreign retry rehearsal");
    let accepted=accepted_ref.sealed()?;
    let old=Bound::new(ORIGINAL,ORIGINAL_SHA).sealed()?;
    ensure!(receipt["parent_view"]==accepted["parent_view"] && receipt["previous_actor"]==accepted["previous_actor"]
        && receipt["scope_confirmation"]==profile["scope_confirmation"]
        && receipt["compiled_parent_route"]==accepted["parent_route"]
        && receipt["production_sources"]==accepted["production_sources"]
        && receipt["production_actor"]==accepted["actor"]
        && old["node_exec_binding"]==view["node_exec_binding"]
        && old["actor"]!=accepted["actor"] && old["invocation_id"]!=accepted["invocation_id"],
        "foreign retry source bindings");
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
    let preflight=Bound::new(Path::new(STATE).join("preflight.json"),PREFLIGHT_SHA).sealed()?;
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
    ensure!(startup["schema"]=="foundation-231-99958116-production-startup-retry-v3"
        && startup["production_sources"]==q["production_sources"]
        && startup["node_exec_binding"]==q["node_exec_binding"]
        && startup["previous_actor"]==q["previous_actor"]
        && startup["parent_view"]==q["parent_view"] && startup["replay_admitted"]==true
        && admission["schema"]=="jetstreamer-epoch231-adjacent-admission-v1"
        && admission["producer_unit"]==UNIT && admission["admitted"]==true
        && admission["replay_admitted"]==true && admission["publication_authorized"]==false
        && guard["receipt_directory"]==format!("{STATE}/guard")
        && b["after"].as_array().is_some_and(|xs|xs.len()==20),
        "retained231 retry startup, plan or guard mismatch");
    for key in ["admission","node_plan"] {
        let r=binding(&startup[key])?;
        ensure!(r.path==Path::new(STATE).join(format!("admitted/{key}.json")),"retry metadata location");
        mount_policy(&mounts,r.path.to_str().context("admitted evidence path")?,false)?;
        let v=fs::metadata(process.join("root").join(r.path.strip_prefix("/")?))?;
        let o=fs::metadata(&r.path)?;
        ensure!((v.dev(),v.ino())==(o.dev(),o.ino()) && v.uid()==0 && v.gid()==1000
            && v.mode()&0o7777==0o440,"retry metadata mount identity");
    }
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
    fn retry_rejects_a_different_source_profile_or_incomplete_parent() {
        let p:Value=serde_json::from_slice(CONTRACT).unwrap();
        assert_eq!(p["schema"],"foundation-231-99958116-retained-retry-candidate-v2");
        assert!(closed_parent_view(&Value::Null,&p).is_err());
        assert!(production_acceptance(&Value::Null,&Value::Null,&p).is_err());
        assert!(hex(PREFLIGHT_SHA,64));
    }
    #[test] #[ignore="requires root sealed real production actor acceptance and preflight, no payload scan"]
    fn retained_231_99958116_actual_preflight_requires_production_qualification() {
        let proof=focused::RETAINED_99958116_RETRY_231.preflight().unwrap().sealed().unwrap();
        let profile:Value=serde_json::from_slice(CONTRACT).unwrap();
        let view=Bound::new(PARENT_VIEW,PARENT_VIEW_SHA).sealed().unwrap();
        let acceptance=binding(&proof["production_namespace_qualification"]).unwrap().sealed().unwrap();
        production_acceptance(&acceptance,&view,&profile).unwrap();
        assert!(production_acceptance(&view,&view,&profile).is_err());
        for key in ["previous_actor","parent_view","actor","node_exec_binding","guarded_profile","production_sources",
                    "parent_route","guard_kept_until_physical_drain","parser_exit","invocation_id","producer_drained"] {
            let mut bad=acceptance.clone();bad[key]=Value::Null;
            assert!(production_acceptance(&bad,&view,&profile).is_err(),"{key}");
        }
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
