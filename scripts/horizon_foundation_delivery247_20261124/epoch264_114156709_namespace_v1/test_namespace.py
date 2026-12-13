"""Offline generation and modeled future source-close tests only."""
from pathlib import Path
from unittest.mock import patch
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));C=P['C'];H=P['H'];I=runpy.run_path(str(HERE/'namespace_inputs.py'))

def fixture():
    actual={k:H['bound'](C[k]) for k in ('ACCEPT','PROPOSAL','DRAIN','PARENT_BUILD','CLOSURE')}
    p=actual['PROPOSAL']['prospect'];closure=actual['CLOSURE']['receipts'];terminal=H['bound'](closure['terminal'])
    candidate=dict(schema='foundation-264-114156709-retained-v3-source-candidate-v1',epoch=264,source_inputs=C['PROPOSAL'],closure_binding=C['CLOSURE'],bootstrap_slot=114128536,first_slot=114128537,last_slot=114156709,new_first_slot=114149277,full=p['full'],overlap=p['overlap'],producer_invocation='b89da0d1590444719e8a5f9fd574f6a4',seam=terminal['private_output']['terminal_checkpoint'],closed_predecessor=copy.deepcopy(closure),held_inputs=p['input_bindings'],checkpoint_names=p['checkpoint_names'],node=p['node'],worker=p['worker'],synthetic_test_only=True,**{k:p[k] for k in ('cold','older_intermediate','intermediate')})
    candidate=copy.deepcopy(candidate)
    for k in ('predecessor_full_poh_verified','predecessor_strict_overlap_verified','predecessor_pid1_and_physical_closure_verified','strict_all_record_fields_required'):candidate[k]=True
    for k in ('raw_write_translation','successor_full_poh_verified','successor_strict_overlap_verified','replay_admitted','publication_authorized'):candidate[k]=False
    cr=C['ref'](C['CLOSE']/'output/source-candidate.json','a'*64);ar=C['ref'](C['CLOSE']/'accepted-build.json','b'*64);dr=C['ref'](C['CLOSE']/'verified-drain.json','c'*64)
    close=dict(schema='foundation-264-retained-v3-bounded-source-build-v1',unit='qa-foundation-264-114156709-retained-v3-source-close-dec13-v1.service',mode='close',compiler_acceptance=C['ACCEPT'],proposal=cr,source_sha256=C['SOURCE_SHA'],artifact=actual['ACCEPT']['artifact'],physically_drained=True,metadata_qualification_succeeded=True,pid1_success='s=synthetic-only',normal_test_count=0,tests_passed=False,publication_authorized=False,replay_admitted=False,verified_drain=dr,launch=C['ref'](C['CLOSE']/'launch.json','d'*64),build=C['ref'](C['CLOSE']/'output/build.json','e'*64),invocation_id='a'*32)
    drain={k:close[k] for k in ('launch','build','invocation_id','pid1_success','physically_drained')}
    docs={C[k]['path']:v for k,v in actual.items()};docs.update({cr['path']:candidate,ar['path']:close,dr['path']:drain})
    binding=dict(schema='foundation-264-114156709-namespace-source-binding-v1',static_acceptance=C['ACCEPT'],static_proposal=C['PROPOSAL'],acceptance=ar,candidate=cr,negative_fixture=None,production_admitted=False,publication_authorized=False)
    def read(r):return copy.deepcopy(docs[r['path']]) if r['path'] in docs else H['bound'](r)
    return binding,docs,read

