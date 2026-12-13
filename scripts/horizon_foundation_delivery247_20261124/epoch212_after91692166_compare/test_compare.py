"""Offline source and synthetic tests. The two RPC tests require explicit named-file access."""
from pathlib import Path
import ast
from copy import deepcopy
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
Q=runpy.run_path(str(HERE/'qualify.py'))
M=runpy.run_path(str(HERE/'prepare.py'))
E,H,P,C,A=(Q[k] for k in ('E','H','P','C','A'))
HIST=json.loads((TREE/E['PACKAGE']/'v5b-history.json').read_bytes())
BASIS=json.loads((TREE/E['PACKAGE']/'basis.json').read_bytes())
PRIOR=HERE.with_name('epoch212_91692166_retained_retry_v2')
RECIPES=E['recipes'](TREE)
G=1<<30


def pin(path):
    return dict(path=str(path),sha256='1'*64)


def transcript(step):
    return '\n'.join('test '+name+' ... ok' for name in step['required_selectors'])+(
        f"\ntest result: ok. {step['required_passed']} passed; 0 failed; {step['required_ignored']} ignored; 0 measured; 0 filtered out;")


def dummy_build():
    commands=deepcopy(RECIPES['build']['commands'])
    return dict(mode='build',unit=E['UNITS']['build'],schema='foundation-e212-after91692166-source-bounded-v1',
        source_sha256=E['SOURCE_SHA'],rpc=E['RPC'],tests_passed=True,physically_drained=True,
        authenticated_gcs_checked=False,original_index_comparison=False,proposal=None,compiler_acceptance=None,
        source_qualified=False,publication_authorized=False,replay_admitted=False,invocation_id='1'*32,
        artifact=pin(E['BUILD']/'output/source'),commands=commands,pid1_success='s=fixture',
        depfiles={'source.d':None,'source-tests.d':None},normal_test_count=14,ignored_selected_count=1,
        command_results=[dict(phase=step['phase'],argv=step['argv'],exit_code=0,
                              stdout=transcript(step) if 'required_passed' in step else '') for step in commands])


def packet_for(rpc):
    p,b,r=BASIS['prefix'],BASIS['prior'],BASIS['references']
    headers={k:v['result'] for k,v in rpc['boundaries'].items()}
    slots=E['SUMMARY']['checkpoint_block_counts']
    new={slot:dict(slot=int(slot),accounts_hash=BASIS['gcs_metadata_candidates']['checkpoint-'+slot]['name'].split('-')[-1].split('.')[0],
                   last_blockhash=headers[slot]['blockhash'],block_height=headers[slot]['blockHeight'],
                   native_ten_field_tuple_observed=False) for slot in slots}
    closed=dict(terminal=r['terminal'],full_poh=r['full_poh'],strict_overlap=r['strict'],
        completion=r['verification_completion'],drain=r['verification'],collector=r['collector_closure'],
        launch=r['verification_launch'],admission=r['verification_admission'],watcher=pin('/watcher'),pid1_exit=pin('/exit'))
    refs=[*r.values(),*closed.values(),E['RPC'],p['finalized_bitmap'],p['checkpoint_names'],p['source_rows'],
          p['manifest'],b['held_inputs'][2],b['bootstrap_custody'],b['bootstrap_bank_witness']]
    refs.extend(pair[k] for pair in [*rpc['pages'],*rpc['boundaries'].values()] for k in ('request','response'))
    out=E['COMPARE']/'output'
    return dict(schema='foundation-212-after91692166-original-comparison-v1',source_qualified=False,
        authenticated_gcs_checked=False,successor_native_ready=False,successor_full_poh_verified=False,
        successor_strict_overlap_verified=False,replay_admitted=False,publication_authorized=False,
        raw_write_translation=False,original_index_full_presence_verified=True,original_suffix_sections_verified=True,
        held_input_identities_rechecked=True,predecessor_full_poh_verified=True,predecessor_strict_overlap_verified=True,
        predecessor_collector_reconciled=True,predecessor_pid1_and_physical_closure_verified=True,
        strict_all_record_fields_required=True,epoch=212,bootstrap_slot=91635541,first_slot=91635542,last_slot=91720454,
        source_bounds=[91635542,91720454],new_bounds=[91692167,91720454],profile=r['profile'],registration=r['launch'],
        held_bank=b['bootstrap_bank_witness'],held_bootstrap=b['bootstrap_custody'],capture=E['RPC'],rpc_summary=rpc['summary'],
        summary=dict(rpc['summary'],index_comparison_pending=False),headers=headers,
        full_blocks=74100,full_positions=84913,full_skips=10813,new_blocks=24700,new_skips=3588,new_positions=28288,
        target_blockhash=headers['91720454']['blockhash'],all_exclusions=p['exclusions'],compact_only_new=[],
        unresolved_compact_candidates=[],compact_correction=p['compact_correction'],checkpoint_obligations=p['checkpoint_obligations'],
        prior_failed_guard_after_exit=b['guard_after_producer'],held_inputs=b['held_inputs'],closed_predecessor=closed,
        source_refs={x['path']:x['sha256'] for x in refs},verified_archive=p['archive'],verified_manifest=p['manifest'],
        snapshot_payload_bytes_to_transfer=0,future_strict_blocks=49400,future_strict_positions=56625,
        future_strict_skips=7225,future_strict_raw_range=dict(start=92024232604,end_exclusive=92150856689),
        new_checkpoint_requirements=new,terminal_accounts_hash=new['91720454']['accounts_hash'],
        finalized_bitmap=dict(path=str(out/'finalized.bits'),sha256=E['BITS']),
        checkpoint_names=dict(path=str(out/'epoch-hashes.txt'),sha256=E['NAMES']),
        source_rows=pin(out/'compact-candidates.json'))


