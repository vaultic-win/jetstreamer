//! Live admission policy. The campaign and its evidence never shrink. A
//! range update snapshots continuations once, before another dispatch.
use super::*;
use std::collections::BTreeSet;

const KEY: &str = "intake_v1";

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Intake {
    ranges: Vec<(u64, u64)>,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    follow_growth: bool,
    pub carry: BTreeSet<u64>,
    pub revision: u64,
    #[serde(default)]
    pub recipient: Option<Uuid>,
    #[serde(default)]
    pub transferred: std::collections::BTreeMap<u64, (Uuid, String)>,
}

impl Intake {
    pub fn full(cfg: &Campaign) -> Self {
        Self {
            ranges: vec![(cfg.first, cfg.last)],
            follow_growth: cfg.track_tip,
            carry: BTreeSet::new(),
            revision: 0,
            recipient: None,
            transferred: Default::default(),
        }
    }
    pub fn load(c: &Connection, cfg: &Campaign) -> Result<Self> {
        let Some(mut policy) = get::<Self>(c, KEY)? else {
            return Ok(Self::full(cfg));
        };
        ensure!(
            policy.revision > 0 && policy.valid(cfg),
            "invalid stored intake policy"
        );
        if policy.follow_growth {
            ensure!(
                cfg.track_tip
                    && policy.ranges.len() == 1
                    && policy.ranges[0].0 == cfg.first
                    && policy.transferred.is_empty(),
                "invalid open intake"
            );
            policy.ranges[0].1 = cfg.last;
        }
        Ok(policy)
    }
    pub(crate) fn follows_growth(&self) -> bool {
        self.follow_growth
    }
    pub fn in_range(&self, n: u64) -> bool {
        self.active(n)
    }
    pub fn active(&self, n: u64) -> bool {
        self.ranges.iter().any(|&(lo, hi)| (lo..=hi).contains(&n))
    }
    pub fn includes(&self, n: u64) -> bool {
        self.active(n) || self.carry.contains(&n)
    }
    fn valid(&self, cfg: &Campaign) -> bool {
        !self.ranges.is_empty()
            && self.recipient.is_none_or(|id| id != cfg.id && !id.is_nil())
            && self.transferred.iter().all(|(&n, (id, digest))| {
                (cfg.first..=cfg.last).contains(&n)
                    && !self.includes(n)
                    && !id.is_nil()
                    && *id != cfg.id
                    && digest.len() == 64
            })
            && self
                .ranges
                .iter()
                .all(|&(lo, hi)| cfg.first <= lo && lo <= hi && hi <= cfg.last)
            && self.ranges.windows(2).all(|w| w[0].1 + 1 < w[1].0)
            && self
                .carry
                .iter()
                .all(|&n| (cfg.first..=cfg.last).contains(&n) && !self.active(n))
    }
    pub fn label(&self) -> String {
        self.ranges
            .iter()
            .map(|(lo, hi)| {
                if lo == hi {
                    lo.to_string()
                } else {
                    format!("{lo}-{hi}")
                }
            })
            .collect::<Vec<_>>()
            .join(",")
    }
    pub fn parse(cfg: &Campaign, text: &str) -> Result<Self> {
        let mut next = Self::full(cfg);
        if text == "all" {
            return Ok(next);
        }
        next.follow_growth = false;
        next.ranges.clear();
        let number = |s: &str| -> Result<u64> {
            ensure!(
                !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()),
                "expected an epoch number"
            );
            Ok(s.parse()?)
        };
        for part in text.split(',') {
            let (lo, hi) = part.split_once('-').unwrap_or((part, part));
            let (lo, hi) = (number(lo)?, number(hi)?);
            ensure!(
                lo <= hi && lo >= cfg.first && hi <= cfg.last,
                "expected an inclusive subrange of {}-{}",
                cfg.first,
                cfg.last
            );
            if let Some(last) = next.ranges.last_mut() {
                ensure!(lo > last.1, "ranges must be ordered and disjoint");
                if lo == last.1 + 1 {
                    last.1 = hi;
                    continue;
                }
            }
            next.ranges.push((lo, hi));
        }
        ensure!(next.valid(cfg), "invalid intake");
        Ok(next)
    }
    #[cfg(test)]
    pub fn project(db: &State, text: &str) -> Result<Self> {
        Self::propose(db, text, None)
    }
    pub fn propose(db: &State, text: &str, recipient: Option<Uuid>) -> Result<Self> {
        let mut next = Self::parse(&db.config, text)?;
        let prior = Self::load(&db.conn, &db.config)?;
        next.recipient = recipient;
        next.transferred = prior.transferred.clone();
        ensure!(
            next.valid(&db.config),
            "invalid recipient or range includes a transferred epoch"
        );
        if prior.ranges == next.ranges
            && next.recipient == prior.recipient
            && next.follow_growth == prior.follow_growth
        {
            return Ok(prior);
        }
        next.revision = prior
            .revision
            .checked_add(1)
            .context("range revision exhausted")?;
        // An enrollment/forecast, imported hold or unstarted Planned row
        // does not establish ownership. An attempt stays ours across retries
        // even when its last failed output was already retired.
        for e in db.epochs()? {
            if next.active(e.epoch) || !prior.includes(e.epoch) {
                continue;
            }
            if !e.delivery_complete()
                && (e.operation.is_some()
                    || e.owner.as_ref().is_some_and(|o| o.matched)
                    || !e.imported
                        && (e.attempt > 0
                            || !e.artifacts.is_empty()
                            || e.status.is_some()
                            || !matches!(
                                e.phase,
                                Phase::Planned
                                    | Phase::Reconcile
                                    | Phase::ReadyPair
                                    | Phase::Attention
                            )))
            {
                next.carry.insert(e.epoch);
            }
        }
        // An imported portable tree can be mid-rotation before its first
        // managed attempt. Don't mistake a cold set for an unstarted row.
        for a in crate::storage::explain(&db.conn, &db.config.node)? {
            if prior.includes(a.epoch)
                && !next.active(a.epoch)
                && a.scratch_set.is_some()
                && !matches!(
                    a.phase,
                    crate::storage::Phase::Cleared | crate::storage::Phase::Removed
                )
                && !db.epoch(a.epoch)?.delivery_complete()
            {
                next.carry.insert(a.epoch);
            }
        }
        Ok(next)
    }
    pub(crate) fn yield_epoch(
        &mut self,
        c: &Connection,
        n: u64,
        to: Uuid,
        digest: String,
    ) -> Result<()> {
        ensure!(
            self.carry.remove(&n)
                && self.recipient == Some(to)
                && self.transferred.insert(n, (to, digest)).is_none(),
            "not pending transfer"
        );
        self.revision = self
            .revision
            .checked_add(1)
            .context("range revision exhausted")?;
        put(c, KEY, self)?;
        c.execute(
            "DELETE FROM settings WHERE k='admission_intent' AND json_extract(v,'$.epoch')=?",
            [n],
        )?;
        event(c, Some(n), "scratch_handoff", &self.transferred[&n])
    }
    pub(crate) fn apply(
        db: &State,
        text: &str,
        revision: u64,
        recipient: Option<Uuid>,
    ) -> Result<bool> {
        let prior = Self::load(&db.conn, &db.config)?;
        if prior.revision != revision {
            event(
                &db.conn,
                None,
                "ignored_control",
                &"superseded range revision",
            )?;
            return Ok(false);
        }
        let Ok(next) = Self::propose(db, text, recipient) else {
            event(
                &db.conn,
                None,
                "ignored_control",
                &"range no longer applicable",
            )?;
            return Ok(false);
        };
        if prior == next {
            return Ok(false);
        }
        // Keep the normal inventory cadence. Each reactivated epoch must
        // see a newer cut before its first start, including dashboard retries.
        let cut = get::<i64>(&db.conn, "inventory_at")?.unwrap_or_default();
        for n in db.config.first..=db.config.last {
            if next.includes(n) && !prior.includes(n) {
                put(&db.conn, &format!("recheck_intake:{n}"), &cut)?;
            }
        }
        put(&db.conn, KEY, &next)?;
        // A reservation from the last plan is not a worker.
        db.conn
            .execute("DELETE FROM settings WHERE k='admission_intent'", [])?;
        event(&db.conn, None, "intake_changed", &next)?;
        Ok(true)
    }
}
