"""E256 controls with authenticated E212 and E266 verifier lifecycles.

The original admission and operator source checks remain in current256.py.
An accepted observation and a later resource census may see different phases.
We never remove an owner or change capacity in the census used by the fitter.
"""

from hashlib import sha256
from pathlib import Path
import json
import os
import re
import runpy
import subprocess
import time

if not __debug__:
    raise RuntimeError("Assertions required")

HERE = Path(__file__).resolve().parent
SOURCE = (HERE.with_name("epoch229_after256_v1049") if HERE.name == "epoch256_peer_lifecycle_v1" else HERE) / "current256.py"
assert sha256(SOURCE.read_bytes()).hexdigest() == "d21d619cfce23c37d3fa233b66f5290164aeae4f60591d6fcadb53e8e3bc18bb"
ORIGINAL = runpy.run_path(str(SOURCE))
# Keep the same activation and imported control API. The historical snapshots
# are never rewritten when the on-host role advances.
for _key, _value in ORIGINAL.items():
    if not _key.startswith("_") and _key not in globals():
        globals()[_key] = _value

LANES = {
    "212": dict(first=91635542, end=91692166, positions=56625, blocks=49400, skips=7225,
                overlap_end=91685157, overlap=(49616,43300,6316), raw=(92024232604,92134885252),
                accounts="5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t",
                last="61dUtY75QELp8WJ9kGZ6kmu5PvEQyv1ChjN5hCWX931d",
                predecessor=("b32b82d43f6b270b5344234f115920fda3d6697abfc5c87cdddfc91e46bf3b12",
                             "1cb63e018b249cf906b36de16a80fa459ff87a204820e006579fd7bc67dd22a0",
                             "5c96c79b0ec78cbd8762ce16e9fff17d8d68147d98a7babce76cee2092a21c7b"),
                producer=A["UNIT"], watcher=A["TERMINAL"], guard=A["GUARD"],
                state=A["STATE"], verify=A["VERIFY"], cpus=[20,21], admin="25", version=2),
    "266": dict(first=115133734, end=115174703, positions=40970, blocks=34000, skips=6970,
                overlap_end=115167580, overlap=(33847,27600,6247), raw=(188195934302,188318781042),
                accounts="7aPm2ekTfjVfZpbKPx1EVLGVaGBYzWJCo6264hzYseRv",
                last="6Ntwmsk5qKkEeQs6Y5HkEmoksV7zFDGChrTmoeQGiBnc",
                predecessor=("34845c38635c4327289eb6f0cd6e7a9664a816b33e40c8ebc0241c1993f2a906",
                             "72c8e685e67abc1950b0749bdc3214759355fad163bbd4ff9c7a517f11f62b39",
                             "bde175714c82c9b4cafee441ffce94d0507dfd0a5e13a0ccfed257868f8496c7"),
                producer=K["UNIT"], watcher=K["WATCHER"], guard=K["GUARD"],
                state=K["STATE"], verify=V / "horizon266-115174703-retained-private-verification-v1",
                cpus=[56,57], admin="63", version=1)
}
for _e, _p in LANES.items():
    _id = f"{_e}-{_p['end']}-retained"
    _suffix = f"-v{_p['version']}.service"
    _p.update(worker="qa-foundation-"+_id+"-private-verification"+_suffix,
              dispatch="foundation-"+_id+"-verification-dispatch"+_suffix,
              collect="foundation-"+_id+"-verification-collect"+_suffix,
              overlay=SWITCH_PATHS[_e].parent, schema=f"foundation-epoch{_e}-{_p['end']}")
READER = pin(V/"horizon296-current-reader-build-v1/output/verify_archive",
             "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a")
EXACT, HEX = G["exact"], G["hex_id"]
CLOSED = ("poh-completion.json", "strict-overlap.json", "completion.json", "verified-drain.json")
BOOT = I["BOOT"].replace("-","")
assert BOOT == H["BOOT"]


