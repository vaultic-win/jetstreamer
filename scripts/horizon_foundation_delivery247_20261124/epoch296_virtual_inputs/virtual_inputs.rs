mod assembly;
#[path = "../../../tools/horizon266-dense-prefix/src/original_view.rs"]
mod original_view;
mod restored_prefix;
mod selected_prefix;

use jetstreamer_horizon::archive::{ArchiveProvenance, ArchiveReader};
use serde_json::json;
use std::{
    env,
    fs::{File, OpenOptions},
    io::{self, Read, Seek, SeekFrom},
    os::fd::FromRawFd,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

fn ensure(valid: bool, message: &'static str) -> io::Result<()> {
    if valid { Ok(()) } else { Err(invalid(message)) }
}

struct Selection {
    source_sha: &'static str,
    first: u64,
    last: u64,
    terminal_hash: &'static str,
    raw_start: Option<u64>,
    raw_next: Option<u64>,
}

fn verify(
    source: &mut (impl Read + Seek),
    selection: Selection,
    physical_bytes: u64,
) -> Result<serde_json::Value> {
    use selected_prefix::{Selected, boundaries, cut, hashes, hex, semantic_read};
    let end = selection.last + 1;
    let (header, provenance, entries) = {
        let reader = ArchiveReader::open(&mut *source)?;
        let header = reader.header().clone();
        ensure(
            header.epoch == 296 && header.slot_start == selection.first,
            "foreign epoch 296 source range",
        )?;
        let metadata = reader
            .provenance()?
            .ok_or_else(|| invalid("missing runtime provenance"))?;
        let entries = reader
            .bucket_index()
            .iter()
            .copied()
            .take_while(|row| row.first_slot < end)
            .collect::<Vec<_>>();
        (header, metadata, entries)
    };
    let ArchiveProvenance::V2(worker) = &provenance else {
        return Err(invalid("single runtime provenance required").into());
    };
    let layout = cut(source, &header, provenance.clone(), &entries, end)?;
    boundaries(source, &header, &entries, &layout, end)?;
    let indexed_bytes = source.seek(SeekFrom::End(0))?;
    let extent_to_hash = if physical_bytes == 0 {
        indexed_bytes
    } else {
        ensure(
            indexed_bytes > physical_bytes,
            "footerless source could not be given an index",
        )?;
        physical_bytes
    };
    // The source digest covers only the physical bytes, while the selected
    // digest includes the regenerated boundaries and footer. Both use the same
    // sequential reads of the original bytes.
    let (body_sha, selected_sha) = hashes(source, &layout, extent_to_hash)?;
    ensure(
        hex(&body_sha) == selection.source_sha,
        "source archive SHA-256 differs",
    )?;
    let selected = semantic_read(Selected::new(&mut *source, &layout), end)?;
    let terminal = bs58::encode(selected.last_hash).into_string();
    ensure(
        selected.last_block == Some(selection.last) && terminal == selection.terminal_hash,
        "virtual selector changed the finalized cut",
    )?;
    if let Some(start) = selection.raw_start {
        ensure(
            selected.first_raw == Some(start),
            "raw start differs from independent selection",
        )?;
    }
    if let Some(next) = selection.raw_next {
        ensure(
            selected.next_raw == Some(next),
            "raw end differs from independent selection",
        )?;
    }
    Ok(json!({
        "schema":"foundation-epoch296-virtual-assembly-source-v1",
        "epoch":296,"first":selection.first,"last":selection.last,"last_blockhash":terminal,
        "source_sha256":selection.source_sha,"indexed_bytes":indexed_bytes,
        "virtual_sha256":hex(&selected_sha),"virtual_bytes":layout.len(),
        "worker_sha256":hex(&worker.worker_executable_sha256),
        "semantic_sha256":hex(&selected.semantic),"raw_start":selected.first_raw,
        "raw_end_exclusive":selected.next_raw,"archive_bytes_written":0,"publication_authorized":false
    }))
}

fn stamp(meta: &std::fs::Metadata) -> (u64, u64, u64, i64, i64, i64, i64) {
    (
        meta.dev(),
        meta.ino(),
        meta.len(),
        meta.mtime(),
        meta.mtime_nsec(),
        meta.ctime(),
        meta.ctime_nsec(),
    )
}

fn verify_prefix(file: &File) -> Result<serde_json::Value> {
    let start = file.metadata()?;
    let extent = original_view::RetainedExtent {
        epoch: 296,
        first: 127_872_000,
        declared: 432_000,
        width: 128,
        buckets: 1_849,
        bytes: 113_854_038_222,
    };
    ensure(
        start.len() == extent.bytes && start.is_file(),
        "unexpected prefix descriptor identity",
    )?;
    let expected = "a9b0e1361ee33a8dcef7fc11d5a1f25f2ee810c6790ebedc423d0e3e4a875bc5";
    let index = original_view::derive_for(file, &extent)?;
    let mut input = original_view::open_for(file, &index, extent.bytes)?;
    let proof = verify(
        &mut input,
        Selection {
            source_sha: expected,
            first: 127_872_000,
            last: 128_102_033,
            terminal_hash: "5eWvmTZ2g9vHxpGi2stW1cc8xtAtWPadqzA3ZXEvLyAJ",
            raw_start: None,
            raw_next: None,
        },
        extent.bytes,
    )?;
    ensure(
        stamp(&file.metadata()?) == stamp(&start),
        "retained prefix descriptor changed",
    )?;
    Ok(proof)
}

fn main() -> Result<()> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    if let [mode, drain, sha256] = args.as_slice()
        && mode == "prepare-v4"
    {
        return assembly::prepare(drain, sha256);
    }
    if let [mode, admission, sha256] = args.as_slice()
        && mode == "assemble-v4"
    {
        return assembly::assemble(admission, sha256);
    }
    if args == ["verify-restored-prefix"] {
        return restored_prefix::run();
    }
    let proof = match args.as_slice() {
        [mode, path] if mode == "tail" => {
            let path = Path::new(path);
            let mut file = OpenOptions::new()
                .read(true)
                .custom_flags(libc::O_NOFOLLOW)
                .open(path)?;
            let identity = file.metadata()?;
            ensure(
                identity.len() == 4_871_203_409,
                "terminal archive length differs",
            )?;
            let proof = verify(
                &mut file,
                Selection {
                    source_sha: "fe5c2cff5221182a3da88e5d2d4f88298c4d1d3518c91d98fd6332b024fd4d2b",
                    first: 128_301_970,
                    last: 128_303_999,
                    terminal_hash: "DPRHDp8SxYtCocE4hci9FVbCFmpioa8yfYgM44BXMQB6",
                    raw_start: Some(263_616_600_105),
                    raw_next: Some(263_627_393_812),
                },
                0,
            )?;
            ensure(
                stamp(&file.metadata()?) == stamp(&identity)
                    && stamp(&path.symlink_metadata()?) == stamp(&identity),
                "terminal archive identity changed",
            )?;
            proof
        }
        [mode, fd] if mode == "prefix-fd" => {
            let fd: i32 = fd.parse()?;
            ensure(
                fd > 2
                    && unsafe { libc::fcntl(fd, libc::F_GETFL) } & libc::O_ACCMODE
                        == libc::O_RDONLY,
                "prefix descriptor must be read only",
            )?;
            let file = unsafe { File::from_raw_fd(fd) };
            verify_prefix(&file)?
        }
        _ => {
            return Err(
                invalid("expected tail PATH, prefix-fd FD, or verify-restored-prefix").into(),
            );
        }
    };
    println!("{proof}");
    Ok(())
}
