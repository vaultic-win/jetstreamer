"""Inert access contract for the two v2 actors after their privilege drop."""
from pathlib import Path
def can_read(mode,uid,gid,actor_uid=1000,actor_gid=1000):
    return bool(mode & (0o400 if uid==actor_uid else 0o040 if gid==actor_gid else 0o004))
def plan(profile,kit):
    assert kit.name in ('horizon264-114149276-retained-workerless-dec12-v3','horizon264-114149276-retained-worker-eof-dec12-v4')
    rows=[*profile['readonly_bindings'],profile['worker_binding']]
    assert all(can_read(r['mode'],r['uid'],r['gid']) for r in rows)
    public=['fixture.py','namespace_inputs.py','mount_namespace.py','guard_proof.py','permission_plan.py','worker_exec_probe.py','source_policy.py','original-plan.json','epoch-hashes.txt']
    group=['scope.json','release.json','bootstrap-proof/remount.json','guard-proof-readable/sample.json']
    return dict(schema='foundation-264-114149276-inside-access-plan-v3',unit=profile['unit'],uid=1000,gid=1000,supplementary_groups=[],capabilities=[],no_new_privileges=True,
        kit_directory=dict(path=str(kit),uid=0,gid=0,mode=0o555),
        public_read=[dict(path=str(kit/n),uid=0,gid=0,mode=0o444) for n in public],
        group_read=[dict(path=str(kit/n),uid=0,gid=1000,mode=0o440) for n in group],
        group_directories=[dict(path=str(kit/n),uid=0,gid=1000,mode=0o2750) for n in ['bootstrap-proof','guard-proof-readable']],
        bound_input_read=[dict(path=r['destination'],uid=r['uid'],gid=r['gid'],mode=r['mode']) for r in rows],
        root_only_original_guard=dict(directory=str(kit/'guard'),directory_mode=0o700,file_mode_before=0o600,file_mode_frozen=0o400,inside_must_not_open=True),
        own_read_write=[dict(path=str(Path(profile['run_root'])/n),uid=1000,gid=1000,mode=0o700) for n in ['ledger','input','index','scratch','output','state','observer']],
        eof_copy=dict(directory=str(Path(profile['run_root'])/'scratch/worker-execution-proof'),directory_owner=[1000,1000],directory_mode=0o700,copy_owner=[1000,1000],copy_mode=0o555,stdout_stderr_mode=0o600,exec_exception='exact proof child only'),
        existing_read_only_images=[dict(path=profile['argv'][0],sha256=profile['node']['sha256']),dict(path=profile['worker_binding']['path'],sha256=profile['worker']['sha256'])],
        kernel_read_paths=['/proc/self/status','/proc/self/cgroup','/proc/self/ns/mnt','/proc/self/mountinfo','/proc/CHILD/{status,exe,cmdline,cgroup,ns/mnt,stat}','/sys/fs/cgroup/system.slice/UNIT/{memory.max,memory.swap.max}'],
        root_only_metadata=['source and control acceptances','original guard sample','guard plan','failed v1 evidence','runtime seal/publication checks'],
        python_no_bytecode=True,worker_executed_by_access_test=False,publication_authorized=False)
