//! Retire the closed epoch 271 partial after exact encrypted custody.
use super::super::{retirement, runner};
use super::*;
use std::process::Command;

const CHECK: &str = "holding-foundation-271-partial-check-retire";
const APPLY: &str = "holding-foundation-271-partial-retire";
const PARK_IID: &str = "51def0434cc34b6e9e302acc783ec726";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    custody: Bound,
    local_private_retirement_authorized: bool,
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK | APPLY)
}

fn launch_binding() -> Bound {
    binding(
        ROOT,
        "launch.json",
        "645dec4c5c33589b7465e9630cf32a60810ad0c67f5f05fbe41860dfa13b43f5",
    )
}

fn key_binding() -> Bound {
    binding(
        ROOT,
        "live-key-identity.json",
        "4c546d4462ffc00134f1445934696a59b7b51c764dd579831f1dc14b307304b1",
    )
}

fn park_terminal() -> Result<Value> {
    let state = closure::properties(UNIT, PARK_IID, true)?;
    ensure!(
        state["ActiveState"] == "inactive"
            && state["SubState"] == "dead"
            && state["Result"] == "success"
            && state["ExecMainStatus"] == "0"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UNIT)
                .try_exists()?,
        "epoch 271 custody must exit successfully and drain before retirement"
    );
    let output = Command::new("/usr/bin/journalctl")
        .args([
            "-b",
            "--no-pager",
            "--quiet",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={PARK_IID}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ])
        .output()?;
    ensure!(
        output.status.success(),
        "cannot inspect epoch 271 custody PID 1 exit"
    );
    let event: Value = serde_json::from_slice(&output.stdout)
        .context("missing exact epoch 271 custody success in PID 1 journal")?;
    ensure!(
        event["UNIT"] == UNIT
            && event["INVOCATION_ID"] == PARK_IID
            && event["_PID"] == "1"
            && event["_UID"] == "0"
            && event["__CURSOR"].as_str().is_some(),
        "foreign epoch 271 custody terminal event"
    );
    Ok(event)
}

fn verify_key(launch: &Value) -> Result<()> {
    let evidence = saved(&key_binding())?;
    let key = openpgp::key_file(Path::new(ROOT), KEY, false)?;
    let raw = read_stable_bounded(&key, 65, "retained 271 custody key")?;
    ensure!(
        evidence["schema"] == "foundation-epoch271-partial-park-key-identity-v1"
            && evidence["launch"] == json!(launch_binding())
            && evidence["owner"] == launch["actual"]
            && evidence["path"] == json!(key)
            && evidence["identity"] == json!(Stamp::of(&key.symlink_metadata()?))
            && evidence["sha256"] == hex_lower(&Sha256::digest(&raw)),
        "epoch 271 retained custody key differs from its live registration"
    );
    Ok(())
}

fn manifest_scope(custody: &Value, launch: &Value) -> Result<()> {
    let manifest = &custody["manifest"];
    let wire_sha = manifest["ciphertext_sha256"]
        .as_str()
        .context("missing ciphertext SHA-256")?;
    let length = manifest["ciphertext_length"]
        .as_u64()
        .context("missing ciphertext length")?;
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing ciphertext ETag")?;
    let (digest_part, count) = etag
        .split_once('-')
        .context("invalid ciphertext multipart ETag")?;
    ensure!(
        custody["schema"] == "foundation-epoch271-encrypted-partial-custody-v1"
            && custody["epoch"] == 271
            && custody["remote_bucket"] == BUCKET
            && custody["plan"] == launch["plan"]
            && custody["admission"] == launch["admission"]
            && custody["invocation_id"] == PARK_IID
            && custody["remote_ciphertext_sha256_verified"] == true
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["publication_authorized"] == false
            && custody["local_retirement_authorized"] == false
            && manifest["schema"] == "foundation-epoch271-encrypted-partial-manifest-v1"
            && manifest["epoch"] == 271
            && manifest["object_key"] == object_key()
            && manifest["format"] == FORMAT
            && manifest["plaintext_length"] == CLEAR_BYTES
            && manifest["plaintext_sha256"] == CLEAR_SHA
            && manifest["source"] == json!(source_proof())
            && manifest["archive_complete"] == false
            && manifest["resumable_checkpoint"] == false
            && digest(wire_sha)
            && (CLEAR_BYTES..=CLEAR_BYTES + OVERHEAD).contains(&length)
            && is_lower_hex(digest_part, 32)
            && count == length.div_ceil(DEFAULT_PART_SIZE).to_string(),
        "epoch 271 custody lacks exact encrypted restoration evidence"
    );
    Ok(())
}

