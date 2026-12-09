# -*- coding: utf-8 -*-
"""风格收敛 v2（2026-12-08）
================================================================================
用户口径：
  · 只保留两版：0.4 暗黑厚涂（「我之前明确要留的那一版」）+ A 档 1:1 真像素
  · 别的不做，清掉，不要影响我们
  · 默认显示原版的风格（= 基线 / 零贴图 / 零皮肤生效）
  · 切换入口最后做（本轮不做任何 UI 按钮）
  · 内嵌（皮肤 CSS 以 text/plain 内嵌进 client.html，封包时一起进安装包）
  · 下一版做山和水：山 = 山岳形态剪影；水 = 蓝色为主 + 波浪动效

产物：
  styles/skins/dark.css        0.4 暗黑厚涂 + 山/水（内联 SVG data URI）
  styles/skins/pixel_a.css     A 档像素 + 山/水（来自 tile_art_pixel_png.py）
  styles/skins/qm_skins.js     单实例注册表（1 style / 1 IIFE / 1 observer）
  styles/skins/qm_skins_block.html  两块 text/plain + 注册表，供骨架内嵌
  styles/base/client.html      活跃骨架：基线 + 主题框架 + 方格层 + 注册表，
                               不含任何贴图块、不含切换入口
  runtime/qm_tiles_pixel.png   29 格雪碧图（预览服务用）

清理：把 0.5 SVG 像素版及早期卡通/水墨相关生成器移入 _弃用_风格/（移动不删除）。
"""
import os, re, json, base64, shutil, hashlib, math

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, 'styles', 'skins')
os.makedirs(SK, exist_ok=True)
KINDS = json.load(open(os.path.join(HERE, '地块风格类型.json'), encoding='utf-8'))
MTN = KINDS['类别']['山']; WAT = KINDS['类别']['水']
# 粒子层：CSS 与 JS 都是两版共用的单一事实源，不在两个生成器里各写一份。
MOTES_CSS = open(os.path.join(SK, 'qm_motes.css'), encoding='utf-8').read()
MOTES_JS = open(os.path.join(SK, 'qm_motes.js'), encoding='utf-8').read()

def uri(svg):
    s = re.sub(r'\s+', ' ', svg.strip()).replace('"', "'")
    return 'data:image/svg+xml;base64,' + base64.b64encode(s.encode('utf-8')).decode('ascii')

# ── 暗黑厚涂版：水墨山水画的「山形语言」，但不用水墨色彩 ───────────────
# 用户 2026-12-08：「山岳太过尖锐单调，要那种水墨山水画的山岳，有起伏，
#   但是不要水墨的颜色风格」→ 要的是**构图 / 山形**：连绵起伏的圆润山峦、
#   远中近三层、层间云气隔断、坡面皴点；不要的是黑白灰宣纸 / 晕染 / 飞白 /
#   细线墨描。颜色继续用暗黑厚涂的深青灰冷调 + 渐变 + 暗角 + 颗粒。
import math
# 与像素版 MTN_LAYERS 同构（两个生成器各自独立，不互相 import）：
# 每层 = (基线y, 圆顶余弦包[(峰心x,半宽,抬升)], 山体色, 脊线受光色, 云气y)
# 三层各 2~3 个圆顶峰、峰位逐层错开 → 峰谷交替的连绵天际线。
# 色板改**深棕**（用户 2026-12-08「山的色系不要绿色，改成深棕色」）：
#   暖褐 R>G>B，压暗到比黄棕路低一档明度，与蓝色水、黄棕路、灰白白骨原
#   四色系互不混淆。不做绿、不做黑白灰宣纸水墨色。
MTN_LAYERS_SVG = [
    [
        (38, [(8,18,13),(31,20,16),(53,17,11)], '#2a1c12', '#523722', 27),
        (50, [(17,19,17),(44,21,18),(62,15,9)], '#402b1a', '#6d4a2c', 41),
        (63, [(4,17,12),(29,19,15),(55,18,12)], '#1c130c', '#3d2918', 55),
    ],
    [
        (37, [(11,19,14),(35,21,15),(56,17,11)], '#2a1c12', '#523722', 26),
        (49, [(6,18,15),(33,20,18),(58,17,11)], '#402b1a', '#6d4a2c', 40),
        (63, [(15,18,13),(41,20,16),(60,16,10)], '#1c130c', '#3d2918', 54),
    ],
    [
        (39, [(6,17,12),(28,20,17),(50,18,13)], '#2a1c12', '#523722', 28),
        (51, [(14,19,16),(39,21,18),(61,15,10)], '#402b1a', '#6d4a2c', 42),
        (63, [(9,18,13),(34,19,15),(57,17,12)], '#1c130c', '#3d2918', 56),
    ],
]

def _ridge_pts(base, bumps):
    """余弦圆顶包叠加 → 峰顶导数为 0，连绵起伏无尖角。每 2px 采样。"""
    pts=[]
    for x in range(0,65,2):
        h=0.0
        for cx,half,amp in bumps:
            dx=abs(x-cx)
            if dx<half: h+=amp*(0.5+0.5*math.cos(math.pi*dx/half))
        pts.append((x, base-h))
    return pts

def _smooth_ridge_path(pts):
    """二次贝塞尔平滑脊线，闭合到底边成山体填充路径。"""
    d='M0,64 L0,%.1f '%pts[0][1]
    for i in range(1,len(pts)):
        x0,y0=pts[i-1];x1,y1=pts[i]
        mx=(x0+x1)/2; my=(y0+y1)/2
        d+='Q%.1f,%.1f %.1f,%.1f '%(mx,my-0.55,x1,y1)
    return d+'L64,64 Z'

def _ridge_stroke(pts):
    """同一条脊线单独描边（受光带）。"""
    d='M0,%.1f '%pts[0][1]
    for i in range(1,len(pts)):
        x0,y0=pts[i-1];x1,y1=pts[i]
        mx=(x0+x1)/2; my=(y0+y1)/2
        d+='Q%.1f,%.1f %.1f,%.1f '%(mx,my-0.55,x1,y1)
    return d

