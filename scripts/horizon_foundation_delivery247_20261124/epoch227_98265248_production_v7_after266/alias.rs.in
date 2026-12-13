//! E227 V7 complete mount proof, retaining the original V4 denial independently.
use super::*;
const VISIBLE: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1";
const HOST: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7";
const OLD_HOST: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v4";
const DIRS: [&str; 3] = ["", "state", "output"];
const KEYS: [&str; 5] = ["device", "inode", "birth", "mount_id", "unique_mount_id"];
fn flag(row: &Value, field: &str, wanted: &str) -> bool {
    row[field].as_array().is_some_and(|v| v.iter().any(|x| x == wanted))
}
fn source(row: &Value, path: &Path) -> Result<PathBuf> {
    ensure!(row["filesystem"] == "ext4" && row["device"] == "259:1", "foreign E227 backing filesystem");
    let target = Path::new(text(row, "target")?);
    let root = Path::new(text(row, "root")?);
    ensure!(target.is_absolute() && root.is_absolute()
        && !target.components().chain(root.components()).any(|c| c == std::path::Component::ParentDir), "relative E227 mount");
    Ok(root.join(path.strip_prefix(target)?))
}
fn directories(dirs: &Value) -> Result<()> {
    ensure!(dirs.as_object().context("E227 alias directories")?.len() == 3, "missing E227 directories");
    let mut inodes = std::collections::BTreeSet::new();
    for key in DIRS {
        let p = &dirs[key];
        ensure!(p.as_object().context("E227 directory pin")?.len() == KEYS.len()
            && p["device"] == 66_305 && num(p,"inode")? > 0
            && num(p,"mount_id")? > 0 && num(p,"unique_mount_id")? > 0
            && p["birth"].as_array().is_some_and(|v| v.len()==2 && v[0].as_u64().is_some_and(|n|n>0) && v[1].as_u64().is_some_and(|n|n<1_000_000_000))
            && p["mount_id"] == dirs[""]["mount_id"]
            && p["unique_mount_id"] == dirs[""]["unique_mount_id"]
            && inodes.insert(num(p,"inode")?), "invalid E227 directory or mount identity");
    }
    Ok(())
}
fn proof_at(anchor: &Value, checked: &Value, host_path: &str) -> Result<()> {
    ensure!(anchor["visible"] == VISIBLE && anchor["backing"] == host_path, "foreign E227 private alias roots");
    let old=&anchor["original_host"]; let fresh=&anchor["backing_host"];let seen=&checked["visible_descriptors"];
    for dirs in [old,fresh,seen] { directories(dirs)?; }
    ensure!(old[""]["inode"]==81_835_248 && old["state"]["inode"]==81_835_249 && old["output"]["inode"]==81_835_252
        && old[""]["birth"]==json!([1797136359_u64,477677321]) && old["output"]["birth"]==old[""]["birth"], "original E227 retained inodes changed");
    for key in DIRS {
        ensure!(DIRS.iter().all(|p| old[*p]["inode"] != fresh[key]["inode"])
            && ["device","inode","birth"].iter().all(|p|seen[key][*p]==fresh[key][*p])
            && ["mount_id","unique_mount_id"].iter().all(|p|old[key][*p]==fresh[key][*p] && fresh[key][*p]!=seen[key][*p]),
            "E227 private alias is not the distinct fresh host backing");
    }
    let ns=&checked["mount_namespace"];let hostns=&anchor["host_namespace"];
    for v in [ns,hostns] {ensure!(v.as_object().context("E227 namespace pin")?.len()==2 && num(v,"device")?>0 && num(v,"inode")?>0,"bad E227 namespace pin");}
    ensure!(ns != hostns,"E227 private mount namespace is the host namespace");
    let host=&anchor["host_mount"];let alias=&checked["alias"];let readonly=&checked["readonly_backing"];
    let path=Path::new(host_path);let expected=source(host,path)?;
    ensure!(anchor["source"]==json!(expected) && source(host,Path::new(VISIBLE))? != expected
        && host["mount_id"]==fresh[""]["mount_id"] && flag(host,"flags","rw")
        && alias["target"]==VISIBLE && source(alias,Path::new(VISIBLE))?==expected
        && alias["root"]==anchor["source"] && alias["mount_id"]==seen[""]["mount_id"]
        && alias["source"]==host["source"] && flag(alias,"flags","rw") && flag(alias,"flags","noexec") && !flag(alias,"flags","ro")
        && alias["optional"].as_array().is_some_and(|v|v.iter().all(|x|x.as_str().is_some_and(|s|!["shared:","master:","propagate_from:"].iter().any(|prefix|s.starts_with(prefix)))))
        && source(readonly,path)?==expected && readonly["source"]==alias["source"]
        && flag(readonly,"flags","ro") && !flag(readonly,"flags","rw"), "E227 private alias access or mount source changed");
    Ok(())
}
pub(super) fn generation(profile: &Value, previous: &Value) -> Result<()> {
    let prerequisite=json!({"path":super::PREREQS,"sha256":"be38dd5344c40df64bb8287dabcb8073391e90c78a16ee1c1d24adfc0cb57c0e"});
    ensure!(profile["unit"]==RETAINED_98265248_V7.unit && profile["run_root"]==HOST && profile["visible_root"]==VISIBLE
        && previous["unit"]=="horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service"
        && previous["run_root"]==OLD_HOST && previous["visible_root"]==VISIBLE
        && profile["prerequisites"]==prerequisite && profile["alias_generation"]==json!({
            "source_unit":previous["unit"],"source_host":OLD_HOST,"unit":RETAINED_98265248_V7.unit,
            "host":HOST,"visible":VISIBLE,"preserved_eof_prerequisites":prerequisite,
            "failed_inert":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v4-inert-startup-alias-failure-dec13-v1/failure.json",
                "sha256":"d102503f63aa7fcd9751d91c34373df80f53f5872979c08cc1da023c716369d7"},
            "failed_scratch_inert":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v5-inert-startup-alias-failure-dec13-v1/failure.json","sha256":"16aacafcde3501d6b81f1b42bff91fa54bd65982a46b63a253835b96fd3ee957"},
            "failed_guard_inert":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v6-inert-startup-guard-failure-dec13-v1/failure.json","sha256":"afe972c3c3f7200c7f589f3d4e7019dada3cea3442ffce5e38ae2f20e2bf5522"},
            "readonly_backing":true,"noexec_backing":true,"writable_view_count":1,"undeclared_writable_views_allowed":false}),
        "E227 V7 generation erased or substituted its V4 prerequisite and failed inert fixture");
    Ok(())
}
fn unescape(value: &str) -> String {
    value.replace("\\040"," ").replace("\\011","\t").replace("\\012","\n").replace("\\134","\\")
}
fn mountinfo(raw: &str) -> Result<Value> {
    let mut rows=Vec::new();let mut ids=std::collections::BTreeSet::new();
    for line in raw.lines() {
        let (left,right)=line.split_once(" - ").context("E227 malformed mountinfo separator")?;
        let a:Vec<_>=left.split_whitespace().collect();let b:Vec<_>=right.split_whitespace().collect();
        ensure!(a.len()>=6 && b.len()>=3,"E227 truncated mountinfo row");
        let id:u64=a[0].parse()?;let parent:u64=a[1].parse()?;
        ensure!(id>0 && ids.insert(id),"E227 duplicate mountinfo ID");
        rows.push(json!({"mount_id":id,"parent_id":parent,"device":a[2],"root":unescape(a[3]),
            "target":unescape(a[4]),"flags":a[5].split(',').collect::<Vec<_>>(),"optional":a[6..].to_vec(),
            "filesystem":b[0],"source":unescape(b[1])}));
    }
    ensure!(!rows.is_empty(),"E227 empty mountinfo");
    Ok(json!(rows))
}
fn covering<'a>(rows: &'a [Value], path: &Path) -> Result<&'a Value> {
    let mut candidates=Vec::new();
    for row in rows {
        let target=Path::new(text(row,"target")?);
        if path.starts_with(target) {candidates.push((target.components().count(),row));}
    }
    let depth=candidates.iter().map(|(d,_)|*d).max().context("E227 uncovered mount path")?;
    let found:Vec<_>=candidates.iter().filter(|(d,_)|*d==depth).collect();
    ensure!(found.len()==1,"E227 ambiguous deepest mount");
    Ok(found[0].1)
}
fn exact<'a>(rows: &'a [Value], path: &str) -> Result<&'a Value> {
    let found:Vec<_>=rows.iter().filter(|row|row["target"]==path).collect();
    ensure!(found.len()==1,"E227 missing or duplicate exact mount {path}");
    Ok(found[0])
}
fn readonly(row: &Value) -> bool {flag(row,"flags","ro") && flag(row,"flags","noexec") && !flag(row,"flags","rw")}
fn complete(anchor: &Value, checked: &Value) -> Result<()> {
    let table=checked["complete_mount_table"].as_array().context("E227 complete mount table missing")?;
    let inputs=checked["declared_inputs"].as_array().context("E227 declared inputs missing")?;
    ensure!(!table.is_empty() && table.iter().any(|r|r["target"]=="/"),"E227 root mount missing");
    let mut ids=std::collections::BTreeSet::new();let mut targets=std::collections::BTreeSet::new();
    ensure!(inputs.len()==7,"E227 needs seven readonly inputs");
    for input in inputs {
        let target=text(input,"target")?;
        ensure!(Path::new(target).is_absolute() && !Path::new(target).components().any(|c|c==std::path::Component::ParentDir) && targets.insert(target),"E227 foreign or duplicate declared input");
        ensure!(readonly(exact(table,target)?),"E227 input is writable or executable");
    }
    let alias=exact(table,VISIBLE)?;
    ensure!(*alias==checked["alias"] && *covering(table,Path::new(HOST))?==checked["readonly_backing"]
        && readonly(&checked["readonly_backing"]),"E227 alias/backing proof differs from complete table");
    for name in DIRS {ensure!(covering(table,&Path::new(VISIBLE).join(name))?==alias,"E227 directory hidden by another mount");}
    let scratch_path=Path::new(VISIBLE).join("scratch");
    let scratch=exact(table,scratch_path.to_str().context("E227 scratch path")?)?;
    ensure!(scratch["filesystem"]=="tmpfs" && scratch["root"]=="/"
        && scratch["source"]=="foundation-227-v7-private-scratch" && table.iter().filter(|r|r["device"]==scratch["device"]).count()==1
        && ["rw","nosuid","nodev"].iter().all(|f|flag(scratch,"flags",f))
        && !flag(scratch,"flags","ro") && !flag(scratch,"flags","noexec"),"E227 scratch mount access changed");
    let indexes=Path::new(VISIBLE).join("ledger/compact-indexes");
    ensure!(readonly(exact(table,indexes.to_str().context("E227 index directory")?)?),"E227 compact-index parent lost readonly/noexec");
    let source_path=Path::new(text(anchor,"source")?);
    for row in table {
        ensure!(row.as_object().context("E227 table row")?.len()==9 && num(row,"mount_id")?>0
            && ids.insert(num(row,"mount_id")?) && row["parent_id"].as_u64().is_some(),"E227 invalid or duplicate mount identity");
        for key in ["flags","optional"] {
            ensure!(row[key].as_array().is_some_and(|v|v.iter().all(|x|x.as_str().is_some())),"E227 invalid mount flags");
        }
        let target=Path::new(text(row,"target")?);let root=Path::new(text(row,"root")?);
        ensure!(target.is_absolute() && root.is_absolute() && !target.components().chain(root.components()).any(|c|c==std::path::Component::ParentDir),"E227 noncanonical mount path");
        ensure!(row["optional"].as_array().unwrap().iter().all(|v|!["shared:","master:","propagate_from:"].iter().any(|p|v.as_str().unwrap().starts_with(p))),"E227 mount propagates outside private namespace");
        if row==alias {continue;}
        if target.starts_with(VISIBLE) && row!=scratch {
            ensure!((targets.contains(text(row,"target")?) || target==indexes) && readonly(row),"E227 undeclared writable/private subtree mount");
        }
        if target.starts_with(HOST) || (row["device"]==alias["device"] && root.starts_with(source_path)) {
            ensure!(readonly(row),"E227 extra writable or executable backing view, including hidden mounts");
        }
    }
    Ok(())
}
pub(super) fn proof(anchor: &Value, checked: &Value) -> Result<()> {
    proof_at(anchor,checked,HOST)?;
    complete(anchor,checked)
}
fn observation(alias: &Value, inputs: &Value, pid: u64, path: &Path) -> Result<()> {
    let seen=evidence(&alias["observation"],path)?;
    ensure!(pid>1 && seen["producer_pid"]==pid && seen["anchor"]==alias["anchor"]
        && seen["declared_inputs"]==*inputs && alias["proof"]["declared_inputs"]==*inputs
        && seen["mount_namespace"]==alias["proof"]["mount_namespace"]
        && seen["visible_descriptors"]==alias["proof"]["visible_descriptors"]
        && seen["mount_table"]==alias["proof"]["complete_mount_table"]
        && mountinfo(text(&seen,"mountinfo")?)?==seen["mount_table"],"E227 alias proof is not its exact captured raw mount observation");
    Ok(())
}

