# -*- coding: utf-8 -*-
"""地块艺术层预览：寨墙木墙 / 草地三档 / 竹林 / 竹林深处
真实 client.html + 真实 Chromium。含放大对照板、真实尺寸模拟、真实地图、叠加验证。"""
import os, json
from playwright.sync_api import sync_playwright

PORT = 8820
OUT = '/data/workspace/ui_workbench/预览/地块艺术'
os.makedirs(OUT, exist_ok=True)
report = {}


def login(pg, aid='v018_preview'):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for sel, val in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', aid),
                     ('#code', 'TEST-ONLY'), ('#nick', '地块艺术'), ('#pass', 'test1234')]:
        pg.eval_on_selector(sel, "(e,v)=>e.value=v", val)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me && window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1400)


BOARD_CSS = """
#qmArtBoard{position:fixed;inset:0;z-index:2147483600;background:#0b0f12;
  overflow:auto;padding:16px 22px;font-family:inherit;box-sizing:border-box}
#qmArtBoard h3{color:#e8c56a;font-size:15px;margin:0 0 4px;font-weight:600}
#qmArtBoard .qm-sub{color:#86837c;font-size:11px;margin:0 0 14px}
#qmArtBoard .qm-art-board{display:grid;grid-template-columns:repeat(4,170px);gap:12px}
#qmArtBoard .qm-art-board .tile{width:170px;height:84px;aspect-ratio:auto!important;
  font-size:13px!important;border-radius:7px;display:flex;align-items:center;
  justify-content:center;letter-spacing:.5px;box-shadow:0 2px 10px rgba(0,0,0,.35)}
#qmArtBoard .qm-label{grid-column:1/-1;color:#b99a5b;font-size:12px;margin:8px 0 2px}
"""

BOARD_HTML = """
<div id="qmArtBoard">
  <h3>地块风格 · 本轮试做（放大 2 倍看剪影）</h3>
  <div class="qm-sub">按《地块风格类型.txt》分类：小寨 / 平原 / 树林。此板用真实 client.html 的样式表渲染，非示意图。</div>
  <div class="qm-art-board">
    <div class="qm-label">寨墙 → 木墙（小寨 · 带横板 / 竖缝 / 木纹 / 铆钉）</div>
    <div class="tile wall" data-qm-tile="寨墙" title="r0c0 寨墙">寨墙</div>
    <div class="tile wall" data-qm-tile="寨墙" title="r0c1 寨墙">寨墙</div>

    <div class="qm-label">草地 → 三档主绿色调 + 草剪影（平原）</div>
    <div class="tile grass" data-qm-tile="草地" data-qm-grass="light"  title="r1c0 草地">草地 · 浅色</div>
    <div class="tile grass" data-qm-tile="草地" data-qm-grass="normal" title="r1c1 草地">草地 · 正常</div>
    <div class="tile grass" data-qm-tile="草地" data-qm-grass="dark"   title="r1c2 草地">草地 · 深色</div>

    <div class="qm-label">竹林 → 翠绿 / 深翠绿 + 竹竿竹叶（树林）</div>
    <div class="tile danger" data-qm-tile="竹林"     title="r2c0 竹林">竹林</div>
    <div class="tile deep"   data-qm-tile="竹林深处" title="r2c1 竹林深处">竹林深处</div>
  </div>
</div>
"""

