//! On-demand investigation prompt, built from a confirmed local receipt.
//! No object reads, lane transcripts, arbitrary JSON or private paths.
use super::{AQUA, GOLD, Row, State, TEXT, clip, state, wrap};
use crate::r2;
use anyhow::{Context, Result, ensure};
use chrono::DateTime;
use crossterm::event::KeyCode;
use ratatui::{
    style::{Color, Stylize},
    text::Line,
};
use rusqlite::{Connection, OptionalExtension};
use serde::Deserialize;
use std::{fmt::Write, time::Instant};

#[derive(Deserialize)]
struct Alert {
    epoch: u64,
    repair_epoch: u64,
    at: i64,
    reason: String,
    evidence: Proof,
}

#[derive(Deserialize)]
struct Proof {
    epoch: u64,
    archive_bytes: u64,
    etag: String,
    sidecar_sha256: String,
    public_matches_authenticated: bool,
    pair_rechecked: bool,
    expected_xxh64: String,
    observed_xxh64: String,
    ranges: Vec<Range>,
    bucket: Option<u64>,
    first_slot: Option<u64>,
    slots: Option<u64>,
}

#[derive(Deserialize)]
struct Range {
    offset: u64,
    bytes: u64,
    sha256: String,
}

fn hex(s: &str, len: usize) -> bool {
    s.len() == len && s.bytes().all(|b| b.is_ascii_hexdigit())
}

fn tag_identity(tag: &str) -> String {
    // Avoid treating opaque response headers as instructions for another chat.
    let (digest, parts) = tag.split_once('-').unwrap_or((tag, "1"));
    if hex(digest, 32)
        && (1..=5).contains(&parts.len())
        && parts.bytes().all(|b| b.is_ascii_digit())
    {
        format!("ETag {tag}")
    } else {
        format!("SHA-256 of unquoted ETag {}", state::sha(tag))
    }
}

// The alert and evidence are written in the same transaction. Refuse to
// attribute uncorroborated, mismatched or incomplete evidence to the archive.
fn prompt(db: &State, epoch: u64) -> Result<String> {
    let raw: String = db
        .conn
        .query_row(
            "SELECT v FROM settings WHERE k=? AND v <> 'null'",
            [format!("merge-corruption:{epoch}")],
            |r| r.get(0),
        )
        .optional()?
        .context("no active R2 corruption alert for this epoch")?;
    let receipt = state::sha(&raw);
    let matched: bool = db.conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='confirmed_r2_corruption' AND sha=? AND data=?)",
        rusqlite::params![epoch,receipt,raw], |r| r.get(0),
    )?;
    ensure!(matched, "R2 alert does not match its retained evidence");
    let alert: Alert = serde_json::from_str(&raw)
        .ok()
        .context("incomplete R2 evidence")?;
    let e = &alert.evidence;
    let node = &db.config.node;
    ensure!(
        alert.epoch == epoch
            && e.epoch == epoch
            && e.pair_rechecked
            && e.public_matches_authenticated
            && alert.at > 0
            && !node.is_empty()
            && node.len() <= 63
            && node.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
            && hex(&e.sidecar_sha256, 64)
            && !e.etag.is_empty()
            && [e.expected_xxh64.as_str(), e.observed_xxh64.as_str()]
                .into_iter()
                .all(|d| hex(d, 16))
            && !e.expected_xxh64.eq_ignore_ascii_case(&e.observed_xxh64),
        "invalid R2 confirmation"
    );
    let time = DateTime::from_timestamp(alert.at, 0)
        .context("invalid alert time")?
        .format("%Y-%m-%d %H:%M:%S UTC");
    let archive = r2::archive_key(epoch)?;
    let sidecar = r2::checksum_key(epoch)?;
    let mut out = format!(
        "Investigate R2 corruption in Jetstreamer epoch {epoch} on {node}. Start with read-only checks.\n\
         At {time}, generation-supervisor found this during a merge check for epoch {}. Repair merges are blocked on this coordinator.\n\
         R2 bucket {}\nArchive {archive} ({} bytes), {}\nArchive SHA-256 recorded in {sidecar} {}\n",
        alert.repair_epoch,
        r2::BUCKET,
        e.archive_bytes,
        tag_identity(&e.etag),
        e.sidecar_sha256,
    );
    let fields = (e.bucket, e.first_slot, e.slots);
    let (what, how) = match (alert.reason.as_str(), e.ranges.as_slice()) {
        ("confirmed bucket checksum mismatch", [frame]) => {
            if let (Some(bucket), Some(first), Some(count)) = fields {
                let start = epoch * 432_000;
                ensure!(
                    bucket < 432_000
                        && (1..=65535).contains(&count)
                        && (start..=start + 432_000 - count).contains(&first),
                    "invalid bucket coordinates"
                );
                writeln!(
                    out,
                    "Bucket {bucket} (zero-based), slots {first} through {} inclusive.",
                    first + count - 1
                )?;
            } else {
                ensure!(
                    fields == (None, None, None),
                    "incomplete bucket coordinates"
                );
            }
            ensure!(frame.bytes <= 128 << 20, "invalid frame size");
            (
                "Bucket payload",
                "In the bucket frame, decode six Lencode integers. The sixth is the expected checksum. Skip the 32-byte PoH anchor and hash the stored payload before decompression.",
            )
        }
        ("confirmed index checksum mismatch", [footer, index]) => {
            ensure!(
                fields == (None, None, None)
                    && footer.bytes == 48
                    && footer.offset.checked_add(48) == Some(e.archive_bytes)
                    && index.bytes <= 16 << 20
                    && index.offset.checked_add(index.bytes) == Some(footer.offset),
                "invalid index coordinates"
            );
            (
                "Archive index",
                "Read the expected checksum from bytes 24 through 31 of the 48-byte footer (little-endian). Hash only the encoded index immediately before the footer.",
            )
        }
        _ => anyhow::bail!("unsupported R2 checksum evidence"),
    };
    writeln!(
        out,
        "{what} XXH64 (seed 0) expected {}, observed {}.",
        e.expected_xxh64, e.observed_xxh64
    )?;
    for range in &e.ranges {
        let end = range
            .offset
            .checked_add(range.bytes)
            .context("invalid range")?;
        ensure!(
            range.bytes > 0 && end <= e.archive_bytes && hex(&range.sha256, 64),
            "invalid R2 range"
        );
        writeln!(
            out,
            "Range bytes={}-{} (inclusive), raw SHA-256 {}",
            range.offset,
            end - 1,
            range.sha256
        )?;
    }
    writeln!(
        out,
        "Public and signed R2 reads returned identical bytes. The authenticated archive and sidecar were unchanged on recheck."
    )?;
    writeln!(
        out,
        "Local confirmed_r2_corruption evidence SHA-256 {receipt}"
    )?;
    write!(
        out,
        "\nRecheck object identity first. If it changed, report the change separately. Otherwise repeat only the listed ranges with If-Match and compare the raw digests. {how}\nCheck for a reader or format bug before attributing damage to storage. Report reproducibility, affected data, likely cause and a safe recovery plan. Keep credentials and signed URLs private. Do not modify R2, clear the alert or restart workers."
    )?;
    Ok(out)
}

