# -*- coding: utf-8 -*-
"""
UI 工作台 · 可换风格框架构建器（幂等）
================================================================================
设计要点：不改现有 CSS / JS 的任何一行，只追加两个自带标记的块。
  · <style  id="qmThemeTokens">   令牌契约 + 桥接层（插在 </head> 前）
  · <script id="qmThemeRuntime">  运行时 API      （插在 </body> 前）

零冲突保障：
  1. 现有 :root 已有 --bg/--ink/--dim/--line/--gold/--red/--green/--blue
     与 13 个 --st-* 变量，共 570 处 var() 调用。
     桥接层只在 html[data-qm-theme] 存在时重声明这些变量；
     未启用主题时属性不存在 → 原 :root 生效 → 视觉与基线完全一致。
  2. 所有语义令牌默认值 = 基线实际取值，且一律写 var(--qm-x, 原值) 回退。
  3. 不触碰 z-index / position / width / height / display / body.qm-mobile，
     不改浮层层级契约（qm3mCss）与任何 qm01x/st-/b3l- 命名空间。
  4. 默认皮肤 qingmao 不注入任何 style、不设 data 属性 → 逐像素回归基线。

重复运行：先用标记剥离旧框架块，再从 baseline 重新追加，绝不叠加。
"""
import os, re, json, hashlib, shutil
from urllib.parse import quote

WB = '/data/workspace/ui_workbench'
BASE = os.path.join(WB, 'baseline.client.html')
TARGETS = [
    os.path.join(WB, 'runtime/server/client.html'),
    os.path.join(WB, 'runtime/android/app/src/main/assets/client.html'),
]
THEME_DIR = os.path.join(WB, 'theme')
os.makedirs(THEME_DIR, exist_ok=True)

STYLE_BEGIN = '/* ===== QM_THEME_FRAMEWORK_BEGIN ===== */'
STYLE_END   = '/* ===== QM_THEME_FRAMEWORK_END ===== */'
JS_BEGIN    = '// ===== QM_THEME_RUNTIME_BEGIN ====='
JS_END      = '// ===== QM_THEME_RUNTIME_END ====='

# ---------------------------------------------------------------- 地形色令牌
# 地图格是 CSS 类硬编码（.tile.grass / .tile.danger ...），不属于 :root 变量。
# 框架把它们提升为令牌，皮肤可选覆盖；不给就逐项回退基线色。
# 每项 = (背景, 边框, 文字)
TILE_DEFAULTS = {
    'base':   ('#161b1d', '#262d30', '#86837c'),
    'blank':  ('#101316', '#181d20', '#1e2426'),
    'road':   ('#22262a', '#3a4145', '#b9c2c6'),
    'func':   ('#242822', '#5a5136', '#b99a5b'),
    'danger': ('#4a2320', '#8a3f37', '#e4b3a8'),
    'deep':   ('#2c1013', '#6b2028', '#e0a0a8'),
    'place':  ('#18282b', '#3a6b70', '#a8d8dc'),
    'river':  ('#102b3d', '#2b6a94', '#8fc8ec'),
    'bridge': ('#4a3c1d', '#b58a2a', '#ffd98a'),
    'wade':   ('#173044', '#4a8fb4', '#a8d8dc'),
    'wall':   ('#1b1d1f', '#33383c', '#52585c'),
    'grass':  ('#1b241d', '#33402f', '#93a88d'),
    'rock':   ('#222326', '#3d4147', '#6b7078'),
    'me':     ('#33382a', '#b99a5b', '#e8d9a8'),
    'task':   ('#3a3218', '#b99a5b', '#f0d68a'),
}
TILE_ZHUJIAN = {
    'base':   ('#e3d8bb', '#c2b287', '#6c6450'),
    'blank':  ('#ded2b0', '#d4c8a7', '#9a907a'),
    'road':   ('#d6c9a4', '#b7a983', '#4a4334'),
    'func':   ('#e8dcb6', '#8a652c', '#6a4d22'),
    'danger': ('#e8c3b6', '#b4695a', '#8a3527'),
    'deep':   ('#dbaaa6', '#a9544c', '#7a2b25'),
    'place':  ('#cfe0dc', '#5f8f8c', '#35605d'),
    'river':  ('#c3dcea', '#4a82a8', '#2d5c7a'),
    'bridge': ('#ecd9a6', '#a8802c', '#6a4d22'),
    'wade':   ('#c9dfe8', '#5b93ad', '#33627d'),
    'wall':   ('#cdc3a4', '#a99b76', '#6c6450'),
    'grass':  ('#d5dfc4', '#8ba075', '#456038'),
    'rock':   ('#d8d2bf', '#a49c80', '#5a5342'),
    'me':     ('#e8dcb0', '#8a652c', '#4a3818'),
    'task':   ('#efe0a8', '#8a652c', '#6a4d22'),
}


def tile_tokens(table):
    out = {}
    for k, (bg, bd, ink) in table.items():
        out['--qm-tile-%s-bg' % k] = bg
        out['--qm-tile-%s-line' % k] = bd
        out['--qm-tile-%s-ink' % k] = ink
    return out


TILE_CSS = []
for _k, (_bg, _bd, _ink) in TILE_DEFAULTS.items():
    _sel = '.tile' if _k == 'base' else '.tile.%s' % _k
    TILE_CSS.append(
        'html[data-qm-theme] #mapGrid %s,html[data-qm-theme] %s{'
        'background:var(--qm-tile-%s-bg,%s)!important;'
        'border-color:var(--qm-tile-%s-line,%s)!important;'
        'color:var(--qm-tile-%s-ink,%s)!important}'
        % (_sel, _sel, _k, _bg, _k, _bd, _k, _ink))
TILE_CSS = '\n'.join(TILE_CSS)

