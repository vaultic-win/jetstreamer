//! Private, additive extension to the E1000-only rooted VM build.
use super::{Result, check, run};
use std::{fs, io::Write, path::Path, process::Command};

const PACKAGES: [(&str, &str, &str); 6] = [
    (
        "solana-vote-program",
        "3.1.12",
        "ac7f37540da27c0ec132ee1b5380ad32d98663afba7ade3581f2d963fd2f63c2",
    ),
    (
        "solana-vote-interface",
        "4.0.4",
        "db6e123e16bfdd7a81d71b4c4699e0b29580b619f4cd2ef5b6aae1eb85e8979f",
    ),
    (
        "solana-svm-feature-set",
        "3.1.12",
        "08924d3b4918008d75a5807e73af8eb9f1c409067c772de518d1dd67dd4c03de",
    ),
    (
        "solana-builtins-default-costs",
        "3.1.12",
        "5c6cd4d41f391f427e64e03fb00fb0c93443f18464dafd71e06f996ac03a3982",
    ),
    (
        "solana-bls-signatures",
        "3.3.0",
        "654ea8d31bbb4b0b9c28f9c545edb32691de27d4e2fc0e252c1ff47da50c5f2a",
    ),
    (
        "solana-system-program",
        "3.1.12",
        "578e44e2abb14c34efbc0074f9009132f12ff66cc3ab1a7715d24b6801bb7f32",
    ),
];
const LOCK: &str = "28fe4355143bf2c961d9497a944f0599e7d1f236eb8d3b6b3fdb285066c1ac04";

pub(super) fn extend(dir: &Path, cache: &Path, bls: &Path, config: &mut String) -> Result<()> {
    for (name, version, sha) in PACKAGES {
        let archive = if name == "solana-bls-signatures" {
            bls.to_path_buf()
        } else {
            cache.join(format!("{name}-{version}.crate"))
        };
        let bytes = fs::read(archive)?;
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
        config.push_str(&format!("{name} = {{ path = \"{}\" }}\n", path.display()));
    }
    for patch in [
        include_bytes!("cost.patch").as_slice(),
        include_bytes!("author.patch"),
        include_bytes!("rewards.patch"),
        include_bytes!("limit.patch"),
        include_bytes!("lock.patch"),
        include_bytes!("prefund.patch"),
    ] {
        run(
            Command::new("/usr/bin/git").current_dir(dir).args([
                "apply",
                "--whitespace=error",
                "-",
            ]),
            patch,
        )?;
    }
    check(&fs::read(dir.join("Cargo.lock"))?, LOCK)?;
    fs::OpenOptions::new()
        .append(true)
        .open(dir.join("solana-runtime/src/serde_snapshot/rooted.rs"))?
        .write_all(include_bytes!("active.rs"))?;
    config.insert_str(
        config
            .find("[env]\n")
            .ok_or("missing overlay environment")?
            + "[env]\n".len(),
        "JETSTREAMER_ROOTED_VOTE = \"1\"\n",
    );
    Ok(())
}
