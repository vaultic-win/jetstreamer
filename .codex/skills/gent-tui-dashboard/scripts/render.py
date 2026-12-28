"""Render the five read-only generation-supervisor views for a Gent card."""
import argparse
import datetime as dt
from html import escape
import json
from pathlib import Path
import re
import time

VIEWS = ('Lanes', 'Entire plan', 'Storage', 'Repairs', 'Forecast history')
LIMIT = 65536
LANE_PREVIEW = 10
GLYPHS = ' ▁▂▃▄▅▆▇█'
PRIVATE = re.compile(
    r'(?i)(?:[a-z]+://|(?:^|\s)[/~][\w.]|[\w.]+@[\w.]|ya29\.|x-amz-|'
    r'authorization:|api.key=|(?:passw|credential=|secret|token=|bearer |private.key|access.key)|'
    r'[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069])'
)


def norm(s):
    return ' '.join(s.strip(' ╭─╮╰╯│▶').split())


def safe(s):
    # A tilde is also the TUI's approximation sign. Exempt numbers only,
    # never a path, a control character or any surrounding free text.
    if '~' in s and not PRIVATE.search(re.sub(r'(?<!\S)~(?=\d[\d,.]*%?(?:\s|$))', '', s)):
        return escape(' '.join(s.split()))
    return '—' if PRIVATE.search(s) else escape(' '.join(s.split()))


def bar(parts, big=False, tick=None):
    segments = ''.join(f'<i class="{c}" style="width:{min(100, max(0, p)):.2f}%"></i>'
                       for c, p in parts if p)
    if tick is not None:
        segments += f'<span class="tick" style="left:{tick:.2f}%" title="Previous stop"></span>'
    return f'<div class="bar{" track" if big else ""}" aria-hidden="true">{segments}</div>'


def match(pattern, text, default='—'):
    m = re.search(pattern, text)
    return m[1] if m else default


def dot(c):
    return f'<i class="dot {c}"></i>'


def more(label, text):
    return f'<details class="dim"><summary>{safe(label)}</summary>{safe(text)}</details>'


def chart(rows):
    heights = [sum(GLYPHS.index(g) for g in col)
               for col in zip(*(s.split('│', 1)[1] for s in rows))]
    while len(heights) > 1 and heights[-1] == 0:
        heights.pop()
    height = len(rows) * 8
    path = 'M0 ' + str(height) + ''.join(f'V{height-h}h1' for h in heights)
    top = safe(rows[0].split('│')[0])
    return (f'<div class="chart"><aside>{top}<span>0</span></aside>'
            f'<svg viewBox="0 0 {len(heights)} {height}" preserveAspectRatio="none" '
            f'role="img" aria-label="Projected deliveries from 0 to {top}">'
            '<defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".32"/>'
            '<stop offset="1" stop-color="currentColor" stop-opacity=".02"/></linearGradient></defs>'
            f'<path d="{path}V{height}H0Z" fill="url(#fill)"/>'
            f'<path d="{path}" fill="none" vector-effect="non-scaling-stroke" stroke="currentColor" '
            'stroke-linejoin="round" stroke-width="2"/></svg></div>')


def short_date(value):
    try:
        return dt.date.fromisoformat(value).strftime('%b %-d')
    except ValueError:
        return value


