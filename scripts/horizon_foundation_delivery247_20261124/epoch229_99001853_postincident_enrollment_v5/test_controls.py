"""Offline admission-source and metadata tests, with strictly synthetic receipts."""
from pathlib import Path
import ast,copy,json,runpy,unittest
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare_contract.py'))
Q,K,R=P['Q'],P['K'],P['R']
ref=lambda path:Q['PIN'](path,Q['sha'](str(path).encode()))


def recipe(role):
    # Only enough text to exercise each transformation and selector argument.
    collector=role=='collector'
    rev='1'*40
    mapping={'stub.rs':'a'*64}
    previous=K['D']['PRIVATE']
    old_tree=str(K['OLD']['TREE'])
    old_spec={'revision' if collector else 'source_revision':previous,
              'source_paths' if collector else 'sources':mapping,'commands':[['check',old_tree]]*(5 if collector else 3),
              'dependency_hashes':{str(n):'b'*64 for n in range(56 if collector else 34)}}
    text='"""Synthetic descriptor."""\n'
    text+=f"kit={str(K['D']['kit'](role))!r}\nunit={K['D']['unit'](role)!r}\ntree={old_tree!r}\nsource={previous!r}\n"
    if collector:
        text+="def inert():\n    paths=['stub.rs']\n    names=['stub.rs']\n    expected_joint={}\n    for cmd in commands:pass\n    compiled={}\n    result(json.dumps(dict(additional_exact_tests=additional_tests,commands=commands)))\n    print(json.dumps(dict(commands=commands),sort_keys=True));return\n"
    else:
        old_spec['additional_env']={'STUB':'a'*64}
        text+=K['coverage'](mapping)
        text+="expected_joint={}\nenv.update("+repr(old_spec['additional_env'])+")\ncompiled={}\nresult={'source_revision':revision,}\nanswer={'additional_env':"+repr(old_spec['additional_env'])+"}\n"
    original={'build.py':text.encode(),'sources.json':Q['encode'](old_spec)}
    stub=dict(base='9'*40,private=rev,restored='2'*40,controller={'fixture':True})
    maps={'model.d':{'source-'+str(n):'a'*64 for n in range(Q['COUNTS'][role][0])}}
    mapping=dict(mapping,**maps['model.d'])
    donor=dict(files={role:original},scope={role:ref('/previous/accepted-build.json')})
    return donor,mapping,stub,maps


