# -*- coding: utf-8 -*-
"""
地块艺术层 · 第 4 轮：暗黑风（低饱和冷调）贴图
================================================================================
用户反馈：第 3 轮「精细程度喜欢，但是太像卡通风，要偏黑暗风」。
→ **精细度与结构全部保留**：18 套独立变体、受光渐变 / 颗粒 / 暗角 /
  实体元素明暗面、确定性混铺、data-qm-var 机制、默认关闭、4 追加块。
→ 只改美术取向：
  · 色板整体压暗、去饱和、偏冷（深墨绿 / 灰橄榄 / 冷灰褐 / 黑褐朽木）
  · 暗角加浓、高光收弱、叠一层冷色罩，去掉「鲜亮厚涂」的塑料感
  · 换掉最显卡通的元素：野花 → 枯长草 + 暗落叶 + 碎岩；
    亮光斑 → 低透明冷雾带；圆润石子高光 → 不规则碎岩冷边；
    膨胀竹叶 → 细长冷绿叶 + 断竹 + 雾；木墙节疤 → 裂隙 + 暗铁钉 + 暗苔
  · 文字改冷灰白，描边阴影保留（暗底更需要）

仍然「不要水墨风」：无细线描 / 无墨色 / 无宣纸晕染 / 无飞白。
全部内联 SVG data URI；不新增文件、不改 drawMap()、默认关闭。
"""
import base64
import json, os, re

ART_CSS_BEGIN = '/* ===== QM_TILE_ART_CSS_BEGIN ===== */'
ART_CSS_END = '/* ===== QM_TILE_ART_CSS_END ===== */'
ART_JS_BEGIN = '// ===== QM_TILE_ART_JS_BEGIN ====='
ART_JS_END = '// ===== QM_TILE_ART_JS_END ====='


def uri(svg):
    """base64 比逐字符 percent-encoding 省一半以上，且不受 CSS/URL 转义影响。"""
    s = re.sub(r'\s+', ' ', svg.strip()).replace('"', "'")
    return 'data:image/svg+xml;base64,' + base64.b64encode(s.encode('utf-8')).decode('ascii')


# ---------------------------------------------------------------- 通用材质骨架
def defs(top, mid, bot, vignette=.56, hilite=.075):
    """纵向受光渐变 + 确定性颗粒 + 极弱斜向高光 + 浓暗角。
    暗黑风关键：把高光收弱、把边缘压死，别让格子像发光的塑料片。"""
    return """
<defs>
 <linearGradient id='g' x1='0' y1='0' x2='0' y2='1'>
  <stop offset='0' stop-color='%s'/><stop offset='.52' stop-color='%s'/><stop offset='1' stop-color='%s'/>
 </linearGradient>
 <linearGradient id='hi' x1='0' y1='0' x2='1' y2='1'>
  <stop offset='0' stop-color='#dfe8ea' stop-opacity='%s'/><stop offset='.42' stop-color='#dfe8ea' stop-opacity='0'/>
 </linearGradient>
 <radialGradient id='vg' cx='48%%' cy='45%%' r='80%%'>
  <stop offset='.45' stop-color='#000' stop-opacity='0'/><stop offset='1' stop-color='#000' stop-opacity='%s'/>
 </radialGradient>
 <pattern id='gr' width='9' height='9' patternUnits='userSpaceOnUse'>
  <circle cx='1.5' cy='2' r='.65' fill='#c8d2d0' opacity='.08'/>
  <circle cx='6' cy='5.5' r='.55' fill='#000' opacity='.22'/>
  <circle cx='7.8' cy='1.2' r='.4' fill='#c8d2d0' opacity='.06'/>
  <circle cx='3.4' cy='7.6' r='.45' fill='#000' opacity='.16'/>
 </pattern>
 <filter id='nz'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/>
  <feColorMatrix type='saturate' values='0'/></filter>
</defs>""" % (top, mid, bot, hilite, vignette)


