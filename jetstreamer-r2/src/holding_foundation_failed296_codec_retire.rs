//! Retire the incomplete epoch 296 archive only after authenticated byte custody.
use super::super::{retirement, runner};
use super::*;

const CHECK: &str = "holding-foundation-296-codec-partial-check-retire";
const APPLY: &str = "holding-foundation-296-codec-partial-retire";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RetirePlan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    park_launch: Bound,
    park_key: Bound,
    local_private_retirement_authorized: bool,
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | APPLY)
}

struct Native {
    client: Client,
    launch: Value,
    launch_ref: Bound,
    key_ref: Bound,
    custody: Value,
    evidence: Bound,
    source: Source,
    sha: String,
    quarantine: PathBuf,
    operation: Value,
    verified: Option<Stamp>,
}

impl Native {
    fn receipt_name(&self, phase: &str) -> String {
        format!("codec-partial296-retire-{}-{phase}.json", self.sha)
    }

    fn path(&self, phase: &str) -> PathBuf {
        Path::new(STATE)
            .join("receipts")
            .join(self.receipt_name(phase))
    }

    fn phase(&self, phase: &str) -> Result<Value> {
        retirement::record_at(&self.path(phase), &self.operation, 0)
    }

    fn save(&self, phase: &str, data: Value) -> Result<()> {
        let mut fields = data
            .as_object()
            .context("retirement record must be an object")?
            .clone();
        fields.insert("operation".into(), self.operation.clone());
        fields.insert("recorded_unix_seconds".into(), json!(clock()?));
        receipt(&self.receipt_name(phase), &Value::Object(fields))?;
        Ok(())
    }

    fn inspect(&self) -> Result<()> {
        verify_failed_run()?;
        ensure!(
            retirement::absent(&self.source.path.with_extension("jet.sha256"))?,
            "epoch 296 partial now has a local checksum sidecar"
        );
        retirement::require_no_scheduled_readers(Path::new(scope::SOURCE_ROOT), &self.source.path)?;
        for path in [&self.source.path, &self.quarantine] {
            if !retirement::absent(path)? {
                no_references(path)?;
            }
        }
        Ok(())
    }

    async fn authenticate(&self) -> Result<()> {
        let key_proof = saved(&self.key_ref)?;
        let key_path = openpgp::key_file(Path::new(scope::ROOT), KEY, false)?;
        let key_bytes = read_stable_bounded(&key_path, 65, "epoch 296 private custody key")?;
        ensure!(
            key_proof["schema"] == "foundation-epoch296-codec-partial-live-key-v1"
                && key_proof["launch"] == json!(self.launch_ref)
                && key_proof["owner"] == self.launch["actual"]
                && key_proof["path"] == json!(key_path)
                && key_proof["identity"] == json!(Stamp::of(&key_path.symlink_metadata()?))
                && key_proof["sha256"] == hex_lower(&Sha256::digest(&key_bytes)),
            "epoch 296 local key differs from the live custody proof"
        );
        let manifest = &self.custody["manifest"];
        let length = manifest["ciphertext_length"]
            .as_u64()
            .context("epoch 296 ciphertext length")?;
        let sha = manifest["ciphertext_sha256"]
            .as_str()
            .context("epoch 296 ciphertext digest")?;
        let etag = manifest["object_etag"]
            .as_str()
            .context("epoch 296 ciphertext ETag")?;
        let (parts_hash, parts) = etag.split_once('-').context("epoch 296 multipart ETag")?;
        let key = object_key(&self.sha);
        ensure!(
            manifest["schema"] == MANIFEST
                && manifest["epoch"] == 296
                && manifest["object_key"] == key
                && manifest["format"] == FORMAT
                && manifest["plaintext_length"] == scope::BYTES
                && manifest["plaintext_sha256"] == self.sha
                && manifest["evidence"] == json!(self.evidence)
                && manifest["canonical_archive"] == false
                && manifest["resumable_checkpoint"] == false
                && is_lower_hex(parts_hash, 32)
                && parts == length.div_ceil(DEFAULT_PART_SIZE).to_string(),
            "epoch 296 manifest rearranged or changed the partial scope"
        );
        let (name, wire_intent) = intent(&self.evidence, &key, sha, length)?;
        let mut bytes = serde_json::to_vec_pretty(&wire_intent)?;
        bytes.push(b'\n');
        saved(&Bound {
            path: Path::new(STATE).join("receipts").join(name),
            sha256: hex_lower(&Sha256::digest(bytes)),
        })?;
        openpgp::authenticated_head(&self.client, &self.custody, &key, length, sha, etag).await?;
        Ok(())
    }

