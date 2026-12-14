//! Observed TCP traffic for the imported E256 service only. Sockets can come
//! and go between observations. These rates cannot establish archive progress.
use crate::{
    foundation,
    legacy_exit::public_reader,
    state::{self, Epoch, Owner, State},
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{
    collections::BTreeMap,
    process::{Command, Stdio},
};

const KEY: &str = "transport:256";
const UNIT: &str = "horizon-upload-256-recovery-reader-dec13-v1.service";
const GROUP: &str = "/system.slice/horizon-upload-256-recovery-reader-dec13-v1.service";
const WINDOW_SECONDS: i64 = 600;
const MAX_INTERVAL: i64 = 150;

// Keep exact deltas. Averaging rounded per-second rates would weight short
// samples too heavily and could turn a small nonzero delta into silence.
#[derive(Clone, Copy, Deserialize, Serialize)]
struct Interval {
    start: i64,
    end: i64,
    rx: u64,
    tx: u64,
}

#[derive(Debug, PartialEq)]
pub(crate) struct Trend {
    pub seconds: i64,
    pub rx_bps: u64,
    pub tx_bps: u64,
    pub quiet_seconds: i64,
}

fn summarize(at: i64, intervals: &[Interval]) -> Option<Trend> {
    if intervals.len() < 2 {
        return None;
    }
    let mut start = at;
    let mut rx = 0u128;
    let mut tx = 0u128;
    let mut quiet_seconds = 0;
    for interval in intervals.iter().rev() {
        if interval.end != start
            || !(1..=MAX_INTERVAL).contains(&start.checked_sub(interval.start)?)
            || at.checked_sub(interval.start)? > WINDOW_SECONDS
        {
            return None;
        }
        start = interval.start;
        rx += u128::from(interval.rx);
        tx += u128::from(interval.tx);
        if rx == 0 && tx == 0 {
            quiet_seconds = at - start;
        }
    }
    let seconds = at - start;
    Some(Trend {
        seconds,
        rx_bps: (rx / seconds as u128).try_into().ok()?,
        tx_bps: (tx / seconds as u128).try_into().ok()?,
        quiet_seconds,
    })
}

pub(crate) fn trend(sample: &serde_json::Value) -> Option<Trend> {
    let intervals: Vec<Interval> = serde_json::from_value(sample.get("intervals")?.clone()).ok()?;
    summarize(sample["at"].as_i64()?, &intervals)
}

#[derive(Deserialize, Serialize)]
struct Socket {
    ino: u64,
    sk: u64,
    bytes_received: Option<u64>,
    bytes_sent: Option<u64>,
}

#[derive(Deserialize, Serialize)]
struct ReaderCpu {
    at_us: u64,
    used_us: u64,
    percent: Option<u64>,
}

impl ReaderCpu {
    fn sample(ticks: u64) -> Option<Self> {
        // SAFETY: sysconf reads a scalar system constant and takes no pointer.
        let hz = u64::try_from(unsafe { libc::sysconf(libc::_SC_CLK_TCK) }).ok()?;
        let used_us = (u128::from(ticks) * 1_000_000).checked_div(u128::from(hz))?;
        Some(Self {
            at_us: monotonic_us()?,
            used_us: used_us.try_into().ok()?,
            percent: None,
        })
    }

    fn utilization(&self, old: &Self) -> Option<u64> {
        let elapsed = self.at_us.checked_sub(old.at_us)?;
        if !(1_000_000..=MAX_INTERVAL as u64 * 1_000_000).contains(&elapsed) {
            return None;
        }
        let used = self.used_us.checked_sub(old.used_us)?;
        used.checked_mul(100)?.checked_div(elapsed)
    }
}

#[derive(Deserialize, Serialize)]
struct Traffic {
    at: i64,
    iid: String,
    boot: String,
    pid: u32,
    ticks: u64,
    sockets: Vec<Socket>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    public_reader: Option<public_reader::Reader>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    reader_cpu: Option<ReaderCpu>,
    #[serde(default)]
    generation: i64,
    #[serde(default)]
    intervals: Vec<Interval>,
    #[serde(default)]
    service_seconds_left: Option<u64>,
    rx_bps: Option<u64>,
    tx_bps: Option<u64>,
    #[serde(default)]
    rx_partial: bool,
    #[serde(default)]
    tx_partial: bool,
}

fn field<'a>(row: &'a str, key: &str) -> Option<&'a str> {
    let mut values = row
        .split_ascii_whitespace()
        .filter_map(|word| word.strip_prefix(key));
    let first = values.next()?;
    values.next().is_none().then_some(first)
}

