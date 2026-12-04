#!/usr/bin/bash
set -euo pipefail

collector=$1
launch_sha=$2
invocation=$3
exit_directory=/var/lib/jetstreamer/horizon230-following-99532078-exit-v1/evidence
terminal_directory=/var/lib/jetstreamer/horizon230-following-99532078-terminal-collector-v1/evidence

"$collector" capture-hourly230-99540161-exit "$launch_sha" "$invocation" "$exit_directory"
exit_receipt=$exit_directory/pid1-exit.json
exit_sha=$(/usr/bin/sha256sum "$exit_receipt" | /usr/bin/cut -d ' ' -f 1)

# The producer has exited. Keep its booking and guard until the archive is verified.
/usr/bin/systemd-run --quiet --wait --pipe \
    --unit=epoch230-following-99532078-terminal-collector-v1 \
    --property=Type=exec --property=RuntimeMaxSec=1800s \
    --property=AllowedCPUs=121 --property=MemoryMax=4G --property=MemorySwapMax=0 \
    --property=ProtectSystem=strict --property=ProtectHome=read-only \
    --property=PrivateNetwork=yes --property=NoNewPrivileges=yes \
    --property=ReadWritePaths="${terminal_directory%/*}" \
    "$collector" collect-hourly230-99540161-terminal "$launch_sha" "$invocation" \
    "$exit_receipt" "$exit_sha" "$terminal_directory"

"$collector" finish-hourly230-99540161-terminal "$launch_sha" "$invocation"
