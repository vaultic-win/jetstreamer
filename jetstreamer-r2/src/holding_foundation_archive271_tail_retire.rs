//! Local retirement of the exact 271 verification archive after custody of its unique 272 tail.
use super::super::{retirement, runner};
use super::*;

const CHECK: &str = "holding-foundation-271-verification-tail-check-retire";
const APPLY: &str = "holding-foundation-271-verification-tail-retire";
const PARK_IID: &str = "bc5511a8bd444235a46c4e4fe3da0771";
const LAUNCH_SHA: &str = "6bf62d35f18e6e7fd23458f8a57f1f4540188e789b2c22c4a605d54f49c18f3a";
const KEY_PROOF_SHA: &str = "39e2c40f93a70968c47e4ce22079ae898ec72fa74fe1139d8f2b4d45cd43acff";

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

fn park_record(name: &str, sha: &str) -> Bound {
    Bound {
        path: Path::new(ROOT).join(name),
        sha256: sha.into(),
    }
}

fn park_terminal() -> Result<Value> {
    closure::successful_drained_service(UNIT, PARK_IID)
}

fn key_identity(stamp: &Stamp) -> Value {
    json!({
        "device": stamp.device, "inode": stamp.inode, "length": stamp.length,
        "mode": stamp.mode, "mtime_ns": stamp.mtime_ns, "ctime_ns": stamp.ctime_ns,
    })
}

fn verify_key(launch_ref: &Bound, launch: &Value, key_ref: &Bound) -> Result<()> {
    let proof = saved(key_ref)?;
    let path = openpgp::key_file(Path::new(ROOT), KEY_NAME, false)?;
    let stamp = Stamp::of(&path.symlink_metadata()?);
    let bytes = read_stable_bounded(&path, 65, "retained 271 verification-tail custody key")?;
    ensure!(
        proof["schema"] == "foundation-epoch271-verification-tail-live-key-identity-v1"
            && proof["launch"] == json!(launch_ref)
            && proof["owner"] == launch["actual"]
            && proof["key"]["path"] == json!(path)
            && proof["key"]["sha256"] == hex_lower(&Sha256::digest(bytes))
            && proof["identity"] == key_identity(&stamp)
            && Stamp::of(&path.symlink_metadata()?) == stamp,
        "epoch 271 tail custody key changed"
    );
    Ok(())
}

fn object_key() -> String {
    format!("{SUBPREFIX}encrypted-archive271-verification-tail/{SOURCE_SHA}.blob")
}

fn expected_identity(closed: &Value) -> Result<Stamp> {
    let archive = &closed["archive"];
    let identity = &archive["identity"];
    ensure!(
        closed["schema"] == "foundation-epoch271-verification-tail-closed-source-v1"
            && closed["publication_authorized"] == false
            && closed["retirement_authorized"] == false
            && archive["path"] == SOURCE
            && archive["sha256"] == SOURCE_SHA
            && identity["bytes"] == SOURCE_BYTES,
        "invalid epoch 271 verification-tail identity"
    );
    Ok(serde_json::from_value(json!({
        "device": identity["device"], "inode": identity["inode"], "length": SOURCE_BYTES,
        "mtime_ns": identity["mtime_ns"], "ctime_ns": identity["ctime_ns"],
        "uid": 1000, "gid": 1000, "mode": 0o400, "links": 1,
    }))?)
}

fn validate_canonical_evidence(closed: &Value) -> Result<()> {
    let readback: Bound = serde_json::from_value(closed["canonical_remote_readback"].clone())?;
    let inventory: Bound = serde_json::from_value(closed["ready_inventory"].clone())?;
    let readback_data = saved(&readback)?;
    // The complete fleet is larger than a normal holding receipt.
    let inventory_bytes =
        read_stable_bounded(&inventory.path, 8 << 20, "epoch 271 ready inventory")?;
    ensure!(
        hex_lower(&Sha256::digest(&inventory_bytes)) == inventory.sha256,
        "epoch 271 inventory changed"
    );
    let fleet: Value = serde_json::from_slice(&inventory_bytes)?;
    let entry = fleet["inventory"]["entries"]
        .as_array()
        .and_then(|entries| entries.iter().find(|entry| entry["epoch"] == 271))
        .context("missing epoch 271 canonical inventory entry")?;
    ensure!(
        readback_data["epoch"] == 271
            && readback_data["bucket"] == BUCKET
            && readback_data["archive_key"] == "epoch-271.jet"
            && readback_data["checksum_key"] == "epoch-271.jet.sha256"
            && readback_data["remote_sha256_readback"] == true
            && readback_data["current_reader_playback"].is_object()
            && entry["state"] == "ready-pair",
        "epoch 271 canonical verification and ready pair proof disagree"
    );
    Ok(())
}