def mountain_svg(v):
    out = []
    # 冷调天幕 + 暗角（保持暗黑厚涂取向；**不是**宣纸黑白灰）
    out.append("<defs><linearGradient id='sky' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='#160e09'/><stop offset='.55' stop-color='#24170e'/>"
               "<stop offset='1' stop-color='#0c0705'/></linearGradient>"
               "<radialGradient id='vig'><stop offset='.68' stop-color='#000' stop-opacity='0'/>"
               "<stop offset='1' stop-color='#000' stop-opacity='.36'/></radialGradient>"
               "<linearGradient id='fog' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='#160e09' stop-opacity='.46'/>"
               "<stop offset='1' stop-color='#160e09' stop-opacity='0'/>"
               "</linearGradient></defs>")
    out.append("<rect width='64' height='64' fill='url(#sky)'/>")
    # 天幕暖褐雾点（低对比，不是飞白）
    for k in range(0,64,4):
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='#49301c' opacity='.30'/>" %
                   (k, 5+(k+v*3)%9))

    # 远 → 中 → 近三层，逐层覆盖，形成山水画的层叠与「云隔断」
    for li,(base,bumps,col,lit,fog_y) in enumerate(MTN_LAYERS_SVG[v]):
        pts=_ridge_pts(base,bumps)
        # 块面：整层填充到格底，后层覆盖前层下部 → 远中近层叠
        out.append("<path d='%s' fill='%s'/>" % (_smooth_ridge_path(pts),col))
        # 脊线只留 1px 极弱受光边，不画宽亮带（宽亮带会把山看成波浪）
        out.append("<path d='%s' fill='none' stroke='%s' stroke-width='1' "
                   "opacity='.34'/>" % (_ridge_stroke(pts),lit))
        # 坡面皴点：稀疏短横块暗示层次（低对比冷色，不是墨线飞白）
        for k in range(5):
            x=(k*11+v*5+li*9)%60
            y=pts[min(32,x//2)][1]+6+((k*5+li*3)%9)
            if y<60:
                out.append("<rect x='%d' y='%.1f' width='%d' height='1' "
                           "fill='%s' opacity='.26'/>"%(x,y,2+(k%2),lit))
        # 层间云气：柔和渐变窄带（不是硬横条、不是白色留白）
        out.append("<rect x='0' y='%d' width='64' height='6' fill='url(#fog)'/>"%fog_y)

    # 山脚冷雾 + 颗粒 + 暗角
    out.append("<rect x='0' y='58' width='64' height='6' fill='#0c0705' opacity='.70'/>")
    for k in range(0,64,3):
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='#49301c' opacity='.22'/>"%
                   (k, 58+(k+v*5)%5))
    out.append("<rect width='64' height='64' fill='url(#vig)'/>")
    out.append("<rect x='0' y='0' width='64' height='1' fill='#24170e'/>")
    out.append("<rect x='0' y='63' width='64' height='1' fill='#24170e'/>")
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

# ── 暗黑厚涂版：蓝色波浪（1 个周期 = 64px，可无缝平移） ───────────────
def water_svg():
    out = []
    out.append("<defs><linearGradient id='w' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='#0a2135'/><stop offset='.5' stop-color='#123c5c'/>"
               "<stop offset='1' stop-color='#081c2e'/></linearGradient></defs>")
    out.append("<rect width='64' height='64' fill='url(#w)'/>")
    for base, amp, col, sw, phase in [(19,4,'#1d5a80',2,0),
                                      (37,5,'#2a7299',2,1.1),
                                      (54,3,'#174c6d',2,2.2)]:
        pts = []
        for x in range(0, 65, 2):
            y = base + amp*math.sin(2*math.pi*x/64 + phase)
            pts.append('%d,%.1f' % (x, y))
        out.append("<polyline points='%s' fill='none' stroke='%s' stroke-width='%d' "
                   "opacity='.85'/>" % (' '.join(pts), col, sw))
    # 泡沫点（冷蓝，不用白）
    for x,y in [(6,17),(22,36),(41,53),(57,20)]:
        out.append("<rect x='%d' y='%d' width='3' height='1' fill='#3c86ab' opacity='.55'/>" % (x,y))
    # 左/右边缘必须对齐才能无缝循环：渐变本身水平不变，OK
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

# ── 第 3 批：路 / 白骨原（暗黑厚涂版，各 3 套 1:1 SVG） ───────────────
# 用户：「做路和白骨原，现在的需要细分，路要主要是黄棕色，有石子点缀，
#        白骨原配色灰白，做一些白骨或骷髅点缀」
ROAD_SVG_COL = ['#4a3719','#6b5027','#8a6a3a','#a98a50','#c2a265']
BONE_SVG_COL = ['#23272b','#3b4146','#5d646a','#9aa0a0','#c9ccc8']

def road_svg(v):
    """黄棕土路：渐变底 + 两条车辙 + 土纹 + 冷灰石子（点缀，不抢主色）。"""
    c0,c1,c2,c3,c4 = ROAD_SVG_COL
    out = []
    out.append("<defs><linearGradient id='rg' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.45' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(c1,c2,c1))
    out.append("<rect width='64' height='64' fill='url(#rg)'/>")
    # 横向浅土纹（不做贯通竖带 —— 第一版看成木柱/栅栏，已推翻）
    for k in range(5):
        y=9+k*11+v*2
        out.append("<rect x='0' y='%d' width='64' height='1' fill='%s' opacity='.45'/>"%(y,c0))
        x0=(k*13+v*7)%42
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s' opacity='.38'/>"%
                   (x0,y+1,18+(k%3)*4,c3))
    # 土纹短横
    for k in range(9):
        x=(k*7+v*5)%60; y=(k*11+v*3)%56+4
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s' opacity='.40'/>"%
                   (x,y,3+(k%3),c3))
    # 冷灰石子：暗面 + 亮面 + 阴影，少量
    stones=[[(9,20,6),(38,46,5),(54,12,4),(24,57,5),(46,30,4)],
            [(16,10,5),(45,32,6),(6,50,4),(52,55,5),(30,22,4)],
            [(28,16,6),(8,38,5),(50,24,4),(34,52,6),(18,30,5)]][v]
    for x,y,w in stones:
        h=max(3,w-2)
        out.append("<rect x='%d' y='%d' width='%d' height='%d' fill='#7a776e'/>"%(x,y,w,h))
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='#a5a196'/>"%(x,y,w))
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='#4a4943' opacity='.8'/>"%
                   (x,y+h-1,w))
    out.append("<rect width='64' height='64' fill='none' stroke='#2a1f10' stroke-width='1'/>")
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

def bone_svg(v):
    """灰白白骨原：暗灰冷底 + 骨白骷髅 / 交叉长骨，骨白只占小面积不刺眼。"""
    c0,c1,c2,c3,c4 = BONE_SVG_COL
    out = []
    out.append("<defs><linearGradient id='bg' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.5' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(c1,c0,c1))
    out.append("<rect width='64' height='64' fill='url(#bg)'/>")
    # 地面灰白骨屑
    for k in range(10):
        x=(k*9+v*5)%60; y=(k*7+v*3)%54+5
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s' opacity='.38'/>"%
                   (x,y,2+(k%3),c3))
    def skull(cx,cy,s):
        # 圆颅 + 两黑眼窝 + 鼻孔 + 牙列
        w,h=10*s,9*s
        out.append("<rect x='%d' y='%d' width='%d' height='%d' rx='%d' fill='%s'/>"%
                   (cx-w//2,cy-h//2,w,h,2*s,c4))
        out.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>"%
                   (cx-3*s,cy-1*s,2*s,2*s,c0))
        out.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>"%
                   (cx+1*s,cy-1*s,2*s,2*s,c0))
        out.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>"%
                   (cx,cy+1*s,1*s,1*s,c0))
        out.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>"%
                   (cx-2*s,cy+3*s,4*s,1*s,c4))
        for k in (-2*s,0,2*s):
            out.append("<rect x='%d' y='%d' width='1' height='%d' fill='%s'/>"%
                       (cx+k,cy+3*s,1*s,c0))
    def longbone(x1,y1,x2,y2):
        out.append("<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='%s' stroke-width='3'/>"%
                   (x1,y1,x2,y2,c4))
        for bx,by in [(x1,y1),(x2,y2)]:
            out.append("<rect x='%d' y='%d' width='5' height='3' rx='1' fill='%s'/>"%
                       (bx-2,by-1,c4))
    if v==0:
        longbone(10,48,30,38); longbone(12,38,30,50); skull(45,26,2)
    elif v==1:
        skull(20,24,2); longbone(34,44,58,32); longbone(34,32,58,46); skull(48,54,1)
    else:
        longbone(8,30,26,20); longbone(10,20,26,32); skull(42,34,2); skull(54,52,1)
    out.append("<rect width='64' height='64' fill='none' stroke='#101215' stroke-width='1'/>")
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

# ── 第 4 批：棕绿草甸 / 月兰花海（暗黑厚涂版 1:1 SVG） ────────────────
# 与像素版同构：草甸以草地为模板换棕绿 + 加密草丛；花海黑底 + 浅蓝兰花线条。
MEADOW_SVG_COL = ['#100e07','#22200f','#3a3a1c','#4f4f28','#62623a']
ORCHID_SVG_BG  = ['#03050a','#070b14','#0b1220','#101a2c']
# 第一稿线条太亮太密 → 整屏看成冰晶/树枝雪花，已推翻：压暗中蓝、
# 只在花瓣尖端留浅蓝，并补一层暗蓝花点阵营造「花海」。
ORCHID_SVG_LN  = ['#2f5a80','#4a7fa8','#6fa8cf','#9fd0ee']

def _grass_sprite(cx, base, scale, dark, lit):
    """一丛细长草叶（5 叶），暗黑厚涂版用 1~2px rect 折线。"""
    out=[]
    for dx,h,lean in [(-4,9,-4),(0,13,1),(3,9,4),(6,7,5),(-7,6,-3)]:
        H=max(3,round(h*scale)); L=round(lean*scale)
        for k in range(H):
            yy=base-k
            xx=cx+dx+round(L*(k/max(1,H-1)))
            out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                       (xx,yy,2 if k<H-1 else 1, lit if k>H-3 else dark))
    return ''.join(out)

