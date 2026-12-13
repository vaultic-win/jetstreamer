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
HEADERS=E['pin'](E['CAP']['ROOT']/'retrieval.json','a'*64)
RECIPES=E['recipes'](TREE,HEADERS)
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
        name=E['UNITS']['diagnose']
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

    def test_admission_is_exact_diagnostic_only(self):
        spec=dict(mode='diagnose',tree=TREE,recipes=RECIPES,headers=HEADERS)
        self.assertEqual(A['commands'](spec),RECIPES['build']['commands'])
        for change in [lambda x:x.update(mode='compare'),lambda x:x.update(mode='build'),
                       lambda x:x['headers'].update(sha256='0'*64),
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
        self.assertNotIn(E['UNITS']['diagnose'],E['PRIOR']['UNITS'].values())

    def test_source_equivalence_and_exact_vectors(self):
        old=E['PRIOR']['recipes'](TREE)['build']
        new=RECIPES['build']
        self.assertEqual(old['rustc'],new['rustc'])
        self.assertEqual(old['dependencies'],new['dependencies'])
        self.assertEqual(old['cwd'],new['cwd'])
        for orig,current in [(0,0),(3,4)]:
            first=old['commands'][orig]['argv']
            second=new['commands'][current]['argv']
            inverse=[old['source']['path'] if x==new['source']['path'] else x for x in second]
            inverse[-1]=str(E['ORIGINAL']/'output'/Path(inverse[-1]).name)
            self.assertEqual(inverse,first)
        self.assertEqual(new['commands'][1]['required_selectors'][:14],old['commands'][1]['required_selectors'])
        self.assertEqual(new['commands'][2]['required_selectors'],old['commands'][2]['required_selectors'])
        self.assertEqual(new['commands'][3]['required_selectors'],['tests::genuine_comparison_failed_and_drained'])
        self.assertEqual(new['commands'][1]['required_passed'],18)
        self.assertEqual(new['commands'][1]['required_ignored'],2)
        new_rust=Path(new['source']['path']).read_text()
        old_rust=Path(old['source']['path']).read_text()
        self.assertEqual(new_rust[new_rust.index('#![recursion_limit'):new_rust.index('const LAST:')].strip(),
                         old_rust[old_rust.index('#![recursion_limit'):old_rust.index('fn qualify(')].strip())
        old_tests=old_rust[old_rust.index('#[cfg(test)]'):].rstrip()[:-1].rstrip()
        self.assertIn(old_tests,new_rust)
        self.assertNotIn('fn qualify(',new_rust)
        self.assertEqual((HERE/'fit.py').read_bytes(),(HERE.with_name('epoch212_after91692166_compare')/'fit.py').read_bytes())
        for r in E['FAILURES'].values():
            if r!=E['FAILURES']['build_drain']:
                self.assertIn(r['sha256'],new_rust)

    def test_build_gate_rejects_wrong_command_results(self):
        commands=deepcopy(RECIPES['build']['commands'])
        output=E['BUILD']/'output'
        fake=pin(output/'diagnostic.json')
        rows=[dict(phase=c['phase'],argv=c['argv'],exit_code=0,
               stdout=transcript(c) if 'required_passed' in c else '') for c in commands]
        rows[-1]['stdout']=json.dumps(fake)
        model=dict(schema='foundation-e212-three-compact-bounded-v1',mode='diagnose',unit=E['UNITS']['diagnose'],
                   source=pin('/unused/sources.json'),source_sha256=E['SOURCE_SHA'],rpc=E['RPC'],headers=HEADERS,
                   original_failure=E['FAILURES'],tests_passed=True,physically_drained=True,diagnostic_completed=True,
                   classification='unclassified',proposal=fake,invocation_id='a'*32,pid1_success='s=test',
                   artifact=pin(output/'source'),depfiles={'source-tests.d':{},'source.d':{}},
                   commands=commands,command_results=rows,normal_test_count=18,ignored_selected_count=2,
                   **dict.fromkeys(E['FALSE'],False))
        verify=lambda v:E['accepted_build'](v,dict(recipes=RECIPES,headers=HEADERS))
        verify(model)
        for key in E['FALSE']:
            with self.assertRaises(AssertionError):verify(dict(model,**{key:True}))
        for change in [lambda d:d.update(invocation_id='0'*32),lambda d:d.update(physically_drained=False),
                       lambda d:d.update(classification='accepted'),lambda d:d.update(ignored_selected_count=1),
                       lambda d:d['commands'][2]['argv'].remove('--ignored'),
                       lambda d:d['command_results'][3].update(stdout=''),
                       lambda d:d['command_results'][-1].update(stdout='{}'),
                       lambda d:d['command_results'][4].update(exit_code=1),
                       lambda d:d['original_failure'].pop('launch'),lambda d:d['headers'].update(sha256='b'*64)]:
            bad=deepcopy(model)
            change(bad)
            with self.assertRaises(AssertionError):verify(bad)

    def test_trace_path_and_cid_checks(self):
        key='01711220'+'ab'*32
        a=fake_trace(91699447,key)
        b=fake_trace(None,key)
        E['trace'](a,key,91699447)
        E['trace'](b,key)
        for source,slot in [(a,91699447),(b,None)]:
            for change in [lambda t:t.update(hash_preimage_hex=''),lambda t:t.update(bucket_number=2),
                           lambda t:t.update(hash_width_bytes=2),lambda t:t.update(full_hash=1),
                           lambda t:t['steps'][0].update(tree_index=1),
                           lambda t:t['steps'][0].update(stored_truncated_hash=1),
                           lambda t:t['steps'][0].update(file_offset=40),
                           lambda t:t.update(steps=t['steps']*2)]:
                changed=deepcopy(source)
                change(changed)
                with self.assertRaises(AssertionError):E['trace'](changed,key,slot)
        b['section']['length']=12
        with self.assertRaises(AssertionError):E['trace'](b,key)

    def test_candidate_and_alternate_sets(self):
        summary=E['CAP']['summary'](headers_fixture())
        fake=synthetic_rows(summary)
        check=lambda x:E['require_rows'](x,summary,set())
        check(fake)
        for edit in [lambda p:p['candidates'].pop(),lambda p:p['alternate_slots_requiring_independent_finality'].pop(),
                     lambda p:p['candidates'][0].update(classification='collision'),
                     lambda p:p['candidates'][0]['same_cid_query_keys_in_full_epoch'].pop(),
                     lambda p:p['candidates'][1]['same_cid_query_keys_in_full_epoch'][1].update(same_row=False),
                     lambda p:p['candidates'][2]['same_cid_query_keys_in_full_epoch'][1].update(distinct_full_hash=False),
                     lambda p:p['candidates'][1]['nearby_finalized'].update(next_finalized_slot=1)]:
            changed=deepcopy(fake)
            edit(changed)
            with self.assertRaises(AssertionError):check(changed)


def fake_trace(position,key):
    n=36 if position is not None else 9
    query=position.to_bytes(8,'little') if n==36 else bytes.fromhex(key)
    info=b'compiszd'+(13).to_bytes(4,'little')+n.to_bytes(8,'little')+(1).to_bytes(4,'little')+b'\1'
    desc=bytes(4)+(1).to_bytes(4,'little')+bytes([3,0])+(41).to_bytes(6,'little')
    row=bytes(3)+(bytes.fromhex(key) if n==36 else (4).to_bytes(6,'little')+(5).to_bytes(3,'little'))
    item=dict(header_hex=info.hex(),bucket_number=0,bucket_count=1,bucket_directory_offset=25,bucket_descriptor_hex=desc.hex(),
              hash_width_bytes=3,hash_preimage_hex=(bytes(32)+query).hex(),full_hash=(position or 100)<<24,
              truncated_hash=0,steps=[dict(tree_index=0,file_offset=41,row_hex=row.hex(),stored_truncated_hash=0)])
    if n==36:
        item.update(query_slot=position,key_hex=query.hex(),matched=dict(row_hex=row.hex(),row_offset=41,cid_hex=key))
    else:
        item.update(query_cid_hex=key,index_size=7736993734,payload_read=False,whole_index_hashed=False,
                    section=dict(offset=4,length=5,end_exclusive=9,matched_row_offset=41))
    return item


def synthetic_rows(summary):
    rows=[]
    requested=[]
    for i,(observation,(left,gap,right,height)) in enumerate(zip(summary,E['CAP']['EDGES'],strict=True)):
        test_key='01711220'+('%02x'%i)*32
        alt=91800000+i
        requested.append(alt)
        paths=[dict(fake_trace(p,test_key),same_row=True,same_bucket_descriptor=True,distinct_full_hash=p!=gap,
             same_truncated_hash=True,in_requested_replay_range=p==gap,recorded_finalized_in_bound_capture_or_prefix=False)
             for p in (gap,alt)]
        rows.append(dict(query_slot=gap,classification='unclassified',candidate_absent_from_finalized_census=True,
            raw_payload_read=False,nearby_finalized=dict(previous_finalized_slot=left,next_finalized_slot=right,previous_block_height=height),
            independent_header_observation=deepcopy(observation),slot_index_trace=fake_trace(gap,test_key),
            same_cid_query_keys_in_full_epoch=paths,cid_index_trace=fake_trace(None,test_key)))
    return dict(candidates=rows,candidate_count=3,alternate_slots_requiring_independent_finality=requested)


def headers_fixture():
    case=runpy.run_path(str(HERE/'test_capture.py'))
    return case['Headers']().positive()


def simulated_capture():
    cap=E['CAP']
    replies=headers_fixture()
    raw={}
    def put(k,doc):
        raw[k]=cap['encode'](doc)
        return E['pin'](cap['ROOT']/k,E['digest'](raw[k]))
    def get(ref,k):
        assert ref==E['pin'](cap['ROOT']/k,E['digest'](raw[k]))
        return json.loads(raw[k])
    records={q['id']:dict(request=put(q['id']+'.request.json',q),
                          response=put(q['id']+'.response.json',replies[q['id']])) for q in cap['queries']()}
    evidence=dict(schema='foundation-e212-three-compact-finalized-headers-v1',endpoint=cap['RPC'],records=records,
                  comparison_invocation=E['IID'],original_rpc=E['RPC'],classification='unclassified',
                  source_accepted=False,correction_authorized=False,publication_authorized=False,
                  replay_admitted=False,payload_read=False,summary=cap['summary'](replies))
    assert len(raw)==24
    return evidence,get,replies


@unittest.skipUnless(os.environ.get('E212_APPROVED_DIAGNOSTIC')=='1','requires prior RPC and seven small failure records')
class Approved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs={name:H['bound'](ref) for name,ref in E['FAILURES'].items()}
        cls.rpc,cls.review=E['rpc_review'](TREE)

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

    def test_synthetic_capture_equivalence_to_real_census(self):
        self.assertEqual((self.review['files'],self.review['bytes']),(127,620273))
        evidence,get,replies=simulated_capture()
        self.assertEqual(E['header_manifest'](self.rpc,evidence,get),replies)
        self.assertTrue(all(row['bridge'] and row['expected_pair'] and not row['header_returned']
                            for row in evidence['summary']))
        self.assertEqual(len(E['combined'](TREE,BASIS,self.rpc)),74100)
        for edit in [lambda x:x.update(comparison_invocation='1'*32),lambda x:x.update(source_accepted=True),
                     lambda x:x['summary'][0].update(bridge=False),lambda x:x.update(classification='corrected'),
                     lambda x:x.update(original_rpc=HEADERS),lambda x:x.update(payload_read=True),
                     lambda x:x['records']['header-91712943']['response'].update(sha256='e'*64)]:
            bad=deepcopy(evidence)
            edit(bad)
            with self.assertRaises(AssertionError):E['header_manifest'](self.rpc,bad,get)

    def test_header_review_with_25_simulated_files(self):
        # No lookup of the future capture path. Check all path and digest joins
        # against a simulated directory, including role and length requirements.
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        cap=E['CAP']
        root=cap['ROOT']
        evidence,get,replies=simulated_capture()
        files={'retrieval.json':cap['encode'](evidence)}
        for key,refs in evidence['records'].items():
            for role,ref in refs.items():
                name=key+'.'+role+'.json'
                files[name]=cap['encode'](get(ref,name))
        self.assertEqual(len(files),25)
        target=E['pin'](root/'retrieval.json',E['digest'](files['retrieval.json']))
        directory=MagicMock()
        directory.resolve.return_value=directory
        directory.__truediv__.side_effect=lambda name:root/name
        state=SimpleNamespace(st_uid=1000,st_gid=1000,st_mode=0o40700,st_size=4096,
                              st_dev=1,st_ino=2,st_nlink=2,st_mtime_ns=7,st_ctime_ns=8)
        directory.lstat.return_value=state
        reads=[]
        def read(path,limit,uid,mode):
            self.assertEqual(path.parent,root)
            self.assertEqual((limit,uid,mode),(64<<10,1000,0o400))
            reads.append(path.name)
            return files[path.name]
        fn=E['header_review']
        with patch.dict(fn.__globals__,{'stable':read,'CAP':dict(cap,ROOT=directory)}):
            self.assertEqual(fn(target,self.rpc),(evidence,replies))
            self.assertEqual(sorted(reads),sorted(files))
            state.st_mode=0o40755
            with self.assertRaises(AssertionError):fn(target,self.rpc)
            state.st_mode=0o40700
            files['header-91700826.response.json']+=b' '
            with self.assertRaises(AssertionError):fn(target,self.rpc)

    def test_render_in_memory_only(self):
        from unittest.mock import patch
        evidence,_,replies=simulated_capture()
        function=M['spec_for']
        with patch.dict(function.__globals__['C'],{'header_review':lambda ref,rpc:(evidence,replies)}):
            spec=function(TREE,'diagnose',P['HISTORY'],'b'*40,HEADERS['sha256'])
        members,review=M['render'](spec,Path('/synthetic-only'))
        plan=json.loads(members['deployment-plan.json'])
        self.assertEqual(review['plan_sha256'],E['digest'](members['deployment-plan.json']))
        self.assertEqual(plan['destination'],str(E['BUILD']))
        self.assertEqual(len(plan['members']),12)
        self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
        for member in plan['members']:
            self.assertEqual(member['sha256'],E['digest'](members[member['name']]))
            self.assertEqual(member['mode'],0o444)
        self.assertEqual(spec['capture'],self.review)
        self.assertEqual(spec['headers'],HEADERS)
        self.assertEqual(spec['original_failure'],E['FAILURES'])
        self.assertEqual(spec['recipes'],RECIPES)
        self.assertFalse(review['source_qualified'] or review['publication_authorized'] or review['compiler_started'])
        self.assertEqual(spec['ram'],1<<30)
        self.assertEqual(spec['disk'],128<<20)

    def test_packet_schema_joins_and_forbids_promotion(self):
        review,_,replies=simulated_capture()
        whole=E['combined'](TREE,BASIS,self.rpc)
        refs=[E['RPC'],HEADERS,*E['FAILURES'].values(),*BASIS['references'].values(),
              BASIS['prefix']['finalized_bitmap'],BASIS['prefix']['manifest'],BASIS['prior']['held_inputs'][2],
              BASIS['prior']['bootstrap_custody'],BASIS['prior']['bootstrap_bank_witness']]
        refs+=[row[k] for row in [*self.rpc['pages'],*self.rpc['boundaries'].values(),*review['records'].values()]
               for k in ('request','response')]
        basis_ref=pin('/synthetic-basis-only')
        refs.append(basis_ref)
        result=dict(synthetic_rows(review['summary']),schema='foundation-e212-three-compact-diagnostic-v1',basis=basis_ref,
                    classification='unclassified',epoch=212,range=[91635542,91720454],new_bounds=[91692167,91720454],
                    rpc=E['RPC'],rpc_summary=self.rpc['summary'],headers={k:r['result'] for k,r in self.rpc['boundaries'].items()},
                    new_blocks=24700,new_skips=3588,new_positions=28288,full_blocks=74100,full_skips=10813,full_positions=84913,
                    combined_bitmap_sha256=E['PRIOR']['BITS'],profile=BASIS['references']['profile'],
                    registration=BASIS['references']['launch'],closed_predecessor=BASIS['references'],
                    held_inputs=BASIS['prior']['held_inputs'],existing_exclusions=E['PRIOR_SLOTS'],
                    prior_compact_correction=BASIS['prefix']['compact_correction'],new_compact_only_slots=E['GAPS'],
                    all_compact_only_slots=E['PRIOR_SLOTS']+E['GAPS'],complete_candidate_set=True,
                    collision_search_positions=432000,collision_search_range=[212*432000,213*432000-1],
                    original_refusal=dict({k:r for k,r in E['FAILURES'].items() if k!='build_drain'},
                                           invocation_id=E['IID'],failure=E['ERROR']),
                    independent_headers=dict(retrieval=HEADERS,observations=review['summary'],raw_responses=replies),
                    source_refs={r['path']:r['sha256'] for r in refs},**dict.fromkeys(E['FALSE'],False))
        check=lambda doc:E['require_packet'](doc,BASIS,self.rpc,HEADERS,review,replies,whole)
        check(result)
        for k in E['FALSE']:
            with self.assertRaises(AssertionError):check(dict(result,**{k:True}))
        for edit in [lambda p:p.update(all_exclusions=E['GAPS']),lambda p:p.update(collision_search_positions=84913),
                     lambda p:p['existing_exclusions'].append(E['GAPS'][0]),
                     lambda p:p['closed_predecessor'].pop('full_poh'),
                     lambda p:p['source_refs'].pop(E['FAILURES']['drain']['path']),
                     lambda p:p['original_refusal'].pop('drain'),lambda p:p['independent_headers'].pop('raw_responses')]:
            changed=deepcopy(result)
            edit(changed)
            with self.assertRaises(AssertionError):check(changed)


if __name__=='__main__':
    unittest.main()