async fn authenticate(client: &Client, custody: &Value, launch: &Value) -> Result<()> {
    verify_key(launch)?;
    let manifest = &custody["manifest"];
    let wire_sha = manifest["ciphertext_sha256"]
        .as_str()
        .context("missing ciphertext SHA-256")?;
    let length = manifest["ciphertext_length"]
        .as_u64()
        .context("missing ciphertext length")?;
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing ciphertext ETag")?;
    let payload = serde_json::to_vec(manifest)?;
    let sha = hex_lower(&Sha256::digest(&payload));
    let marker = manifest_key(&sha)?;
    let key = object_key();
    ensure!(
        custody["manifest_key"] == marker && custody["manifest_sha256"] == sha,
        "epoch 271 manifest address differs from its custody receipt"
    );
    let (name, record) = intent(&key, wire_sha, length)?;
    let mut bytes = serde_json::to_vec_pretty(&record)?;
    bytes.push(b'\n');
    saved(&binding(
        &format!("{STATE}/receipts"),
        &name,
        &hex_lower(&Sha256::digest(bytes)),
    ))?;
    let owner = get_mutable_object(client, BUCKET, &format!("{}owner.json", host::PREFIX))
        .await?
        .context("missing Foundation holding owner")?;
    ensure!(
        owner.bytes == owner_bytes()?,
        "foreign Foundation holding owner"
    );
    let observed = get_mutable_object(client, BUCKET, &marker)
        .await?
        .context("missing epoch 271 holding manifest")?;
    ensure!(
        observed.bytes == payload,
        "authenticated epoch 271 manifest differs"
    );
    let head = head_archive(client, BUCKET, &key)
        .await?
        .context("missing epoch 271 ciphertext")?;
    remote_matches(&head, &key, length, wire_sha, Some(etag))
}

fn expected_identity(closed: &Value) -> Result<(Stamp, u64)> {
    let mut value = closed["source"]["identity"].clone();
    let fields = value
        .as_object_mut()
        .context("invalid epoch 271 source identity")?;
    let length = fields.remove("bytes").context("missing source length")?;
    let blocks = fields
        .remove("blocks")
        .and_then(|row| row.as_u64())
        .context("missing blocks")?;
    let mode = fields
        .remove("mode")
        .and_then(|row| row.as_u64())
        .context("missing mode")?;
    fields.insert("length".into(), length);
    fields.insert("mode".into(), json!(mode & 0o7777));
    let stamp: Stamp = serde_json::from_value(value)?;
    ensure!(
        closed["epoch"] == 271
            && closed["complete_archive"] == false
            && closed["source"]["path"] == FILE
            && closed["source"]["sha256"] == CLEAR_SHA
            && (stamp.length, stamp.uid, stamp.gid, stamp.mode, stamp.links)
                == (CLEAR_BYTES, 1000, 1000, 0o600, 1),
        "epoch 271 retirement source scope differs"
    );
    Ok((
        stamp,
        blocks
            .checked_mul(512)
            .context("allocated bytes overflow")?,
    ))
}

struct Native {
    client: Client,
    custody: Value,
    launch: Value,
    closed: Value,
    quarantine: PathBuf,
    expected: Stamp,
    stamp: Option<Stamp>,
    operation: Value,
}

impl Native {
    fn phase_name(phase: &str) -> String {
        format!("partial271-retire-{CLEAR_SHA}-{phase}.json")
    }

    fn phase_path(phase: &str) -> PathBuf {
        Path::new(STATE)
            .join("receipts")
            .join(Self::phase_name(phase))
    }

    fn phase(&self, phase: &str) -> Result<Value> {
        retirement::record_at(&Self::phase_path(phase), &self.operation, 0)
    }

    fn save(&self, phase: &str, body: Value) -> Result<()> {
        let mut fields = body
            .as_object()
            .context("retirement receipt shape")?
            .clone();
        fields.insert("operation".into(), self.operation.clone());
        fields.insert("recorded_unix_seconds".into(), json!(clock()?));
        receipt(&Self::phase_name(phase), &Value::Object(fields))?;
        Ok(())
    }

    fn inspect(&self) -> Result<()> {
        verify_failed_run(&self.closed)?;
        park_terminal()?;
        ensure!(
            retirement::absent(&Path::new(FILE).with_extension("jet.sha256"))?,
            "epoch 271 partial now has a local checksum sidecar"
        );
        for path in [Path::new(FILE), &self.quarantine] {
            if !retirement::absent(path)? {
                no_references(path)?;
            }
        }
        Ok(())
    }

    fn verify_chain(&self) -> Result<()> {
        self.phase("intent")?;
        retirement::validate_chain(
            &self.expected,
            &self.phase("quarantine-verified")?,
            &self.phase("unlink-intent")?,
        )?;
        ensure!(
            retirement::absent(Path::new(FILE))?,
            "epoch 271 original path reappeared"
        );
        Ok(())
    }

