#!/bin/bash
# รันบน VPS ทุกวัน 04:20: ให้ GPT-6.3 Astra (Codex ล็อกอิน ChatGPT) เขียนบท 3 เรื่อง ตรวจ แล้วส่งขึ้น repo
set -euo pipefail
B=/root/drama/auto; S=/var/lib/jk-drama/site; cd "$S"; . "$B/env"; export HOME=/root
g() { runuser -u "$OWNER" -- env HOME="$OHOME" GIT_TERMINAL_PROMPT=0 git -C "$S" "$@" </dev/null; }  # ใช้สิทธิ์ push ของเจ้าของ repo เดิม
exec 9>"$B/lock"; flock -n 9 || exit 0
g fetch -q --depth 1 origin main; g reset -q --hard FETCH_HEAD
day=$(TZ=Asia/Bangkok date +%F); q=data/drama/queue/$day.json
[ -s "$q" ] && { echo "OK: stories for $day already exist"; exit 0; }
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir "$t/empty"
(curl -fsSL --max-time 20 'https://trends.google.com/trending/rss?geo=TH' || true) > "$t/rss"
{ cat "$B/prompt.txt"; printf '\nวันนี้ %s\n\nหัวข้อที่คนค้นวันนี้ (ข้อมูลดิบ):\n' "$day"
  python3 -c "import re,html,sys;[print('-',html.unescape(x)[:60]) for x in re.findall(r'<title>([^<]+)</title>',open(sys.argv[1],encoding='utf-8',errors='ignore').read())[1:21]]" "$t/rss"
  printf '\nชื่อเรื่องที่เคยใช้:\n'; python3 -c "import json;[print('-',x['title']) for x in json.load(open('data/drama/log.json'))[-60:]+json.load(open('data/drama/backup.json'))['stories']]"; } > "$t/in"
for i in 1 2 3; do
  if timeout 600 "$CODEX" exec -c model_provider=openai -m gpt-6.3-astra --sandbox read-only --skip-git-repo-check --ephemeral -C "$t/empty" --output-schema "$B/schema.json" -o "$t/out.json" - < "$t/in" >"$t/log" 2>&1; then
    if python3 "$B/drama.py" validate "$t/out.json" | tee "$t/why"; then
      mkdir -p data/drama/queue; python3 -c "import json,sys;json.dump(json.load(open(sys.argv[1])),open(sys.argv[2],'w'),ensure_ascii=False,indent=1)" "$t/out.json" "$q"
      chown -R "$OWNER" data/drama/queue; g add "$q"; g -c user.name='JK Drama' -c user.email=jkpandora@users.noreply.github.com commit -qm "drama: บท $day"
      for n in 1 2 3; do g push -q origin HEAD:main && { echo "OK: stories for $day pushed"; exit 0; }; g fetch -q origin main; g rebase -q FETCH_HEAD; done; exit 1
    fi
    { printf '\nรอบก่อนไม่ผ่านการตรวจ ให้แก้: '; cat "$t/why"; } >> "$t/in"
  else echo "Codex failed, try $i"; tail -n 5 "$t/log"; fi
done
echo 'No new stories today, backup stories will be used'; exit 1
