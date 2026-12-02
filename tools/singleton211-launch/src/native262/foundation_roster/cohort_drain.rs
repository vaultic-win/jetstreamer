//! Release sampled singleton bookings only after their exact native commit and guard drain.
use super::*;

const COLLECTOR_258: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-263-commit-source-v1/horizon-epoch257-commit-source",
    "438e9d3e1be592ffc62fd3c7d7ab4d3b133d70efe29b14485a29d4cc7ed08775",
);
const COLLECTOR_263: (&str, &str) = (
    "/var/lib/jetstreamer/horizon263-commit-source-v3/horizon-epoch257-commit-source",
    "f5c4ec79935c0270afbb1ab6a9a3fd1b06aefdc54d6d0828f9c613b3ddf9b088",
);
const TERMINALS: &str = "/var/lib/jetstreamer/horizon258-263-cohort-terminal-v1";

pub(super) const EPOCH258: Scope = Scope {
    registration: replay258::REGISTRATION,
    registration_sha: "53fca65d6996201c2a4b49b8897ccd7bcdc58454e7633af076569889af728535",
    guard: replay258::GUARD,
    collector: COLLECTOR_258,
};

pub(super) const SCOPES: [Scope; 2] = [
    EPOCH258,
    Scope {
        registration: replay263::REGISTRATION,
        registration_sha: "f41dec373f91e90256cd7462ad9fc35b1de1b2ff42411cbdd8ae4cba456b6086",
        guard: replay263::GUARD,
        collector: COLLECTOR_263,
    },
];

pub(super) struct Scope {
    pub(super) registration: ReplayRegistration,
    registration_sha: &'static str,
    guard: &'static str,
    collector: (&'static str, &'static str),
}

impl Scope {
    pub(super) fn closed(&self, n: &mut Native, sample: Option<&Value>) -> Result<Bound> {
        let epoch = self.registration.epoch;
        let unit = self.registration.unit;
        let path = Path::new(TERMINALS).join(format!("epoch-{epoch}-completion.json"));
        ensure!(
            path.try_exists()?,
            "epoch {epoch} needs its verified native commit and guard drain"
        );
        let proof = Bound::new(&path, hash(&path)?);
        let body = proof.sealed()?;
        let registration = Bound::new(self.registration.receipt.0, self.registration_sha);
        let registered = registration.sealed()?;
        let invocation = text(&registered, "invocation_id")?;
        if let Some(row) = sample {
            let owner = &row["producer"];
            ensure!(
                row["epoch"] == epoch
                    && row["phase"] == "replay"
                    && owner["Id"] == unit
                    && owner["InvocationID"] == invocation
                    && owner["MainPID"] == registered["main_pid"].to_string()
                    && owner["ControlGroup"] == format!("/system.slice/{unit}"),
                "epoch {epoch} drain does not match the sampled replay invocation"
            );
        }
        ensure!(
            body["schema"] == format!("foundation-epoch{epoch}-committed-guard-drain-v1")
                && body["epoch"] == epoch
                && body["producer"] == unit
                && body["invocation_id"] == invocation
                && body["registration"] == json!(registration)
                && body["capacity_released"] == true
                && body["publication_authorized"] == false,
            "epoch {epoch} drain does not match the original replay invocation"
        );
        let timer_unit = format!("{}.timer", self.guard);
        let guard_unit = format!("{}.service", self.guard);
        let timer = n.show_fields(&timer_unit, "ActiveState,Job")?;
        let guard = n.show_fields(
            &guard_unit,
            "ActiveState,MainPID,ControlPID,ControlGroup,Job",
        )?;
        ensure!(
            body["timer"]["unit"] == timer_unit
                && body["guard"]["unit"] == guard_unit
                && timer["ActiveState"] == "inactive"
                && timer["Job"] == ""
                && matches!(guard["ActiveState"].as_str(), Some("inactive" | "failed"))
                && guard["MainPID"] == "0"
                && guard["ControlPID"] == "0"
                && guard["ControlGroup"] == ""
                && guard["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(&guard_unit)
                    .try_exists()?,
            "epoch {epoch} guard still holds the replay reservation"
        );
        let collector = Bound::new(self.collector.0, self.collector.1);
        collector.artifact()?;
        let recorded: Value =
            serde_json::from_slice(&n.run(self.collector.0, &[&format!("--epoch{epoch}")])?)?;
        collector.artifact()?;
        ensure!(
            recorded["state"] == "local-cohort-committed"
                && recorded["unit"] == unit
                && recorded["invocation_id"] == invocation
                && recorded["publication_authorized"] == false
                && recorded == body["terminal"],
            "epoch {epoch} committed output differs from the drain receipt"
        );
        Ok(proof)
    }
}
