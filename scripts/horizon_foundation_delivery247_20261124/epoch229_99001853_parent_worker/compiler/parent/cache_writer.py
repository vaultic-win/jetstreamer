"""Authenticate the last E229 cache writer and reconcile overwritten products."""
import hashlib
import json
from pathlib import Path
import re

V=Path("/var/lib/jetstreamer")
KIT=V/"horizon229-98994104-bank98989675-parent-build-dec12-v1"
OLD_ROOT=Path("/home/ubuntu/.jetstreamer-private/foundation229-sixth-core-v1000-dec12")
UNIT="qa-foundation-229-98994104-bank98989675-parent-build-dec12-v1.service"
POST_SCOPE="foundation229-98994104-bank98989675-parent-readback-v1.scope"
REV="2c41352a89e42f26d0ee0a344e36763aa760de70"
IID="b658b0b49d884a6285baabaec5b52130"
DRAIN=dict(path=str(KIT/"verified-drain.json"),sha256="a173a20b01efc85c61ea95850c21fdbd8fc782b8c521fd0c6190d8885a1ba79e")
CONFIRMED=dict(path=str(KIT/"postexit-confirmed.json"),sha256="85968538cba025c979a5706f3949a092766734e1ef29ca9268a6bb78a3c2f4d7")
WORKER="ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f"
PARENT="e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27"
FEATURE="epoch229-hourly-window-98994104-bank98989675-qualification"
UUID="18b83d44-9ccc-56d0-b61a-3904f54390b8"
IMAGE=V/"horizon229-98994104-bank98989675-cargo-clone-dec12-v1/target.raw"
IDENTITY=dict(path=str(IMAGE),device=66305,inode=73549144,bytes=12<<30,mode=0o100600,uid=0,gid=0,links=1)
BEFORE=IDENTITY|dict(allocated_bytes=5815234560,mtime_ns=1797087910309070392,ctime_ns=1797087910309070392)
AFTER=IDENTITY|dict(allocated_bytes=5905739776,mtime_ns=1797093683755316841,ctime_ns=1797093683755316841)
INVENTORY=dict(files_checked=1852,cargo_files=1840,updated_paths=66,
               map_sha256="5f5d910f633c150d3300e3ec912b4b1c68921ff7e831e54f2e92b31f2bd018a4")
ORIGINAL="8c30232371a1c18ecea06ee2f4ceccb0857e7b314001935f83bdcb20858394d1"
WRITTEN="a79658ce5aecdc0e60d5422b5d09ac1896028efcb37fabe59931ab7b9602ef04"
ARTIFACTS={
    "target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib":
        "1b6069ee68a75fcbcad8ce3b6848bba64164aba837dbf3b303e61dd47e756217",
    "target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta":
        "f25ccb0ebbaf8e92c1748d88915c275649ea6d7ca7fef0eedbf3c3b6cb58e311"}
SCHEMA="historical-runtime/protocol-schema/src/lib.rs"
ALIAS="historical-runtime/protocol-current/../protocol-schema/src/lib.rs"


