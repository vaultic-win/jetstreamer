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
from unittest.mock import patch
import datetime
F=E['ALT']
ALT=dict(retrieval=E['PINS']['retrieval'],drain=E['PINS']['owner'])
RECIPES=E['recipes'](TREE,ALT)
START=1797198360
GCS=dict(receipt=E['pin'](E['PRIOR']['RPC_ROOT']/'retrieval.json','b'*64),not_before_unix=START)
BUILD=E['pin'](E['BUILD']/'accepted-build.json','c'*64)
def spec(mode='build'):
    return dict(mode=mode,tree=str(TREE),unit=E['UNITS'][mode],revision='a'*40,
                recipes=deepcopy(RECIPES),headers=HEADERS,alternate=deepcopy(ALT),prior_comparison=deepcopy(E['PINS']),
                failed_build_v1=deepcopy(E['FAILED_BUILD_V1']),
                compiler_acceptance=deepcopy(BUILD) if mode=='qualify' else None,
                gcs=deepcopy(GCS) if mode=='qualify' else None)


def stamp(when):
    return datetime.datetime.fromtimestamp(when,datetime.timezone.utc).isoformat()


def simulated_capture():
    module=runpy.run_path(str(TREE/E['PACKAGE']/'test_metadata.py'))
    joined,docs,_=module['model'](91720454)
    joined.update(rpc=E['RPC'].copy(),summary=deepcopy(E['SUMMARY']),authenticated_at=stamp(START+7))
    for j,role in enumerate(E['GCS_ROLES']):
        joined['objects'][role]['captured_at']=stamp(START+j)
    return joined,docs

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
        name=E['UNITS']['build']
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
        role=P['ROLE']
        for j,name in enumerate(('example-227.service','example-231.service')):
            dummy=deepcopy(entry)
            dummy.update(memory_current_bytes=0)
            dummy['systemd'].update(Id=name,MainPID=str(50+j),InvocationID=str(j+1)*32,
                                    ControlGroup='/system.slice/'+name,MemoryMax=str(G))
            census['owners'][name]=dummy
            report['pinned'][name]=dict(iid=str(j+1)*32,pid=str(50+j),ticks=99)
        cut=report['e229']=dict(registration=P['REGS']['229'],active=deepcopy(role['SEEN']),
                                sample=role['SAMPLE'],producer=role['TAG'])
        report['sample']=role['SAMPLE']
        report['completion']=census['completion']=pin(P['R']/'horizon-foundation-seven-lane-v1063/completion.json')
        report['pinned'][role['PRODUCER']]=deepcopy(role['OWNER'])
        census['recorded_unix_seconds']=role['SAMPLE']+800
        del census['periodic_guards']['229']
        fit.update(owners=sorted(census['owners'].keys()|{P['CTRL']}),guards=['guard227','guard231'],
                   e229=dict(cut=cut,state='failed-terminal',role=None,refs=role['REFS']))
        cap.update(required_hard_memory_bytes=164*G,required_remaining_memory_bytes=159*G)
        fit['margins'].update(hard_ram=809*G,available_ram=714*G)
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

    def test_only_exact_phase_commands(self):
        build,auth=spec(),spec('qualify')
        self.assertEqual(A['commands'](build),RECIPES['build']['commands'])
        self.assertEqual(A['commands'](auth),[dict(phase='qualify',argv=[str(E['BUILD']/'output/source'),'qualify',
            str(TREE/E['PACKAGE']/'basis.json'),str(E['QUALIFY']/'output'),BUILD['sha256'],GCS['receipt']['sha256'],str(START)])])
        for command,edit in [(build,lambda x:x.update(gcs=GCS)),(build,lambda x:x.update(compiler_acceptance=BUILD)),
                (build,lambda x:x['recipes']['build']['commands'][-1]['argv'].__setitem__(1,'qualify')),
                (build,lambda x:x['alternate']['retrieval'].update(sha256='1'*64)),
                (build,lambda x:x['prior_comparison'].pop('owner')),
                (build,lambda x:x['failed_build_v1'].update(sha256='a'*64)),
                (auth,lambda x:x['failed_build_v1'].update(path='/foreign')),
                (auth,lambda x:x.update(mode='verify')),(auth,lambda x:x.update(compiler_acceptance=None)),
                (auth,lambda x:x['gcs']['receipt'].update(path=E['RPC']['path'])),
                (auth,lambda x:x['gcs'].update(not_before_unix=1797198303)),
                (auth,lambda x:x['compiler_acceptance'].update(sha256='0'*64))]:
            bad=deepcopy(command)
            edit(bad)
            with self.assertRaises((AssertionError,TypeError)):A['commands'](bad)
        for value in ('PrivateNetwork=yes','MemoryMax=1073741824','MemorySwapMax=0','AllowedCPUs=20-21',
                      'RuntimeMaxSec=120','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only'):
            self.assertIn(value,Q['properties']())
        self.assertEqual((C['RAM'],C['DISK'],C['LIMIT'],C['CUSTODY']),(1<<30,128<<20,120,90))
        self.assertEqual(C['PHYSICAL'],{20,21,84,85})
        self.assertNotIn(E['QUALIFY'],(*E['PRIOR']['KITS'].values(),E['ALT_BUILD'],E['BUILD']))

    def test_preserve_all_donor_functions_tests_and_vectors(self):
        old=E['alternate_recipe'](TREE,ALT)['build']
        new=RECIPES['build']
        for k in ['dependencies','rustc','cwd','basis','donor_recipe','historical_scope']:
            self.assertEqual(old[k],new[k])
        for a,b in [(0,0),(5,6)]:
            args=new['commands'][b]['argv']
            inverse=[old['source']['path'] if i==new['source']['path'] else i for i in args]
            inverse[-1]=str(E['ALT_BUILD']/'output'/Path(args[-1]).name)
            self.assertEqual(inverse,old['commands'][a]['argv'])
        self.assertEqual(new['commands'][1]['required_selectors'][:23],old['commands'][1]['required_selectors'])
        self.assertEqual([s['required_selectors'] for s in new['commands'][2:5]],
                         [s['required_selectors'] for s in old['commands'][2:5]])
        self.assertEqual((new['commands'][1]['required_passed'],new['commands'][1]['required_ignored']),(28,4))
        before,after=(Path(x['source']['path']).read_text() for x in (old,new))
        self.assertEqual(before[before.index('#![recursion_limit'):before.index('fn verify(')].strip(),
                         after[after.index('#![recursion_limit'):after.index('const ALT_KIT:')].strip())
        self.assertIn(before[before.index('#[cfg(test)]'):].strip()[:-1].strip(),after)
        for obj in E['PINS'].values():
            self.assertIn(obj['sha256'],after)
        self.assertIn(E['COMPACT_SHA'],after)
        self.assertIn(E['ROW_SHA'],after)
        self.assertEqual(after.count('output(&out.join('),2)
        self.assertNotIn('output(&out.join("finalized.bits")',after)
        self.assertLess(after.index('reproduced(&accepted, &packet)?;',after.index('let accepted = accepted_alternate')),
                        after.index('let Some(auth) = auth else'))

    def test_capture_age_role_and_order(self):
        good,_=simulated_capture()
        E['actual_window'](GCS,good,START+1800)
        for now in (START+6.99,START+1800.001):
            with self.assertRaises(AssertionError):E['actual_window'](GCS,good,now)
        for start in (START+1,1797198303,True):
            with self.assertRaises(AssertionError):E['actual_window'](dict(GCS,not_before_unix=start),good,START+8)
        for edit in [lambda x:x.update(rpc=GCS['receipt']),lambda x:x.update(through=91699179),
                     lambda x:x.update(authenticated_at=stamp(START+4)),
                     lambda x:x.update(authenticated_at='2026-12-13T21:47:19'),
                     lambda x:x['objects'].update(another={}),lambda x:x['objects'].pop('seam'),
                     lambda x:x['objects']['seam'].update(captured_at=stamp(START-1)),
                     lambda x:x['objects']['bootstrap'].update(captured_at=stamp(START+4))]:
            bad=deepcopy(good)
            edit(bad)
            with self.assertRaises(AssertionError):E['actual_window'](GCS,bad,START+9)
        for role in E['GCS_ROLES']:
            for item in [dict(authenticated=False),dict(payload_bytes_read=False),dict(payload_bytes_read=1),
                         dict(metadata=GCS['receipt']),dict(captured_at=stamp(START+10))]:
                bad=deepcopy(good)
                bad['objects'][role].update(item)
                with self.assertRaises(AssertionError):E['actual_window'](GCS,bad,START+9)

    def test_all_six_descriptions_require_exact_generation_and_hashes(self):
        module=runpy.run_path(str(TREE/E['PACKAGE']/'test_metadata.py'))
        joined,raw,read=module['model'](91720454)
        check=module['R']['validate']
        check(91720454,joined,read)
        for role in E['GCS_ROLES']:
            control=joined['objects'][role]
            key=control['metadata']['path']
            for name in ('bucket','name','size','generation','storage_url','crc32c_hash','md5_hash','id','md5Hash','crc32c'):
                old=raw[key]
                raw[key]=dict(old,**{name:'bogus'})
                with self.assertRaises(AssertionError):check(91720454,joined,read)
                raw[key]=old
            with self.assertRaises(AssertionError):
                check(91720454,dict(joined,objects={**joined['objects'],role:dict(control,target='stale')}),read)

    def test_accepted_results_require_exact_test_transcripts(self):
        for mode in ('build','qualify'):
            x=spec(mode)
            build=mode=='build'
            steps=A['commands'](x)
            results=[dict(phase=s['phase'],argv=s['argv'],exit_code=0,stdout=transcript(s) if 'required_passed' in s else '')
                     for s in steps]
            proposal=pin(E['KITS'][mode]/'output'/('offline-comparison.json' if build else 'source-candidate.json'))
            results[-1]['stdout']=json.dumps(proposal)
            artifacts=dict(proposal=proposal,artifact=pin(E['BUILD']/'output/source'),
                   depfiles={'source-tests.d':{},'source.d':{}} if build else {},tests_passed=build,
                   comparison_completed=True,normal_test_count=28 if build else 0,ignored_selected_count=4 if build else 0)
            with patch.dict(A['result_record'].__globals__,ref=pin):
                result=A['result_record'](dict(x,report=pin('/report')),results,artifacts,pin('/admission'),'a'*32,pin('/launch'))
            result.update(physically_drained=True,pid1_success='s=example')
            E['accepted_build'](result,x)
            for extra in (dict(failed_build_v1=None),dict(schema='foundation-e212-reader-policy-bounded-v1'),
                          dict(invocation_id=E['FAIL']['IID']),dict(normal_test_count=27)):
                with self.assertRaises(AssertionError):E['accepted_build'](dict(result,**extra),x)
            for key in (*E['DENY'],'source_qualified','authenticated_gcs_checked','physically_drained','comparison_completed','tests_passed'):
                with self.assertRaises(AssertionError):E['accepted_build'](dict(result,**{key:not result[key]}),x)
            for index,step in enumerate(steps):
                bad=deepcopy(result)
                bad['command_results'][index]['exit_code']=1
                with self.assertRaises(AssertionError):E['accepted_build'](bad,x)
                if 'required_passed' in step:
                    bad=deepcopy(result)
                    bad['command_results'][index]['stdout']='test result: ok.'
                    with self.assertRaises(AssertionError):E['accepted_build'](bad,x)


