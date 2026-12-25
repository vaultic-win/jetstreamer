//! Exact failed E1000 A4 authorization. Only the reviewed A5 successor
//! may supersede these bytes, and retirement still requires a landing.
use super::mismatch::Pins;
use super::*;

const ATTEMPT: &str = "1000-4";
const BYTES: u64 = 3311;
const TICKET: &str = "E1000-A4-d00f437c-46cf-41a1-b368-a450832612fa";
const REPAIR: &str = "2e7ac3bc35bed5beaddfe4243fd2278c4424ba2ed82249dbecdc998b284a9778";
const CONFIG: &str = "17d1506959fd30da735280b2d13dad3bf49ca48fe0071e55f91a1cf5753e89c0";
pub(super) const ORDER: &str = "b4086d9dae540e7d245d66da7c393c178d7cb23312495c67ab14ff2eb4ffa99d";
pub(super) const RESULT: &str = "5946f548b057cf7e6b8fcf4749185cb533355f8874a0cce716f1c84d6b63cb39";
pub(super) const DRAIN: &str = "5977bc555d1ea6d0586123750d7e997ecdf5ad40390fba1a6a6196bd1705215b";
pub(super) const FAILURE: &str = "0711c4214afdea1e81acb8c58f5fb34740cb58538e73ada0d5aa91025c6e6508";
pub(super) const DUMP: &str = "e956f9676f242b0956faeccfe73758cbd7b7a899ca3db50cdbc6166c6ef3dd06";
pub(super) const BEFORE_SHA: &str =
    "0e8d38fb0ac16d3b1f764daf5501bfadd7f885e61670c0cb9a630d813b23eb1a";
pub(super) const AFTER_SHA: &str =
    "fe57e14d1031d73c9337c5f7f5a14e65ae1aeb5506c74ec26625850e4f47a014";
const PATH: &str = "mismatch-dumps/mismatch-slot431988464-entry0-tx0-offset0-sig55URoKGFZwAWLMjer1EWC8Rxksx4qqAKNZ6HK89UjF4CocaKUn8V6XupvF4xXFqjvpcAGd5gqKTb7oiUBAuB79ot-1798209774.json";
const SIGNATURES: [&str; 2] = [
    "55URoKGFZwAWLMjer1EWC8Rxksx4qqAKNZ6HK89UjF4CocaKUn8V6XupvF4xXFqjvpcAGd5gqKTb7oiUBAuB79ot",
    "4ezZKmeh2SGgACj6PitYKoTDawYqSgY4c7UaFGjtrAyKMHqzrgSUHTjb8ShB63CVyuj9y1AT5bsnSDKhFUGCETCA",
];
const KEYS: [&str; 5] = [
    "6pc4Y3rWpob8945fSjAcoN3AZYT466X6JHgXgZbcibLj",
    "RoYFUUD7QD9aQ34UCMcwfye8dC5YvJeXz2J3mmoy5S4",
    "2ayMCC4aizr8RGg5ptXYqu8uoxW1whNek1hE1zaAd58z",
    "SysvarC1ock11111111111111111111111111111111",
    "Vote111111111111111111111111111111111111111",
];
const DATA: &str = "Hibzn6uTxrHWXLsWwEMNc1VMkGhmvbMPyJXWVsZTrdxm6GUtwhQTskGyYMrT2sQzmJ9WamgknpzPciyuYv22XTgxLxGwhBES7BQs8HCAk6v4xAq6jiUMaoFxYBGVZpEYnLcok2r47bo4E4GxxPWbQEz2NR9yQiswUw12wAPtbrg3apMZPDTWMXJBZfZ5aRDvxnHRRPUpyg9A3iF";
const BLOCKHASH: &str = "EWN3GtrFQBNbYMdPaLZ2gAVjd6ji1oXKirDcf3Ye9fUq";

fn coordinates(v: &Value) -> Result<()> {
    let tx = &v["transaction"];
    let keys = tx["static_keys"]
        .as_array()
        .context("missing vote accounts")?;
    let [ix] = tx["instructions"]
        .as_array()
        .context("missing vote instructions")?
        .as_slice()
    else {
        bail!("expected exactly one vote instruction")
    };
    ensure!(
        v["version"] == 1
            && v["timestamp_unix"] == 1798209774
            && v["slot"] == 431988464
            && v["bank_slot"] == 431988464
            && v["entry_index"] == 0
            && v["tx_index"] == 0
            && v["offset"] == 0
            && v["entry"]["start_index"] == 0
            && v["entry"]["tx_count"] == 1
            && v["expected"] == "Ok(())"
            && v["actual"] == "Err(InstructionError(0, InvalidInstructionData))"
            && tx["message_version"] == "legacy"
            && tx["signatures"] == json!(SIGNATURES)
            && tx["recent_blockhash"] == BLOCKHASH
            && tx["address_table_lookups"] == json!([])
            && tx["header"]
                == json!({"required_signatures":2,"readonly_signed":1,"readonly_unsigned":2})
            && keys.len() == KEYS.len()
            && keys
                .iter()
                .zip(KEYS)
                .enumerate()
                .all(|(i, (k, key))| k["index"] == i && k["key"] == key)
            && ix["index"] == 0
            && ix["program_index"] == 4
            && ix["program"] == KEYS[4]
            && ix["accounts"] == json!([2, 3, 1, 1])
            && ix["data_len"] == 152
            && ix["data_bs58"] == DATA,
        "wrong E1000 A4 signed vote or mismatch"
    );
    Ok(())
}

pub(super) const PINS: Pins = Pins {
    number: 4,
    kind: "vote",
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

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exactly_one_legacy_vote_and_two_signatures() -> Result<()> {
        let keys: Vec<_> = KEYS
            .iter()
            .enumerate()
            .map(|(i, k)| json!({"index":i,"key":k}))
            .collect();
        let v = json!({"version":1,"timestamp_unix":1798209774,"slot":431988464,"bank_slot":431988464,"entry_index":0,"tx_index":0,"offset":0,"entry":{"start_index":0,"tx_count":1},
        "expected":"Ok(())","actual":"Err(InstructionError(0, InvalidInstructionData))",
        "transaction":{"static_keys":keys,"recent_blockhash":BLOCKHASH,"signatures":SIGNATURES,"message_version":"legacy","address_table_lookups":[],
        "header":{"required_signatures":2,"readonly_signed":1,"readonly_unsigned":2},
        "instructions":[{"index":0,"program_index":4,"program":KEYS[4],"accounts":[2,3,1,1],"data_len":152,"data_bs58":DATA}]}});
        coordinates(&v)?;
        assert_eq!(
            PATH,
            format!(
                "mismatch-dumps/mismatch-slot431988464-entry0-tx0-offset0-sig{}-1798209774.json",
                SIGNATURES[0]
            )
        );
        for field in [
            "/slot",
            "/bank_slot",
            "/timestamp_unix",
            "/entry_index",
            "/entry/start_index",
            "/tx_index",
            "/offset",
            "/actual",
            "/expected",
            "/transaction/signatures/0",
            "/transaction/signatures/1",
            "/transaction/static_keys/1/key",
            "/transaction/message_version",
            "/transaction/address_table_lookups",
            "/transaction/recent_blockhash",
            "/transaction/header/readonly_signed",
            "/transaction/instructions/0/program_index",
            "/transaction/instructions/0/data_bs58",
            "/transaction/instructions/0/accounts/3",
        ] {
            let mut bad = v.clone();
            *bad.pointer_mut(field).unwrap() = Value::Null;
            assert!(coordinates(&bad).is_err(), "{field}");
        }
        Ok(())
    }
}
