#!/bin/bash
# รันบน VPS 06:40 11:40 17:40: push data/drama/go เพื่อให้ GitHub ทำคลิปรอบนั้น (n8n DRAMA-1 โพสต์เพจต่อ 07:10 12:10 18:10)
set -euo pipefail
B=/root/drama/auto; S=/var/lib/jk-drama/site; cd "$S"; . "$B/env"; export HOME=/root
g() { runuser -u "$OWNER" -- env HOME="$OHOME" GIT_TERMINAL_PROMPT=0 git -C "$S" "$@" </dev/null; }
exec 9>"$B/lock"; flock -w 900 9 || exit 1
h=$((10#$(TZ=Asia/Bangkok date +%H))); slot=$(( h < 10 ? 1 : h < 15 ? 2 : 3 )); line="$(TZ=Asia/Bangkok date +%F) $slot"
for n in 1 2 3 4; do g fetch -q --depth 1 origin main; g reset -q --hard FETCH_HEAD
  [ "$(cat data/drama/go 2>/dev/null)" = "$line" ] && { echo "OK: $line already sent"; exit 0; }
  echo "$line" > data/drama/go; chown "$OWNER" data/drama/go; g add data/drama/go; g -c user.name='JK Drama' -c user.email=jkpandora@users.noreply.github.com commit -qm "drama: go $line"
  g push -q origin HEAD:main && { echo "OK: $line sent"; exit 0; }; sleep 5
done; exit 1
