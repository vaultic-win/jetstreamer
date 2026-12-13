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
import stat
import time

V=Path('/var/lib/jetstreamer')
STATE=V/'horizon229-99001853-retained-disk-v1'
VERIFY=V/'horizon229-99001853-retained-private-verification-v1'
SOURCE=V/'horizon229-99001853-retained-source-build-dec12-v1/output/source-candidate.json'
UNIT='foundation-229-99001853-retained-strict-prefix-v1.service'
FITTER=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
PROFILE_SHA='643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99'
def ref(path):
    path=Path(path)
    assert path.resolve(strict=True)==path and path.is_file()
    with path.open('rb') as f:return dict(path=str(path),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def read(r):
    assert ref(r['path'])==r
    return json.loads(Path(r['path']).read_bytes())
TOOLS=V/'horizon264-114156709-retained-disk-v1'
GATE_SHA='e80923465f08e7f87b9eaebcfd30ba158f2421517060e5a16b3e8093acb5184a'
PROJECTOR='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'


def immutable_ref(path):
    path=Path(path)
    pre=path.lstat()
    assert stat.S_ISREG(pre.st_mode) and pre.st_uid==0 and pre.st_nlink==1 and not pre.st_mode&0o222
    result=ref(path)
    assert path.lstat().st_ctime_ns==pre.st_ctime_ns
    return result


def checked(r):
    assert immutable_ref(r['path'])==r
    return read(r)


def controls(sha):
    script=TOOLS/'source_gate.py'
    assert immutable_ref(script)['sha256']==GATE_SHA
    gate=runpy.run_path(str(script))
    plan_ref=dict(path=str(TOOLS/'controls-plan.json'),sha256=sha)
    plan=gate['controls'](plan_ref,checked,immutable_ref)
    assert plan['projector']['sha256']==PROJECTOR and plan['projector']==immutable_ref(TOOLS/'account_controller.py')
    tip=gate['git']('rev-parse','origin/account-updates').decode().strip()
    gate['exact'](tip,{gate['P']+'peer229_strict.py':ref(Path(__file__).resolve())['sha256']})
    return plan_ref,plan


def preconditions(release_sha):
    assert re.fullmatch(r'[0-9a-f]{64}',release_sha)
    r=ref(STATE/f'dispatch-release-{release_sha}.json');assert r['sha256']==release_sha
    release=read(r);section=release['retained229_99001853']
    assert section['profile']==ref(STATE/'profile.json') and section['profile']['sha256']==PROFILE_SHA
    actor=section['collector'];assert ref(actor['path'])==actor
    profile=read(section['profile']);src=ref(SOURCE)
    assert src['sha256']=='2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94'
    prior=read(src)['closed_predecessor'];assert prior==profile['closed_predecessor']
    for key in ('terminal','completion','drain'):read(prior[key])
    reg,term,full,drain=(ref(p) for p in (STATE/'cadence-registration.json',STATE/'terminal.json',VERIFY/'completion.json',VERIFY/'verified-drain.json'))
    g,t,c,d=map(read,(reg,term,full,drain))
    assert t['unit']==g['unit']==profile['unit'] and t['launch']==reg and g['invocation_id']==t['invocation_id']==c['producer_invocation']
    assert t['state']=='checkpoint-verified' and t['guard_drained'] and t['producer_drained'] and t['failure'] is None
    assert c['full_poh_verified'] and (c['positions'],c['blocks'],c['skipped_slots'])==(23385,21800,1585)
    assert c['terminal']==term and d['completion']==full and d['guarded_producer_closed'] and d['pid1_success_cursor']
    assert re.fullmatch('[0-9a-f]{32}',c['verifier_invocation']) and d['verifier_invocation']==c['verifier_invocation']
    assert c['archive']==t['private_output']['archive'] and c['manifest']==t['private_output']['manifest']
    assert all(z['publication_authorized'] is False for z in (t,c,d,release))
    return dict(dispatch_release=r,collector=actor,source=src,registration=reg,terminal=term,completion=full,drain=drain),release
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('op',choices=['launch','collect'])
    parser.add_argument('digest')
    parser.add_argument('--plan-sha',required=True)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    os.umask(0o077)
    pieces,release=preconditions(args.digest)
    plan_ref,control=controls(args.plan_sha)
    assert release['retained229_99001853']['launcher']==immutable_ref(STATE/'launch.py')
    assert release['native_builds']['collector']=={'path': '/var/lib/jetstreamer/horizon229-99001853-controls-v1029-dec13-v1-collector/accepted-build.json', 'sha256': 'c8ccaa1fbeaff137bf8e6380838c3953405530399745c5933fc1c06a63ee54f8'}
    assert pieces['collector']==checked(release['native_builds']['collector'])['artifact']
    launchpath=STATE/'strict-launch.json'
    ops=runpy.run_path(str(STATE/'launch.py'))['common']()
    stdout=STATE/'strict-output.json'
    compare='compare-retained229-99001853-retained-strict-prefix'
    if args.op=='collect':
        launch=read(ref(launchpath));p=read(launch['plan'])
        assert all(p[k]==v for k,v in pieces.items())
        ops['drained'](UNIT)
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        assert launch['boot']==boot and launch['owner']['Id']==UNIT
        success=ops['clean_success'](UNIT,launch['owner']['InvocationID'],boot)
        assert 0<stdout.stat().st_size<=8<<20
        result=read(ref(stdout))
        assert result['plan']==launch['plan'] and result['successor']==pieces['terminal'] and result['successor_drain']==pieces['drain']
        assert (result['positions'],result['blocks'],result['skips'])==(15636,14500,1136) and result['strict_overlap_accepted'] and not result['publication_authorized']
        print(json.dumps(ops['publish'](STATE/'strict-overlap-verified-drain.json',dict(launch=ref(launchpath),result=result,output=ref(stdout),pid1_success_cursor=success,strict_overlap_verified=True,publication_authorized=False))))
        return
    native=control['roster'];assert immutable_ref(native['path'])==native
    assert ref(FITTER)['sha256']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    fit=runpy.run_path(str(FITTER))['live']
    fit.__globals__['KIT']=FITTER.parent
    project=runpy.run_path(str(TOOLS/'account_controller.py'))['projected']
    census=json.loads(ops['run'](native['path'],str(V/('horizon262-foundation-roster-229-strict-'+str(time.time_ns()))),'--active-census-ready-226',timeout=70))
    basis=read(census)
    with (V/'horizon-seven-publication-controller-v222/cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert preconditions(args.digest)==(pieces,release)
        assert not stdout.exists() and not launchpath.exists() and not (STATE/'strict-overlap-plan.json').exists()
        ops['drained'](UNIT)
        projected,controller=project(basis)
        result=fit(projected,STATE,{0,1},6<<30,64<<20)
        assert project(basis)==(projected,controller)
        assert 0<=time.time()-basis['recorded_unix_seconds']<90
        assert immutable_ref(plan_ref['path'])==plan_ref and immutable_ref(census['path'])==census
        assert projected['capacity']==basis['capacity'] and projected['periodic_guards']==basis['periodic_guards']
        result.update(registered_controller_227=controller,controls227=plan_ref,roster_release=control['native_release'])
        plan=ops['publish'](STATE/'strict-overlap-plan.json',dict(**pieces,schema='foundation-229-99001853-retained-strict-prefix-plan-v1',
            epoch=229,strict_overlap_required=True,history_exception_allowed=False,publication_authorized=False,
            memory_bytes=6<<30,evidence_bytes=64<<20,cpus=[0,1],siblings=[64,65],maximum_seconds=1800,census=census,fit=result))
        props=['RuntimeMaxSec=1800','AllowedCPUs=0-1','CPUAffinity=0-1','MemoryMax=6G','MemorySwapMax=0','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','Restart=no','KillMode=control-group','TasksMax=128','LimitFSIZE=8M','UMask=0077',f'StandardOutput=file:{stdout}']
        subprocess.run(['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in props],'--',pieces['collector']['path'],compare,plan['sha256']],check=True)
        owner=ops['props'](UNIT,'Id,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,ControlGroup')
        assert owner['Id']==UNIT and re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and int(owner['MainPID'])>0
        print(json.dumps(ops['publish'](launchpath,dict(owner=owner,plan=plan,boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''),publication_authorized=False))))
if __name__=='__main__':main()
