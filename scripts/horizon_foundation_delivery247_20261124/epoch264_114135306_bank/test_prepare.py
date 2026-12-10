"""Pure negatives for the next cold Bank, using genuine completed references."""
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch
import unittest

HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('next264bank',HERE/'prepare.py')
bank=importlib.util.module_from_spec(spec);spec.loader.exec_module(bank)

def fn(source,name):
    return next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name)

class Bank264(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs={key:json.loads((bank.V/path).read_bytes()) for key,(path,sha) in bank.SHAS.items() if key!='native_release'}
        cls.reference=cls.docs['terminal']['private_output']['terminal_checkpoint']
        cls.prior=cls.docs['prior_bank']['result']
        cls.scope={'reference':cls.reference}

    def candidate(self):
        cold=dict(self.reference,write_count=0,next_write_version=self.reference['next_write_version']+100)
        return dict(schema='foundation-historical-bootstrap-bank-probe-v1',invocation_id='a'*32,
                    publication_authorized=False,replay_entries_processed=0,worker_handshake=deepcopy(self.prior['worker_handshake']),
                    reference=deepcopy(self.reference),checkpoint=cold,
                    comparison=dict(consensus_match=True,differing_consensus_fields=[],write_version_cursor_match=False))

    def test_eight_fields_and_local_cursor_separate(self):
        v=bank.compare(self.candidate(),self.scope,self.prior,'a'*32)
        self.assertEqual(v['cold_minus_warm'],100)
        self.assertEqual(len(v['consensus_fields_compared']),8)
        self.assertFalse(v['verified_normalized_history'])
        v=self.candidate();v['checkpoint']['next_write_version']=self.reference['next_write_version'];v['comparison']['write_version_cursor_match']=True
        self.assertEqual(bank.compare(v,self.scope,self.prior,'a'*32)['cold_minus_warm'],0)

    def test_every_consensus_mutation_and_type_drift_rejected(self):
        for k in bank.CONSENSUS:
            v=self.candidate();old=v['checkpoint'][k]
            v['checkpoint'][k]=(not old if type(old)is bool else old+1 if type(old)is int else old+'x')
            with self.subTest(field=k),self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)
        v=self.candidate();v['checkpoint']['slot_complete']=1
        with self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)

    def test_old_bank_or_noexec_cannot_be_witness(self):
        with self.assertRaises(ValueError):bank.compare(self.prior,self.scope,self.prior,self.prior['invocation_id'])
        v=self.candidate();v['schema']='workerless-namespace-fixture-v1'
        with self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)
        for field,value in [('publication_authorized',True),('replay_entries_processed',1),('replay_entries_processed',False),('worker_handshake',{})]:
            v=self.candidate();v[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)

    def test_cursor_boundary_and_no_writes_enforced(self):
        for value in [-1,1<<64,True,'182940829740']:
            v=self.candidate();v['checkpoint']['next_write_version']=value
            with self.subTest(value=value),self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)
        for key,value in [('write_count',1),('write_count',False)]:
            v=self.candidate();v['checkpoint'][key]=value
            with self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)
        v=self.candidate();v['comparison']['write_version_cursor_match']=True
        with self.assertRaises(ValueError):bank.compare(v,self.scope,self.prior,'a'*32)

    def prerequisites(self):
        # Synthetic future custody only exercises the pure checker; never emitted as evidence.
        refs={k:{'path':str(bank.V/p),'sha256':s} for k,(p,s) in bank.SHAS.items()}
        refs.update(source={'path':str(bank.SOURCE_PATH),'sha256':'1'*64},intake={'path':str(bank.CUSTODY_PATH),'sha256':'2'*64})
        held=dict(device=66305,inode=12345,size=15549422023,ctime_ns=123,mtime_ns=123)
        t=self.docs['terminal']
        p=dict(schema='foundation-264-114135306-bank-prerequisites-v1',source=refs['source'],custody=refs['intake'],
               predecessor_terminal=refs['terminal'],predecessor_poh=refs['drain'],predecessor_completion=refs['completion'],
               registration=t['launch'],bank_reference=self.reference,snapshot_identity=held,
               cold_bank_witness_required=True,noexec_namespace_is_not_bank_witness=True,cold_bank_witness_verified=False,
               namespace_verified=False,intake_admitted=False,replay_admitted=False,publication_authorized=False)
        return p,refs,held,t

    def test_prerequisite_chain_rejects_every_foreign_binding_and_overclaim(self):
        p,refs,held,t=self.prerequisites()
        bank.validate_prerequisites(p,refs,self.reference,held,t)
        for key in ('source','custody','predecessor_terminal','predecessor_poh','predecessor_completion','registration','bank_reference','snapshot_identity'):
            bad=deepcopy(p);bad[key]={}
            with self.subTest(key=key),self.assertRaises((ValueError,KeyError)):
                bank.validate_prerequisites(bad,refs,self.reference,held,t)
        for key in ('cold_bank_witness_required','noexec_namespace_is_not_bank_witness','cold_bank_witness_verified','namespace_verified','intake_admitted','replay_admitted','publication_authorized'):
            bad=deepcopy(p);bad[key]=not bad[key]
            with self.subTest(key=key),self.assertRaises(ValueError):bank.validate_prerequisites(bad,refs,self.reference,held,t)

    def test_predecessor_chain_and_digests_are_genuine(self):
        for key,(path,sha) in bank.SHAS.items():
            self.assertEqual(hashlib.sha256((bank.V/path).read_bytes()).hexdigest(),sha,key)
        t,c,d=(self.docs[k] for k in ('terminal','completion','drain'))
        self.assertEqual(t['invocation_id'],'eec444d1c1c14dfab5c7d8fc1191ea67')
        self.assertEqual((c['positions'],c['blocks'],c['skipped_slots']),(7112,6700,412))
        self.assertTrue(c['full_poh_verified']);self.assertTrue(d['guarded_producer_closed'])
        self.assertEqual(c['verifier_invocation'],d['verifier_invocation'])
        self.assertEqual(self.reference['slot'],114128536)
        self.assertEqual(self.reference['next_write_version'],182940829740)

    def test_assembled_scope_with_actual_metadata_and_synthetic_pending_binder(self):
        # Only the future binder receipt and native qualification are mocked.
        # No file is written and this is not an admission or Bank witness.
        t=self.docs['terminal']
        custody=json.loads(bank.CUSTODY_PATH.read_bytes())
        source=bank.file_ref(bank.SOURCE_PATH)
        refs={k:{'path':str(bank.V/p),'sha256':s} for k,(p,s) in bank.SHAS.items()}
        refs.update(source=source,intake=bank.file_ref(bank.CUSTODY_PATH))
        held=dict(custody,size=custody['bytes'])
        pending=dict(schema='foundation-264-114135306-bank-prerequisites-v1',source=source,
                     custody=refs['intake'],registration=t['launch'],predecessor_terminal=refs['terminal'],
                     predecessor_poh=refs['drain'],predecessor_completion=refs['completion'],
                     snapshot_identity={k:held[k] for k in bank.FIELDS},bank_reference=self.reference,
                     cold_bank_witness_required=True,noexec_namespace_is_not_bank_witness=True,
                     cold_bank_witness_verified=False,namespace_verified=False,intake_admitted=False,
                     replay_admitted=False,publication_authorized=False)
        data=(json.dumps(pending)+'\n').encode()
        prerequisite={'path':str(bank.PREREQUISITES),'sha256':hashlib.sha256(data).hexdigest()}
        native=bank.file_ref(bank.V/'horizon230-99673304-successor-native-build-dec10-v3/native-roster-release.json')
        real_read=Path.read_bytes;real_check=bank.check_ref
        def read(path):return data if path==bank.PREREQUISITES else real_read(path)
        def check(r):return r if r==prerequisite else real_check(r)
        with patch.object(Path,'read_bytes',read),patch.object(bank,'check_ref',side_effect=check),patch.object(bank,'native_qualification',return_value=None):
            result=bank.scope(prerequisite,native)
        self.assertEqual(result['reference'],self.reference)
        self.assertEqual(result['source_revision'],self.docs['prior_scope']['source_revision'])
        self.assertEqual((result['producer_cpus'],result['guard_cpu'],result['whole_tree_cap_bytes']),('42-45',46,96<<30))
        self.assertEqual(result['bindings'][0]['inode'],custody['inode'])
        self.assertFalse(result['replay_authorized'])

    def test_warm_cursor_comes_from_the_bound_reference(self):
        # Changing both synthetic warm reference and result preserves arithmetic,
        # proving the comparator does not copy a predecessor cursor constant.
        scope=deepcopy(self.scope);scope['reference']['next_write_version']=123456789
        result=self.candidate();result['reference']=deepcopy(scope['reference'])
        result['checkpoint']['next_write_version']=123456790
        compared=bank.compare(result,scope,self.prior,'a'*32)
        self.assertEqual(compared['cold_minus_warm'],1)
        for value in [-1,1<<64,True,'123']:
            bad=deepcopy(scope);bad['reference']['next_write_version']=value
            candidate=deepcopy(result);candidate['reference']=bad['reference']
            with self.subTest(value=value),self.assertRaises(ValueError):bank.compare(candidate,bad,self.prior,'a'*32)

    def test_actor_preserves_worker_run_and_uses_exact_qualified_fitter(self):
        a=(HERE/'actor.py').read_text()
        self.assertEqual(hashlib.sha256(a.encode()).hexdigest(),bank.ACTOR_SHA)
        old=(bank.V/'horizon266-115133733-frozen-bank-dec10-v1/probe.py').read_text().replace('horizon262-foundation-roster-266-successor-bank-', 'horizon262-foundation-roster-264-successor-bank-')
        for name in ('worker','run','load_scope','publish','wait_for','bound','identity'):
            self.assertEqual(ast.dump(fn(a,name)),ast.dump(fn(old,name)),name)
        donor=(bank.V/'horizon266-115139016-source-handoff-build-dec10-v2/admit.py').read_text()
        n=fn(donor,'live');s='\n'.join(donor.splitlines()[n.lineno-1:n.end_lineno])
        s=s.replace('helper = KIT/"auxiliary.py"','helper = BASE/"horizon266-115139016-source-handoff-build-dec10-v2/auxiliary.py"').replace('direct_helper = KIT/"prepare-230.py"','direct_helper = BASE/"horizon266-115139016-source-handoff-build-dec10-v2/prepare-230.py"').replace('run(','command(').replace('props(','live_props(')
        self.assertEqual(ast.dump(fn(a,'live')),ast.dump(ast.parse(s).body[0]))
        self.assertEqual(ast.dump(fn(a,'mask')),ast.dump(fn(donor,'mask')))

if __name__=='__main__':unittest.main(verbosity=2)
