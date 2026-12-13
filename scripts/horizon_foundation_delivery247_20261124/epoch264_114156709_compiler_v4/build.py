"""Execute an admitted donor rustc recipe or bounded late metadata binding; validation is Rust-owned."""
from pathlib import Path
import json,os,re,runpy,shlex,subprocess
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']

def validate_tests(output,selectors):
    assert f'test result: ok. {len(selectors)} passed; 0 failed; 0 ignored;' in output
    for name in selectors:assert output.splitlines().count('test '+name+' ... ok')==1,name

def validate_packet(v,mode):
    assert v['schema']==('foundation-264-114156709-retained-v3-static-source-v1' if mode=='compile' else 'foundation-264-114156709-retained-v3-source-candidate-v1')
    assert v['epoch']==264 and v['publication_authorized'] is False
    if mode=='compile':
        assert v['original_entry_source_verified'] is v['fresh_endpoint_metadata_verified'] is True
        assert v['held_payload_identity_rechecked'] is False
        for key in ('predecessor_full_poh_verified','predecessor_strict_overlap_verified','predecessor_pid1_and_physical_closure_verified','successor_replay_admitted'):
            assert v[key] is False
        p=v['prospect'];assert p['expected_producer']=='b89da0d1590444719e8a5f9fd574f6a4'
        assert p['registration']==C['REG264']
    else:
        for key in ('predecessor_full_poh_verified','predecessor_strict_overlap_verified','predecessor_pid1_and_physical_closure_verified'):
            assert v[key] is True
        for key in ('successor_full_poh_verified','successor_strict_overlap_verified','replay_admitted'):
            assert v[key] is False
        assert v['strict_all_record_fields_required'] is True and v['raw_write_translation'] is False
        p=v
    assert (p['bootstrap_slot'],p['first_slot'],p['last_slot'],p['new_first_slot'])==(114128536,114128537,114156709,114149277)
    assert p['full']==dict(positions=28173,blocks=26800,skips=1373,indexed_bytes=30951839983)
    assert p['overlap']==dict(positions=20740,blocks=19700,skips=1040,indexed_bytes=22880728035)
    assert p['new']==dict(positions=7433,blocks=7100,skips=333,indexed_bytes=8071111948)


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
    assert results[-1]['stdout']==proposal['sha256']+' '+proposal['path']+'\n'
    expected={'static-source.json','source','source-tests','source.d','source-tests.d'} if mode=='compile' else {'source-candidate.json'}
    assert {p.name for p in output.iterdir()}==expected
    if mode=='close':assert value['source_inputs']==spec['static_source'] and value['closure_binding']==spec['closure_references']
    result=dict(schema='foundation-264-retained-v3-bounded-source-build-v1',mode=mode,unit=unit,
        invocation_id=iid,admission=admission_ref,source=H['ref'](HERE/'sources.json'),source_revision=spec['published_revision'],
        source_sha256=C['SOURCE_SHA'],commands=commands,command_results=results,proposal=proposal,depfiles=depfiles,
        artifact=H['ref'](output/'source') if mode=='compile' else H['bound'](spec['compiler_acceptance'])['artifact'],
        normal_test_count=11 if mode=='compile' else 0,tests_passed=mode=='compile',metadata_qualification_succeeded=True,
        compiler_acceptance=spec.get('compiler_acceptance'),report=spec['report'],dispatch_release=spec['dispatch_release'],
        replay_admitted=False,publication_authorized=False)
    H['put'](output/'build.json',result)

if __name__=='__main__':main()
