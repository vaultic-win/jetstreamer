"""Reproduce the guarded E212 disk reduction from the immutable Rust result."""
import argparse
import json
import os
from pathlib import Path
import runpy
import stat

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/'capacity.py'))
F = runpy.run_path(str(HERE/'finish-profile.py'))
read, bound, sha, canonical = (C[k] for k in ('read','bound','sha','canonical'))
RUNTIME, KIT = C['RUNTIME'], F['KIT']
ORIGINAL = Path('/home/ubuntu/.jetstreamer-private/epoch212-91677935-profile-v997-dec12-v1')
RUST = {
    'profile.json':'9e9e87fc052e17f70ba044f9671f7a2035ee14ed8403031316aa633377893730',
    'preflight.json':'acfdbcade48f4393dc061c65b8c16383cd68bb8e0da04f8a2ec7786de50cf072',
    'recorded-extent.json':'b39be0270f4f13fc9935dc768cf0eec9d2c9340c94558981ac0f8de10031acb9',
    'compiled-source.json':'a41df79cab64c1b22fcb3753b36ced724547f9e5f3d2e0fb46c0039912363533',
}
HELPER = dict(path='/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1/accepted-build.json',
              sha256='2121e0f3d024e65e5e460493ea80f016b96e64acad2cba386202f0dedf9e93d0')
DRAIN = dict(path=str(KIT/'verified-drain.json'),sha256='3a990a26c440717f18488b929240b00042820126103f3869522bf4aba9fd6119')
OPERATOR = dict(path=str(KIT/'source.json'),sha256='f6f70d7a457df0f28b63dea8031216d5fd6f7bb95bda0fe6f78d3e88da4ccb8b')
BUDGET = '565ac8c2fb206956e3345851456ff5d5ccea66ff4b71524cd82cb88d817d476e'


def runtime(name, digest):
    return dict(path=str(RUNTIME/name),sha256=digest)


def validate_helper(helper, operator, profile, fixture, scope, output):
    assert helper['schema']=='foundation-212-91677935-runtime-consumer-build-v1'
    assert helper['source_revision']=='8886b871e069f667f632e69a6a65fc07e3358072'
    assert helper['source']['sha256']=='5f9de3d616b5c1f8e712421186fda34b19387ea528c9797ce60a758045b081d6'
    assert helper['tests_passed'] is helper['actual_retained_input_tests_passed'] is helper['cgroup_drained'] is True
    assert helper['pid1_success'].startswith('s=') and helper['parent_or_worker_rebuilt'] is False
    for key, n in (('ignored',3),('normal',18)):
        assert len(set(helper[key+'_selectors']))==helper[key+'_tests_passed']==n
    for selector in helper['ignored_selectors']:
        assert 'test '+selector+' ... ok' in helper['actual_test_outputs'][selector].splitlines()
    assert helper['parent_verified_drain']==profile['parent_verified_drain']==operator['parent_verified_drain']
    assert helper['artifact']['sha256']==operator['runtime_consumer']['sha256']=='0adc51be183d308e47f1e5c4cd408b2dc70e5ab39941a894fc82ab0fe521c428'
    assert scope['source']==operator and scope['worker_authorized'] is False
    assert fixture['guard_drained'] is fixture['producer_drained'] is True
    assert fixture['publication_authorized'] is fixture['worker_started'] is fixture['production_admitted'] is False
    assert fixture['pid1_success_cursor'].startswith('s=')
    assert fixture['invocation']==output['invocation']=='ab6b13f96bd7439fa7abb313b43ca7d6'
    assert output['readonly_inputs']==4 and output['returncode']==1 and output['worker_started'] is False
    assert output['kernel_worker_execve_errno']=='EACCES' and output['bound_worker_noexec'] is True
    assert output['uid1000_input_opens'] is output['readonly_inputs_noexec'] is output['metadata_readonly_noexec'] is True
    assert output['exec_trace_sha256']=='7bf4332181c938fb40c53fa902199666e255ea373e4075eda6ab2f0fd85e7965'
    assert output['worker_source_sha256']==profile['worker']['sha256']
    for key in ('node','worker'):
        assert profile[key]==scope[key]==fixture[key]
    assert operator['prospective_inputs']==profile['prospective_inputs']


