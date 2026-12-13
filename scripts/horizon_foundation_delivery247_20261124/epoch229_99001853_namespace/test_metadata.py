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
ORIG=HERE.parent/'epoch229_98989675_namespace'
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
h=module('handoff.py')
A=sel.adapter()
M=SimpleNamespace(**A['M'])
Q=SimpleNamespace(**A['Q'])
V=sel.V
D=Q.bound(A['DRAIN'])
OLD='horizon229-98994104-bank98989675'
OLD_REC=V/(OLD+'-fixture-receipts-dec12-v1')
PLAN=Q.bound(q.DONOR)
MANIFEST=Q.bound(sel.pin(sel.CONTROL/'compiler-manifest.json',sel.MANIFEST))
PACKET=Q.bound(MANIFEST['retained_source'])
NAMES=sel.CONTROL/'epoch-hashes.txt'

def REBIND(document):
    raw=json.dumps(document).replace('229-98994104-bank98989675-','229-99001853-retained-')
    for kind in ('namespace','namespace-build','fixture-receipts','fixture-mount'):
        raw=raw.replace(f'229-99001853-retained-{kind}-dec12-v1',f'229-99001853-retained-{kind}-dec13-v1')
    raw=raw.replace('229-99001853-retained-worker-build-dec12-v1','229-99001853-retained-worker-build-dec12-v2')
    raw=raw.replace(PLAN['bindings'][2]['path'],str(NAMES))
    raw=raw.replace('--qualification-end-slot=98994104','--qualification-end-slot=99001853')
    return json.loads(raw.replace('epoch-229-slots-98978469-98994104.jet','epoch-229-slots-98978469-99001853.jet'))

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
    key=int(names[-1]) if isinstance(cursor,list) else names[-1]
    assert cursor[key]!=change
    cursor[key]=change
    return fresh