def owner(row, unit, cpus, ram):
    iid = HEX(row["InvocationID"], 32)
    pid = row["MainPID"]
    assert int(pid)>1 and str(int(pid))==pid
    assert row == dict(Id=unit, ActiveState="active", ControlGroup="/system.slice/"+unit,
                       InvocationID=iid, MainPID=pid, AllowedCPUs=cpus, MemoryMax=str(ram), MemorySwapMax="0")
    return iid


def manager(row, unit, iid=None, *, guard=False):
    H["drained"](row, unit)
    if iid is not None:
        assert row["InvocationID"] in ("",iid)
    if guard and row["ActiveState"]=="failed":
        assert (row["Result"],row["ExecMainStatus"])==("exit-code","1")
    else:
        assert row["ActiveState"]=="inactive" and row["Result"]=="success" and row["ExecMainStatus"]=="0"


def terminal(e, live, binding, read):
    lane = LANES[e]
    t = read(EXACT(binding,lane["state"]/"terminal.json"))
    assert t["schema"]==lane["schema"]+"-retained-disk-terminal-v1"
    assert (t["epoch"],t["unit"],t["invocation_id"],t["producer_pid"])==(
        int(e),lane["producer"],live["invocation"],live["pid"])
    assert t["launch"]==live["registration"] and t["boot_id"]==BOOT
    assert t["state"]=="checkpoint-verified" and t["failure"] is None
    assert t["producer_drained"] is t["guard_drained"] is True and t["publication_authorized"] is False
    assert (t["bootstrap_slot"],t["first_slot"],t["first_recorded_slot"],t["last_slot"],
            t["recorded_positions"])==(lane["first"]-1,lane["first"],lane["first"],lane["end"],lane["positions"])
    manager(t["producer"],lane["producer"],live["invocation"])
    assert t["producer"]["InvocationID"]==live["invocation"]
    manager(t["guard"],lane["guard"]+".service",guard=True)
    timer=t["timer"]
    assert (timer["Id"],timer["ActiveState"],timer["Job"],timer["InvocationID"])==(
        lane["guard"]+".timer","inactive","","")
    exit_doc=read(EXACT(t["pid1_exit"],lane["state"]/"exit/pid1-exit.json"))
    assert exit_doc["schema"]==lane["schema"]+"-retained-disk-pid1-exit-v1"
    assert exit_doc["launch"]==t["launch"] and exit_doc["properties"]==t["producer"]
    assert exit_doc["boot_id"]==BOOT and exit_doc["producer_invocation"]==t["invocation_id"]
    assert exit_doc["producer_pid"]==t["producer_pid"]
    out=t["private_output"]
    assert out["native_manifest_complete_verified"] is True and out["independent_full_poh_verified"] is False
    for k in ("archive","manifest"):
        HEX(out[k]["sha256"],64)
        assert out[k]["identity"]["bytes"]>0
    point=out["terminal_checkpoint"]
    assert point["slot_complete"] is True and point["slot"]==lane["end"]
    assert (point["accounts_hash"],point["last_blockhash"])==(lane["accounts"],lane["last"])
    return t


