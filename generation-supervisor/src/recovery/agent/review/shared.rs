//! Two independent syntax-checked proposals can use the same completed
//! worker checks. A recipient can only verify a release, never publish it.
use super::*;
use crate::r2::Observation;

impl Review {
    pub(in crate::recovery) fn shared_key(&self, n: u64) -> Option<String> {
        let pin = |s: &str, n| crate::repair::digest(s, n) && s.bytes().any(|b| b != b'0');
        if !self.repairs_worker()
            || !self.focus.for_epoch(n)
            || !pin(&self.base, 40)
            || !pin(&self.original, 64)
            || !pin(&self.expected, 64)
            || self.expected == self.original
            || self.correction.is_some()
            || self
                .intent
                .as_ref()
                .is_some_and(|i| !i.unchanged(&self.expected))
            || self
                .state
                .get("candidate_sha256")
                .is_some_and(|v| *v != self.expected)
            || self
                .state
                .get("proposal_sha256")
                .is_some_and(|v| *v != self.expected)
            || validate_advice(&self.advice).is_err()
            || self.advice.original.trim().is_empty()
            || self.advice.replacement.trim().is_empty()
            || self.advice.original == self.advice.replacement
        {
            return None;
        }
        Some(sha(serde_json::to_vec(&(
            &self.base,
            self.focus,
            &self.original,
            &self.expected,
        ))
        .ok()?))
    }

    // The merge task keeps an exact copy of the last edit for retries.
    // Only an unchanged edit can still use the proposing lane's ballot.
    pub(in crate::recovery) fn original_check(&self) -> Self {
        let mut copy = self.clone();
        if self.correction.as_ref().is_some_and(|c| {
            c.original == self.advice.original && c.replacement == self.advice.replacement
        }) {
            copy.correction = None;
        }
        copy
    }

    pub(super) fn independent(&self) -> bool {
        self.intent.is_none()
            && self.checks_started.is_none()
            && self.correction.is_none()
            && self.correction_base.is_none()
    }

    pub(super) fn adopted(&self) -> bool {
        self.shared_proof.is_some() || self.state.get("shared_from").is_some()
    }

    fn adoption_digest(&self, n: u64, raw: &[u8]) -> Option<String> {
        self.adoption_pin(n, &sha(raw))
    }

    fn adoption_pin(&self, n: u64, commit: &str) -> Option<String> {
        Some(sha(serde_json::to_vec(&(
            n,
            self.shared_key(n)?,
            &self.advice,
            &self.state,
            commit,
        ))
        .ok()?))
    }

    pub(in crate::recovery) fn commit_pin(&self) -> Option<String> {
        Some(sha(self.intent.as_ref()?.merge_bytes()))
    }

    pub(in crate::recovery) fn confirm_retained(
        &self,
        n: u64,
        source: u64,
        mut state: Value,
        commit: &str,
    ) -> Option<Self> {
        if !self.independent()
            || n == source
            || !self.focus.for_epoch(source)
            || !crate::repair::digest(commit, 64)
            || state["status"] != "merged"
            || state["candidate_sha256"] != self.expected
            || state["proposal_sha256"] != self.expected
            || state["merge"] != state["remote_tip"]
            || state.get("shared_from").is_some()
        {
            return None;
        }
        state["shared_from"] = json!(source);
        let mut receiver = self.clone();
        receiver.state = state;
        receiver.shared_proof = Some(receiver.adoption_pin(n, commit)?);
        if self.adopted() {
            if self.shared_proof != receiver.shared_proof || self.state != receiver.state {
                return None;
            }
        } else if self.state != json!({"status":"planned"}) {
            return None;
        }
        Some(receiver)
    }

    pub(super) fn valid_adoption(&self, n: u64, raw: &[u8]) -> bool {
        self.independent()
            && self.state["shared_from"]
                .as_u64()
                .is_some_and(|other| n != other && self.focus.for_epoch(other))
            && self.shared_proof.is_some()
            && self.shared_proof == self.adoption_digest(n, raw)
    }

