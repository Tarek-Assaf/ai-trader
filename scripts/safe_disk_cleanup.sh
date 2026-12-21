#!/usr/bin/env bash
set -euo pipefail

# Safe weekly cleanup for the ESXi host. Keep every running image plus at least
# one explicit rollback image; never touch trading data, journals or backups.
usage() {
  echo "usage: $0 --keep-image IMAGE [--keep-image IMAGE ...]" >&2
  exit 2
}

keep_images=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --keep-image)
      [[ $# -ge 2 ]] || usage
      keep_images+=("$2")
      shift 2
      ;;
    *) usage ;;
  esac
done
(( ${#keep_images[@]} >= 1 )) || usage

# Never remove an image referenced by a running container.
while IFS= read -r image; do
  [[ -n "$image" ]] && keep_images+=("$image")
done < <(docker ps --format '{{.Image}}')

docker container prune --force >/dev/null

mapfile -t images < <(docker image ls --format '{{.Repository}}:{{.Tag}}' | sort -u)
for image in "${images[@]}"; do
  protected=false
  for keep in "${keep_images[@]}"; do
    if [[ "$image" == "$keep" ]]; then
      protected=true
      break
    fi
  done
  if [[ "$protected" == false ]]; then
    docker image rm "$image" >/dev/null 2>&1 || true
  fi
done

# Bounded host caches and rotated logs only. No database, Redis, execution
# journal, audit log, alert journal, lake, proposal or backup path is touched.
if command -v journalctl >/dev/null 2>&1; then
  journalctl --vacuum-size=200M >/dev/null 2>&1 || true
fi
if command -v apt-get >/dev/null 2>&1; then
  apt-get clean >/dev/null 2>&1 || true
fi
if [[ -d /var/log ]]; then
  find /var/log -type f -name '*.log.*' ! -name '*.gz' -mtime +7 -exec gzip -n -- {} + 2>/dev/null || true
  find /var/log -type f -name '*.gz' -mtime +30 -delete 2>/dev/null || true
fi

df -h /
