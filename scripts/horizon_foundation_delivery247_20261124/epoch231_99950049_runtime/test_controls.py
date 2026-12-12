"""Validate the materialized control union against the measured runtime and namespace."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'controls.py'))
N=C['N']
FMT=Path('/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt')


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, _ = N['prior']()
        bound = C['M']['bound']
        runtime = C['RUNTIME']
        profile = N['reference'](runtime/'profile.json', '437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447')
        data = bound(profile)
        cls.pins = C['measured'](data['namespace']['sha256'], data['candidate_ready'], profile['sha256'],
                                 'a8ff23e429f8a97775f7bbfa60b99519ee264ba7d38c1ce35189c51caaee5e15')
        paths = [C['FLEET'], C['ROSTER'].with_suffix('.rs'), C['COL']/'main.rs', C['COL']/'terminal.rs']
        paths.extend(C['ROSTER']/name for name in ('allocation.rs','focused.rs','overlap231.rs',
                                                   'retained231_99950049.rs','verification_handoff.rs'))
        paths.extend(C['COL']/'terminal'/name for name in ('hourly231.rs','hourly231_retained_99950049_poh.rs'))
        paths.extend(path.relative_to(C['T']) for path in (C['T']/C['NEW']).glob('*.py'))
        cls.files = {path:(C['T']/path).read_text() for path in paths}

    def test_every_rendered_compiler_source_parses(self):
        for p,s in self.files.items():
            with self.subTest(path=p):
                if p.suffix=='.rs':
                    subprocess.run([str(FMT),'--edition','2024','--config','skip_children=true','--emit','stdout'],input=s,text=True,stdout=subprocess.DEVNULL,check=True)
                else:ast.parse(s,filename=str(p))

    def test_registered_scope_and_images(self):
        roster=self.files[C['ROSTER'].with_suffix('.rs')]
        for name in ('99941839','99950049'):
            self.assertIn('Some(RETAINED_'+name+'_231_FLAG)',roster)
            self.assertIn('let retained_'+name+'_group',roster)
            self.assertIn('scope.unit != RETAINED_'+name+'_231.unit',roster)
        for k in ('profile','preflight'):
            self.assertIn(self.pins[k],self.files[C['FLEET']])
        f=self.files[C['ROSTER']/'retained231_99950049.rs']
        for k in ('worker','node','layout','request','fixture_iid','candidate','namespace'):
            self.assertIn(self.pins[k],f)
        self.assertIn('verified["original_unit_succeeded"]==false',f)
        self.assertIn('overlap["positions"]==15114',f)

    def test_collector_registration_and_closure(self):
        rs=self.files[C['COL']/'terminal/hourly231_retained_99950049_poh.rs']
        for s in ['strict231_recovery::completion(PRIOR_DRAIN)','before.versions.first_raw==Some(118278697028u64)','before.versions.next_raw==Some(118351150055u64)','checkpoints.len() == 3','const OVERLAP_END: u64 = 99_941_839','source_fields(s,&c,&terminal)','snapshot-99941839-6Hoq','snapshot-99950049-DiTC','result"]==row["block"]']:
            self.assertIn(s,rs)
        self.assertIn(self.pins['worker'],self.files[C['COL']/'terminal/hourly231.rs'])
        for schema in ('compare-retained231-99950049-strict-overlap','check-retained231-99950049-full-overlap-completion'):
            for p in [C['COL']/'main.rs',C['NEW']/'verify_private.py']:self.assertIn(schema,self.files[p])

    def test_finalized_source_pages_and_edges(self):
        path=next(Path(k) for k in self.source['metadata_refs'] if k.endswith('/finalized-source-v1.json'))
        manifest=json.loads(path.read_bytes());slots=[]
        def proven(ref):
            data=Path(ref['path']).read_bytes();self.assertEqual(hashlib.sha256(data).hexdigest(),ref['sha256'])
            return json.loads(data)
        for row in manifest['pages']:
            for key in ('request','response'):
                self.assertEqual(row[key]['sha256'],self.source['metadata_refs'][row[key]['path']])
            request,response=(proven(row[k]) for k in ('request','response'))
            self.assertEqual(request['id'],response['id'])
            self.assertEqual(len(response['result']),row['count'])
            slots.extend(response['result'])
        self.assertEqual(slots,self.source['finalized_new_slots'])
        self.assertEqual(len(set(slots)),7300)
        for key,row in manifest['edges'].items():
            proof=proven(row['existing_proof']) if 'existing_proof' in row else {k:proven(row[k]) for k in ('request','response')}
            self.assertEqual(proof['response']['result'],row['block'])
            self.assertEqual(proof['request']['params'][0],int(key))

    def test_successor_cpu_placement_is_separate_from_namespace(self):
        code=self.files[C['NEW']/'prepare_deployment.py']
        namespace={'__file__':str(HERE/'prepare_deployment.py'),'__name__':'source_check'}
        exec(compile(code,'prepare_deployment.py','exec'),namespace)
        original=dict(producer_cpus='0-5',guard_cpu=7,watcher_cpu=6,exclusive_cpus='0-7,64-71',
                      properties={'AllowedCPUs':'0-5','MemorySwapMax':'0'},namespace='verified')
        runtime=namespace['runtime_cpu_profile']
        result=runtime(original)
        self.assertEqual((result['producer_cpus'],result['watcher_cpu'],result['guard_cpu'],result['exclusive_cpus']),
                         ('38-43',44,45,'38-45,102-109'))
        self.assertEqual(original['properties']['AllowedCPUs'],'0-5')
        self.assertEqual(result['namespace'],original['namespace'])
        self.assertIn("ns['fixture']['cpus']==[7]",code)
        for field,value in [('guard_cpu',45),('producer_cpus','38-43'),('watcher_cpu',44),('exclusive_cpus','38-45,102-109')]:
            with self.assertRaises(AssertionError):runtime(original|{field:value})
        focused=self.files[C['ROSTER']/'focused.rs']
        for fragment in ['cpus: "38-43", ..DIRECT_99926737_231','all_cpus: "38-45", exclusive: "38-45,102-109"',
                         'guard_cpu: 45, terminal_cpu: 44','for cpu in 38..46']:
            self.assertIn(fragment,focused)
        self.assertIn('admin_cores: ("44", "44,108"), verify_cores: ("38-41", "38-41,102-105")',
                      self.files[C['ROSTER']/'verification_handoff.rs'])
        self.assertIn('selected = set(range(38,46))',self.files[C['NEW']/'launch.py'])
        self.assertIn('["exclusive_cpus"]=="38-45,102-109"',self.files[C['FLEET']])

    def test_operator_paths_and_unchanged_authority(self):
        ver=self.files[C['NEW']/'verify_private.py']
        self.assertIn('compare-retained231-99950049-strict-overlap',ver)
        pre=self.files[C['NEW']/'prepare_deployment.py'];self.assertIn('floor>0',pre)
        self.assertIn('99919374,99926737,99934488,99941839,99950049',pre)
        self.assertIn('original_unit_succeeded',self.files[C['NEW']/'launch.py'])
        self.assertIn("HERE/'prepare_verification.py'", self.files[C['NEW']/'finish_controls.py'])
if __name__=='__main__':unittest.main()
