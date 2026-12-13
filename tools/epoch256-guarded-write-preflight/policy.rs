//! Pure constraints for the separately qualified, E256-only permission probe.
use serde::{Deserialize, Serialize};
use std::time::{SystemTime, UNIX_EPOCH};
use url::Url;

pub const ROOT: &str = "/var/lib/jetstreamer/horizon256-r2-write-preflight-dec13-v1";
pub const UNIT: &str = "horizon-qualify-256-r2-write-preflight-dec13-v1.service";
pub const RECOVERY_UNIT: &str = "horizon-qualify-256-r2-abort-own-dec13-v1.service";
pub const BUCKET: &str = "solana-archive-with-accounts-data";
pub const ARCHIVE: &str = "epoch-256.jet";
pub const SIDECAR: &str = "epoch-256.jet.sha256";
pub const CYCLE_LOCK: &str =
    "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
pub const DESTINATION: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output";
pub const HANDOFF: &str =
    "/var/lib/jetstreamer/horizon256-local-delivery-handoff-v1/completion.json";
pub const HANDOFF_SHA: &str = "ad61591d1780379956da3e696801c7ecb2dbeec8e49f016f3d29c1d6cc73bf9b";
pub const CONTENT_SHA: &str = "95509fa5498da974037da7bb6122f17b2bcb10d6664b2880d303ca31c8488745";
pub const SIDECAR_SHA: &str = "305203ea04c20d0f00d40db3d455308e97cbe60d76d7ca79c29f0be263f293f6";
pub const CONTENT_BYTES: u64 = 178_812_904_553;
pub const FIRST_FAILURE: (&str, &str) = (
    "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-git-failure-65956c0b-v1003-dec12-v1/failed-drain.json",
    "5614e0c5e276daec210336cb9d0aa4c4f4511cba55822561900ad8dfa7b902b8",
);
pub const SECOND_FAILURE: (&str, &str) = (
    "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-r2-failure-aa101df9-v1014-dec12-v1/failure.json",
    "536e9b6ead40e89c58bd985a2c4b9df94455b751d0caf3f6e7f8c1e533b5f969",
);
pub const PREPARATION_SHA: &str =
    "e77db51ce60b122fb62e1c7741ecd2cb01157b25efc29742dd94d25feb5358ac";
pub const REGISTRATION_SHA: &str =
    "d985e9a9d561615a31c4445e8c25cbb391cf73e10e84bb7c9e300f750c539cc4";
pub const ACTOR: &str = "/var/lib/jetstreamer/horizon256-delivery-recovery-dec13-v1-native/output/horizon-native262-foundation-roster";
pub const UPLOADER_SHA: &str = "b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254";
pub const READER_PLAN_SHA: &str =
    "584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Fault(pub &'static str);
