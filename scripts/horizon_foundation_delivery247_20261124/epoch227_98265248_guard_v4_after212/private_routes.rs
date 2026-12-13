fn private_host(unit: &str) -> Option<&'static Path> {
    match unit {
        super::EPOCH227_98265248_RETRY_UNIT => Some(Path::new(RETRY_HOST)),
        super::EPOCH227_98265248_PRIVATE_UNIT => Some(Path::new(PRIVATE_HOST)),
        _ => None,
    }
}
fn producer_root_path<'a>(unit: &str, host: &'a Path) -> Result<&'a Path> {
    if let Some(expected) = private_host(unit) {
        ensure!(host == expected, "retry host root mismatch");
        Ok(Path::new(RETRY_VISIBLE))
    } else {
        ensure!(host != Path::new(RETRY_HOST) && host != Path::new(PRIVATE_HOST), "foreign unit using retry root");
        Ok(host)
    }
}
pub(super) fn retry_worker_root<'a>(group: &str, host: &'a Path) -> Result<&'a Path> {
    for unit in [super::EPOCH227_98265248_RETRY_UNIT,super::EPOCH227_98265248_PRIVATE_UNIT] {
        if group == format!("/system.slice/{unit}") {
            producer_root_path(unit,host)?;
            return Ok(Path::new("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1/scratch/.historical-runtime"));
        }
    }
    ensure!(host != Path::new(RETRY_HOST) && host != Path::new(PRIVATE_HOST), "foreign retry cgroup");
    Ok(host)
}