    pub(in crate::recovery) fn shared_merge(
        &self,
        n: u64,
        source: &Review,
        source_epoch: u64,
        inventory: &[Observation],
    ) -> Result<Option<Review>> {
        if n == source_epoch
            || !self.independent()
            || self.adopted()
            || self.state != json!({"status":"planned"})
            || source.adopted()
            || source.state["status"] != "merged"
            || !source.checks_started.is_some_and(|t| t > 0)
        {
            return Ok(None);
        }
        let (Some(key), Some(intent), Some(row)) = (
            self.shared_key(n),
            source.intent.as_ref(),
            inventory.first(),
        ) else {
            return Ok(None);
        };
        let mut epochs = std::collections::BTreeSet::new();
        if source.shared_key(source_epoch).as_ref() != Some(&key)
            || source.correction_base.as_deref() != Some(intent.parent())
            || intent
                .shared_receipt(
                    source_epoch,
                    &self.base,
                    self.focus.source().0,
                    &self.expected,
                    &source.state,
                )
                .is_err()
            || inventory
                .iter()
                .any(|r| r.destination != row.destination || !epochs.insert(r.pair.epoch))
            || !intent.samples_current(inventory)?
        {
            return Ok(None);
        }
        let mut receiver = self.clone();
        receiver.state = source.state.clone();
        receiver.state["shared_from"] = json!(source_epoch);
        receiver.shared_proof = Some(
            receiver
                .adoption_digest(n, intent.merge_bytes())
                .context("shared review")?,
        );
        Ok(Some(receiver))
    }
}

// The artifact is derived from the exact Git tree checked in Gate::finish.
// An adopted proposal can never become the source of a later rollout.
impl Review {
    pub(in crate::recovery) fn qualified(
        &self,
        n: u64,
        policy: &crate::engine::WorkerPolicy,
        parents: &std::collections::BTreeMap<String, String>,
        root: &Path,
        rows: &[Observation],
    ) -> Result<Option<crate::replay::Bound>> {
        let Some(intent) = self.intent.as_ref() else {
            return Ok(None);
        };
        let Some(build) = intent.qualification() else {
            return Ok(None);
        };
        if self.adopted()
            || self.shared_key(n).is_none()
            || self.state["status"] != "merged"
            || self.state["remote_tip"] != self.state["merge"]
            || !policy.allows(n, crate::state::now())
            || self.base != policy.base_revision
            || (intent.parent() != self.base
                && !parents
                    .get(intent.parent())
                    .is_some_and(|digest| build["previous_build"] == *digest))
            || build["policy"] != policy.digest()?
        {
            return Ok(None);
        }
        intent.shared_receipt(
            n,
            &self.base,
            self.focus.source().0,
            &self.expected,
            &self.state,
        )?;
        if !intent.samples_current(rows)? {
            return Ok(None);
        }
        let tree = build["tree"].as_str().context("missing tree")?;
        let image = crate::replay::Bound {
            path: merge_tests::release_path(root, tree),
            sha256: build["sha256"]
                .as_str()
                .context("missing worker pin")?
                .into(),
        };
        image.validate()?;
        ensure!(
            image.sha256 != policy.base_worker_sha256,
            "unchanged worker"
        );
        Ok(Some(image))
    }

    // Save the checked sample and build identities on the receiving ticket.
    // It never gets the donor's edit, conversation or write intent.
    pub(in crate::recovery) fn build_proof(&self) -> Option<Value> {
        let intent = self.intent.as_ref()?;
        let build = intent.qualification()?;
        (self.state["remote_tip"] == self.state["merge"]).then(|| {
            json!({
                "image":build,"samples":intent.sample_proof(),
            })
        })
    }

    pub(in crate::recovery) fn enrolled_build(
        &self,
        n: u64,
        root: &Path,
        policy: &crate::engine::WorkerPolicy,
        proof: &Value,
        rows: &[Observation],
        enrolled: &crate::replay::WorkerRepair,
    ) -> Result<bool> {
        let image = &proof["image"];
        let Some(tree) = image["tree"].as_str() else {
            return Ok(false);
        };
        Ok(self.adopted()
            && self.independent()
            && self.shared_proof.is_some()
            && self.shared_key(n).is_some()
            && self.base == policy.base_revision
            && self.state["merge"] == enrolled.source_revision
            && self.state["tree"] == tree
            && image["policy"] == policy.digest()?
            && enrolled.base_worker_sha256 == policy.base_worker_sha256
            && image["sha256"] == enrolled.worker.sha256
            && enrolled.worker.path == merge_tests::release_path(root, tree)
            && pull::current_pairs(&proof["samples"], rows)?)
    }

    pub(in crate::recovery) fn same_release(&self, n: u64, other: &Review, source: u64) -> bool {
        let Some(intent) = other.intent.as_ref() else {
            return false;
        };
        if n == source {
            return self.intent.is_some() && self.state == other.state;
        }
        self.state["shared_from"] == source
            && self.state["merge"] == other.state["merge"]
            && self.state["receipt"] == other.state["receipt"]
            && self.valid_adoption(n, intent.merge_bytes())
            && self.shared_key(n).is_some()
            && self.shared_key(n) == other.shared_key(source)
    }
}

