"""Offline E212/E266 checks. No live service or directory probes."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,json,runpy,unittest

HERE=Path(__file__).resolve().parent
ROUTES=[runpy.run_path(str(HERE/f"transition{n}.py"))['operator'] for n in (212,266)]
G=ROUTES[0]['GATE']

def reference(p):
    path=Path(p)
    before=path.lstat()
    assert path.resolve(strict=True)==path and path.is_file() and before.st_size<=16<<20
    assert before.st_uid==0 and not before.st_mode&0o222
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert path.lstat()==before
    return dict(path=str(path),sha256=digest)

def read(ref):
    assert reference(ref['path'])==ref and ref['path'].endswith('.json')
    return json.loads(Path(ref['path']).read_bytes())

H=dict(bound=read,reference=reference)
def synthetic(label):
    return hashlib.sha256(('offline-transition-test/'+label).encode()).hexdigest()

def data(t):
    a=t['A']
    old=read(t['ORIGINAL'])
    release=read(old['roster_release'])
    prior=G['previous'](read)
    args=SimpleNamespace(revision=G['PRIVATE'],published=G['RESTORED'])
    ref=G['pin'](G['BASE_DIR']/'qualified-controls.json',synthetic('controls'))
    bindings={k:G['pin'](G['BASE_DIR']/k,synthetic(k)) for k in G['KEYS']}
    bindings.update(donor_controls=G['PRIOR_REF'],collector=prior['collector'],
        drains={r:G['pin'](G['kit'](r)/'verified-drain.json',synthetic(r+'/drain')) for r in G['ROLES']})
    bindings['drains']['collector']=prior['drains']['collector']
    gate=(HERE/'source_gate.py').read_bytes()
    scope=t['make_scope'](args,dict(PRODUCER=old['producer']),old,release,ref,bindings,gate)
    builds={r:dict(artifact=G['pin'](G['kit'](r)/'output'/G['NAMES'][r],synthetic(r+'/output')),
             invocation_id=synthetic(r+'/identity')[:32],pid1_success='s=synthetic',tests_passed=True,
             publication_authorized=False,source_revision=G['PRIVATE'],
             source_hashes={a.SOURCE:t['ACTOR'],a.ORIGINAL:a.V1['verify-private.py']},
             per_depfile_source_hashes={G['LIB']:{}},
             additional_exact_tests={a.SELECTOR:'test '+a.SELECTOR+' ... ok\n1 passed; 0 failed; 0 ignored'})
             for r in ('native','fleet')}
    builds['collector']=read(prior['collector'])
    new=dict(schema="foundation-private-verification-roster-release-v1",producer_admitted=False,
             publication_authorized=False,build=scope['native'],roster=builds['native']['artifact'],
             source_revision=G['PRIVATE'])
    return old,release,scope,builds,new

class Operators(unittest.TestCase):
    def test_original_chain(self):
        for t in ROUTES:
            a=t['A']
            old,release,scope,builds,new=data(t)
            self.assertEqual(read(t['WATCHER'])['artifact'],release[t['LABEL']]['collector'])
            self.assertEqual(read(t['REGISTRATION'])['private_verification_installed'],
                             a.ref(a.STATE/a.WATCH_LEAF,a.V1[a.WATCH_LEAF]))
            self.assertEqual(len(read(scope['worker_collector'])['source_hashes']),t['COLLECTOR_INPUTS'])
            self.assertEqual(scope['worker_collector']==scope['collector'],a.EPOCH==266)
            self.assertEqual(t['PREVIOUS_REF']['sha256'],a.PRIOR[a.PRIOR_RECEIPT])
            self.assertEqual(read(t['PREVIOUS_REF'])['scope'],reference(t['PREVIOUS']/t['SCOPE']))
            self.assertEqual(scope['worker_scope'],read(a.ref(t['OLD']/'installation.json',a.V1['installation.json']))['scope'])
            t['validate_scope'](scope,builds,new,old)
            for key in ('private','published','restored','worker_collector','qualified','source_gate',
                        'verifier_cpus','previous_dispatch','actor','guarded_replay_profile','watcher','reader'):
                with self.subTest(epoch=a.EPOCH,key=key),self.assertRaises((AssertionError,KeyError)):
                    t['validate_scope'](dict(scope,**{key:G['PRIOR_REF']}),builds,new,old)

    def test_dispatch_only(self):
        for t in ROUTES:
            a=t['A']
            _,_,scope,_,_=data(t)
            service=(a.PREVIOUS/a.DISPATCH).read_bytes()
            code=(HERE/t['ACTOR_NAME']).read_bytes()
            gate=(HERE/'source_gate.py').read_bytes()
            stage=Path('/metadata-only')
            rows,plan=t['deployment'](stage,scope,code,gate,service)
            self.assertEqual(len(rows),6)
            self.assertEqual([k for k in rows if k.endswith('.service')],[a.DISPATCH])
            target=rows[a.DISPATCH][0]
            change=service.replace(str(a.PREVIOUS).encode(),str(a.NEW).encode()).replace(
                a.PRIOR[t['SCOPE']].encode(),t['sha'](rows[t['SCOPE']][0]).encode())
            self.assertEqual(target,change)
            self.assertIn(('AllowedCPUs='+t['ADMIN']+'\n').encode(),target)
            self.assertIn(b'MemoryMax=1G\nMemorySwapMax=0',target)
            self.assertEqual(plan['destination'],str(a.NEW))
            self.assertEqual(a.PRIOR[t['SCOPE']],reference(a.PREVIOUS/t['SCOPE'])['sha256'])
            for bad in (service+b'\n',service.replace(b'TasksMax=64',b'TasksMax=65'),
                        service.replace(b'MemoryMax=1G',b'MemoryMax=2G')):
                with self.assertRaises(AssertionError):t['deployment'](stage,scope,code,gate,bad)

    def test_switch_identity(self):
        for t in ROUTES:
            a=t['A']
            prior=dict(target=str(a.PREVIOUS/a.DISPATCH),device=23,inode=101)
            new=dict(target=str(a.NEW/a.DISPATCH),device=23,inode=102)
            record=dict(previous_link=prior,replacement_link=new)
            self.assertEqual(t['switch_layout'](record,prior,new),'pending')
            self.assertEqual(t['switch_layout'](record,new,prior),'exchanged')
            for bad in (dict(prior,inode=102),dict(prior,device=24),dict(prior,target=str(a.PREVIOUS/a.COLLECTION))):
                with self.assertRaises(AssertionError):t['switch_layout'](record,new,bad)

    def test_previous_permissions_266(self):
        t=ROUTES[1]
        t['preceding'](H,False)
        r=read(t['REGISTRATION'])
        self.assertEqual(t['checked_original'](t['RUNTIME']/'runner-plan.json',t['RUNNER']),r['runner_plan'])
        self.assertEqual(reference(t['RUNTIME']/'startup-release.json')['sha256'],t['STARTUP'])
        for key in ('admission','guard_plan','guard_release_fit'):
            self.assertEqual(t['checked_original'](Path(r[key]['path']),r[key]['sha256']),r[key])

    def test_pair_sources(self):
        review=runpy.run_path(str(HERE/'review_ready.py'))
        report={};actual={}
        for t in ROUTES:
            a=t['A']
            old,release,scope,_,_=data(t)
            controls={k:scope[k] for k in G['KEYS']}
            actual[a.EPOCH]=G['pin'](a.NEW/'verified-installation.json',synthetic(str(a.EPOCH)))
            refs=dict(verified_installation=actual[a.EPOCH],watcher=t['WATCHER'],registration=t['REGISTRATION'],
                worker_scope=t['ORIGINAL'],prior_installation=t['PREVIOUS_REF'],worker_collector=scope['worker_collector'],
                qualified_controls=scope['qualified'])
            report[a.EPOCH]=dict(schema=t['SCHEMA']+'-report-v1',installed_only=True,publication_authorized=False,
                controls=controls,additive_references=refs,managers={a.COLLECTION:{},a.DISPATCH:{}})
        self.assertEqual(review['pair'](controls,actual,report),scope['qualified'])
        for wrong in (dict(controls,native=controls['fleet']),dict(controls,collector=controls['helper'])):
            with self.assertRaises(AssertionError):review['pair'](wrong,actual,report)
        with self.assertRaises(AssertionError):review['pair'](controls,{212:actual[266],266:actual[212]},report)
        with self.assertRaises(AssertionError):review['pair'](controls,actual,{266:report[266]})

    def test_historical_evidence_212(self):
        t=ROUTES[0]
        intent=t['preceding'](H,False)
        self.assertEqual(intent['scope'],reference(t['PREVIOUS']/t['SCOPE']))
        self.assertEqual(intent['worker_scope'],t['ORIGINAL'])
        self.assertEqual(intent['retained_link'],str(t['OLD_GATE']['BACKUP']))
        actual=read(t['PREVIOUS_REF'])
        previous=read(actual['prepared'])
        self.assertEqual(len(previous['protected']),16)
        self.assertEqual( read(t['REGISTRATION'])['runner_plan'],
                          t['checked_original'](t['RUNTIME']/'runner-plan.json',t['RUNNER']))
        def foreign(ref):
            if ref==t['PREVIOUS_REF']:return dict(actual,switched=False)
            return read(ref)
        with self.assertRaises(AssertionError):t['preceding'](dict(H,bound=foreign),False)

    def test_compiler_reference_lineage(self):
        for t in ROUTES:
            old,release,scope,builds,new=data(t)
            refs=t['compiler_drains'](H,scope)
            self.assertEqual(len(refs),18)
            self.assertEqual(len(set(r['sha256'] for r,_ in refs)),18)
            self.assertIn(scope['worker_collector'],[r for r,_ in refs[3:]])
            self.assertEqual([x for x,_ in refs[:3]],[scope[k] for k in G['ROLES']])
            with self.assertRaises(AssertionError):
                t['compiler_drains'](H,dict(scope,worker_collector=scope['fleet']))
            with self.assertRaises(AssertionError):
                t['compiler_drains'](H,dict(scope,native=scope['helper']))

if __name__=='__main__':unittest.main()