BASE_TOKENS = dict({
    '--qm-surface-0': '#0e1114', '--qm-surface-1': '#181c1f',
    '--qm-surface-2': '#101316', '--qm-surface-3': '#14181b',
    '--qm-ink': '#d6d2c6', '--qm-ink-dim': '#86837c', '--qm-ink-faint': '#5b6673',
    '--qm-line': '#2a3034', '--qm-line-soft': '#23282c',
    '--qm-accent': '#b99a5b', '--qm-accent-hi': '#e8c56a', '--qm-accent-lo': '#8a6f3a',
    '--qm-danger': '#a85b4c', '--qm-success': '#7fa08c', '--qm-info': '#7f95b0',
    '--qm-radius': '6px', '--qm-shadow': '0 2px 12px rgba(0,0,0,.45)',
    '--qm-glow': 'rgba(185,154,91,.35)'
}, **tile_tokens(TILE_DEFAULTS))
BASE_TOKENS_JSON = json.dumps(BASE_TOKENS, ensure_ascii=False, indent=2)

# ---------------------------------------------------------------- 皮肤注册表
# 只是「数据」，不是审美定稿。任何皮肤都可通过 QM_THEME.register() 覆盖或追加。
# tokens 的键就是语义令牌名；缺哪些就回退哪些，渐进式生效。
THEMES = [
    {
        "id": "qingmao",
        "name": "青茅 · 默认",
        "desc": "基线原色，不注入任何覆盖",
        "builtin": True,
        "tokens": {},
        "css": ""
    },
    {
        "id": "zhujian",
        "name": "竹简 · 日读",
        "desc": "浅色纸底 / 墨字 / 赭金强调，演示全量令牌覆盖",
        "builtin": True,
        "tokens": dict({
            "--qm-surface-0": "#e9e1cb",
            "--qm-surface-1": "#f5eed9",
            "--qm-surface-2": "#e3d8bb",
            "--qm-surface-3": "#fbf6e7",
            "--qm-ink":       "#2b2820",
            "--qm-ink-dim":   "#6c6450",
            "--qm-ink-faint": "#9a907a",
            "--qm-line":      "#b7a983",
            "--qm-line-soft": "#d4c8a7",
            "--qm-accent":    "#8a652c",
            "--qm-accent-hi": "#b08a3c",
            "--qm-accent-lo": "#6a4d22",
            "--qm-danger":    "#9c4636",
            "--qm-success":   "#4c7450",
            "--qm-info":      "#4a6683",
            "--qm-radius":    "4px",
            "--qm-shadow":    "0 2px 10px rgba(60,48,24,.18)"
        }, **tile_tokens(TILE_ZHUJIAN)),
        "css": "\n".join([
            "html[data-qm-theme='zhujian'] body{background:#e9e1cb;color:#2b2820}",
            "html[data-qm-theme='zhujian'] .card,html[data-qm-theme='zhujian'] .mbox{background:#f5eed9;border-color:#b7a983;color:#2b2820}",
            "html[data-qm-theme='zhujian'] #login,html[data-qm-theme='zhujian'] #mBody{background:#f5eed9;border-color:#b7a983;color:#2b2820}",
            "html[data-qm-theme='zhujian'] input,html[data-qm-theme='zhujian'] select{background:#fbf6e7;border-color:#b7a983;color:#2b2820}",
            "html[data-qm-theme='zhujian'] #mapGrid,html[data-qm-theme='zhujian'] .tile.blank{background:#e3d8bb}",
            "html[data-qm-theme='zhujian'] .bcard,html[data-qm-theme='zhujian'] .res,html[data-qm-theme='zhujian'] .tpanel{background:#f5eed9;border-color:#b7a983;color:#2b2820}",
            "html[data-qm-theme='zhujian'] #chatCard,html[data-qm-theme='zhujian'] #miniWrap{background:#f5eed9;border-color:#b7a983;color:#2b2820}",
            "html[data-qm-theme='zhujian'] .st-panel,html[data-qm-theme='zhujian'] .st-exchange,html[data-qm-theme='zhujian'] .st-modal{background:#f5eed9;border-color:#b7a983;color:#2b2820}",
            "html[data-qm-theme='zhujian'] #fightCard,html[data-qm-theme='zhujian'] #fightCard>h2{background:#f5eed9;border-color:#b7a983;color:#2b2820}",
        ])
    },
    {
        "id": "chixiao",
        "name": "赤霄 · 夜炼",
        "desc": "暖深底 / 赤金强调，演示只换令牌的轻量皮肤（不动容器规则）",
        "builtin": True,
        "tokens": {
            "--qm-surface-0": "#170f11",
            "--qm-surface-1": "#22171a",
            "--qm-surface-2": "#2c1e21",
            "--qm-surface-3": "#38262a",
            "--qm-ink":       "#f1ddd2",
            "--qm-ink-dim":   "#a98b80",
            "--qm-ink-faint": "#7a605a",
            "--qm-line":      "#4b2c30",
            "--qm-line-soft": "#3a2226",
            "--qm-accent":    "#d98b4a",
            "--qm-accent-hi": "#f0b273",
            "--qm-accent-lo": "#9c5f2e",
            "--qm-danger":    "#cf5b50",
            "--qm-success":   "#90ad72",
            "--qm-info":      "#9c88b4",
            "--qm-radius":    "10px",
            "--qm-shadow":    "0 3px 16px rgba(0,0,0,.55)"
        },
        "css": ""
    }
]

# ================================================================================
# 地块艺术层（第 2 轮）：按「地块风格类型.txt」的 7 类做视觉，本轮先做 5 类
#   · 寨墙   → 木墙（横板 + 竖缝 + 木纹 + 铆钉）
#   · 草地   → 三档绿（浅 / 正常 / 深）+ 一两颗草剪影
#   · 竹林   → 翠绿 + 竹竿竹叶
#   · 竹林深处 → 深翠绿 + 竹竿竹叶
# 图形一律用内联 SVG data URI：不新增文件、不触发热更/服务端白名单、
# 不需要扁平文件名，也不改 drawMap() 一行代码（靠运行时给格子打 data 属性）。
# ================================================================================

