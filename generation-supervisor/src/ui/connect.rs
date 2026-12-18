//! Private, generation-fenced attachment. The socket exports only dashboard
//! spans and a fixed set of key actions. No SQL, filesystem or shell protocol.
use super::*;
use anyhow::{Context, ensure};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use std::{
    fs,
    io::{BufRead, BufReader, Write},
    os::unix::{
        fs::{FileTypeExt, MetadataExt},
        net::{UnixListener, UnixStream},
    },
    path::{Path, PathBuf},
    sync::{Arc, atomic::AtomicUsize},
    thread,
};
use uuid::Uuid;
mod ssh;
pub use ssh::{Connect, run};

const VERSION: u8 = 1;
const PREFIX: &str = "GS_CONNECT_1 ";
const MAX: usize = 65536;
const SCREEN: usize = 4 * 1024 * 1024;
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Select {
    version: u8,
    dir: Option<String>,
    campaign: Option<Uuid>,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Endpoint {
    version: u8,
    socket: PathBuf,
    campaign: Uuid,
    dir: String,
    generation: i64,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    version: u8,
    id: u64,
    campaign: Uuid,
    generation: i64,
    width: u16,
    height: u16,
    key: Option<String>,
    #[serde(default)]
    restore: Option<Bookmark>,
}
#[derive(Serialize, Deserialize)]
struct Response {
    version: u8,
    id: u64,
    campaign: Uuid,
    generation: i64,
    rows: Vec<Vec<Ink>>,
    #[serde(default)]
    view: Option<Bookmark>,
}

/// Persist only navigation, never pending actions. A reconnect is pinned to
/// the same campaign UUID but may observe a newer controller generation.
#[derive(Default, Clone, Serialize, Deserialize, Debug, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Bookmark {
    tab: usize,
    index: usize,
    detail: bool,
    scroll: usize,
    selected: Option<String>,
    jump: Option<String>,
}
impl Bookmark {
    fn save(v: &Browser) -> Self {
        Self {
            tab: v.tab,
            index: v.index,
            detail: v.detail,
            scroll: v.scroll,
            selected: v.selected.clone(),
            jump: v.jump.clone(),
        }
    }
    fn apply(self, v: &mut Browser) -> Result<()> {
        ensure!(
            self.tab < TABS.len()
                && self
                    .selected
                    .as_ref()
                    .is_none_or(|s| s.len() <= 512 && clean(s))
                && self
                    .jump
                    .as_ref()
                    .is_none_or(|s| s.len() <= 7 && s.bytes().all(|b| b.is_ascii_digit())),
            "invalid dashboard selection"
        );
        v.tab = self.tab;
        v.index = self.index;
        v.scroll = self.scroll;
        v.detail = self.detail;
        v.selected = self.selected;
        v.jump = self.jump;
        Ok(())
    }
}

