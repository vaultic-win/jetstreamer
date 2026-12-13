"""Source-only proof of the two dispatch routes and corrected E212 root overlay."""
from pathlib import Path
import hashlib
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
R=runpy.run_path(str(HERE/'render.py'))
S=runpy.run_path(str(HERE/'source_gate.py'))


def sha(data):return hashlib.sha256(data).hexdigest()


class TestOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files,cls.overlay=R['render']()
        cls.production=R['PRODUCTION']
        cls.policy=json.loads((cls.production/'source-policy.json').read_bytes())

    def test_exact_aliases_and_both_prior_production_roots(self):
        record=self.overlay
        self.assertEqual(record,json.loads((self.production/'overlay.json').read_bytes()))
        self.assertEqual(self.policy['paths'],record['paths'])
        self.assertEqual(len(record['paths']),26)
        self.assertEqual(len({entry['compiled_copy'] for entry in record['paths'].values()}),26)
        self.assertEqual(len(record['changed']),8)
        self.assertEqual(len(record['retained_aliases']),24)
        self.assertEqual(len(self.policy['retained']),1006)
        self.assertTrue(record['retained_aliases'].items()<=self.policy['retained'].items())
        self.assertEqual(self.policy['retained'][R['ROOT_ALIAS']],R['ROOT_SHA'])
        for name,text in self.files.items():
            row=record['paths'][name]
            self.assertEqual(sha(text.encode()),row['compiled_sha256'])
            self.assertEqual((TREE/row['compiled_copy']).read_text(),text)
        fleet=self.files[R['FLEET']]
        self.assertIn('RETAINED_91692166_212_V2_ROOT.into()',fleet)
        self.assertIn('RETAINED_91692166_212_ROOT.into()',fleet)
        self.assertEqual(record['selectors']['fleet'][-2:],R['ROOT_TESTS'])

    def test_dispatch_routes_keep_original_scopes(self):
        module=self.files[R['MODULE']]
        self.assertEqual(module.count('let selected = self.selected_after266_retained(stage, &target)?;'),1)
        self.assertIn('return self.selected_after212_v2(stage, target);',module)
        self.assertIn('ensure!(target.as_os_str() == destination(old.state).as_os_str()',module)
        for e,row in zip((212,264),R['SELECTORS'],strict=True):
            actor,expected=S['PEERS'][e]
            self.assertEqual(actor,R['ACTORS'][e])
            body=(TREE/actor).read_bytes()
            self.assertEqual(sha(body),expected)
            self.assertIn('fn '+row['selector'].split('::')[-1]+'()',module)
            self.assertEqual(module.count(actor),1)
            original=S['WORKER212'] if e==212 else S['WORKER']
            self.assertEqual(module.count(original),1)
            published=self.policy['paths'].get(original,{}).get('compiled_copy',original)
            self.assertIn(sha((TREE/published).read_bytes()).encode(),body)
            for phrase in (b'joint_scope=scope_ref',b'scope=scope["worker_scope"]',b'old["actor"]["path"]',
                           b'held_receiver_ram',b'assert_same_running'):
                self.assertIn(phrase,body)

    def test_foreign_or_duplicate_route_rejected(self):
        original=runpy.run_path(str(R['PAST']/'render.py'))['render']()[0][R['MODULE']]
        for bad in (original.replace('after212_v2_replacement','other'),original.replace(S['ACTOR'],'elsewhere'),
                    original.replace(S['WORKER212'],'elsewhere'),R['apply'](original)):
            with self.assertRaises(AssertionError):R['apply'](bad)

    def test_composed_selectors_and_digest_bindings(self):
        peer=[dict(name=t['selector'],ignored=t['ignored']) for t in R['SELECTORS']]
        self.assertEqual(self.overlay['selectors']['native'][-2:],peer)
        self.assertEqual({k:len(v) for k,v in self.overlay['selectors'].items()},
                         dict(native=15,collector=6,fleet=5))
        for selectors in self.overlay['selectors'].values():
            self.assertEqual(len(selectors),len({row['name'] for row in selectors}))
        helper=self.production/'source_policy.py'
        self.assertEqual(sha((self.production/'source-policy.json').read_bytes()),runpy.run_path(str(helper))['POLICY_SHA'])
        for filename in ('verify_private.py','launch.py'):
            self.assertEqual((self.production/filename).read_text().count(sha(helper.read_bytes())),1)


if __name__=='__main__':unittest.main()
