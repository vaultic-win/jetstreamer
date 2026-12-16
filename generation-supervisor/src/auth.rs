//! Login-owner side of the snapshot broker. Run on a blocking thread as the
//! actual downloader. Discovery does not select or change the active identity.
//! The controller serializes these probes per host/configuration and invokes
//! [refresh] before dispatch and at most 45 minutes apart while work is pending.
//! A billed read exercises gcloud's natural renewal. No token command, key file,
//! application-default credentials, browser prompt or persistent SDK log.
//!
//! Recover a login only in the operator's own terminal using [login_hint].
//! Follow a login with an exact generation probe. A listed account on its own
//! proves neither current credentials nor Requester Pays authorization.
use crate::replay::{Gcloud, ReplayPlan, Snapshot};
use anyhow::{Context, Result, bail, ensure};
use serde::Deserialize;
use std::{
    collections::BTreeMap,
    fs,
    io::{ErrorKind, Read},
    os::{
        fd::AsRawFd,
        unix::{fs::MetadataExt, process::CommandExt},
    },
    path::{Component, Path},
    process::{Command, Stdio},
    time::{Duration, Instant},
};

pub const RENEWAL_INTERVAL: Duration = Duration::from_secs(45 * 60);
pub(crate) const SIGN_IN_RETRY_SECS: i64 = 60;
const LIMIT: usize = 64 * 1024;

/// Match the sanitized SDK refusal or the saved account missing from auth list.
pub(crate) fn needs_sign_in(message: &str) -> bool {
    [
        "sign-in required",
        "not signed in",
        "login required",
        "credential",
    ]
    .iter()
    .any(|s| message.contains(s))
}

pub(crate) fn personal(account: &str) -> bool {
    let Some((user, domain)) = account.split_once('@') else {
        return false;
    };
    let d = domain.to_ascii_lowercase();
    !user.is_empty()
        && !user.starts_with('-')
        && user
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"+-_.%".contains(&b))
        && d.contains('.')
        && d.split('.').all(|part| {
            !part.is_empty()
                && !part.starts_with('-')
                && !part.ends_with('-')
                && part.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
        })
        && !d.ends_with(".gserviceaccount.com")
        && d != "gserviceaccount.com"
        && !d.ends_with(".googleapis.com")
}

pub(crate) fn sdk_env(config: &Path) -> Result<BTreeMap<String, String>> {
    Ok(BTreeMap::from([
        (
            "CLOUDSDK_CONFIG".into(),
            config
                .to_str()
                .context("non-UTF8 SDK configuration")?
                .into(),
        ),
        ("CLOUDSDK_CORE_DISABLE_PROMPTS".into(), "1".into()),
        ("CLOUDSDK_CORE_DISABLE_FILE_LOGGING".into(), "1".into()),
        ("CLOUDSDK_CORE_LOG_HTTP".into(), "false".into()),
        (
            "CLOUDSDK_COMPONENT_MANAGER_DISABLE_UPDATE_CHECK".into(),
            "1".into(),
        ),
        (
            "CLOUDSDK_CORE_DISABLE_USAGE_REPORTING".into(),
            "true".into(),
        ),
        (
            "PATH".into(),
            "/usr/bin:/bin:/home/linuxbrew/.linuxbrew/bin".into(),
        ),
    ]))
}

fn safe_paths(executable: &Path, config: &Path) -> Result<()> {
    let uid = unsafe { libc::geteuid() };
    for p in [executable, config] {
        ensure!(
            p.is_absolute()
                && p.components()
                    .all(|c| matches!(c, Component::RootDir | Component::Normal(_)))
                && p.to_str().is_some_and(|s| !s.chars().any(char::is_control)),
            "absolute SDK paths required"
        );
    }
    // Homebrew's gcloud entry point is a symlink. Validate its resolved file.
    let exe = fs::metadata(executable)?;
    ensure!(
        exe.is_file()
            && (exe.uid() == 0 || exe.uid() == uid)
            && exe.mode() & 0o7022 == 0
            && exe.mode() & 0o111 != 0,
        "unsafe gcloud executable"
    );
    let m = fs::symlink_metadata(config)
        .context("gcloud configuration unavailable for this login owner")?;
    ensure!(
        m.is_dir()
            && m.uid() == uid
            && m.mode() & 0o7777 == 0o700
            && config.canonicalize()? == config,
        "use the login owner's canonical private 0700 CLOUDSDK_CONFIG directory"
    );
    Ok(())
}

