"""Offline composition/metadata tests. Synthetic fixture receipts stay in memory."""
import ast,copy,hashlib,json,os,re,runpy,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
A=SimpleNamespace(**runpy.run_path(str(HERE/'render.py')))
R=A.R

def external(name,env,fallback):
    local=HERE.with_name(name)
    return Path(os.environ.get(env,str(local if local.is_dir() else Path(fallback)/'scripts/horizon_foundation_delivery247_20261124'/name)))
P230=external('epoch230_99698428_retained_v3','FOUNDATION_E230_SOURCE','/home/ubuntu/.jetstreamer-private/foundation230-99698428-production-v1007-dec12')
P229=external('epoch229_98994104_bank98989675','FOUNDATION_E229_SOURCE','/home/ubuntu/.jetstreamer-private/foundation229-sixth-production-v1007-dec12')


def model():
    original=R.S['data']('original-plan.json',R.S['ORIGINAL_SHA'])
    scope=dict(profile=dict(guard=R.I['bound'](original['previous_profile'])['guard'],readonly_bindings=original['read_only_source_bindings'],slot_ranges=dict(path='/test-only/fixture-ranges.json',sha256='4'*64)))
    negative=dict(stdout=dict(path='/test-only/negative-stdout.json',sha256='5'*64),fixture_scope=dict(path='/test-only/negative-scope.json',sha256='6'*64))
    with patch.dict(R.render.__globals__,fixture_pair=lambda *a,**k:(original,negative,scope,{},{})):
        result=R.render('2'*64,'3'*64)
    return result


def joint():
    O=SimpleNamespace(**runpy.run_path(str(P230/'overlay.py')))
    E=SimpleNamespace(**runpy.run_path(str(P229/'render.py')))
    base={n:O.canonical(n) for n in (O.N,O.F,O.V,O.L)}
    base.update({n:O.copied(old) for old,n in O.COPIED.items()})
    e=E.E
    inputs=e.real(e.PARENT_DRAIN,e.CONFIRMATION,e.DENIAL,e.EOF_DRAIN,e.COPY)
    outputs=E.compose('a'*40,base,(P230/'source_gate.py').read_text(),inputs)
    return {name:outputs[name] for name in A.SLICES}

def fixture_models():
    v4=runpy.run_path(str(R.EOF_NS/'test_v4.py'))
    nref,eref,data,read=v4['eof_model']()
    # Copy genuine negative metadata only into the mutation test reader. The
    # immutable v3 receipt and runtime files are never changed by these checks.
    negative=R.I['bound'](nref)
    data[nref['path']]=negative
    for key in ('fixture_scope','stdout'):
        data[negative[key]['path']]=R.I['bound'](negative[key])
    return nref,eref,data,read


