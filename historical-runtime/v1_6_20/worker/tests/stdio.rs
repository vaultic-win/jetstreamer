use jetstreamer_historical_protocol::{
    read_frame, write_frame, BackendQualification, Request, RequestBody, Response, ResponseBody,
    PROTOCOL_VERSION,
};
use std::{
    io,
    process::{Command, Stdio},
};

#[test]
fn worker_remains_alive_across_framed_requests() -> io::Result<()> {
    // Cargo may rebuild the package binary with integration-test dependency
    // features. The 98984299 qualifier must exercise the retained production
    // executable, whose digest the build controller checks before and after.
    let executable = if cfg!(feature = "epoch229-hourly-window-98986209-bank98984299") {
        let path = std::env::var_os("JETSTREAMER_WORKER_TEST_EXECUTABLE")
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "missing retained production worker"))?;
        let path = std::path::PathBuf::from(path);
        if !path.is_absolute() || path.canonicalize()? != path || !path.is_file() {
            return Err(io::Error::new(io::ErrorKind::InvalidInput, "invalid retained production worker path"));
        }
        path
    } else {
        // Historical Cargo predates the compile-time CARGO_BIN_EXE variable.
        let mut path = std::env::current_exe()?;
        path.pop();
        if path.ends_with("deps") {
            path.pop();
        }
        path.push("jetstreamer-historical-worker-v1-6-20");
        path
    };
    let mut child = Command::new(&executable)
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
            let expected = if cfg!(feature = "epoch228-called-program-demotion") {
                "solana-v1.6.20-epoch228-called-program-demotion-candidate"
            } else if cfg!(feature = "epoch229-hourly-transaction-demotion") {
                "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate"
            } else if cfg!(feature = "epoch229-called-program-demotion") {
                "solana-v1.6.20-epoch229-called-program-demotion-candidate"
            } else if cfg!(feature = "epoch230-hourly-99641735") {
                "solana-v1.6.20-epoch230-hourly-99641735-candidate"
            } else if cfg!(feature = "epoch230-hourly-transaction-demotion") {
                "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate"
            } else if cfg!(feature = "epoch230-vote-boundary-demotion") {
                "solana-v1.6.20-epoch230-vote-boundary-demotion-candidate"
            } else if cfg!(feature = "epoch230-called-program-demotion") {
                "solana-v1.6.20-epoch230-called-program-demotion-candidate"
            } else if cfg!(feature = "epoch231-checkpoint-continuation") {
                "solana-v1.6.20-epoch231-checkpoint-continuation-candidate"
            } else if cfg!(feature = "epoch231-called-program-demotion") {
                "solana-v1.6.20-epoch231-called-program-demotion-candidate"
            } else {
                "solana-v1.6.20"
            };
            assert_eq!(handshake.backend_id, expected);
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
