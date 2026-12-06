//! Capacity accounting for custody of the closed private epoch 266 window.
use super::*;

pub const WINDOW_115046201_FIXTURE: Option<&str> =
    option_env!("JETSTREAMER_EPOCH266_115046201_CUSTODY_FIXTURE_SHA256");
pub const WINDOW_115046201: bool = WINDOW_115046201_FIXTURE.is_some();
pub const WINDOW_115034707_FIXTURE: Option<&str> =
    option_env!("JETSTREAMER_EPOCH266_115034707_CUSTODY_FIXTURE_SHA256");
pub const WINDOW_115034707: bool = WINDOW_115034707_FIXTURE.is_some();
pub const WINDOW_115052244_FIXTURE: Option<&str> =
    option_env!("JETSTREAMER_EPOCH266_115052244_CUSTODY_FIXTURE_SHA256");
pub const WINDOW_115052244: bool = WINDOW_115052244_FIXTURE.is_some();
pub const WINDOW_115057217_FIXTURE: Option<&str> =
    option_env!("JETSTREAMER_EPOCH266_115057217_CUSTODY_FIXTURE_SHA256");
pub const WINDOW_115057217: bool = WINDOW_115057217_FIXTURE.is_some();
pub const WINDOW_115063169_FIXTURE: Option<&str> =
    option_env!("JETSTREAMER_EPOCH266_115063169_CUSTODY_FIXTURE_SHA256");
pub const WINDOW_115063169: bool = WINDOW_115063169_FIXTURE.is_some();
const _: () = assert!(
    WINDOW_115046201 as u8
        + WINDOW_115034707 as u8
        + WINDOW_115052244 as u8
        + WINDOW_115057217 as u8
        + WINDOW_115063169 as u8
        <= 1
);