def svg_uri(svg):
    """把 SVG 压成 CSS url() 可用的 data URI。单引号属性，避免引号逃逸。"""
    s = re.sub(r'\s+', ' ', svg.strip()).replace('"', "'")
    return 'data:image/svg+xml,' + quote(s, safe="/:,()-._")


def grass_svg(color='#0d2a15', opacity='.46'):
    """两簇草，每簇 3 片细长弯叶；右下角，不盖格名文字。"""
    return svg_uri("""
<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 24' preserveAspectRatio='xMaxYMax meet'>
<g fill='%s' fill-opacity='%s'>
 <path d='M6 24 Q5 15 3 8 Q8 14 9 24 Z'/>
 <path d='M9 24 Q10 14 13 6 Q13 15 11 24 Z'/>
 <path d='M11 24 Q15 18 19 13 Q16 20 13 24 Z'/>
 <path d='M31 24 Q30 16 28 10 Q33 16 34 24 Z'/>
 <path d='M34 24 Q35 15 38 7 Q38 16 36 24 Z'/>
 <path d='M36 24 Q40 19 44 14 Q41 20 38 24 Z'/>
</g>
</svg>""" % (color, opacity))


def bamboo_svg(cane='#bfe6a8', leaf='#8fd07a', opacity='.72'):
    """两根带节竹竿 + 5 片斜竹叶。竹林与深处共用形状，只换底色与亮度。"""
    return svg_uri("""
<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 24' preserveAspectRatio='xMaxYMax meet'>
<g stroke='%s' stroke-width='1.5' fill='none' stroke-linecap='round' opacity='%s'>
 <path d='M13 24 L13 2'/><path d='M11.7 8 h2.6'/><path d='M11.7 15 h2.6'/>
 <path d='M34 24 L34 4'/><path d='M32.7 11 h2.6'/><path d='M32.7 18 h2.6'/>
</g>
<g fill='%s' opacity='%s'>
 <ellipse cx='20' cy='6' rx='6' ry='1.5' transform='rotate(-26 20 6)'/>
 <ellipse cx='24' cy='11' rx='5.5' ry='1.4' transform='rotate(20 24 11)'/>
 <ellipse cx='8' cy='11' rx='5' ry='1.3' transform='rotate(28 8 11)'/>
 <ellipse cx='40' cy='8' rx='5.5' ry='1.4' transform='rotate(-22 40 8)'/>
 <ellipse cx='41' cy='15' rx='5' ry='1.3' transform='rotate(24 41 15)'/>
</g>
</svg>""" % (cane, opacity, leaf, opacity))


def wood_svg():
    """寨墙：横向木板 + 错位竖缝 + 木纹弧线 + 铆钉。整格铺满。"""
    return svg_uri("""
<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 24' preserveAspectRatio='none'>
<rect width='48' height='24' fill='#6b4a2c'/>
<g stroke='#3a2616' stroke-width='.9' opacity='.85'>
 <path d='M0 8 H48'/><path d='M0 16 H48'/>
 <path d='M15 0 V8'/><path d='M34 8 V16'/><path d='M9 16 V24'/><path d='M28 16 V24'/>
</g>
<g stroke='#946b3d' stroke-width='.55' fill='none' opacity='.7'>
 <path d='M1 3 Q9 4 17 3'/><path d='M19 5 Q27 4 33 5'/>
 <path d='M2 11 Q12 12 20 11'/><path d='M36 12 Q42 11 47 12'/>
 <path d='M3 20 Q11 19 19 20'/><path d='M30 20 Q40 21 47 20'/>
</g>
<g fill='#2d1d0f' opacity='.9'>
 <circle cx='13' cy='4' r='.8'/><circle cx='16' cy='4' r='.8'/>
 <circle cx='32' cy='12' r='.8'/><circle cx='36' cy='12' r='.8'/>
 <circle cx='7' cy='20' r='.8'/><circle cx='26' cy='20' r='.8'/>
</g>
</svg>""")


# 剪影是「映在图格上」的淡水印，不是主体：透明度压低、尺寸靠右下角。
GRASS_URI = grass_svg(opacity='.30')
BAMBOO_URI = bamboo_svg(opacity='.38')
BAMBOO_DEEP_URI = bamboo_svg(cane='#a8d8a8', leaf='#74b984', opacity='.34')
WOOD_URI = wood_svg()

ART_CSS_BEGIN = '/* ===== QM_TILE_ART_CSS_BEGIN ===== */'
ART_CSS_END   = '/* ===== QM_TILE_ART_CSS_END ===== */'
ART_JS_BEGIN  = '// ===== QM_TILE_ART_JS_BEGIN ====='
ART_JS_END    = '// ===== QM_TILE_ART_JS_END ====='

# 三档草地：主绿色调。每档配一枚自己的草剪影色，保证深档也能看见草。
# 元 = (底色, 边框, 文字, 草剪影色)
GRASS_VARIANTS = {
    'light':  ('#35663c', '#4e8055', '#eaf6e4', '#123a1d'),
    'normal': ('#204a29', '#37623d', '#e4f2dd', '#2f7a3d'),
    'dark':   ('#12331d', '#285036', '#dcefd4', '#418f52'),
}
GRASS_TEXT_SHADOW = 'text-shadow:0 1px 2px rgba(0,0,0,.75)!important'

ART_RULES = []


