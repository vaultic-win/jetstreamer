"""Small control receipts and in-memory mutations only. No payload, service or binary."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
E=runpy.run_path(str(HERE/'evidence.py'))
L,A,C,H,I,KIT,PHASE,UNIT,GUARD=(E[k] for k in ('L','A','C','H','I','KIT','PHASE','UNIT','GUARD'))
OLD=ROOT/C['PACKAGE'].with_name('epoch229_99001853_retained')/'prepared/profile.json'
PROFILE=json.loads(OLD.read_bytes())
REJECT=(AssertionError,TypeError,ValueError,KeyError,IndexError)


def metadata(ref):
    p=Path(ref['path'])
    assert p.suffix=='.json' and p.stat().st_size<=12<<20
    return I['read'](ref,limit=12<<20)


class Simulation:
    """Never writes files. Counterfactual data is not an admission or proof."""
    def __init__(self):
        self.data={}

    def put(self,path,data):
        raw=(json.dumps(data,sort_keys=True,indent=2)+'\n').encode()
        self.data[str(path)]=deepcopy(data)
        return C['at'](path,sha256(raw).hexdigest())

    def read(self,ref):
        if ref['path'] in self.data:
            return deepcopy(self.data[ref['path']])
        return metadata(ref)

    def example(self):
        old,r4,_=A['previous'](metadata)
        fit=metadata(old['fit'])
        p=fit['pair']
        p['peer_states']={e:dict(phase='replay',registration=p['active'+e]['registration'],
            watcher=p['active'+e]['watcher'],publication_authorized=False) for e in ('212','266')}
        fix=fit['fit']
        fix.update(cpus=list(range(8)),siblings=list(range(64,72)),ram_bytes=C['RAM'],persistent_bytes=C['DISK'])
        hashes={k:sha256(v.read_bytes()).hexdigest() for k,v in A['source_set'](ROOT).items()}
        assets={k:hashes[k] for k in C['ACTOR_FILES']}
        r=dict(r4,schema='foundation-229-parent-rehearsal-request-v5',prior=C['V4_DRAIN'],
               operator_hashes=hashes,profile=C['layout'](PROFILE),policy=C['policy'](),
               bridge=dict(r4['bridge'],rejection_files=A['REJECTION_FILES'],rejection=C['rejection']()))
        request=self.put(KIT/'request.json',r)
        fit.update(policy=C['policy'](),recorded_ns=1,request=request)
        f=self.put(KIT/'fit.json',fit)
        seal=dict(metadata(old['seal']),destination=str(KIT),members=[
              dict(name=k,sha256=v,mode='0444',bytes=1) for k,v in (hashes|{'request.json':request['sha256']}).items()])
        seal_ref=self.put(KIT/'deployment-seal-receipt.json',seal)
        src=metadata(old['scope'])
        ident={k:src[k] for k in ('host_identity','placeholder','trace_identity','directories')}
        host=src['host_mount_namespace']
        network=dict(device=4,inode=1)
        self.args=(PROFILE,assets,H['BOOT'],host,network,src['floor'],f,ident,self.put,self.read,2)
        s,scope=L['assemble'](PHASE,*self.args)
        ready=metadata(old['ready'])
        m=dict(old['owner'],Id=UNIT,AllowedCPUs='0-5',ControlGroup='/system.slice/'+UNIT,
               MemoryMax=str(192<<30),KillMode='control-group',InvocationID='a'*32)
        iid=m['InvocationID']
        ready.update(scope_sha256=scope['sha256'],invocation=iid,network_namespace=dict(device=4,inode=2))
        remount=metadata(ready['remount'])
        remount.update(scope_sha256=scope['sha256'],invocation=iid)
        ready['remount']=self.put(KIT/'bootstrap-proof/remount.json',remount)
        view=ready['view']
        view['root']['root']=str(C['HOST'])
        view['backing'].update(root=str(C['HOST']),target=str(C['HOST']))
        view['trace'].update(root=str(C['HOST']/'trace'),target=str(C['TRACE']))
        index='ledger/compact-indexes'
        view['index']=dict(view['root'],mount_id=999999,flags=['ro'],root=str(C['HOST']/index),target=str(C['VISIBLE']/index))
        rr=self.put(KIT/'ready-attested.json',ready)
        plan=self.put(KIT/'guard-plan.json',C['guardspec'](s,iid))
        previous=old['guards'][0]
        guard='b'*32
        alias=metadata(previous['alias'])
        alias.update(plan=plan,unit=GUARD,invocation=guard,scope_sha256=scope['sha256'])
        alias['view']['root']['root']=str(C['HOST'])
        ar=self.put(KIT/'guard-alias'/(guard+'.json'),alias)
        sample=metadata(metadata(previous['release'])['sample'])
        sample.update(producer_invocation_id=iid,guard_invocation_id=guard,plan=plan['path'],plan_sha256=plan['sha256'],
                      maximum_root_physical_bytes=C['TREE'])
        sample['producer'].update(invocation_id=iid,cgroup=m['ControlGroup'])
        orig=self.put(KIT/'guard-receipts'/('sample-'+guard+'.json'),sample)
        timer=dict(Id=GUARD.replace('.service','.timer'),ActiveState='active',Unit=GUARD,InvocationID='c'*32)
        clock=dict(timer=timer,deadline_usec=11_000_000,observed_usec=2_000_000,
                   query=C['timer_query'](PHASE),reply='t 11000000')
        tok=dict(schema='foundation-229-startup-guard-token-v5',ready=ready,plan=plan,
                 sample=self.put(KIT/'initial-guard.json',sample),alias=self.put(KIT/'initial-alias.json',alias),
                 timer=timer,clock=clock,admission=s['admission'],guard_success_cursor='guard-success',
                 completed_guard=dict(Id=GUARD,ActiveState='inactive',MainPID='0',Result='success',ExecMainStatus='0'),
                 publication_authorized=False)
        token=self.put(KIT/'guard-admission.json',tok)
        a=dict(release=token,scope_sha256=scope['sha256'],invocation=iid,pid=ready['pid'],
               ticks=ready['ticks'],argv=s['argv'],node=PROFILE['node'],namespace=ready['namespace'],
               recorded_usec=3_000_000,deadline_usec=11_000_000)
        attempt=self.put(KIT/'attempt-attested.json',a)
        term=E['terminal'](m)
        cp=dict(timer_at_producer_drain=timer,pre_stop=dict(clock,observed_usec=4_000_000),
                stop_started_usec=4_500_000,producer_drained_usec=5_000_000,timer_retired_usec=6_000_000,
                held_terminal=term,consumers_before_stop=E['EMPTY'],after=[E['EMPTY']]*3)
        doc=dict(schema='foundation-229-parent-rehearsal-verified-drain-v5',request=request,seal=seal_ref,
                 fit=f,scope=scope,attempt=attempt,plan=plan,release=token,initial_sample=orig,alias=ar,
                 terminal=term,closure=cp,closure_ref=self.put(KIT/'physical-closure.json',cp),owner=m,
                 guard_invocation=guard,guard_success_cursor='guard-success',pid1_success_cursor='producer-success',
                 static_guard_result=dict(validated=True,plan_sha256=plan['sha256'],unit=UNIT),
                 ready=rr,actor_hashes=assets,prior=C['V4_DRAIN'],unit=UNIT,guard_count=1,
                 streams={k:C['at'](KIT/k,sha256(v).hexdigest()) for k,v in [('stdout',b''),('stderr',C['EXPECTED_ERROR'])]},
                 old_host=old['old_host'],failed_units_before_after=old['failed_units_before_after'],
                 retained_root=dict(path=str(KIT/'consumed-fixture-root'),identity=s['host_identity']),
                 retained_trace=dict(path=str(KIT/'consumed-trace-placeholder'),identity=s['placeholder']),
                 idle=[E['EMPTY']]*2,guard_drained=True,producer_drained=True,parent_rejection_verified=True,
                 production_authorized=False,replay_admitted=False,publication_authorized=False,worker_started=False,
                 reclaimed_bytes=0,capacity_credit_bytes=0,initialize_sent=False,protocol_frames=0,rejection=C['rejection']())
        return doc


class Pure(unittest.TestCase):
    def test_profile_and_budget(self):
        self.assertEqual(C['prior_profile'](PROFILE),PROFILE)
        p=C['layout'](PROFILE)
        self.assertEqual(C['execution_argv'](p,PHASE),[PROFILE['node']['path'],C['REJECT']])
        self.assertEqual(C['policy']()['total_ram'],209916526592)
        self.assertEqual(C['policy']()['persistent_bytes'],423188496384)
        self.assertEqual(C['bindings'](p),PROFILE['readonly_bindings'])
        self.assertEqual(p['argv'],PROFILE['argv'])
        self.assertEqual(set(k for k,v in p['environment'].items() if v!=PROFILE['environment'][k]),
                         {'JETSTREAMER_EPOCH229_BANK_TRACE_DIR'})
        for k in ('argv','node','guard','environment','terminal_cpu','worker','readonly_bindings',
                  'new_segment','retained_checkpoints','signed_registry_sha256','strict_overlap_required'):
            with self.assertRaises(REJECT):
                C['prior_profile'](dict(PROFILE,**{k:None}))

    def test_producer_guard_namespace(self):
        p1=C['properties'](PHASE,C['layout'](PROFILE))
        phase=C['PRODUCTION']
        p2=C['properties'](phase,C['layout'](PROFILE,phase))
        for props in (p1,p2):
            self.assertIn(str(C['HOST'])+':'+str(C['VISIBLE'])+':norbind',props['BindPaths'].split())
            self.assertIn(str(C['HOST'])+'/trace:'+str(C['TRACE'])+':norbind',props['BindPaths'].split())
            self.assertEqual(len(props['BindReadOnlyPaths'].split()),8)
            self.assertEqual(props['AllowedCPUs'],'0-5')
            self.assertNotIn(str(H['OLD_TRACE']),str(props))
        self.assertEqual(p1['PrivateNetwork'],'yes')
        for key in ('PrivateNetwork','RemainAfterExit','SuccessExitStatus','LimitFSIZE'):
            self.assertNotIn(key,p2)
        for key in PROFILE['properties']:
            self.assertEqual(p2[key],PROFILE['properties'][key])
        for mode in C['FOLDERS']:
            g=C['guard_properties'](mode)
            self.assertEqual(g['BindReadOnlyPaths'],str(C['HOST'])+':'+str(C['VISIBLE'])+':norbind')
            self.assertEqual(g['AllowedCPUs'],'6')

    def test_fit_before_affinity(self):
        fit=dict(cpus=list(range(8)),siblings=list(range(64,72)),ram_bytes=C['RAM'],persistent_bytes=C['DISK'],
                 margins=dict(available_ram=0,hard_ram=0,disk=0),registered_controller_227=None)
        for bad in (dict(cpus=[0,6]),dict(ram_bytes=C['RAM']-1),dict(persistent_bytes=1),
                    dict(margins=dict(fit['margins'],disk=-1)),dict(registered_controller_227='extra')):
            with self.assertRaises(REJECT): A['fit_fields'](dict(fit,**bad))
        mask={0:set(range(128))}
        self.assertEqual(A['fit_then_pin'](lambda:fit,mask.get,mask.__setitem__),fit)
        self.assertEqual(mask[0],C['CPUS'])
        with self.assertRaises(REJECT): A['fit_then_pin'](lambda:fit,mask.get,mask.__setitem__)

    def test_streams_exact(self):
        err=b'error: epoch 229 requires its focused private entrypoint\n'
        self.assertEqual(E['output'](b'',err),C['rejection']())
        for out,bad in [(b'noise',err),(b'',b''),(b'',err.rstrip()),(b'',err+err),(b'',err.replace(b'229',b'230'))]:
            with self.assertRaises(REJECT): E['output'](out,bad)

    def test_source_package(self):
        files=A['source_set'](ROOT)
        self.assertEqual(len(files),36)
        self.assertTrue(set(C['ACTOR_FILES'])<=files.keys())
        self.assertEqual(files['mount_namespace.py'].parent.name,'epoch229_postincident_v1050_v4')
        self.assertEqual(sha256(files['lifecycle256.py'].read_bytes()).hexdigest(),A['LIFECYCLE'])
        self.assertTrue(all(k==Path(k).name and p.resolve(strict=True)==p for k,p in files.items()))

@unittest.skipUnless(os.environ.get('METADATA_V4')=='1','opt in to small V4 and V1050 JSON')
class Historical(unittest.TestCase):
    def setUp(self):
        self.m=Simulation()
        self.doc=self.m.example()

    def test_verified_chain(self):
        self.assertEqual(E['verify'](self.doc,self.m.read),self.doc)
        v4,request,_=A['previous'](metadata)
        self.assertEqual(A['binding'](A['helpers'](),metadata),request['control_activation'])
        self.assertFalse(v4['replay_admitted'])

    def test_scope_and_argument_mutations(self):
        s=self.m.read(self.doc['scope'])
        for key,v in [('phase','production'),('argv',PROFILE['argv']),('floor',0),('policy',None),
                      ('profile',C['layout'](PROFILE,C['PRODUCTION'])),('original_profile',{}),('prior',None),
                      ('parent_rehearsal',C['V4_DRAIN']),('runtime_profile',C['OLD_PROFILE']),
                      ('replay_admitted',True),('publication_authorized',True),('trace_identity',s['host_identity'])]:
            with self.subTest(key=key),self.assertRaises(REJECT):
                C['authorize'](dict(s,**{key:v}),PHASE,self.m.read)

    def test_real_argv_separately_gated(self):
        phase=C['PRODUCTION']
        runtime=C['at'](C['STATE']/'profile.json','5'*64)
        release=C['at'](C['STATE']/'release.json','6'*64)
        proof=self.m.put(KIT/'verified-drain.json',self.doc)
        args=list(self.m.args)
        args[6]=C['at'](C['STATE']/'fit.json','7'*64)
        def make(r=runtime,p=proof,l=release):
            return L['assemble'](phase,*args,profile=r,release=l,proof=p)[0]
        s=make()
        self.assertEqual(s['argv'],PROFILE['argv'])
        self.assertTrue(C['authorize'](s,phase,self.m.read)['replay_admitted'])
        for kv in (dict(r=C['OLD_PROFILE']),dict(l=None),dict(p=C['V4_DRAIN']),dict(p=None)):
            with self.assertRaises(REJECT): make(**kv)
        for key,v in [('guard_drained',False),('guard_success_cursor',''),('actor_hashes',{}),
                      ('replay_admitted',True),('prior',None),('unit',C['UNITS'][phase]),('rejection',{})]:
            with self.assertRaises(REJECT):
                make(p=self.m.put(KIT/'verified-drain.json',dict(self.doc,**{key:v})))

    def test_guard_alias_rejects_host_and_wrong_view(self):
        d=self.doc
        ready=self.m.read(d['ready'])
        s=self.m.read(d['scope'])
        r=self.m.read(d['release'])
        alias=self.m.read(r['alias'])
        C['validate_release'](s,d['scope']['sha256'],ready,r,self.m.read)
        for key,v in [('namespace',s['host_mount_namespace']),('namespace',ready['namespace']),
                      ('invocation',ready['invocation']),('scope_sha256','1'*64),('unit',H['GUARD'])]:
            self.m.data[r['alias']['path']]=dict(alias,**{key:v})
            with self.assertRaises(REJECT):
                C['validate_release'](s,d['scope']['sha256'],ready,r,self.m.read)
        for key,v in [('root',str(C['VISIBLE'])),('target',str(C['HOST'])),('flags',['rw']),('optional',['shared:1'])]:
            other=deepcopy(alias)
            other['view']['root'][key]=v
            self.m.data[r['alias']['path']]=other
            with self.assertRaises(REJECT):
                C['validate_release'](s,d['scope']['sha256'],ready,r,self.m.read)

    def test_guard_timing_and_exit(self):
        d=self.doc
        s=self.m.read(d['scope'])
        ready=self.m.read(d['ready'])
        E['barrier'](d,s,ready,self.m.read)
        for field,v in [('producer_drained_usec',9000000),('timer_retired_usec',11000000),('stop_started_usec',9000000),
                        ('timer_at_producer_drain',{}),('after',[E['EMPTY']]),('consumers_before_stop',{'matches':[1]})]:
            cp=dict(d['closure'],**{field:v})
            self.m.data[d['closure_ref']['path']]=cp
            with self.assertRaises(REJECT): E['barrier'](dict(d,closure=cp),s,ready,self.m.read)
        self.m.data[d['closure_ref']['path']]=d['closure']
        for key,value in [('ExecMainStatus','0'),('ExecMainPID','0'),('NRestarts','1'),('Result','exit-code')]:
            with self.assertRaises(REJECT):
                E['barrier'](dict(d,terminal=dict(d['terminal'],**{key:value})),s,ready,self.m.read)
        for key,v in [('reply','s 11000000'),('observed_usec',9000000),('deadline_usec',9000000),('query',[])]:
            token=self.m.read(d['release'])
            token['clock'][key]=v
            with self.assertRaises(REJECT):
                C['validate_release'](s,d['scope']['sha256'],ready,token,self.m.read)


if __name__=='__main__':
    unittest.main()