def forecast(block):
    raw = ' '.join(norm(s) for s in block)
    dates = dict(re.findall(r'P(10|50|90) (\d{4}-\d\d-\d\d [\d:]+ [AP]M [A-Z]+)', raw))
    tag = 'Conditional' if 'conditional' in raw else 'Projection'
    html = ('<div class="sep row"><h2>Projected finish</h2>'
            f'<span class="count">{tag}</span></div>')
    if '50' in dates:
        day, clock = dates['50'].split(' ', 1)
        html += f'<div class="big">{short_date(day)}, {day[:4]} <small>{clock} · P50</small></div>'
    else:
        html += f'<p>{safe(norm(block[0]))}</p>'
    series, ticks, note = [], [], []
    for line in block[1:]:
        s = line[1:-1].strip()
        if '│' in s and set(s.split('│', 1)[1]) <= set(GLYPHS):
            series.append(line[1:-1])
        elif s.startswith('Date '):
            ticks = s.split()[1:]
        elif s:
            note.append(norm(s))
    if series:
        html += chart(series)
        html += '<div class="row axis">' + ''.join(f'<span>{safe(short_date(t))}</span>' for t in ticks) + '</div>'
    milestones = re.findall(r'([A-Z][a-z]{2} \d+|\d{4}-\d{2}-\d{2}) \+(\d+)', raw)
    if milestones:
        html += '<div class="periods">' + ''.join(
            f'<div><small>To {short_date(day)}</small><b>+{amount}</b></div>'
            for day, amount in milestones) + '</div>'
    if note:
        label = (' · '.join('P'+k+' '+short_date(dates[k][:10]) for k in ('10','90') if k in dates)
                 or 'Forecast details')
        html += more(label, ' · '.join([f'P{k} {v}' for k, v in dates.items() if k!='50'] + note))
    return html


def disk(block):
    title = norm(block[0])
    raw = ' '.join(norm(s) for s in block)
    used = match(r'Disk used · ([\d.]+%)', title)
    capacity = match(r'Usable (\S+)', raw)
    age = match(r'As of ([\d:]+ [AP]M \w+)', raw)
    html = ('<div class="card"><div class="row"><h2>Disk usage</h2>'
            f'<small>{safe(capacity)} usable · {safe(age)}</small></div>')
    totals = re.findall(r'(Coordinator|Other|Free) (\S+) (<?[\d.]+%)', raw)
    if len(totals) == 3:
        stops, labels, pos = [], [], 0
        for (name, amount, pct), color in zip(totals, 'bcg'):
            old = pos
            pos += float(pct.strip('<%'))
            stops.append(f'var(--{color}) {old:.1f}% {pos:.1f}%')
            labels.append(f'<div class="leg"><span>{dot(color)}{name}</span><b>{safe(amount)}</b><small>{pct}</small></div>')
        html += (f'<div class="usage"><div class="ring" style="background:conic-gradient({",".join(stops)})">'
                 f'<div><b class="big">{safe(used)}</b><small>used</small></div></div>'
                 f'<div>{"".join(labels)}</div></div>')
    else:
        html += f'<p>{safe(title)}</p>'
    colors = iter('bacgyb')
    html += '<h3 class="sep">Coordinator breakdown</h3>'
    for line in block:
        s = line[1:-1].strip()
        if not re.search('[━─]{2}', s) or s.startswith('─') or s.startswith('━'):
            continue
        label, amount = re.split('[━─]+', s, maxsplit=1)
        parts = amount.split()
        if len(parts) != 2 or not parts[1].endswith('%'):
            continue
        track = bar([(next(colors, 'a'), float(parts[1].strip('<%')))])
        html += (f'<div class="part"><span>{safe(label)}</span>{track}'
                 f'<b>{safe(parts[0])}</b><small>{safe(parts[1])}</small></div>')
    reserve = match(r'(Reserved \S+ \([^)]+\))', raw, '')
    if reserve:
        html += f'<div class="row sep"><h3>Free space</h3><small>{safe(reserve)}</small></div>'
        for line in reversed(block):
            s = line[1:-1].strip()
            if s and set(s) <= set('█▓▒ '):
                html += bar([(c, 100*s.count(k)/len(s)) for c, k in zip('byg', '█▓▒')], True)
                break
        html += '<div class="row dim">'
        for name, c in zip(('Growth', 'Safety', 'Available'), 'byg'):
            amount = match(name + r' (\S+)', raw)
            html += f'<span>{dot(c)}{name} {safe(amount)}</span>'
        html += '</div>'
    return html + '</div>'


