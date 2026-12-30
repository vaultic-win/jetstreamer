//! Optional public corroboration for a checked historical mismatch. The RPC
//! sees public slots and a fixed feature filter. No RPC input supplies a
//! production retry basis, executable path or handback.
mod activations;
mod boundary;
mod failure;
mod rewards;
mod supplement;

use super::*;
use crate::executor::InstructionError;
use serde::de::{Deserializer, MapAccess, Visitor, value::MapAccessDeserializer};
use std::{io::Read, time::Duration};

// Derived structs also accept positional arrays. Require named fields for
// the JSON-RPC reply, block, rewards and feature accounts.
struct Object<T>(T);
impl<'de, T: Deserialize<'de>> Deserialize<'de> for Object<T> {
    fn deserialize<D: Deserializer<'de>>(d: D) -> std::result::Result<Self, D::Error> {
        struct Fields<T>(std::marker::PhantomData<T>);
        impl<'de, T: Deserialize<'de>> Visitor<'de> for Fields<T> {
            type Value = Object<T>;
            fn expecting(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
                f.write_str("a named RPC object")
            }
            fn visit_map<M: MapAccess<'de>>(
                self,
                map: M,
            ) -> std::result::Result<Object<T>, M::Error> {
                T::deserialize(MapAccessDeserializer::new(map)).map(Object)
            }
        }
        d.deserialize_map(Fields(std::marker::PhantomData))
    }
}

const ED25519: &str = "Ed25519SigVerify111111111111111111111111111";
const KIND: &str = "diagnostic_finalized_position";
const LOADER_KIND: &str = "diagnostic_finalized_loader";
const LIMIT: u64 = 16 * 1024 * 1024;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Site {
    epoch: u64,
    operation: uuid::Uuid,
    // The drain authenticates the order, ticket and original result. Also
    // commit to the attempt and the exact checked projection for this lane.
    binding: String,
    slot: u64,
    transaction: usize,
    instruction: u8,
    signature_sha256: Option<String>,
    // Omitting this preserves historical successful-position bytes.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    chain_error: Option<InstructionError>,
}

impl Site {
    fn from_view(v: &V) -> Option<Self> {
        let m = &v["diagnostic"]["execution_mismatch"];
        if v["state"] != "failed" || v["production"] != false {
            return None;
        }
        let instruction = m["actual"]["Error"]["InstructionError"]["instruction_index"]
            .as_u64()?
            .try_into()
            .ok()?;
        let chain_error = if m["expected"] == "Success" {
            None
        } else {
            Some(failure::expected(m, instruction)?)
        };
        let drain = v["receipt_sha256"].as_str()?;
        let order = v["spec_sha256"].as_str()?;
        let binding = sha(serde_json::to_vec(&(
            v["ticket"].as_str()?,
            v["attempt"].as_u64()?,
            order,
            drain,
            m,
        ))
        .ok()?);
        Some(Self {
            epoch: v["epoch"].as_u64()?,
            operation: v["operation"].as_str()?.parse().ok()?,
            binding,
            slot: m["slot"].as_u64()?,
            transaction: m["transaction"].as_u64()?.try_into().ok()?,
            instruction,
            chain_error,
            signature_sha256: m["signature_sha256"].as_str().map(str::to_owned),
        })
    }
    fn key(&self) -> String {
        format!("{KIND}:{}", self.operation)
    }
    fn loader_key(&self) -> String {
        format!("{LOADER_KIND}:{}", self.operation)
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    site: Site,
    top_level_program: String,
    blockhash: String,
    parent_slot: u64,
    response_sha256: String,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "read_digest"
    )]
    instruction_data_sha256: Option<String>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "read_digest"
    )]
    ordered_accounts_sha256: Option<String>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "boundary::read_proof"
    )]
    predecessor_vote: Option<boundary::Proof>,
    // A separate receipt lets a digest-only position gain the typed fact.
    // Never change the encoding or overwrite the pin of an older position.
    #[serde(skip)]
    loader: Option<LoaderInstruction>,
    #[serde(skip)]
    loader_accounts: Option<String>,
}

fn read_digest<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<String>, D::Error> {
    let v = V::deserialize(d)?;
    Ok(hex32(&v).map(str::to_owned))
}

fn hex32(v: &V) -> Option<&str> {
    v.as_str()
        .filter(|s| s.len() == 64 && s.bytes().all(|b| matches!(b,b'0'..=b'9'|b'a'..=b'f')))
}

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
enum LoaderInstruction {
    DeployWithMaxDataLen { max_data_len: u64 },
    Other,
}

// Fixed-width bincode in the ordered SDK. An account list, instruction
// offset or the presence of a buffer is never an instruction discriminator.
fn deploy_bytes(max_data_len: u64) -> [u8; 12] {
    let mut bytes = [0; 12];
    bytes[..4].copy_from_slice(&2u32.to_le_bytes());
    bytes[4..].copy_from_slice(&max_data_len.to_le_bytes());
    bytes
}

fn inspect_instruction(data: &V, loader: bool) -> Option<(String, Option<LoaderInstruction>)> {
    let data = data.as_str()?;
    let mut decoded = [0u8; 1232]; // maximum transaction packet
    if data.len() > 2 * decoded.len() {
        return None;
    }
    let n = bs58::decode(data).onto(&mut decoded[..]).ok()?;
    let instruction = loader.then(|| match &decoded[..n] {
        [2, 0, 0, 0, length @ ..] if length.len() == 8 => LoaderInstruction::DeployWithMaxDataLen {
            max_data_len: u64::from_le_bytes(length.try_into().unwrap()),
        },
        _ => LoaderInstruction::Other,
    });
    Some((sha(&decoded[..n]), instruction))
}

fn valid_key(s: &str) -> bool {
    (32..=44).contains(&s.len()) && bs58::decode(s).onto(&mut [0; 32]).ok() == Some(32)
}

