# -*- coding: utf-8 -*-
"""在正解 J（13×7 方格）基础上，把图格边长精确缩小 10%。

  上一轮 J 实测 70.3×70.3 → 本轮目标 63.3×63.3（-9.96%）
  做法：13 列固定 63.3px + 整块居中（等价于地图区域缩到约 90%），
        格子 aspect-ratio:1/1，行高由宽度自然决定。
  顺带利用省下的垂直空间试「放回第 8 行」（gap 1px）。

全部为浏览器运行时临时注入 CSS，零落盘前端、零改动、atexit 还原。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/正方形试做')
os.makedirs(OUT, exist_ok=True)
T = os.path.join(WB, 'runtime/server/client.html')
P = os.path.join(WB, 'styles/pixel/client.html')
_o = open(T, 'rb').read(); _m = hashlib.md5(_o).hexdigest()


def _r():
    open(T, 'wb').write(_o)
    assert hashlib.md5(open(T, 'rb').read()).hexdigest() == _m
    print('\n✓ runtime 已还原 md5', _m[:12])


atexit.register(_r)
open(T, 'wb').write(open(P, 'rb').read())   # 临时切暗黑像素版

BASE = """
html[data-qm-sq] #mapGrid .tile{
  aspect-ratio:1/1 !important;
  height:auto !important;min-height:0 !important;
  width:{S}px !important;max-width:{S}px !important;
  font-size:{FS}px !important;padding:1px !important;line-height:1.2 !important;
}
html[data-qm-sq] #mapGrid{
  grid-template-columns:repeat(13,{S}px) !important;
  grid-template-rows:none !important;
  justify-content:center !important;
  align-content:center !important;
  gap:{GAP}px !important;
  padding:2px !important;
}
html[data-qm-sq] #mapGrid .tile[data-qm-tile]{
  background-size:100% auto !important;background-position:center !important;
}
html[data-qm-sq] #mapGrid .tile:nth-child(-n+39),
html[data-qm-sq] #mapGrid .tile:nth-last-child(-n+{TAIL}){display:none !important}
"""

# L：格子缩 10%，但 13 列仍 1fr 铺满整个宽度 —— 没有两侧大留白
FULL = """
html[data-qm-sq] #mapGrid{
  grid-template-columns:repeat(13,1fr) !important;
  grid-template-rows:none !important;
  align-content:center !important;
  gap:{GAP}px !important;padding:2px !important;
}
html[data-qm-sq] #mapGrid .tile{
  aspect-ratio:1/1 !important;
  width:{S}px !important;max-width:{S}px !important;
  height:{S}px !important;min-height:0 !important;
  justify-self:center !important;
  font-size:{FS}px !important;padding:1px !important;line-height:1.2 !important;
}
html[data-qm-sq] #mapGrid .tile[data-qm-tile]{
  background-size:100% auto !important;background-position:center !important;
}
html[data-qm-sq] #mapGrid .tile:nth-child(-n+39),
html[data-qm-sq] #mapGrid .tile:nth-last-child(-n+{TAIL}){display:none !important}
"""

# 7 行 = 91 格 → 前后各砍 39；8 行 = 104 格 → 前 39 + 后 26
CASES = [
    # label, w, h, 格边长, 字号, gap, 隐藏尾部, 说明, 模板
    ('K_缩小10_7行', 1400, 630, 63.3, 9, 1, 39, '13 列 × 7 行，格 63.3px（原 70.3，-10%），整块居中', BASE),
    ('K_缩小10_8行', 1400, 630, 63.3, 9, 1, 26, '省下的高度放回第 8 行，视野 +1', BASE),
    ('L_缩小10_满铺', 1400, 630, 63.3, 9, 1, 39, '13 列仍铺满宽，格子缩 10% 居中，无两侧留白', FULL),
    ('K_缩小10_小屏', 800, 360, 30.5, 7, 1, 39, '800×360，格 30.5px（原 33.9，-10%）', BASE),
]

M = """()=>{
  var g=document.getElementById('mapGrid');
  var vis=[].filter.call(g.querySelectorAll('.tile'),function(e){return getComputedStyle(e).display!=='none'});
  if(!vis.length)return{err:'none'};
  var r=vis[0].getBoundingClientRect(),gr=g.getBoundingClientRect();
  var minT=1e9,maxB=0,minL=1e9,maxR=0;
  vis.forEach(function(e){var b=e.getBoundingClientRect();
    minT=Math.min(minT,b.top);maxB=Math.max(maxB,b.bottom);
    minL=Math.min(minL,b.left);maxR=Math.max(maxR,b.right);});
  var cols=new Set(vis.map(function(e){return Math.round(e.getBoundingClientRect().left)})).size;
  var rows=new Set(vis.map(function(e){return Math.round(e.getBoundingClientRect().top)})).size;
  return {tileW:+r.width.toFixed(1),tileH:+r.height.toFixed(1),
    ratio:+(r.width/r.height).toFixed(3),visible:vis.length,cols:cols,rows:rows,
    gridW:+gr.width.toFixed(1),gridH:+gr.height.toFixed(1),
    contentW:+(maxR-minL).toFixed(1),contentH:+(maxB-minT).toFixed(1),
    fitsX:minL>=gr.left-1&&maxR<=gr.right+1,
    fits:maxB<=gr.bottom+1&&minT>=gr.top-1,
    needScroll:+(g.scrollHeight-g.clientHeight).toFixed(1),
    fontSize:getComputedStyle(vis[0]).fontSize};
}"""


def login(pg):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for s, v in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', 'v018_preview'),
                 ('#code', 'TEST-ONLY'), ('#nick', '方格缩小'), ('#pass', 'test1234')]:
        pg.eval_on_selector(s, "(e,v)=>e.value=v", v)
    pg.click('#connect'); pg.wait_for_function("()=>window.me&&window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1200)


rep = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []
    for lab, w, h, S, FS, GAP, TAIL, desc, TPL in CASES:
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.on('pageerror', lambda e, l=lab: errs.append(l + ':' + str(e)))
        login(pg); pg.evaluate("()=>QM_TILE_ART.on()"); pg.wait_for_timeout(300)
        css = TPL.replace('{S}', str(S)).replace('{FS}', str(FS)).replace('{GAP}', str(GAP)).replace('{TAIL}', str(TAIL))
        pg.add_style_tag(content=css)
        pg.evaluate("()=>{document.documentElement.setAttribute('data-qm-sq','1');QM_TILE_ART.sweep();}")
        pg.wait_for_timeout(420); pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(150)
        m = pg.evaluate(M); m['说明'] = desc
        rep[lab] = m
        print('%-16s %s' % (lab, json.dumps(m, ensure_ascii=False)))
        p = os.path.join(OUT, '方格_%s_%dx%d.png' % (lab, w, h))
        pg.screenshot(path=p); print('  →', os.path.basename(p), os.path.getsize(p), 'B')
        pg.close()
    rep['JS异常'] = errs
    print('JS 异常', len(errs))
    b.close()

open(os.path.join(OUT, '缩小10量测.json'), 'w', encoding='utf-8').write(
    json.dumps(rep, ensure_ascii=False, indent=2))

# ---------------------------------------------------------------- 上下对照板
prev = os.path.join(OUT, '方格_正解_J_13x7_1400x630.png')
new = os.path.join(OUT, '方格_K_缩小10_7行_1400x630.png')
if os.path.exists(prev) and os.path.exists(new):
    a = Image.open(prev).convert('RGB'); c = Image.open(new).convert('RGB')
    W = 1400; H = 36
    out = Image.new('RGB', (W, H + a.height + H + c.height), '#0b0f12')
    d = ImageDraw.Draw(out)
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', 19)
    except Exception:
        f = ImageFont.load_default()
    d.text((16, 7), '上一版 J：格 70.3×70.3  13×7', fill='#e8c56a', font=f)
    out.paste(a, (0, H))
    d.text((16, H + a.height + 7), '本版 K：格 63.3×63.3（-10%）  13×7', fill='#8fe0e7', font=f)
    out.paste(c, (0, H + a.height + H))
    cp = os.path.join(OUT, '方格_缩小10_前后对照.png')
    out.save(cp)
    print('  → 方格_缩小10_前后对照.png', os.path.getsize(cp), 'B')

assert not rep['JS异常']
print('\n✓ 零 JS 异常')
