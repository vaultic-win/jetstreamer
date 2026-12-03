//! Price the private epoch 271 prefix extraction after exact replay custody.
use super::*;
use std::os::unix::fs::PermissionsExt;

pub(super) const SCHEMA: &str = "foundation-epoch271-private-extraction-roster-v1";
pub(super) const UNIT: &str = "foundation-271-private-prefix-extraction-v1.service";
pub(super) const CPUS: &str = capitalization271::CPUS;
pub(super) const EXCLUSIVE: &str = "40-47,104-111";
const LAUNCH: &str = "/var/lib/jetstreamer/horizon271-extraction-production-v1/launch.json";
pub(super) const QUOTE_UNIT: &str = "foundation-271-extraction-quote-v1.service";
pub(super) const CODEC_QUOTE_UNIT: &str = "foundation-271-codec-extraction-quote-v1.service";
pub(super) const QUOTE_CPU: &str = "104";
pub(super) const QUOTE_MEMORY: u64 = 512 << 20;
pub(super) const MEMORY: u64 = 128 << 30;
pub(super) const RECEIPTS: u64 = 256 << 20;
const ENCODE_GROWTH_ALLOWANCE: u64 = 16 << 30;
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2/output";
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v2/extraction-source-frozen.json";
const RELEASE: &str = "/var/lib/jetstreamer/horizon271-private-tail-v2-extractor-v1/";
const CODEC_STATE: &str = "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v3";
const CODEC_OUTPUT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3/output";
const CODEC_RELEASE: &str = "/var/lib/jetstreamer/horizon271-private-tail-v3-extractor-v1";
const WORKER_SHA: &str = "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d";
const ARCHIVE: &str = "epoch-271-with-verification-tail.jet";
const MANIFEST: &str = "epoch-271-with-verification-tail.jet.segment.json";

pub(super) fn quote_unit(unit: &str) -> bool {
    matches!(unit, QUOTE_UNIT | CODEC_QUOTE_UNIT)
}

#[derive(Debug, PartialEq, Eq)]
pub(super) struct Candidate {
    pub(super) codec: bool,
    custody: Bound,
    terminal: Bound,
    archive: Value,
    manifest: Value,
    extractor: Bound,
    output_cap: u64,
}

impl Candidate {
    pub(super) fn resources(&self) -> Result<(u64, u64)> {
        Ok((capacity::add(self.output_cap, RECEIPTS)?, MEMORY))
    }

    pub(super) fn evidence(&self, floor: u64) -> Result<Value> {
        let (output, mode) = extraction_target(self.codec);
        Ok(json!({
            "unit": UNIT, "source_custody": self.custody, "terminal": self.terminal,
            "archive": self.archive, "manifest": self.manifest, "extractor": self.extractor,
            "output_path": output.join("epoch-271.jet"),
            "first_slot": 117_072_000u64, "last_slot": 117_503_999u64,
            "cpus": CPUS, "uid": 1000,
            "archive_input_copy_bytes": 0, "output_cap_bytes": self.output_cap,
            "encoder_growth_allowance_bytes": ENCODE_GROWTH_ALLOWANCE,
            "receipt_scratch_maximum_bytes": RECEIPTS, "memory_max_bytes": MEMORY,
            "argv": [self.extractor.path, mode, text(&self.manifest, "sha256")?,
                WORKER_SHA, self.output_cap.to_string(), floor.to_string()],
            "minimum_free_bytes": floor,
            "admission_issued": false, "publication_authorized": false,
        }))
    }
}

fn extraction_target(codec: bool) -> (&'static Path, &'static str) {
    if codec {
        (Path::new(CODEC_OUTPUT), "--tail-v3")
    } else {
        (Path::new(OUTPUT), "--tail-v2")
    }
}

fn content_identity(identity: Identity) -> Value {
    let (dev, inode, bytes, _, _, _, mtime, mtime_ns, ctime, ctime_ns) = identity;
    json!({
        "device":dev,"inode":inode,"bytes":bytes,
        "mtime_ns":i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns),
        "ctime_ns":i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns)
    })
}

fn custody_file(path: &Path) -> Result<Bound> {
    trusted_parents(path)?;
    let reference = Bound::new(path, hash(path)?);
    reference.sealed()?;
    Ok(reference)
}

