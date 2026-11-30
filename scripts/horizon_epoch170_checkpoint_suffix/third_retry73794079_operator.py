"""Register, fund and dispatch the third 73,794,079 gate with its separate receipts."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import third_retry73794079_packages as packages
import third_retry73794079_plan as planner
from following_prepare import git, need, read, reference, save
from retry73794079_launcher import launch_api

third, old, reg = packages.third, packages.third.retry, packages.reg
once = third.once
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')
PROGRAM = Path(__file__).resolve()
PREVIOUS_SCOPE = old.SCOPE
SCHEMA = 'horizon-170-third-gate-private-qualification-v1'
EXTRA_SOURCES = ()
PIN_GUARD_INVENTORY = False
metadata_margin = old.metadata_margin
FIXTURE_UNIT = 'horizon-170-third-private-'
FIXTURE_TIME = ['--property=RuntimeMaxSec=8min']



def sources(revision=None):
    repo = HERE.parents[1]
    revision = revision or git(repo,'rev-parse','HEAD').decode().strip()
    need(re.fullmatch('[0-9a-f]{40}',revision), 'expected a complete source revision')
    git(repo,'merge-base','--is-ancestor',revision,'origin/account-updates')
    for name in ('third_retry73794079_lifecycle','third_retry73794079_operator','third_retry73794079_packages','third_retry73794079_plan',
                 'third_retry73794079_receiver','control_live169_retry170','derive_retry73794079',
                 'retry73794079_launcher','retry73794079_price','retry73794079_transition') + EXTRA_SOURCES:
        path = HERE/(name+'.py')
        need(git(repo,'show',revision+':'+str(path.relative_to(repo))) == path.read_bytes(),
             'unpublished source '+name)
    return revision


def prepare(price_sha,writer_sha):
    revision = sources()
    parent = packages.parents(price_sha,writer_sha)
    files, result = packages.derive(parent)
    prefix = f'P{parent.price_version+1}_V{parent.writer_version+1}_{revision}'
    destination = third.CONTROL/('BUNDLE_'+prefix+'.json')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        need(parent == packages.parents(price_sha,writer_sha),'parent changed during preparation')
        if destination.exists():
            pin, bundle = old.receipt(destination)
            need(all(bundle[key] == value for key,value in result.items()), 'changed registered bundle')
            for plan in bundle['plans'].values():
                read(plan)
            return pin
        plans = {}
        for part,entries in files.items():
            target = parent.price(1) if part == 'price' else parent.writer(1)
            plans[part] = reg.plan(entries,third.CONTROL/f'{part}-{prefix}-{time.time_ns()}',target)
        return save(destination,dict(result,plans=plans,production_price_issued=False,production_writer_issued=False))


def family(bundle):
    price_ref, owner, package = bundle['price_parent'],bundle['writer_parent'],bundle['writer_parent_package']
    pv = int(re.fullmatch('issued-price-v([0-9]+)',Path(price_ref['path']).parent.name)[1])
    wv = int(re.fullmatch('FAILED166_CADENCE_V([0-9]+)_ACTIVE.json',Path(owner['path']).name)[1])
    parent = reg.Registration(wv,owner,package,pv,price_ref,bundle['peer_bank'])
    need(read(read(owner)['ready'])['package'] == package and parent.price() == Path(price_ref['path']).parent
         and parent.writer() == Path(package['path']).parent and bundle['receiver_qa'] == packages.QA
         and bundle['interface'] == third.SCOPE and bundle['prior_drain'] == third.DRAIN
         and bundle['receiver'] == read(packages.QA)['package']
         and read(bundle['plans']['writer'])['destination'] == str(parent.writer(1))
         and read(bundle['plans']['price'])['destination'] == str(parent.price(1)), 'different 170 registration packet')
    return parent


def ancestor_ready(ready,head,parent):
    src = parent.writer()/'status_cycle.py'
    code = ('import json,runpy,sys; a=runpy.run_path(sys.argv[1]); t=a[sys.argv[2]]; '
            'print(json.dumps(t.native_assignments(json.load(open(sys.argv[3])))))')
    active,terminal = json.loads(subprocess.check_output(['/usr/bin/python3','-IB','-c',code,str(src),
        f'transition_v{parent.writer_version}',head['path']],text=True,timeout=90))
    return (ready['fleet'] == head and ready['old_owner'] == parent.owner and
            ready['protected_private_assignments'] == active and ready['terminal_private_invocations'] == terminal
            and terminal[planner.source_plan().UNIT] == third.IID and ready[third.READY] == third.SCOPE
            and ready[third.FAILURE_KEY] == third.DRAIN)


def price_probe(program, provider, bundle_pin, parent):
    """Use a fresh process for the operator's distinct authority-specific import roots."""
    result = subprocess.check_output([sys.executable,'-IB',str(PROGRAM),'receive-test',
                                      str(provider),packages.QA['sha256']],text=True,timeout=90)
    check = json.loads(result)
    need(check['interface'] == third.SCOPE and check['unreleased'] == third.DRAIN and check['native']==program,
         'candidate launcher or receiver selected another scope')
    from third_retry73794079_lifecycle import exercise
    cli = launch_api(reference(provider/'deployment-seal-receipt.json'))
    check['controller_trial'] = exercise(operator(bundle_pin,parent),third.SCOPE,read(bundle_pin),Path('/tmp'),cli['publish_permit'],packages.ENROLL)
    return check