def invocation(e, live, proof, binding, read):
    """Validate the worker's actual admission, including the dispatcher's separate scope."""
    lane=LANES[e]
    root=lane["verify"]
    links=proof["additive_references"]
    assert links["registration"]==live["registration"] and links["watcher"]==live["watcher"]
    scope=read(EXACT(links["scope"],lane["overlay"]/"dispatch-scope.json"))
    worker_scope=read(EXACT(links["worker_scope"],root/"dispatch-scope.json"))
    launch=read(EXACT(binding,root/"launch.json"))
    admission=read(EXACT(launch["admission"],root/"admission.json"))
    admitted=admission["dispatch"]
    dispatcher=read(EXACT(admitted, lane["overlay"]/Path(admitted["path"]).name))
    did=owner(dispatcher["owner"],lane["dispatch"],lane["admin"],1<<30)
    EXACT(admitted,lane["overlay"]/f"dispatch-{did}.json")
    pair=lane["cpus"]
    iid=owner(launch["owner"],lane["worker"],f"{pair[0]}-{pair[1]}",5<<30)
    assert len({iid,did,live["invocation"],live["watcher_manager"]["InvocationID"]})==4
    assert launch["terminal"]==admission["terminal"]
    closed=terminal(e,live,launch["terminal"],read)
    assert admission["scope"]==links["worker_scope"]==scope["worker_scope"]
    assert admission["joint_scope"]==links["scope"]==dispatcher["scope"]
    assert admission["actor"]==scope["worker_actor"]==worker_scope["actor"]
    assert admission["verifier"]==worker_scope["reader"]==READER
    assert dispatcher["actor"]==scope["actor"]
    assert dispatcher["publication_authorized"] is admission["publication_authorized"] is False
    assert admission["closure"]==dispatcher["closure"]
    closure=admission["closure"]
    assert closure["terminal"]==launch["terminal"] and closure["registration"]==live["registration"]
    assert closure["watcher"]==live["watcher"]
    events=closure["pid1_success"]
    assert set(events)=={lane["producer"],lane["watcher"]}
    assert all(isinstance(x,str) and x.startswith("s=") for x in events.values())
    event,=[r for r in closed["manager_events"] if r.get("MESSAGE_ID")=="7ad2d189f7e94e70a38c781354912448"]
    assert (event["UNIT"],event["INVOCATION_ID"],event["_BOOT_ID"],event["_PID"],event["_UID"])==(
        lane["producer"],live["invocation"],BOOT,"1","0")
    assert event["__CURSOR"]==events[lane["producer"]]
    fit=admission["fit"]
    assert fit["verification_roster"]==scope["native"]==BUILDS["native"]
    assert fit["fleet"]==scope["fleet"]==BUILDS["fleet"]
    assert fit["roster_release"]==scope["roster_release"]==RELEASE
    assert fit["worker_collector"]==scope["worker_collector"]==links["worker_collector"]
    assert fit["memory_bytes"]==5<<30 and fit["evidence_bytes"]==64<<20
    assert fit["cpus"]==pair and fit["siblings"]==[v+64 for v in pair]
    assert all(fit["margins"][k]>=0 for k in ("disk","hard_ram","available_ram"))
    return dict(phase="verifier", registration=live["registration"], watcher=live["watcher"],
                actor=admission["actor"], scope=admission["scope"], joint_scope=links["scope"],
                terminal=launch["terminal"], dispatch=admitted, dispatcher_invocation=did,
                admission=launch["admission"], launch=binding, owner=launch["owner"],
                verifier_invocation=iid, pid1_success=events, publication_authorized=False)