class Offline(unittest.TestCase):
    def test_exact_pricing_and_current_owners(self):
        source=(HERE.parent/H['PRICING'][0]).read_bytes()
        self.assertEqual(H['pricing_source'](source),(HERE/'fit.py').read_bytes())
        self.assertEqual(P['HISTORY'],HIST['completion'])
        self.assertEqual(P['REGS']['227'],HIST['registration227'])
        self.assertEqual(P['RELEASE'],HIST['native_release'])
        self.assertEqual(P['ACCEPTED'],HIST['builds'])
        for e in ('229','231'):
            self.assertEqual(P['REGS'][e],HIST['registrations'][e]['registration'])
            self.assertEqual(P['WATCH'][e],HIST['registrations'][e]['watcher'])
        for key,(_,expected) in H['SHARED'].items():
            self.assertEqual(E['digest'](H['member'](key).read_bytes()),expected)
        def body(file,name):
            return ast.dump(next(f for f in ast.parse(file.read_bytes()).body if getattr(f,'name',None)==name))
        self.assertEqual(body(HERE/'qualify.py','still_current'),
                         body(HERE.parent/Path(H['PRICING'][0]).with_name('admit.py'),'still_current'))

    def test_old_cut_and_aged_census(self):
        report=dict(deadline=1900,sample=100)
        census=dict(recorded_unix_seconds=1600)
        P['fresh'](census,report,1689.99)
        for now in (1599,1690,1800):
            with self.assertRaises(AssertionError):P['fresh'](census,report,now)
        census['recorded_unix_seconds']=1690
        with self.assertRaises(AssertionError):P['fresh'](census,report,1690)

    def test_compiler_tests_actual_gate(self):
        ok=dummy_build()
        check=lambda doc:E['accepted_build'](doc,dict(recipes=RECIPES))
        check(ok)
        for edit in [lambda x:x.update(pid1_success=''),lambda x:x.update(invocation_id='0'*32),
                     lambda x:x.update(authenticated_gcs_checked=True),lambda x:x.update(source_qualified=True),
                     lambda x:x.update(physically_drained=False),lambda x:x['commands'][2]['argv'].remove('--ignored'),
                     lambda x:x['command_results'][2].update(stdout=''),lambda x:x['command_results'][0].update(exit_code=1),
                     lambda x:x['command_results'][1].update(stdout=x['command_results'][1]['stdout'].replace('ok','failed',1)),
                     lambda x:x['command_results'][2].update(stdout=x['command_results'][2]['stdout']+'\ntest other ... ok'),
                     lambda x:x['depfiles'].pop('source.d')]:
            bad=deepcopy(ok)
            edit(bad)
            with self.assertRaises(AssertionError):check(bad)

    def test_scope_has_no_gcs_or_short_invocation(self):
        steps=A['commands'](dict(mode='compare',recipes=RECIPES))
        self.assertEqual(len(steps),1)
        self.assertEqual(steps[0]['argv'][1:5],['compare',str(TREE/E['PACKAGE']/'basis.json'),'91720454',E['RPC']['sha256']])
        for bad in ('qualify','launch',''):
            with self.assertRaises(AssertionError):A['commands'](dict(mode=bad,recipes=RECIPES))
        for index,new in [(1,'qualify'),(4,'0'*64)]:
            rec=deepcopy(RECIPES)
            rec['compare']['argv'][index]=new
            with self.assertRaises(AssertionError):A['commands'](dict(mode='compare',recipes=rec))
        self.assertIn('PrivateNetwork=yes',Q['properties']())
        self.assertIn('MemorySwapMax=0',Q['properties']())
        self.assertIn('AllowedCPUs=20-21',Q['properties']())
        self.assertEqual(C['PHYSICAL'],{20,21,84,85})

    def test_permit_binding(self):
        name=E['UNITS']['build']
        owner=dict(Id=name,MainPID='50',InvocationID='1'*32,ControlGroup='/system.slice/'+name,ActiveState='active')
        ns=dict(device=50,inode=25)
        permit=dict(unit=name,admission=pin('/admission'),owner=owner,start_ticks=700,private_namespace=ns,authorized=120)
        args=[name,50,700,'1'*32,ns,pin('/admission'),120.1]
        A['permit_fields'](permit,*args)
        for k,value in enumerate([E['UNITS']['compare'],51,701,'2'*32,dict(device=50,inode=26),pin('/foreign'),135]):
            changed=list(args)
            changed[k]=value
            with self.assertRaises(AssertionError):A['permit_fields'](permit,*changed)

    def test_original_section_bounds(self):
        slots=list(range(91692167,91692167+24700))
        root=61151135096
        rpc=dict(finalized_slots=slots)
        rows=[[n,root+i-1,1,'01711220'+'c'*64] for i,n in enumerate([91692166,*slots])]
        evidence=dict(car_start=root,car_end_exclusive=root+24700,indexed_new_bytes=24700,indexed_full_bytes=32161430836+24700)
        E['require_sections'](evidence,rpc,rows)
        for row,index,value in [(0,0,1),(0,1,root),(1,1,root-1),(1,2,0),(1,2,1<<24),(2,3,'01711220')]:
            old=rows[row][index]
            rows[row][index]=value
            with self.assertRaises(AssertionError):E['require_sections'](evidence,rpc,rows)
            rows[row][index]=old
        with self.assertRaises(AssertionError):E['require_sections'](evidence,rpc,rows[:-1])

    def test_accounting(self):
        controller=dict(Id=P['CTRL'],InvocationID='1'*32,AllowedCPUs='45')
        arb='horizon-upload-256.service'
        entry=dict(memory_current_bytes=5*G,process_start_ticks=99,systemd=dict(
            MainPID='42',InvocationID='a'*32,Id=arb,AllowedCPUs='22-23',MemoryMax=str(32*G),MemorySwapMax='0'))
        report=dict(pinned={arb:dict(pid='42',iid='a'*32,ticks=99)},completion=pin('/done'),fleet=pin('/f'),observer=pin('/o'))
        census=dict(schema='foundation-active-capacity-census-v1',owners={arb:entry},checkpoint_227_controllers=[controller],
            active_delivery_256_launch=P['HAND'],completion=report['completion'],fleet=report['fleet'],observer=report['observer'],
            periodic_guards={k:dict(unit='guard'+k) for k in P['REGS']},publication_authorized=False,
            admission_issued=False,remote_mutations=False,r2_mutations=False,candidate_held=False,verification_handoffs={})
        cap=census['capacity']=dict(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,
            protected_226_suffix_state='verified-closed',checkpoint_227_controller_memory_bytes=G//2,
            active_delivery_256_evidence_bytes=G,combined_host_and_periodic_memory_reserve_bytes=130*G,
            required_hard_memory_bytes=162*G,required_remaining_memory_bytes=157*G,host_total_memory_bytes=1000*G,
            available_memory_bytes=900*G,available_disk_bytes=1500*G,required_disk_bytes=1000*G)
        witness=dict(invocations=['1'*32],cpus=[45],process_start_ticks=77,end_start_ticks=77,boot_id=P['BOOT'],uids=['0']*4)
        holds={'closed':dict(active=False,application_ram_bytes=26*G)}
        fit=dict(auxiliary={},registered_controller_227=witness,held_mounts=holds,held_and_auxiliary_ram_bytes=26*G,
            owners=sorted([arb,P['CTRL']]),guards=['guard227','guard229','guard231'],cpus=C['CPUS'],siblings=[84,85],
            ram_bytes=G,persistent_bytes=128<<20,extra_266_disk=0,
            margins=dict(hard_ram=811*G,available_ram=716*G,disk=500*G-(128<<20)))
        self.assertEqual(P['reconcile'](census,fit,report),fit)
        for record,changes in [(fit,dict(owners=[arb],siblings=[84],held_and_auxiliary_ram_bytes=0,registered_controller_227=None)),
              (witness,dict(invocations=['2'*32],end_start_ticks=76)), (entry['systemd'],dict(AllowedCPUs='85',MemorySwapMax='1')),
              (cap,dict(required_hard_memory_bytes=161*G,required_remaining_memory_bytes=156*G,
                        active_delivery_256_evidence_bytes=0,checkpoint_227_controller_memory_bytes=0,candidate_disk_bytes=1)),
              (fit['margins'],dict(hard_ram=789*G,available_ram=717*G,disk=500*G))]:
            for k,value in changes.items():
                old=record[k]
                record[k]=value
                with self.assertRaises((AssertionError,TypeError)):P['reconcile'](census,fit,report)
                record[k]=old