fn evidence(reference: &Value, path: &Path) -> Result<Value> {
    let r=binding(reference)?;
    ensure!(r.path==path,"foreign E227 alias receipt");
    r.sealed()
}
pub(super) fn private_propagation(proof: &Value, anchor: &Value, alias: &Value) -> Result<()> {
    ensure!(proof["schema"]=="foundation-227-private-root-propagation-v1"
        && proof["host_mount_namespace"]==anchor["host_namespace"]
        && proof["private_mount_namespace"]==alias["mount_namespace"]
        && proof["host_mount_namespace"]!=proof["private_mount_namespace"]
        && proof["root_flags"]==((1_u64<<14)|(1_u64<<18)) && proof["root_propagation_private"]==true,
        "E227 missing private propagation bootstrap");
    let table=proof["mounts"].as_array().context("E227 private mount table")?;
    ensure!(!table.is_empty() && table.iter().any(|row|row["target"]=="/"),"missing E227 root mount");
    for row in table {
        let flags=row["optional"].as_array().context("E227 mount propagation flags")?;
        ensure!(flags.iter().all(|f|f.as_str().is_some_and(|s|!["shared:","master:","propagate_from:"].iter().any(|prefix|s.starts_with(prefix)))),
            "E227 private mount propagates to another namespace");
    }
    Ok(())
}

