//! Validate the ordered epoch 296 sources and derive the V4 assembly provenance.
//! Opening and sizing the private destination belongs to the separate assembly admission.

use crate::{
    Result, ensure, invalid, original_view,
    restored_prefix::{bound, field, integer, live_holder, stamp},
    selected_prefix::{Layout, Selected, cut, hex},
};
use jetstreamer_horizon::archive::{
    AccountsHashKind, ArchiveProvenance, ArchiveProvenanceV2, ArchiveProvenanceV3,
    ArchiveProvenanceV4, ArchiveReader, BootstrapStateKind, RuntimeHandoffProvenance,
    RuntimeSegmentProvenance, RuntimeStateCheckpoint, StateCommitment, StateCommitmentKind,
    WriteVersionNormalization, encode_archive_provenance,
};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{File, OpenOptions},
    io::{Read, Seek},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
};

const FIRST: u64 = 127_872_000;
const LAST: u64 = 128_303_999;
const CUT: u64 = 128_102_033;
const GENESIS: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const WORKER: &str = "f548675bc4d9a35f21c54c6acfeb67f9ea3c5d8cce76cf1b6abb9d6d92357523";
const STATE: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-selection-v3/drain.json";
const CATALOG_SHA: &str = "d852437940cf8755f080ef4cc6750e0eb41d77910bb35e38e87adf736b235817";
const SEAM_SHA: &str = "622db064bd958ef75106c98f483b040a461c1ebf1b94fc74acf53d491b5d7fc4";

fn digest(text: &str) -> Result<[u8; 32]> {
    ensure(
        text.len() == 64
            && text
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
        "expected a canonical SHA-256",
    )?;
    let mut bytes = [0; 32];
    for (index, byte) in bytes.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&text[index * 2..index * 2 + 2], 16)?;
    }
    Ok(bytes)
}

fn open(path: &Path) -> Result<File> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let md = file.metadata()?;
    ensure(
        md.is_file() && stamp(&md) == stamp(&path.symlink_metadata()?),
        "assembly source identity changed while opening",
    )?;
    Ok(file)
}

fn source_identity(md: &std::fs::Metadata) -> Value {
    let full = stamp(md);
    json!({
        "bytes":md.len(),"device":md.dev(),"inode":md.ino(),
        "mtime_ns":full["mtime_ns"],"ctime_ns":full["ctime_ns"],
    })
}

fn header(source: impl Read + Seek) -> Result<ArchiveProvenanceV2> {
    let reader = ArchiveReader::open(source)?;
    let Some(ArchiveProvenance::V2(metadata)) = reader.provenance()? else {
        return Err(invalid("expected single-runtime V2 source").into());
    };
    ensure(
        reader.header().epoch == 296
            && metadata.base.genesis_hash.to_string() == GENESIS
            && hex(&metadata.worker_executable_sha256) == WORKER
            && metadata.base.bootstrap_state_kind == BootstrapStateKind::SnapshotArchive,
        "foreign epoch 296 assembly header",
    )?;
    Ok(metadata)
}

fn layout(source: &mut (impl Read + Seek), last: u64) -> Result<Layout> {
    let reader = ArchiveReader::open(&mut *source)?;
    let header = reader.header().clone();
    let entries = reader
        .bucket_index()
        .iter()
        .copied()
        .take_while(|entry| entry.first_slot <= last)
        .collect::<Vec<_>>();
    let provenance = reader
        .provenance()?
        .ok_or_else(|| invalid("missing selection provenance"))?;
    Ok(cut(source, &header, provenance, &entries, last + 1)?)
}

