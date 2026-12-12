import copy,json,struct,unittest
from pathlib import Path
import prepare_prospect as p
class MetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture=p.get(p.D/'finalized/finalized.json');cls.raw=(p.D/'raw_index.raw').read_bytes()
    def test_real_finalized_and_raw_match(self):
        self.assertEqual(p.metadata(self.capture,self.raw),dict(positions=6307,blocks=5200,skips=1107,indexed_bytes=4853595721))
    def test_all_extents_and_byte_continuity(self):
        old,a=p.rows(self.raw,p.FIRST,p.SEAM);new,b=p.rows(self.raw,p.NEW,p.LAST);all_,c=p.rows(self.raw,p.FIRST,p.LAST)
        self.assertEqual(old+new,all_);self.assertEqual(c['indexed_bytes'],a['indexed_bytes']+b['indexed_bytes']);self.assertEqual(c['positions'],27990)
    def test_wrong_scope_slots_or_digest(self):
        for key,value in [('first_slot',p.NEW+1),('last_slot',p.LAST+1),('payload_bytes_read',1),('finalized_slots',[])]:
            c=copy.deepcopy(self.capture);c[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.metadata(c,self.raw)
        c=copy.deepcopy(self.capture);c['pages'][0]['response']['sha256']='0'*64
        with self.assertRaises(AssertionError):p.metadata(c,self.raw)
    def test_header_or_count_changes(self):
        for key in ['blockhash','parentSlot','previousBlockhash','blockHeight','blockTime']:
            c=copy.deepcopy(self.capture);c['edges'][str(p.LAST)][key]=None
            with self.subTest(key=key),self.assertRaises(AssertionError):p.metadata(c,self.raw)
        c=copy.deepcopy(self.capture);c['pages'][0]['count']+=1
        with self.assertRaises(AssertionError):p.metadata(c,self.raw)
    def test_raw_offset_drift_or_overflow(self):
        offset=(p.NEW-266*432000)*12
        for a,b in [(1,0),(2**64-1,1)]:
            raw=bytearray(self.raw);struct.pack_into('<QI',raw,offset,a,b)
            with self.subTest(a=a,b=b),self.assertRaises(AssertionError):p.rows(raw,p.NEW,p.LAST)
if __name__=='__main__':unittest.main()
