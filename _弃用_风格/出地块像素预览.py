# -*- coding: utf-8 -*-
"""第 3 轮：手绘材质贴图风格预览（18 套变体）。
真实 client.html + 真实 Chromium + 真实服务端。"""
import os, json, base64, re, atexit, hashlib, gzip
from playwright.sync_api import sync_playwright

PORT = 8820
WB = '/data/workspace/ui_workbench'
OUT = os.path.join(WB, '预览/地块像素')
os.makedirs(OUT, exist_ok=True)
report = {}

# ---------------------------------------------------------------- 临时切换（严格还原）
# 8820 的 /client.html 每次请求读盘，替换即时生效、无需重启 Node。
# 用 atexit 保证哪怕断言抛异常，runtime/ 也一定回到用户满意的暗黑版。
TARGET = os.path.join(WB, 'runtime/server/client.html')
PIXEL = os.path.join(WB, 'styles/pixel/client.html')
_orig = open(TARGET, 'rb').read()
_orig_md5 = hashlib.md5(_orig).hexdigest()
open(TARGET, 'wb').write(open(PIXEL, 'rb').read())


def _restore():
    open(TARGET, 'wb').write(_orig)
    assert hashlib.md5(open(TARGET, 'rb').read()).hexdigest() == _orig_md5, '还原失败！'
    print('\n✓ runtime/server/client.html 已还原为暗黑版 md5', _orig_md5[:12])


atexit.register(_restore)

# ---------------------------------------------------------------- 像素纯度（离线自检）
def _purity():
    css = open(os.path.join(WB, 'styles/pixel/qm-tile-art.css'), encoding='utf-8').read()
    us = set(re.findall(r'url\("data:image/svg\+xml;base64,([^"]+)"\)', css))
    raw = ''.join(base64.b64decode(u).decode('utf-8') for u in us)
    hexes = set(re.findall(r'#[0-9a-fA-F]{6}', raw))

    def lum(h):
        r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
        return (r * 299 + g * 587 + b * 114) // 1000

    return {
        'svgs': len(us),
        'gradients': raw.count('linearGradient') + raw.count('radialGradient'),
        'filters': raw.count('feTurbulence'),
        'ellipses': raw.count('<ellipse') + raw.count('<circle'),
        'paths': raw.count('<path'),
        'crispEdges': raw.count('crispEdges'),
        'rects': raw.count('<rect'),
        'paletteSize': len(hexes),
        'maxLum': max(lum(h) for h in hexes),
        'brightest': sorted(hexes, key=lum, reverse=True)[:5],
        'cssBytes': len(css),
        'cssGzip': len(gzip.compress(css.encode())),
    }


report['像素纯度'] = _purity()
print('像素纯度:', json.dumps(report['像素纯度'], ensure_ascii=False))


def login(pg, aid='v018_preview'):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for sel, val in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', aid),
                     ('#code', 'TEST-ONLY'), ('#nick', '地块贴图'), ('#pass', 'test1234')]:
        pg.eval_on_selector(sel, "(e,v)=>e.value=v", val)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me && window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1400)


BOARD_CSS = """
#qmArtBoard{position:fixed;inset:0;z-index:2147483600;background:#0b0f12;
  overflow:auto;padding:14px 20px;font-family:inherit;box-sizing:border-box}
#qmArtBoard h3{color:#e8c56a;font-size:15px;margin:0 0 3px;font-weight:600}
#qmArtBoard .qm-sub{color:#a29c8c;font-size:11px;margin:0 0 12px;line-height:1.5}
#qmArtBoard .qm-art-board{display:grid;grid-template-columns:repeat(6,200px);gap:9px}
#qmArtBoard .qm-art-board .tile{width:200px;height:74px;aspect-ratio:auto!important;
  font-size:12px!important;border-radius:7px;display:flex;align-items:center;
  justify-content:center;letter-spacing:.4px;box-shadow:0 2px 10px rgba(0,0,0,.4);
  border-width:2px!important}
@media (max-width:900px){
  #qmArtBoard .qm-art-board{grid-template-columns:repeat(3,240px)}
  #qmArtBoard .qm-art-board .tile{width:240px;height:58px;font-size:11px!important}
}
"""

