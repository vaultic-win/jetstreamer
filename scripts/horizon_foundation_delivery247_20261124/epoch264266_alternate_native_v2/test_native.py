"""Offline native-plan/controller review; approved metadata only, no native execution."""
from pathlib import Path
from copy import deepcopy
import ast,json,runpy,unittest
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
Q=runpy.run_path(str(HERE/'qualify.py'))
E,H,P,C,A=(Q[k] for k in ('E','H','P','C','A'))
M=runpy.run_path(str(HERE/'prepare.py'))
RECIPES=E['recipes'](TREE)
BASIS=json.loads((HERE/'native-basis.json').read_bytes())

class Offline(unittest.TestCase):
    def test_exact_compiler_tests_and_deps(self):
        steps=RECIPES['build']['commands']
        self.assertEqual([x['phase'] for x in steps],['test-compile','tests','genuine-prior-tests','genuine-finality-metadata','source-compile'])
        self.assertEqual((steps[1]['required_passed'],steps[1]['required_ignored']),(20,2))
        self.assertEqual(len(set(steps[1]['required_selectors'])),20)
        self.assertEqual([s['required_passed'] for s in steps[2:4]],[1,1])
        paths=[str(TREE/E['RUST']),str(TREE/E['PACKAGE']/'pins.json'),str(TREE/'scripts/horizon_foundation_delivery247_20261124/epoch264266_compact_diagnosis/evidence.json'),str(HERE/'native-basis.json')]
        A['require_depfile']('/out: '+' '.join(paths)+'\n\n',TREE)
        for lost in paths:
            with self.assertRaises(AssertionError):A['require_depfile']('/out: '+' '.join(p for p in paths if p!=lost)+'\n\n',TREE)

    def test_original_native_functions_preserved(self):
        new=(TREE/E['RUST']).read_text();old=(TREE/'tools/horizon257-source-profile/src/bin/epoch264266_compact_diagnosis.rs').read_text()
        def fn(s,name):
            start=s.index('fn '+name+'(');end=s.find('\nfn ',start+5);return s[start:end if end>=0 else len(s)]
        for name in ('xxh','bucket','compact','compare','raw_row','page','diagnose','compact_trace','cid_trace'):
            self.assertEqual(fn(old,name),fn(new,name))
        self.assertIn('actual == accepted',new)
        self.assertIn('original_index_mutated',new)
        self.assertIn('car_payload_verified',new)

    def test_same_capture_actor_and_all_pins(self):
        for batch,data in BASIS['batches'].items():
            module=E['alternate_module'](TREE,batch)
            module['select'](batch)
            self.assertEqual(data['release_sha256'],module['release']())
            self.assertEqual(data['manifest'],json.loads(module['encode'](module['manifest']())))
            module['root_proof']()

    def test_exact_pricing_derivative_and_role_pin(self):
        donor=HERE.parent/H['PRICING'][0]
        self.assertEqual(H['pricing_source'](donor.read_bytes()),(HERE/'fit.py').read_bytes())
        self.assertEqual(E['digest']((HERE/'role229.py').read_bytes()),'d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60')
        q=ast.parse((HERE/'qualify.py').read_bytes())
        fns={n.name:ast.get_source_segment((HERE/'qualify.py').read_text(),n) for n in q.body if isinstance(n,ast.FunctionDef)}
        self.assertIn("P['confirm'](I,census,report,fit)",fns['authorize'])
        self.assertIn("P['confirm'](I,census,report,a['fit'],saved=True)",fns['finish'])

    def test_all_modes_render_exact_private_controls(self):
        plans={str(epoch):dict(schema='foundation-264266-alternate-native-plan-v2',epoch=epoch,batches={}) for epoch in (264,266)}
        for mode in E['KITS']:
            spec=M['spec_for'](TREE,mode,dict(path='/synthetic/report',sha256='a'*64),'b'*40,None if mode=='build' else 'c'*64,{} if mode=='build' else {mode:plans[mode]})
            members,review=M['render'](spec,Path('/synthetic/stage'))
            self.assertEqual(len(spec['members']),len(set(H['MEMBERS'])))
            self.assertIn('native-basis.json',spec['members']);self.assertIn('role229.py',spec['members'])
            self.assertEqual(spec['ram'],1<<30);self.assertEqual(spec['seconds'],120)
            self.assertFalse(review['compiler_started']);self.assertFalse(spec['source_qualified'])
            self.assertEqual(json.loads(members['sources.json'])['finality_plans'],{} if mode=='build' else {mode:plans[mode]})

    def test_build_is_independent_and_foreign_plan_cannot_enter(self):
        args=[TREE,'build',dict(path='/synthetic/report',sha256='a'*64),'b'*40,None]
        self.assertEqual(M['spec_for'](*args,{})['finality_plans'],{})
        for mode,compiler,plans in [('build',None,{'264':{}}),('264','c'*64,{}),('264','c'*64,{'266':{}}),('266','c'*64,{'264':{},'266':{}})]:
            with self.assertRaises(AssertionError):M['spec_for'](TREE,mode,args[2],args[3],compiler,plans)

    def test_packet_exact_nine_pairs_and_authority_negatives(self):
        for epoch in (264,266):
            scope=BASIS['epochs'][str(epoch)];source=E['pins'](TREE)['epochs'][str(epoch)];old=E['evidence'](TREE)['epochs'][str(epoch)]
            entries=[dict(gap=p['gap'],alternate=p['alternate'],cid=p['cid'],hashes=p['hashes'],bucket=p['bucket'],truncated=p['truncated'],row=p['row'],original_raw=p['raw'],cid_section=p['section'],original_car_frame_verified=False) for p in scope['pairs']]
            packet=dict(schema='foundation-264266-alternate-finality-proof-v2',epoch=epoch,basis_sha256=E['BASIS_SHA'],diagnostic=scope['controls']['packet'],diagnostic_reproduced_exactly=True,classification='exact-truncated-slot-hash-collision',snapshot_or_archive_payload_bytes_read=0,first=source['first'],last=source['last'],positions_rechecked=source['last']-source['first']+1,original_comparison=old['comparison'],original_disagreements=old['expected_disagreements'],exclusions=entries,independent_finality={b:{} for b in (['264'] if epoch==264 else ['266a','266b'])})
            flags=('source_qualified','correction_authorized','normalization_authorized','replay_admitted','publication_authorized','authenticated_gcs','car_payload_verified','original_index_mutated')
            packet.update({flag:False for flag in flags});E['require_packet'](packet,epoch,TREE)
            for flag in flags:
                bad=deepcopy(packet);bad[flag]=True
                with self.assertRaises(AssertionError):E['require_packet'](bad,epoch,TREE)
            for edit in [lambda d:d['exclusions'].pop(),lambda d:d['exclusions'][0].update(alternate=0),lambda d:d.update(diagnostic_reproduced_exactly=False)]:
                bad=deepcopy(packet);edit(bad)
                with self.assertRaises(AssertionError):E['require_packet'](bad,epoch,TREE)

if __name__=='__main__':unittest.main()
