//! A single filesystem reading. Planner reserves and the slower campaign
//! inventory are separate measurements and cannot be slices of this pie.
use super::*;
use std::f64::consts::TAU;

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

// A terminal cell is about twice as tall as it is wide. Sample all four
// quadrants on the rim. Keep the terminal background transparent throughout.
fn pie_row(y: usize, radius: usize, used: f64) -> Row {
    const QUADRANTS: [char; 16] = [
        ' ', '▘', '▝', '▀', '▖', '▌', '▞', '▛', '▗', '▚', '▐', '▜', '▄', '▙', '▟', '█',
    ];
    let mut row = Line::default();
    let r = radius as f64;
    let dy = (2 * y + 1) as f64 - r;
    for x in 0..2 * radius {
        let dx = x as f64 + 0.5 - r;
        let mut mask = 0;
        for (bit, (sx, sy)) in [(-0.25, -0.5), (0.25, -0.5), (-0.25, 0.5), (0.25, 0.5)]
            .into_iter()
            .enumerate()
        {
            if (dx + sx).powi(2) + (dy + sy).powi(2) <= r * r {
                mask |= 1 << bit;
            }
        }
        // Start at noon and sweep clockwise. Shade free space so the split
        // remains visible without color.
        let occupied = dx.atan2(-dy).rem_euclid(TAU) < used * TAU;
        let glyph = if !occupied && mask == 15 {
            '▒'
        } else {
            QUADRANTS[mask]
        };
        row.push_span(glyph.to_string().fg(if occupied { BLUE } else { OK }));
    }
    row
}

pub(super) fn panel(view: &View, width: usize, height: usize) -> Vec<Row> {
    let h = height - 2;
    let w = width - 2;
    let Some((at, free, capacity)) = latest(view) else {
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
    let fraction = used as f64 / capacity as f64;
    let mut rows = vec![top(
        width,
        &format!("Disk used · {}", pct(fraction * 100.)),
        BLUE,
    )];
    let amount = |label: &str, bytes: u64, color: Color| {
        let percent = pct(bytes as f64 / capacity as f64 * 100.);
        Line::from(vec![
            format!("■ {label}").fg(color).bold(),
            format!(" {:>6} {percent:>6}", size(bytes)).fg(TEXT),
        ])
    };
    let mut legend = vec![
        amount("Used", used, BLUE),
        amount("Free", free, OK),
        Line::from(format!("  Usable {:>11}", size(capacity)).fg(TEXT)),
        Line::from(format!("  As of {:>12}", clock(at)).fg(MUTED)),
    ];
    let key = legend.iter().map(Line::width).max().unwrap();
    // Center a side-by-side pair when it fits. A tall narrow panel can
    // fit a larger circle by putting the four legend lines underneath.
    let stacked = h > legend.len() && w < 2 * h + 3 + key;
    let (radius, pie_left, key_left) = if stacked {
        let radius = h - legend.len();
        (radius, (w - 2 * radius) / 2, (w - key) / 2)
    } else {
        let radius = h.min(w.saturating_sub(key + 3) / 2);
        let space = w - key - 2 * radius;
        let gap = (space / 3).clamp(1, 8);
        let left = (space - gap) / 2;
        (radius, left, left + 2 * radius + gap)
    };
    if !stacked && h > 4 {
        legend.insert(1, Line::default());
        legend.insert(3, Line::from("─".repeat(key).fg(MUTED)));
        legend.insert(5, Line::default());
    }
    let key_top = if stacked {
        radius
    } else {
        (h - legend.len()) / 2
    };
    let pie_top = if stacked { 0 } else { (h - radius) / 2 };
    for y in 0..h {
        let mut row = Line::default();
        if (pie_top..pie_top + radius).contains(&y) {
            row.push_span(" ".repeat(pie_left));
            row.spans
                .extend(pie_row(y - pie_top, radius, fraction).spans);
        }
        if (key_top..key_top + legend.len()).contains(&y) {
            row.push_span(" ".repeat(key_left.saturating_sub(row.width())));
            row.spans.extend(legend[y - key_top].clone().spans);
        }
        rows.push(sides(width, row));
    }
    rows.push(bottom(width));
    rows
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn half_full_splits_the_circle_at_noon_even_without_color() {
        for radius in [4, 8, 12] {
            for y in 0..radius {
                let row = pie_row(y, radius, 0.5);
                assert_eq!(row.width(), 2 * radius);
                let (free, used) = row.spans.split_at(radius);
                assert!(free.iter().all(|s| s.style.fg == Some(OK)));
                assert!(used.iter().all(|s| s.style.fg == Some(BLUE)));
                assert_eq!(free.last().unwrap().content, "▒");
                assert_eq!(used.first().unwrap().content, "█");
            }
        }
    }
}