pub(super) fn freeze_codec(n: &mut Native) -> Result<Bound> {
    let terminal = capitalization271::extraction_terminal(n, true)
        .context("epoch 271 codec extraction awaits the verified replay exit and guard drain")?;
    let record = terminal.sealed()?;
    let sources = [
        &record["evidence"]["archive"],
        &record["evidence"]["segment_manifest"],
    ];
    let state = Path::new(CODEC_STATE);
    let done = state.join("extraction-source-frozen.json");
    if done.try_exists()? {
        let receipt = custody_file(&done)?;
        ensure!(
            receipt.sealed()?["terminal"] == json!(terminal),
            "epoch 271 frozen terminal changed"
        );
        return Ok(receipt);
    }
    let wanted = json!({
        "schema":"foundation-epoch271-extraction-source-freeze-intent-v1",
        "terminal":terminal,"sources":sources
    });
    let intent_name = "extraction-source-freeze-intent.json";
    let intent_path = state.join(intent_name);
    let prior = intent_path
        .try_exists()?
        .then(|| custody_file(&intent_path))
        .transpose()?;
    if let Some(reference) = &prior {
        ensure!(
            reference.sealed()? == wanted,
            "epoch 271 freeze intent changed"
        );
    }
    let output = Path::new(CODEC_OUTPUT);
    let device = fs::metadata("/home/sol")?.dev();
    let output_meta = output.symlink_metadata()?;
    ensure!(
        output.canonicalize()? == output
            && output_meta.is_dir()
            && output_meta.uid() == 1000
            && output_meta.mode() & 0o777 == 0o700
            && output_meta.dev() == device
            && fs::metadata(state)?.dev() == device,
        "epoch 271 codec output is not its private HOME directory"
    );
    let mut opened = Vec::new();
    for (source, name) in sources.into_iter().zip([ARCHIVE, MANIFEST]) {
        let path = output.join(name);
        let before = identity(&path)?;
        let stamp = content_identity(before);
        let mode = before.4 & 0o777;
        ensure!(
            source["path"] == json!(path)
                && before.0 == device
                && before.2 > 0
                && before.3 == 1000
                && matches!(mode, 0o400 | 0o600)
                && hex(text(source, "sha256")?, 64),
            "epoch 271 codec source custody changed: {name}"
        );
        let file = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(&path)?;
        ensure!(
            metadata_identity(&file.metadata()?) == before,
            "epoch 271 source changed at open"
        );
        if stamp != source["identity"] {
            ensure!(
                prior.is_some()
                    && mode == 0o400
                    && ["device", "inode", "bytes", "mtime_ns"]
                        .iter()
                        .all(|key| stamp[key] == source["identity"][key])
                    && hash(&path)? == text(source, "sha256")?
                    && identity(&path)? == before,
                "epoch 271 codec source differs from the terminal identity"
            );
        }
        opened.push((source, path, file, before));
    }
    ensure!(
        capitalization271::extraction_terminal(n, true)? == terminal,
        "epoch 271 drain changed before freeze"
    );
    let intent = match prior {
        Some(reference) => reference,
        None => save_json(state, intent_name, &wanted)?,
    };
    let mut frozen = Vec::new();
    for (source, path, file, before) in opened {
        ensure!(
            identity(&path)? == before && metadata_identity(&file.metadata()?) == before,
            "epoch 271 source changed before freeze"
        );
        if before.4 & 0o222 != 0 {
            file.set_permissions(fs::Permissions::from_mode(0o400))?;
            file.sync_all()?;
        }
        let after = identity(&path)?;
        let stamp = content_identity(after);
        let evidence = json!({"path":path,"identity":stamp,"sha256":source["sha256"]});
        check_file(&evidence, source, &path, device, 1000)?;
        ensure!(
            metadata_identity(&file.metadata()?) == after,
            "epoch 271 freeze descriptor changed"
        );
        frozen.push(evidence);
    }
    ensure!(
        capitalization271::extraction_terminal(n, true)? == terminal,
        "epoch 271 drain changed after freeze"
    );
    save_json(
        state,
        "extraction-source-frozen.json",
        &json!({
            "schema":"foundation-epoch271-extraction-source-frozen-v1","epoch":271,
            "terminal":terminal,"intent":intent,"sources":frozen,"copy_bytes":0,
            "extraction_admitted":false,"publication_authorized":false
        }),
    )
}

