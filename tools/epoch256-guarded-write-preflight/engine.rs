//! Only this state machine may invoke the SDK adapter. No upload-part or finish API exists.
use crate::policy::{Fault, Result, valid_upload_id};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Key {
    Archive,
    Sidecar,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Aborted {
    Acknowledged,
    AlreadyAbsent,
}

pub trait Remote {
    async fn missing(&mut self, key: Key) -> Result<()>;
    async fn create(&mut self) -> Result<String>;
    async fn abort(&mut self, own_id: &str) -> Result<Aborted>;
}
pub trait Journal {
    // Must be exclusive and fsynced before the sole create attempt. An existing intent blocks it.
    fn intent(&mut self) -> Result<()>;
    fn own_id(&mut self, id: &str) -> Result<()>;
    fn aborted(&mut self, id: &str, result: Aborted) -> Result<()>;
    fn finished(&mut self, recovery: bool) -> Result<()>;
}

pub async fn probe<R: Remote, J: Journal>(remote: &mut R, journal: &mut J) -> Result<()> {
    remote.missing(Key::Archive).await?;
    remote.missing(Key::Sidecar).await?;
    journal.intent()?;
    // Deliberately no retry, catch-and-create, list, resume-create or second create branch.
    let id = remote.create().await?;
    if !valid_upload_id(&id) {
        return Err(Fault("create-invalid-id-unresolved"));
    }
    // Even a journal write failure attempts the exact in-memory ID's abort once.
    // Neither a failed journal nor a failed abort can produce successful proof.
    let durable = journal.own_id(&id);
    let aborted = remote.abort(&id).await;
    durable?;
    let aborted = aborted?;
    journal.aborted(&id, aborted)?;
    remote.missing(Key::Archive).await?;
    remote.missing(Key::Sidecar).await?;
    journal.finished(false)
}

pub async fn recover<R: Remote, J: Journal>(
    remote: &mut R,
    journal: &mut J,
    own_id: &str,
) -> Result<()> {
    if !valid_upload_id(own_id) {
        return Err(Fault("recovery-invalid-id"));
    }
    // Cleanup must remain possible if an object later appeared. Abort the exact
    // durably bound ID first; failed postconditions still forbid acceptance.
    let aborted = remote.abort(own_id).await?;
    journal.aborted(own_id, aborted)?;
    remote.missing(Key::Archive).await?;
    remote.missing(Key::Sidecar).await?;
    journal.finished(true)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{cell::RefCell, collections::VecDeque, rc::Rc};
    type Events = Rc<RefCell<Vec<&'static str>>>;
    struct Store {
        events: Events,
        missing_results: VecDeque<Result<()>>,
        create_result: Result<String>,
        abort_result: Result<Aborted>,
        ids: Vec<String>,
    }
    struct Log {
        events: Events,
        fail: Option<&'static str>,
    }
    impl Store {
        fn new(events: &Events) -> Self {
            Self {
                events: events.clone(),
                missing_results: VecDeque::new(),
                create_result: Ok("only-owned-id".into()),
                abort_result: Ok(Aborted::Acknowledged),
                ids: vec![],
            }
        }
    }
    impl Remote for Store {
        async fn missing(&mut self, key: Key) -> Result<()> {
            self.events.borrow_mut().push(match key {
                Key::Archive => "head-archive",
                Key::Sidecar => "head-sidecar",
            });
            self.missing_results.pop_front().unwrap_or(Ok(()))
        }
        async fn create(&mut self) -> Result<String> {
            self.events.borrow_mut().push("create-once");
            self.create_result.clone()
        }
        async fn abort(&mut self, id: &str) -> Result<Aborted> {
            self.events.borrow_mut().push("abort-own");
            self.ids.push(id.into());
            self.abort_result
        }
    }
    impl Log {
        fn event(&self, name: &'static str) -> Result<()> {
            self.events.borrow_mut().push(name);
            if self.fail == Some(name) {
                Err(Fault("injected-write-failure"))
            } else {
                Ok(())
            }
        }
    }
    impl Journal for Log {
        fn intent(&mut self) -> Result<()> {
            self.event("durable-intent")
        }
        fn own_id(&mut self, _: &str) -> Result<()> {
            self.event("durable-own-id")
        }
        fn aborted(&mut self, _: &str, _: Aborted) -> Result<()> {
            self.event("durable-abort")
        }
        fn finished(&mut self, recovery: bool) -> Result<()> {
            self.event(if recovery {
                "recovery-result"
            } else {
                "probe-result"
            })
        }
    }
    fn run<F: std::future::Future>(future: F) -> F::Output {
        tokio::runtime::Builder::new_current_thread()
            .build()
            .unwrap()
            .block_on(future)
    }
    #[test]
    fn probe_has_exact_missing_create_journal_abort_missing_order() {
        let events = Events::default();
        let mut s = Store::new(&events);
        let mut j = Log {
            events: events.clone(),
            fail: None,
        };
        assert_eq!(run(probe(&mut s, &mut j)), Ok(()));
        assert_eq!(
            &*events.borrow(),
            &[
                "head-archive",
                "head-sidecar",
                "durable-intent",
                "create-once",
                "durable-own-id",
                "abort-own",
                "durable-abort",
                "head-archive",
                "head-sidecar",
                "probe-result"
            ]
        );
        assert_eq!(s.ids, vec!["only-owned-id"]);
    }
    #[test]
    fn either_existing_or_unreadable_key_prevents_all_mutation() {
        for results in [
            vec![Err(Fault("present"))],
            vec![Ok(()), Err(Fault("denied"))],
        ] {
            let events = Events::default();
            let mut s = Store::new(&events);
            s.missing_results = results.into();
            let mut j = Log {
                events: events.clone(),
                fail: None,
            };
            assert!(run(probe(&mut s, &mut j)).is_err());
            assert!(!events.borrow().contains(&"create-once"));
            assert!(!events.borrow().contains(&"abort-own"));
        }
    }
    #[test]
    fn existing_intent_prevents_create() {
        let events = Events::default();
        let mut s = Store::new(&events);
        let mut j = Log {
            events: events.clone(),
            fail: Some("durable-intent"),
        };
        assert!(run(probe(&mut s, &mut j)).is_err());
        assert!(!events.borrow().contains(&"create-once"));
    }
    #[test]
    fn denied_or_uncertain_create_is_never_retried_and_has_no_abort_id() {
        for code in ["create-access-denied", "create-transport-uncertain"] {
            let events = Events::default();
            let mut s = Store::new(&events);
            s.create_result = Err(Fault(code));
            let mut j = Log {
                events: events.clone(),
                fail: None,
            };
            assert!(run(probe(&mut s, &mut j)).is_err());
            assert_eq!(
                events
                    .borrow()
                    .iter()
                    .filter(|s| **s == "create-once")
                    .count(),
                1
            );
            assert!(!events.borrow().contains(&"abort-own"));
            assert!(!events.borrow().contains(&"probe-result"));
        }
    }
    #[test]
    fn failed_id_journal_still_aborts_memory_id_and_never_accepts() {
        let events = Events::default();
        let mut s = Store::new(&events);
        let mut j = Log {
            events: events.clone(),
            fail: Some("durable-own-id"),
        };
        assert!(run(probe(&mut s, &mut j)).is_err());
        assert_eq!(s.ids, vec!["only-owned-id"]);
        assert!(!events.borrow().contains(&"probe-result"));
    }
    #[test]
    fn abort_failure_leaves_durable_id_and_no_acceptance() {
        let events = Events::default();
        let mut s = Store::new(&events);
        s.abort_result = Err(Fault("abort-access-denied"));
        let mut j = Log {
            events: events.clone(),
            fail: None,
        };
        assert!(run(probe(&mut s, &mut j)).is_err());
        assert!(events.borrow().contains(&"durable-own-id"));
        assert!(!events.borrow().contains(&"durable-abort"));
        assert!(!events.borrow().contains(&"probe-result"));
    }
    #[test]
    fn post_head_failure_and_abort_journal_failure_never_accept() {
        for fail in [None, Some("durable-abort")] {
            let events = Events::default();
            let mut s = Store::new(&events);
            s.missing_results = vec![Ok(()), Ok(()), Err(Fault("post-present"))].into();
            let mut j = Log {
                events: events.clone(),
                fail,
            };
            assert!(run(probe(&mut s, &mut j)).is_err());
            assert!(!events.borrow().contains(&"probe-result"));
        }
    }
    #[test]
    fn recovery_has_no_create_and_only_uses_supplied_durable_id() {
        for result in [Aborted::Acknowledged, Aborted::AlreadyAbsent] {
            let events = Events::default();
            let mut s = Store::new(&events);
            s.abort_result = Ok(result);
            let mut j = Log {
                events: events.clone(),
                fail: None,
            };
            assert_eq!(run(recover(&mut s, &mut j, "journal-id")), Ok(()));
            assert_eq!(
                &*events.borrow(),
                &[
                    "abort-own",
                    "durable-abort",
                    "head-archive",
                    "head-sidecar",
                    "recovery-result"
                ]
            );
            assert_eq!(s.ids, vec!["journal-id"]);
        }
    }
}
