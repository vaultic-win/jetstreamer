"""Admit the bounded actor, then accept only its exact successful PID1 invocation and output."""
from pathlib import Path
import argparse,json,os,runpy,subprocess,time
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--deployment-plan-sha',required=True);a=p.parse_args()
    assert os.geteuid()==0 and __debug__
    spec=H['bound'](H['ref'](HERE/'sources.json'));mode=spec['mode'];unit=C['UNITS'][mode]
    seal=H['bound'](H['ref'](HERE/'deployment-seal-receipt.json'));assert seal['plan_sha256']==a.deployment_plan_sha
    assert not (HERE/'accepted-build.json').exists()
    H['gate'](spec,True);H['publication'](spec,True)
    subprocess.run(['/usr/bin/python3','-IB',str(HERE/'admit.py')],check=True)
    launch_ref=H['ref'](HERE/'launch.json');launch=H['bound'](launch_ref);iid=launch['owner']['InvocationID']
    h=H['helper']();deadline=time.monotonic()+135
    while h['props'](unit,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
        assert time.monotonic()<deadline;time.sleep(2)
    h['drained'](unit);boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    cursor=h['clean_success'](unit,iid,boot)
    build_ref=H['ref'](HERE/'output/build.json');b=H['bound'](build_ref)
    assert b['schema']=='foundation-212-91692166-bounded-diagnostic-build-v1' and b['mode']==mode and b['unit']==unit
    assert b['invocation_id']==iid and b['admission']==launch['admission'] and b['source']==H['ref'](HERE/'sources.json')
    assert b['source_sha256']==C['SOURCE_SHA'] and b['source_revision']==spec['published_revision']
    assert b['commands']==spec['recipe']['commands'] and len(b['commands'])==len(b['command_results'])
    for command,result in zip(b['commands'],b['command_results'],strict=True):
        assert result['argv']==command['argv'] and result['phase']==command['phase'] and result['exit_code']==0
    checker=H['module'](HERE/'build.py',spec['operator_hashes']['build.py'])
    checker['validate_packet'](H['bound'](b['proposal']),mode)
    assert b['artifact']==H['ref'](b['artifact']['path']) and b['diagnostic_completed'] is True
    if mode=='compile':
        assert b['normal_test_count']==10 and b['tests_passed'] is True
        checker['validate_tests'](b['command_results'][1]['stdout'],b['commands'][1]['required_selectors'])
        assert set(b['depfiles'])=={'source.d','source-tests.d'}
        for name,row in b['depfiles'].items():assert row==H['ref'](HERE/'output'/name)
    else:
        assert b['normal_test_count']==0 and b['tests_passed'] is False
        assert b['compiler_acceptance']==spec['compiler_acceptance']
    assert b['report']==spec['report'] and b['dispatch_release']==spec['dispatch_release']
    assert b['source_accepted'] is b['correction_authorized'] is b['replay_admitted'] is b['publication_authorized'] is False
    drain=H['put'](HERE/'verified-drain.json',dict(unit=unit,invocation_id=iid,launch=launch_ref,build=build_ref,
        pid1_success=cursor,physically_drained=True,publication_authorized=False))
    acceptance=H['put'](HERE/'accepted-build.json',dict(b,build=build_ref,launch=launch_ref,verified_drain=drain,pid1_success=cursor,physically_drained=True))
    print(json.dumps(dict(acceptance=acceptance,proposal=b['proposal'],artifact=b['artifact'],replay_admitted=False)))

if __name__=='__main__':main()
