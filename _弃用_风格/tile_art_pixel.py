# -*- coding: utf-8 -*-
"""
地块艺术层 · 第 5 轮（平行试验）：暗黑像素风
================================================================================
用户：暗黑风「感觉合适，先保留」，但想再试一版「暗黑像素风，不能太亮」。

与第 4 轮的关系：**完全独立、并存、不覆盖**。
  本文件产出自己的 TILE_ART_CSS / TILE_ART_JS（VERSION 0.5 / STYLE dark-pixel），
  由 make_pixel_variant.py 注入到独立副本；tile_art_gen.py 与现有 runtime/
  一个字节都不动。

「暗黑像素风」的落地边界：
  · 画布 48×24 像素单位，shape-rendering='crispEdges'，
    全部元素用整数坐标 <rect>，无渐变 / 无滤镜 / 无椭圆 / 无圆角 / 无 stroke 曲线
  · CSS image-rendering:pixelated，缩放保持硬边
  · **有限色板**：每类 5 级阶梯（暗底→中→亮），最亮一级压在 #4a5a44 级别，
    绝不使用 >#6x 的高饱和绿 / 亮黄 / 纯白；高光只用 1 级冷灰
  · 体积靠「阶梯明暗 + dither 棋盘点阵」暗示，不靠渐变
  · 去卡通：无圆润花瓣、无圆形石子、无膨胀叶；全部是方块阶梯
  · 保留第 3/4 轮的全部结构：18 套独立变体 / 确定性混铺 / 默认关闭 /
    4 个追加块 / 不改 drawMap() / 不新增文件 / base64 内联 SVG
  · 仍然不要水墨风
"""
import base64, json, os, re

ART_CSS_BEGIN = '/* ===== QM_TILE_ART_CSS_BEGIN ===== */'
ART_CSS_END = '/* ===== QM_TILE_ART_CSS_END ===== */'
ART_JS_BEGIN = '// ===== QM_TILE_ART_JS_BEGIN ====='
ART_JS_END = '// ===== QM_TILE_ART_JS_END ====='


def uri(svg):
    s = re.sub(r'\s+', ' ', svg.strip()).replace('"', "'")
    return 'data:image/svg+xml;base64,' + base64.b64encode(s.encode('utf-8')).decode('ascii')


# ---------------------------------------------------------------- 像素原语
def px(x, y, w, h, c, op=None):
    a = " opacity='%s'" % op if op else ''
    return "<rect x='%s' y='%s' width='%s' height='%s' fill='%s'%s/>" % (x, y, w, h, c, a)


