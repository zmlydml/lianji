# -*- coding: utf-8 -*-
"""可选 · v0.2.0 开箱默认皮肤配置（2026-12-09）
================================================================================
契约早期拍板「默认 = 基线原版、切换入口最后做」，所以主交付**默认仍是原版**：
装上 APK 后新贴图不会自动出现，需要调用 QM_TILE_ART.apply('dark'|'pixel_a')。

如果你要「推上去 → 装 APK → 开箱即见新贴图」，推之前跑一次本脚本：

    python 开箱默认皮肤.py                 # 默认 A 档像素（手机最锐利，推荐）
    python 开箱默认皮肤.py --style dark    # 默认暗黑厚涂
    python 开箱默认皮肤.py --off          # 恢复契约默认原版

    git add -A && git commit -m "v0.2.0: 开箱默认 A 档像素"
    git push -u origin main

脚本做 5 件事，全部幂等、可回退：
  1) 三处 client.html + 两份皮肤运行时（qm_skins.js / qm_skins_block.html）
     的启动分支统一替换，保持逐字同源；
  2) 同步 assets/INTEGRITY.json 里 client.html 的 sha256（不改会启动校验失败）；
  3) 同步契约校验器里「默认原版」那条断言的口径；
  4) 在校验器的 base 剥离回归里加一步「替回」，
     保证历史快照比对仍证明「除版本戳 + 开箱默认行外零改动」；
  5) 契约正文追加一行配置记录（判重，不重复追加）。

⚠ 不改地图数据、不改贴图逻辑、不改大寨内部、不改版本号。
"""
import os,json,re,hashlib,argparse

ROOT=os.path.dirname(os.path.abspath(__file__))
def P(*a):return os.path.join(ROOT,*a)
def rd(p):return open(p,encoding='utf-8').read()
def wr(p,s):open(p,'w',encoding='utf-8').write(s)
def sha(p):return hashlib.sha256(open(p,'rb').read()).hexdigest()

ap=argparse.ArgumentParser()
ap.add_argument('--style',choices=['pixel_a','dark'],default='pixel_a')
ap.add_argument('--off',action='store_true',help='恢复契约默认原版')
a=ap.parse_args()
OLD="if(s&&SKINS[s])apply(s);else off();"
NEW=OLD if a.off else "if(s&&SKINS[s])apply(s);else apply('%s');"%a.style
LABEL='契约默认原版' if a.off else '开箱默认 %s'%a.style

TARGETS=['styles/base/client.html','runtime/server/client.html',
 'runtime/android/app/src/main/assets/client.html',
 'styles/skins/qm_skins.js','styles/skins/qm_skins_block.html']
print('目标口径:',LABEL,'→',NEW)
for rel in TARGETS:
    p=P(rel);s=rd(p)
    cur=re.search(r"if\(s&&SKINS\[s\]\)apply\(s\);else (?:off\(\)|apply\('[^']+'\));",s)
    assert cur,('找不到启动分支',rel)
    s=s.replace(cur.group(0),NEW,1);wr(p,s)
    print('  %-62s ✓'%rel)

# 三处客户端仍逐字同源
assert rd(P(TARGETS[0]))==rd(P(TARGETS[1]))==rd(P(TARGETS[2]))

# INTEGRITY：client.html 哈希
IG=P('runtime/android/app/src/main/assets/INTEGRITY.json')
ig=json.loads(rd(IG))
for f in ig['files']:
    if f['path']=='client.html':
        f['sha256']=sha(P('runtime/android/app/src/main/assets/client.html'))
        print('  INTEGRITY client.html sha256 →',f['sha256'][:16])
wr(IG,json.dumps(ig,ensure_ascii=False,indent=2))

# 校验器：默认口径断言
CK=P('契约/check_contract.py');ck=rd(CK)
pat=re.compile(r"hard\('(?:默认原版：启动不自动 apply|开箱默认皮肤（v0\.2\.0 可选配置）)',\s*\n\s*\"if\(s&&SKINS\[s\]\)apply\(s\);else (?:off\(\)|apply\('[^']+'\));\" in rt\)")
new_assert=("hard('默认原版：启动不自动 apply',\n"
            '     "if(s&&SKINS[s])apply(s);else off();" in rt)') if a.off else (
            "hard('开箱默认皮肤（v0.2.0 可选配置）',\n"
            '     "%s" in rt)'%NEW)
assert pat.search(ck),'校验器默认断言锚点缺失'
ck=pat.sub(lambda m:new_assert,ck,count=1)

# 校验器：base 剥离回归前把开箱默认行替回（幂等插/删）
INS=("_B9=re.sub(r\"if\\(s&&SKINS\\[s\\]\\)apply\\(s\\);else apply\\('[^']+'\\);\",\n"
     "          \"if(s&&SKINS[s])apply(s);else off();\",_B9,count=1)  # 开箱默认配置替回")
if a.off:
    ck=ck.replace('\n'+INS,'',1)
else:
    if INS not in ck:
        anchor="_B9=_B9.replace(\"window.QM_BUILD_ID='v0.2.0';window.QM_HOTFIX_VERSION='v0.2.0';\",\n                \"window.QM_BUILD_ID='v0.1.5';window.QM_HOTFIX_VERSION='v0.1.5';\",1)"
        assert anchor in ck,'剥离回归锚点缺失'
        ck=ck.replace(anchor,anchor+'\n'+INS,1)
wr(CK,ck)
print('  契约/check_contract.py 口径已同步')

# 契约正文：配置记录（判重；--off 时删干净）
CT=P('契约/UI定稿契约_v1.txt');ct=rd(CT)
MARK='<!-- 开箱默认皮肤配置记录 -->'
ct=re.sub(r'\n'+re.escape(MARK)+r'[^\n]*\n','\n',ct)
if not a.off:
    line='%s v0.2.0 开箱默认皮肤 = %s（由 开箱默认皮肤.py 配置；主交付默认仍是原版）\n'%(
        MARK,LABEL)
    ct=ct.replace('变更记录：',line+'\n变更记录：',1)
wr(CT,ct)
print('  契约正文已记录')

print('\n✓ 配置完成：',LABEL)
print('  接下来：git add -A && git commit -m "v0.2.0: %s" && git push -u origin main'%LABEL)
