"""Pure exact successor profile and native source acceptance joins."""
from pathlib import Path
import copy,re
V=Path('/var/lib/jetstreamer');G=1<<30
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_namespace_v1/'
OPERATOR_FILES=('contract.py','controls.py','capacity.py','namespace_inputs.py','prepare.py','donor-map.json')
PUBLISHED_BASE='866214bb4a06980bc8ea5678fd841c0039dffaaa'
STATIC=V/'horizon264-114156709-retained-v3-source-build-dec13-v2'
CLOSE=V/'horizon264-114156709-retained-v3-source-close-dec13-v1'
KITS={phase:V/('horizon264-114156709-retained-'+label+'-dec13-v1') for phase,label in [('workerless','workerless'),('eof','worker-eof')]}
ROOTS={phase:Path('/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-fixture-'+phase+'-dec13-v1') for phase in KITS}
UNITS={phase:'horizon-qualify-264-114156709-retained-'+label+'-dec13-v1.service' for phase,label in [('workerless','namespace'),('eof','worker-eof')]}
PRODUCTION='/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1'
def ref(path,sha):
    assert Path(path).is_absolute() and re.fullmatch('[a-f0-9]{64}',sha)
    return dict(path=str(path),sha256=sha)
ACCEPT=ref(STATIC/'accepted-build.json','8a79812a91e81068111461b30bcebae86abee5e23c951ca4b38cf762c85778c0')
PROPOSAL=ref(STATIC/'output/static-source.json','84b00689217f9a0c72c30a0c1131db5b56c2a47102185c4b06ff0ee57016af9c')
DRAIN=ref(STATIC/'verified-drain.json','8669be89981099793312dd809b61cf5f439e9e5e89f961b4e412e23b12bba10d')
CLOSURE=ref('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114149276-v3-postexit-export-v1/closure.json','18a5c44342f40b60613d85c307b228ed4db292db269cdf51a61b081e3f1c6ddd')
SOURCE_SHA='51c65cfb962ef2324ef0b32b196a379fa20d63bdb48e34b814a0e51ce7c5d6f9'
SOURCE='tools/horizon257-source-profile/src/bin/epoch264_114156709_retained_v3_source.rs'
PARENT_BUILD=ref(V/'horizon296-codec-native-build-v2/output/build.json','cd71b6cf64063b4245cf3dd153f209a91458e762da83f524bf23bb744953b2dd')
PARENT_SOURCES=ref(V/'horizon296-codec-native-build-v2/output/compiled-sources.json','89f54099e9ddbdf3e5ca4cac77ba4c63e5019a04d8677a362bace6a55ad55ad6')
NATIVE=ref(V/'horizon231-99958116-controls-v1023-dec13-v4-native/native-roster-release.json','f6c93bf185ed7e9cdbdce03a4ed8aa4cb64a7352c4195b5680771fd4f14fc92e')
PRODUCER231=ref(V/'horizon231-99958116-retained-runtime-dec12-v1/producer-release-42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958.json','42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958')
CHECKPOINT_KEYS={'accounts_hash','bank_hash','capitalization','last_blockhash','next_write_version','slot','slot_complete','tick_height','transaction_count','write_count'}

