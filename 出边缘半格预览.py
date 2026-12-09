# -*- coding: utf-8 -*-
"""第 8 轮：用户「边缘留白的地方，将不完整的图格也显示出来，而不是空白」

  A 对照：QM_SQUARE.setEdges(false) → 第 7 轮状态，左右各 56px 纯留白
  B 定稿：左右各 13 个装饰半格（clone 首尾列），被 clip 裁约 8px → 露出不完整图格
  C 小屏 32 等比：同样补边缘
  D 重绘存活：等 3.5s 后装饰节点仍在、坐标仍对

零落盘前端改动，atexit 还原 runtime。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/边缘半格')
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
  var gr=g.getBoundingClientRect();
  var real=g.querySelectorAll('.tile:not([data-qm-sq-deco])');
  var dec=g.querySelectorAll('.tile[data-qm-sq-deco]');
  var full=0,partial=0,hidden=0;
  for(var i=0;i<real.length;i++){
    var b=real[i].getBoundingClientRect(),cs=getComputedStyle(real[i]);
    if(cs.display==='none'){hidden++;continue;}
    var vh=Math.min(b.bottom,gr.bottom)-Math.max(b.top,gr.top);
    if(vh<=0)continue;
    if(vh<b.height-1)partial++;else full++;
  }
  var t=real[0],tr=t?t.getBoundingClientRect():null;
  var b0=real[0].getBoundingClientRect(),b1=real[1].getBoundingClientRect();
  var b13=real[13]?real[13].getBoundingClientRect():null;
  /* 装饰半格：可见宽度 / 带贴图数 / 左右各几格可见 / 是否被裁 */
  var dv=[],art=0,artBg=0,leftN=0,rightN=0,clipped=0;
  for(var j=0;j<dec.length;j++){
    var e=dec[j],db=e.getBoundingClientRect(),cs2=getComputedStyle(e);
    if(cs2.display==='none')continue;
    var vw=Math.min(db.right,gr.right)-Math.max(db.left,gr.left);
    var vh2=Math.min(db.bottom,gr.bottom)-Math.max(db.top,gr.top);
    if(vw<=1||vh2<=1)continue;
    dv.push(+vw.toFixed(1));
    if(e.hasAttribute('data-qm-tile'))art++;
    if(cs2.backgroundImage&&cs2.backgroundImage!=='none')artBg++;
    if(db.left<gr.left)leftN++; else if(db.right>gr.right)rightN++;
    if(vw<db.width-1||vh2<db.height-1)clipped++;
    if(j<3){} /* noop */
  }
  var sample=null;
  if(dec.length){
    var e0=dec[0],c0=getComputedStyle(e0);
    sample={cls:e0.className,title:e0.getAttribute('title'),
      qmTile:e0.getAttribute('data-qm-tile'),
      bg:c0.backgroundImage.slice(0,42),left:e0.style.left,top:e0.style.top,
      pe:c0.pointerEvents,pos:c0.position};
  }
  var me=g.querySelector('.tile.me'),mr=me?me.getBoundingClientRect():null;
  var mini=document.getElementById('miniWrap');
  return {
    realTiles:real.length, decos:dec.length,
    tileW:tr?+tr.width.toFixed(1):null,tileH:tr?+tr.height.toFixed(1):null,
    ratio:tr?+(tr.width/tr.height).toFixed(3):null,
    gapX:+(b1.left-(b0.left+b0.width)).toFixed(2),
    gapY:b13?+(b13.top-(b0.top+b0.height)).toFixed(2):null,
    full:full,partial:partial,hidden:hidden,
    contentLeft:+(b0.left-gr.left).toFixed(1),
    contentRight:+(gr.right-real[12].getBoundingClientRect().right).toFixed(1),
    decoVisible:dv.length,decoWithArt:art,decoWithBg:artBg,decoClipped:clipped,
    decoLeftVisible:leftN,decoRightVisible:rightN,
    decoWMin:dv.length?Math.min.apply(null,dv):null,
    decoWMax:dv.length?Math.max.apply(null,dv):null,
    decoSample:sample,
    overflowY:getComputedStyle(g).overflowY,scrollTop:g.scrollTop,
    playerCenterY:mr?+((mr.top+mr.bottom)/2).toFixed(1):null,
    gridCenterY:+((gr.top+gr.bottom)/2).toFixed(1),
    gridW:+gr.width.toFixed(1),gridH:+gr.height.toFixed(1),
    miniTop:mini?+mini.getBoundingClientRect().top.toFixed(1):null,
    ver:window.QM_SQUARE&&window.QM_SQUARE.VERSION,
    audit:window.QM_SQUARE&&window.QM_SQUARE.audit()
  };
}"""


