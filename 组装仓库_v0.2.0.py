# -*- coding: utf-8 -*-
"""组装可直接 push 的 GitHub 仓库 lianji/（v0.2.0）
================================================================================
仓库地址 https://github.com/zmlydml/lianji（当前为空仓库）
产出：lianji/ 目录（已 git init / commit / remote）+ lianji_v0.2.0_可推送仓库.zip

只收「能构建 + 能校验 + 能复现」的文件；私钥、玩家 DB、运行态日志、
历史大预览包一律不进仓库。
"""
import os,shutil,subprocess,json,re,hashlib,zipfile

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'lianji')
if os.path.exists(OUT):shutil.rmtree(OUT)
os.makedirs(OUT)

# ── 1. 顶层文件清单 ──────────────────────────────────────────────────────
TOP_PY=[f for f in sorted(os.listdir(ROOT)) if f.endswith('.py') and os.path.isfile(os.path.join(ROOT,f))]
TOP_TXT=[f for f in sorted(os.listdir(ROOT)) if f.endswith('.txt') and os.path.isfile(os.path.join(ROOT,f))]
TOP_MISC=['地块风格类型.json','地块名全表.csv','地块名全表.txt','地块名_原始数据.json',
          'UI定稿契约与像素规范评估_资料包.zip','baseline.client.html',
          '_tile_art_preview.css','部署说明.md','地块风格类型_已记录.txt']
for f in TOP_PY+TOP_TXT+TOP_MISC:
    p=os.path.join(ROOT,f)
    if os.path.isfile(p):shutil.copyfile(p,os.path.join(OUT,f))
print('顶层文件',len(TOP_PY+TOP_TXT+TOP_MISC),'个')

# ── 2. 目录（带排除） ────────────────────────────────────────────────────
def rsync_tree(src,dst,ignore=None):
    """只复制文件内容，不复制目录 stat（沙盒禁止 chmod/utime）。"""
    os.makedirs(dst,exist_ok=True)
    for dp,dn,fn in os.walk(src):
        if ignore:
            bad=set(ignore(dp,dn));dn[:]=[d for d in dn if d not in bad]
        rel=os.path.relpath(dp,src)
        out=dst if rel=='.' else os.path.join(dst,rel)
        os.makedirs(out,exist_ok=True)
        for f in fn:
            if ignore and f in set(ignore(dp,[f])):continue
            sp=os.path.join(dp,f)
            if os.path.isfile(sp):shutil.copyfile(sp,os.path.join(out,f))
def ign(dp,names):
    bad=set()
    for n in names:
        if n in ('__pycache__','.git','.gradle','build','node_modules',
                 '服务.log','服务.pid'):bad.add(n)
        if n.endswith('.pyc'):bad.add(n)
        if n=='private.pem':bad.add(n)                # RSA 热更私钥，绝不入库
        if n=='data' and dp.endswith('server'):bad.add(n)   # 玩家 DB / snapshot
        if n.endswith('.zip') and dp.endswith('存档'):bad.add(n)
    return bad
for d in ['styles','runtime','契约','参考资料','theme','_弃用_风格']:
    src=os.path.join(ROOT,d);dst=os.path.join(OUT,d)
    if os.path.isdir(src) and not os.path.exists(dst):
        rsync_tree(src,dst,ign)
# runtime/大城贴图 已被 runtime 整树带上，避免重复
print('目录复制完成: styles / runtime / 契约 / 参考资料')

# 存档：只带三个「关键文件」目录（契约剥离回归要用），大 zip 不带
for d in ['第8步调整前_关键文件','大城贴图前_关键文件','发版整合前_关键文件']:
    src=os.path.join(ROOT,'存档',d)
    if os.path.isdir(src):
        rsync_tree(src,os.path.join(OUT,'存档',d))
print('存档关键文件目录',os.listdir(os.path.join(OUT,'存档')))

# 预览：只带发版验收 + 两批的自绘预览（真机大图已在发版验收里有）
os.makedirs(os.path.join(OUT,'预览','发版验收'),exist_ok=True)
for f in os.listdir(os.path.join(ROOT,'预览','发版验收')):
    shutil.copyfile(os.path.join(ROOT,'预览','发版验收',f),
                    os.path.join(OUT,'预览','发版验收',f))
