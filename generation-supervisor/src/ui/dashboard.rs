//! Dashboard panels are composed in terminal cells so the same rows are used
//! for clipping, selection, scrolling, and drawing in the test backend.
use super::*;

pub(super) fn top(w: usize, title: &str, tint: Color) -> Row {
    let caption = clip(title, w.saturating_sub(5));
    let rest = w.saturating_sub(caption.chars().count() + 5);
    Line::from(vec![
        "╭─ ".fg(MUTED),
        caption.fg(tint).bold(),
        format!(" {}╮", "─".repeat(rest)).fg(MUTED),
    ])
}

pub(super) fn bottom(w: usize) -> Row {
    Line::from(format!("╰{}╯", "─".repeat(w.saturating_sub(2)))).fg(MUTED)
}

pub(super) fn sides(w: usize, mut row: Row) -> Row {
    let mut spans = vec!["│".fg(MUTED)];
    let pad = w.saturating_sub(row.width() + 2);
    for span in &mut row.spans {
        span.style = row.style.patch(span.style);
    }
    spans.extend(row.spans);
    spans.push(format!("{}│", " ".repeat(pad)).fg(MUTED));
    Line::from(spans)
}

fn card(w: usize, s: &str, tint: Color) -> Row {
    sides(
        w,
        Line::from(format!(" {}", clip(s, w.saturating_sub(4)))).fg(tint),
    )
}

fn join(a: Row, b: Row) -> Row {
    let mut spans = Vec::new();
    for line in [a, b] {
        if !spans.is_empty() {
            spans.push(Span::raw(" "));
        }
        for mut span in line.spans {
            span.style = line.style.patch(span.style);
            spans.push(span);
        }
    }
    Line::from(spans)
}

#[derive(Clone, Copy)]
struct Disk {
    free: u64,
    capacity: u64,
}

impl Disk {
    fn used_pct(self) -> f64 {
        (self.capacity - self.free) as f64 * 100. / self.capacity as f64
    }

    fn title(self, width: usize) -> String {
        let title = format!("Disk used · {}", pct(self.used_pct()));
        let free = format!(" · {} free", size(self.free));
        let usage = format!(
            " · {} / {}",
            size(self.capacity - self.free),
            size(self.capacity)
        );
        for text in [format!("{title}{usage}{free}"), format!("{title}{free}")] {
            if text.chars().count() + 5 <= width {
                return text;
            }
        }
        title
    }
}

// History is newest revision first. Select the most recent reading in each
// equal time bucket. Revisions arrive about once a minute with occasional
// early updates. Carry the last reading through scheduling jitter, but
// leave genuine gaps (over one and a half plan intervals) empty.
fn timeline(history: &[Revision], cols: usize, at: i64) -> Option<(i64, i64, Vec<Option<Disk>>)> {
    let mut points = BTreeMap::new();
    for r in history {
        if r.at > 0
            && r.at <= at
            && let (Some(free), Some(capacity)) = (r.free, r.disk_capacity)
            && capacity > 0
            && free <= capacity
        {
            points.entry(r.at).or_insert(Disk { free, capacity });
        }
    }
    let end = *points.last_key_value()?.0;
    let start = *points.keys().nth(points.len().saturating_sub(cols))?;
    let mut bins = vec![None; cols];
    let mut prev = None;
    for (&t, &disk) in points.range(start..) {
        let col = if start == end {
            cols - 1
        } else {
            (((t - start) as u128 * (cols - 1) as u128) / (end - start) as u128) as usize
        };
        if let Some((last_time, last_col, last_disk)) = prev
            && t - last_time <= 90
            && col > last_col + 1
        {
            bins[last_col + 1..col].fill(Some(last_disk));
        }
        bins[col] = Some(disk);
        prev = Some((t, col, disk));
    }
    Some((start, end, bins))
}