def receive_test(provider,token):
    need(token == packages.QA['sha256'] and read(packages.QA)['package'] == reference(third.DEST/'deployment-seal-receipt.json'),
         'unqualified third receiver')
    installed = reference(provider/'deployment-seal-receipt.json')
    cli = launch_api(installed)
    route = planner.attach(provider)
    scope = route.interface()
    need(scope['previous_interface_for_retry'] == PREVIOUS_SCOPE and scope['unreleased_failed_attempt'] == third.DRAIN and
         cli['q'].compare_predecessor() == scope['retained_comparison'], 'different third-attempt launcher')
    cli['actor'].__globals__['q'].scope = lambda: (scope,route.INTERFACE)
    need(cli['q'].scope() == (scope,third.SCOPE), 'new gate failed native operator rebind')
    return dict(interface=route.INTERFACE,unreleased=scope['unreleased_failed_attempt'],
                native=reference(planner.source_plan().OP/'bounded_successor.py'),
                bootstrap=scope['bootstrap'],last=scope['last'],worker_started=False)


def cutover_trial(staging,proposal,pre,old_dir,new_dir,operation_lock,head):
    # The pricer intentionally imports the independent sealed observer. Run the
    # writer fixture in a clean interpreter, as the deployed writer will run.
    arguments = dict(proposal=proposal,pre=pre,old_dir=str(old_dir),new_dir=str(new_dir),
                     operation_lock=str(operation_lock),head=head)
    output = subprocess.check_output([sys.executable,'-IB',str(HERE/'fixture_writer_cutover.py'),
        'exercise',str(staging)],input=json.dumps(arguments),text=True,timeout=130)
    return json.loads(output)


def fixture_program(bundle_pin,parent):
    path = old.PACKET/'qualify_p75_v106.py'
    code = old.script(path.name)
    start,end = code.index('PACKET = '),code.index('from fixture_writer_cutover import exercise')
    code = code[:start]+code[end:]
    code = once(code,'\nimport retry_plan\n','\n')
    code = once(code,old.OLD_BUNDLE,'BUNDLE = '+repr(bundle_pin))
    start,end = code.index('def peer_identity('),code.index('def book_workerless_fixture(')
    code = code[:start]+code[end:]
    code = once(code,'quote = retry_plan.screen(roster, old)',
                'quote = retry_plan.screen(roster, old)\n    room = metadata_margin(roster,quote)')
    code = once(code,'quote["home_margin"] >= 8 << 20','room >= 8 << 20')
    code = once(code,'home_margin=quote["home_margin"] - (8 << 20)',
                'home_margin=room - (8 << 20), full_170_home_margin=quote["home_margin"]')
    code = once(code,'and ready["protected_private_assignments"][U169]["iid"] == I169',
                'and booking["peer169"] == peer169 and ancestor_ready(ready,head,parents)')
    code = once(code,'        head = whole["fleet"]','''        launcher = price_probe(native_path,P75,BUNDLE,parents)
        head = whole["fleet"]''')
    code = once(code,'native_cutover=cutover,','native_cutover=cutover, operator=launcher,')
    code = once(code,'ready["hourly170_from_73794079_retry_drain"]','ready['+repr(third.FAILURE_KEY)+']')
    code = once(code,'--check-v106-handoff',f'--check-v{parent.writer_version+1}-handoff')
    code = once(code,'horizon-170-retry-p75-v106-private-qualification-v1',SCHEMA)
    env = dict(__file__=str(path),__name__='third_gate_fixture',
        P74=parent.price(),P75=parent.price(1),P74_SEAL=parent.price_seal,V105=parent.writer(),V106=parent.writer(1),
        ACTIVE=parent.owner,IID=third.IID,KEY=third.READY,ORIGINAL=PREVIOUS_SCOPE,DRAIN=third.DRAIN,
        retry_plan=planner.for_parent(parent),parents=parent,metadata_margin=metadata_margin,
        ancestor_ready=ancestor_ready,peer_identity=lambda w:planner.peer(w,parent),price_probe=price_probe,
        native_path=reference(planner.source_plan().OP/'bounded_successor.py'))
    exec(compile(code,str(path),'exec'),env)
    env['exercise'] = cutover_trial
    return env


