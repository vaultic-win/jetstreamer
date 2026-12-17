//! A crash before rename can leave an uncommitted state::publish file or
//! status barrier. Neither is a document. Keep its exact inode and digest
//! in the manifest and require matching committed evidence before removal.
use super::*;

#[derive(Clone, Copy)]
enum Write {
    Receipt,
    Barrier,
}

fn temporary(f: &local::Entry) -> Option<Write> {
    if f.directory {
        return None;
    }
    let (kind, name) = if let Some(name) = f.path.strip_prefix(".new-") {
        (Write::Receipt, name)
    } else {
        (Write::Barrier, f.path.strip_prefix("delivery/.pending-")?)
    };
    let id: Uuid = name.parse().ok()?;
    (id.to_string() == name
        && id.get_version_num() == 4
        && id.get_variant() == uuid::Variant::RFC4122)
        .then_some(kind)
}

pub(super) fn allowed(f: &local::Entry, order: &Order) -> bool {
    match temporary(f) {
        Some(Write::Receipt) => f.mode == 0o600,
        // journal::commit seals only after writing the entire binary UUID.
        Some(Write::Barrier) => {
            matches!(order.action, Action::Deliver { verify: false, .. })
                && (f.mode == 0o600 && f.size <= 16 || f.mode == 0o400 && f.size == 16)
        }
        None => false,
    }
}

pub(super) fn documents(m: &Manifest) -> impl Iterator<Item = &local::Entry> + Clone {
    m.0.iter()
        .filter(|f| !f.directory && temporary(f).is_none())
}

// Only needed on the rare interrupted-barrier path. The status cleanup
// precedes guardian retirement, so no loose status journals are required.
fn retired_status_ids(c: &Connection, n: u64) -> Result<Vec<Uuid>> {
    #[derive(Deserialize)]
    struct Index {
        journals: BTreeMap<Uuid, serde::de::IgnoredAny>,
    }
    let (digest, body): (String, String) = c.query_row(
        "SELECT sha,data FROM evidence WHERE epoch=? AND kind='status_journal_archive'",
        [n],
        |row| Ok((row.get(0)?, row.get(1)?)),
    )?;
    let receipt = serde_json::to_string(&digest)?;
    ensure!(
        sha(&body) == digest
            && retirement::has_proof(c, n, "status_journals_removed", &sha(&receipt), &receipt)?,
        "unconfirmed status archive"
    );
    Ok(serde_json::from_str::<Index>(&body)?
        .journals
        .into_keys()
        .collect())
}

pub(super) fn verify(c: &Connection, n: u64, archive: &Archive) -> Result<()> {
    let mut ids = None;
    for f in &archive.manifest.0 {
        let Some(kind) = temporary(f) else { continue };
        let prefix = |body: &[u8]| {
            body.get(..f.size as usize)
                .is_some_and(|bytes| sha(bytes) == f.hash)
        };
        let matches = match kind {
            Write::Receipt => archive.files.iter().any(|(name, body)| {
                matches!(
                    name.as_str(),
                    "drain.json" | "diagnostic-drain.json" | "archive-batch.json"
                ) && prefix(body.as_bytes())
            }),
            Write::Barrier => {
                if ids.is_none() {
                    ids = Some(retired_status_ids(c, n)?);
                }
                ids.iter().flatten().any(|id| prefix(id.as_bytes()))
            }
        };
        ensure!(matches, "unbound temporary operation file");
    }
    Ok(())
}
