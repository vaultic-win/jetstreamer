"""Exercise the actual fourth projections as the replay UID and its sealed recorder with replayed telemetry."""
import json
import hashlib
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from datetime import datetime
from uuid import uuid4

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stage_fourth143 import BASE, THIRD, IID, REPO, ALIAS, RUN, git, need, read, reference, save
from closed_successor import persist

STATIC=dict(path=str(BASE/"FOURTH_STATIC.json"),sha256="f4ef5853ac1d1aa3206aa5eeed7040820b264945e85f184570b13f03193c1b8f")
OLD_PROGRESS=dict(path=str(THIRD/"guard-retry-v2/FIRST_PROTECTED_PROGRESS.json"),sha256="e6af0b23e3530ca6dd11215b1b410ca3b7ce74447db7594380fee4aac404cb45")


def guard_scope(scratch, contract):
    unit=contract["unit"]
    q=dict(schema="jetstreamer-horizon-standalone-guard-plan-v1",unit=unit,invocation_id="a"*32,filesystem="/home/sol",
           minimum_free_bytes=contract["guard_minimum_supported_floor_bytes"],worker_root=str(RUN),maximum_worker_vmas=3_500_000,
           maximum_root_physical_bytes=60<<30,receipt_directory=contract["guard_receipts"])
    image=contract["guard"]
    tests={}
    changes=[("exact",{}),("unit",{"unit":unit.replace("fourth","third")}),("worker",{"worker_root":str(RUN.parent)}),
             ("floor",{"minimum_free_bytes":q["minimum_free_bytes"]-1}),("cap",{"maximum_root_physical_bytes":(60<<30)+1}),
             ("receipts",{"receipt_directory":str(THIRD/"guard-receipts")}),("vmas",{"maximum_worker_vmas":3_500_001})]
    for label,change in changes:
        pin=save(scratch/(label+".json"),q|change)
        cmd=[image["path"],pin["path"],"--plan-sha256",pin["sha256"],"--self-sha256",image["sha256"],"--validate-plan-only"]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
        need((result.returncode==0)==(label=="exact"),"unexpected native guard outcome "+label)
        if label=="exact":
            answer=json.loads(result.stdout)
            need(answer["validated"] and answer["resource_samples_taken"]==0 and answer["unit"]==unit,"incorrect static guard receipt")
        tests[label]=dict(input=pin,exit=result.returncode,output=result.stdout.strip() or result.stderr.strip())
    return tests


def projected(scratch, contract):
    # Exercise the same source:target map, effective user/group, private devices and read-only protections as the producer.
    spec=dict(schema="horizon-143-private-fourth-hourly-native-plan-v1",
        prefix_acceptance=dict(contract["prefix_acceptance"],path=str(ALIAS/"prefix.json")),
        snapshot_custody=dict(contract["snapshot_custody"],path=str(ALIAS/"custody.json")),
        minimum_free_bytes=contract["guard_minimum_supported_floor_bytes"])
    plan=scratch/"plan.json"
    persist(plan,(json.dumps(spec,sort_keys=True)+"\n").encode());os.chmod(plan,0o444)
    barrier=scratch/"barrier";barrier.mkdir(mode=0o755);barrier.chmod(0o755)
    launcher=runpy.run_path(str(BASE/"operator-v1/launch_fourth_hourly143.py"))
    args,bindings=launcher["native_args"](contract,plan,reference(plan)["sha256"],{"runtime_max_seconds":28800})
    bindings.pop(str(launcher["BARRIER"]))
    bindings[str(barrier)]=str(ALIAS/"barrier")
    expected={}
    for source,target in bindings.items():
        st=Path(source).lstat()
        expected[target]=[st.st_dev,st.st_ino,st.st_size]
    payload="""import json,os,pathlib,subprocess,sys
expect=json.loads(sys.argv[1]); rows={}
mounts={col[4]:col[5].split(',') for col in (line.split() for line in pathlib.Path('/proc/self/mountinfo').read_text().splitlines())}
assert (os.geteuid(),os.getegid())==(1001,1003)
for target,identity in expect.items():
 p=pathlib.Path(target); fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd); assert [st.st_dev,st.st_ino,st.st_size]==identity and 'ro' in mounts[target]
  if not p.is_dir(): assert os.read(fd,1)
  rows[target]={'identity':identity,'read_only':True}
 finally:os.close(fd)
gate=sys.argv[2]
check=subprocess.run([gate,'--check-bootstrap-binding'],capture_output=True,text=True,check=True)
foreign=subprocess.run([gate,'wrong-argv'],capture_output=True,text=True)
assert foreign.returncode and 'invalid epoch 143 hourly plan digest' in foreign.stderr
print(json.dumps({'uid':os.geteuid(),'gid':os.getegid(),'matches':rows,'invocation':os.environ['INVOCATION_ID'],'gate':check.stderr.strip(),'foreign_argv_exit':foreign.returncode}))
"""
    props=["User=sol","Group=horizon","MemoryMax=64M","MemorySwapMax=0","CPUQuota=25%","TasksMax=32","RuntimeMaxSec=30",
           "ProtectSystem=strict","ProtectHome=read-only","NoNewPrivileges=yes","PrivateTmp=yes","PrivateDevices=yes",
           "PrivateNetwork=yes","CapabilityBoundingSet=","WorkingDirectory="+str(RUN),"ReadWritePaths="+str(RUN),
           "BindReadOnlyPaths="+" ".join(f"{a}:{b}" for a,b in bindings.items())]
    name="horizon-hourly-fourth-projection-"+str(time.time_ns())+".service"
    cmd=["systemd-run","--wait","--quiet","--pipe","--service-type=exec","--unit="+name,
         *["--property="+p for p in props],"--","/usr/bin/python3","-IB","-c",payload,json.dumps(expected),str(ALIAS/"hold-143")]
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
    need(result.returncode==0,"UID projection failed "+result.stderr)
    result=json.loads(result.stdout)
    need(len(result["invocation"])==32 and set(result["matches"])==set(expected) and not (barrier/"allow").exists()
         and not (Path("/sys/fs/cgroup/system.slice")/name).exists(),"projection still live or incomplete")
    return dict(unit=name,properties=props,source_bindings=bindings,binding_evidence=result,production_started=False)


