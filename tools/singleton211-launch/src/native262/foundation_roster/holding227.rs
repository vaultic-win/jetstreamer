//! Admission for encrypted custody of closed epoch 227 checkpoints.
use super::*;
use std::os::unix::fs::MetadataExt;

const PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-closed-checkpoint-archive-holding-preparation-v1/preparation.json",
    "4c56a6e61b16336d9b937ae4fb90af8152b37e1a2e3c8391287c84f90d1c3d0f",
);
pub const FIRST_SLOT: u64 = 98_064_000;
const RETAINED_FIRST_SLOT: u64 = 98_155_904;
pub const CPUS: &str = "14-15";
pub(super) const EXCLUSIVE: &str = "14-15,78-79";
pub const DISK: u64 = 64 << 20;
pub const QUOTE: &str = "epoch227_retained_archive_custody_quote";
pub const SCHEMA: &str = "foundation-epoch227-retained-archive-custody-roster-v1";
pub const PLAN_SCHEMA: &str = "foundation-epoch227-retained-archive-custody-plan-v1";
pub const ADMISSION_SCHEMA: &str = "foundation-epoch227-retained-archive-custody-admission-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch227-retained-archive-custody-launch-v1";

pub struct Route {
    pub first: u64,
    pub last: u64,
    pub successor: u64,
    pub unit: &'static str,
    pub check: &'static str,
    pub park: &'static str,
    pub tmpfs_bytes: u64,
    pub preparation: (&'static str, &'static str),
    protected_retained_checkpoint: u64,
    pub qualification: (&'static str, &'static str),
    pub(super) flag: &'static str,
}

pub const ROUTES: &[Route] = &[
    Route {
        first: FIRST_SLOT,
        last: 98_111_185,
        successor: 98_118_328,
        unit: "foundation-227-98111185-archive-custody-v1.service",
        check: "holding-foundation-227-98111185-check",
        park: "holding-foundation-227-98111185-park",
        tmpfs_bytes: 16 << 30,
        preparation: PREPARATION,
        protected_retained_checkpoint: 98_125_998,
        qualification: (
            "/var/lib/jetstreamer/horizon227-98111185-openpgp-fixture-v1/qualification.json",
            "5445bfc430e00895d2ddb434d2924eec90b847e2080b847787e3e08f5519b7c5",
        ),
        flag: "--archive227-98111185-custody-quote",
    },
    Route {
        first: FIRST_SLOT,
        last: 98_118_328,
        successor: 98_125_998,
        unit: "foundation-227-98118328-archive-custody-v1.service",
        check: "holding-foundation-227-98118328-check",
        park: "holding-foundation-227-98118328-park",
        tmpfs_bytes: 18 << 30,
        preparation: PREPARATION,
        protected_retained_checkpoint: 98_125_998,
        qualification: (
            "/var/lib/jetstreamer/horizon227-98118328-openpgp-fixture-v1/qualification.json",
            "8719fc93163a8c9b55a3da92755ac11c0684c55c2b64c993a83de6d96714bfa8",
        ),
        flag: "--archive227-98118328-custody-quote",
    },
    Route {
        first: FIRST_SLOT,
        last: 98_125_998,
        successor: 98_133_478,
        unit: "foundation-227-98125998-archive-custody-v1.service",
        check: "holding-foundation-227-98125998-check",
        park: "holding-foundation-227-98125998-park",
        tmpfs_bytes: 20 << 30,
        preparation: (
            "/var/lib/jetstreamer/horizon227-98125998-archive-holding-preparation-v1/preparation.json",
            "c49b028ca2355b927d3f6b8857142d3abf74996d03a359cc3d7a44c7820d5352",
        ),
        protected_retained_checkpoint: 98_133_478,
        qualification: (
            "/var/lib/jetstreamer/horizon227-98125998-openpgp-fixture-v1/qualification.json",
            match option_env!("JETSTREAMER_EPOCH227_98125998_CUSTODY_QUALIFICATION_SHA256") {
                Some(digest) => digest,
                None => "",
            },
        ),
        flag: "--archive227-98125998-custody-quote",
    },
    Route {
        first: RETAINED_FIRST_SLOT,
        last: 98_178_132,
        successor: 98_186_081,
        unit: "foundation-227-98178132-archive-custody-v1.service",
        check: "holding-foundation-227-98178132-check",
        park: "holding-foundation-227-98178132-park",
        tmpfs_bytes: 8 << 30,
        preparation: (
            "/var/lib/jetstreamer/horizon227-98178132-archive-holding-preparation-v1/preparation.json",
            "9860dfefe318edbf5dbc86e421fad14581ab1cb17cb0695505eb5c8460ea9496",
        ),
        protected_retained_checkpoint: 98_186_081,
        qualification: (
            "/var/lib/jetstreamer/horizon227-98178132-openpgp-fixture-v1/qualification.json",
            "6f910f2ad0006486e098a7e427c0a80b2f365422ce486005fd32f2aeb06945f0",
        ),
        flag: "--archive227-98178132-custody-quote",
    },
];