class Namespace(unittest.TestCase):
    def test_actual_static_build_and_pure_future_close_join(self):
        b,d,read=fixture();c=C['source'](b,read)
        self.assertTrue(c['synthetic_test_only']);self.assertEqual(c['seam']['next_write_version'],183047151723)
        self.assertEqual(read(C['ACCEPT'])['normal_test_count'],11)
    def test_missing_physical_and_failed_native_close_are_refused(self):
        for field,value in [('metadata_qualification_succeeded',False),('physically_drained',False),('normal_test_count',11),('compiler_acceptance',C['DRAIN']),('unit','foreign.service'),('schema','foreign-close')]:
            b,d,read=fixture();d[b['acceptance']['path']][field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):C['source'](b,read)
        b,d,read=fixture();d[b['candidate']['path']]['closed_predecessor']['physical_closure']['sha256']='0'*64
        with self.assertRaises(AssertionError):C['source'](b,read)
    def test_zero_translation_and_exact_predecessor_are_required(self):
        for field,value in [('raw_write_translation',True),('producer_invocation','0'*32),('last_slot',114149276),('predecessor_strict_overlap_verified',False)]:
            b,d,read=fixture();d[b['candidate']['path']][field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):C['source'](b,read)
    def test_both_generated_scopes_are_inert_and_target_exact_new_endpoint(self):
        for phase in ('workerless','eof'):
            b,d,read=fixture()
            if phase=='eof':b['negative_fixture']=C['ref'](C['KITS']['workerless']/'verified-drain.json','f'*64)
            with patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no process')):
                files,review=P['render'](b,phase,Path('/offline/'+phase),read)
            self.assertFalse(review['fixture_started'])
            for name,data in files.items():
                if name.endswith('.py'):ast.parse(data,filename=name)
            text=files['fixture.py'].decode();self.assertNotIn('unused()',text);self.assertNotIn('controls-cpuquote-v1004',text)
            if phase=='workerless':self.assertIn('5 snapshot hash(es)',text);self.assertIn('4 post-bootstrap checkpoint(s)',text)
            plan=json.loads(files['namespace-plan.json']);profile=plan['profile']
            self.assertEqual(plan['production_assignment'],C['assignment']())
            self.assertEqual(profile['checkpoint_chain'][-1]['slot'],114149276)
            self.assertEqual(profile['last_slot'],114156709)
            self.assertIn("'--plan-sha256',PLAN,'--self-sha256',SHA",files['seal.py'].decode())
            ref=lambda path:C['ref'](path,hashlib.sha256(files[Path(path).name]).hexdigest())
            with patch.dict(I['validate_profile'].__globals__['H'],ref=ref):I['validate_profile'](profile,read(b['candidate']),phase)
    def test_no_old_sources_copied_or_relocated_as_payloads(self):
        b,d,read=fixture();files,_=P['render'](b,'workerless',Path('/offline/negative'),read)
        profile=json.loads(files['namespace-plan.json'])['profile'];candidate=read(b['candidate'])
        for a,z in zip(candidate['held_inputs'],profile['readonly_bindings'],strict=True):
            self.assertEqual({k:v for k,v in a.items() if k!='destination'},{k:v for k,v in z.items() if k!='destination'})
        self.assertEqual(sum(r['size'] for r in profile['readonly_bindings']),26961723602)
        self.assertEqual(C['assignment']()['retirement_credit_bytes'],0)
    def test_helpers_preserve_kernel_remount_drop_and_exact_copy_controls(self):
        for phase in ('workerless','eof'):
            for name in ('mount_namespace.py','guard_proof.py','worker_exec_probe.py'):
                text=P['transform'](phase,name,P['donor'](phase,name)).decode()
                if name=='mount_namespace.py':
                    for phrase in ('MS_REMOUNT|MS_BIND|MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC','assert_private_namespace','assert_dropped_credentials','os.set_inheritable' if 'os.set_inheritable' in P['donor'](phase,name) else 'CAPABILITY_NAMES'):self.assertIn(phrase,text)
                if name=='worker_exec_probe.py':self.assertIn("proof['stdin_bytes_sent']==0",text);self.assertIn("proof['replay_requested'] is False",text)
    def test_current_capacity_changes_only_candidate_envelope(self):
        original=(HERE.parent/'epoch227_98265248_guard/capacity.py').read_text();actual=(HERE/'capacity.py').read_text()
        self.assertEqual(actual,original.replace("assert (set(cpus),ram,disk) in [({38,39},4<<30,128<<20),({38,44},2<<30,144<<20)]","assert (set(cpus),ram,disk)==({28,34},3<<30,144<<20)"))
        for text in ('stages(census,cfg,bound,explicit)',"admitted_owners(census,cfg['delivery253'],bound,completion253)","margins['hard_ram']",'minimum_interval_seconds','WIDTH','f6c93bf1'):self.assertIn(text,actual)
    def test_control_gate_contains_no_historical_unused_calls(self):
        text=(HERE/'controls.py').read_text()
        for disallowed in ('after_trigger','producer_release(',"['verify_release']",'unused()'):self.assertNotIn(disallowed,text)
        self.assertIn("Q['width231'](reg,bound)",text);self.assertIn("census['active_hourly_231_registration']==reg",text)
        self.assertIn('startup-width-dec13-v2.scope',text)
    def test_source_static_inputs_and_both_parent_source_names_are_bound(self):
        for key in ('held_inputs','checkpoint_names','node','worker','cold','seam'):
            b,d,read=fixture();target=d[b['candidate']['path']][key]
            if isinstance(target,list):target[0]['sha256']='0'*64
            elif key in ('cold','seam'):target['bank_hash']='wrong-bank'
            else:target['sha256']='0'*64
            with self.subTest(key=key),self.assertRaises(AssertionError):C['source'](b,read)
        b,d,read=fixture();rows=copy.deepcopy(H['bound'](C['PARENT_SOURCES']));d[C['PARENT_SOURCES']['path']]=rows
        row,=[r for r in rows if r['path'].endswith('/historical.rs')];row['sha256']='0'*64
        with self.assertRaises(AssertionError):C['source'](b,read)
    def test_seal_rejects_changed_omitted_and_foreign_operator_files(self):
        b,d,read=fixture();b['operator_hashes']={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in C['OPERATOR_FILES']}
        files,_=P['render'](b,'workerless',Path('/offline/negative'),read)
        manifest=json.loads(files['package.json']);plan=json.loads(files['deployment-plan.json'])
        seal=dict(members=[dict(name=r['name'],mode='0444',bytes=len(files[r['name']]),sha256=r['sha256']) for r in plan['members']])
        hashes={r['name']:r['sha256'] for r in seal['members']};I['validate_seal'](manifest,seal,b,hashes)
        for mutation in ('changed','omitted','duplicate','foreign','writable','bound_operator'):
            m,z,x,h=copy.deepcopy((manifest,seal,b,hashes))
            if mutation=='changed':h['controls.py']='0'*64
            if mutation=='omitted':z['members'].pop()
            if mutation=='duplicate':z['members'].append(copy.deepcopy(z['members'][0]))
            if mutation=='foreign':z['members'][0]['name']='../controls.py'
            if mutation=='writable':z['members'][0]['mode']='0644'
            if mutation=='bound_operator':x['operator_hashes']['controls.py']='0'*64
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):I['validate_seal'](m,z,x,h)
    def test_profile_rejects_wrong_endpoint_worker_mount_and_checkpoint(self):
        b,d,read=fixture();files,_=P['render'](b,'workerless',Path('/offline/negative'),read)
        original=json.loads(files['namespace-plan.json'])['profile'];candidate=read(b['candidate'])
        def ref(path):return C['ref'](path,hashlib.sha256(files[Path(path).name]).hexdigest())
        for mutation in ('endpoint','worker','binding','checkpoint','argv','environment','protocol'):
            profile=copy.deepcopy(original)
            if mutation=='endpoint':profile['last_slot']-=1
            if mutation=='worker':profile['worker']['sha256']='0'*64
            if mutation=='binding':profile['readonly_bindings'][0]['inode']+=1
            if mutation=='checkpoint':profile['checkpoint_chain'][3]['bank_hash']='wrong'
            if mutation=='argv':profile['argv'][2]=str(C['ROOTS']['workerless']/'wrong-ledger')
            if mutation=='environment':profile['environment']['JETSTREAMER_SKIP_SNAPSHOT_VERIFY']='1'
            if mutation=='protocol':profile['worker_execution_route']['probe_protocol_frames']=1
            with self.subTest(mutation=mutation),patch.dict(I['validate_profile'].__globals__['H'],ref=ref),self.assertRaises(AssertionError):I['validate_profile'](profile,candidate,'workerless')
    def test_published_checks_ancestors_exact_file_set_and_current_bytes(self):
        b,d,read=fixture();b.update(namespace_worktree='/offline/tree',namespace_revision='a'*40,operator_hashes={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in C['OPERATOR_FILES']})
        tip='b'*40;calls=[]
        def output(argv,**kwargs):
            calls.append(argv)
            if argv[-2:]==['rev-parse','origin/account-updates']:return tip+'\n'
            spec=argv[-1];revision,path=spec.split(':',1)
            assert revision in (tip,b['namespace_revision'])
            return (HERE.parents[2]/path).read_bytes()
        with patch('subprocess.check_output',side_effect=output),patch('subprocess.run') as run:
            self.assertEqual(H['published'](b),tip);self.assertEqual(run.call_count,2)
            bad=copy.deepcopy(b);bad['operator_hashes'].pop('capacity.py')
            with self.assertRaises(AssertionError):H['published'](bad)
            bad=copy.deepcopy(b);bad['operator_hashes']['controls.py']='0'*64
            with self.assertRaises(AssertionError):H['published'](bad)
        with patch('subprocess.check_output',side_effect=output),patch('subprocess.run',side_effect=RuntimeError('unpublished')):
            with self.assertRaises(RuntimeError):H['published'](b)
    def test_actual_v1028_report_is_accepted_only_with_fresh_deadline(self):
        from datetime import datetime
        report=C['ref']('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1028/completion.json','7380e6cd5fc55a51f54cda1e72e3a77094e17e25a30e0460dfe5bf7aff801ba5')
        c=H['bound'](report);obs=H['bound'](c['observer']);start=datetime.fromisoformat(obs['recorded_at_utc'].replace('Z','+00:00')).timestamp()
        self.assertEqual(H['Q']['report'](report,H['bound'],90,start+1),start+1800)
        with self.assertRaises(AssertionError):H['Q']['report'](report,H['bound'],90,start+1620)
        def wrong(r):
            v=H['bound'](r)
            if r==report:v['controls']['fleet']['sha256']='0'*64
            return v
        with self.assertRaises(AssertionError):H['Q']['report'](report,wrong,90,start+1)
    def test_fixed_size_and_cpu_proposal_does_not_grant_replay(self):
        p=C['assignment']();self.assertEqual(p['tree_cap_bytes'],688<<30);self.assertEqual(p['producer_ram_bytes'],176<<30)
        self.assertEqual(p['placement_home_bytes'],(698<<30)+(128<<20));self.assertEqual(p['producer_cpus'],list(range(28,34)))
        self.assertEqual((p['guard_cpu'],p['terminal_cpu']),(34,35));self.assertFalse(p['publication_authorized'])

if __name__=='__main__':unittest.main(verbosity=2)