def login(pg):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for s, v in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', 'v018_preview'),
                 ('#code', 'TEST-ONLY'), ('#nick', '边缘半格'), ('#pass', 'test1234')]:
        pg.eval_on_selector(s, "(e,v)=>e.value=v", v)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me&&window.me.accountId", timeout=30000)
    pg.wait_for_selector('#mapGrid .tile[data-qm-sq-deco]', timeout=30000)
    pg.wait_for_timeout(900)


def shot(pg, name, clip=None):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p, clip=clip) if clip else pg.screenshot(path=p)
    print('  → %-52s %7d B' % (name, os.path.getsize(p)))
    return p


def edge_clip(pg, side, w=260, h=420):
    gr = pg.eval_on_selector('#mapGrid',
                             'e=>{var r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height}}')
    x = gr['x'] if side == 'left' else max(0, gr['x'] + gr['w'] - w)
    return {'x': max(0, x), 'y': max(0, gr['y'] + (gr['h'] - h) / 2),
            'width': w, 'height': h}


rep = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []

    # ---------- 主视口 ----------
    pg = b.new_page(viewport={'width': 1400, 'height': 630})
    pg.on('pageerror', lambda e: errs.append('1400:' + str(e)))
    login(pg)
    pg.evaluate("()=>{QM_THEME.reset();QM_TILE_ART.on();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(450); pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(200)

    # A：关闭边缘 → 旧状态（留白）
    pg.evaluate("()=>QM_SQUARE.setEdges(false)"); pg.wait_for_timeout(300)
    rep['A_边缘留白对照'] = pg.evaluate(M)
    print('【A 边缘留白】', json.dumps({k: v for k, v in rep['A_边缘留白对照'].items()
                                    if k not in ('decoSample', 'audit')}, ensure_ascii=False))
    a_png = shot(pg, '边缘_A_留白对照_1400x630.png')
    shot(pg, '边缘_A_左侧留白_局部.png', edge_clip(pg, 'left'))

    # B：开启边缘 → 定稿
    pg.evaluate("()=>QM_SQUARE.setEdges(true)"); pg.wait_for_timeout(450)
    pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(200)
    rep['B_边缘半格定稿'] = pg.evaluate(M)
    print('【B 边缘半格】', json.dumps({k: v for k, v in rep['B_边缘半格定稿'].items()
                                    if k not in ('decoSample', 'audit')}, ensure_ascii=False))
    print('  装饰样本:', json.dumps(rep['B_边缘半格定稿']['decoSample'], ensure_ascii=False))
    b_png = shot(pg, '边缘_B_定稿_1400x630.png')
    shot(pg, '边缘_B_左侧半格_局部.png', edge_clip(pg, 'left'))
    shot(pg, '边缘_B_右侧半格_局部.png', edge_clip(pg, 'right'))

    # D：等重绘后仍存活
    pg.wait_for_timeout(3600)
    rep['D_重绘后存活'] = pg.evaluate(M)
    print('【D 重绘后】decos=%s decoVisible=%s gapX=%s' %
          (rep['D_重绘后存活']['decos'], rep['D_重绘后存活']['decoVisible'],
           rep['D_重绘后存活']['gapX']))
    shot(pg, '边缘_D_重绘后_1400x630.png')
    pg.close()

    # ---------- 小屏 ----------
    pg = b.new_page(viewport={'width': 800, 'height': 360})
    pg.on('pageerror', lambda e: errs.append('800:' + str(e)))
    login(pg); pg.evaluate("()=>{QM_TILE_ART.on();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(450); pg.evaluate("()=>QM_TILE_ART.sweep()"); pg.wait_for_timeout(200)
    rep['C_小屏32'] = pg.evaluate(M)
    print('【C 小屏32】', json.dumps({k: v for k, v in rep['C_小屏32'].items()
                                  if k not in ('decoSample', 'audit')}, ensure_ascii=False))
    shot(pg, '边缘_C_小屏32_800x360.png')
    pg.close()

    rep['JS异常'] = errs
    print('JS 异常', len(errs))
    b.close()

open(os.path.join(OUT, '边缘验收报告.json'), 'w', encoding='utf-8').write(
    json.dumps(rep, ensure_ascii=False, indent=2))

# ---------------------------------------------------------------- 前后对照板
a = Image.open(a_png).convert('RGB'); c = Image.open(b_png).convert('RGB')
W, H = 1400, 34
out = Image.new('RGB', (W, H + a.height + H + c.height), '#0b0f12')
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', 18)
except Exception:
    f = ImageFont.load_default()
d.text((14, 6), '上一版：紧贴后左右各留 56px 纯深色底（空白）', fill='#e39a8a', font=f)
out.paste(a, (0, H))
d.text((14, H + a.height + 6), '本版：留白处补上被裁掉的不完整图格，带地形贴图与格名，与中间格无缝衔接',
       fill='#8fe0e7', font=f)
out.paste(c, (0, H + a.height + H))
cp = os.path.join(OUT, '边缘_前后对照.png')
out.save(cp)
print('  → 边缘_前后对照.png', os.path.getsize(cp), 'B')

# ---------------------------------------------------------------- 硬断言
A, B, C, D = (rep['A_边缘留白对照'], rep['B_边缘半格定稿'],
              rep['C_小屏32'], rep['D_重绘后存活'])
assert A['decoVisible'] == 0, '对照态不该显示装饰格'
assert B['decos'] == 26, '装饰格数量不对：%s' % B['decos']
assert B['decoVisible'] >= 10, '边缘没显示出不完整图格'
assert B['decoClipped'] >= 10, '装饰格没有被裁（不是「不完整」）'
assert B['decoWMax'] < B['tileW'], '装饰格是完整格，不是被裁的半格'
assert B['decoWithArt'] >= 10, '边缘格子没带地形属性'
assert B['decoWithBg'] >= 8, '可见边缘格多数没有实际贴图，会接近空白'
assert B['decoLeftVisible'] > 0 and B['decoRightVisible'] > 0, '左右两侧没都补上'
assert B['decoSample']['pe'] == 'none', '装饰格会吃掉点击'
assert B['realTiles'] == 169 and B['hidden'] == 0, '真实 169 格被破坏'
assert B['tileW'] == 64.0 and B['ratio'] == 1.0, '不是严格 64 正方形'
assert B['gapX'] == 0 and B['gapY'] == 0, '格间又分开了'
assert B['partial'] > 0, '上下半格丢了'
assert abs(B['playerCenterY'] - B['gridCenterY']) < 12, '玩家没居中'
assert B['overflowY'] in ('clip', 'hidden') and B['scrollTop'] == 0, '裁切被破坏'
assert D['decos'] == 26 and D['decoVisible'] >= 10 and D['gapX'] == 0, '重绘后边缘层丢了'
assert C['decos'] == 26 and C['decoVisible'] >= 8 and C['gapX'] == 0, '小屏没补边缘'
assert C['miniTop'] == 0, '小屏小地图没贴顶'
assert not rep['JS异常'], '有 JS 异常'
print('\n✓ 全部通过：留白→不完整半格 / 带贴图 / 被裁 / 左右都有 / 169 格与紧贴不变 / 重绘存活 / 小屏')
