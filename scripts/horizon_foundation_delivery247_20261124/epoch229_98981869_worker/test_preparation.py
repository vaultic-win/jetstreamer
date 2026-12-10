"""Offline admission negatives. No host census, service, compiler or payload read."""
import ast
import copy
import json
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
G = 1 << 30

class FakePath:
    def __init__(self, path): self.path = str(path)
    def __truediv__(self, leaf): return FakePath(self.path+'/'+str(leaf))
    def stat(self): return SimpleNamespace(st_dev=99)
    def glob(self, pattern): return []
    def read_text(self):
        if self.path == '/proc/meminfo': return 'MemAvailable: 1073741824 kB\n'
        if '/cpu30/' in self.path: return '30,94'
        if '/cpu31/' in self.path: return '31,95'
        raise AssertionError(self.path)

class FitTests(unittest.TestCase):
    def setUp(self):
        self.m = runpy.run_path(str(HERE/'fit.py'))
        self.g = self.m['live'].__globals__
        self.owner = dict(ActiveState='active', MainPID='101', InvocationID='a'*32,
            AllowedCPUs='32-35', MemoryMax=str(144*G), ControlGroup='/system.slice/horizon-peer.service', MemorySwapMax='0')
        self.c = dict(schema='foundation-active-capacity-census-v1', recorded_unix_seconds=100,
            filesystem_device=99, capacity=dict(fits=True, protected_226_suffix_state='verified-closed',
            available_disk_bytes=1000*G, required_disk_bytes=100*G, host_total_memory_bytes=1000*G,
            required_hard_memory_bytes=400*G, available_memory_bytes=800*G, required_remaining_memory_bytes=300*G,
            guard_floor_bytes=8*G), owners={'horizon-peer.service': {'systemd': copy.deepcopy(self.owner)}},
            periodic_guards={'peer': dict(timer='peer.timer', timer_invocation_id='b'*32, unit='peer-guard.service', guard_floor_bytes=8*G),
                             'bank': dict(timer='bank.timer', timer_invocation_id='c'*32, unit='bank-guard.service', guard_floor_bytes=300*G)})
        self.services = 'horizon-peer.service loaded active running peer'
        self.held = {'held-receiver': dict(active=False, application_ram_bytes=26*G)}
        def props(name, keys):
            if name.endswith('.timer'):
                p = self.c['periodic_guards'][name.split('.')[0]]
                row = dict(ActiveState='active', InvocationID=p['timer_invocation_id'], Unit=p['unit'])
            elif name.endswith('-guard.service'): row = dict(AllowedCPUs='38')
            else: row = self.owner
            return {k: row[k] for k in keys}
        def ref(p):
            return {'sha256': '4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c' if str(p).endswith('auxiliary.py') else '3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609'}
        self.g.update(Path=FakePath, KIT=HERE, time=SimpleNamespace(time=lambda:100),
            os=SimpleNamespace(statvfs=lambda _:SimpleNamespace(f_bavail=1000*G, f_frsize=1),cpu_count=lambda:128),
            run=lambda *a:self.services, props=props, ref=ref,
            runpy=SimpleNamespace(run_path=lambda p: {'receivers': lambda:copy.deepcopy(self.held)} if p.endswith('auxiliary.py') else {'direct_266_owners':lambda:{}}))
    def fit(self): return self.m['live'](self.c, FakePath('/kit'), {30,31}, 24*G+(64<<20), 64<<20)
    def test_registered_bank_floor_and_held_ram(self):
        r=self.fit(); self.assertEqual(r['held_and_auxiliary_ram_bytes'],26*G)
        self.assertEqual(r['margins']['hard_ram'],1000*G-400*G-24*G-(64<<20)-26*G)
        self.assertEqual(r['siblings'],[94,95])
    def test_unknown_compiler_rejected(self):
        self.services += '\nqa-foreign-compiler.service loaded active running compiler'
        with self.assertRaises(AssertionError):self.fit()
    def test_changed_invocation_rejected(self):
        self.owner['InvocationID']='d'*32
        with self.assertRaises(AssertionError):self.fit()
    def test_smt_collision_rejected(self):
        self.owner['AllowedCPUs']='94';self.c['owners']['horizon-peer.service']['systemd']=copy.deepcopy(self.owner)
        with self.assertRaises(AssertionError):self.fit()
    def test_held_ram_shortfall_rejected(self):
        self.c['capacity']['host_total_memory_bytes']=450*G
        with self.assertRaises(AssertionError):self.fit()
    def test_stale_census_rejected(self):
        self.c['recorded_unix_seconds']=0
        with self.assertRaises(AssertionError):self.fit()

class SourceTests(unittest.TestCase):
    def test_exact_git_materialization_and_tamper_negative(self):
        materialize=runpy.run_path(str(HERE/'source.py'))['materialize']
        repo=HERE.parents[2]
        revision=json.loads((HERE/'recipe.json').read_bytes())['commit']
        manifest=json.loads((HERE/'worker-sources.json').read_bytes())
        with tempfile.TemporaryDirectory(prefix='229-source-only-') as tmp:
            root=Path(tmp);destination=root/'source';destination.mkdir()
            self.assertEqual(materialize(repo,revision,HERE/'worker-sources.json',destination,os.environ.copy()),281)
            self.assertEqual((destination/'historical-runtime/fixtures/epoch229-98981869-tx116.bin').stat().st_size,415)
            manifest[0]['sha256']='0'*64
            bad=root/'bad.json';bad.write_text(json.dumps(manifest));other=root/'rejected';other.mkdir()
            with self.assertRaises(AssertionError):materialize(repo,revision,bad,other,os.environ.copy())
    def test_deadline_requires_compiler_and_custody_room(self):
        m=runpy.run_path(str(HERE/'launch.py'))
        binding={'next_routine_not_before_utc':'1970-01-01T01:00:00+00:00'}
        m['check_window'](binding,2519)
        for now in (2520,3599,3600):
            with self.assertRaises(AssertionError):m['check_window'](binding,now)
    def test_real_recipe_preserves_tests_and_final_stdio(self):
        recipe=json.loads((HERE/'recipe.json').read_bytes())
        self.assertEqual(len(recipe['argv']),7)
        tests=[a[a.index('--')-1] for a in recipe['argv'][1:]]
        self.assertEqual(len(set(tests)),6)
        self.assertEqual(tests[-1],'worker_remains_alive_across_framed_requests')
        self.assertIn('runtime::epoch230_bank::cold_98981869_preserves_every_other_native_lock',tests)
        self.assertIn('runtime::epoch230_bank::cold_98979572_preserves_every_other_native_lock',tests)
        self.assertTrue(all('--offline' in a and '--locked' in a for a in recipe['argv']))
    def test_namespace_and_private_cgroup_checks_are_retained(self):
        s=(HERE/'build.py').read_text();ast.parse(s)
        self.assertIn("socket.if_nameindex()}=={'lo'}",s)
        self.assertNotIn('/sys/class/net',s)
        self.assertIn('os.sched_getaffinity(0)=={30,31}',s)
        self.assertIn("(cg/'memory.swap.max').read_text())==0",s)
        self.assertIn('len(transcript)==6',s)
    def test_all_scripts_parse(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))

if __name__=='__main__':unittest.main()
