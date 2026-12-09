# -*- coding: utf-8 -*-
"""第 4 批 · 棕绿草甸 / 月兰花海 + 月光粒子 · 真机比例预览（2026-12-08）
================================================================================
用户：「山鹿草甸和豺狼领地以草地为模板，色调换成棕绿色，草的数量多一点；
       月兰花海做成黑色底调、浅蓝色、兰花剪影线条、月光下的蓝色花海，
       做一点粒子效果：淡蓝色小粒子渐隐渐显、每格 1~2 个、可能飘出图格、
       出现到消失 ≤5 秒、最多飘行 64px、出现位置不固定」

3 个 15×15 视口（大地图实测）：
  r110 c86  草甸 65 / 水 29          → 棕绿草甸
  r137 c82  花海 67 / 山 19          → 月光蓝色花海 + 粒子
  r117 c87  草甸 10 / 花海 10 / 山 35 / 水 17 → 综合（看粒子越过格边界）

每坐标四态：默认原版 → dark → pixel_a → 切回原版，全部真机 2800×1260。
粒子单独取证：每格数量 / 生命周期 / 位移 ≤64 / 位置去重 / 真实越界 /
两帧差分（证明在动）/ 切回零残留。
服务按坐标停机→写原子快照→重启（工作台 DB 已 malformed，见第 3 批坑①）。
runtime 临时替换，atexit 严格还原 df853467…
"""
import os, json, hashlib, atexit, sqlite3, subprocess, time, socket, io, math
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'runtime/server/client.html')
BASE = os.path.join(HERE, 'styles/base/client.html')
DB = os.path.join(HERE, 'runtime/server/data/qingmao.db')
SNAP = DB + '.snapshot.json'
OUT = os.path.join(HERE, '预览/第4批_草甸与月兰花海')
os.makedirs(OUT, exist_ok=True)
LOG = '/tmp/qm8820_batch4.log'
FONT = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'

_o = open(T,'rb').read(); _m = hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('\n✓ runtime 已还原 md5', _m[:12])
atexit.register(_restore)
open(T,'w',encoding='utf-8').write(open(BASE,encoding='utf-8').read())

COORDS = [
    ('A_棕绿草甸', 110, 86, '棕绿草甸（草量加倍）+ 蓝水'),
    ('B_月兰花海', 137, 82, '月光下的蓝色花海 + 淡蓝粒子'),
    ('C_综合', 117, 87, '草甸 / 花海 / 深棕山 / 蓝水 同屏'),
]

def port_ok():
    s=socket.socket(); s.settimeout(.4)
    try: s.connect(('127.0.0.1',8820)); return True
    except Exception: return False
    finally: s.close()

_srv = None
def restart(r,c):
    global _srv
    if _srv:
        try: _srv.terminate(); _srv.wait(timeout=3)
        except Exception: pass
    subprocess.run(['bash','-lc',
        "pkill -f '[n]ode runtime/server/index.js' >/dev/null 2>&1 || true"], cwd=HERE)
    for _ in range(24):
        time.sleep(.25)
        if not port_ok(): break
    # 工作台 DB malformed → 服务走内存 SQLite + 原子快照，必须改快照
    try:
        con=sqlite3.connect(DB,timeout=10)
        row=con.execute("select snapshot from players where account_id='v018_preview'").fetchone()
        s=json.loads(row[0]); s.update(mapR=r,mapC=c,phase='world')
        con.execute("update players set snapshot=? where account_id='v018_preview'",
                    (json.dumps(s,ensure_ascii=False),)); con.commit(); con.close()
    except Exception: pass
    if os.path.exists(SNAP):
        d=json.load(open(SNAP,encoding='utf-8'))
        for p in d.get('players',[]):
            if p.get('account_id')=='v018_preview':
                s=json.loads(p['snapshot']); s.update(mapR=r,mapC=c,phase='world')
                p['snapshot']=json.dumps(s,ensure_ascii=False)
        open(SNAP,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False))
    lf=open(LOG,'ab')
    _srv=subprocess.Popen(['env','PORT=8820','node','runtime/server/index.js'],
                          cwd=HERE,stdout=lf,stderr=lf,start_new_session=True)
    for _ in range(40):
        time.sleep(.25)
        if port_ok(): break
    time.sleep(.6)
    return port_ok()

