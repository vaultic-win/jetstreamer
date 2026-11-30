"""Qualify and execute the existing 73,794,079 retry with the 73,293,577 peer."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import derive_retry73794079 as registration
from retry73794079_launcher import launch_api, read_receiver
from following_prepare import git, need, read, reference, save

PACKET = Path('/home/sol/.jetstreamer-private/epoch170-73794079-retry-20261129.gIuJbMkD')
RECEIVER = dict(path=str(registration.RECEIVER/'deployment-seal-receipt.json'),
                sha256='171651ec212b8e71de9cbcb2315321d6ffac7066d1597febda38324f338eab27')
SCOPE = dict(path=str(registration.CONTROL/'RETRY_WRITER_INTERFACE.json'),
             sha256='e6ae6403bb199191f79e19dead12d6a880d36c30881aecc770ad20d19e415a4a')
PARENTS = registration.SETTLED_PARENTS
PEER = 'horizon-qualify-169-from-73293577-20261129-v1.service'
IID = 'ab5081beed154caab3f733312250aacd'
ACCOUNT = 'checkpoint_169_73293577_accounting'
PEER_DIR = registration.ROOT/'epoch169-from-73293577-20261129-v1/split-v1'
HELD = dict(path=str(PEER_DIR/'HELD_OWNER.json'),
            sha256='5c1650fc782923bb22b45246de3a404912d821e466b13bd64c2c8bbb1dcdff7f')
GRANT = dict(path=str(PEER_DIR/'GRANT.json'),
             sha256='4cd4828beae2270126d1d5c611690b12e0030021ef6e126d88e1806fe9c8e3ab')
PRIVATE_SCRIPT = {
    'retry_plan.py':'e82439e7bbcb71c95d4a6b30239b2a569e01de429aa4061ae1b6f2ef6c4e5c40',
    'qualify_p75_v106.py':'fca627328224c8d1fa77d73cf550e5ba82de0cb0eae90987b237ba25133791ca',
    'control_retry170.py':'6174d5f8a0dab07f0d084dc96653d7691c2918002a2ef2ae89463eb99837b613',
}
OLD_BUNDLE = ('BUNDLE = dict(path=str(CONTROL/"ROOT_CANDIDATE_PACKAGES_P74_V105.json"),\n'
              '              sha256="153e868a8afe327a10c631b2411a50b96fd2d30044c97316aa59e05798363c0e")')


def script(name):
    path = PACKET/name
    data = path.read_bytes()
    need(sha256(data).hexdigest() == PRIVATE_SCRIPT[name], 'different qualified 170 script '+name)
    return data.decode()


def binding(parents):
    revision = git(HERE.parents[1], 'rev-parse', 'HEAD').decode().strip()
    actual = parents.price(1)/'deployment-seal-receipt.json'
    if actual.exists():
        need(reference(actual)['sha256'] == '83aff4f77ac0773dc2351c9030a7b05ffc5e87618e074128e4a4cbad6b637ec8',
             'this active registration has a different price seal')
        revision = 'aa831454c5c0b670fa6a855231f558f676ba0f41'
    return registration.CONTROL / f'CANDIDATE_RETRY_P{parents.price_version+1}_V{parents.writer_version+1}_{revision}.json'


def prepare(parents):
    repo = HERE.parents[1]
    revision = git(repo, 'rev-parse', 'HEAD').decode().strip()
    git(repo, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    need(git(repo, 'show', f'{revision}:{Path(__file__).resolve().relative_to(repo)}') == Path(__file__).read_bytes(),
         'controller source is unpublished')
    for name in PRIVATE_SCRIPT:
        script(name)
    need(read(SCOPE) == registration.interface_document(), 'retry namespace or sealed interface moved')
    incumbent = registration.read_package(parents.writer(),parents.writer_seal['sha256'])
    receiver = registration.read_package(registration.RECEIVER,RECEIVER['sha256'])
    expected = registration.templates(incumbent,SCOPE)
    need({name:(raw,0o444) for name,raw in expected.items()} == receiver, 'receiver differs from the qualified native interface')
    existing = binding(parents)
    if existing.exists():
        pin, bundle = receipt(existing)
        need(bundle['source_commit'] == revision and bundle['writer_parent'] == parents.owner
             and bundle['price_parent'] == parents.price_seal, 'existing bundle belongs to another registration')
        for part in bundle['plans'].values():
            read(part)
        return pin
    plans = {}
    for part in ('price','writer'):
        stage = registration.CONTROL/f'{part}-live169-{revision[:12]}-{time.time_ns()}'
        plans[part] = registration.derive(stage,part,RECEIVER['sha256'],parents)
    return save(existing,dict(source_commit=revision,writer_parent=parents.owner,price_parent=parents.price_seal,
        interface=SCOPE,receiver=RECEIVER,plans=plans,peer_held=HELD,peer_grant=GRANT,
        production_writer_issued=False,production_price_issued=False))


def receipt(path):
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and info.st_uid == 0 and not info.st_mode & 0o222, 'unsealed receipt '+str(path))
    pin = reference(path)
    return pin,read(pin)


def peer_state(plan):
    state = plan.native_state(PEER)
    actor,grant = read(HELD),read(GRANT)
    guard = read(actor['guard_plan'])
    need(actor['producer_unit'] == guard['unit'] == PEER and actor['producer_invocation_id'] == grant['iid']
         == guard['invocation_id'] == IID and grant['held'] == HELD,'changed 169 native owner or guard')
    if state['ActiveState'] == 'active':
        need(state['InvocationID'] == IID and int(state['MainPID']) > 1,'replaced 169 native owner')
        return dict(iid=IID,phase='running',pid=state['MainPID'],terminal=None)
    need(state['ActiveState'] in ('inactive','failed') and not state['ControlGroup'] and
         state['MainPID'] == state['ControlPID'] == '0','169 is still draining')
    reader = PEER_DIR.parent/'operator-48-v1/status169.py'
    need(reference(reader)['sha256'] == '11cebe3db95551ed0e93030392bbd0e1f960b51b190e029ad126b872385196f2',
         'different 169 terminal reader')
    observer = runpy.run_path(str(reader))
    terminal = observer['native_end'](observer['api'](),actor)
    need(terminal['MESSAGE_ID'] == '7ad2d189f7e94e70a38c781354912448',
         '169 lacks a successful invocation-bound PID1 terminal')
    return dict(iid=IID,phase='terminal',pid=0,terminal=terminal)


def identity(whole):
    row = whole[ACCOUNT]
    owner, actor, grant = row['owner'], read(HELD), read(GRANT)
    guard = read(actor['guard_plan'])
    observed = [r for r in whole['base_169']['native']['observed_actors'] if r['epoch'] == 169]
    if row['phase'] == 'terminal':
        import retry_plan
        end = peer_state(retry_plan)
        need(end['phase'] == owner['phase'] == 'terminal' and row['charged'] and row['writer_enrolled']
             and owner['invocation_id'] == IID and owner['actor'] == HELD and owner['guard_plan'] == actor['guard_plan']
             and owner['terminal'] == end['terminal'] and owner['unit']['Id'] == guard['unit'] == PEER
             and not observed and not owner['unit']['ControlGroup'] and whole['fifth162_simultaneous_runways']['epoch169'] == 0
             and row['resident_bytes'] == row['additional_ram'] == row['additional_cpu'] == 0
             and row['additional_home'] == row['remaining_output'] + row['control'] and row['control'] == 64 << 20
             and row['remaining_output'] == row['maximum_output'] == 4 << 30,
             'closed peer lost its exact PID1 terminal or retained 169 booking')
        return dict(end,unit=PEER,actor=HELD,release=GRANT,guard=owner['guard_plan'])
    need(row['phase'] == owner['phase'] in ('worker','bootstrap') and row['charged'] and row['writer_enrolled']
         and owner['invocation_id'] == actor['producer_invocation_id'] == guard['invocation_id'] == grant['iid'] == IID
         and owner['actor'] == grant['held'] == HELD and owner['release'] == GRANT
         and owner['guard_plan'] == actor['guard_plan'] and owner['unit']['InvocationID'] == IID
         and owner['unit']['Id'] == actor['producer_unit'] == guard['unit'] == PEER
         and row['observed_floor'] == guard['minimum_free_bytes'] and row['additional_ram'] == row['additional_cpu'] == 0
         and len(observed) == 1 and observed[0]['unit'] == PEER and observed[0]['invocation_id'] == IID
         and 0 <= row['remaining_output'] <= row['maximum_output'] == 4 << 30,
         'the active 169 booking or guarded peer changed')
    return dict(iid=IID,unit=PEER,actor=HELD,release=GRANT,guard=owner['guard_plan'],pid=owner['unit']['MainPID'],phase='running')


def incumbent_ready(ready,head,peer,parents):
    active = read(parents.owner)
    program = Path(active['new']['program'])
    need(program == parents.writer()/'status_cycle.py' and ready['old_owner'] == parents.owner and ready['fleet'] == head
         and reference(Path(head['path'])) == head,'incumbent writer or roster changed')
    cfg = 'import json,runpy,sys; e=runpy.run_path(sys.argv[1]); a,b=e[sys.argv[2]].native_assignments(json.load(open(sys.argv[3]))); print(json.dumps([a,b]))'
    prior_active,prior_closed = json.loads(subprocess.check_output(['/usr/bin/python3','-IB','-c',cfg,str(program),
        f'transition_v{parents.writer_version}',head['path']],text=True,timeout=90))
    need(prior_active == ready['protected_private_assignments'] and prior_closed == ready['terminal_private_invocations']
         and prior_active[PEER]['iid'] == peer['iid'] == IID and prior_active[PEER]['intent'] == HELD
         and str(prior_active[PEER]['pid']) == str(peer['pid']), 'retry writer changed a protected or closed assignment')
    return True


def checked_screen(original,whole,evidence,**kwargs):
    peer = identity(whole)
    result = original(whole,evidence,**kwargs)
    runway = result['runway']
    if peer['phase'] == 'terminal':
        need(ACCOUNT not in runway['protected_peer_output'] and not whole['resource_credit_bytes'],
             'closed 169 was credited or charged as an advancing producer')
    else:
        need(runway['protected_peer_output'][ACCOUNT] >= whole[ACCOUNT]['remaining_output']
             and result['minimum_guard_floor'] >= whole[ACCOUNT]['observed_floor'],'169 guard or runoff omitted')
    need(result['epoch169_account'] == ACCOUNT and runway['drawdown_allowance'] == 20_011_974_656, 'current sibling cost omitted')
    return dict(result,epoch169_peer=peer)


def metadata_margin(whole,quote):
    # No producer can enter this 8 GiB booking while the fixture holds the actual
    # operation lock. Keep every current roster commitment and the raised guard
    # floor plus siblings' entire runoff and measured drawdown throughout the trial.
    disk = os.statvfs('/home/sol')
    available = min(whole['available_home'],disk.f_bavail*disk.f_frsize)
    runway = quote['runway']
    retained = whole['hourly170_from_73794079_accounting']
    need(whole['fits'] and retained['producer_booking_reused'] and retained['actor']['phase'] == 'terminal'
         and retained['home_growth'] == runway['future_home_existing_booking'] == 8 << 30
         and not whole['resource_credit_bytes'], 'metadata no longer owns a sublease of the drained producer')
    peer_floor = (quote['selected_guard_floor'] + runway['protected_143_remaining']
                  + sum(runway['protected_peer_output'].values()) + runway['drawdown_allowance'])
    return available-max(whole['required_home'],whole['available_home']-whole['home_margin'],peer_floor)


def dispatch_provider(api,root,registered,expected):
    (version, directory), _ = api['current']()
    if directory == root:
        need(version == 77 and api['package'](root) == registered and expected in (None,registered['sha256']),
             'original 170 price changed before dispatch')
        return directory,registered,version
    need(version == 78 and directory == root.with_name('issued-price-v78') and expected,
         'supply the separately received seal for the compiler retirement price')
    pin = api['package'](directory)
    need(pin['sha256'] == expected, 'different successor price seal')
    before = registration.read_package(root,registered['sha256'])
    current = registration.read_package(directory,expected)
    source = json.loads(current['SOURCE.json'][0])
    prior_source = json.loads(before['SOURCE.json'][0])
    need(source['prior_shared_price'] == registered and all(source[key] == prior_source[key] for key in
         (registration.KEY,registration.FAILURE_KEY,registration.PREFIX+'_retry_receiver',
          'checkpoint169_73293577_interface','closed172_compute_return','eighth162_interface','publication167')),
         'compiler price changed the admitted 170 or sibling registrations')
    for member in (registration.ROSTER,'after_stop.py','continuation_price.py',
                   'checkpoint169_73293577_peer.py','closed172_compute.py'):
        data,mode = before[member]
        need(current[member] == (data.replace(bytes(root),bytes(directory)),mode),
             'successor changed a guarded replay pricing component '+member)
    return directory,pin,version


def instrument(fixture,bundle,parents):
    name = 'qualify_p75_v106.py' if fixture else 'control_retry170.py'
    text = registration.once(script(name),OLD_BUNDLE,'BUNDLE = '+repr(bundle))
    text = text.replace('horizon-qualify-169-from-73286733-20261129-v1.service',PEER)
    text = text.replace('7e4d7e539b164002a42840e5059fdfa9',IID)
    src, dst = parents.price_version, parents.price_version + 1
    old, new = parents.writer_version, parents.writer_version + 1
    versions = {'P74':f'P{src}','P75':f'P{dst}','V105':f'V{old}','V106':f'V{new}',
                'v105':f'v{old}','v106':f'v{new}','cutover106':f'cutover{new}'}
    if fixture:
        start = text.index('from derive_retry73794079 import ')
        end = text.index('\n',start)
        text = text[:start]+('from derive_retry73794079 import CONTROL, DRAIN, IID, KEY, ORIGINAL\n'
               'ACTIVE,P74,P74_SEAL,P75,V105,V105_SEAL,V106 = parents.owner,parents.price(),parents.price_seal,'
               'parents.price(1),parents.writer(),parents.writer_seal,parents.writer(1)')+text[end:]
        start,end = text.index('def peer_identity('),text.index('def book_workerless_fixture(')
        text = text[:start]+'peer_identity = identity\n\n\n'+text[end:]
        text = registration.once(text,'quote = retry_plan.screen(roster, old)',
                                  'quote = retry_plan.screen(roster, old)\n    room = metadata_margin(roster,quote)')
        text = text.replace('quote["home_margin"] >= 8 << 20','room >= 8 << 20')
        text = text.replace('home_margin=quote["home_margin"] - (8 << 20)',
                            'home_margin=room - (8 << 20), full_170_home_margin=quote["home_margin"]')
        text = registration.once(text,'and ready["protected_private_assignments"][U169]["iid"] == I169',
                            'and booking["peer169"] == peer169 and incumbent_ready(ready,head,peer169,parents)')
        text = text.replace('horizon-170-retry-p75-v106-private-qualification-v1','horizon-170-retry-live169-private-qualification-v1')
    else:
        text = registration.once(text,'self.provider = exact_package(P75,bundle["plans"]["price"])',
            'registered = exact_package(P75,bundle["plans"]["price"])\n'
            '        provider,self.provider,price_version = dispatch_provider(api,P75,registered,requested_price)')
        text = registration.once(text,'        clear_terminal(UNIT,plan.IID)',
            '        booked_floor = max(fit["selected_guard_floor"],original_price["selected_guard_floor"])\n'
            '        NEED(plan.runway_fits(fit["runway"],booked_floor,fit["minimum_guard_floor"]), '
            '"saved epoch 170 guard floor is unfunded before startup")\n'
            '        clear_terminal(UNIT,plan.IID)')
        text = registration.once(text,'((75,P75),(106,ACTIVE))','((price_version,provider),(106,ACTIVE))')
        timer_probe = 'import runpy,sys;runpy.run_path(sys.argv[1])["transition_v107"].drained_guard_timer()'
        text = registration.once(text,'clear_terminal(TIMER,None)',
            f'command("/usr/bin/python3","-IB","-c",{timer_probe!r},V106/"status_cycle.py")')
        text = registration.once(text,'self.original = runpy.run_path(str(plan.OP/"bounded_successor.py"))',
                                 'self.original = launch_api(self.provider)')
        begin = text.index('        self.receiver = runpy.run_path(')
        end = text.index('        self.scope, self.scope_ref',begin)
        text = text[:begin]+'        self.receiver = read_receiver(provider)\n'+text[end:]
        begin,end = text.index('def peer():'),text.index('def clear_terminal(')
        text = text[:begin]+'def peer():\n    return peer_state(plan)\n\n\n'+text[end:]
        text = text.replace('peer169=peer()["InvocationID"]','peer169=peer()["iid"],peer169_state=peer()')
        text = text.replace('peer169=PEER_IID,phase="released"','peer169=PEER_IID,peer169_state=peer(),phase="released"')
        text = registration.once(text,'cut = proof["native_cutover"]',
            'cut = proof["native_cutover"]\n    NEED(proof["schema"] == "horizon-170-retry-live169-private-qualification-v1"'
            ' and proof["booking"]["peer169"] == proof["epoch169"] and proof["epoch169"]["actor"] == HELD, "unqualified 169 actor")')
        text = registration.once(text,'NEED(ready["fleet"] == fleet and ready["protected_private_assignments"][PEER]["iid"] == PEER_IID',
            'NEED(incumbent_ready(ready,fleet,dict(iid=PEER_IID,pid=peer()["pid"]),parents)')
        text = registration.once(text,'states = api["current"]()',
            'states = api["current"]()\n        if states[0][0] == 78:\n'
            '            registered = exact_package(P75,bundle["plans"]["price"])\n'
            '            dispatch_provider(api,P75,registered,requested_price)\n'
            '            NEED(states[1] == (107,ACTIVE) and writer_active(bundle) == plan.ref(ACTIVE), "changed 170 writer")')
        text = registration.once(text,'NEED(states[0][0] in (74,75) and states[1][0] in (105,106)',
                                 'NEED((states[0][0] in (74,75) or states[0][0] == 78) and states[1][0] in (105,106)')
        text = text.replace('(74,75)',f'({src},{dst})').replace('(105,106)',f'({old},{new})')
        text = text.replace('prices[0] == 74:',f'prices[0] == {src}:').replace('writers[0] == 105:',f'writers[0] == {old}:')
        text = text.replace('((price_version,provider),(106,ACTIVE))',f'((price_version,provider),({new},ACTIVE))')
        text = text.replace('issued-price-v75"',f'issued-price-v{dst}"')
    text = re.sub(r'P74|P75|V105|V106|v105|v106|cutover106',lambda m:versions[m[0]],text)
    return compile(text,str(PACKET/name),'exec'),PACKET/name


def install_plan():
    script('retry_plan.py')
    sys.path.insert(0,str(PACKET))
    import retry_plan
    need(Path(retry_plan.__file__) == PACKET/'retry_plan.py','foreign retry planner')
    retry_plan.PEER_169 = ACCOUNT
    old = retry_plan.screen
    retry_plan.screen = lambda whole,evidence,**kwargs: checked_screen(old,whole,evidence,**kwargs)
    return retry_plan


def expired_owner(scope_ref, actor_ref, fleet_ref):
    from after_ram170_drain import idle_service, properties

    scope, actor = read(scope_ref), read(actor_ref)
    producer = scope['expected_producer_unit']
    iid = actor['producer_invocation_id']
    need(actor['unit'] == producer and actor['interface'] == scope_ref
         and actor_ref['path'] == scope['actor_path'], 'wrong timed gate')
    fleet = read(fleet_ref)
    row = fleet['current_private170_from_73794079']
    end = row['native_terminal']
    raw = subprocess.check_output(['/usr/bin/journalctl','-q','--no-pager','-o','json',
        '_PID=1','_UID=0','_BOOT_ID='+actor['boot_id'].replace('-',''),
        'INVOCATION_ID='+iid,'UNIT='+producer],text=True,timeout=20)
    events = [json.loads(line) for line in raw.splitlines()]
    need(row['phase'] == 'terminal' and row['actor_ref'] == actor_ref and row['actor'] == actor
         and row['interface'] == scope_ref and row['release'] is row['observer_config'] is None
         and not row['transaction_replay_claimed'] and not row['resource_credit_bytes']
         and [event for event in events if event.get('MESSAGE_ID') == '98e322203f7a4ed290d09fe03c09fe15'] == [end]
         and end['EXIT_CODE'] == 'exited' and end['EXIT_STATUS'] == '1',
         'missing invocation-bound pre-permit terminal')
    idle_service(producer)
    state = properties(producer,'Id,ActiveState,SubState,Job,Result,InvocationID,MainPID,ControlPID,ControlGroup,ExecMainPID')
    need(state['InvocationID'] == iid and state['ActiveState'] == 'failed' and state['Result'] == 'exit-code'
         and state['ExecMainPID'] == str(actor['producer_pid']), 'producer was replaced after expiry')
    run = Path(scope['run'])
    for name in ('barrier','release_path','enrollment_path'):
        need(not os.path.lexists(scope[name]), 'expired retry has '+name)
    for name in ('scratch','private','tmp'):
        path = run/name
        need(path.resolve(strict=True) == path and path.stat().st_dev == run.stat().st_dev
             and not any(path.iterdir()), 'expired retry retains private payload in '+name)
    log = Path(scope['log'])
    info = log.lstat()
    identity = [info.st_dev,info.st_ino,info.st_mode,info.st_uid,info.st_gid]
    need(log.resolve(strict=True) == log and info.st_nlink == 1 and stat.S_ISREG(info.st_mode)
         and identity == read(scope['namespace'])['report']['append_log'][:5] and info.st_size < (64 << 10),
         'different held-gate log')
    records = log.read_text().splitlines()
    prefix = 'epoch 170: invocation '+iid+' '
    need(records and records[0] == prefix+'waiting at most 600 seconds for guard and capacity release'
         and all(line.startswith(prefix+'still waiting for guard and capacity release, ') for line in records[1:-1])
         and records[-1] == 'Error: Custom { kind: Other, error: "epoch 170 guard and capacity release expired" }',
         'gate did not expire waiting for this permit')
    return events, end, reference(log)


def close_unarmed_third(apply):
    import fcntl
    from after_ram170_drain import CGROUP, LOCK, idle_service, properties
    from third_retry73794079_receiver import CONTROL, SCOPE as scope_ref, DRAIN

    iid = '92a13b2efe234c6b921b10b9d5e62198'
    scope = read(scope_ref)
    owner = dict(path=scope['actor_path'], sha256='3682e1adbff8b3701c82f0e3fff7ee7ef3c67112f9b26b6915b66b5044475f40')
    start = dict(path=str(CONTROL/'SUCCESSOR_START_INTENT.json'), sha256='f65fd42b8240d69cfa0f292013c3309b4cde9734f826c30f7476e40c7e202ada')
    fleet = dict(path=str(registration.ROOT/'root034808-live166167170-20261130-v1'/'ROOT_COMPLETE_OPERATIONAL_FLEET.json'),
                 sha256='1154dd40c7b2e44cada87281aabe62f1ab0fe531c2f2ba995b078b13ee897948')
    result = CONTROL/f'ROOT_UNARMED_DRAIN_{iid}.json'
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if result.exists():
            pin, saved = receipt(result)
            need(saved['owner'] == owner and saved['scope'] == scope_ref and saved['start'] == start
                 and saved['prior_drain'] == DRAIN and saved['fleet'] == fleet
                 and saved['guard_never_armed'] and saved['native_cgroups_drained'] and saved['permit_absent']
                 and saved['native_terminal']['INVOCATION_ID'] == iid, 'different saved unarmed drain')
            return pin
        actor, intent = read(owner), read(start)
        need(actor['producer_invocation_id'] == iid and intent['interface'] == scope_ref
             and intent['prior_drain'] == DRAIN == scope['unreleased_failed_attempt']
             and read(intent['price'])['fits'], 'unbound prestart')
        events, terminal, log = expired_owner(scope_ref, owner, fleet)
        producer, guard, clock = (scope[k] for k in ('expected_producer_unit','expected_guard_unit','expected_guard_timer'))
        items = [properties(u,'Id,ActiveState,SubState,Job,Result,InvocationID,MainPID,ControlPID,ControlGroup') for u in (producer,guard,clock)]
        need(items[0]['InvocationID'] == iid and items[0]['ActiveState'] == 'failed'
             and all(not x['Job'] and not x.get('ControlGroup') and x.get('MainPID','0') == x.get('ControlPID','0') == '0' for x in items)
             and all(x['ActiveState'] == 'inactive' and not x['InvocationID'] for x in items[1:])
             and not any((CGROUP/u).exists() for u in (producer,guard)) and not Path(scope['plan_path']).exists()
             and not any(CONTROL.glob('HELD_PRICE_*.json')) and not any(CONTROL.glob('POST_GUARD_PRICE_*.json'))
             and not any((Path(scope['run'])/'ledger').glob('epoch-170*.jet*')), 'timed gate armed, left output or still has an owner')
        document = dict(schema='horizon-170-unarmed-native-drain-v1',owner=owner,scope=scope_ref,start=start,
                        prior_drain=DRAIN,fleet=fleet,log=log,native_terminal=terminal,pid1=events,units=items,
                        permit_absent=True,guard_never_armed=True,native_cgroups_drained=True,resource_credit_bytes=0)
        return save(result,document) if apply else document


def close_expired_retry(apply):
    import fcntl
    from after_ram170_drain import CGROUP, LOCK, idle_service, properties, timer

    control = registration.CONTROL
    iid = 'c21acb2db86e4448879c4dc574a9fd7f'
    timer_id = '20f6b39ff2b2438c863b5b3b56847ad4'
    result_path = control/f'ROOT_UNRELEASED_DRAIN_{iid}.json'
    actor_ref = dict(path=str(control/'SUCCESSOR_ACTOR.json'),
                     sha256='cd0b838f7f86a4097f6a3a1a0ab52ddbbd72edc008d505aa0aeeea1745af1dfe')
    plan_ref = dict(path=str(control/'ACTUAL_GUARD_PLAN.json'),
                    sha256='b8588721e7502201fa9ec47b26867046f81f189a76c764cc0f77bdc7c2e37593')
    scope, actor = read(SCOPE), read(actor_ref)
    producer, guard, clock = (scope[key] for key in ('expected_producer_unit','expected_guard_unit','expected_guard_timer'))
    need(actor['unit'] == producer and actor['producer_invocation_id'] == iid and actor['interface'] == SCOPE
         and read(plan_ref)['invocation_id'] == iid, 'different expired retry actor')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        if result_path.exists():
            pin, saved = receipt(result_path)
            need(saved['owner'] == actor_ref and saved['guard'] == plan_ref
                 and saved['timer_invocation_id'] == timer_id and saved['native_cgroups_drained']
                 and saved['permit_absent'] and read(saved['diagnosis'])['actor'] == actor_ref,
                 'different completed retry drain')
            return pin
        fleet_path = registration.ROOT/'root014808-live166167170-20261130-v1'/'ROOT_COMPLETE_OPERATIONAL_FLEET.json'
        fleet_ref = dict(path=str(fleet_path),sha256='23462acce1003e1b496e405d61a5ac4a3b753075368e8864410597cbebd9833c')
        events, end, log_ref = expired_owner(SCOPE, actor_ref, fleet_ref)
        grant = dict(guard_plan=plan_ref,guard_timer_invocation_id=timer_id)
        selectors = dict(producer=producer,service=guard,timer_name=clock,timer_id=timer_id,producer_id=iid)
        intent_path = control/f'RETRY_DRAIN_INTENT_{iid}.json'
        running = timer(scope,grant,**selectors)
        need(running or intent_path.exists(), 'guard timer inactive without its recorded drain intent')
        diagnosis = dict(actor=actor_ref,guard=plan_ref,interface=SCOPE,fleet=fleet_ref,native_terminal=end,
                         reason='held gate expired before permit',log=log_ref,timer_invocation_id=timer_id)
        if not apply:
            return diagnosis
        intent = save(intent_path,diagnosis)
        if running:
            need(timer(scope,grant,**selectors), 'guard timer changed at handback')
            subprocess.run(['/usr/bin/systemctl','stop','--',clock],check=True,timeout=30)
        deadline = time.monotonic()+30
        while True:
            try:
                need(not timer(scope,grant,**selectors),'timer still active')
                idle_service(guard)
                break
            except ValueError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.2)
        fields = 'Id,ActiveState,SubState,Job,Result,InvocationID,MainPID,ControlPID,ControlGroup'
        units = [properties(name,fields) for name in (producer,guard,clock)]
        need(units[0]['InvocationID'] == iid and units[0]['ActiveState'] == 'failed'
             and all(unit['ActiveState'] == 'inactive' for unit in units[1:])
             and not any((CGROUP/name).exists() for name in (producer,guard)),
             'retry was replaced or its native guard is still draining')
        return save(result_path,dict(schema='horizon-170-prepermit-native-drain-v1',owner=actor_ref,guard=plan_ref,
            diagnosis=intent,timer_invocation_id=timer_id,pid1=events,units=units,permit_absent=True,
            timer_stopped_after_exit=True,native_cgroups_drained=True,resource_credit_bytes=0))


def next_namespace(qualify, *, after_unarmed=False, after_guard_refusal=False):
    # A new attempt keeps the old PID 1 evidence, barrier and output log intact.
    if after_guard_refusal:
        from fourth_retry73794079_packages import SCOPE as scope_pin, fourth as third
        previous, attempt = third.CONTROL, 5
        after_unarmed = True
    elif after_unarmed:
        import third_retry73794079_receiver as third
        previous, scope_pin, attempt = third.CONTROL, third.SCOPE, 4
    else:
        previous, scope_pin, attempt = registration.CONTROL, SCOPE, 3
    destination = previous.with_name(f'retry-v{attempt}')
    original = install_plan()
    namespace_program = PACKET/'retry_namespace.py'
    source = namespace_program.read_bytes()
    need(sha256(source).hexdigest() == 'd94da51a1e2784a7a1e056a087fc2018d1bb8c2c85a349a5743279617d112c56',
         'different workerless namespace qualification')
    source = registration.once(source.decode(),'"horizon-170-retry2-namespace-"',f'"horizon-170-retry{attempt}-namespace-"')
    source = registration.once(source,'(*receipts, scope["barrier"])','(receipts[0], scope["barrier"])')
    source = registration.once(source,'        path = RETRY/UNIT\n',
        '        path = RETRY/UNIT\n        if path.exists():\n'
        '            st = path.lstat()\n'
        '            need(path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode) and st.st_nlink == 1\n'
        '                 and st.st_uid == 0 and not st.st_mode & 0o222\n'
        '                 and path.read_text() == packet["proposed_service"], "different staged retry service")\n')
    if after_unarmed:
        source = registration.once(source, 'fcntl.LOCK_EX | fcntl.LOCK_NB', 'fcntl.LOCK_EX')
    namespace = dict(__name__='retry_namespace_fixture', __file__=str(namespace_program))
    exec(compile(source,str(namespace_program),'exec'),namespace)
    need(namespace['RETRY'] == registration.CONTROL,'different namespace fixture')
    scope = read(scope_pin)
    if after_unarmed:
        iid = '4d114377d85b4a24b697c2fde843aa75' if after_guard_refusal else '92a13b2efe234c6b921b10b9d5e62198'
        drain, closed = receipt(previous / f'ROOT_UNARMED_DRAIN_{iid}.json')
        need(closed['schema'] == 'horizon-170-unarmed-native-drain-v1' and closed['owner']['path'] == scope['actor_path']
             and read(closed['owner'])['producer_invocation_id'] == closed['native_terminal']['INVOCATION_ID'] == iid
             and closed['scope'] == scope_pin and closed['prior_drain'] == third.DRAIN == scope['unreleased_failed_attempt']
             and closed['native_cgroups_drained'] and closed['permit_absent'] and closed['guard_never_armed']
             and closed['resource_credit_bytes'] == 0, 'different unarmed third producer')
    else:
        iid = 'c21acb2db86e4448879c4dc574a9fd7f'
        drain, closed = receipt(previous/f'ROOT_UNRELEASED_DRAIN_{iid}.json')
        need(drain['sha256'] == 'cf218eb1d57520135b1dcb2c397dd0e12d1458a51276242d547b7765ebec685c'
             and closed['schema'] == 'horizon-170-prepermit-native-drain-v1' and closed['owner']['path'] == scope['actor_path']
             and read(closed['owner'])['producer_invocation_id'] == iid and closed['guard']['path'] == scope['plan_path']
             and closed['timer_stopped_after_exit'] and closed['native_cgroups_drained'] and closed['permit_absent']
             and read(closed['diagnosis'])['interface'] == scope_pin and closed['resource_credit_bytes'] == 0,
             'wrong prior drained retry')


    def evidence(*, drained_native):
        if after_guard_refusal:
            from fourth_retry73794079_plan import packet as fourth_packet
            from physical170_guard_turnover import qualified_guard
            packet = fourth_packet(original, drained_native)
        elif after_unarmed:
            from third_retry73794079_plan import packet as third_packet
            packet = third_packet(original, drained_native)
        else:
            packet = original.evidence(drained_native=drained_native)
        need(packet['scope'] == scope['previous_interface_for_retry'] and scope['unreleased_failed_attempt'] == packet['drain']
             and packet['previous_scope']['following_input'] == scope['following_input'], 'different original inputs')
        for key in ('release_path','barrier','enrollment_path'):
            need(not os.path.lexists(scope[key]),'previous attempt acquired '+key)
        text = Path(scope['retry_service']['path']).read_text()
        need(reference(Path(scope['retry_service']['path'])) == scope['retry_service'], 'different previous gate service')
        run = Path(scope['run'])
        revised = dict(scope,previous_interface_for_retry=scope_pin,unreleased_failed_attempt=drain)
        if after_guard_refusal:
            revised.update(qualified_guard())
        for key in ('actor_path','plan_path','release_path','enrollment_path','barrier'):
            revised[key] = str(destination/Path(scope[key]).relative_to(previous))
        revised['log'] = str(run/f'producer-attempt{attempt}.log')
        text = registration.once(text,'BindReadOnlyPaths='+str(previous/'barrier')+':',
                                 'BindReadOnlyPaths='+str(destination/'barrier')+':')
        text = registration.once(text,'StandardOutput=append:'+scope['log'],'StandardOutput=append:'+revised['log'])
        return dict(packet, previous_scope=scope,proposed_scope=revised,proposed_service=text,drain=drain)

    namespace.update(RETRY=destination,evidence=evidence)
    if not qualify:
        packet = evidence(drained_native=True)
        return dict(drain=drain,native_members=len(packet['native_members']),bootstrap=packet['bootstrap'],
                    first=scope['first_new_slot'],last=scope['last'],barrier=packet['proposed_scope']['barrier'],
                    launch_authorized=False)
    record = destination/'NAMESPACE.json'
    interface = destination/'RETRY_WRITER_INTERFACE.json'
    if record.exists():
        packet = evidence(drained_native=True)
        pin, report = receipt(record)
        next_scope = packet['proposed_scope']
        need(report['prior_drain'] == drain and report['predecessor_namespace'] == scope['namespace']
             and report['parser_preflight'] == scope['source_preflight'] and report['seal'] == scope['guard_seal']
             and report['service']['path'] == str(destination/scope['expected_producer_unit'])
             and reference(Path(report['service']['path'])) == report['service']
             and Path(report['service']['path']).read_text() == packet['proposed_service'],
             'different successor namespace already recorded')
        next_scope.update(namespace=pin,profile=dict(scope['profile'],namespace=pin),retry_service=report['service'])
    else:
        result = namespace['qualify']()
        next_scope, pin = result['candidate_scope'], result['namespace']
    return dict(namespace=pin,interface=save(interface,next_scope),launch_authorized=False)


def run(args):
    parents=PARENTS
    if args.action in ('check-unarmed-third','close-unarmed-third'):
        return close_unarmed_third(args.action == 'close-unarmed-third')
    if args.action in ('check-expired','drain-expired'):
        return close_expired_retry(args.action == 'drain-expired')
    if args.action in ('fourth-inputs','fourth-namespace'):
        return next_namespace(args.action == 'fourth-namespace', after_unarmed=True)
    if args.action in ('next-inputs','next-namespace'):
        return next_namespace(args.action == 'next-namespace')
    if args.action == 'prepare':
        return prepare(parents)
    plan = install_plan()
    if args.action == 'quote':
        value = plan.fresh()
        return save(registration.CONTROL/f'LIVE169_QUOTE_{time.time_ns()}.json',value)
    bundle,data = receipt(binding(parents))
    need(data['price_parent'] == parents.price_seal and data['writer_parent'] == parents.owner
         and data['interface'] == SCOPE and data['receiver'] == RECEIVER and data['peer_held'] == HELD
         and data['peer_grant'] == GRANT,'bundle changed its accepted inputs')
    if args.action == 'fixture':
        return launch_fixture()
    fixture=args.action == 'fixture-worker'
    code,path=instrument(fixture,bundle,parents)
    module = dict(globals(),__file__=str(path),__name__='qualified_170_adapter',parents=parents,requested_price=args.price_sha256)
    exec(code,module)
    if fixture:
        return module['qualify'](registration.CONTROL/f'QUALIFIED_LIVE169_{time.time_ns()}.json')
    sys.argv=[str(path),args.action]
    if args.qualification:
        sys.argv.extend(['--qualification',*args.qualification])
    module['main']()


def launch_fixture():
    name=f'horizon-170-retry-fixture-{time.time_ns()}'
    cmd = ['systemd-run','--wait','--pipe','--collect','--service-type=exec','--unit='+name,
           '--property=MemoryMax=384M','--property=MemorySwapMax=0','--property=CPUQuota=100%',
           '--property=CPUQuotaPeriodSec=100ms','--property=TasksMax=96','--property=RuntimeMaxSec=8min','--',
           '/usr/bin/unshare','--mount','--propagation','private','/bin/bash','-euc',
           '/usr/bin/mount -t tmpfs -o size=96M,noswap,exec,nodev,nosuid,mode=1777 tmpfs /tmp\numask 022\nexec /usr/bin/python3 -IB "$1" fixture-worker',
           '--',str(Path(__file__).resolve())]
    subprocess.run(cmd,check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','quote','fixture','fixture-worker','check','issue','activate','advance','start','arm','release','progress','check-unarmed-third','close-unarmed-third','check-expired','drain-expired','next-inputs','next-namespace','fourth-inputs','fourth-namespace'))
    parser.add_argument('--qualification',nargs=2)
    parser.add_argument('--price-sha256',help='controller-supplied seal for the registered P78 compiler settlement')
    result = run(parser.parse_args())
    if result is not None:
        print(json.dumps(result,indent=2),flush=True)
