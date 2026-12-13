"""Source-only regressions; synthetic dictionaries here are never qualification receipts."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
I=runpy.run_path(str(HERE/'inputs.py'))


def sample():
    refs={k:dict(path=str(p),sha256=str(i)*64) for i,(k,p) in enumerate(I['PATHS'].items(),1)}
    refs['prerequisites']=copy.deepcopy(I['S']['PREREQ'])
    alias_sample=json.loads((HERE/'alias-fixture.json').read_text())
    retry=dict(negative=I['NEGATIVE'],failure=I['FAILURE'],source=dict(path=str(I['CODE']/'source.json'),sha256='a'*64))
    eof=dict(schema='foundation-227-98265248-eof-namespace-drain-v2',negative_fixture=I['NEGATIVE'],eof_retry=retry,
        producer=dict(ControlGroup='/system.slice/horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service',InvocationID='1'*32),
        guard_invocation='2'*32,stdin_bytes_sent=0,pid1_success_cursor='synthetic-test-only',guard_pid1_success_cursor='synthetic-test-only-guard',
        stdout=dict(path='/synthetic/stdout',sha256='b'*64))
    eof.update({k:True for k in ('fixture_drained','producer_drained','guard_drained','worker_started','copied_worker_eof_qualified','privileges_dropped','namespace_preflight_passed')})
    eof.update({k:False for k in ('publication_authorized','production_admitted','replay_requested','initialize_request_sent','bank_witness')})
    p=dict(schema='foundation-epoch227-98265248-guarded-startup-inputs-v4',copied_worker_eof_drain=refs['eof'],
        eof_retry=retry,namespace_preflight=I['NEGATIVE'],retained_eof_failure=I['FAILURE'],worker_copy_proof=eof['stdout'],copied_worker_eof_qualified=True,
        unit=I['S']['OLD_UNIT'],run_root=str(I['S']['OLD']),visible_root=str(I['VISIBLE']))
    p.update({k:dict(test_only=k) for k in ('namespace_scope','node','worker','inputs','argv','environment','guard_qualification')})
    p['inputs']=alias_sample['proof']['declared_inputs']
    guard_ref,guard_docs=runpy.run_path(str(HERE.with_name('epoch227_98265248_guard_v7_after266')/'test_guard.py'))['model']()
    qualified=I['G']['validate'](guard_ref,lambda r:guard_docs[r['path']])
    deployment=runpy.run_path(str(HERE/'test_guard_deployment.py'))['model'](guard_ref,guard_docs)
    profile=dict(p,unit=I['UNIT'],run_root=str(I['HOST']),schema='foundation-epoch227-checkpoint-98265248-prepared-profile-v7',prerequisites=refs['prerequisites'],startup_fixture=refs['inert'],
        guard=qualified['guard'],guard_acceptance=guard_ref,runtime_guard_qualification=qualified,guard_deployment=deployment)
    profile['alias_generation']=dict(source_unit=I['S']['OLD_UNIT'],source_host=str(I['S']['OLD']),unit=I['UNIT'],host=str(I['HOST']),visible=str(I['VISIBLE']),preserved_eof_prerequisites=refs['prerequisites'],failed_inert=I['S']['FAILED'],failed_scratch_inert=I['S']['SCRATCH_FAILURE'],failed_guard_inert=I['S']['GUARD_FAILURE'],readonly_backing=True,noexec_backing=True,writable_view_count=1,undeclared_writable_views_allowed=False)
    profile.update({k:False for k in ('production_authorized','publication_authorized','launch_admitted','translation_authorized','strict_overlap_verified','bank_witness')})
    inert=dict(schema='foundation-epoch227-checkpoint-98265248-retained-startup-fixture-v7',fixture_drained=True,
        original_run_root_reusable=True,actual_historical_worker_started=False,readonly_input_count=7,invocation='3'*32,
        producer_pid1_success_cursor='synthetic-test-only-inert',fixture_fit=dict(path=str(I['INERT']/'fixture-fit.json'),sha256='c'*64))
    inert['release']=dict(producer=dict(main_pid=12345))
    inert['private_alias']=dict(path=str(I['INERT']/'private-alias.json'),sha256='d'*64)
    inert['fixture_layout']=dict(path=str(I['INERT']/'fixture-layout.json'),sha256='e'*64)
    observation_ref=dict(path=str(I['INERT']/'private-alias-observation.json'),sha256='f'*64)
    alias=dict(unit=I['UNIT'],invocation=inert['invocation'],publication_authorized=False,prerequisites=refs['prerequisites'],observation=observation_ref,**alias_sample)
    layout=dict(root=str(I['HOST']),visible_root=str(I['VISIBLE']),inputs=p['inputs'],alias_anchor=alias_sample['anchor'])
    proof=alias_sample['proof']
    raw='\n'.join(f"{r['mount_id']} {r['parent_id']} {r['device']} {r['root']} {r['target']} {','.join(r['flags'])} {' '.join(r['optional'])} - {r['filesystem']} {r['source']} rw" for r in proof['complete_mount_table'])+'\n'
    observed=dict(anchor=alias['anchor'],producer_pid=12345,mount_namespace=proof['mount_namespace'],visible_descriptors=proof['visible_descriptors'],mountinfo=raw,mount_table=proof['complete_mount_table'],declared_inputs=p['inputs'])
    profile['scratch_bootstrap']=dict(path=str(I['TOOLS']/'scratch_bootstrap.py'),sha256='a'*64)
    profile['runner']=dict(path=str(I['TOOLS']/'epoch227_checkpoint_startup.py'),sha256='b'*64)
    inert['scratch_bootstrap']=dict(path=str(I['INERT']/'scratch-bootstrap-plan.json'),sha256='c'*64)
    helper=runpy.run_path(str(HERE.with_name('epoch227_98265248_startup_v7_aftereof5_postguardfailure')/'scratch_bootstrap.py'))
    boot=helper['plan'](inert['fixture_layout'],layout,profile['runner'],dict(path=str(I['INERT']/'runner-plan.json'),sha256='d'*64),profile['scratch_bootstrap'],'6d947943-ee2d-44ea-a0b5-bf86f46c9f1f','inert')
    nested={**guard_docs,inert['scratch_bootstrap']['path']:boot,inert['private_alias']['path']:alias,inert['fixture_layout']['path']:layout,observation_ref['path']:observed}
    docs=dict(eof=eof,prerequisites=p,inert=inert,profile=profile,_nested=nested)
    return refs,docs


class OverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values,cls.overlay=R['render']()
        cls.prior=R['donor']()[0]

    def test_exact_donor_all_prior_routes_retained(self):
        self.assertEqual(len(self.prior),26)
        self.assertEqual(len(self.values),31)
        self.assertEqual(self.overlay['donor'],'193fab2bed0e012df625708740d1bcf4f7509e97')
        for name,old in self.prior.items():
            if name not in self.overlay['changed']:self.assertEqual(self.values[name],old)
        handoff=self.values[R['N']+'verification_handoff.rs']
        old_handoff=self.prior[R['N']+'verification_handoff.rs']
        for field in ('state','runtime'):
            for value in re.findall(r'\b'+field+r': "([^"]+)"',old_handoff):self.assertIn(field+': "'+value+'"',handoff)
        for module in ('AFTER212_V2_DISPATCH','AFTER266_RETAINED_DISPATCH'):
            self.assertIn(module,handoff)
        self.assertEqual(self.values['jetstreamer-r2/src/fleet/focused_foundation.rs'],self.prior['jetstreamer-r2/src/fleet/focused_foundation.rs'])

    def test_mutated_donor_rejected_before_new_route(self):
        bad=dict(self.prior);bad[R['N']+'checkpoint227.rs']+='\n// mutation\n'
        with self.assertRaises(AssertionError):R['render227'](bad)

    def test_source_only_overlay_aliases_and_selectors_are_exact(self):
        self.assertFalse(self.overlay['compiled']);self.assertFalse(self.overlay['admission_issued'])
        paths=self.overlay['paths']
        self.assertEqual(len({x['compiled_copy'] for x in paths.values()}),len(paths))
        for path,text in self.values.items():self.assertEqual(paths[path]['compiled_sha256'],hashlib.sha256(text.encode()).hexdigest())
        all_text='\n'.join(self.values.values())
        for rows in self.overlay['selectors'].values():
            for row in rows:self.assertEqual(all_text.count('fn '+row['name'].split('::')[-1]+'('),1)
        for path in self.overlay['changed']:self.assertTrue(paths[path]['compiled_copy'].endswith('_227_retained_v7_after266_dec13.rs'))
        self.assertIn('if route.unit == RETAINED_98265248_V7.unit {7} else {1}',self.values[R['N']+'checkpoint227.rs'])

    def test_required_selectors_cannot_be_omitted_relabelled_or_self_authorized(self):
        gate=runpy.run_path(str(HERE/'source_proof.py'))
        expected=copy.deepcopy(self.overlay['selectors'])
        plan=dict(source_overlay=dict(selectors=copy.deepcopy(expected)),required_tests={
            role:[[row['name'],row['ignored']] for row in rows]+[['retained::donor::test',False]]
            for role,rows in expected.items()})
        self.assertTrue(gate['required_selectors'](plan,expected))
        for role in expected:
            mutations=[]
            missing=copy.deepcopy(plan);missing['required_tests'][role].pop(0);mutations.append(missing)
            relabelled=copy.deepcopy(plan);relabelled['required_tests'][role][0][1]=not relabelled['required_tests'][role][0][1];mutations.append(relabelled)
            duplicate=copy.deepcopy(plan);duplicate['required_tests'][role].append(duplicate['required_tests'][role][0]);mutations.append(duplicate)
            self_authorized=copy.deepcopy(missing);self_authorized['source_overlay']['selectors'][role].pop(0);mutations.append(self_authorized)
            fake_bool=copy.deepcopy(plan);fake_bool['required_tests'][role][0][1]=int(fake_bool['required_tests'][role][0][1]);mutations.append(fake_bool)
            for bad in mutations:
                with self.subTest(role=role,mutation=mutations.index(bad)),self.assertRaises(AssertionError):gate['required_selectors'](bad,expected)

    def test_rust_templates_parse_without_compilation(self):
        rust=[(p,t) for p,t in self.values.items() if p.endswith('.rs') and (p in self.overlay['changed'] or p in self.overlay['added'])]
        self.assertEqual(len(rust),10)
        for path,text in rust:
            proc=subprocess.run(['/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt','--edition','2024','--config','skip_children=true','--emit','stdout'],input=text.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            self.assertEqual(proc.returncode,0,(path,proc.stderr.decode()))

    def test_all_operator_python_parses_and_old_projector_is_preserved(self):
        for path in HERE.glob('*.py'):ast.parse(path.read_text(),str(path))
        self.assertEqual(hashlib.sha256((HERE/'account_controller_previous.py').read_bytes()).hexdigest(),'714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a')
        self.assertEqual(hashlib.sha256((HERE/'account_controller_v1.py').read_bytes()).hexdigest(),'c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c')

    def test_future_inputs_are_required_and_mutations_rejected(self):
        refs,docs=sample()
        def validate(r,d):
            return I['validate'](r,lambda row: d[next(k for k,v in r.items() if row==v)] if row in r.values() else d['_nested'][row['path']])
        env=validate(refs,docs)
        self.assertEqual(env['JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256'],refs['profile']['sha256'])
        changes=[('eof','replay_requested',True),('eof','guard_drained',False),('eof','stdin_bytes_sent',1),
                 ('inert','actual_historical_worker_started',True),('inert','fixture_drained',False),('inert','invocation','1'*32),
                 ('profile','guard_deployment',{}),('profile','runtime_guard_qualification',{}),('profile','guard_qualification',{}),
                 ('profile','publication_authorized',True),('profile','run_root',str(I['VISIBLE'])),
                 ('prerequisites','copied_worker_eof_drain',dict(path='/other',sha256='d'*64))]
        for name,key,value in changes:
            bad=copy.deepcopy(docs);bad[name][key]=value
            with self.subTest(name=name,key=key),self.assertRaises((AssertionError,KeyError)):validate(refs,bad)
        for key in refs:
            bad=copy.deepcopy(refs);bad[key]['path']+='.other'
            with self.subTest(path=key),self.assertRaises(AssertionError):validate(bad,docs)
            bad=dict(refs);del bad[key]
            with self.subTest(missing=key),self.assertRaises(AssertionError):validate(bad,docs)

    def test_production_mount_settings_match_v7_fixture_backing_policy(self):
        launch=runpy.run_path(str(HERE/'launch.py'))
        legacy=runpy.run_path(str(HERE.parent/'epoch227_checkpoint_launch.py'))
        self.assertEqual(hashlib.sha256((HERE.parent/'epoch227_checkpoint_launch.py').read_bytes()).hexdigest(),launch['LEGACY']['sha256'])
        legacy['settings'].__globals__.update({k:launch[k] for k in ('ROOT','STATE','END','DURATION','MEMORY','HOME','SCRATCH','LOG')})
        _,docs=sample();profile=docs['profile'];visible=launch['VISIBLE'];host=launch['ROOT']
        profile['worker']=dict(path='/synthetic/worker')
        profile['environment']={
            'CLOUDSDK_CONFIG':str(visible/'scratch/empty-gcloud'),'CLOUDSDK_CORE_DISABLE_PROMPTS':'1',
            'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME':'1','JETSTREAMER_FORCE_LEGACY_INDEX':'1',
            'JETSTREAMER_HISTORICAL_WORKER_V1_6_25':profile['worker']['path'],
            'JETSTREAMER_NETWORK':'mainnet','JETSTREAMER_PRIVATE_RUN_ROOT':str(visible/'state'),
            'JETSTREAMER_SKIP_SNAPSHOT_VERIFY':'0','JETSTREAMER_VERIFY_SNAPSHOTS':'1',
            'LANG':'C','PATH':'/usr/bin:/bin','RAYON_NUM_THREADS':'2','RUST_LOG':'info',
            'RUST_MIN_STACK':'67108864','SOLANA_RAYON_THREADS':'2','TMPDIR':str(visible/'scratch'),
            'TOKIO_WORKER_THREADS':'2'}
        settings=launch['settings'](legacy,profile)
        for arg in (f'ReadOnlyPaths={host}',f'BindReadOnlyPaths={host}:{host}:norbind',f'NoExecPaths={host}',
            f'BindPaths={host}:{visible}:norbind',f'NoExecPaths={visible}',f'NoExecPaths={visible}/ledger/compact-indexes',
            'PrivateMounts=yes','MountFlags=private','AllowedCPUs=38-41','MemorySwapMax=0',
            'NoNewPrivileges=yes','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN',f'MemoryMax={208<<30}'):
            self.assertEqual(settings.count('--property='+arg),1,arg)
        self.assertEqual(len([s for s in settings if s.startswith('--property=BindReadOnlyPaths=')]),9)
        self.assertEqual(len([s for s in settings if s.startswith('--property=NoExecPaths=')]),10)
        self.assertEqual({s.split('=',2)[1]:s.split('=',2)[2] for s in settings if s.startswith('--setenv=')},profile['environment'])
        profile['environment']['JETSTREAMER_CLEAR_ACCOUNTS_ON_START']='1'
        with self.assertRaises(AssertionError):launch['settings'](legacy,profile)

    def test_peer_handoff_refuses_missing_peer_stale_controls_or_unproven_drain(self):
        launch=runpy.run_path(str(HERE/'launch.py'))
        plan=dict(scope_bindings={'test_only':'new-union'},accepted_controls={'test_only':'new-triple'},native_release={'test_only':'new-native'})
        base=dict(publication_authorized=False,evidence=[dict(path='/synthetic/test-only',sha256='1'*64)])
        peers={
            '212':dict(base,epoch=212,mode='qualified-dispatch',accepted_controls=plan['accepted_controls'],native_release=plan['native_release']),
            '264':dict(base,epoch=264,mode='verified-closed',full_verified=True,strict_verified=True,producer_drained=True,guard_drained=True,verifier_drained=True,collector_drained=True),
            '266':dict(base,epoch=266,mode='verified-closed',full_verified=True,producer_drained=True,guard_drained=True,verifier_drained=True)}
        proof=dict(schema='foundation-227-98265248-after266-peer-proof-v1',scope_bindings=plan['scope_bindings'],peers=peers,publication_authorized=False,admission_issued=False)
        self.assertEqual(launch['peer_binding_fields'](plan,proof),peers)
        for epoch,key,value in [('212','accepted_controls',{'test_only':'old-triple'}),('212','native_release',{}),
                ('264','producer_drained',False),('264','collector_drained',False),('264','strict_verified',False),('264','mode','verification-started'),
                ('266','full_verified',False),('266','guard_drained',False),('266','evidence',[])]:
            bad=copy.deepcopy(proof);bad['peers'][epoch][key]=value
            with self.subTest(epoch=epoch,key=key),self.assertRaises(AssertionError):launch['peer_binding_fields'](plan,bad)
        for epoch in peers:
            bad=copy.deepcopy(proof);del bad['peers'][epoch]
            with self.subTest(missing=epoch),self.assertRaises(AssertionError):launch['peer_binding_fields'](plan,bad)


if __name__=='__main__':unittest.main()
