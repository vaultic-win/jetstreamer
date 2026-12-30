//! Reopen a pinned finalized position for a new signed-message comparison.
//! Only public slots go to the fixed RPC. Neither probe changes retry policy.
use super::*;

#[cfg(test)]
mod tests;

const KIND: &str = "diagnostic_signed_message";
const MAX_INNER: usize = 16;
const MAX_INNER_INDICES: usize = 128;
const MAX_KEYS: usize = 1232 / 32;

pub(super) fn candidate(site: &Site, view: &V) -> bool {
    let m = &view["diagnostic"]["execution_mismatch"];
    let error = &m["actual"]["Error"]["InstructionError"]["error"];
    hex32(&m["signature_sha256"]).is_some()
        && m["entry"].is_u64()
        && (site.epoch.saturating_sub(1)..=site.epoch)
            .contains(&(site.slot / crate::planner::SLOTS))
        && match site.epoch {
            232 => {
                site.chain_error.is_none() && site.instruction == 0 && error == &json!({"Custom":2})
            }
            300 => {
                m["expected"]["Error"]["InstructionError"]["error"] == "MissingAccount"
                    && site.chain_error.is_some()
                    && error == "PrivilegeEscalation"
            }
            _ => false,
        }
}

#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(super) struct Query {
    site: Site,
    position_sha256: String,
    blockhash: String,
    parent_slot: u64,
    program: String,
    instruction_sha256: Option<String>,
    accounts_sha256: Option<String>,
}

impl Query {
    fn new(o: &Observation, digest: &str, view: &V) -> Option<Self> {
        let site = Site::from_view(view)?;
        if !o.valid(&site) || !candidate(&site, view) {
            return None;
        }
        if site.epoch == 232 && o.top_level_program != boundary::PROGRAM {
            return None;
        }
        if site.epoch == 300 && view["diagnostic"]["worker_execution"]["matched"].is_object() {
            let comparison = o.instruction_comparison(view)?;
            if comparison["matches_worker_program"] != true
                || comparison["matches_worker_accounts"] != true
                || comparison["matches_worker_data"] != true
            {
                return None;
            }
        }
        Some(Self {
            site,
            position_sha256: digest.to_owned(),
            blockhash: o.blockhash.clone(),
            parent_slot: o.parent_slot,
            program: o.top_level_program.clone(),
            instruction_sha256: o.instruction_data_sha256.clone(),
            accounts_sha256: o.ordered_accounts_sha256.clone(),
        })
    }

    pub(super) fn key(&self) -> String {
        format!("{KIND}:{}", self.site.operation)
    }

    pub(super) fn fetch(self) -> Option<Proof> {
        let data = block(&client(15)?, self.site.slot)?;
        self.parse(&data)
    }

    fn parse(self, data: &[u8]) -> Option<Proof> {
        let reply = finalized(self.site.slot, data)?;
        let block = &reply["result"];
        if block["blockhash"] != self.blockhash || block["parentSlot"] != self.parent_slot {
            return None;
        }
        let rows = block["transactions"].as_array()?;
        let row = unique_row(rows, &self.site)?;
        let message = &row["transaction"]["message"];
        let ix = &message["instructions"][usize::from(self.site.instruction)];
        let program = usize::from(byte(&ix["programIdIndex"])?);
        let (instruction_sha256, _) = inspect_instruction(&ix["data"], false)?;
        let accounts_sha256 = ordered_accounts(message, ix, 0)?;
        if message["accountKeys"][program] != self.program
            || self
                .instruction_sha256
                .as_ref()
                .is_some_and(|d| d != &instruction_sha256)
            || self
                .accounts_sha256
                .as_ref()
                .is_some_and(|d| d != &accounts_sha256)
        {
            return None;
        }
        let message_sha256 = match &self.site.chain_error {
            None => failure::verified_message(row, self.site.instruction)?,
            Some(error) => failure::verify(row, self.site.instruction, error)?,
        };
        let keys = message["accountKeys"].as_array()?;
        if keys.iter().enumerate().any(|(i, k)| keys[..i].contains(k)) {
            return None;
        }
        let observation = match &self.site.chain_error {
            None => {
                if row["meta"]
                    .get("status")
                    .is_some_and(|s| s != &json!({"Ok":null}))
                {
                    return None;
                }
                let (slot, hash, peer) = boundary::direct_vote(rows, &self.site)?;
                Fact::Vote { slot, hash, peer }
            }
            Some(_) => {
                let header = &message["header"];
                Fact::Privileges(Privileges {
                    keys: keys.len().try_into().ok()?,
                    signers: byte(&header["numRequiredSignatures"])?,
                    readonly_signed: byte(&header["numReadonlySignedAccounts"])?,
                    readonly_unsigned: byte(&header["numReadonlyUnsignedAccounts"])?,
                    program: program.try_into().ok()?,
                    indices: indices(&ix["accounts"], 1232)?,
                    rpc_inner: inner(row, self.site.instruction),
                })
            }
        };
        let proof = Proof {
            query: self,
            response_sha256: sha(data),
            message_sha256,
            instruction_sha256,
            accounts_sha256,
            observation,
        };
        proof.valid().then_some(proof)
    }
}

