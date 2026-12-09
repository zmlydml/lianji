# -*- coding: utf-8 -*-
"""收尾：在已组装好的 lianji/ 上做 CI 模拟、git 提交、打交付包。
（组装仓库_v0.2.0.py 的第 5~7 节独立版，避免重跑耗时的文件复制。）"""
import os,subprocess,zipfile,hashlib,re,json,sys

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'lianji')
assert os.path.isdir(OUT),'lianji/ 不存在'

print('=== 1. 仓库副本 CI 版本契约模拟 ===')
r2=subprocess.run(['python3','-c','''
import json,re,os,hashlib
D="runtime/android"
bid=json.load(open(D+"/app/src/main/assets/BUILD_ID.json",encoding="utf-8"))["build_id"]
h=open(D+"/app/src/main/assets/client.html",encoding="utf-8").read()
g=open(D+"/gradle.properties",encoding="utf-8").read()
ig=json.load(open(D+"/app/src/main/assets/INTEGRITY.json",encoding="utf-8"))
assert bid=="v0.2.0"
assert re.search(r"window\\.QM_BUILD_ID=\'([^\']+)\'",h).group(1)==bid
assert re.search(r"window\\.QM_HOTFIX_VERSION=\'([^\']+)\'",h).group(1)==bid
assert "QM_APP_VERSION=v0.2.0" in g and "QM_APP_VERSION_CODE=19" in g
assert all(hashlib.sha256(open(D+"/app/src/main/assets/"+f["path"],"rb").read()).hexdigest()==f["sha256"] for f in ig["files"])
assert len(set(re.findall(r"ws://[A-Za-z0-9._:/-]+",h)))==1
print("CI 版本契约 OK:",bid,"/ INTEGRITY",len(ig["files"]),"项 / 唯一 ws 地址")
'''],cwd=OUT,capture_output=True,text=True)
print('  ',(r2.stdout.strip() or r2.stderr.strip()[:300]))
assert r2.returncode==0,'CI 模拟失败'

print('\n=== 2. 契约校验（仓库副本）===')
rc=subprocess.run(['python3','契约/check_contract.py'],cwd=OUT,capture_output=True,text=True)
print(' ',[l.strip() for l in rc.stdout.splitlines() if 'HARD' in l or '判定' in l][-2:])
assert '✅' in rc.stdout and 'FAIL' not in rc.stdout

print('\n=== 3. git init / commit / remote ===')
def git(*args):
    r=subprocess.run(['git','-c','safe.directory='+OUT]+list(args),cwd=OUT,capture_output=True,text=True)
    if r.returncode:print('  git',args,'→',r.stderr.strip()[:400])
    return r
if os.path.isdir(os.path.join(OUT,'.git')):
    print('  .git 已存在，跳过 init')
else:
    git('init','-b','main')
git('config','user.name','Yuanbao Release')
git('config','user.email','release@local')
git('add','-A')
r=git('commit','-m','v0.2.0: 整合全部 UI 更新到 APK assets，版本号 0.2.0')
assert r.returncode==0 or 'nothing to commit' in r.stdout,'commit 失败'
git('remote','remove','origin')
git('remote','add','origin','https://github.com/zmlydml/lianji')
print('  ',git('log','-1','--oneline').stdout.strip())
print('  ',git('remote','-v').stdout.strip().replace('\n',' | '))
tracked=git('ls-files').stdout.splitlines()
print('  已跟踪',len(tracked),'文件')
assert not any('private.pem' in x or 'server/data/' in x for x in tracked)
for f in ['.github/workflows/build-apk.yml','部署说明.md','README.md','开箱默认皮肤.py',
          'runtime/android/app/src/main/assets/client.html','runtime/android/app/src/main/assets/qm_tiles_pixel.png']:
    assert f in tracked,('缺文件',f)
print('  私钥/玩家DB 未入库 ✓  关键文件全部已跟踪 ✓')
print('  工作区:',git('status','--porcelain').stdout.strip()[:100] or '干净')

print('\n=== 4. 打包 ===')
Z=os.path.join(ROOT,'lianji_v0.2.0_可推送仓库.zip')
if os.path.exists(Z):os.remove(Z)
n=0
with zipfile.ZipFile(Z,'w') as z:
    for dp,dn,fn in os.walk(OUT):
        for f in fn:
            p=os.path.join(dp,f);arc=os.path.join('lianji',os.path.relpath(p,OUT))
            ext=os.path.splitext(f)[1].lower()
            ct=zipfile.ZIP_STORED if ext in ('.png','.zip','.jar','.jpg','.jpeg','.gif') else zipfile.ZIP_DEFLATED
            z.write(p,arc,compress_type=ct);n+=1
print('  交付包 %.2f MB / %d 文件'%(os.path.getsize(Z)/1048576,n))
print('  ',Z)
print('\n✓ 收尾完成')
