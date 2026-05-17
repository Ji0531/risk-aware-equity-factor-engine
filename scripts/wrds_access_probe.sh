#!/usr/bin/env bash
set -euo pipefail

python -m src.data.wrds_access_probe "$@"
