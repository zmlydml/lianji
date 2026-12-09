# -*- coding: utf-8 -*-
"""蛊仙传 · 一键出包（阶段3c）。在 青茅山/ 目录下运行：python 出包.py
产出两个包到上一级目录：青茅山_v0.1.0.zip / 安卓_v0.1.0.zip
出包前做硬校验，任何一处版本不一致直接退出，不再靠人肉判断。
"""
import io, os, re, json, hashlib, zipfile, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(ROOT)
AND = os.path.join(ROOT, 'android')
AND_TOP = os.path.join(WS, '青茅山安卓')

def rd(p):
    with io.open(p, encoding='utf-8') as f: return f.read()
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

doc = json.loads(rd(os.path.join(ROOT, 'BUILD_ID.json')))
BID = doc['build_id']
errs = []
def chk(cond, msg):
    if not cond: errs.append(msg)

# 1) 四份客户端版本戳一致（单机版 青茅山.html 不连服务端，不参与）
clients = [
    os.path.join(ROOT, 'server/client.html'),
    os.path.join(ROOT, '青茅山.html'),
    os.path.join(AND, 'app/src/main/assets/client.html'),
]
if os.path.isdir(AND_TOP):
    clients.append(os.path.join(AND_TOP, 'app/src/main/assets/client.html'))
