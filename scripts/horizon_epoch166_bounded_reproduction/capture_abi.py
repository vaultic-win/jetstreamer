"""The old parent and rebuilt v1.5.6 worker share this exact framed protocol."""

import hashlib
from pathlib import Path
import struct
import subprocess
import sys


BASE = "solana-v1.5.6"
RELEASE = "v1.5.6"
REVISION = "01e4d0a1e9917701d1a148e1043b0ccf545c27f1"
COMPILER = "rustc 1.49.0 (e1884a8e3 2020-12-29)"
TARGET = "x86_64-unknown-linux-gnu"
GENESIS = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"


def frame(number, body, payload=b""):
    data = struct.pack("<QI", number, body) + payload
    return struct.pack("<I", len(data)) + data


def string(value):
    raw = value.encode()
    return struct.pack("<Q", len(raw)) + raw


def check(path, expected):
    with path.open("rb") as fd:
        if hashlib.file_digest(fd, "sha256").hexdigest() != expected:
            raise SystemExit("incorrect epoch 166 worker digest")
    hello = struct.pack("<H", 5)
    requests = frame(1, 0, hello) + frame(2, 4) + frame(3, 5)
    handshake = hello + string(BASE) + struct.pack("<I", 0)
    handshake += b"".join(map(string, (RELEASE, REVISION, COMPILER, TARGET, GENESIS)))
    replies = frame(1, 0, handshake) + frame(2, 4) + frame(3, 5)
    result = subprocess.run([path], input=requests, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=15, check=True)
    if result.stdout != replies:
        raise SystemExit("epoch 166 worker changed the exact Hello/Ping/Shutdown ABI")
    print("v1.5.6 protocol 5 Hello/Ping/Shutdown passed")


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2])
