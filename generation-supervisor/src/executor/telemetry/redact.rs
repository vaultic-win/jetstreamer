//! The repair agent can see this excerpt. Retain complete diagnostic lines,
//! never general logs, opaque identifiers, paths or arbitrary exception text.
//! Reapply exactly the same projection when reading a persisted excerpt.
use std::{borrow::Cow, collections::HashSet, sync::LazyLock};

const LIMIT: usize = 4096;
const MASK: &str = "[redacted]";

// Exact tokens from the replay parent, Firehose, historical IPC and common
// Rust/OS errors. Unrecognized words are opaque, even if short or printable.
// A vocabulary rather than a list of whole messages also preserves wording
// and locations from errors without a ReplayHint.
static WORDS: LazyLock<HashSet<&str>> = LazyLock::new(|| {
    "
    - ... error Error ERROR fatal Fatal FATAL runtime panicked assertion failed index out of bounds
    the a an at by in to for from on with after before while during through until and or but
    is was not has still does than as it had been Caused caused left right
    replay post-firehose generate warmup historical execution transaction entry batch block
    accounts account updates data write writes version live stream contiguous emitted range end
    cursor stalled count unchanged slots slot missing buffered decoded chain evidence requires
    no beyond incomplete mismatch expected Expected actual got received requested returned
    outcome results result fee length signature tick height completion identifies
    terminal bootstrap checkpoint snapshot verification legacy accounts-lt accounts-hash
    bank Bank hash checksum digest genesis archive parent source
    completely complete skipped processed pending entries current invalid Invalid
    corrupt corrupting unsupported overflow unknown stale empty unavailable
    worker request response consumer timeout timed exceeded operation stopped terminated
    closed outstanding exited exiting exit status signal killed unsuccessfully IPC thread
    rejected provided provide pipe I/O read stdin stdout stderr ID
    initialize hello process-entry process-entries freeze-checkpoint export-snapshot ping shutdown
    Runtime Internal Execution InvalidRequest NotInitialized AlreadyInitialized NonMonotonicSlot
    InvalidEntryOrder TransactionDecode MissingLeaderSchedule UnsupportedOperation InvalidGenesis
    ProtocolVersionMismatch
    firehose Reqwest HTTP unexpected fetching Too Many Requests Server
    Service Unavailable Bad Gateway Timeout waiting fully ended connection closed mid-transfer
    reading getting decoding node header handler Entry Transaction Block Reward
    fetch_epoch_stream read_raw_header seek_to_slot read_until_block
    open create load restore verify decode parse process flush spawn start
    directory file filesystem output input bytes allocation memory Memory limit
    No space device disk Disk quota denied Permission permission Cannot cannot allocate
    Broken Connection reset peer refused EOF found Not such exists
    Input os more failure buffer len retrying retry
    "
    .split_ascii_whitespace()
    .collect()
});

// Accept only the color/style escape sequences used by loggers. Reject
// other controls rather than interpreting terminal or hyperlink commands.
fn plain(line: &str) -> Option<Cow<'_, str>> {
    if !line.contains('\x1b') {
        return Some(Cow::Borrowed(line));
    }
    let mut clean = String::with_capacity(line.len());
    let mut rest = line;
    while let Some((before, escape)) = rest.split_once('\x1b') {
        clean.push_str(before);
        let (style, after) = escape.strip_prefix('[')?.split_once('m')?;
        if !style.bytes().all(|b| b.is_ascii_digit() || b == b';') {
            return None;
        }
        rest = after;
    }
    clean.push_str(rest);
    Some(Cow::Owned(clean))
}

fn number(value: &str) -> bool {
    value.len() <= 20
        && value.bytes().all(|b| b.is_ascii_digit())
        && value.parse::<u64>().is_ok()
        && (value == "0" || !value.starts_with('0'))
}

fn allowed(word: &str, previous: &str) -> bool {
    if WORDS.contains(word) {
        return true;
    }
    if let Some((key, value)) = word.split_once('=') {
        return matches!(
            key,
            "slot"
                | "entry"
                | "tx_start"
                | "tx_count"
                | "txs"
                | "cursor_slot"
                | "cursor_entry"
                | "inflight_slot"
                | "inflight_entry"
                | "latest_slot"
                | "last_finalized"
                | "buffered_slots"
                | "highest_seen_slot"
                | "pending_entries"
                | "buffered_txs"
                | "next_entry_index"
        ) && number(value);
    }
    if previous == "after" {
        return word.strip_suffix('s').is_some_and(number);
    }
    matches!(
        previous,
        "slot"
            | "entry"
            | "transaction"
            | "index"
            | "request"
            | "version"
            | "cursor"
            | "end"
            | "count"
            | "status"
            | "signal"
            | "expected"
            | "got"
            | "requested"
            | "received"
            | "for"
            | "of"
            | "is"
            | "ID"
    ) && number(word)
}

fn diagnostic(line: &str) -> bool {
    [
        "error: ",
        "Error: ",
        "ERROR ",
        "ERROR: ",
        "fatal: ",
        "Fatal: ",
        "FATAL: ",
        "fatal runtime error:",
        "Caused by:",
        "caused by:",
        "assertion ",
        "index out of bounds",
        "memory allocation of ",
        "replay cursor at error:",
        "account updates stalled ",
        "post-firehose replay incomplete:",
        "- legacy accounts",
        "- accounts-lt",
        "- ... ",
    ]
    .iter()
    .any(|p| line.starts_with(p))
}