class Material(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=P['helpers']()
        cls.overlay=R['render'](Q['PREFLIGHT']['sha256'])[1]

    def test_complete_private_inventory_preserves_old_non_root_names(self):
        source=P['SOURCE']
        keys={str(n):'1'*64 for n in range(6189)}
        rows={k:dict(source_revision=source['PREVIOUS'],source_manifest={
            ('revision' if k=='collector' else 'source_revision'):source['PREVIOUS'],
            ('source_paths' if k=='collector' else 'sources'):dict(keys)}) for k in source['ROLES']}
        contract=dict(private=source['PREVIOUS'],roles=rows)
        names={p+'/exact.rs' for p in source['ROOTS']}
        data=('\0'.join(sorted(names))+'\0').encode()
        self.assertEqual(source['source_set'](contract,data,data),set(keys)|names)
        for item in (b'../epoch.rs',b'/epoch.rs',b'other/file',b'a:b',b'scripts/../extra'):
            with self.assertRaises(AssertionError):source['indexed'](data+item+b'\0')
        other=data+(source['ROOTS'][0]+'/more.rs').encode()+b'\0'
        with self.assertRaises(AssertionError):source['source_set'](contract,data,other)
        rows['fleet']['source_manifest']['sources'].pop('1')
        with self.assertRaises(AssertionError):source['source_set'](contract,data,data)

    def test_blob_inventory_rejects_missing_wrong_type_or_extra(self):
        decode=P['SOURCE']['decode']
        row=b'9'*40+b' blob 3\nabc\n'
        self.assertEqual(decode({'x'},row),{'x':Q['sha'](b'abc')})
        for body in (row[:-1],row+row,row.replace(b'blob',b'tree'),b'x missing\n'):
            with self.assertRaises((ValueError,AssertionError)):decode({'x'},body)

    def test_prior_helpers_and_active_projector_separate(self):
        self.assertEqual(len(self.h),32)
        for key in ('current266.py','current256.py','lifecycle256.py','pricing.py','fit.py'):
            self.assertIn(key,self.h)
        self.assertIn(Q['sha'](self.h['account_controller_227.py']).encode(),self.h['fit227.py'])
        self.assertIn(Q['sha'](self.h['account_controller.py']).encode(),self.h['fit.py'])
        self.assertTrue(self.h['fit227.py'].count(b"helper['projected'](census)")==2)

    def test_all_roles_descriptor_and_seal(self):
        for role in Q['ROLES']:
            donor,mapping,stub,maps=recipe(role)
            rows=self.overlay['selectors'][role]
            env={name:'a'*64 for name in K['ENV_KEYS']}
            row,files=P['render_role'](role,donor,mapping,stub,rows,maps,env,ref('/prior/release.json'),self.h)
            self.assertEqual(len(files),37)
            self.assertEqual(len(row['member_hashes']),36)
            self.assertEqual(row['source_manifest']['additional_env'].items()>=env.items(),True)
            for k,s in files.items():
                if k.endswith('.py'):ast.parse(s)
            admit=files['admit.py']
            for expected in (row['kit'],row['unit'],str(Q['TREE']),str(Q['BASE']),"with_name('current227.py')",
                             "with_name('fit227.py')","AllowedCPUs=8-11","DURATION="+str(240 if role=='fleet' else 180),
                             "controls.check_fit", "DURATION+90", "len(FILES)==36"):
                self.assertIn(expected.encode(),admit)
            self.assertNotIn(b'os.sched_setaffinity',admit)
            for name in ('admit.py','build.py'):
                text=files[name].decode()
                self.assertEqual(text.count(row['unit']),1)
                self.assertFalse(any(k in text for k in P['prior_units'](role)))
            key='inputs' if role=='collector' else 'bound'
            token="{name:env[name] for name in "+key+"['additional_env']}"
            self.assertEqual(files['build.py'].decode().count(token),1)
            with self.assertRaises(AssertionError):P['child'](role,files['build.py'],self.h)
            self.assertNotIn(K['unit'](role).encode(),files['build.py'])
            self.assertIn(b"_kit/'current227.py'",files['build.py'])
            self.assertIn(b"_controls['archived']",files['build.py'])
            for item in rows:
                expect=['--exact',item['name'],'--test-threads=1']+(['--ignored'] if item['ignored'] else [])
                self.assertIn(repr(expect).encode(),files['build.py'])
            plan=json.loads(files['deployment-plan.json'])
            sr=ref(Q['kit'](role)/'deployment-seal-receipt.json')
            proof=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=row['kit'],
                       plan_sha256=row['plan']['sha256'],sealer_sha256=Q['D']['SEALER'],
                       members=[dict(r,mode='0444',bytes=len(files[r['name']])) for r in plan['members']],
                       publication_authorized=False,replay_launch_authorized=False,r2_mutations=False,remote_mutations=False)
            def check():return Q['sealed_members'](role,row,dict(row,sealed=True,seal=sr),lambda r:proof if r==sr else plan)
            self.assertEqual(len(check()),36)
            proof['members'].pop()
            with self.assertRaises(AssertionError):check()

    def test_gate_render_and_contract_rejection(self):
        gate=runpy.run_path(str(HERE/'materialize_gate.py'))
        c=dict(schema=Q['KIT_SCHEMA'],private='1'*40,restored='2'*40,base='3'*40,production_admitted=False,
               preflight=Q['PREFLIGHT'],production_actor_qualification=Q['ACTOR'],publication_authorized=False,
               parent229=Q['PARENT229'],profile229=Q['PROFILE229'],preflight229=Q['PREFLIGHT229'])
        r=Q['PIN'](Q['BASE']/'contract.json',Q['sha'](Q['encode'](c)))
        env={'__file__':'/model/source_gate.py','__name__':'example'}
        exec(compile(gate['render'](r,c),env['__file__'],'exec'),env)
        self.assertEqual(env['Q']['COUNTS'],R['COUNTS'])
        self.assertEqual(env['Q']['COUNTS'],{'native':(387,336),'collector':(179,460),'fleet':(756,92)})
        self.assertEqual(env['Q']['ALIAS'],R['ALIAS'])
        self.assertEqual(env['Q']['NAME227'],R['PEER'])
        self.assertEqual(env['P']['COUNTS'],Q['P']['COUNTS'])
        self.assertEqual(env['EXPECTED_CONTRACT'],r)
        for document in (dict(c,production_admitted=True),dict(c,preflight=Q['ACTOR']),dict(c,restored='0'*40)):
            with self.assertRaises(AssertionError):
                gate['render'](Q['PIN'](Q['BASE']/'contract.json',Q['sha'](Q['encode'](document))),document)
        with self.assertRaises(AssertionError):gate['render'](dict(r,sha256='f'*64),c)

    def test_registry_requires_nonempty_genuine_test_outputs(self):
        before={k:ref('/prior/'+k) for k in ('native','roster_release')}
        old=dict(native_acceptance=before['native'],native_release=before['roster_release'],source_revision=Q['PREVIOUS'][1],
                 native_source_revision=Q['PREVIOUS'][1],compiled_input_count=380,fleet_test_execution_claimed=False,selectors=['old'])
        exact=['old']+[i['name'] for i in self.overlay['additional_joint']['native']]
        passed={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;\n' for n in exact}
        n=dict(source_revision='1'*40,source_hashes={str(i):'f'*64 for i in range(387)},
               additional_exact_tests=passed,launch=ref('/native/launch.json'))
        def check():
            return Q['registry'](old,before,n,ref(Q['kit']('native')/'accepted-build.json'),
                                 ref(Q['kit']('native')/'native-roster-release.json'),'1'*40,self.overlay)
        self.assertEqual(check()['selectors'],exact)
        for name in exact:
            original=passed[name]
            passed[name]=''
            with self.assertRaises(AssertionError):check()
            passed[name]=original


if __name__=='__main__':unittest.main()
