//! The user manager owns the controller. Executors already have independent
//! identities and durable result files. Stopping the UI never stops a unit.
use crate::state::{self, State};
use anyhow::{Context, Result, ensure};
use clap::{Args, ValueEnum};
use std::{
    fs,
    io::Write,
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
    process::Command,
};

#[derive(Debug, Clone, Copy, ValueEnum, PartialEq)]
pub enum Action {
    Print,
    Install,
    Start,
    Status,
    Stop,
    Restart,
    Disable,
}

#[derive(Args)]
pub struct Service {
    /// Install enables the unit for login or boot. Start it separately.
    #[arg(value_enum)]
    pub action: Action,
    /// Private absolute path to an existing user-owned 0600 environment file.
    #[arg(long)]
    pub env_file: Option<PathBuf>,
    /// Extra persistent run options, e.g. -- --sudo-read. Never supply secrets here.
    #[arg(last = true)]
    pub options: Vec<String>,
}

fn quote(value: &str) -> Result<String> {
    ensure!(
        !value.is_empty() && !value.chars().any(char::is_control),
        "invalid service argument"
    );
    Ok(format!(
        "\"{}\"",
        value
            .replace('\\', "\\\\")
            .replace('"', "\\\"")
            .replace('%', "%%")
    ))
}
fn path(p: &Path) -> Result<&str> {
    ensure!(
        p.is_absolute() && p.canonicalize()? == p,
        "expected canonical absolute path"
    );
    p.to_str().context("non-UTF8 service path")
}
fn render(exe: &Path, args: &[String], env: Option<&Path>) -> Result<String> {
    let mut line = quote(path(exe)?)?;
    for arg in args {
        line.push(' ');
        line.push_str(&quote(arg)?);
    }
    let env = if let Some(file) = env {
        let m = fs::symlink_metadata(file)?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o077 == 0,
            "expected private owned environment file"
        );
        format!("EnvironmentFile={}\n", quote(path(file)?)?)
    } else {
        String::new()
    };
    // ':' disables systemd's environment expansion in ExecStart. setsid
    // does not escape a service cgroup. Existing durable workers must survive
    // a controller restart and be reconciled by identity, including repairs.
    Ok(format!(
        "[Unit]\nDescription=Jetstreamer generation supervisor\nAfter=network.target\nStartLimitIntervalSec=0\n\n[Service]\nType=exec\nUMask=0077\n{env}ExecStart=:{line}\nRestart=always\nRestartSec=15\nKillMode=process\nTimeoutStopSec=120\n\n[Install]\nWantedBy=default.target\n"
    ))
}
impl Service {
    pub fn apply(&self, db: &State, validate: impl Fn(&[String]) -> Result<()>) -> Result<()> {
        let unit = format!("generation-supervisor-{}.service", db.config.id);
        let control = |action: &str, name: bool| -> Result<()> {
            let mut cmd = Command::new("systemctl");
            cmd.args(["--user", "--no-pager", action]);
            if name {
                cmd.arg(&unit);
            }
            ensure!(
                cmd.status()?.success(),
                "systemctl {action} failed for {unit}"
            );
            Ok(())
        };
        if !matches!(self.action, Action::Install | Action::Print) {
            ensure!(
                self.options.is_empty() && self.env_file.is_none(),
                "only print or install takes configuration"
            );
            return control(
                match self.action {
                    Action::Start => "start",
                    Action::Status => "status",
                    Action::Stop => "stop",
                    Action::Restart => "restart",
                    Action::Disable => "disable",
                    _ => unreachable!(),
                },
                true,
            );
        }
        let exe = std::env::current_exe()?;
        let mut args = vec![
            "run".into(),
            "--state".into(),
            path(&db.dir)?.into(),
            "--campaign".into(),
            db.config.id.to_string(),
            "--headless".into(),
            "--follow".into(),
            "--listen".into(),
        ];
        args.extend_from_slice(&self.options);
        validate(&args)?;
        let body = render(&exe, &args, self.env_file.as_deref())?;
        if self.action == Action::Print {
            print!("{body}");
            return Ok(());
        }
        let root = std::env::var_os("XDG_CONFIG_HOME")
            .map(PathBuf::from)
            .unwrap_or(
                PathBuf::from(std::env::var_os("HOME").context("missing HOME")?).join(".config"),
            )
            .join("systemd/user");
        fs::create_dir_all(&root)?;
        path(&root)?;
        let m = fs::metadata(&root)?;
        ensure!(
            m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o002 == 0
                && (m.mode() & 0o020 == 0 || m.gid() == unsafe { libc::getegid() }),
            "unsafe unit directory"
        );
        let target = root.join(&unit);
        if target.try_exists()? {
            ensure!(
                fs::symlink_metadata(&target)?.is_file()
                    && fs::read_to_string(&target)?
                        .starts_with("[Unit]\nDescription=Jetstreamer generation supervisor\n"),
                "unexpected existing unit"
            );
        }
        let mut tmp = tempfile::NamedTempFile::new_in(&root)?;
        tmp.write_all(body.as_bytes())?;
        tmp.as_file().sync_all()?;
        tmp.persist(&target)?;
        fs::File::open(root)?.sync_all()?;
        control("daemon-reload", false)?;
        control("enable", true)?;
        println!(
            "Enabled {unit} for {}. Start separately with service start. Boot before login requires user lingering.",
            state::node()?
        );
        Ok(())
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded_systemd_arguments() {
        let s = render(
            &std::env::current_exe().unwrap(),
            &["$X %u \"test\"".into()],
            None,
        )
        .unwrap();
        assert!(s.contains("ExecStart=:") && s.contains(r#""$X %%u \"test\"""#));
        assert!(quote("a\nExecStart=/bin/false").is_err());
        assert!(!s.contains("--resume"));
        assert!(s.contains("KillMode=process"));
    }
}
