//! Exercise both ends of the real trace channel before accepting a sender.
//! This command takes no replay inputs and must never inherit cloud credentials.
use super::{
    Frame, MAX_FRAME, Receiver, Scope, Stage, inherit,
    wire::{Counts, Entry},
};
use crate::replay::Bound;
use anyhow::{Result, ensure};
use std::{
    io::{ErrorKind, Read},
    os::{
        fd::OwnedFd,
        unix::net::{UnixDatagram, UnixStream},
    },
    process::Stdio,
    thread,
    time::{Duration, Instant},
};

const EPOCH: u64 = 253;
const SLOT: u64 = 109_296_042;

fn expected() -> [Frame; 9] {
    use Stage::{Applied, Execute, Failure, Sample, Start, Verify};
    let entry = |index| Entry {
        slot: SLOT,
        entry: index,
        tx_start: index * 2,
        tx_count: 2,
    };
    let initial = Counts {
        latest_slot: SLOT - 1,
        last_tx_slot: SLOT - 1,
        last_entry_slot: SLOT - 1,
        last_block_meta_slot: SLOT - 1,
        last_account_update_slot: SLOT - 1,
        ..Counts::default()
    };
    let terminal = Counts {
        latest_slot: SLOT + 7,
        last_tx_slot: SLOT + 7,
        last_entry_slot: SLOT + 6,
        last_block_meta_slot: SLOT + 5,
        last_account_update_slot: SLOT,
        tx_count: 1,
        account_update_count: 1,
    };
    let stages = [
        Sample, Start, Execute, Verify, Applied, Start, Execute, Verify, Failure,
    ];
    std::array::from_fn(|i| Frame {
        version: 1,
        seq: i as u64 + 1,
        epoch: EPOCH,
        stage: stages[i],
        activity: match stages[i] {
            Sample => None,
            Failure => Some(Verify),
            stage => Some(stage),
        },
        current: match i {
            1..=3 => Some(entry(0)),
            5.. => Some(entry(1)),
            _ => None,
        },
        applied: (i >= 4).then_some(entry(0)),
        counts: if stages[i] == Failure {
            terminal
        } else {
            initial
        },
    })
}

fn verify(rx: UnixDatagram, revision: &str, stdout: &[u8], stderr: &[u8]) -> Result<()> {
    #[derive(serde::Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Report {
        schema: String,
        source_revision: String,
    }
    let report: Report = serde_json::from_slice(stdout)?;
    ensure!(
        report.schema == "jetstreamer-replay-trace-probe-v1" && report.source_revision == revision,
        "trace sender build mismatch"
    );
    let scope = Scope {
        first: EPOCH,
        through: EPOCH,
    };
    let mut receiver = Receiver {
        scope: Some(scope),
        ..Receiver::default()
    };
    let mut buf = [0; MAX_FRAME + 1];
    rx.set_nonblocking(true)?;
    for frame in expected() {
        let n = rx.recv(&mut buf)?;
        receiver.observe(scope, &buf[..n]);
        ensure!(
            receiver.latest() == Some(frame) && receiver.rejected == 0,
            "unexpected trace probe frame {}",
            frame.seq
        );
    }
    ensure!(
        matches!(rx.recv(&mut buf), Err(e) if e.kind() == ErrorKind::WouldBlock),
        "extra trace probe frame"
    );
    if let Some(line) = stderr.strip_suffix(b"\n")
        && !line.contains(&b'\n')
    {
        receiver.stderr(line);
    }
    ensure!(
        receiver.backup.map(|(frame, _)| frame) == receiver.latest(),
        "trace failure fallback differs from socket"
    );
    Ok(())
}

// Both expected replies fit in one small write each. After exit, reject held
// writers and excessive output rather than waiting indefinitely for EOF.
fn read_reply(stream: UnixStream) -> Result<Vec<u8>> {
    stream.set_nonblocking(true)?;
    let mut bytes = Vec::new();
    stream.take(2049).read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= 2048, "oversized trace probe reply");
    Ok(bytes)
}

