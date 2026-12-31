//! Bound logical manifest reads on the dedicated maintenance thread. The
//! controller is outside the guardian's system scope. This does not replace
//! kernel limits on the controller or account for filesystem read-ahead.
use super::{Maintenance, now};
use crate::executor::SystemLimits;
use anyhow::{Context, Result, ensure};
use std::{
    cell::{Cell, OnceCell},
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    thread::{self, JoinHandle},
    time::{Duration, Instant},
};

pub(crate) mod peer;

const CHUNK: usize = 1024 * 1024;
const POLL: Duration = Duration::from_millis(100);

struct Budget {
    rate: u64,
    next: Cell<Instant>,
    expiry: i64,
    window: peer::Window,
    cancelled: Arc<AtomicBool>,
}

// Each batch runs on a fresh thread. All stores, files and retries on that
// thread share one budget. The polling thread must never sleep for a scan.
thread_local! {
    static SCAN: OnceCell<Budget> = const { OnceCell::new() };
}

impl Budget {
    fn check(&self) -> Result<()> {
        ensure!(
            !self.cancelled.load(Ordering::Acquire) && now() < self.expiry,
            "maintenance scan interrupted or release expired"
        );
        Ok(())
    }

    fn reserve(&self, at: Instant, bytes: usize) -> Instant {
        // Never accumulate credit while idle or stalled in a read.
        let start = at.max(self.next.get());
        let ns = (bytes as u64 * 1_000_000_000).div_ceil(self.rate);
        self.next.set(start + Duration::from_nanos(ns));
        start
    }

    fn wait(&self, bytes: usize) -> Result<()> {
        let start = self.reserve(Instant::now(), bytes);
        loop {
            self.check()?;
            let delay = start.saturating_duration_since(Instant::now());
            if delay.is_zero() {
                return Ok(());
            }
            thread::sleep(delay.min(POLL));
        }
    }
}

pub(super) fn check() -> Result<()> {
    SCAN.with(|cell| cell.get().map_or(Ok(()), Budget::check))
}

pub(crate) fn read(file: &mut impl std::io::Read, buf: &mut [u8]) -> Result<()> {
    SCAN.with(|cell| {
        if let Some(budget) = cell.get() {
            for chunk in buf.chunks_mut(CHUNK) {
                budget.wait(chunk.len())?;
                file.read_exact(chunk)?;
            }
            budget.check()?;
        } else {
            file.read_exact(buf)?;
        }
        Ok(())
    })
}

pub(crate) struct Batch {
    window: peer::Window,
    cancelled: Arc<AtomicBool>,
    paced: bool,
    thread: Option<JoinHandle<Result<Maintenance>>>,
}

impl Batch {
    pub(crate) fn spawn(
        scope: Option<&SystemLimits>,
        expiry: i64,
        task: impl FnOnce() -> Result<Maintenance> + Send + 'static,
    ) -> Self {
        let cancelled = Arc::new(AtomicBool::new(false));
        let rate = scope.map(|s| s.devices.iter().map(|d| d.read_bps).min().unwrap_or(0));
        let window = peer::Window::default();
        let reader = window.clone();
        let flag = cancelled.clone();
        let thread = thread::spawn(move || {
            if let Some(rate) = rate {
                let budget = Budget {
                    rate: std::num::NonZeroU64::new(rate)
                        .context("missing read limit")?
                        .get(),
                    next: Cell::new(Instant::now()),
                    expiry,
                    window: reader,
                    cancelled: flag,
                };
                budget.check()?;
                ensure!(SCAN.with(|s| s.set(budget).is_ok()), "reused scan thread");
            }
            let result = task()?;
            // Pay for the last read even when this batch was a single
            // small file. The next batch starts with a fresh clock.
            SCAN.with(|cell| cell.get().map_or(Ok(()), |b| b.wait(0)))?;
            Ok(result)
        });
        Self {
            window,
            cancelled,
            paced: scope.is_some(),
            thread: Some(thread),
        }
    }

    pub(crate) fn cancel_scans(&self) {
        self.cancelled.store(true, Ordering::Release);
    }

    pub(crate) fn is_finished(&self) -> bool {
        self.thread.as_ref().unwrap().is_finished()
    }

    pub(crate) fn join(mut self) -> thread::Result<Result<Maintenance>> {
        self.thread.take().unwrap().join()
    }

    pub(crate) fn finish(self, stop: &AtomicBool) -> thread::Result<Result<Maintenance>> {
        while self.paced && !self.is_finished() {
            if stop.load(Ordering::Acquire) {
                self.cancel_scans();
                break;
            }
            thread::sleep(POLL);
        }
        self.join()
    }
}

