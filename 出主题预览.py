# -*- coding: utf-8 -*-
"""主题框架预览：默认 / 竹简 / 赤霄 / 切换器，双视口实机截图 + 一致性断言"""
import os, json
from playwright.sync_api import sync_playwright
PORT = 8820
OUT = '/data/workspace/ui_workbench/预览/主题框架'
os.makedirs(OUT, exist_ok=True)
report = {}


def login(pg, aid):
    pg.goto('http://127.0.0.1:%d/client.html' % PORT, wait_until='load', timeout=30000)
    for sel, val in [('#url', 'ws://127.0.0.1:%d' % PORT), ('#aid', aid),
                     ('#code', 'TEST-ONLY'), ('#nick', '主题框架'), ('#pass', 'test1234')]:
        pg.eval_on_selector(sel, "(e,v)=>e.value=v", val)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me && window.me.accountId", timeout=30000)
    pg.wait_for_timeout(1400)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage'])
    pg = b.new_page(viewport={'width': 1400, 'height': 630}, device_scale_factor=1)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    login(pg, 'v018_preview')
    print('phase=', pg.evaluate("()=>window.me&&window.me.phase"))

    # 1. 默认态：必须完全等于基线，零注入
    d0 = pg.evaluate("""()=>({
      api: typeof window.QM_THEME,
      cur: window.QM_THEME && window.QM_THEME.get(),
      attr: document.documentElement.getAttribute('data-qm-theme'),
      injected: !!document.getElementById('qmThemeActive'),
      gold: getComputedStyle(document.documentElement).getPropertyValue('--gold').trim(),
      list: window.QM_THEME && window.QM_THEME.list().map(x=>x.id),
      audit: window.QM_THEME && window.QM_THEME.audit()
    })""")
    report['默认态'] = d0
    print('默认态:', json.dumps({k: v for k, v in d0.items() if k != 'audit'}, ensure_ascii=False))
    pg.screenshot(path=os.path.join(OUT, '主题_默认_青茅_1400x630.png'))

    # 2. 竹简（全量令牌 + 容器覆盖）
    pg.evaluate("()=>window.QM_THEME.use('zhujian')")
    pg.wait_for_timeout(350)
    dz = pg.evaluate("""()=>({
      cur:QM_THEME.get(), attr:document.documentElement.getAttribute('data-qm-theme'),
      injected:!!document.getElementById('qmThemeActive'),
      gold:getComputedStyle(document.documentElement).getPropertyValue('--gold').trim(),
      bodyBg:getComputedStyle(document.body).backgroundColor,
      bodyColor:getComputedStyle(document.body).color
    })""")
    report['竹简'] = dz
    print('竹简:', json.dumps(dz, ensure_ascii=False))
    pg.screenshot(path=os.path.join(OUT, '主题_竹简日读_1400x630.png'))

    # 3. 赤霄（只换令牌）
    pg.evaluate("()=>window.QM_THEME.use('chixiao')")
    pg.wait_for_timeout(350)
    dc = pg.evaluate("""()=>({
      cur:QM_THEME.get(), gold:getComputedStyle(document.documentElement).getPropertyValue('--gold').trim(),
      bodyBg:getComputedStyle(document.body).backgroundColor
    })""")
    report['赤霄'] = dc
    print('赤霄:', json.dumps(dc, ensure_ascii=False))
    pg.screenshot(path=os.path.join(OUT, '主题_赤霄夜炼_1400x630.png'))

    # 4. 切换器挂点
    pg.evaluate("()=>window.QM_THEME.mount(document.body,{label:'界面风格',right:'10px',top:'10px'})")
    pg.wait_for_timeout(250)
    nbtn = pg.eval_on_selector_all('#qmThemeSwitch button', 'es=>es.length')
    report['切换器按钮数'] = nbtn
    print('切换器按钮数', nbtn)
    pg.screenshot(path=os.path.join(OUT, '主题_切换器_1400x630.png'))

    # 5. reset 回基线
    pg.evaluate("()=>{QM_THEME.unmount();QM_THEME.reset();}")
    pg.wait_for_timeout(300)
    dr = pg.evaluate("""()=>({
      cur:QM_THEME.get(), attr:document.documentElement.getAttribute('data-qm-theme'),
      injected:!!document.getElementById('qmThemeActive'),
      gold:getComputedStyle(document.documentElement).getPropertyValue('--gold').trim(),
      stored:localStorage.getItem('qm_theme_current'),
      healthy:QM_THEME.audit().healthy
    })""")
    report['reset'] = dr
    print('reset:', json.dumps(dr, ensure_ascii=False))
    pg.screenshot(path=os.path.join(OUT, '主题_reset回基线_1400x630.png'))

    # 6. 主题下图鉴立绘保真
    pg.evaluate("()=>QM_THEME.use('zhujian')")
    pg.wait_for_timeout(200)
    pg.evaluate("()=>{if(window.openCodex)window.openCodex();else if(window.qm3jCodexOpen)window.qm3jCodexOpen();}")
    pg.wait_for_timeout(900)
    imgs = pg.evaluate("""()=>({
      loaded:Array.from(document.querySelectorAll('img')).filter(i=>i.naturalWidth>0).length,
      broken:Array.from(document.querySelectorAll('img')).filter(i=>i.complete&&i.naturalWidth===0).length,
      filters:Array.from(document.querySelectorAll('img')).slice(0,5).map(i=>getComputedStyle(i).filter)
    })""")
    report['主题下图鉴'] = imgs
    print('主题下图鉴:', json.dumps(imgs, ensure_ascii=False))
    pg.screenshot(path=os.path.join(OUT, '主题_竹简_图鉴_1400x630.png'))

    # 6b. 动态注册一套新风格（证明皮肤只是数据、框架不写死审美）
    reg = pg.evaluate("""()=>{
      var ok=QM_THEME.register({id:'demo_custom',name:'演示·扩展',
        tokens:{'--qm-accent':'#3aa0c0','--qm-surface-0':'#0b1a20'}});
      QM_THEME.use('demo_custom');
      var g=getComputedStyle(document.documentElement).getPropertyValue('--gold').trim();
      var n=QM_THEME.list().length;
      QM_THEME.unregister('demo_custom');
      return {ok:ok,gold:g,listAfter:n,back:QM_THEME.get(),listFinal:QM_THEME.list().length};
    }""")
    report['动态注册'] = reg
    print('动态注册:', json.dumps(reg, ensure_ascii=False))
    pal = pg.evaluate("""()=>{
      QM_THEME.use('zhujian');
      var p=QM_THEME.palette(), keys=Object.keys(p).length;
      var grass=p['--qm-tile-grass-bg'], got=null;
      document.addEventListener('qm:theme',function(e){
        got=e.detail.palette && e.detail.palette['--qm-accent'];
      },{once:true});
      QM_THEME.use('chixiao');
      var ev=got; QM_THEME.reset();
      return {keys:keys,grass:grass,eventAccent:ev,resetAccent:QM_THEME.palette()['--qm-accent']};
    }""")
    report['palette与事件'] = pal
    print('palette与事件:', json.dumps(pal, ensure_ascii=False))
    pg.evaluate("()=>QM_THEME.reset()")

    # 6c. 跨刷新持久化：选赤霄 → reload → 仍应是赤霄
    pg.evaluate("()=>QM_THEME.use('chixiao')")
    pg.wait_for_timeout(200)
    pg.reload(wait_until='load', timeout=30000)
    pg.wait_for_function("()=>window.QM_THEME", timeout=15000)
    pg.wait_for_timeout(600)
    persist = pg.evaluate("""()=>({cur:QM_THEME.get(),
      attr:document.documentElement.getAttribute('data-qm-theme'),
      stored:localStorage.getItem('qm_theme_current')})""")
    report['跨刷新持久化'] = persist
    print('跨刷新持久化:', json.dumps(persist, ensure_ascii=False))
    pg.evaluate("()=>QM_THEME.reset()")

    # 7. 小屏三态
    sp = b.new_page(viewport={'width': 800, 'height': 360}, device_scale_factor=1)
    serr = []
    sp.on('pageerror', lambda e: serr.append(str(e)))
    login(sp, 'v018_preview')
    sp.screenshot(path=os.path.join(OUT, '主题_默认_800x360.png'))
    sp.evaluate("()=>QM_THEME.use('zhujian')")
    sp.wait_for_timeout(300)
    sp.screenshot(path=os.path.join(OUT, '主题_竹简_800x360.png'))
    sp.evaluate("()=>QM_THEME.use('chixiao')")
    sp.wait_for_timeout(300)
    sp.screenshot(path=os.path.join(OUT, '主题_赤霄_800x360.png'))
    mini = sp.eval_on_selector('#miniWrap', 'e=>e.getBoundingClientRect().top') if sp.locator('#miniWrap').count() else None
    report['小屏小地图上边界'] = mini
    report['JS异常'] = {'宽屏': errs[:5], '小屏': serr[:5]}
    print('小屏 miniWrap.top=', mini, ' JS异常', len(errs), len(serr))
    b.close()

