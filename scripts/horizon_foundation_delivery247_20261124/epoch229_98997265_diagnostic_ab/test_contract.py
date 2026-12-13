"""Offline synthetic preparation checks. Never invoke the actor or host tools."""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import json
import runpy
import unittest
P=runpy.run_path(str(Path(__file__).with_name('prepare.py')))
C=P['C']

class Contract(unittest.TestCase):
    def args(self):
        r=lambda p:{'path':p,'sha256':'a'*64}
        return dict(binary=r(str(C['CONTROL']/'diagnostic-ab')),
            compiler_acceptance=r(P['BUILD']+'/accepted-build.json'),
            executables={x:r('/usr/bin/'+x) for x in ('journalctl','curl','openssl')},
            report=r('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1064/completion.json'),
            fresh_fit=r(str(C['CONTROL']/'fresh-fit.json')),deadline=2000,
            output_device=1,output_inode=2,revision='b'*40)

    def test_exact_source_binding(self):
        self.assertEqual(P['source_check']()['role229'],P['ROLE_SHA'])
        self.assertEqual(P['source_check']()['fit'],P['FIT_SHA'])

    def test_contract_budget(self):
        x=P['admission'](**self.args())
        self.assertEqual((x['cpus'],x['excluded_siblings']),([0,1],[64,65]))
        self.assertEqual((x['ram_bytes'],x['output_bytes']), (512<<20,64<<20))
        self.assertEqual((x['runtime_seconds'],x['headroom_seconds']),(90,150))
        self.assertEqual(x['phase'],'A+B')
        self.assertFalse(x['source_qualified'])
        self.assertFalse(x['replay_authorized'])

    def test_no_foreign_binary(self):
        a=self.args();a['binary']['path']='/tmp/foreign'
        with self.assertRaises(AssertionError):P['admission'](**a)

    def test_no_missing_asset(self):
        a=self.args();del a['executables']['openssl']
        with self.assertRaises(AssertionError):P['admission'](**a)

    def test_no_foreign_transport(self):
        a=self.args();a['executables']['curl']['path']='/tmp/curl'
        with self.assertRaises(AssertionError):P['admission'](**a)

    def test_no_empty_digest(self):
        a=self.args();a['executables']['openssl']['sha256']='0'*64
        with self.assertRaises(AssertionError):P['admission'](**a)

    def test_foreign_compiler(self):
        a=self.args();a['compiler_acceptance']['path']='/tmp/acceptance'
        with self.assertRaises(AssertionError):P['admission'](**a)

    def test_no_zero_directory_identity(self):
        a=self.args();a['output_inode']=0
        with self.assertRaises(AssertionError):P['admission'](**a)

    def test_window_boundary(self):
        C['window'](2000,1759)
        for t in [199,1760,2000,2001]:
            with self.assertRaises(AssertionError):C['window'](2000,t)

    def test_one_exact_request(self):
        r=P['request']()
        self.assertEqual(r['method'],'getTransaction')
        self.assertEqual(r['params'][0],P['SIG'])
        self.assertEqual(r['params'][1],dict(commitment='finalized',encoding='base64',maxSupportedTransactionVersion=0))
        self.assertEqual(P['URL'],'https://api.mainnet-beta.solana.com')

    def test_exact_permit(self):
        x=P['permit'](admission_sha='a'*64,invocation='b'*32,pid=100,ticks=100,
                      service_start=1000,issued=1002,expires=1090)
        self.assertEqual(x['expires_unix_seconds'],1090)
        self.assertEqual(x['unit'],P['UNIT'])

    def test_permit_not_extended(self):
        for change in [dict(expires=1091),dict(issued=1016),dict(expires=1071),dict(pid=1)]:
            a=dict(admission_sha='a'*64,invocation='b'*32,pid=100,ticks=100,
                   service_start=1000,issued=1002,expires=1090);a.update(change)
            with self.assertRaises(AssertionError):P['permit'](**a)

    def test_recipe_requires_backend_negative(self):
        r=P['build_recipe']('a'*64)
        self.assertEqual((r['ordinary_tests'],r['explicit_ignored_tests']),(14,1))
        self.assertEqual(len(r['commands']),4)
        self.assertIn('--ignored',r['commands'][2])
        self.assertIn('--exact',r['commands'][2])
        self.assertEqual(r['command_environment']['2']['E229_DIAGNOSTIC_OPENSSL_SHA256'],'a'*64)
        self.assertEqual(len(r['compiler']['dependencies']),3)
        self.assertFalse(r['actual_native_tests_run'])

    def test_source_only_python(self):
        for name in ('prepare.py','contract.py'):
            source=Path(__file__).with_name(name).read_text()
            tree=ast.parse(source)
            imports={n.names[0].name for n in ast.walk(tree) if isinstance(n,ast.Import)}
            self.assertTrue(imports.isdisjoint({'subprocess','socket','urllib','requests'}))
        rust=(P['ROOT']/P['RUST']).read_text()
        self.assertIn('env_clear()',rust)
        self.assertIn('"--max-redirs"',rust)
        self.assertIn('"--retry"',rust)
        self.assertIn('signature_to_trace_binding_proven',rust)
        self.assertNotIn('getBlock',rust)

if __name__=='__main__':unittest.main()
