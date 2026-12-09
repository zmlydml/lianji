# -*- coding: utf-8 -*-
"""
A 档 · 严格按《像素风地图生成与融合规范》落地（用户 2026-12-08 拍板）
================================================================================
与 0.5/dark-pixel 的区别（那一版是内联 SVG，48×24，2:1）：
  · **真 64×64 像素位图 PNG**，1:1，PIL 逐整数像素绘制，零抗锯齿、零缩放插值
  · 有限 5 级色板（沿用 tile_art_pixel.py PALETTES），最亮 ~104/255，暗黑不亮
  · image-rendering:pixelated 现在才真正生效（DPR=2 手机放大 2 倍仍是硬边）
  · 22 张拼 1 张雪碧图 1408×64，单文件、只加 1 个热更 FILES 条目
  · 模块四「代码叠加融合法」：
      步骤1 全图铺暗黑草地底（未知格名兜底）
      步骤2 路类用 60×60 内嵌石板（预烘焙在过渡格里）
      步骤3 box-shadow: inset 0 0 4px #000（CSS，统一压边）
      步骤4 边缘 1~2px 杂草/碎石 + dither 过渡（预烘焙在每张贴图四周）
  · 4 张边缘过渡单格：草→路 / 路→草 / 草→木墙 / 竹林→草
  · 18 套独立变体 + (r*31+c*17+len*11)%3 确定性混铺，同一格永不闪

本文件是**生成器**，产物落在 styles/pixel_a/，不注入任何定稿 client.html。
预览时由 出真机A档预览.py 临时拼装，atexit 还原 runtime。
"""
import os, json, hashlib
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'styles', 'pixel_a')
os.makedirs(OUT, exist_ok=True)
S = 64                      # 单格边长（像素）
# 18 贴图 + 4 过渡 + 3 深棕山 + 4 帧水波 + 3 黄棕路 + 3 灰白白骨原
# + 3 棕绿草甸 + 3 月兰花海（第 4 批）
# + 3 黑棘林 + 3 野松林 + 3 月下竹林 + 3 刺棘林（第 5 批）
# + 3 橙色阁楼 + 3 寨门 + 3 擂台 + 3 悬赏榜 + 4 帧瀑布 + 3 山洞（第 6 批）
N_SPRITE = 72
SHEET_W = S * N_SPRITE     # 4608
IDX_MOUNTAIN = 22           # 22..24
IDX_WATER = 25              # 25..28（4 帧，steps(4) 逐帧动效）
IDX_ROAD = 29               # 29..31（黄棕 + 石子）
IDX_BONE = 32               # 32..34（灰白 + 白骨/骷髅）
IDX_MEADOW = 35             # 35..37（棕绿草甸，草更密）
IDX_ORCHID = 38             # 38..40（黑底浅蓝兰花剪影 + 月光粒子层）
IDX_BLACKTHORN = 41         # 41..43（黑灰 + 枯棘树剪影）
IDX_WILDPINE  = 44          # 44..46（绿棕 + 松树点缀）
IDX_MOONBAMBOO = 47         # 47..49（黑底 + 蓝色竹剪影 + 复用月光粒子）
IDX_THORN = 50              # 50..52（深绿 + 藤蔓点缀）
IDX_BUILDING = 53           # 53..55（橙色阁楼剪影，13 个功能格共用）
IDX_GATE = 56               # 56..58（寨门：双开木门）
IDX_ARENA = 59              # 59..61（演武广场：擂台剪影）
IDX_BOARD = 62              # 62..64（悬赏榜剪影）
IDX_FALL = 65               # 65..68（后山瀑布 4 帧，蓝色水流逐帧下移）
IDX_CAVE = 69               # 69..71（花酒传承：山洞剪影，橙色系）

# ── 有限暗黑色板：每类 3 套 × 5 级（p0 最暗底 → p4 极亮高光） ──────────
PALETTES = {
    'grass_light': [
        ('#0d1610','#1b2a1e','#34473a','#4d6350','#5f7460'),
        ('#0f1812','#1e2d21','#374a3d','#506654','#627767'),
        ('#0b140e','#18271b','#314437','#495f4c','#5b7159')],
    'grass_normal': [
        ('#0a120d','#17251a','#2e4234','#455c47','#566e58'),
        ('#0b140f','#1a281d','#314637','#485f4a','#59715b'),
        ('#0c130c','#1a2118','#303b29','#46513a','#576348')],
    'grass_dark': [
        ('#060c08','#121d14','#25382a','#3a5039','#496049'),
        ('#070e0b','#131f16','#283b2d','#3d533c','#4c634b'),
        ('#080d07','#141c11','#263422','#394a2f','#475a3b')],
    'bamboo': [
        ('#07120d','#14261c','#2c4736','#42604a','#52745a'),
        ('#081410','#16291f','#2f4a39','#45634d','#55775d'),
        ('#06100b','#122319','#294333','#3e5b46','#4f7057')],
    'bamboo_deep': [
        ('#040a07','#101e15','#20382a','#31503a','#3d6046'),
        ('#050c09','#122117','#233b2d','#34533d','#406349'),
        ('#040906','#0d1a12','#1d3427','#2c4a36','#385942')],
    'wood': [
        ('#0c0a07','#1e1810','#382c1d','#52402a','#665036'),
        ('#0b0906','#1c160f','#352a1b','#4f3d28','#634d34'),
        ('#0e0b08','#211911','#3b2f20','#55432c','#685238')],
    'road': (                 # 石板路：中性冷灰褐
        ('#0b0c0b','#1a1c19','#2e302b','#41443c','#51544a'),),
}

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def P(pal):
    return [rgb(x) for x in pal]

# ── 像素原语（全部整数坐标，零抗锯齿） ─────────────────────────────────
def R(d, x, y, w, h, c):
    if w <= 0 or h <= 0: return
    d.rectangle([int(x), int(y), int(x+w-1), int(y+h-1)], fill=c)

