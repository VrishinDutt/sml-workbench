#!/usr/bin/env bash
# Canonical candidate entry point; historical launcher remains in Git history.
set -euo pipefail
exec bash "$(dirname "$0")/launch-candidate.sh" "$@"