/// Right-closed intervals from the plan cut. A delivery exactly on a tick
/// belongs to that tick, just as it does in the cumulative plot above it.
fn delivery_strip(width: usize, start: i64, end: i64, projected: &[i64]) -> Row {
    const WEEK: u64 = 7 * 86_400;
    let elapsed = end.abs_diff(start);
    let weeks = elapsed.div_ceil(WEEK).max(1);
    let show_year = elapsed >= 365 * 86_400;
    // Each date and count needs at least eleven cells. Fit as many intervals
    // as possible, grouping whole weeks only when the full strip won't fit.
    let mut capacity = (width / 11).max(1) as u64;
    loop {
        let group = weeks.div_ceil(capacity);
        let periods = weeks.div_ceil(group);
        let mut strip = Line::from(vec![
            " Deliveries".fg(VIOLET).bold(),
            format!(" · {}d ending", group * 7).fg(MUTED),
        ]);
        let mut previous = 0;
        for i in 1..=periods {
            let offset = (i * group).saturating_mul(WEEK);
            let until = start.saturating_add_unsigned(offset.min(elapsed));
            let total = projected.partition_point(|&eta| eta <= until);
            let deliveries = total - previous;
            let stamp = local_time(until).map_or_else(
                || "—".to_owned(),
                |v| {
                    v.format(if show_year { "%Y-%m-%d" } else { "%b %d" })
                        .to_string()
                },
            );
            strip.push_span(format!("  {stamp} ").fg(TEXT));
            let tint = if deliveries == 0 { MUTED } else { AQUA };
            strip.push_span(format!("+{deliveries}").fg(tint).bold());
            if offset > elapsed {
                strip.push_span(" (partial)".fg(GOLD));
            }
            previous = total;
        }
        if strip.width() + 3 <= width || periods == 1 {
            return sides(width, strip);
        }
        capacity = periods - 1;
    }
}

impl View {
    /// Only unfinished work at this plan's cut contributes to the P50
    /// calendar. Current inventory and recorded landings are separate.
    pub(super) fn chart(&self, width: usize) -> Vec<Row> {
        let Some(plan) = &self.plan else {
            return vec![];
        };
        let mut projected: Vec<_> = plan
            .unfinished()
            .filter(|f| self.includes_epoch(f.epoch))
            .map(|f| f.eta)
            .collect();
        projected.sort_unstable();
        let count = projected.len();
        if count == 0 || width < 90 {
            return vec![];
        }
        let mut title = format!("Projected finish · P50 {}", timestamp(plan.eta));

        let low = timestamp(plan.p10);
        let high = timestamp(plan.p90);
        let range = format!("  P10 {low}  P90 {high}");
        if title.chars().count() + range.chars().count() + 5 <= width {
            title.push_str(&range);
        } else {
            title.push_str(&format!("  P10 {:.10}  P90 {:.10}", low, high));
        }
        let start = plan.at;
        let end = plan.eta.max(start).max(projected[count - 1]);
        let cols = width - 11;
        let forecast = |col: usize| {
            let span = end as i128 - start as i128;
            (start as i128 + span * col as i128 / (cols - 1) as i128) as i64
        };
        let mut rows = vec![top(
            width,
            &title,
            if plan.conditional { GOLD } else { VIOLET },
        )];
        let recorded = self.landed.len();
        let mut summary = Line::from(vec![
            format!(" {} verified", self.verified()).fg(OK).bold(),
            " · ".fg(MUTED),
            format!("{count} projected").fg(AQUA).bold(),
        ]);
        if recorded > 0 {
            let plural = if recorded == 1 { "" } else { "s" };
            summary.push_span(" · ".fg(MUTED));
            summary.push_span(format!("{recorded} new landing{plural} recorded").fg(BLUE));
        }
        if plan.conditional {
            summary.push_span(" · conditional".fg(GOLD));
        }
        if plan.eta <= self.at {
            summary.push_span(" · elapsed".fg(CORAL));
        }
        let stamp = format!(" · Plan {}", timestamp(start));
        if summary.width() + stamp.chars().count() + 3 <= width {
            summary.push_span(stamp.fg(MUTED));
        }
        rows.push(sides(width, summary));

        // Use the exact scheduled completion timestamps on a linear UTC
        // axis. The curve steps only on commits, regardless of epoch order.
        let levels: Vec<_> = (0..cols)
            .map(|col| {
                let t = forecast(col);
                let completed = projected.partition_point(|&eta| eta <= t);
                (completed * 24).div_ceil(count)
            })
            .collect();
        for row in (0..3).rev() {
            let tick = match row {
                2 => count.to_string(),
                0 => "0".to_owned(),
                _ => String::new(),
            };
            let cells: String = levels
                .iter()
                .map(|level| {
                    [' ', '▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']
                        [level.saturating_sub(row * 8).min(8)]
                })
                .collect();
            rows.push(sides(
                width,
                Line::from(vec![
                    format!("{tick:>6}").fg(AQUA).bold(),
                    " │".fg(MUTED),
                    cells.fg(VIOLET),
                ]),
            ));
        }
        let ticks = (cols / 34).clamp(3, 9);
        let mut axis = vec![' '; cols];
        for i in 0..ticks {
            let col = i * (cols - 1) / (ticks - 1);
            let t = forecast(col);
            let label = if end.saturating_sub(start) < ticks as i64 * 86400 {
                date(t, start)
            } else {
                timestamp(t).chars().take(10).collect()
            };
            let len = label.chars().count();
            let offset = col.saturating_sub(len / 2).min(cols - len);
            for (place, glyph) in axis[offset..].iter_mut().zip(label.chars()) {
                *place = glyph;
            }
        }
        rows.push(sides(
            width,
            Line::from(format!("  Date  {}", axis.into_iter().collect::<String>())).fg(MUTED),
        ));
        rows.push(delivery_strip(width, start, end, &projected));
        rows.push(bottom(width));
        rows
    }