# 18 格：寨墙3 / 竹林3 / 深处3 / 草地浅3 / 草地中3 / 草地深3
SPECS = (
    [('寨墙', 'wall', '', v) for v in range(3)] +
    [('竹林', 'danger', '', v) for v in range(3)] +
    [('竹林深处', 'deep', '', v) for v in range(3)] +
    [('草地', 'grass', g, v) for g in ['light', 'normal', 'dark'] for v in range(3)]
)

BUILD_BOARD = """
(spec)=>{
  var old=document.getElementById('qmArtBoard'); if(old) old.remove();
  var wrap=document.createElement('div'); wrap.id='qmArtBoard';
  wrap.innerHTML='<h3>地块贴图 · 暗黑像素风 / 48×24 硬像素 / 有限 5 级色板 / 18 套变体</h3>'+
    '<div class="qm-sub">每格为整数坐标硬边像素块、dither 阶梯明暗、无渐变无圆角；'+
    '同类多套变体按坐标确定性混铺。放大 2 倍看细节，下方另附游戏内真实格尺寸。</div>';
  var g=document.createElement('div'); g.className='qm-art-board';
  var names={light:'草地·浅',normal:'草地·中',dark:'草地·深'};
  spec.forEach(function(x,i){
    var name=x[0],cls=x[1],mode=x[2],v=x[3];
    var d=document.createElement('div'); d.className='tile '+cls;
    d.setAttribute('data-qm-tile',name);
    if(mode) d.setAttribute('data-qm-grass',mode);
    d.setAttribute('data-qm-var',String(v));
    d.title='r'+Math.floor(i/6)+'c'+(i%6)+' '+name;
    d.textContent=(names[mode]||name)+' v'+v;
    g.appendChild(d);
  });
  wrap.appendChild(g); document.body.appendChild(wrap);
  return document.querySelectorAll('#qmArtBoard .tile').length;
}
"""

REAL_SIZE = """
(spec)=>{
  var real=document.getElementById('mapGrid'); if(real) real.style.display='none';
  var old=document.getElementById('qmRealBoard'); if(old) old.remove();
  var box=document.createElement('div'); box.id='qmRealBoard';
  box.style.cssText='position:fixed;inset:0;z-index:2147483600;background:#0b0f12;'+
    'padding:18px;font-family:inherit;overflow:auto';
  box.innerHTML='<h3 style="color:#e8c56a;font-size:15px;margin:0 0 3px">'+
    '地块贴图 · 游戏内真实格尺寸</h3>'+
    '<div style="color:#a29c8c;font-size:11px;margin:0 0 14px">'+
    '与地图格一致的扁比例（2.3:1）与字号，验证文字可读、剪影不糊。</div>';
  var g=document.createElement('div'); g.className='qm-art-board';
  g.style.cssText='display:grid;grid-template-columns:repeat(6,180px);gap:4px';
  var names={light:'浅',normal:'中',dark:'深'};
  spec.forEach(function(x,i){
    var name=x[0],cls=x[1],mode=x[2],v=x[3];
    var d=document.createElement('div'); d.className='tile '+cls;
    d.setAttribute('data-qm-tile',name);
    if(mode) d.setAttribute('data-qm-grass',mode);
    d.setAttribute('data-qm-var',String(v));
    d.title='r'+Math.floor(i/6)+'c'+(i%6)+' '+name;
    d.style.cssText='aspect-ratio:2.3/1!important;font-size:9px!important;'+
      'display:flex;align-items:center;justify-content:center;border-radius:3px;'+
      'border-width:1px!important';
    d.textContent=(names[mode]?(names[mode]+' '):'')+name+' v'+v;
    g.appendChild(d);
  });
  box.appendChild(g); document.body.appendChild(box);
  return document.querySelectorAll('#qmRealBoard .tile').length;
}
"""


