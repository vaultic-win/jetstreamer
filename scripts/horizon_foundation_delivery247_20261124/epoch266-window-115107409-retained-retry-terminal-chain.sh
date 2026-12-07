#!/usr/bin/bash
set -euo pipefail

collector=$1
launch_sha=$2
exit_directory=/var/lib/jetstreamer/horizon266-window-115107409-retained-pid1-exit-v2/evidence
terminal_directory=/var/lib/jetstreamer/horizon266-window-115107409-retained-terminal-v2/evidence

"$collector" capture-window115107409-retained-retry-exit "$launch_sha" "$exit_directory"
exit_sha=$(/usr/bin/sha256sum "$exit_directory/pid1-exit.json" | /usr/bin/cut -d ' ' -f 1)
"$collector" collect-window115107409-retained-retry-terminal "$launch_sha" "$exit_sha" "$terminal_directory"
"$collector" finish-window115107409-retained-retry-terminal "$launch_sha"