SQ15 = """
html[data-qm-square] #mapGrid{width:var(--qm-try-w)!important;max-width:var(--qm-try-w)!important;min-width:0!important;grid-template-columns:repeat(15,var(--qm-sq-size))!important;grid-template-rows:repeat(15,var(--qm-sq-size))!important;}
html[data-qm-square] #mapCard{min-width:0!important;}
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{display:none!important;}
"""
INIT15=("Object.defineProperty(window,'QM_VIEW_N',{get:function(){return 15;},"
        "set:function(){},configurable:false,enumerable:true});")

MEASURE = """()=>{
  var g=document.getElementById('mapGrid'),R=document.documentElement;
  var a=[].slice.call(g.querySelectorAll('.tile'));
  var c={mountain:0,water:0,road:0,bone:0,meadow:0,orchid:0,other:0};
  var motes=0,deep=0,sp=0,anim=0;
  a.forEach(function(e){
    var k=e.dataset.qmArt||'other'; c[k]=(c[k]||0)+1;
    if(e.style.getPropertyValue('--qm-sp')!=='')sp++;
    if(e.dataset.qmDeep==='1')deep++;
    motes+=e.querySelectorAll('.qm-mote').length;
    var af=getComputedStyle(e,'::after');
    if(af&&af.animationName&&af.animationName!=='none')anim++;
  });
  var t=a[0],b=t?t.getBoundingClientRect():null,gr=g.getBoundingClientRect();
  var st=document.getElementById('qmTileArtActive');
  return {
    skin:R.getAttribute('data-qm-tile-art-style'),
    onAttr:R.getAttribute('data-qm-tile-art'),
    api:window.QM_TILE_ART?window.QM_TILE_ART.VERSION:null,
    activeStyleTags:document.querySelectorAll('style#qmTileArtActive').length,
    activeCssBytes:st?st.textContent.length:0,
    counts:c, motes:motes, deep:deep, spCount:sp, animatedWater:anim,
    tileW:b?+b.width.toFixed(2):0,tileH:b?+b.height.toFixed(2):0,
    gap:getComputedStyle(g).gap,gridW:+gr.width.toFixed(1),
    miniTop:(function(){var q=document.getElementById('miniWrap');
      return q?+q.getBoundingClientRect().top.toFixed(1):-1;})()
  };
}"""

# 粒子逐条取证
MOTE_AUDIT = """()=>{
  var g=document.getElementById('mapGrid');
  var tiles=[].slice.call(g.querySelectorAll('.tile[data-qm-art="orchid"]'));
  var per=[],pos=[],dur=[],delay=[],rad=[],out=0,over=0,animName={};
  tiles.forEach(function(t){
    var ms=[].slice.call(t.querySelectorAll('.qm-mote'));
    per.push(ms.length);
    var tr=t.getBoundingClientRect();
    ms.forEach(function(m){
      var s=getComputedStyle(m);
      var mx=m.style.getPropertyValue('--mx'),my=m.style.getPropertyValue('--my');
      var dx=parseFloat(m.style.getPropertyValue('--dx'));
      var dy=parseFloat(m.style.getPropertyValue('--dy'));
      pos.push(mx+'|'+my);
      dur.push(parseFloat(s.animationDuration));
      delay.push(parseFloat(s.animationDelay));
      rad.push(Math.round(Math.hypot(dx,dy)));
      animName[s.animationName]=(animName[s.animationName]||0)+1;
      if(dx!==0||dy!==0)out++;
      // 真实越界：粒子当前渲染矩形超出所属图格矩形（动画进行中会位移）
      var mr=m.getBoundingClientRect();
      if(mr.left<tr.left-.5||mr.right>tr.right+.5||
         mr.top<tr.top-.5||mr.bottom>tr.bottom+.5)over++;
    });
  });
  var cssOverflow=getComputedStyle(tiles[0]||document.body).overflow;
  return {
    orchidTiles:tiles.length,
    motesTotal:per.reduce(function(a,b){return a+b;},0),
    perMin:per.length?Math.min.apply(null,per):0,
    perMax:per.length?Math.max.apply(null,per):0,
    distinctPositions:new Set(pos).size,
    durMin:dur.length?Math.min.apply(null,dur):0,
    durMax:dur.length?Math.max.apply(null,dur):0,
    delayMin:delay.length?Math.min.apply(null,delay):0,
    delayMax:delay.length?Math.max.apply(null,delay):0,
    radMax:rad.length?Math.max.apply(null,rad):0,
    movingMotes:out, overflowVisible:cssOverflow,
    realOverflowSamples:over, animNames:animName
  };
}"""

