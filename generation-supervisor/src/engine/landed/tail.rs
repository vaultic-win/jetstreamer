//! A producer-only member is never an upload candidate. Compare its own
//! committed identity even when independent delivery evidence is missing.
//! Review is read-only. Only the normal fenced collector can use a permit.
use super::*;

#[derive(Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Comparison {
    NoReadyPair,
    Identical,
    Different,
}

#[derive(Debug, Serialize)]
struct Report {
    inventory_at: i64,
    local: replay::TailMember,
    canonical_bytes: Option<u64>,
    canonical_sha256: Option<String>,
    canonical_updates: Option<u64>,
    comparison: Comparison,
    blockers: Vec<String>,
    // Document the exact verified inputs to automatic local disposition.
    historical_peers_sha256: Option<&'static str>,
    obsolete_review: Option<Value>,
    obsolete_review_sha256: Option<String>,
    #[serde(skip)]
    checked: Option<Checked>,
}

#[derive(Debug, PartialEq, Eq, Serialize)]
pub(crate) struct Checked {
    inventory_at: i64,
    pub(crate) local: replay::TailMember,
    peers: [r2::Pair; 2],
    pub(super) boundaries: [Value; 2],
    historical_peers_sha256: Option<&'static str>,
    pub(crate) obsolete: Option<String>,
}

impl Checked {
    // Persist the retirement decision without retaining private paths.
    pub(super) fn compact_record(&self) -> Value {
        json!({"schema":"generation-supervisor-private-tail-retired-v1",
            "epoch":self.local.epoch,"local_sha256":self.local.sha256,
            "local_bytes":self.local.archive.length,"local_updates":self.local.updates,
            "boundaries":self.boundaries,"obsolete":self.obsolete,
            "historical_peers_sha256":self.historical_peers_sha256})
    }

    pub(crate) fn check_disposition(&self) -> Result<()> {
        let pair = self.peers[0].classify()?;
        let identical = pair.archive_length == Some(self.local.archive.length)
            && pair.sidecar_sha256.as_ref() == Some(&self.local.sha256);
        ensure!(
            self.peers[0].epoch == self.local.epoch
                && pair.state == r2::InventoryState::ReadyPair
                && identical == self.obsolete.is_none(),
            "private archive disposition disagrees with canonical identity"
        );
        Ok(())
    }

    // Rebinding a release does not invalidate the persisted inventory immediately.
    // A saved prior_delivery alone cannot replace active enrollment.
    pub(super) fn fence(
        &self,
        db: &State,
        fence: &routes::Fence,
        destination: &r2::Destination,
    ) -> Result<()> {
        let c = &db.conn;
        ensure!(
            (0..1800).contains(&now().saturating_sub(self.inventory_at))
                && !get::<bool>(c, "report_pending")?.unwrap_or(false)
                && get::<i64>(c, "inventory_at")? == Some(self.inventory_at)
                && get::<i64>(c, "status_inventory_at")? == Some(self.inventory_at)
                && get::<String>(c, "inventory_dest")?.as_ref() == Some(&destination.account),
            "private tail inventory stale or changed"
        );
        if let Some(hash) = self.historical_peers_sha256 {
            ensure!(hash == r2::TailPeers::SHA256, "private peer packet changed");
            // Reopen the exact companion, even when resuming between unlinks.
            r2::TailPeers::load()?;
        }
        for pair in &self.peers {
            let n = pair.epoch;
            if self.historical_peers_sha256.is_some() {
                let e = db.epoch(n)?;
                ensure!(
                    !fence.existing_proofs.contains_key(&n) && historical_candidate(db, &e)?,
                    "E{n} historical peer superseded or claimed"
                );
                held::idle(db, &e)?;
                continue;
            }
            let e = db.epoch(n)?;
            ensure!(
                e.delivery_complete()
                    && e.inventory == "ready-pair"
                    && (e.phase == Phase::Landed
                        || (e.phase == Phase::ReadyPair && e.prior_verified)),
                "E{n} delivery held or no longer verified"
            );
            held::idle(db, &e)?;
            if e.phase == Phase::Landed {
                let proof: String =
                    c.query_row("SELECT proof FROM landings WHERE epoch=?", [n], |r| {
                        r.get(0)
                    })?;
                let row = r2::Observation {
                    destination: destination.clone(),
                    pair: pair.clone(),
                    status: None,
                };
                ensure!(
                    compact::matches(c, n, &serde_json::from_str(&proof)?, &row)?,
                    "E{n} landing changed"
                );
                continue;
            }
            let pin = fence
                .existing_proofs
                .get(&n)
                .with_context(|| format!("Missing current E{n} proof enrollment"))?;
            let wrapper: Value = serde_json::from_slice(&pin.read()?)?;
            let proof = wrapper.get("delivery").unwrap_or(&wrapper);
            ensure!(
                get::<Value>(&db.conn, &format!("prior_delivery:{n}"))?.as_ref() == Some(proof)
                    && proof["pair"] == json!(pair)
                    && proof["destination"] == json!(destination),
                "E{n} proof enrollment changed"
            );
        }
        Ok(())
    }

