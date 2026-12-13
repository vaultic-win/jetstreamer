"""Offline source and synthetic tests. Approved records need explicit named-file access."""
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
HEADERS=E['DIAGNOSTIC']['headers']
SIM=runpy.run_path(str(HERE/'test_alternate_headers.py'))
F=E['ALT']
def simulated():
    files,docs,rec=SIM['synthetic']()
    receipt=F['assemble'](files,docs,SIM['U2'],rec,SIM['START'],SIM['END'])
    target=E['pin'](F['ROOT']/'retrieval.json',F['sha'](F['encode'](receipt)))
    result=dict(invocation_id=SIM['U2'],retrieval=target,summary=receipt['summary'],records=files['files'],
                drain=E['pin'](E['AUDIT']/'212-alternate-finality-owner-dec13-v1/drain.json','a'*64))
    return result
ALT=simulated()
RECIPES=E['recipes'](TREE,ALT)

G=1<<30


def pin(path):
    return dict(path=str(path),sha256='1'*64)


def transcript(step):
    return '\n'.join('test '+name+' ... ok' for name in step['required_selectors'])+(
        f"\ntest result: ok. {step['required_passed']} passed; 0 failed; {step['required_ignored']} ignored; 0 measured; 0 filtered out;")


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

    def test_permit_binding(self):
        name=E['UNITS']['verify']
        owner=dict(Id=name,MainPID='50',InvocationID='1'*32,ControlGroup='/system.slice/'+name,ActiveState='active')
        ns=dict(device=50,inode=25)
        permit=dict(unit=name,admission=pin('/admission'),owner=owner,start_ticks=700,private_namespace=ns,authorized=120)
        args=[name,50,700,'1'*32,ns,pin('/admission'),120.1]
        A['permit_fields'](permit,*args)
        for k,value in enumerate([E['UNIT'],51,701,'2'*32,dict(device=50,inode=26),pin('/foreign'),135]):
            changed=list(args)
            changed[k]=value
            with self.assertRaises(AssertionError):A['permit_fields'](permit,*changed)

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

    def test_admission_is_exact_alternate_only(self):
        spec=dict(mode='verify',tree=TREE,recipes=RECIPES,headers=HEADERS,alternate=ALT)
        self.assertEqual(A['commands'](spec),RECIPES['build']['commands'])
        for change in [lambda x:x.update(mode='compare'),lambda x:x.update(mode='build'),
                       lambda x:x['alternate']['retrieval'].update(sha256='0'*64),
                       lambda x:x['recipes']['build']['commands'][-1]['argv'].__setitem__(1,'qualify')]:
            bad=deepcopy(spec)
            change(bad)
            with self.assertRaises(AssertionError):A['commands'](bad)
        self.assertEqual(C['PHYSICAL'],{20,21,84,85})
        for value in ('PrivateNetwork=yes','MemoryMax=1073741824','MemorySwapMax=0','AllowedCPUs=20-21',
                      'RuntimeMaxSec=120','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only'):
            self.assertIn(value,Q['properties']())
        self.assertEqual((C['RAM'],C['DISK'],C['LIMIT'],C['CUSTODY']),(1<<30,128<<20,120,90))
        self.assertNotIn('epoch212_after91692166_compare',str(E['BUILD']))
        self.assertNotIn(E['BUILD'],E['PRIOR']['KITS'].values())
        self.assertNotIn(E['UNITS']['verify'],E['PRIOR']['UNITS'].values())

    def test_source_equivalence_and_exact_vectors(self):
        old=E['PRIOR']['recipes'](TREE)['build']
        new=RECIPES['build']
        self.assertEqual(old['rustc'],new['rustc'])
        self.assertEqual(old['dependencies'],new['dependencies'])
        self.assertEqual(old['cwd'],new['cwd'])
        for orig,current in [(0,0),(3,5)]:
            first=old['commands'][orig]['argv']
            second=new['commands'][current]['argv']
            inverse=[old['source']['path'] if x==new['source']['path'] else x for x in second]
            inverse[-1]=str(E['ORIGINAL']/'output'/Path(inverse[-1]).name)
            self.assertEqual(inverse,first)
        self.assertEqual(new['commands'][1]['required_selectors'][:14],old['commands'][1]['required_selectors'])
        self.assertEqual(new['commands'][2]['required_selectors'],old['commands'][2]['required_selectors'])
        self.assertEqual(new['commands'][3]['required_selectors'],['tests::genuine_comparison_failed_and_drained'])
        self.assertEqual(new['commands'][1]['required_passed'],23)
        self.assertEqual(new['commands'][1]['required_ignored'],3)
        new_rust=Path(new['source']['path']).read_text()
        old_rust=Path(old['source']['path']).read_text()
        self.assertEqual(new_rust[new_rust.index('#![recursion_limit'):new_rust.index('const LAST:')].strip(),
                         old_rust[old_rust.index('#![recursion_limit'):old_rust.index('fn qualify(')].strip())
        old_tests=old_rust[old_rust.index('#[cfg(test)]'):].rstrip()[:-1].rstrip()
        self.assertIn(old_tests,new_rust)
        self.assertNotIn('fn qualify(',new_rust)
        self.assertEqual((HERE/'fit.py').read_bytes(),(HERE.with_name('epoch212_after91692166_compare')/'fit.py').read_bytes())
        diag=HERE.with_name('epoch212_three_compact_v1060')
        donor=runpy.run_path(str(diag/'compare.py'))
        vectors=donor['recipes'](TREE,HEADERS)['build']
        rust=Path(vectors['source']['path']).read_text()
        self.assertEqual(rust[rust.index('#![recursion_limit'):rust.index('fn diagnose(')].strip(),
                         new_rust[new_rust.index('#![recursion_limit'):new_rust.index('const DIAG_DIR:')].strip())
        self.assertIn(rust[rust.index('#[cfg(test)]'):].strip()[:-1].strip(),new_rust)
        self.assertEqual(vectors['dependencies'],new['dependencies'])
        self.assertEqual(vectors['commands'][1]['required_selectors'],new['commands'][1]['required_selectors'][:18])
        self.assertEqual([v['required_selectors'] for v in vectors['commands'][2:4]],
                         [v['required_selectors'] for v in new['commands'][2:4]])
        self.assertIn(E['ALT_SHA'],new_rust)
        self.assertIn(E['RELEASE'],new_rust)
        for r in E['DIAGNOSTIC'].values():
            self.assertIn(r['sha256'],new_rust)
        for r in E['FAILURES'].values():
            if r!=E['FAILURES']['build_drain']:
                self.assertIn(r['sha256'],new_rust)

    def test_build_gate_rejects_wrong_command_results(self):
        commands=deepcopy(RECIPES['build']['commands'])
        output=E['BUILD']/'output'
        fake=pin(output/'original-comparison.json')
        rows=[dict(phase=c['phase'],argv=c['argv'],exit_code=0,
               stdout=transcript(c) if 'required_passed' in c else '') for c in commands]
        rows[-1]['stdout']=json.dumps(fake)
        model=dict(schema='foundation-e212-alternate-finality-bounded-v1',mode='verify',unit=E['UNITS']['verify'],
                   source=pin('/unused/sources.json'),source_sha256=E['SOURCE_SHA'],rpc=E['RPC'],headers=HEADERS,
                   original_failure=E['FAILURES'],tests_passed=True,physically_drained=True,comparison_completed=True,alternate=ALT,prior_diagnostic=E['DIAGNOSTIC'],
                   classification=E['RESULT'],proposal=fake,invocation_id='a'*32,pid1_success='s=test',
                   artifact=pin(output/'source'),depfiles={'source-tests.d':{},'source.d':{}},
                   commands=commands,command_results=rows,normal_test_count=23,ignored_selected_count=3,
                   **dict.fromkeys(E['FALSE'],False))
        verify=lambda v:E['accepted_build'](v,dict(recipes=RECIPES,headers=HEADERS,alternate=ALT))
        verify(model)
        for key in E['FALSE']:
            with self.assertRaises(AssertionError):verify(dict(model,**{key:True}))
        for change in [lambda d:d.update(invocation_id='0'*32),lambda d:d.update(physically_drained=False),
                       lambda d:d.update(classification='accepted'),lambda d:d.update(ignored_selected_count=1),
                       lambda d:d['commands'][2]['argv'].remove('--ignored'),
                       lambda d:d['command_results'][3].update(stdout=''),
                       lambda d:d['command_results'][-1].update(stdout='{}'),
                       lambda d:d['command_results'][4].update(exit_code=1),
                       lambda d:d['original_failure'].pop('launch'),lambda d:d['headers'].update(sha256='b'*64),
                       lambda d:d['prior_diagnostic'].pop('drain'),lambda d:d['alternate'].pop('summary')]:
            bad=deepcopy(model)
            change(bad)
            with self.assertRaises(AssertionError):verify(bad)


    def test_owner_link_and_drift(self):
        checked=dict(ALT,release_sha256=E['RELEASE'])
        owner=dict(schema='foundation-212-headers-exit-v1',invocation_id=ALT['invocation_id'],
            report=ALT['retrieval'],pid1_success='s=cursor',summary=ALT['summary'],
            original_pid_drained=True,cgroup_drained=True)
        E['owner_proof'](owner,ALT['retrieval'],checked)
        for k in owner:
            with self.assertRaises((AssertionError,AttributeError)):
                E['owner_proof'](dict(owner,**{k:None}),ALT['retrieval'],checked)
        for wrong in ['sibling.json','../drain.json','x/drain.json']:
            with self.assertRaises(AssertionError):
                E['drain_name'](E['pin'](E['AUDIT']/wrong,'4'*64))

    def test_bound_kit_and_continuation_metadata(self):
        self.assertEqual((HERE/'fit.py').read_bytes(),(HERE.with_name('epoch212_three_compact_v1060')/'fit.py').read_bytes())
        for name in ['prior_compare.py','capture.py','operator_io.py','peer229.py']:
            self.assertEqual(H['reference'](H['member'](name))['sha256'],H['SHARED'][name][1])
        self.assertEqual(F['release'](),E['RELEASE'])
        self.assertEqual(E['digest']((HERE/'alternate_headers.py').read_bytes()),E['ALT_SHA'])
        self.assertEqual(E['UNITS']['verify'],'qa-foundation-212-after91692166-alternate-finality-dec13-v1.service')
        self.assertTrue(E['BUILD'].name.endswith('alternate-finality-dec13-v1'))
        self.assertNotEqual(ALT['invocation_id'],E['IID'])