class Metadata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=joint();cls.metadata=model();cls.rendered=A.compose('b'*40,cls.base,cls.metadata,'4'*64)

    def test_actual_predecessor_source_and_budget(self):
        original=R.S['data']('original-plan.json',R.S['ORIGINAL_SHA'])
        R.S['validate_source'](original,R.I['bound']);R.S['parent_metadata'](original,R.I['bound'])
        R.S['validate_budget'](R.S['data']('budget484.json'))
        self.assertEqual(len(original['read_only_source_bindings']),7)

    def test_exact_modified_manifest_and_additive_paths(self):
        m=json.loads(self.rendered[A.MANIFEST])
        self.assertEqual(m['schema'],'foundation-264-114149276-retry-render-v1')
        self.assertEqual(m['control_ancestor'],A.DONOR)
        self.assertEqual(m['modified'],{k:A.sha(v) for k,v in self.base.items()})
        self.assertEqual(m['generated'],{k:A.sha(v) for k,v in self.rendered.items() if k!=A.MANIFEST})
        self.assertEqual(len(self.rendered),19)
        self.assertFalse(m['compiled_tests_run'] or m['producer_admitted'] or m['publication_authorized'])

    def test_original_text_survives_each_insertion(self):
        # overlay function performs exact inverse-removal equality for every slice.
        value=A.overlays(self.base)
        for name in self.base:self.assertGreater(len(value[name]),len(self.base[name]))
        self.assertNotIn(A.G.CANONICAL[1],value)
        self.assertIn('retained266_115161723',value[A.N+'.rs'])
        self.assertIn('sixth229_98994104',value[A.N+'.rs'])
        self.assertIn('retained230_99698428',value[A.N+'.rs'])

    def test_changed_anchor_is_rejected(self):
        name=next(iter(A.INSERTIONS));description=A.INSERTIONS[name]
        original=A.git('show',A.INSERT_DONOR+'^:'+name).decode()
        with self.assertRaises(AssertionError):A.insert_only(original,'foreign source',description['insertions'])
        wrong=copy.deepcopy(description['insertions']);wrong[0]['before']+='wrong'
        with self.assertRaises(AssertionError):A.insert_only(original,self.base[name],wrong)

    def test_new_cpu_and_caps_only(self):
        p=self.metadata['profile.json']
        self.assertEqual(p['cpu_selection'],dict(producer=list(range(28,34)),guard=34,terminal=35))
        self.assertEqual(p['exclusive_cpus'],[*range(28,36),*range(92,100)])
        self.assertEqual(p['disk_bytes_whole_tree'],519691042816)
        self.assertEqual(p['placement_home_bytes'],530562678784)
        self.assertEqual(p['producer_ram_bytes'],144<<30)
        self.assertEqual(p['properties']['AllowedCPUs'],'28-33')
        self.assertEqual(p['properties']['MemorySwapMax'],'0')
        for key in ('production_admitted','publication_authorized'):self.assertFalse(p[key])
        self.assertEqual(p['retained_input_bytes_to_transfer'],0)

    def test_profiles_bind_source_strict_and_two_fixtures(self):
        p=self.metadata['profile.json'];pre=self.metadata['preflight.json']
        self.assertEqual(pre['profile'],R.ref('profile.json',p))
        self.assertEqual(p['strict_overlap_required']['positions'],13316)
        self.assertEqual(p['strict_overlap_required']['raw_write_start'],182944945730)
        self.assertEqual(p['strict_overlap_required']['raw_write_end_exclusive'],183010474163)
        self.assertEqual(p['exact_disk_namespace_fixture']['sha256'],'2'*64)
        self.assertEqual(p['copied_worker_eof_drain']['sha256'],'3'*64)
        self.assertEqual(pre['copied_worker_eof_drain'],p['copied_worker_eof_drain'])
        self.assertEqual(p['argv'][5],'--epoch-hashes='+str(R.STATE/'epoch-hashes.txt'))
        self.assertEqual(p['environment']['JETSTREAMER_PRIVATE_RUN_ROOT'],str(R.ROOT/'state'))

    def test_runtime_parse_no_old_paths_and_exact_startup(self):
        for name,body in self.rendered.items():
            self.assertNotRegex(body,'E264_RETRY_[A-Z_]+')
            if name.endswith('.py'):ast.parse(body)
            self.assertNotIn('epoch264_114149276_retained_retry/',body)
        startup=self.rendered[A.OP+'disk_startup.py']
        launch=self.rendered[A.OP+'launch.py']
        self.assertIn(A.sha(startup),launch)
        self.assertIn('AllowedCPUs=34',launch);self.assertIn('AllowedCPUs=35',launch)
        self.assertNotIn('AllowedCPUs=6"',launch)
        self.assertIn('list(range(28,34))',startup)
        self.assertIn('root.stat().st_uid == 1000',startup)
        self.assertIn('NoExecPaths=',launch)
        self.assertIn("profile['worker']['path']",launch)

    def test_shared_source_gate_and_includes(self):
        self.assertEqual(A.sha((HERE/'source_gate.py').read_bytes()),A.SOURCE_GATE_SHA)
        self.assertIn(A.OP+'verify_private.py',self.rendered[A.N+'/verification_handoff.rs'])
        semantics=self.rendered[A.SEMANTICS]
        self.assertIn('epoch264_114149276_retained/epoch-hashes.txt',semantics)
        self.assertNotIn(A.OP+'epoch-hashes.txt',semantics)
        self.assertEqual((HERE/'epoch-hashes.txt').read_bytes(),(HERE.with_name('epoch264_114149276_retained')/'epoch-hashes.txt').read_bytes())

    def test_selectors_are_complete_and_keep_ignored(self):
        s=A.selectors()
        self.assertEqual({k:len(v) for k,v in s.items()},dict(native=5,collector=4,fleet=1))
        self.assertEqual({k:sum(v['ignored'] for v in rows) for k,rows in s.items()},dict(native=2,collector=1,fleet=1))
        for rows in s.values():
            for row in rows:self.assertTrue(any('fn '+row['selector'].split('::')[-1]+'(' in text for text in self.rendered.values()))

    def test_forged_fixture_refs_rejected_before_model_use(self):
        with self.assertRaises(AssertionError):R.fixture_pair(dict(path='/wrong',sha256='1'*64),dict(path='/wrong2',sha256='2'*64),lambda _:self.fail('unexpected read'))
        with self.assertRaises(AssertionError):R.fixture_pair(dict(path=str(R.I['NEGATIVE']/'verified-drain.json'),sha256='wrong'),dict(path=str(R.I['POSITIVE']/'verified-drain.json'),sha256='2'*64),lambda _:self.fail('unexpected read'))

    def test_full_fixture_parser_positive_and_mutations(self):
        n,e,data,read=fixture_models();R.fixture_pair(n,e,read)
        for kind in ('copy','namespace','source','runner','frame','denial','guard','owner','authority'):
            n,e,data,read=fixture_models();negative=data[n['path']];eof=data[e['path']]
            output=data[eof['stdout']['path']]
            if kind=='copy':output['worker_exec_proof']['copy']['identity']['mode']=0o750
            if kind=='namespace':data[eof['remount_proof']['path']]['after'][0]['flags'].remove('noexec')
            if kind=='source':data[eof['fixture_scope']['path']]['profile']['readonly_bindings'][0]['inode']+=1
            if kind=='runner':eof['runner']['sha256']='9'*64
            if kind=='frame':output['worker_exec_proof']['stdin_bytes_sent']=1
            if kind=='denial':data[negative['stdout']['path']]['kernel_worker_execve_errno']='ENOENT'
            if kind=='guard':data[eof['guard_sample']['path']]['producer_invocation_id']='1'*32
            if kind=='owner':output['worker_exec_proof']['child_uids'][0]=0
            if kind=='authority':eof['production_admitted']=True
            with self.subTest(kind=kind),self.assertRaises(AssertionError):R.fixture_pair(n,e,read)

    def test_all_operator_python_parses_and_optional_controller_no_probe(self):
        for f in HERE.iterdir():
            if f.name.endswith(('.py','.py.in')):ast.parse(f.read_text())
        mod=runpy.run_path(str(HERE/'account_controller.py'))
        census=dict(checkpoint_227_controllers=[],owners={})
        with patch('pathlib.Path.lstat',side_effect=AssertionError('no live probe')):
            self.assertEqual(mod['projected'](census),(census,None))

if __name__=='__main__':unittest.main()