fn parse(text: &str) -> Result<Vec<Socket>> {
    // ss prints inode, socket cookie and cgroup on the header and TCP_INFO
    // on the indented continuation. Never carry a header across another row.
    let mut sockets = BTreeMap::new();
    let mut lines = text.lines().peekable();
    while let Some(header) = lines.next() {
        if header.split_ascii_whitespace().next() != Some("ESTAB")
            || field(header, "cgroup:") != Some(GROUP)
        {
            continue;
        }
        let Some(ino) = field(header, "ino:").and_then(|s| s.parse::<u64>().ok()) else {
            continue;
        };
        // ss renders the kernel socket cookie in hexadecimal.
        let Some(sk) = field(header, "sk:").and_then(|s| u64::from_str_radix(s, 16).ok()) else {
            continue;
        };
        if ino == 0 || sk == 0 {
            continue;
        }
        let details = lines
            .next_if(|s| s.starts_with([' ', '\t']))
            .unwrap_or_default();
        let counter = |name| {
            field(details, name)
                .or_else(|| field(header, name))?
                .parse::<u64>()
                .ok()
        };
        let socket = Socket {
            ino,
            sk,
            bytes_received: counter("bytes_received:"),
            bytes_sent: counter("bytes_sent:"),
        };
        ensure!(
            sockets.insert((ino, sk), socket).is_none(),
            "duplicate TCP identity"
        );
    }
    Ok(sockets.into_values().collect())
}

fn phase_sample(
    owner: &Owner,
    at: i64,
    sockets: Vec<Socket>,
    prior: Option<&Traffic>,
    reader: Option<public_reader::Reader>,
    generation: i64,
    cpu: Option<ReaderCpu>,
) -> Traffic {
    let mut current = Traffic {
        at,
        iid: owner.iid.clone(),
        boot: owner.boot.clone(),
        pid: owner.pid,
        ticks: owner.ticks,
        sockets,
        public_reader: reader,
        reader_cpu: reader.and(cpu),
        generation,
        intervals: Vec::new(),
        service_seconds_left: None,
        rx_bps: None,
        tx_bps: None,
        rx_partial: false,
        tx_partial: false,
    };
    let Some(old) = prior.filter(|p| {
        p.iid == owner.iid
            && p.boot == owner.boot
            && p.pid == owner.pid
            && p.ticks == owner.ticks
            && p.public_reader == reader
            && p.generation == generation
            && (1..=MAX_INTERVAL).contains(&at.saturating_sub(p.at))
    }) else {
        return current;
    };
    // The reader can keep decoding while connections change or disappear.
    if let (Some(cpu), Some(last)) = (&mut current.reader_cpu, &old.reader_cpu) {
        cpu.percent = cpu.utilization(last);
    }
    let seconds = (at - old.at) as u128;
    let before: BTreeMap<_, _> = old.sockets.iter().map(|s| ((s.ino, s.sk), s)).collect();
    // A missing counter is unknown. A measured unchanged counter is zero.
    let deltas = |bytes: fn(&Socket) -> Option<u64>| {
        let mut sum = None;
        let mut comparable = 0;
        for s in &current.sockets {
            let Some(previous) = before.get(&(s.ino, s.sk)) else {
                continue;
            };
            let (Some(end), Some(start)) = (bytes(s), bytes(previous)) else {
                continue;
            };
            let Some(delta) = end.checked_sub(start) else {
                continue;
            };
            sum = Some(sum.unwrap_or(0u128) + u128::from(delta));
            comparable += 1;
        }
        let total = sum?;
        let complete = comparable == old.sockets.len() && comparable == current.sockets.len();
        Some((
            u64::try_from(total / seconds).ok()?,
            complete.then(|| u64::try_from(total).ok()).flatten(),
        ))
    };
    let rx = deltas(|s| s.bytes_received);
    let tx = deltas(|s| s.bytes_sent);
    current.rx_bps = rx.map(|x| x.0);
    current.tx_bps = tx.map(|x| x.0);
    current.rx_partial = matches!(rx, Some((_, None)));
    current.tx_partial = matches!(tx, Some((_, None)));
    // Only continuous, fully observed socket sets contribute to a trend.
    // A reconnect, reset, missed counter or identity change starts over.
    if let (Some((_, Some(rx))), Some((_, Some(tx)))) = (rx, tx) {
        current.intervals.push(Interval {
            start: old.at,
            end: at,
            rx,
            tx,
        });
        let mut next = old.at;
        for i in old.intervals.iter().rev() {
            if i.end != next
                || !(1..=MAX_INTERVAL).contains(&next.saturating_sub(i.start))
                || at.saturating_sub(i.start) > WINDOW_SECONDS
            {
                break;
            }
            current.intervals.push(*i);
            next = i.start;
        }
        current.intervals.reverse();
    }
    current
}