impl Route {
    pub fn memory(&self) -> u64 {
        self.tmpfs_bytes + (3 << 30)
    }

    pub fn root(&self) -> PathBuf {
        Path::new(FILESYSTEM).join(format!("horizon227-{}-archive-custody-v1", self.last))
    }

    fn source_path(slot: u64) -> PathBuf {
        PathBuf::from(format!(
            "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-{slot}-v1/output/epoch-227-through-{slot}.jet"
        ))
    }

    fn verified_archive(&self, verification: &Value) -> Result<Bound> {
        let archive = &verification["archive"];
        if self.first == RETAINED_FIRST_SLOT {
            Ok(Bound::new(text(archive, "path")?, text(archive, "sha256")?))
        } else {
            binding(archive)
        }
    }

    pub fn candidate(&self) -> Result<Value> {
        let preparation = Bound::new(self.preparation.0, self.preparation.1);
        let proof = preparation.sealed()?;
        ensure!(
            proof["schema"]
                == "foundation-epoch227-closed-checkpoint-archive-holding-preparation-v1"
                && proof["epoch"] == 227
                && proof["protected_retained_checkpoint"] == self.protected_retained_checkpoint
                && proof["remote_mutations"] == false,
            "foreign epoch 227 holding preparation"
        );
        let candidate = proof["candidates"]
            .as_array()
            .context("missing archive custody candidates")?
            .iter()
            .find(|row| row["last_slot"] == self.last)
            .context("missing epoch 227 custody candidate")?;
        let archive = binding(&candidate["artifact"])?;
        let terminal = binding(&candidate["closed_terminal"])?.sealed()?;
        let verified = binding(&candidate["verification"])?.sealed()?;
        let superseding = binding(&candidate["superseding_verification"])?.sealed()?;
        let overlap = binding(&candidate["superseding_overlap"])?.sealed()?;
        let superseding_archive = self.verified_archive(&superseding)?;
        let archive_binding_matches = if self.first == RETAINED_FIRST_SLOT {
            let successor_terminal = binding(&superseding["terminal"])?.sealed()?;
            let completion = binding(&candidate["overlap_completion"])?.sealed()?;
            [(&verified, self.last), (&superseding, self.successor)]
                .into_iter()
                .all(|(proof, last)| {
                    proof["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
                        && proof["epoch"] == 227
                        && proof["positions"] == last - self.first + 1
                        && proof["verified"] == true
                        && proof["full_poh_verified"] == true
                })
                && archive == self.verified_archive(&verified)?
                && ["device", "inode", "bytes", "mtime_ns", "ctime_ns"]
                    .into_iter()
                    .all(|field| verified["archive"]["identity"][field] == candidate["identity"][field])
                && verified["producer_invocation"] == terminal["invocation_id"]
                && superseding["producer_invocation"] == successor_terminal["invocation_id"]
                && successor_terminal["private_output"] == json!(superseding_archive)
                && successor_terminal["terminal_checkpoint_verified"] == true
                && successor_terminal["guard_drained"] == true
                && successor_terminal["producer_drained"] == true
                && successor_terminal["exit_status"] == 0
                && successor_terminal["protective_stop"].is_null()
                && successor_terminal["publication_authorized"] == false
                && completion["schema"] == "foundation-epoch227-98186081-private-overlap-completion-v1"
                && completion["strict_overlap_accepted"] == true
                && completion["publication_authorized"] == false
                && completion["predecessor"] == candidate["closed_terminal"]
                && completion["successor"] == superseding["terminal"]
                && completion["result"] == candidate["superseding_overlap"]
                && overlap["schema"] == "foundation-epoch227-98186081-retained-overlap-v1"
                && overlap["strict_overlap_accepted"] == true
                && overlap["first_slot"] == self.first
                && overlap["successor_verification"] == candidate["superseding_verification"]
                && overlap["successor_terminal"] == superseding["terminal"]
                && overlap["terminal_overlap_blockhash"] == terminal["terminal_blockhash"]
                && overlap["successor_archive"] == json!(superseding_archive)
        } else {
            verified["archive"] == candidate["artifact"]
                && verified["replay_invocation"] == terminal["invocation_id"]
                && verified["slots"] == json!([self.first, self.last])
                && superseding["normalized_overlap"] == candidate["superseding_overlap"]
                && overlap["successor_archive"] == superseding["archive"]
        };
        ensure!(
            candidate["custody_confirmed"] == false
                && candidate["retirement_authorized"] == false
                && archive.path == Self::source_path(self.last)
                && hex(&archive.sha256, 64)
                && superseding_archive.path == Self::source_path(self.successor)
                && terminal["private_output"] == candidate["artifact"]
                && terminal["exit_status"] == 0
                && terminal["guard_drained"] == true
                && terminal["producer_drained"] == true
                && terminal["terminal_checkpoint_verified"] == true
                && terminal["protective_stop"].is_null()
                && terminal["publication_authorized"] == false
                && verified["publication_authorized"] == false
                && verified["terminal"] == candidate["closed_terminal"]
                && archive_binding_matches
                && superseding["publication_authorized"] == false
                && overlap["publication_authorized"] == false
                && overlap["predecessor_verification"] == candidate["verification"]
                && overlap["predecessor_archive"] == candidate["artifact"]
                && overlap["positions"] == self.last - self.first + 1
                && overlap["last_slot"] == self.last,
            "epoch 227 archive or superseding verification differs from the closed custody source"
        );
        Ok(candidate.clone())
    }

    pub fn retained_successor(&self, candidate: &Value) -> Result<()> {
        let successor = binding(&candidate["superseding_verification"])?.sealed()?;
        let archive = self.verified_archive(&successor)?;
        let (device, inode, length, uid, mode, _, mtime, mtime_ns, ctime, ctime_ns) =
            identity(&archive.path)?;
        let verified_inode_matches = if self.first == RETAINED_FIRST_SLOT {
            successor["archive"]["identity"]
                == json!({
                    "device":device, "inode":inode, "bytes":length,
                    "mtime_ns":i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns),
                    "ctime_ns":i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns),
                })
        } else {
            let launch = binding(&successor["launch"])?.sealed()?;
            let admission = binding(&launch["admission"])?.sealed()?;
            let roster = binding(&admission["roster"])?.sealed()?;
            let quote = &roster[format!("epoch227_{}_verification_quote", self.successor)];
            quote["archive"] == json!(archive)
                && quote["archive_identity"]
                    == json!({"device":device, "inode":inode, "length":length,
                        "mtime":mtime, "mtime_ns":mtime_ns, "ctime":ctime, "ctime_ns":ctime_ns})
        };
        ensure!(
            verified_inode_matches
                && archive.path == Self::source_path(self.successor)
                && (uid, mode) == (0, 0o100400)
                && device == num(&candidate["identity"], "device")?
                && length > num(&candidate["identity"], "bytes")?,
            "epoch 227 custody requires the exact newer retained archive"
        );
        Ok(())
    }

    pub fn source(&self) -> Result<Value> {
        let candidate = self.candidate()?;
        self.retained_successor(&candidate)?;
        let archive = binding(&candidate["artifact"])?;
        let (device, inode, bytes, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) =
            identity(&archive.path)?;
        ensure!(
            (uid, mode, links) == (0, 0o100400, 1)
                && candidate["identity"]["device"] == device
                && candidate["identity"]["inode"] == inode
                && candidate["identity"]["bytes"] == bytes
                && candidate["identity"]["mtime_ns"]
                    == json!(i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns))
                && candidate["identity"]["ctime_ns"]
                    == json!(i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns))
                && candidate["identity"]["allocated_bytes"]
                    == fs::metadata(&archive.path)?.blocks() * 512,
            "epoch 227 custody source inode changed"
        );
        Ok(candidate)
    }

    pub(super) fn active(&self, n: &mut Native) -> Result<AuxiliaryOwner> {
        let root = self.root();
        let owner = n.show_fields(self.unit, OWNER_FIELDS)?;
        let iid = text(&owner, "InvocationID")?;
        let memory = live::finite_owner(&owner, self.unit, iid, self.memory())?;
        let launch_path = root.join("launch.json");
        let launch = Bound::new(&launch_path, hash(&launch_path)?);
        let record = launch.sealed()?;
        let admission = binding(&record["admission"])?;
        let admitted = admission.sealed()?;
        let plan = binding(&record["plan"])?;
        let body = plan.sealed()?;
        let quote = binding(&admitted["roster"])?.sealed()?;
        let image = binding(&admitted["binary"])?;
        ensure!(
            record["schema"] == LAUNCH_SCHEMA
                && owner["AllowedCPUs"] == CPUS
                && admission.path == root.join("admission.json")
                && plan.path == root.join("park.json")
                && admitted["schema"] == ADMISSION_SCHEMA
                && admitted["unit"] == self.unit
                && admitted["candidate"] == self.source()?
                && admitted["retirement_authorized"] == false
                && body["schema"] == PLAN_SCHEMA
                && body["admission"] == json!(admission)
                && quote["schema"] == SCHEMA
                && quote[QUOTE]["unit"] == self.unit
                && quote["capacity"]["fits"] == true
                && quote["capacity"]["candidate_disk_bytes"] == DISK
                && quote["capacity"]["candidate_total_memory_bytes"] == self.memory(),
            "epoch 227 archive custody does not match its admission"
        );
        for field in [
            "Id",
            "InvocationID",
            "MainPID",
            "AllowedCPUs",
            "MemoryMax",
            "MemorySwapMax",
        ] {
            ensure!(
                !owner[field].is_null() && record["actual"][field] == owner[field],
                "epoch 227 archive custody changed {field}"
            );
        }
        image.artifact()?;
        let pid = text(&owner, "MainPID")?.parse()?;
        let ticks = process_ticks(pid)?;
        let proc = PathBuf::from(format!("/proc/{pid}"));
        let command = [
            image.path.to_str().context("custody image path")?,
            self.park,
            plan.path.to_str().context("custody plan path")?,
            "--spec-sha256",
            &plan.sha256,
            "--self-sha256",
            &image.sha256,
        ]
        .join("\0")
            + "\0";
        ensure!(
            fs::read_link(proc.join("exe"))? == image.path
                && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&image.path)?
                && fs::read(proc.join("cmdline"))? == command.as_bytes()
                && process_ticks(pid)? == ticks,
            "epoch 227 archive custody executable or command changed"
        );
        Ok(AuxiliaryOwner {
            launch,
            owner,
            memory,
            ticks,
        })
    }
}

