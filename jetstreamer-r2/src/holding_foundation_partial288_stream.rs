//! Stream the exact parked ciphertext through the sealed retained-bucket verifier.
use super::*;
use horizon_singleton211_launch::native262::foundation_roster::holding288::stream as scope;
use std::process::Stdio;
use std::sync::{Arc, OnceLock};

const CHECK: &str = "holding-foundation-288-retained-stream-check";
const VERIFY: &str = "holding-foundation-288-retained-stream-verify";
const CHECK_OVERLAP: &str = "holding-foundation-288-retained-overlap-check";
const COMPARE: &str = "holding-foundation-288-retained-overlap-compare";
const VERIFIER_SHA: &str = "b24b5846593001a4bff0e94cd9a5e5327636eb4c946d649efbcd0e52fbe6ea86";
const REQUEST_SHA: &str = "6a84bb14ecd521a48236095d6517ff62bb2d5e346c6870943fec8eda86eecf54";
const OVERLAP_PACKAGE: &str =
    "/var/lib/jetstreamer/horizon288-retained-overlap-qualification-v1/sealed";
const OVERLAP_SHA: &str = "06da02be2775175675cc26b9bc53ff15ed6e6dfeb8746ee174f3af5c031d82be";
const OVERLAP_QUALIFICATION_SHA: &str =
    "d29303e87724bc5782d6bbd47ca05717362a6d3255ff55011d387b26080d5be6";
const RETAINED_REFERENCE_SHA: &str =
    "3093febc7921eea3e2be619dd53ab974fa1a0580b4bfbf119b456dd2e4408fe1";
const FIRST: u64 = 124_791_515;
const RETAINED_LAST: u64 = 124_798_207;
const TAIL_LAST: u64 = 124_854_441;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct StreamPlan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    admission: Option<Bound>,
    #[serde(default)]
    tail: Option<Tail>,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Tail {
    archive: PathBuf,
    identity: Stamp,
    manifest: Bound,
}

impl Tail {
    fn check_identity(&self) -> Result<()> {
        let metadata = fs::symlink_metadata(&self.archive)?;
        ensure!(
            self.archive
                .starts_with("/home/ubuntu/.jetstreamer-private")
                && self.archive.canonicalize()? == self.archive
                && self
                    .archive
                    .extension()
                    .is_some_and(|extension| extension == "jet")
                && metadata.is_file()
                && metadata.nlink() == 1
                && Stamp::of(&metadata) == self.identity,
            "epoch 288 tail archive identity differs"
        );
        Ok(())
    }

    fn verify_manifest(&self) -> Result<Value> {
        let manifest = saved(&self.manifest)?;
        ensure!(
            manifest["epoch"] == 288
                && manifest["output_slot_start"] == FIRST
                && manifest["output_slot_count"] == TAIL_LAST - FIRST + 1
                && manifest["runtime"]["runtime_profile"] == "solana-v1.8.11"
                && manifest["bootstrap"]["slot"] == FIRST - 1
                && manifest["bootstrap"]["accounts_hash"]
                    == "J14j2egD5xa9L5XcxMzpLDWe7c4YTEYM67LcKM4nwHKv"
                && manifest["bootstrap"]["last_blockhash"]
                    == "4nj9cS2PYxcukSvLZMLPR11VnwdtMDvptieToqymJw1B"
                && manifest["terminal"]["slot"] == TAIL_LAST
                && manifest["terminal"]["accounts_hash"]
                    == "AxbSfw4JEq75DpURGdUxmFUN6C5uLwiRiLPyGaRCfT93"
                && manifest["terminal"]["last_blockhash"]
                    == "Dy4L8qSkvmcCX4G7PiafDCgXcQxVWBWygadSeHtnxCYH"
                && manifest["worker_executable_sha256"]
                    .as_str()
                    .is_some_and(digest),
            "epoch 288 tail manifest differs from the qualified endpoints"
        );
        self.check_identity()?;
        let (sha, bytes) = crate::current_reader::hash_file(&self.archive)?;
        ensure!(
            manifest["archive_sha256"] == sha && bytes == self.identity.length,
            "epoch 288 tail archive differs from its manifest"
        );
        self.check_identity()?;
        Ok(manifest)
    }
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | VERIFY | CHECK_OVERLAP | COMPARE)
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

