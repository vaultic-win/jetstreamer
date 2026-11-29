"""Prepare the exact next input reader, then bind it to the clean 73,293,577 terminal."""
import argparse
from copy import deepcopy
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import handoff169_after_73293577 as h
from input169_after_73286733 import replace
from following_prepare import need, read, reference, seal

G=1<<30
M=1<<20
NEXT="checkpoint_169_73286733_accounting"
IID=h.IID
R=h.RT


def input_room(q,custody,free,available_mem):
    """An already drained 169 interval can borrow only the remaining auxiliary compute and disk."""
    need(not any(a["epoch"]==169 for a in q["base_169"]["native"]["observed_actors"]),"an epoch 169 producer is still running")
    lane=q[NEXT]
    prev=read(custody["terminal"])
    owner=lane["owner"]
    need(lane["phase"]=="terminal" and lane["charged"] and lane["writer_enrolled"] and owner["invocation_id"]==IID
         and owner["terminal"]==prev["pid1"] and owner["actor"]==prev["held"] and not owner["unit"]["ControlGroup"]
         and prev["private_checkpoint_matched"] and owner["lease"]==custody["lease"]
         and lane["additional_home"]==4*G+64*M and lane["additional_ram"]==lane["resident_bytes"]==0,
         "predecessor not retained as a drained private output")
    joint=q["fifth162_simultaneous_runways"]
    pub=q["publication167_allocation"]
    sub=q["closed_167_suballocations"]["checksum_read"]
    a=q["original_172_accounting"]
    need(joint["total"]==sum(joint["epoch"+str(k)] for k in (143,162,169,170))
         and q["sixth_162_accounting"]["charged"] and q["seventh_162_accounting"]["charged"] and q["eighth_162_accounting"]["writer_enrolled"]
         and pub["unit"]=="horizon-retained-publish-167-20261129-v1.service" and pub["charged"]
         and pub["memory_max"]==8*G and pub["cpu_micros_per_second"]==2000000 and not pub["resource_credit_bytes"]
         and a["retained_home_cap"]==288*G and not a["resource_credit_bytes"] and not q["resource_credit_bytes"]
         and (sub["ram_bytes"],sub["home_evidence_bytes"],sub["cpu_micros_per_second"])==(128*M,2*M,250000),
         "lost a sibling booking, output runway, publication or historical verifier")
    draw=20011974656
    history=read(dict(path=str(R/"epoch166-closed-compact-indexes-20261128-v1/SHARED_HOME_DRAWDOWN_0400_053730.json"),
                      sha256="cb92e5a9b96960d0e2a98a7f2d9ce75d5ad221b84c4549955eea4ce05a0b87ab"))
    audit=read(dict(path=str(R/"epoch172-current-delivery-20261121-v1/committed-verifier-v1/FINAL_NATIVE_QUOTE.json"),
                    sha256="2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e"))["prospective"]["plan"]
    need(history["worst_observed_90s_free_byte_decrease"]==draw and
         (audit["epoch"],audit["ram_bytes"],audit["home_bytes"],audit["cpu_quota_micros"])==(172,2*G,16*M,500000),
         "different drawdown or retained audit commitment")
    observed=q["held_guard_floor_comparisons"]["observed"]
    guards=[joint["minimum_floor"],*q["observed_sibling_guard_floors"],*(r["installed"] for r in observed.values())]
    for name,row in q.items():
        if name.endswith("_accounting") and isinstance(row,dict) and row.get("phase") not in ("terminal","drained","precharged"):
            for actor in (row.get("owner"),row.get("actor")):
                if isinstance(actor,dict) and actor.get("phase") not in ("terminal","drained") and actor.get("guard_plan"):
                    guards.append(read(actor["guard_plan"])["minimum_free_bytes"])
            if isinstance(row.get("observed_floor"),int):
                guards.append(row["observed_floor"])
    protected=max(q["required_home"],q["available_home"]-q["home_margin"],q["guard_floor"],q["epoch143_protected_runway_required_home"],
                  *(v for k,v in q.items() if k.endswith(("_joint_guard_requirement","_installed_guard_floor"))))
    sibling=max(guards)+joint["total"]
    fourth=q["fourth_hourly_143_accounting"]
    if fourth.get("charged") and fourth["phase"] in ("held","released","worker","bootstrap"):
        geom=fourth["geometry"]
        need(geom["drawdown"]==draw and geom["required_home"]>=joint["minimum_floor"]+joint["total"]+draw
             and q["fourth143_joint_guard_requirement"]==geom["required_home"],"unfunded fourth 143 drawdown")
        floor=max(protected,sibling+draw)
    else:
        floor=max(protected,sibling)+draw
    floor+=64*M+audit["home_bytes"]+sub["home_evidence_bytes"]
    free=min(q["available_home"],free)
    ram=min(q["ram_margin"],min(q["available_ram"],available_mem)-q["required_ram"])-(768+64)*M-audit["ram_bytes"]-sub["ram_bytes"]
    cpu=min(q[k]["remaining_donor_cpu_micros"] for k in ("third143_exit_recorder","fifth162_exit_recorder"))-audit["cpu_quota_micros"]-sub["cpu_micros_per_second"]
    return dict(available_home=free,protected_floor=floor,available_for_input=free-floor,ram_after_other_bookings=ram,cpu_after_other_bookings=cpu,
                simultaneous_runways=joint,drawdown=draw,fourth143_phase=fourth["phase"],native_actor_ids=q["base_169"]["native"]["observed_actors"],
                paid_167_publication=dict(memory=pub["memory_max"],cpu=pub["cpu_micros_per_second"],owner=pub["owner"]),retained_172_home=a["retained_home_cap"])


