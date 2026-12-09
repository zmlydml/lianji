# -*- coding: utf-8 -*-
"""蛊仙传 · 生成一次热更新（v0.1.x）

用法（在 青茅山/ 目录下）：
    python tools/生成热更新.py "本次改动说明"
    python tools/生成热更新.py --disable          # 紧急停用，全员回退 APK 内置前端
    python tools/生成热更新.py "换机" --server-url ws://新IP:8787 --invite-code 新邀请码
        # 6b：地址 / 邀请码随清单下发（RSA 签名覆盖），换机不用重发 APK

动作：
  1. 读 hotfix/manifest.json 的 version，最后一位 +1（前两位不动）；
  2. 从「唯一前端来源」打包 assets 资源，逐文件算 sha256；
     立绘 lh_*.png 是 APK 内置基线资源，默认【不进热更包】，避免每版重发 25 MB；
     仅存量老 APK（assets 无立绘）过渡时用 --with-art 打一次带图包；
  3. 把 client.html 的版本戳同步成新 patch（base 仍 v0.1，服务端不会误报版本不同步）；
  4. 用 tools/hotfix_keys/private.pem 对规范 JSON 做 SHA256withRSA 签名；
  5. 覆盖 hotfix/manifest.json，写出 hotfix/v0.1.N.zip。

产出后把整个 hotfix/ 同步到服务器 /opt/qms/hotfix/ 即可，不用重启 node、不用发 APK。
"""
import io,os,re,sys,json,base64,hashlib,zipfile,datetime,argparse,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HD=os.path.join(ROOT,'hotfix');KD=os.path.join(ROOT,'tools','hotfix_keys')
ASSETS=os.path.join(ROOT,'android','app','src','main','assets')
PRIV=os.path.join(KD,'private.pem')
MAN=os.path.join(HD,'manifest.json')

from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import serialization,hashes

def rd(p):return io.open(p,encoding='utf-8').read()
def sha(b):return hashlib.sha256(b).hexdigest()
def bump(v):
    m=re.match(r'^v(\d+)\.(\d+)\.(\d+)$',v)
    if not m:raise SystemExit('版本号格式不对：'+v+'（应形如 v0.1.0）')
    return 'v%s.%s.%d'%(m.group(1),m.group(2),int(m.group(3))+1)

ap=argparse.ArgumentParser()
ap.add_argument('note',nargs='*',help='本次改动说明')
ap.add_argument('--disable',action='store_true',help='紧急停用热更')
ap.add_argument('--version',dest='force_version',default='',
                help='显式指定版本重出同版本包（修版本戳漂移时用），不填则末位 +1')
ap.add_argument('--server-url',dest='server_url',default='',
                help='D 档 / 6b：随清单下发服务器 ws:// 地址（换机不用重发 APK）')
ap.add_argument('--invite-code',dest='invite_code',default='',
                help='D 档 / 6b：随清单下发公开邀请码')
ap.add_argument('--with-art',action='store_true',
                help='把 lh_*.png 一并打进热更包（仅存量老 APK 过渡用，默认不带）')
a=ap.parse_args()
note=' '.join(a.note) or '热更新'

man=json.loads(rd(MAN))
cur=json.loads(man['payload'])
new_ver=(a.force_version.strip() or bump(cur['version']))
if not re.match(r'^v0\.1\.\d+$',new_ver):
    raise SystemExit('版本格式不对：'+new_ver)
key=serialization.load_pem_private_key(open(PRIV,'rb').read(),password=None)

if a.disable:
    obj=dict(cur);obj['disabled']=True;obj['note']='【已停用】'+note
    obj['built_at']=datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    payload=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    sig=base64.b64encode(key.sign(payload.encode('utf-8'),padding.PKCS1v15(),hashes.SHA256())).decode('ascii')
    io.open(MAN,'w',encoding='utf-8',newline='\n').write(
        json.dumps({'payload':payload,'sig':sig},ensure_ascii=False,indent=2)+'\n')
    print('[热更] 已停用：',cur['version'],'→ 所有 App 回退 APK 内置前端')
    sys.exit(0)

