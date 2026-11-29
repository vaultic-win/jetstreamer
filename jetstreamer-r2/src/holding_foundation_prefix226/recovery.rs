//! Authenticate the completed encrypted prefix custody before releasing local space.
use super::*;
use std::process::Command;

const CHECK_RETIRE: &str = "holding-foundation-226-prefix-check-retire";
const RETIRE: &str = "holding-foundation-226-prefix-retire";
const CYCLE_LOCK: &str =
    "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const LOCAL_LOCK: &str = "/home/ubuntu/.jetstreamer-private/r2-receipts/local-mutation.lock";
const SCANNER: &str =
    "/home/ubuntu/.codex/diagnostics/horizon248-retirement-preflight-v233-a1/scheduled-readers.py";
const SCANNER_SHA: &str = "37658a5146f2e09bd50927cb5d07cb75cdbb129a237513d5fdec2901c524ef64";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Recovery {
    schema: String,
    mapping: Bound,
    launch: Bound,
    custody: Bound,
    key_custody: Bound,
    prior_check: Option<Bound>,
    roster: Option<Bound>,
}

fn lock(path: &str, uid: u32) -> Result<File> {
    let path = Path::new(path);
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let info = file.metadata()?;
    ensure!(
        path.canonicalize()? == path
            && info.is_file()
            && info.uid() == uid
            && info.nlink() == 1
            && info.mode() & 0o077 == 0
            && unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "unsafe or busy epoch 226 retirement lock"
    );
    Ok(file)
}

fn clean_exit(iid: &str) -> Result<Value> {
    let status = closure::properties(UNIT, iid, true)?;
    ensure!(
        status["ActiveState"] == "inactive"
            && status["Result"] == "success"
            && status["ExecMainStatus"] == "0"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UNIT)
                .try_exists()?
            && fs::read_dir(Path::new(ROOT).join("stage"))?
                .next()
                .is_none(),
        "epoch 226 prefix holding has not exited and drained cleanly"
    );
    let journal = Command::new("/usr/bin/journalctl")
        .args([
            "--quiet",
            "--no-pager",
            "-o",
            "json",
            "--lines=2",
            "_PID=1",
            "_UID=0",
        ])
        .arg(format!("UNIT={UNIT}"))
        .arg(format!("INVOCATION_ID={iid}"))
        .arg("MESSAGE_ID=7ad2d189f7e94e70a38c781354912448")
        .output()?;
    ensure!(
        journal.status.success(),
        "cannot read epoch 226 custody terminal journal"
    );
    let event: Value =
        serde_json::from_slice(&journal.stdout).context("missing unique custody terminal event")?;
    ensure!(
        event["UNIT"] == UNIT
            && event["INVOCATION_ID"] == iid
            && event["_PID"] == "1"
            && event["_UID"] == "0"
            && event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
        "epoch 226 custody terminal invocation differs"
    );
    Ok(
        json!({"invocation_id":iid,"cursor":event["__CURSOR"],"unix_microseconds":event["__REALTIME_TIMESTAMP"]}),
    )
}

fn check_key(reference: &Bound, launch: &Bound, iid: &str, exit: &Value) -> Result<()> {
    let root = Path::new(ROOT);
    ensure!(
        reference.path == root.join("key-custody.json"),
        "foreign epoch 226 key receipt path"
    );
    let held = saved(reference)?;
    let key = openpgp::key_file(root, "prefix-custody.key", false)?;
    let stamp = Stamp::of(&key.symlink_metadata()?);
    let bytes = read_stable_bounded(&key, 65, "retained epoch 226 prefix key")?;
    let terminal_us: u64 = exit["unix_microseconds"]
        .as_str()
        .context("custody terminal time")?
        .parse()?;
    ensure!(
        held["schema"] == "foundation-epoch226-prefix-live-key-custody-v1"
            && held["epoch"] == 226
            && held["launch"] == json!(launch)
            && held["invocation_id"] == iid
            && held["recorded_unix_seconds"]
                .as_u64()
                .is_some_and(|time| time <= terminal_us / 1_000_000)
            && held["key"]["path"] == json!(key)
            && held["key"]["identity"] == json!(stamp)
            && held["key"]["sha256"] == hex_lower(&Sha256::digest(bytes))
            && Stamp::of(&key.symlink_metadata()?) == stamp,
        "retained epoch 226 key differs from the live custody binding"
    );
    Ok(())
}

