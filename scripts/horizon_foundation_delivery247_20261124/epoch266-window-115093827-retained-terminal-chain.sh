#!/usr/bin/bash
set -euo pipefail

collector=$1
launch_sha=$2
exit_directory=/var/lib/jetstreamer/horizon266-window-115093827-retained-pid1-exit-v1/evidence
terminal_directory=/var/lib/jetstreamer/horizon266-window-115093827-retained-terminal-v1/evidence

"$collector" capture-window115093827-retained-exit "$launch_sha" "$exit_directory"
exit_sha=$(/usr/bin/sha256sum "$exit_directory/pid1-exit.json" | /usr/bin/cut -d ' ' -f 1)
"$collector" collect-window115093827-retained-terminal "$launch_sha" "$exit_sha" "$terminal_directory"
"$collector" finish-window115093827-retained-terminal "$launch_sha"
