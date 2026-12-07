//! Verify the parked epoch 296 prefix as an authenticated stream.
use super::*;
use std::os::unix::fs::DirBuilderExt;
use std::process::{Command, Stdio};

#[path = "holding_foundation_failed296_prefix_restore.rs"]
mod restore;
pub(super) const RESTORE: &str = restore::ACTION;

pub(super) const CHECK: &str = "holding-foundation-296-codec-prefix-poh-check";
pub(super) const ACTION: &str = "holding-foundation-296-codec-prefix-poh";
const ROOT: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-stream-v1";
const UNIT: &str = "foundation-296-retained-prefix-stream-v1.service";
const CPUS: &str = "48-55";
const MEMORY: u64 = 16 << 30;
const DISK: u64 = 128 << 20;
const CLEAR_SHA: &str = "a9b0e1361ee33a8dcef7fc11d5a1f25f2ee810c6790ebedc423d0e3e4a875bc5";
const WIRE_BYTES: u64 = 113_904_253_009;
const CUSTODY_SHA: &str = "5f73481e53ee0dd416d2ea6b3162da2879dbffc824d8f3a92f43dd9f6a18c745";
const TERMINAL_SHA: &str = "3a8acef0f473e5ac10c64d7a128ca1194671b8facc4058bf18a9a192e93c0b1c";
const VERIFIER: &str = "/var/lib/jetstreamer/horizon275-retained-poh-tools-v1/verify-retained-poh";
const VERIFIER_SHA: &str = "5f374abdae6399790f05cd0e1a3756457dee3b43d0083dfa3e70d9c186625a3b";
const REQUEST: &str = "/var/lib/jetstreamer/horizon296-assembly-sizing-review-1796646471201796264/retained-poh-request.json";
const REQUEST_SHA: &str = "9f99e8c98aa36d81af8a04a1fec1e71993ee8164886a063bf8ddedee58793bda";
const TAIL_DRAIN: &str = "/var/lib/jetstreamer/horizon296-128311552-direct-split-v2/verification-run-v1/verified-drain.json";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    admission: Option<Bound>,
}

fn anchored(path: impl Into<PathBuf>, sha256: &str) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha256.into(),
    }
}

fn report_matches(report: &Value, request: &Value) -> bool {
    report["schema"] == "horizon-retained-buckets-full-poh-v1"
        && report["epoch"] == 296
        && report["first_slot"] == 127_872_000
        && report["declared_slots"] == 432_000
        && report["retained_slots"] == 236_672
        && report["plaintext_bytes"] == scope::BYTES
        && report["plaintext_sha256"] == CLEAR_SHA
        && report["cut_slot"] == request["cut"]["slot"]
        && report["cut_blockhash"] == request["cut"]["blockhash"]
        && report["retained_end_slot"] == request["retained_end"]["slot"]
        && report["retained_end_blockhash"] == request["retained_end"]["blockhash"]
        && report["produced_blocks"]
            .as_u64()
            .is_some_and(|blocks| blocks > 0)
        && report["produced_blocks"] == report["poh_recomputed_blocks"]
        && report["complete_archive"] == false
        && report["publication_authorized"] == false
}

