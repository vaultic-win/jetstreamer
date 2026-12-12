"""Offline source and small-receipt checks. Synthetic successors never leave memory."""
import ast
import copy
import datetime
import hashlib
import json
import re
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
ORIG=HERE.parent/'epoch229_98989414_namespace'
CANDIDATE=HERE.parent/'epoch229_98989676_candidate'
load=lambda name:runpy.run_path(str(HERE/name))
module=lambda name:SimpleNamespace(**load(name))
sel=module('selection.py')
q=module('qualification.py')
mnt=module('mount_namespace.py')
guard=module('guard_proof.py')
probe=load('worker_exec_probe.py')
eof=module('fixture_eof.py')
fx=module('fixture.py')
A=sel.adapter()
M=SimpleNamespace(**A['M'])
Q=SimpleNamespace(**A['Q'])
V=sel.V
D=Q.bound(A['DRAIN'])
OLD='horizon229-98994104-bank98989414'
OLD_REC=V/(OLD+'-fixture-receipts-dec12-v1')
PLAN=Q.bound(q.DONOR)
REBIND=lambda document:json.loads(json.dumps(document).replace('bank98989414','bank98989675'))
FAKE='b'*64
FOREIGN='d'*64
FAKE_CONFIRM=sel.pin(sel.CONFIRM,'c'*64)
FAKE_VERIFIED=sel.pin(sel.DRAIN,FAKE)
FAKE_PLAN=sel.pin(q.DENIED/'fixture-plan.json','2'*64)
FAKE_DENIAL=sel.pin(q.REC/'verified-drain.json','3'*64)
FAKE_RETIRED=sel.pin(q.REC/'retired.json','4'*64)
NEW_PARENT=sel.pin(sel.PARENT/'output/jetstreamer-node','9'*64)
SELECTION=dict(parent_drain=FAKE_VERIFIED,confirmation=FAKE_CONFIRM,worker_drain=A['DRAIN'],
               parent=NEW_PARENT,worker=D['worker'],release=A['REFS']['release'],accepted=A['ACCEPTED'])


def small(path):
    path=Path(path)
    assert path.is_file() and path.stat().st_size<2<<20
    return json.loads(path.read_bytes())


def stale(obj,dotted,change):
    fresh=copy.deepcopy(obj)
    names=dotted.split('.')
    cursor=fresh
    for key in names[:-1]:
        cursor=cursor[int(key)] if isinstance(cursor,list) else cursor[key]
    assert cursor[names[-1]]!=change
    cursor[names[-1]]=change
    return fresh


def parent_model():
    # The independent scope is new. All new references here are synthetic.
    donor=small(V/(OLD+'-parent-build-dec12-v1')/'verified-drain.json')
    d=REBIND(donor)
    post_ref=sel.pin(sel.PARENT/('postexit-admission-'+'1'*32+'.json'),'5'*64)
    d.update(parent=NEW_PARENT,worker=D['worker'],source_revision=M.REV,features=M.FEATURES,
             independent_verifier=M.ref(sel.CONTROL/'verify-drain.py'),released_copy=A['COPY'],
             postexit_admission=post_ref)
    d['capability'].update(worker_sha256=sel.WORKER,worker_executable=D['worker']['path'])
    post=dict(actual_launch=d['launch'],scope=M.VERIFY_SCOPE,scope_iid='1'*32,compiler_drained=True,
              maximum_seconds=180,publication_authorized=False,replay_admitted=False,
              report=sel.pin(Q.DIAGNOSTICS/'horizon-foundation-seven-lane-v1007/completion.json',FAKE),
              release=dict(accepted=A['ACCEPTED'],release=A['REFS']['release']))
    build=dict(parent=NEW_PARENT,worker=D['worker'],worker_drain=A['DRAIN'],source=M.REV,
               invocation_id=d['invocation'],worker_pin_value=sel.WORKER,
               worker_pin_setting='JETSTREAMER_EPOCH229_98989675_WORKER_SHA256',
               capability=d['capability'],publication_authorized=False,replay_admitted=False)
    c=dict(verified_drain=FAKE_VERIFIED,postexit=post_ref,readback_pid1_success_cursor='fixture-cursor',
           readback_physically_drained=True,worker=D['worker'],parent=NEW_PARENT,
           replay_admitted=False,publication_authorized=False)
    return [d,c,post,build]


