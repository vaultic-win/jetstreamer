"""Offline replay, mixed ownership and full/strict integrity cases."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import runpy
import stat
import unittest

D=Path(__file__).resolve().parent
C=runpy.run_path(str(D/'current227.py'))
Y,R=C['Y'],C['R']
T=runpy.run_path(str(D.with_name('epoch256_peer_lifecycle_v1')/'test_lifecycle.py'))
ref=lambda p:C['pin'](p,hashlib.sha256(str(p).encode()).hexdigest())


def synthetic_lane(e,new):
    q={k:ref('/test/'+k) for k in (*R['ROLES'],'roster_release')}
    peer=dict(epoch=int(e),mode='qualified-dispatch' if new else 'verification-started',
              dispatch_scope=ref(R['PEER_DIR'][e]/'dispatch-scope.json'),accepted_controls={k:q[k] for k in R['ROLES']},
              native_release=q['roster_release'],publication_authorized=False)
    part=C['generation'](e,peer,q)
    t=C['scoped'](T,M=part,LANES=part['LANES'])
    return t,part,peer,q


def active():
    guard,res,control,producer=(C[k] for k in ('GUARD','STATE','CONTROLLER','PRODUCER'))
    claim=dict(unit=producer,invocation_id='a'*32,main_pid=3564,process_start_ticks=526,
               guard_plan=ref(res/'guard-plan.json'),active_guard=ref(res/'active-guard.json'))
    ctl=dict(Id=control,AllowedCPUs='45',MemoryMax=str(512<<20),MemorySwapMax='0',ActiveState='active')
    s=dict(Id=producer,ActiveState='active',ControlGroup='/system.slice/'+producer,InvocationID=claim['invocation_id'],
           MainPID='3564',MemoryMax=str(208<<30),MemorySwapMax='0',AllowedCPUs='38-41')
    g=dict(unit=guard+'.service',timer=guard+'.timer',plan=claim['guard_plan'],retained_guard_sample=claim['active_guard'],
           producer=dict(s),latest_guard_sample=ref(res/'guard-receipts'/('sample-'+'d'*32+'.json')),timer_invocation_id='e'*32)
    return dict(owners={producer:dict(systemd=s,process_start_ticks=526)},periodic_guards={'227':g},verification_handoffs={},
                active_diagnostic_227_registration=ref(R['REG']),checkpoint_227_controllers=[ctl],
                capacity=dict(checkpoint_227_controller_memory_bytes=512<<20)),claim,ref(R['REG'])


class Gate(unittest.TestCase):
    def reject(self,f,*args):
        with self.assertRaises((AssertionError,KeyError,ValueError,TypeError)):
            f(*args)

    def test_v1050_claim_function_matches_exact_v7_transformation(self):
        raw=(D/'current227.py').read_text()
        fn,=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='claim227']
        body=ast.get_source_segment(raw,fn).replace("SCHEMA227+'-first-launch-plan-v7'","SCHEMA227+'-first-launch-plan-v1'")
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(),
            '7e6077ebfff137c4ed543c7bfb88f0d33f9f5544bdf206ca28bac655ca9fc892')

    def test_peer_phase_does_not_poison_other_route(self):
        prior=deepcopy(Y['LANES'])
        for e in ('212','266'):
            for phase in ('replay','verifier','verified'):
                for new in (True,False):
                    t,part,peer,_=synthetic_lane(e,new)
                    load,live,proof,docs,read=t['fixture'](e,phase)
                    row=load()
                    self.assertEqual(row['phase'],phase)
                    part['checked_state'](e,live,proof,row,read)
                    if not new:
                        if phase=='replay':
                            self.reject(C['phase'],e,peer,row)
                            continue
                        peer.update(verifier_admission=row['admission'],verifier_launch=row['launch'],verifier_owner=row['owner'])
                    self.assertEqual(C['phase'](e,peer,row),row)
                    if phase!='replay':
                        bad=deepcopy(row)
                        bad['owner']['InvocationID']='f'*32
                        self.reject(part['checked_state'],e,live,proof,bad,read)
        self.assertEqual(Y['LANES'],prior)

    def test_peer_wrong_source_binding_or_phase(self):
        for e in ('212','266'):
            t,part,peer,q=synthetic_lane(e,True)
            for key,value in (('native_release',Y['RELEASE']),('accepted_controls',Y['BUILDS']),
                              ('mode','pending'),('epoch',229),('dispatch_scope',ref('/test/old'))):
                self.reject(C['generation'],e,dict(peer,**{key:value}),q)
            for k,role in (('verification_roster','native'),('roster_release',None),('fleet','fleet')):
                load,_,_,docs,_=t['fixture'](e,'verifier')
                adm=docs[str(part['LANES'][e]['verify']/'admission.json')]
                adm['fit'][k]=Y['BUILDS'][role] if role else Y['RELEASE']
                self.reject(load)

    def test_supervisor_producer_guard_scope(self):
        x,claim,r=active()
        original=deepcopy(x)
        C['census_active'](x,claim,r)
        self.assertEqual(x,original)
        for k,v in (('Id','missing'),('AllowedCPUs','44'),('MemoryMax','0'),('MemorySwapMax','1'),('ActiveState','failed')):
            bad=deepcopy(x)
            bad['checkpoint_227_controllers'][0][k]=v
            self.reject(C['census_active'],bad,claim,r)
        for key,value in (('active_diagnostic_229_registration',{}),('active_hourly_231_registration',{}),
                          ('checkpoint_227_controllers',[]),('active_diagnostic_227_registration',{}),
                          ('active_delivery_253_launch',{}),('periodic_guards',{})):
            self.reject(C['census_active'],dict(x,**{key:value}),claim,r)
        for key,value in (('main_pid',556),('invocation_id','c'*32),('process_start_ticks',19),('guard_plan',{}),
                          ('active_guard',{})):
            self.reject(C['census_active'],x,dict(claim,**{key:value}),r)
        x['capacity']['checkpoint_227_controller_memory_bytes']-=1
        self.reject(C['census_active'],x,claim,r)

    def test_only_exact_227_source_receives_operator_metadata_exception(self):
        f=C['metadata']('/test/private',lambda p:'sealed')
        folder=C['OPERATOR227']/C['PACKAGE']/C['ROUTE']
        for k in ('source_gate.py','transition.py','dispatch266.py'):
            self.assertEqual(f(Path('/test/private')/C['PACKAGE']/C['ROUTE']/k),'sealed')
        for k in ('installation.json','foreign.py','../foreign.py','launch-plan.json'):
            self.assertEqual(f(folder/k),'sealed')
        self.assertEqual(len(C['NAMES227']),9)
        self.assertEqual(str(C['OPERATOR227']),'/home/ubuntu/.jetstreamer-private/foundation227-sealed-peer-lifetime-v1053-dec13')

    def test_cannot_substitute_active_peers(self):
        t,part,peer,q=synthetic_lane('212',False)
        load,_,_,_,_=t['fixture']('212','verifier')
        row=load()
        peer.update(verifier_admission=row['admission'],verifier_launch=row['launch'],verifier_owner=row['owner'])
        self.reject(C['phase'],'212',dict(peer,mode='verified-closed'),row)
        self.reject(C['phase'],'212',dict(peer,verifier_admission=row['launch']),row)


if __name__=='__main__':unittest.main()