pub const LAST_SLOT: u64 = if WINDOW_115063169 {
    115_063_169
} else if WINDOW_115057217 {
    115_057_217
} else if WINDOW_115052244 {
    115_052_244
} else if WINDOW_115034707 {
    115_034_707
} else if WINDOW_115046201 {
    115_046_201
} else {
    115_040_225
};
pub(super) const FLAG: &str = if WINDOW_115063169 {
    "--archive266-115063169-custody-quote"
} else if WINDOW_115057217 {
    "--archive266-115057217-custody-quote"
} else if WINDOW_115052244 {
    "--archive266-115052244-custody-quote"
} else if WINDOW_115034707 {
    "--archive266-115034707-custody-quote"
} else if WINDOW_115046201 {
    "--archive266-115046201-custody-quote"
} else {
    "--archive266-115040225-custody-quote"
};
pub const UNIT: &str = if WINDOW_115063169 {
    "foundation-266-115063169-archive-custody-v1.service"
} else if WINDOW_115057217 {
    "foundation-266-115057217-archive-custody-v1.service"
} else if WINDOW_115052244 {
    "foundation-266-115052244-archive-custody-v1.service"
} else if WINDOW_115034707 {
    "foundation-266-115034707-archive-custody-v1.service"
} else if WINDOW_115046201 {
    "foundation-266-115046201-archive-custody-v1.service"
} else {
    "foundation-266-115040225-archive-custody-v1.service"
};
pub const ROOT: &str = if WINDOW_115063169 {
    "/var/lib/jetstreamer/horizon266-115063169-archive-custody-v1"
} else if WINDOW_115057217 {
    "/var/lib/jetstreamer/horizon266-115057217-archive-custody-v1"
} else if WINDOW_115052244 {
    "/var/lib/jetstreamer/horizon266-115052244-archive-custody-v1"
} else if WINDOW_115034707 {
    "/var/lib/jetstreamer/horizon266-115034707-archive-custody-v1"
} else if WINDOW_115046201 {
    "/var/lib/jetstreamer/horizon266-115046201-archive-custody-v1"
} else {
    "/var/lib/jetstreamer/horizon266-115040225-archive-custody-v1"
};
pub const PARK: &str = if WINDOW_115063169 {
    "holding-foundation-266-115063169-park"
} else if WINDOW_115057217 {
    "holding-foundation-266-115057217-park"
} else if WINDOW_115052244 {
    "holding-foundation-266-115052244-park"
} else if WINDOW_115034707 {
    "holding-foundation-266-115034707-park"
} else if WINDOW_115046201 {
    "holding-foundation-266-115046201-park"
} else {
    "holding-foundation-266-115040225-park"
};
pub const CPUS: &str = if WINDOW_115057217 || WINDOW_115063169 {
    "12-13"
} else if WINDOW_115046201 || WINDOW_115034707 || WINDOW_115052244 {
    "20-21"
} else {
    "56-57"
};
pub(super) const EXCLUSIVE: &str = if WINDOW_115057217 || WINDOW_115063169 {
    "12-13,76-77"
} else if WINDOW_115046201 || WINDOW_115034707 || WINDOW_115052244 {
    "20-21,84-85"
} else {
    "56-57,120-121"
};
pub const TMPFS_BYTES: u64 = (if WINDOW_115063169 {
    33
} else if WINDOW_115057217 {
    32
} else if WINDOW_115052244 {
    28
} else if WINDOW_115034707 {
    22
} else if WINDOW_115046201 {
    27
} else {
    25
}) << 30;
pub const MEMORY: u64 = TMPFS_BYTES + (3 << 30);
pub const DISK: u64 = 64 << 20;
pub const SCHEMA: &str = if WINDOW_115063169 {
    "foundation-epoch266-115063169-archive-custody-roster-v1"
} else if WINDOW_115057217 {
    "foundation-epoch266-115057217-archive-custody-roster-v1"
} else if WINDOW_115052244 {
    "foundation-epoch266-115052244-archive-custody-roster-v1"
} else if WINDOW_115034707 {
    "foundation-epoch266-115034707-archive-custody-roster-v1"
} else if WINDOW_115046201 {
    "foundation-epoch266-115046201-archive-custody-roster-v1"
} else {
    "foundation-epoch266-115040225-archive-custody-roster-v1"
};
pub const ADMISSION_SCHEMA: &str = if WINDOW_115063169 {
    "foundation-epoch266-115063169-archive-custody-admission-v1"
} else if WINDOW_115057217 {
    "foundation-epoch266-115057217-archive-custody-admission-v1"
} else if WINDOW_115052244 {
    "foundation-epoch266-115052244-archive-custody-admission-v1"
} else if WINDOW_115034707 {
    "foundation-epoch266-115034707-archive-custody-admission-v1"
} else if WINDOW_115046201 {
    "foundation-epoch266-115046201-archive-custody-admission-v1"
} else {
    "foundation-epoch266-115040225-archive-custody-admission-v1"
};
pub const PLAN_SCHEMA: &str = if WINDOW_115063169 {
    "foundation-epoch266-115063169-archive-custody-plan-v1"
} else if WINDOW_115057217 {
    "foundation-epoch266-115057217-archive-custody-plan-v1"
} else if WINDOW_115052244 {
    "foundation-epoch266-115052244-archive-custody-plan-v1"
} else if WINDOW_115034707 {
    "foundation-epoch266-115034707-archive-custody-plan-v1"
} else if WINDOW_115046201 {
    "foundation-epoch266-115046201-archive-custody-plan-v1"
} else {
    "foundation-epoch266-115040225-archive-custody-plan-v1"
};
pub const LAUNCH_SCHEMA: &str = if WINDOW_115063169 {
    "foundation-epoch266-115063169-archive-custody-launch-v1"
} else if WINDOW_115057217 {
    "foundation-epoch266-115057217-archive-custody-launch-v1"
} else if WINDOW_115052244 {
    "foundation-epoch266-115052244-archive-custody-launch-v1"
} else if WINDOW_115034707 {
    "foundation-epoch266-115034707-archive-custody-launch-v1"
} else if WINDOW_115046201 {
    "foundation-epoch266-115046201-archive-custody-launch-v1"
} else {
    "foundation-epoch266-115040225-archive-custody-launch-v1"
};
pub const SOURCE_PATH: &str = if WINDOW_115063169 {
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115063169-extension-v1/output/epoch-266-slots-114988961-115063169.jet"
} else if WINDOW_115057217 {
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115057217-extension-v1/output/epoch-266-slots-114988961-115057217.jet"
} else if WINDOW_115052244 {
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115052244-extension-v1/output/epoch-266-slots-114988961-115052244.jet"
} else if WINDOW_115034707 {
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115034707-extension-v1/output/epoch-266-slots-114988961-115034707.jet"
} else if WINDOW_115046201 {
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115046201-extension-v1/output/epoch-266-slots-114988961-115046201.jet"
} else {
    "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115040225-extension-v1/output/epoch-266-slots-114988961-115040225.jet"
};
pub const SOURCE_BYTES: u64 = if WINDOW_115063169 {
    34_576_650_598
} else if WINDOW_115057217 {
    31_760_418_448
} else if WINDOW_115052244 {
    29_518_620_146
} else if WINDOW_115034707 {
    21_599_632_357
} else if WINDOW_115046201 {
    26_789_409_643
} else {
    24_027_649_018
};
pub const SOURCE_SHA: &str = if WINDOW_115063169 {
    "9c364c4b8b87cca079b0ba2423d6d03b599631a57a54c461b693f62a29f429ff"
} else if WINDOW_115057217 {
    "14dd89d05f2566d7a73e9cfaede741d3878c7aaab8c2f34a34ebf78a302db284"
} else if WINDOW_115052244 {
    "4780e216e67e8ffaf13379dd842454e92d7a569a50e79493bacb049895f6c6b4"
} else if WINDOW_115034707 {
    "12324eaa22d432f5a1c4d3bf2e764541de58b5337fccdad2b437d7f30b48dc41"
} else if WINDOW_115046201 {
    "1f113f7ef862556ab522392ac5261ecb1b055d9b1f4e2ddefdb57d43cc45b09b"
} else {
    "493d25fe6d487ad63aef9a1b1b64136b276357fbb2921a0ef2e974f9c902eda6"
};
pub const PREPARATION: (&str, &str) = if WINDOW_115063169 {
    (
        "/var/lib/jetstreamer/horizon266-115063169-archive-holding-preparation-v1/preparation.json",
        "49497f5d119d783b0da0fe4c1d8bee8d87633bdd523aea2f45200864c39cf5ac",
    )
} else if WINDOW_115057217 {
    (
        "/var/lib/jetstreamer/horizon266-115057217-archive-holding-preparation-v1/custody-source.json",
        "91212c6fa9efd380295bdcb0b6bdc647af6880148e510834e07b214c777fb672",
    )
} else if WINDOW_115052244 {
    (
        "/var/lib/jetstreamer/horizon266-115052244-archive-holding-preparation-v1/preparation.json",
        "1b963210ba0f3a5b7015e82ef5441f301147168eb1e8986ff94a017ef0d27dc9",
    )
} else if WINDOW_115034707 {
    (
        "/var/lib/jetstreamer/horizon266-115034707-archive-holding-preparation-v1/preparation.json",
        "cc15e7dcfb821778fbf2acf9ae9f1244e3fb2f0bbab650976d0e1b60c4d3905f",
    )
} else if WINDOW_115046201 {
    (
        "/var/lib/jetstreamer/horizon266-115046201-archive-holding-preparation-v1/preparation.json",
        "8863a3ed1474941ef5051237e9ae0b38acbc763703161fead99c0cc8d66eb19f",
    )
} else {
    (
        "/var/lib/jetstreamer/horizon266-115040225-archive-holding-preparation-v1/preparation.json",
        "00326e54210b9496f9f5b473f43c5a4626b417d934245afa7567da4e09b89f7f",
    )
};