def journal_fixture(scratch, contract):
    old=read(OLD_PROGRESS)
    pre=read(STATIC)["contract"]
    stage=scratch/"capture";stage.mkdir(mode=0o700)
    dirs=[stage/"receipts",stage/"barrier",stage/"proc",stage/"cg"]
    for d in dirs:d.mkdir(mode=0o700)
    recdir=dirs[0]
    cap=runpy.run_path(str(BASE/"operator-v1/capture_fourth_hourly143.py"))["capture"]
    ctx=cap.__globals__
    launch=runpy.run_path(str(BASE/"operator-v1/launch_fourth_hourly143.py"))
    pin=lambda p:reference(p)
    actor=read(old["held_owner"])
    iid="9"*32;timer="8"*32;pid=actor["producer_pid"];worker=old["worker_pid"]
    unit=contract["unit"]; guard=contract["guard_timer"].removesuffix(".timer")
    plan=read(actor["guard_plan"]);plan.update(unit=unit,invocation_id=iid,worker_root=str(RUN),receipt_directory=str(recdir))
    plan_ref=save(stage/"PLAN.json",plan)
    actor=dict(actor,producer_invocation_id=iid,guard_timer_invocation_id=timer,unit=unit,contract=pre,guard_plan=plan_ref)
    held=stage/"HELD_OWNER.json";save(held,actor)
    permit=stage/"barrier/allow";persist(permit,iid.encode())
    native=dict(InvocationID=iid,MainPID=str(pid),ActiveState="active",ControlGroup="/system.slice/"+unit,Job="")
    timer_state=dict(InvocationID=timer,ActiveState="active",BindsTo=unit,Job="")
    (stage/"cg/cgroup.procs").write_text(f"{pid}\n{worker}\n")
    for ident in (pid,worker):(stage/"proc"/str(ident)).mkdir()
    archived_worker=RUN/"scratch/.historical-runtime/fixture/bound-worker/historical-worker"
    (stage/"proc"/str(worker)/"exe").symlink_to(archived_worker)
    guard_rows=[]
    for key in ("guard_before","guard_after"):
        previous=old[key]["receipt"];row=read(previous)
        row.update(producer_invocation_id=iid,plan=plan_ref["path"],plan_sha256=plan_ref["sha256"],
                   guard_sha256=contract["guard"]["sha256"])
        row["producer"].update(invocation_id=iid,cgroup=native["ControlGroup"])
        guard_rows.append((recdir/Path(previous["path"]).name,row))
    def write_row(p,row):
        p.write_text(json.dumps(row));p.chmod(0o600)
    for p,v in guard_rows:write_row(p,v)
    event=int(datetime.fromisoformat(old["event_at"]).timestamp()*1_000_000)
    sel=dict(_SYSTEMD_UNIT=unit,_SYSTEMD_INVOCATION_ID=iid,_PID=str(pid),_BOOT_ID=actor["boot_id"].replace("-",""))
    text=old["journal_message"].replace("61794651/61801662","61801686/61808486")
    entries=[dict(sel,MESSAGE=ctx["CHECKPOINT"],__REALTIME_TIMESTAMP=str(event-2000000),__CURSOR="fourth-checkpoint-fixture"),
             dict(sel,MESSAGE=text,__REALTIME_TIMESTAMP=str(event),__CURSOR="fourth-progress-fixture")]
    def path(v):
        s=str(v)
        if s.startswith("/proc/"):return stage/"proc"/s.removeprefix("/proc/")
        if s=="/sys/fs/cgroup":return FixtureCgroup()
        return Path(s)
    class FixtureCgroup:
        def __truediv__(self,other):
            need(other=="system.slice/"+unit,"foreign fixture cgroup");return stage/"cg"
    def take(p):
        if p==stage/"proc"/str(worker)/"exe":
            return dict(path=str(p),sha256=contract["worker"]["sha256"])
        return pin(p)
    def get_ticks(ident):
        need(ident in (worker,pid),"foreign pid")
        return old["worker_start_ticks"] if ident==worker else actor["start_ticks"]
    ctx.update(BASE=stage,HELD=held,RECEIPTS=recdir,UNIT=unit,GUARD=guard,Path=path,ref=take,
               props=lambda which,*_:native if which==unit else timer_state,
               ticks=get_ticks,run=lambda *_:"\n".join(map(json.dumps,entries)),
               durable=lambda p,v:v)
    proof=cap()
    need(proof["slot"]==61801686 and proof["worker_pid"]==worker and proof["held_owner"]==pin(held)
         and proof["guard_before"]["receipt"]==pin(guard_rows[0][0]) and proof["guard_after"]["receipt"]==pin(guard_rows[1][0])
         and proof["transactions"]==old["transactions"] and not proof["archive_publication_authorized"],"first guard pair or journal order")
    def fail(call):
        try:return call() is None
        except (ValueError,AssertionError):return True
    neg={}
    timer_state["InvocationID"]="e"*32;neg["wrong_timer"]=fail(cap);timer_state["InvocationID"]=timer
    native["MainPID"]=str(pid+1);neg["wrong_parent"]=fail(cap);native["MainPID"]=str(pid)
    entries[1]["_PID"]=str(pid+1);neg["wrong_journal_pid"]=fail(cap);entries[1]["_PID"]=str(pid)
    entries[1]["__REALTIME_TIMESTAMP"]=str(event-3000000);neg["progress_before_restore"]=fail(cap);entries[1]["__REALTIME_TIMESTAMP"]=str(event)
    path0,row=guard_rows[0];write_row(path0,dict(row,plan_sha256="e"*64));neg["wrong_plan"]=fail(cap)
    write_row(path0,dict(row,workers=[[worker+1,28000]]));neg["wrong_worker"]=fail(cap)
    write_row(path0,dict(row,guard_sha256="e"*64));neg["wrong_guard_image"]=fail(cap)
    write_row(path0,row);path1,last=guard_rows[1];write_row(path1,dict(last,recorded_unix_seconds=last['recorded_unix_seconds']+60))
    neg["uncovered_marker"]=fail(cap)
    need(all(neg.values()),"incorrectly accepted a mismatched journal or native sample "+str(neg))
    return dict(source=OLD_PROGRESS,fixture=True,fourth_first=proof,refused=neg)


if __name__=="__main__":
    need(os.geteuid()==0 and __debug__,"run the projected fixture as root")
    stage=BASE/("static-qa-"+str(time.time_ns()));stage.mkdir(mode=0o700)
    data=read(STATIC);contract=read(data["contract"])
    result=dict(static=STATIC,guard=guard_scope(stage,contract),projection=projected(stage,contract),
                recorder=journal_fixture(stage,contract),fixture_only=True,producer_started=False)
    print(json.dumps(save(stage/"CHECKED.json",result)))
