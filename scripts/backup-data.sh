#!/bin/sh
# Archive DATA_DIR. The archive contains company records, the certification
# library, product records, and uploads. It does not contain the generated site;
# rebuild that with `python -m app.build` after restore.
set -eu

DATA_DIR="${DATA_DIR:-./data}"
if [ ! -d "$DATA_DIR" ]; then
  echo "DATA_DIR does not exist: $DATA_DIR" >&2
  exit 1
fi

STAMP=$(date +%Y%m%d-%H%M%S)
OUT="${1:-battery-data-${STAMP}.tar.gz}"
PARENT=$(CDPATH= cd -- "$(dirname "$DATA_DIR")" && pwd)
NAME=$(basename "$DATA_DIR")

tar -czf "$OUT" -C "$PARENT" "$NAME"
echo "Wrote $OUT"