for sub,keep in [('大城贴图',['1_石路与城墙青灰石砖.png','2_十组基础格贴图.png',
                              '3_三乘三整体剪影拼合.png','4_商家城32全城贴图.png',
                              '5_铁家城15全城贴图.png','说明.txt','改动报告.json','真机量测.json']),
                 ('第8步_地图调整',['1_位置调整对照.png','2_十二大寨石墙总览.png',
                                  '3_石墙贴图六变体放大.png','说明.txt','改动报告.json','真机量测.json'])]:
    os.makedirs(os.path.join(OUT,'预览',sub),exist_ok=True)
    for f in keep:
        p=os.path.join(ROOT,'预览',sub,f)
        if os.path.isfile(p):shutil.copyfile(p,os.path.join(OUT,'预览',sub,f))
print('预览目录已精简')

# ── 3. 根 CI（GitHub 只认仓库根这份） ────────────────────────────────────
os.makedirs(os.path.join(OUT,'.github','workflows'),exist_ok=True)
shutil.copyfile(os.path.join(ROOT,'runtime','android','.github','workflows','build-apk.yml'),
                os.path.join(OUT,'.github','workflows','build-apk.yml'))

# ── 4. .gitignore / README ───────────────────────────────────────────────
open(os.path.join(OUT,'.gitignore'),'w',encoding='utf-8').write('''# 青茅山 v0.2.0 · 仓库根排除项
.gradle/
build/
app/build/
local.properties
local.properties.*
!local.properties.example
*.keystore
*.pyc
__pycache__/
runtime/tools/hotfix_keys/private.pem
runtime/server/data/
服务.log
服务.pid
存档/*.zip
''')
open(os.path.join(OUT,'README.md'),'w',encoding='utf-8').write('''# 蛊仙传 · 联机版 v0.2.0

游戏客户端 / 服务端 / 安卓工程 / UI 贴图契约的一体化仓库。

- **部署入口**：[部署说明.md](部署说明.md)（推仓库、出 APK、装包、服务端、版本号、回滚全在里面）
- **APK 资源**：`runtime/android/app/src/main/assets/` —— 本版起第 1~9 批全部 UI 更新都封在这里，装上不依赖热更
- **CI**：`.github/workflows/build-apk.yml` —— push 到 `main` 自动构建 debug APK（配签名 Secrets 还会出 release）
- **契约自检**：`python 契约/check_contract.py`（281 项 HARD 断言）
- **可选开箱默认皮肤**：`python 开箱默认皮肤.py`（默认仍是原版，见部署说明第 7 节）

版本号 **v0.2.0** / versionCode **19**。大寨内部 24 名贴图本版先不动。
''')
print('根 CI / .gitignore / README 已写')

# ── 5. 自检（仓库副本自洽） ──────────────────────────────────────────────
print('\n=== 仓库自检 ===')
wf=open(os.path.join(OUT,'.github','workflows','build-apk.yml'),encoding='utf-8').read()
assert 'runtime/android; do' in wf and "QM_APP_VERSION_CODE=19" in wf
print('  根 CI 定位候选 / versionCode 19 ✓')
A=[os.path.join(OUT,x) for x in ['styles/base/client.html','runtime/server/client.html',
   'runtime/android/app/src/main/assets/client.html']]
md=[hashlib.md5(open(p,'rb').read()).hexdigest()[:12] for p in A]
assert len(set(md))==1,md
print('  三处客户端同源',md[0],'✓')
pv=open(A[2],encoding='utf-8').read()
assert "window.QM_BUILD_ID='v0.2.0'" in pv
assert os.path.isfile(os.path.join(OUT,'runtime/android/app/src/main/assets/qm_tiles_pixel.png'))
print('  版本戳 v0.2.0 / 雪碧图入 assets ✓')
# 私钥绝不在仓库
hits=[]
for dp,dn,fn in os.walk(OUT):
    for f in fn:
        if f=='private.pem':hits.append(os.path.join(dp,f))
