//! OpenSSH owns authentication and multiplexing. No remote PTY. Only the
//! fixed bootstrap and endpoint helper are executed on the remote machine.
use super::*;
use std::{
    io::Read,
    process::{Child, Command, Stdio},
    sync::mpsc,
    time::Instant,
};
const LOGIN: &str = "printf '%s\\n' GS_MASTER_1; exec cat >/dev/null";
const HELPER: &str = r#"if command -v generation-supervisor >/dev/null 2>&1; then exec generation-supervisor __connect; elif [ -x "$HOME/.local/bin/generation-supervisor" ]; then exec "$HOME/.local/bin/generation-supervisor" __connect; else exec "$HOME/.cargo/bin/generation-supervisor" __connect; fi"#;
#[derive(clap::Args, Clone)]
pub struct Connect {
    /// OpenSSH alias or user@host. Use --local for direct IPC.
    #[arg(required_unless_present = "local")]
    host: Option<String>,
    /// Absolute, quoted ~/ path, or unambiguous state directory name.
    directory: Option<String>,
    #[arg(long, conflicts_with = "directory")]
    dir: Option<String>,
    #[arg(long)]
    campaign: Option<Uuid>,
    #[arg(short='p',long,conflicts_with="local",value_parser=clap::value_parser!(u16).range(1..))]
    port: Option<u16>,
    #[arg(short = 'i', long, conflicts_with = "local")]
    identity: Option<PathBuf>,
    #[arg(long, conflicts_with = "host")]
    local: bool,
    /// Print one dashboard frame without entering raw mode.
    #[arg(long)]
    once: bool,
}
struct Process(Child);
impl Drop for Process {
    fn drop(&mut self) {
        self.0.stdin.take();
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}
struct Master {
    child: Process,
    _dir: tempfile::TempDir,
    ctrl: PathBuf,
    local: PathBuf,
    quiet: bool,
}
fn until(deadline: Instant) -> Result<Duration> {
    deadline
        .checked_duration_since(Instant::now())
        .context("connection timed out")
}
fn ssh(quiet: bool) -> Command {
    let mut c = Command::new("ssh");
    c.stdin(Stdio::piped()).stdout(Stdio::piped());
    if quiet {
        c.stderr(Stdio::null())
            .env("SSH_ASKPASS_REQUIRE", "never")
            .env_remove("SSH_ASKPASS")
            .env_remove("DISPLAY");
    }
    c
}
fn host(name: &str) -> Result<&str> {
    ensure!(
        !name.is_empty()
            && !name.starts_with('-')
            && name.len() <= 512
            && name
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"@.:-_[]".contains(&b)),
        "invalid SSH destination"
    );
    Ok(name)
}
fn bootstrap(ssh_out: impl Read) -> Result<()> {
    let mut buf = Vec::new();
    let mut input = BufReader::new(ssh_out.take(MAX as u64));
    while input.read_until(b'\n', &mut buf)? > 0 {
        if buf == b"GS_MASTER_1\n" {
            return Ok(());
        }
        buf.clear();
    }
    anyhow::bail!("SSH did not confirm login")
}
impl Master {
    fn login(opts: &Connect, quiet: bool, stop: &AtomicBool) -> Result<Self> {
        let target = host(opts.host.as_deref().context("missing host")?)?;
        let dir = tempfile::Builder::new()
            .prefix("gsc-")
            .permissions(std::os::unix::fs::PermissionsExt::from_mode(0o700))
            .tempdir_in("/tmp")?;
        state::private(dir.path())?;
        let ctrl = dir.path().join("c");
        let local = dir.path().join("s");
        let mut cmd = ssh(quiet);
        cmd.arg("-S").arg(&ctrl).args([
            "-T",
            "-oControlMaster=yes",
            "-oControlPersist=no",
            "-oClearAllForwardings=yes",
            "-oForwardAgent=no",
            "-oForwardX11=no",
            "-oExitOnForwardFailure=yes",
            "-oConnectTimeout=10",
            "-oServerAliveInterval=10",
            "-oServerAliveCountMax=2",
        ]);
        if let Some(p) = opts.port {
            cmd.arg("-p").arg(p.to_string());
        }
        if let Some(ref key) = opts.identity {
            cmd.arg("-i").arg(key);
        }
        if quiet {
            cmd.args(["-oBatchMode=yes", "-oStrictHostKeyChecking=yes"]);
        } else {
            eprintln!("Connecting to {target}. Complete any SSH prompts here.");
            cmd.arg("-oBatchMode=no");
        }
        let mut child = Process(cmd.args(["--", target, LOGIN]).spawn()?);
        let stdout = child.0.stdout.take().unwrap();
        let (send, recv) = mpsc::channel();
        thread::spawn(move || {
            let _ = send.send(bootstrap(stdout));
        });
        wait(
            recv,
            quiet.then(|| Instant::now() + Duration::from_secs(30)),
            stop,
        )??;
        Ok(Self {
            child,
            _dir: dir,
            ctrl,
            local,
            quiet,
        })
    }
    fn command(
        &self,
        mut cmd: Command,
        deadline: Instant,
        body: Option<&Select>,
        stop: &AtomicBool,
    ) -> Result<Vec<u8>> {
        let mut task = Process(cmd.spawn()?);
        let stdin = task.0.stdin.take();
        if let Some(sel) = body {
            let mut data = vec![];
            write_json(&mut data, sel, MAX)?;
            let mut pipe = stdin.unwrap();
            thread::spawn(move || {
                let _ = pipe.write_all(&data);
            });
        } else {
            drop(stdin);
        }
        let out = task.0.stdout.take().unwrap();
        let (tx, rx) = mpsc::channel();
        thread::spawn(move || {
            let mut buf = Vec::new();
            let _ = tx.send(out.take(MAX as u64 + 1).read_to_end(&mut buf).map(|_| buf));
        });
        let buf = wait(rx, Some(deadline), stop)??;
        ensure!(buf.len() <= MAX, "oversized SSH response");
        loop {
            if let Some(status) = task.0.try_wait()? {
                ensure!(
                    status.success(),
                    "SSH command failed. Install a compatible generation-supervisor on the remote PATH or in ~/.local/bin"
                );
                break;
            }
            until(deadline)?;
            ensure!(!stop.load(Ordering::Acquire), "cancelled");
            thread::sleep(Duration::from_millis(20));
        }
        Ok(buf)
    }
    fn lookup(
        &self,
        target: &str,
        sel: &Select,
        deadline: Instant,
        stop: &AtomicBool,
    ) -> Result<Vec<Endpoint>> {
        let mut cmd = ssh(self.quiet);
        cmd.arg("-S").arg(&self.ctrl).args([
            "-oControlMaster=no",
            "-oProxyCommand=false",
            "-oBatchMode=yes",
            "-oForwardAgent=no",
            "-oForwardX11=no",
            "-oClearAllForwardings=yes",
            "-T",
            "--",
            target,
            HELPER,
        ]);
        let out = self.command(cmd, deadline, Some(sel), stop)?;
        parse_endpoints(&out)
    }
    fn forward(
        &self,
        target: &str,
        ep: &Endpoint,
        deadline: Instant,
        stop: &AtomicBool,
    ) -> Result<()> {
        let mut cmd = ssh(self.quiet);
        cmd.args(["-F", "/dev/null", "-S"])
            .arg(&self.ctrl)
            .args(["-O", "forward", "-oStreamLocalBindUnlink=yes", "-L"])
            .arg(format!(
                "{}:{}",
                check_socket(&self.local)?,
                check_socket(&ep.socket)?
            ))
            .args(["--", target]);
        self.command(cmd, deadline, None, stop)?;
        Ok(())
    }
}
fn wait<T>(rx: mpsc::Receiver<T>, deadline: Option<Instant>, stop: &AtomicBool) -> Result<T> {
    loop {
        if let Some(t) = deadline {
            until(t)?;
        }
        ensure!(!stop.load(Ordering::Acquire), "cancelled");
        match rx.recv_timeout(Duration::from_millis(100)) {
            Ok(v) => return Ok(v),
            Err(mpsc::RecvTimeoutError::Timeout) => continue,
            _ => anyhow::bail!("SSH reader stopped"),
        }
    }
}
fn parse_endpoints(raw: &[u8]) -> Result<Vec<Endpoint>> {
    ensure!(
        raw.len() <= MAX && raw.ends_with(b"\n"),
        "invalid SSH handshake length"
    );
    let line = raw[..raw.len() - 1].rsplit(|b| *b == b'\n').next().unwrap();
    let rows: Vec<Endpoint> = serde_json::from_slice(
        line.strip_prefix(PREFIX.as_bytes())
            .context("missing endpoint response")?,
    )?;
    for ep in &rows {
        ensure!(
            ep.version == VERSION
                && ep.generation > 0
                && clean(&ep.dir)
                && Path::new(&ep.dir).is_absolute(),
            "invalid remote campaign"
        );
        check_socket(&ep.socket)?;
    }
    Ok(rows)
}
fn select(mut list: Vec<Endpoint>, sel: &Select, interactive: bool) -> Result<Endpoint> {
    if let Some(id) = sel.campaign {
        list.retain(|e| e.campaign == id);
    }
    ensure!(
        !list.is_empty(),
        "no matching daemon. Start the remote service or run --listen"
    );
    if list.len() == 1 {
        return Ok(list.remove(0));
    }
    ensure!(
        interactive && sel.dir.is_none() && sel.campaign.is_none(),
        "ambiguous campaign. Use --campaign UUID or an absolute directory"
    );
    for (i, row) in list.iter().enumerate() {
        eprintln!("  {}  {}  {}", i + 1, row.campaign, row.dir);
    }
    eprint!("Choose a campaign [1–{}] ", list.len());
    let mut input = String::new();
    io::stdin().read_line(&mut input)?;
    let n: usize = input.trim().parse()?;
    ensure!((1..=list.len()).contains(&n), "invalid selection");
    Ok(list.remove(n - 1))
}
struct Session {
    master: Option<Master>,
    ep: Endpoint,
    socket: BufReader<UnixStream>,
    id: u64,
    view: Option<Bookmark>,
}
impl Session {
    fn start(
        opts: &Connect,
        bound: Option<Uuid>,
        view: Option<Bookmark>,
        quiet: bool,
        stop: &AtomicBool,
    ) -> Result<Self> {
        let sel = Select {
            version: VERSION,
            dir: if bound.is_some() {
                None
            } else {
                opts.dir.clone().or_else(|| opts.directory.clone())
            },
            campaign: bound.or(opts.campaign),
        };
        let master = (!opts.local)
            .then(|| Master::login(opts, quiet, stop))
            .transpose()?;
        let deadline = Instant::now() + Duration::from_secs(30);
        let target = opts.host.as_deref().unwrap_or_default();
        let list = if let Some(m) = &master {
            m.lookup(target, &sel, deadline, stop)?
        } else {
            discover(&sel)?
        };
        let selected = select(
            list,
            &sel,
            !opts.once && !quiet && io::stdin().is_terminal(),
        )?;
        let where_to = if let Some(m) = &master {
            m.forward(target, &selected, deadline, stop)?;
            &m.local
        } else {
            &selected.socket
        };
        let (ep, socket) = open(where_to)?;
        ensure!(ep == selected, "campaign changed during connection");
        let mut out = Self {
            master,
            ep,
            socket,
            id: 0,
            view,
        };
        out.screen((80, 24), None)?;
        until(deadline)?;
        Ok(out)
    }
    fn screen(&mut self, (w, h): (u16, u16), key: Option<String>) -> Result<Vec<Row>> {
        if let Some(ref mut m) = self.master {
            ensure!(m.child.0.try_wait()?.is_none(), "SSH disconnected")
        }
        self.id += 1;
        let req = Request {
            version: VERSION,
            id: self.id,
            campaign: self.ep.campaign,
            generation: self.ep.generation,
            width: w.min(512),
            height: h.clamp(1, 200),
            key,
            restore: if self.id == 1 {
                self.view.clone()
            } else {
                None
            },
        };
        write_json(self.socket.get_mut(), &req, 4096)?;
        let reply: Response = frame(&mut self.socket, SCREEN)?;
        ensure!(
            reply.version == VERSION
                && reply.id == req.id
                && reply.campaign == req.campaign
                && reply.generation == req.generation
                && reply.rows.len() <= req.height as usize,
            "stale remote response"
        );
        self.view = reply.view;
        reply
            .rows
            .into_iter()
            .map(|row| {
                Ok(Line::from(
                    row.into_iter().map(Ink::span).collect::<Result<Vec<_>>>()?,
                ))
            })
            .collect()
    }
}
fn input(k: KeyCode) -> Option<String> {
    Some(
        match k {
            KeyCode::Up => "up",
            KeyCode::Down => "down",
            KeyCode::Tab | KeyCode::Right => "right",
            KeyCode::BackTab | KeyCode::Left => "left",
            KeyCode::Esc => "esc",
            KeyCode::Backspace => "back",
            KeyCode::PageUp => "pgup",
            KeyCode::PageDown => "pgdn",
            KeyCode::Home => "home",
            KeyCode::End => "end",
            KeyCode::Enter => "enter",
            KeyCode::Char(c) if "0123456789/jkpdrf".contains(c) => return Some(c.to_string()),
            _ => return None,
        }
        .to_string(),
    )
}
// At most one request is in flight. The UI never queues commands over an
// outage and the worker discards an unacknowledged request on disconnect.
type Update = ((u16, u16), Option<String>);
fn pump(
    opts: Connect,
    mut session: Session,
    rx: mpsc::Receiver<Update>,
    tx: mpsc::Sender<Option<(Vec<Row>, Option<Bookmark>)>>,
    stop: &AtomicBool,
) -> Result<()> {
    let id = session.ep.campaign;
    while let Ok((size, key)) = rx.recv() {
        match session.screen(size, key) {
            Ok(rows) => tx.send(Some((rows, session.view.clone())))?,
            Err(_) => {
                let view = session.view.clone();
                drop(session);
                tx.send(None)?;
                let mut delay = 1;
                loop {
                    for _ in 0..delay * 10 {
                        if stop.load(Ordering::Acquire) {
                            return Ok(());
                        }
                        thread::sleep(Duration::from_millis(100));
                    }
                    if let Ok(mut new) = Session::start(&opts, Some(id), view.clone(), true, stop)
                        && let Ok(rows) = new.screen(size, None)
                    {
                        session = new;
                        tx.send(Some((rows, session.view.clone())))?;
                        break;
                    }
                    delay = (delay * 2).min(15);
                }
            }
        }
    }
    Ok(())
}
fn display(
    opts: &Connect,
    session: Session,
    quit: &AtomicBool,
    view: &mut Option<Bookmark>,
) -> Result<bool> {
    terminal::enable_raw_mode()?;
    let _guard = RestoreTerminal;
    execute!(io::stdout(), EnterAlternateScreen)?;
    let mut term = Terminal::new(CrosstermBackend::new(io::stdout()))?;
    let (submit, rx) = mpsc::channel();
    let (tx, output) = mpsc::channel();
    let stop = AtomicBool::new(false);
    thread::scope(|scope| {
        scope.spawn(|| {
            let _ = pump(opts.clone(), session, rx, tx, &stop);
        });
        let result = (|| -> Result<bool> {
            let mut next = Instant::now();
            let mut waiting = false;
            let mut offline = false;
            let mut queue = std::collections::VecDeque::new();
            let mut rows = vec![Line::from(" Loading dashboard…").fg(AQUA)];
            while !quit.load(Ordering::Acquire) {
                match output.try_recv() {
                    Ok(Some((data, bookmark))) => {
                        rows = data;
                        *view = bookmark;
                        offline = false;
                        waiting = false;
                        next = Instant::now() + Duration::from_secs(1);
                    }
                    Ok(None) => {
                        offline = true;
                        queue.clear();
                        rows = vec![
                            Line::from(" Disconnected. Reconnecting…  F6 login  q close").fg(GOLD),
                            Line::from(" Verify the last command before repeating it."),
                        ];
                    }
                    Err(mpsc::TryRecvError::Empty) => {}
                    Err(_) => anyhow::bail!("connection worker ended"),
                }
                term.draw(|frame| {
                    let a = frame.area();
                    for (i, line) in rows.iter().take(a.height as usize).enumerate() {
                        frame.render_widget(
                            Paragraph::new(line.clone()),
                            Rect::new(a.x, a.y + i as u16, a.width, 1),
                        );
                    }
                })?;
                if event::poll(Duration::from_millis(60))?
                    && let Event::Key(k) = event::read()?
                    && k.kind != KeyEventKind::Release
                {
                    if k.code == KeyCode::Char('q')
                        || k.modifiers.contains(KeyModifiers::CONTROL)
                            && matches!(k.code, KeyCode::Char('d' | 'c'))
                    {
                        return Ok(false);
                    }
                    if k.code == KeyCode::F(6) {
                        return Ok(true);
                    }
                    if !offline
                        && queue.len() < 32
                        && (k.kind == KeyEventKind::Press
                            || matches!(
                                k.code,
                                KeyCode::Up | KeyCode::Down | KeyCode::PageUp | KeyCode::PageDown
                            ))
                        && let Some(action) = input(k.code)
                    {
                        queue.push_back(action);
                    }
                }
                if !waiting && (next <= Instant::now() || !queue.is_empty()) {
                    submit.send((terminal::size()?, queue.pop_front()))?;
                    waiting = true;
                }
            }
            Ok(false)
        })();
        stop.store(true, Ordering::Release);
        drop(submit);
        result
    })
}
pub fn run(opts: Connect, stop: &AtomicBool) -> Result<()> {
    let mut chosen = None;
    let mut view = None;
    loop {
        let mut session = Session::start(&opts, chosen, view.clone(), false, stop)?;
        chosen = Some(session.ep.campaign);
        if opts.once || !io::stdout().is_terminal() || !io::stdin().is_terminal() {
            for row in session.screen((150, 48), None)? {
                println!("{row}");
            }
            return Ok(());
        }
        if !display(&opts, session, stop, &mut view)? {
            return Ok(());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn endpoint() -> Endpoint {
        Endpoint {
            version: VERSION,
            campaign: Uuid::new_v4(),
            dir: "/home/user/test".into(),
            socket: "/run/user/1000/gs/test.sock".into(),
            generation: 10,
        }
    }
    #[test]
    fn only_bounded_final_discovery_frames_can_select_a_campaign() -> Result<()> {
        let a = endpoint();
        let b = endpoint();
        let line = format!(
            "login banner\n{PREFIX}{}\n",
            serde_json::to_string(&vec![&a, &b])?
        );
        let options = parse_endpoints(line.as_bytes())?;
        let sel = Select {
            version: VERSION,
            campaign: Some(a.campaign),
            dir: None,
        };
        assert_eq!(select(options.clone(), &sel, false)?, a);
        assert!(select(options, &Select::default(), false).is_err());
        assert!(select(vec![b], &sel, false).is_err());
        assert!(parse_endpoints(format!("{line}noise\n").as_bytes()).is_err());
        assert!(parse_endpoints(&vec![b' '; MAX + 1]).is_err());
        let mut bad = a;
        bad.version += 1;
        assert!(
            parse_endpoints(format!("{PREFIX}{}\n", serde_json::to_string(&[bad])?).as_bytes())
                .is_err()
        );
        assert!(bootstrap(b"banner\nGS_MASTER_1\n".as_slice()).is_ok());
        assert!(bootstrap(b"banner GS_MASTER_1\n".as_slice()).is_err());
        Ok(())
    }
    #[test]
    fn socket_forwarding_grammar_and_terminal_controls_are_closed() {
        for bad in [
            "",
            "-E/tmp",
            "host\n",
            "root@host --port 42",
            "a;b",
            "$(id)",
        ] {
            assert!(host(bad).is_err());
        }
        for ok in ["user@my-host", "host", "::1"] {
            host(ok).unwrap();
        }
        for p in [
            "relative",
            "/tmp/../sock",
            "/s:22",
            "/s%h",
            "/x\\y",
            "/[x]",
            "/a\u{1b}",
        ] {
            assert!(check_socket(Path::new(p)).is_err());
        }
        assert!(Ink("\u{1b}[m".into(), None, 0).span().is_err());
        assert!(frame::<u8>(&b"1"[..], 20).is_err());
        assert!(frame::<u8>(&b"11\n"[..], 2).is_err());
        assert!(key("resume").is_err());
    }
    #[test]
    fn reconnect_restores_only_navigation() {
        let first = Browser {
            tab: 1,
            selected: Some("epoch:1002".into()),
            jump: Some("100".into()),
            ..Browser::default()
        };
        let nav = Bookmark::save(&first);
        let mut second = Browser::default();
        nav.clone().apply(&mut second).unwrap();
        assert_eq!(Bookmark::save(&second), nav);
        assert!(
            Bookmark {
                jump: Some("p".into()),
                ..nav.clone()
            }
            .apply(&mut second)
            .is_err()
        );
        assert!(
            Bookmark {
                tab: TABS.len(),
                ..nav
            }
            .apply(&mut second)
            .is_err()
        );
        assert!(
            serde_json::from_str::<Bookmark>(
                r#"{"tab":0,"index":0,"detail":false,"scroll":0,"key":"r"}"#
            )
            .is_err()
        );
    }
}
