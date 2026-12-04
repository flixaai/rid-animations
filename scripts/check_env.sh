#!/usr/bin/env bash
set -u

FAIL=0
cek() {
  if eval "$2" >/dev/null 2>&1; then
    echo "[OK] $1"
  else
    echo "[GAGAL] $1"
    FAIL=1
  fi
}

cek "python3 tersedia" "command -v python3"
cek "ffmpeg tersedia" "command -v ffmpeg"
cek "ffprobe tersedia" "command -v ffprobe"
cek "Pillow (PIL) terpasang" "python3 -c 'import PIL'"
cek "numpy terpasang" "python3 -c 'import numpy'"
cek "font bold sistem tersedia" "fc-match -f '%{file}' 'sans:bold' | grep -q '.'"

exit $FAIL