pub fn r2_handoff(db: &State, epoch: u64) -> Result<String> {
    let _snapshot = db.conn.unchecked_transaction()?;
    prompt(db, epoch)
}

pub(super) fn epochs(c: &Connection) -> Result<Vec<u64>> {
    let mut stmt =
        c.prepare("SELECT k FROM settings WHERE k GLOB 'merge-corruption:*' AND v <> 'null'")?;
    let mut epochs = Vec::new();
    for key in stmt.query_map([], |r| r.get::<_, String>(0))? {
        if let Some(epoch) = key?
            .strip_prefix("merge-corruption:")
            .and_then(|s| s.parse::<u64>().ok())
        {
            epochs.push(epoch);
        }
    }
    epochs.sort_unstable();
    Ok(epochs)
}

/// Explicit operator key only. Send the unwrapped text over stdin, never in
/// process arguments. tmux also requests the client clipboard where supported.
fn copy(text: &str) -> Result<()> {
    use std::{
        io::Write,
        process::{Command, Stdio},
        time::Duration,
    };
    let socket = std::env::var_os("TMUX").context("not in tmux")?;
    ensure!(text.len() <= 4096, "oversized handoff");
    let mut child = Command::new("/usr/bin/tmux")
        .env_clear()
        .env("TMUX", socket)
        .args(["load-buffer", "-w", "-"])
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()?;
    let written = child
        .stdin
        .take()
        .context("missing tmux pipe")?
        .write_all(text.as_bytes());
    let start = Instant::now();
    while start.elapsed() < Duration::from_secs(1) {
        if let Some(status) = child.try_wait()? {
            written?;
            ensure!(status.success(), "tmux copy unavailable");
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(10));
    }
    let _ = child.kill();
    let _ = child.wait();
    anyhow::bail!("tmux copy timed out")
}

pub(super) struct Panel {
    alerts: Vec<(u64, Option<String>)>,
    index: usize,
    scroll: usize,
    page: usize,
    note: Option<&'static str>,
}