    pub(super) fn inspect(
        &self,
        inspect: &Inspect<'_>,
        destination: &r2::Destination,
    ) -> Result<()> {
        for pair in &self.peers {
            let observed = inspect(pair.epoch)?;
            ensure!(
                observed.destination == *destination
                    && observed.status.is_none()
                    && observed.pair == *pair,
                "E{} archive, marker or status changed before private cleanup",
                pair.epoch
            );
        }
        Ok(())
    }
}

impl Report {
    fn decision(self, approved: Option<&str>) -> Result<Checked> {
        let n = self.local.epoch;
        let summary = match self.comparison {
            Comparison::Different => format!(
                "Private E{n} differs from R2. Preserve both. No re-upload. Local {} B vs R2 {} B. ",
                self.local.archive.length,
                self.canonical_bytes.context("missing canonical length")?
            ),
            Comparison::Identical => format!("Private E{n} matches R2. "),
            Comparison::NoReadyPair => format!("Private E{n} is verification-only. "),
        };
        ensure!(
            self.blockers.is_empty(),
            "{summary}{}",
            self.blockers.join(". ")
        );
        let checked = self.checked.context("incomplete private tail comparison")?;
        ensure!(
            approved.is_none() || checked.obsolete.as_deref() == approved,
            "{summary}Disposition differs from the optional owner restriction"
        );
        Ok(checked)
    }
}

// A private tail carries the exact previous terminal bank across the seam.
// Its raw counter increment includes every emitted account update. Only the
// already verified reader reports count here, never a progress estimate.
fn updates(delivery: &Value, historical: Option<&r2::TailPeers>) -> Result<u64> {
    let local: r2::Bound = serde_json::from_value(delivery["local"].clone())?;
    let bytes = match historical {
        Some(packet) => packet.read(&local)?,
        None => local.read()?,
    };
    let doc: Value = serde_json::from_slice(&bytes)?;
    let report = &doc["local_playback"]["report"]["report"];
    ["transaction_updates", "orphan_updates", "epoch_updates"]
        .into_iter()
        .try_fold(0u64, |total, k| {
            total
                .checked_add(report[k].as_u64().context("missing playback count")?)
                .context("update count overflow")
        })
}

// The archived receipts can only witness the two untouched imports. They
// never authorize work on those imports or replace a disputed local proof.
fn historical_candidate(db: &State, e: &Epoch) -> Result<bool> {
    let n = e.epoch;
    let c = &db.conn;
    Ok(matches!(n, 260 | 261)
        && e.imported
        && e.phase == Phase::ReadyPair
        && e.delivery_complete()
        && e.status.is_none()
        && e.landed.is_none()
        && !e.prior_verified
        && e.artifacts.is_empty()
        && get::<Value>(c, &format!("prior_delivery:{n}"))?.is_none()
        && !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
          OR EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind='confirmed_r2_corruption')",
            [n],
            |r| r.get(0),
        )?)
}

fn historical_peer(packet: &r2::TailPeers, row: &r2::Observation) -> Result<Peer> {
    let (proof, endpoint) = packet.verify(row)?;
    let (left, _) =
        landing_links::finalized_with(&endpoint, row.pair.epoch, &|pin| packet.read(pin))?;
    ensure!(left.is_some(), "missing historical finalized parent");
    Ok((proof, endpoint))
}

