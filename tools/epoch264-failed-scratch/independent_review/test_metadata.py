"""Offline metadata/source checks only; no consumer scan, payload read or service call."""
import ast
import copy
import json
import runpy
import unittest
from types import SimpleNamespace
from pathlib import Path

HERE=Path(__file__).resolve().parent
L=SimpleNamespace(**runpy.run_path(str(HERE/'lineage.py')))
S=SimpleNamespace(**runpy.run_path(str(HERE/'source_review.py')))

class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.graph=L.graph()

    def test_historical_graph(self):
        g=self.graph
        self.assertEqual(len(g['receipts']),64)
        self.assertLess(g['control_bytes_read'],1<<20)
        self.assertEqual(g['common_input_bytes'],26961723602)
        self.assertEqual([r['sha256'] for r in g['verification_history']],[r[2] for r in L.INSTALLATIONS])
        self.assertFalse(g['current_authority_observed']);self.assertFalse(g['current_no_consumer_proof'])
        self.assertFalse(g['payloads_opened']);self.assertEqual(g['bytes_retired'],0)

    def test_exact_scope_and_substitution_refusal(self):
        rows=self.graph['selected_temporary_shards'];self.assertEqual(len(rows),4)
        self.assertEqual(sum(r['candidate_files'] for r in rows),270247)
        self.assertEqual(sum(r['leaf_allocated_bytes'] for r in rows),376706600960)
        self.assertEqual(self.graph['separate_unpacked_scope']['leaf_allocated_bytes'],28543459328)
        good=rows[0]
        for field,value in [('scope','unpacked/accounts'),('bytes_retired',1),('payloads_opened',True),
                            ('consumers_scanned',True),('disposition_authorized',True),('candidate_files',False),
                            ('ledger_sha256','z'*64)]:
            with self.assertRaises(AssertionError):L.classification({**good,field:value},'accounts-state/0')

    def test_control_reader_cannot_select_payloads(self):
        for p in [L.WORK/'accounts-state/0/114128536.1',L.RUN/'receipts/a.json',
                  '/etc/shadow','/var/lib/jetstreamer/snapshot.tar.zst','/var/lib/jetstreamer/../../etc/test.json']:
            with self.assertRaises(AssertionError):L.metadata_path(p)
        self.assertEqual(L.metadata_path(L.S/'terminal.json'),L.S/'terminal.json')
        self.assertNotIn('subprocess',Path(L.__file__).read_text())

    def test_pid1_evidence_must_match_original_phase(self):
        a=L.Reader().bound('build',L.pin(L.BASE/'control/build/accepted.json',L.BUILD_SHA))
        L.phase(a,'build',a['boot_id'])
        for pointer,value in [('phase','proof'),('unit','other.service'),('invocation_id','other'),
                              ('bytes_retired',1),('disposition_authorized',True)]:
            with self.assertRaises(AssertionError):L.phase({**a,pointer:value},'build',a['boot_id'])
        with self.assertRaises(AssertionError):L.phase(a,'build','a-different-boot')

    def test_retry_retarget_and_pending_reference(self):
        review=S.review()
        self.assertTrue(review['retry']['seven_inputs_unchanged'])
        self.assertFalse(review['retry']['generated_runtime_profile'])
        self.assertFalse(review['retry']['declared_old_scratch_consumer'])
        self.assertEqual(set(review['retry']['old_failure_metadata']),{'terminal','intent','drain','pid1_exit'})
        self.assertFalse(review['e230_reference']['qualification_asserted'])
        self.assertEqual(len(review['e230_reference']['sources']),6)

    def test_no_import_of_runtime_preparers(self):
        tree=ast.parse(Path(S.__file__).read_text())
        self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr in ('system','Popen') for n in ast.walk(tree)))
        imports=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='run_path']
        self.assertEqual(len(imports),1);self.assertIn("'lineage.py'",ast.unparse(imports[0]))
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='check_output']
        self.assertEqual(len(calls),1)
        self.assertIn("'show'",ast.unparse(calls[0]))

if __name__=='__main__':unittest.main()
