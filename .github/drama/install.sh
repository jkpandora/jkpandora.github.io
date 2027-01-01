#!/bin/bash
# ติดตั้งบน VPS (root): ตัวเขียนบท 04:20 + workflow DRAMA-1 ใน n8n (เพิ่มใหม่แบบปิดไว้ ไม่แก้ของเดิม ไม่ restart)
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo 'ต้องรันด้วย root'; exit 1; }
B=/root/drama/auto; mkdir -p "$B"; umask 077
cx=$(bash -lc 'command -v codex' | tail -1); [ -x "$cx" ] || { echo 'หา codex ไม่เจอ'; exit 1; }
"$cx" login status 2>&1 | grep -qi chatgpt || { echo 'Codex ยังไม่ได้ล็อกอิน ChatGPT'; exit 1; }
echo "1/4 Codex พร้อม"
if [ ! -d "$B/site/.git" ]; then ok=
  while read -r c; do d=${c%/.git/config}; u=$(git -c safe.directory='*' -C "$d" remote get-url --push origin 2>/dev/null) || continue
    rm -rf "$B/site"; GIT_TERMINAL_PROMPT=0 git clone -q --depth 1 -b main "$u" "$B/site" 2>/dev/null || continue
    if GIT_TERMINAL_PROMPT=0 git -C "$B/site" push -q --dry-run origin HEAD:main 2>/dev/null; then ok=1; break; fi
  done < <(find /root /srv /opt /data /home -maxdepth 7 -path '*/.git/config' -exec grep -l 'jkpandora\.github\.io' {} + 2>/dev/null)
  [ -n "$ok" ] || { rm -rf "$B/site"; echo 'ไม่พบสิทธิ์ push เดิมของ jkpandora.github.io ที่ root ใช้ได้'; exit 1; }
fi
git -C "$B/site" pull -q --ff-only; echo "2/4 สิทธิ์ส่งบทขึ้น GitHub พร้อม"
cp "$B"/site/.github/drama/{write.sh,drama.py,prompt.txt,schema.json,n8n.py} "$B/"; printf 'CODEX=%q\nPATH=%q\n' "$cx" "$(dirname "$cx"):/usr/local/bin:/usr/bin:/bin" > "$B/env"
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
systemctl daemon-reload; systemctl enable -q --now jk-drama.timer; echo "3/4 ตั้งเวลาเขียนบท 04:20 แล้ว"
t=$(mktemp -d); trap 'rm -rf "$t"; docker exec -u node n8n rm -f /tmp/drama-in.json /tmp/drama-out.json 2>/dev/null || true' EXIT
if docker exec -u node n8n n8n export:workflow --all --output=/tmp/drama-out.json >/dev/null 2>&1 && docker cp -q n8n:/tmp/drama-out.json "$t/all.json"; then
  if python3 "$B/n8n.py" "$t/all.json" "$t/new.json"; then
    docker exec -i -u node n8n sh -c 'cat > /tmp/drama-in.json' < "$t/new.json"
    docker exec -u node n8n n8n import:workflow --input=/tmp/drama-in.json >/dev/null 2>&1 && echo "4/4 เพิ่ม DRAMA-1 ใน n8n แล้ว (ยังปิดอยู่)" || echo '4/4 นำเข้า n8n ไม่สำเร็จ'
  fi
else echo '4/4 อ่านรายการ workflow จาก n8n ไม่ได้'; fi
echo '--- ให้ Astra เขียนบทของวันนี้ (1-5 นาที)'; bash "$B/write.sh" || true
