//! Standalone, read-only health observations for a co-resident mainnet validator.
//! This service does not control the validator, the scheduler or its workers.
mod identity;
mod memory;
mod roots;
mod site;

use anyhow::{Context, Result, ensure};
use clap::Parser;
use identity::Validator;
use memory::Memory;
use roots::Roots;
use serde::Deserialize;
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::Read,
    os::{
        fd::{AsFd, AsRawFd, BorrowedFd},
        linux::net::SocketAddrExt,
        unix::{
            ffi::OsStrExt,
            fs::{MetadataExt, OpenOptionsExt},
            net::{SocketAddr, UnixDatagram},
        },
    },
    path::PathBuf,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
use uuid::Uuid;

#[derive(Parser)]
struct Args {
    /// Canonical absolute path to the root-owned observation policy.
    #[arg(long)]
    plan: PathBuf,
    /// SHA-256 of the exact plan bytes, including any trailing newline.
    #[arg(long)]
    sha256: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    campaign: Uuid,
    boot: Uuid,
    unit: String,
    iid: String,
    pid: u32,
    ticks: u64,
    validator_pid: u32,
    validator_ticks: u64,
    site: site::Site,
    expires_unix: u64,
    mode: Mode,
}

#[derive(Deserialize, Debug, Clone, Copy, PartialEq, serde::Serialize)]
#[serde(rename_all = "snake_case")]
enum Mode {
    Qualify,
    Observe,
}

impl Args {
    fn load(&self) -> Result<Plan> {
        ensure!(
            self.plan.is_absolute() && self.plan.canonicalize()? == self.plan,
            "noncanonical observation plan"
        );
        let file = File::options()
            .read(true)
            .custom_flags(libc::O_NONBLOCK | libc::O_NOFOLLOW)
            .open(&self.plan)?;
        let md = file.metadata()?;
        ensure!(
            md.is_file()
                && md.uid() == 0
                && md.nlink() == 1
                && md.mode() & 0o022 == 0
                && (1..=16384).contains(&md.len()),
            "untrusted observation plan"
        );
        let mut bytes = Vec::new();
        file.take(16385).read_to_end(&mut bytes)?;
        ensure!(
            bytes.len() as u64 == md.len() && hex::encode(Sha256::digest(&bytes)) == self.sha256,
            "observation plan digest mismatch"
        );
        // Never include the raw plan or unexpected fields in the service journal.
        let plan: Plan = serde_json::from_slice(&bytes)
            .ok()
            .context("invalid observation plan")?;
        plan.validate()?;
        Ok(plan)
    }
}

fn invocation(s: &str) -> Result<Uuid> {
    let id = Uuid::parse_str(s)?;
    ensure!(
        !id.is_nil() && id.simple().to_string() == s,
        "invalid service invocation"
    );
    Ok(id)
}

impl Plan {
    fn validate(&self) -> Result<()> {
        ensure!(
            self.schema == "validator-observer-v1"
                && !self.campaign.is_nil()
                && !self.boot.is_nil()
                && self.pid > 1
                && self.ticks > 0
                && self.validator_pid > 1
                && self.validator_pid != self.pid
                && self.validator_ticks >= self.ticks,
            "invalid observation subject"
        );
        invocation(&self.iid)?;
        self.site.validate()
    }
}

fn watchdog(interval: &str, pid: Option<&std::ffi::OsStr>, expected: u32) -> Result<()> {
    ensure!(interval == "6000000", "six-second watchdog required");
    if let Some(owner) = pid {
        ensure!(
            owner.as_bytes() == expected.to_string().as_bytes(),
            "wrong watchdog owner"
        );
    }
    Ok(())
}

fn notify_socket() -> Result<UnixDatagram> {
    watchdog(
        &std::env::var("WATCHDOG_USEC")?,
        std::env::var_os("WATCHDOG_PID").as_deref(),
        std::process::id(),
    )?;
    let name = std::env::var_os("NOTIFY_SOCKET").context("systemd notification socket required")?;
    let socket = UnixDatagram::unbound()?;
    socket.set_nonblocking(true)?;
    if let Some(addr) = name.as_bytes().strip_prefix(b"@") {
        socket.connect_addr(&SocketAddr::from_abstract_name(addr)?)?;
    } else {
        ensure!(
            name.as_bytes().starts_with(b"/"),
            "invalid notification socket"
        );
        socket.connect(PathBuf::from(name))?;
    }
    Ok(socket)
}

fn boottime_ms() -> Result<u64> {
    let mut ts = std::mem::MaybeUninit::uninit();
    // SAFETY: clock_gettime initializes the output on success.
    let ts = unsafe {
        if libc::clock_gettime(libc::CLOCK_BOOTTIME, ts.as_mut_ptr()) != 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        ts.assume_init()
    };
    Ok(Duration::new(ts.tv_sec.try_into()?, ts.tv_nsec.try_into()?)
        .as_millis()
        .try_into()?)
}