def verification(e, state, drain, read):
    lane=LANES[e]
    root=lane["verify"]
    completed=read(EXACT(drain,root/"verified-drain.json"))
    full=read(EXACT(completed["completion"],root/"completion.json"))
    poh=read(EXACT(full["full_poh"],root/"poh-completion.json"))
    strict=read(EXACT(full["strict_overlap"],root/"strict-overlap.json"))
    assert completed==dict(launch=state["launch"], completion=completed["completion"],
        pid1_success_cursor=completed["pid1_success_cursor"], verifier_invocation=state["verifier_invocation"],
        guarded_producer_closed=True, publication_authorized=False)
    assert completed["pid1_success_cursor"].startswith("s=")
    assert full==dict(poh,schema=lane["schema"]+"-independent-private-full-and-overlap-v1",
        full_poh=full["full_poh"],strict_overlap=full["strict_overlap"],
        strict_overlap_verified=True,overlap_positions=lane["overlap"][0])
    assert poh["schema"]==lane["schema"]+"-independent-private-poh-v1" and poh["reader"]==READER
    assert poh["launch"]==state["launch"] and poh["verifier_invocation"]==state["verifier_invocation"]
    assert poh["terminal"]==strict["successor"]==state["terminal"]
    t=read(state["terminal"])
    assert poh["producer_invocation"]==strict["successor_invocation"]==t["invocation_id"]
    assert poh["full_poh_verified"] is True and strict["strict_overlap_accepted"] is True
    assert poh["archive"]==strict["successor_archive"]==t["private_output"]["archive"]
    assert poh["manifest"]==t["private_output"]["manifest"]
    for k in ("stdout","stderr"):
        EXACT(poh[k],root/(state["verifier_invocation"]+"."+k))
    assert (poh["positions"],poh["blocks"],poh["skipped_slots"])==(lane["positions"],lane["blocks"],lane["skips"])
    assert strict["schema"]==lane["schema"]+"-strict-retained-overlap-v1" and strict["epoch"]==int(e)
    assert strict["successor_full_poh"]==full["full_poh"]
    assert (strict["first_slot"],strict["last_slot"])==(lane["first"],lane["overlap_end"])
    assert (strict["positions"],strict["blocks"],strict["skipped_slots"])==lane["overlap"]
    assert (strict["raw_write_start"],strict["raw_write_end_exclusive"])==lane["raw"]
    assert tuple(strict[k]["sha256"] for k in ("predecessor","predecessor_full_poh",
                                              "predecessor_verified_drain"))==lane["predecessor"]
    HEX(strict["normalized_sha256"],64)
    assert all(o["publication_authorized"] is False for o in (poh,strict,full,completed))
    return dict(state,phase="verified",drain=drain,completion=completed["completion"],full_poh=full["full_poh"],
                strict_overlap=full["strict_overlap"],verifier_cursor=completed["pid1_success_cursor"])


def event(unit, invocation_id):
    """One PID 1 success from this boot. Only the collector has an initially unknown IID."""
    argv=["/usr/bin/journalctl","--no-pager","--output=json","--lines=16","_PID=1",
          "_UID=0","_BOOT_ID="+BOOT,"UNIT="+unit]
    if invocation_id is not None:
        argv.append("INVOCATION_ID="+HEX(invocation_id,32))
    else:
        assert unit in {p["collect"] for p in LANES.values()}
    events=[json.loads(line) for line in subprocess.check_output(argv,timeout=20).splitlines() if line]
    assert 0<len(events)<16
    row,=[j for j in events if j.get("MESSAGE")==unit+": Deactivated successfully."]
    iid=HEX(row["INVOCATION_ID"],32)
    assert invocation_id in (None,iid)
    for entry in events:
        assert (entry["UNIT"],entry["_BOOT_ID"],entry["_UID"],entry["_PID"])==(unit,BOOT,"0","1")
        assert entry.get("INVOCATION_ID",iid)==iid and entry.get("EXIT_STATUS") in (None,"0")
        assert "Failed with result" not in entry.get("MESSAGE","")
    assert row["__CURSOR"].startswith("s=") and int(row["__MONOTONIC_TIMESTAMP"])>0
    return dict(iid=iid, cursor=row["__CURSOR"], monotonic=int(row["__MONOTONIC_TIMESTAMP"]))


def lifecycle(e, live, proof, read, ref, success, *, exists=os.path.lexists, journal=event):
    """Capture the actual phase. A partial handoff never substitutes for a verifier."""
    p=LANES[e]
    root=p["verify"]
    if not exists(p["state"]/"terminal.json"):
        assert not any(exists(root/name) for name in ("admission.json","launch.json",*CLOSED))
        return dict(phase="replay",registration=live["registration"],watcher=live["watcher"],
                    publication_authorized=False)
    row=invocation(e,live,proof,ref(root/"launch.json"),read)
    for key,iid in (("producer",live["invocation"]),("watcher",live["watcher_manager"]["InvocationID"])):
        success(p[key],iid,row["pid1_success"][p[key]],BOOT)
    dispatch=journal(p["dispatch"],row["dispatcher_invocation"])
    success(p["dispatch"],dispatch["iid"],dispatch["cursor"],BOOT)
    row=dict(row,dispatcher_success=dispatch)
    if exists(root/"verified-drain.json"):
        checked=verification(e,row,ref(root/"verified-drain.json"),read)
        verifier=journal(p["worker"],row["verifier_invocation"])
        assert verifier["cursor"]==checked["verifier_cursor"]
        collect=journal(p["collect"],None)
        assert collect["iid"] not in (dispatch["iid"],verifier["iid"])
        assert dispatch["monotonic"]<verifier["monotonic"]<collect["monotonic"]
        for k,record in (("worker",verifier),("collect",collect)):
            success(p[k],record["iid"],record["cursor"],BOOT)
        return dict(checked,verifier_success=verifier,collector_success=collect)
    assert not exists(root/"completion.json"),"collector has not drained"
    return row


