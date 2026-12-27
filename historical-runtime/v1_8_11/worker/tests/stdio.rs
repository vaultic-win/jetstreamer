use jetstreamer_historical_protocol::{
    read_frame, write_frame, BackendQualification, Request, RequestBody, Response, ResponseBody,
    PROTOCOL_VERSION,
};
use std::{
    io,
    os::unix::net::UnixDatagram,
    process::{Command, Stdio},
};

fn worker_path() -> io::Result<std::path::PathBuf> {
    // This historical Cargo predates the compile-time CARGO_BIN_EXE_* variable
    // used by newer workspaces. Integration tests live in target/debug/deps;
    // Cargo still builds the package binary next to that directory.
    let mut executable = std::env::current_exe()?;
    executable.pop();
    if executable.ends_with("deps") {
        executable.pop();
    }
    executable.push("jetstreamer-historical-worker-v1-8-11");
    Ok(executable)
}

#[test]
fn worker_remains_alive_across_framed_requests() -> io::Result<()> {
    let mut child = Command::new(worker_path()?)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let mut input = child.stdout.take().unwrap();
    let mut output = child.stdin.take().unwrap();

    write_frame(
        &mut output,
        &Request {
            id: 1,
            body: RequestBody::Hello {
                protocol_version: PROTOCOL_VERSION,
            },
        },
    )?;
    let response: Response = read_frame(&mut input)?.unwrap();
    match response.body {
        ResponseBody::Handshake(handshake) => {
            assert_eq!(handshake.backend_id, "solana-v1.8.11");
            assert_eq!(handshake.qualification, BackendQualification::Candidate);
        }
        other => panic!("unexpected handshake response: {:?}", other),
    }

    write_frame(
        &mut output,
        &Request {
            id: 2,
            body: RequestBody::Ping,
        },
    )?;
    let response: Response = read_frame(&mut input)?.unwrap();
    assert_eq!(response.request_id, 2);
    assert_eq!(response.body, ResponseBody::Pong);

    write_frame(
        &mut output,
        &Request {
            id: 3,
            body: RequestBody::Shutdown,
        },
    )?;
    let response: Response = read_frame(&mut input)?.unwrap();
    assert_eq!(response.body, ResponseBody::ShuttingDown);
    drop(output);
    assert!(child.wait()?.success());
    Ok(())
}

#[cfg(any(
    feature = "passive-loader-observer",
    feature = "turbine-only-observer",
    feature = "epoch271-boundary-trace"
))]
#[test]
fn probe_requires_an_exact_invocation_and_emits_one_private_datagram() -> io::Result<()> {
    let packet = probe("--probe-worker-trace-v1")?;
    assert_eq!(packet["error"], "ProgramFailedToComplete");
    assert_eq!(packet["vm"]["kind"], "ExceededMaxInstructions");
    assert!(packet["vm"].get("elf").is_none());
    Ok(())
}

#[cfg(any(
    feature = "passive-loader-observer",
    feature = "turbine-only-observer",
    feature = "epoch271-boundary-trace"
))]
#[test]
fn elf_probe_keeps_dump_positions_separate_from_execution_pc() -> io::Result<()> {
    let packet = probe("--probe-worker-elf-v1")?;
    assert_eq!(packet["error"], "ProgramFailedToComplete");
    assert_eq!(packet["vm"]["kind"], "ElfError");
    assert!(packet["vm"]["pc"].is_null());
    assert_eq!(
        packet["vm"]["elf"],
        serde_json::json!({
            "kind": "UnresolvedSymbol",
            "instruction": 37,
            "file_offset": 64,
            "symbol_sha256": "0b".repeat(32)
        })
    );
    Ok(())
}