def digest(files):
    return hashlib.sha256(json.dumps(files,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def image_fields(image,drain):
    assert image==AFTER|dict(filesystem_uuid=UUID)
    assert drain["postexit_image_identity"]==AFTER and drain["image_filesystem_uuid"]==UUID
    assert drain["target_image_postexit_allocated_bytes"]==AFTER["allocated_bytes"]
    assert drain["invocation"]==IID and drain["unit"]==UNIT
    cursor=dict(x.split("=",1) for x in drain["pid1_success_cursor"].split(";"))
    assert cursor["b"]==drain["boot_id"].replace("-","")
    assert 0<int(cursor["t"],16)*1000-image["mtime_ns"]<1_000_000_000
    return True


def products(latest,build,manifest,source):
    assert len(manifest)==997 and sum(r["fresh"] for r in manifest)==latest["previous_slice_artifacts_reused"]==961
    files={}
    def add(name,value):
        assert str(Path(name))==name and name and not Path(name).is_absolute() and ".." not in Path(name).parts
        assert name not in files and re.fullmatch("[a-f0-9]{64}",value) and int(value,16)
        files[name]=value
    node="path+"+(OLD_ROOT/"jetstreamer-node").as_uri()+"#0.9.0"
    protocol="path+"+(OLD_ROOT/"historical-runtime/protocol-current").as_uri()+"#jetstreamer-historical-protocol-current@0.1.0"
    runtime=[]
    bindings=[]
    for row in manifest:
        assert row["filenames"] and type(row["fresh"]) is bool
        if row["package"]==node:
            assert row["features"]==latest["features"] and not row["fresh"]
            runtime.extend(row["filenames"])
        if row["package"]==protocol:
            assert row["features"]==[] and not row["fresh"]
            bindings.append({r["image_relative_path"]:r["sha256"] for r in row["filenames"]})
        for product in row["filenames"]:
            assert product["image_relative_path"].startswith("target/")
            add(product["image_relative_path"],product["sha256"])
    assert bindings==[ARTIFACTS]
    assert len(files)==latest["unique_cargo_files_rehashed_from_unmounted_ext4"]==1840
    assert dict(image_relative_path="target/release/jetstreamer-node",sha256=PARENT) in runtime
    assert build["parent"]==latest["parent"] and latest["parent"]["sha256"]==PARENT
    add("build-"+IID+".jsonl",latest["cargo_build_stream_sha256"])
    add("target/release/jetstreamer-node.d",latest["cargo_source_depfile_sha256"])
    add(latest["native_build_script_output_image_path"],latest["native_build_script_output_sha256"])
    add("sealed-native/librocksdb.a",source["original_native_rocksdb"]["sha256"])
    assert len(files)==1844 and digest(files)==WRITTEN
    return files


def joined(inherited,written):
    assert len(inherited)==1847 and digest(inherited)==ORIGINAL
    assert len(written)==1844 and digest(written)==WRITTEN
    changed={name for name in inherited.keys()&written.keys() if inherited[name]!=written[name]}
    assert set(ARTIFACTS)<=changed and len(changed)==66
    assert len(inherited.keys()-written.keys())==8
    files=inherited|written
    inventory(files)
    return files


def inventory(files):
    assert len(files)==INVENTORY["files_checked"] and digest(files)==INVENTORY["map_sha256"]
    return dict(INVENTORY)


def readback(files,reader):
    summary=inventory(files)
    for name,expected in files.items():
        assert reader.sha(Path(name))==expected,("cache readback mismatch",name)
    return summary


def metadata(read,inherited,binding):
    d=read(DRAIN)
    assert d["schema"]=="foundation-epoch229-retained-98994104-bank98989675-parent-verified-drain-v1"
    assert d["source_revision"]==REV and not d.get("retained_protocol_dependency")
    assert d["systemd"]==dict(ActiveState="inactive",ControlGroup="",Job="",MainPID="0",Result="success")
    assert d["cgroup_drained"] is d["mount_drained"] is True and d["clean_ext4_check"]
    assert image_fields(AFTER|dict(filesystem_uuid=UUID),d)
    for key,path in (("build","output/build.json"),("launch","launch.json"),("admission","admission.json"),
                     ("original_target_custody","target-custody.json"),("preparation","controls/compiler-manifest.json"),
                     ("parent","output/jetstreamer-node")):
        assert Path(d[key]["path"])==KIT/path
    c=read(d["original_target_custody"])
    assert c==read(d["released_copy"]) and Path(d["released_copy"]["path"])==IMAGE.with_name("custody.json")
    assert d["released_copy"]["sha256"]==d["original_target_custody"]["sha256"]=="c29786a38f9892ea9a6f270a65742bd859bb355e2a574ce48e342d1b9c939bb6"
    assert c["image"]==BEFORE|dict(filesystem_uuid=UUID)
    assert c["boot_id"]==d["boot_id"] and c["donor"]==binding["donor"]
    assert c["cache_readback"]==dict(files_checked=1847,cargo_files=1840,map_sha256=ORIGINAL)
    assert c["consumer_check"]["loops"]==c["consumer_check"]["matching_consumers"]==0
    assert c["original_sha256"]==c["clone_sha256_before_uuid_change"]=="ea64407003ee79d4da2cb81c33fde1ee47eae6c6685d7a2b3930a105d5608a89"
    launch,admission,build,manifest,post=[read(d[k]) for k in ("launch","admission","build","preparation","postexit_admission")]
    confirmed=read(CONFIRMED)
    assert confirmed["verified_drain"]==DRAIN and confirmed["postexit"]==d["postexit_admission"]
    assert confirmed["readback_physically_drained"] and confirmed["readback_pid1_success_cursor"]
    assert post["actual_launch"]==d["launch"] and post["compiler_drained"] is True
    assert post["scope"]==POST_SCOPE and post["scope_iid"]=="d10a4afe7feb46ab9f9b3a87ef4884cb"
    assert post["maximum_seconds"]==180 and confirmed["worker"]==d["worker"] and confirmed["parent"]==d["parent"]
    source=read(build["source_receipt"])
    recipe=manifest["exact_compiler_recipe"]["parent"]
    assert launch["admission"]==d["admission"] and admission["unit"]==UNIT
    owner=launch["owner"]
    assert owner["InvocationID"]==build["invocation_id"]==source["invocation_id"]==IID
    assert owner["ControlGroup"]=="/system.slice/"+UNIT and int(owner["MainPID"])>0
    assert owner["AllowedCPUs"]=="0-3" and admission["cpus"]==[0,1,2,3]
    assert int(owner["MemoryMax"])==admission["hard_memory_bytes"]==28<<30
    assert int(owner["MemorySwapMax"])==admission["swap_bytes"]==0
    assert admission["hard_image_bytes"]==12<<30 and admission["target_image"]==str(IMAGE)
    assert [v for v in launch["command_properties"] if v.startswith("MountImages=")]==[f"MountImages={IMAGE}:/work:nosuid,nodev"]
    assert d["original_target_custody"]==admission["target_custody"]==source["target_custody"]==build["cargo_target_custody"]
    assert d["released_copy"]==admission["released_custody"]
    assert d["preparation"]==admission["manifest"]==source["compiler_manifest"]
    assert source["source"]==build["source"]==admission["revision"]==recipe["commit"]==REV
    assert recipe["cwd"]==manifest["parent_remote_containment"]["clean_worktree"]==str(OLD_ROOT)
    assert manifest["checkout_source_groups"]==source["parent_source_group"]
    group=read(source["parent_source_group"])
    assert group["source_revision"]==REV
    entries={r["file"]:r["sha256"] for r in group["parent_sources"]}
    assert len(entries)==len(group["parent_sources"])==manifest["source_group_counts"]["parent"]==765
    assert len(d["native_registered_checkout_inputs"])==198 and len(d["native_directory_watches"])==3
    assert all(entries[k]==v for k,v in d["native_registered_checkout_inputs"].items())
    assert entries["Cargo.lock"]==source["cargo_lock"]["sha256"]==recipe["cargo_lock"]["sha256"]
    assert source["linker_wrapper"]==admission["linker_wrapper"]
    assert source["linker_wrapper"]["sha256"]==recipe["link_wrapper"]["sha256"]
    assert len(read(source["registry_package_digests"]))==source["registry_packages_verified"]==d["native_registry_packages"]==1171
    assert source["locked_feature_request"]==recipe["feature"]==FEATURE
    assert sorted(recipe["resolved_features"])==source["resolved_node_features"]==d["features"]
    assert len(d["features"])==8
    assert [build["cargo_argv"],*build["test_argv"]]==recipe["argv"]
    assert [v[v.index("--")+1] for v in build["test_argv"]]==d["passed_native_tests"]
    assert set(d["passed_native_tests"])==set(build["tests"]) and len(build["tests"])==3
    for key,text in build["tests"].items():
        assert text.splitlines().count("test "+key+" ... ok")==1 and "1 passed; 0 failed; 0 ignored" in text
    wb=read(admission["worker_binding"])
    assert wb["worker"]==admission["worker"]==build["worker"]==source["worker"]==d["worker"]
    assert wb["worker_drain"]==source["worker_drain"]==build["worker_drain"]==admission["worker_drain"]
    assert wb["worker_invocation"]=="6ce94d94add24b8dbfb227f67b6d53bb" and len(wb["native_tests"])==25
    assert wb["twenty_five_native_fixtures_passed"] and wb["pid1_success_verified"] and wb["mount_drained"] and wb["cgroup_drained"]
    assert build["worker_pin_value"]==d["worker"]["sha256"]==WORKER
    assert d["probe_exit_codes"]=={"correct-worker":0,"wrong-worker":2,"foreign-epoch":2}
    assert build["capability"]==d["capability"] and d["capability"]["terminal_slot"]==98994104
    assert d["capability"]["worker_sha256"]==WORKER
    for row in (d,c,wb,admission,build,post,confirmed):
        assert row["publication_authorized"] is row["replay_admitted"] is False
    written=products(d,build,read(build["cargo_artifacts"]),source)
    files=joined(inherited,written)
    assert all(entries[name]==value for name,value in binding["source_hashes"].items())
    protocol=dict(schema="foundation-229-99001853-cache-protocol-v1",donor=DRAIN,donor_revision=REV,donor_root=str(OLD_ROOT),
                  donor_invocation=IID,donor_source=build["source_receipt"],donor_build=d["build"],
                  donor_source_group=source["parent_source_group"],donor_artifacts={"release":build["cargo_artifacts"]},
                  source_hashes=binding["source_hashes"],original_include_path=str(OLD_ROOT/ALIAS),
                  artifacts=ARTIFACTS,compiler_predecessor=binding)
    return d,files,protocol
