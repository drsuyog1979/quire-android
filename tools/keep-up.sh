#!/usr/bin/env bash
# For the guide ZOTERO-GUIDE.md: starts containers again once the drive they need is back, for example
# after a power cut. Run it every few minutes. It only starts what is stopped or doesn't see its files.
#
#   keep-up.sh CHECK_FILE CONTAINER...
#
# CHECK_FILE is a file on the drive, such as /mnt/drive/Books/.drive-is-here. If a container was stopped on
# purpose, take its name out of the schedule first, or this starts it again.
set -euo pipefail
here=${1:?give a file on the drive}; shift
here=$(realpath -m "$here")
if [ ! -f "$here" ]; then
  echo "$(date '+%F %T') the drive isn't there ($here)"
  exit 1
fi
for c in "$@"; do
  docker inspect "$c" >/dev/null 2>&1 || { echo "there is no container called $c" >&2; continue; }
  if [ "$(docker inspect -f '{{.State.Running}}' "$c")" != true ]; then
    echo "$(date '+%F %T') starting $c"
    docker start "$c" >/dev/null
    continue
  fi
  # Started before the drive came: the container still looks into the empty folder underneath.
  docker inspect -f '{{range .Mounts}}{{println .Source .Destination}}{{end}}' "$c" | while read -r src dst; do
    if [ "$src" = "$(dirname "$here")" ] && ! docker exec "$c" test -f "$dst/$(basename "$here")"; then
      echo "$(date '+%F %T') restarting $c, which doesn't see the drive"
      docker restart "$c" >/dev/null
    fi
  done
done