fn segment(
    metadata: &ArchiveProvenanceV2,
    first: u64,
    last: u64,
    raw_start: u64,
    raw_end: u64,
    archive_start: u64,
) -> Result<RuntimeSegmentProvenance> {
    let source = &metadata.base;
    ensure(
        first == source.requested_slot_start
            && last >= first
            && last - first < source.requested_slot_count
            && raw_start <= raw_end,
        "assembly segment range differs from source",
    )?;
    Ok(RuntimeSegmentProvenance {
        slot_start: first,
        slot_count: last - first + 1,
        generation_profile: source.generation_profile.clone(),
        runtime_profile: source.runtime_profile.clone(),
        runtime_admission: source.runtime_admission,
        runtime_revision: source.runtime_revision.clone(),
        runtime_toolchain: source.runtime_toolchain.clone(),
        worker_executable_sha256: Some(metadata.worker_executable_sha256),
        write_versions: WriteVersionNormalization {
            worker_start: raw_start,
            worker_end_exclusive: raw_end,
            archive_start,
        },
    })
}

fn checkpoint(row: &Value) -> Result<RuntimeStateCheckpoint> {
    Ok(RuntimeStateCheckpoint {
        slot: integer(row, "slot")?,
        bank_hash: field(row, "bank_hash")?.parse()?,
        accounts_hash_kind: AccountsHashKind::LegacyAccountsHash,
        accounts_hash: field(row, "accounts_hash")?.parse()?,
        last_blockhash: field(row, "last_blockhash")?.parse()?,
        capitalization: integer(row, "capitalization")?,
        transaction_count: integer(row, "transaction_count")?,
        tick_height: integer(row, "tick_height")?,
        slot_complete: row["slot_complete"] == true,
        next_write_version: integer(row, "next_write_version")?,
    })
}

fn check_selection(selection: &Value, first: u64, last: u64, source: &str) -> Result<()> {
    ensure(
        selection["schema"] == "foundation-epoch296-virtual-assembly-source-v1"
            && selection["epoch"] == 296
            && selection["first"] == first
            && selection["last"] == last
            && selection["source_sha256"] == source
            && selection["worker_sha256"] == WORKER
            && selection["archive_bytes_written"] == 0
            && selection["publication_authorized"] == false
            && integer(selection, "virtual_bytes")? > 0
            && digest(field(selection, "virtual_sha256")?)? != [0; 32],
        "assembly selection differs from exact proof",
    )?;
    Ok(())
}