def resources(lines, legend=''):
    lines = [norm(s) for s in lines]
    full = ' '.join(lines)
    host = next((s for s in lines if s.startswith('Host ')), '')
    cpu = match(r'CPU ([\d.]+%)', host)
    ram = match(r'RAM ([\d.]+%)', host)
    # The kernel's avg60 is independent of the viewer's CPU/RAM sample window.
    psi = re.search(r'\bI/O PSI 60s (—|\d+(?:\.\d+)?%)(?=\s|[━─█]|$)', host)
    slots = match(r'Forecast (\d+) slot', full)
    n = match(r'(\d+) active', full)
    cells = [
        ('CPU', cpu, match(r'Host (.*?) CPU', host), 'b'),
        ('RAM', ram, match(r'RAM [\d.]+% (\S+ / \S+)', host), 'c'),
    ]
    if psi:
        if psi[1] != '—' and float(psi[1][:-1]) > 100:
            raise ValueError('invalid host I/O pressure')
        cells.append(('I/O pressure', psi[1], 'PSI 60s', 'y'))
        full += ' · I/O pressure is the percentage of time at least one task stalled on I/O over 60 seconds.'
    cells += [
        ('Active lanes', n + ' / ' + slots, 'Target ' + match(r'Target (\d+)', full), 'a'),
        ('After reserves', match(r'(\S+) after reserves', full), 'Disk available', 'g'),
    ]
    html = '<div class="strip psi">' if psi else '<div class="strip">'
    for name, value, caption, color in cells:
        html += f'<div><small>{name}</small><b class="big">{safe(value)}</b> <small>{safe(caption)}</small>'
        if value.endswith('%'):
            html += bar([(color, float(value[:-1]))])
        html += '</div>'
    return (html + '</div><div class="tools">' + more('Host, queue and route', full)
            + legend + '<label for="compact"></label></div>')


def issues(cases, count):
    labels = {
        'archive-only': 'Archive present · missing .jet.sha256 marker',
        'sidecar-only': 'Checksum present · missing .jet archive',
        'invalid-sidecar': 'Invalid checksum marker',
        'metadata-mismatch': 'Archive and marker hashes differ',
        'ready-pair': 'Pair present · delivery pending',
        'unknown': 'Inventory unconfirmed',
    }
    if len(cases) != count or len({n for n, _ in cases}) != count:
        raise ValueError('unresolved inventory changed during capture')
    lines = []
    for n, reason in cases:
        if type(n) is not int or n <= 0 or reason not in labels:
            raise ValueError('invalid inventory detail')
        lines.append(f'<div class="issue"><b>E{n}</b> · {labels[reason]}</div>')
    if len(lines) <= 2:
        return ''.join(lines)
    return (lines[0] + f'<details><summary class="r">Show {count-1} more unresolved</summary>'
            + ''.join(lines[1:]) + '</details>')


def overview(lines, disk_current, cases=(), disk_partial=False, legend=''):
    start = next(i for i, s in enumerate(lines) if s.startswith('╭') and s.count('╭') == 2)
    x = lines[start].index('╭', 1)
    end = next(i for i, s in enumerate(lines) if s.startswith('╰') and s.count('╰') == 2)
    left = [s[:x].rstrip() for s in lines[start:end+1]]
    right = [s[x:] for s in lines[start:end+1]]
    split = next(i for i, s in enumerate(left[1:], 1) if s.startswith('╭'))
    top = ' '.join(norm(s) for s in left[:split])
    page, route = ['<input type="checkbox" id="compact" aria-label="Compact overview">'], ''
    for s in lines[:start]:
        if s.strip().startswith('Route'):
            route = norm(s)[5:]
        elif s.strip():
            page.append(f'<header>{safe(s)}</header>')
    region, _, status = norm(left[0]).partition(' ')
    page.append(f'<div class="top"><div class="card"><div class="row"><h2>Epochs {safe(region)}</h2>')
    badge = 'pill' if status == 'EXECUTE' else 'count y'
    page.append(f'<span class="{badge}">{safe(status.title())}</span></div>')
    counts = re.search(r'(\d+)/(\d+) verified', top)
    if counts:
        verified, total = counts.groups()
        pct = match(r'([\d.]+)%', top, '0')
        page.append(f'<div class="row"><div class="hero">{verified}<span> / {total} verified</span></div>'
                    f'<b class="big a">{pct}%</b></div>')
        page.append(bar([('a', float(pct))], True))
        bits = re.findall(r'\d+ (?:missing|unresolved|new landings?|left)\b', top)
        for_color = {'missing': 'y', 'unresolved': 'r'}
        page.append('<div class="row">' + ''.join(
            f'<span>{dot(for_color.get(v.split()[-1], "a"))}{v}</span>' for v in bits) + '</div>')
    else:
        page.append(f'<p>{safe(norm(left[1]))}</p>')
    page.append(issues(cases, int(match(r'(\d+) unresolved', top, '0'))))
    extra = ' · '.join(norm(s).replace(' R2 ', ' · R2 ') for s in left[1:split] if 'Owners' in s or 'R2' in s or 'stale' in s)
    page.append(f'<small>{safe(extra)}</small>')
    unavailable = ('Partial disk scan · breakdown withheld' if disk_partial
                   else 'Disk · current scan unavailable')
    page += [forecast(left[split:-1]), '</div>', disk(right) if disk_current else
             f'<div class="card">{unavailable}</div>', '</div>', resources(lines[end+1:] + [route], legend)]
    return ''.join(page)


