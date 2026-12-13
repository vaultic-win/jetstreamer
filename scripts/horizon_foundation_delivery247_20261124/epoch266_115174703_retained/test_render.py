"""Test the overlay in memory against Git objects without sealing or qualifying anything."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import unittest


HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / 'render.py'))
L = runpy.run_path(str(HERE / 'launch.py'))
V = runpy.run_path(str(HERE / 'verify_private.py'))
D = runpy.run_path(str(HERE / 'prepare_deployment.py'))
REQ = runpy.run_path(str(HERE / 'seal_dispatch.py'))['REQUIRED_TESTS']
C = R['cur']
NR, CMP, FLEET = (R[key] for key in ('NR', 'CMP', 'FLEET'))
COL = CMP + 'terminal/hourly_retained230_next.rs'
HANDOFF = NR + '/verification_handoff.rs'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(name):
    donor = R['CORRECTED_FLEET'] if name == FLEET else R['DONOR']
    return R['git']('show', donor + ':' + name).decode()


class TestOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.input = {name:source(name) for name in [
            NR + '.rs', NR + '/disk230.rs', NR + '/focused.rs', HANDOFF,
            FLEET, CMP + 'main_retained230_next.rs', CMP + 'terminal_retained230_next.rs', COL,
        ]}
        cls.values = dict(cls.input)
        cls.changed, cls.added = R['render266'](cls.values)

    def test_exact_inputs_and_both_preserved_roots(self):
        self.assertEqual(set(self.changed), set(self.input))
        self.assertEqual(set(self.added), set(R['MODULES']))
        self.assertEqual(len(self.values), 10)
        self.assertEqual(sha(self.input[FLEET].encode()), R['CORRECTED_FLEET_SHA'])
        for name in self.changed:
            unknown = dict(self.input)
            unknown[name] += '\n'
            with self.assertRaises(AssertionError, msg=name):
                R['render266'](unknown)
        fleet = self.values[FLEET]
        body = R['block'](fleet,'fn run_root(')
        for suffix in ('91692166_212','91692166_212_V2','115167580_266','115174703_266'):
            self.assertIn('RETAINED_'+suffix+'_UNIT',body)
            self.assertIn('RETAINED_'+suffix+'_ROOT',body)

    def test_chain_and_exact_previous_cursors(self):
        self.assertEqual(len(C['checkpoint_chain']), 7)
        for row in C['checkpoint_chain'][1:]:
            self.assertEqual(len(row), 10)
            self.assertIn(R['checkpoint'](row), self.values[COL])
        self.assertEqual(C['new_segment']['positions'], 7123)
        self.assertEqual(C['new_segment']['blocks'], 6400)
        self.assertEqual(C['new_segment']['skips'], 723)
        self.assertEqual(C['overlap']['positions'], 33847)
        self.assertEqual(C['overlap']['checkpoint']['next_write_version'], 188318781042)
        self.assertFalse(C['cursor_policy']['normalize'])
        self.assertFalse(C['cursor_policy']['historical_delta_may_be_applied'])
        self.assertIn('strict["raw_write_end_exclusive"]==188292340613_u64',
                      self.values[R['MODULES'][1]])
        self.assertIn('const RAW_OVERLAP_END: u64 = 188_318_781_042;',
                      self.values[R['MODULES'][1]])

    def test_compiler_selectors_and_handoff(self):
        bodies='\n'.join(self.values.values())+'\n'+(HERE/'contract.rs').read_text()
        selectors=json.loads((HERE/'selectors.json').read_bytes())
        self.assertEqual({k:len(t) for k,t in selectors.items()},dict(native=13,fleet=3,collector=6))
        for kind,rows in selectors.items():
            self.assertEqual(tuple(row['name'] for row in rows),REQ['roster' if kind=='native' else kind])
            for row in rows:
                self.assertIn('fn '+row['name'].split('::')[-1]+'(',bodies)
        for actor in (V['DISPATCH'], V['UNIT'], V['COLLECTION'], V['ACTOR_SOURCE']):
            self.assertIn(actor,self.values[HANDOFF])
        for text in ('timeout=3600','timeout=1800','RuntimeMaxSec=6300'):
            self.assertIn(text,(HERE/'verify_private.py').read_text())
            self.assertIn(text,self.values[HANDOFF])
        self.assertEqual(L['FLAG'],'--retained266-115174703-disk-quote')
        self.assertEqual(L['UNIT'],V['PRODUCER'])
        self.assertEqual(L['VERIFIER'],V['DISPATCH'])
        self.assertEqual(L['VERIFIER_COLLECT'],V['COLLECTION'])
        self.assertEqual(V['RUNTIME'],D['RUNTIME'])
        self.assertEqual(V['RUNTIME'],L['STATE'])
        self.assertEqual(V['STATE'],L['VERIFICATION_DIR'])
        self.assertEqual(V['ROOT'],L['ROOT'])

    def test_static_sealed_members_and_projectors(self):
        self.assertEqual(D['EXPECTED_METADATA'],R['pin'])
        self.assertEqual(sha((HERE/'disk_startup.py').read_bytes()),L['STARTUP']['sha256'])
        for name in ('account_controller.py','account_controller_v1.py'):
            self.assertEqual((HERE/name).read_bytes(),(HERE.parent/'epoch212_91692166_retained_retry_v2'/name).read_bytes())
        for actor in ('launch.py','verify_private.py'):
            body=(HERE/actor).read_text()
            self.assertIn('source_helper()["qualified_controls"]',body)
            self.assertNotIn('PUBLISHED_SOURCE_MAP',body)
            path=HERE/'source_policy.py'
            pin=sha(path.read_bytes()) if path.is_file() else '@@E266_POLICY_SHA@@'
            self.assertEqual(body.count(pin),1)
        if (HERE/'source_policy.py').exists():
            runtime,assets=D['deployment_rows'](Path('/unchanged'),lambda p:p)
            self.assertEqual((len(runtime),len(assets)),(13,6))
            self.assertEqual(assets[0][2],0o555)
            self.assertTrue(all(item[2]==0o444 for item in runtime+assets[1:]))
            self.assertIn('source_gate.py',[item[0] for item in runtime])

    def test_selector_identifiers_are_exact(self):
        # The private overlay may publish new aliases. No old signature becomes current.
        for key in ('PROFILE','PREFLIGHT'):
            self.assertEqual(L[key]['sha256'],R['pin'][key.lower()+'.json'])
            self.assertNotEqual(L[key]['sha256'],R['d'][key.lower()+'.json'])
            for name in (R['MODULES'][0], COL, FLEET):
                self.assertIn(L[key]['sha256'], self.values[name])
        self.assertEqual(V['LAST_HASH'],C['terminal_blockhash'])
        self.assertEqual(V['ACCOUNTS'],C['terminal_accounts_hash'])
        for path in HERE.glob('*.py'):
            ast.parse(path.read_bytes())


if __name__=='__main__':
    unittest.main()