def unchanged(e, operator, state):
    """The switched dispatch link, original actor and collector stay immutable."""
    lane=LANES[e]
    a=operator["A"]
    assert (a.STATE,a.NEW,a.UNIT,a.COLLECTION,a.DISPATCH)==(
        lane["verify"],lane["overlay"],lane["worker"],lane["collect"],lane["dispatch"])
    if state["phase"]=="replay":
        a.unused()
        return
    assert state["phase"] in ("verifier","verified")
    for name,digest in a.V1.items():
        a.checked(a.STATE/name,digest)
    if a.PREVIOUS!=a.STATE:
        assert {f.name for f in a.PREVIOUS.iterdir()}==a.PRIOR.keys()
        for name,digest in a.PRIOR.items():
            a.checked(a.PREVIOUS/name,digest)
    assert {p.name for p in a.NEW.glob("dispatch-*.json")}=={
        "dispatch-scope.json","dispatch-"+state["dispatcher_invocation"]+".json"}


def peer_chain(b,x,operators,prior,read,ref,success,tip):
    h=dict(bound=read,reference=ref)
    switches={}
    states={}
    assert operators.keys()==LANES.keys()
    for e,r in operators.items():
        proof=r["evidence"](h,b["switches"][e]["sha256"])
        peer_fields(e,r,proof,x,b)
        D.git("merge-base","--is-ancestor",proof["installed_tip"],tip)
        state=lifecycle(e,prior["active"+e],proof,read,ref,success)
        unchanged(e,r,state)
        r["preceding"](h,True)
        links=proof["links"]
        a=r["A"]
        assert r["link_id"](r["LINK"],r["NEW"]/a.DISPATCH)==links["replacement_link"]
        assert r["link_id"](r["BACKUP"],r["PREVIOUS"]/a.DISPATCH)==links["previous_link"]
        assert r["link_id"](r["SYSTEM"]/a.COLLECTION,r["OLD"]/a.COLLECTION)==links["collection_link"]
        switches[e]=proof
        states[e]=state
    return switches,states


def checked_state(e,live,proof,state,read):
    p=LANES[e]
    if state["phase"]=="replay":
        assert state==dict(phase="replay",registration=live["registration"],watcher=live["watcher"],
                           publication_authorized=False)
        return
    acted=invocation(e,live,proof,state["launch"],read)
    stamp=state["dispatcher_success"]
    assert stamp["iid"]==acted["dispatcher_invocation"] and stamp["cursor"].startswith("s=")
    assert type(stamp["monotonic"]) is int and stamp["monotonic"]>0
    acted=dict(acted,dispatcher_success=stamp)
    if state["phase"]=="verifier":
        assert state==acted
        return
    completed=verification(e,acted,state["drain"],read)
    owner=state["verifier_success"]
    collect=state["collector_success"]
    assert owner["iid"]==acted["verifier_invocation"] and owner["cursor"]==completed["verifier_cursor"]
    assert HEX(collect["iid"],32) not in (stamp["iid"],owner["iid"]) and collect["cursor"].startswith("s=")
    assert stamp["monotonic"]<owner["monotonic"]<collect["monotonic"]
    assert state==dict(completed,verifier_success=owner,collector_success=collect)
    assert state["phase"]=="verified"


