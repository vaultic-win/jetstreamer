"""Capture the next real systemd guard activation before releasing the producer."""
import subprocess


def timer_deadline(timer, state, guard, guard_ref):
    assert timer == GUARD_TIMER and state["Id"] == timer
    service = timer.removesuffix(".timer") + ".service"
    assert state["Triggers"] == service and state["ActiveState"] == "active"
    assert native.HEX_INVOCATION.fullmatch(state["InvocationID"])
    encoded = "".join(c if c.isalnum() else "_%02x" % ord(c) for c in timer)
    args = ["busctl", "get-property", "org.freedesktop.systemd1",
            "/org/freedesktop/systemd1/unit/" + encoded,
            "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic"]

    def observed_deadline():
        kind, raw = subprocess.check_output(args, text=True, timeout=3).split()
        assert kind == "t" and raw.isascii() and raw.isdecimal()
        return int(raw)

    due = observed_deadline()
    assert native.require_guard_timer(timer, guard, guard_ref) == state
    assert observed_deadline() == due
    now = time.monotonic_ns() // 1000
    # The recurring timer is armed five seconds after the last inactive event.
    assert 0 < due - now <= 6_000_000
    return {"timer_invocation": state["InvocationID"],
            "observed_monotonic_usec": now, "next_elapse_monotonic_usec": due}