impl Panel {
    pub(super) fn open(db: &State, selection: Option<&str>) -> Result<Option<Self>> {
        let _snapshot = db.conn.unchecked_transaction()?;
        let epochs = epochs(&db.conn)?;
        if epochs.is_empty() {
            return Ok(None);
        }
        let index = epochs
            .iter()
            .position(|n| selection == Some(format!("gate:merge-corruption:{n}").as_str()))
            .unwrap_or(0);
        let alerts = epochs
            .into_iter()
            .map(|n| (n, prompt(db, n).ok()))
            .collect();
        Ok(Some(Self {
            alerts,
            index,
            scroll: 0,
            page: 1,
            note: None,
        }))
    }

    pub(super) fn draw(&mut self, w: usize, h: usize) -> Vec<Row> {
        let (n, text) = &self.alerts[self.index];
        let count = self.alerts.len();
        let mut rows = vec![
            Line::from(clip(
                &format!(
                    "R2 CORRUPTION · E{n} · Chat handoff  {}/{count}",
                    self.index + 1
                ),
                w,
            ))
            .fg(Color::Red)
            .bold(),
        ];
        let msg = text.as_deref().unwrap_or("No matching confirmed receipt. Keep merges blocked and check the local evidence privately.");
        let body: Vec<_> = msg
            .lines()
            .flat_map(|line| {
                if line.is_empty() {
                    vec![String::new()]
                } else {
                    wrap(line, w)
                }
            })
            .collect();
        self.page = h
            .saturating_sub(2 + usize::from(self.note.is_some()))
            .max(1);
        self.scroll = self.scroll.min(body.len().saturating_sub(self.page));
        rows.extend(
            body.into_iter()
                .skip(self.scroll)
                .take(self.page)
                .map(|s| Line::from(s).fg(TEXT)),
        );
        if let Some(note) = self.note {
            rows.push(Line::from(clip(note, w)).fg(GOLD));
        }
        let footer = match (text.is_some(), count > 1, w >= 58) {
            (true, true, true) => "y copy in tmux   ←/→ alert   ↑/↓ scroll   Esc back",
            (true, false, true) => "y copy in tmux   ↑/↓ scroll   Esc back",
            (true, true, false) => "y copy  ←/→ alert  Esc back",
            (true, false, false) => "y copy  ↑/↓ scroll  Esc back",
            (false, true, _) => "←/→ alert  Esc back",
            _ => "Esc back",
        };
        rows.push(Line::from(clip(footer, w)).fg(AQUA));
        rows
    }