fn assess(db: &State, epoch: &Epoch, archive: &replay::Archive, resuming: bool) -> Result<Report> {
    use r2::InventoryState::*;
    let c = &db.conn;
    let n = epoch.epoch;
    let t = epoch.private_tail.context("no private tail")?.through;
    ensure!((n, t) == (259, 260), "unexpected private cohort");
    let output = *epoch
        .artifacts
        .get(2)
        .context("private output registration")?;
    let (mut root, nested): (PathBuf, bool) = c.query_row(
        "SELECT root,json_extract(data,'$.epoch_dir') IS NOT NULL
         FROM storage_nodes JOIN storage_artifacts USING(node) WHERE id=? AND node=?
         AND json_extract(data,'$.epoch')=?",
        params![output.to_string(), db.config.node, n],
        |row| Ok((PathBuf::from(row.get::<_, String>(0)?), row.get(1)?)),
    )?;
    if nested {
        root.push(format!("epoch-{n}"));
    }
    ensure!(
        archive.epoch == n
            && archive.bytes == epoch.archive_bytes
            && archive.path == root.join(output.to_string()).join(r2::archive_key(n)?),
        "wrong private output registration"
    );
    let saved = if resuming
        && matches!(archive.receipt.path.symlink_metadata(), Err(e) if e.kind()==std::io::ErrorKind::NotFound)
    {
        Some(saved_batch(c, archive)?)
    } else {
        None
    };
    let local = archive
        .tail_member(resuming, t, saved)
        .with_context(|| format!("Recheck private E{t} batch and file identities"))?;
    let inventory_at = get::<i64>(c, "inventory_at")?.context("no private tail inventory")?;
    let inventory =
        get::<Vec<r2::Observation>>(c, "inventory")?.context("no authenticated inventory")?;
    ensure!(
        inventory
            .iter()
            .map(|o| o.pair.epoch)
            .eq(db.config.first..=db.config.last)
            && db.config.first <= n
            && db.config.last > t,
        "incomplete or ambiguous private tail inventory"
    );
    let first = (n - db.config.first) as usize;
    let rows = &inventory[first..first + 3];
    let canonical = rows[1].pair.classify()?;
    let comparison = if canonical.state != ReadyPair {
        Comparison::NoReadyPair
    } else if canonical.sidecar_sha256.as_ref() == Some(&local.sha256)
        && canonical.archive_length == Some(local.archive.length)
    {
        Comparison::Identical
    } else {
        Comparison::Different
    };
    let mut report = Report {
        inventory_at,
        local,
        canonical_bytes: canonical.archive_length,
        canonical_sha256: canonical.sidecar_sha256,
        comparison,
        canonical_updates: None,
        blockers: vec![],
        historical_peers_sha256: None,
        obsolete_review: None,
        obsolete_review_sha256: None,
        checked: None,
    };
    if !(0..1800).contains(&now().saturating_sub(inventory_at))
        || get::<bool>(c, "report_pending")?.unwrap_or(false)
        || get::<i64>(c, "status_inventory_at")? != Some(inventory_at)
        || get::<String>(c, "inventory_dest")?.as_ref() != Some(&rows[0].destination.account)
    {
        report
            .blockers
            .push("Refresh stale authenticated inventory".into());
    }
    let historical = if historical_candidate(db, &db.epoch(t)?)?
        && historical_candidate(db, &db.epoch(t + 1)?)?
    {
        Some(
            r2::TailPeers::load()
                .context("missing or invalid historical E260/E261 delivery proofs")?,
        )
    } else {
        None
    };
    report.historical_peers_sha256 = historical.as_ref().map(|_| r2::TailPeers::SHA256);
    let mut peers = [None, None, None];
    for (peer, row) in peers.iter_mut().zip(rows) {
        let k = row.pair.epoch;
        let state = row.pair.classify()?.state;
        if row.destination != rows[0].destination {
            report.blockers.push(format!("E{k} destination changed"));
        } else if state != ReadyPair {
            report.blockers.push(match state {
                Missing => format!("Await independent E{k} delivery"),
                ArchiveOnly => format!("Reconcile existing E{k} upload and marker"),
                _ => format!("Disputed E{k} pair ({state:?}). Preserve both keys"),
            });
        } else if row.status.is_some() || !status_clear(c, k)? {
            report
                .blockers
                .push(format!("Await E{k} status retirement"));
        } else {
            let e = db.epoch(k)?;
            if e.held || e.operation.is_some() || e.owner.is_some() || e.status.is_some() {
                report.blockers.push(format!("E{k} held or still claimed"));
            } else if k > n
                && let Some(packet) = &historical
            {
                *peer =
                    Some(historical_peer(packet, row).with_context(|| {
                        format!("E{k} historical delivery proof did not verify")
                    })?);
            } else if !e.prior_verified && e.phase != Phase::Landed {
                report
                    .blockers
                    .push(format!("Enroll verified E{k} delivery proof"));
            } else {
                match qualified_peer(c, row) {
                    Ok(Some(p)) => *peer = Some(p),
                    Ok(None) => report
                        .blockers
                        .push(format!("E{k} proof missing or pair changed")),
                    Err(_) => report
                        .blockers
                        .push(format!("E{k} proof failed revalidation")),
                }
            }
        }
    }
    if historical.is_some()
        && let Some((_, endpoint)) = &peers[0]
    {
        // The original 259 acceptance has no right-side census. Require
        // its own finalized parent as well as the two independent children.
        ensure!(
            landing_links::finalized(endpoint, n)?.0.is_some(),
            "missing finalized E259 parent"
        );
    }
    let mut links = Vec::new();
    for (i, pair) in peers.windows(2).enumerate() {
        if let [Some(a), Some(b)] = pair {
            let left = n + i as u64;
            match checked_seam(left, left + 1, a, b) {
                Ok(v) => links.push(v),
                Err(e) => report.blockers.push(e.to_string()),
            }
        }
    }
    if report.comparison == Comparison::Different
        && let Some((delivery, _)) = &peers[1]
    {
        match updates(delivery, historical.as_ref()) {
            Ok(count) => {
                report.canonical_updates = Some(count);
                if count != report.local.updates {
                    report
                        .blockers
                        .push(format!("E{t} account update counts disagree"));
                }
            }
            Err(_) => report
                .blockers
                .push(format!("Need original qualified E{t} playback counters")),
        }
    }
    if !report.blockers.is_empty() {
        return Ok(report);
    }
    let [Some((delivery, _)), Some((tail, _)), Some(_)] = peers else {
        bail!("incomplete peer proofs")
    };
    let boundaries: [Value; 2] = links
        .try_into()
        .map_err(|_| anyhow::anyhow!("missing private boundaries"))?;
    ensure!(
        delivery["archive_sha256"] == archive.sha256
            && delivery["pair"]["archive"]["length"] == archive.bytes
            && get::<String>(c, "destination")?
                == Some(sha(serde_json::to_vec(&rows[0].destination)?)),
        "wrong private cohort landing"
    );
    // The independent 260->261 edge must also match the actual private
    // terminal, including any skipped suffix. Never infer this from size.
    let terminal = sha(serde_json::to_vec(&(
        report.local.terminal_slot,
        &report.local.terminal_blockhash,
    ))?);
    ensure!(
        boundaries[1]["edge"] == terminal,
        "private E{t} terminal disagrees with E{}",
        t + 1
    );
    held::idle_dependents(db, epoch)?;
    held::idle(db, &db.epoch(t + 1)?)?;
    if report.comparison == Comparison::Different {
        // Both links already bind the exact successor pair and parent. Its
        // delivery envelope can compact without invalidating a removal intent.
        let review = json!({"schema":"generation-supervisor-obsolete-private-tail-v1",
            "campaign":db.config.id,"node":db.config.node,"epoch":n,"attempt":epoch.attempt,
            "output":output,"producer":archive,"private_member":report.local,
            "canonical_bytes":report.canonical_bytes,"canonical_sha256":report.canonical_sha256,
            "canonical_updates":report.canonical_updates,"boundaries":boundaries,
            "landing_sha256":sha(delivery.to_string()),"tail_delivery_sha256":sha(tail.to_string()),
            "obsolete_private_member_only":true,"remote_mutations":false});
        report.obsolete_review_sha256 = Some(sha(review.to_string()));
        report.obsolete_review = Some(review);
    }
    report.checked = Some(Checked {
        inventory_at,
        local: report.local.clone(),
        peers: [rows[1].pair.clone(), rows[2].pair.clone()],
        boundaries,
        historical_peers_sha256: report.historical_peers_sha256,
        obsolete: report.obsolete_review_sha256.clone(),
    });
    Ok(report)
}