def frame(inner, top, mid, bot, grain=.13, vignette=.56, hilite=.075,
          leaf_hi='#4c6b52', leaf_lo='#152a1c'):
    """底渐变 → 颗粒 → 噪点 → 弱高光 → 实体元素 → 冷色罩 → 浓暗角。
    冷色罩统一往蓝灰偏一点，是「暗黑」而不是「单纯调暗」的关键。"""
    return uri("""
<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 48' preserveAspectRatio='none'>
%s
 <rect width='96' height='48' fill='url(#g)'/>
 <rect width='96' height='48' fill='url(#gr)' opacity='%s'/>
 <rect width='96' height='48' filter='url(#nz)' opacity='.055'/>
 <rect width='96' height='48' fill='url(#hi)'/>
 %s
 <rect width='96' height='48' fill='#0a1116' opacity='.085'/>
 <rect width='96' height='48' fill='url(#vg)'/>
</svg>""" % (defs(top, mid, bot, vignette, hilite), grain, inner))


# ---------------------------------------------------------------- 草地元素
def grass_leaf(x, y, h, w, lean, hi, lo):
    """一片有体积的草叶：暗面主体 + 亮面窄条，不是线描。"""
    x2 = x + lean
    return ("""
 <path d='M{ax} {ay} Q{bx} {by} {cx} {cy} Q{dx} {dy} {ex} {ey} Z' fill='{lo}'/>
 <path d='M{ax} {ay} Q{bx2} {by} {cx} {cy} Q{dx2} {dy} {ax} {ay} Z' fill='{hi}' opacity='.72'/>
 <ellipse cx='{ax}' cy='{ay}' rx='{rx}' ry='1.4' fill='#000000' opacity='.22'/>""").format(
        ax=x, ay=y, bx=x - w * .5, by=y - h * .6, cx=x2, cy=y - h,
        dx=x + w * .5, dy=y - h * .55, ex=x + w * .35, ey=y,
        bx2=x - w * .12, dx2=x + w * .1,
        rx=w * .7, hi=hi, lo=lo)


def grass_clump(x, y, scale, hi, lo):
    out = []
    for dx, h, lean in [(-3.2, 8, -3.5), (0, 11, 2), (3.0, 7.5, 4.5), (5.4, 5.5, 6.5)]:
        out.append(grass_leaf(x + dx * scale, y, h * scale, 2.5 * scale, lean * scale, hi, lo))
    return ''.join(out)


def ground_band(soil, lip):
    """地面起伏：底部暗土带（无描边，避免出现「水墨线」）+ 顶部受光浅带。"""
    return ("""
 <path d='M0 38 Q18 35 34 38.5 T68 37 T96 39 L96 48 L0 48 Z' fill='%s' opacity='.55'/>
 <path d='M0 40 Q20 37 36 40.5 T70 39 T96 41 L96 48 L0 48 Z' fill='%s' opacity='.28'/>
 <path d='M0 4 Q24 6 44 3.5 T96 5 L96 0 L0 0 Z' fill='#9fb0b3' opacity='.035'/>""" % (soil, lip))


def grass_art(v, pal):
    """pal = (top,mid,bot, soil,lip, plant_lo,plant_hi, accent)"""
    top, mid, bot, soil, lip, plo, phi, acc = pal
    inner = ground_band(soil, lip)
    if v == 0:
        # 两簇枯草 + 不规则碎岩（棱角多边形，无圆润高光）
        inner += grass_clump(26, 40, 1.0, phi, plo)
        inner += grass_clump(68, 41, .82, phi, plo)
        inner += ("""
 <path d='M42 44 L46 39 L52 40 L56 44 L52 46 L44 46 Z' fill='%s' opacity='.88'/>
 <path d='M42 44 L46 39 L48 41 L45 45 Z' fill='%s' opacity='.55'/>
 <path d='M52 40 L56 44 L52 46 L50 43 Z' fill='#000' opacity='.30'/>""" % (soil, acc))
    elif v == 1:
        # 一簇高枯草 + 暗色折叶 + 碎岩 + 低透明冷雾（野花整组删除）
        inner += grass_clump(34, 41, 1.35, phi, plo)
        inner += ("""
 <path d='M62 42 L64 29 L68 26 L70 34 L69 42 Z' fill='%s' opacity='.78'/>
 <path d='M62 42 L64 29 L66 30 L65 42 Z' fill='%s' opacity='.5'/>
 <path d='M74 42 L77 31 L82 29 L80 42 Z' fill='%s' opacity='.62'/>
 <path d='M80 44 L84 40 L89 41 L91 45 L85 46 Z' fill='%s' opacity='.7'/>
 <ellipse cx='18' cy='13' rx='20' ry='8' fill='#9fb0b3' opacity='.045'/>""" % (
            phi, plo, plo, soil))
    else:
        # 三簇散布 + 冷雾带 + 冷灰落叶
        inner += grass_clump(15, 41, .72, phi, plo)
        inner += grass_clump(48, 40, 1.05, phi, plo)
        inner += grass_clump(82, 42, .8, phi, plo)
        inner += ("""
 <ellipse cx='58' cy='15' rx='26' ry='9' fill='#9fb0b3' opacity='.042'/>
 <path d='M28 34 L33 32 L38 35 L33 37 Z' fill='%s' opacity='.5'/>
 <path d='M68 37 L74 34 L79 37 L73 39 Z' fill='%s' opacity='.42'/>
 <path d='M55 44 L59 41 L64 43 L60 46 Z' fill='%s' opacity='.36'/>""" % (acc, acc, acc))
    return frame(inner, top, mid, bot, grain=.13, vignette=.48, hilite=.085,
                 leaf_hi=phi, leaf_lo=plo)


