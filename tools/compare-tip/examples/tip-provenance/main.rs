//! Compute the expected modern Agave provenance from an independently approved
//! JSON document on stdin. See ../../PROVENANCE.md for the input contract.
mod recipe;

use std::{env, io, process::ExitCode};

fn run() -> recipe::Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let [flag, expected] = args.as_slice() else {
        return Err("usage: tip-provenance --approval-sha256 SHA256 < approved.json".into());
    };
    if flag != "--approval-sha256" {
        return Err("expected --approval-sha256".into());
    }
    println!("{}", recipe::digest(io::stdin().lock(), expected)?);
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("tip-provenance: {error}");
            ExitCode::FAILURE
        }
    }
}
