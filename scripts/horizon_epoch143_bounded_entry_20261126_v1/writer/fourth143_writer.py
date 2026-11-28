"""Enroll the fourth 143 lane in the same census, status writer and cadence clock as its predecessor."""
import ast
import json
from pathlib import Path
import re

from fourth143_operator import BASE, once
from stage_next_hourly170_cadence import lift
from following_prepare import need, read

WRITER_SEAL = "9f3c016f605fe6c768669196b5336ea04a9d43b51c10084d81ad931bcd407416"
V92_QUALIFICATION = dict(path="/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73272879-20261128-v1/v92-fifth162-projection-ab5832e1fbbbcd72ad55ea236c941374fac8ecef/QUALIFIED.json",
                         sha256="fcd8d57b01e61d369c14a42f560496963f4760918407999dc09d41b65de557f3")
INTERFACE169 = "97968706fcc5b48f9baf48ea879c4bb7da5d11e76acb0976abe5f7c8c9e29a22"
IID = "41c5ecff798649b58ca2c8a2fdd9971e"


def reader(source, static):
    # The accepted third-hourly adapter already implements ETA, history and conditional status writes.
    body=source[:source.index("RETRY_SCOPE =")]
    body=once(body,"import ram_retry143 as previous","import third_hourly143 as previous\nimport fourth143_guard as telemetry")
    body=once(body,"bootstrap=61_794_627, terminal=61_801_662","bootstrap=61_801_662, terminal=61_808_486")
    body=once(body,"3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e",static["contract"]["sha256"])
    body=(body.replace("epoch143-third-hourly", "epoch143-fourth-hourly").replace('interval="third"','interval="fourth"')
          .replace("contract-v2/","contract-v1/").replace("private143_third_","private143_fourth_")
          .replace("61,794,627","61,801,662").replace("epoch 143 third","epoch 143 fourth")
          .replace("Private third-hourly","Private fourth-hourly"))
    body=once(body,'def original_census(context, parent):','def census(context, parent):')
    body=once(body,"private-second-hourly-independent-acceptance","private-third-hourly-independent-acceptance")
    body=once(body,"004593b7e31f4568b153befabbd4e0c9",IID)
    body=once(body,"recheck(parent, previous.PROFILE)","recheck(parent, previous.current_profile())")
    body=once(body,"state, current_profile())","state, PROFILE)")
    body=once(body,'ACTOR_FIELD =','PROFILE.guard_directory = telemetry.RECEIPTS\nPROFILE.guard_reader = telemetry\nACTOR_FIELD =')
    return body+'''
def legacy_fleet(fleet):
    row = fleet.get(PROFILE.field)
    if row is None:
        return fleet
    need(row['actor']['contract']==PROFILE.contract and checked(row['held_owner'])==row['actor']
         and row['unit']['Id']==PROFILE.unit and row['actor']['unit']==PROFILE.unit,
         'foreign fourth epoch 143 row')
    rows = fleet['actual_active_private_diagnostics']
    if active(row):
        need([r for r in rows if r['epoch']==143]==[row] and row['actor']['producer_invocation_id']==row['unit']['InvocationID']
             and not row['archive_publication_authorized'] and not row['resource_credit_bytes'],
             'different current fourth 143 owner')
    else:
        need(row['phase']=='terminal' and row not in rows,'closed fourth 143 still claims compute')
    return dict({k:v for k,v in fleet.items() if k!=PROFILE.field},actual_active_private_diagnostics=[r for r in rows if r!=row])
'''


