# -*- coding: utf-8 -*-
"""正式方格层 64×64 实机预览与验收（真实 Chromium + 真实服务端）。

临时把 runtime/server/client.html 换成 styles/square/client.html，
atexit 保证还原为暗黑厚涂版。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/方格正式')
os.makedirs(OUT, exist_ok=True)
T = os.path.join(WB, 'runtime/server/client.html')
SQ = os.path.join(WB, 'styles/square/client.html')
_o = open(T, 'rb').read(); _m = hashlib.md5(_o).hexdigest()


def _r():
    open(T, 'wb').write(_o)
    assert hashlib.md5(open(T, 'rb').read()).hexdigest() == _m
    print('\n✓ runtime 已还原 md5', _m[:12])


atexit.register(_r)
open(T, 'wb').write(open(SQ, 'rb').read())

M = """()=>{
  var g=document.getElementById('mapGrid');
  if(!g)return{err:'no grid'};
  var gr=g.getBoundingClientRect(),a=g.querySelectorAll('.tile');
  var full=0,partial=0,hidden=0,visible=0,minT=1e9,maxB=0;
  var first=null, last=null;
  for(var i=0;i<a.length;i++){
    var b=a[i].getBoundingClientRect(),cs=getComputedStyle(a[i]);
    if(cs.display==='none'){hidden++;continue;}
    var vh=Math.min(b.bottom,gr.bottom)-Math.max(b.top,gr.top);
    if(vh<=0)continue;
    visible++;
    if(vh<b.height-1){partial++; if(!first)first={name:(a[i].getAttribute('title')||'').slice(0,30),visH:+vh.toFixed(1)};
      last={name:(a[i].getAttribute('title')||'').slice(0,30),visH:+vh.toFixed(1)};}
    else full++;
    minT=Math.min(minT,b.top);maxB=Math.max(maxB,b.bottom);
  }
  var t=g.querySelector('.tile'),tr=t?t.getBoundingClientRect():null;
  var me=g.querySelector('.tile.me'),mr=me?me.getBoundingClientRect():null;
  var mini=document.getElementById('miniWrap');
  return {
    tileW:tr?+tr.width.toFixed(1):null,tileH:tr?+tr.height.toFixed(1):null,
    ratio:tr?+(tr.width/tr.height).toFixed(3):null,
    tiles:a.length,visible:visible,full:full,partial:partial,hidden:hidden,
    firstPartial:first,lastPartial:last,
    gridW:+gr.width.toFixed(1),gridH:+gr.height.toFixed(1),
    contentH:+(maxB-minT).toFixed(1),
    needScroll:+(g.scrollHeight-g.clientHeight).toFixed(1),
    overflowY:getComputedStyle(g).overflowY,
    scrollTop:g.scrollTop,
    playerCenterY:mr?+((mr.top+mr.bottom)/2).toFixed(1):null,
    gridCenterY:+((gr.top+gr.bottom)/2).toFixed(1),
    fontSize:t?getComputedStyle(t).fontSize:null,
    bgSize:t?getComputedStyle(t).backgroundSize:null,
    miniTop:mini?+mini.getBoundingClientRect().top.toFixed(1):null,
    api:typeof window.QM_SQUARE, ver:window.QM_SQUARE&&window.QM_SQUARE.VERSION,
    on:window.QM_SQUARE&&window.QM_SQUARE.isOn(),
    audit:window.QM_SQUARE&&window.QM_SQUARE.audit()
  };
}"""


def login(pg):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for s, v in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', 'v018_preview'),
                 ('#code', 'TEST-ONLY'), ('#nick', '方格正式'), ('#pass', 'test1234')]:
        pg.eval_on_selector(s, "(e,v)=>e.value=v", v)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me&&window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1300)


def shot(pg, name, clip=None):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p, clip=clip) if clip else pg.screenshot(path=p)
    print('  → %-48s %7d B' % (name, os.path.getsize(p)))
    return p


rep = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []

    # ---------- 主视口 1400×630 ----------
    pg = b.new_page(viewport={'width': 1400, 'height': 630})
    pg.on('pageerror', lambda e: errs.append('1400:' + str(e)))
    login(pg)
    pg.evaluate("()=>{QM_THEME.reset();QM_TILE_ART.on();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(420)
    pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(150)
    m = pg.evaluate(M); rep['主视口_64'] = m
    print('【主视口 1400×630 · 64×64】', json.dumps(m, ensure_ascii=False))
    main_png = shot(pg, '方格_正式_主界面_1400x630.png')

    # 边缘半格局部放大（地图区上沿 0~170）
    gr = pg.eval_on_selector('#mapGrid', 'e=>{var r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}}')
    clip = {'x': max(0, gr['x']), 'y': max(0, gr['y']), 'width': min(700, gr['w']), 'height': 170}
    edge = shot(pg, '方格_正式_上沿半格_局部.png', clip)

    # S1b 对照：贴图按高度铺满、左右裁
    pg.evaluate("()=>QM_SQUARE.setFit('cover')"); pg.wait_for_timeout(250)
    rep['S1b'] = pg.evaluate("()=>getComputedStyle(document.querySelector('#mapGrid .tile[data-qm-tile]')).backgroundSize")
    shot(pg, '方格_正式_贴图铺满S1b_1400x630.png')
    pg.evaluate("()=>QM_SQUARE.setFit('center')"); pg.wait_for_timeout(200)

    # 关闭回长方形（回归）
    pg.evaluate("()=>QM_SQUARE.off()"); pg.wait_for_timeout(300)
    off = pg.evaluate(M); rep['关闭回长方形'] = off
    print('【关闭回长方形】格', off['tileW'], '×', off['tileH'], 'ratio', off['ratio'])
    shot(pg, '方格_正式_关闭回长方形_1400x630.png')
    pg.evaluate("()=>QM_SQUARE.on()"); pg.wait_for_timeout(250)
    pg.close()

    # ---------- 小屏 800×360：默认 32 等比 ----------
    pg = b.new_page(viewport={'width': 800, 'height': 360})
    pg.on('pageerror', lambda e: errs.append('800:' + str(e)))
    login(pg); pg.evaluate("()=>{QM_TILE_ART.on();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(420); pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(150)
    m2 = pg.evaluate(M); rep['小屏_32等比'] = m2
    print('【小屏 800×360 · 32 等比】', json.dumps(m2, ensure_ascii=False))
    shot(pg, '方格_正式_小屏_32等比_800x360.png')

    # 小屏也强制 64
    pg.evaluate("()=>QM_SQUARE.setSmall('64')"); pg.wait_for_timeout(320)
    m3 = pg.evaluate(M); rep['小屏_强制64'] = m3
    print('【小屏强制 64】', json.dumps(m3, ensure_ascii=False))
    shot(pg, '方格_正式_小屏_强制64_800x360.png')

    # 换肤叠加
    pg.evaluate("()=>QM_THEME.use('zhujian')"); pg.wait_for_timeout(300)
    rep['换肤叠加'] = pg.evaluate("()=>({theme:QM_THEME.current&&QM_THEME.current(),img:getComputedStyle(document.querySelector('#mapGrid .tile[data-qm-tile]')).backgroundImage.slice(0,30)})")
    pg.close()

    rep['JS异常'] = errs
    print('JS 异常', len(errs))
    b.close()

open(os.path.join(OUT, '验收报告.json'), 'w', encoding='utf-8').write(
    json.dumps(rep, ensure_ascii=False, indent=2))

# ---------------------------------------------------------------- 标注对照板
a = Image.open(main_png).convert('RGB')
c = Image.open(os.path.join(OUT, '方格_正式_关闭回长方形_1400x630.png')).convert('RGB')
W, H = 1400, 34
out = Image.new('RGB', (W, H + a.height + H + c.height), '#0b0f12')
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', 18)
except Exception:
    f = ImageFont.load_default()
d.text((14, 6), '定稿：64×64 方格 · 13×13 全保留 · 上下边缘裁出半格（不隐藏任何格子）',
       fill='#8fe0e7', font=f)
out.paste(a, (0, H))
d.text((14, H + a.height + 6), '对照：QM_SQUARE.off() 一键回到原始长方形格',
       fill='#e8c56a', font=f)
out.paste(c, (0, H + a.height + H))
cp = os.path.join(OUT, '方格_正式_定稿与回退对照.png')
out.save(cp)
print('  → 方格_正式_定稿与回退对照.png', os.path.getsize(cp), 'B')

# ---------------------------------------------------------------- 硬断言
assert rep['主视口_64']['tileW'] == 64.0 and rep['主视口_64']['tileH'] == 64.0, '格不是 64×64'
assert rep['主视口_64']['ratio'] == 1.0, '不是正方形'
assert rep['主视口_64']['tiles'] == 169 and rep['主视口_64']['hidden'] == 0, '有格子被隐藏'
assert rep['主视口_64']['partial'] > 0, '边缘没有半格'
assert rep['主视口_64']['overflowY'] in ('clip', 'hidden'), '裁切未生效'
assert rep['主视口_64']['scrollTop'] == 0, '容器被滚走了'
assert abs(rep['主视口_64']['playerCenterY'] - rep['主视口_64']['gridCenterY']) < 12, '玩家没居中'
assert rep['关闭回长方形']['ratio'] > 1.5, 'off() 未回长方形'
assert rep['小屏_32等比']['tileW'] == 32.0, '小屏等比没生效'
assert rep['小屏_强制64']['tileW'] == 64.0, '小屏强制 64 没生效'
assert rep['小屏_32等比']['miniTop'] == 0, '小屏小地图没贴顶'
assert not rep['JS异常'], '有 JS 异常'
print('\n✓ 全部硬断言通过（64×64 / 169 格全在 / 半格 / 玩家居中 / 可回退 / 双小屏 / 零异常）')
