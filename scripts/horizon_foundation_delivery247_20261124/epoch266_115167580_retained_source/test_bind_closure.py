import copy,json,unittest
from pathlib import Path
import bind_closure as b
D=Path(__file__).resolve().parent
class ClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=json.loads((D/'source-prospect.json').read_bytes());m=json.loads((D/'receipt-map.json').read_bytes())
        cls.refs={k:m[k] for k in ('terminal','full_poh','strict_overlap','completion','drain','launch','closure','prior_source','profile','registration')}
        cls.docs={k:b.read(r) for k,r in cls.refs.items()}
        cls.contract=dict(m,expected_checkpoint=p['seam'],cold_checkpoint=p['cold'],source_inputs={'path':str(D/'source-prospect.json'),'sha256':b.PLAN_SHA})
    def test_actual_complete_closure(self):
        result=b.validate(self.refs,self.docs,self.contract)
        self.assertEqual(result['actual_predecessor_checkpoint']['next_write_version'],188292340613)
        self.assertFalse(result['output_custody_rechecked'])
    def reject(self,key,path,value):
        d=copy.deepcopy(self.docs);target=d[key]
        for p in path[:-1]:target=target[p]
        target[path[-1]]=value
        with self.assertRaises((ValueError,KeyError)):b.validate(self.refs,d,self.contract)
    def test_every_checkpoint_field(self):
        for key in b.KEYS:
            with self.subTest(key=key):self.reject('terminal',['private_output','terminal_checkpoint',key],None)
    def test_actual_invocations_and_linkage(self):
        for key,path,value in [('terminal',['invocation_id'],'0'*32),('full_poh',['verifier_invocation'],'0'*32),('launch',['owner','InvocationID'],'a'*32),('closure',['collector_invocation'],'a'*32),('completion',['full_poh','sha256'],'0'*64),('strict_overlap',['predecessor_verified_drain','sha256'],'0'*64)]:
            with self.subTest(key=key,path=path):self.reject(key,path,value)
    def test_full_and_strict_extents(self):
        for key,path,value in [('full_poh',['positions'],27989),('strict_overlap',['positions'],21682),('strict_overlap',['raw_write_end_exclusive'],188292340613),('strict_overlap',['normalized_sha256'],'X'*64),('completion',['overlap_positions'],27990),('full_poh',['full_poh_verified'],False)]:
            with self.subTest(key=key,path=path):self.reject(key,path,value)
    def test_pid1_and_drains(self):
        for key,path,value in [('closure',['worker_success','_PID'],'2'),('closure',['worker_success','__CURSOR'],'s=other'),('closure',['collector_end','_BOOT_ID'],'0'*32),('closure',['collector_state','MainPID'],'12'),('terminal',['guard','ControlGroup'],'/live'),('drain',['guarded_producer_closed'],False)]:
            with self.subTest(key=key,path=path):self.reject(key,path,value)
    def test_private_authority(self):
        for key in ['terminal','full_poh','strict_overlap','completion','drain','closure']:
            with self.subTest(key=key):self.reject(key,['publication_authorized'],True)
    def test_wrong_reference(self):
        r=copy.deepcopy(self.refs);r['terminal']['sha256']='0'*64
        with self.assertRaises(ValueError):b.validate(r,self.docs,self.contract)
if __name__=='__main__':unittest.main()
