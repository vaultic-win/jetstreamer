//! A finalized feature account records its activation slot. Query only
//! matching accounts, without inferring historical balances or writes from
//! present-day account state. Missing accounts cannot prove non-activation.
use super::*;
use base64::{Engine as _, engine::general_purpose::STANDARD};

const KIND: &str = "diagnostic_feature_activations";
const PROGRAM: &str = "Feature111111111111111111111111111111111111";
const TURBINE: &str = "4VvpgRD6UsHvkXwpuQhtR5NG1G4esMaExeWuSEpsYRUa";
const MAX_BODY: u64 = 16 * 1024;
const MAX_KEYS: usize = 32;

pub(super) fn key(site: &Site) -> String {
    format!("{KIND}:{}", site.operation)
}

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(super) struct Query {
    position_sha256: String,
    rewards_sha256: String,
    slot: u64,
}

impl Query {
    // attach() has already reopened the original site, matched vote, signed
    // predecessor and linked opening-block reward record comparison.
    pub(super) fn new(position: &V) -> Option<Self> {
        let opening = position.get("opening_rewards")?;
        let slot = opening["slot"].as_u64()?;
        if slot != position["parent_slot"].as_u64()?
            || position["chain_success"] != true
            || position["signature_matched"] != true
            || position["predecessor_vote"]["matches_local_parent_hash"] != true
            || position["worker_link"]["matches_worker_instruction_data"] != true
            || position["worker_link"]["matches_local_last_blockhash"] != true
            || opening["matches_local_records"] != true
            || opening["matches_local_totals"] != true
        {
            return None;
        }
        Some(Self {
            position_sha256: position["receipt_sha256"].as_str()?.into(),
            rewards_sha256: opening["receipt_sha256"].as_str()?.into(),
            slot,
        })
    }

    fn encoded(&self) -> String {
        let mut data = [1u8; 9]; // bincode Some(slot)
        data[1..].copy_from_slice(&self.slot.to_le_bytes());
        STANDARD.encode(data)
    }

    fn request(&self) -> V {
        json!({"jsonrpc":"2.0","id":self.slot,"method":"getProgramAccounts",
        "params":[PROGRAM,{"encoding":"base64","commitment":"finalized","withContext":true,
            "filters":[{"dataSize":9},{"memcmp":{"offset":0,"bytes":self.encoded(),"encoding":"base64"}}]}]})
    }

    pub(super) fn fetch(self) -> Option<Check> {
        let response = client(15)?.post(RPC).json(&self.request()).send().ok()?;
        if response.status() != reqwest::StatusCode::OK
            || response.content_length().is_some_and(|n| n > MAX_BODY)
        {
            return None;
        }
        let mut buf = Vec::new();
        response.take(MAX_BODY + 1).read_to_end(&mut buf).ok()?;
        self.parse(&buf)
    }