    fn exact_body(&self) -> Result<&Stamp> {
        self.verified
            .as_ref()
            .context("missing freshly checked epoch 296 inode")
    }

    fn chain(&self) -> Result<()> {
        ensure!(
            self.phase("intent")?["source_stamp"] == json!(self.source.stamp()),
            "epoch 296 retirement intent changed"
        );
        retirement::validate_chain(
            &self.source.stamp(),
            &self.phase("quarantine-verified")?,
            &self.phase("unlink-intent")?,
        )?;
        ensure!(
            retirement::absent(&self.source.path)?,
            "epoch 296 original partial reappeared"
        );
        Ok(())
    }
}

fn directory(path: &Path) -> Result<File> {
    let parent = path.parent().context("missing archive directory")?;
    ensure!(
        parent.canonicalize()? == parent,
        "aliased archive directory"
    );
    Ok(OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(parent)?)
}

fn name(path: &Path) -> Result<&std::ffi::OsStr> {
    path.file_name()
        .context("missing private archive file name")
}

impl runner::RetireOperations for Native {
    fn state(&self) -> Result<runner::RetireState> {
        let exists = |phase| Ok::<_, anyhow::Error>(!retirement::absent(&self.path(phase))?);
        Ok(runner::RetireState {
            source: !retirement::absent(&self.source.path)?,
            quarantine: !retirement::absent(&self.quarantine)?,
            intent: exists("intent")?,
            verified: exists("quarantine-verified")?,
            unlink: exists("unlink-intent")?,
            complete: exists("completion")?,
        })
    }

    async fn step(&mut self, step: runner::RetireStep) -> Result<()> {
        use runner::RetireStep::*;
        let source = &self.source.path;
        match step {
            Inspect => self.inspect()?,
            HashOriginal | HashQuarantine => {
                let original = step == HashOriginal;
                let path = if original { source } else { &self.quarantine };
                self.verified = Some(retirement::body_at(
                    path,
                    &self.source.stamp(),
                    &self.sha,
                    original,
                )?);
            }
            CheckOnly => println!(
                "{}",
                json!({"epoch":296,"operation":self.operation,
                "status":"retirement-check-passed","source_sha256_verified_this_check":self.verified.is_some(),
                "mutation_performed":false,"disk_credit_bytes":0})
            ),
            Intent => self.save("intent", json!({"source_stamp":self.exact_body()?}))?,
            ReconcileIntent => ensure!(
                self.phase("intent")?["source_stamp"] == json!(self.source.stamp()),
                "epoch 296 retirement intent inode changed"
            ),
            BeforeRename | BeforeUnlink => {
                self.authenticate().await?;
                self.inspect()?;
            }
            Rename => {
                let from = directory(source)?;
                let to = directory(&self.quarantine)?;
                ensure!(
                    from.metadata()?.dev() == to.metadata()?.dev()
                        && self.source.verify()? == self.source.stamp(),
                    "epoch 296 source changed before rename"
                );
                retirement::rename_child(&from, name(source)?, &to, name(&self.quarantine)?)?;
            }
            QuarantineProof => {
                let stamp = self.exact_body()?;
                if retirement::absent(&self.path("quarantine-verified"))? {
                    self.save(
                        "quarantine-verified",
                        json!({"source_body_identity":self.source.stamp(),
                        "quarantine_stamp":stamp,"complete_local_sha256_verified":true}),
                    )?;
                } else {
                    ensure!(
                        self.phase("quarantine-verified")?["quarantine_stamp"] == json!(stamp),
                        "epoch 296 quarantined partial changed"
                    );
                }
            }
            UnlinkIntent => {
                if retirement::absent(&self.path("unlink-intent"))? {
                    self.save(
                        "unlink-intent",
                        json!({"quarantine_verification":self.exact_body()?}),
                    )?;
                }
                self.chain()?;
            }
            Unlink => {
                self.chain()?;
                let directory = directory(&self.quarantine)?;
                ensure!(
                    Stamp::of(&self.quarantine.symlink_metadata()?) == *self.exact_body()?,
                    "epoch 296 quarantined inode changed before unlink"
                );
                retirement::unlink_child(&directory, name(&self.quarantine)?)?;
            }
            VerifyChain => self.chain()?,
            VerifyComplete | Complete => {
                self.chain()?;
                ensure!(
                    retirement::absent(&self.quarantine)?,
                    "epoch 296 quarantined name remains"
                );
                if step == Complete {
                    self.save("completion", json!({"source_and_quarantine_absent":true,
                        "requires_fresh_capacity_observation":true,"publication_authorized":false,"remote_mutations":false}))?;
                }
                ensure!(
                    self.phase("completion")?["source_and_quarantine_absent"] == true,
                    "epoch 296 retirement completion changed"
                );
                println!("{}", self.path("completion").display());
            }
        }
        Ok(())
    }
}

