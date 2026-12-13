"""Read-only metadata and source checks. No service, fitter, worker or namespace."""
import ast
import os
from copy import deepcopy
from datetime import datetime,timezone
import json
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
A=runpy.run_path(str(HERE/'admission.py'))
C,H=A['C'],A['H']
M=C['M']
P=runpy.run_path(str(HERE/'prepare.py'))
R=runpy.run_path(str(HERE/'receipts.py'))
Q=runpy.run_path(str(HERE/'qualify.py'))


def git(*args,request=None):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],
                                   input=request,timeout=60)


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins=H['pins']()
        cls.data={k:H['read'](r) for k,r in cls.pins.items()}
        cls.p=H['validate']()
        cls.layout=C['layout'](cls.p)
        cls.s=dict(profile=cls.layout,host_identity=dict(device=66305,inode=999),floor=200)

    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,ValueError)):
            fn(*args)

    def test_history(self):
        self.assertEqual(len(self.pins),36)
        self.assertEqual(H['summary']()['held_bytes'],sum(x['size'] for x in self.p['readonly_bindings']))
        for k,key in [('predecessor_terminal','guard_drained'),('predecessor_poh','full_poh_verified'),
                      ('predecessor_strict_drain','strict_overlap_verified'),('copied_worker_eof_drain','guard_drained'),
                      ('incident','all_interrupted_drained'),('bootstrap_bank_witness','producer_drained')]:
            d=deepcopy(self.data)
            d[k][key]=False
            self.reject(H['validate'],lambda r:d[next(k for k,p in self.pins.items() if p==r)])

    def test_ledger(self):
        for k in H['CHECK']:
            d=deepcopy(self.data)
            d['profile']['retained_checkpoints'][1][k]=None
            self.reject(H['boot_chain'],d,self.pins)
        d=deepcopy(self.data)
        d['bootstrap_bank_witness']['result']['checkpoint']['next_write_version']=114805666667
        self.reject(H['boot_chain'],d,self.pins)
        d=deepcopy(self.data)
        d['profile']['required_signed_repair_count']=20
        self.reject(H['boot_chain'],d,self.pins)

    def test_preserved_sources(self):
        bridge=A['bridge'](git,git('rev-parse','HEAD').decode().strip())
        self.assertEqual((bridge['verified_files'],bridge['restored_paths']),(1014,13))
        self.assertEqual(len(A['source_set'](TREE)),35)
        for name,p in A['source_set'](TREE).items():
            if name.endswith('.py'):
                ast.parse(p.read_bytes())

    def test_controls(self):
        j=A['helpers']()
        self.assertEqual(j['BUILDS'],self.data['report']['controls'])
        rr=H['read'](j['RELEASE'])
        b=H['read'](rr['build'])
        self.assertEqual(rr['build'],j['BUILDS']['native'])
        self.assertEqual(rr['source_revision'],j['G']['PRIVATE'])
        self.assertEqual(rr['roster'],b['artifact'])
        self.assertEqual(b['invocation_id'],H['read'](b['launch'])['owner']['InvocationID'])
        self.assertIs(b['tests_passed'],True)
        pair=dict(version=1048,report=self.pins['report'],scope_bindings={'roster_release':j['RELEASE']},
                  publication_authorized=False,roster=rr['roster'])
        A['report_lineage'](pair,pair['report'],H['read'])
        self.reject(A['report_lineage'],dict(pair,version=1047),pair['report'],H['read'])

    def test_exact_post_switch_controls_and_report(self):
        j=A['helpers'](True)
        switches=['38477df3e0dc38758887bdd09aa44c6be3a348a844ffa35ba9482d1ad06a374f',
                  'd2d89cc09443a9c0d5e3e93694d89c98d61de21123dba467d37b70eaa44c3021']
        selected=[j['QUAL']['sha256'],*switches]
        read=A['I']['read']
        b=A['binding'](j,read,None,selected)
        x=j['scope'](b,read)
        controls={k:read(v) for k,v in j['BUILDS'].items()}
        release=read(j['RELEASE'])
        request=dict(control_activation=b,release=j['RELEASE'])
        self.assertEqual(A['selected'](request,read)['RELEASE'],j['RELEASE'])
        self.reject(A['selected'],dict(request,release=C['RELEASE']),read)
        self.reject(A['binding'],j,read,None,selected,'3'*64)
        proofs={}
        for e,r in j['routes'](TREE,j['PUBLIC'],j['D'].git).items():
            ref=b['switches'][e]
            doc=read(ref)
            self.assertTrue(doc['switched'] and doc['original_files_unchanged'] and doc['original_link_retained'])
            self.assertEqual(doc['installed_tip'],j['PUBLIC'])
            prepared=read(doc['prepared'])
            self.assertEqual(prepared['controls'],x)
            self.assertEqual(prepared['controls_binding'],b['qualified'])
            self.assertEqual(prepared['source_operator'],j['OPERATORS'][j['WORKER']]['transition.py'])
            sc=read(doc['scope'])
            r['validate_scope'](sc,controls,release,read(doc['worker_scope']))
            refs={k:doc[k] for k in ('scope','registration','watcher','prior_installation','worker_scope',
                                     'installation','seal','prepared')}
            refs.update(j['BUILDS'],verified_installation=ref,worker_collector=sc['worker_collector'],
                        qualified_controls=b['qualified'],roster_release=j['RELEASE'])
            proofs[e]=dict(schema=r['SCHEMA']+'-report-v1',installed_only=True,publication_authorized=False,
                           additive_references=refs,managers=doc['managers'],controls=x,installed_tip=doc['installed_tip'])
            j['peer_fields'](e,r,proofs[e],x,b)
            bad=A['binding'](j,read,None,[selected[0],*reversed(switches)])
            self.reject(j['peer_fields'],e,r,proofs[e],x,bad)
            for unit,folder in [(r['A'].DISPATCH,r['NEW']),(r['A'].COLLECTION,r['OLD'])]:
                r['validate_handler'](doc['managers'][unit],unit,folder,doc['scope']['sha256'])
        report=j['pin'](j['A']['DIAG']/'horizon-foundation-seven-lane-v1049/completion.json',
             '36488d82c5aa1b4c166a4c3370e7b72d2d766cafc19640b3b6a6b062bc0c62b8')
        doc=read(report)
        cfg=read(doc['configuration'])
        prior=j['K']
        live=j['A']['launch'](b['prior']['activation'],read,read(prior['PEERS']['212'])['watcher'])
        pair=dict(report=report,activation=b,scope_bindings=x,roster=release['roster'],publication_authorized=False,
                  prior_scope=read(prior['QUAL'])['scope_bindings'],prior_proof=cfg['joint_115174703']['review']['proof'],
                  active212=live,active266=prior['launch266'](read),peer264=prior['peers'](read),
                  switches=proofs,delivery256=None,completion253=None)
        pair.update(j['report_fields'](report,b,pair,read,j['Q']['timestamp']('2026-12-13T14:22:20Z')))
        self.assertEqual(j['archived'](pair,report,b,read),b)
        A['report_lineage'](pair,report,read)
        self.reject(A['report_lineage'],dict(pair,sampled_controls=j['BUILDS']),report,read)
        self.reject(j['archived'],dict(pair,switches={'212':proofs['212']}),report,b,read)
        self.reject(j['archived'],dict(pair,roster=read(C['RELEASE'])['roster']),report,b,read)

        # Exercise the newer report's configuration in memory. This is not a new sample.
        tip=j['PUBLIC']
        gate=r['GATE']
        check=gate['validate_controls'](x,read,j['source_inputs'](gate,read,tip,j['D'].git),tip)
        shared=[b['qualified'],*[v for k,v in x.items() if k!='drains'],*x['drains'].values()]
        refs={e:[v for v in proof['additive_references'].values() if v['path'].endswith('.json')]
              for e,proof in proofs.items()}
        packet=dict(qualified=b['qualified'],switches=b['switches'],shipment=None)
        rv=dict(tip=tip,proof=check['proof'],release=j['RELEASE'],builds=j['BUILDS'],access=x['access'],
                peers=proofs,shared=shared,evidence=refs,artifacts={k:v['artifact'] for k,v in controls.items()})
        synthetic=deepcopy(cfg)
        synthetic['recovery_delivery256']=dict(activation=deepcopy(packet),review=deepcopy(rv))
        for e in proofs:
            synthetic['evidence_additions'][e].extend(shared+refs[e])
        def check_config(configuration):
            j['configured256'](configuration,b,dict(pair,proof=check['proof']),None,tip)
        check_config(synthetic)
        bad=deepcopy(synthetic)
        bad['recovery_delivery256']['activation']['switches']['266']=b['switches']['212']
        self.reject(check_config,bad)
        for e in proofs:
            bad=deepcopy(synthetic)
            bad['recovery_delivery256']['review']['evidence'][e].remove(b['switches'][e])
            self.reject(check_config,bad)
            bad=deepcopy(synthetic)
            bad['evidence_additions'][e]=[v for v in bad['evidence_additions'][e] if v!=b['qualified']]
            self.reject(check_config,bad)

    def test_flat_operator_seal(self):
        files=A['source_set'](TREE)
        hashes={k:H['digest'](p.read_bytes()) for k,p in files.items()}
        request=dict(schema='foundation-229-postincident-view-request-v4',policy=C['policy'](),
                     prior_refusal=C['REFUSAL'],control_activation=dict(schema='foundation-current256-after266-controls-binding-v1'),
                     operator_hashes=hashes,production_authorized=False,publication_authorized=False)
        ref=dict(path=str(C['KIT']/'request.json'),sha256='c'*64)
        members=[dict(name=k,sha256=v,mode='0444',bytes=files[k].stat().st_size) for k,v in hashes.items()]
        members.append(dict(name='request.json',sha256=ref['sha256'],mode='0444',bytes=1))
        seal=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(C['KIT']),
                  sealer_sha256=C['SEALER']['sha256'],members=members,replay_launch_authorized=False,
                  publication_authorized=False,r2_mutations=False,remote_mutations=False)
        self.assertEqual(len(R['seal_fields'](request,ref,seal)),36)
        kept=[m for m in members if m['name']!='current256.py']
        self.reject(R['seal_fields'],request,ref,dict(seal,members=kept))
        self.reject(R['seal_fields'],request,ref,dict(seal,members=kept+[kept[0]]))
        self.reject(R['seal_fields'],request,ref,dict(seal,members=kept+[dict(kept[0],name='current256.py')]))

    def test_fit_then_pin(self):
        full=set(range(128))
        m=[full]
        good=dict(cpus=[0,6],siblings=[64,70],ram_bytes=C['RAM'],persistent_bytes=C['DISK'],
                  registered_controller_227=None,margins=dict(hard_ram=1,available_ram=2,disk=3))
        def fit(value,initial=full):
            m[:]=[initial]
            return A['fit_then_pin'](lambda:value,lambda _:m[-1],lambda _,v:m.append(v))
        fit(good)
        self.assertEqual(m,[full,{0,6}])
        self.reject(fit,good,{0,6})
        for change in [dict(cpus=[0,1]),dict(siblings=[64,71]),dict(ram_bytes=C['RAM']-1),
                       dict(persistent_bytes=0),dict(registered_controller_227={}),
                       dict(margins=dict(hard_ram=1,available_ram=2,disk=-1))]:
            self.reject(fit,good|change)
            self.assertEqual(m,[full])
        argv=P['command']('1'*64)
        self.assertFalse(any('CPU' in item for item in argv))
        self.assertIn('--property=MemoryMax=512M',argv)

    def test_headroom(self):
        pair=dict(version=1048,deadline='2026-12-13T14:21:26Z',publication_authorized=False)
        end=datetime(2026,12,13,14,21,26,tzinfo=timezone.utc).timestamp()
        A['window'](pair,end-181)
        for now in (end-1801,end-180,end+1):
            self.reject(A['window'],pair,now)

    def test_private_mounts(self):
        v,b,t=C['VISIBLE'],C['HOST'],C['TRACE']
        def row(target,base,mode):
            return dict(target=str(target),root=str(base),flags=[mode],device='259:1',source='/dev/disk',filesystem='ext4',optional=[])
        guard=[row(v,b,'ro')]
        ident=self.s['host_identity']
        C['mount_view'](guard,ident,'guard')
        self.reject(C['mount_view'],guard,H['OLD_ROOT'],'guard')
        rows=[row(v,b,'rw'),row(t,b/'trace','rw'),row(v/'ledger/compact-indexes',b/'ledger/compact-indexes','ro')]
        rows.append(dict(row(b,b,'ro'),flags=['ro','noexec']))
        rows.extend(row(v/k,path,'ro') for k,path in zip(M['DESTINATIONS'],M['PATHS'],strict=True))
        C['mount_view'](rows,ident,'actor')
        for idx,k,val in [(0,'root',str(v)),(0,'flags',['rw','noexec']),(2,'flags',['rw']),
                          (3,'flags',['ro']),(3,'flags',['rw','noexec']),(1,'root',str(H['OLD_TRACE'])),(1,'optional',['shared:1'])]:
            bad=deepcopy(rows)
            bad[idx][k]=val
            self.reject(C['mount_view'],bad,ident,'actor')
        self.reject(C['mount_view'],rows[:-1],ident,'actor')
        self.reject(C['mount_view'],rows+[row('/escape',b/'scratch','rw')],ident,'actor')

    def test_no_secondary_alias(self):
        v,b,t=C['VISIBLE'],C['HOST'],C['TRACE']
        p=Q['settings'](self.layout)
        self.assertIn(f'ReadOnlyPaths={b} {v}/ledger/compact-indexes /tmp /var/tmp',p)
        self.assertIn(f'ExecPaths={v}',p)
        self.assertIn(f'BindPaths={b}:{v}:norbind {b}/trace:{t}:norbind',p)
        self.assertIn('MountFlags=private',p)
        self.assertTrue(any(s.startswith('BindReadOnlyPaths='+str(b)+':'+str(b)+':norbind ') for s in p))
        self.assertFalse(any(s.startswith('ReadWritePaths=') and str(b) in s.split('=')[1].split() for s in p))

    def test_six(self):
        settings=Q['settings'](self.layout)
        self.assertIn('PrivateNetwork=yes',settings)
        self.assertIn('AllowedCPUs=0',settings)
        self.assertIn('AllowedCPUs=6',Q['guard_settings']())
        self.assertIn(f"BindReadOnlyPaths={C['HOST']}:{C['VISIBLE']}:norbind",Q['guard_settings']())
        for i,r in enumerate(C['bindings'](self.layout)):
            self.assertTrue(any('NoExecPaths=' in s and r['destination'] in s for s in settings))
            bad=deepcopy(self.p)
            bad['readonly_bindings'][i]['destination']+='/wrong'
            self.reject(C['layout'],bad)

    def test_historical_refusal(self):
        row=C['refusal'](C['I']['read'])
        for name,value in [('physical_drain',False),('worker_eof_verified',True),('invocation','1'*32),
                           ('capacity_credit_bytes',1),('actual_child_identity_confirmed',True),
                           ('replay_started',True),('cmdline_observed',''),('units',{})]:
            self.reject(C['refusal_fields'],row|{name:value})

    def test_mapped_proc_sampler(self):
        from types import SimpleNamespace
        exact=os.fsencode(C['PROBE'])+bytes([0])
        status='Uid: 1000 1000 1000 1000\nGid: 1000 1000 1000 1000\nGroups:\nNoNewPrivs: 1\nPPid: '+str(os.getpid())+'\n'
        status+=''.join(key+': 0\n' for key in M['CAP_FIELDS'])
        good={'stat':'123 (worker) S '+'0 '*18+'8333', 'status':status,'cmdline':exact,
              'cgroup':'0::/system.slice/'+self.layout['unit']+'\n'}
        meta=SimpleNamespace(st_dev=66305,st_ino=8001,st_size=9129360)
        mount=M['namespace_identity'](HERE)
        child=SimpleNamespace(poll=lambda:None)
        class Proc:
            def __init__(self,values):self.values=values
            def __truediv__(self,name):
                if name=='ns/mnt':return HERE
                return SimpleNamespace(read_text=lambda:self.values[name],read_bytes=lambda:self.values[name],
                                       stat=lambda:{'exe':meta}[name])
        def sample(values):
            return C['child_sample'](child,Proc(values),dict(identity=dict(device=66305,inode=8001,size=9129360)),
                                     self.layout,M,mount)
        proof=C['await_exact_exec'](lambda:sample(good),exact,1,lambda:0,lambda t:None)
        C['validate_attestation'](proof,C['PROBE'],8333)
        self.reject(sample,dict(good,cgroup='0::/other'))
        self.reject(sample,dict(good,status=status.replace('NoNewPrivs: 1','NoNewPrivs: 0')))
        self.reject(sample,dict(good,stat=good['stat'].replace(') S',') Z')))
        meta.st_ino+=1
        self.reject(sample,good)

    def test_exec_attestation(self):
        exact=os.fsencode(C['PROBE'])+bytes([0])
        valid=dict(alive=True,start_ticks=8333,cmdline=exact)
        empty=valid|dict(cmdline=b'')
        def run(samples):
            return C['await_exact_exec'](iter(samples).__next__,exact,1,lambda:0,lambda t:None)
        proof=run([empty,valid,empty,valid,valid])
        C['validate_attestation'](proof,C['PROBE'],8333)
        self.assertEqual(proof['empty_argv_observations'],2)
        for bad in [valid|dict(cmdline=exact+b'x'),valid|dict(cmdline=exact[:-1]),valid|dict(alive=False),
                    valid|dict(start_ticks=8334),empty|dict(start_ticks=0)]:
            self.reject(run,[empty,bad,valid,valid])
        self.reject(run,[empty]*257)
        with self.assertRaises(TimeoutError):
            C['await_exact_exec'](lambda:valid,exact,0,lambda:0,lambda t:None)
        for bad in (dict(matched_observations=proof['matched_observations'][:1]),dict(child_start_ticks=8199),
                    dict(empty_argv_observations=257),dict(schema='other')):
            self.reject(C['validate_attestation'],proof|bad,C['PROBE'],8333)

    def test_copy(self):
        ready=dict(pid=99,namespace={'inode':20,'device':4},ticks=8000)
        m=dict(uid=1000,gid=1000,size=9129360,mode=0o555,device=66305,inode=999)
        copy=dict(path=str(C['PROBE']),sha256=H['WORKER_SHA'],identity=m)
        child=dict(copy=copy,pid=200,parent_pid=99,uid=1000,gid=1000,start_ticks=8333,allocated_bytes=10000,
                   namespace=ready['namespace'],groups=[],no_new_privileges=True,capabilities=0)
        result=dict(schema='foundation-229-postincident-view-result-v4',ready=ready,child=child,before='a',during='b',
                    parent_started=False,replay_started=False,publication_authorized=False,initialize_sent=False,
                    source_errno='EACCES',child_reaped=True,elapsed_seconds=1,protocol_frames=0,
                    stdin_bytes=0,stdout_bytes=0,stderr_bytes=0,returncode=0)
        expected=os.fsencode(C['PROBE'])+bytes([0])
        sample=lambda:dict(alive=True,start_ticks=child['start_ticks'],cmdline=expected)
        result['child_exec_attestation']=C['await_exact_exec'](sample,expected,1,lambda:0,lambda t:None)
        def check(row):
            R['execution'](row,row['child'],ready,'a','b',self.s)
        check(result)
        for change in [dict(child_exec_attestation={}),dict(source_errno='EPERM'),dict(parent_started=True),dict(child_reaped=False),dict(allocated_bytes=0,elapsed_seconds=6),
                       dict(protocol_frames=1),dict(stdin_bytes=1),dict(returncode=1),dict(initialize_sent=True),dict(during='a')]:
            self.reject(check,result|change)
        for change in [dict(namespace={}),dict(start_ticks=1),dict(groups=[1000]),dict(parent_pid=1),dict(capabilities=4),
                       dict(copy=dict(copy,identity=dict(m,inode=self.layout['worker_binding']['inode'])))]:
            self.reject(check,result|dict(child=child|change))

    def test_guard(self):
        m=dict(InvocationID='1'*32,MainPID='2')
        plan=dict(path='plan',sha256='9'*64)
        p=dict(invocation_id=m['InvocationID'],pid=2,cgroup='/system.slice/'+C['UNIT'],
               active='active',sub='running',restarts=0,kill_mode='control-group',delegated=False,restart_policy='no')
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=m['InvocationID'],
                    guard_sha256=H['GUARD_SHA'],plan_sha256=plan['sha256'],plan='plan',producer=p,minimum_free_bytes=200,
                    available_bytes=201,producer_stop_enabled=True,maximum_worker_vmas=3500000,maximum_root_physical_bytes=C['TREE'],
                    worker_observation_error=None,root_physical_observation_error=None,trip_reason=None,
                    remote_mutations=False,r2_mutations=False,scratch_deleted=False,guard_invocation_id='3'*32,
                    root_physical_observation=dict(exceeds_budget=False,conservative_physical_bytes=15000),workers=[])
        C['guard_sample'](sample,self.s,m,plan)
        probe=dict(sample,workers=[[222,59]])
        def check(row):
            C['guard_sample'](row,self.s,m,plan,dict(pid=222,allocated_bytes=10000))
        check(probe)
        self.reject(check,sample)
        self.reject(C['guard_sample'],probe,self.s,m,plan)
        for change in [dict(workers=[[221,59]]),dict(workers=[[222,0]]),dict(trip_reason='budget'),
                       dict(available_bytes=199),dict(producer_stop_enabled=False),dict(plan_sha256='0'*64)]:
            self.reject(check,probe|change)


if __name__=='__main__':
    unittest.main()
