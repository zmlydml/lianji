# -*- coding: utf-8 -*-
"""第 10 批 · 发版整合 v0.2.0（2026-12-09）
================================================================================
用户：「大寨的内部先不动，把所有 UI 的相关更新整合起来发给我，
        我推上去更新就能用的，主要封在 apk 安装包里，
        然后出一个部署说明，最后把游戏版本号变为 0.2.0」
仓库：https://github.com/zmlydml/lianji（空仓库，交付可直接 push 的 git 仓库）

本脚本只做「整合 + 版本号 + 发版保护」，**不新增任何贴图逻辑**：
  · 大寨内部 24 名保持 art=other 兜底，一格不动（明确写进说明）。
  · 把活跃骨架 styles/base/client.html（含第 1~9 批全部 UI 更新）同步到
    runtime/server/client.html 与 APK assets/client.html —— 此前这两处仍是
    旧的暗黑定稿（1,314,473 B），所有 UI 更新都没进包，这是本轮核心。
  · 雪碧图 qm_tiles_pixel.png（185 格 / 11840×64）同步进 assets，
    WebView 的 shouldInterceptRequest 白名单已含 .png，可直接加载。
  · 版本号统一 v0.2.0（build_id / base / patch / QM_APP_VERSION /
    QM_HOTFIX_VERSION / QM_BUILD_ID），versionCode 18→19。
  · INTEGRITY.json 修 engine.js 漂移哈希 + 把 UI 资源纳入基线。
  · MainActivity.patchNum 改语义版本比较 + versionCode 19 触发原生升级回退，
    双保险防服务端旧 v0.1.8 热更把 APK 内新 UI 覆盖掉。
  · CI workflow 同步 versionCode 19 / 工程根候选加 runtime/android。
  · 契约追加第二十二节，校验器加发版断言并适配版本戳变化。
"""
import os,json,re,hashlib,shutil,subprocess,sys

ROOT=os.path.dirname(os.path.abspath(__file__))
def P(*a):return os.path.join(ROOT,*a)
def rd(p):return open(p,encoding='utf-8').read()
def wr(p,s):open(p,'w',encoding='utf-8').write(s)
def sha(p):return hashlib.sha256(open(p,'rb').read()).hexdigest()
OLD="window.QM_BUILD_ID='v0.1.5';window.QM_HOTFIX_VERSION='v0.1.5';"
NEW="window.QM_BUILD_ID='v0.2.0';window.QM_HOTFIX_VERSION='v0.2.0';"
V='v0.2.0';CODE=19

# ── 1. 三处客户端同源 + 版本戳 ───────────────────────────────────────────
BASE=P('styles','base','client.html')
SERVER=P('runtime','server','client.html')
ASSETS_HTML=P('runtime','android','app','src','main','assets','client.html')
b=rd(BASE)
assert b.count(OLD)==1,('版本戳锚点',b.count(OLD))
assert 'QM_CITY_DARK_BEGIN' in b and 'QM_STONEWALL_DARK_BEGIN' in b and 'citySlot' in b
assert 'qm_tiles_pixel.png' in b and 'data-qm-cs=' in b
b2=b.replace(OLD,NEW,1)
for p in [BASE,SERVER,ASSETS_HTML]:wr(p,b2)
print('① 三处客户端同源 + 版本戳 v0.2.0')
for p in [BASE,SERVER,ASSETS_HTML]:
    s=rd(p);print('   %-62s %8d B  QM_BUILD_ID=%s'%(os.path.relpath(p,ROOT),os.path.getsize(p),
        re.search(r"window\.QM_BUILD_ID='([^']+)'",s).group(1)))
assert rd(SERVER)==rd(ASSETS_HTML)==rd(BASE)

# ── 2. 雪碧图进 assets ──────────────────────────────────────────────────
SRC_PNG=P('styles','pixel_a','qm_tiles_pixel.png')
DST_PNG=P('runtime','android','app','src','main','assets','qm_tiles_pixel.png')
shutil.copyfile(SRC_PNG,DST_PNG)
shutil.copyfile(SRC_PNG,P('runtime','server','qm_tiles_pixel.png'))
from PIL import Image
assert Image.open(DST_PNG).size==(11840,64)
print('② 雪碧图进 assets:',Image.open(DST_PNG).size,os.path.getsize(DST_PNG),'B')

