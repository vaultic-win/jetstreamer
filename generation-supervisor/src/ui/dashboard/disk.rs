//! A complete allocation scan and the filesystem reading taken at its end
//! form one snapshot. Never subtract that scan from a newer plan's usage.
use super::*;
use crate::accounting::Disk;

fn latest(view: &View) -> Option<(i64, u64, u64)> {
    view.history
        .iter()
        .filter(|r| (1..=view.at).contains(&r.at))
        .filter_map(|r| {
            let (free, capacity) = (r.free?, r.disk_capacity?);
            (capacity > 0 && free <= capacity).then_some(((r.at, r.id), free, capacity))
        })
        .max_by_key(|&(sample, _, _)| sample)
        .map(|((at, _), free, capacity)| (at, free, capacity))
}

fn breakdown(view: &View) -> Option<(i64, &Disk, u64)> {
    let scan = view.allocation.as_ref()?;
    let disk = scan.disk.as_ref()?;
    let managed = disk.managed()?;
    (scan.complete
        && (1..=scan.finished).contains(&scan.started)
        && (0..=inventory::STALE_AFTER).contains(&view.at.saturating_sub(scan.finished))
        && managed <= scan.bytes)
        .then_some((scan.finished, disk, managed))
}

struct Segment(&'static str, u64, Color, char);

// Round cumulative boundaries, so the last cell always lands at 100% and
// a small segment never inflates the total or creates a gap.
fn bar(w: usize, capacity: u64, segments: &[Segment]) -> Row {
    let mut row = Line::from(" ");
    let mut sum = 0u128;
    let mut left = 0;
    for &Segment(_, bytes, color, glyph) in segments {
        sum += bytes as u128;
        let right = ((sum * w as u128 + capacity as u128 / 2) / capacity as u128) as usize;
        row.push_span(glyph.to_string().repeat(right - left).fg(color));
        left = right;
    }
    row
}

fn scale(w: usize) -> Row {
    let mut s = String::from("0%");
    for (i, label) in [(1, "25%"), (2, "50%"), (3, "75%"), (4, "100%")] {
        let pos = if i == 4 { w - 4 } else { (w - 1) * i / 4 - 1 };
        s.push_str(&" ".repeat(pos - s.len()));
        s.push_str(label);
    }
    Line::from(format!(" {s}")).fg(MUTED)
}

// Keep small allocations visible even below the precision of the bar.
fn share_text(fraction: f64) -> String {
    if fraction > 0.0 && fraction < 0.001 {
        "<0.1%".into()
    } else {
        pct(fraction * 100.)
    }
}

fn amount_text(bytes: u64) -> String {
    if (1_000_000_000_000..10_000_000_000_000).contains(&bytes) {
        format!("{:.2}TB", bytes as f64 / 1e12)
    } else {
        size(bytes)
    }
}

fn totals(w: usize, capacity: u64, segments: &[Segment]) -> Vec<Row> {
    let mut amounts = Vec::new();
    for &Segment(name, bytes, color, glyph) in segments {
        let amount = format!(
            "{}  {:>6}",
            amount_text(bytes),
            share_text(bytes as f64 / capacity as f64)
        );
        let title = format!("{} {name}", if glyph == '▓' { '▓' } else { '■' });
        amounts.push((title.fg(color).bold(), amount.fg(TEXT)));
    }
    let needed = amounts
        .iter()
        .map(|(k, v)| k.width() + 1 + v.width())
        .sum::<usize>();
    if needed + 3 * (amounts.len() - 1) <= w {
        let mut line = Line::from(" ");
        let mut left = w - needed;
        let mut gaps = amounts.len() - 1;
        for (name, value) in amounts {
            line.push_span(name);
            line.push_span(" ");
            line.push_span(value);
            if let Some(gap) = left.checked_div(gaps) {
                line.push_span(" ".repeat(gap));
                left -= gap;
                gaps -= 1;
            }
        }
        vec![line]
    } else {
        amounts
            .into_iter()
            .map(|(name, value)| {
                let space = w.saturating_sub(name.width() + value.width());
                let title = clip(&name.content, w - value.width() - 1);
                Line::from(vec![
                    Span::raw(" "),
                    Span::styled(title, name.style),
                    Span::raw(" ".repeat(space.max(1))),
                    value,
                ])
            })
            .collect()
    }
}

// Omit percentages before dropping an amount on a smaller screen.
fn legend(w: usize, segments: &[Segment]) -> Option<Row> {
    let mut items = Vec::new();
    let mut needed = 0;
    for &Segment(name, bytes, color, glyph) in segments {
        let label = format!("{glyph} {name} ").fg(color).bold();
        let value = amount_text(bytes).fg(TEXT);
        needed += label.width() + value.width();
        items.push((label, value));
    }
    let gaps = items.len().saturating_sub(1);
    if needed + gaps > w {
        return None;
    }
    let mut line = Line::from(" ");
    for (i, (label, value)) in items.into_iter().enumerate() {
        if i > 0 {
            line.push_span(" ".repeat((w - needed + i - 1) / gaps));
        }
        line.push_span(label);
        line.push_span(value);
    }
    Some(line)
}

fn free_space(w: usize, rows: usize, plan: &Plan, overlap: u64, available: u64) -> Vec<Row> {
    let free = plan.free;
    if free == 0 {
        return vec![Line::from(" No free space").fg(CORAL)];
    }
    let reserved = free - available;
    let share = share_text(reserved as f64 / free as f64);
    let amount = amount_text(reserved);
    // The bar only partitions free bytes. If demand exceeds them, don't
    // assign the same bytes to multiple commitments or fabricate a split.
    let mut parts = vec![
        Segment("Reserved", reserved, GOLD, '█'),
        Segment("Available", available, OK, '▒'),
    ];
    let mut key = None;
    let short = plan.floor as u128 + plan.growth as u128 + overlap as u128 > free as u128;
    if rows >= 3 && !short {
        let mut breakdown = vec![
            Segment("Growth", plan.growth, GOLD, '█'),
            Segment("Safety", plan.floor, VIOLET, '▓'),
        ];
        if overlap > 0 {
            breakdown.push(Segment("Transfers", overlap, AQUA, '░'));
        }
        breakdown.push(Segment("Available", available, OK, '▒'));
        if let Some(line) = legend(w, &breakdown) {
            key = Some(line);
            parts = breakdown;
        }
    }
    if rows == 1 {
        let title = format!(" Reserved {amount}");
        let mut line = Line::from(title).fg(GOLD);
        let mut width = w - line.width();
        let show_share = width >= share.len() + 7;
        if show_share {
            width -= share.len() + 1;
        }
        line.extend(bar(width, free, &parts));
        if show_share {
            line.push_span(format!(" {share}"));
        }
        return vec![line];
    }
    let total = amount_text(free);
    let title = [
        format!("Free space {total}  ·  Reserved {amount} ({share})"),
        format!("Reserved {amount} ({share} of free)"),
        format!("Reserved {amount} ({share})"),
    ]
    .into_iter()
    .find(|t| t.chars().count() <= w)
    .unwrap_or_else(|| format!("Reserved {amount}"));
    let mut line = Line::from(format!(" {title}")).fg(GOLD).bold();
    let note = if short {
        "Over budget".to_owned()
    } else if key.is_some() {
        format!("Plan {}", clock(plan.at))
    } else {
        format!("Available {}", amount_text(available))
    };
    let gap = w + 1 - line.width();
    if gap >= note.len() + 2 {
        line.push_span(format!("{note:>gap$}").fg(if short { CORAL } else { TEXT }));
    }
    let mut out = vec![line, bar(w, free, &parts)];
    if let Some(key) = key {
        out.push(key);
    }
    out
}

fn details(w: usize, disk: &Disk, managed: u64) -> Vec<Row> {
    let mut rows = vec![Line::from(" Coordinator breakdown").fg(BLUE).bold()];
    let parts = [
        ("Replay cache", disk.cache),
        ("JET files", disk.jet),
        ("Diagnostics", disk.diagnostics),
        ("Snapshots", disk.snapshots),
        ("Ledger files", disk.ledger),
        ("State & jobs", disk.support),
    ];
    for (label, bytes) in parts {
        let value = amount_text(bytes);
        let share = bytes as f64 / managed.max(1) as f64;
        let mut line = Line::from(vec![format!(" {label:<12}").fg(TEXT)]);
        if w >= 44 {
            let width = w - 33;
            let filled = (share * width as f64).round() as usize;
            line.push_span("  ");
            line.push_span("━".repeat(filled).fg(BLUE));
            line.push_span("─".repeat(width - filled).fg(MUTED));
        }
        let figures = format!("{value} {:>6}", share_text(share));
        let room = w + 1 - line.width();
        if figures.len() > room {
            line.push_span(format!("{value:>room$}").fg(TEXT));
        } else {
            line.push_span(format!("{figures:>room$}").fg(TEXT));
        }
        rows.push(line);
    }
    rows
}

pub(super) fn panel(view: &View, width: usize, height: usize) -> Vec<Row> {
    let h = height - 2;
    let w = width - 4;
    let split = breakdown(view);
    let Some((at, free, capacity)) = split
        .map(|(t, d, _)| (t, d.free, d.capacity))
        .or_else(|| latest(view))
    else {
        let mut rows = vec![top(width, "Disk used", BLUE)];
        for y in 0..h {
            rows.push(card(
                width,
                if y == h / 2 {
                    "Waiting for disk samples"
                } else {
                    ""
                },
                MUTED,
            ));
        }
        rows.push(bottom(width));
        return rows;
    };
    let used = capacity - free;
    let fraction = pct(used as f64 / capacity as f64 * 100.);
    let mut rows = vec![top(width, &format!("Disk used · {fraction}"), BLUE)];
    let mut segments = if let Some((_, _, managed)) = split {
        vec![
            Segment("Coordinator", managed, BLUE, '█'),
            Segment("Other", used - managed, MUTED, '▓'),
        ]
    } else {
        vec![Segment("Used", used, BLUE, '█')]
    };
    segments.push(Segment("Free", free, OK, '▒'));
    let mut content = totals(w, capacity, &segments);
    let usage = format!("Usable {}", amount_text(capacity));
    let when = clock(at);
    let stamp = if w >= usage.len() + when.len() + 10 {
        format!("As of {when}")
    } else {
        when
    };
    let footer = Line::from(format!(
        " {usage}{:>pad$}",
        clip(&stamp, w - usage.len() - 1),
        pad = w - usage.len()
    ))
    .fg(MUTED);
    let stack = bar(w, capacity, &segments);
    if let Some((plan, overlap, available)) = view.disk_budget() {
        // Reuse the second thickness of the usage bar and its scale. The
        // campaign and lane table must stay fixed as the plan refreshes.
        if content.len() > 1
            && let Some(row) = legend(w, &segments)
        {
            content = vec![row];
        }
        let mut title = format!("Disk used · {fraction}");
        for note in [usage.as_str(), &stamp] {
            if title.chars().count() + note.chars().count() + 8 <= width {
                title.push_str(" · ");
                title.push_str(note);
            }
        }
        rows[0] = top(width, &title, BLUE);
        if h == 4 && content.len() == 3 {
            // Only the short, narrow card needs a two-part physical legend.
            let simple = [
                Segment("Used", used, BLUE, '█'),
                Segment("Free", free, OK, '▒'),
            ];
            content = totals(w, capacity, &simple);
            content.push(bar(w, capacity, &simple));
        } else {
            content.push(stack);
        }
        if h > 4 {
            if let Some((_, disk, managed)) = split {
                content.extend(details(w, disk, managed));
            } else {
                content.push(Line::from(" Awaiting a fresh breakdown").fg(MUTED));
            }
        }
        content.extend(free_space(w, h - content.len(), plan, overlap, available));
    } else if h > 4 {
        if content.len() == 1 {
            content.push(stack.clone());
        }
        content.push(stack);
        if content.len() <= 3 {
            content.push(scale(w));
        }
        if let Some((_, disk, managed)) = split {
            content.extend(details(w, disk, managed));
        } else {
            content.push(Line::default());
            content.push(Line::from(" Awaiting a fresh breakdown").fg(MUTED));
        }
        content.push(footer);
    } else {
        content.push(stack);
        if content.len() < h {
            content.push(footer);
        }
    }
    let top_pad = h.saturating_sub(content.len()) / 2;
    rows.extend((0..top_pad).map(|_| sides(width, Line::default())));
    rows.extend(content.into_iter().map(|line| sides(width, line)));
    while rows.len() < height - 1 {
        rows.push(sides(width, Line::default()));
    }
    rows.push(bottom(width));
    rows
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cumulative_boundaries_fill_exactly_one_bar() {
        assert_eq!(share_text(0.0003), "<0.1%");
        assert_eq!(share_text(0.), "0.0%");
        for w in 29..=128 {
            for (a, b, c) in [
                (0, 0, 100),
                (65, 0, 35),
                (1, 98, 1),
                (33, 33, 34),
                (100, 0, 0),
                (0, 100, 0),
            ] {
                let line = bar(
                    w,
                    100,
                    &[
                        Segment("Coordinator", a, BLUE, '█'),
                        Segment("Other", b, MUTED, '▓'),
                        Segment("Free", c, OK, '▒'),
                    ],
                );
                let left = (a as usize * w + 50) / 100;
                let right = ((a + b) as usize * w + 50) / 100;
                assert_eq!(
                    line.to_string(),
                    format!(
                        " {}{}{}",
                        "█".repeat(left),
                        "▓".repeat(right - left),
                        "▒".repeat(w - right)
                    )
                );
                assert_eq!(line.width(), w + 1);
                assert_eq!(scale(w).width(), w + 1);
            }
        }
    }
}