# ---------------------------------------------------------------- 竹林元素
def bamboo_cane(x, top, w, lo, hi, back=False):
    op = '.38' if back else '1'
    return ("""
 <g opacity='%s'>
  <rect x='%s' y='%s' width='%s' height='%s' rx='1' fill='%s'/>
  <rect x='%s' y='%s' width='%s' height='%s' fill='%s' opacity='.55'/>
  <rect x='%s' y='%s' width='%s' height='1.6' fill='#000000' opacity='.38'/>
  <rect x='%s' y='%s' width='%s' height='1.6' fill='#000000' opacity='.38'/>
 </g>""" % (op, x, top, w, 48 - top, lo,
            x + w * .22, top, w * .3, 48 - top, hi,
            x - .6, top + 12, w + 1.2, x - .6, top + 27, w + 1.2))


def bamboo_leaf_cluster(cx, cy, hi, lo, flip=1):
    out = []
    for dx, dy, rx, rot in [(-10, -3, 8.5, -26), (-2, -8, 7.5, 10), (8, -4, 7, -18),
                            (12, 2, 6.5, 22), (-5, 3, 6.5, 28)]:
        out.append("<ellipse cx='%s' cy='%s' rx='%s' ry='1.35' fill='%s' opacity='.62' transform='rotate(%s %s %s)'/>" %
                   (cx + dx * flip, cy + dy, rx, hi if (dx < 0) else lo,
                    rot * flip, cx + dx * flip, cy + dy))
    return ''.join(out)


def bamboo_art(v, pal, deep=False):
    top, mid, bot, soil, cane_lo, cane_hi, leaf_hi, leaf_lo = pal
    inner = ground_band(soil, '#8fa0a2')
    if v == 0:
        inner += bamboo_cane(12, 2, 3.6, cane_lo, cane_hi, back=True)
        inner += bamboo_cane(38, 0, 4.6, cane_lo, cane_hi)
        inner += bamboo_cane(72, 4, 4.0, cane_lo, cane_hi)
        inner += bamboo_leaf_cluster(38, 12, leaf_hi, leaf_lo)
        inner += bamboo_leaf_cluster(72, 17, leaf_hi, leaf_lo, -1)
    elif v == 1:
        inner += bamboo_cane(20, 0, 4.2, cane_lo, cane_hi)
        inner += bamboo_cane(56, 3, 3.4, cane_lo, cane_hi, back=True)
        inner += bamboo_cane(84, 1, 4.8, cane_lo, cane_hi)
        inner += bamboo_leaf_cluster(20, 10, leaf_hi, leaf_lo, -1)
        inner += bamboo_leaf_cluster(84, 14, leaf_hi, leaf_lo)
        inner += bamboo_leaf_cluster(56, 8, leaf_hi, leaf_lo)
    else:
        inner += bamboo_cane(8, 5, 3.2, cane_lo, cane_hi, back=True)
        inner += bamboo_cane(30, 1, 4.4, cane_lo, cane_hi)
        inner += bamboo_cane(60, 0, 4.0, cane_lo, cane_hi)
        inner += bamboo_cane(88, 6, 3.0, cane_lo, cane_hi, back=True)
        inner += bamboo_leaf_cluster(30, 9, leaf_hi, leaf_lo)
        inner += bamboo_leaf_cluster(60, 16, leaf_hi, leaf_lo, -1)
    # 地面草与冷灰落叶（色块，不是线）
    inner += grass_clump(16, 43, .62, leaf_hi, leaf_lo)
    inner += grass_clump(52, 44, .55, leaf_hi, leaf_lo)
    inner += ("<ellipse cx='78' cy='42' rx='6' ry='1.8' fill='%s' opacity='.5'/>" % soil)
    # 断竹：斜切残桩 + 深色切口，暗黑风里比完整竹子更有叙事
    inner += ("""
 <path d='M%s 44 L%s 30 L%s 27 L%s 31 L%s 44 Z' fill='%s' opacity='.85'/>
 <path d='M%s 30 L%s 27 L%s 31 L%s 33 Z' fill='#050b08' opacity='.8'/>
""" % (8 + v * 3, 8 + v * 3, 12 + v * 3, 16 + v * 3, 16 + v * 3, cane_lo,
       8 + v * 3, 12 + v * 3, 16 + v * 3, 8 + v * 3))
    # 低透明冷雾带（不是亮光斑）
    inner += ("<ellipse cx='%s' cy='18' rx='28' ry='10' fill='#9fb0b3' opacity='.05'/>"
              % (30 + v * 18))
    return frame(inner, top, mid, bot, grain=.11, vignette=.53, hilite=.07,
                 leaf_hi=leaf_hi, leaf_lo=leaf_lo)


