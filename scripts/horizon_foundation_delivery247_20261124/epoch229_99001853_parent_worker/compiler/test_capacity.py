"""Only synthetic census-shaped dictionaries. No host state or real fitter is accessed."""
from copy import deepcopy
from pathlib import Path
import runpy
import unittest

F = runpy.run_path(str(Path(__file__).resolve().with_name('current_capacity.py')))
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
                'parent': (28*G, 10*G), 'readback': (G, 256 << 20)}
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
    for e in ('212','230'):
        lane,version,cpus,admin,mem,tree,worker = F['LANES'][e]
        reg,iid = F['EXISTING'][e]
        if phase=='verify' and e=='230':
            name='qa-foundation-230-99698428-retained-private-verification-v2.service'
            owners[name]=recorded(name,'38-39',5)
            link='horizon230-99698428-retained-private-verification-v2/admission.json'
            census['verification_handoffs'][name]=F['link'](F['V']/link,'5'*64)
            continue
        if phase=='drained' and e=='230':
            continue
        producer=f'horizon-qualify-{lane}-disk-{version}.service'
        watcher=f'epoch{lane}-disk-terminal-{version}.service'
        guard=f'horizon-{lane}-disk-protective-{version}'
        owners[producer]=recorded(producer,cpus,mem,iid)
        owners[watcher]=recorded(watcher,admin,2)
        guards[e]=dict(unit=guard+'.service',timer=guard+'.timer',executable=deepcopy(F['GUARD']),
                       producer=deepcopy(owners[producer]['systemd']),timer_invocation_id='2'*32,
                       maximum_root_physical_bytes=tree*G)
        link=f'horizon{lane}-disk-dec12-{version}/cadence-registration.json'
        census[f'active_hourly_{e}_registration']=F['link'](F['V']/link,reg)
    hard=55*G+sum(int(v['systemd']['MemoryMax']) for v in owners.values())
    growth=hard-len(owners)*G
    cap=dict(verification_handoff_disk_bytes=(64 << 20 if phase=='verify' else 0),
             protected_226_suffix_state='verified-closed', active_delivery_253_evidence_bytes=G,
             candidate_total_memory_bytes=0,candidate_disk_bytes=0,fits=True,
             combined_host_and_periodic_memory_reserve_bytes=55*G,
             required_hard_memory_bytes=hard,required_remaining_memory_bytes=growth,
             host_total_memory_bytes=900*G,available_memory_bytes=700*G,
             required_disk_bytes=610*G,available_disk_bytes=1300*G)
    census['capacity']=cap
    fit=dict(registered_controller_227=None, owners=sorted(owners), guards=sorted(v['unit'] for v in guards.values()),
             held_mounts={'static':dict(active=False,application_ram_bytes=26*G)},auxiliary={},
             held_and_auxiliary_ram_bytes=26*G,ram_bytes=ram,persistent_bytes=disk,extra_266_disk=0,
             margins=dict(hard_ram=900*G-hard-ram-26*G,available_ram=700*G-growth-ram-26*G,disk=690*G-disk),
             cpus=[0,1],siblings=[64,65])
    return census,fit,REPORT,claims.__getitem__,{0,1},ram,disk


class Placement(unittest.TestCase):
    def test_all_five_placements_before_and_after_the_230_handoff(self):
        for operation in ('worker','finish','copy','parent','readback'):
            for phase in ('replay','verify','drained'):
                with self.subTest(operation=operation,phase=phase):
                    args=synthetic(operation,phase)
                    self.assertIs(F['check_fit'](*args),args[1])

    def test_recorded_projection_cannot_create_headroom(self):
        args=synthetic('worker','replay')
        c,f=args[:2]
        ctrl=recorded(F['CONTROLLER'],'44',1)['systemd']
        c['checkpoint_227_controllers']=[ctrl]
        c['capacity']['checkpoint_227_controller_memory_bytes']=G
        f.update(registered_controller_227={'simulated': True},owners=sorted([*f['owners'],F['CONTROLLER']]))
        self.assertIs(F['check_fit'](*args),f)
        for cpus in ('0','1','64','65','60-65','57,64'):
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
            lambda c,f:c['periodic_guards']['230'].update(timer='wrong.timer'),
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
