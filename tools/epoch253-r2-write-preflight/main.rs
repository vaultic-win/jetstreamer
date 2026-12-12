//! Explicit rustc target, deliberately outside Cargo target discovery.
//! This helper cannot upload bytes, complete multipart, publish readiness, or list uploads.
mod engine;
mod policy;
use aws_credential_types::{Credentials, provider::SharedCredentialsProvider};
use aws_sdk_s3::{
    Client,
    config::{
        BehaviorVersion, Builder, RequestChecksumCalculation, retry::RetryConfig,
        timeout::TimeoutConfig,
    },
    error::ProvideErrorMetadata,
};
use aws_types::region::Region;
use engine::{Aborted, Journal, Key, Remote};
use policy::*;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    env,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::{
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    path::{Path, PathBuf},
    time::Duration,
};

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn same(a: &fs::Metadata, b: &fs::Metadata) -> bool {
    a.dev() == b.dev()
        && a.ino() == b.ino()
        && a.len() == b.len()
        && a.mtime() == b.mtime()
        && a.mtime_nsec() == b.mtime_nsec()
}
fn parents(path: &Path) -> Result<()> {
    require(
        path.is_absolute() && path.canonicalize().map_err(|_| Fault("path-custody"))? == path,
        "path-custody",
    )?;
    for parent in path.ancestors().skip(1) {
        let m = fs::symlink_metadata(parent).map_err(|_| Fault("parent-custody"))?;
        require(
            m.is_dir() && (m.uid() == 0 || m.uid() == 1000) && m.mode() & 0o022 == 0,
            "parent-custody",
        )?;
    }
    Ok(())
}
fn bounded_file(path: &Path, sealed: bool) -> Result<Vec<u8>> {
    parents(path)?;
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(path)
        .map_err(|_| Fault("metadata-open"))?;
    let m = f.metadata().map_err(|_| Fault("metadata-stat"))?;
    require(
        m.is_file()
            && m.uid() == 0
            && m.nlink() == 1
            && m.len() <= 4 * 1024 * 1024
            && m.mode() & 0o777 == if sealed { 0o400 } else { 0o600 },
        "metadata-custody",
    )?;
    let mut bytes = Vec::new();
    f.read_to_end(&mut bytes)
        .map_err(|_| Fault("metadata-read"))?;
    require(
        same(&m, &f.metadata().map_err(|_| Fault("metadata-stat"))?)
            && same(
                &m,
                &fs::symlink_metadata(path).map_err(|_| Fault("metadata-stat"))?,
            ),
        "metadata-changed",
    )?;
    Ok(bytes)
}
fn sealed<T: serde::de::DeserializeOwned>(path: &Path, sha: &str) -> Result<T> {
    require(hex(sha, 64), "metadata-digest")?;
    let bytes = bounded_file(path, true)?;
    require(digest(&bytes) == sha, "metadata-digest")?;
    serde_json::from_slice(&bytes).map_err(|_| Fault("metadata-json"))
}
fn state_dir() -> Result<PathBuf> {
    let path = Path::new(ROOT).join("state");
    parents(&path)?;
    let m = fs::symlink_metadata(&path).map_err(|_| Fault("state-directory"))?;
    require(
        m.is_dir() && m.uid() == 0 && m.mode() & 0o777 == 0o700,
        "state-directory",
    )?;
    Ok(path)
}
fn write_new(dir: &Path, name: &str, data: &Value) -> Result<String> {
    // Immutable per-operation names: no overwrite, rename, deletion or history reset.
    let mut bytes = serde_json::to_vec(data).map_err(|_| Fault("journal-encode"))?;
    bytes.push(b'\n');
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(dir.join(name))
        .map_err(|_| Fault("journal-create"))?;
    f.write_all(&bytes).map_err(|_| Fault("journal-write"))?;
    f.sync_all().map_err(|_| Fault("journal-fsync"))?;
    File::open(dir)
        .and_then(|f| f.sync_all())
        .map_err(|_| Fault("journal-parent-fsync"))?;
    Ok(digest(&bytes))
}
// The approved native dispatcher retains both locks while it waits for this service.
// Pin its process lifetime and open file descriptions, not a stale numeric PID.
fn lock_line(text:&str,owner:u32,mode:&str)->bool {
    text.lines().filter_map(|l|l.strip_prefix("lock:")).any(|line|{
        let f:Vec<_>=line.split_whitespace().collect();
        f.len()==8 && f[1]=="FLOCK" && f[2]=="ADVISORY" && f[3]==mode
            && f[4]==owner.to_string() && f[6]=="0" && f[7]=="EOF"
    })
}
fn dispatcher(gate:&Gate)->Result<()> {
    let base=PathBuf::from(format!("/proc/{}",gate.dispatcher_pid));
    let ticks=||->Result<u64>{
        let st=fs::read_to_string(base.join("stat")).map_err(|_|Fault("owner-stat"))?;
        st.rsplit_once(')').and_then(|(_,s)|s.split_whitespace().nth(19))
            .and_then(|t|t.parse().ok()).ok_or(Fault("owner-ticks"))
    };
    require(ticks()?==gate.dispatcher_start_ticks
        && fs::read_link(base.join("exe")).map_err(|_|Fault("owner-image"))?==Path::new(ACTOR),"owner-identity")?;
    for (path,fd,mode) in [(CYCLE_LOCK,gate.cadence_fd,"WRITE"),(DESTINATION,gate.destination_fd,"READ")] {
        let actual=fs::metadata(base.join(format!("fd/{fd}"))).map_err(|_|Fault("owner-fd"))?;
        let expected=fs::symlink_metadata(path).map_err(|_|Fault("owner-target"))?;
        let info=fs::read_to_string(base.join(format!("fdinfo/{fd}"))).map_err(|_|Fault("owner-info"))?;
        require(same(&actual,&expected) && lock_line(&info,gate.dispatcher_pid,mode),"owner-custody")?;
    }
    require(ticks()?==gate.dispatcher_start_ticks,"owner-changed")
}
fn closed(plan:&Plan)->Result<()> {
    let closure:Value=sealed(Path::new(HANDOFF), &plan.handoff_sha256)?;
    let t=&closure["terminal"];
    require(closure["schema"]=="foundation-epoch253-committed-guard-drain-v1"
          && closure["epoch"]==253 && closure["capacity_released"]==true
          && closure["registration"]["sha256"]==REGISTRATION_SHA
          && closure["invocation_id"]=="00e28e2e5b2448018371d93079d949c9"
          && closure["publication_authorized"]==false
          && t["archive"]["path"]==format!("{DESTINATION}/{ARCHIVE}")
          && t["archive"]["sha256"]==plan.archive_sha256
          && t["archive"]["identity"]["length"]==plan.archive_bytes
          && t["terminal_bank"]["slot"]==109727999
          && t["verified_checkpoint"]["slot"]==109727021,"committed-source")
}
fn verify_image(plan: &Plan) -> Result<()> {
    let path = env::current_exe().map_err(|_| Fault("image-path"))?;
    require(
        path == Path::new(ROOT).join("epoch253-r2-write-preflight"),
        "image-path",
    )?;
    parents(&path)?;
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC)
        .open(&path)
        .map_err(|_| Fault("image-open"))?;
    let m = f.metadata().map_err(|_| Fault("image-stat"))?;
    require(
        m.is_file() && m.uid() == 0 && m.mode() & 0o222 == 0,
        "image-custody",
    )?;
    let mut hash = Sha256::new();
    let mut buf = [0u8; 65536];
    loop {
        let n = f.read(&mut buf).map_err(|_| Fault("image-read"))?;
        if n == 0 {
            break;
        }
        hash.update(&buf[..n]);
    }
    require(
        format!("{:x}", hash.finalize()) == plan.helper_sha256
            && same(&m, &f.metadata().map_err(|_| Fault("image-stat"))?)
            && same(
                &m,
                &fs::symlink_metadata(path).map_err(|_| Fault("image-stat"))?,
            ),
        "image-digest",
    )
}
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Identity {
    boot_id: String,
    invocation_id: String,
    pid: u32,
    unit: String,
}
fn identity(mode: &str) -> Result<Identity> {
    require(unsafe { libc::geteuid() } == 0, "service-uid")?;
    let unit = if mode == "probe" { UNIT } else { RECOVERY_UNIT };
    let cgroup = fs::read_to_string("/proc/self/cgroup").map_err(|_| Fault("service-cgroup"))?;
    require(
        cgroup.trim() == format!("0::/system.slice/{unit}"),
        "service-cgroup",
    )?;
    let invocation_id = env::var("INVOCATION_ID").map_err(|_| Fault("service-invocation"))?;
    require(hex(&invocation_id, 32), "service-invocation")?;
    let boot_id = fs::read_to_string("/proc/sys/kernel/random/boot_id")
        .map_err(|_| Fault("service-boot"))?
        .trim()
        .replace('-', "");
    require(hex(&boot_id, 32), "service-boot")?;
    Ok(Identity {
        boot_id,
        invocation_id,
        pid: std::process::id(),
        unit: unit.into(),
    })
}

