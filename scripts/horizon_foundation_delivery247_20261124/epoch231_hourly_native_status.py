"""Use the accepted epoch 231 owner in the coordinated native status pass."""

import sys


def run_native_binding(previous, version):
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter
    import epoch231_99811168_cadence as hourly
    import epoch266_115052244_cadence as predecessor

    hourly.checked_release()
    hourly.install_meter(diagnostic296_meter)
    predecessor.run_native_binding(previous, version)


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    run_native_binding(*sys.argv[2:])