def DIT(d, x, y, w, h, c, step=2, phase=0):
    for j in range(0, h, step):
        for i in range(0, w, step):
            if ((i//step)+(j//step)+phase) % 2 == 0:
                R(d, x+i, y+j, 1, 1, c)

def ground(d, pal, v):
    """1:1 版地面：横向 5 级阶梯 + 稀疏 dither（不铺满、不糊成雪花）。"""
    p0,p1,p2,p3,p4 = pal
    R(d, 0, 0, 64, 13, p1)
    R(d, 0, 13, 64, 16, p0)
    R(d, 0, 29, 64, 15, p0)
    R(d, 0, 44, 64, 10, p1)
    R(d, 0, 54, 64, 6, p2)
    R(d, 0, 60, 64, 4, p1)
    DIT(d, 0, 3, 64, 6, p2, step=4, phase=v)
    DIT(d, 0, 36, 64, 6, p2, step=5, phase=v+1)
    DIT(d, 8+v*5, 2, 22, 1, p3, step=3, phase=1)

def grass_leaf(d, x, base, h, lean, dark, lit):
    for k in range(h):
        yy = base - k
        xx = x + round(lean * (k/max(1,h-1)))
        w = 2 if k < h-1 else 1
        c = lit if k > h-3 else dark
        R(d, xx, yy, w, 1, c)
        if w == 2: R(d, xx, yy, 1, 1, lit if k > h-2 else c)

def clump(d, cx, base, scale, dark, lit):
    for dx,h,lean in [(-4,9,-4),(0,13,1),(3,9,4),(6,7,5)]:
        grass_leaf(d, cx+dx, base, max(3, round(h*scale)),
                   round(lean*scale), dark, lit)

def rock(d, x, y, w, h, dark, lit, shade):
    R(d, x+1, y, w-2, 1, lit)
    R(d, x, y+1, w, h-2, dark)
    R(d, x+1, y+h-1, w-2, 1, shade)
    R(d, x+w-2, y+1, 1, h-2, shade)

def frame(d, pal):
    """四周 1px 暗边 + 2px dither 过渡（预烘焙边缘融合，替代跨格贴图）。"""
    p0,p1,p2,p3,p4 = pal
    R(d, 0, 0, 64, 1, p0); R(d, 0, 63, 64, 1, p0)
    R(d, 0, 0, 1, 64, p0); R(d, 63, 0, 1, 64, p0)
    DIT(d, 1, 1, 62, 2, p2, step=3, phase=0)
    DIT(d, 1, 61, 62, 2, p2, step=3, phase=1)
    DIT(d, 1, 1, 2, 62, p2, step=3, phase=1)
    DIT(d, 61, 1, 2, 62, p2, step=3, phase=0)

def grass_tile(v, key):
    pal = P(PALETTES[key][v]); p0,p1,p2,p3,p4 = pal
    im = Image.new('RGB', (S,S), p0); d = ImageDraw.Draw(im)
    ground(d, pal, v)
    dark, lit = p1, p3
    if v == 0:
        clump(d, 16, 58, 1.0, dark, lit); clump(d, 46, 58, .8, dark, lit)
        rock(d, 30, 54, 9, 5, p2, p3, p0)
        DIT(d, 5, 50, 54, 4, p2, step=4, phase=0)
    elif v == 1:
        clump(d, 21, 58, 1.3, dark, lit); clump(d, 50, 58, .7, dark, lit)
        R(d, 36, 38, 3, 14, dark); R(d, 39, 35, 3, 15, lit)
        R(d, 42, 40, 3, 12, dark); R(d, 45, 42, 2, 10, lit)
        rock(d, 54, 56, 8, 4, p2, p3, p0)
        DIT(d, 3, 6, 26, 3, p3, step=3, phase=1)
    else:
        clump(d, 8, 58, .72, dark, lit); clump(d, 30, 58, 1.05, dark, lit)
        clump(d, 54, 58, .8, dark, lit)
        DIT(d, 13, 5, 34, 4, p3, step=3, phase=v)
        for x,y in [(18,46),(41,48),(27,54)]: R(d, x, y, 4, 1, p3)
    frame(d, pal)
    return im

def cane(d, x, top, w, dark, lit, node, back=False):
    R(d, x, top, w, 64-top, dark)
    R(d, x, top, 1, 64-top, lit)
    R(d, x+w-1, top, 1, 64-top, node)
    for ny in (top+16, top+34, top+50):
        if ny < 64: R(d, x-1, ny, w+2, 1, node)

def leaves(d, cx, cy, dark, lit, flip=1):
    for dx,dy,w in [(-11,-4,4),(-6,-7,4),(-2,-9,3),(3,-5,4),(8,-2,4),(11,1,3),(-5,2,4)]:
        x = cx + dx*flip
        R(d, x, cy+dy, w, 1, lit if dx < 3 else dark)
        if w >= 4: R(d, x+flip, cy+dy+1, w-1, 1, dark)

def bamboo_tile(v, key, deep=False):
    pal = P(PALETTES[key][v]); p0,p1,p2,p3,p4 = pal
    im = Image.new('RGB', (S,S), p0); d = ImageDraw.Draw(im)
    ground(d, pal, v+(3 if deep else 0))
    node, cd, cl, ld, ll = p0, p1, p2, p2, p3
    if v == 0:
        cane(d, 8, 5, 5, cd, cl, node, True)
        cane(d, 24, 0, 5, cd, cl, node)
        cane(d, 48, 8, 5, cd, cl, node)
        leaves(d, 24, 20, ld, ll); leaves(d, 48, 27, ld, ll, -1)
    elif v == 1:
        cane(d, 13, 0, 5, cd, cl, node)
        cane(d, 36, 8, 5, cd, cl, node, True)
        cane(d, 56, 3, 5, cd, cl, node)
        leaves(d, 13, 16, ld, ll, -1); leaves(d, 56, 22, ld, ll)
        leaves(d, 36, 14, ld, ll)
    else:
        cane(d, 5, 13, 5, cd, cl, node, True)
        cane(d, 20, 3, 5, cd, cl, node)
        cane(d, 40, 0, 5, cd, cl, node)
        cane(d, 58, 16, 5, cd, cl, node, True)
        leaves(d, 20, 17, ld, ll); leaves(d, 40, 27, ld, ll, -1)
    # 断竹斜切残桩
    bx = 10+v*3
    R(d, bx, 45, 3, 18, cd); R(d, bx+3, 41, 2, 22, cd)
    R(d, bx, 41, 6, 1, p0); R(d, bx+1, 42, 4, 1, p0)
    clump(d, 30, 60, .5, ld, ll)
    R(d, 50, 58, 4, 1, p1)
    frame(d, pal)
    return im

def wood_tile(v):
    pal = P(PALETTES['wood'][v]); p0,p1,p2,p3,p4 = pal
    im = Image.new('RGB', (S,S), p1); d = ImageDraw.Draw(im)
    offsets = [[9,27,44,57],[15,35,52],[7,21,39,56]][v]
    for row,y0 in enumerate([0,21,42]):
        R(d, 0, y0, 64, 21, p1 if row%2==0 else p2)
        R(d, 0, y0, 64, 1, p0)
        R(d, 0, y0+1, 64, 1, p3)
        for k,gx in enumerate([3,19,35,51]):
            R(d, gx+(row*3+v*2)%6, y0+8+(k%2)*5, 5+(k%2), 1, p3)
        if row%2==0:
            for sx in offsets: R(d, sx, y0, 1, 21, p0)
        kx = 12+v*9+row*7
        R(d, kx, y0+5, 4, 1, p0); R(d, kx+4, y0+6, 3, 1, p0)
        R(d, kx+7, y0+7, 3, 1, p0)
        for nx in (4, 58):
            R(d, nx+row, y0+5, 1, 1, p0); R(d, nx+row, y0+6, 1, 1, p3)
    R(d, 0, 0, 3, 64, p2); R(d, 61, 0, 3, 64, p2)
    R(d, 0, 0, 1, 64, p3); R(d, 63, 0, 1, 64, p0)
    for mx,my in [[(7,50),(46,5)],[(28,54),(11,3)],[(50,48),(21,7)]][v]:
        R(d, mx, my, 6, 1, p3); R(d, mx+1, my+1, 3, 1, p3)
    frame(d, pal)
    return im

# ── 4 张边缘过渡单格（规范模块二 + 模块四步骤2） ─────────────────────────
def edge_tile(kind):
    gp = P(PALETTES['grass_normal'][0]); rp = P(PALETTES['road'][0])
    wp = P(PALETTES['wood'][0]); bp = P(PALETTES['bamboo'][0])
    g0,g1,g2,g3,g4 = gp; r0,r1,r2,r3,r4 = rp
    if kind == 'grass_road':
        im = Image.new('RGB',(S,S),g0); d = ImageDraw.Draw(im)
        ground(d, gp, 0)
        # 中央 60×60 石板路（内缩 2px），不规则外轮廓用 1px 缺口
        R(d, 2, 2, 60, 60, r1)
        for y0 in (2,17,32,47):
            R(d, 2, y0, 60, 1, r0)
            R(d, 2, y0+1, 60, 1, r2)
        for x0 in (16,38):
            R(d, x0, 2, 1, 60, r0)
        DIT(d, 3, 3, 58, 6, r3, step=4, phase=0)
        # 四角草渗进路面（1~2px 杂草，规范步骤4）
        for cx,cy in [(4,4),(58,4),(4,58),(58,58)]:
            grass_leaf(d, cx, cy+5, 5, 2, g1, g3)
        frame(d, gp)
    elif kind == 'road_grass':
        im = Image.new('RGB',(S,S),r0); d = ImageDraw.Draw(im)
        R(d, 0, 0, 64, 64, r1)
        for y0 in (0,16,32,48):
            R(d, 0, y0, 64, 1, r0); R(d, 0, y0+1, 64, 1, r2)
        for x0 in (14,36):
            R(d, x0, 0, 1, 64, r0)
        DIT(d, 0, 0, 64, 64, r3, step=6, phase=1)
        clump(d, 8, 62, .6, g1, g3); clump(d, 54, 62, .6, g1, g3)
        DIT(d, 0, 0, 64, 3, g2, step=3, phase=0)
        frame(d, rp)
    elif kind == 'grass_wood':
        im = wood_tile(0).copy(); d = ImageDraw.Draw(im)
        # 下半部草侵入木墙
        R(d, 0, 48, 64, 16, g0)
        clump(d, 10, 62, .8, g1, g3); clump(d, 42, 62, .7, g1, g3)
        DIT(d, 0, 44, 64, 5, g2, step=3, phase=1)
        frame(d, gp)
    else:  # bamboo_grass
        im = bamboo_tile(0, 'bamboo').copy(); d = ImageDraw.Draw(im)
        R(d, 0, 50, 64, 14, g0)
        clump(d, 14, 62, .9, g1, g3); clump(d, 46, 62, .7, g1, g3)
        DIT(d, 0, 46, 64, 5, g2, step=3, phase=0)
        frame(d, gp)
    return im

# ── 第 2 批：山岳剪影（3 套）/ 蓝色波浪（4 帧） ──────────────────────
# 用户 2026-12-08：「山的图格要做出一个山岳的形态剪影，水的图格以蓝色为主，
#                   要做出波浪动效」。两版皮肤都做，像素版用逐帧位图 steps(4)。
# 山 = **深棕**（用户 2026-12-08：「山的色系不要绿色，改成深棕色」）。
# 暖褐 R>G>B，压暗到比黄棕路低一档明度：
#   山 #100b08 ~ #5a3d28（深、低饱和）  vs  路 #8a6a3a 系（亮、黄棕）
# 不偏绿、不偏蓝、不做黑白灰宣纸水墨色；山形仍是连绵起伏圆润山峦。
MTN = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
       ('#100b08','#211710','#3a281a','#4f3825','#63482f')]
# 路 = 黄棕（主要色）+ 冷灰石子（点缀）
ROAD = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
        ('#2a1f10','#4a3719','#6b5027','#8a6a3a','#a98a50')]
STONE = [(105,103,96),(138,135,125),(166,162,150)]
# 白骨原 = 灰白：底色仍暗灰蓝（保持暗黑不刺眼），骨白元素只占小面积
BONE = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
        ('#101215','#23272b','#3b4146','#5d646a','#969c9f')]
BONE_LIT = [(176,180,178),(201,203,196),(222,222,213)]

# ── 第 4 批：棕绿草甸 / 月兰花海 ────────────────────────────────────────
# 用户：「山鹿草甸和豺狼领地以草地为模板，色调换成棕绿色，
#        地块上草的数量多一点」→ 复用 ground/clump/rock，只换色板 + 加密草丛。
# 用户：「月兰花海做成黑色底调、浅蓝色、有兰花剪影线条，像月光下的蓝色花海」。
# 棕绿：R≈G（比值≥.9）、B 明显低，与冷绿草地（R/G≈.70）区分。
MEADOW = [
    [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
     ('#100e07','#22200f','#3a3a1c','#4f4f28','#62623a')],
    [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
     ('#0f0d06','#232110','#3d3b1e','#52512a','#66643c')],
    [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
     ('#0d0c07','#1e1d10','#35341b','#494826','#5c5b36')],
]
# 月兰花海：黑蓝底 + 浅蓝线条（线条允许亮，但只占极小面积）
ORCHID_BG = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
             ('#03050a','#070b14','#0b1220','#101a2c')]
# 第一稿线条太亮太密，整屏看成冰晶/树枝雪花，已推翻。
# 现在主线条压到中蓝，只有花瓣尖端用浅蓝，黑底重新占主导。
ORCHID_LINE = [(47,90,128),(74,127,168),(111,168,207),(159,208,238)]

# ── 第 5 批：树林剩余 8 名（4 组 × 普通+深处） ──────────────────────────
# 用户：「黑棘林黑灰色为主，树林剪影点缀；野松林绿棕色为主，松树点缀；
#        月下竹林跟月兰花海差不多，只是剪影线条换成竹子，剪影线条为蓝色；
#        刺棘林深绿为主，藤蔓点缀」
# 黑棘林 = 中性黑灰（三通道接近），剪影比底更暗 → 枯棘树
BLACKTHORN = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
              ('#0a0b0c','#16191b','#24282b','#34393d','#454b50')]
# 第一稿底太黑、树也用近黑 → 整屏一片死黑，剪影完全读不出（已推翻）。
# 现在底中灰 p1/p2、树近黑 p0 + 冷灰亮边 p3/p4 → 黑灰为主且树形可辨。
# 野松林 = 绿棕（G>R>B），与棕绿草甸（R≈G）区分，松树深剪影
WILDPINE = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
            ('#0c1208','#1a2612','#2a3a1c','#3d5028','#516636')]
# 月下竹林 = 直接复用月兰花海黑蓝底 + 蓝色竹线（「跟月兰花海差不多」）
MOONBAMBOO_BG = ORCHID_BG
MOONBAMBOO_LINE = ORCHID_LINE
# 刺棘林 = 深绿（G 明显 > R），藤蔓用亮一档的绿曲线
THORN = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
         ('#040c08','#0a1a10','#12281a','#1c3a24','#285030')]
