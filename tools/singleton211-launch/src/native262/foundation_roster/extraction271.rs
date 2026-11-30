//! Price the private epoch 271 prefix extraction after exact replay custody.
use super::*;

pub(super) const SCHEMA: &str = "foundation-epoch271-private-extraction-roster-v1";
pub(super) const UNIT: &str = "foundation-271-private-prefix-extraction-v1.service";
pub(super) const QUOTE_UNIT: &str = "foundation-271-extraction-quote-v1.service";
pub(super) const QUOTE_CPU: &str = "104";
pub(super) const QUOTE_MEMORY: u64 = 512 << 20;
pub(super) const MEMORY: u64 = 128 << 30;
pub(super) const RECEIPTS: u64 = 256 << 20;
const ENCODE_GROWTH_ALLOWANCE: u64 = 16 << 30;
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2/output";
const CUSTODY: &str =
    "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v2/extraction-source-frozen.json";
const RELEASE: &str = "/var/lib/jetstreamer/horizon271-private-tail-v2-extractor-v1/";
const WORKER_SHA: &str = "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d";

#[derive(Debug, PartialEq, Eq)]
pub(super) struct Candidate {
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
        Ok(json!({
            "unit": UNIT, "source_custody": self.custody, "terminal": self.terminal,
            "archive": self.archive, "manifest": self.manifest, "extractor": self.extractor,
            "output_path": Path::new(OUTPUT).join("epoch-271.jet"),
            "first_slot": 117_072_000u64, "last_slot": 117_503_999u64,
            "archive_input_copy_bytes": 0, "output_cap_bytes": self.output_cap,
            "encoder_growth_allowance_bytes": ENCODE_GROWTH_ALLOWANCE,
            "receipt_scratch_maximum_bytes": RECEIPTS, "memory_max_bytes": MEMORY,
            "argv": [self.extractor.path, "--tail-v2", text(&self.manifest, "sha256")?,
                WORKER_SHA, self.output_cap.to_string(), floor.to_string()],
            "minimum_free_bytes": floor,
            "admission_issued": false, "publication_authorized": false,
        }))
    }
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

pub(super) fn prepare(n: &mut Native) -> Result<Candidate> {
    let custody = Bound::new(
        CUSTODY,
        hash(Path::new(CUSTODY))
            .context("epoch 271 needs its frozen extraction inputs after verified replay drain")?,
    );
    let sealed = custody.sealed()?;
    let unit = n.show_fields(UNIT, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        unit["ActiveState"] == "inactive"
            && unit["MainPID"] == "0"
            && unit["ControlGroup"] == ""
            && unit["Job"] == "",
        "epoch 271 already has an extraction owner"
    );
    let terminal = capitalization271::tail_retry_terminal(n)?;
    let prior = terminal.sealed()?;
    let sources = sealed["sources"]
        .as_array()
        .context("epoch 271 frozen source list")?;
    let output = Path::new(OUTPUT);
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
        &output.join("epoch-271-with-verification-tail.jet"),
        device,
        1000,
    )?;
    check_file(
        &sources[1],
        &prior["evidence"]["segment_manifest"],
        &output.join("epoch-271-with-verification-tail.jet.segment.json"),
        device,
        1000,
    )?;
    ensure!(
        hash(Path::new(text(&sources[1], "path")?))? == text(&sources[1], "sha256")?,
        "epoch 271 frozen manifest digest changed"
    );
    let extractor = Bound::new(
        Path::new(RELEASE).join("jetstreamer-epoch271-prefix-extract"),
        "b37408c0b9de17263d4ca44de0b08d6adebeafbeb02823631404ddc2cb7d5e9f",
    );
    let qualification = Bound::new(
        Path::new(RELEASE).join("qualification.json"),
        "e3f8b2d232faf68d8292edf518a9d5085b8725ad0d73cab5ef1242a2c2d8b088",
    )
    .sealed()?;
    ensure!(
        qualification["sha256"] == extractor.sha256
            && qualification["mode"] == "--tail-v2"
            && qualification["exact_cut_fixture_passed"] == true
            && qualification["source_output_root"] == OUTPUT
            && qualification["expected_output_first_slot"] == 117_072_000u64
            && qualification["expected_output_last_slot"] == 117_503_999u64,
        "epoch 271 extractor qualification differs"
    );
    extractor.artifact()?;
    Ok(Candidate {
        custody,
        terminal,
        extractor,
        archive: sources[0].clone(),
        manifest: sources[1].clone(),
        output_cap: capacity::add(bytes, ENCODE_GROWTH_ALLOWANCE)?,
    })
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
