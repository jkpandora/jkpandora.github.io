#!/bin/bash
# ติดตั้งบน VPS (root): ตัวเขียนบท 04:20 + workflow DRAMA-1 ใน n8n (เพิ่มใหม่แบบปิดไว้ ไม่แก้ของเดิม ไม่ restart)
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo 'Run as root'; exit 1; }
cd /; B=/root/drama/auto; W=/var/lib/jk-drama; S=$W/site; mkdir -p "$B" "$W"; chmod 711 "$W"
cx=$(bash -lc 'command -v codex' | tail -1); [ -x "$cx" ] || { echo '1/4 FAIL: codex not found'; exit 1; }
"$cx" login status 2>&1 | grep -qi chatgpt || { echo '1/4 FAIL: codex is not logged in with ChatGPT'; exit 1; }
echo '1/4 OK: Codex ready'
# ใช้สิทธิ์ push เดิมของเว็บ: รันเป็นเจ้าของ clone เดิม และคัดลอกเฉพาะค่า git ของ clone นั้น ไม่พิมพ์ค่าใด
g() { runuser -u "$OWNER" -- env HOME="$OHOME" GIT_TERMINAL_PROMPT=0 git "$@" </dev/null; }
ok=; mapfile -t L < <({ echo /data/cloud_1tb/jkpandora.github.io/.git/config; find /root /srv /opt /data /home -maxdepth 7 -path '*/.git/config' -exec grep -l 'jkpandora\.github\.io' {} + 2>/dev/null; } | awk '!x[$0]++')
for c in "${L[@]}"; do [ -f "$c" ] || continue; d=${c%/.git/config}
  for OWNER in $(printf '%s\n' "$(stat -c %U "$c")" root | awk '!x[$0]++'); do OHOME=$(getent passwd "$OWNER" | cut -d: -f6); rm -rf "$S"; mkdir "$S"; chown "$OWNER" "$S"; chmod 700 "$S"
    u=$(g -c safe.directory='*' -C "$d" remote get-url --push origin 2>/dev/null) || continue
    g init -q -b main "$S" && g -C "$S" remote add origin "$u" || continue
    for k in core.sshCommand credential.helper; do v=$(g -c safe.directory='*' -C "$d" config --get "$k" 2>/dev/null) && g -C "$S" config "$k" "$v" || true; done
    if g -C "$S" fetch -q --depth 1 origin main 2>"$W/err" && g -C "$S" reset -q --hard FETCH_HEAD && g -C "$S" push -q --dry-run origin HEAD:main 2>"$W/err"; then ok=1; break 2; fi
    echo "   - $d as $OWNER: $(grep -oiE 'permission denied|could not read username|authentication failed|not found|dubious ownership|host key verification failed|read.only|403' "$W/err" | head -1)"
  done
done
[ -n "$ok" ] || { rm -rf "$S"; echo '2/4 FAIL: no push access found. Send this screen to Claude.'; exit 1; }
echo "2/4 OK: can push to GitHub (as $OWNER)"
cp "$S"/.github/drama/{write.sh,go.sh,drama.py,prompt.txt,schema.json,n8n.py} "$B/"; printf 'CODEX=%q\nPATH=%q\nOWNER=%q\nOHOME=%q\n' "$cx" "$(dirname "$cx"):/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" "$OWNER" "$OHOME" > "$B/env"
cat > /etc/systemd/system/jk-drama.service <<U
[Unit]
Description=JK Drama: Astra writes 3 stories
[Service]
Type=oneshot
Nice=10
ExecStart=/bin/bash $B/write.sh
U
cat > /etc/systemd/system/jk-drama.timer <<U
[Timer]
OnCalendar=*-*-* 04:20:00 Asia/Bangkok
Persistent=true
[Install]
WantedBy=timers.target
U
cat > /etc/systemd/system/jk-drama-go.service <<U
[Unit]
Description=JK Drama: order the next clip
[Service]
Type=oneshot
ExecStart=/bin/bash $B/go.sh
U
cat > /etc/systemd/system/jk-drama-go.timer <<U
[Timer]
OnCalendar=*-*-* 06:40:00 Asia/Bangkok
OnCalendar=*-*-* 11:40:00 Asia/Bangkok
OnCalendar=*-*-* 17:40:00 Asia/Bangkok
[Install]
WantedBy=timers.target
U
systemctl daemon-reload; systemctl enable -q --now jk-drama.timer jk-drama-go.timer; echo "3/4 OK: Astra writes at 04:20, clips ordered at 06:40 11:40 17:40"
t=$(mktemp -d); trap 'rm -rf "$t"; docker exec -u node n8n rm -f /tmp/drama-in.json /tmp/drama-out.json 2>/dev/null || true' EXIT
if docker exec -u node n8n n8n export:workflow --all --output=/tmp/drama-out.json >/dev/null 2>&1 && docker cp -q n8n:/tmp/drama-out.json "$t/all.json"; then
  if python3 "$B/n8n.py" "$t/all.json" "$t/new.json"; then
    docker exec -i -u node n8n sh -c 'cat > /tmp/drama-in.json' < "$t/new.json"
    docker exec -u node n8n n8n import:workflow --input=/tmp/drama-in.json >/dev/null 2>&1 && echo "4/4 OK: DRAMA-1 added to n8n (still OFF)" || echo '4/4 FAIL: n8n import'
  fi
else echo '4/4 FAIL: cannot read n8n workflows'; fi
echo '--- Astra is writing today stories (1-5 minutes)'; bash "$B/write.sh" || true