impl Drop for Batch {
    fn drop(&mut self) {
        // An early controller error must not detach a long paced read and
        // let it keep working after the controller lock is released.
        if self.paced
            && let Some(worker) = self.thread.take()
        {
            self.cancel_scans();
            let _ = worker.join();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        executor::DeviceLimit,
        storage::{local, sha},
    };
    use std::{fs, os::unix::fs::PermissionsExt, sync::mpsc};

    pub(super) fn scope(rate: u64) -> SystemLimits {
        SystemLimits {
            devices: [u64::MAX - 1, rate]
                .map(|read_bps| DeviceLimit {
                    read_bps,
                    ..Default::default()
                })
                .into(),
            ..Default::default()
        }
    }

    #[test]
    fn reads_share_a_deadline_without_banking_idle_time() {
        let t = Instant::now();
        let b = Budget {
            rate: 16 << 20,
            next: Cell::new(t),
            expiry: i64::MAX,
            window: peer::Window::default(),
            cancelled: Arc::new(AtomicBool::new(false)),
        };
        assert_eq!(b.reserve(t, CHUNK), t);
        assert_eq!(b.reserve(t, CHUNK), t + Duration::from_micros(62500));
        assert_eq!(b.reserve(t, 1), t + Duration::from_millis(125));
        let later = t + Duration::from_secs(60);
        assert_eq!(b.reserve(later, CHUNK), later);
        assert_eq!(b.reserve(later, 1), later + Duration::from_micros(62500));
    }

    #[test]
    fn cancellation_stops_the_next_chunk_and_leaves_other_threads_alone() -> Result<()> {
        let (tx, rx) = mpsc::channel();
        let batch = Batch::spawn(Some(&scope(1)), i64::MAX, move || {
            let mut data = &[1, 2][..];
            read(&mut data, &mut [0])?;
            tx.send(())?;
            let failure = read(&mut data, &mut [0]);
            assert_eq!(data, &[2]);
            assert!(failure.is_err());
            assert!(check().is_err());
            Ok(Maintenance::Idle)
        });
        rx.recv_timeout(Duration::from_secs(3))?;
        batch.cancel_scans();
        check()?;
        assert!(batch.join().unwrap().is_err());
        Ok(())
    }

    #[test]
    fn returning_early_cancels_and_joins_the_maintenance_thread() -> Result<()> {
        let (started, start) = mpsc::channel();
        let (done, end) = mpsc::channel();
        let batch = Batch::spawn(Some(&scope(1)), i64::MAX, move || {
            started.send(())?;
            while check().is_ok() {
                thread::sleep(Duration::from_millis(1));
            }
            done.send(())?;
            Ok(Maintenance::Idle)
        });
        start.recv_timeout(Duration::from_secs(3))?;
        drop(batch);
        end.try_recv()?;
        Ok(())
    }

    #[test]
    fn shutdown_interrupts_the_final_wait_in_once_mode() -> Result<()> {
        let stop = Arc::new(AtomicBool::new(false));
        let signal = stop.clone();
        let batch = Batch::spawn(Some(&scope(1)), i64::MAX, move || {
            read(&mut &[1; 5][..], &mut [0; 5])?;
            thread::sleep(POLL);
            signal.store(true, Ordering::Release);
            Ok(Maintenance::Idle)
        });
        assert!(batch.finish(&stop).unwrap().is_err());
        Ok(())
    }

    #[test]
    fn consecutive_small_batches_are_charged_for_every_byte() -> Result<()> {
        let start = Instant::now();
        for _ in 0..2 {
            Batch::spawn(Some(&scope(100)), i64::MAX, || {
                read(&mut &[1; 5][..], &mut [0; 5])?;
                Ok(Maintenance::Idle)
            })
            .join()
            .unwrap()?;
        }
        assert!(start.elapsed() >= Duration::from_millis(100));
        Ok(())
    }

    #[test]
    fn expired_or_invalid_read_limits_refuse_work() {
        for (rate, expiry) in [(1, now()), (0, i64::MAX)] {
            let batch = Batch::spawn(Some(&scope(rate)), expiry, || {
                panic!("ran without authority")
            });
            assert!(batch.join().unwrap().is_err());
        }
        let normal = Batch::spawn(None, 0, || Ok(Maintenance::Idle));
        assert_eq!(normal.join().unwrap().unwrap(), Maintenance::Idle);
    }

    #[test]
    fn bounded_reads_preserve_all_manifest_proofs() -> Result<()> {
        let root = tempfile::tempdir()?;
        let dir = root.path().join("archive");
        fs::create_dir(&dir)?;
        fs::set_permissions(&dir, fs::Permissions::from_mode(0o700))?;
        for len in [0, 1, CHUNK + 7, local::PART, local::PART + 3] {
            let bytes = vec![7; len];
            fs::write(dir.join("item"), &bytes)?;
            let parent = fs::File::open(root.path())?;
            let expected = local::snapshot(&parent, "archive")?;
            assert_eq!(expected.0[1].hash, sha(&bytes));
            assert_eq!(
                expected.0[1].parts,
                bytes.chunks(local::PART).map(sha).collect::<Vec<_>>()
            );
            let batch = Batch::spawn(Some(&scope(1 << 30)), i64::MAX, move || {
                assert_eq!(local::snapshot(&parent, "archive")?, expected);
                Ok(Maintenance::Idle)
            });
            batch.join().unwrap()?;
        }
        Ok(())
    }
}