    fn stamp(&self) -> Result<&Stamp> {
        self.stamp
            .as_ref()
            .context("missing freshly verified epoch 271 inode")
    }

    fn directory(path: &Path) -> Result<File> {
        let parent = path.parent().context("missing archive parent")?;
        ensure!(
            parent.canonicalize()? == parent,
            "archive directory aliases another path"
        );
        Ok(OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW | libc::O_CLOEXEC)
            .open(parent)?)
    }
}

impl runner::RetireOperations for Native {
    fn state(&self) -> Result<runner::RetireState> {
        let exists = |phase| Ok::<_, anyhow::Error>(!retirement::absent(&Self::phase_path(phase))?);
        Ok(runner::RetireState {
            source: !retirement::absent(Path::new(FILE))?,
            quarantine: !retirement::absent(&self.quarantine)?,
            intent: exists("intent")?,
            verified: exists("quarantine-verified")?,
            unlink: exists("unlink-intent")?,
            complete: exists("completion")?,
        })
    }

    async fn step(&mut self, step: runner::RetireStep) -> Result<()> {
        use runner::RetireStep::*;
        let source = Path::new(FILE);
        match step {
            Inspect => self.inspect()?,
            HashOriginal | HashQuarantine => {
                let original = step == HashOriginal;
                let path = if original { source } else { &self.quarantine };
                self.stamp = Some(retirement::body_at(
                    path,
                    &self.expected,
                    CLEAR_SHA,
                    original,
                )?);
            }
            CheckOnly => println!(
                "{}",
                json!({
                    "epoch":271,"status":"retirement-check-passed","operation":self.operation,
                    "source_sha256_verified_this_check":self.stamp.is_some(),
                    "mutation_performed":false,"disk_credit_bytes":0
                })
            ),
            Intent => self.save("intent", json!({"source_stamp":self.stamp()?}))?,
            ReconcileIntent => ensure!(
                self.phase("intent")?["source_stamp"] == json!(self.expected),
                "epoch 271 intent inode differs"
            ),
            BeforeRename | BeforeUnlink => {
                self.inspect()?;
                authenticate(&self.client, &self.custody, &self.launch).await?;
            }
            Rename => {
                let from = Self::directory(source)?;
                let to = Self::directory(&self.quarantine)?;
                ensure!(
                    from.metadata()?.dev() == to.metadata()?.dev()
                        && Stamp::of(&source.symlink_metadata()?) == self.expected,
                    "epoch 271 rename crosses a filesystem or source identity changed"
                );
                retirement::rename_child(
                    &from,
                    source.file_name().unwrap(),
                    &to,
                    self.quarantine.file_name().unwrap(),
                )?;
                ensure!(
                    retirement::absent(source)?,
                    "epoch 271 original path remains"
                );
            }
            QuarantineProof => {
                let stamp = self.stamp()?;
                if retirement::absent(&Self::phase_path("quarantine-verified"))? {
                    self.save(
                        "quarantine-verified",
                        json!({
                            "source_body_identity":self.expected,"quarantine_stamp":stamp,
                            "complete_local_sha256_verified":true
                        }),
                    )?;
                } else {
                    ensure!(
                        self.phase("quarantine-verified")?["quarantine_stamp"] == json!(stamp),
                        "epoch 271 quarantined inode changed"
                    );
                }
            }
            UnlinkIntent => {
                if retirement::absent(&Self::phase_path("unlink-intent"))? {
                    self.save(
                        "unlink-intent",
                        json!({"quarantine_verification":self.stamp()?}),
                    )?;
                }
                self.verify_chain()?;
            }
            Unlink => {
                self.verify_chain()?;
                let dir = Self::directory(&self.quarantine)?;
                ensure!(
                    Stamp::of(&self.quarantine.symlink_metadata()?) == *self.stamp()?,
                    "epoch 271 quarantine inode changed before unlink"
                );
                retirement::unlink_child(&dir, self.quarantine.file_name().unwrap())?;
            }
            VerifyChain => self.verify_chain()?,
            VerifyComplete | Complete => {
                self.verify_chain()?;
                ensure!(
                    retirement::absent(&self.quarantine)?,
                    "epoch 271 quarantine remains"
                );
                if step == Complete {
                    self.save("completion", json!({
                        "source_and_quarantine_absent":true,"requires_fresh_capacity_observation":true,
                        "publication_authorized":false,"remote_mutations":false
                    }))?;
                }
                ensure!(
                    self.phase("completion")?["source_and_quarantine_absent"] == true,
                    "epoch 271 completion differs"
                );
                println!("{}", Self::phase_path("completion").display());
            }
        }
        Ok(())
    }
}

