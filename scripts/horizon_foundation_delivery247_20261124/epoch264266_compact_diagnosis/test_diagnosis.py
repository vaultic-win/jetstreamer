"""Offline controller tests: named metadata and synthetic receipts only, never a fit/build."""
from pathlib import Path
from copy import deepcopy
from contextlib import contextmanager
import ast
import datetime
import hashlib
import json
import os
import tempfile
import urllib.error
import runpy
import stat
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
Q=runpy.run_path(str(HERE/'qualify.py'))
M=runpy.run_path(str(HERE/'prepare.py'))
E,H,P,C,A=(Q[k] for k in ('E','H','P','C','A'))
RECIPES=E['recipes'](TREE)
PINS=E['pins'](TREE)
G=1<<30

def pin(path):
    return dict(path=str(path),sha256=hashlib.sha256(str(path).encode()).hexdigest())

def transcript(step):
    return '\n'.join('test '+name+' ... ok' for name in step['required_selectors'])+(
        f"\ntest result: ok. {step['required_passed']} passed; 0 failed; {step['required_ignored']} ignored; 0 measured; 0 filtered out;")

def dummy_build():
    commands=deepcopy(RECIPES['build']['commands'])
    return dict(mode='build',unit=E['UNITS']['build'],schema='foundation-264266-collision-source-bounded-v1',
        source_sha256=E['SOURCE_SHA'],rpc=E['CAPTURES'],tests_passed=True,physically_drained=True,
        authenticated_gcs_checked=False,original_index_comparison=False,proposal=None,compiler_acceptance=None,
        source_qualified=False,publication_authorized=False,replay_admitted=False,normalization_authorized=False,invocation_id='1'*32,
        artifact=pin(E['BUILD']/'output/compare'),commands=commands,pid1_success='s=fixture',
        depfiles={n:pin(E['BUILD']/'output'/n) for n in ('compare.d','compare-tests.d')},normal_test_count=11,ignored_selected_count=1,
        command_results=[dict(phase=step['phase'],argv=step['argv'],exit_code=0,
                              stdout=transcript(step) if 'required_passed' in step else '') for step in commands])

@contextmanager
def globals_for(fn,changes):
    g=fn.__globals__;old={k:g[k] for k in changes};g.update(changes)
    try:yield
    finally:g.update(old)

CAP=runpy.run_path(str(HERE/'capture.py'))
DIAG=E['evidence'](TREE)

