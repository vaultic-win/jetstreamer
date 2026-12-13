"""Canonical E227 control and publication proof for the E212 parent build."""
from datetime import datetime
import hashlib
from pathlib import Path
import re
import runpy
import subprocess
import time
from types import SimpleNamespace

if not __debug__:
    raise SystemExit('assertions required')

VAR=Path('/var/lib/jetstreamer')
OBSERVATIONS=Path('/home/ubuntu/.codex/diagnostics')
HERE=Path(__file__).resolve().parent
PARENT=VAR/'horizon212-91692166-parent-build-dec13-v2/controls'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_after229_dispatch_v1/'
PAIRS={'source_proof.py':(PACKAGE+'source_proof.py','63c95bcf2aa9078bad22f10736d9edb9716f52657b482849561b1e0271643fd3'),
       'account_controller.py':(PACKAGE+'account_controller.py','c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c')}


def source(name):
    return HERE/name if HERE==PARENT else HERE.parents[2]/PAIRS[name][0]


def module(name):
    path=source(name)
    assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==PAIRS[name][1]
    return SimpleNamespace(**runpy.run_path(str(path)))


def pin(path,sha256):
    assert Path(path).is_absolute() and re.fullmatch('[a-f0-9]{64}',sha256) and int(sha256,16)
    return dict(path=str(path),sha256=sha256)


D=module('source_proof.py')
D.blobs=D.exact
CONTROLLER=module('account_controller.py').CONTROLLER
PRIVATE='234303882b99fc158a2116fb8dc0a64a6848e493'
RESTORED='a2f2c89b7c148763ed006ca43e781592637176f1'
PLAN=pin(D.PLAN,'b265e3591c9c448116973c1b92369985d151ac20fa4178938deede3b83d1eee9')
REGISTRATION=pin(VAR/'horizon227-checkpoint-98265248-retained-production-v1/launch.json',
    '39c20fa002d4303e0530141efdeb332dcc2b1bcb864099794832f64a10ffbee0')
INSTALL=pin(VAR/'horizon227-98265248-private-verification-v1/installation.json',
    '25deadcadad5384b885a9d613c8232cfd730c28a6a160fb1ed9b140a348dd166')
RECHECK=pin('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-98265248-verify-reattest-v1032-v1/checked.json',
    '25c3b3b68c84d066fc549df552c9b5790e32beb26c4859ecbf16eac30451bd9c')
PEERS={
    '229':pin(VAR/'horizon229-99001853-retained-after227-dispatch-v1/verified-installation.json',
        '6aa0ce8f4ab987fe69aac93fa5a6c61664db433ff5d4d6cf35bc941f3eded2f3'),
    '231':pin(VAR/'horizon231-99958116-retained-after227-dispatch-v1/verified-installation.json',
        '7efec0e59cac5115973ddcb1dc9c5ef350ba2c982f424ab85d403cb47135c05e')}
REPLAYS={
    '227':('active_diagnostic_227_registration',REGISTRATION,
           'horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service'),
    '229':('active_diagnostic_229_registration',pin(VAR/'horizon229-99001853-retained-disk-v1/cadence-registration.json',
           '53b7e3aeed2fe779379bf779ab5bc5a2540391f649e9881111e721cea7b01010'),
           'horizon-qualify-229-99001853-retained-disk-v1.service'),
    '231':('active_hourly_231_registration',pin(VAR/'horizon231-99958116-retained-runtime-dec12-v1/cadence-registration.json',
           '7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8'),
           'horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service')}
KITS={k:VAR/(D.PREFIX+k) for k in D.ROLES}
BUILDS={r:pin(KITS[r]/'accepted-build.json',digest) for r,digest in {
    'native':'bdd2c14525e049ed62db61898c38d004f5932f0241c71a0e6b12e0383ecd66f9',
    'collector':'7b3baa92245afc6fca0ce6a5de499da2c5401f4b325c521703c498c03524dee7',
    'fleet':'514f9c5a8b5a5b14543857be1a856ee7ba529da4dd6d5c54f61b786fc3207be5'}.items()}