# The TUI can replace one cell of the meter with a previous failure marker.
LANE_METER = re.compile(r'^(?=[━─|]{2,}(?: |$))([━─]*\|?[━─]*)(?: +|$)')


def lane_progress(stage, progress, color='a'):
    meter = LANE_METER.match(progress)
    tick = None
    if meter:
        cells = meter[1]
        progress = progress[meter.end():]
        if '|' in cells:
            # Keep the tick in its terminal cell. Only the printed percentage sets the fill.
            tick = 100 * (cells.index('|') + 0.5) / len(cells)
    pct = re.match(r'(~?([0-9]{1,3}(?:\.[0-9]+)?)%)(?: |$)', progress)
    if pct and float(pct[2]) <= 100:
        return bar([(color, float(pct[2]))], tick=tick) + f'<b>{pct[1]}</b>'
    if meter and not progress:
        return '—'
    label = re.split(r'  +', progress)[0]
    if stage == 'Restore snapshot':
        rate = r'(?:[\d.,]+[kMGT]?B/s|—)'
        if re.fullmatch(fr'[WR] {rate}(?: [WR] {rate})?', label):
            names = {'W': 'Write', 'R': 'Read'}
            return ' '.join(f'<span class="rate" title="{names[op]}">{op} {safe(value)}</span>'
                            for op, value in re.findall(r'([WR]) (\S+)', label))
    return safe(label)


def lane_list(entries, label='lane'):
    """Keep the first jobs visible. Only the remaining rows go inside the disclosure."""
    hidden = len(entries) - LANE_PREVIEW
    if hidden <= 0:
        return ''.join(entries)
    plural = '' if hidden == 1 else 's'
    return (''.join(entries[:LANE_PREVIEW]) + '<details class="group fold"><summary>'
            f'<span>Show {hidden} more {label}{plural}</span><span>Show first {LANE_PREVIEW}</span>'
            '</summary>' + ''.join(entries[LANE_PREVIEW:]) + '</details>')


LABELS = {'diag': 'Replaying', 'blocked': 'Blocked', 'thinking': 'Analyzing', 'open': 'Open'}


def passed_diagnostics(frame):
    """Only the active lane's TUI marker knows the applied replay position."""
    _, header, rows = frame_rows(frame, 1)
    if 'Progress' not in header:
        return set()
    start = header.index('Progress')
    passed = set()
    for line in rows:
        if line[1:-1].lstrip(' ▶').startswith(('Total', '─')):
            break
        lane = re.match(r'│[ ▶]*(\d+) +Diag +Diagnostic repl', line)
        progress = line[start:-1].strip()
        if (lane and re.match(r'[━─]*\|[━─]* [\d.]+%', progress)
                and re.search(r'  Passed \d{1,3}(?:,\d{3})*(?:  PID \d+)?$', progress)):
            passed.add(lane[1])
    return passed