def art_sel(extra):
    """双选择器：#mapGrid 内（真实地图，高特异性，压得住主题桥接层的
    background 简写）+ .qm-art-board 内（放大展示板，TILE_CSS 不作用于它）。"""
    return ('html[data-qm-tile-art] #mapGrid .tile%s,\n'
            'html[data-qm-tile-art] .qm-art-board .tile%s' % (extra, extra))


ART_RULES.append("""/* 只在 data-qm-tile-art 开启时生效；关闭时整层不参与级联 = 基线 */
/* 真实地图内特异性高于 TILE_CSS 的
   html[data-qm-theme] #mapGrid .tile.* !important，故换肤与地块艺术可叠加，
   不会互相清空 background-image。 */
""" + art_sel('[data-qm-tile]') + "{background-repeat:no-repeat!important}")

# 寨墙 → 木墙（压暗一点，避免整片棕格过跳）
ART_RULES.append(art_sel('[data-qm-tile="寨墙"]') + """{
  background-color:#5a3d24!important; border-color:#8a6238!important; color:#f2e2c2!important;
  %s;
  background-image:url("%s")!important;
  background-size:100%% 100%%!important; background-position:center!important
}""" % (GRASS_TEXT_SHADOW, WOOD_URI))

# 草地通用：淡水印剪影靠右下；三档各自覆盖底色 + 自己的剪影色
ART_RULES.append(art_sel('[data-qm-tile="草地"]') + """{
  %s;
  background-image:url("%s")!important;
  background-size:42%% 100%%!important; background-position:right bottom!important
}""" % (GRASS_TEXT_SHADOW, GRASS_URI))
for _mode, (_bg, _line, _ink, _sil) in GRASS_VARIANTS.items():
    ART_RULES.append(art_sel('[data-qm-tile="草地"][data-qm-grass="%s"]' % _mode) + """{
  background-color:%s!important; border-color:%s!important; color:%s!important;
  background-image:url("%s")!important
}""" % (_bg, _line, _ink, grass_svg(color=_sil, opacity='.34')))

# 竹林 / 竹林深处：翠绿 / 深翠绿，竹竿竹叶作淡水印
ART_RULES.append(art_sel('[data-qm-tile="竹林"]') + """{
  background-color:#1c7342!important; border-color:#3f9e63!important; color:#eaf8ea!important;
  %s;
  background-image:url("%s")!important;
  background-size:46%% 100%%!important; background-position:right bottom!important
}""" % (GRASS_TEXT_SHADOW, BAMBOO_URI))
ART_RULES.append(art_sel('[data-qm-tile="竹林深处"]') + """{
  background-color:#0d4f2c!important; border-color:#2b7a49!important; color:#dcf0e0!important;
  %s;
  background-image:url("%s")!important;
  background-size:46%% 100%%!important; background-position:right bottom!important
}""" % (GRASS_TEXT_SHADOW, BAMBOO_DEEP_URI))

TILE_ART_CSS = ART_CSS_BEGIN + '\n' + '\n'.join(ART_RULES) + '\n' + ART_CSS_END

# 运行时：不改 drawMap()，靠 MutationObserver 读格子的 title 反推格名打属性。
# title 格式由基线 drawMap 固定为 'r<r>c<c> <格名>[ ｜ 委托事件：…]'，
# 事件点 textContent 虽变成 ◆，title 仍带原格名，故能正确归一。
TILE_ART_JS = ART_JS_BEGIN + """
(function(){
  'use strict';
  var ON_KEY='qm_tile_art_on', GRASS_KEY='qm_tile_grass';
  var ROOT=document.documentElement;
  var gridEl=null, obs=null, on=false, grass='normal';
  var CATS = """ + json.dumps(
      {k: len(v) for k, v in json.load(open(os.path.join(WB, '地块风格类型.json'), encoding='utf-8'))['类别'].items()},
      ensure_ascii=False) + """;

  function get(k){ try{ return window.localStorage.getItem(k); }catch(e){ return null; } }
  function set(k,v){ try{ window.localStorage.setItem(k,v); }catch(e){} }
  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\\d+)c(\\d+)\\s+(.+?)(?:\\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function decorate(el){
    /* 关闭态绝不写属性，否则游戏每帧重绘会把 data-qm-tile 又打回来 */
    if(!on) return;
    if(!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile')) return;
    var p=parse(el); if(!p) return;
    if(el.dataset.qmTile!==p.name) el.dataset.qmTile=p.name;
    if(p.name==='草地'){
      var g=grass;
      if(g==='mix'){
        var h=(p.r*7+p.c*13)%10;
        g=h<3?'light':(h<7?'normal':'dark');
      }
      if(el.dataset.qmGrass!==g) el.dataset.qmGrass=g;
    }else if(el.dataset.qmGrass){ delete el.dataset.qmGrass; }
  }
  function sweep(){
    if(!gridEl) return;
    var a=gridEl.querySelectorAll('.tile'), n=0;
    for(var i=0;i<a.length;i++){ decorate(a[i]); n++; }
    return n;
  }
  function start(){
    if(obs) return true;
    gridEl=document.getElementById('mapGrid');
    if(!gridEl) return false;
    obs=new MutationObserver(function(recs){
      for(var i=0;i<recs.length;i++){
        var ns=recs[i].addedNodes;
        for(var j=0;j<ns.length;j++) decorate(ns[j]);
      }
    });
    obs.observe(gridEl,{childList:true});
    sweep();
    return true;
  }
  function applyGrass(){
    if(!on) return;
    sweep();
  }

  var API={
    VERSION:'qm-tile-art/0.1',
    categories:CATS,
    on:function(){
      on=true; ROOT.setAttribute('data-qm-tile-art','1'); set(ON_KEY,'1');
      if(!start()){
        /* mapGrid 尚未出现：等它出现再挂，最多 20 秒 */
        var tries=0, tm=setInterval(function(){
          tries++;
          if(start()||tries>200) clearInterval(tm);
        },100);
      }
      sweep(); return true;
    },
    off:function(){
      on=false; ROOT.removeAttribute('data-qm-tile-art'); set(ON_KEY,'0');
      if(gridEl){
        var a=gridEl.querySelectorAll('.tile[data-qm-tile]');
        for(var i=0;i<a.length;i++){ delete a[i].dataset.qmTile; delete a[i].dataset.qmGrass; }
      }
      return true;
    },
    isOn:function(){ return on; },
    setGrass:function(mode){
      if(['light','normal','dark','mix'].indexOf(mode)<0) return false;
      grass=mode; set(GRASS_KEY,mode); applyGrass(); return true;
    },
    getGrass:function(){ return grass; },
    sweep:sweep,
    /* 诊断：当前视口里各类格名打了多少属性 */
    audit:function(){
      if(!gridEl) gridEl=document.getElementById('mapGrid');
      var out={on:on,grass:grass,gridFound:!!gridEl,decorated:0,names:{}};
      if(!gridEl) return out;
      var a=gridEl.querySelectorAll('.tile');
      for(var i=0;i<a.length;i++){
        var n=a[i].dataset.qmTile;
        if(n){ out.decorated++; out.names[n]=(out.names[n]||0)+1; }
      }
      return out;
    }
  };
  window.QM_TILE_ART=API;

  /* 默认关闭：保住「默认态 = 基线」的不变量。预览/正式启用由外部显式调用。 */
  var g0=get(GRASS_KEY); if(['light','normal','dark','mix'].indexOf(g0)>=0) grass=g0;
  if(get(ON_KEY)==='1') API.on();
})();
""" + ART_JS_END