// Match the worker's digest of every ordered (message index, public key)
// pair, including repeats. The historical SDK resolves only static keys.
fn ordered_accounts(message: &V, ix: &V, minimum: usize) -> Option<String> {
    let indices = ix["accounts"].as_array()?;
    if !(minimum..=1232).contains(&indices.len()) {
        return None;
    }
    let mut data = Vec::with_capacity(indices.len() * 33);
    for index in indices {
        let index = u8::try_from(index.as_u64()?).ok()?;
        let field = message["accountKeys"][usize::from(index)].as_str()?;
        let mut key = [0; 32];
        if field.len() > 44 || bs58::decode(field).onto(&mut key).ok()? != key.len() {
            return None;
        }
        data.push(index);
        data.extend(key);
    }
    Some(sha(data))
}

impl Observation {
    fn matches_loader(&self, view: &V) -> bool {
        let worker = &view["diagnostic"]["worker_execution"]["matched"];
        self.site.chain_error.is_none()
            && self.top_level_program == goal::UPGRADEABLE_LOADER
            && worker["error"] == "InvalidAccountData"
            && worker["bank_slot"] == self.site.slot
            && worker["parent_slot"] == self.parent_slot
            && self.instruction_comparison(view).is_some_and(|comparison| {
                comparison["matches_worker_data"] == true
                    && comparison["matches_worker_program"] == true
            })
    }

    fn instruction_comparison(&self, v: &V) -> Option<V> {
        let d = &v["diagnostic"];
        let w = &d["worker_execution"]["matched"];
        let digest = self.instruction_data_sha256.as_deref()?;
        let failed_on_chain = self.site.chain_error.is_some();
        let loader = !failed_on_chain
            && w["error"] == "InvalidAccountData"
            && self.top_level_program == goal::UPGRADEABLE_LOADER;
        let ed25519 = w["error"] == "UnsupportedProgramId" && self.top_level_program == ED25519;
        if w["slot"] != self.site.slot
            || w["entry"] != d["execution_mismatch"]["entry"]
            || w["signature_sha256"].as_str()? != self.site.signature_sha256.as_deref()?
            || w["instruction_index"] != self.site.instruction
            || (!failed_on_chain && !loader && !ed25519 && w["error"] != "ProgramFailedToComplete")
            || w["error"] != d["execution_mismatch"]["actual"]["Error"]["InstructionError"]["error"]
        {
            return None;
        }
        let program = hex::encode(bs58::decode(&self.top_level_program).into_vec().ok()?);
        let mut comparison = json!({
            "data_sha256": digest,
            "matches_worker_data": w["instruction_data_sha256"].as_str()? == digest,
            "matches_worker_program": w["program_id"].as_str()? == program,
        });
        if failed_on_chain {
            if w["bank_slot"] != self.site.slot || w["parent_slot"] != self.parent_slot {
                return None;
            }
            let accounts = self.ordered_accounts_sha256.as_deref()?;
            comparison["matches_worker_accounts"] =
                json!(hex32(&w["accounts_sha256"])? == accounts);
        }
        // Project from the checked receipts only. Keep the prior VM projection
        // and the stored signed-position receipt byte-for-byte unchanged.
        if loader {
            w["entry"].as_u64()?;
            comparison["program_id"] = json!(program);
            comparison["worker_program_id"] = json!(hex32(&w["program_id"])?);
            comparison["worker_data_sha256"] = json!(hex32(&w["instruction_data_sha256"])?);
        }
        Some(comparison)
    }

    fn valid(&self, site: &Site) -> bool {
        self.site == *site
            && (site.chain_error.is_none()
                || (self.instruction_data_sha256.is_some()
                    && self.ordered_accounts_sha256.is_some()
                    && self.predecessor_vote.is_none()))
            && self.parent_slot < site.slot
            && valid_key(&self.top_level_program)
            && valid_key(&self.blockhash)
            && self.response_sha256.len() == 64
            && self.response_sha256.bytes().all(|b| b.is_ascii_hexdigit())
    }

    fn parse(
        site: Site,
        data: &[u8],
        target: Option<boundary::Target>,
        parent: impl FnOnce(u64) -> Option<Vec<u8>>,
    ) -> Option<Self> {
        let reply = finalized(site.slot, data)?;
        let block = &reply["result"];
        let tx = block["transactions"].get(site.transaction)?;
        if let Some(error) = &site.chain_error {
            failure::verify(tx, site.instruction, error)?;
        } else if !tx["meta"].get("err")?.is_null() {
            return None;
        }
        let tx = &tx["transaction"];
        let signature = tx["signatures"][0].as_str()?;
        let mut bytes = [0; 64];
        if signature.len() > 88
            || bs58::decode(signature).onto(&mut bytes).ok()? != 64
            || site
                .signature_sha256
                .as_ref()
                .is_some_and(|d| *d != sha(bytes))
        {
            return None;
        }
        let msg = &tx["message"];
        let instruction = &msg["instructions"][usize::from(site.instruction)];
        let idx = u8::try_from(instruction["programIdIndex"].as_u64()?).ok()?;
        // Top-level program IDs must be static keys. Never guess from
        // address tables, logs, inner instructions or a neighboring slot.
        if idx == 0 {
            return None;
        }
        let program = msg["accountKeys"][usize::from(idx)].as_str()?;
        let (instruction_data_sha256, loader) = inspect_instruction(
            &instruction["data"],
            site.chain_error.is_none()
                && program == goal::UPGRADEABLE_LOADER
                && site.signature_sha256.is_some(),
        )
        .map(|(digest, instruction)| (Some(digest), instruction))
        .unwrap_or_default();
        let mut result = Self {
            top_level_program: program.into(),
            blockhash: block["blockhash"].as_str()?.into(),
            parent_slot: block["parentSlot"].as_u64()?,
            response_sha256: sha(data),
            instruction_data_sha256,
            ordered_accounts_sha256: site
                .chain_error
                .as_ref()
                .and_then(|_| ordered_accounts(msg, instruction, 0)),
            predecessor_vote: None,
            loader_accounts: loader
                .as_ref()
                .and_then(|_| ordered_accounts(msg, instruction, 8)),
            loader,
            site,
        };
        if !result.valid(&result.site) {
            return None;
        }
        // Never let missing, conflicting or unreachable extra evidence
        // invalidate the position or schedule another position probe.
        if result.site.chain_error.is_none() {
            result.predecessor_vote = target.and_then(|t| t.compare(&result, reply, parent));
        }
        Some(result)
    }
}

