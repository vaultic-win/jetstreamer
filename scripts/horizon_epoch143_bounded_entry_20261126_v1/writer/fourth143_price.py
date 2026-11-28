"""Shared-roster wiring for the fourth epoch 143 Bank, retaining the exact third owner."""
import ast
import json
from pathlib import Path
from fourth143_operator import BASE, THIRD, names, once, section

PRICE = "4c57fd8ac780d6e2a8887b950d5eb073396fc12bcd64c91712c0006e476540ca"
THIRD_IID = "41c5ecff798649b58ca2c8a2fdd9971e"
GUARD170 = dict(path="/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73787145-ram-20261128-v1/ACTUAL_GUARD_PLAN.json",
                sha256="566aeb6157893396b43773893bdbba6d1e5a072285966ed330d015891bba93d8")


def account(source, contract):
    # Preserve the already qualified manager and inode-checked sample reader, replacing only its scope.
    start = names(source[:source.index("RETRY_SCOPE =")])
    start = once(start, "current_private143_third_hourly", "current_private143_fourth_hourly")
    start = section(start,"CONTRACT = {","def need(",f"CONTRACT = {contract!r}\n\n\n")
    guarded = names(source[source.index("def guarded_owner("):source.index("def native():")])
    guarded = once(guarded, "def guarded_owner(unit, attempt, *, retry_scope=None):","def guarded_owner(unit, attempt):")
    guarded = section(guarded, "    if retry_scope is not None:", "    if unit['ActiveState']", '''    need(actor['first_guard_inode'] and actor['producer_pid'] > 1 and actor['start_ticks'] > 0
         and iid != THIRD_IID and iid != '0'*32, 'foreign fourth owner')
''')
    guarded = once(guarded,"    timer = manager(GUARD + '.timer')",'''    need(int(Path(f"/proc/{actor['producer_pid']}/stat").read_text().rsplit(') ',1)[1].split()[19]) == actor['start_ticks'],
         'recycled fourth producer PID')
    need(Path(f"/proc/{actor['producer_pid']}/cgroup").read_text().strip() == '0::/system.slice/'+UNIT
         and str(actor['producer_pid']) in (Path('/sys/fs/cgroup/system.slice')/UNIT/'cgroup.procs').read_text().split(),
         'fourth producer left its booked cgroup')
    timer = manager(GUARD + '.timer')''')
    return start+guarded+f"THIRD_IID = {THIRD_IID!r}\nGUARD170 = {GUARD170!r}\n"+'''
def native():
    return guarded_owner(manager(UNIT), BASE)


def same(earlier, later):
    def identity(row):
        return (row['phase'],row['iid'],row['actor'],row['floor']) if row else None
    need(identity(earlier)==identity(later),'fourth 143 owner changed inside the full roster')


def select(third, fourth):
    need(third and third['phase']=='drained' and third['iid']==THIRD_IID,'third 143 still owns compute')
    if fourth:
        need(fourth['unit']==UNIT and fourth['phase'] in ('held','released','drained') and fourth['iid']!=THIRD_IID
             and re.fullmatch(r'[0-9a-f]{32}', fourth['iid']) and fourth['iid']!='0'*32, 'foreign fourth registration')
    return fourth or third


def reserve(whole, early, later, *, prospective=False, measured=None):
    same(early,later)
    third=whole['third_hourly_143_accounting']
    select(third['owner'],later)
    prior=third['owner']
    need(third['charged'] and third['phase']==prior['phase'] and third['additional_ram']==36*GIB
         and whole['closed143_compute_return']['retained_ram']==5*GIB and not third['resource_credit_bytes']
         and not whole['preparation_only'] and not whole['resource_credit_bytes'], 'missing existing 41 GiB booking')
    if not prospective and later is None:
        whole['fourth_hourly_143_accounting']=dict(phase='prepared',charged=False,owner=None)
        return whole
    need(not prospective or later is None,'fourth 143 already owns the booking')
    contract=read(CONTRACT)
    accepted=read(contract['prefix_acceptance_original'])
    need(accepted['producer_invocation_id']==contract['predecessor_iid']==THIRD_IID
         and accepted['reader_drained'] and accepted['terminal_slot']==61_801_662
         and accepted['archive']==contract['earlier_archive'] and accepted['terminal']==contract['predecessor_terminal'],
         'missing independent third terminal or retained archive')
    joint=dict(whole['fifth162_simultaneous_runways'])
    need(third['remaining_runway']==joint['epoch143'] and third['current_tree']+joint['epoch143']==TREE
         and joint['total']==sum(joint['epoch'+str(e)] for e in (143,162,169,170)), 'different predecessor runway')
    live=later and later['phase'] in ('held','released')
    occupied=later['physical'] if live else (int(subprocess.check_output(['/usr/bin/du','-sx','-B1',str(RUN)]).split()[0]) if measured is None else measured)
    floor170=read(GUARD170)['minimum_free_bytes'] if whole['hourly170_from_73787145_accounting']['actor']['phase']!='terminal' else 0
    minimum=max(joint['minimum_floor'],floor170,*whole['observed_sibling_guard_floors'])
    honest=whole['available_home']-whole['home_margin']
    protected=max(whole['required_home'],whole['epoch143_protected_runway_required_home'],minimum,honest,
                  *(v for k,v in whole.items() if k.endswith('_joint_guard_requirement')))
    inputs=dict(available=whole['available_home'],protected=protected,incumbent_floor=minimum,
                installed_fourth_floor=later['floor'] if live else None,prior_runway=joint['epoch143'],
                occupied=occupied,sibling_runways=[joint['epoch'+str(e)] for e in (162,169,170)],
                margin=whole['home_margin'],ram_margin=whole['ram_margin'],parent_fits=whole['fits'])
    binary=Path(contract['geometry']['path'])
    need(ref(binary)==contract['geometry'] and binary==BASE/'tools-v1/fourth143-geometry','unsealed fourth geometry')
    checked=json.loads(subprocess.check_output([str(binary)],input=json.dumps(inputs),text=True,timeout=5))
    whole['required_home']=checked['required_home']
    whole['home_margin']=checked['home_margin']
    whole['fits']=checked['fits']
    whole['fourth143_joint_guard_requirement']=checked['required_home']
    # The sealed 162 and 169 issuers each validate their own joint bound in addition to the common total.
    for field in ('fifth162_joint_guard_requirement','checkpoint169_73272879_joint_guard_requirement'):
        if whole.get(field):
            whole[field]=max(whole[field],checked['required_home'])
    # Existing 170's pinned interface consumes the effective remaining 143 runway in both fields.
    # Keep the actual third row, its custody and its original tree measurement under its own key.
    whole['closed_third_hourly_143_accounting']=third
    whole['third_hourly_143_accounting']=dict(third,remaining_runway=checked['remaining_runway'],
        current_tree=occupied,effective_working_tree=str(RUN),transferred_to=CONTRACT,
        retained_predecessor_tree_bytes=third['current_tree'],retained_predecessor_runway=third['remaining_runway'])
    whole['fifth162_simultaneous_runways']=dict(joint,epoch143=checked['remaining_runway'],
        total=checked['future_sibling_output']+checked['remaining_runway'],
        minimum_floor=max(joint['minimum_floor'],checked['minimum_free'],checked['sibling_floor']))
    whole['fourth_hourly_143_accounting']=dict(phase=later['phase'] if later else 'prospective',
        charged=True,owner=later,current_tree=occupied,remaining_runway=checked['remaining_runway'],additional_ram=0,
        combined_ram=41*GIB,additional_cpu=0,additional_home=checked['added_home'],minimum_sibling_floor=checked['sibling_floor'],
        geometry=checked,inputs=inputs,contract=CONTRACT,preceding=prior,custody=accepted['archive'],resource_credit_bytes=0)
    return whole
'''