fn reviewed_quarantine_reference(row: &Value, path: &Path) -> bool {
    // These exact configurations probe directory metadata or refer to the
    // separate epoch 225/268 quarantine. The scanner still follows their commands.
    const REVIEWED: &[(&str, &[&str], &str)] = &[
        (
            "/etc/systemd/system/horizon-canonical-reference-metadata775-capability.service",
            &[],
            "129b925cfb06642d4890bade519a36223a9e966f4350b3e37984acf1c025c1e7",
        ),
        (
            "/etc/systemd/system/horizon-cold209-phase-v1-access.service",
            &[],
            "5f945b7ff197f5dbbda3388ec26ebdc042b38e3e44b35b4e0d31bd75fbbe3e2a",
        ),
        (
            "/etc/systemd/system/horizon-cold207-phase-v1-access.service",
            &[],
            "6a76fb51760ab666ef36e360704b81ca53571828c4b979e3da6ccf3258faba76",
        ),
        (
            "/etc/systemd/system/horizon-cold207-access-effective784-v2.service",
            &[],
            "4262c54ac8d2f7c884478f2730173a9e8541c966bec8f66b5812cf6c1d315188",
        ),
        (
            "/etc/systemd/system/horizon-canonical-reference-metadata775-capability-v2.service",
            &[],
            "d380b6d928e6d995cb5327a586fa0df6e1545d72cdf7a231213235a0f2526d14",
        ),
        (
            "/etc/systemd/system/horizon-qualify-old225-normal-access-v1.service",
            &[],
            "037424e248e01ea24a5be4d50f522a88589e1bc2d770f8b37bd39d1e940ad617",
        ),
        (
            "/run/systemd/transient/horizon268-cid-retire-v178-a3.service",
            &[
                "/run/horizon268-cid-retire-v178-a3/confine.py",
                "/run/horizon268-holding-build-v178-a1/src/retire268.py",
            ],
            "a39d416ca18b1fb00c94fc228a4c90bece66394c1b6b95532c60023dee04287d",
        ),
        (
            "/run/systemd/transient/horizon268-cid-retire-v178-a2.service",
            &["/run/horizon268-holding-build-v178-a1/src/retire268.py"],
            "a39d416ca18b1fb00c94fc228a4c90bece66394c1b6b95532c60023dee04287d",
        ),
    ];
    path == Path::new(STATE)
        .join("quarantine")
        .join(format!("226-prefix-{CLEAR_SHA}.blob"))
        && row["targets"] == json!([path])
        && REVIEWED.iter().any(|(origin, chain, sha)| {
            row["origin"] == *origin && row["chain"] == json!(chain) && row["sha256"] == *sha
        })
}

fn scheduled(path: &Path) -> Result<Value> {
    const CODE: &str = r#"import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]); raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()==sys.argv[2]
old=b'roots=[p.parents[1] for p in targets]'; assert raw.count(old)==1
ns={'EXACT_RUN_ROOT':Path(sys.argv[3]),'__name__':'scheduled_census'}
exec(compile(raw.replace(old,b'roots=[EXACT_RUN_ROOT for p in targets]'),str(p),'exec'),ns)
ns['TARGETS']=[sys.argv[4]]
print(json.dumps(ns['scan']()))"#;
    let parent = path.parent().context("prefix reader path has no parent")?;
    let root = if path == Path::new(SOURCE) {
        parent.parent().context("prefix reader run root missing")?
    } else {
        parent
    };
    let output = Command::new("/usr/bin/python3")
        .args(["-B", "-c", CODE, SCANNER, SCANNER_SHA])
        .arg(root)
        .arg(path)
        .output()?;
    ensure!(
        output.status.success(),
        "epoch 226 scheduled reader census failed"
    );
    let rows: Value = serde_json::from_slice(&output.stdout)?;
    ensure!(
        rows["files"].as_u64().is_some_and(|n| n > 0)
            && rows["inspected_command_sources"]
                .as_u64()
                .is_some_and(|n| n > 0)
            && rows["remaining"]
                .as_array()
                .is_some_and(|references| references
                    .iter()
                    .all(|row| reviewed_quarantine_reference(row, path)))
            && rows["unresolved"] == json!([]),
        "epoch 226 prefix still has scheduled or unresolved readers: {rows}"
    );
    Ok(rows)
}