fn check_file(
    source: &Value,
    prior: &Value,
    path: &Path,
    device: u64,
    expected_uid: u32,
) -> Result<u64> {
    let (dev, inode, bytes, uid, mode, _, mtime, mtime_ns, ctime, ctime_ns) = identity(path)?;
    let stamp = |seconds, nanos| {
        i64::checked_mul(seconds, 1_000_000_000).and_then(|value| i64::checked_add(value, nanos))
    };
    let current = &source["identity"];
    let previous = &prior["identity"];
    ensure!(
        source["path"] == json!(path)
            && prior["path"] == source["path"]
            && source["sha256"] == prior["sha256"]
            && hex(text(source, "sha256")?, 64)
            && dev == device
            && bytes > 0
            && uid == expected_uid
            && mode & 0o777 == 0o400
            && current["device"] == dev
            && current["inode"] == inode
            && current["bytes"] == bytes
            && current["mtime_ns"].as_i64() == stamp(mtime, mtime_ns)
            && current["ctime_ns"].as_i64() == stamp(ctime, ctime_ns)
            && ["device", "inode", "bytes", "mtime_ns"]
                .iter()
                .all(|field| current[field] == previous[field]),
        "epoch 271 sealed source changed: {}",
        path.display()
    );
    Ok(bytes)
}

pub(super) fn prepare(n: &mut Native, codec: bool) -> Result<Candidate> {
    let custody_path = if codec {
        Path::new(CODEC_STATE).join("extraction-source-frozen.json")
    } else {
        PathBuf::from(CUSTODY)
    };
    let custody = custody_file(&custody_path)
        .context("epoch 271 needs its frozen extraction inputs after verified replay drain")?;
    let sealed = custody.sealed()?;
    let unit = n.show_fields(UNIT, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        unit["ActiveState"] == "inactive"
            && unit["MainPID"] == "0"
            && unit["ControlGroup"] == ""
            && unit["Job"] == "",
        "epoch 271 already has an extraction owner"
    );
    let terminal = capitalization271::extraction_terminal(n, codec)?;
    let prior = terminal.sealed()?;
    let sources = sealed["sources"]
        .as_array()
        .context("epoch 271 frozen source list")?;
    let (output, mode) = extraction_target(codec);
    let directory = output.symlink_metadata()?;
    let device = fs::metadata("/home/sol")?.dev();
    ensure!(
        sealed["schema"] == "foundation-epoch271-extraction-source-frozen-v1"
            && sealed["epoch"] == 271
            && sealed["terminal"] == json!(terminal)
            && sealed["copy_bytes"] == 0
            && sealed["extraction_admitted"] == false
            && sealed["publication_authorized"] == false
            && sources.len() == 2
            && directory.is_dir()
            && directory.dev() == device
            && directory.uid() == 1000
            && directory.mode() & 0o777 == 0o700
            && output.canonicalize()? == output
            && !output.join("epoch-271.jet").try_exists()?,
        "epoch 271 extraction custody or output directory changed"
    );
    let bytes = check_file(
        &sources[0],
        &prior["evidence"]["archive"],
        &output.join(ARCHIVE),
        device,
        1000,
    )?;
    check_file(
        &sources[1],
        &prior["evidence"]["segment_manifest"],
        &output.join(MANIFEST),
        device,
        1000,
    )?;
    ensure!(
        hash(Path::new(text(&sources[1], "path")?))? == text(&sources[1], "sha256")?,
        "epoch 271 frozen manifest digest changed"
    );
    let release = Path::new(if codec { CODEC_RELEASE } else { RELEASE });
    let path = release.join("qualification.json");
    let qualification_sha = if codec {
        "ac0a3d23791ccabb382bba16f40535e82bda72acfe12d9852cd51c53c28c10da"
    } else {
        "e3f8b2d232faf68d8292edf518a9d5085b8725ad0d73cab5ef1242a2c2d8b088"
    };
    let qualification = Bound::new(&path, qualification_sha).sealed()?;
    let extractor = Bound::new(
        release.join("jetstreamer-epoch271-prefix-extract"),
        text(&qualification, "sha256")?,
    );
    ensure!(
        qualification["schema"] == "foundation-epoch271-private-prefix-extractor-qualification-v1"
            && (codec
                || extractor.sha256
                    == "b37408c0b9de17263d4ca44de0b08d6adebeafbeb02823631404ddc2cb7d5e9f")
            && qualification["mode"] == mode
            && qualification["exact_cut_fixture_passed"] == true
            && qualification["source_output_root"] == json!(output)
            && qualification["expected_output_first_slot"] == 117_072_000u64
            && qualification["expected_output_last_slot"] == 117_503_999u64,
        "epoch 271 extractor qualification differs"
    );
    extractor.artifact()?;
    Ok(Candidate {
        codec,
        custody,
        terminal,
        extractor,
        archive: sources[0].clone(),
        manifest: sources[1].clone(),
        output_cap: capacity::add(bytes, ENCODE_GROWTH_ALLOWANCE)?,
    })
}

