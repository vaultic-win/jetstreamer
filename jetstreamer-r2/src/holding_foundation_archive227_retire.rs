//! Retire one exact private archive after its authenticated holding invocation exits.
use super::super::{retirement, runner};
use super::*;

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

pub(super) fn route(action: &str) -> Option<(&'static Route, bool)> {
    let (name, check) = if let Some(name) = action.strip_suffix("-check-retire") {
        (name, true)
    } else {
        (action.strip_suffix("-retire")?, false)
    };
    let slot = name
        .strip_prefix("holding-foundation-227-")?
        .parse::<u64>()
        .ok()?;
    holding227::ROUTES
        .iter()
        .find(|route| route.last == slot && name == format!("holding-foundation-227-{slot}"))
        .map(|route| (route, check))
}

fn expected(candidate: &Value) -> Result<Stamp> {
    let stamp = &candidate["identity"];
    Ok(serde_json::from_value(json!({
        "device":stamp["device"],"inode":stamp["inode"],"length":stamp["bytes"],
        "mtime_ns":stamp["mtime_ns"],"ctime_ns":stamp["ctime_ns"],
        "uid":0,"gid":0,"mode":0o400,"links":1
    }))?)
}

fn verify_key(route: &Route, key_ref: &Bound, launch_ref: &Bound, launch: &Value) -> Result<()> {
    let path = openpgp::key_file(&route.root(), KEY_NAME, false)?;
    let proof = saved(key_ref)?;
    let stamp = Stamp::of(&fs::symlink_metadata(&path)?);
    let bytes = read_stable_bounded(&path, 65, "retained epoch 227 custody key")?;
    ensure!(
        key_ref.path == route.root().join("live-key-identity.json")
            && proof["schema"]
                == format!("foundation-epoch227-{}-park-key-identity-v1", route.last)
            && proof["launch"] == json!(launch_ref)
            && proof["owner"] == launch["actual"]
            && proof["key"]["path"] == json!(path)
            && proof["key"]["sha256"] == hex_lower(&Sha256::digest(bytes))
            && proof["identity"]
                == json!({"device":stamp.device,"inode":stamp.inode,"length":stamp.length,
                "mode":stamp.mode,"mtime_ns":stamp.mtime_ns,"ctime_ns":stamp.ctime_ns})
            && Stamp::of(&fs::symlink_metadata(&path)?) == stamp,
        "epoch 227 owner-held custody key changed"
    );
    Ok(())
}

fn manifest_scope(
    route: &Route,
    archive: &Bound,
    stamp: &Stamp,
    custody: &Value,
    launch: &Value,
) -> Result<()> {
    let manifest = &custody["manifest"];
    ensure!(
        custody["schema"] == "foundation-epoch227-encrypted-retained-archive-custody-v1"
            && custody["plan"] == launch["plan"]
            && custody["admission"] == launch["admission"]
            && custody["invocation_id"] == launch["actual"]["InvocationID"]
            && custody["source_identity"] == json!(stamp)
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["retirement_authorized"] == false
            && custody["publication_authorized"] == false
            && manifest["schema"] == "foundation-epoch227-encrypted-retained-archive-manifest-v1"
            && manifest["epoch"] == 227
            && manifest["first_slot"] == holding227::FIRST_SLOT
            && manifest["last_slot"] == route.last
            && manifest["archive"] == json!(archive)
            && manifest["object_key"] == object_key(archive)
            && manifest["format"] == format_name(route)
            && manifest["plaintext_length"] == stamp.length
            && manifest["plaintext_sha256"] == archive.sha256
            && manifest["canonical_archive"] == false,
        "epoch 227 retirement requires the exact encrypted restoration evidence"
    );
    Ok(())
}

struct Native {
    route: &'static Route,
    archive: Bound,
    stamp: Stamp,
    candidate: Value,
    custody: Value,
    client: Client,
    launch: Value,
    launch_ref: Bound,
    key_ref: Bound,
    quarantine: PathBuf,
    operation: Value,
    verified: Option<Stamp>,
}

impl Native {
    fn name(&self, phase: &str) -> String {
        format!("archive227-{}-retire-{phase}.json", self.route.last)
    }

    fn path(&self, phase: &str) -> PathBuf {
        Path::new(STATE).join("receipts").join(self.name(phase))
    }

    fn read(&self, phase: &str) -> Result<Value> {
        retirement::record_at(&self.path(phase), &self.operation, 0)
    }

    fn save(&self, phase: &str, value: Value) -> Result<()> {
        let mut fields = value.as_object().context("retirement record")?.clone();
        fields.insert("operation".into(), self.operation.clone());
        fields.insert("recorded_unix_seconds".into(), json!(clock()?));
        receipt(&self.name(phase), &Value::Object(fields))?;
        Ok(())
    }

    fn exact_body(&self) -> Result<&Stamp> {
        self.verified
            .as_ref()
            .context("missing rehashed epoch 227 archive")
    }