fn byte(v: &V) -> Option<u8> {
    v.as_u64()?.try_into().ok()
}

// Require a unique occurrence across the entire returned block, including
// secondary signers. The index alone must never authorize this comparison.
fn unique_row<'a>(rows: &'a [V], site: &Site) -> Option<&'a V> {
    if rows.len() > 10_000 {
        return None;
    }
    let row = rows.get(site.transaction)?;
    let signature = row["transaction"]["signatures"][0].as_str()?;
    let mut bytes = [0u8; 64];
    if signature.len() > 88
        || bs58::decode(signature).onto(&mut bytes).ok()? != bytes.len()
        || &sha(bytes) != site.signature_sha256.as_ref()?
    {
        return None;
    }
    for (i, item) in rows.iter().enumerate() {
        let signatures = item["transaction"]["signatures"].as_array()?;
        if !(1..=19).contains(&signatures.len()) {
            return None;
        }
        for (j, value) in signatures.iter().enumerate() {
            if (value.as_str()? == signature) != (i == site.transaction && j == 0) {
                return None;
            }
        }
    }
    Some(row)
}

fn indices(v: &V, limit: usize) -> Option<Vec<u8>> {
    let values = v.as_array()?;
    if values.len() > limit {
        return None;
    }
    values.iter().map(byte).collect()
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Inner {
    program_index: u8,
    account_indices: Vec<u8>,
}

// RPC metadata is separate from the signed transaction. Never infer a
// failing CPI or an absence of inner calls from missing recording.
fn inner(row: &V, target: u8) -> Option<Vec<Inner>> {
    let groups = row["meta"]["innerInstructions"].as_array()?;
    let message = &row["transaction"]["message"];
    let keys = message["accountKeys"].as_array()?.len();
    let instructions = message["instructions"].as_array()?.len();
    if groups.len() > instructions {
        return None;
    }
    let mut seen = BTreeSet::new();
    let mut selected = None;
    for group in groups {
        let index = byte(&group["index"])?;
        if !seen.insert(index) || usize::from(index) >= instructions {
            return None;
        }
        if index == target {
            selected = Some(group["instructions"].as_array()?);
        }
    }
    let selected = selected?;
    if selected.len() > MAX_INNER {
        return None;
    }
    let mut left = MAX_INNER_INDICES;
    selected
        .iter()
        .map(|ix| {
            let program_index = byte(&ix["programIdIndex"])?;
            let account_indices = indices(&ix["accounts"], left)?;
            left -= account_indices.len();
            (usize::from(program_index) < keys
                && account_indices.iter().all(|&i| usize::from(i) < keys))
            .then_some(Inner {
                program_index,
                account_indices,
            })
        })
        .collect()
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Privileges {
    keys: u8,
    signers: u8,
    readonly_signed: u8,
    readonly_unsigned: u8,
    program: u8,
    indices: Vec<u8>,
    rpc_inner: Option<Vec<Inner>>,
}

impl Privileges {
    fn valid(&self) -> bool {
        usize::from(self.keys) <= MAX_KEYS
            && self.signers <= 19
            && self.signers <= self.keys
            && self.readonly_signed < self.signers
            && self.readonly_unsigned <= self.keys - self.signers
            && self.program > 0
            && self.program < self.keys
            && self.indices.len() <= 1232
            && self.indices.iter().all(|i| *i < self.keys)
            && self.rpc_inner.as_ref().is_none_or(|inner| {
                inner.len() <= MAX_INNER
                    && inner.iter().map(|i| i.account_indices.len()).sum::<usize>()
                        <= MAX_INNER_INDICES
                    && inner.iter().all(|i| {
                        i.program_index < self.keys
                            && i.account_indices.iter().all(|k| *k < self.keys)
                    })
            })
    }

    fn summary(&self) -> V {
        let writable: Vec<_> = (0..self.keys)
            .filter(|&i| {
                i < self.signers - self.readonly_signed
                    || (self.signers..self.keys - self.readonly_unsigned).contains(&i)
            })
            .collect();
        let mut seen = BTreeSet::new();
        let repeated: BTreeSet<_> = self
            .indices
            .iter()
            .copied()
            .filter(|&i| !seen.insert(i))
            .collect();
        json!({
            "message_key_count":self.keys, "program_index":self.program,
            "ordered_account_indices":self.indices, "repeated_indices":repeated,
            "declared_signer_indices":(0..self.signers).collect::<Vec<_>>(),
            "declared_writable_indices":writable,
            "rpc_inner_instructions":self.rpc_inner,
            "runtime_privileges_observed":false, "failing_inner_invocation_known":false
        })
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
enum Fact {
    Vote {
        slot: u64,
        hash: [u8; 32],
        peer: Option<[u8; 32]>,
    },
    Privileges(Privileges),
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Proof {
    query: Query,
    response_sha256: String,
    message_sha256: String,
    instruction_sha256: String,
    accounts_sha256: String,
    observation: Fact,
}

impl Proof {
    fn valid(&self) -> bool {
        [
            &self.response_sha256,
            &self.message_sha256,
            &self.instruction_sha256,
            &self.accounts_sha256,
        ]
        .iter()
        .all(|s| hex32(&json!(s)).is_some())
            && self
                .query
                .instruction_sha256
                .as_ref()
                .is_none_or(|d| *d == self.instruction_sha256)
            && self
                .query
                .accounts_sha256
                .as_ref()
                .is_none_or(|d| *d == self.accounts_sha256)
            && match &self.observation {
                Fact::Vote { slot, .. } => {
                    self.query.site.epoch == 232 && *slot <= self.query.parent_slot
                }
                Fact::Privileges(p) => self.query.site.epoch == 300 && p.valid(),
            }
    }

    pub(super) fn commit(&self, c: &Connection, site: &Site, view: &V) -> Result<()> {
        let key = self.query.key();
        if self.valid()
            && !has_pin(c, &key)?
            && let Some((pin, old)) =
                pinned::<Observation>(c, site.epoch, super::KIND, &site.key())?
            && old.valid(site)
            && Query::new(&old, &pin, view).as_ref() == Some(&self.query)
        {
            let digest = crate::state::evidence(c, site.epoch, KIND, self)?;
            put(c, &key, &digest)?;
        }
        Ok(())
    }
}

pub(super) fn query(c: &Connection, site: &Site, view: &V, pos: &V) -> Result<Option<Query>> {
    if let Some((pin, o)) = pinned::<Observation>(c, site.epoch, super::KIND, &site.key())?
        && pos["receipt_sha256"] == pin
        && o.valid(site)
    {
        return Ok(Query::new(&o, &pin, view));
    }
    Ok(None)
}

pub(super) fn summary(
    c: &Connection,
    o: &Observation,
    digest: &str,
    view: &V,
) -> Result<Option<(&'static str, V)>> {
    let Some(query) = Query::new(o, digest, view) else {
        return Ok(None);
    };
    let Some((pin, proof)) = pinned::<Proof>(c, o.site.epoch, KIND, &query.key())? else {
        return Ok(None);
    };
    if proof.query != query || !proof.valid() {
        return Ok(None);
    }
    let (name, mut result) = match proof.observation {
        Fact::Vote { slot, hash, peer } => (
            "signed_vote",
            json!({
                "last_voted_slot":slot, "voted_bank_hash":hex::encode(hash),
                "matches_distinct_signed_vote":peer.map(|h| h == hash),
                "local_bank_hash_observed":false,
            }),
        ),
        Fact::Privileges(p) => ("account_privileges", p.summary()),
    };
    result["receipt_sha256"] = json!(pin);
    result["message_sha256"] = json!(proof.message_sha256);
    result["legacy_signatures_verified"] = json!(true);
    result["retry_authorized"] = json!(false);
    Ok(Some((name, result)))
}
