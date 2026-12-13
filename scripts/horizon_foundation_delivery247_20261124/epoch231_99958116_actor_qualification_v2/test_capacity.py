"""Only synthetic census-shaped dictionaries. No host state or real fitter is accessed."""
from copy import deepcopy
from pathlib import Path
import runpy
import unittest

F = runpy.run_path(str(Path(__file__).resolve().parent/'controls/current_capacity.py'))
G = 1 << 30
REPORT = 'synthetic-completion'
UPLOAD = F['UPLOAD']
NEXT230 = 'foundation-230-99698428-retained-verification-dispatch-v2.service'


def recorded(name, cpus, gib, iid='1'*32, pid='5'):
    return {'systemd': dict(Id=name, ActiveState='active', MainPID=pid, ControlGroup='/system.slice/'+name,
                            AllowedCPUs=cpus, MemoryMax=str(gib*G), MemorySwapMax='0', InvocationID=iid),
            'process_start_ticks': 123, 'memory_current_bytes': G}


def synthetic(op, phase):
    """Use the exact identities from the closed observation with synthetic capacity numbers."""
    profiles = {'worker': ((24*G)+(64 << 20), 64 << 20),
                'finish': (64 << 20, 64 << 20), 'copy': (G, 12*G+(16 << 20)),
                'parent': (28*G, 10*G), 'readback': (G, 256 << 20), 'rehearsal': (209916526592,26038239232)}
    ram, disk = profiles[op]
    claims = {REPORT: dict(configuration='config', observer='observer', fleet='fleet'),
              'config': {'delivery253': dict(claim='active')}}
    census = dict(owners={},periodic_guards={},verification_handoffs={},checkpoint_227_controllers=[],
                  schema='foundation-active-capacity-census-v1',observer='observer',fleet='fleet',
                  completion=REPORT,admission_issued=False,remote_mutations=False,r2_mutations=False,
                  publication_authorized=False)
    owners,guards = census['owners'],census['periodic_guards']
    owners[UPLOAD] = recorded(UPLOAD,'48-51',32,F['UPLOAD_IID'],'4159264')
    census['active_delivery_253_launch'] = deepcopy(F['LAUNCH'])
    claims['config']['live_diagnostics']={}
    for e in ('212','264','266'):
        lane,version,cpus,admin,mem,tree,worker = F['LANES'][e]
        reg,iid = F['EXISTING'].get(e,('a'*64,'b'*32))
        if phase in ('verify','collect') or phase==e:
            verifying=phase!='collect'
            name=(f'qa-foundation-{lane}-private-verification-{version}.service' if verifying else
                  f'foundation-{lane}-verification-collect-{version}.service')
            owners[name]=recorded(name, worker if verifying else admin, 5 if verifying else 1)
            receipt='admission.json' if verifying else 'completion.json'
            link=f'horizon{lane}-private-verification-{version}/{receipt}'
            census['verification_handoffs'][name]=F['link'](F['V']/link,'5'*64)
            continue
        producer=f'horizon-qualify-{lane}-disk-{version}.service'
        watcher=f'epoch{lane}-disk-terminal-{version}.service'
        guard=f'horizon-{lane}-disk-protective-{version}'
        owners[producer]=recorded(producer,cpus,mem,iid)
        owners[watcher]=recorded(watcher,admin,2)
        guards[e]=dict(unit=guard+'.service',timer=guard+'.timer',executable=deepcopy(F['GUARD']),
                       producer=deepcopy(owners[producer]['systemd']),timer_invocation_id='2'*32,
                       maximum_root_physical_bytes=tree*G)
        suffix=version if e=='264' else 'dec12-'+version
        link=f'horizon{lane}-disk-{suffix}/cadence-registration.json'
        r=census[f'active_hourly_{e}_registration']=F['link'](F['V']/link,reg)
        claims['config']['live_diagnostics'][e]=deepcopy(r)
        if e in F['NEW']:
            profile,first,last=F['NEW'][e]
            claims[r['path']]=dict(schema='jetstreamer-historical-performance-launch-receipt-v1',
                profile=F['link'](F['BOOTSTRAP'][e]/'profile.json',profile),
                epoch=int(e),unit=producer,main_pid=5,invocation_id=iid,process_start_ticks=123,
                launched=True,entry_replay_requested=True,canonical_epoch_publication_authorized=False,
                remote_mutations=False,r2_mutations=False,bootstrap_slot=first,first_replay_slot=first+1,
                target_slot=last,terminal_slot=last)
    hard=55*G+sum(int(v['systemd']['MemoryMax']) for v in owners.values())
    growth=hard-len(owners)*G
    cap=dict(verification_handoff_disk_bytes=sum((64 if n.startswith('qa-') else 4)<<20 for n in census['verification_handoffs']),
             protected_226_suffix_state='verified-closed', active_delivery_253_evidence_bytes=G,
             candidate_total_memory_bytes=0,candidate_disk_bytes=0,fits=True,
             combined_host_and_periodic_memory_reserve_bytes=55*G,
             required_hard_memory_bytes=hard,required_remaining_memory_bytes=growth,
             host_total_memory_bytes=900*G,available_memory_bytes=900*G,
             required_disk_bytes=610*G,available_disk_bytes=1300*G)
    census['capacity']=cap
    fit=dict(registered_controller_227=None, owners=sorted(owners), guards=sorted(v['unit'] for v in guards.values()),
             held_mounts={'static':dict(active=False,application_ram_bytes=26*G)},auxiliary={},
             held_and_auxiliary_ram_bytes=26*G,ram_bytes=ram,persistent_bytes=disk,extra_266_disk=0,
             margins=dict(hard_ram=900*G-hard-ram-26*G,available_ram=900*G-growth-ram-26*G,disk=690*G-disk),
             cpus=[16,17,18,19,26,27],siblings=[80,81,82,83,90,91])
    def bound(ref):
        return claims[ref['path'] if isinstance(ref,dict) else ref]
    return census,fit,REPORT,bound,{16,17,18,19,26,27},ram,disk


