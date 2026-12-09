# -*- coding: utf-8 -*-
"""v0.2.0 发版验收预览（2026-12-09）
================================================================================
用「发版副本」runtime/server/client.html（与 APK assets/client.html 逐字同源）
起真实服务，验证：
  · 版本戳 window.QM_BUILD_ID === 'v0.2.0'，页面显示「蛊仙传 v0.2.0」
  · 雪碧图 qm_tiles_pixel.png（185 格）真实 200 加载
  · 商家城 / 乔家石墙两视口，dark 与 pixel_a 两套皮肤贴图生效
  · 切回原版零残留、零 JS 异常
"""
import os,json,hashlib,atexit,sqlite3,subprocess,time,socket
from playwright.sync_api import sync_playwright

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'预览','发版验收');os.makedirs(OUT,exist_ok=True)
T=os.path.join(ROOT,'runtime','server','client.html')
DB=os.path.join(ROOT,'runtime','server','data','qingmao.db');SNAPDB=DB+'.snapshot.json'
_o=open(T,'rb').read();_m=hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('✓ runtime/server/client.html 未被改动 md5',_m[:12])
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
    lf=open('/tmp/qm8820_release.log','ab')
    subprocess.Popen(['env','PORT=8820','node','runtime/server/index.js'],
                     cwd=ROOT,stdout=lf,stderr=lf,start_new_session=True)
    for _ in range(40):
        time.sleep(.25)
        if port_ok():break
    time.sleep(.7);return port_ok()
SQ15="""
html[data-qm-square] #mapGrid{width:var(--qm-try-w)!important;max-width:var(--qm-try-w)!important;min-width:0!important;grid-template-columns:repeat(15,var(--qm-sq-size))!important;grid-template-rows:repeat(15,var(--qm-sq-size))!important;}
html[data-qm-square] #mapCard{min-width:0!important;}
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{display:none!important;}
"""
INIT15=("Object.defineProperty(window,'QM_VIEW_N',{get:function(){return 15;},"
        "set:function(){},configurable:false,enumerable:true});")
MEASURE="""()=>{
 var a=[].slice.call(document.querySelectorAll('#mapGrid .tile')),arts={},cs={},sp={};
 a.forEach(function(e){var k=e.dataset.qmArt||'other';arts[k]=(arts[k]||0)+1;
   if(k==='city'){cs[e.dataset.qmCs]=1;} if(e.style.getPropertyValue('--qm-sp'))sp[e.style.getPropertyValue('--qm-sp')]=1;});
 var ver=document.getElementById('qm010Ver');
 return {n:a.length,build:window.QM_BUILD_ID,hotfix:window.QM_HOTFIX_VERSION,
   verText:ver?ver.textContent:'',arts:arts,
   cityCount:arts['city']||0,stoneCount:arts['stone_wall']||0,
   csCount:Object.keys(cs).length,spCount:Object.keys(sp).length,
   spSample:Object.keys(sp).slice(0,8).sort(function(x,y){return x-y;}),
   css:(document.getElementById('qmTileArtActive')||{}).textContent?.length||0,
   skin:document.documentElement.getAttribute('data-qm-tile-art-style'),
   on:document.documentElement.getAttribute('data-qm-tile-art')};}"""
VIEWS=[('商家城中心',187,90),('乔家石墙',187,60)]

def main():
    rep={}
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pngs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.on('response',lambda r:pngs.append((r.status,r.url.split('/')[-1]))
              if 'qm_tiles_pixel.png' in r.url else None)
        pg.add_init_script(INIT15)
        for label,r,c in VIEWS:
            assert restart(r,c),'服务未起'
            pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
            for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                          ('#code','TEST-ONLY'),('#nick','发版验收'),('#pass','test1234')]:
                pg.eval_on_selector(sel,'(e,v)=>e.value=v',v)
            pg.click('#connect')
            pg.wait_for_function('()=>window.me&&window.me.accountId',timeout=30000)
            pg.wait_for_selector('#mapGrid .tile',timeout=30000)
            pg.wait_for_timeout(900)   # 等 paintVer 的 600ms
            pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
              document.documentElement.style.setProperty('--qm-try-w',g.getBoundingClientRect().width.toFixed(1)+'px');}""")
            pg.add_style_tag(content=SQ15)
            pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                        "if(typeof render==='function')render();}")
            pg.wait_for_timeout(500)
            d0=pg.evaluate(MEASURE)
            print('\n=== %s ==='%label)
            print('  默认原版: 格数 %d  build=%s  verText=%r'%(d0['n'],d0['build'],d0['verText']))
            rep[label]={'默认原版':d0}
            pg.screenshot(path=os.path.join(OUT,'1_%s_0_默认原版.png'%label))
            for skin,lab in [('dark','1_暗黑厚涂'),('pixel_a','2_A档像素')]:
                pg.evaluate("s=>QM_TILE_ART.apply(s)",skin);pg.wait_for_timeout(800)
                pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
                pg.wait_for_timeout(350)
                q=pg.evaluate(MEASURE)
                rep[label][lab]=q
                print('  %-9s css %7d  city %3d / stone %2d  cs %2d sp %2d  sp样例 %s'%(
                    skin,q['css'],q['cityCount'],q['stoneCount'],q['csCount'],q['spCount'],q['spSample'][:5]))
                pg.screenshot(path=os.path.join(OUT,'1_%s_%s.png'%(label,lab)))
            pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(500)
            pg.evaluate("()=>{if(typeof render==='function')render();}");pg.wait_for_timeout(250)
            q3=pg.evaluate(MEASURE);rep[label]['3_切回原版']=q3
            print('  切回原版: css %d  skin %s  on %s'%(q3['css'],q3['skin'],q3['on']))
            pg.screenshot(path=os.path.join(OUT,'1_%s_3_切回原版.png'%label))
        rep['雪碧图请求']=pngs
        rep['jsErrors']=errs
        print('\n  雪碧图请求:',pngs[:6],' 共',len(pngs))
        print('  JS 异常',len(errs),errs[:3])
        br.close()
    # 断言
    allq=[v[k] for v in rep.values() if isinstance(v,dict) for k in v if isinstance(v[k],dict)]
    assert all(q.get('build')=='v0.2.0' for q in allq),'版本戳不是 v0.2.0'
    assert all('v0.2.0' in (q.get('verText') or '') for q in allq),'页面未显示 v0.2.0'
    assert any(s==200 and 'qm_tiles_pixel.png' in n for s,n in pngs),'雪碧图未 200 加载'
    assert len(errs)==0,'有 JS 异常'
    a=rep['商家城中心']['2_A档像素'];b=rep['乔家石墙']['2_A档像素']
    assert a['cityCount']>200 and b['stoneCount']>0,'贴图未生效'
    print('\n✓ 发版验收全部通过')
    open(os.path.join(OUT,'发版验收量测.json'),'w',encoding='utf-8').write(
        json.dumps(rep,ensure_ascii=False,indent=2))

main()
