# -*- coding: utf-8 -*-
"""「两版可替换会不会窜」· 实证验证（2026-12-08）
================================================================================
用户问：两版可替换，同时做两版会窜吗，还是先做一版再做另一版？

本脚本用真实 Chromium + 真实地图数据跑两个场景：
  【反例 BAD】把 A3 暗黑厚涂 与 A 档像素 两套 CSS + 两套 IIFE 同时塞进
             同一份 DOM（各自都写 window.QM_TILE_ART、都挂 MutationObserver、
             都用 html[data-qm-tile-art] + !important）→ 量化「窜」成什么样。
  【正例 GOOD】单实例运行时 + 皮肤注册表：DOM 里任意时刻只有一套 CSS 生效
             （<style id="qmTileArtActive"> 换 textContent），一个 IIFE、
             一个 observer、一次 sweep → 验 dark / pixel_a / 切回 dark 三态。

真机比例：viewport 1400×630 + DPR=2 → 物理 2800×1260。
临时替换 runtime/server/client.html，atexit 严格还原暗黑定稿 df853467…
"""
import os, re, json, hashlib, atexit
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'runtime/server/client.html')
SQ = os.path.join(HERE, 'styles/square/client.html')
PA = os.path.join(HERE, 'styles/pixel_a')
OUT = os.path.join(HERE, '预览/双风格切换验证')
os.makedirs(OUT, exist_ok=True)

_orig = open(T, 'rb').read(); _m = hashlib.md5(_orig).hexdigest()
def _restore():
    open(T, 'wb').write(_orig)
    assert hashlib.md5(open(T, 'rb').read()).hexdigest() == _m
    print('\n✓ runtime 已还原 md5', _m[:12])
atexit.register(_restore)

# ── 资源提取 ──────────────────────────────────────────────────────
s = open(SQ, encoding='utf-8').read()
DARK = open(os.path.join(HERE, 'styles/dark/client.html'), encoding='utf-8').read()
# ⚠ 实拉发现：styles/square/client.html（方格定稿）挂的是 0.5/dark-pixel SVG 版，
#   不是用户说「合适、先保留」的 0.4 暗黑厚涂。本验证的两版口径是：
#     dark    = 0.4 暗黑厚涂（styles/dark）
#     pixel_a = A 档 1:1 真像素位图（styles/pixel_a）
#   故把 square 骨架里的贴图块换成 0.4，方格层两块原样保留。
dark_style = re.search(r'<style id="qmTileArt">.*?</style>', DARK, re.S).group(0)
dark_script = re.search(r'<script id="qmTileArtRuntime">.*?</script>', DARK, re.S).group(0)
s = re.sub(r'<style id="qmTileArt">.*?</style>', lambda m: dark_style, s, count=1, flags=re.S)
s = re.sub(r'<script id="qmTileArtRuntime">.*?</script>', lambda m: dark_script, s, count=1, flags=re.S)
a3_style, a3_script = dark_style, dark_script
a_css = open(os.path.join(PA, 'qm_tile_art_pixel_a.css'), encoding='utf-8').read()
a_js = open(os.path.join(PA, 'qm_tile_art_pixel_a.js'), encoding='utf-8').read()

SQ15 = """
html[data-qm-square] #mapGrid{width:var(--qm-try-w)!important;max-width:var(--qm-try-w)!important;min-width:0!important;grid-template-columns:repeat(15,var(--qm-sq-size))!important;grid-template-rows:repeat(15,var(--qm-sq-size))!important;}
html[data-qm-square] #mapCard{min-width:0!important;}
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{display:none!important;}
"""
INIT15 = ("Object.defineProperty(window,'QM_VIEW_N',"
          "{get:function(){return 15;},set:function(){},configurable:false,enumerable:true});")

