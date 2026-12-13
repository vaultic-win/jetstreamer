"""Offline package checks using source blobs and synthetic prospective observations only."""
import ast
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
COMPILER=HERE.parent/'epoch227_98265248_parent_worker/compiler'
H=runpy.run_path(str(HERE/'handoff.py'))
S,C,M,P,G=(H[n] for n in ('S','C','M','P','G'))
F=runpy.run_path(str(HERE/'fixture.py'))
FAKE='a'*64
FOREIGN='b'*64
pin=C['pin']
UNIT=C['PROBE']
SIZE=5264119
KIT=C['EOF']
SHA=lambda data:hashlib.sha256(data).hexdigest()
WORKER=C['EXECUTABLE']


def changed(value,path,new):
    value=deepcopy(value)
    row=value
    for key in path[:-1]:
        row=row[key]
    row[path[-1]]=new
    return value


def stamp(path):
    for i,r in enumerate(C['PRIOR']['bindings']):
        if r['path']==path:
            return {k:r[k] for k in ('device','inode','size','ctime_ns','mtime_ns')}
    assert path in M['PATHS']
    i=M['PATHS'].index(path)
    return dict(device=66305,inode=103+i,size=SIZE if i==7 else 72,mtime_ns=3,ctime_ns=4)


def metadata(path):
    i=M['PATHS'].index(path)
    uid,gid,mode=M['CUSTODY'][i] or (0,1000,0o440)
    return dict(stamp(path),uid=uid,gid=gid,mode=mode)


