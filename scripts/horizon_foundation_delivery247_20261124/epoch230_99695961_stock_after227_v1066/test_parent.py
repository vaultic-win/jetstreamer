"""Reconstruct both control packages in memory and reject synthetic authority drift."""
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from types import FunctionType
import ast
import hashlib
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'prepare.py'))
P,D,B,H=(Q[k] for k in ('P','D','B','H'))
V3=runpy.run_path(str(Q['V3']/'test_parent.py'))
F=runpy.run_path(str(HERE/'test_phase.py'))
ERR=F['ERR']
digest=Q['digest']


def functions(raw):
    return {n.name:ast.dump(n) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}


def review(mode,prior):
    c,_,_,kit,cat=Q['successor'](Q['MODES'][mode],prior)
    a,e=V3['load'](c['CONTROL'],kit)
    return c,kit,cat,a,e


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=Q['Q']['metadata']()
        cls.cases={mode:review(mode,cls.old) for mode in Q['MODES']}

    def test_source_union(self):
        old,_,files,kit,cat=self.old
        self.assertEqual(len(files),71)
        self.assertEqual(H['digest'](files),B['OLD_SOURCE'])
        self.assertEqual(H['digest']({n:digest(b) for n,b in kit.items()}),B['OLD_MEMBERS'])
        for c,k,r,a,e in self.cases.values():
            self.assertEqual(set(k)-set(kit),{'bridge.py','phase227.py','links227.py'})
            self.assertEqual({n for n,x in kit.items() if k[n]!=x},
                      {'fit.py','contract.py','admit.py','role229.py','catalog.json'})
            self.assertEqual(set(r),set(cat))
            self.assertEqual({x for x in cat if r[x]!=cat[x]},{'units'})
            self.assertEqual(c['probes'](r),old['probes'](cat))
            self.assertEqual((len(r['argv']),len(r['tests']),len(c['probes'](r)),r['features']),(2,21,4,[]))
            self.assertEqual(r['source']['files'],2731)
            self.assertEqual(len(json.loads(k['registry.json'])),1171)
            self.assertEqual(digest(k['catalog.json']),c['EXPECTED'])
            self.assertEqual(k['parent-link.py'],kit['parent-link.py'])
            self.assertEqual(c['IMAGE'],old['IMAGE'])
            self.assertEqual(c['IMAGE_UUID'],old['IMAGE_UUID'])
            self.assertEqual(c['ACCEPTANCE'],H['ACCEPTANCE'])
            self.assertEqual(a['P']['ROLE']['REFS'],V3['O']['P']['ROLE']['REFS'])
            self.assertEqual(a['P']['POST']['SWITCH'],a['P']['TRANSITION'])
            self.assertEqual(c['POLICY'],old['POLICY'])
            for name in ['configure','manager','properties','inert','actor','command','output_proof','runtime','lease']:
                self.assertEqual(functions(kit['admit.py'])[name],functions(k['admit.py'])[name])

    def test_donor_must_be_exact(self):
        kit=self.old[3]
        for name in ['admit.py','fit.py','lineage.py','contract.py','readback.py','role229.py','catalog.json']:
            with self.assertRaises(AssertionError):
                D['variant'](Q['Q'],kit|{name:kit[name]+b' '},B['SERIES'])
        pl=P['PLACEMENT'].read_bytes()
        links=P['PEER'].read_bytes()
        for a,b in [(pl+b' ',links),(pl,links+b' ')]:
            with self.assertRaises(AssertionError):P['placement'](a,b)
        post=self.cases['pair'][1]['links227.py']
        self.assertIn(b"y['charged256'](census,delivery)",post)
        self.assertIn(b"peer['project'](census,pair['active231']",post)
        self.assertIn(b"H['no_interrupted_owners']",post)
        self.assertIn(b"J['historical_failure']",post)
        for f in ('metadata','checked_link'):
            self.assertEqual(functions(post)[f],functions(links)[f])

    def test_budget_and_assignment(self):
        for mode,(c,k,r,a,e) in self.cases.items():
            roles=('compiler','readback') if mode=='pair' else ('readback',)
            for mod in (c,a['C'],e['C'],a['P']['C'],a['R']['C'],a['A']['C']):
                self.assertEqual(mod['ROLES'],roles)
                self.assertEqual(mod['state']('clone')/'accepted.json',H['CLONE'])
                self.assertEqual(mod['unit']('readback'),r['units']['readback'])
                with self.assertRaises(AssertionError):mod['unit']('clone')
            self.assertEqual(a['R']['OUT'],c['state']('compiler')/'output')
            for role in roles:
                self.assertEqual(c['unit'](role),r['units'][role])
                self.assertNotEqual(c['unit'](role),self.old[0]['unit'](role))
                allocation=(5<<30) if role=='compiler' else 0
                b=a['configure'](role,allocation)
                self.assertEqual(b,V3['O']['configure'](role,allocation))
                self.assertEqual(a['P']['C']['DISK'],b['persistent'])
                self.assertEqual(a['P']['C']['RAM'],b['ram'])
                self.assertEqual(a['P']['C']['ROOT'],c['ROOT'])
                self.assertIn('AllowedCPUs=12-15',a['properties'](role))
                self.assertIn('MemorySwapMax=0',a['properties'](role))
                threshold=1380 if role=='compiler' else 270
                self.assertEqual(b['duration']+b['headroom'],threshold)
                for cfg in (a['C'],a['P']['C']):
                    cfg['window'](1800,1800-threshold-.1)
                    with self.assertRaises(AssertionError):cfg['window'](1800,1800-threshold)
            if mode=='readback':
                self.assertEqual(c['state']('compiler')/'accepted.json',B['OLD_ACCEPTED'])
                self.assertEqual(r['units']['compiler'],self.old[4]['units']['compiler'])
                with self.assertRaises(AssertionError):c['unit']('compiler')
                with self.assertRaises(AssertionError):a['configure']('compiler',1024)
                with self.assertRaises(AssertionError):a['prerequisites']('compiler',None,None)

    def test_exclusive_series(self):
        for mode,(c,_,_,_,_) in self.cases.items():
            refs=[]
            io=dict(absent_units=lambda units:refs.extend(units))
            with patch('os.path.lexists',return_value=False):B['absent'](io,c['SERIES'])
            self.assertEqual(len(refs),3)
            self.assertIn(B['unit'](B['OLD'],'readback'),refs)
            for path in (B['SIDES'][B['OLD']]/'readback',
                         B['SIDES'][B['OLD'] if mode=='pair' else B['SERIES']]/'compiler',
                         B['SIDES'][B['READ'] if mode=='pair' else B['SERIES']]/'readback'):
                with patch('os.path.lexists',lambda p:p==path):
                    with self.assertRaises(AssertionError):B['absent'](io,c['SERIES'])

    def test_prior_authentication(self):
        c=self.cases['readback'][0]
        b=dict(schema='foundation-e230-parent-after-worker-v3',catalog=H['NEW_CATALOG'],policy=c['POLICY'],
               members={k:digest(v) for k,v in self.old[3].items()},source_files=self.old[2])
        B['binding'](c,b)
        for key,value in [('members',b['members']|{'fit.py':'a'*64}),('schema','v1'),
                          ('source_files',{}),('catalog',c['EXPECTED']),('policy',{})]:
            with self.assertRaises(AssertionError):B['binding'](c,b|{key:value})
        clone=c['pin'](H['CLONE'],B['CLONE_SHA'])
        read=dict(read=lambda x:dict(iid=B['CLONE_IID']))
        B['check_clone'](read,c,clone)
        for key,value in [('sha256','3'*64),('path',B['OLD_ACCEPTED'])]:
            with self.assertRaises(AssertionError):B['check_clone'](read,c,clone|{key:value})
        with self.assertRaises(AssertionError):B['check_clone'](dict(read=lambda _:dict(iid='1'*32)),c,clone)

    def test_previous_compiler_issuer_read_only(self):
        c=self.cases['readback'][0]
        prev=c['pin'](B['OLD_ACCEPTED'],'3'*64)
        k=self.old[3]
        d=B['SIDES'][B['OLD']]/'controls'
        br=c['pin'](d/'binding.json','4'*64)
        sr=c['pin'](d/'deployment-seal-receipt.json','5'*64)
        b=dict(schema='foundation-e230-parent-after-worker-v3',catalog=H['NEW_CATALOG'],policy=c['POLICY'],
               members={n:digest(v) for n,v in k.items()},source_files=self.old[2],operator_revision=self.old[1])
        clone=c['pin'](H['CLONE'],B['CLONE_SHA'])
        acceptance=dict(schema='foundation-e230-stock-parent-accepted-v3',role='compiler',physical_drain=True,
            unit=B['unit'](B['OLD'],'compiler'),policy=c['POLICY'],source=c['BUILD'],binding=br,seal=sr,
            operator=self.old[1],catalog=b['catalog'],parent_qualified=False,pid1_success_cursor='cursor',
            image=dict(path=str(c['IMAGE'])),prior_compiler=None,prior_clone=clone)
        kit=(b,br,sr)
        receipts=[]
        def receipt(role,generation,*,finish):
            self.assertEqual(generation,kit)
            receipts.append((role,finish))
            return prev
        io=dict(ref=lambda p:prev if p==B['OLD_ACCEPTED'] else br,
                read=lambda r:acceptance if r==prev else b if r==br else dict(iid=B['CLONE_IID']))
        def actor(p):
            self.assertEqual(p,str(d/'admit.py'))
            return dict(control=lambda:kit,receipt=receipt,C=self.old[0])
        with patch.dict(c['H'],members=lambda *x:True),patch.object(runpy,'run_path',actor):
            self.assertEqual(B['original'](io,c,prev),prev)
            self.assertEqual(receipts,[('compiler',False)])
            with self.assertRaises(ERR):B['original'](io,c,prev|dict(sha256='6'*64))
            with self.assertRaises(ERR):B['original'](io,self.cases['pair'][0],prev)
            acceptance['physical_drain']=False
            with self.assertRaises(ERR):B['original'](io,c,prev)

    def synthetic(self,mode,phase,sample_live):
        c,k,r,a,e=self.cases[mode]
        a['configure']('readback',0)
        x=F['Fixture'](phase,sample_live)
        census=x.census
        P=a['P']
        role=P['ROLE']
        issue=x.evaluate()
        cut=dict(sample=role['SAMPLE']+3600,active={},producer=role['TAG'],registration=role['REFS']['registration'])
        pinned={}
        for unit,cpu,mem,tag in [('replay231','16-19',192,'7'),('watch231','27',2,'8'),('upload256','60',1,'9')]:
            s=F['owner'](unit,tag*32)|dict(AllowedCPUs=cpu,MemoryMax=str(mem<<30))
            census['owners'][unit]=dict(systemd=s,process_start_ticks=123,memory_current_bytes=100)
            if unit!='watch231':pinned[unit]=dict(iid=tag*32,pid=s['MainPID'],ticks=123)
        if sample_live:pinned[F['PRODUCER']]=F['OWNER']
        report=dict(e229=cut,sample=cut['sample'],e227=x.cut,pinned=pinned)
        census.update(schema='foundation-active-capacity-census-v1',active_delivery_256_launch=P['HAND'],
              recorded_unix_seconds=cut['sample'],publication_authorized=False,candidate_held=False,
              admission_issued=False,r2_mutations=False,remote_mutations=False)
        for key in ('completion','fleet','observer'):
            report[key]=census[key]=dict(path='/example/horizon-foundation-seven-lane-v1065/'+key+'.json')
        census['periodic_guards']['231']=dict(unit='guard231')
        G=1<<30;held=26*G;reserve=5*G;hard=reserve;growth=reserve
        for entry in census['owners'].values():
            hard+=int(entry['systemd']['MemoryMax'])
            growth+=int(entry['systemd']['MemoryMax'])-entry['memory_current_bytes']
        total=1024*G
        cap=census['capacity']
        cap.update(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,active_delivery_256_evidence_bytes=G,
             combined_host_and_periodic_memory_reserve_bytes=reserve,protected_226_suffix_state='verified-closed',
             required_hard_memory_bytes=hard,required_remaining_memory_bytes=growth,host_total_memory_bytes=total,
             available_memory_bytes=total,available_disk_bytes=total,required_disk_bytes=200*G+cap['verification_handoff_disk_bytes'])
        fit=dict(e227=issue,e229=dict(cut=cut,role=None,state='failed-terminal',refs=role['REFS']),
            registered_controller_227=None,owners=sorted(census['owners']),guards=['guard231'],cpus=c['CPUS'],
            siblings=[x+64 for x in c['CPUS']],held_mounts={'held':dict(application_ram_bytes=held,active=False)},
            auxiliary={},held_and_auxiliary_ram_bytes=held,ram_bytes=P['C']['RAM'],persistent_bytes=P['C']['DISK'],
            extra_266_disk=0,margins=dict(hard_ram=total-hard-held-P['C']['RAM'],available_ram=5*G,disk=4*G))
        return P['reconcile'],census,fit,report

    def test_complete_pricing(self):
        for mode in self.cases:
            for phase in ('poh','strict','verified-drained','failed-replay'):
                for sampled in (False,True):
                    reconcile,census,fit,r=self.synthetic(mode,phase,sampled)
                    before=deepcopy(census)
                    self.assertEqual(reconcile(census,fit,r),fit)
                    self.assertEqual(census,before)
                    for key,value in (('held_and_auxiliary_ram_bytes',0),('registered_controller_227',{}),('guards',[]),
                                      ('owners',fit['owners'][:-1]),('persistent_bytes',0),('cpus',[13])):
                        with self.assertRaises(ERR):reconcile(census,fit|{key:value},r)
                    for key in ('required_hard_memory_bytes','required_remaining_memory_bytes','active_delivery_256_evidence_bytes'):
                        changed=census['capacity']|{key:census['capacity'][key]-1}
                        with self.assertRaises(ERR):reconcile(census|dict(capacity=changed),fit,r)
                    with self.assertRaises(ERR):reconcile(census|dict(periodic_guards={}),fit,r)

    def test_scoped_dispatch_looks_up_only_verified_modules(self):
        # Use the actual current() body and scoped() from the source tree.
        loc=HERE.with_name('epoch231_99958116_after227_dec13')/'current227.py'
        ns=dict(FunctionType=FunctionType)
        exec(P['extract'](loc.read_text(),'scoped'),ns)
        plane=runpy.run_path(str(P['PLACEMENT']))
        fit=self.cases['pair'][3]['P']
        refs={'reg':'launch','row':'claim'}
        dispatches=[]
        controls=dict(checked=lambda b:b)
        peer=dict(REG='reg',WATCH='watch',claim=lambda row,read:row,
                  watcher=lambda *x:None)
        scope=dict(activation=dict(qualified=plane['ORIGINAL227']))
        release=dict(compiler_controls=scope,qualified_controls=fit['Q'],peer227=dict(sha256=P['LINK']),
                     native_builds=dict(roster='roster'),source_policy=dict(sha256=P['PL']),
                     contract='contract',native_release=fit['RELEASE'],source_cache=dict(sha256=P['PL']),
                     gate=dict(sha256=P['LINK']))
        docs={'launch':dict(qualified_controls=fit['Q'],dispatch_release='old'),
              'old':dict(release,transition227=fit['TRANSITION']),'roster':'roster-data'}
        io=dict(ref=lambda p:refs.get(p,p),read=lambda r:docs[r])
        def verified(io,folder,name,digest):
            self.assertEqual((folder,name,digest),(plane['STATE'],'peer227.py',P['LINK']))
            return dict(INSTALL=plane['DISPATCH227']/'installation.json',SOURCE=plane['ACTOR227'])
        def installed(*args):
            self.assertEqual(args,(io,fit['Q'],scope,'roster-data',P['LINK'],P['PL'],fit['POST']))
            dispatches.append(True)
            return fit['TRANSITION']
        original=ns['scoped'](plane,modules=lambda *args:(controls,peer),verified_module=verified)
        def dispatch(io,row):return fit['LINKS']['old_dispatch'](io,row,original,fit['POST'])
        scoped=ns['scoped'](original,old_dispatch=dispatch)
        with patch.dict(fit['LINKS']['old_dispatch'].__globals__,installed=installed):
            self.assertEqual(scoped['current'](io,release)['transition'],fit['TRANSITION'])
            self.assertEqual(dispatches,[True])
            with self.assertRaises(ERR):scoped['current'](io,release|dict(peer227=dict(sha256='0'*64)))
        self.assertIsNot(scoped['old_dispatch'],original['old_dispatch'])

    def test_phase_transition_during_quote_and_permission(self):
        for mode in self.cases:
            for phase in ('strict','verified-drained','failed-replay','poh'):
                _,census,fit,r=self.synthetic(mode,phase,True)
                c,_,_,actor,_=self.cases[mode]
                p=actor['P']
                x=F['Fixture'](phase)
                src=x.io['read']
                def read(ref):
                    if ref in (p['REGS']['229'],p['WATCH']['229']):return {}
                    if ref=='qualified256':return dict(scope_bindings='bindings')
                    if ref=='incident':return {}
                    return src(ref)
                io=x.io|dict(read=read)
                billed=[]
                def charge(c,d):
                    self.assertIs(c,census)
                    billed.append(True)
                def price(c,root,cpus,ram,disk):
                    self.assertIs(c,census)
                    self.assertEqual((root,cpus,ram,disk),(p['C']['ROOT'],set(cpus),fit['ram_bytes'],fit['persistent_bytes']))
                    self.assertEqual(cpus,set(fit['cpus']))
                    return {k:v for k,v in fit.items() if k not in ('e227','e229')}
                fitter=dict(live=price,FITTER_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8',
                    verified=lambda *args:dict(projected=lambda c:(c,None)))
                activation=dict(registration=F['REG'],installation=F['OLD'])
                prior=dict(prior=dict(activation=dict(staged={})),claim='claim',qualified='qualified256')
                pair=dict(active231='231',qualified=p['Q'],controls=dict(activation=activation,prior=prior))
                plane=dict(verified_module=lambda *args:fitter,CURRENT=Path('/example'),PROJECT='project',
                           current=lambda *args:pair)
                check=lambda *args:None
                y=dict(recorded=check,charged256=charge,delivery=lambda *args:dict(claim='claim',launch=p['HAND']))
                controls=dict(Y=y,I=dict(INTERRUPTED={'old'},INCIDENT='incident',no_interrupted_owners=check),
                    K=dict(drained264=check),J=dict(drained=check,historical_failure=check),B=dict(UNIT='old'),
                    R=dict(recorded=check),claim227=lambda row,read:row)
                def project(c,reg,reader,ref):
                    view=deepcopy(c)
                    for unit in ('replay231','watch231'):view['owners'].pop(unit)
                    view['periodic_guards'].pop('231')
                    return view,dict(registration=p['REGS']['231'],qualified_controls=p['Q'])
                peer=dict(project=project,UNIT='replay231',WATCHER='watch231')
                t=r['sample']
                r['deadline']=t+1800
                modules=plane,{},pair,controls,peer
                with ExitStack() as e:
                    e.enter_context(patch.dict(p['PEER'],claim=check,watcher=check))
                    e.enter_context(patch.dict(p['ROLE'],bind=lambda *args:fit['e229']))
                    e.enter_context(patch.dict(p['live'].__globals__,report=lambda *args:r))
                    e.enter_context(patch('time.time',return_value=t+1))
                    e.enter_context(patch.dict(p['POST']['capture'].__globals__,events=lambda io,r:src(r),start_ticks=lambda pid:1789))
                    if phase=='poh':
                        with self.assertRaisesRegex(AssertionError,'full PoH'):p['live'](io,census,r,modules)
                        self.assertEqual(len(billed),2)
                        continue
                    actual=p['live'](io,census,r,modules)
                    self.assertEqual(len(billed),2)
                    self.assertEqual(actual,fit)
                    self.assertEqual(p['confirm'](io,census,r,actual),fit)
                    if phase=='strict':
                        x.states[x.census['owners'].copy().popitem()[0]]['InvocationID']='a'*32
                        with self.assertRaises(ERR):p['confirm'](io,census,r,actual)
                        self.assertEqual(p['confirm'](io,census,r,actual,saved=True),fit)

    @unittest.skipUnless(os.getenv('ARCHIVED_1065')=='1','Four approved cut records + synthetic observer and E256 stub only')
    def test_v1065_report_placement(self):
        root=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1065')
        def load(name):return json.loads((root/name).read_bytes())
        done,cfg,plan,fleet=map(load,['completion.json','reporting-config.json','fleet-plan.json','fleet.json'])
        P=self.cases['pair'][3]['P']
        completed=P['pin'](root/'completion.json',digest((root/'completion.json').read_bytes()))
        refs={str(root/'completion.json'):done,str(root/'reporting-config.json'):cfg,str(root/'fleet-plan.json'):plan,str(root/'fleet.json'):fleet}
        for name in ('fleet','configuration'):
            r=done[name]
            self.assertEqual(digest(Path(r['path']).read_bytes()),r['sha256'])
        self.assertEqual(digest((root/'fleet-plan.json').read_bytes()),fleet['plan_sha256'])
        when=datetime.fromisoformat(fleet['sampled_at_utc'])
        fake=dict(recorded_at_utc=fleet['sampled_at_utc'],cadence=dict(routine_minimum_interval_enforced=True,
           minimum_interval_seconds=1800,observation_reason='routine',effective_not_before_utc=when.isoformat(),
           next_routine_observation_not_before_utc=(when+timedelta(seconds=1800)).isoformat()),diagnostic_replays=[])
        refs[done['observer']['path']]=fake
        for e,r in P['REGS'].items():
            x=cfg[F['A']['KEY']]['review']['claim'] if e=='227' else cfg[P['JOINT']]['review']['claims'][e]['claim']
            refs[r['path']]=x
            fake['diagnostic_replays'].append(dict(range=e+'-'+e,producer_unit=x['unit'],
                 expected_producer_invocation_id=x['invocation_id'],status='unavailable' if e=='229' else 'observed',
                 observation=dict(invocation_binding_stable=True)))
        row,=[x for x in fleet['active'] if x['epoch']==256]
        refs[P['HAND']['path']]=dict(owner=row['unit'],process_start_ticks=31200480)
        read=lambda r:refs[r['path']]
        cut=P['report'](completed,read)
        self.assertEqual((len(cut['pinned']),cut['e227']['live']),(3,True))
        fleet['active']=[x for x in fleet['active'] if x['epoch']!=227]
        row,=[x for x in fleet['diagnostics'] if x['epoch']==227]
        for n in (F['PRODUCER'],F['CTRL']):fleet['unit_census'][n].update(F['standby'](n))
        row.update(live=False,unit=fleet['unit_census'][F['PRODUCER']])
        sample,=[x for x in fake['diagnostic_replays'] if x['range']=='227-227']
        sample['status']='unavailable'
        cut=P['report'](completed,read)
        self.assertEqual((len(cut['pinned']),cut['e227']['live']),(2,False))
        for e in (231,256):
            saved=fleet['active']
            fleet['active']=[x for x in saved if x['epoch']!=e]
            with self.assertRaises(ERR):P['report'](completed,read)
            fleet['active']=saved


if __name__=='__main__':unittest.main()