pub(crate) fn check(node: &Bound, revision: &str) -> Result<()> {
    ensure!(
        revision.len() == 40
            && revision
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
        "invalid trace sender revision"
    );
    let (rx, stdout, stderr) = invoke(node, "--probe-replay-trace", super::FD_ENV, &[0])?;
    verify(rx, revision, &stdout, &stderr)
}

use crate::executor::observation_wire as wire;

pub(crate) fn check_worker(worker: &Bound) -> Result<()> {
    check_packet(
        worker,
        "--probe-worker-trace-v1",
        wire::Observation::probe(),
    )
}

pub(crate) fn check_boundary_worker(worker: &Bound) -> Result<()> {
    check_worker(worker)?;
    check_packet(
        worker,
        "--probe-worker-boundary-v1",
        wire::Observation::boundary_probe(),
    )
}

pub(crate) fn check_freeze_worker(worker: &Bound) -> Result<()> {
    check_boundary_worker(worker)?;
    let expected = wire::Observation::freeze_probe();
    ensure!(
        expected
            .vote
            .as_ref()
            .and_then(|vote| vote.boundary.as_ref())
            .is_some_and(super::worker::freeze_hash_matches),
        "invalid freeze probe Bank hash"
    );
    check_packet(worker, "--probe-worker-freeze-v1", expected)
}

pub(crate) fn check_elf_worker(worker: &Bound) -> Result<()> {
    check_freeze_worker(worker)?;
    check_packet(
        worker,
        "--probe-worker-elf-v1",
        wire::Observation::elf_probe(),
    )
}

const TURBINE_PROBE: &str = "--probe-worker-turbine-v1";
const LOADER_PROBE: &str = "--probe-worker-loader-v1";
const RETURN_DATA_PROBE: &str = "--probe-worker-return-data-v1";
const ED25519_PROBE: &str = "--probe-worker-ed25519-v1";
const ED25519_ONLY_PROBE: &str = "--probe-worker-ed25519-only-v1";
const TURBINE_LOADER_PROBE: &str = "--probe-worker-turbine-loader-v1";
const TURBINE_RETURN_DATA_PROBE: &str = "--probe-worker-turbine-return-data-v1";
const TURBINE_ED25519_PROBE: &str = "--probe-worker-turbine-ed25519-v1";

const MAINNET_PROBE: &str = "--probe-worker-mainnet-features-v1";
pub(crate) const MAINNET_WORKER_REPLY: &str = "solana-v1.8.11 mainnet-feature-accounts-v1\n";
const MAINNET_REPLY: &[u8] = MAINNET_WORKER_REPLY.as_bytes();
const MAINNET_REJECTIONS: [&str; 12] = [
    "--probe-worker-trace-v1",
    "--probe-worker-elf-v1",
    TURBINE_PROBE,
    "--probe-worker-boundary-v1",
    "--probe-worker-freeze-v1",
    LOADER_PROBE,
    RETURN_DATA_PROBE,
    ED25519_PROBE,
    ED25519_ONLY_PROBE,
    TURBINE_LOADER_PROBE,
    TURBINE_RETURN_DATA_PROBE,
    TURBINE_ED25519_PROBE,
];

/// The upstream handshake is shared by ordinary and diagnostic builds.
/// Require an explicit profile reply and explicit rejection of observer roles.
pub(crate) fn check_mainnet_worker(worker: &Bound) -> Result<()> {
    let (rx, out, err) = invoke(worker, MAINNET_PROBE, wire::FD_ENV, &[0])?;
    verify_unframed(rx, &out, &err, MAINNET_PROBE, MAINNET_REPLY)?;
    for flag in MAINNET_REJECTIONS {
        // An older worker can exit zero at stdin EOF for an unknown flag.
        let (rx, out, err) = invoke(worker, flag, wire::FD_ENV, &[1])?;
        verify_no_packet(rx, &out, &err, flag)?;
    }
    Ok(())
}