def verify_delta(old, before, new, evidence, budget):
    assert old['disk_bytes_whole_tree']==320<<30 and old['placement_home_bytes']==(330<<30)+(128<<20)
    assert before['profile']==runtime('profile.json',RUST['profile.json'])
    assert new==dict(old,disk_bytes_whole_tree=128<<30,placement_home_bytes=(138<<30)+(128<<20))
    assert new['producer_ram_bytes']==budget['producer_memory_bytes']==144<<30
    assert new['disk_bytes_whole_tree']==budget['tree_cap_bytes']
    assert new['placement_home_bytes']==budget['placement_home_bytes']
    assert new['filesystem_guard_sampling_allowance_bytes']==budget['sampling_bytes']==10<<30
    assert new['disk_bytes_evidence']==budget['receipt_bytes']==128<<20
    assert new['predecessor_terminal']==budget['terminal']
    assert budget['reservation_issued'] is budget['publication_authorized'] is False
    assert sha(canonical(budget))==BUDGET
    assert evidence==dict(before,profile=runtime('profile.json',sha(canonical(new))),
        original_profile=runtime('original-profile.json',RUST['profile.json']),
        original_preflight=runtime('original-preflight.json',RUST['preflight.json']),
        guarded_budget=runtime('budget-evidence.json',BUDGET))


def render():
    assert __debug__
    assert set(RUST)=={p.name for p in ORIGINAL.iterdir()}
    base={name:read(ORIGINAL/name) for name in RUST}
    assert {k:sha(v) for k,v in base.items()}==RUST
    old,before,extent,compiled=(json.loads(base[name]) for name in RUST)
    fixture,helper,operator=(bound(ref) for ref in (DRAIN,HELPER,OPERATOR))
    scope,output=bound(fixture['scope']),bound(fixture['stdout'])
    validate_helper(helper,operator,old,fixture,scope,output)
    plan=bound(operator['prospective_inputs'])
    F['fields'](old,before,extent,compiled,plan,fixture,DRAIN)
    assert old['extent']==runtime('recorded-extent.json',RUST['recorded-extent.json'])
    assert old['compiled_source']==runtime('compiled-source.json',RUST['compiled-source.json'])
    assert before['fixture_inputs']==scope['bindings']
    assert before['native_mount_and_cli_preflight_passed'] is True
    budget=C['history']()
    assert canonical(budget)==(HERE/'budget-evidence.json').read_bytes()
    profile=dict(old,disk_bytes_whole_tree=C['TREE'],placement_home_bytes=C['HOME'])
    evidence=dict(before,profile=runtime('profile.json',sha(canonical(profile))),
        original_profile=runtime('original-profile.json',RUST['profile.json']),
        original_preflight=runtime('original-preflight.json',RUST['preflight.json']),
        guarded_budget=runtime('budget-evidence.json',BUDGET))
    verify_delta(old,before,profile,evidence,budget)
    assert bound(DRAIN)==fixture and bound(OPERATOR)==operator and bound(HELPER)==helper
    assert {name:read(ORIGINAL/name) for name in RUST}==base
    return {**base,'profile.json':canonical(profile),'preflight.json':canonical(evidence),
        'original-profile.json':base['profile.json'],'original-preflight.json':base['preflight.json'],
        'budget-evidence.json':canonical(budget)}


def validate_stage(path, expected):
    docs=render()
    assert path.is_absolute() and path.resolve(strict=True)==path and path.stat().st_uid==0
    assert {p.name for p in path.iterdir()}==set(docs)==set(expected)
    for name,data in docs.items():
        assert sha(data)==expected[name] and read(path/name)==data,name
        assert stat.S_IMODE((path/name).stat().st_mode)==0o400


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',required=True,type=Path)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    path=args.stage
    assert path.is_absolute() and path.resolve()==path and not path.exists()
    docs=render()
    expected=runpy.run_path(str(HERE/'prepare_deployment.py'))['EXPECTED_METADATA']
    assert {k:sha(v) for k,v in docs.items()}==expected
    path.mkdir(mode=0o700)
    for name,data in docs.items():
        with (path/name).open('xb') as out:
            os.fchmod(out.fileno(),0o400)
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
    for folder in (path,path.parent):
        fd=os.open(folder,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    validate_stage(path,expected)
    print(json.dumps(dict(stage=str(path),files=expected,production_admitted=False,
                          reservation_issued=False,publication_authorized=False)))


if __name__=='__main__':
    main()
