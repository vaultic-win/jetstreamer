//! A pending patch belongs to one local ticket. Imported chats are context,
//! never an instruction to open a branch, merge a PR or retry a release.
use super::{goal::*, *};

#[derive(Clone, Serialize, Deserialize)]
pub(crate) struct Review {
    base: String,
    focus: Focus,
    advice: Advice,
    original: String,
    expected: String,
    pub state: Value,
}

impl Review {
    pub fn new(focus: Focus, reply: &Reply) -> Option<Self> {
        if reply.check != "syntax_checked"
            || reply.file != focus.source().0
            || reply.decision.outcome != Outcome::RequestMoreTime
        {
            return None;
        }
        Some(Self {
            base: reply.revision.clone(),
            focus,
            advice: reply.decision.advice.clone(),
            original: reply.source_sha256.clone(),
            expected: reply.candidate_sha256.clone()?,
            state: json!({"status":"planned"}),
        })
    }

    pub fn advance(&self, mut cfg: Config, n: u64, cancel: &AtomicBool) -> Result<Value> {
        let (file, anchor) = self.focus.source();
        ensure!(oid(&self.base), "invalid proposal revision");
        cfg.revision = self.base.clone();
        validate_advice(&self.advice)?;
        let original = cfg.blob(file)?;
        let candidate = check(&self.advice, &original, excerpt(&original, anchor)?)?
            .context("empty proposal")?;
        ensure!(
            sha(&original) == self.original
                && sha(&candidate) == self.expected
                && !super::super::checks::denies_change(file, &original, &candidate),
            "stale proposal"
        );
        pull::advance(&cfg, n, file, &candidate, cancel)
    }

    // Require the actual execution release, independently of the PR's
    // status. Merely updating the source checkout grants no retry.
    pub fn qualified(&self, cfg: &Config, release: &str) -> bool {
        let Some(merge) = self.state["merge"].as_str() else {
            return false;
        };
        if self.state["status"] != "merged"
            || !oid(merge)
            || !oid(release)
            || self.state["candidate_sha256"] != self.expected
        {
            return false;
        }
        let mut deployed = cfg.clone();
        deployed.revision = release.into();
        if !deployed
            .blob(self.focus.source().0)
            .is_ok_and(|s| sha(s) == self.expected)
        {
            return false;
        }
        Command::new("/usr/bin/git")
            .current_dir(&cfg.repo)
            .env_clear()
            .env("PATH", "/usr/bin:/bin")
            .env("GIT_NO_REPLACE_OBJECTS", "1")
            .env("GIT_NO_LAZY_FETCH", "1")
            .args([
                "-c",
                "protocol.allow=never",
                "merge-base",
                "--is-ancestor",
                merge,
                release,
            ])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .is_ok_and(|s| s.success())
    }
}
fn oid(v: &str) -> bool {
    v.len() == 40 && v.bytes().all(|b| b.is_ascii_hexdigit())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn syntax_checks_and_merged_patch_still_need_release_identity() -> Result<()> {
        // No network access and no commit creation. Use the checked-out
        // source as the fixture's merged tree and HEAD as its release.
        let repo = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
        let head = Command::new("git")
            .current_dir(repo)
            .args(["rev-parse", "HEAD"])
            .output()?;
        if !head.status.success() {
            return Ok(());
        } // packaged source without Git
        let head = String::from_utf8(head.stdout)?.trim().to_string();
        let cfg = Config {
            repo: repo.into(),
            revision: head.clone(),
            cli: PathBuf::new(),
            cli_hash: String::new(),
            rule_hash: String::new(),
            root: PathBuf::new(),
            rustfmt: PathBuf::new(),
        };
        let focus = Focus::Replay;
        let file = focus.source().0;
        let expected = sha(cfg.blob(file)?);
        let mut reply = Reply {
            thread: Uuid::new_v4(),
            decision: Decision {
                handover: None,
                activity: None,
                outcome: Outcome::RequestMoreTime,
                focus,
                basis: String::new(),
                restart_stage: false,
                advice: Advice {
                    summary: "Unsupported historical input".into(),
                    next: "Test compatibility".into(),
                    original: "old".into(),
                    replacement: "new".into(),
                },
            },
            revision: head.clone(),
            file: file.into(),
            source_sha256: "a".repeat(64),
            check: "syntax_error".into(),
            candidate_sha256: Some(expected.clone()),
            comments: vec![],
            goal_status: "blocked".into(),
        };
        assert!(Review::new(focus, &reply).is_none());
        reply.check = "syntax_checked".into();
        assert!(Review::new(Focus::Guard, &reply).is_none());
        let mut r = Review::new(focus, &reply).unwrap();
        assert!(!r.qualified(&cfg, &head));
        r.state = json!({"status":"merged","merge":head,"candidate_sha256":expected});
        assert!(!r.qualified(&cfg, &"0".repeat(40)));
        assert!(r.qualified(&cfg, &head));
        r.state["status"] = json!("pending");
        assert!(!r.qualified(&cfg, &head));
        r.state["status"] = json!("merged");
        r.state["merge"] = json!("0".repeat(40));
        assert!(!r.qualified(&cfg, &head));
        r.state["merge"] = json!(head);
        r.expected = "b".repeat(64);
        r.state["candidate_sha256"] = json!(r.expected);
        assert!(!r.qualified(&cfg, &head));
        Ok(())
    }
}
