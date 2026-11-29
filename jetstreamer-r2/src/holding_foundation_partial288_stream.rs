//! Stream the exact parked ciphertext through the sealed retained-bucket verifier.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding288::stream as scope;
use std::process::Stdio;
use std::sync::{Arc, OnceLock};

pub(super) const CHECK: &str = "holding-foundation-288-retained-stream-check";
pub(super) const VERIFY: &str = "holding-foundation-288-retained-stream-verify";
const VERIFIER_SHA: &str = "b24b5846593001a4bff0e94cd9a5e5327636eb4c946d649efbcd0e52fbe6ea86";
const REQUEST_SHA: &str = "6a84bb14ecd521a48236095d6517ff62bb2d5e346c6870943fec8eda86eecf54";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct StreamPlan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    admission: Option<Bound>,
}

fn executable_binding(path: PathBuf) -> Result<Bound> {
    let identity = fs::symlink_metadata(&path)?;
    ensure!(
        path.canonicalize()? == path
            && identity.is_file()
            && identity.uid() == 0
            && identity.nlink() == 1
            && identity.mode() & 0o7777 == 0o555,
        "stream executable is outside sealed custody"
    );
    let bytes = read_stable_bounded(&path, 512 << 20, "sealed stream executable")?;
    Ok(Bound {
        path,
        sha256: hex_lower(&Sha256::digest(bytes)),
    })
}

fn validate_scope(admission: &Bound, preparation: &Bound) -> Result<()> {
    let fit = saved(admission)?;
    let capacity = &fit["capacity"];
    let candidate = &fit["retained_288_stream_quote"];
    ensure!(
        fit["schema"] == scope::SCHEMA
            && fit["epoch"] == 288
            && capacity["fits"] == true
            && capacity["candidate_total_memory_bytes"] == scope::MEMORY
            && capacity["candidate_disk_bytes"] == scope::DISK
            && candidate["preparation"] == json!(preparation)
            && candidate["producer_unit"] == scope::UNIT
            && candidate["candidate_cpus"] == json!([12, 13])
            && candidate["exclusive_online_cpus"] == json!([12, 13, 76, 77])
            && candidate["local_archive_copy_bytes"] == 0
            && clock()?
                .checked_sub(
                    fit["recorded_unix_seconds"]
                        .as_u64()
                        .context("stream quote clock")?
                )
                .is_some_and(|age| age <= 900),
        "epoch 288 retained stream lacks its fresh whole-fleet admission"
    );
    let required = capacity["required_disk_bytes"]
        .as_u64()
        .context("stream quote disk")?;
    ensure!(
        fs::metadata(scope::RUN)?.dev()
            == fit["filesystem_device"]
                .as_u64()
                .context("stream filesystem")?
            && available(Path::new(scope::RUN))? >= required,
        "retained-stream filesystem changed or the admitted disk margin closed"
    );
    accounts229::admitted_scope(scope::UNIT, scope::MEMORY)?;
    ensure!(
        fs::read_to_string("/proc/self/status")?
            .lines()
            .any(|line| {
                line.strip_prefix("Cpus_allowed_list:")
                    .is_some_and(|cpus| cpus.trim() == scope::CPUS)
            }),
        "epoch 288 retained stream escaped its admitted CPUs"
    );
    Ok(())
}