for p in clients:
    if not os.path.exists(p):
        errs.append('缺文件：' + p); continue
    s = rd(p)
    if 'id="qm3eCss"' not in s: errs.append('缺 3e 最终层：' + p)
    if 'id="qm3eTune"' not in s: errs.append('缺 3e 二调层：' + p)
    if 'id="qm3fCss"' not in s: errs.append('缺 3f 标注微调层：' + p)
    if 'id="panelNick"' not in s: errs.append('缺 3f 昵称标题：' + p)
    if 'id="qm3gCss"' not in s: errs.append('缺 3g 原生化层：' + p)
    if 'id="qmBoot"' not in s: errs.append('缺 3g 全局 Loading：' + p)
    if '-webkit-tap-highlight-color' not in s: errs.append('缺 3g 去点击高亮：' + p)
    if 'viewport-fit=cover' not in s: errs.append('缺 3g 锁视口：' + p)
    if 'id="qm3gJs"' not in s: errs.append('缺 3g Loading 逻辑：' + p)
    if 'id="qm3gTune"' not in s: errs.append('缺 3g 二调层：' + p)
    if 'id="qm3hCss"' not in s: errs.append('缺 3h 最终样式层：' + p)
    if 'id="qm3hJs"' not in s: errs.append('缺 3h 最终逻辑：' + p)
    if 'min-aspect-ratio: 2/1' not in s: errs.append('缺 3h 宽屏兜底媒体查询：' + p)
    if 'killmove_set' not in s: errs.append('缺 3h 杀招装配：' + p)
    if 'id="qm3hTune"' not in s: errs.append('缺 3h 二调层：' + p)
    if 'id="qm3iCss"' not in s: errs.append('缺 3i 最终样式：' + p)
    if 'id="qm3iJs"' not in s: errs.append('缺 3i 最终逻辑：' + p)
    if 'killmove_deduce_start' not in s: errs.append('缺 3i 推演意图：' + p)
    if 'killmove_name' not in s: errs.append('缺 3i 命名意图：' + p)
    if 'id="qm3jAlgo"' not in s: errs.append('缺 3j 自创蛊算法：' + p)
    if 'id="qm3jData"' not in s: errs.append('缺 3j 运行时数据：' + p)
    if 'id="qm3jCss"' not in s: errs.append('缺 3j 玉盘样式：' + p)
    if 'id="qm3jJs"' not in s: errs.append('缺 3j 玉盘逻辑：' + p)
    if 'id="qm3kCss"' not in s: errs.append('缺 3k 样式层：' + p)
    if 'id="qm3kJs"' not in s: errs.append('缺 3k 逻辑层：' + p)
    if 'id="qm3lCss"' not in s: errs.append('缺 3l 样式层：' + p)
    if 'id="qm3lJs"' not in s: errs.append('缺 3l 地址锁定：' + p)
    if 'id="qm3mCss"' not in s: errs.append('缺 3m 层级表：' + p)
    if 'id="qm3mJs"' not in s: errs.append('缺 3m 注册/层级逻辑：' + p)
    if 'password:pass' not in s and '青茅山.html' not in p: errs.append('缺 3m 密码登录：' + p)
    if 'QM3M_TABS_OWNED' not in s and '青茅山.html' not in p: errs.append('缺 3m 聊天页签修复：' + p)
    if 'qm-codex' not in s and '青茅山.html' not in p: errs.append('缺 3m 图鉴全屏：' + p)
    # v0.1.0：四份客户端默认地址统一为当前公网 IPv4（保留解锁/迁移口子）
    if 'ws://8.138.91.66:8787' not in s: errs.append('默认地址未同步公网 IP：' + p)
    _ws = set(re.findall(r'ws://[A-Za-z0-9.:_-]+', s))
    if any(x != 'ws://8.138.91.66:8787' for x in _ws) or 'lindeyuming' in s:
        errs.append('客户端残留禁用地址：' + p + ' ' + str(sorted(_ws)))
    if '青茅山.html' not in p:
        if 'b3l-grid' not in s: errs.append('缺 3l 悬赏榜渲染：' + p)
        if "IDS=['aid','pass','code','nick','gender','birth']" not in s: errs.append('缺 3m 登录记忆（含密码）：' + p)
    if 'id="qm010Css"' not in s: errs.append('缺 v0.1.0 最终样式层：' + p)
    if 'id="qm010Js"' not in s: errs.append('缺 v0.1.0 最终逻辑层：' + p)
    if 'gift_open' not in s: errs.append('缺开窍礼盒意图：' + p)
    if 'qm010GiftOpen' not in s: errs.append('缺礼盒任选面板：' + p)
    if '青茅山.html' not in p:
        if '🐗' in s or '🧙' in s: errs.append('战斗仍残留 emoji 头像：' + p)
        if "esc2f(u.name||'—')" not in s: errs.append('战斗头像未换成昵称：' + p)
    if 'qm3kAvailableRecipes' not in s: errs.append('缺 3k 目标面板：' + p)
    if '青茅山.html' not in p:
        if 'codexQGu' not in s: errs.append('缺 3k 蛊虫检索：' + p)
        if "ACT.cast+' → 普攻'" not in s: errs.append('缺 3k 战斗组合：' + p)
    if 'gu_craft' not in s: errs.append('缺 3j 炼制意图：' + p)
    if '青茅山.html' not in p:
        chk('剩余寿元 <b>${me.leftYears}</b> 年' in s, '缺 3g 剩余寿元移位：' + p)
        chk('width="176" height="128"' in s, '缺 3g 长方形小地图：' + p)
    if '青茅山.html' in p and 'server' not in p:
        # 单机离线版只查 3b 标记，不查版本戳
        chk('id="qm3bCss"' in s, '单机版缺 3b 样式：' + p)
        continue
    m = re.search(r"window\.QM_BUILD_ID='([^']+)'", s)
    chk(bool(m), '缺 QM_BUILD_ID：' + p)
    if m: chk(m.group(1) == BID, '版本戳不是 %s：%s' % (BID, p))
    for k in ('id="qm3bCss"', 'id="qm3bJs"', 'id="chatCard"', 'bindWorldButtons'):
        chk(k in s, '缺 3b 功能标记 %s：%s' % (k, p))
    # 3d 硬校验：最终层、正确 DOM 骨架、摆摊 kind 缺一不可
    if '青茅山.html' not in p:
        for k in ('id="qm3dCss"', 'id="qm3dJs"', 'kind:p.kind',
                  '<!-- 3d 骨架', '<div class="card" id="mapCard"'):
            chk(k in s, '缺 3d 修复 %s：%s' % (k, p))
        chk('<div id="u2Bar" style="margin:2px 0 8px;display:flex;gap:6px;flex-wrap:wrap"></div>' in s,
            '地图 u2Bar 未清空（会挤歪 mapGrid）：' + p)
    else:
        chk('id="qm3dCss"' in s, '单机版缺 3d 样式层')
        chk('id="qm3eCss"' in s, '单机版缺 3e 样式层')
    # 3d：安卓副本里 2z 横屏样式必须排在最终层之前，否则布局又被覆盖回旧版
    if '/android/' in p.replace(os.sep, '/') or '青茅山安卓' in p.replace(os.sep, '/'):
        pass
    _a, _b = s.find('id="qmAppCss"'), s.find('id="qm3dCss"')
    if _a >= 0:
        chk(_b > _a, 'qm3dCss 必须排在 qmAppCss 之后（2z 覆盖病）：' + p)

