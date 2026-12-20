//! Only the sampler thread performs network I/O. Missed polls never refresh a pair.
use anyhow::{Result, anyhow, bail, ensure};
use reqwest::{StatusCode, blocking::Client, redirect::Policy};
use serde::{Deserialize, de::DeserializeOwned};
use std::{
    io::Read,
    num::NonZeroU64,
    sync::mpsc::{self, Receiver, SyncSender, TryRecvError},
    thread,
    time::{Duration, Instant},
};

const LOCAL: &str = "http://127.0.0.1:18899";
const PUBLIC: &str = "https://api.mainnet-beta.solana.com";
const MAINNET: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const GENESIS: &str = r#"{"jsonrpc":"2.0","id":1,"method":"getGenesisHash","params":[]}"#;
const SLOT: &str =
    r#"{"jsonrpc":"2.0","id":1,"method":"getSlot","params":[{"commitment":"finalized"}]}"#;
const MAX_REPLY: usize = 8192;
const PERIOD: Duration = Duration::from_secs(4);
const MAX_SKEW: Duration = Duration::from_secs(1);
const FRESH: Duration = Duration::from_secs(13);
const GRACE: Duration = Duration::from_secs(15);
const STARTUP: Duration = Duration::from_secs(30);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reply<T> {
    jsonrpc: String,
    id: u64,
    result: T,
}

fn decode<T: DeserializeOwned>(bytes: &[u8]) -> Option<T> {
    if bytes.len() > MAX_REPLY || !bytes.trim_ascii_start().starts_with(b"{") {
        return None;
    }
    let reply: Reply<T> = serde_json::from_slice(bytes).ok()?;
    (reply.jsonrpc == "2.0" && reply.id == 1).then_some(reply.result)
}

fn rpc<T: DeserializeOwned>(client: &Client, url: &str, body: &'static str) -> Option<T> {
    let response = client
        .post(url)
        .header("Content-Type", "application/json")
        .header("Accept-Encoding", "identity")
        .body(body)
        .send()
        .ok()?;
    if response.status() != StatusCode::OK {
        return None;
    }
    let mut bytes = Vec::new();
    response
        .take(MAX_REPLY as u64 + 1)
        .read_to_end(&mut bytes)
        .ok()?;
    decode(&bytes)
}

#[derive(Clone, Copy, Debug)]
struct Pair {
    at: Instant,
    local: u64,
    public: u64,
}

type Reading = Result<Option<Pair>>;

// Retry unavailable responses during startup. A different chain is a hard fault.
fn mainnet(hash: Option<String>) -> Result<bool> {
    let Some(hash) = hash else { return Ok(false) };
    ensure!(hash == MAINNET, "wrong validator or reference genesis");
    Ok(true)
}

// Timestamp before either request. Bound the entire pair, including network delay.
fn pair(client: &Client) -> Option<Pair> {
    let at = Instant::now();
    let public = rpc::<NonZeroU64>(client, PUBLIC, SLOT)?.get();
    if at.elapsed() > MAX_SKEW {
        return None;
    }
    let local = rpc::<NonZeroU64>(client, LOCAL, SLOT)?.get();
    (at.elapsed() <= MAX_SKEW).then_some(Pair { at, local, public })
}

fn poll(tx: &SyncSender<Reading>) -> Result<()> {
    let client = Client::builder()
        .no_proxy()
        .redirect(Policy::none())
        .retry(reqwest::retry::never())
        .connect_timeout(Duration::from_secs(2))
        .timeout(Duration::from_secs(3))
        .build()
        .map_err(|_| anyhow!("root client unavailable"))?;
    for url in [PUBLIC, LOCAL] {
        loop {
            let start = Instant::now();
            if mainnet(rpc(&client, url, GENESIS))? {
                break;
            }
            if tx.try_send(Ok(None)).is_err() {
                return Ok(());
            }
            thread::sleep(PERIOD.saturating_sub(start.elapsed()));
        }
    }
    loop {
        let start = Instant::now();
        if tx.try_send(Ok(pair(&client))).is_err() {
            return Ok(());
        }
        thread::sleep(PERIOD.saturating_sub(start.elapsed()));
    }
}

#[derive(Debug, serde::Serialize)]
pub(crate) struct RootSample {
    pub local: u64,
    pub public: u64,
    pub age_ms: u64,
}

pub(crate) struct Roots {
    rx: Receiver<Reading>,
    started: Instant,
    last: Option<Pair>,
    moved: Instant,
    lag_since: Option<Instant>,
    public_high: u64,
}