    fn inspect(&self) -> Result<()> {
        ensure!(
            self.route.candidate()? == self.candidate,
            "epoch 227 holding purpose changed"
        );
        self.route.retained_successor(&self.candidate)?;
        let terminal: Bound = serde_json::from_value(self.candidate["closed_terminal"].clone())?;
        let terminal = saved(&terminal)?;
        let producer = terminal["unit"]
            .as_str()
            .context("closed epoch 227 owner")?;
        let invocation = terminal["invocation_id"]
            .as_str()
            .context("closed epoch 227 invocation")?;
        let owner = closure::properties(producer, invocation, true)?;
        ensure!(
            owner["ActiveState"] == "inactive"
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(producer)
                    .try_exists()?,
            "epoch 227 retirement source still has a producer"
        );
        let original = &self.archive.path;
        let run = original
            .parent()
            .and_then(Path::parent)
            .context("missing original archive run root")?;
        ensure!(
            retirement::absent(&original.with_extension("jet.sha256"))?,
            "private epoch 227 archive acquired a sidecar"
        );
        retirement::require_no_scheduled_readers(run, original)?;
        for path in [original, &self.quarantine] {
            if !retirement::absent(path)? {
                no_references(path)?;
            }
        }
        verify_key(self.route, &self.key_ref, &self.launch_ref, &self.launch)
    }

    async fn authenticate(&self) -> Result<()> {
        let manifest = &self.custody["manifest"];
        let length = manifest["ciphertext_length"]
            .as_u64()
            .filter(|n| (self.stamp.length..=self.stamp.length + OVERHEAD).contains(n))
            .context("epoch 227 ciphertext length")?;
        let sha = manifest["ciphertext_sha256"]
            .as_str()
            .filter(|sha| digest(sha))
            .context("epoch 227 ciphertext SHA-256")?;
        let etag = manifest["object_etag"]
            .as_str()
            .context("epoch 227 ciphertext ETag")?;
        let (body, parts) = etag
            .split_once('-')
            .context("epoch 227 ciphertext multipart ETag")?;
        ensure!(
            is_lower_hex(body, 32) && parts == length.div_ceil(DEFAULT_PART_SIZE).to_string(),
            "epoch 227 ciphertext multipart shape changed"
        );
        saved(&wire_intent_binding(
            self.route,
            &self.archive,
            sha,
            length,
        )?)?;
        openpgp::authenticated_head(
            &self.client,
            &self.custody,
            &object_key(&self.archive),
            length,
            sha,
            etag,
        )
        .await?;
        Ok(())
    }

    fn chain(&self) -> Result<()> {
        ensure!(
            self.read("intent")?["source_stamp"] == json!(self.stamp),
            "epoch 227 retirement intent changed"
        );
        retirement::validate_chain(
            &self.stamp,
            &self.read("quarantine-verified")?,
            &self.read("unlink-intent")?,
        )?;
        ensure!(
            retirement::absent(&self.archive.path)?,
            "epoch 227 original archive reappeared"
        );
        Ok(())
    }

    fn directory(path: &Path) -> Result<File> {
        let parent = path.parent().context("missing archive directory")?;
        ensure!(
            parent.canonicalize()? == parent,
            "archive directory aliased"
        );
        Ok(OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW | libc::O_CLOEXEC)
            .open(parent)?)
    }
}

impl runner::RetireOperations for Native {
    fn state(&self) -> Result<runner::RetireState> {
        let exists = |phase| Ok::<_, anyhow::Error>(!retirement::absent(&self.path(phase))?);
        Ok(runner::RetireState {
            source: !retirement::absent(&self.archive.path)?,
            quarantine: !retirement::absent(&self.quarantine)?,
            intent: exists("intent")?,
            verified: exists("quarantine-verified")?,
            unlink: exists("unlink-intent")?,
            complete: exists("completion")?,
        })
    }

