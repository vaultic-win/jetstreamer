//! Bind the optimized worker before either waiting on or consuming the replay barrier.
use super::route::ALIAS;
use std::os::unix::fs::MetadataExt;
use std::{fs, io, path::Path, process::Command};

const CANDIDATE: &str = env!("HORIZON166_CAPTURE_WORKER_SHA256");
const REJECTED_WORKER: &str = "cf5fa883df75b23de82af52dc0e90c013f8e83397b445027e510a1137decc819";

fn expected_sha(value: &str) -> bool {
    value.len() == 64
        && value != REJECTED_WORKER
        && value.bytes().any(|byte| byte != b'0')
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

pub(super) fn verify_worker() -> io::Result<()> {
    verify(
        Path::new(ALIAS).join("historical-worker-v1-5-6").as_path(),
        CANDIDATE,
    )
}

fn verify(path: &Path, expected: &str) -> io::Result<()> {
    if !expected_sha(expected) || path.canonicalize()? != path {
        return Err(io::Error::other("unqualified epoch 166 capture worker"));
    }
    let m = path.symlink_metadata()?;
    if !m.is_file() || m.uid() != 0 || m.gid() != 0 || m.nlink() != 1 || m.mode() & 0o7777 != 0o555
    {
        return Err(io::Error::other("unsealed epoch 166 capture worker"));
    }
    let identity = |m: &fs::Metadata| (m.dev(), m.ino(), m.len(), m.ctime(), m.ctime_nsec());
    let output = Command::new("/usr/bin/sha256sum")
        .arg("--")
        .arg(path)
        .output()?;
    if !output.status.success()
        || std::str::from_utf8(&output.stdout)
            .ok()
            .and_then(|s| s.split_whitespace().next())
            != Some(expected)
        || identity(&m) != identity(&path.symlink_metadata()?)
    {
        return Err(io::Error::other("epoch 166 capture worker digest changed"));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn refuses_legacy_zero_and_malformed_worker_pins() {
        assert!(!expected_sha(REJECTED_WORKER));
        assert!(!expected_sha(&"0".repeat(64)));
        assert!(!expected_sha(&"g".repeat(64)));
        assert!(!expected_sha(&"1".repeat(63)));
        assert!(expected_sha(&"1".repeat(64)));
    }
}