def sources(pair_sha,custody_sha):
    provider=h.package(h.PARENT_SEAL)
    files={m["name"]:(h.PARENT_OP/m["name"]).read_text() for m in provider["members"]}
    need(set(files)=={"stage.py","stream.py"} and len(pair_sha)==len(custody_sha)==64,"invalid input operator members")
    shared={"73286733":"73293577",h.PRIOR_PAIR["sha256"]:pair_sha,
            "23cf173e87330de66ccab73a060f61e318ab1ed2e4d2f0efff8225c747a68513":h.BOOT_SHA}
    stage=replace(files["stage.py"],shared|{
        "f27e9ca5587f484221c7d1e34864325dd6ed411e84b42bb850dc5fe7df18ebd5":custody_sha,
        "96aafaf2c4c340897a5a2230119395c02e24e1d37e7fe7dc3113627e8a4633bf":h.NAMES_SHA,
        "0022ad083bb94e0bbcb86498a1d15ab4":IID,
        "(1634787433323987,2110865222,1634787437083270,2112627774)":"(1634787437083270,2112627774,1634787433986566,2117944272)"})
    owner="os.chown(stage,1001,1003)"
    need(stage.count(owner)==1,"unexpected input directory provisioning")
    stage=stage.replace(owner,owner+"""
        if action=='bootstrap':
            # A readback tool and one exact producer-owned inode share this directory.
            dest=stage/Path(pair[action]['name']).name
            if os.path.lexists(dest):
                old=dest.lstat()
                need(stat.S_ISREG(old.st_mode) and old.st_nlink==1 and old.st_uid==1001 and old.st_gid==1003
                     and not old.st_mode&0o077 and old.st_size==pair[action]['size'],'foreign bootstrap inode')
""")
    exact="s.st_nlink==1 and s.st_size==raw['size']==pin['size']"
    need(stage.count(exact)==1,"different completed bootstrap validation")
    stage=stage.replace(exact,exact+" and (s.st_dev,s.st_ino,s.st_uid,s.st_mtime_ns,stat.S_IMODE(s.st_mode))==tuple(raw[k] for k in ('device','inode','uid','mtime_ns','mode')) and v['versioned_uri']==pin['storage_url']")
    first=stage.index("    lane=q['checkpoint_169_73279774_accounting']")
    last=stage.index("def profile(",first)
    funding='''    fs=os.statvfs(P)
    memory=next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:"))
    return q, dict(input_room(q,custody,fs.f_bavail*fs.f_frsize,memory),price_version=pv,writer_version=wv,provider=pp,writer=wp,fleet=q["fleet"])


'''
    stage=stage[:first]+funding+"NEXT = "+repr(NEXT)+"\n\n"+inspect.getsource(input_room)+"\n\n"+stage[last:]
    stream=replace(files["stream.py"],shared|{
        "SLOT = 73_293_577":"SLOT = 73_300_335",
        "(73_286_734, SLOT, 6_844)":"(73_293_578, SLOT, 6_758)",
        "'1634787437083270' and pin['size'] == 2_112_627_774":"'1634787433986566' and pin['size'] == 2_117_944_272"})
    result={"stage.py":stage,"stream.py":stream}
    for name,text in result.items():
        compile(text,name,"exec")
    return result


