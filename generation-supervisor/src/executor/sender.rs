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
    /// A second explicit copy in the ownership release. Empty for legacy orders.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub worker_repairs: BTreeMap<u64, replay::WorkerRepair>,
    /// Diagnostic-only, independent of both the producer and parent pins.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub worker_trace: Option<WorkerObserver>,
    /// Additive diagnostic capability. Keep the first worker pin so an
    /// interrupted order or a retry grant cannot inherit a replacement.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub boundary_worker: Option<WorkerObserver>,
    /// Freeze evidence extends the boundary observer. Older orders omit
    /// this field so their serialized plans and receipt digests stay exact.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub freeze_worker: Option<WorkerObserver>,
    /// ELF evidence requires the complete freeze-capable lineage.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub elf_worker: Option<WorkerObserver>,
    /// The v1.8.11 turbine diagnostic extends the ELF observer only.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub turbine_worker: Option<WorkerObserver>,
    /// Passive loader evidence extends ELF independently of turbine activation.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub loader_worker: Option<WorkerObserver>,
    /// Mainnet return-data account comparison for qualified VM and deployment diagnostics.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub return_data_worker: Option<WorkerObserver>,
    /// E295's combined worker. E273 and E281 each require a separate permission.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ed25519_worker: Option<WorkerObserver>,
    /// Compare both account mappings at the E273 opening. Omit this from
    /// earlier orders so their digests and permission scope stay unchanged.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub opening_273: bool,
    /// Compare Ed25519 lookup against the E281 attempt 1 return-data control.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub ed25519_281: bool,
    /// E294 only. Preserve the turbine control when adding passive loader evidence.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub turbine_loader_worker: Option<WorkerObserver>,
    /// E294 only. Compare return data against the exact turbine loader control.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub turbine_return_data_worker: Option<WorkerObserver>,
    /// E282 only. Compare Ed25519 lookup against the passive loader control.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ed25519_only_worker: Option<WorkerObserver>,
    /// E294 only. Add Ed25519 lookup to the turbine return-data control.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub turbine_ed25519_worker: Option<WorkerObserver>,
}

pub(super) const OBSERVED_RUNTIME: &str = "solana-v1.8.11";

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WorkerObserver {
    pub worker: replay::Bound,
    pub source_revision: String,
    pub base_worker_sha256: String,
}

impl WorkerObserver {
    // Snapshot setup can take minutes and the parent later reopens the
    // worker by name. Stage from the verified descriptor into this order's
    // already claimed scratch. Never let a subsequent release-path change
    // select a different worker. Diagnostic retirement owns this copy too.
    pub(super) fn stage(&self, root: &Path, spec: &mut CommandSpec) -> Result<()> {
        use std::{io::Seek, os::unix::fs::PermissionsExt};
        let path = spec
            .env
            .get_mut("JETSTREAMER_HISTORICAL_WORKER_V1_8_11")
            .context("missing diagnostic worker binding")?;
        ensure!(
            Path::new(path) == self.worker.path,
            "different diagnostic worker"
        );
        let mut source = self.worker.open_executable()?;
        source.rewind()?;
        let copy = replay::Bound {
            path: root.join("diagnostic-worker-v1-8-11"),
            sha256: self.worker.sha256.clone(),
        };
        copy.validate()?;
        let mut out = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&copy.path)?;
        std::io::copy(&mut source, &mut out)?;
        out.set_permissions(fs::Permissions::from_mode(0o500))?;
        out.sync_all()?;
        drop(out);
        copy.executable()?;
        *path = copy
            .path
            .to_str()
            .context("invalid observer path")?
            .to_owned();
        Ok(())
    }

    fn validate(&self, sender: &TraceSender) -> Result<()> {
        self.worker.validate()?;
        ensure!(
            self.source_revision.len() == 40
                && self
                    .source_revision
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                && self.base_worker_sha256.len() == 64
                && self
                    .base_worker_sha256
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                && sender.workers.get(OBSERVED_RUNTIME) == Some(&self.base_worker_sha256)
                && self.worker.sha256 != sender.node.sha256
                && self.worker.sha256 != sender.base_node_sha256
                && self.worker.path != sender.node.path
                && !sender
                    .workers
                    .values()
                    .any(|hash| *hash == self.worker.sha256),
            "invalid diagnostic worker or changed base worker"
        );
        Ok(())
    }
}

impl TraceSender {
    // Orders and one-use grants only depend on this epoch's replacement.
    pub(crate) fn for_epoch(&self, epoch: u64) -> Self {
        let mut pin = self.clone();
        pin.worker_repairs.retain(|&n, _| n == epoch);
        pin
    }