/// Return fixed classifications only. Never echo arbitrary SDK or HTTP errors.
pub fn classify(stderr: &[u8]) -> String {
    let text = String::from_utf8_lossy(&stderr[..stderr.len().min(LIMIT)]).to_ascii_lowercase();
    let has = |keys: &[&str]| {
        keys.iter().any(|k| {
            if k.bytes().all(|b| b.is_ascii_digit()) {
                text.split(|c: char| !c.is_ascii_alphanumeric())
                    .any(|word| word == *k)
            } else {
                text.contains(k)
            }
        })
    };
    (if has(&["serviceusage.services.use","userprojectaccessdenied","requester pays","billing project","billing account","user project","userprojectmissing","billingdisabled"]) {
        "GCS billing denied: ask the billing administrator to check serviceusage.services.use on the approved project"
    } else if has(&[
        "invalid_grant", "invalid_rapt", "invalid_token", "reauth", "auth login",
        "login required", "interaction_required", "no credential", "401",
        "unauthenticated", "credentials have been revoked", "token has been expired or revoked",
        "does not have any valid credentials",
    ]) {
        "GCS sign-in required: refresh the selected personal gcloud login in your own terminal"
    } else if has(&["storage.objects.list"]) {
        "GCS listing denied: the source owner must authorize storage.objects.list"
    } else if has(&["storage.objects.get","403","forbidden","permission denied","accessdenied","permission_denied"]) {
        "GCS read denied: the source owner must authorize storage.objects.get on the selected generation"
    } else if has(&["404","no urls matched","not found","no such object","generation mismatch","conditionnotmet","412"]) {
        "GCS source changed: reselect and verify the pinned generation"
    } else if has(&["429","timeout","timed out","unavailable","connection","internal error","500","502","503","504"]) {
        "GCS temporary transport failure: retry the same generation with bounded backoff"
    } else {
        "GCS command failed: check the selected SDK installation, login and source bindings"
    }).to_owned()
}

pub fn login_hint(executable: &Path, config: &Path, account: Option<&str>) -> Result<String> {
    fn quote(s: &str) -> Result<String> {
        ensure!(!s.chars().any(char::is_control), "invalid SDK path");
        Ok(format!("'{}'", s.replace('\'', "'\"'\"'")))
    }
    ensure!(
        executable.is_absolute() && config.is_absolute() && account.is_none_or(personal),
        "invalid SDK binding"
    );
    let suffix = account.map(|a| format!(" {a}")).unwrap_or_default();
    Ok(format!(
        "CLOUDSDK_CONFIG={} {} auth login{suffix} --no-launch-browser",
        quote(config.to_str().context("SDK path")?)?,
        quote(executable.to_str().context("SDK path")?)?
    ))
}

// Poll only the short-lived SDK child, draining both pipes without blocking.
// An SDK wrapper that holds the pipes open after exit cannot stall the broker.
fn drain(stream: &mut (impl Read + AsRawFd), output: &mut Vec<u8>) -> Result<bool> {
    let mut buf = [0; 4096];
    loop {
        match stream.read(&mut buf) {
            Ok(0) => return Ok(true),
            Ok(n) => {
                ensure!(output.len() + n <= LIMIT, "gcloud reply exceeded limit");
                output.extend_from_slice(&buf[..n]);
            }
            Err(e) if e.kind() == ErrorKind::WouldBlock => return Ok(false),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(e) => return Err(e.into()),
        }
    }
}