# ---------------------------------------------------------------- 寨墙木墙元素
def wood_art(v, pal):
    top, mid, bot, board_hi, board_lo, seam, moss = pal
    inner = ''
    # 三排横板，竖缝按变体错位
    offsets = [[14, 36, 62, 84], [22, 48, 76], [10, 30, 58, 88]][v]
    for row, (y0, y1) in enumerate([(0, 15), (15.5, 31.5), (32, 48)]):
        inner += ("<rect x='0' y='%s' width='96' height='%s' fill='%s' opacity='.55'/>"
                  "<rect x='0' y='%s' width='96' height='2' fill='%s' opacity='.85'/>"
                  "<rect x='0' y='%s' width='96' height='1.1' fill='#9fb0b3' opacity='.045'/>"
                  % (y0, y1 - y0, board_lo, y0, seam, y0 + 1.4))
        # 木纹：粗短弧块（不是细线）
        for k, gx in enumerate([6, 30, 54, 78]):
            inner += ("<path d='M%s %s q10 -1.6 19 0' stroke='%s' stroke-width='1.1' fill='none' opacity='.45'/>"
                      % (gx + (row * 5) % 9, y0 + 5 + (k % 2) * 4, board_hi))
        for sx in offsets:
            if row % 2 == 0:
                inner += ("<rect x='%s' y='%s' width='1.5' height='%s' fill='%s' opacity='.8'/>"
                          % (sx, y0, y1 - y0, seam))
        # 裂隙（不规则多边形，替代圆润节疤）+ 暗铁钉（无白色高光点）
        kx = 20 + v * 17 + row * 9
        inner += ("<path d='M%s %s L%s %s L%s %s L%s %s Z' fill='%s' opacity='.8'/>"
                  "<path d='M%s %s L%s %s' stroke='%s' stroke-width='.5' opacity='.5'/>"
                  % (kx - 5, (y0 + y1) / 2 - 1, kx - 1, (y0 + y1) / 2 - 2,
                     kx + 4, (y0 + y1) / 2 + 1, kx - 2, (y0 + y1) / 2 + 2, seam,
                     kx - 5, (y0 + y1) / 2 - 1, kx + 4, (y0 + y1) / 2 + 1, board_hi))
        for nx in [8, 88]:
            inner += ("<circle cx='%s' cy='%s' r='1.5' fill='%s'/>"
                      "<circle cx='%s' cy='%s' r='.55' fill='#7d8a88' opacity='.28'/>"
                      % (nx + row * 2, y0 + 4, seam, nx + row * 2 - .3, y0 + 3.6))
    # 两侧立柱 + 苔藓色块（厚涂斑，不是线描藤）
    inner += ("<rect x='0' y='0' width='4.5' height='48' fill='%s' opacity='.8'/>"
              "<rect x='91.5' y='0' width='4.5' height='48' fill='%s' opacity='.8'/>"
              "<rect x='1' y='0' width='1.2' height='48' fill='#9fb0b3' opacity='.07'/>"
              % (board_lo, board_lo))
    # 冷灰暗苔：不规则碎斑，不是圆润的绿团
    mosses = [[(10, 38), (70, 6)], [(44, 40), (16, 2)], [(80, 34), (34, 4)]][v]
    for mx, my in mosses:
        inner += ("<path d='M%s %s L%s %s L%s %s L%s %s L%s %s Z' fill='%s' opacity='.48'/>"
                  % (mx, my, mx + 4, my - 2.5, mx + 9, my - 1,
                     mx + 7, my + 2.5, mx + 1, my + 2, moss))
    return frame(inner, top, mid, bot, grain=.11, vignette=.52, hilite=.07,
                 leaf_hi=board_hi, leaf_lo=board_lo)