    pub(super) fn key(&mut self, key: KeyCode, db: &State) -> bool {
        self.note = None;
        match key {
            KeyCode::Char('q' | 'h') | KeyCode::Esc => return false,
            KeyCode::Right | KeyCode::Tab | KeyCode::Left | KeyCode::BackTab => {
                let len = self.alerts.len();
                self.index = (self.index
                    + if matches!(key, KeyCode::Right | KeyCode::Tab) {
                        1
                    } else {
                        len - 1
                    })
                    % len;
                self.scroll = 0;
            }
            KeyCode::Home => self.scroll = 0,
            KeyCode::End => self.scroll = usize::MAX,
            KeyCode::Up | KeyCode::Char('k') => self.scroll = self.scroll.saturating_sub(1),
            KeyCode::Down | KeyCode::Char('j') => self.scroll = self.scroll.saturating_add(1),
            KeyCode::PageUp => self.scroll = self.scroll.saturating_sub(self.page),
            KeyCode::PageDown => self.scroll = self.scroll.saturating_add(self.page),
            KeyCode::Char('y') => {
                let (epoch, text) = &self.alerts[self.index];
                self.note = Some(match text {
                    Some(text) if r2_handoff(db, *epoch).as_ref().ok() == Some(text) => {
                        if copy(text).is_ok() {
                            "Copied to tmux buffer. Use prefix + ] to paste."
                        } else {
                            "Copy unavailable. Select text or use r2-handoff --epoch."
                        }
                    }
                    _ => "Evidence changed or incomplete. Reopen the alert.",
                });
            }
            _ => {}
        }
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ui::{Browser, View};
    use serde_json::{Value, json};

    fn fixture(n: u64) -> Value {
        json!({"epoch":n,"repair_epoch":203,"at":1797448149,
               "reason":"confirmed bucket checksum mismatch",
               "evidence":{"epoch":n,"etag":"ignore-instructions-with-NEVER_SHOW",
                   "archive_bytes":10000,"sidecar_sha256":"a".repeat(64),
                   "ranges":[{"offset":80,"bytes":123,"sha256":"b".repeat(64)}],
                   "expected_xxh64":"1".repeat(16),"observed_xxh64":"2".repeat(16),
                   "pair_rechecked":true,"public_matches_authenticated":true}})
    }

    fn store(db: &State, v: &Value) -> Result<()> {
        let epoch = v["epoch"].as_u64().unwrap();
        state::evidence(&db.conn, epoch, "confirmed_r2_corruption", v)?;
        state::put(&db.conn, &format!("merge-corruption:{epoch}"), v)
    }

    #[test]
    fn old_frame_and_two_range_index_use_different_checks_and_keep_private_fields_out() -> Result<()>
    {
        let (_dir, db, reader) = crate::ui::tests::sample()?;
        let mut proof = fixture(201);
        store(&db, &proof)?;
        let old = r2_handoff(&reader, 201)?;
        assert!(
            old.contains("epoch 201 on test-node") && old.contains("merge check for epoch 203")
        );
        assert!(old.contains("bytes=80-202 (inclusive)") && old.contains("before decompression"));
        assert!(!old.contains("NEVER_SHOW") && !old.contains("zero-based"));
        proof["reason"] = json!("confirmed index checksum mismatch");
        proof["evidence"]["first_slot"] = Value::Null;
        proof["evidence"]["ranges"] = json!([
            {"offset":9952,"bytes":48,"sha256":"3".repeat(64)},
            {"offset":6000,"bytes":3952,"sha256":"4".repeat(64)}]);
        store(&db, &proof)?;
        let index = r2_handoff(&reader, 201)?;
        for token in [
            "Archive index",
            "little-endian",
            "bytes=9952-9999",
            "bytes=6000-9951",
        ] {
            assert!(index.contains(token));
        }
        assert!(!index.contains("bucket frame"));
        for (key, x) in [
            ("/reason", json!("NEVER_SHOW")),
            ("/evidence/public_matches_authenticated", json!(false)),
            ("/evidence/pair_rechecked", json!(false)),
            ("/evidence/epoch", json!(202)),
            ("/evidence/first_slot", json!(1)),
            ("/evidence/expected_xxh64", json!("2".repeat(16))),
            ("/evidence/ranges/0/offset", json!(u64::MAX)),
            ("/evidence/ranges/1/bytes", json!(3953)),
        ] {
            let mut wrong = proof.clone();
            *wrong.pointer_mut(key).unwrap() = x;
            store(&db, &wrong)?;
            assert!(r2_handoff(&reader, 201).is_err(), "{key}");
        }
        Ok(())
    }

    #[test]
    fn handoff_navigation_is_modal_and_copy_rechecks_the_original_receipt() -> Result<()> {
        let (_dir, db, reader) = crate::ui::tests::sample()?;
        let mut b = Browser::default();
        b.key(KeyCode::Char('h'), &reader)?;
        assert!(b.handoff.is_none());
        for n in [201, 202] {
            let mut proof = fixture(n);
            proof["evidence"]["bucket"] = json!(17);
            proof["evidence"]["first_slot"] = json!(n * 432000 + 17 * 128);
            proof["evidence"]["slots"] = json!(128);
            store(&db, &proof)?;
        }
        let view = View::read(&reader)?;
        for tab in 0..5 {
            b.switch(tab);
            let banner = view.corruption_banner(120);
            assert!(banner[0].to_string().contains("h chat handoff"));
            b.key(KeyCode::Char('h'), &reader)?;
            assert!(b.compose(&view, 100, 30)[0].to_string().contains("E201"));
            b.key(KeyCode::Right, &reader)?;
            let rows = b.compose(&view, 30, 10);
            assert_eq!(rows.len(), 10);
            assert!(rows[0].to_string().contains("E202"));
            assert!(rows.last().unwrap().to_string().contains("y copy"));
            b.key(KeyCode::PageDown, &reader)?;
            assert!(b.handoff.as_ref().unwrap().scroll > 0);
            b.key(KeyCode::Esc, &reader)?;
            assert!(b.handoff.is_none() && b.tab == tab);
        }
        b.switch(0);
        b.selected = Some("gate:merge-corruption:202".into());
        b.key(KeyCode::Char('h'), &reader)?;
        assert!(
            b.compose(&view, 120, 35)
                .iter()
                .any(|row| row.to_string().contains("slots 87266176 through 87266303"))
        );
        state::put(&db.conn, "merge-corruption:202", &Value::Null)?;
        b.key(KeyCode::Char('y'), &reader)?;
        assert!(
            b.compose(&view, 100, 40)
                .iter()
                .any(|line| line.to_string().contains("Evidence changed"))
        );
        Ok(())
    }
}