pub(super) async fn run(action: &str, value: Value) -> Result<()> {
    let plan: Plan = serde_json::from_value(value)?;
    let check = action == CHECK;
    ensure!(
        command(action)
            && plan.schema == "foundation-epoch271-encrypted-partial-retirement-plan-v1"
            && (check || plan.local_private_retirement_authorized),
        "epoch 271 retirement requires its exact local plan"
    );
    mapping(&plan.mapping)?;
    let launch = saved(&launch_binding())?;
    let park_plan: Bound = serde_json::from_value(launch["plan"].clone())?;
    let parked: super::Plan = serde_json::from_value(saved(&park_plan)?)?;
    ensure!(
        launch["schema"] == "foundation-epoch271-partial-custody-launch-v1"
            && launch["actual"]["Id"] == UNIT
            && launch["actual"]["InvocationID"] == PARK_IID
            && launch["local_retirement_authorized"] == false
            && parked.schema == "foundation-epoch271-partial-custody-plan-v1"
            && json!(parked.mapping) == json!(plan.mapping)
            && json!(parked.admission) == launch["admission"]
            && plan.custody.path
                == Path::new(STATE)
                    .join("receipts")
                    .join(format!("partial271-custody-{}.json", park_plan.sha256)),
        "foreign epoch 271 custody receipt or plan"
    );
    let custody = saved(&plan.custody)?;
    manifest_scope(&custody, &launch)?;
    let terminal = park_terminal()?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 271 custody bucket");
    let client = s3_client(&config);
    authenticate(&client, &custody, &launch).await?;
    let closed = saved(&source_proof())?;
    let (expected, allocated) = expected_identity(&closed)?;
    let quarantine = Path::new(STATE)
        .join("quarantine")
        .join(format!("partial271-{CLEAR_SHA}.blob"));
    let operation = json!({
        "schema":"foundation-epoch271-partial-retirement-operation-v1","epoch":271,
        "source":FILE,"source_identity":expected,"source_closure":source_proof(),
        "sha256":CLEAR_SHA,"source_allocated_bytes":allocated,"quarantine":quarantine,
        "custody":plan.custody,"park_launch":launch_binding(),"park_key":key_binding(),
        "park_pid1_exit":terminal["__CURSOR"],"archive_complete":false
    });
    runner::retire(
        &mut Native {
            client,
            custody,
            launch,
            closed,
            quarantine,
            expected,
            stamp: None,
            operation,
        },
        check,
    )
    .await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retirement_requires_the_exact_custody_and_restored_plaintext() -> Result<()> {
        let launch = json!({
            "plan":{"path":"park.json","sha256":"a".repeat(64)},
            "admission":{"path":"admission.json","sha256":"b".repeat(64)}
        });
        let bytes = CLEAR_BYTES + 65_536;
        let valid = json!({
            "schema":"foundation-epoch271-encrypted-partial-custody-v1","epoch":271,
            "plan":launch["plan"],"admission":launch["admission"],"remote_bucket":BUCKET,
            "invocation_id":PARK_IID,"remote_ciphertext_sha256_verified":true,
            "remote_authenticated_decryption_verified":true,"restored_plaintext_reread_verified":true,
            "local_source_revalidated":true,"publication_authorized":false,"local_retirement_authorized":false,
            "manifest":{
                "schema":"foundation-epoch271-encrypted-partial-manifest-v1","epoch":271,
                "object_key":object_key(),"format":FORMAT,"plaintext_length":CLEAR_BYTES,
                "plaintext_sha256":CLEAR_SHA,"source":source_proof(),"archive_complete":false,
                "resumable_checkpoint":false,"ciphertext_sha256":"c".repeat(64),"ciphertext_length":bytes,
                "object_etag":format!("{}-{}", "d".repeat(32), bytes.div_ceil(DEFAULT_PART_SIZE))
            }
        });
        manifest_scope(&valid, &launch)?;
        for (pointer, wrong) in [
            ("/invocation_id", json!("0".repeat(32))),
            ("/remote_authenticated_decryption_verified", json!(false)),
            ("/restored_plaintext_reread_verified", json!(false)),
            ("/manifest/object_key", json!("epoch-271.jet")),
            ("/manifest/archive_complete", json!(true)),
            ("/manifest/plaintext_length", json!(CLEAR_BYTES - 1)),
        ] {
            let mut invalid = valid.clone();
            *invalid.pointer_mut(pointer).unwrap() = wrong;
            assert!(manifest_scope(&invalid, &launch).is_err(), "{pointer}");
        }
        Ok(())
    }
}
