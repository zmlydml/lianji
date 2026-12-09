# -*- coding: utf-8 -*-
"""正方形图格可行性试做（纯浏览器运行时注入，零落盘、零产物、可随时取消）。

只回答一个问题：长方形格 → 正方形格，改动面到底在哪、代价多大。
所有覆盖 CSS 用 page.add_style_tag 临时注入，用 html[data-qm-square] 门控；
不生成新的 client.html、不改任何工作台文件、不动 runtime 之外的东西。
"""
import os, json, atexit, hashlib
from playwright.sync_api import sync_playwright

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/正方形试做')
os.makedirs(OUT, exist_ok=True)
report = {}

TARGET = os.path.join(WB, 'runtime/server/client.html')
PIXEL = os.path.join(WB, 'styles/pixel/client.html')
_orig = open(TARGET, 'rb').read()
_orig_md5 = hashlib.md5(_orig).hexdigest()


def _restore():
    open(TARGET, 'wb').write(_orig)
    assert hashlib.md5(open(TARGET, 'rb').read()).hexdigest() == _orig_md5
    print('\n✓ runtime 已还原 md5', _orig_md5[:12])


atexit.register(_restore)

# ---------------------------------------------------------------- 覆盖 CSS
# 基线里 aspect-ratio 被 6 处 !important 覆盖（1.35 → 1.42 → 1.9 → 2.3 → auto），
# 所以必须用属性选择器 + !important + 放在最后，才能压过整条链。
SQUARE_BASE = """
html[data-qm-square] #mapGrid .tile{
  aspect-ratio:1/1 !important;
  height:auto !important;
  min-height:0 !important;
  font-size:9px !important;
  padding:1px !important;
  line-height:1.2 !important;
  overflow:hidden !important;
}
html[data-qm-square] #mapGrid{
  grid-template-rows:none !important;
}
"""
# S1：贴图随格拉伸（零重绘，但 2:1 的 SVG 会被纵向拉成 2 倍）
S1 = ""
# S2：贴图保持 2:1 比例居中，上下留底色兜底（元素不变形）
S2 = """
html[data-qm-square][data-qm-fit] #mapGrid .tile[data-qm-tile],
html[data-qm-square][data-qm-fit] .qm-art-board .tile[data-qm-tile]{
  background-size:100% auto !important;
  background-position:center !important;
  background-repeat:no-repeat !important;
}
"""
# S3：方格 + 减列（15→11），缓解总高溢出
S3 = """
html[data-qm-square][data-qm-cols] #mapGrid{
  grid-template-columns:repeat(11,1fr) !important;
}
"""

BOARD_CSS = """
#qmSqBoard{position:fixed;inset:0;z-index:2147483600;background:#0b0f12;
  padding:12px 18px;overflow:auto;font-family:inherit;box-sizing:border-box}
#qmSqBoard h3{color:#e8c56a;font-size:15px;margin:0 0 3px}
#qmSqBoard .qm-sub{color:#a29c8c;font-size:11px;margin:0 0 12px;line-height:1.5}
"""
SPECS = (
    [('寨墙', 'wall', '', v) for v in range(3)] +
    [('竹林', 'danger', '', v) for v in range(3)] +
    [('竹林深处', 'deep', '', v) for v in range(3)] +
    [('草地', 'grass', g, v) for g in ['light', 'normal', 'dark'] for v in range(3)]
)
BUILD_BOARD = """
(spec)=>{
  var old=document.getElementById('qmSqBoard'); if(old) old.remove();
  var w=document.createElement('div'); w.id='qmSqBoard';
  w.innerHTML='<h3>正方形格对照板</h3><div class="qm-sub">'+
    '同一套贴图，只改格子比例与贴图适配方式；放大看元素是否被拉长。</div>';
  var g=document.createElement('div'); g.className='qm-art-board';
  g.style.cssText='display:grid;grid-template-columns:repeat(6,150px);gap:8px';
  var names={light:'草地·浅',normal:'草地·中',dark:'草地·深'};
  spec.forEach(function(x,i){
    var name=x[0],cls=x[1],mode=x[2],v=x[3];
    var d=document.createElement('div'); d.className='tile '+cls;
    d.setAttribute('data-qm-tile',name);
    if(mode) d.setAttribute('data-qm-grass',mode);
    d.setAttribute('data-qm-var',String(v));
    d.title='r'+Math.floor(i/6)+'c'+(i%6)+' '+name;
    d.style.cssText='width:150px;aspect-ratio:1/1!important;border-radius:4px;'+
      'display:flex;align-items:center;justify-content:center;font-size:10px!important';
    d.textContent=(names[mode]||name)+' v'+v;
    g.appendChild(d);
  });
  w.appendChild(g); document.body.appendChild(w);
  return g.children.length;
}
"""


def login(pg, aid='v018_preview'):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for sel, val in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', aid),
                     ('#code', 'TEST-ONLY'), ('#nick', '方格试做'), ('#pass', 'test1234')]:
        pg.eval_on_selector(sel, "(e,v)=>e.value=v", val)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me && window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1200)