@unittest.skipUnless(os.environ.get('E212_APPROVED_POLICY')=='1','named completed metadata only')
class Approved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.accepted,cls.drain,cls.old=(H['bound'](E['PINS'][k]) for k in ('acceptance','drain','comparison'))
        cls.alt=cls.accepted['alternate']
        cls.ticket=H['bound'](E['PINS']['owner'])
        ref=E['PINS']['retrieval']
        raw=E['stable'](ref['path'],1<<20,uid=1000,mode=0o400)
        assert E['digest'](raw)==ref['sha256']
        cls.retrieval=json.loads(raw)
        cls.rpc,_=E['rpc_review'](TREE)

    def test_preserve_complete_actual_comparison(self):
        self.assertEqual(self.old,E['closed'](TREE,self.alt))
        E['owner_proof'](self.ticket,E['PINS']['retrieval'],dict(self.retrieval,retrieval=E['PINS']['retrieval']))
        self.assertEqual(self.alt['summary'],self.ticket['summary'])
        self.assertEqual(self.alt['records'],self.retrieval['records'])
        self.assertEqual([s['slot'] for s in self.alt['summary']],F['SLOTS'])
        self.assertEqual(self.old['all_exclusions'],[91638123,91647491,91659980,91686820,91699447,91700826,91712944])
        self.assertEqual(len(self.old['source_refs']),220)
        self.assertEqual((self.old['full_positions'],self.old['full_blocks'],self.old['full_skips']),(84913,74100,10813))
        for old in (self.old,self.accepted):
            self.assertTrue(all(old[k] is False for k in E['FALSE']))

    def test_actual_control_drift(self):
        def check(a,d,p):
            E['closed_controls'](TREE,a,d,p,p['alternate_finality'])
        check(self.accepted,self.drain,self.old)
        for pos,keys in enumerate([
                ['proposal','verified_drain','source_revision','invocation_id','unit','rpc','source_sha256',
                 'tests_passed','artifact','physically_drained','classification','prior_diagnostic',
                 'commands','normal_test_count','ignored_selected_count','alternate'],
                ['boot','build','namespace_drained','launch','pid1_success','invocation_id','physically_drained'],
                ['source_rows','basis','car_end_exclusive','indexed_full_bytes','indexed_new_bytes']]):
            for key in keys:
                args=[deepcopy(d) for d in (self.accepted,self.drain,self.old)]
                args[pos][key]=None
                with self.assertRaises((AssertionError,TypeError,KeyError)):check(*args)
        for pos in range(1,5):
            bad=deepcopy(self.accepted)
            bad['command_results'][pos]['stdout']=''
            with self.assertRaises(AssertionError):check(bad,self.drain,self.old)

    def test_exact_comparison_readback_and_selective_refusal(self):
        proof=E['expected_offline'](TREE,self.old)
        self.assertTrue(all(proof[k] is False for k in E['FALSE']))
        self.assertEqual(len(proof['source_refs']),226)
        self.assertEqual(proof['reader_policy']['compact_sha256'],BASIS['prior']['held_inputs'][2]['sha256'])
        self.assertEqual(proof['reader_policy']['skip_only_on_legacy_hit'],self.old['all_exclusions'])
        joined,_=simulated_capture()
        accepted=dict(verified_drain=pin(E['BUILD']/'verified-drain.json'),
            proposal=pin(E['BUILD']/'output/offline-comparison.json'),artifact=pin(E['BUILD']/'output/source'))
        candidate=E['expected_candidate'](proof,BUILD,accepted,GCS,joined)
        self.assertEqual(len(candidate['source_refs']),237)
        self.assertTrue(candidate['source_qualified'] and candidate['authenticated_gcs_checked'])
        self.assertTrue(all(candidate[k] is False for k in E['DENY']))
        for model in (proof,candidate):
            E['match_packet'](json.loads(json.dumps(model)),model)
            for edit in [lambda x:x['reader_policy']['skip_only_on_legacy_hit'].append(91691175),
                         lambda x:x['reader_policy'].update(compact_sha256='0'*64),
                         lambda x:x['prior_exclusions'].pop(),lambda x:x['compact_only_new'].clear(),
                         lambda x:x['independent_collision_proofs'][1]['section'].update(length=0),
                         lambda x:x['source_refs'].pop(self.alt['records'][0]['path']),
                         lambda x:x['source_rows'].update(sha256='0'*64),lambda x:x['checkpoint_obligations'].popitem(),
                         lambda x:x.update(snapshot_payload_bytes_to_transfer=False),
                         lambda x:x.update(raw_write_translation=True),lambda x:x.update(publication_authorized=True),
                         lambda x:x.update(correction_authorized=True),lambda x:x.update(index_mutation=True),
                         lambda x:x.update(replay_admitted=True),lambda x:x.update(source_qualified=not x['source_qualified'])]:
                bad=deepcopy(model)
                edit(bad)
                with self.assertRaises(AssertionError):E['match_packet'](bad,model)

    def test_both_plans_in_memory_without_new_capture_or_files(self):
        fn=M['spec_for']
        for mode in ('build','qualify'):
            build=mode=='build'
            args=(None,None) if build else (BUILD['sha256'],GCS)
            with patch.dict(fn.__globals__['C'],alternate_review=lambda receipt,drain:self.alt,
                            authenticate=lambda tree,gcs:simulated_capture()[0]):
                x=fn(TREE,mode,P['HISTORY'],'a'*40,*args)
            self.assertEqual(x['ram'],1<<30 if build else 512<<20)
            self.assertEqual(x['unit'],E['UNITS'][mode])
            self.assertEqual(A['commands'](x)[-1]['phase'],'offline' if build else 'qualify')
            members,review=M['render'](x,Path('/not-created'))
            self.assertFalse(review['source_qualified'] or review['compiler_started'] or review['replay_admitted'])
            plan=json.loads(members['deployment-plan.json'])
            self.assertEqual(review['plan_sha256'],E['digest'](members['deployment-plan.json']))
            self.assertEqual(plan['destination'],str(E['KITS'][mode]))
            self.assertEqual(len(plan['members']),15)
            self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
            for item in plan['members']:
                self.assertEqual(item['sha256'],E['digest'](members[item['name']]))
                self.assertEqual(item['mode'],0o444)
            if build:
                with patch.dict(H['prior'].__globals__['C'],alternate_review=lambda receipt,drain:self.alt):
                    H['prior'](x)


if __name__=='__main__':
    unittest.main()