def meadow_svg(v):
    """棕绿草甸：草地模板 + 棕绿色板 + 5~6 丛草（比草地版 2~3 丛密一倍）。"""
    p0,p1,p2,p3,p4 = MEADOW_SVG_COL
    out=[]
    out.append("<defs><linearGradient id='mg' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.5' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(p1,p0,p1))
    out.append("<rect width='64' height='64' fill='url(#mg)'/>")
    out.append("<rect x='0' y='54' width='64' height='6' fill='%s' opacity='.8'/>"%p2)
    clumps=[[(6,58,.80),(20,60,1.05),(35,58,.72),(49,60,1.15),(60,58,.65),(28,54,.60)],
            [(4,60,.90),(16,56,1.10),(30,60,.85),(44,56,1.20),(57,60,.75),(22,52,.70)],
            [(8,56,.95),(22,60,.80),(36,56,1.15),(50,60,.90),(61,56,.70),(14,52,.65)]][v]
    for cx,base,sc in clumps:
        out.append(_grass_sprite(cx,base,sc,p1,p3))
    # 碎岩 + 土面短横
    for x,y,w in [(12,52,6),(38,50,5),(52,55,4)]:
        out.append("<rect x='%d' y='%d' width='%d' height='3' fill='%s'/>"%(x,y,w,p2))
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%(x,y,w,p3))
    for k in range(7):
        x=(k*9+v*5)%58; y=46+(k*5+v*3)%12
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s' opacity='.6'/>"%
                   (x,y,3+(k%2),p2))
    out.append("<rect width='64' height='64' fill='none' stroke='%s' stroke-width='1'/>"%p0)
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

def _orchid_bloom_svg(cx, cy, col, tip):
    """**可辨认的五瓣兰花轮廓**（9×8px）：上萼 / 两侧萼 / 两花瓣 / 唇瓣，
    只描边不填充，中间留黑 → 剪影线条。第一稿放射折线像雪花，已推翻。"""
    d=("M%d,%d l-1,1 l1,1 M%d,%d l-3,-1 l1,2 M%d,%d l3,-1 l-1,2 "
       "M%d,%d l-2,2 l2,0 M%d,%d l2,2 l-2,0 M%d,%d l2,0")%(
       cx,cy-5, cx-2,cy-2, cx+2,cy-2, cx-2,cy+1, cx+2,cy+1, cx-1,cy+3)
    return ("<path d='%s' fill='none' stroke='%s' stroke-width='1'/>"
            "<rect x='%d' y='%d' width='1' height='1' fill='%s'/>")%(d,col,cx,cy,tip)

def _orchid_sprite(x, base, h, lean, col, tip):
    """一株兰花：细长微弯花莛 + 2 片弧形叶 + 顶端一朵五瓣花。"""
    out=[]
    topx=x+lean; topy=base-h
    pts=[]
    for k in range(0,h+1,2):
        pts.append('%d,%d'%(x+round(lean*(k/h)**1.5), base-k))
    out.append("<polyline points='%s' fill='none' stroke='%s' stroke-width='1'/>"%
               (' '.join(pts),col))
    out.append(_orchid_bloom_svg(topx,topy-1,col,tip))
    for dirn in (-1,1):
        out.append("<polyline points='%d,%d %d,%d %d,%d' fill='none' stroke='%s' "
                   "stroke-width='1'/>"%(x,base-2, x+dirn*4,base-4,
                                          x+dirn*8,base-6, col))
    return ''.join(out)

def orchid_svg(v):
    """月光下的蓝色花海：黑色底调 + 浅蓝兰花剪影线条 + 暗蓝花点阵。
    动态淡蓝粒子由 qm_motes.css/js 注入 DOM，不烘焙进 SVG。"""
    b0,b1,b2,b3 = ORCHID_SVG_BG
    l0,l1,l2,l3 = ORCHID_SVG_LN
    out=[]
    out.append("<defs><linearGradient id='og' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.55' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(b0,b1,b2))
    out.append("<rect width='64' height='64' fill='url(#og)'/>")
    for k in range(0,64,5):
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s' opacity='.5'/>"%
                   (k,6+(k+v*3)%9,b3))
    out.append("<rect x='0' y='50' width='64' height='1' fill='%s' opacity='.45'/>"%b3)
    # 暗蓝小花点阵：一片花海而不是几根孤枝
    for k in range(20):
        x=(k*7+v*3)%62; y=40+(k*11+v*5)%18
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s'/>"%(x,y,l0))
        if k%5==0:
            out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s'/>"%(x,y-1,l1))
    plants=[[(16,58,27,-3),(45,60,30,3)],
            [(11,60,24,2),(32,58,31,-3),(55,60,22,2)],
            [(14,58,30,3),(44,60,26,-2)]][v]
    for i,(x,base,h,lean) in enumerate(plants):
        out.append(_orchid_sprite(x,base,h,lean, l2 if i==0 else l1, l3 if i<2 else l2))
    # 远处更暗的小花（层次）
    for x,y in [(6,44),(58,46),(26,38)]:
        out.append(_orchid_bloom_svg(x,y,l0,l1))
    out.append("<rect width='64' height='64' fill='none' stroke='#03050a' stroke-width='1'/>")
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

# ── 第 5 批：树林剩余 8 名（暗黑厚涂版 1:1 SVG，4 组 × 3 套） ─────────
BLACKTHORN_SVG = ['#0a0b0c','#16191b','#24282b','#34393d','#454b50']
WILDPINE_SVG   = ['#0c1208','#1a2612','#2a3a1c','#3d5028','#516636']
MOONBAMBOO_SVG_BG  = ORCHID_SVG_BG
MOONBAMBOO_SVG_LN  = ORCHID_SVG_LN
THORN_SVG      = ['#040c08','#0a1a10','#12281a','#1c3a24','#285030']
# 藤蔓专用亮绿（第一稿用 p2/p3 在深绿底上隐形，已推翻）
THORN_VINE_SVG = '#3a6e42'
THORN_TIP_SVG  = '#548858'