# 藤蔓若也用 p2/p3，在深绿底上几乎隐形（第一稿已推翻），
# 单独给两档亮绿做点缀，仍保持整体深绿、最亮 ≤110/255。
THORN_VINE = (58,110,66)   # 均值 78
THORN_TIP  = (84,136,88)   # 均值 102.7，守住 ≤110/255

# ── 第 6 批：小寨 20 名 ────────────────────────────────────────────────
# 用户：「青茅山归于山，复用山的；寨墙已经做过；寨门做成双开木门的样子；
#        蛊室/酒肆/学堂/客栈/商铺/家主阁/花酒行商/熊家聚材坊/熊家酒场/
#        醉肆/东坡养鱼鳞盘/东坡蜂箱/白家聚材坊做成建筑，主色调橙色，
#        做出阁楼的剪影；演武广场同前面，做出擂台的剪影；
#        悬赏榜做悬赏榜剪影；后山瀑布做一个瀑布的剪影，
#        有蓝色的水从上面流下来的效果；花酒传承做一个山洞剪影，橙色系」
# 橙棕主色：R>G>B 且 R 明显高，与黄棕路（R≈G>B）、深棕山（R>G 但更暗）
# 区分；亮部只用在檐角/窗格/门钉，底色仍暗。
ORANGE = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
          ('#120a05','#2a1508','#4a2410','#7a3d16','#c5762a')]
WOOD   = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
          ('#0e0905','#20130a','#3a2412','#5c3a1c','#8a5a2c')]
FALL_ROCK = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
             ('#080d12','#111a22','#1c2933','#2a3c48')]
FALL_WATER = [(38,110,158),(64,150,196),(110,190,226),(170,220,244)]
WATER = [tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in
         ('#06131f','#0c2740','#14405f','#1d5a7d','#2a6f92')]

def _ridge(x, bumps):
    """圆顶余弦包叠加 → 连绵起伏、峰顶导数为 0（天然圆润，无尖角）。
    bumps = [(峰心x, 半宽, 抬升量), ...]，叠加后多个山头连绵不断。"""
    import math
    h = 0
    for cx, half, amp in bumps:
        dx = abs(x - cx)
        if dx < half:
            h += amp * (0.5 + 0.5*math.cos(math.pi*dx/half))
    return h

# 3 套变体 × 3 层（远 / 中 / 近）：每层 (基线y, 圆顶包列表, 主体色级, 受光色级)
# 远山高而淡、近山低而实；层与层之间靠冷雾 dither 断开，是山水画的「云隔断」。
# 每层 2~3 个圆顶峰、峰位逐层错开 → 峰谷交替的连绵天际线。
# 单峰宽包会看成孤立圆包/宝石，已推翻；峰太窄又会回到「尖锐」，
# half 取 15~21 保持圆润但起伏明显。
MTN_LAYERS = [
    [   # v0
        (38, [(8,18,13),(31,20,16),(53,17,11)], 1, 2),
        (50, [(17,19,17),(44,21,18),(62,15,9)], 2, 3),
        (63, [(4,17,12),(29,19,15),(55,18,12)], 1, 2),
    ],
    [   # v1
        (37, [(11,19,14),(35,21,15),(56,17,11)], 1, 2),
        (49, [(6,18,15),(33,20,18),(58,17,11)], 2, 3),
        (63, [(15,18,13),(41,20,16),(60,16,10)], 1, 2),
    ],
    [   # v2
        (39, [(6,17,12),(28,20,17),(50,18,13)], 1, 2),
        (51, [(14,19,16),(39,21,18),(61,15,10)], 2, 3),
        (63, [(9,18,13),(34,19,15),(57,17,12)], 1, 2),
    ],
]

def mountain_tile(v):
    """水墨山水画的**山形语言**，但保持暗黑冷调像素色板：
    连绵起伏的圆润山峦、远中近三层、层间云气、坡面皴点。
    不是尖锐三角主峰，也不是黑白灰宣纸 / 晕染 / 飞白。
    纯整数 rect 逐列填充，有限色板，最亮 ≤110。"""
    import math
    p0,p1,p2,p3,p4 = MTN
    P = [p0,p1,p2,p3,p4]
    im = Image.new('RGB',(S,S),p0); d = ImageDraw.Draw(im)
    # 天幕：暗冷调阶梯 + 极稀疏冷雾点（不是宣纸留白）
    R(d,0,0,64,10,p1); R(d,0,10,64,18,p0)
    DIT(d,0,3,64,7,p1,step=4,phase=v)
    DIT(d,6+v*4,2,18,1,p2,step=3,phase=1)

    for li,(base,bumps,ci,cli) in enumerate(MTN_LAYERS[v]):
        col, lit = P[ci], P[cli]
        tops = []
        for x in range(64):
            top = int(round(base - _ridge(x,bumps)))
            top = max(6, min(63, top))
            tops.append(top)
            R(d,x,top,1,64-top,col)
            # 迎光左坡：脊线上升段提亮一档，给圆润山体体积（不是尖峰描边）
            if x>0 and top < tops[x-1]:
                R(d,x,top,1,min(4,64-top),lit)
        # 沿整条起伏脊线铺 1px 冷灰受光边（圆润连续，不画尖峰雪线）
        for x in range(64):
            R(d,x,tops[x],1,1,lit)
        # 层间云气：在该层脊线下方撒低密度冷灰点阵，隔开前后景
        fog_y = min(tops)+3
        DIT(d,0,min(60,fog_y),64,4,p2,step=3,phase=v+li)
        # 坡面皴点：短横像素块，暗示披麻皴的层次，密度极低
        for k in range(9):
            x = (k*7 + v*5 + li*11) % 62
            y = tops[x] + 5 + ((k*3+li*2) % 9)
            if y < 62:
                R(d,x,y,2+(k%2),1,p3 if li==1 else p2)

    # 山脚冷雾横带 + 碎岩（冷调，不用白）
    DIT(d,0,56,64,6,p2,step=3,phase=v)
    R(d,0,59,64,1,p1)
    for x,y,w in [(5,61,5),(26,60,4),(47,62,6)]:
        rock(d,x,y,w,2,p1,p3,p0)
    frame(d,MTN)
    return im

def water_tile(frame_no):
    """蓝色波浪单帧：3 层正弦波带，帧间相位平移 8px（周期 32px）。
    4 帧循环 → CSS steps(4) 播放，像素风不做平滑插值。"""
    p0,p1,p2,p3,p4 = WATER
    im = Image.new('RGB',(S,S),p0); d = ImageDraw.Draw(im)
    R(d,0,0,64,64,p1)
    import math
    ph = frame_no*8
    for layer,(base,amp,col,thick) in enumerate([
            (18,4,p2,2),(38,5,p3,2),(54,3,p2,2)]):
        for x in range(64):
            y = base + round(amp*math.sin(2*math.pi*(x+ph+layer*7)/32))
            R(d,x,y,1,thick,col)
            if layer==1 and (x+ph)%8<2: R(d,x,y-2,1,1,p4)
    # 深水暗带 + 顶部冷光点阵
    R(d,0,0,64,4,p0); R(d,0,62,64,2,p0)
    DIT(d,0,6,64,5,p3,step=4,phase=frame_no)
    frame(d,WATER)
    return im

# ── 第 3 批：路（黄棕 + 石子）/ 白骨原（灰白 + 白骨骷髅） ──────────────
# 用户：「做路和白骨原，现在的需要细分，路要主要是黄棕色，有石子点缀，
#        白骨原配色灰白，做一些白骨或骷髅点缀」
# 「细分」= 把「路」从 EDGE_ROAD 大杂烩（寨门/演武广场/...共用石板过渡格）
#  里拆出来做独立贴图；白骨原从「草地底兜底」里拆出来。各 3 套确定性变体。

