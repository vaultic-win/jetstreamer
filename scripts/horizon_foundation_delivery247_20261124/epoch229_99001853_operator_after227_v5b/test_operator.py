"""Offline E229 V5b operator tests. No service, compiler, probe, payload, or network."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
B=runpy.run_path(str(HERE/'binding.py'))
A=runpy.run_path(str(HERE/'startup.py'))
X=runpy.run_path(str(HERE/'placement.py'))
SCOPE=json.loads((HERE/'scope.json').read_bytes())
ORIGINALS={n:(R['ORIGINAL']/n).read_bytes() for n in R['PINS']}
REFERENCE=lambda path:dict(path=str(path),sha256='1'*64)

def functions(raw):
    return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}

def controls():
    q=dict(scope_bindings={},private='a'*40,restored='b'*40,publication_authorized=False)
    x=q['scope_bindings'];x['drains']={}
    contract=dict(private=q['private'],restored=q['restored'],roles={},compiler_controls={'real-required':'fixture'},publication_authorized=False)
    for role in ('native','collector','fleet'):
        root=A['BASE']/(B['PREFIX']+role)
        x[role]=REFERENCE(root/'accepted-build.json');x['drains'][role]=REFERENCE(root/'verified-drain.json')
        contract['roles'][role]=dict(kit=str(root))
    x['contract']=REFERENCE(B['AUDIT']/'contract.json')
    x['source_policy']=contract['source_policy']=REFERENCE(B['AUDIT']/'source-policy.json')
    x['roster_release']=REFERENCE(A['BASE']/(B['PREFIX']+'native')/'native-roster-release.json')
    release=dict(qualified_controls=REFERENCE(B['QUALIFIED']),contract=x['contract'],compiler_controls=contract['compiler_controls'],
                 source_revision=q['private'],native_builds={p:x[r] for p,r in [('roster','native'),('collector','collector'),('fleet','fleet')]},
                 native_release=x['roster_release'],roster=REFERENCE(A['BASE']/(B['PREFIX']+'native')/'output/horizon-native262-foundation-roster'),
                 source_policy=REFERENCE(A['STATE']/'control-source-policy.json'),publication_authorized=False)
    return release,q,contract

def proof():
    members={n:dict(path=str(B['OPERATOR']/n),sha256=hashlib.sha256((HERE/n).read_bytes()).hexdigest()) for n in B['MEMBERS']}
    return dict(members=members,operator_scope=members['scope.json'],operator_seal=REFERENCE(B['OPERATOR']/'deployment-seal-receipt.json'),
                runtime_members={n:dict(path=str(B['STATE']/n),sha256=r['sha256']) for n,r in SCOPE['runtime_members'].items()},
                runtime_seal=SCOPE['runtime_seal'],scope=SCOPE)


def material_fixture():
    # Execute only the two pure function definitions, never the preparer's imports/main.
    V=runpy.run_path(str(R['ORIGINAL']/'verify_private.py'))
    encode=A['encoded'];ref=A['reference'];digest=lambda b:hashlib.sha256(b).hexdigest()
    def exact(value,width=64):
        assert __import__('re').fullmatch('[a-f0-9]{'+str(width)+'}',value) and int(value,16)
        return value
    Q=dict(encode=encode,NAME229=V['ACTOR_SOURCE'],UNIQUE=947,PUBLISHED=1070,
           POLICY='foundation-229-99001853-after231-source-policy-v5')
    dispatch,collect=A['DISPATCH'],A['COLLECT']
    stable=('verify-private.py','verification-release.json','dispatch-scope.json','source_gate.py','source_cache.py',*V['PROJECTORS'],dispatch,collect)
    state=A['STATE'];verify=A['VERIFY'];gate=b'fixture-only gate; no executable claim\n'
    ns=dict(A=A,V=V,Q=Q,C=dict(exact=exact,BOOT='fixture-boot'),X=X,
            G=dict(render=lambda r,c:gate),SHA=digest,VERIFY=verify,DISPATCH=dispatch,COLLECT=collect,
            HANDLERS=(dispatch,collect),STABLE=stable,QUALIFIED=B['QUALIFIED'],REPLACEMENT_AUDIT=B['AUDIT'],
            S=state,RELEASE=state/'release.json',POLICY=state/'control-source-policy.json',
            PREPARED='foundation-epoch229-99001853-postincident-prepared-verification-v5',json=json,
            operator_authority=B['authority'])
    body=[x for x in ast.parse((HERE/'prepare_verification.py').read_bytes()).body
          if isinstance(x,ast.FunctionDef) and x.name in ('render','material')]
    exec(compile(ast.Module(body=body,type_ignores=[]),'<pure-verification-material>','exec'),ns)
    policy=encode(dict(schema=Q['POLICY'],private='2'*40,published={str(i):'a'*64 for i in range(1070)},compiled_unique=947))
    contract=dict(private='2'*40,restored='3'*40,compiler_controls={'fixture':True},
                  profile229=A['PROFILE'],preflight229=A['PREFLIGHT'],parent229=A['PARENT'],
                  source_policy=ref(B['AUDIT']/'source-policy.json',policy))
    scope=dict(contract=ref(B['AUDIT']/'contract.json',encode(contract)),source_policy=contract['source_policy'])
    files={'verify-private.py':(R['ORIGINAL']/'verify_private.py').read_bytes(),'source_gate.py':gate,
           'source_cache.py':b'fixture cache\n'}
    for name in V['PROJECTORS']:
        directory='epoch227_98265248_after256_owner_v1' if name=='account_controller.py' else 'epoch227_98265248_after256_peers_v1'
        files[name]=(R['ORIGINAL'].with_name(directory)/name).read_bytes()
    members=proof()['runtime_members'];builds={}
    for role in ('native','collector','fleet'):
        source={} if role=='collector' else {V['ACTOR_SOURCE']:digest(files['verify-private.py'])}
        builds[role]=dict(artifact=REFERENCE(A['BASE']/(B['PREFIX']+role)/'output'/role),source_revision='2'*40,source_hashes=source)
        scope[role]=REFERENCE(A['BASE']/(B['PREFIX']+role)/'accepted-build.json')
    scope['roster_release']=REFERENCE(A['BASE']/(B['PREFIX']+'native')/'native-roster-release.json')
    gate_result=dict(contract=contract,builds=builds,release=dict(roster=builds['native']['artifact'],build=scope['native']))
    args=dict(revision='4'*40,qualified=REFERENCE(B['QUALIFIED']),scope=scope,gate_result=gate_result,files=files,
              members=members,runtime_seal=SCOPE['runtime_seal'],reader=REFERENCE('/offline/reader'),policy=policy,selected_operator=proof())
    return ns,args

class Operator(unittest.TestCase):
    def test_exact_inverse_and_runtime_main_preserved(self):
        self.assertIn(b'QUALIFIED=Q["ENTRY"]/"qualified-controls.json"',ORIGINALS['prepare_verification.py'])
        self.assertEqual(R['PINS']['prepare_verification.py'],'7187adcc94c99cded2a7d75571758993e3f7acfacdc4e9ac032f9f84261c6e10')
        output=R['render'](ORIGINALS)
        self.assertEqual(output,{n:(HERE/n).read_bytes() for n in output})
        old,new=functions(ORIGINALS['launch.py']),functions(output['startup.py'])
        self.assertEqual({k:v for k,v in old.items() if k!='standing'},
                         {k:new[k] for k in old if k!='standing'})
        old,new=functions(ORIGINALS['strict_prefix.py']),functions(output['strict_prefix.py'])
        self.assertEqual({k:v for k,v in old.items() if k!='preconditions'},
                         {k:new[k] for k in old if k!='preconditions'})
        self.assertEqual(functions(ORIGINALS['placement.py']),functions(output['placement.py']))
        self.assertIn('Path(__file__)==OPERATOR/"startup.py"',output['startup.py'].decode())
        self.assertNotIn('__file__=',output['startup.py'].decode())
        for name in ORIGINALS:
            bad=dict(ORIGINALS);bad[name]+=b'\n'
            with self.subTest(name=name),self.assertRaises(AssertionError):R['render'](bad)

    def test_actual_original_fourteen_small_members_unchanged(self):
        # Root explicitly authorized these fourteen sealed source/JSON members and seal.
        original=json.loads(B['checked'](SCOPE['runtime_seal']))
        members=B['seal_fields'](original,B['STATE'],SCOPE['runtime_members'])
        self.assertEqual(len(members),14)
        for row in original['members']:
            self.assertEqual(SCOPE['runtime_members'][row['name']],dict(sha256=row['sha256'],bytes=row['bytes']))
            self.assertEqual(len(B['checked'](members[row['name']],0o444)),row['bytes'])
        self.assertEqual(hashlib.sha256((HERE/'scope.json').read_bytes()).hexdigest(),B['SCOPE_SHA'])

    def test_explicit_kit_and_public_entry(self):
        release,q,c=controls()
        self.assertTrue(B['release_fields'](release,q,c))
        self.assertEqual(X['CURRENT'],A['BASE']/(B['PREFIX']+'native'))
        self.assertEqual(X['QUALIFIED'],B['QUALIFIED'])
        for role in ('native','collector','fleet'):
            bad=copy.deepcopy((release,q,c));bad[1]['scope_bindings'][role]['path']=bad[1]['scope_bindings'][role]['path'].replace('-v5b-','-v5-')
            with self.subTest(role=role),self.assertRaises(AssertionError):B['release_fields'](*bad)
        for idx,key,value in [(0,'qualified_controls',REFERENCE(B['AUDIT']/'qualified-controls.json')),
                              (0,'contract',REFERENCE(B['QUALIFIED'].parent/'contract.json')),
                              (2,'source_policy',REFERENCE(B['QUALIFIED'].parent/'source-policy.json'))]:
            bad=copy.deepcopy((release,q,c));bad[idx][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):B['release_fields'](*bad)

    def test_operator_authority_is_separate_and_self_hashed(self):
        p=proof();a=B['authority'](p,'a'*40)
        self.assertEqual(a['launcher'],p['members']['startup.py'])
        self.assertEqual(a['retained_launcher'],p['runtime_members']['launch.py'])
        self.assertNotEqual(a['launcher'],a['retained_launcher'])
        digest=a.pop('proof_sha256')
        self.assertEqual(digest,hashlib.sha256((json.dumps(a,sort_keys=True,indent=2)+'\n').encode()).hexdigest())
        for flag in ['runtime_changed','compiled_actors_changed','admission_issued','publication_authorized']:
            self.assertIs(a[flag],False)
        bad=copy.deepcopy(p);bad['operator_scope']['sha256']='0'*64
        with self.assertRaises(AssertionError):B['authority'](bad,'a'*40)

    def test_actual_release_must_bind_true_operator(self):
        from types import FunctionType
        release,q,c=controls();p=proof()
        release.update(operator_revision='a'*40,runtime_seal=p['runtime_seal'],startup_operator=B['authority'](p,'a'*40),
                       retained229_99001853_v5={key:p['runtime_members'][name] for key,name in [('launcher','launch.py'),('actor','actor.py'),('profile','profile.json'),('preflight','preflight.json')]})
        documents={release['qualified_controls']['path']:q,release['contract']['path']:c}
        function=B['validate_release']
        invoke=FunctionType(function.__code__,dict(function.__globals__,checked=lambda r:json.dumps(documents[r['path']]).encode()))
        self.assertTrue(invoke(release,p))
        for key,value in [('launcher',p['runtime_members']['launch.py']),('operator_seal',{}),('proof_sha256','0'*64)]:
            bad=copy.deepcopy(release);bad['startup_operator'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):invoke(bad,p)

    def test_separate_seal_cannot_replace_runtime(self):
        selected={n:(HERE/n).read_bytes() for n in B['MEMBERS']}
        plan=R['plan'](HERE,selected)
        self.assertEqual(plan['destination'],str(B['OPERATOR']))
        self.assertEqual({r['name'] for r in plan['members']},B['MEMBERS'])
        self.assertNotEqual(plan['destination'],str(B['STATE']))
        self.assertTrue(all(r['mode']==0o444 for r in plan['members']))

    def test_release_operator_authority_and_hashes_are_acyclic(self):
        ns,args=material_fixture()
        static,extra,record=ns['material'](**args)
        release=json.loads(extra[ns['RELEASE']]);verify=json.loads(static['verification-release.json'])
        dispatch=json.loads(static['dispatch-scope.json'])
        self.assertEqual(release['startup_operator'],B['authority'](args['selected_operator'],args['revision']))
        self.assertEqual(record['startup_operator'],release['startup_operator'])
        self.assertEqual(verify['producer_release'],A['reference'](ns['RELEASE'],extra[ns['RELEASE']]))
        self.assertEqual(dispatch['roster_release'],A['reference'](ns['VERIFY']/'verification-release.json',static['verification-release.json']))
        self.assertEqual(record['scope'],A['reference'](ns['VERIFY']/'dispatch-scope.json',static['dispatch-scope.json']))
        self.assertEqual(release['retained229_99001853_v5']['launcher'],args['members']['launch.py'])
        self.assertNotEqual(release['startup_operator']['launcher'],args['members']['launch.py'])
        self.assertIn(record['scope']['sha256'],static[ns['DISPATCH']].decode())
        self.assertEqual(set(static),set(ns['STABLE']))
        self.assertTrue(all(v['publication_authorized'] is False for v in (release,verify,dispatch,record)))

    def test_material_rejects_relabelled_audit_and_operator(self):
        ns,args=material_fixture()
        for path,value in [(('scope','contract','path'),str(B['QUALIFIED'].parent/'contract.json')),
                           (('qualified','path'),str(B['AUDIT']/'qualified-controls.json')),
                           (('selected_operator','operator_scope','sha256'),'0'*64),
                           (('members','profile.json','sha256'),'0'*64)]:
            bad=copy.deepcopy(args);item=bad
            for key in path[:-1]:item=item[key]
            item[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):ns['material'](**bad)

    def test_preparer_has_explicit_entry_audit_and_operator_proof(self):
        raw=(HERE/'prepare_verification.py').read_text()
        self.assertIn('QUALIFIED==Q["ENTRY"]/"qualified-controls.json"',raw)
        self.assertIn('ref(REPLACEMENT_AUDIT/"contract.json"',raw)
        self.assertIn('ref(REPLACEMENT_AUDIT/"source-policy.json"',raw)
        self.assertIn('members=={n:A["reference"](S/n,raw) for n,raw in D["runtime_members"](get).items()',raw)
        self.assertIn('released["startup_operator"]=operator_authority(selected_operator,revision)',raw)
        self.assertLess(raw.index('released["startup_operator"]='),raw.index('payload=encoded(released)'))
        self.assertIn('assert SHA(get(OPERATOR_SOURCE/member))==reference["sha256"]',raw)
        self.assertIn('cli.add_argument("--operator-seal-sha",required=True)',raw)


def retained_fit_suite():
    # Reuse the eight unchanged pure tests against the additive placement module.
    # Exclude the separately gated real-metadata peer test; no live code is called.
    raw=(R['ORIGINAL']/'test_placement.py').read_text();tree=ast.parse(raw)
    wanted=[]
    for n in tree.body:
        if isinstance(n,ast.FunctionDef) and n.name=='price_example':wanted.append(n)
        if isinstance(n,ast.ClassDef) and n.name=='Fit':
            n.body=[m for m in n.body if not isinstance(m,ast.FunctionDef) or m.name!='test_claim_and_watcher']
            wanted.append(n)
    ns=dict(__name__='retained_fit',deepcopy=copy.deepcopy,json=json,os=__import__('os'),Path=Path,unittest=unittest,
            A=A,B=X,PROFILE=json.loads((R['ORIGINAL']/'profile-contract.json').read_bytes()),
            RAM=X['RAM'],DISK=X['DISK'],CTRL=X['CTRL'],FAIL=(AssertionError,ValueError,KeyError,TypeError))
    exec(compile(ast.Module(body=wanted,type_ignores=[]),'<retained-pure-placement-tests>','exec'),ns)
    return unittest.defaultTestLoader.loadTestsFromTestCase(ns['Fit'])

if __name__=='__main__':
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Operator),retained_fit_suite()])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
