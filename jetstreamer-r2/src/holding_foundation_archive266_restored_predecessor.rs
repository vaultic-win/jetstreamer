//! Admit retirement of the restored disk inode after its RAM projection is sealed.
use super::*;
use std::process::Command;

pub(super) const SOURCE: &str = concat!(
    "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v2/",
    "restored-lineage/epoch-266-slots-114988961-115063169.jet"
);
const MOUNT: &str = "/run/jetstreamer266keeper";
const COPY: &str = "/run/jetstreamer266keeper/epoch-266-slots-114988961-115063169.jet";
const ROOT: &str = "/var/lib/jetstreamer/horizon266-115063169-keeper-v1";
const KEEPER: &str = "foundation-266-115063169-ram-keeper-v1.service";
const KEEPER_GROUP: &str = "/system.slice/foundation-266-115063169-ram-keeper-v1.service";
const SCOPE_SHA: &str = "50dcf66e1defe768e6481d814494877ab8a98a5d81516439e6584b4384d0078d";
const PHYSICAL: u64 = 34_576_683_008;
const MEMORY: u64 = 36 << 30;
const TMPFS: u64 = 34 << 30;
pub(super) const CHECK_ACTION: &str = "holding-foundation-266-115063169-check-retire-restored";
pub(super) const APPLY_ACTION: &str = "holding-foundation-266-115063169-retire-restored";
pub(super) const CHECK_UNIT: &str = "foundation-266-115063169-restored-retire-check-v1.service";
pub(super) const APPLY_UNIT: &str = "foundation-266-115063169-restored-retire-apply-v1.service";

pub(super) fn expected() -> Stamp {
    Stamp {
        device: 66_305,
        inode: 136_478_723,
        length: CLEAR_BYTES,
        mtime_ns: 1_796_636_349_179_921_570,
        ctime_ns: 1_796_636_574_084_605_847,
        uid: 0,
        gid: 1000,
        mode: 0o440,
        links: 1,
    }
}

fn exact_scope() -> Bound {
    Bound {
        path: Path::new(ROOT).join("scope.json"),
        sha256: SCOPE_SHA.into(),
    }
}