def _dead_tree_svg(cx,base,h,lean,dark,rim):
    out=[]
    pts=[]
    for k in range(0,h+1,2):
        pts.append('%d,%d'%(cx+round(lean*(k/h)**1.3),base-k))
    out.append("<polyline points='%s' fill='none' stroke='%s' stroke-width='2'/>"%
               (' '.join(pts),dark))
    tx=cx+lean
    for yo,dirn,ln in [(h//3,-1,7),(h//2,1,9),(h*2//3,-1,6)]:
        out.append("<polyline points='%d,%d %d,%d' fill='none' stroke='%s' "
                   "stroke-width='2'/>"%(tx,base-yo,tx+dirn*ln,base-yo-ln,dark))
        out.append("<rect x='%d' y='%d' width='1' height='2' fill='%s'/>"%
                   (tx+dirn*ln,base-yo-ln,rim))
    return ''.join(out)

def blackthorn_svg(v):
    """黑灰色为主 + 枯棘树林剪影点缀（底中灰、树近黑，剪影要读得出）。"""
    p0,p1,p2,p3,p4=BLACKTHORN_SVG
    out=[]
    out.append("<defs><linearGradient id='bt' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.5' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(p2,p1,p2))
    out.append("<rect width='64' height='64' fill='url(#bt)'/>")
    for k in range(0,64,4):
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s' opacity='.45'/>"%
                   (k,4+(k+v*3)%9,p3))
    trees=[[(12,60,30,-3),(33,60,38,3),(54,60,26,-2)],
           [(8,60,26,2),(28,60,36,-3),(50,60,31,2)],
           [(14,60,35,3),(36,60,28,-2),(57,60,33,2)]][v]
    for i,(cx,base,h,lean) in enumerate(trees):
        out.append(_dead_tree_svg(cx,base,h,lean,p0,p4 if i==0 else p3))
    for x,y,w in [(6,56,5),(24,58,4),(44,55,6)]:
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%(x,y,w,p2))
    out.append("<rect width='64' height='64' fill='none' stroke='%s' stroke-width='1'/>"%p0)
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

def _pine_svg(cx,base,h,dark,lit):
    out=["<rect x='%d' y='%d' width='2' height='%d' fill='%s'/>"%
         (cx,base-h//3,h//3+1,dark)]
    for li in range(4):
        top=base-h+li*(h//5);half=3+li*3
        out.append("<polygon points='%d,%d %d,%d %d,%d' fill='%s'/>"%
                   (cx,top,cx-half,top+h//4,cx+half,top+h//4,dark))
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                   (cx-half+1,top+h//4-1,2*half-1,lit if li%2==0 else dark))
    return ''.join(out)

def wildpine_svg(v):
    """绿棕色为主 + 松树点缀。"""
    p0,p1,p2,p3,p4=WILDPINE_SVG
    out=[]
    out.append("<defs><linearGradient id='wp' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.5' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(p1,p0,p1))
    out.append("<rect width='64' height='64' fill='url(#wp)'/>")
    out.append("<rect x='0' y='50' width='64' height='10' fill='%s' opacity='.65'/>"%p2)
    pines=[[(13,58,30),(34,60,38),(55,58,27)],
           [(9,60,26),(29,58,37),(50,60,32)],
           [(15,58,36),(37,60,28),(57,58,33)]][v]
    for i,(cx,base,h) in enumerate(pines):
        out.append(_pine_svg(cx,base,h,p0 if i%2 else p1,p2))
    for k in range(6):
        x=(k*11+v*5)%60;y=52+(k*3)%8
        out.append("<rect x='%d' y='%d' width='2' height='1' fill='%s'/>"%(x,y,p2))
    out.append("<rect width='64' height='64' fill='none' stroke='%s' stroke-width='1'/>"%p0)
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

def _bamboo_svg(x,base,h,lean,col,tip):
    out=[];pts=[]
    for k in range(0,h+1,2):
        pts.append('%d,%d'%(x+round(lean*(k/h)**1.6),base-k))
    out.append("<polyline points='%s' fill='none' stroke='%s' stroke-width='1'/>"%
               (' '.join(pts),col))
    for k in range(8,h,8):                 # 明显竹节
        xx=x+round(lean*(k/h)**1.6)
        out.append("<rect x='%d' y='%d' width='3' height='1' fill='%s'/>"%(xx-1,base-k,tip))
    # 「个」字下垂披针叶：2 个节位，左右各一枚（不堆花穗、不画水平十字）
    for frac in (.46,.74):
        yy=base-round(h*frac);xx=x+round(lean*frac**1.6)
        for dirn in (-1,1):
            out.append("<polyline points='%d,%d %d,%d' fill='none' stroke='%s' "
                       "stroke-width='1'/>"%(xx,yy,xx+dirn*9,yy+3,tip))
            out.append("<polyline points='%d,%d %d,%d' fill='none' stroke='%s' "
                       "stroke-width='1'/>"%(xx+dirn*4,yy+1,xx+dirn*9,yy+3,col))
    return ''.join(out)

def moonbamboo_svg(v):
    """跟月兰花海差不多：黑蓝底 + **蓝色竹子剪影线条**（不是兰花）。
    复用同一套月光粒子层，由注册表按 art 注入，不烘焙进 SVG。"""
    b0,b1,b2,b3=MOONBAMBOO_SVG_BG
    l0,l1,l2,l3=MOONBAMBOO_SVG_LN
    out=[]
    out.append("<defs><linearGradient id='mb' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.55' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(b0,b1,b2))
    out.append("<rect width='64' height='64' fill='url(#mb)'/>")
    for k in range(0,64,5):
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s' opacity='.5'/>"%
                   (k,6+(k+v*3)%9,b3))
    out.append("<rect x='0' y='50' width='64' height='1' fill='%s' opacity='.45'/>"%b3)
    canes=[[(13,60,38,-2),(31,60,46,2),(50,60,34,-2),(60,60,26,1)],
           [(9,60,32,2),(26,60,44,-2),(45,60,39,2),(58,60,29,-1)],
           [(15,60,44,2),(34,60,35,-2),(52,60,42,2),(62,60,25,-1)]][v]
    for i,(x,base,h,lean) in enumerate(canes):
        out.append(_bamboo_svg(x,base,h,lean, l2 if i==0 else l1, l3 if i<2 else l2))
    for x,h in [(5,22),(22,18),(41,20)]:
        out.append(_bamboo_svg(x,58,h,0,l0,l1))
    for k in range(5):
        x=(k*13+v*7)%60;y=54+(k*3)%7
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s' opacity='.65'/>"%
                   (x,y,2+(k%2),l0))
    out.append("<rect width='64' height='64' fill='none' stroke='#03050a' stroke-width='1'/>")
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

def _vine_svg(x0,y0,ln,col,tip):
    import math
    pts=[]
    for k in range(0,ln+1,2):
        t=k/ln
        pts.append('%d,%d'%(x0+round(14*math.sin(2.6*math.pi*t)),y0-round(t*30)))
    out=["<polyline points='%s' fill='none' stroke='%s' stroke-width='2'/>"%
         (' '.join(pts),col)]
    for k in range(0,ln,6):
        t=k/ln
        xx=x0+round(14*math.sin(2.6*math.pi*t));yy=y0-round(t*30)
        out.append("<rect x='%d' y='%d' width='1' height='3' fill='%s'/>"%(xx+2,yy-2,tip))
    for k in range(3,ln,9):
        t=k/ln
        xx=x0+round(14*math.sin(2.6*math.pi*t));yy=y0-round(t*30)
        out.append("<rect x='%d' y='%d' width='3' height='1' fill='%s'/>"%(xx+2,yy,tip))
    return ''.join(out)

def thorn_svg(v):
    """深绿为主 + 藤蔓点缀。"""
    p0,p1,p2,p3,p4=THORN_SVG
    out=[]
    out.append("<defs><linearGradient id='th' x1='0' y1='0' x2='0' y2='1'>"
               "<stop offset='0' stop-color='%s'/><stop offset='.5' stop-color='%s'/>"
               "<stop offset='1' stop-color='%s'/></linearGradient></defs>"%(p1,p0,p1))
    out.append("<rect width='64' height='64' fill='url(#th)'/>")
    vines=[[(10,58),(30,60),(50,58)],[(7,60),(27,58),(47,60)],
           [(13,58),(33,60),(53,58)]][v]
    for i,(x,y) in enumerate(vines):
        out.append(_vine_svg(x,y,28+i*3,
                             THORN_VINE_SVG if i==0 else THORN_TIP_SVG,
                             THORN_TIP_SVG if i==0 else THORN_VINE_SVG))
    for k in range(7):
        x=(k*9+v*5)%58;y=50+(k*5)%10
        out.append("<rect x='%d' y='%d' width='3' height='1' fill='%s'/>"%(x,y,p2))
    out.append("<rect width='64' height='64' fill='none' stroke='%s' stroke-width='1'/>"%p0)
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

# ── 第 6 批：小寨 6 组（暗黑厚涂版 1:1 SVG，与像素版同构） ────────────
ORANGE_SVG = ['#120a05','#2a1508','#4a2410','#7a3d16','#c5762a']
WOOD_SVG   = ['#0e0905','#20130a','#3a2412','#5c3a1c','#8a5a2c']
FALL_ROCK_SVG  = ['#080d12','#111a22','#1c2933','#2a3c48']
FALL_WATER_SVG = ['#266e9e','#4096c4','#6ebee2','#aadcf4']

def _og(v,pal):
    """橙棕底分带（不用 linearGradient，避免 url(#) 编码坑）。"""
    p0,p1,p2,p3,p4=pal
    return ("<rect width='64' height='14' fill='%s'/>"
            "<rect y='14' width='64' height='20' fill='%s'/>"
            "<rect y='34' width='64' height='17' fill='%s'/>"
            "<rect y='51' width='64' height='9' fill='%s'/>"
            "<rect y='60' width='64' height='4' fill='%s'/>"
            "<rect y='58' width='64' height='1' fill='%s'/>")%(p1,p0,p1,p2,p0,p2)

def _pavilion_svg(cx,dark,rim,glow):
    out=["<rect x='%d' y='56' width='32' height='3' fill='%s'/>"%(cx-16,dark),
         "<rect x='%d' y='53' width='28' height='3' fill='%s'/>"%(cx-14,rim)]
    for dx in (-12,-4,6,12):
        out.append("<rect x='%d' y='44' width='2' height='10' fill='%s'/>"%(cx+dx,dark))
    out.append("<rect x='%d' y='47' width='6' height='7' fill='%s'/>"%(cx-3,glow))
    out.append("<rect x='%d' y='41' width='36' height='3' fill='%s'/>"%(cx-18,dark))
    out.append("<rect x='%d' y='39' width='4' height='2' fill='%s'/>"%(cx-20,rim))
    out.append("<rect x='%d' y='39' width='4' height='2' fill='%s'/>"%(cx+16,rim))
    for dx in (-9,0,8):
        out.append("<rect x='%d' y='30' width='2' height='10' fill='%s'/>"%(cx+dx,dark))
    out.append("<rect x='%d' y='33' width='4' height='5' fill='%s'/>"%(cx-2,glow))
    out.append("<rect x='%d' y='27' width='28' height='3' fill='%s'/>"%(cx-14,dark))
    out.append("<rect x='%d' y='25' width='4' height='2' fill='%s'/>"%(cx-16,rim))
    out.append("<rect x='%d' y='25' width='4' height='2' fill='%s'/>"%(cx+12,rim))
    out.append("<rect x='%d' y='20' width='2' height='5' fill='%s'/>"%(cx-1,dark))
    out.append("<rect x='%d' y='19' width='4' height='1' fill='%s'/>"%(cx-2,rim))
    return ''.join(out)

def _wrap(inner, stroke='#120a05'):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" preserveAspectRatio="none">'\
           + inner + "<rect width='64' height='64' fill='none' stroke='%s' stroke-width='1'/>"%stroke + '</svg>'

def building_svg(v):
    """主色调橙色 + 阁楼剪影（13 个功能格共用 3 套）。"""
    p0,p1,p2,p3,p4=ORANGE_SVG
    out=[_og(v,ORANGE_SVG), _pavilion_svg(32+(v-1)*3,p0,p4,p3),
         _pavilion_svg(8+v*2,p1,p2,p2)]
    return uri(_wrap(''.join(out)))

def gate_svg(v):
    """寨门：双开木门。"""
    p0,p1,p2,p3,p4=WOOD_SVG
    out=[_og(v,WOOD_SVG),
         "<rect x='10' y='24' width='5' height='36' fill='%s'/>"%p2,
         "<rect x='49' y='24' width='5' height='36' fill='%s'/>"%p2,
         "<rect x='8' y='19' width='48' height='5' fill='%s'/>"%p3,
         "<rect x='5' y='16' width='54' height='3' fill='%s'/>"%p2,
         "<rect x='3' y='14' width='4' height='2' fill='%s'/>"%p4,
         "<rect x='57' y='14' width='4' height='2' fill='%s'/>"%p4,
         "<rect x='16' y='27' width='15' height='31' fill='%s'/>"%p1,
         "<rect x='33' y='27' width='15' height='31' fill='%s'/>"%p1,
         "<rect x='31' y='27' width='2' height='31' fill='%s'/>"%p0,
         "<rect x='16' y='27' width='15' height='1' fill='%s'/>"%p4,
         "<rect x='33' y='27' width='15' height='1' fill='%s'/>"%p4]
    for gx in (18,33):
        for ky in range(3):
            for kx in range(3):
                out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s'/>"%
                           (gx+2+kx*4,33+ky*8+v,p4))
    out.append("<rect x='%d' y='42' width='2' height='2' fill='%s'/>"%(29+v,p4))
    out.append("<rect x='%d' y='42' width='2' height='2' fill='%s'/>"%(33-v,p4))
    return uri(_wrap(''.join(out),WOOD_SVG[0]))

def arena_svg(v):
    """演武广场：橙色系 + 擂台剪影。"""
    p0,p1,p2,p3,p4=ORANGE_SVG
    out=[_og(v,ORANGE_SVG),
         "<rect x='6' y='56' width='52' height='3' fill='%s'/>"%p2,
         "<rect x='9' y='52' width='46' height='4' fill='%s'/>"%p1,
         "<rect x='12' y='48' width='40' height='4' fill='%s'/>"%p3,
         "<rect x='12' y='47' width='40' height='1' fill='%s'/>"%p4,
         "<rect x='14' y='30' width='2' height='17' fill='%s'/>"%p2,
         "<rect x='48' y='30' width='2' height='17' fill='%s'/>"%p2,
         "<rect x='14' y='34' width='36' height='1' fill='%s'/>"%p3,
         "<rect x='14' y='22' width='36' height='2' fill='%s'/>"%p2,
         "<rect x='%d' y='23' width='4' height='9' fill='%s'/>"%(30+(v-1)*3,p4),
         "<rect x='%d' y='18' width='8' height='4' fill='%s'/>"%(28+(v-1)*3,p3)]
    for k in range(4):
        out.append("<rect x='%d' y='41' width='3' height='1' fill='%s'/>"%(20+k*8+v,p4))
    return uri(_wrap(''.join(out)))

def board_svg(v):
    """悬赏榜剪影。"""
    p0,p1,p2,p3,p4=ORANGE_SVG
    out=[_og(v,ORANGE_SVG),
         "<rect x='14' y='18' width='3' height='40' fill='%s'/>"%p2,
         "<rect x='47' y='18' width='3' height='40' fill='%s'/>"%p2,
         "<rect x='9' y='14' width='46' height='4' fill='%s'/>"%p3,
         "<rect x='7' y='12' width='3' height='2' fill='%s'/>"%p4,
         "<rect x='54' y='12' width='3' height='2' fill='%s'/>"%p4,
         "<rect x='19' y='22' width='26' height='34' fill='%s'/>"%p0,
         "<rect x='19' y='22' width='1' height='34' fill='%s'/>"%p4,
         "<rect x='44' y='22' width='1' height='34' fill='%s'/>"%p4,
         "<rect x='19' y='22' width='26' height='1' fill='%s'/>"%p4,
         "<rect x='19' y='55' width='26' height='1' fill='%s'/>"%p4]
    for k in range(5):
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                   (23+v,27+k*5,18-(k%2)*5,p3 if k%2 else p4))
    out.append("<rect x='10' y='%d' width='6' height='7' fill='%s'/>"%(30+v*3,p3))
    out.append("<rect x='48' y='%d' width='6' height='7' fill='%s'/>"%(40-v*2,p3))
    return uri(_wrap(''.join(out)))

def fall_svg(v):
    """瀑布主体（岩壁 + 深蓝水帘 + 顶部水源 + 底部水花），3 套变体。
    动态水流由 ::after 叠 FALL_FLOW_SVG 平移，不烘焙进本图。"""
    r0,r1,r2,r3=FALL_ROCK_SVG
    w0,w1,w2,w3=FALL_WATER_SVG
    out=["<rect width='64' height='10' fill='%s'/>"%r1,
         "<rect y='10' width='64' height='18' fill='%s'/>"%r0,
         "<rect y='28' width='64' height='22' fill='%s'/>"%r1,
         "<rect y='50' width='64' height='10' fill='%s'/>"%r2,
         "<rect y='60' width='64' height='4' fill='%s'/>"%r0]
    for k in range(8):
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                   (2+(k*3)%14,8+k*6,10+(k%3)*3,r3))
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                   (48+(k*3)%12,10+k*6,10+(k%2)*4,r3))
    out.append("<rect x='23' y='8' width='18' height='48' fill='%s' opacity='.85'/>"%w0)
    out.append("<rect x='21' y='6' width='22' height='4' fill='%s'/>"%w1)
    for x in (25,30,35,40):
        out.append("<rect x='%d' y='10' width='1' height='44' fill='%s' opacity='.7'/>"%(x,w1))
    for k in range(9):
        out.append("<rect x='%d' y='%d' width='2' height='1' fill='%s'/>"%
                   (20+(k*5+v*2)%26,53+(k*3)%7,w3 if k%3==0 else w2))
    return uri(_wrap(''.join(out),FALL_ROCK_SVG[0]))

def fall_flow_svg():
    """瀑布动画层：竖向**上下无缝**的蓝色水线 + 每 16px 一组水珠。
    CSS 把这张图 background-position-y 0→64px 线性平移，
    视觉即「蓝色的水从上面流下来」。周期 16 整除 64 → 平移不跳帧。"""
    w2,w3=FALL_WATER_SVG[2],FALL_WATER_SVG[3]
    out=[]
    for x in (24,29,34,39):
        out.append("<rect x='%d' y='0' width='1' height='64' fill='%s' opacity='.45'/>"%(x,w2))
    for period in range(4):          # 0,16,32,48
        for k,x in enumerate((25,30,35,40)):
            y=period*16+((k*5)%12)
            out.append("<rect x='%d' y='%d' width='2' height='3' fill='%s' opacity='.9'/>"%
                       (x,y,w3))
            # 跨越 y=64 边界时补一份，保证无缝
            if y+3>64:
                out.append("<rect x='%d' y='%d' width='2' height='3' fill='%s' opacity='.9'/>"%
                           (x,y-64,w3))
    return uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
               'preserveAspectRatio="none">' + ''.join(out) + '</svg>')

def cave_svg(v):
    """花酒传承：山洞剪影，橙色系（上窄下宽半圆拱）。"""
    import math
    p0,p1,p2,p3,p4=ORANGE_SVG
    cx=32+(v-1)*3;cy=50
    out=[_og(v,ORANGE_SVG)]
    for k in range(7):
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                   (2+(k*9)%54,10+(k*7)%30,5+(k%3)*2,p2))
    for k in range(20):
        half=round(4+14*math.sin(k/19*math.pi/2))
        out.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%
                   (cx-half,cy-20+k,2*half,p0))
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s'/>"%
                   (cx-half,cy-20+k,p4))
        out.append("<rect x='%d' y='%d' width='1' height='1' fill='%s'/>"%
                   (cx+half-1,cy-20+k,p4))
    out.append("<rect x='%d' y='%d' width='36' height='10' fill='%s'/>"%(cx-18,cy,p0))
    out.append("<rect x='%d' y='%d' width='36' height='1' fill='%s'/>"%(cx-18,cy+9,p4))
    out.append("<rect x='%d' y='%d' width='4' height='5' fill='%s'/>"%(cx-2,cy+3,p3))
    out.append("<rect x='%d' y='%d' width='2' height='1' fill='%s'/>"%(cx-1,cy+2,p4))
    return uri(_wrap(''.join(out)))