def ticket_labels(tickets, frame, lanes=None):
    states = {}
    for n, label, active in tickets:
        if (type(n) is not int or n <= 0 or str(n) in states or label not in LABELS
                or type(active) is not bool or (label != 'diag' and active != (label == 'thinking'))):
            raise ValueError('invalid repair state')
        states[str(n)] = (label, active)
    if states:
        title, body, _ = view(frame, 4)
        if not isinstance(body, tuple):
            raise ValueError('missing repairs')
        shown = match(r'(\d+) open tickets?\b', title, None)
        if shown is not None and int(shown) != len(states):
            raise ValueError('open ticket count changed')
        for epoch, (label, _) in states.items():
            rows = [row for row in body[1] if row[0] == epoch and row[1] not in ('Past', 'Check')]
            if len(rows) != 1 or (rows[0][1] == 'Diag') != (label == 'diag'):
                raise ValueError('repair transition during capture')
        if lanes:
            for epoch in passed_diagnostics(lanes):
                if epoch in states and states[epoch][0] == 'diag':
                    states[epoch] = ('passed', states[epoch][1])
    return states


def tag(label, text=None):
    caption = text or LABELS['diag' if label == 'passed' else label]
    return f'<span class="tag {label}">{caption}</span>'


def badges(state):
    label, active = state
    return tag(label) + (' ' + tag('thinking') if label in ('diag', 'passed') and active else '')


def repair_summary(states):
    if not states:
        return ''
    parts = [f'<b>{len(states)} open repair ticket{"s" if len(states) != 1 else ""}</b>']
    for label, caption in LABELS.items():
        count = sum(category == label for category, _ in states.values())
        color = label
        if label == 'diag':
            # Mixed groups stay yellow until every diagnostic has passed its marker.
            color = 'diag' if count else 'passed'
            count += sum(category == 'passed' for category, _ in states.values())
        if count:
            parts.append(tag(color, f'{count} {caption.lower() if label != "open" else "other"}'))
    # A diagnostic can have an analysis turn at the same time. Don't count it twice.
    active = sum(active for _, active in states.values())
    parts.append(f'<small>{active} agent{"s" if active != 1 else ""} active</small>')
    return '<div class="repairs">' + ''.join(parts) + '</div>'


def lane_table(cols, rows, states=None):
    result = ['<div class="grid head"><b>Epoch</b><b>Stage</b><b>Progress</b><b>ETA</b>'
              '<b>Disk</b><b>RAM</b><b>TPS</b><b>Slots/s</b></div>']
    entries = []
    for row in rows:
        values = [safe(val) for val in row]
        # The details already have a graphical meter in the summary.
        values[-1] = safe(LANE_METER.sub('', row[-1]))
        total = row[0].startswith('Total')
        if total:
            result.append(lane_list(entries, 'active lane'))
            entries.clear()
            summary = (f'<details class="lane total"><summary class="line">{values[0]} · '
                       f'{values[13]} TPS · {values[14]} slots/s</summary>')
        else:
            state = values[1]
            label = (states or {}).get(row[0], (None,))[0] if state == 'Diag' else None
            color = 'a' if state == 'Run' or label == 'passed' else 'y'
            meter = lane_progress(row[2], row[-1], color if state == 'Diag' else 'a')
            stage = (tag(label, 'Diagnostic replay') if label in ('diag', 'passed') else values[2])
            summary = ('<details class="lane"><summary class="grid">'
                       f'<b>{dot(color)}{values[0]}</b><span class="b">{stage}</span>'
                       f'<span>{meter}</span>' + ''.join(f'<span>{values[i]}</span>'
                       for i in (4,5,6,13,14)) + '</summary>')
        details = ''.join(f'<div><small>{safe(cols[i])}</small>{values[i]}</div>'
                          for i in range(5 if total else 1, 16) if values[i] and i not in (2,4))
        target = result if total else entries
        target.append(summary + f'<div class="extra">{details}</div></details>')
    return ''.join(result) + lane_list(entries, 'active lane')


