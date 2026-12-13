"""Offline only: synthetic correction receipts and original immutable consumer schemas."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
W=runpy.run_path(str(HERE/'width_contract.py'));T=runpy.run_path(str(HERE/'contract.py'));C=T['C']
OLD=HERE.with_name('epoch231_99958116_launcher_v4')
O=runpy.run_path(str(OLD/'contract.py'));D=runpy.run_path(str(OLD/'test_launcher.py'))

def fixture():
    donors={};accepted={};builds={}
    for role in ('native','fleet'):
        base=W['V']/('horizon231-99958116-controls-v1023-dec13-v4-'+role)
        raw=(base/'accepted-build.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==W['DONORS'][role]
        old=donors[role]=json.loads(raw);new=accepted[role]=copy.deepcopy(old)
        new['source_revision']=W['PRIVATE'];new['invocation_id']=('1' if role=='native' else '2')*32
        new['artifact']=dict(path=str(W['V']/(W['STEM']+role)/'output'/Path(old['artifact']['path']).name),sha256=('a' if role=='native' else 'b')*64)
        new['source_hashes'][W['SOURCE']]=W['SOURCE_SHA']
        for rows in new['per_depfile_source_hashes'].values():
            if W['SOURCE'] in rows:rows[W['SOURCE']]=W['SOURCE_SHA']
        if role=='native':new['additional_exact_tests'][W['SELECTOR']]='test '+W['SELECTOR']+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;'
        builds[role]=dict(path=str(W['V']/(W['STEM']+role)/'accepted-build.json'),sha256='3'*64)
    original=json.loads(Path(W['ORIGINAL_REF']['path']).read_bytes())
    value=dict(schema='foundation-231-99958116-width-producer-release-v1',verification_release=W['ORIGINAL_REF'],original_collector=W['COLLECTOR'],
        source_revision=W['PRIVATE'],producer_builds=builds,roster=accepted['native']['artifact'],fleet=accepted['fleet']['artifact'],
        boot_id=original['boot_id'],publication_authorized=False,admission_issued=False,
        preserved_verification_scope=dict(path=str(C['VERIFY']/'dispatch-scope.json'),sha256='fe86204b0abbbf564395b4abf188fffe90d943e75772986adddad1f39bd9a426'),
        preserved_verification_installation=dict(path=str(C['VERIFY']/'installation.json'),sha256='b2907ae95d8e7c030f1f5d4c8925fc406e3b137aa1f04aa0cd02171bf8f21d60'))
    ref=W['ref'](C['STATE']/('producer-release-'+'4'*64+'.json'),'4'*64)
    return ref,value,original,accepted,donors

class Width(unittest.TestCase):
    def test_pair_uses_genuine_v4_donor_maps(self):
        ref,value,original,accepted,donors=fixture()
        result=W['release'](ref,value,original,accepted,donors)
        self.assertEqual(result['producer_control_release'],ref)
        for key in original:self.assertEqual(result[key],original[key])
        self.assertEqual(result['retained231_99958116']['collector'],original['retained231_99958116']['collector'])
    def test_each_non_width_input_mutation_rejected(self):
        for role in ('native','fleet'):
            ref,value,original,accepted,donors=fixture()
            key=next(k for k in accepted[role]['source_hashes'] if k!=W['SOURCE'])
            accepted[role]['source_hashes'][key]='0'*64
            with self.assertRaises(AssertionError):W['release'](ref,value,original,accepted,donors)
    def test_wrong_width_or_revision_rejected(self):
        for role in ('native','fleet'):
            for key in ('source_revision','invocation_id','tests_passed','publication_authorized'):
                ref,value,original,accepted,donors=fixture()
                accepted[role][key]={'source_revision':'f'*40,'invocation_id':donors[role]['invocation_id'],'tests_passed':False,'publication_authorized':True}[key]
                with self.subTest(role=role,key=key),self.assertRaises(AssertionError):W['release'](ref,value,original,accepted,donors)
    def test_missing_width_test_or_donor_test_rejected(self):
        for role in ('native','fleet'):
            ref,value,original,accepted,donors=fixture()
            name=W['SELECTOR'] if role=='native' else next(iter(accepted[role]['additional_exact_tests']))
            del accepted[role]['additional_exact_tests'][name]
            with self.assertRaises((KeyError,AssertionError)):W['release'](ref,value,original,accepted,donors)
    def test_old_artifact_reuse_rejected(self):
        for role in ('native','fleet'):
            ref,value,original,accepted,donors=fixture();accepted[role]['artifact']=donors[role]['artifact']
            with self.assertRaises(AssertionError):W['release'](ref,value,original,accepted,donors)
    def test_depfile_mutation_rejected(self):
        ref,value,original,accepted,donors=fixture();rows=accepted['native']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']
        rows[next(iter(rows))]='0'*64
        with self.assertRaises(AssertionError):W['release'](ref,value,original,accepted,donors)
    def test_verifier_release_scope_collector_are_immutable(self):
        for key in ('verification_release','original_collector','preserved_verification_scope','preserved_verification_installation'):
            ref,value,original,accepted,donors=fixture();value[key]=dict(value[key],sha256='0'*64)
            with self.subTest(key=key),self.assertRaises(AssertionError):W['release'](ref,value,original,accepted,donors)
    def test_admission_has_only_one_added_field(self):
        p,pf,preflight,q,remote,old,*_=D['fixture']();r=D['reference']
        args=(p,pf,preflight,r('release.json'),r('quote.json'),q,remote,r('source.json'),r('fit.json'),'f'*32,1797120000)
        actual=T['admission'](*args,r('producer'))
        self.assertEqual(actual.pop('producer_control_release'),r('producer'));self.assertEqual(actual,old)
    def test_registration_has_only_one_added_field(self):
        p=D['fixture']()[0];r=D['reference'];owner=dict(Id=C['UNIT'],InvocationID='a'*32,MainPID='42',ActiveState='active',AllowedCPUs='16-19',MemoryMax=str(192<<30),MemorySwapMax='0')
        proof=r('bootstrap-proof/'+'a'*32+'.json');args=(p,owner,*([r('fixture')]*7),proof,W['ORIGINAL_REF'])
        old=O['registration'](*args);new=T['registration'](*args,r('producer'))
        self.assertEqual(new.pop('producer_control_release'),r('producer'));self.assertEqual(old,new)
        self.assertEqual(new['dispatch_release'],W['ORIGINAL_REF'])
    def test_namespace_guard_fit_and_token_remain_exact(self):
        for name in ('fit.py','lifecycle.py','operator_io.py','preflight.py','token.py','projection.py','projection_v3.py'):
            self.assertEqual((HERE/name).read_bytes(),(OLD/name).read_bytes(),name)
    def test_only_intended_launch_changes(self):
        old=(OLD/'launch.py').read_text();new=(HERE/'launch.py').read_text()
        expected=old.replace('dict(source,operator_release=release_ref)',"dict(source,operator_release=release_ref,producer_control_release=release['producer_control_release'])").replace('source_ref,fit_ref,boot,int(time.time()))',"source_ref,fit_ref,boot,int(time.time()),release['producer_control_release'])").replace('scope_ref,bootstrap,release_ref)',"scope_ref,bootstrap,release_ref,release['producer_control_release'])").replace("I['run'](release['roster']['path'],folder","I['run'](release['producer_roster']['path'],folder").replace("assert B['producer_release'](sys.argv[2])[0]==reference","assert B['producer_release'](sys.argv[2])==(reference,release)")
        self.assertEqual(new,expected)
    def test_inherited_startup_failure_closure(self):
        tree=ast.parse((OLD/'test_launcher.py').read_text())
        definition=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='definitions')
        old_class=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Launcher')
        case=copy.deepcopy(next(x for x in old_class.body if isinstance(x,ast.FunctionDef) and x.name=='test_start_failure_closes_before_any_terminal_watcher'))
        class AddProducer(ast.NodeTransformer):
            def visit_Assign(self,node):
                if any(isinstance(t,ast.Name) and t.id=='release' for t in node.targets):
                    node.value.keywords.append(ast.keyword(arg='producer_control_release',value=ast.Call(func=ast.Name(id='reference',ctx=ast.Load()),args=[ast.Constant('producer')],keywords=[])))
                return node
        case=AddProducer().visit(case)
        module=ast.Module(body=[definition,ast.ClassDef(name='Inherited',bases=[ast.Attribute(value=ast.Name(id='unittest',ctx=ast.Load()),attr='TestCase',ctx=ast.Load())],keywords=[],body=[case],decorator_list=[])],type_ignores=[])
        from unittest.mock import Mock
        env=dict(globals(),HERE=HERE,T=T,C=C,reference=D['reference'],fixture=D['fixture'],Mock=Mock)
        exec(compile(ast.fix_missing_locations(module),'inherited-startup-fixture','exec'),env)
        env['Inherited']('test_start_failure_closes_before_any_terminal_watcher').test_start_failure_closes_before_any_terminal_watcher()
    def test_all_python_parse_and_deployment_covers_runtime(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_bytes(),filename=str(p))
        self.assertEqual(set(T['OPERATOR_FILES']),{p.name for p in HERE.glob('*.py') if not p.name.startswith('test_')})
        self.assertEqual(T['STARTUP_SCOPE'],'foundation231-99958116-retained-startup-width-dec13-v2.scope')
        self.assertIn('epoch231_99958116_producer_width_v2/',(HERE/'prepare_deployment.py').read_text())
    def test_sealer_and_launcher_are_separate_from_verifier_installation(self):
        source=(HERE/'seal_release.py').read_text()
        self.assertNotIn('systemd-run',source);self.assertNotIn('daemon-reload',source);self.assertNotIn('prepare_verification',source)
        self.assertIn("I['run'](release['producer_roster']['path'],folder",(HERE/'launch.py').read_text())
        self.assertIn("acceptance=release['native_builds']['collector']",(HERE/'launch.py').read_text())

if __name__=='__main__':unittest.main()
