//! Closed projection of HistoricalReplay::verify_outcomes. No signature or
//! arbitrary worker text survives parsing.
use serde::{
    Deserialize, Serialize,
    de::value::{Error, StrDeserializer},
};

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(crate) struct Mismatch {
    pub(crate) slot: u64,
    entry: u64,
    transaction: u64,
    // A one-way check against a public finalized transaction. Older
    // guardians and missing signatures allow only a positional comparison.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    signature_sha256: Option<String>,
    expected: Outcome,
    actual: Outcome,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
enum Outcome {
    Success,
    Error(TransactionError),
}

// Match historical-runtime/protocol-schema without accepting future variants
// implicitly. Serde's enum names also serve as the parser's unit-variant list.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
enum TransactionError {
    AccountInUse,
    AccountLoadedTwice,
    AccountNotFound,
    ProgramAccountNotFound,
    InsufficientFundsForFee,
    InvalidAccountForFee,
    DuplicateSignature,
    BlockhashNotFound,
    InstructionError {
        instruction_index: u8,
        error: InstructionError,
    },
    CallChainTooDeep,
    MissingSignatureForFee,
    InvalidAccountIndex,
    SignatureFailure,
    InvalidProgramForExecution,
    SanitizeFailure,
    ClusterMaintenance,
    AccountBorrowOutstanding,
    WouldExceedMaxBlockCostLimit,
    UnsupportedVersion,
    InvalidWritableAccount,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
enum InstructionError {
    GenericError,
    InvalidArgument,
    InvalidInstructionData,
    InvalidAccountData,
    AccountDataTooSmall,
    InsufficientFunds,
    IncorrectProgramId,
    MissingRequiredSignature,
    AccountAlreadyInitialized,
    UninitializedAccount,
    UnbalancedInstruction,
    ModifiedProgramId,
    ExternalAccountLamportSpend,
    ExternalAccountDataModified,
    ReadonlyLamportChange,
    ReadonlyDataModified,
    DuplicateAccountIndex,
    ExecutableModified,
    RentEpochModified,
    NotEnoughAccountKeys,
    AccountDataSizeChanged,
    AccountNotExecutable,
    AccountBorrowFailed,
    AccountBorrowOutstanding,
    DuplicateAccountOutOfSync,
    Custom(u32),
    InvalidError,
    ExecutableDataModified,
    ExecutableLamportChange,
    ExecutableAccountNotRentExempt,
    UnsupportedProgramId,
    CallDepth,
    MissingAccount,
    ReentrancyNotAllowed,
    MaxSeedLengthExceeded,
    InvalidSeeds,
    InvalidRealloc,
    ComputationalBudgetExceeded,
    PrivilegeEscalation,
    ProgramEnvironmentSetupFailure,
    ProgramFailedToComplete,
    ProgramFailedToCompile,
    Immutable,
    IncorrectAuthority,
    BorshIoError,
    AccountNotRentExempt,
    InvalidAccountOwner,
    ArithmeticOverflow,
    UnsupportedSysvar,
    IllegalOwner,
}

fn number<T: std::str::FromStr>(s: &str) -> Option<T> {
    if !s.bytes().all(|b| b.is_ascii_digit()) || (s.starts_with('0') && s.len() > 1) {
        return None;
    }
    s.parse().ok()
}

fn entry(s: &str) -> Option<(u64, u64)> {
    let (slot, index) = s.split_once(" entry ")?;
    Some((number(slot)?, number(index)?))
}

// Use the same inner coordinate and enclosing batch bounds for capture
// and the monitor, including receipts from earlier guardians.
pub(crate) fn historical_transaction(msg: &str) -> Option<(&str, u64, u64, &str)> {
    let (bounds, cause) =
        if let Some(batch) = msg.strip_prefix("historical worker batch failed from slot ") {
            let (range, cause) = batch.split_once(": ")?;
            let (start, end) = range.split_once(" through slot ")?;
            (Some(entry(start)?..=entry(end)?), cause)
        } else if let Some(single) = msg.strip_prefix("historical worker failed at slot ") {
            let (at, cause) = single.split_once(": ")?;
            let point = entry(at)?;
            (Some(point..=point), cause)
        } else {
            (None, msg)
        };
    let cause = cause
        .strip_prefix("entry response consumer failed: ")
        .unwrap_or(cause);
    let (kind, location) = cause
        .strip_prefix("historical ")?
        .split_once(" mismatch at slot ")?;
    let (point, tx) = location.split_once(" transaction ")?;
    let (slot, index) = entry(point)?;
    if bounds.is_some_and(|range| !range.contains(&(slot, index))) {
        return None;
    }
    Some((kind, slot, index, tx))
}

fn location(line: &str) -> Option<((u64, u64, u64), &str)> {
    let ("execution", slot, index, tx) = historical_transaction(line.strip_prefix("error: ")?)?
    else {
        return None;
    };
    let (tx, rest) = tx.split_once(" signature ")?;
    Some(((slot, index, number(tx)?), rest))
}

impl Outcome {
    fn parse(s: &str) -> Option<Self> {
        if s == "None" {
            return Some(Self::Success);
        }
        let name = s.strip_prefix("Some(")?.strip_suffix(')')?;
        let Some(inner) = name.strip_prefix("InstructionError { instruction_index: ") else {
            return Some(Self::Error(
                TransactionError::deserialize(StrDeserializer::<Error>::new(name)).ok()?,
            ));
        };
        let (idx, name) = inner.strip_suffix(" }")?.split_once(", error: ")?;
        let error = if let Some(custom) = name.strip_prefix("Custom(") {
            InstructionError::Custom(number(custom.strip_suffix(')')?)?)
        } else {
            InstructionError::deserialize(StrDeserializer::<Error>::new(name)).ok()?
        };
        Some(Self::Error(TransactionError::InstructionError {
            instruction_index: number(idx)?,
            error,
        }))
    }

    fn projection(&self) -> &'static str {
        match self {
            Self::Error(TransactionError::InstructionError { .. }) => {
                "[redacted] error: [redacted]"
            }
            _ => "[redacted]",
        }
    }
}

impl Mismatch {
    pub(crate) fn parse(line: &[u8]) -> Option<Self> {
        if line.len() > super::LINE_LIMIT {
            return None;
        }
        let ((slot, entry, transaction), rest) = location(std::str::from_utf8(line).ok()?)?;
        let (signature, outcomes) = rest.split_once(": expected ")?;
        let signature_sha256 = if signature == "<none>" {
            None
        } else {
            let mut bytes = [0u8; 64];
            if bs58::decode(signature).onto(&mut bytes).ok()? != bytes.len() {
                return None;
            }
            Some(crate::state::sha(bytes))
        };
        let (expected, actual) = outcomes.split_once(", got ")?;
        let value = Self {
            slot,
            entry,
            transaction,
            signature_sha256,
            expected: Outcome::parse(expected)?,
            actual: Outcome::parse(actual)?,
        };
        let mut excerpt = String::new();
        super::redact::append(&mut excerpt, line);
        value.matches(&excerpt).then_some(value)
    }

    pub(crate) fn matches(&self, redacted: &str) -> bool {
        let Some((point, rest)) = location(redacted) else {
            return false;
        };
        point == (self.slot, self.entry, self.transaction)
            && self
                .signature_sha256
                .as_ref()
                .is_none_or(|s| s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit()))
            && self.expected != self.actual
            && rest
                == format!(
                    "[redacted] expected {} got {}",
                    self.expected.projection(),
                    self.actual.projection()
                )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    const BATCH: &str = "historical worker batch failed from slot 41 entry 7 through slot 42 entry 3: entry response consumer failed: ";
    const SINGLE: &str = "historical worker failed at slot 42 entry 2: ";
    const CUSTOM: &str = "Some(InstructionError { instruction_index: 1, error: Custom(123) })";

    fn line(prefix: &str, expected: &str, actual: &str) -> String {
        format!(
            "error: {prefix}historical execution mismatch at slot 42 entry 2 transaction 5 signature <none>: expected {expected}, got {actual}"
        )
    }

    #[test]
    fn captures_only_closed_outcomes_and_inner_coordinates() {
        let raw = line(BATCH, "None", CUSTOM).replace("<none>", &"1".repeat(64));
        let mismatch = Mismatch::parse(raw.as_bytes()).unwrap();
        let mut value = serde_json::to_value(&mismatch).unwrap();
        assert_eq!(
            value,
            json!({
                "slot": 42, "entry": 2, "transaction": 5, "expected": "Success", "signature_sha256":crate::state::sha([0;64]),
                "actual": {"Error":{"InstructionError":{"instruction_index":1, "error":{"Custom":123}}}}
            })
        );
        let redacted = format!(
            "error: {BATCH}historical execution mismatch at slot 42 entry 2 transaction 5 signature [redacted] expected [redacted] got [redacted] error: [redacted]"
        );
        assert!(mismatch.matches(&redacted));
        for forged in [
            redacted.replace("entry 3", "entry 1"),
            redacted.replace("entry 2", "entry 0"),
            redacted.replace("transaction 5", "transaction 4"),
            redacted.replace(" error: [redacted]", ""),
            format!("{redacted}\n{redacted}"),
        ] {
            assert!(!mismatch.matches(&forged));
        }
        value["actual"]["Error"]["InstructionError"]["message"] = json!("opaque");
        assert!(serde_json::from_value::<Mismatch>(value).is_err());
    }

    #[test]
    fn round_trips_instruction_errors_on_either_side_and_unit_variants() {
        let borsh = CUSTOM.replace("Custom(123)", "BorshIoError");
        for (left, right) in [
            (CUSTOM, "None"),
            (borsh.as_str(), CUSTOM),
            ("Some(SignatureFailure)", "Some(AccountBorrowOutstanding)"),
        ] {
            for prefix in ["", SINGLE, BATCH] {
                let raw = line(prefix, left, right);
                let mismatch = Mismatch::parse(raw.as_bytes()).unwrap();
                let bytes = serde_json::to_vec(&mismatch).unwrap();
                assert_eq!(
                    serde_json::from_slice::<Mismatch>(&bytes).unwrap(),
                    mismatch
                );
            }
        }
    }

    #[test]
    fn rejects_legacy_opaque_out_of_range_partial_and_conflicting_input() {
        let good = line(SINGLE, "None", CUSTOM);
        for raw in [
            line("", "None", "Some(Custom(2))"),
            line("", "None", "Some(InstructionError(1, Custom(2)))"),
            line("", "None", "Some(Opaque)"),
            line("", CUSTOM, CUSTOM),
            line(
                "historical worker rejected the request (Execution): ",
                "None",
                CUSTOM,
            ),
            good.replace("<none>", "opaque"),
            good.replace("index: 1", "index: 256"),
            good.replace("123", "4294967296"),
            good.replace("123", "+1"),
            good.replace("123", "01"),
            good.replace("Custom(123)", "BorshIoError(secret)"),
            good.replacen("entry 2", "entry 3", 1),
            format!("{good}\n{good}"),
            good.replace("<none>", &"1".repeat(super::super::LINE_LIMIT)),
        ] {
            assert!(Mismatch::parse(raw.as_bytes()).is_none());
        }
        for end in 0..good.len() {
            assert!(Mismatch::parse(&good.as_bytes()[..end]).is_none());
        }
    }
}