# ---------------------------------------------------------------- 色板（暗黑风）
# 元 = (top, mid, bot, soil, lip, plant_lo, plant_hi, accent)
# 三档仍保留层次，但整体压进「深墨绿 / 灰橄榄 / 冷灰褐」区间，
# 去掉第 3 轮的暖黄野花与亮绿高光。accent 改作冷灰落叶 / 碎岩色。
GRASS_PALS = {
    'light': [   # 三档里最亮，仍是灰橄榄而非鲜绿
        ('#475442', '#303c30', '#1c251d', '#151c16', '#5b6656', '#1a2c20', '#5a7357', '#6a6b58'),
        ('#4b5548', '#343c33', '#20271f', '#171d18', '#61685c', '#1c2f22', '#607a5d', '#70715e'),
        ('#414d3f', '#2c382c', '#192119', '#131a14', '#556050', '#18291d', '#536c51', '#63644f'),
    ],
    'normal': [
        ('#384437', '#253026', '#141d16', '#0f1510', '#4a5745', '#132319', '#445e44', '#5c5d4c'),
        ('#334039', '#212e29', '#121b17', '#0d1411', '#455249', '#12251e', '#3f5d49', '#575e50'),
        ('#3d4232', '#2a2f22', '#171a12', '#11130d', '#50543f', '#182317', '#4d5d3c', '#63624b'),
    ],
    'dark': [
        ('#2a332b', '#1a231c', '#0d130f', '#090e0b', '#394438', '#0c1a12', '#334a34', '#46483a'),
        ('#25312c', '#161f1c', '#0a110e', '#070c0a', '#34403a', '#0b1b16', '#2d4738', '#41483d'),
        ('#2c3324', '#1c2218', '#0e120c', '#0a0d08', '#3b4230', '#101a11', '#3a4c2e', '#4a4936'),
    ],
}
# 竹：深墨绿 + 冷青苔，竿亮面也压成灰绿而非荧光绿
BAMBOO_PALS = [
    ('#2f4a3c', '#193027', '#0b1c17', '#07120e', '#10261e', '#3f5e4c', '#577461', '#1c3b2c'),
    ('#33493f', '#1b302a', '#0c1d19', '#081310', '#112820', '#43624f', '#5c7965', '#203f30'),
    ('#2b4538', '#172c23', '#0a1a15', '#06110d', '#0e231b', '#3a5847', '#52705d', '#193728'),
]
BAMBOO_DEEP_PALS = [
    ('#20342a', '#101f19', '#070f0c', '#040907', '#0a1812', '#2e483c', '#456653', '#132a20'),
    ('#233630', '#12211d', '#081210', '#050b09', '#0b1a16', '#314d41', '#4a6c58', '#152d24'),
    ('#1d3027', '#0f1d18', '#060e0b', '#040806', '#091711', '#2a4337', '#3f614f', '#11271d'),
]
# 木墙：黑褐朽木 + 暗铁钉 + 冷灰苔
WOOD_PALS = [
    ('#4a3c2e', '#2c231a', '#17120d', '#5a4835', '#33281d', '#0c0906', '#2b3a2c'),
    ('#433628', '#282017', '#150f0b', '#524030', '#2e241a', '#0b0805', '#263529'),
    ('#51402f', '#302619', '#1a130e', '#614c38', '#382c20', '#0e0a07', '#314130'),
]