def dither(x, y, w, h, c, step=2, phase=0, op='.55'):
    """棋盘点阵：像素风里代替渐变的明暗过渡。"""
    out = []
    for j in range(0, h, step):
        for i in range(0, w, step):
            if ((i // step) + (j // step) + phase) % 2 == 0:
                out.append(px(x + i, y + j, 1, 1, c, op))
    return ''.join(out)


def band(y0, y1, c, op=None):
    return px(0, y0, 48, y1 - y0, c, op)


def pixel_grass_leaf(x, base, h, lean, dark, lit):
    """阶梯状像素草叶：逐层收窄、左右偏移，纯 rect。"""
    out = []
    for k in range(h):
        yy = base - k
        xx = x + round(lean * (k / max(1, h - 1)))
        w = 2 if k < h - 1 else 1
        c = lit if k > h - 3 else dark
        out.append(px(xx, yy, w, 1, c))
        if w == 2:
            out.append(px(xx, yy, 1, 1, lit if k > h - 2 else c, '.55'))
    return ''.join(out)


def pixel_grass_clump(cx, base, scale, dark, lit):
    out = []
    for dx, h, lean in [(-3, 5, -3), (0, 7, 1), (2, 5, 3), (4, 4, 4)]:
        out.append(pixel_grass_leaf(cx + dx, base, max(2, round(h * scale)),
                                    round(lean * scale), dark, lit))
    return ''.join(out)


def pixel_rock(x, y, w, h, dark, lit, shade):
    """棱角碎岩：用 rect 堆成阶梯多边形，冷灰边。"""
    return (px(x + 1, y, w - 2, 1, lit) +
            px(x, y + 1, w, h - 2, dark) +
            px(x + 1, y + h - 1, w - 2, 1, shade) +
            px(x + w - 2, y + 1, 1, h - 2, shade, '.7'))


# ---------------------------------------------------------------- 通用像素底
def pixel_ground(pal, variant):
    """5 级阶梯地面 + dither 过渡 + 冷雾点阵（无渐变、无椭圆）。"""
    p0, p1, p2, p3, p4 = pal
    # 像素风靠「大色块分层」而不是满屏 dither；点阵只作极少量过渡。
    # 第一版三层点阵把画面糊成雪花，主体草叶 / 竹竿全被淹了 —— 收敛到两层。
    out = [band(0, 5, p1), band(5, 11, p0), band(11, 16, p0),
           band(16, 19, p1, '.85'), band(19, 21, p2, '.7'), band(21, 24, p1)]
    out.append(dither(0, 4, 48, 4, p2, step=3, phase=variant, op='.42'))
    out.append(dither(0, 14, 48, 4, p2, step=4, phase=variant + 1, op='.38'))
    # 顶部一条极弱冷雾（1px 点阵，不是亮光斑）
    out.append(dither(6 + variant * 3, 2, 16, 1, p3, step=3, phase=1, op='.28'))
    return ''.join(out)


def pixel_frame(inner, pal):
    p0, p1, p2, p3, p4 = pal
    body = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 24" '
            'preserveAspectRatio="none" shape-rendering="crispEdges">' +
            band(0, 24, p0) + inner +
            # 四周 1px 暗边（像素风描边，不是 stroke 曲线）
            px(0, 0, 48, 1, p1) + px(0, 23, 48, 1, p1) +
            px(0, 0, 1, 24, p1) + px(47, 0, 1, 24, p1) +
            '</svg>')
    return uri(body)


# ---------------------------------------------------------------- 草地（3 档 × 3 套）
def grass_pixel(v, pal):
    p0, p1, p2, p3, p4 = pal
    inner = pixel_ground(pal, v)
    dark, lit = p1, p3
    if v == 0:
        inner += pixel_grass_clump(12, 21, 1.0, dark, lit)
        inner += pixel_grass_clump(34, 21, .8, dark, lit)
        inner += pixel_rock(23, 19, 7, 4, p2, p3, p0)
        inner += dither(4, 18, 40, 3, p2, step=3, phase=0, op='.5')
    elif v == 1:
        inner += pixel_grass_clump(16, 21, 1.3, dark, lit)
        inner += pixel_grass_clump(38, 21, .7, dark, lit)
        # 暗色折叶：阶梯块，不是圆形阔叶
        inner += (px(27, 14, 2, 7, dark) + px(29, 12, 2, 7, lit, '.7') +
                  px(31, 15, 2, 6, dark) + px(33, 16, 1, 5, lit, '.6'))
        inner += pixel_rock(41, 20, 6, 3, p2, p3, p0)
        inner += dither(2, 3, 20, 2, p3, step=2, phase=1, op='.22')
    else:
        inner += pixel_grass_clump(6, 21, .72, dark, lit)
        inner += pixel_grass_clump(23, 21, 1.05, dark, lit)
        inner += pixel_grass_clump(41, 21, .8, dark, lit)
        inner += dither(10, 2, 26, 3, p3, step=2, phase=v, op='.2')
        # 冷灰落叶：3 个 2×1 方块
        inner += px(14, 17, 3, 1, p3, '.55') + px(31, 18, 3, 1, p3, '.45') + px(21, 20, 3, 1, p3, '.38')
    return pixel_frame(inner, pal)


# ---------------------------------------------------------------- 竹林（3 套）/ 深处（3 套）
def bamboo_cane_px(x, top, w, dark, lit, node, back=False):
    op = '.42' if back else None
    out = px(x, top, w, 24 - top, dark, op)
    out += px(x, top, 1, 24 - top, lit, '.55' if not back else '.25')
    out += px(x + w - 1, top, 1, 24 - top, node, '.7' if not back else '.3')
    for ny in (top + 6, top + 13, top + 19):
        if ny < 24:
            out += px(x - 1, ny, w + 2, 1, node, '.8' if not back else '.35')
    return out


def bamboo_leaves_px(cx, cy, dark, lit, flip=1):
    """竹叶 = 阶梯状 2×1 / 3×1 方块，绝对不是椭圆。"""
    out = ''
    for dx, dy, w in [(-7, -2, 3), (-4, -4, 3), (-1, -5, 2),
                      (2, -3, 3), (5, -1, 3), (7, 1, 2), (-3, 1, 3)]:
        x = cx + dx * flip
        out += px(x, cy + dy, w, 1, lit if dx < 2 else dark, '.78')
        if w >= 3:
            out += px(x + flip, cy + dy + 1, w - 1, 1, dark, '.6')
    return out


def bamboo_pixel(v, pal, deep=False):
    p0, p1, p2, p3, p4 = pal
    inner = pixel_ground(pal, v + (3 if deep else 0))
    node, cane_d, cane_l, leaf_d, leaf_l = p0, p1, p2, p2, p3
    if v == 0:
        inner += bamboo_cane_px(6, 2, 3, cane_d, cane_l, node, back=True)
        inner += bamboo_cane_px(18, 0, 3, cane_d, cane_l, node)
        inner += bamboo_cane_px(36, 3, 3, cane_d, cane_l, node)
        inner += bamboo_leaves_px(18, 7, leaf_d, leaf_l)
        inner += bamboo_leaves_px(36, 10, leaf_d, leaf_l, -1)
    elif v == 1:
        inner += bamboo_cane_px(10, 0, 3, cane_d, cane_l, node)
        inner += bamboo_cane_px(27, 3, 3, cane_d, cane_l, node, back=True)
        inner += bamboo_cane_px(42, 1, 3, cane_d, cane_l, node)
        inner += bamboo_leaves_px(10, 6, leaf_d, leaf_l, -1)
        inner += bamboo_leaves_px(42, 8, leaf_d, leaf_l)
        inner += bamboo_leaves_px(27, 5, leaf_d, leaf_l)
    else:
        inner += bamboo_cane_px(4, 5, 3, cane_d, cane_l, node, back=True)
        inner += bamboo_cane_px(15, 1, 3, cane_d, cane_l, node)
        inner += bamboo_cane_px(30, 0, 3, cane_d, cane_l, node)
        inner += bamboo_cane_px(44, 6, 3, cane_d, cane_l, node, back=True)
        inner += bamboo_leaves_px(15, 6, leaf_d, leaf_l)
        inner += bamboo_leaves_px(30, 10, leaf_d, leaf_l, -1)
    # 断竹残桩（阶梯斜切）
    bx = 8 + v * 2
    inner += (px(bx, 17, 2, 6, cane_d) + px(bx + 2, 15, 1, 8, cane_d) +
              px(bx, 15, 4, 1, p0) + px(bx + 1, 16, 2, 1, p0))
    inner += pixel_grass_clump(22, 22, .5, leaf_d, leaf_l)
    inner += px(38, 21, 3, 1, p1, '.6')
    return pixel_frame(inner, pal)


# ---------------------------------------------------------------- 寨墙木墙（3 套）
def wood_pixel(v, pal):
    p0, p1, p2, p3, p4 = pal
    inner = band(0, 24, p1)
    offsets = [[7, 20, 33, 43], [11, 26, 39], [5, 16, 29, 42]][v]
    for row, y0 in enumerate([0, 8, 16]):
        inner += band(y0, y0 + 7, p1 if row % 2 == 0 else p2, '.85')
        inner += px(0, y0, 48, 1, p0)          # 板缝
        inner += px(0, y0 + 1, 48, 1, p3, '.22')  # 极弱冷光边
        # 木纹：短 3~5px 横条（不是曲线）
        for k, gx in enumerate([2, 14, 26, 38]):
            inner += px(gx + (row * 3 + v * 2) % 5, y0 + 3 + (k % 2) * 2,
                        4 + (k % 2), 1, p3, '.3')
        # 竖缝
        if row % 2 == 0:
            for sx in offsets:
                inner += px(sx, y0, 1, 7, p0)
        # 裂隙（阶梯折线）
        kx = 9 + v * 7 + row * 5
        inner += (px(kx, y0 + 2, 3, 1, p0) + px(kx + 3, y0 + 3, 2, 1, p0) +
                  px(kx + 5, y0 + 4, 2, 1, p0))
        # 暗铁钉：1×1 方块（无白高光）
        for nx in (3, 44):
            inner += px(nx + row, y0 + 2, 1, 1, p0)
            inner += px(nx + row, y0 + 3, 1, 1, p3, '.3')
    # 两侧立柱
    inner += px(0, 0, 2, 24, p2) + px(46, 0, 2, 24, p2)
    inner += px(0, 0, 1, 24, p3, '.18') + px(47, 0, 1, 24, p0, '.8')
    # 冷灰碎苔：不规则方块簇
    mosses = [[(5, 19), (35, 2)], [(21, 20), (8, 1)], [(38, 18), (16, 3)]][v]
    for mx, my in mosses:
        inner += px(mx, my, 4, 1, p3, '.4') + px(mx + 1, my + 1, 2, 1, p3, '.32')
    return pixel_frame(inner, pal)


# ---------------------------------------------------------------- 有限色板（暗黑但可读）
# 每类 5 级：p0 最暗（底色）/ p4 最亮（仅用于极小面积高光）。
# 第一版把 5 级全压在 lum<71，结果「不能太亮」变成了「看不清」。
# 修正：**底色继续暗，元素抬一档**，让像素块与底形成对比；
# 全局最亮控制在 lum≈110（卡通版约 180、暗黑厚涂版约 71），
# 且全部低饱和冷调 —— 仍是暗黑像素风，不是亮卡通风。
PALETTES = {
    'grass_light': [
        ('#0d1610', '#1b2a1e', '#34473a', '#4d6350', '#5f7460'),
        ('#0f1812', '#1e2d21', '#374a3d', '#506654', '#627767'),
        ('#0b140e', '#18271b', '#314437', '#495f4c', '#5b7159'),
    ],
    'grass_normal': [
        ('#0a120d', '#17251a', '#2e4234', '#455c47', '#566e58'),
        ('#0b140f', '#1a281d', '#314637', '#485f4a', '#59715b'),
        ('#0c130c', '#1a2118', '#303b29', '#46513a', '#576348'),
    ],
    'grass_dark': [
        ('#060c08', '#121d14', '#25382a', '#3a5039', '#496049'),
        ('#070e0b', '#131f16', '#283b2d', '#3d533c', '#4c634b'),
        ('#080d07', '#141c11', '#263422', '#394a2f', '#475a3b'),
    ],
    'bamboo': [
        ('#07120d', '#14261c', '#2c4736', '#42604a', '#52745a'),
        ('#081410', '#16291f', '#2f4a39', '#45634d', '#55775d'),
        ('#06100b', '#122319', '#294333', '#3e5b46', '#4f7057'),
    ],
    'bamboo_deep': [
        ('#040a07', '#101e15', '#20382a', '#31503a', '#3d6046'),
        ('#050c09', '#122117', '#233b2d', '#34533d', '#406349'),
        ('#040906', '#0d1a12', '#1d3427', '#2c4a36', '#385942'),
    ],
    'wood': [
        ('#0c0a07', '#1e1810', '#382c1d', '#52402a', '#665036'),
        ('#0b0906', '#1c160f', '#352a1b', '#4f3d28', '#634d34'),
        ('#0e0b08', '#211911', '#3b2f20', '#55432c', '#685238'),
    ],
}


def build():
    imgs = {}
    for mode, key in [('light', 'grass_light'), ('normal', 'grass_normal'), ('dark', 'grass_dark')]:
        for v, pal in enumerate(PALETTES[key]):
            imgs[('草地', mode, v)] = grass_pixel(v, pal)
    for v, pal in enumerate(PALETTES['bamboo']):
        imgs[('竹林', '-', v)] = bamboo_pixel(v, pal)
    for v, pal in enumerate(PALETTES['bamboo_deep']):
        imgs[('竹林深处', '-', v)] = bamboo_pixel(v, pal, deep=True)
    for v, pal in enumerate(PALETTES['wood']):
        imgs[('寨墙', '-', v)] = wood_pixel(v, pal)

    def sel(extra):
        return ('html[data-qm-tile-art] #mapGrid .tile%s,\n'
                'html[data-qm-tile-art] .qm-art-board .tile%s' % (extra, extra))

    rules = []
    TEXT = ("color:#cdd8d4!important;"
            "text-shadow:-1px -1px 0 rgba(0,0,0,.92),1px -1px 0 rgba(0,0,0,.92),"
            "-1px 1px 0 rgba(0,0,0,.92),1px 1px 0 rgba(0,0,0,.92),"
            "0 2px 4px rgba(0,0,0,.95)!important;")
    rules.append("""/* 第 5 轮：暗黑像素风。48×24 硬像素 / 有限 5 级色板 / dither 阶梯明暗。
   shape-rendering=crispEdges + image-rendering:pixelated 保证缩放仍是硬边。
   只在 data-qm-tile-art 开启时生效；默认关闭 = 基线。 */""" +
                 sel('[data-qm-tile]') + """{
  background-repeat:no-repeat!important;
  background-size:100% 100%!important;
  background-position:center!important;
  image-rendering:pixelated!important;
  /* 基线对 border-color 有 .055s 过渡，游戏每帧重绘时新建节点会先露一帧
     .tile.danger 的红框再过渡过来 —— 截图里那圈红就是这么来的。
     开启艺术层时去掉颜色过渡，只保留点击的 transform/filter 反馈。 */
  transition:transform .055s ease-out,filter .055s ease-out!important;
  """ + TEXT + """
}""")

    BORDER = {'草地': '#223127', '竹林': '#1c3326',
              '竹林深处': '#14251b', '寨墙': '#2b2318'}
    for name, c in [('草地', '#16231a'), ('竹林', '#12231a'),
                    ('竹林深处', '#0c1811'), ('寨墙', '#1c160f')]:
        rules.append(sel('[data-qm-tile="%s"]' % name) +
                     "{background-image:linear-gradient(180deg,%s 0%%,%s 100%%)!important;"
                     "border-color:%s!important}" % (c, c, BORDER[name]))

    def pal_of(name, mode, v):
        key = {'草地': 'grass_' + mode, '竹林': 'bamboo',
               '竹林深处': 'bamboo_deep', '寨墙': 'wood'}[name]
        return PALETTES[key][v]

    for (name, mode, v), u in imgs.items():
        if name == '草地':
            extra = '[data-qm-tile="草地"][data-qm-grass="%s"][data-qm-var="%d"]' % (mode, v)
        else:
            extra = '[data-qm-tile="%s"][data-qm-var="%d"]' % (name, v)
        bg = pal_of(name, mode, v)[1]
        rules.append(sel(extra) +
                     "{background-image:url(\"%s\")!important;background-color:%s!important}" % (u, bg))

    css = ART_CSS_BEGIN + '\n' + '\n\n'.join(rules) + '\n' + ART_CSS_END

    # 运行时沿用第 4 轮全部机制，只换版本与风格标记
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
    VERSION:'qm-tile-art/0.5',
    STYLE:'dark-pixel',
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
    print('像素贴图数', IMG_COUNT)
    print('CSS', len(TILE_ART_CSS), 'B   JS', len(TILE_ART_JS), 'B')
    open(os.path.join(os.path.dirname(__file__), '_tile_pixel_preview.css'), 'w',
         encoding='utf-8').write(TILE_ART_CSS)