def qualified_check(proof, bundle_pin, parent):
    need(proof['schema'] == SCHEMA and proof['bundle'] == bundle_pin
         and proof['epoch169'] == proof['booking']['peer169'] and proof['prior170']['actor']['interface'] == PREVIOUS_SCOPE
         and proof['prior170']['actor']['invocation'] == third.IID
         and proof['operator']['interface'] == third.SCOPE and proof['operator']['unreleased'] == third.DRAIN
         and proof['operator']['worker_started'] is False and proof['ready'][third.FAILURE_KEY] == third.DRAIN
         and proof['operator']['controller_trial']['saved_unfunded_floor_refused']
         and proof['operator']['controller_trial']['recovered_prepermit_grant']
         and proof['ready'][parent.peer_field] == proof['epoch169']['interface'], 'incomplete native qualification')
    return True


def operator(bundle_pin,parent):
    path = old.PACKET/'control_retry170.py'
    code = old.script(path.name)
    code = once(code,'import retry_plan as plan','plan = selected_plan')
    if PIN_GUARD_INVENTORY:
        field = 'minimum_free_bytes=floor,maximum_root_physical_bytes=plan.CAP'
        code = once(code,field,field+',archive_inventory=fit["physical_disk"]["inventory"]["inventory"]')
    code = once(code,old.OLD_BUNDLE,'BUNDLE = '+repr(bundle_pin))
    code = once(code,'proof["epoch169"]["iid"] == PEER_IID','qualified_check(proof,BUNDLE,parents)')
    code = code.replace('hourly170_from_73794079_retry_interface',third.READY)
    code = once(code,'ready["protected_private_assignments"][PEER]["iid"] == PEER_IID',
                'ancestor_ready(ready,fleet,parents)')
    start,end = code.index('def peer():'),code.index('def clear_terminal(')
    code = code[:start]+code[end:]
    code = code.replace('peer169=peer()["InvocationID"]','epoch169_interface=peer_scope')
    code = code.replace('peer169=PEER_IID','epoch169_peer=fit["epoch169_peer"]')
    code = once(code,'        peer()\n        fit = self.quote("prestart")','        fit = self.quote("prestart")')
    code = once(code,'        peer()\n        self.original["publish_permit"]','        self.original["publish_permit"]')
    code = once(code,'        clear_terminal(UNIT,plan.IID)',
        '        booked_floor = max(fit["selected_guard_floor"],original_price["selected_guard_floor"])\n'
        '        NEED(plan.runway_fits(fit["runway"],booked_floor,fit["minimum_guard_floor"]), '
        '"saved epoch 170 guard floor is unfunded before startup")\n'
        '        clear_terminal(UNIT,plan.IID)')
    timer_probe = f'import runpy,sys;runpy.run_path(sys.argv[1])["transition_v{parent.writer_version+1}"].drained_guard_timer()'
    code = once(code,'clear_terminal(TIMER,None)',f'command("/usr/bin/python3","-IB","-c",{timer_probe!r},V106/"status_cycle.py")')
    code = once(code,'self.original = runpy.run_path(str(plan.OP/"bounded_successor.py"))','self.original = launch_api(self.provider)')
    start,end = code.index('        self.receiver = runpy.run_path('),code.index('        self.scope, self.scope_ref')
    code = code[:start]+'        self.receiver = attach(P75)\n'+code[end:]
    point = '        enrolled = json.loads(command(sys.executable,"-IB",V106/"status_cycle.py","--enroll-retry-170-from-73794079",fleet["path"],fleet["sha256"]))'
    code = once(code,point,'''        if RELEASE.exists():
            actor_ref,_ = self.node.read_actor()
            enrolled = self.node.enrollment(actor_ref,self.scope["retained_comparison"])
            NEED(plan.read(enrolled)["writer_active"] == self.writer, "saved grant enrolled another writer")
        else:
    '''+point)
    point = '        self.original["publish_permit"](Path(self.scope["barrier"]),actor["producer_invocation_id"])'
    code = once(code,point,'''        saved_fit = plan.read(grant["post_guard_capacity"])
        first_sample = plan.read(grant["first_guard_sample"])
        floor = plan.read(final["plan"])["minimum_free_bytes"]
        NEED(grant["schema"] == self.node.RELEASE_SCHEMA and grant["interface"] == self.scope_ref
             and grant["producer_invocation_id"] == actor["producer_invocation_id"]
             and grant["closed_comparison"] == self.scope["retained_comparison"]
             and grant["resource_credit_bytes"] == 0 and not grant["archive_publication_authorized"]
             and saved_fit["phase"] == "post-guard" and saved_fit["retained170_booking"] == actor_ref
             and saved_fit["selected_guard_floor"] == fit["selected_guard_floor"] == floor
             and saved_fit["provider"] == self.provider and saved_fit["writer"] == self.writer
             and first_sample["producer_invocation_id"] == actor["producer_invocation_id"]
             and first_sample["plan_sha256"] == final["plan"]["sha256"] and first_sample["trip_reason"] is None,
             "saved grant no longer funds this guard and writer")
'''+point)
    code = once(code,'--enroll-retry-170-from-73794079',packages.ENROLL)
    code = code.replace('(74,75)',f'({parent.price_version},{parent.price_version+1})')
    code = code.replace('(105,106)',f'({parent.writer_version},{parent.writer_version+1})')
    code = once(code,'prices[0] == 74:',f'prices[0] == {parent.price_version}:')
    code = once(code,'writers[0] == 105:',f'writers[0] == {parent.writer_version}:')
    code = once(code,'((75,P75),(106,ACTIVE))',f'(({parent.price_version+1},P75),({parent.writer_version+1},ACTIVE))')
    code = once(code,'issued-price-v75"',f'issued-price-v{parent.price_version+1}"')
    for before,after in (('V106',f'V{parent.writer_version+1}'),('v106',f'v{parent.writer_version+1}'),
                         ('cutover106',f'cutover{parent.writer_version+1}')):
        code = code.replace(before,after)
    env = dict(__file__=str(path),__name__='third_gate_operator',parents=parent,selected_plan=planner.for_parent(parent),
               ancestor_ready=ancestor_ready,qualified_check=qualified_check,launch_api=launch_api,attach=planner.attach,
               peer_scope=read(read(parent.owner)['ready'])[parent.peer_field])
    exec(compile(code,str(path),'exec'),env)
    return env


