"""Extend the accepted complete roster and sole cadence for the post-guard epoch 143 retry."""
from hashlib import sha256
import json
from pathlib import Path
import re

import third143_guard as g
from third143_retry_operator import once
from third143_guard import need
from following_prepare import read
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent
CHECKPOINT = 'checkpoint169_73265924_interface'
ACCOUNT_SHA = '84daf6b85c3eb0823ad69798f52f89cbe8ca99edf5a3d3f2f62dad5e34bc151f'


def encoded(doc):
    return (json.dumps(doc,indent=2,sort_keys=True)+'\n').encode()


def price(files, old, new, prior, scope, revision):
    out = {k:(v.replace(bytes(old),bytes(new)) if k.endswith('.py') else v, mode)
           for k,(v,mode) in files.items()}
    body, mode = out['third143_account.py']
    need(sha256(body).hexdigest() == ACCOUNT_SHA and mode == 0o444, 'unrecognized 143 price provider')
    text = body.decode()
    start, stop = text.index('def native():'), text.index('def live(owner):')
    text = 'import runpy\n'+text[:start]+f'RETRY_SCOPE = {scope!r}\n\n'+(HERE/'third143_retry_account.py').read_text()+'\n'+text[stop:]
    out['third143_account.py'] = text.encode(),mode
    out['third143_guard.py'] = (HERE/'third143_guard.py').read_bytes(),mode
    code = once(out['capacity.py'][0].decode(),"'third143_account.py','finalizing172.py'","'third143_account.py','third143_guard.py','finalizing172.py'")
    out['capacity.py'] = code.encode(),mode
    ledger = json.loads(out['SOURCE.json'][0])
    need(ledger['third143_contract_sha256'] == g.CONTRACT['sha256'] and ledger[CHECKPOINT]
         and ledger['fifth162_interface'] and ledger['adjacent_hourly170_interface']
         and ledger['post_assembly_167_ram_return'] and 'third143_guard_retry' not in ledger,
         'prior whole roster lacks a registered peer')
    ledger.update(revision=revision, prior_shared_price=prior, third143_guard_retry=scope)
    out['SOURCE.json'] = encoded(ledger),mode
    return out


def transition(number, owner, current, ready, scope):
    return f'''"""Register the epoch 143 guard retry while retaining the original terminal and shared writer clock."""
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
import transition_v{number} as prior
import third143_guard as telemetry
assembly = prior.assembly
native_assignments = prior.native_assignments
V{number}_OWNER = {owner!r}
V{number}_PACKAGE = {current!r}
V{number}_SHA = V{number}_OWNER["sha256"]
V{number}_SEAL = V{number}_PACKAGE["sha256"]
SCOPE = {scope!r}

def ready(api, head, seal):
    previous = checked(V{number}_OWNER)
    inherited = checked(previous["ready"])
    need(previous["ready"]["sha256"] == {ready!r} and inherited["package"] == V{number}_PACKAGE
         and inherited["{CHECKPOINT}"] and inherited["fifth162_interface"] and inherited["adjacent_hourly170_interface"]
         and inherited["third_hourly143_contract"] == telemetry.CONTRACT and inherited["publication168"]
         and head == bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p:p.stat().st_mtime_ns)),
         "wrong preceding writer, shared registrations or fleet")
    scope = telemetry.scope_data(telemetry.immutable, SCOPE)
    fleet = checked(head)
    active, closed = native_assignments(fleet)
    need(closed.get(telemetry.UNIT) == telemetry.OLD_IID and telemetry.UNIT not in active
         and not (telemetry.RETRY/"HELD_OWNER.json").exists(), "retry predecessor is not the closed 143 assignment")
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample = clock(api,fleet,api["sealed"](config),timer,config)
    old, current = Path(V{number}_PACKAGE["path"]).parent, api["CURRENT"].parent
    copies = {{key:bound(current/Path(pin["path"]).name) for key,pin in inherited.items() if key != "package"
               and isinstance(pin,dict) and "path" in pin and Path(pin["path"]).parent == old}}
    return inherited | copies | dict(old_owner=V{number}_OWNER, package=seal, fleet=head, config=config, timer=timer,
        completed_sample=sample, protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), third143_guard_retry=SCOPE,
        third143_retry_operator=scope["operator"],third143_native_guard_reader=bound(current/"third143_guard.py"))

def validate(api, proposed, seal):
    fresh = ready(api,proposed["fleet"],seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh,completed_sample=None) == proposed,"clock or roster crossed epoch 143 handoff")
'''


