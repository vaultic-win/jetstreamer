"""Read only the pinned census, source and immutable metadata; use temporary kit templates."""
from pathlib import Path
import hashlib
import json
import runpy
import struct
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
binder = runpy.run_path(str(HERE/'bind_closure.py'))
kit = runpy.run_path(str(HERE/'prepare_source_kit.py'))
plan = binder['bound'](dict(path=str(binder['PLAN']),sha256=binder['PLAN_SHA']))
def load(ref):
    data = Path(ref['path']).read_bytes()
    assert hashlib.sha256(data).hexdigest()==ref['sha256']
    return json.loads(data)

class RetainedSource(unittest.TestCase):
    def test_complete_raw_index_against_finalized_history(self):
        raw=Path(plan['index']['path']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),plan['index']['sha256'])
        prior=load(plan['prior_packet'])
        actual=load(plan['census'])
        self.assertEqual(actual['predecessor_source'],load(plan['prior_compiler_acceptance'])['proposal'])
        slots=load(prior['prefix_source'])['finalized_slots']+load(prior['suffix_source'])['finalized_slots']
        for census_ref in [prior['census'],plan['census']]:
            census=load(census_ref)
            for row in census['pages']:
                q,r=load(row['request']),load(row['response'])
                self.assertEqual(q['id'],r['id'])
                self.assertEqual(q['params'],[row['first'],row['last'],{'commitment':'finalized'}])
                slots.extend(r['result'])
        for name,start,end in [('full',99665645,99698428),('overlap',99665645,99689371),('new',99689372,99698428)]:
            total=0;blocks=[]
            for n in range(start,end+1):
                offset,length=struct.unpack_from('<QI',raw,(n-230*432000)*12)
                if length:
                    self.assertLessEqual(offset+length,346845649691)
                    total+=length;blocks.append(n)
                else:self.assertEqual(offset,0)
            self.assertEqual(blocks,[n for n in slots if start<=n<=end])
            self.assertEqual(plan[name],dict(blocks=len(blocks),skips=end-start+1-len(blocks),positions=end-start+1,indexed_bytes=total))
    def test_prior_provenance_and_endpoint(self):
        old=load(plan['prior_prospect']);reg=load(plan['registration']);profile=load(plan['profile'])
        self.assertEqual(reg['profile'],plan['profile']);self.assertEqual(reg['invocation_id'],binder['PRODUCER'])
        self.assertEqual(profile['prepared_source'],plan['prior_prospect'])
        self.assertEqual((plan['earlier_intermediate'],plan['intermediate']),(old['intermediate'],old['seam']))
        names=Path(plan['checkpoint_names']['path']).read_text().splitlines()
        self.assertEqual(names[:-1],Path(old['checkpoint_names']['path']).read_text().splitlines())
        self.assertEqual(names[-1],Path(plan['target']['metadata']['name']).name)
        self.assertEqual(5,len(names))
        self.assertEqual(load(plan['census'])['edges']['99698428']['blockhash'],'a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX')
    def test_ephemeral_template_vectors_and_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)
            # Placeholder digests evaluate the pure renderer only, away from the sealable stage.
            bind=dict(path=str(binder['OUTPUT']),sha256='f'*64)
            deployment=load(kit['render']('e'*40,bind,out))
            actual=runpy.run_path(str(out/'build.py'))
            recipe=json.loads((out/'recipe.json').read_bytes())
            self.assertEqual(recipe['commands'],actual['validate_recipe'](recipe))
            for n in [0,1,2,3]:
                changed=json.loads(json.dumps(recipe));changed['commands'][n]['argv'][-1]='foreign'
                with self.assertRaises(AssertionError):actual['validate_recipe'](changed)
            self.assertEqual(deployment['destination'],str(kit['KIT']))
            self.assertEqual(5,len(deployment['members']))
            for m in deployment['members']:self.assertEqual(kit['ref'](m['source'])['sha256'],m['sha256'])
            pr=load(plan['prior_prospect']);census=load(plan['census']);r=dict(path='binding-only',sha256='a'*64)
            rows=actual['refs_for_candidate'](kit['ref'](binder['PLAN']),plan,r,dict(receipts={}),pr,census)
            self.assertIn(plan['prior_compiler_acceptance']['path'],rows)
            self.assertIn(load(plan['prior_packet'])['census']['path'],rows)
            self.assertGreater(len(rows),125)
            for h in ('38-39','MemoryMax=1G','MemorySwapMax=0','PrivateNetwork=yes'):self.assertIn(h,(out/'admit.py').read_text())
            self.assertEqual(len(actual['SELECTORS']),6)
if __name__=='__main__':unittest.main()
