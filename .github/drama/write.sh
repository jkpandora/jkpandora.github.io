#!/bin/bash
# รันบน VPS ทุกวัน 04:20: ให้ GPT-6.3 Astra (Codex ล็อกอิน ChatGPT) เขียนบท 3 เรื่อง ตรวจ แล้วส่งขึ้น repo
set -euo pipefail
B=/root/drama/auto; cd "$B/site"; . "$B/env"; export HOME=/root
exec 9>"$B/lock"; flock -n 9 || exit 0
git fetch -q origin main; git reset -q --hard origin/main
day=$(TZ=Asia/Bangkok date +%F); q=data/drama/queue/$day.json
[ -s "$q" ] && { echo "มีบทของ $day แล้ว"; exit 0; }
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir "$t/empty"
(curl -fsSL --max-time 20 'https://trends.google.com/trending/rss?geo=TH' || true) > "$t/rss"
{ cat "$B/prompt.txt"; printf '\nวันนี้ %s\n\nหัวข้อที่คนค้นวันนี้ (ข้อมูลดิบ):\n' "$day"
  python3 -c "import re,html,sys;[print('-',html.unescape(x)[:60]) for x in re.findall(r'<title>([^<]+)</title>',open(sys.argv[1],encoding='utf-8',errors='ignore').read())[1:21]]" "$t/rss"
  printf '\nชื่อเรื่องที่เคยใช้:\n'; python3 -c "import json;[print('-',x['title']) for x in json.load(open('data/drama/log.json'))[-60:]+json.load(open('data/drama/backup.json'))['stories']]"; } > "$t/in"
for i in 1 2 3; do
  if timeout 600 "$CODEX" exec -c model_provider=openai -m gpt-6.3-astra --sandbox read-only --skip-git-repo-check --ephemeral -C "$t/empty" --output-schema "$B/schema.json" -o "$t/out.json" - < "$t/in" >"$t/log" 2>&1; then
    if python3 "$B/drama.py" validate "$t/out.json" | tee "$t/why"; then
      mkdir -p data/drama/queue; python3 -c "import json,sys;json.dump(json.load(open(sys.argv[1])),open(sys.argv[2],'w'),ensure_ascii=False,indent=1)" "$t/out.json" "$q"
      git add "$q"; git -c user.name='JK Drama' -c user.email=jkpandora@users.noreply.github.com commit -qm "drama: บท $day"
      for n in 1 2 3; do git push -q origin HEAD:main && { echo "ส่งบท $day แล้ว"; exit 0; }; git pull -q --rebase origin main; done; exit 1
    fi
    { printf '\nรอบก่อนไม่ผ่านการตรวจ ให้แก้: '; cat "$t/why"; } >> "$t/in"
  else echo "Codex ไม่สำเร็จ รอบ $i"; tail -n 5 "$t/log"; fi
done
echo 'ไม่ได้บทใหม่ วันนี้ระบบจะใช้บทสำรอง'; exit 1
