//! Admission and renewal for a single outbound batch. All staging is real
//! overlap. Parallel requests share the configured bandwidth and part cap.
use super::*;

pub(super) struct Spills {
    pub(super) ids: Vec<Uuid>,
    epochs: BTreeSet<u64>,
    seconds: u64,
    deadline: u64,
    overlap: u64,
}

impl Spills {
    /// Manual transfers, installs, cleanup and retirement retain their original
    /// ordering. Only independent, controller-owned outgoing sets can mix.
    pub(super) fn from_pending(
        store: &Store<'_>,
        db: &State,
        scope: &ScratchScope,
        rows: &[StorageSummary],
        plan: &Plan,
        limits: &Limits,
        restores: &[Restore],
    ) -> Result<Option<Self>> {
        let mut group = Self {
            ids: vec![],
            epochs: BTreeSet::new(),
            seconds: 0,
            deadline: u64::MAX,
            overlap: 0,
        };
        for row in rows.iter().filter(|r| r.phase.transfer_pending()) {
            if manual_install(store, row)? {
                continue;
            }
            if !matches!(row.phase, Reserved | Uploading | Verifying)
                || !group.epochs.insert(row.epoch)
                || group.ids.len() == archive::BATCH
            {
                return Ok(None);
            }
            let a = store.load(row.id)?;
            let set = a.set.as_ref().context("missing pending spill")?;
            if !set.automatic(&a, scope)? {
                return Ok(None);
            }
            let secs = scratch_seconds(a.manifest.logical(), row.scratch_objects, limits);
            let next = next_use(store, db, &a, plan, limits, &db.epoch(row.epoch)?)?.unwrap_or(0);
            group.book(
                row.id,
                secs,
                next.saturating_sub(secs),
                set.reservation().staging,
            )?;
        }
        let t = now();
        for r in restores {
            let remaining = r.deadline().saturating_sub(t);
            // A non-fitting, overdue restore may itself require a spill.
            if remaining > 0 || !group.ids.is_empty() {
                group.deadline = group.deadline.min(remaining.max(0) as u64);
            }
        }
        Ok(Some(group))
    }

    pub(super) fn full(&self) -> bool {
        self.ids.len() >= archive::BATCH || self.seconds >= self.deadline
    }

    fn book(&mut self, id: Uuid, seconds: u64, deadline: u64, staging: u64) -> Result<()> {
        self.ids.push(id);
        self.seconds = self.seconds.saturating_add(seconds);
        self.deadline = self.deadline.min(deadline);
        self.overlap = self
            .overlap
            .checked_add(staging)
            .context("spill staging overflow")?;
        Ok(())
    }

    pub(super) fn plan(
        &mut self,
        store: &Store<'_>,
        rows: &[StorageSummary],
        d: &DiskPressure,
        offers: &[ColdSet],
    ) -> Result<PressurePlan> {
        ensure!(
            d.restore_overlap == self.overlap,
            "unaccounted transfer staging"
        );
        let (cleanup, mut offers) = store.pressure_candidates(offers)?;
        let target = plan_pressure(d, false, &[]);
        let mut planned: u128 = rows
            .iter()
            .filter(|r| self.ids.contains(&r.id))
            .map(|r| u128::from(r.bytes))
            .sum();
        let mut booked = d.clone();
        let mut first = None;
        loop {
            // Price every set against the entire shared link. Never count
            // anticipated free space or multiply throughput by worker count.
            offers.retain(|c| {
                !self.full()
                    && (!target.freeze || planned < u128::from(target.target_relief))
                    && rows
                        .iter()
                        .any(|r| r.id == c.id && !self.epochs.contains(&r.epoch))
                    && self.seconds.saturating_add(c.upload_and_verify_secs)
                        < self
                            .deadline
                            .min(c.next_use_in_secs.saturating_sub(c.restore_secs))
            });
            let decision = plan_pressure(&booked, cleanup, &offers);
            let choice = decision.next.clone();
            let original = first.get_or_insert(decision);
            let PressureAction::ReserveSpill(id) = choice else {
                break;
            };
            let candidate = offers
                .iter()
                .find(|c| c.id == id)
                .context("missing spill offer")?;
            let epoch = rows
                .iter()
                .find(|r| r.id == id)
                .context("missing spill epoch")?
                .epoch;
            self.epochs.insert(epoch);
            self.book(
                id,
                candidate.upload_and_verify_secs,
                candidate
                    .next_use_in_secs
                    .saturating_sub(candidate.restore_secs),
                candidate.staging,
            )?;
            booked.restore_overlap = self.overlap;
            // Use planned relief only to stop adding sets. It must never
            // raise available space or let staging displace a fitting wave.
            planned += u128::from(candidate.measured_relief);
            if self.full() || (!original.freeze && plan_pressure(&booked, false, &[]).freeze) {
                break;
            }
        }
        first.context("missing pressure decision")
    }