def filtered(cols, row):
    allowed = {'Ln': {'Verified'}, 'Kind': {'retired', 'Cleared'}, 'State': {'Reviewed'}}
    key = cols[0] if cols[0] == 'Ln' else cols[1]
    return row[2] in allowed.get(key, set())


def table(cols, rows, flagged=(), states=None):
    out = ['<table><thead><tr>', *('<th>' + safe(c) for c in cols), '</thead><tbody>']
    for row in rows:
        past = filtered(cols, row)
        marked = cols[0] == 'Ln' and row[1] in flagged
        out.append('<tr class="issue">' if marked else '<tr class="past">' if past else '<tr>')
        state = None
        if cols[:3] == ['Ln', 'Epoch', 'State']:
            state = (states or {}).get(row[1])
        elif cols[:3] == ['Epoch', 'State', 'Repair'] and row[1] not in ('Past', 'Check'):
            state = (states or {}).get(row[0])
        for i, value in enumerate(row):
            cell = safe(value)
            if state and i == 2 and (value == 'Repair' or value.startswith('Diagnostic repl')):
                cell = badges(state)
            if state and state[0] == 'blocked' and i == 3:
                cell = cell.replace('Agent continuing', 'Last turn blocked')
            out.append('<td>' + cell)
    return ''.join(out) + '</tbody></table>'


def lanes(header, lines, title='', states=None):
    def waiting(line):
        key, _, detail = line.partition(' ')
        state = (states or {}).get(key)
        if not state:
            return f'<div class="line">{safe(line)}</div>'
        body = safe(detail)
        if state[0] == 'blocked':
            body = body.replace('Agent continuing', 'Last turn blocked')
        return f'<div class="line"><b>{safe(key)}</b> {badges(state)} {body}</div>'

    cols = header[1:-1].split()
    if 'Progress' not in cols and len(cols) > 1:
        heading = f'<h2>{safe(title)}</h2>' if title else ''
        fields = f'<div class="line">{safe(norm(header))}</div>'
        return heading + fields + lane_list([waiting(norm(s)) for s in lines])
    if len(cols) != 16 or cols[-1] != 'Progress':
        raise ValueError('unexpected lane fields')
    offsets = [header.index(c) for c in cols] + [len(header)-1]
    if offsets != sorted(set(offsets)):
        raise ValueError('lane alignment changed')
    active, plain, rest = [], [], []
    group = False
    for line in lines:
        s = line[1:-1].lstrip(' ▶')
        if s.startswith('─'):
            if group:
                rest.append('</details>')
            group = True
            name = re.split(r'─{2,}', s.lstrip('─ '))[0]
            rest.append(f'<details class="group"><summary>{safe(name)}</summary>')
        elif group:
            s = re.sub(r'[─━|]{4,}', ' ', s)
            rest.append(waiting(norm(s)))
        elif s.startswith('Total') or re.match(r'^\d+ ', s):
            cells = [line[a:b].strip() for a, b in zip(offsets, offsets[1:])]
            if s.startswith('Total'):
                cells[0] = line[4:offsets[5]].strip()
            active.append(cells)
        else:
            plain.append(f'<div class="line">{safe(s)}</div>')
    if group:
        rest.append('</details>')
    return (lane_table(cols, active, states) if active else '') + lane_list(plain) + ''.join(rest)


def compact_history(cols, rows):
    """Share repeated dates, zones and constraints to fit the card without dropping rows."""
    if not rows or cols != ['Rev', 'Measured', 'Finish', 'Change', 'P10', 'P90', 'Constraint']:
        return cols, rows, ''
    note = ''
    for j in (1, 2, 4, 5):
        stamps = [re.fullmatch(r'(\w+ \d+|\d{4}-\d\d-\d\d) (\d+):(\d\d) ([AP]M) (\w+)', r[j])
                  for r in rows]
        if not all(stamps) or len({s[5] for s in stamps}) > 1:
            continue
        dates = {s[1] for s in stamps}
        if len(dates) == 1:
            prefix = stamps[0][1]
        elif all(d.startswith(stamps[0][1][:8]) and len(d) == 10 for d in dates):
            prefix = stamps[0][1][:8]
        else:
            prefix = ''
        cols[j] += f' {prefix.rstrip("-")} {stamps[0][5]}'.replace('  ', ' ')
        for row, s in zip(rows, stamps):
            h = int(s[2]) % 12 + (12 if s[4] == 'PM' else 0)
            row[j] = f'{s[1][len(prefix):]} {h:02}:{s[3]}'.strip()
    if len({r[-1] for r in rows}) == 1:
        note = f'<div class="line">Constraint · {safe(rows[0][-1])}</div>'
        cols.pop()
        for r in rows:
            r.pop()
    return cols, rows, note