def snap(pg, name, desc):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p)
    print('  → %-48s %7d B  %s' % (name, os.path.getsize(p), desc))
    return p


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    pg = b.new_page(viewport={'width': 1400, 'height': 630}, device_scale_factor=1)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    login(pg)
    print('phase=', pg.evaluate("()=>window.me&&window.me.phase"))

    d0 = pg.evaluate("""()=>({api:typeof QM_TILE_ART,ver:QM_TILE_ART.VERSION,
      on:QM_TILE_ART.isOn(),style:QM_TILE_ART.STYLE,attr:document.documentElement.getAttribute('data-qm-tile-art'),
      grass:QM_TILE_ART.getGrass(),variants:QM_TILE_ART.variants,cats:QM_TILE_ART.categories})""")
    report['默认关闭态'] = d0
    print('默认关闭态:', json.dumps(d0, ensure_ascii=False))

    pg.evaluate("()=>QM_TILE_ART.on()")
    pg.wait_for_timeout(500)
    au = pg.evaluate("()=>QM_TILE_ART.audit()")
    report['真实地图audit'] = au
    print('真实地图 已打属性', au['decorated'], '格；变体分布:',
          json.dumps(au['variants'], ensure_ascii=False)[:700])

    # ---- 放大对照板 ----
    pg.add_style_tag(content=BOARD_CSS)
    pg.evaluate(BUILD_BOARD, SPECS)
    pg.wait_for_timeout(350)
    snap(pg, '像素_放大对照板_1400x630.png', '暗黑像素风 18 套变体主图')

    comp = pg.evaluate("""()=>{
      var a=document.querySelectorAll('#qmArtBoard .tile'), out=[], uris=new Set();
      a.forEach(function(e){
        var c=getComputedStyle(e);
        var m=c.backgroundImage.match(/url\\("([^"]+)"\\)/);
        var u=m?m[1]:''; uris.add(u);
        out.push({name:e.dataset.qmTile,grass:e.dataset.qmGrass||'-',var:e.dataset.qmVar,
          bg:c.backgroundColor,img:u.slice(0,60),shadow:c.textShadow.slice(0,40),
          size:c.backgroundSize,rendering:c.imageRendering});
      });
      return {rows:out,uniqueUris:uris.size};
    }""")
    report['放大板computed'] = comp
    print('放大板: 18 格 / 不同贴图', comp['uniqueUris'], '张')
    print('  示例:', json.dumps(comp['rows'][0], ensure_ascii=False))

    # ---- 真实格尺寸 ----
    pg.evaluate(REAL_SIZE, SPECS)
    pg.wait_for_timeout(300)
    snap(pg, '像素_真实格尺寸_1400x630.png', '游戏内扁格下的可读性')

    # ---- 主题叠加 ----
    stack = pg.evaluate("""()=>{
      QM_THEME.use('zhujian');
      var e=document.querySelector('#qmRealBoard [data-qm-tile="竹林"]');
      var c=getComputedStyle(e);
      var r={theme:QM_THEME.get(),themeAttr:document.documentElement.getAttribute('data-qm-theme'),
        artAttr:document.documentElement.getAttribute('data-qm-tile-art'),
        img:c.backgroundImage.slice(0,60),bg:c.backgroundColor};
      QM_THEME.reset(); return r;
    }""")
    report['主题叠加'] = stack
    print('主题叠加:', json.dumps(stack, ensure_ascii=False))
    pg.evaluate("()=>{var x=document.getElementById('qmRealBoard');if(x)x.remove();}")

    # ---- 真实地图四档（新页面复用已开窍存档）----
    pg2 = b.new_page(viewport={'width': 1400, 'height': 630}, device_scale_factor=1)
    errs2 = []
    pg2.on('pageerror', lambda e: errs2.append(str(e)))
    login(pg2, 'v018_preview')
    pg2.evaluate("()=>QM_TILE_ART.on()")
    pg2.wait_for_timeout(450)
    for mode in ['light', 'normal', 'dark', 'mix']:
        pg2.evaluate("(m)=>{QM_TILE_ART.setGrass(m);QM_TILE_ART.sweep();}", mode)
        pg2.wait_for_timeout(420)
        pg2.evaluate("()=>QM_TILE_ART.sweep()")
        pg2.wait_for_timeout(120)
        d = pg2.evaluate("""()=>{
          var a=document.querySelectorAll('#mapGrid .tile[data-qm-tile="草地"]'), dist={};
          a.forEach(function(x){var k=(x.dataset.qmGrass||'-')+'/v'+x.dataset.qmVar;
            dist[k]=(dist[k]||0)+1;});
          var e=a[0]; var c=e?getComputedStyle(e):null;
          return {count:a.length,dist:dist,bg:c?c.backgroundColor:null,
            img:c?c.backgroundImage.slice(0,55):null};
        }""")
        report['真实地图_' + mode] = d
        print('  ', mode, json.dumps(d, ensure_ascii=False)[:420])
        snap(pg2, '像素_真实地图_%s_1400x630.png' % mode, '真实地图 · ' + mode)

    pg2.evaluate("()=>QM_TILE_ART.off()")
    pg2.wait_for_timeout(300)
    off = pg2.evaluate("""()=>({on:QM_TILE_ART.isOn(),
      attr:document.documentElement.getAttribute('data-qm-tile-art'),
      left:document.querySelectorAll('#mapGrid .tile[data-qm-tile]').length})""")
    report['关闭回基线'] = off
    print('关闭后:', json.dumps(off, ensure_ascii=False))
    snap(pg2, '像素_关闭回基线_1400x630.png', '关闭 = 基线')
    pg2.close()

    # ---- 小屏 ----
    sp = b.new_page(viewport={'width': 800, 'height': 360}, device_scale_factor=1)
    serr = []
    sp.on('pageerror', lambda e: serr.append(str(e)))
    login(sp, 'v018_preview')
    sp.evaluate("()=>QM_TILE_ART.on()")
    sp.add_style_tag(content=BOARD_CSS)
    sp.evaluate(BUILD_BOARD, SPECS)
    sp.wait_for_timeout(350)
    snap(sp, '像素_放大对照板_800x360.png', '小屏对照板')
    mini = sp.eval_on_selector('#miniWrap', 'e=>e.getBoundingClientRect().top') if sp.locator('#miniWrap').count() else None
    report['小屏miniWrapTop'] = mini
    report['JS异常'] = {'宽屏': errs[:5], '宽屏地图': errs2[:5], '小屏': serr[:5]}
    print('小屏 miniWrap.top=', mini, ' 异常', len(errs), len(errs2), len(serr))
    b.close()