fn finalized(slot: u64, data: &[u8]) -> Option<V> {
    if data.len() as u64 > LIMIT {
        return None;
    }
    let reply: V = serde_json::from_slice(data).ok()?;
    (reply["jsonrpc"] == "2.0" && reply["id"] == slot && reply.get("error").is_none())
        .then_some(reply)
}

const RPC: &str = "https://api.mainnet-beta.solana.com";

fn client(timeout: u64) -> Option<reqwest::blocking::Client> {
    reqwest::blocking::Client::builder()
        .https_only(true)
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .retry(reqwest::retry::never())
        .connect_timeout(Duration::from_secs(5))
        .timeout(Duration::from_secs(timeout))
        .build()
        .ok()
}

fn block(client: &reqwest::blocking::Client, slot: u64) -> Option<Vec<u8>> {
    let response = client
        .post(RPC)
        .json(
            &json!({"jsonrpc":"2.0","id":slot,"method":"getBlock","params":[slot,
            {"commitment":"finalized","transactionDetails":"full","encoding":"json","rewards":false,
            "maxSupportedTransactionVersion":0}]}),
        )
        .send()
        .ok()?;
    if response.status() != reqwest::StatusCode::OK {
        return None;
    }
    let mut data = Vec::new();
    response.take(LIMIT + 1).read_to_end(&mut data).ok()?;
    Some(data)
}

fn fetch(site: Site, target: Option<boundary::Target>) -> Option<Observation> {
    let client = client(15)?;
    let data = block(&client, site.slot)?;
    Observation::parse(site, &data, target, |slot| block(&client, slot))
}

// Broken optional receipts neither mask the diagnostic nor authorize
// overwriting an existing pin. Actual SQLite errors still propagate.
fn has_pin(c: &Connection, key: &str) -> Result<bool> {
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM settings WHERE k=?)",
        [key],
        |row| row.get(0),
    )?)
}

fn pinned<T: serde::de::DeserializeOwned>(
    c: &Connection,
    epoch: u64,
    kind: &str,
    key: &str,
) -> Result<Option<(String, T)>> {
    let pin: Option<String> = c
        .query_row("SELECT v FROM settings WHERE k=?", [key], |row| row.get(0))
        .optional()?;
    let Some(digest) = pin.and_then(|s| serde_json::from_str::<String>(&s).ok()) else {
        return Ok(None);
    };
    let raw: Option<String> = c
        .query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
            params![epoch, kind, digest],
            |r| r.get(0),
        )
        .optional()?;
    Ok(raw
        .filter(|s| sha(s) == digest)
        .and_then(|s| serde_json::from_str(&s).ok())
        .map(|data| (digest, data)))
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct LoaderCheck {
    accounts_sha256: String,
    position_sha256: String,
    response_sha256: String,
    instruction: LoaderInstruction,
}

impl LoaderCheck {
    // On a fresh position these facts come from the very same response.
    // On an old position recheck the exact block and instruction against the
    // pinned position, even if the RPC's JSON encoding has changed.
    fn commit(
        c: &Connection,
        current: &V,
        expected: &str,
        observed: &mut Observation,
    ) -> Result<()> {
        let site = &observed.site;
        let key = site.loader_key();
        if let Some(instruction) = observed.loader.take()
            && let Some(accounts_sha256) = observed.loader_accounts.take()
            && current["diagnostic"]["worker_execution"]["matched"]["accounts_sha256"]
                == accounts_sha256
            && !has_pin(c, &key)?
            && let Some((digest, prior)) = pinned::<Observation>(c, site.epoch, KIND, &site.key())?
            && digest == expected
            && prior.valid(site)
            && observed.valid(site)
            && prior.blockhash == observed.blockhash
            && prior.parent_slot == observed.parent_slot
            && prior.matches_loader(current)
            && observed.matches_loader(current)
        {
            let check = Self {
                accounts_sha256,
                position_sha256: digest,
                response_sha256: observed.response_sha256.clone(),
                instruction,
            };
            let pin = crate::state::evidence(c, site.epoch, LOADER_KIND, &check)?;
            put(c, &key, &pin)?;
        }
        Ok(())
    }
}

// Never trust a supplied projection or a typed label by itself. Reproduce
// the canonical bytes and match the position and worker digests on every use.
fn deployment(c: &Connection, o: &Observation, digest: &str, view: &V) -> Result<Option<V>> {
    if o.matches_loader(view)
        && let Some((pin, check)) =
            pinned::<LoaderCheck>(c, o.site.epoch, LOADER_KIND, &o.site.loader_key())?
        && hex32(&view["diagnostic"]["worker_execution"]["matched"]["accounts_sha256"])
            == Some(check.accounts_sha256.as_str())
        && check.position_sha256 == digest
        && check.response_sha256.len() == 64
        && check.response_sha256.bytes().all(|b| b.is_ascii_hexdigit())
        && let LoaderInstruction::DeployWithMaxDataLen { max_data_len } = check.instruction
        && o.instruction_data_sha256.as_ref() == Some(&sha(deploy_bytes(max_data_len)))
        && {
            let loader = &view["diagnostic"]["worker_execution"]["matched"]["loader"];
            loader.is_null() || loader["max_data_len"] == max_data_len
        }
    {
        return Ok(Some(
            json!({"instruction":"DeployWithMaxDataLen", "max_data_len":max_data_len, "accounts_sha256":check.accounts_sha256,
            "receipt_sha256":pin}),
        ));
    }
    Ok(None)
}