class Offline(unittest.TestCase):
    def test_pricing_exact_single_substitution(self):
        original=(HERE.parent/H['PRICING'][0]).read_bytes()
        self.assertEqual(H['pricing_source'](original),(HERE/'fit.py').read_bytes())
        for name,(_,expected) in H['SHARED'].items():self.assertEqual(E['digest'](H['member'](name).read_bytes()),expected)
        def body(p,n):return ast.dump(next(f for f in ast.parse(p.read_bytes()).body if getattr(f,'name',None)==n))
        self.assertEqual(body(HERE/'qualify.py','still_current'),body(HERE.parent/Path(H['PRICING'][0]).with_name('admit.py'),'still_current'))

    def test_complete_tests_and_pid1_required(self):
        ok=dummy_build();check=lambda x:E['accepted_build'](x,dict(recipes=RECIPES));check(ok)
        changes=[lambda x:x.update(pid1_success=''),lambda x:x.update(invocation_id='0'*32),
          lambda x:x.update(authenticated_gcs_checked=True),lambda x:x.update(physically_drained=False),
          lambda x:x.update(normalization_authorized=True),lambda x:x.update(source_qualified=True),
          lambda x:x['command_results'][0].update(exit_code=1),lambda x:x['command_results'][1].update(stdout=''),
          lambda x:x['command_results'][1].update(stdout=x['command_results'][1]['stdout']+'\ntest alien ... ok'),
          lambda x:x['depfiles'].pop('compare.d'),lambda x:x.update(artifact=pin('/foreign')),
          lambda x:x.update(normal_test_count=7)]
        for mutation in changes:
            x=deepcopy(ok);mutation(x)
            with self.assertRaises(AssertionError):check(x)

    def test_permit_identity_age_namespace_and_admission(self):
        name=E['UNITS']['build'];ns=dict(device=50,inode=25)
        owner=dict(Id=name,MainPID='50',InvocationID='1'*32,ControlGroup='/system.slice/'+name,ActiveState='active')
        permit=dict(unit=name,admission=pin('/admission'),owner=owner,start_ticks=700,private_namespace=ns,authorized=120)
        args=[name,50,700,'1'*32,ns,pin('/admission'),120.1]
        A['permit_fields'](permit,*args)
        for k,value in enumerate([E['UNITS']['264'],51,701,'2'*32,dict(device=50,inode=26),pin('/foreign'),135]):
            changed=list(args);changed[k]=value
            with self.assertRaises(AssertionError):A['permit_fields'](permit,*changed)

    def test_bounded_tmpfs_and_service(self):
        line='10 9 0:2 / /tmp rw,nosuid,nodev - tmpfs tmpfs rw,size=131072k,noswap'
        self.assertEqual(A['tmpfs_line'](line)['bytes'],128<<20)
        for bad in (line.replace(',noswap',''),line.replace('131072k','1048576k'),line.replace('nodev','dev'),line.replace('tmpfs tmpfs','ext4 ext4')):
            with self.assertRaises(AssertionError):A['tmpfs_line'](bad)
        props=Q['properties']()
        for value in ('PrivateNetwork=yes','MemorySwapMax=0','MemoryMax=1073741824','RuntimeMaxSec=120','AllowedCPUs=30-31',
          'TemporaryFileSystem=/tmp:size=134217728,noswap,nodev,nosuid,mode=1777'):
            self.assertIn(value,props)

    def test_aged_fit_and_deadline_refused(self):
        report=dict(deadline=1900,sample=100);census=dict(recorded_unix_seconds=1600)
        P['fresh'](census,report,1689.99)
        for now in (1599,1690,1800):
            with self.assertRaises(AssertionError):P['fresh'](census,report,now)

    def test_previous_build_chain_and_namespace_drain(self):
        build=E['BUILD'];recipes=RECIPES
        compiled=dict(mode='build',revision='1'*40,tree=str(TREE),capture={'pinned':1},members={'fixed':1},recipes=recipes,report=pin('/old-report'))
        spec=dict(compiled,mode='264',report=pin('/new-report'),compiler_acceptance=pin(build/'accepted-build.json'))
        source=pin(build/'sources.json');admission_ref=pin(build/'admission.json');launch_ref=pin(build/'launch.json')
        admission=dict(actor=pin(build/'actor.py'),source=source,unit=E['UNITS']['build'],report=compiled['report'],seal=pin(build/'deployment-seal-receipt.json'),deployment_plan_sha='a'*64)
        launch=dict(admission=admission_ref,owner=dict(InvocationID='1'*32))
        proof=dict(launch=launch_ref,build=pin(build/'output/build.json'),exit=pin(build/'exit.json'),physically_drained=True,
            namespace_drained=dict(matching_mounts=[],consumers=[],namespace_pids=[],namespace_handles=[]),pid1_success='s=fixture',unit=E['UNITS']['build'],invocation_id='1'*32)
        actual=dummy_build();actual.pop('physically_drained');actual.pop('pid1_success')
        actual.update(source=source,admission=admission_ref,permit=launch_ref,source_revision=compiled['revision'],report=compiled['report'])
        accepted=dict(actual,build=proof['build'],launch=launch_ref,verified_drain=pin(build/'verified-drain.json'),pid1_success='s=fixture',physically_drained=True)
        exit_record=dict(exit=0,launch=launch_ref,admission=admission_ref,unit=E['UNITS']['build'])
        docs={str(build/'accepted-build.json'):accepted,str(build/'verified-drain.json'):proof,str(build/'output/build.json'):actual,
              str(build/'launch.json'):launch,str(build/'admission.json'):admission,str(build/'exit.json'):exit_record}
        with globals_for(H['prior'],dict(bound=lambda r:docs[r['path']],reference=pin,sealed=lambda path,sha:compiled)):
            self.assertEqual(H['prior'](spec),accepted)
            proof['namespace_drained']['namespace_handles'].append(42)
            with self.assertRaises(AssertionError):H['prior'](spec)
            proof['namespace_drained']['namespace_handles'].clear()
            compiled['revision']='2'*40
            with self.assertRaises(AssertionError):H['prior'](spec)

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
            owners=sorted([arb,P['CTRL']]),guards=['guard227','guard229','guard231'],cpus=C['CPUS'],siblings=[94,95],
            ram_bytes=G,persistent_bytes=128<<20,extra_266_disk=0,
            margins=dict(hard_ram=811*G,available_ram=716*G,disk=500*G-(128<<20)))
        self.assertEqual(P['reconcile'](census,fit,report),fit)
        for record,changes in [(fit,dict(owners=[arb],siblings=[84],held_and_auxiliary_ram_bytes=0,registered_controller_227=None)),
              (witness,dict(invocations=['2'*32],end_start_ticks=76)), (entry['systemd'],dict(AllowedCPUs='95',MemorySwapMax='1')),
              (cap,dict(required_hard_memory_bytes=161*G,required_remaining_memory_bytes=156*G,
                        active_delivery_256_evidence_bytes=0,checkpoint_227_controller_memory_bytes=0,candidate_disk_bytes=1)),
              (fit['margins'],dict(hard_ram=789*G,available_ram=717*G,disk=500*G))]:
            for k,value in changes.items():
                old=record[k]
                record[k]=value
                with self.assertRaises((AssertionError,TypeError)):P['reconcile'](census,fit,report)
                record[k]=old


