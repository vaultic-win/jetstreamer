"""Render an inert exact source recipe after real predecessor closure; no build or fit."""
import argparse,copy,hashlib,json,os,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
KIT=Path('/var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1')
DONOR=Path('/var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1/recipe.json')
ACCEPTANCE=DONOR.with_name('accepted-build.json')
DONOR_SHA='7e52aeb21e2abc8a60ed67a9676badc92e3ee15af1807a8b29e0efa1be0010c0'
ACCEPTANCE_SHA='0dfbb8b93ddcb9cdab7ea10e1aba66f10129f31bf97cc5f6bd69e44516c504b8'
SOURCE=TREE/'tools/horizon257-source-profile/src/bin/epoch266_115167580_retained_source.rs'
TESTS=('exact_interval_counts','altered_counts_rejected','raw_extent_overflow_and_skipped_offsets_rejected','raw_discontinuous_extent_rejected','digest_and_invocation_require_lower_hex','finalized_rpc_scope_rejected','incomplete_closure_and_identity_rejected')
def ref(p):p=Path(p);return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def prepare(revision,closure,closure_sha):
 assert re.fullmatch('[a-f0-9]{40}',revision)
 binding=runpy.run_path(str(HERE/'bind_closure.py'))
 raw=Path(closure).read_bytes();assert len(raw)<=32<<20 and hashlib.sha256(raw).hexdigest()==closure_sha
 closed=json.loads(raw)
 receipts=closed['receipts'];m=json.loads((HERE/'receipt-map.json').read_bytes());p=json.loads((HERE/'source-prospect.json').read_bytes())
 refs={k:m[k] for k in ('terminal','full_poh','strict_overlap','completion','drain','launch','closure','prior_source','profile','registration')}
 docs={k:binding['read'](r) for k,r in refs.items()}
 contract=dict(m,expected_checkpoint=p['seam'],cold_checkpoint=p['cold'],source_inputs=ref(HERE/'source-prospect.json'))
 assert binding['validate'](refs,docs,contract)==closed
 assert closed['schema']=='foundation-266-115167580-predecessor-closure-binding-v1'
 assert closed['source_inputs']==ref(HERE/'source-prospect.json')
 assert closed['actual_predecessor_checkpoint']==json.loads((HERE/'source-prospect.json').read_bytes())['seam']
 assert closed['strict_overlap_required_positions']==27990 and closed['raw_write_end_exclusive']==188292340613
 assert closed['successor_replay_admitted'] is closed['publication_authorized'] is False
 assert ref(DONOR)['sha256']==DONOR_SHA and ref(ACCEPTANCE)['sha256']==ACCEPTANCE_SHA
 old=json.loads(DONOR.read_bytes());accepted=json.loads(ACCEPTANCE.read_bytes())
 assert accepted['tests_passed'] is accepted['actual_source_validation_succeeded'] is accepted['cgroup_drained'] is True
 commands=copy.deepcopy(old['commands']);oldkit=str(DONOR.parent);oldsource=old['source']['path']
 for row in commands:row['argv']=[a.replace(oldkit,str(KIT)).replace(oldsource,str(SOURCE)) for a in row['argv']]
 commands[1]['required_passed']=len(TESTS);commands[1]['required_selectors']=['tests::'+t for t in TESTS]
 commands.insert(2,dict(phase='actual-metadata-test',argv=[str(KIT/'output/source-tests'),'--ignored','--exact','tests::actual_source_metadata','--test-threads=1'],required_passed=1,required_selectors=['tests::actual_source_metadata']))
 commands[-1]['argv']=[str(KIT/'output/source'),str(HERE/'source-prospect.json'),str(closure),closure_sha,str(KIT/'output/source-candidate.json')]
 assert [x['phase'] for x in commands]==['test-compile','tests','actual-metadata-test','source-compile','actual-source-validation']
 return dict(schema='foundation-266-115167580-retained-source-qualification-recipe-v1',revision=revision,worktree=str(TREE),source=ref(SOURCE),prospect=ref(HERE/'source-prospect.json'),closure_binding=dict(path=str(closure),sha256=closure_sha),closure_binder=ref(HERE/'bind_closure.py'),commands=commands,rustc=old['rustc'],dependencies=old['dependencies'],donor_recipe=ref(DONOR),donor_acceptance=ref(ACCEPTANCE),output_directory=str(KIT/'output'),control_sources={n:ref(HERE/n) for n in ['qualified_release.py','paired_joint.py','cpu266.py','delivery_pair.py','controls266.py','fit.py','account_controller.py']},required_control_inputs=['native','collector','fleet','release','native_drain','collector_drain','fleet_drain','paired_v1014_or_later_report'],candidate_budget=dict(logical_cpus=[56,57],excluded_siblings=[120,121],ram_bytes=1<<30,swap_bytes=0,output_bytes=128<<20,seconds=120,reserved=False),source_published=False,source_sealed=False,compiler_started=False,tests_executed=False,qualification_executed=False,replay_admitted=False,publication_authorized=False)
if __name__=='__main__':
 c=argparse.ArgumentParser();c.add_argument('--revision',required=True);c.add_argument('--closure',required=True,type=Path);c.add_argument('--closure-sha256',required=True);c.add_argument('--output',required=True,type=Path);a=c.parse_args()
 value=prepare(a.revision,a.closure,a.closure_sha256)
 with a.output.open('x') as f:json.dump(value,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(ref(a.output)))
