"""Offline E229 deployment fixtures, without writing or importing any deployed actor."""
from copy import deepcopy
from pathlib import Path
import ast
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/'prepare_verification.py'))
A,V,Q,G,S,T=(D[k] for k in ('A','V','Q','G','S','VERIFY'))
ref=A['reference']
encode=Q['encode']
digest=Q['sha']
FAIL=(AssertionError,KeyError,TypeError,ValueError)


def example():
    base,private,restored,revision=('1'*40,'2'*40,'3'*40,'4'*40)
    policy=encode(dict(schema=Q['POLICY'],private=private,published={str(i):'a'*64 for i in range(Q['PUBLISHED'])},
                       compiled_unique=Q['UNIQUE'],publication_authorized=False,admission_issued=False))
    policy_ref=ref(Q['BASE']/'source-policy.json',policy)
    contract=dict(schema=Q['KIT_SCHEMA'],preflight=Q['PREFLIGHT'],production_actor_qualification=Q['ACTOR'],
        base=base,private=private,restored=restored,parent229=Q['PARENT229'],profile229=Q['PROFILE229'],
        preflight229=Q['PREFLIGHT229'],production_admitted=False,publication_authorized=False,
        compiler_controls={'fixture':True},source_policy=policy_ref)
    c=ref(Q['BASE']/'contract.json',encode(contract))
    generated=G['render'](c,contract)
    files=D['source_files'](lambda p:generated if p.name=='source_gate.py' else p.read_bytes())
    runtime=D['D']['runtime_members'](lambda p:p.read_bytes())
    members={name:ref(S/name,raw) for name,raw in runtime.items()}
    builds={}
    scope=dict(contract=c,source_policy=policy_ref)
    for role in Q['ROLES']:
        artifact=ref(Q['kit'](role)/'output'/role,role.encode())
        source={} if role=='collector' else {V['ACTOR_SOURCE']:digest(files['verify-private.py'])}
        builds[role]=dict(artifact=artifact,source_revision=private,source_hashes=source)
        scope[role]=ref(Q['kit'](role)/'accepted-build.json',encode(builds[role]))
    roster=dict(build=scope['native'],roster=builds['native']['artifact'])
    scope['roster_release']=ref(Q['kit']('native')/'native-roster-release.json',encode(roster))
    proof=dict(contract=contract,builds=builds,release=roster)
    return dict(revision=revision,qualified=ref(D['QUALIFIED'],encode(scope)),scope=scope,gate_result=proof,
        files=files,members=members,runtime_seal=ref(S/'deployment-seal-receipt.json',b'synthetic'),
        reader=dict(path='reader',sha256='b'*64),policy=policy)


