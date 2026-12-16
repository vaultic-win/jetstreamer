//! A checked error can report a site, never a production retry point.
//! Neither a sampled cursor nor the surrounding batch identifies the failure.
use serde_json::Value;

#[derive(PartialEq, Eq, Copy, Clone, Debug)]
pub(super) struct Site {
    pub(super) slot: u64,
    signature: FailureKind,
}

#[derive(PartialEq, Eq, Copy, Clone, Debug)]
enum FailureKind {
    Execution(u64, u64), // entry, transaction
    SignatureMismatch(u64, u64),
    Fee(u64, u64),
    EntryTimeout(u64, u64, u64), // entry, first transaction, count
    LegacyHash,
    AccountsLtHash,
}

fn number(text: &str) -> Option<u64> {
    if text.starts_with('+') || (text.len() > 1 && text.starts_with('0')) {
        return None;
    }
    text.parse().ok()
}

fn entry(text: &str) -> Option<(u64, u64)> {
    let (slot, index) = text.split_once(" entry ")?;
    Some((number(slot)?, number(index)?))
}

fn historical(message: &str) -> Option<Site> {
    let (kind, slot, index, transaction) = crate::executor::historical_transaction(message)?;
    let signature = match kind {
        "execution" => {
            let (tx, outcomes) = transaction.split_once(" signature [redacted] expected ")?;
            let (expected, actual) = outcomes.split_once(" got ")?;
            // Either side can contain a nested instruction error.
            if ![expected, actual]
                .iter()
                .all(|v| matches!(*v, "[redacted]" | "[redacted] error: [redacted]"))
            {
                return None;
            }
            FailureKind::Execution(index, number(tx)?)
        }
        "signature" => FailureKind::SignatureMismatch(index, number(transaction)?),
        "fee" => {
            let (tx, values) = transaction.split_once(": expected ")?;
            let (expected, got) = values.split_once(", got ")?;
            if number(expected)? == number(got)? {
                return None;
            }
            FailureKind::Fee(index, number(tx)?)
        }
        _ => return None,
    };
    Some(Site { slot, signature })
}

/// Accept only the complete, sanitized excerpt from checked_failure.
pub(super) fn site(diagnostic: &Value) -> Option<Site> {
    let excerpt = diagnostic.get("stderr_excerpt")?.as_str()?;
    let message = excerpt.strip_prefix("error: ")?;
    let hash = match diagnostic.get("stderr_hint")?.as_str()? {
        "transaction_mismatch" => return historical(message),
        "entry_timeout" => {
            let cause = message.strip_prefix("entry execution exceeded timeout: slot ")?;
            let (point, range) = cause.split_once(" tx_start=")?;
            let (slot, index) = entry(point)?;
            let range = range.strip_suffix(" [redacted]")?;
            let (start, count) = range.split_once(" tx_count=")?;
            let signature = FailureKind::EntryTimeout(index, number(start)?, number(count)?);
            return Some(Site { slot, signature });
        }
        "hash_mismatch" => message,
        "snapshot_verification" => message.strip_prefix("snapshot verification failed:\n- ")?,
        _ => return None,
    };
    let (kind, location) = hash.split_once(" hash mismatch at slot ")?;
    let slot = number(location.strip_suffix(": expected [redacted] got [redacted]")?)?;
    let signature = match kind {
        "legacy accounts" => FailureKind::LegacyHash,
        "accounts-lt" => FailureKind::AccountsLtHash,
        _ => return None,
    };
    Some(Site { slot, signature })
}