# 真实尺寸模拟：把带 id=mapGrid 的容器放进浮层，原地图临时隐藏
REAL_SIZE_JS = """
()=>{
  var real=document.getElementById('mapGrid');
  if(real) real.style.display='none';
  var old=document.getElementById('qmRealBoard'); if(old) old.remove();
  var box=document.createElement('div'); box.id='qmRealBoard';
  box.style.cssText='position:fixed;inset:0;z-index:2147483600;background:#0b0f12;'+
    'padding:22px;font-family:inherit;overflow:auto';
  box.innerHTML='<h3 style="color:#e8c56a;font-size:15px;margin:0 0 3px">'+
    '地块风格 · 真实格子尺寸（未放大）</h3>'+
    '<div style="color:#86837c;font-size:11px;margin:0 0 16px">'+
    '与游戏内地图格完全一致的 CSS 尺寸，看剪影在扁格里的可读性。</div>';
  var g=document.createElement('div'); g.id='mapGrid';
  g.style.cssText='display:grid;grid-template-columns:repeat(8,110px);gap:3px';
  var spec=[
    ['寨墙','wall',''],['寨墙','wall',''],['寨墙','wall',''],['寨墙','wall',''],
    ['竹林','danger',''],['竹林','danger',''],['竹林深处','deep',''],['竹林深处','deep',''],
    ['草地','grass','light'],['草地','grass','normal'],['草地','grass','dark'],
    ['草地','grass','light'],['竹林','danger',''],['竹林深处','deep',''],
    ['寨墙','wall',''],['草地','grass','normal']
  ];
  spec.forEach(function(x,i){
    var d=document.createElement('div');
    d.className='tile '+x[1];
    d.setAttribute('data-qm-tile',x[0]);
    if(x[2]) d.setAttribute('data-qm-grass',x[2]);
    d.title='r'+Math.floor(i/8)+'c'+(i%8)+' '+x[0];
    d.style.cssText='aspect-ratio:2.3/1!important;font-size:9px!important;'+
      'display:flex;align-items:center;justify-content:center;border-radius:3px';
    d.textContent=x[0]+(x[2]?'·'+({light:'浅',normal:'中',dark:'深'}[x[2]]):'');
    g.appendChild(d);
  });
  box.appendChild(g); document.body.appendChild(box);
  return document.querySelectorAll('#qmRealBoard .tile').length;
}
"""