pub(crate) fn check_turbine_worker(worker: &Bound) -> Result<()> {
    check_elf_worker(worker)?;
    // This flag checks the activation path inside the worker. Its evidence
    // uses the existing frozen Bank packet, without extending the wire.
    check_packet(worker, TURBINE_PROBE, wire::Observation::freeze_probe())
}

pub(crate) fn check_turbine_loader_worker(worker: &Bound) -> Result<()> {
    check_turbine_loader_packet(worker, TURBINE_LOADER_PROBE)
}

pub(crate) fn check_turbine_return_data_worker(worker: &Bound) -> Result<()> {
    exclude_turbine_loader_worker(worker)?;
    exclude_ed25519_worker(worker)?;
    check_turbine_loader_packet(worker, TURBINE_RETURN_DATA_PROBE)
}

pub(crate) fn check_turbine_ed25519_worker(worker: &Bound) -> Result<()> {
    exclude_turbine_loader_worker(worker)?;
    exclude_turbine_return_data_worker(worker)?;
    exclude_ed25519_worker(worker)?;
    exclude_ed25519_only_worker(worker)?;
    check_turbine_loader_packet(worker, TURBINE_ED25519_PROBE)
}

fn check_turbine_loader_packet(worker: &Bound, probe: &str) -> Result<()> {
    check_elf_worker(worker)?;
    // The E294 experiments have distinct self-checks and the same wire
    // envelope. None may answer for the independent controls.
    for flag in [TURBINE_PROBE, LOADER_PROBE, RETURN_DATA_PROBE] {
        exclude_probe(worker, flag)?;
    }
    check_packet(worker, probe, wire::Observation::loader_probe())
}

pub(crate) fn check_loader_worker(worker: &Bound) -> Result<()> {
    check_elf_worker(worker)?;
    check_packet(worker, LOADER_PROBE, wire::Observation::loader_probe())
}

pub(crate) fn check_return_data_worker(worker: &Bound) -> Result<()> {
    check_elf_worker(worker)?;
    // The return-data build uses a distinct self-check and the same typed
    // loader packet. Only the passive build accepts --probe-worker-loader-v1.
    check_packet(worker, RETURN_DATA_PROBE, wire::Observation::loader_probe())
}

pub(crate) fn exclude_ed25519_only_worker(worker: &Bound) -> Result<()> {
    exclude_probe(worker, ED25519_ONLY_PROBE)
}

pub(crate) fn check_ed25519_only_worker(worker: &Bound) -> Result<()> {
    check_elf_worker(worker)?;
    // The E282 worker shares the passive loader wire format but its
    // feature lookup self-check must be distinct from every sibling.
    for flag in [
        LOADER_PROBE,
        RETURN_DATA_PROBE,
        ED25519_PROBE,
        TURBINE_PROBE,
        TURBINE_LOADER_PROBE,
        TURBINE_RETURN_DATA_PROBE,
    ] {
        exclude_probe(worker, flag)?;
    }
    check_packet(
        worker,
        ED25519_ONLY_PROBE,
        wire::Observation::loader_probe(),
    )
}

pub(crate) fn exclude_ed25519_worker(worker: &Bound) -> Result<()> {
    exclude_probe(worker, ED25519_PROBE)
}

pub(crate) fn exclude_turbine_loader_worker(worker: &Bound) -> Result<()> {
    exclude_probe(worker, TURBINE_LOADER_PROBE)
}

pub(crate) fn exclude_turbine_return_data_worker(worker: &Bound) -> Result<()> {
    exclude_probe(worker, TURBINE_RETURN_DATA_PROBE)
}

pub(crate) fn exclude_turbine_ed25519_worker(worker: &Bound) -> Result<()> {
    exclude_probe(worker, TURBINE_ED25519_PROBE)
}

fn exclude_probe(worker: &Bound, flag: &str) -> Result<()> {
    // Older images ignore unknown flags and exit zero on stdin EOF.
    // A newer control may explicitly reject the flag with exit one.
    let (rx, out, err) = invoke(worker, flag, wire::FD_ENV, &[0, 1])?;
    verify_no_packet(rx, &out, &err, flag)
}

