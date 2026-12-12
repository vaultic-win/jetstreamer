"""Require the repaired joint controls, published source and exact historical evidence."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import re
import runpy
import subprocess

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
    'joint_pair.py':(SCRIPTS+'joint_264_229_v1012/joint_pair.py',
                     'b406e4473d9b302a4b5f25e9dc01ccd3cf5f520123125603cdf68ba9adb5c611'),
}


def source(name):
    return HERE/name if HERE==PARENT else HERE.parents[2]/PAIRS[name][0]


def module(name):
    path=source(name)
    assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==PAIRS[name][1]
    return SimpleNamespace(**runpy.run_path(str(path)))


D,J=map(module,('delivery_pair.py','joint_pair.py'))
SOURCE_REV='cd90769d38456341bb46026d13beef40e0a83664'
KEYS=('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')
arguments=J.arguments
report=J.report
report_fields=J.report_fields
timestamp=J.timestamp


def origin():
    tip=D.git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',tip)
    remote=subprocess.check_output(['runuser','-u','ubuntu','--','git','--no-replace-objects','-C',
                  str(D.REPO),'ls-remote','origin','refs/heads/account-updates'],timeout=90)
    assert remote.split()==[tip.encode(),b'refs/heads/account-updates']
    return tip


def references(proof):
    assert proof['private']==J.PRIVATE and proof['restored']==J.RESTORED
    assert proof['compiled_unique']==852 and proof['reader_path_count']==77
    assert proof['original_sources']==836 and len(proof['ledger'])==9 and len(proof['history'])==4
    assert proof['publication_authorized'] is False
    assert sorted(proof['controls'])==sorted(proof['drains'])==sorted(J.ROLES)
    refs=dict(proof['controls'],release=proof['release'])
    refs.update({role+'_drain':row for role,row in proof['drains'].items()})
    J.checked(refs)
    return refs


def source_proof(tip,refs,bound,ref,success):
    D.git('merge-base','--is-ancestor',SOURCE_REV,tip)
    D.blobs(tip,dict(PAIRS.values()))
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    proof=J.controls(refs,tip,bound,ref,success,boot)
    assert references(proof)==refs and proof['checked_source']==tip
    return proof


def current_sources(repo,refs,bound,ref,success):
    J.checked(refs)
    tip=origin()
    assert subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                  '-C',str(repo),'rev-parse','refs/remotes/origin/account-updates^{commit}']).decode().strip()==tip
    proof=source_proof(tip,refs,bound,ref,success)
    assert origin()==tip
    return proof


def candidate(links,bound):
    J.checked(links)
    release=bound(links['release'])
    assert release['build']==links['native'] and release['source_revision']==J.PRIVATE
    assert release['producer_admitted'] is release['publication_authorized'] is False
    return release
