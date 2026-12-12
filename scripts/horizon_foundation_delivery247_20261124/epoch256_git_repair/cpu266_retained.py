"""Bind original verifier evidence alongside corrected producer controls in inert report templates."""
import ast
import runpy
from pathlib import Path

source=runpy.run_path(str(Path(__file__).with_name('cpu266.py')))
once=source['once']
sha=source['sha']
CLAIM256=source['CLAIM256']
NATIVE='445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5'

RETAINED="""
CPU_ORIGINAL=pin(CPU_STATE/'qualified-controls-handoff.json','de69fe9cf280224e7e6fbed5eda6d3364c4a4ae342397fb03f922a22a9e41b97')


def cpu_verifier(bound):
    handoff=bound(CPU_ORIGINAL)
    assert handoff['producer_admitted'] is handoff['publication_authorized'] is False
    scope=bound(handoff['scope']);installation=bound(handoff['installation']);release=bound(handoff['release'])
    assert handoff['scope']==pin(CPU_VERIFY/'dispatch-scope.json','e9fbd491a8305c0d30216247ba311be4dd82e6a3224200769b9fbc0accf2da93')
    assert handoff['installation']==pin(CPU_VERIFY/'installation.json','ef3285e9036fff102131c552dffa55d72b17af4476e191edc480b7db39063bd3')
    assert installation['scope']==handoff['scope'] and installation['actor']==scope['actor']
    assert installation['publication_authorized'] is release['publication_authorized'] is scope['publication_authorized'] is False
    assert installation['admission_issued'] is release['admission_issued'] is False
    assert scope['roster_release']==handoff['release'] and handoff['release']['sha256']=='ae417da620f2042eaa5c354bac3e4a346f7c14d2ca955b791b0bfeee75a8e39f'
    assert scope['verification_roster']==CPU_OLD['native']!=CPU_PAIR['native']
    assert scope['producer']=='horizon-qualify-266-115161723-retained-disk-v1.service'
    assert scope['handback_unit']=='foundation-266-115161723-retained-verification-dispatch-v1.service'
    assert scope['collection_unit']=='foundation-266-115161723-retained-verification-collect-v1.service'
    collector=handoff['native_builds']['collector']
    assert collector['sha256']=='c565ee147b2bcf0bb4adadd980930015dba517a5a44a942fa7ea70fdee7155a0'
    assert handoff['native_builds']==release['native_builds']==dict(roster=CPU_OLD['native'],fleet=CPU_OLD['fleet'],collector=collector)
    route=release['retained266_115161723']
    assert route['profile']==CPU_PROFILE==scope['guarded_replay_profile'] and route['preflight']==CPU_PREFLIGHT
    assert route['collector']==bound(collector)['artifact']
    return [CPU_ORIGINAL,handoff['release'],handoff['scope'],handoff['installation'],collector]


def cpu_guarded_startup(c,a,w,bound,ref):
    assert w['artifact']==bound(bound(CPU_ORIGINAL)['native_builds']['collector'])['artifact']
    assert w['private_verification_installed']==bound(CPU_ORIGINAL)['scope']
    assert c['guard_release_fit']==ref(CPU_STATE/'guard-release-fit.json')
    fit=bound(c['guard_release_fit'])
    assert fit['invocation_id']==c['invocation_id'] and fit['publication_authorized'] is False
    assert fit['roster']==a['roster'] and fit['guard_plan']==c['guard_plan']
    assert (a['first_slot'],a['last_slot'])==(115133734,115161723)
    assert a['fit']['margins'] and min(a['fit']['margins'].values())>=0
    assert fit['startup_release']==ref(CPU_STATE/'startup-release.json')
    release=bound(fit['startup_release'])
    assert release['worker_execution_proof']==ref(CPU_STATE/'worker-execution-proof.json')
    proof=bound(release['worker_execution_proof'])
    assert proof['producer_invocation']==c['invocation_id'] and proof['child_reaped'] and proof['returncode']==0
    assert proof['initialize_request_sent'] is False
    assert release['verified_remount']==ref(CPU_STATE/'startup-remount-attested.json')
    assert release['verified_ready']==ref(CPU_STATE/'startup-ready-attested.json')
    guard=bound(c['active_guard'])
    assert guard['producer_invocation_id']==c['invocation_id'] and guard['producer']['pid']==c['main_pid']
    assert guard['guard_sha256']==bound(CPU_PROFILE)['guard']['sha256']
    assert guard['plan_sha256']==c['guard_plan']['sha256'] and guard['producer_stop_enabled']
    assert guard['trip_reason'] is None and len(guard['workers'])==1
    return [fit['startup_release'],release['worker_execution_proof'],release['verified_remount'],release['verified_ready']]
"""


def bundle(native_sha,fleet_sha,registration_sha=None,name='report256-v1006-v1.py'):
    assert native_sha==NATIVE
    t=source['bundle'](native_sha,fleet_sha,registration_sha,name)
    s=t['helper'];before=sha(s)
    s=once(s,'    items=cpu_pair(bound,ref)','    items=cpu_pair(bound,ref)+cpu_verifier(bound)')
    s=once(s,'    return items+[CPU_PROFILE,CPU_PREFLIGHT,CPU_REG,wr,',
           '    return items+cpu_guarded_startup(c,a,w,bound,ref)+[CPU_PROFILE,CPU_PREFLIGHT,CPU_REG,wr,')
    t['helper']=s+RETAINED
    for role in ('root','config','publisher','accept'):
        t[role]=once(t[role],before,sha(t['helper']))
    for s in t.values():ast.parse(s)
    return t
