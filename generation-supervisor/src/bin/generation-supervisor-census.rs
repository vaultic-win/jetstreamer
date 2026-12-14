//! Read-only process census for a non-root supervisor. Build with
//! cargo build --release --bin generation-supervisor-census. An administrator
//! must install this exact reviewed binary at /usr/local/libexec/generation-supervisor-census
//! root:root 0555. The only sudoers command needed by the supervisor is
//! /usr/local/libexec/generation-supervisor-census "" (no arguments). Do not
//! grant sudo to the main binary. A refusal never authorizes local cleanup.
fn main() {
    let accepted = std::env::args_os().len() == 1
        && generation_supervisor::storage::privileged_census(std::io::stdin().lock()).is_ok();
    if accepted {
        println!("unreferenced-v1");
    } else {
        std::process::exit(1);
    }
}
