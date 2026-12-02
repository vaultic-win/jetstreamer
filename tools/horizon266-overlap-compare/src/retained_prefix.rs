//! Compare exact, sealed archive prefixes and bind the successful replay invocation.
use super::*;
use std::io::BufReader;

pub(crate) struct Prefix {
    pub epoch: u64,
    pub first: u64,
    pub last: u64,
    pub anchor: &'static str,
    pub blockhash: &'static str,
    pub archive_cap: u64,
}

impl Prefix {
    pub(crate) fn capture(&self, expected: &str, reference: &Value, last: u64) -> Result<Overlap> {
        self.capture_with_boundary(expected, reference, last, None)
    }

    pub(crate) fn capture_with_boundary(
        &self,
        expected: &str,
        reference: &Value,
        last: u64,
        boundary: Option<crate::boundary::AccountHistoryScope>,
    ) -> Result<Overlap> {
        let path = Path::new(expected);
        let sha = reference["sha256"].as_str().context("archive SHA-256")?;
        ensure!(
            reference["path"] == expected && hex(sha, 64),
            "foreign archive"
        );
        let (file, identity) = open(path)?;
        let metadata = file.metadata()?;
        ensure!(
            metadata.uid() == 0
                && metadata.mode() & 0o222 == 0
                && (1..=self.archive_cap).contains(&identity.bytes),
            "archive custody or byte cap differs"
        );
        let mut stream = BufReader::new(&file);
        let mut hash = Sha256::new();
        let mut buffer = vec![0; 1 << 20];
        loop {
            let length = stream.read(&mut buffer)?;
            if length == 0 {
                break;
            }
            hash.update(&buffer[..length]);
        }
        ensure!(
            sha256_hex_string(&hash.finalize().into()) == sha,
            "archive SHA-256 differs"
        );
        stream.rewind()?;
        let mut reader = ArchiveReader::open(stream)?;
        let header = reader.header();
        ensure!(
            header.epoch == self.epoch
                && header.slot_start == self.first
                && header.slot_count == last - self.first + 1,
            "archive bounds differ"
        );
        reader.verify_chain = true;
        let prefix = self.first..self.last + 1;
        let mut comparison = Overlap::new(
            self.epoch,
            prefix.clone(),
            self.anchor,
            Some(self.first..last + 1),
        );
        if let Some(boundary) = boundary {
            ensure!(
                boundary.slot == self.first,
                "boundary must be the first overlap slot"
            );
            comparison.retain_boundary_account_histories(boundary);
        }
        let visited =
            reader.read_slots(prefix.start, prefix.end - prefix.start, &mut comparison)?;
        comparison.validate(visited, true)?;
        ensure!(
            comparison.parent_hash == self.blockhash,
            "overlap checkpoint differs"
        );
        unchanged(path, &file, identity)?;
        Ok(comparison)
    }
}

pub(crate) fn require_pid1_success(
    receipt: &Value,
    path: &str,
    unit: &str,
    invocation: &str,
) -> Result<()> {
    ensure!(receipt["path"] == path, "foreign PID 1 evidence path");
    let pid1_digest = receipt["sha256"].as_str().context("PID 1 receipt digest")?;
    let pid1 = bound_bytes(Path::new(path), pid1_digest, JSON_LIMIT, true)?;
    let events = std::str::from_utf8(&pid1)?
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<Result<Vec<_>, _>>()?;
    ensure!(
        events
            .iter()
            .filter(|row| row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["UNIT"] == unit
                && row["INVOCATION_ID"] == invocation
                && row["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448")
            .count()
            == 1,
        "replay lacks a unique PID 1 success event"
    );
    Ok(())
}
