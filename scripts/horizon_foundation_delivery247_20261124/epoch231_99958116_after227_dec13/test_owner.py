"""Exercise the additive owner and both installers with synthetic bindings only."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import stat
import unittest
from unittest.mock import patch
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
OWNER=HERE.with_name('epoch227_98265248_after256_owner_v1')
BASE=HERE.with_name('epoch227_98265248_production_v7_after266')
PROD=HERE.with_name('epoch231_99958116_production_dec13')
V5=HERE.with_name('epoch229_99001853_postincident_enrollment_v5')
RUNTIME=HERE.with_name('epoch231_99958116_enrollment_dec13')
STAGE=runpy.run_path(str(V5/'prepare_contract.py'))
C,J=STAGE['C'],STAGE['R']
P=C['PROJECT']
SHA=lambda data:sha256(data).hexdigest()
ACTIVE='3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e'
PRIOR='8764662b89645f9f9ad351f1d08e83cdc380b398a8c9cd782e6082ebf3350aff'


def namespace(text):
    expr,=[s.value for s in ast.parse(text).body if isinstance(s,ast.Assign)
           and any(isinstance(t,ast.Name) and t.id=='PROJECTORS' for t in s.targets)]
    return ast.literal_eval(expr)


def fixtures():
    """Model sealed control bytes, Git views and identity captures without a service."""
    source={name:(OWNER/name).read_bytes() for name in P['FILES']}
    state,op,tools=P['STATE'],P['OPERATOR'],P['TOOLS']
    files={op/n:v for n,v in source.items()}
    files.update({tools/n:(BASE/n).read_bytes() for n in ('source_proof.py','launch.py','account_controller.py')})
    docs={}
    def ref(path,digest=None):
        return dict(path=str(path),sha256=digest or SHA(files[path] if path in files else str(path).encode()))
    def put(path,doc,digest=None):
        docs[str(path)]=doc
        return ref(path,digest)
    def bound(r):return docs[r['path']]
    def meta(path):
        return SimpleNamespace(st_mode=stat.S_IFREG|0o444,st_nlink=1,st_uid=0,
            st_size=len(files[path]),st_dev=1,st_ino=list(files).index(path)+1,st_ctime_ns=2)
    def git(command,arg):
        if command=='rev-parse':
            assert arg=='origin/account-updates'
            return b'f'*40
        prefix='f'*40+':'+P['PACKAGE']
        assert command=='show' and arg.startswith(prefix)
        return source[arg.removeprefix(prefix)]
    members=[dict(name=n,bytes=len(v),mode='0444',sha256=SHA(v)) for n,v in source.items()]
    receipt=dict(destination=str(op),schema='jetstreamer-sealed-deployment-receipt-v1',members=members,
                 publication_authorized=False,replay_launch_authorized=False,remote_mutations=False,
                 r2_mutations=False,sealer_sha256=P['SEALER_DIGEST'])
    seal=op/'deployment-seal-receipt.json'
    files[seal]=json.dumps(receipt,sort_keys=True).encode()
    files[op/'SHA256SUMS']=''.join(ref(op/n)['sha256']+'  '+n+'\n'
        for n in sorted([*source,seal.name])).encode()
    props=dict(operator=ref(op/'launch.py'),projector=ref(op/'account_controller.py'),
               operator_seal=put(seal,receipt))
    native=P['BASE']/'example-native'
    revision='a'*40
    root=P['ROOT']
    hashes={root+suffix:'b'*64 for suffix in ('.rs','/checkpoint227.rs','/checkpoint227/retained98265248_v7.rs')}
    tests={P['ROLE']:'test '+P['ROLE']+' ... ok'}
    image=ref(native/'roster')
    build=put(native/'accepted-build.json',dict(tests_passed=True,pid1_success=True,source_revision=revision,
        artifact=image,additional_exact_tests=tests,source_hashes=hashes,invocation_id='7'*32,publication_authorized=False))
    release=put(native/'native-roster-release.json',dict(source_revision=revision,build=build,roster=image))
    plan=dict(schema=P['SCHEMA']+'-first-launch-plan-v7',launcher=ref(tools/'launch.py'),native_release=release,
        source_gate=ref(tools/'source_proof.py'),projector=ref(tools/'account_controller.py'),source_revision=revision,
        accepted_controls=dict(native=build),roster=image,control_drains=dict(native=dict(invocation_id='7'*32)),
        source_overlay=dict(paths={p:dict(compiled_sha256=h) for p,h in hashes.items()}),
        profile=ref(state/'profile.json'),runtime_seconds=64800,publication_authorized=False)
    plan_ref=put(tools/'launch-plan.json',plan,P['PLAN_DIGEST'])
    owner=dict(InvocationID='d'*32,ActiveState='active',MainPID='403',ControlGroup='/system.slice/'+P['CONTROLLER'],
               AllowedCPUs='45',MemoryMax=str(512<<20),MemorySwapMax='0')
    control=dict(unit=P['CONTROLLER'],owner=owner,process_start_ticks=943,plan=plan_ref,publication_authorized=False,**props)
    launch=dict(unit=P['PRODUCER'],schema=P['SCHEMA']+'-launch-v7',profile=plan['profile'],publication_authorized=False,
        launch_plan=plan_ref,controller_launch=put(state/'controller-launch.json',control),invocation_id='a'*32,
        main_pid=404,process_start_ticks=948)
    booking=put(P['BASE']/'booking.json',dict(guard_memory_allowance=17))
    census=dict(active_diagnostic_227_registration=put(state/'launch.json',launch),
        capacity=dict(delivery_booking=booking,checkpoint_227_controller_memory_bytes=512<<20),
        owners={P['PRODUCER']:dict(process_start_ticks=948,systemd=dict(InvocationID='a'*32,MainPID='404',
                AllowedCPUs='38-41',MemoryMax=str(208<<30)))},
        checkpoint_227_controllers=[dict(owner,Id=P['CONTROLLER'],Job='')])
    def gate(path):
        assert path==str(tools/'source_proof.py')
        return dict(controls=lambda x,b,r:bound(x),git=git)
    def config():
        with patch.object(Path,'lstat',meta),patch.object(Path,'stat',meta),patch.object(Path,'resolve',lambda p,**k:p), \
             patch.object(Path,'read_bytes',lambda p:files[p]),patch.object(Path,'read_text',lambda p:files[p].decode()), \
             patch.object(runpy,'run_path',gate):
            return P['config'](census,bound,'c'*32)
    return config,control,plan,census,files


class Owner(unittest.TestCase):
    def test_joint_verifier_inputs(self):
        raw=(RUNTIME/'verify_private.py').read_text()
        self.assertEqual(SHA(raw.encode()),J['ORIGINAL'])
        self.assertEqual(namespace(raw)['account_controller.py'],PRIOR)
        expected=dict(namespace(raw),**{'account_controller.py':ACTIVE})
        active=J['actor'](raw)
        self.assertEqual(namespace(active),expected)
        self.assertEqual(namespace((V5/'verify_private.py').read_text()),expected)
        self.assertEqual(SHA(active.encode()),runpy.run_path(str(PROD/'operator.py'))['JOINT_ACTOR_SHA'])
        with self.assertRaises(AssertionError):J['actor'](raw.replace(PRIOR,ACTIVE))

    def test_compiler_and_installation_paths(self):
        helpers=STAGE['helpers']()
        self.assertEqual(Path(P['__file__']),OWNER/'account_controller.py')
        self.assertEqual(SHA(helpers['account_controller_227.py']),ACTIVE)
        for item in ('current227.py','pricing227.py','fit227.py'):
            self.assertIn(ACTIVE.encode(),helpers[item])
        installer=runpy.run_path(str(PROD/'prepare_verification.py'))
        self.assertEqual(HERE.parents[2]/installer['PROJECTOR_PACKAGE'],OWNER)
        self.assertEqual(HERE.parents[2]/installer['LEGACY_PROJECTORS'],HERE.with_name(C['ROUTE']))
        second=runpy.run_path(str(V5/'prepare_verification.py'))
        fetch=lambda p:b'fixture' if p.name=='source_gate.py' else p.read_bytes()
        assets=second['source_files'](fetch)
        self.assertEqual(assets['account_controller.py'],helpers['account_controller_227.py'])
        for n in ('account_controller_previous.py','account_controller_v1.py'):
            self.assertEqual(assets[n],helpers[n])
            self.assertEqual(assets[n],(OWNER/n).read_bytes())
        with self.assertRaises(AssertionError):
            second['source_files'](lambda p:(BASE/p.name).read_bytes() if p.name=='account_controller.py' else fetch(p))

    def test_current_argv_and_immutable_plan(self):
        config,ctl,plan,census,_=fixtures()
        c=config()
        self.assertEqual(c['launcher'],plan['launcher'])
        self.assertNotEqual(c['launcher'],ctl['operator'])
        self.assertEqual(c['argv'],['/usr/bin/python3','-IB',ctl['operator']['path'],'run',P['PLAN_DIGEST']])
        before=deepcopy(census)
        i=dict(process_start_ticks=943,end_start_ticks=943,cpus=[45],uids=['0']*4,owner=ctl['owner'],
            argv=c['argv'],boot_id=c['boot_id'],interpreter=c['interpreter'],invocations=['d'*32],
            cgroup='0::/system.slice/'+P['CONTROLLER']+'\n')
        result=P['project'](census,c,i)
        self.assertEqual(result['capacity'],before['capacity'])
        self.assertEqual(result['owners'].keys(),before['owners'].keys()|{P['CONTROLLER']})
        self.assertEqual(census,before)
        for bad in (dict(i,argv=[*c['argv'][:2],c['launcher']['path'],*c['argv'][3:]]),dict(i,end_start_ticks=948)):
            with self.assertRaises(AssertionError):P['project'](census,c,bad)

    def test_reloaded_start_metadata_preserves_original_live_identity(self):
        config,ctl,_,census,_=fixtures()
        c=config()
        supervisor,=census['checkpoint_227_controllers']
        supervisor['ExecStart']=('{ path=/usr/bin/python3 ; argv[]='+' '.join(c['argv'])+
            ' ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }')
        identity=dict(process_start_ticks=943,end_start_ticks=943,cpus=[45],uids=['0']*4,owner=ctl['owner'],
            argv=c['argv'],boot_id=c['boot_id'],interpreter=c['interpreter'],invocations=['d'*32],
            cgroup='0::/system.slice/'+P['CONTROLLER']+'\n')
        before=deepcopy(census)
        out=P['project'](census,c,identity)
        self.assertEqual(out['owners'][P['CONTROLLER']]['systemd'],supervisor)
        self.assertEqual(out['capacity'],before['capacity'])
        self.assertEqual(census,before)
        for field,bad in [('MainPID','0'),('InvocationID','e'*32),('AllowedCPUs','46')]:
            altered=deepcopy(census)
            altered['checkpoint_227_controllers'][0][field]=bad
            with self.subTest(field=field),self.assertRaises(AssertionError):
                P['project'](altered,c,identity)
        for change in (dict(end_start_ticks=0),dict(argv=['/usr/bin/python3','-IB','/old.py']),
                       dict(invocations=['e'*32]),dict(cgroup='0::/other')):
            with self.subTest(change=change),self.assertRaises(AssertionError):
                P['project'](census,c,dict(identity,**change))

    def test_reject_different_projector_or_operator(self):
        for name in ('projector','operator','operator_seal'):
            config,ctl,*_=fixtures()
            ctl[name]=dict(ctl[name],sha256='1'*64)
            with self.subTest(name=name),self.assertRaises(AssertionError):config()
        for name in (*P['FILES'],'SHA256SUMS'):
            config,_,_,_,files=fixtures()
            files[P['OPERATOR']/name]+=b'changed'
            with self.subTest(name=name),self.assertRaises(AssertionError):config()


if __name__=='__main__':
    unittest.main()