fn verify_no_packet(rx: UnixDatagram, out: &[u8], err: &[u8], flag: &str) -> Result<()> {
    verify_unframed(rx, out, err, flag, b"")
}

fn verify_unframed(
    rx: UnixDatagram,
    out: &[u8],
    err: &[u8],
    flag: &str,
    expected: &[u8],
) -> Result<()> {
    rx.set_nonblocking(true)?;
    ensure!(
        out == expected
            && err.is_empty()
            && matches!(rx.recv(&mut [0; 1]), Err(e) if e.kind() == ErrorKind::WouldBlock),
        "unexpected {flag} worker response"
    );
    Ok(())
}

pub(crate) fn check_ed25519_worker(worker: &Bound) -> Result<()> {
    check_elf_worker(worker)?;
    // This self-check covers both aliases. The return-data-only probe
    // belongs to the independently qualified control image.
    check_packet(worker, ED25519_PROBE, wire::Observation::loader_probe())
}

fn check_packet(worker: &Bound, flag: &str, expected: wire::Observation) -> Result<()> {
    let (rx, out, err) = invoke(worker, flag, wire::FD_ENV, &[0])?;
    verify_packet(rx, &out, &err, expected)
}

fn verify_packet(
    rx: UnixDatagram,
    out: &[u8],
    err: &[u8],
    expected: wire::Observation,
) -> Result<()> {
    ensure!(
        out.is_empty() && err.is_empty(),
        "unexpected worker trace probe output"
    );
    rx.set_nonblocking(true)?;
    let mut buf = [0; wire::MAX_FRAME + 1];
    let n = rx.recv(&mut buf)?;
    ensure!(
        n <= wire::MAX_FRAME
            && expected.valid()
            && serde_json::from_slice::<wire::Observation>(&buf[..n])? == expected
            && matches!(rx.recv(&mut buf), Err(e) if e.kind() == ErrorKind::WouldBlock),
        "invalid worker trace probe"
    );
    Ok(())
}