fn manifest_scope(custody: &Value, launch: &Value, closed: &Value, expected: &Stamp) -> Result<()> {
    let manifest = &custody["manifest"];
    let tail = json!({ "first_slot": FIRST_TAIL_SLOT, "last_slot": LAST_TAIL_SLOT, "positions": TAIL_POSITIONS });
    ensure!(
        custody["schema"] == "foundation-epoch271-encrypted-verification-tail-custody-v1"
            && custody["plan"] == launch["plan"]
            && custody["admission"] == launch["admission"]
            && custody["source"] == json!(proof())
            && custody["source_identity"] == json!(expected)
            && custody["invocation_id"] == PARK_IID
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["local_source_revalidated"] == true
            && custody["retirement_authorized"] == false
            && custody["publication_authorized"] == false
            && manifest["schema"] == "foundation-epoch271-encrypted-verification-tail-manifest-v1"
            && manifest["epoch"] == 271
            && closed["unique_retained_tail"] == tail
            && manifest["retained_tail"] == tail
            && manifest["object_key"] == object_key()
            && manifest["format"] == FORMAT
            && manifest["plaintext_length"] == SOURCE_BYTES
            && manifest["plaintext_sha256"] == SOURCE_SHA
            && manifest["source_manifest_sha256"] == closed["manifest"]["sha256"]
            && manifest["canonical_archive"] == false,
        "epoch 271 custody lacks exact recovered plaintext or the unique 272 tail"
    );
    Ok(())
}

async fn authenticate(client: &Client, custody: &Value) -> Result<()> {
    let manifest = &custody["manifest"];
    let wire_sha = manifest["ciphertext_sha256"]
        .as_str()
        .filter(|sha| digest(sha))
        .context("invalid epoch 271 ciphertext SHA-256")?;
    let length = manifest["ciphertext_length"]
        .as_u64()
        .filter(|n| (SOURCE_BYTES..=SOURCE_BYTES + OVERHEAD).contains(n))
        .context("invalid epoch 271 ciphertext length")?;
    let etag = manifest["object_etag"]
        .as_str()
        .context("missing epoch 271 ciphertext ETag")?;
    let (digest, parts) = etag
        .split_once('-')
        .context("invalid epoch 271 multipart ETag")?;
    ensure!(
        is_lower_hex(digest, 32) && parts == length.div_ceil(DEFAULT_PART_SIZE).to_string(),
        "epoch 271 multipart ETag does not match ciphertext length"
    );
    saved(&intent_binding(&object_key(), wire_sha, length)?)?;
    openpgp::authenticated_head(client, custody, &object_key(), length, wire_sha, etag).await?;
    Ok(())
}

struct Native {
    client: Client,
    custody: Value,
    launch_ref: Bound,
    launch: Value,
    key_ref: Bound,
    closed: Value,
    quarantine: PathBuf,
    expected: Stamp,
    stamp: Option<Stamp>,
    operation: Value,
}

