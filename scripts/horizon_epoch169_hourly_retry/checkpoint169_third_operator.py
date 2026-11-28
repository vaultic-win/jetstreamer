"""Prepare the third checkpoint attempt from the sealed seed, successful Bank and both failed owners."""
import json
import os
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_retry_operator as first
import checkpoint169_retry_registration as second
import closed169_gate as gate
from amend_closed169_gate import CLOSURE
from checkpoint169_registration import frozen, need, read
from checkpoint169_retry_price import change
from following_prepare import git
from second_interval import seal

OLD = first.NEW
NEW = OLD.with_name('epoch169-from-73265924-20261128-v3')
OP = NEW/'operator-48-v3'
INTERFACE_FILE = NEW/'INTERFACE_48_HELD.json'
SCOPE_REVISION = '0351a4ec322d12ec36528abaa3c83ad24974d759'
UNIT = gate.UNIT.replace('v2.service','v3.service')
KEY = first.original.KEY+'_third'
ACCOUNT = first.original.ACCOUNT+'_third'
FIELD = first.original.ROUTE.field+'_third'
ALIAS = '/run/horizon-169-from-73265924-v3'
NATIVE = '9496bdaa5834eb7ce99349e4bf4c95c1faf25fd3'
GUARD_PROOF = dict(path=str(NEW/'static-proof-v1/NATIVE_GUARD_VALIDATED.json'),
                   sha256='5be6cf4345966784a87e060530adb407315e1d918a90f7d97c58822a54b835ce')
SOURCE2 = dict(path=str(OLD/'MOUNTED_PRODUCER_ACCESS.json'),sha256='2c5a0bc050055638ccaa5e4931519b6c1d5fbc88ae6333122fd0620629baa452')


def move(text):
    return text.replace(OLD.name.removeprefix('epoch'), NEW.name.removeprefix('epoch')).replace(ALIAS.replace('-v3','-v2'),ALIAS)


def rename(text):
    return (move(text).replace(first.KEY,KEY).replace(first.KEY.upper(),KEY.upper())
            .replace(first.ACCOUNT,ACCOUNT).replace(first.FIELD,FIELD)
            .replace('checkpoint-73265924-retry-fleet-price-v1','checkpoint-73265924-third-fleet-price-v1')
            .replace('checkpoint-73265924-retry-enrollment-v1','checkpoint-73265924-third-enrollment-v1'))


def history():
    prior=second.Contract(second.INTERFACE['sha256'],first.CLOSED['sha256'])
    result=read(CLOSURE)
    adapter=runpy.run_path(prior.info['reader']['path'])
    l=adapter['api']()
    owner=read(gate.HELD)
    proof=gate.validate(read,gate.IID,gate.UNIT,gate.HELD,gate.LEASE,gate.ENROLL,adapter['native_end'](l,owner))
    need(all(result[k]==v for k,v in proof.items()) and read(SOURCE2)['case']['cases'][0]['projections']==3
         and prior.info['failed_terminal']==first.CLOSED and result['guards'] and result['no_grant'],
         'previous held gate, repaired seed or failed original changed')
    return prior