fn validate_comparison(
    value: &Value,
    request: &Value,
    tail: &Tail,
    manifest: &Value,
) -> Result<()> {
    let overlap = &value["overlap"];
    let image_identity = &value["tail"]["identity"];
    ensure!(
        value["schema"] == "foundation-epoch288-retained-tail-overlap-v1"
            && value["epoch"] == 288
            && value["retained_request_sha256"] == REQUEST_SHA
            && value["tail"]["path"] == json!(tail.archive)
            && image_identity["device"] == tail.identity.device
            && image_identity["inode"] == tail.identity.inode
            && image_identity["bytes"] == tail.identity.length
            && image_identity["mtime_ns"] == json!(tail.identity.mtime_ns)
            && image_identity["ctime_ns"] == json!(tail.identity.ctime_ns)
            && value["tail"]["worker_sha256"] == manifest["worker_executable_sha256"]
            && overlap["first_slot"] == FIRST
            && overlap["last_slot"] == RETAINED_LAST
            && overlap["positions"] == RETAINED_LAST - FIRST + 1
            && overlap["normalized_sha256"].as_str().is_some_and(digest)
            && overlap["terminal_blockhash"] == request["retained_end"]["blockhash"]
            && overlap["retained_plaintext_bytes"] == CLEAR_BYTES
            && overlap["retained_plaintext_sha256"] == CLEAR_SHA
            && overlap["tail_raw_write_start"] == manifest["emitted_raw_write_versions"]["start"]
            && value["full_tail_verified"] == false
            && value["publication_authorized"] == false,
        "epoch 288 overlap result differs from the admitted retained stream or tail"
    );
    Ok(())
}

