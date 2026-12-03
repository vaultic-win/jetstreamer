//! Admission for encrypted custody of two closed epoch 227 checkpoints.
use super::*;
use std::os::unix::fs::MetadataExt;

pub const PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-closed-checkpoint-archive-holding-preparation-v1/preparation.json",
    "4c56a6e61b16336d9b937ae4fb90af8152b37e1a2e3c8391287c84f90d1c3d0f",
);
pub const FIRST_SLOT: u64 = 98_064_000;
pub const CPUS: &str = "14-15";
pub(super) const EXCLUSIVE: &str = "14-15,78-79";
pub const DISK: u64 = 64 << 20;
pub const QUOTE: &str = "epoch227_retained_archive_custody_quote";
pub const SCHEMA: &str = "foundation-epoch227-retained-archive-custody-roster-v1";
pub const PLAN_SCHEMA: &str = "foundation-epoch227-retained-archive-custody-plan-v1";
pub const ADMISSION_SCHEMA: &str = "foundation-epoch227-retained-archive-custody-admission-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch227-retained-archive-custody-launch-v1";

pub struct Route {
    pub last: u64,
    pub successor: u64,
    pub unit: &'static str,
    pub check: &'static str,
    pub park: &'static str,
    pub tmpfs_bytes: u64,
    pub qualification: (&'static str, &'static str),
    pub(super) flag: &'static str,
}

pub const ROUTES: &[Route] = &[
    Route {
        last: 98_111_185,
        successor: 98_118_328,
        unit: "foundation-227-98111185-archive-custody-v1.service",
        check: "holding-foundation-227-98111185-check",
        park: "holding-foundation-227-98111185-park",
        tmpfs_bytes: 16 << 30,
        qualification: (
            "/var/lib/jetstreamer/horizon227-98111185-openpgp-fixture-v1/qualification.json",
            "5445bfc430e00895d2ddb434d2924eec90b847e2080b847787e3e08f5519b7c5",
        ),
        flag: "--archive227-98111185-custody-quote",
    },
    Route {
        last: 98_118_328,
        successor: 98_125_998,
        unit: "foundation-227-98118328-archive-custody-v1.service",
        check: "holding-foundation-227-98118328-check",
        park: "holding-foundation-227-98118328-park",
        tmpfs_bytes: 18 << 30,
        qualification: (
            "/var/lib/jetstreamer/horizon227-98118328-openpgp-fixture-v1/qualification.json",
            "8719fc93163a8c9b55a3da92755ac11c0684c55c2b64c993a83de6d96714bfa8",
        ),
        flag: "--archive227-98118328-custody-quote",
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

    pub fn source(&self) -> Result<Value> {
        let preparation = Bound::new(PREPARATION.0, PREPARATION.1);
        let proof = preparation.sealed()?;
        ensure!(
            proof["schema"]
                == "foundation-epoch227-closed-checkpoint-archive-holding-preparation-v1"
                && proof["epoch"] == 227
                && proof["protected_retained_checkpoint"] == 98_125_998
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
        let superseding_archive = binding(&superseding["archive"])?;
        let (device, inode, bytes, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) =
            identity(&archive.path)?;
        let newer = identity(&superseding_archive.path)?;
        ensure!(
            candidate["custody_confirmed"] == false
                && candidate["retirement_authorized"] == false
                && archive.path == Self::source_path(self.last)
                && hex(&archive.sha256, 64)
                && superseding_archive.path == Self::source_path(self.successor)
                && newer.0 == device
                && newer.2 > bytes
                && newer.3 == 0
                && newer.4 == 0o100400
                && (uid, mode, links) == (0, 0o100400, 1)
                && candidate["identity"]["device"] == device
                && candidate["identity"]["inode"] == inode
                && candidate["identity"]["bytes"] == bytes
                && candidate["identity"]["mtime_ns"]
                    == json!(i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns))
                && candidate["identity"]["ctime_ns"]
                    == json!(i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns))
                && candidate["identity"]["allocated_bytes"]
                    == fs::metadata(&archive.path)?.blocks() * 512
                && terminal["private_output"] == candidate["artifact"]
                && terminal["exit_status"] == 0
                && terminal["guard_drained"] == true
                && terminal["producer_drained"] == true
                && terminal["terminal_checkpoint_verified"] == true
                && terminal["protective_stop"].is_null()
                && terminal["publication_authorized"] == false
                && verified["publication_authorized"] == false
                && verified["terminal"] == candidate["closed_terminal"]
                && verified["archive"] == candidate["artifact"]
                && verified["replay_invocation"] == terminal["invocation_id"]
                && verified["slots"] == json!([FIRST_SLOT, self.last])
                && superseding["normalized_overlap"] == candidate["superseding_overlap"]
                && superseding["publication_authorized"] == false
                && overlap["publication_authorized"] == false
                && overlap["predecessor_verification"] == candidate["verification"]
                && overlap["predecessor_archive"] == candidate["artifact"]
                && overlap["successor_archive"] == superseding["archive"]
                && overlap["positions"] == self.last - FIRST_SLOT + 1
                && overlap["last_slot"] == self.last,
            "epoch 227 archive or superseding verification differs from the closed custody source"
        );
        Ok(candidate.clone())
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