#[derive(Default)]
struct Coverage {
    last: Option<(u64, u64)>,
    quiet: Option<(u64, u64, u64)>,
    ready: Option<u64>,
}

impl Coverage {
    fn observe(
        &mut self,
        boot_ms: u64,
        utc_ms: u64,
        expires_unix: u64,
        roots: Option<(u64, u64)>,
        elevated: bool,
    ) -> Result<bool> {
        ensure!(utc_ms / 1000 < expires_unix, "observer policy expired");
        if let Some((prev, utc)) = self.last {
            ensure!(boot_ms > prev && boot_ms - prev <= 4000, "observation gap");
            ensure!(
                utc_ms >= utc && (utc_ms - utc).abs_diff(boot_ms - prev) <= 1000,
                "observation clock changed"
            );
        }
        self.last = Some((boot_ms, utc_ms));
        if self.ready.is_some() {
            ensure!(roots.is_some(), "lost paired roots");
            return Ok(false);
        }
        let Some((local, public)) = roots.filter(|(a, b)| a.abs_diff(*b) <= 2 && !elevated) else {
            self.quiet = None;
            return Ok(false);
        };
        let (since, l, p) = *self.quiet.get_or_insert((boot_ms, local, public));
        if boot_ms - since >= 60_000 && local > l && public > p {
            self.ready = Some(boot_ms);
            return Ok(true);
        }
        Ok(false)
    }
}

// StandardOutput=journal supplies a stream socket. Never block an observation
// behind the journal or change the file status flags shared with stderr.
fn journal(fd: BorrowedFd<'_>, row: &serde_json::Value) -> Result<()> {
    let mut bytes = serde_json::to_vec(row)?;
    bytes.push(b'\n');
    // SAFETY: the buffer and socket remain live until send returns.
    let n = unsafe {
        libc::send(
            fd.as_raw_fd(),
            bytes.as_ptr().cast(),
            bytes.len(),
            libc::MSG_DONTWAIT | libc::MSG_NOSIGNAL,
        )
    };
    if n < 0 {
        return Err(std::io::Error::last_os_error()).context("journal write");
    }
    ensure!(n as usize == bytes.len(), "incomplete journal row");
    Ok(())
}

fn current(sample: (u64, u64), now: (u64, u64), expires: u64) -> Result<()> {
    let boot_age = now
        .0
        .checked_sub(sample.0)
        .context("boot clock regression")?;
    let utc_age = now
        .1
        .checked_sub(sample.1)
        .context("UTC clock regression")?;
    ensure!(
        boot_age < 3000 && boot_age.abs_diff(utc_age) <= 1000,
        "expired observation"
    );
    ensure!(now.1 / 1000 < expires, "expired plan");
    Ok(())
}

fn reclaim_record(
    plan: &Plan,
    digest: &str,
    observer: Uuid,
    sequence: u64,
    sampled: (u64, u64),
    veto: &memory::ReclaimVeto,
) -> serde_json::Value {
    json!({
        "schema": "validator-reclaim-veto-v1",
        "campaign": plan.campaign,
        "plan_sha256": digest,
        "mode": plan.mode,
        "boot": plan.boot,
        "observer": observer.simple().to_string(),
        "validator": plan.iid,
        "main_pid": plan.pid,
        "validator_pid": plan.validator_pid,
        "failed_sequence": sequence,
        "boot_ms": sampled.0,
        "utc_ms": sampled.1,
        "memory": veto.evidence,
    })
}