// Admission calls this on the checked, closed predecessor. Its operation can
// differ from the current pointer during retirement. No RPC can run here.
pub(crate) fn confirmed_deploy(c: &Connection, v: &V) -> Result<bool> {
    if let Some(site) = Site::from_view(v)
        && let Some((digest, o)) = pinned::<Observation>(c, site.epoch, KIND, &site.key())?
        && o.valid(&site)
    {
        return Ok(deployment(c, &o, &digest, v)?.is_some());
    }
    Ok(false)
}

// Require the exact signed top-level instruction. In particular a missing
// or unsupported CPI program is not evidence of a missing Ed25519 builtin.
pub(crate) fn confirmed_ed25519(c: &Connection, v: &V) -> Result<bool> {
    let w = &v["diagnostic"]["worker_execution"]["matched"];
    if let Some(site) = Site::from_view(v)
        && let Some((_, o)) = pinned::<Observation>(c, site.epoch, KIND, &site.key())?
        && o.valid(&site)
        && site.chain_error.is_none()
        && o.top_level_program == ED25519
        && w["error"] == "UnsupportedProgramId"
        && w["bank_slot"] == site.slot
        && w["parent_slot"] == o.parent_slot
        && let Some(comparison) = o.instruction_comparison(v)
    {
        return Ok(comparison["matches_worker_program"] == true
            && comparison["matches_worker_data"] == true);
    }
    Ok(false)
}

// A feature-account experiment is confined to a checked top-level VM
// failure. Reopen the signed observation under its exact drain binding, even
// when the current pointer already identifies a successor.
pub(crate) fn confirmed_vm_call(c: &Connection, v: &V) -> Result<bool> {
    let worker = &v["diagnostic"]["worker_execution"]["matched"];
    if let Some(site) = Site::from_view(v)
        && let Some((_, o)) = pinned::<Observation>(c, site.epoch, KIND, &site.key())?
        && o.valid(&site)
        && site.chain_error.is_none()
        && worker["error"] == "ProgramFailedToComplete"
        && worker["bank_slot"] == site.slot
        && worker["parent_slot"] == o.parent_slot
        && let Some(comparison) = o.instruction_comparison(v)
    {
        return Ok(comparison["matches_worker_program"] == true
            && comparison["matches_worker_data"] == true);
    }
    Ok(false)
}

// Invalid optional evidence is never shown, and cannot make an otherwise
// valid diagnostic unavailable. Keep the original checked result unchanged.
pub(super) fn attach(c: &Connection, v: &mut V) -> Result<()> {
    let Some(site) = Site::from_view(v) else {
        return Ok(());
    };
    if let Some((digest, o)) = pinned::<Observation>(c, site.epoch, KIND, &site.key())?
        && o.valid(&site)
    {
        let mut extra = json!({"slot":site.slot,"transaction":site.transaction,"instruction":site.instruction,
            "top_level_program":o.top_level_program, "blockhash":o.blockhash, "parent_slot":o.parent_slot,
            "chain_success":site.chain_error.is_none(), "signature_matched":site.signature_sha256.is_some(),
            "receipt_sha256":digest,"retry_authorized":false});
        if let Some(error) = &site.chain_error {
            extra["chain_error"] = json!({"InstructionError":[site.instruction, error]});
            extra["legacy_signatures_verified"] = json!(true);
        }
        let used = serde_json::to_vec(v)?.len() + serde_json::to_vec(&extra)?.len() + 32;
        if used <= DIAGNOSTIC_LIMIT {
            if let Some(comparison) = o.instruction_comparison(v)
                && used + serde_json::to_vec(&comparison)?.len() + 40 <= DIAGNOSTIC_LIMIT
            {
                extra["instruction_comparison"] = comparison;
                if let Some(deploy) = deployment(c, &o, &digest, v)?
                    && serde_json::to_vec(v)?.len()
                        + serde_json::to_vec(&extra)?.len()
                        + serde_json::to_vec(&deploy)?.len()
                        + 64
                        <= DIAGNOSTIC_LIMIT
                {
                    extra["loader"] = deploy;
                }
            }
            if let Some(proof) = &o.predecessor_vote
                && let Some((summary, link)) = proof.summary(&o, v)
                && used + serde_json::to_vec(&summary)?.len() + 32 <= DIAGNOSTIC_LIMIT
            {
                // Budget the existing evidence first, even if neither
                // addition fits the agent's diagnostic envelope.
                let with_link = used
                    + serde_json::to_vec(&summary)?.len()
                    + serde_json::to_vec(&link)?.len()
                    + 64;
                extra["predecessor_vote"] = summary;
                if with_link <= DIAGNOSTIC_LIMIT {
                    extra["worker_link"] = link;
                    if let Some(opening) = rewards::summary(c, &site, v, &extra)?
                        && with_link + serde_json::to_vec(&opening)?.len() + 32 <= DIAGNOSTIC_LIMIT
                    {
                        let with_rewards = with_link + serde_json::to_vec(&opening)?.len() + 32;
                        extra["opening_rewards"] = opening;
                        if let Some(features) = activations::summary(c, &site, &extra)?
                            && with_rewards + serde_json::to_vec(&features)?.len() + 32
                                <= DIAGNOSTIC_LIMIT
                        {
                            extra["feature_activations"] = features;
                        }
                    }
                }
            }
            if let Some((field, summary)) = supplement::summary(c, &o, &digest, v)?
                && serde_json::to_vec(v)?.len()
                    + serde_json::to_vec(&extra)?.len()
                    + serde_json::to_vec(&summary)?.len()
                    + 80
                    <= DIAGNOSTIC_LIMIT
            {
                extra[field] = summary;
            }
            v["finalized_position"] = extra;
        }
    }
    Ok(())
}