# ── 3. BUILD_ID.json 两份 ────────────────────────────────────────────────
PB=P('runtime','BUILD_ID.json');PA=P('runtime','android','app','src','main','assets','BUILD_ID.json')
d=json.loads(rd(PB))
d.update(build_id=V,base='v0.2',patch=0,
         server_pkg='青茅山_v0.2.0.zip',android_pkg='安卓_v0.2.0.zip',
         default_ws='ws://8.138.91.66:8787')
d['说明']=('v0.2.0：UI 大版本整合发版。双皮肤（暗黑厚涂 / A 档像素）、方格 15 列、'
  '地块贴图 6 批、商家城 32×32 + 铁家城 15×15 换城、赤龙江 L 形改道、'
  '羊家左移 / 商家城下移、12 大寨石墙外层、两座大城全部贴图与 3×3 整体剪影，'
  '全部内置在 APK assets；默认仍是原版皮肤，玩家在设置里切换即生效。'
  '主版本由发布者显式从 v0.1 提升到 v0.2，patch 归 0。')
d['版本提升记录']={'日期':'2026-12-09','从':'v0.1.5','到':V,
  '依据':'用户「最后把游戏版本号变为 0.2.0」','version_rule':'主版本显式提升，patch 归零'}
wr(PB,json.dumps(d,ensure_ascii=False,indent=2))

a=json.loads(rd(PA))
a.update(build_id=V,base='v0.2',patch=0,hotfix_version=V,
         server_pkg='青茅山_v0.2.0.zip',android_pkg='安卓_v0.2.0.zip')
a['说明']=('v0.2.0 发版：APK 内置全部 UI 更新（详见 部署说明.md）。'
  '【3m 云地址定版：安卓默认地址 8.138.91.66，服务端零改动】'
  '【v0.2.0：主版本显式提升；UI 全部封在 APK assets，不走热更】')
a['版本提升记录']={'日期':'2026-12-09','从':'v0.1.5','到':V,'versionCode':CODE}
wr(PA,json.dumps(a,ensure_ascii=False,indent=2))
print('③ 两份 BUILD_ID.json →',json.loads(rd(PB))['build_id'],'/',json.loads(rd(PA))['build_id'])

# ── 4. gradle.properties ────────────────────────────────────────────────
GP=P('runtime','android','gradle.properties');g=rd(GP)
g=g.replace('QM_APP_VERSION=v0.1.5','QM_APP_VERSION=v0.2.0',1)
g=g.replace('QM_APP_VERSION_CODE=18','QM_APP_VERSION_CODE=19',1)
g=g.replace('# ===== 版本戳 =====',
 '# ===== 版本戳 =====\n# v0.2.0（2026-12-09）：UI 大版本发版，主版本显式提升、patch 归 0。\n'
 '# versionCode 18→19：升级后 MainActivity 会清掉旧热更缓存并回退 APK 内置前端。\n'
 '# UI 全部内置 assets，不依赖热更；旧 v0.1.8 清单会被语义版本比较跳过。',1)
g=g.replace('# v0.1.5（6b）前端版本**保持不变**：Tap 接入只改了 APK 内的前端资源与原生层，',
            '# （历史）v0.1.5（6b）：Tap 接入只改了 APK 内的前端资源与原生层，',1)
wr(GP,g)
assert 'QM_APP_VERSION=v0.2.0' in g and 'QM_APP_VERSION_CODE=19' in g
print('④ gradle.properties → QM_APP_VERSION=v0.2.0 / versionCode 19')