def negative_model():
    """Use real donor shapes, replacing only those fields required for the next generation."""
    plan=REBIND(PLAN)
    plan.update(cpus=[0],guard_cpu=1,priced_cpus=[0,1,2,3],unavailable_smt_siblings=[64,65,66,67],
                worker_sha256=sel.WORKER,parent_source=NEW_PARENT,parent_sha256=NEW_PARENT['sha256'],
                compiler_drain=FAKE_VERIFIED,parent_confirmation=FAKE_CONFIRM,
                census_acceptance=A['ACCEPTED']['native'],native_release=A['REFS']['release'],
                worker_compiler_drain=A['DRAIN'],capability=parent_model()[0]['capability'],
                signed_proofs=[dict(path=str(q.DENIED/str(i)),sha256=pin) for i,pin in enumerate(q.PROOFS)],
                worker_execution_route=dict(schema='foundation-229-98989675-copied-worker-route-v1',
                    parent_revision=M.REV,historical_source_sha256=probe['HISTORICAL_SHA'],
                    worker_source_sha256=probe['WORKER_MAIN'],method='hash-copy-then-exec',runtime_copy_mode=0o555,
                    source_mount_noexec=True,guarded_probe_required=True,probe_protocol_frames=0,probe_maximum_seconds=5,
                    probe_maximum_copy_bytes=12<<20))
    plan['bindings'][-1].update(inode=101,sha256=sel.WORKER,size=9129360)
    original=REBIND(small(Path(q.DONOR['path']).parent/'runtime-proposal.json'))
    original.update(compiler_drain=FAKE_VERIFIED,parent_confirmation=FAKE_CONFIRM,
                    node=sel.pin(q.DENIED/'jetstreamer-node',NEW_PARENT['sha256']),
                    worker=D['worker'],worker_compiler_drain=A['DRAIN'],fixture_plan=FAKE_PLAN,
                    readonly_bindings=plan['bindings'],worker_execution_route=plan['worker_execution_route'],
                    copied_worker_eof_required=True,copied_worker_eof_qualified=False,
                    sixth_causal_discriminator=plan['signed_proofs'][0],sixth_causal_wire=plan['signed_proofs'][1],
                    sixth_causal_vote_wire=plan['signed_proofs'][2],
                    failed_retained_attempt=small(CANDIDATE/'sixth-source-fixture.json')['terminal'])
    measured=dict(original,namespace_qualified=True,fixture_verified_drain=FAKE_DENIAL,
                  exact_disk_namespace_fixture=FAKE_DENIAL,fixture_retirement=FAKE_RETIRED)
    return [plan,SELECTION,PLAN,original,measured,FAKE_PLAN,FAKE_DENIAL,FAKE_RETIRED]


def denial_model():
    plan=negative_model()[0]
    d,r,ready,retired,fit,start=[REBIND(small(OLD_REC/name)) for name in
        ('verified-drain.json','sealed-result.json','sealed-ready.json','retired.json','fit.json','guarded-start.json')]
    r['plan_sha256']=ready['scope_sha256']=fit['plan_sha256']=start['scope_sha256']=FAKE_PLAN['sha256']
    r['bindings']['historical_worker']={k:plan['bindings'][-1][k] for k in q.FIELDS}
    r['capability']['worker_sha256']=sel.WORKER
    retired['drain_sha256']=FAKE_DENIAL['sha256']
    return [plan,FAKE_PLAN,FAKE_DENIAL,d,r,ready,retired,fit,start]


def profile():
    return q.eof_profile(negative_model()[0],SELECTION,FAKE_DENIAL,
                         sel.pin(q.COMPILER/'worker_exec_probe.py',M.ref(HERE/'worker_exec_probe.py')['sha256']),probe)


