"""Recheck the sealed parent and worker, then bind a single accepted report to one fixture."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import os
import re
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
KIT,CONTROL,PARENT,WORKER,FIT,NATIVE=(C[k] for k in ('KIT','CONTROL','PARENT','WORKER','FIT','NATIVE'))
ref,pin,bound=C['ref'],C['pin'],C['bound']
OPERATOR_DIGEST='52ac5ed70bc47ef6fda49fedf9e81c06cb1f7300d982377855ad58cdcb8cbfd8'
SOURCE_PATH=Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_namespace')
RUNTIME_NAMES={'contract.py','selection.py','fixture.py','fixture_eof.py','mount_namespace.py','guard_proof.py','worker_exec_probe.py','previous-scope.json','source-preparation.json','recipe-template.json','handoff.py'}
QUALIFICATION_SHA='ba204c0a542f931a671a6bf172fb94e12e9bf4aef766476903e441aa4748a410'


def root_gate():
    assert __debug__ and os.geteuid()==0
    assert ref(CONTROL/'qualification.py')==pin(CONTROL/'qualification.py',QUALIFICATION_SHA)
    q=runpy.run_path(str(CONTROL/'qualification.py'))
    assert q['RELEASE']==NATIVE
    q['file'](FIT)
    return q


def published(revision,tip,q,directory):
    assert re.fullmatch('[a-f0-9]{40}',revision)
    git=q['git']
    git('merge-base','--is-ancestor',C['PARENT_OP'],revision)
    git('merge-base','--is-ancestor',revision,tip)
    files={str(SOURCE_PATH/n):ref(directory/n)['sha256'] for n in RUNTIME_NAMES}
    for commit in (revision,tip):
        q['blobs'](commit,files)
    return files


def parent_inputs(drain_ref,worker_ref,q):
    """No reopening the Cargo disk. The parent validator already checked its offline readback."""
    assert drain_ref==pin(PARENT/'verified-drain.json',drain_ref['sha256'])
    assert worker_ref==pin(WORKER/'accepted-build.json',worker_ref['sha256'])
    assert worker_ref==C['WORKER_ACCEPTANCE']
    d,w=bound(drain_ref),bound(worker_ref)
    C['worker_fields'](worker_ref,w,bound(w['build']),bound(w['launch']))
    assert d['source_revision']==C['SOURCE_REV'] and d['operator_revision']==C['PARENT_OP']
    assert d['worker_binding']['path']==str(CONTROL/'verified-worker-input.json')
    assert d['build']['path']==str(PARENT/'output/build.json')
    assert w['source_manifest']['path']==str(WORKER/'controls/worker-sources.json')
    seals={kind:q['sealed'](p/'controls') for kind,p in [('parent',PARENT),('worker',WORKER)]}
    binding=bound(ref(CONTROL/'roster-binding.json'))
    op=binding['operator_sources']
    assert len(op)==114 and C['sha'](json.dumps(op,sort_keys=True,separators=(',',':')).encode())==OPERATOR_DIGEST
    assert binding['operator_revision']==C['PARENT_OP'] and binding['parent_revision']==C['SOURCE_REV']
    assert binding['release']==NATIVE and d['postexit_controls']==q['ACCEPTED']
    # These source files were verified in the actual parent checkout and its Rust seal.
    for name in ('common.py','launch.py','verify-drain.py','fit.py','qualification.py','history.py','contract.py'):
        expected=binding['controls'][name]
        assert ref(CONTROL/name)==expected and expected['sha256'] in op.values()
    real=runpy.run_path(str(CONTROL/'launch.py'))
    installed,release=real['check']()
    assert installed==binding and release['build']==q['ACCEPTED']['native']
    reader=real['M']
    assert reader['current_boot']()==w['boot_id']==d['boot_id']
    reader['success'](d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    assert d['clone_custody']==binding['released_custody'] and d['recovered_prefix']==binding['prefix']
    assert d['compiler_donor']==binding['donor_drain']
    assert bound(ref(WORKER/'controls/sources.json'))['operator_revision']==C['WORKER_OP']
    assert reader['WORKER_ACCEPTANCE']==worker_ref
    b=bound(d['build'])
    wb=bound(d['worker_binding'])
    assert wb==binding['worker_binding']
    recipe=bound(ref(CONTROL/'recipe.json'))
    cap=C['compiler_fields'](drain_ref,worker_ref,d,b,w,recipe,wb)
    runpy.run_path(str(CONTROL/'verify-drain.py'))['validate_build'](b,bound(b['source']),bound(d['admission']),recipe,d['invocation'])
    assert reader['file'](d['parent']) and reader['file'](w['artifact'])
    manifest=bound(w['source_manifest'])
    assert sum(row['bytes'] for row in manifest)==w['source_manifest']['bytes']
    tree=real['H']['TREE']
    texts=lambda names:{k:(tree/k).read_text() for k in names}
    C['source_order'](texts(C['EXECUTION_FILES']),d['native_registered_checkout_inputs'],texts(C['WORKER_FILES']),manifest)
    old=bound(C['PREVIOUS'])
    assert old['scope']==C['PREVIOUS_SCOPE'] and bound(old['scope'])==C['PRIOR']
    assert old['producer_drained'] is old['guard_drained'] is True
    assert old['worker_started'] is False and old['kernel_worker_execve_errno']=='EACCES'
    assert old['invocation']=='839dabc06b8242748921c4cad2e54899'
    return d,w,cap,seals


def selection(source_sha,report,seconds):
    assert __debug__ and os.geteuid()==0 and HERE==KIT and seconds in (90,180)
    q=root_gate()
    source_ref=pin(KIT/'source.json',source_sha)
    source=bound(source_ref)
    seal=q['sealed'](KIT)
    assert source['schema']=='foundation-227-98265248-namespace-controls-v1'
    assert source['namespace_source_files']==published(source['revision'],q['origin'](),q,KIT)
    d,w,cap,seals=parent_inputs(source['parent_verified_drain'],source['worker_acceptance'],q)
    assert source['compiler_seals']==seals and source['native_release']==NATIVE
    assert source['fit_helper']==FIT and source['worker_ledger']==w['source_manifest']
    assert source['runner']==ref(KIT/'fixture.py')
    assert C['identity'](KIT/'worker')['size']==source['worker_bytes']
    assert ref(KIT/'node')['sha256']==d['parent']['sha256'] and ref(KIT/'worker')['sha256']==w['artifact']['sha256']
    assert q['file'](C['GUARD'])
    scope_ref=ref(KIT/'prospective-inputs.json')
    scope=C['scope_fields'](bound(scope_ref),source,d,cap)
    for row in scope['bindings']:
        if row['kind'] in ('genesis','predecessor_manifest','checkpoint_names'):
            assert ref(row['path'])==pin(row['path'],row['sha256'])
    end=q['report'](report,q['ACCEPTED'],time.time())
    selected=dict(report=report,deadline_unix=datetime.fromisoformat(end.replace('Z','+00:00')).timestamp(),
             maximum_seconds=seconds,release=NATIVE,accepted=q['ACCEPTED'],seal=seal,
             source=source_ref,scope=scope_ref,parent_drain=source['parent_verified_drain'],worker_acceptance=source['worker_acceptance'])
    deadline(selected)
    return selected,scope


def deadline(selected):
    assert selected['maximum_seconds'] in (90,180)
    assert time.time()+selected['maximum_seconds']+90<selected['deadline_unix'],'wait for a fresh accepted completion'


def live(basis,kit,ram,disk,selected):
    q=root_gate()
    deadline(selected)
    assert basis['completion']==selected['report']
    assert selected['seal']==q['sealed'](KIT)
    assert selected['release']==NATIVE and selected['accepted']==q['ACCEPTED']
    assert selected['source']==ref(KIT/'source.json') and selected['scope']==ref(KIT/'prospective-inputs.json')
    assert kit==KIT and ram==3<<30
    assert disk=={180:(12<<30)+(144<<20),90:144<<20}[selected['maximum_seconds']]
    for receipt in (selected['parent_drain'],selected['worker_acceptance']):
        assert receipt==ref(receipt['path'])
    quote=runpy.run_path(FIT['path'])['live'](basis,kit,C['PLACEMENT'],ram,disk,selected['report'])
    assert quote['cpus']==[38,39,40,41] and quote['siblings']==[102,103,104,105]
    assert quote['ram_bytes']>=ram and quote['persistent_bytes']>=disk and min(quote['margins'].values())>=0
    deadline(selected)
    return quote


def stream(reference,folder,name='stdout'):
    path=folder/name
    assert reference==pin(path,reference['sha256'])
    m=path.lstat()
    assert m.st_uid==0 and m.st_nlink==1 and not m.st_mode&0o222
    assert path.resolve()==path and path.is_file() and m.st_size<8<<20
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==reference['sha256']
    if name=='stderr':
        assert raw==b''
        return None
    return json.loads(raw)


def drain_event(unit,iid,cursor,boot):
    helper=runpy.run_path(str(HERE/'fixture_eof.py'))
    keys=['ActiveState','MainPID','ControlPID','ControlGroup','Job']
    assert helper['props'](unit,keys)==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
    assert helper['pid1'](unit,iid,boot)==cursor


def retained_root(data,folder):
    path=folder/'consumed-fixture-root'
    assert path.resolve(strict=True)==path and path.is_dir()
    s=path.stat()
    assert s.st_uid==1000 and not list((path/'output').iterdir())
    if folder==KIT:
        assert (s.st_dev,s.st_ino)==(data['retained_device'],data['retained_inode'])
    else:
        assert (s.st_dev,s.st_ino)==(data['consumed_root_device'],data['consumed_root_inode'])
    return path


def negative_result(drain_sha,scope):
    drain_ref=pin(KIT/'verified-drain.json',drain_sha)
    d=bound(drain_ref)
    scope_ref=ref(KIT/'scope.json')
    assert scope==bound(scope_ref)
    assert d['fit']['path']==str(KIT/'fit.json')
    assert d['release']['path']==str(KIT/'release.json')
    assert d['guard_plan']['path']==str(KIT/'guard-plan.json')
    sample=KIT/'guard'/('sample-'+d['guard_invocation']+'.json')
    # The original guard sample is root-private 0600. Verify its literal digest
    # against the immutable drain and release without changing the sample.
    assert d['guard']==ref(sample) and sample.stat().st_uid==0 and sample.stat().st_nlink==1
    assert not sample.stat().st_mode&0o077
    guard=json.loads(sample.read_bytes())
    assert d['guard']==ref(sample)
    seen=stream(d['stdout'],KIT)
    stream(d['stderr'],KIT,'stderr')
    C['denial_fields'](d,scope,scope_ref,guard,seen)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert boot==d['boot_id']
    drain_event(C['UNIT'],d['invocation'],d['pid1_success_cursor'],boot)
    drain_event(C['UNIT'].replace('.service','-guard.service'),d['guard_invocation'],d['guard_pid1_success_cursor'],boot)
    quote,plan,release=map(bound,(d['fit'],d['guard_plan'],d['release']))
    assert quote['selection']['source']==ref(KIT/'source.json')
    assert quote['release']==NATIVE and quote['resources']==scope['resources']
    assert quote['cpus']==sorted(C['PLACEMENT']) and quote['siblings']==[102,103,104,105]
    assert quote['selection']['scope']==ref(KIT/'prospective-inputs.json')
    assert quote['selection']['maximum_seconds']==180 and min(quote['margins'].values())>=0
    assert release['guard_sample']==d['guard'] and release['ready']['invocation']==d['invocation']
    assert release['ready']['scope_sha256']==scope_ref['sha256']
    assert plan['unit']==C['UNIT'] and plan['invocation_id']==d['invocation']
    assert guard['plan_sha256']==d['guard_plan']['sha256'] and plan['worker_root']==str(C['ROOT'])
    assert plan['minimum_free_bytes']==quote['minimum_free_bytes']==guard['minimum_free_bytes']
    assert not os.path.lexists(C['ROOT'])
    retained=retained_root(d,KIT)
    trace=retained/'receipts/exec.trace'
    assert trace.stat().st_size<8<<20 and ref(trace)['sha256']==seen['exec_trace_sha256']
    path=runpy.run_path(str(KIT/'fixture.py'))['denied_worker_exec'](seen['node_log'],trace.read_text(),C['ROOT']/'scratch/.historical-runtime')
    assert path==seen['denied_bound_executable'] and ref(trace)['sha256']==seen['exec_trace_sha256']
    return dict(denial=drain_ref,denial_scope=scope_ref,denial_fit=d['fit'],denial_stdout=d['stdout'],denial_guard=d['guard'])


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
    previous=negative_result(drain_sha,scope)
    mounts=runpy.run_path(str(KIT/'mount_namespace.py'))
    helper=ref(KIT/'worker_exec_probe.py')
    d=eof_profile(scope,selected,mounts,mounts['metadata'],helper)
    runpy.run_path(helper['path'])['policy'](d)
    return previous,d
