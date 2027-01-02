"""สร้าง workflow DRAMA-1 จาก credential ที่มีอยู่ใน n8n: n8n.py <ไฟล์ export> <ไฟล์ผลลัพธ์> (พิมพ์เฉพาะชื่อ ไม่พิมพ์ค่าลับ)"""
import json, sys
W = json.load(open(sys.argv[1], encoding='utf-8')); W = W if isinstance(W, list) else [W]
if any(w.get('id') == 'Drama1Auto000001' for w in W): sys.exit('  DRAMA-1 already exists, left unchanged')
W.sort(key=lambda w: not str(w.get('name', '')).upper().startswith('SHOP')); gh = tg = chat = fb = None
for w in W:
    for n in w.get('nodes', []):
        c = n.get('credentials') or {}; p = n.get('parameters') or {}
        if not gh and n['type'].endswith('.httpRequest') and 'api.github.com' in str(p.get('url')):
            k = next((k for k in c if k in ('githubApi', 'httpHeaderAuth', 'httpBearerAuth')), None)
            if k: gh = (k, c[k])
        if str(w.get('name', '')).upper().startswith('SHOP-FB') and 'facebook.com' in json.dumps(p) and (not fb or w.get('active')):  # เพจ Jk-shop ใช้ credential เดิม
            k = next((k for k in ('facebookGraphApi', 'httpHeaderAuth', 'httpBearerAuth', 'httpQueryAuth') if k in c), None)
            if k: fb = (k, c[k])
        if not tg and n['type'].endswith('.telegram') and 'telegramApi' in c and str(w.get('name', '')).upper().startswith('SHOP'):
            i = str(p.get('chatId', ''))
            if i.lstrip('-').isdigit(): tg, chat = c['telegramApi'], i