def parent():
    root=C['PARENT']
    drain_ref=pin(root/'verified-drain.json',FAKE)
    worker_ref=C['WORKER_ACCEPTANCE']
    closed=dict(publication_authorized=False,replay_admitted=False)
    w=dict(artifact=WORKER,source_manifest=C['WORKER_LEDGER'],invocation_id=C['WORKER_IID'],
        source_revision=C['SOURCE_REV'],boot_id='b',pid1_success='w',parent_qualification_pending=True,
        schema='foundation-227-98265248-worker-build-v1',feature='epoch227-v1-6-25-retained-98265248',
        tests_passed=10,production_before_tests=WORKER['sha256'],production_after_tests=WORKER['sha256'],
        cgroup_drained=True,private_mount_namespace_drained=True,**closed)
    t=C['TEMPLATE'];rev=C['SOURCE_REV']
    recipe=dict(t,worker=WORKER,worker_acceptance=worker_ref,commit=rev)
    binding=dict(worker=WORKER,worker_acceptance=worker_ref,source=t['source_census'],
        worker_source_manifest=C['WORKER_LEDGER'],checkpoint_names=t['checkpoint_names'],
        predecessor_segment=t['predecessor_segment'],**closed)
    cap=dict(schema='jetstreamer-private-epoch227-98265248-capability-v1',epoch=227,runtime='solana-v1.6.25',
        bootstrap_slot=98217355,first_archive_slot=98217356,terminal_slot=98265248,
        worker_path=WORKER['path'],worker_sha256=WORKER['sha256'],worker_started=False,publication_authorized=False,
        argv=C['exact_argv']('node')[1:],overlap_checkpoint=C['SOURCE']['observed_checkpoints']['98257605'],
        **{k:C['SOURCE']['new_segment'][k] for k in ('terminal_accounts_hash','terminal_blockhash')})
    common=dict(source=pin(root/'output/source.json',FAKE),invocation='c'*32,worker=WORKER,
        parent=pin(root/'output/jetstreamer-node',FOREIGN),effective_node_features=t['resolved_features'],
        probes=dict(capability=dict(capability=cap)),
        tests={k:'running 1 test\ntest '+k+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;\n' for k in t['tests']},**closed)
    b=dict(common,revision=rev,cargo_commands=t['argv'])
    d=dict(common,schema='foundation-227-98265248-parent-verified-drain-v1',unit='qa-foundation-227-98265248-parent-build-dec12-v1.service',
        source_revision=rev,operator_revision=C['PARENT_OP'],build=pin(root/'output/build.json',FAKE),
        worker_binding=pin(C['CONTROL']/'verified-worker-input.json',FAKE),pid1_success_cursor='p',boot_id='b',
        tests_passed=True,cgroup_drained=True,mount_drained=True,cold_bank_pending=True,exact_runtime_namespace_preflight_pending=True,
        locked_registry_packages=1171,cargo_artifact_readback=dict(all_declared_files_verified=True),clean_ext4_check=True,
        recovered_prefix={k:C['SOURCE'][k] for k in ('prospect','predecessor','full_drain','strict_recovery_drain')},
        native_registered_checkout_inputs={k:FAKE for k in C['EXECUTION_FILES']})
    return json.loads(json.dumps([drain_ref,worker_ref,d,b,w,recipe,binding]))


def negative():
    args=parent()
    cap=C['compiler_fields'](*args)
    source=dict(prior={},guard_qualification={},parent_verified_drain=args[0],worker_acceptance=args[1],native_release=C['NATIVE'],fit_helper=C['FIT'],
                runner=pin(C['KIT']/'fixture.py',FAKE),worker_bytes=SIZE,worker_ledger=C['WORKER_LEDGER'])
    scope=C['scope_document'](source,args[2],cap,C['held_rows'](stamp))
    return scope,source,args[2],cap,stamp


def profile():
    scope,source,*_=negative()
    selected=dict(parent_drain=source['parent_verified_drain'],worker_acceptance=source['worker_acceptance'])
    return S['eof_profile'](scope,selected,M,metadata,pin(C['KIT']/'worker_exec_probe.py',FAKE))


def eof():
    d=profile()
    worker=d['worker_binding'];route=d['worker_execution_route']
    meta=dict({k:worker[k] for k in P['FIELDS']},uid=1000,gid=1000,inode=829)
    copy_file=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),identity=meta,sha256=WORKER['sha256'])
    iid='e'*32
    proof=dict(schema='foundation-227-98265248-guarded-worker-copy-exec-v1',unit=UNIT,
        producer_invocation=iid,producer_pid=803,runner_plan_sha256=FAKE,worker_execution_route=route,
        source_binding=worker,source_mount_flags=['ro','nosuid','nodev','noexec'],
        copy=copy_file,child_executable_identity=meta,child_pid=804,child_start_ticks=177,
        child_parent_pid=803,child_cgroup=f'0::/system.slice/{UNIT}',child_capabilities={key:0 for key in M['CAP_FIELDS']},
        child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,
        producer_mount_namespace=dict(device=4,inode=99),child_mount_namespace=dict(device=4,inode=99),
        copy_mount_flags=['rw','nosuid','nodev'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,
        returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=1,publication_authorized=False,
        guard_release=pin(KIT/('guard/sample-'+'1'*32+'.json'),FAKE),
        source_acceptance=d['source_acceptance'],source_candidate=d['source'])
    owner=dict(ActiveState='active',AllowedCPUs='38',ControlGroup='/system.slice/'+UNIT,
               MemoryMax=str(2<<30),MemorySwapMax='0',MainPID='803',InvocationID=iid)
    evidence=dict(alias=pin(C['KIT']/'verified-alias.json',FAKE),denial=pin(C['KIT']/'verified-drain.json',FAKE),denial_scope=pin(C['KIT']/'scope.json',FAKE))
    scope=dict(schema='foundation-227-98265248-eof-namespace-v2',negative_fixture=evidence,profile=d)
    observed=dict(scope=FAKE,invocation=iid,exit=0,worker_started=True,copied_worker_eof_qualified=True,
                  producer_pid=803,worker_exec_proof=proof,privileges_dropped=True,publication_authorized=False,
                  remount_proof=pin(KIT/'bootstrap-proof/remount.json',FOREIGN))
    receipt=dict(schema='foundation-227-98265248-eof-namespace-drain-v2',producer=owner,fixture_drained=True,
                 producer_drained=True,guard_drained=True,worker_started=True,copied_worker_eof_qualified=True,
                 namespace_preflight_passed=True,privileges_dropped=True,publication_authorized=False,
                 production_admitted=False,replay_requested=False,initialize_request_sent=False,
                 guard_invocation='1'*32,bank_witness=False,stdin_bytes_sent=0,pid1_success_cursor='p',
                 guard_pid1_success_cursor='g',source=C['SOURCE_REV'],parent=d['parent_source'],
                 parent_drain=d['source_acceptance'],source_acceptance=d['source_acceptance'],
                 negative_fixture=evidence['denial'],source_candidate=d['source'],evidence=evidence,
                 worker=d['worker'],worker_acceptance=d['worker_acceptance'],fixture_scope=pin(KIT/'scope.json',FAKE),
                 stdout=pin(KIT/'stdout',FAKE),guard_copy=dict(original=proof['guard_release']),
                 guard_sample=proof['guard_release'],remount_proof=observed['remount_proof'],consumed_root=str(KIT/'consumed-fixture-root'))
    return json.loads(json.dumps([receipt,evidence,d,scope,observed]))


class Metadata(unittest.TestCase):
    def drift(self,fn,args,changes):
        fn(*args)
        for path,other in changes:
            with self.subTest(path=path),self.assertRaises((AssertionError,ValueError,KeyError)):
                fn(*changed(args,path,other))

    def test_operator_and_compiler_provenance(self):
        for p,h in [(COMPILER/'qualification.py',S['QUALIFICATION_SHA']),(COMPILER/'fit.py',C['PREVIOUS_FIT']['sha256']),
                    (COMPILER/'source-preparation.json',C['sha']((HERE.parent/'epoch227_98265248_namespace/source-preparation.json').read_bytes()))]:
            self.assertEqual(SHA(p.read_bytes()),h)
        self.assertTrue(all((HERE.parents[2]/n).is_file() for n in S['publication']['sources']()))
        for name in HERE.glob('*.py'):
            ast.parse(name.read_text())
        W=runpy.run_path(str(COMPILER/'worker/contract.py'))
        rev=C['SOURCE_REV']
        git=lambda *args:subprocess.check_output(['git','--no-replace-objects','-C',str(HERE.parents[2]),*args])
        rows=[]
        for line in git('ls-tree','-rz',rev,'--',*W['SCOPE']).decode().split('\0')[:-1]:
            met,name=line.split('\t',1)
            mode,typ,oid=met.split()
            self.assertEqual(typ,'blob')
            raw=git('cat-file','blob',oid)
            rows.append(dict(file=name,git=oid,mode=mode,bytes=len(raw),sha256=SHA(raw)))
        raw=(json.dumps(rows,sort_keys=True,indent=2)+'\n').encode()
        self.assertEqual(SHA(raw),C['WORKER_LEDGER']['sha256'])
        self.assertEqual(sum(r['bytes'] for r in rows),C['WORKER_LEDGER']['bytes'])
        texts=lambda files:{n:git('show',rev+':'+n).decode() for n in files}
        texts_parent=texts(C['EXECUTION_FILES'])
        C['source_order'](texts_parent,{k:SHA(v.encode()) for k,v in texts_parent.items()},texts(C['WORKER_FILES']),rows)

    def test_real_prefix_strict_overlap(self):
        S=C['semantic_contract'](C['SOURCE'])
        self.assertEqual(S['range']['positions'],47893)
        for slot in C['BOUNDARIES']:
            for key in C['CHECKPOINT_FIELDS']:
                with self.assertRaises(AssertionError):
                    C['semantic_contract'](changed(C['SOURCE'],('observed_checkpoints',str(slot),key),None))
        self.drift(C['semantic_contract'],[C['SOURCE']],[
            ((0,'full_drain'),FOREIGN),((0,'strict_recovery_drain'),FAKE),((0,'translation_authorized'),True),
            ((0,'original_strict_unit_succeeded'),True),((0,'previous_raw_end'),1),((0,'strict','positions'),40249)])

    def test_parent_binding(self):
        self.drift(C['compiler_fields'],parent(),[
            ((2,'operator_revision'),'a44bd65effb5b85b61dc1902b4bd88018a24edef'),
            ((2,'mount_drained'),False),((2,'source_revision'),FAKE),((2,'invocation'),C['WORKER_IID']),
            ((2,'probes','capability','capability','worker_started'),True),((2,'tests_passed'),False),
            ((2,'recovered_prefix','strict_recovery_drain'),FAKE),((3,'cargo_commands','release'),[]),
            ((4,'invocation_id'),'1'*32),((4,'artifact','sha256'),FAKE),((5,'worker_acceptance','sha256'),FAKE),
            ((6,'worker_source_manifest','files'),145)])

    def test_bind_paths(self):
        args=negative()
        self.drift(C['scope_fields'],args,[
            ((0,'argv',4),'--qualification-end-slot=98257605'),((0,'guard_cpu'),39),
            ((0,'worker_cpu'),37),((0,'resources','maximum_seconds'),900),((0,'bindings',0,'inode'),99999),
            ((0,'environment','JETSTREAMER_ALLOW_CANDIDATE_RUNTIME'),'0'),((0,'production_admitted'),True)])
        self.assertEqual(len(F['readonly_bind_assignment'](args[0]).split()),8)
        F['metadata_aliases'](args[0])

    def test_trace(self):
        root=C['ROOT']/'scratch/.historical-runtime'
        exe=str(root/'jetstreamer-historical-parent-rb01/bound-worker/historical-worker')
        log=f'error: historical worker startup failed: failed to spawn historical worker {exe}: Permission denied (os error 13)'
        trace=f'execve("{exe}", ["{exe}"], 0xa) = -1 EACCES (Permission denied)'
        self.drift(F['denied_worker_exec'],[log,trace,root],[
            ((0,),log+'\nstill running'),((1,),trace+'\n'+trace),((1,),trace.replace('EACCES','EIO')),
            ((1,),trace.replace('rb01','rb02'))])

    def test_qualified_copy(self):
        with patch.dict(P['policy'].__globals__,WORKER_BYTES=SIZE,WORKER_LEDGER=C['WORKER_LEDGER']):
            self.drift(H['check_receipt'],eof(),[
                ((0,'guard_drained'),False),((0,'guard_invocation'),'e'*32),((0,'producer','MainPID'),'0'),
                ((0,'producer','AllowedCPUs'),'37'),((0,'producer','MemorySwapMax'),'1'),((0,'producer','MemoryMax'),'1'),
                ((0,'bank_witness'),True),((0,'stdin_bytes_sent'),1),((0,'negative_fixture','sha256'),FOREIGN),
                ((4,'worker_exec_proof','source_mount_flags'),['ro']),((4,'worker_exec_proof','child_reaped'),False),
                ((4,'worker_exec_proof','child_capabilities','CapBnd'),1),((4,'worker_exec_proof','child_groups'),[0]),
                ((4,'worker_exec_proof','child_executable_identity','inode'),1),
                ((4,'worker_exec_proof','guard_release','sha256'),FOREIGN),
                ((4,'worker_exec_proof','copy_mount_flags'),['rw','noexec']),
                ((4,'worker_exec_proof','initialize_request_sent'),True),((4,'worker_exec_proof','child_start_ticks'),0)])

    def test_handoff(self):
        scope,src,*_=negative()
        doc,evidence,*_=eof()
        data=H['startup_inputs'](src,scope,evidence,pin(KIT/'verified-drain.json',FAKE),doc)
        self.assertEqual(data['producer_cpus'],[38,39,40,41])
        self.assertEqual(len(data['inputs']),7)
        for key in ('launch_admitted','bank_witness','production_authorized','publication_authorized',
                    'strict_overlap_verified','translation_authorized','replay_admitted'):
            self.assertIs(data[key],False)


    def test_private_mount_proof(self):
        d,evidence,expected,scope,observed=eof()
        rows=[*expected['readonly_bindings'],expected['worker_binding']]
        scope.update(boot_id='a'*8+'-'+('e'*4+'-')*3+'4'*12,host_mount_namespace=dict(device=4,inode=71))
        before=[dict(mount_id=i+1,device=f"{os.major(row['device'])}:{os.minor(row['device'])}",
                     flags=['ro','noexec'],target=row['destination'],optional=[]) for i,row in enumerate(rows)]
        proof=dict(schema='foundation-227-98265248-private-bind-remount-v1',scope_sha256=FAKE,invocation='e'*32,pid=803,
             host_mount_namespace=scope['host_mount_namespace'],private_mount_namespace=dict(device=4,inode=99),
             boot_id=scope['boot_id'],root_propagation_private=True,remount_flags=M['REMOUNT_FLAGS'],
             before=before,after=[dict(row,flags=['ro','nosuid','nodev','noexec']) for row in before],
             identities=[{k:r[k] for k in M['FIELD_NAMES']} for r in rows])
        args=json.loads(json.dumps([proof,scope,FAKE,'e'*32,803,dict(device=4,inode=99)]))
        self.drift(M['validate_proof'],args,[
           ((0,'before',6,'mount_id'),1),((0,'after',6,'optional'),['shared:1']),
           ((0,'host_mount_namespace','inode'),99),((0,'root_propagation_private'),False),
           ((0,'boot_id'),'0000'),((0,'remount_flags'),0),((0,'identities',4,'inode'),11),
           ((1,'profile','worker_binding','mode'),0o755),((0,'after',1,'device'),'3:1'),
           *[((0,'after',i,'flags'),['ro','noexec','nosuid']) for i in range(8)]])

    def test_private_credentials(self):
        status={k:'0' for k in M['CAP_FIELDS']}
        status.update(Uid='1000 '*4,Gid='1000 '*4,Groups='',NoNewPrivs='1')
        self.drift(M['assert_dropped_credentials'],[status],[
            *[((0,key),'1') for key in M['CAP_FIELDS']],((0,'Uid'),'0 '*4),((0,'Gid'),'0 '*4),
            ((0,'Groups'),'1000'),((0,'NoNewPrivs'),'0')])
        self.assertIn('--bounding-set=-all',M['drop_argv'](HERE/'fixture_eof.py',FAKE))

    def test_guard_authority(self):
        plan=pin(KIT/'guard-plan.json',FAKE)
        ready={'invocation':'e'*32,'pid':803}
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',
            producer_invocation_id='e'*32,producer=dict(invocation_id='e'*32,pid=803,cgroup='/system.slice/'+UNIT),
            plan=plan['path'],plan_sha256=plan['sha256'],guard_sha256=C['GUARD']['sha256'],
            producer_stop_enabled=True,trip_reason=None,workers=[],root_physical_observation={'exceeds_budget':False},
            root_physical_observation_error=None,worker_observation_error=None,r2_mutations=False,remote_mutations=False,
            scratch_deleted=False,guard_invocation_id='1'*32,recorded_unix_seconds=1729)
        self.drift(G['validate_sample'],[sample,ready,UNIT,plan,C['GUARD']],[
            ((0,'plan_sha256'),FOREIGN),((0,'producer','pid'),804),((0,'producer','cgroup'),''),
            ((0,'guard_invocation_id'),'e'*32),((0,'producer_stop_enabled'),False),((0,'workers'),[[222,73]]),
            ((0,'trip_reason'),'root'),((0,'root_physical_observation','exceeds_budget'),True),
            ((0,'worker_observation_error'),'missing'),((0,'r2_mutations'),True)])

    def test_report_deadlines(self):
        with patch('time.time',return_value=100):
            for seconds in (90,180):
                selection=dict(maximum_seconds=seconds,deadline_unix=190+seconds+1)
                S['deadline'](selection)
                with self.assertRaises(AssertionError):
                    S['deadline'](dict(selection,deadline_unix=190+seconds))


if __name__=='__main__':
    unittest.main()