@unittest.skipUnless(os.environ.get('E212_APPROVED_RPC')=='1','requires explicit RPC metadata access')
class Rpc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rpc,cls.evidence=E['rpc_review'](TREE)

    def test_rpc_files_and_expected_output(self):
        self.assertEqual(self.evidence['files'],127)
        self.assertEqual(self.evidence['bytes'],620273)
        self.assertEqual(self.rpc['boundaries']['91720454']['result']['blockHeight'],81921100)
        bits=bytearray((PRIOR/'finalized.bits').read_bytes()).ljust(10615,b'\x00')
        for slot in self.rpc['finalized_slots']:
            i,j=divmod(slot-91635542,8)
            bits[i]|=1<<j
        self.assertEqual(E['digest'](bits),E['BITS'])
        names=(PRIOR/'epoch-hashes.txt').read_bytes()
        for slot in E['SUMMARY']['checkpoint_block_counts']:
            names+=Path(BASIS['gcs_metadata_candidates']['checkpoint-'+slot]['name']).name.encode()+b'\n'
        self.assertEqual(E['digest'](names),E['NAMES'])
        self.assertEqual(len(names),923)

    def test_render_is_in_memory(self):
        for mode in ('build','compare'):
            spec=M['spec_for'](TREE,mode,P['HISTORY'],'2'*40,None if mode=='build' else 'a'*64)
            raw,review=M['render'](spec,Path('/synthetic/only'))
            self.assertFalse(review['compiler_started'] or review['publication_authorized'])
            self.assertEqual(review['plan_sha256'],E['digest'](raw['deployment-plan.json']))
            plan=json.loads(raw['deployment-plan.json'])
            self.assertEqual(plan['destination'],str(E['KITS'][mode]))
            self.assertEqual(len(plan['members']),10)
            self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
            for r in plan['members']:
                self.assertEqual(r['sha256'],E['digest'](raw[r['name']]))
                self.assertEqual(r['mode'],0o444)
            self.assertEqual(spec['capture'],self.evidence)
            self.assertEqual(spec['ram'],G if mode=='build' else G//2)
            self.assertEqual(spec['disk'],128<<20)
            self.assertEqual(spec['recipes']['build']['cwd'],str(TREE/E['PACKAGE']))

    def test_packet_rejects_foreign_seam_or_qualification(self):
        ok=packet_for(self.rpc)
        E['require_packet'](ok,BASIS,self.rpc)
        for edit in [lambda p:p.update(source_qualified=True),lambda p:p.update(authenticated_gcs_checked=True),
            lambda p:p.update(raw_write_translation=True),lambda p:p.update(publication_authorized=True),
            lambda p:p.update(objects={}),lambda p:p.update(full_blocks=74101),lambda p:p.update(rpc=E['RPC']),
            lambda p:p['all_exclusions'].pop(),lambda p:p['closed_predecessor'].update(strict_overlap=pin('/forged')),
            lambda p:p['new_checkpoint_requirements']['91720454'].update(native_ten_field_tuple_observed=True),
            lambda p:p['source_refs'].pop(E['RPC']['path']),lambda p:p['prior_failed_guard_after_exit'].update(ExecMainStatus='0'),
            lambda p:p['finalized_bitmap'].update(sha256='0'*64),lambda p:p['held_inputs'].pop()]:
            changed=deepcopy(ok)
            edit(changed)
            with self.assertRaises((AssertionError,KeyError)):E['require_packet'](changed,BASIS,self.rpc)


if __name__=='__main__':
    unittest.main()
