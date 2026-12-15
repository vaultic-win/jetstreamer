//! One controller owns the journal and the device lock. Transport workers
//! share a single bounded batch across all of its outbound sets.
use super::*;

struct Spill<'a> {
    artifact: &'a mut Artifact,
    contents: Contents,
    objects: Vec<Object>,
    dir: Option<File>,
    cursor: usize,
    queued: bool,
}

struct Part {
    lane: usize,
    ordinal: usize,
    // A readback always has a previously journaled ETag.
    verify: Option<String>,
}

enum Response {
    Verified,
    Found(String),
    Create(Vec<u8>),
}

impl Store<'_> {
    fn open_spill<'a>(&self, a: &'a mut Artifact, b: &dyn ScratchBackend) -> Result<Spill<'a>> {
        let (contents, objects) = self.open_transfer(a, b)?;
        if a.phase == Reserved {
            self.save_with(
                a,
                Uploading,
                "reserved immutable objects",
                &contents.set.to_string(),
                |tx| Self::record_objects(tx, &objects),
            )?;
        }
        let dir = if a.phase == Uploading {
            self.verify_dir(a)?;
            self.check_unused(a)?;
            let (parent, name) = self.location(a)?;
            Some(local::open_dir(&parent, &name)?)
        } else {
            ensure!(
                matches!(a.phase, Verifying | Parked | Evicting),
                "invalid spill"
            );
            None
        };
        Ok(Spill {
            artifact: a,
            contents,
            objects,
            dir,
            cursor: 0,
            queued: false,
        })
    }

    fn begin_verification(&self, spill: &mut Spill<'_>) -> Result<()> {
        self.save(
            spill.artifact,
            Verifying,
            "verify all remote bytes",
            &spill.contents.set.to_string(),
        )?;
        spill.dir = None;
        spill.cursor = 0;
        Ok(())
    }

    // Queue at most one part per turn. The manifest never shares a wave with
    // its own data. A wave for another epoch may be in a different phase.
    fn next_part(&self, lane: usize, spill: &mut Spill<'_>) -> Result<Option<Part>> {
        while let Some(o) = spill.objects.get(spill.cursor) {
            if spill.artifact.phase == Uploading && o.manifest && spill.queued {
                return Ok(None);
            }
            let row = self.lookup(o)?;
            ensure!(
                !row.cleared && row.intent.is_none(),
                "scratch object retired"
            );
            spill.cursor += 1;
            let verify = if spill.artifact.phase == Uploading {
                if row.etag.is_some() && !o.manifest {
                    continue;
                }
                // A crash between acknowledging the index and the phase
                // transition still needs a bounded, ETag-bound read.
                row.etag
            } else {
                if self.parts_left.get().is_some() && row.verified == Some(self.generation) {
                    continue;
                }
                Some(row.etag.context("missing scratch upload")?)
            };
            if self.parts_left.get() == Some(0) {
                spill.cursor -= 1;
                return Ok(None);
            }
            self.take_part()?;
            spill.queued = true;
            return Ok(Some(Part {
                lane,
                ordinal: o.ordinal,
                verify,
            }));
        }
        Ok(None)
    }

    fn send_parts(
        &self,
        spills: &mut [Spill<'_>],
        b: &dyn ScratchBackend,
        batch: &[Part],
    ) -> Result<()> {
        let prepared = parallel::transfer(b, batch.iter().collect::<Vec<_>>(), |backend, part| {
            let spill = &spills[part.lane];
            let o = &spill.objects[part.ordinal];
            if let Some(tag) = &part.verify {
                Self::read_back(backend, o, tag)?;
                return Ok((part, Response::Verified));
            }
            let body = if o.manifest {
                let bytes = spill
                    .artifact
                    .set
                    .as_ref()
                    .context("missing upload reservation")?
                    .manifest
                    .as_bytes();
                o.verify(bytes)?;
                bytes.to_owned()
            } else {
                archive::read(
                    spill.dir.as_ref().context("missing spill directory")?,
                    &spill.contents.source,
                    o,
                )?
            };
            let response = if let Some(d) = backend.fetch(o)? {
                o.verify(&d.body)?;
                Response::Found(d.etag)
            } else {
                Response::Create(body)
            };
            Ok((part, response))
        });
        // A failed preflight blocks creates on that set, while unrelated
        // lanes can still use their slots and record successful responses.
        let failed: BTreeSet<_> = batch
            .iter()
            .zip(&prepared)
            .filter_map(|(p, result)| result.is_err().then_some(p.lane))
            .collect();
        let mut writes = vec![];
        let mut checked = BTreeSet::new();
        let mut error = None;
        for result in prepared {
            let (part, action) = match result {
                Ok(pair) => pair,
                Err(e) => {
                    error.get_or_insert(e);
                    continue;
                }
            };
            let spill = &spills[part.lane];
            let o = &spill.objects[part.ordinal];
            match action {
                Response::Found(tag) => self.acknowledge(o, tag)?,
                Response::Create(body) => {
                    if failed.contains(&part.lane) {
                        continue;
                    }
                    if checked.insert(part.lane) {
                        self.scratch_mutation_fence(spill.artifact)?;
                    }
                    writes.push((o, body));
                }
                Response::Verified => {
                    ensure!(self.db.execute(
                        "UPDATE storage_objects SET verified=?,verified_at=unixepoch() WHERE set_id=? AND ordinal=? AND binding=?",
                        params![self.generation, o.set.to_string(), o.ordinal, o.key()])? == 1, "scratch binding conflict");
                }
            }
        }
        // Other lanes' metadata checks can be slow. Recheck each lease
        // immediately before issuing this wave of conditional writes.
        if !checked.is_empty() && spills.len() > 1 {
            ensure!(!lanes::paused(self.db)?, "storage paused");
        }
        for lane in checked {
            let a = &*spills[lane].artifact;
            self.lane_fence(a)?;
            a.set
                .as_ref()
                .context("missing upload reservation")?
                .reservation
                .verify(&self.root, 0)?;
        }
        let written = parallel::transfer(b, writes, |backend, (o, body)| {
            Ok((o, backend.put_if_absent(o, &body)?))
        });
        // Every successful sibling keeps its receipt, including when another
        // epoch lost its PUT reply. A retry fetches the same immutable key.
        for response in written {
            match response {
                Ok((o, tag)) => self.acknowledge(o, tag)?,
                Err(e) => {
                    error.get_or_insert(e);
                }
            }
        }
        for (lane, spill) in spills.iter_mut().enumerate() {
            if spill.artifact.phase == Uploading
                && spill.cursor == spill.objects.len()
                && !failed.contains(&lane)
                && self
                    .lookup(spill.objects.last().context("missing manifest")?)?
                    .etag
                    .is_some()
            {
                self.begin_verification(spill)?;
            }
            spill.queued = false;
        }
        error.map_or(Ok(()), Err)
    }

    pub(in crate::storage) fn resume_spills(
        &self,
        active: &mut [Artifact],
        b: &dyn ScratchBackend,
    ) -> Result<()> {
        ensure!(
            !active.is_empty() && active.len() <= archive::BATCH,
            "invalid spill group"
        );
        let initial_parts = self.parts_left.get();
        let mut spills = active
            .iter_mut()
            .map(|a| self.open_spill(a, b))
            .collect::<Result<Vec<_>>>()?;
        loop {
            let mut batch = Vec::new();
            let limit = self
                .parts_left
                .get()
                .unwrap_or(archive::BATCH)
                .min(archive::BATCH);
            'rounds: loop {
                let before = batch.len();
                for (i, spill) in spills.iter_mut().enumerate() {
                    if let Some(part) = self.next_part(i, spill)? {
                        batch.push(part);
                        if batch.len() == limit {
                            break 'rounds;
                        }
                    }
                }
                if batch.len() == before {
                    break;
                }
            }
            // A short set can finish while a large sibling is still active.
            // Recheck pressure after each eviction. Any queued work belonging
            // to another set is still unissued and can wait for that check.
            let Some(spill) = spills
                .iter_mut()
                .find(|s| !s.queued && s.cursor == s.objects.len())
            else {
                if batch.is_empty() {
                    return Err(BatchComplete.into());
                }
                self.send_parts(&mut spills, b, &batch)?;
                continue;
            };
            let a = &mut *spill.artifact;
            if a.phase == Verifying {
                // Keep the transfer reservation through the post-readback
                // pressure check. Parked is a retirement intent, not a batch
                // boundary. Start the rehash and census on a fresh budget
                // only when this generation can skip every verified part.
                if self.repair_batch.is_some() && self.parts_left.get() != initial_parts {
                    return Err(BatchComplete.into());
                }
                a.set
                    .as_ref()
                    .context("missing reservation")?
                    .reservation
                    .verify(&self.root, 0)?;
                self.check_tree(a)?;
                self.lane_fence(a)?;
                self.save(
                    a,
                    Parked,
                    "verified custody",
                    &spill.objects.last().context("missing manifest")?.digest,
                )?;
            }
            self.retire(a, true)?;
            if spills.len() > 1 {
                return Err(BatchComplete.into());
            }
            return Ok(());
        }
    }
}