def sampled(e, fleet, observer, live, state):
    p=LANES[e]
    rows=[r for r in fleet["active"] if r["epoch"]==int(e)]
    if rows:
        return (A["sampled_owner"] if e=="212" else K["sampled266"])(fleet,observer,live)
    # A sampled replay may have completed since the cut. A completed cut
    # cannot regress to an unclosed replay or acquire unrelated worker credit.
    assert state["phase"] in ("verifier","verified")
    diag,=[r for r in observer["diagnostic_replays"] if r["range"]==e+"-"+e]
    assert diag["producer_unit"]==p["producer"] and diag["status"]=="unavailable"
    assert diag["expected_producer_invocation_id"]==live["invocation"]
    census=fleet["unit_census"]
    retired=census[p["producer"]]
    assert retired["Id"]==p["producer"] and retired["InvocationID"] in ("",live["invocation"])
    assert retired["MainPID"]=="0" and retired["ActiveState"]=="inactive" and not retired["ControlGroup"]
    assert retired["Result"]=="success" and retired["ExecMainStatus"]=="0"
    worker=census[p["worker"]]
    assert worker["Id"]==p["worker"]
    if worker["ActiveState"]=="active":
        assert all(worker[k]==state["owner"][k] for k in ("Id","MainPID","InvocationID","ControlGroup"))
        assert worker["SubState"]=="running"
    else:
        assert state["phase"]=="verified"
        assert worker["ActiveState"]=="inactive" and worker["InvocationID"] in ("",state["verifier_invocation"])
        assert worker["MainPID"]=="0" and worker["ControlGroup"]==""
        assert worker["Result"]=="success" and worker["ExecMainStatus"]=="0"
    return fleet


def report_fields(report,b,pair,read,now):
    checked(b)
    doc=read(report)
    cfg,obs,fleet=(read(doc[k]) for k in ("configuration","observer","fleet"))
    top=doc["controls"]
    if top==K["BUILDS"]:
        return ORIGINAL["report_fields"](report,b,pair,read,now)
    assert top=={k:pair["scope_bindings"][k] for k in K["ROLES"]}
    row=sampled256(fleet,pair["delivery256"])
    version=J["report_lineage"](report,read)
    history(report,version,read)
    tip=joint266(cfg,fleet,obs,b,pair["prior_proof"],pair["active212"],pair["active266"],pair["peer264"],read)
    assert cfg["recovery_delivery256"]["review"]["artifacts"]=={role:read(r)["artifact"] for role,r in top.items()}
    configured256(cfg,b,pair,row,tip)
    subset=fleet
    for e in LANES:
        subset=sampled(e,subset,obs,pair["active"+e],pair["peer_states"][e])
    staged=b["prior"]["activation"]["staged"]
    staged_row=B["sample"](fleet,staged,read)
    B["configured253"](cfg,staged,staged_row,read)
    assert not (staged_row and row)
    if row:
        subset=dict(subset,active=[r for r in subset["active"] if r is not row])
    assert subset["active"]==([staged_row] if staged_row else [])
    closed=H["report_owner"](H["REG"],read(H["REG"]),subset,obs,cfg,read,staged_row)
    incident=I["report_incident"](doc,lambda r:subset if r==doc["fleet"] else read(r),H["REG"],staged_row,closed)
    deadline=Q["report_fields"](report,A["OLD"],doc,obs,subset,cfg,read,now,top,staged_row,closed)
    return dict(version=version,deadline=deadline,reviewed_tip=tip,sampled_at_utc=obs["recorded_at_utc"],
                incident=incident,sampled_controls=top,sampled_delivery256=bool(row))