enum Measurement {
    Position(Box<Observation>),
    Loader(String, Box<Observation>),
    Supplement(Box<supplement::Proof>),
    Rewards(rewards::Check),
    Activations(activations::Check),
}

struct Pending {
    site: Site,
    handle: JoinHandle<Option<Measurement>>,
}

#[derive(Default)]
pub(super) struct Probes {
    pending: Option<Pending>,
    retry: BTreeMap<String, i64>,
}

impl Probes {
    pub(super) fn finished(&self) -> Option<u64> {
        let p = self.pending.as_ref()?;
        p.handle.is_finished().then_some(p.site.epoch)
    }

    pub(super) fn join(&mut self) {
        if let Some(task) = self.pending.take() {
            let _ = task.handle.join();
        }
    }

    // Only commit on the controller thread, after revalidating the current
    // diagnostic. Do not change evidence underneath an active agent turn.
    pub(super) fn collect(&mut self, db: &State, current: Option<&V>) -> Result<()> {
        let Some(p) = self.pending.as_ref() else {
            return Ok(());
        };
        if !p.handle.is_finished() {
            return Ok(());
        }
        let p = self.pending.take().unwrap();
        if let Ok(Some(result)) = p.handle.join()
            && let Some(current) = current
            && Site::from_view(current).as_ref() == Some(&p.site)
        {
            db.transaction(|c| {
                match result {
                    Measurement::Position(mut obs)
                        if obs.valid(&p.site) && !has_pin(c, &p.site.key())? =>
                    {
                        let digest = crate::state::evidence(c, p.site.epoch, KIND, &obs)?;
                        put(c, &p.site.key(), &digest)?;
                        LoaderCheck::commit(c, current, &digest, &mut obs)?;
                    }
                    Measurement::Loader(digest, mut obs) if obs.valid(&p.site) => {
                        LoaderCheck::commit(c, current, &digest, &mut obs)?;
                    }
                    Measurement::Supplement(check) => check.commit(c, &p.site, current)?,
                    Measurement::Rewards(check) => check.commit(c, &p.site, current)?,
                    Measurement::Activations(check) => check.commit(c, &p.site, current)?,
                    _ => {}
                }
                Ok(())
            })?;
        }
        Ok(())
    }