#[derive(Serialize, Deserialize)]
struct Ink(String, Option<[u8; 3]>, u16);
fn clean(s: &str) -> bool {
    !s.chars().any(char::is_control)
}
impl Ink {
    fn from(text: String, style: Style) -> Self {
        let rgb = match style.fg {
            Some(Color::Rgb(r, g, b)) => Some([r, g, b]),
            Some(Color::Red) => Some([255, 0, 0]),
            _ => None,
        };
        Self(
            text.chars().filter(|c| !c.is_control()).collect(),
            rgb,
            style.add_modifier.bits(),
        )
    }
    fn span(self) -> Result<Span<'static>> {
        ensure!(clean(&self.0), "unexpected terminal controls");
        let style = Style::default()
            .fg(self.1.map_or(TEXT, |[r, g, b]| Color::Rgb(r, g, b)))
            .add_modifier(ratatui::style::Modifier::from_bits_truncate(self.2));
        Ok(Span::styled(self.0, style))
    }
}
fn frame<T: DeserializeOwned>(r: impl BufRead, limit: usize) -> Result<T> {
    let mut buf = Vec::new();
    r.take(limit as u64 + 1).read_until(b'\n', &mut buf)?;
    ensure!(
        buf.len() <= limit && buf.last() == Some(&b'\n'),
        "connection ended or frame too large"
    );
    Ok(serde_json::from_slice(&buf)?)
}
fn write_json(w: &mut impl Write, v: &impl Serialize, limit: usize) -> Result<()> {
    let mut raw = serde_json::to_vec(v)?;
    raw.push(b'\n');
    ensure!(raw.len() <= limit, "frame too large");
    w.write_all(&raw)?;
    w.flush()?;
    Ok(())
}
fn check_socket(p: &Path) -> Result<&str> {
    let s = p.to_str().context("socket must be UTF-8")?;
    ensure!(
        s.len() < 108
            && p.is_absolute()
            && clean(s)
            && !s.contains([':', '%', '\\', '[', ']'])
            && p.components().all(|c| matches!(
                c,
                std::path::Component::RootDir | std::path::Component::Normal(_)
            )),
        "unsafe socket path"
    );
    Ok(s)
}
fn peer(stream: &UnixStream) -> Result<()> {
    use std::os::fd::AsRawFd;
    let mut cred = libc::ucred {
        pid: 0,
        uid: 0,
        gid: 0,
    };
    let mut len = std::mem::size_of_val(&cred) as libc::socklen_t;
    // SAFETY: cred and len have the Linux SO_PEERCRED ABI.
    unsafe {
        ensure!(
            libc::getsockopt(
                stream.as_raw_fd(),
                libc::SOL_SOCKET,
                libc::SO_PEERCRED,
                (&mut cred as *mut libc::ucred).cast(),
                &mut len
            ) == 0
                && len as usize == std::mem::size_of_val(&cred)
                && cred.uid == libc::geteuid(),
            "untrusted peer"
        );
    }
    Ok(())
}
fn runtime() -> Result<PathBuf> {
    let d = PathBuf::from(format!(
        "/run/user/{}/generation-supervisor/connect",
        unsafe { libc::geteuid() }
    ));
    state::private(&d)?;
    Ok(d)
}
fn key(s: &str) -> Result<KeyCode> {
    Ok(match s {
        "up" => KeyCode::Up,
        "down" => KeyCode::Down,
        "home" => KeyCode::Home,
        "end" => KeyCode::End,
        "pgup" => KeyCode::PageUp,
        "pgdn" => KeyCode::PageDown,
        "left" => KeyCode::Left,
        "right" => KeyCode::Right,
        "enter" => KeyCode::Enter,
        "esc" => KeyCode::Esc,
        "back" => KeyCode::Backspace,
        _ if s.len() == 1 && "0123456789/jkpdrf".contains(s) => {
            KeyCode::Char(s.chars().next().unwrap())
        }
        _ => anyhow::bail!("unsupported action"),
    })
}
fn serve(endpoint: &Endpoint, mut stream: UnixStream, stop: &AtomicBool) -> Result<()> {
    peer(&stream)?;
    stream.set_read_timeout(Some(Duration::from_secs(15)))?;
    stream.set_write_timeout(Some(Duration::from_secs(5)))?;
    let db = State::open(Path::new(&endpoint.dir), None, false)?;
    let current = || -> Result<()> {
        ensure!(
            !stop.load(Ordering::Acquire)
                && db.config.id == endpoint.campaign
                && engine::controller(&db.conn)? == Some(endpoint.generation),
            "generation changed"
        );
        Ok(())
    };
    current()?;
    write_json(&mut stream, endpoint, MAX)?;
    let mut stream = BufReader::new(stream);
    let mut browser = Browser {
        attached: true,
        ..Default::default()
    };
    let mut view = None::<View>;
    let mut usage = usage::Window::default();
    let mut last = -1i64;
    for id in 1.. {
        let request: Request = frame(&mut stream, 4096)?;
        current()?;
        ensure!(
            request.id == id
                && request.version == VERSION
                && request.campaign == endpoint.campaign
                && request.generation == endpoint.generation
                && request.width <= 512
                && request.height <= 200,
            "invalid dashboard request"
        );
        if let Some(state) = request.restore {
            ensure!(
                id == 1 && request.key.is_none(),
                "unexpected dashboard restore"
            );
            state.apply(&mut browser)?;
        }
        if let Some(input) = &request.key {
            browser.key(key(input)?, &db)?;
        }
        let ver = db
            .conn
            .pragma_query_value(None, "data_version", |r| r.get::<_, i64>(0))?;
        if ver != last || view.is_none() {
            let mut next = View::read(&db)?;
            if let Some(prev) = &view {
                next.track_readback(prev);
            }
            view = Some(next);
            last = ver;
        }
        let v = view.as_mut().unwrap();
        v.at = state::now();
        v.host_average = usage.read();
        let rows = browser
            .compose(v, request.width as usize, request.height as usize)
            .into_iter()
            .take(request.height as usize)
            .map(|line| {
                line.spans
                    .into_iter()
                    .map(|span| Ink::from(span.content.into_owned(), line.style.patch(span.style)))
                    .collect()
            })
            .collect();
        write_json(
            stream.get_mut(),
            &Response {
                version: VERSION,
                id,
                campaign: endpoint.campaign,
                generation: endpoint.generation,
                rows,
                view: Some(Bookmark::save(&browser)),
            },
            SCREEN,
        )?;
    }
    Ok(())
}
pub struct Listener {
    path: PathBuf,
    stop: Arc<AtomicBool>,
    handle: Option<thread::JoinHandle<()>>,
}
impl Drop for Listener {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Release);
        if let Some(h) = self.handle.take() {
            let _ = h.join();
        }
        let _ = fs::remove_file(&self.path);
    }
}
/// Start only under the campaign's writer lock.
pub fn listen(db: &State) -> Result<Listener> {
    let path = runtime()?.join(format!("{}.sock", db.config.id));
    check_socket(&path)?;
    if let Ok(m) = fs::symlink_metadata(&path) {
        ensure!(
            m.file_type().is_socket()
                && m.uid() == unsafe { libc::geteuid() }
                && UnixStream::connect(&path)
                    .is_err_and(|e| e.kind() == io::ErrorKind::ConnectionRefused),
            "socket in use"
        );
        fs::remove_file(&path)?;
    }
    let socket = UnixListener::bind(&path)?;
    socket.set_nonblocking(true)?;
    let stop = Arc::new(AtomicBool::new(false));
    let done = stop.clone();
    let ep = Endpoint {
        version: VERSION,
        socket: path.clone(),
        campaign: db.config.id,
        dir: db.dir.to_str().context("invalid state path")?.to_string(),
        generation: db.generation,
    };
    let handle = thread::spawn(move || {
        let clients = Arc::new(AtomicUsize::new(0));
        while !done.load(Ordering::Acquire) {
            if let Ok((conn, _)) = socket.accept() {
                if clients.load(Ordering::Relaxed) >= 16 {
                    continue;
                }
                clients.fetch_add(1, Ordering::Relaxed);
                let (count, ep, done) = (clients.clone(), ep.clone(), done.clone());
                if thread::Builder::new()
                    .name("dashboard".into())
                    .spawn(move || {
                        let _ = serve(&ep, conn, &done);
                        count.fetch_sub(1, Ordering::Relaxed);
                    })
                    .is_err()
                {
                    clients.fetch_sub(1, Ordering::Relaxed);
                }
            } else {
                thread::sleep(Duration::from_millis(60));
            }
        }
    });
    Ok(Listener {
        path,
        stop,
        handle: Some(handle),
    })
}
fn open(p: &Path) -> Result<(Endpoint, BufReader<UnixStream>)> {
    check_socket(p)?;
    let s = UnixStream::connect(p)?;
    peer(&s)?;
    s.set_read_timeout(Some(Duration::from_secs(5)))?;
    s.set_write_timeout(Some(Duration::from_secs(5)))?;
    let mut r = BufReader::new(s);
    let ep: Endpoint = frame(&mut r, MAX)?;
    check_socket(&ep.socket)?;
    ensure!(
        ep.version == VERSION
            && ep.generation > 0
            && Path::new(&ep.dir).is_absolute()
            && clean(&ep.dir),
        "unsupported dashboard protocol"
    );
    Ok((ep, r))
}
fn discover(sel: &Select) -> Result<Vec<Endpoint>> {
    ensure!(sel.version == VERSION, "incompatible connect client");
    let dir = sel
        .dir
        .as_ref()
        .map(|d| -> Result<String> {
            ensure!(clean(d) && !d.is_empty(), "invalid directory");
            if let Some(tail) = d.strip_prefix("~/") {
                return Ok(
                    PathBuf::from(std::env::var_os("HOME").context("missing home")?)
                        .join(tail)
                        .to_str()
                        .context("invalid home")?
                        .to_owned(),
                );
            }
            Ok(d.clone())
        })
        .transpose()?;
    let mut out = Vec::new();
    for p in fs::read_dir(runtime()?)? {
        let p = p?;
        if !p.file_type()?.is_socket() {
            continue;
        }
        let Ok((ep, _)) = open(&p.path()) else {
            continue;
        };
        if p.path() == ep.socket
            && sel.campaign.is_none_or(|id| ep.campaign == id)
            && dir.as_ref().is_none_or(|d| {
                &ep.dir == d || Path::new(&ep.dir).file_name().and_then(|s| s.to_str()) == Some(d)
            })
        {
            out.push(ep);
        }
    }
    out.sort_by_key(|e| e.campaign);
    Ok(out)
}
pub fn helper() -> Result<()> {
    let sel: Select = frame(io::stdin().lock(), MAX)?;
    let out = discover(&sel)?;
    let body = serde_json::to_string(&out)?;
    ensure!(
        body.len() + PREFIX.len() < MAX,
        "too many sessions, specify a campaign"
    );
    println!("{PREFIX}{body}");
    Ok(())
}