fn overlap_reference() -> Bound {
    Bound {
        path: Path::new(scope::RUN).join("completion-f102df3e528d436dadf6f0c2044b5f35.json"),
        sha256: RETAINED_REFERENCE_SHA.into(),
    }
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    let plan: StreamPlan = serde_json::from_value(value)?;
    let check = matches!(action, CHECK | CHECK_OVERLAP);
    let compare = matches!(action, COMPARE | CHECK_OVERLAP);
    ensure!(
        plan.schema == "foundation-epoch288-retained-stream-plan-v1"
            && check == plan.admission.is_none()
            && (action == COMPARE) == plan.tail.is_some(),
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
    let verifier = if compare {
        let package = Path::new(OVERLAP_PACKAGE);
        let qualification = saved(&Bound {
            path: package.join("qualification.json"),
            sha256: OVERLAP_QUALIFICATION_SHA.into(),
        })?;
        let verifier = executable_binding(package.join("horizon266-overlap-compare"))?;
        ensure!(
            verifier.sha256 == OVERLAP_SHA
                && qualification["files"]["horizon266-overlap-compare"] == OVERLAP_SHA
                && qualification["normalized_positions"] == RETAINED_LAST - FIRST + 1
                && qualification["fixture_verified_shifted_cursors_and_account_mismatch_rejection"]
                    == true,
            "unsealed epoch 288 overlap comparator"
        );
        verifier
    } else {
        let verifier = executable_binding(package.join("verify-retained-buckets"))?;
        ensure!(
            verifier.sha256 == VERIFIER_SHA,
            "unsealed retained-bucket verifier"
        );
        verifier
    };
    let retained_reference = compare.then(overlap_reference);
    let previous = retained_reference.as_ref().map(saved).transpose()?;
    if let Some(previous) = &previous {
        ensure!(
            previous["schema"] == "foundation-epoch288-retained-stream-completion-v1"
                && previous["request"] == json!(request)
                && previous["custody"] == json!(plan.custody)
                && previous["ciphertext_sha256_verified"] == true
                && previous["openpgp_authenticated"] == true,
            "foreign epoch 288 retained-byte reference"
        );
        validate_verification(&previous["verification"], &expected)?;
    }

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
                "payload_bytes_read":0,"overlap_comparator":compare,"retained_reference":retained_reference,
                "publication_authorized":false,"remote_mutations":false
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
            "local_archive_copy_bytes":0,"publication_authorized":false,"tail":plan.tail
        }),
    )?;

    let tail_manifest = plan.tail.as_ref().map(Tail::verify_manifest).transpose()?;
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
    let tail = plan.tail.clone().zip(tail_manifest);
    openpgp::read_decrypted(
        &client,
        spec_read,
        openpgp::gpg(home.path(), &key_file)?,
        move |plain| {
            let mut command = Command::new(&worker);
            if let Some((tail, _)) = &tail {
                command
                    .arg("compare-288-retained-overlap")
                    .arg(&tail.archive);
            } else {
                command.arg(arguments);
            }
            let output = command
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
            if let Some((tail, manifest)) = &tail {
                validate_comparison(&observed, &expected, tail, manifest)?;
            } else {
                validate_verification(&observed, &expected)?;
            }
            consumed
                .set(observed)
                .map_err(|_| anyhow!("duplicate retained-stream result"))
        },
    )
    .await?;
    authenticate(&client, &custody, &launch).await?;
    if let Some(tail) = &plan.tail {
        tail.check_identity()?;
    }
    let verified = result
        .get()
        .context("missing retained-bucket verification")?;
    let (verification, overlap) = previous.as_ref().map_or((verified, None), |previous| {
        (&previous["verification"], Some(verified))
    });
    persist(
        &completion,
        &json!({
            "schema":"foundation-epoch288-retained-stream-completion-v1","epoch":288,
            "plan":spec,"admission":admission,"custody":plan.custody,"request":request,
            "verifier":verifier,"invocation_id":invocation,"verification":verification,
            "overlap_comparison":overlap,"retained_reference":retained_reference,"tail":plan.tail,
            "ciphertext_sha256_verified":true,"openpgp_authenticated":true,
            "manifest_and_head_rechecked":true,"local_archive_copy_bytes":0,
            "remote_mutations":false,"publication_authorized":false
        }),
    )?;
    println!("{}", completion.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn overlap_requires_the_exact_tail_and_all_positions() {
        let tail = Tail {
            archive: "/home/ubuntu/.jetstreamer-private/fixture/epoch-288.jet".into(),
            identity: Stamp {
                device: 1,
                inode: 2,
                length: 3,
                uid: 1000,
                gid: 1000,
                mode: 0o600,
                links: 1,
                mtime_ns: 4,
                ctime_ns: 5,
            },
            manifest: Bound {
                path: "/unused".into(),
                sha256: "a".repeat(64),
            },
        };
        let worker = "b".repeat(64);
        let request = json!({"retained_end":{"blockhash":"retained-end"}});
        let manifest =
            json!({"worker_executable_sha256":worker,"emitted_raw_write_versions":{"start":10}});
        let mut proof = json!({
            "schema":"foundation-epoch288-retained-tail-overlap-v1","epoch":288,
            "retained_request_sha256":REQUEST_SHA,
            "tail":{"path":tail.archive,"worker_sha256":worker,"identity":{"device":1,"inode":2,"bytes":3,"mtime_ns":4,"ctime_ns":5}},
            "overlap":{"first_slot":FIRST,"last_slot":RETAINED_LAST,"positions":6693,
                "retained_plaintext_bytes":CLEAR_BYTES,"retained_plaintext_sha256":CLEAR_SHA,
                "normalized_sha256":"c".repeat(64),"terminal_blockhash":"retained-end","tail_raw_write_start":10},
            "full_tail_verified":false,"publication_authorized":false,
        });
        assert!(validate_comparison(&proof, &request, &tail, &manifest).is_ok());
        proof["overlap"]["positions"] = json!(6692);
        assert!(validate_comparison(&proof, &request, &tail, &manifest).is_err());
        proof["overlap"]["positions"] = json!(6693);
        proof["tail"]["identity"]["inode"] = json!(99);
        assert!(validate_comparison(&proof, &request, &tail, &manifest).is_err());
    }
}
