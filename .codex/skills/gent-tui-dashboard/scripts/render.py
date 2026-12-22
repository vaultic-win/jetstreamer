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
GLYPHS = ' ▁▂▃▄▅▆▇█'
PRIVATE = re.compile(
    r'(?i)(?:[a-z]+://|(?:^|\s)[/~][\w.]|[\w.]+@[\w.]|ya29\.|x-amz-|'
    r'authorization:|api.key=|(?:passw|credential=|secret|token=|bearer |private.key|access.key)|'
    r'[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069])'
)


def norm(s):
    return ' '.join(s.strip(' ╭─╮╰╯│▶').split())


def safe(s):
    return '—' if PRIVATE.search(s) else escape(' '.join(s.split()))


def bar(parts, big=False):
    segments = ''.join(f'<i class="{c}" style="width:{min(100, max(0, p)):.2f}%"></i>'
                       for c, p in parts)
    return f'<div class="bar{" big" if big else ""}" aria-hidden="true">{segments}</div>'


def flex(s, colors=''):
    bits = re.split(r' {2,}', s.strip())
    cells = ''.join(f'<span class="{c}">{safe(v)}</span>'
                    for c, v in zip(colors.ljust(len(bits)).replace(' ', '_'), bits))
    return f'<div class="flex">{cells}</div>'


def plot(rows):
    """Reproduce TUI histogram bins. No interpolation of forecast times."""
    cols = [s.split('│', 1)[1] for s in rows]
    heights = [sum(GLYPHS.index(g) for g in column) for column in zip(*cols)]
    height = len(rows) * 8
    line = 'M0 ' + str(height) + ''.join(f'V{height-h}h1' for h in heights)
    line += f'V{height}Z'
    y = safe(rows[0].split('│')[0])
    return (f'<div class="chart b"><aside>{y}<span>0</span></aside>'
            f'<svg viewBox="0 0 {len(heights)} {height}" preserveAspectRatio="none" '
            f'aria-label="Projected deliveries from 0 to {y}" role="img">'
            f'<path d="{line}" fill="currentColor" fill-opacity=".72"/></svg></div>')


def forecast(block):
    html = '<fieldset><legend>' + safe(norm(block[0])) + '</legend>'
    chart = []
    for line in block[1:]:
        s = line[1:-1].strip()
        if '│' in s and set(s.split('│', 1)[1]) <= set(GLYPHS):
            chart.append(line[1:-1])
            continue
        if chart:
            html += plot(chart)
            chart = []
        if s.startswith('Date '):
            html += '<div class="axis">' + flex(s) + '</div>'
        elif s:
            html += flex(s)
    if chart:
        html += plot(chart)
    return html + '</fieldset>'


def disk(block):
    html = '<fieldset><legend>' + safe(norm(block[0])) + '</legend>'
    colors = iter('bacgyb')
    for line in block[1:-1]:
        s = line[1:-1].strip()
        if not s:
            continue
        if set(s) <= set('█▓▒ '):
            html += bar([(c, 100*s.count(k)/len(s)) for c, k in zip('byg', '█▓▒')], True)
        elif re.search('[━─]{2}', s):
            label, amount = re.split('[━─]+', s, maxsplit=1)
            pct = re.search(r'([\d.]+)%', amount)
            track = bar([(next(colors, 'a'), float(pct[1]))]) if pct else ''
            html += (f'<div class="m"><span>{safe(label)}</span>{track}'
                     f'<span>{safe(amount)}</span></div>')
        elif s[0] in '■▓█▒':
            parts = re.split('[■▓█▒]', s)[1:]
            html += '<div class="flex">'
            for p in parts:
                c = {'Coordinator': 'b', 'Other': 'y', 'Free': 'g', 'Growth': 'b',
                     'Safety': 'y', 'Available': 'g'}.get(p.split()[0], 'dim')
                html += f'<span class="{c}">■ {safe(p)}</span>'
            html += '</div>'
        else:
            html += f'<div class="dim">{safe(s)}</div>'
    return html + '</fieldset>'


def overview(lines, disk_current):
    start = next(i for i, s in enumerate(lines) if s.startswith('╭') and s.count('╭') == 2)
    x = lines[start].index('╭', 1)
    end = next(i for i, s in enumerate(lines) if s.startswith('╰') and s.count('╰') == 2)
    left = [s[:x].rstrip() for s in lines[start:end+1]]
    right = [s[x:] for s in lines[start:end+1]]
    split = next(i for i, s in enumerate(left[1:], 1) if s.startswith("╭"))
    head = ''.join(f'<header>{safe(s)}</header>' for s in lines[:start] if s.strip())
    items = ['<div class="top"><div><fieldset><legend>', safe(norm(left[0])), '</legend>']
    for line in left[1:]:
        if line.startswith('╰'):
            break
        s = line[1:-1].strip()
        if re.match('^[━─]', s):
            pct = re.search(r'([\d.]+)%', s)
            if pct:
                items += ['<div class="m">', bar([('g', float(pct[1]))], True), pct[0], '</div>']
        elif 'verified' in s:
            items += ['<div class="stats">', flex(s, 'gyr'), '</div>']
        elif s:
            items.append(flex(s))
    items += ['</fieldset>', forecast(left[split:-1]), '</div>',
              disk(right) if disk_current else '<fieldset>Disk · current scan unavailable</fieldset>',
              '</div><section>']
    for line in lines[end+1:]:
        if line.strip():
            items.append(flex(line, 'a'))
    return head + ''.join(items) + '</section>'


