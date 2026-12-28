//! Private observations only. These never determine progress or admit work.
use super::{Bank, TransactionScheduler};
use serde::Serialize;
use std::{io::Write, sync::atomic::Ordering::Relaxed};

#[derive(Clone, Copy, Serialize, Debug)]
pub(super) struct Queue {
    slots: usize,
    head: u64,
    highest: u64,
}

impl Queue {
    pub(super) fn read(scheduler: &TransactionScheduler) -> Option<Self> {
        // The scheduler can be busy feeding this thread. Never wait on it.
        let state = scheduler.state.try_lock().ok()?;
        Some(Self {
            slots: state.slots.len(),
            head: state.current_slot,
            highest: state.highest_seen_slot,
        })
    }
}

#[derive(Debug, Serialize)]
struct Heap {
    allocated: u64,
    active: u64,
    resident: u64,
    retained: u64,
    metadata: u64,
}

// The replay hosts use the node's existing unprefixed jemalloc. Builds
// without its stats feature report null, never an invented zero.
#[cfg(all(target_os = "linux", target_arch = "x86_64", target_env = "gnu"))]
fn heap() -> Option<Heap> {
    use std::ffi::{CStr, c_char, c_void};
    unsafe extern "C" {
        fn mallctl(
            name: *const c_char,
            old: *mut c_void,
            size: *mut usize,
            new: *mut c_void,
            new_size: usize,
        ) -> i32;
    }
    let mut epoch = 1_u64;
    // SAFETY: epoch accepts a uint64_t write. This requests a stats refresh,
    // without changing the allocator policy.
    let rc = unsafe {
        mallctl(
            c"epoch".as_ptr(),
            std::ptr::null_mut(),
            std::ptr::null_mut(),
            (&raw mut epoch).cast(),
            size_of::<u64>(),
        )
    };
    if rc != 0 {
        return None;
    }
    fn get(name: &CStr) -> Option<u64> {
        let mut out = 0_usize;
        let mut size = size_of::<usize>();
        // SAFETY: all five stats below are size_t reads. The name outlives
        // this call, the two output pointers are valid, and no value is set.
        let rc = unsafe {
            mallctl(
                name.as_ptr(),
                (&raw mut out).cast(),
                &raw mut size,
                std::ptr::null_mut(),
                0,
            )
        };
        (rc == 0 && size == size_of::<usize>()).then_some(out as u64)
    }
    Some(Heap {
        allocated: get(c"stats.allocated")?,
        active: get(c"stats.active")?,
        resident: get(c"stats.resident")?,
        retained: get(c"stats.retained")?,
        metadata: get(c"stats.metadata")?,
    })
}

#[cfg(not(all(target_os = "linux", target_arch = "x86_64", target_env = "gnu")))]
fn heap() -> Option<Heap> {
    None
}

#[derive(Debug, Serialize)]
struct Process {
    rss: u64,
    anon: u64,
    file: u64,
    shmem: u64,
    peak: u64,
}

fn process(status: &str) -> Option<Process> {
    let bytes = |name: &str| {
        let mut words = status
            .lines()
            .find_map(|line| line.strip_prefix(name))?
            .split_whitespace();
        let bytes = words.next()?.parse::<u64>().ok()?.checked_mul(1024)?;
        (words.next() == Some("kB") && words.next().is_none()).then_some(bytes)
    };
    Some(Process {
        rss: bytes("VmRSS:")?,
        anon: bytes("RssAnon:")?,
        file: bytes("RssFile:")?,
        shmem: bytes("RssShmem:")?,
        peak: bytes("VmHWM:")?,
    })
}

#[derive(Debug, Copy, Clone, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Stage {
    Sample,
    BeforeRoot,
    AfterRoot,
    AfterFlush,
    AfterClean,
    AfterShrink,
}

#[derive(Serialize)]
struct Record {
    stage: Stage,
    slot: u64,
    root: u64,
    banks: usize,
    max_flush_root: u64,
    accounts_cache_bytes: u64,
    cache_slots: usize,
    index_entries: Option<usize>,
    index_capacity: Option<usize>,
    tx_count: u64,
    queue: Option<Queue>,
    process: Option<Process>,
    heap: Option<Heap>,
}

fn encode(record: &Record) -> Option<Vec<u8>> {
    let mut line = b"ROOTED_MEMORY_V1 ".to_vec();
    serde_json::to_writer(&mut line, record).ok()?;
    line.push(b'\n');
    (line.len() <= 1024).then_some(line)
}

pub(super) fn emit(bank: &Bank, root: u64, banks: usize, queue: Option<Queue>, stage: Stage) {
    let db = &bank.rc.accounts.accounts_db;
    let cache = &db.accounts_cache;
    // Bins share the same index storage and cumulative stats.
    let index = db
        .accounts_index
        .account_maps
        .first()
        .map(|bin| bin.stats());
    let record = Record {
        stage,
        slot: bank.slot(),
        root,
        banks,
        max_flush_root: cache.fetch_max_flush_root(),
        accounts_cache_bytes: cache.size(),
        cache_slots: cache.num_slots(),
        index_entries: index.map(|s| s.count_in_mem.load(Relaxed)),
        index_capacity: index.map(|s| s.capacity_in_mem.load(Relaxed)),
        tx_count: bank.transaction_count(),
        queue,
        process: std::fs::read_to_string("/proc/self/status")
            .ok()
            .as_deref()
            .and_then(process),
        heap: heap(),
    };
    if let Some(line) = encode(&record) {
        let _ = std::io::stderr().lock().write_all(&line);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rss_is_bytes_and_absence_is_unknown() {
        let input = "VmHWM: 22 kB\nVmRSS: 16 kB\nRssAnon: 9 kB\nRssFile: 6 kB\nRssShmem: 1 kB\n";
        assert_eq!(process(input).unwrap().anon, 9216);
        for bad in [
            "",
            "RssFile: 5",
            "RssFile: 50 MiB",
            "RssFile: 18446744073709551615 kB",
        ] {
            assert!(process(&input.replace("RssFile: 6 kB", bad)).is_none());
        }
    }

    #[test]
    fn single_line_bound_even_for_full_counters() {
        let m = u64::MAX;
        let rec = Record {
            stage: Stage::AfterShrink,
            slot: m,
            root: m,
            banks: usize::MAX,
            max_flush_root: m,
            accounts_cache_bytes: m,
            cache_slots: usize::MAX,
            index_entries: Some(usize::MAX),
            index_capacity: Some(usize::MAX),
            tx_count: m,
            queue: Some(Queue {
                slots: usize::MAX,
                head: m,
                highest: m,
            }),
            process: Some(Process {
                rss: m,
                anon: m,
                file: m,
                shmem: m,
                peak: m,
            }),
            heap: Some(Heap {
                allocated: m,
                active: m,
                resident: m,
                retained: m,
                metadata: m,
            }),
        };
        let line = encode(&rec).unwrap();
        assert_eq!(line.iter().filter(|b| **b == b'\n').count(), 1);
        assert!(line.starts_with(b"ROOTED_MEMORY_V1 {\"stage\":\"after_shrink\""));
    }

    #[test]
    fn allocator_counters_available_when_required() {
        let h = heap();
        if std::env::var_os("JETSTREAMER_EXPECT_HEAP_STATS").is_some() {
            let values = h.expect("enable tikv-jemallocator/stats");
            assert!(
                values.allocated > 0
                    && values.active > 0
                    && values.resident > 0
                    && values.metadata > 0
            );
        }
    }
}
