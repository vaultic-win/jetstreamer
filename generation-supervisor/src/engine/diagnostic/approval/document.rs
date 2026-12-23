//! An operator supplies both pins. The caller authenticates the review and
//! consumes the generation and ticket in the same transaction as the handback.
use super::*;

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Document {
    schema: String,
    pub(super) campaign: Uuid,
    pub(super) boot: String,
    pub(super) generation: i64,
    pub(super) epoch: u64,
    pub(super) ticket: String,
    pub(super) original: r2::Bound,
    pub(super) replacement: r2::Bound,
    pub(super) qualification: r2::Bound,
    observation: Observation,
    one_time_handback: bool,
    issued_at: i64,
    pub(super) valid_until: i64,
}

// Decode the observation directly so duplicate keys fail even inside the
// embedded inspect-restore answer. Keep its exact wire shape on comparison.
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    schema: String,
    campaign: String,
    epoch: u64,
    attempt: u64,
    ticket: String,
    config_sha256: String,
    failure: String,
    original: String,
    original_drain: String,
    original_signal: i32,
    operation: String,
    order_sha256: String,
    guardian_sha256: String,
    node_sha256: String,
    snapshot_sha256: String,
    result_sha256: String,
    diagnostic_drain: String,
    observed_at: i64,
    snapshot_slot: u64,
    applied_slot: u64,
    production: bool,
    retry_authorized: bool,
    replacement: Replacement,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Replacement {
    attempt: u64,
    source_revision: String,
    node_sha256: String,
    handoff: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Qualification {
    schema: String,
    source_revision: String,
    node_sha256: String,
    transcript: r2::Bound,
    tests_passed: bool,
    tests_run: u64,
    exit: i32,
    physically_drained: bool,
    command_nofile_max: u64,
}

impl Document {
    pub(super) fn check(&self, observed: &Value, boot_id: &str, at: i64) -> Result<()> {
        let o = &self.observation;
        let next = &o.replacement;
        ensure!(
            self.schema == "generation-supervisor-restore-approval-v1"
                && self.one_time_handback
                && self.generation > 0
                && !boot_id.is_empty()
                && self.boot == boot_id
                && self.campaign.to_string() == o.campaign
                && self.epoch == o.epoch
                && replay::modern_epoch(o.epoch)
                && self.ticket == o.ticket
                && !self.ticket.is_empty(),
            "wrong restore approval scope"
        );
        ensure!(
            0 < o.observed_at
                && o.observed_at <= self.issued_at
                && self.issued_at <= at
                && at < self.valid_until
                && self.valid_until - self.issued_at <= 3600,
            "invalid restore approval window"
        );
        self.original.validate()?;
        self.replacement.validate()?;
        ensure!(
            o.schema == "generation-supervisor-restore-observation-v1"
                && o.config_sha256 == self.original.sha256
                && self.replacement.sha256 != self.original.sha256
                && o.original_signal == libc::SIGABRT
                && o.attempt == 1
                && o.original != o.operation
                && o.applied_slot > o.snapshot_slot
                && !o.production
                && !o.retry_authorized
                && next.attempt == 2
                && next.node_sha256 != o.node_sha256
                && matches!(next.handoff.as_str(), "gcs" | "staged")
                && serde_json::to_value(o)? == *observed,
            "restore observation differs or is ineligible"
        );
        let q: Qualification = serde_json::from_slice(&self.qualification.read()?)?;
        ensure!(
            q.schema == "generation-supervisor-restore-qualification-v1"
                && q.source_revision == next.source_revision
                && crate::repair::digest(&q.source_revision, 40)
                && q.node_sha256 == next.node_sha256
                && crate::repair::digest(&q.node_sha256, 64)
                && q.tests_passed
                && q.tests_run > 0
                && q.exit == 0
                && q.physically_drained
                && q.command_nofile_max == crate::open_files::maximum()?
                && q.transcript.sha256 != sha(""),
            "missing or different restore qualification"
        );
        q.transcript.verify()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;
    use tempfile::TempDir;

    fn pin(root: &TempDir, name: &str, body: &str) -> Result<r2::Bound> {
        let path = root.path().join(name);
        fs::write(&path, body)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        Ok(r2::Bound {
            path,
            sha256: sha(body),
        })
    }

    fn fixture(root: &TempDir) -> Result<(Document, Value, Value)> {
        fs::set_permissions(root.path(), fs::Permissions::from_mode(0o700))?;
        let original = pin(root, "original", "prior")?;
        let q = json!({
            "schema":"generation-supervisor-restore-qualification-v1",
            "source_revision":"a".repeat(40),"node_sha256":sha("new node"),
            "transcript":pin(root, "transcript", "test passed")?,
            "tests_passed":true,"tests_run":1,"exit":0,"physically_drained":true,
            "command_nofile_max":crate::open_files::maximum()?
        });
        let o = json!({
            "schema":"generation-supervisor-restore-observation-v1","campaign":Uuid::new_v4(),
            "epoch":1000,"attempt":1,"ticket":"case","config_sha256":original.sha256,
            "failure":sha("failure"),"original":Uuid::new_v4(),"original_signal":libc::SIGABRT,
            "original_drain":sha("drain"),"operation":Uuid::new_v4(),"order_sha256":sha("order"),
            "guardian_sha256":sha("guard"),"node_sha256":sha("prior node"),
            "snapshot_sha256":sha("snapshot"),"result_sha256":sha("result"),
            "diagnostic_drain":sha("second drain"),"observed_at":50,
            "snapshot_slot":100,"applied_slot":101,"production":false,"retry_authorized":false,
            "replacement":{"attempt":2,"source_revision":q["source_revision"],
                "node_sha256":q["node_sha256"],"handoff":"staged"}
        });
        let doc = serde_json::from_value(json!({
            "schema":"generation-supervisor-restore-approval-v1","campaign":o["campaign"],
            "boot":"boot","generation":4,"ticket":"case","epoch":1000,"original":original,
            "replacement":pin(root, "replacement", "next")?,
            "qualification":pin(root, "qualification", &q.to_string())?,
            "observation":o,"one_time_handback":true,"issued_at":60,"valid_until":3660
        }))?;
        Ok((doc, o, q))
    }

    #[test]
    fn approval_needs_the_exact_uncredited_first_restore() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (doc, o, _) = fixture(&root)?;
        doc.check(&o, "boot", 60)?;
        doc.check(&o, "boot", 3659)?;
        assert!(doc.check(&o, "other", 60).is_err());
        for at in [59, 3660, i64::MAX] {
            assert!(doc.check(&o, "boot", at).is_err());
        }
        for edit in [
            |d: &mut Document| d.generation = 0,
            |d: &mut Document| d.valid_until += 1,
            |d: &mut Document| d.issued_at = i64::MIN,
            |d: &mut Document| d.one_time_handback = false,
            |d: &mut Document| d.observation.production = true,
            |d: &mut Document| d.observation.retry_authorized = true,
            |d: &mut Document| d.observation.original_signal = libc::SIGKILL,
            |d: &mut Document| d.observation.attempt += 1,
            |d: &mut Document| d.observation.replacement.attempt += 1,
            |d: &mut Document| d.observation.applied_slot -= 1,
            |d: &mut Document| d.observation.epoch += 1,
            |d: &mut Document| d.observation.ticket.clear(),
        ] {
            let mut changed = doc.clone();
            edit(&mut changed);
            let altered = serde_json::to_value(&changed.observation)?;
            assert!(changed.check(&altered, "boot", 61).is_err());
        }
        let mut altered = o;
        altered["replacement"]["handoff"] = json!("gcs");
        assert!(doc.check(&altered, "boot", 61).is_err());
        let mut unknown = serde_json::to_value(doc)?;
        unknown["observation"]["allow_retry"] = json!(true);
        assert!(serde_json::from_value::<Document>(unknown).is_err());
        Ok(())
    }

    #[test]
    fn qualification_requires_pinned_success_and_original_transcript() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, o, q) = fixture(&root)?;
        for (key, value) in [
            ("source_revision", json!("b".repeat(40))),
            ("node_sha256", json!(sha("other"))),
            ("tests_passed", json!(false)),
            ("tests_run", json!(0)),
            ("exit", json!(1)),
            ("physically_drained", json!(false)),
            ("command_nofile_max", json!(0)),
            ("unknown", json!(true)),
        ] {
            let mut altered = q.clone();
            altered[key] = value;
            doc.qualification = pin(&root, "qualification", &altered.to_string())?;
            assert!(doc.check(&o, "boot", 61).is_err(), "{key}");
        }
        doc.qualification = pin(&root, "qualification", &q.to_string())?;
        fs::write(root.path().join("transcript"), "replaced")?;
        assert!(doc.check(&o, "boot", 61).is_err());
        fs::write(root.path().join("transcript"), "test passed")?;
        doc.check(&o, "boot", 61)?;
        fs::write(&doc.qualification.path, format!("{q}\n"))?;
        assert!(doc.check(&o, "boot", 61).is_err());
        Ok(())
    }
}