def parent_model():
    # The independent scope is new. All new references here are synthetic.
    d=dict(schema='foundation-epoch229-retained-99001853-parent-verified-drain-v1',
           unit=M.UNIT,invocation='7'*32,launch=sel.pin(sel.PARENT/'launch.json',FAKE),
           capability=REBIND(PLAN['capability']),preparation=sel.pin(sel.CONTROL/'compiler-manifest.json',sel.MANIFEST),
           cgroup_drained=True,mount_drained=True,exact_runtime_namespace_preflight_pending=True,
           causal_bank_test_run=False,publication_authorized=False,replay_admitted=False,
           pid1_success_cursor='mock-cursor',clean_ext4_check='mock',native_registry_packages=1171,
           unique_cargo_files_rehashed_from_unmounted_ext4=1000,
           probe_exit_codes={'correct-worker':0,'foreign-epoch':2,'wrong-worker':2},
           native_registered_checkout_inputs={'jetstreamer-node/src/historical.rs':probe['HISTORICAL_SHA']},
           passed_native_tests=[v[v.index('--')+1] for v in MANIFEST['exact_compiler_recipe']['parent']['argv'][1:]])
    d['capability'].update(schema='foundation-epoch229-retained-99001853-parent-capability-v1',terminal_slot=99001853)
    post_ref=sel.pin(sel.PARENT/('postexit-admission-'+'1'*32+'.json'),'5'*64)
    d.update(parent=NEW_PARENT,worker=D['worker'],source_revision=M.REV,features=M.FEATURES,
             independent_verifier=M.ref(sel.CONTROL/'verify-drain.py'),released_copy=A['COPY'],
             postexit_admission=post_ref)
    d['capability'].update(worker_sha256=sel.WORKER,worker_executable=D['worker']['path'])
    post=dict(actual_launch=d['launch'],scope=M.VERIFY_SCOPE,scope_iid='1'*32,compiler_drained=True,
              maximum_seconds=180,publication_authorized=False,replay_admitted=False,
              report=sel.pin(Q.DIAGNOSTICS/'horizon-foundation-seven-lane-v1023/completion.json',FAKE),
              release=dict(accepted=A['ACCEPTED'],release=A['REFS']['release']))
    build=dict(parent=NEW_PARENT,worker=D['worker'],worker_drain=A['DRAIN'],source=M.REV,
               invocation_id=d['invocation'],worker_pin_value=sel.WORKER,
               worker_pin_setting='JETSTREAMER_EPOCH229_99001853_WORKER_SHA256',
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
                worker_execution_route=dict(schema='foundation-229-99001853-copied-worker-route-v1',
                    parent_revision=M.REV,historical_source_sha256=probe['HISTORICAL_SHA'],
                    worker_source_sha256=probe['WORKER_MAIN'],method='hash-copy-then-exec',runtime_copy_mode=0o555,
                    source_mount_noexec=True,guarded_probe_required=True,probe_protocol_frames=0,probe_maximum_seconds=5,
                    probe_maximum_copy_bytes=12<<20))
    plan['bindings'][-1].update(inode=101,sha256=sel.WORKER,size=9129360)
    plan['bindings'][2].update(inode=102,sha256=sel.NAMES,size=284)
    original=REBIND(small(Path(q.DONOR['path']).parent/'runtime-proposal.json'))
    original.update(slots=[98978469,99001853],expected_positions=23385,expected_blocks=21800,expected_skips=1585,
        expected_terminal_accounts_hash=MANIFEST['frozen_parent_constants']['TERMINAL_ACCOUNTS'],
        expected_terminal_blockhash=MANIFEST['frozen_parent_constants']['TERMINAL_POH'],
        required_signed_repair_count=21,signed_registry_sha256=MANIFEST['signed_registry_sha256'],
        causal_repairs_preserved=PACKET['causal_repairs_preserved'],new_segment=PACKET['new_segment'],
        resource_envelope_pending=True,predecessor_strict_drain=PACKET['closed_predecessor']['strict_drain'],
        retained_checkpoints=MANIFEST['retained_checkpoints'],closed_predecessor=PACKET['closed_predecessor'],
        strict_overlap_required=PACKET['overlap'],checkpoint_names=sel.pin(NAMES,sel.NAMES))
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
    r['bindings']['checkpoint_names']={k:plan['bindings'][2][k] for k in q.FIELDS}
    r['capability']=dict(plan['capability'],worker_executable=str(q.ROOT/'ledger/historical-worker'))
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
    proof=dict(schema='foundation-229-99001853-guarded-worker-copy-exec-v1',unit=q.UNIT,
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


def eof_model():
    proof,d,scope_sha,iid,pid=copy_model()
    owner=dict(ActiveState='active',AllowedCPUs='0',ControlGroup='/system.slice/'+q.UNIT,
                MemoryMax=str(2<<30),MemorySwapMax='0',MainPID=str(pid),InvocationID=iid)
    evidence=dict(denial=d['source'])
    scope=dict(schema='foundation-229-99001853-eof-namespace-v1',negative_fixture=evidence,profile=d)
    observed=dict(scope=scope_sha,invocation=iid,exit=0,worker_started=True,copied_worker_eof_qualified=True,
                  producer_pid=pid,worker_exec_proof=proof,privileges_dropped=True,publication_authorized=False,
                  remount_proof=sel.pin(h.KIT/'bootstrap-proof/remount.json',FOREIGN))
    receipt=dict(schema='foundation-229-99001853-eof-namespace-drain-v1',producer=owner,fixture_drained=True,
                 producer_drained=True,guard_drained=True,worker_started=True,copied_worker_eof_qualified=True,
                 namespace_preflight_passed=True,privileges_dropped=True,publication_authorized=False,
                 production_admitted=False,replay_requested=False,initialize_request_sent=False,
                 causal_proof_complete=False,stdin_bytes_sent=0,pid1_success_cursor='p',
                 guard_pid1_success_cursor='g',source=sel.SOURCE,parent=d['parent_source'],
                 parent_drain=d['source_acceptance'],source_acceptance=d['source_acceptance'],
                 negative_fixture=d['source'],source_candidate=d['source'],evidence=evidence,
                 worker=d['worker'],fixture_scope=sel.pin(h.KIT/'scope.json',scope_sha),
                 remount_proof=observed['remount_proof'],guard_sample=proof['guard_release'],
                 consumed_root=str(h.KIT/'consumed-fixture-root'),consumed_root_inode=500,consumed_root_device=93)
    return [receipt,d,sel.pin(h.KIT/'verified-drain.json',FAKE),owner,scope,observed]


def placed_model():
    candidate=negative_model()[4]
    for stale_name in ('total_candidate_hard_memory_bytes','placement_home_bytes','placement_prior_failure','placement_turnover'):
        candidate.pop(stale_name,None)
    link=sel.pin(h.KIT/'copy-qualified-candidate-profile.json',FOREIGN)
    candidate.update(replay_admitted=False,copied_worker_eof_qualified=True,
                     copied_worker_eof_drain=sel.pin(h.KIT/'verified-drain.json',FAKE))
    old=small(h.PRIOR/'prepared/profile.json')
    fields=('cpu_selection','guard_cpu','terminal_cpu','exclusive_cpus','properties','producer_ram_bytes',
            'disk_bytes_whole_tree','runtime_maximum_seconds','resource_envelope_provenance')
    placement={name:old[name] for name in fields}
    placed=dict(candidate,**placement)
    placed.update(copy_qualified_candidate=link,replay_placement_pending=False,resource_envelope_pending=False,
                  ext4_layout_helper=sel.pin(h.STATE/'assets/disk_layout.py',h.LAYOUT_SHA))
    placed['total_candidate_hard_memory_bytes']=sum(placed[k] for k in (
        'producer_ram_bytes','guard_ram_bytes','terminal_ram_bytes','startup_controller_ram_bytes'))
    placed['placement_home_bytes']=sum(placed[k] for k in (
        'disk_bytes_whole_tree','filesystem_guard_sampling_allowance_bytes','disk_bytes_evidence'))
    return [placed,candidate,link]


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

    def test_new_source_and_terminal_continuity(self):
        self.changes(sel.source_fields,[PACKET,MANIFEST],[
            (0,'snapshot_metadata.fresh_terminal_metadata_authenticated',False),
            (0,'snapshot_metadata.terminal.generation','0'),(0,'last_slot',98994104),
            (0,'overlap.history_exception_allowed',True),(0,'overlap.raw_write_end_exclusive',0),
            (0,'overlap.strict_comparison_required',False),(0,'overlap.positions',7741),
            (0,'overlap.checkpoint.slot_complete',False),(0,'new_segment.first',98994104),
            (0,'finalized_edges.last.blockhash','foreign'),(0,'finalized_edges.first.parentSlot',0),
            (0,'causal_repairs_preserved.5',0),(1,'signed_repair_count',20),
            (0,'current_replay_verified',True),(0,'replay_admitted',True),
            (1,'signed_registry_sha256',FOREIGN),
            *[(1,f'retained_checkpoints.{i}.{k}',None) for i in range(2) for k in MANIFEST['retained_checkpoints'][i]]])
        fn=module('prepare.py').snapshot_names
        self.assertEqual(fn(PACKET),NAMES.read_bytes())
        self.assertEqual(fn(PACKET),(HERE.parent/'epoch229_99001853_parent_worker/epoch-hashes.txt').read_bytes())
        for k in ('bootstrap','direct_alternative','terminal'):
            self.reject(fn,stale(PACKET,'snapshot_metadata.'+k+'.name','snapshot-1-corrupt.zz'))

    def test_real_prior_two_checkpoint_receipts(self):
        names=('terminal','completion','drain','strict_drain','strict_output')
        rows={k:Q.bound(PACKET['closed_predecessor'][k]) for k in names}
        self.changes(sel.continuity,[PACKET,MANIFEST,rows],[
            (2,'terminal.producer_drained',False),(2,'terminal.private_output.terminal_checkpoint.tick_height',0),
            (2,'terminal.private_output.manifest.identity.inode',0),(2,'completion.producer_invocation',None),
            (2,'drain.verifier_invocation',None),(2,'strict_output.checkpoint.write_count',0),
            (2,'completion.full_poh_verified',False),(2,'strict_drain.strict_overlap_verified',False),
            (2,'strict_output.normalized_history_accepted',True),(2,'strict_output.successor_drain.sha256',FOREIGN),
            (2,'strict_output.raw_write_end_exclusive',0),(2,'strict_drain.pid1_success_cursor','')])

    def test_parent_and_worker_input_receipts(self):
        v=Q.bound(sel.pin(sel.CONTROL/'verified-worker-input.json','6d27fa81a798585ae89b9df45114c8f463fbfaea97c80633d72c1a6b23d686fc'))
        self.assertEqual(v,A['binding']['worker_binding'])
        self.assertEqual(len(set(v['native_tests'])),26)
        self.assertEqual(v['native_tests'],MANIFEST['exact_compiler_recipe']['worker']['test_selectors'])
        self.assertIn('runtime::tests::retained_99001853_preserves_the_exact_21_signed_messages',v['native_tests'])
        self.assertTrue(v['twenty_six_native_fixtures_passed'])
        self.assertEqual(v['worker_revision'],sel.SOURCE)
        self.assertEqual(D['worker']['sha256'],sel.WORKER)
        self.assertEqual(D['stdio_artifact']['command_index'],26)
        self.assertEqual(D['stdio_artifact']['before']['bytes'],9129360)
        self.assertEqual(D['stdio_artifact']['before'],D['stdio_artifact']['after'])
        self.assertEqual(D['invocation_id'],v['worker_invocation'])
        self.assertEqual(D['test_transcript']['sha256'],'b6361862d1f79ffc823e439a915ef25a6621c2acae165a1f5aaf241eb0f544ea')
        self.assertEqual(Q.bound(Q.CLOSED229)['strict_overlap_verified'],True)
        self.assertEqual(PACKET['closed_predecessor']['strict_drain'],Q.CLOSED229)
        self.assertEqual(A['ACCEPTED'],A['binding']['qualified_controls']['accepted'])
        self.assertEqual(Q.RELEASE['sha256'],sel.PARENT_HISTORY)
        self.reject(sel.version,A['binding']['report_completion'])
        self.assertEqual(sel.version(parent_model()[2]['report']),1023)

    def test_worker_ledger_and_copy_source(self):
        ledger=Q.bound(probe['WORKER_LEDGER'])
        q.worker_source(ledger,probe)
        checked=Q.bound(D['admission'])['controls']['worker-sources.json']
        self.assertEqual(checked,probe['WORKER_LEDGER'])
        for index,row in enumerate(ledger):
            if row['sha256'] in (*q.PROOFS[1:],probe['WORKER_MAIN']):
                altered=copy.deepcopy(ledger)
                altered[index]['sha256']=FOREIGN
                self.reject(q.worker_source,altered,probe)
        path='jetstreamer-node/src/historical.rs'
        self.assertEqual(M.ref(TREE/path)['sha256'],probe['HISTORICAL_SHA'])
        self.assertTrue('Command::new(&bound_executable.path)' in (TREE/path).read_text())
        self.assertIn('while let Some(request) = read_frame', (TREE/'historical-runtime/v1_6_20/worker/src/main.rs').read_text())

    def test_signed_failure(self):
        proof=small(CANDIDATE/'sixth-source-fixture.json')
        self.assertEqual(M.ref(CANDIDATE/'sixth-source-fixture.json')['sha256'],q.PROOFS[0])
        self.assertEqual(proof['terminal']['sha256'],'41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831')
        self.assertEqual(proof['called_writable_candidates'][0]['wire']['sha256'],q.PROOFS[1])
        self.assertEqual(proof['failed_vote']['wire']['sha256'],q.PROOFS[2])
        self.assertEqual(proof['failed_vote']['slot'],98989676)
        self.assertEqual(proof['first_mismatching_observed_bank'],98989675)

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
        receipt.update(tests_passed=16,parent_drain=FAKE_VERIFIED,parent_confirmation=FAKE_CONFIRM)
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
        self.assertEqual(x['required_passes'],16)
        self.assertEqual(len(x['commands']),18)
        self.assertEqual(x['build_root'],str(q.COMPILER/'output'))
        self.assertEqual(x['compiler_proposal'],dict(old['compiler_proposal'],cpus=[0,1,2,3],siblings=[64,65,66,67]))
        for key in ('dependencies','rustc','donor'):
            self.assertEqual(x[key],old[key])
        old_main=next(i for i in old['sources'] if i.endswith('_namespace/main.rs'))
        retained=[[s.replace(old['build_root'],x['build_root']).replace(old_main,str(HERE/'main.rs')) for s in row] for row in old['commands']]
        self.assertEqual(x['commands'][:16],retained)
        self.assertEqual(len(x['sources']),9)
        for p,h in x['sources'].items():
            if p.endswith('.bin'):
                self.assertIn(h,q.PROOFS)
            else:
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
            self.assertEqual(argv.count('--property='+key+'=0'),1)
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
            (0,'guard_cpu',61),(0,'bindings.2.sha256',FOREIGN),(0,'cpus',[60]),(0,'bindings.3.inode',0),(0,'bindings.0.path','foreign'),
            (0,'signed_proofs.1.sha256',FOREIGN),(0,'signed_proofs.2.sha256',FOREIGN),
            (1,'parent.sha256',FOREIGN),(1,'parent_drain.sha256',FOREIGN),(1,'confirmation.sha256',FOREIGN),
            (3,'retained_checkpoints.1.write_count',0),(3,'new_segment.positions',0),(3,'launchable',True),(3,'namespace_qualified',True),(3,'copied_worker_eof_required',False),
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
        proof=dict(schema='foundation-229-99001853-readable-guard-proof-v1',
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

    def test_final_receipt_is_instance_bound(self):
        self.changes(h.copy_check,eof_model(),[
            (0,'producer_drained',False),(0,'guard_drained',False),(0,'publication_authorized',True),
            (0,'parent_drain.sha256',FOREIGN),(0,'source_candidate.sha256',FOREIGN),(0,'worker.sha256',FOREIGN),
            (0,'consumed_root','foreign'),(0,'consumed_root_device',0),(0,'consumed_root_inode',-1),
            (0,'pid1_success_cursor',''),(0,'guard_pid1_success_cursor',''),(0,'replay_requested',True),
            (2,'path','foreign'),(3,'AllowedCPUs','7'),(3,'MainPID','2'),(3,'InvocationID','1'*32),
            (4,'profile.worker.path','invalid'),(5,'invocation','2'*32),(5,'scope',FOREIGN),
            (5,'worker_exec_proof.stdin_bytes_sent',1),(5,'worker_exec_proof.child_reaped',False),
            (5,'worker_exec_proof.guard_release.sha256',FOREIGN),(5,'remount_proof.sha256',FAKE)])

    def test_startup_placement_cannot_grant_closure_or_lose_controls(self):
        rows=placed_model()
        self.changes(h.guarded_profile,rows,[
            (0,'copied_worker_eof_qualified',False),(0,'worker.sha256',FOREIGN),(0,'cpu_selection.producer',[1]),
            (0,'properties.MemoryMax','42'),(0,'properties.MemorySwapMax','1'),(0,'properties.ProtectHome','no'),
            (0,'guard_cpu',0),(0,'terminal_cpu',0),(0,'exclusive_cpus',[]),(0,'ext4_layout_helper.sha256',FOREIGN),
            (0,'total_candidate_hard_memory_bytes',0),(0,'placement_home_bytes',0),
            (0,'strict_overlap_verified',True),(0,'publication_authorized',True),(0,'replay_admitted',True),
            (0,'retained_checkpoints.0.write_count',0),(0,'parent_confirmation.sha256',FOREIGN),
            (0,'copied_worker_eof_drain.path','foreign'),(0,'expected_positions',15636),
            (1,'copied_worker_eof_qualified',False),(2,'sha256',FAKE)])

    def test_rendered_guard_release_authenticates_before_exec(self):
        placed=placed_model()[0]
        rendered=h.runner(placed,FAKE).decode()
        tree=ast.parse(rendered)
        funcs={f.name:f for f in tree.body if isinstance(f,ast.FunctionDef)}
        self.assertIn('sample["plan_sha256"] == guard_ref["sha256"]',ast.get_source_segment(rendered,funcs['issue']))
        unprivileged=ast.get_source_segment(rendered,funcs['run'])
        self.assertNotIn('plan["guard_plan_path"]',unprivileged)
        self.assertLess(unprivileged.index('assert matches('),unprivileged.index('os.execv('))
        self.assertLess(unprivileged.index('assert ready["mount_namespace_inode"]'),unprivileged.index('os.execv('))
        self.assertIn('assert ready["main_pid_start_ticks"]',unprivileged)
        sample,ready,unit,guard_ref,guard=guard_model()
        stamp=sample['recorded_unix_seconds']
        scope={'time':SimpleNamespace(time=lambda:stamp+1)}
        exec(compile(ast.Module(body=[funcs['matches']],type_ignores=[]),'<offline-guard>', 'exec'),scope)
        startup_ready=dict(main_pid=ready['pid'],unit=unit,producer_invocation_id=ready['invocation'])
        plan=dict(guard_plan_path=guard_ref['path'],guard=guard,minimum_free_bytes=sample['minimum_free_bytes'],
                  maximum_root_physical_bytes=sample['maximum_root_physical_bytes'])
        self.assertTrue(scope['matches'](sample,startup_ready,plan))
        for field,value in [('workers',[[21,22]]),('recorded_unix_seconds',stamp-17),('recorded_unix_seconds',stamp+2),
                            ('producer.pid',1),('producer.invocation_id','2'*32),('r2_mutations',True),
                            ('remote_mutations',True),('scratch_deleted',True),('trip_reason','budget'),
                            ('root_physical_observation.exceeds_budget',True),('guard_sha256',FOREIGN)]:
            self.assertFalse(scope['matches'](stale(sample,field,value),startup_ready,plan),field)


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
