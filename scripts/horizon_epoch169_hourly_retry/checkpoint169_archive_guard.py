"""Bind the interval's native guard to the accepted archive inventory and its own scratch cap."""
from pathlib import Path

from checkpoint169_after_73286733 import one
from following_prepare import need, read, reference
from physical170_price import century_reserve

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')


def latest_budget():
    head=max(RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'), key=lambda p:p.stat().st_mtime_ns)
    fleet=read(reference(head))
    need(fleet['owner']=='/root' and fleet['all_active_status_reports_authenticated_readback'],
         'unverified operational fleet')
    return century_reserve(fleet)


def members(files):
    layout=files['layout.py'].decode()
    layout=one(layout,'MIN_FLOOR = 9_605_558_988_436','')
    layout=one(layout, 'def guard_plan(iid, floor):', '''def guard_plan(iid, floor, inventory=None):
    if inventory is None:
        # Static namespace checks ask for the most recently observed inventory.
        # Running producers replay their own immutable plan and inventory pin.
        inventory = latest_inventory()
    need(floor == inventory_floor(inventory), "guard floor differs from its range inventory")''')
    layout=one(layout,'floor >= MIN_FLOOR','floor > 0')
    layout=one(layout,'"minimum_free_bytes": floor,','"minimum_free_bytes": floor,\n        "archive_inventory": inventory,')
    layout += '''

def latest_inventory():
    head=max(RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
    fleet=pinned(head)[0]
    need(fleet["owner"]=="/root" and fleet["all_active_status_reports_authenticated_readback"],
         "unauthenticated range inventory")
    return fleet["authenticated_inventory"]


def inventory_floor(inventory):
    data=bound(inventory)
    need(data["schema"]=="jetstreamer-horizon-r2-inventory-v1" and data["first_epoch"]==101 and data["last_epoch"]==200
         and [r["epoch"] for r in data["entries"]]==list(range(101,201)), "wrong range inventory")
    lengths=[r["archive_length"] for r in data["entries"] if r["state"]=="ready-pair"]
    need(len(lengths)==data["ready_pairs"] and lengths and min(lengths)>0, "unverified archive lengths")
    return (2*sum(lengths)+len(lengths)-1)//len(lengths)


def fixture_guard_floor():
    return inventory_floor(latest_inventory())
'''
    launch=files['launch.py'].decode()
    launch=one(launch,'def start_guard(iid, floor):','def start_guard(iid, floor, inventory):')
    launch=one(launch,'l.guard_plan(iid, floor)','l.guard_plan(iid, floor, inventory)')
    launch=one(launch,'start_guard(iid, q["guard_floor"])','start_guard(iid, q["guard_floor"], q["physical_disk"]["inventory"]["inventory"])')
    launch=one(launch,'q["guard_floor"] >= l.MIN_FLOOR','q["guard_floor"] == q["physical_disk"]["inventory"]["minimum"]')
    launch=one(launch,'post["guard_floor"] <= q["guard_floor"]','post["guard_floor"] == q["guard_floor"]\n            and post["physical_disk"]["inventory"] == q["physical_disk"]["inventory"]')
    status=files['status169.py'].decode()
    status=one(status,'l.guard_plan(actor["producer_invocation_id"], intent["minimum_free_bytes"])',
               'l.guard_plan(actor["producer_invocation_id"], intent["minimum_free_bytes"], intent["archive_inventory"])')
    for name,body in (('layout.py',layout),('launch.py',launch),('status169.py',status)):
        compile(body, name, 'exec')
        files[name]=body.encode()
    return files
