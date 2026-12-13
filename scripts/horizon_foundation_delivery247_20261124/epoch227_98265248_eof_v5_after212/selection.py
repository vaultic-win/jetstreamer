"""Use the accepted V4 negative with a separate V5 EOF source and fresh V1 fit."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'common.py'));S=R['old']()
C=dict(S['C'],RUN=R['RUN'],EOF=R['KIT'],PROBE=R['UNIT'])
for name in ('root_gate','parent_inputs','published','lineage','alias','archived_fit','stream','drain_event','retained_root','closed'):
 globals()[name]=S[name]
pin,ref,bound=C['pin'],C['ref'],C['bound']
PARENT=C['PARENT']

def selection(source_sha,report,seconds,completion=None):
 assert seconds==90
 retry,prior=R['publication'](source_sha)
 selected,scope=prior['selection'](R['NEG_SOURCE']['sha256'],report,seconds,completion)
 selected['eof_retry']=retry
 return selected,scope

def live(basis,kit,ram,disk,selected):
 retry,prior=R['publication']()
 assert selected['eof_retry']==retry and kit==R['CODE']
 return prior['live'](basis,R['NEG'],ram,disk,selected)

def eof_profile(scope,selected,mounts,meta,helper):
    rows=[]
    worker={'kind':'historical_worker',**scope['worker']}
    for original,target in zip([*scope['bindings'],worker],mounts['DESTINATIONS'],strict=True):
        source=meta(original['path'])
        if original['kind']!='historical_worker':
            assert all(source[k]==original[k] for k in ('device','inode','size','ctime_ns','mtime_ns'))
        else:
            assert source['size']==scope['resources']['worker_copy_bytes']
        rows.append(dict(source,path=original['path'],destination=str(C['RUN']/target),kind=original['kind'],sha256=original['sha256']))
    mounts['validate_bindings'](rows,C['RUN'])
    route=dict(schema='foundation-227-98265248-copied-worker-route-v1',
        parent_revision=C['SOURCE_REV'],historical_source_sha256=C['HISTORICAL'],
        worker_source_sha256=C['WORKER_FILES']['historical-runtime/v1_6_25/worker/src/main.rs'],
        protocol_source_sha256=C['WORKER_FILES']['historical-runtime/protocol-schema/src/lib.rs'],
        worker_ledger=scope['source']['worker_ledger'],worker_acceptance=selected['worker_acceptance'],
        parent_drain=selected['parent_drain'],method='hash-copy-then-exec',source_mount_noexec=True,
        runtime_copy_mode=0o555,guarded_probe_required=True,probe_protocol_frames=0,
        probe_maximum_seconds=5,probe_maximum_copy_bytes=12<<20,
        probe_directory=str(C['RUN']/'scratch/worker-execution-proof'),probe_helper=helper)
    return dict(unit=C['PROBE'],run_root=str(C['RUN']),last_slot=98265248,production_admitted=False,
        readonly_bindings=rows[:-1],worker_binding=rows[-1],worker=scope['worker'],node=scope['node'],
        environment={'JETSTREAMER_HISTORICAL_WORKER_V1_6_25':rows[-1]['destination']},
        guard=scope['guard'],worker_execution_route=route,parent_source=pin(PARENT/'output/jetstreamer-node',scope['node']['sha256']),
        source_acceptance=selected['parent_drain'],source=C['TEMPLATE']['source_census'],
        source_revision=C['SOURCE_REV'],worker_acceptance=selected['worker_acceptance'])


def eof_inputs(drain_sha,scope,selected):
 assert pin(R['NEG']/'verified-drain.json',drain_sha)==R['NEGATIVE']
 previous=S['negative_result'](drain_sha,scope)
 mounts=runpy.run_path(str(HERE/'mount_namespace.py'))
 helper=ref(HERE/'worker_exec_probe.py')
 d=eof_profile(scope,selected,mounts,mounts['metadata'],helper)
 runpy.run_path(helper['path'])['policy'](d)
 return previous,d
