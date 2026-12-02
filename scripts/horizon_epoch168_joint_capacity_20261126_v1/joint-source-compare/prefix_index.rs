use std::{fs::File, io, os::unix::fs::MetadataExt};

mod assembly_sources;
#[path = "../../horizon_epoch167_checkpoint_recovery/selected_prefix.rs"]
mod epoch167;
#[path = "../../horizon_epoch167_checkpoint_recovery/assembly.rs"]
mod epoch167_assembly;
#[path = "../../horizon_epoch170_checkpoint_suffix/selected_prefix.rs"]
mod epoch170;
#[path = "../../horizon_epoch170_checkpoint_suffix/stopped_middle170.rs"]
mod stopped_middle170;
#[path = "../../horizon_epoch170_checkpoint_suffix/mixed_assembly170.rs"]
mod mixed_assembly170;
mod joint_compare;
mod selected_prefix;
mod prefix_view;
use prefix_view::PrefixView;

const FIRST: u64 = 72_576_000;
const END: u64 = 72_998_912;
const BYTES: u64 = 119_320_128_606;
const INPUT: &str = "/home/sol/.jetstreamer-private/epoch168-standard-lane-20261109-v1/full-metered-20261121-v1/cold-retry4-20261123/private/destination-ab320aeb1bd39ca9218ae95ef9e9b04e92f493e106c9a0e0b70582f6f568f51e/work/root-cohort-168-168/run-916123-1795399774038214572/archives/epoch-168.jet";

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

fn original_identity(file: &File) -> io::Result<()> {
    let m = file.metadata()?;
    if !m.is_file()
        || m.dev() != 64512
        || m.ino() != 103481863
        || m.len() != BYTES
        || (m.mtime(), m.mtime_nsec()) != (1795618061, 268866362)
        || (m.ctime(), m.ctime_nsec()) != (1795618061, 268866362)
        || m.nlink() != 1
    {
        return Err(invalid(
            "observed source differs from the closed retry4 file",
        ));
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let argv: Vec<_> = std::env::args().skip(1).collect();
    match argv.as_slice() {
        [selector, sha256] if selector == "--compare-joint" => joint_compare::run(sha256),
        [mode, plan, sha] if mode=="--assemble-epoch167-private" => epoch167_assembly::assemble(plan,sha),
        [mode, plan, sha] if mode=="--qualify-epoch167-assembly" => epoch167_assembly::qualify(plan, sha),
        [selector] if selector == "--inspect-epoch167-assembly" => epoch167_assembly::inspect(),
        [selector] if selector == "--inspect-epoch170-prefix-seam" => epoch170::inspect(),
        [selector] if selector == "--select-epoch170-prefix" => epoch170::run(),
        [selector] if selector == "--select-epoch170-stopped-middle" => stopped_middle170::run(),
        [mode, plan, sha] if mode == "--check-epoch170-mixed-sources" => mixed_assembly170::check(plan, sha),
        [mode, fit, sha] if mode == "--assemble-epoch170-private" => mixed_assembly170::assemble(fit, sha),
        [selector] if selector == "--select-epoch167-prefix" => epoch167::run(),
        [selector] if selector == "--select-retry4-prefix" => selected_prefix::run(),
        [selector] if selector == "--inspect-assembly-layout" => assembly_sources::inspect_layout(),
        [selector, path, sha256] if selector == "--check-assembly-sources" => {
            assembly_sources::run(path, sha256, false)
        }
        [selector, path, sha256] if selector == "--qualify-assembly-sources" => {
            assembly_sources::run(path, sha256, true)
        }
        [selector, path, sha256] if selector == "--check-private-assembly-plan" => {
            assembly_sources::check_plan(path, sha256)
        }
        [selector, path, sha256] if selector == "--assemble-private" => {
            assembly_sources::assemble(path, sha256)
        }
        _ => Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "expected --compare-joint SHA, --select-retry4-prefix, --select-epoch167-prefix, --inspect-epoch170-prefix-seam, --select-epoch170-prefix, --select-epoch170-stopped-middle, --check-epoch170-mixed-sources PLAN SHA, --assemble-epoch170-private FIT SHA, or --check-assembly-sources/--qualify-assembly-sources LINEAGE SHA, or --check-private-assembly-plan/--assemble-private PLAN SHA",
        )
        .into()),
    }
}