fn validate_verification(value: &Value, request: &Value) -> Result<()> {
    ensure!(
        value["schema"] == "horizon-retained-buckets-verification-v1"
            && value["epoch"] == 288
            && value["first_slot"] == request["first_slot"]
            && value["declared_slots"] == request["declared_slots"]
            && value["retained_slots"] == request["retained_slots"]
            && value["retained_buckets"] == 2986
            && value["plaintext_bytes"] == CLEAR_BYTES
            && value["plaintext_sha256"] == CLEAR_SHA
            && value["cut_slot"] == request["cut"]["slot"]
            && value["cut_blockhash"] == request["cut"]["blockhash"]
            && value["retained_end_slot"] == request["retained_end"]["slot"]
            && value["retained_end_blockhash"] == request["retained_end"]["blockhash"]
            && value["complete_archive"] == false
            && value["publication_authorized"] == false,
        "retained block verification differs from the exact scope"
    );
    Ok(())
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    let plan: StreamPlan = serde_json::from_value(value)?;
    let check = action == CHECK;
    ensure!(
        plan.schema == "foundation-epoch288-retained-stream-plan-v1"
            && (check == plan.admission.is_none()),
        "epoch 288 retained-stream plan does not match its action"
    );
    mapping(&plan.mapping)?;
    let package = Path::new(scope::PACKAGE);
    let preparation = Bound {
        path: package.join("preparation.json"),
        sha256: scope::PREPARATION_SHA.into(),
    };
    let prepared = saved(&preparation)?;
    ensure!(
        prepared["schema"] == "foundation-epoch288-retained-stream-preparation-v1"
            && prepared["epoch"] == 288
            && prepared["encrypted_custody"] == json!(plan.custody)
            && prepared["staging_archive_bytes"] == 0,
        "foreign epoch 288 retained-stream preparation"
    );
    let request = Bound {
        path: package.join("request.json"),
        sha256: REQUEST_SHA.into(),
    };
    let expected = saved(&request)?;
    ensure!(
        expected["epoch"] == 288
            && expected["plaintext_bytes"] == CLEAR_BYTES
            && expected["plaintext_sha256"] == CLEAR_SHA,
        "epoch 288 retained-stream plaintext identity changed"
    );
    let verifier = executable_binding(package.join("verify-retained-buckets"))?;
    ensure!(
        verifier.sha256 == VERIFIER_SHA,
        "unsealed retained-bucket verifier"
    );

    let launch = load_park_launch()?;
    let park_spec: Bound = serde_json::from_value(launch["spec"].clone())?;
    ensure!(
        plan.custody.path == recovery::receipt_path(&park_spec)
            && saved(&park_spec)?["mapping"] == json!(plan.mapping),
        "foreign retained-stream custody receipt"
    );
    let custody = saved(&plan.custody)?;
    manifest_scope(&custody, &launch)?;
    recovery::verify_recovered(&custody, &launch)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign retained-stream R2 bucket");
    let client = s3_client(&config);

    if check {
        authenticate(&client, &custody, &launch).await?;
        println!(
            "{}",
            json!({
                "schema":"foundation-epoch288-retained-stream-preflight-v1","epoch":288,
                "plan":spec,"preparation":preparation,"custody":plan.custody,"request":request,
                "verifier":verifier,"authenticated_manifest_and_head":true,
                "payload_bytes_read":0,"publication_authorized":false,"remote_mutations":false
            })
        );
        return Ok(());
    }

    let admission = plan
        .admission
        .context("missing retained-stream admission")?;
    validate_scope(&admission, &preparation)?;
    let run = Path::new(scope::RUN);
    private(run)?;
    let invocation = env::var("INVOCATION_ID")?;
    let registration = run.join(format!("registration-{invocation}.json"));
    let completion = run.join(format!("completion-{invocation}.json"));
    ensure!(
        !registration.try_exists()? && !completion.try_exists()?,
        "retained-stream invocation reused"
    );
    persist(
        &registration,
        &json!({
            "schema":"foundation-epoch288-retained-stream-registration-v1","unit":scope::UNIT,
            "invocation_id":invocation,"main_pid":std::process::id(),"admission":admission,
            "plan":spec,"executable":executable_binding(env::current_exe()?)?,
            "local_archive_copy_bytes":0,"publication_authorized":false
        }),
    )?;

    authenticate(&client, &custody, &launch).await?;
    let key_file = openpgp::key_file(Path::new(ROOT), KEY, false)?;
    let home = tempfile::Builder::new().prefix(".gpg-").tempdir_in(run)?;
    let manifest = &custody["manifest"];
    let key = object_key();
    let spec_read = RemoteReadSpec {
        bucket: BUCKET,
        key: &key,
        etag: manifest["object_etag"]
            .as_str()
            .context("missing retained ciphertext ETag")?,
        expected_length: manifest["ciphertext_length"]
            .as_u64()
            .context("missing retained ciphertext length")?,
        expected_sha256: manifest["ciphertext_sha256"]
            .as_str()
            .context("missing retained ciphertext SHA-256")?,
        concurrency: 2,
    };
    let result = Arc::new(OnceLock::new());
    let consumed = Arc::clone(&result);
    let worker = verifier.path.clone();
    let arguments = request.path.clone();
    openpgp::read_decrypted(
        &client,
        spec_read,
        openpgp::gpg(home.path(), &key_file)?,
        move |plain| {
            let output = Command::new(&worker)
                .arg(arguments)
                .env_clear()
                .stdin(Stdio::from(plain))
                .stdout(Stdio::piped())
                .stderr(Stdio::inherit())
                .output()?;
            ensure!(
                output.status.success(),
                "retained-bucket verifier failed: {}",
                output.status
            );
            let observed: Value = serde_json::from_slice(&output.stdout)?;
            validate_verification(&observed, &expected)?;
            consumed
                .set(observed)
                .map_err(|_| anyhow!("duplicate retained-stream result"))
        },
    )
    .await?;
    authenticate(&client, &custody, &launch).await?;
    let verified = result
        .get()
        .context("missing retained-bucket verification")?;
    persist(
        &completion,
        &json!({
            "schema":"foundation-epoch288-retained-stream-completion-v1","epoch":288,
            "plan":spec,"admission":admission,"custody":plan.custody,"request":request,
            "verifier":verifier,"invocation_id":invocation,"verification":verified,
            "ciphertext_sha256_verified":true,"openpgp_authenticated":true,
            "manifest_and_head_rechecked":true,"local_archive_copy_bytes":0,
            "remote_mutations":false,"publication_authorized":false
        }),
    )?;
    println!("{}", completion.display());
    Ok(())
}
