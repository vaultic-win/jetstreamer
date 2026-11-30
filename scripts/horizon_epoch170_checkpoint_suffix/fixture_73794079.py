"""Exercise current 170 rows against the exact predecessor and the signed live fleet."""
from pathlib import Path
import json
import os
import runpy
import subprocess
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent


def exercise(directory, head, status_module='hourly170_from_73794079_status'):
    sys.path[:0] = [str(directory),str(HERE)]
    route = runpy.run_path(str(directory/"status_cycle.py"))[status_module]
    from following_prepare import need, read, reference, save
    from qualify_73787145 import refuse
    scope=route.interface()
    owner=Path(scope["actor_path"]).parent
    run=Path(scope["run"])
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and
         subprocess.check_output(["findmnt","-n","-o","FSTYPE","-T",str(owner)],text=True).strip()=="overlay",
         "projection fixture requires the private registration overlay")
    fleet=read(head)
    config=read(fleet["sole_next_observer"])
    route.contract.stopped_owner(fleet)
    need(route.preceding_handoff(fleet,config)==(fleet,config) and not fleet.get(route.FIELD)
         and all(row["epoch"]!=170 for row in fleet["actual_active_private_diagnostics"]),
         "different initial signed 170 or projected clock")
    captured=[]
    try:
        with tempfile.TemporaryDirectory(dir="/tmp",prefix="new-170-log-") as tmp:
            subprocess.run(["mount","--bind",tmp,str(run)],check=True)
            try:
                log=Path(scope["log"]);log.touch(mode=0o400,exist_ok=False)
                entry=log.stat()
                iid=uuid.uuid4().hex
                actor=dict(schema=route.gap.ACTOR_SCHEMA,unit=route.UNIT,interface=route.INTERFACE,
                    producer_invocation_id=iid,producer_pid=os.getpid(),boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                    start_ticks=int(Path("/proc/self/stat").read_text().rsplit(") ",1)[1].split()[19]))
                actor_ref=save(Path(scope["actor_path"]),actor);captured.append(actor_ref)
                grant=dict(schema=route.gap.RELEASE_SCHEMA,actor=actor_ref,producer_invocation_id=iid,interface=route.INTERFACE,
                           closed_comparison=scope["retained_comparison"],archive_publication_authorized=False)
                release=save(Path(scope["release_path"]),grant);captured.append(release)
                unit=dict(Id=route.UNIT,MainPID=str(actor["producer_pid"]),InvocationID=iid)
                row=dict(phase="bootstrap",epoch=170,unit=unit,actor=actor,actor_ref=actor_ref,interface=route.INTERFACE,
                         closed_comparison=scope["retained_comparison"],release=release,observer=fleet["observer"],
                         resource_credit_bytes=0,canonical_replay_claimed=False,archive_publication_authorized=False,observer_config=None)
                watch=dict(range="170",producer_unit=route.UNIT,controller_unit=route.UNIT,expected_producer_invocation_id=iid,
                           expected_controller_invocation_id=iid,scratch_path=str(run/"scratch"),
                           worker_executable_basename="historical-worker",append_log=dict(path=str(log),device=entry.st_dev,inode=entry.st_ino))

                def view(current, extra=(), config_row=None):
                    current_config = current["observer_config"] if config_row is None else config_row
                    expanded = dict(config,diagnostic_replays=config["diagnostic_replays"]+([current_config] if current_config else []))
                    merged = dict(fleet,actual_active_private_diagnostics=[*fleet["actual_active_private_diagnostics"],current,*extra],
                                  **{route.FIELD:current})
                    return route.preceding_handoff(merged,expanded)

                worker=dict(row,phase="worker",observer_config=watch)
                for sample in (row,worker):
                    retained,clock=view(sample)
                    need(retained["actual_active_private_diagnostics"]==fleet["actual_active_private_diagnostics"]
                         and clock==config and retained[route.FIELD]==sample and retained["sole_next_timer"]==fleet["sole_next_timer"],
                         "incorrect historical 170 projection or clock")
                cases=dict(duplicate=lambda:view(row,(row,)),actor=lambda:view(dict(row,actor=dict(actor,producer_pid=1))),
                    pid=lambda:view(dict(row,unit=dict(unit,MainPID="1"))),invocation=lambda:view(dict(row,unit=dict(unit,InvocationID="0"*32))),
                    interface=lambda:view(dict(row,interface=scope["previous_interface"])),release=lambda:view(dict(row,release=actor_ref)),
                    checkpoint=lambda:view(dict(row,closed_comparison=release)),early_observer=lambda:view(dict(row,observer_config=watch)),
                    log=lambda:view(dict(worker,observer_config=dict(watch,append_log=dict(watch["append_log"],inode=entry.st_ino+1)))),
                    controller=lambda:view(dict(worker,observer_config=dict(watch,controller_unit=route.contract.previous.UNIT))),
                    foreign_config=lambda:view(worker,config_row=dict(watch,scratch_path=str(run/"foreign"))))
                failures={name:refuse(call) for name,call in cases.items()}
                return dict(signed_fleet=head,bootstrap_projected=True,worker_projected=True,foreign_refusals=failures,
                            observer=fleet["sole_next_observer"],timer=fleet["sole_next_timer"],private_fixture=True)
            finally:
                subprocess.run(["umount",str(run)],check=True)
    finally:
        for item in reversed(captured):
            path=Path(item["path"])
            need(reference(path)==item and path.parent==owner,"fixture artifact changed")
            path.unlink()


if __name__=="__main__":
    os.umask(0o077)
    print(json.dumps(exercise(Path(sys.argv[1]),dict(path=sys.argv[2],sha256=sys.argv[3]), *sys.argv[4:])))
