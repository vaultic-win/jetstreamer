"""Pure metadata tests. Never opens an index, archive, worker, or snapshot."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'metadata.py'))
B=runpy.run_path(str(HERE/'bind_closure.py'))

class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o=M['get'](M['CAPTURE'])
        cls.g=M['get'](cls.o['gcs'])
        cls.f=M['get'](cls.o['finalized'])
        cls.pr=M['get'](cls.o['previous']['profile'])

    def test_source(self):
        plan,names=M['normalized']()
        self.assertEqual((HERE/'epoch-hashes.txt').read_bytes(),names)
        self.assertEqual((HERE/'source-prospect.json').read_bytes(),(json.dumps(plan,sort_keys=True,indent=2)+'\n').encode())
        self.assertEqual(hashlib.sha256((HERE/'source-prospect.json').read_bytes()).hexdigest(),B['PLAN_SHA'])
        self.assertEqual(plan['index']['sha256'],M['INDEX'])
        self.assertEqual((plan['full']['positions'],plan['new']['positions'],plan['overlap']['positions']),(40970,7123,33847))
        self.assertTrue(plan['indexed_bytes_pending_native_scan'])
        self.assertNotIn('indexed_bytes',plan['new'])

    def test_page_tamper(self):
        for key,value in [('count',1),('first',115167580),('last',115167581),('request',{})]:
            f=copy.deepcopy(self.f)
            f['ranges'][0][key]=value
            with self.assertRaises(ValueError):M['inspect_census'](self.o,f)
        f=copy.deepcopy(self.f)
        f['ranges'].pop()
        with self.assertRaises(ValueError):M['inspect_census'](self.o,f)

    def test_ancestry(self):
        o=copy.deepcopy(self.o)
        o['edges']['last']['parentSlot']-=1
        with self.assertRaises(ValueError):M['inspect_census'](o,self.f)

    def test_names(self):
        listing=M['get'](self.g['listing'])
        names=(HERE/'epoch-hashes.txt').read_text().splitlines()
        for bad in [listing+[x for x in listing if '115174703-' in x['url']], [x for x in listing if '115161723-' not in x['url']]]:
            with self.assertRaises(ValueError):M['inspect_gcs'](self.o,self.g,bad,names)
        for field in ['generation','name','crc32c','md5Hash','etag','size']:
            bad=copy.deepcopy(listing)
            next(x for x in bad if '115174703-' in x['url'])['metadata'][field]='1'
            with self.assertRaises(ValueError):M['inspect_gcs'](self.o,self.g,bad,names)

    def test_raw_cursors(self):
        for i in range(6):
            pr=copy.deepcopy(self.pr)
            pr['checkpoint_chain'][i]['next_write_version']+=1
            with self.assertRaises(ValueError):M['chain'](self.o,pr)
        o=copy.deepcopy(self.o)
        o['prior_checkpoint']['write_count']=0
        with self.assertRaises(ValueError):M['chain'](o,self.pr)

    def test_closed_proof(self):
        inputs=B['inputs']()
        seam,output=B['validate'](*inputs)
        self.assertEqual(seam,self.o['prior_checkpoint'])
        self.assertEqual(output['bootstrap_checkpoint'],self.pr['restored_bank_reference'])
        self.assertEqual(inputs[1]['full_poh']['verifier_invocation'],M['VERIFIER'])
        with self.assertRaises(ValueError):B['bind'](*inputs)

    def test_closed_proof_mutations(self):
        r,d,c=B['inputs']()
        for k in M['KEYS']:
            docs=copy.deepcopy(d)
            docs['terminal']['private_output']['terminal_checkpoint'][k]=None
            with self.assertRaises(ValueError):B['validate'](r,docs,c)
        for doc,key,value in [('strict_overlap','raw_write_end_exclusive',188318781042),('terminal','guard_drained',False),
                ('registration','target_slot',M['LAST']),('drain','verifier_invocation',None),('completion','full_poh_verified',False),
                ('full_poh','positions',40970),('prior_source','closed_predecessor',dict(d['prior_source']['closed_predecessor'],archive={})),
                ('launch','admission',{}),('drain','publication_authorized',True)]:
            docs=copy.deepcopy(d)
            docs[doc][key]=value
            with self.assertRaises(ValueError):B['validate'](r,docs,c)

    def test_collector_reconciliation(self):
        r,d,c=B['inputs'](B['WITNESS'])
        value=B['bind'](r,d,c)
        self.assertEqual(value['receipts']['closure'],B['WITNESS'])
        self.assertFalse(value['output_custody_rechecked'])
        self.assertFalse(value['successor_replay_admitted'])
        for key,field,altered in [
            ('worker_success','UNIT',B['UNITS'][1]),('worker_success','__CURSOR','s=bad'),
            ('worker_state','MainPID','1'),('collector_start','_PID','2'),('collector_record','MESSAGE','{}'),
            ('collector_record','_SYSTEMD_INVOCATION_ID',M['PRODUCER']),('collector_record','_BOOT_ID','0'*32),
            ('collector_end','__MONOTONIC_TIMESTAMP','123'),('collector_state','ControlGroup','/system.slice/foreign'),
            ('worker_state','Job','pending'),('collector_state','Id',B['UNITS'][0]),('collector_state','ExecMainStatus','1')]:
            docs=copy.deepcopy(d)
            docs['closure'][key][field]=altered
            with self.assertRaises(ValueError):B['bind'](r,docs,c)
        for k,v in [('collector_invocation',M['PRODUCER']),('worker_invocation','0'*32),('boot','0'*32),('publication_authorized',True)]:
            docs=copy.deepcopy(d);docs['closure'][k]=v
            with self.assertRaises(ValueError):B['bind'](r,docs,c)
        with self.assertRaises(ValueError):B['inputs'](dict(B['WITNESS'],sha256='0'*64))

    def test_previous_intervals(self):
        candidate=M['get'](self.pr['prepared_source'])
        groups=[]
        for slot in [115167580,115161723,115155416,115150480]:
            self.assertEqual(candidate['last_slot'],slot)
            meta=M['get'](candidate['source_inputs'])
            groups.append(candidate['finalized_new_slots'])
            if slot!=115150480:candidate=M['get'](meta['prior_prospect'])
        groups.extend([M['get'](meta['prior_source'])['finalized_new_slots'],M['get'](meta['initial_source'])['finalized_slots']])
        slots=sum(reversed(groups),[])
        self.assertEqual(len(slots),27600)
        self.assertEqual(slots,sorted(set(slots)))
        self.assertEqual(slots[-1],M['SEAM'])

    def test_bound_closure_and_original_manager_proof(self):
        r,d,c=B['inputs'](B['WITNESS'])
        output=B['bind'](r,d,c)
        self.assertEqual((HERE/'closure-binding.json').read_bytes(),(json.dumps(output,sort_keys=True,indent=2)+'\n').encode())
        pid,w,ad=(B['read'](self.o['previous'][k]) for k in ('pid1','watcher','admission'))
        t=d['terminal']
        self.assertEqual(pid['properties'],t['producer'])
        self.assertEqual(pid['producer_pid'],d['registration']['main_pid'])
        self.assertEqual(w['private_verification_installed'],ad['scope'])
        self.assertEqual(w['registration'],ad['closure']['registration'])
        self.assertEqual(ad['closure']['watcher'],self.o['previous']['watcher'])
        ok,=[e for e in t['manager_events'] if e['MESSAGE_ID']=='7ad2d189f7e94e70a38c781354912448']
        self.assertEqual((ok['_PID'],ok['_UID'],ok['_BOOT_ID'],ok['UNIT'],ok['INVOCATION_ID']),('1','0',t['boot_id'],t['unit'],M['PRODUCER']))
        self.assertEqual(ad['closure']['pid1_success'][t['unit']],ok['__CURSOR'])
        self.assertTrue(ad['closure']['pid1_success'][w['unit']].startswith('s='))
        self.assertEqual((t['guard']['Id'],t['guard']['Result'],t['guard']['Job']),('horizon-266-115167580-retained-disk-protective-v1.service','exit-code',''))
        docs=copy.deepcopy(d)
        docs['strict_overlap']['normalized_sha256']='0'*64
        with self.assertRaises(ValueError):B['bind'](r,docs,c)

    def test_real_previous_runtime_and_checkpoint_map(self):
        p,_=M['normalized']()
        previous=M['get'](p['prior_prospect'])
        for i,key,old in [(1,'coldest_intermediate','coldest_intermediate_checkpoint'),
                          (2,'earlier_intermediate','oldest_intermediate_checkpoint'),
                          (3,'oldest_intermediate','older_intermediate_checkpoint'),
                          (4,'older_intermediate','intermediate_checkpoint'),
                          (5,'intermediate','strict_overlap_reference')]:
            self.assertEqual(p['checkpoint_chain'][i],p[key])
            self.assertEqual(p[key],self.pr[old])
            self.assertEqual(p[key],previous['overlap']['checkpoint' if i==5 else old])
        for key,value in self.o['edges']['seam'].items():
            self.assertEqual(value,M['SEAM'] if key=='slot' else previous['finalized_edges'][str(M['SEAM'])][key])
        bank=M['get'](p['bank'])['result']
        self.assertEqual(bank['checkpoint'],p['cold'])
        self.assertEqual(bank['replay_entries_processed'],0)
        for key in M['KEYS'][:8]:self.assertEqual(p['cold'][key],bank['reference'][key])
        self.assertNotEqual(p['cold']['next_write_version'],bank['reference']['next_write_version'])
        route=p['worker_execution_route']
        self.assertEqual(route['runtime_copy_mode'],0o550)
        self.assertEqual(route['parent_source_manifest'],M['get'](p['parent_build'])['source_manifest'])
        manifest=M['get'](route['parent_source_manifest'])
        historical,=[row for row in manifest['blobs'] if row['path']=='jetstreamer-node/src/historical.rs']
        self.assertEqual(historical['sha256'],route['parent_historical_source_sha256'])
        self.assertEqual(manifest['source'],route['parent_revision'])

    def test_held_data_excluded(self):
        for r in self.pr['readonly_bindings']:
            with self.assertRaises(ValueError):M['read'](r)
        with self.assertRaises(ValueError):M['read'](M['get'](self.pr['prepared_source'])['raw_index'])

if __name__=='__main__':unittest.main()
