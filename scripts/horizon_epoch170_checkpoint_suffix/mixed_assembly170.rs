//! Authenticate the exact 22-span epoch 170 source chain and assemble it privately.
use super::{
    assembly_sources::{
        SourceLayout, checkpoint_at, digest,
        private_assembly::{GuardedOutput, home_floor},
        segment,
    },
    epoch167_assembly::{doc, open},
    epoch170, invalid,
    selected_prefix::{Layout, Selected, hex},
    stopped_middle170,
};
use jetstreamer_horizon::archive::{
    ArchiveProvenance, ArchiveProvenanceV3, ArchiveProvenanceV5, ArchiveReader,
    ArchiveWriterConfig, BootstrapStateKind, RuntimeHandoffProvenance, RuntimeSegmentSource,
    StateCommitment, StateCommitmentKind, encode_archive_provenance,
    merge_mixed_checkpoint_segments,
};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File, OpenOptions},
    io::{self, BufReader, Read, Seek},
    os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};
use tempfile::NamedTempFile;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const FIRST: u64 = 73_440_000;
const END: u64 = 73_872_000;
const BOUNDARIES: [u64; 23] = [
    FIRST, 73_706_461, 73_726_717, 73_746_883, 73_760_368, 73_766_970, 73_773_646, 73_780_398,
    73_787_146, 73_794_080, 73_800_729, 73_807_327, 73_814_095, 73_820_716, 73_827_565, 73_834_370,
    73_841_167, 73_847_916, 73_854_776, 73_861_392, 73_868_048, 73_871_797, END,
];
const OLD_WORKER: &str = "cf5fa883df75b23de82af52dc0e90c013f8e83397b445027e510a1137decc819";
const RESTART_WORKER: &str = "b0219574172b54b251b4f2feda6285ca3b6bee5f2830a0d46e69ee8ea2275541";
const END_BANK: &str = "8KwWYZ5W7vLVPrW9UyLdk8wN7xWTWk5o8Rgq5Rd9U8az";
const END_POH: &str = "8TjaBurKTd1UA9pZ6rToZFAMLH211EnSy61o4ydiQ4ts";
const FINAL: &str = "b36ba08cf806fb28659b806c32af58edba691ec393a7077c5d9714f5621f149e";
const PREFIX: &str = "902294fdf8454fdf6f0addfcb4fdabea32f54f0faf026ca41ccc6a7382de675c";
const CAP: u64 = 128 << 30;
const EVIDENCE: u64 = 64 << 20;
const MEMORY_MAX: u64 = 8 << 30;
const CPU_MICROS: u64 = 1_000_000;
const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const UNIT: &str = "horizon-170-private-mixed-assembly-20261202-v1.service";
const OUTPUT: &str =
    "/home/sol/.jetstreamer-private/epoch170-private-mixed-assembly-20261202-v1/output";

fn require(ok: bool, reason: &'static str) -> io::Result<()> {
    if ok { Ok(()) } else { Err(invalid(reason)) }
}

fn text<'a>(value: &'a Value, key: &str) -> Result<&'a str> {
    value[key]
        .as_str()
        .ok_or_else(|| format!("missing text {key}").into())
}

fn number(value: &Value, key: &str) -> Result<u64> {
    value[key]
        .as_u64()
        .ok_or_else(|| format!("missing number {key}").into())
}

fn bound(value: &Value, uid: u32) -> Result<Value> {
    doc(Path::new(text(value, "path")?), text(value, "sha256")?, uid)
}

fn executable_digest() -> io::Result<String> {
    let mut file = File::open("/proc/self/exe")?;
    let mut sha = Sha256::new();
    let mut buffer = [0u8; 64 * 1024];
    loop {
        let count = file.read(&mut buffer)?;
        if count == 0 {
            return Ok(hex(&sha.finalize()));
        }
        sha.update(&buffer[..count]);
    }
}

