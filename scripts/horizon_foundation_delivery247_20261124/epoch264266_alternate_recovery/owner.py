"""Collect an explicit successful new collector invocation. No launch or retry."""
from pathlib import Path
import argparse,json,os,re,runpy
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'collector.py'));B=C['policy']()
IO_SHA='471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61'


def validate(result,launch,exited,admission,permit,event,report):
    old=B['original_invocation'];unit=B['unit'];iid=result['invocation_id']
    assert re.fullmatch('[0-9a-f]{32}',iid) and iid!=old and int(iid,16)
    assert result['schema']=='foundation-264-alternate-recovered-capture-v2' and result['unit']==unit
    assert result['release_sha256']==C['release']() and result['actor_sha256']==C['sha']((HERE/'collector.py').read_bytes())
    assert result['failed_capture']==B['references']['failed-drain.json'] and result['retrieval']==B['references']['retrieval.json']
    assert result['old_exit_code']==1 and result['old_capture_success'] is False and result['original_invocation']==old
    assert result['old_bytes_unchanged'] is result['reconstructed_bytes_equal'] is True
    assert result['rpc_requests']==result['payload_bytes_read']==0
    assert all(result[k] is False for k in ('source_qualified','replay_admitted','publication_authorized','correction_authorized'))
    assert launch['owner']['Id']==unit and launch['owner']['InvocationID']==iid
    assert result['admission']==launch['admission']==exited['admission']
    assert exited['exit']==0 and exited['report']==report and json.loads(exited['stdout'])==report
    assert admission['schema']=='foundation-264-alternate-collector-admission-v2'
    assert admission['unit']==unit and admission['release_sha256']==C['release']() and admission['properties']==C['properties']()
    assert admission['failed_capture']==result['failed_capture'] and admission['retrieval']==result['retrieval']
    assert permit['schema']=='foundation-264-alternate-collector-permit-v2' and permit['unit']==unit and permit['invocation_id']==iid
    assert permit['admission_sha256']==result['admission']['sha256'] and str(permit['pid'])==launch['owner']['MainPID'] and permit['ticks']==launch['start_ticks']
    assert permit['issued']<=result['completed_at']<=permit['expires'] and permit['expires']+90<admission['cadence_deadline']
    assert event['_PID']=='1' and event['_UID']=='0' and event['_BOOT_ID']==B['boot'] and event['UNIT']==unit and event['INVOCATION_ID']==iid
    assert event['__CURSOR'].startswith('s=') and event['MESSAGE'].endswith('Deactivated successfully.')
    assert result['completed_at']<=int(event['__REALTIME_TIMESTAMP'])/1e6<=admission['cadence_deadline']


def saved_fit(admission,permit,I):
    fit_file=admission['fresh_fit'];r=I['read'](fit_file)
    assert r['schema']=='foundation-264-alternate-collector-fit-v2'
    P=runpy.run_path(str(HERE/'fit.py'))
    assert C['sha']((HERE/'fit.py').read_bytes())=='a712d5b607a2bf476440e4a9adea31aabe1b9c621e4fae5a7c6e04854376644c'
    assert C['sha']((HERE/'role229.py').read_bytes())=='d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60'
    report=P['report'](r['completion'],I['read']);census=I['read'](r['census'])
    assert report==r['evidence'] and admission['cadence_deadline']==report['deadline']
    assert r['created']<=permit['issued']
    for stamp in (r['created'],permit['issued']):P['fresh'](census,report,stamp)
    P['confirm'](I,census,report,r['fit'],saved=True)


def finish(launch_ref,exit_ref):
    assert os.getuid()==os.geteuid()==0 and HERE==Path(B['kit'])
    path=HERE/'operator_io.py';assert C['sha'](path.read_bytes())==IO_SHA
    I=runpy.run_path(str(path))
    owner=Path(B['collector_owner']).parent
    assert launch_ref['path']==str(owner/'launch.json') and exit_ref['path']==str(owner/'exit.json')
    launch=C['read'](launch_ref);exited=C['read'](exit_ref)
    assert exited['launch']==launch_ref
    report=C['reference'](HERE/'output/collection.json');result=C['read'](report)
    a=C['read'](result['admission']);permit=C['read'](result['permit'])
    assert result['admission']['path']==str(HERE/'admission.json') and result['permit']['path']==str(HERE/'launch.json')
    assert I['closed'](B['unit'])
    proof=I['success'](B['unit'],result['invocation_id'],B['boot'])
    validate(result,launch,exited,a,permit,proof,report)
    saved_fit(a,permit,I)
    original=C['inspect']()
    assert all(result[k]==v for k,v in original.items())
    ns=I['no_consumers'](HERE/'output',HERE/'private-tmpfs',launch['private_namespace'])
    assert I['closed'](B['unit'])
    return C['put'](Path(B['collector_owner']),dict(schema='foundation-264-alternate-collector-exit-v2',batch='264',unit=B['unit'],
        invocation_id=result['invocation_id'],original_invocation=B['original_invocation'],report=report,launch=launch_ref,exit=exit_ref,
        failed_capture=result['failed_capture'],retrieval=result['retrieval'],summary=result['summary'],pid1_success=proof['__CURSOR'],pid1_event=proof,
        collector_pid_drained=True,cgroup_drained=True,namespace_drained=ns,original_capture_accepted=False,original_capture_exit_code=1,
        source_qualified=False,replay_admitted=False,publication_authorized=False))


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--launch-sha',required=True);a.add_argument('--exit-sha',required=True);x=a.parse_args()
    parent=Path(B['collector_owner']).parent
    print(json.dumps(finish(dict(path=str(parent/'launch.json'),sha256=x.launch_sha),dict(path=str(parent/'exit.json'),sha256=x.exit_sha)),sort_keys=True))