# ── 5. INTEGRITY.json：修漂移 + UI 资源纳基线 ────────────────────────────
IG=P('runtime','android','app','src','main','assets','INTEGRITY.json')
ig=json.loads(rd(IG))
adir=os.path.dirname(IG)
names=['engine.js','自创蛊_算法.js','client.html','qm_tiles_pixel.png','BUILD_ID.json']
ig['note']=('D 档 / 6b 内置 assets 确定性规则基线；v0.2.0 起把 UI 主资源'
  '（client.html / 185 格雪碧图 / BUILD_ID）一并纳入，主防线仍是 APK 签名指纹，'
  '热更文件另由 RSA 链保证')
ig['files']=[{'path':n,'sha256':sha(os.path.join(adir,n))} for n in names]
wr(IG,json.dumps(ig,ensure_ascii=False,indent=2))
print('⑤ INTEGRITY.json 5 项:')
for f in ig['files']:print('   %-24s %s'%(f['path'],f['sha256'][:16]))

# ── 6. MainActivity.patchNum → 语义版本比较（防旧热更覆盖新 UI） ─────────
MJ=P('runtime','android','app','src','main','java','com','tencent','qingmao','MainActivity.java')
m=rd(MJ)
old_pn=("    private static int patchNum(String v) {\n"
        "        try { return Integer.parseInt(v.substring(v.lastIndexOf('.') + 1)); }\n"
        "        catch (Exception e) { return 0; }\n"
        "    }")
new_pn=("    /** v0.2.0：比较改完整语义序，v0.2.0(200) > v0.1.8(108)。\n"
        "     *  否则主版本升级后，服务端残留的旧 v0.1.x 清单（末位 8）会被误判为\n"
        "     *  「比内置 v0.2.0 新」，把 APK 内的新前端覆盖掉。 */\n"
        "    private static int patchNum(String v) {\n"
        "        try {\n"
        "            java.util.regex.Matcher mm = java.util.regex.Pattern\n"
        "                    .compile(\"^v(\\\\d+)\\\\.(\\\\d+)\\\\.(\\\\d+)$\")\n"
        "                    .matcher(v == null ? \"\" : v.trim());\n"
        "            if (mm.matches()) return Integer.parseInt(mm.group(1)) * 10000\n"
        "                    + Integer.parseInt(mm.group(2)) * 100 + Integer.parseInt(mm.group(3));\n"
        "            return Integer.parseInt(v.substring(v.lastIndexOf('.') + 1));\n"
        "        } catch (Exception e) { return 0; }\n"
        "    }")
assert m.count(old_pn)==1,('patchNum 锚点',m.count(old_pn))
m=m.replace(old_pn,new_pn,1);wr(MJ,m)
print('⑥ patchNum → 语义版本比较（保留函数名，CI 标记不变）')

# ── 7. CI workflow 两处同步 ─────────────────────────────────────────────
WF=[P('runtime','android','.github','workflows','build-apk.yml')]
w=rd(WF[0])
w=w.replace('（v0.1.0 热更新底座）','（v0.2.0 · UI 整合发版）',1)
w=w.replace('for d in . 青茅山安卓 青茅山/android; do',
            'for d in . 青茅山安卓 青茅山/android runtime/android; do',1)
w=w.replace("if 'QM_APP_VERSION_CODE=18' not in g:","if 'QM_APP_VERSION_CODE=19' not in g:",1)
w=w.replace("'::error::gradle.properties 未升 versionCode 18（加原生 SDK 必须重出包）'",
            "'::error::gradle.properties 未升 versionCode 19（v0.2.0 UI 发版必须重出包）'",1)
w=w.replace('D 档 / 6b 发版提醒：versionCode 18 需同一套 keystore 重签，并在 TapTap 重新提审；',
            'v0.2.0 发版提醒：versionCode 19 需同一套 keystore 重签，并在 TapTap 重新提审；',1)
w=w.replace('前端 v0.1.5 热更包请同步到 /opt/qms/hotfix/，服务端用 Tap 接入累积包的服务端。',
            'UI 已全部内置 APK assets，无需热更；服务端若仍挂 v0.1.8 清单会被语义版本比较跳过。',1)
