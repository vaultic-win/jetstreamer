//! The production replay guardian samples its own kernel counters. Producer
//! telemetry is diagnostic only. Ordinary file cache can fill the hard cap.
use super::*;

pub(crate) const REASON: &str = "Replay stopped at the memory safety threshold";
const RESERVE: u64 = 8 << 30;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Stop {
    measured_at: i64,
    child: u32,
    ticks: u64,
    hard_limit: u64,
    anon: u64,
    shmem: u64,
    kernel: u64,
}

fn selected(order: &Order) -> bool {
    rooted_memory::selected(order) && order.system_scope.is_some() && order.trace_sender.is_none()
}

fn read(group: &Path, limit: u64) -> Result<Option<Stop>> {
    ensure!(
        limit > RESERVE
            && fs::read_to_string(group.join("memory.max"))?
                .trim()
                .parse::<u64>()?
                == limit,
        "unexpected replay memory limit"
    );
    let stat = fs::read_to_string(group.join("memory.stat"))?;
    let field = |name| rooted_memory::value(&stat, name).context("invalid replay memory counter");
    let m = Stop {
        measured_at: now(),
        child: 0,
        ticks: 0,
        hard_limit: limit,
        anon: field("anon")?,
        shmem: field("shmem")?,
        kernel: field("kernel")?,
    };
    Ok(m.near_limit()?.then_some(m))
}

impl Stop {
    fn near_limit(&self) -> Result<bool> {
        // shmem is part of file. Kernel includes page tables and slab.
        let bytes = self
            .anon
            .checked_add(self.shmem)
            .and_then(|v| v.checked_add(self.kernel))
            .context("replay memory counter overflow")?;
        ensure!(self.hard_limit > RESERVE, "no replay memory reserve");
        Ok(bytes >= self.hard_limit - RESERVE)
    }
    pub(super) fn matches(&self, r: &ResultFile, order: &Order) -> bool {
        selected(order)
            && self.near_limit().unwrap_or(false)
            && self.child > 1
            && self.child != r.owner.pid
            && self.ticks > 0
            && order.memory == self.hard_limit
            && r.owner.ram == order.memory
            && order.matches_group(&r.owner.cgroup)
            && order.unit() == r.owner.unit
            && (order.issued..=r.observed).contains(&self.measured_at)
            && r.observed.saturating_sub(self.measured_at) <= 30
    }
}

pub(super) fn arm(order: &Order, owner: &Owner) -> Result<Option<PathBuf>> {
    if !selected(order) {
        return Ok(None);
    }
    ensure!(
        order.matches_group(&owner.cgroup) && owner.ram == order.memory,
        "wrong replay memory scope"
    );
    let dir = groupdir(&owner.cgroup)?;
    ensure!(
        read(&dir, order.memory)?.is_none(),
        "insufficient replay memory before launch"
    );
    Ok(Some(dir))
}

pub(super) fn measure(group: &Path, order: &Order, p: &Progress) -> Result<Option<Stop>> {
    let Some(mut sample) = read(group, order.memory)? else {
        return Ok(None);
    };
    sample.child = p.child;
    sample.ticks = p.child_ticks;
    Ok(Some(sample))
}