def writer(files, old, new, number, owner, active, ready, scope, revision):
    need(ready[CHECKPOINT] and ready['fifth162_interface'] and ready['third_hourly143_contract'] == g.CONTRACT,
         'incomplete writer sibling registrations')
    def src(name):
        return files[name][0].decode()
    cycle = lift(src('status_cycle.py'),number,number+1)
    cycle = once(cycle,'modules.append(third_hourly143)','modules.extend([third_hourly143, third_hourly143.telemetry])')
    telemetry = (HERE/'third143_guard.py').read_text()
    third = once(src('third_hourly143.py'),'from evidence import checked, need','from evidence import bound, checked, need')
    third = once(third,'def census(context, parent):','def original_census(context, parent):')
    third = once(third,'state, PROFILE)','state, current_profile())')
    third += '\nRETRY_SCOPE = '+repr(scope)+'\n'+(HERE/'third143_retry_cadence.py').read_text()
    hourly = once(src('hourly_population.py'),'rows.append((third.PROFILE, third.census(context, current)))',
                  'rows.append((third.current_profile(), third.census(context, current)))')
    first = once(src('first_hourly143.py'),'exe.samefile(profile.base / f"tools-v1/hold-{profile.epoch}")',
                 'exe.samefile(getattr(profile,"gate",profile.base / f"tools-v1/hold-{profile.epoch}"))')
    first = once(first,'plan["receipt_directory"] == str(profile.base / "guard-receipts")',
                 'plan["receipt_directory"] == str(getattr(profile,"guard_directory",profile.base / "guard-receipts"))')
    anchor = '    paths = sorted((profile.base / "guard-receipts").glob("sample-*.json"),'
    first = once(first,anchor,'''    if hasattr(profile,"guard_directory"):
        import time
        import third143_guard
        ref, sample = third143_guard.latest(actor, plan)
        need(0 <= time.time()-sample['recorded_unix_seconds'] <= 120, "stale 143 retry guard")
        return ref, sample
'''+anchor)
    previous = read(read(ready['old_owner'])['ready'])['package']
    cut = re.sub(r'(cutover|[vV])('+str(number-1)+'|'+str(number)+')',
                 lambda m:m[1]+str(int(m[2])+1),src(f'cutover{number}.py'))
    for var, directory in [('OLD',old),('NEW',new)]:
        cut, count = re.subn('^'+var+r' = BASE / [^\n]+',var+' = BASE / '+repr(directory.name),cut,flags=re.M)
        need(count == 1, 'unrecognized cutover package '+var)
    cut = once(cut, previous['sha256'], ready['package']['sha256'])
    cut = once(cut, ready['old_owner']['sha256'], owner['sha256'])
    changed = {'third143_guard.py':telemetry, 'third_hourly143.py':third, 'hourly_population.py':hourly,
               'first_hourly143.py':first, 'status_cycle.py':cycle, f'cutover{number+1}.py':cut,
               f'transition_v{number+1}.py':transition(number,owner,ready['package'],active['ready']['sha256'],scope)}
    for name in ('full170_status.py','cold170_status.py','joint168_status.py'):
        needle = repr(old.name)+')'
        need(needle in src(name),'unrecognized writer allowlist '+name)
        changed[name] = src(name).replace(needle,repr(old.name)+', '+repr(new.name)+')')
    out = dict(files)
    out.update({name:(v.encode(),files.get(name,(None,0o444))[1]) for name,v in changed.items()})
    out['SOURCE.json'] = encoded(dict(source_commit=revision,preceding_writer=owner,preceding_package=ready['package'],
                                      third143_guard_retry=scope,changed=sorted(changed))),0o444
    return out