def launch_fixture(args):
    name=FIXTURE_UNIT+str(time.time_ns())
    cmd=['systemd-run','--wait','--pipe','--collect','--service-type=exec','--unit='+name,
         '--property=MemoryMax=384M','--property=MemorySwapMax=0','--property=CPUQuota=100%',
         '--property=CPUQuotaPeriodSec=100ms','--property=TasksMax=96',*FIXTURE_TIME,'--',
         '/usr/bin/unshare','--mount','--propagation','private','/bin/bash','-euc',
         '/usr/bin/mount -t tmpfs -o size=96M,noswap,exec,nodev,nosuid,mode=1777 tmpfs /tmp\numask 022\nexec /usr/bin/python3 -IB "$1" fixture-worker "$2" "$3"',
         '--',str(PROGRAM),args.first,args.second]
    subprocess.run(cmd,check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','fixture','fixture-worker','receive-test','check','issue','activate','advance','progress','quote'))
    parser.add_argument('first')
    parser.add_argument('second')
    parser.add_argument('--qualification',nargs=2)
    args=parser.parse_args()
    if args.action == 'receive-test':
        return receive_test(Path(args.first),args.second)
    if args.action == 'prepare':
        return prepare(args.first,args.second)
    path=Path(args.first)
    need(path.parent == third.CONTROL and re.fullmatch(r'BUNDLE_P\d+_V\d+_[0-9a-f]{40}\.json',path.name),
         'supply the sealed third-attempt bundle')
    pin,bundle=old.receipt(path)
    need(pin['sha256'] == args.second and sources(bundle['source_commit']) == bundle['source_commit'], 'different bundle or unpublished controller')
    parent=family(bundle)
    if args.action == 'fixture':
        return launch_fixture(args)
    if args.action == 'fixture-worker':
        return fixture_program(pin,parent)['qualify'](third.CONTROL/f'QUALIFIED_{time.time_ns()}.json')
    if args.action == 'quote':
        return planner.for_parent(parent).fresh()
    env=operator(pin,parent)
    sys.argv=[env['__file__'],args.action]
    if args.qualification:
        sys.argv.extend(['--qualification',*args.qualification])
    env['main']()


if __name__ == '__main__':
    os.umask(0o022)
    result=main()
    if result is not None:
        print(json.dumps(result,indent=2),flush=True)
