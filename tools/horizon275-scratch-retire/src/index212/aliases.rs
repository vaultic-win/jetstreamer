//! Detect file, directory and mount aliases before retirement.
use super::*;
use std::io::BufRead;

fn read_bounded(p: &Path, limit: u64) -> Result<Vec<u8>> {
    let mut b = Vec::new();
    File::open(p)?.take(limit + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 <= limit,
        "bounded read exceeded {}",
        p.display()
    );
    Ok(b)
}
fn unescape(s: &str) -> Result<String> {
    let b = s.as_bytes();
    let (mut out, mut i) = (Vec::new(), 0);
    while i < b.len() {
        if b[i] == b'\\' {
            ensure!(i + 3 < b.len(), "mount escape");
            let v = &b[i + 1..i + 4];
            ensure!(v.iter().all(|v| (b'0'..=b'7').contains(v)), "mount octal");
            let n = (v[0] - b'0') as u16 * 64 + (v[1] - b'0') as u16 * 8 + (v[2] - b'0') as u16;
            ensure!(n <= 255, "mount escape overflow");
            out.push(n as u8);
            i += 4;
        } else {
            out.push(b[i]);
            i += 1;
        }
    }
    Ok(String::from_utf8(out)?)
}
fn mount_check(raw: &str, target: &Path, dev: u64) -> Result<()> {
    for line in raw.lines() {
        let w: Vec<_> = line.split_whitespace().collect();
        ensure!(w.len() >= 10 && w.contains(&"-"), "mountinfo framing");
        let root = PathBuf::from(unescape(w[3])?);
        let point = PathBuf::from(unescape(w[4])?);
        ensure!(
            !(point == target || point.starts_with(target)),
            "target mountpoint"
        );
        if w[2] == format!("{}:{}", libc::major(dev), libc::minor(dev)) {
            ensure!(
                !(root == target || root.starts_with(target)),
                "target mount alias"
            );
            if let Ok(suffix) = target.strip_prefix(&root) {
                ensure!(point.join(suffix) == target, "ancestor mount alias");
            }
        }
    }
    Ok(())
}
fn inode_match(m: &Metadata, inodes: [u64; 2]) -> bool {
    m.dev() == 66_305 && inodes.contains(&m.ino())
}
fn process_identity(p: &Path) -> Result<(u64, bool)> {
    let bytes = read_bounded(&p.join("stat"), 65536)?;
    let s = std::str::from_utf8(&bytes)?;
    let (_, fields) = s.rsplit_once(')').context("proc stat")?;
    let mut fields = fields.split_whitespace();
    let zombie = fields.next().context("proc state")? == "Z";
    let start = fields.nth(18).context("proc start")?.parse::<u64>()?;
    Ok((start, zombie))
}
fn maps_inodes(p: &Path, inodes: [u64; 2]) -> Result<()> {
    let f = File::open(p)?;
    let mut reader = BufReader::with_capacity(65536, f);
    let mut total = 0u64;
    let mut line = Vec::new();
    loop {
        line.clear();
        let n = reader.by_ref().take(1 << 20).read_until(b'\n', &mut line)?;
        if n == 0 {
            break;
        }
        ensure!(n < 1 << 20, "oversized map line");
        total += n as u64;
        ensure!(total <= 1 << 30, "maps bound");
        let text = std::str::from_utf8(&line)?;
        let w: Vec<_> = text.split_whitespace().take(5).collect();
        ensure!(w.len() == 5, "maps framing");
        let (major, minor) = w[3].split_once(':').context("map device")?;
        let dev = libc::makedev(
            u32::from_str_radix(major, 16)?,
            u32::from_str_radix(minor, 16)?,
        );
        let ino = w[4].parse::<u64>()?;
        ensure!(
            dev != 66_305 || !inodes.contains(&ino),
            "mapped target inode alias"
        );
    }
    Ok(())
}
pub(super) fn check_inode_and_mount_aliases(inodes: [u64; 2], target: &Path) -> Result<u64> {
    let mut count = 0;
    for entry in fs::read_dir("/proc")? {
        let entry = entry?;
        let n = entry.file_name();
        let name = n.to_string_lossy();
        if name.is_empty()
            || !name.bytes().all(|b| b.is_ascii_digit())
            || name == std::process::id().to_string()
        {
            continue;
        }
        let p = entry.path();
        let check = || -> Result<()> {
            let (before, zombie) = process_identity(&p)?;
            if zombie {
                // A reaped user context has no descriptors, maps or mount namespace.
                ensure!(
                    (before, true) == process_identity(&p)?,
                    "PID changed during zombie check"
                );
                return Ok(());
            }
            maps_inodes(&p.join("maps"), inodes).context("maps")?;
            let mounts = read_bounded(&p.join("mountinfo"), 16 << 20).context("mountinfo")?;
            mount_check(std::str::from_utf8(&mounts)?, target, 66_305)?;
            for link in ["cwd", "root", "exe"] {
                match fs::metadata(p.join(link)) {
                    Ok(m) => ensure!(!inode_match(&m, inodes), "process inode alias"),
                    Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
                    Err(e) => return Err(e.into()),
                }
            }
            for fd in fs::read_dir(p.join("fd"))? {
                match fs::metadata(fd?.path()) {
                    Ok(m) => ensure!(!inode_match(&m, inodes), "open inode alias"),
                    Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
                    Err(e) => return Err(e.into()),
                }
            }
            ensure!(
                before == process_identity(&p)?.0,
                "PID reused during alias scan"
            );
            Ok(())
        };
        if let Err(e) = check()
            && p.try_exists()?
        {
            return Err(e).with_context(|| format!("inspect aliases in {}", p.display()));
        }
        count += 1;
    }
    mount_check(
        std::str::from_utf8(&read_bounded(Path::new("/proc/self/mountinfo"), 16 << 20)?)?,
        target,
        66_305,
    )?;
    Ok(count)
}