def frame_rows(lines, number):
    name = VIEWS[number-1]
    top = next(i for i, s in enumerate(lines) if s.startswith('╭─ ' + name + ' ·'))
    bottom = next(i for i in range(top+1, len(lines)) if lines[i].startswith('╰'))
    title = norm(lines[top])
    header, *rows = [s for s in lines[top+1:bottom] if norm(s)]
    return title, header, rows


def view(lines, number, states=None):
    title, header, rows = frame_rows(lines, number)
    total = re.match(r'\s*1/(\d+)', lines[-1])
    count = int(total[1]) if total else 0
    if lines[-1].strip().startswith('0/0'):
        return title, f'<div class="line">{safe(norm((rows or [header])[-1]))}</div>', 0
    if number == 1:
        return title, lanes(header, rows, title, states), count
    cols = re.split(r'  +', header[1:-1].strip().replace('  /  ', ' / '))
    if cols[0] not in ('Ln', 'Epoch', 'Rev'):
        if count:
            raise ValueError('unknown table')
        return title, '<div class="line">' + safe(norm(header)) + '</div>', 0
    offsets = [m.start() for m in re.finditer(r'(?<=  )[^ │]', header)
               if header[m.start():].split()[0] not in ('/', 'Remaining')] + [len(header)-1]
    if len(offsets) != len(cols)+1:
        raise ValueError('unexpected column labels')
    data, notes = [], []
    for row in rows:
        if number == 3 and not row[4:5].isdigit():
            notes.append(safe(norm(row)))
            continue
        fields = [row[a:b].strip() for a, b in zip(offsets, offsets[1:])]
        if number == 3:
            # Handle long run IDs before splitting the transfer field.
            age = fields[-2]
            tail = row[offsets[-2]:-1].strip()
            if re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', tail):
                fields[-2:] = [tail, '—']
            elif not re.fullmatch(r'(?:[0-9dhms ]+|epoch-\d+|—)', age):
                fields[-2:] = ['—', '—']
            elif age.startswith('epoch-'):
                fields[-1] = '—'
            else:
                fields[-1] = re.sub(r'^\[sensitive det…\s+', '', fields[-1]) or '—'
        if number == 4:
            fields[3] = re.sub(r'[─━|]{4,}', ' ', fields[3])
        data.append(fields)
    if number == 5:
        return title, compact_history(cols, data), count
    note = f'<div class="line">{" · ".join(notes)}</div>' if notes else ''
    return title, (cols, data, note), count


