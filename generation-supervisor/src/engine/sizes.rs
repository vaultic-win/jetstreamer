//! Bounded archive-size observations for replay admission.
//!
//! CAR lengths are advisory planning data.  The supervisor probes matched replay workers first,
//! then missing entries in the active plan, one request at a time.  The HTTP request is deliberately anonymous and
//! bounded to a HEAD request against the reviewed Old Faithful origin.

use anyhow::{Context, Result, anyhow, ensure};
use reqwest::{
    StatusCode,
    blocking::{Client, Response},
    header::HeaderMap,
};
use std::{
    fs,
    os::unix::fs::OpenOptionsExt,
    thread::{self, JoinHandle},
    time::Duration,
};

use crate::{
    executor::{Action, Check},
    replay::ReplayPlan,
    state::State,
};

const CAR_ORIGIN: &str = "https://files.old-faithful.net/";
const FIRST_EPOCH: u64 = 201;
const LAST_EPOCH: u64 = 300;

struct Pending {
    epoch: u64,
    operation: Option<uuid::Uuid>,
    task: JoinHandle<Result<u64>>,
}

/// At most one network probe is in flight.  A probe is never allowed to block
/// the controller's polling loop. Only missing epochs in scope need forecasts.
#[derive(Default)]
pub(super) struct Probes {
    pending: Option<Pending>,
    retry: std::collections::BTreeMap<u64, i64>,
}

impl Probes {
    pub(super) fn tick(&mut self, db: &State) -> Result<()> {
        let intake = crate::state::Intake::load(&db.conn, &db.config)?;
        if let Some(pending) = self.pending.take() {
            if !pending.task.is_finished() {
                self.pending = Some(pending);
                return Ok(());
            }
            // A failed advisory probe must not stop scheduling.  The next
            // controller observation may retry it, while a successful result
            // is committed only if the epoch still has no cached length.
            if let Ok(Ok(bytes)) = pending.task.join() {
                let mut epoch = db.epoch(pending.epoch)?;
                if epoch.car_bytes == 0
                    && epoch.operation == pending.operation
                    && intake.includes(epoch.epoch)
                    && (pending.operation.is_some() || future_candidate(&epoch))
                {
                    epoch.car_bytes = bytes;
                    db.save(&mut epoch, "car_size_probe")?;
                }
            }
        }

        let mut rows = db.epochs()?;
        rows.sort_by_key(|e| e.operation.is_none());
        for epoch in rows {
            if self
                .retry
                .get(&epoch.epoch)
                .is_some_and(|t| *t > crate::state::now())
                || epoch.car_bytes != 0
                || !intake.includes(epoch.epoch)
            {
                continue;
            }
            if let Some(operation) = epoch.operation {
                let order = match super::effect(db, operation) {
                    Ok(order) => order,
                    Err(_) => continue,
                };
                if !matches!(&order.action, Action::Replay) || order.plan.car_bytes.is_some() {
                    continue;
                }
                // `check` verifies the authenticated owner, child identity and
                // cgroup before this worker is considered eligible for probing.
                let Check::Running(owner, _) = (match order.check() {
                    Ok(check) => check,
                    Err(_) => continue,
                }) else {
                    continue;
                };
                if !epoch.owner.as_ref().is_some_and(|o| {
                    o.matched
                        && o.iid == owner.iid
                        && o.pid == owner.pid
                        && o.boot == owner.boot
                        && o.ticks == owner.ticks
                }) {
                    continue;
                }
            } else if !future_candidate(&epoch) {
                continue;
            }
            let target = epoch.epoch;
            self.retry.insert(target, crate::state::now() + 300);
            let Ok(task) = thread::Builder::new()
                .name("car-size".into())
                .spawn(move || observe(target))
            else {
                continue;
            };
            self.pending = Some(Pending {
                epoch: target,
                operation: epoch.operation,
                task,
            });
            break;
        }
        Ok(())
    }
}

fn future_candidate(e: &crate::state::Epoch) -> bool {
    e.inventory == "missing" && e.operation.is_none() && e.owner.is_none() && !e.delivery_complete()
}

fn file_size(path: &std::path::Path) -> Option<u64> {
    use std::os::unix::fs::MetadataExt;
    let f = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_PATH | libc::O_NOFOLLOW)
        .open(path)
        .ok()?;
    let m = f.metadata().ok()?;
    (m.is_file() && m.nlink() == 1).then_some(m.len())
}