def guard_model():
    old=small(OLD_REC/'release.json')
    sample=small(OLD_REC/'mirrors'/old['guard_sample'])
    plan=sel.pin(sample['plan'],sample['plan_sha256'])
    producer=old['ready']
    return [sample,producer,PLAN['unit'],plan,PLAN['guard']]


def copy_model():
    d=profile()
    worker=d['worker_binding']
    route=d['worker_execution_route']
    metadata={key:worker[key] for key in q.FIELDS}
    metadata.update(uid=1000,gid=1000,inode=829)
    copy_file=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),
                   identity=metadata,sha256=sel.WORKER)
    iid='e'*32
    proof=dict(schema='foundation-229-98989675-guarded-worker-copy-exec-v1',unit=q.UNIT,
        producer_invocation=iid,producer_pid=803,runner_plan_sha256=FAKE,
        worker_execution_route=route,source_binding=worker,source_mount_flags=['ro','nosuid','nodev','noexec'],
        copy=copy_file,child_executable_identity=metadata,child_pid=804,child_start_ticks=177,
        child_parent_pid=803,child_cgroup=f'0::/system.slice/{q.UNIT}',child_capabilities={key:0 for key in mnt.CAP_FIELDS},
        child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,
        producer_mount_namespace=dict(device=4,inode=99),child_mount_namespace=dict(device=4,inode=99),
        copy_mount_flags=['rw','nosuid','nodev'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,
        returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=1,publication_authorized=False,
        guard_release=sel.pin(eof.KIT/('guard/sample-'+'1'*32+'.json'),FAKE),
        source_acceptance=d['source_acceptance'],source_candidate=d['source'])
    return [proof,d,FAKE,iid,803]


class SourceTests(unittest.TestCase):
    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,ValueError,KeyError,TypeError)):
            fn(*args)

    def changes(self,fn,rows,mutations):
        fn(*rows)
        for index,dotted,change in mutations:
            with self.subTest(field=dotted):
                args=list(rows)
                args[index]=stale(rows[index],dotted,change)
                self.reject(fn,*args)

    def test_v1006_is_historical_and_parent_accepts_v1007(self):
        binding=Q.bound(sel.pin(sel.CONTROL/'roster-binding.json',sel.BINDING))
        self.assertTrue(A['binding_fields'](binding,A['SELECTED']))
        for group in ('controls','metadata_files'):
            for name,pin in binding[group].items():
                self.assertEqual(pin,M.ref(sel.CONTROL/name))
        before=binding['report_completion']
        self.assertEqual(A['report'](before),binding['next_routine_not_before_utc'])
        self.reject(sel.version,before)
        code=(sel.CONTROL/'launch.py').read_text()
        self.assertLess(code.index("A['report'](binding['report_completion'])"),
                        code.index("binding['next_routine_not_before_utc']=A['report'](report,time.time())"))
        self.assertLess(code.index("binding['next_routine_not_before_utc']=A['report'](report,time.time())"),
                        code.index("M['check_window'](binding,time.time())"))
        completion=Q.bound(before)
        obs=Q.bound(completion['observer'])
        fleet=Q.bound(completion['fleet'])
        ref=sel.pin(before['path'].replace('v1006','v1007'),FAKE)
        for label in ('observer','fleet'):
            completion[label]['path']=completion[label]['path'].replace('v1006','v1007')
        obs['recorded_at_utc']=fleet['sampled_at_utc']=binding['next_routine_not_before_utc']
        obs['cadence']['next_routine_observation_not_before_utc']='2026-12-12T16:54:34Z'
        fleet['observer_receipt']=completion['observer']['path']
        t=datetime.datetime.fromisoformat(obs['recorded_at_utc']).timestamp()
        deadline=A['report_fields'](ref,completion,obs,fleet,t)
        new=dict(binding,next_routine_not_before_utc=deadline)
        self.assertEqual(sel.version(ref),1007)
        M.check_window(new,t+419)
        self.reject(M.check_window,new,t+420)
        self.reject(A['report_fields'],ref,dict(completion,controls=A['N'].ACCEPTED),obs,fleet,t)
        self.reject(A['report_fields'],ref,completion,obs,fleet,t+1800)
        self.reject(M.check_window,binding,t)

    def test_exact_266_registration_or_absence(self):
        reg=Q.bound(sel.REGISTRATION)
        self.assertEqual(reg['unit'],A['N'].PRODUCER)
        self.assertEqual(reg['profile'],A['N'].PROFILE)
        x=dict(active_hourly_266_registration=sel.REGISTRATION,
               owners={reg['unit']:dict(process_start_ticks=reg['process_start_ticks'],
                       systemd=dict(MainPID=str(reg['main_pid']),InvocationID=reg['invocation_id']))})
        sel.check_registration(dict(owners={}),A)
        sel.check_registration(x,A)
        for name in ('process_start_ticks','systemd.InvocationID','systemd.MainPID'):
            incorrect=stale(x['owners'][reg['unit']],name,None)
            self.reject(sel.check_registration,dict(x,owners={reg['unit']:incorrect}),A)
        self.reject(sel.check_registration,stale(x,'active_hourly_266_registration.sha256',FOREIGN),A)

    def test_worker_stdio_and_all_tests(self):
        t=Q.bound(D['receipt'])
        recipe=small(sel.CONTROL/'worker-recipe.json')
        text=Q.file(D['test_transcript']).read_text()
        actual=M.worker_fields(D,t,Q.bound(D['launch']),Q.bound(D['admission']),recipe,text)
        self.assertEqual(len(actual),25)
        self.assertEqual(M.ref(sel.CONTROL/'verified-worker-input.json')['sha256'],
                         '2472be31564c8dd93d20abf4887248910b0f34f44b93619bba653795e58b4e2a')
        self.assertEqual(D['worker']['sha256'],sel.WORKER)
        self.assertEqual(D['stdio_artifact']['command_index'],25)
        self.assertEqual(D['stdio_artifact']['before']['bytes'],9129360)
        self.assertEqual(D['stdio_artifact']['before'],D['stdio_artifact']['after'])
        self.assertEqual(small(D['sealed_custody']['path'])['destination'],str(Path(D['worker']['path']).parent))
        consumer=module('../epoch229_98989676_candidate/prepare.py')
        worker,parent=consumer.recipe_inputs()
        self.assertEqual(worker['test_selectors'],actual)
        self.assertEqual(worker['argv'],[i['argv'] for i in t['command_results']])
        self.assertEqual(sorted(parent['resolved_features']),sorted(M.FEATURES))
        output=consumer.consumer_sources(str(q.DENIED/'jetstreamer-node'),D['worker']['path'],sel.WORKER)
        self.assertEqual(list(output),['hourly229_sixth_causal.rs'])
        self.assertIn('sixth_closure::check',next(iter(output.values())))

    def test_worker_ledger_and_copy_source(self):
        ledger=Q.bound(probe['WORKER_LEDGER'])
        q.worker_source(ledger,probe)
        checked=Q.bound(D['admission'])['controls']['worker-sources.json']
        self.assertEqual(checked,probe['WORKER_LEDGER'])
        for index,row in enumerate(ledger):
            if row['sha256'] in (*q.PROOFS[1:],probe['WORKER_MAIN']):
                self.assertEqual(M.ref(TREE/row['file'])['sha256'],row['sha256'])
                altered=copy.deepcopy(ledger)
                altered[index]['sha256']=FOREIGN
                self.reject(q.worker_source,altered,probe)
        path='jetstreamer-node/src/historical.rs'
        self.assertEqual(M.ref(TREE/path)['sha256'],probe['HISTORICAL_SHA'])
        self.assertEqual(hashlib.sha256(Q.git('show',M.REV+':'+path)).hexdigest(),probe['HISTORICAL_SHA'])
        self.assertTrue('Command::new(&bound_executable.path)' in (TREE/path).read_text())
        self.assertIn('while let Some(request) = read_frame', (TREE/'historical-runtime/v1_6_20/worker/src/main.rs').read_text())

    def test_signed_failure(self):
        proof=small(CANDIDATE/'sixth-source-fixture.json')
        self.assertEqual(M.ref(CANDIDATE/'sixth-source-fixture.json')['sha256'],q.PROOFS[0])
        self.assertEqual(proof['terminal'],M.ref(V/(OLD+'-disk-v1')/'terminal.json'))
        terminal=Q.bound(proof['terminal'])
        self.assertEqual(terminal['invocation_id'],proof['invocation'])
        self.assertEqual(terminal['launch'],proof['registration'])
        self.assertEqual(terminal['boot_id'],proof['boot_id'])
        self.assertEqual([proof['last_matching_signed_bank'],proof['first_mismatching_observed_bank']],[98989674,98989675])
        [token]=proof['called_writable_candidates']
        self.assertEqual((token['slot'],token['index'],token['program_index'],token['fee'],token['error']),(98989675,469,3,5000,None))
        vote=proof['failed_vote']
        self.assertEqual((vote['slot'],vote['entry'],vote['index'],vote['voted_slot'],vote['fee']),(98989676,3,0,98989675,5000))
        self.assertNotEqual(vote['voted_hash'],vote['runtime_hash'])
        self.assertFalse(proof['native_cause_proven'])
        self.assertEqual((token['wire']['sha256'],vote['wire']['sha256']),q.PROOFS[1:])

    def test_parent_and_confirmation_drift(self):
        fn=lambda *rows:sel.parent_fields(A,FAKE_VERIFIED,FAKE_CONFIRM,*rows)
        self.changes(fn,parent_model(),[
            (0,'worker.sha256',FOREIGN),(0,'schema','earlier'),(0,'parent.path','foreign'),
            (0,'cgroup_drained',False),(0,'mount_drained',False),(0,'invocation','0'*32),
            (0,'features',[]),(0,'passed_native_tests',[]),(0,'source_revision','old'),
            (0,'native_registry_packages',0),(0,'capability.worker_spawned',True),
            (1,'verified_drain.sha256',FOREIGN),(1,'readback_physically_drained',False),
            (1,'readback_pid1_success_cursor',''),(1,'replay_admitted',True),
            (1,'postexit.sha256',FOREIGN),(1,'worker.sha256',FOREIGN),
            (2,'scope','old'),(2,'maximum_seconds',90),(2,'actual_launch.path','wrong'),
            (2,'scope_iid','0'*32),(2,'scope_iid','a'*32),(2,'scope_iid',''),
            (0,'native_registered_checkout_inputs',{}),
            (2,'release.accepted.native.sha256',FOREIGN),(2,'release.accepted.fleet.sha256',FOREIGN),
            (2,'release.release.sha256',FOREIGN),(3,'worker_pin_value',FOREIGN),(3,'worker_drain.sha256',FOREIGN)])

    def test_compiler_receipt_rejects_cross_invocation_and_uncleared_scope(self):
        previous=small(V/(OLD+'-namespace-build-dec12-v1')/'accepted-build.json')
        self.reject(fx.verify_build,previous,SELECTION)
        receipt=REBIND(previous)
        receipt.update(tests_passed=14,parent_drain=FAKE_VERIFIED,parent_confirmation=FAKE_CONFIRM)
        self.changes(fx.verify_build,[receipt,SELECTION],[
            (0,'physical_drain.ControlPID','37'),(0,'physical_drain.ControlGroup','foreign'),
            (0,'physical_drain.ActiveState','failed'),(0,'invocation_id','0'*32),
            (0,'pid1_success.INVOCATION_ID','f'*32),(0,'pid1_success._PID','2'),
            (0,'pid1_success.MESSAGE','different'),(0,'pid1_success.__CURSOR',''),
            (0,'artifact.path','foreign'),(0,'compile_receipt.path','foreign'),
            (0,'tests_passed',11),(0,'fixture_admitted',True),(0,'publication_authorized',True),
            (1,'parent_drain.sha256',FOREIGN),(1,'confirmation.sha256',FOREIGN)])
        host=(HERE/'host.rs').read_text()
        self.assertNotIn('["stop", GUARD]',host)
        self.assertIn('Some(active_invocation(UNIT)?.as_str())',host)
        self.assertIn('Some(active_invocation(&timer)?.as_str())',host)
        self.assertIn('until(|| drained(GUARD), 26)?;',host)
        self.assertIn('.remove("held_mount_bytes_at_preparation")',(HERE/'preparation.rs').read_text())

    def test_14_vectors_and_test_bindings(self):
        old=small(ORIG/'native-build-recipe.json')
        path=HERE/'native-build-recipe.json'
        x=small(path)
        self.assertIn(M.ref(path)['sha256'],(HERE/'build.py').read_text())
        self.assertEqual(x['required_passes'],14)
        self.assertEqual(len(x['commands']),16)
        self.assertEqual(x['build_root'],str(q.COMPILER/'output'))
        self.assertEqual(x['compiler_proposal'],dict(old['compiler_proposal'],cpus=[0,1,2,3],siblings=[64,65,66,67]))
        for key in ('dependencies','rustc','donor'):
            self.assertEqual(x[key],old[key])
        old_main=next(i for i in old['sources'] if i.endswith('/main.rs'))
        retained=[[s.replace(old['build_root'],x['build_root']).replace(old_main,str(HERE/'main.rs')) for s in row] for row in old['commands']]
        self.assertEqual(x['commands'][:13],retained)
        self.assertEqual(len(x['sources']),9)
        for p,h in x['sources'].items():
            self.assertEqual(M.ref(p)['sha256'],h)
        for argv in x['commands'][2:]:
            test=argv[argv.index('--exact')+1]
            filename='preparation.rs' if test.startswith('preparation::') else 'main.rs'
            self.assertIn('fn '+test.split('::')[-1]+'()', (HERE/filename).read_text())
        self.assertIn(M.ref(HERE/'selection.py')['sha256'], (HERE/'host.rs').read_text())
        self.assertEqual(sum('--ignored' in v for v in x['commands']),3)
        for name in ('build','finish','admit','fixture','prepare','fixture_eof','selection','qualification','mount_namespace','guard_proof','worker_exec_probe'):
            ast.parse((HERE/(name+'.py')).read_text())

    def test_original_command_relocates_six_distinct_bindings(self):
        argv=REBIND(small(Path(q.DONOR['path']).parent/'candidate-systemd-command.json'))
        self.assertEqual(argv[2],'--unit='+q.PREVIOUS)
        self.assertEqual(argv[-3],str(q.DENIED/'epoch229-namespace'))
        self.assertEqual(argv[-1],q.DONOR['sha256'])
        for key in ('CPUAffinity','AllowedCPUs'):
            self.assertEqual(argv.count('--property='+key+'=60'),1)
        props=dict(s.split('=',2)[1:] for s in argv if s.startswith('--property='))
        self.assertEqual(props['MemorySwapMax'],'0')
        self.assertEqual(props['MemoryMax'],'4G')
        self.assertEqual(props['RuntimeMaxSec'],'720')
        self.assertEqual(props['CapabilityBoundingSet'],'')
        self.assertEqual(props['PrivateNetwork'],'yes')
        rows=negative_model()[0]['bindings']
        self.assertEqual(props['BindReadOnlyPaths'].split(),[f"{row['path']}:{row['destination']}" for row in rows])
        self.assertTrue({r['destination'] for r in rows}<set(props['NoExecPaths'].split()))
        self.assertEqual(PLAN['argv'],small(V/(OLD+'-disk-v1')/'profile.json')['argv'])
        self.assertEqual(PLAN['argv'][6],'--qualification-end-slot=98994104')

    def test_cannot_qualify_unbound_or_unmeasured_negative(self):
        self.changes(q.measured,negative_model(),[
            (0,'worker_is_permitted_to_execute',True),(0,'worker_sha256',FOREIGN),
            (0,'guard_cpu',61),(0,'cpus',[60]),(0,'bindings.3.inode',0),(0,'bindings.0.path','foreign'),
            (0,'signed_proofs.1.sha256',FOREIGN),(0,'signed_proofs.2.sha256',FOREIGN),
            (1,'parent.sha256',FOREIGN),(1,'parent_drain.sha256',FOREIGN),(1,'confirmation.sha256',FOREIGN),
            (3,'launchable',True),(3,'namespace_qualified',True),(3,'copied_worker_eof_required',False),
            (3,'expected_positions',7741),(3,'strict_overlap_required.positions',8000),
            (4,'publication_authorized',True),(4,'fixture_verified_drain.sha256',FOREIGN),
            (4,'copied_worker_eof_qualified',True),(4,'worker_compiler_drain.path','foreign')])

    def test_kernel_denial_and_image_retirement(self):
        self.changes(q.denial,denial_model(),[
            (3,'mount_drained',False),(3,'guard_drained',False),(3,'producer_drained',False),
            (3,'shadow_absent',False),(3,'pid1_success_cursor',''),(4,'errno','ENOENT'),
            (4,'denied_path','/wrong/worker'),(4,'worker_started',True),(4,'trace_sha256',FOREIGN),
            (4,'bindings.bootstrap.inode',0),(4,'bindings.historical_worker.mode',0o550),
            (5,'scope_sha256',FOREIGN),(5,'pid',1),(6,'image_absent',False),(6,'drain_sha256',FOREIGN),
            (7,'plan_sha256',FOREIGN),(8,'image_identity',[1,42]),(8,'owner.InvocationID','0'*32)])

    def test_real_guard_metadata_and_negative_matrix(self):
        self.changes(guard.validate_sample,guard_model(),[
            (0,'guard_invocation_id','0'*32),(0,'plan_sha256',FOREIGN),(0,'producer_stop_enabled',False),
            (0,'trip_reason','threshold'),(0,'workers',[[2,3]]),(0,'recorded_unix_seconds',0),
            (0,'root_physical_observation.exceeds_budget',True),(0,'scratch_deleted',True),
            (0,'root_physical_observation_error','error'),(0,'remote_mutations',True),
            (1,'pid',2),(1,'invocation','a'*32),(3,'path','wrong'),(4,'sha256',FOREIGN)])

    def test_exact_readable_guard_mirror(self):
        _,ready,_,_,_=guard_model()
        leaf='sample-'+'f'*32+'.json'
        original=dict(device=123,inode=902,size=512,mtime_ns=5,ctime_ns=9,uid=0,gid=0,mode=0o600)
        proof=dict(schema='foundation-229-98989675-readable-guard-proof-v1',
            scope_sha256=ready['scope_sha256'],producer_invocation=ready['invocation'],producer_pid=ready['pid'],
            original=sel.pin(eof.KIT/'guard'/leaf,FAKE),readable=sel.pin(eof.KIT/'guard-proof-readable/sample.json',FAKE),
            original_before_freeze=original,original_identity=dict(original,ctime_ns=10,mode=0o400),
            readable_identity=dict(original,gid=1000,inode=903,mode=0o440),original_directory_unchanged=True,
            publication_authorized=False)
        self.changes(guard.validate_transport,[proof,eof.KIT,ready,ready['scope_sha256']],[
            (0,'scope_sha256',FOREIGN),(0,'producer_invocation','0'*32),(0,'producer_pid',0),
            (0,'original.path','/invalid'),(0,'readable.sha256',FOREIGN),(0,'readable_identity.inode',902),
            (0,'original_identity.mode',0o440),(0,'readable_identity.mode',0o444),(0,'readable_identity.gid',0),
            (0,'original_directory_unchanged',False),(0,'publication_authorized',True)])

    def test_remount_custody_and_private_credentials(self):
        d=profile()
        rows=d['readonly_bindings']+[d['worker_binding']]
        mnt.validate_bindings(rows,q.RUN)
        for i,row in enumerate(rows):
            for key in ('path','kind','mode','uid','destination'):
                changed=copy.deepcopy(rows)
                changed[i][key]=0o777 if key in ('mode','uid') else 'unexpected'
                self.reject(mnt.validate_bindings,changed,q.RUN)
        self.reject(mnt.validate_bindings,rows,q.ROOT)
        expected=dict(Uid='1000 '*4,Gid='1000 '*4,Groups='',NoNewPrivs='1',**{k:'0' for k in mnt.CAP_FIELDS})
        mnt.assert_dropped_credentials(expected)
        for key in mnt.CAP_FIELDS:
            self.reject(mnt.assert_dropped_credentials,dict(expected,**{key:'1'}))
        self.reject(mnt.assert_dropped_credentials,dict(expected,Groups='1000'))
        self.reject(mnt.assert_dropped_credentials,dict(expected,NoNewPrivs='0'))
        argv=mnt.drop_argv(q.COMPILER/'fixture_eof.py',FAKE)
        self.assertEqual(argv[-3:],[str(q.COMPILER/'fixture_eof.py'),'inside',FAKE])
        self.assertIn('--clear-groups',argv)
        self.assertIn('--bounding-set=-all',argv)
        boot='a'*8+'-1111-2222-3333-'+'b'*12
        host=dict(device=4,inode=81)
        mnt.assert_private_namespace(host,dict(device=4,inode=82),boot,boot)
        self.reject(mnt.assert_private_namespace,host,host,boot,boot)

    def test_bind_only_remounts_preserve_inodes_and_mounts(self):
        d=profile()
        rows=d['readonly_bindings']+[d['worker_binding']]
        initial=[dict(mount_id=20+i,target=row['destination'],flags=['ro','noexec'],optional=[],
                      device=f"{mnt.os.major(row['device'])}:{mnt.os.minor(row['device'])}") for i,row in enumerate(rows)]
        final=[dict(m,flags=['ro','nosuid','nodev','noexec']) for m in initial]
        mnt.file_mounts(rows,initial,False)
        mnt.file_mounts(rows,final,True)
        mnt.validate_remounts(initial,final)
        for i,m in enumerate(final):
            for flag in mnt.REQUIRED_FLAGS:
                changed=copy.deepcopy(final)
                changed[i]['flags'].remove(flag)
                self.reject(mnt.file_mounts,rows,changed,True)
            changed=copy.deepcopy(final)
            changed[i]['mount_id']=1000
            self.reject(mnt.validate_remounts,initial,changed)

    def test_no_request_copy_proof(self):
        self.changes(probe['validate_receipt'],copy_model(),[
            (0,'unit','wrong'),(0,'producer_pid',0),(0,'child_pid',803),(0,'child_start_ticks',0),
            (0,'child_parent_pid',1),(0,'child_cgroup','foreign'),(0,'worker_execution_route.probe_protocol_frames',1),
            (0,'copy.identity.uid',0),(0,'copy.identity.mode',0o550),(0,'copy.identity.inode',101),
            (0,'copy.sha256',FOREIGN),(0,'child_capabilities.CapBnd',2),(0,'child_groups',[1000]),
            (0,'child_no_new_privileges',0),(0,'copy_mount_flags',['rw','noexec']),
            (0,'child_mount_namespace.inode',100),(0,'stdin_bytes_sent',1),(0,'returncode',1),
            (0,'initialize_request_sent',True),(0,'replay_requested',True),(0,'child_reaped',False),
            (0,'publication_authorized',True),(0,'stdout_bytes',1),(0,'stderr_bytes',1),(0,'elapsed_seconds',6),
            (0,'source_acceptance.sha256',FOREIGN),(0,'source_candidate.sha256',FOREIGN),
            (1,'worker_binding.sha256',FOREIGN),(1,'worker_execution_route.source_mount_noexec',False),
            (1,'worker_execution_route.runtime_copy_mode',0o550),(1,'worker_execution_route.worker_source_sha256',FOREIGN)])


if __name__=='__main__':
    unittest.main(verbosity=2)