def _skull(d, cx, cy, scale, bone, dark):
    """像素骷髅头：圆颅 + 两个黑眼窝 + 鼻孔 + 牙列，全部整数 rect。"""
    s = scale
    w = 9*s; h = 8*s
    # 颅骨（阶梯圆角）
    R(d,cx-w//2,cy-h//2,w,1,bone)
    R(d,cx-w//2+1,cy-h//2+1,w-2,h-2,bone)
    R(d,cx-w//2,cy+h//2-1,w,1,bone)
    # 颧骨收窄
    R(d,cx-w//2,cy+2*s,2*s,1,bone)
    R(d,cx+w//2-2*s,cy+2*s,2*s,1,bone)
    # 眼窝（黑）
    R(d,cx-3*s,cy-1*s,2*s,2*s,dark)
    R(d,cx+1*s,cy-1*s,2*s,2*s,dark)
    # 鼻腔
    R(d,cx,cy+1*s,1*s,1*s,dark)
    # 牙列（下颌 + 牙缝）
    R(d,cx-2*s,cy+3*s,4*s,1*s,bone)
    for k in (-2*s,0,2*s):
        R(d,cx+k,cy+3*s,1,1*s,dark)

def _bone(d, x1, y1, x2, y2, bone, dark, thick=2):
    """斜置长骨：主干 + 两端骨节（4 个小方块）。"""
    import math
    dx,dy=x2-x1,y2-y1
    n=max(1,int(math.hypot(dx,dy)))
    for k in range(n+1):
        t=k/n
        R(d,round(x1+dx*t),round(y1+dy*t),thick,thick,bone)
    for (bx,by) in [(x1,y1),(x2,y2)]:
        R(d,bx-1,by-1,thick+1,1,bone)
        R(d,bx-1,by+thick-1,thick+1,1,bone)
        R(d,bx-1,by,1,1,dark)

def road_tile(v):
    """黄棕土路：横向车辙 / 土纹 dither + 冷灰石子点缀（不铺满、不抢主色）。"""
    p0,p1,p2,p3,p4 = ROAD
    im = Image.new('RGB',(S,S),p0); d = ImageDraw.Draw(im)
    # 黄棕地面分层（主要色占满整格，不做贯通竖带 —— 第一版两条 7px
    # 车辙在整屏里看成「木柱/栅栏」，已推翻重做）
    R(d,0,0,64,14,p1); R(d,0,14,64,20,p2); R(d,0,34,64,18,p2)
    R(d,0,52,64,8,p1); R(d,0,60,64,4,p0)
    # 横向浅土纹 / 裂纹（短、不贯通，保持整格黄棕为主）
    for k in range(5):
        y=9+k*11+v*2
        R(d,0,y,64,1,p1)
        x0=(k*13+v*7)%42
        R(d,x0,y+1,18+(k%3)*4,1,p3)
    # 土纹 dither（黄棕系，不加噪白）
    DIT(d,0,4,64,8,p3,step=4,phase=v)
    DIT(d,0,40,64,10,p1,step=3,phase=v+1)
    for k in range(6):
        x=(k*11+v*7)%60; y=(k*9+v*5)%52+6
        R(d,x,y,3+(k%2),1,p3)
    # 冷灰石子点缀（少量、小面积、带暗面）
    stones=[[(9,20,5),(38,46,4),(54,12,3),(24,57,4),(46,30,3)],
            [(16,10,4),(45,32,5),(6,50,3),(52,55,4),(30,22,3)],
            [(28,16,5),(8,38,4),(50,24,3),(34,52,5),(18,30,4)]][v]
    for x,y,w in stones:
        rock(d,x,y,w,max(2,w-2),STONE[1],STONE[2],STONE[0])
        R(d,x+1,y+1,1,1,STONE[0])
    frame(d,ROAD)
    return im

def bone_tile(v):
    """灰白白骨原：暗灰底 + 骨白骷髅/交叉骨点缀，骨白只占小面积不刺眼。"""
    p0,p1,p2,p3,p4 = BONE
    im = Image.new('RGB',(S,S),p0); d = ImageDraw.Draw(im)
    # 灰白冷底（暗为主，保持暗黑不亮）
    R(d,0,0,64,12,p1); R(d,0,12,64,24,p0); R(d,0,36,64,16,p1)
    R(d,0,52,64,8,p0); R(d,0,60,64,4,p1)
    DIT(d,0,2,64,8,p2,step=4,phase=v)
    DIT(d,0,42,64,12,p2,step=5,phase=v+1)
    # 地面灰白骨屑（低亮，不是高光）
    for k in range(7):
        x=(k*9+v*5)%60; y=(k*7+v*3)%50+8
        R(d,x,y,2+(k%3),1,p3)
    b1,b2,b3 = BONE_LIT
    # 主骷髅 + 交叉长骨（每套变体位置/朝向不同）
    if v==0:
        _bone(d,10,48,30,38,b2,p0,2); _bone(d,12,38,30,50,b1,p0,2)
        _skull(d,44,26,2,b2,p0)
    elif v==1:
        _skull(d,20,24,2,b3,p0)
        _bone(d,34,44,58,32,b2,p0,2); _bone(d,34,32,58,46,b1,p0,2)
        _skull(d,48,54,1,b1,p0)
    else:
        _bone(d,8,30,26,20,b1,p0,2); _bone(d,10,20,26,32,b2,p0,2)
        _skull(d,42,34,2,b2,p0); _skull(d,54,52,1,b1,p0)
    frame(d,BONE)
    return im

# ── 第 4 批：棕绿草甸 / 月兰花海（像素版） ─────────────────────────────
def meadow_tile(v):
    """以 grass_tile 为模板：同一套 ground/clump/rock 结构，
    色板换棕绿，**草丛数量从 2~3 加密到 5~6**（用户「草的数量多一点」）。"""
    pal = MEADOW[v]; p0,p1,p2,p3,p4 = pal
    im = Image.new('RGB',(S,S),p0); d = ImageDraw.Draw(im)
    ground(d, pal, v)
    dark, lit = p1, p3
    # 5~6 丛，前后错落；比草地版多一倍，仍留出空隙不糊成一片
    clumps = [
        [(6,58,.80),(20,60,1.05),(35,58,.72),(49,60,1.15),(60,58,.65),(28,54,.60)],
        [(4,60,.90),(16,56,1.10),(30,60,.85),(44,56,1.20),(57,60,.75),(22,52,.70)],
        [(8,56,.95),(22,60,.80),(36,56,1.15),(50,60,.90),(61,56,.70),(14,52,.65)],
    ][v]
    for cx,base,sc in clumps:
        clump(d,cx,base,sc,dark,lit)
    # 碎岩 + 土面短横（棕绿系，不用亮白）
    for x,y,w in [(12,52,6),(38,50,5),(52,55,4)]:
        rock(d,x,y,w,3,p1,p3,p0)
    DIT(d,0,44,64,8,p2,step=4,phase=v)
    for k in range(7):
        x=(k*9+v*5)%58; y=46+(k*5+v*3)%12
        R(d,x,y,3+(k%2),1,p2)
    frame(d,pal)
    return im

def _orchid_bloom(d, cx, cy, col, tip):
    """**可辨认的五瓣兰花轮廓**（9×7px）：上萼 1 + 侧萼 2 + 花瓣 2 + 唇瓣，
    中间留黑 → 剪影线条感。第一稿用放射状折线，整屏看成雪花/树枝，已推翻。"""
    R(d,cx,cy-4,1,2,col);      R(d,cx-1,cy-5,3,1,col)          # 上萼
    R(d,cx-3,cy-2,2,1,col);    R(d,cx-5,cy-3,1,2,col)          # 左上
    R(d,cx+2,cy-2,2,1,col);    R(d,cx+5,cy-3,1,2,col)          # 右上
    R(d,cx-3,cy+1,2,1,col);    R(d,cx-2,cy+2,2,1,col)          # 左下
    R(d,cx+2,cy+1,2,1,col);    R(d,cx+1,cy+2,2,1,col)          # 右下
    R(d,cx-1,cy+3,3,1,tip)                                      # 唇瓣（浅蓝）
    R(d,cx,cy,1,1,tip)                                          # 花心

def _orchid_stem(d, x, base, h, lean, col, tip):
    """一株兰花：细长微弯花莛 + 2 片弧形叶 + 顶端一朵五瓣花。"""
    for k in range(h):
        yy=base-k
        xx=x+round(lean*(k/max(1,h-1))**1.5)
        R(d,xx,yy,1,1,col)
    topx=x+round(lean); topy=base-h
    _orchid_bloom(d,topx,topy-1,col,tip)
    # 基部 2 片弧形叶：向外弯、短、贴地（不再从茎中部放射出去）
    for dirn in (-1,1):
        for k in range(8):
            R(d,x+dirn*k,base-2-round(k*0.6),1,1,col)

def orchid_tile(v):
    """月光下的蓝色花海：黑蓝底 + 浅蓝兰花剪影线条 + 暗蓝花点阵。
    **动态淡蓝粒子不烘焙进位图**，由注册表注入 .qm-mote DOM + CSS 动画，
    因为用户要求粒子『可能飘出图格 / 出现位置不固定 / 每格 1~2 个』。"""
    bg0,bg1,bg2,bg3 = ORCHID_BG
    l0,l1,l2,l3 = ORCHID_LINE
    im = Image.new('RGB',(S,S),bg0); d = ImageDraw.Draw(im)
    # 黑底调：横向 4 级阶梯，顶部最暗，底部略亮（月光反照）
    R(d,0,0,64,12,bg0); R(d,0,12,64,16,bg1)
    R(d,0,28,64,18,bg1); R(d,0,46,64,12,bg2); R(d,0,58,64,6,bg1)
    # 月光雾带（低对比深蓝横纹，不做宣纸留白）
    DIT(d,0,6,64,8,bg2,step=4,phase=v)
    DIT(d,0,40,64,10,bg3,step=5,phase=v+1)
    R(d,0,50,64,1,bg3)
    # **暗蓝小花点阵**：营造「一片花海」而不是几根孤零零的枝
    for k in range(20):
        x=(k*7+v*3)%62; y=40+(k*11+v*5)%18
        R(d,x,y,1,1,l0)
        if k%5==0:
            R(d,x,y-1,1,1,l1); R(d,x-1,y,1,1,l1); R(d,x+1,y,1,1,l1)
    # 主株 2~3 株（第一稿 4 株放射线交叉成雪花，减到 2~3）
    plants = [
        [(16,58,27,-3),(45,60,30,3)],
        [(11,60,24,2),(32,58,31,-3),(55,60,22,2)],
        [(14,58,30,3),(44,60,26,-2)],
    ][v]
    for i,(x,base,h,lean) in enumerate(plants):
        _orchid_stem(d,x,base,h,lean, l2 if i==0 else l1, l3 if i<2 else l2)
    # 远处更暗的小花（层次）
    for x,y in [(6,44),(58,46),(26,38)]:
        _orchid_bloom(d,x,y,l0,l1)
    # 极稀疏静态雾点（与动态粒子区分：静态不动、更暗）
    for k in range(3):
        x=(k*23+v*11)%62; y=(k*17+v*5)%30+6
        R(d,x,y,1,1,bg3)
    frame(d,ORCHID_BG + ORCHID_LINE[:1])
    return im

# ── 第 5 批：树林 4 组（像素版，各 3 套） ─────────────────────────────
def _dead_tree(d, cx, base, h, lean, dark, rim):
    """黑棘林枯棘树剪影：近黑主干(2px) + 3 组上扬分叉 + 棘刺。
    底是中灰 p1/p2，所以近黑树形能读出来；冷灰 rim 只勾极少量轮廓。"""
    for k in range(h):
        yy=base-k; xx=cx+round(lean*(k/max(1,h-1))**1.3)
        R(d,xx,yy,2,1,dark)
        if k%6==0: R(d,xx+2,yy,1,1,rim)
    tx=cx+round(lean)
    for yo,dirn,ln in [(h//3,-1,8),(h//2,1,10),(h*2//3,-1,7)]:
        for k in range(ln):
            R(d,tx+dirn*k,base-yo-k,2,1,dark)
        R(d,tx+dirn*ln,base-yo-ln,1,2,rim)       # 棘刺尖
        R(d,tx+dirn*(ln-2),base-yo-ln+2,1,2,dark)

def blackthorn_tile(v):
    """黑灰色为主 + 枯棘树林剪影点缀。"""
    p0,p1,p2,p3,p4=BLACKTHORN
    im=Image.new('RGB',(S,S),p0);d=ImageDraw.Draw(im)
    # 底提到中灰（p1/p2），不再是死黑一片
    R(d,0,0,64,13,p2);R(d,0,13,64,20,p1);R(d,0,33,64,18,p2)
    R(d,0,51,64,9,p1);R(d,0,60,64,4,p2)
    DIT(d,0,4,64,8,p3,step=4,phase=v)
    DIT(d,0,40,64,10,p3,step=5,phase=v+1)
    trees=[[(12,60,30,-3),(33,60,38,3),(54,60,26,-2)],
           [(8,60,26,2),(28,60,36,-3),(50,60,31,2)],
           [(14,60,35,3),(36,60,28,-2),(57,60,33,2)]][v]
    for i,(cx,base,h,lean) in enumerate(trees):
        _dead_tree(d,cx,base,h,lean,p0,p4 if i==0 else p3)
    # 地面碎石/断枝（低对比冷灰）
    for x,y,w in [(6,56,5),(24,58,4),(44,55,6)]:
        R(d,x,y,w,1,p2)
    frame(d,BLACKTHORN)
    return im

def _pine(d,cx,base,h,dark,lit):
    """野松林松树：树干 + 4 层递减三角针叶，逐行整数 rect 填充。"""
    R(d,cx,base-h//3,2,h//3+1,dark)
    layers=4
    for li in range(layers):
        top=base-h+li*(h//5)
        half=3+li*3
        for yy in range(top,top+h//4):
            hw=max(0,round(half*(yy-top)/max(1,h//4)))
            R(d,cx-hw,yy,2*hw+1,1,dark)
        R(d,cx-half+1,top+h//4-1,2*half-1,1,lit if li%2==0 else dark)

def wildpine_tile(v):
    """绿棕色为主 + 松树点缀。"""
    p0,p1,p2,p3,p4=WILDPINE
    im=Image.new('RGB',(S,S),p0);d=ImageDraw.Draw(im)
    R(d,0,0,64,14,p1);R(d,0,14,64,20,p0);R(d,0,34,64,16,p1)
    R(d,0,50,64,10,p2);R(d,0,60,64,4,p0)
    DIT(d,0,3,64,8,p2,step=4,phase=v)
    DIT(d,0,42,64,9,p3,step=5,phase=v+1)
    pines=[[(13,58,30),(34,60,38),(55,58,27)],
           [(9,60,26),(29,58,37),(50,60,32)],
           [(15,58,36),(37,60,28),(57,58,33)]][v]
    for i,(cx,base,h) in enumerate(pines):
        _pine(d,cx,base,h,p0 if i%2 else p1,p2)
    # 松针落点
    for k in range(6):
        x=(k*11+v*5)%60;y=52+(k*3)%8
        R(d,x,y,2,1,p2)
    frame(d,WILDPINE)
    return im

def _bamboo_line(d,x,base,h,lean,col,tip):
    """月下竹林竹竿：直立带**明显竹节** + 「个」字形披针竹叶。
    第一稿 3 组斜叶堆在竿顶，整屏看成蓝色花穗/芦苇（已推翻）；
    现在叶从节位向两侧缓斜伸出，竹竿竖直感主导。"""
    for k in range(h):
        yy=base-k;xx=x+round(lean*(k/max(1,h-1))**1.6)
        R(d,xx,yy,1,1,col)
        if k%8==0 and k>0:                 # 竹节横线（3px）
            R(d,xx-1,yy,3,1,tip)
    # 「个」字叶：2 个节位，各向左右伸出一枚**下垂披针叶**
    # （第二稿写成水平横线，整屏看成十字架/芦苇，已推翻）
    for frac in (.46,.74):
        yy=base-round(h*frac); xx=x+round(lean*frac**1.6)
        for dirn in (-1,1):
            for k in range(9):
                R(d,xx+dirn*k,yy+k//3,1,1, col if k>3 else tip)
            R(d,xx+dirn*9,yy+3,1,3,tip)   # 叶尖继续下垂

def moonbamboo_tile(v):
    """跟月兰花海差不多：黑蓝底 + **蓝色竹子剪影线条**（不是兰花）。
    复用同一套月光粒子层（qm_motes.css/js，由 art 注入，不烘焙进位图）。"""
    bg0,bg1,bg2,bg3=MOONBAMBOO_BG
    l0,l1,l2,l3=MOONBAMBOO_LINE
    im=Image.new('RGB',(S,S),bg0);d=ImageDraw.Draw(im)
    R(d,0,0,64,12,bg0);R(d,0,12,64,16,bg1)
    R(d,0,28,64,18,bg1);R(d,0,46,64,12,bg2);R(d,0,58,64,6,bg1)
    DIT(d,0,6,64,8,bg2,step=4,phase=v)
    DIT(d,0,40,64,10,bg3,step=5,phase=v+1)
    R(d,0,50,64,1,bg3)
    # 竹丛 3~4 竿，高低错落；主竿亮一档，远竿压暗
    canes=[[(13,60,38,-2),(31,60,46,2),(50,60,34,-2),(60,60,26,1)],
           [(9,60,32,2),(26,60,44,-2),(45,60,39,2),(58,60,29,-1)],
           [(15,60,44,2),(34,60,35,-2),(52,60,42,2),(62,60,25,-1)]][v]
    for i,(x,base,h,lean) in enumerate(canes):
        _bamboo_line(d,x,base,h,lean, l2 if i==0 else l1, l3 if i<2 else l2)
    # 远处更暗的小竹（层次）
    for x,h in [(5,22),(22,18),(41,20)]:
        _bamboo_line(d,x,58,h,0,l0,l1)
    # 地面竹叶短横
    for k in range(5):
        x=(k*13+v*7)%60;y=54+(k*3)%7
        R(d,x,y,2+(k%2),1,l0)
    frame(d,MOONBAMBOO_BG+MOONBAMBOO_LINE[:1])
    return im

def _vine(d,x0,y0,ln,col,tip):
    """刺棘林藤蔓：S 形缠绕 2px 亮绿主线 + 棘刺 + 侧卷须。
    第一稿藤蔓用 p2/p3 深绿，在深绿底上完全隐形（已推翻）。"""
    import math
    for k in range(ln):
        t=k/max(1,ln-1)
        xx=x0+round(14*math.sin(2.6*math.pi*t))
        yy=y0-round(t*30)
        R(d,xx,yy,2,1,col)
        if k%6==0:
            R(d,xx+2,yy-2,1,3,tip)       # 棘刺
            R(d,xx-2,yy+1,1,2,col)       # 反向小刺
        if k%9==3:
            R(d,xx+2,yy,3,1,tip)         # 侧卷须

def thorn_tile(v):
    """深绿为主 + 藤蔓点缀。"""
    p0,p1,p2,p3,p4=THORN
    im=Image.new('RGB',(S,S),p0);d=ImageDraw.Draw(im)
    R(d,0,0,64,13,p1);R(d,0,13,64,20,p0);R(d,0,33,64,18,p1)
    R(d,0,51,64,9,p2);R(d,0,60,64,4,p0)
    DIT(d,0,3,64,8,p2,step=4,phase=v)
    DIT(d,0,42,64,9,p3,step=5,phase=v+1)
    vines=[[(10,58),(30,60),(50,58)],[(7,60),(27,58),(47,60)],
           [(13,58),(33,60),(53,58)]][v]
    for i,(x,y) in enumerate(vines):
        _vine(d,x,y,28+i*3, THORN_VINE if i==0 else THORN_TIP,
              THORN_TIP if i==0 else THORN_VINE)
    # 地蔓横纹 + 苔点（仍深绿，不抢藤蔓）
    for k in range(6):
        x=(k*9+v*5)%58;y=50+(k*5)%10
        R(d,x,y,3,1,p2)
    R(d,0,50,64,1,p2)
    frame(d,THORN)
    return im

# ── 第 6 批：小寨 6 组（像素版） ──────────────────────────────────────
def _orange_ground(d, v, pal):
    """橙棕底：横向暗→略亮分带 + 稀疏暖色点，底仍暗、亮部留给剪影。"""
    p0,p1,p2,p3,p4 = pal
    R(d,0,0,64,14,p1); R(d,0,14,64,20,p0); R(d,0,34,64,17,p1)
    R(d,0,51,64,9,p2); R(d,0,60,64,4,p0)
    DIT(d,0,3,64,8,p2,step=4,phase=v)
    DIT(d,0,42,64,9,p3,step=5,phase=v+1)

def _pavilion(d, cx, dark, rim, glow):
    """橙色阁楼剪影：台基 + 两层立柱 + 两层翘檐 + 宝顶 + 亮窗格。"""
    # 台基
    R(d,cx-16,56,32,3,dark); R(d,cx-14,53,28,3,rim)
    # 一层柱 + 门
    for dx in (-12,-4,6,12): R(d,cx+dx,44,2,10,dark)
    R(d,cx-3,47,6,7,glow)                       # 亮门窗
    R(d,cx-18,41,36,3,dark)                     # 一层檐
    R(d,cx-20,39,4,2,rim); R(d,cx+16,39,4,2,rim)  # 翘角
    # 二层（略窄）
    for dx in (-9,0,8): R(d,cx+dx,30,2,10,dark)
    R(d,cx-2,33,4,5,glow)
    R(d,cx-14,27,28,3,dark)                     # 二层檐
    R(d,cx-16,25,4,2,rim); R(d,cx+12,25,4,2,rim)
    R(d,cx-1,20,2,5,dark); R(d,cx-2,19,4,1,rim)  # 宝顶

def building_tile(v):
    """主色调橙色 + 阁楼剪影（13 个功能格共用 3 套确定性变体）。"""
    p0,p1,p2,p3,p4 = ORANGE
    im=Image.new('RGB',(S,S),p0); d=ImageDraw.Draw(im)
    _orange_ground(d,v,ORANGE)
    _pavilion(d, 32 + (v-1)*3, p0, p4, p3)
    # 远处更暗的小阁（层次）
    _pavilion(d, 8+v*2, p1, p2, p2)
    R(d,0,58,64,1,p2)
    frame(d,ORANGE)
    return im

def _gate(d, v, pal):
    """双开木门：门柱 + 门楣 + 小檐 + 左右两扇门 + 门钉 + 中缝。"""
    p0,p1,p2,p3,p4 = pal
    R(d,10,24,5,36,p2); R(d,49,24,5,36,p2)      # 门柱
    R(d,8,19,48,5,p3)                            # 门楣
    R(d,5,16,54,3,p2); R(d,3,14,4,2,p4); R(d,57,14,4,2,p4)  # 小檐翘角
    # 两扇门（中间 2px 缝）
    R(d,16,27,15,31,p1); R(d,33,27,15,31,p1)
    R(d,31,27,2,31,p0)                           # 中缝
    R(d,16,27,15,1,p4); R(d,33,27,15,1,p4)      # 门上框亮边
    R(d,16,57,15,1,p3); R(d,33,57,15,1,p3)
    # 门钉 3×3（两扇各一组）
    for gx in (18,33):
        for ky in range(3):
            for kx in range(3):
                R(d,gx+2+kx*4,33+ky*8+v,1,1,p4)
    # ⚠ DIT 的 phase 只模 2，v=0 与 v=2 的地面完全相同 → 剪影本身
    #   必须带 v 变化，否则 3 套贴图会退化成 2 套（第 6 批实测拦下）。
    R(d,29+v,42,2,2,p4); R(d,33-v,42,2,2,p4)    # 门环

def gate_tile(v):
    """寨门：双开木门的样子。"""
    im=Image.new('RGB',(S,S),WOOD[0]); d=ImageDraw.Draw(im)
    _orange_ground(d,v,WOOD)
    _gate(d,v,WOOD)
    R(d,0,59,64,1,WOOD[2])
    frame(d,WOOD)
    return im

def _arena(d, v, pal):
    """擂台剪影：阶梯台基 + 台面 + 四角立柱 + 围栏横杆 + 顶部幡旗。"""
    p0,p1,p2,p3,p4 = pal
    R(d,6,56,52,3,p2); R(d,9,52,46,4,p1); R(d,12,48,40,4,p3)  # 台基
    R(d,12,47,40,1,p4)                              # 台面亮边
    for x in (14,48): R(d,x,30,2,17,p2)             # 立柱
    R(d,14,34,36,1,p3)                              # 围栏
    R(d,14,22,36,2,p2)                              # 顶部横梁
    R(d,30+(v-1)*3,23,4,9,p4)                      # 幡（随 v 移）
    R(d,28+(v-1)*3,18,8,4,p3)                      # 旗面
    for k in range(4):
        R(d,20+k*8+v,41,3,1,p4)                     # 台面纹

def arena_tile(v):
    """演武广场：同前面橙色系 + 擂台剪影。"""
    p0,p1,p2,p3,p4 = ORANGE
    im=Image.new('RGB',(S,S),p0); d=ImageDraw.Draw(im)
    _orange_ground(d,v,ORANGE)
    _arena(d,v,ORANGE)
    R(d,0,59,64,1,p2)
    frame(d,ORANGE)
    return im

def _board(d, v, pal):
    """悬赏榜剪影：立柱 + 顶檐 + 榜框 + 榜文短横 + 边角悬赏帖。"""
    p0,p1,p2,p3,p4 = pal
    R(d,14,18,3,40,p2); R(d,47,18,3,40,p2)
    R(d,9,14,46,4,p3); R(d,7,12,3,2,p4); R(d,54,12,3,2,p4)
    R(d,19,22,26,34,p0)                             # 榜面
    for x in (19,44): R(d,x,22,1,34,p4)             # 框边
    R(d,19,22,26,1,p4); R(d,19,55,26,1,p4)
    for k in range(5):                              # 榜文
        R(d,23+v,27+k*5,18-(k%2)*5,1,p3 if k%2 else p4)
    R(d,10,30+v*3,6,7,p3); R(d,48,40-v*2,6,7,p3)   # 悬赏帖
    R(d,12,32+v*3,2,1,p4); R(d,50,42-v*2,2,1,p4)

def board_tile(v):
    """悬赏榜：悬赏榜剪影。"""
    p0,p1,p2,p3,p4 = ORANGE
    im=Image.new('RGB',(S,S),p0); d=ImageDraw.Draw(im)
    _orange_ground(d,v,ORANGE)
    _board(d,v,ORANGE)
    frame(d,ORANGE)
    return im

def fall_tile(v):
    """后山瀑布 4 帧：岩壁 + 蓝色水帘，水珠逐帧下移 → steps(4) 播放
    即「蓝色的水从上面流下来的效果」。v=0..3 是帧号不是变体。"""
    r0,r1,r2,r3 = FALL_ROCK
    w0,w1,w2,w3 = FALL_WATER
    im=Image.new('RGB',(S,S),r0); d=ImageDraw.Draw(im)
    R(d,0,0,64,10,r1); R(d,0,10,64,18,r0); R(d,0,28,64,22,r1)
    R(d,0,50,64,10,r2); R(d,0,60,64,4,r0)
    # 两侧岩壁斜纹
    for k in range(8):
        R(d,2+(k*3)%14,8+k*6,10+(k%3)*3,1,r3)
        R(d,48+(k*3)%12,10+k*6,10+(k%2)*4,1,r3)
    # 水帘主体（竖向深蓝带）+ 顶部水源
    R(d,23,8,18,48,w0)
    R(d,21,6,22,4,w1)
    # 亮水线：4 条固定竖线 + 逐帧下移的水珠段（周期 12px，帧移 3px）
    for x in (25,30,35,40):
        R(d,x,10,1,44,w1)
        for k in range(6):
            y=8+((k*12+v*3)%48)
            R(d,x,y,2,3,w2)
    # 底部水花
    for k in range(9):
        x=20+(k*5+v*2)%26; y=53+(k*3)%7
        R(d,x,y,2,1,w3 if k%3==0 else w2)
    frame(d,FALL_ROCK+FALL_WATER[:1])
    return im

def _cave(d, cx, cy, dark, rim, glow):
    """山洞剪影：逐行矩形画**上窄下宽的半圆拱**，洞内更暗，
    洞口橙亮边，内部一点橙光。第一稿写成上宽下窄 → 看成倒 V 漏斗，已推翻。"""
    import math
    def half_at(k): return round(4 + 14*math.sin(k/19*math.pi/2))
    for k in range(20):
        half=half_at(k)
        R(d,cx-half,cy-20+k,2*half,1,dark)
    # 洞底
    R(d,cx-18,cy,36,10,dark)
    # 拱形亮边
    for k in range(20):
        half=half_at(k)
        R(d,cx-half,cy-20+k,1,1,rim)
        R(d,cx+half-1,cy-20+k,1,1,rim)
    R(d,cx-18,cy+9,36,1,rim)
    # 洞内光（酒坛/火光）
    R(d,cx-2,cy+3,4,5,glow); R(d,cx-1,cy+2,2,1,rim)

def cave_tile(v):
    """花酒传承：山洞剪影，橙色系。"""
    p0,p1,p2,p3,p4 = ORANGE
    im=Image.new('RGB',(S,S),p0); d=ImageDraw.Draw(im)
    _orange_ground(d,v,ORANGE)
    # 岩壁短横
    for k in range(7):
        R(d,2+(k*9)%54,10+(k*7)%30,5+(k%3)*2,1,p2)
    _cave(d,32+(v-1)*3,50,p0,p4,p3)
    R(d,0,59,64,1,p2)
    frame(d,ORANGE)
    return im

# ── 索引表 ────────────────────────────────────────────────────────────
INDEX = {}
def build_sheet():
    sheet = Image.new('RGB', (SHEET_W, S), (10,14,11))
    i = 0
    for mode,key in [('light','grass_light'),('normal','grass_normal'),('dark','grass_dark')]:
        for v in range(3):
            sheet.paste(grass_tile(v,key), (i*S,0))
            INDEX[('草地',mode,v)] = i; i += 1
    for v in range(3):
        sheet.paste(bamboo_tile(v,'bamboo'), (i*S,0))
        INDEX[('竹林','-',v)] = i; i += 1
    for v in range(3):
        sheet.paste(bamboo_tile(v,'bamboo_deep',True), (i*S,0))
        INDEX[('竹林深处','-',v)] = i; i += 1
    for v in range(3):
        sheet.paste(wood_tile(v), (i*S,0))
        INDEX[('寨墙','-',v)] = i; i += 1
    for k in ['grass_road','road_grass','grass_wood','bamboo_grass']:
        sheet.paste(edge_tile(k), (i*S,0))
        INDEX[('EDGE',k,0)] = i; i += 1
    assert i == IDX_MOUNTAIN, (i,IDX_MOUNTAIN)
    for v in range(3):
        sheet.paste(mountain_tile(v), (i*S,0))
        INDEX[('山','-',v)] = i; i += 1
    assert i == IDX_WATER, (i,IDX_WATER)
    for f in range(4):
        sheet.paste(water_tile(f), (i*S,0))
        INDEX[('水','frame',f)] = i; i += 1
    assert i == IDX_ROAD, (i,IDX_ROAD)
    for v in range(3):
        sheet.paste(road_tile(v), (i*S,0))
        INDEX[('路','-',v)] = i; i += 1
    assert i == IDX_BONE, (i,IDX_BONE)
    for v in range(3):
        sheet.paste(bone_tile(v), (i*S,0))
        INDEX[('白骨原','-',v)] = i; i += 1
    assert i == IDX_MEADOW, (i,IDX_MEADOW)
    for v in range(3):
        sheet.paste(meadow_tile(v), (i*S,0))
        INDEX[('棕绿草甸','-',v)] = i; i += 1
    assert i == IDX_ORCHID, (i,IDX_ORCHID)
    for v in range(3):
        sheet.paste(orchid_tile(v), (i*S,0))
        INDEX[('月兰花海','-',v)] = i; i += 1
    assert i == IDX_BLACKTHORN, (i,IDX_BLACKTHORN)
    for fn,key in [(blackthorn_tile,'黑棘林'),(wildpine_tile,'野松林'),
                   (moonbamboo_tile,'月下竹林'),(thorn_tile,'刺棘林')]:
        for v in range(3):
            sheet.paste(fn(v), (i*S,0))
            INDEX[(key,'-',v)] = i; i += 1
    assert i == IDX_BUILDING, (i,IDX_BUILDING)
    for fn,key in [(building_tile,'橙色阁楼'),(gate_tile,'寨门'),
                   (arena_tile,'演武广场'),(board_tile,'悬赏榜')]:
        for v in range(3):
            sheet.paste(fn(v), (i*S,0))
            INDEX[(key,'-',v)] = i; i += 1
    assert i == IDX_FALL, (i,IDX_FALL)
    for v in range(4):                       # 瀑布 4 帧，帧号不是变体
        sheet.paste(fall_tile(v), (i*S,0))
        INDEX[('后山瀑布','-',v)] = i; i += 1
    assert i == IDX_CAVE, (i,IDX_CAVE)
    for v in range(3):
        sheet.paste(cave_tile(v), (i*S,0))
        INDEX[('花酒传承','-',v)] = i; i += 1
    assert i == N_SPRITE, (i,N_SPRITE)
    return sheet

# ── A 档 CSS（模块四叠加法 + 真 PNG 锐利放大） ───────────────────────────
WATER_SEL = ('html[data-qm-tile-art-style="pixel_a"] #mapGrid .tile[data-qm-art="water"],\n'
             'html[data-qm-tile-art-style="pixel_a"][data-qm-square] #mapGrid .tile[data-qm-art="water"],\n'
             'html[data-qm-tile-art-style="pixel_a"] .qm-art-board .tile[data-qm-art="water"]')
# ⚠ 逗号选择器列表里只给最后一项追加 ::after 会让前两项完全不匹配 ——
#   第 1 次实测「有动效的水格 0 / 两帧差 0.0」就是这个坑。逐项追加。
WATER_SEL_AFTER = ',\n'.join(x.strip() + '::after' for x in WATER_SEL.split(',\n'))

def _art_sel(art):
    return ('html[data-qm-tile-art-style="pixel_a"] #mapGrid .tile[data-qm-art="%s"],\n'
            'html[data-qm-tile-art-style="pixel_a"][data-qm-square] #mapGrid .tile[data-qm-art="%s"],\n'
            'html[data-qm-tile-art-style="pixel_a"] .qm-art-board .tile[data-qm-art="%s"]'
            % (art, art, art))
ROAD_SEL = _art_sel('road')
BONE_SEL = _art_sel('bone')
MEADOW_SEL = _art_sel('meadow')
BLACKTHORN_SEL = _art_sel('blackthorn')
WILDPINE_SEL = _art_sel('wildpine')
MOONBAMBOO_SEL = _art_sel('bamboo_moon')
THORN_SEL = _art_sel('thorn')
BUILDING_SEL = _art_sel('building')
GATE_SEL = _art_sel('gate')
ARENA_SEL = _art_sel('arena')
BOARD_SEL = _art_sel('board')
CAVE_SEL = _art_sel('cave')
FALL_SEL = _art_sel('waterfall')
# ⚠ 逗号选择器列表里只给最后一项追加 ::after 会让前两项完全不匹配 ——
#   第 1 次实测「有动效的水格 0」就是这个坑。逐项追加。
FALL_SEL_AFTER = ',\n'.join(x.strip() + '::after' for x in FALL_SEL.split(',\n'))
# 粒子层是两版共用的单一事实源：不在两个生成器里各写一份。
MOTES_CSS = open(os.path.join(HERE, 'styles', 'skins', 'qm_motes.css'),
                 encoding='utf-8').read()
MOTES_JS = open(os.path.join(HERE, 'styles', 'skins', 'qm_motes.js'),
                encoding='utf-8').read()

CSS_BEGIN = '/* ===== QM_TILE_ART_A_CSS_BEGIN ===== */'
CSS_END   = '/* ===== QM_TILE_ART_A_CSS_END ===== */'
JS_BEGIN  = '// ===== QM_TILE_ART_A_JS_BEGIN ====='
JS_END    = '// ===== QM_TILE_ART_A_JS_END ====='

def build_css():
    # ⚠ 必须带 [data-qm-tile] 且额外加 html[data-qm-square] 那一档：
    # 方格层 qm-square.css 有
    #   html[data-qm-square] #mapGrid .tile[data-qm-tile]{background-size:100% auto!important;background-position:center!important}
    # 特异性高于「不带 [data-qm-tile]」的通用选择器，会把 1408×64 雪碧图
    # 压成 64×2.9px 的一条细线 → 贴图看不见（第 1 次预览就踩了这个坑）。
    sel = ('html[data-qm-tile-art] #mapGrid .tile[data-qm-tile],\n'
           'html[data-qm-tile-art][data-qm-square] #mapGrid .tile[data-qm-tile],\n'
           'html[data-qm-tile-art] .qm-art-board .tile[data-qm-tile],\n'
           'html[data-qm-tile-art] .qm-art-board .tile')
    TEXT = ("color:#cdd8d4!important;"
            "text-shadow:-1px -1px 0 rgba(0,0,0,.92),1px -1px 0 rgba(0,0,0,.92),"
            "-1px 1px 0 rgba(0,0,0,.92),1px 1px 0 rgba(0,0,0,.92),"
            "0 2px 4px rgba(0,0,0,.95)!important;")
    css = CSS_BEGIN + '\n' + """/* A 档：真 64×64 像素位图雪碧图。1:1 不再是 2:1 拉伸，
   上下暗带消失；DPR=2 手机上 64 CSS px → 128 物理 px，pixelated 保持硬边。
   模块四步骤3：统一 inset 内阴影压边，替代跨格过渡贴图。 */
""" + sel + """{
  background-image:url("qm_tiles_pixel.png")!important;
  background-repeat:no-repeat!important;
  background-size:""" + str(SHEET_W) + """px """ + str(S) + """px!important;
  background-position:calc(var(--qm-sp,0) * -""" + str(S) + """px) 0!important;
  image-rendering:crisp-edges!important;
  image-rendering:pixelated!important;
  box-shadow:inset 0 0 4px rgba(0,0,0,.85)!important;
  /* 基线 .tile.danger/#8a3f37、.tile.deep/#6b2028、青色特殊格会露红/青框，
     与暗黑像素质感冲突；统一压成暗灰绿。玩家格用的是 outline（.tile.me），
     不受 border-color 影响，金色高亮仍保留。 */
  border-color:#222a24!important;
  transition:transform .055s ease-out,filter .055s ease-out!important;
  """ + TEXT + """
}
/* 未知名格 → 全图铺暗黑草地底（规范模块四步骤1），由 JS 写 --qm-sp=3 */
/* ── 第 2 批：水 = 蓝色波浪动效 ──────────────────────────────────────
   雪碧图 25..28 是 4 帧蓝色波浪。用 ::after 负层级承载动画：
   · 不碰 background-position 的 !important（CSS 动画压不过 !important 声明）
   · tile 建独立层叠上下文后，z-index:-1 的伪元素画在自身背景之上、文字之下
   · steps(4,end) 逐帧跳变，像素风不做平滑插值 */
""" + WATER_SEL + """{
  position:relative!important;isolation:isolate!important;
  background-color:#0b2740!important;border-color:#17405c!important;
}
""" + WATER_SEL_AFTER + """{
  content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
  background-image:url("qm_tiles_pixel.png");
  background-size:""" + str(SHEET_W) + """px 64px;
  background-repeat:repeat-x;
  background-position-x:""" + str(-IDX_WATER*S) + """px;
  image-rendering:crisp-edges;image-rendering:pixelated;
  animation:qmWaterPx .9s steps(4,end) infinite;
}
@keyframes qmWaterPx{
  from{background-position-x:""" + str(-IDX_WATER*S) + """px}
  to  {background-position-x:""" + str(-(IDX_WATER+4)*S) + """px}
}
/* ⚠ 收尾帧必须用 (IDX_WATER+4)*S = -1856，绝不能写 -N_SPRITE*S：
   雪碧图从 29 扩到 35/41 格后，-N_SPRITE*S 会把动画拖过路/白骨原/
   草甸/花海贴图，水格会播出别的地块。第 4 批实测前拦下的坑。 */
/* 路 / 白骨原 / 棕绿草甸：通用规则给的是暗绿边 #222a24，单独收边。
   只改 border-color，不碰 background-image（雪碧图由 --qm-sp 统一驱动）。 */
""" + ROAD_SEL + """{border-color:#5a421f!important;}
""" + BONE_SEL + """{border-color:#4a5155!important;}
""" + MEADOW_SEL + """{border-color:#3a3a1c!important;}
/* 第 5 批树林 4 组：同样单独收边，避免沿用通用暗绿边 */
""" + BLACKTHORN_SEL + """{border-color:#24282b!important;}
""" + WILDPINE_SEL + """{border-color:#2a3a1c!important;}
""" + THORN_SEL + """{border-color:#12281a!important;}
/* 第 6 批小寨 5 组橙棕建筑：单独收边，避免沿用通用暗绿边 */
""" + BUILDING_SEL + """{border-color:#7a3d16!important;}
""" + GATE_SEL + """{border-color:#5c3a1c!important;}
""" + ARENA_SEL + """{border-color:#7a3d16!important;}
""" + BOARD_SEL + """{border-color:#7a3d16!important;}
""" + CAVE_SEL + """{border-color:#7a3d16!important;}
/* ── 第 6 批：后山瀑布 = 蓝色水从上面流下来 ──────────────────────────
   雪碧图 65..68 是同一挂瀑布的 4 帧（亮水珠每帧下移 3px）。
   照水波的 ::after 负层级逐帧法：不碰 background-position 的 !important，
   steps(4,end) 跳变，像素风不做平滑插值。
   ⚠ 收尾帧固定 -(IDX_FALL+4)*S = -4416，绝不能写 -N_SPRITE*S。 */
""" + FALL_SEL + """{
  position:relative!important;isolation:isolate!important;
  background-color:#08121a!important;border-color:#2a3c48!important;
}
""" + FALL_SEL_AFTER + """{
  content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
  background-image:url("qm_tiles_pixel.png");
  background-size:""" + str(SHEET_W) + """px 64px;
  background-repeat:repeat-x;
  background-position-x:""" + str(-IDX_FALL*S) + """px;
  image-rendering:crisp-edges;image-rendering:pixelated;
  animation:qmFallPx .8s steps(4,end) infinite;
}
@keyframes qmFallPx{
  from{background-position-x:""" + str(-IDX_FALL*S) + """px}
  to  {background-position-x:""" + str(-(IDX_FALL+4)*S) + """px}
}
""" + MOTES_CSS + '\n' + CSS_END
    return css

def build_js():
    idx = json.dumps({'%s|%s|%d' % k: v for k,v in INDEX.items()}, ensure_ascii=False)
    kinds = json.load(open(os.path.join(HERE, '地块风格类型.json'), encoding='utf-8'))
    js = JS_BEGIN + """
(function(){
  'use strict';
  var IDX = """ + idx + """;
  var MOUNTAIN = new Set(""" + json.dumps(kinds['类别']['山'], ensure_ascii=False) + """);
  var WATER = new Set(""" + json.dumps(kinds['类别']['水'], ensure_ascii=False) + """);
  /* 第 3 批「细分」：路 / 白骨原各自独立贴图，不再混进草地底或过渡格。 */
  var ROAD_NAME = new Set(['路']);
  var BONE_NAME = new Set(['白骨原','白骨原·深处']);
  /* 第 4 批：平原剩余 8 名。草甸 4 名 / 花海 4 名各共用一套模板。 */
  var MEADOW_NAME = new Set(['豺狼领地','山鹿草甸','豺狼领地·深处','山鹿草甸·深处']);
  var ORCHID_NAME = new Set(['月兰花海','月兰花田','月兰花海·深处','月兰花田·深处']);
  /* 第 5 批：树林剩余 8 名，4 组各 2 名（普通 + 深处）。 */
  var BLACKTHORN_NAME = new Set(['黑棘林','黑棘林·深处']);
  var WILDPINE_NAME   = new Set(['野松林','野松林·深处']);
  var MOONBAMBOO_NAME = new Set(['月下竹林','月下竹林·深处']);
  var THORN_NAME      = new Set(['刺棘林','刺棘林·深处']);
  var DEEP_NAME = new Set(['豺狼领地·深处','山鹿草甸·深处','月兰花海·深处','月兰花田·深处',
                           '白骨原·深处','黑棘林·深处','野松林·深处','月下竹林·深处','刺棘林·深处']);
  /* 第 6 批：小寨 20 名。青茅山归山组（复用 22..24 深棕连绵山形），
     寨墙沿用既有 wood_tile 15..17，其余 18 名分 6 组。 */
  var QINGMAO_NAME = new Set(['青茅山']);
  var BUILDING_NAME = new Set(['蛊室','酒肆','学堂','客栈','商铺','家主阁',
      '花酒行商','熊家聚材坊','熊家酒场','醉肆','东坡养鱼鳞盘','东坡蜂箱','白家聚材坊']);
  var GATE_NAME = new Set(['寨门']);
  var ARENA_NAME = new Set(['演武广场']);
  var BOARD_NAME = new Set(['悬赏榜']);
  var FALL_NAME = new Set(['后山瀑布']);
  var CAVE_NAME = new Set(['花酒传承']);
  var ROOT=document.documentElement, grid=null, obs=null, tm=null, on=false;
  """ + MOTES_JS + """
  /* 第 6 批把 EDGE_ROAD 里 11 个功能格全部分出独立贴图，石板过渡格
     不再有人用；正则置空保留变量，避免改动兜底分支结构。 */
  var EDGE_ROAD = /^$/;

  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\\d+)c(\\d+)\\s+(.+?)(?:\\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function grassMode(p){
    var h=(p.r*7+p.c*13)%10;
    return h<3?'light':(h<7?'normal':'dark');
  }
  function spOf(p){
    var name=p.name, v, mode;
    if(name==='草地'){
      mode=grassMode(p); v=(p.r*31+p.c*17+name.length*11)%3;
      return IDX['草地|'+mode+'|'+v];
    }
    if(name==='竹林'||name==='竹林深处'||name==='寨墙'){
      v=(p.r*31+p.c*17+name.length*11)%3;
      return IDX[name+'|-|'+v];
    }
    v=(p.r*31+p.c*17+name.length*11)%3;
    if(MOUNTAIN.has(name)||QINGMAO_NAME.has(name)) return """ + str(IDX_MOUNTAIN) + """+v; /* 深棕山峦 22..24（青茅山归山） */
    if(WATER.has(name)) return """ + str(IDX_WATER) + """;             /* 水波首帧 25（动效由 CSS 逐帧） */
    if(ROAD_NAME.has(name)) return """ + str(IDX_ROAD) + """+v;       /* 黄棕路 29..31 */
    if(BONE_NAME.has(name)) return """ + str(IDX_BONE) + """+v;       /* 灰白白骨原 32..34 */
    if(MEADOW_NAME.has(name)) return """ + str(IDX_MEADOW) + """+v;   /* 棕绿草甸 35..37 */
    if(ORCHID_NAME.has(name)) return """ + str(IDX_ORCHID) + """+v;   /* 月兰花海 38..40 */
    if(BLACKTHORN_NAME.has(name)) return """ + str(IDX_BLACKTHORN) + """+v; /* 黑棘林 41..43 */
    if(WILDPINE_NAME.has(name)) return """ + str(IDX_WILDPINE) + """+v;   /* 野松林 44..46 */
    if(MOONBAMBOO_NAME.has(name)) return """ + str(IDX_MOONBAMBOO) + """+v;/* 月下竹林 47..49 */
    if(THORN_NAME.has(name)) return """ + str(IDX_THORN) + """+v;      /* 刺棘林 50..52 */
    if(BUILDING_NAME.has(name)) return """ + str(IDX_BUILDING) + """+v;  /* 橙色阁楼 53..55 */
    if(GATE_NAME.has(name)) return """ + str(IDX_GATE) + """+v;         /* 寨门 56..58 */
    if(ARENA_NAME.has(name)) return """ + str(IDX_ARENA) + """+v;       /* 擂台 59..61 */
    if(BOARD_NAME.has(name)) return """ + str(IDX_BOARD) + """+v;       /* 悬赏榜 62..64 */
    if(FALL_NAME.has(name)) return """ + str(IDX_FALL) + """;            /* 瀑布首帧 65（4 帧动效由 CSS 逐帧） */
    if(CAVE_NAME.has(name)) return """ + str(IDX_CAVE) + """+v;         /* 山洞 69..71 */
    /* 模块四步骤1+2：功能格用 60×60 内嵌石板过渡格，其余全图草地底 */
    if(EDGE_ROAD.test(name)) return IDX['EDGE|grass_road|0'];
    return IDX['草地|normal|0'];
  }
  function deco(el){
    if(!on||!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile'))return;
    var p=parse(el); if(!p)return;
    var v=spOf(p);
    if(v===undefined||v===null)v=IDX['草地|normal|0'];
    el.style.setProperty('--qm-sp',String(v));
    if(el.dataset.qmTile!==p.name)el.dataset.qmTile=p.name;
    var n=p.name, art='other';
    if(MOUNTAIN.has(n)||QINGMAO_NAME.has(n))art='mountain';
    else if(WATER.has(n))art='water';
    else if(ROAD_NAME.has(n))art='road';
    else if(BONE_NAME.has(n))art='bone';
    else if(MEADOW_NAME.has(n))art='meadow';
    else if(ORCHID_NAME.has(n))art='orchid';
    else if(BLACKTHORN_NAME.has(n))art='blackthorn';
    else if(WILDPINE_NAME.has(n))art='wildpine';
    else if(MOONBAMBOO_NAME.has(n))art='bamboo_moon';
    else if(THORN_NAME.has(n))art='thorn';
    else if(BUILDING_NAME.has(n))art='building';
    else if(GATE_NAME.has(n))art='gate';
    else if(ARENA_NAME.has(n))art='arena';
    else if(BOARD_NAME.has(n))art='board';
    else if(FALL_NAME.has(n))art='waterfall';
    else if(CAVE_NAME.has(n))art='cave';
    if(el.dataset.qmArt!==art)el.dataset.qmArt=art;
    var vv=String((p.r*31+p.c*17+p.name.length*11)%3);
    if(el.dataset.qmVar!==vv)el.dataset.qmVar=vv;
    if(DEEP_NAME.has(p.name))el.dataset.qmDeep='1';
    else if(el.dataset.qmDeep)delete el.dataset.qmDeep;
    if(p.name==='草地'){
      if(el.dataset.qmGrass!==grassMode(p))el.dataset.qmGrass=grassMode(p);
    }else if(el.dataset.qmGrass){delete el.dataset.qmGrass;}
    /* 月光两类共用粒子层：月兰花海 + 月下竹林（「跟月兰花海差不多」）。
       ⚠ 这是推断口径，用户只说了剪影换竹子、线条蓝色，未明说是否要粒子；
       不认可就把 'bamboo_moon' 从这行去掉，CSS 规则可留着不生效。 */
    if(art==='orchid'||art==='bamboo_moon')installMotes(el,p);
    else clearMotes(el);
  }
  function sweep(){
    if(!grid)grid=document.getElementById('mapGrid');
    if(!grid)return 0;
    var a=grid.querySelectorAll('.tile'),n=0;
    for(var i=0;i<a.length;i++){deco(a[i]);n++;}
    return n;
  }
  function start(){
    if(obs)return true;
    grid=document.getElementById('mapGrid'); if(!grid)return false;
    obs=new MutationObserver(function(recs){
      for(var i=0;i<recs.length;i++){
        var ns=recs[i].addedNodes;
        for(var j=0;j<ns.length;j++)deco(ns[j]);
      }
    });
    obs.observe(grid,{childList:true}); sweep(); return true;
  }
  var API={
    VERSION:'qm-tile-art/A-1.0',
    STYLE:'dark-pixel-1to1',
    SPRITE:'qm_tiles_pixel.png',
    sheetW:""" + str(SHEET_W) + """,
    count:""" + str(N_SPRITE) + """,
    on:function(){
      on=true; ROOT.setAttribute('data-qm-tile-art','1');
      if(!start()){
        var k=0,t=setInterval(function(){k++;if(start()||k>200)clearInterval(t);},100);
      }
      sweep();
      if(!tm)tm=setInterval(sweep,900);
      window.addEventListener('resize',sweep);
      return true;
    },
    off:function(){
      on=false; ROOT.removeAttribute('data-qm-tile-art');
      if(grid){var a=grid.querySelectorAll('.tile');
        for(var i=0;i<a.length;i++){a[i].style.removeProperty('--qm-sp');
          delete a[i].dataset.qmTile;delete a[i].dataset.qmGrass;
          delete a[i].dataset.qmArt;delete a[i].dataset.qmVar;
          delete a[i].dataset.qmDeep;clearMotes(a[i]);}}
      return true;
    },
    sweep:sweep, index:IDX,
    audit:function(){
      var g=document.getElementById('mapGrid');if(!g)return{gridFound:false};
      var a=g.querySelectorAll('.tile'),used={},n=0,motes=0;
      for(var i=0;i<a.length;i++){var v=a[i].style.getPropertyValue('--qm-sp');
        if(v!==''){n++;used[v]=(used[v]||0)+1;}
        motes+=a[i].querySelectorAll('.qm-mote').length;}
      return {on:on,decorated:n,distinctSprites:Object.keys(used).length,
              used:used,motes:motes};
    }
  };
  window.QM_TILE_ART=API;
  API.on();
})();
""" + JS_END
    return js

if __name__ == '__main__':
    sheet = build_sheet()
    p1 = os.path.join(OUT, 'qm_tiles_pixel.png')
    sheet.save(p1, 'PNG', optimize=True)
    css = build_css(); js = build_js()
    open(os.path.join(OUT,'qm_tile_art_pixel_a.css'),'w',encoding='utf-8').write(css)
    open(os.path.join(OUT,'qm_tile_art_pixel_a.js'),'w',encoding='utf-8').write(js)
    # 预览用：放到服务 ROOT（runtime/）一级路径，publicAllowed 放行 .png
    runtime_png = os.path.join(HERE,'runtime','qm_tiles_pixel.png')
    sheet.save(runtime_png,'PNG',optimize=True)
    # 雪碧图索引表
    open(os.path.join(OUT,'sprite_index.json'),'w',encoding='utf-8').write(
        json.dumps({'%s|%s|%d'%k:v for k,v in INDEX.items()},ensure_ascii=False,indent=2))
    print('雪碧图',sheet.size,os.path.getsize(p1),'B  sha256',
          hashlib.sha256(open(p1,'rb').read()).hexdigest()[:16])
    print('CSS',len(css),'B   JS',len(js),'B   索引',len(INDEX))
    print('产物目录',OUT)
