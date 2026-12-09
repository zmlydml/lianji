# -*- coding: utf-8 -*-
"""正解 J：13 列 × 居中 7 行，方格 70×70 满铺、无滚动、无空隙。

纯 CSS：隐藏视口前后各 3 行（169→91 格），玩家仍在中心；
剩余 91 格自动排成 13×7，行高由 aspect-ratio 决定 = 70px，
13 列铺满 944px 宽，7 行 = 490 + 12 gap = 502px < 容器 519px。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/正方形试做')
T = os.path.join(WB, 'runtime/server/client.html')
P = os.path.join(WB, 'styles/pixel/client.html')
_o = open(T, 'rb').read(); _m = hashlib.md5(_o).hexdigest()


def _r():
    open(T, 'wb').write(_o)
    assert hashlib.md5(open(T, 'rb').read()).hexdigest() == _m
    print('\n✓ 已还原 md5', _m[:12])


atexit.register(_r)
open(T, 'wb').write(open(P, 'rb').read())

CSS = """
html[data-qm-sq] #mapGrid .tile{
  aspect-ratio:1/1 !important;
  height:auto !important;min-height:0 !important;
  font-size:9px !important;padding:1px !important;line-height:1.2 !important;
}
html[data-qm-sq] #mapGrid{grid-template-rows:none !important;align-content:start !important}
html[data-qm-sq] #mapGrid .tile[data-qm-tile]{
  background-size:100% auto !important;background-position:center !important;
}
/* 前后各砍 3 行：13×13 → 13×7，玩家保持居中 */
html[data-qm-sq] #mapGrid .tile:nth-child(-n+39),
html[data-qm-sq] #mapGrid .tile:nth-last-child(-n+39){display:none !important}
"""
SMALL = CSS + """
html[data-qm-sq] #mapGrid .tile{font-size:7px !important}
"""

M = """()=>{
  var g=document.getElementById('mapGrid'),t=g&&g.querySelector('.tile:not([style*="display: none"])');
  var vis=[].filter.call(g.querySelectorAll('.tile'),function(e){return getComputedStyle(e).display!=='none'});
  if(!vis.length)return{err:'none'};
  var r=vis[0].getBoundingClientRect(),gr=g.getBoundingClientRect();
  var minT=1e9,maxB=0;vis.forEach(function(e){var b=e.getBoundingClientRect();
    minT=Math.min(minT,b.top);maxB=Math.max(maxB,b.bottom);});
  return {tileW:+r.width.toFixed(1),tileH:+r.height.toFixed(1),
    ratio:+(r.width/r.height).toFixed(3),visible:vis.length,
    gridH:+gr.height.toFixed(1),gridW:+gr.width.toFixed(1),
    contentH:+(maxB-minT).toFixed(1),fits:maxB<=gr.bottom+1,
    needScroll:+(g.scrollHeight-g.clientHeight).toFixed(1),
    fontSize:getComputedStyle(vis[0]).fontSize};
}"""


def login(pg):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for s, v in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', 'v018_preview'),
                 ('#code', 'TEST-ONLY'), ('#nick', '方格正解'), ('#pass', 'test1234')]:
        pg.eval_on_selector(s, "(e,v)=>e.value=v", v)
    pg.click('#connect'); pg.wait_for_function("()=>window.me&&window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1200)


rep = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []
    for lab, w, h, css in [('J_13x7', 1400, 630, CSS), ('J_13x7_小屏', 800, 360, SMALL)]:
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.on('pageerror', lambda e, l=lab: errs.append(l + ':' + str(e)))
        login(pg); pg.evaluate("()=>QM_TILE_ART.on()"); pg.wait_for_timeout(300)
        pg.add_style_tag(content=css)
        pg.evaluate("()=>{document.documentElement.setAttribute('data-qm-sq','1');QM_TILE_ART.sweep();}")
        pg.wait_for_timeout(400); pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(150)
        m = pg.evaluate(M); rep[lab] = m
        print('%-14s %s' % (lab, json.dumps(m, ensure_ascii=False)))
        p = os.path.join(OUT, '方格_正解_%s_%dx%d.png' % (lab, w, h))
        pg.screenshot(path=p); print('  →', os.path.basename(p), os.path.getsize(p), 'B')
        pg.close()
    rep['JS异常'] = errs; print('JS 异常', len(errs)); b.close()
open(os.path.join(OUT, '正解量测.json'), 'w', encoding='utf-8').write(json.dumps(rep, ensure_ascii=False, indent=2))
assert not rep['JS异常']
print('\n✓ 零 JS 异常')
