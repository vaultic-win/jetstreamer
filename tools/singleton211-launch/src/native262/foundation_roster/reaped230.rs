//! Recognize PID 1's collection of the exact failed 230 unit across a reboot.
use super::*;

const GUARD: &str = "horizon-230-middle-protective-v1.service";
const TIMER: &str = "horizon-230-middle-protective-v1.timer";

pub(super) fn failed(unit: &Value, invocation: &Value) -> bool {
    unit["Id"] == REPLAY_230
        && unit["InvocationID"] == *invocation
        && unit["ActiveState"] == "failed"
        && unit["SubState"] == "failed"
        && unit["Result"] == "exit-code"
        && unit["ExecMainStatus"] == "1"
        && unit["MainPID"] == "0"
        && unit["ControlPID"] == "0"
        && unit["NRestarts"] == "0"
        && unit["ControlGroup"] == ""
        && unit["Job"] == ""
}

fn absent(unit: &Value, name: &str) -> bool {
    unit["Id"] == name
        && unit["LoadState"] == "not-found"
        && unit["ActiveState"] == "inactive"
        && unit["SubState"] == "dead"
        && unit["InvocationID"] == ""
        && unit["Job"] == ""
}

pub(super) fn matches(
    terminal: &Value,
    invocation: &Value,
    producer: &Value,
    guard: &Value,
    timer: &Value,
    current_boot: &str,
) -> bool {
    let event = &terminal["manager_event"];
    let Some(previous_boot) = event["__CURSOR"]
        .as_str()
        .and_then(|cursor| cursor.split(';').find_map(|part| part.strip_prefix("b=")))
    else {
        return false;
    };
    let current = current_boot.replace('-', "");
    let is_boot = |id: &str| id.len() == 32 && id.bytes().all(|c| c.is_ascii_hexdigit());
    is_boot(&current)
        && is_boot(previous_boot)
        && current != previous_boot
        && invocation.as_str().is_some_and(is_boot)
        && event["UNIT"] == REPLAY_230
        && event["INVOCATION_ID"] == *invocation
        && event["MESSAGE"] == format!("{REPLAY_230}: Failed with result 'exit-code'.")
        && failed(&terminal["producer"], invocation)
        && terminal["guard_after"]["Id"] == GUARD
        && terminal["guard_after"]["ActiveState"] == "inactive"
        && terminal["guard_after"]["MainPID"] == "0"
        && terminal["guard_after"]["ControlGroup"] == ""
        && terminal["guard_after"]["Job"] == ""
        && terminal["timer_after"]["Id"] == TIMER
        && terminal["timer_after"]["ActiveState"] == "inactive"
        && terminal["timer_after"]["InvocationID"] == ""
        && terminal["timer_after"]["Job"] == ""
        && absent(producer, REPLAY_230)
        && absent(guard, GUARD)
        && absent(timer, TIMER)
        && [producer, guard].iter().all(|unit| {
            unit["MainPID"] == "0" && unit["ControlPID"] == "0" && unit["ControlGroup"] == ""
        })
        && producer["NRestarts"] == "0"
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn needs_prior_failure_empty_units_and_a_new_boot() {
        let iid = json!("7".repeat(32));
        let prior = "a".repeat(32);
        let now = "b".repeat(32);
        let absent_unit = |name| {
            json!({"Id":name,"LoadState":"not-found","ActiveState":"inactive",
            "SubState":"dead","InvocationID":"","Job":"","MainPID":"0","ControlPID":"0",
            "ControlGroup":"","NRestarts":"0"})
        };
        let producer = absent_unit(REPLAY_230);
        let guard = absent_unit(GUARD);
        let timer = absent_unit(TIMER);
        let mut terminal = json!({"producer":{"Id":REPLAY_230,"InvocationID":iid,
            "ActiveState":"failed","SubState":"failed","Result":"exit-code","ExecMainStatus":"1",
            "MainPID":"0","ControlPID":"0","NRestarts":"0","ControlGroup":"","Job":""},
            "manager_event":{"UNIT":REPLAY_230,"INVOCATION_ID":iid,
            "MESSAGE":format!("{REPLAY_230}: Failed with result 'exit-code'."),
            "__CURSOR":format!("s=example;b={prior};i=1")},
            "guard_after":{"Id":GUARD,"ActiveState":"inactive","MainPID":"0","ControlGroup":"","Job":""},
            "timer_after":{"Id":TIMER,"ActiveState":"inactive","InvocationID":"","Job":""}});
        assert!(matches(&terminal, &iid, &producer, &guard, &timer, &now));
        assert!(!matches(&terminal, &iid, &producer, &guard, &timer, &prior));
        assert!(!matches(&terminal, &iid, &producer, &guard, &timer, ""));
        for (key, value) in [
            ("InvocationID", "other"),
            ("ControlPID", "4"),
            ("LoadState", "loaded"),
        ] {
            let mut current = producer.clone();
            current[key] = json!(value);
            assert!(!matches(&terminal, &iid, &current, &guard, &timer, &now));
        }
        let mut live_guard = guard.clone();
        live_guard["ActiveState"] = json!("activating");
        assert!(!matches(
            &terminal,
            &iid,
            &producer,
            &live_guard,
            &timer,
            &now
        ));
        terminal["producer"]["ExecMainStatus"] = json!("0");
        assert!(!matches(&terminal, &iid, &producer, &guard, &timer, &now));
    }
}
