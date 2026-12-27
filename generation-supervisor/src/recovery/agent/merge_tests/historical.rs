//! Historical runtimes are separate Cargo workspaces with incompatible
//! lockfiles. Never substitute the current compiler for an AppendVec ABI.
use super::{Command, Path, Result, Value, bind_source, ensure, json, tools};
use std::os::unix::fs::MetadataExt;

// Only the exact file selected by Focus may reach this dispatch.
pub(super) fn target(file: &str) -> Option<&'static str> {
    WORKERS
        .iter()
        .find(|w| file.starts_with(w.workspace))
        .map(|w| w.suite)
}

pub(super) fn for_suite(suite: &str) -> Option<&'static Worker> {
    WORKERS.iter().find(|w| w.suite == suite)
}

pub(super) struct Worker {
    workspace: &'static str,
    suite: &'static str,
    compiler: &'static str,
    revision: &'static str,
    lock: &'static str,
    vendor: &'static str,
}

const WORKERS: &[Worker] = &[
    Worker {
        workspace: "historical-runtime/v1_6_20/",
        suite: "--manifest-path historical-runtime/v1_6_20/Cargo.toml -p jetstreamer-historical-worker-v1-6-20",
        compiler: "1.51.0",
        revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
        lock: "d9038a43fe60e95b82fbf96535b15b23fb31dda6a7f04053fdbe514c5408843f",
        vendor: "666414cedd5c6fc084eca3d48fce508a51f7b17da13a2a0bb5ef3d8ab83e2227",
    },
    Worker {
        workspace: "historical-runtime/v1_8_11/",
        suite: "--manifest-path historical-runtime/v1_8_11/Cargo.toml -p jetstreamer-historical-worker-v1-8-11",
        compiler: "1.52.1",
        revision: "423a4d65461e36fefb371a2f164c20c4e7ed5afa",
        lock: "8c403ee550575ffe9a1eea78d0a4c20906688c09e60e5224b0c81dcfbfbd55cf",
        vendor: "d3b63ba5eeba586e011d8a4782dea0e7ca100dc19dc163cc5684243695cbf769",
    },
];

impl Worker {
    // The caller supplies no mount points. Only a versioned compiler and
    // an offline, path-and-content-pinned cargo vendor directory are visible.
    pub(super) fn mounts(&self, cmd: &mut Command) -> Result<()> {
        let version = Path::new(self.workspace).file_name().unwrap();
        let rust = Path::new("/home/ubuntu/.rustup/toolchains")
            .join(format!("{}-x86_64-unknown-linux-gnu", self.compiler));
        let vendor = Path::new("/home/ubuntu/.cargo/gs-repair-vendors")
            .join(version)
            .join(self.lock)
            .join("vendor");
        tools(&rust)?;
        let meta = vendor.symlink_metadata()?;
        ensure!(
            meta.is_dir() && meta.uid() == unsafe { libc::geteuid() } && meta.mode() & 0o077 == 0,
            "private historical dependencies required"
        );
        for (path, dest) in [(rust, "/worker-rust"), (vendor, "/worker-deps")] {
            cmd.arg("-p")
                .arg(format!("BindReadOnlyPaths={}:{dest}", bind_source(&path)?));
        }
        Ok(())
    }

    pub(super) fn variables(&self, cmd: &mut Command) {
        cmd.args([
            format!("WORKER_VERSION={}", self.compiler),
            format!("WORKER_REV={}", self.revision),
            format!("WORKER_LOCK={}", self.lock),
            format!("WORKER_DEPS={}", self.vendor),
        ]);
    }

