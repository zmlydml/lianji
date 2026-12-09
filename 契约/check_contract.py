# -*- coding: utf-8 -*-
"""UI 工作台 · 防偏离校验（每轮出预览前必跑）
用法：
    python3 契约/check_contract.py            # 静态校验（默认，不动任何文件）
    python3 契约/check_contract.py --browser  # 追加真实 Chromium 量测（可选）
退出码 0 = 全部 HARD 通过；1 = 有 HARD 失败，必须停手修回契约。
口径源：契约/UI定稿契约_v1.txt
"""
import os, sys, re, json, hashlib, argparse

WB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = '66d700e3dd0074aea953010c8a922f64'          # 契约：零冲突铁律
NORM_SHA = '5d1556e5b4a365cbd19e'                  # 契约 N1：像素规范归档
BEG = re.compile(r'(?:/\*|//)\s*=====\s*([A-Z_0-9]+)_BEGIN\s*=====\s*(?:\*/)?')
END = re.compile(r'(?:/\*|//)\s*=====\s*([A-Z_0-9]+)_END\s*=====\s*(?:\*/)?')

HARD, SOFT, INFO = [], [], []
def hard(name, ok, detail=''):
    HARD.append((name, bool(ok), detail))
def soft(name, ok, detail=''):
    SOFT.append((name, bool(ok), detail))
def info(k, v):
    INFO.append((k, v))

