# -*- coding: utf-8 -*-
"""第 7 步 · 地图两格迁移真机验证（2026-12-08）
用户：「把后山瀑布和花酒传承移到黄龙江的另一边，大概移到图中画红框位置」
红框 = C 簇3 视口(r100 c91 / 15×15)右上角两格 → r96c98 / r97c98。
本脚本只验证，不改任何地图数据；runtime 临时替换后 atexit 严格还原。
"""
import os,json,hashlib,atexit,sqlite3,subprocess,time,socket,re
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright

HERE=os.path.dirname(os.path.abspath(__file__))
T=os.path.join(HERE,'runtime/server/client.html');BASE=os.path.join(HERE,'styles/base/client.html')
DB=os.path.join(HERE,'runtime/server/data/qingmao.db');SNAP=DB+'.snapshot.json'
OUT=os.path.join(HERE,'预览/第7步_地图迁移');os.makedirs(OUT,exist_ok=True)
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
_o=open(T,'rb').read();_m=hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('✓ runtime 已还原 md5',_m[:12])
atexit.register(_restore)
open(T,'w',encoding='utf-8').write(open(BASE,encoding='utf-8').read())

def port_ok():
    s=socket.socket();s.settimeout(.4)
    try:s.connect(('127.0.0.1',8820));return True
    except Exception:return False
    finally:s.close()

def restart(r,c):
    subprocess.run(['bash','-lc',"pkill -f '[n]ode runtime/server/index.js' >/dev/null 2>&1 || true"],cwd=HERE)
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
    if os.path.exists(SNAP):
        d=json.load(open(SNAP,encoding='utf-8'))
        for p in d.get('players',[]):
            if p.get('account_id')=='v018_preview':
                s=json.loads(p['snapshot']);s.update(mapR=r,mapC=c,phase='world')
                p['snapshot']=json.dumps(s,ensure_ascii=False)
        open(SNAP,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False))
    lf=open('/tmp/qm8820_mapmove.log','ab')
    subprocess.Popen(['env','PORT=8820','node','runtime/server/index.js'],
                     cwd=HERE,stdout=lf,stderr=lf,start_new_session=True)
    for _ in range(40):
        time.sleep(.25)
        if port_ok():break
    time.sleep(.7)
    return port_ok()

SQ15="""
html[data-qm-square] #mapGrid{width:var(--qm-try-w)!important;max-width:var(--qm-try-w)!important;min-width:0!important;grid-template-columns:repeat(15,var(--qm-sq-size))!important;grid-template-rows:repeat(15,var(--qm-sq-size))!important;}
html[data-qm-square] #mapCard{min-width:0!important;}
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{display:none!important;}
"""
INIT15=("Object.defineProperty(window,'QM_VIEW_N',{get:function(){return 15;},"
        "set:function(){},configurable:false,enumerable:true});")
DOM="""()=>{
  var a=[].slice.call(document.querySelectorAll('#mapGrid .tile')),out=[];
  a.forEach(function(e){
    var t=e.getAttribute('title')||'';
    out.push({title:t,art:e.dataset.qmArt||'',tile:e.dataset.qmTile||''});
  });
  return {n:a.length,tiles:out,
    skin:document.documentElement.getAttribute('data-qm-tile-art-style'),
    on:document.documentElement.getAttribute('data-qm-tile-art'),
    css:(document.getElementById('qmTileArtActive')||{}).textContent?.length||0};}"""

