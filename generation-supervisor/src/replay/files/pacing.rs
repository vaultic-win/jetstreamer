//! The guardian runs one order on one thread. Device limits bound physical
//! traffic, but a checksum or diagnostic copy can also hit the page cache.
mod pressure;
use crate::executor::SystemLimits;
use anyhow::{Context, Result, ensure};
use std::{
    cell::OnceCell,
    num::NonZeroU64,
    thread,
    time::{Duration, Instant},
};

thread_local! {
    static POLICY: OnceCell<(NonZeroU64, Option<u16>)> = const { OnceCell::new() };
}

pub(crate) fn limit_snapshot_reads(scope: &SystemLimits) -> Result<()> {
    let rate = scope
        .devices
        .iter()
        .map(|d| d.read_bps)
        .min()
        .and_then(NonZeroU64::new)
        .context("missing snapshot read limit")?;
    if let Some(bp) = scope.snapshot_io_pause_bp {
        ensure!(
            (1..=10_000).contains(&bp),
            "invalid snapshot I/O pause threshold"
        );
        // Probe and delivery orders share this setup. Only an actual
        // snapshot reader should require access to the host PSI counters.
    }
    ensure!(
        POLICY.with(|r| r.set((rate, scope.snapshot_io_pause_bp)).is_ok()),
        "reused guardian thread"
    );
    Ok(())
}

const CHUNK: usize = 1 << 20;
pub(super) struct Pace(Option<NonZeroU64>, Option<pressure::Gate>);

impl Pace {
    pub(super) fn for_file(snapshot: bool) -> Self {
        if snapshot && let Some((rate, threshold)) = POLICY.with(|p| p.get().copied()) {
            return Self(Some(rate), threshold.map(pressure::Gate::new));
        }
        Self(None, None)
    }

    /// A suspended read has no new bytes. The caller must keep checking the
    /// original order, lease, stall timer and disk while pressure persists.
    pub(super) fn before_read(&mut self, guard: impl FnMut() -> Result<()>) -> Result<()> {
        if let Some(gate) = self.1.as_mut() {
            gate.wait(guard, pressure::host_full_io, Instant::now, thread::sleep)?;
        }
        Ok(())
    }

    // Keep guard polls at chunk boundaries, even for unusually slow caps.
    // Below 10 bytes/s a single byte can cost up to one second.
    pub(super) fn chunk(&self) -> usize {
        self.0
            .map_or(CHUNK, |r| (r.get() / 10).clamp(1, CHUNK as u64) as usize)
    }

    // One bounded read may start immediately. Charge through the last byte
    // before reporting progress or checking a digest, even on a short tail.
    // Time spent reading and hashing counts, idle time earns no credit.
    pub(super) fn due(&self, bytes: usize) -> Option<Instant> {
        self.0.map(|r| Instant::now() + duration(bytes, r))
    }
}

fn duration(bytes: usize, rate: NonZeroU64) -> Duration {
    Duration::from_nanos((bytes as u64 * 1_000_000_000).div_ceil(rate.get()))
}

pub(super) fn settle(due: Option<Instant>) {
    if let Some(at) = due {
        let delay = at.saturating_duration_since(Instant::now());
        if !delay.is_zero() {
            thread::sleep(delay);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::DeviceLimit;

    fn limits(rates: &[u64]) -> SystemLimits {
        SystemLimits {
            cpu_quota_percent: 100,
            snapshot_io_pause_bp: None,
            devices: rates
                .iter()
                .map(|&read_bps| DeviceLimit {
                    read_bps,
                    ..Default::default()
                })
                .collect(),
        }
    }

    #[test]
    fn guardian_paces_only_snapshots_at_the_tightest_rate() -> Result<()> {
        assert_eq!(Pace::for_file(true).due(CHUNK), None);
        assert!(limit_snapshot_reads(&limits(&[])).is_err());
        assert!(limit_snapshot_reads(&limits(&[CHUNK as u64, 0])).is_err());
        limit_snapshot_reads(&limits(&[64 << 20, 16 << 20, 32 << 20]))?;
        assert!(limit_snapshot_reads(&limits(&[32 << 20])).is_err());
        let pace = Pace::for_file(true);
        assert_eq!(pace.chunk(), CHUNK);
        assert_eq!(
            duration(CHUNK, pace.0.unwrap()),
            Duration::from_micros(62500)
        );
        assert_eq!(duration(1, pace.0.unwrap()), Duration::from_nanos(60));
        assert!(Pace::for_file(false).due(CHUNK).is_none());
        assert!(
            thread::spawn(|| Pace::for_file(true).due(CHUNK))
                .join()
                .unwrap()
                .is_none()
        );
        Ok(())
    }

    #[test]
    fn pressure_gate_is_private_to_the_snapshot_reader() -> Result<()> {
        let mut invalid = limits(&[16 << 20]);
        invalid.snapshot_io_pause_bp = Some(0);
        assert!(limit_snapshot_reads(&invalid).is_err());
        assert!(Pace::for_file(true).1.is_none());
        let mut policy = limits(&[16 << 20]);
        policy.snapshot_io_pause_bp = Some(50);
        limit_snapshot_reads(&policy)?;
        assert!(Pace::for_file(true).1.is_some());
        let mut archive = Pace::for_file(false);
        assert!(archive.1.is_none());
        archive.before_read(|| unreachable!())?;
        assert!(
            thread::spawn(|| Pace::for_file(true).1.is_none())
                .join()
                .unwrap()
        );
        Ok(())
    }

    #[test]
    fn bounded_polls_and_final_partial_chunk() -> Result<()> {
        for rate in [1, 9, 10, 11, 1001, 5 << 20, 16 << 20, u64::MAX - 1] {
            let p = Pace(NonZeroU64::new(rate), None);
            assert!((1..=CHUNK).contains(&p.chunk()));
            assert!(
                duration(p.chunk(), p.0.unwrap())
                    <= Duration::from_millis(if rate < 10 { 1000 } else { 100 })
            );
        }
        limit_snapshot_reads(&limits(&[100]))?;
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("snapshot");
        super::super::put_once(&path, b"snapshot bytes")?;
        let (_temp, plan) = crate::replay::tests::fixture();
        let mut offsets = vec![];
        let start = Instant::now();
        let proof = super::super::measure_progress(&path, Some(&plan.snapshot), |offset| {
            offsets.push(offset);
            ensure!(start.elapsed() >= Duration::from_millis(10 * offset));
            Ok(())
        })?;
        assert_eq!(proof.bytes, 14);
        assert_eq!(offsets, [0, 10, 14]);
        Ok(())
    }
}