    fn disk_plot(&self, w: usize) -> Vec<Row> {
        let cols = w - 12;
        let Some((first, last, values)) = timeline(&self.history, cols, self.at) else {
            return vec![
                top(w, "Disk used", BLUE),
                card(w, "", MUTED),
                card(w, "Waiting for disk samples", MUTED),
                card(w, "", MUTED),
                card(w, "", MUTED),
                bottom(w),
            ];
        };
        let latest = values[cols - 1].expect("last sample sets the end of the timeline");
        let mut rows = vec![top(w, &latest.title(w), BLUE)];
        if first == last {
            rows.push(card(w, "", MUTED));
            rows.push(card(w, "Waiting for next sample", MUTED));
            rows.push(card(w, "", MUTED));
        } else {
            // Fixed bounds keep equal disk usage at the same height as
            // the time window scrolls. Three rows give 24 eighth-blocks.
            for y in (0..3).rev() {
                let axis = ["0%", "50%", "100%"][y];
                let plot: String = values
                    .iter()
                    .map(|v| match v {
                        None => ' ',
                        Some(disk) => {
                            let level = (disk.used_pct() * 24. / 100.).round() as usize;
                            if level == 0 && y == 0 {
                                return '·'; // A measured baseline, distinct from a gap.
                            }
                            [' ', '▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']
                                [level.saturating_sub(8 * y).min(8)]
                        }
                    })
                    .collect();
                rows.push(sides(
                    w,
                    Line::from(vec![format!("{axis:>7} │").fg(MUTED), plot.fg(BLUE)]),
                ));
            }
        }
        let axis = if first == last {
            format!("Sampled {}", clock(last))
        } else {
            let elapsed = duration(last - first);
            let end = clock(last);
            let first = clock(first);
            let room = cols.saturating_sub(first.len() + end.len());
            if room >= elapsed.len() + 4 {
                format!("        {first}{elapsed:^room$}{end}")
            } else {
                format!("{elapsed} to {end}")
            }
        };
        rows.push(card(w, &axis, MUTED));
        rows.push(bottom(w));
        rows
    }

