"""Synthetic current E227 plus zero, one or both replacements. No reporter is imported."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import runpy
import unittest

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name('epoch231_99958116_after227_dec13')
T = SimpleNamespace(**runpy.run_path(str(PRIOR/'test_joint_review.py')))
P = SimpleNamespace(**runpy.run_path(str(HERE/'test_live.py')))
SOURCE = SimpleNamespace(**runpy.run_path(str(HERE/'evidence.py')))
J = SimpleNamespace(**T.J)
FAIL = (TypeError, AssertionError, KeyError, ValueError)


def check_fixture(count=1):
    """Use actual claim validators against synthetic current registrations and monitors."""
    old, activation, review, docs, x, read, ref = T.fixtures()
    allowed = ('231', '229')[:count]
    for e in set(activation['registrations']) - set(allowed):
        activation['registrations'].pop(e)
    current = review()
    cfg = J.install(old, activation, current)
    _, plan, sample, fleet = T.T['report'](count)
    before = P.live227()
    old[P.V7.KEY]['activation']['registration'] = cfg['live_diagnostics']['227'] = T.pin(P.V7.REG)
    cfg[P.V7.KEY]['activation']['registration'] = old[P.V7.KEY]['activation']['registration']
    cfg[P.V7.KEY]['review']['claim'] = before[4][227]
    cfg[P.V7.KEY]['review']['shared'] = []
    live, all_paths, claims, owners = (before[n] for n in (1, 3, 4, 5))
    fleet['unit_census'].update(before[6]['unit_census'])
    fleet['active'][0] = before[6]['active'][0]
    fleet['active'].append(dict(epoch=256))
    for i, row in enumerate(plan['diagnostics']):
        epoch = row['epoch']
        e = str(epoch)
        current = cfg[J.KEY]['review']['claims'][e]['claim']
        live[epoch] = all_paths[epoch] = J.PEERS[e]['REG']
        claims[epoch] = deepcopy(current)
        iid = current['invocation_id']
        row['invocation_id'] = iid
        sample['diagnostic_replays'][i]['expected_producer_invocation_id'] = iid
        fleet['diagnostics'][i]['launch_invocation_id'] = iid
        owner = fleet['active'][i + 1]['producer']
        owner.update(InvocationID=iid, MainPID=str(current['main_pid']))
        owners[epoch] = deepcopy(owner)
        fleet['unit_census'][row['unit']] = deepcopy(owner)
    J.gate(cfg, plan)
    J.fleet(cfg, plan, sample, fleet)
    return [cfg, live, {}, all_paths, claims, owners, fleet, ref, P.V7, J]


class Joint(unittest.TestCase):
    def test_before_first_and_after_second(self):
        for n in (0, 1, 2):
            args = check_fixture(n)
            cfg = args[0]
            before = deepcopy(args[:7])
            self.assertEqual(P.CHECK(*args), {212, 264, 266, 227} | set((231, 229)[:n]))
            self.assertEqual(before, args[:7])
            self.assertEqual([x['epoch'] for x in J.historical(cfg, args[6])['active']], [227, 256])
            if n == 1:
                self.assertTrue(J.registered(cfg, '231'))
                self.assertFalse(J.registered(cfg, '229'))
                self.assertIn('229', cfg['phase_notes'])
                self.assertNotIn('231', cfg['phase_notes'])

    def test_transition_missing_watcher_wrong_process_or_duplicate_owner(self):
        for n in (1, 2):
            for field in ('watcher', 'pid', 'epoch', 'claim', 'stale', 'omitted'):
                args = check_fixture(n)
                e = '231' if n == 1 else '229'
                item = args[0][J.KEY]['activation']['registrations'][e]
                if field == 'watcher':
                    item['watcher'] = T.pin('/old-watcher')
                if field == 'pid':
                    args[5][int(e)]['MainPID'] = '9999'
                if field == 'epoch':
                    args[4][int(e)]['epoch'] = 222
                if field == 'claim':
                    args[4][int(e)]['invocation_id'] = 'f'*32
                if field == 'stale':
                    args[0]['live_diagnostics'][e] = T.pin('/old-registration')
                if field == 'omitted':
                    args[0][J.KEY]['activation']['registrations'].pop(e)
                with self.subTest(n=n, field=field), self.assertRaises(FAIL):
                    P.CHECK(*args)

    def test_missing_e231_or_e229_only_rejected(self):
        a = check_fixture(2)
        for field in ('activation', 'review'):
            a[0][J.KEY][field]['registrations' if field == 'activation' else 'claims'].pop('231')
        with self.assertRaises(FAIL):
            P.CHECK(*a)

    def test_reviewed_closed_owner_retains_registration(self):
        a = check_fixture()
        a[2][231] = a[1].pop(231)
        a[5].pop(231)
        a[6]['active'].pop(1)
        P.CHECK(*a)
        a[2][231] = Path('/stale')
        with self.assertRaises(FAIL):
            P.CHECK(*a)

    def test_actual_claim_fields_have_one_external_actor_each(self):
        _, _, review, _, _, _, ref = T.fixtures()
        for e, claim in review()['claims'].items():
            actor = J.PEERS[e]['VERIFY']/'verify-private.py'
            docs, code = SOURCE.split_checked_sources(claim['evidence'], {actor}, ref)
            self.assertTrue(all(d['path'].endswith('.json') for d in docs))
            self.assertEqual(code, [ref(actor)])
            self.assertEqual(len(docs), 11 if e == '231' else 13)

    def test_exact_old_and_current_package_assets_and_foreign_file_rejections(self):
        expected = SOURCE.package_sources(J.BRIDGE)
        self.assertEqual(len(expected), 19)
        self.assertEqual(sum(p.name == 'SHA256SUMS' for p in expected), 2)
        self.assertEqual(sum(p.suffix == '.service' for p in expected), 6)
        self.assertEqual(sum(p.suffix == '.jsonl' for p in expected), 1)
        items = [T.pin(p) for p in sorted(expected)]
        scope = T.pin('/evidence/dispatch-scope.json')
        documents, files = SOURCE.split_checked_sources([scope, *items], expected, T.pin)
        self.assertEqual(documents, [scope])
        self.assertEqual(files, items)
        for changed in (items[:-1], items + [items[0]], items + [T.pin('/foreign.py')],
                        [dict(items[0], sha256='f'*64), *items[1:]], items + [T.pin('/other.service')]):
            with self.assertRaises(FAIL):
                SOURCE.split_checked_sources(changed, expected, T.pin)


if __name__ == '__main__':
    unittest.main()
