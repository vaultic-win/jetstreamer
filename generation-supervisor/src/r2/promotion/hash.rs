//! Rehash the local archive once, independently of the uploader's receipts.
use super::{Md5, Sha256};
use anyhow::{Result, anyhow, ensure};
use sha2::{Digest, digest::Output};
use std::{
    io::{ErrorKind, Read},
    sync::mpsc::{Receiver, SyncSender, sync_channel},
    thread,
};

const CHUNK: usize = 256 * 1024;
const BUFFERS: usize = 8;

struct Block {
    bytes: Vec<u8>,
    used: usize,
    end_of_part: bool,
}

#[derive(Debug, PartialEq, Eq)]
pub(super) struct Checksums {
    pub whole: Output<Sha256>,
    pub tags: Output<Md5>,
    pub composite: Output<Sha256>,
}

// The caller retains the open file and is the only reader. A block never
// straddles parts, even when the last part is shorter than one block.
fn feed(
    reader: &mut impl Read,
    mut left: u64,
    part_size: u64,
    free: &Receiver<Block>,
    input: SyncSender<Block>,
    guard: &mut dyn FnMut() -> Result<()>,
) -> Result<()> {
    while left > 0 {
        let mut remaining = left.min(part_size);
        left -= remaining;
        while remaining > 0 {
            let mut block = free.recv()?;
            block.used = remaining.min(CHUNK as u64) as usize;
            // read_exact can retry short or interrupted reads internally.
            // Poll before every attempt, including retries on the same block.
            let mut pending = &mut block.bytes[..block.used];
            while !pending.is_empty() {
                guard()?;
                match reader.read(pending) {
                    Ok(0) => return Err(std::io::Error::from(ErrorKind::UnexpectedEof).into()),
                    Ok(n) => pending = &mut pending[n..],
                    Err(e) if e.kind() == ErrorKind::Interrupted => continue,
                    Err(e) => return Err(e.into()),
                }
            }
            remaining -= block.used as u64;
            block.end_of_part = remaining == 0;
            input
                .send(block)
                .map_err(|_| anyhow!("archive hash worker stopped"))?;
        }
    }
    Ok(())
}

fn compute<D: Digest + Default>(
    input: Receiver<Block>,
    output: SyncSender<Block>,
    multipart: bool,
) -> Result<Output<D>> {
    let mut total = D::new();
    let mut part = D::new();
    for block in input {
        let bytes = &block.bytes[..block.used];
        if multipart {
            part.update(bytes);
            if block.end_of_part {
                total.update(std::mem::take(&mut part).finalize());
            }
        } else {
            total.update(bytes);
        }
        output
            .send(block)
            .map_err(|_| anyhow!("archive hash worker stopped"))?;
    }
    Ok(total.finalize())
}

