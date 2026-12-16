//! Best-effort diagnostics while the guardian's cgroup still exists.
//! Peaks and pressure totals describe the whole scope over its lifetime.
use serde::{Deserialize, Serialize};
use std::{fs::File, io::Read, os::unix::fs::OpenOptionsExt, path::Path};

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct FailureResources {
    pub(crate) memory_peak_bytes: Option<u64>,
    pub(crate) memory_max_bytes: Option<u64>,
    pub(crate) memory_unlimited: Option<u64>,
    pub(crate) memory_max_events: Option<u64>,
    pub(crate) memory_oom_events: Option<u64>,
    pub(crate) memory_oom_kill_events: Option<u64>,
    pub(crate) pids_peak: Option<u64>,
    pub(crate) pids_max: Option<u64>,
    pub(crate) pids_unlimited: Option<u64>,
    pub(crate) pids_max_events: Option<u64>,
    pub(crate) disk_free_bytes: Option<u64>,
    pub(crate) disk_floor_bytes: Option<u64>,
    pub(crate) memory_psi_some_us: Option<u64>,
    pub(crate) memory_psi_full_us: Option<u64>,
    pub(crate) io_psi_some_us: Option<u64>,
    pub(crate) io_psi_full_us: Option<u64>,
    pub(crate) cpu_psi_some_us: Option<u64>,
}

// The selected cgroup files are small. Never accept a truncated counter.
fn read(path: &Path) -> Option<String> {
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)
        .ok()?;
    if !file.metadata().ok()?.is_file() {
        return None;
    }
    let mut text = String::new();
    let len = file.take(4097).read_to_string(&mut text).ok()?;
    (len <= 4096).then_some(text)
}

// The numeric unlimited flag is 1 for "max", 0 for a finite limit, and
// unknown when the controller is unavailable or the value is malformed.
fn limit(text: &str) -> (Option<u64>, Option<u64>) {
    match text.trim() {
        "max" => (None, Some(1)),
        value => {
            let n = value.parse().ok();
            (n, n.map(|_| 0))
        }
    }
}

fn unique<T>(mut values: impl Iterator<Item = T>) -> Option<T> {
    let value = values.next()?;
    values.next().is_none().then_some(value)
}

fn row<'a>(text: &'a str, key: &str) -> Option<std::str::SplitAsciiWhitespace<'a>> {
    unique(text.lines().filter_map(|line| {
        let mut fields = line.split_ascii_whitespace();
        (fields.next() == Some(key)).then_some(fields)
    }))
}

fn event(text: &str, key: &str) -> Option<u64> {
    unique(row(text, key)?)?.parse().ok()
}

fn pressure(text: &str, key: &str) -> Option<u64> {
    unique(row(text, key)?.filter_map(|field| field.strip_prefix("total=")))?
        .parse()
        .ok()
}

// Counters are cumulative within this guardian's cgroup. Keep unavailable
// kernel fields null, including on hosts without PSI or CPU bandwidth limits.
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Live {
    memory_bytes: Option<u64>,
    pids: Option<u64>,
    cpu_usage_us: Option<u64>,
    throttled_us: Option<u64>,
    memory_full_us: Option<u64>,
    io_full_us: Option<u64>,
    cpu_some_us: Option<u64>,
    disk_free_bytes: Option<u64>,
}

impl Live {
    pub(super) fn read(group: &Path, data: &Path) -> Self {
        let counter = |name: &str| read(&group.join(name)).unwrap_or_default();
        let cpu = counter("cpu.stat");
        Self {
            memory_bytes: counter("memory.current").trim().parse().ok(),
            pids: counter("pids.current").trim().parse().ok(),
            cpu_usage_us: event(&cpu, "usage_usec"),
            throttled_us: event(&cpu, "throttled_usec"),
            memory_full_us: pressure(&counter("memory.pressure"), "full"),
            io_full_us: pressure(&counter("io.pressure"), "full"),
            cpu_some_us: pressure(&counter("cpu.pressure"), "some"),
            disk_free_bytes: fs2::available_space(data).ok(),
        }
    }
}