def progress(text):
    text = text.strip().lstrip('━─ ')
    m = re.match(r'(~?([\d.]+)%)', text)
    if m:
        line = '<div class="m">' + bar([('a', float(m[2]))]) + m[1] + '</div>'
        return line + '<small>' + safe(text[m.end():]) + '</small>'
    # Only the TUI's measured portion. Never infer a replay % from snapshot bytes.
    return safe(text)


def table(cols, rows, live=False):
    cls = ' class="live"' if live else ''
    output = [f'<table{cls}><thead><tr>', *('<th>' + safe(c) for c in cols), '</thead><tbody>']
    for row in rows:
        total = live and row[0].startswith('Total')
        output.append('<tr class="total">' if total else '<tr>')
        for j, val in enumerate(row):
            if total and 0 < j < 5:
                continue
            attr = ' colspan="5"' if total and not j else ''
            if live:
                attr += f' data-k="{safe(cols[j])}"'
            cell = progress(val) if live and j == len(cols)-1 else safe(val)
            output.append(f'<td{attr}>{cell}')
    return ''.join(output) + '</tbody></table>'


def lanes(header, lines):
    cols = header[1:-1].split()
    if 'Progress' not in cols and len(cols) > 1:
        return ''.join(f'<div class="line">{safe(norm(s))}</div>' for s in [header, *lines])
    if len(cols) != 16 or cols[-1] != 'Progress':
        raise ValueError('unexpected lane fields')
    offsets = [header.index(c) for c in cols] + [len(header)-1]
    if offsets != sorted(set(offsets)):
        raise ValueError('lane alignment changed')
    active, rest = [], []
    group = False
    for line in lines:
        s = line[1:-1].lstrip(' ▶')
        if s.startswith('─'):
            if group:
                rest.append('</details>')
            group = True
            name = re.split(r'─{2,}', s.lstrip('─ '))[0]
            rest.append(f'<details open><summary>{safe(name)}</summary>')
        elif group:
            s = re.sub(r'[─━|]{4,}', ' ', s)
            key, _, detail = s.partition(' ')
            rest.append(f'<div class="line"><b class="a">{safe(key)}</b>　{safe(detail)}</div>')
        elif s.startswith('Total') or re.match(r'^\d+ ', s):
            cells = [line[a:b].strip() for a, b in zip(offsets, offsets[1:])]
            if s.startswith('Total'):
                cells[0] = line[4:offsets[5]].strip()
            active.append(cells)
        else:
            rest.append(f'<div class="line">{safe(s)}</div>')
    if group:
        rest.append('</details>')
    return (table(cols, active, True) if active else '') + ''.join(rest)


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


def view(lines, number):
    name = VIEWS[number-1]
    top = next(i for i, s in enumerate(lines) if s.startswith('╭─ ' + name + ' ·'))
    bottom = next(i for i in range(top+1, len(lines)) if lines[i].startswith('╰'))
    title = norm(lines[top])
    header, *rows = [s for s in lines[top+1:bottom] if norm(s)]
    total = re.match(r'\s*1/(\d+)', lines[-1])
    count = int(total[1]) if total else 0
    if lines[-1].strip().startswith('0/0'):
        return title, f'<div class="line">{safe(norm((rows or [header])[-1]))}</div>', 0
    if number == 1:
        return title, lanes(header, rows), count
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
    summary = overview(frames[0][:split], disk_current)
    titles = [norm(next(l.split('╮')[0] for l in f if l.startswith('╭'))) for f in frames]
    if len(set(titles)) != 1:
        raise ValueError('campaign changed during capture')
    for n, name in enumerate(VIEWS, 1):
        title, body, count = view(frames[n-1], n)
        inputs.append(f'<input name="view" id="t{n}" type="radio"{" checked" if n==1 else ""}>')
        tabs.append(f'<label for="t{n}">{n} {name}</label>')
        style += (f'#t{n}:checked~nav [for=t{n}]{{color:var(--a);border-color:currentColor}}'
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
        panels.append((f'<main id="p{n}"><article><h2>{safe(title)}</h2>', body, count))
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
                out = note + table(cols, data[:shown])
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