assert report['默认态']['api'] == 'object', 'API 未挂载'
assert report['默认态']['cur'] == 'qingmao'
assert report['默认态']['attr'] is None, '默认态不应设 data 属性'
assert report['默认态']['injected'] is False, '默认态不应注入 style'
assert report['竹简']['gold'] != report['默认态']['gold'], '桥接未生效'
assert report['赤霄']['gold'] != report['默认态']['gold']
assert report['reset']['attr'] is None and report['reset']['injected'] is False
assert report['reset']['gold'] == report['默认态']['gold'], 'reset 未回到基线色'
assert report['主题下图鉴']['broken'] == 0
assert report['切换器按钮数'] == 3
# 立绘保真：主题下 filter 必须仍是基线自带的微调，而不是被清空
assert all(f not in ('none', '') for f in report['主题下图鉴']['filters']), \
    '立绘原有 brightness/contrast 微调被主题层抹掉了'
assert report['动态注册']['ok'] is True and report['动态注册']['gold'] == '#3aa0c0'
assert report['palette与事件']['keys'] >= 60, 'palette 应含全套地形令牌'
assert report['palette与事件']['grass'] == '#d5dfc4'
assert report['palette与事件']['eventAccent'] == '#d98b4a', 'qm:theme 事件未带 palette'
assert report['palette与事件']['resetAccent'] == '#b99a5b'
assert report['动态注册']['listFinal'] == 3, 'unregister 后应回到 3 套'
assert report['跨刷新持久化']['cur'] == 'chixiao' and report['跨刷新持久化']['attr'] == 'chixiao'
assert not report['JS异常']['宽屏'] and not report['JS异常']['小屏']
print('\n✓ 断言全过（含立绘保真 / 动态注册 / 跨刷新持久化 / 零 JS 异常）')
open(os.path.join(OUT, '校验报告.json'), 'w', encoding='utf-8').write(
    json.dumps(report, ensure_ascii=False, indent=2))