// Only the independent guardian can establish this stop. An incomplete
// measurement, an actual kernel kill or a different child cannot qualify.
pub(crate) fn confirmed(order: &Order, r: &ResultFile) -> bool {
    if r.error.as_deref() != Some(REASON)
        || r.exit.is_some()
        || r.safe
        || r.spec_sha256 != order.digest().unwrap_or_default()
    {
        return false;
    }
    let Ok(v) = checked_failure(r, order) else {
        return false;
    };
    v["signal"] == libc::SIGKILL
        && v["memory_stop"].is_object()
        && v["resources"]["memory_oom_kill_events"] == 0
        && v["resources"]["memory_max_bytes"] == order.memory
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn file_cache_at_the_cap_does_not_trigger_a_stop() -> Result<()> {
        let root = tempfile::tempdir()?;
        let g = root.path();
        let hard = 288u64 << 30;
        fs::write(g.join("memory.max"), hard.to_string())?;
        fs::write(g.join("memory.current"), hard.to_string())?;
        for (anon, hit) in [
            (9, false),
            ((278u64 << 30) - 1, false),
            (278u64 << 30, true),
            (279u64 << 30, true),
        ] {
            fs::write(
                g.join("memory.stat"),
                format!(
                    "anon {anon}\nshmem 1073741824\nkernel 1073741824\nfile {}\ninactive_file {}\nslab 268435456\npagetables 131072\n",
                    hard - 1073741824 - anon,
                    hard - 2147483648 - anon
                ),
            )?;
            assert_eq!(read(g, hard)?.is_some(), hit);
        }
        for bad in [
            "",
            "anon 1\nshmem 2",
            "anon 1\nshmem 0\nkernel a",
            "anon 1\nshmem 0\nkernel 1\nanon 1",
            "anon 18446744073709551615\nshmem 1\nkernel 0",
        ] {
            fs::write(g.join("memory.stat"), bad)?;
            assert!(read(g, hard).is_err());
        }
        fs::write(g.join("memory.stat"), "anon 1\nshmem 0\nkernel 0")?;
        assert!(read(g, hard + 1).is_err());
        fs::write(g.join("memory.max"), "0")?;
        assert!(read(g, 0).is_err());
        Ok(())
    }
    #[test]
    fn memory_barrier_requires_its_own_scope_and_recent_kill() -> Result<()> {
        let (tmp, mut order) = super::super::tests::diagnostic_order()?;
        order.system_scope = Some(Default::default());
        order.plan.epoch = 1000;
        order.memory = 288 << 30;
        assert!(!selected(&order));
        order.action = Action::Replay;
        assert!(selected(&order));
        order.plan.epoch = 999;
        assert!(!selected(&order));
        for epoch in [1001, 1002, 1034] {
            order.plan.epoch = epoch;
            assert!(selected(&order));
        }
        order.plan.epoch = 1001;
        let (mut rf, p) = super::super::tests::stopped_fixture(&order)?;
        assert!(arm(&order, &rf.owner).is_err());
        rf.owner.cgroup = format!("/system.slice/{}", order.unit());
        rf.error = Some(REASON.into());
        fs::write(tmp.path().join("memory.max"), order.memory.to_string())?;
        fs::write(tmp.path().join("memory.events"), "oom_kill 0\n")?;
        fs::write(
            tmp.path().join("memory.stat"),
            format!("anon {}\nkernel 0\nshmem 0\n", 280u64 << 30),
        )?;
        let stop = measure(tmp.path(), &order, &p)?.unwrap();
        remember_failure(
            &order,
            &mut rf,
            tmp.path(),
            &p,
            &telemetry::Counters::for_order(&order),
            Some(libc::SIGKILL),
        );
        rf.replay_failure.as_mut().unwrap()["memory_stop"] = json!(stop);
        rf.observed = now();
        assert!(confirmed(&order, &rf));
        for (k, v) in [
            ("hard_limit", 0),
            ("anon", 12),
            ("child", 2),
            ("ticks", 0),
            ("measured_at", 1),
        ] {
            let mut altered = json!(&rf);
            altered["replay_failure"]["memory_stop"][k] = json!(v);
            assert!(!confirmed(&order, &serde_json::from_value(altered)?));
        }
        for pointer in [
            "/replay_failure/signal",
            "/replay_failure/resources/memory_oom_kill_events",
            "/exit",
        ] {
            let mut altered = json!(&rf);
            *altered.pointer_mut(pointer).unwrap() = json!(1);
            assert!(!confirmed(&order, &serde_json::from_value(altered)?));
        }
        rf.observed += 31;
        assert!(!confirmed(&order, &rf));
        Ok(())
    }
}
