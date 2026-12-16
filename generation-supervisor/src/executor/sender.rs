//! A qualified trace sender is a release permission. Keep the original plan
//! intact for provenance, diagnostic matching, and production retry checks.
use super::*;
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct TraceSender {
    pub node: replay::Bound,
    pub source_revision: String,
    pub base_node_sha256: String,
    pub workers: BTreeMap<String, String>,
}

impl TraceSender {
    /// Run an explicit offline qualification. Only the release issuer can
    /// activate this result, by binding it into a reviewed ownership document.
    pub fn qualify(
        template: &replay::ReplayTemplate,
        node: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let sender = Self {
            node,
            source_revision,
            base_node_sha256: template.node.sha256.clone(),
            workers: template
                .workers
                .iter()
                .map(|(runtime, pin)| (runtime.clone(), pin.sha256.clone()))
                .collect(),
        };
        sender.validate(template)?;
        sender.probe()?;
        Ok(sender)
    }

    pub(crate) fn probe(&self) -> Result<()> {
        trace::probe::check(&self.node, &self.source_revision)
    }

    fn check_base(&self, base: &replay::Bound) -> Result<()> {
        self.node.validate()?;
        base.validate()?;
        ensure!(
            self.source_revision.len() == 40
                && self
                    .source_revision
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                && self.base_node_sha256 == base.sha256
                && self.node.sha256 != base.sha256
                && self.node.path != base.path,
            "trace sender does not match the enrolled parent"
        );
        Ok(())
    }

    pub(crate) fn validate(&self, template: &replay::ReplayTemplate) -> Result<()> {
        self.check_base(&template.node)?;
        // Individually qualified production overrides need a separate review.
        ensure!(
            template.nodes.is_empty()
                && !self.workers.is_empty()
                && self.workers.len() == template.workers.len(),
            "trace sender requires one base and the enrolled worker set"
        );
        for (name, worker) in &template.workers {
            worker.validate()?;
            ensure!(
                self.workers.get(name) == Some(&worker.sha256),
                "trace sender worker binding changed"
            );
        }
        Ok(())
    }

    pub(crate) fn verify_plan(&self, plan: &ReplayPlan) -> Result<()> {
        self.check_base(&plan.node)?;
        plan.worker.validate()?;
        let runtime = replay::runtime(plan.epoch)?;
        ensure!(
            self.workers.get(runtime) == Some(&plan.worker.sha256)
                && replay::runtime(plan.through())? == runtime,
            "trace sender does not cover this worker"
        );
        Ok(())
    }
}

impl Order {
    /// Identification also works on old drained orders after a binary retires.
    pub(crate) fn replay_node(&self) -> Result<&replay::Bound> {
        if let Some(sender) = &self.trace_sender {
            ensure!(
                self.action.is_replay(),
                "trace sender on a non-replay order"
            );
            sender.verify_plan(&self.plan)?;
            Ok(&sender.node)
        } else {
            Ok(&self.plan.node)
        }
    }

    pub(super) fn execution_plan(&self) -> Result<ReplayPlan> {
        let mut plan = self.plan.clone();
        if self.trace_sender.is_some() {
            // Both remain pinned. prepare_replay checks the actual executable.
            self.plan.node.executable()?;
            plan.node = self.replay_node()?.clone();
        }
        Ok(plan)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;

    #[test]
    fn original_order_digest_and_plan_survive_trace_enrollment() -> Result<()> {
        let (tmp, mut order) = crate::executor::tests::diagnostic_order()?;
        let old = order.plan.clone();
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("trace_sender"));
        assert_eq!(serde_json::from_str::<Order>(&raw)?.digest()?, sha(&raw));
        assert_eq!(order.replay_node()?, &old.node);
        let path = tmp.path().join("traced-node");
        fs::write(&path, b"trace parent")?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o500))?;
        let node = replay::Bound {
            path,
            sha256: sha("trace parent"),
        };
        let runtime = replay::runtime(old.epoch)?;
        let grant = TraceSender {
            node: node.clone(),
            source_revision: "b".repeat(40),
            base_node_sha256: old.node.sha256.clone(),
            workers: BTreeMap::from([(runtime.into(), old.worker.sha256.clone())]),
        };
        order.trace_sender = Some(grant.clone());
        assert_ne!(order.digest()?, sha(&raw));
        let mut expected = old.clone();
        expected.node = node.clone();
        for action in [order.action.clone(), Action::Replay] {
            order.action = action;
            assert_eq!(order.execution_plan()?, expected);
            assert_eq!(order.plan, old);
            assert_eq!(order.replay_node()?, &node);
        }
        for edit in [
            |s: &mut TraceSender| s.node.sha256 = s.base_node_sha256.clone(),
            |s: &mut TraceSender| s.source_revision = "x".repeat(40),
            |s: &mut TraceSender| s.base_node_sha256 = sha("different base"),
            |s: &mut TraceSender| s.workers.clear(),
            |s: &mut TraceSender| *s.workers.values_mut().next().unwrap() = sha("different worker"),
        ] {
            let mut invalid = grant.clone();
            edit(&mut invalid);
            order.trace_sender = Some(invalid);
            assert!(order.replay_node().is_err());
        }
        order.trace_sender = Some(grant);
        order.action = Action::Probe(Gcloud {
            executable: "/bin/false".into(),
            config: "/tmp".into(),
            account: "test".into(),
            billing_project: None,
        });
        assert!(order.replay_node().is_err());
        Ok(())
    }
}
