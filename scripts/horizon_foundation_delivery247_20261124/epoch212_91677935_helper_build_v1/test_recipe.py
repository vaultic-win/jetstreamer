"""Validate the actual recipe and changed fitter call contract without taking a host census."""
from pathlib import Path
import ast
import hashlib
import json
import re
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'prepare.py'))
A=runpy.run_path(str(HERE/'admit.py'))
Q=json.loads((HERE.parent/'epoch212_91677935_retained/qualification-plan.json').read_text())

class Recipe(unittest.TestCase):
    def test_actual_compiler_vectors(self):
        donor=R['DONOR']
        self.assertEqual(R['ref'](donor/'accepted-build.json'),Q['donor_accepted_build'])
        inputs=json.loads((donor/'sources.json').read_text())
        for key in ('rustc','dependencies'):
            self.assertEqual(inputs[key],Q[key])
        self.assertEqual(len(Q['commands']),2)
        self.assertEqual(inputs['normal_selectors'],Q['normal_selectors'][:14])
        self.assertEqual(inputs['ignored_selectors'],Q['ignored_selectors'][:2])
        self.assertEqual(inputs['tests'],Q['tests'][:3])
        self.assertEqual(inputs['commands'][0][:-5],Q['commands'][0][:-5])
        self.assertEqual(len(Q['tests']),4)
        for old,new in zip(inputs['commands'],Q['commands']):
            self.assertEqual(R['normalize'](old,inputs['source']['path'],donor),
                             R['normalize'](new,Q['source']['path'],R['KIT']))

    def test_all_embedded_source_dependencies(self):
        self.assertEqual(Q['source'],R['ref'](Q['source']['path']))
        self.assertEqual(Q['source_packet'],R['ref'](Q['source_packet']['path']))
        self.assertEqual(Q['source_packet']['sha256'],'ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34')
        source=Path(Q['source']['path'])
        include,=re.findall(r'include_bytes!\(\s*"([^"]+)"',source.read_text())
        self.assertEqual((source.parent/include).resolve(),Path(Q['source_packet']['path']))
        selectors=re.findall(r'#\[test\]\s*(#\[ignore[^\n]*\]\s*)?fn (\w+)\(',source.read_text())
        self.assertEqual(Q['normal_selectors'],['tests::'+n for i,n in selectors if not i])
        self.assertEqual(Q['ignored_selectors'],['tests::'+n for i,n in selectors if i])
        self.assertEqual(len(Q['normal_selectors']),18)
        self.assertEqual(len(Q['ignored_selectors']),3)

    def test_canonical_kit_bindings(self):
        for file in ('admit.py','build.py','verify-drain.py'):
            actor=runpy.run_path(str(HERE/file))
            self.assertEqual(actor['KIT'],R['KIT'])
            self.assertEqual(actor['UNIT'],'qa-foundation-212-91677935-runtime-build-dec12-v1.service')
        for n,key in [('FIT','fit_helper'),('SUPPLEMENT','controller227'),('BINDING','controller227_binding')]:
            self.assertEqual(A[n],Path(Q[key]['path']))
            self.assertEqual(A[n+'_SHA'],Q[key]['sha256'])
            self.assertEqual(R['ref'](A[n]),Q[key])
        self.assertEqual(A['CPUS'],{20,21})
        self.assertEqual(A['CPUS'],set(Q['proposed_envelope']['cpus']))
        self.assertEqual((A['RAM'],A['DISK'],A['DURATION']),(1<<30,128<<20,120))

    def test_absent_controller_and_no_owner_subtraction(self):
        import copy
        live=A['live'];g=live.__globals__;old=g['dependencies'];events=[]
        owners={'guard','real-verifier','terminal'}
        census={'capacity':{'held':512<<20},'owners':{k:{} for k in owners},'checkpoint_227_controllers':[]}
        def project(c):events.append('project');return c,None
        def fit(c,k,cpu,ram,disk):
            events.append('fit');self.assertIs(c,census)
            return dict(ram_bytes=ram,persistent_bytes=disk,cpus=[20,21],siblings=[84,85],owners=sorted(c['owners']))
        call=lambda c:live(c,A['KIT'],{20,21},1<<30,128<<20)
        try:
            g['dependencies']=lambda:({'live':fit},{'projected':project,'CONTROLLER':'controller'})
            self.assertIsNone(call(census)['supplemental_controller227'])
            self.assertEqual(events,['project','fit','project'])
            for key,obj in [('owners',{'controller':{}}),('checkpoint_227_controllers',[{}])]:
                with self.assertRaises(AssertionError):call(dict(census,**{key:obj}))
            for wrong in [lambda c:(copy.deepcopy(c),None),lambda c:(c,{}),lambda c:(dict(c,owners={}),None)]:
                g['dependencies']=lambda:({'live':fit},{'projected':wrong,'CONTROLLER':'controller'})
                with self.assertRaises(AssertionError):call(census)
        finally:g['dependencies']=old

    def test_actual_retained_custody_and_nineteen_transcripts(self):
        gate=runpy.run_path(str(HERE/'source_gate.py'))
        a=runpy.run_path(str(HERE/'native_binding.py'))
        def small(ref):
            p=Path(ref['path'])
            self.assertEqual(p.suffix,'.json')
            self.assertLess(p.stat().st_size,4<<20)
            return a['bound'](ref)
        parent={k:Q['parent_verified_drain'][k] for k in ('path','sha256')}
        actual=small(parent)
        # This test only reads sealed JSON. Real admission independently hashes the binary.
        def contract(p,limit):
            self.assertEqual(str(p),actual['parent']['path']);self.assertEqual(limit,96<<20)
            return actual['parent']
        adapter=dict(bound=small,reference=contract)
        self.assertEqual(gate['parent_gate'](parent,adapter),actual)
        with self.assertRaises(AssertionError):gate['parent_gate'](dict(parent,sha256='a'*64),adapter)
        for i in range(19):
            def bad(r):
                row=small(r)
                if r==actual['test_transcripts'][i]:row['argv'].append('--ignored')
                return row
            with self.assertRaises(AssertionError):gate['parent_gate'](parent,dict(adapter,bound=bad))
        operator=small(dict(path=str(R['PARENT'].parent/'controls/roster-binding.json'),sha256='c66f8065323d881ffcc1466962909248ebdccb3d61f80536e56071ddb3efc6bb'))
        self.assertEqual(small(actual['original_target_custody']),small(operator['released_custody']))
        self.assertEqual(actual['source_manifest']['sha256'],Q['parent_source_manifest_sha256'])
        self.assertEqual(operator['controls']['recipe.json']['sha256'],Q['parent_recipe_sha256'])
        self.assertEqual(len(small(actual['source_manifest'])['parent_sources']),3633)
        self.assertEqual(actual['invocation'],Q['parent_invocation'])
        self.assertEqual(actual['parent']['sha256'],Q['actual_parent_sha256'])
        source=Path(Q['source']['path']).read_text()
        values=[actual['compiler_donor'],actual['cache_donor'],actual['source_packet'],actual['verified_prefix'],
                operator['released_custody'],actual['parent'],actual['source_manifest'],parent]
        for value in values:self.assertIn(value['sha256'],source)
        recipe=small(operator['controls']['recipe.json'])
        for title,field in [('TESTS','tests'),('IGNORED','ignored_tests')]:
            items=source.split('const '+title+':',1)[1].split('= [',1)[1].split('];',1)[0]
            self.assertEqual(re.findall('"([^"]+)"',items),recipe[field])
        self.assertEqual(len(recipe['ignored_tests']),5)
        self.assertEqual(len(recipe['tests']),19)

    def test_actual_pair_and_strict_recovery_source_delta(self):
        import copy
        m=runpy.run_path(str(HERE/'native_binding.py'))
        r=m['route_for'](m['ORIGINAL'],[])
        b,f=m['inspect_route'](r)
        release=m['bound'](r['release'])
        registry=m['bound'](f['native_registry_test_prerequisite'])
        self.assertNotIn(m['E231'],registry['selectors'])
        for kind,record in [('native',b),('fleet',f)]:
            self.assertIn(m['MAPS'][kind][0],Path(Q['source']['path']).read_text())
            self.assertIn(m['MAPS'][kind][1],Path(Q['source']['path']).read_text())
            next_map=record['source_hashes']|m['NEW_BLOBS']
            self.assertEqual(m['fingerprint'](next_map),m['MAPS'][kind][1])
            self.assertEqual(len(next_map),301 if kind=='native' else 674)
            expected=sorted(list(record['additional_exact_tests'])+([m['E231']] if kind=='native' else []))
            self.assertEqual(m['fingerprint'](expected),m['TESTS'][kind][1])
            bad=copy.deepcopy(record);bad['source_hashes'][m['REGISTRY']]='0'*64
            with self.assertRaises(AssertionError):m['maps'](kind,bad,False)
            with self.assertRaises(AssertionError):m['maps'](kind,record,True)
            bad=copy.deepcopy(record)
            test=next(iter(bad['additional_exact_tests']))
            bad['additional_exact_tests'][test]='test '+test+' ... ignored'
            with self.assertRaises(AssertionError):m['maps'](kind,bad,False)
        self.assertEqual(m['fingerprint'](sorted(registry['selectors']+[m['E231']])),m['PREREQS'][1])
        with self.assertRaises(AssertionError):
            m['pair'](m['ORIGINAL'],release,b,f,dict(registry,selectors=[]),m['BASE_REV'])
        with self.assertRaises(AssertionError):
            m['pair'](m['ORIGINAL'],release,b,f,registry,'a'*40)
        with self.assertRaises(AssertionError):m['route_for'](dict(m['ORIGINAL'],sha256='b'*64),[])
        with self.assertRaises(AssertionError):m['route_for'](m['ORIGINAL'],['a'*40,'/unused','b'*64])

    def test_prefix_example_matches_original_documents(self):
        m=runpy.run_path(str(HERE/'native_binding.py'))
        data=HERE.parent/'epoch212_91677935_retained'
        example=json.loads((data/'verified-prefix-example.json').read_text())
        source=Path(Q['source']['path']).read_text()
        packet=json.loads(Path(Q['source_packet']['path']).read_text())
        prior=example['profile']['verified_overlap'];drain=m['bound'](Q['predecessor_drain'])
        self.assertEqual(example['drain'],drain)
        for key in ['full_poh','completion','prior_strict_overlap','terminal']:
            actual=m['bound'](prior[key])
            self.assertIn(prior[key]['sha256'],source)
            if key=='terminal':
                for field,val in example[key].items():
                    if field=='private_output':
                        for k,v in val.items():self.assertEqual(actual[field][k],v)
                    else:self.assertEqual(actual[field],val)
            else:self.assertEqual(actual,example[key])
        self.assertEqual(prior['producer_invocation'],packet['prefix_invocation'])
        self.assertEqual(prior['checkpoint']['last_blockhash'],packet['headers']['91671050']['previousBlockhash'])
        self.assertEqual(example['profile']['checkpoint_obligations'],packet['known_checkpoints']|{'91671049':prior['checkpoint']})
        self.assertEqual(m['bound'](packet['previous_profile'])['readonly_bindings'],packet['immutable_inputs'])
        self.assertEqual(len(packet['immutable_inputs']),4)
        self.assertEqual(prior['raw_write_start'],92024232604)
        self.assertEqual(prior['raw_write_end_exclusive'],92103290853)
        self.assertEqual(example['prior_strict_overlap']['raw_write_end_exclusive'],92087357381)
        self.assertEqual(example['prior_strict_overlap']['positions'],28507)
        self.assertEqual(example['full_poh']['positions'],35508)
        names=Path(Q['source_packet']['path']).with_name('epoch-hashes.txt').read_text()
        self.assertEqual(len(names.splitlines()),7)
        self.assertIn(json.dumps(names),source)
        self.assertEqual(packet['target']['name'].split('/')[-1],names.splitlines()[-1])

    def test_dep_info_ties_both_paths_to_the_declared_sources(self):
        m=runpy.run_path(str(HERE/'depinfo.py'))
        p=Path(Q['source']['path'])
        include,=re.findall(r'include_bytes!\(\s*"([^"]+)"',p.read_text())
        lexical=[str(p),str(p.parent/include)]
        inputs=[dict(reference=r,identity=m['identity'](Path(r['path']).lstat())) for r in [Q['source'],Q['source_packet']]]
        for argv in Q['commands']:
            line=argv[-1]+': '+' '.join(lexical)
            self.assertEqual(m['validate_depinfo'](line,argv[-1],inputs,R['TREE'])['canonical_source_paths'],[r['reference']['path'] for r in inputs])
            for changed in [line+' '+lexical[0],line.split(' '+lexical[1])[0],line.replace(lexical[1],lexical[0])]:
                with self.assertRaises(AssertionError):m['validate_depinfo'](changed,argv[-1],inputs,R['TREE'])

if __name__=='__main__':unittest.main()
