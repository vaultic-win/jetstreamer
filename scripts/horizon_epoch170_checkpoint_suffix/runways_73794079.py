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
    result = subprocess.run(["systemctl","show",unit,"--all","-p",",".join(keys)],text=True,capture_output=True)
    state = dict(line.split("=",1) for line in result.stdout.splitlines())
    group = Path("/sys/fs/cgroup/system.slice")/unit
    need(result.returncode in (0,4) and set(state)==set(keys) and state["Id"]==unit and not state["Job"],
         "172 verifier is crossing a process boundary")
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
        success = "7ad2d189f7e94e70a38c781354912448"
        exits=[row for line in result.splitlines() if (row:=json.loads(line)).get("MESSAGE_ID") in
               (success,"d9b373ed55a64feb8242e02dbe79a49c")]
        need(len(exits)==1,"missing 172 verifier terminal after drain")
        charged = exits[0]["MESSAGE_ID"] != success
    return dict(started=ref,admission=started["admission"],charged=charged,ram=cost["ram_bytes"] if charged else 0,
                home=cost["home_bytes"] if charged else 0,cpu_on_retained_booking=cost["cpu_quota_micros"] if charged else 0)


def price(whole, decrease):
    amounts = shared_runways(whole,decrease)
    scan = scan172(whole)
    witness = whole["fifth162_exit_recorder"]
    need(witness["invocation"]=="6d470ad4f6ed423792da4b4008f10c8c" and not witness["resource_credit_bytes"]
         and (witness["home"],witness["ram"],witness["cpu"])==(2<<20,64<<20,50000)
         and witness["remaining_donor_cpu_micros"]==whole["third143_exit_recorder"]["remaining_donor_cpu_micros"],
         "missing shared fifth 162 witness or unprotected CPU")
    # P61 already charges this witness in required_home/required_ram. Also cover its receipt
    # under the installed 170 guard when the sum of simultaneous output runways is the larger bound.
    floor = amounts["guard_floor"]+witness["home"]
    growth = amounts["future_home_existing_booking"]+amounts["protected_143_remaining"]+sum(amounts["protected_peer_output"].values())
    required = max(amounts["required_home"],floor+growth)
    margin = min(amounts["home_margin"],whole["available_home"]-required-decrease)-scan["home"]
    ram = amounts["ram_margin"]-scan["ram"]
    return dict(amounts,required_home=required+scan["home"],required_ram=amounts["required_ram"]+scan["ram"],
                guard_floor=floor+scan["home"],home_margin=margin,ram_margin=ram,
                verification172=scan,exit162_witness=witness["booking"],fits=amounts["fits"] and min(ram,margin)>=0)
