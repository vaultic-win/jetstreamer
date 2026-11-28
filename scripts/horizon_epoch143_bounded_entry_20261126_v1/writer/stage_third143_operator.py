"""Bind the qualified held-gate operator to the third private epoch 143 interval."""

import ast
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / 'scripts/horizon_epoch170_checkpoint_suffix'))
from closed_successor import persist
from following_prepare import ROOT, git, need, read, reference, save, seal
from stage_next_hourly170_cadence import once


BASE = ROOT / 'epoch143-third-hourly-20261128-v1'
PREVIOUS = {'path': str(ROOT / 'epoch143-second-hourly-20261128-v5/operator-v1/launch_second_hourly143.py'),
            'sha256': '93bfae78c4578a21f78ce5f6ecc4e2408f486517b4ace3db886d093651c52f15'}
PREVIOUS_CAPTURE = {'path': str(Path(PREVIOUS['path']).with_name('capture_second_hourly143.py')),
                    'sha256': '8c5a8618daae1f9f97ea7f97b1fef97eea421fbe721fef5b6ef8eeccfd76ade2'}


def derive(body):
    body = body.replace('epoch143-second-hourly-20261128-v5', 'epoch143-third-hourly-20261128-v1')
    body = body.replace('epoch143-second-hourly-20261128-v1', 'epoch143-third-hourly-20261128-v1')
    body = body.replace('horizon143-second-hourly-v2', 'horizon143-third-hourly-v1')
    body = body.replace('horizon-qualify-143-second-hourly-20261128-v2', 'horizon-qualify-143-third-hourly-20261128-v1')
    body = body.replace('horizon-guard-143-second-hourly-20261128-v5', 'horizon-guard-143-third-hourly-20261128-v1')
    body = body.replace('143-second-hourly-booking', '143-third-hourly-booking')
    body = body.replace('143-second-hourly-held-owner', '143-third-hourly-held-owner')
    body = body.replace('143-private-second-hourly-native-plan', '143-private-third-hourly-native-plan')
    body = body.replace('second_hourly143_held_ram_retry_contract', 'third_hourly143_contract')
    body = body.replace('second_hourly143_prefix', 'third_hourly143_prefix')
    body = body.replace('second interval', 'third interval').replace('V63 did not register', 'writer did not register')
    body = once(body, 'TREE = 64 << 30', 'TREE = 60 << 30')
    body = once(body, 'BASE / "guard-v2", "guard", guard_seal', 'BASE / "tools-v1", "guard", guard_seal')
    body = once(body, 'RT / "epoch143-second-hourly-20261128-v2/node-v1"', 'BASE / "node-v1"')
    body = once(body, 'for item in ("prefix_acceptance", "native_terminal"):',
                'for item in ("prefix_acceptance", "prefix_acceptance_original", "source_packet", "prior_compute_return"):')
    start = body.index('    booking["failed_second_hourly"]')
    stop = body.index('    enrollment(booking)', start)
    body = body[:start] + body[stop:]
    start = body.index('def checked_roster(')
    stop = body.index('def enrollment(', start)
    body = body[:start] + '''def checked_roster(booking, *, held=None):
    entry = "whole_roster" if held else "third143_roster"
    quote = json.loads(run("/usr/bin/python3", "-IB", "-c",
                           "import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])[sys.argv[2]]()))",
                           booking["price"]["path"], entry))
    route = quote["third_hourly_143_accounting"]
    need(quote["fleet"] == booking["fleet"] and quote["writer"] == booking["writer"]
         and quote["package"] == booking["price_seal"] and not quote["resource_credit_bytes"]
         and not quote["preparation_only"] and route["charged"] and route["additional_ram"] == 36 * GIB
         and route["additional_cpu"] == 0, "third 143 quote changed its shared roster")
    if not quote["fits"] or min(quote["home_margin"], quote["ram_margin"]) <= 0:
        refusal = durable(BASE / f"THIRD_143_REFUSED_{time.time_ns()}.json", quote)
        raise ValueError(f"third 143 fit refused at {refusal['path']}, HOME {quote['home_margin']}, RAM {quote['ram_margin']} bytes")
    if held:
        owner = route["owner"]
        need(route["phase"] == "held" and owner["iid"] == held["producer_invocation_id"]
             and owner["actor"] == ref(HELD), "post-guard quote names another 143")
    else:
        need(route["phase"] == "prospective" and route["owner"] is None, "third 143 already owns the lane")
    return quote


''' + body[stop:]
    start = body.index('    runway = quote["epoch143_remaining_replay_home"]')
    stop = body.index('    booking["prestart_tree_physical_bytes"]', start)
    body = body[:start] + '''    route = quote["third_hourly_143_accounting"]
    runway = route["remaining_runway"]
    occupied = route["current_tree"]
    minimum = route["minimum_sibling_floor"]
    floor = minimum + min(GIB, quote["home_margin"] // 4)
    need(0 < occupied < TREE and runway == TREE - occupied and 0 < minimum <= floor
         and max(quote["required_home"], floor + runway) < quote["available_home"],
         "whole roster and measured third 143 runway do not fit")
''' + body[stop:]
    body = once(body, '    RECEIPTS.mkdir(mode=0o700)',
                '    need(RECEIPTS.is_dir() and not any(RECEIPTS.iterdir()), "occupied third 143 guard receipts")')
    body = once(body, 'physical["conservative_physical_bytes"] == physical["first"]["physical_bytes"] == occupied',
                'physical["conservative_physical_bytes"] == physical["first"]["physical_bytes"] and\n'
                '             0 < physical["first"]["physical_bytes"] < TREE')
    start = body.index('        need(held["epoch143_installed_guard_floor"]')
    stop = body.index('             and props(UNIT, *owner)', start)
    body = body[:start] + '''        paid = held["third_hourly_143_accounting"]
        need(paid["owner"]["floor"] == paid["minimum_sibling_floor"] == floor
             and paid["current_tree"] == physical["first"]["physical_bytes"]
             and max(held["required_home"], floor + paid["remaining_runway"]) < held["available_home"]
''' + body[stop:]
    ast.parse(body)
    return body


