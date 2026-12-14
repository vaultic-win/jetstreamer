//! Observed TCP traffic for the imported E256 service only. Sockets can come
//! and go between observations. These rates cannot establish archive progress.
use crate::{
    foundation,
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

#[derive(Deserialize, Serialize)]
struct Socket {
    ino: u64,
    sk: u64,
    bytes_received: Option<u64>,
    bytes_sent: Option<u64>,
}

#[derive(Deserialize, Serialize)]
struct Traffic {
    at: i64,
    iid: String,
    boot: String,
    pid: u32,
    ticks: u64,
    sockets: Vec<Socket>,
    rx_bps: Option<u64>,
    tx_bps: Option<u64>,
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

fn estimate(owner: &Owner, at: i64, sockets: Vec<Socket>, prior: Option<&Traffic>) -> Traffic {
    let mut current = Traffic {
        at,
        iid: owner.iid.clone(),
        boot: owner.boot.clone(),
        pid: owner.pid,
        ticks: owner.ticks,
        sockets,
        rx_bps: None,
        tx_bps: None,
    };
    let Some(old) = prior.filter(|p| {
        p.iid == owner.iid
            && p.boot == owner.boot
            && p.pid == owner.pid
            && p.ticks == owner.ticks
            && (1..=150).contains(&at.saturating_sub(p.at))
    }) else {
        return current;
    };
    let seconds = (at - old.at) as u128;
    let before: BTreeMap<_, _> = old.sockets.iter().map(|s| ((s.ino, s.sk), s)).collect();
    // A missing counter is unknown. A measured unchanged counter is zero.
    let rate = |bytes: fn(&Socket) -> Option<u64>| {
        let mut sum = None;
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
        }
        u64::try_from(sum? / seconds).ok()
    };
    current.rx_bps = rate(|s| s.bytes_received);
    current.tx_bps = rate(|s| s.bytes_sent);
    current
}

pub(super) fn sample(db: &State, e: &Epoch, sudo: bool) -> Result<()> {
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
    let at = state::now();
    let sockets = parse(
        std::str::from_utf8(&output.stdout)
            .ok()
            .context("invalid TCP observation")?,
    )?;
    drop(output);
    // Recheck boot, service invocation, PID, process start ticks, executable,
    // and both systemd and process cgroups before accepting the sample.
    ensure!(
        foundation::matches_process(owner, sudo),
        "legacy uploader changed"
    );
    db.transaction(|c| {
        let old = state::get::<Traffic>(c, KEY)?;
        state::put(c, KEY, &estimate(owner, at, sockets, old.as_ref()))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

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