@unittest.skipUnless(os.environ.get('E212_APPROVED_FINALITY')=='1','reads the explicitly named old records only')
class Approved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs={name:H['bound'](ref) for name,ref in E['FAILURES'].items()}
        cls.rpc,cls.review=E['rpc_review'](TREE)
        cls.old=E['diagnostic_review'](TREE)
    def test_exact_physical_failure(self):
        E['refusal'](self.docs)
        for edit in [lambda x:x['drain'].update(physical_drain=False),
                     lambda x:x['drain'].update(comparison_accepted=True),
                     lambda x:x['drain']['unclassified'].pop(),
                     lambda x:x['drain']['owner'].update(ControlPID='1'),
                     lambda x:x['drain']['journal'][1].update(EXIT_STATUS='0'),
                     lambda x:x['drain']['journal'][0].update(INVOCATION_ID='f'*32),
                     lambda x:x['drain']['journal'][2].update(UNIT_RESULT='success'),
                     lambda x:x['drain']['journal'][1].update(__MONOTONIC_TIMESTAMP='0'),
                     lambda x:x['failed_command']['command'].update(stdout=''),
                     lambda x:x['accepted_build'].update(invocation_id='0'*32),
                     lambda x:x['exit'].update(exit=0),
                     lambda x:x['launch']['owner'].update(MainPID='1'),
                     lambda x:x['build_drain'].update(pid1_success='')]:
            changed=deepcopy(self.docs)
            edit(changed)
            with self.assertRaises(AssertionError):E['refusal'](changed)


    def test_genuine_diagnostic_and_real_census(self):
        self.assertEqual((self.review['files'],self.review['bytes']),(127,620273))
        whole=E['combined'](TREE,BASIS,self.rpc)
        self.assertEqual(len(whole),74100)
        self.assertEqual(len([s for s in whole if 91691175<s<=91692166]),856)
        self.assertEqual(whole & set(range(91691171,91691180)),set(range(91691171,91691180)))
        self.assertEqual(self.old['existing_exclusions'],E['PRIOR_SLOTS'])
        self.assertEqual(self.old['new_compact_only_slots'],E['GAPS'])
        self.assertEqual(self.old['alternate_slots_requiring_independent_finality'],F['SLOTS'])
        self.assertEqual(self.old['basis']['sha256'],E['POLICY']['basis.json'])
        self.assertEqual(len(self.old['source_refs']),203)

    def test_in_memory_spec_and_render(self):
        from unittest.mock import patch
        fn=M['spec_for']
        with patch.dict(fn.__globals__['C'],alternate_review=lambda receipt,drain:ALT):
            spec=fn(TREE,'verify',P['HISTORY'],'f'*40,ALT['retrieval']['sha256'],ALT['drain'])
        self.assertEqual(spec['alternate'],ALT)
        self.assertEqual(spec['capture'],self.review)
        self.assertEqual(spec['headers'],HEADERS)
        self.assertEqual(spec['prior_diagnostic'],E['DIAGNOSTIC'])
        self.assertEqual(spec['recipes'],RECIPES)
        bodies,review=M['render'](spec,Path('/not-created'))
        plan=json.loads(bodies['deployment-plan.json'])
        self.assertEqual(review['plan_sha256'],E['digest'](bodies['deployment-plan.json']))
        self.assertEqual(plan['destination'],str(E['BUILD']))
        self.assertEqual(len(plan['members']),13)
        self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
        for member in plan['members']:
            self.assertEqual(member['sha256'],E['digest'](bodies[member['name']]))
            self.assertEqual(member['mode'],0o444)
        self.assertFalse(review['source_qualified'] or review['publication_authorized'] or review['compiler_started'])
        with patch.dict(H['prior'].__globals__['C'],alternate_review=lambda receipt,drain:ALT):
            H['prior'](spec)
            for k in ['prior_diagnostic','headers','capture','alternate','original_failure','header_observations']:
                with self.assertRaises((AssertionError,TypeError)):H['prior'](dict(spec,**{k:None}))

    def test_proof_binds_actual_gap_to_correct_alternate(self):
        old=self.old
        refs=[*E['DIAGNOSTIC'].values(),*E['FAILURES'].values(),ALT['retrieval'],ALT['drain'],*ALT['records']]
        proof=[]
        for i,j in enumerate([0,2,1]):
            row=old['candidates'][i]
            t=row['slot_index_trace']
            edge=ALT['summary'][j]
            key,=[v for v in row['same_cid_query_keys_in_full_epoch'] if v['query_slot']==edge['slot']]
            proof.append(dict(query_slot=row['query_slot'],matching_key=edge['slot'],bucket=t['bucket_number'],
                row=t['matched']['row_offset'],full_hashes=[t['full_hash'],key['full_hash']],truncated_hash=t['truncated_hash'],
                width_bytes=3,cid_hex=t['matched']['cid_hex'],section=row['cid_index_trace']['section'],
                independent_gap=row['independent_header_observation'],independent_alternate=edge,payload_read=False))
        value=dict(classification=E['RESULT'],**dict.fromkeys(E['FALSE'],False),car_payload_decoded=False,
            diagnostic_reproduced=True,prior_diagnostic=E['DIAGNOSTIC'],original_refusal=old['original_refusal'],
            alternate_finality=ALT,collision_search_range=[91584000,92015999],collision_search_positions=432000,
            prior_exclusions_preserved=True,prior_exclusions=E['PRIOR_SLOTS'],all_exclusions=E['PRIOR_SLOTS']+E['GAPS'],
            compact_only_new=E['GAPS'],unresolved_compact_candidates=[],independent_collision_proofs=proof,
            source_refs={**old['source_refs'],**{r['path']:r['sha256'] for r in refs}})
        check=lambda v:E['evidence_bindings'](v,old,ALT)
        check(value)
        for k in E['FALSE']:
            with self.assertRaises(AssertionError):check(dict(value,**{k:True}))
        for change in [lambda d:d['independent_collision_proofs'].reverse(),
                       lambda d:d['independent_collision_proofs'][0].update(matching_key=91862028),
                       lambda d:d['independent_collision_proofs'][1]['full_hashes'].reverse(),
                       lambda d:d['independent_collision_proofs'][2]['section'].update(length=123),
                       lambda d:d['independent_collision_proofs'][2]['independent_alternate'].update(bridge=False),
                       lambda d:d['all_exclusions'].append(91691175),lambda d:d['prior_exclusions'].pop(),
                       lambda d:d['compact_only_new'].pop(),lambda d:d['prior_diagnostic'].pop('accepted'),
                       lambda d:d.update(collision_search_positions=84913),lambda d:d.update(car_payload_decoded=True),
                       lambda d:d['source_refs'].pop(ALT['drain']['path'])]:
            bad=deepcopy(value)
            change(bad)
            with self.assertRaises((AssertionError,KeyError)):check(bad)


if __name__=='__main__':
    unittest.main()