pub(super) fn prepare(path: &str, sha256: &str) -> Result<()> {
    ensure(path == STATE, "expected the exact selector drain")?;
    let drain_ref = json!({"path":path,"sha256":sha256});
    let drain = bound(&drain_ref)?;
    let complete = bound(&drain["completion"])?;
    let admission = bound(&drain["admission"])?;
    let restore = bound(&complete["restored"])?;
    ensure(
        drain["schema"] == "foundation-epoch296-selector-verified-drain-v1"
            && !field(&drain, "pid1_success_cursor")?.is_empty()
            && drain["publication_authorized"] == false
            && complete["schema"] == "foundation-epoch296-long-prefix-selection-completion-v1"
            && complete["verification_invocation"] == drain["verification_invocation"]
            && complete["holder_invocation"] == drain["holder_invocation"]
            && complete["admission"] == drain["admission"]
            && complete["opened"] == drain["opened"]
            && complete["launch"] == drain["launch"]
            && complete["restored"] == admission["restored"]
            && complete["publication_authorized"] == false
            && restore["full_poh_verified"] == true
            && restore["authenticated_ciphertext_and_plaintext_verified"] == true
            && restore["independent_local_reread_verified"] == true,
        "selector has no closed authenticated source",
    )?;
    let catalog_ref = &admission["catalog"];
    ensure(
        catalog_ref["sha256"] == CATALOG_SHA,
        "assembly source catalog differs",
    )?;
    let catalog = bound(catalog_ref)?;
    let seam_ref = &admission["seam"];
    ensure(
        seam_ref["sha256"] == SEAM_SHA,
        "assembly first seam differs",
    )?;
    let seam = bound(seam_ref)?;
    let vote = bound(&seam["finalized_bank_witness"])?;
    let first_checkpoint = &seam["first_suffix_bootstrap"];
    let prefix_proof = &complete["virtual_prefix"];
    check_selection(
        prefix_proof,
        FIRST,
        CUT,
        field(&restore["archive"], "sha256")?,
    )?;
    ensure(
        catalog["schema"] == "foundation-epoch296-assembly-source-segments-v1"
            && catalog["first"] == FIRST
            && catalog["last"] == LAST
            && catalog["canonical_positions"] == LAST - FIRST + 1
            && seam["schema"] == "foundation-epoch296-v4-first-seam-evidence-v1"
            && seam["selection"] == *catalog_ref
            && seam["publication_authorized"] == false
            && vote["checkpoint_slot"] == CUT
            && vote["bank_hash"] == first_checkpoint["bank_hash"]
            && vote["last_blockhash"] == prefix_proof["last_blockhash"]
            && first_checkpoint["last_blockhash"] == prefix_proof["last_blockhash"]
            && prefix_proof["raw_end_exclusive"] == seam["raw_end_exclusive"],
        "assembly first checkpoint is not independently bound",
    )?;
    let holder = bound(&admission["holder"])?;
    let mount = bound(&admission["mount"])?;
    let holder_iid = field(&drain, "holder_invocation")?;
    let host = live_holder(&holder, &mount, holder_iid)?;
    let source_path = host.join("epoch-296-retained-prefix.jet");
    let prefix_file = open(&source_path)?;
    let prefix_stamp = stamp(&prefix_file.metadata()?);
    ensure(
        stamp(&prefix_file.metadata()?) == restore["archive"]["identity"]
            && prefix_stamp == complete["object_identity"],
        "retained physical source identity differs from selector proof",
    )?;
    let extent = original_view::RetainedExtent {
        epoch: 296,
        first: FIRST,
        declared: LAST - FIRST + 1,
        width: 128,
        buckets: 1_849,
        bytes: integer(&restore["archive"], "length")?,
    };
    let index = original_view::derive_for(&prefix_file, &extent)?;
    let mut original = original_view::open_for(&prefix_file, &index, extent.bytes)?;
    let prefix_layout = layout(&mut original, CUT)?;
    let prefix_metadata = header(Selected::new(&mut original, &prefix_layout))?;
    ensure(
        prefix_layout.len() == integer(prefix_proof, "virtual_bytes")?,
        "retained prefix virtual extent changed",
    )?;
    let mut segments = vec![segment(
        &prefix_metadata,
        FIRST,
        CUT,
        integer(prefix_proof, "raw_start")?,
        integer(prefix_proof, "raw_end_exclusive")?,
        0,
    )?];
    let mut predecessor = checkpoint(first_checkpoint)?;
    predecessor.next_write_version = integer(prefix_proof, "raw_end_exclusive")?;
    let mut handoffs = Vec::new();
    let mut sources = vec![json!({
        "raw_archive":restore["archive"],"selection":prefix_proof,
        "holder_invocation":holder_iid,"selector_completion":drain["completion"],
    })];

    let held = catalog["source_segments"]
        .as_array()
        .ok_or_else(|| invalid("missing suffix sources"))?;
    ensure(held.len() == 20, "unexpected number of epoch 296 suffixes")?;
    let tail_build = bound(&catalog["tail_selection"])?;
    let tail = &tail_build["proof"];
    for row in held {
        let first = integer(row, "first")?;
        let last = integer(row, "last")?;
        let archive = &row["archive"];
        let path = Path::new(field(archive, "path")?);
        let mut file = open(path)?;
        let observed = source_identity(&file.metadata()?);
        ensure(
            observed == archive["identity"]
                && path.starts_with("/home/ubuntu/.jetstreamer-private"),
            "exact suffix archive identity changed",
        )?;
        let (metadata, raw_end, proof) = if last == LAST {
            check_selection(tail, first, last, field(archive, "sha256")?)?;
            let clip = layout(&mut file, last)?;
            ensure(
                clip.len() == integer(tail, "virtual_bytes")?
                    && tail["raw_start"] == row["raw_write_versions"]["start"],
                "canonical tail virtual extent changed",
            )?;
            (
                header(Selected::new(&mut file, &clip))?,
                integer(tail, "raw_end_exclusive")?,
                tail.clone(),
            )
        } else {
            ensure(
                last == integer(row, "physical_last")?,
                "unexpected intermediate clipped suffix",
            )?;
            (
                header(&mut file)?,
                integer(&row["raw_write_versions"], "end")?,
                Value::Null,
            )
        };
        let previous = segments
            .last()
            .ok_or_else(|| invalid("missing predecessor segment"))?;
        let archive_start = previous
            .write_versions
            .archive_end_exclusive()
            .ok_or_else(|| invalid("normalized cursor overflow"))?;
        let successor = checkpoint(&row["bootstrap_checkpoint"])?;
        handoffs.push(RuntimeHandoffProvenance {
            boundary_slot: first,
            predecessor,
            successor,
            successor_bootstrap_kind: BootstrapStateKind::SnapshotArchive,
            successor_bootstrap_archive_sha256: digest(field(row, "bootstrap_archive_sha256")?)?,
            successor_bootstrap_write_count: integer(&row["bootstrap_checkpoint"], "write_count")?,
        });
        segments.push(segment(
            &metadata,
            first,
            last,
            integer(&row["raw_write_versions"], "start")?,
            raw_end,
            archive_start,
        )?);
        predecessor = checkpoint(&row["terminal_checkpoint"])?;
        ensure(
            observed == source_identity(&file.metadata()?)
                && observed == source_identity(&path.symlink_metadata()?),
            "suffix changed during preparation",
        )?;
        sources.push(json!({"raw_archive":archive,"selection":proof,"manifest":row["manifest"],
                           "native_terminal":row["native_terminal"],"verification":row["verification"],
                           "verification_drain":row["verification_drain"]}));
    }
    let kickoff = prefix_metadata.base;
    let provenance = ArchiveProvenanceV4 {
        base: ArchiveProvenanceV3 {
            assembly_profile: "jetstreamer-private/epoch296-virtual-ends-v1".into(),
            genesis_hash: kickoff.genesis_hash,
            bootstrap_state_kind: kickoff.bootstrap_state_kind,
            bootstrap_state: StateCommitment {
                slot: kickoff.bootstrap_slot,
                kind: StateCommitmentKind::LegacyAccountsHash,
                hash: kickoff.bootstrap_state_hash,
            },
            requested_slot_start: FIRST,
            requested_slot_count: LAST - FIRST + 1,
            transaction_metadata: kickoff.transaction_metadata,
            runtime_segments: segments,
            handoffs,
        },
    };
    let encoded = encode_archive_provenance(&ArchiveProvenance::V4(provenance))?;
    ensure(
        live_holder(&holder, &mount, holder_iid)? == host
            && stamp(&prefix_file.metadata()?) == prefix_stamp
            && stamp(&source_path.symlink_metadata()?) == prefix_stamp,
        "retained source identity changed during preparation",
    )?;
    println!(
        "{}",
        json!({
            "schema":"foundation-epoch296-v4-assembly-preparation-v1","epoch":296,
            "first":FIRST,"last":LAST,"selector_drain":drain_ref,"catalog":catalog_ref,"first_seam":seam_ref,
            "sources":sources,"final_blockhash":tail["last_blockhash"],
            "provenance_sha256":hex(&Sha256::digest(&encoded)),"provenance_hex":hex(&encoded),
            "archive_bodies_rehashed":false,"assembly_admitted":false,"publication_authorized":false,
        })
    );
    Ok(())
}