class Metadata(unittest.TestCase):
    def test_shared_compiler_native_and_real_metadata_tests(self):
        steps=RECIPES['build']['commands']
        self.assertEqual([s['phase'] for s in steps],['test-compile','tests','genuine-prior-tests','source-compile'])
        self.assertEqual((steps[1]['required_passed'],steps[1]['required_ignored']),(11,1))
        self.assertEqual(steps[2]['required_selectors'],['diagnostic_tests::genuine_accepted_comparisons_and_closure'])
        for epoch in ('264','266'):
            step,=A['commands'](dict(mode=epoch,recipes=RECIPES))
            self.assertEqual(step['argv'],[str(E['BUILD']/'output/compare'),epoch,str(E['KITS'][epoch]/'output/diagnostic.json')])
        for epoch in ('212','qualify','launch'):
            with self.assertRaises(AssertionError):A['commands'](dict(mode=epoch,recipes=RECIPES))

    def test_exact_three_included_sources(self):
        native=str(TREE/E['RUST']);pins=str(TREE/E['PACKAGE']/'pins.json');evidence=str(TREE/E['OPERATOR']/'evidence.json')
        good='/out/compare: '+native+' '+pins+' '+evidence+'\n\n'
        A['require_depfile'](good,TREE)
        for lost in (native,pins,evidence):
            with self.assertRaises(AssertionError):A['require_depfile'](good.replace(lost,''),TREE)

    def test_native_comparison_functions_unchanged(self):
        native=(TREE/E['RUST']).read_text()
        prior=(TREE/'tools/horizon257-source-profile/src/bin/epoch264266_pre_gcs_compact.rs').read_text()
        def function(text,name):
            start=text.index('fn '+name+'(');end=text.find('\nfn ',start+5)
            return text[start:end if end>=0 else len(text)]
        for name in ('xxh','bucket','compact','compare','raw_row','page'):
            self.assertEqual(function(native,name),function(prior,name))
        self.assertIn('1 << 20',native)
        self.assertIn('"whole_cid_index_hashed":false',native.replace(' ',''))
        self.assertIn('"car_payload_verified":false',native.replace(' ',''))

    def test_actual_evidence_nine_slots_and_no_correction(self):
        history=E['history'](TREE);self.assertEqual(len(history),17)
        self.assertEqual([r['slot'] for r in DIAG['epochs']['264']['expected_disagreements']],[114136033,114158848])
        self.assertEqual([r['slot'] for r in DIAG['epochs']['266']['expected_disagreements']],[115135272,115137250,115137824,115145692,115155809,115168248,115173324])
        for epoch,row in DIAG['epochs'].items():
            original=json.loads(Path(row['comparison']['path']).read_bytes())
            self.assertEqual(original['disagreements'],row['expected_disagreements'])
            for candidate in row['expected_disagreements']:
                self.assertFalse(candidate['raw_present'] or candidate['correction_authorized'])
                self.assertEqual((candidate['raw_offset'],candidate['raw_size']),(0,0))
                self.assertTrue(candidate['compact_present'])
                self.assertEqual(candidate['classification'],'unclassified')

    def test_in_memory_seals_and_pricing(self):
        for mode in E['KITS']:
            spec=M['spec_for'](TREE,mode,P['HISTORY'],'1'*40,None if mode=='build' else '2'*64)
            members,review=M['render'](spec,Path('/synthetic/only'))
            plan=json.loads(members['deployment-plan.json'])
            self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
            self.assertIn('evidence.json',H['MEMBERS'])
            self.assertEqual(spec['cpus'],[60,61] if mode=='266' else [30,31])
            self.assertFalse(review['compiler_started'])
            self.assertEqual(len(spec['capture']['accepted_diagnostics']),17)

    def test_diagnostic_packet_requires_every_candidate_and_original_binding(self):
        for epoch in (264,266):
            evidence=DIAG['epochs'][str(epoch)];rows=[];slots=[]
            for expected in evidence['expected_disagreements']:
                slot=expected['slot'];slots.append(slot);cid=expected['compact_cid_hex']
                trace=dict(query_slot=slot,matched=dict(cid_hex=cid))
                section=dict(offset=123,length=45,end_exclusive=168)
                rows.append(dict(candidate=expected,classification='unclassified',correction_authorized=False,
                    slot_index_trace=trace,cid_index_trace=dict(query_cid_hex=cid,payload_read=False,whole_index_hashed=False,section=section),
                    same_cid_query_keys_in_full_epoch=[dict(query_slot=slot,trace=trace,independent_finality_required=True,original_car_frame_verified=False)]))
            good=dict(schema='foundation-264266-compact-collision-diagnostic-v1',epoch=epoch,evidence_sha256=E['DIAG_SHA'],
               original_comparison=evidence['comparison'],original_acceptance=evidence['acceptance'],original_disagreements=evidence['expected_disagreements'],
               original_comparison_reproduced=True,collision_search_range=[epoch*432000,(epoch+1)*432000-1],collision_search_positions=432000,
               classification='unclassified',snapshot_or_archive_payload_bytes_read=0,cid_index=evidence['cid_index'],cid_index_bytes_read=500,
               candidate_count=len(rows),candidates=rows,independent_finality_slots=slots,source_qualified=False,normalization_authorized=False,
               correction_authorized=False,replay_admitted=False,publication_authorized=False,authenticated_gcs=False,car_payload_verified=False,whole_cid_index_hashed=False)
            E['require_packet'](good,epoch,TREE)
            edits=[lambda x:x.update(car_payload_verified=True),lambda x:x.update(whole_cid_index_hashed=True),
              lambda x:x.update(source_qualified=True),lambda x:x.update(original_comparison=pin('/foreign')),
              lambda x:x['candidates'].pop(),lambda x:x['original_disagreements'].pop(),
              lambda x:x.update(collision_search_positions=100),lambda x:x.update(cid_index_bytes_read=(1<<20)+1),
              lambda x:x['candidates'][0].update(correction_authorized=True),
              lambda x:x['candidates'][0]['same_cid_query_keys_in_full_epoch'].append(deepcopy(x['candidates'][0]['same_cid_query_keys_in_full_epoch'][0])),
              lambda x:x['candidates'][0]['slot_index_trace']['matched'].update(cid_hex='bad')]
            for edit in edits:
                bad=deepcopy(good);edit(bad)
                with self.assertRaises((AssertionError,ValueError)):E['require_packet'](bad,epoch,TREE)

    def test_all_nine_historical_finalized_absences_recheck(self):
        review=json.loads((HERE/'history-review.json').read_bytes())
        for path,expected in review['read_metadata'].items():
            raw=Path(path).read_bytes();self.assertEqual(E['digest'](raw),expected)
        self.assertEqual(len(review['candidates']),9)
        for row in review['candidates']:
            self.assertLess(row['previous_finalized'],row['slot']);self.assertLess(row['slot'],row['next_finalized'])
            self.assertFalse(row['prior_collision_proof_found'] or row['correction_authorized'] or row['prior_finalized_membership'])
            q=CAP['window_query'](row['slot']//432000,row['slot'])
            self.assertLessEqual(q['params'][0],row['previous_finalized']);self.assertGreaterEqual(q['params'][1],row['next_finalized'])

class Capture(unittest.TestCase):
    def replies(self,batch,conflict=False,broken=False):
        docs={};requests={};H='1'*32;J='2'*32
        def send(q):
            requests[q['id']]=q
            if q['method']=='getBlocks':
                candidate=int(q['id'].split('-')[1]);v=dict(jsonrpc='2.0',id=q['id'],result=[candidate-1,candidate+1])
            else:
                slot=q['params'][0];candidates=CAP['BATCHES'][batch][1]
                if slot in candidates and not conflict:v=dict(jsonrpc='2.0',id=q['id'],error=dict(code=-32009,message='skipped'))
                else:
                    right=(slot-1) in candidates
                    v=dict(jsonrpc='2.0',id=q['id'],result=dict(parentSlot=slot-2 if right else slot-1,
                        blockHeight=1001 if right else 1000,blockhash=J if right else H,
                        previousBlockhash=('3'*32 if broken else H),blockTime=1))
            docs[q['id']]=v;return v
        obs=CAP['sequence'](batch,send)
        return requests,docs,obs

    def test_all_three_batches_bounded_and_exact(self):
        total=0
        for batch,n in [('264',8),('266a',16),('266b',12)]:
            req,docs,obs=self.replies(batch);self.assertEqual(len(req),n);total+=n
            self.assertTrue(all(x['candidate_absence_independently_supported'] for x in obs))
            self.assertTrue(all(not x['missing_error_alone_is_gap_proof'] for x in obs))
            for q in req.values():
                if q['method']=='getBlocks':self.assertLessEqual(q['params'][1]-q['params'][0]+1,257)
                else:self.assertEqual(q['params'][1],CAP['OPTIONS'])
        self.assertEqual(total,36)

    def test_missing_error_alone_never_proves_gap(self):
        for conflict,broken in [(True,False),(False,True)]:
            _,_,obs=self.replies('264',conflict=conflict,broken=broken)
            self.assertTrue(all(not o['candidate_absence_independently_supported'] for o in obs))
        q=CAP['window_query'](264,114136033)
        for reply in [dict(jsonrpc='2.0',id=q['id'],error=dict(code=-32009)),dict(jsonrpc='2.0',id=q['id'],result=[114136034,114136032]),dict(jsonrpc='2.0',id='wrong',result=[])]:
            with self.assertRaises(AssertionError):CAP['check'](q,reply)

    def test_simulated_actual_readback_and_mutations(self):
        batch='266b';req,replies,obs=self.replies(batch);folder=CAP['destination'](batch);files={};records={}
        for qid,q in req.items():
            records[qid]={}
            for part,value in [('request',q),('response',replies[qid])]:
                path=folder/(qid+'.'+part+'.json');raw=CAP['encode'](value);ref=dict(path=str(path),sha256=CAP['sha'](raw))
                records[qid][part]=ref;files[str(path)]=value
        started='2026-12-13T21:00:00+00:00';finished='2026-12-13T21:00:50+00:00';iid='a'*32
        d=dict(schema='foundation-264266-compact-finality-capture-v1',batch=batch,epoch=266,endpoint=CAP['RPC'],invocation_id=iid,
          directory=[66305,123],comparison=CAP['COMPARISONS']['266'],started_at=started,finished_at=finished,records=records,observations=obs,
          attempts=[dict(query=q,attempt=1,started_at=(datetime.datetime.fromisoformat(started)+datetime.timedelta(seconds=4.1*i)).isoformat(),finished_at=(datetime.datetime.fromisoformat(started)+datetime.timedelta(seconds=4.1*i+.05)).isoformat(),transport_succeeded=True) for i,q in enumerate(req)],
          classification='unclassified',source_qualified=False,correction_authorized=False,replay_admitted=False,publication_authorized=False,payload_read=False)
        ref=dict(path=str(folder/'retrieval.json'),sha256=CAP['sha'](CAP['encode'](d)));files[ref['path']]=d
        def read(r):
            v=files[r['path']];self.assertEqual(CAP['sha'](CAP['encode'](v)),r['sha256']);return v
        self.assertTrue(CAP['review'](batch,iid,ref['sha256'],read)['pid1_and_drain_required'])
        for k,value in [('invocation_id','b'*32),('source_qualified',True),('endpoint','https://other/'),('finished_at','2026-12-13T21:03:00+00:00')]:
            old=d[k];d[k]=value;bad=CAP['sha'](CAP['encode'](d))
            with self.assertRaises(AssertionError):CAP['review'](batch,iid,bad,read)
            d[k]=old

class PrecreatedCapture(unittest.TestCase):
    def folder(self,parent):
        p=Path(parent)/'capture';p.mkdir(mode=0o700);os.chown(p,1000,1000);return p

    def test_precreated_identity_empty_modes_owners_and_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=self.folder(tmp);st=p.stat();ident=[st.st_dev,st.st_ino]
            for bad in ([st.st_dev+1,st.st_ino],[st.st_dev,st.st_ino+1],[True,st.st_ino]):
                with self.assertRaises(AssertionError):CAP['CaptureDirectory'](p,bad)
            for uid,gid,mode in [(0,1000,0o700),(1000,0,0o700),(1000,1000,0o750)]:
                os.chown(p,uid,gid);p.chmod(mode)
                with self.assertRaises(AssertionError):CAP['CaptureDirectory'](p,ident)
            os.chown(p,1000,1000);p.chmod(0o700)
            link=Path(tmp)/'link';link.symlink_to(p)
            with self.assertRaises((OSError,AssertionError)):CAP['CaptureDirectory'](link,ident)
            writer=CAP['CaptureDirectory'](p,ident)
            self.assertEqual(writer.identity,ident);self.assertEqual(writer.inventory(),{});writer.close()
            (p/'unexpected').write_text('never resume implicitly')
            with self.assertRaises(AssertionError):CAP['CaptureDirectory'](p,ident)

    def test_fd_exclusive_write_and_replacement_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=self.folder(tmp);writer=CAP['CaptureDirectory'](p,[p.stat().st_dev,p.stat().st_ino])
            real_open=os.open
            def owned_open(*a,**kw):
                fd=real_open(*a,**kw)
                if a[1]&os.O_CREAT:os.fchown(fd,1000,1000)
                return fd
            try:
                with patch('os.open',owned_open):
                    result=writer.store('request.json',b'{}\n');self.assertEqual(result['sha256'],CAP['sha'](b'{}\n'))
                    with self.assertRaises(AssertionError):writer.store('request.json',b'{}\n')
                    p.rename(Path(tmp)/'retained');new=self.folder(tmp)
                    with self.assertRaises(AssertionError):writer.store('next.json',b'{}\n')
                    self.assertFalse((new/'next.json').exists())
            finally:writer.close()

    def test_directory_replaced_during_write_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=self.folder(tmp);writer=CAP['CaptureDirectory'](p,[p.stat().st_dev,p.stat().st_ino])
            real_open,real_fsync=os.open,os.fsync;swapped=[]
            def owned_open(*a,**kw):
                fd=real_open(*a,**kw)
                if a[1]&os.O_CREAT:os.fchown(fd,1000,1000)
                return fd
            def swap(fd):
                real_fsync(fd)
                if not swapped:
                    p.rename(Path(tmp)/'retained');self.folder(tmp);swapped.append(True)
            try:
                with patch('os.open',owned_open),patch('os.fsync',side_effect=swap):
                    with self.assertRaises(AssertionError):writer.store('request.json',b'{}\n')
                self.assertEqual(list(p.iterdir()),[])
                self.assertEqual((Path(tmp)/'retained/request.json').read_bytes(),b'{}\n')
            finally:writer.close()

    def test_modified_existing_file_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=self.folder(tmp);writer=CAP['CaptureDirectory'](p,[p.stat().st_dev,p.stat().st_ino])
            real_open=os.open
            def owned_open(*a,**kw):
                fd=real_open(*a,**kw)
                if a[1]&os.O_CREAT:os.fchown(fd,1000,1000)
                return fd
            try:
                with patch('os.open',owned_open):
                    writer.store('request.json',b'{}\n');(p/'request.json').write_bytes(b'[]\n')
                    with self.assertRaises(AssertionError):writer.store('next.json',b'{}\n')
            finally:writer.close()

    def test_http_refusal_retains_completed_query_without_retry(self):
        requests,replies,_=Capture().replies('264');seen=[];files={};clock=[0.0]
        class Writer:
            identity=[66305,123]
            def store(self,name,raw):
                assert name not in files;files[name]=raw
                return dict(path='/fixture/'+name,sha256=CAP['sha'](raw))
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def geturl(self):return CAP['RPC']
            def read(self,limit):return CAP['encode'](replies[seen[-1]])
        class Client:
            def open(self,request,timeout):
                q=json.loads(request.data);seen.append(q['id'])
                if len(seen)==1:raise urllib.error.HTTPError(CAP['RPC'],429,'limited',{'Retry-After':'7'},None)
                if len(seen)==3:raise urllib.error.HTTPError(CAP['RPC'],403,'refused',{},None)
                return Response()
        def sleep(n):clock[0]+=n
        with patch('urllib.request.build_opener',return_value=Client()),patch('time.monotonic',side_effect=lambda:clock[0]),patch('time.sleep',side_effect=sleep):
            with self.assertRaises(urllib.error.HTTPError):CAP['capture_into']('264','a'*32,Writer())
        self.assertEqual(seen,[next(iter(requests))]*2+[list(requests)[1]])
        failure=json.loads(files['failure.json']);self.assertEqual(len(failure['records']),1)
        self.assertEqual(failure['attempts'][0]['retry_delay_seconds'],7)
        self.assertEqual(clock[0],11);self.assertNotIn('retrieval.json',files)

    def test_retry_after_and_deadline_are_strict(self):
        def error(code,value):
            e=urllib.error.HTTPError(CAP['RPC'],code,'refused',{'Retry-After':value},None);self.addCleanup(e.close);return e
        self.assertEqual(CAP['retry_delay'](error(429,'9'),0),9)
        self.assertEqual(CAP['retry_delay'](error(503,'0'),0),4)
        for code,value,attempt in [(403,'0',0),(429,'0',1),(429,'91',0),(429,'tomorrow',0),(429,'-1',0)]:
            with self.assertRaises((AssertionError,urllib.error.HTTPError)):CAP['retry_delay'](error(code,value),attempt)
        with patch('time.sleep') as sleep:
            with self.assertRaises(AssertionError):CAP['bounded_wait'](4,lambda:3)
            sleep.assert_not_called()
            CAP['bounded_wait'](4,lambda:10);sleep.assert_called_once_with(4)
        with self.assertRaises(ValueError):CAP['Direct']().redirect_request(None,None,None,None,None,None)

if __name__=='__main__':unittest.main()