fn key_and_custody(plan: &Plan) -> Result<(PathBuf, Value)> {
    ensure!(
        plan.schema == "foundation-epoch296-prefix-poh-plan-v1"
            && plan.custody.sha256 == CUSTODY_SHA
            && plan.custody.path == Path::new(STATE).join("receipts")
                .join("codec-partial296-custody-191d7306c00d414d4d146311ddf6202101e560b4d71fbe8f0c591b9801a30817.json"),
        "foreign epoch 296 retained prefix"
    );
    mapping(&plan.mapping)?;
    let park = anchored(
        Path::new(scope::ROOT).join("launch.json"),
        "1d9cca3b065985961f39548ab98d364b35dc341371c94eac397a929ad4e40ea0",
    );
    let launch = saved(&park)?;
    let proof = saved(&anchored(
        Path::new(scope::ROOT).join("live-key-identity.json"),
        "010dc2da580d96d35c5743b71ab0f0ae072d6b2c464d09b100ab776d4587ea6e",
    ))?;
    let key = openpgp::key_file(Path::new(scope::ROOT), KEY, false)?;
    let secret = read_stable_bounded(&key, 65, "epoch 296 private custody key")?;
    let custody = saved(&plan.custody)?;
    let manifest = &custody["manifest"];
    ensure!(
        proof["schema"] == "foundation-epoch296-codec-partial-live-key-v1"
            && proof["launch"] == json!(park)
            && proof["owner"] == launch["actual"]
            && proof["path"] == json!(key)
            && proof["identity"] == json!(Stamp::of(&key.symlink_metadata()?))
            && proof["sha256"] == hex_lower(&Sha256::digest(&secret))
            && custody["schema"] == CUSTODY
            && custody["epoch"] == 296
            && custody["invocation_id"] == proof["owner"]["InvocationID"]
            && custody["publication_authorized"] == false
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && manifest["schema"] == MANIFEST
            && manifest["epoch"] == 296
            && manifest["format"] == FORMAT
            && manifest["object_key"] == object_key(CLEAR_SHA)
            && manifest["plaintext_length"] == scope::BYTES
            && manifest["plaintext_sha256"] == CLEAR_SHA
            && manifest["ciphertext_length"] == WIRE_BYTES
            && manifest["canonical_archive"] == false
            && manifest["resumable_checkpoint"] == false,
        "epoch 296 prefix custody or original key identity changed"
    );
    Ok((key, custody))
}