# ---------------- 断言 ----------------
c = report['放大板computed']
assert d0['api'] == 'object' and d0['ver'] == 'qm-tile-art/0.5'
assert d0['on'] is False and d0['attr'] is None, '默认态不应生效'
assert d0['grass'] == 'mix', '默认应为混铺'
assert d0['style'] == 'dark-pixel', '本轮应为暗黑像素风'
assert report['真实地图audit']['decorated'] > 0
assert len(c['rows']) == 18, '对照板应有 18 格'
assert c['uniqueUris'] == 18, '18 套变体贴图必须互不相同'
assert all(r['img'].startswith('data:image/svg+xml;base64') for r in c['rows'])
assert all('rgba(0, 0, 0' in r['shadow'] for r in c['rows']), '文字描边阴影应生效'
assert all(r['rendering']=='pixelated' for r in c['rows']), 'image-rendering 应为 pixelated'
assert report['像素纯度']['gradients']==0 and report['像素纯度']['ellipses']==0, \
    'SVG 内不应有渐变 / 椭圆（会破坏硬像素边）'
assert report['像素纯度']['maxLum'] <= 110, '最亮色过亮，违反「不能太亮」'
grass_rows = [r for r in c['rows'] if r['name'] == '草地']
assert len(grass_rows) == 9 and len({(r['grass'], r['var']) for r in grass_rows}) == 9
assert report['主题叠加']['img'].startswith('url("data:image/svg+xml;base64'), \
    '换肤时贴图被 background 简写清掉了'
assert report['真实地图_mix']['count'] > 0 and len(report['真实地图_mix']['dist']) >= 3, \
    'mix 应至少铺出 3 种组合'
assert report['关闭回基线']['attr'] is None and report['关闭回基线']['left'] == 0
assert not any(report['JS异常'].values())
print('\n✓ 断言全过（18 套唯一贴图 / 9 组草地 / 默认零变化 / 主题叠加 / 关闭复原 / 零 JS 异常）')
open(os.path.join(OUT, '校验报告.json'), 'w', encoding='utf-8').write(
    json.dumps(report, ensure_ascii=False, indent=2))
