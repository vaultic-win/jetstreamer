"""Replay retained native compiler identity evidence and test both ownership sides of its sublease."""
from copy import deepcopy
from pathlib import Path
import runpy
from types import FunctionType


def with_globals(fn, **changes):
    return FunctionType(fn.__code__,fn.__globals__|changes,fn.__name__,fn.__defaults__,fn.__closure__)


def rejects(fn, *args):
    try:
        fn(*args)
    except (ValueError,KeyError):
        return True
    return False


def qualification(candidate, scope, quote):
    api=runpy.run_path(str(Path(candidate["path"]).with_name("compiler143_census.py")))
    historical=dict(path=str(api["STAGE"]/"attempt-1796019083046421616/NATIVE_BOUND.json"),
                    sha256="1237374b8e186e086b98e6b509258859a99990aa387cebf5c4b8da09a1d291c9")
    snapshot=api["read"](historical)
    ticket=api["read"](snapshot["booking"])
    unit=ticket["unit"]
    native=dict(snapshot["native"],Job="",NRestarts="0",KillMode="control-group",Restart="no",TasksMax="256",
                PrivateNetwork="yes",PrivateMounts="yes",NoNewPrivileges="yes")
    # Use the accepted old launch and substitute only the candidate script path for this isolated fixture.
    args=[arg.replace("--slice=horizonaudit.slice","--slice=system.slice") for arg in ticket["argv"]]
    native["ControlGroup"]="/system.slice/"+unit
    snapshot=dict(snapshot,native=dict(snapshot["native"],ControlGroup=native["ControlGroup"]),operator_seal=scope["operator"])
    args[-2]=scope["script"]["path"]
    ticket=dict(ticket,argv=args,operator_seal=scope['operator'])
    seconds=int(next(s.split("=",1)[1] for s in ticket["limits"] if s.startswith("RuntimeMaxSec=")))
    ticket["runtime_seconds"]=seconds
    identify=with_globals(api["unit_identity"],run=lambda *args:f"t {seconds*1_000_000}")
    pid,iid,group=identify(unit,native,snapshot,ticket,scope)
    fixture=dict(unit=unit,invocation_id=iid,pid=pid,boot_id="fixture",start_ticks=42,
                 bound=historical,ram=api["RAM"],cpu_micros=api["CPU"],allocated_image_bytes=api["WORKSPACE"])
    def apply(subject,expected,proposed=False):
        fn=with_globals(api["account"],current=lambda:expected)
        fn(subject,proposed)
        return subject["fifth143_compiler_accounting"]
    def dummy(whole):
        data=deepcopy(whole)
        data["closed143_compute_return"]["compiler143"]=fixture
        return data
    whole=dummy(quote)
    limits=(whole["required_home"],whole["required_ram"])
    ordinary=apply(whole,fixture)
    checks=dict(previous_pid1_binding=(pid,iid,group)==(3005114,"4af7802768014898a52ce268f063881b","/system.slice/"+unit),
                charged_once=ordinary["active"] and not any(ordinary[k] for k in ("additional_ram","additional_home","additional_cpu"))
                    and limits==(whole["required_home"],whole["required_ram"]),
                actual_idle=api["current"]() is None,ram=rejects(identify,unit,dict(native,MemoryMax="1"),snapshot,ticket,scope),
                invocation=rejects(identify,unit,dict(native,InvocationID="1"*32),snapshot,ticket,scope),
                cgroup=rejects(identify,unit,dict(native,ControlGroup="/horizonaudit.slice/"+unit),snapshot,ticket,scope),
                stale_pid=rejects(identify,unit,dict(native,MainPID=str(pid+1)),snapshot,ticket,scope),
                restart=rejects(identify,unit,dict(native,NRestarts="1"),snapshot,ticket,scope),
                operator=rejects(identify,unit,native,snapshot,dict(ticket,operator_seal={}),scope),
                runtime=rejects(with_globals(api["unit_identity"],run=lambda *a:"t 6000000000"),unit,native,snapshot,ticket,scope),
                foreign_script=rejects(identify,unit,native,snapshot,dict(ticket,argv=args[:-2]+["/bin/false",args[-1]]),scope),
                prospective_replay=rejects(apply,dummy(quote),fixture,True),
                turnover=rejects(apply,dummy(quote),dict(fixture,pid=1)))
    for key,mutate in (
        ("shared_141",lambda q:q["base_169"]["native"]["observed_actors"].append(dict(epoch=141))),
        ("shared_143",lambda q:q["base_169"]["native"]["observed_actors"].append(dict(epoch=143))),
        ("ram_reservation",lambda q:q["third_hourly_143_accounting"].update(additional_ram=0)),
        ("image_reservation",lambda q:q["fifth143_preparation"].update(physical_compiler_bytes=0)),
        ("fourth_not_drained",lambda q:q["fourth_hourly_143_accounting"].update(phase="held"))):
        data=dummy(quote)
        mutate(data)
        checks[key]=rejects(apply,data,fixture)
    api["need"](all(checks.values()),"failed compiler qualification "+repr(checks))
    return checks
