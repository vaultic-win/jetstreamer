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

V=Path('/var/lib/jetstreamer')
STATE=V/'horizon229-98994104-retained-disk-v1'
VERIFY=V/'horizon229-98994104-retained-private-verification-v1'
SOURCE=V/'horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json'
UNIT='foundation-229-98994104-retained-strict-prefix-v1.service'
FITTER=V/'horizon229-98994104-worker-build-dec12-v1/controls/fit.py'
PROFILE_SHA='6a0976c6cff87ee6c57aea0f93933ef6054019fa911857dc8da74f27d73725fb'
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
    release=read(r);section=release['retained229_98994104']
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
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('op',choices=['launch','collect'])
    parser.add_argument('digest')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    os.umask(0o077)
    pieces,release=preconditions(args.digest)
    launchpath=STATE/'strict-launch.json'
    ops=runpy.run_path(str(STATE/'launch.py'))['common']()
    stdout=STATE/'strict-output.json'
    compare='compare-retained229-98994104-strict-prefix'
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
        assert (result['positions'],result['blocks'],result['skips'])==(7741,7200,541) and result['strict_overlap_accepted'] and not result['publication_authorized']
        print(json.dumps(ops['publish'](STATE/'strict-overlap-verified-drain.json',dict(launch=ref(launchpath),result=result,output=ref(stdout),pid1_success_cursor=success,strict_overlap_verified=True,publication_authorized=False))))
        return
    native=release['roster'];assert ref(native['path'])==native
    assert ref(FITTER)['sha256']=='f95673d2762a6e4e9c3f42dc447b686578739a60183a92599b84638c88ede420'
    fit=runpy.run_path(str(FITTER))['live']
    census=json.loads(ops['run'](native['path'],str(V/('horizon262-foundation-roster-229-strict-'+str(time.time_ns()))),'--active-census-ready-226',timeout=70))
    basis=read(census)
    with (V/'horizon-seven-publication-controller-v222/cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert preconditions(args.digest)==(pieces,release)
        assert not stdout.exists() and not launchpath.exists() and not (STATE/'strict-overlap-plan.json').exists()
        ops['drained'](UNIT)
        result=fit(basis,STATE,{20,21},6<<30,64<<20)
        plan=ops['publish'](STATE/'strict-overlap-plan.json',dict(**pieces,schema='foundation-229-98994104-strict-prefix-plan-v1',
            epoch=229,strict_overlap_required=True,history_exception_allowed=False,publication_authorized=False,
            memory_bytes=6<<30,evidence_bytes=64<<20,cpus=[20,21],siblings=[84,85],maximum_seconds=1800,census=census,fit=result))
        props=['RuntimeMaxSec=1800','AllowedCPUs=20-21','CPUAffinity=20-21','MemoryMax=6G','MemorySwapMax=0','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','Restart=no','KillMode=control-group','TasksMax=128','LimitFSIZE=8M','UMask=0077',f'StandardOutput=file:{stdout}']
        subprocess.run(['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*['--property='+v for v in props],'--',pieces['collector']['path'],compare,plan['sha256']],check=True)
        owner=ops['props'](UNIT,'Id,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,ControlGroup')
        assert owner['Id']==UNIT and re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and int(owner['MainPID'])>0
        print(json.dumps(ops['publish'](launchpath,dict(owner=owner,plan=plan,boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''),publication_authorized=False))))
if __name__=='__main__':main()
