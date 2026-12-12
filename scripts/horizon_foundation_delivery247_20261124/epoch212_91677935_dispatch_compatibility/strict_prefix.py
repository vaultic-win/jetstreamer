"""Admit the strict retained prefix only after both independent PoH closures; collect the same PID 1 invocation."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import time
from types import SimpleNamespace

OP=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-retained212-v999-dec12-v1/operator')
CHECK='f2160bdb88879ab76604161b5316e9e85e867fcb6d2ae1d79972877e6c7e9e3c'
HERE=Path(__file__).resolve().parent
assert __debug__ and hashlib.sha256((HERE/'compatibility.py').read_bytes()).hexdigest()==CHECK
C=SimpleNamespace(**runpy.run_path(str(HERE/'compatibility.py')))


V=Path('/var/lib/jetstreamer')
STATE=V/'horizon229-98994104-bank98989414-disk-v1'
VERIFY=V/'horizon229-98994104-bank98989414-private-verification-v1'
SOURCE=V/'horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json'
UNIT='foundation-229-98994104-bank98989414-strict-prefix-v1.service'
FITTER=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
PROFILE_SHA='535e79a3d1c47d271a636fe60c7d1b0e09a7a52b351e3c60a9572d2a975d9f4f'
def ref(path):
    path=Path(path)
    assert path.resolve(strict=True)==path and path.is_file()
    with path.open('rb') as f:return dict(path=str(path),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def read(r):
    assert ref(r['path'])==r
    return json.loads(Path(r['path']).read_bytes())
def preconditions(release_sha):
    assert re.fullmatch(r'[0-9a-f]{64}',release_sha)
    r=ref(STATE/f'dispatch-release-{release_sha}.json');assert r['sha256']==release_sha
    release=read(r);section=release['fifth229_98994104']
    assert section['profile']==ref(STATE/'profile.json') and section['profile']['sha256']==PROFILE_SHA
    actor=section['collector'];assert ref(actor['path'])==actor
    profile=read(section['profile']);src=ref(SOURCE)
    assert src['sha256']=='8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b'
    prior=read(src)['closed_predecessor'];assert prior==profile['closed_predecessor']
    for key in ('terminal','completion','drain'):read(prior[key])
    reg,term,full,drain=(ref(p) for p in (STATE/'cadence-registration.json',STATE/'terminal.json',VERIFY/'completion.json',VERIFY/'verified-drain.json'))
    g,t,c,d=map(read,(reg,term,full,drain))
    assert t['unit']==g['unit']==profile['unit'] and t['launch']==reg and g['invocation_id']==t['invocation_id']==c['producer_invocation']
    assert t['state']=='checkpoint-verified' and t['guard_drained'] and t['producer_drained'] and t['failure'] is None
    assert c['full_poh_verified'] and (c['positions'],c['blocks'],c['skipped_slots'])==(15636,14500,1136)
    assert c['terminal']==term and d['completion']==full and d['guarded_producer_closed'] and d['pid1_success_cursor']
    assert re.fullmatch('[0-9a-f]{32}',c['verifier_invocation']) and d['verifier_invocation']==c['verifier_invocation']
    assert c['archive']==t['private_output']['archive'] and c['manifest']==t['private_output']['manifest']
    assert all(z['publication_authorized'] is False for z in (t,c,d,release))
    return dict(dispatch_release=r,collector=actor,source=src,registration=reg,terminal=term,completion=full,drain=drain),release
def select_census(pair,pieces,release):
    """Always retain the original dispatch identity and the E229 fifth collector."""
    expected=C.expected()
    lane=expected['lanes']['229']
    assert pieces['dispatch_release']==expected['strict229']['producer_release']
    assert pieces['registration']==lane['registration'] and release['roster']==expected['strict229']['requested_census']
    assert release['native_builds']['collector']==lane['collector']
    assert release['native_builds']['roster']==expected['old_controls']['native']
    assert release['native_builds']['fleet']==expected['old_controls']['fleet']
    assert pieces['collector']==release['fifth229_98994104']['collector']==C.bound(lane['collector'])['artifact']
    native=pair['artifacts']['native']
    assert native!=release['roster'] and pair['checked_count']==expected['expected_union_count']
    return native,dict(handoff=pair['handoff'],roster_release=pair['native_release'],acceptance=pair['controls']['native'],
                       roster=native,previous_roster=release['roster'],source_revision=C.REV,checked_source=pair['checked_source'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('op',choices=['launch','collect'])
    parser.add_argument('digest')
    parser.add_argument('handoff_sha')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    assert HERE==OP and Path(__file__)==OP/'strict_prefix.py'
    for name in ('strict_prefix.py','compatibility.py','expected.json','support.json','prior.json'):
        assert C.entry(OP/name)['mode']==0o400
    assert C.ref(STATE/'launch.py')['sha256']=='e686eaeaaa10066f48ec4a96bb3aed8e4f08d70b8f42785112b3aa3afdd83803'
    assert args.digest==C.expected()['strict229']['producer_release']['sha256']
    os.umask(0o077)
    pieces,release=preconditions(args.digest)
    launchpath=STATE/'strict-launch.json'
    ops=runpy.run_path(str(STATE/'launch.py'))['common']()
    stdout=STATE/'strict-output.json'
    compare='compare-fifth229-98994104-bank98989414-strict-prefix'
    if args.op=='collect':
        launch=read(ref(launchpath));p=read(launch['plan'])
        pair=C.accepted_pair(args.handoff_sha,historical=p['census_donor']['checked_source'])
        native,binding=select_census(pair,pieces,release)
        assert p['census_donor']==binding and p['strict_operator']==C.ref(__file__)
        assert all(p[k]==v for k,v in pieces.items())
        ops['drained'](UNIT)
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        assert launch['boot']==boot and launch['owner']['Id']==UNIT
        success=ops['clean_success'](UNIT,launch['owner']['InvocationID'],boot)
        assert 0<stdout.stat().st_size<=8<<20
        result=read(ref(stdout))
        assert result['plan']==launch['plan'] and result['successor']==pieces['terminal'] and result['successor_drain']==pieces['drain']
        assert (result['positions'],result['blocks'],result['skips'])==(7741,7200,541) and result['strict_overlap_accepted'] and not result['publication_authorized']
        print(json.dumps(ops['publish'](STATE/'strict-overlap-verified-drain.json',dict(launch=ref(launchpath),result=result,output=ref(stdout),pid1_success_cursor=success,strict_overlap_verified=True,publication_authorized=False))))
        return
    pair=C.accepted_pair(args.handoff_sha)
    native,binding=select_census(pair,pieces,release)
    assert ref(native['path'])==native
    for row in pair['ledger'].values():
        built=C.bound(row['drain'])
        ops['drained'](built['unit'])
        assert ops['clean_success'](built['unit'],row['owner'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))==built['pid1_success']
    assert ref(FITTER)['sha256']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    fit=runpy.run_path(str(FITTER))['live']
    fit.__globals__['KIT']=FITTER.parent
    project=runpy.run_path(str(STATE/'launch.py'))['project_registered_controller']
    census=json.loads(ops['run'](native['path'],str(V/('horizon262-foundation-roster-229-strict-'+str(time.time_ns()))),'--active-census-ready-226',timeout=70))
    basis=read(census)
    with (V/'horizon-seven-publication-controller-v222/cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert preconditions(args.digest)==(pieces,release)
        assert C.tip()==pair['checked_source'] and ref(native['path'])==native
        assert C.bound(pair['native_release'])['roster']==native
        assert not stdout.exists() and not launchpath.exists() and not (STATE/'strict-overlap-plan.json').exists()
        ops['drained'](UNIT)
        projected,controller=project(basis)
        result=fit(projected,STATE,{0,1},6<<30,64<<20)
        assert project(basis)==(projected,controller)
        result['registered_controller_227']=controller
        plan=ops['publish'](STATE/'strict-overlap-plan.json',dict(**pieces,schema='foundation-229-98994104-bank98989414-strict-prefix-plan-v1',
            epoch=229,strict_overlap_required=True,history_exception_allowed=False,publication_authorized=False,
            memory_bytes=6<<30,evidence_bytes=64<<20,cpus=[0,1],siblings=[64,65],maximum_seconds=1800,census=census,fit=result,
            census_donor=binding,strict_operator=C.ref(__file__)))
        props=['RuntimeMaxSec=1800','AllowedCPUs=0-1','CPUAffinity=0-1','MemoryMax=6G','MemorySwapMax=0','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','Restart=no','KillMode=control-group','TasksMax=128','LimitFSIZE=8M','UMask=0077',f'StandardOutput=file:{stdout}']
        subprocess.run(['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in props],'--',pieces['collector']['path'],compare,plan['sha256']],check=True)
        owner=ops['props'](UNIT,'Id,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,ControlGroup')
        assert owner['Id']==UNIT and re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and int(owner['MainPID'])>0
        print(json.dumps(ops['publish'](launchpath,dict(owner=owner,plan=plan,boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''),publication_authorized=False))))
if __name__=='__main__':main()