DARK_SEL_M = ('html[data-qm-tile-art-style="dark"] #mapGrid .tile[data-qm-art="mountain"],\n'
              'html[data-qm-tile-art-style="dark"][data-qm-square] #mapGrid .tile[data-qm-art="mountain"],\n'
              'html[data-qm-tile-art-style="dark"] .qm-art-board .tile[data-qm-art="mountain"]')
DARK_SEL_W = WATER_SEL_DARK = (
    'html[data-qm-tile-art-style="dark"] #mapGrid .tile[data-qm-art="water"],\n'
    'html[data-qm-tile-art-style="dark"][data-qm-square] #mapGrid .tile[data-qm-art="water"],\n'
    'html[data-qm-tile-art-style="dark"] .qm-art-board .tile[data-qm-art="water"]')
DARK_SEL_W_AFTER = ',\n'.join(x.strip()+'::after' for x in DARK_SEL_W.split(',\n'))

def build_dark_css():
    base = open(os.path.join(HERE, 'styles/dark/qm-tile-art.css'), encoding='utf-8').read()
    # 皮肤化：把总开关从「任意 data-qm-tile-art」收紧为「dark 皮肤」，
    # 否则两套同时生效会重现 X3 串味。只替换选择器前缀，规则体一字不动。
    base = base.replace('html[data-qm-tile-art]',
                        'html[data-qm-tile-art][data-qm-tile-art-style="dark"]')
    ext = ['\n/* ── 第 2/3 批 · 深棕山峦 + 蓝色波浪 + 黄棕路 + 灰白白骨原 ── */']
    def sel(art):
        return ('html[data-qm-tile-art-style="dark"] #mapGrid .tile[data-qm-art="%s"],\n'
                'html[data-qm-tile-art-style="dark"][data-qm-square] #mapGrid .tile[data-qm-art="%s"],\n'
                'html[data-qm-tile-art-style="dark"] .qm-art-board .tile[data-qm-art="%s"]'
                % (art,art,art))
    for v in range(3):
        ext.append(DARK_SEL_M + '[data-qm-var="%d"]{\n'
                   '  background-image:url("%s")!important;\n'
                   '  background-size:100%% 100%%!important;\n'
                   '  background-position:center!important;\n'
                   '  border-color:#3a2716!important;\n}' % (v, mountain_svg(v)))
    for v in range(3):
        ext.append(sel('road') + '[data-qm-var="%d"]{\n'
                   '  background-image:url("%s")!important;\n'
                   '  background-size:100%% 100%%!important;\n'
                   '  background-position:center!important;\n'
                   '  border-color:#5a421f!important;\n}' % (v, road_svg(v)))
    for v in range(3):
        ext.append(sel('bone') + '[data-qm-var="%d"]{\n'
                   '  background-image:url("%s")!important;\n'
                   '  background-size:100%% 100%%!important;\n'
                   '  background-position:center!important;\n'
                   '  border-color:#4a5155!important;\n}' % (v, bone_svg(v)))
    for v in range(3):
        ext.append(sel('meadow') + '[data-qm-var="%d"]{\n'
                   '  background-image:url("%s")!important;\n'
                   '  background-size:100%% 100%%!important;\n'
                   '  background-position:center!important;\n'
                   '  border-color:#3a3a1c!important;\n}' % (v, meadow_svg(v)))
    for v in range(3):
        ext.append(sel('orchid') + '[data-qm-var="%d"]{\n'
                   '  background-image:url("%s")!important;\n'
                   '  background-size:100%% 100%%!important;\n'
                   '  background-position:center!important;\n'
                   '  border-color:#1b2e40!important;\n}' % (v, orchid_svg(v)))
    for art,fn,bc in [('blackthorn',blackthorn_svg,'#24282b'),
                      ('wildpine',wildpine_svg,'#2a3a1c'),
                      ('bamboo_moon',moonbamboo_svg,'#1b2e40'),
                      ('thorn',thorn_svg,'#12281a')]:
        for v in range(3):
            ext.append(sel(art) + '[data-qm-var="%d"]{\n'
                       '  background-image:url("%s")!important;\n'
                       '  background-size:100%% 100%%!important;\n'
                       '  background-position:center!important;\n'
                       '  border-color:%s!important;\n}' % (v, fn(v), bc))
    # 第 6 批：小寨 6 组
    for art,fn,bc in [('building',building_svg,'#7a3d16'),
                      ('gate',gate_svg,'#5c3a1c'),
                      ('arena',arena_svg,'#7a3d16'),
                      ('board',board_svg,'#7a3d16'),
                      ('waterfall',fall_svg,'#2a3c48'),
                      ('cave',cave_svg,'#7a3d16')]:
        for v in range(3):
            ext.append(sel(art) + '[data-qm-var="%d"]{\n'
                       '  background-image:url("%s")!important;\n'
                       '  background-size:100%% 100%%!important;\n'
                       '  background-position:center!important;\n'
                       '  border-color:%s!important;\n}' % (v, fn(v), bc))
    # 瀑布 = 蓝色水从上面流下来：::after 叠一张竖向无缝水线，
    # background-position-y 0→64px 线性平移（周期 16 整除 64，不跳帧）。
    # 用伪元素承载动画，避开主体规则 background-position:center!important。
    _fsel = sel('waterfall')
    _fafter = ',\n'.join(x.strip()+'::after' for x in _fsel.split(',\n'))
    ext.append(_fsel + '{\n'
               '  position:relative!important;isolation:isolate!important;\n'
               '  background-color:#08121a!important;\n}')
    ext.append(_fafter + '{\n'
               '  content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;\n'
               '  background-image:url("%s");\n' % fall_flow_svg() +
               '  background-size:64px 64px;background-repeat:repeat;\n'
               '  background-position-y:0;\n'
               '  animation:qmFallDark 1.1s linear infinite;\n}')
    ext.append('@keyframes qmFallDark{from{background-position-y:0}to{background-position-y:64px}}')
    # 月光粒子层（两版共用同一份 qm_motes.css，单实例下只有一份生效）
    ext.append(MOTES_CSS)
    ext.append(DARK_SEL_W + '{\n'
               '  position:relative!important;isolation:isolate!important;\n'
               '  background-color:#0b2740!important;\n'
               '  background-image:none!important;\n'
               '  border-color:#1c4a68!important;\n}')
    ext.append(DARK_SEL_W_AFTER + '{\n'
               '  content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;\n'
               '  background-image:url("%s");\n'
               '  background-size:64px 64px;background-repeat:repeat;\n'
               '  background-position-x:0;\n'
               '  animation:qmWaterDark 2.6s linear infinite;\n'
               '}\n'
               '@keyframes qmWaterDark{from{background-position-x:0}'
               'to{background-position-x:64px}}' % water_svg())
    return base + '\n'.join(ext)

