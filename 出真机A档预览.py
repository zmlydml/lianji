# -*- coding: utf-8 -*-
"""A 档 · 真机比例预览（用户 2026-12-08「先出个预览，以真机的比例来出」）
真机 Screenshot_20261208_001058 = 2800×1260（20:9，DPR≈2）
→ Playwright viewport 1400×630 + device_scale_factor=2 = 物理 2800×1260，逐像素可比对。

临时拼装（不产生定稿副本）：
  styles/square/client.html
    − 剥离原 QM_TILE_ART_CSS / QM_TILE_ART_JS 两块（避免旧 SVG 规则竞争）
    + 注入 A 档 qm_tile_art_pixel_a.css / .js（真 64×64 PNG 雪碧图）
    + 注入 15 列真实半格覆盖（V1~V6，用户已看预览说「很合适」）
  atexit 严格还原 runtime/server/client.html 到暗黑定稿。
"""
import os, re, json, hashlib, atexit, math
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'runtime/server/client.html')
SQ = os.path.join(HERE, 'styles/square/client.html')
PA = os.path.join(HERE, 'styles/pixel_a')
OUT = os.path.join(HERE, '预览/A档像素_真机比例')
os.makedirs(OUT, exist_ok=True)

_orig = open(T, 'rb').read(); _m = hashlib.md5(_orig).hexdigest()
def _restore():
    open(T, 'wb').write(_orig)
    assert hashlib.md5(open(T, 'rb').read()).hexdigest() == _m
    print('\n✓ runtime 已还原 md5', _m[:12])
atexit.register(_restore)

# ── 拼装预览 HTML ──────────────────────────────────────────────────
s = open(SQ, encoding='utf-8').read()
# 剥掉旧的 qmTileArt <style> / <script> 整块
s2 = re.sub(r'<style id="qmTileArt">.*?</style>', '', s, flags=re.S)
s2 = re.sub(r'<script id="qmTileArtRuntime">.*?</script>', '', s2, flags=re.S)
assert len(s2) < len(s), '旧贴图块未剥离'
css_a = open(os.path.join(PA, 'qm_tile_art_pixel_a.css'), encoding='utf-8').read()
js_a = open(os.path.join(PA, 'qm_tile_art_pixel_a.js'), encoding='utf-8').read()

# 15 列真实半格覆盖（V6）：锁原容器宽、min-width:0、撤复制装饰格
SQ15 = """
/* V6 试做覆盖：15 列真实数据，边缘由真实格裁出半格，无留白无复制格 */
html[data-qm-square] #mapGrid{
  width:var(--qm-try-w) !important;
  max-width:var(--qm-try-w) !important;
  min-width:0 !important;
  grid-template-columns:repeat(15,var(--qm-sq-size)) !important;
  grid-template-rows:repeat(15,var(--qm-sq-size)) !important;
}
html[data-qm-square] #mapCard{min-width:0 !important;}
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{display:none !important;}
"""
INIT15 = ("Object.defineProperty(window,'QM_VIEW_N',"
          "{get:function(){return 15;},set:function(){},configurable:false,enumerable:true});")

inject = ('<style id="qmTileArtA">\n' + css_a + '\n</style>\n'
          '<script id="qmTileArtARuntime">\n' + js_a + '\n</script>\n')
s2 = s2.replace('</body>', inject + '</body>')
open(T, 'w', encoding='utf-8').write(s2)
print('预览 HTML 拼装完成', len(s2), 'B（原', len(s), 'B）')

