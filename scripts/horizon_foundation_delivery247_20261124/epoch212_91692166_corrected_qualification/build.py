"""Execute an admitted donor rustc recipe or bounded late metadata binding; validation is Rust-owned."""
from pathlib import Path
import json,os,re,runpy,shlex,subprocess
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']

def validate_tests(output,selectors):
    assert f'test result: ok. {len(selectors)} passed; 0 failed; 0 ignored;' in output
    for name in selectors:assert output.splitlines().count('test '+name+' ... ok')==1,name

def validate_packet(v,mode):
    assert v['schema']==('foundation-212-91692166-static-source-v2' if mode=='compile' else 'foundation-212-91692166-retained-source-candidate-v2')
    assert v['epoch']==212 and v['bootstrap_slot']==91635541 and v['full_positions']==56625
    assert v['publication_authorized'] is v['replay_admitted'] is False
    assert v['all_exclusions']==[91638123,91647491,91659980,91686820] and v['unresolved_compact_candidates']==[]
    correction=v['compact_correction']
    assert correction['query_slot']==91686820 and correction['matching_key']==91751825
    assert correction['verified_headers']['sha256']=='4076ab7512d93888fe88d42d261e49551930656ad8d7a612750e033bb0f332b8'
    assert correction['payload_read'] is False and correction['row']==2366545
    assert (v['full_blocks'],v['full_skips'],v['new_blocks'],v['new_skips'])==(49400,7225,6100,909)
    assert v['full_blocks']+v['full_skips']==56625 and v['new_positions']==7009
    assert v['new_blocks']+v['new_skips']==7009 and v['full_blocks']==43300+v['new_blocks']
    assert v['successor_full_poh_verified'] is v['successor_strict_overlap_verified'] is False
    if mode=='compile':
        assert v['source_bounds']==[91635542,91692166] and v['new_bounds']==[91685158,91692166]
        assert v['held_input_identities_rechecked'] is v['original_index_full_presence_verified'] is v['original_suffix_sections_verified'] is True
        assert v['predecessor_independent_closed'] is False
    else:
        assert (v['first_slot'],v['last_slot'])==(91635542,91692166)
        assert v['future_strict_positions']==49616 and v['future_strict_blocks']==43300 and v['future_strict_skips']==6316
        assert v['future_strict_raw_range']==dict(start=92024232604,end_exclusive=92134885252)
        for key in ('predecessor_full_poh_verified','predecessor_strict_overlap_verified','predecessor_pid1_and_physical_closure_verified'):assert v[key] is True
        assert v['strict_all_record_fields_required'] is True and v['raw_write_translation'] is False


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
    packet=output/('static-source.json' if mode=='compile' else 'source-candidate.json')
    proposal=H['ref'](packet);value=H['bound'](proposal);validate_packet(value,mode)
    assert json.loads(results[-1]['stdout'])==proposal
    expected={'static-source.json','epoch-hashes.txt','finalized.bits','compact-candidates.json','source','source-tests','source.d','source-tests.d'} if mode=='compile' else {'source-candidate.json'}
    assert {p.name for p in output.iterdir()}==expected
    if mode=='close':assert value['source']==spec['static_source'] and value['closure_binding']==spec['closure_references']
    result=dict(schema='foundation-212-91692166-bounded-source-build-v2',mode=mode,unit=unit,
        invocation_id=iid,admission=admission_ref,source=H['ref'](HERE/'sources.json'),source_revision=spec['published_revision'],
        source_sha256=C['SOURCE_SHA'],commands=commands,command_results=results,proposal=proposal,depfiles=depfiles,
        artifact=H['ref'](output/'source') if mode=='compile' else H['bound'](spec['compiler_acceptance'])['artifact'],
        normal_test_count=14 if mode=='compile' else 0,tests_passed=mode=='compile',metadata_qualification_succeeded=True,
        compiler_acceptance=spec.get('compiler_acceptance'),report=spec['report'],dispatch_release=spec['dispatch_release'],
        replay_admitted=False,publication_authorized=False)
    H['put'](output/'build.json',result)

if __name__=='__main__':main()