pub(super) fn by_flag(flag: &str) -> Option<&'static Route> {
    ROUTES.iter().find(|route| route.flag == flag)
}

pub(super) fn retired_archive(
    last: u64,
    archive: &Bound,
    verified: &Bound,
    historical_identity: &Value,
) -> Result<()> {
    let route = ROUTES
        .iter()
        .find(|route| route.last == last)
        .context("no enrolled archive custody route for the missing epoch 227 checkpoint")?;
    let candidate = route.candidate()?;
    let root = Path::new("/var/lib/jetstreamer/horizon-foundation-closed-private-holding-v1");
    let read_phase = |phase: &str| -> Result<Value> {
        let path = root
            .join("receipts")
            .join(format!("archive227-{last}-retire-{phase}.json"));
        Bound::new(&path, hash(&path)?).sealed()
    };
    let completed = read_phase("completion")?;
    let intent = read_phase("intent")?;
    let quarantine = read_phase("quarantine-verified")?;
    let unlink = read_phase("unlink-intent")?;
    let operation = &completed["operation"];
    let source = &operation["source_identity"];
    let expected = &candidate["identity"];
    let custody_ref = binding(&operation["custody"])?;
    let custody = custody_ref.sealed()?;
    let park_ref = binding(&operation["park_launch"])?;
    let park = park_ref.sealed()?;
    let plan = binding(&park["plan"])?;
    let restore = &custody["manifest"];
    let quarantined = &quarantine["quarantine_stamp"];
    let quarantine_path = root
        .join("quarantine")
        .join(format!("archive227-{last}-{}.blob", archive.sha256));
    let key_ref = binding(&operation["park_key"])?;
    let key = key_ref.sealed()?;
    let original_absent = |path: &Path| {
        fs::symlink_metadata(path).is_err_and(|error| error.kind() == std::io::ErrorKind::NotFound)
    };
    ensure!(
        candidate["artifact"] == json!(archive)
            && candidate["verification"] == json!(verified)
            && operation["schema"]
                == "foundation-epoch227-retained-archive-retirement-operation-v1"
            && operation["epoch"] == 227
            && operation["last_slot"] == last
            && operation["source"] == json!(archive.path)
            && operation["sha256"] == archive.sha256
            && operation["source_proof"] == json!(Bound::new(route.preparation.0, route.preparation.1))
            && operation["quarantine"] == json!(quarantine_path)
            && operation["canonical_archive"] == false
            && source["device"] == expected["device"]
            && source["inode"] == expected["inode"]
            && source["length"] == expected["bytes"]
            && source["mtime_ns"] == expected["mtime_ns"]
            && source["ctime_ns"] == expected["ctime_ns"]
            && source["uid"] == 0
            && source["gid"] == 0
            && source["mode"] == 0o400
            && source["links"] == 1
            && historical_identity["device"] == source["device"]
            && historical_identity["inode"] == source["inode"]
            && historical_identity["length"] == source["length"]
            && json!(
                i128::from(num(historical_identity, "mtime")?) * 1_000_000_000
                    + i128::from(num(historical_identity, "mtime_ns")?)
            ) == source["mtime_ns"]
            && json!(
                i128::from(num(historical_identity, "ctime")?) * 1_000_000_000
                    + i128::from(num(historical_identity, "ctime_ns")?)
            ) == source["ctime_ns"]
            && park_ref.path == route.root().join("launch.json")
            && park["schema"] == LAUNCH_SCHEMA
            && park["actual"]["Id"] == route.unit
            && hex(text(&park["actual"], "InvocationID")?, 32)
            && custody_ref.path
                == root
                    .join("receipts")
                    .join(format!("archive227-{last}-custody-{}.json", plan.sha256))
            && custody["schema"] == "foundation-epoch227-encrypted-retained-archive-custody-v1"
            && custody["plan"] == json!(plan)
            && custody["admission"] == park["admission"]
            && custody["invocation_id"] == park["actual"]["InvocationID"]
            && custody["source_identity"] == *source
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["publication_authorized"] == false
            && custody["retirement_authorized"] == false
            && restore["epoch"] == 227
            && restore["last_slot"] == last
            && restore["archive"] == json!(archive)
            && restore["plaintext_sha256"] == archive.sha256
            && restore["plaintext_length"] == source["length"]
            && restore["canonical_archive"] == false
            && key_ref.path == route.root().join("live-key-identity.json")
            && key["launch"] == json!(park_ref)
            && key["owner"] == park["actual"]
            && !text(operation, "park_pid1_exit")?.is_empty()
            && intent["operation"] == *operation
            && intent["source_stamp"] == *source
            && quarantine["operation"] == *operation
            && quarantine["source_body_identity"] == *source
            && [
                "device", "inode", "length", "mtime_ns", "uid", "gid", "mode", "links"
            ]
            .iter()
            .all(|field| quarantined[*field] == source[*field])
            && quarantine["complete_local_sha256_verified"] == true
            && unlink["operation"] == *operation
            && unlink["quarantine_verification"] == *quarantined
            && completed["source_and_quarantine_absent"] == true
            && completed["requires_fresh_capacity_observation"] == true
            && completed["remote_mutations"] == false
            && completed["publication_authorized"] == false
            && original_absent(&archive.path)
            && original_absent(&quarantine_path),
        "missing epoch 227 checkpoint lacks exact authenticated custody and retirement evidence"
    );
    Ok(())
}