def snap(pg, name, desc):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p)
    print('  → %-46s %7d B  %s' % (name, os.path.getsize(p), desc))
    return p


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])

    # ================= 1. 放大对照板 =================
    pg = b.new_page(viewport={'width': 1400, 'height': 630}, device_scale_factor=1)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    login(pg)
    print('phase=', pg.evaluate("()=>window.me&&window.me.phase"))

    # 关闭态诊断：默认应完全不生效
    d0 = pg.evaluate("""()=>({
      artApi:typeof window.QM_TILE_ART, on:QM_TILE_ART.isOn(),
      attr:document.documentElement.getAttribute('data-qm-tile-art'),
      grass:QM_TILE_ART.getGrass(), cats:QM_TILE_ART.categories,
      audit:QM_TILE_ART.audit()
    })""")
    report['默认关闭态'] = d0
    print('默认关闭态:', json.dumps({k: v for k, v in d0.items() if k != 'audit'}, ensure_ascii=False))

    pg.evaluate("()=>QM_TILE_ART.on()")
    pg.wait_for_timeout(500)
    d1 = pg.evaluate("""()=>({
      on:QM_TILE_ART.isOn(), attr:document.documentElement.getAttribute('data-qm-tile-art'),
      audit:QM_TILE_ART.audit()
    })""")
    report['开启后真实地图'] = d1
    print('开启后 audit:', json.dumps(d1['audit']['names'], ensure_ascii=False),
          ' 已打属性格数', d1['audit']['decorated'])

    # 放大对照板
    pg.evaluate("""(css)=>{var s=document.createElement('style');s.id='qmArtBoardCss';
      s.textContent=css;document.head.appendChild(s);}""", BOARD_CSS)
    pg.evaluate("""(html)=>{var d=document.createElement('div');
      d.innerHTML=html;document.body.appendChild(d.firstElementChild);}""", BOARD_HTML)
    pg.wait_for_timeout(300)
    snap(pg, '地块艺术_放大对照板_1400x630.png', '主图：木墙 / 草地三档 / 竹林 / 竹林深处')

    # 放大板上的 computed 校验
    comp = pg.evaluate("""()=>{
      function of(sel){var e=document.querySelector(sel);if(!e)return null;
        var c=getComputedStyle(e);return {bg:c.backgroundColor,img:c.backgroundImage.slice(0,42),
        size:c.backgroundSize,repeat:c.backgroundRepeat,color:c.color};}
      return {
        寨墙:of('#qmArtBoard [data-qm-tile="寨墙"]'),
        草地浅:of('#qmArtBoard [data-qm-grass="light"]'),
        草地中:of('#qmArtBoard [data-qm-grass="normal"]'),
        草地深:of('#qmArtBoard [data-qm-grass="dark"]'),
        竹林:of('#qmArtBoard [data-qm-tile="竹林"]'),
        竹林深处:of('#qmArtBoard [data-qm-tile="竹林深处"]')
      };
    }""")
    report['放大板computed'] = comp
    print('computed:', json.dumps(comp, ensure_ascii=False)[:900])

    # ================= 2. 真实尺寸模拟 =================
    pg.evaluate("()=>{var x=document.getElementById('qmArtBoard');if(x)x.remove();}")
    n = pg.evaluate(REAL_SIZE_JS)
    pg.wait_for_timeout(250)
    print('真实尺寸模拟格数', n)
    snap(pg, '地块艺术_真实尺寸_1400x630.png', '游戏内扁格尺寸下的可读性')
    report['真实尺寸格数'] = n

    # ================= 3. 主题 + 艺术叠加 =================
    stack = pg.evaluate("""()=>{
      QM_THEME.use('zhujian');
      var e=document.querySelector('#qmRealBoard [data-qm-tile="竹林"]');
      var c=getComputedStyle(e);
      var r={theme:QM_THEME.get(),themeAttr:document.documentElement.getAttribute('data-qm-theme'),
        artAttr:document.documentElement.getAttribute('data-qm-tile-art'),
        bambooBg:c.backgroundColor,bambooImg:c.backgroundImage.slice(0,42)};
      QM_THEME.reset(); return r;
    }""")
    report['主题与艺术叠加'] = stack
    print('叠加:', json.dumps(stack, ensure_ascii=False))
    pg.evaluate("()=>{var x=document.getElementById('qmRealBoard');if(x)x.remove();}")

    # ================= 4. 真实地图：草地三档（新页面，避免 reload 丢登录态）=================
    pg2 = b.new_page(viewport={'width': 1400, 'height': 630}, device_scale_factor=1)
    errs2 = []
    pg2.on('pageerror', lambda e: errs2.append(str(e)))
    login(pg2, 'v018_preview')  # 复用已开窍存档；新账号会停在开窍大典、地图不渲染
    pg2.evaluate("()=>QM_TILE_ART.on()")
    pg2.wait_for_timeout(450)
    dist = pg2.evaluate("""()=>{
      var a=document.querySelectorAll('#mapGrid .tile'), o={};
      a.forEach(function(e){var n=e.dataset.qmTile||'?';o[n]=(o[n]||0)+1;});
      return o;
    }""")
    report['真实视口格名分布'] = dist
    print('真实视口格名:', json.dumps(dist, ensure_ascii=False))

    for mode in ['light', 'normal', 'dark', 'mix']:
        pg2.evaluate("(m)=>{QM_TILE_ART.setGrass(m);QM_TILE_ART.sweep();}", mode)
        pg2.wait_for_timeout(420)
        # 游戏每帧重绘可能产生新节点，再 sweep 一次兜底
        pg2.evaluate("()=>QM_TILE_ART.sweep()")
        pg2.wait_for_timeout(120)
        d = pg2.evaluate("""()=>{
          var e=document.querySelector('#mapGrid .tile[data-qm-tile="草地"]');
          if(!e)return null; var c=getComputedStyle(e);
          var dist={}; document.querySelectorAll('#mapGrid .tile[data-qm-tile="草地"]')
            .forEach(function(x){var g=x.dataset.qmGrass||'(无)';dist[g]=(dist[g]||0)+1;});
          return {grass:e.dataset.qmGrass,bg:c.backgroundColor,img:c.backgroundImage.slice(0,30),
            dist:dist,themeAttr:document.documentElement.getAttribute('data-qm-theme'),
            artAttr:document.documentElement.getAttribute('data-qm-tile-art'),
            outer:e.outerHTML.slice(0,180)};
        }""")
        report['真实地图草地_' + mode] = d
        print('  草地', mode, '→', json.dumps(d, ensure_ascii=False))
        snap(pg2, '地块艺术_真实地图_草地%s_1400x630.png' % mode,
             '真实地图 · 草地 %s' % mode)

    # 关闭 → 回到基线
    pg2.evaluate("()=>QM_TILE_ART.off()")
    pg2.wait_for_timeout(300)
    off = pg2.evaluate("""()=>({
      on:QM_TILE_ART.isOn(),attr:document.documentElement.getAttribute('data-qm-tile-art'),
      leftAttrs:document.querySelectorAll('#mapGrid .tile[data-qm-tile]').length
    })""")
    report['关闭回基线'] = off
    print('关闭后:', json.dumps(off, ensure_ascii=False))
    snap(pg2, '地块艺术_关闭回基线_1400x630.png', '关闭艺术层 = 基线')
    pg2.close()

    # ================= 5. 小屏 =================
    sp = b.new_page(viewport={'width': 800, 'height': 360}, device_scale_factor=1)
    serr = []
    sp.on('pageerror', lambda e: serr.append(str(e)))
    login(sp, 'v018_preview')
    sp.evaluate("()=>QM_TILE_ART.on()")
    sp.evaluate("()=>QM_TILE_ART.setGrass('mix')")
    sp.wait_for_timeout(400)
    sp.evaluate("""(css)=>{var s=document.createElement('style');s.textContent=css;
      document.head.appendChild(s);}""", BOARD_CSS.replace('repeat(4,170px)', 'repeat(4,170px)'))
    sp.evaluate("""(html)=>{var d=document.createElement('div');
      d.innerHTML=html;document.body.appendChild(d.firstElementChild);}""", BOARD_HTML)
    sp.wait_for_timeout(250)
    snap(sp, '地块艺术_放大对照板_800x360.png', '小屏对照板')
    mini = sp.eval_on_selector('#miniWrap', 'e=>e.getBoundingClientRect().top') if sp.locator('#miniWrap').count() else None
    report['小屏小地图上边界'] = mini
    report['JS异常'] = {'宽屏': errs[:5], '小屏': serr[:5]}
    print('小屏 miniWrap.top=', mini, ' JS异常 宽/小', len(errs), len(serr))
    b.close()