report={}
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                          args=['--no-sandbox','--disable-dev-shm-usage'])
    pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
    pg.add_init_script(INIT15)
    assert restart(100,91),'服务未起'
    pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
    for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                  ('#code','TEST-ONLY'),('#nick','地图迁移'),('#pass','test1234')]:
        pg.eval_on_selector(sel,'(e,v)=>e.value=v',v)
    pg.click('#connect')
    pg.wait_for_function('()=>window.me&&window.me.accountId',timeout=30000)
    pg.wait_for_selector('#mapGrid .tile',timeout=30000);pg.wait_for_timeout(800)
    pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
      document.documentElement.style.setProperty('--qm-try-w',g.getBoundingClientRect().width.toFixed(1)+'px');}""")
    pg.add_style_tag(content=SQ15)
    pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(600)
    d0=pg.evaluate(DOM)
    # 逐格核对
    def name_at(r,c):
        for t in d0['tiles']:
            m=re.match(r'^r(\d+)c(\d+)\s+(.+?)(?:\s*｜.*)?$',t['title'])
            if m and int(m.group(1))==r and int(m.group(2))==c:return m.group(3)
        return None
    checks={'r96c98 后山瀑布':name_at(96,98),'r97c98 花酒传承':name_at(97,98),
            'r99c87 原位置':name_at(99,87),'r100c87 原位置':name_at(100,87)}
    print('逐格核对:',checks)
    assert checks['r96c98 后山瀑布']=='后山瀑布' and checks['r97c98 花酒传承']=='花酒传承'
    assert checks['r99c87 原位置']=='青茅山' and checks['r100c87 原位置']=='青茅山'
    cnt={n:sum(1 for t in d0['tiles'] if (' '+n) in t['title']) for n in ('后山瀑布','花酒传承')}
    print('视口内计数:',cnt)
    report['默认原版']={'格数':d0['n'],'css':d0['css'],'skin':d0['skin'],'逐格':checks,'计数':cnt}
    pg.screenshot(path=os.path.join(OUT,'迁移后_0_默认原版.png'))
    for skin,lab in [('dark','1_暗黑厚涂'),('pixel_a','2_A档像素')]:
        pg.evaluate("s=>QM_TILE_ART.apply(s)",skin);pg.wait_for_timeout(750)
        pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
        pg.wait_for_timeout(350)
        d=pg.evaluate(DOM)
        arts={}
        for r,c in [(96,98),(97,98)]:
            for t in d['tiles']:
                m=re.match(r'^r(\d+)c(\d+)',t['title'])
                if m and int(m.group(1))==r and int(m.group(2))==c:arts['r%dc%d'%(r,c)]=t['art']
        print(' ',skin,'art',arts,'css',d['css'])
        report[lab]={'css':d['css'],'skin':d['skin'],'art':arts}
        pg.screenshot(path=os.path.join(OUT,'迁移后_'+lab+'.png'))
    pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(500)
    pg.evaluate("()=>{if(typeof render==='function')render();}");pg.wait_for_timeout(300)
    d3=pg.evaluate(DOM)
    report['3_切回原版']={'css':d3['css'],'skin':d3['skin'],'on':d3['on']}
    pg.screenshot(path=os.path.join(OUT,'迁移后_3_切回原版.png'))
    report['jsErrors']=errs
    print('JS 异常',len(errs),errs[:3])
    br.close()

# ── 在迁移后原版截图上画红框对照（用户同款红框 + 旧位置虚框）──────────
im=Image.open(os.path.join(OUT,'迁移后_0_默认原版.png')).convert('RGB')
d=ImageDraw.Draw(im);F=ImageFont.truetype(FONT,18);FS=ImageFont.truetype(FONT,14)
# 用户红框：x2074..2191 y48..255（2800×1260 真机图）
d.rectangle([2074,48,2191,255],outline=(255,60,60),width=4)
d.text((1900,265),'红框位置：后山瀑布 / 花酒传承（已移入）',font=F,fill=(255,90,90))
# 旧位置：row3/4 col3 → x668..796 y376..632
d.rectangle([668,376,796,632],outline=(240,200,90),width=3)
d.text((470,640),'原位置 r99/r100 c87（已空出，恢复青茅山）',font=FS,fill=(240,200,90))
im.save(os.path.join(OUT,'迁移后_原版_红框对照.png'))

open(os.path.join(OUT,'迁移验证.txt'),'w',encoding='utf-8').write(
    '第 7 步 · 地图两格迁移验证（2026-12-08）\n'
    '========================================================\n'
    '红框定位：用户截图 C_簇3_3_切回原版 2800×1260；网格列 x=284+128k，行 y=-8+128k。\n'
    '  红框覆盖 row0/row1 的 col14 → 视口 c98、r96/r97（二维颜色矩阵与地图匹配 132/135，r0=96）。\n'
    '迁移：后山瀑布 (99,87) → (96,98)；花酒传承 (100,87) → (97,98)；原位置恢复青茅山。\n'
    '同步：runtime/大地图.json + runtime/engine.js + android/assets/engine.js，三份 grid 全图零差异，\n'
    '      两份 engine.js md5 一致；engine.js 行级 diff 仅 4 行。\n'
    '校验：HARD 207/207 全绿；两名全图仍各 1 格。\n\n'
    +json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('\n验证图已出到',OUT)
