"""Revalidate the full native Foundation census and charge supplemental owners."""
from pathlib import Path
import os

BASE = Path('/var/lib/jetstreamer')
COMPILER_212 = BASE/'horizon212-91635541-four-cpu-linked-controls-v2'
KNOWN = {
    'qa-229-hourly-98977566-disk-trace-controller-v1.service':
        (BASE/'horizon229-98977566-trace-fleet-v1/controller-launch.json', 'epoch229_home_scratch_supervisor', 64<<20),
    'epoch266-window-115114663-retained-terminal-v1.service':
        (BASE/'horizon266-window-115063170-115114663-retained-runtime-v1/terminal-watcher-live.json', None, 64<<20),
    'qa-foundation-212-91635541-four-cpu-linked-controls-v2.service':
        (COMPILER_212/'launch.json',None,256<<20),
}
PREFIX = ('epoch','horizon','foundation','qa-','archive-','jetstreamer-','gent-foundation','checkpoint-foundation-')

class Waiting(RuntimeError):
    pass

def physical_group(cpus):
    result = set()
    for cpu in cpus:
        topology = Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text().strip()
        siblings = {int(part) for part in topology.split(',')}
        assert siblings == {cpu,cpu+64}
        result.update(siblings)
    return result

def protect_226(roster, fleet):
    assert roster['capacity']['protected_226_suffix_state'] == 'verified-closed'
    assert (fleet['first_epoch'],fleet['last_epoch']) == (201,300)

def protected(ops, peer, roster):
    props = ops['props']
    owners = {unit:props(unit) for unit in roster['owners']}
    for unit, owner in owners.items():
        expected=roster['owners'][unit]['systemd']
        if owner != {key:expected[key] for key in owner}:
            raise Waiting(f'native owner changed during the quote: {unit}')
    guards = {}
    for guard in roster['periodic_guards'].values():
        if props(guard['timer'],'ActiveState,InvocationID,Unit') != {
            'ActiveState':'active','InvocationID':guard['timer_invocation_id'],'Unit':guard['unit']}:
            raise Waiting(f"native guard timer changed: {guard['timer']}")
        guards[guard['unit']]=props(guard['unit'],'AllowedCPUs')
    return owners,guards,None

def live_support(ops, peer, owners, guards, _terminal, roster=None):
    ref,bound,props,run=(ops[key] for key in ('ref','bound','props','run'))
    rows = run('systemctl','list-units','--type=service','--state=running,activating',
               '--no-legend','--plain','--no-pager').splitlines()
    live = {row.split()[0] for row in rows if row.startswith(PREFIX)}
    support = {}
    for name in sorted(live - (owners.keys() | guards.keys())):
        if name not in KNOWN:
            raise Waiting(f'complete census is missing an exact support binding: {name}')
        path, alias, home = KNOWN[name]
        receipt = ref(path)
        document = bound(receipt)
        owner = props(name)
        assert owner == document['owner'] and owner['MemorySwapMax']=='0'
        if path.parent == COMPILER_212:
            terms=bound(document['admission'])
            assert terms['unit']==name and terms['admission_issued'] and not terms['publication_authorized']
            assert terms['home_bytes']==home and terms['memory_bytes']==int(owner['MemoryMax'])
            assert ops['cpus'](owner['AllowedCPUs'])==set(terms['cpus'])
        else:
            assert document['publication_authorized'] is False
        counted = (roster or {}).get(alias) if alias else None
        if counted:
            assert owner == {key:counted[key] for key in owner}
        support[name]=dict(owner=owner,receipt=receipt,disk_bytes=home,
                           memory_bytes=0 if counted else int(owner['MemoryMax']))
    return support

def check_cpus(ops, wanted, owners, guards, support):
    scope=physical_group(wanted)
    for row in (*owners.values(),*guards.values(),*(one['owner'] for one in support.values())):
        if ops['cpus'](row['AllowedCPUs']) & scope:
            raise Waiting(f'disjoint CPU or sibling is occupied by {row}')
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            affinity=os.sched_getaffinity(int(task.name))
            if len(affinity)!=os.cpu_count() and affinity & scope and (task/'cmdline').read_bytes():
                raise Waiting(f'restricted task already owns a selected core or sibling: {task}')
        except (ProcessLookupError,FileNotFoundError):
            continue

def margins(cap,disk,ram,home_delta,ram_delta,support):
    home_delta += sum(item['disk_bytes'] for item in support.values())
    ram_delta += sum(item['memory_bytes'] for item in support.values())
    return dict(home=min(disk,cap['available_disk_bytes'])-cap['required_disk_bytes']-home_delta,
        hard_ram=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-ram_delta,
        live_ram=min(ram,cap['available_memory_bytes'])-cap['required_remaining_memory_bytes']-ram_delta)
