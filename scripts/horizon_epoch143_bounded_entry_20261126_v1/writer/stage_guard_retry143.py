"""Prepare the third-143 retry, qualify complete successor packages, and issue exact tested members."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE),str(REPO/'scripts/horizon_epoch170_checkpoint_suffix'),
                str(REPO/'scripts/horizon_epoch162_split_scratch')]
import third143_guard as g
import third143_retry_operator as op
import third143_retry_packages as pkg
import fifth162_turnover as shared
from following_prepare import git, read, reference, save, seal
from stage_adjacent_hourly170 import frozen, persist_members
from derive143_bootstrap_retry import read_package

SOURCES = ('stage_guard_retry143.py','third143_guard.py','third143_retry_operator.py','third143_retry_cadence.py',
           'third143_retry_account.py','third143_retry_packages.py','qualify_guard_retry143.py')


def revision():
    rev = git(REPO,'rev-parse','HEAD').decode().strip()
    git(REPO,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for name in SOURCES:
        path = HERE/name
        g.need(git(REPO,'show',rev+':'+str(path.relative_to(REPO))) == path.read_bytes(), 'unpublished source '+name)
    return rev


def scope():
    pin = frozen(g.RETRY/'contract-v1/RETRY.json')
    data = g.scope_data(g.immutable,pin)
    g.need(data['terminal_evidence'] == op.exits(data['history'])
           and data['operator'] == frozen(g.RETRY/'operator-v1/deployment-seal-receipt.json'),
           'different predecessor terminal or staged operator')
    return pin


def prepare(rev):
    op.verify_drain()
    g.RETRY.mkdir(mode=0o700,exist_ok=True)
    fd = g.private_dir(g.RETRY); os.close(fd)
    h = g.archived(g.immutable)
    terminals = op.exits(h)
    refs = (op.LAUNCH,op.CAPTURE)
    g.need(all(frozen(Path(p['path'])) == p for p in refs),'unrecognized original operator')
    files = {'launch_third_hourly143.py':op.operator(Path(op.LAUNCH['path']).read_text()).encode(),
             'capture_third_hourly143.py':op.capture(Path(op.CAPTURE['path']).read_text()).encode(),
             'third143_guard.py':(HERE/'third143_guard.py').read_bytes()}
    if (g.RETRY/'contract-v1/RETRY.json').exists():
        pin = scope()
        members = {r['name']:r['sha256'] for r in read(g.immutable(pin)['operator'])['members']}
        g.need(all(members[k] == sha256(v).hexdigest() for k,v in files.items()),'different issued retry operator')
        return pin
    provenance = dict(revision=rev,operator=op.LAUNCH,capture=op.CAPTURE,
                      sources={k:reference(HERE/k)['sha256'] for k in ('third143_guard.py','third143_retry_operator.py')})
    files['SOURCE.json'] = pkg.encoded(provenance)
    stage = g.RETRY/'preparation'
    stage.mkdir(mode=0o700,exist_ok=True)
    members = persist_members(stage/'operator',{k:(v,0o444) for k,v in files.items()})
    operator = seal(g.RETRY/'operator-v1',members,stage/'OPERATOR_PLAN.json')
    data = dict(schema='horizon-143-third-guard-retry-v1',contract=g.CONTRACT,history=h,terminal_evidence=terminals,
                operator=operator,revision=rev,unit=g.UNIT,guard_timer=g.GUARD+'.timer',
                evidence_directory=str(g.RETRY),native_guard_directory=str(g.RECEIPTS),
                native_gate_plan=str(g.RETRY/'NATIVE_PLAN.json'),native_guard_plan=str(g.RETRY/'ACTUAL_GUARD_PLAN.json'),
                permit=str(g.RETRY/'barrier/allow'),held=str(g.RETRY/'HELD_OWNER.json'),
                first_progress=str(g.RETRY/'FIRST_PROTECTED_PROGRESS.json'),first_slot=61_794_628,last_slot=61_801_662,
                resource_credit_bytes=0,publication_authorized=False)
    members = persist_members(stage/'scope',{'RETRY.json':(pkg.encoded(data),0o444)})
    seal(g.RETRY/'contract-v1',members,stage/'CONTRACT_PLAN.json')
    return scope()


def current_pair(state):
    _, directory, _, _, _, _, ready = state
    ledger = g.immutable(frozen(directory/'SOURCE.json'))
    for name in (pkg.CHECKPOINT,'fifth162_interface','adjacent_hourly170_interface','successor169_interface'):
        g.need(ledger[name] == ready[name], 'different registered peer '+name)
    g.need(ready['third_hourly143_contract'] == g.CONTRACT and ledger['third143_contract_sha256'] == g.CONTRACT['sha256']
           and ledger['post_assembly_167_ram_return'] and ready['publication168'], 'changed roster allocation')


def stage(kind, state, pin, rev, root, expected=None):
    pv, old, price, wv, owner, active, ready = state
    current_pair(state)
    if kind == 'price':
        target = old.with_name(f'issued-price-v{pv+1}')
        files = pkg.price(read_package(old,price['sha256']),old,target,price,pin,rev)
    else:
        old = Path(ready['package']['path']).parent
        target = old.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
        files = pkg.writer(read_package(old,ready['package']['sha256']),old,target,wv,owner,active,ready,pin,rev)
    g.need('SHA256SUMS' not in files, 'unexpected inherited seal checksums')
    signature = {k:[sha256(v).hexdigest(),f'{mode:04o}'] for k,(v,mode) in files.items()}
    g.need(expected is None or signature == expected,'qualified '+kind+' members changed')
    staging = root/(target.name+'-'+rev[:16])
    members = persist_members(staging,files,old)
    result = seal(target,members,staging/'PLAN.json')
    g.need(shared.signature(result) == signature,'issued '+kind+' members differ')
    return result


def head():
    return reference(max(g.BASE.parent.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns))


def proposal(state, package, pin):
    _, _, _, wv, owner, _, ready = state
    path = Path(package['path']).parent
    fleet = head()
    data = json.loads(subprocess.check_output([sys.executable,'-IB',str(path/'status_cycle.py'),
                      f'--check-v{wv+1}-handoff',fleet['path'],fleet['sha256']],text=True,timeout=180))
    g.need(data['fleet'] == fleet == head() and data['package'] == package and data['old_owner'] == owner
           and data['third143_guard_retry'] == pin and data['third143_retry_operator'] == g.immutable(pin)['operator']
           and data['third143_native_guard_reader'] == frozen(path/'third143_guard.py')
           and data['terminal_private_invocations'][g.UNIT] == g.OLD_IID and g.UNIT not in data['protected_private_assignments']
           and all(data[n] == ready[n] for n in (pkg.CHECKPOINT,'fifth162_interface','adjacent_hourly170_interface')),
           'different pending writer or closed 143 attempt')
    return data


def approved(path, digest, pin, rev):
    ref = dict(path=str(path),sha256=digest)
    g.need(path.parent == g.RETRY and path.name.startswith('QUALIFIED_') and frozen(path) == ref,'foreign qualification')
    q = g.immutable(ref)
    g.need(q['revision'] == rev and q['scope'] == pin and q['archived_gate']['iid'] == g.OLD_IID
           and q['archived_gate']['phase'] == 'held' and all(q['negatives'].values())
           and q['normal_entries'] == ['third143_roster','whole_roster'] and q['source_transport_mode'] == '0600'
           and q['private_cutover']['exact_cli_exit'] == 0 and not q['production_started']
           and q['postguard']['actor'] == q['fixture_actor'] and q['fit_refusal_checked'], 'incomplete native qualification')
    return q


def issue(mode, state, pin, rev, q):
    pv, pdir, active_price, wv, owner, active, ready = state
    if ready.get('third143_guard_retry') == pin:
        g.need(shared.signature(ready['package']) == q['writer_members'] and shared.signature(active_price) == q['price_members']
               and ready['old_owner'] == q['writer_parent'], 'different active retry registration')
        return {'issue-price':active_price,'issue-writer':ready['package'],'ready':active['ready']}[mode]
    g.need(owner == q['writer_parent'] and ready['package'] == q['writer_parent_package'], 'writer changed since qualification')
    if mode == 'issue-price' and active_price == q['price_parent']:
        return stage('price',state,pin,rev,g.RETRY,q['price_members'])
    ledger = g.immutable(frozen(pdir/'SOURCE.json'))
    g.need(shared.signature(active_price) == q['price_members'] and ledger['prior_shared_price'] == q['price_parent']
           and ledger['revision'] == rev and ledger['third143_guard_retry'] == pin,'qualified successor price required')
    if mode == 'issue-price':
        return active_price
    if mode == 'issue-writer':
        return stage('writer',state,pin,rev,g.RETRY,q['writer_members'])
    target = Path(ready['package']['path']).parent.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
    package = frozen(target/'deployment-seal-receipt.json')
    g.need(shared.signature(package) == q['writer_members'],'qualified successor writer required')
    return save(g.RETRY/f'HANDOFF_V{wv+1}_{time.time_ns()}.json',proposal(state,package,pin))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=('prepare','qualify','issue-price','issue-writer','ready'))
    ap.add_argument('--parents',nargs=2,metavar=('PRICE_DIGEST','ACTIVE_WRITER_DIGEST'))
    ap.add_argument('--qualification',nargs=2,metavar=('PATH','SHA256'))
    args = ap.parse_args()
    g.need(os.geteuid() == 0 and __debug__,'validated root environment required')
    os.umask(0o077)
    rev = revision()
    if args.mode == 'prepare':
        print(json.dumps(prepare(rev)))
        return
    pin = scope()
    with shared.LOCK.open('rb') as lock:
        if args.mode != 'qualify':
            fcntl.flock(lock,fcntl.LOCK_EX)
        state = shared.current()
        if args.parents:
            g.need(args.parents == [state[2]['sha256'],state[4]['sha256']], 'registration changed')
        if args.mode == 'qualify':
            import qualify_guard_retry143 as fixture
            result = fixture.qualify(state,pin,rev)
        else:
            g.need(args.qualification is not None,'supply verified qualification')
            approved_receipt = approved(Path(args.qualification[0]),args.qualification[1],pin,rev)
            result = issue(args.mode,state,pin,rev,approved_receipt)
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