for n, v in (('GitHub', gh and gh[1]), ('Telegram', tg), ('Facebook', fb and fb[1])): print(f'  {n} credential:', 'FOUND' if v else 'NOT FOUND')
def auth(x, own): return ({'authentication': 'predefinedCredentialType', 'nodeCredentialType': own} if x and x[0] == own else {'authentication': 'genericCredentialType', 'genericAuthType': x[0]}) if x else {}
def cred(x): return {'credentials': {x[0]: x[1]}} if x else {}
A, C, FA, FC = auth(gh, 'githubApi'), cred(gh), auth(fb, 'facebookGraphApi'), cred(fb); R = 'https://api.github.com/repos/jkpandora/jkpandora.github.io/'; GR = 'https://graph.facebook.com/v26.0/me'; x = [0]
def N(name, typ, v, par, **k): x[0] += 1; return {'id': f'drama{x[0]}', 'name': name, 'type': 'n8n-nodes-base.' + typ, 'typeVersion': v, 'position': [x[0] * 220, 300], 'parameters': par, **k}
H = lambda a: {'sendHeaders': True, 'headerParameters': {'parameters': [{'name': 'Accept', 'value': a}, {'name': 'User-Agent', 'value': 'n8n-drama'}]}}
S = '''const h = $now.setZone('Asia/Bangkok').hour;
return [{ json: { slot: h < 10 ? '1' : h < 15 ? '2' : '3', date: $now.setZone('Asia/Bangkok').toISODate() } }];'''
P = '''const s = $('เลือกรอบ').first().json;
let rows = $input.first().json.data; try { rows = JSON.parse(rows); } catch (e) { rows = null; }
const r = Array.isArray(rows) && rows.find(v => v.date === s.date && String(v.slot) === s.slot);
const d = $getWorkflowStaticData('global'), key = s.date + '-' + s.slot;
const fb = !!r && r.facebook === 'n8n' && d.last !== key;
if (fb) d.last = key;  // จองก่อนโพสต์ กันโพสต์ซ้ำ
return [{ json: { row: r || null, fb } }];'''
M = '''const s = $('เลือกรอบ').first().json, { row: r, fb } = $('ตรวจผล').first().json;
let f = 'ปิดอยู่'; 
if (r && r.facebook === 'n8n') {
  f = 'ไม่สำเร็จ: เพจไม่ตรงหรือ token ใช้ไม่ได้';
  if (!fb) f = 'ข้าม (เคยสั่งแล้ว)';
  else if ($('โพสต์เพจ').isExecuted) { const v = $('โพสต์เพจ').first().json; f = v.id ? 'สำเร็จ ' + v.id : 'ไม่สำเร็จ'; }
}
const text = r ? `🎬 ละครรอบ ${s.slot}: ${r.title}\\nFacebook: ${f}\\nTikTok: ${r.tiktok || 'ปิดอยู่'}\\nบทจาก: ${r.source}\\nคลิป: ${r.clip || '-'}`
  : `⚠️ ละครรอบ ${s.slot} ไม่มีคลิปวันนี้ ดูที่ github.com/jkpandora/jkpandora.github.io/actions/workflows/drama.yml`;
return [{ json: { text } }];'''
def IF(name, left, right=None): return N(name, 'if', 2, {'conditions': {'options': {'caseSensitive': True, 'leftValue': '', 'typeValidation': 'loose'}, 'combinator': 'and', 'conditions': [{'id': 'c', 'leftValue': left, 'rightValue': right or '', 'operator': {'type': 'string', 'operation': 'equals'} if right else {'type': 'boolean', 'operation': 'true', 'singleValue': True}}]}, 'options': {}})
n = [N('ทุกวัน 07:10 12:10 18:10', 'scheduleTrigger', 1.2, {'rule': {'interval': [{'field': 'cronExpression', 'expression': e} for e in ('10 7 * * *', '10 12 * * *', '10 18 * * *')]}}),
     N('เลือกรอบ', 'code', 2, {'jsCode': S}),
     N('สั่งทำคลิป', 'httpRequest', 4.2, {'method': 'POST', 'url': R + 'actions/workflows/drama.yml/dispatches', **A, **H('application/vnd.github+json'), 'sendBody': True, 'specifyBody': 'json', 'jsonBody': "={{ JSON.stringify({ ref: 'main', inputs: { slot: $json.slot, mode: 'post' } }) }}", 'options': {}}, onError='continueRegularOutput', **C),
     N('รอ 20 นาที', 'wait', 1.1, {'amount': 20, 'unit': 'minutes'}, webhookId='drama-wait-0001'),
     N('อ่านผล', 'httpRequest', 4.2, {'url': R + 'contents/data/drama/log.json?ref=main', **A, **H('application/vnd.github.raw+json'), 'options': {'response': {'response': {'responseFormat': 'text'}}}}, onError='continueRegularOutput', **C),
     N('ตรวจผล', 'code', 2, {'jsCode': P}),
     IF('ต้องโพสต์เพจไหม', '={{ $json.fb }}'),
     N('ตรวจชื่อเพจ', 'httpRequest', 4.2, {'url': GR + '?fields=name', **FA, 'options': {}}, onError='continueRegularOutput', **FC),
     IF('เป็นเพจ Jk-shop', '={{ $json.name }}', 'Jk-shop'),
     N('โพสต์เพจ', 'httpRequest', 4.2, {'method': 'POST', 'url': GR + '/videos', **FA, 'sendBody': True, 'contentType': 'form-urlencoded', 'bodyParameters': {'parameters': [{'name': 'file_url', 'value': "={{ $('ตรวจผล').first().json.row.clip }}"}, {'name': 'description', 'value': "={{ $('ตรวจผล').first().json.row.text }}"}]}, 'options': {'timeout': 180000}}, onError='continueRegularOutput', **FC),
     N('สรุปผล', 'code', 2, {'jsCode': M}),
     N('แจ้งกลุ่ม', 'telegram', 1.2, {'chatId': chat or '', 'text': '={{ $json.text }}', 'additionalFields': {'appendAttribution': False}}, **({'credentials': {'telegramApi': tg}} if tg else {}))]
con = {a['name']: {'main': [[{'node': b['name'], 'type': 'main', 'index': 0}]]} for a, b in zip(n, n[1:])}
for k in ('ต้องโพสต์เพจไหม', 'เป็นเพจ Jk-shop'): con[k]['main'].append([{'node': 'สรุปผล', 'type': 'main', 'index': 0}])
json.dump([{'id': 'Drama1Auto000001', 'name': 'DRAMA-1 ละครคุณธรรม 3 คลิปต่อวัน', 'active': False, 'nodes': n, 'connections': con, 'settings': {'timezone': 'Asia/Bangkok', 'executionOrder': 'v1'}}], open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