# ================= 断言 =================
c = report['放大板computed']
assert report['默认关闭态']['artApi'] == 'object'
assert report['默认关闭态']['on'] is False and report['默认关闭态']['attr'] is None, '默认态不应生效'
assert report['开启后真实地图']['on'] is True and report['开启后真实地图']['audit']['decorated'] > 0, \
    'MutationObserver 未给真实格打属性'
assert c['寨墙']['img'].startswith('url(') and c['寨墙']['img'] != 'url(none)'
assert c['竹林']['img'].startswith('url(') and c['竹林深处']['img'].startswith('url(')
assert c['草地浅']['bg'] != c['草地中']['bg'] != c['草地深']['bg'], '草地三档底色应不同'
assert all(c[k]['img'].startswith('url(') for k in ['草地浅', '草地中', '草地深']), '草剪影应都在'
assert report['主题与艺术叠加']['bambooImg'].startswith('url('), '主题开启时艺术层被 background 简写清掉了'
assert report['关闭回基线']['attr'] is None and report['关闭回基线']['leftAttrs'] == 0
assert not report['JS异常']['宽屏'] and not report['JS异常']['小屏']
print('\n✓ 断言全过（默认零变化 / 剪影加载 / 三档区分 / 主题叠加 / 关闭复原 / 零 JS 异常）')
open(os.path.join(OUT, '校验报告.json'), 'w', encoding='utf-8').write(
    json.dumps(report, ensure_ascii=False, indent=2))