# ── 量测 ───────────────────────────────────────────────────────────
MEASURE = """()=>{
  var g=document.getElementById('mapGrid'); if(!g)return{err:1};
  var gr=g.getBoundingClientRect(), cs=getComputedStyle(g);
  var real=[].slice.call(g.querySelectorAll('.tile:not([data-qm-sq-deco])'));
  var t=real[0], b=t?t.getBoundingClientRect():null;
  var bg=t?getComputedStyle(t).backgroundImage:'';
  var sp=t?t.style.getPropertyValue('--qm-sp'):'';
  var me=g.querySelector('.tile.me'), mb=me?me.getBoundingClientRect():null;
  var sprites={}, noBg=0;
  real.forEach(function(e){
    var v=e.style.getPropertyValue('--qm-sp');
    if(v!=='')sprites[v]=(sprites[v]||0)+1;
    if(getComputedStyle(e).backgroundImage==='none')noBg++;
  });
  // 左右是否有留白（负值=真实格溢出被裁）
  function row(i){return real.slice(i*15,(i+1)*15).map(function(e){return e.getBoundingClientRect();});}
  var r0=row(4), minL=Math.min.apply(null,r0.map(function(x){return x.left;})),
      maxR=Math.max.apply(null,r0.map(function(x){return x.right;}));
  var art=window.QM_TILE_ART?QM_TILE_ART.audit():{};
  return {
    cssW:innerWidth,cssH:innerHeight,dpr:devicePixelRatio,
    gridW:+gr.width.toFixed(1),gridH:+gr.height.toFixed(1),
    tileW:b?+b.width.toFixed(2):0,tileH:b?+b.height.toFixed(2):0,
    gap:cs.gap,overflowY:cs.overflowY,cols:cs.gridTemplateColumns.split(' ').length,
    domReal:real.length,deco:g.querySelectorAll('.tile[data-qm-sq-deco]').length,
    decoVisible:[].slice.call(g.querySelectorAll('.tile[data-qm-sq-deco]'))
      .filter(function(d){return getComputedStyle(d).display!=='none';}).length,
    gapLeft:+(minL-gr.left).toFixed(1),gapRight:+(gr.right-maxR).toFixed(1),
    meOff:mb?+Math.abs((mb.left+mb.right)/2-(gr.left+gr.right)/2).toFixed(2):-1,
    scrollTop:g.scrollTop,
    bgSprite:bg.includes('qm_tiles_pixel.png'),firstSp:sp,
    distinctSprites:Object.keys(sprites).length,sprites:sprites,noBg:noBg,
    art:art, miniTop:(function(){var m=document.getElementById('miniWrap');
      return m?+m.getBoundingClientRect().top.toFixed(1):-1;})()
  };
}"""