    pub(super) fn run(
        &self,
        store: &Store<'_>,
        db: &State,
        limits: &Limits,
        d: &DiskPressure,
        plan: &Plan,
        b: &dyn ScratchBackend,
    ) -> Result<()> {
        // Admission stays frozen until the post-batch check. Make the whole
        // charge visible before creating any intent or issuing a request.
        ensure!(
            !self.ids.is_empty() && !lanes::paused(&db.conn)?,
            "no active spills"
        );
        db.transaction(|c| state::put(c, OVERLAP, &self.overlap))?;
        let mut work = Vec::new();
        for &id in &self.ids {
            ensure!(!lanes::paused(&db.conn)?, "storage paused");
            let mut a = store.load(id)?;
            let pending = matches!(a.phase, Reserved | Uploading | Verifying);
            let staging = if pending {
                a.set
                    .as_ref()
                    .context("missing transfer reservation")?
                    .reservation()
                    .staging
            } else {
                limits.staging
            };
            let mut budget = d.clone();
            budget.restore_overlap = 0;
            budget.committed_growth = d
                .committed_growth
                .max(d.forecast_growth)
                .checked_add(
                    self.overlap
                        .checked_sub(staging)
                        .context("unbooked spill")?,
                )
                .context("sibling staging overflow")?;
            if pending {
                let set = a.set.as_ref().context("missing transfer reservation")?;
                let old = set.reservation();
                if old.expires_at <= now().saturating_add(60)
                    || old.floor != d.floor
                    || old.other_growth != budget.committed_growth
                {
                    let count = object_count(&db.conn, set.id()?)?;
                    let seconds = scratch_seconds(a.manifest.logical(), Some(count), limits);
                    let r = reservation(db, &a, plan, &budget, staging, seconds)?;
                    store.renew(&mut a, r)?;
                }
            } else {
                let offer =
                    offer(store, db, &a, plan, limits)?.context("spill no longer eligible")?;
                ensure!(offer.fits(&budget), "spill staging no longer fits");
                let r = reservation(db, &a, plan, &budget, staging, offer.upload_and_verify_secs)?;
                let cursor = a
                    .proofs
                    .get(&Gate::RestartQualified)
                    .context("missing restart cursor")?
                    .clone();
                a = store.reserve_controller_spill(id, cursor, r, b)?;
            }
            work.push(a);
        }
        // Rotate the extra slot when the number of sets does not divide the
        // request cap evenly, including across process restarts.
        work.sort_by_key(|a| a.epoch);
        let cursor = state::get::<u64>(&db.conn, "scratch_batch_cursor")?.unwrap_or(0);
        let start = work.partition_point(|a| a.epoch <= cursor);
        work.rotate_left(start);
        db.transaction(|c| state::put(c, "scratch_batch_cursor", &work[0].epoch))?;
        store.resume_spills(&mut work, b)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::storage::tests::{Backend, maintenance_plan};
    use std::{
        fs,
        sync::{Condvar, Mutex},
        time::Duration,
    };

    // A serialized implementation fails the bounded wait instead of hanging.
    struct Concurrent {
        scope: ScratchScope,
        objects: Mutex<BTreeMap<String, Vec<u8>>>,
        began: Mutex<BTreeSet<u64>>,
        changed: Condvar,
        lost_reply: Mutex<bool>,
    }

    impl ScratchBackend for Concurrent {
        fn parallel(&self) -> Option<&(dyn ScratchBackend + Sync)> {
            Some(self)
        }
        fn scope(&self) -> &ScratchScope {
            &self.scope
        }
        fn epoch_keys(&self) -> bool {
            true
        }
        fn authenticate_owner(&self) -> Result<()> {
            self.scope.validate()
        }
        fn cleanup_authority(&self) -> Result<String> {
            unreachable!()
        }
        fn remove_restored(&self, _: Removal<'_>) -> Result<()> {
            unreachable!()
        }

        fn fetch(&self, o: &Object) -> Result<Option<Download>> {
            Ok(self
                .objects
                .lock()
                .unwrap()
                .get(&o.key())
                .map(|data| Download {
                    body: data.clone(),
                    etag: format!("\"{}\"", sha(data)),
                }))
        }

        fn put_if_absent(&self, o: &Object, data: &[u8]) -> Result<String> {
            let ObjectSpace::Epoch(epoch) = o.space else {
                bail!("wrong key space")
            };
            o.verify(data)?;
            if !o.manifest {
                let mut started = self.began.lock().unwrap();
                started.insert(epoch);
                self.changed.notify_all();
                let (started, _) = self
                    .changed
                    .wait_timeout_while(started, Duration::from_secs(5), |s| {
                        s.len() < archive::BATCH
                    })
                    .unwrap();
                ensure!(started.len() == archive::BATCH, "epochs did not overlap");
            }
            let mut objects = self.objects.lock().unwrap();
            if o.manifest {
                ensure!(
                    objects
                        .keys()
                        .any(|k| k.contains(&format!("{}/blob-", o.set))),
                    "index before data"
                );
            }
            ensure!(
                objects.insert(o.key(), data.to_vec()).is_none(),
                "repeated PUT"
            );
            if !o.manifest && std::mem::take(&mut *self.lost_reply.lock().unwrap()) {
                bail!("lost PUT");
            }
            Ok(format!("\"{}\"", sha(data)))
        }
    }

    fn fixture(count: u64) -> Result<(tempfile::TempDir, State, Plan)> {
        let tmp = tempfile::tempdir()?;
        let cfg = state::Campaign::new(
            "test-node".into(),
            301,
            300 + count,
            tmp.path().join("data"),
        )?;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        state::put(&db.conn, "pause", &false)?;
        let mut p = maintenance_plan();
        p.epochs[0].start = p.at + 86_400;
        let s = managed_store(&db)?;
        for epoch in 301..=300 + count {
            let mut f = p.epochs[0].clone();
            f.epoch = epoch;
            if epoch != 301 {
                p.epochs.push(f);
            }
            let id = s.allocate(epoch, Kind::Snapshot, &format!("e{epoch}-a1"))?;
            fs::write(s.begin(id)?.join("snapshot"), epoch.to_string())?;
            s.close(id)?;
            for gate in [
                Gate::Drained,
                Gate::NoStagedUsers,
                Gate::SafeForScratch,
                Gate::RestartQualified,
            ] {
                s.prove(id, gate, &sha(b"qualified"))?;
            }
            let mut e = db.epoch(epoch)?;
            e.attempt = 1;
            e.phase = state::Phase::Warmup;
            e.artifacts.push(id);
            db.save(&mut e, "cold")?;
        }
        drop(s);
        Ok((tmp, db, p))
    }

    fn plan(
        db: &State,
        store: &Store<'_>,
        forecast: &Plan,
        d: &DiskPressure,
        scope: &ScratchScope,
        limits: &Limits,
    ) -> Result<Spills> {
        let rows = explain(&db.conn, &db.config.node)?;
        let mut offers = vec![];
        for r in &rows {
            if let Some(c) = offer(store, db, &store.load(r.id)?, forecast, limits)? {
                offers.push(c);
            }
        }
        let mut group =
            Spills::from_pending(store, db, scope, &rows, forecast, limits, &[])?.unwrap();
        group.plan(store, &rows, d, &offers)?;
        Ok(group)
    }

    #[test]
    fn shared_batch_overlaps_four_epochs_and_recovers_lost_reply() -> Result<()> {
        let (_tmp, db, p) = fixture(4)?;
        let b = Concurrent {
            scope: Backend::new().scope().clone(),
            objects: Mutex::default(),
            began: Mutex::default(),
            changed: Condvar::new(),
            lost_reply: Mutex::new(true),
        };
        let l = Limits {
            staging: 4096,
            ..Default::default()
        };
        let mut d = DiskPressure {
            available: 1024 * 1024,
            committed_growth: 9,
            ..Default::default()
        };
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        let group = plan(&db, &s, &p, &d, b.scope(), &l)?;
        assert_eq!(group.ids.len(), 4);
        s.parts_left.set(Some(archive::BATCH));
        let err = group.run(&s, &db, &l, &d, &p, &b).unwrap_err();
        assert_eq!(err.to_string(), "lost PUT");
        assert_eq!(b.objects.lock().unwrap().len(), 4);
        assert_eq!(s.parts_left.get(), Some(0));
        assert_eq!(
            db.conn
                .query_row("SELECT count(etag) FROM storage_objects", [], |r| r
                    .get::<_, usize>(0))?,
            3
        );
        for &id in &group.ids {
            let a = s.load(id)?;
            assert_eq!(a.phase, Uploading);
            assert_eq!(a.set.unwrap().reservation().other_growth, 9 + 3 * 4096);
        }
        drop(s);
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        d.restore_overlap = transfer_overlap(&s, &s.sweep()?)?;
        assert_eq!(d.restore_overlap, 4 * 4096);
        let group = plan(&db, &s, &p, &d, b.scope(), &l)?;
        state::put(&db.conn, "pause", &true)?;
        assert!(group.run(&s, &db, &l, &d, &p, &b).is_err());
        assert_eq!(b.objects.lock().unwrap().len(), 4);
        state::put(&db.conn, "pause", &false)?;
        let mut previous = 0;
        for _ in 0..12 {
            let rows = s.sweep()?;
            d.restore_overlap = transfer_overlap(&s, &rows)?;
            let finished = rows.iter().filter(|r| r.phase == RemoteOnly).count();
            assert!(
                finished <= previous + 1,
                "must remeasure after each eviction"
            );
            previous = finished;
            if finished == 4 {
                break;
            }
            let group = plan(&db, &s, &p, &d, b.scope(), &l)?;
            s.parts_left.set(Some(archive::BATCH));
            if let Err(e) = group.run(&s, &db, &l, &d, &p, &b) {
                assert!(e.is::<scratch::BatchComplete>(), "{e:?}");
            }
        }
        assert_eq!(previous, 4);
        assert_eq!(b.objects.lock().unwrap().len(), 8);
        assert_eq!(d.restore_overlap, 0);
        Ok(())
    }

    #[test]
    fn group_reserves_sum_and_protects_pending_deadlines() -> Result<()> {
        let (_tmp, db, p) = fixture(5)?;
        let s = managed_store(&db)?;
        let b = Backend::new();
        let l = Limits {
            staging: 4096,
            ..Default::default()
        };
        let mut d = DiskPressure {
            floor: 20,
            committed_growth: 11,
            candidate_peak: 77,
            available: 20 + 11 + 77 + 2 * 4096,
            ..Default::default()
        };
        for (available, expected) in [(d.available, 2), (d.available - 1, 1), (u64::MAX, 4)] {
            d.available = available;
            let group = plan(&db, &s, &p, &d, b.scope(), &l)?;
            assert_eq!(group.ids.len(), expected);
            assert_eq!(group.overlap, expected as u64 * l.staging);
        }
        // Pressure can require more than one set. The planner may book
        // both if staging fits, but neither one's space is credited yet.
        d.available = d.floor + d.committed_growth + 2 * l.staging;
        d.candidate_peak = d.available + (1 << 24);
        let pressure = plan(&db, &s, &p, &d, b.scope(), &l)?;
        assert_eq!(pressure.ids.len(), 2);
        d.candidate_peak = 0;
        let rows = s.sweep()?;
        let mut group = Spills::from_pending(&s, &db, b.scope(), &rows, &p, &l, &[])?.unwrap();
        let offers: Vec<_> = rows
            .iter()
            .map(|r| ColdSet {
                id: r.id,
                staging: 4096,
                measured_relief: r.bytes,
                upload_and_verify_secs: 30,
                restore_secs: 10,
                next_use_in_secs: 70,
            })
            .collect();
        group.plan(&s, &rows, &d, &offers)?;
        assert_eq!(
            group.ids.len(),
            1,
            "two uploads would consume the return window"
        );
        Ok(())
    }

    #[test]
    fn busy_sets_share_turns_and_yield_together_to_a_fitting_warmup() -> Result<()> {
        let (_tmp, db, p) = fixture(4)?;
        let b = Backend::new();
        let limits = Limits {
            staging: 4096,
            ..Default::default()
        };
        let mut d = DiskPressure {
            available: 1 << 20,
            committed_growth: 11,
            ..Default::default()
        };
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        let id = db.epoch(304)?.artifacts[0];
        s.park_for_controller(id, sha(b"qualified"), crate::storage::tests::reserve(), &b)?;
        drop(s);
        for turns in 1..=3 {
            let mut s = managed_store(&db)?;
            s.probe = Some(|_| Ok(()));
            d.restore_overlap = transfer_overlap(&s, &s.sweep()?)?;
            let group = plan(&db, &s, &p, &d, b.scope(), &limits)?;
            assert_eq!(group.ids.len(), 3);
            s.parts_left.set(Some(1));
            let result = group.run(&s, &db, &limits, &d, &p, &b);
            assert!(result.unwrap_err().is::<scratch::BatchComplete>());
            let put_sets: usize = db.conn.query_row(
                "SELECT count(DISTINCT set_id) FROM storage_objects WHERE etag IS NOT NULL",
                [],
                |row| row.get(0),
            )?;
            assert_eq!(put_sets, 1 + turns);
        }
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        let rows = s.sweep()?;
        let t = now();
        let due = Restore {
            id,
            start: t,
            seconds: 1,
            peak: 4099,
        };
        let request = ResumeRequest {
            id,
            ready_snapshot: true,
        };
        let choose =
            |d: &DiskPressure| interruptible_spill(&s, &rows, b.scope(), request, &[due], d, t);
        assert_eq!(d.restore_overlap, 3 * 4096);
        d.available = d.committed_growth + d.restore_overlap + due.peak - 1;
        assert_eq!(choose(&d)?, None);
        d.available += 1;
        assert_eq!(choose(&d)?, Some(id));
        s.parts_left.set(Some(0));
        let result = dispatch(
            &s,
            &db,
            &limits,
            &d,
            &p,
            true,
            Some(id),
            PressureAction::AdmitAfterFit,
            &b,
        );
        assert!(result.unwrap_err().is::<scratch::BatchComplete>());
        assert_eq!(
            s.load(id)?.set.unwrap().reservation().other_growth,
            d.committed_growth + d.restore_overlap
        );
        assert_eq!(
            transfer_overlap(&s, &s.sweep()?)?,
            d.restore_overlap + due.peak
        );
        assert!(Spills::from_pending(&s, &db, b.scope(), &s.sweep()?, &p, &limits, &[])?.is_none());
        Ok(())
    }
}