pub(super) fn denial(drain: &Value) -> Result<()> {
    let root=Path::new(super::DENIAL).parent().context("E227 denial root")?;
    let proof=evidence(&drain["private_propagation"],&root.join("bootstrap-proof/private.json"))?;
    let witnessed=evidence(&drain["alias"],&root.join("verified-alias.json"))?;
    let anchor=evidence(&witnessed["anchor"],&root.join("backing.json"))?;
    ensure!(witnessed["scope"]==drain["scope"] && witnessed["invocation"]==drain["invocation"]
        && witnessed["private_propagation"]==drain["private_propagation"]
        && proof["scope_sha256"]==drain["scope"]["sha256"] && proof["backing_sha256"]==witnessed["anchor"]["sha256"]
        && proof["invocation"]==drain["invocation"] && proof["boot_id"]==drain["boot_id"] && num(&proof,"pid")?>1,
        "E227 private propagation belongs to another fixture");
    proof_at(&anchor,&witnessed["proof"],OLD_HOST)?;
    private_propagation(&proof,&anchor,&witnessed["proof"])
}

fn bootstrap(profile: &Value, alias: &Value, layout: &Value, reference: &Value, purpose: &str, root: &Path) -> Result<()> {
    let plan=evidence(reference,&root.join("scratch-bootstrap-plan.json"))?;
    let helper=binding(&profile["scratch_bootstrap"])?;
    ensure!(helper.path==Path::new(super::TOOLS).join("scratch_bootstrap.py"),"E227 foreign private scratch bootstrap");
    helper.bytes(false)?;
    ensure!(plan["schema"]=="foundation-227-v7-private-scratch-bootstrap-v1" && plan["purpose"]==purpose
        && plan["unit"]==RETAINED_98265248_V7.unit && plan["host"]==HOST && plan["visible"]==VISIBLE
        && plan["layout"]==*layout && plan["alias_anchor"]==alias["anchor"] && plan["inputs"]==profile["inputs"]
        && plan["runner"]==profile["runner"] && plan["bootstrap"]==profile["scratch_bootstrap"]
        && plan["publication_authorized"]==false && hex(&text(&plan,"boot_id")?.replace('-',""),32)
        && plan["scratch"]==json!({"target":Path::new(VISIBLE).join("scratch"),"source":"foundation-227-v7-private-scratch",
            "filesystem":"tmpfs","flags":6,"options":"size=171798691840,nr_inodes=1048576,mode=0700,uid=1000,gid=1000,noswap"}),
        "E227 scratch bootstrap changed its sealed layout, runner or restrictions");
    let runner=evidence(&plan["runner_plan"],&root.join("runner-plan.json"))?;
    ensure!(runner["schema"]=="foundation-epoch227-checkpoint-98265248-retained-startup-v7"
        && runner["unit"]==RETAINED_98265248_V7.unit && runner["run_root"]==VISIBLE && runner["startup_seconds"]==90,
        "E227 scratch bootstrap would execute a foreign runner plan");
    if purpose=="production" {ensure!(runner["argv"]==profile["argv"] && runner["node_sha256"]==profile["node"]["sha256"],"E227 production scratch bootstrap changed node command");}
    Ok(())
}
pub(super) fn fixture(profile: &Value, fixture: &Value) -> Result<Value> {
    let root=Path::new(super::FIXTURE);
    let alias=evidence(&fixture["private_alias"],&root.join("private-alias.json"))?;
    let layout=evidence(&fixture["fixture_layout"],&root.join("fixture-layout.json"))?;
    ensure!(alias["unit"]==RETAINED_98265248_V7.unit && alias["invocation"]==fixture["invocation"]
        && alias["anchor"]==layout["alias_anchor"] && alias["prerequisites"]==profile["prerequisites"]
        && alias["publication_authorized"]==false && layout["root"]==HOST && layout["visible_root"]==VISIBLE
        && layout["inputs"]==profile["inputs"],
        "E227 startup alias lineage changed");
    proof(&alias["anchor"],&alias["proof"])?;
    observation(&alias,&profile["inputs"],num(&fixture["release"]["producer"],"main_pid")?,&root.join("private-alias-observation.json"))?;
    bootstrap(profile,&alias,&fixture["fixture_layout"],&fixture["scratch_bootstrap"],"inert",root)?;
    Ok(alias)
}
pub(super) fn registration(launch: &Value) -> Result<Value> {
    let profile=binding(&launch["profile"])?.sealed()?;
    let inert=binding(&profile["startup_fixture"])?.sealed()?;
    let initial=fixture(&profile,&inert)?;
    let alias=evidence(&launch["private_alias"],&Path::new(RETAINED_98265248_V7.state).join("private-alias.json"))?;
    ensure!(alias["unit"]==RETAINED_98265248_V7.unit && alias["invocation"]==launch["invocation_id"]
        && alias["main_pid"]==launch["main_pid"] && alias["anchor"]==initial["anchor"]
        && alias["prerequisites"]==profile["prerequisites"] && alias["publication_authorized"]==false,
        "E227 production alias belongs to another launch");
    proof(&alias["anchor"],&alias["proof"])?;
    observation(&alias,&profile["inputs"],num(launch,"main_pid")?,&Path::new(RETAINED_98265248_V7.state).join("private-alias-observation-initial.json"))?;
    for phase in ["before-release","registration"] {
        let mut current=alias.clone();current["observation"]=launch["alias_observations"][phase].clone();
        observation(&current,&profile["inputs"],num(launch,"main_pid")?,&Path::new(RETAINED_98265248_V7.state).join(format!("private-alias-observation-{phase}.json")))?;
    }
    bootstrap(&profile,&alias,&inert["fixture_layout"],&launch["scratch_bootstrap"],"production",Path::new(RETAINED_98265248_V7.state))?;
    let plan=binding(&launch["guard_plan"])?.sealed()?;
    let split=&plan["epoch227_split_storage"];
    let back=&alias["anchor"]["backing_host"];
    ensure!(split["scope"]["mount_namespace_inode"]==alias["proof"]["mount_namespace"]["inode"]
        && ["device","inode","birth"].iter().all(|k|split["home_run_root"][*k]==back[""][*k]
            && split["scope"]["home_output"][*k]==back["output"][*k]), "E227 guard is not protecting the private alias");
    Ok(alias)
}
pub(super) fn live(launch: &Value) -> Result<()> {
    let alias=registration(launch)?;
    let pid=num(launch,"main_pid")?;
    let process=PathBuf::from(format!("/proc/{pid}"));
    let status=fs::read_to_string(process.join("status"))?;
    let fields:std::collections::BTreeMap<_,_>=status.lines().filter_map(|r|r.split_once(':')).collect();
    for key in ["Uid","Gid"] {ensure!(fields.get(key).context("E227 missing dropped UID/GID")?.split_whitespace().collect::<Vec<_>>()==vec!["1000";4],"E227 bootstrap did not drop UID/GID");}
    ensure!(fields.get("Groups").context("E227 missing groups")?.trim().is_empty()
        && fields.get("NoNewPrivs").context("E227 no-new-privileges")?.trim()=="1","E227 bootstrap retained groups or privilege gain");
    for key in ["CapInh","CapPrm","CapEff","CapBnd","CapAmb"] {ensure!(u64::from_str_radix(fields.get(key).context("E227 missing capability field")?.trim(),16)?==0,"E227 bootstrap retained capabilities");}
    let ns=fs::metadata(process.join("ns/mnt"))?;
    ensure!(ns.ino()==num(&alias["proof"]["mount_namespace"],"inode")?
        && ns.dev()==num(&alias["proof"]["mount_namespace"],"device")?, "E227 alias namespace changed");
    for key in DIRS {
        for (path,expected) in [(Path::new(HOST).join(key), &alias["anchor"]["backing_host"][key]),
            (Path::new(VISIBLE).join(key),&alias["anchor"]["original_host"][key]),
            (process.join("root").join(VISIBLE.trim_start_matches('/')).join(key),&alias["proof"]["visible_descriptors"][key])] {
            let meta=fs::metadata(path)?;
            ensure!(meta.is_dir() && meta.dev()==num(expected,"device")? && meta.ino()==num(expected,"inode")?, "E227 host/private directory identity changed");
        }
    }
    // Recheck the complete table independently of the historical guard, whose
    // accepted policy remains unchanged. The guard retains its descriptor checks.
    ensure!(mountinfo(&fs::read_to_string(process.join("mountinfo"))?)?==alias["proof"]["complete_mount_table"],"E227 live mount table changed after registration");
    ensure!(process_ticks(pid)?==num(launch,"process_start_ticks")?,"E227 producer changed during alias check");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_98265248_v7_rejects_shared_root_propagation_before_alias_credit() {
        let sample: Value=serde_json::from_str(include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/alias-fixture.json")).unwrap();
        let anchor=&sample["anchor"];let alias=&sample["proof"];
        let good=json!({"schema":"foundation-227-private-root-propagation-v1",
            "host_mount_namespace":anchor["host_namespace"],"private_mount_namespace":alias["mount_namespace"],
            "root_flags":(1_u64<<14)|(1_u64<<18),"root_propagation_private":true,"mounts":[{"target":"/","optional":[]}]});
        private_propagation(&good,anchor,alias).unwrap();
        for (field,value) in [("private_mount_namespace",anchor["host_namespace"].clone()),
             ("host_mount_namespace",alias["mount_namespace"].clone()),("root_flags",json!(0)),
             ("root_propagation_private",json!(false)),("mounts",json!([]))] {
            let mut bad=good.clone();bad[field]=value;assert!(private_propagation(&bad,anchor,alias).is_err());
        }
        for flag in ["shared:1","master:1","propagate_from:1"] {
            let mut bad=good.clone();bad["mounts"][0]["optional"]=json!([flag]);assert!(private_propagation(&bad,anchor,alias).is_err());
        }
    }
    #[test]
    fn retained_98265248_v7_private_alias_rejects_original_host_and_foreign_mounts() {
        let good: Value=serde_json::from_str(include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/alias-fixture.json")).unwrap();
        proof(&good["anchor"],&good["proof"]).unwrap();
        for (key,value) in [
            ("/anchor/visible",json!(HOST)),("/anchor/backing",json!(VISIBLE)),
            ("/anchor/original_host/state/inode",json!(1)),("/anchor/original_host/output/birth",json!([1,2])),
            ("/anchor/backing_host//inode",json!(81835248)),("/anchor/source",json!(VISIBLE)),
            ("/anchor/host_mount/filesystem",json!("tmpfs")),("/anchor/host_mount/mount_id",json!(102)),
            ("/proof/visible_descriptors/state/birth",json!([1,0])),("/proof/visible_descriptors//device",json!(1)),
            ("/proof/visible_descriptors/output/mount_id",json!(110)),("/proof/visible_descriptors//unique_mount_id",json!(1101)),
            ("/proof/mount_namespace/inode",json!(1000)),("/proof/readonly_backing/flags",json!(["rw"])),
            ("/proof/alias/root",json!(VISIBLE)),("/proof/alias/flags",json!(["rw"])),
            ("/proof/alias/flags",json!(["ro","noexec"])),("/proof/alias/optional",json!(["shared:34"])),
            ("/proof/alias/optional",json!(["master:34"])),("/proof/alias/optional",json!(["propagate_from:34"])),
            ("/proof/alias/source",json!("/dev/other")),("/proof/alias/mount_id",json!(205)),
        ] {
            let mut bad=good.clone();*bad.pointer_mut(key).unwrap()=value;
            assert!(proof(&bad["anchor"],&bad["proof"]).is_err(),"accepted {key}");
        }
    }
    #[test]
    fn retained_98265248_v7_complete_table_rejects_hidden_writable_and_missing_mounts() {
        let good: Value=serde_json::from_str(include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/alias-fixture.json")).unwrap();
        proof(&good["anchor"],&good["proof"]).unwrap();
        for (index,field,value) in [(1,"flags",json!(["ro"])),(1,"flags",json!(["rw","noexec"])),
            (3,"flags",json!(["rw","noexec"])),(3,"flags",json!(["ro"])),
            (10,"flags",json!(["rw","nosuid","nodev","noexec"])),(10,"filesystem",json!("ext4")),
            (0,"optional",json!(["shared:1"])),(0,"mount_id",json!(102))] {
            let mut bad=good.clone();bad["proof"]["complete_mount_table"][index][field]=value;
            assert!(proof(&bad["anchor"],&bad["proof"]).is_err(),"accepted row {index} {field}");
        }
        for index in [0,1,2,3,10] {
            let mut bad=good.clone();bad["proof"]["complete_mount_table"].as_array_mut().unwrap().remove(index);
            assert!(proof(&bad["anchor"],&bad["proof"]).is_err(),"accepted missing row {index}");
        }
        for (target,root) in [("/hidden",HOST),("/hidden/child",&format!("{HOST}/state")),
            (&format!("{VISIBLE}/undeclared"),"/another") ] {
            let mut bad=good.clone();let mut row=bad["proof"]["alias"].clone();
            row["mount_id"]=json!(499);row["target"]=json!(target);row["root"]=json!(root);
            bad["proof"]["complete_mount_table"].as_array_mut().unwrap().push(row.clone());
            assert!(proof(&bad["anchor"],&bad["proof"]).is_err());
            // A readonly overmount must not erase the hidden writable view.
            row["mount_id"]=json!(500);row["flags"]=json!(["ro","noexec"]);
            bad["proof"]["complete_mount_table"].as_array_mut().unwrap().push(row);
            assert!(proof(&bad["anchor"],&bad["proof"]).is_err());
        }
    }
    #[test]
    fn retained_98265248_v7_mountinfo_is_lossless_and_historical_denial_stays_v4() {
        let raw="1 0 259:1 /source\\040name /target\\134040name ro,noexec - ext4 /dev/test rw\n";
        let parsed=mountinfo(raw).unwrap();
        assert_eq!(parsed[0]["root"],"/source name");assert_eq!(parsed[0]["target"],"/target\\040name");
        for bad in ["", "1 0 truncated", &(raw.to_owned()+raw)] {assert!(mountinfo(bad).is_err());}
        let sample=include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/alias-fixture.json");
        let mut old:Value=serde_json::from_str(&sample.replace(HOST,OLD_HOST)).unwrap();
        old["proof"]["readonly_backing"]["flags"]=json!(["ro"]);
        proof_at(&old["anchor"],&old["proof"],OLD_HOST).unwrap();
        assert!(proof(&old["anchor"],&old["proof"]).is_err());
        old["proof"]["alias"]["flags"]=json!(["rw"]);
        assert!(proof_at(&old["anchor"],&old["proof"],OLD_HOST).is_err());
    }
    #[test]
    fn retained_98265248_v7_generation_requires_original_eof_and_failed_inert() {
        let previous=json!({"unit":"horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service","run_root":OLD_HOST,"visible_root":VISIBLE});
        let prerequisite=json!({"path":super::super::PREREQS,"sha256":"be38dd5344c40df64bb8287dabcb8073391e90c78a16ee1c1d24adfc0cb57c0e"});
        let profile=json!({"unit":RETAINED_98265248_V7.unit,"run_root":HOST,"visible_root":VISIBLE,"prerequisites":prerequisite,
            "alias_generation":{"source_unit":previous["unit"],"source_host":OLD_HOST,"unit":RETAINED_98265248_V7.unit,"host":HOST,"visible":VISIBLE,
                "preserved_eof_prerequisites":prerequisite,"failed_inert":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v4-inert-startup-alias-failure-dec13-v1/failure.json","sha256":"d102503f63aa7fcd9751d91c34373df80f53f5872979c08cc1da023c716369d7"},
                "failed_scratch_inert":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v5-inert-startup-alias-failure-dec13-v1/failure.json","sha256":"16aacafcde3501d6b81f1b42bff91fa54bd65982a46b63a253835b96fd3ee957"},
            "failed_guard_inert":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v6-inert-startup-guard-failure-dec13-v1/failure.json","sha256":"afe972c3c3f7200c7f589f3d4e7019dada3cea3442ffce5e38ae2f20e2bf5522"},
            "readonly_backing":true,"noexec_backing":true,"writable_view_count":1,"undeclared_writable_views_allowed":false}});
        generation(&profile,&previous).unwrap();
        for (key,value) in [("host",json!(OLD_HOST)),("source_unit",json!(RETAINED_98265248_V7.unit)),("failed_inert",json!(null)),
            ("writable_view_count",json!(2)),("noexec_backing",json!(false)),("preserved_eof_prerequisites",json!({}))] {
            let mut bad=profile.clone();bad["alias_generation"][key]=value;assert!(generation(&bad,&previous).is_err());
        }
        let mut bad=previous.clone();bad["run_root"]=json!(HOST);assert!(generation(&profile,&bad).is_err());
    }

}
