//! Exact E229 A+B evidence capture. No repair, replay, block fetch or source acceptance.
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::{
        fd::{AsRawFd, FromRawFd},
        unix::{
            fs::{MetadataExt, OpenOptionsExt},
            process::CommandExt,
        },
    },
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
const KIT: &str = "/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-dec13-v2";
const UNIT: &str = "horizon229-98997265-diagnostic-ab-dec13-v2.service";
const OLD_UNIT: &str = "horizon-qualify-229-99001853-retained-disk-v5.service";
const OLD_IID: &str = "2402d10cd5884ddcb55eb3f7ce3473d3";
const BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
const SIG: &str =
    "4hMS9SJ8TAwnjXW15u6wFJhrmjuE95eqtu7TV5VECCHdghUQ3mXChYqcQbdRr9SvwVDunVGd2AjKoy96ALaRus7Y";
const URL: &str = "https://api.mainnet-beta.solana.com";
const VOTE: &str = "Vote111111111111111111111111111111111111111";
const START: u64 = 1797199609572874;
const END: u64 = 1797199669629464;
const FAILURE: u64 = 1797199669572874;
const RAW: usize = 2 << 20;
const RPC: usize = 256 << 10;
const NOFOLLOW: i32 = 0o400000;
const CLOEXEC: i32 = 0o2000000;
const REVIEW: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_source_review/review.json"
);
const REVIEW_SHA: &str = "5cc0d5583290034b6f81714915076e0f430265405f55d0a50342a42114f7552b";
const PLAN_SHA: &str = "6f699639d79e4089502d5570be397ff0f3c5275d81eb565336ef431f31457b96";
unsafe extern "C" {
    fn fcntl(fd: i32, cmd: i32, ...) -> i32;
    fn kill(pid: i32, sig: i32) -> i32;
    fn openat(fd: i32, path: *const i8, flags: i32, ...) -> i32;
    fn sched_getaffinity(pid: i32, size: usize, mask: *mut u8) -> i32;
    fn getuid() -> u32;
    fn geteuid() -> u32;
}
fn hash(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
fn text<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v[k].as_str().with_context(|| format!("missing string {k}"))
}
fn num(v: &Value, k: &str) -> Result<u64> {
    v[k].as_u64()
        .with_context(|| format!("missing integer {k}"))
}
fn hx(s: &str, n: usize) -> bool {
    s.len() == n
        && s.bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}