def namespace(body):
    scope=dict(__name__="prepared_169_input",__file__=str(h.OP/"stage.py"))
    exec(compile(body,scope["__file__"],"exec"),scope)
    return scope


def check():
    material=h.source_inputs()
    live=material[0]["running_predecessor"]
    old=read(h.PRIOR_PAIR)
    predecessor=read(old["source_metadata"])["predecessor_terminal"]
    terminal=read(predecessor)
    historical=h.accepted(old,predecessor,terminal)
    for field,value in [("grant",dict(path="/different",sha256="0"*64)),("private_checkpoint_matched",False)]:
        try: h.accepted(old,predecessor,dict(terminal,**{field:value}))
        except ValueError: pass
        else: raise ValueError("accepted changed "+field)
    failed=deepcopy(terminal)
    failed["archive"]["typed_manifest"]["terminal"]["bank_hash"]="1"*32
    try: h.accepted(old,predecessor,failed)
    except ValueError: pass
    else: raise ValueError("accepted a different native Bank")
    fake_pair,fake_custody="0"*64,"1"*64
    files=sources(fake_pair,fake_custody)
    api=namespace(files["stage.py"])
    need(api["P"]==h.INPUT and api["ROOT"]==h.ROOT and api["OP"]==h.OP and api["IID"]==IID and api["NEXT"]==NEXT,
         "incorrect successor paths or predecessor")
    guard=read(live["postguard"])["whole_roster"]
    try: api["input_room"](guard,{},guard["available_home"],guard["available_ram"])
    except ValueError as e: need("producer is still running" in str(e),"different live predecessor refusal")
    else: raise ValueError("accepted an active producer")
    # This archived P74 prestart observation still includes the previous clean
    # checkpoint, the eighth 162 assignment, paid fifth-143 preparation, 167 and 172.
    qref=dict(path=str(h.PREV/"CHECKPOINT169_QUOTE_1795990001587812534.json"),sha256="521114e62a19b01fb81c532b387c2318f3052b8e60b4aab80a41df4585a47fc7")
    q=read(qref)["whole_roster"]
    scope=dict(api,NEXT="checkpoint_169_73279774_accounting",IID=old["running_predecessor"]["invocation"])
    exec(inspect.getsource(input_room),scope)
    room=scope["input_room"](q,historical,q["available_home"],q["available_ram"])
    need(room["retained_172_home"]==288*G and room["paid_167_publication"]["memory"]==8*G,"incomplete closed roster fixture")
    profile=api["profile"]
    pair=h.packet(material,dict(path="/fixture",sha256="2"*64))[1]
    planned={mode:profile(mode,pair,None,None,room) for mode in ("fixture","terminal","bootstrap")}
    need(planned["bootstrap"]["peak_home"]==2246848512 and planned["terminal"]["peak_home"]==4*M
         and all(row["cpu_micros"]==500000 for row in planned.values()) and len({r["folder"] for r in planned.values()})==3,
         "incorrect independent source profiles")
    negative=profile("bootstrap",pair,None,None,dict(room,available_for_input=2246848511))
    need(not negative["within_limits"] and negative["margin"]["home"]==-1,"underfunded bootstrap would run")
    # Exercise the already qualified native Bank decoder on synthetic bytes at
    # the new endpoint. This entrypoint performs no GCS reads or native bookings.
    probe='''import json,runpy,sys
c={"__name__":"fixture_source"}
exec(compile(sys.stdin.read(),"stream.py","exec"),c)
assert c["digest"](c["READER"])=="84092de43e8d19b4a461f655e137382300a8cf11a02da2b4811e695578ddb72d"
print(json.dumps(c["fixture_bank"](runpy.run_path(str(c["READER"])))))
'''
    bank=json.loads(subprocess.check_output([api["BUNDLED"],"-IB","-c",probe],input=files["stream.py"],text=True,timeout=30))
    need(bank["slot"]==h.LAST and bank["foreign_slot_refused"],"wrong endpoint or Bank decoder")
    return dict(prediction_only=True,source_metadata=material[0]["metadata"],running=h.RUNNING,
                historical_terminal=predecessor,readback_invocation=historical["output"]["readback_invocation"],
                saved_roster=qref,saved_room={k:room[k] for k in ("protected_floor","available_for_input","ram_after_other_bookings","cpu_after_other_bookings")},
                scope_sha256=live["scope"]["sha256"],first=h.FIRST,last=h.LAST,positions=h.SLOTS,
                names_sha256=h.NAMES_SHA,bootstrap_sha256=h.BOOT_SHA,bank_fixture=bank,
                profile={mode:{k:row[k] for k in ("peak_home","memory_max","cpu_micros","pinned_generation")} for mode,row in planned.items()},
                shape_with_two_late_digests={k:sha256(s.encode()).hexdigest() for k,s in files.items()},
                checks=["accepted_historical_closed_image","native_pid1_producer_and_reader","wrong_grant","unmatched_terminal","wrong_bank",
                        "active_predecessor","retained_167_172","single_copy_profiles","wrong_slot","underfunded_bootstrap"],
                native_worker_started=False,remote_requests=0,payload_copies=0)


