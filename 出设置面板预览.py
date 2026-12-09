# -*- coding: utf-8 -*-
"""第 11 批 · 局内设置面板真机预览（2026-12-09）
================================================================================
真机（Playwright + 真实 node 服务）验证：
  齿轮按钮零文字 / 版本元素进面板 / 皮肤三选项生效 / 好友标题与输入框 /
  摆摊并排 / 玩家面板拉伸到底 / 四态截图 / 零 JS 异常
"""
import os,json,hashlib,atexit,sqlite3,subprocess,time,socket
from playwright.sync_api import sync_playwright

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'预览','发版验收','设置面板');os.makedirs(OUT,exist_ok=True)
T=os.path.join(ROOT,'runtime','server','client.html')
DB=os.path.join(ROOT,'runtime','server','data','qingmao.db');SNAPDB=DB+'.snapshot.json'
_o=open(T,'rb').read();_m=hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('✓ runtime 未被改动 md5',_m[:12])
atexit.register(_restore)
def port_ok():
    s=socket.socket();s.settimeout(.4)
    try:s.connect(('127.0.0.1',8820));return True
    except Exception:return False
    finally:s.close()
def restart(r,c):
    subprocess.run(['bash','-lc',"pkill -f '[n]ode runtime/server/index.js' >/dev/null 2>&1 || true"],cwd=ROOT)
    for _ in range(24):
        time.sleep(.25)
        if not port_ok():break
    try:
        con=sqlite3.connect(DB,timeout=10)
        row=con.execute("select snapshot from players where account_id='v018_preview'").fetchone()
        s=json.loads(row[0]);s.update(mapR=r,mapC=c,phase='world')
        con.execute("update players set snapshot=? where account_id='v018_preview'",
                    (json.dumps(s,ensure_ascii=False),));con.commit();con.close()
    except Exception:pass
    if os.path.exists(SNAPDB):
        dd=json.load(open(SNAPDB,encoding='utf-8'))
        for p in dd.get('players',[]):
            if p.get('account_id')=='v018_preview':
                s=json.loads(p['snapshot']);s.update(mapR=r,mapC=c,phase='world')
                p['snapshot']=json.dumps(s,ensure_ascii=False)
        open(SNAPDB,'w',encoding='utf-8').write(json.dumps(dd,ensure_ascii=False))
    lf=open('/tmp/qm8820_settings.log','ab')
    subprocess.Popen(['env','PORT=8820','node','runtime/server/index.js'],
                     cwd=ROOT,stdout=lf,stderr=lf,start_new_session=True)
    for _ in range(40):
        time.sleep(.25)
        if port_ok():break
    time.sleep(.7);return port_ok()

MEASURE="""()=>{
 var b=document.getElementById('qmSetBtn'),m=document.getElementById('qmSetMask'),
     v=document.getElementById('qm010Ver'),h=document.getElementById('qm010HotBtn'),
     pc=document.getElementById('playerCard'),f=document.getElementById('btnFriends2w'),
     st=document.getElementById('u2Stall'),p=document.getElementById('qmSetPanel');
 var R=document.documentElement,tiles=document.querySelectorAll('#mapGrid .tile');
 var sp={};tiles.forEach(function(e){var x=e.style.getPropertyValue('--qm-sp');if(x)sp[x]=1;});
 return {
  btn:!!b,btnText:b?b.textContent.trim():'',btnSvg:b?b.querySelectorAll('svg').length:0,
  btnStar:b?/[★☆⭐✡✦✧⛤]/.test(b.innerHTML):false,
  maskOn:m?m.classList.contains('on'):false,
  ver:v?v.textContent:'',verParent:v&&v.parentNode?v.parentNode.id:'',
  hotParent:h&&h.parentNode?h.parentNode.id:'',
  skins:p?[].slice.call(p.querySelectorAll('.qmSetSkin')).map(function(x){
    return {id:x.getAttribute('data-skin'),on:x.classList.contains('on')};}):[],
  skinAttr:R.getAttribute('data-qm-tile-art-style'),
  cssBytes:(document.getElementById('qmTileArtActive')||{textContent:''}).textContent.length,
  spCount:Object.keys(sp).length,
  panelBottom:pc?Math.round(pc.getBoundingClientRect().bottom):0,
  viewportH:window.innerHeight,
  stallSameRow:!!(f&&st&&f.parentNode===st.parentNode),
  stallRowClass:f&&f.parentNode?String(f.parentNode.className||''):'',
  build:window.QM_BUILD_ID
 };}"""