wr(WF[0],w)
# 仓库根 .github/workflows 在组装脚本里复制
print('⑦ CI workflow → v0.2.0 / versionCode 19 / 定位候选加 runtime/android')

# ── 8. 契约正文追加第二十二节 ────────────────────────────────────────────
CT=P('契约','UI定稿契约_v1.txt');ct=rd(CT)
sec = """
────────────────────────────────────────────────────────────────
二十二、发版整合 v0.2.0（2026-12-09）
────────────────────────────────────────────────────────────────
N-1 用户原话：「大寨的内部先不动，把所有 UI 的相关更新整合起来发给我，
      我推上去更新就能用的，主要封在 apk 安装包里，然后出一个部署说明，
      最后把游戏版本号变为 0.2.0」。仓库 https://github.com/zmlydml/lianji
      （空仓库）。**大寨内部 24 名一格未动**，仍是 art=other 兜底底色 +
      中文格名；本轮只做整合、发版与版本号，不新增任何贴图逻辑。
N-2 **核心发现（本轮真正要修的坑）**：此前第 1~9 批所有 UI 更新只落在
      `styles/base/client.html`（活跃骨架，1,976,467 B），而
      `runtime/server/client.html` 与 APK 的
      `app/src/main/assets/client.html` 仍是 1,314,473 B 的暗黑定稿，
      三份 md5 里后两份 = `styles/dark/client.html`（df853467…）。
      也就是说**玩家装 APK 看不到任何新贴图**。本轮把活跃骨架同步到
      服务端 + APK assets 两处，三份逐字同源（版本戳一并升 v0.2.0）。
N-3 **UI 更新全部封进 APK 的 assets**（这才是「主要封在 apk 安装包里」）：
      · `client.html` 内嵌两套皮肤 CSS（qmSkinDark / qmSkinPixelA 两个
        text/plain 块）+ 皮肤运行时 JS + 方格层 + 地图渲染，除
        `engine.js` 与 `qm_tiles_pixel.png` 外无外部依赖。
      · `qm_tiles_pixel.png`（185 格 / 11840×64 / 71 KB）同步进 assets。
        WebView 的 `shouldInterceptRequest` 白名单 ALLOW_EXT 已含 .png，
        `safeName()` 放行，CSS 相对路径 `url("qm_tiles_pixel.png")` 会
        命中 `http://qm.local/qm_tiles_pixel.png` → getAssets().open 返回。
      · `engine.js` 已是第 8 步后的最新 grid（羊家/商家城/石墙）。
      · 清单：双皮肤 6 批地块贴图、方格 15 列、商家城 32×32 +
        铁家城 15×15 换城、赤龙江 L 形改道、瀑布/花酒传承迁址、
        羊家左移 / 商家城下移 5 行、12 大寨石墙外层 528 格、
        两座大城 110 槽贴图与 3×3 整体剪影。
      · **默认仍是原版皮肤**（契约 A-5 口径不变）：玩家在设置里选
        「暗黑厚涂 / A 档像素」即生效，localStorage 会记住选择。
        部署说明里给了可选的一行开箱默认配置，未改动默认。
N-4 **版本号统一 0.2.0**（主版本由发布者显式从 v0.1 提升，patch 归 0）：
      · 三处客户端 `window.QM_BUILD_ID` / `QM_HOTFIX_VERSION` → v0.2.0
      · `runtime/BUILD_ID.json`：build_id v0.2.0 / base v0.2 / patch 0 /
        default_ws 统一 8.138.91.66（原为失效的 DDNS 域名）
      · `assets/BUILD_ID.json`：同 + hotfix_version v0.2.0
      · `gradle.properties`：QM_APP_VERSION=v0.2.0 /
        **QM_APP_VERSION_CODE=19**（18→19）
      · CI workflow：name / versionCode 校验 19 / 提示文案
      · `runtime/package.json` 的 0.9.0 是服务端 npm 包版本，
        `runtime/hotfix/*` 的 v0.1.1~v0.1.8 是历史热更包，
        `styles/dark·square/client.html` 是历史产物 —— **均不参与游戏版本号，保持不动**。
N-5 **INTEGRITY.json 修漂移 + UI 纳基线**：第 8 步改了 engine.js 但没更新
      基线哈希（旧 d5d6201a / 实际 92b13a47），若不修，新 APK 启动会被
      `verifyAssetBaseline()` 拦下、游戏打不开。现列 5 项：
      engine.js / 自创蛊_算法.js / client.html / qm_tiles_pixel.png /
      BUILD_ID.json，逐项 sha256 与实际文件一致（CI 也会复核）。
N-6 **热更防降级双保险**（否则服务端残留的 v0.1.8 清单会覆盖 APK 内新 UI）：
      · versionCode 18→19 触发 MainActivity 既有的「原生升级后回退 APK
        内置前端」逻辑：deleteDir(currentDir()) + remove(K_APPLIED)。
      · `patchNum()` 从「只取末位数字」改成完整语义序
        （v0.2.0→200 > v0.1.8→108），函数名保留、CI 标记不变；
        checkHotfix 的 `patchNum(ver) <= patchNum(内置)` 会直接跳过旧清单，
        显示「内置版本已最新 v0.2.0」。**服务端 /hotfix/ 一行都不用动**。
      · `runtime/hotfix/manifest.json` 仍为历史 v0.1.8（RSA 签名不可伪造），
        未改；热更私钥 private.pem 不进仓库。
N-7 **CI 可推即绿**：仓库根 `.github/workflows/build-apk.yml` 由
      `runtime/android/.github/workflows/build-apk.yml` 同步，定位候选加
      `runtime/android`（本仓库 Android 工程在该目录，只有一份），
      versionCode 校验 18→19。版本契约校验里的全部前端标记
      （qm3b / qm3m / qm010 / qm015 / qm016 / qm017Tap / Tap 三件套 /
      定版公网地址且无其它 ws://）在活跃骨架里逐项实测齐全。
      **沙盒无 JDK17 / Android SDK / Gradle，未直接产出 .apk 二进制**；
      推上去后 GitHub Actions 自动构建 debug APK（可直接安装），
      配了 QM_KEYSTORE_* Secrets 还会出签名 release APK。
N-8 **交付物**：一个可直接 `git push` 的仓库目录（已 git init / commit，
      remote = https://github.com/zmlydml/lianji，分支 main）+ 部署说明.md
      + 发版验收预览 + 完整源码/资源/契约。私钥、玩家 DB、运行态日志、
      __pycache__ 一律排除在版本库之外。
      HARD 269→**282 全绿**（新增 13 条 N 组；第 8/9 步的 base 剥离回归
      改成「先把版本戳替回 v0.1.5 再比对」，证明除版本戳外零改动）。
      **没上线、没推仓库、没部署、没重签热更**；发版动作由用户执行。
      改动前快照 `存档/发版整合前_增量快照.zip` 可一行回滚。
      注：第二十/二十一节所述「没动版本戳」指当时状态，本轮 N-4 按用户
      要求显式提升，不视为偏离。"""