    pub(super) fn receipt(&self) -> Value {
        json!({"rustc": self.compiler, "solana": self.revision, "lock_sha256": self.lock,
            "vendor_sha256": self.vendor, "stdio": true})
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::sha;
    use std::fs;

    #[test]
    fn measured_workspace_and_source_preparation_match_the_compiler() -> Result<()> {
        let install = include_str!("prepare-vendor.sh");
        for worker in WORKERS {
            let root = Path::new(env!("CARGO_MANIFEST_DIR"))
                .parent()
                .unwrap()
                .join(worker.workspace);
            let lock = fs::read_to_string(root.join("Cargo.lock"))?;
            assert_eq!(sha(&lock), worker.lock);
            assert!(lock.contains(&format!("?rev={}#{}", worker.revision, worker.revision)));
            assert_eq!(
                fs::read_to_string(root.join("rust-toolchain"))?.trim(),
                worker.compiler
            );
            let version = root.file_name().unwrap().to_str().unwrap();
            assert_eq!(
                worker.suite,
                format!(
                    "--manifest-path {}Cargo.toml -p jetstreamer-historical-worker-{}",
                    worker.workspace,
                    version.replace('_', "-")
                )
            );
            for pin in [version, worker.compiler, worker.vendor, worker.lock] {
                assert!(install.contains(pin));
            }
            let mut cmd = Command::new("offline");
            worker.variables(&mut cmd);
            let expected = format!("WORKER_DEPS={}", worker.vendor);
            assert!(
                cmd.get_args()
                    .any(|a| a.to_str() == Some(expected.as_str()))
            );
            assert_eq!(worker.receipt()["lock_sha256"], worker.lock);
        }
        Ok(())
    }

    #[test]
    fn historical_files_cannot_be_checked_as_modern_code() {
        for worker in WORKERS {
            let runtime = format!("{}worker/src/runtime.rs", worker.workspace);
            assert_eq!(super::super::target(&runtime), Some(worker.suite));
            assert!(super::super::target(&format!("{runtime} --lib")).is_none());
            assert!(
                super::super::target(&format!("{}worker/build.rs", worker.workspace)).is_none()
            );
            assert!(for_suite(&format!("{} --lib", worker.suite)).is_none());
        }
        assert!(for_suite("-p jetstreamer-horizon --lib").is_none());
        assert!(super::super::target("historical-runtime/v1_8_14/worker/src/runtime.rs").is_none());
    }

    #[test]
    fn pinned_dependency_check_rejects_drift_before_any_build() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().canonicalize()?;
        let vendor = root.join("vendor");
        fs::create_dir(&vendor)?;
        let a = vendor.join("a");
        let b = vendor.join("b");
        let lock = root.join("Cargo.lock");
        fs::write(&lock, b"original")?;
        fs::write(&b, b"second")?;
        fs::write(&a, b"first")?;
        let digest = sha(format!("{}  ./a\0{}  ./b\0", sha("first"), sha("second")));
        let check = || -> Result<bool> {
            let mut cmd = Command::new("/bin/sh");
            // Exercise the same function and errexit mode as JOB. The fixture
            // contains no proposed source and never invokes either compiler.
            cmd.env_clear()
                .env("PATH", "/usr/bin:/bin")
                .env("WORKER_LOCK", sha("original"))
                .env("WORKER_DEPS", &digest)
                .args([
                    "-eu",
                    "-c",
                    concat!(
                        include_str!("worker.sh"),
                        r#"
check_worker_sources "$@"
exit 0
"#
                    ),
                    "check",
                ])
                .args([&lock, &vendor, &root]);
            Ok(cmd.output()?.status.success())
        };
        assert!(check()?);
        fs::write(&lock, b"changed")?;
        assert!(!check()?);
        fs::write(&lock, b"original")?;
        fs::write(&b, b"changed")?;
        assert!(!check()?);
        fs::write(&b, b"second")?;
        let extra = vendor.join("extra");
        fs::rename(&a, &extra)?;
        assert!(!check()?);
        fs::rename(&extra, &a)?;
        std::os::unix::fs::symlink(&a, &extra)?;
        assert!(!check()?);
        Ok(())
    }
}