def build_pixel_css():
    return open(os.path.join(HERE, 'styles/pixel_a/qm_tile_art_pixel_a.css'),
                encoding='utf-8').read()

# ── 单实例注册表（无切换入口，默认 off = 原版） ────────────────────────
RUNTIME = r"""
(function(){
  'use strict';
  var R=document.documentElement;
  var SKINS={
    dark:    document.getElementById('qmSkinDark').textContent,
    pixel_a: document.getElementById('qmSkinPixelA').textContent
  };
  var st=document.createElement('style'); st.id='qmTileArtActive';
  document.head.appendChild(st);
  var MOUNTAIN=new Set(__MOUNTAIN__), WATER=new Set(__WATER__);
  /* 第 3 批「细分」：路 / 白骨原各自独立贴图，不再混进草地底或过渡格。 */
  var ROAD_NAME=new Set(['路']);
  var BONE_NAME=new Set(['白骨原','白骨原·深处']);
  /* 第 4 批：平原剩余 8 名。草甸 4 名 / 花海 4 名各共用一套模板。 */
  var MEADOW_NAME=new Set(['豺狼领地','山鹿草甸','豺狼领地·深处','山鹿草甸·深处']);
  var ORCHID_NAME=new Set(['月兰花海','月兰花田','月兰花海·深处','月兰花田·深处']);
  /* 第 5 批：树林剩余 8 名，4 组各 2 名（普通 + 深处）。 */
  var BLACKTHORN_NAME=new Set(['黑棘林','黑棘林·深处']);
  var WILDPINE_NAME  =new Set(['野松林','野松林·深处']);
  var MOONBAMBOO_NAME=new Set(['月下竹林','月下竹林·深处']);
  var THORN_NAME     =new Set(['刺棘林','刺棘林·深处']);
  var DEEP_NAME=new Set(['豺狼领地·深处','山鹿草甸·深处','月兰花海·深处',
                         '月兰花田·深处','白骨原·深处','黑棘林·深处',
                         '野松林·深处','月下竹林·深处','刺棘林·深处']);
  /* 第 6 批：小寨 20 名。青茅山归山组（复用 22..24 深棕连绵山形），
     寨墙沿用既有 wood_tile 15..17，其余 18 名分 6 组。 */
  var QINGMAO_NAME=new Set(['青茅山']);
  var BUILDING_NAME=new Set(['蛊室','酒肆','学堂','客栈','商铺','家主阁',
      '花酒行商','熊家聚材坊','熊家酒场','醉肆','东坡养鱼鳞盘','东坡蜂箱','白家聚材坊']);
  var GATE_NAME=new Set(['寨门']);
  var ARENA_NAME=new Set(['演武广场']);
  var BOARD_NAME=new Set(['悬赏榜']);
  var FALL_NAME=new Set(['后山瀑布']);
  var CAVE_NAME=new Set(['花酒传承']);
  /* 第 6 批把 EDGE_ROAD 里 11 个功能格全部分出独立贴图，石板过渡格
     不再有人用；正则置空保留变量，避免改动兜底分支结构。 */
  var EDGE_ROAD=/^$/;
  var grid=null,obs=null,timer=null,on=false,cur=null;
  __MOTES_JS__

  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\d+)c(\d+)\s+(.+?)(?:\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function gmode(p){var h=(p.r*7+p.c*13)%10;return h<3?'light':(h<7?'normal':'dark');}
  function spOf(p,v){
    var n=p.name;
    if(n==='草地')return {'light':0,'normal':3,'dark':6}[gmode(p)]+v;
    if(n==='竹林')return 9+v;
    if(n==='竹林深处')return 12+v;
    if(n==='寨墙')return 15+v;
    if(MOUNTAIN.has(n)||QINGMAO_NAME.has(n))return 22+v; /* 深棕山峦 22..24（青茅山归山） */
    if(WATER.has(n))return 25;             /* 水波首帧 25，动效由 CSS 逐帧 */
    if(ROAD_NAME.has(n))return 29+v;       /* 黄棕路 29..31 */
    if(BONE_NAME.has(n))return 32+v;       /* 灰白白骨原 32..34 */
    if(MEADOW_NAME.has(n))return 35+v;     /* 棕绿草甸 35..37 */
    if(ORCHID_NAME.has(n))return 38+v;     /* 月兰花海 38..40 */
    if(BLACKTHORN_NAME.has(n))return 41+v; /* 黑棘林 41..43 */
    if(WILDPINE_NAME.has(n))return 44+v;   /* 野松林 44..46 */
    if(MOONBAMBOO_NAME.has(n))return 47+v; /* 月下竹林 47..49 */
    if(THORN_NAME.has(n))return 50+v;      /* 刺棘林 50..52 */
    if(BUILDING_NAME.has(n))return 53+v;   /* 橙色阁楼 53..55 */
    if(GATE_NAME.has(n))return 56+v;       /* 寨门 56..58 */
    if(ARENA_NAME.has(n))return 59+v;      /* 擂台 59..61 */
    if(BOARD_NAME.has(n))return 62+v;      /* 悬赏榜 62..64 */
    if(FALL_NAME.has(n))return 65;         /* 瀑布首帧 65（4 帧动效由 CSS 逐帧） */
    if(CAVE_NAME.has(n))return 69+v;       /* 山洞 69..71 */
    if(EDGE_ROAD.test(n))return 18;
    return 3;                              /* 全图暗黑草地底（模块四步骤1） */
  }
  function deco(el){
    if(!on||!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile'))return;
    var p=parse(el); if(!p)return;
    var v=(p.r*31+p.c*17+p.name.length*11)%3;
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
    if(el.dataset.qmTile!==p.name)el.dataset.qmTile=p.name;
    if(el.dataset.qmArt!==art)el.dataset.qmArt=art;
    if(String(v)!==el.dataset.qmVar)el.dataset.qmVar=String(v);
    if(DEEP_NAME.has(p.name))el.dataset.qmDeep='1';
    else if(el.dataset.qmDeep)delete el.dataset.qmDeep;
    if(p.name==='草地'){
      if(el.dataset.qmGrass!==gmode(p))el.dataset.qmGrass=gmode(p);
    }else if(el.dataset.qmGrass){delete el.dataset.qmGrass;}
    if(cur==='pixel_a')el.style.setProperty('--qm-sp',String(spOf(p,v)));
    else el.style.removeProperty('--qm-sp');
    /* 月光两类共用粒子层：月兰花海 + 月下竹林（「跟月兰花海差不多」）。
       ⚠ 推断口径：用户只说了剪影换竹子、线条蓝色，未明说粒子是否保留；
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
    obs.observe(grid,{childList:true});sweep();return true;
  }
  function clear(){
    if(!grid)return;
    var a=grid.querySelectorAll('.tile');
    for(var i=0;i<a.length;i++){
      a[i].style.removeProperty('--qm-sp');
      delete a[i].dataset.qmTile;delete a[i].dataset.qmGrass;
      delete a[i].dataset.qmArt;delete a[i].dataset.qmVar;
      delete a[i].dataset.qmDeep;
      clearMotes(a[i]);
    }
  }
  function apply(id){
    if(!SKINS[id])return false;
    cur=id;on=true;st.textContent=SKINS[id];
    R.setAttribute('data-qm-tile-art','1');
    R.setAttribute('data-qm-tile-art-style',id);
    if(!start()){var k=0,t=setInterval(function(){k++;if(start()||k>200)clearInterval(t);},100);}
    sweep();
    if(!timer)timer=setInterval(sweep,900);
    try{localStorage.setItem('qm_tile_art_style',id);
        localStorage.setItem('qm_tile_art_on','1');}catch(e){}
    return true;
  }
  function off(){
    on=false;cur=null;st.textContent='';
    R.removeAttribute('data-qm-tile-art');
    R.removeAttribute('data-qm-tile-art-style');
    clear();
    try{localStorage.setItem('qm_tile_art_on','0');}catch(e){}
    return true;
  }
  window.QM_TILE_ART={
    VERSION:'qm-tile-art/skins-2.0',
    styles:Object.keys(SKINS),apply:apply,off:off,get:function(){return cur;},
    sweep:sweep,
    audit:function(){
      var g=document.getElementById('mapGrid');if(!g)return{gridFound:false};
      var a=g.querySelectorAll('.tile'),m=0,w=0,rd=0,bn=0,md=0,oc=0,
          bt=0,wp=0,mb=0,th=0,bld=0,gt=0,ar=0,bd=0,fl=0,cv=0,
          o=0,sp=0,anim=0,motes=0,deep=0;
      for(var i=0;i<a.length;i++){
        var k=a[i].dataset.qmArt;
        if(k==='mountain')m++;else if(k==='water')w++;
        else if(k==='road')rd++;else if(k==='bone')bn++;
        else if(k==='meadow')md++;else if(k==='orchid')oc++;
        else if(k==='blackthorn')bt++;else if(k==='wildpine')wp++;
        else if(k==='bamboo_moon')mb++;else if(k==='thorn')th++;
        else if(k==='building')bld++;else if(k==='gate')gt++;
        else if(k==='arena')ar++;else if(k==='board')bd++;
        else if(k==='waterfall')fl++;else if(k==='cave')cv++;else o++;
        if(a[i].style.getPropertyValue('--qm-sp')!=='')sp++;
        if(a[i].dataset.qmDeep==='1')deep++;
        motes+=a[i].querySelectorAll('.qm-mote').length;
        var aft=getComputedStyle(a[i],'::after');
        if(aft&&aft.animationName&&aft.animationName!=='none')anim++;
      }
      return {style:cur,on:on,mountain:m,water:w,road:rd,bone:bn,
              meadow:md,orchid:oc,blackthorn:bt,wildpine:wp,
              bamboo_moon:mb,thorn:th,building:bld,gate:gt,arena:ar,
              board:bd,waterfall:fl,cave:cv,other:o,spCount:sp,deep:deep,motes:motes,
              animatedWater:anim,
              activeStyleTags:document.querySelectorAll('style[id="qmTileArtActive"][style*=""], style#qmTileArtActive').length,
              cssBytes:st.textContent.length};
    }
  };
  /* 默认 = 原版：没有显式 on=1 + 合法 style 就什么都不启用。
     切换入口「最后做」，本轮不提供任何 UI 按钮。 */
  var s=null;
  try{s=localStorage.getItem('qm_tile_art_on')==='1'?
        localStorage.getItem('qm_tile_art_style'):null;}catch(e){}
  if(s&&SKINS[s])apply(s);else off();
})();
"""