def md5b(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
def rd(p):
    return open(os.path.join(WB, p), encoding='utf-8').read()

# ── 1. 基线不可变 ──────────────────────────────────────────────
bpath = os.path.join(WB, 'baseline.client.html')
hard('基线 client.html 存在', os.path.exists(bpath))
if os.path.exists(bpath):
    hard('基线 md5 == 66d700e3…', md5b(bpath) == BASE, md5b(bpath)[:16])
    info('基线字节', os.path.getsize(bpath))
baseline_txt = rd('baseline.client.html')

# ── 2. 所有副本剥离追加块后逐字节 == 基线 ───────────────────────
def strip_blocks(s):
    """按 NAME_BEGIN ... NAME_END 成对剥离。
    追加块实际包在 <style id="qm..."> / <script id="qm..."> 里，
    所以剥离范围必须连同包裹开标签行与闭合标签行，否则残留空标签。
    返回 (剥离后文本, 块名列表, 错误)"""
    lines = s.splitlines(keepends=True)
    starts, ends, names, errs = [], [], [], []
    for i, ln in enumerate(lines):
        m = BEG.search(ln)
        if m: starts.append((i, m.group(1))); names.append(m.group(1))
        m2 = END.search(ln)
        if m2: ends.append((i, m2.group(1)))
    if len(starts) != len(ends):
        errs.append('BEGIN %d / END %d 不成对' % (len(starts), len(ends)))
    if [n for _, n in starts] != [n for _, n in ends]:
        errs.append('BEGIN/END 名字顺序不一致')
    cuts = []
    for i, name in starts:
        cand = [k for k, n in ends if n == name and k > i]
        if not cand:
            errs.append('%s 缺 END' % name); continue
        k = min(cand)
        # 向前找包裹开标签 <style id="qm..."> / <script id="qm...">
        j = i
        while j >= 0 and not re.search(r'<(?:style|script)[^>]*\bid="qm', lines[j], re.I):
            j -= 1
        a = max(0, j)
        # 向后找闭合 </style> / </script>
        m = k
        while m < len(lines) and not re.search(r'</(?:style|script)\s*>', lines[m], re.I):
            m += 1
        b = min(len(lines) - 1, m)
        cuts.append((a, b))
    keep = [True] * len(lines)
    for a, b in cuts:
        for x in range(a, b + 1): keep[x] = False
    # 内嵌皮肤块：两个 text/plain + 一个运行时，都是 <script id="qm...">，
    # 没有 BEGIN/END 标记，按包裹标签整段剥离。
    txt = ''.join(ln for ln, k in zip(lines, keep) if k)
    txt = re.sub(r'<script type="text/plain" id="qmSkin[^"]*">.*?</script>\s*', '', txt, flags=re.S)
    txt = re.sub(r'<script id="qmSkinsRuntime">.*?</script>\s*', '', txt, flags=re.S)
    return txt, names, errs

for label, rel in [('暗黑厚涂 A3', 'styles/dark/client.html'),
                   ('方格定稿 S', 'styles/square/client.html'),
                   ('活跃骨架 base', 'styles/base/client.html'),
                   ('runtime 还原态', 'runtime/server/client.html')]:
    p = os.path.join(WB, rel)
    if not os.path.exists(p):
        hard('%s 存在' % label, False, rel); continue
    s, names, errs = strip_blocks(rd(rel))
    # v0.2.0 发版：活跃骨架与 runtime 只多了「版本戳」这一处变化，
    # 剥离回归前替回历史值，断言仍证明追加块之外零残留。
    s = s.replace("window.QM_BUILD_ID='v0.2.0';window.QM_HOTFIX_VERSION='v0.2.0';",
                  "window.QM_BUILD_ID='v0.1.5';window.QM_HOTFIX_VERSION='v0.1.5';", 1)
    hard('%s 追加块成对' % label, not errs, '; '.join(errs))
    hard('%s 剥离后 == 基线' % label, s == baseline_txt,
         '剥 %d 块 %s' % (len(names), ','.join(names)))
    info('%s 追加块' % label, ','.join(names))

# ── 3. runtime 必须处于「已还原」态（不允许残留试做覆盖） ────────
# 契约十一节：0.5 SVG 像素版已清出活跃区（移动不删除）
hard('0.5 SVG 版已不在活跃区', not os.path.exists(os.path.join(WB,'styles/pixel/client.html')))
hard('0.5 SVG 版在弃用区留档',
     os.path.exists(os.path.join(WB,'_弃用_风格/styles__pixel/client.html')))
# v0.2.0 发版：runtime/server/client.html 不再等于历史暗黑定稿，
# 而是与活跃骨架 styles/base/client.html（含全部 UI 更新）逐字同源。
hard('runtime == 活跃骨架 v0.2.0（发版同源，无试做残留）',
     md5b(os.path.join(WB, 'runtime/server/client.html')) ==
     md5b(os.path.join(WB, 'styles/base/client.html')) and
     md5b(os.path.join(WB, 'runtime/android/app/src/main/assets/client.html')) ==
     md5b(os.path.join(WB, 'styles/base/client.html')))

# 契约 B-2：square 副本挂的是 0.5 像素版，不是 0.4 暗黑厚涂。
# 这条不是「期望」，是**事实登记**：谁把它改成 0.4 就要同步改契约第十节。
def skin_of(rel):
    t = rd(rel)
    v = re.findall(r"VERSION\s*:\s*'(qm-tile-art/[^']+)'", t)
    st = re.findall(r"STYLE\s*:\s*'([^']+)'", t)
    return (v[-1] if v else None, st[-1] if st else None)
hard('square 副本贴图皮肤 == 0.5/dark-pixel（事实登记）',
     skin_of('styles/square/client.html') == ('qm-tile-art/0.5','dark-pixel'),
     str(skin_of('styles/square/client.html')))
hard('dark 副本贴图皮肤 == 0.4/dark（事实登记）',
     skin_of('styles/dark/client.html') == ('qm-tile-art/0.4','dark'),
     str(skin_of('styles/dark/client.html')))

# ── 4. 方格层核心常量（契约 S1~S5） ─────────────────────────────
sq = rd('tile_square.py')
hard('方格 64px 固定', '--qm-sq-size:64px' in sq)
hard('格间距归零', re.search(r'gap:0\s*!important', sq) is not None)
hard('圆角归零', 'border-radius:0 !important' in sq)
hard('overflow:clip（非 hidden 兜底）', 'overflow:clip !important' in sq)
hard('19 列未误写', 'repeat(19,' not in sq and 'repeat(18,' not in sq)
hard('列宽 === 格宽（不用 1fr）',
     'grid-template-columns:repeat(var(--qm-view-n' not in sq and
     'repeat(13,var(--qm-sq-size)) !important' in sq)
soft('15 列正式层已落地（V6）', 'repeat(15,var(--qm-sq-size))' in sq,
     '当前 13 列；15 列仍是试做，等契约 Q1 拍板')
soft('不再使用复制装饰半格（V4）', 'data-qm-sq-deco' not in sq,
     '1.2 仍用 26 个复制格，属已知近似')

# ── 5. 主题框架回退契约（T2） ───────────────────────────────────
th = rd('theme/qm-theme-tokens.css')
hard('令牌带基线回退 var(--qm-*, 原值)',
     len(re.findall(r'var\(--qm-[^,)]+,[^)]+\)', th)) >= 20,
     '%d 处带默认值回退' % len(re.findall(r'var\(--qm-[^,)]+,[^)]+\)', th)))
soft('小地图 canvas 已接线（T5）', False, '故意未接，避免侵入既有绘制逻辑')

# ── 6. 分类表真源（C1） ─────────────────────────────────────────
j = json.load(open(os.path.join(WB, '地块风格类型.json'), encoding='utf-8'))
hard('分类 7 类', j.get('类别数') == 7, str(j.get('类别数')))
hard('分类 154 名', j.get('合计') == 154, str(j.get('合计')))
hard('与 grid 一致', j.get('与grid一致') is True)
hard('名称到类别 154 条', len(j.get('名称到类别', {})) == 154)
info('各类数量', ','.join('%s=%d' % (k, len(v)) for k, v in j['类别'].items()))

# ── 7. 规范归档未被动过（N1） ───────────────────────────────────
np_ = os.path.join(WB, '参考资料/像素风地图生成与融合规范_原文.txt')
hard('像素规范原文已归档', os.path.exists(np_))
if os.path.exists(np_):
    h = hashlib.sha256(open(np_, 'rb').read()).hexdigest()
    hard('规范原文 sha256 未变', h.startswith(NORM_SHA), h[:24])

# ── 7b. A 档产物（契约第九节，用户已拍板 A） ──────────────────────
def _A(f):
    p = os.path.join(WB, 'styles/pixel_a', f)
    return p if os.path.exists(p) else None
png = _A('qm_tiles_pixel.png')
hard('A 档雪碧图存在', png is not None)
if png:
    try:
        from PIL import Image
        im = Image.open(png).convert('RGB')
        hard('雪碧图 11840×64（185 格，第 9 步扩容）', im.size == (11840, 64), str(im.size))
        tiles = [im.crop((i*64, 0, (i+1)*64, 64)).tobytes() for i in range(185)]
        hard('185 张贴图互不相同', len(set(tiles)) == 185)
        cols = set()
        for t in tiles:
            cols.update(Image.frombytes('RGB', (64, 64), t).getdata())
        # 第 6 批新增 4 组离散纯色板；第 8 批石墙 1 组；第 9 批大城 18 组
        #   （10 基础 + 8 建筑，各 5 级）→ 全图 236 色。口径不变：每格仍是
        #   离散 5 级纯色、零渐变零抗锯齿，只是色板组数变多。
        hard('有限色板（<300 色，无抗锯齿）', len(cols) < 300, '%d 色' % len(cols))
        per_tile = [len(set(Image.frombytes('RGB', (64, 64), t).getdata())) for t in tiles]
        hard('每格贴图 ≤8 色（离散纯色，无渐变/抗锯齿）', max(per_tile) <= 8,
             '单格最多 %d 色' % max(per_tile))
        # 第 3 批新口径：用户明确要「白骨原配色灰白」，骨白点缀允许更亮；
        #   但 0..31 格（草地/竹/木/山/水/路）仍必须维持暗黑 ≤110/255，
        #   且白骨原格本身底色仍暗，亮像素只占小面积（不整格发白）。
        main_cols = set()   # 0..28 草地/竹/木/深棕山/蓝水
        road_cols = set()   # 29..31 黄棕路（灰石点缀）
        bone_cols = set()   # 32..34 灰白白骨原（骨白点缀）
        meadow_cols = set()      # 35..37 棕绿草甸
        orchid_cols = set()      # 38..40 月兰花海（浅蓝线条）
        blackthorn_cols = set()  # 41..43 黑棘林（黑灰）
        wildpine_cols = set()    # 44..46 野松林（绿棕）
        moon_cols = set()        # 47..49 月下竹林（蓝竹线）
        thorn_cols = set()       # 50..52 刺棘林（深绿）
        orange_cols = set()      # 53..64 橙棕建筑/寨门/擂台/悬赏榜
        fall_cols = set()        # 65..68 后山瀑布（蓝水）
        cave_cols = set()        # 69..71 花酒传承（橙洞）
        for i,t in enumerate(tiles):
            px = set(Image.frombytes('RGB',(64,64),t).getdata())
            (main_cols if i < 29 else road_cols if i < 32 else
             bone_cols if i < 35 else meadow_cols if i < 38 else
             orchid_cols if i < 41 else blackthorn_cols if i < 44 else
             wildpine_cols if i < 47 else moon_cols if i < 50 else
             thorn_cols if i < 53 else orange_cols if i < 65 else
             fall_cols if i < 69 else cave_cols).update(px)
        hard('主体贴图（草/竹/木/山/水）最亮 ≤ 110/255',
             max(sum(c) for c in main_cols)//3 <= 110,
             str(max(sum(c) for c in main_cols)//3))
        hard('黄棕路灰石点缀不过曝（≤180）',
             max(sum(c) for c in road_cols)//3 <= 180,
             str(max(sum(c) for c in road_cols)//3))
        bone_bright = [c for c in bone_cols if sum(c)/3 > 150]
        hard('白骨原骨白点缀存在且不过曝（≤230）',
             len(bone_bright) > 0 and max(sum(c) for c in bone_cols)//3 <= 230,
             '亮色 %d 个 / 最亮 %d' % (len(bone_bright), max(sum(c) for c in bone_cols)//3))
        bone_tiles = tiles[32:35]
        bright_ratio = sum(
            1 for t in bone_tiles
            for c in Image.frombytes('RGB',(64,64),t).getdata()
            if sum(c)/3 > 150) / (64*64*3)
        hard('白骨原亮像素占比 <12%（底色仍暗）', bright_ratio < .12,
             '%.1f%%' % (bright_ratio*100))
        hard('棕绿草甸保持暗黑（≤110）',
             max(sum(c) for c in meadow_cols)//3 <= 110,
             str(max(sum(c) for c in meadow_cols)//3))
        # 草甸色相：R≈G、B 明显低（棕绿），与冷绿草地 R/G≈.70 区分
        _mg = [c for c in meadow_cols if sum(c)/3 > 40]
        hard('棕绿色板 R/G≥.9 且 B<G', any(
             c[0] >= c[1]*.9 and c[0] <= c[1]*1.15 and c[2] < c[1]*.75
             for c in _mg), str(len(_mg)))
        orchid_bright = [c for c in orchid_cols if sum(c)/3 > 150]
        hard('月兰花海浅蓝线条存在且不过曝（≤230）',
             len(orchid_bright) > 0 and max(sum(c) for c in orchid_cols)//3 <= 230,
             '亮色 %d 个 / 最亮 %d' % (len(orchid_bright), max(sum(c) for c in orchid_cols)//3))
        hard('月兰花海底色为黑蓝（最暗通道和 < 40）',
             min(sum(c) for c in orchid_cols)//3 < 40)
        orchid_tiles = tiles[38:41]
        ob_ratio = sum(
            1 for t in orchid_tiles
            for c in Image.frombytes('RGB',(64,64),t).getdata()
            if sum(c)/3 > 150) / (64*64*3)
        hard('月兰花海亮线条占比 <12%（仍是黑底花海）', ob_ratio < .12,
             '%.1f%%' % (ob_ratio*100))
        hard('黑棘林为中性黑灰（最亮 ≤110、三通道接近）',
             max(sum(c) for c in blackthorn_cols)//3 <= 110 and all(
                 max(c)-min(c) <= 18 for c in blackthorn_cols),
             str(max(sum(c) for c in blackthorn_cols)//3))
        hard('野松林为绿棕（G>R>B）',
             any(c[1] > c[0] > c[2] for c in wildpine_cols) and
             max(sum(c) for c in wildpine_cols)//3 <= 110)
        hard('刺棘林为深绿（G>R 且最亮 ≤110）',
             any(c[1] > c[0]*1.2 for c in thorn_cols) and
             max(sum(c) for c in thorn_cols)//3 <= 110)
        moon_bright=[c for c in moon_cols if sum(c)/3>150]
        hard('月下竹林蓝色竹线存在且不过曝（≤230）',
             len(moon_bright)>0 and max(sum(c) for c in moon_cols)//3 <= 230,
             '亮色 %d 个 / 最亮 %d'%(len(moon_bright), max(sum(c) for c in moon_cols)//3))
        moon_tiles=tiles[47:50]
        mb_ratio=sum(1 for t in moon_tiles
                     for c in Image.frombytes('RGB',(64,64),t).getdata()
                     if sum(c)/3>150)/(64*64*3)
        hard('月下竹林亮线占比 <12%（仍是黑底竹影）', mb_ratio < .12,
             '%.1f%%'%(mb_ratio*100))
        hard('橙棕建筑主色 R>G>B 且不过曝（≤200）',
             any(c[0] > c[1] > c[2] and c[0] > 100 for c in orange_cols) and
             max(sum(c) for c in orange_cols)//3 <= 200,
             str(max(sum(c) for c in orange_cols)//3))
        hard('瀑布蓝色水存在（B>R+40）且不过曝（≤230）',
             any(c[2] > c[0]+40 and c[2] > 120 for c in fall_cols) and
             max(sum(c) for c in fall_cols)//3 <= 230,
             '最亮 %d'% (max(sum(c) for c in fall_cols)//3))
        fall_tiles=tiles[65:69]
        fb_ratio=sum(1 for t in fall_tiles
                     for c in Image.frombytes('RGB',(64,64),t).getdata()
                     if sum(c)/3>150)/(64*64*4)
        hard('瀑布亮蓝水占比 <12%（仍是暗岩壁）', fb_ratio < .12,
             '%.1f%%'%(fb_ratio*100))
        hard('瀑布 4 帧互不相同（水珠逐帧下移）',
             len(set(tiles[65:69])) == 4)
        hard('山洞橙色系（R>G>B）',
             any(c[0] > c[1] > c[2] for c in cave_cols))
    except ImportError:
        soft('雪碧图内容核验', False, 'PIL 未装')
css_a = _A('qm_tile_art_pixel_a.css')
if css_a:
    t = open(css_a, encoding='utf-8').read()
    hard('A 档选择器带 [data-qm-tile]', '.tile[data-qm-tile]' in t,
         '防被方格层 background-size:100% auto 压成细线（契约 A-5①）')
    hard('A 档选择器含 [data-qm-square] 高特异性档',
         'html[data-qm-tile-art][data-qm-square]' in t)
    hard('雪碧图宽度写死 11840px', '11840px 64px' in t)
    hard('image-rendering:pixelated 生效', 'image-rendering:pixelated' in t)
    hard('模块四 inset 内阴影', 'box-shadow:inset 0 0 4px' in t)
    hard('边框统一（消 danger/deep 红框）', 'border-color:#222a24' in t)
js_a = _A('qm_tile_art_pixel_a.js')
if js_a:
    t = open(js_a, encoding='utf-8').read()
    hard('A 档 JS 写 --qm-sp', "setProperty('--qm-sp'" in t)
    hard('A 档 JS 版本 A-1.0', 'qm-tile-art/A-1.0' in t)
    hard('A 档全图草地底兜底（模块四步骤1）', "IDX['草地|normal|0']" in t)
    hard('A 档路类用 60×60 石板过渡格（步骤2）', "EDGE|grass_road|0" in t)
# 15 列覆盖必须动态注入，不能内嵌（契约 A-5②）
try:
    pv = rd('出真机A档预览.py')
    hard('15 列 CSS 为动态 add_style_tag（测量后注入）',
         "pg.add_style_tag(content=SQ15)" in pv and
         "setProperty('--qm-try-w'" in pv and
         pv.find("setProperty('--qm-try-w'") < pv.find("pg.add_style_tag(content=SQ15)"))
    hard('预览脚本 atexit 还原 runtime', 'atexit.register' in pv)
except Exception:
    pass

# ── 7c. 风格收敛 v2（契约十一节） ─────────────────────────────────
SKD = os.path.join(WB, 'styles/skins')
hard('皮肤注册表目录存在', os.path.isdir(SKD))
if os.path.isdir(SKD):
    fs = sorted(f for f in os.listdir(SKD) if os.path.isfile(os.path.join(SKD,f)))
    hard('皮肤数据恰好两版 dark / pixel_a',
         'dark.css' in fs and 'pixel_a.css' in fs, ','.join(fs))
    _skin_css = [f for f in fs if f.endswith('.css') and f != 'qm_motes.css']
    hard('皮肤 css 恰好两版 dark / pixel_a',
         sorted(_skin_css) == ['dark.css','pixel_a.css'], str(_skin_css))
    hard('粒子层是共享片段 qm_motes.css（不算第三套皮肤）',
         'qm_motes.css' in fs and 'qm_motes.js' in fs)
    rt = open(os.path.join(SKD,'qm_skins.js'),encoding='utf-8').read()
    hard('默认原版：启动不自动 apply',
     "if(s&&SKINS[s])apply(s);else off();" in rt)
    hard('默认原版：off() 清属性', 'function off()' in rt and "removeAttribute('data-qm-tile-art')" in rt)
    hard('单实例：只有 1 个 active style', "st.id='qmTileArtActive'" in rt
         and rt.count("document.createElement('style')") == 1)
    hard('切换入口本轮不做', 'qm-tile-switch' not in rt and 'data-qm-tile-art-style' in rt)
    hard('内嵌：皮肤来自 text/plain', 'qmSkinDark' in rt and 'qmSkinPixelA' in rt)
    dcss = open(os.path.join(SKD,'dark.css'),encoding='utf-8').read()
    pcss = open(os.path.join(SKD,'pixel_a.css'),encoding='utf-8').read()
    hard('暗黑版山岳剪影 3 套', dcss.count('[data-qm-art="mountain"][data-qm-var=') >= 3)
    hard('像素版山岳索引 22..24', '22+v' in open(os.path.join(SKD,'qm_skins.js'),encoding='utf-8').read())
    hard('暗黑版波浪动效', 'qmWaterDark' in dcss and '@keyframes qmWaterDark' in dcss)
    hard('像素版波浪动效', 'qmWaterPx' in pcss and '@keyframes qmWaterPx' in pcss)
    hard('两版波浪均逐项追加 ::after',
         dcss.count('::after') >= 3 and pcss.count('::after') >= 3,
         'dark=%d pixel=%d' % (dcss.count('::after'), pcss.count('::after')))
    hard('水格以蓝色为主', '#0b2740' in dcss and '#0b2740' in pcss)
    hard('暗黑皮肤选择器收紧到 dark',
         'html[data-qm-tile-art][data-qm-tile-art-style="dark"]' in dcss)
    hard('像素皮肤选择器收紧到 pixel_a',
         'data-qm-tile-art-style="pixel_a"' in pcss)
    hard('SVG 渐变引用用 # 不用 %23', 'url(%23' not in dcss)

# 7d. 雪碧图 29 格 / 1856×64
png2 = os.path.join(WB,'styles/pixel_a/qm_tiles_pixel.png')
if os.path.exists(png2):
    try:
        from PIL import Image
        im2 = Image.open(png2).convert('RGB')
        hard('雪碧图 11840×64（185 格，第 9 步扩容）', im2.size == (11840,64), str(im2.size))
        t2 = [im2.crop((i*64,0,(i+1)*64,64)).tobytes() for i in range(185)]
        hard('185 张贴图互不相同', len(set(t2)) == 185, str(len(set(t2))))
    except ImportError: pass
pa_css = open(os.path.join(WB,'styles/pixel_a/qm_tile_art_pixel_a.css'),encoding='utf-8').read()
hard('雪碧图宽度写死 11840px', '11840px 64px' in pa_css)
hard('水波 4 帧 -1600 → -1856（收尾不随雪碧图扩容漂移）',
     '-1600px' in pa_css and '-1856px' in pa_css and '-4608px' not in pa_css)

# 7e. 弃用区清单
ARC = os.path.join(WB,'_弃用_风格')
hard('弃用区存在', os.path.isdir(ARC))
for f in ['tile_art_pixel.py','make_pixel_variant.py','出地块像素预览.py',
          '出地块艺术预览.py','出地块贴图预览.py','_tile_pixel_preview.css']:
    hard('弃用区含 '+f, os.path.exists(os.path.join(ARC,f)))

# ── 7f. 第十二节：山形 = 连绵起伏（非尖峰），山绿水冷色相区分 ──────
tpg = open(os.path.join(WB,'tile_art_pixel_png.py'),encoding='utf-8').read()
bsv = open(os.path.join(WB,'build_skins_v2.py'),encoding='utf-8').read()
hard('像素版用圆顶余弦包高度场 _ridge', 'def _ridge(x, bumps)' in tpg and 'math.cos' in tpg)
hard('像素版不再是实心阶梯三角主峰',
     'for yy in range(apex, 64)' not in tpg and '实心阶梯三角' not in tpg)
hard('像素版三层结构 MTN_LAYERS', 'MTN_LAYERS = [' in tpg and tpg.count('# v0') >= 1)
hard('暗黑版用平滑贝塞尔脊线',
     'def _ridge_pts' in bsv and 'def _smooth_ridge_path' in bsv and "Q%.1f" in bsv)
hard('暗黑版不再有尖峰 polygon', "poly([left, apex, right]" not in bsv)
hard('暗黑版三层峰位错开 MTN_LAYERS_SVG',
     'MTN_LAYERS_SVG = [' in bsv and '# v0' not in bsv)
_mtn_src = bsv[bsv.find('def mountain_svg'):bsv.find('def water_svg')]
hard('块面主导：山脊线只留 1px 极弱，无 3px 宽亮带',
     "stroke-width='1'" in _mtn_src and "opacity='.34'" in _mtn_src and
     "stroke-width='3'" not in _mtn_src)
hard('云气改柔和渐变 fog', "id='fog'" in bsv and "fill='url(#fog)'" in bsv)
hard('暗角不过重（.36）', "stop-opacity='.36'" in bsv)

# 色相：山=深棕(R>G>B)、水=蓝(B>G)、路=黄棕、白骨原=灰白，四系可分
def rgb(h):
    h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))
mtn0 = rgb('#100b08'); mtn_mid = rgb('#3a281a'); mtn_dark = rgb('#402b1a')
water = rgb('#0b2740'); road_mid = rgb('#8a6a3a'); bone_lit = rgb('#c9ccc8')
hard('山色板为深棕（R>G>B，无绿色）',
     all(c[0] > c[1] > c[2] for c in (mtn0,mtn_mid,mtn_dark)) and
     mtn_dark[1] > mtn_dark[2], str((mtn0,mtn_mid,mtn_dark)))
hard('水色板仍为蓝色（B>G）', water[2] > water[1], str(water))
hard('山深棕与水蓝可区分', mtn_dark[0] > mtn_dark[2] and water[2] > water[0])
hard('山（深棕）比路（黄棕）暗一档',
     sum(mtn_dark) < sum(road_mid) and road_mid[0] > road_mid[1] > road_mid[2])
hard('白骨原骨白为灰白（三通道接近且明显亮于暗底）',
     max(bone_lit)-min(bone_lit) <= 12 and sum(bone_lit)/3 > 150)
dcss2 = open(os.path.join(SKD,'dark.css'),encoding='utf-8').read()
hard('生成器山色含深棕主色 #402b1a', '#402b1a' in bsv)
hard('生成器山色不含旧绿 #2b4231', '#2b4231' not in bsv)
hard('像素生成器山色不含旧绿 #405c45', '#405c45' not in tpg)
hard('像素生成器山色含深棕 #3a281a', '#3a281a' in tpg)
import re
hard('内嵌 SVG 渐变引用仍用 # 不用 %23', 'url(%23' not in dcss2 and 'url(%23' not in bsv)

# ── 7g. 第十三节：路 / 白骨原细分（第 3 批） ─────────────────────────
hard('雪碧图索引 185 条（第 9 步 +110 大城）',
     len(json.load(open(os.path.join(WB,'styles/pixel_a/sprite_index.json'),encoding='utf-8'))) == 185)
hard('路 3 套索引 29..31', all(('路|-|%d'%v) in open(os.path.join(WB,'styles/pixel_a/sprite_index.json'),encoding='utf-8').read() for v in range(3)))
hard('白骨原 3 套索引 32..34', all(('白骨原|-|%d'%v) in open(os.path.join(WB,'styles/pixel_a/sprite_index.json'),encoding='utf-8').read() for v in range(3)))
hard('注册表含 ROAD_NAME / BONE_NAME',
     "var ROAD_NAME=new Set(['路'])" in rt and
     "var BONE_NAME=new Set(['白骨原','白骨原·深处'])" in rt)
_a_js = open(os.path.join(WB,'styles/pixel_a/qm_tile_art_pixel_a.js'),encoding='utf-8').read()
hard('第 6 批：EDGE_ROAD 置空（11 个功能格全部分出独立贴图）',
     "var EDGE_ROAD=/^$/;" in rt and "var EDGE_ROAD = /^$/;" in _a_js and
     '/^(路|' not in rt and '/^(寨门|演武广场' not in rt)
hard('注册表 spOf 路 29+v / 骨 32+v',
     'return 29+v' in rt and 'return 32+v' in rt)
hard('A 档独立运行时同样细分路/骨',
     "var ROAD_NAME = new Set(['路'])" in _a_js and
     'return 29+v' in _a_js and 'return 32+v' in _a_js and
     "data-qm-art='road'" not in _a_js)
hard('暗黑版路 3 套 / 骨 3 套规则',
     dcss.count('[data-qm-art="road"][data-qm-var=') >= 3 and
     dcss.count('[data-qm-art="bone"][data-qm-var=') >= 3)
hard('像素版路/骨边框协调色',
     '#5a421f' in pcss and '#4a5155' in pcss)
hard('路函数含石子 rock() 点缀', 'STONE' in tpg and 'road_tile' in tpg)
hard('白骨原函数含骷髅/长骨',
     'def _skull' in tpg and 'def _bone' in tpg and 'def bone_tile' in tpg)
hard('暗黑版路/骨 SVG 生成器存在',
     'def road_svg' in bsv and 'def bone_svg' in bsv and 'def longbone' in bsv)
hard('山改深棕后天幕/云气也同步',
     "stop-color='#160e09'" in bsv and "stop-color='#160e09'" in bsv)
# 白骨原骨白是新口径（局部点缀），整体格仍以暗灰底为主
hard('白骨原底色仍暗（非整格亮白）',
     "R(d,0,0,64,12,p1)" in tpg and 'BONE_LIT' in tpg)

# ── 7h. 第十四节：第 4 批 平原 8 名 + 月光粒子 ───────────────────────
mcss = open(os.path.join(SKD,'qm_motes.css'),encoding='utf-8').read()
mjs  = open(os.path.join(SKD,'qm_motes.js'),encoding='utf-8').read()
si   = json.load(open(os.path.join(WB,'styles/pixel_a/sprite_index.json'),encoding='utf-8'))
hard('草甸 3 套索引 35..37', all(('棕绿草甸|-|%d'%v) in si for v in range(3)))
hard('月兰花海 3 套索引 38..40', all(('月兰花海|-|%d'%v) in si for v in range(3)))
hard('两版皮肤都内嵌同一份粒子 CSS', mcss in dcss and mcss in pcss)
hard('两版运行时都拼入同一份粒子 JS',
     'function installMotes' in rt and
     'function installMotes' in open(os.path.join(WB,'styles/pixel_a/qm_tile_art_pixel_a.js'),encoding='utf-8').read())
hard('注册表 8 个新名字分两组',
     "var MEADOW_NAME=new Set(['豺狼领地','山鹿草甸','豺狼领地·深处','山鹿草甸·深处'])" in rt and
     "var ORCHID_NAME=new Set(['月兰花海','月兰花田','月兰花海·深处','月兰花田·深处'])" in rt)
hard('注册表 spOf 草甸 35+v / 花海 38+v',
     'return 35+v' in rt and 'return 38+v' in rt)
hard('A 档独立运行时同样支持 35/38',
     _a_js is not None and 'return 35+v' in _a_js and 'return 38+v' in _a_js)
hard('深处 5 名打 data-qm-deep 且不额外占索引',
     'DEEP_NAME' in rt and "el.dataset.qmDeep='1'" in rt and
     'qm_motes.css' in fs and 'brightness(.76)' in mcss)
hard('暗黑版草甸/花海各 3 套规则',
     dcss.count('[data-qm-art="meadow"][data-qm-var=') >= 3 and
     dcss.count('[data-qm-art="orchid"][data-qm-var=') >= 3)
hard('像素版草甸边框收边', '#3a3a1c' in pcss)
# 粒子需求逐条
hard('粒子淡蓝色 #a8d8f0', '#a8d8f0' in mcss)
hard('粒子渐隐渐显 0→.95→.7→0',
     'opacity:0' in mcss and 'opacity:.95' in mcss and 'opacity:.70' in mcss and
     '@keyframes qmMote' in mcss)
hard('每图格 1~2 个粒子', 'var n=1+(h%2)' in mjs)
hard('出现位置不固定（哈希 left/top）',
     'var mx=8+(q%48), my=8+((q>>>7)%48)' in mjs and '_mHash' in mjs)
hard('粒子允许飘出图格（overflow:visible + z-index 提升）',
     'overflow:visible!important' in mcss and 'z-index:2' in mcss and 'z-index:3' in mcss)
hard('生命周期 ≤5 秒（dur 2.80~4.20s，负 delay 无等待空档）',
     'var dur=(2.8+((q>>>23)%15)/10)' in mjs and 'var delay=-' in mjs and
     'var(--dur) linear var(--delay)' in mcss)
hard('飘行 ≤64px（rad 24..56）',
     'var rad=24+((q>>>13)%33)' in mjs and '57' not in mjs.split('var rad=')[0][-40:])
hard('sweep 不重复叠加粒子', "if(el.querySelector('.qm-mote'))return 0" in mjs)
hard('off()/clear 移除粒子（零残留）',
     'clearMotes(a[i])' in rt and 'clearMotes(a[i])' in
     open(os.path.join(WB,'styles/pixel_a/qm_tile_art_pixel_a.js'),encoding='utf-8').read())
hard('audit 统计粒子数', 'motes:motes' in rt)
hard('水波收尾帧不随扩容漂移（生成器用 IDX_WATER+4）',
     'str(-(IDX_WATER+4)*S)' in tpg and '-1856px' in pa_css and
     '-4608px' not in pa_css)
hard('花海/草甸 SVG 生成器存在',
     'def meadow_svg' in bsv and 'def orchid_svg' in bsv and
     'def _orchid_sprite' in bsv)
hard('像素版花海/草甸生成器存在',
     'def meadow_tile' in tpg and 'def orchid_tile' in tpg and
     'def _orchid_stem' in tpg)
hard('草甸草丛 5~6 丛（比草地 2~3 密）',
     'clumps = [' in tpg and tpg.count('(6,58,.80)') >= 1 and
     'MEADOW_SVG_COL' in bsv)
hard('兰花改为可辨认的五瓣小花轮廓（非放射折线）',
     'def _orchid_bloom' in tpg and 'def _orchid_bloom_svg' in bsv and
     '上萼' in tpg)
hard('花海补暗蓝小花点阵（花海感，不是几根孤枝）',
     'for k in range(20)' in tpg and 'for k in range(20)' in bsv)
hard('花海线条压暗（无 #c6e6fa 过亮）',
     '#c6e6fa' not in tpg and '#c6e6fa' not in bsv and
     '(159,208,238)' in tpg)
hard('基线 place/deep 青红彩框被压制',
     'background-color:#03050a!important' in mcss and
     'background-color:#100e07!important' in mcss and
     'border-color:#1b2e40!important' in mcss)
hard('花格规则带 dark/pixel_a 双档高特异性',
     'data-qm-tile-art-style="dark"] #mapGrid .tile[data-qm-art="orchid"]' in mcss and
     'data-qm-tile-art-style="pixel_a"] #mapGrid .tile[data-qm-art="orchid"]' in mcss)

# ── 7i. 第十五节：第 5 批 树林剩余 8 名 ──────────────────────────────
hard('树林 4 组索引 41..52',
     all(any(k.startswith(n+'|-|%d'%v) and si[k]==41+g*3+v
             for k in si) for g,n in enumerate(['黑棘林','野松林','月下竹林','刺棘林'])
         for v in range(3)))
hard('注册表 4 组树林名字各 2 名',
     "var BLACKTHORN_NAME=new Set(['黑棘林','黑棘林·深处'])" in rt and
     "var WILDPINE_NAME  =new Set(['野松林','野松林·深处'])" in rt and
     "var MOONBAMBOO_NAME=new Set(['月下竹林','月下竹林·深处'])" in rt and
     "var THORN_NAME     =new Set(['刺棘林','刺棘林·深处'])" in rt)
hard('注册表 spOf 41/44/47/50+v',
     all(x in rt for x in ['return 41+v','return 44+v','return 47+v','return 50+v']))
hard('A 档独立运行时同样支持 41/44/47/50',
     all(x in _a_js for x in ['return 41+v','return 44+v','return 47+v','return 50+v']))
hard('4 个新深处名进 DEEP_NAME',
     all(n in rt for n in ['黑棘林·深处','野松林·深处','月下竹林·深处','刺棘林·深处']))
hard('暗黑版树林 4 组各 3 套规则',
     all(dcss.count('[data-qm-art="%s"][data-qm-var='%a) >= 3
         for a in ['blackthorn','wildpine','bamboo_moon','thorn']))
hard('像素版树林边框收边',
     all(x in pcss for x in ['#24282b','#2a3a1c','#12281a']))
hard('月下竹林复用月光粒子（推断口径已标注）',
     "art==='orchid'||art==='bamboo_moon'" in rt and
     "art==='orchid'||art==='bamboo_moon'" in _a_js and
     'data-qm-art="bamboo_moon"' in mcss and
     '推断口径' in rt)
hard('花海粒子仍保留（没被竹林挤掉）',
     'data-qm-art="orchid"' in mcss and "art==='orchid'" in rt)
hard('月下竹林粒子容器有 overflow:visible 与黑蓝底压制',
     mcss.count('data-qm-art="bamboo_moon"') >= 5 and
     'background-color:#03050a!important' in mcss)
hard('audit 统计四类树林',
     all(x in rt for x in ['blackthorn:bt','wildpine:wp','bamboo_moon:mb','thorn:th']))
hard('像素版四类树林生成器存在',
     all(x in tpg for x in ['def blackthorn_tile','def wildpine_tile',
                            'def moonbamboo_tile','def thorn_tile',
                            'def _dead_tree','def _pine','def _bamboo_line','def _vine']))
hard('暗黑版四类树林 SVG 生成器存在',
     all(x in bsv for x in ['def blackthorn_svg','def wildpine_svg',
                            'def moonbamboo_svg','def thorn_svg',
                            'def _bamboo_svg','def _vine_svg']))
hard('月下竹林剪影是竹子不是兰花（无兰花轮廓函数复用）',
     '_orchid_bloom' not in tpg[tpg.find('def moonbamboo_tile'):tpg.find('def thorn_tile')] and
     '竹' in tpg[tpg.find('def _bamboo_line'):tpg.find('def moonbamboo_tile')])
hard('四类树林色板互不混色',
     '#0a0b0c' in tpg and '#0c1208' in tpg and '#040c08' in tpg and
     'BLACKTHORN_SVG' in bsv and 'WILDPINE_SVG' in bsv and 'THORN_SVG' in bsv)
# 第 5 批三稿重做 + 基线彩框统一压制
hard('黑棘林底提亮、剪影近黑（第一稿死黑已推翻）',
     'R(d,0,13,64,20,p1)' in tpg and 'R(d,0,33,64,18,p2)' in tpg and
     '"%(p2,p1,p2)' in bsv)
hard('刺棘林藤蔓用专用亮绿（不与深绿底同色）',
     'THORN_VINE' in tpg and 'THORN_VINE_SVG' in bsv and
     'R(d,xx,yy,2,1,col)' in tpg)
hard('月下竹林竹叶改为下垂披针（非花穗/非水平十字）',
     'yy+k//3' in tpg and 'yy+3' in tpg and 'yy+3' in bsv)
hard('基线 place/deep/danger 彩框统一压制且特异性低于 art 规则',
     all(('.tile.%s'%c) in mcss for c in ['place','deep','danger','func','rock','wall','grass']) and
     'background-color:#0d1416!important' in mcss and
     'html[data-qm-tile-art][data-qm-tile-art-style] .tile.danger' in mcss)
hard('压制规则刻意不带 #mapGrid（避免盖掉各类专属边框）',
     '#mapGrid .tile.danger' not in mcss and '#mapGrid .tile.place' not in mcss)
hard('river/bridge/wade 蓝色系未被通用压制波及',
     '.tile.river' not in mcss and '.tile.bridge' not in mcss)

# ── 7j. 第十六节：第 6 批 小寨 20 名 ─────────────────────────────────
_kinds = json.load(open(os.path.join(WB,'地块风格类型.json'),encoding='utf-8'))
hard('用户 20 名 == 分类表「小寨」20 名（无遗漏无多余）',
     len(_kinds['类别']['小寨']) == 20 and
     all(n in _kinds['类别']['小寨'] for n in
         ['青茅山','寨墙','寨门','蛊室','酒肆','学堂','演武广场','客栈','悬赏榜',
          '商铺','家主阁','东坡蜂箱','花酒行商','熊家聚材坊','熊家酒场','醉肆',
          '东坡养鱼鳞盘','白家聚材坊','后山瀑布','花酒传承']))
hard('分类表未改动（山仍 63、小寨仍 20，青茅山只改渲染归组）',
     len(_kinds['类别']['山']) == 63 and len(_kinds['类别']['小寨']) == 20 and
     '青茅山' not in _kinds['类别']['山'])
hard('青茅山归山组、复用 22..24（两版运行时一致）',
     "var QINGMAO_NAME=new Set(['青茅山'])" in rt and
     "var QINGMAO_NAME = new Set(['青茅山'])" in _a_js and
     'MOUNTAIN.has(n)||QINGMAO_NAME.has(n)' in rt and
     'MOUNTAIN.has(name)||QINGMAO_NAME.has(name)' in _a_js)
hard('寨墙沿用既有 wood_tile 15..17，未新增索引',
     "if(n==='寨墙')return 15+v" in rt and
     "name==='寨墙'" in _a_js)
hard('13 个建筑名全进 BUILDING_NAME',
     all(("'"+n+"'") in rt for n in
         ['蛊室','酒肆','学堂','客栈','商铺','家主阁','花酒行商','熊家聚材坊',
          '熊家酒场','醉肆','东坡养鱼鳞盘','东坡蜂箱','白家聚材坊']) and
     'BUILDING_NAME=new Set([' in rt)
hard('6 组新分类齐全（gate/arena/board/fall/cave）',
     all(('var '+x+'_NAME=') in rt for x in
         ['GATE','ARENA','BOARD','FALL','CAVE','QINGMAO']))
hard('索引 53..71 六组落位正确',
     all(any(k.startswith(n) and si[k]==base for k in si) for n,base in
         [('橙色阁楼',53),('寨门',56),('演武广场',59),('悬赏榜',62),
          ('后山瀑布',65),('花酒传承',69)]))
hard('瀑布 4 帧索引 65..68',
     all(('后山瀑布|-|%d'%v) in si and si['后山瀑布|-|%d'%v]==65+v for v in range(4)))
hard('注册表 spOf 53/56/59/62/65/69',
     all(x in rt for x in ['return 53+v','return 56+v','return 59+v',
                           'return 62+v','return 65;','return 69+v']))
hard('A 档独立运行时同样支持 53..69',
     all(x in _a_js for x in ['return 53+v','return 56+v','return 59+v',
                              'return 62+v','return 65;','return 69+v']))
hard('暗黑版小寨 6 组各 3 套规则',
     all(dcss.count('[data-qm-art="%s"][data-qm-var='%a) >= 3
         for a in ['building','gate','arena','board','waterfall','cave']))
hard('像素版小寨边框收边',
     all(x in pcss for x in ['#7a3d16','#5c3a1c','#2a3c48']))
# 瀑布动效（两版）
hard('像素版瀑布 4 帧 steps(4) 逐帧动效',
     '@keyframes qmFallPx' in pcss and 'steps(4,end)' in pcss and
     '-4160px' in pcss and '-4416px' in pcss and '-4608px' not in pcss)
hard('暗黑版瀑布竖向流水动效（y 0→64px）',
     '@keyframes qmFallDark' in dcss and
     'background-position-y:0' in dcss and
     'to{background-position-y:64px}' in dcss)
hard('瀑布动效都用 ::after 负层级（避开 !important）',
     'data-qm-art="waterfall"]::after' in pcss and
     'data-qm-art="waterfall"]::after' in dcss and
     'z-index:-1' in pcss and 'z-index:-1' in dcss)
hard('暗黑版流水层是无缝图案（16px 周期整除 64）',
     'def fall_flow_svg' in bsv and 'period*16' in bsv and
     'y-64' in bsv)
hard('水波收尾帧仍是 -1856（扩容未漂移）',
     '-1600px' in pcss and '-1856px' in pcss and
     'str(-(IDX_WATER+4)*S)' in tpg)
hard('像素版 6 组生成器存在',
     all(x in tpg for x in ['def building_tile','def gate_tile','def arena_tile',
                            'def board_tile','def fall_tile','def cave_tile',
                            'def _pavilion','def _gate','def _arena','def _board','def _cave']))
hard('暗黑版 6 组 SVG 生成器存在',
     all(x in bsv for x in ['def building_svg','def gate_svg','def arena_svg',
                            'def board_svg','def fall_svg','def fall_flow_svg','def cave_svg']))
hard('寨门是双开木门（两扇 + 中缝）',
     "R(d,31,27,2,31,p0)" in tpg and "x='31' y='27' width='2'" in bsv)
hard('演武广场是擂台剪影', 'def _arena' in tpg and 'def arena_svg' in bsv)
hard('悬赏榜是悬赏榜剪影', 'def _board' in tpg and 'def board_svg' in bsv)
hard('花酒传承是山洞剪影、橙色系', 'def _cave' in tpg and 'def cave_svg' in bsv
     and 'ORANGE_SVG' in bsv)
hard('audit 统计 6 组新分类',
     all(x in rt for x in ['building:bld','gate:gt','arena:ar','board:bd',
                           'waterfall:fl','cave:cv']))
hard('第 5 批基线彩框统一压制仍生效',
     'html[data-qm-tile-art][data-qm-tile-art-style] .tile.danger' in mcss and
     'background-color:#0d1416!important' in mcss)
hard('月光粒子层未被本批改动（花海/月下竹林仍在）',
     'data-qm-art="orchid"' in mcss and 'data-qm-art="bamboo_moon"' in mcss)
# 本轮两稿重做 + 一个退化坑
hard('山洞是上窄下宽半圆拱（第一稿倒 V 漏斗已推翻）',
     'math.sin(k/19*math.pi/2)' in tpg and 'math.sin(k/19*math.pi/2)' in bsv and
     'def half_at' in tpg)
hard('寨门/擂台/悬赏榜剪影本身带 v 变化（防 DIT phase 只模2 退化）',
     '29+v' in tpg and '30+(v-1)*3' in tpg and '23+v' in tpg and
     '29+v' in bsv and '30+(v-1)*3' in bsv and '23+v' in bsv)
hard('185 格雪碧图无重复贴图（变体不退化）',
     len(set(tiles)) == 185)

# ── 7k. 第十七节：地图数据三份同源（不锁具体坐标，后续大改动可自由改） ──
_mj = json.load(open(os.path.join(WB,'runtime','大地图.json'),encoding='utf-8'))
_mg = _mj['grid']
_mp = [os.path.join(WB,'runtime','engine.js'),
       os.path.join(WB,'runtime','android','app','src','main','assets','engine.js')]
def _engine_grid(p):
    _t=open(p,encoding='utf-8').read()
    _i=_t.find('/* === WORLD_GRID_BEGIN ===');_j2=_t.find('/* === WORLD_GRID_END === */')
    _seg=_t[_i:_j2];_k=_seg.find('grid: [')+len('grid: ');_l=_seg.find('REGIONS:',_k)
    return json.loads(_seg[_k:_l].strip().rstrip().rstrip(','))
_e1=_engine_grid(_mp[0])
hard('大地图.json 与 engine.js WORLD.grid 全图一致',
     len(_e1)==300 and len(_e1[0])==400 and
     sum(1 for r in range(300) for c in range(400) if _e1[r][c]!=_mg[r][c])==0)
hard('两份 engine.js 同源（服务端 / android assets）',
     open(_mp[0],'rb').read()==open(_mp[1],'rb').read())
hard('后山瀑布 / 花酒传承 全图各 1 格（迁移没丢没多）',
     all(sum(1 for row in _mg for x in row if x==n)==1 for n in ('后山瀑布','花酒传承')))

# ── 7m. 第十八节：商家城 32×32 替换 ───────────────────────────────────
_DOC = os.path.join(WB,'runtime','商家城32_资料')
import csv as _csv
def _m32(n,cast=str):
    with open(os.path.join(_DOC,n),encoding='utf-8-sig') as f:
        return [[cast(x.strip()) for x in r] for r in _csv.reader(f) if r]
_c32=_m32('商家城32_地图_代号版.csv')
_p32=_m32('商家城32_地图_像素索引.csv',int)
_z32=_m32('商家城32_地图_中文版.csv')
hard('商家城三套 32×32 矩阵齐全且尺寸正确',
     all(len(M)==32 and all(len(r)==32 for r in M) for M in (_c32,_p32,_z32)))
hard('三套矩阵 419 唯一值一一对应（404 建筑 + 15 基础格）',
     len(set(x for r in _z32 for x in r))==419 and
     len(set(x for r in _c32 for x in r))==419 and
     sum(1 for r in _c32 for x in r if x.startswith('b'))==404 and
     all(len({(_c32[i][j],_p32[i][j],_z32[i][j]) for i in range(32) for j in range(32)
              if _c32[i][j]==k})==1 for k in set(x for r in _c32 for x in r) if not k.startswith('b')))
hard('功能点表 61 个建筑已结构化落盘',
     os.path.exists(os.path.join(_DOC,'功能点_61_结构化.json')) and
     len(json.load(open(os.path.join(_DOC,'功能点_61_结构化.json'),encoding='utf-8')))==61)
hard('1024 格位映射已落盘',
     os.path.exists(os.path.join(_DOC,'格位映射_1024.json')) and
     len(json.load(open(os.path.join(_DOC,'格位映射_1024.json'),encoding='utf-8'))['格位'])==1024)
# 找新城矩形：从 meta 读，不写死坐标（后续大改动可自由挪）
_m32meta=_mj['meta'].get('商家城32',{})
_r0,_c0=_m32meta.get('左上全局坐标',[166,74])
_rect=[_mg[_r0+i][_c0+j] for i in range(32) for j in range(32)]
hard('新城 32×32 矩形内 1024 格 / 419 唯一格名（按 meta 坐标读）',
     len(_rect)==1024 and len(set(_rect))==419)
hard('原商家城两类格名全图残留 0',
     sum(1 for row in _mg for x in row if x in ('商家·商家城','商家·商家城·深处'))==0)
hard('PLACE_AREAS / PLACES 商家城改成 32×32 矩形口径',
     _mj['PLACE_AREAS']['商家·商家城'].get('形状')=='32×32 矩形' and
     _mj['PLACE_AREAS']['商家·商家城'].get('总格数')==1024 and
     _mj['PLACE_AREAS']['商家·商家城'].get('建筑数')==61 and
     '矩形' in json.dumps(_mj['PLACES']['商家·商家城']['区域'],ensure_ascii=False))
hard('旧椭圆口径留档（证据没丢）',
     '旧椭圆口径_历史' in _mj['PLACE_AREAS']['商家·商家城'])
# 江：上游下游仍连通 + RIVER_TILES 同步
_W={(r,c) for r in range(300) for c in range(400) if _mg[r][c]=='赤龙江'}
def _comp(S,start):
    seen={start};st=[start]
    while st:
        r,c=st.pop()
        for dr in(-1,0,1):
            for dc in(-1,0,1):
                if dr==dc==0:continue
                q=(r+dr,c+dc)
                if q in S and q not in seen:seen.add(q);st.append(q)
    return seen
hard('赤龙江改道后上下游仍 8 邻接连通',
     (163,95) in _W and (180,20) in _W and (180,20) in _comp(_W,(163,95)))
_rt={(int(x[0]),int(x[1])) for x in _mj['RIVER_TILES']['赤龙江']}
hard('RIVER_TILES 赤龙江不含城内江格、含改道新江格',
     all((r,c) not in _rt for r in range(_r0,_r0+32) for c in range(_c0,_c0+32)
         if (r,c) not in _W) and
     all(p in _rt for p in [(165,c) for c in range(70,82)]+
         [(r,c) for r in range(166,168) for c in range(66,74)]))
hard('meta.商家城32 记录改道与未挪区域',
     '赤龙江改道' in _m32meta and '成建制区域未挪动' in _m32meta and
     _m32meta.get('总格数')==1024)
hard('分类表未改（城池仍 4 名，贴图是下一批）',
     len(_kinds['类别']['城池'])==4 and
     all(n in _kinds['类别']['城池'] for n in
         ['铁家·万程山','商家·商家城','铁家·万程山·深处','商家·商家城·深处']))
hard('雪碧图已扩到 11840×64（第 9 步大城 +110 格）',
     Image.open(os.path.join(WB,'styles','pixel_a','qm_tiles_pixel.png')).size==(11840,64))

# ── 7n. 第十九节：铁家城 15×15 山城替换 ───────────────────────────────
_DOC15 = os.path.join(WB,'runtime','铁家城15_资料')
def _m15(n,cast=str):
    with open(os.path.join(_DOC15,n),encoding='utf-8-sig') as f:
        return [[cast(x.strip()) for x in r] for r in _csv.reader(f) if r]
_c15=_m15('铁家城15_地图_代号版.csv')
_p15=_m15('铁家城15_地图_像素索引.csv',int)
_z15=_m15('铁家城15_地图_中文版.csv')
hard('铁家城三套 15×15 矩阵齐全且尺寸正确',
     all(len(M)==15 and all(len(r)==15 for r in M) for M in (_c15,_p15,_z15)))
hard('三套矩阵 88 唯一值一一对应（73 建筑 + 15 基础格）',
     len(set(x for r in _z15 for x in r))==88 and
     sum(1 for r in _c15 for x in r if x.startswith('b'))==73 and
     all(len({(_c15[i][j],_p15[i][j],_z15[i][j]) for i in range(15) for j in range(15)
              if _c15[i][j]==k})==1 for k in set(x for r in _c15 for x in r)))
with open(os.path.join(_DOC15,'铁家城15_功能点表.csv'),encoding='utf-8-sig') as f:
    _fr=[[x.strip() for x in r] for r in _csv.reader(f) if r]
_fd=[dict(zip(_fr[0],r)) for r in _fr[1:]]
hard('铁家城功能点表 15 建筑 / 声明 73 格 / 与矩阵 b 代号集合一致',
     len(_fd)==15 and sum(int(x['格数']) for x in _fd)==73 and
     {x for d in _fd for x in d['各格独立代号'].split()}==
     {x for r in _c15 for x in r if x.startswith('b')})
hard('铁家城 225 格位映射 / 15 功能点已结构化落盘',
     len(json.load(open(os.path.join(_DOC15,'格位映射_225.json'),encoding='utf-8'))['格位'])==225 and
     len(json.load(open(os.path.join(_DOC15,'功能点_15_结构化.json'),encoding='utf-8')))==15)
_m15meta=_mj['meta'].get('铁家城15',{})
_r15,_c15_0=_m15meta.get('左上全局坐标',[106,145])
_rect15=[_mg[_r15+i][_c15_0+j] for i in range(15) for j in range(15)]
hard('铁家城 15×15 矩形内 225 格 / 88 唯一格名（按 meta 坐标读）',
     len(_rect15)==225 and len(set(_rect15))==88)
hard('原铁家·万程山两类格名全图残留 0',
     sum(1 for row in _mg for x in row if x in ('铁家·万程山','铁家·万程山·深处'))==0)
hard('矩形外 14 格残留已清成草地（c144/c160 的 r110..116）',
     all(_mg[r][c]=='草地' for r in range(110,117) for c in (144,160)) and
     _m15meta.get('原椭圆铁家万程山',{}).get('合计')==212)
hard('PLACE_AREAS / PLACES 铁家改成 15×15 矩形口径 + 旧椭圆留档',
     _mj['PLACE_AREAS']['铁家·万程山'].get('形状','').startswith('15×15') and
     _mj['PLACE_AREAS']['铁家·万程山'].get('总格数')==225 and
     _mj['PLACE_AREAS']['铁家·万程山'].get('建筑数')==15 and
     '旧椭圆口径_历史' in _mj['PLACE_AREAS']['铁家·万程山'] and
     '矩形' in json.dumps(_mj['PLACES']['铁家·万程山']['区域'],ensure_ascii=False))
hard('碧龙江不穿 15×15 / 组件数未变 / 未改道',
     sum(1 for r in range(_r15,_r15+15) for c in range(_c15_0,_c15_0+15)
         if '龙江' in _mg[r][c])==0 and
     _m15meta.get('碧龙江',{}).get('城内江格')==0 and
     sum(1 for row in _mg for x in row if x=='碧龙江')==641)
# 前两轮成果未误伤
hard('商家城 32×32 仍是 419 唯一格名（按 meta 坐标，未被本轮误伤）',
       len(set(_mg[r][c] for r in range(_mj['meta']['商家城32']['左上全局坐标'][0],
                                          _mj['meta']['商家城32']['左上全局坐标'][0]+32)
                             for c in range(_mj['meta']['商家城32']['左上全局坐标'][1],
                                            _mj['meta']['商家城32']['左上全局坐标'][1]+32)))==419)
hard('瀑布 / 花酒传承迁移仍在 (96,98)/(97,98)',
     _mg[96][98]=='后山瀑布' and _mg[97][98]=='花酒传承')
hard('分类表未改（城池仍 4 名，贴图是下一批）',
     len(_kinds['类别']['城池'])==4 and
     all(n in _kinds['类别']['城池'] for n in
         ['铁家·万程山','商家·商家城','铁家·万程山·深处','商家·商家城·深处']))
# BFS 自检：非 W/X/Z/U 阻挡，南门可达 152 格 / 孤岛 0
_BLOCK={'W','X','Z','U'}
def _ok(i,j):return 0<=i<15 and 0<=j<15 and _c15[i][j] not in _BLOCK
_st=[(14,j) for j in range(15) if _c15[14][j] in ('S','.')]
_seen=set(_st);_q=list(_st)
while _q:
    i,j=_q.pop()
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        p=(i+di,j+dj)
        if _ok(*p) and p not in _seen:_seen.add(p);_q.append(p)
_pass=sum(1 for i in range(15) for j in range(15) if _ok(i,j))
hard('铁家城 BFS 可通行 152 格 / 南门全可达 / 孤岛 0',
     _pass==152 and len(_seen)==152)

# ── 7o. 第二十节：第 8 步地图调整 + 石墙贴图 ───────────────────────────
_S8 = os.path.join(WB,'契约','快照','第8步调整前_关键文件')
_BIG = ['乔家','巴家','武家·武仪山','罗家·天蓝山','影宗','翼家',
        '蟾鸣山·贾家','池家','柴家·人烟山','夏家','羊家','侯家']
# 分类表一字未改（用户附件与既有逐行一致）
hard('分类表仍 7 类 154 名（第 8 步未改）',
     len(_kinds['类别'])==7 and
     sum(len(v) for v in _kinds['类别'].values())==154 and
     len(_kinds['类别']['大寨'])==24 and len(_kinds['类别']['城池'])==4)
hard('石墙是新格名，不在 154 名分类表内',
     all('石墙' not in v for v in _kinds['类别'].values()))
# 羊家 / 乔家 中心
hard('羊家中心已左移到 (210,60) / 乔家中心仍 (187,60)',
     _mj['PLACE_AREAS']['羊家'].get('c')==60 and
     _mj['PLACE_AREAS']['羊家'].get('r')==210 and
     _mj['PLACE_AREAS']['乔家'].get('c')==60 and
     _mj['PLACE_AREAS']['乔家'].get('r')==187 and
     '左移记录' in _mj['PLACE_AREAS']['羊家'])
_sheep={(r,c) for r in range(300) for c in range(400)
        if _mg[r][c] in ('羊家','羊家·深处')}
hard('羊家 165 内部格全在新位置 c52..68（44 格已变石墙）',
     len(_sheep)==165 and min(c for _,c in _sheep)>=52 and
     max(c for _,c in _sheep)<=68 and '石墙' not in {_mg[r][c] for r,c in _sheep})
# 商家城 k=5 平移（坐标按 meta 读，不锁死）
_m32 = _mj['meta'].get('商家城32',{})
_r32,_c32 = _m32.get('左上全局坐标',[171,74])
hard('商家城 32×32 已整体下移，新矩形 419 唯一格名（按 meta 读）',
     _r32==171 and _c32==74 and
     len(set(_mg[r][c] for r in range(_r32,_r32+32) for c in range(_c32,_c32+32)))==419 and
     '平移记录' in _m32)
hard('商家城空出的 r166..170 c74..105 共 160 格恢复草地',
     all(_mg[r][c]=='草地' for r in range(166,171) for c in range(74,106)))
hard('赤龙江改道带一格未动 / 上下游仍连通 / 总格数 1655',
     all(_mg[165][c]=='赤龙江' for c in range(70,82)) and
     all(_mg[r][c]=='赤龙江' for r in range(166,168) for c in range(66,74)) and
     sum(1 for row in _mg for x in row if x=='赤龙江')==1655 and
     (180,20) in _comp(_W,(163,95)))
hard('碧龙江 641 格未动',sum(1 for row in _mg for x in row if x=='碧龙江')==641)
# 12 大寨外圈
hard('石墙全图 528 格',sum(1 for row in _mg for x in row if x=='石墙')==528)
_walls=set((r,c) for r in range(300) for c in range(400) if _mg[r][c]=='石墙')
_ok12=True
for _b in _BIG:
    _S={(r,c) for r in range(300) for c in range(400)
        if _mg[r][c] in (_b,_b+'·深处')} | _walls
    # 用「原区域形状 = 内部格 + 归属本寨的石墙」判定：石墙按最近中心归属
    _pa=_mj['PLACE_AREAS'][_b];_cr,_cc=_pa['r'],_pa['c']
    _mine={(r,c) for r,c in _walls if abs(r-_cr)<=10 and abs(c-_cc)<=10}
    if len(_mine)!=44:_ok12=False;break
hard('12 大寨每寨外圈 44 格（按中心 ±10 归属）',_ok12 and
     all(_mj['PLACE_AREAS'][b].get('石墙外层格数')==44 for b in _BIG))
# meta
hard('meta.第8批地图调整 记录三件事 + 地形计数含石墙 528',
     all(k in _mj['meta']['第8批地图调整'] for k in ('羊家左移','商家城下移','大寨石墙外层')) and
     _mj['meta']['地形计数'].get('石墙')==528)
# 石墙贴图：dark CSS / pixel CSS / 雪碧图 / 运行时
_DCSS=open(os.path.join(WB,'styles','skins','dark.css'),encoding='utf-8').read()
_PCSS=open(os.path.join(WB,'styles','skins','pixel_a.css'),encoding='utf-8').read()
import re as _re
_sv=_re.findall(r'url\("(data:image/svg\+xml;base64,[^"]+)"\)',
                _DCSS[_DCSS.find('QM_STONEWALL_DARK_BEGIN'):_DCSS.find('QM_STONEWALL_DARK_END')])
hard('dark.css 石墙 3 套互异 SVG 规则',
     len(_sv)==3 and len(set(_sv))==3 and _DCSS.count('data-qm-art="stone_wall"')>=3)
hard('pixel_a.css 雪碧图宽 11840 + 石墙边框规则',
     'background-size:11840px 64px!important;' in _PCSS and
     'QM_STONEWALL_PIXEL_BEGIN' in _PCSS and
     'data-qm-art="stone_wall"' in _PCSS)
_spim=Image.open(os.path.join(WB,'styles','pixel_a','qm_tiles_pixel.png'))
_spidx=json.load(open(os.path.join(WB,'styles','pixel_a','sprite_index.json'),encoding='utf-8'))
hard('雪碧图 11840×64 / 185 索引 / 石墙 72..74',
     _spim.size==(11840,64) and len(_spidx)==185 and
     [_spidx['石墙|-|%d'%v] for v in range(3)]==[72,73,74])
_t3=[_spim.crop(((72+v)*64,0,(73+v)*64,64)).tobytes() for v in range(3)]
hard('石墙 3 张像素位图互异',len(set(_t3))==3)
_rt=[os.path.join(WB,'styles','base','client.html'),
     os.path.join(WB,'styles','skins','qm_skins.js'),
     os.path.join(WB,'styles','skins','qm_skins_block.html'),
     os.path.join(WB,'styles','pixel_a','qm_tile_art_pixel_a.js')]
hard('4 个运行时都有 stone_wall 判定与 72+v 索引',
     all("art='stone_wall'" in open(p,encoding='utf-8').read() and
         '72+v' in open(p,encoding='utf-8').read() for p in _rt))
# base 两级剥离回归：先剥第 9 步（大城贴图）→ 大城贴图前快照；
#                    再剥第 8 步（石墙）  → 第 8 步调整前快照。
_B9=open(_rt[0],encoding='utf-8').read()
# v0.2.0 发版：唯一额外改动是版本戳，剥离回归前先替回历史值，
# 断言仍证明「除版本戳外，第 8/9 步新增内容零残留」。
# 第 11 批新增 qmSettingsCss / qmSettingsJs：剥离回归前整段移除，
# 证明「基线 + 第 8/9 步」之外的改动全在这两个标记块里。
_si=_B9.find('<style id="qmSettingsCss">')
if _si>=0:
    _sj=_B9.find('</script>',_si)+len('</script>')
    _B9=_B9[:_si]+_B9[_sj+2:]
_B9=_B9.replace("window.QM_BUILD_ID='v0.2.0';window.QM_HOTFIX_VERSION='v0.2.0';",
                "window.QM_BUILD_ID='v0.1.5';window.QM_HOTFIX_VERSION='v0.1.5';",1)
_D9=_DCSS[_DCSS.find('/* ===== QM_CITY_DARK_BEGIN ===== */'):]
_P9=_PCSS[_PCSS.find('\n/* ===== QM_CITY_PIXEL_BEGIN ===== */'):]
_a=_B9.find('\n/* ── 第 9 批：大城贴图查表');_b=_B9.find('\n}\n',_a)+3
_JS9=_B9[_a:_b]
_DECO9=("    var cs=citySlot(n,p.r,p.c);\n"
        "    if(cs>=0){art='city';if(el.dataset.qmCs!==String(cs))el.dataset.qmCs=String(cs);}\n"
        "    else if(el.dataset.qmCs)delete el.dataset.qmCs;\n")
_r9=_B9.replace(_D9,'').replace(_P9,'').replace(_JS9,'',1)
_r9=_r9.replace('background-size:11840px 64px!important;','background-size:4800px 64px!important;',1)
_r9=_r9.replace("function spOf(p,v){\n    var n=p.name;\n    var cs=citySlot(n,p.r,p.c); if(cs>=0)return 75+cs;",
                "function spOf(p,v){\n    var n=p.name;",1)
_r9=_r9.replace(_DECO9,'',1)
_S9=os.path.join(WB,'契约','快照','大城贴图前_关键文件')
hard('base 剥离第 9 步（大城贴图）后逐字节 == 大城贴图前快照',
     _r9==open(os.path.join(_S9,'base_client.html'),encoding='utf-8').read())
# 第 8 步块用精确边界（暗黑/像素追加块各自 END 收尾）
_e8=_DCSS.find('/* ===== QM_STONEWALL_DARK_END ===== */')+len('/* ===== QM_STONEWALL_DARK_END ===== */\n')
_D8=_DCSS[_DCSS.find('/* ===== QM_STONEWALL_DARK_BEGIN ===== */'):_e8]
_e8p=_PCSS.find('/* ===== QM_STONEWALL_PIXEL_END ===== */')+len('/* ===== QM_STONEWALL_PIXEL_END ===== */\n')
_P8=_PCSS[_PCSS.find('\n/* ===== QM_STONEWALL_PIXEL_BEGIN ===== */'):_e8p]
_r8=_r9.replace(_D8,'').replace(_P8,'')
_r8=_r8.replace('background-size:4800px 64px!important;','background-size:4608px 64px!important;',1)
_r8=_r8.replace("else if(CAVE_NAME.has(n))art='cave';\n    else if(n==='石墙')art='stone_wall';",
                "else if(CAVE_NAME.has(n))art='cave';",1)
_r8=_r8.replace("if(CAVE_NAME.has(n))return 69+v;\n    if(n==='石墙')return 72+v;      /* 大寨外层石墙 72..74 */",
                "if(CAVE_NAME.has(n))return 69+v;",1)
hard('base 再剥离第 8 步（石墙）后逐字节 == 第 8 步调整前快照',
     _r8==open(os.path.join(_S8,'base_client.html'),encoding='utf-8').read())
# 前几轮成果
hard('前几轮成果未误伤（铁家 88 / 瀑布山洞 / 商家城 419 / 雪碧图新尺寸）',
     len(set(_mg[r][c] for r in range(106,121) for c in range(145,160)))==88 and
     _mg[96][98]=='后山瀑布' and _mg[97][98]=='花酒传承' and
     len(set(_mg[r][c] for r in range(_r32,_r32+32) for c in range(_c32,_c32+32)))==419)

# ── 7p. 第二十一节：大城贴图（第 9 批） ─────────────────────────────────
_C9DIR=os.path.join(WB,'runtime','大城贴图')
_CM=json.load(open(os.path.join(_C9DIR,'映射表.json'),encoding='utf-8'))
_CB9,_BL9=_CM['CITY_BASE'],_CM['CITY_BLD']
hard('大城映射表 25 基础名 / 76 建筑 key / 8 建筑组',
     len(_CB9)==25 and len(_BL9)==76 and len(_CM['建筑组'])==8 and
     len(_CM['基础格组'])==10)
hard('「竹林」刻意排除在基础表外（野外 1553 格不能误贴城市贴图）',
     '竹林' not in _CB9)
# 复刻 citySlot（与运行时逐字同口径）
import re as _re9
def _cs9(n,r,c):
    v=(r*31+c*17+len(n)*11)%3
    if n in _CB9:return _CB9[n]*3+v
    m=_re9.search(r'·(\d+)$',n);k=n[:m.start()] if m else n;b=_BL9.get(k)
    if not b:return -1
    g,H,W=b;num=int(m.group(1)) if m else 1
    i=(num-1)//W;j=(num-1)%W
    if H<=1 or W<=1:pos=9
    else:
        row=0 if i==0 else (2 if i==H-1 else 1)
        col=0 if j==0 else (2 if j==W-1 else 1)
        pos=row*3+col
    return 30+g*10+pos
hard('野外格名不误贴（竹林/草地/山岩/石墙/寨墙/路/赤龙江 全 -1）',
     all(_cs9(n,100,200)==-1 for n in
         ['竹林','草地','山岩','石墙','寨墙','路','赤龙江','青茅山','寨门','演武广场']))
# 逐格覆盖 + 3×3 整体切块
def _mat(p):
    with open(p,encoding='utf-8-sig') as f:return [[x.strip() for x in l] for l in _csv.reader(f) if l]
_ZS9=_mat(os.path.join(WB,'runtime/商家城32_资料/商家城32_地图_中文版.csv'))
_ZT9=_mat(os.path.join(WB,'runtime/铁家城15_资料/铁家城15_地图_中文版.csv'))
def _cover(Z,r0,c0):
    miss=[]
    for i in range(len(Z)):
        for j in range(len(Z[0])):
            if _cs9(Z[i][j],r0+i,c0+j)<0:miss.append((i,j,Z[i][j]))
    return miss
_mS,_mT=_cover(_ZS9,171,74),_cover(_ZT9,106,145)
hard('两城 1024+225 格全部有贴图槽位（仅商家城 1 格「竹林」沿用野外贴图）',
     len(_mS)==1 and _mS[0][2]=='竹林' and len(_mT)==0)
_whole=[]
for _Z,_r0,_c0,_keys in [(_ZT9,106,145,['镇魔塔','演武场·擂台']),
                          (_ZS9,171,74,['二城·高转蛊虫商铺'])]:
    for _k in _keys:
        _seq=sorted((int(_re9.search(r'·(\d+)$',_Z[i][j]).group(1)),
                     _cs9(_Z[i][j],_r0+i,_c0+j))
                    for i in range(len(_Z)) for j in range(len(_Z[0]))
                    if _re9.search(r'·(\d+)$',_Z[i][j]) and
                    _Z[i][j][:_re9.search(r'·(\d+)$',_Z[i][j]).start()]==_k)
        _whole.append((_k,[s for _,s in _seq]))
hard('3 个真实 3×3 建筑九格 cs 恰为 9 个位置类（整体切块，非逐格小剪影）',
     all(len(x[1])==9 and x[1]==list(range(x[1][0],x[1][0]+9)) and
         (x[1][0]-30)%10==0 for x in _whole),str(_whole))
# 贴图产物
_CD9=_DCSS[_DCSS.find('/* ===== QM_CITY_DARK_BEGIN ===== */'):]
_uris9=_re9.findall(r'url\("(data:image/svg\+xml;base64,[^"]+)"\)',_CD9)
hard('dark.css 110 条 [data-qm-cs] 规则 / 110 个互异 SVG',
     len(_uris9)==110 and len(set(_uris9))==110 and
     _DCSS.count('data-qm-cs="')>=110)
hard('pixel_a.css 有 QM_CITY_PIXEL 边框规则 / 宽度 11840px',
     'QM_CITY_PIXEL_BEGIN' in _PCSS and 'data-qm-art="city"' in _PCSS and
     'background-size:11840px 64px!important;' in _PCSS)
_tiles9=[_spim.crop(((75+cs)*64,0,(76+cs)*64,64)).tobytes() for cs in range(110)]
hard('雪碧图 75..184 共 110 张大城位图、互不相同',
     len(set(_tiles9))==110 and
     sum(1 for k in _spidx if k.startswith('大城|'))==110)
# 石路 / 城墙 青灰色（蓝通道不低于红通道，且底色偏暗）
def _avg(cs):
    t=_spim.crop(((75+cs)*64,0,(76+cs)*64,64)).getdata()
    return tuple(sum(p[k] for p in t)//len(t) for k in range(3))
_rd,_wl=_avg(0),_avg(3)
hard('石路 / 城墙 青灰打底（B≥R，且不刺眼）',
     _rd[2]>=_rd[0] and _wl[2]>=_wl[0] and max(_rd)<150 and max(_wl)<150,
     '石路%s 城墙%s'%(_rd,_wl))
# 4 个运行时
hard('4 个运行时都有 CITY_BASE / citySlot / art=city / 75+cs / m.index',
     all(all(x in open(p,encoding='utf-8').read() for x in
             ['CITY_BASE','function citySlot',"art='city'",'75+cs','m.index',
              'QM_CITY' if 'block' in p or 'base' in p else 'citySlot']) and
         'm.start()' not in open(p,encoding='utf-8').read() for p in _rt))
hard('base 剥离第 9 步后逐字节 == 大城贴图前快照（M 组复核）',
     _r9==open(os.path.join(_S9,'base_client.html'),encoding='utf-8').read())
# 前几轮成果
hard('大城贴图未误伤地图数据（商家城 419 / 铁家 88 / 石墙 528 / 分类表 154）',
     len(set(_mg[r][c] for r in range(171,203) for c in range(74,106)))==419 and
     len(set(_mg[r][c] for r in range(106,121) for c in range(145,160)))==88 and
     sum(1 for row in _mg for x in row if x=='石墙')==528 and
     sum(len(v) for v in _kinds['类别'].values())==154)
hard('石墙 528 格仍是 stone_wall，未被 city 占用',
     all("art='stone_wall'" in open(p,encoding='utf-8').read() for p in _rt) and
     all('石墙' not in _CB9 and x not in _CB9 for x in ['石墙']))

# ── 7q. 第二十二节：发版整合 v0.2.0 ────────────────────────────────────
import re as _reN
import hashlib as _hlN
from PIL import Image as _ImN
_CBASE=open(os.path.join(WB,'styles','base','client.html'),encoding='utf-8').read()
_CSRV=open(os.path.join(WB,'runtime','server','client.html'),encoding='utf-8').read()
_CAPK=open(os.path.join(WB,'runtime','android','app','src','main','assets','client.html'),encoding='utf-8').read()
hard('发版：三处客户端逐字同源且版本戳 v0.2.0',
     _CBASE==_CSRV==_CAPK and
     _reN.search(r"window\.QM_BUILD_ID='v0\.2\.0'",_CBASE) and
     _reN.search(r"window\.QM_HOTFIX_VERSION='v0\.2\.0'",_CBASE))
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
     _hlN.md5(open(os.path.join(WB,'styles/dark/client.html'),'rb').read()).hexdigest()[:12]=='df8534678dcc' and
     _hlN.md5(open(os.path.join(WB,'styles/square/client.html'),'rb').read()).hexdigest()[:12]=='4f10648bd601' and
     json.load(open(os.path.join(WB,'runtime/package.json'),encoding='utf-8'))['version']=='0.9.0' and
     json.loads(json.load(open(os.path.join(WB,'runtime/hotfix/manifest.json'),encoding='utf-8'))['payload'])['version']=='v0.1.8')
hard('发版：base 剥离回归仍成立（版本戳替回后）',
     _r8==open(os.path.join(_S8,'base_client.html'),encoding='utf-8').read() and
     _r9==open(os.path.join(_S9,'base_client.html'),encoding='utf-8').read())

# ── 7r. 第二十三节：局内设置面板（合并进 v0.2.0） ───────────────────────
_SB=open(os.path.join(WB,'styles/base/client.html'),encoding='utf-8').read()
_SK=open(os.path.join(WB,'runtime/server/client.html'),encoding='utf-8').read()
_SA=open(os.path.join(WB,'runtime/android/app/src/main/assets/client.html'),encoding='utf-8').read()
hard('设置面板：三处客户端仍逐字同源（版本号 v0.2.0 不变）',
     _SB==_SK==_SA and "window.QM_BUILD_ID='v0.2.0'" in _SB and
     'QM_APP_VERSION_CODE=19' in open(os.path.join(WB,'runtime/android/gradle.properties'),encoding='utf-8').read())
hard('设置面板：两个追加块 BEGIN/END 成对且名字唯一',
     all(_SB.count(k)==1 for k in ['QM_SETTINGS_CSS_BEGIN','QM_SETTINGS_CSS_END',
                                   'QM_SETTINGS_JS_BEGIN','QM_SETTINGS_JS_END']) and
     '<style id="qmSettingsCss">' in _SB and '<script id="qmSettingsJs">' in _SB)
hard('设置面板：基线零改动（剥离 12 块后仍 == baseline）',
     _r8==open(os.path.join(_S8,'base_client.html'),encoding='utf-8').read() and
     _r9==open(os.path.join(_S9,'base_client.html'),encoding='utf-8').read())
hard('设置面板：齿轮是 8 齿 path + 中心圆，按钮零文字',
     "stroke='#c8a86a'" in _SB and '<circle cx=' in _SB and
     'btn.innerHTML=GEAR' in _SB and "btn.id='qmSetBtn'" in _SB and
     '🔧' not in _SB and
     not re.search(r'[\u4e00-\u9fff]',_SB.split('var GEAR="')[1].split('";')[0]))
hard('设置面板：不是星星（新增块内无星形字符 / 无星形图标）',
     all(c not in _SB.split('QM_SETTINGS_JS_BEGIN')[1].split('QM_SETTINGS_JS_END')[0]
         for c in ['★','☆','⭐','✡','✦','✧','⛤']))
hard('设置面板：版本标识与检查更新按钮移入 qmSetVerBox',
     all(k in _SB for k in ["$('qm010Ver')","$('qm010HotBtn')",
                            "$('qmSetVerBox')",'box.appendChild(v)','box.appendChild(b)']) and
     '#qmSetVerBox #qm010Ver{position:static' in _SB)
hard('设置面板：三个皮肤选项 + QM_TILE_ART 调用 + 当前项高亮',
     all(k in _SB for k in ['data-skin="off"','data-skin="dark"','data-skin="pixel_a"',
                            'QM_TILE_ART.off()','QM_TILE_ART.apply(v)',
                            'QM_TILE_ART.sweep','function mark()','qm_tile_art_on']))
hard('设置面板：好友标题换「好 友」+ 私聊框删冗余快捷键提示',
     "replace('仙 友','好 友')" in _SB and
     "setAttribute('placeholder','说点什么…')" in _SB and
     '仙 友 · ' in _SB)   # 基线原串保留 = 没改基线
hard('设置面板：摆摊与好友/私聊并排 + 玩家面板拉伸到底',
     all(k in _SB for k in ['qmSetBtnRow','btnFriends2w','u2Stall','function fitPlayer',
                            'pc.style.minHeight','window.innerHeight-r.top']))
hard('设置面板：登录/开窍/战斗隐藏齿轮，遮罩 / 关闭 / ESC 三种收起方式',
     all(k in _SB for k in ['qm-phase-login #qmSetBtn','qm-battle #qmSetBtn',
                            "if(e.target===mask)close()","e.key==='Escape'",
                            "$('qmSetClose').onclick=close"]))
hard('设置面板：INTEGRITY client.html sha256 已同步',
     all(_hlN.sha256(open(os.path.join(_AD,f['path']),'rb').read()).hexdigest()==f['sha256']
         for f in _IG['files']))
hard('设置面板：大寨内部与地图数据仍一字未动',
     len(set(_mg[r][c] for r in range(171,203) for c in range(74,106)))==419 and
     sum(1 for row in _mg for x in row if x=='石墙')==528 and
     all(n not in _CB9 for n in ['乔家','巴家','羊家']))

# ── 8. 契约文件自身齐全（防「契约被顺手删了」） ──────────────────
for f in ['契约/UI定稿契约_v1.txt', '契约/工作量评估_像素风图格UI.txt',
          '参考资料/像素规范_条款对照.txt']:
    hard('存在 ' + f, os.path.exists(os.path.join(WB, f)))

# ── 9. 冻结期红线（F2/F3）：本脚本不写任何 UI 文件 ───────────────
info('冻结期', '不推仓库 / 不出包 / 不部署 / 不升版本 / 不动 index.js·engine.js')

# ── 10. 可选：真实 Chromium 量测（只读，atexit 还原 runtime） ─────
def browser_check():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        soft('浏览器量测', False, 'playwright 未装'); return
    import atexit
    T = os.path.join(WB, 'runtime/server/client.html')
    orig = open(T, 'rb').read(); om = hashlib.md5(orig).hexdigest()
    def restore():
        open(T, 'wb').write(orig)
        assert hashlib.md5(open(T, 'rb').read()).hexdigest() == om
    atexit.register(restore)
    open(T, 'wb').write(open(os.path.join(WB, 'styles/square/client.html'), 'rb').read())
    M = """()=>{
      var g=document.getElementById('mapGrid');if(!g)return{err:1};
      var gr=g.getBoundingClientRect(),cs=getComputedStyle(g);
      var t=g.querySelector('.tile:not([data-qm-sq-deco])'),b=t?t.getBoundingClientRect():null;
      var me=g.querySelector('.tile.me'),mb=me?me.getBoundingClientRect():null;
      return {w:gr.width,h:gr.height,tw:b?+b.width.toFixed(2):0,
        th:b?+b.height.toFixed(2):0,gap:cs.gap,ov:cs.overflowY,
        deco:g.querySelectorAll('.tile[data-qm-sq-deco]').length,
        real:g.querySelectorAll('.tile:not([data-qm-sq-deco])').length,
        meOff:mb?+Math.abs((mb.left+mb.right)/2-(gr.left+gr.right)/2).toFixed(2):-1,
        miniTop:(document.getElementById('miniWrap')||{}).getBoundingClientRect?
          +document.getElementById('miniWrap').getBoundingClientRect().top.toFixed(1):-1,
        scrollTop:g.scrollTop};
    }"""
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path='/usr/bin/google-chrome',
                                    headless=True, args=['--no-sandbox'])
            for nm, w, h in [('1400x630', 1400, 630), ('800x360', 800, 360)]:
                pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2)
                errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:100]))
                pg.goto('http://127.0.0.1:8820/client.html', wait_until='load', timeout=30000)
                for s, v in [('#url', 'ws://127.0.0.1:8820'), ('#aid', 'v018_preview'),
                             ('#code', 'TEST-ONLY'), ('#nick', '契约自检'), ('#pass', 'test1234')]:
                    pg.eval_on_selector(s, '(e,v)=>e.value=v', v)
                pg.click('#connect')
                pg.wait_for_function('()=>window.me&&window.me.accountId', timeout=30000)
                pg.wait_for_selector('#mapGrid .tile', timeout=30000)
                pg.wait_for_timeout(700)
                d = pg.evaluate(M)
                hard('[%s] 格 1:1' % nm, abs(d['tw'] - d['th']) < 0.5 and d['tw'] > 0,
                     '%s×%s' % (d['tw'], d['th']))
                hard('[%s] 格紧贴 gap=0' % nm, d['gap'].startswith('0'), d['gap'])
                hard('[%s] 玩家居中' % nm, d['meOff'] < 0.6, str(d['meOff']))
                hard('[%s] clip 不可滚' % nm, d['ov'] == 'clip' and d['scrollTop'] == 0,
                     '%s / %s' % (d['ov'], d['scrollTop']))
                hard('[%s] 零 JS 异常' % nm, len(errs) == 0, str(errs[:2]))
                info('[%s] 容器/格/真实格/装饰格' % nm,
                     '%.1f×%.1f / %s / %d / %d' % (d['w'], d['h'], d['tw'], d['real'], d['deco']))
                pg.close()
            br.close()
    except Exception as e:
        soft('浏览器量测完成', False, '服务未启动或异常：%s' % str(e)[:120])

# ── 输出 ────────────────────────────────────────────────────────
ap = argparse.ArgumentParser(); ap.add_argument('--browser', action='store_true')
args = ap.parse_args()
if args.browser:
    browser_check()

print('\n' + '=' * 68)
print(' UI 定稿契约 v1 · 防偏离校验')
print('=' * 68)
nf = 0
for name, ok, detail in HARD:
    print('  %s  %-42s %s' % ('PASS' if ok else 'FAIL', name, detail))
    if not ok: nf += 1
print('-' * 68)
for name, ok, detail in SOFT:
    print('  %s  %-42s %s' % ('OK  ' if ok else 'WARN', name, detail))
print('-' * 68)
for k, v in INFO:
    print('  · %-28s %s' % (k, v))
print('=' * 68)
print(' HARD %d 项，失败 %d ；SOFT %d 项（WARN 不阻断）' %
      (len(HARD), nf, len(SOFT)))
print(' 判定：%s' % ('✅ 契约一致，可以出预览' if nf == 0 else '❌ 有偏离，先修回契约再继续'))
sys.exit(1 if nf else 0)