def transition(owner, package, active, static):
    return f'''from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
import transition_v92 as prior
import fourth_hourly143 as route

assembly = prior.assembly
V92_OWNER = {owner!r}
V92_PACKAGE = {package!r}
V92_SHA = V92_OWNER["sha256"]
V92_SEAL = V92_PACKAGE["sha256"]
V92_READY = {active["ready"]["sha256"]!r}
V92_QUALIFICATION = {V92_QUALIFICATION!r}
CONTRACT = {static["contract"]!r}
OPERATOR = {static["operator"]!r}
CHECKPOINT = {IID!r}


def native_assignments(fleet):
    protected, closed = prior.native_assignments(route.legacy_fleet(fleet))
    need(closed.get(route.previous.current_profile().unit)==CHECKPOINT, "third 143 has no matched terminal")
    row = fleet.get(route.PROFILE.field)
    if row:
        route.recheck(row,route.PROFILE)
        iid = row["actor"]["producer_invocation_id"]
        unit = route.PROFILE.unit
        need(iid!=CHECKPOINT and unit not in protected and unit not in closed and
             row["actor"]["contract"]==CONTRACT and checked(row["held_owner"])==row["actor"], "unbound fourth 143")
        if row["phase"]=="terminal":
            need(row["native_terminal"]["invocation_id"]==iid, "foreign fourth terminal")
            closed[unit]=iid
        else:
            need(row["unit"]["InvocationID"]==iid and row["guard"] and route.active(row),"foreign fourth guard")
            protected[unit]=dict(unit=unit,iid=iid,pid=row["unit"]["MainPID"],intent=row["held_owner"])
    return protected, closed


def ready(api, head, seal):
    owner=checked(V92_OWNER)
    inherited=checked(owner["ready"])
    fleet=checked(head)
    old=Path(V92_PACKAGE["path"]).parent
    current=api["CURRENT"].parent
    contract=checked(CONTRACT)
    accepted=checked(contract["prefix_acceptance_original"])
    need(head==bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns))
         and owner["ready"]["sha256"]==V92_READY and inherited["package"]==checked(V92_QUALIFICATION)["candidate"]==V92_PACKAGE
         and owner["new"]["program"]==str(old/"status_cycle.py") and contract["operator"]==OPERATOR
         and accepted["producer_invocation_id"]==contract["predecessor_iid"]==CHECKPOINT
         and contract["start_slot"]==61_801_663 and contract["last_slot"]==61_808_486
         and inherited["checkpoint169_73272879_interface"]["sha256"]=={INTERFACE169!r}
         and inherited["fifth162_third_interface"] and inherited["hourly170_from_73787145_interface"]
         and inherited["third143_guard_retry"] and not contract["replay_dispatch_authorized"],
         "incomplete fourth hourly registration")
    protected,closed=native_assignments(fleet)
    need(route.PROFILE.field not in fleet and route.PROFILE.unit not in protected and route.PROFILE.unit not in closed
         and not (route.PROFILE.base/"HELD_OWNER.json").exists()
         and route.observe(type("Context",(),{{"fleet":fleet}})(),route.PROFILE) is None, "fourth producer already enrolled")
    cfg,timer=fleet["sole_next_observer"],fleet["sole_next_timer"]
    sample=clock(api,fleet,api["sealed"](cfg),timer,cfg)
    copies={{k:bound(current/Path(v["path"]).name) for k,v in inherited.items()
           if k!="package" and isinstance(v,dict) and "path" in v and Path(v["path"]).parent==old}}
    return inherited | copies | dict(package=seal,old_owner=V92_OWNER,fleet=head,config=cfg,timer=timer,
        completed_sample=sample,protected_private_assignments=protected,terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(),fourth_hourly143_contract=CONTRACT,
        fourth_hourly143_previous_writer_qualification=V92_QUALIFICATION,
        fourth_hourly143_prefix=contract["prefix_acceptance"],fourth_hourly143_operator=OPERATOR,
        fourth_hourly143_reader=bound(current/"fourth_hourly143.py"),fourth_hourly143_guard=bound(current/"fourth143_guard.py"))


def validate(api, proposed, seal):
    now=ready(api,proposed["fleet"],seal)
    need(now==proposed or proposed["completed_sample"] is None and now["completed_sample"] is not None and
         dict(now,completed_sample=None)==proposed, "changed clock before fourth handoff")
'''