async fn authenticate(client: &Client, custody: &Value) -> Result<()> {
    let m = &custody["manifest"];
    let key = format!("{SUBPREFIX}encrypted-prefix226/{CLEAR_SHA}.blob");
    let wire = m["ciphertext_sha256"]
        .as_str()
        .context("missing encrypted prefix digest")?;
    let length = m["ciphertext_length"]
        .as_u64()
        .context("missing encrypted prefix length")?;
    let etag = m["object_etag"]
        .as_str()
        .context("missing encrypted prefix ETag")?;
    let (part_hash, parts) = etag
        .split_once('-')
        .context("missing prefix multipart ETag")?;
    ensure!(
        m["schema"] == "foundation-epoch226-encrypted-prefix-manifest-v1"
            && m["epoch"] == 226
            && m["object_key"] == key
            && m["format"] == FORMAT
            && m["canonical_archive"] == false
            && m["plaintext_length"] == CLEAR_BYTES
            && m["plaintext_sha256"] == CLEAR_SHA
            && m["segment_manifest_sha256"] == MANIFEST.1
            && digest(wire)
            && (CLEAR_BYTES..=CLEAR_BYTES + CIPHER_OVERHEAD).contains(&length)
            && is_lower_hex(part_hash, 32)
            && parts == length.div_ceil(DEFAULT_PART_SIZE).to_string(),
        "encrypted epoch 226 prefix manifest differs"
    );
    let bytes = serde_json::to_vec(m)?;
    let digest = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&digest)?;
    ensure!(
        custody["manifest_key"] == marker && custody["manifest_sha256"] == digest,
        "epoch 226 custody manifest binding differs"
    );
    let remote_manifest = get_mutable_object(client, BUCKET, &marker)
        .await?
        .context("missing authenticated epoch 226 prefix manifest")?;
    ensure!(
        remote_manifest.bytes == bytes,
        "remote epoch 226 prefix manifest bytes differ"
    );
    let object = head_archive(client, BUCKET, &key)
        .await?
        .context("missing epoch 226 encrypted prefix")?;
    remote_matches(&object, &key, length, wire, Some(etag))
}