// The recorder can panic flushing an earlier slot. Its sender may then
// report only a disconnected channel. Keep the recorder's own coordinates
// and bounds without forwarding a signature or general panic text.
fn instruction_capacity(line: &str) -> Option<String> {
    const PREFIX: &str = "horizon: transaction conversion failed at slot ";
    let (slot, rest) = line.strip_prefix(PREFIX)?.split_once(" index ")?;
    let (index, rest) = rest.split_once(" sig ")?;
    let (sig, rest) = rest.split_once(": ")?;
    if sig != MASK {
        let encoded = sig.strip_prefix("Some(")?.strip_suffix(')')?;
        let mut bytes = [0; 64];
        if !(64..=88).contains(&encoded.len())
            || bs58::decode(encoded).onto(&mut bytes).ok()? != bytes.len()
        {
            return None;
        }
    }
    let (field, rest) = rest.split_once(": length ")?;
    if !matches!(
        field,
        "instruction.accounts"
            | "instruction.data"
            | "message.instructions"
            | "message.instructions.bytes"
    ) {
        return None;
    }
    let (len, max) = rest.split_once(" exceeds inline capacity ")?;
    if ![slot, index, len, max].into_iter().all(number)
        || len.parse::<u64>().ok()? <= max.parse::<u64>().ok()?
    {
        return None;
    }
    Some(format!(
        "{PREFIX}{slot} index {index} sig {MASK}: {field}: length {len} exceeds inline capacity {max}"
    ))
}

fn render(text: &str) -> Option<String> {
    let line = plain(text)?;
    let line = line.trim_matches([' ', '\t']);
    let panic = line.starts_with("thread '") && line.contains("' panicked at ");
    if !panic && !diagnostic(line) {
        return instruction_capacity(line);
    }
    if line.chars().any(|c| c.is_control() && c != '\t') {
        return None;
    }
    if panic {
        return Some("thread '[redacted]' panicked at [redacted]".into());
    }
    // Keep exact node diagnostics without admitting arbitrary channel names,
    // panic payloads or worker messages into the general vocabulary.
    if matches!(
        line,
        "error: ready entry channel closed: sending on a disconnected channel"
            | "error: ready-entry consumer panicked before verified drainage"
            | "error: ready-entry drainage cancelled before channel exhaustion"
            | "error: ready-entry drainage cancelled before execution"
            | "error: ready-entry drainage cancelled during execution"
    ) {
        return Some(line.to_owned());
    }
    let mut output = String::new();
    let mut previous = "";
    let mut masked = false;
    for token in line.split_ascii_whitespace() {
        let word = token.strip_prefix('(').unwrap_or(token);
        let word = word.strip_suffix([':', ',', ';']).unwrap_or(word);
        let word = word.strip_suffix(')').unwrap_or(word);
        let rejection = output.ends_with("worker rejected the request");
        let keep = if rejection {
            token.starts_with('(') && token.ends_with("):") && WORDS.contains(word)
        } else {
            allowed(word, previous) || output.ends_with("(os error") && number(word)
        };
        if keep || !masked {
            if !output.is_empty() {
                output.push(' ');
            }
            output.push_str(if keep { token } else { MASK });
            if output.len() > LIMIT {
                return None;
            }
        }
        masked = !keep;
        previous = if keep { word } else { "" };
        // Worker rejection details are free-form. Even words in our
        // vocabulary must not be copied from a worker-provided message.
        if rejection {
            if keep {
                output.push_str(" [redacted]");
            }
            break;
        }
        // A credential may contain multiple words and numbers, including
        // individually allowed ones. Omit everything after its marker.
        if !keep {
            let lower = word.to_ascii_lowercase();
            if [
                "auth",
                "token",
                "bearer",
                "password",
                "key",
                "credential",
                "secret",
                "cookie",
                "x-amz-",
            ]
            .iter()
            .any(|s| lower.contains(s))
            {
                break;
            }
        }
    }
    (output.len() <= LIMIT && diagnostic(&output)).then_some(output)
}

pub(super) fn append(tail: &mut String, line: &[u8]) {
    let Some(message) = std::str::from_utf8(line).ok().and_then(render) else {
        return;
    };
    if tail.rsplit('\n').next() == Some(message.as_str()) {
        return;
    }
    // Never truncate a rendered line. Noise and progress cannot evict the
    // last complete error, even when the raw retry buffer is already full.
    while !tail.is_empty() && tail.len() + message.len() + 1 > LIMIT {
        let end = tail.find('\n').map_or(tail.len(), |i| i + 1);
        tail.drain(..end);
    }
    if !tail.is_empty() {
        tail.push('\n');
    }
    tail.push_str(&message);
}

pub(crate) fn safe_replay_stderr(s: &str) -> bool {
    if s.is_empty() || s.len() > LIMIT {
        return false;
    }
    let mut canonical = String::new();
    for line in s.split('\n') {
        append(&mut canonical, line.as_bytes());
    }
    canonical == s
}
