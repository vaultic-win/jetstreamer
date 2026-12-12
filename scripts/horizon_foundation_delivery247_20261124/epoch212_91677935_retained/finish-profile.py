"""Rebind the real namespace drain and stage a candidate profile for later controls."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/'prepare-posthelper-request.py'))
V = Path('/var/lib/jetstreamer')
KIT = V/'horizon212-91677935-workerless-dec12-v1'
PREP = V/'horizon212-91677935-replay-preparation-dec12-v1'
STATE = V/'horizon212-91677935-retained-disk-dec12-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-212-91677935-retained-v1')
Q = json.loads((HERE/'qualification-plan.json').read_bytes())
FILES = {'profile.json', 'preflight.json', 'recorded-extent.json', 'compiled-source.json'}


def fields(profile, evidence, extent, compiled, plan, fixture, drain):
    assert profile['schema'] == 'foundation-epoch212-91677935-retained-disk-runtime-profile-v1'
    assert profile['state'] == str(STATE) and profile['run_root'] == str(ROOT)
    assert profile['slots'] == [91635542,91677935] and profile['bootstrap_slot'] == 91635541
    assert profile['archive'] == str(ROOT/'output/epoch-212-slots-91635542-91677935.jet')
    assert profile['argv'][5:7] == ['--epoch-hashes='+str(ROOT/'metadata/epoch-hashes.txt'),'--qualification-end-slot=91677935']
    assert '--horizon-output='+profile['archive'] in profile['argv']
    for key in ('node','worker','environment','argv','verified_overlap','metadata_aliases','checkpoint_names',
                'parent_verified_drain','checkpoint_obligations','strict_overlap_required','new_positions','new_blocks','new_skips'):
        assert profile[key] == plan[key],key
    assert profile['node']['sha256'] == Q['actual_parent_sha256'] and profile['node'] == compiled['stock_node']
    assert profile['worker'] == compiled['stock_worker'] and profile['worker']['path'] == profile['environment']['JETSTREAMER_HISTORICAL_WORKER_V1_6_16']
    assert profile['source'] == profile['prepared_source'] == plan['source'] == extent['source']
    assert profile['source']['path'] == str(PREP/'source-prospect.json')
    assert profile['source']['sha256'] == plan['parent_source_packet']['sha256'] == Q['source_packet']['sha256']
    assert profile['readonly_bindings'] == plan['read_only_source_bindings'] and len(profile['readonly_bindings'])==4
    assert profile['retained_input_bytes_to_transfer'] == 0
    assert profile['expected_terminal_accounts_hash']=='3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe'
    assert profile['expected_terminal_blockhash']=='7g8r7adSscK8sCLKHQRGqgmyxsz9ScJs8Adq8exfS65B'
    assert profile['expected_positions']==extent['recorded_positions']==42394
    assert profile['expected_poh_blocks']==extent['recorded_poh_blocks']==37000
    assert extent['recorded_skips']==5394
    assert [profile['new_'+key] for key in ('positions','blocks','skips')]==[6886,6000,886]
    prior=json.loads((HERE/'verified-prefix-example.json').read_bytes())['profile']
    for key,value in prior.items():
        assert profile[key]==value,key
    assert evidence['exact_disk_namespace_fixture']==profile['exact_disk_namespace_fixture']==compiled['namespace']==drain
    assert evidence['qualified_namespace_stdout']==fixture['stdout'] and evidence['fixture_scope']==fixture['scope']
    assert evidence['worker_started'] is evidence['production_admitted'] is profile['production_admitted'] is False
    assert profile['normalized_history_accepted'] is False and profile['overlap_comparison_required'] is True
    assert profile['producer_ram_bytes']==144<<30 and profile['disk_bytes_whole_tree']==320<<30
    assert profile['placement_home_bytes']==(330<<30)+(128<<20)
    assert profile['exclusive_cpus']==[20,21,22,23,24,25,84,85,86,87,88,89]
    assert all(r['publication_authorized'] is False for r in (profile,evidence,extent,compiled,fixture,plan))


def main():
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==3, 'ACTUAL_NAMESPACE_DRAIN_SHA FRESH_STAGE'
    ref,bound=M['ref'],M['bound']
    destination=Path(sys.argv[2])
    assert destination.is_absolute() and destination.resolve()==destination and not destination.exists()
    assert not STATE.exists() and not ROOT.exists()
    drain=dict(path=str(KIT/'verified-drain.json'),sha256=sys.argv[1])
    fixture=bound(drain)
    operator=bound(ref(KIT/'source.json'))
    assert operator['runtime_consumer']==ref(KIT/'runtime-consumer')
    assert operator['runner']==ref(KIT/'fixture.py') and operator['runner']['sha256']==ref(M['RUNNER'])['sha256']
    plan=bound(operator['prospective_inputs'])
    assert bound(plan['source'])==bound(plan['parent_source_packet'])
    assert plan['verified_overlap']['drain']==Q['predecessor_drain']
    result=json.loads(subprocess.check_output([KIT/'runtime-consumer','profile'],
        input=json.dumps(dict(namespace_drain=drain,stage=str(destination))).encode()))
    assert result['stage']==str(destination) and result['candidate_only'] is True
    assert result['sealed'] is result['controls_qualified'] is result['production_admitted'] is False
    assert set(result['files'])==FILES=={p.name for p in destination.iterdir()}
    documents={}
    for name,reference in result['files'].items():
        assert reference['path']==str(destination/name)
        documents[name]=bound(reference)
    profile=documents['profile.json']
    evidence=documents['preflight.json']
    for r,name in ((evidence['profile'],'profile.json'),(profile['compiled_source'],'compiled-source.json'),
                   (profile['extent'],'recorded-extent.json')):
        assert r==dict(path=str(STATE/name),sha256=result['files'][name]['sha256'])
    fields(profile,evidence,documents['recorded-extent.json'],documents['compiled-source.json'],plan,fixture,drain)
    assert bound(drain)==fixture and bound(operator['prospective_inputs'])==plan
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
