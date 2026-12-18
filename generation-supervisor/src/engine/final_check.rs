//! The uploader rechecks its source after playback. After the uploader exits
//! the guardian independently hashes the sealed JET inside the R2 pair check.
//! Older guardians stop writing progress.json during that second pass.
use super::*;
use crate::executor::Progress;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FinalCheck {
    operation: Uuid,
    guardian: (u32, u64),
    phase: Phase,
    at: i64,
    bytes: u64,
    total: u64,
    first: (i64, u64),
    advanced: bool,
}

impl FinalCheck {
    fn advance(&mut self, previous: &Self) {
        if self.operation == previous.operation
            && self.guardian == previous.guardian
            && self.phase == previous.phase
            && self.total == previous.total
            && self.bytes >= previous.bytes
            && (1..=45).contains(&self.at.saturating_sub(previous.at))
        {
            self.first = previous.first;
            self.advanced = self.bytes > previous.bytes;
        }
    }
    pub(crate) fn percent(&self) -> f64 {
        (100. * self.bytes as f64 / self.total.max(1) as f64).min(99.9)
    }
    pub(crate) fn bps(&self) -> Option<f64> {
        let elapsed = self.at.checked_sub(self.first.0)?;
        let delta = self.bytes.checked_sub(self.first.1)?;
        (self.advanced && elapsed >= 10 && delta > 0).then(|| delta as f64 / elapsed as f64)
    }
    pub(crate) fn remaining(&self, at: i64) -> Option<i64> {
        let secs = (self.total.checked_sub(self.bytes)? as f64 / self.bps()?).ceil() as i64;
        let remaining = self.at.checked_add(secs)?.checked_sub(at)?;
        (1..=86400).contains(&remaining).then_some(remaining)
    }
}

impl Epoch {
    pub(crate) fn final_check(&self, at: i64) -> Option<&FinalCheck> {
        let h = self.sample.final_check.as_ref()?;
        let owner = self.owner.as_ref()?;
        (owner.matched
            && !owner.remote
            && !self.held
            && !self.imported
            && h.guardian == (owner.pid, owner.ticks)
            && self.operation == Some(h.operation)
            && matches!(self.phase, Phase::Commit | Phase::Playback)
            && h.phase == self.phase
            && h.total == self.archive_bytes
            && h.total > 0
            && h.bytes <= h.total
            && self.sample.at >= self.since
            && (0..=45).contains(&at.checked_sub(h.at)?)
            && (0..=45).contains(&at.checked_sub(self.sample.at)?))
        .then_some(h)
    }
}

// Require one descriptor to this exact sealed inode. A different phase, file
// replacement, ambiguous descriptor or exiting reader cancels this reading.
fn position(pid: u32, a: &replay::Archive) -> Option<u64> {
    let root = Path::new("/proc").join(pid.to_string());
    let mut result = None;
    for entry in fs::read_dir(root.join("fd")).ok()? {
        let entry = entry.ok()?;
        if fs::read_link(entry.path()).ok()? != a.path {
            continue;
        }
        if result.is_some()
            || replay::Identity::from(&fs::metadata(entry.path()).ok()?) != a.identity
        {
            return None;
        }
        let info = fs::read_to_string(root.join("fdinfo").join(entry.file_name())).ok()?;
        let offset = info
            .strip_prefix("pos:")?
            .split_whitespace()
            .next()?
            .parse::<u64>()
            .ok()?;
        if !(1..=a.bytes).contains(&offset) || fs::read_link(entry.path()).ok()? != a.path {
            return None;
        }
        result = Some(offset);
    }
    result
}

pub(super) fn observe(
    db: &State,
    order: &Order,
    owner: &Owner,
    p: &Progress,
    prior: Option<&FinalCheck>,
) -> Option<FinalCheck> {
    let Action::Deliver { plan, .. } = &order.action else {
        return None;
    };
    if !matches!(p.phase, Phase::Playback | Phase::Commit)
        || !owner.matched
        || owner.remote
        || plan.operation_id != order.id.to_string()
        || plan.epoch != order.plan.epoch
    {
        return None;
    }
    let cg = executor::groupdir(&owner.cgroup).ok()?.join("cgroup.procs");
    let check = || {
        let members = fs::read_to_string(&cg).ok()?;
        let ids = members
            .lines()
            .map(str::parse::<u32>)
            .collect::<Result<Vec<_>, _>>()
            .ok()?;
        match p.phase {
            Phase::Commit if ids == [owner.pid] => Some(owner.pid),
            Phase::Playback
                if ids.len() == 2
                    && ids.contains(&owner.pid)
                    && ids.contains(&p.child)
                    && p.live_child(owner).ok()? =>
            {
                Some(p.child)
            }
            _ => None,
        }
    };
    let pid = check()?;
    let a = get::<replay::Archive>(&db.conn, &format!("archive:{}", plan.epoch)).ok()??;
    if a.epoch != plan.epoch
        || a.path != order.plan.archive_path()
        || a.bytes != plan.archive_length
        || a.identity.length != a.bytes
        || a.sha256 != plan.archive_sha256
    {
        return None;
    }
    let bytes = position(pid, &a)?;
    if replay::Identity::from(&fs::symlink_metadata(&a.path).ok()?) != a.identity
        || check()? != pid
        || !executor::is_live(owner)
    {
        return None;
    }
    let at = now();
    let mut h = FinalCheck {
        operation: order.id,
        guardian: (owner.pid, owner.ticks),
        phase: p.phase,
        at,
        bytes,
        total: a.bytes,
        first: (at, bytes),
        advanced: false,
    };
    if let Some(previous) = prior {
        h.advance(previous);
    }
    Some(h)
}

#[cfg(test)]
pub(crate) fn example(e: &Epoch, at: i64) -> FinalCheck {
    let o = e.owner.as_ref().unwrap();
    FinalCheck {
        operation: e.operation.unwrap(),
        guardian: (o.pid, o.ticks),
        phase: e.phase,
        at,
        bytes: e.archive_bytes / 2,
        total: e.archive_bytes,
        first: (at - 50, 0),
        advanced: true,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn never_mix_uploader_and_guardian_offsets_or_extrapolate_stalls() {
        let first = FinalCheck {
            operation: Uuid::new_v4(),
            guardian: (2, 3),
            phase: Phase::Playback,
            at: 100,
            bytes: 1000,
            total: 10000,
            first: (100, 1000),
            advanced: false,
        };
        let mut next = FinalCheck {
            at: 110,
            bytes: 2000,
            first: (110, 2000),
            ..first.clone()
        };
        next.advance(&first);
        assert_eq!(next.bps(), Some(100.));
        assert_eq!(next.remaining(111), Some(79));
        assert_eq!(next.percent(), 20.);
        for mut h in [
            FinalCheck {
                phase: Phase::Commit,
                ..next.clone()
            },
            FinalCheck {
                guardian: (2, 4),
                ..next.clone()
            },
            FinalCheck {
                at: 146,
                ..next.clone()
            },
            FinalCheck {
                bytes: 900,
                ..next.clone()
            },
            FinalCheck {
                bytes: 1000,
                ..next.clone()
            },
            FinalCheck {
                operation: Uuid::new_v4(),
                ..next
            },
        ] {
            h.first = (h.at, h.bytes);
            h.advanced = false;
            h.advance(&first);
            assert_eq!(h.remaining(h.at), None);
        }
    }
}