def extend_launch(text):
    anchor='    validate_quote(q, phase, held, ref)'
    text=change(text,anchor,'''    if phase == "postguard":
        l.save(l.DATA/"POST_GUARD_OBSERVED.json",q,0o400)
'''+anchor)
    text=change(text,'        l.save(l.DATA / "POST_GUARD_OBSERVED.json", post)\n','')
    text=change(text,'    timer_iid = None','    timer_iid = None\n    hr = None')
    anchor='        held.update(first_guard=first)'
    text=change(text,anchor,'''        evidence = runpy.run_path(str(HERE/"held169_outcome.py"))
        index_proof = evidence["held_indexes"](l,pid,bindings,l.UNIT,iid)
        held.update(first_guard=first,held_indexes=index_proof)''')
    anchor='        grant = l.save('
    text=change(text,anchor,'''        l.need(evidence["held_indexes"](l,pid,bindings,l.UNIT,iid)==index_proof, "held compact indexes changed before release")
'''+anchor)
    text=change(text,'    finally:\n        # Only abort',f'''    except Exception as error:
        if hr and not os.path.lexists(l.DATA/"GRANT.json") and not os.path.lexists(l.ALLOW):
            observed=l.DATA/"POST_GUARD_OBSERVED.json"
            l.save(l.DATA/"HELD_ABORT.json",dict(held=hr,invocation=iid,account={ACCOUNT+'_accounting'!r},
                   observed_postguard=l.pinned(observed)[1] if os.path.lexists(observed) else None,
                   error_type=type(error).__name__,error=str(error)))
        raise
    finally:
        # Only abort''')
    anchor='                subprocess.run(["systemctl", "stop", l.UNIT], check=True)'
    return change(text,anchor,anchor+'''
            if hr and os.path.lexists(l.DATA/"HELD_ABORT.json") and not os.path.lexists(l.DATA/"GRANT.json"):
                closure=runpy.run_path(str(HERE/"close.py"))["close"]
                evidence["recover"](l,status,closure,hr,lease,q["enrollment"])''')


def extend_reader(text):
    text=change(text,'for f in (source, PKG / "layout.py"):','for f in (source, PKG / "layout.py", PKG / "held169_outcome.py"):')
    anchor='    end = l.bound(model["previous"])'
    text=change(text,anchor,f'''    previous_gate = fleet.get({first.FIELD!r})
    saved = l.bound(model["closed_retry"])
    l.need(previous_gate and previous_gate["phase"]=="terminal" and saved["no_grant"] and saved["unit"]==previous_gate["unit"]["Id"]
           and previous_gate["producer_invocation_id"]==saved["invocation"] and previous_gate["held_owner"]==saved["held"]
           and previous_gate["terminal"]==saved["pid1"] and saved["terminal"]==model["retry_terminal"], "unclosed preceding held gate")
'''+anchor)
    before='        return dict(common, phase="terminal", terminal=native_end(l, held))'
    return change(text,before,'''        end=native_end(l,held)
        result=dict(common,phase="terminal",terminal=end)
        if not (l.DATA/"GRANT.json").exists():
            outcome=runpy.run_path(str(PKG/"held169_outcome.py"))
            active_status=SimpleNamespace(native_end=native_end)
            result["unreleased_guard_closure"]=outcome["close"](l,active_status,held_ref,pre["lease"],q["enrollment"],end)
        return result''')


