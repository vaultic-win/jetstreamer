"""Execute an admitted donor rustc recipe or bounded late metadata binding; validation is Rust-owned."""
from pathlib import Path
import json,os,re,runpy,shlex,subprocess
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']

def validate_tests(output,selectors):
    assert f'test result: ok. {len(selectors)} passed; 0 failed; 0 ignored;' in output
    for name in selectors:assert output.splitlines().count('test '+name+' ... ok')==1,name

def validate_packet(v,mode):
    assert mode=='compile' and v['schema']=='foundation-212-91692166-compact-candidates-diagnostic-v1'
    assert v['epoch']==212 and v['range']==[91635542,91692166] and v['full_positions']==56625
    assert (v['finalized_blocks'],v['finalized_skips'],v['new_positions'],v['new_finalized_blocks'],v['new_finalized_skips'])==(49400,7225,7009,6100,909)
    assert v['request']==C['REQUEST'] and v['failure']==C['FAILURE']
    for key in ('source_accepted','correction_authorized','replay_admitted','publication_authorized','payload_read','whole_cid_index_hashed'):assert v[key] is False
    assert v['classification']=='unclassified-compact-only-candidates' and v['complete_candidate_set'] is True
    assert v['collision_search_range']==[212*432000,213*432000-1] and v['collision_search_positions']==432000
    assert v['existing_exclusions']==[91638123,91647491,91659980]
    assert sorted(set(v['all_compact_only_slots'])-set(v['existing_exclusions']))==v['new_compact_only_slots']
    assert v['candidate_count']==len(v['candidates'])==len(v['new_compact_only_slots'])>0
    assert [row['query_slot'] for row in v['candidates']]==v['new_compact_only_slots']
    for row in v['candidates']:
        assert row['classification']=='unclassified' and row['candidate_absent_from_finalized_census'] is True and row['raw_payload_read'] is False
        assert row['slot_index_trace']['query_slot']==row['query_slot'] and row['slot_index_trace']['matched']['cid_hex']==row['cid_index_trace']['query_cid_hex']
        assert row['same_cid_query_keys_in_full_epoch'] and row['cid_index_trace']['section']['length']>0


def main():
    assert os.geteuid()==0 and __debug__
    spec=H['bound'](H['ref'](HERE/'sources.json'));mode=spec['mode'];unit=C['UNITS'][mode]
    assert HERE==(C['KIT'] if mode=='compile' else C['CLOSE'])
    assert os.sched_getaffinity(0)==set(spec['cpus'])
    cg=Path('/sys/fs/cgroup/system.slice')/unit
    assert (cg/'memory.max').read_text().strip()==str(spec['ram_bytes']) and (cg/'memory.swap.max').read_text().strip()=='0'
    iid=os.environ['INVOCATION_ID'];assert re.fullmatch('[a-f0-9]{32}',iid)
    admission_ref=H['ref'](HERE/'admission.json');admission=H['bound'](admission_ref)
    assert admission['unit']==unit and admission['source']==H['ref'](HERE/'sources.json') and admission['actor']==H['ref'](Path(__file__))
    # No online service checks during this private-network service; parent validated
    # the exact cohort immediately before admission and owns the launch boundary.
    assert admission['report']==spec['report'] and admission['dispatch_release']==spec['dispatch_release']
    recipe=spec['recipe'];commands=recipe['commands'];output=HERE/'output'
    source=Path(spec['source_tree'])/C['SOURCE']
    assert H['sha'](source)==C['SOURCE_SHA']
    def recheck():
        assert H['sha'](source)==C['SOURCE_SHA']
        if mode=='compile':
            assert H['ref'](recipe['rustc']['path'])==recipe['rustc']
            for path,digest in recipe['dependencies'].items():assert H['sha'](path)==digest
        else:
            accepted=H['bound'](spec['compiler_acceptance'])
            assert H['ref'](accepted['artifact']['path'])==accepted['artifact']
            assert H['ref'](spec['closure_references']['path'])==spec['closure_references']
            assert H['ref'](accepted['proposal']['path'])==accepted['proposal']
    results=[];recheck()
    for command in commands:
        ran=subprocess.run(command['argv'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        print(ran.stdout,flush=True);ran.check_returncode()
        if command['phase']=='tests':validate_tests(ran.stdout,command['required_selectors'])
        results.append(dict(phase=command['phase'],argv=command['argv'],exit_code=0,stdout=ran.stdout))
    recheck();depfiles={}
    if mode=='compile':
        for name in ('source.d','source-tests.d'):
            path=output/name;text=path.read_text().replace('\\\n','');part=text.split('\n\n')[0].split(': ',1)[1]
            assert {str(Path(x).resolve()) for x in shlex.split(part)}=={str(source)}
            depfiles[name]=H['ref'](path)
        (output/'source').chmod(0o555)
    packet=output/'diagnostic.json'
    proposal=H['ref'](packet);value=H['bound'](proposal);validate_packet(value,mode)
    assert json.loads(results[-1]['stdout'])==proposal
    expected={'diagnostic.json','source','source-tests','source.d','source-tests.d'}
    assert {p.name for p in output.iterdir()}==expected
    if mode=='close':assert value['source']==spec['static_source'] and value['closure_binding']==spec['closure_references']
    result=dict(schema='foundation-212-91692166-bounded-diagnostic-build-v1',mode=mode,unit=unit,
        invocation_id=iid,admission=admission_ref,source=H['ref'](HERE/'sources.json'),source_revision=spec['published_revision'],
        source_sha256=C['SOURCE_SHA'],commands=commands,command_results=results,proposal=proposal,depfiles=depfiles,
        artifact=H['ref'](output/'source') if mode=='compile' else H['bound'](spec['compiler_acceptance'])['artifact'],
        normal_test_count=10 if mode=='compile' else 0,tests_passed=mode=='compile',diagnostic_completed=True,
        compiler_acceptance=spec.get('compiler_acceptance'),report=spec['report'],dispatch_release=spec['dispatch_release'],
        source_accepted=False,correction_authorized=False,replay_admitted=False,publication_authorized=False)
    H['put'](output/'build.json',result)

if __name__=='__main__':main()
