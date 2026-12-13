import runpy
from pathlib import Path
import unittest

C=runpy.run_path(str(Path(__file__).resolve().with_name('capture.py')))


class Headers(unittest.TestCase):
    def positive(self):
        records={}
        for l,n,r,h in C['EDGES']:
            records[f'group-{l}']=dict(result=[l,r])
            for slot,prior,height in [(l,l-1,h),(r,l,h+1)]:
                records[f'header-{slot}']=dict(result=dict(blockHeight=height,blockhash=str(slot),
                    parentSlot=prior,previousBlockhash=str(prior)))
            records[f'header-{n}']=dict(error=dict(code=-32009))
        for name,row in records.items():row.update(id=name,jsonrpc='2.0')
        return records

    def test_exact_calls(self):
        q=list(C['queries']())
        self.assertEqual(len(q),12)
        self.assertEqual(len(set(x['id'] for x in q)),12)
        self.assertTrue(all(x['params'][-1]['commitment']=='finalized' for x in q))
        self.assertTrue(all(x['params'][-1]==C['OPTIONS'] for x in q if x['method']=='getBlock'))
        self.assertTrue(all(x['expected_pair'] and x['bridge'] for x in C['summary'](self.positive())))

    def test_error_alone_is_inconclusive(self):
        rows=self.positive()
        rows['header-91699448']['result']['parentSlot']+=1
        self.assertFalse(C['summary'](rows)[0]['bridge'])
        rows['header-91699447']['error']['code']=-32001
        with self.assertRaises(AssertionError):C['summary'](rows)

    def test_no_payload_or_foreign_response(self):
        for key in ('transactions','rewards'):
            rows=self.positive()
            rows['header-91712943']['result'][key]=[1]
            with self.assertRaises(AssertionError):C['summary'](rows)
        rows=self.positive()
        rows['header-91700826']['id']='header-91699447'
        with self.assertRaises(AssertionError):C['summary'](rows)


if __name__=='__main__':unittest.main()