// Only sanitized SDK diagnostics may cross the recovery queue boundary.
#[derive(Debug)]
struct SdkDiagnostic(String);
impl std::fmt::Display for SdkDiagnostic {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}
fn recovery_error(error: anyhow::Error) -> anyhow::Error {
    match error.downcast::<SdkDiagnostic>() {
        Ok(failure) => anyhow::Error::msg(failure),
        Err(_) => anyhow::anyhow!("GCS personal SDK or private configuration unavailable"),
    }
}

fn run(executable: &Path, config: &Path, args: &[String]) -> Result<Vec<u8>> {
    safe_paths(executable, config)?;
    let mut child = Command::new(executable)
        .args(args)
        .env_clear()
        .envs(sdk_env(config)?)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .process_group(0)
        .spawn()
        .context("start selected gcloud")?;
    let mut out = child.stdout.take().context("missing stdout")?;
    let mut err = child.stderr.take().context("missing stderr")?;
    let mut stdout = Vec::new();
    let mut stderr = Vec::new();
    let result = (|| {
        for fd in [out.as_raw_fd(), err.as_raw_fd()] {
            // The parent owns both open, read-only pipe ends.
            ensure!(
                unsafe { libc::fcntl(fd, libc::F_SETFL, libc::O_NONBLOCK) } == 0,
                "configure SDK streams"
            );
        }
        let deadline = Instant::now() + Duration::from_secs(45);
        loop {
            if Instant::now() >= deadline {
                return Err(anyhow::Error::msg(SdkDiagnostic(classify(b"timed out"))));
            }
            let out_done = drain(&mut out, &mut stdout)?;
            let err_done = drain(&mut err, &mut stderr)?;
            if out_done
                && err_done
                && let Some(status) = child.try_wait()?
            {
                if !status.success() {
                    return Err(anyhow::Error::msg(SdkDiagnostic(classify(&stderr))));
                }
                return Ok(stdout);
            }
            std::thread::sleep(Duration::from_millis(25));
        }
    })();
    if result.is_err() && child.try_wait()?.is_none() {
        // This process is still our unreaped group leader. No other operation
        // shares its process group, including existing downloaders.
        unsafe {
            libc::kill(-(child.id() as i32), libc::SIGKILL);
        }
        let _ = child.kill();
        child.wait()?;
    }
    result
}

#[derive(Deserialize)]
struct Login {
    account: String,
    status: String,
}
fn accounts(raw: &[u8]) -> Result<Vec<String>> {
    let mut rows: Vec<Login> =
        serde_json::from_slice(raw).map_err(|_| anyhow::anyhow!("invalid gcloud account list"))?;
    rows.retain(|x| personal(&x.account));
    rows.sort_by_key(|x| x.status != "ACTIVE");
    Ok(rows.into_iter().map(|x| x.account).collect())
}

fn check_properties(raw: &[u8]) -> Result<()> {
    let props: serde_json::Value = serde_json::from_slice(raw)
        .map_err(|_| anyhow::anyhow!("invalid gcloud configuration reply"))?;
    ensure!(props.is_object(), "missing gcloud configuration");
    for section in ["auth", "api_endpoint_overrides"] {
        ensure!(
            props
                .get(section)
                .is_none_or(|s| s.is_null() || s.is_object()),
            "invalid projected gcloud configuration"
        );
    }
    for key in [
        "impersonate_service_account",
        "access_token_file",
        "credential_file_override",
        "login_config_file",
        "disable_credentials",
    ] {
        for prop in [
            &props["auth"][key],
            &props[format!("auth.{key}")],
            &props[format!("auth/{key}")],
            &props[key],
        ] {
            ensure!(
                prop.is_null()
                    || prop == ""
                    || (key == "disable_credentials"
                        && (prop == false || prop == "False" || prop == "false")),
                "unsupported identity override in gcloud configuration"
            );
        }
    }
    for endpoint in [
        &props["api_endpoint_overrides"]["storage"],
        &props["api_endpoint_overrides.storage"],
        &props["api_endpoint_overrides/storage"],
        &props["storage"],
    ] {
        ensure!(
            endpoint.is_null() || endpoint == "",
            "custom GCS endpoint is not supported"
        );
    }
    Ok(())
}