fn identity(file: &File) -> io::Result<Value> {
    let m = file.metadata()?;
    Ok(json!([
        m.dev(),
        m.ino(),
        m.len(),
        m.mtime(),
        m.mtime_nsec(),
        m.ctime(),
        m.ctime_nsec()
    ]))
}

fn readonly(file: &File) -> Result<()> {
    let fd = std::os::fd::AsRawFd::as_raw_fd(file);
    let mut buf = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    if unsafe { libc::fstatvfs(fd, buf.as_mut_ptr()) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    require(
        unsafe { buf.assume_init() }.f_flag & libc::ST_RDONLY != 0,
        "archive sources require read-only mount custody",
    )?;
    Ok(())
}

struct Input {
    file: File,
    path: PathBuf,
    identity: Value,
    layout: Option<Layout>,
    sha: [u8; 32],
    terminal: jetstreamer_horizon::archive::RuntimeStateCheckpoint,
    length: u64,
}

trait ReadSeek: Read + Seek {}
impl<T: Read + Seek> ReadSeek for T {}

impl Input {
    fn reader(&self) -> Result<Box<dyn ReadSeek + '_>> {
        let file = self.file.try_clone()?;
        match &self.layout {
            Some(layout) => Ok(Box::new(Selected::new(BufReader::new(file), layout))),
            None => Ok(Box::new(BufReader::new(file))),
        }
    }

    fn unchanged(&self) -> Result<()> {
        require(
            identity(&self.file)? == self.identity
                && identity(&open(&self.path)?)? == self.identity,
            "source changed after independent binding",
        )?;
        Ok(())
    }
}

fn snapshot(row: &Value, bootstrap: &Value) -> Result<[u8; 32]> {
    let reference = &row["snapshot_receipt"];
    let receipt = bound(reference, 0)?;
    let sha = text(row, "snapshot_sha256")?;
    if !receipt["bootstrap"].is_null() {
        require(
            receipt["bootstrap"]["sha256"] == sha
                && (receipt["first"] == row["first"]
                    || receipt["bootstrap_slot"] == bootstrap["slot"]),
            "bootstrap source packet disagrees with interval or snapshot",
        )?;
    } else {
        let evidence_sha = receipt["file"]["sha256"]
            .as_str()
            .or_else(|| receipt["archive_sha256"].as_str())
            .or_else(|| receipt["sha256"].as_str());
        require(
            evidence_sha == Some(sha),
            "bootstrap custody disagrees with snapshot hash",
        )?;
    }
    let value = digest(sha)?;
    require(value != [0; 32], "missing snapshot SHA-256")?;
    Ok(value)
}