def prepare(revision):
    need(os.geteuid()==0 and __debug__,'root and active validation required')
    repo=HERE.parents[1]
    git(repo,'merge-base','--is-ancestor',revision,'origin/account-updates')
    for p in (Path(__file__).resolve(), HERE/'held169_outcome.py', HERE/'closed169_gate.py',Path(second.__file__)):
        need(git(repo,'show',revision+':'+str(p.relative_to(repo)))==p.read_bytes(),'unpublished '+p.name)
    prior=history()
    info=prior.info
    old=read(info['scope'])
    api=runpy.run_path(str(first.OP/'layout.py'))
    save=api['save']
    native=read(GUARD_PROOF)
    need(native['seal']==frozen(NEW/'static-v1/deployment-seal-receipt.json')
         and read(frozen(NEW/'static-v1/SOURCE.json'))['source_commit']==NATIVE
         and [r['exit'] for r in native['cases']]==[0,1,1,1,1,1,1]
         and native['hold']==frozen(NEW/'static-v1/hold') and native['guard']==frozen(NEW/'static-v1/guard'),
         'third native scope changed')
    rows=api['sources']()
    profile=json.loads(move(json.dumps(old['profile'])))
    for row,prev in zip(profile['readonly_projections'],rows,strict=True):
        if prev['source']==info['gate']['path']:
            row.update(source=native['hold']['path'],identity=api['identity'](native['hold']['path']))
        elif prev['source']!=str(OLD/'barrier'):
            row['source']=prev['source']
    scope=dict(old, schema='horizon-private-169-checkpoint-73265924-third-v1', source_commit=SCOPE_REVISION,
               unit=UNIT,profile=profile,closed_retry=CLOSURE,retry_terminal=gate.TERMINAL,retry_interface=second.INTERFACE,
               mounted_seed=SOURCE2,first_hourly_gate=native['hold'],first_hourly_guard=native['guard'],native_source=NATIVE,
               guard_deployment=native['seal'],native_guard_validation=GUARD_PROOF)
    sr=save(NEW/'SCOPE_48.json',scope,0o400)
    stage=NEW/'operator-source-v3';stage.mkdir(mode=0o700,exist_ok=True)
    need(stage.resolve(strict=True)==stage and stage.stat().st_uid==0 and not stage.stat().st_mode&0o077,'untrusted stage')
    members={}
    for m in read(info['provider'])['members']:
        n=m['name']
        if not n.endswith('.py'):
            continue
        raw=(first.OP/n).read_text()
        need(frozen(first.OP/n)['sha256']==m['sha256'],'prior operator changed')
        code=move(raw)
        if n=='layout.py':
            code=change(code,info['scope']['sha256'],sr['sha256'])
            code=change(code,info['guard']['sha256'],native['guard']['sha256'])
            need('def seed_ledger_target' in code and '        seed_ledger_target(seed / "ledger", rel)' in code,'missing repaired image seed')
        if n=='launch.py':
            code=extend_launch(rename(raw))
        if n=='status169.py':
            code=extend_reader(rename(raw))
        code=code.replace('operator-48-v1',OP.name)
        if n=='layout.py':
            preview={}
            exec(compile(code,n,'exec'),preview)
            need(preview['UNIT']==UNIT and preview['PKG']==OP and preview['TIMER']==UNIT.replace('qualify','guard').replace('.service','.timer'),'foreign generated unit')
        compile(code,n,'exec')
        save(stage/n,code.encode())
        members[n]=(stage/n,0o444)
    n='held169_outcome.py';save(stage/n,(HERE/n).read_bytes());members[n]=(stage/n,0o444)
    save(stage/'ORIGIN.json',dict(scope=sr,revision=revision,native=GUARD_PROOF,prior=second.INTERFACE,
                                 failed=first.CLOSED,closed_retry=CLOSURE,proof_of_projection=SOURCE2))
    members['ORIGIN.json']=(stage/'ORIGIN.json',0o444)
    deployed=seal(members,OP,save,plan_root=NEW)
    l=runpy.run_path(str(OP/'layout.py'))
    need(l['UNIT']==UNIT and l['RUN']!=api['RUN'] and l['IMAGE']!=api['IMAGE'] and l['DATA']==NEW/'split-v1'
         and l['ALLOW']==NEW/'barrier/allow' and l['GUARDS']==NEW/'guard-receipts'
         and l['guard_plan']('1'*32,l['MIN_FLOOR'])==read(frozen(NEW/'static-proof-v1/exact.json'))
         and l['sources']()==profile['readonly_projections'] and l['profile'](44)==api['profile'](44)
         and '--unit='+UNIT in l['producer_argv'](44,scope,l['sources']()),'different mounted operator')
    return save(INTERFACE_FILE,dict(info,field=FIELD,unit=UNIT,scope=sr,provider=deployed,
                closed_retry=CLOSURE,retry_terminal=gate.TERMINAL,retry_interface=second.INTERFACE,
                held_outcome=frozen(OP/'held169_outcome.py'),mounted_seed=SOURCE2,reader=frozen(OP/'status169.py'),
                gate=native['hold'],guard=native['guard'],guard_validation=GUARD_PROOF),0o400)


if __name__=='__main__':
    print(json.dumps(prepare(sys.argv[1])),flush=True)