# --------------------------------------------------------------------------------
# 第 3 轮覆盖：用户参考图要求「手绘材质贴图 / 同类多套变体混铺」，且明确不要水墨风。
# 由独立生成器 tile_art_gen.py 产出 18 张内联 SVG（受光渐变 / 颗粒 / 暗角 /
# 有明暗面的实体元素）与新版运行时（确定性 data-qm-var 变体分配）。
# 上面第 2 轮的淡剪影定义保留作历史对照，不再参与构建。
# 仍满足「剥离 4 个追加块后逐字节 == 基线」。
# --------------------------------------------------------------------------------
import sys as _sys
_sys.path.insert(0, WB)
from tile_art_gen import TILE_ART_CSS as _ART_CSS_V3, TILE_ART_JS as _ART_JS_V3
TILE_ART_CSS = _ART_CSS_V3
TILE_ART_JS = _ART_JS_V3

# ---------------------------------------------------------------- 令牌 + 桥接层
TOKENS_CSS = STYLE_BEGIN + """
/* 语义令牌契约。默认值逐项等于基线实际取值；未启用主题时这些定义不产生任何效果，
   因为引用它们的规则全部位于 html[data-qm-theme] 作用域下。 */
:root{
  --qm-surface-0:#0e1114; --qm-surface-1:#181c1f; --qm-surface-2:#101316;
  --qm-surface-3:#14181b; --qm-ink:#d6d2c6; --qm-ink-dim:#86837c;
  --qm-ink-faint:#5b6673; --qm-line:#2a3034; --qm-line-soft:#23282c;
  --qm-accent:#b99a5b; --qm-accent-hi:#e8c56a; --qm-accent-lo:#8a6f3a;
  --qm-danger:#a85b4c; --qm-success:#7fa08c; --qm-info:#7f95b0;
  --qm-radius:6px; --qm-font-ui:inherit; --qm-font-title:inherit;
  --qm-shadow:0 2px 12px rgba(0,0,0,.45); --qm-glow:rgba(185,154,91,.35)
}
/* 桥接层：只在主题启用时重声明既有变量。
   html[data-qm-theme] 特异性高于 :root，故 570 处 var() 随令牌整体换色；
   每个值都带原字面量 fallback，皮肤缺项时自动退回基线色。 */
html[data-qm-theme]{
  --bg:var(--qm-surface-0,#0e1114);   --ink:var(--qm-ink,#d6d2c6);
  --dim:var(--qm-ink-dim,#86837c);    --line:var(--qm-line,#2a3034);
  --gold:var(--qm-accent,#b99a5b);    --red:var(--qm-danger,#a85b4c);
  --green:var(--qm-success,#7fa08c);  --blue:var(--qm-info,#7f95b0);
  --st-bg:var(--qm-surface-0,#090c10);       --st-panel:var(--qm-surface-1,#11161d);
  --st-panel-2:var(--qm-surface-2,#161c25);  --st-line:var(--qm-line,#26303c);
  --st-line-2:var(--qm-line-soft,#34404f);   --st-gold:var(--qm-accent,#c8a45c);
  --st-gold-2:var(--qm-accent-hi,#e0c07a);   --st-gold-dim:var(--qm-accent-lo,#8a6f3a);
  --st-text:var(--qm-ink,#ccd4dd);            --st-dim:var(--qm-ink-dim,#77828f);
  --st-red:var(--qm-danger,#b45a4a);          --st-green:var(--qm-success,#5f9e73)
}
/* 容器适配层：不改任何原声明，仅在主题启用时追加覆盖。
   只动 background / border-color / color，绝不动定位 / 尺寸 / z-index / 层级。
   基线里 #chatCard / #miniWrap 等带 !important，故此处颜色声明同样加 !important。 */
html[data-qm-theme]{background:var(--qm-surface-0,#0b0f12)!important}
html[data-qm-theme] body{background:var(--qm-surface-0,#0e1114)!important;color:var(--qm-ink,#d6d2c6)!important}
html[data-qm-theme] .card,html[data-qm-theme] .mbox,html[data-qm-theme] #login,
html[data-qm-theme] #mBody,html[data-qm-theme] .tpanel,html[data-qm-theme] .bcard,
html[data-qm-theme] .res,html[data-qm-theme] #chatCard,html[data-qm-theme] #miniWrap,
html[data-qm-theme] #tilebar,html[data-qm-theme] #fightCard,html[data-qm-theme] #fightCard>h2,
html[data-qm-theme] .st-panel,html[data-qm-theme] .st-exchange,html[data-qm-theme] .st-modal{
  background:var(--qm-surface-1,#181c1f)!important;
  border-color:var(--qm-line,#2a3034)!important;
  color:var(--qm-ink,#d6d2c6)!important
}
html[data-qm-theme] input,html[data-qm-theme] select,html[data-qm-theme] #track{
  background:var(--qm-surface-2,#101316)!important;
  border-color:var(--qm-line,#2a3034)!important;
  color:var(--qm-ink,#d6d2c6)!important
}
/* 地形色桥接：把 15 类 .tile.* 硬编码色提升为令牌。
   canvas 绘制（小地图 / 战斗动画）不走 CSS，由 qm:theme 事件 + QM_THEME.palette() 交给 JS 层自行重绘。 */
""" + TILE_CSS + """
/* 立绘与插画保真：主题不新增任何滤镜 / 混色。
   注意：基线对立绘自带 brightness(1.12) contrast(1.04) 微调，这里绝不能全局
   清 filter（会把原有微调一起抹掉）。只对显式标 data-qm-no-tint 的资源兜底。 */
html[data-qm-theme] img[data-qm-no-tint],html[data-qm-theme] canvas[data-qm-no-tint]{filter:none!important;mix-blend-mode:normal!important}
/* 切换器（默认不挂载；由 QM_THEME.mount(el) 显式注入） */
.qm-theme-switch{position:fixed;right:8px;top:8px;z-index:2147483000;
  display:flex;gap:4px;padding:5px 6px;border-radius:8px;
  background:var(--qm-surface-1,#181c1f);border:1px solid var(--qm-line,#2a3034);
  box-shadow:var(--qm-shadow,0 2px 12px rgba(0,0,0,.45));font:11px/1.4 var(--qm-font-ui,inherit)}
.qm-theme-switch .qm-theme-dot{width:9px;height:9px;border-radius:50%;display:inline-block;margin-right:4px;vertical-align:-1px}
.qm-theme-switch button{cursor:pointer;border:1px solid var(--qm-line,#2a3034);
  background:var(--qm-surface-2,#101316);color:var(--qm-ink,#d6d2c6);
  padding:3px 8px;border-radius:var(--qm-radius,6px);font:inherit;white-space:nowrap}
.qm-theme-switch button[aria-pressed="true"]{border-color:var(--qm-accent,#b99a5b);
  color:var(--qm-accent-hi,#e8c56a);box-shadow:0 0 0 1px var(--qm-glow,rgba(185,154,91,.35)) inset}
.qm-theme-switch .qm-theme-label{color:var(--qm-ink-dim,#86837c);padding:2px 4px;align-self:center}
""" + STYLE_END