impl Roots {
    pub fn start() -> Result<Self> {
        let (tx, rx) = mpsc::sync_channel(4);
        let roots = Self::new(rx, Instant::now());
        thread::Builder::new()
            .name("validator-roots".into())
            .spawn(move || {
                if let Err(error) = poll(&tx) {
                    let _ = tx.try_send(Err(error));
                }
            })
            .map_err(|_| anyhow!("cannot start root sampler"))?;
        Ok(roots)
    }

    fn new(rx: Receiver<Reading>, started: Instant) -> Self {
        Self {
            rx,
            started,
            last: None,
            moved: started,
            lag_since: None,
            public_high: 0,
        }
    }

    pub(super) fn check_time(&self, now: Instant) -> Result<()> {
        if let Some(last) = self.last {
            ensure!(
                now.saturating_duration_since(last.at) <= FRESH,
                "stale finalized roots"
            );
            ensure!(
                now.saturating_duration_since(self.moved) < GRACE,
                "local finalized root stalled"
            );
            if let Some(since) = self.lag_since {
                ensure!(
                    now.saturating_duration_since(since) < GRACE,
                    "sustained finalized root lag"
                );
            }
        } else {
            ensure!(
                now.saturating_duration_since(self.started) < STARTUP,
                "no initial finalized roots"
            );
        }
        Ok(())
    }

    fn accept(&mut self, p: Pair) -> Result<()> {
        // A late recovery cannot erase a missed deadline between observer ticks.
        self.check_time(p.at)?;
        if let Some(last) = self.last {
            ensure!(
                p.at > last.at && p.local >= last.local,
                "local finalized root regressed"
            );
            // A public load balancer can briefly route to a slower backend.
            ensure!(
                p.public >= self.public_high || last.public == self.public_high,
                "public finalized root below prior high on consecutive polls"
            );
        }
        let lag = p.local.abs_diff(p.public);
        ensure!(lag <= 32, "hard finalized root lag");
        if lag > 8 {
            self.lag_since.get_or_insert(p.at);
        } else {
            self.lag_since = None;
        }
        if self.last.is_none_or(|last| p.local > last.local) {
            self.moved = p.at;
        }
        self.public_high = self.public_high.max(p.public);
        self.last = Some(p);
        Ok(())
    }

