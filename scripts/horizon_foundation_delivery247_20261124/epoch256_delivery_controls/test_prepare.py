"""Offline regression tests; rendered operational scripts are parsed, never imported."""
import ast,copy,json,runpy,unittest
from pathlib import Path
from unittest.mock import patch
import prepare as p
R=p.R
TREE=Path('/synthetic/e256-build')
REV='2'*40
PUB='3'*40
STEM='horizon256-delivery-controls-v1002-dec12-v1'
def literals(body):
    out={}
    for node in ast.parse(body).body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            key=node.targets[0].id
            try:out[key]=ast.literal_eval(node.value)
            except (ValueError,TypeError):pass
    return out
class KitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donors={k:p.inherited(k) for k in ('native','fleet')}
        cls.bundles={}
        for kind,(old,files,desc,accepted) in cls.donors.items():
            target=p.V/(STEM+'-'+kind);unit='qa-foundation-'+target.name.removeprefix('horizon')+'.service'
            mapping={**desc['sources'],R['ADDED']:'a'*64}
            build,source=p.actor(kind,TREE,REV,target,unit,mapping)
            admit=p.admission(kind,target,unit)
            cls.bundles[kind]=(build.decode(),json.loads(source),admit.decode())
        cls.operators=p.operators(Path('/synthetic/e256-kits'),TREE,REV,PUB,'f'*64)
    def test_actual_donor_acceptance_and_registry(self):
        release=json.loads(p.pinned(p.RELEASE,p.RELEASE_SHA));registry=json.loads(p.pinned(p.REGISTRY,p.REGISTRY_SHA))
        self.assertEqual(release['build'],p.ref(p.RELEASE.parent/'accepted-build.json'))
        self.assertEqual(registry['native_acceptance'],release['build']);self.assertEqual(len(registry['selectors']),78)
        for kind,(_,files,desc,accepted) in self.donors.items():
            self.assertEqual(len(accepted['additional_exact_tests']),117 if kind=='native' else 51)
            self.assertEqual(p.sha(files['account_controller.py']),p.PROJECT)
    def test_all_donor_commands_dependencies_and_environment_preserved(self):
        for kind,(_,_,desc,_) in self.donors.items():
            _,new,_=self.bundles[kind]
            self.assertEqual(new['commands'],[[a.replace(str(p.OLDTREE),str(TREE)) for a in cmd] for cmd in desc['commands']])
            for key in ('compiler','dependency_hashes','additional_env','donor'):self.assertEqual(new[key],desc[key])
            self.assertEqual(len(new['commands']),3);self.assertEqual(len(new['dependency_hashes']),34)
            self.assertEqual(new['source_revision'],REV)
    def test_full_suites_and_exact_selectors_preserved(self):
        for kind,(_,files,_,accepted) in self.donors.items():
            before=files['build.py'].decode();after=self.bundles[kind][0]
            self.assertEqual(p.selected(after),p.selected(before)|(set(R['SELECTORS']) if kind=='native' else set()))
            self.assertTrue(set(accepted['additional_exact_tests'])<=p.selected(after))
            for line in before.splitlines():
                if line.startswith(('suite=run(','trial=run(','trial_264=run(','trace_trial=run(','periodic_suite=run(')):
                    self.assertIn(line,after)
    def test_ten_new_native_selectors_are_explicit_nonignored(self):
        source=self.bundles['native'][0]
        for selector in R['SELECTORS']:
            line='output=run(tests,*'+repr(['--exact',selector,'--test-threads=1'])+')'
            self.assertEqual(source.count(line),1)
            self.assertIn(repr('test '+selector+' ... ok')+' in output.splitlines()',source)
        self.assertTrue(all(s not in self.bundles['fleet'][0] for s in R['SELECTORS']))
    def test_exact_envelope_and_qualified_full_fitter(self):
        for kind,(_,_,admit) in self.bundles.items():
            a=literals(admit);self.assertEqual(a['CPUS'],{0,1,2,3});self.assertEqual(a['DURATION'],180 if kind=='native' else 240)
            for token in ['RAM=6<<30','DISK=128<<20','MemoryMax=6G','MemorySwapMax=0','AllowedCPUs=0-3','CPUAffinity=0-3',
                          p.FITTER_SHA,p.PROJECT,p.RELEASE_SHA,"fitter['live'](snapshot,KIT,CPUS,RAM,DISK)","project(basis)[1]==initial"]:
                self.assertIn(token,admit)
            self.assertIn('os.sched_getaffinity(0)=={0,1,2,3}',self.bundles[kind][0])
            self.assertNotIn(p.OLD_RELEASE_SHA,admit)
    def test_serial_qualifier_has_actual_drain_and_registry_prerequisite(self):
        q=self.operators['qualify.py'].decode()
        for token in ["sys.argv[1:] in (['native'],['fleet'],['native','fleet'])",'len(selectors)==88',
                      "h['drained'](prepared['native']['unit'])","h['clean_success']",'result=dict(b,launch=launch,native_build=proof,pid1_success=cursor)',
                      "set(donor['additional_exact_tests'])|required==set(b['additional_exact_tests'])",'current_sources()',
                      "b['native_registry_test_prerequisite']==ref(kit/'native-registry-tests.json')"]:
            self.assertIn(token,q)
        self.assertNotIn("kind=='collector'",q)
        self.assertLess(q.index("h['clean_success']"),q.index("accepted=save(kit/'accepted-build.json'"))
    def test_sealer_requires_exact_donor_and_members(self):
        s=self.operators['seal-kits.py'].decode()
        self.assertIn(p.RELEASE_SHA,s);self.assertIn("loaded['CPUS']=={0,1,2,3}",s)
        self.assertIn("['admit.py','build.py','sources.json','account_controller.py']",s)
        self.assertIn("s['sealer_sha256']==SEALER_SHA",s)
        self.assertIn("s['schema']=='jetstreamer-sealed-deployment-receipt-v1'",s)
    def test_both_revisions_and_published_operator_source_required(self):
        for body in self.operators.values():
            v=literals(body);self.assertEqual(v['BUILD_REV'],REV);self.assertEqual(v['PUBLISHED_REV'],PUB)
            self.assertEqual(v['APPROVED'],'f'*64)
            self.assertIn("module['configure'](BUILD_TREE,BUILD_REV,PUBLISHED_REV)",body.decode())
            self.assertIn("module['blobs'](BUILD_TREE,tip,OPERATOR_SOURCES)==OPERATOR_SOURCES",body.decode())
    def test_private_source_map_and_restored_tip_mutations(self):
        old={R['MODULE']:'0'*64,'other.rs':'1'*64}
        build={**old,R['MODULE']:'2'*64,R['ADDED']:'3'*64}
        public={**old,R['COPY']:'2'*64,R['ADDED']:'3'*64}
        R['compare_source_maps'](old,build,public)
        for which,key,value in [('build','other.rs','x'),('build',R['MODULE'],'0'*64),('public',R['MODULE'],'2'*64),('public',R['COPY'],'x'),('public',R['ADDED'],'x')]:
            b=copy.deepcopy(build);u=copy.deepcopy(public);(b if which=='build' else u)[key]=value
            with self.subTest(which=which,key=key),self.assertRaises(AssertionError):R['compare_source_maps'](old,b,u)
        for key in public:
            bad=dict(public);bad.pop(key)
            with self.assertRaises(AssertionError):R['compare_source_maps'](old,build,bad)
    def test_per_depfile_maps_reject_missing_extra_and_stale_paths(self):
        old={R['MODULE']:'0'*64,'other.rs':'1'*64};prior={'source_hashes':old,'per_depfile_source_hashes':{'lib.d':old,'independent.d':{'other.rs':'1'*64}}}
        expected={**old,R['MODULE']:'2'*64,R['ADDED']:'3'*64}
        result=dict(source_revision=REV,tests_passed=True,publication_authorized=False,source_hashes=expected,
                    per_depfile_source_hashes={k:{n:expected[n] for n in R['predicted'](m)} for k,m in prior['per_depfile_source_hashes'].items()})
        self.assertEqual(R['compare_maps']('native',prior,result,REV,expected),3)
        for key,value in [('source_revision',PUB),('tests_passed',False),('publication_authorized',True),('source_hashes',old),('per_depfile_source_hashes',prior['per_depfile_source_hashes'])]:
            bad=dict(result,**{key:value})
            with self.subTest(key=key),self.assertRaises(AssertionError):R['compare_maps']('native',prior,bad,REV,expected)
    def test_selector_declarations_reject_ignored_missing_and_extra(self):
        src='\n'.join('#[test]\nfn '+x+'() {}' for x in R['SUFFIXES'])
        self.assertEqual(R['selectors_source'](src),list(R['SELECTORS']))
        for bad in [src.replace('#[test]','#[test]\n#[ignore]',1),src.replace('fn exact_sync','fn wrong'),src+'\n#[test]\nfn extra() {}']:
            with self.assertRaises(AssertionError):R['selectors_source'](bad)
    def test_absent_controller_projection_keeps_all_metadata(self):
        script=p.pinned(p.RELEASE.parent/'account_controller.py',p.PROJECT)
        module={};exec(compile(script,'<pinned projector>','exec'),module)
        original={'owners':{'foreign-owner':{'cpu':'48-55'}},'checkpoint_227_controllers':[],'capacity':{'held':9}}
        result,identity=module['projected'](original)
        self.assertIs(result,original);self.assertIsNone(identity)
        with self.assertRaises(AssertionError):module['projected'](dict(original,owners={module['CONTROLLER']:{}}))
    def test_no_operational_script_execution_during_render(self):
        with patch('subprocess.run',side_effect=AssertionError('operation forbidden')),patch('subprocess.check_output',side_effect=AssertionError('operation forbidden')):
            scripts=p.operators(Path('/synthetic/other-kits'),TREE,REV,PUB,'e'*64)
            for body in scripts.values():ast.parse(body)
    def test_missing_actual_source_refuses_preparation(self):
        with patch.dict(R,{'review':lambda *args:(_ for _ in ()).throw(AssertionError('actual source missing'))}):
            with self.assertRaises(AssertionError):p.prepare(Path('/synthetic/build'),REV,PUB,Path('/tmp/e256-not-created-test'),STEM)

if __name__=='__main__':unittest.main()