def derive(files, owner, active, ready, static, revision, guard_body):
    old=Path(ready["package"]["path"]).parent
    new=old.with_name("tools-cold168-retry5-failed166-v93-entry146")
    qualified=read(V92_QUALIFICATION)
    need(qualified["candidate"]==ready["package"] and qualified["end_to_end"]["exact_cli_exit"]==0
         and qualified["end_to_end"]["fixture_lock_transferred"] and not qualified["end_to_end"]["production_lock_transferred"]
         and not qualified["activated"] and not qualified["launched"],"missing independently qualified V92 correction")
    need(old.name=="tools-cold168-retry5-failed166-v92-entry146"
         and Path(owner["path"])==old.parent/"FAILED166_CADENCE_V92_ACTIVE.json"
         and active["new"]["program"]==str(old/"status_cycle.py") and read(active["ready"])==ready
         and ready["package"]["sha256"]==WRITER_SEAL
         and ready["checkpoint169_73272879_interface"]["sha256"]==INTERFACE169,"different V92 or 169 scope")
    get=lambda name:files[name][0].decode()
    source=lift(get("status_cycle.py"),92,93)
    def add_line(text, anchor, extra):
        match,=re.finditer(r"^( *)"+re.escape(anchor)+"$",text,re.M)
        return once(text,match[0],match[0]+"\n"+match[1]+extra)
    source=add_line(source,"import transition_v93","import fourth_hourly143")
    source=add_line(source,"modules.append(transition_v93)","modules.extend([fourth_hourly143,fourth_hourly143.telemetry])")
    source=once(source,"            status143 = third_hourly143","            status143 = fourth_hourly143 if FAILED166_VERSION >= 93 else third_hourly143")
    source=once(source,"                    forecaster = third_hourly143","                    forecaster = fourth_hourly143 if FAILED166_VERSION >= 93 else third_hourly143")
    source=once(source,"            successor = third or successor","            fourth = fleet.get(fourth_hourly143.PROFILE.field) if FAILED166_VERSION >= 93 else None\n            successor = fourth or third or successor")
    source=once(source,"if third else 'Private second-hourly interval and canonical delivery planning.')",
                "if third else 'Private second-hourly interval and canonical delivery planning.')\n                if fourth:\n                    entry['current_status_scope']='Private fourth-hourly interval and canonical delivery planning.'")
    hourly=once(get("hourly_population.py"),"import third_hourly143 as third","import third_hourly143 as third\nimport fourth_hourly143 as fourth")
    anchor="    rows.append((third.current_profile(), third.census(context, current)))"
    hourly=once(hourly,anchor,anchor+"\n    rows.append((fourth.PROFILE,fourth.census(context,rows[-1][1])))")
    first=once(get("first_hourly143.py"),"ref, sample = third143_guard.latest(actor, plan)",
               'ref, sample = getattr(profile,"guard_reader",third143_guard).latest(actor, plan)')
    old_route=get("checkpoint169_73272879_route.py")
    # The prior transition checks a fresh authenticated fleet as well as the value passed by V93.
    old_route=once(old_route,"def legacy_fleet(fleet):\n","def legacy_fleet(fleet):\n    from fourth_hourly143 import legacy_fleet as before_fourth\n    fleet = before_fourth(fleet)\n")
    cut=re.sub(r"(cutover|[vV])(91|92)",lambda m:m[1]+str(int(m[2])+1),get("cutover92.py"))
    cut=once(cut,read(read(ready["old_owner"])["ready"])["package"]["sha256"],ready["package"]["sha256"])
    cut=once(cut,ready["old_owner"]["sha256"],owner["sha256"])
    changed={"fourth_hourly143.py":reader(get("third_hourly143.py"),static),"fourth143_guard.py":guard_body,
             "transition_v93.py":transition(owner,ready["package"],active,static),"status_cycle.py":source,
             "cutover93.py":cut,"hourly_population.py":hourly,"checkpoint169_73272879_route.py":old_route,"first_hourly143.py":first}
    for name,count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        anchor=repr(old.name)+")"
        need(get(name).count(anchor)==count,"different "+name+" program allowlist")
        changed[name]=get(name).replace(anchor,repr(old.name)+", "+repr(new.name)+")")
    for name,body in changed.items():ast.parse(body,filename=name)
    result={n:v for n,v in files.items() if n!="SHA256SUMS"}
    result.update({n:(v.encode(),files.get(n,(None,0o444))[1]) for n,v in changed.items()})
    result["SOURCE.json"]=(json.dumps(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready["package"],
        fourth_hourly143_contract=static["contract"],corrected_v92_qualification=V92_QUALIFICATION,
        fourth_hourly143_operator=static["operator"],updated=sorted(changed)),sort_keys=True,indent=2).encode()+b"\n",0o444)
    return new,result