// With no overrides gcloud emits null for an overrides-only projection.
// Keep a populated field in the reply. Account selection still uses auth list.
const CONFIG_PROJECTION: &str = concat!(
    "--format=json(core.account,auth.impersonate_service_account,auth.access_token_file,",
    "auth.credential_file_override,auth.login_config_file,auth.disable_credentials,",
    "api_endpoint_overrides.storage)"
);

/// Active personal login first. Multiple accounts require explicit selection.
pub fn discover(executable: &Path, config: &Path) -> Result<Vec<String>> {
    check_properties(&run(
        executable,
        config,
        &[
            "--quiet".into(),
            "config".into(),
            "list".into(),
            CONFIG_PROJECTION.into(),
        ],
    )?)?;
    accounts(&run(
        executable,
        config,
        &[
            "--quiet".into(),
            "auth".into(),
            "list".into(),
            "--format=json(account,status)".into(),
        ],
    )?)
}

pub fn ensure_login(gcloud: &Gcloud) -> Result<()> {
    ensure!(
        personal(&gcloud.account),
        "personal gcloud account required"
    );
    let known = discover(&gcloud.executable, &gcloud.config)?;
    if !known.contains(&gcloud.account) {
        bail!(
            "selected user is not signed in. In your own terminal run {}",
            login_hint(&gcloud.executable, &gcloud.config, Some(&gcloud.account))?
        );
    }
    Ok(())
}

/// A metadata probe permits normal SDK refresh without requesting, reading or
/// recording credentials. Never change the account/project for a failed request.
pub fn refresh(gcloud: &Gcloud, plan: &ReplayPlan) -> Result<()> {
    ensure_login(gcloud)?;
    let job = plan.preflight(gcloud)?;
    plan.accept_preflight(&run(&job.program, &gcloud.config, &job.args)?)
}

pub(crate) const RECOVERY_PINS: &str =
    "scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_native_source/pins.json";
const PINS_SHA: &str = "f5a27422c3105a9b0524fa70c57a3343f76be436535e177ab76d5c007554ad3a";
const SLOTS: [u64; 3] = [114128536, 114156709, 114163221];

pub(crate) fn billing_arg(project: &str) -> Result<String> {
    ensure!(
        !project.is_empty()
            && !project.starts_with('-')
            && project
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b == b'-'),
        "invalid Requester Pays project"
    );
    Ok(format!("--billing-project={project}"))
}

#[derive(Deserialize)]
struct Pin {
    bucket: String,
    name: String,
    generation: String,
    size: u64,
    crc32c: String,
    md5: String,
    etag: String,
    url: String,
}
fn targets(pins: &str) -> Result<Vec<(u64, Snapshot, String)>> {
    ensure!(
        crate::state::sha(pins) == PINS_SHA,
        "epoch 264 pin set changed"
    );
    #[derive(Deserialize)]
    struct Document {
        gcs: BTreeMap<u64, Pin>,
    }
    let mut doc: Document = serde_json::from_str(pins)?;
    ensure!(doc.gcs.len() == SLOTS.len(), "pin count");
    SLOTS
        .into_iter()
        .map(|slot| {
            let pin = doc.gcs.remove(&slot).context("missing generation")?;
            let target = Snapshot {
                bucket: pin.bucket,
                name: pin.name,
                generation: pin.generation,
                size: pin.size,
                crc32c: pin.crc32c,
                md5_hash: Some(pin.md5),
            };
            ensure!(
                target.uri() == pin.url && target.name.contains(&format!("/snapshot-{slot}-")),
                "pinned snapshot slot"
            );
            Ok((slot, target, pin.etag))
        })
        .collect()
}