async fn restore(
    client: &Client,
    plan: &Recovery,
    spec: &Bound,
    custody: &Value,
    original: &Stamp,
) -> Result<()> {
    let roster = plan
        .roster
        .as_ref()
        .context("epoch 226 restore roster missing")?;
    let unit = reservation::RESTORE_UNIT;
    let root = Path::new(ROOT);
    let stage = root.join("restore-stage");
    let store = Path::new(STATE).join("restores");
    private(&stage)?;
    private(&store)?;
    let protected = placement(roster, &stage, original, unit)?;
    ensure!(
        stage.metadata()?.dev() == store.metadata()?.dev(),
        "epoch 226 restore would require a second filesystem copy"
    );
    let target = store.join(format!("226-prefix-{CLEAR_SHA}.jet"));
    ensure!(
        retirement::absent(&target)?,
        "epoch 226 restore target already exists"
    );
    let key = openpgp::key_file(root, "prefix-custody.key", false)?;
    let home = tempfile::Builder::new()
        .prefix("gpg-restore-")
        .tempdir_in(root)?;
    let pending = tempfile::NamedTempFile::new_in(&stage)?;
    let output = pending.reopen()?;
    let manifest = &custody["manifest"];
    let read_stage = stage.clone();
    openpgp::read_decrypted(
        client,
        RemoteReadSpec {
            bucket: BUCKET,
            key: manifest["object_key"]
                .as_str()
                .context("authenticated prefix key missing")?,
            etag: manifest["object_etag"]
                .as_str()
                .context("authenticated prefix ETag missing")?,
            expected_length: manifest["ciphertext_length"]
                .as_u64()
                .context("authenticated prefix length missing")?,
            expected_sha256: manifest["ciphertext_sha256"]
                .as_str()
                .context("authenticated prefix digest missing")?,
            concurrency: 2,
        },
        openpgp::gpg(home.path(), &key)?,
        move |clear| {
            openpgp::copy_verified_plaintext(clear, &output, CLEAR_BYTES, CLEAR_SHA, || {
                ensure!(
                    available(&read_stage)? >= protected + (1 << 20),
                    "epoch 226 restore crossed the protected floor"
                );
                Ok(())
            })?;
            output.sync_all()?;
            Ok(())
        },
    )
    .await?;
    let id = regular_identity(pending.path())?;
    ensure!(
        id.length == CLEAR_BYTES
            && hash_and_etag(pending.path(), id, DEFAULT_PART_SIZE)?.sha256_hex == CLEAR_SHA,
        "epoch 226 restored prefix differs from the original digest"
    );
    authenticate(client, custody).await?;
    ensure!(
        available(&stage)? >= protected,
        "epoch 226 restore crossed the protected disk floor"
    );
    pending
        .as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    pending.as_file().sync_all()?;
    pending.persist_noclobber(&target)?;
    File::open(&stage)?.sync_all()?;
    File::open(&store)?.sync_all()?;
    let result = receipt(
        &format!("prefix226-restored-{}.json", spec.sha256),
        &json!({
        "schema":"foundation-epoch226-prefix-restoration-v1","epoch":226,"plan":spec,
        "custody":plan.custody,"roster":roster,"path":target,"sha256":CLEAR_SHA,
        "identity":Stamp::of(&target.symlink_metadata()?),"segment_manifest":binding(MANIFEST),
        "authenticated_ciphertext_and_plaintext_verified":true,"source_rebind_required":true,
        "remote_mutations":false,"publication_authorized":false}),
    )?;
    println!("{}", result.display());
    Ok(())
}

fn record(leaf: &str) -> PathBuf {
    Path::new(STATE)
        .join("receipts")
        .join(format!("prefix226-retire-{leaf}.json"))
}

struct Retirement<'a> {
    client: &'a Client,
    custody: Value,
    operation: Value,
    spec: &'a Bound,
    expected: Stamp,
    verified: Option<Stamp>,
    quarantine: PathBuf,
    local_allocated: u64,
    check_only: bool,
    cadence_fence: Option<File>,
}

impl Retirement<'_> {
    fn prior(&self, leaf: &str) -> Result<Value> {
        retirement::record_at(&record(leaf), &self.operation, 0)
    }

    fn write(&self, leaf: &str, body: Value) -> Result<PathBuf> {
        let path = record(leaf);
        if !retirement::absent(&path)? {
            ensure!(
                self.prior(leaf)? == body,
                "epoch 226 {leaf} evidence changed"
            );
            return Ok(path);
        }
        receipt(&format!("prefix226-retire-{leaf}.json"), &body)
    }

    fn inspect(&self) -> Result<()> {
        let (handoff, terminal) = closure_documents()?;
        ensure!(
            stamp_matches_handoff(&self.expected, &handoff),
            "prefix original stamp differs"
        );
        assembled_retained(&terminal, &self.expected)?;
        scheduled(Path::new(SOURCE))?;
        no_references(Path::new(SOURCE))?;
        if !retirement::absent(&self.quarantine)? {
            scheduled(&self.quarantine)?;
            no_references(&self.quarantine)?;
        }
        Ok(())
    }

    fn chain(&self) -> Result<()> {
        self.prior("intent")?;
        retirement::validate_chain(
            &self.expected,
            &self.prior("quarantine-verified")?,
            &self.prior("unlink-intent")?,
        )
    }

    fn verified_original_stamp(&self) -> Result<Stamp> {
        let (handoff, _) = closure_documents()?;
        let stamp = source(&handoff)?;
        ensure!(
            stamp == self.expected,
            "the checked prefix generation changed"
        );
        Ok(stamp)
    }
}

