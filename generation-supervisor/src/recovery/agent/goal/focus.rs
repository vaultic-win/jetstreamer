//! Repair targets are a closed list of production excerpts, not paths provided
//! by the model. Each historical target is tied to the failed order's runtime.
use super::*;

#[derive(Copy, Clone, PartialEq, Eq)]
enum Scope {
    Common,
    Historical,
    V16,
    V18,
}

macro_rules! targets {
    ($( $(#[$attr:meta])* $name:ident: $scope:ident, $file:expr, $anchor:literal;)+) => {
        #[derive(Debug, Copy, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
        #[serde(rename_all = "snake_case")]
        pub(crate) enum Focus { $( $(#[$attr])* $name,)+ }

        impl Focus {
            pub(crate) const ALL: &'static [Self] = &[$(Self::$name,)+];

            pub(in crate::recovery) fn source(self) -> (&'static str, &'static str) {
                match self { $(Self::$name => ($file, $anchor),)+ }
            }

            fn scope(self) -> Scope {
                match self { $(Self::$name => Scope::$scope,)+ }
            }
        }
    };
}

macro_rules! old {
    ($version:literal,$suffix:literal) => {
        concat!("historical-runtime/", $version, "/", $suffix)
    };
}

const BANK16: &str = old!("v1_6_20", "vendor/solana-runtime-1.6.20/src/bank.rs");
const BANK18: &str = old!("v1_8_11", "vendor/solana-runtime-1.8.11/src/bank.rs");
const LOADER16: &str = old!(
    "v1_6_20",
    "vendor/solana-bpf-loader-program-1.6.20/src/lib.rs"
);
const LOADER18: &str = old!(
    "v1_8_11",
    "vendor/solana-bpf-loader-program-1.8.11/src/lib.rs"
);

const SYSCALLS16: &str = old!(
    "v1_6_20",
    "vendor/solana-bpf-loader-program-1.6.20/src/syscalls.rs"
);
const SYSCALLS18: &str = old!(
    "v1_8_11",
    "vendor/solana-bpf-loader-program-1.8.11/src/syscalls.rs"
);

targets! {
    #[default]
    Replay: Common, "jetstreamer-node/src/historical_replay.rs", "fn process_ready_batch";
    Exchange: Common, "jetstreamer-node/src/historical.rs", "fn exchange(";
    Response: Common, "jetstreamer-node/src/historical.rs", "fn recv_ipc_response";
    Reader: Common, "jetstreamer-firehose/src/firehose.rs", "fn ";
    Delivery: Common, "jetstreamer-r2/src/supervised.rs", "fn commit_lock";
    Guard: Common, "generation-supervisor/src/repair/incident.rs", "fn replay_incident";
    Recorder: Historical, "jetstreamer-horizon/src/message_instructions.rs", "pub fn push(";
    Checkpoint: Historical, "jetstreamer-node/src/historical_replay.rs", "fn checkpoint_current(";
    Worker16: V16, old!("v1_6_20","worker/src/runtime.rs"), "fn process_entries_with";
    Transition16: V16, old!("v1_6_20","worker/src/runtime.rs"), "fn advance_to(";
    SlotHashes16: V16, BANK16, "fn update_slot_hashes(";
    Freeze16: V16, BANK16, "pub fn freeze(&self)";
    BankHash16: V16, BANK16, "fn hash_internal_state(";
    RecentBlockhashes16: V16, BANK16, "fn update_recent_blockhashes_locked(";
    Activation16: V16, BANK16, "fn compute_active_feature_set(";
    Message16: V16, old!("v1_6_20","vendor/solana-runtime-1.6.20/src/message_processor.rs"), "pub fn create_message(";
    Loader16: V16, LOADER16, "pub fn create_and_cache_executor(";
    Finalize16: V16, LOADER16, "fn process_loader_instruction(";
    Syscalls16: V16, SYSCALLS16, "pub fn register_syscalls(";
    Invoke16: V16, SYSCALLS16, "fn get_translated_accounts<";
    InvokeRust16: V16, SYSCALLS16, "pub struct SyscallInvokeSignedRust";
    InvokeC16: V16, SYSCALLS16, "pub struct SyscallInvokeSignedC";
    Worker18: V18, old!("v1_8_11","worker/src/runtime.rs"), "fn process_entries_with";
    Transition18: V18, old!("v1_8_11","worker/src/runtime.rs"), "fn advance_to(";
    SlotHashes18: V18, BANK18, "fn update_slot_hashes(";
    Freeze18: V18, BANK18, "pub fn freeze(&self)";
    BankHash18: V18, BANK18, "fn hash_internal_state(";
    RecentBlockhashes18: V18, BANK18, "fn update_recent_blockhashes_locked(";
    Activation18: V18, BANK18, "fn compute_active_feature_set(";
    FeatureAccounts18: V18, BANK18, "pub fn feature_account_id(";
    Message18: V18, old!("v1_8_11","vendor/solana-runtime-1.8.11/src/message_processor.rs"), "pub fn create_message(";
    Loader18: V18, LOADER18, "pub fn create_executor(";
    Finalize18: V18, LOADER18, "fn process_loader_instruction(";
    Syscalls18: V18, SYSCALLS18, "pub fn register_syscalls(";
    Invoke18: V18, SYSCALLS18, "fn get_translated_accounts<";
    InvokeRust18: V18, SYSCALLS18, "pub struct SyscallInvokeSignedRust";
    InvokeC18: V18, SYSCALLS18, "pub struct SyscallInvokeSignedC";
}

impl Focus {
    pub(in crate::recovery) fn replay_target(self) -> bool {
        self.scope() != Scope::Common
    }

    pub(in crate::recovery) fn for_epoch(self, epoch: u64) -> bool {
        let runtime = crate::replay::runtime(epoch).ok();
        match self.scope() {
            Scope::Common => true,
            Scope::Historical => runtime.is_some_and(|r| r.starts_with("solana-v")),
            Scope::V16 => runtime == Some("solana-v1.6.20"),
            Scope::V18 => runtime == Some("solana-v1.8.11"),
        }
    }

    pub(in crate::recovery) fn available(self, epoch: u64, request: &Value) -> bool {
        self.scope() == Scope::Common
            || (self.for_epoch(epoch)
                && request["epoch"] == epoch
                && request["incident"]["epoch"] == epoch
                && request["incident"]["reader_sha256"].is_null()
                && request["runtime_selection"]["runtime"].as_str()
                    == crate::replay::runtime(epoch).ok()
                && source_allowed(&request["incident"]))
    }

    pub(in crate::recovery) fn snippet(self, src: &str) -> Result<&str> {
        let (_, anchor) = self.source();
        if self.scope() == Scope::Common {
            return excerpt(src, anchor);
        }
        let pos = src
            .find(anchor)
            .context("repair target missing from this revision")?;
        let snippet = excerpt(src, anchor)?;
        ensure!(snippet.contains(anchor), "repair target out of bounds");
        // Never offer a neighboring test module as the edit target.
        let offset = snippet.find(anchor).context("source anchor")?;
        let limit = src[pos..]
            .find("\n#[cfg(test)]")
            .map_or(snippet.len(), |n| (n + offset).min(snippet.len()));
        Ok(&snippet[..limit])
    }

    pub(super) fn choices(n: u64, request: &Value) -> Vec<Self> {
        Self::ALL
            .iter()
            .copied()
            .filter(|f| f.available(n, request))
            .collect()
    }

    pub(super) fn worker18(self) -> bool {
        self.scope() == Scope::V18
    }

    // Offer a small number of relevant alternatives if a blocked turn asks
    // for an excerpt already examined. Never grant a retry from a symptom.
    pub(in crate::recovery) fn related(self) -> &'static [Self] {
        use Focus::*;
        match self {
            SlotHashes16 => &[
                Freeze16,
                BankHash16,
                Transition16,
                RecentBlockhashes16,
                Activation16,
            ],
            SlotHashes18 => &[
                Freeze18,
                BankHash18,
                Transition18,
                RecentBlockhashes18,
                Activation18,
            ],
            FeatureAccounts18 => &[Activation18, Syscalls18, Transition18],
            Loader16 => &[Finalize16, Syscalls16, Activation16],
            Loader18 => &[Finalize18, Syscalls18, FeatureAccounts18],
            Syscalls16 => &[Loader16, Activation16],
            Syscalls18 => &[Loader18, FeatureAccounts18],
            Message16 => &[Invoke16, InvokeRust16, InvokeC16, Syscalls16, Worker16],
            Message18 => &[Invoke18, InvokeRust18, InvokeC18, Syscalls18, Worker18],
            Recorder => &[Checkpoint, Reader, Replay],
            _ => &[],
        }
    }

    pub(in crate::recovery) fn suggested(n: u64, request: &Value) -> Option<Self> {
        let diag = &request["diagnostic_replay"];
        let original = &request["incident"]["diagnostic"]["execution_mismatch"];
        let current = &diag["diagnostic"]["execution_mismatch"];
        let mismatch = if current.is_object() {
            current
        } else {
            original
        };
        let actual = &mismatch["actual"]["Error"]["InstructionError"]["error"];
        let old = crate::replay::runtime(n).ok()? == "solana-v1.6.20";
        let preferred = if diag["state"] == "completed"
            && (diag["return_data_observer"] == true
                || diag["ed25519_observer"] == true
                || diag["ed25519_only_observer"] == true)
        {
            Self::FeatureAccounts18
        } else if actual == "PrivilegeEscalation" || actual == "MissingAccount" {
            if old {
                Self::Message16
            } else {
                Self::Message18
            }
        } else if actual == "InvalidAccountData" {
            if old { Self::Loader16 } else { Self::Loader18 }
        } else if actual == "ProgramFailedToComplete" || actual == "UnsupportedProgramId" {
            if old {
                Self::Syscalls16
            } else {
                Self::Syscalls18
            }
        } else if actual["Custom"] == 2 && mismatch["expected"] == "Success" {
            // A possible vote mismatch. The program must be checked separately.
            if old {
                Self::SlotHashes16
            } else {
                Self::SlotHashes18
            }
        } else if mismatch.is_null()
            && request["incident"]["capture"]["generic_engine_exit"] == true
            && diag["state"] == "completed"
            && diag["base_parent_sha256"].is_string()
            && diag["parent_sha256"].is_string()
            && diag["parent_sha256"] != diag["base_parent_sha256"]
        {
            Self::Recorder
        } else {
            return None;
        };
        preferred.available(n, request).then_some(preferred)
    }
}

// Already-running viewers deserialize the full session (including reviews)
// with just the six original focus names. Keep the broad replay category in
// that field and store its exact target separately. Model inputs and recorded
// replies always use the exact enum. Review also verifies both source hashes.
pub(in crate::recovery) mod stored {
    use super::Focus;
    use serde::{Deserialize, Deserializer, Serialize, Serializer, de::Error};

    #[derive(Serialize, Deserialize)]
    struct Target {
        focus: Focus,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        replay_target: Option<Focus>,
    }

    pub fn serialize<S: Serializer>(focus: &Focus, s: S) -> Result<S::Ok, S::Error> {
        let replay_target = focus.replay_target().then_some(*focus);
        Target {
            focus: if replay_target.is_some() {
                Focus::Replay
            } else {
                *focus
            },
            replay_target,
        }
        .serialize(s)
    }

    pub fn deserialize<'de, D: Deserializer<'de>>(d: D) -> Result<Focus, D::Error> {
        let target = Target::deserialize(d)?;
        match (target.focus, target.replay_target) {
            (Focus::Replay, Some(f)) if f.replay_target() => Ok(f),
            (f, None) if !f.replay_target() => Ok(f),
            _ => Err(D::Error::custom("inconsistent stored replay target")),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use Focus::*;

    fn request(n: u64) -> Value {
        json!({"epoch": n, "incident":{"epoch":n, "class":"unknown","exhausted":null,
            "capture":{"generic_engine_exit":true}},
            "runtime_selection":{"runtime":crate::replay::runtime(n).ok()},
            "diagnostic_replay":{"state":"completed","production":false,
                 "base_parent_sha256":sha("base"),"parent_sha256":sha("trace")}})
    }

    #[test]
    fn only_the_failed_runtime_is_editable() {
        let schema = output_schema();
        assert_eq!(schema["properties"]["focus"]["enum"], json!(Focus::ALL));
        for n in [212, 232, 252, 280, 1000] {
            let options = Focus::choices(n, &request(n));
            assert_eq!(options.contains(&Loader18), n == 280);
            assert_eq!(options.contains(&Invoke18), n == 280);
            assert_eq!(options.contains(&BankHash16), n == 232);
            assert_eq!(options.contains(&Checkpoint), options.contains(&Recorder));
            assert_eq!(options.contains(&Loader16), n == 232);
            assert_eq!(options.contains(&Recorder), matches!(n, 232 | 252 | 280));
            assert!(options.contains(&Guard) && options.contains(&Replay));
            for f in options {
                assert_eq!(serde_json::from_value::<Focus>(json!(f)).unwrap(), f);
                assert!(f.for_epoch(n));
            }
        }
        for bad in [
            json!({"runtime_selection":null}),
            json!({"runtime_selection":{"runtime":"solana-v1.6.20"}}),
            json!({"epoch":281}),
            json!({"incident":{"epoch":281}}),
            json!({"incident":{"epoch":280,"reader_sha256":sha("reader")}}),
            json!({"incident":{"epoch":280,"exhausted":"memory"}}),
            json!({"incident":{"epoch":280,"class":"access"}}),
            json!({"incident":{"epoch":280,"diagnostic":{"stderr_hint":"permission_denied"}}}),
        ] {
            let mut req = request(280);
            req.as_object_mut()
                .unwrap()
                .extend(bad.as_object().unwrap().clone());
            assert!(
                Focus::choices(280, &req)
                    .iter()
                    .all(|f| f.scope() == Scope::Common)
            );
        }
        assert!(serde_json::from_value::<Focus>(json!("../../build.rs")).is_err());
    }

    #[test]
    fn eight_repair_leads_follow_observed_evidence() {
        for (n, lead) in [
            (232, SlotHashes16),
            (273, FeatureAccounts18),
            (274, Recorder),
            (280, Loader18),
            (290, FeatureAccounts18),
            (295, FeatureAccounts18),
            (298, FeatureAccounts18),
            (300, Message18),
        ] {
            let mut req = request(n);
            let diag = &mut req["diagnostic_replay"];
            match n {
                232 | 280 | 300 => {
                    let error = match n {
                        232 => json!({"Custom":2}),
                        280 => json!("InvalidAccountData"),
                        _ => json!("PrivilegeEscalation"),
                    };
                    let expected = if n == 300 {
                        json!({"Error":{"InstructionError":{"error":"MissingAccount"}}})
                    } else {
                        json!("Success")
                    };
                    diag["state"] = json!("failed");
                    diag["diagnostic"] = json!({"execution_mismatch":{"expected":expected,"actual":{"Error":{"InstructionError":{"error":error}}}}});
                }
                274 => (),
                _ => {
                    diag["return_data_observer"] = json!(true);
                    diag["ed25519_observer"] = json!(matches!(n, 273 | 295));
                }
            }
            assert_eq!(Focus::suggested(n, &req), Some(lead));
            for f in lead.related() {
                assert!(f.available(n, &req));
            }
            req["runtime_selection"] = Value::Null;
            assert_eq!(Focus::suggested(n, &req), None);
        }
    }

    fn related_snippets(n: u64, lead: Focus) -> Result<Vec<String>> {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
        lead.related()
            .iter()
            .map(|&f| {
                assert!(f.available(n, &request(n)));
                let src = fs::read_to_string(root.join(f.source().0))?;
                Ok(f.snippet(&src)?.to_owned())
            })
            .collect()
    }

    // The syscall registration and freeze excerpts alone omit the paths
    // that actually check inner privileges and compute the frozen hash.
    #[test]
    fn blocked_turns_can_reach_the_implementation_in_the_failed_runtime() -> Result<()> {
        for (n, message, hashes) in [
            (300, Message18, SlotHashes18),
            (232, Message16, SlotHashes16),
        ] {
            let cpi = related_snippets(n, message)?;
            for handler in [
                "pub struct SyscallInvokeSignedRust",
                "pub struct SyscallInvokeSignedC",
            ] {
                assert!(
                    cpi.iter().any(|s| s.contains(handler)),
                    "missing {handler} for {n}"
                );
            }
            let steps = [
                "syscall.translate_instruction(",
                "syscall.translate_signers(",
                "MessageProcessor::create_message(",
                "syscall.translate_accounts(",
                "MessageProcessor::process_cross_program_instruction(",
            ];
            assert!(
                cpi.iter()
                    .any(|s| steps.iter().all(|step| s.contains(step))),
                "shared CPI checks for {n}"
            );
            let bank = related_snippets(n, hashes)?;
            assert!(bank.iter().any(|s| s.contains("fn hash_internal_state(")));
            assert!(
                bank.iter()
                    .any(|s| s.contains("fn update_recent_blockhashes_locked("))
            );
        }
        let parent = related_snippets(274, Recorder)?;
        assert!(
            parent.iter().any(
                |s| s.contains("fn checkpoint_current(") && s.contains("fn verify_checkpoint(")
            )
        );
        Ok(())
    }

    #[test]
    fn every_target_has_a_disclosable_production_excerpt() -> Result<()> {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
        for &f in Focus::ALL {
            let (file, anchor) = f.source();
            let src = fs::read_to_string(root.join(file))?;
            let snippet = f.snippet(&src).with_context(|| format!("{f:?}"))?;
            assert!(
                src.len() <= 1 << 20 && snippet.len() <= 24000 && snippet.contains(anchor),
                "{f:?}"
            );
            assert!(input::allowed(
                &json!({"source_excerpt":snippet}).to_string()
            ));
            if f.scope() != Scope::Common {
                assert!(f.snippet("fn placeholder() {}").is_err());
                let synthetic = format!("{}\n#[cfg(test)]\nmod tests {{}}", anchor);
                assert_eq!(f.snippet(&synthetic)?, anchor);
            }
        }
        Ok(())
    }

    #[test]
    fn a_blocked_investigation_can_submit_a_worker_fix_without_a_grant() -> Result<()> {
        let focus = FeatureAccounts18;
        let (file, anchor) = focus.source();
        let question = json!({"available_focus":Focus::choices(290,&request(290)),
            "source_allowed":true,"goal_status":"blocked","retry_basis":null});
        let mut answer = json!({"outcome":"request_more_time","focus":focus,"basis":"",
            "restart_stage":false,"advice":{"summary":"Feature lookup","next":"Check both keys",
            "original":"legacy_key", "replacement":"canonical_key"}});
        // Larger than the generic subprocess output bound. Keep line lengths
        // representative of vendored Rust so clipping stays on a line boundary.
        let src = format!("{}\n{}\nlegacy_key", "// worker\n".repeat(57500), anchor);
        assert!(src.len() > 512 * 1024);
        let decision = disposition(&answer.to_string(), &question)?;
        let candidate = check(&decision.advice, &src, focus.snippet(&src)?)?.unwrap();
        assert!(candidate.ends_with("canonical_key"));
        let reply = Reply {
            thread: Uuid::new_v4(),
            decision,
            revision: "a".repeat(40),
            file: file.into(),
            comments: vec![],
            check: "syntax_checked".into(),
            source_sha256: sha(src),
            candidate_sha256: Some(sha(candidate)),
            goal_status: "blocked".into(),
        };
        let review = review::Review::new(focus, &reply).unwrap();
        let value = serde_json::to_value(&review)?;
        assert_eq!(value["focus"], "replay");
        assert_eq!(value["replay_target"], json!(focus));
        assert!(serde_json::from_value::<review::Review>(value)?.repairs_worker());
        assert!(review::Review::new(Loader16, &reply).is_none());
        answer["focus"] = json!(Worker16);
        assert!(disposition(&answer.to_string(), &question).is_err());
        answer["focus"] = json!(focus);
        answer["outcome"] = json!("resolved_retry");
        answer["basis"] = json!(sha("unearned"));
        assert!(disposition(&answer.to_string(), &question).is_err());
        Ok(())
    }
}