fn invoke(
    node: &Bound,
    flag: &str,
    env: &str,
    exit_codes: &[i32],
) -> Result<(UnixDatagram, Vec<u8>, Vec<u8>)> {
    let (mut cmd, image) = super::node_command(node)?;
    let (rx, tx) = UnixDatagram::pair()?;
    let (stdout, out) = UnixStream::pair()?;
    let (stderr, err) = UnixStream::pair()?;
    cmd.env_clear()
        .arg(flag)
        .stdin(Stdio::null())
        .stdout(OwnedFd::from(out))
        .stderr(OwnedFd::from(err));
    inherit(&mut cmd, &tx, env)?;
    let deadline = Instant::now() + Duration::from_secs(10);
    let mut child = cmd.spawn()?;
    drop(image);
    drop(cmd);
    drop(tx);
    loop {
        match child.try_wait() {
            Ok(Some(status)) => {
                ensure!(
                    status.code().is_some_and(|code| exit_codes.contains(&code)),
                    "trace probe failed"
                );
                break;
            }
            Ok(None) if Instant::now() < deadline => thread::sleep(Duration::from_millis(10)),
            result => {
                let _ = child.kill();
                child.wait()?;
                result?;
                anyhow::bail!("trace probe timeout");
            }
        }
    }
    Ok((rx, read_reply(stdout)?, read_reply(stderr)?))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::trace::wire::FAILURE_PREFIX;
    use std::io::Write;

    #[test]
    fn check_all_frames_and_independent_failure_copy() -> Result<()> {
        let frames = expected();
        let report = br#"{"schema":"jetstreamer-replay-trace-probe-v1","source_revision":"abc"}"#;
        let mut line = FAILURE_PREFIX.to_vec();
        serde_json::to_writer(&mut line, &frames[8])?;
        line.push(b'\n');
        let run = |sent: &[Frame], rev: &str, stderr: &[u8]| {
            let (rx, tx) = UnixDatagram::pair()?;
            tx.set_nonblocking(true)?;
            for frame in sent {
                tx.send(&serde_json::to_vec(frame)?)?;
            }
            drop(tx);
            verify(rx, rev, report, stderr)
        };
        run(&frames, "abc", &line)?;
        for i in 0..frames.len() {
            let mut changed = frames;
            changed[i].counts.tx_count += 1;
            assert!(run(&changed, "abc", &line).is_err());
        }
        assert!(run(&frames[..8], "abc", &line).is_err());
        assert!(run(&[frames.as_slice(), &frames[..1]].concat(), "abc", &line).is_err());
        assert!(run(&frames, "def", &line).is_err());
        assert!(run(&frames, "abc", b"").is_err());
        assert!(run(&frames, "abc", &[line.as_slice(), &line].concat()).is_err());
        Ok(())
    }

    #[test]
    fn reject_oversize_or_open_probe_streams() -> Result<()> {
        let (reader, writer) = UnixStream::pair()?;
        assert!(read_reply(reader).is_err());
        drop(writer);
        let (reader, mut writer) = UnixStream::pair()?;
        writer.write_all(&[0; 2049])?;
        drop(writer);
        assert!(read_reply(reader).is_err());
        Ok(())
    }

    #[test]
    fn elf_probe_rejects_a_legacy_error_and_a_different_symbol() -> Result<()> {
        let expected = wire::Observation::elf_probe();
        for symbol in [None, Some("aa".repeat(32))] {
            let mut changed = expected.clone();
            let vm = changed.vm.as_mut().unwrap();
            match symbol {
                None => vm.elf = None,
                Some(other) => vm.elf.as_mut().unwrap().symbol_sha256 = Some(other),
            }
            assert!(changed.valid());
            let (rx, tx) = UnixDatagram::pair()?;
            tx.send(&serde_json::to_vec(&changed)?)?;
            assert!(verify_packet(rx, b"", b"", expected.clone()).is_err());
        }
        Ok(())
    }

    #[test]
    fn loader_probe_rejects_missing_evidence_or_another_program() -> Result<()> {
        let expected = wire::Observation::loader_probe();
        for digest in [None, Some("ab".repeat(32))] {
            let mut changed = expected.clone();
            match digest {
                None => changed.loader = None,
                Some(hash) => changed.loader.as_mut().unwrap().program_sha256 = Some(hash),
            }
            assert!(changed.valid());
            let (rx, tx) = UnixDatagram::pair()?;
            tx.send(&serde_json::to_vec(&changed)?)?;
            assert!(verify_packet(rx, b"", b"", expected.clone()).is_err());
        }
        Ok(())
    }

    #[test]
    fn mainnet_worker_requires_exact_profile_and_no_private_packet() -> Result<()> {
        let run = |out: &[u8], err: &[u8], packet: Option<&[u8]>| {
            let (rx, tx) = UnixDatagram::pair()?;
            if let Some(packet) = packet {
                tx.send(packet)?;
            }
            drop(tx);
            verify_unframed(rx, out, err, MAINNET_PROBE, MAINNET_REPLY)
        };
        assert_eq!(MAINNET_PROBE, "--probe-worker-mainnet-features-v1");
        let reply = b"solana-v1.8.11 mainnet-feature-accounts-v1\n";
        run(reply, b"", None)?;
        for other in [
            b"".as_slice(),
            b"solana-v1.8.11 mainnet-feature-accounts-v1",
            b"solana-v1.8.11 mainnet-feature-accounts-v1\r\n",
            b"solana-v1.8.11 mainnet-feature-accounts-v2\n",
            b"solana-v1.8.11 mainnet-feature-accounts-v1\nextra",
        ] {
            assert!(run(other, b"", None).is_err());
        }
        assert!(run(reply, b"log", None).is_err());
        assert!(run(reply, b"", Some(b"")).is_err());
        let packet = serde_json::to_vec(&wire::Observation::probe())?;
        assert!(run(reply, b"", Some(&packet)).is_err());
        Ok(())
    }

    #[test]
    fn mainnet_worker_must_be_silent_on_diagnostic_probes() -> Result<()> {
        assert_eq!(
            MAINNET_REJECTIONS,
            [
                "--probe-worker-trace-v1",
                "--probe-worker-elf-v1",
                "--probe-worker-turbine-v1",
                "--probe-worker-boundary-v1",
                "--probe-worker-freeze-v1",
                "--probe-worker-loader-v1",
                "--probe-worker-return-data-v1",
                "--probe-worker-ed25519-v1",
                "--probe-worker-ed25519-only-v1",
                "--probe-worker-turbine-loader-v1",
                "--probe-worker-turbine-return-data-v1",
                "--probe-worker-turbine-ed25519-v1",
            ]
        );
        for flag in MAINNET_REJECTIONS {
            check_silent_probe(flag)?;
        }
        Ok(())
    }

    #[test]
    fn ed25519_probe_must_be_silent_for_every_prior_worker() -> Result<()> {
        check_silent_probe(ED25519_PROBE)
    }

    #[test]
    fn ed25519_only_probe_must_be_silent_for_every_other_worker() -> Result<()> {
        assert_eq!(ED25519_ONLY_PROBE, "--probe-worker-ed25519-only-v1");
        check_silent_probe(ED25519_ONLY_PROBE)
    }

    #[test]
    fn turbine_loader_probe_must_be_silent_for_every_prior_worker() -> Result<()> {
        check_silent_probe(TURBINE_LOADER_PROBE)
    }

    #[test]
    fn turbine_return_data_probe_must_be_silent_for_every_prior_worker() -> Result<()> {
        check_silent_probe(TURBINE_RETURN_DATA_PROBE)
    }

    #[test]
    fn turbine_ed25519_probe_must_be_silent_for_every_other_worker() -> Result<()> {
        assert_eq!(TURBINE_ED25519_PROBE, "--probe-worker-turbine-ed25519-v1");
        check_silent_probe(TURBINE_ED25519_PROBE)
    }

    fn check_silent_probe(flag: &str) -> Result<()> {
        let run = |packet: Option<&[u8]>, out: &[u8], err: &[u8]| {
            let (rx, tx) = UnixDatagram::pair()?;
            if let Some(bytes) = packet {
                tx.send(bytes)?;
            }
            drop(tx);
            verify_no_packet(rx, out, err, flag)
        };
        let packet = serde_json::to_vec(&wire::Observation::loader_probe())?;
        run(None, b"", b"")?;
        assert!(run(Some(&packet), b"", b"").is_err());
        assert!(run(Some(b""), b"", b"").is_err());
        assert!(run(None, b"reply", b"").is_err());
        assert!(run(None, b"", b"reply").is_err());
        Ok(())
    }

    #[test]
    fn each_worker_probe_requires_one_matching_packet_and_no_other_output() -> Result<()> {
        let packets = [
            wire::Observation::probe(),
            wire::Observation::boundary_probe(),
            wire::Observation::freeze_probe(),
            wire::Observation::elf_probe(),
            wire::Observation::loader_probe(),
        ];
        for (i, expected) in packets.iter().enumerate() {
            let run = |sent: &[wire::Observation], out: &[u8], err: &[u8]| {
                let (rx, tx) = UnixDatagram::pair()?;
                for packet in sent {
                    tx.send(&serde_json::to_vec(packet)?)?;
                }
                drop(tx);
                verify_packet(rx, out, err, expected.clone())
            };
            for (j, packet) in packets.iter().enumerate() {
                assert_eq!(run(std::slice::from_ref(packet), b"", b"").is_ok(), i == j);
            }
            assert!(run(&[], b"", b"").is_err());
            assert!(run(&[expected.clone(), expected.clone()], b"", b"").is_err());
            assert!(run(std::slice::from_ref(expected), b"x", b"").is_err());
            assert!(run(std::slice::from_ref(expected), b"", b"x").is_err());
        }
        Ok(())
    }
}