# 2) engine.js 三份同源
eng = os.path.join(ROOT, 'engine.js')
h0 = sha(eng)
for p in [os.path.join(AND, 'app/src/main/assets/engine.js'),
          os.path.join(AND_TOP, 'app/src/main/assets/engine.js')]:
    if os.path.exists(p): chk(sha(p) == h0, 'engine.js 不同源：' + p)

# 3) 服务端版本契约与白名单自检
idx = rd(os.path.join(ROOT, 'server/index.js'))
chk("BUILD_ID = BUILD_DOC.build_id" in idx, 'server/index.js 缺版本契约')
chk("type: 'build'" in idx, 'server/index.js 缺 build 上报')
chk("base: BUILD_BASE" in idx, 'server/index.js 缺 base 版本字段')
chk("GIFT_ITEM" in idx, 'server/index.js 缺开窍礼盒')
chk("/hotfix/" in idx, 'server/index.js 缺热更新静态路由')
chk("taskRank1" in idx, 'server/index.js 缺 per-player 同转数悬赏')
chk("hotfix/manifest.json" in idx, 'server/index.js 缺热更清单入口')
for t in doc['required_intents']:
    chk(("'%s'" % t) in idx, 'server/index.js 未登记意图：' + t)

# 4) 安卓版本与 workflow
for gp in [os.path.join(AND, 'gradle.properties'),
           os.path.join(AND_TOP, 'gradle.properties')]:
    if os.path.exists(gp):
        chk(('QM_APP_VERSION=' + BID) in rd(gp), 'gradle.properties 版本不是 %s：%s' % (BID, gp))
for wf in [os.path.join(AND, '.github/workflows/build-apk.yml'),
           os.path.join(AND_TOP, '.github/workflows/build-apk.yml')]:
    if os.path.exists(wf): chk('版本契约校验' in rd(wf), 'workflow 不是 3c 版：' + wf)

if errs:
    print('[出包] 校验失败，未生成任何包：')
    for e in errs: print('  ✗', e)
    sys.exit(1)
print('[出包] 校验通过，BUILD_ID =', BID)

# 5) 同步顶层安卓工程（存在才同步，避免两份拷贝再次漂移）
if os.path.isdir(AND_TOP):
    for base, dirs, files in os.walk(AND):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git', 'build')]
        for fn in files:
            src = os.path.join(base, fn)
            rel = os.path.relpath(src, AND)
            dst = os.path.join(AND_TOP, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not os.path.exists(dst) or open(src, 'rb').read() != open(dst, 'rb').read():
                shutil.copyfile(src, dst)
    print('[出包] 已同步顶层安卓工程')

# 6) 打两个包
out1 = os.path.join(WS, '青茅山_%s.zip' % BID)
with zipfile.ZipFile(out1, 'w', zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git', 'build')]
        for fn in files:
            full = os.path.join(base, fn)
            rel = os.path.relpath(full, ROOT).replace(os.sep, '/')
            if rel.startswith('server/data/') or fn.endswith('.pyc'): continue
            # 私钥只进「服务端完整包」（出包机自持），安卓包绝不携带；
            # 服务端 publicAllowed 对多级路径 + .pem 双重 403，不会外泄。
            if rel.startswith('hotfix/') and fn.endswith('.zip'): continue
            z.write(full, os.path.join('青茅山', rel))

out2 = os.path.join(WS, '安卓_%s.zip' % BID)
with zipfile.ZipFile(out2, 'w', zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(AND):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git', 'build')]
        for fn in files:
            full = os.path.join(base, fn)
            z.write(full, os.path.relpath(full, AND))

for p in (out1, out2):
    print('[出包]', p, os.path.getsize(p), '字节')
print('[出包] 完成。完整包 → 覆盖 青茅山/ 并重启 node server/index.js；'
      '安卓包 → 覆盖本地安卓仓库根后 git add . && git commit && git push。')