pub(super) fn snapshot(group: &Path, data: &Path, floor: u64) -> FailureResources {
    let counter = |name: &str| read(&group.join(name)).unwrap_or_default();
    let (memory_max_bytes, memory_unlimited) = limit(&counter("memory.max"));
    let (pids_max, pids_unlimited) = limit(&counter("pids.max"));
    let events = counter("memory.events");
    let memory = counter("memory.pressure");
    let io = counter("io.pressure");
    FailureResources {
        memory_peak_bytes: counter("memory.peak").trim().parse().ok(),
        memory_max_bytes,
        memory_unlimited,
        memory_max_events: event(&events, "max"),
        memory_oom_events: event(&events, "oom"),
        memory_oom_kill_events: event(&events, "oom_kill"),
        pids_peak: counter("pids.peak").trim().parse().ok(),
        pids_max,
        pids_unlimited,
        pids_max_events: event(&counter("pids.events"), "max"),
        disk_free_bytes: fs2::available_space(data).ok(),
        disk_floor_bytes: Some(floor),
        memory_psi_some_us: pressure(&memory, "some"),
        memory_psi_full_us: pressure(&memory, "full"),
        io_psi_some_us: pressure(&io, "some"),
        io_psi_full_us: pressure(&io, "full"),
        cpu_psi_some_us: pressure(&counter("cpu.pressure"), "some"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn captures_limits_events_and_stall_totals() -> std::io::Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path();
        for (name, text) in [
            ("memory.peak", "1000\n"),
            ("memory.max", "1024\n"),
            (
                "memory.events",
                "oom_kill 1\noom_group_kill 0\nmax 25\noom 2\n",
            ),
            ("pids.peak", "12"),
            ("pids.max", "max\n"),
            ("pids.events", "max 0\n"),
            ("memory.pressure", "some avg10=0.01 total=90\nfull total=3"),
            ("io.pressure", "full total=0\nsome total=5"),
            ("cpu.pressure", "some total=12345678901"),
        ] {
            fs::write(dir.join(name), text)?;
        }
        let r = snapshot(dir, dir, 200);
        assert_eq!(r.memory_peak_bytes, Some(1000));
        assert_eq!(r.memory_max_bytes, Some(1024));
        assert_eq!(r.memory_unlimited, Some(0));
        assert_eq!(r.memory_max_events, Some(25));
        assert_eq!(r.memory_oom_events, Some(2));
        assert_eq!(r.memory_oom_kill_events, Some(1));
        assert_eq!(r.pids_peak, Some(12));
        assert_eq!(r.pids_max, None);
        assert_eq!(r.pids_unlimited, Some(1));
        assert_eq!(r.pids_max_events, Some(0));
        assert_eq!(r.memory_psi_some_us, Some(90));
        assert_eq!(r.memory_psi_full_us, Some(3));
        assert_eq!(r.io_psi_some_us, Some(5));
        assert_eq!(r.io_psi_full_us, Some(0));
        assert_eq!(r.cpu_psi_some_us, Some(12345678901));
        assert!(r.disk_free_bytes.is_some());
        assert_eq!(r.disk_floor_bytes, Some(200));
        Ok(())
    }

    #[test]
    fn unavailable_and_malformed_metrics_do_not_mask_other_evidence() -> std::io::Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path();
        fs::write(dir.join("memory.max"), "max")?;
        fs::write(dir.join("memory.peak"), "0".repeat(4097))?;
        fs::write(
            dir.join("memory.events"),
            "max 1\nmax 2\noom 0\noom_kill 1 extra",
        )?;
        fs::write(dir.join("pids.peak"), "-1")?;
        fs::write(dir.join("io.pressure"), "full total=1 total=2")?;
        let r = snapshot(dir, &dir.join("absent"), 0);
        assert_eq!(r.memory_unlimited, Some(1));
        assert_eq!(r.memory_peak_bytes, None);
        assert_eq!(r.memory_max_events, None);
        assert_eq!(r.memory_oom_events, Some(0));
        assert_eq!(r.memory_oom_kill_events, None);
        assert_eq!(r.pids_peak, None);
        assert_eq!(r.pids_unlimited, None);
        assert_eq!(r.io_psi_full_us, None);
        assert_eq!(r.disk_free_bytes, None);
        assert_eq!(r.disk_floor_bytes, Some(0));
        let mut record = serde_json::to_value(r).unwrap();
        assert!(
            record
                .as_object()
                .unwrap()
                .values()
                .all(|v| v.is_null() || v.is_u64())
        );
        record["raw"] = "unknown".into();
        assert!(serde_json::from_value::<FailureResources>(record).is_err());
        Ok(())
    }
}