fn observe(args: Args) -> Result<()> {
    let plan = args.load()?;
    let observer = invocation(&std::env::var("INVOCATION_ID")?)?;
    ensure!(
        observer != invocation(&plan.iid)?,
        "shared service identity"
    );
    let notify = notify_socket()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
    ensure!(plan.boot == Uuid::parse_str(boot.trim())?, "boot changed");
    let start = Instant::now();
    let utc = || -> Result<u64> {
        Ok(SystemTime::now()
            .duration_since(UNIX_EPOCH)?
            .as_millis()
            .try_into()?)
    };
    ensure!(utc()? / 1000 < plan.expires_unix, "expired plan");
    let mut coverage = Coverage::default();
    let validator = Validator::start(
        &plan.unit,
        &plan.iid,
        plan.pid,
        plan.ticks,
        plan.validator_pid,
        plan.validator_ticks,
    )?;
    plan.site.check()?;
    let mut memory = Memory::start()?;
    let mut roots = Roots::start()?;
    let stdout = std::io::stdout();
    for sequence in 1u64.. {
        let tick = Instant::now();
        validator.check()?;
        let free = plan.site.check()?;
        let ram = memory.sample(Instant::now()).inspect_err(|error| {
            // A terminal record cannot extend the healthy sequence. Even a
            // broken journal must preserve the original failure and exit.
            if let Some(veto) = error.downcast_ref::<memory::ReclaimVeto>()
                && let (Ok(boot_ms), Ok(utc_ms)) = (boottime_ms(), utc())
            {
                let row = reclaim_record(
                    &plan,
                    &args.sha256,
                    observer,
                    sequence,
                    (boot_ms, utc_ms),
                    veto,
                );
                let _ = journal(stdout.as_fd(), &row);
            }
        })?;
        let pair = roots.sample(Instant::now())?;
        let boot_ms = boottime_ms()?;
        let utc_ms = utc()?;
        ensure!(tick.elapsed() < Duration::from_secs(3), "slow observation");
        let just_ready = coverage.observe(
            boot_ms,
            utc_ms,
            plan.expires_unix,
            pair.as_ref().map(|r| (r.local, r.public)),
            ram.elevated,
        )?;
        ensure!(
            coverage.ready.is_some() || start.elapsed() < Duration::from_secs(180),
            "quiet window unavailable"
        );
        let complete =
            plan.mode == Mode::Qualify && coverage.ready.is_some_and(|t| boot_ms - t >= 30_000);
        let row = json!({"schema":"validator-sample-v1", "main_pid":plan.pid, "validator_pid":plan.validator_pid,"campaign":plan.campaign,"plan_sha256":args.sha256,
            "mode":plan.mode,"observer":observer.simple().to_string(),"validator":plan.iid,"boot":plan.boot,
            "sequence":sequence,"boot_ms":boot_ms,"utc_ms":utc_ms,"ready_since_boot_ms":coverage.ready,
            "mapper_available":free,"memory":ram,"roots":pair,"qualification_complete":complete});
        journal(stdout.as_fd(), &row)?;
        // A sample is provisional until it is still current after publication.
        current(
            (boot_ms, utc_ms),
            (boottime_ms()?, utc()?),
            plan.expires_unix,
        )?;
        ensure!(tick.elapsed() < Duration::from_secs(3), "slow journal");
        roots.check_time(Instant::now())?;
        if coverage.ready.is_some() {
            notify.send(if just_ready {
                b"READY=1\nWATCHDOG=1"
            } else {
                b"WATCHDOG=1"
            })?;
        }
        if complete {
            current(
                (boot_ms, utc_ms),
                (boottime_ms()?, utc()?),
                plan.expires_unix,
            )?;
            roots.check_time(Instant::now())?;
            return Ok(());
        }
        std::thread::sleep(Duration::from_secs(1).saturating_sub(tick.elapsed()));
    }
    anyhow::bail!("observation sequence exhausted")
}