#[cfg(feature = "passive-loader-observer")]
#[test]
fn loader_probe_sends_one_validation_failure_without_a_vm() -> io::Result<()> {
    let loader = "--probe-worker-loader-v1";
    let turbine_loader = "--probe-worker-turbine-loader-v1";
    let turbine_return_data = "--probe-worker-turbine-return-data-v1";
    let turbine_ed25519 = "--probe-worker-turbine-ed25519-v1";
    let return_data = "--probe-worker-return-data-v1";
    let ed25519 = "--probe-worker-ed25519-v1";
    let ed25519_only = "--probe-worker-ed25519-only-v1";
    let selected = if cfg!(feature = "turbine-loader-observer") {
        turbine_loader
    } else if cfg!(feature = "turbine-return-data-observer") {
        turbine_return_data
    } else if cfg!(feature = "turbine-ed25519-observer") {
        turbine_ed25519
    } else if cfg!(feature = "ed25519-observer") {
        ed25519
    } else if cfg!(feature = "ed25519-only-observer") {
        ed25519_only
    } else if cfg!(feature = "return-data-observer") {
        return_data
    } else {
        loader
    };
    let packet = probe(selected)?;
    assert!(probe("--probe-worker-boundary-v1")?["vote"]["boundary"].is_object());
    assert!(probe("--probe-worker-freeze-v1")?["vote"]["boundary"]["freeze"].is_object());
    for &other in &[
        loader,
        turbine_loader,
        turbine_return_data,
        turbine_ed25519,
        return_data,
        ed25519,
        ed25519_only,
    ] {
        if selected != other {
            rejected_probe(other, false)?;
        }
    }
    rejected_probe("--probe-worker-turbine-v1", true)?;
    assert_eq!(packet["error"], "InvalidAccountData");
    assert_eq!(packet["account_count"], 8);
    assert_eq!(
        packet["program_id"],
        "02a8f6914e88a1b0e210153ef763ae2b00c2b93d16c124d2c0537a1004800000"
    );
    assert!(packet["vm"].is_null());
    assert_eq!(
        packet["loader"],
        serde_json::json!({
            "step": "FromElf",
            "max_data_len": 2048,
            "program_len": 1024,
            "program_sha256": "0c".repeat(32),
            "flags": {
                "reject_unresolved_syscalls": true,
                "reject_section_virtual_address_file_offset_mismatch": true,
                "verify_mul64_imm_nonzero": false,
                "verify_shift32_imm": true,
                "reject_all_writable_sections": true
            },
            "elf": {
                "kind": "UnresolvedSymbol",
                "instruction": 37,
                "file_offset": 64,
                "symbol_sha256": "0b".repeat(32)
            }
        })
    );
    Ok(())
}

#[cfg(all(
    not(feature = "passive-loader-observer"),
    any(feature = "turbine-only-observer", feature = "epoch271-boundary-trace")
))]
#[test]
fn turbine_probe_reuses_the_freeze_packet() -> io::Result<()> {
    let packet = probe("--probe-worker-turbine-v1")?;
    assert_eq!(packet, probe("--probe-worker-freeze-v1")?);
    assert!(packet["vote"]["boundary"]["freeze"].is_object());
    rejected_probe("--probe-worker-loader-v1", true)?;
    rejected_probe("--probe-worker-turbine-loader-v1", true)?;
    rejected_probe("--probe-worker-turbine-return-data-v1", true)?;
    rejected_probe("--probe-worker-turbine-ed25519-v1", true)?;
    rejected_probe("--probe-worker-return-data-v1", true)?;
    rejected_probe("--probe-worker-ed25519-v1", true)?;
    rejected_probe("--probe-worker-ed25519-only-v1", true)?;
    Ok(())
}