// systemd counts this exec service's RuntimeMaxSec from entry into active
// state, using CLOCK_MONOTONIC. A countdown is neither a progress measurement
// nor proof of termination. Omit it for any other service configuration.
fn service_budget(row: &serde_json::Value, owner: &Owner, us: u64) -> Option<u64> {
    if row["Id"] != UNIT
        || row["InvocationID"] != owner.iid
        || row["MainPID"].as_str()?.parse::<u32>().ok()? != owner.pid
        || row["Type"] != "exec"
        || row["ActiveState"] != "active"
        || row["SubState"] != "running"
        || row["NRestarts"] != "0"
        || row["RuntimeMaxUSec"] != "1d"
        || row["RuntimeRandomizedExtraUSec"] != "0"
    {
        return None;
    }
    let start = row["ActiveEnterTimestampMonotonic"]
        .as_str()?
        .parse::<u64>()
        .ok()?;
    if start == 0 {
        return None;
    }
    Some(86_400_000_000_u64.saturating_sub(us.checked_sub(start)?) / 1_000_000)
}

fn monotonic_us() -> Option<u64> {
    let mut time = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    // SAFETY: time is a writable, properly aligned timespec.
    if unsafe { libc::clock_gettime(libc::CLOCK_MONOTONIC, &mut time) } != 0 {
        return None;
    }
    (time.tv_sec as u64)
        .checked_mul(1_000_000)?
        .checked_add(time.tv_nsec as u64 / 1000)
}

fn tcp_sockets(sudo: bool) -> Result<Vec<Socket>> {
    let mut cmd = if sudo {
        let mut c = Command::new("/usr/bin/sudo");
        c.args(["-n", "/usr/bin/ss"]);
        c
    } else {
        Command::new("/usr/bin/ss")
    };
    let output = cmd
        .arg("-tinHe")
        .arg(format!("cgroup = {GROUP}"))
        .stderr(Stdio::null())
        .output()
        .ok()
        .filter(|o| o.status.success())
        .context("TCP observation unavailable")?;
    parse(
        std::str::from_utf8(&output.stdout)
            .ok()
            .context("invalid TCP observation")?,
    )
}