    pub(super) fn parse(self, bytes: &[u8]) -> Option<Check> {
        if bytes.len() as u64 > MAX_BODY {
            return None;
        }
        let Object(response): Object<Reply> = serde_json::from_slice(bytes).ok()?;
        let Object(result) = response.result;
        let rows = result.value;
        let context_slot = result.context.0.slot;
        if response.jsonrpc != "2.0"
            || response.id != self.slot
            || context_slot < self.slot
            || rows.len() > MAX_KEYS
        {
            return None;
        }
        let mut keys = BTreeSet::new();
        let data = (self.encoded(), String::from("base64"));
        for Object(row) in rows {
            let Object(a) = row.account;
            if a.executable
                || a.owner != PROGRAM
                || a.lamports == 0
                || a.space != 9
                || a.data != data
                || !valid_key(&row.pubkey)
                || !keys.insert(row.pubkey)
            {
                return None;
            }
        }
        Some(Check {
            query: self,
            context_slot,
            response_sha256: sha(bytes),
            keys: keys.into_iter().collect(),
        })
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reply {
    jsonrpc: String,
    id: u64,
    result: Object<Accounts>,
}
#[derive(Deserialize)]
struct Accounts {
    context: Object<ContextSlot>,
    value: Vec<Object<Row>>,
}
#[derive(Deserialize)]
struct ContextSlot {
    slot: u64,
}
#[derive(Deserialize)]
struct Row {
    pubkey: String,
    account: Object<Account>,
}
#[derive(Deserialize)]
struct Account {
    executable: bool,
    owner: String,
    lamports: u64,
    space: u64,
    data: (String, String),
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Check {
    query: Query,
    response_sha256: String,
    context_slot: u64,
    keys: Vec<String>,
}

impl Check {
    pub(super) fn commit(&self, c: &Connection, site: &Site, current: &V) -> Result<()> {
        let k = key(site);
        if has_pin(c, &k)? || Site::from_view(current).as_ref() != Some(site) {
            return Ok(());
        }
        let mut view = current.clone();
        if let Some(fields) = view.as_object_mut() {
            fields.remove("finalized_position");
        }
        attach(c, &mut view)?;
        if Query::new(&view["finalized_position"]).as_ref() == Some(&self.query) {
            let digest = crate::state::evidence(c, site.epoch, KIND, self)?;
            put(c, &k, &digest)?;
        }
        Ok(())
    }
}

pub(super) fn summary(c: &Connection, site: &Site, position: &V) -> Result<Option<V>> {
    let Some(query) = Query::new(position) else {
        return Ok(None);
    };
    let Some((hash, check)) = pinned::<Check>(c, site.epoch, KIND, &key(site))? else {
        return Ok(None);
    };
    if check.query != query
        || check.context_slot < query.slot
        || check.keys.len() > MAX_KEYS
        || !check.keys.windows(2).all(|k| k[0] < k[1])
        || !check.keys.iter().all(|s| valid_key(s))
        || check.response_sha256.len() != 64
        || !check
            .response_sha256
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Ok(None);
    }
    Ok(Some(
        json!({"slot":query.slot,"receipt_sha256":hash,"response_sha256":check.response_sha256,
        "context_slot":check.context_slot,"surviving_accounts":check.keys,
        "turbine_peers_shuffle":check.keys.iter().any(|s|s == TURBINE)}),
    ))
}

#[cfg(test)]
pub(in super::super) mod tests {
    use super::*;

    fn query(slot: u64) -> Query {
        Query {
            slot,
            position_sha256: sha("position"),
            rewards_sha256: sha("rewards"),
        }
    }

    pub(in super::super) fn reply(slot: u64) -> V {
        json!({"jsonrpc":"2.0","id":slot,"result":{"context":{"slot":slot+1},"value":[
            {"pubkey":TURBINE,"account":{"owner":PROGRAM,"executable":false,"space":9,
                "lamports":953520,"data":[query(slot).encoded(),"base64"]}}]}})
    }

    #[test]
    fn filter_encodes_exact_activation_and_returns_only_checked_ids() {
        let slot = 127_008_000;
        let request = query(slot).request();
        assert_eq!(
            request["params"][1]["filters"],
            json!([{"dataSize":9},{"memcmp":{"offset":0,"encoding":"base64","bytes":"AQD9kQcAAAAA"}}])
        );
        assert_eq!(request["params"][1]["commitment"], "finalized");
        let mut v = reply(slot);
        let check = |v: &V| {
            query(slot)
                .parse(&serde_json::to_vec(v).unwrap())
                .unwrap()
                .keys
        };
        assert_eq!(check(&v), vec![TURBINE]);
        v["result"]["value"][0]["pubkey"] = json!(bs58::encode([0; 32]).into_string());
        assert!(!check(&v).iter().any(|s| s == TURBINE));
        v["result"]["value"] = json!([]);
        assert!(check(&v).is_empty());
    }

    #[test]
    fn reject_wrong_activation_ownership_and_ambiguous_rows() {
        let v = reply(41);
        let row = &v["result"]["value"][0];
        let parse = |v: &V| query(41).parse(&serde_json::to_vec(v).unwrap());
        for (path, value) in [
            ("/id", json!(40)),
            ("/jsonrpc", json!("1.0")),
            ("/result/context/slot", json!(40)),
            ("/result/context", json!([42])),
            ("/result/value/0/pubkey", json!("bad")),
            ("/result/value/0/account/data/0", json!(query(42).encoded())),
            ("/result/value/0/account/data/1", json!("base58")),
            ("/result/value/0/account/executable", json!(true)),
            ("/result/value/0/account/owner", json!(TURBINE)),
            ("/result/value/0/account/lamports", json!(0)),
            ("/result/value/0/account/space", json!(8)),
            ("/result/value", json!([row, row])),
            ("/result/value", json!(vec![row; MAX_KEYS + 1])),
        ] {
            let mut bad = v.clone();
            *bad.pointer_mut(path).unwrap() = value;
            assert!(parse(&bad).is_none(), "{path}");
        }
        let mut bad = v;
        bad["error"] = V::Null;
        assert!(parse(&bad).is_none());
        assert!(
            query(41)
                .parse(&vec![b' '; MAX_BODY as usize + 1])
                .is_none()
        );
    }
}
