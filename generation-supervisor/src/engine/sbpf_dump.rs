//! The known E1000 A3 replay wrote one diagnostic outside the guardian.
//! It stays in the failed attempt until a reviewed successor has landed.
//! These are the original bytes, not a reserialization of the diagnostic.
use super::mismatch::Pins;
use super::*;

const ATTEMPT: &str = "1000-3";

const BYTES: u64 = 7241;
const SIG: &str =
    "65UfdBapvKwUsL3eZ5EgnsuvahmBUorMWz3PUmUQbaCNUv31n96RdYx2ra1dRcLarkg8S4qiDjSwBwgKaFZd1i5M";
const SECOND: &str =
    "5pAubRs31Ak3dAJrAGdBpFvQigva9qYdUhEoeCZgxAbXQ2q1NY1KE3vGc7Q2a9yzsG3W8DrK952CJxy9zqgMBSfu";
const TICKET: &str = "E1000-A3-93746613-563d-4633-95aa-bb6be8eaf41d";
const REPAIR: &str = "357a1c697e4dd2a349e139bc069c0b3fdc91b7d5dfbd0feb2b64645ac1f86664";
const CONFIG: &str = "e0c120bd53d1cacdda68bca1edbb957ad72a1cb0f2c9e9917687db822f4c1560";
pub(super) const ORDER: &str = "30b52ed44687fb42e1525832c3accfe6f8c24b2fef9022b651bdf21a78e7b125";
pub(super) const RESULT: &str = "541128831323dd71d585f7d080564a6def5becd46d311be08533022df9eb0b10";
pub(super) const DRAIN: &str = "3cdc9f9a24f81a54e2cd45a9adc73dde65eb46d42c02641da714d1ad0d625921";
pub(super) const FAILURE: &str = "3a779ea9e403210665801731bab8d16115e0848b272cae06790af78b5b8f918c";
pub(super) const DUMP: &str = "598f5ee83489134984651e8dd98f3b9bdccd6a96e2fb7f89e9b072c8744ec1ac";
pub(super) const PATH: &str = "mismatch-dumps/mismatch-slot431984064-entry45-tx94-offset3-sig65UfdBapvKwUsL3eZ5EgnsuvahmBUorMWz3PUmUQbaCNUv31n96RdYx2ra1dRcLarkg8S4qiDjSwBwgKaFZd1i5M-1798177830.json";

fn coordinates(v: &Value) -> Result<()> {
    let tx = &v["transaction"];
    ensure!(
        v["version"] == 1
            && v["timestamp_unix"] == 1798177830
            && v["slot"] == 431984064
            && v["bank_slot"] == 431984064
            && v["entry_index"] == 45
            && v["tx_index"] == 94
            && v["offset"] == 3
            && v["entry"]["start_index"] == 91
            && v["entry"]["tx_count"] == 4
            && v["expected"] == "Ok(())"
            && v["actual"] == "Err(InstructionError(3, UnsupportedProgramId))"
            && tx["message_version"] == "v0"
            && tx["signatures"] == json!([SIG, SECOND])
            && tx["address_table_lookups"] == json!([])
            && tx["header"]
                == json!({"required_signatures":2,"readonly_signed":1,"readonly_unsigned":10}),
        "wrong E1000 A3 mismatch"
    );
    let ix = tx["instructions"]
        .as_array()
        .context("missing instructions")?;
    let budget = "ComputeBudget111111111111111111111111111111";
    let programs = [
        (10, budget),
        (10, budget),
        (11, "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"),
        (15, "B1x53qgNmAdZMfPVZvu89qDmNn3RpdKajRFXqCzE7UPU"),
    ];
    ensure!(
        ix.len() == programs.len()
            && ix
                .iter()
                .zip(programs)
                .enumerate()
                .all(|(i, (row, (index, program)))| row["index"] == i as u64
                    && row["program_index"] == index
                    && row["program"] == program)
            && ix[3]["accounts"]
                == json!([
                    0, 16, 3, 12, 4, 5, 17, 2, 6, 7, 18, 14, 13, 19, 15, 8, 6, 9, 1
                ]),
        "wrong signed transaction instructions"
    );
    Ok(())
}

pub(super) const PINS: Pins = Pins {
    number: 3,
    kind: "sbpf",
    coordinates,
    attempt: ATTEMPT,
    path: PATH,
    bytes: BYTES,
    dump: DUMP,
    ticket: TICKET,
    repair: REPAIR,
    order: ORDER,
    result: RESULT,
    drain: DRAIN,
    failure: FAILURE,
    config: CONFIG,
};

pub(crate) fn verify(root: &Path) -> Result<()> {
    PINS.verify(root)
}

pub(super) fn committed(db: &State, order: &Order) -> Result<()> {
    PINS.committed(db, order)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn signed_mismatch_has_one_coordinate_and_instruction_sequence() -> Result<()> {
        let mut tx = json!({
            "signatures":[SIG,SECOND], "message_version":"v0", "address_table_lookups":[],
            "header":{"required_signatures":2,"readonly_signed":1,"readonly_unsigned":10}
        });
        let budget = "ComputeBudget111111111111111111111111111111";
        tx["instructions"] = json!([
            {"index":0,"program_index":10,"program":budget},
            {"index":1,"program_index":10,"program":budget},
            {"index":2,"program_index":11,"program":"ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"},
            {"index":3,"program_index":15,"program":"B1x53qgNmAdZMfPVZvu89qDmNn3RpdKajRFXqCzE7UPU",
                "accounts":[0,16,3,12,4,5,17,2,6,7,18,14,13,19,15,8,6,9,1]}
        ]);
        let v = json!({"version":1,"timestamp_unix":1798177830,"slot":431984064,"bank_slot":431984064,
            "entry_index":45,"tx_index":94,"offset":3,"entry":{"start_index":91,"tx_count":4},
            "expected":"Ok(())","actual":"Err(InstructionError(3, UnsupportedProgramId))",
            "transaction":tx});
        coordinates(&v)?;
        assert_eq!(
            PATH,
            format!(
                "mismatch-dumps/mismatch-slot431984064-entry45-tx94-offset3-sig{SIG}-1798177830.json"
            )
        );
        for field in [
            "/version",
            "/timestamp_unix",
            "/slot",
            "/bank_slot",
            "/entry_index",
            "/tx_index",
            "/offset",
            "/entry/start_index",
            "/entry/tx_count",
            "/expected",
            "/actual",
            "/transaction/signatures/0",
            "/transaction/signatures/1",
            "/transaction/address_table_lookups",
            "/transaction/message_version",
            "/transaction/header/required_signatures",
            "/transaction/instructions/0/index",
            "/transaction/instructions/1/program",
            "/transaction/instructions/2/program_index",
            "/transaction/instructions/3/program",
            "/transaction/instructions/3/accounts/17",
        ] {
            let mut wrong = v.clone();
            *wrong.pointer_mut(field).unwrap() = Value::Null;
            assert!(coordinates(&wrong).is_err(), "{field}");
        }
        Ok(())
    }
}