    pub fn sample(&mut self, now: Instant) -> Result<Option<RootSample>> {
        loop {
            match self.rx.try_recv() {
                Ok(reading) => {
                    if let Some(pair) = reading? {
                        self.accept(pair)?;
                    }
                }
                Err(TryRecvError::Empty) => break,
                Err(TryRecvError::Disconnected) => bail!("root sampler stopped"),
            }
        }
        // A pair may have started just after the caller captured its tick.
        let now = now.max(Instant::now());
        self.check_time(now)?;
        Ok(self.last.map(|p| RootSample {
            local: p.local,
            public: p.public,
            age_ms: now.saturating_duration_since(p.at).as_millis() as u64,
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Keep synthetic times ahead of the real clock used for the receive race.
    fn fixture() -> (Instant, SyncSender<Reading>, Roots) {
        let start = Instant::now() + Duration::from_secs(3600);
        let (tx, rx) = mpsc::sync_channel(4);
        (start, tx, Roots::new(rx, start))
    }

    fn send(tx: &SyncSender<Reading>, at: Instant, local: u64, public: u64) {
        tx.try_send(Ok(Some(Pair { at, local, public }))).unwrap();
    }

    #[test]
    fn genesis_must_match_and_rejections_disclose_no_reply() {
        let reply =
            br#"{"jsonrpc":"2.0","id":1,"result":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"}"#;
        assert!(mainnet(decode(reply)).unwrap());
        assert!(!mainnet(decode(b"bad transport")).unwrap());
        let err = mainnet(Some("unexpected remote detail".into())).unwrap_err();
        assert_eq!(err.to_string(), "wrong validator or reference genesis");
    }

    #[test]
    fn exact_finalized_envelope_and_bounded_positive_integer() {
        assert_eq!(
            serde_json::from_str::<serde_json::Value>(SLOT).unwrap(),
            serde_json::json!({"id":1,"method":"getSlot","jsonrpc":"2.0","params":[{"commitment":"finalized"}]})
        );
        let body = br#"{"jsonrpc":"2.0","id":1,"result":483746271}"#;
        assert_eq!(decode::<NonZeroU64>(body).unwrap().get(), 483746271);
        for bad in [
            r#"["2.0",1,9]"#,
            r#"{"jsonrpc":"2.0","id":2,"result":9}"#,
            r#"{"jsonrpc":"2.0","id":true,"result":9}"#,
            r#"{"jsonrpc":"1.0","id":1,"result":9}"#,
            r#"{"jsonrpc":"2.0","id":1,"result":9,"error":null}"#,
            r#"{"jsonrpc":"2.0","id":1,"result":9,"result":10}"#,
            r#"{"jsonrpc":"2.0","id":1,"result":"9"}"#,
            r#"{"jsonrpc":"2.0","id":1,"result":9.0}"#,
            r#"{"jsonrpc":"2.0","id":1,"result":0}"#,
            r#"{"jsonrpc":"2.0","id":1,"result":-1}"#,
        ] {
            assert!(decode::<NonZeroU64>(bad.as_bytes()).is_none());
        }
        let mut padded = body.to_vec();
        padded.resize(MAX_REPLY, b' ');
        assert!(decode::<NonZeroU64>(&padded).is_some());
        padded.push(b' ');
        assert!(decode::<NonZeroU64>(&padded).is_none());
    }

    #[test]
    fn startup_grace_and_sampler_loss_are_bounded() {
        let (t, tx, mut roots) = fixture();
        tx.try_send(Ok(None)).unwrap();
        assert!(
            roots
                .sample(t + STARTUP - Duration::from_millis(1))
                .unwrap()
                .is_none()
        );
        assert!(roots.sample(t + STARTUP).is_err());

        let (t, tx, mut roots) = fixture();
        send(&tx, t, 42, 42);
        roots.sample(t).unwrap();
        drop(tx);
        assert!(roots.sample(t + PERIOD).is_err());
    }

    #[test]
    fn crossed_tick_and_failed_poll_keep_actual_observation_time() {
        let (t, tx, mut roots) = fixture();
        let at = t + Duration::from_millis(1);
        send(&tx, at, 41, 42);
        let first = roots.sample(t).unwrap().unwrap();
        assert_eq!((first.local, first.public, first.age_ms), (41, 42, 0));
        tx.try_send(Ok(None)).unwrap();
        assert_eq!(roots.sample(at + FRESH).unwrap().unwrap().age_ms, 13000);
        assert!(roots.sample(at + FRESH + Duration::from_millis(1)).is_err());
    }

    #[test]
    fn regressions_count_pairs_instead_of_observer_ticks() {
        let (t, tx, mut roots) = fixture();
        send(&tx, t, 40, 42);
        send(&tx, t + PERIOD, 41, 40);
        roots.sample(t + PERIOD).unwrap();
        roots.sample(t + PERIOD + Duration::from_secs(1)).unwrap();
        send(&tx, t + PERIOD * 2, 42, 42);
        roots.sample(t + PERIOD * 2).unwrap();
        send(&tx, t + PERIOD * 3, 43, 40);
        send(&tx, t + PERIOD * 4, 44, 41);
        assert!(roots.sample(t + PERIOD * 4).is_err());

        let (t, tx, mut roots) = fixture();
        send(&tx, t, 42, 42);
        send(&tx, t + PERIOD, 41, 43);
        send(&tx, t + PERIOD * 2, 44, 44);
        assert!(roots.sample(t + PERIOD * 2).is_err());
    }

    #[test]
    fn stalled_local_root_fails_despite_fresh_pairs() {
        let (t, tx, mut roots) = fixture();
        for i in 0..4 {
            send(&tx, t + PERIOD * i, 40, 40 + u64::from(i));
        }
        roots.sample(t + GRACE - Duration::from_millis(1)).unwrap();
        assert!(roots.sample(t + GRACE).is_err());
    }

    #[test]
    fn lag_is_absolute_and_recovery_must_precede_deadline() {
        for (local, public) in [(100, 132), (132, 100)] {
            let (t, tx, mut roots) = fixture();
            for i in 0..4 {
                send(
                    &tx,
                    t + PERIOD * i,
                    local + u64::from(i),
                    public + u64::from(i),
                );
            }
            roots.sample(t + GRACE - Duration::from_millis(1)).unwrap();
            assert!(roots.sample(t + GRACE).is_err());

            let (t, tx, mut roots) = fixture();
            send(&tx, t, local * 2, public * 2);
            assert!(roots.sample(t).is_err());
        }

        let (t, tx, mut roots) = fixture();
        send(&tx, t, 40, 49);
        send(&tx, t + PERIOD * 2, 44, 52);
        send(&tx, t + PERIOD * 4, 51, 60);
        roots.sample(t + PERIOD * 4).unwrap();
        send(&tx, t + PERIOD * 6, 60, 69);
        send(&tx, t + PERIOD * 8, 70, 70);
        assert!(roots.sample(t + PERIOD * 8).is_err());
    }
}
