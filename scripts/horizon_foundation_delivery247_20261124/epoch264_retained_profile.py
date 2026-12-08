"""Seal the successor's runtime profile from the guard and exact namespace fixtures."""
import json, os, runpy, stat
from pathlib import Path

base=Path("/var/lib/jetstreamer")
private=Path("/home/ubuntu/.jetstreamer-private")
kit=Path(__file__).resolve().parent
assets=base/"horizon264-114072666-retained-split-fixture-tools-v4"
state=base/"horizon264-114072666-retained-split-v1"
root=private/"qualification-264-114072666-retained-split-v1"
source_dir=base/"horizon264-114072666-retained-source-preparation-v1"
fixture_dir=base/"horizon264-114072666-retained-split-fixture-preflight-v4"
ops=runpy.run_path(str(base/"horizon224-231-retained-overlap-actors-v1/overlap-v16.py"))
ref,bound,seal=(ops[x] for x in ("ref","bound","seal"))

def write_actor_input(path, text):
    with path.open("x") as stream:
        os.fchown(stream.fileno(),0,1000)
        os.fchmod(stream.fileno(),0o440)
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    return ref(path)

def prepare(drain_ref):
    drain=bound(drain_ref)
    assert drain["publication_authorized"] is False
    fixture=bound(drain["fixture"])
    cli=bound(drain["namespace"])
    scope=bound(cli["scope"])
    fit = bound(drain["fit"])
    quoted_build = bound(fit["guard_build"])
    build = bound(quoted_build["build"])
    equivalence = bound(fit["guard_source_equivalence"])
    assert quoted_build["cursor"] and not quoted_build["publication_authorized"]
    assert build["artifacts"]["guard"] == drain["guard"]["sha256"]
    assert equivalence["remote_containment_verified"] and not equivalence["publication_authorized"]
    assert equivalence["guard"] == drain["guard"] and equivalence["guard_build"] == fit["guard_build"]
    assert ref(drain["guard"]["path"])==drain["guard"]==fixture["guard"]
    assert fixture["fixture_drained"] and not fixture["actual_historical_worker_started"]
    assert cli["closed"] and cli["native_mount_and_cli_preflight_passed"] and not cli["worker_started"]
    assert cli["read_only_projections"]==fixture["readonly_input_count"]==len(scope["bindings"])==7
    assert bound(scope["manifest"]) == bound(ref(assets/"slot-ranges-override.json"))
    assert scope["checkpoint"]["sha256"] == ref(assets/"epoch-hashes.txt")["sha256"]
    source_ref=ref(source_dir/"source.json")
    s=bound(source_ref)
    assert equivalence["source"] == source_ref
    assert source_ref == scope["extent"] and source_ref["sha256"] == "8f48f2640e658c57a350f5b261ad6c840f0f2311b152236219637699d2f18a43"
    prior = bound(s["predecessor_terminal"])
    poh_drain = bound(s["predecessor_poh_drain"])
    poh = bound(poh_drain["completion"])
    assert prior["state"] == "checkpoint-verified" and prior["producer_drained"] and prior["guard_drained"]
    assert prior["private_output"]["terminal_checkpoint"] == s["predecessor_frozen_bank"]
    assert poh["terminal"] == s["predecessor_terminal"] and poh["producer_invocation"] == prior["invocation_id"]
    assert poh_drain["pid1_success_cursor"] and not poh_drain["publication_authorized"]
    assert poh["full_poh_verified"] and poh["verified"] and not poh["publication_authorized"]
    assert s["input_bytes_to_download"] == 0 and not s["publication_authorized"]
    assert scope["node"] == s["node_candidate"] and scope["worker"] == s["historical_worker"]
    assert (s["bootstrap_slot"], s["first_slot"], s["last_slot"], s["positions"], s["expected_finalized_blocks"]) == (
        114058310, 114058311, 114072666, 14356, 13400,
    )
    assert s["predecessor_frozen_bank"]["slot"] == 114065309
    assert s["trial_caps"] == {
        "evidence_bytes":128<<20, "guard_cpu":44, "home_bytes":8<<30, "producer_cpus":[40,41,42,43],
        "producer_memory_bytes":320<<30, "scratch_noswap_bytes":288<<30, "terminal_cpu":45, "total_ram_bytes":323<<30,
    }
    assert (root.exists(),state.exists())==(False,False)
    prior_root=Path(scope["fixture"])
    def target(path):
        return str(root/Path(path).relative_to(prior_root))
    bindings=[]
    for entry in scope["bindings"]:
        path=Path(entry["path"])
        info=path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and path.resolve()==path
        assert (info.st_dev,info.st_ino,info.st_size,info.st_ctime_ns,info.st_mtime_ns)==tuple(entry[k] for k in ("device","inode","size","ctime_ns","mtime_ns"))
        bindings.append({key:entry[key] for key in ("path","device","inode","size","ctime_ns","mtime_ns","sha256")} |
            {"destination":target(entry["destination"]),"uid":info.st_uid,"gid":info.st_gid,"mode":stat.S_IMODE(info.st_mode)})
    runner=ref(assets/"epoch227_checkpoint_startup.py")
    issuer=ref(assets/"epoch227_split_startup.py")
    assert runner["sha256"]==fixture["runner_sha256"] and issuer["sha256"]==fixture["issuer_sha256"]
    for original, current in zip(s["readonly_inputs"], bindings, strict=True):
        assert all(current[key] == original[key] for key in current.keys() - {"destination"}), original["path"]
    state.mkdir(mode=0o750)
    os.chown(state,0,1000)
    state.chmod(0o750)
    checkpoints=write_actor_input(state/"epoch-hashes.txt",Path(scope["checkpoint"]["path"]).read_text())
    assert Path(checkpoints["path"]).read_text().splitlines()==[Path(bindings[0]["destination"]).name,
        f"snapshot-114065309-{s['predecessor_frozen_bank']['accounts_hash']}.tar.zst",
        f"snapshot-114072666-{s['terminal_accounts_hash']}.tar.zst"]
    manifest=bound(scope["manifest"])
    for entry in manifest["entries"]:
        entry["path"]=target(entry["path"])
    manifest_ref=write_actor_input(state/"slot-ranges-override.json",json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    extent=seal(state/"recorded-extent.json",{
        "schema":"foundation-epoch264-114072666-retained-recorded-extent-v1","source":source_ref,
        "recorded_start_slot":s["first_slot"],"recorded_end_slot":s["last_slot"],
        "recorded_positions":s["positions"],"recorded_poh_blocks":s["expected_finalized_blocks"],
        "warmup_positions":0,"warmup_blocks":0,"publication_authorized":False,
    })
    argv=[arg.replace(str(prior_root),str(root)).replace(scope["checkpoint"]["path"],checkpoints["path"]) for arg in scope["argv"]]
    env={k:v.replace(str(prior_root),str(root)) for k,v in scope["env"].items()}
    env.update({"JETSTREAMER_HISTORICAL_WORKER_V1_7_15":scope["worker"]["path"],
                "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST":manifest_ref["path"],
                "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256":manifest_ref["sha256"],
                "JETSTREAMER_ENFORCE_ARCHIVE_HASH":"1","JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS":"0"})
    profile={
        "schema":"foundation-epoch264-114072666-retained-split-profile-v1","epoch":264,
        "unit":"horizon-qualify-264-114072666-retained-split-v1.service",
        "guard_unit":"horizon-264-114072666-retained-split-protective-v1.service",
        "terminal_unit":"epoch264-114072666-retained-split-terminal-v1.service",
        "run_root":str(root),"state":str(state),"source":source_ref,"extent":extent,
        "predecessor_terminal":s["predecessor_terminal"],"predecessor_poh_drain":s["predecessor_poh_drain"],
        "bootstrap_custody":scope["custody"],"bootstrap_footprint":scope["footprint"],
        "bootstrap_slot":s["bootstrap_slot"],"first_slot":s["first_slot"],
        "recorded_first_slot":s["first_slot"],"last_slot":s["last_slot"],
        "expected_positions":s["positions"],"expected_poh_blocks":s["expected_finalized_blocks"],
        "expected_recorded_positions":s["positions"],"expected_recorded_poh_blocks":s["expected_finalized_blocks"],
        "expected_warmup_positions":0,"expected_warmup_blocks":0,
        "expected_terminal_accounts_hash":s["terminal_accounts_hash"],"expected_terminal_blockhash":s["terminal_blockhash"],
        "retained_compact_indexes":scope["retained_compact_indexes"],
        "checkpoint_names":checkpoints,"slot_ranges_manifest":manifest_ref,
        "node":scope["node"],"worker":scope["worker"],"readonly_bindings":bindings,"argv":argv,"environment":env,
        "archive":str(root/"output/epoch-264-slots-114058311-114072666.jet"),
        "guard":drain["guard"],"guard_build":quoted_build["build"],"runner":runner,"issuer":issuer,
        "startup_fixture":drain["fixture"],"native_cli_qualification":drain["namespace"],
        "native_cli_qualified":True,"producer_cpu_set":"40-43","guard_cpu":44,"terminal_cpu":45,
        "producer_memory_bytes":320<<30,"guard_memory_bytes":1<<30,"terminal_memory_bytes":2<<30,
        "memory_swap_max_bytes":0,"scratch_tmpfs_noswap_bytes":288<<30,
        "scratch_trip_bytes":(288<<30)-(64<<20),"home_tree_cap_bytes":8<<30,"external_home_reserve_bytes":128<<20,
        "startup_window_seconds":90,"runtime_maximum_seconds":21600,"replay_admitted":False,"publication_authorized":False,
    }
    profile_ref=seal(state/"profile.json",profile)
    keys=("epoch","unit","source","first_slot","recorded_first_slot","last_slot","startup_fixture","native_cli_qualification")
    preflight=seal(state/"preflight.json",dict((k,profile[k]) for k in keys) | {
        "schema":"foundation-epoch264-114072666-retained-split-preflight-v1","profile":profile_ref,
        "worker_execution":False,"publication_authorized":False,
    })
    return {"profile":profile_ref,"preflight":preflight,"publication_authorized":False}

if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    target = fixture_dir / "verified-drain.json"
    result = prepare(ref(target))
    print(json.dumps(seal(kit/"prepared.json",result)),flush=True)