def build_runtime():
    return (RUNTIME.replace('__MOUNTAIN__', json.dumps(MTN, ensure_ascii=False))
                   .replace('__WATER__', json.dumps(WAT, ensure_ascii=False))
                   .replace('__MOTES_JS__', MOTES_JS))

def build_block():
    dark = build_dark_css(); pixel = build_pixel_css(); rt = build_runtime()
    def esc(t):
        return t.replace('</script', '<\\/script')
    return ('<script type="text/plain" id="qmSkinDark">\n' + esc(dark) + '\n</script>\n'
            '<script type="text/plain" id="qmSkinPixelA">\n' + esc(pixel) + '\n</script>\n'
            '<script id="qmSkinsRuntime">\n' + rt + '\n</script>\n')

def build_base():
    """活跃骨架 = 方格定稿副本 − 原 0.5 贴图块 + 主题框架/方格层 + 注册表。
    剥离后仍逐字节 == baseline（追加块成对）。"""
    s = open(os.path.join(HERE, 'styles/square/client.html'), encoding='utf-8').read()
    # ⚠ 必须连同行尾换行一起吃掉：只删标签会在 </style> 与 </head> 之间
    #   留一个空行，剥离后比基线多 2 字节，逐字节回归断言直接红。
    s = re.sub(r'<style id="qmTileArt">.*?</style>\n', '', s, flags=re.S)
    s = re.sub(r'<script id="qmTileArtRuntime">.*?</script>\n', '', s, flags=re.S)
    assert 'qm-tile-art/0.5' not in s, '0.5 贴图块未剥净'
    block = build_block()
    return s.replace('</body>', block + '\n</body>')

