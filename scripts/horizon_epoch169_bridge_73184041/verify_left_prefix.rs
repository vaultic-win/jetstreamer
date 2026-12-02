//! Verify exactly the selected left-hand epoch 169 bridge prefix.
use std::{fs::File, io, os::unix::fs::MetadataExt};

#[path = "../horizon_epoch168_joint_capacity_20261126_v1/joint-source-compare/prefix_view.rs"]
mod prefix_view;
use prefix_view::PrefixView;

#[allow(dead_code)]
#[path = "../horizon_epoch168_joint_capacity_20261126_v1/joint-source-compare/selected_prefix.rs"]
mod selected_prefix;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

const INPUT: &str = "/home/sol/.jetstreamer-private/epoch169-focused-diagnostic-20261117-v1/v158/epoch-169-through-73245218.jet";
const FIRST: u64 = 73_008_000;
const END: u64 = 73_190_528;
const BYTES: u64 = 50_432_191_681;

fn original_identity(file: &File) -> io::Result<()> {
    let metadata = file.metadata()?;
    let identity = (
        metadata.dev(),
        metadata.ino(),
        metadata.len(),
        metadata.mtime(),
        metadata.mtime_nsec(),
        metadata.ctime(),
        metadata.ctime_nsec(),
    );
    let expected = (
        64_512,
        111_756_804,
        BYTES,
        1_795_370_049,
        466_968_460,
        1_795_370_049,
        466_968_460,
    );
    if metadata.is_file() && metadata.nlink() == 1 && identity == expected {
        Ok(())
    } else {
        Err(invalid("retained epoch 169 archive identity changed"))
    }
}

fn main() -> Result<()> {
    if std::env::args_os().len() != 1 {
        return Err(invalid("this verifier takes no arguments").into());
    }
    let scope = selected_prefix::PrefixScope {
        schema: "horizon-epoch169-private-selected-prefix-evidence-v1",
        path: INPUT,
        epoch: 169,
        first: FIRST,
        physical_end: END,
        bytes: BYTES,
        source_sha: "af9f54f33da5d4fed061ab696495a9067c42c76933ebcbad01b72942389a77e4",
        seam: 73_184_041,
        seam_hash: "3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz",
        next_raw: Some(53_841_982_802),
        check_identity: original_identity,
    };
    selected_prefix::verify(&scope)
}