# ---------------------------------------------------------------- 运行时
RUNTIME_JS = JS_BEGIN + """
(function(){
  'use strict';
  var KEY='qm_theme_current', DEFAULT='qingmao', STYLE_ID='qmThemeActive';
  var ROOT=document.documentElement, VER='qm-themes/1.0';
  var THEMES = """ + json.dumps(THEMES, ensure_ascii=False, indent=2) + """;
  var BASE_TOKENS = """ + BASE_TOKENS_JSON + """;
  var registry={}, order=[], listeners=[], current=DEFAULT;
  var healthy=true, lastError='';
  THEMES.forEach(function(d){ registry[d.id]=d; order.push(d.id); });

  function safeGet(k){ try{ return window.localStorage.getItem(k); }catch(e){ return null; } }
  function safeSet(k,v){ try{ window.localStorage.setItem(k,v); }catch(e){ /* 隐私模式 / WebView 禁存储：静默降级 */ } }
  function norm(id){ return registry[id] ? id : DEFAULT; }

  function clearInjected(){
    var old=document.getElementById(STYLE_ID);
    if(old && old.parentNode) old.parentNode.removeChild(old);
  }

  function apply(id, opts){
    opts=opts||{};
    try{
      id=norm(id);
      var def=registry[id];
      clearInjected();
      if(id===DEFAULT){
        /* 默认皮肤：连 data 属性都不设 → 与原基线完全等价 */
        ROOT.removeAttribute('data-qm-theme');
      }else{
        ROOT.setAttribute('data-qm-theme',id);
        var st=document.createElement('style'); st.id=STYLE_ID; st.type='text/css';
        var lines=['html[data-qm-theme="'+id+'"]{'];
        var tk=def.tokens||{}, ks=Object.keys(tk);
        for(var i=0;i<ks.length;i++){
          var k=ks[i];
          if(/^--qm-[A-Za-z0-9-]+$/.test(k)) lines.push(k+':'+String(tk[k])+';');
        }
        lines.push('}');
        if(def.css) lines.push(String(def.css));
        st.textContent=lines.join('\\n');
        document.head.appendChild(st);
      }
      current=id;
      if(!opts.silent) safeSet(KEY,id);
      broadcast(id,def);
      return true;
    }catch(e){
      /* 任何异常都回到基线，绝不让界面卡在半套主题 */
      healthy=false; lastError=String(e&&e.message||e);
      try{ clearInjected(); ROOT.removeAttribute('data-qm-theme'); }catch(_){}
      current=DEFAULT;
      return false;
    }
  }

  function palette(){
    var out={}, k, d=registry[current]||registry[DEFAULT];
    for(k in BASE_TOKENS) if(Object.prototype.hasOwnProperty.call(BASE_TOKENS,k)) out[k]=BASE_TOKENS[k];
    var tk=d.tokens||{};
    for(k in tk) if(Object.prototype.hasOwnProperty.call(tk,k) && /^--qm-/.test(k)) out[k]=tk[k];
    return out;
  }

  function broadcast(id,def){
    var pal=palette();
    for(var i=0;i<listeners.length;i++){ try{ listeners[i](id,def,pal); }catch(e){} }
    try{
      /* canvas / JS 绘制层订阅此处自行重绘；框架不侵入任何绘制逻辑 */
      document.dispatchEvent(new CustomEvent('qm:theme',{
        detail:{id:id,name:def.name,tokens:def.tokens||{},palette:pal}}));
    }catch(e){}
  }

  /* ---- 公开 API：全部挂在单一命名空间 window.QM_THEME，不碰 qm01x / st- / b3l- ---- */
  var API={
    VERSION:VER,
    list:function(){ return order.map(function(id){
      var d=registry[id]; return {id:id,name:d.name,desc:d.desc,builtin:!!d.builtin,
        tokenCount:Object.keys(d.tokens||{}).length}; }); },
    get:function(){ return current; },
    getDef:function(id){ return registry[norm(id)]||null; },
    /* 完整调色板（基线默认值 + 当前皮肤覆盖），供 canvas / JS 绘制层取色 */
    palette:palette,
    use:function(id){ return apply(id); },
    reset:function(){ return apply(DEFAULT); },
    /* 注册 / 覆盖一套风格；tokens 缺项自动回退基线色 */
    register:function(def){
      if(!def||!def.id||!/^[A-Za-z0-9_-]+$/.test(def.id)||def.id===DEFAULT) return false;
      if(!registry[def.id]) order.push(def.id);
      registry[def.id]={ id:def.id, name:def.name||def.id, desc:def.desc||'',
        builtin:false, tokens:def.tokens||{}, css:def.css||'' };
      if(current===def.id) apply(def.id);
      return true;
    },
    unregister:function(id){
      if(id===DEFAULT||!registry[id]||registry[id].builtin) return false;
      delete registry[id]; order=order.filter(function(x){return x!==id;});
      if(current===id) apply(DEFAULT);
      return true;
    },
    /* 从扁平 json 文件加载风格包。文件名必须无子目录（安卓 safeName 禁止 '/'） */
    load:function(url){
      try{
        return window.fetch(url,{cache:'no-cache'}).then(function(r){
          if(!r.ok) throw new Error('HTTP '+r.status);
          return r.json();
        }).then(function(j){
          var arr=(j&&j.themes)||[];
          arr.forEach(function(d){ API.register(d); });
          broadcast(current,registry[current]);
          return arr.length;
        });
      }catch(e){ return Promise.reject(e); }
    },
    /* 订阅：供 canvas / JS 动态绘制层同步配色；事件同时以 qm:theme 广播到 document */
    onChange:function(fn){ if(typeof fn==='function'){ listeners.push(fn); return function(){
      listeners=listeners.filter(function(f){return f!==fn;}); }; } return function(){}; },
    /* 入口挂点：默认不自挂载，避免第 1 轮就改变可见界面 */
    mount:function(el,opts){
      opts=opts||{};
      try{
        var host=(typeof el==='string')?document.querySelector(el):(el||document.body);
        if(!host) return null;
        var old=document.getElementById('qmThemeSwitch'); if(old&&old.parentNode) old.parentNode.removeChild(old);
        var box=document.createElement('div'); box.id='qmThemeSwitch'; box.className='qm-theme-switch';
        if(opts.position){ box.style.position=opts.position; }
        if(opts.top!=null) box.style.top=opts.top;
        if(opts.right!=null) box.style.right=opts.right;
        if(opts.left!=null){ box.style.left=opts.left; box.style.right='auto'; }
        var lab=document.createElement('span'); lab.className='qm-theme-label'; lab.textContent=opts.label||'界面风格';
        box.appendChild(lab);
        order.forEach(function(id){
          var d=registry[id], b=document.createElement('button');
          b.type='button'; b.setAttribute('data-qm-theme-id',id);
          b.setAttribute('aria-pressed', String(current===id));
          var dot=document.createElement('span'); dot.className='qm-theme-dot';
          dot.style.background=(d.tokens&&d.tokens['--qm-accent'])||'#b99a5b';
          b.appendChild(dot); b.appendChild(document.createTextNode(d.name));
          b.addEventListener('click',function(){ API.use(id); API.mount(el,opts); });
          box.appendChild(b);
        });
        host.appendChild(box);
        return box;
      }catch(e){ return null; }
    },
    unmount:function(){
      var b=document.getElementById('qmThemeSwitch'); if(b&&b.parentNode) b.parentNode.removeChild(b);
    },
    /* 诊断：健康状态 + 桥接覆盖情况 + CSS 里仍未被令牌覆盖的高频硬编码色 */
    audit:function(){
      var hard={}, n=0;
      try{
        var ss=document.styleSheets;
        for(var i=0;i<ss.length;i++){
          var t; try{ t=ss[i].ownerNode&&ss[i].ownerNode.textContent||''; }catch(e){ continue; }
          if(t.indexOf('QM_THEME_FRAMEWORK_BEGIN')>=0) continue;
          var ms=t.match(/#[0-9a-fA-F]{6}\\b/g)||[];
          for(var j=0;j<ms.length;j++){ var k=ms[j].toLowerCase(); hard[k]=(hard[k]||0)+1; n++; }
        }
      }catch(e){}
      var top=Object.keys(hard).sort(function(a,b){return hard[b]-hard[a];}).slice(0,12)
        .map(function(k){ return {color:k,count:hard[k]}; });
      return { version:VER, healthy:healthy, error:lastError, current:current,
        activeAttr:ROOT.getAttribute('data-qm-theme'), themes:order.length,
        bridgedVars:21, varCalls:570, hardColorTotal:n, hardColorTop:top,
        note:'硬编码色不阻塞框架；逐批令牌化时用 register(css) 覆盖即可' };
    }
  };
  window.QM_THEME=API;

  /* 启动：读本机偏好。默认 / 未知 / 存储异常 → 什么都不注入，界面 = 基线。 */
  var saved=safeGet(KEY);
  apply(saved?norm(saved):DEFAULT,{silent:true});
})();
""" + JS_END