class Placement(unittest.TestCase):
    def test_five_placements_after_230_failure(self):
        for operation in ('worker','finish','copy','parent','readback','rehearsal'):
            for phase in ('replay','verify','collect','drained','264','266'):
                with self.subTest(operation=operation,phase=phase):
                    args=synthetic(operation,phase)
                    self.assertIs(F['check_fit'](*args),args[1])

    def test_264_266_verification_and_collection(self):
        for phase in ('verify','collect'):
            for epoch in F['NEW']:
                lane=F['LANES'][epoch][0]
                for alter in (
                    lambda c,key:c['verification_handoffs'][key].update(path='other.json'),
                    lambda c,key:c['verification_handoffs'][key].update(sha256='0'*64),
                    lambda c,key:c['owners'][key]['systemd'].update(AllowedCPUs='0'),
                    lambda c,key:c['owners'][key]['systemd'].update(MemoryMax=str(2*G)),
                    lambda c,key:c['verification_handoffs'].pop(key),
                    lambda c,key:c['capacity'].update(verification_handoff_disk_bytes=0)):
                    args=synthetic('worker',phase)
                    c=args[0]
                    key,=[k for k in c['verification_handoffs'] if lane in k]
                    alter(c,key)
                    with self.subTest(key=key),self.assertRaises(AssertionError):
                        F['check_fit'](*args)

    def test_recorded_projection_cannot_create_headroom(self):
        args=synthetic('worker','replay')
        c,f=args[:2]
        ctrl=recorded(F['CONTROLLER'],'44',1)['systemd']
        c['checkpoint_227_controllers']=[ctrl]
        c['capacity']['checkpoint_227_controller_memory_bytes']=G
        f.update(registered_controller_227={'simulated': True},owners=sorted([*f['owners'],F['CONTROLLER']]))
        self.assertIs(F['check_fit'](*args),f)
        for cpus in ('16','17','18','19','26','27','80','81','82','83','90','91','14-16','57,80'):
            ctrl['AllowedCPUs']=cpus
            with self.assertRaises(AssertionError):F['check_fit'](*args)
        ctrl['AllowedCPUs']='44'
        f['registered_controller_227']=None
        with self.assertRaises(AssertionError):F['check_fit'](*args)

    def test_upload_and_dispatch(self):
        c=synthetic('parent','drained')[0]
        F['admitted_owners'](c,{})
        c['owners'][NEXT230]=recorded(NEXT230,'45',1)
        with self.assertRaises(AssertionError):F['admitted_owners'](c,{})
        del c['owners'][NEXT230]
        del c['owners'][UPLOAD]
        del c['active_delivery_253_launch']
        c['capacity']['active_delivery_253_evidence_bytes']=0
        for incorrect in ({},{'completion':'only'},{'deletion':'only'}):
            with self.assertRaises(AssertionError):F['admitted_owners'](c,incorrect)
        F['admitted_owners'](c,{'completion':'done','deletion':'done'})

    def test_registered_candidates_and_dispatch_separation(self):
        for e in F['NEW']:
            name,version,_,admin,ram,tree,_=F['LANES'][e]
            assert (ram,tree)=={'264':(144,484),'266':(192,208)}[e]
            for change in ({'main_pid':6},{'invocation_id':'1'*32},{'process_start_ticks':124},
                           {'epoch':212},{'remote_mutations':True},{'target_slot':0},
                           {'profile':F['GUARD']},{'bootstrap_slot':1},{'launched':False}):
                args=synthetic('worker','replay')
                reg=args[0]['active_hourly_'+e+'_registration']
                args[3](reg).update(change)
                with self.subTest(e=e,change=change),self.assertRaises(AssertionError):
                    F['check_fit'](*args)
            args=synthetic('parent','replay')
            args[0]['active_hourly_'+e+'_registration']['sha256']='c'*64
            with self.assertRaises(AssertionError):F['check_fit'](*args)
            for epoch,(lane,v,*_) in F['LANES'].items():
                dispatch=f'foundation-{lane}-verification-dispatch-{v}.service'
                c=synthetic('parent','drained')[0]
                c['owners'][dispatch]=recorded(dispatch,admin,1)
                with self.assertRaises(AssertionError):F['admitted_owners'](c,{})

    def test_reject_drift_and_charge_omissions(self):
        for change in (
            lambda c,f:c['capacity'].update(active_delivery_253_evidence_bytes=0),
            lambda c,f:c['owners'][UPLOAD]['systemd'].update(MemoryMax=str(31*G)),
            lambda c,f:c['owners'][UPLOAD]['systemd'].update(MainPID='4159263'),
            lambda c,f:c['owners'][UPLOAD]['systemd'].update(InvocationID='e'*32),
            lambda c,f:c['owners'][UPLOAD]['systemd'].update(AllowedCPUs='48-50'),
            lambda c,f:c.update(active_delivery_253_launch=None),
            lambda c,f:c['periodic_guards']['212'].update(maximum_root_physical_bytes=159*G),
            lambda c,f:c['periodic_guards'].pop('212'),
            lambda c,f:c['periodic_guards']['264'].update(timer='wrong.timer'),
            lambda c,f:c.update(active_hourly_230_registration={'old':True}),
            lambda c,f:c['active_hourly_212_registration'].update(sha256='3'*64),
            lambda c,f:c.update(active_hourly_229_registration={'old':True}),
            lambda c,f:c.update(admission_issued=True),
            lambda c,f:c.update(completion='stale'),
            lambda c,f:c['capacity'].update(fits=False),
            lambda c,f:f.update(siblings=[64,67]),
            lambda c,f:f.update(cpus=[2,3]),
            lambda c,f:f.update(held_and_auxiliary_ram_bytes=0),
            lambda c,f:f['owners'].remove(UPLOAD),
            lambda c,f:f['guards'].pop(),
            lambda c,f:f['margins'].update(hard_ram=f['margins']['hard_ram']+1),
            lambda c,f:f['margins'].update(disk=f['margins']['disk']+1),
            lambda c,f:f['margins'].update(available_ram=-1),
            lambda c,f:c['capacity'].update(required_hard_memory_bytes=0),
            lambda c,f:c['capacity'].update(required_remaining_memory_bytes=0)):
            args=synthetic('copy','replay')
            change(*args[:2])
            with self.assertRaises(AssertionError):F['check_fit'](*args)


if __name__=='__main__':
    unittest.main()