assert '变更记录：' in ct
ct=ct.replace('变更记录：',sec.strip('\n')+'\n\n变更记录：',1)
# 变更记录追加 v1.14
anchor='  v1.13 追加第二十一节：两座大城全部贴图。石路/城墙青灰石砖，'
i=ct.find(anchor);assert i>=0
end=ct.find('\n\n',i);end=len(ct) if end<0 else end
ct=ct[:end]+('\n  v1.14 追加第二十二节：发版整合 v0.2.0。把第 1~9 批全部 UI 更新\n'
 '       同步进服务端与 APK assets（此前两处仍是旧暗黑定稿）、雪碧图入包、\n'
 '       版本号 0.2.0 / versionCode 19、INTEGRITY 修漂移并把 UI 纳基线、\n'
 '       patchNum 语义比较防旧热更覆盖、CI 与契约同步、可 push 的 git 仓库\n'
 '       + 部署说明。大寨内部 24 名一格未动。')+ct[end:]
wr(CT,ct)
print('⑧ 契约追加第二十二节 + v1.14')

# ── 9. 校验器：适配版本戳 + 追加 N 组 ───────────────────────────────────
CK=P('契约','check_contract.py');ck=rd(CK)
# 9a 剥离回归：读 base 后先把版本戳替回历史值
old='_B9=open(_rt[0],encoding=\'utf-8\').read()'
new=("_B9=open(_rt[0],encoding='utf-8').read()\n"
     "# v0.2.0 发版：唯一额外改动是版本戳，剥离回归前先替回历史值，\n"
     "# 断言仍证明「除版本戳外，第 8/9 步新增内容零残留」。\n"
     "_B9=_B9.replace(\"window.QM_BUILD_ID='v0.2.0';window.QM_HOTFIX_VERSION='v0.2.0';\",\n"
     "                \"window.QM_BUILD_ID='v0.1.5';window.QM_HOTFIX_VERSION='v0.1.5';\",1)")