# 唯一前端来源：安卓 assets（与 server/client.html 由出包.py 保证同源）
FILES=['client.html','engine.js','自创蛊_算法.js','BUILD_ID.json']
blobs={}
for fn in FILES:
    p=os.path.join(ASSETS,fn)
    if not os.path.exists(p):continue
    b=open(p,'rb').read()
    if fn=='client.html':
        t=b.decode('utf-8')
        t=re.sub(r"window\.QM_BUILD_ID='[^']+'","window.QM_BUILD_ID='"+new_ver+"'",t,count=1)
        # 已定义则同步替换（只匹配 ='...' 赋值，不碰 || 引用）；未定义才注入。
        # 旧实现只判断「字符串是否出现」，已有定义时直接跳过 → 从 v0.1.4 升 v0.1.5
        # 会出现 QM_BUILD_ID=v0.1.5 但 QM_HOTFIX_VERSION=v0.1.4 的漂移。
        if re.search(r"window\.QM_HOTFIX_VERSION\s*=\s*'[^']+'", t):
            t=re.sub(r"(window\.QM_HOTFIX_VERSION\s*=\s*')[^']+(')",
                     lambda m: m.group(1)+new_ver+m.group(2), t, count=1)
        else:
            t=t.replace("window.QM_BUILD_ID='"+new_ver+"'",
                        "window.QM_BUILD_ID='"+new_ver+"';window.QM_HOTFIX_VERSION='"+new_ver+"'",1)
        b=t.encode('utf-8')
    if fn=='BUILD_ID.json':
        d=json.loads(b.decode('utf-8'));d['build_id']=new_ver;d['patch']=int(new_ver.rsplit('.',1)[1])
        d['hotfix_version']=new_ver
        b=json.dumps(d,ensure_ascii=False,indent=2).encode('utf-8')
    blobs[fn]=b

# 立绘 lh_*.png 属于 APK 内置基线资源，默认不进热更包。
# shouldInterceptRequest 会先查热更 current/，未命中自动回退 APK assets，
# 因此热更只带 4 个代码/数据文件即可，单版流量从 25 MB 降到 ~0.35 MB。
# 只有「存量老 APK（assets 里没有立绘）」才需要一次性带图过渡：--with-art。
if a.with_art:
    for p in sorted(glob.glob(os.path.join(ASSETS,'lh_*.png'))):
        fn=os.path.basename(p)
        blobs[fn]=open(p,'rb').read()
    print('[热更] --with-art：本次携带 %d 张立绘（存量老 APK 过渡包）'%
          sum(1 for k in blobs if k.startswith('lh_')))

zip_name=new_ver+'.zip';zp=os.path.join(HD,zip_name)
with zipfile.ZipFile(zp,'w',zipfile.ZIP_DEFLATED) as z:
    for fn,b in blobs.items():z.writestr(fn,b)
zb=open(zp,'rb').read()

obj={
  'version':new_ver,
  'base':'v0.1',
  'min_native':int(cur.get('min_native',16)),
  'note':note,
  'zip':zip_name,
  'zip_sha256':sha(zb),
  'zip_size':len(zb),
  'files':[{'path':fn,'sha256':sha(b),'size':len(b)} for fn,b in blobs.items()],
  'disabled':False,
  'built_at':datetime.datetime.now().astimezone().isoformat(timespec='seconds')
}
# D 档 / 6b：可选下发字段。空字符串 = 不写入 payload，保持清单结构最小、老壳完全无感。
if a.server_url:
    su=a.server_url.strip()
    if not re.match(r'^ws://[A-Za-z0-9.\-]+(?::\d+)?$',su) or '..' in su:
        raise SystemExit('server_url 格式不对（只允许 ws://IPv4或域名:端口）：'+su)
    obj['server_url']=su
if a.invite_code:
    ic=a.invite_code.strip()
    if not ic or len(ic)>80 or '<' in ic:
        raise SystemExit('invite_code 不合法')
    obj['invite_code']=ic
payload=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
sig=base64.b64encode(key.sign(payload.encode('utf-8'),padding.PKCS1v15(),hashes.SHA256())).decode('ascii')
io.open(MAN,'w',encoding='utf-8',newline='\n').write(
    json.dumps({'payload':payload,'sig':sig},ensure_ascii=False,indent=2)+'\n')

print('[热更] '+cur['version']+' → '+new_ver+'  '+note)
print('       包：hotfix/'+zip_name+'  '+str(len(zb))+' 字节')
print('       文件：'+', '.join('%s(%d)'%(fn,len(b)) for fn,b in list(blobs.items())[:8])+
      (' … 共 %d 项'%len(blobs) if len(blobs)>8 else ''))
print('       立绘：'+('本次携带' if a.with_art else '不带（走 APK 内置 assets，零热更流量）'))
print('       签名：SHA256withRSA OK')
if a.server_url: print('       下发服务器地址：'+obj['server_url'])
if a.invite_code: print('       下发邀请码：'+obj['invite_code'])
print('       同步到服务器 /opt/qms/hotfix/ 即可生效（不重启 node、不发 APK）')
