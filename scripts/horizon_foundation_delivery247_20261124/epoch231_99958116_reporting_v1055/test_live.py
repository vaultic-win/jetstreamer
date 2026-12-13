"""Inert checks of current membership and hash-bound controller evidence."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import runpy
import unittest

HERE = Path(__file__).resolve().parent
V7 = SimpleNamespace(**runpy.run_path(str(HERE.with_name('epoch227_98265248_reporting_v7')/'report.py')))
CHECK = runpy.run_path(str(HERE/'membership.py'))['checked_replays_after227']
SUPPORT = SimpleNamespace(**runpy.run_path(str(HERE/'operator_evidence.py')))
FAIL = (KeyError, ValueError, AssertionError, TypeError)


def live227():
    claim = dict(epoch=227, unit=V7.PRODUCER, invocation_id='7'*32, main_pid=314)
    registration = V7.pin(V7.REG, 'a'*64)
    config = {V7.KEY: dict(activation=dict(registration=registration), review=dict(claim=deepcopy(claim))),
              'live_diagnostics': {'227': registration}}
    owner = dict(Id=V7.PRODUCER, InvocationID=claim['invocation_id'], MainPID='314',
                 ActiveState='active', SubState='running', NRestarts='0')
    fleet = dict(active=[dict(epoch=227, producer=deepcopy(owner), launch_receipt=str(V7.REG),
                              launch_receipt_sha256='a'*64), dict(epoch=256)],
                 unit_census={V7.PRODUCER: deepcopy(owner)}, capacity=dict(retained=5))
    return [config, {227: V7.REG}, {}, {227: V7.REG}, {227: claim}, {227: owner}, fleet,
            lambda p: V7.pin(p, 'a'*64), V7]


def operator():
    base = SUPPORT.CONTROLLER_DIR
    seal = SUPPORT.CONTROLLER_SEAL
    refs = {name: V7.pin(base/name, h) for name, h in SUPPORT.CONTROLLER_HASHES.items()}
    plan = V7.pin(V7.PLAN, 'c104bda3b3226351f7d5a387ef5d759ec4194e79134be42ca5e63eeee1f4cd63')
    claim = dict(controller_launch=V7.pin(V7.STATE/'controller-launch.json', 'a'*64), launch_plan=plan)
    row = dict(operator_seal=seal, operator=refs['launch.py'], projector=refs['account_controller.py'], plan=plan)
    data = dict(schema='jetstreamer-sealed-deployment-receipt-v1', destination=str(base),
                sealer_sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853',
                members=[dict(name=k, mode='0444', sha256=v['sha256']) for k, v in refs.items()],
                publication_authorized=False, replay_launch_authorized=False, remote_mutations=False, r2_mutations=False)
    def lookup(r):
        if r == claim['controller_launch']:
            return row
        assert r == seal
        return data
    check = lambda: SUPPORT.controller_evidence(claim, plan, lookup, lambda p: refs[p.name])
    return check, data, row


class TestLive(unittest.TestCase):
    def test_real_owner_source_pins(self):
        directory = HERE.with_name('epoch227_98265248_after256_owner_v1')
        for name, h in SUPPORT.CONTROLLER_HASHES.items():
            self.assertEqual(h, sha256((directory/name).read_bytes()).hexdigest())
        actor = HERE.with_name('epoch227_98265248_production_v7_after266')/'verify_private.py'
        self.assertEqual(sha256(actor.read_bytes()).hexdigest(), SUPPORT.V7_WORKER)

    def test_supplement(self):
        check, data, row = operator()
        self.assertEqual(len(check()), 4)
        for key in ('operator', 'projector', 'operator_seal', 'plan'):
            prev = row[key]
            row[key] = None
            with self.assertRaises(FAIL):
                check()
            row[key] = prev
        for member in data['members']:
            original = member['sha256']
            member['sha256'] = '1'*64
            with self.assertRaises(FAIL):
                check()
            member['sha256'] = original

    def test_v7_live_or_closed(self):
        args = live227()
        before = deepcopy(args[6])
        self.assertEqual(CHECK(*args), {212, 264, 266, 227})
        self.assertEqual(before, args[6])
        args[2] = args[1]
        args[1], args[5] = {}, {}
        args[6]['active'].pop(0)
        CHECK(*args)

    def test_foreign_or_unmeasured(self):
        for target in ('owner', 'receipt', 'claim', 'duplicate', 'extra', 'missing', 'history'):
            args = live227()
            if target == 'owner':
                args[5][227]['InvocationID'] = 'b'*32
            if target == 'receipt':
                args[6]['active'][0]['launch_receipt_sha256'] = 'b'*64
            if target == 'claim':
                args[4][227]['main_pid'] = 400
            if target == 'duplicate':
                args[6]['active'].append(args[6]['active'][0])
            if target == 'extra':
                args[6]['active'].append(dict(epoch=231))
            if target == 'missing':
                args[6]['active'].pop(0)
            if target == 'history':
                args[0].pop(V7.KEY)
            with self.subTest(target=target), self.assertRaises(FAIL):
                CHECK(*args)


if __name__ == '__main__':
    unittest.main()