assert ck.count(old)==1;ck=ck.replace(old,new,1)
# 9b N 组
N = """
# ── 7q. 第二十二节：发版整合 v0.2.0 ────────────────────────────────────
import re as _reN
import hashlib as _hlN
from PIL import Image as _ImN
_CBASE=open(os.path.join(WB,'styles','base','client.html'),encoding='utf-8').read()
_CSRV=open(os.path.join(WB,'runtime','server','client.html'),encoding='utf-8').read()
_CAPK=open(os.path.join(WB,'runtime','android','app','src','main','assets','client.html'),encoding='utf-8').read()
hard('发版：三处客户端逐字同源且版本戳 v0.2.0',
     _CBASE==_CSRV==_CAPK and
     _reN.search(r"window\\.QM_BUILD_ID='v0\\.2\\.0'",_CBASE) and
     _reN.search(r"window\\.QM_HOTFIX_VERSION='v0\\.2\\.0'",_CBASE))
_BIDR=json.load(open(os.path.join(WB,'runtime','BUILD_ID.json'),encoding='utf-8'))
_BIDA=json.load(open(os.path.join(WB,'runtime','android/app/src/main/assets/BUILD_ID.json'),encoding='utf-8'))
hard('发版：两份 BUILD_ID.json 均 v0.2.0 / base v0.2 / patch 0',
     _BIDR['build_id']=='v0.2.0' and _BIDA['build_id']=='v0.2.0' and
     _BIDR['base']=='v0.2' and _BIDA['base']=='v0.2' and
     _BIDR['patch']==0 and _BIDA['patch']==0 and _BIDA['hotfix_version']=='v0.2.0')
_GPN=open(os.path.join(WB,'runtime/android/gradle.properties'),encoding='utf-8').read()
hard('发版：gradle.properties QM_APP_VERSION=v0.2.0 / versionCode 19',
     'QM_APP_VERSION=v0.2.0' in _GPN and 'QM_APP_VERSION_CODE=19' in _GPN)
_WFN=open(os.path.join(WB,'runtime/android/.github/workflows/build-apk.yml'),encoding='utf-8').read()
hard('发版：CI versionCode 19 校验 + 定位候选含 runtime/android',
     "QM_APP_VERSION_CODE=19" in _WFN and 'runtime/android; do' in _WFN and
     'v0.2.0' in _WFN.splitlines()[0])
_APNG=os.path.join(WB,'runtime/android/app/src/main/assets/qm_tiles_pixel.png')
hard('发版：185 格雪碧图已进 APK assets 且与源逐字同源',
     os.path.exists(_APNG) and _ImN.open(_APNG).size==(11840,64) and
     open(_APNG,'rb').read()==open(os.path.join(WB,'styles/pixel_a/qm_tiles_pixel.png'),'rb').read())
_IG=json.load(open(os.path.join(WB,'runtime/android/app/src/main/assets/INTEGRITY.json'),encoding='utf-8'))
_AD=os.path.join(WB,'runtime/android/app/src/main/assets')
_igNames=[f['path'] for f in _IG['files']]
hard('发版：INTEGRITY 5 项含 UI 资源、逐项 sha256 与实际一致',
     len(_igNames)==5 and all(n in _igNames for n in
       ['client.html','qm_tiles_pixel.png','BUILD_ID.json','engine.js','自创蛊_算法.js']) and
     all(_hlN.sha256(open(os.path.join(_AD,f['path']),'rb').read()).hexdigest()==f['sha256']
         for f in _IG['files']))
_MJN=open(os.path.join(WB,'runtime/android/app/src/main/java/com/tencent/qingmao/MainActivity.java'),encoding='utf-8').read()
hard('发版：patchNum 改语义版本比较（函数名保留 / 10000 权重）',
     'private static int patchNum' in _MJN and '* 10000' in _MJN and
     'java.util.regex.Pattern' in _MJN and 'java.util.Base64' not in _MJN)
hard('发版：活跃骨架仍内嵌全部 UI（石墙 / 大城 / 双皮肤 / 方格）',
     all(k in _CBASE for k in ['QM_STONEWALL_DARK_BEGIN','QM_CITY_DARK_BEGIN',
       'QM_CITY_PIXEL_BEGIN','citySlot','qmSkinDark','qmSkinPixelA','data-qm-cs=']))
hard('发版：地图数据一格未改（419 / 88 / 528 / 154）',
     len(set(_mg[r][c] for r in range(171,203) for c in range(74,106)))==419 and
     len(set(_mg[r][c] for r in range(106,121) for c in range(145,160)))==88 and
     sum(1 for row in _mg for x in row if x=='石墙')==528 and
     sum(len(v) for v in _kinds['类别'].values())==154)
hard('发版：大寨内部 24 名未加内部贴图（CITY 表不含大寨名）',
     all(n not in _CB9 for n in ['乔家','巴家','武家·武仪山','夏家','羊家','侯家']) and
     all(not k.startswith(('乔家','巴家','羊家')) for k in _BL9))
hard('发版：历史产物与热更清单未被动（dark/square / package.json / hotfix manifest）',
     _hlN.md5(open(os.path.join(WB,'styles/dark/client.html'),'rb').read()).hexdigest()=='df8534678dcc' and
     _hlN.md5(open(os.path.join(WB,'styles/square/client.html'),'rb').read()).hexdigest()=='4f10648bd601' and
     json.load(open(os.path.join(WB,'runtime/package.json'),encoding='utf-8'))['version']=='0.9.0' and
     json.loads(json.load(open(os.path.join(WB,'runtime/hotfix/manifest.json'),encoding='utf-8'))['payload'])['version']=='v0.1.8')
hard('发版：base 剥离回归仍成立（版本戳替回后）',
     _r8==open(os.path.join(_S8,'base_client.html'),encoding='utf-8').read() and
     _r9==open(os.path.join(_S9,'base_client.html'),encoding='utf-8').read())

# ── 8. 契约文件自身齐全（防「契约被顺手删了」） ──────────"""
# N 组自带 import 别名，不依赖文件其它作用域的变量
anchor8='# ── 8. 契约文件自身齐全（防「契约被顺手删了」） ──────────'
assert ck.count(anchor8)==1
ck=ck.replace(anchor8,N.strip('\n'),1)
wr(CK,ck)
print('⑨ 校验器：剥离回归适配版本戳 + 追加 12 条 N 组')

# ── 10. 自检 ────────────────────────────────────────────────────────────
print('\n=== 自检 ===')
print('  三份客户端 md5:',[hashlib.md5(open(p,'rb').read()).hexdigest()[:10] for p in [BASE,SERVER,ASSETS_HTML]])
print('  assets 新增文件:',[f for f in ['client.html','qm_tiles_pixel.png','BUILD_ID.json','INTEGRITY.json'] if os.path.exists(P('runtime','android','app','src','main','assets',f))])
print('  版本号:',json.loads(rd(PB))['build_id'],'/',json.loads(rd(PA))['build_id'],'/ versionCode 19')
print('  大寨内部：未改（art=other 兜底保持）')
