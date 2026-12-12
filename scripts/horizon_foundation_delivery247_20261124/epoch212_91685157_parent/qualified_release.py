"""Validate the published E212, E256, E266 and corrected E266 control chain."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import hashlib
import re
import runpy
import subprocess
import time

if not __debug__:
    raise SystemExit('assertions required')

VAR=Path('/var/lib/jetstreamer')
OBSERVATIONS=Path('/home/ubuntu/.codex/diagnostics')
HERE=Path(__file__).resolve().parent
PARENT=VAR/'horizon212-91685157-parent-build-dec12-v1/controls'
SCRIPTS='scripts/horizon_foundation_delivery247_20261124/'
PAIRS={
    'cpu266.py':(SCRIPTS+'epoch212_91677935_to_266_cpu/cpu266.py',
                 'f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45'),
    'delivery_pair.py':(SCRIPTS+'epoch212_91677935_delivery_transition/delivery_pair.py',
                        '3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553'),
    'controls266.py':(SCRIPTS+'epoch212_91677935_to_266/controls266.py',
                      '0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723'),
}


def source(name):
    return HERE/name if HERE==PARENT else HERE.parents[2]/PAIRS[name][0]


def module(name):
    path=source(name)
    assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==PAIRS[name][1]
    return SimpleNamespace(**runpy.run_path(str(path)))


X,D,N=map(module,PAIRS)
REFS=X.arguments('445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5',
                 'd5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f',
                 '97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3')
RELEASE=REFS['release']
ACCEPTED={k:REFS[k] for k in ('native','fleet')}
UNION=X.STEM.removesuffix('-')
REVISION=X.BUILD
SOURCE_REV='cd90769d38456341bb46026d13beef40e0a83664'
REPORT_FLOOR=1011


def generation(reference):
    assert reference==RELEASE
    return UNION


def origin():
    tip=D.git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',tip)
    remote=subprocess.check_output(['runuser','-u','ubuntu','--','git','--no-replace-objects','-C',
                  str(D.REPO),'ls-remote','origin','refs/heads/account-updates'],timeout=90)
    assert remote.split()==[tip.encode(),b'refs/heads/account-updates']
    return tip


def source_proof(tip):
    # This authenticates the 823 original paths plus all exact private overlays.
    # Direct comparison of a private module to its restored canonical name is invalid.
    D.git('merge-base','--is-ancestor',SOURCE_REV,tip)
    D.blobs(tip,dict(PAIRS.values()))
    proof=X.controls(D,N,tip,REFS)
    assert proof['checked_source']==tip and X.bindings(proof)==REFS
    assert proof['cpu_correction']['restored_inputs']==836 and proof['reader_path_count']==77
    assert proof['controls']==ACCEPTED|{'collector':D.ACCEPTED['collector']}
    assert len(proof['ledger'])==9
    return proof


def current_sources(repo,build):
    tip=origin()
    repo=Path(repo)
    assert subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                  '-C',str(repo),'rev-parse','refs/remotes/origin/account-updates^{commit}']).decode().strip()==tip
    assert build['source_revision']==REVISION
    assert any(build==D.bound(ref) for ref in ACCEPTED.values())
    return source_proof(tip)


def selected(kind,bound,ref,success):
    b=D.build_proof(kind,ACCEPTED[kind])
    assert b['source_revision']==REVISION and b['artifact']==ref(b['artifact']['path'])
    assert len(b['source_hashes'])=={'native':311,'fleet':684}[kind]
    assert len(b['additional_exact_tests'])=={'native':138,'fleet':53}[kind]
    launch=bound(b['launch'])
    unit=bound(launch['admission'])['unit']
    success(unit,b['invocation_id'],b['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    return b


def native(reference,bound,ref,success):
    generation(reference)
    release=bound(reference)
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['producer_admitted'] is release['publication_authorized'] is False
    build=selected('native',bound,ref,success)
    assert release['build']==ACCEPTED['native']
    assert release['roster']==build['artifact'] and release['source_revision']==REVISION
    return release


def timestamp(value):
    return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()


def report_fields(reference,completion,observer,fleet,now):
    path=Path(reference['path'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert path.parent.parent==OBSERVATIONS and path.name=='completion.json' and match
    assert int(match[1])>=REPORT_FLOOR
    assert completion['controls']==ACCEPTED
    assert completion['observer']['path']==str(OBSERVATIONS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert completion['fleet']['path']==str(path.with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert fleet['sampled_at_utc']==observer['recorded_at_utc']
    cadence=observer['cadence']
    assert cadence['observation_reason']=='routine' and cadence['routine_minimum_interval_enforced'] is True
    assert cadence['minimum_interval_seconds']==1800
    start=timestamp(observer['recorded_at_utc'])
    assert timestamp('2026-12-12T18:28:44Z')<=start<=now
    deadline=cadence['next_routine_observation_not_before_utc']
    assert timestamp(deadline)==start+1800 and now<timestamp(deadline)
    return deadline


def report(reference,release_ref,bound,ref,success,verify_fleet_sources=None):
    generation(release_ref)
    completion=bound(reference)
    assert completion['controls']==ACCEPTED
    fleet=selected('fleet',bound,ref,success)
    registry=bound(fleet['native_registry_test_prerequisite'])
    assert registry['native_release']==release_ref and registry['native_acceptance']==ACCEPTED['native']
    assert registry['native_source_revision']==REVISION
    if verify_fleet_sources is not None:
        verify_fleet_sources(fleet)
    return report_fields(reference,completion,bound(completion['observer']),bound(completion['fleet']),time.time())