pub(super) fn sample(db: &State, e: &Epoch, sudo: bool, units: &serde_json::Value) -> Result<()> {
    let owner = e.owner.as_ref().context("missing legacy uploader")?;
    ensure!(
        e.epoch == 256
            && e.imported
            && e.operation.is_none()
            && owner.matched
            && !owner.remote
            && owner.host == db.config.node
            && owner.unit == UNIT
            && owner.cgroup == GROUP
            && owner.phase == "upload-readback"
            && owner.iid.len() == 32
            && owner.iid.bytes().all(|b| b.is_ascii_hexdigit())
            && foundation::matches_process(owner, sudo),
        "unconfirmed legacy uploader"
    );
    // Keep independent evidence when the socket sample is unavailable.
    // An empty set supplies no rates and invalidates the previous baseline.
    let sockets = tcp_sockets(sudo).unwrap_or_default();
    let at = state::now();
    let remaining = monotonic_us().and_then(|t| service_budget(&units[UNIT], owner, t));
    let observation = public_reader::sample(owner, sudo);
    let reader = observation.map(|x| x.0);
    let cpu = observation.and_then(|x| x.1).and_then(ReaderCpu::sample);
    // Recheck boot, service invocation, PID, process start ticks, executable,
    // and both systemd and process cgroups before accepting the sample.
    ensure!(
        foundation::matches_process(owner, sudo),
        "legacy uploader changed"
    );
    db.transaction(|c| {
        let old = state::get::<Traffic>(c, KEY)?;
        let mut sample = phase_sample(owner, at, sockets, old.as_ref(), reader, db.generation, cpu);
        sample.service_seconds_left = remaining;
        state::put(c, KEY, &sample)
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn estimate(owner: &Owner, at: i64, sockets: Vec<Socket>, prior: Option<&Traffic>) -> Traffic {
        phase_sample(owner, at, sockets, prior, None, 0, None)
    }

    fn owner() -> Owner {
        Owner {
            host: "local".into(),
            unit: UNIT.into(),
            boot: "boot".into(),
            iid: "a".repeat(32),
            pid: 12,
            ticks: 23,
            cgroup: GROUP.into(),
            exe: "test".into(),
            ram: 100,
            cpus: "0".into(),
            phase: "upload-readback".into(),
            observed: 50,
            matched: true,
            remote: false,
        }
    }

    fn row(ino: u64, sk: &str, counters: &str) -> String {
        format!(
            "ESTAB 0 0 omitted-local omitted-peer ino:{ino} sk:{sk} cgroup:{GROUP} <->\n\tcubic {counters}\n"
        )
    }

    #[test]
    fn only_exact_established_tcp_metadata_is_kept() -> Result<()> {
        let line = row(5, "ac", "bytes_sent:57 bytes_received:321 bytes_acked:888");
        let input = [
            line.replace("ESTAB", "CLOSE-WAIT"),
            line.replace(GROUP, &format!("{GROUP}/child")),
            line.replace("ino:5", "ino:bad"),
            line.replace("sk:ac", "sk:??"),
            line.clone(),
        ]
        .concat();
        let sockets = parse(&input)?;
        assert_eq!(sockets.len(), 1);
        let s = &sockets[0];
        assert_eq!(
            (s.ino, s.sk, s.bytes_received, s.bytes_sent),
            (5, 172, Some(321), Some(57))
        );
        let saved = serde_json::to_string(&sockets)?;
        for forbidden in ["omitted", "cubic", GROUP, "bytes_acked"] {
            assert!(!saved.contains(forbidden));
        }
        assert!(parse(&line.repeat(2)).is_err());
        Ok(())
    }

    #[test]
    fn only_continuous_sockets_contribute_and_resets_are_unknown() -> Result<()> {
        let o = owner();
        let sample = |at, input: &str, prior| -> Result<Traffic> {
            Ok(estimate(&o, at, parse(input)?, prior))
        };
        let first = sample(
            100,
            &(row(1, "a", "bytes_received:100 bytes_sent:10")
                + &row(2, "b", "bytes_received:200 bytes_sent:5")),
            None,
        )?;
        assert_eq!((first.rx_bps, first.tx_bps), (None, None));
        let second = sample(
            160,
            &(row(1, "a", "bytes_received:700 bytes_sent:10")
                + &row(2, "b", "bytes_received:500 bytes_sent:65")
                + &row(3, "c", "bytes_received:99999 bytes_sent:99999")),
            Some(&first),
        )?;
        assert_eq!((second.rx_bps, second.tx_bps), (Some(15), Some(1)));
        assert!(second.rx_partial && second.tx_partial && second.intervals.is_empty());
        for data in [
            row(1, "b", "bytes_received:700"),
            row(4, "a", "bytes_received:900"),
            row(1, "a", "bytes_received:90 bytes_sent:9"),
            String::new(),
        ] {
            let s = sample(160, &data, Some(&first))?;
            assert_eq!((s.rx_bps, s.tx_bps), (None, None));
        }
        let zero = sample(160, &row(1, "a", "bytes_sent:10"), Some(&first))?;
        assert_eq!((zero.rx_bps, zero.tx_bps), (None, Some(0)));
        Ok(())
    }

    #[test]
    fn service_clock_rejects_other_owners_and_unsupported_timers() {
        let o = owner();
        let row = serde_json::json!({"Id":UNIT,"Type":"exec","ActiveState":"active","SubState":"running",
          "InvocationID":o.iid,"MainPID":o.pid.to_string(),"NRestarts":"0","RuntimeMaxUSec":"1d",
          "RuntimeRandomizedExtraUSec":"0","ActiveEnterTimestampMonotonic":"2100000"});
        assert_eq!(service_budget(&row, &o, 2_099_999), None);
        assert_eq!(service_budget(&row, &o, 5_100_000), Some(86397));
        assert_eq!(service_budget(&row, &o, 86_403_000_000), Some(0));
        for key in row.as_object().unwrap().keys() {
            let mut bad = row.clone();
            bad[key] = serde_json::Value::Null;
            assert_eq!(service_budget(&bad, &o, 5_100_000), None, "{key}");
        }
    }

    #[test]
    fn persisted_trend_weights_elapsed_time_and_detects_exact_silence() -> Result<()> {
        let o = owner();
        let sample = |at, rx, tx, prior: Option<&Traffic>| -> Result<Traffic> {
            Ok(estimate(
                &o,
                at,
                parse(&row(
                    1,
                    "a",
                    &format!("bytes_received:{rx} bytes_sent:{tx}"),
                ))?,
                prior,
            ))
        };
        let first = sample(1, 10, 10, None)?;
        let mut legacy = serde_json::to_value(&first)?;
        legacy.as_object_mut().unwrap().remove("intervals");
        let first = serde_json::from_value(legacy)?;
        let second = sample(61, 1210, 610, Some(&first))?;
        assert_eq!(trend(&serde_json::to_value(&second)?), None);
        let third = sample(121, 1210, 610, Some(&second))?;
        let fourth = sample(241, 1210, 610, Some(&third))?;
        let wire = serde_json::to_value(&fourth)?;
        assert_eq!(
            trend(&wire),
            Some(Trend {
                seconds: 240,
                rx_bps: 5,
                tx_bps: 2,
                quiet_seconds: 180
            })
        );
        let next = sample(301, 1211, 610, Some(&serde_json::from_value(wire)?))?;
        assert_eq!(next.rx_bps, Some(0));
        assert_eq!(summarize(301, &next.intervals).unwrap().quiet_seconds, 0);
        assert!(summarize(302, &next.intervals).is_none());
        let mut latest = next;
        for end in (361..=1261).step_by(60) {
            latest = sample(end, 1211, 610, Some(&latest))?;
        }
        assert_eq!(latest.intervals.len(), 10);
        assert_eq!(
            summarize(1261, &latest.intervals),
            Some(Trend {
                seconds: 600,
                rx_bps: 0,
                tx_bps: 0,
                quiet_seconds: 600
            })
        );
        Ok(())
    }

    #[test]
    fn reader_or_controller_change_resets_tcp_trend_without_changing_the_owner() -> Result<()> {
        let o = owner();
        let sockets = || parse(&row(1, "a", "bytes_received:42 bytes_sent:10"));
        let child = public_reader::Reader { pid: 34, ticks: 55 };
        let a = phase_sample(&o, 10, sockets()?, None, None, 4, None);
        let b = phase_sample(&o, 70, sockets()?, Some(&a), Some(child), 4, None);
        assert!(b.rx_bps.is_none());
        assert_eq!(b.pid, o.pid);
        assert_eq!(b.public_reader, Some(child));
        let c = phase_sample(&o, 130, sockets()?, Some(&b), Some(child), 4, None);
        assert_eq!(c.rx_bps, Some(0));
        for (r, g) in [
            (None, 4),
            (Some(child), 5),
            (Some(public_reader::Reader { pid: 34, ticks: 65 }), 4),
        ] {
            let d = phase_sample(&o, 190, sockets()?, Some(&c), r, g, None);
            assert!(d.rx_bps.is_none() && d.intervals.is_empty());
            assert_eq!(d.public_reader, r);
        }
        let d = phase_sample(&o, 190, vec![], Some(&c), Some(child), 4, None);
        assert!(d.rx_bps.is_none() && d.intervals.is_empty());
        assert_eq!(d.public_reader, Some(child));
        let mut old = serde_json::to_value(a)?;
        old.as_object_mut().unwrap().remove("generation");
        assert!(
            serde_json::from_value::<Traffic>(old)?
                .public_reader
                .is_none()
        );
        Ok(())
    }

    #[test]
    fn cpu_requires_the_same_execution_and_two_monotonic_samples() -> Result<()> {
        let o = owner();
        let child = public_reader::Reader { pid: 34, ticks: 55 };
        let cpu = |at, used| {
            Some(ReaderCpu {
                at_us: at,
                used_us: used,
                percent: None,
            })
        };
        let first = phase_sample(
            &o,
            10,
            vec![],
            None,
            Some(child),
            4,
            cpu(1_000_000, 100_000_000),
        );
        let percent = |t: &Traffic| t.reader_cpu.as_ref().and_then(|c| c.percent);
        assert_eq!(percent(&first), None);
        let sample = |owner, at, reader, generation, counters| {
            phase_sample(
                owner,
                at,
                vec![],
                Some(&first),
                reader,
                generation,
                counters,
            )
        };
        // Independent of TCP. Two and a half CPU cores across 60 real
        // seconds, despite the wall clock jumping by 65 seconds.
        let normal = || cpu(61_000_000, 250_000_000);
        let active = sample(&o, 75, Some(child), 4, normal());
        assert_eq!(percent(&active), Some(250));
        assert!(active.intervals.is_empty() && active.rx_bps.is_none());
        for counters in [
            None,
            cpu(1_000_000, 250_000_000),
            cpu(500_000, 250_000_000),
            cpu(151_000_001, 250_000_000),
            cpu(61_000_000, 1),
            cpu(61_000_000, u64::MAX),
        ] {
            let missing = sample(&o, 75, Some(child), 4, counters);
            assert_eq!(missing.public_reader, Some(child));
            assert_eq!(percent(&missing), None);
        }
        let changed = Owner {
            ticks: o.ticks + 1,
            ..owner()
        };
        for (owner, at, reader, generation) in [
            (&changed, 75, Some(child), 4),
            (&o, 161, Some(child), 4),
            (&o, 10, Some(child), 4),
            (&o, 75, Some(child), 5),
            (&o, 75, None, 4),
            (
                &o,
                75,
                Some(public_reader::Reader { ticks: 56, ..child }),
                4,
            ),
        ] {
            assert_eq!(
                percent(&sample(owner, at, reader, generation, normal())),
                None
            );
        }
        let mut legacy = serde_json::to_value(&first)?;
        for key in ["reader_cpu", "rx_partial", "tx_partial"] {
            legacy.as_object_mut().unwrap().remove(key);
        }
        let old: Traffic = serde_json::from_value(legacy)?;
        assert!(!old.rx_partial && !old.tx_partial);
        assert_eq!(
            percent(&phase_sample(
                &o,
                75,
                vec![],
                Some(&old),
                Some(child),
                4,
                normal()
            )),
            None
        );
        Ok(())
    }

    #[test]
    fn dropped_sockets_and_directional_counter_loss_are_explicit() -> Result<()> {
        let o = owner();
        let socket = row(1, "a", "bytes_received:15 bytes_sent:40");
        let a = estimate(
            &o,
            10,
            parse(&(socket.clone() + &row(2, "b", "bytes_received:22 bytes_sent:33")))?,
            None,
        );
        let b = estimate(&o, 70, parse(&socket)?, Some(&a));
        assert!(b.rx_partial && b.tx_partial && b.intervals.is_empty());
        assert_eq!((b.rx_bps, b.tx_bps), (Some(0), Some(0)));
        let c = estimate(&o, 130, parse(&socket)?, Some(&b));
        assert!(!c.rx_partial && !c.tx_partial && c.intervals.len() == 1);
        let input = socket.clone() + &row(2, "b", "bytes_received:10");
        let missing = estimate(&o, 70, parse(&input)?, Some(&a));
        // Socket 2 rolled back inbound and omitted outbound.
        assert!(missing.tx_partial && missing.rx_partial);
        let received = estimate(
            &o,
            70,
            parse(&(socket + &row(2, "b", "bytes_received:82")))?,
            Some(&a),
        );
        assert!(received.tx_partial && !received.rx_partial);
        assert_eq!(received.rx_bps, Some(1));
        assert!(received.intervals.is_empty());
        Ok(())
    }

    #[test]
    fn incomplete_sample_must_reset_the_trend() -> Result<()> {
        let o = owner();
        let both = row(1, "a", "bytes_received:321 bytes_sent:10");
        let a = estimate(&o, 10, parse(&both)?, None);
        let b = estimate(&o, 70, parse(&both)?, Some(&a));
        for broken in [
            row(1, "a", "bytes_received:322"),
            row(1, "b", "bytes_received:333 bytes_sent:20"),
            row(1, "a", "bytes_received:320 bytes_sent:10"),
            String::new(),
            both.clone() + &row(2, "d", "bytes_received:28 bytes_sent:13"),
        ] {
            let c = estimate(&o, 130, parse(&broken)?, Some(&b));
            assert!(c.intervals.is_empty());
        }
        assert!(
            estimate(&o, 221, parse(&both)?, Some(&b))
                .intervals
                .is_empty()
        );
        let other = Owner { pid: 99, ..o };
        assert!(
            estimate(&other, 130, parse(&both)?, Some(&b))
                .intervals
                .is_empty()
        );
        Ok(())
    }

    #[test]
    fn stale_or_foreign_observations_never_supply_a_baseline() -> Result<()> {
        let o = owner();
        let baseline = estimate(&o, 100, parse(&row(1, "a", "bytes_received:1"))?, None);
        let rate = |o: &Owner, at| -> Result<Option<u64>> {
            Ok(estimate(
                o,
                at,
                parse(&row(1, "a", "bytes_received:301"))?,
                Some(&baseline),
            )
            .rx_bps)
        };
        assert_eq!(rate(&o, 250)?, Some(2));
        for at in [99, 100, 251] {
            assert_eq!(rate(&o, at)?, None);
        }
        for other in [
            Owner {
                pid: 13,
                ..o.clone()
            },
            Owner {
                ticks: 24,
                ..o.clone()
            },
            Owner {
                boot: "other".into(),
                ..o.clone()
            },
            Owner {
                iid: "b".repeat(32),
                ..o.clone()
            },
        ] {
            assert_eq!(rate(&other, 160)?, None);
        }
        Ok(())
    }
}