pub(super) fn archive(
    reader: &mut impl Read,
    length: u64,
    part_size: u64,
    guard: &mut dyn FnMut() -> Result<()>,
) -> Result<Checksums> {
    ensure!(length > 0 && part_size > 0, "empty archive or part");
    thread::scope(|scope| {
        // Move eight buffers (2 MiB total) around one FIFO ring. Each digest
        // sees every byte in order, working concurrently on successive blocks.
        // The return queue can hold the entire pool while the caller joins.
        let (recycle, free) = sync_channel(BUFFERS);
        let (input, whole_rx) = sync_channel(BUFFERS);
        let (tags_tx, tags_rx) = sync_channel(BUFFERS);
        let (parts_tx, parts_rx) = sync_channel(BUFFERS);
        for _ in 0..BUFFERS {
            recycle.send(Block {
                bytes: vec![0; CHUNK],
                used: 0,
                end_of_part: false,
            })?;
        }
        let worker = || thread::Builder::new().stack_size(512 * 1024);
        let whole =
            worker().spawn_scoped(scope, move || compute::<Sha256>(whole_rx, tags_tx, false))?;
        let tags = worker().spawn_scoped(scope, move || compute::<Md5>(tags_rx, parts_tx, true))?;
        let composite =
            worker().spawn_scoped(scope, move || compute::<Sha256>(parts_rx, recycle, true))?;

        // Dropping the input on EOF or error drains all stages. Join all three
        // before propagating the guard, I/O or worker failure.
        let read = feed(reader, length, part_size, &free, input, guard);
        let whole = whole.join();
        let tags = tags.join();
        let composite = composite.join();
        read?;
        let sums = Checksums {
            whole: whole.map_err(|_| anyhow!("archive SHA-256 worker panicked"))??,
            tags: tags.map_err(|_| anyhow!("archive MD5 worker panicked"))??,
            composite: composite.map_err(|_| anyhow!("archive part SHA-256 worker panicked"))??,
        };
        guard()?;
        Ok(sums)
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Cursor;

    fn serial(bytes: &[u8], part_size: usize) -> Checksums {
        let mut tags = Md5::new();
        let mut composite = Sha256::new();
        for part in bytes.chunks(part_size) {
            tags.update(Md5::digest(part));
            composite.update(Sha256::digest(part));
        }
        Checksums {
            whole: Sha256::digest(bytes),
            tags: tags.finalize(),
            composite: composite.finalize(),
        }
    }

    #[test]
    fn parallel_matches_serial_for_exact_short_and_unaligned_parts() -> Result<()> {
        let bytes = (0..=CHUNK * (BUFFERS + 2))
            .map(|i| ((i * 113 + i / 17) % 251) as u8)
            .collect::<Vec<_>>();
        for (length, part_size) in [
            (1, 1),
            (257, 13),
            (2 * CHUNK, CHUNK),
            (bytes.len() - 1, 2 * CHUNK),
            (bytes.len(), 2 * CHUNK),
            (bytes.len(), CHUNK + 7),
        ] {
            let mut file = Cursor::new(&bytes);
            let hashes = archive(&mut file, length as u64, part_size as u64, &mut || Ok(()))?;
            assert_eq!(hashes, serial(&bytes[..length], part_size));
            assert_eq!(file.position(), length as u64);
        }
        Ok(())
    }

    #[test]
    fn maximum_part_size_keeps_reads_bounded_and_accepts_short_reads() -> Result<()> {
        struct Short<'a>(&'a [u8]);
        impl Read for Short<'_> {
            fn read(&mut self, dst: &mut [u8]) -> std::io::Result<usize> {
                assert!(dst.len() <= CHUNK);
                let n = dst.len().min(509);
                self.0.read(&mut dst[..n])
            }
        }
        let bytes = vec![53; CHUNK + 1];
        let mut stream = Short(&bytes);
        let hashes = archive(&mut stream, bytes.len() as u64, 5u64 << 30, &mut || Ok(()))?;
        assert_eq!(hashes, serial(&bytes, bytes.len()));
        assert!(stream.0.is_empty());
        Ok(())
    }

    #[test]
    fn guard_stops_before_reads_after_buffer_reuse_and_at_eof() {
        let bytes = vec![7; CHUNK * (BUFFERS + 1) + 1];
        let len = bytes.len() as u64;
        for (stop, consumed) in [
            (1, 0),
            (BUFFERS + 1, (CHUNK * BUFFERS) as u64),
            (BUFFERS + 3, len),
        ] {
            let mut reader = Cursor::new(&bytes);
            let mut polls = 0;
            let error = archive(&mut reader, len, len, &mut || {
                polls += 1;
                ensure!(polls != stop, "archive guard stopped");
                Ok(())
            })
            .unwrap_err();
            assert_eq!(error.to_string(), "archive guard stopped");
            assert_eq!(polls, stop);
            assert_eq!(reader.position(), consumed);
        }
    }

    #[test]
    fn guard_runs_before_each_interrupted_or_short_read_retry() -> Result<()> {
        struct Partial(usize);
        impl Read for Partial {
            fn read(&mut self, dst: &mut [u8]) -> std::io::Result<usize> {
                self.0 += 1;
                if self.0 == 1 {
                    return Err(ErrorKind::Interrupted.into());
                }
                dst[0] = self.0 as u8;
                Ok(1)
            }
        }
        let mut input = Partial(0);
        let mut polls = 0;
        let sums = archive(&mut input, 2, 2, &mut || {
            polls += 1;
            Ok(())
        })?;
        assert_eq!(input.0, 3);
        assert_eq!(polls, 4);
        assert_eq!(sums, serial(&[2, 3], 2));
        Ok(())
    }

    #[test]
    fn truncated_input_never_returns_partial_hashes() {
        for size in [0, CHUNK, CHUNK * (BUFFERS + 1) + 7] {
            let mut input = std::io::repeat(0xab).take(size as u64);
            let err =
                archive(&mut input, size as u64 + 1, CHUNK as u64, &mut || Ok(())).unwrap_err();
            assert_eq!(
                err.downcast_ref::<std::io::Error>().unwrap().kind(),
                ErrorKind::UnexpectedEof
            );
        }
        assert!(archive(&mut std::io::empty(), 0, 1, &mut || Ok(())).is_err());
        assert!(archive(&mut std::io::empty(), 1, 0, &mut || Ok(())).is_err());
    }
}