pub(super) fn resolve(
    db: &State,
    epoch: &Epoch,
    archive: &replay::Archive,
    resuming: bool,
    approved: Option<&str>,
) -> Result<Checked> {
    assess(db, epoch, archive, resuming)?.decision(approved)
}

pub fn explain_private_tail(db: &State, n: u64) -> Result<Value> {
    let c = &db.conn;
    let tx = c.unchecked_transaction()?;
    let e = db.epoch(n)?;
    let id = *e.artifacts.get(2).context("no registered cohort output")?;
    let raw: String = tx.query_row("SELECT proof FROM landings WHERE epoch=?", [n], |r| {
        r.get(0)
    })?;
    eligible(c, n, id, &sha(raw))?;
    let archive = get(c, &format!("archive:{n}"))?.context("missing committed batch")?;
    let resuming = tx.query_row(
        "SELECT json_extract(data,'$.phase') IN ('Removed','Removing')
         FROM storage_artifacts WHERE id=?",
        [id.to_string()],
        |r| r.get(0),
    )?;
    let report = assess(db, &e, &archive, resuming)?;
    Ok(
        json!({"epoch":n,"read_only":true,"publication_authorized":false,
        "local_removal_authorized":false,"assessment":report}),
    )
}

#[cfg(test)]
mod tests;