    pub(super) fn start(&mut self, c: &Connection, v: &V) -> Result<()> {
        if self.pending.is_some() {
            return Ok(());
        }
        let Some(site) = Site::from_view(v) else {
            return Ok(());
        };
        // One bounded background task at a time. After a restart the
        // transaction can already be committed but the opening block absent.
        enum Task {
            Position(Option<boundary::Target>),
            Loader(String),
            Supplement(Box<supplement::Query>),
            Rewards(rewards::Query),
            Activations(activations::Query),
        }
        let (key, task) = match v.get("finalized_position") {
            Some(position) if supplement::candidate(&site, v) => {
                let Some(q) = supplement::query(c, &site, v, position)? else {
                    return Ok(());
                };
                (q.key(), Task::Supplement(Box::new(q)))
            }
            Some(_) if site.chain_error.is_some() => return Ok(()),
            Some(position) if position["top_level_program"] == goal::UPGRADEABLE_LOADER => {
                let Some((digest, prior)) =
                    pinned::<Observation>(c, site.epoch, KIND, &site.key())?
                else {
                    return Ok(());
                };
                if position["receipt_sha256"] != digest
                    || !prior.valid(&site)
                    || !prior.matches_loader(v)
                {
                    return Ok(());
                }
                (site.loader_key(), Task::Loader(digest))
            }
            Some(position) if position.get("opening_rewards").is_some() => {
                let Some(query) = activations::Query::new(position) else {
                    return Ok(());
                };
                (activations::key(&site), Task::Activations(query))
            }
            Some(position) => {
                let Some(query) = rewards::Query::new(v, position) else {
                    return Ok(());
                };
                (rewards::key(&site), Task::Rewards(query))
            }
            None => (
                site.key(),
                Task::Position(boundary::Target::from_view(v, &site)),
            ),
        };
        if self.retry.get(&key).is_some_and(|t| *t > now()) || has_pin(c, &key)? {
            return Ok(());
        }
        self.retry.insert(key, now() + 3600);
        let query = site.clone();
        if let Ok(handle) = thread::Builder::new()
            .name("finalized-position".into())
            .spawn(move || match task {
                Task::Supplement(q) => q.fetch().map(Box::new).map(Measurement::Supplement),
                Task::Loader(digest) => {
                    fetch(query, None).map(|obs| Measurement::Loader(digest, Box::new(obs)))
                }
                Task::Activations(q) => q.fetch().map(Measurement::Activations),
                Task::Rewards(q) => q.fetch().map(Measurement::Rewards),
                Task::Position(target) => fetch(query, target)
                    .map(Box::new)
                    .map(Measurement::Position),
            })
        {
            self.pending = Some(Pending { site, handle });
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const PROGRAM: &str = "Vote111111111111111111111111111111111111111";
    pub(super) fn sample() -> (V, V) {
        let view = json!({
            "epoch":294, "attempt":1, "operation":uuid::Uuid::new_v4(), "ticket":"T",
            "production":false, "state":"failed", "spec_sha256":sha("order"), "receipt_sha256":sha("drain"),
            "diagnostic":{"execution_mismatch":{"slot":127008001,"entry":3,"transaction":1,
                "expected":"Success","actual":{"Error":{"InstructionError":{"instruction_index":1,"error":{"Custom":2}}}}}}
        });
        let rpc = json!({"jsonrpc":"2.0","id":127008001,"result":{"blockhash":bs58::encode([13;32]).into_string(),
        "parentSlot":127008000, "transactions":[null,{
            "meta":{"err":null,"logMessages":["excluded"]},
            "transaction":{"signatures":[bs58::encode([42;64]).into_string()],
                 "message":{"accountKeys":["payer", PROGRAM], "instructions":[null,{"programIdIndex":1}]}}
        }]}});
        (view, rpc)
    }

    pub(super) fn compare(v: &V, data: &V) -> Option<Observation> {
        let site = Site::from_view(v)?;
        let target = boundary::Target::from_view(v, &site);
        Observation::parse(site, &serde_json::to_vec(data).ok()?, target, |_| None)
    }

    #[test]
    fn compare_only_finalized_success_at_checked_offsets() {
        let (view, reply) = sample();
        let proof = compare(&view, &reply).unwrap();
        assert_eq!(proof.top_level_program, PROGRAM);
        assert!(proof.site.signature_sha256.is_none());
        assert!(!serde_json::to_string(&proof).unwrap().contains("excluded"));
        for (path, bad) in [
            ("/id", json!(127008002)),
            ("/jsonrpc", json!(1)),
            ("/result/parentSlot", json!(127008001)),
            ("/result/blockhash", json!("unknown")),
            ("/result/transactions/1/meta", json!({})),
            ("/result/transactions/1/meta/err", json!("failure")),
            (
                "/result/transactions/1/transaction/message/instructions/1/programIdIndex",
                json!(2),
            ),
            (
                "/result/transactions/1/transaction/message/accountKeys/1",
                json!("untrusted"),
            ),
            (
                "/result/transactions/1/transaction/signatures/0",
                json!("bad"),
            ),
        ] {
            let mut bad_reply = reply.clone();
            *bad_reply.pointer_mut(path).unwrap() = bad;
            assert!(compare(&view, &bad_reply).is_none(), "{path}");
        }
        for (path, bad) in [
            ("/state", json!("running")),
            ("/production", json!(true)),
            ("/diagnostic/execution_mismatch/transaction", json!(0)),
            ("/diagnostic/execution_mismatch/expected", json!("Error")),
            (
                "/diagnostic/execution_mismatch/actual/Error/InstructionError/instruction_index",
                json!(0),
            ),
            ("/diagnostic/execution_mismatch", V::Null),
            ("/receipt_sha256", V::Null),
        ] {
            let mut bad_view = view.clone();
            *bad_view.pointer_mut(path).unwrap() = bad;
            assert!(compare(&bad_view, &reply).is_none(), "{path}");
        }
        let mut with_error = reply.clone();
        with_error["error"] = json!({"message":"ignored"});
        assert!(compare(&view, &with_error).is_none());
        let mut with_hash = view;
        with_hash["diagnostic"]["execution_mismatch"]["signature_sha256"] = json!(sha([42; 64]));
        assert!(compare(&with_hash, &reply).is_some());
        with_hash["diagnostic"]["execution_mismatch"]["signature_sha256"] = json!(sha([43; 64]));
        assert!(compare(&with_hash, &reply).is_none());
    }

    pub(super) fn ready(v: &V, reply: &V) -> Result<Probes> {
        let obs = compare(v, reply).unwrap();
        let site = obs.site.clone();
        let handle = thread::spawn(move || Some(Measurement::Position(Box::new(obs))));
        while !handle.is_finished() {
            thread::yield_now();
        }
        Ok(Probes {
            pending: Some(Pending { site, handle }),
            ..Default::default()
        })
    }

    #[test]
    fn finalized_instruction_compares_only_the_signature_bound_program_and_data() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let (mut view, mut rpc) = sample();
        view["epoch"] = json!(n);
        view["ticket"] = json!(id);
        let mismatch = &mut view["diagnostic"]["execution_mismatch"];
        mismatch["signature_sha256"] = json!(sha([42; 64]));
        mismatch["actual"]["Error"]["InstructionError"]["error"] = json!("ProgramFailedToComplete");
        let bytes = [0, 0, 7, 42, 99];
        let site = Site::from_view(&view).unwrap();
        let legacy = compare(&view, &rpc).unwrap();
        assert!(
            serde_json::to_value(&legacy)?
                .get("instruction_data_sha256")
                .is_none()
        );
        let worker = json!({"slot":site.slot,"entry":3,"signature_sha256":sha([42;64]),
            "program_id":hex::encode(bs58::decode(PROGRAM).into_vec()?),"instruction_index":1,
            "instruction_data_sha256":sha(bytes),"error":"ProgramFailedToComplete"});
        view["diagnostic"]["worker_execution"] = json!({"matched":worker});
        let data = "/result/transactions/1/transaction/message/instructions/1/data";
        for invalid in [
            json!(false),
            json!("?!"),
            json!("1".repeat(1233)),
            json!("2".repeat(3000)),
        ] {
            rpc.pointer_mut(data.trim_end_matches("/data")).unwrap()["data"] = invalid;
            assert!(
                compare(&view, &rpc)
                    .unwrap()
                    .instruction_comparison(&view)
                    .is_none()
            );
        }
        *rpc.pointer_mut(data).unwrap() = json!(bs58::encode(bytes).into_string());
        let obs = compare(&view, &rpc).unwrap();
        for field in [
            "slot",
            "entry",
            "instruction_index",
            "signature_sha256",
            "error",
        ] {
            let mut other = view.clone();
            other["diagnostic"]["worker_execution"]["matched"][field] = V::Null;
            assert!(obs.instruction_comparison(&other).is_none());
        }
        let mut different = view.clone();
        different["diagnostic"]["worker_execution"]["matched"]["program_id"] = json!(sha("other"));
        different["diagnostic"]["worker_execution"]["matched"]["instruction_data_sha256"] =
            json!(sha("wrong"));
        let flags = obs.instruction_comparison(&different).unwrap();
        assert_eq!(flags["matches_worker_data"], false);
        assert_eq!(flags["matches_worker_program"], false);
        ready(&view, &rpc)?.collect(&db, Some(&view))?;
        attach(&db.conn, &mut view)?;
        let f = &view["finalized_position"];
        assert_eq!(f["retry_authorized"], false);
        assert_eq!(
            f["instruction_comparison"],
            json!({"data_sha256":sha(bytes),
            "matches_worker_program":true,"matches_worker_data":true})
        );
        Ok(())
    }

    fn loader_sample(n: u64, ticket: &str, bytes: &[u8]) -> (V, V) {
        let (mut view, mut reply) = sample();
        view["epoch"] = json!(n);
        view["ticket"] = json!(ticket);
        let mismatch = &mut view["diagnostic"]["execution_mismatch"];
        mismatch["signature_sha256"] = json!(sha([42; 64]));
        mismatch["actual"]["Error"]["InstructionError"]["error"] = json!("InvalidAccountData");
        let program = goal::UPGRADEABLE_LOADER;
        let message = &mut reply["result"]["transactions"][1]["transaction"]["message"];
        message["accountKeys"][1] = json!(program);
        message["accountKeys"][0] = json!(bs58::encode([42; 32]).into_string());
        message["instructions"][1]["accounts"] = json!(vec![0; 8]);
        message["instructions"][1]["data"] = json!(bs58::encode(bytes).into_string());
        view["diagnostic"]["worker_execution"] = json!({"matched":{
            "slot":127008001, "entry":3, "bank_slot":127008001, "parent_slot":127008000,
            "signature_sha256":sha([42;64]), "instruction_index":1, "error":"InvalidAccountData",
            "program_id":hex::encode(bs58::decode(program).into_vec().unwrap()),
            "accounts_sha256":sha(([0u8].into_iter().chain([42;32])).cycle().take(8*33).collect::<Vec<_>>()),
            "instruction_data_sha256":sha(bytes)
        }});
        (view, reply)
    }

    #[test]
    fn loader_comparison_names_both_digests_and_requires_exact_signed_match() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let bytes = [2, 0, 0, 0, 0x34, 0x12, 0, 0, 0, 0, 0, 0];
        let (view, rpc) = loader_sample(n, &id, &bytes);
        ready(&view, &rpc)?.collect(&db, Some(&view))?;
        let mut checked = view.clone();
        attach(&db.conn, &mut checked)?;
        let position = &checked["finalized_position"];
        assert_eq!(position["retry_authorized"], false);
        let comparison = &position["instruction_comparison"];
        assert_eq!(comparison["matches_worker_data"], true);
        assert_eq!(comparison["matches_worker_program"], true);
        assert_eq!(comparison["program_id"], comparison["worker_program_id"]);
        assert_eq!(comparison["worker_data_sha256"], sha(bytes));
        assert_eq!(comparison["data_sha256"], sha(bytes));
        assert_eq!(position["loader"]["instruction"], "DeployWithMaxDataLen");
        assert_eq!(position["loader"]["max_data_len"], 0x1234);
        assert!(confirmed_deploy(&db.conn, &view)?);
        for capacity in [0x1234, 0x1235] {
            let mut local = view.clone();
            local["diagnostic"]["worker_execution"]["matched"]["loader"] =
                json!({"step":"FromElf", "max_data_len":capacity});
            assert_eq!(confirmed_deploy(&db.conn, &local)?, capacity == 0x1234);
        }
        for (field, different) in [
            ("program_id", "matches_worker_program"),
            ("instruction_data_sha256", "matches_worker_data"),
        ] {
            let mut other = view.clone();
            other["diagnostic"]["worker_execution"]["matched"][field] = json!(sha("wrong"));
            attach(&db.conn, &mut other)?;
            let f = &other["finalized_position"];
            assert_eq!(f["instruction_comparison"][different], false);
            assert!(f.get("loader").is_none());
            assert!(!confirmed_deploy(&db.conn, &other)?);
        }
        for field in [
            "entry",
            "signature_sha256",
            "instruction_index",
            "parent_slot",
            "accounts_sha256",
            "bank_slot",
            "program_id",
            "instruction_data_sha256",
            "error",
        ] {
            let mut stale = checked.clone();
            stale["diagnostic"]["worker_execution"]["matched"][field] = V::Null;
            assert!(!confirmed_deploy(&db.conn, &stale)?, "{field}");
        }
        for field in [
            "ticket",
            "attempt",
            "operation",
            "spec_sha256",
            "receipt_sha256",
        ] {
            let mut stale = checked.clone();
            stale[field] = json!("stale");
            assert!(!confirmed_deploy(&db.conn, &stale)?, "{field}");
        }
        let mut probes = Probes::default();
        probes.start(&db.conn, &checked)?;
        assert!(probes.pending.is_none());
        Ok(())
    }