#[cfg(test)]
pub(in crate::recovery) mod tests {
    use super::*;

    fn planned() -> Review {
        Review {
            base: "1".repeat(40),
            focus: Focus::Worker18,
            advice: Advice {
                summary: "Original finding".into(),
                next: "Check runtime".into(),
                original: "old()".into(),
                replacement: "new()".into(),
            },
            original: sha("old()"),
            expected: sha("new()"),
            state: json!({"status":"planned"}),
            checks_started: None,
            correction: None,
            correction_base: None,
            intent: None,
            shared_proof: None,
        }
    }

    fn inventory() -> [Observation; 3] {
        [201u64, 230, 298].map(|n| {
            let mut row = samples::tests::row(n);
            let archive = row.pair.archive.as_mut().unwrap();
            archive.etag = format!("etag-{n}");
            archive.length = 4400;
            row.pair.checksum.as_mut().unwrap().bytes =
                crate::r2::checksum_bytes(n, &sha(n.to_string())).unwrap();
            row
        })
    }

    // Rebuild even the digests and commit messages for each invalid suite.
    fn donor(alter: impl FnOnce(&mut pull::Tested)) -> Result<Review> {
        let mut d = planned();
        d.advice.summary = "Independent review".into();
        let file = d.focus.source().0;
        let (target, worker) = merge_tests::worker_receipt(file).unwrap();
        let tip = "2".repeat(40);
        let tree = "3".repeat(40);
        let head = "4".repeat(40);
        let merge = "5".repeat(40);
        let mut proof = pull::tests::samples();
        proof["validator_sha256"] = json!(sha(samples::VALIDATOR));
        let mut plan = pull::Tested {
            epoch: 274,
            source: d.base.clone(),
            tip: tip.clone(),
            file: file.into(),
            proposal_sha256: d.expected.clone(),
            edit: d.advice.clone(),
            candidate_sha256: d.expected.clone(),
            tree: tree.clone(),
            samples: proof,
            reviewer: Uuid::new_v4().to_string(),
            rounds: 1,
            checks: json!({"status":"passed","target":target,"historical_worker":worker,
                "archive_regression":true,"offline":true,"permanent_fix_review":true,
                "unit":format!("gs-check-{}.service",Uuid::new_v4().simple()),"tree":tree,"elapsed_ms":1000}),
        };
        alter(&mut plan);
        let tip = plan.tip.clone();
        let receipt = sha(serde_json::to_vec(&plan)?);
        let meta = "author Local\ncommitter Local\n\n";
        let h = format!(
            "tree {tree}\nparent {tip}\n{meta}Repair epoch {} in {}\n",
            plan.epoch, plan.file
        );
        let m = format!(
            "tree {tree}\nparent {tip}\nparent {head}\n{meta}Merge epoch {} repair into account-updates\n\nLocal validation {receipt}\n",
            plan.epoch
        );
        d.checks_started = Some(100);
        d.correction_base = Some(tip);
        d.state = json!({"status":"merged","remote_tip":merge,"merge":merge,"head":head,"tree":tree,
            "proposal_sha256":plan.proposal_sha256,"candidate_sha256":plan.candidate_sha256,"receipt":receipt});
        d.intent = Some(serde_json::from_value(
            json!({"plan":plan,"head":{"raw":h,"id":head},"merge":{"raw":m,"id":merge}}),
        )?);
        Ok(d)
    }

    pub(in crate::recovery) fn qualified_fixture(
        policy: &crate::engine::WorkerPolicy,
    ) -> Result<(Review, Vec<Observation>)> {
        let d = donor(|p| {
            p.tip = p.source.clone();
            p.checks["qualified_worker"] = json!({"policy":policy.digest().unwrap(),"tree":p.tree,"sha256":sha("worker repaired")});
        })?;
        let samples = inventory();
        let rows = (201..=300)
            .map(|n| {
                samples
                    .iter()
                    .find(|r| r.pair.epoch == n)
                    .cloned()
                    .unwrap_or_else(|| {
                        let mut row = samples::tests::row(n);
                        row.pair.archive = None;
                        row.pair.checksum = None;
                        row
                    })
            })
            .collect();
        Ok((d, rows))
    }