fn preparation() -> Bound {
    Bound::new(PREPARATION.0, PREPARATION.1)
}

pub(super) fn source() -> Result<Bound> {
    let reference = preparation();
    let proof = reference.sealed()?;
    let archive = &proof["archive"];
    let path = Path::new(SOURCE_PATH);
    let (device, inode, bytes, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) =
        identity(path)?;
    ensure!(
        proof["schema"] == "foundation-epoch266-retained-overlap-holding-preparation-v1"
            && proof["retirement_authorized"] == false
            && archive["path"] == SOURCE_PATH
            && archive["sha256"] == SOURCE_SHA
            && path.canonicalize()? == path
            && (bytes, uid, mode, links) == (SOURCE_BYTES, 1000, 0o100644, 1)
            && archive["identity"]
                == json!({
                    "device":device,"inode":inode,"bytes":bytes,
                    "mtime_ns":i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns),
                    "ctime_ns":i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns),
                }),
        "epoch 266 custody requires the exact closed private archive"
    );
    Ok(reference)
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(ROOT);
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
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
            && admitted["unit"] == UNIT
            && admitted["source"] == json!(source()?)
            && admitted["retirement_authorized"] == false
            && body["schema"] == PLAN_SCHEMA
            && body["admission"] == json!(admission)
            && quote["schema"] == SCHEMA
            && quote["epoch266_retained_archive_custody_quote"]["unit"] == UNIT
            && quote["capacity"]["fits"] == true
            && quote["capacity"]["candidate_disk_bytes"] == DISK
            && quote["capacity"]["candidate_total_memory_bytes"] == MEMORY,
        "epoch 266 archive custody does not match its admission"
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
            "epoch 266 archive custody changed {field}"
        );
    }
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let expected = [
        image
            .path
            .to_str()
            .context("invalid epoch 266 custody image")?,
        PARK,
        plan.path
            .to_str()
            .context("invalid epoch 266 custody plan")?,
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
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 266 archive custody executable or command changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