struct GrowingOutput {
    path: PathBuf,
    descriptor: PathBuf,
    device: u64,
    inode: u64,
    ranges: Vec<(u64, u64)>,
}

impl GrowingOutput {
    fn open(&self) -> Result<File> {
        let file = OpenOptions::new().read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(&self.path)?;
        let stamp = file.metadata()?;
        let descriptor = fs::metadata(&self.descriptor)?;
        ensure!(
            fs::read_link(&self.descriptor)? == self.path
                && self.path.canonicalize()? == self.path
                && stamp.is_file() && stamp.nlink() == 1 && stamp.uid() == 1000
                && (stamp.dev(), stamp.ino()) == (self.device, self.inode)
                && (descriptor.dev(), descriptor.ino()) == (self.device, self.inode),
            "epoch 271 extraction output changed"
        );
        Ok(file)
    }

    fn first(proc: &Path, directory: &Path, device: u64) -> Result<Option<Self>> {
        let mut output: Option<Self> = None;
        for descriptor in fs::read_dir(proc.join("fd"))? {
            let descriptor = descriptor?.path();
            let Ok(path) = fs::read_link(&descriptor) else { continue };
            if path.parent() != Some(directory)
                || !path.file_name().is_some_and(|name| name.as_encoded_bytes().starts_with(b".tmp"))
            {
                continue;
            }
            let stamp = fs::metadata(&descriptor)?;
            if let Some(existing) = &output {
                // The finalizer shares the staging file between its reader and writer.
                ensure!(
                    existing.path == path
                        && (stamp.dev(), stamp.ino()) == (existing.device, existing.inode),
                    "multiple epoch 271 extraction staging files"
                );
                continue;
            }
            let mut current = Self { path, descriptor, device, inode: stamp.ino(), ranges: Vec::new() };
            current.ranges = native266_full::peer228_extents::stable_file_ranges(&current.open()?, true)?;
            output = Some(current);
        }
        Ok(output)
    }

    fn recheck(&self, guard_roots: &Value, cap: u64) -> Result<Value> {
        let guards = guard_roots.as_object().context("missing guard allocation roots")?;
        for guard in guards.values() {
            ensure!(
                !self.path.starts_with(Path::new(text(guard, "root")?)),
                "epoch 271 extraction overlaps an already credited guard root"
            );
        }
        let ranges = native266_full::peer228_extents::stable_file_ranges(&self.open()?, true)?;
        let retained = allocation::common_ranges(&self.ranges, ranges);
        self.open()?;
        let mut digest = Sha256::new();
        let allocated = retained.into_iter().try_fold(0, |total, (start, length)| {
            digest.update(start.to_le_bytes());
            digest.update(length.to_le_bytes());
            capacity::add(total, length)
        })?;
        ensure!(allocated <= cap, "epoch 271 extraction output exceeds its cap");
        Ok(json!({
            "path":self.path,"device":self.device,"inode":self.inode,
            "allocated_data_bytes":allocated,"physical_ranges_sha256":format!("{:x}",digest.finalize()),
        }))
    }
}

pub(super) struct OutputAllocation {
    cap: u64,
    output: Option<GrowingOutput>,
}

impl OutputAllocation {
    pub(super) fn reserve(&self, guard_roots: &Value) -> Result<(u64, Option<Value>)> {
        // Missing or moving evidence keeps the full reservation.
        let observed = self.output.as_ref().and_then(|row| row.recheck(guard_roots, self.cap).ok());
        let allocated = observed.as_ref().map_or(Ok(0), |row| num(row, "allocated_data_bytes"))?;
        Ok((capacity::add(self.cap - allocated, RECEIPTS)?, observed))
    }
}