pub(super) async fn run(action: &str, value: Value) -> Result<()> {
    let check = action == CHECK;
    let plan: RetirePlan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == "foundation-epoch296-codec-partial-retirement-plan-v1"
            && plan.local_private_retirement_authorized != check,
        "epoch 296 retirement authorization does not match its action"
    );
    mapping(&plan.mapping)?;
    let (evidence, source, sha) = evidence()?;
    let root = Path::new(scope::ROOT);
    let launch = saved(&plan.park_launch)?;
    let parked: Bound = serde_json::from_value(launch["plan"].clone())?;
    let admitted: Bound = serde_json::from_value(launch["admission"].clone())?;
    let park: Plan = serde_json::from_value(saved(&parked)?)?;
    let admission = saved(&admitted)?;
    let custody = saved(&plan.custody)?;
    let iid = launch["actual"]["InvocationID"]
        .as_str()
        .filter(|id| is_lower_hex(id, 32))
        .context("missing epoch 296 park invocation")?;
    ensure!(
        plan.park_launch.path == root.join("launch.json")
            && plan.park_key.path == root.join("live-key-identity.json")
            && parked.path == root.join("park.json")
            && admitted.path == root.join("admission.json")
            && launch["schema"] == scope::LAUNCH_SCHEMA
            && launch["actual"]["Id"] == scope::UNIT
            && launch["local_retirement_authorized"] == false
            && park.schema == scope::PLAN_SCHEMA
            && json!(park.mapping) == json!(plan.mapping)
            && json!(park.admission) == json!(admitted)
            && admission["schema"] == scope::ADMISSION_SCHEMA
            && admission["evidence"] == json!(evidence)
            && plan.custody.path
                == Path::new(STATE)
                    .join("receipts")
                    .join(format!("codec-partial296-custody-{}.json", parked.sha256))
            && custody["schema"] == CUSTODY
            && custody["epoch"] == 296
            && custody["invocation_id"] == iid
            && custody["plan"] == json!(parked)
            && custody["admission"] == json!(admitted)
            && custody["evidence"] == json!(evidence)
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["publication_authorized"] == false
            && custody["local_retirement_authorized"] == false,
        "epoch 296 retirement lacks exact authenticated custody"
    );
    let terminal = closure::successful_drained_service(scope::UNIT, iid)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 296 holding bucket");
    let quarantine = Path::new(STATE)
        .join("quarantine")
        .join(format!("codec-partial296-{sha}.blob"));
    let operation = json!({"schema":"foundation-epoch296-codec-partial-retirement-operation-v1","epoch":296,
        "source":source.path,"sha256":sha,"source_identity":source.stamp(),"source_proof":evidence,
        "source_allocated_bytes":source.allocated_bytes,"quarantine":quarantine,"custody":plan.custody,
        "park_launch":plan.park_launch,"park_key":plan.park_key,"park_pid1_exit":terminal["__CURSOR"],
        "canonical_archive":false});
    let mut native = Native {
        client: s3_client(&config),
        launch,
        launch_ref: plan.park_launch,
        key_ref: plan.park_key,
        custody,
        evidence,
        source,
        sha,
        quarantine,
        operation,
        verified: None,
    };
    native.authenticate().await?;
    let _locks = retirement::retirement_locks()?;
    runner::retire(&mut native, check).await
}
