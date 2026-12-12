"""Source and receipt tests. The images, epoch archive and Cargo target stay closed."""
import ast,copy,json,runpy,subprocess,unittest
from pathlib import Path
N=runpy.run_path(str(Path(__file__).with_name('namespace.py')))
class Namespace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source,cls.refs=N['prior']()
        W=N['W'];r=N['reference'];cls.pins=(r(W/'handback/jetstreamer-historical-worker-v1-6-20','1'*64),r(W/'worker-drain.json','2'*64),r(W/'controls/recipe.json','3'*64))
        cls.files=N['render'](cls.pins,cls.source,cls.refs)
        cls.common={'__file__':'/generated/common.py'}
        exec(cls.files[str(N['NEW']/'common.py')],cls.common)
    def test_successful_predecessor_evidence(self):
        self.assertEqual(self.source['strict_overlap']['raw_write_end_exclusive'],118351150055)
        self.assertEqual(self.refs['predecessor_verification']['sha256'],N['PREV_SHA'])
        self.assertEqual(self.common['bound'](self.refs['predecessor_verification'])['original_unit_succeeded'],False)
    def test_layout_and_rejections(self):
        c=self.common;donor=c['bound'](c['DONOR_LAYOUT']);drain={'path':str(c['PARENT']/'verified-drain.json'),'sha256':'4'*64}
        parent={'parent':{'path':str(c['PARENT']/'output/jetstreamer-node'),'sha256':'5'*64}}
        layout=c['make_layout'](donor,self.source,parent,drain)
        request=dict(schema='foundation-231-99950049-runtime-request-v1',source=c['SOURCE'],worker=c['WORKER'],worker_drain=c['WORKER_DRAIN'],worker_recipe=c['WORKER_RECIPE'],runtime_proposal=c['PROPOSAL'],source_revision='f'*40,replay_admitted=False,publication_authorized=False,namespace_verified=False,layout=layout,parent_drain=drain)
        c['request_fields'](request)
        self.assertEqual(c['CHECKPOINTS'],[99919374,99926737,99934488,99941839,99950049])
        self.assertEqual(c['TESTS'],N['RECIPE']['test_selectors'])
        for k,r in self.refs.items():self.assertEqual(layout['small_inputs'][k],r)
        for a,b in zip(donor['indices'],layout['indices']):
            self.assertEqual((a['source'],a['identity']),(b['source'],b['identity']))
        self.assertEqual(donor['snapshot'],layout['snapshot'])
        for k,val in [('source',{}),('worker_drain',{}),('namespace_verified',True),('publication_authorized',True),('runtime_proposal',{})]:
            with self.subTest(k=k),self.assertRaises(AssertionError):c['request_fields'](request|{k:val})
        for k,val in [('metadata_aliases',[]),('indices',[]),('run_root',donor['run_root'])]:
            changed=copy.deepcopy(layout);changed[k]=val
            with self.subTest(k=k),self.assertRaises(AssertionError):c['request_fields'](request|{'layout':changed})
    def test_helper_uses_sealed_git_bound_inputs_and_both_exact_command_vectors(self):
        h=runpy.run_path(str(Path(__file__).with_name('prepare_helper.py')))
        r={'path':'/var/lib/jetstreamer/horizon266-115150480-controls-union229-dec12-v1-native/native-roster-release.json','sha256':'8'*64}
        payload=self.files[str(h['REL'])].encode()
        built=h['render']('f'*40,payload,r)
        inputs=json.loads(built['sources.json'])
        self.assertEqual(built['runtime.rs'],payload)
        self.assertEqual(inputs['source']['sha256'],__import__('hashlib').sha256(payload).hexdigest())
        for name in ('admit.py','build.py','verify-drain.py'):ast.parse(built[name])
        self.assertIn(r['sha256'].encode(),built['admit.py'])
        self.assertIn(Path(r['path']).parent.name.encode(),built['admit.py'])
        self.assertIn(b"b['source']==inputs['source']",built['verify-drain.py'])
        self.assertIn(b"assert cmd==manifest['commands'][index]",built['build.py'])
        for argv in inputs['commands']:self.assertIn(str(h['KIT']/'runtime.rs'),argv)
        self.assertIn('--test',inputs['commands'][0]);self.assertNotIn('--test',inputs['commands'][1])
    def test_generated_syntax_and_scope(self):
        for name,text in self.files.items():
            if name.endswith('.py'):ast.parse(text)
            if name.endswith('.rs'):
                subprocess.run(['/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt','--edition','2024','--emit','stdout'],input=text,text=True,stdout=subprocess.DEVNULL,check=True)
                self.assertIn('tests.len() == TESTS.len()',text)
                self.assertIn(N['END_NAME'],text)
                self.assertIn('s["strict_overlap"]',text)
                self.assertIn('c["original_unit_succeeded"]==false',text)
                self.assertEqual(text.count('#[test]'),10)
        self.assertEqual(self.common['WORKER'],self.pins[0])
        self.assertEqual(self.common['PROPOSAL']['watcher_cpu'],6)
        self.assertEqual(self.common['ROOT'].name,'checkpoint-continuation-231-99950049-retained-dec12-v1')
if __name__=='__main__':unittest.main()