/// Generation writes under the node's private cohort first. Match the run to
/// the current cgroup and the exact destination, ignoring other attempts.
pub(super) fn jet(plan: &ReplayPlan, group: &str) -> Option<u64> {
    let dir = plan.output_dir();
    if dir.canonicalize().ok()? != dir {
        return None;
    }
    if let Some(len) = file_size(&plan.archive_path()) {
        return Some(len);
    }
    let pids =
        fs::read_to_string(crate::executor::groupdir(group).ok()?.join("cgroup.procs")).ok()?;
    let root = plan.cohort_root().ok()?;
    if root.canonicalize().ok()? != root {
        return None;
    }
    let mut result = None;
    for entry in fs::read_dir(&root).ok()?.take(256) {
        let path = entry.ok()?.path();
        let Some((pid, stamp)) = path
            .file_name()?
            .to_str()?
            .strip_prefix("run-")
            .and_then(|x| x.split_once('-'))
        else {
            continue;
        };
        if stamp.parse::<u64>().is_err()
            || !pids.lines().any(|id| id == pid)
            || path.canonicalize().ok()? != path
        {
            continue;
        }
        let archives = path.join("archives");
        if archives.canonicalize().ok()? != archives {
            continue;
        }
        if let Some(len) = file_size(&archives.join(format!("epoch-{}.jet", plan.epoch)))
            && result.replace(len).is_some()
        {
            return None;
        }
    }
    result
}

fn car_url(epoch: u64) -> Result<String> {
    ensure!(
        (FIRST_EPOCH..=LAST_EPOCH).contains(&epoch) || crate::replay::modern_epoch(epoch),
        "epoch outside CAR origin"
    );
    let url = format!("{CAR_ORIGIN}{epoch}/epoch-{epoch}.car");
    ensure!(
        url.starts_with(CAR_ORIGIN) && !url.contains('?') && !url.contains('#'),
        "invalid CAR URL"
    );
    Ok(url)
}

fn one_header<'a>(
    headers: &'a HeaderMap,
    name: &str,
) -> Result<Option<&'a reqwest::header::HeaderValue>> {
    let mut values = headers.get_all(name).iter();
    let first = values.next();
    ensure!(values.next().is_none(), "ambiguous CAR response header");
    Ok(first)
}

fn parse_headers(status: StatusCode, headers: &HeaderMap) -> Result<u64> {
    ensure!(status == StatusCode::OK, "unexpected CAR response status");
    ensure!(
        one_header(headers, "location")?.is_none(),
        "redirected CAR response"
    );
    ensure!(
        one_header(headers, "content-range")?.is_none(),
        "ranged CAR response"
    );
    ensure!(
        one_header(headers, "transfer-encoding")?.is_none(),
        "chunked CAR response"
    );
    let value = one_header(headers, "content-length")?.context("missing CAR length")?;
    let text = value.to_str().map_err(|_| anyhow!("invalid CAR length"))?;
    ensure!(
        !text.is_empty() && text.bytes().all(|b| b.is_ascii_digit()),
        "invalid CAR length"
    );
    let bytes = text
        .parse::<u64>()
        .map_err(|_| anyhow!("invalid CAR length"))?;
    ensure!(bytes > 0, "zero-sized CAR");
    Ok(bytes)
}

fn parse_head(response: &Response) -> Result<u64> {
    parse_headers(response.status(), response.headers())
}

fn observe(epoch: u64) -> Result<u64> {
    let url = car_url(epoch)?;
    let client = Client::builder()
        .https_only(true)
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .retry(reqwest::retry::never())
        .connect_timeout(Duration::from_secs(5))
        .timeout(Duration::from_secs(10))
        .build()
        .map_err(|_| anyhow!("CAR size probe unavailable"))?;
    let response = client
        .head(url)
        .send()
        .map_err(|_| anyhow!("CAR size probe transport failed"))?;
    parse_head(&response)
}

#[cfg(test)]
mod tests {
    use super::*;
    use reqwest::header::{CONTENT_LENGTH, HeaderValue};

    #[test]
    fn car_url_is_the_reviewed_origin_and_key() {
        assert_eq!(
            car_url(274).unwrap(),
            "https://files.old-faithful.net/274/epoch-274.car"
        );
        assert!(car_url(200).is_err());
        assert!(car_url(301).is_err());
        assert!(car_url(999).is_err());
        assert_eq!(
            car_url(1_000).unwrap(),
            "https://files.old-faithful.net/1000/epoch-1000.car"
        );
        assert_eq!(
            car_url(1_001).unwrap(),
            "https://files.old-faithful.net/1001/epoch-1001.car"
        );
        assert!(car_url(u64::MAX).is_err());
    }

    #[test]
    fn head_length_requires_one_positive_decimal_header() {
        let mut headers = HeaderMap::new();
        headers.insert(CONTENT_LENGTH, HeaderValue::from_static("123"));
        assert_eq!(parse_headers(StatusCode::OK, &headers).unwrap(), 123);
        headers.append(CONTENT_LENGTH, HeaderValue::from_static("456"));
        assert!(parse_headers(StatusCode::OK, &headers).is_err());
        let mut malformed = HeaderMap::new();
        malformed.insert(CONTENT_LENGTH, HeaderValue::from_static("+123"));
        assert!(parse_headers(StatusCode::OK, &malformed).is_err());
    }
}