    /// Run an explicit offline qualification. Only the release issuer can
    /// activate this result, by binding it into a reviewed ownership document.
    pub fn qualify(
        template: &replay::ReplayTemplate,
        node: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let sender = Self {
            worker_repairs: template.worker_repairs.clone(),
            worker_trace: None,
            boundary_worker: None,
            freeze_worker: None,
            elf_worker: None,
            turbine_worker: None,
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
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

    pub fn with_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        ensure!(self.worker_trace.is_none(), "worker already enrolled");
        let base = template
            .workers
            .get(OBSERVED_RUNTIME)
            .context("missing enrolled worker")?;
        self.worker_trace = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: base.sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_boundary_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let first = self
            .worker_trace
            .as_ref()
            .context("missing initial observer")?;
        ensure!(
            self.boundary_worker.is_none(),
            "boundary worker already enrolled"
        );
        self.boundary_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: first.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_freeze_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let boundary = self
            .boundary_worker
            .as_ref()
            .context("missing boundary observer")?;
        ensure!(
            self.freeze_worker.is_none(),
            "freeze worker already enrolled"
        );
        self.freeze_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: boundary.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_elf_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let freeze = self
            .freeze_worker
            .as_ref()
            .context("missing freeze observer")?;
        ensure!(self.elf_worker.is_none(), "ELF worker already enrolled");
        self.elf_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: freeze.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_turbine_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let elf = self.elf_worker.as_ref().context("missing ELF observer")?;
        ensure!(
            self.turbine_worker.is_none(),
            "turbine worker already enrolled"
        );
        self.turbine_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: elf.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_turbine_loader_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let turbine = self
            .turbine_worker
            .as_ref()
            .context("missing turbine observer")?;
        ensure!(
            self.turbine_loader_worker.is_none(),
            "turbine loader worker already enrolled"
        );
        self.turbine_loader_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: turbine.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_turbine_return_data_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let control = self
            .turbine_loader_worker
            .as_ref()
            .context("missing turbine loader observer")?;
        ensure!(
            self.turbine_return_data_worker.is_none(),
            "turbine return-data worker already enrolled"
        );
        self.turbine_return_data_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: control.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_turbine_ed25519_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let control = self
            .turbine_return_data_worker
            .as_ref()
            .context("missing turbine return-data observer")?;
        ensure!(
            self.turbine_ed25519_worker.is_none(),
            "turbine Ed25519 worker already enrolled"
        );
        self.turbine_ed25519_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: control.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_loader_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let elf = self.elf_worker.as_ref().context("missing ELF observer")?;
        ensure!(
            self.loader_worker.is_none(),
            "loader worker already enrolled"
        );
        self.loader_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: elf.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_return_data_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let loader = self
            .loader_worker
            .as_ref()
            .context("missing loader observer")?;
        ensure!(
            self.return_data_worker.is_none(),
            "return-data worker already enrolled"
        );
        self.return_data_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: loader.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_ed25519_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let return_data = self
            .return_data_worker
            .as_ref()
            .context("missing return-data observer")?;
        ensure!(
            self.ed25519_worker.is_none(),
            "Ed25519 worker already enrolled"
        );
        self.ed25519_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: return_data.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_ed25519_only_worker(
        mut self,
        template: &replay::ReplayTemplate,
        worker: replay::Bound,
        source_revision: String,
    ) -> Result<Self> {
        let loader = self
            .loader_worker
            .as_ref()
            .context("missing loader observer")?;
        ensure!(
            self.ed25519_only_worker.is_none(),
            "Ed25519-only worker already enrolled"
        );
        self.ed25519_only_worker = Some(WorkerObserver {
            worker,
            source_revision,
            base_worker_sha256: loader.base_worker_sha256.clone(),
        });
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_opening_273(mut self, template: &replay::ReplayTemplate) -> Result<Self> {
        ensure!(!self.opening_273, "epoch 273 comparison already enrolled");
        self.opening_273 = true;
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub fn with_ed25519_281(mut self, template: &replay::ReplayTemplate) -> Result<Self> {
        ensure!(!self.ed25519_281, "epoch 281 comparison already enrolled");
        self.ed25519_281 = true;
        self.validate(template)?;
        self.probe()?;
        Ok(self)
    }

    pub(crate) const OPENING_EPOCH: u64 = 273;
    pub(crate) const ED25519_281_EPOCH: u64 = 281;
    pub(crate) const TURBINE_EPOCH: u64 = 294;
    pub(crate) const RETURN_DATA_EPOCH: u64 = 295;
    pub(crate) const RETURN_DATA_DEPLOY_EPOCHS: [u64; 3] = [290, 298, 281];
    pub const ED25519_EPOCH: u64 = 295;
    pub const ED25519_ONLY_EPOCH: u64 = 282;

    pub(crate) fn return_data_epoch(epoch: u64) -> bool {
        epoch == Self::RETURN_DATA_EPOCH || Self::RETURN_DATA_DEPLOY_EPOCHS.contains(&epoch)
    }

    pub(crate) fn default_observers(&self) -> impl DoubleEndedIterator<Item = &WorkerObserver> {
        self.worker_trace
            .iter()
            .chain(&self.boundary_worker)
            .chain(&self.freeze_worker)
            .chain(&self.elf_worker)
            .chain(&self.loader_worker)
    }

    fn prior_observers(&self) -> impl DoubleEndedIterator<Item = &WorkerObserver> {
        self.default_observers()
            .chain(&self.turbine_worker)
            .chain(&self.return_data_worker)
    }

    fn observers_except_ed25519_only(&self) -> impl DoubleEndedIterator<Item = &WorkerObserver> {
        self.prior_observers()
            .chain(&self.ed25519_worker)
            .chain(&self.turbine_loader_worker)
            .chain(&self.turbine_return_data_worker)
    }

    fn observers_before_turbine_ed25519(&self) -> impl DoubleEndedIterator<Item = &WorkerObserver> {
        self.observers_except_ed25519_only()
            .chain(&self.ed25519_only_worker)
    }

    pub(crate) fn observers(&self) -> impl DoubleEndedIterator<Item = &WorkerObserver> {
        self.observers_before_turbine_ed25519()
            .chain(&self.turbine_ed25519_worker)
    }

    pub(crate) fn probe(&self) -> Result<()> {
        let mut checked = std::collections::BTreeSet::new();
        for fix in self.worker_repairs.values() {
            if checked.insert((&fix.worker.path, &fix.worker.sha256)) {
                trace::probe::check_mainnet_worker(&fix.worker)?;
            }
        }
        // Experimental builds share the earlier probes. A positive self-check
        // for one experiment disqualifies that image for every other role.
        for observer in self.observers_before_turbine_ed25519() {
            trace::probe::exclude_turbine_ed25519_worker(&observer.worker)?;
        }
        for observer in self.observers_except_ed25519_only() {
            trace::probe::exclude_ed25519_only_worker(&observer.worker)?;
        }
        for observer in self.prior_observers().chain(&self.turbine_loader_worker) {
            trace::probe::exclude_ed25519_worker(&observer.worker)?;
        }
        for observer in self.prior_observers().chain(&self.ed25519_worker) {
            trace::probe::exclude_turbine_loader_worker(&observer.worker)?;
        }
        for observer in self
            .prior_observers()
            .chain(&self.ed25519_worker)
            .chain(&self.turbine_loader_worker)
        {
            trace::probe::exclude_turbine_return_data_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.worker_trace {
            trace::probe::check_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.boundary_worker {
            trace::probe::check_boundary_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.freeze_worker {
            trace::probe::check_freeze_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.elf_worker {
            trace::probe::check_elf_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.turbine_worker {
            trace::probe::check_turbine_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.turbine_loader_worker {
            trace::probe::check_turbine_loader_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.turbine_return_data_worker {
            trace::probe::check_turbine_return_data_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.turbine_ed25519_worker {
            trace::probe::check_turbine_ed25519_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.loader_worker {
            trace::probe::check_loader_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.return_data_worker {
            trace::probe::check_return_data_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.ed25519_worker {
            trace::probe::check_ed25519_worker(&observer.worker)?;
        }
        if let Some(observer) = &self.ed25519_only_worker {
            trace::probe::check_ed25519_only_worker(&observer.worker)?;
        }
        trace::probe::check(&self.node, &self.source_revision)
    }

    fn check_base(&self, base: &replay::Bound) -> Result<()> {
        self.node.validate()?;
        base.validate()?;
        for (&epoch, fix) in &self.worker_repairs {
            fix.validate(
                epoch,
                self.workers
                    .get(OBSERVED_RUNTIME)
                    .context("missing original worker")?,
            )?;
            let w = &fix.worker;
            ensure!(
                self.observers()
                    .map(|obs| &obs.worker)
                    .chain([base, &self.node])
                    .all(|p| p.sha256 != w.sha256 && p.path != w.path)
                    && !self.workers.values().any(|digest| digest == &w.sha256),
                "a production repair cannot reuse a parent, base worker or observer"
            );
        }
        ensure!(
            self.boundary_worker.is_none() || self.worker_trace.is_some(),
            "missing initial observer"
        );
        ensure!(
            self.freeze_worker.is_none() || self.boundary_worker.is_some(),
            "missing boundary observer"
        );
        ensure!(
            self.elf_worker.is_none() || self.freeze_worker.is_some(),
            "missing freeze observer"
        );
        ensure!(
            (self.turbine_worker.is_none() && self.loader_worker.is_none())
                || self.elf_worker.is_some(),
            "missing ELF observer"
        );
        ensure!(
            self.turbine_loader_worker.is_none() || self.turbine_worker.is_some(),
            "missing turbine observer"
        );
        ensure!(
            self.turbine_return_data_worker.is_none() || self.turbine_loader_worker.is_some(),
            "missing turbine loader observer"
        );
        ensure!(
            self.turbine_ed25519_worker.is_none() || self.turbine_return_data_worker.is_some(),
            "missing turbine return-data observer"
        );
        ensure!(
            (self.return_data_worker.is_none() && self.ed25519_only_worker.is_none())
                || self.loader_worker.is_some(),
            "missing loader observer"
        );
        ensure!(
            self.ed25519_worker.is_none() || self.return_data_worker.is_some(),
            "missing return-data observer"
        );
        ensure!(
            !self.opening_273 || self.ed25519_worker.is_some(),
            "epoch 273 comparison requires the combined Ed25519 and return-data observer"
        );
        ensure!(
            !self.ed25519_281 || self.ed25519_worker.is_some(),
            "epoch 281 comparison requires the combined Ed25519 and return-data observer"
        );
        for (i, observer) in self.observers().enumerate() {
            observer.validate(self)?;
            ensure!(
                self.observers().take(i).all(|prior| {
                    prior.worker.path != observer.worker.path
                        && prior.worker.sha256 != observer.worker.sha256
                }),
                "diagnostic workers must be independently pinned"
            );
            ensure!(
                observer.worker.path != base.path,
                "observer aliases replay node"
            );
        }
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
        ensure!(
            self.worker_repairs == template.worker_repairs
                && self
                    .worker_repairs
                    .values()
                    .all(|fix| template.workers.values().all(|p| p.path != fix.worker.path)),
            "replacement worker release differs from replay template"
        );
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
                self.observers()
                    .all(|observer| observer.worker.path != worker.path),
                "observer cannot replace an enrolled path"
            );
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
            self.observers()
                .all(|observer| observer.worker.path != plan.worker.path)
                && match self.worker_repairs.get(&plan.epoch) {
                    Some(fix) => plan.private_tail.is_none() && plan.worker == fix.worker,
                    None => self.workers.get(runtime) == Some(&plan.worker.sha256),
                }
                && replay::runtime(plan.through())? == runtime,
            "trace sender does not cover this worker"
        );
        Ok(())
    }
}

impl Order {
    // A diagnostic order must explicitly select any feature-changing observer.
    // Production replays retain the entire release pin and use the base worker.
    fn diagnostic_worker(&self) -> Result<Option<&WorkerObserver>> {
        if !matches!(self.action, Action::DiagnosticReplay { .. }) {
            return Ok(None);
        }
        let Some(sender) = &self.trace_sender else {
            return Ok(None);
        };
        ensure!(
            !sender.worker_repairs.contains_key(&self.plan.epoch),
            "production repair is not a diagnostic control"
        );
        if sender.ed25519_281 {
            // Check the flag before any sibling can select a different worker.
            // verify_plan requires the combined worker and its return-data control.
            sender.verify_plan(&self.plan)?;
            ensure!(
                self.plan.epoch == TraceSender::ED25519_281_EPOCH
                    && self.attempt == 1
                    && self.plan.private_tail.is_none()
                    && replay::runtime(self.plan.epoch)? == OBSERVED_RUNTIME
                    && !sender.opening_273
                    && sender.ed25519_only_worker.is_none()
                    && sender.turbine_worker.is_none(),
                "epoch 281 Ed25519 comparison requires an isolated attempt 1 diagnostic"
            );
            return Ok(sender.ed25519_worker.as_ref());
        }
        if let Some(observer) = &sender.ed25519_only_worker {
            // Verify the entire chain even for callers that only read worker_trace.
            // Excluding both sibling branches also excludes their descendants.
            sender.verify_plan(&self.plan)?;
            ensure!(
                self.plan.epoch == TraceSender::ED25519_ONLY_EPOCH
                    && self.attempt == 1
                    && self.plan.private_tail.is_none()
                    && replay::runtime(self.plan.epoch)? == OBSERVED_RUNTIME
                    && sender.turbine_worker.is_none()
                    && sender.return_data_worker.is_none(),
                "Ed25519-only observer requires an isolated epoch 282 attempt 1 diagnostic"
            );
            return Ok(Some(observer));
        }
        if sender.opening_273 {
            ensure!(
                self.plan.epoch == TraceSender::OPENING_EPOCH && sender.ed25519_worker.is_some(),
                "opening comparison requires an isolated epoch 273 diagnostic"
            );
        }
        if let Some(experiment) = sender
            .turbine_ed25519_worker
            .as_ref()
            .or(sender.turbine_return_data_worker.as_ref())
            .or(sender.turbine_loader_worker.as_ref())
        {
            sender.verify_plan(&self.plan)?;
            ensure!(
                sender.turbine_ed25519_worker.is_none() || self.attempt == 1,
                "turbine Ed25519 observer requires attempt 1"
            );
            ensure!(
                self.plan.epoch == TraceSender::TURBINE_EPOCH
                    && self.plan.private_tail.is_none()
                    && replay::runtime(self.plan.epoch)? == OBSERVED_RUNTIME
                    && sender.loader_worker.is_none()
                    && sender.return_data_worker.is_none()
                    && sender.ed25519_worker.is_none(),
                "turbine loader observer requires an isolated epoch 294 diagnostic"
            );
            return Ok(Some(experiment));
        }
        if let Some(ed25519) = &sender.ed25519_worker {
            // Standalone evidence readers can ask for worker_trace before
            // replay_node, so authenticate the complete control lineage here.
            sender.verify_plan(&self.plan)?;
            ensure!(
                (sender.opening_273 || self.plan.epoch == TraceSender::ED25519_EPOCH)
                    && self.plan.private_tail.is_none()
                    && replay::runtime(self.plan.epoch)? == OBSERVED_RUNTIME
                    && sender.turbine_worker.is_none(),
                "Ed25519 observer requires an isolated authorized diagnostic"
            );
            return Ok(Some(ed25519));
        }
        if let Some(return_data) = &sender.return_data_worker {
            ensure!(
                TraceSender::return_data_epoch(self.plan.epoch)
                    && self.plan.private_tail.is_none()
                    && sender.loader_worker.is_some()
                    && sender.turbine_worker.is_none(),
                "return-data observer requires an isolated epoch 281, 290, 295 or 298 diagnostic"
            );
            return Ok(Some(return_data));
        }
        if let Some(turbine) = &sender.turbine_worker {
            ensure!(
                self.plan.epoch == TraceSender::TURBINE_EPOCH
                    && self.plan.private_tail.is_none()
                    && sender.loader_worker.is_none(),
                "turbine observer requires an isolated epoch 294 diagnostic"
            );
            return Ok(Some(turbine));
        }
        Ok(if replay::runtime(self.plan.epoch)? == OBSERVED_RUNTIME {
            sender.default_observers().next_back()
        } else {
            None
        })
    }

    /// Identification also works on old drained orders after a binary retires.
    pub(crate) fn replay_node(&self) -> Result<&replay::Bound> {
        if let Some(sender) = &self.trace_sender {
            ensure!(
                self.action.is_replay(),
                "trace sender on a non-replay order"
            );
            sender.verify_plan(&self.plan)?;
            self.diagnostic_worker()?;
            Ok(&sender.node)
        } else {
            Ok(&self.plan.node)
        }
    }

    pub(crate) fn worker_trace(&self) -> Option<&WorkerObserver> {
        self.diagnostic_worker().ok().flatten()
    }

    pub(super) fn execution_plan(&self) -> Result<ReplayPlan> {
        let mut plan = self.plan.clone();
        if self.trace_sender.is_some() {
            // Both remain pinned. prepare_replay checks the actual executable.
            self.plan.node.executable()?;
            plan.node = self.replay_node()?.clone();
            if let Some(observer) = self.worker_trace() {
                self.plan.worker.executable()?;
                plan.worker = observer.worker.clone();
            }
        }
        Ok(plan)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;

    #[test]
    fn staged_observer_survives_release_replacement_without_reusing_old_scratch() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join("claimed");
        private(&root)?;
        let src = tmp.path().join("observer");
        fs::write(&src, b"expected")?;
        fs::set_permissions(&src, fs::Permissions::from_mode(0o500))?;
        let key = "JETSTREAMER_HISTORICAL_WORKER_V1_8_11";
        let observer = WorkerObserver {
            worker: replay::Bound {
                path: src.clone(),
                sha256: sha("expected"),
            },
            source_revision: "a".repeat(40),
            base_worker_sha256: sha("base"),
        };
        let mut spec = CommandSpec {
            program: "/node".into(),
            args: vec![],
            env: BTreeMap::from([(key.into(), src.to_str().unwrap().into())]),
        };
        let mut original = spec.clone();
        observer.stage(&root, &mut spec)?;
        assert!(observer.stage(&root, &mut original).is_err());
        fs::rename(&src, tmp.path().join("prior"))?;
        fs::write(&src, b"unrelated")?;
        fs::set_permissions(&src, fs::Permissions::from_mode(0o500))?;
        assert!(observer.stage(tmp.path(), &mut original).is_err());
        let staged = Path::new(&spec.env[key]);
        assert!(staged.starts_with(&root));
        assert_eq!(fs::read(staged)?, b"expected");
        assert_eq!(fs::metadata(staged)?.mode() & 0o777, 0o500);
        Ok(())
    }

    #[test]
    fn observer_is_diagnostic_only_and_runtime_specific() -> Result<()> {
        let (tmp, mut order) = crate::executor::tests::diagnostic_order()?;
        let base = order.plan.worker.clone();
        let observer = WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("observer"),
                sha256: sha("observer"),
            },
            source_revision: "d".repeat(40),
            base_worker_sha256: base.sha256.clone(),
        };
        let mut grant = TraceSender {
            node: replay::Bound {
                path: tmp.path().join("node-observer"),
                sha256: sha("traced"),
            },
            source_revision: "a".repeat(40),
            base_node_sha256: order.plan.node.sha256.clone(),
            workers: BTreeMap::from([
                (
                    replay::runtime(order.plan.epoch)?.into(),
                    base.sha256.clone(),
                ),
                (OBSERVED_RUNTIME.into(), base.sha256.clone()),
            ]),
            worker_repairs: Default::default(),
            worker_trace: None,
            boundary_worker: None,
            freeze_worker: None,
            elf_worker: None,
            turbine_worker: None,
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
        };
        order.trace_sender = Some(grant.clone());
        let legacy = serde_json::to_string(&order)?;
        assert!(!legacy.contains("worker_trace"));
        assert_eq!(
            serde_json::from_str::<Order>(&legacy)?.digest()?,
            sha(legacy)
        );
        grant.worker_trace = Some(observer.clone());
        order.trace_sender = Some(grant.clone());
        assert_eq!(order.execution_plan()?.worker, base);
        let previous_epoch = order.plan.epoch;
        order.plan.epoch = 294;
        let diagnostic = order.action.clone();
        let original = order.plan.clone();
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        assert_eq!(order.plan, original);
        let prior = serde_json::to_string(&order)?;
        assert!(!prior.contains("boundary_worker"));
        assert_eq!(
            serde_json::from_str::<Order>(&prior)?.digest()?,
            sha(&prior)
        );
        let extra = WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("boundary"),
                sha256: sha("boundary"),
            },
            source_revision: "e".repeat(40),
            base_worker_sha256: base.sha256.clone(),
        };
        grant.boundary_worker = Some(extra.clone());
        order.trace_sender = Some(grant.clone());
        assert_eq!(order.execution_plan()?.worker, extra.worker);
        assert_eq!(order.plan, original);
        assert_ne!(order.digest()?, sha(prior));
        let boundary_order = serde_json::to_string(&order)?;
        assert!(!boundary_order.contains("freeze_worker"));
        let freeze = WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("freeze"),
                sha256: sha("freeze"),
            },
            source_revision: "f".repeat(40),
            base_worker_sha256: base.sha256.clone(),
        };
        grant.freeze_worker = Some(freeze.clone());
        order.trace_sender = Some(grant.clone());
        assert_eq!(order.execution_plan()?.worker, freeze.worker);
        assert_eq!(order.plan, original);
        assert_eq!(
            grant.observers().collect::<Vec<_>>(),
            vec![&observer, &extra, &freeze]
        );
        let old = serde_json::from_str::<Order>(&boundary_order)?;
        assert_eq!(old.digest()?, sha(&boundary_order));
        assert_ne!(order.digest()?, old.digest()?);
        assert_eq!(old.execution_plan()?.worker, extra.worker);
        let freeze_order = serde_json::to_string(&order)?;
        assert!(!freeze_order.contains("elf_worker"));
        let elf = WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("elf"),
                sha256: sha("elf"),
            },
            source_revision: "c".repeat(40),
            base_worker_sha256: base.sha256.clone(),
        };
        grant.elf_worker = Some(elf.clone());
        order.trace_sender = Some(grant.clone());
        assert_eq!(order.execution_plan()?.worker, elf.worker);
        assert_eq!(order.plan, original);
        assert_eq!(
            grant.observers().collect::<Vec<_>>(),
            vec![&observer, &extra, &freeze, &elf]
        );
        let old = serde_json::from_str::<Order>(&freeze_order)?;
        assert_eq!(old.digest()?, sha(&freeze_order));
        assert_ne!(order.digest()?, old.digest()?);
        assert_eq!(old.execution_plan()?.worker, freeze.worker);
        let elf_order = serde_json::to_string(&order)?;
        assert!(!elf_order.contains("turbine_worker"));
        let turbine = WorkerObserver {
            worker: replay::Bound {
                path: tmp.path().join("turbine"),
                sha256: sha("turbine"),
            },
            source_revision: "b".repeat(40),
            base_worker_sha256: base.sha256.clone(),
        };
        grant.turbine_worker = Some(turbine.clone());
        order.trace_sender = Some(grant.clone());
        assert_eq!(order.execution_plan()?.worker, turbine.worker);
        let mut other = order.clone();
        other.plan.epoch = 295;
        assert!(other.execution_plan().is_err());
        assert!(other.worker_trace().is_none());
        other.trace_sender.as_mut().unwrap().turbine_worker = None;
        assert_eq!(other.execution_plan()?.worker, elf.worker);
        let mut tail = order.clone();
        tail.plan.private_tail = Some(295);
        assert!(tail.execution_plan().is_err());
        assert!(tail.worker_trace().is_none());
        assert_eq!(order.plan, original);
        assert_eq!(
            grant.observers().collect::<Vec<_>>(),
            vec![&observer, &extra, &freeze, &elf, &turbine]
        );
        let old = serde_json::from_str::<Order>(&elf_order)?;
        assert_eq!(old.digest()?, sha(&elf_order));
        assert_ne!(order.digest()?, old.digest()?);
        assert_eq!(old.execution_plan()?.worker, elf.worker);
        let mut template: replay::ReplayTemplate =
            serde_json::from_value(replay::example_template())?;
        template.node = original.node.clone();
        template.workers = grant
            .workers
            .keys()
            .map(|k| (k.clone(), base.clone()))
            .collect();
        grant.validate(&template)?;
        let enroll = |sender: TraceSender| {
            sender.with_turbine_worker(
                &template,
                turbine.worker.clone(),
                turbine.source_revision.clone(),
            )
        };
        assert_eq!(
            enroll(grant.clone()).unwrap_err().to_string(),
            "turbine worker already enrolled"
        );
        let mut incomplete = old.trace_sender.unwrap();
        incomplete.elf_worker = None;
        assert_eq!(
            enroll(incomplete).unwrap_err().to_string(),
            "missing ELF observer"
        );
        template
            .workers
            .get_mut(replay::runtime(previous_epoch)?)
            .unwrap()
            .path = turbine.worker.path.clone();
        assert!(grant.validate(&template).is_err());
        other.plan.epoch = previous_epoch;
        assert_eq!(other.execution_plan()?.worker, base);
        order.action = Action::Replay;
        assert_eq!(order.execution_plan()?.worker, base);
        assert!(order.worker_trace().is_none());
        order.action = diagnostic;
        for prior in [
            &base,
            &observer.worker,
            &extra.worker,
            &freeze.worker,
            &elf.worker,
        ] {
            let mut changed = grant.clone();
            changed.turbine_worker.as_mut().unwrap().worker.path = prior.path.clone();
            assert!(changed.verify_plan(&order.plan).is_err());
            let mut changed = grant.clone();
            changed.turbine_worker.as_mut().unwrap().worker.sha256 = prior.sha256.clone();
            assert!(changed.verify_plan(&order.plan).is_err());
        }
        for edit in [
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.turbine_worker.as_mut().unwrap().base_worker_sha256 = sha("foreign")
            },
            |s: &mut TraceSender| {
                s.turbine_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut changed = grant.clone();
            edit(&mut changed);
            order.trace_sender = Some(changed);
            assert!(order.execution_plan().is_err());
        }
        grant.turbine_worker = None;
        for k in 0..13 {
            let mut changed = grant.clone();
            let w = changed.elf_worker.as_mut().unwrap();
            match k {
                0 => w.worker.path = base.path.clone(),
                1 => w.worker.sha256 = base.sha256.clone(),
                2 => w.base_worker_sha256 = sha("foreign"),
                3 => w.source_revision = "X".repeat(40),
                4 => w.worker.path = observer.worker.path.clone(),
                5 => w.worker.sha256 = observer.worker.sha256.clone(),
                6 => w.worker.path = extra.worker.path.clone(),
                7 => w.worker.sha256 = extra.worker.sha256.clone(),
                8 => w.worker.path = freeze.worker.path.clone(),
                9 => w.worker.sha256 = freeze.worker.sha256.clone(),
                10 => changed.freeze_worker = None,
                11 => changed.boundary_worker = None,
                _ => changed.worker_trace = None,
            }
            order.trace_sender = Some(changed);
            assert!(order.execution_plan().is_err());
        }
        grant.elf_worker = None;
        for k in 0..10 {
            let mut changed = grant.clone();
            let w = changed.freeze_worker.as_mut().unwrap();
            match k {
                0 => w.worker.path = base.path.clone(),
                1 => w.worker.sha256 = base.sha256.clone(),
                2 => w.base_worker_sha256 = sha("foreign"),
                3 => w.source_revision = "X".repeat(40),
                4 => w.worker.path = observer.worker.path.clone(),
                5 => w.worker.sha256 = observer.worker.sha256.clone(),
                6 => w.worker.path = extra.worker.path.clone(),
                7 => w.worker.sha256 = extra.worker.sha256.clone(),
                8 => changed.boundary_worker = None,
                _ => changed.worker_trace = None,
            }
            order.trace_sender = Some(changed);
            assert!(order.execution_plan().is_err());
        }
        grant.freeze_worker = None;
        for k in 0..7 {
            let mut changed = grant.clone();
            let w = changed.boundary_worker.as_mut().unwrap();
            match k {
                0 => w.worker.path = base.path.clone(),
                1 => w.worker.sha256 = base.sha256.clone(),
                2 => w.base_worker_sha256 = sha("foreign"),
                3 => w.source_revision = "X".repeat(40),
                4 => w.worker.path = observer.worker.path.clone(),
                5 => w.worker.sha256 = observer.worker.sha256.clone(),
                _ => changed.worker_trace = None,
            }
            order.trace_sender = Some(changed);
            assert!(order.execution_plan().is_err());
        }
        for k in 0..5 {
            let mut changed = grant.clone();
            let w = changed.worker_trace.as_mut().unwrap();
            match k {
                0 => w.worker.path = base.path.clone(),
                1 => w.worker.sha256 = base.sha256.clone(),
                2 => w.base_worker_sha256 = sha("foreign"),
                3 => w.source_revision = "X".repeat(40),
                _ => w.worker.path = original.node.path.clone(),
            }
            order.trace_sender = Some(changed);
            assert!(order.execution_plan().is_err());
        }
        Ok(())
    }

    fn observer_pin(root: &Path, base: &replay::Bound, name: &str) -> WorkerObserver {
        WorkerObserver {
            worker: replay::Bound {
                path: root.join(name),
                sha256: sha(name),
            },
            source_revision: "a".repeat(40),
            base_worker_sha256: base.sha256.clone(),
        }
    }

    #[test]
    fn loader_and_turbine_share_a_release_but_never_a_diagnostic_order() -> Result<()> {
        let (tmp, mut order) = crate::executor::tests::diagnostic_order()?;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let mut template: replay::ReplayTemplate =
            serde_json::from_value(replay::example_template())?;
        template.node = order.plan.node.clone();
        template.workers = BTreeMap::from([
            (replay::runtime(order.plan.epoch)?.into(), base.clone()),
            (OBSERVED_RUNTIME.into(), base.clone()),
        ]);
        let mut grant = TraceSender {
            node: pin("trace").worker,
            source_revision: "a".repeat(40),
            base_node_sha256: template.node.sha256.clone(),
            workers: template
                .workers
                .keys()
                .map(|k| (k.clone(), base.sha256.clone()))
                .collect(),
            worker_repairs: Default::default(),
            worker_trace: Some(pin("initial")),
            boundary_worker: Some(pin("boundary")),
            freeze_worker: Some(pin("freeze")),
            elf_worker: Some(pin("elf")),
            turbine_worker: Some(pin("turbine")),
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
        };
        let previous_epoch = order.plan.epoch;
        let diagnostic = order.action.clone();
        order.plan.epoch = 294;
        order.trace_sender = Some(grant.clone());
        let old = serde_json::to_string(&order)?;
        assert!(!old.contains("loader_worker"));
        assert_eq!(serde_json::from_str::<Order>(&old)?.digest()?, sha(&old));
        let loader = pin("loader");
        grant.loader_worker = Some(loader.clone());
        grant.validate(&template)?;
        assert_eq!(grant.default_observers().next_back(), Some(&loader));
        let enroll = |s: TraceSender| {
            s.with_loader_worker(
                &template,
                loader.worker.clone(),
                loader.source_revision.clone(),
            )
        };
        assert_eq!(
            enroll(grant.clone()).unwrap_err().to_string(),
            "loader worker already enrolled"
        );
        let mut missing = grant.clone();
        missing.elf_worker = None;
        missing.loader_worker = None;
        assert_eq!(
            enroll(missing).unwrap_err().to_string(),
            "missing ELF observer"
        );
        for prior in grant.observers().filter(|p| **p != loader) {
            let mut duplicate = grant.clone();
            duplicate.loader_worker.as_mut().unwrap().worker.path = prior.worker.path.clone();
            assert!(duplicate.validate(&template).is_err());
            let mut duplicate = grant.clone();
            duplicate.loader_worker.as_mut().unwrap().worker.sha256 = prior.worker.sha256.clone();
            assert!(duplicate.validate(&template).is_err());
        }
        order.trace_sender = Some(grant.clone());
        assert!(order.worker_trace().is_none());
        assert!(order.execution_plan().is_err());
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        order.action = diagnostic;
        grant.turbine_worker = None;
        grant.validate(&template)?;
        order.trace_sender = Some(grant.clone());
        for epoch in [266, 290, 294, 300] {
            order.plan.epoch = epoch;
            assert_eq!(order.worker_trace(), Some(&loader));
            assert_eq!(order.execution_plan()?.worker, loader.worker);
            assert_eq!(order.plan.worker, base);
        }
        order.plan.epoch = previous_epoch;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        for edit in [
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.loader_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
            |s: &mut TraceSender| {
                s.loader_worker.as_mut().unwrap().base_worker_sha256 = sha("other")
            },
        ] {
            let mut changed = grant.clone();
            edit(&mut changed);
            assert!(changed.validate(&template).is_err());
            assert!(changed.verify_plan(&order.plan).is_err());
        }
        Ok(())
    }

    fn loader_diagnostic() -> Result<(tempfile::TempDir, Order, replay::ReplayTemplate)> {
        let (tmp, mut order) = crate::executor::tests::diagnostic_order()?;
        order.plan.epoch = 295;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let mut template: replay::ReplayTemplate =
            serde_json::from_value(replay::example_template())?;
        template.node = order.plan.node.clone();
        template.workers = BTreeMap::from([(OBSERVED_RUNTIME.into(), base.clone())]);
        order.trace_sender = Some(TraceSender {
            node: pin("trace").worker,
            source_revision: "a".repeat(40),
            base_node_sha256: template.node.sha256.clone(),
            workers: BTreeMap::from([(OBSERVED_RUNTIME.into(), base.sha256.clone())]),
            worker_repairs: Default::default(),
            worker_trace: Some(pin("initial")),
            boundary_worker: Some(pin("boundary")),
            freeze_worker: Some(pin("freeze")),
            elf_worker: Some(pin("elf")),
            turbine_worker: None,
            loader_worker: Some(pin("loader")),
            return_data_worker: None,
            ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
        });
        Ok((tmp, order, template))
    }

    #[test]
    fn turbine_loader_requires_the_exact_isolated_e294_control() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = TraceSender::TURBINE_EPOCH;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let turbine = pin("turbine");
        let observer = pin("turbine-loader");
        let enroll = |sender: TraceSender| {
            sender.with_turbine_loader_worker(
                &template,
                observer.worker.clone(),
                observer.source_revision.clone(),
            )
        };
        let mut sender = order.trace_sender.take().unwrap();
        assert_eq!(
            enroll(sender.clone()).unwrap_err().to_string(),
            "missing turbine observer"
        );
        sender.loader_worker = None;
        sender.turbine_worker = Some(turbine.clone());
        order.trace_sender = Some(sender.clone());
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("turbine_loader_worker"));
        let control: Order = serde_json::from_str(&raw)?;
        assert_eq!(control.digest()?, sha(&raw));
        assert_eq!(control.execution_plan()?.worker, turbine.worker);

        sender.turbine_loader_worker = Some(observer.clone());
        sender.validate(&template)?;
        assert_eq!(
            enroll(sender.clone()).unwrap_err().to_string(),
            "turbine loader worker already enrolled"
        );
        assert_eq!(
            sender.default_observers().next_back(),
            sender.elf_worker.as_ref()
        );
        order.trace_sender = Some(sender.clone());
        assert_ne!(control.digest()?, order.digest()?);
        assert_eq!(control.plan, order.plan);
        assert_eq!(order.worker_trace(), Some(&observer));
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        let mut restored = order.clone();
        restored
            .trace_sender
            .as_mut()
            .unwrap()
            .turbine_loader_worker = None;
        assert_eq!(serde_json::to_string(&restored)?, raw);

        for epoch in [265, 290, 293, 295, 296, 300] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            assert!(wrong.worker_trace().is_none());
            assert!(wrong.execution_plan().is_err());
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(295);
        assert!(tail.worker_trace().is_none());
        assert!(tail.execution_plan().is_err());
        for edit in [
            |s: &mut TraceSender| s.turbine_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.turbine_loader_worker.as_mut().unwrap().base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.turbine_loader_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut invalid = order.clone();
            let grant = invalid.trace_sender.as_mut().unwrap();
            edit(grant);
            assert!(grant.validate(&template).is_err());
            assert!(invalid.worker_trace().is_none());
            assert!(invalid.execution_plan().is_err());
        }

        // A grant can retain every independent role. Only production can
        // carry the complete grant, and its worker remains the original.
        sender.loader_worker = Some(pin("loader"));
        order.trace_sender = Some(sender.clone());
        assert!(order.worker_trace().is_none());
        assert!(order.execution_plan().is_err());
        sender.return_data_worker = Some(pin("return-data"));
        sender.ed25519_worker = Some(pin("ed25519"));
        sender.validate(&template)?;
        assert_eq!(
            sender.default_observers().next_back(),
            sender.loader_worker.as_ref()
        );
        order.trace_sender = Some(sender.clone());
        assert!(order.worker_trace().is_none());
        assert!(order.execution_plan().is_err());
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        for prior in sender.observers().filter(|p| **p != observer) {
            let mut changed = sender.clone();
            changed.turbine_loader_worker.as_mut().unwrap().worker.path = prior.worker.path.clone();
            assert!(changed.validate(&template).is_err());
            let mut changed = sender.clone();
            changed
                .turbine_loader_worker
                .as_mut()
                .unwrap()
                .worker
                .sha256 = prior.worker.sha256.clone();
            assert!(changed.validate(&template).is_err());
        }
        Ok(())
    }

    #[test]
    fn turbine_return_data_requires_the_exact_isolated_e294_loader_control() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = TraceSender::TURBINE_EPOCH;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let control = pin("turbine-loader");
        let experiment = pin("turbine-return-data");
        let enroll = |sender: TraceSender| {
            sender.with_turbine_return_data_worker(
                &template,
                experiment.worker.clone(),
                experiment.source_revision.clone(),
            )
        };
        let sender = order.trace_sender.as_mut().unwrap();
        sender.loader_worker = None;
        sender.turbine_worker = Some(pin("turbine"));
        assert_eq!(
            enroll(sender.clone()).unwrap_err().to_string(),
            "missing turbine loader observer"
        );
        sender.turbine_loader_worker = Some(control.clone());
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("turbine_return_data_worker"));
        let prior: Order = serde_json::from_str(&raw)?;
        assert_eq!(prior.digest()?, sha(&raw));
        assert_eq!(prior.execution_plan()?.worker, control.worker);

        let sender = order.trace_sender.as_mut().unwrap();
        sender.turbine_return_data_worker = Some(experiment.clone());
        sender.validate(&template)?;
        assert_eq!(
            enroll(sender.clone()).unwrap_err().to_string(),
            "turbine return-data worker already enrolled"
        );
        assert_eq!(sender.observers().next_back(), Some(&experiment));
        assert_eq!(
            sender.default_observers().next_back(),
            sender.elf_worker.as_ref()
        );
        assert_eq!(order.plan, prior.plan);
        assert_ne!(order.digest()?, prior.digest()?);
        assert_eq!(order.worker_trace(), Some(&experiment));
        assert_eq!(order.execution_plan()?.worker, experiment.worker);
        let mut restored = order.clone();
        restored
            .trace_sender
            .as_mut()
            .unwrap()
            .turbine_return_data_worker = None;
        assert_eq!(serde_json::to_string(&restored)?, raw);

        let reject = |invalid: &Order| {
            assert!(invalid.worker_trace().is_none());
            assert!(invalid.execution_plan().is_err());
        };
        for epoch in [265, 290, 293, 295, 296, 300] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            reject(&wrong);
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(295);
        reject(&tail);
        for edit in [
            |s: &mut TraceSender| s.turbine_loader_worker = None,
            |s: &mut TraceSender| s.turbine_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.turbine_return_data_worker
                    .as_mut()
                    .unwrap()
                    .base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.turbine_return_data_worker
                    .as_mut()
                    .unwrap()
                    .source_revision = "X".repeat(40)
            },
        ] {
            let mut invalid = order.clone();
            let grant = invalid.trace_sender.as_mut().unwrap();
            edit(grant);
            assert!(grant.validate(&template).is_err());
            reject(&invalid);
        }

        // Independent observers may coexist on a release and on production
        // orders. Each experiment needs its own projected diagnostic order.
        order.trace_sender.as_mut().unwrap().loader_worker = Some(pin("loader"));
        reject(&order);
        order.trace_sender.as_mut().unwrap().return_data_worker = Some(pin("return-data"));
        reject(&order);
        order.trace_sender.as_mut().unwrap().ed25519_worker = Some(pin("ed25519"));
        order.trace_sender.as_ref().unwrap().validate(&template)?;
        reject(&order);
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        let sender = order.trace_sender.unwrap();
        for prior in sender.observers().filter(|p| **p != experiment) {
            let mut changed = sender.clone();
            let observer = changed.turbine_return_data_worker.as_mut().unwrap();
            observer.worker.path = prior.worker.path.clone();
            assert!(changed.validate(&template).is_err());
            let mut changed = sender.clone();
            let observer = changed.turbine_return_data_worker.as_mut().unwrap();
            observer.worker.sha256 = prior.worker.sha256.clone();
            assert!(changed.validate(&template).is_err());
        }
        Ok(())
    }