pub type Result<T> = std::result::Result<T, Fault>;
pub fn require(condition: bool, code: &'static str) -> Result<()> {
    if condition { Ok(()) } else { Err(Fault(code)) }
}
pub fn hex(s: &str, length: usize) -> bool {
    s.len() == length
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && s.bytes().any(|b| b != b'0')
}
pub fn now() -> Result<u64> {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|x| x.as_secs())
        .map_err(|_| Fault("clock"))
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Bound {
    pub path: String,
    pub sha256: String,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Plan {
    pub schema: String,
    pub preparation_sha256: String,
    pub registration_sha256: String,
    pub bucket: String,
    pub archive_key: String,
    pub sidecar_key: String,
    pub archive_sha256: String,
    pub archive_bytes: u64,
    pub handoff_sha256: String,
    pub uploader_sha256: String,
    pub reader_plan_sha256: String,
    pub helper_sha256: String,
    pub source_commit: String,
    pub metadata_format: String,
    pub multipart_part_size: u64,
}
pub fn canonical_endpoint(raw: &str) -> Result<String> {
    let url = Url::parse(raw).map_err(|_| Fault("endpoint-invalid"))?;
    let host = url.host_str().ok_or(Fault("endpoint-invalid"))?;
    let account = host
        .strip_suffix(".r2.cloudflarestorage.com")
        .ok_or(Fault("endpoint-host"))?;
    require(
        account.len() == 32 && account.bytes().all(|b| b.is_ascii_hexdigit()),
        "endpoint-account",
    )?;
    require(
        url.scheme() == "https"
            && url.username().is_empty()
            && url.password().is_none()
            && url.port().is_none()
            && url.query().is_none()
            && url.fragment().is_none(),
        "endpoint-components",
    )?;
    require(
        matches!(url.path(), "" | "/") || url.path() == format!("/{BUCKET}"),
        "endpoint-bucket",
    )?;
    // Reject alternate raw spellings and an explicit default port hidden by URL normalization.
    let base = format!("https://{host}");
    require(
        raw == base || raw == format!("{base}/") || raw == format!("{base}/{BUCKET}"),
        "endpoint-spelling",
    )?;
    Ok(format!("{base}/{BUCKET}"))
}
impl Plan {
    pub fn validate(&self) -> Result<()> {
        require(
            self.schema == "foundation-e256-r2-write-preflight-plan-v1",
            "plan-schema",
        )?;
        require(
            self.bucket == BUCKET && self.archive_key == ARCHIVE && self.sidecar_key == SIDECAR,
            "plan-target",
        )?;
        require(
            self.archive_sha256 == CONTENT_SHA
                && self.archive_bytes == CONTENT_BYTES
                && self.handoff_sha256 == HANDOFF_SHA
                && self.preparation_sha256 == PREPARATION_SHA
                && self.registration_sha256 == REGISTRATION_SHA
                && self.uploader_sha256 == UPLOADER_SHA
                && self.reader_plan_sha256 == READER_PLAN_SHA,
            "plan-history",
        )?;
        require(
            hex(&self.helper_sha256, 64) && hex(&self.source_commit, 40),
            "plan-source",
        )?;
        require(
            self.metadata_format == "jet" && self.multipart_part_size == 64 * 1024 * 1024,
            "plan-upload-metadata",
        )
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Gate {
    pub schema: String,
    pub operation: String,
    pub plan_sha256: String,
    pub boot_id: String,
    pub issued_unix: u64,
    pub expires_unix: u64,
    pub dispatcher_pid: u32,
    pub dispatcher_start_ticks: u64,
    pub cadence_fd: i32,
    pub destination_fd: i32,
    pub epoch_claim: Bound,
    pub current_fit: Bound,
    pub prior_drains: Bound,
    pub source_qualification: Bound,
    pub helper_qualification: Bound,
}
impl Gate {
    pub fn validate(&self, mode: &str, plan_sha: &str, boot: &str, time: u64) -> Result<()> {
        require(
            self.schema == "foundation-e256-r2-write-preflight-gate-v1"
                && self.operation == mode
                && matches!(mode, "probe" | "abort-own")
                && self.plan_sha256 == plan_sha
                && hex(plan_sha, 64)
                && self.boot_id == boot
                && self.dispatcher_pid > 1
                && self.dispatcher_start_ticks > 0
                && self.cadence_fd >= 3
                && self.destination_fd >= 3
                && self.destination_fd != self.cadence_fd,
            "gate-identity",
        )?;
        require(
            self.issued_unix <= time
                && time <= self.expires_unix
                && self.expires_unix >= self.issued_unix
                && self.expires_unix - self.issued_unix <= 30,
            "gate-expired",
        )?;
        for b in [
            &self.epoch_claim,
            &self.current_fit,
            &self.prior_drains,
            &self.source_qualification,
            &self.helper_qualification,
        ] {
            require(
                b.path.starts_with('/')
                    && !b.path.contains(char::is_whitespace)
                    && !b.path.split('/').any(|s| s == "." || s == "..")
                    && hex(&b.sha256, 64),
                "gate-binding",
            )?;
        }
        Ok(())
    }
}

pub fn valid_upload_id(id: &str) -> bool {
    // Preserve the server value exactly; never interpret it as a path or argument.
    !id.is_empty() && id.len() <= 8192 && !id.chars().any(char::is_control)
}

#[cfg(test)]
mod tests {
    use super::*;
    const HOST: &str = "https://0123456789abcdef0123456789abcdef.r2.cloudflarestorage.com";
    #[test]
    fn endpoint_allows_only_exact_account_and_canonical_bucket() {
        let canonical = format!("{HOST}/{BUCKET}");
        for value in [HOST.to_owned(), format!("{HOST}/"), canonical.clone()] {
            assert_eq!(canonical_endpoint(&value).unwrap(), canonical);
        }
        for value in [
            format!("{HOST}:443/{BUCKET}"),
            format!("{HOST}:444/{BUCKET}"),
            format!("{HOST}/{BUCKET}/"),
            format!("{HOST}/{BUCKET}/{BUCKET}"),
            format!("{HOST}/{BUCKET}?x=1"),
            format!("{HOST}/{BUCKET}#fragment"),
            format!("{HOST}/other"),
            HOST.replace("https://", "http://"),
            HOST.replace("https://", "https://user:password@"),
            HOST.replace("0123456789abcdef0123456789abcdef", "arbitrary"),
        ] {
            assert!(canonical_endpoint(&value).is_err());
        }
    }
    #[test]
    fn opaque_id_is_only_a_bounded_noncontrol_server_value() {
        assert!(valid_upload_id("server-returned/id+value="));
        for id in ["".to_owned(), "x\ny".to_owned(), "x".repeat(8193)] {
            assert!(!valid_upload_id(&id));
        }
    }
    #[test]
    fn unknown_plan_fields_are_rejected() {
        let mut value = serde_json::to_value(sample_plan()).unwrap();
        value["arbitrary_key"] = serde_json::json!("epoch-257.jet");
        assert!(serde_json::from_value::<Plan>(value).is_err());
    }

    fn sample_plan() -> Plan {
        Plan {
            schema: "foundation-e256-r2-write-preflight-plan-v1".into(),
            preparation_sha256: PREPARATION_SHA.into(),
            registration_sha256: REGISTRATION_SHA.into(),
            bucket: BUCKET.into(),
            archive_key: ARCHIVE.into(),
            sidecar_key: SIDECAR.into(),
            archive_sha256: CONTENT_SHA.into(),
            archive_bytes: CONTENT_BYTES,
            handoff_sha256: HANDOFF_SHA.into(),
            uploader_sha256: UPLOADER_SHA.into(),
            reader_plan_sha256: READER_PLAN_SHA.into(),
            helper_sha256: "1".repeat(64),
            source_commit: "2".repeat(40),
            metadata_format: "jet".into(),
            multipart_part_size: 64 * 1024 * 1024,
        }
    }
    #[test]
    fn exact_history_target_and_ordinary_metadata_are_mandatory() {
        let p = sample_plan();
        p.validate().unwrap();
        let original = serde_json::to_value(p).unwrap();
        for (key, value) in [
            ("bucket", serde_json::json!("other")),
            ("archive_key", serde_json::json!("epoch-257.jet")),
            (
                "sidecar_key",
                serde_json::json!("prefix/epoch-256.jet.sha256"),
            ),
            ("archive_bytes", serde_json::json!(0)),
            ("archive_bytes", serde_json::json!(CONTENT_BYTES - 1)),
            ("archive_sha256", serde_json::json!("a".repeat(64))),
            ("handoff_sha256", serde_json::json!("b".repeat(64))),
            ("registration_sha256", serde_json::json!("3".repeat(64))),
            ("preparation_sha256", serde_json::json!("3".repeat(64))),
            ("reader_plan_sha256", serde_json::json!("3".repeat(64))),
            ("uploader_sha256", serde_json::json!("3".repeat(64))),
            ("metadata_format", serde_json::json!("other")),
            ("multipart_part_size", serde_json::json!(8 * 1024 * 1024)),
        ] {
            let mut changed = original.clone();
            changed[key] = value;
            assert!(
                serde_json::from_value::<Plan>(changed)
                    .unwrap()
                    .validate()
                    .is_err()
            );
        }
    }
    #[test]
    fn fresh_gate_rejects_future_expired_foreign_and_overlong_validity() {
        let b = Bound {
            path: "/sealed/evidence.json".into(),
            sha256: "4".repeat(64),
        };
        let gate = Gate {
            schema: "foundation-e256-r2-write-preflight-gate-v1".into(),
            operation: "probe".into(),
            plan_sha256: "1".repeat(64),
            boot_id: "2".repeat(32),
            issued_unix: 100,
            expires_unix: 130,
            dispatcher_pid: 77,
            dispatcher_start_ticks: 1234,
            cadence_fd: 5,
            destination_fd: 8,
            epoch_claim: b.clone(),
            current_fit: b.clone(),
            prior_drains: b.clone(),
            source_qualification: b.clone(),
            helper_qualification: b,
        };
        gate.validate("probe", &"1".repeat(64), &"2".repeat(32), 120)
            .unwrap();
        for time in [99, 131] {
            assert!(
                gate.validate("probe", &"1".repeat(64), &"2".repeat(32), time)
                    .is_err()
            );
        }
        assert!(
            gate.validate("abort-own", &"1".repeat(64), &"2".repeat(32), 120)
                .is_err()
        );
        assert!(
            gate.validate("probe", &"3".repeat(64), &"2".repeat(32), 120)
                .is_err()
        );
        assert!(
            gate.validate("probe", &"1".repeat(64), &"3".repeat(32), 120)
                .is_err()
        );
        let mut changed = gate;
        changed.expires_unix = 131;
        assert!(
            changed
                .validate("probe", &"1".repeat(64), &"2".repeat(32), 120)
                .is_err()
        );
    }
}