    #[test]
    fn later_worker_needs_the_exact_previously_adopted_parent() -> Result<()> {
        let policy = crate::engine::WorkerPolicy {
            first: 274,
            only_epochs: None,
            allow_retired_comparisons: false,
            allow_landed_workers: false,
            last: 295,
            base_revision: "1".repeat(40),
            base_worker_sha256: sha("original"),
            valid_until: crate::state::now() + 100,
        };
        let prev = sha("enrolled");
        let next = donor(|p| {
            p.checks["qualified_worker"] = json!({"policy":policy.digest().unwrap(),"tree":p.tree,
                "sha256":sha("new worker"), "previous_build":prev});
        })?;
        let parents = |rev: &str, digest: &str| {
            std::collections::BTreeMap::from([(rev.to_owned(), digest.to_owned())])
        };
        let base = std::path::Path::new("/private");
        let check = |p| next.qualified(274, &policy, &p, base, &inventory());
        assert!(check(Default::default())?.is_none());
        assert!(check(parents(&"2".repeat(40), &sha("unrelated")))?.is_none());
        assert!(check(parents(&"7".repeat(40), &prev))?.is_none());
        assert!(check(parents(&"2".repeat(40), &prev))?.is_some());
        Ok(())
    }

    #[test]
    fn retries_never_qualify_a_revised_edit_or_an_unadopted_parent() {
        let mut a = planned();
        let initial = a.shared_key(274).unwrap();
        a.correction = Some(a.advice.clone());
        assert_eq!(a.original_check().shared_key(274), Some(initial));
        a.correction.as_mut().unwrap().replacement = "another_fix()".into();
        assert!(a.original_check().shared_key(274).is_none());
        let mut build = BuildPolicy {
            policy: crate::engine::WorkerPolicy {
                first: 274,
                only_epochs: None,
                allow_retired_comparisons: false,
                allow_landed_workers: false,
                last: 295,
                base_revision: a.base.clone(),
                base_worker_sha256: sha("original"),
                valid_until: crate::state::now() + 100,
            },
            parents: Default::default(),
            awaiting: ["2".repeat(40)].into(),
        };
        assert!(build.waiting(&"2".repeat(40)));
        assert!(!build.waiting(&a.base));
        assert!(!build.waiting(&"7".repeat(40)));
        build.parents.insert("2".repeat(40), sha("retained"));
        assert!(!build.waiting(&"2".repeat(40)));
    }

    #[test]
    fn key_requires_the_same_focus_runtime_and_complete_edit() {
        let a = planned();
        let key = a.shared_key(274).unwrap();
        let mut b = a.clone();
        b.advice.summary = "Different finding".into();
        b.advice.next = "Different proposal text".into();
        assert_eq!(b.shared_key(290).unwrap(), key);
        assert!(b.shared_key(232).is_none());
        b.focus = Focus::Transition18;
        assert_ne!(b.shared_key(290).unwrap(), key);
        b.focus = Focus::Worker16;
        assert!(b.shared_key(232).is_some());
        for f in [Focus::Reader, Focus::Recorder, Focus::Checkpoint] {
            b.focus = f;
            assert!(b.shared_key(290).is_none());
        }
        for value in [
            "A".repeat(64),
            "0".repeat(64),
            "x".repeat(64),
            a.original.clone(),
        ] {
            b = a.clone();
            b.expected = value;
            assert!(b.shared_key(290).is_none());
        }
        b = a.clone();
        b.base = "0".repeat(40);
        assert!(b.shared_key(290).is_none());
        b = a.clone();
        b.original = sha("different");
        assert_ne!(b.shared_key(290).unwrap(), key);
        b = a.clone();
        b.advice.replacement.clear();
        assert!(b.shared_key(290).is_none());
    }

