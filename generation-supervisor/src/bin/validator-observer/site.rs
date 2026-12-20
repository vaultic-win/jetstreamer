//! Bind the space measurement to the same mounted filesystem on every sample.
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use std::{
    fs::{self, File},
    os::{
        fd::AsRawFd,
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    path::PathBuf,
};

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Site {
    pub path: PathBuf,
    pub inode: u64,
    pub device: u64,
    pub mount_id: u64,
    pub dm_uuid: String,
    pub floor_bytes: u64,
}

impl Site {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.path.is_absolute()
                && self.inode > 0
                && self.device > 0
                && self.mount_id > 0
                && !self.dm_uuid.is_empty()
                && self.dm_uuid.len() <= 128
                && self
                    .dm_uuid
                    .bytes()
                    .all(|c| c.is_ascii_alphanumeric() || c == b'-'),
            "invalid mapper binding"
        );
        ensure!(
            self.floor_bytes >= 768 << 30,
            "disk reserve below host policy"
        );
        Ok(())
    }

    pub fn check(&self) -> Result<u64> {
        ensure!(
            fs::canonicalize(&self.path)? == self.path,
            "noncanonical site"
        );
        let file = File::options()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(&self.path)?;
        let metadata = file.metadata()?;
        let fd = file.as_raw_fd();
        let info = fs::read_to_string(format!("/proc/self/fdinfo/{fd}"))?;
        ensure!(
            metadata.dev() == self.device
                && metadata.ino() == self.inode
                && metadata.uid() == 0
                && metadata.gid() == 0
                && metadata.mode() == 0o040755
                && mount_id(&info)? == self.mount_id,
            "site identity changed"
        );
        let uuid = format!(
            "/sys/dev/block/{}:{}/dm/uuid",
            libc::major(self.device),
            libc::minor(self.device)
        );
        ensure!(
            fs::read_to_string(uuid)?.trim_end() == self.dm_uuid,
            "mapper identity changed"
        );

        let mut stats = std::mem::MaybeUninit::uninit();
        // SAFETY: file owns fd for the call. Read the structure only on success.
        let stats = unsafe {
            if libc::fstatvfs(fd, stats.as_mut_ptr()) != 0 {
                return Err(std::io::Error::last_os_error().into());
            }
            stats.assume_init()
        };
        ensure!(stats.f_flag & libc::ST_RDONLY == 0, "mapper is read-only");
        check_space(stats.f_bavail, stats.f_frsize, self.floor_bytes)
    }
}

fn mount_id(info: &str) -> Result<u64> {
    let mut ids = info.lines().filter_map(|row| row.strip_prefix("mnt_id:"));
    let id = ids.next().context("missing mount ID")?.trim().parse()?;
    ensure!(ids.next().is_none(), "ambiguous mount ID");
    Ok(id)
}

fn check_space(blocks: u64, size: u64, floor: u64) -> Result<u64> {
    let free = blocks
        .checked_mul(size)
        .context("invalid available blocks")?;
    ensure!(
        free > floor,
        "mapper available {free} bytes at or below reserve {floor}"
    );
    Ok(free)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_unavailable_and_ambiguous_mounts() {
        assert_eq!(mount_id("pos: 0\nmnt_id:\t125\nino: 4").unwrap(), 125);
        for text in ["", "mnt_id: 1\nmnt_id: 2", "mnt_id: -1", "mnt_id:"] {
            assert!(mount_id(text).is_err());
        }
    }

    #[test]
    fn no_credit_at_floor_or_overflow() {
        assert_eq!(check_space(2, 4096, 8191).unwrap(), 8192);
        assert!(check_space(2, 4096, 8192).is_err());
        assert!(check_space(2, u64::MAX, 0).is_err());
    }
}
