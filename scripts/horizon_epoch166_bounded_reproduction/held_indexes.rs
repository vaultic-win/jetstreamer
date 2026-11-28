//! Check the projections that the compact-index reader opens under the replay identity.
use std::{
    env, fs,
    io::{self, Read},
    os::unix::fs::MetadataExt,
    path::Path,
    thread,
    time::Duration,
};

const FIXTURE_GROUP: &str = "0::/system.slice/horizon-169-third-held-index-fixture.service";
const INDEXES: [(&str, u64); 3] = [
    ("168/epoch-168-bafyreigrdukjoi2647fzy7dbzbxcqygm54vogb6pbhhjhi6lowooruvnxa-mainnet-slot-to-cid.index", 15_210_704),
    ("169/epoch-169-bafyreibnyugrtsptq5qsj6tdweurgpzl55f75t7ku5r7wpxtia6e7gojbm-mainnet-slot-to-cid.index", 15_250_890),
    ("169/epoch-169-bafyreibnyugrtsptq5qsj6tdweurgpzl55f75t7ku5r7wpxtia6e7gojbm-mainnet-cid-to-offset-and-size.index", 4_322_853_290),
];

fn open_one(path: &Path, length: u64) -> io::Result<fs::File> {
    let named = path.symlink_metadata()?;
    let mut fd = fs::File::open(path)?;
    let actual = fd.metadata()?;
    let mut magic = [0; 8];
    fd.read_exact(&mut magic)?;
    if !named.is_file() || (named.dev(), named.ino()) != (actual.dev(), actual.ino())
        || actual.len() != length || &magic != b"compiszd"
    {
        return Err(io::Error::new(io::ErrorKind::InvalidData, format!("different compact index {}", path.display())));
    }
    Ok(fd)
}

pub(super) fn open(directory: &Path) -> io::Result<Vec<fs::File>> {
    let ledger = directory.join("ledger/compact-indexes");
    INDEXES.iter().map(|(name, bytes)| open_one(&ledger.join(name), *bytes)).collect()
}

// This entry point can only inspect a disposable unit. It exits without reading a release marker.
pub(super) fn fixture(directory: &Path) -> io::Result<()> {
    let me = fs::metadata("/proc/self")?;
    let invocation = env::var("INVOCATION_ID").map_err(io::Error::other)?;
    if fs::read_to_string("/proc/self/cgroup")?.trim() != FIXTURE_GROUP
        || (me.uid(), me.gid()) != (1001, 1003) || !super::invocation_id_is_valid(&invocation)
    {
        return Err(io::Error::other("unexpected epoch 169 index fixture identity"));
    }
    let descriptors = open(directory)?;
    eprintln!("epoch 169 index fixture {invocation} holding {} read-only projections", descriptors.len());
    thread::sleep(Duration::from_secs(12));
    drop(descriptors);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn opened_index_requires_its_header_and_length() {
        let path = std::env::temp_dir().join(format!("held-index-{}", std::process::id()));
        fs::write(&path, b"compiszdv").unwrap();
        assert!(open_one(&path, 9).is_ok());
        assert!(open_one(&path, 8).is_err());
        fs::write(&path, b"foreign!!").unwrap();
        assert!(open_one(&path, 9).is_err());
        fs::remove_file(path).unwrap();
    }
}
