//! Private, append-only conversation. Imported records are context only.
//! Leases, coordinator decisions and authority stay in host-local settings.
use super::*;
use crate::repair::provider::safe;
use rusqlite::Connection;

const KIND: &str = "lane_conversation_v1";

fn envelope(n: u64, history: &[V], message: V) -> Result<V> {
    let prior = history.last().map(|v| &v["digest"]);
    let body = json!({"epoch":n,"seq":history.len()+1,"prior":prior,"message":message});
    Ok(json!({"digest":sha(serde_json::to_vec(&body)?),"body":body}))
}

pub(crate) fn validate(epoch: u64, history: &[V]) -> Result<()> {
    for (i, entry) in history.iter().enumerate() {
        let m = &entry["body"]["message"];
        let raw = serde_json::to_string(m)?;
        ensure!(
            m.is_object()
                && m["epoch"] == epoch
                && matches!(
                    m["role"].as_str(),
                    Some("agent" | "controller" | "prior_review")
                )
                && raw.len() <= 128 * 1024
                && safe(&raw)
                && envelope(epoch, &history[..i], m.clone())? == *entry,
            "invalid epoch conversation"
        );
    }
    Ok(())
}

pub(crate) fn export(c: &Connection, epoch: u64) -> Result<Vec<V>> {
    let mut stmt =
        c.prepare("SELECT sha,data FROM evidence WHERE epoch=? AND kind=? ORDER BY rowid")?;
    let mut history = Vec::new();
    for r in stmt.query_map(params![epoch, KIND], |r| {
        Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
    })? {
        let (digest, raw) = r?;
        ensure!(sha(&raw) == digest, "conversation evidence changed");
        history.push(serde_json::from_str(&raw)?);
    }
    validate(epoch, &history)?;
    ensure!(
        get::<String>(c, &format!("chat-head:{epoch}"))?.as_deref()
            == history.last().and_then(|e| e["digest"].as_str()),
        "conversation truncated"
    );
    Ok(history)
}

pub(crate) fn import(c: &Connection, epoch: u64, history: &[V]) -> Result<()> {
    ensure!(
        !c.is_autocommit(),
        "conversation requires custody transaction"
    );
    validate(epoch, history)?;
    let local = export(c, epoch)?;
    ensure!(history.starts_with(&local), "conflicting epoch histories");
    for entry in &history[local.len()..] {
        evidence(c, epoch, KIND, entry)?;
    }
    if let Some(last) = history.last() {
        put(c, &format!("chat-head:{epoch}"), &last["digest"])?;
    }
    Ok(())
}

pub(super) fn append(c: &Connection, epoch: u64, message: V) -> Result<String> {
    ensure!(
        !c.is_autocommit(),
        "conversation requires controller transaction"
    );
    let mut entries = export(c, epoch)?;
    entries.push(envelope(epoch, &entries, message)?);
    validate(epoch, &entries)?;
    let last = entries.last().unwrap();
    evidence(c, epoch, KIND, last)?;
    put(c, &format!("chat-head:{epoch}"), &last["digest"])?;
    Ok(last["digest"]
        .as_str()
        .context("missing chat digest")?
        .into())
}

// Long-running goals can emit many messages before a disposition. Split
// only oversized replies, preserving every approved text and its order.
pub(super) fn append_response(c: &Connection, n: u64, mut message: V) -> Result<()> {
    if serde_json::to_vec(&message)?.len() > 128 * 1024 {
        let comments = message["reply"]["comments"].take();
        for (index, comment) in comments
            .as_array()
            .context("missing agent comments")?
            .iter()
            .enumerate()
        {
            let mut text = comment.as_str().context("agent comment is not text")?;
            let mut offset = 0;
            while !text.is_empty() {
                let end = text.floor_char_boundary(text.len().min(16 * 1024));
                append(
                    c,
                    n,
                    json!({"epoch":n,"role":"agent","context":message["context"],
                    "turn":message["turn"],"index":index,"offset":offset,"text":&text[..end]}),
                )?;
                offset += end;
                text = &text[end..];
            }
        }
        message["reply"]["comments"] = json!([]);
        message["separate_comments"] = json!(true);
    }
    append(c, n, message).map(drop)
}

// Import old, already filtered advisor replies once. No raw worker logs,
// provider event streams, executable requests or local credentials travel.
pub(super) fn seed(c: &Connection, n: u64) -> Result<()> {
    let mut history = export(c, n)?;
    let mut q=c.prepare("SELECT sha,data FROM evidence WHERE epoch=? AND kind IN ('replay_investigation_advice','recovery_advice') ORDER BY rowid")?;
    for row in q.query_map([n], |r| {
        Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
    })? {
        let (digest, raw) = row?;
        ensure!(sha(&raw) == digest, "prior advice changed");
        if history
            .iter()
            .any(|h| h["body"]["message"]["source"] == digest)
        {
            continue;
        }
        let reply: V = serde_json::from_str(&raw)?;
        let m = json!({"role":"prior_review","epoch":n,"source":digest,"reply":reply});
        history.push(envelope(n, &history, m)?);
    }
    import(c, n, &history)
}

// Keep the full transcript for handoff and diagnostics. Bound each prompt
// independently, always including the latest exchange and context references.
pub(super) fn recent(c: &Connection, n: u64) -> Result<V> {
    let all = export(c, n)?;
    let mut remaining = 96 * 1024usize;
    let mut start = all.len();
    for entry in all.iter().rev() {
        let len = serde_json::to_vec(entry)?.len();
        if len > remaining {
            break;
        }
        remaining -= len;
        start -= 1;
    }
    Ok(json!({"older_records":start,"messages":all[start..]}))
}

#[cfg(test)]
pub(crate) fn fixture(c: &Connection, epoch: u64) -> Result<()> {
    let savepoint = c.unchecked_transaction()?;
    append(
        c,
        epoch,
        json!({"epoch":epoch,"role":"agent","summary":"check the last written slot"}),
    )?;
    savepoint.commit()?;
    Ok(())
}
