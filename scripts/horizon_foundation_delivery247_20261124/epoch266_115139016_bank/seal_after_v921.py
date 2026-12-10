"""Root-only metadata hook after the actual v921 report; never run a census or Bank."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

V=Path('/var/lib/jetstreamer')
BINDER=V/'horizon266-115139016-following-handoff-dec10-v1'
BANK=V/'horizon266-115139016-frozen-bank-dec10-v1'
D=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v921')
MIN_CUT=datetime(2026,12,10,20,37,58,tzinfo=timezone.utc)
EXPECTED={'229','230','253','256','264','266'}

def require(value,message):
    if not value:raise ValueError(message)

def reference(path):
    p=Path(path);return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def bound(ref):
    p=Path(ref['path']);s=p.lstat()
    require(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o022,'trusted metadata')
    b=p.read_bytes();after=p.lstat()
    require(hashlib.sha256(b).hexdigest()==ref['sha256'] and (s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_ctime_ns),'metadata changed')
    return json.loads(b)

def check_time(observer,now):
    sample=datetime.fromisoformat(observer['recorded_at_utc'].replace('Z','+00:00'))
    require(sample>=MIN_CUT and 0<=(now-sample).total_seconds()<750,'fresh accepted v921 cut required')
    return sample

def check_report(accepted,observer,fleet,config,audit,board,statuses,release,now):
    sample=check_time(observer,now)
    require(accepted['controls']['native']==release['build'],'accepted observation must use this qualified native')
    require(fleet['observer_sha256']==accepted['observer']['sha256'],'observer/fleet pair')
    require((fleet['inventory']['first_epoch'],fleet['inventory']['last_epoch'],fleet['inventory']['requested_epochs'],fleet['inventory']['anomalies'])==(201,300,100,0),'full Foundation inventory')
    require(audit['accepted_fleet']==accepted['fleet'] and not audit['inactive_or_unresolved'],'complete report')
    require(set(audit['refreshed'])==EXPECTED and set(statuses)==EXPECTED,'six exact status refreshes')
    require(board['accepted_fleet']==accepted['fleet'] and board['revision']==config['previous_board_revision']+1,'paired board completion')
    for epoch,proof in statuses.items():
        result=audit['refreshed'][epoch]
        require(result['outcome']=='refreshed' and result['sidecar_race_detected'] is False,'status refresh failed')
        require(proof['key']==f'epoch-{epoch}.epoch-status.json' and proof['authenticated_exact_byte_readback'] is True and proof['sidecar_race_detected'] is False and proof['publication_authorized'] is False,'authenticated status proof')
    return sample

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--operator',type=Path,required=True)
    p.add_argument('--revision',required=True)
    p.add_argument('--native-release',nargs=2,required=True,metavar=('PATH','SHA256'))
    p.add_argument('--binder-drain-sha256',required=True)
    p.add_argument('--completion-sha256',required=True)
    p.add_argument('--report-complete',nargs=2,required=True,metavar=('PATH','SHA256'))
    a=p.parse_args();require(__debug__ and os.geteuid()==0,'root metadata controller')
    require(a.operator.is_absolute() and a.operator.name=='prepare.py','exact Bank preparer path')
    prep=runpy.run_path(str(a.operator))
    release_ref=dict(path=a.native_release[0],sha256=a.native_release[1]);release=prep['native_qualification'](release_ref)
    completion=dict(path=str(D/'completion.json'),sha256=a.completion_sha256);accepted=bound(completion)
    observer=bound(accepted['observer']);fleet=bound(accepted['fleet']);config=bound(accepted['configuration'])
    report_ref=dict(path=a.report_complete[0],sha256=a.report_complete[1]);audit=bound(report_ref);board=bound(audit['dashboard'])
    statuses={e:bound(row['completion']) for e,row in audit['refreshed'].items()}
    sample=check_report(accepted,observer,fleet,config,audit,board,statuses,release,datetime.now(timezone.utc))
    require(Path(report_ref['path'])==V/'horizon-foundation-r2-periodic-status-v1'/(sample.strftime('%Y%m%dT%H%M%SZ')+'-v921')/'completion.json','v921 publication path')
    for proof in statuses.values():bound(proof['readback']);bound(proof['intent'])
    inventory=bound(board['inventory']);require((inventory['first_epoch'],inventory['last_epoch'],inventory['requested_epochs'],inventory['anomalies'])==(201,300,100,0),'board inventory')
    require(set(bound(audit['observed_status_inventory'])['found'])==EXPECTED,'status inventory')
    drain_ref=dict(path=str(BINDER/'verified-drain.json'),sha256=a.binder_drain_sha256);drain=bound(drain_ref)
    require(drain['producer_drained'] is True and drain['replay_admitted'] is False and drain['publication_authorized'] is False and re.fullmatch('[0-9a-f]{32}',drain['invocation_id']),'actual binder drain')
    require(re.fullmatch(r's=[0-9a-f]{32};.+',drain['pid1_success']) and drain['launch']['path']==str(BINDER/'launch.json'),'exact successful binder event')
    require(drain['prerequisites']==reference(BINDER/'bank-prerequisites.json'),'genuine Rust prerequisites')
    launch=bound(drain['launch']);admission=bound(launch['admission'])
    require(launch['owner']['InvocationID']==drain['invocation_id'] and admission['native_release']==release_ref and admission['unit']=='foundation-266-115139016-following-handoff-v1.service','same accepted binder invocation/native')
    prerequisite=bound(drain['prerequisites'])
    require(prerequisite['cold_bank_witness_required'] is True and prerequisite['cold_bank_witness_verified'] is False and prerequisite['namespace_verified'] is False,'Bank witness remains required')
    # install() rechecks published source, genuine closure, exact custody, both native selectors,
    # and uses the Rust no-replace deployment sealer. This operation is metadata only.
    prep['install'](a.revision,drain['prerequisites'],release_ref)
    scope=prep['deployment_scope'](completion)
    check_time(observer,datetime.now(timezone.utc))
    out=BANK/'scope.json'
    result=prep['write_bound'](out,(json.dumps(scope,indent=2,sort_keys=True)+'\n').encode(),0o440)
    st=out.lstat();require((st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(0,1000,0o440),'unprivileged Bank worker scope custody')
    subprocess.run(['sudo','-n','-u','#1000','/usr/bin/python3','-IB','-c','import json;json.load(open('+repr(str(out))+'))'],check=True)
    actor=runpy.run_path(str(BANK/'probe.py'))
    import inspect
    cmd=['sudo','-n','/usr/bin/python3','-IB',str(BANK/'probe.py'),'run',str(out),result['sha256']]
    inspect.signature(actor['run']).bind(str(out),result['sha256'])
    ready=dict(schema='foundation-266-v921-bank-scope-ready-v1',scope=result,accepted_observation=completion,report_complete=report_ref,binder_drain=drain_ref,native_release=release_ref,command=cmd,bank_started=False,census_started=False,publication_authorized=False)
    receipt=prep['write_bound'](BANK/'v921-scope-handoff.json',(json.dumps(ready,indent=2,sort_keys=True)+'\n').encode(),0o440)
    print(json.dumps(dict(handoff=receipt,command=cmd)),flush=True)

if __name__=='__main__':main()
