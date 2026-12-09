# -*- coding: utf-8 -*-
"""两种「真·正方形格且零 JS / 零服务端改动」的纯 CSS 方案对比。

几何根因：地图容器 944×519（1.82:1），服务端视口 13×13。
13 个方格铺满宽 → 每格 70×70 → 13 行需 910px，容器只有 519px。
只改 aspect-ratio 会被 grid 行高压回去（上一轮 B 图已证实）。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/正方形试做')
os.makedirs(OUT, exist_ok=True)
T = os.path.join(WB, 'runtime/server/client.html')
P = os.path.join(WB, 'styles/pixel/client.html')
_orig = open(T, 'rb').read()
_md5 = hashlib.md5(_orig).hexdigest()


def _restore():
    open(T, 'wb').write(_orig)
    assert hashlib.md5(open(T, 'rb').read()).hexdigest() == _md5
    print('\n✓ runtime 已还原 md5', _md5[:12])


atexit.register(_restore)
open(T, 'wb').write(open(P, 'rb').read())   # 临时切到像素版

COMMON = """
html[data-qm-sq] #mapGrid .tile{
  aspect-ratio:1/1 !important;
  height:auto !important;
  min-height:0 !important;
  font-size:8px !important;
  padding:1px !important;
  line-height:1.2 !important;
}
html[data-qm-sq] #mapGrid{grid-template-rows:none !important}
html[data-qm-sq] #mapGrid .tile[data-qm-tile]{
  background-size:100% auto !important;
  background-position:center !important;
}
"""
# H：13 列 × 13 行全保留，地图区上下滚动
H = COMMON + """
html[data-qm-sq="scroll"] #mapGrid{
  overflow-y:auto !important;
  align-content:start !important;
}
"""
# I：13 列不变，格子缩到 40px 并居中，13 行 × 40px ≈ 520px 正好铺满
I = COMMON + """
html[data-qm-sq="compact"] #mapGrid{
  grid-auto-rows:40px !important;
  align-content:center !important;
}
html[data-qm-sq="compact"] #mapGrid .tile{
  width:40px !important;
  max-width:40px !important;
  height:40px !important;
  aspect-ratio:1/1 !important;
  justify-self:center !important;
}
"""
# I 小屏：容器约 470×249 → 格 18px，13 行 = 234 + gap ≈ 258
I_SMALL = COMMON + """
html[data-qm-sq="compact"] #mapGrid{
  grid-auto-rows:18px !important;
  align-content:center !important;
}
html[data-qm-sq="compact"] #mapGrid .tile{
  width:18px !important;max-width:18px !important;height:18px !important;
  aspect-ratio:1/1 !important;justify-self:center !important;
  font-size:6px !important;
}
"""

MEASURE = """()=>{
  var g=document.getElementById('mapGrid'),t=g&&g.querySelector('.tile');
  if(!t)return{err:'no tile'};
  var r=t.getBoundingClientRect(),gr=g.getBoundingClientRect(),cs=getComputedStyle(t);
  var all=g.querySelectorAll('.tile'),ov=0,minT=1e9,maxB=0;
  all.forEach(function(e){var b=e.getBoundingClientRect();
    if(b.top<gr.top-1||b.bottom>gr.bottom+1)ov++;
    minT=Math.min(minT,b.top);maxB=Math.max(maxB,b.bottom);});
  return {tileW:+r.width.toFixed(1),tileH:+r.height.toFixed(1),
    ratio:+(r.width/r.height).toFixed(3),
    gridH:+gr.height.toFixed(1),gridW:+gr.width.toFixed(1),
    scrollH:g.scrollHeight,clientH:g.clientHeight,
    needScroll:+(g.scrollHeight-g.clientHeight).toFixed(1),
    tiles:all.length,overlapOrClipped:ov,
    contentTop:+minT.toFixed(1),contentBottom:+maxB.toFixed(1),
    fontSize:cs.fontSize,bgSize:cs.backgroundSize};
}"""


def login(pg):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for s, v in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', 'v018_preview'),
                 ('#code', 'TEST-ONLY'), ('#nick', '方格可行'), ('#pass', 'test1234')]:
        pg.eval_on_selector(s, "(e,v)=>e.value=v", v)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me&&window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1200)


rep = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []
    for label, w, h, css, mode in [
        ('H_滚动', 1400, 630, H, 'scroll'),
        ('I_紧凑', 1400, 630, I, 'compact'),
        ('I_紧凑_小屏', 800, 360, I_SMALL, 'compact'),
    ]:
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.on('pageerror', lambda e, l=label: errs.append(l + ':' + str(e)))
        login(pg)
        pg.evaluate("()=>QM_TILE_ART.on()")
        pg.wait_for_timeout(300)
        pg.add_style_tag(content=css)
        pg.evaluate("(m)=>{document.documentElement.setAttribute('data-qm-sq',m);QM_TILE_ART.sweep();}", mode)
        pg.wait_for_timeout(400)
        pg.evaluate("()=>QM_TILE_ART.sweep()")
        pg.wait_for_timeout(150)
        m = pg.evaluate(MEASURE)
        rep[label] = m
        print('%-16s %s' % (label, json.dumps(m, ensure_ascii=False)))
        p = os.path.join(OUT, '方格_可行_%s_%dx%d.png' % (label, w, h))
        pg.screenshot(path=p)
        print('  →', os.path.basename(p), os.path.getsize(p), 'B')
        # 滚动版额外截一张「往下滚」的图，证明 13 行都在
        if mode == 'scroll':
            pg.evaluate("()=>{document.getElementById('mapGrid').scrollTop=380;}")
            pg.wait_for_timeout(200)
            p2 = os.path.join(OUT, '方格_可行_H_滚动_下半_%dx%d.png' % (w, h))
            pg.screenshot(path=p2)
            print('  →', os.path.basename(p2), os.path.getsize(p2), 'B')
        pg.close()
    rep['JS异常'] = errs
    print('JS 异常', len(errs))
    b.close()

open(os.path.join(OUT, '可行方案量测.json'), 'w', encoding='utf-8').write(
    json.dumps(rep, ensure_ascii=False, indent=2))
assert not rep['JS异常']
print('\n✓ 零 JS 异常')