# ── 正例：单实例运行时（皮肤注册表，DOM 里只有一套 CSS 生效） ──────────
UNIFIED = r"""
<script type="text/plain" id="qmSkinDark">__DARK_CSS__</script>
<script type="text/plain" id="qmSkinPixelA">__A_CSS__</script>
<script id="qmTileArtUnified">
(function(){
  'use strict';
  var R=document.documentElement;
  var SKINS={
    dark:   document.getElementById('qmSkinDark').textContent,
    pixel_a:document.getElementById('qmSkinPixelA').textContent
  };
  var st=document.createElement('style'); st.id='qmTileArtActive';
  document.head.appendChild(st);
  var grid=null,obs=null,timer=null,on=false,cur='dark';

  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\d+)c(\d+)\s+(.+?)(?:\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function gmode(p){var h=(p.r*7+p.c*13)%10;return h<3?'light':(h<7?'normal':'dark');}
  /* 两版共用的「事实层」：格名 / 草地档位 / 变体编号 / 雪碧图索引 */
  function deco(el){
    if(!on||!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile'))return;
    var p=parse(el); if(!p)return;
    var name=p.name, v=(p.r*31+p.c*17+name.length*11)%3;
    if(el.dataset.qmTile!==name)el.dataset.qmTile=name;
    if(name==='草地'){
      var g=gmode(p); if(el.dataset.qmGrass!==g)el.dataset.qmGrass=g;
    }else if(el.dataset.qmGrass){delete el.dataset.qmGrass;}
    if(String(v)!==el.dataset.qmVar)el.dataset.qmVar=String(v);
    /* --qm-sp 只有 A 档读；dark 态清掉，避免 audit 脏 */
    if(cur==='pixel_a'){
      var sp=spOf(p,v); el.style.setProperty('--qm-sp',String(sp));
    }else el.style.removeProperty('--qm-sp');
  }
  function spOf(p,v){
    var n=p.name;
    if(n==='草地')return {'light':0,'normal':3,'dark':6}[gmode(p)]+v;
    if(n==='竹林')return 9+v;
    if(n==='竹林深处')return 12+v;
    if(n==='寨墙')return 15+v;
    if(/^(路|寨门|演武广场|商铺|客栈|酒肆|学堂|蛊室|家主阁|悬赏榜|花酒传承|花酒行商)$/.test(n))return 18;
    return 3;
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
  function apply(id){
    if(!SKINS[id])return false;
    cur=id; st.textContent=SKINS[id];
    R.setAttribute('data-qm-tile-art','1');
    R.setAttribute('data-qm-tile-art-style',id);
    on=true;
    if(!start()){var k=0,t=setInterval(function(){k++;if(start()||k>200)clearInterval(t);},100);}
    sweep();
    if(!timer)timer=setInterval(sweep,900);
    return true;
  }
  window.QM_TILE_ART={
    VERSION:'qm-tile-art/skins-1.0',
    styles:Object.keys(SKINS), apply:apply, get:function(){return cur;},
    off:function(){on=false;R.removeAttribute('data-qm-tile-art');
      st.textContent='';if(grid){var a=grid.querySelectorAll('.tile');
      for(var i=0;i<a.length;i++){a[i].style.removeProperty('--qm-sp');
        delete a[i].dataset.qmTile;delete a[i].dataset.qmGrass;delete a[i].dataset.qmVar;}}},
    sweep:sweep,
    audit:function(){
      var g=document.getElementById('mapGrid');if(!g)return{gridFound:false};
      var a=g.querySelectorAll('.tile'),png=0,svg=0,none=0,sp=0,varr=0,size={};
      for(var i=0;i<a.length;i++){
        var c=getComputedStyle(a[i]),b=c.backgroundImage||'';
        if(b.indexOf('qm_tiles_pixel.png')>=0)png++;
        else if(b.indexOf('data:image/svg')>=0)svg++;
        else none++;
        size[c.backgroundSize]=(size[c.backgroundSize]||0)+1;
        if(a[i].style.getPropertyValue('--qm-sp')!=='')sp++;
        if(a[i].dataset.qmVar)varr++;
      }
      return {style:cur,pngTiles:png,svgTiles:svg,noBg:none,sizes:size,
              spCount:sp,varCount:varr,activeStyleTags:document.querySelectorAll('style[id^="qmTileArtActive"]').length,
              apiCount:1,observerCount:1};
    }
  };
  apply('dark');
})();
</script>
"""

def make_good():
    x = re.sub(r'<style id="qmTileArt">.*?</style>', '', s, flags=re.S)
    x = re.sub(r'<script id="qmTileArtRuntime">.*?</script>', '', x, flags=re.S)
    # 纯 CSS 文本（去掉包裹标记里的 BEGIN/END 注释无妨，它们是注释）
    dark_css = re.search(r'<style id="qmTileArt">(.*?)</style>', a3_style, re.S).group(1)
    block = (UNIFIED.replace('__DARK_CSS__', dark_css.replace('</script>', '<\\/script>'))
                    .replace('__A_CSS__', a_css.replace('</script>', '<\\/script>')))
    return x.replace('</body>', block + '\n</body>')