print('  private.pem 出现次数',len(hits));assert not hits
# 契约在仓库副本里跑
r=subprocess.run(['python3','契约/check_contract.py'],cwd=OUT,capture_output=True,text=True)
line=[l for l in r.stdout.splitlines() if '判定' in l or 'FAIL' in l]
print('  仓库副本契约:',line[:3]);assert '✅' in r.stdout and 'FAIL' not in r.stdout
# CI 版本契约在仓库副本里模拟
r2=subprocess.run(['python3','-c','''
import json,re,os,hashlib
D="runtime/android"
bid=json.load(open(D+"/app/src/main/assets/BUILD_ID.json",encoding="utf-8"))["build_id"]
h=open(D+"/app/src/main/assets/client.html",encoding="utf-8").read()
g=open(D+"/gradle.properties",encoding="utf-8").read()
ig=json.load(open(D+"/app/src/main/assets/INTEGRITY.json",encoding="utf-8"))
assert bid=="v0.2.0"
assert re.search(r"window\\.QM_BUILD_ID=\'([^\']+)\'",h).group(1)==bid
assert "QM_APP_VERSION=v0.2.0" in g and "QM_APP_VERSION_CODE=19" in g
assert all(hashlib.sha256(open(D+"/app/src/main/assets/"+f["path"],"rb").read()).hexdigest()==f["sha256"] for f in ig["files"])
print("CI 版本契约 OK",bid,len(ig["files"]),"项")
'''],cwd=OUT,capture_output=True,text=True)
print('  CI 版本契约:',r2.stdout.strip() or r2.stderr.strip()[:200]);assert r2.returncode==0

# ── 6. git init / commit / remote ────────────────────────────────────────
def git(*args):
    r=subprocess.run(['git','-c','safe.directory='+OUT]+list(args),cwd=OUT,capture_output=True,text=True)
    if r.returncode:print('  git',args,'→',r.stderr.strip()[:300])
    return r
git('init','-b','main')
git('config','user.name','Yuanbao Release')
git('config','user.email','release@local')
git('add','-A')
r=git('commit','-m','v0.2.0: 整合全部 UI 更新到 APK assets，版本号 0.2.0')
assert r.returncode==0
git('remote','add','origin','https://github.com/zmlydml/lianji')
print('\n  git:',git('log','-1','--oneline').stdout.strip())
print('  remote:',git('remote','-v').stdout.strip().replace('\n',' | '))
tracked=git('ls-files').stdout.splitlines()
print('  已跟踪文件',len(tracked),'项')
assert not any('private.pem' in x or 'server/data/' in x for x in tracked)
assert '.github/workflows/build-apk.yml' in tracked
assert '部署说明.md' in tracked and '开箱默认皮肤.py' in tracked
print('  私钥/玩家DB 未入库 ✓  根 CI / 部署说明 / 开箱脚本 已跟踪 ✓')
st=git('status','--porcelain').stdout.strip()
print('  工作区状态:',st[:120] if st else '干净')

# ── 7. 打包（可推送仓库 zip） ────────────────────────────────────────────
Z=os.path.join(ROOT,'lianji_v0.2.0_可推送仓库.zip')
if os.path.exists(Z):os.remove(Z)
n=0
with zipfile.ZipFile(Z,'w') as z:
    for dp,dn,fn in os.walk(OUT):
        if '.git' in dp.split(os.sep):
            # .git 也要带上（用户解压后直接 push）
            pass
        for f in fn:
            p=os.path.join(dp,f);arc=os.path.join('lianji',os.path.relpath(p,OUT))
            # 已压缩的 PNG / zip / jar 直接存，不再二次 deflate
            ext=os.path.splitext(f)[1].lower()
            ct=zipfile.ZIP_STORED if ext in ('.png','.zip','.jar','.jpg','.jpeg','.gif') else zipfile.ZIP_DEFLATED
            z.write(p,arc,compress_type=ct);n+=1
print('\n交付包 %.2f MB / %d 文件'%(os.path.getsize(Z)/1048576,n))
print('  ',Z)
PY