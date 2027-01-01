"""สร้าง workflow DRAMA-1 จาก credential ที่มีอยู่ใน n8n: n8n.py <ไฟล์ export> <ไฟล์ผลลัพธ์> (พิมพ์เฉพาะชื่อ ไม่พิมพ์ค่าลับ)"""
import json, sys
W = json.load(open(sys.argv[1], encoding='utf-8')); W = W if isinstance(W, list) else [W]
if any(w.get('id') == 'Drama1Auto000001' for w in W): sys.exit('มี DRAMA-1 อยู่แล้ว ไม่ทับของเดิม')
W.sort(key=lambda w: not str(w.get('name', '')).upper().startswith('SHOP')); gh = tg = chat = None
for w in W:
    for n in w.get('nodes', []):
        c = n.get('credentials') or {}; p = n.get('parameters') or {}
        if not gh and n['type'].endswith('.httpRequest') and 'api.github.com' in str(p.get('url')):
            k = next((k for k in c if k in ('githubApi', 'httpHeaderAuth', 'httpBearerAuth')), None)
            if k: gh = (k, c[k])
        if not tg and n['type'].endswith('.telegram') and 'telegramApi' in c and str(w.get('name', '')).upper().startswith('SHOP'):
            i = str(p.get('chatId', ''))
            if i.lstrip('-').isdigit(): tg, chat = c['telegramApi'], i
print('GitHub credential:', gh[1].get('name') if gh else 'ไม่พบ ต้องเลือกเองใน n8n'); print('Telegram credential:', tg.get('name') if tg else 'ไม่พบ ต้องเลือกเองใน n8n')
fb = sorted({(k, str(c.get('name'))) for w in W for n in w.get('nodes', []) if 'facebook.com' in json.dumps(n.get('parameters') or {}) for k, c in (n.get('credentials') or {}).items()}); print('Facebook credential:', fb or 'ไม่พบ')
A = {'authentication': 'genericCredentialType', 'genericAuthType': gh[0]} if gh and gh[0] != 'githubApi' else {'authentication': 'predefinedCredentialType', 'nodeCredentialType': 'githubApi'}
C = {'credentials': {gh[0]: gh[1]}} if gh else {}; R = 'https://api.github.com/repos/jkpandora/jkpandora.github.io/'; x = [0]
def N(name, typ, v, par, **k): x[0] += 1; return {'id': f'drama{x[0]}', 'name': name, 'type': 'n8n-nodes-base.' + typ, 'typeVersion': v, 'position': [x[0] * 220, 300], 'parameters': par, **k}
H = lambda a: {'sendHeaders': True, 'headerParameters': {'parameters': [{'name': 'Accept', 'value': a}, {'name': 'User-Agent', 'value': 'n8n-drama'}]}}
S = '''const h = $now.setZone('Asia/Bangkok').hour;
return [{ json: { slot: h < 15 ? '1' : h < 19 ? '2' : '3', date: $now.setZone('Asia/Bangkok').toISODate() } }];'''
M = '''const s = $('เลือกรอบ').first().json;
let rows = $input.first().json.data; try { rows = JSON.parse(rows); } catch (e) { rows = null; }
const r = Array.isArray(rows) && rows.find(v => v.date === s.date && String(v.slot) === s.slot);
const text = r ? `🎬 ละครรอบ ${s.slot}: ${r.title}\\nFacebook: ${r.facebook || 'ปิดอยู่'}\\nTikTok: ${r.tiktok || 'ปิดอยู่'}\\nบทจาก: ${r.source}`
  : `⚠️ ละครรอบ ${s.slot} ยังไม่มีผลโพสต์ ดูที่ github.com/jkpandora/jkpandora.github.io/actions/workflows/drama.yml`;
return [{ json: { text } }];'''
n = [N('ทุกวัน 11:30 17:30 20:30', 'scheduleTrigger', 1.2, {'rule': {'interval': [{'field': 'cronExpression', 'expression': e} for e in ('30 11 * * *', '30 17 * * *', '30 20 * * *')]}}),
     N('เลือกรอบ', 'code', 2, {'jsCode': S}),
     N('สั่งทำและโพสต์ละคร', 'httpRequest', 4.2, {'method': 'POST', 'url': R + 'actions/workflows/drama.yml/dispatches', **A, **H('application/vnd.github+json'), 'sendBody': True, 'specifyBody': 'json', 'jsonBody': "={{ JSON.stringify({ ref: 'main', inputs: { slot: $json.slot, mode: 'post' } }) }}", 'options': {}}, onError='continueRegularOutput', **C),
     N('รอ 10 นาที', 'wait', 1.1, {'amount': 10, 'unit': 'minutes'}, webhookId='drama-wait-0001'),
     N('อ่านผล', 'httpRequest', 4.2, {'url': R + 'contents/data/drama/log.json?ref=main', **A, **H('application/vnd.github.raw+json'), 'options': {'response': {'response': {'responseFormat': 'text'}}}}, onError='continueRegularOutput', **C),
     N('สรุปผล', 'code', 2, {'jsCode': M}),
     N('แจ้งกลุ่ม', 'telegram', 1.2, {'chatId': chat or '', 'text': '={{ $json.text }}', 'additionalFields': {'appendAttribution': False}}, **({'credentials': {'telegramApi': tg}} if tg else {}))]
con = {a['name']: {'main': [[{'node': b['name'], 'type': 'main', 'index': 0}]]} for a, b in zip(n, n[1:])}
json.dump([{'id': 'Drama1Auto000001', 'name': 'DRAMA-1 ละครคุณธรรม 3 คลิปต่อวัน', 'active': False, 'nodes': n, 'connections': con, 'settings': {'timezone': 'Asia/Bangkok', 'executionOrder': 'v1'}}], open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