def validate(b,report,root,read,ref,success):
    checked(b)
    recorded(b,b["prior"]["activation"]["staged"])
    prior=old_sources(b["prior"]["activation"],read,ref,success,root)
    tip=prior["original"]["checked_source"]
    operators=routes(root,tip,D.git)
    x,result=controls(b,read,ref,success,tip,operators["212"]["GATE"])
    switches,states=peer_chain(b,x,operators,prior,read,ref,success,tip)
    completed=closed253(b["prior"]["activation"]["staged"],read,success)
    current=delivery(b,x,read)
    if current:
        head=read(current["admission"])["qualification"]["published_head"]
        D.git("merge-base","--is-ancestor",HEX(head,40),tip)
    pair=dict(prior,report=report,activation=b,scope_bindings=x,proof=result["proof"],roster=result["release"]["roster"],
              source_tree=str(root),switches=switches,peer_states=states,delivery256=current,completion253=completed)
    verified=report_fields(report,b,pair,read,time.time())
    D.git("merge-base","--is-ancestor",verified["reviewed_tip"],tip)
    assert Q["origin"]()==tip
    return dict(pair,**verified)


def bound_pair(pair,report,b,read):
    base=ORIGINAL["bound_pair"](pair,report,b,read)
    assert pair["peer_states"].keys()==LANES.keys()
    for e,state in pair["peer_states"].items():
        checked_state(e,pair["active"+e],pair["switches"][e],state,read)
    return base


def archived(pair,report,b,read):
    bound_pair(pair,report,b,read)
    actual=report_fields(report,b,pair,read,Q["timestamp"](pair["sampled_at_utc"]))
    assert all(pair[k]==v for k,v in actual.items())
    return b


def replay266(census, live):
    """Retain the exact E266 checks even when E212 has already finished."""
    assert census["active_hourly_266_registration"]==K["REG"]
    K["owner"](census,K["UNIT"],live["invocation"],live["pid"],range(56,62),224<<30,live["ticks"])
    watcher=live["watcher_manager"]
    K["owner"](census,K["WATCHER"],watcher["InvocationID"],watcher["MainPID"],[63],2<<30)
    guard=census["periodic_guards"]["266"]
    assert guard["unit"]==K["GUARD"]+".service" and guard["timer"]==K["GUARD"]+".timer"
    assert guard["timer_invocation_id"]==live["timer"]
    assert guard["plan"]==live["guard"] and guard["retained_guard_sample"]==live["first_guard"]
    assert (guard["producer"]["Id"],guard["producer"]["InvocationID"],guard["producer"]["MainPID"])==(
        K["UNIT"],live["invocation"],str(live["pid"]))
    sample=guard["latest_guard_sample"]
    file=Path(sample["path"])
    assert file.parent==K["STATE"]/"guard-receipts" and re.fullmatch(r"sample-[0-9a-f]{32}\.json",file.name)
    EXACT(sample,file)


def charged_peers(census, pair, read):
    expected={}
    for e,p in LANES.items():
        live=pair["active"+e]
        state=pair["peer_states"][e]
        worker=p["worker"]
        assert {p["dispatch"],p["collect"]}.isdisjoint(census["owners"])
        if state["phase"]=="replay":
            assert worker not in census["owners"]
            (A["live_owner"] if e=="212" else replay266)(census,live)
            continue
        retired={p["producer"],p["watcher"],p["guard"]+".service",p["guard"]+".timer"}
        assert retired.isdisjoint(census["owners"])
        assert census.get(f"active_hourly_{e}_registration") is None
        assert e not in census["periodic_guards"]
        assert retired.isdisjoint(row["unit"] for row in census["periodic_guards"].values())
        if state["phase"]=="verified":
            assert worker not in census["owners"]
            continue
        assert state["phase"]=="verifier"
        # Native records the retained admission as the handoff proof. launch.json
        # supplies the exact PID and invocation and is checked independently.
        expected[worker]=state["admission"]
        raw=census["owners"][worker]
        assert all(raw["systemd"][k]==v for k,v in state["owner"].items())
        K["owner"](census,worker,state["verifier_invocation"],state["owner"]["MainPID"],p["cpus"],5<<30)
        assert 0<=raw["memory_current_bytes"]<=5<<30 and raw["process_start_ticks"]>0
    assert census["verification_handoffs"]==expected
    assert census["capacity"]["verification_handoff_disk_bytes"]==len(expected)*(64<<20)
    assert K["verification264"](read)==CLOSURE264
    H["no_owners"](census)


