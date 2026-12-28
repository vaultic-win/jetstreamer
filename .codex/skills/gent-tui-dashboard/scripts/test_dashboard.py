"""Local regression checks. No live processes or network."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch


def local(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


r = local('render')
capture = local('capture')


def header(label):
    return '╭─ ' + label + ' ' + '─' * 6 + '╮'


def table_row(*values):
    return '│   ' + '  '.join(values) + ' │'


def example():
    left = [header('1000–1122  EXECUTE'), '│ 0/123 verified   123 missing │',
            '│ ───────  0.0% │', '╰──╯', header('Projected finish'),
            '│ 12 │ ▁▂▃█ │', '│  0 │ ▂▃██ │', '╰──╯']
    right = [header('Disk used · 37.3%'), '│ ■ Coordinator 1GB │', '│ █▓▒ │',
             '│ Coordinator breakdown │', '│ JET files ━── 2GB 33.3% │', '│ │', '│ │', '╰──╯']
    top = ['1000–tip · Mainnet', 'Route execution enabled']
    top.extend(a.ljust(52) + b for a, b in zip(left, right))
    top.extend(['Host  4s / 1m', '1 Lanes  2 Entire plan  3 Storage  4 Repairs  5 Forecast history'])
    return [top + [header(f'{v} · 0'), '│ Epoch  State │', '│ No work │', '╰──╯', ' 0/0']
            for v in r.VIEWS]


def restore_example():
    frames = example()
    # Wide TUI columns, including the complete 16-character stage.
    widths = (5, 7, 16, 7, 7, 7, 7, 8, 7, 7, 7, 7, 7, 9, 9, 60)

    def row(*values):
        return '│   ' + ' '.join(v.ljust(w) for v, w in zip(values, widths)) + '│'

    cols = 'Epoch State Stage Elapsed ETA Disk RAM Snapshot .jet .car JET:CAR Anon File TPS Slots/s Progress'
    frames[0][-7:] = [
        '  Host  4s / 1m   CPU 12.4%   RAM 91.0%  455.0GB / 500.0GB   I/O PSI 60s 90.5%  ━━━─',
        '  Forecast 4 slots   Target 6',
        '  2 active   1.6TB after reserves',
        '1 Lanes  2 Entire plan  3 Storage  4 Repairs  5 Forecast history',
        header('Lanes · 2 active'), row(*cols.split()),
        row('1000', 'Run', 'Restore snapshot', '3m 44s', '—', '124GB', '20GB', '108.3GB',
            *['—']*7, 'W 169MB/s R 36MB/s  dev-temp06  PID 2188'),
        row('1001', 'Run', 'Starting replay', '2s', *['—']*11, 'Awaiting first slot  host  PID 2189'),
        '╰──╯', ' 1/2',
    ]
    return frames


class Tests(unittest.TestCase):
    def test_tabs_and_freshness(self):
        for age in (30, 900, 901, None):
            html = r.render(example(), dict(generation=9, captured=10000, disk_age=age))
            self.assertEqual(html.count('<main '), 5)
            self.assertIn('<svg', html)
            self.assertIn('/ 123 verified', html)
            self.assertEqual('37.3%' in html, age in (30, 900))
            self.assertNotIn('<script', html)

    def test_unresolved_inventory(self):
        import sqlite3
        import json
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table epochs(epoch integer, data text)')
        for epoch, state in enumerate(['missing','archive-only','ready-pair','ready-pair','sidecar-only','unknown/private'], 1000):
            db.execute('insert into epochs values (?,?)', (epoch, json.dumps(dict(
                inventory=state, phase='ready_pair', held=epoch == 1003))))
        cases = capture.unresolved(db, dict(revision=1, ranges=[[1000,1002]], carry=[]))
        self.assertEqual(cases, [[1001,'archive-only']])
        self.assertEqual(capture.unresolved(db, dict(revision=1, ranges=[[1000,1002]], carry=[1003]))[-1], [1003,'ready-pair'])
        self.assertEqual(capture.unresolved(db, None)[-1], [1005,'unknown'])
        frames = example()
        for frame in frames:
            frame[3] = frame[3].replace('123 missing', '122 missing   1 unresolved').replace(' '*21, ' '*6, 1)
        facts = dict(generation=9,captured=10000,disk_age=12,unresolved=cases)
        self.assertIn('<b>E1001</b> · Archive present · missing .jet.sha256 marker',r.render(frames,facts))
        self.assertIn('<tr class="issue">', r.table(['Ln','Epoch','State'],[['1','1001','Recheck']],{'1001'}))
        for broken in [[],[[1001,'<script>']],[[True,'unknown']],cases*2]:
            with self.assertRaises(ValueError):
                r.render(frames, dict(facts,unresolved=broken))

    def test_data(self):
        self.assertEqual(r.safe('sender <a> & hash'), 'sender &lt;a&gt; &amp; hash')
        for secret in ('https://test', 'access_key=value', 'Bearer example', '/home/example'):
            self.assertEqual(r.safe(secret), '—')
        self.assertEqual(r.safe('dev-temp06 PID 123'), 'dev-temp06 PID 123')
        self.assertEqual(r.safe('a'*64), 'a'*64)
        self.assertEqual(r.safe('Passed ~127,008,028 PID 22'), 'Passed ~127,008,028 PID 22')
        for text in ('~123/file', '~1234abc', '~1.3% /home/demo', '~2% token=abc'):
            self.assertEqual(r.safe(text), '—')

    def test_repairs_require_matching_current_evidence(self):
        import sqlite3
        import json
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE tickets (id, epoch, result);
            CREATE TABLE settings (k, v);
            CREATE TABLE epochs (epoch, data);
            CREATE TABLE effects (id, epoch, kind, result);
            CREATE TABLE evidence (epoch, kind, data);
            INSERT INTO tickets VALUES ('t', 290, NULL), ('old', 290, 'closed');
            INSERT INTO epochs VALUES (290, '{}');
            INSERT INTO settings VALUES ('lane-agent:t', '{}');
        """)
        agent = dict(turns=5, status='continuing', generation=None, context='match')
        db.execute("UPDATE settings SET v=?", (json.dumps(agent),))
        reply = dict(role='agent', epoch=290, coordinator='continuing', turn=5,
                     context='match', reply=dict(goal_status='blocked', comments='private'))
        def record(**changes):
            raw = json.dumps(dict(body=dict(message=dict(reply, **changes))))
            db.execute("INSERT INTO evidence VALUES(290,'lane_conversation_v1',?)", (raw,))

        for edit in (dict(turn=4), dict(context='old'), dict(epoch=291), dict(role='controller'),
                     dict(coordinator='rejected'), dict(reply=dict(goal_status='in_progress'))):
            record(**edit)
            self.assertEqual(capture.repairs(db, 17), [[290, 'open', False]])
        record()
        self.assertEqual(capture.repairs(db, 17), [[290, 'blocked', False]])
        agent.update(status='working', generation=17)
        db.execute("UPDATE settings SET v=?", (json.dumps(agent),))
        self.assertEqual(capture.repairs(db, 17), [[290, 'thinking', True]])
        self.assertEqual(capture.repairs(db, 18), [[290, 'open', False]])
        row = json.dumps(dict(operation='op', owner=dict(matched=True)))
        db.execute("UPDATE epochs SET data=?", (row,))
        db.execute("INSERT INTO effects VALUES('op',290,'diagnostic',NULL)")
        self.assertEqual(capture.repairs(db, 17), [[290, 'diag', True]])
        db.execute("UPDATE effects SET result='drained'")
        self.assertEqual(capture.repairs(db, 18), [[290, 'open', False]])

    def test_ticket_labels_and_turn_overlap(self):
        frames = example()
        def row(*cells):
            return table_row(*(s.ljust(20) for s in cells))
        frames[3][-5:] = [
            header('Repairs · 5 · 3 open tickets'),
            row('Epoch', 'State', 'Repair', 'Timing', 'Agent activity'),
            row('290', 'Diag', 'Diagnostic replay', 'Agent working', 'Review'),
            row('298', 'Fix', 'Repair', 'Agent continuing', 'Awaiting evidence'),
            row('300', 'Fix', 'Repair', 'Agent working', 'Analysis'),
            row('228', 'Past', 'Reviewed', 'Analysis only', ''),
            row('231', 'Check', 'Retry', 'Retry pending', ''), '╰──╯', ' 1/5']
        facts = dict(generation=17, captured=10, disk_age=None, disk_partial=True,
                     repairs=[[290,'diag',True],[298,'blocked',False],[300,'thinking',True]])
        page = r.render(frames, facts)
        self.assertIn('Partial disk scan', page)
        self.assertIn('Current disk inventory unavailable', page)
        self.assertEqual(page.count('3 open repair tickets'), 1)
        self.assertIn('2 agents active', page)
        self.assertIn('1 analyzing', page)
        self.assertIn('1 replaying', page)
        self.assertIn('1 blocked', page)
        self.assertIn('>Replaying</span> <span class="tag thinking">Analyzing', page)
        self.assertIn('Last turn blocked', page)
        self.assertNotIn('Agent continuing', page)
        self.assertIn('Hide reviewed', page)
        self.assertIn('Retry pending', page)
        for edit in ([290, 'blocked', False], [290, 'diag', 1], [290, '<img>', False],
                     [298, 'blocked', False], [277, 'thinking', True]):
            with self.assertRaises(ValueError):
                r.render(frames, dict(facts, repairs=[edit] + facts['repairs'][1:]))

    def test_passed_replay_keeps_its_ticket_and_agent(self):
        frames = restore_example()
        def row(*cells):
            return table_row(*(s.ljust(20) for s in cells))
        frames[3][-5:] = [
            header('Repairs · 2 · 2 open tickets'),
            row('Epoch', 'State', 'Repair', 'Timing', 'Agent activity'),
            row('1000', 'Diag', 'Diagnostic replay', 'Slot 432,000,022', 'Review'),
            row('1001', 'Diag', 'Diagnostic replay', 'Slot 432,450,012', 'Prior stop'),
            '╰──╯', ' 1/2']
        frame = frames[0]
        start = frame[-5].index('Progress')
        for i, word in ((-4, 'Passed'), (-3, 'Prior')):
            frame[i] = (frame[i][:start].replace('Run    ', 'Diag   ')
                        .replace('Restore snapshot', 'Diagnostic repl…')
                        .replace('Starting replay ', 'Diagnostic repl…') +
                        '━━|── 37.5%  Slot 432,000,023  ' + word + ' 432,000,012  PID 17│')
        tickets = [[1000, 'diag', True], [1001, 'diag', False]]
        states = r.ticket_labels(tickets, frames[3], frame)
        self.assertEqual(states, {'1000': ('passed', True), '1001': ('diag', False)})
        page = r.render(frames, dict(generation=1, captured=10, disk_age=None, repairs=tickets))
        self.assertIn('dot a"></i>1000', page)
        self.assertIn('dot y"></i>1001', page)
        self.assertIn('tag passed">Diagnostic replay', page)
        self.assertIn('tag diag">Diagnostic replay', page)
        self.assertIn('class="a" style="width:37.50%"', page)
        self.assertIn('class="y" style="width:37.50%"', page)
        self.assertEqual(page.count('class="tick" style="left:50.00%"'), 2)
        self.assertNotIn('━━|──', page)
        self.assertIn('tag passed">Replaying</span> <span class="tag thinking">Analyzing', page)
        self.assertIn('2 replaying', page)
        self.assertIn('1 agent active', page)
        plan = r.table(['Ln', 'Epoch', 'State'], [['01', '1000', 'Diagnostic repl…']], states=states)
        self.assertIn('tag passed">Replaying', plan)
        self.assertIn('tag passed">1 replaying', r.repair_summary({'1000': states['1000']}))
        # This is a presentation choice, never a state the capture can assert.
        with self.assertRaises(ValueError):
            r.ticket_labels([[1000, 'passed', False], tickets[1]], frames[3], frame)

    def test_only_the_active_diagnostic_marker_changes_color(self):
        frame = restore_example()[0]
        start = frame[-5].index('Progress')
        prefix = frame[-4][:start].replace('Run    ', 'Diag   ').replace('Restore snapshot', 'Diagnostic repl…')
        frame[-4] = prefix + '━━|── 20%  Slot 433  Passed 432  PID 42│'
        self.assertEqual(r.passed_diagnostics(frame), {'1000'})
        for old, new in [('Passed', 'Prior'), ('Passed', 'Reproduced'), ('Passed 432', 'Passed ~432'),
                         ('432', '432…'),
                         ('Diag ', 'Run  '), ('━━|──', '━━━━━'), ('Diag ', 'Agent')]:
            with self.subTest(change=new):
                altered = frame.copy()
                altered[-4] = frame[-4].replace(old, new)
                self.assertFalse(r.passed_diagnostics(altered))
        self.assertFalse(r.passed_diagnostics(example()[0]))

    def test_waiting_and_plan_badges(self):
        labels = {'290': ('blocked', False)}
        line = table_row('290', 'Fix', 'Repair', 'Recheck in 5m')
        for body in (r.lanes(table_row('Epoch', 'State'), [line], states=labels),
                     r.table(['Ln', 'Epoch', 'State'], [['01', '290', 'Repair']], states=labels)):
            self.assertIn('class="tag blocked">Blocked', body)
        self.assertEqual(r.repair_summary({}), '')

    def test_progress(self):
        label = '15.7GB / 108.3GB read  dev-temp06  PID 123'
        cols = 'Epoch State Stage Elapsed ETA Disk RAM Snapshot .car .jet Ratio Anon File TPS Slots/s Progress'.split()
        data = ['1000', 'Run', 'Check snapshot'] + ['—']*12
        html = r.lane_table(cols, [data + [label]])
        self.assertIn('15.7GB / 108.3GB read', html)
        self.assertIn('dev-temp06 PID 123', html)
        self.assertNotIn('width:', html)
        text = r.lane_table(cols, [data + ['━━──  42.1%  host  PID 123']])
        self.assertIn('width:42.10%', text)
        self.assertIn('host PID 123', text)
        self.assertNotIn('━━', text)

    def test_previous_failure_is_a_tick_and_not_the_fill(self):
        cols = 'Epoch State Stage Elapsed ETA Disk RAM Snapshot .car .jet Ratio Anon File TPS Slots/s Progress'.split()
        row = ['298', 'Run', 'Generate'] + ['—'] * 12
        for cells, left in [('|────', '10.00'), ('━━|──', '50.00'), ('━━━━|', '90.00'),
                            ('━|───────────────────', '7.14')]:
            with self.subTest(cells=cells):
                detail = '12.1%  Slot 128,788,159  Passed 128,766,079  PID 705162'
                html = r.lane_table(cols, [row + [cells + ' ' + detail]])
                self.assertIn('class="a" style="width:12.10%"', html)
                self.assertIn(f'class="tick" style="left:{left}%"', html)
                self.assertIn('<b>12.1%</b>', html)
                self.assertIn(r.safe(detail), html)
                self.assertNotRegex(html, '[━─|]')

    def test_percent_is_required_even_with_a_marker(self):
        for value in ['──|──  Warmup  Prior 432  PID 1', '━|──  Slot 123', '──|──',
                      'I/O pending  Lane PSI 60s 90%', 'W 5MB/s  Lane PSI 60s 50%',
                      '──|──  101%', '━|──  2.4.6%', '10GB / 90GB read']:
            with self.subTest(value=value):
                text = r.lane_progress('Restore snapshot', value)
                self.assertNotIn('class="bar"', text)
                self.assertNotRegex(text, '[━─|]')
        estimate = r.lane_progress('Public playback', '━━━━─ ~92.7% est · public playback')
        self.assertIn('width:92.70%', estimate)
        self.assertIn('~92.7%', estimate)
        self.assertNotIn('class="tick"', estimate)
        self.assertIn('class="bar"', r.lane_progress('Warm up', '|──── 0.0%'))
        self.assertIn('width:100.00%', r.lane_progress('Generate', '100%'))

    def test_restore_and_host_gauge(self):
        html = r.render(restore_example(), dict(generation=9, captured=10000, disk_age=1))
        strip = html.split('<div class="strip psi">')[1].split('<div class="tools">')[0]
        self.assertEqual(strip.count('class="big"'), 5)
        self.assertEqual(strip.count('class="bar"'), 3)
        for text in ('4s / 1m', '455.0GB / 500.0GB', 'I/O pressure', '90.5%', 'PSI 60s',
                     'width:90.50%', '2 / 4', 'Target 6', '1.6TB'):
            self.assertIn(text, strip)
        self.assertIn('at least one task stalled on I/O', html)
        lanes = html.split('<main id="p1">')[1].split('</main>')[0]
        active, starting = lanes.split('<details class="lane">')[1:]
        summary, rest = active.split('</summary>')
        for text in ('1000', 'Restore snapshot', 'W 169MB/s', 'R 36MB/s', '<span>—</span>'):
            self.assertIn(text, summary)
        self.assertNotIn('PID', summary)
        self.assertNotIn('class="bar"', lanes)
        self.assertIn('W 169MB/s R 36MB/s dev-temp06 PID 2188', rest)
        self.assertIn('Starting replay', starting)
        self.assertIn('Awaiting first slot', starting)

    def test_partial_and_legacy_samples(self):
        legacy = 'Host 1m   CPU —   RAM —'
        self.assertNotIn('I/O pressure', r.resources([legacy, 'Route I/O PSI 60s 90.5%']))
        missing = r.resources([legacy + '   I/O PSI 60s —'])
        self.assertIn('I/O pressure</small><b class="big">—', missing)
        self.assertNotIn('class="bar"', missing)
        for value in ('0.0%', '100.0%'):
            html = r.resources([legacy + '   I/O PSI 60s ' + value])
            self.assertIn('class="big">' + value, html)
            self.assertEqual(html.count('class="bar"'), 1)
        with self.assertRaises(ValueError):
            r.resources([legacy + '   I/O PSI 60s 100.1%'])
        for progress in ('W 0B/s', 'R 7.2GB/s', 'I/O pending', 'Stale', '—'):
            label = r.lane_progress('Restore snapshot', progress + '  host  PID 1')
            self.assertIn(progress, label)
            self.assertNotIn('host', label)
        self.assertNotIn('<img>', r.lane_progress('Restore snapshot', 'W <img> R 0B/s'))

    def test_web_filters(self):
        cols = ['Ln', 'Epoch', 'State']
        rows = [['01', '201', 'Generate'], ['—', '202', 'Verified']]
        self.assertEqual(r.table(cols, rows).count('class="past"'), 1)
        self.assertIn('46.5%', r.disk(['Disk used · 46.5%', 'Coordinator 3TB 30%', 'Other 1TB 16.5%', 'Free 2TB 53.5%']))

    def test_lanes(self):
        for ratio in ('CAR:JET', 'JET:CAR'):
            fields = f'Epoch State Stage Elapsed ETA Disk RAM Snapshot .car .jet {ratio} Anon File TPS Slots/s Progress'
            names = fields.split()
            values = '1000 Run Generate 1d — 2GB 1GB 15GB 20GB 2GB 0.1x 1GB 2GB 79 1.3 15.5%'.split()
            html = r.lanes(table_row(*(c.ljust(10) for c in names)),
                           [table_row(*(v.ljust(10) for v in values)),
                            '│ ─ Waiting & repair ─── │', '│   1001  Wait │'])
            for field in (ratio, '15.5%', 'Waiting &amp; repair', '1001'):
                self.assertIn(field, html)

    def test_waiting_repair_preview(self):
        frames = example()
        rows = [table_row('1000', 'Fix', 'Repair', 'Recheck in 4m 31s')]
        rows += [table_row(str(epoch), 'Wait', 'Reconcile', 'Add epoch to approved assignment')
                 for epoch in range(1001, 1123)]
        frames[0][-5:] = [header('Lanes · 0 active · Waiting & repair'),
                          table_row('Epoch', 'State', 'Stage', 'Elapsed / ETA / Next step'),
                          *rows, '╰──╯', ' 1/123']
        html = r.render(frames, dict(generation=9, captured=1, disk_age=1))
        lanes = html.split('<main id="p1">')[1].split('</main>')[0]
        preview, rest = lanes.split('<details class="group fold">')
        self.assertIn('Waiting &amp; repair', preview)
        self.assertIn('Epoch State Stage Elapsed / ETA / Next step', preview)
        self.assertIn('Show 113 more lanes', rest)
        self.assertIn('Show first 10', rest)
        self.assertTrue(rest.endswith('</details></article>'))
        for section, jobs in ((preview, rows[:10]), (rest, rows[10:])):
            start = 0
            for line in jobs:
                job = r.norm(line)
                self.assertEqual(lanes.count(job), 1)
                start = section.index(job, start) + len(job)
        self.assertNotIn('<script', html)
        self.assertLessEqual(len(html.encode()), r.LIMIT)

    def test_lane_preview_threshold_and_filters(self):
        fields = table_row('Epoch', 'State', 'Stage')
        rows = [table_row(str(i), 'Wait', 'Reconcile') for i in range(11)]
        for size in (0, 1, 9, 10):
            self.assertNotIn('<details', r.lanes(fields, rows[:size]))
        html = r.lanes(fields, rows + [table_row('11', 'Wait', '<img>')])
        self.assertIn('Show 2 more lanes', html)
        self.assertIn('&lt;img&gt;', html)
        self.assertIn('Show 1 more lane</span>', r.lanes(fields, rows))
        for cols, status in [(['Ln', 'Epoch', 'State'], 'Verified'),
                             (['Epoch', 'Kind', 'State'], 'retired'),
                             (['Epoch', 'State', 'Stage'], 'Reviewed')]:
            data = [['1', '2', status]] * 10 + [['1', '3', 'Remaining']]
            table = r.table(cols, data)
            self.assertEqual(table.count('class="past"'), 10)
            self.assertIn('<tr><td>1<td>3<td>Remaining', table)
            self.assertNotIn('<details', table)

    def test_active_preview_keeps_totals_groups_and_individual_details(self):
        frames = restore_example()
        first, second = frames[0][-4:-2]
        rows = [first.replace('2188', str(3000 + i)) for i in range(10)]
        frames[0][-6:] = [header('Lanes · 11 active'), frames[0][-5], *rows, second,
                          table_row('Total'.ljust(205)), '│ ─ Waiting & repair ─── │',
                          '│   1002  Wait │', '╰──╯', ' 1/12']
        html = r.render(frames, dict(generation=9, captured=1, disk_age=1))
        lanes = html.split('<main id="p1">')[1].split('</main>')[0]
        preview, rest = lanes.split('<details class="group fold">')
        self.assertEqual(preview.count('<details class="lane">'), 10)
        more, total = rest.split('<details class="lane total">')
        self.assertIn('Show 1 more active lane</span>', more)
        self.assertIn('<details class="lane">', more)
        self.assertIn('PID 2189', more)
        self.assertTrue(more.endswith('</details></details>'))
        self.assertIn('<details class="group"><summary>Waiting &amp; repair', total)
        self.assertIn('1002', total)

    def test_history_and_card_size(self):
        frames = restore_example()
        cols = ['Rev', 'Measured', 'Finish', 'Change', 'P10', 'P90', 'Constraint']
        def row(*cells):
            return table_row(*(s.ljust(24) for s in cells))
        rows = [row(str(i), 'Dec 22 1:00 PM EST', '2027-01-10 2:00 AM EST', '4m later',
                    '2027-01-09 3:00 AM EST', '2027-01-16 4:00 PM EST', 'RAM')
                for i in range(700, 0, -1)]
        frames[4][-4:] = [row(*cols), *rows, '╰──╯', ' 1/700']
        html = r.render(frames, dict(generation=9, captured=1, disk_age=1))
        self.assertIn('13:00', html)
        self.assertIn('P90 2027-01-16 EST', html)
        self.assertIn('16:00', html)
        self.assertIn('Constraint · RAM', html)
        self.assertIn('Restore snapshot', html)
        self.assertIn('90.5%', html)
        self.assertLessEqual(len(html.encode()), r.LIMIT)
        frames[4][-3:-2] = [row('1', '—', '—', '—', '—', '—', 'Disk')]
        html = r.render(frames, dict(generation=9, captured=1, disk_age=1))
        self.assertIn('Showing ', html)
        self.assertIn('of 700 rows', html)

    def test_capture_only_sends_tab_numbers(self):
        actions = []
        def call(args, **kw):
            actions.append(args)
            if 'capture-pane' in args:
                tab = int(actions[-2][-1])
                return capture.subprocess.CompletedProcess(args, 0, '\n'.join(example()[tab-1]))
            return capture.subprocess.CompletedProcess(args, 0, '')
        with patch.object(capture.subprocess, 'run', call), patch.object(capture.time, 'sleep'):
            self.assertEqual(len(capture.views(Path('/test'), Path('/data'))), 5)
        self.assertEqual([a[-1] for a in actions if 'send-keys' in a], list('23451'))
        self.assertTrue(all('-S' in a and a[4] == actions[0][4] for a in actions))
        self.assertIn('kill-session', actions[-1])


if __name__ == '__main__':
    unittest.main()