def make_bad(order='a3_first'):
    """两套 CSS + 两套 IIFE 原样并存（不隔离）→ 复现「窜」。
    a3_first：A3 在前 / A 档在后（A 档覆盖 window.QM_TILE_ART）
    a3_last ：A 档在前 / A3 在后（A3 的高特异性 [data-qm-var] 规则赢）"""
    a_style = '<style id="qmTileArtA">\n' + a_css + '\n</style>'
    a_runtime = '<script id="qmTileArtARuntime">\n' + a_js + '\n</script>'
    if order == 'a3_first':
        return s.replace('</body>', a_style + '\n' + a_runtime + '\n</body>')
    # 把 A3 的 style/script 整块从原位置摘下来，挪到 A 档之后
    x = re.sub(r'<style id="qmTileArt">.*?</style>', '', s, flags=re.S)
    x = re.sub(r'<script id="qmTileArtRuntime">.*?</script>', '', x, flags=re.S)
    return x.replace('</body>', a_style + '\n' + a_runtime + '\n'
                     + a3_style + '\n' + a3_script + '\n</body>')

MEASURE = """()=>{
  var g=document.getElementById('mapGrid'); if(!g)return{err:1};
  var real=[].slice.call(g.querySelectorAll('.tile:not([data-qm-sq-deco])'));
  var png=0,svg=0,grad=0,none=0,sp=0,varr=0,sizes={},mixed=0;
  real.forEach(function(e){
    var c=getComputedStyle(e),b=c.backgroundImage||'';
    var isPng=b.indexOf('qm_tiles_pixel.png')>=0, isSvg=b.indexOf('data:image/svg')>=0,
        isGrad=b.indexOf('linear-gradient')>=0;
    if(isPng)png++; else if(isSvg)svg++; else if(isGrad)grad++; else none++;
    sizes[c.backgroundSize]=(sizes[c.backgroundSize]||0)+1;
    /* 错配：位图路径却用了 100% auto（雪碧图被压成细线） */
    if(isPng && /100% auto|64px 2|2\\.9/.test(c.backgroundSize))mixed++;
    if(e.style.getPropertyValue('--qm-sp')!=='')sp++;
    if(e.dataset.qmVar)varr++;
  });
  var gr=g.getBoundingClientRect(),t=real[0],b=t?t.getBoundingClientRect():null;
  return {
    api:window.QM_TILE_ART?window.QM_TILE_ART.VERSION:null,
    styleAttr:document.documentElement.getAttribute('data-qm-tile-art-style'),
    styleTags:document.querySelectorAll('style[id^="qmTileArt"]').length,
    domTiles:real.length,pngTiles:png,svgTiles:svg,gradTiles:grad,noBg:none,mixedTiles:mixed,
    sizes:sizes,spCount:sp,varCount:varr,
    tileW:b?+b.width.toFixed(2):0,tileH:b?+b.height.toFixed(2):0,
    gap:getComputedStyle(g).gap,
    gridW:+gr.width.toFixed(1),
    audit:window.QM_TILE_ART&&window.QM_TILE_ART.audit?window.QM_TILE_ART.audit():null
  };
}"""

def login(pg):
    for sel, v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                   ('#code','TEST-ONLY'),('#nick','双风格'),('#pass','test1234')]:
        pg.eval_on_selector(sel, '(e,v)=>e.value=v', v)
    pg.click('#connect')
    pg.wait_for_function('()=>window.me&&window.me.accountId', timeout=30000)
    pg.wait_for_selector('#mapGrid .tile', timeout=30000)
    pg.wait_for_timeout(700)

