//! Verify the retained middle span ending at the authenticated short-repair Bank.
use std::{fs::File, io, os::unix::fs::MetadataExt};

#[path = "../horizon_epoch168_joint_capacity_20261126_v1/joint-source-compare/prefix_view.rs"]
mod prefix_view;
use prefix_view::PrefixView;

#[allow(dead_code)]
#[path = "../horizon_epoch168_joint_capacity_20261126_v1/joint-source-compare/selected_prefix.rs"]
mod selected_prefix;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

const INPUT: &str = "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158/epoch-169-through-73238440.jet";
const FIRST: u64 = 73_184_042;
const END: u64 = 73_238_314;
const BYTES: u64 = 14_834_148_507;
const SOURCE_SHA: &str = "ba9ab9cb69019c42bf61e4641ac44ce8b57d6ad0bdc5d1aad2dd474e48056c1c";

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

fn original_identity(file: &File) -> io::Result<()> {
    let meta = file.metadata()?;
    let identity = (
        meta.dev(),
        meta.ino(),
        meta.len(),
        meta.uid(),
        meta.gid(),
        meta.mode() & 0o777,
        meta.mtime(),
        meta.mtime_nsec(),
        meta.ctime(),
        meta.ctime_nsec(),
    );
    let expected = (
        64_512,
        119_490_871,
        BYTES,
        1001,
        1003,
        0o600,
        1_796_266_129,
        727_643_870,
        1_796_266_129,
        727_643_870,
    );
    if meta.is_file() && meta.nlink() == 1 && identity == expected {
        Ok(())
    } else {
        Err(invalid("retained epoch 169 bridge identity changed"))
    }
}

fn main() -> Result<()> {
    if std::env::args_os().len() != 1 {
        return Err(invalid("this verifier takes no arguments").into());
    }
    selected_prefix::verify(&selected_prefix::PrefixScope {
        schema: "horizon-epoch169-private-repair-prefix-evidence-v1",
        path: INPUT,
        epoch: 169,
        first: FIRST,
        physical_end: END,
        bytes: BYTES,
        source_sha: SOURCE_SHA,
        seam: 73_231_504,
        seam_hash: "HSvQHXmWMcawS1qrHNYqGLkU2Ukx7JzJFAJ9T1LB55HW",
        next_raw: None,
        check_identity: original_identity,
    })
}
