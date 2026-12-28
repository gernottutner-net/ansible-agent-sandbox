#!/usr/bin/env bash
# destroy.sh run|up: destroys rt-vm, from the working directory it was made in.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/${1:?run or up}" || exit 1
play destroy destroy --limit rt-vm -e destroy_confirm=yes
leftovers