fn main() -> Result<()> {
    observe(Args::parse())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn watchdog_is_bound_to_this_process() {
        watchdog("6000000", None, 42).unwrap();
        watchdog("6000000", Some("42".as_ref()), 42).unwrap();
        for interval in ["", "0", "600000", "6000001"] {
            assert!(watchdog(interval, None, 42).is_err());
        }
        for pid in ["", "0", "41", "042"] {
            assert!(watchdog("6000000", Some(pid.as_ref()), 42).is_err());
        }
    }
    #[test]
    fn log_delay_cannot_outlive_a_policy_or_sample() {
        let sample = (5000, 12_345);
        current(sample, (5010, 12_355), 13).unwrap();
        for now in [
            (4999, 12_345),
            (5000, 12_344),
            (5655, 13_000),
            (7000, 12_346),
        ] {
            assert!(current(sample, now, 13).is_err());
        }
        assert!(current(sample, (8000, 15_345), 60).is_err());
    }
    #[test]
    fn journal_requires_a_complete_nonblocking_write() {
        use std::os::unix::net::UnixStream;
        let (writer, mut reader) = UnixStream::pair().unwrap();
        // A host tuned for high throughput may queue hundreds of MiB. Bound
        // only this test socket and size the blocked write from its real limit.
        let mut capacity: libc::c_int = 4096;
        let mut len = std::mem::size_of_val(&capacity) as libc::socklen_t;
        // SAFETY: the stream stays open and the pointers and lengths refer to
        // the live integer buffers expected by the two socket options.
        unsafe {
            assert_eq!(
                libc::setsockopt(
                    writer.as_raw_fd(),
                    libc::SOL_SOCKET,
                    libc::SO_SNDBUF,
                    (&raw const capacity).cast(),
                    len,
                ),
                0
            );
            assert_eq!(
                libc::getsockopt(
                    writer.as_raw_fd(),
                    libc::SOL_SOCKET,
                    libc::SO_SNDBUF,
                    (&raw mut capacity).cast(),
                    &mut len,
                ),
                0
            );
        }
        assert_eq!(len as usize, std::mem::size_of_val(&capacity));
        assert!((1..=8192).contains(&capacity));
        let row = json!({"sample":42});
        journal(writer.as_fd(), &row).unwrap();
        let mut bytes = [0; 14];
        reader.read_exact(&mut bytes).unwrap();
        assert_eq!(&bytes, b"{\"sample\":42}\n");
        let large = json!("x".repeat(4 * capacity as usize));
        assert!(journal(writer.as_fd(), &large).is_err());
        drop(reader);
        assert!(journal(writer.as_fd(), &row).is_err());
    }

    fn plan() -> serde_json::Value {
        json!({"schema":"validator-observer-v1","campaign":Uuid::new_v4(),"boot":Uuid::new_v4(),
            "unit":"foundation-agave-450-mainnet-no-vote.service","iid":"12345678123412341234123456789abc",
            "pid":314,"ticks":5353,"validator_pid":317,"validator_ticks":5357,"mode":"qualify","expires_unix":12345,
            "site":{"path":"/mnt/data","device":123,"inode":42,"mount_id":8,"dm_uuid":"LVM-mock","floor_bytes":768u64<<30}})
    }

    #[test]
    fn a_reclaim_veto_is_distinct_from_every_healthy_sample() -> Result<()> {
        let mut p: Plan = serde_json::from_value(plan())?;
        let id = Uuid::new_v4();
        let digest = "3".repeat(64);
        let veto = memory::test_veto();
        for mode in [Mode::Qualify, Mode::Observe] {
            p.mode = mode;
            let row = reclaim_record(&p, &digest, id, 8, (1234, 5678), &veto);
            assert_eq!(row["schema"], "validator-reclaim-veto-v1");
            assert_eq!(row["failed_sequence"], 8);
            assert_eq!(row["validator"], p.iid);
            assert_eq!(row["observer"], id.simple().to_string());
            assert_eq!(row["plan_sha256"], digest);
            assert_eq!(row["memory"]["reason"], "inefficient_window");
            assert!(serde_json::to_vec(&row)?.len() < 8192);
            for field in [
                "sequence",
                "qualification_complete",
                "ready_since_boot_ms",
                "roots",
            ] {
                assert!(row.get(field).is_none());
            }
        }
        Ok(())
    }
    #[test]
    fn plan_binds_one_subject_and_storage_reserve() {
        fn read(v: serde_json::Value) -> Result<()> {
            serde_json::from_value::<Plan>(v)?.validate()
        }
        read(plan()).unwrap();
        for (field, value) in [
            ("iid", json!("")),
            ("boot", json!(Uuid::nil())),
            ("pid", json!(0)),
            ("validator_pid", json!(314)),
            ("validator_ticks", json!(5352)),
            ("exec", json!("anything")),
            ("mode", json!("enforce")),
        ] {
            let mut bad = plan();
            bad[field] = value;
            assert!(read(bad).is_err());
        }
        for (field, value) in [
            ("floor_bytes", json!((768u64 << 30) - 1)),
            ("mount_id", json!(0)),
            ("dm_uuid", json!("")),
        ] {
            let mut bad = plan();
            bad["site"][field] = value;
            assert!(read(bad).is_err());
        }
    }

    fn tick(coverage: &mut Coverage, i: u64, lag: u64, elevated: bool) -> bool {
        coverage
            .observe(
                1_000 * i,
                1_000 * i,
                300,
                Some((100 + i, 100 + i + lag)),
                elevated,
            )
            .unwrap()
    }
    #[test]
    fn readiness_requires_both_roots_and_a_contiguous_quiet_period() {
        let mut state = Coverage::default();
        for i in 0..=60 {
            assert!(
                !state
                    .observe(1_000 * i, 1_000 * i, 300, Some((10, 10)), false)
                    .unwrap()
            );
        }
        for i in 61..180 {
            assert!(!tick(&mut state, i, if i == 61 { 3 } else { 1 }, i == 119));
        }
        assert!(tick(&mut state, 180, 0, false));
        assert!(!tick(&mut state, 181, 0, false));
        assert!(state.observe(182_000, 182_000, 300, None, false).is_err());
    }
    #[test]
    fn clock_and_coverage_are_not_recoverable_by_a_later_good_sample() {
        for (boot, utc, expiry) in [
            (1, 1, 60),
            (1000, 999, 60),
            (5001, 5001, 60),
            (2000, 3001, 60),
            (2000, 2000, 2),
        ] {
            let mut state = Coverage::default();
            tick(&mut state, 1, 0, false);
            assert!(
                state
                    .observe(boot, utc, expiry, Some((1, 1)), false)
                    .is_err()
            );
        }
    }
}