DRAINS={r:pin(KITS[r]/'verified-drain.json',digest) for r,digest in {
    'native':'6bdc4d64101868b4bcc069b9f1fbb0769c1a2f300bf6ef12229f16babbb64ff7',
    'collector':'910e010a2f2504da78a4175f6ee1831cca19ea3fff23f13c9ceb80fa431176b1',
    'fleet':'261d3d6ad0820dd60f3b5dbe9e605af7374d01cded8777e183752697b693e55a'}.items()}
RELEASE=pin(KITS['native']/'native-roster-release.json','c6debbda30b2e6b8232253e4862c7c57a6bba5b1a9234e2e7d7fa88c5447f317')
LINKS=dict(BUILDS,release=RELEASE,**{role+'_drain':row for role,row in DRAINS.items()})


def origin():
    tip=D.git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',tip)
    remote=subprocess.check_output(['runuser','-u','ubuntu','--','git','--no-replace-objects','-C',
                  D.REPO,'ls-remote','origin','refs/heads/account-updates'],timeout=90)
    assert remote.split()==[tip.encode(),b'refs/heads/account-updates']
    return tip


def references(proof):
    assert proof['private']==PRIVATE and proof['restored']==RESTORED
    assert proof['checked_source'] and proof['publication_authorized'] is False
    assert proof['launch_plan']==PLAN and proof['peers']==PEERS and proof['registration']==REGISTRATION
    assert proof['installation']==INSTALL and proof['reattestation']==RECHECK
    assert proof['controls']==BUILDS and proof['drains']==DRAINS and proof['release']==RELEASE
    assert proof['compiled_unique']==892 and proof['aliases']==17
    return LINKS


def source_proof(tip,refs,bound,ref,success):
    assert refs==LINKS
    D.git('merge-base','--is-ancestor',RESTORED,tip)
    D.git('merge-base','--is-ancestor',tip,'origin/account-updates')
    D.exact(tip,dict(PAIRS.values()))
    # Reuse the published E227 source checker. It authenticates all selectors,
    # alias bytes, compiled inputs, receipts and artifacts at the current tip.
    plan=D.controls(PLAN,bound,ref)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return plan_fields(tip,plan,refs,bound,success,boot)


def plan_fields(tip,plan,refs,bound,success,boot):
    assert plan['schema']=='foundation-epoch227-checkpoint-98265248-first-launch-plan-v1'
    assert plan['source_revision']==PRIVATE and plan['restored']==RESTORED
    assert plan['accepted_controls']==BUILDS and plan['native_release']==RELEASE
    assert bound(REGISTRATION)['launch_plan']==PLAN
    installed=bound(INSTALL)
    assert installed['reattestation']==RECHECK and installed['automatic_handoff_armed'] is True
    assert installed['controller_restart'] is installed['verifier_admitted'] is installed['publication_authorized'] is False
    recheck=bound(RECHECK)
    assert recheck['launch']==REGISTRATION and recheck['prepared']==installed['prepared']
    assert recheck['schema']=='foundation-227-controller-installation-reattestation-v1'
    assert recheck['controller_restart'] is recheck['publication_authorized'] is recheck['verifier_admitted'] is False
    assert recheck['controller_before']==installed['controller_before']==recheck['controller_after']==installed['controller_after']
    controller=bound(bound(REGISTRATION)['controller_launch'])
    assert all(recheck['controller_reattested'][k]==v for k,v in controller['owner'].items())
    assert recheck['controller_after']['OnSuccess']=='foundation-227-98265248-private-verification-dispatch-v1.service'
    for epoch,row in PEERS.items():
        peer=bound(row)
        assert peer['registration']==REPLAYS[epoch][1] and peer['switched'] is True
        assert peer['original_files_unchanged'] is peer['original_link_retained'] is True
        scope=bound(peer['scope'])
        assert scope['plan']==PLAN and scope['roster_release']==RELEASE
        assert scope['native']==BUILDS['native'] and scope['fleet']==BUILDS['fleet']
    compiled={}
    for role in D.ROLES:
        accepted=bound(BUILDS[role])
        review=plan['control_drains'][role]
        assert review['drain']==DRAINS[role]
        launch=bound(accepted['launch'])
        assert launch['owner']['InvocationID']==accepted['invocation_id']==review['invocation_id']
        assert bound(launch['admission'])['unit']==review['unit']
        success(review['unit'],accepted['invocation_id'],accepted['pid1_success'],boot)
        D.merge(compiled,accepted['source_hashes'])
    # Revalidate the historical copy's recorded tip as well as today's origin.
    D.exact(tip,D.published(plan['source_overlay'],compiled))
    proof=dict(private=PRIVATE,restored=RESTORED,checked_source=tip,publication_authorized=False,
        launch_plan=PLAN,peers=PEERS,registration=REGISTRATION,installation=INSTALL,reattestation=RECHECK,controls=BUILDS,drains=DRAINS,
        release=RELEASE,compiled_unique=len(compiled),aliases=len(plan['source_overlay']['paths']))
    assert references(proof)==refs
    return proof