def shot(b, name, w, h, dsf, note='', a_mode=True):
    pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dsf)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:140]))
    if a_mode: pg.add_init_script(INIT15)
    pg.goto('http://127.0.0.1:8820/client.html', wait_until='load', timeout=30000)
    for sel, v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                   ('#code','TEST-ONLY'),('#nick','A档预览'),('#pass','test1234')]:
        pg.eval_on_selector(sel, '(e,v)=>e.value=v', v)
    pg.click('#connect')
    pg.wait_for_function('()=>window.me&&window.me.accountId', timeout=30000)
    pg.wait_for_selector('#mapGrid .tile', timeout=30000)
    pg.wait_for_timeout(700)
    # 先记录 13 列时的原容器宽（此时 15 列 CSS 还没撑开）
    if a_mode:
        # 先测 13 列时的原始容器宽（此时 15 列覆盖尚未注入，容器未被撑开）
        pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
          document.documentElement.style.setProperty('--qm-try-w',
            g.getBoundingClientRect().width.toFixed(1)+'px');}""")
        pg.add_style_tag(content=SQ15)
        pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                    "if(window.QM_TILE_ART)QM_TILE_ART.on();"
                    "if(typeof render==='function')render();}")
    else:
        pg.evaluate("()=>{if(window.QM_TILE_ART)QM_TILE_ART.on();}")
    pg.wait_for_timeout(900)
    pg.evaluate("()=>{if(window.QM_TILE_ART)QM_TILE_ART.sweep();"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(500)
    d = pg.evaluate(MEASURE); d['name'] = name; d['jsErrors'] = errs
    pg.screenshot(path=os.path.join(OUT, name + '.png'))
    pg.close()
    return d

rep = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                            args=['--no-sandbox','--disable-dev-shm-usage'])
    rep.append(shot(br, 'A_真机_A档像素_2800x1260', 1400, 630, 2, '主预览'))
    rep.append(shot(br, 'B_小屏_800x360', 800, 360, 2, '小屏 32px 等比'))
    # 旧版对照：直接用 styles/pixel（0.5 内联 SVG 2:1）+ 13 列复制半格
    _t = open(T,'rb').read()
    open(T,'wb').write(open(os.path.join(HERE,'styles/pixel/client.html'),'rb').read())
    rep.append(shot(br, 'C_旧版_暗黑像素SVG_2800x1260', 1400, 630, 2, '对照', a_mode=False))
    open(T,'wb').write(_t)
    br.close()

for d in rep:
    print('\n=== %s ===' % d['name'])
    print(' CSS %d×%d DPR=%s → 物理 %d×%d' % (d['cssW'],d['cssH'],d['dpr'],
          round(d['cssW']*d['dpr']), round(d['cssH']*d['dpr'])))
    print(' #mapGrid %.1f×%.1f  格 %.2f×%.2f ratio=%s  gap=%s  overflow=%s  列=%s' % (
        d['gridW'],d['gridH'],d['tileW'],d['tileH'],
        round(d['tileW']/d['tileH'],3) if d['tileH'] else 0,
        d['gap'],d['overflowY'],d['cols']))
    print(' 真实格 %d / 装饰格 %d(可见 %d)  左右露白 %.1f / %.1f px' % (
        d['domReal'],d['deco'],d['decoVisible'],d['gapLeft'],d['gapRight']))
    print(' 雪碧图生效 %s  首个 --qm-sp=%s  用到 %d 种贴图  无背景格 %d' % (
        d['bgSprite'],d['firstSp'],d['distinctSprites'],d['noBg']))
    print(' 玩家中心偏移 %.2f  scrollTop=%s  小地图顶=%s  JS异常=%d' % (
        d['meOff'],d['scrollTop'],d['miniTop'],len(d['jsErrors'])))

# ── 像素细节放大（nearest，展示真硬边） ────────────────────────────
A = Image.open(os.path.join(OUT,'A_真机_A档像素_2800x1260.png')).convert('RGB')
# 地图区大致 x 500..2200, y 60..960（物理 px）
crop = A.crop((int(A.width*0.19), int(A.height*0.05),
               int(A.width*0.49), int(A.height*0.45)))
zoom = crop.resize((crop.width*2, crop.height*2), Image.NEAREST)
zoom.save(os.path.join(OUT,'D_像素细节_2倍硬边放大.png'))

# 新旧对照板
C = Image.open(os.path.join(OUT,'C_旧版_暗黑像素SVG_2800x1260.png')).convert('RGB')
board = Image.new('RGB',(max(A.width,C.width), A.height+C.height+80),(14,16,20))
dd = ImageDraw.Draw(board)
dd.text((16,12),'UP  ·  A 档：真 64×64 PNG 位图 1:1 + 15 列真实半格 + 模块四融合',fill=(150,220,200))
board.paste(A,(0,38))
dd.text((16,48+A.height),'DOWN · 上一版 0.5/dark-pixel：内联 SVG 48×24 2:1 + 13 列复制半格',fill=(230,190,140))
board.paste(C,(0,72+A.height))
board.save(os.path.join(OUT,'E_新旧对照_上下.png'))

# 雪碧图直览
sheet = Image.open(os.path.join(PA,'qm_tiles_pixel.png')).convert('RGB')
big = sheet.resize((sheet.width*2, sheet.height*2), Image.NEAREST)
canvas = Image.new('RGB',(big.width,big.height+44),(14,16,20))
d2 = ImageDraw.Draw(canvas)
d2.text((12,10),'22 张 64×64 真像素位图 · 18 套贴图 + 4 张边缘过渡格 · 13 KB',fill=(150,220,200))
canvas.paste(big,(0,38))
canvas.save(os.path.join(OUT,'F_雪碧图_22格直览.png'))

open(os.path.join(OUT,'量测.json'),'w',encoding='utf-8').write(
    json.dumps(rep,ensure_ascii=False,indent=2))
print('\n图已出到',OUT)