    #[test]
    fn loader_supplement_rechecks_prior_position_and_canonical_preimage() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let bytes = deploy_bytes(1_000_000);
        let (view, rpc) = loader_sample(n, &id, &bytes);
        let mut obs = compare(&view, &rpc).unwrap();
        let site = obs.site.clone();
        // Old receipt contains a digest but no instruction type or raw bytes.
        let raw = serde_json::to_string(&obs)?;
        assert!(!raw.contains("loader") && !raw.contains(&bs58::encode(bytes).into_string()));
        let pin = crate::state::evidence(&db.conn, n, KIND, &obs)?;
        put(&db.conn, &site.key(), &pin)?;
        let mut projected = view.clone();
        attach(&db.conn, &mut projected)?;
        assert_eq!(
            projected["finalized_position"]["instruction_comparison"]["matches_worker_data"],
            true
        );
        assert!(projected["finalized_position"].get("loader").is_none());
        projected["finalized_position"]["loader"] =
            json!({"instruction":"DeployWithMaxDataLen","max_data_len":1_000_000});
        assert!(!confirmed_deploy(&db.conn, &projected)?);

        let mut wrong = rpc.clone();
        wrong["result"]["blockhash"] = json!(bs58::encode([17; 32]).into_string());
        LoaderCheck::commit(&db.conn, &view, &pin, &mut compare(&view, &wrong).unwrap())?;
        LoaderCheck::commit(
            &db.conn,
            &view,
            &sha("other"),
            &mut compare(&view, &rpc).unwrap(),
        )?;
        for index in [json!(1), json!(2), json!(-1), V::Null] {
            let mut wrong = rpc.clone();
            wrong["result"]["transactions"][1]["transaction"]["message"]["instructions"][1]["accounts"]
                [0] = index;
            LoaderCheck::commit(&db.conn, &view, &pin, &mut compare(&view, &wrong).unwrap())?;
        }
        assert!(!has_pin(&db.conn, &site.loader_key())?);
        LoaderCheck::commit(&db.conn, &view, &pin, &mut obs)?;
        assert!(confirmed_deploy(&db.conn, &view)?);
        let (same_pin, prior) = pinned::<Observation>(&db.conn, n, KIND, &site.key())?.unwrap();
        assert_eq!(same_pin, pin);
        assert_eq!(serde_json::to_string(&prior)?, raw);
        let bad = LoaderCheck {
            accounts_sha256: view["diagnostic"]["worker_execution"]["matched"]["accounts_sha256"]
                .as_str()
                .unwrap()
                .into(),
            position_sha256: pin,
            response_sha256: sha("response"),
            instruction: LoaderInstruction::DeployWithMaxDataLen {
                max_data_len: 1_000_001,
            },
        };
        let forged = crate::state::evidence(&db.conn, n, LOADER_KIND, &bad)?;
        put(&db.conn, &site.loader_key(), &forged)?;
        assert!(!confirmed_deploy(&db.conn, &projected)?);
        Ok(())
    }

    #[test]
    fn only_the_exact_twelve_byte_loader_instruction_is_a_deployment() {
        let exact = deploy_bytes(1234);
        let mut wrong_tag = exact;
        wrong_tag[0] = 3;
        for bytes in [
            wrong_tag.to_vec(),
            exact[..11].to_vec(),
            [exact.as_slice(), &[0]].concat(),
        ] {
            let (v, rpc) = loader_sample(290, "T", &bytes);
            assert_eq!(
                compare(&v, &rpc).unwrap().loader,
                Some(LoaderInstruction::Other)
            );
        }
        let (mut v, mut rpc) = loader_sample(290, "T", &exact);
        rpc["result"]["transactions"][1]["transaction"]["message"]["accountKeys"][1] =
            json!(PROGRAM);
        let wrong = compare(&v, &rpc).unwrap();
        assert!(wrong.loader.is_none() && wrong.instruction_comparison(&v).is_none());
        rpc["result"]["transactions"][1]["transaction"]["message"]["accountKeys"][1] =
            json!(goal::UPGRADEABLE_LOADER);
        v["diagnostic"]["execution_mismatch"]
            .as_object_mut()
            .unwrap()
            .remove("signature_sha256");
        let unsigned = compare(&v, &rpc).unwrap();
        assert!(unsigned.loader.is_none() && unsigned.instruction_comparison(&v).is_none());
    }

    #[test]
    fn evidence_is_bound_to_one_drained_attempt_and_never_grants_retry() -> Result<()> {
        let (_root, db, n, id) = engine::review_fixture(None)?;
        let (mut view, reply) = sample();
        view["epoch"] = json!(n);
        view["ticket"] = json!(id);
        let before = db.epoch(n)?.version;
        let count = || {
            db.conn
                .query_row("SELECT count(*) FROM evidence WHERE kind=?", [KIND], |r| {
                    r.get::<_, i64>(0)
                })
        };
        ready(&view, &reply)?.collect(&db, None)?;
        assert_eq!(count()?, 0);
        for field in [
            "receipt_sha256",
            "spec_sha256",
            "ticket",
            "attempt",
            "epoch",
            "operation",
        ] {
            let mut other = view.clone();
            other[field] = json!("changed");
            ready(&view, &reply)?.collect(&db, Some(&other))?;
            assert_eq!(count()?, 0);
        }
        for _ in 0..2 {
            ready(&view, &reply)?.collect(&db, Some(&view))?;
            assert_eq!(count()?, 1);
        }
        let mut session = Session::default();
        session.wake(Some(&view));
        session.due = 1000;
        let mut enriched = view.clone();
        attach(&db.conn, &mut enriched)?;
        let extra = &enriched["finalized_position"];
        assert_eq!(extra["top_level_program"], PROGRAM);
        assert_eq!(extra["signature_matched"], false);
        assert_eq!(extra["retry_authorized"], false);
        assert!(extra.get("retry_basis").is_none());
        assert_eq!(db.epoch(n)?.version, before);
        assert_eq!(view["diagnostic"], enriched["diagnostic"]);
        assert!(!same_diagnostic(
            Some(&enriched),
            &json!({"diagnostic_replay":view})
        ));
        session.wake(Some(&enriched));
        assert_eq!(session.due, 0);
        session.due = 1000;
        session.wake(Some(&enriched));
        assert_eq!(session.due, 1000);
        let mut restarted = Probes::default();
        restarted.start(&db.conn, &view)?;
        assert!(restarted.pending.is_none());
        let mut stale = view.clone();
        stale["receipt_sha256"] = json!(sha("different"));
        attach(&db.conn, &mut stale)?;
        assert!(stale.get("finalized_position").is_none());
        db.conn
            .execute("UPDATE evidence SET data='{}' WHERE kind=?", [KIND])?;
        attach(&db.conn, &mut view)?;
        assert!(view.get("finalized_position").is_none());
        Ok(())
    }
}