# ---------------------------------------------------------------- 构建
def strip_existing(s):
    """剥离上一次构建的全部追加块，返回纯基线文本。"""
    for _id, _tag in [('qmThemeTokens', 'style'), ('qmTileArt', 'style'),
                      ('qmThemeRuntime', 'script'), ('qmTileArtRuntime', 'script')]:
        s = re.sub(r'\n?<' + _tag + r' id="' + _id + r'">.*?</' + _tag + r'>\n?', '\n', s, flags=re.S)
    return s

def build(baseline):
    s = baseline
    css_tokens = '<style id="qmThemeTokens">\n' + TOKENS_CSS + '\n</style>\n'
    css_art    = '<style id="qmTileArt">\n' + TILE_ART_CSS + '\n</style>\n'
    js_theme   = '<script id="qmThemeRuntime">\n' + RUNTIME_JS + '\n</script>\n'
    js_art     = '<script id="qmTileArtRuntime">\n' + TILE_ART_JS + '\n</script>\n'
    # 插在 </head> 前：令牌层在前、地块艺术层在后（同特异性时后者胜）
    h = s.rfind('</head>')
    if h < 0: raise RuntimeError('找不到 </head>')
    s = s[:h] + css_tokens + css_art + s[h:]
    # 插在 </body> 前：主题运行时在前、地块艺术运行时在后
    b = s.rfind('</body>')
    if b < 0: raise RuntimeError('找不到 </body>')
    s = s[:b] + js_theme + js_art + s[b:]
    return s

