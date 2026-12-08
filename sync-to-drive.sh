#!/bin/bash
set -euo pipefail

REMOTE="gdrive"
SOURCE="/home/renku/work/dwight-ai/dwight-lora-adapter-gemma4-scene"
DEST="dwight-ai/dwight-adapter-scene"

command -v rclone >/dev/null 2>&1 || {
    echo "rclone not found — install + configure it first (see repo notes)."
    exit 1
}

if [ ! -d "$SOURCE" ]; then
    echo "Source not found: $SOURCE (run training first)."
    exit 1
fi

rclone copy "$SOURCE" "$REMOTE:$DEST" \
  --progress \
  --transfers 4 \
  --checkers 8 \
  --drive-chunk-size 64M