    #[test]
    fn recipient_keeps_own_consent_and_cannot_poll_or_republish() -> Result<()> {
        let d = donor(|_| {})?;
        let r = planned();
        let rows = inventory();
        let adopted = r.shared_merge(290, &d, 274, &rows)?.unwrap();
        let raw = d.intent.as_ref().unwrap().merge_bytes();
        assert_eq!(adopted.advice.summary, r.advice.summary);
        assert_ne!(adopted.advice.summary, d.advice.summary);
        assert_eq!(adopted.state["receipt"], d.state["receipt"]);
        assert_eq!(adopted.state["merge"], d.state["merge"]);
        assert!(adopted.intent.is_none() && adopted.valid_adoption(290, raw));
        assert!(!adopted.valid_adoption(290, b"another receipt"));
        let mut saved: Review = serde_json::from_slice(&serde_json::to_vec(&adopted)?)?;
        saved.start_checks();
        assert!(!saved.needs_checks() && !saved.within_budget());
        assert!(saved.valid_adoption(290, raw) && !saved.valid_adoption(274, raw));
        assert!(saved.shared_merge(290, &d, 274, &rows)?.is_none());
        assert!(r.shared_merge(274, &saved, 290, &rows)?.is_none());
        for field in [
            "receipt",
            "tree",
            "shared_from",
            "candidate_sha256",
            "merge",
            "already_present",
        ] {
            let mut changed = saved.clone();
            changed.state[field] = json!(true);
            assert!(!changed.valid_adoption(290, raw));
        }
        saved.shared_proof = None;
        assert!(!saved.needs_checks() && !saved.valid_adoption(290, raw));
        Ok(())
    }

    #[test]
    fn stale_competing_or_already_started_reviews_cannot_be_joined() -> Result<()> {
        let r = planned();
        let d = donor(|_| {})?;
        let rows = inventory();
        assert!(r.shared_merge(274, &d, 274, &rows)?.is_none());
        assert!(r.shared_merge(290, &d, 275, &rows)?.is_none());
        for change in 0..8 {
            let mut x = r.clone();
            match change {
                0 => x.start_checks(),
                1 => x.state = json!({"status":"waiting_inventory"}),
                2 => x.correction = Some(r.advice.clone()),
                3 => x.correction_base = d.correction_base.clone(),
                4 => x.intent = d.intent.clone(),
                5 => x.original = sha("different"),
                6 => x.expected = sha("another"),
                _ => x.base = "9".repeat(40),
            }
            assert!(x.shared_merge(290, &d, 274, &rows)?.is_none());
        }
        for field in [
            "receipt",
            "merge",
            "head",
            "tree",
            "status",
            "already_present",
            "remote_tip",
            "intent",
        ] {
            let mut other = d.clone();
            other.state[field] = Value::Null;
            assert!(r.shared_merge(290, &other, 274, &rows)?.is_none());
        }
        let mut legacy = d.clone();
        legacy.intent = None;
        assert!(r.shared_merge(290, &legacy, 274, &rows)?.is_none());
        Ok(())
    }

    #[test]
    fn only_exact_tested_runtime_and_positive_checks_may_be_reused() -> Result<()> {
        let r = planned();
        let rows = inventory();
        for change in 0..15 {
            let d = donor(|p| match change {
                0 => p.checks["offline"] = json!(false),
                1 => p.checks["archive_regression"] = json!(false),
                2 => p.checks["permanent_fix_review"] = Value::Null,
                3 => p.checks["target"] = json!("modern"),
                4 => p.checks["historical_worker"]["stdio"] = json!(false),
                5 => p.checks["status"] = json!("pending"),
                6 => p.checks["tree"] = json!("a".repeat(40)),
                7 => p.epoch = 290,
                8 => p.file = Focus::Worker16.source().0.into(),
                9 => p.rounds = 4,
                10 => p.source = "6".repeat(40),
                11 => p.candidate_sha256 = sha("corrected"),
                12 => p.proposal_sha256 = sha("other"),
                13 => p.samples["validator_sha256"] = json!(sha("old")),
                _ => p.samples["samples"][0]["ranges"][3]["bytes"] = json!(12),
            })?;
            if matches!(change, 11 | 12) {
                assert!(d.shared_key(274).is_none());
            }
            assert!(
                r.shared_merge(290, &d, 274, &rows)?.is_none(),
                "case {change}"
            );
        }
        Ok(())
    }

    #[test]
    fn all_three_current_pairs_must_still_match() -> Result<()> {
        let r = planned();
        let d = donor(|_| {})?;
        let rows = inventory();
        assert!(r.shared_merge(290, &d, 274, &rows[..2])?.is_none());
        for change in 0..5 {
            let mut changed = rows.to_vec();
            match change {
                0 => changed[0].pair.archive.as_mut().unwrap().etag = "new".into(),
                1 => changed[1].pair.archive.as_mut().unwrap().length += 1,
                2 => {
                    changed[2].pair.checksum.as_mut().unwrap().bytes =
                        crate::r2::checksum_bytes(298, &sha("new"))?
                }
                3 => changed.push(rows[2].clone()),
                _ => changed[1].destination.account = "a".repeat(32),
            }
            assert!(r.shared_merge(290, &d, 274, &changed)?.is_none());
        }
        Ok(())
    }
}