impl runner::RetireOperations for Retirement<'_> {
    fn state(&self) -> Result<runner::RetireState> {
        let exists = |leaf| retirement::absent(&record(leaf)).map(|absent| !absent);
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
        let path = Path::new(SOURCE);
        let op = &self.operation;
        match step {
            VerifyComplete => {
                self.chain()?;
                let receipt = self.prior("completion")?;
                ensure!(
                    receipt["source_and_quarantine_absent"] == true,
                    "missing completed prefix absence proof"
                );
                println!("{}", record("completion").display());
            }
            Inspect => self.inspect()?,
            HashOriginal => {
                // Apply already carries a complete recent SHA-256 check. Match
                // its inode here and hash the complete body again after rename.
                self.verified = Some(if self.check_only {
                    retirement::body_at(path, &self.expected, CLEAR_SHA, true)?
                } else {
                    self.verified_original_stamp()?
                })
            }
            CheckOnly => {
                if self.state()?.intent {
                    println!("epoch 226 interrupted retirement chain validated");
                } else {
                    self.inspect()?;
                    let at = clock()?;
                    let check = self.write(
                        &format!("check-{at}"),
                        json!({"operation":op,"check_spec":self.spec,
                        "source_identity":self.verified,"recorded_unix_seconds":at,
                        "full_source_sha256_verified":true,"retirement_authorized":false}),
                    )?;
                    println!("{}", check.display());
                }
            }
            Intent => {
                ensure!(
                    self.verified.as_ref() == Some(&self.expected),
                    "prefix lacks verified original body"
                );
                self.write("intent", json!({"operation":op,"authorization":self.spec,
                    "original_allocated_bytes":self.local_allocated,"raw_segment_manifest_retained":true}))?;
            }
            ReconcileIntent => {
                self.local_allocated = self.prior("intent")?["original_allocated_bytes"]
                    .as_u64()
                    .context("epoch 226 retirement allocation missing")?;
                if !retirement::absent(path)? {
                    self.verified = Some(self.verified_original_stamp()?);
                } else if retirement::absent(&self.quarantine)? {
                    self.chain()?;
                }
            }
            BeforeRename | BeforeUnlink => {
                if step == BeforeUnlink || !retirement::absent(path)? {
                    self.cadence_fence = Some(lock(CYCLE_LOCK, 0)?);
                }
                self.inspect()?;
                authenticate(self.client, &self.custody).await?;
            }
            Rename => {
                ensure!(
                    self.cadence_fence.is_some(),
                    "epoch 226 rename requires the cadence fence"
                );
                ensure!(
                    Stamp::of(&path.symlink_metadata()?) == self.expected,
                    "prefix changed before rename"
                );
                let from = directory(path.parent().context("missing epoch 226 source parent")?)?;
                let to = directory(
                    self.quarantine
                        .parent()
                        .context("missing epoch 226 quarantine parent")?,
                )?;
                ensure!(
                    from.metadata()?.dev() == to.metadata()?.dev(),
                    "epoch 226 quarantine must share source filesystem"
                );
                retirement::rename_child(
                    &from,
                    path.file_name().unwrap(),
                    &to,
                    self.quarantine.file_name().unwrap(),
                )?;
                self.cadence_fence.take();
            }
            HashQuarantine => {
                let state = self.state()?;
                self.verified = Some(if state.verified && state.unlink {
                    // An interrupted unlink can reuse its sealed full hash only
                    // while the quarantined inode still has the exact checked stamp.
                    self.chain()?;
                    let document = self.prior("quarantine-verified")?;
                    let stamp: Stamp =
                        serde_json::from_value(document["quarantine_stamp"].clone())?;
                    let current = self.quarantine.symlink_metadata()?;
                    ensure!(
                        self.quarantine.canonicalize()? == self.quarantine
                            && current.is_file()
                            && Stamp::of(&current) == stamp,
                        "the verified epoch 226 quarantine generation changed"
                    );
                    stamp
                } else {
                    retirement::body_at(&self.quarantine, &self.expected, CLEAR_SHA, false)?
                });
            }
            QuarantineProof => {
                self.write(
                    "quarantine-verified",
                    json!({"operation":op,"source_body_identity":self.expected,
                    "quarantine_stamp":self.verified,"complete_local_sha256_verified":true}),
                )?;
            }
            UnlinkIntent => {
                self.write(
                    "unlink-intent",
                    json!({"operation":op,"quarantine_verification":self.verified}),
                )?;
                self.chain()?;
            }
            Unlink => {
                ensure!(
                    self.cadence_fence.is_some(),
                    "epoch 226 unlink requires the cadence fence"
                );
                ensure!(
                    retirement::absent(path)?
                        && Some(Stamp::of(&self.quarantine.symlink_metadata()?)) == self.verified,
                    "epoch 226 quarantine changed before exact unlink"
                );
                let dir = directory(
                    self.quarantine
                        .parent()
                        .context("missing epoch 226 quarantine parent")?,
                )?;
                retirement::unlink_child(&dir, self.quarantine.file_name().unwrap())?;
                self.cadence_fence.take();
            }
            VerifyChain => self.chain()?,
            Complete => {
                ensure!(
                    retirement::absent(path)? && retirement::absent(&self.quarantine)?,
                    "epoch 226 prefix still present"
                );
                self.write("completion", json!({"operation":op,"source_and_quarantine_absent":true,
                    "verified_source_allocated_bytes_removed":self.local_allocated,"recorded_unix_seconds":clock()?,
                    "fresh_full_roster_required_for_capacity_credit":true,"remote_mutations":false}))?;
                println!("{}", record("completion").display());
            }
        }
        Ok(())
    }
}