def main():
    if not os.path.exists(BASE):
        raise RuntimeError('缺基线文件 '+BASE)
    baseline = open(BASE, encoding='utf-8').read()
    # 基线自身必须不含框架标记
    assert 'QM_THEME_FRAMEWORK_BEGIN' not in baseline, 'baseline 已被污染'
    assert baseline.count('<style') == 27, 'style 块数异常: %d' % baseline.count('<style')

    built = build(baseline)
    for t in TARGETS:
        os.makedirs(os.path.dirname(t), exist_ok=True)
        cur = open(t, encoding='utf-8').read() if os.path.exists(t) else ''
        pure = strip_existing(cur)
        # 幂等：无论当前是否已有框架，都以 baseline 为准重建
        open(t, 'w', encoding='utf-8').write(built)
        print('写入', os.path.relpath(t, WB), len(built), 'B')

    # 独立副本（审阅 / 外部加载用，扁平文件名符合分发白名单）
    open(os.path.join(THEME_DIR, 'qm-theme-tokens.css'), 'w', encoding='utf-8').write(TOKENS_CSS)
    open(os.path.join(THEME_DIR, 'qm-theme-runtime.js'), 'w', encoding='utf-8').write(RUNTIME_JS)
    open(os.path.join(THEME_DIR, 'qm-tile-art.css'), 'w', encoding='utf-8').write(TILE_ART_CSS)
    open(os.path.join(THEME_DIR, 'qm-tile-art.js'), 'w', encoding='utf-8').write(TILE_ART_JS)
    open(os.path.join(THEME_DIR, 'qm-themes.json'), 'w', encoding='utf-8').write(
        json.dumps({'format': 'qm-themes/1', 'default': 'qingmao', 'themes': THEMES},
                   ensure_ascii=False, indent=2))

    # 硬校验：剥离全部 4 个追加块后必须逐字节回到基线
    for t in TARGETS:
        s = open(t, encoding='utf-8').read()
        assert strip_existing(s) == baseline, '非追加式改动！'+t
        for _id, _tag in [('qmThemeTokens', 'style'), ('qmTileArt', 'style'),
                          ('qmThemeRuntime', 'script'), ('qmTileArtRuntime', 'script')]:
            assert s.count('<' + _tag + ' id="' + _id + '">') == 1, _id + ' 数量异常 '+t
        import re as _re
        sb = _re.search(r'<style id="qmThemeTokens">(.*?)</style>', s, _re.S).group(1)
        ab = _re.search(r'<style id="qmTileArt">(.*?)</style>', s, _re.S).group(1)
        jb = _re.search(r'<script id="qmThemeRuntime">(.*?)</script>', s, _re.S).group(1)
        aj = _re.search(r'<script id="qmTileArtRuntime">(.*?)</script>', s, _re.S).group(1)
        assert sb.count('QM_THEME_FRAMEWORK_BEGIN') == 1 and sb.count('QM_THEME_FRAMEWORK_END') == 1
        assert jb.count('QM_THEME_RUNTIME_BEGIN') == 1 and jb.count('QM_THEME_RUNTIME_END') == 1
        assert ab.count('QM_TILE_ART_CSS_BEGIN') == 1 and ab.count('QM_TILE_ART_CSS_END') == 1
        assert aj.count('QM_TILE_ART_JS_BEGIN') == 1 and aj.count('QM_TILE_ART_JS_END') == 1
    print('✓ 剥离 4 个追加块后逐字节 == 基线；各块各 1 份')
    print('✓ baseline md5', hashlib.md5(baseline.encode()).hexdigest())
    print('✓ 皮肤', len(THEMES), '套；令牌层', len(TOKENS_CSS), 'B；主题运行时', len(RUNTIME_JS), 'B')
    print('✓ 地块艺术层', len(TILE_ART_CSS), 'B；运行时', len(TILE_ART_JS), 'B')

if __name__ == '__main__':
    main()
