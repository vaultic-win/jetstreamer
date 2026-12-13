"""Use the accepted V4 negative with a separate V5 EOF source and fresh V1 fit."""
from pathlib import Path
import runpy,time,os
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'common.py'));S=R['old']()
C=dict(S['C'],RUN=R['RUN'],EOF=R['KIT'],PROBE=R['UNIT'])
for name in ('root_gate','parent_inputs','published','lineage','alias','archived_fit','stream','drain_event','retained_root','closed'):
 globals()[name]=S[name]
pin,ref,bound=C['pin'],C['ref'],C['bound']
PARENT=C['PARENT'];FIT=C['FIT']
CAP=runpy.run_path(str(HERE/'capacity.py'))

def selection(source_sha,report,seconds,completion=None):
    assert seconds==90 and os.geteuid()==0
    retry,prior=R['publication'](source_sha)
    q=root_gate()
    source_ref=R['NEG_SOURCE']
    source=bound(source_ref)
    seal=q['sealed'](R['NEG'])
    assert source['schema']=='foundation-227-98265248-namespace-controls-v4'
    assert source['namespace_source_files']==published(source['revision'],q['origin'](),q,R['NEG'])
    d,w,cap,seals=S['parent_inputs'](source['parent_verified_drain'],source['worker_acceptance'],q)
    assert source['compiler_seals']==seals and source['native_release']==C['native']()
    assert source['fit_helper']==FIT and source['worker_ledger']==w['source_manifest']
    assert source['runner']==ref(R['NEG']/'fixture.py')
    assert C['identity'](C['EXEC']/'worker')['size']==source['worker_bytes']
    assert ref(C['EXEC']/'node')['sha256']==d['parent']['sha256'] and ref(C['EXEC']/'worker')['sha256']==w['artifact']['sha256']
    assert q['file'](C['GUARD'])
    scope_ref=ref(R['NEG']/'prospective-inputs.json')
    scope=C['scope_fields'](bound(scope_ref),source,d,cap)
    for row in scope['bindings']:
        if row['kind'] in ('genesis','predecessor_manifest','checkpoint_names'):
            assert ref(row['path'])==pin(row['path'],row['sha256'])
    assert S['lineage']['preserved'](source,scope,bound)
    S['alias']['check_original']()
    current=R['read'](retry['source'])
    inspected=CAP['review'](Path(current['checkout']),report,bound,S['closed'],completion,seconds)
    selected=dict(report=report,deadline_unix=inspected['report_deadline_unix'],reviewed=inspected,completion253=completion,
       maximum_seconds=seconds,release=CAP['native'](bound),accepted=inspected['controls'],seal=seal,eof_retry=retry,
       source=source_ref,scope=scope_ref,parent_drain=source['parent_verified_drain'],worker_acceptance=source['worker_acceptance'])
    S['deadline'](selected)
    return selected,scope

def live(basis,kit,ram,disk,selected):
    retry,prior=R['publication']()
    assert selected['eof_retry']==retry and kit==R['CODE']
    assert basis['completion']==selected['report'] and selected['source']==R['NEG_SOURCE']
    assert selected['scope']==R['PROSPECTIVE'] and selected['seal']==prior['root_gate']()['sealed'](R['NEG'])
    assert selected['release']==CAP['native'](bound) and selected['maximum_seconds']==90
    assert ram==3<<30 and disk==144<<20
    current=R['read'](retry['source'])
    inspected=CAP['review'](Path(current['checkout']),selected['report'],bound,S['closed'],selected['completion253'],90)
    assert inspected==selected['reviewed'] and inspected['controls']==selected['accepted']
    quote=CAP['live'](basis,kit,{38,39,40,41},ram,disk,selected['report'],bound,
      runpy.run_path(str(HERE/'fixture_eof.py'))['props'],inspected,90)
    assert quote['cpus']==[38,39,40,41] and quote['siblings']==[102,103,104,105]
    assert min(quote['margins'].values())>=0
    return quote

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


def archived_fit(quote,seconds):
    assert seconds==90
    selected=quote['selection']
    retry,_=R['publication']()
    assert selected['eof_retry']==retry
    inspected=selected['reviewed']
    refs=CAP['archived'](inspected,bound)
    assert selected['accepted']==inspected['controls']==refs
    report=inspected['report']
    assert report==selected['report']
    assert selected['release']==quote['release']==CAP['native'](bound) and selected['maximum_seconds']==seconds
    assert selected['deadline_unix']==inspected['report_deadline_unix']
    fit=quote if seconds==180 else quote['held_ram_fit']
    assert fit['registered_controller_227'] is None and fit['report_deadline_unix']==selected['deadline_unix']
    assert fit['cpus']==sorted(C['PLACEMENT']) and fit['siblings']==[102,103,104,105]
    assert fit['ram_bytes']==quote['memory']==3<<30 and fit['persistent_bytes']==quote['disk']==CAP['DISK'][seconds]
    assert min(fit['margins'].values())>=0
    basis=bound(quote['census'])
    assert basis['completion']==report and basis['capacity']['required_disk_bytes']==quote['minimum_free_bytes']
    assert fit['owners']==sorted(basis['owners'])
    assert fit['guards']==sorted(v['unit'] for v in basis['periodic_guards'].values())
    return True