fn recover(
    project: Option<&str>,
    pins: &str,
    discover_login: impl FnOnce() -> Result<Vec<String>>,
    mut describe: impl FnMut(&[String]) -> Result<Vec<u8>>,
) -> Result<serde_json::Value> {
    let billing = project.map(billing_arg).transpose()?;
    let snapshots = targets(pins)?;
    let accounts = discover_login().map_err(recovery_error)?;
    let account = match accounts.as_slice() {
        [account] if personal(account) => account,
        [] => bail!("{}", classify(b"login required")),
        _ => bail!("GCS recovery requires one unambiguous personal login"),
    };
    #[derive(Deserialize)]
    struct Etag {
        etag: String,
    }
    let mut objects = BTreeMap::new();
    for (slot, target, etag) in snapshots {
        let mut args = vec![
            "storage".into(),
            "objects".into(),
            "describe".into(),
            target.uri(),
            "--format=json".into(),
            "--quiet".into(),
            format!("--account={account}"),
        ];
        args.extend(billing.iter().cloned());
        let raw = describe(&args).map_err(recovery_error)?;
        ensure!(
            target.accept_metadata(&raw).is_ok()
                && serde_json::from_slice::<Etag>(&raw).is_ok_and(|e| e.etag == etag),
            "GCS metadata differs at slot {slot}"
        );
        objects.insert(
            slot,
            serde_json::json!({
                "generation":target.generation, "size":target.size, "crc32c":target.crc32c,
                "md5":target.md5_hash, "etag":etag, "metadata_sha256":crate::state::sha(raw),
            }),
        );
    }
    Ok(serde_json::json!({
        "epoch":264, "objects":objects, "pins_sha256":PINS_SHA, "explicit_billing":project.is_some(),
        "metadata_only":true, "payload_bytes_read":0, "authenticated":true, "source_qualified":false,
    }))
}

