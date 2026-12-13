"""Offline tests for the extended E229 release. No external command is invoked."""
from pathlib import Path
from types import SimpleNamespace
import ast
import copy
import hashlib
import json
import re
import runpy
import unittest
import unittest.mock

HERE=Path(__file__).resolve().parent
CTRL=runpy.run_path(str(HERE/'source_map.py'))
L=runpy.run_path(str(HERE/'launch.py'))
V=runpy.run_path(str(HERE/'verify_private.py'))
P=runpy.run_path(str(HERE/'prepare_verification.py'))
A=runpy.run_path(str(HERE/'install_verification.py'))
D=runpy.run_path(str(HERE/'strict_prefix.py'))
def document(name):return json.loads((HERE/'prepared'/name).read_bytes())
def digest(data):return hashlib.sha256(data).hexdigest()
PROFILE=document('profile.json')
PREFLIGHT=document('preflight.json')
ALIASES=document('aliases.json')['paths']
SELECTORS=document('control-selectors.json')
MANIFEST=document('source-manifest.json')

def bad(test,fn,*args):
    with test.assertRaises((AssertionError,ValueError,KeyError,TypeError)):fn(*args)


class Placement(unittest.TestCase):
    def test_owner_and_placement_envelopes(self):
        self.assertEqual(L['UNIT'],PROFILE['unit'])
        self.assertEqual(L['ROOT'],Path(PROFILE['run_root']))
        self.assertEqual(L['STATE'],Path(PROFILE['state_root']))
        self.assertEqual(L['PROFILE'],PREFLIGHT['profile'])
        self.assertEqual(L['PREFLIGHT'],MANIFEST['preflight'])
        self.assertEqual(L['STARTUP']['sha256'],digest((HERE/'disk_startup.py').read_bytes()))
        self.assertEqual(PROFILE['last_slot'],V['END'])
        self.assertEqual(PROFILE['expected_terminal_blockhash'],V['LAST_HASH'])
        self.assertEqual(PROFILE['expected_terminal_accounts_hash'],V['ACCOUNTS'])
        self.assertEqual(PROFILE['guard_timer'],L['GUARD']+'.timer')
        self.assertEqual(PROFILE['terminal_unit'],L['TERMINAL'])
        self.assertEqual(PROFILE['properties']['AllowedCPUs'],'0-5')
        self.assertEqual(PROFILE['properties']['RuntimeMaxSec'],'14400')
        self.assertEqual(PROFILE['guard_cpu'],6)
        self.assertEqual(PROFILE['terminal_cpu'],7)
        self.assertEqual(PROFILE['placement_home_bytes'],(394<<30)+(128<<20))
        self.assertEqual(PROFILE['total_candidate_hard_memory_bytes'],(195<<30)+(512<<20))
        self.assertEqual(PROFILE['strict_overlap_required']['raw_write_end_exclusive'],114874997569)
        self.assertEqual(PROFILE['retained_checkpoints'][1],PROFILE['strict_overlap_required']['checkpoint'])
        self.assertEqual(PROFILE['causal_repairs_preserved'],[98979572,98981869,98984299,98985338,98989414,98989675])
        self.assertEqual(PROFILE['required_signed_repair_count'],21)
        for k in ('publication_authorized','production_admitted','strict_overlap_verified',
                  'replay_admitted','control_enrollment_qualified','resource_envelope_pending'):
            self.assertIs(PROFILE[k],False,k)

    def test_prior_failure_cannot_be_reassigned(self):
        checks=[]
        def drained(unit,criteria=None): checks.append((unit,criteria))
        ops=dict(drained=drained,props=lambda *_:dict(ActiveState='inactive',Job=''))
        old=dict(unit='horizon-qualify-229-98994104-bank98989414-disk-v1.service',invocation_id='c5853b1f687442e3a5a812c4a9e09010',
                 state='failed-needs-repair',guard_drained=True,producer_drained=True,private_output=None,publication_authorized=False)
        L['require_fifth_drain'](ops,old)
        self.assertEqual(checks[0],checks[-1])
        self.assertEqual(checks[-1][1]['InvocationID'],old['invocation_id'])
        for k in old:bad(self,L['require_fifth_drain'],ops,dict(old,**{k:0}))
        g=PROFILE['closed_predecessor']['postexit_guard_failure']
        self.assertEqual(g['InvocationID'],'81a804f0c5854ecbb4b735f7aaf5f8d0')
        self.assertEqual(g['Id'],L['PREDECESSOR_GUARD']+'.service')
        self.assertEqual((g['ActiveState'],g['ControlGroup'],g['MainPID']),('failed','','0'))
        self.assertNotIn('reset-failed',(HERE/'launch.py').read_text())

    def test_guarded_floor(self):
        focused=dict(profile=L['PROFILE'],preflight=L['PREFLIGHT'],exclusive_online_cpus=PROFILE['exclusive_cpus'],
                     workspace_filesystem='ext4',kernel_filesystem_quota=False,sampled_tree_cap_bytes=384<<30,
                     filesystem_guard_sampling_allowance_bytes=10<<30,minimum_free_bytes=(128<<20)+100,
                     **{k:PROFILE[k] for k in ('predecessor_terminal','predecessor_poh_drain','bootstrap_bank_witness')})
        cap=dict(fits=True,protected_226_suffix_state='verified-closed',candidate_disk_bytes=PROFILE['placement_home_bytes'],
                 candidate_total_memory_bytes=PROFILE['total_candidate_hard_memory_bytes'],guard_floor_bytes=314,
                 protected_existing_disk_bytes=414)
        quote=dict(schema='foundation-epoch229-99001853-retained-disk-roster-v1',admission_issued=False,
                   focused_229_quote=focused,capacity=cap)
        self.assertEqual(L['protected_floor'](quote,PROFILE),focused['minimum_free_bytes'])
        for kind in ('capacity','focused_229_quote'):
            for field in quote[kind]:
                row=copy.deepcopy(quote)
                row[kind][field]=None
                bad(self,L['protected_floor'],row,PROFILE)

    def test_typed_timer_deadline(self):
        timer=PROFILE['guard_timer']
        active=dict(Id=timer,ActiveState='active',Triggers=L['GUARD']+'.service',InvocationID='a'*32)
        clock=SimpleNamespace(monotonic_ns=lambda:10_000_000_000)
        def test(outputs,prior=active,second=active):
            native=SimpleNamespace(HEX_INVOCATION=re.compile('[0-9a-f]{32}'),require_guard_timer=lambda *_:second)
            m=runpy.run_path(str(HERE/'timer_deadline.py'),init_globals={'GUARD_TIMER':timer,'native':native,'time':clock})
            with unittest.mock.patch('subprocess.check_output',side_effect=outputs) as get:
                result=m['timer_deadline'](timer,prior,{}, {})
                self.assertEqual(get.call_count,2)
                self.assertEqual(get.call_args.args[0][-2:],['org.freedesktop.systemd1.Timer','NextElapseUSecMonotonic'])
                self.assertTrue(get.call_args.args[0][-3].endswith('horizon_2d229_2d99001853_2dretained_2ddisk_2dprotective_2dv1_2etimer'))
                return result
        pair=['t 14999000\n']*2
        self.assertEqual(test(pair),dict(timer_invocation='a'*32,observed_monotonic_usec=10000000,next_elapse_monotonic_usec=14999000))
        for v in ('s 14999000','t infinity','14999000','t 14999000 after','t 10000000','t 16000001','t 0','t 18446744073709551615'):
            bad(self,test,[v,v])
        bad(self,test,[pair[0],'t 15000000'])
        for k in active:
            bad(self,test,pair,dict(active,**{k:'foreign'}))
            bad(self,test,pair,active,dict(active,**{k:'foreign'}))

    def test_sequential_watcher(self):
        watcher=dict(unit=L['TERMINAL'],watcher=dict(InvocationID='e'*32,MainPID='42'))
        owner=dict(watcher['watcher'],AllowedCPUs='7',MemoryMax=str(2<<30),MemorySwapMax='0',ActiveState='active',
                   ControlGroup='/system.slice/'+L['TERMINAL'])
        owners={L['TERMINAL']:owner,'peer':dict(AllowedCPUs='20-23')}
        self.assertEqual(A['sequential_owner'](owners,{},watcher),owner)
        for field in owner:
            wrong=dict(owners);wrong[L['TERMINAL']]=dict(owner,**{field:'bad'})
            bad(self,A['sequential_owner'],wrong,{},watcher)
        for cpu in ('7','71','6-8','36 71'):
            conflict=dict(peer=dict(AllowedCPUs=cpu))
            bad(self,A['sequential_owner'],owners|conflict,{},watcher)
            bad(self,A['sequential_owner'],owners,conflict,watcher)
        units=P['render']('a'*64)
        self.assertIn('OnSuccess='+V['DISPATCH'],units['terminal-onsuccess.conf'])
        self.assertIn('After='+L['TERMINAL'],units[V['DISPATCH']])
        self.assertIn('AllowedCPUs=7',units[V['COLLECTION']])
        self.assertEqual(L['TERMINAL'],V['WATCHER'])
        self.assertEqual(V['STATE'],D['VERIFY'])

    def test_staging_members(self):
        for section,count in (('runtime',28),('assets',4)):
            obj=document(section+'-deployment-plan.json')
            self.assertEqual(len(obj['members']),count)
            self.assertEqual(len({m['name'] for m in obj['members']}),count)
            for m in obj['members']:
                self.assertEqual(m['mode'],0o444)
                if not Path(m['source']).is_absolute():
                    self.assertEqual(m['sha256'],digest((HERE/m['source']).read_bytes()))
                elif m['name'] in ('fixture-qualified-candidate-profile.json','startup-prerequisites.json'):
                    key='namespace_candidate' if m['name'].startswith('fixture') else 'startup_prerequisites'
                    self.assertEqual(dict(path=m['source'],sha256=m['sha256']),PROFILE[key])
                    self.assertEqual(PROFILE[key],PREFLIGHT[key])
                elif m['name']=='finalized-census-2.json':
                    self.assertEqual(m['sha256'],PROFILE['finalized_census_segments'][2]['sha256'])
                else:
                    self.assertIn('/horizon229-98994104-bank98989675-disk-v1/',m['source'])
        for name,expected in MANIFEST['operators'].items():
            self.assertEqual(digest((HERE/name).read_bytes()),expected,name)
        self.assertEqual(digest((HERE/'prepared/aliases.json').read_bytes()),V['ALIAS_DIGEST'])
        self.assertIn(digest((HERE/'seal_dispatch.py').read_bytes()),(HERE/'prepare_verification.py').read_text())

if __name__=='__main__':unittest.main()