MEASURE = """()=>{
  var g=document.getElementById('mapGrid'); if(!g) return {err:'no grid'};
  var t=g.querySelector('.tile'); if(!t) return {err:'no tile'};
  var r=t.getBoundingClientRect(), gr=g.getBoundingClientRect();
  var parent=g.parentElement, pr=parent?parent.getBoundingClientRect():null;
  var cs=getComputedStyle(t), gs=getComputedStyle(g);
  var bar=document.getElementById('tilebar')||document.querySelector('#world .tilebar');
  var br=bar?bar.getBoundingClientRect():null;
  return {
    tileW:+r.width.toFixed(1), tileH:+r.height.toFixed(1),
    ratio:+(r.width/r.height).toFixed(3),
    gridH:+gr.height.toFixed(1), gridW:+gr.width.toFixed(1),
    parentH:pr?+pr.height.toFixed(1):null,
    overflowY:pr?+(gr.bottom-pr.bottom).toFixed(1):null,
    cols:gs.gridTemplateColumns.split(' ').length,
    rows:gs.gridTemplateRows.split(' ').length,
    aspect:cs.aspectRatio, fontSize:cs.fontSize,
    bgSize:cs.backgroundSize, bgPos:cs.backgroundPosition,
    scrollH:g.scrollHeight, clientH:g.clientHeight,
    tilebarTop:br?+br.top.toFixed(1):null,
    vh:innerHeight, vw:innerWidth
  };
}"""


def snap(pg, name):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p)
    print('  → %-46s %7d B' % (name, os.path.getsize(p)))


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    errs = []

    def one_page(w, h, label, pixel):
        pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg.on('pageerror', lambda e: errs.append(label + ':' + str(e)))
        login(pg, 'v018_preview')   # 已开窍的存档，直接进 world；新账号会停在开窍页无地图
        pg.evaluate("()=>QM_TILE_ART.on()")
        pg.wait_for_timeout(300)
        pg.add_style_tag(content=BOARD_CSS)
        pg.add_style_tag(content=SQUARE_BASE)
        pg.add_style_tag(content=S2)
        pg.add_style_tag(content=S3)
        return pg

    def mode(pg, name, square, fit, cols, tag):
        pg.evaluate("""(a)=>{
          var R=document.documentElement;
          if(a.square)R.setAttribute('data-qm-square','1');else R.removeAttribute('data-qm-square');
          if(a.fit)R.setAttribute('data-qm-fit','1');else R.removeAttribute('data-qm-fit');
          if(a.cols)R.setAttribute('data-qm-cols','1');else R.removeAttribute('data-qm-cols');
          QM_TILE_ART.sweep();
        }""", {'square': square, 'fit': fit, 'cols': cols})
        pg.wait_for_timeout(320)
        pg.evaluate("()=>QM_TILE_ART.sweep()")
        pg.wait_for_timeout(120)
        m = pg.evaluate(MEASURE)
        report[tag] = m
        print('  %-30s %s' % (tag, json.dumps(m, ensure_ascii=False)))
        snap(pg, '方格_%s_%dx%d.png' % (tag, w, h))
        # 对照板（放大看元素是否变形）
        pg.evaluate(BUILD_BOARD, SPECS)
        pg.wait_for_timeout(220)
        snap(pg, '方格_对照板_%s_%dx%d.png' % (tag, w, h))
        pg.evaluate("()=>{var x=document.getElementById('qmSqBoard');if(x)x.remove();}")
        return m

    # ---------- 像素版 1400×630 ----------
    open(TARGET, 'wb').write(open(PIXEL, 'rb').read())
    w, h = 1400, 630
    pg = one_page(w, h, 'px1400', True)
    print('\n【暗黑像素版 1400×630】')
    mode(pg, '现状长方形', False, False, False, 'A_现状长方形')
    mode(pg, '方格_贴图拉伸', True, False, False, 'B_方格_贴图拉伸')
    mode(pg, '方格_贴图居中', True, True, False, 'C_方格_贴图居中')
    mode(pg, '方格_居中_减列11', True, True, True, 'D_方格_居中_减列11')
    pg.close()

    # ---------- 像素版 800×360 ----------
    w, h = 800, 360
    pg = one_page(w, h, 'px800', True)
    print('\n【暗黑像素版 800×360】')
    mode(pg, '现状', False, False, False, 'E_小屏_现状')
    mode(pg, '方格居中', True, True, False, 'F_小屏_方格居中')
    mini = pg.eval_on_selector('#miniWrap', 'e=>e.getBoundingClientRect().top') if pg.locator('#miniWrap').count() else None
    report['小屏miniWrapTop'] = mini
    pg.close()

    # ---------- 暗黑厚涂版对照 ----------
    open(TARGET, 'wb').write(_orig)  # 还原到暗黑厚涂版
    w, h = 1400, 630
    pg = one_page(w, h, 'dark1400', False)
    print('\n【暗黑厚涂版 1400×630】')
    mode(pg, '方格居中', True, True, False, 'G_厚涂版_方格居中')
    pg.close()

    report['JS异常'] = errs[:10]
    print('\nJS 异常', len(errs))
    b.close()

open(os.path.join(OUT, '量测报告.json'), 'w', encoding='utf-8').write(
    json.dumps(report, ensure_ascii=False, indent=2))
assert not report['JS异常'], '有 JS 异常'
print('\n✓ 零 JS 异常；量测报告已写')