    pub(super) fn compact_header(&self, w: usize, h: usize) -> Vec<Row> {
        let carry = self.carryover_count();
        let title = if carry == 0 {
            format!("{}  {}", intake_label(&self.intake), self.mode)
        } else {
            format!(
                "{}  {} · {} unfinished carryover{}",
                intake_label(&self.intake),
                self.mode,
                carry,
                if carry == 1 { "" } else { "s" }
            )
        };
        let n = self.scope_total();
        let verified = self.verified();
        let counts = format!(
            "{verified}/{n} verified  {} missing{}",
            self.missing,
            self.unresolved()
        );
        let mode_color = if self.controller.is_none() {
            CORAL
        } else if self.mode == "EXECUTE" {
            OK
        } else {
            GOLD
        };
        let summary = self.capacity();
        let mut rows = vec![];
        if h < 16 {
            rows.push(
                Line::from(format!("  {}", clip(&title, w - 2)))
                    .fg(mode_color)
                    .bold(),
            );
            rows.push(Line::from(format!("  {}", clip(&counts, w - 2))).fg(TEXT));
        } else {
            let split = w >= 68;
            let left = if split { ((w - 1) / 2).min(58) } else { w };
            let bar = left.saturating_sub(12);
            let progress = verified as f64 * 100. / n.max(1) as f64;
            let filled = verified * bar / n.max(1);
            let recorded = self.landed.len();
            let mut status = format!("{} left", n.saturating_sub(verified));
            if recorded > 0 {
                let plural = if recorded == 1 { "" } else { "s" };
                status.push_str(&format!(" · {recorded} new landing{plural}"));
            } else if let Some(plan) = &self.plan
                && verified < n
                && plan.unfinished().next().is_some()
            {
                status.push_str(&format!(" · P50 {}", super::left(plan.eta, self.at)));
            }
            let owners = match (self.controller, self.owners_checked) {
                (None, _) => "Cached".to_owned(),
                (_, Some(_)) if self.stale() => "Owners stale".to_owned(),
                (_, Some(t)) => format!("Owners {}", duration(self.at.saturating_sub(t))),
                _ => "Owners pending".to_owned(),
            };
            let inventory = self
                .inventory_at
                .map_or_else(|| "R2 —".to_owned(), |t| format!("R2 {}", clock(t)));
            let mut campaign = vec![
                top(left, &title, mode_color),
                card(left, &counts, TEXT),
                sides(
                    left,
                    Line::from(vec![
                        Span::raw(" "),
                        "━".repeat(filled).fg(OK),
                        "─".repeat(bar - filled).fg(MUTED),
                        format!("  {:>6}", pct(progress)).fg(OK).bold(),
                    ]),
                ),
                card(left, &status, AQUA),
                card(
                    left,
                    &format!("{owners}  {inventory}"),
                    if self.stale() { GOLD } else { MUTED },
                ),
                bottom(left),
            ];
            if split {
                campaign = campaign
                    .into_iter()
                    .zip(self.disk_plot(w - left - 1))
                    .map(|(a, b)| join(a, b))
                    .collect();
            }
            rows.extend(campaign);
            if w >= 90 && h >= 30 {
                rows.extend(self.chart(w));
            }
            let usage = self
                .host_average
                .as_deref()
                .unwrap_or("Host 1m   CPU —   RAM —");
            let mut host = Line::from(format!("  {}", clip(usage, w - 2))).fg(TEXT);
            if self.host_average.is_some() {
                for note in [" · RAM excludes reclaimable cache", " · cache reclaimable"] {
                    if host.width() + note.chars().count() <= w {
                        host.push_span(note.fg(MUTED));
                        break;
                    }
                }
            }
            rows.push(host);
        }
        if h >= 16
            && let Some(route) = &self.route_summary
        {
            rows.insert(
                0,
                Line::from(format!("  Route   {}", clip(route, w - 10))).fg(MUTED),
            );
        }
        if h >= 19
            && let Some(counts) = self.lane_counts()
        {
            rows.push(Line::from(format!("  {}", clip(&counts, w - 2))).fg(VIOLET));
        }
        rows.push(Line::from(format!("  {}", clip(&summary, w - 2))).fg(AQUA));
        // Storage checks briefly publish a gate between batches. Reserve its
        // line so periodic refreshes don't shift the tabs either.
        if h >= 16 {
            rows.push(self.gates.first().map_or_else(Line::default, |gate| {
                Line::from(format!("  {}", clip(gate, w - 2))).fg(CORAL)
            }));
        }
        rows
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const DAY: i64 = 86_400;

    #[test]
    fn weekly_counts_include_boundary_ties_empty_weeks_and_the_partial_tail() {
        let start = chrono::NaiveDate::from_ymd_opt(2027, 1, 1)
            .unwrap()
            .and_hms_opt(12, 0, 0)
            .unwrap()
            .and_local_timezone(local_time(0).unwrap().timezone())
            .single()
            .unwrap()
            .timestamp();
        let events = [1, 7, 7, 15, 22].map(|day| start + day * DAY);
        let row = delivery_strip(90, start, events[4], &events);
        assert_eq!(row.width(), 90);
        assert!(row.to_string().contains(
            "Deliveries · 7d ending  Jan 08 +3  Jan 15 +0  Jan 22 +1  Jan 23 +1 (partial)"
        ));
        let week = delivery_strip(90, start, events[2], &events[..3]);
        assert!(week.to_string().contains("Jan 08 +3"));
        assert!(!week.to_string().contains("partial"));
    }

    #[test]
    fn long_forecasts_keep_every_delivery_and_the_last_date_at_all_widths() {
        let events: Vec<_> = (1..=1000).map(|day| day * DAY).collect();
        let end = *events.last().unwrap();
        let date = timestamp(end);
        for width in 90..=215 {
            let strip = delivery_strip(width, 0, end, &events);
            assert_eq!(strip.width(), width);
            assert!(strip.to_string().contains(&date[..10]));
            assert!(strip.to_string().contains("(partial)"));
            let total: usize = strip
                .spans
                .iter()
                .filter_map(|span| span.content.parse::<usize>().ok())
                .sum();
            assert_eq!(total, events.len());
        }
    }
}
