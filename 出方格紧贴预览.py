# -*- coding: utf-8 -*-
"""第 7 轮：用户「图格之间应该贴在一起啊，为什么变成分开了」

对照三种状态，重点量测**同一行相邻两格的水平空隙 gapX**：
  A 旧版有缝（临时注入回上一版 CSS，仅用于前后对照）
  B 定稿 qm-square/1.1：列宽=64px + gap:0 + 圆角0 → gapX=0
  D 小屏 32 等比 → 也应 gapX=0

零落盘前端改动，atexit 还原 runtime。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/方格紧贴')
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

# 精确复现上一版「分开」的 CSS，只用于对照
OLD_GAP_CSS = """
html[data-qm-square] #mapGrid{
  grid-template-columns:repeat(13,minmax(0,1fr)) !important;
  gap:1px !important;
  justify-content:stretch !important;
}
html[data-qm-square] #mapGrid .tile{
  width:64px !important;max-width:64px !important;
  justify-self:center !important;align-self:center !important;
  border-radius:3px !important;
}
"""

M = """()=>{
  var g=document.getElementById('mapGrid');
  if(!g)return{err:'no grid'};
  var gr=g.getBoundingClientRect(),a=g.querySelectorAll('.tile');
  var full=0,partial=0,hidden=0,visible=0;
  for(var i=0;i<a.length;i++){
    var b=a[i].getBoundingClientRect(),cs=getComputedStyle(a[i]);
    if(cs.display==='none'){hidden++;continue;}
    var vh=Math.min(b.bottom,gr.bottom)-Math.max(b.top,gr.top);
    if(vh<=0)continue;
    visible++;
    if(vh<b.height-1)partial++;else full++;
  }
  var t=g.querySelector('.tile'),tr=t?t.getBoundingClientRect():null;
  var b0=a[0].getBoundingClientRect(),b1=a[1].getBoundingClientRect();
  var b13=a[13]?a[13].getBoundingClientRect():null;
  var me=g.querySelector('.tile.me'),mr=me?me.getBoundingClientRect():null;
  var mini=document.getElementById('miniWrap');
  var cs=t?getComputedStyle(t):null;
  return {
    tileW:tr?+tr.width.toFixed(1):null,tileH:tr?+tr.height.toFixed(1):null,
    ratio:tr?+(tr.width/tr.height).toFixed(3):null,
    gapX:+(b1.left-(b0.left+b0.width)).toFixed(2),
    gapY:b13?+(b13.top-(b0.top+b0.height)).toFixed(2):null,
    radius:cs?cs.borderRadius:null,
    tiles:a.length,visible:visible,full:full,partial:partial,hidden:hidden,
    gridW:+gr.width.toFixed(1),gridH:+gr.height.toFixed(1),
    contentLeft:+(b0.left-gr.left).toFixed(1),
    contentRight:+(gr.right-a[12].getBoundingClientRect().right).toFixed(1),
    overflowY:getComputedStyle(g).overflowY,scrollTop:g.scrollTop,
    playerCenterY:mr?+((mr.top+mr.bottom)/2).toFixed(1):null,
    gridCenterY:+((gr.top+gr.bottom)/2).toFixed(1),
    fontSize:cs?cs.fontSize:null,
    miniTop:mini?+mini.getBoundingClientRect().top.toFixed(1):null,
    ver:window.QM_SQUARE&&window.QM_SQUARE.VERSION,
    audit:window.QM_SQUARE&&window.QM_SQUARE.audit()
  };
}"""


def login(pg):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for s, v in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', 'v018_preview'),
                 ('#code', 'TEST-ONLY'), ('#nick', '方格紧贴'), ('#pass', 'test1234')]:
        pg.eval_on_selector(s, "(e,v)=>e.value=v", v)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me&&window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1300)


def shot(pg, name, clip=None):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p, clip=clip) if clip else pg.screenshot(path=p)
    print('  → %-50s %7d B' % (name, os.path.getsize(p)))
    return p


def local_clip(pg, w=420, h=280):
    gr = pg.eval_on_selector('#mapGrid', 'e=>{var r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height}}')
    return {'x': max(0, gr['x'] + (gr['w'] - w) / 2),
            'y': max(0, gr['y'] + (gr['h'] - h) / 2),
            'width': w, 'height': h}


rep = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []

    # ---------- 1400×630：A 旧版有缝 → B 定稿紧贴 → C fill ----------
    pg = b.new_page(viewport={'width': 1400, 'height': 630})
    pg.on('pageerror', lambda e: errs.append('1400:' + str(e)))
    login(pg)
    pg.evaluate("()=>{QM_THEME.reset();QM_TILE_ART.on();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(400)

    # A：注入旧 CSS 复现「分开」
    pg.add_style_tag(content=OLD_GAP_CSS)
    pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(250)
    rep['A_旧版有缝'] = pg.evaluate(M)
    print('【A 旧版有缝】', json.dumps(rep['A_旧版有缝'], ensure_ascii=False))
    a_png = shot(pg, '紧贴_A_旧版有缝_1400x630.png')
    shot(pg, '紧贴_A_旧版有缝_局部.png', local_clip(pg))

    # 移除旧 CSS → 回到定稿 B
    pg.evaluate("()=>{var s=[].find.call(document.querySelectorAll('style'),function(e){return e.textContent.indexOf('repeat(13,minmax(0,1fr))')>=0&&e.textContent.indexOf('border-radius:3px')>=0});if(s)s.remove();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(300)
    pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(150)
    rep['B_定稿紧贴'] = pg.evaluate(M)
    print('【B 定稿紧贴】', json.dumps(rep['B_定稿紧贴'], ensure_ascii=False))
    b_png = shot(pg, '紧贴_B_定稿紧贴_1400x630.png')
    shot(pg, '紧贴_B_定稿紧贴_局部.png', local_clip(pg))

    # 回退到长方形
    pg.evaluate("()=>QM_SQUARE.off()"); pg.wait_for_timeout(280)
    rep['回长方形'] = pg.evaluate(M)
    pg.evaluate("()=>QM_SQUARE.on()"); pg.wait_for_timeout(200)
    pg.close()

    # ---------- 小屏 800×360 ----------
    pg = b.new_page(viewport={'width': 800, 'height': 360})
    pg.on('pageerror', lambda e: errs.append('800:' + str(e)))
    login(pg); pg.evaluate("()=>{QM_TILE_ART.on();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(400); pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(150)
    rep['D_小屏32紧贴'] = pg.evaluate(M)
    print('【D 小屏32】', json.dumps(rep['D_小屏32紧贴'], ensure_ascii=False))
    shot(pg, '紧贴_D_小屏32_800x360.png')
    pg.close()

    rep['JS异常'] = errs
    print('JS 异常', len(errs))
    b.close()

open(os.path.join(OUT, '紧贴验收报告.json'), 'w', encoding='utf-8').write(
    json.dumps(rep, ensure_ascii=False, indent=2))

# ---------------------------------------------------------------- 对照板
a = Image.open(a_png).convert('RGB'); c = Image.open(b_png).convert('RGB')
W, H = 1400, 34
out = Image.new('RGB', (W, H + a.height + H + c.height), '#0b0f12')
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', 18)
except Exception:
    f = ImageFont.load_default()
d.text((14, 6), '上一版：列 1fr 铺满 944px、格固定 64px 居中 → 格间漏出约 8.7px 缝',
       fill='#e39a8a', font=f)
out.paste(a, (0, H))
d.text((14, H + a.height + 6), '本版：列宽 = 格宽 = 64px、gap 0、圆角 0 → 格与格紧贴无缝',
       fill='#8fe0e7', font=f)
out.paste(c, (0, H + a.height + H))
cp = os.path.join(OUT, '紧贴_前后对照.png')
out.save(cp)
print('  → 紧贴_前后对照.png', os.path.getsize(cp), 'B')

# ---------------------------------------------------------------- 硬断言
B = rep['B_定稿紧贴']
assert B['gapX'] == 0 and B['gapY'] == 0, '格间仍有缝：%s / %s' % (B['gapX'], B['gapY'])
assert B['tileW'] == 64.0 and B['tileH'] == 64.0 and B['ratio'] == 1.0, '不是严格 64 正方形'
assert B['tiles'] == 169 and B['hidden'] == 0, '有格子被隐藏'
assert B['partial'] > 0, '边缘半格丢了'
assert abs(B['playerCenterY'] - B['gridCenterY']) < 12, '玩家没居中'
assert B['overflowY'] in ('clip', 'hidden') and B['scrollTop'] == 0, '裁切被破坏'
assert B['radius'] == '0px', '圆角没归零，紧贴时仍会挖出小三角缝'
assert rep['A_旧版有缝']['gapX'] > 5, '旧版对照没复现出缝'
assert rep['D_小屏32紧贴']['gapX'] == 0 and rep['D_小屏32紧贴']['tileW'] == 32.0, '小屏没紧贴'
assert rep['D_小屏32紧贴']['miniTop'] == 0, '小屏小地图没贴顶'
assert not rep['JS异常'], '有 JS 异常'
print('\n✓ 全部通过：定稿 gapX=gapY=0 / 严格 64 / 169 全在 / 半格 / 居中 / 可裁切 / 小屏也紧贴')