/// All three generation checks use one personal login and the same billing
/// policy. Never switch accounts or charge another project after a refusal.
pub fn recovery_probe(project: Option<&str>, pins: &str) -> Result<serde_json::Value> {
    let executable = Path::new("/home/linuxbrew/.linuxbrew/bin/gcloud");
    let home = std::env::var_os("HOME").context("GCS login owner home unavailable")?;
    let config = Path::new(&home).join(".config/gcloud");
    recover(
        project,
        pins,
        || discover(executable, &config),
        |args| run(executable, &config, args),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn login() -> Result<Vec<String>> {
        Ok(vec!["private@example.org".into()])
    }

    const PINS: &str = include_str!(
        "../../scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_native_source/pins.json"
    );
    fn sample(url: &str) -> serde_json::Value {
        let (_, t, etag) = targets(PINS)
            .unwrap()
            .into_iter()
            .find(|(_, s, _)| s.uri() == url)
            .unwrap();
        serde_json::json!({
            "bucket":t.bucket,"name":t.name,"generation":t.generation,"size":t.size,
            "crc32c_hash":t.crc32c,"md5_hash":t.md5_hash,"etag":etag,"storage_url":url,
            "metadata":{"owner":"private@example.org","unrelated":"secret-value"}
        })
    }

    #[test]
    fn recovery_checks_all_three_generations_under_one_billing_policy() {
        for project in [None, Some("project-123")] {
            let mut calls = 0;
            let targets = targets(PINS).unwrap();
            let receipt = recover(project, PINS, login, |args| {
                let mut expected = vec![
                    "storage",
                    "objects",
                    "describe",
                    &args[3],
                    "--format=json",
                    "--quiet",
                    "--account=private@example.org",
                ];
                if project.is_some() {
                    expected.push("--billing-project=project-123");
                }
                assert_eq!(args, expected);
                assert_eq!(args[3], targets[calls].1.uri());
                calls += 1;
                Ok(serde_json::to_vec(&sample(&args[3]))?)
            })
            .unwrap();
            assert_eq!(calls, 3);
            for (slot, t, _) in targets {
                let p = &receipt["objects"][slot.to_string()];
                assert_eq!(
                    p["metadata_sha256"],
                    crate::state::sha(serde_json::to_vec(&sample(&t.uri())).unwrap())
                );
                assert_eq!(p["generation"], t.generation);
                assert_eq!(p["size"], t.size);
            }
            assert_eq!(receipt["source_qualified"], false);
            assert_eq!(receipt["payload_bytes_read"], 0);
            for private in [
                "private@",
                "gs://",
                "snapshot-",
                "secret-value",
                "project-123",
            ] {
                assert!(!receipt.to_string().contains(private));
            }
        }
    }

    #[test]
    fn recovery_refuses_missing_conflicting_or_duplicate_metadata() {
        assert!(recover(None, "{}", || unreachable!(), |_| unreachable!()).is_err());
        for field in [
            "name",
            "bucket",
            "storage_url",
            "size",
            "generation",
            "etag",
            "crc32c_hash",
            "md5_hash",
            "crc32c",
            "md5Hash",
            "id",
        ] {
            for wrong in 1..=3 {
                let mut count = 0;
                let e = recover(None, PINS, login, |args| {
                    count += 1;
                    let mut raw = sample(&args[3]);
                    if count == wrong {
                        raw[field] = "secret-value".into();
                    }
                    Ok(serde_json::to_vec(&raw)?)
                })
                .unwrap_err();
                assert_eq!(count, wrong);
                assert!(!format!("{e:#}").contains("secret-value"));
            }
        }
        let mut value = sample(&targets(PINS).unwrap()[0].1.uri());
        let duplicate = value.to_string().replacen('{', "{\"etag\":\"bad\",", 1);
        value.as_object_mut().unwrap().remove("etag");
        for raw in [
            duplicate.into_bytes(),
            vec![b' '; LIMIT + 1],
            b"secret-value".to_vec(),
            serde_json::to_vec(&value).unwrap(),
        ] {
            assert!(recover(None, PINS, login, |_| Ok(raw.clone())).is_err());
        }
    }

    #[test]
    fn recovery_never_switches_login_or_leaks_an_sdk_error() {
        for bad in ["", "--project", "a b", "a\n--flag"] {
            assert!(recover(Some(bad), PINS, || unreachable!(), |_| unreachable!()).is_err());
        }
        for accounts in [
            vec![],
            vec!["private@example.org".into(), "other@example.org".into()],
            vec!["private@sample.iam.gserviceaccount.com".into()],
        ] {
            let e = recover(None, PINS, || Ok(accounts), |_| unreachable!()).unwrap_err();
            assert!(!format!("{e:#}").contains('@'));
        }
        for (stderr, expected) in [
            ("403 reauth related error (invalid_rapt)", "sign-in"),
            ("invalid_token", "sign-in"),
            (
                "The current account does not have any valid credentials",
                "sign-in",
            ),
            ("403 serviceusage.services.use", "billing"),
            ("userProjectMissing", "billing"),
            ("403 storage.objects.get", "read denied"),
            ("429", "temporary"),
        ] {
            let raw = format!("{stderr} /home/private private@example.org secret-value");
            let mut count = 0;
            let e = recover(Some("approved"), PINS, login, |_| {
                count += 1;
                Err(anyhow::Error::msg(SdkDiagnostic(classify(raw.as_bytes()))))
            })
            .unwrap_err();
            assert_eq!(count, 1);
            assert!(e.to_string().contains(expected));
            assert!(!format!("{e:#}").contains("private"));
            assert!(!format!("{e:#}").contains("secret-value"));
        }
        let e = recover(None, PINS, || bail!("secret-value"), |_| unreachable!()).unwrap_err();
        assert!(!format!("{e:#}").contains("secret-value"));
    }
    #[test]
    fn discover_only_named_personal_users() {
        assert!(accounts(b"[]").unwrap().is_empty());
        assert_eq!(accounts(br#"[{"account":"one@sample.com","status":""},{"account":"worker@project.iam.gserviceaccount.com","status":""},{"account":"two@sample.com","status":"ACTIVE"}]"#).unwrap(),vec!["two@sample.com","one@sample.com"]);
        for bad in [
            "",
            "a@",
            "-q@sample.com",
            "x@x.iam.GSERVICEACCOUNT.COM",
            "x@x.com\n",
            "a@b@c.com",
            "service-account",
            "principal://iam.googleapis.com/123",
        ] {
            assert!(!personal(bad));
        }
    }

    #[test]
    fn discovery_projects_a_clean_login_without_accepting_null_or_overrides() {
        assert_eq!(
            CONFIG_PROJECTION,
            "--format=json(core.account,auth.impersonate_service_account,auth.access_token_file,auth.credential_file_override,auth.login_config_file,auth.disable_credentials,api_endpoint_overrides.storage)"
        );
        check_properties(br#"{"core":{"account":"user@example.org"}}"#).unwrap();
        assert!(check_properties(b"null").is_err());
        assert!(
            check_properties(
                br#"{"core":{"account":"user@example.org"},"auth":{"disable_credentials":true}}"#
            )
            .is_err()
        );
    }

    #[test]
    fn projected_properties_block_identity_and_endpoint_overrides() {
        check_properties(br#"{"auth":{"disable_credentials":"False"}}"#).unwrap();
        for key in [
            "impersonate_service_account",
            "access_token_file",
            "credential_file_override",
            "disable_credentials",
            "login_config_file",
        ] {
            let raw = serde_json::to_vec(&serde_json::json!({"auth":{key:"foreign"}})).unwrap();
            assert!(check_properties(&raw).is_err());
        }
        assert!(
            check_properties(br#"{"api_endpoint_overrides":{"storage":"unexpected"}}"#).is_err()
        );
        assert!(check_properties(br#"{"auth":"malformed"}"#).is_err());
        assert!(check_properties(br#"{"auth.access_token_file":"credential"}"#).is_err());
        assert!(check_properties(br#"{"credential_file_override":"credential"}"#).is_err());
        assert!(check_properties(br#"{"api_endpoint_overrides/storage":"untrusted"}"#).is_err());
    }

    #[test]
    fn config_permissions_and_symlinks_fail_closed() {
        use std::os::unix::fs::{PermissionsExt, symlink};
        let temp = tempfile::tempdir().unwrap();
        let config = temp.path().join("sdk");
        fs::create_dir(&config).unwrap();
        let exe = temp.path().join("gcloud");
        fs::write(&exe, []).unwrap();
        fs::set_permissions(&exe, fs::Permissions::from_mode(0o500)).unwrap();
        for (mode, allowed) in [(0o755, false), (0o700, true)] {
            fs::set_permissions(&config, fs::Permissions::from_mode(mode)).unwrap();
            assert_eq!(safe_paths(&exe, &config).is_ok(), allowed);
        }
        let link = temp.path().join("credentials");
        symlink(&config, &link).unwrap();
        assert!(safe_paths(&exe, &link).is_err());
        assert!(safe_paths(&exe, Path::new("relative")).is_err());
        fs::set_permissions(&exe, fs::Permissions::from_mode(0o775)).unwrap();
        assert!(safe_paths(&exe, &config).is_err());
    }

    #[test]
    fn login_is_instructions_only_and_sdk_errors_are_redacted() {
        let hint = login_hint(
            Path::new("/local/gcloud"),
            Path::new("/owner's config"),
            Some("a@b.org"),
        )
        .unwrap();
        assert!(hint.ends_with("auth login a@b.org --no-launch-browser"));
        assert!(hint.contains("'\"'\"'"));
        for (message, what) in [
            ("403 serviceusage.services.use", "billing"),
            ("invalid_grant", "sign-in"),
            ("403", "storage.objects.get"),
            ("storage.objects.list", "listing"),
            ("404", "generation"),
            ("429", "temporary"),
            ("generation 1004034015001 returned HTTP 429", "temporary"),
            ("not found gs://bucket/path#1472401123", "generation"),
            ("unknown", "failed"),
        ] {
            let reply = classify(format!("{message} secret-value").as_bytes());
            assert!(reply.contains(what));
            assert!(!reply.contains("secret-value"));
        }
    }
}
