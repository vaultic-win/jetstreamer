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

// History is newest revision first. Select the most recent reading in each
// equal time bucket. Never interpolate across a gap or invent a zero sample.
fn timeline(history: &[Revision], cols: usize, at: i64) -> Option<(i64, i64, Vec<Option<u64>>)> {
    let mut points = BTreeMap::new();
    for r in history {
        if r.at > 0
            && r.at <= at
            && let Some(free) = r.free
        {
            points.entry(r.at).or_insert(free);
        }
    }
    let end = *points.last_key_value()?.0;
    let start = *points.keys().nth(points.len().saturating_sub(cols))?;
    let mut bins = vec![None; cols];
    for (&t, &free) in points.range(start..) {
        let col = if start == end {
            cols - 1
        } else {
            (((t - start) as u128 * (cols - 1) as u128) / (end - start) as u128) as usize
        };
        bins[col] = Some(free);
    }
    Some((start, end, bins))
}

fn clock(t: i64) -> String {
    DateTime::<Utc>::from_timestamp(t, 0)
        .map_or_else(|| "—".into(), |v| v.format("%H:%M").to_string())
}

impl View {
    /// The P50 calendar uses only work unfinished when this plan was
    /// measured. A ready pair can still need verification. The current
    /// landing count is shown separately and never added to the projection.
    pub(super) fn chart(&self, width: usize) -> Vec<Row> {
        let Some(plan) = &self.plan else {
            return vec![];
        };
        let mut projected: Vec<_> = plan.unfinished().map(|f| f.eta).collect();
        projected.sort_unstable();
        let count = projected.len();
        if count == 0 || width < 90 {
            return vec![];
        }
        let condition = if plan.conditional && width >= 98 {
            " · conditional"
        } else {
            ""
        };
        let quantile = |stamp| {
            let text = utc(stamp);
            if width >= 110 {
                text
            } else {
                text.chars().take(10).collect()
            }
        };
        let title = format!(
            "Projected finish · P50 {} UTC{condition}    P10 {}    P90 {}",
            utc(plan.eta),
            quantile(plan.p10),
            quantile(plan.p90)
        );
        let start = plan.at;
        let end = plan.eta.max(start);
        let cols = width - 11;
        let forecast = |col: usize| {
            let span = end as i128 - start as i128;
            (start as i128 + span * col as i128 / (cols - 1) as i128) as i64
        };
        let mut rows = vec![top(
            width,
            &title,
            if plan.conditional { GOLD } else { AQUA },
        )];
        let recorded = self.landed.len();
        let note = if plan.eta <= self.at {
            " · elapsed"
        } else {
            ""
        };
        let assumption = if plan.conditional && width < 98 {
            " · conditional"
        } else {
            ""
        };
        // Forecast stages are frozen at the plan cut. Readback-only
        // verification of existing pairs consumes time but adds no upload.
        let proofs = plan
            .unfinished()
            .filter(|f| {
                self.epochs.iter().any(|e| e.epoch == f.epoch && ready(e))
                    && f.stages.iter().all(|s| {
                        matches!(s.phase, Phase::Readback | Phase::Playback | Phase::Commit)
                    })
            })
            .count();
        let deliveries = count - proofs;
        let stamp = if width >= 120 {
            format!("  ·  {} UTC", utc(start))
        } else {
            String::new()
        };
        let summary = format!(
            "{recorded} new landing{} recorded  ·  {count} projected  ·  {deliveries} deliveries + {proofs} proof only{assumption}{note}{stamp}",
            if recorded == 1 { "" } else { "s" }
        );
        rows.push(card(width, &summary, MUTED));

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
                Line::from(vec![format!("{tick:>6} │").fg(MUTED), cells.fg(AQUA)]),
            ));
        }
        let ticks = (cols / 21).clamp(2, 9);
        let mut axis = vec![' '; cols];
        for i in 0..ticks {
            let col = i * (cols - 1) / (ticks - 1);
            let t = forecast(col);
            let label = if end.saturating_sub(start) < ticks as i64 * 86400 {
                utc(t)
            } else {
                utc(t).chars().take(10).collect()
            };
            let len = label.chars().count();
            let offset = col.saturating_sub(len / 2).min(cols - len);
            for (place, glyph) in axis[offset..].iter_mut().zip(label.chars()) {
                *place = glyph;
            }
        }
        rows.push(sides(
            width,
            Line::from(format!("   UTC  {}", axis.into_iter().collect::<String>())).fg(MUTED),
        ));
        rows.push(bottom(width));
        rows
    }

    fn disk_plot(&self, w: usize) -> Vec<Row> {
        let cols = w - 14;
        let Some((first, last, values)) = timeline(&self.history, cols, self.at) else {
            return vec![
                top(w, "Free disk", AQUA),
                card(w, "", MUTED),
                card(w, "Waiting for disk samples", MUTED),
                card(w, "", MUTED),
                card(w, "", MUTED),
                bottom(w),
            ];
        };
        let latest = values.last().copied().flatten().unwrap_or_default();
        let lo = values.iter().flatten().min().copied().unwrap_or(latest);
        let hi = values.iter().flatten().max().copied().unwrap_or(latest);
        let mut rows = vec![top(w, &format!("Free disk · {}", size(latest)), AQUA)];
        if first == last {
            rows.push(card(w, "", MUTED));
            rows.push(card(w, "Waiting for next sample", MUTED));
            rows.push(card(w, "", MUTED));
        } else {
            // Three rows, eight levels each. The lower edge is the observed
            // minimum, with one tick for the minimum or a flat series.
            for y in (0..3).rev() {
                let axis = match y {
                    2 => size(hi),
                    0 if lo != hi => size(lo),
                    _ => String::new(),
                };
                let plot: String = values
                    .iter()
                    .map(|v| match v {
                        None => ' ',
                        Some(v) => {
                            let level =
                                1 + ((v - lo) as u128 * 23 / (hi - lo).max(1) as u128) as usize;
                            [' ', '▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']
                                [level.saturating_sub(8 * y).min(8)]
                        }
                    })
                    .collect();
                rows.push(sides(
                    w,
                    Line::from(vec![
                        format!("{:>9} │", clip(&axis, 9)).fg(MUTED),
                        plot.fg(AQUA),
                    ]),
                ));
            }
        }
        let axis = if first == last {
            format!("Sampled {} UTC", clock(last))
        } else {
            let elapsed = duration(last - first);
            let end = format!("{} UTC", clock(last));
            format!(
                "{}  {elapsed} {:>n$}",
                clock(first),
                end,
                n = w.saturating_sub(12 + elapsed.len())
            )
        };
        rows.push(card(w, &axis, MUTED));
        rows.push(bottom(w));
        rows
    }

    pub(super) fn compact_header(
        &self,
        w: usize,
        h: usize,
        repairs: bool,
        detail: bool,
    ) -> Vec<Row> {
        let title = format!("{}–{}  {}", self.first, self.last, self.mode);
        let n = self.epochs.len();
        let counts = format!(
            "{}/{} ready  {} missing{}",
            self.pairs,
            n,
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
        if detail {
            return vec![
                Line::from(format!("  {}", clip(&title, w - 2)))
                    .fg(mode_color)
                    .bold(),
            ];
        }
        let summary = if repairs {
            self.repair_counts(w - 2)
        } else {
            self.capacity()
        };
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
            let progress = self.pairs as f64 * 100. / n.max(1) as f64;
            let owners = match (self.controller, self.owners_checked) {
                (None, _) => "Cached".to_owned(),
                (_, Some(_)) if self.stale() => "Owners stale".to_owned(),
                (_, Some(t)) => format!("Owners {}", duration(self.at.saturating_sub(t))),
                _ => "Owners pending".to_owned(),
            };
            let inventory = self
                .inventory_at
                .map_or_else(|| "R2 —".to_owned(), |t| format!("R2 {} UTC", clock(t)));
            let mut campaign = vec![
                top(left, &title, mode_color),
                card(left, &counts, TEXT),
                card(
                    left,
                    &format!("{}  {:>6}", meter(progress, bar), pct(progress)),
                    OK,
                ),
                card(
                    left,
                    &format!(
                        "{} prior  ·  {} new landing{}",
                        self.audits,
                        self.landed.len(),
                        if self.landed.len() == 1 { "" } else { "s" }
                    ),
                    TEXT,
                ),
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
            if !repairs && w >= 90 && h >= 30 {
                rows.extend(self.chart(w));
            }
            rows.push(
                Line::from(format!(
                    "  {}",
                    clip(
                        self.host_average
                            .as_deref()
                            .unwrap_or("Host 1m   CPU —   RAM —"),
                        w - 2
                    )
                ))
                .fg(TEXT),
            );
        }
        if h >= 16
            && let Some(route) = &self.route_summary
        {
            rows.insert(
                0,
                Line::from(format!("  Route   {}", clip(route, w - 10))).fg(MUTED),
            );
        }
        rows.push(Line::from(format!("  {}", clip(&summary, w - 2))).fg(AQUA));
        if h >= 16
            && let Some(gate) = self.gates.first()
        {
            rows.push(Line::from(format!("  {}", clip(gate, w - 2))).fg(CORAL));
        }
        rows
    }
}
