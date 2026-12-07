//! Account for the exact generation-pinned successor bootstrap while it downloads.
use super::*;

pub(super) const UNIT: &str = "foundation-296-128287189-successor-bootstrap-intake-v1.service";
pub(super) const CPUS: &str = "36-37";
pub(super) const EXCLUSIVE: &str = "36-37,100-101";
const MEMORY: u64 = 4 << 30;
const SIZE: u64 = 21_566_500_335;
pub(super) const DISK: u64 = SIZE + (128 << 20);
const STATE: &str = "/var/lib/jetstreamer/horizon296-128287189-successor-bootstrap-intake-v1";
const DESTINATION: &str = "/home/ubuntu/.jetstreamer-private/epoch296-128287189-single-copy-bootstrap-intake-v1/snapshot-128287189-6Go3h1YcqoyVeYwJedQNDps127vxcuLX2xvXQqJHrFeN.tar.zst";
const RECEIPT: &str = "/home/ubuntu/.jetstreamer-private/epoch296-128287189-single-copy-bootstrap-intake-v1/gcs-restore.json";
const URI: &str = "gs://mainnet-beta-ledger-us-ny5/127870084/hourly/snapshot-128287189-6Go3h1YcqoyVeYwJedQNDps127vxcuLX2xvXQqJHrFeN.tar.zst#1649156945100212";
const PYTHON: &str = "/usr/bin/python3";
const GCLOUD: &str = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud";
const RECEIVER: &str = "/var/lib/jetstreamer/horizon296-128258593-single-copy-intake-preparation-v1/restore_single_copy.py";
const RECEIVER_SHA: &str = "e27f8b7b6a0a7989a294837c90c7ab1c1c63ea25b57699289ef128486d00a69e";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon296-post128287189-source-preparation-v1/source.json";
const SOURCE_SHA: &str = "9eaac0cc8dac7d458f896b53041171137ce620bde1c65c29152d13eb15b0232a";

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(STATE);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let recorded = launch.sealed()?;
    let admission = binding(&recorded["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 296 intake admission"
    );
    let admitted = admission.sealed()?;
    let source = Bound::new(SOURCE, SOURCE_SHA);
    let proof = source.sealed()?;
    let receiver = Bound::new(RECEIVER, RECEIVER_SHA);
    receiver.artifact()?;
    ensure!(
        admitted["schema"]
            == "foundation-epoch296-128287189-single-copy-bootstrap-intake-admission-v1"
            && admitted["source"] == json!(source)
            && admitted["receiver"] == json!(receiver)
            && admitted["identity"] == proof["gcs"][0]["object"]
            && admitted["versioned_uri"] == URI
            && admitted["destination"] == DESTINATION
            && admitted["receipt"] == RECEIPT
            && admitted["ram_bytes"] == MEMORY
            && admitted["home_bytes"] == DISK
            && admitted["maximum_elapsed_seconds"] == 1250
            && admitted["cpus"] == json!([36, 37])
            && admitted["publication_authorized"] == false
            && admitted["replay_admitted"] == false,
        "epoch 296 successor intake scope or charges changed",
    );
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS,
        "epoch 296 intake CPU group changed"
    );
    for field in [
        "Id",
        "ActiveState",
        "MainPID",
        "InvocationID",
        "AllowedCPUs",
        "MemoryMax",
        "MemorySwapMax",
        "ControlGroup",
    ] {
        ensure!(
            owner[field] == recorded["owner"][field],
            "epoch 296 intake owner changed {field}"
        );
    }
    let pid = text(&owner, "MainPID")?.parse()?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let ticks = process_ticks(pid)?;
    let floor = num(&admitted, "minimum_free_bytes")?.to_string();
    let argv = [
        PYTHON,
        "-IB",
        RECEIVER,
        "--gcloud-bin",
        GCLOUD,
        "--gcloud-account",
        text(&admitted, "account")?,
        "--billing-project",
        text(&admitted, "billing_project")?,
        "--versioned-uri",
        URI,
        "--destination",
        DESTINATION,
        "--expected-size",
        "21566500335",
        "--expected-crc32c",
        "pmMTfA==",
        "--expected-md5",
        "HZWMeIqPzdHAvMS4IVpFNg==",
        "--receipt",
        RECEIPT,
        "--filesystem",
        "/",
        "--minimum-free-bytes",
        &floor,
    ]
    .join("\0")
        + "\0";
    let python = Path::new(PYTHON).canonicalize()?;
    ensure!(
        recorded["process_start_ticks"] == ticks
            && fs::read_link(proc.join("exe"))? == python
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&python)?
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 296 intake executable or arguments changed",
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