def main():
    rep={}
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:180]))
        assert restart(187,90),'服务未起'
        pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
        for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                      ('#code','TEST-ONLY'),('#nick','设置面板验收'),('#pass','test1234')]:
            pg.eval_on_selector(sel,'(e,v)=>e.value=v',v)
        pg.click('#connect')
        pg.wait_for_function('()=>window.me&&window.me.accountId',timeout=30000)
        pg.wait_for_selector('#mapGrid .tile',timeout=30000)
        pg.wait_for_timeout(1400)   # 等 paintVer(600) / moveVer(700) / fitPlayer
        d0=pg.evaluate(MEASURE)
        print('\n=== 默认主界面 ===')
        for k in ['btn','btnText','btnSvg','btnStar','ver','verParent','hotParent',
                  'panelBottom','viewportH','stallSameRow','stallRowClass','build']:
            print('  %-16s %s'%(k,d0[k]))
        rep['默认主界面']=d0
        pg.screenshot(path=os.path.join(OUT,'1_设置齿轮_默认主界面.png'))

        # 打开设置面板
        pg.click('#qmSetBtn');pg.wait_for_timeout(400)
        d1=pg.evaluate(MEASURE)
        print('\n=== 设置面板（打开）===')
        print('  maskOn',d1['maskOn'],' verParent',d1['verParent'],' skins',d1['skins'])
        rep['设置面板_原版']=d1
        pg.screenshot(path=os.path.join(OUT,'2_设置面板_版本与皮肤.png'))

        # 切 A 档像素
        pg.click('.qmSetSkin[data-skin="pixel_a"]');pg.wait_for_timeout(900)
        pg.evaluate("()=>{if(typeof render==='function')render();if(window.QM_TILE_ART)QM_TILE_ART.sweep();}")
        pg.wait_for_timeout(400)
        d2=pg.evaluate(MEASURE)
        print('\n=== 点 A 档像素 ===')
        print('  skinAttr',d2['skinAttr'],' cssBytes',d2['cssBytes'],' spCount',d2['spCount'],
              ' skins',d2['skins'])
        rep['设置面板_A档像素']=d2
        pg.screenshot(path=os.path.join(OUT,'3_设置面板_A档像素已选中.png'))
        pg.keyboard.press('Escape');pg.wait_for_timeout(350)
        pg.screenshot(path=os.path.join(OUT,'4_主界面_A档像素生效.png'))

        # 切暗黑厚涂再切回原版
        pg.click('#qmSetBtn');pg.wait_for_timeout(250)
        pg.click('.qmSetSkin[data-skin="dark"]');pg.wait_for_timeout(700)
        d3=pg.evaluate(MEASURE);rep['设置面板_暗黑厚涂']=d3
        print('\n=== 点暗黑厚涂 ===  skinAttr',d3['skinAttr'],' cssBytes',d3['cssBytes'])
        pg.click('.qmSetSkin[data-skin="off"]');pg.wait_for_timeout(500)
        d4=pg.evaluate(MEASURE);rep['设置面板_切回原版']=d4
        print('=== 切回原版 ===  skinAttr',d4['skinAttr'],' cssBytes',d4['cssBytes'])
        pg.click('#qmSetClose');pg.wait_for_timeout(250)

        # 好友面板文案
        pg.evaluate("()=>{if(typeof openFriends==='function')openFriends();}")
        pg.wait_for_timeout(600)
        fr=pg.evaluate("""()=>{
          var h=document.querySelector('#fr3Box .fr3-head'),t=document.getElementById('fr3Input'),
              close=document.querySelector('#qmSetMask.on');
          return {head:h?h.textContent:'',ph:t?t.getAttribute('placeholder'):'',
                  maskStillOpen:!!close};}""")
        print('\n=== 好友 / 私聊面板 ===')
        print('  head',repr(fr['head']),' placeholder',repr(fr['ph']))
        rep['好友面板']=fr
        pg.screenshot(path=os.path.join(OUT,'5_好友面板_换成好友与删提示.png'))
        rep['jsErrors']=errs
        print('\n  JS 异常',len(errs),errs[:3])
        br.close()

    # 硬断言
    d=rep['默认主界面']
    assert d['btn'] and d['btnText']=='' and d['btnSvg']==1 and not d['btnStar'],'齿轮按钮不合规'
    assert d['verParent']=='qmSetVerBox' and d['hotParent']=='qmSetVerBox','版本未进面板'
    assert 'v0.2.0' in d['ver'],'版本文字不对: '+d['ver']
    assert d['stallSameRow'] and 'qmSetBtnRow' in d['stallRowClass'],'摆摊未并排'
    assert d['viewportH']-d['panelBottom']<=24,'玩家面板未拉伸到底: %d/%d'%(
        d['panelBottom'],d['viewportH'])
    a=rep['设置面板_A档像素']
    assert a['skinAttr']=='pixel_a' and a['cssBytes']>10000 and a['spCount']>20,'A档未生效'
    assert any(x['on'] for x in a['skins']),'当前项未高亮'
    b=rep['设置面板_切回原版']
    assert b['cssBytes']==0 and not b['skinAttr'],'切回原版未归零'
    fr=rep['好友面板']
    assert '好 友' in fr['head'] and '仙 友' not in fr['head'],'好友标题未改'
    assert fr['ph']=='说点什么…','输入框提示未删'
    assert len(rep['jsErrors'])==0,'有 JS 异常'
    print('\n✓ 设置面板真机验收全部通过')
    open(os.path.join(OUT,'设置面板量测.json'),'w',encoding='utf-8').write(
        json.dumps(rep,ensure_ascii=False,indent=2))

main()