def derive(files, parent, static, revision, guard_body):
    old=Path(parent["path"]).parent
    new=old.with_name("issued-price-v60")
    if old.name!="issued-price-v59" or parent["sha256"]!=PRICE:
        raise ValueError("require the qualified V59 parent")
    out={k:(v.replace(bytes(old),bytes(new)) if k.endswith(".py") else v,m) for k,(v,m) in files.items() if k!="SHA256SUMS"}
    def get(name):return out[name][0].decode()
    def put(name,value):out[name]=(value.encode(),out.get(name,(None,0o444))[1])
    def edit(name,a,b):put(name,once(get(name),a,b))
    put("fourth143_account.py",account(get("third143_account.py"),static["contract"]))
    put("fourth143_guard.py",guard_body)
    loader="runpy.run_path(str(Path(__file__).with_name('fourth143_account.py')))"
    edit("capacity.py","'third143_account.py','third143_guard.py'", "'third143_account.py','third143_guard.py','fourth143_account.py','fourth143_guard.py'")
    edit("capacity.py","third143=False, active143_for_retry=False):","third143=False, fourth143=False, active143_for_retry=False):")
    edit("capacity.py","def third143_roster():", "def fourth143_roster():\n    return complete_roster(False,fourth143=True)\n\n\ndef third143_roster():")
    anchor="    return runpy.run_path(str(STOPPED.parent/'fifth162_runways.py'))['complete'](allocated)"
    edit("capacity.py",anchor,anchor.replace("return ","whole = ")+"\n    fourth="+loader+
         "\n    return fourth['reserve'](whole,base['native']['raw']['fourth_hourly_143_owner'],fourth['native'](),prospective=fourth143)")
    anchor='    hourly143 = third["native"]()'
    edit("continuation_price.py",anchor,anchor+"\n    fourth = "+loader+"\n    following143 = fourth['native']()\n    effective143 = fourth['select'](hourly143,following143)")
    edit("continuation_price.py","third143=hourly143, gap170=","third143=effective143, gap170=")
    edit("continuation_price.py","third_hourly_143_owner=hourly143,","third_hourly_143_owner=hourly143, fourth_hourly_143_owner=following143,")
    for name,anchor in (("after_stop.py","    owner143 = raw['third_hourly_143_owner']"),("price143_floor_retry.py","    third143 = raw['third_hourly_143_owner']")):
        edit(name,anchor,anchor.replace("raw['third_hourly_143_owner']","raw['fourth_hourly_143_owner'] or raw['third_hourly_143_owner']"))
    edit("idle143_compute_return.py",'    current = third["native"]()', '    previous = third["native"]()\n    fourth = '+loader+
         "\n    following = fourth['native']()\n    current = fourth['select'](previous,following)")
    edit("idle143_compute_return.py","    allowed = set(third['UNITS']) if active else set()",
         "    allowed = set((fourth if following else third)['UNITS']) if active else set()")
    edit("idle143_compute_return.py","recorder = third['recorder_status'](current)","recorder = third['recorder_status'](previous)")
    ledger=json.loads(get("SOURCE.json"))
    if not ledger.get("checkpoint169_73272879_interface") or not ledger.get("third143_guard_retry"):
        raise ValueError("unregistered 169 or 143 predecessor")
    ledger.update(revision=revision,prior_shared_price=parent,fourth_hourly143_contract=static["contract"],
                  fourth_hourly143_predecessor=static["verified_inputs"],fourth_hourly143_operator=static["operator"])
    put("SOURCE.json",json.dumps(ledger,sort_keys=True,indent=2)+"\n")
    for name,(raw,_) in out.items():
        if name.endswith(".py"):ast.parse(raw,filename=name)
    return new,out