fn probe_command(flag: &str) -> io::Result<(Command, UnixDatagram, UnixDatagram)> {
    use std::os::unix::{io::AsRawFd, process::CommandExt};

    let (tx, rx) = UnixDatagram::pair()?;
    let fd = tx.as_raw_fd();
    let mut cmd = Command::new(worker_path()?);
    cmd.env_clear()
        .env("JETSTREAMER_WORKER_TRACE_FD", fd.to_string())
        .arg(flag)
        .stdin(Stdio::null());
    // The parent keeps its close-on-exec descriptor. Only the probe child
    // needs to inherit the socket, and fcntl is async-signal-safe.
    unsafe {
        cmd.pre_exec(move || {
            if libc::fcntl(fd, libc::F_SETFD, 0) < 0 {
                return Err(io::Error::last_os_error());
            }
            Ok(())
        });
    }
    rx.set_nonblocking(true)?;
    Ok((cmd, tx, rx))
}

fn rejected_probe(flag: &str, falls_through_to_stdin: bool) -> io::Result<()> {
    let (mut cmd, _tx, rx) = probe_command(flag)?;
    let result = cmd.output()?;
    assert_eq!(
        result.status.code(),
        Some(if falls_through_to_stdin { 0 } else { 1 })
    );
    assert!(result.stdout.is_empty() && result.stderr.is_empty());
    assert_eq!(
        rx.recv(&mut [0; 4097]).unwrap_err().kind(),
        io::ErrorKind::WouldBlock
    );
    Ok(())
}

#[cfg(any(
    feature = "passive-loader-observer",
    feature = "turbine-only-observer",
    feature = "epoch271-boundary-trace"
))]
fn probe(flag: &str) -> io::Result<serde_json::Value> {
    let (mut cmd, _tx, rx) = probe_command(flag)?;
    let result = cmd.output()?;
    assert!(result.status.success());
    assert!(result.stdout.is_empty() && result.stderr.is_empty());
    let mut buf = [0; 4097];
    let n = rx.recv(&mut buf)?;
    assert!(n < buf.len());
    let packet: serde_json::Value = serde_json::from_slice(&buf[..n])?;
    assert_eq!(packet["version"], 1);
    assert_eq!(
        rx.recv(&mut buf).unwrap_err().kind(),
        io::ErrorKind::WouldBlock
    );

    let normal = cmd.arg("extra-argument").output()?;
    assert!(normal.status.success());
    assert!(normal.stdout.is_empty() && normal.stderr.is_empty());
    assert_eq!(
        rx.recv(&mut buf).unwrap_err().kind(),
        io::ErrorKind::WouldBlock
    );
    Ok(packet)
}

#[test]
fn mainnet_probe_identifies_only_the_ordinary_worker() -> io::Result<()> {
    let name = "--probe-worker-mainnet-features-v1";
    if cfg!(any(
        feature = "poh-force-soft",
        any(
            feature = "passive-loader-observer",
            feature = "turbine-only-observer",
            feature = "epoch271-boundary-trace"
        )
    )) {
        return rejected_probe(name, false);
    }
    let (mut cmd, _tx, rx) = probe_command(name)?;
    let result = cmd.output()?;
    assert!(result.status.success() && result.stderr.is_empty());
    assert_eq!(
        result.stdout,
        b"solana-v1.8.11 mainnet-feature-accounts-v1\n"
    );
    let extra = cmd.arg("extra-argument").output()?;
    assert_eq!(extra.status.code(), Some(1));
    assert!(extra.stdout.is_empty() && extra.stderr.is_empty());
    assert_eq!(
        rx.recv(&mut [0; 4097]).unwrap_err().kind(),
        io::ErrorKind::WouldBlock
    );
    Ok(())
}

#[cfg(not(any(
    feature = "passive-loader-observer",
    feature = "turbine-only-observer",
    feature = "epoch271-boundary-trace"
)))]
#[test]
fn ordinary_worker_rejects_every_diagnostic_probe() -> io::Result<()> {
    for mode in &[
        "trace",
        "elf",
        "boundary",
        "freeze",
        "turbine",
        "loader",
        "turbine-loader",
        "turbine-return-data",
        "turbine-ed25519",
        "return-data",
        "ed25519",
        "ed25519-only",
    ] {
        rejected_probe(&format!("--probe-worker-{}-v1", mode), false)?;
    }
    Ok(())
}
