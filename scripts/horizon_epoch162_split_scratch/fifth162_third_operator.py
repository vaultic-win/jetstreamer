"""Prepare the third private 162 gate and bind its source, predecessor incident and validated indexes."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth162_v2_incident as incident
import fifth162_retry_operator as prior
from fifth_interval import exact,need
from second_interval import bind,reference,seal

OLD,NEW=incident.ROOT,incident.CURRENT
PKG=NEW/'operator-54-v3'
UNIT=incident.UNIT.replace('v2.service','v3.service')
FIELD='current_private162_fifth_third'
KEY='fifth162_third'
INCIDENT=dict(path=str(NEW/'SECOND_ATTEMPT_PROVIDER_INCIDENT.json'),sha256='42d55ab8237c16a75ea27f597972ee0bbcf22241f632fab28d1cd64962bd1a53')
NATIVE='07c0485092ccbc3cf7377473f0bc2a771db5dc28'
GUARD_PROOF=dict(path=str(NEW/'static-proof-v1/NATIVE_GUARD_VALIDATED.json'),sha256='36d0c858da1536887c1558c7fa8ec720fa9168e6d9b0b63d7f5ea400982722fa')
INTERFACE_FILE=NEW/'INTERFACE_54.json'
OTHER=HERE.parent/'horizon_epoch169_hourly_retry'
OLD_FIELD=prior.FIELD


def move(s):
    return s.replace('162-fifth-replay-20261128-v2','162-fifth-replay-20261128-v3').replace('/run/horizon-162-fifth-replay-v2','/run/horizon-162-fifth-replay-v3').replace('operator-54-v1','operator-54-v3')


def names(s):
    return move(s).replace('fifth162_retry_',KEY+'_').replace(OLD_FIELD,FIELD)


def launcher(text):
    start=text.index('def check_169(');end=text.index('def price(',start)
    text=text[:start]+text[end:]
    anchor='    q = provider["quote"](phase=phase, held_invocation=held, profile=PROFILE, enrollment=ref)'
    text=exact(text,anchor,'''    def full_quote():
        return provider["quote"](phase=phase, held_invocation=held, profile=PROFILE, enrollment=ref)
    census=runpy.run_path(str(HERE/"fifth162_gate_census.py"))
    if phase=="postguard":
        q=census["held_quote"](l,full_quote,held,ref,spec)
    else:
        q=full_quote()''')
    text=exact(text,'    timer_iid = None','    timer_iid = None\n    hr = None\n    evidence = runpy.run_path(str(HERE/"held162_outcome.py"))')
    text=exact(text,'        held.update(first_guard=first)','        index_proof = evidence["held_indexes"](l,pid,bindings,l.UNIT,iid)\n        held.update(first_guard=first,held_indexes=index_proof)')
    text=exact(text,'            and post["fleet"] == q["fleet"]\n','')
    anchor='        post_ref = l.save('
    text=exact(text,anchor,'''        census=runpy.run_path(str(HERE/"fifth162_gate_census.py"))
        census["validate_turnover"](l,q,post)
'''+anchor)
    anchor='        grant = l.save('
    text=exact(text,anchor,'''        l.need(evidence["held_indexes"](l,pid,bindings,l.UNIT,iid)==index_proof,"held compact-index descriptors changed")
        census["current_release"](l,post)
'''+anchor)
    anchor='    finally:\n        # Only abort'
    text=exact(text,anchor,'''    except Exception as error:
        if hr and not os.path.lexists(l.DATA/"GRANT.json") and not os.path.lexists(l.ALLOW):
            import traceback
            observed=l.DATA/"POST_GUARD_OBSERVED.json"
            cause=l.DATA/"POST_GUARD_PROVIDER_ERROR.json"
            l.save(l.DATA/"HELD_ABORT.json",dict(held=hr,invocation=iid,account="fifth_162_third_accounting",
                   observed_postguard=l.pinned(observed)[1] if observed.exists() else None,
                   provider_exception=l.pinned(cause)[1] if cause.exists() else None,
                   error_type=type(error).__name__,error=str(error),stack=traceback.format_exc()),0o400)
        raise
'''+anchor)
    text=exact(text,'        if not released and not l.ALLOW.exists():','        if not released and not l.ALLOW.exists() and not os.path.lexists(l.DATA/"GRANT.json"):')
    anchor='                subprocess.run(["systemctl", "stop", l.UNIT], check=True)'
    return exact(text,anchor,anchor+'''
            if hr and os.path.lexists(l.DATA/"HELD_ABORT.json"):
                evidence["recover"](l,status,runpy.run_path(str(HERE/"close.py"))["close"],hr,lease,q["enrollment"])''')


def reader(text):
    text=exact(text,'for f in (source, PKG / "layout.py"):','for f in (source, PKG / "layout.py", PKG / "held162_outcome.py"):')
    a='    l.bound(l.scope()["previous"])'
    text=exact(text,a,a+'''
    second=l.bound(l.scope()["closed_retry"])
    prior_row=fleet.get("current_private162_fifth_retry")
    l.need(second["no_grant"] and second["invocation"]=="aa5f365c0bb74a629cbf371b174d1275" and second["no_worker"]
           and (not prior_row or prior_row["phase"]=="terminal" and prior_row["held_owner"]==second["held"]
                and prior_row["terminal"]==second["pid1"] and prior_row["producer_invocation_id"]==second["invocation"]),
           "unclosed second fifth gate")''')
    return exact(text,'        return dict(common, phase="terminal", terminal=native_end(l, held))','''        native=native_end(l,held)
        row=dict(common,phase="terminal",terminal=native)
        if not (l.DATA/"GRANT.json").exists():
            module=runpy.run_path(str(PKG/"held162_outcome.py"))
            row["unreleased_guard_closure"]=module["close"](l,SimpleNamespace(native_end=native_end),held_ref,pre["lease"],q["enrollment"],native)
        return row''')


def prepare(revision):
    repo=HERE.parents[1]
    git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
    subprocess.run([*git,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
    held=OTHER/'held169_outcome.py'
    for p in (Path(__file__),HERE/'fifth162_v2_incident.py',HERE/'fifth162_gate_census.py',held):
        need(subprocess.check_output([*git,'show',revision+':'+str(p.resolve().relative_to(repo))])==p.read_bytes(),'unpublished '+p.name)
    original=bind(incident.INTERFACE)
    info=bind(original['scope'])
    failure=bind(INCIDENT)
    need(failure==incident.incident() and failure['closure']==incident.CLOSURE and not failure['postguard_quote_returned'],'different original failed quote')
    closed=bind(incident.CLOSURE)
    prior.closure()
    native=bind(GUARD_PROOF)
    need(native['seal']==reference(NEW/'static-v1/deployment-seal-receipt.json') and bind(reference(NEW/'static-v1/SOURCE.json'))['source_commit']==NATIVE
         and [c['exit'] for c in native['cases']]==[0,1,1,1,1,1] and not native['production_started'],'different native guard')
    old=runpy.run_path(str(prior.PKG/'layout.py'))
    save=old['save']
    profile=json.loads(move(json.dumps(info['profile'])))
    for row,previous in zip(profile['readonly_projections'],old['sources'](),strict=True):
        if previous['source']==original['gate']['path']:
            row.update(source=native['hold']['path'],sha256=native['hold']['sha256'])
        elif previous['source']!=str(OLD/'barrier'):
            row['source']=previous['source']
    model=dict(info,schema='horizon-private-162-fifth-third-v1',source_commit=revision,profile=profile,native_source=NATIVE,
               closed_retry=incident.CLOSURE,retry_interface=incident.INTERFACE,retry_terminal=closed['terminal'],provider_incident=INCIDENT,
               first_hourly_gate=native['hold'],first_hourly_guard=native['guard'],guard_deployment=native['seal'],gate_deployment=native['seal'],
               native_guard_validation=GUARD_PROOF)
    sr=save(NEW/'SCOPE_54.json',model,0o400)
    branch=NEW/'operator-source-v3'
    branch.mkdir(mode=0o700,exist_ok=True)
    need(branch.resolve(strict=True)==branch and branch.stat().st_uid==0 and not branch.stat().st_mode&0o077,'untrusted staging')
    files={}
    for m in bind(original['provider'])['members']:
        name=m['name']
        if not name.endswith('.py'):continue
        path=prior.PKG/name
        need(reference(path)['sha256']==m['sha256'],'old operator changed')
        s=names(path.read_text())
        if name=='layout.py':
            s=exact(s,original['scope']['sha256'],sr['sha256'])
            s=exact(s,original['guard']['sha256'],native['guard']['sha256'])
            need('        seed_ledger_target(seed / "ledger", rel)' in s,'missing repaired seed')
        if name=='launch.py':s=launcher(s)
        if name=='status162.py':s=reader(s)
        files[name]=s.encode()
    files['held162_outcome.py']=held.read_text().replace('horizon-169-unreleased-gate-closure-v1','horizon-162-unreleased-gate-closure-v1').encode()
    files['fifth162_gate_census.py']=(HERE/'fifth162_gate_census.py').read_bytes()
    for n,body in files.items():compile(body,n,'exec');save(branch/n,body,0o444)
    save(branch/'ORIGIN.json',dict(revision=revision,scope=sr,incident=INCIDENT,closed=incident.CLOSURE,native=GUARD_PROOF,
                                  predecessor=incident.INTERFACE),0o444)
    pkg=seal({n:(branch/n,0o444) for n in (*files,'ORIGIN.json')},PKG,save,plan_root=NEW)
    new=runpy.run_path(str(PKG/'layout.py'))
    need(new['UNIT']==UNIT and new['RUN']!=old['RUN'] and new['IMAGE']!=old['IMAGE'] and new['scope']()==model
         and new['guard_plan']('1'*32,new['MIN_FLOOR'])==bind(reference(NEW/'static-proof-v1/exact.json'))
         and new['sources']()==profile['readonly_projections'] and new['profile'](36)==old['profile'](36)
         and '--unit='+UNIT in new['producer_argv'](36,model,new['sources']()),'different third gate')
    return save(INTERFACE_FILE,dict(original,unit=UNIT,field=FIELD,scope=sr,provider=pkg,reader=reference(PKG/'status162.py'),
                closed_retry=incident.CLOSURE,retry_terminal=closed['terminal'],retry_interface=incident.INTERFACE,provider_incident=INCIDENT,
                gate=native['hold'],guard=native['guard'],guard_validation=GUARD_PROOF),0o400)


if __name__=='__main__':
    print(json.dumps(prepare(sys.argv[1])))