    #[test]
    fn turbine_ed25519_extends_only_the_e294_attempt_one_return_data_control() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = TraceSender::TURBINE_EPOCH;
        order.attempt = 1;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let observer = pin("turbine-ed25519");
        let enroll = |sender: TraceSender| {
            sender.with_turbine_ed25519_worker(
                &template,
                observer.worker.clone(),
                observer.source_revision.clone(),
            )
        };
        let sender = order.trace_sender.as_mut().unwrap();
        sender.loader_worker = None;
        sender.turbine_worker = Some(pin("turbine"));
        sender.turbine_loader_worker = Some(pin("turbine-loader"));
        assert_eq!(
            enroll(sender.clone()).unwrap_err().to_string(),
            "missing turbine return-data observer"
        );
        sender.turbine_return_data_worker = Some(pin("turbine-return-data"));
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("turbine_ed25519_worker"));
        let prior: Order = serde_json::from_str(&raw)?;
        assert_eq!(prior.digest()?, sha(&raw));
        assert_eq!(
            prior.execution_plan()?.worker,
            pin("turbine-return-data").worker
        );

        let sender = order.trace_sender.as_mut().unwrap();
        sender.turbine_ed25519_worker = Some(observer.clone());
        sender.validate(&template)?;
        assert_eq!(
            enroll(sender.clone()).unwrap_err().to_string(),
            "turbine Ed25519 worker already enrolled"
        );
        assert_eq!(sender.observers().next_back(), Some(&observer));
        assert_eq!(
            sender.default_observers().next_back(),
            sender.elf_worker.as_ref()
        );
        assert_eq!(order.plan, prior.plan);
        assert_ne!(order.digest()?, prior.digest()?);
        assert_eq!(order.worker_trace(), Some(&observer));
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        let mut restored = order.clone();
        restored
            .trace_sender
            .as_mut()
            .unwrap()
            .turbine_ed25519_worker = None;
        assert_eq!(serde_json::to_string(&restored)?, raw);

        let reject = |invalid: &Order| {
            assert!(invalid.worker_trace().is_none());
            assert!(invalid.execution_plan().is_err());
        };
        for epoch in [273, 281, 282, 290, 293, 295, 298] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            reject(&wrong);
        }
        for attempt in [0, 2] {
            let mut wrong = order.clone();
            wrong.attempt = attempt;
            reject(&wrong);
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(295);
        reject(&tail);
        for edit in [
            |s: &mut TraceSender| s.turbine_return_data_worker = None,
            |s: &mut TraceSender| s.turbine_loader_worker = None,
            |s: &mut TraceSender| s.turbine_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.turbine_ed25519_worker
                    .as_mut()
                    .unwrap()
                    .base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.turbine_ed25519_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut invalid = order.clone();
            let grant = invalid.trace_sender.as_mut().unwrap();
            edit(grant);
            assert!(grant.validate(&template).is_err());
            reject(&invalid);
        }
        order.trace_sender.as_mut().unwrap().loader_worker = Some(pin("loader"));
        reject(&order);
        let sender = order.trace_sender.as_mut().unwrap();
        sender.return_data_worker = Some(pin("return-data"));
        sender.ed25519_worker = Some(pin("ed25519"));
        sender.ed25519_only_worker = Some(pin("ed25519-only"));
        sender.opening_273 = true;
        sender.validate(&template)?;
        for prior in sender.observers_before_turbine_ed25519() {
            let mut changed = sender.clone();
            changed.turbine_ed25519_worker.as_mut().unwrap().worker.path =
                prior.worker.path.clone();
            assert!(changed.validate(&template).is_err());
            let mut changed = sender.clone();
            changed
                .turbine_ed25519_worker
                .as_mut()
                .unwrap()
                .worker
                .sha256 = prior.worker.sha256.clone();
            assert!(changed.validate(&template).is_err());
        }
        reject(&order);
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        Ok(())
    }

    #[test]
    fn return_data_requires_an_explicit_isolated_loader_or_vm_upgrade() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        let mut grant = order.trace_sender.clone().unwrap();
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let old = serde_json::to_string(&order)?;
        assert!(!old.contains("return_data_worker"));
        let old_order = serde_json::from_str::<Order>(&old)?;
        assert_eq!(old_order.digest()?, sha(&old));
        assert_eq!(old_order.execution_plan()?.worker, pin("loader").worker);

        let observer = pin("return-data");
        let enroll = |sender: TraceSender| {
            sender.with_return_data_worker(
                &template,
                observer.worker.clone(),
                observer.source_revision.clone(),
            )
        };
        let mut missing = grant.clone();
        missing.loader_worker = None;
        assert_eq!(
            enroll(missing).unwrap_err().to_string(),
            "missing loader observer"
        );
        grant.return_data_worker = Some(observer.clone());
        grant.validate(&template)?;
        assert_eq!(
            enroll(grant.clone()).unwrap_err().to_string(),
            "return-data worker already enrolled"
        );
        order.trace_sender = Some(grant.clone());
        assert_ne!(old_order.digest()?, order.digest()?);
        assert_eq!(order.worker_trace(), Some(&observer));
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        assert_eq!(order.plan.worker, base);
        assert_eq!(
            grant.default_observers().next_back(),
            grant.loader_worker.as_ref()
        );
        for epoch in [281, 290, 298] {
            let mut deployment = order.clone();
            deployment.plan.epoch = epoch;
            assert_eq!(deployment.execution_plan()?.worker, observer.worker);
            let mut tail = deployment.clone();
            tail.plan.private_tail = Some(epoch + 1);
            assert!(tail.execution_plan().is_err());
            deployment.action = Action::Replay;
            assert_eq!(deployment.execution_plan()?.worker, base);
        }
        for epoch in [280, 282, 289, 291, 294, 296, 297, 299, 300] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            assert!(wrong.worker_trace().is_none());
            assert!(wrong.execution_plan().is_err());
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(296);
        assert!(tail.worker_trace().is_none());
        assert!(tail.execution_plan().is_err());
        let mut missing = order.clone();
        missing.trace_sender.as_mut().unwrap().loader_worker = None;
        assert!(missing.worker_trace().is_none());
        assert!(missing.execution_plan().is_err());

        grant.turbine_worker = Some(pin("turbine"));
        grant.validate(&template)?;
        order.trace_sender = Some(grant.clone());
        assert!(order.worker_trace().is_none());
        assert!(order.execution_plan().is_err());
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        for prior in grant.observers().filter(|p| **p != observer) {
            let mut changed = grant.clone();
            changed.return_data_worker.as_mut().unwrap().worker.path = prior.worker.path.clone();
            assert!(changed.validate(&template).is_err());
            let mut changed = grant.clone();
            changed.return_data_worker.as_mut().unwrap().worker.sha256 =
                prior.worker.sha256.clone();
            assert!(changed.validate(&template).is_err());
        }
        for edit in [
            |s: &mut TraceSender| s.loader_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| {
                s.return_data_worker.as_mut().unwrap().base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.return_data_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut changed = grant.clone();
            edit(&mut changed);
            assert!(changed.validate(&template).is_err());
            assert!(changed.verify_plan(&order.plan).is_err());
        }
        Ok(())
    }

    #[test]
    fn opening273_requires_its_own_explicit_grant_and_never_changes_production() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        order.plan.epoch = 273;
        let mut grant = order.trace_sender.take().unwrap();
        grant.return_data_worker = Some(pin("return-data"));
        assert!(grant.clone().with_opening_273(&template).is_err());
        grant.ed25519_worker = Some(pin("ed25519"));
        let original = serde_json::to_string(&grant)?;
        assert!(!original.contains("opening_273"));
        order.trace_sender = Some(serde_json::from_str(&original)?);
        assert!(order.execution_plan().is_err());
        grant.opening_273 = true;
        grant.validate(&template)?;
        assert!(grant.clone().with_opening_273(&template).is_err());
        order.trace_sender = Some(grant.clone());
        assert_eq!(order.execution_plan()?.worker, pin("ed25519").worker);
        order.plan.private_tail = Some(274);
        assert!(order.execution_plan().is_err());
        order.plan.private_tail = None;
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        grant.opening_273 = false;
        assert_eq!(serde_json::to_string(&grant)?, original);
        Ok(())
    }

    #[test]
    fn ed25519_281_requires_an_explicit_attempt_one_order_and_retains_the_control() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = 281;
        order.attempt = 1;
        let base = order.plan.worker.clone();
        let control = observer_pin(tmp.path(), &base, "return-data");
        let observer = observer_pin(tmp.path(), &base, "ed25519");
        let mut grant = order.trace_sender.clone().unwrap();
        grant.return_data_worker = Some(control.clone());
        assert!(grant.clone().with_ed25519_281(&template).is_err());
        order.trace_sender = Some(grant.clone());
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("ed25519_281"));
        let prior: Order = serde_json::from_str(&raw)?;
        assert_eq!(prior.digest()?, sha(&raw));
        assert_eq!(prior.execution_plan()?.worker, control.worker);

        let reject = |invalid: &Order| {
            assert!(invalid.worker_trace().is_none());
            assert!(invalid.execution_plan().is_err());
        };
        grant.ed25519_worker = Some(observer.clone());
        order.trace_sender = Some(grant.clone());
        reject(&order);
        grant.ed25519_281 = true;
        grant.validate(&template)?;
        assert!(grant.clone().with_ed25519_281(&template).is_err());
        order.trace_sender = Some(grant);
        assert_eq!(order.plan, prior.plan);
        assert_ne!(order.digest()?, prior.digest()?);
        assert_eq!(order.worker_trace(), Some(&observer));
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        let mut restored = order.clone();
        let sender = restored.trace_sender.as_mut().unwrap();
        sender.ed25519_281 = false;
        sender.ed25519_worker = None;
        assert_eq!(serde_json::to_string(&restored)?, raw);

        for epoch in [273, 280, 282, 290, 294, 295, 298] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            reject(&wrong);
        }
        for attempt in [0, 2] {
            let mut wrong = order.clone();
            wrong.attempt = attempt;
            reject(&wrong);
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(282);
        reject(&tail);
        for edit in [
            |s: &mut TraceSender| s.ed25519_worker = None,
            |s: &mut TraceSender| s.return_data_worker = None,
            |s: &mut TraceSender| s.loader_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.ed25519_worker.as_mut().unwrap().base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.return_data_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut invalid = order.clone();
            let broken = invalid.trace_sender.as_mut().unwrap();
            edit(broken);
            assert!(broken.validate(&template).is_err());
            reject(&invalid);
        }
        Ok(())
    }

    #[test]
    fn ed25519_281_shares_a_release_but_never_selects_a_sibling_or_production_worker() -> Result<()>
    {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = 281;
        order.attempt = 1;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let mut grant = order.trace_sender.take().unwrap();
        grant.return_data_worker = Some(pin("return-data"));
        grant.ed25519_worker = Some(pin("combined"));
        grant.ed25519_281 = true;
        let reject = |sender: &TraceSender| -> Result<()> {
            sender.validate(&template)?;
            let mut mixed = order.clone();
            mixed.trace_sender = Some(sender.clone());
            assert!(mixed.worker_trace().is_none());
            assert!(mixed.execution_plan().is_err());
            Ok(())
        };
        grant.opening_273 = true;
        reject(&grant)?;
        grant.opening_273 = false;
        grant.ed25519_only_worker = Some(pin("ed25519-only"));
        reject(&grant)?;
        grant.ed25519_only_worker = None;
        grant.turbine_worker = Some(pin("turbine"));
        reject(&grant)?;
        grant.turbine_loader_worker = Some(pin("turbine-loader"));
        grant.turbine_return_data_worker = Some(pin("turbine-return-data"));
        grant.turbine_ed25519_worker = Some(pin("turbine-ed25519"));
        grant.ed25519_only_worker = Some(pin("ed25519-only"));
        grant.opening_273 = true;
        reject(&grant)?;

        order.action = Action::Replay;
        order.trace_sender = Some(grant);
        let raw = serde_json::to_string(&order)?;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        assert_eq!(serde_json::to_string(&order)?, raw);
        let mut previous = order.clone();
        previous.trace_sender.as_mut().unwrap().ed25519_281 = false;
        let old = serde_json::to_string(&previous)?;
        assert!(!old.contains("ed25519_281"));
        assert_eq!(serde_json::from_str::<Order>(&old)?.digest()?, sha(&old));
        assert_ne!(order.digest()?, previous.digest()?);
        Ok(())
    }

    #[test]
    fn ed25519_extends_only_the_isolated_e295_return_data_order() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let control = pin("return-data");
        let observer = pin("ed25519");
        let enroll = |sender: TraceSender| {
            sender.with_ed25519_worker(
                &template,
                observer.worker.clone(),
                observer.source_revision.clone(),
            )
        };
        let mut grant = order.trace_sender.take().unwrap();
        assert_eq!(
            enroll(grant.clone()).unwrap_err().to_string(),
            "missing return-data observer"
        );
        grant.return_data_worker = Some(control.clone());
        order.trace_sender = Some(grant.clone());
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("ed25519_worker"));
        let prior: Order = serde_json::from_str(&raw)?;
        assert_eq!(prior.digest()?, sha(&raw));
        assert_eq!(prior.execution_plan()?.worker, control.worker);

        grant.ed25519_worker = Some(observer.clone());
        grant.validate(&template)?;
        assert_eq!(
            enroll(grant.clone()).unwrap_err().to_string(),
            "Ed25519 worker already enrolled"
        );
        assert_eq!(
            grant.default_observers().next_back(),
            grant.loader_worker.as_ref()
        );
        order.trace_sender = Some(grant.clone());
        assert_ne!(prior.digest()?, order.digest()?);
        assert_eq!(order.plan, prior.plan);
        assert_eq!(order.worker_trace(), Some(&observer));
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        for epoch in [265, 266, 273, 290, 294, 296, 300] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            assert!(wrong.worker_trace().is_none());
            assert!(wrong.execution_plan().is_err());
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(296);
        assert!(tail.worker_trace().is_none());
        assert!(tail.execution_plan().is_err());
        for edit in [
            |s: &mut TraceSender| s.return_data_worker = None,
            |s: &mut TraceSender| s.loader_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| {
                s.ed25519_worker.as_mut().unwrap().base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.ed25519_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut changed = grant.clone();
            edit(&mut changed);
            assert!(changed.validate(&template).is_err());
            assert!(changed.verify_plan(&order.plan).is_err());
            let mut invalid = order.clone();
            invalid.trace_sender = Some(changed);
            assert!(invalid.worker_trace().is_none());
            assert!(invalid.execution_plan().is_err());
        }
        grant.turbine_worker = Some(pin("turbine"));
        grant.validate(&template)?;
        order.trace_sender = Some(grant.clone());
        assert!(order.worker_trace().is_none());
        assert!(order.execution_plan().is_err());
        order.action = Action::Replay;
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        for prior in grant.observers().filter(|p| **p != observer) {
            let mut changed = grant.clone();
            changed.ed25519_worker.as_mut().unwrap().worker.path = prior.worker.path.clone();
            assert!(changed.validate(&template).is_err());
            let mut changed = grant.clone();
            changed.ed25519_worker.as_mut().unwrap().worker.sha256 = prior.worker.sha256.clone();
            assert!(changed.validate(&template).is_err());
        }
        Ok(())
    }

    #[test]
    fn ed25519_only_extends_the_passive_e282_control_for_attempt_one() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = 282;
        order.attempt = 1;
        let raw = serde_json::to_string(&order)?;
        assert!(!raw.contains("ed25519_only_worker"));
        let control: Order = serde_json::from_str(&raw)?;
        assert_eq!(control.digest()?, sha(&raw));
        let base = order.plan.worker.clone();
        let observer = observer_pin(tmp.path(), &base, "ed25519-only");
        let enroll = |s: TraceSender| {
            s.with_ed25519_only_worker(
                &template,
                observer.worker.clone(),
                observer.source_revision.clone(),
            )
        };
        let grant = order.trace_sender.as_mut().unwrap();
        let mut missing = grant.clone();
        missing.loader_worker = None;
        assert_eq!(
            enroll(missing).unwrap_err().to_string(),
            "missing loader observer"
        );
        grant.ed25519_only_worker = Some(observer.clone());
        grant.validate(&template)?;
        assert_eq!(
            enroll(grant.clone()).unwrap_err().to_string(),
            "Ed25519-only worker already enrolled"
        );
        assert_eq!(
            grant.default_observers().next_back(),
            control.worker_trace()
        );
        assert_eq!(order.worker_trace(), Some(&observer));
        assert_eq!(order.execution_plan()?.worker, observer.worker);
        assert_eq!(order.plan, control.plan);
        assert_ne!(order.digest()?, control.digest()?);
        let mut restored = order.clone();
        restored.trace_sender.as_mut().unwrap().ed25519_only_worker = None;
        assert_eq!(serde_json::to_string(&restored)?, raw);

        let reject = |invalid: &Order| {
            assert!(invalid.worker_trace().is_none());
            assert!(invalid.execution_plan().is_err());
        };
        for epoch in [273, 281, 283, 290, 294, 295, 298] {
            let mut wrong = order.clone();
            wrong.plan.epoch = epoch;
            reject(&wrong);
        }
        for attempt in [0, 2] {
            let mut wrong = order.clone();
            wrong.attempt = attempt;
            reject(&wrong);
        }
        let mut tail = order.clone();
        tail.plan.private_tail = Some(283);
        reject(&tail);
        for edit in [
            |s: &mut TraceSender| s.loader_worker = None,
            |s: &mut TraceSender| s.elf_worker = None,
            |s: &mut TraceSender| s.freeze_worker = None,
            |s: &mut TraceSender| s.boundary_worker = None,
            |s: &mut TraceSender| s.worker_trace = None,
            |s: &mut TraceSender| s.opening_273 = true,
            |s: &mut TraceSender| {
                s.ed25519_only_worker.as_mut().unwrap().base_worker_sha256 = sha("other")
            },
            |s: &mut TraceSender| {
                s.ed25519_only_worker.as_mut().unwrap().source_revision = "X".repeat(40)
            },
        ] {
            let mut invalid = order.clone();
            let sender = invalid.trace_sender.as_mut().unwrap();
            edit(sender);
            assert!(sender.validate(&template).is_err());
            reject(&invalid);
        }
        Ok(())
    }

    #[test]
    fn ed25519_only_shares_a_release_but_never_an_order_with_sibling_experiments() -> Result<()> {
        let (tmp, mut order, template) = loader_diagnostic()?;
        order.plan.epoch = TraceSender::ED25519_ONLY_EPOCH;
        order.attempt = 1;
        let base = order.plan.worker.clone();
        let pin = |name: &str| observer_pin(tmp.path(), &base, name);
        let observer = pin("ed25519-only");
        let mut grant = order.trace_sender.take().unwrap();
        grant.ed25519_only_worker = Some(observer.clone());
        let reject = |grant: &TraceSender| -> Result<()> {
            grant.validate(&template)?;
            let mut mixed = order.clone();
            mixed.trace_sender = Some(grant.clone());
            assert!(mixed.worker_trace().is_none());
            assert!(mixed.execution_plan().is_err());
            Ok(())
        };
        grant.turbine_worker = Some(pin("turbine"));
        reject(&grant)?;
        grant.turbine_worker = None;
        grant.return_data_worker = Some(pin("return-data"));
        reject(&grant)?;
        grant.ed25519_worker = Some(pin("combined"));
        grant.opening_273 = true;
        grant.turbine_worker = Some(pin("turbine"));
        grant.turbine_loader_worker = Some(pin("turbine-loader"));
        grant.turbine_return_data_worker = Some(pin("turbine-return-data"));
        grant.turbine_ed25519_worker = Some(pin("turbine-ed25519"));
        reject(&grant)?;
        for prior in grant.observers().filter(|p| **p != observer) {
            let mut changed = grant.clone();
            let new = changed.ed25519_only_worker.as_mut().unwrap();
            new.worker.path = prior.worker.path.clone();
            assert!(changed.validate(&template).is_err());
            let mut changed = grant.clone();
            let new = changed.ed25519_only_worker.as_mut().unwrap();
            new.worker.sha256 = prior.worker.sha256.clone();
            assert!(changed.validate(&template).is_err());
        }
        order.action = Action::Replay;
        order.trace_sender = Some(grant);
        assert!(order.worker_trace().is_none());
        assert_eq!(order.execution_plan()?.worker, base);
        Ok(())
    }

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
            worker_repairs: Default::default(),
            worker_trace: None,
            boundary_worker: None,
            freeze_worker: None,
            elf_worker: None,
            turbine_worker: None,
            loader_worker: None,
            return_data_worker: None,
            ed25519_worker: None,
            opening_273: false,
            ed25519_281: false,
            turbine_loader_worker: None,
            turbine_return_data_worker: None,
            ed25519_only_worker: None,
            turbine_ed25519_worker: None,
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