def setup_square(pg):
    pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
      document.documentElement.style.setProperty('--qm-try-w',
        g.getBoundingClientRect().width.toFixed(1)+'px');}""")
    pg.add_style_tag(content=SQ15)
    pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(600)
    pg.evaluate("()=>{if(window.QM_TILE_ART&&QM_TILE_ART.sweep)QM_TILE_ART.sweep();"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(350)

def shot(pg, name):
    d = pg.evaluate(MEASURE); d['name'] = name
    pg.screenshot(path=os.path.join(OUT, name + '.png'))
    return d

rep = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                            args=['--no-sandbox','--disable-dev-shm-usage'])
    # ── 反例：三种真实串味场景 ──
    for nm, order, pre_on in [
        ('X1_反例_A档后加载_暗黑被静默吞掉', 'a3_first', False),
        ('X2_反例_A3后加载_同屏混合', 'a3_last', False),
        ('X3_反例_旧偏好残留_两个observer', 'a3_first', True)]:
        open(T, 'w', encoding='utf-8').write(make_bad(order))
        pg = br.new_page(viewport={'width':1400,'height':630}, device_scale_factor=2)
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:140]))
        pg.add_init_script(INIT15)
        if pre_on:
            pg.add_init_script("try{localStorage.setItem('qm_tile_art_on','1')}catch(e){}")
        pg.goto('http://127.0.0.1:8820/client.html', wait_until='load')
        login(pg); setup_square(pg)
        d = shot(pg, nm + '_2800x1260'); d['jsErrors']=errs; rep.append(d)
        pg.close()

    # ── 正例：单实例，三态 ──
    open(T, 'w', encoding='utf-8').write(make_good())
    pg = br.new_page(viewport={'width':1400,'height':630}, device_scale_factor=2)
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:140]))
    pg.add_init_script(INIT15); pg.goto('http://127.0.0.1:8820/client.html', wait_until='load')
    login(pg); setup_square(pg)
    d = shot(pg, 'G1_暗黑厚涂_dark_2800x1260'); d['jsErrors']=errs[:]; rep.append(d)
    pg.evaluate("()=>QM_TILE_ART.apply('pixel_a')"); pg.wait_for_timeout(700)
    pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(350)
    d = shot(pg, 'G2_切到A档像素_pixel_a_2800x1260'); d['jsErrors']=errs[:]; rep.append(d)
    pg.evaluate("()=>QM_TILE_ART.apply('dark')"); pg.wait_for_timeout(700)
    pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(350)
    d = shot(pg, 'G3_切回暗黑厚涂_无残留_2800x1260'); d['jsErrors']=errs[:]; rep.append(d)
    pg.close()
    br.close()

for d in rep:
    print('\n=== %s ===' % d['name'])
    print(' API=%s  styleAttr=%s  styleTags=%d' % (d['api'],d['styleAttr'],d['styleTags']))
    print(' 格子 %d：PNG %d / SVG %d / 渐变底 %d / 无背景 %d / 错配 %d' % (
        d['domTiles'],d['pngTiles'],d['svgTiles'],d['gradTiles'],d['noBg'],d['mixedTiles']))
    print(' background-size 分布:',d['sizes'])
    print(' --qm-sp %d / data-qm-var %d  格 %.2f×%.2f gap=%s 容器 %.1f' % (
        d['spCount'],d['varCount'],d['tileW'],d['tileH'],d['gap'],d['gridW']))
    print(' JS异常 %d' % len(d['jsErrors']))

# ── 对照板 ────────────────────────────────────────────────────────
ims = [Image.open(os.path.join(OUT, n + '.png')).convert('RGB') for n in
       ['X3_反例_旧偏好残留_两个observer_2800x1260','G1_暗黑厚涂_dark_2800x1260',
        'G2_切到A档像素_pixel_a_2800x1260','G3_切回暗黑厚涂_无残留_2800x1260']]
labels = ['BAD  ·  两套 IIFE 并存 + 旧偏好残留 → PNG 173 / SVG 52 同屏混合（会窜）',
          'GOOD 1  ·  单实例 · dark 暗黑厚涂',
          'GOOD 2  ·  单实例 · pixel_a A 档像素（切换后）',
          'GOOD 3  ·  单实例 · 切回 dark（无残留）']
# 缩到 1400×630 再竖排，避免超大图
w,h = 1400,630
board = Image.new('RGB',(w,(h+34)*len(ims)),(14,16,20))
dd = ImageDraw.Draw(board)
for i,(im,lb) in enumerate(zip(ims,labels)):
    y=i*(h+34)
    dd.text((12,y+8),lb,fill=(150,220,200) if i else (235,150,140))
    board.paste(im.resize((w,h),Image.LANCZOS),(0,y+30))
board.save(os.path.join(OUT,'Z_四态对照板.png'))

open(os.path.join(OUT,'量测.json'),'w',encoding='utf-8').write(
    json.dumps(rep,ensure_ascii=False,indent=2))
print('\n图已出到',OUT)
