//! Persist totals and a canonical commitment. Never retain RPC rows or keys.
use super::Object;
use serde::{
    Deserialize, Deserializer, Serialize,
    de::{Error, SeqAccess, Visitor},
};
use sha2::{Digest, Sha256};
use std::fmt;

// Same ceiling as v1_8_11/worker/src/observation.rs. Never total a prefix.
const MAX_ROWS: usize = 2_097_152;

#[derive(Debug, Clone, Serialize, Deserialize, Eq, PartialEq)]
#[serde(deny_unknown_fields)]
pub(super) struct Aggregate {
    pub staking_count: u64,
    pub staking_lamports: u64,
    pub voting_count: u64,
    pub voting_lamports: u64,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Row {
    pubkey: String,
    lamports: i64,
    post_balance: u64,
    reward_type: String,
    // Historical Banks record the raw vote commission byte. The observer
    // sums awarded lamports, never recalculates them from the commission.
    commission: Option<u8>,
}

pub(super) struct Scanned {
    pub totals: Aggregate,
    pub records_sha256: String,
}

struct Rows(usize);

impl<'de> Visitor<'de> for Rows {
    type Value = Scanned;

    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("a complete opening block reward list")
    }

    fn visit_seq<S: SeqAccess<'de>>(self, mut rows: S) -> Result<Scanned, S::Error> {
        // Multiple vote accounts can pay rent to the same node identity.
        // Count every row against the limit, but only require uniqueness
        // across the stake and vote accounts included in the totals.
        let mut count = 0;
        let mut records = Vec::new();
        let mut total = Aggregate {
            staking_count: 0,
            staking_lamports: 0,
            voting_count: 0,
            voting_lamports: 0,
        };
        while let Some(Object(row)) = rows.next_element::<Object<Row>>()? {
            if count >= self.0 {
                return Err(S::Error::custom("too many reward rows"));
            }
            count += 1;
            let mut key = [0; 32];
            if !(32..=44).contains(&row.pubkey.len())
                || bs58::decode(&row.pubkey).onto(&mut key[..]).ok() != Some(32)
            {
                return Err(S::Error::custom("invalid reward key"));
            }
            let amounts = match row.reward_type.as_str() {
                "Staking" => Some((1, &mut total.staking_count, &mut total.staking_lamports)),
                "Voting" => Some((2, &mut total.voting_count, &mut total.voting_lamports)),
                "Fee" | "Rent" => None,
                _ => return Err(S::Error::custom("unknown reward type")),
            };
            // Eager rent collection can debit accounts. No other block
            // rewards here are debits. Require a possible prior balance.
            if (row.lamports < 0 && row.reward_type != "Rent")
                || row
                    .lamports
                    .checked_neg()
                    .and_then(|delta| row.post_balance.checked_add_signed(delta))
                    .is_none()
                || (amounts.is_none() && row.commission.is_some())
            {
                return Err(S::Error::custom("invalid reward"));
            }
            if let Some((tag, count, sum)) = amounts {
                let mut record = [0u8; 49];
                record[0] = tag;
                record[1..33].copy_from_slice(&key);
                record[33..41].copy_from_slice(&row.lamports.to_le_bytes());
                record[41..].copy_from_slice(&row.post_balance.to_le_bytes());
                records.push(record);
                *count += 1;
                *sum = sum
                    .checked_add(row.lamports as u64)
                    .ok_or_else(|| S::Error::custom("reward total overflow"))?;
            }
        }
        if total.staking_count == 0 || total.voting_count == 0 {
            return Err(S::Error::custom("incomplete epoch rewards"));
        }
        // The same fixed-width encoding as the v1.8.11 observer. Reuse
        // the sort for uniqueness checks instead of a second key set.
        // Staking (1) precedes voting (2), then keys sort within each.
        records.sort_unstable();
        let (stake, vote) = records.split_at(total.staking_count as usize);
        if records
            .windows(2)
            .any(|pair| pair[0][..33] == pair[1][..33])
            || vote
                .iter()
                .any(|v| stake.binary_search_by(|s| s[1..33].cmp(&v[1..33])).is_ok())
        {
            return Err(S::Error::custom("duplicate reward"));
        }
        let mut hasher = Sha256::new();
        hasher.update(b"jetstreamer-opening-rewards-v1\0");
        hasher.update((records.len() as u64).to_le_bytes());
        hasher.update(records.as_flattened());
        Ok(Scanned {
            totals: total,
            records_sha256: hex::encode(hasher.finalize()),
        })
    }
}