fn admitted(plan: &Plan, request: &Bound) -> Result<Bound> {
    let bound_admission = plan
        .admission
        .as_ref()
        .context("missing retained prefix PoH admission")?;
    let admission = saved(bound_admission)?;
    let drain: Bound = serde_json::from_value(admission["tail_verified_drain"].clone())?;
    ensure!(
        drain.path == Path::new(TAIL_DRAIN),
        "foreign epoch 296 tail verification"
    );
    let close = saved(&drain)?;
    let verified: Bound = serde_json::from_value(close["completion"].clone())?;
    let tail = saved(&verified)?;
    let observed = admission["recorded_unix_seconds"]
        .as_u64()
        .and_then(|start| clock().ok()?.checked_sub(start));
    ensure!(
        bound_admission.path == Path::new(ROOT).join("admission.json")
            && admission["schema"] == "foundation-epoch296-prefix-poh-admission-v1"
            && admission["custody"] == json!(plan.custody)
            && admission["request"] == json!(request)
            && admission["unit"] == UNIT
            && admission["cpus"] == CPUS
            && admission["ram_bytes"] == MEMORY
            && admission["disk_bytes"] == DISK
            && admission["publication_authorized"] == false
            && observed.is_some_and(|age| age < 90)
            && close["pid1_success_cursor"]
                .as_str()
                .is_some_and(|cursor| !cursor.is_empty())
            && tail["terminal"]["sha256"] == TERMINAL_SHA
            && tail["verified"] == true
            && tail["full_poh_verified"] == true
            && tail["positions"] == 9_583
            && tail["blocks"] == 9_300
            && tail["publication_authorized"] == false,
        "retained prefix lacks a fresh complete fit and the independently verified final tail"
    );
    accounts229::admitted_scope(UNIT, MEMORY)?;
    ensure!(
        fs::read_to_string("/proc/self/status")?
            .lines()
            .filter_map(|line| line.strip_prefix("Cpus_allowed_list:"))
            .any(|line| line.trim() == CPUS),
        "epoch 296 prefix verification escaped its assigned CPUs"
    );
    Ok(bound_admission.clone())
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    if action == RESTORE {
        return restore::run(value, spec).await;
    }
    let plan: Plan = serde_json::from_value(value)?;
    let (key, custody) = key_and_custody(&plan)?;
    let request_ref = anchored(REQUEST, REQUEST_SHA);
    let request = saved(&request_ref)?;
    let verifier_path = Path::new(VERIFIER);
    let verifier = regular_identity(verifier_path)?;
    ensure!(
        hash_and_etag(verifier_path, verifier, DEFAULT_PART_SIZE)?.sha256_hex == VERIFIER_SHA,
        "retained prefix verifier image changed"
    );
    let admission = match action {
        CHECK => {
            ensure!(
                plan.admission.is_none(),
                "check-only prefix plan carries production admission"
            );
            None
        }
        ACTION => Some(admitted(&plan, &request_ref)?),
        _ => bail!("foreign retained prefix action"),
    };
    let manifest = &custody["manifest"];
    let remote_key = object_key(CLEAR_SHA);
    let wire = manifest["ciphertext_sha256"]
        .as_str()
        .context("missing prefix ciphertext digest")?;
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing prefix ETag")?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 296 holding bucket");
    let client = s3_client(&config);
    openpgp::authenticated_head(&client, &custody, &remote_key, WIRE_BYTES, wire, etag).await?;
    let Some(admission) = admission else {
        println!(
            "{}",
            json!({"custody":plan.custody,"request":request_ref,
            "verifier":anchored(VERIFIER,VERIFIER_SHA),"ciphertext_bytes":WIRE_BYTES,
            "plaintext_bytes":scope::BYTES,"remote_head_authenticated":true,
            "payload_bytes_read":0,"publication_authorized":false})
        );
        return Ok(());
    };
    let root = Path::new(ROOT);
    private(root)?;
    let home = tempfile::tempdir_in(root)?;
    let gpg_home = home.path().join("gpg");
    fs::DirBuilder::new().mode(0o700).create(&gpg_home)?;
    let gpg = openpgp::gpg(&gpg_home, &key)?;
    let read = RemoteReadSpec {
        bucket: BUCKET,
        key: &remote_key,
        etag,
        expected_length: WIRE_BYTES,
        expected_sha256: wire,
        concurrency: 4,
    };
    let expected = request.clone();
    let (tx, rx) = std::sync::mpsc::sync_channel(1);
    openpgp::read_decrypted_with_retry(
        &client,
        read,
        RemoteRangeRetry {
            idle_timeout: Some(Duration::from_secs(40)),
            total_timeout: Some(Duration::from_secs(180)),
            range_size_limit: Some(32 << 20),
            timeout_subrange_size: Some(4 << 20),
            ..RemoteRangeRetry::default()
        },
        gpg,
        move |plaintext| {
            let output = Command::new(VERIFIER)
                .arg(REQUEST)
                .env("RAYON_NUM_THREADS", "8")
                .env("RUST_MIN_STACK", "67108864")
                .stdin(Stdio::from(plaintext))
                .stderr(Stdio::inherit())
                .output()?;
            ensure!(
                output.status.success() && output.stdout.len() < 64 << 10,
                "retained epoch 296 verifier failed or returned excessive evidence"
            );
            let report: Value = serde_json::from_slice(&output.stdout)?;
            ensure!(
                report_matches(&report, &expected),
                "retained epoch 296 PoH scope differs"
            );
            tx.send(report)
                .map_err(|_| anyhow!("retained proof receiver disappeared"))?;
            Ok(())
        },
    )
    .await?;
    openpgp::authenticated_head(&client, &custody, &remote_key, WIRE_BYTES, wire, etag).await?;
    let proof = rx
        .try_recv()
        .context("retained epoch 296 PoH result missing")?;
    let output = root.join("result.json");
    persist_with_limit(
        &output,
        &json!({
            "schema":"foundation-epoch296-prefix-stream-poh-v1","plan":spec,"custody":plan.custody,
            "admission":admission,"request":request_ref,"verifier":anchored(VERIFIER,VERIFIER_SHA),
            "invocation_id":env::var("INVOCATION_ID")?,"proof":proof,
            "remote_ciphertext_sha256_verified":true,"retained_plaintext_sha256_verified":true,
            "ciphertext_staged":false,"plaintext_staged":false,"publication_authorized":false,
        }),
        1 << 20,
    )?;
    File::open(root)?.sync_all()?;
    println!("{}", output.display());
    Ok(())
}
