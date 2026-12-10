//! Live booking for the independent strict overlap of the completed token trial.
use super::*;

pub(in super::super) const UNIT: &str = "foundation-229-98978313-overlap-strict-v1.service";
pub(in super::super) const CPUS: &str = "20-21";
pub(in super::super) const EXCLUSIVE: &str = "20-21,84-85";
const ROOT: &str = "/var/lib/jetstreamer/horizon229-98978313-segment-verification-v1/overlap-kit";
const LAUNCH_SHA: &str = "dc0f42323d4b47d1c83984738ef93c6a48637d7c026344df8c867a2f104c5539";
const IMAGE_SHA: &str = "74317430f39b7f335a4e4ff3d0e6b2475e134df5bbdb6cacfbd79a93c7c5d23d";
const TERMINAL_SHA: &str = "884cbe6a75d00a7f8b4a67a3fb8b46737dc37e0c34eeeb6e2e61f912c455737c";
const DRAIN_SHA: &str = "bc7f2670869f1e12e42fa0334ab57505337b3226034ac468dc62112aaefa48b7";
const COMMAND: &str = "compare-229-98978313-token-retained-overlap";

pub(in super::super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(ROOT);
    let launch = Bound::new(root.join("strict-launch.json"), LAUNCH_SHA);
    let registered = launch.sealed()?;
    let admission = member(root, &registered["admission"], "strict-admission.json")?.sealed()?;
    let image = Bound::new(root.join("horizon266-overlap-compare"), IMAGE_SHA);
    image.artifact()?;
    let terminal = binding(&admission["terminal"])?;
    let drain = binding(&admission["prerequisite"])?;
    ensure!(
        terminal.sha256 == TERMINAL_SHA
            && drain.sha256 == DRAIN_SHA
            && terminal.sealed()?["terminal_checkpoint_verified"] == true
            && drain.sealed()?["producer_terminal"] == json!(terminal),
        "epoch 229 comparator lost its verified terminal or PoH drain"
    );
    let argv = [
        image.path.to_str().context("comparator path")?,
        COMMAND,
        TERMINAL_SHA,
        DRAIN_SHA,
    ];
    ensure!(
        admission["unit"] == UNIT
            && admission["ram"] == MEMORY
            && admission["evidence_bytes"] == DISK
            && admission["cpus"] == json!([20, 21])
            && admission["siblings"] == json!([84, 85])
            && admission["boot"] == fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim()
            && admission["argv"] == json!(argv)
            && admission["publication_authorized"] == false
            && registered["publication_authorized"] == false,
        "epoch 229 token-trial overlap booking differs"
    );
    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},RuntimeMaxUSec,PrivateNetwork"),
    )?;
    let iid = text(&registered["owner"], "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    ensure!(
        [
            "Id",
            "InvocationID",
            "MainPID",
            "ControlGroup",
            "AllowedCPUs",
            "MemoryMax",
            "MemorySwapMax"
        ]
        .into_iter()
        .all(|k| !owner[k].is_null() && owner[k] == registered["owner"][k])
            && owner["AllowedCPUs"] == CPUS
            && owner["RuntimeMaxUSec"] == "55min"
            && owner["PrivateNetwork"] == "yes"
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == (argv.join("\0") + "\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 229 token-trial comparator process or limits changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
