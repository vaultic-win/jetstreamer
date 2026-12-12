"""Source, receipt and regression checks without a cache copy, live census or build."""
import ast
import copy
import hashlib
import inspect
import json
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
Q=runpy.run_path(str(HERE/'qualified_release.py'))
C=runpy.run_path(str(HERE/'contract.py'))
SRC=HERE.parent/'epoch212_91671049_source'
RECIPE=json.loads((HERE/'recipe-template.json').read_bytes())
PLAN=json.loads((SRC/'qualification-plan.json').read_bytes())


def retained_success(unit,iid,cursor,boot):
    event=json.loads(subprocess.check_output(['journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager']))
    assert event['__CURSOR']==cursor and event['_PID']=='1' and event['INVOCATION_ID']==iid
    assert event['UNIT']==unit and event['_BOOT_ID']==boot.replace('-','') and event['MESSAGE'].endswith('Deactivated successfully.')


class Metadata(unittest.TestCase):
    def test_current_and_future_release_generations(self):
        b,r=M['bound'],M['ref']
        Q['native'](Q['RELEASE230'],b,r,retained_success)
        report=r(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v981/completion.json')
        self.assertEqual(Q['report'](report,Q['RELEASE230'],b,r,retained_success),'2026-12-12T03:44:54Z')
        with self.assertRaises(AssertionError):
            Q['report'](r(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v980/completion.json'),Q['RELEASE230'],b,r,retained_success)
        with self.assertRaises(AssertionError):
            Q['generation'](Q['RELEASE230']|{'sha256':'0'*64})
        for kind,digest in Q['INPUTS227'].items():
            path=Q['VAR']/(Q['NEXT227']+'-'+kind)/'sources.json'
            data=b(dict(path=str(path),sha256=digest))
            self.assertEqual(data['source_revision'],Q['REV227'])
            self.assertEqual(data['additional_env']['JETSTREAMER_EPOCH227_98257605_RETAINED_PROFILE_SHA256'],'bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0')

    def test_new_264_release_and_compiler_placement(self):
        b,r=M['bound'],M['ref']
        release=Q['RELEASE264']
        Q['native'](release,b,r,retained_success)
        report=r(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v983/completion.json')
        self.assertEqual(Q['report'](report,release,b,r,retained_success),'2026-12-12T04:46:53Z')
        self.assertEqual(RECIPE['proposal']['cpus'],[42,43])
        self.assertEqual(M['CPUS'],{2,3})
        with self.assertRaises(AssertionError):
            Q['generation'](release | {'sha256':'0'*64})

    def test_controller_qualified_template_and_call_signatures(self):
        fresh=runpy.run_path(str(HERE/'controller227_next.py'))
        template=runpy.run_path(str(HERE.parent/'epoch227_98257605_runtime/compiler_fit.py'))
        for name in ('project','donor'):
            self.assertEqual(inspect.getsource(fresh[name]),inspect.getsource(template[name]))
        tree=ast.parse(inspect.getsource(fresh['live']))
        calls=[f for f in ast.walk(tree) if isinstance(f,ast.Call) and isinstance(f.func,ast.Name) and f.func.id=='config']
        self.assertEqual(len(calls),2)
        for call in calls:inspect.signature(fresh['config']).bind(*[None]*len(call.args))

    def test_actual_compiler_and_cache_provenance(self):
        M['donor_binding'].__globals__['success']=retained_success
        d=M['checked_compiler_donor']();self.assertEqual(d['invocation'],'27ca4e18ae1a4a9dbe33d9b4b905c58c')
        d=M['donor_binding'](M['CACHE_DONOR']);self.assertEqual(d['invocation'],'08c5422cc1f74a588d63f6690adf91d3')
        proto=runpy.run_path(str(HERE/'retained_protocol.py'))
        proto['M']['donor_binding']=M['donor_binding']
        p=proto['binding_from_receipts'](M['CACHE_DONOR'])
        self.assertEqual(p['donor_invocation'],d['invocation']);self.assertEqual(len(p['artifacts']),2)
        with self.assertRaises(AssertionError):M['donor_binding'](M['COMPILER_DONOR'])

    def test_full_selector_union_and_input(self):
        source=json.loads((SRC/'prepared/source-prospect.json').read_bytes())
        C['source_fields'](M['SOURCE'],source)
        C['recipe_fields'](RECIPE,True)
        self.assertEqual(RECIPE['tests'],PLAN['required_tests'])
        self.assertEqual(RECIPE['ignored_tests'],PLAN['required_ignored_tests'])
        self.assertEqual(len(RECIPE['tests']),17)
        self.assertEqual(len(RECIPE['ignored_tests']),4)
        self.assertEqual(hashlib.sha256((HERE/'epoch-hashes.txt').read_bytes()).hexdigest(),PLAN['checkpoint_names_sha256'])
        for key,value in [('tests',RECIPE['tests'][:-1]),('ignored_tests',RECIPE['ignored_tests'][:-1]),('window',dict(RECIPE['window'],blocks=24900)),('argv',dict(RECIPE['argv'],test=[]))]:
            with self.subTest(key=key),self.assertRaises(AssertionError):C['recipe_fields'](dict(RECIPE,**{key:value}),True)
        changed=dict(source,current_closure_claimed=True)
        with self.assertRaises(AssertionError):C['source_fields'](M['SOURCE'],changed)

    def test_layout_and_envelopes(self):
        L=runpy.run_path(str(HERE/'launch.py'));M['helper_contract'](HERE)
        dynamic={'recipe.json','runtime-settings.json','parent-sources.json','protocol-cache-binding.json'}
        for name in L['MEMBERS']-dynamic:self.assertTrue((HERE/name).is_file(),name)
        for path in HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
        self.assertEqual(M['CPUS'],{2,3});self.assertNotEqual(M['IMAGE'],M['SEED_IMAGE'])
        self.assertNotEqual(M['IMAGE_UUID'],M['SEED_UUID'])
        b={'maximum_seconds':1200,'next_routine_not_before_utc':'1970-01-01T01:00:00Z'}
        M['check_window'](b,2219)
        with self.assertRaises(AssertionError):M['check_window'](b,2220)

    def test_clone_receipt_mutations(self):
        d=M['bound'](M['CACHE_DONOR']);info=dict(path=str(M['SEED_IMAGE']),device=66305,inode=6275088,bytes=12<<30,mode=0o100600,uid=0,gid=0,links=1,
              allocated_bytes=d['target_image_postexit_allocated_bytes'],filesystem_uuid=M['SEED_UUID'],mtime_ns=1,ctime_ns=2)
        clone=dict(info,path=str(M['IMAGE']),inode=100,filesystem_uuid=M['IMAGE_UUID'])
        row=dict(schema='foundation-212-91671049-private-cache-copy-v1',donor=M['CACHE_DONOR'],compiler_donor=M['COMPILER_DONOR'],donor_invocation=d['invocation'],boot_id=d['boot_id'],original_image=info,image=clone,
             original_sha256='f'*64,clone_sha256_before_uuid_change='f'*64,fit=dict(cpus=[2,3],siblings=[66,67],margins=dict(disk=1),persistent_bytes=12<<30,ram_bytes=1<<30),
             unmounted_filesystem_check='test',consumer_check=dict(matching_consumers=0,loops=0),replay_admitted=False,publication_authorized=False)
        M['released_fields'](row,M['CACHE_DONOR'],d)
        for k,v in [('image',dict(clone,inode=info['inode'])),('image',dict(clone,filesystem_uuid=M['SEED_UUID'])),('image',dict(clone,path=str(M['SEED_IMAGE']))),('fit',dict(row['fit'],siblings=[102,103])),('clone_sha256_before_uuid_change','0'*64),('consumer_check',dict(loops=1,matching_consumers=0))]:
            with self.subTest(key=k),self.assertRaises(AssertionError):M['released_fields'](dict(row,**{k:v}),M['CACHE_DONOR'],d)


if __name__=='__main__':unittest.main()