def build():
    imgs = {}
    for mode, pals in GRASS_PALS.items():
        for v, pal in enumerate(pals):
            imgs[('草地', mode, v)] = grass_art(v, pal)
    for v, pal in enumerate(BAMBOO_PALS):
        imgs[('竹林', '-', v)] = bamboo_art(v, pal)
    for v, pal in enumerate(BAMBOO_DEEP_PALS):
        imgs[('竹林深处', '-', v)] = bamboo_art(v, pal, deep=True)
    for v, pal in enumerate(WOOD_PALS):
        imgs[('寨墙', '-', v)] = wood_art(v, pal)

    def sel(name, extra):
        return ('html[data-qm-tile-art] #mapGrid .tile%s,\n'
                'html[data-qm-tile-art] .qm-art-board .tile%s' % (extra, extra))

    rules = []
    # 暗底上文字用冷灰白（不用暖白），描边阴影保留且加重
    TEXT = ("color:#d3dcda!important;"
            "text-shadow:-1px -1px 0 rgba(0,0,0,.88),1px -1px 0 rgba(0,0,0,.88),"
            "-1px 1px 0 rgba(0,0,0,.88),1px 1px 0 rgba(0,0,0,.88),"
            "0 2px 5px rgba(0,0,0,.95)!important;")
    rules.append("""/* 第 4 轮：暗黑风材质贴图。只在 data-qm-tile-art 开启时生效；
   默认关闭 = 基线。选择器双份：真实地图 + 放大预览板。 */
""" + sel('[data-qm-tile]', '[data-qm-tile]') + """{
  background-repeat:no-repeat!important;
  background-size:100% 100%!important;
  background-position:center!important;
  """ + TEXT + """
}""")

    # 通用 fallback：var 尚未打上的极短瞬间给一个廉价渐变，不重复塞大图。
    # 同时统一 border-color —— 基线 .tile.danger/.deep 是红框，压掉才不像报错。
    BORDER = {'草地': '#2a352a', '竹林': '#24382e',
              '竹林深处': '#16251d', '寨墙': '#4a3c2e'}
    for name, c in [('草地', '#253026'), ('竹林', '#193027'),
                    ('竹林深处', '#101f19'), ('寨墙', '#2c231a')]:
        rules.append(sel('[data-qm-tile="%s"]' % name, '[data-qm-tile="%s"]' % name) +
                     "{background-image:linear-gradient(180deg,%s 0%%,%s 100%%)!important;"
                     "border-color:%s!important}" % (c, c, BORDER[name]))

    # 18 套变体
    for (name, mode, v), u in imgs.items():
        if name == '草地':
            extra = '[data-qm-tile="草地"][data-qm-grass="%s"][data-qm-var="%d"]' % (mode, v)
            bg = GRASS_PALS[mode][v][1]
        else:
            extra = '[data-qm-tile="%s"][data-qm-var="%d"]' % (name, v)
            pal = (BAMBOO_PALS if name == '竹林' else BAMBOO_DEEP_PALS if name == '竹林深处' else WOOD_PALS)[v]
            bg = pal[1]
        rules.append(sel(extra, extra) +
                     "{background-image:url(\"%s\")!important;background-color:%s!important}" % (u, bg))

    css = ART_CSS_BEGIN + '\n' + '\n\n'.join(rules) + '\n' + ART_CSS_END

    # ------------------------------------------------------------ 运行时
    js = ART_JS_BEGIN + """
(function(){
  'use strict';
  var ON_KEY='qm_tile_art_on', GRASS_KEY='qm_tile_grass';
  var ROOT=document.documentElement, gridEl=null, obs=null, on=false, grass='mix';
  var VAR_N={'草地':3,'竹林':3,'竹林深处':3,'寨墙':3};
  var CATS = """ + json.dumps(
        {k: len(v) for k, v in json.load(open(os.path.join(os.path.dirname(__file__), '地块风格类型.json'), encoding='utf-8'))['类别'].items()},
        ensure_ascii=False) + """;

  function get(k){ try{return localStorage.getItem(k);}catch(e){return null;} }
  function set(k,v){ try{localStorage.setItem(k,v);}catch(e){} }
  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\\d+)c(\\d+)\\s+(.+?)(?:\\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function grassMode(p){
    if(grass!=='mix') return grass;
    var h=(p.r*7+p.c*13)%10;
    return h<3?'light':(h<7?'normal':'dark');
  }
  function variantOf(name,p){
    var n=VAR_N[name]||0; if(!n) return null;
    return (p.r*31+p.c*17+name.length*11)%n;
  }
  function decorate(el){
    if(!on) return;
    if(!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile')) return;
    var p=parse(el); if(!p) return;
    if(el.dataset.qmTile!==p.name) el.dataset.qmTile=p.name;
    if(p.name==='草地'){
      var g=grassMode(p); if(el.dataset.qmGrass!==g) el.dataset.qmGrass=g;
    }else if(el.dataset.qmGrass){ delete el.dataset.qmGrass; }
    var v=variantOf(p.name,p);
    if(v===null){ if(el.dataset.qmVar) delete el.dataset.qmVar; }
    else if(String(v)!==el.dataset.qmVar) el.dataset.qmVar=String(v);
  }
  function sweep(){
    if(!gridEl) gridEl=document.getElementById('mapGrid');
    if(!gridEl) return 0;
    var a=gridEl.querySelectorAll('.tile'), n=0;
    for(var i=0;i<a.length;i++){decorate(a[i]);n++;}
    return n;
  }
  function start(){
    if(obs) return true;
    gridEl=document.getElementById('mapGrid'); if(!gridEl) return false;
    obs=new MutationObserver(function(recs){
      for(var i=0;i<recs.length;i++){
        var ns=recs[i].addedNodes;
        for(var j=0;j<ns.length;j++) decorate(ns[j]);
      }
    });
    obs.observe(gridEl,{childList:true}); sweep(); return true;
  }
  var API={
    VERSION:'qm-tile-art/0.4',
    STYLE:'dark',
    categories:CATS,
    variants:VAR_N,
    on:function(){
      on=true; ROOT.setAttribute('data-qm-tile-art','1'); set(ON_KEY,'1');
      if(!start()){
        var tries=0,tm=setInterval(function(){
          tries++; if(start()||tries>200) clearInterval(tm);
        },100);
      }
      sweep(); return true;
    },
    off:function(){
      on=false; ROOT.removeAttribute('data-qm-tile-art'); set(ON_KEY,'0');
      if(gridEl){
        var a=gridEl.querySelectorAll('.tile[data-qm-tile]');
        for(var i=0;i<a.length;i++){
          delete a[i].dataset.qmTile; delete a[i].dataset.qmGrass; delete a[i].dataset.qmVar;
        }
      }
      return true;
    },
    isOn:function(){return on;},
    setGrass:function(m){
      if(['light','normal','dark','mix'].indexOf(m)<0) return false;
      grass=m; set(GRASS_KEY,m); sweep(); return true;
    },
    getGrass:function(){return grass;},
    sweep:sweep,
    variantOf:function(name,r,c){return variantOf(name,{r:r,c:c});},
    audit:function(){
      if(!gridEl) gridEl=document.getElementById('mapGrid');
      var out={on:on,grass:grass,gridFound:!!gridEl,decorated:0,names:{},variants:{}};
      if(!gridEl) return out;
      var a=gridEl.querySelectorAll('.tile');
      for(var i=0;i<a.length;i++){
        var n=a[i].dataset.qmTile;
        if(n){
          out.decorated++; out.names[n]=(out.names[n]||0)+1;
          var k=n+'#'+(a[i].dataset.qmGrass||'-')+'/'+a[i].dataset.qmVar;
          out.variants[k]=(out.variants[k]||0)+1;
        }
      }
      return out;
    }
  };
  window.QM_TILE_ART=API;
  var g0=get(GRASS_KEY);
  if(['light','normal','dark','mix'].indexOf(g0)>=0) grass=g0;
  if(get(ON_KEY)==='1') API.on();
})();
""" + ART_JS_END
    return css, js, len(imgs)


TILE_ART_CSS, TILE_ART_JS, IMG_COUNT = build()

if __name__ == '__main__':
    print('SVG 贴图数', IMG_COUNT)
    print('CSS', len(TILE_ART_CSS), 'B   JS', len(TILE_ART_JS), 'B')
    open(os.path.join(os.path.dirname(__file__), '_tile_art_preview.css'), 'w', encoding='utf-8').write(TILE_ART_CSS)
