"""Future root acceptance of the exact source compiler after actual PID1 and full drain."""
from pathlib import Path
import json,os,runpy,sys
KIT=Path('/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1')
def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==2
    ops=runpy.run_path(str(KIT/'admit.py'));ref,bound=ops['ref'],ops['bound'];launch=bound(ref(KIT/'launch.json'));ad=bound(launch['admission']);tree,manifest=ops['source_check'](ad['deployment_plan'])
    buildref=dict(path=str(KIT/'output/build.json'),sha256=sys.argv[1]);b=bound(buildref);launch=bound(ref(KIT/'launch.json'));ad=bound(launch['admission']);actor=runpy.run_path(str(KIT/'build.py'))
    recipe=bound(manifest['recipe']);commands=actor['validate_recipe'](recipe);actor['validate_tests'](b['test_output']);actor['validate_metadata_test'](b['actual_metadata_test_output'])
    assert b['schema']=='foundation-229-99001853-retained-source-build-v1' and b['tests_passed'] is True and b['normal_test_count']==11 and b['actual_metadata_test_succeeded'] is True and b['actual_source_validation_succeeded'] is True
    assert b['invocation_id']==launch['owner']['InvocationID'] and b['admission']==launch['admission'] and ad['unit']==ops['UNIT']
    assert ad['actor']==ref(KIT/'build.py') and ad['source']==ref(KIT/'sources.json') and launch['owner']['AllowedCPUs']=='0-1' and launch['owner']['MemoryMax']==str(1<<30)
    assert b['commands']==commands and [x['argv'] for x in b['command_results']]==[x['argv'] for x in commands] and all(x['exit_code']==0 for x in b['command_results'])
    assert [x['phase'] for x in b['command_results']]==[x['phase'] for x in commands]
    assert b['command_results'][1]['stdout']==b['test_output'] and b['command_results'][-1]['stdout']==b['actual_source_validation_output']==b['proposal']['sha256']+' '+b['proposal']['path']+'\n'
    assert b['command_results'][2]['stdout']==b['actual_metadata_test_output']
    assert b['rustc']==recipe['rustc'] and b['dependencies']==recipe['dependencies']
    assert b['source_hashes']==manifest['source_hashes'] and b['build_checkout_revision']==manifest['revision'] and b['published_source']==ref(KIT/'published-source.json')
    for r in [b['artifact'],b['proposal'],manifest['input_packet'],manifest['closure_binding']]:assert ref(r['path'])==r
    assert set(b['depfiles'])=={'source.d','source-tests.d'}
    for record in b['depfiles'].values():assert ref(record['file']['path'])==record['file'] and record['source_hashes']==manifest['source_hashes']
    c=bound(b['proposal']);assert (c['last_slot'],c['positions'],c['blocks'],c['skips'],c['overlap']['positions'])==(99001853,23385,21800,1585,15636) and c['closure_binding']==manifest['closure_binding']
    assert c['closed_predecessor']['strict_drain']==ops['bound'](ops['ref'](KIT/'admission.json'))['control_pair']['current_controls']['closed229']['strict']
    assert c['snapshot_metadata']['fresh_terminal_metadata_authenticated'] is True and c['source_inputs']==manifest['input_packet']
    assert c['required_signed_repair_count']==21 and c['causal_repairs_preserved']==[98979572,98981869,98984299,98985338,98989414,98989675]
    assert c['overlap']['raw_write_start']==114826385320 and c['overlap']['raw_write_end_exclusive']==114874997569 and c['overlap']['history_exception_allowed'] is False
    for key in ['archive_payload_read','snapshot_payload_read','current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized']:assert c[key] is False
    unit=ops['UNIT'];iid=b['invocation_id'];boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    events=[json.loads(x) for x in ops['run'](['journalctl','--no-pager','-o','json','_PID=1','UNIT='+unit,'INVOCATION_ID='+iid,'_BOOT_ID='+boot]).splitlines() if x]
    success=[x for x in events if x.get('MESSAGE')==unit+': Deactivated successfully.'];assert len(success)==1
    ops['success'](unit,iid,success[0]['__CURSOR'])
    accepted=dict(b,build=buildref,launch=ref(KIT/'launch.json'),pid1_success=success[0]['__CURSOR'],cgroup_drained=True)
    print(json.dumps(ops['save'](KIT/'accepted-build.json',accepted)))
if __name__=='__main__':main()