def install():
    rev=h.tree_revision()
    handoff=h.close()
    custody=read(handoff["custody"])
    need(custody["terminal"]==handoff["predecessor"],"different retained terminal")
    files=sources(handoff["pair"]["sha256"],handoff["custody"]["sha256"])
    stage=namespace(files["stage.py"])
    local=stage["inputs"]()
    need(local[0]==read(handoff["pair"]) and local[1]==custody and local[2]["raw_archive_readback"]["sha256"]==h.BOOT_SHA,
         "generated input operator rejected the final packet")
    for path in (h.ROOT,h.ROOT/"input-source-v1"):
        path.mkdir(mode=0o700,exist_ok=True)
        need(path.resolve(strict=True)==path and path.stat().st_uid==0 and not path.stat().st_mode&0o077
             and path.stat().st_dev==h.INPUT.stat().st_dev,"unsafe runtime staging directory")
    members={}
    for name,body in files.items():
        p=h.ROOT/"input-source-v1"/name
        h.persist(p,body.encode(),0o400)
        members[name]=p,0o444
    operator=seal(h.OP,members,h.ROOT/"INPUT_OPERATOR_V1_PLAN.json")
    h.package(operator)
    result=dict(handoff,source_revision=rev,operator=operator,
                phases=["fixture","terminal","bootstrap"],local_output_credit=0,replay_started=False)
    h.persist(h.ROOT/"INPUT_HANDOFF.json",h.json_bytes(result),0o400)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("check","close-and-seal"))
    args=p.parse_args()
    need(os.geteuid()==0 and __debug__,"use the controller's privileged reader")
    os.umask(0o077)
    print(json.dumps(check() if args.action=="check" else install(),sort_keys=True),flush=True)
