fn main() {
    if let Err(error) = horizon_singleton211_launch::native262::foundation_roster::run() {
        eprintln!("{error:#}");
        let retry = std::env::args_os()
            .nth(2)
            .is_some_and(|flag| flag == "--extraction271-event")
            && error.to_string() == "Foundation cadence lock is busy";
        std::process::exit(if retry { 75 } else { 1 });
    }
}
