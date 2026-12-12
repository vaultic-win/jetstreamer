"""Bounded review of the closed 721f E230 run. No resource reservation is made."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import math
import re
import runpy
import stat

HERE = Path(__file__).resolve().parent
NS = HERE.parent/"epoch230_99698428_namespace_v3"
P = SimpleNamespace(**runpy.run_path(str(NS/"policy.py")))
G = 1 << 30
PLACEMENT = {"producer":list(range(38,44)),"guard":44,"terminal":45}
SIBLINGS = list(range(102,110))
CPUS = list(range(38,46))
OTHER = {"212":[20,25],"229":[0,7],"253":[8,15],"256":[48,55],"266":[56,63]}
TREE, SAMPLING, EVIDENCE, RAM = 384*G, 10*G, 128<<20, 192*G
TOTAL_DISK = TREE + SAMPLING + EVIDENCE
TOTAL_RAM = RAM + 3*G + (G//2)
MAX_SECONDS = 28800


def checked_sample(sample, reg, guard):
    assert sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
    assert sample["plan"] == reg["guard_plan"]["path"] and sample["plan_sha256"]==reg["guard_plan"]["sha256"]
    assert sample["producer_invocation_id"] == sample["producer"]["invocation_id"] == P.UPSTREAM
    assert sample["producer"]["pid"] == reg["main_pid"]
    assert sample["guard_sha256"] == guard["sha256"]
    assert sample["maximum_root_physical_bytes"] == 288*G and sample["producer_stop_enabled"] is True
    assert sample["trip_reason"] is sample["root_physical_observation_error"] is sample["worker_observation_error"] is None
    assert not any(sample[k] for k in ("scratch_deleted","remote_mutations","r2_mutations"))
    obs = sample["root_physical_observation"]
    assert obs["exceeds_budget"] is False and obs["maximum_physical_bytes"] == 288*G
    value = obs["conservative_physical_bytes"]
    assert value == max(obs[k]["physical_bytes"] for k in ("first","second")) <= 288*G
    return value


def samples(reg, profile):
    plan = P.D.bound(reg["guard_plan"])
    assert plan["invocation_id"] == P.UPSTREAM and plan["unit"] == profile["unit"]
    assert plan["worker_root"] == profile["run_root"] and plan["maximum_root_physical_bytes"] == 288*G
    folder = Path(plan["receipt_directory"])
    assert folder == Path(profile["state"])/"guard-receipts" and folder.resolve(strict=True) == folder
    digest = hashlib.sha256()
    total = 0
    docs = []
    paths = []
    for path in folder.glob("sample-*.json"):
        assert len(paths) < 1997 and re.fullmatch(r"sample-[0-9a-f]{32}\.json",path.name)
        paths.append(path)
    assert len(paths)==1997
    for path in sorted(paths):
        m=path.lstat()
        assert stat.S_ISREG(m.st_mode) and path.resolve()==path and m.st_nlink==1
        assert m.st_uid==0 and not m.st_mode&0o022 and 0<m.st_size<=4096
        total+=m.st_size
        assert total<=5<<20
        raw=path.read_bytes()
        f=path.lstat()
        assert (m.st_dev,m.st_ino,m.st_size,m.st_mtime_ns,m.st_ctime_ns)==(f.st_dev,f.st_ino,f.st_size,f.st_mtime_ns,f.st_ctime_ns)
        body=json.loads(raw)
        assert path.name=="sample-"+body["guard_invocation_id"]+".json"
        size=checked_sample(body,reg,profile["guard"])
        ref=P.pin(path,P.D.sha(raw))
        docs.append(dict(recorded_unix_seconds=body["recorded_unix_seconds"],tree_bytes=size,receipt=ref))
        digest.update((ref["sha256"]+"  "+path.name+"\n").encode())
    assert total==3978759 and reg["active_guard"] in [x["receipt"] for x in docs]
    return sorted(docs,key=lambda x:x["recorded_unix_seconds"]),total,digest.hexdigest()


def forecast(rows, peak, native_us, wall_us):
    assert [x["slot"] for x in rows]==[99665644,99673304,99681184,99689371]
    assert rows[-1]["tree_bytes"]==peak
    n=9057
    estimates={}
    for label,left,right in (("first_segment",0,1),("middle_segment",1,2),("last_segment",2,3),("all_segments",0,3)):
        a,b=rows[left],rows[right]
        assert b["tree_bytes"]>a["tree_bytes"]
        estimates[label]=peak+math.ceil((b["tree_bytes"]-a["tree_bytes"])*n/(b["slot"]-a["slot"]))
    estimates["whole_tree_by_positions"]=math.ceil(peak*32784/23727)
    estimates["whole_tree_by_blocks"]=math.ceil(peak*31100/22500)
    estimates["whole_tree_by_indexed_bytes"]=math.ceil(peak*26682150578/19400465774)
    high=max(estimates.values())
    assert peak<high<TREE and TREE-high>58*G
    replay=math.ceil(native_us*31100/22500)
    projected=wall_us-native_us+replay
    assert 0<native_us<wall_us<projected<MAX_SECONDS*1000000
    return dict(tree_bytes=estimates,high_bytes=high,margin_over_high_bytes=TREE-high,
                producer_scaled_native_seconds=round(replay/1e6,3),producer_scaled_wall_seconds=round(projected/1e6,3))


def review():
    b,c,route,packet,binding,bank,old,prior=P.history()
    assert c["snapshot_payload_bytes_to_transfer"]==0
    profile=P.D.bound(packet["profile"])
    reg=P.D.bound(packet["registration"])
    terminal=P.D.bound(c["closed_predecessor"]["terminal"])
    assert reg["invocation_id"]==terminal["invocation_id"]==P.UPSTREAM
    assert terminal["launch"]==packet["registration"]==P.D.bound(terminal["pid1_exit"])["launch"]
    docs,total,digest=samples(reg,profile)
    peak=max(docs,key=lambda row:row["tree_bytes"])
    assert peak["tree_bytes"]==239452884992
    checkpoints=[]
    for event in terminal["private_output"]["native_events"]:
        if "historical checkpoint " not in event["MESSAGE"]:
            continue
        slot=int(re.search(r"checkpoint slot=(\d+) ",event["MESSAGE"])[1])
        ts=int(event["__REALTIME_TIMESTAMP"])
        nearest=min(docs,key=lambda row:abs(10**6*row["recorded_unix_seconds"]-ts))
        skew=10**6*nearest["recorded_unix_seconds"]-ts
        assert abs(skew)<3*10**6
        checkpoints.append(dict(nearest,slot=slot,event_unix_us=ts,sample_minus_event_us=skew))
    native_us=checkpoints[-1]["event_unix_us"]-checkpoints[0]["event_unix_us"]
    producer=terminal["producer"]
    wall_us=int(producer["ExecMainExitTimestampMonotonic"])-int(producer["ExecMainStartTimestampMonotonic"])
    [peak_message]=[r["MESSAGE"] for r in terminal["manager_events"] if "memory peak" in r["MESSAGE"]]
    assert "144G memory peak" in peak_message and profile["producer_ram_bytes"]==144*G
    assert wall_us==14781609359 and native_us==13624478411
    for first,last in OTHER.values():
        assert not set(CPUS+SIBLINGS).intersection([*range(first,last+1),*range(first+64,last+65)])
    return dict(schema="foundation-230-99698428-resource-projection-v1",source=P.CANDIDATE,
        registration=packet["registration"],terminal=c["closed_predecessor"]["terminal"],guard_plan=reg["guard_plan"],
        predecessor_invocation=P.UPSTREAM,predecessor_peak=peak,predecessor_final_sample=docs[-1],
        historical_guard_files=len(docs),historical_guard_file_bytes=total,sorted_guard_sha256sums_sha256=digest,
        checkpoint_samples=checkpoints,prior_native_seconds=round(native_us/1e6,3),prior_wall_seconds=round(wall_us/1e6,3),
        prior_memory_peak_reported="144G",forecast=forecast(checkpoints,peak["tree_bytes"],native_us,wall_us),
        suggested=dict(cpu_selection=PLACEMENT,siblings=SIBLINGS,exclusive_cpus=CPUS+SIBLINGS,
            historical_comparison_cpu_ranges=OTHER,tree_bytes=TREE,sampling_bytes=SAMPLING,evidence_bytes=EVIDENCE,
            home_bytes=TOTAL_DISK,producer_ram_bytes=RAM,guard_ram_bytes=G,terminal_ram_bytes=2*G,
            startup_ram_bytes=G//2,hard_ram_bytes=TOTAL_RAM,swap_bytes=0,runtime_max_seconds=MAX_SECONDS),
        source_payload_bytes_read=0,live_capacity_measured=False,admission_issued=False,publication_authorized=False)


def verifier_timing(history):
    """Bounds from historical control-file mtimes, not claimed CPU timings."""
    prior = history[1]["closed_predecessor"]
    keys=("launch","full_poh","strict_overlap")
    times={key:P.D.file(prior[key]).lstat().st_mtime_ns for key in keys}
    full = times["full_poh"]-times["launch"]
    strict = times["strict_overlap"]-times["full_poh"]
    assert 0<full<400*10**9 and 1700*10**9<strict<1800*10**9
    # Allow proportional growth of either replay and of the compared overlap.
    scale=max(32784/23727,31100/22500,23727/15540,22500/14700)
    full_estimate=math.ceil(full*scale/10**9)
    strict_estimate=math.ceil(strict*scale/10**9)
    assert full_estimate<1800 and strict_estimate<4350
    return dict(schema="foundation-230-retained-verification-timing-v1",producer=P.UPSTREAM,
        prior_verifier=P.VERIFIER,evidence={k:prior[k] for k in keys},mtime_ns=times,
        elapsed_seconds=dict(launch_to_full=full/10**9,full_to_strict=strict/10**9),
        projected_seconds=dict(full=full_estimate,strict=strict_estimate),
        prior_strict_seconds_limit=1800,prior_launch_to_full_includes_setup=True,
        verifier_cpus=[38,39],administrative_cpu=45,verifier_memory_bytes=5*G,
        administrative_memory_bytes=G,swap_bytes=0,administrative_timeout_seconds=180,
        full_timeout_seconds=1800,strict_timeout_seconds=4350,runtime_max_seconds=6600,
        live_capacity_measured=False,admission_issued=False,publication_authorized=False)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(review(),indent=2,sort_keys=True))