fn closed(row: &Value, evidence: &Value) -> Result<()> {
    let pin = &row["manifest"];
    let manifest = bound(pin, 1001)?;
    require(
        manifest["epoch"] == 170
            && manifest["output_slot_start"] == row["first"]
            && number(&manifest, "output_slot_count")?
                == number(row, "last")? - number(row, "first")? + 1
            && manifest["archive_sha256"] == row["sha256"]
            && manifest["terminal"] == row["terminal"]
            && manifest["bootstrap"] == row["bootstrap"]
            && manifest["emitted_raw_write_versions"] == row["raw"]
            && manifest["worker_executable_sha256"] == RESTART_WORKER,
        "retained manifest disagrees with selected source",
    )?;
    if row["last"] == END - 1 {
        let closure = bound(&evidence["closure"], 0)?;
        let report = bound(&evidence["report"], 0)?;
        require(
            row["evidence"]["sha256"] == FINAL
                && closure["archive_path"] == row["path"]
                && closure["recorded_manifest"] == *pin
                && closure["guard_drained"] == true
                && report["archive_sha256"] == row["sha256"]
                && evidence["output_sha256"] == row["sha256"]
                && evidence["reader_exit"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
                && manifest["bootstrap_archive_sha256"] == row["snapshot_sha256"]
                && row["terminal"]["bank_hash"] == END_BANK
                && row["terminal"]["last_blockhash"] == END_POH,
            "final span lacks authenticated independent completion",
        )?;
    } else {
        let accepted = evidence
            .get("archive")
            .or_else(|| evidence.get("closed_segment"))
            .or_else(|| evidence["evidence"].get("closed_segment"))
            .ok_or("retained span lacks independent custody")?;
        require(
            accepted["path"] == row["path"]
                && accepted["sha256"] == row["sha256"]
                && accepted["identity"] == row["identity"]
                && accepted["manifest"] == *pin,
            "closed span disagrees with independent custody",
        )?;
    }
    Ok(())
}

fn inputs(plan: &Value) -> Result<(Vec<Input>, ArchiveProvenanceV5, u64)> {
    require(
        plan["schema"] == "horizon-epoch170-assembly-source-census-v1"
            && plan["epoch"] == 170
            && plan["first"] == FIRST
            && plan["last"] == END - 1
            && plan["pending_virtual_selection"] == json!([])
            && plan["gaps"] == json!([])
            && plan["publication_authorized"] == false,
        "foreign or incomplete epoch 170 census",
    )?;
    let rows = plan["spans"].as_array().ok_or("missing spans")?;
    require(
        rows.len() + 1 == BOUNDARIES.len(),
        "unexpected retained span count",
    )?;
    let mut inputs: Vec<Input> = Vec::with_capacity(rows.len());
    let mut segments = Vec::with_capacity(rows.len());
    let mut handoffs = Vec::with_capacity(rows.len() - 1);
    let mut first_policy = None;
    let mut archive_start = 0u64;
    let mut size = 0u64;
    for (i, row) in rows.iter().enumerate() {
        let start = BOUNDARIES[i];
        let end = BOUNDARIES[i + 1];
        let path = PathBuf::from(text(row, "path")?);
        let source_evidence = bound(&row["evidence"], 0)?;
        let mut file = open(&path)?;
        let original_identity = identity(&file)?;
        let count = end - start;
        let terminal = checkpoint_at(&row["terminal"], end - 1)?;
        let raw = number(&row["raw"], "start")?..number(&row["raw"], "end")?;
        let worker = if i == 0 { OLD_WORKER } else { RESTART_WORKER };
        require(
            row["first"] == start
                && row["last"] == end - 1
                && raw.start < raw.end
                && raw.end == terminal.next_write_version
                && row["archive_worker"] == worker,
            "foreign span range, raw cursors or worker",
        )?;
        let layout = match text(row, "kind")? {
            "original-prefix" if i == 0 => {
                require(
                    path == Path::new(epoch170::ORIGINAL)
                        && row["evidence"]["sha256"] == PREFIX
                        && source_evidence["selected_archive_sha256"] == row["sha256"]
                        && source_evidence["selected_archive_bytes"] == row["length"]
                        && source_evidence["terminal_blockhash"]
                            == row["terminal"]["last_blockhash"]
                        && source_evidence["raw_start"] == raw.start
                        && source_evidence["raw_end_exclusive"] == raw.end,
                    "changed original independently selected prefix",
                )?;
                Some(epoch170::selected(&mut file)?)
            }
            "stopped-middle" if start == stopped_middle170::FIRST => {
                let (layout, bootstrap, terminal, _) = stopped_middle170::selected(&mut file)?;
                require(
                    source_evidence["schema"] == "horizon-170-stopped-middle-selection-v1"
                        && source_evidence["source"] == row["path"]
                        && source_evidence["source_sha256"] == row["source_sha256"]
                        && source_evidence["selected_sha256"] == row["sha256"]
                        && source_evidence["selected_bytes"] == row["length"]
                        && source_evidence["bootstrap"] == bootstrap
                        && source_evidence["terminal"] == terminal
                        && checkpoint_at(&bootstrap, start - 1)?
                            == checkpoint_at(&row["bootstrap"], start - 1)?
                        && checkpoint_at(&terminal, end - 1)?
                            == checkpoint_at(&row["terminal"], end - 1)?,
                    "stopped-middle selection does not match its native receipt",
                )?;
                Some(layout)
            }
            "closed" if i > 0 && start != stopped_middle170::FIRST => {
                closed(row, &source_evidence)?;
                require(
                    &original_identity == &row["identity"],
                    "closed source inode changed",
                )?;
                None
            }
            _ => return Err("unexpected source kind for this range".into()),
        };
        let length = number(row, "length")?;
        let actual_length = match &layout {
            Some(layout) => layout.len(),
            None => file.metadata()?.len(),
        };
        require(length == actual_length, "selected source extent changed")?;
        let input = Input {
            file,
            path,
            identity: original_identity,
            layout,
            sha: digest(text(row, "sha256")?)?,
            terminal,
            length,
        };
        {
            let mut reader = ArchiveReader::open(input.reader()?)?;
            let header = reader.header().clone();
            require(
                header.epoch == 170
                    && header.slot_start == start
                    && header.slot_count == count
                    && reader.has_complete_slot_coverage()?,
                "source header lacks exact selected coverage",
            )?;
            let Some(ArchiveProvenance::V2(provenance)) = reader.provenance()? else {
                return Err("source did not retain V2 provenance".into());
            };
            let policy = &provenance.base;
            require(
                hex(&provenance.worker_executable_sha256) == worker
                    && policy.requested_slot_start == start
                    && policy.requested_slot_count == count,
                "selected source producer provenance changed",
            )?;
            let basis = first_policy.get_or_insert_with(|| policy.clone());
            require(
                basis.genesis_hash == policy.genesis_hash
                    && basis.transaction_metadata == policy.transaction_metadata,
                "different genesis or transaction metadata policy across restart",
            )?;
            if i > 0 {
                let bootstrap = checkpoint_at(&row["bootstrap"], start - 1)?;
                require(
                    row["bootstrap"]["write_count"] == 0
                        && bootstrap.next_write_version == raw.start
                        && policy.bootstrap_slot == bootstrap.slot
                        && policy.bootstrap_state_hash == bootstrap.accounts_hash
                        && policy.bootstrap_state_kind == BootstrapStateKind::SnapshotArchive,
                    "independent restart Bank or raw cursor disagrees with source",
                )?;
                handoffs.push(RuntimeHandoffProvenance {
                    boundary_slot: start,
                    predecessor: inputs[i - 1].terminal,
                    successor: bootstrap,
                    successor_bootstrap_kind: policy.bootstrap_state_kind,
                    successor_bootstrap_archive_sha256: snapshot(row, &row["bootstrap"])?,
                    successor_bootstrap_write_count: 0,
                });
            }
            segments.push(segment(
                &SourceLayout {
                    header,
                    provenance,
                    buckets: Vec::new(),
                },
                count,
                raw.clone(),
                archive_start,
            ));
        }
        archive_start = archive_start
            .checked_add(raw.end - raw.start)
            .ok_or("write version overflow")?;
        size = size
            .checked_add(input.length)
            .ok_or("source byte overflow")?;
        input.unchanged()?;
        inputs.push(input);
    }
    let initial = first_policy.ok_or("missing initial archive policy")?;
    let provenance = ArchiveProvenanceV5 {
        base: ArchiveProvenanceV3 {
            assembly_profile: "jetstreamer-node/epoch170-private-mixed-checkpoint-v1".into(),
            genesis_hash: initial.genesis_hash,
            bootstrap_state_kind: initial.bootstrap_state_kind,
            bootstrap_state: StateCommitment {
                slot: initial.bootstrap_slot,
                kind: StateCommitmentKind::LegacyAccountsHash,
                hash: initial.bootstrap_state_hash,
            },
            requested_slot_start: FIRST,
            requested_slot_count: END - FIRST,
            transaction_metadata: initial.transaction_metadata,
            runtime_segments: segments,
            handoffs,
        },
    };
    provenance.validate()?;
    Ok((inputs, provenance, size))
}

pub(super) fn check(path: &str, sha: &str) -> Result<()> {
    let plan = doc(Path::new(path), sha, 0)?;
    let (sources, provenance, bytes) = inputs(&plan)?;
    let encoded = encode_archive_provenance(&ArchiveProvenance::V5(provenance))?;
    println!(
        "{}",
        json!({"schema":"horizon-170-private-mixed-sources-checked-v1","source_count":sources.len(),
        "selected_input_bytes":bytes,"slots":END-FIRST,"provenance_sha256":hex(&Sha256::digest(&encoded)),
        "tool_sha256":executable_digest()?,
        "plan":{"path":path,"sha256":sha},"archive_bytes_written":0,"publication_authorized":false})
    );
    Ok(())
}

fn admission(fit: &Value) -> Result<(u64, u64)> {
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let expiry = number(fit, "expires_unix_seconds")?;
    let floor = number(fit, "minimum_home_free_bytes")?;
    let required = floor
        .checked_add(CAP + EVIDENCE)
        .ok_or("HOME requirement overflow")?;
    require(
        fit["schema"] == "horizon-170-private-mixed-assembly-admission-v1"
            && fit["unit"] == UNIT
            && fit["output"] == OUTPUT
            && fit["archive_bytes"] == CAP
            && fit["evidence_bytes"] == EVIDENCE
            && fit["memory_max_bytes"] == MEMORY_MAX
            && fit["memory_swap_max_bytes"] == 0
            && fit["cpu_quota_micros"] == CPU_MICROS
            && fit["fits"] == true
            && fit["resource_credit_bytes"] == 0
            && fit["publication_authorized"] == false
            && fit["all_existing_commitments_retained"] == true
            && (now..=now + 600).contains(&expiry)
            && floor > 0
            && number(fit, "observed_available_home_bytes")? >= required
            && number(fit, "required_available_memory_bytes")? >= MEMORY_MAX
            && number(fit, "observed_available_memory_bytes")?
                >= number(fit, "required_available_memory_bytes")?
            && (CPU_MICROS..=64_000_000).contains(&number(fit, "complete_cpu_quota_micros")?),
        "foreign or expired private assembly admission",
    )?;
    require(
        fit["tool_sha256"] == executable_digest()?,
        "private assembly admission was issued for a different tool",
    )?;
    let accepted = &fit["accepted_fleet"];
    let latest = fs::read_dir(RT)?
        .filter_map(|row| {
            let root = row.ok()?;
            if !root.file_name().to_string_lossy().starts_with("root") {
                return None;
            }
            let p = root.path().join("ROOT_COMPLETE_OPERATIONAL_FLEET.json");
            Some((p.metadata().ok()?.modified().ok()?, p))
        })
        .max()
        .ok_or("missing accepted Anza fleet")?
        .1;
    let mut file = open(&latest)?;
    let m = file.metadata()?;
    require(
        latest == Path::new(text(accepted, "path")?) && m.uid() == 0 && m.len() <= 32 << 20,
        "private assembly fit needs the current accepted fleet",
    )?;
    let mut raw = Vec::new();
    file.by_ref().take((32 << 20) + 1).read_to_end(&mut raw)?;
    require(
        m.len() == raw.len() as u64 && hex(&Sha256::digest(&raw)) == text(accepted, "sha256")?,
        "accepted fleet changed from the assembly quote",
    )?;
    let fleet: Value = serde_json::from_slice(&raw)?;
    require(
        fleet["owner"] == "/root"
            && fleet["all_active_status_reports_authenticated_readback"] == true,
        "assembly fit requires an authenticated fleet",
    )?;
    Ok((floor, expiry))
}

pub(super) fn assemble(fit_path: &str, fit_sha: &str) -> Result<()> {
    let fit = doc(Path::new(fit_path), fit_sha, 0)?;
    let (floor, expiry) = admission(&fit)?;
    let iid = std::env::var("INVOCATION_ID")?;
    let cgroup = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    let now = || {
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs())
    };
    require(
        fs::read_to_string("/proc/self/cgroup")?.trim() == format!("0::/system.slice/{UNIT}")
            && iid.len() == 32
            && iid.as_bytes().iter().all(u8::is_ascii_hexdigit)
            && fs::read_to_string(cgroup.join("memory.swap.max"))?.trim() == "0"
            && fs::read_to_string(cgroup.join("memory.max"))?.trim()
                == number(&fit, "memory_max_bytes")?.to_string()
            && fs::read_to_string(cgroup.join("cpu.max"))?.trim()
                == format!("{} 100000", number(&fit, "cpu_quota_micros")? / 10),
        "private assembly is outside exact native limits",
    )?;
    let source_plan = bound(&fit["sources"], 0)?;
    let qualification = bound(&fit["qualification"], 0)?;
    let (sources, provenance, _) = inputs(&source_plan)?;
    let encoded = encode_archive_provenance(&ArchiveProvenance::V5(provenance.clone()))?;
    require(
        qualification["schema"] == "horizon-170-private-mixed-sources-checked-v1"
            && qualification["plan"] == fit["sources"]
            && qualification["tool_sha256"] == fit["tool_sha256"]
            && qualification["source_count"] == sources.len()
            && qualification["slots"] == END - FIRST
            && qualification["archive_bytes_written"] == 0
            && qualification["publication_authorized"] == false
            && qualification["provenance_sha256"] == hex(&Sha256::digest(&encoded)),
        "assembly authority was issued for different sources",
    )?;
    let output = Path::new(OUTPUT);
    let directory = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(output)?;
    let m = directory.metadata()?;
    require(
        output.canonicalize()? == output
            && m.uid() == 0
            && m.mode() & 0o777 == 0o700
            && m.dev() == fs::metadata("/home/sol")?.dev()
            && fs::read_dir(output)?.next().is_none()
            && now()? <= expiry,
        "private assembly output must be empty and on the campaign filesystem",
    )?;
    let handles = sources
        .iter()
        .map(|source| {
            readonly(&source.file)?;
            Ok(RuntimeSegmentSource::new(
                source.reader()?,
                source.sha,
                source.terminal.last_blockhash,
            ))
        })
        .collect::<Result<Vec<_>>>()?;
    home_floor(&directory, floor, CAP + EVIDENCE)?;
    let mut temporary = NamedTempFile::new_in(output)?;
    let guarded = GuardedOutput::new(temporary.as_file_mut(), &directory, floor, 170);
    let (writer, stats) = merge_mixed_checkpoint_segments(
        handles,
        guarded,
        ArchiveWriterConfig::default(),
        &provenance,
    )?;
    let (bytes, sha) = writer.result();
    require(
        stats.output.slots == END - FIRST && bytes > 0 && bytes <= CAP,
        "assembled output has wrong slot or byte count",
    )?;
    for source in &sources {
        source.unchanged()?;
    }
    temporary
        .as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    temporary.as_file().sync_all()?;
    let destination = output.join("epoch-170.private-v5.jet");
    temporary.persist_noclobber(&destination)?;
    directory.sync_all()?;
    println!(
        "{}",
        json!({"schema":"horizon-170-private-mixed-assembly-output-v1","invocation":iid,
        "epoch":170,"output":destination,"bytes":bytes,"sha256":sha,"slots":stats.output.slots,
        "provenance_sha256":hex(&Sha256::digest(&encoded)),"admission":{"path":fit_path,"sha256":fit_sha},
        "canonical_writes":false,"publication_authorized":false})
    );
    Ok(())
}
