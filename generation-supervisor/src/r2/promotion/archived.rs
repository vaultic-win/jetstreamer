//! Byte-preserving storage for the six epoch-specific delivery documents.
//! Only the original committed proof may use this resolver. Initial approval,
//! reader configuration and independent boundary evidence stay file-backed.
use super::*;
use crate::state;
use rusqlite::{Connection, OptionalExtension, params};
use std::{cell::RefCell, collections::BTreeMap};

const KIND: &str = "delivery_bundle";

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Bundle {
    epoch: u64,
    proof: String,
    files: BTreeMap<PathBuf, String>,
}

impl Bundle {
    fn read(&self, b: &Bound) -> Result<Vec<u8>> {
        b.validate()?;
        let data = self
            .files
            .get(&b.path)
            .context("missing archived document")?
            .as_bytes();
        ensure!(
            data.len() <= 16 << 20 && digest(data) == b.sha256,
            "archived delivery digest changed"
        );
        // Never hide a replaced file behind the saved bytes. A concurrent
        // unlink may cause a transient refusal, which is safe to retry.
        match b.path.symlink_metadata() {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(data.to_vec()),
            Err(e) => Err(e.into()),
            Ok(_) => b.read(),
        }
    }
}

fn load(c: &Connection, proof: &Value, n: u64) -> Result<Option<Bundle>> {
    let Some((hash, raw, count)) = c
        .query_row(
            "SELECT sha,data,count(*) OVER() FROM evidence WHERE epoch=? AND kind=?",
            params![n, KIND],
            |r| {
                Ok((
                    r.get::<_, String>(0)?,
                    r.get::<_, String>(1)?,
                    r.get::<_, u64>(2)?,
                ))
            },
        )
        .optional()?
    else {
        return Ok(None);
    };
    ensure!(
        count == 1 && state::sha(&raw) == hash,
        "ambiguous delivery archive"
    );
    let bundle: Bundle = serde_json::from_str(&raw)?;
    ensure!(
        bundle.epoch == n
            && bundle.files.len() == 6
            && bundle.proof == state::sha(proof.to_string())
            && c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=? AND proof=?)",
                params![n, proof.to_string()],
                |r| r.get(0)
            )?,
        "delivery archive does not match committed landing"
    );
    Ok(Some(bundle))
}

pub(crate) fn checked_saved(
    c: &Connection,
    proof: &Value,
    epoch: u64,
    archive: Option<&Path>,
) -> Result<Value> {
    match load(c, proof, epoch)? {
        None => checked_output(proof, epoch, archive),
        Some(saved) => checked_documents(proof, epoch, archive, &|b| saved.read(b)),
    }
}

pub(crate) fn saved_documents(
    c: &Connection,
    proof: &Value,
    n: u64,
) -> Result<BTreeMap<PathBuf, String>> {
    let saved = load(c, proof, n)?.context("delivery evidence not archived")?;
    checked_documents(proof, n, None, &|b| saved.read(b))?;
    Ok(saved
        .files
        .into_iter()
        .map(|(p, raw)| (p, state::sha(raw)))
        .collect())
}

pub(crate) fn save_delivery_evidence(c: &Connection, proof: &Value, n: u64) -> Result<()> {
    if load(c, proof, n)?.is_none() {
        ensure!(
            c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=? AND proof=?)",
                params![n, proof.to_string()],
                |r| r.get(0)
            )?,
            "no matching landing"
        );
        let files = RefCell::new(BTreeMap::new());
        checked_documents(proof, n, None, &|b| {
            let bytes = b.read()?;
            let prior = files
                .borrow_mut()
                .insert(b.path.clone(), String::from_utf8(bytes.clone())?);
            ensure!(prior.is_none(), "duplicate delivery input");
            Ok(bytes)
        })?;
        let files = files.into_inner();
        ensure!(files.len() == 6, "incomplete delivery evidence");
        state::evidence(
            c,
            n,
            KIND,
            &Bundle {
                epoch: n,
                proof: state::sha(proof.to_string()),
                files,
            },
        )?;
    }
    saved_documents(c, proof, n)?;
    Ok(())
}