pub(super) fn active(n: &mut Native, listed: bool) -> Result<Option<(AuxiliaryOwner, OutputAllocation)>> {
    if !listed {
        let owner = n.show_fields(UNIT, "ActiveState,MainPID,ControlGroup,Job")?;
        ensure!(
            matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed"))
                && owner["MainPID"] == "0"
                && owner["ControlGroup"] == ""
                && owner["Job"] == "",
            "epoch 271 extraction hasn't reached a stable owner or drained"
        );
        return Ok(None);
    }

    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,User"))?;
    let launch = custody_file(Path::new(LAUNCH))?;
    let launch_record = launch.sealed()?;
    let fit = binding(&launch_record["roster"])?.sealed()?;
    let scope = &fit["epoch271_extraction_quote"];
    let image = binding(&scope["extractor"])?;
    let output_cap = num(scope, "output_cap_bytes")?;
    let disk = capacity::add(output_cap, RECEIPTS)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let ticks = process_ticks(pid)?;
    let argv = scope["argv"]
        .as_array()
        .context("epoch 271 extraction argv")?
        .iter()
        .map(|arg| arg.as_str().context("invalid extraction argument"))
        .collect::<Result<Vec<_>>>()?
        .join("\0")
        + "\0";
    ensure!(
        launch_record["schema"] == "foundation-epoch271-extraction-launch-v1"
            && launch_record["publication_authorized"] == false
            && launch_record["process_start_ticks"] == ticks
            && fit["schema"] == SCHEMA
            && fit["capacity"]["fits"] == true
            && fit["capacity"]["candidate_disk_bytes"] == disk
            && scope["unit"] == UNIT
            && scope["memory_max_bytes"] == MEMORY
            && scope["uid"] == 1000
            && owner["User"] == "1000"
            && scope["cpus"] == CPUS
            && owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == output_cap.to_string()
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|key| owner[key] == launch_record["owner"][key])
            && fs::read_link(proc.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 271 extraction launch or live allocation changed"
    );
    image.artifact()?;
    let memory = live::finite_owner(&owner, UNIT, text(&owner, "InvocationID")?, MEMORY)?;
    let cgroup =
        Path::new("/sys/fs/cgroup").join(text(&owner, "ControlGroup")?.trim_start_matches('/'));
    ensure!(
        fs::read_to_string(cgroup.join("cpuset.cpus.effective"))?.trim() == CPUS,
        "epoch 271 extraction kernel cpuset changed"
    );
    // Sample the append-only sink before the capacity filesystem observations.
    // The surviving physical ranges are already charged in filesystem usage.
    let (output, _) = extraction_target(scope["argv"][1] == "--tail-v3");
    let allocated = if scope["output_path"] == json!(output.join("epoch-271.jet")) {
        GrowingOutput::first(&proc, output, fs::metadata(FILESYSTEM)?.dev()).ok().flatten()
    } else {
        None
    };
    Ok(Some((
        AuxiliaryOwner {
            launch,
            owner,
            memory,
            ticks,
        },
        OutputAllocation { cap: output_cap, output: allocated },
    )))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;

    #[test]
    fn quote_preserves_the_terminal_inode_and_original_digest() -> Result<()> {
        let directory = tempfile::tempdir()?;
        let path = directory.path().canonicalize()?.join("source.jet");
        fs::write(&path, b"archive fixture")?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        let describe = |info: &fs::Metadata| {
            json!({"path":path, "sha256":digest(b"archive fixture"), "identity":{
                "device":info.dev(), "inode":info.ino(), "bytes":info.len(),
                "mtime_ns":info.mtime()*1_000_000_000 + info.mtime_nsec(),
                "ctime_ns":info.ctime()*1_000_000_000 + info.ctime_nsec(),
            }})
        };
        let prior = describe(&fs::metadata(&path)?);
        fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
        let info = fs::metadata(&path)?;
        let frozen = describe(&info);
        assert_eq!(
            check_file(&frozen, &prior, &path, info.dev(), info.uid())?,
            info.len()
        );
        let mut foreign = frozen.clone();
        foreign["sha256"] = json!("a".repeat(64));
        assert!(check_file(&foreign, &prior, &path, info.dev(), info.uid()).is_err());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        assert!(check_file(&frozen, &prior, &path, info.dev(), info.uid()).is_err());
        Ok(())
    }
}