struct S3 {
    client: Client,
    part_size: u64,
    archive_sha256: String,
}
fn client(plan: &Plan) -> Result<S3> {
    // The same native dispatch invocation supplies this pipe and both ordinary readers.
    // No secrets cross the manager's argument or environment properties.
    let input=fs::metadata("/proc/self/fd/0").map_err(|_|Fault("credential-input"))?;
    require(input.mode()&libc::S_IFMT==libc::S_IFIFO,"private-pipe")?;
    let mut raw=Vec::new();
    std::io::stdin().lock().take(4097).read_to_end(&mut raw).map_err(|_|Fault("credential-input"))?;
    require(raw.len()<=4096,"credential-overflow")?;
    let [origin,access,secret]:[String;3]=serde_json::from_slice(&raw).map_err(|_|Fault("credential-frame"))?;
    require([&access,&secret].iter().all(|v|!v.is_empty()&&v.bytes().all(|b|b.is_ascii_graphic())),"credential-encoding")?;
    let normalized=canonical_endpoint(&origin)?;
    require(normalized==origin,"noncanonical-destination")?;
    let endpoint=normalized.strip_suffix(&format!("/{BUCKET}")).ok_or(Fault("invalid-bucket"))?;
    let credentials = Credentials::new(access, secret, None, None, "horizon-e253-preflight");
    let conf = Builder::new()
        .behavior_version(BehaviorVersion::latest())
        .region(Region::new("auto"))
        .credentials_provider(SharedCredentialsProvider::new(credentials))
        .endpoint_url(endpoint)
        .force_path_style(true)
        .request_checksum_calculation(RequestChecksumCalculation::WhenRequired)
        .retry_config(RetryConfig::standard().with_max_attempts(1))
        .timeout_config(
            TimeoutConfig::builder()
                .operation_timeout(Duration::from_secs(10))
                .operation_attempt_timeout(Duration::from_secs(10))
                .build(),
        )
        .build();
    Ok(S3 {
        client: Client::from_conf(conf),
        part_size: plan.multipart_part_size,
        archive_sha256: plan.archive_sha256.clone(),
    })
}
impl Remote for S3 {
    async fn missing(&mut self, key: Key) -> Result<()> {
        let name = match key {
            Key::Archive => ARCHIVE,
            Key::Sidecar => SIDECAR,
        };
        match self
            .client
            .head_object()
            .bucket(BUCKET)
            .key(name)
            .send()
            .await
        {
            Ok(_) => Err(Fault("object-present")),
            Err(e) if e.as_service_error().is_some_and(|x| x.is_not_found()) => Ok(()),
            Err(e)
                if e.as_service_error()
                    .is_some_and(|x| x.code() == Some("AccessDenied")) =>
            {
                Err(Fault("head-access-denied"))
            }
            Err(_) => Err(Fault("head-unconfirmed")),
        }
    }
    async fn create(&mut self) -> Result<String> {
        match self
            .client
            .create_multipart_upload()
            .bucket(BUCKET)
            .key(ARCHIVE)
            .content_type("application/octet-stream")
            .metadata("sha256", &self.archive_sha256)
            .metadata("horizon-format", "jet")
            .metadata("multipart-part-size", self.part_size.to_string())
            .send()
            .await
        {
            Ok(o) => o
                .upload_id()
                .map(str::to_owned)
                .ok_or(Fault("create-missing-id-unresolved")),
            Err(e)
                if e.as_service_error()
                    .is_some_and(|x| x.code() == Some("AccessDenied")) =>
            {
                Err(Fault("create-access-denied"))
            }
            Err(_) => Err(Fault("create-unconfirmed-do-not-retry")),
        }
    }
    async fn abort(&mut self, own_id: &str) -> Result<Aborted> {
        match self
            .client
            .abort_multipart_upload()
            .bucket(BUCKET)
            .key(ARCHIVE)
            .upload_id(own_id)
            .send()
            .await
        {
            Ok(_) => Ok(Aborted::Acknowledged),
            Err(e)
                if e.as_service_error()
                    .is_some_and(|x| x.code() == Some("NoSuchUpload")) =>
            {
                Ok(Aborted::AlreadyAbsent)
            }
            Err(e)
                if e.as_service_error()
                    .is_some_and(|x| x.code() == Some("AccessDenied")) =>
            {
                Err(Fault("abort-access-denied-own-id-retained"))
            }
            Err(_) => Err(Fault("abort-unconfirmed-own-id-retained")),
        }
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Intent {
    schema: String,
    plan_sha256: String,
    gate_sha256: String,
    identity: Identity,
    created_unix: u64,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct OwnId {
    schema: String,
    plan_sha256: String,
    intent_sha256: String,
    upload_id: String,
}
struct Ledger<'a> {
    dir: PathBuf,
    plan_sha: &'a str,
    gate_sha: &'a str,
    gate: &'a Gate,
    owner: &'a Identity,
    intent_sha: Option<String>,
    recovery: bool,
}
impl Journal for Ledger<'_> {
    fn intent(&mut self) -> Result<()> {
        require(!self.recovery, "recovery-cannot-create")?;
        dispatcher(self.gate)?;
        self.gate
            .validate("probe", self.plan_sha, &self.owner.boot_id, now()?)?;
        // Require the entire state directory empty, including interrupted journals.
        require(
            fs::read_dir(&self.dir)
                .map_err(|_| Fault("journal-state"))?
                .next()
                .is_none(),
            "prior-attempt-exists",
        )?;
        let value = Intent {
            schema: "foundation-e253-r2-create-intent-v1".into(),
            plan_sha256: self.plan_sha.into(),
            gate_sha256: self.gate_sha.into(),
            identity: self.owner.clone(),
            created_unix: now()?,
        };
        let sha = write_new(
            &self.dir,
            "intent.json",
            &serde_json::to_value(value).map_err(|_| Fault("journal-encode"))?,
        )?;
        self.intent_sha = Some(sha);
        Ok(())
    }
    fn own_id(&mut self, id: &str) -> Result<()> {
        let value = OwnId {
            schema: "foundation-e253-r2-own-upload-v1".into(),
            plan_sha256: self.plan_sha.into(),
            intent_sha256: self.intent_sha.clone().ok_or(Fault("intent-missing"))?,
            upload_id: id.into(),
        };
        write_new(
            &self.dir,
            "own-upload.json",
            &serde_json::to_value(value).map_err(|_| Fault("journal-encode"))?,
        )?;
        Ok(())
    }
    fn aborted(&mut self, id: &str, result: Aborted) -> Result<()> {
        let name = if self.recovery {
            "recovery-abort.json"
        } else {
            "abort.json"
        };
        write_new(
            &self.dir,
            name,
            &json!({"schema":"foundation-e253-r2-own-abort-v1",
            "plan_sha256":self.plan_sha,"gate_sha256":self.gate_sha,"intent_sha256":self.intent_sha,
            "identity":self.owner,"own_id_sha256":digest(id.as_bytes()),"aborted_unix":now()?,
            "outcome":if result == Aborted::Acknowledged { "acknowledged" } else { "already-absent" }}),
        )?;
        Ok(())
    }
    fn finished(&mut self, recovery: bool) -> Result<()> {
        let name = if recovery {
            "recovery-result.json"
        } else {
            "probe-result.json"
        };
        write_new(
            &self.dir,
            name,
            &json!({"schema":"foundation-e253-r2-write-preflight-result-v1",
            "plan_sha256":self.plan_sha,"gate_sha256":self.gate_sha,"intent_sha256":self.intent_sha,
            "identity":self.owner,"finished_unix":now()?,"recovery_only":recovery,
            "archive_missing":true,"sidecar_missing":true,"parts_sent":0,"complete_calls":0,
            "sidecar_writes":0,"other_uploads_touched":0,"publication_authorized":false,
            "pid1_drain_still_required":true}),
        )?;
        Ok(())
    }
}
fn recovery_id(dir: &Path, plan_sha: &str) -> Result<(String, String)> {
    let bytes = bounded_file(&dir.join("intent.json"), false)?;
    let intent: Intent = serde_json::from_slice(&bytes).map_err(|_| Fault("intent-json"))?;
    let sha = digest(&bytes);
    require(
        intent.schema == "foundation-e253-r2-create-intent-v1"
            && intent.plan_sha256 == plan_sha
            && hex(&intent.gate_sha256, 64)
            && intent.identity.unit == UNIT
            && hex(&intent.identity.invocation_id, 32)
            && hex(&intent.identity.boot_id, 32),
        "intent-identity",
    )?;
    let own: OwnId = serde_json::from_slice(&bounded_file(&dir.join("own-upload.json"), false)?)
        .map_err(|_| Fault("own-upload-json"))?;
    require(
        own.schema == "foundation-e253-r2-own-upload-v1"
            && own.plan_sha256 == plan_sha
            && own.intent_sha256 == sha
            && valid_upload_id(&own.upload_id),
        "own-upload-identity",
    )?;
    Ok((sha, own.upload_id))
}

fn run() -> Result<()> {
    let args: Vec<String> = env::args().collect();
    require(
        args.len() == 4
            && matches!(args[1].as_str(), "probe" | "abort-own")
            && hex(&args[2], 64)
            && hex(&args[3], 64),
        "usage-mode-plan-sha-gate-sha",
    )?;
    let mode = &args[1];
    let plan_sha = &args[2];
    let gate_sha = &args[3];
    let root = fs::symlink_metadata(ROOT).map_err(|_| Fault("kit-root"))?;
    require(
        root.is_dir() && root.uid() == 0 && root.mode() & 0o022 == 0,
        "kit-root",
    )?;
    let plan: Plan = sealed(&Path::new(ROOT).join("plan.json"), plan_sha)?;
    plan.validate()?;
    verify_image(&plan)?;
    let owner = identity(mode)?;
    let gate_name = if mode == "probe" {
        "gate.json"
    } else {
        "recovery-gate.json"
    };
    let gate: Gate = sealed(&Path::new(ROOT).join(gate_name), gate_sha)?;
    closed(&plan)?;
    dispatcher(&gate)?;
    gate.validate(mode, plan_sha, &owner.boot_id, now()?)?;
    // Root's fresh gate must bind the genuine fit/claim/qualification receipts.
    // This helper checks their sealed identities; it does not replace their native validators.
    for b in [
        &gate.epoch_claim,
        &gate.current_fit,
        &gate.prior_drains,
        &gate.source_qualification,
        &gate.helper_qualification,
    ] {
        let _: Value = sealed(Path::new(&b.path), &b.sha256)?;
    }
    require(gate.epoch_claim.path==HANDOFF && gate.epoch_claim.sha256==plan.handoff_sha256,
        "wrong-epoch-claim")?;
    let dir = state_dir()?;
    let recovery = mode == "abort-own";
    let recovered = if recovery {
        Some(recovery_id(&dir, plan_sha)?)
    } else {
        None
    };
    let mut ledger = Ledger {
        dir,
        plan_sha,
        gate_sha,
        gate: &gate,
        owner: &owner,
        intent_sha: recovered.as_ref().map(|r| r.0.clone()),
        recovery,
    };
    gate.validate(mode, plan_sha, &owner.boot_id, now()?)?;
    let rt = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|_| Fault("runtime"))?;
    rt.block_on(async {
        let mut remote = client(&plan)?;
        if let Some((_, own_id)) = recovered {
            engine::recover(&mut remote, &mut ledger, &own_id).await
        } else {
            engine::probe(&mut remote, &mut ledger).await
        }
    })
}
fn main() {
    // No SDK debug, remote text, URL, ID, environment or command output reaches a log.
    std::panic::set_hook(Box::new(|_| {
        eprintln!("epoch253-preflight: internal-error")
    }));
    match run() {
        Ok(()) => println!("epoch253-preflight: own-upload-closed; root-acceptance-required"),
        Err(Fault(code)) => {
            eprintln!("epoch253-preflight: {code}");
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod lock_tests {
    use super::*;
    #[test]
    fn holder_requires_the_exact_pid_and_lock() {
        let row="lock: 1: FLOCK ADVISORY WRITE 3333 08:01:123 0 EOF";
        assert!(lock_line(row,3333,"WRITE"));
        assert!(!lock_line(row,3334,"WRITE"));
        assert!(!lock_line(row,3333,"READ"));
        for (k,v) in [("ADVISORY","MANDATORY"),("FLOCK","POSIX"),("EOF","1024"),(" 0 "," 1 ")] {
            assert!(!lock_line(&row.replace(k,v),3333,"WRITE"));
        }
    }
}
