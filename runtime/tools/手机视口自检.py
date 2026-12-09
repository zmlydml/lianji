# -*- coding: utf-8 -*-
"""按 20:9 手机横屏真实渲染，逐界面截图 + 交互点击 + 抓控制台报错。
用法：python3 preview.py [out_dir]
"""
import os, sys, subprocess, time, json, signal
from playwright.sync_api import sync_playwright

WS = '/data/workspace'
ROOT = os.path.join(WS, 'repo', '青茅山')
ASSETS = os.path.join(ROOT, 'android/app/src/main/assets')
DB = os.path.join(ROOT, 'server/data/preview.db')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(WS, 'shots')
os.makedirs(OUT, exist_ok=True)

# 20:9 横屏：常见 2400×1080 物理屏 / density 3 → CSS 视口 800×360
VW, VH, DPR = 800, 360, 2

env = dict(os.environ, PORT='8787', DB=DB, STORE_FORCE_MEMORY='1')
subprocess.run(['node', os.path.join(WS, 'preview_preset.js')],
               env=dict(env, DB=DB), check=True, capture_output=False)

procs = [
    subprocess.Popen(['node', 'server/index.js'], cwd=ROOT, env=env,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
    subprocess.Popen([sys.executable, '-m', 'http.server', '8796', '--directory', ASSETS],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
]
time.sleep(1.8)

errors = []
report = {}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/local/bin/chromium',
                                    args=['--no-sandbox', '--disable-dev-shm-usage'])
        ctx = browser.new_context(viewport={'width': VW, 'height': VH},
                                  device_scale_factor=DPR,
                                  is_mobile=True, has_touch=True,
                                  user_agent='Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
                                             '(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36 QingMao/3d')
        page = ctx.new_page()
        page.on('console', lambda m: errors.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
        page.goto('http://127.0.0.1:8796/client.html', wait_until='load', timeout=30000)
        page.wait_for_timeout(700)

        # 安卓副本默认地址是占位符，改成真实服务端
        page.eval_on_selector('#url', "e => e.value = 'ws://127.0.0.1:8787'")
        page.fill('#aid', 'preview')
        page.fill('#pass', 'preview1234')   # 3m：老档首次带密码登录自动补密
        page.fill('#code', 'QINGMAO-2026')
        page.fill('#nick', '元宝测试')
        page.click('#connect')
        try:
            page.wait_for_function("window.me && window.me.phase === 'world'", timeout=12000)
        except Exception as e:
            report['login'] = 'FAIL: ' + str(e)[:150]
        page.wait_for_timeout(900)
        page.evaluate("() => { if(window.qm3gBootHide) window.qm3gBootHide(); }")

        def shot(name, note=''):
            path = os.path.join(OUT, name + '.png')
            page.screenshot(path=path, full_page=False)
            print('[shot]', name, note)

        def close_all():
            page.evaluate("""() => {
              const m=document.getElementById('modal');
              if(m){m.classList.remove('on','qm-codex','qm-jade');}
              const s=document.getElementById('stOverlay');if(s)s.style.display='none';
              const j=document.getElementById('jdpMask');if(j)j.style.display='none';
              const k=document.getElementById('kmQiao');if(k)k.classList.remove('on');
              ['cxDetail','btUnit'].forEach(function(id){const e=document.getElementById(id);if(e)e.hidden=true;});
            }""")

        # 关键元素实测尺寸（CSS px），用来判断"太大/看不见"
        def metrics():
            return page.evaluate("""() => {
              const ids=['miniWrap','miniMap','chatCard','playerCard','mapGrid','fightCard','btStage','qm3aLeft','qm3bRight','stOverlay','toast','modal','mBody','panelHead','panelNick','panelIdLine','pmUnread'];
              const o={vw:innerWidth,vh:innerHeight,dpr:devicePixelRatio};
              const sb=document.querySelector('#world>.card:first-child');
              if(sb){const r=sb.getBoundingClientRect();o.statusBar={x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),right:Math.round(r.right)};}
              const ph=document.getElementById('panelHead');
              if(ph)o.panelHeadText=ph.textContent.trim().slice(0,50);
              const pf=document.querySelector('#panel .pf-row');
              if(pf)o.pfRowText=pf.textContent.trim().slice(0,60);
              const wm=document.getElementById('worldStat');
              if(wm){const s=getComputedStyle(wm);o.worldStat={fs:s.fontSize,ws:s.whiteSpace,ov:s.overflow};}
              for(const id of ids){const e=document.getElementById(id);if(!e){o[id]=null;continue;}
                const r=e.getBoundingClientRect(),s=getComputedStyle(e);
                o[id]={x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),
                       disp:s.display,vis:s.visibility,z:s.zIndex,fs:s.fontSize};}
              /* ---- 3g 指标 ---- */
              const vpMeta=document.querySelector('meta[name=viewport]');
              o.viewportFit=vpMeta?/viewport-fit=cover/.test(vpMeta.content):null;
              const boot=document.getElementById('qmBoot');
              if(boot)o.bootHidden=boot.classList.contains('hide');
              const st=document.getElementById('status'),ws=document.getElementById('worldStat');
              o.statusHidden=st?getComputedStyle(st).display==='none':null;
              o.worldStatHidden=ws?getComputedStyle(ws).display==='none':null;
              const h1=document.querySelector('h1');
              if(h1)o.h1After=getComputedStyle(h1,'::after').content;
              const q=document.querySelector('.qiao');
              if(q){const r=q.getBoundingClientRect(),c=getComputedStyle(q);
                o.qiao={w:Math.round(r.width),h:Math.round(r.height),disp:c.display,y:Math.round(r.y)};}
              const tb=document.getElementById('tilebar');
              if(tb){const r=tb.getBoundingClientRect();o.tilebar={right:Math.round(r.right),h:Math.round(r.height)};}
              const mw=document.getElementById('miniWrap'),cc=document.getElementById('chatCard');
              if(mw&&cc){const a=mw.getBoundingClientRect(),b=cc.getBoundingClientRect(),cs=getComputedStyle(cc),ms=getComputedStyle(mw);
                o.pair={miniLeft:Math.round(a.left),chatLeft:Math.round(b.left),
                        miniBottom:Math.round(a.bottom),chatTop:Math.round(b.top),
                        miniW:Math.round(a.width),chatW:Math.round(b.width),
                        miniH:Math.round(a.height),
                        miniBorder:ms.borderTopColor,chatBorder:cs.borderTopColor};}
              const mg=document.getElementById('mapGrid');
              if(mg){o.tiles=mg.querySelectorAll('.tile').length;
                o.mapCols=getComputedStyle(mg).gridTemplateColumns.split(' ').length;}
              const cv=document.getElementById('miniMap');
              if(cv){const r=cv.getBoundingClientRect();
                o.miniCanvasDisp={w:Math.round(r.width),h:Math.round(r.height),attrW:cv.width,attrH:cv.height};}
              o.media_landscape=matchMedia('(orientation:landscape)').matches;
              o.media_max620=matchMedia('(max-height:620px)').matches;
              o.orient=screen.orientation?screen.orientation.type:'?';
              return o;}""")

        report['main_metrics'] = metrics()
        shot('01_main', '主界面')

        # ---- 背包：点蛊看详情 / 炼化 ----
        page.click('#btnBag')
        page.wait_for_timeout(400)
        shot('02_bag', '背包')
        bag_info = page.evaluate("""() => ({
          rows: document.querySelectorAll('#mBody .irow').length,
          gu: [...document.querySelectorAll('#mBody [data-gu]')].map(e=>({t:e.textContent.trim(),tag:e.tagName})),
          modalOn: document.getElementById('modal').classList.contains('on')
        })""")
        report['bag'] = bag_info
        report['globals'] = page.evaluate("""() => ({
          modal: typeof window.modal, showGuIntro: typeof window.showGuIntro,
          closeModal: typeof window.closeModal, openFriends: typeof window.openFriends,
          E: typeof window.E, me: typeof window.me
        })""")
        errors_before = len(errors)
        if bag_info['gu']:
            # 第 1 只（已炼化/本命）看详情
            page.eval_on_selector('#mBody [data-gu]', 'e => e.click()')
            page.wait_for_timeout(400)
            shot('03_gu_detail', '点蛊详情')
            report['gu_detail'] = page.evaluate("""() => ({
              title: document.getElementById('mTitle') ? document.getElementById('mTitle').textContent : null,
              hasRefineBtn: !!document.getElementById('guRefineGo'),
              bodyHead: document.getElementById('mBody') ? document.getElementById('mBody').textContent.slice(0,90) : null
            })""")
            # 第 2 只（未炼化）验证「炼 化」按钮真的出现
            page.evaluate("document.getElementById('modal').classList.remove('on')")
            page.eval_on_selector('#btnBag', 'e => e.click()')
            page.wait_for_timeout(300)
            gus = page.query_selector_all('#mBody [data-gu]')
            if len(gus) > 1:
                gus[1].evaluate('e => e.click()')
                page.wait_for_timeout(400)
                shot('03b_gu_refine', '未炼化蛊·炼化按钮')
                report['gu_refine'] = page.evaluate("""() => ({
                  title: document.getElementById('mTitle') ? document.getElementById('mTitle').textContent : null,
                  hasRefineBtn: !!document.getElementById('guRefineGo'),
                  text: document.getElementById('mBody') ? document.getElementById('mBody').textContent.slice(0,110) : null
                })""")
        report['bag_click_errors'] = errors[errors_before:]
        page.evaluate("document.getElementById('modal').classList.remove('on')")
        page.wait_for_timeout(250)

        # ---- 好友 / 私聊 ----
        # 模拟收到一条他人私聊（当前实现只 toast）
        errors_before = len(errors)
        page.evaluate("""() => {
          if(window.qm3bFriendReq) window.qm3bFriendReq({from:'xyz',from_nick:'路人',text:'加个好友'});
        }""")
        page.eval_on_selector('#btnFriends2w', 'e => e.click()')
        page.wait_for_timeout(450)
        shot('04_friends', '好友私聊面板')
        report['friend_metrics'] = page.evaluate("""() => {
          const e=document.getElementById('fr3Box'); if(!e)return null;
          const r=e.getBoundingClientRect();return {w:Math.round(r.width),h:Math.round(r.height)};}""")
        report['friend_click_errors'] = errors[errors_before:]
        page.evaluate("document.getElementById('modal').classList.remove('on')")
        page.wait_for_timeout(250)

        # ---- 收到他人私聊，验证是否进「私聊」页而不再只是 toast ----
        close_all()
        page.evaluate("""() => {
          if(window.qm3eChat) window.qm3eChat({from:'lin',from_nick:'lin',text:'你好',days:1});
        }""")
        page.wait_for_timeout(350)
        page.eval_on_selector('#chatTabs button[data-ct="pm"]', 'e => e.click()')
        page.wait_for_timeout(350)
        shot('04b_pm_tab', '聊天面板·私聊页')
        report['pm_tab'] = page.evaluate("""() => ({
          pmVisible: (()=>{const e=document.getElementById('chatPm');return e?getComputedStyle(e).display:'none';})(),
          listText: (()=>{const e=document.getElementById('pmList');return e?e.textContent.slice(0,90):null;})(),
          selOptions: document.getElementById('pmSel')?document.getElementById('pmSel').options.length:null,
          friends: window.me&&window.me.friends?window.me.friends.length:null
        })""")
        page.eval_on_selector('#chatTabs button[data-ct="world"]', 'e => e.click()')

        # ---- 摆摊 ----
        close_all()
        page.eval_on_selector('#u2Stall', 'e => e.click()')
        page.wait_for_timeout(700)
        shot('05_stall', '摆摊面板')
        # 真实浏览器内发 stall_add，验证上架后商品列表真的变多
        _before = page.evaluate("document.querySelectorAll('#stBuyList .st-buycard,#stBuyList .st-item').length")
        page.evaluate("window.send({type:'stall_add',name:'兽骨',kind:'物品',qty:1,price:7})")
        page.wait_for_timeout(700)
        _after = page.evaluate("document.querySelectorAll('#stBuyList .st-buycard,#stBuyList .st-item').length")
        report['stall_add'] = {'before':_before,'after':_after,'ok':_after>_before}
        print('[check] 上架 before/after =',_before,_after,'->',_after>_before)

        report['stall_metrics'] = page.evaluate("""() => {
          const o={};
          for(const s of ['.st-overlay','.st-exchange','.st-head','.st-brand','.st-tab','.st-filters','.st-body','.st-grid','.st-card','.st-foot']){
            const e=document.querySelector(s);if(!e){o[s]=null;continue;}
            const r=e.getBoundingClientRect(),c=getComputedStyle(e);
            o[s]={w:Math.round(r.width),h:Math.round(r.height),y:Math.round(r.y),fs:c.fontSize,disp:c.display};}
          o.cards=document.querySelectorAll('.st-overlay .st-card').length;
          o.listHeight=(()=>{const e=document.querySelector('.st-body');return e?Math.round(e.getBoundingClientRect().height):null;})();
          return o;}""")
        # 切到"出售"看自家货架
        try:
            page.eval_on_selector('[data-st-tab="sell"]', 'e => e.click()')
            page.wait_for_timeout(350)
            shot('06_stall_sell', '出售页')
        except Exception as e:
            report['stall_tab'] = str(e)[:120]
        page.evaluate("""() => {const x=document.querySelector('.st-close,.st-x,[data-st-close]');if(x)x.click();
          const ov=document.getElementById('stOverlay');if(ov)ov.style.display='none';}""")
        page.wait_for_timeout(250)

        # ---- 战斗布局：持续强制显示（render() 每次快照会把它设回 none）----
        close_all()
        page.evaluate("""() => {
          window.__keepFight=setInterval(()=>{
            const f=document.getElementById('fightCard');
            if(f){f.style.display='grid';f.classList.add('on');}
            const s=document.getElementById('btStage');if(s)s.classList.remove('bt-hide');
            const a=document.getElementById('actPanel');
            if(a){a.style.display='block';if(!a.innerHTML.trim())
              a.innerHTML='<div class="kv">轮到你行动 · 选择蛊虫</div>'+
                '<button class="mini">月光蛊</button><button class="mini">蛮力蛊</button>'+
                '<button class="mini">普攻</button><button class="mini on">确认行动</button>';}
            const lg=document.getElementById('btLog');
            if(lg&&!lg.children.length)lg.innerHTML=[
              '战斗开始','敌方逼近','你蓄势待发','月光蛊命中 · 造成 128 伤害',
              '你回复 20% 气血','速度判定：你先手'
            ].map(x=>'<li>'+x+'</li>').join('');
          },60);
        }""")
        page.wait_for_timeout(700)
        shot('07_fight', '战斗界面')
        report['fight_metrics'] = page.evaluate("""() => {
          const o={};
          for(const id of ['fightCard','btStage','qm3aLeft','qm3bRight','qm3bLog','qm3aTabs','actPanel','btLog']){
            const e=document.getElementById(id);if(!e){o[id]=null;continue;}
            const r=e.getBoundingClientRect(),s=getComputedStyle(e);
            o[id]={x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),disp:s.display,order:s.order};}
          o.logAboveInteract = (o['qm3bLog'] && o['qm3aLeft']) ? o['qm3bLog'].y < o['qm3aLeft'].y : null;
          o.stageLeftOfRight = (o['btStage'] && o['qm3bRight']) ? o['btStage'].x < o['qm3bRight'].x : null;
          o.restBtnHidden = (()=>{const e=document.getElementById('restBtn');return e?getComputedStyle(e).display==='none':null;})();
          o.actHasRestText = (()=>{const e=document.getElementById('actPanel');return e?/调息/.test(e.textContent):null;})();
          return o;}""")
        page.evaluate("""() => {clearInterval(window.__keepFight);
          const f=document.getElementById('fightCard');if(f){f.style.display='none';f.classList.remove('on');}}""")

        # ---- 大地图 ----
        page.evaluate("""() => {const b=document.getElementById('bigMap');if(b)b.style.display='block';}""")
        page.wait_for_timeout(400)
        shot('08_bigmap', '放大地图')
        page.evaluate("""() => {const b=document.getElementById('bigMap');if(b)b.style.display='none';}""")

        # ---- 3g：折叠小地图，聊天面板必须仍在 ----
        page.eval_on_selector('#miniFold','e=>e.click()')
        page.wait_for_timeout(700)
        shot('09_mini_folded','收起小地图')
        report['fold']=page.evaluate("""() => {
          const m=document.getElementById('miniWrap'),c=document.getElementById('chatCard');
          return {miniCollapsed:m.classList.contains('collapsed'),
                  miniH:Math.round(m.getBoundingClientRect().height),
                  chatVisible:getComputedStyle(c).display!=='none',
                  chatTop:Math.round(c.getBoundingClientRect().top),
                  chatH:Math.round(c.getBoundingClientRect().height)};}""")

        # ================= 3h 新增验收 =================
        try:
            page.eval_on_selector('#miniFold','e=>e.click()')   # 展开小地图
        except Exception: pass
        page.wait_for_timeout(250)
        close_all()
        page.evaluate("()=>{var q=document.getElementById('kmQiao');if(q)q.classList.remove('on');}")

        # 1) 背包格子化
        page.eval_on_selector('#btnBag','e=>e.click()')
        page.wait_for_timeout(300)
        shot('10_bag_grid','背包格子化 · 一横排 5 个')
        report['bag_grid']=page.evaluate("""()=>{var g=document.querySelector('.bag-grid');
          return {grid:!!g,cells:g?g.querySelectorAll('.bag-cell').length:0,
                  cols:g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0,
                  guCells:g?g.querySelectorAll('.bag-cell.gu').length:0};}""")
        close_all()

        # 2) 同格陌生人私聊选项
        page.evaluate("""()=>{window.tile=window.tile||{};
          window.tile.players=[{accountId:'str3h',nick:'同格路人',isFriend:false}];
          var b=document.querySelector('#chatTabs button[data-ct="pm"]');if(b)b.click();}""")
        page.wait_for_timeout(300)
        report['stranger_pm']=page.evaluate("""()=>{var s=document.getElementById('pmSel');
          return {opts:s?Array.from(s.options).map(o=>o.textContent):[],
                  hasStranger:s?/\[同格\]/.test(s.innerHTML):false};}""")
        shot('11_pm_stranger','私聊 · 同格陌生人可选')
        page.evaluate("""()=>{var b=document.querySelector('#chatTabs button[data-ct="world"]');if(b)b.click();}""")

        # 3) 登录记忆
        report['login_memory']=page.evaluate("""()=>({saved:!!localStorage.getItem('qm_login_3h'),
          hasForget:!!document.getElementById('qmForget'),aid:(document.getElementById('aid')||{}).value})""")

        # 4) 大地图自动缩放
        page.evaluate("()=>{if(window.openBigMap)window.openBigMap();}")
        page.wait_for_timeout(600)
        report['bigmap_fit']=page.evaluate("""()=>{var c=document.getElementById('bmCanvas');
          return {zoom:(typeof MM!=='undefined')?MM.zoom:null,
                  w:c?c.clientWidth:0,h:c?c.clientHeight:0,
                  on:!!document.getElementById('bigMap').classList.contains('on'),
                  pinch:!!(c&&c.dataset.qm3hPinch)};}""")
        shot('12_bigmap_autofit','大地图 · 自动缩放 + 双指 pinch')
        page.evaluate("()=>{if(window.closeBigMap)window.closeBigMap();}")
        close_all()

        # ===== 3i：背包蛊详情只留右上角 / 关闭回背包 =====
        close_all()
        page.eval_on_selector('#btnBag','e=>e.click()')
        page.wait_for_timeout(250)
        page.eval_on_selector('.bag-cell.gu','e=>e.click()')
        page.wait_for_timeout(250)
        shot('21_bag_gu_intro','背包 · 蛊详情（只留右上角关闭）')
        report['bag_gu_intro']=page.evaluate("""()=>({title:(document.getElementById('mTitle')||{}).textContent||'',
          topClose:!!document.getElementById('mClose'),
          bottomClose:!!document.getElementById('guIntroClose'),
          modalOn:document.getElementById('modal').classList.contains('on')})""")
        page.eval_on_selector('#mClose','e=>e.click()')
        page.wait_for_timeout(300)
        report['bag_gu_return']=page.evaluate("""()=>({bagVisible:!!document.querySelector('.bag-grid'),
          cells:document.querySelectorAll('.bag-cell').length,
          title:(document.getElementById('mTitle')||{}).textContent||''})""")
        shot('22_bag_return','背包 · 关闭蛊详情后回到背包')
        close_all()

        # ===== 3i：空窍面板徽章（圆里还有蛊时） =====
        page.eval_on_selector('#qiaoBtn','e=>e.click()')
        page.wait_for_timeout(300)
        report['km_qiao_badge']=page.evaluate("""()=>({badges:document.querySelectorAll('#mBody .km-slot-badge').length,
          slots:document.querySelectorAll('#mBody .slot.filled').length})""")
        shot('18b_qiao_badge','空窍面板 · 杀招蛊徽章')
        close_all()

        # ===== 3i：杀招 UI 全流程 =====
        page.evaluate("()=>{var q=document.getElementById('kmQiao');if(q)q.classList.remove('on');}")
        page.evaluate("()=>{if(window.u2KillOpen)window.u2KillOpen();}")
        page.wait_for_timeout(450)
        shot('13_killmove_owned','杀招 · 已有杀招（2 条共享月光蛊）')
        report['km_owned']=page.evaluate("""()=>({cards:document.querySelectorAll('[data-kicard]').length,
          share:(window.me.killmoves||[]).every(k=>k.gu.indexOf('月光蛊')>=0)})""")

        page.eval_on_selector('[data-kicard]','e=>e.click()')
        page.wait_for_timeout(300)
        shot('14_killmove_intro','杀招 · 介绍面板（几转/消耗/数值/冷却/效果/组成）')
        report['km_intro']=page.evaluate("""()=>({del:!!document.getElementById('kiDel'),
          close:!!document.getElementById('kiIntroClose'),
          hasZhuan:/转/.test((document.getElementById('mBody')||{}).textContent||''),
          hasZy:/真元/.test((document.getElementById('mBody')||{}).textContent||''),
          hasGu:/组成蛊/.test((document.getElementById('mBody')||{}).textContent||''),
          hasTrait:/词条/.test((document.getElementById('mBody')||{}).textContent||'')})""")
        page.eval_on_selector('#kiIntroClose','e=>e.click()')
        page.wait_for_timeout(300)
        report['km_intro_back']=page.evaluate("""()=>({ownedOn:!!document.querySelector('[data-kitab="owned"].on'),
          cards:document.querySelectorAll('[data-kicard]').length})""")

        page.eval_on_selector('[data-kitab="deduce"]','e=>e.click()')
        page.wait_for_timeout(350)
        shot('15_killmove_deduce','杀招 · 推演圆环 + 核心+≥2辅助出现推演按钮')
        report['km_deduce_visible']=page.evaluate("""()=>{var b=document.getElementById('kiStartDeduce'),m=document.getElementById('modal');
          if(!b||!m)return {ok:false};var r=b.getBoundingClientRect(),mr=m.getBoundingClientRect();
          return {ok:r.top>=0&&r.bottom<=innerHeight&&r.bottom<=mr.bottom+2,
                  w:Math.round(r.width),h:Math.round(r.height),bottom:Math.round(r.bottom)};}""")
        report['km_ring']=page.evaluate("""()=>({core:!!document.querySelector('#kmRing .km-core'),
          aux:document.querySelectorAll('#kmRing .km-aux').length,
          locked:document.querySelectorAll('#kmRing .km-aux.locked').length,
          unlocked:document.querySelectorAll('#kmRing .km-aux:not(.locked)').length,
          deduceBtn:!!document.getElementById('kiStartDeduce'),
          zhuan:window.me.zhuan})""")

        # 先卸空圆，再走一遍「点圆 → 空窍多选 → 顺位放入」完整流程
        page.evaluate("""()=>{for(var i=0;i<3;i++){
          var b=document.querySelector('#kmRing [data-ki-unload]');if(b)b.click();}}""")
        page.wait_for_timeout(750)
        page.eval_on_selector('#kmRing .km-core','e=>e.click()')
        page.wait_for_timeout(300)
        shot('16_killmove_qiao','杀招 · 空窍浮层（置顶）')
        report['km_qiao']=page.evaluate("""()=>{var q=document.getElementById('kmQiao');
          return {on:q?q.classList.contains('on'):false,z:q?getComputedStyle(q).zIndex:null,
                  cells:q?q.querySelectorAll('[data-kig]').length:0,
                  confirm:!!document.getElementById('kiConfirm')};}""")
        page.evaluate("""()=>{for(var i=0;i<3;i++){
          var cs=document.querySelectorAll('#kmQiao [data-kig]:not(.sel)');if(cs.length)cs[0].click();}}""")
        page.wait_for_timeout(250)
        shot('17_killmove_selected','杀招 · 多选顺位标记 ①②③')
        report['km_selected']=page.evaluate("""()=>({marks:document.querySelectorAll('#kmQiao .km-mark').length,
          hint:(document.getElementById('kiSeqHint')||{}).textContent||''})""")
        page.eval_on_selector('#kiConfirm','e=>e.click()')
        page.wait_for_timeout(700)
        shot('18_killmove_filled','杀招 · 确认后自动放入圆')
        report['km_state']=page.evaluate("""()=>({killmove:window.me.killmove,
          slots:(window.qm3hKmSlots?window.qm3hKmSlots():[]),
          filled:document.querySelectorAll('#kmRing .km-core.filled,#kmRing .km-aux.filled').length,
          qiaoHidden:!document.getElementById('kmQiao').classList.contains('on')})""")
        try:
            page.eval_on_selector('#kmRing .km-core.filled','e=>e.click()')
        except Exception: pass
        page.wait_for_timeout(300)
        report['km_unload']=page.evaluate("""()=>({overlayBtn:!!document.getElementById('kiUnloadHere'),
          circleBtn:!!document.querySelector('#kmRing .km-core .km-unload'),
          z:(function(){var q=document.getElementById('kmQiao');return q?getComputedStyle(q).zIndex:null;})()})""")
        page.evaluate("()=>{var q=document.getElementById('kmQiao');if(q)q.classList.remove('on');}")

        # 推演杀招（1 游戏天）
        page.eval_on_selector('#kiStartDeduce','e=>e.click()')
        page.wait_for_timeout(700)
        shot('19_killmove_progress','杀招 · 推演中（需 1 游戏天）')
        report['km_deduce']=page.evaluate("""()=>({deduce:!!window.me.killmoveDeduce,
          bar:!!document.querySelector('.ki-bar'),floating:!!document.getElementById('kiDeduceBar')})""")
        # 等 1 游戏天（REAL_SEC_PER_DAY ≈ 9.86 秒）
        page.wait_for_timeout(11200)
        shot('20_killmove_naming','杀招 · 推演完成 · 自动弹出命名')
        report['km_naming']=page.evaluate("""()=>({input:!!document.getElementById('kiNameInput'),
          title:(document.getElementById('mTitle')||{}).textContent||'',
          pending:!!window.me.killmovePending})""")
        page.fill('#kiNameInput','月影三叠·测试')
        page.eval_on_selector('#kiNameOk','e=>e.click()')
        page.wait_for_timeout(800)
        shot('21_killmove_named','杀招 · 命名后出现在已有杀招')
        report['km_named']=page.evaluate("""()=>({count:(window.me.killmoves||[]).length,
          has:!!(window.me.killmoves||[]).filter(k=>k.name==='月影三叠·测试').length,
          cards:document.querySelectorAll('[data-kicard]').length,
          pending:!!window.me.killmovePending})""")
        page.eval_on_selector('[data-kitab="deduce"]','e=>e.click()')
        page.wait_for_timeout(350)
        shot('22_killmove_cleared','杀招 · 推演后圆全部自动清空')
        report['km_cleared']=page.evaluate("""()=>({core:(window.qm3hKmSlots?window.qm3hKmSlots():[null])[0],
          filled:document.querySelectorAll('#kmRing .km-core.filled,#kmRing .km-aux.filled').length,
          deduceBtn:!!document.getElementById('kiStartDeduce')})""")
        close_all()

        # ===== 3i：战斗小方格 / 去大取消 / 交互区扩大 / 杀招入网格 =====
        page.evaluate("""()=>{
          window.__keepFight3=setInterval(()=>{
            var f=document.getElementById('fightCard');
            if(f){f.style.display='grid';f.classList.add('on');}
            document.body.classList.add('qm-battle');
          },60);}""")
        page.wait_for_timeout(260)
        page.evaluate("""()=>{
          if(window.actPanelBuild)window.actPanelBuild('preview',1,{
            gu:['月光蛊','蛮力蛊','铜皮蛊'],locked:[],
            title:'轮到你行动 · 一次只能释放 1 只蛊虫或 1 个杀招',
            go:function(){}});
          if(window.actSync)window.actSync();
        }""")
        page.wait_for_timeout(320)
        shot('23_battle_grid','战斗 · 正方形小格 / 去大取消 / 交互区扩大')
        report['battle_grid']=page.evaluate("""()=>{var gb=document.getElementById('guBtns');
          var o={cols:(function(){if(!gb)return 0;var c=[].slice.call(gb.querySelectorAll('.gsk'));
  if(!c.length)return 0;var y=c[0].getBoundingClientRect().top,n=0;
  c.forEach(function(e){if(Math.abs(e.getBoundingClientRect().top-y)<2)n++;});return n;})(),
            gsk:gb?gb.querySelectorAll('.gsk').length:0,
            kmGsk:gb?gb.querySelectorAll('.km-gsk').length:0,
            bigCancel:gb?gb.querySelectorAll('button.mini').length:0,
            smallCancel:!!document.getElementById('clearBtn'),
            aspect:gb&&gb.querySelector('.gsk')?getComputedStyle(gb.querySelector('.gsk')).aspectRatio:null};
          var lg=document.getElementById('qm3bLog'),ac=document.getElementById('qm3aLeft');
          if(lg&&ac){o.logH=Math.round(lg.getBoundingClientRect().height);
                     o.actH=Math.round(ac.getBoundingClientRect().height);
                     o.actBigger=o.actH>o.logH;}
          return o;}""")
        report['clear_btn']=page.evaluate("""()=>{
          var r={exists:!!document.getElementById('clearBtn')};
          try{
            window.eval("ACT.cast='月光蛊';ACT.km='KPRE1';ACT.attack=false;ACT.rest=true;");
            document.getElementById('clearBtn').click();
            r.cast=window.eval('ACT.cast');r.km=window.eval('ACT.km');
            r.attack=window.eval('ACT.attack');r.rest=window.eval('ACT.rest');
          }catch(e){r.err=String(e);}
          return r;}""")
        page.evaluate("""()=>{clearInterval(window.__keepFight3);
          document.body.classList.remove('qm-battle');
          var f=document.getElementById('fightCard');if(f){f.style.display='none';f.classList.remove('on');}}""")
        close_all()

        # 6) 真机 1400×630（CSS 高度 >620，验证去掉 max-height 依赖后仍适配）
        page.set_viewport_size({'width':1400,'height':630})
        page.wait_for_timeout(500)
        shot('19_realdevice_main','真机 1400×630 · 主界面')
        report['realdevice_main']=page.evaluate("""()=>{var o={vw:innerWidth,vh:innerHeight,
          mobile:document.body.classList.contains('qm-mobile')};
          ['miniWrap','chatCard','tilebar','mapGrid','playerCard'].forEach(function(id){
            var e=document.getElementById(id);if(!e)return;var r=e.getBoundingClientRect();
            o[id]={x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};});
          return o;}""")
        page.evaluate("""()=>{
          window.__keepFight2=setInterval(()=>{
            var f=document.getElementById('fightCard');
            if(f){f.style.display='grid';f.classList.add('on');}
            var s=document.getElementById('btStage');if(s)s.classList.remove('bt-hide');
            var a=document.getElementById('actPanel');
            if(a){a.style.display='block';if(!a.innerHTML.trim())
              a.innerHTML='<div class="kv">轮到你行动 · 选择蛊虫</div>'+
                '<button class="mini">月光蛊</button><button class="mini">蛮力蛊</button>'+
                '<button class="mini">普攻</button><button class="mini on">确认行动</button>';}
            var lg=document.getElementById('btLog');
            if(lg&&!lg.children.length)lg.innerHTML=['战斗开始','敌方逼近','你蓄势待发',
              '月光蛊命中 · 造成 128 伤害','速度判定：你先手','轮到你行动'].map(x=>'<li>'+x+'</li>').join('');
          },60);}""")
        page.wait_for_timeout(800)
        shot('20_realdevice_fight','真机 1400×630 · 战斗全屏三区')
        report['realdevice_fight']=page.evaluate("""()=>{var o={battle:document.body.classList.contains('qm-battle')};
          ['fightCard','btStage','qm3bRight','qm3bLog','qm3aLeft','chatCard'].forEach(function(id){
            var e=document.getElementById(id);if(!e)return;var r=e.getBoundingClientRect(),cs=getComputedStyle(e);
            o[id]={x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),disp:cs.display};});
          o.logAbove=(o.qm3bLog&&o.qm3aLeft)?o.qm3bLog.y<o.qm3aLeft.y:null;
          o.chatHidden=o.chatCard?o.chatCard.disp==='none':null;
          return o;}""")
        # 真机 1400×630 战斗小方格
        page.evaluate("""()=>{if(window.actPanelBuild)window.actPanelBuild('real',1,{
          gu:['月光蛊','蛮力蛊','铜皮蛊'],locked:[],
          title:'轮到你行动 · 一次只能释放 1 只蛊虫或 1 个杀招',go:function(){}});
          if(window.actSync)window.actSync();}""")
        page.wait_for_timeout(350)
        shot('33_realdevice_battle_grid','真机 1400×630 · 战斗小方格')
        report['realdevice_grid']=page.evaluate("""()=>{var gb=document.getElementById('guBtns');
          return {cols:(function(){if(!gb)return 0;var c=[].slice.call(gb.querySelectorAll('.gsk'));
  if(!c.length)return 0;var y=c[0].getBoundingClientRect().top,n=0;
  c.forEach(function(e){if(Math.abs(e.getBoundingClientRect().top-y)<2)n++;});return n;})(),
            gsk:gb?gb.querySelectorAll('.gsk').length:0,
            bigCancel:gb?gb.querySelectorAll('button.mini').length:0,
            battle:document.body.classList.contains('qm-battle')};}""")
        page.evaluate("""()=>{clearInterval(window.__keepFight2);
          var f=document.getElementById('fightCard');if(f){f.style.display='none';f.classList.remove('on');}
          document.body.classList.remove('qm-battle');}""")
        # ===== 3j：空窍主入口 · 玉盘合炼 =====
        close_all()
        page.eval_on_selector('#qiaoBtn','e=>e.click()')
        page.wait_for_timeout(320)
        shot('40_jade_entry','空窍面板 · 杀招下方新增「合 炼」主入口')
        report['jade_entry']=page.evaluate("""()=>({kill:!!document.getElementById('u2Kill'),
          craft:!!document.getElementById('qm3jCraft'),
          text:(document.getElementById('qm3jCraft')||{}).textContent||''})""")
        page.eval_on_selector('#qm3jCraft','e=>e.click()')
        page.wait_for_timeout(420)
        shot('41_jade_empty','玉盘 · 空盘（青玉同心圆 + 八投料位）')
        report['jade_empty']=page.evaluate("""()=>({disc:!!document.querySelector('.jd-disc'),
          slots:document.querySelectorAll('.jd-slot').length,
          cells:document.querySelectorAll('.jd-cell').length,
          title:(document.getElementById('mTitle')||{}).textContent||'',
          wide:document.getElementById('modal').classList.contains('qm-jade'),
          cols:(function(){var g=document.querySelector('.jd-grid');
            return g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0;})()})""")
        # 投料：月兰花瓣×2 + 鲜血×1 → 自创蛊实时推演
        for i in range(2):
            page.eval_on_selector('[data-jdadd="月兰花瓣"]','e=>e.click()')
            page.wait_for_timeout(130)
        page.eval_on_selector('[data-jdadd="鲜血"]','e=>e.click()')
        page.wait_for_timeout(380)
        shot('42_jade_create','玉盘 · 自创蛊推演（6 维 / 元素闸门 / 失败率 / TOP5）')
        report['jade_create']=page.evaluate("""()=>({core:(document.querySelector('.jd-core .n')||{}).textContent||'',
          match:(document.querySelector('.jd-core .m')||{}).textContent||'',
          filled:document.querySelectorAll('.jd-slot:not(.empty)').length,
          vec:document.querySelectorAll('.jd-vec div').length,
          info:(document.querySelector('.jd-info')||{}).textContent||''})""")
        # 切合炼模式 → HL012 → 一键投料（固定配方路径）
        page.eval_on_selector('[data-jdmode="refine"]','e=>e.click()')
        page.wait_for_timeout(260)
        page.eval_on_selector('#jdPickRecipe','e=>e.click()')
        page.wait_for_timeout(320)
        page.fill('#jdpQ','HL012')
        page.wait_for_timeout(280)
        page.eval_on_selector('[data-jdp="HL012"]','e=>e.click()')
        page.wait_for_timeout(320)
        page.eval_on_selector('#jdOneKey','e=>e.click()')
        page.wait_for_timeout(380)
        shot('43_jade_fixed','玉盘 · HL012 固定配方路径')
        report['jade_fixed']=page.evaluate("""()=>({path:(document.querySelector('.jd-core .s')||{}).textContent||'',
          rate:(document.querySelector('.jd-core .m')||{}).textContent||'',
          info:(document.querySelector('.jd-info')||{}).textContent||''})""")
        # 自由向量路径：单窍火炭蛊×2 + 焰心核×2
        page.eval_on_selector('#jdClear','e=>e.click()')
        page.wait_for_timeout(220)
        page.eval_on_selector('[data-jdsrc="蛊虫"]','e=>e.click()')
        page.wait_for_timeout(220)
        for i in range(2):
            page.eval_on_selector('[data-jdadd="单窍火炭蛊"]','e=>e.click()')
            page.wait_for_timeout(130)
        page.eval_on_selector('[data-jdsrc="材料"]','e=>e.click()')
        page.wait_for_timeout(220)
        for i in range(2):
            page.eval_on_selector('[data-jdadd="焰心核"]','e=>e.click()')
            page.wait_for_timeout(130)
        page.wait_for_timeout(380)
        shot('44_jade_free','玉盘 · 自由向量路径（未凑齐配方但相关值达标）')
        report['jade_free']=page.evaluate("""()=>({path:(document.querySelector('.jd-core .s')||{}).textContent||'',
          rate:(document.querySelector('.jd-core .m')||{}).textContent||'',
          info:(document.querySelector('.jd-info')||{}).textContent||''})""")
        # 结果弹窗（模拟服务端到期回推）
        page.evaluate("""()=>{window.me.lastCraftResult={id:'PREVIEW_3J_RESULT',结果:'变异产出',
          产物:'月光蛊·改',产物转数:1,产物类别:'战斗蛊',变体类型:'generic',
          数值:{伤害:61,消耗:48,冷却:0},原型:'月光蛊',匹配度:0.80,
          材料损失:'无',失败原因:''};
          if(window.qm3jCraftShowResult)window.qm3jCraftShowResult(window.me.lastCraftResult);}""")
        page.wait_for_timeout(420)
        shot('45_jade_result','玉盘 · 炼制结果（产物入库 / 可回炉）')
        report['jade_result']=page.evaluate("""()=>({title:(document.getElementById('mTitle')||{}).textContent||'',
          big:(document.querySelector('.jd-result .big')||{}).textContent||'',
          ok:!!document.getElementById('jdResOk')})""")
        close_all()
        # 真机 1400×630 玉盘
        page.set_viewport_size({'width':1400,'height':630})
        page.wait_for_timeout(420)
        page.evaluate("()=>{window.qm3jCraftOpen();}")
        page.wait_for_timeout(420)
        shot('46_jade_realdevice','真机 1400×630 · 玉盘合炼')
        report['jade_realdevice']=page.evaluate("""()=>{var d=document.querySelector('.jd-disc'),m=document.getElementById('modal');
          return {vw:innerWidth,vh:innerHeight,disc:d?Math.round(d.getBoundingClientRect().width):0,
            inView:d?(d.getBoundingClientRect().bottom<=innerHeight):false,
            cols:(function(){var g=document.querySelector('.jd-grid');
              return g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0;})(),
            goVisible:(function(){var b=document.getElementById('jdGo');
              if(!b)return false;var r=b.getBoundingClientRect();return r.bottom<=innerHeight&&r.top>=0;})()};}""")
        close_all()
        page.set_viewport_size({'width':VW,'height':VH})
        page.wait_for_timeout(250)
        # ===== 3j 验收结束 =====

        # ===== 3k：图鉴检索 / 详情浮层 / 目标面板 / 战斗组合 =====
        page.set_default_timeout(8000)
        print('[3k] step 1 图鉴检索框')
        close_all()
        page.eval_on_selector('#btnCodex','e=>e.click()')
        page.wait_for_timeout(450)
        shot('50_codex_search_gu','图鉴 · 检索框移到页签行右侧（蛊虫栏）')
        report['codex_search_gu']=page.evaluate("""()=>{var q=document.getElementById('cxQ'),
          w=document.getElementById('cxSearchWrap'),f=document.getElementById('cxFilters'),
          t=document.querySelector('#cxTabs');return {
            box:!!q, inTop:!!(w&&w.closest('.cx-top')),
            wrapVisible:w?getComputedStyle(w).display:'',
            placeholder:q?q.placeholder:'', duplicateInFilters:!!(f&&f.querySelector('#cxQ')),
            kind:t&&t.querySelector('button.on')?t.querySelector('button.on').getAttribute('data-k'):'',
            tabsCount:t?t.querySelectorAll('button').length:0};}""")
        page.fill('#cxQ','月光蛊')
        page.wait_for_timeout(500)
        shot('51_codex_search_result','图鉴 · 蛊虫检索「月光蛊」（名称命中优先）')
        report['codex_search_result']=page.evaluate("""()=>{var st=document.getElementById('cxStat'),
          g=document.getElementById('codexGrid');return {
            stat:st?st.textContent:'', cards:g?g.querySelectorAll('.gcard').length:0,
            first:g&&g.querySelector('.gcard b')?g.querySelector('.gcard b').textContent:''};}""")
        print('[3k] step 3 打开图鉴详情')
        page.evaluate("()=>{var g=document.querySelector('#codexGrid .gcard');if(g)g.click();}")
        page.wait_for_timeout(420)
        shot('52_codex_detail_top','图鉴 · 蛊虫详情浮到最上方')
        report['codex_detail_top']=page.evaluate("""()=>{var d=document.getElementById('cxDetail'),m=document.getElementById('modal');
          return {hidden:d?d.hidden:null, z:d?getComputedStyle(d).zIndex:'',
            modalZ:m?getComputedStyle(m).zIndex:'',
            above:!!(d&&m&&Number(getComputedStyle(d).zIndex)>Number(getComputedStyle(m).zIndex)),
            title:(document.getElementById('cxDTitle')||{}).textContent||'',
            inView:(function(){if(!d)return false;var b=d.querySelector('.ov-box');
              if(!b)return false;var r=b.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})()};}""")
        print('[3k] step 4 关闭详情 / 切材料栏')
        page.evaluate("()=>{var b=document.getElementById('cxDClose');if(b)b.click();}")
        page.wait_for_timeout(220)
        page.eval_on_selector('#cxTabs [data-k="材料"]','e=>e.click()')
        page.wait_for_timeout(460)
        shot('53_codex_search_mat','材料图鉴 · 同一位置的检索框切换为检索材料')
        report['codex_search_mat']=page.evaluate("""()=>{var q=document.getElementById('cxQ'),f=document.getElementById('cxFilters');
          return {placeholder:q?q.placeholder:'', value:q?q.value:'',
            duplicateInFilters:!!(f&&f.querySelector('#cxQ')),
            kind:(document.querySelector('#cxTabs button.on')||{}).textContent||''};}""")
        close_all()

        # 玉盘：自定义目标面板（只显示已有蛊方）
        print('[3k] step 5 玉盘目标面板')
        page.eval_on_selector('#qiaoBtn','e=>e.click()')
        page.wait_for_timeout(300)
        page.eval_on_selector('#qm3jCraft','e=>e.click()')
        page.wait_for_timeout(360)
        page.eval_on_selector('[data-jdmode="refine"]','e=>e.click()')
        page.wait_for_timeout(320)
        page.eval_on_selector('#jdPickRecipe','e=>e.click()')
        page.wait_for_timeout(440)
        shot('54_jade_target_panel','玉盘 · 自定义目标面板（95 条已有蛊方）')
        report['jade_target_panel']=page.evaluate("""()=>({
          open:!!document.getElementById('jdpMask'),
          count:(document.querySelector('.jdp-count')||{}).textContent||'',
          items:document.querySelectorAll('[data-jdp]').length,
          hasNativeSelect:!!document.getElementById('jdRecipe'),
          noOnly:(function(){var a=[].slice.call(document.querySelectorAll('.jdp-item'));
            return !a.some(function(x){return (x.textContent||'').indexOf('只登记')>=0;});})(),
          zeroTurn:(document.getElementById('jdpBox')||{}).innerHTML.indexOf('0 转目标')<0,
          z:(function(){var m=document.getElementById('jdpMask');return m?getComputedStyle(m).zIndex:'';})(),
          inView:(function(){var b=document.getElementById('jdpBox');if(!b)return false;
            var r=b.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})()})""")
        page.fill('#jdpQ','HL012')
        page.wait_for_timeout(360)
        shot('55_jade_target_search','玉盘 · 目标面板检索 HL012')
        report['jade_target_search']=page.evaluate("""()=>({items:document.querySelectorAll('[data-jdp]').length,
          first:(document.querySelector('[data-jdp]')||{}).textContent||''})""")
        page.eval_on_selector('[data-jdp="HL012"]','e=>e.click()')
        page.wait_for_timeout(400)
        shot('56_jade_target_picked','玉盘 · 选中目标后回到玉盘')
        report['jade_target_picked']=page.evaluate("""()=>({pickerClosed:!document.getElementById('jdpMask'),
          btn:(document.getElementById('jdPickRecipe')||{}).textContent||'',
          info:(document.querySelector('.jd-info')||{}).textContent||''})""")
        close_all()

        # 战斗组合：蛊虫 + 普攻（先蛊后普攻）
        print('[3k] step 8 战斗组合')
        page.evaluate("""()=>{var f=document.getElementById('fightCard');
          if(f){f.style.display='grid';f.classList.add('on');}
          document.body.classList.add('qm-battle');
          if(window.__keepFight3)clearInterval(window.__keepFight3);
          window.__keep3k=setInterval(()=>{var x=document.getElementById('fightCard');
            if(x){x.style.display='grid';x.classList.add('on');}},80);
          if(window.actPanelBuild)window.actPanelBuild('preview3k',1,{
            gu:['月光蛊','蛮力蛊','铜皮蛊'],locked:[],
            title:'轮到你行动 · 蛊虫可与普攻组合（先释放蛊虫，再普攻）',
            go:function(){}});
          if(window.actSync)window.actSync();}""")
        page.wait_for_timeout(360)
        page.evaluate("""()=>{var b=document.querySelector('#guBtns .gsk');if(b)b.click();
          var a=document.getElementById('atk');if(a&&!a.checked){a.checked=true;a.onchange();}
          if(window.actSync)window.actSync();}""")
        page.wait_for_timeout(360)
        shot('57_battle_combo','战斗 · 蛊虫 + 普攻组合（先蛊后普攻）')
        report['battle_combo']=page.evaluate("""()=>({seq:(document.getElementById('seq')||{}).textContent||'',
          highlight:(document.getElementById('seq')||{}).classList.contains('bt-combo'),
          atk:(document.getElementById('atk')||{}).checked,
          guOn:!!document.querySelector('#guBtns .gsk.on'),
          title:(document.querySelector('#actPanel .lb')||{}).textContent||''})""")
        page.evaluate("""()=>{if(window.__keep3k)clearInterval(window.__keep3k);
          document.body.classList.remove('qm-battle');
          var f=document.getElementById('fightCard');if(f){f.style.display='none';f.classList.remove('on');}}""")
        close_all()

        # 真机 1400×630：目标面板
        print('[3k] step 9 真机视口')
        page.set_viewport_size({'width':1400,'height':630})
        page.wait_for_timeout(380)
        page.eval_on_selector('#qiaoBtn','e=>e.click()')
        page.wait_for_timeout(300)
        page.eval_on_selector('#qm3jCraft','e=>e.click()')
        page.wait_for_timeout(340)
        page.eval_on_selector('[data-jdmode="refine"]','e=>e.click()')
        page.wait_for_timeout(280)
        page.eval_on_selector('#jdPickRecipe','e=>e.click()')
        page.wait_for_timeout(420)
        shot('58_realdevice_target','真机 1400×630 · 目标面板适配')
        report['realdevice_target']=page.evaluate("""()=>{var b=document.getElementById('jdpBox');return {
          vw:innerWidth,vh:innerHeight,
          inView:b?(function(){var r=b.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})():false,
          items:document.querySelectorAll('[data-jdp]').length,
          cols:(function(){var g=document.querySelector('.jdp-list');
            return g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0;})()};}""")
        page.evaluate("()=>{if(window.qm3kCloseRecipePicker)window.qm3kCloseRecipePicker();}")
        close_all()
        page.set_viewport_size({'width':VW,'height':VH})
        page.wait_for_timeout(250)
        # ===== 3k 验收结束 =====

        # ===== 3l：默认地址锁定 / 悬赏榜按转数分辑 =====
        page.set_default_timeout(8000)
        print('[3l] step 1 默认地址锁定')
        # render() 每次快照都会把登录卡隐藏，预览期间用定时器钉住它
        page.evaluate("""()=>{window.__keep3lLogin=setInterval(function(){
          var l=document.getElementById('login');if(l)l.style.display='block';},60);}""")
        # 预览开头为了连本地测试服改过 #url，这里恢复成锁定的默认地址以便截图/取值
        page.evaluate("""()=>{var e=document.getElementById('url');
          if(e)e.value='ws://lindeyuming.dns.army:8787';}""")
        page.wait_for_timeout(180)
        close_all()
        # 回到登录页看地址状态（不真断开，直接显示登录卡）
        page.evaluate("""()=>{var l=document.getElementById('loginCard')||document.getElementById('login');
          if(l)l.style.display='block';}""")
        page.wait_for_timeout(200)
        shot('60_login_default_url','登录页 · 默认地址写死并锁定')
        report['login_default_url']=page.evaluate("""()=>window.QM3L_INFO?window.QM3L_INFO():{}""")
        print('[3l] step 2 手动解锁地址')
        page.evaluate("()=>{var t=document.getElementById('qm3lUrlToggle');if(t)t.click();}")
        page.wait_for_timeout(240)
        page.evaluate("""()=>{var e=document.getElementById('url');
          if(e){e.value='ws://192.168.1.50:8787';
            e.dispatchEvent(new Event('input',{bubbles:true}));}}""")
        page.wait_for_timeout(200)
        shot('61_login_unlocked_url','登录页 · 解锁后可手动改地址')
        report['login_unlocked_url']=page.evaluate("""()=>window.QM3L_INFO?window.QM3L_INFO():{}""")
        # 改回默认并锁定，不影响后续截图
        page.evaluate("""()=>{var t=document.getElementById('qm3lUrlToggle');if(t)t.click();}""")
        page.wait_for_timeout(180)
        page.evaluate("""()=>{if(window.__keep3lLogin){clearInterval(window.__keep3lLogin);
          window.__keep3lLogin=null;}
          var l=document.getElementById('login');if(l)l.style.display='none';}""")
        page.wait_for_timeout(160)

        print('[3l] step 3 悬赏榜按转数分辑（同源任务池数据渲染）')
        TASKS=json.load(open('/data/workspace/repo/青茅山/悬赏任务池·第二辑.json',encoding='utf-8'))
        def build_board(z):
            board={"key":'preview|z%d'%z,"faction":"古月寨","转数档":z,
                   "refresh":TASKS['看板']['board_2nd_refresh'],
                   "total":6,"第一辑数":2,"第二辑数":4,"items":[]}
            for t in TASKS['接入']:
                if t['转数档']!=z:continue
                board['items'].append({
                    "id":t['id'],"委托名":t['委托名'],"发布人":t['发布人'],"地点":t['地点'],
                    "目标":t['目标'],"适合":t['适合'],"委托文本":t['委托文本'],
                    "完成文本":t['完成文本'],"合理化":t['任务类型'],"战斗档":t['战斗档'],
                    "战斗怪":t['战斗怪'],"辑":"第二辑","转数档":z,"难度档":t['难度档'],
                    "可轮换":t.get('可轮换',''),"完成条件":t['完成条件'],
                    "难度依据":t['难度依据'],"备注":t.get('备注',''),
                    "目标明细":t['目标明细'],"提交物":t['提交物'],
                    "奖励元石":t['奖励元石'],"奖励材料":t['奖励材料'],
                    "发榜寨":t['发榜寨'],"联署":t['联署'],
                    "奖励配方":t['奖励配方'],"配方轮换":t['配方轮换']})
            return board
        ZBOARDS={z:build_board(z) for z in (1,4,5)}
        for z in (1,4,5):
            print('[3l] step 4 渲染 %d 转榜'%z)
            page.evaluate("(b)=>{window.QM3L_BOARD_OVERRIDE=b;}",ZBOARDS[z])
            page.evaluate("()=>{if(window.openBounty)window.openBounty();}")
            page.wait_for_timeout(380)
            shot('63_bounty_z%d'%z,'悬赏榜 · %d 转榜（第二辑 6 条按 D1~D4）'%z)
            report['bounty_z%d'%z]=page.evaluate("""()=>({
              cards:document.querySelectorAll('.b3l-card').length,
              head:(document.querySelector('.b3l-head')||{}).textContent||'',
              rewards:[].slice.call(document.querySelectorAll('.b3l-reward b')).map(x=>x.textContent),
              recipes:[].slice.call(document.querySelectorAll('.b3l-reward')).filter(x=>/配方/.test(x.textContent)).map(x=>x.textContent.slice(0,90)),
              joint:/T5-06|三寨共榜/.test((document.getElementById('mBody')||{}).textContent||''),
              inView:(function(){var m=document.getElementById('modal');if(!m)return false;
                var r=m.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})()})""")
            close_all()
        page.evaluate("()=>{window.QM3L_BOARD_OVERRIDE=null;}")

        print('[3l] step 5 玉盘目标面板「已解锁」标记')
        page.evaluate("""()=>{window.QM3L_UNLOCKED=['HL075','HL015'];
          try{window.me.unlockedRecipes=['HL075','HL015'];}catch(e){}}""")
        page.eval_on_selector('#qiaoBtn','e=>e.click()')
        page.wait_for_timeout(260)
        page.eval_on_selector('#qm3jCraft','e=>e.click()')
        page.wait_for_timeout(300)
        page.eval_on_selector('[data-jdmode="refine"]','e=>e.click()')
        page.wait_for_timeout(240)
        page.eval_on_selector('#jdPickRecipe','e=>e.click()')
        page.wait_for_timeout(340)
        shot('65_recipe_unlocked','玉盘目标面板 · 悬赏解锁的配方带「已解锁」标记')
        report['recipe_unlocked']=page.evaluate("""()=>({marks:document.querySelectorAll('.jdp-r b[style*="a8c9b2"]').length,
          items:document.querySelectorAll('[data-jdp]').length})""")
        page.evaluate("()=>{if(window.qm3kCloseRecipePicker)window.qm3kCloseRecipePicker();}")
        close_all()

        print('[3l] step 6 真机 1400×630')
        page.set_viewport_size({'width':1400,'height':630})
        page.wait_for_timeout(320)
        page.evaluate("(b)=>{window.QM3L_BOARD_OVERRIDE=b;}",ZBOARDS[5])
        page.evaluate("()=>{if(window.openBounty)window.openBounty();}")
        page.wait_for_timeout(360)
        shot('64_bounty_realdevice','真机 1400×630 · 悬赏榜两列适配')
        report['bounty_realdevice']=page.evaluate("""()=>({vw:innerWidth,vh:innerHeight,
          cards:document.querySelectorAll('.b3l-card').length,
          cols:(function(){var g=document.querySelector('.b3l-grid');
            return g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0;})(),
          inView:(function(){var m=document.getElementById('modal');if(!m)return false;
            var r=m.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})()})""")
        close_all()
        page.set_viewport_size({'width':VW,'height':VH})
        page.wait_for_timeout(220)
        # ===== 3l 验收结束 =====

        # ============================================================
        # 3m：注册/登录界面、开窍、UI 层级契约、聊天、图鉴全屏、炼化置顶
        # ============================================================
        def layer_audit(label,target=None):
            r=page.evaluate("""(t)=>({audit:window.qm3mLayerAudit?window.qm3mLayerAudit():{ok:false},
              top:t&&window.qm3mTopCheck?window.qm3mTopCheck(t):null})""",target)
            report[label]=r
            return r
        def rect(sel):
            return page.evaluate("""(s)=>{var e=document.querySelector(s);if(!e)return null;
              var r=e.getBoundingClientRect(),c=getComputedStyle(e);
              return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),
                display:c.display,z:parseInt(c.zIndex)||0};}""",sel)

        print('[3m] step 1 全新登录页（未登录，独立页面）')
        lp=ctx.new_page()
        lp.on('pageerror',lambda e:errors.append('login pageerror: '+str(e)))
        lp.goto('http://127.0.0.1:8796/client.html',wait_until='load',timeout=30000)
        lp.wait_for_timeout(900)
        lp.evaluate("()=>{if(window.qm3gBootHide)window.qm3gBootHide();}")
        lp.wait_for_timeout(220)
        shot_page=lp
        def shot_lp(name,note):
            path=os.path.join(OUT,name+'.png')
            shot_page.screenshot(path=path)
            print('  [图]',name,'·',note)
        shot_lp('70_login_3m','登录页 · 账号/密码/昵称注册，无小地图/聊天/不明底条')
        report['login_3m']=lp.evaluate("""()=>({
          hasPass:!!document.getElementById('pass'),
          passType:(document.getElementById('pass')||{}).type||'',
          formCols:(function(){var f=document.getElementById('qm3mForm');
            return f?getComputedStyle(f).gridTemplateColumns.split(' ').length:0})(),
          title:(document.querySelector('#login h2')||{}).textContent||'',
          btn:(document.getElementById('connect')||{}).textContent||'',
          noAudit:!/审核/.test((document.querySelector('#login')||{}).textContent||''),
          miniHidden:(function(){var e=document.getElementById('miniWrap');
            return e?getComputedStyle(e).display==='none':null})(),
          chatHidden:(function(){var e=document.getElementById('chatCard');
            return e?getComputedStyle(e).display==='none':null})(),
          tilebarHidden:(function(){var e=document.getElementById('tilebar');
            return e?getComputedStyle(e).display==='none':null})(),
          autoLogin:(function(){var s={};try{s=JSON.parse(localStorage.getItem('qm_login_3h')||'{}')||{}}catch(e){}
            return !!s.auto})(),
          defUrl:(document.getElementById('url')||{}).value||'',
          urlReadonly:!!(document.getElementById('url')||{}).readOnly,
          inView:(function(){var e=document.getElementById('connect');if(!e)return false;
            var r=e.getBoundingClientRect();return r.bottom<=innerHeight+1;})()})""")

        print('[3m] step 2 真实注册新账号 → 开窍大典（无需审核）')
        lp.eval_on_selector('#url',"e=>e.value='ws://127.0.0.1:8787'")
        lp.fill('#aid','m3newbie')
        lp.fill('#pass','newbie1234')
        lp.fill('#code','QINGMAO-2026')
        lp.fill('#nick','新晋蛊师')
        lp.click('#connect')
        try:lp.wait_for_function("window.me && window.me.phase==='kaiqiao'",timeout=12000)
        except Exception as e:report['kai_login']='FAIL: '+str(e)[:120]
        lp.wait_for_timeout(500)
        lp.evaluate("()=>{if(window.qm3gBootHide)window.qm3gBootHide();if(window.qm3mSyncPhase)window.qm3mSyncPhase();}")
        lp.wait_for_timeout(300)
        shot_lp('71_kai_3m','开窍大典 · 小地图/聊天已隐藏，天赋卡完整露出')
        report['kai_3m']=lp.evaluate("""()=>({
          phase:(window.me||{}).phase||'',
          miniHidden:(function(){var e=document.getElementById('miniWrap');return e?getComputedStyle(e).display==='none':null})(),
          chatHidden:(function(){var e=document.getElementById('chatCard');return e?getComputedStyle(e).display==='none':null})(),
          tilebarHidden:(function(){var e=document.getElementById('tilebar');return e?getComputedStyle(e).display==='none':null})(),
          kaiInView:(function(){var e=document.getElementById('kai');if(!e)return false;
            var r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1;})(),
          scrollH:(document.getElementById('kaiScroll')||{}).clientHeight||0,
          talents:(function(){var a=document.querySelectorAll('#kaiResults .res');
            return a.length?[].slice.call(a).every(function(x){var r=x.getBoundingClientRect();
              return r.top>=0&&r.bottom<=innerHeight+2;}):null})(),
          bootHidden:(function(){var e=document.getElementById('qmBoot');if(!e)return null;
            var c=getComputedStyle(e);return c.visibility==='hidden'||c.display==='none'||parseFloat(c.opacity)===0})()})""")
        lp.close()

        print('[3m] step 3 主界面：地块详情两排 + 新寨内布局')
        page.set_viewport_size({'width':VW,'height':VH})
        page.wait_for_timeout(260)
        close_all()
        shot('72_world_3m','主界面 · 地块详情两排可见 / 三寨新布局（竹林成片、路成网）')
        report['world_3m']=page.evaluate("""()=>{
          var tb=document.getElementById('tilebar'),
              p=document.getElementById('tbPeople'),a=document.getElementById('tbActs');
          function vis(e){if(!e)return null;var r=e.getBoundingClientRect(),c=getComputedStyle(e);
            return {h:Math.round(r.height),text:(e.textContent||'').slice(0,40),display:c.display,
              inBar:tb?(r.top>=tb.getBoundingClientRect().top-1&&r.bottom<=tb.getBoundingClientRect().bottom+1):false};}
          return {tilebarH:tb?Math.round(tb.getBoundingClientRect().height):0,
            rowPeople:vis(p),rowActs:vis(a),
            miniVisible:(function(){var e=document.getElementById('miniWrap');return e?getComputedStyle(e).display!=='none':null})(),
            chatVisible:(function(){var e=document.getElementById('chatCard');return e?getComputedStyle(e).display!=='none':null})(),
            phase:document.body.className};}""")
        print('[3m] step 4 浮层层级契约审计')
        report['layer_audit_world']=layer_audit('layer_audit_world','modal')

        print('[3m] step 5 聊天三页互斥 / 系统页不含私聊')
        tabs={}
        for k in ['world','pm','sys']:
            page.evaluate("(k)=>{var b=document.querySelector('#chatTabs button[data-ct=\\''+k+'\\']');if(b)b.click();}",k)
            page.wait_for_timeout(220)
            tabs[k]=page.evaluate("""()=>({
              world:getComputedStyle(document.getElementById('chatWorld')).display,
              pm:getComputedStyle(document.getElementById('chatPm')).display,
              sys:getComputedStyle(document.getElementById('chatSys')).display,
              sysText:(document.getElementById('log').textContent||'').slice(0,120)})""")
        page.screenshot(path=os.path.join(OUT,'73_chat_pm_3m.png'))
        report['chat_tabs_3m']=tabs
        page.evaluate("()=>{var b=document.querySelector('#chatTabs button[data-ct=\\'world\\']');if(b)b.click();}")
        page.wait_for_timeout(160)

        print('[3m] step 6 图鉴全屏 + 筛选压缩')
        page.evaluate("()=>{if(window.openCodex)window.openCodex();}")
        page.evaluate("()=>{var b=document.querySelector('#cxTabs button[data-k=\\'蛊虫\\']');if(b)b.click();}")
        page.evaluate("()=>{var q=document.getElementById('cxQ');if(q){q.value='';"
                      "q.dispatchEvent(new Event('input',{bubbles:true}));}}")
        try:
            page.wait_for_function("document.querySelectorAll('#codexGrid > div').length>0",timeout=6000)
        except Exception:
            page.evaluate("()=>{var b=document.querySelector('#cxTabs button[data-k=\\'蛊虫\\']');"
                          "if(b)b.click();if(window.askCodex)askCodex();}")
            page.wait_for_timeout(900)
        shot('74_codex_fullscreen_3m','图鉴 · 全屏 / 筛选压缩 / 9 列网格')
        report['codex_3m']=page.evaluate("""()=>{
          var m=document.getElementById('modal'),box=m?m.querySelector('.mbox'):null,
              f=document.getElementById('cxFilters'),g=document.getElementById('codexGrid'),
              cb=f?f.querySelector('input[type=checkbox]'):null;
          return {fullscreenClass:m?m.classList.contains('qm-codex'):false,
            boxW:box?Math.round(box.getBoundingClientRect().width):0,
            boxH:box?Math.round(box.getBoundingClientRect().height):0,
            vw:innerWidth,vh:innerHeight,
            filterH:f?Math.round(f.getBoundingClientRect().height):0,
            cbW:cb?Math.round(cb.getBoundingClientRect().width):0,
            cols:g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0,
            cards:g?g.querySelectorAll('#codexGrid > div').length:0,
            searchInTop:!!document.querySelector('.cx-top #cxQ')};}""")
        report['layer_audit_codex']=layer_audit('layer_audit_codex','modal')
        # 图鉴详情：必须压在图鉴之上
        try:
            page.eval_on_selector('#codexGrid > div','e=>e.click()')
            page.wait_for_timeout(320)
            report['layer_audit_codex_detail']=layer_audit('layer_audit_codex_detail','cxDetail')
        except Exception as e:report['layer_audit_codex_detail']={'err':str(e)[:100]}
        close_all()

        print('[3m] step 7 背包 → 蛊介绍 → 炼化（新界面绝不藏在旧界面下）')
        page.evaluate("()=>{if(window.qm3hBagOpen)window.qm3hBagOpen();}")
        page.wait_for_timeout(360)
        shot('75_bag_3m','背包 · 五列格子 / modal 层级 13000')
        report['layer_audit_bag']=layer_audit('layer_audit_bag','modal')
        bag_n=page.evaluate("()=>document.querySelectorAll('#mBody [data-gu]').length")
        bag_gu=None
        for bi in range(bag_n):
            if bi>0:
                close_all()
                page.evaluate("()=>{if(window.qm3hBagOpen)window.qm3hBagOpen();}")
                page.wait_for_timeout(220)
            cur_gu=page.evaluate("""(i)=>{var a=document.querySelectorAll('#mBody [data-gu]')[i];
              return a?a.getAttribute('data-gu'):null;}""",bi)
            page.evaluate("""(i)=>{var a=document.querySelectorAll('#mBody [data-gu]')[i];if(a)a.click();}""",bi)
            page.wait_for_timeout(260)
            if page.evaluate("()=>!!document.getElementById('guRefineGo')"):
                bag_gu=cur_gu
                break
        report['bag_first_gu']=bag_gu
        if bag_gu:
            shot('76_gu_intro_3m','蛊虫介绍 · 只留右上角关闭，浮最上')
            report['gu_intro_3m']=page.evaluate("""()=>({
              title:(document.getElementById('mTitle')||{}).textContent||'',
              hasRefine:!!document.getElementById('guRefineGo'),
              hasBottomClose:!!document.getElementById('guIntroClose'),
              modalZ:(function(){var e=document.getElementById('modal');return e?parseInt(getComputedStyle(e).zIndex):0})()})""")
            report['layer_audit_gu_intro']=layer_audit('layer_audit_gu_intro','modal')
            if page.evaluate("()=>!!document.getElementById('guRefineGo')"):
                page.eval_on_selector('#guRefineGo','e=>e.click()')
                page.wait_for_timeout(560)
                shot('77_refine_top_3m','点炼化 · 背包关掉，进度条浮最上（不再被挡）')
                report['refine_3m']=page.evaluate("""()=>({
                  refineBar:!!document.getElementById('refineBar'),
                  refineZ:(function(){var e=document.getElementById('refineBar');
                    return e?parseInt(getComputedStyle(e).zIndex):0})(),
                  modalOn:(function(){var e=document.getElementById('modal');
                    return e?e.classList.contains('on'):null})(),
                  top:window.qm3mTopCheck?window.qm3mTopCheck('refineBar'):null})""")
            else:report['refine_3m']={'skipped':'预置档这只蛊已炼化'}
        # 预览里推进到「炼化完成」，避免进度条一直浮在后续场景上
        page.evaluate("()=>{var e=document.getElementById('refineBar');if(e&&e.parentNode)e.parentNode.removeChild(e);}")
        close_all()

        print('[3m] step 8 杀招空窍浮层 / 玉盘目标面板层级')
        try:
            page.evaluate("()=>{if(window.u2KillOpen)window.u2KillOpen();}")
            page.wait_for_timeout(300)
            page.evaluate("""()=>{var b=document.querySelector('#mBody [data-kitab=\\'deduce\\']')||
              document.querySelector('#mBody [data-killtab=\\'deduce\\']');if(b)b.click();}""")
            page.wait_for_timeout(280)
            page.evaluate("""()=>{var b=document.querySelector('[data-ki]');if(b)b.click();}""")
            page.wait_for_timeout(320)
            report['layer_audit_kmqiao']=layer_audit('layer_audit_kmqiao','kmQiao')
        except Exception as e:report['layer_audit_kmqiao']={'err':str(e)[:100]}
        close_all()
        try:
            page.evaluate("()=>{if(window.qm3jCraftOpen)window.qm3jCraftOpen();}")
            page.wait_for_timeout(320)
            page.evaluate("""()=>{if(window.qm3kOpenRecipePicker)window.qm3kOpenRecipePicker();}""")
            page.wait_for_timeout(320)
            report['layer_audit_jdp']=layer_audit('layer_audit_jdp','jdpMask')
            shot('78_jdp_top_3m','玉盘选择合炼目标 · 浮在最上层')
        except Exception as e:report['layer_audit_jdp']={'err':str(e)[:100]}
        close_all()

        print('[3m] step 9 真机 1400×630 全量层级复核')
        page.set_viewport_size({'width':1400,'height':630})
        page.wait_for_timeout(300)
        close_all()
        page.wait_for_timeout(240)
        shot('79_realdevice_3m','真机 1400×630 · 主界面 / 新寨布局 / 两排详情 / 层级复核')
        report['realdevice_3m']=page.evaluate("""()=>({vw:innerWidth,vh:innerHeight,
          audit:window.qm3mLayerAudit?window.qm3mLayerAudit():{ok:false},
          tilebarH:(function(){var e=document.getElementById('tilebar');
            return e?Math.round(e.getBoundingClientRect().height):0})(),
          rowsInBar:(function(){var t=document.getElementById('tilebar'),out=[];
            ['tbPeople','tbActs'].forEach(function(id){var e=document.getElementById(id);
              if(!e||!t)return;var r=e.getBoundingClientRect(),b=t.getBoundingClientRect();
              out.push({id:id,inBar:r.top>=b.top-1&&r.bottom<=b.bottom+1});});return out})(),
          miniVisible:(function(){var e=document.getElementById('miniWrap');
            return e?getComputedStyle(e).display!=='none':null})(),
          chatVisible:(function(){var e=document.getElementById('chatCard');
            return e?getComputedStyle(e).display!=='none':null})(),
          mapCols:(function(){var g=document.getElementById('mapGrid');
            return g?getComputedStyle(g).gridTemplateColumns.split(' ').length:0})(),
          cards:document.querySelectorAll('#codexGrid > div').length})""")
        report['layer_audit_realdevice']=layer_audit('layer_audit_realdevice','modal')
        page.set_viewport_size({'width':VW,'height':VH})
        page.wait_for_timeout(200)
        report['layer_audit_final']=page.evaluate("()=>window.qm3mLayerAudit?window.qm3mLayerAudit():{ok:false}")
        report['guard_fixes']=page.evaluate("()=>window.qm3mGuardLog?window.qm3mGuardLog():[]")
        # ===== 3m 验收结束 =====

        page.set_viewport_size({'width':VW,'height':VH})
        # ================= 3h 新增验收结束 =================

        report['errors'] = errors
        browser.close()
finally:
    for pr in procs:
        try: pr.terminate()
        except Exception: pass
    time.sleep(0.4)
    for pr in procs:
        try: pr.kill()
        except Exception: pass

with open(os.path.join(OUT, 'report.json'), 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print('\n=== 控制台/页面错误 ===')
for e in errors[:30]: print(' ', e)
print('\n=== 关键指标 ===')
print(json.dumps(report.get('main_metrics', {}), ensure_ascii=False, indent=2)[:2600])
print('\n=== 背包 ===', json.dumps(report.get('bag', {}), ensure_ascii=False))
print('=== 蛊详情 ===', json.dumps(report.get('gu_detail', {}), ensure_ascii=False))
print('=== 战斗 ===', json.dumps(report.get('fight_metrics', {}), ensure_ascii=False))
print('=== 摆摊 ===', json.dumps(report.get('stall_metrics', {}), ensure_ascii=False)[:1800])
m=report.get('main_metrics',{})
for k in ['viewportFit','bootHidden','statusHidden','worldStatHidden','h1After','qiao','tilebar','pair','tiles','mapCols','miniCanvasDisp']:
    print('3g',k,'=',json.dumps(m.get(k),ensure_ascii=False))
print('3g fold =',json.dumps(report.get('fold'),ensure_ascii=False))
for k in ['bag_grid','stranger_pm','login_memory','bigmap_fit','km_qiao_badge','realdevice_main','realdevice_fight']:
    print('3h',k,'=',json.dumps(report.get(k),ensure_ascii=False))
for k in ['bag_gu_intro','bag_gu_return','km_owned','km_intro','km_intro_back','km_ring','km_deduce_visible','km_qiao','km_selected','km_state','km_unload','km_deduce','km_naming','km_named','km_cleared','battle_grid','clear_btn','realdevice_grid']:
    print('3i',k,'=',json.dumps(report.get(k),ensure_ascii=False))
for k in ['jade_entry','jade_empty','jade_create','jade_fixed','jade_free','jade_result','jade_realdevice']:
    print('3j',k,'=',json.dumps(report.get(k),ensure_ascii=False))
for k in ['codex_search_gu','codex_search_result','codex_detail_top','codex_search_mat',
          'jade_target_panel','jade_target_search','jade_target_picked','battle_combo','realdevice_target']:
    print('3k',k,'=',json.dumps(report.get(k),ensure_ascii=False))
for k in ['login_default_url','login_unlocked_url','bounty_z1','bounty_z4','bounty_z5',
          'recipe_unlocked','bounty_realdevice']:
    print('3l',k,'=',json.dumps(report.get(k),ensure_ascii=False))
for k in ['login_3m','kai_3m','world_3m','chat_tabs_3m','codex_3m','gu_intro_3m',
          'refine_3m','layer_audit_world','layer_audit_codex','layer_audit_codex_detail',
          'layer_audit_bag','layer_audit_gu_intro','layer_audit_kmqiao','layer_audit_jdp',
          'layer_audit_final','layer_audit_realdevice','realdevice_3m','guard_fixes']:
    print('3m',k,'=',json.dumps(report.get(k),ensure_ascii=False))
