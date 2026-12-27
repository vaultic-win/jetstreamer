//! Private E1000 proof-program overlay. Keep the original SDK for SPL
//! consumers. The new verifier uses its own instruction and signer types.
use super::{Result, check, edit, run};
use std::{fs, io::Write, path::Path, process::Command};

const LOCK: &str = "c3f363c0fe23e06f77303c27964200492e515573ca886d659fb5d53cf46ceee3";
const BUILTIN: &str = "solana-zk-elgamal-proof-program";
const PACKAGES: [(&str, &str, &str); 5] = [
    (
        BUILTIN,
        "3.1.12",
        "cee65de587e6fe912668903e62f3f40c02a834f21967a18cc6c71f550c51a639",
    ),
    (
        "solana-signer",
        "3.0.0",
        "5bfea97951fee8bae0d6038f39a5efcb6230ecdfe33425ac75196d1a1e3e3235",
    ),
    (
        "solana-instruction",
        "3.1.0",
        "ee1b699a2c1518028a9982e255e0eca10c44d90006542d9d7f9f40dbce3f7c78",
    ),
    (
        "solana-signature",
        "3.2.0",
        "f4028aeedd443d80f1dccbf64872593a80e6a9676ee9007f6eccb63b65983ebd",
    ),
    (
        "solana-zk-sdk",
        "5.0.1",
        "09670ff59f60e6ddc2209c2e4353992a9b9f01d4e244f3e9d67bd5146e33d388",
    ),
];

pub(super) fn extend(dir: &Path, cache: &Path, sdk: &Path, config: &mut String) -> Result<()> {
    for (name, version, sha) in PACKAGES {
        let source = if matches!(name, BUILTIN | "solana-signer") {
            cache
        } else {
            sdk
        };
        let bytes = fs::read(source.join(format!("{name}-{version}.crate")))?;
        check(&bytes, sha)?;
        let path = dir.join(name);
        fs::create_dir(&path)?;
        run(
            Command::new("/usr/bin/tar").current_dir(&path).args([
                "--strip-components=1",
                "-xzf",
                "-",
            ]),
            &bytes,
        )?;
        if matches!(name, BUILTIN | "solana-zk-sdk") {
            config.push_str(&format!("{name} = {{ path = \"{}\" }}\n", path.display()));
        }
    }
    edit(
        dir.join("agave-feature-set/src/lib.rs"),
        "zkesAyFB19sTkX8i9ReoKaMNDA4YNTPYJpZKPDt7FMW",
        "zkexuyPRdyTVbZqEAREueqL2xvvoBhRgth9xGSc1tMN",
        1,
    )?;
    // No instruction processor or verifier sources are rewritten.
    edit(
        dir.join(BUILTIN).join("Cargo.toml"),
        "[dependencies.solana-zk-sdk]\nversion = \"4.0.0\"",
        "[dependencies.solana-zk-sdk]\nversion = \"=5.0.1\"",
        1,
    )?;
    for (package, dep) in [
        ("solana-zk-sdk", "solana-instruction"),
        ("solana-zk-sdk", "solana-signature"),
        ("solana-zk-sdk", "solana-signer"),
        ("solana-signer", "solana-signature"),
    ] {
        let field = format!("dependencies.{dep}]\n");
        edit(
            dir.join(package).join("Cargo.toml"),
            &field,
            &format!("{field}path = \"../{dep}\"\n"),
            1,
        )?;
    }
    // Cargo qualifies otherwise ambiguous package names in the lockfile.
    let lock = dir.join("Cargo.lock");
    for (name, version, count) in [
        ("solana-instruction", "3.0.0", 50),
        ("solana-signature", "3.1.0", 40),
        (
            "solana-signer",
            "3.0.0 (registry+https://github.com/rust-lang/crates.io-index)",
            26,
        ),
        ("solana-zk-sdk", "4.0.0", 5),
    ] {
        edit(
            lock.clone(),
            &format!(" \"{name}\","),
            &format!(" \"{name} {version}\","),
            count,
        )?;
    }
    run(
        Command::new("/usr/bin/git")
            .current_dir(dir)
            .args(["apply", "--whitespace=error", "-"]),
        include_bytes!("lock.patch"),
    )?;
    check(&fs::read(lock)?, LOCK)?;
    fs::OpenOptions::new()
        .append(true)
        .open(dir.join("solana-runtime/src/serde_snapshot/rooted.rs"))?
        .write_all(include_bytes!("active.rs"))?;
    config.insert_str(
        config
            .find("[env]\n")
            .ok_or("missing overlay environment")?
            + "[env]\n".len(),
        "JETSTREAMER_ROOTED_PROOF = \"1\"\n",
    );
    Ok(())
}