def current_sources(repo,refs,bound,ref,success):
    tip=origin()
    assert subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                  '-C',str(repo),'rev-parse','refs/remotes/origin/account-updates^{commit}']).decode().strip()==tip
    proof=source_proof(tip,refs,bound,ref,success)
    assert origin()==tip
    return proof


def candidate(links,bound):
    assert links==LINKS
    release=bound(RELEASE)
    assert release['build']==BUILDS['native'] and release['source_revision']==PRIVATE
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['roster']==bound(BUILDS['native'])['artifact']
    return release


def timestamp(value):
    stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
    assert stamp.utcoffset().total_seconds()==0
    return stamp.timestamp()


def report_fields(reference,refs,completion,observer,fleet,config,plan,now):
    assert refs==LINKS
    path=Path(reference['path'])
    assert reference==pin(path,reference['sha256'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([1-9][0-9]+)',path.parent.name)
    assert path.parent.parent==OBSERVATIONS and path.name=='completion.json' and match and int(match[1])>=1035
    assert completion['controls']==BUILDS=={key:config[key+'_acceptance'] for key in D.ROLES}
    assert completion['configuration']['path']==str(path.with_name('reporting-config.json'))
    assert completion['observer']['path']==str(OBSERVATIONS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert completion['fleet']['path']==str(path.with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and fleet['publication_authorized'] is False
    prior=config['after229_dispatches']
    assert prior['builds']==prior['activation']['builds']==plan['prior_controls']['builds']
    assert prior['review']['release']==plan['prior_controls']['release']
    assert prior['review']['build']=='137005b5d119a094697f2d06bbfde1a354d8e09f'
    assert prior['review']['restored']=='8302d1af7ccecca5f2a3a4a92916a0bcd73bd287'
    active=config['after227_controls']
    assert active['builds']==BUILDS and active['release']==RELEASE
    assert active['overlay']==plan['source_overlay'] and active['registration']==REGISTRATION
    assert config['after227_dispatches']==PEERS
    assert config['after227_evidence']['activation']['installation']==INSTALL
    cadence=observer['cadence']
    assert cadence['observation_reason']=='routine' and cadence['routine_minimum_interval_enforced'] is True
    assert cadence['minimum_interval_seconds']==1800
    start=timestamp(observer['recorded_at_utc'])
    deadline=cadence['next_routine_observation_not_before_utc']
    assert timestamp('2026-12-13T06:54:18Z')<=start<=now<timestamp(deadline)==start+1800
    return deadline


def report(reference,links,bound):
    current=bound(reference)
    runpy.run_path(str(HERE/'incident.py'))['report_incident'](current,bound)
    return report_fields(reference,links,current,bound(current['observer']),bound(current['fleet']),
                         bound(current['configuration']),bound(PLAN),time.time())