# ── 清理：移出活跃区（不删除，避免影响已有产物/对照资料） ──────────────
DEPRECATED = [
    'styles/pixel',                 # 0.5 暗黑像素 SVG 整副本
    'tile_art_pixel.py',            # 0.5 生成器
    'make_pixel_variant.py',        # 0.5 构建器
    '_tile_pixel_preview.css',      # 0.5 CSS 产物
    '出地块像素预览.py',            # 0.5 预览脚本
    '出地块艺术预览.py',            # 0.2 卡通预览
    '出地块贴图预览.py',            # 0.2 水印剪影预览
]
ARCHIVE = os.path.join(HERE, '_弃用_风格')
def cleanup():
    os.makedirs(ARCHIVE, exist_ok=True)
    moved, missing = [], []
    for rel in DEPRECATED:
        src = os.path.join(HERE, rel)
        if not os.path.exists(src):
            missing.append(rel); continue
        dst = os.path.join(ARCHIVE, rel.replace('/', '__'))
        if os.path.exists(dst):
            if os.path.isdir(dst): shutil.rmtree(dst)
            else: os.remove(dst)
        shutil.move(src, dst)
        moved.append(rel)
    return moved, missing

if __name__ == '__main__':
    # 1) A 档生成器先重跑（29 格雪碧图 + 含山水的 CSS/JS）
    import subprocess, sys
    subprocess.check_call([sys.executable, 'tile_art_pixel_png.py'], cwd=HERE)
    # 2) 皮肤数据
    dark = build_dark_css(); pixel = build_pixel_css(); rt = build_runtime()
    open(os.path.join(SK,'dark.css'),'w',encoding='utf-8').write(dark)
    open(os.path.join(SK,'pixel_a.css'),'w',encoding='utf-8').write(pixel)
    open(os.path.join(SK,'qm_skins.js'),'w',encoding='utf-8').write(rt)
    open(os.path.join(SK,'qm_skins_block.html'),'w',encoding='utf-8').write(build_block())
    # 3) 活跃骨架
    base = build_base()
    os.makedirs(os.path.join(HERE,'styles','base'), exist_ok=True)
    open(os.path.join(HERE,'styles/base/client.html'),'w',encoding='utf-8').write(base)
    # 4) 清理
    moved, missing = cleanup()
    # 5) 报告
    print('皮肤数据:', [(f, os.path.getsize(os.path.join(SK,f))) for f in
                        ['dark.css','pixel_a.css','qm_skins.js','qm_skins_block.html']])
    print('活跃骨架:', len(base),'B  md5', hashlib.md5(base.encode()).hexdigest()[:12])
    print('移入 _弃用_风格/:', moved)
    print('原本就不存在:', missing)
    print('活跃 styles/ 子目录:', sorted(d for d in os.listdir(os.path.join(HERE,'styles'))
                                        if os.path.isdir(os.path.join(HERE,'styles',d))))