fn identity(m: &fs::Metadata) -> Value {
    json!([
        m.dev(),
        m.ino(),
        m.len(),
        m.uid(),
        m.gid(),
        m.mode(),
        m.nlink(),
        m.mtime(),
        m.mtime_nsec(),
        m.ctime(),
        m.ctime_nsec()
    ])
}
fn immutable(path: &Path, sha: &str, limit: usize) -> Result<Vec<u8>> {
    ensure!(
        hx(sha, 64) && path.is_absolute() && path.canonicalize()? == path,
        "immutable path/hash"
    );
    let mut f = OpenOptions::new()
        .read(true)
        .custom_flags(NOFOLLOW | CLOEXEC)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == 0
            && m.gid() == 0
            && m.nlink() == 1
            && m.mode() & 0o022 == 0
            && m.len() <= limit as u64,
        "immutable identity"
    );
    let mut b = Vec::new();
    (&mut f).take(limit as u64 + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 == m.len()
            && hash(&b) == sha
            && identity(&m) == identity(&f.metadata()?)
            && identity(&m) == identity(&fs::symlink_metadata(path)?),
        "changed immutable input"
    );
    Ok(b)
}
fn reference(path: &Path) -> Result<Value> {
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_file() && m.len() <= 64 << 20,
        "reference regular/bounded"
    );
    let mut f = File::open(path)?;
    let mut b = Vec::new();
    (&mut f).take((64 << 20) + 1).read_to_end(&mut b)?;
    ensure!(b.len() as u64 == m.len(), "reference size changed");
    ensure!(
        identity(&m) == identity(&fs::symlink_metadata(path)?),
        "changing output"
    );
    Ok(json!({"path":path,"bytes":b.len(),"sha256":hash(&b),"identity":identity(&m)}))
}
struct Output {
    file: File,
    path: PathBuf,
    dev: u64,
    ino: u64,
    bytes: usize,
}
impl Output {
    fn new(dev: u64, ino: u64) -> Result<Self> {
        let path = Path::new(KIT).join("output");
        ensure!(path.canonicalize()? == path, "output path");
        let file = OpenOptions::new()
            .read(true)
            .custom_flags(NOFOLLOW | CLOEXEC | 0o200000)
            .open(&path)?;
        let m = file.metadata()?;
        ensure!(
            m.is_dir()
                && m.uid() == 0
                && m.gid() == 0
                && m.mode() & 0o7777 == 0o700
                && m.dev() == dev
                && m.ino() == ino
                && fs::read_dir(&path)?.next().is_none(),
            "output must be exact fresh root directory"
        );
        Ok(Self {
            file,
            path,
            dev,
            ino,
            bytes: 0,
        })
    }
    fn check(&self) -> Result<()> {
        for m in [self.file.metadata()?, fs::symlink_metadata(&self.path)?] {
            ensure!(
                m.is_dir()
                    && m.dev() == self.dev
                    && m.ino() == self.ino
                    && m.uid() == 0
                    && m.gid() == 0
                    && m.mode() & 0o7777 == 0o700,
                "output directory replaced"
            );
        }
        Ok(())
    }
    fn put(&mut self, name: &str, b: &[u8]) -> Result<Value> {
        self.check()?;
        ensure!(
            !name.is_empty()
                && name
                    .bytes()
                    .all(|x| x.is_ascii_alphanumeric() || b"-._".contains(&x))
                && !name.starts_with('.'),
            "output basename"
        );
        self.bytes = self.bytes.checked_add(b.len()).context("output overflow")?;
        ensure!(self.bytes <= 64 << 20, "output ceiling");
        let n = std::ffi::CString::new(name)?;
        let fd = unsafe {
            openat(
                self.file.as_raw_fd(),
                n.as_ptr(),
                1 | 0o100 | 0o200 | NOFOLLOW | CLOEXEC,
                0o400,
            )
        };
        ensure!(
            fd >= 0,
            "exclusive output: {}",
            std::io::Error::last_os_error()
        );
        let mut f = unsafe { File::from_raw_fd(fd) };
        f.write_all(b)?;
        f.sync_all()?;
        let m = f.metadata()?;
        ensure!(
            m.is_file()
                && m.uid() == 0
                && m.gid() == 0
                && m.nlink() == 1
                && m.mode() & 0o777 == 0o400,
            "output custody"
        );
        self.file.sync_all()?;
        self.check()?;
        let result = reference(&self.path.join(name))?;
        ensure!(
            result["sha256"] == hash(b) && result["identity"] == identity(&m),
            "output replaced after write"
        );
        Ok(result)
    }
    fn json(&mut self, name: &str, v: &Value) -> Result<Value> {
        let mut b = serde_json::to_vec_pretty(v)?;
        b.push(b'\n');
        self.put(name, &b)
    }
}
struct Running(Child, bool);
impl Drop for Running {
    fn drop(&mut self) {
        if !self.1 {
            unsafe {
                kill(-(self.0.id() as i32), 9);
            };
            let _ = self.0.wait();
        }
    }
}
struct Reply {
    out: Vec<u8>,
    err: Vec<u8>,
    code: Option<i32>,
    limited: bool,
    timed_out: bool,
}
fn drain<T: Read>(f: &mut T, b: &mut Vec<u8>, cap: usize) -> Result<bool> {
    let mut buf = [0u8; 8192];
    loop {
        match f.read(&mut buf) {
            Ok(0) => return Ok(true),
            Ok(n) => {
                let remaining = cap.saturating_sub(b.len());
                b.extend_from_slice(&buf[..n.min(remaining)]);
                ensure!(n <= remaining, "stream bound");
            }
            Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => return Ok(false),
            Err(e) if e.kind() == std::io::ErrorKind::Interrupted => continue,
            Err(e) => return Err(e.into()),
        }
    }
}
fn run(
    exe: &str,
    expected_sha: &str,
    args: &[String],
    input: &[u8],
    cap: usize,
    seconds: u64,
) -> Result<Reply> {
    ensure!(hx(expected_sha, 64), "executable digest");
    let mut pinned = OpenOptions::new()
        .read(true)
        .custom_flags(NOFOLLOW | CLOEXEC)
        .open(exe)?;
    let executable_before = pinned.metadata()?;
    ensure!(
        executable_before.is_file()
            && executable_before.uid() == 0
            && executable_before.gid() == 0
            && executable_before.nlink() == 1
            && executable_before.mode() & 0o022 == 0
            && executable_before.len() <= 32 << 20,
        "executable custody"
    );
    let mut executable_bytes = Vec::new();
    (&mut pinned)
        .take((32 << 20) + 1)
        .read_to_end(&mut executable_bytes)?;
    ensure!(
        executable_bytes.len() as u64 == executable_before.len()
            && hash(&executable_bytes) == expected_sha
            && identity(&executable_before) == identity(&pinned.metadata()?)
            && identity(&executable_before) == identity(&fs::symlink_metadata(exe)?),
        "executable hash/identity"
    );
    drop(executable_bytes);
    let mut cmd = Command::new(format!("/proc/self/fd/{}", pinned.as_raw_fd()));
    cmd.arg0(exe);
    cmd.args(args)
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("LANG", "C")
        .env("LC_ALL", "C")
        .env("HOME", "/nonexistent")
        .env("OPENSSL_CONF", "/dev/null")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .process_group(0);
    let mut child = Running(cmd.spawn()?, false);
    let mut stdin = child.0.stdin.take().context("stdin")?;
    ensure!(input.len() <= 16384, "stdin bound");
    stdin.write_all(input)?;
    drop(stdin);
    let mut outpipe = child.0.stdout.take().context("stdout")?;
    let mut errpipe = child.0.stderr.take().context("stderr")?;
    for fd in [outpipe.as_raw_fd(), errpipe.as_raw_fd()] {
        let flags = unsafe { fcntl(fd, 3) };
        ensure!(
            flags >= 0 && unsafe { fcntl(fd, 4, flags | 0o4000) } == 0,
            "nonblocking pipe"
        );
    }
    let mut r = Reply {
        out: vec![],
        err: vec![],
        code: None,
        limited: false,
        timed_out: false,
    };
    let start = Instant::now();
    loop {
        let a = drain(&mut outpipe, &mut r.out, cap);
        let b = drain(&mut errpipe, &mut r.err, 32768);
        if a.is_err() || b.is_err() {
            r.limited = true;
            break;
        }
        if let Some(status) = child.0.try_wait()? {
            r.code = status.code();
            if a? && b? {
                child.1 = true;
                ensure!(
                    identity(&executable_before) == identity(&pinned.metadata()?)
                        && identity(&executable_before) == identity(&fs::symlink_metadata(exe)?),
                    "executable changed during command"
                );
                return Ok(r);
            }
        }
        if start.elapsed() >= Duration::from_secs(seconds) {
            r.timed_out = true;
            break;
        }
        thread::sleep(Duration::from_millis(5));
    }
    unsafe {
        kill(-(child.0.id() as i32), 9);
    };
    let status = child.0.wait()?;
    child.1 = true;
    r.code = status.code();
    Ok(r)
}
fn journal_args() -> Vec<String> {
    vec![
        "--no-pager".into(),
        "--quiet".into(),
        "--all".into(),
        "--output=json".into(),
        "--since=@1797199609.572874".into(),
        "--until=@1797199669.629464".into(),
        format!("_BOOT_ID={BOOT}"),
        format!("_SYSTEMD_INVOCATION_ID={OLD_IID}"),
        format!("_SYSTEMD_UNIT={OLD_UNIT}"),
        format!(
            "--grep=^(historical trace: bank_slot=98997265 |error: historical worker batch failed .*signature {SIG}:)"
        ),
    ]
}
fn request() -> Value {
    json!({"jsonrpc":"2.0","id":98997265,"method":"getTransaction","params":[SIG,{"commitment":"finalized","encoding":"base64","maxSupportedTransactionVersion":0}]})
}
fn curl_args() -> Vec<String> {
    [
        "-q",
        "--silent",
        "--show-error",
        "--include",
        "--proto",
        "=https",
        "--proto-redir",
        "=https",
        "--max-redirs",
        "0",
        "--retry",
        "0",
        "--noproxy",
        "*",
        "--proxy",
        "",
        "--connect-timeout",
        "8",
        "--max-time",
        "20",
        "--max-filesize",
        "262144",
        "--request",
        "POST",
        "--header",
        "Content-Type: application/json",
        "--header",
        "Accept: application/json",
        "--header",
        "Accept-Encoding: identity",
        "--data-binary",
        "@-",
        "--url",
        URL,
    ]
    .iter()
    .map(|x| x.to_string())
    .collect()
}
fn journal(raw: &[u8], cause: &Value, registration: &Value) -> Result<Value> {
    ensure!(
        raw.len() <= RAW && raw.ends_with(b"\n"),
        "journal raw cap/complete newline"
    );
    let lines: Vec<_> = raw
        .split(|b| *b == b'\n')
        .filter(|x| !x.is_empty())
        .collect();
    ensure!(!lines.is_empty() && lines.len() <= 64, "journal row bound");
    let mut parents = 0;
    let mut canonical_parents = 0;
    let mut traces = BTreeSet::new();
    let mut worker_rows = vec![];
    for line in lines.iter() {
        let v: Value = serde_json::from_slice(line)?;
        ensure!(
            text(&v, "_BOOT_ID")? == BOOT
                && text(&v, "_SYSTEMD_INVOCATION_ID")? == OLD_IID
                && text(&v, "_SYSTEMD_UNIT")? == OLD_UNIT
                && text(&v, "_SYSTEMD_CGROUP")? == format!("/system.slice/{OLD_UNIT}")
                && text(&v, "_UID")? == "1000",
            "journal identity"
        );
        let us = text(&v, "__REALTIME_TIMESTAMP")?.parse::<u64>()?;
        ensure!(
            (START..=END).contains(&us)
                && text(&v, "__CURSOR")?.starts_with("s=")
                && text(&v, "__MONOTONIC_TIMESTAMP")?.parse::<u64>()? > 0,
            "journal cursor/time"
        );
        let msg = text(&v, "MESSAGE")?;
        if msg == text(cause, "message")? {
            ensure!(
                text(&v, "_PID")? == "1330286"
                    && text(&v, "_EXE")? == text(registration, "node_path")?,
                "exact parent image"
            );
            if text(&v, "__CURSOR")? == text(cause, "cursor")? {
                ensure!(us == FAILURE, "canonical parent time");
                canonical_parents += 1;
            }
            parents += 1;
        } else {
            ensure!(
                msg.starts_with("historical trace: bank_slot=98997265 parent_slot=")
                    && msg.contains(" parent_hash=")
                    && msg.contains(" vote=")
                    && msg.contains(" slot_hashes=Some("),
                "unexpected journal message"
            );
            let exe = text(&v, "_EXE")?;
            let prefix = format!(
                "{}/scratch/.historical-runtime/jetstreamer-historical-parent-",
                text(registration, "run_root")?
            );
            ensure!(
                exe.starts_with(&prefix)
                    && exe.ends_with("/bound-worker/historical-worker")
                    && exe[prefix.len()..].matches('/').count() == 2
                    && text(&v, "_PID")?.parse::<u32>()? > 1,
                "worker runtime path/PID"
            );
            traces.insert(msg.to_owned());
            worker_rows.push(v);
        }
    }
    ensure!(
        canonical_parents == 1 && parents >= 1 && !traces.is_empty(),
        "missing/duplicate exact parent or absent worker traces"
    );
    Ok(
        json!({"rows":lines.len(),"parent_rows":parents,"canonical_parent_rows":canonical_parents,"distinct_worker_messages":traces,"worker_rows":worker_rows,"signature_to_trace_binding_proven":false}),
    )
}
fn http(raw: &[u8]) -> Result<&[u8]> {
    ensure!(raw.len() <= RPC + 16384, "HTTP aggregate cap");
    let end = raw
        .windows(4)
        .position(|x| x == b"\r\n\r\n")
        .context("complete HTTP headers")?;
    ensure!(end < 16384, "HTTP header bound");
    let headers = std::str::from_utf8(&raw[..end])?;
    let mut lines = headers.split("\r\n");
    let first = lines.next().context("status")?;
    let fields: Vec<_> = first.split_whitespace().collect();
    ensure!(
        fields.len() >= 2
            && matches!(fields[0], "HTTP/1.1" | "HTTP/2" | "HTTP/1.0")
            && fields[1] == "200",
        "HTTP status/refusal/redirect"
    );
    let mut seen = BTreeSet::new();
    let mut content = false;
    let mut len = None;
    for line in lines {
        let (k, v) = line.split_once(':').context("HTTP header")?;
        let k = k.to_ascii_lowercase();
        let v = v.trim();
        ensure!(
            !k.starts_with(char::is_whitespace)
                && !matches!(
                    k.as_str(),
                    "location" | "proxy-authenticate" | "www-authenticate"
                ),
            "HTTP auth/redirect"
        );
        if matches!(
            k.as_str(),
            "content-type" | "content-length" | "content-encoding"
        ) {
            ensure!(seen.insert(k.clone()), "duplicate HTTP entity header");
        }
        match k.as_str() {
            "content-type" => content = v.split(';').next() == Some("application/json"),
            "content-length" => len = Some(v.parse::<usize>()?),
            "content-encoding" => ensure!(v == "identity", "encoded HTTP body"),
            _ => {}
        }
    }
    let b = &raw[end + 4..];
    ensure!(
        content && !b.is_empty() && b.len() <= RPC && len.is_none_or(|n| n == b.len()),
        "HTTP body type/length"
    );
    Ok(b)
}
fn b64(s: &str) -> Result<Vec<u8>> {
    ensure!(s.len() <= 1644 && s.len() % 4 == 0, "base64 length");
    let a = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = vec![];
    for (i, c) in s.as_bytes().chunks_exact(4).enumerate() {
        let last = (i + 1) * 4 == s.len();
        let mut v = [0u8; 4];
        let mut pad = 0;
        for j in 0..4 {
            if c[j] == b'=' {
                ensure!(last && j >= 2, "base64 padding");
                pad += 1;
            } else {
                ensure!(pad == 0, "base64 after padding");
                v[j] = a
                    .iter()
                    .position(|x| *x == c[j])
                    .context("base64 alphabet")? as u8;
            }
        }
        ensure!(
            pad <= 2 && (pad != 2 || v[1] & 15 == 0) && (pad != 1 || v[2] & 3 == 0),
            "noncanonical base64"
        );
        out.push(v[0] << 2 | v[1] >> 4);
        if pad < 2 {
            out.push(v[1] << 4 | v[2] >> 2);
        }
        if pad == 0 {
            out.push(v[2] << 6 | v[3]);
        }
    }
    Ok(out)
}
fn b58(b: &[u8]) -> String {
    let alphabet = b"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";
    let mut digits = vec![0u32];
    for byte in b {
        let mut carry = *byte as u32;
        for d in &mut digits {
            carry += *d * 256;
            *d = carry % 58;
            carry /= 58;
        }
        while carry > 0 {
            digits.push(carry % 58);
            carry /= 58;
        }
    }
    let mut s = "1".repeat(b.iter().take_while(|x| **x == 0).count());
    if b.iter().any(|x| *x != 0) {
        for d in digits.iter().rev() {
            s.push(alphabet[*d as usize] as char);
        }
    }
    s
}
struct Cursor<'a> {
    bytes: &'a [u8],
    p: usize,
}
impl<'a> Cursor<'a> {
    fn take(&mut self, n: usize) -> Result<&'a [u8]> {
        let end = self.p.checked_add(n).context("wire offset")?;
        let b = self.bytes.get(self.p..end).context("truncated wire")?;
        self.p = end;
        Ok(b)
    }
    fn short(&mut self) -> Result<usize> {
        let mut n = 0;
        for i in 0..3 {
            let b = self.take(1)?[0];
            ensure!(i == 0 || b != 0, "overlong shortvec");
            n |= ((b & 127) as usize) << (7 * i);
            if b & 128 == 0 {
                ensure!(n <= 65535, "shortvec overflow");
                return Ok(n);
            }
        }
        bail!("unterminated shortvec")
    }
}
struct Wire {
    signatures: Vec<Vec<u8>>,
    keys: Vec<Vec<u8>>,
    message: Vec<u8>,
    programs: Vec<String>,
    data: Vec<Vec<u8>>,
    accounts: Vec<Vec<u8>>,
    header: Vec<u8>,
}
fn wire(b: &[u8]) -> Result<Wire> {
    ensure!(!b.is_empty() && b.len() <= 1232, "packet cap");
    let mut c = Cursor { bytes: b, p: 0 };
    let n = c.short()?;
    ensure!((1..=18).contains(&n), "signature count");
    let mut signatures = vec![];
    for _ in 0..n {
        signatures.push(c.take(64)?.to_vec());
    }
    let message = b[c.p..].to_vec();
    let header = c.take(3)?.to_vec();
    let nk = c.short()?;
    ensure!(
        header[0] as usize == n
            && header[0] < 128
            && header[1] < header[0]
            && nk <= 256
            && n + header[2] as usize <= nk,
        "legacy header"
    );
    let mut keys = vec![];
    for _ in 0..nk {
        keys.push(c.take(32)?.to_vec());
    }
    c.take(32)?;
    let ni = c.short()?;
    ensure!((1..=64).contains(&ni), "instruction count");
    let (mut programs, mut data, mut accounts) = (vec![], vec![], vec![]);
    for _ in 0..ni {
        let p = c.take(1)?[0] as usize;
        ensure!(p > 0 && p < nk, "program index");
        let n = c.short()?;
        let a = c.take(n)?.to_vec();
        ensure!(a.iter().all(|x| (*x as usize) < nk), "account index");
        let n = c.short()?;
        data.push(c.take(n)?.to_vec());
        programs.push(b58(&keys[p]));
        accounts.push(a);
    }
    ensure!(c.p == b.len(), "trailing wire");
    Ok(Wire {
        signatures,
        keys,
        message,
        programs,
        data,
        accounts,
        header,
    })
}
fn transaction(body: &[u8]) -> Result<(Value, Vec<u8>, Wire)> {
    let v: Value = serde_json::from_slice(body)?;
    ensure!(
        v["jsonrpc"] == "2.0"
            && v["id"] == 98997265
            && v.get("error").is_none()
            && v["result"].is_object(),
        "RPC response/error/null"
    );
    let r = &v["result"];
    ensure!(
        r["slot"] == 98997265
            && r["meta"].get("err") == Some(&Value::Null)
            && r["transaction"][1] == "base64"
            && r["transaction"].as_array().is_some_and(|a| a.len() == 2),
        "RPC slot/status/encoding"
    );
    ensure!(
        r.get("version").is_none_or(|x| x == "legacy"),
        "nonlegacy transaction"
    );
    let raw = b64(r["transaction"][0].as_str().context("base64 wire")?)?;
    let w = wire(&raw)?;
    ensure!(b58(&w.signatures[0]) == SIG, "exact first signature");
    Ok((v, raw, w))
}
fn verify_signatures(out: &mut Output, w: &Wire, openssl_sha: &str) -> Result<Value> {
    let m = out.put("signed-message.bin", &w.message)?;
    let mut verified = vec![];
    for (i, (sig, key)) in w.signatures.iter().zip(&w.keys).enumerate() {
        let mut der = vec![
            0x30, 0x2a, 0x30, 0x05, 0x06, 0x03, 0x2b, 0x65, 0x70, 0x03, 0x21, 0x00,
        ];
        der.extend(key);
        let public = out.put(&format!("public-key-{i}.der"), &der)?;
        let signature = out.put(&format!("signature-{i}.bin"), sig)?;
        let args: Vec<String> = [
            "pkeyutl",
            "-verify",
            "-pubin",
            "-keyform",
            "DER",
            "-inkey",
            text(&public, "path")?,
            "-rawin",
            "-in",
            text(&m, "path")?,
            "-sigfile",
            text(&signature, "path")?,
        ]
        .iter()
        .map(|x| x.to_string())
        .collect();
        let r = run("/usr/bin/openssl", openssl_sha, &args, &[], 8192, 2)?;
        let a = out.put(&format!("signature-{i}-stdout.txt"), &r.out)?;
        let b = out.put(&format!("signature-{i}-stderr.txt"), &r.err)?;
        out.json(&format!("signature-{i}-verification.json"),&json!({"argv":args,"exit":r.code,"limited":r.limited,"timed_out":r.timed_out,"public_key":public,"signature":signature,"stdout":a,"stderr":b}))?;
        ensure!(
            r.code == Some(0) && !r.limited && !r.timed_out,
            "signature verification failed"
        );
        verified.push(json!({"ordinal":i,"public_key":b58(key),"signature":b58(sig)}));
    }
    Ok(json!(verified))
}
fn vote(w: &Wire) -> Result<Value> {
    if w.programs[0] != VOTE {
        return Ok(json!({"direct_vote_program":false,"error_origin":"unproven"}));
    }
    let d = &w.data[0];
    let mut c = Cursor { bytes: d, p: 0 };
    let op = u32::from_le_bytes(c.take(4)?.try_into()?);
    if ![2, 6].contains(&op) {
        return Ok(
            json!({"direct_vote_program":true,"instruction_discriminant":op,"vote_hash":null}),
        );
    }
    let n = u64::from_le_bytes(c.take(8)?.try_into()?) as usize;
    ensure!((1..=128).contains(&n), "vote slot bound");
    let mut slots = vec![];
    for _ in 0..n {
        slots.push(u64::from_le_bytes(c.take(8)?.try_into()?));
    }
    ensure!(
        slots.windows(2).all(|x| x[0] < x[1]) && *slots.last().unwrap() < 98997265,
        "vote slots"
    );
    let h = b58(c.take(32)?);
    let tag = c.take(1)?[0];
    ensure!(tag <= 1, "vote timestamp option");
    let timestamp = if tag == 1 {
        Some(i64::from_le_bytes(c.take(8)?.try_into()?))
    } else {
        None
    };
    if op == 6 {
        c.take(32)?;
    }
    ensure!(c.p == d.len(), "trailing vote instruction");
    Ok(
        json!({"direct_vote_program":true,"instruction_discriminant":op,"slots":slots,"hash":h,"timestamp":timestamp,"signature_to_trace_binding_proven":false,"native_cause_proven":false}),
    )
}
fn own(plan: &Value, permit: &Value, sha: &str) -> Result<()> {
    ensure!(
        unsafe { getuid() } == 0 && unsafe { geteuid() } == 0,
        "root admitted actor only"
    );
    ensure!(
        plan["schema"] == "foundation-229-98997265-ab-admission-v1"
            && plan["unit"] == UNIT
            && plan["review_sha256"] == REVIEW_SHA
            && plan["diagnostic_plan_sha256"] == PLAN_SHA
            && plan["cpus"] == json!([0, 1])
            && plan["excluded_siblings"] == json!([64, 65])
            && plan["ram_bytes"] == 512u64 << 20
            && plan["output_bytes"] == 64u64 << 20
            && plan["runtime_seconds"] == 90
            && plan["headroom_seconds"] == 150,
        "exact admission policy"
    );
    ensure!(
        plan["network_request"] == request()
            && plan["url"] == URL
            && plan["phase"] == "A+B"
            && plan["fit_source_sha256"]
                == "a712d5b607a2bf476440e4a9adea31aabe1b9c621e4fae5a7c6e04854376644c"
            && plan["post229_role_sha256"]
                == "d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60"
            && plan["source_qualified"] == false
            && plan["self_binary"]["path"] == format!("{KIT}/diagnostic-ab")
            && plan["replay_authorized"] == false
            && plan["publication_authorized"] == false,
        "admission scope"
    );
    let iid = std::env::var("INVOCATION_ID")?;
    ensure!(
        hx(&iid, 32)
            && permit["schema"] == "foundation-229-98997265-ab-permit-v1"
            && permit["admission_sha256"] == sha
            && permit["unit"] == UNIT
            && permit["invocation_id"] == iid
            && num(permit, "main_pid")? == std::process::id() as u64,
        "actual permit"
    );
    let st = fs::read_to_string("/proc/self/stat")?;
    let ticks = st
        .rsplit_once(") ")
        .context("proc stat")?
        .1
        .split_whitespace()
        .nth(19)
        .context("ticks")?
        .parse::<u64>()?;
    ensure!(
        num(permit, "start_ticks")? == ticks
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{UNIT}"),
        "self identity"
    );
    ensure!(
        fs::read_to_string("/proc/sys/kernel/random/boot_id")?
            .trim()
            .replace('-', "")
            == BOOT,
        "boot"
    );
    let mut cpus = [0u8; 128];
    ensure!(
        unsafe { sched_getaffinity(0, cpus.len(), cpus.as_mut_ptr()) } == 0
            && cpus[0] == 3
            && cpus[1..].iter().all(|x| *x == 0),
        "self CPU mask"
    );
    let cg = Path::new("/sys/fs/cgroup/system.slice").join(UNIT);
    ensure!(
        fs::read_to_string(cg.join("memory.max"))?.trim() == (512u64 << 20).to_string()
            && fs::read_to_string(cg.join("memory.swap.max"))?.trim() == "0",
        "self memory envelope"
    );
    let current = now()?;
    let issued = num(permit, "issued_unix_seconds")?;
    let until = num(permit, "expires_unix_seconds")?;
    let service_start = num(permit, "service_started_unix_seconds")?;
    ensure!(
        issued <= current
            && current <= issued + 5
            && until >= current + 70
            && service_start <= issued
            && issued - service_start <= 15
            && until <= service_start + 90
            && num(plan, "cadence_deadline")? > until + 150,
        "permit window"
    );
    Ok(())
}
fn capture(plan: &Value, permit: &Value, sha: &str) -> Result<Value> {
    own(plan, permit, sha)?;
    let mut out = Output::new(num(plan, "output_device")?, num(plan, "output_inode")?)?;
    let result = (|| -> Result<Value> {
        ensure!(hash(REVIEW.as_bytes()) == REVIEW_SHA, "compiled review");
        let review: Value = serde_json::from_str(REVIEW)?;
        let mut docs = serde_json::Map::new();
        for (k, r) in review["approved_metadata"]
            .as_object()
            .context("compiled metadata")?
        {
            let raw = immutable(Path::new(text(r, "path")?), text(r, "sha256")?, 1 << 20)?;
            docs.insert(k.clone(), serde_json::from_slice(&raw)?);
        }
        for name in ["journalctl", "curl", "openssl"] {
            let a = &plan["executables"][name];
            ensure!(
                text(a, "path")? == format!("/usr/bin/{name}"),
                "executable path"
            );
            immutable(Path::new(text(a, "path")?), text(a, "sha256")?, 32 << 20)?;
        }
        let self_path = fs::read_link("/proc/self/exe")?;
        ensure!(
            self_path == Path::new(KIT).join("diagnostic-ab"),
            "self image path"
        );
        immutable(&self_path, text(&plan["self_binary"], "sha256")?, 32 << 20)?;
        let args = journal_args();
        out.json("journal-intent.json",&json!({"argv":args,"query_kind":"one-seeked-archived-interval","boot":BOOT,"invocation":OLD_IID,"unit":OLD_UNIT,"start_us":START,"end_us":END,"max_rows":64,"raw_cap":RAW,"deadline_seconds":15,"admission_sha256":sha,"permit":permit}))?;
        let a = run(
            "/usr/bin/journalctl",
            text(&plan["executables"]["journalctl"], "sha256")?,
            &args,
            &[],
            RAW,
            15,
        )?;
        let rows = out.put("journal.jsonl", &a.out)?;
        let stderr = out.put("journal-stderr.txt", &a.err)?;
        out.json("journal-command.json",&json!({"exit":a.code,"limited":a.limited,"timed_out":a.timed_out,"stdout":rows,"stderr":stderr}))?;
        ensure!(
            a.code == Some(0) && !a.limited && !a.timed_out,
            "journal refusal/bound"
        );
        let parsed = journal(&a.out, &docs["cause"], &docs["registration"])?;
        let journal_report = out.json("journal-review.json", &parsed)?;
        ensure!(
            now()? + 25 < num(permit, "expires_unix_seconds")?,
            "insufficient RPC window"
        );
        let req = serde_json::to_vec(&request())?;
        let request_ref = out.put("rpc-request.json", &req)?;
        out.json("rpc-intent.json",&json!({"url":URL,"argv":curl_args(),"request":request_ref,"requests":1,"retries":0,"redirects":0,"proxies":false,"authorization_header":false,"response_cap":RPC,"timeout_seconds":20,"admission_sha256":sha,"precommitted_at":now()?}))?;
        let b = run(
            "/usr/bin/curl",
            text(&plan["executables"]["curl"], "sha256")?,
            &curl_args(),
            &req,
            RPC + 16384,
            21,
        )?;
        let response = out.put("rpc-http-response.bin", &b.out)?;
        let error = out.put("rpc-stderr.txt", &b.err)?;
        out.json("rpc-command.json",&json!({"exit":b.code,"limited":b.limited,"timed_out":b.timed_out,"response":response,"stderr":error}))?;
        ensure!(
            b.code == Some(0) && !b.limited && !b.timed_out,
            "RPC transport refusal/bound"
        );
        let body = http(&b.out)?;
        let response_json = out.put("rpc-response.json", body)?;
        let (r, raw, w) = transaction(body)?;
        ensure!(
            now()? + 2 * w.signatures.len() as u64 + 3 < num(permit, "expires_unix_seconds")?,
            "insufficient signature verification window"
        );
        let signed = out.put("signed-transaction.bin", &raw)?;
        let signatures = verify_signatures(
            &mut out,
            &w,
            text(&plan["executables"]["openssl"], "sha256")?,
        )?;
        let decoded = vote(&w)?;
        let result = json!({"schema":"foundation-229-98997265-ab-capture-v1","admission_sha256":sha,"permit":permit,"old_invocation":OLD_IID,"old_unit":OLD_UNIT,"boot":BOOT,"journal":rows,"journal_review":journal_report,"rpc_response":response_json,"signed_wire":signed,"verified_signatures":signatures,"slot":98997265,"entry_from_parent":420,"block_transaction_from_parent":438,"instruction":0,"program_ids":w.programs,"header":w.header,"instruction_accounts":w.accounts,"instruction_data_hex":w.data.iter().map(|b|b.iter().map(|v|format!("{v:02x}")).collect::<String>()).collect::<Vec<_>>(),"direct_vote_decode":decoded,"finalized_meta":r["result"]["meta"],"signature_to_trace_binding_proven":false,"native_cause_proven":false,"repair_selected":false,"source_qualified":false,"replay_authorized":false,"publication_authorized":false,"phase_c_or_d_executed":false,"completed_at":now()?});
        ensure!(
            now()? <= num(permit, "expires_unix_seconds")?,
            "actor deadline"
        );
        out.json("capture.json", &result)
    })();
    if let Err(e) = &result {
        let _=out.json("refusal.json",&json!({"schema":"foundation-229-98997265-ab-refusal-v1","reason":format!("{e:#}"),"admission_sha256":sha,"permit":permit,"no_automatic_retry":true,"source_qualified":false,"replay_authorized":false,"publication_authorized":false}));
    }
    result
}
fn main() -> Result<()> {
    let admission_mode = fs::symlink_metadata(Path::new(KIT).join("admission.json"))?;
    ensure!(
        admission_mode.mode() & 0o222 == 0,
        "admission must be immutable"
    );
    let a: Vec<_> = std::env::args().collect();
    ensure!(
        a.len() == 3 && a[1] == "capture" && hx(&a[2], 64),
        "usage: diagnostic-ab capture ADMISSION_SHA256"
    );
    let raw = immutable(&Path::new(KIT).join("admission.json"), &a[2], 1 << 20)?;
    let plan: Value = serde_json::from_slice(&raw)?;
    let start = Instant::now();
    let ready = Path::new(KIT).join("launch.ready");
    while !ready.exists() {
        ensure!(
            start.elapsed() < Duration::from_secs(15),
            "root permit timeout"
        );
        thread::sleep(Duration::from_millis(20));
    }
    let m = fs::symlink_metadata(&ready)?;
    ensure!(
        m.is_file() && m.uid() == 0 && m.gid() == 0 && m.len() == 0 && m.mode() & 0o222 == 0,
        "permit marker"
    );
    let path = Path::new(KIT).join("launch.json");
    let m = fs::symlink_metadata(&path)?;
    ensure!(
        m.is_file() && m.uid() == 0 && m.gid() == 0 && m.mode() & 0o222 == 0 && m.len() <= 65536,
        "permit custody"
    );
    let bytes = fs::read(&path)?;
    ensure!(
        identity(&m) == identity(&fs::symlink_metadata(&path)?),
        "permit changed"
    );
    let permit: Value = serde_json::from_slice(&bytes)?;
    println!("{}", capture(&plan, &permit, &a[2])?);
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;

    fn journal_fixture() -> (Vec<u8>, Value, Value) {
        let cause = json!({"message":format!("error: historical worker batch failed exact signature {SIG}: marker"),"cursor":"s=exact"});
        let reg = json!({"node_path":"/retained-node","run_root":"/retained"});
        let common = json!({"_BOOT_ID":BOOT,"_SYSTEMD_INVOCATION_ID":OLD_IID,"_SYSTEMD_UNIT":OLD_UNIT,"_SYSTEMD_CGROUP":format!("/system.slice/{OLD_UNIT}"),"_UID":"1000","__REALTIME_TIMESTAMP":FAILURE.to_string(),"__MONOTONIC_TIMESTAMP":"100","__CURSOR":"s=exact","_PID":"1330286","_EXE":"/retained-node","MESSAGE":cause["message"]});
        let mut worker = common.clone();
        worker["__CURSOR"] = json!("s=worker");
        worker["_PID"] = json!("1330670");
        worker["_EXE"] = json!(
            "/retained/scratch/.historical-runtime/jetstreamer-historical-parent-ABC/bound-worker/historical-worker"
        );
        worker["MESSAGE"] = json!(
            "historical trace: bank_slot=98997265 parent_slot=98997264 parent_hash=Some(x) vote=None slot_hashes=Some([])"
        );
        let mut raw = serde_json::to_vec(&worker).unwrap();
        raw.push(b'\n');
        raw.extend(serde_json::to_vec(&common).unwrap());
        raw.push(b'\n');
        (raw, cause, reg)
    }
    #[test]
    fn exact_journal_synthetic_identity() {
        let (raw, c, r) = journal_fixture();
        let v = journal(&raw, &c, &r).unwrap();
        assert_eq!(v["parent_rows"], 1);
        assert_eq!(v["rows"], 2);
        assert_eq!(v["signature_to_trace_binding_proven"], false);
    }
    #[test]
    fn foreign_journal_refused() {
        let (raw, c, r) = journal_fixture();
        let s = String::from_utf8(raw)
            .unwrap()
            .replace(OLD_IID, "00000000000000000000000000000000");
        assert!(journal(s.as_bytes(), &c, &r).is_err());
    }
    #[test]
    fn ambiguous_parent_refused() {
        let (raw, c, r) = journal_fixture();
        let mut twice = raw.clone();
        twice.extend(raw);
        assert!(journal(&twice, &c, &r).is_err());
    }
    #[test]
    fn exact_rpc() {
        let r = request();
        assert_eq!(r["params"][0], SIG);
        assert_eq!(r["method"], "getTransaction");
        assert_eq!(r["params"][1]["commitment"], "finalized");
        assert_eq!(curl_args().last().unwrap(), URL);
        assert_eq!(curl_args()[0], "-q");
    }
    #[test]
    fn query_seek() {
        let a = journal_args();
        assert!(a.contains(&"--since=@1797199609.572874".into()));
        assert!(a.contains(&format!("_SYSTEMD_INVOCATION_ID={OLD_IID}")));
        assert!(!a.iter().any(|x| x.starts_with("--lines") || x == "-f"));
    }
    #[test]
    fn base64_canonical() {
        assert_eq!(b64("Zg==").unwrap(), b"f");
        assert_eq!(b64("Zm8=").unwrap(), b"fo");
        assert!(b64("Zh==").is_err());
        assert!(b64("Zm9=").is_err());
        assert!(b64("Zg==AAAA").is_err());
    }
    #[test]
    fn base58_zeros() {
        assert_eq!(b58(&[0; 32]), "1".repeat(32));
        assert_eq!(b58(&[0, 1]), "12");
    }
    #[test]
    fn shortvec_strict() {
        assert_eq!(
            Cursor {
                bytes: &[0x80, 1],
                p: 0
            }
            .short()
            .unwrap(),
            128
        );
        for b in [
            &[0x80, 0][..],
            &[0xff, 0xff, 4],
            &[0xff, 0xff, 0xff],
            &[0x80],
        ] {
            assert!(Cursor { bytes: b, p: 0 }.short().is_err());
        }
    }
    #[test]
    fn http_success() {
        assert_eq!(
            http(b"HTTP/2 200\r\ncontent-type: application/json\r\ncontent-length: 2\r\n\r\n{}")
                .unwrap(),
            b"{}"
        );
    }
    #[test]
    fn http_refusals() {
        for b in [b"HTTP/2 302\r\ncontent-type: application/json\r\nlocation: https://example.org\r\n\r\n{}".as_slice(),b"HTTP/2 403\r\ncontent-type: application/json\r\n\r\n{}",b"HTTP/2 200\r\ncontent-type: application/json\r\ncontent-encoding: gzip\r\n\r\n{}",b"HTTP/2 200\r\ncontent-type: application/json\r\ncontent-length: 3\r\n\r\n{}"]{assert!(http(b).is_err());}
    }
    #[test]
    fn rpc_null_wrong_slot() {
        for r in [
            json!(null),
            json!({"slot":98997264,"meta":{"err":null},"transaction":["AA==","base64"]}),
        ] {
            assert!(
                transaction(
                    &serde_json::to_vec(&json!({"jsonrpc":"2.0","id":98997265,"result":r}))
                        .unwrap()
                )
                .is_err()
            );
        }
    }
    #[test]
    fn journal_caps() {
        assert!(journal(&vec![b'x'; RAW + 1], &Value::Null, &Value::Null).is_err());
        assert!(journal(b"{}", &Value::Null, &Value::Null).is_err());
        assert!(journal(&b"{}\n".repeat(65), &Value::Null, &Value::Null).is_err());
    }
    #[test]
    fn signed_legacy_wire_shape() {
        let mut b = vec![1];
        b.extend([7u8; 64]);
        b.extend([1, 0, 1, 2]);
        b.extend([9u8; 32]);
        b.extend([8u8; 32]);
        b.extend([3u8; 32]);
        b.extend([1, 1, 1, 0, 1, 42]);
        let w = wire(&b).unwrap();
        assert_eq!(w.signatures.len(), 1);
        assert_eq!(w.data, vec![vec![42]]);
        b.push(0);
        assert!(wire(&b).is_err());
    }
    #[test]
    #[ignore]
    fn pinned_openssl_ed25519_positive_and_negative() -> Result<()> {
        let expected = std::env::var("E229_DIAGNOSTIC_OPENSSL_SHA256")
            .context("root must pin actual OpenSSL before backend qualification")?;
        immutable(Path::new("/usr/bin/openssl"), &expected, 32 << 20)?;
        let dir = std::env::temp_dir().join(format!("e229-ed25519-rfc8032-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let unhex = |s: &str| -> Result<Vec<u8>> {
            ensure!(s.len() % 2 == 0, "hex");
            (0..s.len())
                .step_by(2)
                .map(|i| Ok(u8::from_str_radix(&s[i..i + 2], 16)?))
                .collect()
        };
        let mut key = unhex("302a300506032b6570032100")?;
        key.extend(unhex(
            "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
        )?);
        let sig = unhex(
            "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00",
        )?;
        for (name, b) in [
            ("key.der", key),
            ("signature.bin", sig),
            ("message.bin", vec![0x72]),
        ] {
            let mut f = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o400)
                .open(dir.join(name))?;
            f.write_all(&b)?;
            f.sync_all()?;
        }
        let args: Vec<String> = [
            "pkeyutl",
            "-verify",
            "-pubin",
            "-keyform",
            "DER",
            "-inkey",
            dir.join("key.der").to_str().unwrap(),
            "-rawin",
            "-in",
            dir.join("message.bin").to_str().unwrap(),
            "-sigfile",
            dir.join("signature.bin").to_str().unwrap(),
        ]
        .iter()
        .map(|s| s.to_string())
        .collect();
        let a = run("/usr/bin/openssl", &expected, &args, &[], 8192, 2)?;
        ensure!(
            a.code == Some(0) && !a.limited && !a.timed_out,
            "RFC8032 positive"
        );
        let mut f = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o400)
            .open(dir.join("wrong.bin"))?;
        f.write_all(&[0x73])?;
        f.sync_all()?;
        let mut wrong = args;
        let i = wrong.iter().position(|s| s == "-in").unwrap();
        wrong[i + 1] = dir.join("wrong.bin").to_string_lossy().into_owned();
        let b = run("/usr/bin/openssl", &expected, &wrong, &[], 8192, 2)?;
        ensure!(
            b.code == Some(1) && !b.limited && !b.timed_out,
            "RFC8032 altered-message rejection"
        );
        Ok(())
    }
    #[test]
    fn no_extra_instruction_permission() {
        let r: Value = serde_json::from_str(REVIEW).unwrap();
        assert!(
            r["unknown"]
                .as_object()
                .unwrap()
                .values()
                .all(Value::is_null)
        );
        assert_eq!(hash(REVIEW.as_bytes()), REVIEW_SHA);
    }
}
