"""Read-only checks of the real held inputs and false successor evidence."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).parent
NS=runpy.run_path(str(HERE/'namespace.py'))
SEAL=runpy.run_path(str(HERE/'seal_profile.py'))


class Preparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=NS['profile']()
        cls.custody=NS['bound'](cls.profile['bootstrap_custody'])

    def test_exact_held_namespace_profile(self):
        p=self.profile
        self.assertEqual((p['first_slot'],p['last_slot']),(115133734,115139016))
        self.assertEqual([r['kind'] for r in p['readonly_bindings']],['bootstrap','index','index','index','genesis'])
        self.assertEqual(p['readonly_bindings'][0]['size'],16462310613)
        self.assertTrue(all(str(NS['RUN']) in r['destination'] for r in p['readonly_bindings']))
        self.assertIn('--qualification-end-slot=115139016',p['argv'])
        self.assertFalse(p['production_admitted'])
        self.assertFalse(p['publication_authorized'])

    def test_direct_intake_rejects_identity_and_incomplete_custody(self):
        changes=[('producer_drained',False),('readback_drained',False),('single_copy',False),
                 ('slot',115121901),('generation',1641767235435626),('bytes',16442948465),
                 ('sha256','0'*64),('crc32c_base64','bad'),('md5_base64','bad'),('inode',0)]
        for key,value in changes:
            with self.subTest(key=key):
                d=deepcopy(self.custody);d[key]=value
                with self.assertRaises(AssertionError):NS['direct_bootstrap'](d,self.profile['source'])

    def test_direct_intake_rejects_foreign_source(self):
        source=dict(self.profile['source'],sha256='0'*64)
        with self.assertRaises(AssertionError):NS['direct_bootstrap'](self.custody,source)

    def cursor_case(self,delta=987):
        warm=deepcopy(self.profile['reference'])
        cold=dict(warm,write_count=0,next_write_version=warm['next_write_version']+delta)
        receipt={'result':{'comparison':{'consensus_match':True,'differing_consensus_fields':[],
                    'write_version_cursor_match':delta==0}},
                 'cursor_comparison':{'warm_next_write_version':warm['next_write_version'],
                    'cold_next_write_version':cold['next_write_version'],'cold_minus_warm':delta,
                    'consensus_fields_compared':list(SEAL['FIELDS']),'verified_normalized_history':False}}
        return receipt,warm,cold

    def test_actual_cursor_difference_is_derived_not_inherited(self):
        for delta in (0,987,-987,4494121):
            self.assertEqual(SEAL['validate_bank_cursor'](*self.cursor_case(delta)),delta)

    def test_all_eight_consensus_drifts_are_rejected(self):
        for key in SEAL['FIELDS']:
            with self.subTest(key=key):
                receipt,warm,cold=self.cursor_case();value=cold[key]
                cold[key]=not value if isinstance(value,bool) else value+1 if isinstance(value,int) else value+'x'
                with self.assertRaises(ValueError):SEAL['validate_bank_cursor'](receipt,warm,cold)

    def test_genuine_new_bank_cursor_and_consensus(self):
        receipt=NS['bound'](NS['ref']('/var/lib/jetstreamer/horizon266-115139016-frozen-bank-dec10-v1/verified-drain.json'))
        self.assertTrue(receipt['producer_drained'] and receipt['guard_drained'])
        self.assertEqual(receipt['result']['invocation_id'],'0c406972016a4817bd718155e8931de5')
        warm=self.profile['reference'];cold=receipt['result']['checkpoint']
        self.assertEqual(SEAL['validate_bank_cursor'](receipt,warm,cold),4557591)
        self.assertEqual(cold['next_write_version'],188195934302)
        self.assertFalse(receipt['cursor_comparison']['verified_normalized_history'])

    def test_false_cursor_or_normalization_verdict_is_rejected(self):
        for key,value in [('cold_minus_warm',4494120),('warm_next_write_version',0),
                          ('cold_next_write_version',0),('verified_normalized_history',True),
                          ('consensus_fields_compared',[])]:
            with self.subTest(key=key):
                receipt,warm,cold=self.cursor_case();receipt['cursor_comparison'][key]=value
                with self.assertRaises(ValueError):SEAL['validate_bank_cursor'](receipt,warm,cold)
        receipt,warm,cold=self.cursor_case();cold['write_count']=1
        with self.assertRaises(ValueError):SEAL['validate_bank_cursor'](receipt,warm,cold)


if __name__=='__main__':unittest.main()
