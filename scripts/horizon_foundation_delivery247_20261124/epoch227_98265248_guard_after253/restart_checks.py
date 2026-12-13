"""Verify the last accepted guard before deriving the new qualification."""
from pathlib import Path


def previous(read,method,renderer,history,prereqs,suite,commands):
    pin=history['DONOR']
    a=read(pin)
    assert a['schema']=='foundation-227-98265248-guard-build-accepted-v1'
    assert a['invocation_id']==a['inv']=='eb3f2fef85dd4c029c5fe8d198d1f49e'
    assert a['source_revision']=='866214bb4a06980bc8ea5678fd841c0039dffaaa'
    assert a['tests_passed'] is a['cgroup_drained'] is True
    assert a['production_admitted'] is a['publication_authorized'] is False
    assert a['guard']==dict(path=str(renderer['D']['KIT']/'output/guard'),
        sha256='84c68fbf199b407c66a49f144504ad88759ae52b3420ea8c9b341b35f2e6a5e7')
    launch,drain,admit,r,pub=map(read,(a[k] for k in ('launch','verified_drain','admission','recipe','source_publication')))
    assert drain['launch']==a['launch'] and drain['invocation_id']==a['inv']==launch['owner']['InvocationID']
    assert drain['cgroup_gone'] is True and drain['pid1_success']==a['pid1_success_cursor']
    assert drain['manager']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert launch['admission']==a['admission'] and admit['recipe']==a['recipe']
    assert pub['remote_contained'] is True and pub['source_revision']==a['source_revision']==r['source_revision']
    assert pub['operator_inputs']['enroll.py']=='2a093c7a98d8aa8742bb26aa7d0a88ceae6b0032fcbe40b181defd81e8c3d9fc'
    assert a['prerequisites']==r['prerequisites']==prereqs
    assert a['source_inputs']==r['input_hashes']==method['source_hashes']==pub['input_hashes']
    assert a['source_hashes']==method['rendered_sha256']=={n:f['sha256'] for n,f in r['sources'].items()}
    assert r['commands']==a['commands']==commands(renderer['D']['KIT'])
    assert r['compiler']==a['compiler']==method['compiler']
    assert r['dependency_identities']==a['dependencies']==method['dependencies'] and len(a['dependencies'])==6
    assert r['unit']==admit['unit']==renderer['D']['UNIT'] and r['kit']==str(renderer['D']['KIT'])
    assert r['donor_acceptance']==method['acceptance'] and r['publication']==a['source_publication']
    assert [row['argv'] for row in a['selected_tests']]==r['selected_test_commands']
    assert [row['argv'][1] for row in a['selected_tests']]==method['selected_tests']+renderer['D']['NEW_TESTS']
    for row in a['selected_tests']:
        name=row['argv'][1]
        assert row['argv']==['/tmp/guard-tests',name,'--exact','--test-threads=1']
        assert 'test '+name+' ... ok' in row['output'].splitlines()
        assert '1 passed; 0 failed; 0 ignored' in row['output']
    suite(a['full_test_output'],False)
    history['check'](read)
    return a
