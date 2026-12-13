"""Authenticate the existing compiler closure without launching or rebuilding it."""
from pathlib import Path
import json,runpy,stat
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'runtime.py'))
E=H['E'];BUILD=E['BUILD'];read,ref=H['read'],H['ref']


def links(accepted,result,drain,exited,launch,admission,spec,plan_sha):
    E['accepted_build'](accepted,spec)
    assert accepted==dict(result,build=ref(BUILD/'output/build.json'),launch=ref(BUILD/'launch.json'),
        verified_drain=ref(BUILD/'verified-drain.json'),pid1_success=drain['pid1_success'],physically_drained=True)
    assert result['source']==ref(BUILD/'sources.json') and result['source_revision']==spec['revision']
    assert result['report']==spec['report'] and result['admission']==ref(BUILD/'admission.json')
    assert result['permit']==ref(BUILD/'launch.json') and result['compiler_acceptance'] is None
    assert launch['admission']==result['admission']==exited['admission']
    assert exited['launch']==accepted['launch']==drain['launch'] and exited['unit']==spec['unit']
    assert exited['exit']==0 and exited['stdout']==ref(BUILD/'stdout.log') and exited['stderr']==ref(BUILD/'stderr.log')
    assert drain['unit']==spec['unit'] and drain['exit']==ref(BUILD/'exit.json') and drain['build']==accepted['build']
    assert drain['invocation_id']==accepted['invocation_id']==launch['owner']['InvocationID']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert set(drain['namespace_drained'])=={'matching_mounts','consumers','namespace_pids','namespace_handles'}
    assert all(x==[] for x in drain['namespace_drained'].values())
    assert admission['deployment_plan_sha']==plan_sha and admission['seal']==ref(BUILD/'deployment-seal-receipt.json')
    assert admission['source']==result['source'] and admission['actor']==ref(BUILD/'actor.py')
    assert admission['compiler_acceptance'] is None and admission['report']==spec['report']
    assert admission['rpc']==E['CAPTURES'] and admission['mode']=='build' and admission['unit']==spec['unit']
    assert admission['ram_bytes']==1<<30 and admission['persistent_bytes']==128<<20 and admission['duration_seconds']==120
    assert admission['publication_authorized'] is admission['replay_admitted'] is admission['source_qualified'] is False
    assert admission['private_tmpfs_in_memory'] is True
    assert admission['created']<=launch['authorized']<=drain['finished']<=admission['evidence']['deadline']
    assert launch['start_ticks']>0 and launch['private_namespace']['inode']>0


def inspect(acceptance,*,physical=True):
    qualified=json.loads(H['member']('qualified-compiler.json').read_bytes())
    assert acceptance==qualified['acceptance'] and acceptance['path']==str(BUILD/'accepted-build.json')
    pins=json.loads(H['member']('compiler-members.json').read_bytes())
    before={}
    for n,sha in pins.items():
        path=BUILD/n;s=H['identity'](path)
        assert s[3:5]==[0,0] and stat.S_IMODE(s[5])==0o444 and ref(path)['sha256']==sha
        before[str(path)]=s
    # Only after every executable Python module has been independently matched.
    R=runpy.run_path(str(BUILD/'runtime.py'))
    A=runpy.run_path(str(BUILD/'actor.py'))
    Q=runpy.run_path(str(BUILD/'qualify.py'))
    I=Q['I'];P=Q['P']
    accepted=read(acceptance);result=read(accepted['build']);drain=read(accepted['verified_drain'])
    assert accepted['artifact']==qualified['artifact'] and accepted['verified_drain']==qualified['drain']
    assert accepted['invocation_id']==qualified['invocation_id'] and accepted['source_revision']==qualified['source_revision']
    assert accepted['source']==qualified['source'] and accepted['report']==qualified['report']
    for n,r in qualified['refs'].items():assert ref(BUILD/n)==r
    launch=read(accepted['launch']);admission=read(result['admission']);exited=read(drain['exit'])
    plan_sha=admission['deployment_plan_sha'];spec=R['sealed'](BUILD,plan_sha)
    assert spec['members']==pins
    links(accepted,result,drain,exited,launch,admission,spec,plan_sha)
    assert result==A['result_record'](spec,result['command_results'],A['inspect_output'](spec,result['command_results']),
        result['admission'],result['invocation_id'],result['permit'])
    assert admission['native_release']==P['RELEASE'] and admission['boot']==drain['boot']==P['BOOT']==H['BOOT']
    assert admission['properties']==Q['properties']() and launch['argv']==Q['command']('build',result['admission'])
    Q['manager']('build',launch['owner'])
    report=P['report'](spec['report'],I['read']);assert report==admission['evidence']
    census=I['read'](admission['census'])
    for t in (admission['created'],launch['authorized']):P['fresh'](census,report,t)
    P['confirm'](I,census,report,admission['fit'],saved=True)
    current_tip=R['publication'](spec)
    R['git'](Path(spec['tree']),'merge-base','--is-ancestor',admission['published'],current_tip)
    if physical:
        assert I['closed'](spec['unit'])
        proof=I['success'](spec['unit'],accepted['invocation_id'],H['BOOT'])
        assert proof['__CURSOR']==accepted['pid1_success'] and int(proof['__REALTIME_TIMESTAMP'])/1e6==drain['finished']
        assert I['no_consumers'](BUILD/'output',BUILD/'private-tmpfs',launch['private_namespace'])==drain['namespace_drained']
    E['check_assets']()
    H['unchanged'](before)
    paths=[BUILD/n for n in pins]+[BUILD/n for n in ('accepted-build.json','output/build.json','verified-drain.json','launch.json',
        'admission.json','exit.json','sources.json','deployment-seal-receipt.json','stdout.log','stderr.log')]
    paths+=[Path(x['path']) for x in accepted['depfiles'].values()]+[Path(accepted['artifact']['path'])]
    return dict(acceptance=acceptance,artifact=accepted['artifact'],build=accepted['build'],drain=accepted['verified_drain'],
        launch=accepted['launch'],admission=result['admission'],source=result['source'],source_revision=spec['revision'],
        source_sha256=E['SOURCE_SHA'],report=spec['report'],pid1_success=accepted['pid1_success'],
        invocation_id=accepted['invocation_id'],physically_drained=physical,
        identities=H['fingerprint'](paths),compiler_members=pins)