def derive_capture(body):
    for old, new in (('from launch_second_hourly143 import', 'from launch_third_hourly143 import'),
                     ('61_787_632', '61_794_628'), ('61_794_627', '61_801_662'),
                     ('at slot 61787631 before', 'at slot 61794627 before'),
                     ('143-second-hourly-first-protected-progress', '143-third-hourly-first-protected-progress')):
        body = once(body, old, new)
    ast.parse(body)
    return body


def stage():
    revision = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    git(REPO, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    source = Path(__file__).resolve()
    need(git(REPO, 'show', revision + ':' + str(source.relative_to(REPO))) == source.read_bytes(), 'unpublished 143 operator')
    previous = Path(PREVIOUS['path'])
    previous_capture = Path(PREVIOUS_CAPTURE['path'])
    need(reference(previous) == PREVIOUS and reference(previous_capture) == PREVIOUS_CAPTURE,
         'different sealed second 143 operator')
    stage = BASE / 'operator-third-source'
    stage.mkdir(mode=0o700)
    operator = stage / 'launch_third_hourly143.py'
    persist(operator, derive(previous.read_text()).encode())
    capture = stage / 'capture_third_hourly143.py'
    persist(capture, derive_capture(previous_capture.read_text()).encode())
    evidence = save(stage/'SOURCE.json', dict(revision=revision, predecessor=PREVIOUS,
                    predecessor_capture=PREVIOUS_CAPTURE, source=reference(source)))
    return seal(BASE/'operator-third-v1', {operator.name:(operator,0o444),
                capture.name:(capture,0o444), 'SOURCE.json':(Path(evidence['path']),0o444)}, stage/'SEAL_PLAN.json')


if __name__ == '__main__':
    need(os.geteuid() == 0 and __debug__, 'use root sealed operator preparation')
    print(json.dumps(stage()))
