"""Metadata regressions only: no compiler, census, systemd or deployment."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import tomllib
import unittest

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
CONTRACT=runpy.run_path(str(HERE/'test_contract.py'))
TEMPLATE=json.loads((HERE/'recipe-template.json').read_bytes())
LAUNCH=runpy.run_path(str(HERE/'launch.py'))

def candidate_recipe():
    r=copy.deepcopy(TEMPLATE)
    r.update(commit=CONTRACT['SOURCE_BASE'],tree=subprocess.check_output(['git','-C',str(REPO),'rev-parse',CONTRACT['SOURCE_BASE']+'^{tree}'],text=True).strip())
    return r

def transcript():
    return '\n'.join('running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed' for name in TEMPLATE['test_selectors'])

class Metadata(unittest.TestCase):
    def test_recipe_template_and_bound_revision(self):
        self.assertTrue(CONTRACT['validate_recipe'](TEMPLATE,template=True))
        self.assertTrue(CONTRACT['validate_recipe'](candidate_recipe()))
        for revision in (None,'0'*40,'bad','1'*39,'A'*40):
            r=candidate_recipe();r['commit']=revision
            with self.assertRaises((AssertionError,TypeError)):CONTRACT['validate_recipe'](r)

    def test_exact_five_commands_match_blueprint(self):
        old = json.loads(Path(TEMPLATE['historical_donor']['recipe']['path']).read_bytes())['argv']
        for prior, current in zip(old,TEMPLATE['argv'],strict=True):
            i=prior.index('--features')+1
            self.assertEqual(prior[:i]+prior[i+1:],current[:i]+current[i+1:])
        self.assertEqual(TEMPLATE['test_count'],4)
        self.assertEqual(TEMPLATE['argv'][0][TEMPLATE['argv'][0].index('--features')+1],CONTRACT['PREDECESSOR'])
        self.assertEqual(TEMPLATE['argv'][1][1],'build')
        for a in TEMPLATE['argv'][1:]:self.assertEqual(a[a.index('--features')+1],CONTRACT['CANDIDATE'])

    def test_recipe_rejects_wrong_features_commands_and_overlay(self):
        mutations=[lambda r:r['argv'].pop(0),lambda r:r['argv'][0].__setitem__(r['argv'][0].index('--features')+1,CONTRACT['CANDIDATE']),lambda r:r['argv'][1].append('--all-features'),lambda r:r['argv'][-1].remove('--exact'),lambda r:r.update(dependency_test_overlay={}),lambda r:r.update(test_count=3),lambda r:r['test_selectors'].pop(0),lambda r:r['artifact_contract'].update(candidate_command_index=0),lambda r:r['artifact_contract'].update(stdio_command_index=3),lambda r:r['proposal'].update(cgroup_bytes=25<<30),lambda r:r['environment'].update(CARGO_BUILD_JOBS='3'),lambda r:r['source_manifest'].update(files=286)]
        for mutate in mutations:
            r=candidate_recipe();mutate(r)
            with self.assertRaises(AssertionError):CONTRACT['validate_recipe'](r)

    def test_duplicate_boundary_transcript_accepted_exactly_twice(self):
        self.assertTrue(CONTRACT['validate_transcript'](transcript(),TEMPLATE))
        self.assertEqual(TEMPLATE['test_selectors'].count('runtime::tests::candidate_range_is_closed_at_both_ends'),2)

    def test_missing_or_foreign_transcript_rejected(self):
        text=transcript();line='test runtime::tests::candidate_range_is_closed_at_both_ends ... ok'
        for bad in (text.replace(line,'',1),text+'\n'+line,text.replace(line,'test foreign ... ok',1),text.replace('0 failed','1 failed',1)):
            with self.assertRaises(AssertionError):CONTRACT['validate_transcript'](bad,TEMPLATE)

    def test_actual_exact_source_manifest(self):
        self.assertTrue(CONTRACT['validate_sources'](REPO,CONTRACT['SOURCE_BASE'],HERE/'worker-sources.json',candidate_recipe()))

    def test_materialization_uses_only_exact_source_blobs(self):
        materialize=runpy.run_path(str(HERE/'source.py'))['materialize']
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            count=materialize(REPO,CONTRACT['SOURCE_BASE'],HERE/'worker-sources.json',target,dict(os.environ),TEMPLATE['source_manifest'])
            self.assertEqual(count,291)
            files={str(p.relative_to(target)) for p in target.rglob('*') if p.is_file()}
            rows=json.loads((HERE/'worker-sources.json').read_bytes())
            self.assertEqual(files,{r['file'] for r in rows})
            for row in rows:self.assertEqual(hashlib.sha256((target/row['file']).read_bytes()).hexdigest(),row['sha256'])

    def test_published_restoration_and_compiled_copies(self):
        tip=subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
        self.assertTrue(CONTRACT['validate_published'](REPO,tip,HERE/'worker-sources.json',candidate_recipe(),HERE/'source-lineage.json'))
        for p in (HERE/'compiled-inputs').glob('*.rs'):
            subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2018','--emit','stdout','--config','skip_children=true'],input=p.read_bytes(),stdout=subprocess.DEVNULL,check=True)
        package=runpy.run_path(str(HERE/'prepare.py'))
        for name in ('pair256.py','pair266.py','pair_cpu.py','source-lineage.json'):self.assertIn(name,package['MEMBERS'])
        guide=(HERE/'README.md').read_text()
        import re
        for block in re.findall(r'`{3}sh\n(.+?)`{3}',guide,re.S):subprocess.run(['/bin/bash','-n'],input=block.encode(),check=True)

    def test_changed_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'manifest.json';rows=json.loads((HERE/'worker-sources.json').read_bytes());rows[0]['sha256']='0'*64;p.write_text(json.dumps(rows))
            with self.assertRaises(AssertionError):CONTRACT['validate_sources'](REPO,CONTRACT['SOURCE_BASE'],p,candidate_recipe())

    def test_features_retain_predecessor_closure(self):
        data=tomllib.loads((HERE/'compiled-inputs/Cargo.toml').read_text())['features']
        self.assertEqual(data[CONTRACT['PREDECESSOR']],data[CONTRACT['CANDIDATE']])
        runtime=(HERE/'compiled-inputs/runtime.rs').read_text()
        self.assertIn('epoch231-retained-99958116',runtime)

    def test_window_is_bounded_and_fails_at_deadline(self):
        binding={'next_routine_not_before_utc':'2026-01-01T00:30:00+00:00'}
        import datetime
        end=datetime.datetime.fromisoformat(binding['next_routine_not_before_utc']).timestamp()
        LAUNCH['check_window'](binding,end-1181)
        for now in (end-1180,end-1000,end):
            with self.assertRaises(AssertionError):LAUNCH['check_window'](binding,now)

    def test_fitter_and_auxiliary_match_reviewed_donor(self):
        donor=HERE.with_name('epoch229_98994104_worker')
        def node(path,name):return ast.dump(next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
        self.assertEqual(node(HERE/'fit.py','live'),node(donor/'fit.py','live'))
        for name in ('auxiliary.py','prepare-230.py'):self.assertEqual((HERE/name).read_bytes(),(HERE.with_name('epoch231_retained99950049_worker')/name).read_bytes())
        fit=runpy.run_path(str(HERE/'fit.py'))
        self.assertEqual(fit['KIT'],LAUNCH['CONTROL'])
        self.assertEqual(fit['RELEASE'].name,'native-roster-release.json')
        self.assertEqual(LAUNCH['MEMORY']+LAUNCH['HANDBACK'],(24<<30)+(64<<20))
        self.assertEqual(LAUNCH['EVIDENCE'],64<<20)

    def test_no_overlay_in_production_actor(self):
        tree=ast.parse((HERE/'build.py').read_text())
        self.assertNotIn('overlay',ast.dump(tree))
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)]
        self.assertTrue(any(isinstance(n.func,ast.Subscript) and isinstance(n.func.slice,ast.Constant) and n.func.slice.value=='retain_production' for n in calls))
        self.assertIn("production_source_unchanged=True",(HERE/'build.py').read_text())

    def test_current_pair_metadata_and_source_acceptance(self):
        q=LAUNCH['Q'];bound=LAUNCH['bound']
        artifacts={}
        for kind in ('native','fleet'):
            path=q['VAR']/(q['UNION']+'-'+kind)/'accepted-build.json';doc=bound(dict(path=str(path),sha256=q['ACCEPTED'][kind]));artifacts[doc['artifact']['path']]=doc['artifact']
        def metadata(path):
            if str(path) in artifacts:return artifacts[str(path)]
            self.assertEqual(Path(path).suffix,'.json');return LAUNCH['ref'](path)
        calls=[]
        accepted=q['native'](q['RELEASE'],bound,metadata,lambda *a:calls.append(a))
        proof=q['current_sources'](REPO,bound(accepted['build']))
        self.assertEqual(len(proof['ledger']),9)
        self.assertEqual(proof['cpu_correction']['restored_inputs'],836)
        src=CONTRACT['source_acceptance'](bound,lambda *a:calls.append(a),HERE/'source-lineage.json')
        self.assertEqual(src['last_slot'],99958116)
        self.assertEqual(len(calls),2)

    def test_all_package_sources_parse_without_import_side_effects(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
        self.assertEqual(LAUNCH['KIT'].name,'horizon231-99958116-retained-worker-build-dec12-v1')
        self.assertEqual(LAUNCH['UNIT'],'qa-foundation-231-99958116-retained-worker-build-dec12-v1.service')
        self.assertEqual(LAUNCH['REPO'],Path('/home/ubuntu/.jetstreamer-private/foundation231-worker-v1007-dec12'))
        self.assertEqual(LAUNCH['RELEASE_SOURCE'],HERE/'qualified_release.py')
        self.assertEqual(LAUNCH['MEMORY'],24<<30)

if __name__=='__main__':unittest.main()
