"""Offline controller tests: named metadata and synthetic receipts only, never a fit/build."""
from pathlib import Path
from copy import deepcopy
from contextlib import contextmanager
import ast
import hashlib
import json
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
    return dict(mode='build',unit=E['UNITS']['build'],schema='foundation-264266-compact-source-bounded-v1',
        source_sha256=E['SOURCE_SHA'],rpc=E['CAPTURES'],tests_passed=True,physically_drained=True,
        authenticated_gcs_checked=False,original_index_comparison=False,proposal=None,compiler_acceptance=None,
        source_qualified=False,publication_authorized=False,replay_admitted=False,normalization_authorized=False,invocation_id='1'*32,
        artifact=pin(E['BUILD']/'output/compare'),commands=commands,pid1_success='s=fixture',
        depfiles={n:pin(E['BUILD']/'output'/n) for n in ('compare.d','compare-tests.d')},normal_test_count=8,ignored_selected_count=0,
        command_results=[dict(phase=step['phase'],argv=step['argv'],exit_code=0,
                              stdout=transcript(step) if 'required_passed' in step else '') for step in commands])

def packet(epoch):
    row=PINS['epochs'][str(epoch)]
    refs=E['input_refs'](row)
    return dict(schema='foundation-264266-pre-gcs-compact-comparison-v1',epoch=epoch,
        source_pins_sha256=E['POLICY']['pins.json'],first=row['first'],seam=row['seam'],last=row['last'],
        new_positions=row['last']-row['seam'],full_positions=row['last']-row['first']+1,
        capture=row['capture'],closed_predecessor=row['closure'],finalized_blocks=row['new_blocks'],
        raw_and_compact_bytes_read=5184000+row['compact']['bytes'],snapshot_or_archive_payload_bytes_read=0,
        inputs={r['path']:[r['sha256'],[1,2,100,stat.S_IFREG|0o400,0,0,1,1,0,1,0]] for r in refs},
        authenticated_gcs=False,source_qualified=False,normalization_authorized=False,replay_admitted=False,
        publication_authorized=False,fresh_fit=False,live_custody_rechecked=False,
        raw_prefix_blocks=row['old_blocks'],compact_prefix_blocks=row['old_blocks'],raw_suffix_blocks=row['new_blocks'],
        compact_suffix_blocks=row['new_blocks'],disagreements=[])

@contextmanager
def globals_for(fn,changes):
    g=fn.__globals__;old={k:g[k] for k in changes};g.update(changes)
    try:yield
    finally:g.update(old)

