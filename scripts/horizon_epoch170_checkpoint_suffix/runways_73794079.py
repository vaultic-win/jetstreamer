"""Include the independently admitted epoch 172 verifier in this 170 guard and quote."""
import json
from pathlib import Path
import subprocess

from following_prepare import need, read
import hourly170_from_73794079 as route
from runways_73787145 import price as shared_runways


def scan172(whole):
    ref = read(read(read(route.INPUT)["intent"])["price"])["scan172"]
    started = read(ref)
    admission = read(started["admission"])
    cost, plan = admission["registered_172_charge"],started["plan"]
    unit = plan["unit"]
    origin = whole["original_172_accounting"]
    need(admission["fits"] and not admission["resource_credit_bytes"] and plan==admission["plan"] and plan["epoch"]==172
         and unit==cost["unit"]=="horizon-172-original-private-verification-20261128-v1.service"
         and (cost["home_bytes"],cost["ram_bytes"],cost["cpu_quota_micros"])==(16<<20,2<<30,500000)
         and all(cost[k]==plan[k] for k in ("home_bytes","ram_bytes","cpu_quota_micros","archive_scratch_bytes"))
         and origin["phase"]=="committed" and admission["cpu_placement"]["original_producer"]==origin["invocation_id"]
         and origin["producer_quota_micros"]==cost["cpu_quota_micros"],"different admitted 172 verification")
    keys = ("Id","InvocationID","MainPID","ControlPID","ControlGroup","ActiveState","MemoryMax","MemorySwapMax","CPUQuotaPerSecUSec","Job")
    rows = subprocess.check_output(["systemctl","show",unit,"--all","-p",",".join(keys)],text=True)
    state = dict(line.split("=",1) for line in rows.splitlines())
    group = Path("/sys/fs/cgroup/system.slice")/unit
    need(state["Id"]==unit and not state["Job"],"172 verifier is crossing a process boundary")
    if state["ActiveState"]=="active":
        need(state["InvocationID"]==started["invocation"] and int(state["MainPID"])==started["pid"]
             and state["ControlGroup"]=="/system.slice/"+unit and state["MemoryMax"]==str(cost["ram_bytes"])
             and state["MemorySwapMax"]=="0" and (group/"cpu.max").read_text().split()==["50000","100000"]
             and state["MainPID"] in (group/"cgroup.procs").read_text().split(),"unrecognized active 172 verifier")
        charged = True
    else:
        need(state["ActiveState"] in ("failed","inactive") and state["MainPID"]==state["ControlPID"]=="0"
             and not group.exists(),"unreconciled 172 verifier")
        result=subprocess.check_output(["journalctl","-q","--no-pager","-o","json","_PID=1","_UID=0",
            "UNIT="+unit,"INVOCATION_ID="+started["invocation"]],text=True)
        exits=[row for line in result.splitlines() if (row:=json.loads(line)).get("MESSAGE_ID") in
               ("7ad2d189f7e94e70a38c781354912448","be02cf6855d2428ba40df7e9d022f03d")]
        need(len(exits)==1,"missing 172 verifier terminal after drain")
        charged = False
    return dict(started=ref,admission=started["admission"],charged=charged,ram=cost["ram_bytes"] if charged else 0,
                home=cost["home_bytes"] if charged else 0,cpu_on_retained_booking=cost["cpu_quota_micros"] if charged else 0)


def price(whole, decrease):
    amounts = shared_runways(whole,decrease)
    scan = scan172(whole)
    additional_ram, additional_home = scan["ram"], scan["home"]
    registered = whole.get("registered_172_verification")
    if registered:
        need(registered["started"]==scan["started"] and registered["charged"]==scan["charged"]
             and registered["ram"]==additional_ram and registered["home"]==additional_home,
             "different shared 172 verifier charge")
        additional_ram = additional_home = 0
    margin = amounts["home_margin"]-additional_home
    ram = amounts["ram_margin"]-additional_ram
    return dict(amounts,required_home=amounts["required_home"]+additional_home,required_ram=amounts["required_ram"]+additional_ram,
                guard_floor=amounts["guard_floor"]+additional_home,home_margin=margin,ram_margin=ram,
                verification172=scan,fits=amounts["fits"] and min(ram,margin)>=0)
