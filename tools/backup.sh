#!/usr/bin/env bash
# Nightly backup for the guide ZOTERO-GUIDE.md. It only adds; the one thing it deletes are its own
# data archives older than KEEP_DAYS, and it always leaves the newest seven.
#
#   backup.sh SETTINGS          make a backup
#   backup.sh SETTINGS check    say whether the last good backup is recent (exit 1 if not)
#
# SETTINGS is a file like this:
#   CONTAINER=quire
#   BOOKS=/path/to/Books                      the books folder on this computer
#   ZOTERO_FILES=/path/to/webdav/zotero       the folder with Zotero's .zip files; leave empty if it isn't here
#   BACKUP_TO=/mnt/backupdisk/quire-backup    must exist and hold an empty file called .quire-backup
#   KEEP_DAYS=30
set -euo pipefail
umask 077
CONTAINER=quire BOOKS= ZOTERO_FILES= BACKUP_TO= KEEP_DAYS=30
. "$(realpath "${1:?give the settings file}")"
die() { echo "BACKUP FAILED: $*" >&2; exit 1; }

# The marker file is only on the real backup disk, not in the empty folder left when it isn't mounted.
[ -n "$BACKUP_TO" ] && [ -f "$BACKUP_TO/.quire-backup" ] || die "$BACKUP_TO isn't there or has no .quire-backup file. Is the disk mounted?"
[[ "$KEEP_DAYS" =~ ^[0-9]+$ ]] || die "KEEP_DAYS must be a number"

if [ "${2:-}" = check ]; then
  last=$(cat "$BACKUP_TO/last-good" 2>/dev/null) || die "there was never a good backup"
  [ $(($(date +%s) - $(date -d "$last" +%s))) -lt 180000 ] || die "the last good one is from $last"
  echo "last good backup: $last"
  exit 0
fi

command -v rsync >/dev/null || die "rsync is not installed"
exec 9>"$BACKUP_TO/.lock"
flock -n 9 || die "another backup is running"
[ -n "$BOOKS" ] && [ -n "$(find "$BOOKS" -type f \( -iname '*.epub' -o -iname '*.pdf' \) -print -quit 2>/dev/null)" ] || die "no books in $BOOKS. Is the disk mounted?"
if [ -n "$ZOTERO_FILES" ]; then
  [ -n "$(find "$ZOTERO_FILES" -maxdepth 1 -name '*.zip' -print -quit 2>/dev/null)" ] || die "no Zotero files in $ZOTERO_FILES. Is the disk mounted?"
fi

mkdir -p "$BACKUP_TO/data" "$BACKUP_TO/books" "$BACKUP_TO/zotero-files"
new="$BACKUP_TO/data/quire-data-$(date +%Y%m%d-%H%M%S).tar.gz"
trap 'rm -f "$new.part"' EXIT
docker exec "$CONTAINER" python3 /data/quire-tool.py backup > "$new.part" || die "Quire's data couldn't be read"
docker exec -i "$CONTAINER" python3 /data/quire-tool.py verify-backup < "$new.part" || die "the archive isn't good"
mv "$new.part" "$new"
# The highlights once more as a file that opens without Quire, the newest for each day
mkdir -p "$BACKUP_TO/highlights"
if docker exec "$CONTAINER" test -f /data/highlights.db; then
  docker exec "$CONTAINER" cat /data/highlights.db > "$BACKUP_TO/highlights/.part" && mv "$BACKUP_TO/highlights/.part" "$BACKUP_TO/highlights/highlights-$(date +%Y%m%d).db" \
    || die "highlights.db couldn't be copied"
fi
# Without --delete: a book deleted by mistake stays in the backup.
rsync -a "$BOOKS/" "$BACKUP_TO/books/" || die "the books couldn't be copied"
[ -z "$ZOTERO_FILES" ] || rsync -a "$ZOTERO_FILES/" "$BACKUP_TO/zotero-files/" || die "the Zotero files couldn't be copied"

find "$BACKUP_TO/data" -name 'quire-data-*.tar.gz' -printf '%f\n' | sort | head -n -7 | while read -r f; do
  find "$BACKUP_TO/data/$f" -mtime "+$KEEP_DAYS" -delete
done
date '+%Y-%m-%d %H:%M:%S' > "$BACKUP_TO/last-good"
echo "backup done: $(basename "$new"), $(du -sh "$BACKUP_TO" | cut -f1) in all"
