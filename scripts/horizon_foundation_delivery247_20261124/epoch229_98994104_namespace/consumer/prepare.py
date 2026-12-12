"""Render the real profile, preflight, startup and consumer pins after the workerless fixture drains."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
CHECK=runpy.run_path(str(HERE.parent/'check_evidence.py'))
V=CHECK['V']
STATE=V/'horizon229-98994104-retained-disk-v1'
NAMESPACE=V/'horizon229-98994104-retained-namespace-dec12-v1'
REC=V/'horizon229-98994104-retained-fixture-receipts-dec12-v1'
OLD=CHECK['OLD_STATE']
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-disk-v1')
PRIOR=Path('/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-disk-v1')
LAYOUT='b4527056d60340e8c1ef7a27ef175e46be405f67329ef3e0085f27af4f698455'
STARTUP='dd82b09f5be22d64d32af052f10cdf6aaf75cf98e39c057d40452d16f88675d9'
DIGEST=lambda data:hashlib.sha256(data).hexdigest()

def write(path,data):
    with path.open('xb') as f:
        os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
    return dict(path=str(path),sha256=DIGEST(data))

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def immutable(path):
    m=path.lstat()
    assert path.is_file() and path.resolve()==path and m.st_nlink==1 and m.st_uid==0 and not m.st_mode&0o222
    assert m.st_size<1<<20
    return dict(path=str(path),sha256=DIGEST(path.read_bytes()))

def startup(profile_sha):
    data=(OLD/'assets/disk_startup.py').read_bytes()
    assert DIGEST(data)==STARTUP
    text=data.decode().replace('98986209-bank98985338','98994104-retained')
    text=text.replace('98985338-causal-namespace-dec11-v1','98994104-retained-namespace-dec12-v1')
    text=text.replace('98986209-standalone-disk','98994104-retained-disk')
    text=text.replace(CHECK['OLD_PROFILE_SHA'],profile_sha)
    text=text.replace('98986209','98994104').replace('98_986_209','98_994_104')
    ast.parse(text)
    assert '98985338' not in text and '98986209' not in text and profile_sha in text
    return text.encode()

def fixture(profile,plan,drain,result,retired):
    assert profile['schema']=='foundation-epoch229-98994104-retained-disk-runtime-profile-v1'
    assert profile['fixture_verified_drain']==profile['exact_disk_namespace_fixture']
    assert profile['namespace_qualified'] is True
    assert all(profile[k] is False for k in ('launchable','control_enrollment_qualified','causal_proof_complete','production_admitted','publication_authorized','strict_overlap_verified'))
    assert profile['node']['sha256']==plan['parent_sha256'] and profile['worker']['sha256']==plan['worker_sha256']
    assert profile['argv']==plan['argv'] and profile['environment']==plan['environment'] and profile['readonly_bindings']==plan['bindings']
    assert result['errno']=='EACCES' and result['worker_started'] is False and result['invocation']==drain['invocation']
    assert result['plan_sha256']==profile['fixture_plan']['sha256'] and retired['drain_sha256']==profile['fixture_verified_drain']['sha256']
    assert retired['image_absent'] is True and all(drain[k] for k in ('producer_drained','guard_drained','mount_drained','shadow_absent'))
    assert len(plan['bindings'])==len(result['bindings'])==6
    for row in plan['bindings']:
        obs=result['bindings'][row['kind']]
        assert len(obs)==8 and all(obs[k]==row[k] for k in obs)
    assert profile['strict_overlap_required']['positions']==7741 and profile['expected_positions']==15636 and profile['new_segment']==dict(positions=7895,blocks=7300,skips=595)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',nargs=2,required=True)
    parser.add_argument('--stage',type=Path,required=True)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    CHECK['check']()
    candidate=Path(args.candidate[0]);candidate_ref=immutable(candidate)
    assert candidate.name=='fixture-qualified-candidate-profile.json' and candidate_ref['sha256']==args.candidate[1]
    profile=CHECK['getref'](candidate_ref)
    plan_ref=immutable(NAMESPACE/'fixture-plan.json')
    assert profile['fixture_plan']==plan_ref
    assert profile['fixture_verified_drain']==immutable(REC/'verified-drain.json')
    assert profile['fixture_retirement']==immutable(REC/'retired.json')
    result_ref=immutable(REC/'sealed-result.json')
    fixture(profile,CHECK['getref'](plan_ref),CHECK['getref'](profile['fixture_verified_drain']),
            CHECK['getref'](result_ref),CHECK['getref'](profile['fixture_retirement']))
    src=CHECK['bound'](CHECK['SOURCE'],CHECK['SOURCE_SHA'])
    assert profile['strict_overlap_required']==src['overlap'] and profile['closed_predecessor']==src['closed_predecessor']
    assert profile['slots']==[98978469,98994104] and profile['new_segment_first_slot']==98986210
    assert [CHECK['getref'](r)['positions'] for r in profile['finalized_census_segments']]==[7741,7895]
    assert profile['run_root']==str(ROOT) and profile['state_root']==str(STATE)
    assert profile['archive']==str(ROOT/'output/epoch-229-slots-98978469-98994104.jet')
    assert profile['trace_backing']==str(ROOT/'trace') and profile['trace_bytes_included_in_whole_tree'] is True
    prior=CHECK['bound'](OLD/'profile.json',CHECK['OLD_PROFILE_SHA'])
    for key in ('causal_repairs_preserved',):
        assert src[key]==[98979572,98981869,98984299,98985338]
    for key in ('second_causal_discriminator','third_causal_discriminator','fourth_causal_discriminator',
                'second_causal_wire','second_causal_vote_wire','third_causal_wire','third_causal_vote_wire',
                'fourth_causal_wire','fourth_causal_vote_wire','bootstrap_custody','bootstrap_bank_witness'):
        assert profile[key]==prior[key],key
    layout=immutable(OLD/'assets/disk_layout.py')
    assert layout['sha256']==LAYOUT and profile['ext4_layout_helper'] is None
    profile['ext4_layout_helper']=dict(path=str(STATE/'assets/disk_layout.py'),sha256=LAYOUT)
    profile['terminal_metadata_authority']=src['snapshot_metadata']['authority']
    profile['fresh_terminal_metadata_authenticated']=False
    stage=args.stage;assert stage.is_absolute() and stage.parent.resolve()==stage.parent and not stage.exists()
    stage.mkdir(mode=0o700)
    profile_ref=write(stage/'profile.json',encode(profile)) | dict(path=str(STATE/'profile.json'))
    preflight=dict(schema='foundation-epoch229-98994104-retained-disk-preflight-v1',profile=profile_ref,
        source_profile=profile['finalized_source'],restored_bank=profile['bootstrap_bank_witness'],continuity=profile['continuity'],
        bootstrap_custody=profile['bootstrap_custody'],exact_disk_namespace_fixture=profile['fixture_verified_drain'],
        fixture_output=result_ref,native_mount_and_cli_preflight_passed=True,production_admitted=False,publication_authorized=False)
    preflight_ref=write(stage/'preflight.json',encode(preflight)) | dict(path=str(STATE/'preflight.json'))
    assets=[write(stage/'disk_startup.py',startup(profile_ref['sha256'])),layout]
    for name,h in [('epoch227_split_startup.py','c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5'),('epoch229_demotion_startup.py','6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf')]:
        r=immutable(OLD/'assets'/name);assert r['sha256']==h;assets.append(r)
    def target(r):
        return dict(path=str(STATE/'assets'/Path(r['path']).name),sha256=r['sha256'])
    pins=dict(profile=profile_ref,preflight=preflight_ref,node=profile['node'],worker=profile['worker'],
        fixture_plan=profile['fixture_plan'],actual_fixture=profile['fixture_verified_drain'],compiler=profile['compiler_drain'],
        worker_drain=profile['worker_compiler_drain'],retained_source=profile['finalized_source'],terminal=profile['predecessor_terminal'],
        prior_full_poh=profile['closed_predecessor']['completion'],prior_full_poh_drain=profile['predecessor_poh_drain'],
        prior_causal_receipts=src['closed_predecessor'],assets=list(map(target,assets)),source_phase='fixture-qualified',
        control_enrollment_qualified=False,production_admitted=False,publication_authorized=False)
    pin_ref=write(stage/'consumer-inputs.json',encode(pins))
    print(json.dumps(pin_ref))

if __name__=='__main__':
    main()