class Offline(unittest.TestCase):
    def test_pricing_exact_single_substitution(self):
        original=(HERE.parent/H['PRICING'][0]).read_bytes()
        self.assertEqual(H['pricing_source'](original),(HERE/'fit.py').read_bytes())
        for name,(_,expected) in H['SHARED'].items():self.assertEqual(E['digest'](H['member'](name).read_bytes()),expected)
        def body(p,n):return ast.dump(next(f for f in ast.parse(p.read_bytes()).body if getattr(f,'name',None)==n))
        self.assertEqual(body(HERE/'qualify.py','still_current'),body(HERE.parent/Path(H['PRICING'][0]).with_name('admit.py'),'still_current'))

    def test_exact_single_build_then_two_comparisons(self):
        self.assertEqual([r['phase'] for r in RECIPES['build']['commands']],['test-compile','tests','source-compile'])
        self.assertEqual(len(RECIPES['build']['commands']),3)
        for mode in ('264','266'):
            step,=A['commands'](dict(mode=mode,recipes=RECIPES))
            self.assertEqual(step['argv'],[str(E['BUILD']/'output/compare'),mode,str(E['KITS'][mode]/'output/comparison.json')])
        self.assertEqual(RECIPES['264']['argv'][0],RECIPES['266']['argv'][0])
        for mode in ('compare','launch','qualify','212'):
            with self.assertRaises(AssertionError):A['commands'](dict(mode=mode,recipes=RECIPES))
        bad=deepcopy(RECIPES);bad['266']['argv'][1]='264'
        with self.assertRaises(AssertionError):A['commands'](dict(mode='266',recipes=bad))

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

    def test_every_diagnostic_authority_stays_false(self):
        for epoch in (264,266):
            good=packet(epoch);E['require_packet'](good,epoch,TREE)
            for k in ('authenticated_gcs','source_qualified','normalization_authorized','replay_admitted','publication_authorized','fresh_fit','live_custody_rechecked'):
                bad=deepcopy(good);bad[k]=True
                with self.assertRaises(AssertionError):E['require_packet'](bad,epoch,TREE)
            for k,v in [('epoch',212),('seam',0),('raw_and_compact_bytes_read',1),('snapshot_or_archive_payload_bytes_read',1),('source_pins_sha256','0'*64)]:
                bad=deepcopy(good);bad[k]=v
                with self.assertRaises(AssertionError):E['require_packet'](bad,epoch,TREE)
            bad=deepcopy(good);bad['inputs'].pop(next(iter(bad['inputs'])))
            with self.assertRaises(AssertionError):E['require_packet'](bad,epoch,TREE)

    def test_disagreements_are_unclassified_and_prefix_membership_unknown(self):
        good=packet(264);row=PINS['epochs']['264']
        mismatch=dict(slot=row['first'],scope='retained-prefix',raw_present=False,compact_present=True,finalized_present=None,
            raw_offset=0,raw_size=0,compact_cid_hex='01711220'+'1'*64,classification='unclassified',correction_authorized=False)
        good['disagreements']=[mismatch];E['require_packet'](good,264,TREE)
        for k,v in [('finalized_present',True),('classification','collision'),('correction_authorized',True),('slot',row['first']-1),('compact_cid_hex','00')]:
            bad=deepcopy(good);bad['disagreements'][0][k]=v
            with self.assertRaises(AssertionError):E['require_packet'](bad,264,TREE)
        bad=deepcopy(good);bad['disagreements'].append(deepcopy(mismatch))
        with self.assertRaises(AssertionError):E['require_packet'](bad,264,TREE)

    def test_aged_fit_and_deadline_refused(self):
        report=dict(deadline=1900,sample=100);census=dict(recorded_unix_seconds=1600)
        P['fresh'](census,report,1689.99)
        for now in (1599,1690,1800):
            with self.assertRaises(AssertionError):P['fresh'](census,report,now)

    def test_rust_include_depfile_and_native_source_preserved(self):
        native=(TREE/E['RUST']).read_bytes()
        self.assertEqual(E['digest'](native),E['SOURCE_SHA'])
        self.assertIn(b'include_bytes!',native)
        self.assertIn("C['PACKAGE']/'pins.json'",(HERE/'actor.py').read_text())
        self.assertNotIn(b'Command::new',native)
        self.assertNotIn(b'TcpStream',native)

    def test_actual_depfile_includes_exact_compiled_pins(self):
        native=str(TREE/E['RUST']);pins=str(TREE/E['PACKAGE']/'pins.json')
        good='/fixture/compare: '+native+' '+pins+'\n\n'+native+':\n'+pins+':\n'
        A['require_depfile'](good,TREE)
        for bad in (good.replace(' '+pins,''),good.replace(pins,'/foreign/pins.json'),good.replace('\n\n',' /extra\n\n',1)):
            with self.assertRaises(AssertionError):A['require_depfile'](bad,TREE)

    def test_private_generation_no_overwrite_and_remote_scope(self):
        runtime=(HERE/'runtime.py').read_text();prepare=(HERE/'prepare.py').read_text();qualify=(HERE/'qualify.py').read_text()
        self.assertIn("'safe.directory='+str(tree)",runtime)
        self.assertIn("for parent in (PRIOR,DONOR,WRAPPER)",runtime)
        self.assertIn("assert not os.path.lexists(C['KITS'][a.mode])",prepare)
        self.assertIn("namespace_drained=I['no_consumers']",qualify)
        self.assertIn("with path.open('xb')",runtime)
        self.assertIn("if other!=unit:assert I['closed'](other)",qualify)
        for p in HERE.glob('*.py'):ast.parse(p.read_bytes(),filename=str(p))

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
    def test_named_capture_review_and_in_memory_seal(self):
        _,capture=E['rpc_review'](TREE)
        self.assertEqual({e:r['files'] for e,r in capture.items()},{'264':62,'266':60})
        for mode in ('build','264','266'):
            spec=M['spec_for'](TREE,mode,P['HISTORY'],'1'*40,None if mode=='build' else 'a'*64)
            raw,review=M['render'](spec,Path('/synthetic/only'))
            self.assertEqual(review['plan_sha256'],E['digest'](raw['deployment-plan.json']))
            plan=json.loads(raw['deployment-plan.json']);self.assertEqual(plan['destination'],str(E['KITS'][mode]))
            self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
            for row in plan['members']:
                self.assertEqual(row['sha256'],E['digest'](raw[row['name']]));self.assertEqual(row['mode'],0o444)
            self.assertFalse(review['compiler_started'] or review['publication_authorized'])
            self.assertEqual(spec['cpus'],[60,61] if mode=='266' else [30,31])
            self.assertEqual(spec['tmpfs'],128<<20);self.assertEqual(spec['ram'],G)

    def test_genuine_v1059_v1060_joins(self):
        for version,prefix in [(1059,'9b7471aa'),(1060,'198ef7ff')]:
            path=Path(f'/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v{version}/completion.json')
            raw=path.read_bytes();sha=E['digest'](raw);self.assertTrue(sha.startswith(prefix))
            evidence=P['report'](dict(path=str(path),sha256=sha),H['bound'])
            self.assertEqual(len(evidence['pinned']),4)
            fleet=H['bound'](evidence['fleet'])
            for epoch in (264,266):self.assertEqual([r['state'] for r in fleet['inventory']['entries'] if r['epoch']==epoch],['missing'])

if __name__=='__main__':unittest.main()