fn directory(path: &Path) -> Result<File> {
    ensure!(
        path.canonicalize()? == path,
        "aliased epoch 226 retirement directory"
    );
    Ok(OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(path)?)
}

pub(super) fn command(action: &str) -> bool {
    matches!(action, CHECK_RETIRE | RETIRE | reservation::RESTORE)
}

pub(super) async fn run(action: &str, value: Value, spec: &Bound) -> Result<()> {
    let plan: Recovery = serde_json::from_value(value)?;
    let check = action == CHECK_RETIRE;
    let is_restore = action == reservation::RESTORE;
    ensure!(
        plan.schema == "foundation-epoch226-prefix-recovery-plan-v1"
            && plan.launch.path == Path::new(ROOT).join("park-launch.json")
            && (action == RETIRE) == plan.prior_check.is_some()
            && is_restore == plan.roster.is_some(),
        "foreign epoch 226 prefix recovery plan"
    );
    mapping(&plan.mapping)?;
    let _mutation = (!is_restore).then(|| lock(LOCAL_LOCK, 1000)).transpose()?;
    let launch = saved(&plan.launch)?;
    let iid = launch["invocation_id"]
        .as_str()
        .context("prefix custody invocation absent")?;
    let park: Bound = serde_json::from_value(launch["plan"].clone())?;
    ensure!(
        launch["schema"] == reservation::LAUNCH_SCHEMA
            && launch["unit"] == UNIT
            && is_lower_hex(iid, 32)
            && park.path == Path::new(ROOT).join("park.json")
            && saved(&park)?["mapping"] == json!(plan.mapping)
            && plan.custody.path
                == Path::new(STATE)
                    .join("receipts")
                    .join(format!("prefix226-custody-{}.json", park.sha256)),
        "epoch 226 custody differs from its admitted invocation"
    );
    let done = clean_exit(iid)?;
    check_key(&plan.key_custody, &plan.launch, iid, &done)?;
    let custody = saved(&plan.custody)?;
    let held: Stamp = serde_json::from_value(custody["source_identity"].clone())?;
    let (handoff, _) = closure_documents()?;
    ensure!(
        custody["schema"] == "foundation-epoch226-encrypted-prefix-custody-v1"
            && custody["epoch"] == 226
            && custody["unit"] == UNIT
            && custody["invocation_id"] == iid
            && custody["plan"] == json!(park)
            && custody["source_handoff"] == json!(binding(HANDOFF))
            && custody["assembly_terminal"] == json!(binding(TERMINAL))
            && custody["segment_manifest"] == json!(binding(MANIFEST))
            && stamp_matches_handoff(&held, &handoff)
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_plaintext_reread_verified"] == true
            && custody["publication_authorized"] == false
            && custody["local_retirement_authorized"] == false,
        "epoch 226 encrypted custody lacks the completed restore proof"
    );
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign prefix custody bucket");
    if is_restore {
        let unit = reservation::RESTORE_UNIT;
        accounts229::admitted_scope(unit, MEMORY_BYTES)?;
        await_release(
            spec,
            plan.roster.as_ref().context("restore roster missing")?,
            unit,
        )?;
    }
    let client = s3_client(&config);
    authenticate(&client, &custody).await?;
    if is_restore {
        return restore(&client, &plan, spec, &custody, &held).await;
    }
    let quarantine = Path::new(STATE)
        .join("quarantine")
        .join(format!("226-prefix-{CLEAR_SHA}.blob"));
    let operation = json!({"schema":"foundation-epoch226-prefix-retirement-v1","epoch":226,
        "source":SOURCE,"source_identity":held,"sha256":CLEAR_SHA,"custody":plan.custody,
        "key_custody":plan.key_custody,"launch":plan.launch,"clean_exit":done,
        "quarantine":quarantine,"canonical_archive":false,"canonical_publication_authorized":false});
    if let Some(prior) = &plan.prior_check {
        let accepted = saved(prior)?;
        let t = accepted["recorded_unix_seconds"]
            .as_u64()
            .context("retirement check clock missing")?;
        ensure!(
            prior.path == record(&format!("check-{t}"))
                && accepted["operation"] == operation
                && accepted["source_identity"] == json!(held)
                && accepted["full_source_sha256_verified"] == true
                && accepted["retirement_authorized"] == false,
            "epoch 226 retirement check belongs to another prefix generation"
        );
        if retirement::absent(&record("intent"))? {
            ensure!(
                clock()?.checked_sub(t).is_some_and(|age| age <= 1800),
                "epoch 226 retirement check is stale"
            );
        }
    }
    let allocated = if retirement::absent(Path::new(SOURCE))? {
        0
    } else {
        Path::new(SOURCE).symlink_metadata()?.blocks() * 512
    };
    runner::retire(
        &mut Retirement {
            client: &client,
            custody,
            operation,
            spec,
            expected: held,
            verified: None,
            quarantine,
            local_allocated: allocated,
            check_only: check,
            cadence_fence: None,
        },
        check,
    )
    .await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quarantine_reference_requires_exact_reviewed_content_and_path() {
        let target = Path::new(STATE)
            .join("quarantine")
            .join(format!("226-prefix-{CLEAR_SHA}.blob"));
        let row = json!({
            "origin": "/etc/systemd/system/horizon-cold207-phase-v1-access.service",
            "chain": [],
            "targets": [target],
            "sha256": "6a76fb51760ab666ef36e360704b81ca53571828c4b979e3da6ccf3258faba76"
        });
        assert!(reviewed_quarantine_reference(&row, &target));
        assert!(!reviewed_quarantine_reference(&row, Path::new(SOURCE)));
        for (key, value) in [
            ("origin", json!("/tmp/other.service")),
            ("chain", json!(["/tmp/other.py"])),
            ("targets", json!([SOURCE])),
            ("sha256", json!("changed config")),
        ] {
            let mut changed = row.clone();
            changed[key] = value;
            assert!(!reviewed_quarantine_reference(&changed, &target));
        }
    }
}