def render(frames, facts):
    disk_current = type(facts['disk_age']) is int and 0 <= facts['disk_age'] <= 900
    style = Path(__file__).with_name('style.css').read_text()
    inputs, tabs, panels = [], [], []
    split = next(i for i, row in enumerate(frames[0]) if '5 Forecast history' in row)
    cases = facts.get('unresolved', [])
    tickets = facts.get('repairs', [])
    states = ticket_labels(tickets, frames[3], frames[0])
    legend = repair_summary(states)
    summary = overview(frames[0][:split], disk_current, cases, facts.get('disk_partial'), legend)
    titles = [norm(next(l.split('╮')[0] for l in f if l.startswith('╭'))) for f in frames]
    if len(set(titles)) != 1:
        raise ValueError('campaign changed during capture')
    for n, name in enumerate(VIEWS, 1):
        title, body, count = view(frames[n-1], n, states)
        inputs.append(f'<input name="view" id="t{n}" type="radio"{" checked" if n==1 else ""}>')
        size = match(r'(\d+) active', title, str(count)) if n == 1 else count
        if n == 4 and states:
            size = f'{len(states)} open'
            counts = re.fullmatch(r'Repairs · (\d+) · Repairs \d+ open tickets?\b(.*)', title)
            if counts:
                rest = counts[2].strip()
                parts = re.findall(r'\d+ (?:proposals?|analysis only|retr(?:y|ies)|rechecks?)\b', rest)
                if ' '.join(parts) == rest:
                    title = ' · '.join([f'Repairs · {counts[1]} rows', *parts])
            if isinstance(body, tuple) and body[0][-1] == 'Agent activity':
                body[0][-1] = 'Latest agent note'
        tabs.append(f'<label for="t{n}">{name}<span class="count">{size}</span></label>')
        style += (f'#t{n}:checked~nav [for=t{n}]{{color:var(--a);background:var(--paper);box-shadow:0 1px 3px #0001}}'
                  f'#t{n}:focus-visible~nav [for=t{n}]{{outline:2px solid var(--b)}}'
                  f'#t{n}:checked~#p{n}{{display:block}}')
        if n == 3 and not disk_current:
            title, body = 'Storage', '<div class="line">Current disk inventory unavailable</div>'
        if isinstance(body, tuple):
            cols, data, note = body
            for j, col in enumerate(cols, 1):
                if not re.fullmatch(r'[\w .→/-]+', col):
                    raise ValueError('unknown header')
                style += (f'@media(max-width:680px){{#p{n} td:nth-child({j}):not(:empty)'
                          f'::before{{content:"{col} "}}}}')
        heading = f'<h2>{safe(title)}</h2>' if n != 1 else ''
        if 2 <= n <= 4 and isinstance(body, tuple) and any(
                filtered(body[0], row) for row in body[1]):
            choice = {2: 'Hide verified', 3: 'Hide cleared and retired', 4: 'Hide reviewed'}[n]
            heading += f'<input type="checkbox" id="x{n}"><label for="x{n}">{choice}</label>'
        panels.append((f'<main id="p{n}"><article>{heading}', body, count))
    stamp = dt.datetime.fromtimestamp(facts['captured'], dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    report = (f'<footer>TUI sample · {stamp} · Generation {facts["generation"]} · '
              'Read only · 30 min cadence</footer>')
    start = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>Supervisor</title><style>' + style + '</style></head><body>'
             + summary + ''.join(inputs) + '<nav>' + ''.join(tabs) + '</nav>')
    limits = [0 if isinstance(b, str) else len(b[1]) for _, b, _ in panels]
    while True:
        sections = []
        for n, (heading, body, count) in enumerate(panels):
            if isinstance(body, str):
                out = body
            else:
                cols, data, note = body
                shown = limits[n]
                if shown < len(data) or (n != 2 and shown < count):
                    note += f'<div class="line y">Showing {shown} of {max(count, len(data))} rows · full list in TUI</div>'
                out = note + table(cols, data[:shown], {str(n) for n, _ in cases}, states)
            sections.append(heading + out + '</article></main>')
        html = start + ''.join(sections) + report + '</body></html>'
        if len(html.encode()) <= LIMIT:
            return html
        # Preserve every active lane and repair. Trim oldest forecasts first.
        for n, floor in ((4, 8), (2, 12), (1, 12)):
            if limits[n] > floor:
                limits[n] = max(floor, limits[n] - 4)
                break
        else:
            raise ValueError('frame exceeds Gent limit')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    facts = json.loads((args.capture / 'facts.json').read_text())
    if (any(type(facts[k]) is not int for k in ('captured', 'generation', 'owners_age'))
            or facts['generation'] <= 0 or not 0 <= time.time() - facts['captured'] <= 120
            or not 0 <= facts['owners_age'] <= 125):
        raise ValueError('stale or invalid capture')
    frames = [(args.capture / f'view-{n}.txt').read_text().splitlines() for n in range(1, 6)]
    html = render(frames, facts)
    with args.output.open('x', encoding='utf-8') as file:
        file.write(html)


if __name__ == '__main__':
    main()