    async fn step(&mut self, step: runner::RetireStep) -> Result<()> {
        use runner::RetireStep::*;
        let source = &self.archive.path;
        match step {
            Inspect => self.inspect()?,
            HashOriginal | HashQuarantine => {
                let original = step == HashOriginal;
                let path = if original { source } else { &self.quarantine };
                self.verified = Some(retirement::body_at(
                    path,
                    &self.stamp,
                    &self.archive.sha256,
                    original,
                )?);
            }
            CheckOnly => println!(
                "{}",
                json!({"epoch":227,"last_slot":self.route.last,"operation":self.operation,
                "status":"retirement-check-passed","source_sha256_verified_this_check":self.verified.is_some(),
                "mutation_performed":false,"disk_credit_bytes":0})
            ),
            Intent => self.save("intent", json!({"source_stamp":self.exact_body()?}))?,
            ReconcileIntent => ensure!(
                self.read("intent")?["source_stamp"] == json!(self.stamp),
                "epoch 227 intent inode differs"
            ),
            BeforeRename | BeforeUnlink => {
                self.authenticate().await?;
                self.inspect()?;
            }
            Rename => {
                let from = Self::directory(source)?;
                let to = Self::directory(&self.quarantine)?;
                ensure!(
                    from.metadata()?.dev() == to.metadata()?.dev()
                        && current_source(self.route, &self.candidate, source)? == self.stamp,
                    "epoch 227 archive or quarantine filesystem changed"
                );
                retirement::rename_child(
                    &from,
                    source.file_name().context("source name")?,
                    &to,
                    self.quarantine.file_name().context("quarantine name")?,
                )?;
                ensure!(
                    retirement::absent(source)?,
                    "original path remains after quarantine"
                );
            }
            QuarantineProof => {
                let stamp = self.exact_body()?;
                if retirement::absent(&self.path("quarantine-verified"))? {
                    self.save(
                        "quarantine-verified",
                        json!({"source_body_identity":self.stamp,
                        "quarantine_stamp":stamp,"complete_local_sha256_verified":true}),
                    )?;
                } else {
                    ensure!(
                        self.read("quarantine-verified")?["quarantine_stamp"] == json!(stamp),
                        "epoch 227 quarantine changed"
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
                let dir = Self::directory(&self.quarantine)?;
                ensure!(
                    Stamp::of(&self.quarantine.symlink_metadata()?) == *self.exact_body()?,
                    "epoch 227 inode changed before unlink"
                );
                retirement::unlink_child(
                    &dir,
                    self.quarantine.file_name().context("quarantine name")?,
                )?;
            }
            VerifyChain => self.chain()?,
            VerifyComplete | Complete => {
                self.chain()?;
                ensure!(
                    retirement::absent(&self.quarantine)?,
                    "epoch 227 quarantine remains"
                );
                if step == Complete {
                    self.save("completion", json!({"source_and_quarantine_absent":true,
                        "requires_fresh_capacity_observation":true,"publication_authorized":false,"remote_mutations":false}))?;
                }
                ensure!(
                    self.read("completion")?["source_and_quarantine_absent"] == true,
                    "epoch 227 completion changed"
                );
                println!("{}", self.path("completion").display());
            }
        }
        Ok(())
    }
}

pub(super) async fn run(route: &'static Route, check: bool, value: Value) -> Result<()> {
    let plan: RetirePlan = serde_json::from_value(value)?;
    ensure!(
        plan.schema == "foundation-epoch227-encrypted-retained-archive-retirement-plan-v1"
            && (check || plan.local_private_retirement_authorized),
        "foreign epoch 227 retirement plan"
    );
    let root = route.root();
    let launch = saved(&plan.park_launch)?;
    let parked: Bound = serde_json::from_value(launch["plan"].clone())?;
    let park: Plan = serde_json::from_value(saved(&parked)?)?;
    let invocation = launch["actual"]["InvocationID"]
        .as_str()
        .filter(|id| is_lower_hex(id, 32))
        .context("epoch 227 park invocation")?;
    ensure!(
        plan.park_launch.path == root.join("launch.json")
            && parked.path == root.join("park.json")
            && launch["schema"] == holding227::LAUNCH_SCHEMA
            && launch["actual"]["Id"] == route.unit
            && launch["local_retirement_authorized"] == false
            && park.schema == holding227::PLAN_SCHEMA
            && json!(park.mapping) == json!(plan.mapping)
            && json!(park.admission) == launch["admission"]
            && plan.custody.path
                == Path::new(STATE).join("receipts").join(format!(
                    "archive227-{}-custody-{}.json",
                    route.last, parked.sha256
                )),
        "epoch 227 park launch or custody receipt path changed"
    );
    let candidate = route.candidate()?;
    let archive: Bound = serde_json::from_value(candidate["artifact"].clone())?;
    let stamp = expected(&candidate)?;
    let custody = saved(&plan.custody)?;
    manifest_scope(route, &archive, &stamp, &custody, &launch)?;
    ensure!(
        custody["qualification"] == json!(park.qualification),
        "epoch 227 holding fixture changed"
    );
    let terminal = closure::successful_drained_service(route.unit, invocation)?;
    verify_key(route, &plan.park_key, &plan.park_launch, &launch)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 227 holding bucket");
    let quarantine = Path::new(STATE)
        .join("quarantine")
        .join(format!("archive227-{}-{}.blob", route.last, archive.sha256));
    let operation = json!({"schema":"foundation-epoch227-retained-archive-retirement-operation-v1",
        "epoch":227,"last_slot":route.last,"source":archive.path,"sha256":archive.sha256,
        "source_identity":stamp,"source_proof":{"path":holding227::PREPARATION.0,"sha256":holding227::PREPARATION.1},
        "source_allocated_bytes":candidate["identity"]["allocated_bytes"],"quarantine":quarantine,
        "custody":plan.custody,"park_launch":plan.park_launch,"park_key":plan.park_key,
        "park_pid1_exit":terminal["__CURSOR"],"canonical_archive":false});
    let mut native = Native {
        route,
        archive,
        stamp,
        candidate,
        custody,
        client: s3_client(&config),
        launch,
        launch_ref: plan.park_launch,
        key_ref: plan.park_key,
        quarantine,
        operation,
        verified: None,
    };
    native.authenticate().await?;
    let _locks = retirement::retirement_locks()?;
    runner::retire(&mut native, check).await
}