pub(crate) fn execution_site(diagnostic: &Value) -> Option<u64> {
    let failure = site(diagnostic)?;
    matches!(failure.signature, FailureKind::Execution(..)).then_some(failure.slot)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    const MISMATCH: &str = "transaction_mismatch";
    const BATCH: &str = "error: historical worker batch failed from slot 127007998 entry 143 through slot 127008001 entry 119: entry response consumer failed: historical execution mismatch at slot 127008001 entry 0 transaction 0 signature [redacted] expected [redacted] got [redacted] error: [redacted]";

    fn parse(hint: &str, excerpt: &str) -> Option<Site> {
        site(&json!({"stderr_hint": hint, "stderr_excerpt": excerpt}))
    }

    #[test]
    fn uses_the_inner_failure_even_when_the_sample_lags_or_leads() {
        let actual = parse(MISMATCH, BATCH).unwrap();
        assert_eq!(actual.slot, 127008001);
        for slot in [127007998, 127008400] {
            assert_eq!(
                site(&json!({"slot": slot, "stderr_hint": MISMATCH, "stderr_excerpt": BATCH})),
                Some(actual)
            );
        }
        let cause = BATCH.split_once("consumer failed: ").unwrap().1;
        for prefix in [
            "error: ",
            "error: historical worker failed at slot 127008001 entry 0: ",
        ] {
            assert_eq!(parse(MISMATCH, &format!("{prefix}{cause}")), Some(actual));
        }
    }

    #[test]
    fn either_outcome_can_include_a_redacted_instruction_error() {
        let both = BATCH.replace(
            "expected [redacted]",
            "expected [redacted] error: [redacted]",
        );
        let site = parse(MISMATCH, BATCH).unwrap();
        assert_eq!(parse(MISMATCH, &both), Some(site));
        assert_eq!(
            parse(MISMATCH, both.strip_suffix(" error: [redacted]").unwrap()),
            Some(site)
        );
        assert!(parse(MISMATCH, &format!("{both} error: [redacted]")).is_none());
        assert!(parse(MISMATCH, &both.replace("error: [redacted]", "error: other")).is_none());
    }

    #[test]
    fn distinguishes_coordinates_and_failure_kinds() {
        let original = parse(MISMATCH, BATCH).unwrap();
        for (from, to) in [
            ("at slot 127008001", "at slot 127008000"),
            ("entry 0", "entry 1"),
            ("transaction 0", "transaction 1"),
        ] {
            assert_ne!(parse(MISMATCH, &BATCH.replace(from, to)).unwrap(), original);
        }
        let sig = "error: historical signature mismatch at slot 127008001 entry 0 transaction 0";
        let fee = "error: historical fee mismatch at slot 127008001 entry 0 transaction 0: expected 0, got 1";
        let signature = parse(MISMATCH, sig).unwrap();
        let fee = parse(MISMATCH, fee).unwrap();
        assert_ne!(signature, original);
        assert_ne!(fee, original);
        assert_ne!(signature, fee);
    }

    #[test]
    fn rejects_unrelated_conflicting_or_partial_reports() {
        for excerpt in [
            BATCH.replace("at slot 127008001", "at slot 127007998"),
            BATCH.replace("entry 0", "entry 120"),
            BATCH.replace("from slot 127007998", "from slot 127008002"),
            BATCH.replace("transaction 0", "transaction +1"),
            BATCH.replace("entry 0", "entry 01"),
            BATCH.replace("transaction 0", "transaction 18446744073709551616"),
            BATCH.replace("consumer failed", "worker failed"),
            BATCH.replace(" got [redacted] error: [redacted]", ""),
            format!("{BATCH}\nerror: historical signature mismatch at slot 42 entry 1 transaction 0"),
            "error: historical worker failed at slot 42 entry 0: historical signature mismatch at slot 42 entry 1 transaction 0".into(),
        ] {
            assert_eq!(parse(MISMATCH, &excerpt), None, "{excerpt}");
        }
    }

    #[test]
    fn never_falls_back_to_a_slot_cursor_or_untyped_excerpt() {
        assert_eq!(site(&json!({"slot": 42, "stderr_hint": MISMATCH})), None);
        assert_eq!(site(&json!({"stderr_excerpt": BATCH})), None);
        for hint in [
            "unknown",
            "worker_failure",
            "hash_mismatch",
            "entry_timeout",
        ] {
            assert_eq!(parse(hint, BATCH), None);
        }
        assert_eq!(parse(MISMATCH, "[redacted]"), None);
        assert_eq!(
            parse("logger_abort", "replay cursor at error: slot=42 entry=1"),
            None
        );
    }

    #[test]
    fn a_single_snapshot_bullet_matches_the_same_direct_hash_failure() {
        let hash = "legacy accounts hash mismatch at slot 42: expected [redacted] got [redacted]";
        let direct = parse("hash_mismatch", &format!("error: {hash}")).unwrap();
        assert_eq!(direct.slot, 42);
        let bullet = format!("error: snapshot verification failed:\n- {hash}");
        assert_eq!(parse("snapshot_verification", &bullet), Some(direct));
        let other = bullet.replace("legacy accounts", "accounts-lt");
        assert_ne!(parse("snapshot_verification", &other).unwrap(), direct);
        assert_eq!(
            parse("snapshot_verification", &format!("{bullet}\n- {hash}")),
            None
        );
    }

    #[test]
    fn timeout_identity_includes_the_transaction_range() {
        let msg = "error: entry execution exceeded timeout: slot 42 entry 7 tx_start=1 tx_count=3 [redacted]";
        let timeout = parse("entry_timeout", msg).unwrap();
        assert_eq!(timeout.slot, 42);
        for (field, changed) in [("tx_start=1", "tx_start=2"), ("tx_count=3", "tx_count=2")] {
            assert_ne!(
                parse("entry_timeout", &msg.replace(field, changed)).unwrap(),
                timeout
            );
        }
        assert_eq!(
            parse("entry_timeout", &msg.replace(" tx_count=3", "")),
            None
        );
    }
}