pub(super) fn read_rows<'de, D: Deserializer<'de>>(d: D) -> Result<Scanned, D::Error> {
    d.deserialize_seq(Rows(MAX_ROWS))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};

    #[derive(Deserialize)]
    struct Block {
        #[serde(deserialize_with = "read_rows")]
        rewards: Scanned,
    }

    fn row(key: u8, kind: &str, amount: i64) -> Value {
        json!({
            "pubkey": bs58::encode([key; 32]).into_string(),
            "rewardType": kind,
            "lamports": amount,
            "postBalance": amount.max(0) as u64 + 10,
            "commission": null,
        })
    }

    fn parse(rows: &Value) -> Option<Aggregate> {
        let raw = serde_json::to_vec(&json!({"rewards":rows})).unwrap();
        Some(serde_json::from_slice::<Block>(&raw).ok()?.rewards.totals)
    }

    #[test]
    fn only_epoch_credits_reach_the_persisted_shape() {
        let mut vote = row(1, "Voting", 3);
        vote["commission"] = json!(u8::MAX);
        let mut stake = row(2, "Staking", 9_007_199_254_740_993);
        stake.as_object_mut().unwrap().remove("commission");
        let rows = json!([
            vote,
            stake,
            row(3, "Staking", 7),
            row(4, "Fee", 8),
            row(4, "Rent", 1),
            row(5, "Rent", -3)
        ]);
        let total = parse(&rows).unwrap();
        let stored = json!({
            "staking_count":2, "staking_lamports":9_007_199_254_741_000u64,
            "voting_count":1, "voting_lamports":3
        });
        assert_eq!(serde_json::to_value(&total).unwrap(), stored);
        assert_eq!(
            serde_json::from_value::<Aggregate>(stored.clone()).unwrap(),
            total
        );
        assert!(parse(&stored).is_none());
        let mut extra = stored;
        extra["pubkey"] = json!("not retained");
        assert!(serde_json::from_value::<Aggregate>(extra).is_err());
    }

    #[test]
    fn missing_partial_duplicate_or_over_limit_is_unknown() {
        let vote = row(1, "Voting", 3);
        let stake = row(2, "Staking", 10);
        assert!(serde_json::from_str::<Block>("{}").is_err());
        for rows in [
            Value::Null,
            json!([]),
            json!([row(3, "Fee", 2)]),
            json!([vote]),
            json!([stake]),
            json!([vote, stake, stake]),
            json!([vote, stake, row(1, "Staking", 10)]),
        ] {
            assert!(parse(&rows).is_none());
        }
        let raw = json!([vote, stake]).to_string();
        let scan =
            |s: &str, limit| serde_json::Deserializer::from_str(s).deserialize_seq(Rows(limit));
        assert!(scan(&raw, 2).is_ok());
        assert!(scan(&raw, 1).is_err());
        let rents = json!([vote, stake, row(3, "Rent", 1), row(3, "Rent", 2)]).to_string();
        assert!(scan(&rents, 4).is_ok());
        assert!(scan(&rents, 3).is_err());
        assert!(scan(&raw[..raw.len() - 1], 2).is_err());
        let repeated = raw.replacen(r#""lamports":"#, r#""lamports":3,"lamports":"#, 1);
        assert!(scan(&repeated, 2).is_err());
    }

    #[test]
    fn malformed_rows_never_leave_a_partial_total() {
        let rows = json!([row(1, "Voting", 3), row(2, "Staking", 10), row(3, "Fee", 5)]);
        for (path, bad) in [
            ("/0/pubkey", json!("invalid")),
            ("/1/pubkey", json!("1".repeat(33))),
            ("/1/rewardType", json!("staking")),
            ("/0/lamports", json!(-1)),
            ("/1/lamports", json!(u64::MAX)),
            ("/1/commission", json!(256)),
            ("/0/postBalance", json!(2)),
            ("/2/lamports", json!(1.0)),
            ("/2/lamports", json!(-1)),
            ("/2/postBalance", json!(-1)),
            ("/2/commission", json!(1)),
            ("/2/rewardType", Value::Null),
            ("/2", json!([rows[2]["pubkey"], 5, 15, "Fee", null])),
        ] {
            let mut broken = rows.clone();
            *broken.pointer_mut(path).unwrap() = bad;
            assert!(parse(&broken).is_none(), "{path}");
        }
        for field in ["pubkey", "rewardType", "postBalance", "lamports"] {
            let mut broken = rows.clone();
            broken[2].as_object_mut().unwrap().remove(field);
            assert!(parse(&broken).is_none(), "{field}");
        }
    }

    #[test]
    fn sums_are_checked_independently_as_u64() {
        for kind in ["Staking", "Voting"] {
            let other = if kind == "Staking" {
                "Voting"
            } else {
                "Staking"
            };
            let mut rows = json!([
                row(1, kind, i64::MAX),
                row(2, kind, i64::MAX),
                row(3, kind, 1),
                row(4, other, 1)
            ]);
            assert!(parse(&rows).is_some());
            rows[2]["lamports"] = json!(2);
            assert!(parse(&rows).is_none());
        }
    }
}
