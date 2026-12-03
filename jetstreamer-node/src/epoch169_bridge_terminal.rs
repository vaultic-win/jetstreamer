//! Compare the bridge's private endpoint against the retained right-hand Bank.

#[derive(Clone, Debug, PartialEq, Eq)]
pub(super) struct Summary<'a> {
    pub slot: u64,
    pub complete: bool,
    pub bank_hash: &'a str,
    pub accounts_hash: &'a str,
    pub last_blockhash: &'a str,
    pub capitalization: u64,
    pub transaction_count: u64,
    pub tick_height: u64,
}

pub(super) const END: u64 = 73_238_440;

const EXPECTED: Summary<'static> = Summary {
    slot: END,
    complete: true,
    // Independent finalized Vote in slot 73,238,441.
    bank_hash: "GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCFZLvNrGXSA9",
    accounts_hash: "GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5",
    last_blockhash: "8YjG7mYyW8jrDt566potF63gYupcckkcQ71dzL1GmfCu",
    capitalization: 492_831_400_788_665_367,
    transaction_count: 15_190_102_167,
    tick_height: 4_687_260_224,
};

pub(super) fn verify(observed: &Summary<'_>) -> Result<(), String> {
    if observed == &EXPECTED {
        return Ok(());
    }
    Err(format!(
        "epoch 169 bridge terminal differs from the retained right-hand Bank: expected {EXPECTED:?}; observed {observed:?}"
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn records_the_observed_tuple_while_preserving_all_expectations() {
        verify(&EXPECTED).unwrap();
        for diff in [
            Summary {
                slot: EXPECTED.slot - 1,
                ..EXPECTED.clone()
            },
            Summary {
                complete: false,
                ..EXPECTED.clone()
            },
            Summary {
                bank_hash: "GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCZLvNrGXSA9",
                ..EXPECTED.clone()
            },
            Summary {
                accounts_hash: "different-accounts",
                ..EXPECTED.clone()
            },
            Summary {
                last_blockhash: "different-poh",
                ..EXPECTED.clone()
            },
            Summary {
                capitalization: 1,
                ..EXPECTED.clone()
            },
            Summary {
                transaction_count: 2,
                ..EXPECTED.clone()
            },
            Summary {
                tick_height: 3,
                ..EXPECTED
            },
        ] {
            let text = verify(&diff).unwrap_err();
            assert!(text.contains(&format!("expected {EXPECTED:?}")));
            assert!(text.contains(&format!("observed {diff:?}")));
        }
    }
}