def source(binding,read):
    a=read(ACCEPT);s=read(PROPOSAL);dr=read(DRAIN)
    assert a['proposal']==PROPOSAL and a['verified_drain']==DRAIN and a['source_revision']==PUBLISHED_BASE
    assert a['source_sha256']==SOURCE_SHA and a['normal_test_count']==11 and a['tests_passed'] is a['metadata_qualification_succeeded'] is a['physically_drained'] is True
    assert a['invocation_id']==dr['invocation_id'] and a['launch']==dr['launch'] and a['build']==dr['build']
    assert a['pid1_success']==dr['pid1_success'] and a['pid1_success'].startswith('s=') and dr['physically_drained'] is True
    assert a['publication_authorized'] is dr['publication_authorized'] is a['replay_admitted'] is False
    assert s['original_entry_source_verified'] is s['fresh_endpoint_metadata_verified'] is True
    for k in ('held_payload_identity_rechecked','predecessor_full_poh_verified','predecessor_strict_overlap_verified','predecessor_pid1_and_physical_closure_verified','successor_replay_admitted','publication_authorized'):assert s[k] is False
    assert binding['static_acceptance']==ACCEPT and binding['static_proposal']==PROPOSAL
    close=read(binding['acceptance']);candidate=read(binding['candidate'])
    assert binding['acceptance']['path']==str(CLOSE/'accepted-build.json') and binding['candidate']['path']==str(CLOSE/'output/source-candidate.json')
    assert close['schema']=='foundation-264-retained-v3-bounded-source-build-v1'
    assert close['unit']=='qa-foundation-264-114156709-retained-v3-source-close-dec13-v1.service'
    assert close['build']['path']==str(CLOSE/'output/build.json') and close['launch']['path']==str(CLOSE/'launch.json')
    assert re.fullmatch('[a-f0-9]{32}',close['invocation_id'])
    assert close['mode']=='close' and close['compiler_acceptance']==ACCEPT and close['proposal']==binding['candidate']
    assert close['source_sha256']==SOURCE_SHA and close['artifact']==a['artifact']
    assert close['physically_drained'] is close['metadata_qualification_succeeded'] is True and close['pid1_success'].startswith('s=')
    assert close['normal_test_count']==0 and close['tests_passed'] is False
    assert close['publication_authorized'] is close['replay_admitted'] is False
    d=read(close['verified_drain']);assert close['verified_drain']['path']==str(CLOSE/'verified-drain.json')
    assert d['launch']==close['launch'] and d['build']==close['build'] and d['invocation_id']==close['invocation_id'] and d['pid1_success']==close['pid1_success'] and d['physically_drained'] is True
    assert candidate['schema']=='foundation-264-114156709-retained-v3-source-candidate-v1' and candidate['source_inputs']==PROPOSAL
    closure=read(CLOSURE)
    assert closure['schema']=='foundation-264-114156709-v3-closure-references-v1' and closure['prepared']==PROPOSAL and closure['publication_authorized'] is False
    assert candidate['closure_binding']==CLOSURE and candidate['closed_predecessor']==closure['receipts']
    for key in ('held_inputs','checkpoint_names','node','worker','cold','older_intermediate','intermediate'):
        prospect_key='input_bindings' if key=='held_inputs' else key
        assert candidate[key]==s['prospect'][prospect_key]
    assert candidate['seam']==read(closure['receipts']['terminal'])['private_output']['terminal_checkpoint']
    assert candidate['epoch']==264 and (candidate['bootstrap_slot'],candidate['first_slot'],candidate['last_slot'],candidate['new_first_slot'])==(114128536,114128537,114156709,114149277)
    assert candidate['full']==dict(positions=28173,blocks=26800,skips=1373,indexed_bytes=30951839983)
    assert candidate['overlap']==dict(positions=20740,blocks=19700,skips=1040,indexed_bytes=22880728035)
    for k in ('predecessor_full_poh_verified','predecessor_strict_overlap_verified','predecessor_pid1_and_physical_closure_verified','strict_all_record_fields_required'):assert candidate[k] is True
    for k in ('raw_write_translation','successor_full_poh_verified','successor_strict_overlap_verified','replay_admitted','publication_authorized'):assert candidate[k] is False
    assert candidate['producer_invocation']=='b89da0d1590444719e8a5f9fd574f6a4'
    assert candidate['seam']['next_write_version']==183047151723 and candidate['seam']['slot']==114149276
    for k in ('cold','older_intermediate','intermediate','seam'):assert set(candidate[k])==CHECKPOINT_KEYS
    assert candidate['closed_predecessor']['completion']['sha256']=='c5060a431e73c9c7c7b97e81fef714975432646b7b3be79eccd5bf8ddd16c951'
    assert candidate['closed_predecessor']['strict_overlap']['sha256']=='9a1df719584d351217d66abe6e4f7fd2352cff399a5144d12f39cc8d3ddcc77b'
    assert candidate['closed_predecessor']['drain']['sha256']=='b4f3f5e1691d7a3e44aef6b66c5514cbb7364b72d964d3114e30b1e9e6a8a29f'
    assert candidate['closed_predecessor']['physical_closure']['sha256'] and candidate['closed_predecessor']['guard_late_event']['sha256']
    assert candidate['node']['sha256']=='4e33c2fc4564f08eed5631211527dc6de02ffc492e225806a5df3680df43eef0'
    assert candidate['worker']['sha256']=='88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486'
    parent=read(PARENT_BUILD);assert parent['node']['sha256']==candidate['node']['sha256']
    assert parent['features']=={'jetstreamer-node':['default'],'jetstreamer-firehose':['default'],'jetstreamer-horizon':[]}
    assert parent['source_revision']=='4dc85f96a3e9eda88cd9c162a78364851a2389c0'
    rows=read(PARENT_SOURCES)
    for name,sha in [('historical.rs','e28b138160422cfefdd03ac09d7fe91c06c6b6a8c1c9b8b78e57b725045b5a6d'),('historical_replay.rs','ad2947725399d72778e6daaad12c28a4020b20a711ba3d33cd3287d4527aa70c')]:
        row,=[row for row in rows if row['path'].endswith('/jetstreamer-node/src/'+name)]
        assert row['sha256']==sha
    return candidate

def assignment():return dict(producer_cpus=list(range(28,34)),guard_cpu=34,terminal_cpu=35,excluded_siblings=list(range(92,100)),tree_cap_bytes=688*G,sampling_bytes=10*G,receipt_bytes=128<<20,placement_home_bytes=698*G+(128<<20),producer_ram_bytes=176*G,run_root=PRODUCTION,fresh_fit_required=True,retirement_credit_bytes=0,publication_authorized=False)

def manifest(candidate,run):
    rows=[r for r in candidate['held_inputs'] if r['kind']=='raw-slot-range'];assert len(rows)==2
    return dict(schema='jetstreamer-local-slot-ranges-overrides-v1',entries=[dict(epoch=epoch,path=str(run/'index'/('epoch-'+str(epoch)+'-slot-ranges.raw')),sha256=row['sha256']) for epoch,row in zip((263,264),rows,strict=True)])
