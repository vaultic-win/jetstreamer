"""Adapt the pinned prior fixture text. Rendering never imports an operation."""
import ast,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
DONOR=Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12/operational-source/namespace_fixture.py')
DONOR_SHA='f27642e5a9e0d5d91991e358d835b54308d941d17957cfc0a13a768e6a984288'
def once(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
def render(phase):
    assert phase in ('workerless','eof')
    raw=DONOR.read_bytes();assert hashlib.sha256(raw).hexdigest()==DONOR_SHA
    s=raw.decode()
    s=s.replace('115155416','115161723').replace('retained-workerless-dec12-v2','retained-workerless-dec12-v1').replace('retained-namespace-dec12-v2','retained-namespace-dec12-v1').replace('qualification-266-115161723-retained-v2','qualification-266-115161723-retained-v1')
    s=once(s,"CPU=60; GUARD_CPU=61",f"CPU=60; GUARD_CPU=61\nPHASE={phase!r}")
    s=s.replace("horizon212-91671049-controls-dec12-v3-native",'horizon212-91677935-controls-retained-v998-dec12-v1-native')
    s=s.replace('9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df','4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111')
    s=s.replace('8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab','2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
    s=s.replace('foundation-266-recorder-workerless-namespace-v2','foundation-266-115161723-'+phase+'-namespace-v1')
    s=s.replace('snapshot verification: 5 snapshot hash(es)','snapshot verification: 6 snapshot hash(es)').replace('4 post-bootstrap checkpoint(s)','5 post-bootstrap checkpoint(s)')
    begin=s.index('def profile():');end=s.index('\ndef launch():',begin)
    s=s[:begin]+'''def profile():
    check=inputs()
    binding,plan,d=check['package'](KIT,PHASE)
    for row in [*d['readonly_bindings'],d['worker_binding']]:
        check['validate_identity'](row,check['metadata'](row['path']))
    return d
'''+s[end:]
    s=once(s,'def launch():','def launch(negative_sha=None):')
    s=once(s,"    d=profile(); b=bound(d['parent_build']); index=RUN/'ledger/compact-indexes'; inst=RUN/'ledger/historical-worker'",'''    d=profile(); b=bound(d['parent_build']); index=RUN/'ledger/compact-indexes'; inst=RUN/'ledger/historical-worker'
    check=inputs();binding=bound(ref(KIT/'source-binding.json'))
    assert b['source_revision']==d['source_revision']
    negative=check['negative_receipt'](negative_sha,binding) if PHASE=='eof' else None
    assert PHASE=='eof' or negative_sha is None
    controls=check['authenticate_controls'](binding)''')
    s=once(s,"        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); quote=fit(*quote_args)","        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)\n        assert check['authenticate_controls'](binding)==controls\n        quote=fit(*quote_args)\n        quote['qualified_controls']=controls")
    s=once(s,"'host_mount_namespace':host_namespace,'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}","'host_mount_namespace':host_namespace,'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'negative_fixture':negative}")
    s=once(s,"    assert release['ready']==ready",'''    assert release['ready']==ready
    sample=bound(release['guard_sample'])
    assert sample['producer_invocation_id']==ready['invocation']
    assert sample['producer_stop_enabled'] and sample['trip_reason'] is None and sample['workers']==[]
    assert not sample['root_physical_observation']['exceeds_budget']''')
    s=once(s," and observed['exit']!=0"," and observed['exit']==(1 if PHASE=='workerless' else 0)")
    s=once(s,"schema='foundation-266-retained-115161723-workerless-namespace-drain-v2'","schema='foundation-266-115161723-'+PHASE+'-namespace-drain-v1'")
    s=once(s,"repair_binding=ref(KIT/'failure-binding.json'),","source_acceptance=binding['acceptance'],source_candidate=binding['candidate'],negative_fixture=negative,")
    s=once(s,"fixture_drained=True,namespace_preflight_passed=True,worker_started=False,production_admitted=False", "fixture_drained=True,namespace_preflight_passed=True,worker_started=PHASE=='eof',copied_worker_eof_qualified=PHASE=='eof',production_admitted=False")
    s=once(s,"    elif sys.argv[1:]==['qualify']:launch()","    elif PHASE=='workerless' and sys.argv[1:]==['qualify']:launch()\n    elif PHASE=='eof' and len(sys.argv)==3 and sys.argv[1]=='qualify':launch(sys.argv[2])")
    if phase=='eof':
        s=s.replace('horizon266-115161723-retained-workerless-dec12-v1','horizon266-115161723-retained-worker-eof-dec12-v1')
        s=s.replace('horizon-qualify-266-115161723-retained-namespace-dec12-v1.service','horizon-qualify-266-115161723-retained-worker-eof-dec12-v1.service')
        s=s.replace('qualification-266-115161723-retained-v1','qualification-266-115161723-retained-v1-worker-eof')
        s=once(s,"        for name in ['ledger','input','state','output','scratch','observer']:mkdir(RUN/name)","        for name in ['ledger','input','state','output','scratch','observer']:mkdir(RUN/name)\n        mkdir(RUN/'scratch/worker-execution-proof')")
        s=once(s,"f'BindReadOnlyPaths={binds}','LimitFSIZE=16M'","f'BindReadOnlyPaths={binds}',f'ExecPaths={RUN}/scratch/worker-execution-proof','LimitFSIZE=16M'")
        begin=s.index('    env=d[\'environment\']; backend=d[\'backend\']');end=s.index('\ndef mask(s):',begin)
        s=s[:begin]+'''    import types
    probe=runpy.run_path(str(KIT/'worker_exec_probe.py'))
    assert ref(KIT/'worker_exec_probe.py')==d['worker_execution_route']['probe_helper']
    proof=probe['execute'](d,scope_hash,release['guard_sample'],types.SimpleNamespace(**helper))
    probe['validate_receipt'](proof,d,scope_hash,ready['invocation'],ready['pid'])
    assert not list((RUN/'output').iterdir())
    print(json.dumps(dict(scope=scope_hash,invocation=ready['invocation'],exit=0,worker_started=True,
        copied_worker_eof_qualified=True,producer_pid=ready['pid'],worker_exec_proof=proof,
        remount_proof=proof_ref,privileges_dropped=True,publication_authorized=False)),flush=True)
'''+s[end:]
        anchor="        saved_root=RUN.stat();assert RUN.resolve()==RUN and saved_root.st_uid==1000 and not list((RUN/'output').iterdir())"
        s=once(s,anchor,"        probe=runpy.run_path(str(KIT/'worker_exec_probe.py'))\n        probe['validate_receipt'](observed['worker_exec_proof'],d,scope['sha256'],owner['InvocationID'],int(owner['MainPID']))\n        assert observed['worker_exec_proof']['guard_release']==ref(file)\n"+anchor)
    ast.parse(s)
    assert 'failure-binding.json' not in s and 'validate_failure' not in s
    return s.encode()
if __name__=='__main__':
    for phase in ('workerless','eof'):
        path=HERE/('fixture_'+phase+'.py')
        with path.open('xb') as f:f.write(render(phase))