def managers(operators, proofs, states, props, exists=os.path.lexists):
    fields=("LoadState,FragmentPath,ActiveState,Job,MainPID,ControlPID,ControlGroup,ExecStart,InvocationID,"
            "Type,User,TasksMax,KillMode,Restart,PrivateNetwork,NoNewPrivileges,"
            "AllowedCPUs,MemoryMax,MemorySwapMax,RuntimeMaxUSec,UMask,DropInPaths").split(",")
    stopped="Id,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus".split(",")
    for e,r in operators.items():
        p=LANES[e]
        state=states[e]
        a=r["A"]
        unchanged(e,r,state)
        for unit,directory in ((a.DISPATCH,r["NEW"]),(a.COLLECTION,r["OLD"])):
            current=props(unit,fields)
            r["validate_handler"](current,unit,directory,proofs[e]["additive_references"]["scope"]["sha256"])
            before=proofs[e]["managers"][unit]["ExecStart"]
            used=(unit==a.DISPATCH and state["phase"]!="replay") or state["phase"]=="verified"
            if used:
                # PID 1 updates the timing/status suffix after an invocation.
                assert current["ExecStart"].split(" ;",1)[0]==before.split(" ;",1)[0]
                assert current["ExecStart"].count("argv[]=")==1
                iid=state["dispatcher_invocation"] if unit==a.DISPATCH else state["collector_success"]["iid"]
                manager(props(unit,stopped),unit,iid)
                assert not exists("/sys/fs/cgroup/system.slice/"+unit)
            else:
                assert current["ExecStart"]==before
            a.checked_unit_link(unit,directory,current["FragmentPath"],sha256((directory/unit).read_bytes()).hexdigest())
        if state["phase"]=="replay":
            assert not exists(p["state"]/"terminal.json")
            continue
        for name,iid in ((p["producer"],a.PRODUCER_IID),(p["watcher"],a.WATCHER_IID),
                         (p["guard"]+".service",None)):
            manager(props(name,stopped),name,iid,guard=(iid is None))
            assert not exists("/sys/fs/cgroup/system.slice/"+name)
        timer=p["guard"]+".timer"
        assert props(timer,["Id","ActiveState","Job","InvocationID"])==dict(
            Id=timer,ActiveState="inactive",Job="",InvocationID="")
        if state["phase"]=="verified":
            manager(props(a.UNIT,stopped),a.UNIT,state["verifier_invocation"])
            assert not exists("/sys/fs/cgroup/system.slice/"+a.UNIT)
        else:
            assert props(a.UNIT,list(state["owner"]))==state["owner"]
            assert not exists(p["verify"]/"completion.json") and not exists(p["verify"]/"verified-drain.json")


def check_fit(census,fit,report,read,cpus,ram,disk,pair,props):
    J["fresh"](census,time.time())
    b=pair["activation"]
    recorded(b,b["prior"]["activation"]["staged"])
    bound_pair(pair,report,b,read)
    operators=routes(pair["source_tree"],pair["original"]["checked_source"],D.git)
    managers(operators,pair["switches"],pair["peer_states"],props)
    charged_peers(census,pair,read)
    K["drained264"](props)
    B["stage253"](census,dict(A["OLD"],staged=b["prior"]["activation"]["staged"]),read)
    charged256(census,pair["delivery256"])
    J["drained"](props,os.path.lexists,J["historical_failure"](read))
    I["no_interrupted_owners"](read(I["INCIDENT"]),props,lambda unit:(Path("/sys/fs/cgroup/system.slice")/unit).exists())
    P["reconcile"](census,fit,report,read,cpus,ram,disk)
    assert fit["registered_controller_227"] is None
    J["fresh"](census,time.time())
    return fit
