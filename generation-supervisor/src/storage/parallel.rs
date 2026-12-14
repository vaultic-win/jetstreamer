//! Run independent scratch requests. Only the caller records journal updates.
use super::ScratchBackend;
use anyhow::{Context, Result, anyhow};
use std::{
    panic::{AssertUnwindSafe, catch_unwind},
    thread,
};

use super::archive::BATCH as MAX_TRANSFERS;

/// Finish every request and keep errors at the corresponding input positions.
/// Never retry a failed request here. Its remote outcome may be unknown.
pub(super) fn transfer<T: Send, R: Send>(
    backend: &dyn ScratchBackend,
    items: Vec<T>,
    work: impl Fn(&dyn ScratchBackend, T) -> Result<R> + Sync,
) -> Vec<Result<R>> {
    let Some(shared) = backend.parallel() else {
        return items
            .into_iter()
            .map(|item| {
                catch_unwind(AssertUnwindSafe(|| work(backend, item)))
                    .unwrap_or_else(|_| Err(anyhow!("scratch transfer worker panicked")))
            })
            .collect();
    };

    let mut results = Vec::with_capacity(items.len());
    let mut items = items.into_iter();
    let work = &work;
    thread::scope(|scope| {
        for _ in 0..items.len().div_ceil(MAX_TRANSFERS) {
            let workers = items
                .by_ref()
                .take(MAX_TRANSFERS)
                .map(|item| {
                    thread::Builder::new()
                        .spawn_scoped(scope, move || work(shared, item))
                        .context("scratch transfer worker unavailable")
                })
                .collect::<Vec<_>>();
            for worker in workers {
                results.push(worker.and_then(|handle| {
                    handle
                        .join()
                        .unwrap_or_else(|_| Err(anyhow!("scratch transfer worker panicked")))
                }));
            }
        }
    });
    results
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::storage::{Download, Object, Removal, ScratchScope, tests::Backend};
    use std::{
        sync::{Condvar, Mutex},
        time::Duration,
    };

    struct Shared;
    impl ScratchBackend for Shared {
        fn parallel(&self) -> Option<&(dyn ScratchBackend + Sync)> {
            Some(self)
        }
        fn scope(&self) -> &ScratchScope {
            unreachable!()
        }
        fn authenticate_owner(&self) -> Result<()> {
            unreachable!()
        }
        fn fetch(&self, _: &Object) -> Result<Option<Download>> {
            unreachable!()
        }
        fn put_if_absent(&self, _: &Object, _: &[u8]) -> Result<String> {
            unreachable!()
        }
        fn cleanup_authority(&self) -> Result<String> {
            unreachable!()
        }
        fn remove_restored(&self, _: Removal<'_>) -> Result<()> {
            unreachable!()
        }
    }

    #[test]
    fn four_requests_overlap_and_return_in_input_order() -> Result<()> {
        // Complete each group in reverse. Bound the wait so a serial regression
        // fails the test instead of hanging the test runner.
        let progress = Mutex::new((0, Vec::new()));
        let changed = Condvar::new();
        let results = transfer(&Shared, (0..8).collect(), |_, i: usize| {
            let mut state = progress.lock().unwrap();
            state.0 += 1;
            changed.notify_all();
            let group_end = (i / 4 + 1) * 4;
            let (mut state, _) = changed
                .wait_timeout_while(state, Duration::from_secs(5), |(started, finished)| {
                    *started < group_end || finished.len() < group_end - 1 - i % 4
                })
                .unwrap();
            anyhow::ensure!(state.0 == group_end, "wrong number of concurrent requests");
            state.1.push(i);
            changed.notify_all();
            Ok(i)
        });
        assert_eq!(
            results.into_iter().collect::<Result<Vec<_>>>()?,
            (0..8).collect::<Vec<_>>()
        );
        assert_eq!(progress.into_inner().unwrap().1, [3, 2, 1, 0, 7, 6, 5, 4]);
        Ok(())
    }

    #[test]
    fn failures_keep_their_positions_and_do_not_drop_other_results() {
        let serial = Backend::new();
        for backend in [&Shared as &dyn ScratchBackend, &serial] {
            let results = transfer(backend, vec![0, 1, 2, 3], |_, i| match i {
                1 => anyhow::bail!("read failed"),
                2 => panic!("worker failed"),
                _ => Ok(i),
            });
            assert_eq!(results.len(), 4);
            assert_eq!(results[0].as_ref().unwrap(), &0);
            assert_eq!(results[1].as_ref().unwrap_err().to_string(), "read failed");
            assert!(
                results[2]
                    .as_ref()
                    .unwrap_err()
                    .to_string()
                    .contains("panicked")
            );
            assert_eq!(results[3].as_ref().unwrap(), &3);
        }
    }

    #[test]
    fn non_sync_backend_runs_on_the_callers_thread() -> Result<()> {
        let backend = Backend::new();
        let caller = thread::current().id();
        let items = ["first".to_owned(), "second".to_owned()];
        let results = transfer(
            &backend,
            items.iter().collect::<Vec<_>>(),
            |backend, item| {
                assert_eq!(thread::current().id(), caller);
                backend.authenticate_owner()?;
                Ok(item.as_str())
            },
        );
        assert_eq!(
            results.into_iter().collect::<Result<Vec<_>>>()?,
            ["first", "second"]
        );
        assert!(transfer(&backend, Vec::<()>::new(), |_, ()| Ok(())).is_empty());
        Ok(())
    }
}