fn inspect_projection(reference: &Bound) -> Result<Value> {
    ensure!(
        reference.path == Path::new(ROOT).join("receipts/projection.json"),
        "foreign RAM custody receipt location"
    );
    let projection = saved(reference)?;
    let scope = exact_scope();
    ensure!(
        projection["schema"] == "foundation-epoch266-keeper-readonly-projection-v1"
            && projection["scope"] == json!(scope)
            && projection["publication_authorized"] == false
            && projection["mount"]["readonly"] == true
            && projection["mount"]["mount_bytes"] == TMPFS
            && projection["source"]["path"] == COPY
            && projection["source"]["sha256"] == CLEAR_SHA,
        "wrong epoch 266 RAM custody binding"
    );
    let copy_ref: Bound = serde_json::from_value(projection["copy_receipt"].clone())?;
    ensure!(
        copy_ref.path == Path::new(ROOT).join("receipts/copy.json"),
        "foreign keeper copy location"
    );
    let copy = saved(&copy_ref)?;
    let scope_body = saved(&scope)?;
    ensure!(
        copy["schema"] == "foundation-epoch266-keeper-copy-v1"
            && copy["original"] == scope_body["source_identity"]
            && copy["copy"] == projection["source"]
            && copy["publication_authorized"] == false,
        "wrong copied predecessor closure"
    );
    let path = Path::new(COPY);
    let metadata = path.symlink_metadata()?;
    let copy_stamp = Stamp::of(&metadata);
    let claimed = &projection["source"]["identity"];
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && copy_stamp.device != expected().device
            && copy_stamp.length == CLEAR_BYTES
            && (
                copy_stamp.uid,
                copy_stamp.gid,
                copy_stamp.mode,
                copy_stamp.links
            ) == (0, 1000, 0o440, 1)
            && claimed["device"] == copy_stamp.device
            && claimed["inode"] == copy_stamp.inode
            && claimed["bytes"] == copy_stamp.length
            && claimed["mtime_ns"] == json!(copy_stamp.mtime_ns)
            && claimed["ctime_ns"] == json!(copy_stamp.ctime_ns),
        "RAM predecessor inode changed"
    );
    let mounts = fs::read_to_string("/proc/self/mountinfo")?;
    ensure!(
        mounts.lines().any(|line| {
            let Some((left, right)) = line.split_once(" - ") else {
                return false;
            };
            let mut columns = left.split_whitespace();
            if columns.nth(4) != Some(MOUNT) {
                return false;
            }
            let Some(flags) = columns.next() else {
                return false;
            };
            let mut backing = right.split_whitespace();
            if backing.next() != Some("tmpfs")
                || backing.next() != Some("horizon266-115063169-keeper")
            {
                return false;
            }
            let Some(super_flags) = backing.next() else {
                return false;
            };
            flags.split(',').any(|flag| flag == "ro")
                && ["ro", "noswap"]
                    .iter()
                    .all(|wanted| super_flags.split(',').any(|flag| flag == *wanted))
        }),
        "RAM predecessor backing mount lacks exact read-only no-swap identity"
    );
    let fields = "--property=Id,InvocationID,MainPID,ControlGroup,ActiveState,AllowedCPUs,MemoryMax,MemorySwapMax,Job";
    let result = Command::new("/usr/bin/systemctl")
        .args(["show", KEEPER, fields])
        .output()?;
    ensure!(result.status.success(), "could not confirm live keeper");
    let lines = std::str::from_utf8(&result.stdout)?;
    let iid = copy["invocation_id"]
        .as_str()
        .filter(|value| is_lower_hex(value, 32))
        .context("invalid keeper invocation")?;
    let pid = copy["pid"]
        .as_u64()
        .filter(|value| *value > 1)
        .context("invalid keeper PID")?;
    let required = [
        format!("Id={KEEPER}"),
        format!("InvocationID={iid}"),
        format!("MainPID={pid}"),
        format!("ControlGroup={KEEPER_GROUP}"),
        format!("MemoryMax={MEMORY}"),
        "ActiveState=active".into(),
        "AllowedCPUs=58".into(),
        "MemorySwapMax=0".into(),
        "Job=".into(),
    ];
    ensure!(
        required
            .iter()
            .all(|value| lines.lines().any(|line| line == value.as_str())),
        "live keeper invocation or limits changed"
    );
    let memory = fs::read_to_string(format!("/sys/fs/cgroup{KEEPER_GROUP}/memory.stat"))?;
    let shmem = memory
        .lines()
        .find_map(|line| line.strip_prefix("shmem "))
        .context("missing keeper shmem measurement")?
        .parse::<u64>()?;
    ensure!(
        shmem >= CLEAR_BYTES,
        "RAM predecessor pages no longer charged to keeper"
    );
    Ok(projection)
}

pub(super) struct Restored {
    pub(super) projection: Bound,
}

impl Restored {
    pub(super) fn new(reference: Bound) -> Result<Self> {
        inspect_projection(&reference)?;
        Ok(Self {
            projection: reference,
        })
    }

    pub(super) fn recheck(&self) -> Result<()> {
        inspect_projection(&self.projection)?;
        Ok(())
    }

    pub(super) fn complete_check(&self, gate: &Bound, operation: &Value) -> Result<()> {
        ensure!(
            gate.path == Path::new(ROOT).join("receipts/native-check-completion.json"),
            "foreign check completion location"
        );
        let completion = saved(gate)?;
        let iid = completion["check_invocation_id"]
            .as_str()
            .filter(|value| is_lower_hex(value, 32))
            .context("invalid check invocation")?;
        let terminal = closure::successful_drained_service(CHECK_UNIT, iid)?;
        let check_ref: Bound = serde_json::from_value(completion["result"].clone())?;
        let check = saved(&check_ref)?;
        ensure!(
            completion["schema"] == "foundation-epoch266-restored-retirement-check-drain-v1"
                && completion["keeper_projection"] == json!(self.projection)
                && completion["pid1_success_cursor"] == terminal["__CURSOR"]
                && check["operation"] == *operation
                && check["status"] == "retirement-check-passed"
                && check["source_sha256_verified_this_check"] == true
                && check["mutation_performed"] == false
                && check["disk_credit_bytes"] == 0,
            "native check did not close on this exact operation"
        );
        Ok(())
    }

    pub(super) fn stamp(&self) -> Result<Stamp> {
        let path = Path::new(SOURCE);
        let metadata = path.symlink_metadata()?;
        let actual = Stamp::of(&metadata);
        ensure!(
            path.canonicalize()? == path
                && metadata.is_file()
                && actual == expected()
                && metadata.blocks() * 512 == PHYSICAL,
            "restored disk predecessor changed"
        );
        Ok(actual)
    }

    pub(super) fn allocation(&self) -> u64 {
        PHYSICAL
    }
}