impl Native {
    fn phase_name(phase: &str) -> String {
        format!("archive271-verification-tail-retire-{phase}.json")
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
        verify_closed(&self.closed)?;
        park_terminal()?;
        verify_key(&self.launch_ref, &self.launch, &self.key_ref)?;
        let source = Path::new(SOURCE);
        ensure!(
            retirement::absent(&source.with_extension("jet.sha256"))?,
            "epoch 271 private window now has a checksum sidecar"
        );
        let run = source
            .parent()
            .and_then(Path::parent)
            .context("missing original run root")?;
        retirement::require_no_scheduled_readers(run, source)?;
        for path in [source, &self.quarantine] {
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
            retirement::absent(Path::new(SOURCE))?,
            "original path reappeared"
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
        ensure!(parent.canonicalize()? == parent, "archive directory alias");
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
            source: !retirement::absent(Path::new(SOURCE))?,
            quarantine: !retirement::absent(&self.quarantine)?,
            intent: exists("intent")?,
            verified: exists("quarantine-verified")?,
            unlink: exists("unlink-intent")?,
            complete: exists("completion")?,
        })
    }

    async fn step(&mut self, step: runner::RetireStep) -> Result<()> {
        use runner::RetireStep::*;
        let source = Path::new(SOURCE);
        match step {
            Inspect => self.inspect()?,
            HashOriginal | HashQuarantine => {
                let original = step == HashOriginal;
                let path = if original { source } else { &self.quarantine };
                self.stamp = Some(retirement::body_at(
                    path,
                    &self.expected,
                    SOURCE_SHA,
                    original,
                )?);
            }
            CheckOnly => println!(
                "{}",
                json!({
                    "epoch":271, "status":"retirement-check-passed", "operation":self.operation,
                    "source_sha256_verified_this_check":self.stamp.is_some(),
                    "mutation_performed":false, "disk_credit_bytes":0
                })
            ),
            Intent => self.save("intent", json!({"source_stamp":self.stamp()?}))?,
            ReconcileIntent => ensure!(
                self.phase("intent")?["source_stamp"] == json!(self.expected),
                "epoch 271 intent inode differs"
            ),
            BeforeRename | BeforeUnlink => {
                authenticate(&self.client, &self.custody).await?;
                self.inspect()?;
            }
            Rename => {
                let from = Self::directory(source)?;
                let to = Self::directory(&self.quarantine)?;
                ensure!(
                    from.metadata()?.dev() == to.metadata()?.dev()
                        && super::source(&self.candidate["archive"])? == self.expected,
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
                    "original path remains after quarantine"
                );
            }
            QuarantineProof => {
                let stamp = self.stamp()?;
                if retirement::absent(&Self::phase_path("quarantine-verified"))? {
                    self.save(
                        "quarantine-verified",
                        json!({
                            "source_body_identity":self.expected, "quarantine_stamp":stamp,
                            "complete_local_sha256_verified":true
                        }),
                    )?;
                } else {
                    ensure!(
                        self.phase("quarantine-verified")?["quarantine_stamp"] == json!(stamp),
                        "epoch 271 quarantine inode changed"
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
                    "epoch 271 quarantine changed before unlink"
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
                        "source_and_quarantine_absent":true, "requires_fresh_capacity_observation":true,
                        "publication_authorized":false, "remote_mutations":false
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

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    let plan: Plan = serde_json::from_value(value)?;
    let check = action == CHECK;
    let filename = if check {
        "retire-check.json"
    } else {
        "retire.json"
    };
    ensure!(
        command(action)
            && spec.path == Path::new(ROOT).join(filename)
            && plan.schema == "foundation-epoch271-encrypted-verification-tail-retirement-plan-v1"
            && (check || plan.local_private_retirement_authorized),
        "epoch 271 retirement requires its exact sealed local plan"
    );
    let launch_ref = park_record("launch.json", LAUNCH_SHA);
    let key_ref = park_record("live-key-identity.json", KEY_PROOF_SHA);
    let launch = saved(&launch_ref)?;
    let park_plan: Bound = serde_json::from_value(launch["plan"].clone())?;
    let parked: super::Plan = serde_json::from_value(saved(&park_plan)?)?;
    ensure!(
        launch["schema"] == "foundation-epoch271-verification-tail-custody-launch-v1"
            && launch["actual"]["Id"] == UNIT
            && launch["actual"]["InvocationID"] == PARK_IID
            && launch["retirement_authorized"] == false
            && launch["publication_authorized"] == false
            && park_plan.path == Path::new(ROOT).join("park.json")
            && parked.schema == PLAN_SCHEMA
            && json!(parked.mapping) == json!(plan.mapping)
            && json!(parked.admission) == launch["admission"]
            && plan.custody.path
                == Path::new(STATE).join("receipts").join(format!(
                    "archive271-verification-tail-custody-{}.json",
                    park_plan.sha256
                )),
        "foreign epoch 271 verification-tail custody receipt or launch"
    );
    let closed = saved(&proof())?;
    let expected = expected_identity(&closed)?;
    validate_canonical_evidence(&closed)?;
    let custody = saved(&plan.custody)?;
    manifest_scope(&custody, &launch, &closed, &expected)?;
    let terminal = park_terminal()?;
    verify_key(&launch_ref, &launch, &key_ref)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 271 holding bucket");
    let client = s3_client(&config);
    authenticate(&client, &custody).await?;
    let quarantine = Path::new(STATE)
        .join("quarantine")
        .join(format!("archive271-tail-{SOURCE_SHA}.blob"));
    let operation = json!({
        "schema": "foundation-epoch271-verification-tail-retirement-operation-v1", "epoch": 271,
        "source": SOURCE, "source_identity": expected, "source_proof": proof(),
        "sha256": SOURCE_SHA, "source_allocated_bytes": closed["allocated_bytes"],
        "quarantine": quarantine, "custody": plan.custody, "park_launch": launch_ref,
        "park_key": key_ref, "park_pid1_exit": terminal["__CURSOR"], "canonical_archive": false,
    });
    let _locks = retirement::retirement_locks()?;
    runner::retire(
        &mut Native {
            client,
            custody,
            launch_ref,
            launch,
            key_ref,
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
    fn requires_restored_plaintext_and_every_unique_tail_position() -> Result<()> {
        let expected = Stamp {
            device: 1,
            inode: 2,
            length: SOURCE_BYTES,
            uid: 1000,
            gid: 1000,
            mode: 0o400,
            links: 1,
            mtime_ns: 3,
            ctime_ns: 4,
        };
        let launch =
            json!({ "plan": {"sha256": "a".repeat(64)}, "admission": {"sha256": "b".repeat(64)} });
        let tail = json!({ "first_slot": FIRST_TAIL_SLOT, "last_slot": LAST_TAIL_SLOT, "positions": TAIL_POSITIONS });
        let closed =
            json!({ "unique_retained_tail": tail, "manifest": {"sha256": "c".repeat(64)} });
        let custody = json!({
            "schema": "foundation-epoch271-encrypted-verification-tail-custody-v1", "source": proof(),
            "plan": launch["plan"], "admission": launch["admission"], "invocation_id": PARK_IID,
            "source_identity": expected, "remote_authenticated_decryption_verified": true,
            "restored_plaintext_reread_verified": true, "local_source_revalidated": true,
            "retirement_authorized": false, "publication_authorized": false,
            "manifest": {
                "schema": "foundation-epoch271-encrypted-verification-tail-manifest-v1", "epoch": 271,
                "retained_tail": tail, "object_key": object_key(), "format": FORMAT,
                "plaintext_length": SOURCE_BYTES, "plaintext_sha256": SOURCE_SHA,
                "source_manifest_sha256": closed["manifest"]["sha256"], "canonical_archive": false,
            },
        });
        manifest_scope(&custody, &launch, &closed, &expected)?;
        for (pointer, replacement) in [
            ("/remote_authenticated_decryption_verified", json!(false)),
            ("/restored_plaintext_reread_verified", json!(false)),
            (
                "/manifest/retained_tail/positions",
                json!(TAIL_POSITIONS - 1),
            ),
            ("/manifest/source_manifest_sha256", json!("d".repeat(64))),
            ("/source_identity/inode", json!(9)),
            ("/invocation_id", json!("0".repeat(32))),
        ] {
            let mut changed = custody.clone();
            *changed.pointer_mut(pointer).unwrap() = replacement;
            assert!(
                manifest_scope(&changed, &launch, &closed, &expected).is_err(),
                "{pointer}"
            );
        }
        Ok(())
    }
}