class Assets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=example()

    def test_real_preflight_and_static_sources(self):
        files=self.data['members']
        self.assertEqual(len(files),14)
        self.assertEqual(files['profile.json'],A['PROFILE'])
        self.assertEqual(files['preflight.json'],A['PREFLIGHT'])
        for k,d in json.loads((HERE/'profile-contract.json').read_text())['actor_hashes'].items():
            self.assertEqual(files[k]['sha256'],d)
        self.assertEqual(files['peer227.py']['sha256'],digest((D['PEER231']/'peer227.py').read_bytes()))
        self.assertEqual(files['peer231.py']['sha256'],digest((HERE.with_name('epoch231_99958116_after227_dec13')/'peer231.py').read_bytes()))

    def test_acyclic_release(self):
        static,extra,record=D['material'](**self.data)
        rel=json.loads(extra[D['RELEASE']])
        dispatch=json.loads(static['dispatch-scope.json'])
        verify=json.loads(static['verification-release.json'])
        self.assertEqual(set(extra),{D['RELEASE'],D['POLICY']})
        self.assertEqual(set(static),set(D['STABLE']))
        self.assertEqual(rel['native_builds'],verify['native_builds'])
        self.assertEqual(verify['producer_release'],ref(D['RELEASE'],extra[D['RELEASE']]))
        self.assertEqual(verify['actor'],ref(T/'verify-private.py',static['verify-private.py']))
        self.assertEqual(rel['source_policy'],ref(D['POLICY'],extra[D['POLICY']]))
        self.assertEqual(dispatch['roster_release'],ref(T/'verification-release.json',static['verification-release.json']))
        self.assertEqual(dispatch['verification_roster'],rel['native_builds']['roster'])
        self.assertEqual(dispatch['projectors'],V['PROJECTORS'])
        self.assertEqual(dispatch['actor_source'],V['ACTOR_SOURCE'])
        self.assertEqual(record['scope'],ref(T/'dispatch-scope.json',static['dispatch-scope.json']))
        self.assertEqual(rel['retained229_99001853_v5']['collector'],verify['collector'])
        for body in [dispatch,verify,rel,record]:
            self.assertFalse(body['publication_authorized'])
            self.assertNotIn('registration',body)

    def test_unit_declarations(self):
        files,_,record=D['material'](**self.data)
        for name in D['HANDLERS']:
            text=files[name].decode()
            lines=text.splitlines()
            for field in ('PrivateNetwork=yes','MemoryMax=1G','MemorySwapMax=0','AllowedCPUs=7','CPUAffinity=7',
                          'RuntimeMaxSec=180','NoNewPrivileges=yes','Restart=no'):
                self.assertEqual(lines.count(field),1)
            self.assertNotIn('OnSuccess=',text)
            protected,=[s.split('=',1)[1].split() for s in lines if s.startswith('ReadOnlyPaths=')]
            self.assertEqual(set(protected),{str(T/k) for k in [*D['STABLE'],'deployment-seal-receipt.json','SHA256SUMS']})
            argv,=[s.split('=',1)[1] for s in lines if s.startswith('ExecStart=')]
            action='dispatch '+record['scope']['sha256'] if name==D['DISPATCH'] else 'collect'
            self.assertEqual(argv,f'/usr/bin/python3 -IB {T}/verify-private.py {action}')


    def test_batched_git_framing(self):
        from io import BytesIO
        from unittest.mock import MagicMock,patch
        rev='1'*40
        obj='2'*40
        body=b"small source bytes\n"
        for trailer in (b'\n',b'\\n',b''):
            class Input(BytesIO):
                def close(self):
                    self.out=self.getvalue()
                    super().close()
            stream=Input()
            proc=MagicMock(stdin=stream,stdout=BytesIO(
                (obj+" blob "+str(len(body))+"\n").encode()+body+trailer))
            proc.__enter__.return_value=proc
            proc.wait.return_value=0
            with patch.object(V['subprocess'],'Popen',return_value=proc):
                check=V['verify_objects']
                args=(V['LOCAL_GIT'],rev,{'member':digest(body)})
                if trailer==b'\n':
                    check(*args)
                    self.assertEqual(stream.out,(rev+':member\n').encode())
                    proc.wait.assert_called_once_with(timeout=30)
                else:
                    with self.assertRaises(AssertionError):check(*args)

    def test_gate_and_round_trip(self):
        src=self.data['files']['source_gate.py']
        ns=dict(__file__=str(T/'source_gate.py'),__name__='fixture')
        ast.parse(src)
        exec(compile(src,ns['__file__'],'exec'),ns)
        self.assertEqual(ns['EXPECTED_CONTRACT'],self.data['scope']['contract'])
        self.assertEqual(ns['PRIVATE'],self.data['gate_result']['contract']['private'])
        self.assertEqual(ns['Q']['NAME229'],V['ACTOR_SOURCE'])

    def test_drift_rejected(self):
        for changes in [('scope','contract'),('scope','native'),('scope','source_policy'),('qualified','path'),
                        ('files','source_gate.py'),('files','verify-private.py'),('members','profile.json'),
                        ('members','preflight.json'),('gate_result','release','roster'),
                        ('gate_result','builds','fleet','source_hashes',V['ACTOR_SOURCE']),
                        ('gate_result','builds','native','source_revision'),('gate_result','contract','parent229')]:
            with self.subTest(changes=changes):
                fixture=deepcopy(self.data)
                target=fixture
                for key in changes[:-1]:target=target[key]
                target[changes[-1]]=b'foreign' if changes[0]=='files' else 'foreign'
                with self.assertRaises(FAIL):D['material'](**fixture)
        for digest_ in ['9'*63,'0'*64,'A'*64]:
            with self.assertRaises(FAIL):D['render'](digest_)


if __name__=='__main__':unittest.main()
