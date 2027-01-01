#!/usr/bin/env python3
"""ส่งคลิปรายวันเข้า TikTok ผ่าน Buffer: tiktok_post.py check | post <video_url> <post.json>
post ทำจริงเมื่อมี BUFFER_API_KEY · วันละ 1 คลิป (จองใน data/tiktok/log.json ก่อนส่ง)"""
import json, os, re, subprocess, sys, time, urllib.request

LOG = 'data/tiktok/log.json'
NAME = 'jkpandora'

def call(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {
        'Authorization': 'Bearer ' + os.environ['BUFFER_API_KEY'],
        'Content-Type': 'application/json', 'Prefer': 'wait=60', 'User-Agent': 'jkshop'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

def gql(query, **v):
    r = call('https://api.buffer.com', {'query': query, 'variables': v})
    if r.get('errors'):
        sys.exit('Buffer: ' + '; '.join(e.get('message', '') for e in r['errors']))
    return r['data']

def channel():
    for o in gql('query{account{organizations{id}}}')['account']['organizations']:
        q = 'query($i:ChannelsInput!){channels(input:$i){id name service isDisconnected}}'
        for c in gql(q, i={'organizationId': o['id']})['channels']:
            if c['service'] == 'tiktok' and c['name'].lstrip('@').lower() == NAME and not c['isDisconnected']:
                return o['id'], c['id']
    sys.exit('ไม่พบช่อง TikTok @%s ที่ต่ออยู่ใน Buffer' % NAME)

def upload(url, org):
    a = call('https://uploads.buffer.com/uploads/url',
             {'url': url, 'metadata': {'filename': 'clip.mp4', 'organizationId': org}})
    q = 'query($i:AssetsInput!){assets(input:$i){... on Asset{id status}}}'
    for _ in range(12):
        if a.get('status') == 'ready':
            return a['id']
        if a.get('status') == 'failed':
            break
        time.sleep(15)
        found = gql(q, i={'organizationId': org, 'ids': [a['id']]})['assets']
        a = found[0] if found else a
    sys.exit('อัปโหลดคลิปเข้า Buffer ไม่สำเร็จ: %s' % a.get('status'))

def publish(org, ch, asset, text):
    m = '''mutation($i:CreatePostInput!){createPost(input:$i){
      ... on PostActionSuccess{post{id}} ... on MutationError{message}}}'''
    r = gql(m, i={'text': text, 'channelId': ch, 'schedulingType': 'automatic', 'mode': 'shareNow',
                  'assets': [{'video': {'id': asset}}]})['createPost']
    if 'post' not in r:
        sys.exit('Buffer ไม่รับโพสต์: ' + r.get('message', '?'))
    return r['post']['id']

def save(log, msg):
    json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
    subprocess.run(['git', 'add', LOG], check=True)
    subprocess.run(['git', 'commit', '-qm', msg], check=True)
    subprocess.run(['git', 'pull', '-q', '--rebase', 'origin', 'main'], check=True)
    subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main'], check=True)

def main():
    mode = sys.argv[1]
    if not os.environ.get('BUFFER_API_KEY'):
        print('TikTok: ยังไม่ตั้ง BUFFER_API_KEY ข้าม')
        return
    org, ch = channel()
    if mode == 'check':
        print('TikTok: ต่อ Buffer พร้อม @' + NAME)
        return
    url, info = sys.argv[2], json.load(open(sys.argv[3], encoding='utf-8'))
    text = info['caption']
    if re.search('shopee|ช้อปปี้', re.sub(r'https?://\S+', '', text), re.I):
        sys.exit('แคปชันมีชื่อ Shopee ไม่โพสต์')
    log = json.load(open(LOG))
    if any(x['date'] == info['date'] for x in log):
        print('TikTok: วันนี้ส่งแล้ว ข้าม')
        return
    asset = upload(url, org)
    log.append({'date': info['date'], 'cat': info['cat'], 'status': 'sending'})
    save(log, 'tiktok: จอง ' + info['date'])
    pid = publish(org, ch, asset, text)
    log[-1].update(status='sent', id=pid)
    save(log, 'tiktok: ส่งแล้ว ' + info['date'])
    print('TikTok: ส่งเข้า Buffer แล้ว')

if __name__ == '__main__':
    main()