def login(pg):
    for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                  ('#code','TEST-ONLY'),('#nick','第4批'),('#pass','test1234')]:
        pg.eval_on_selector(sel,'(e,v)=>e.value=v',v)
    pg.click('#connect')
    pg.wait_for_function('()=>window.me&&window.me.accountId',timeout=30000)
    pg.wait_for_selector('#mapGrid .tile',timeout=30000)
    pg.wait_for_timeout(700)

def setup(pg):
    pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
      document.documentElement.style.setProperty('--qm-try-w',
        g.getBoundingClientRect().width.toFixed(1)+'px');}""")
    pg.add_style_tag(content=SQ15)
    pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(550)
    pg.evaluate("()=>{if(window.QM_TILE_ART)QM_TILE_ART.sweep();"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(300)

def apply(pg, skin):
    pg.evaluate("s=>QM_TILE_ART.apply(s)", skin)
    pg.wait_for_timeout(700)
    pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(350)

def snap(pg, name, tag):
    d=pg.evaluate(MEASURE); d['name']=name; d['tag']=tag
    pg.screenshot(path=os.path.join(OUT,name+'.png'))
    return d

def wave_or_mote_diff(pg, label, delay, box=None):
    """两帧差分：花海区域取景，证明粒子真的在渐隐渐显 + 飘动。"""
    if box is None:
        box = pg.evaluate("""()=>{
          var g=document.getElementById('mapGrid'),gr=g.getBoundingClientRect();
          return {x:Math.max(0,gr.left+40),y:Math.max(0,gr.top+60),
                  width:Math.min(760,gr.width-80),height:Math.min(420,gr.height-120)};}""")
    a=pg.screenshot(clip=box); pg.wait_for_timeout(delay); b=pg.screenshot(clip=box)
    ia=Image.open(io.BytesIO(a)).convert('RGB'); ib=Image.open(io.BytesIO(b)).convert('RGB')
    d=ImageChops.difference(ia,ib); mean=sum(ImageStat.Stat(d).mean)/3
    W,H=ia.width,ia.height
    F=ImageFont.truetype(FONT,15)
    board=Image.new('RGB',(W*3+24,H+40),(10,12,16));dd=ImageDraw.Draw(board)
    dd.text((8,9),label+' · 帧1 / 帧2 / 差分×5 · 平均像素差 %.2f'%mean,font=F,fill=(150,220,200))
    board.paste(ia,(0,34));board.paste(ib,(W+8,34))
    board.paste(d.point(lambda x:min(255,x*5)),(W*2+16,34))
    board.save(os.path.join(OUT,label+'.png'))
    return round(mean,2)

rep=[]; mote_reports=[]
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                          args=['--no-sandbox','--disable-dev-shm-usage'])
    for key,r,c,desc in COORDS:
        ok=restart(r,c)
        print('\n=== %s  r%d c%d  %s  服务=%s ==='%(key,r,c,desc,ok))
        if not ok: print('  服务未起，跳过');continue
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:150]))
        pg.add_init_script(INIT15)
        pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
        login(pg);setup(pg)
        d0=snap(pg,key+'_0_默认原版',desc+' / 默认');d0['jsErrors']=errs[:];rep.append(d0)
        apply(pg,'dark')
        d1=snap(pg,key+'_1_暗黑厚涂',desc+' / dark');d1['jsErrors']=errs[:];rep.append(d1)
        if 'B_' in key:
            ma=pg.evaluate(MOTE_AUDIT); ma['skin']='dark';ma['name']=key
            mote_reports.append(ma)
            dd=wave_or_mote_diff(pg,'W1_暗黑花海_粒子两帧差分',1200)
            print('  dark 粒子取证:',json.dumps(ma,ensure_ascii=False))
            print('  dark 粒子两帧平均像素差',dd)
        apply(pg,'pixel_a')
        d2=snap(pg,key+'_2_A档像素',desc+' / pixel_a');d2['jsErrors']=errs[:];rep.append(d2)
        if 'B_' in key:
            mb=pg.evaluate(MOTE_AUDIT); mb['skin']='pixel_a';mb['name']=key
            mote_reports.append(mb)
            de=wave_or_mote_diff(pg,'W2_像素花海_粒子两帧差分',1200)
            print('  pixel_a 粒子取证:',json.dumps(mb,ensure_ascii=False))
            print('  pixel_a 粒子两帧平均像素差',de)
        pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(500)
        pg.evaluate("()=>{if(typeof render==='function')render();}")
        pg.wait_for_timeout(250)
        d3=snap(pg,key+'_3_切回原版',desc+' / 切回');d3['jsErrors']=errs[:];rep.append(d3)
        pg.close()
        for d in (d0,d1,d2,d3):
            c2=d['counts']
            print('  %-22s skin=%-8s css=%6d 草甸%3d 花海%3d 山%3d 水%3d 粒子%3d 深处%3d JSerr=%d'%(
                d['name'].split('_',2)[-1][:22],str(d['skin']),d['activeCssBytes'],
                c2['meadow'],c2['orchid'],c2['mountain'],c2['water'],
                d['motes'],d['deep'],len(d['jsErrors'])))
    br.close()

# ── 单格放大板：草甸 / 花海 各 3 套（像素硬边 3×） ────────────────────
im=Image.open(os.path.join(HERE,'styles/pixel_a/qm_tiles_pixel.png')).convert('RGB')
groups=[('棕绿草甸（草量加倍）',35),('月兰花海（黑底浅蓝剪影）',38)]
F=ImageFont.truetype(FONT,20); FS=ImageFont.truetype(FONT,13)
BW,BH=192,192
board=Image.new('RGB',(BW*3+40,(BH+46)*2+20),(14,16,20));dd=ImageDraw.Draw(board)
for gi,(lab,start) in enumerate(groups):
    y=gi*(BH+46);dd.text((10,y+6),lab,font=F,fill=(160,220,200))
    for v in range(3):
        board.paste(im.crop(((start+v)*64,0,(start+v+1)*64,64)).resize((BW,BH),Image.NEAREST),
                    (20+v*BW,y+40))
    dd.text((10,y+BH+26),'变体 0 / 1 / 2',font=FS,fill=(120,140,135))
board.save(os.path.join(OUT,'M_草甸与花海_单格放大.png'))

# 六态主对照板
W,H=700,315
pairs=[]
for key,r,c,desc in COORDS:
    for sk in ['1_暗黑厚涂','2_A档像素']:
        pairs.append((key+'_'+sk,key.replace('_',' ')+' · '+('dark' if '1_' in sk else 'pixel_a')))
grid=Image.new('RGB',(W*2+18,(H+34)*3),(14,16,20));gd=ImageDraw.Draw(grid)
for i,(n,lab) in enumerate(pairs):
    p=os.path.join(OUT,n+'.png')
    if not os.path.exists(p):continue
    col=i%2;row=i//2;x=col*(W+18);y=row*(H+34)
    gd.text((x+8,y+7),lab,font=FS,fill=(160,220,200))
    grid.paste(Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS),(x,y+28))
grid.save(os.path.join(OUT,'Z_六态主对照板.png'))

open(os.path.join(OUT,'量测.json'),'w',encoding='utf-8').write(
    json.dumps({'states':rep,'motes':mote_reports},ensure_ascii=False,indent=2))
print('\n图已出到',OUT)
