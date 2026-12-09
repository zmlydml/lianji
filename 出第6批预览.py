# -*- coding: utf-8 -*-
"""第 6 批 · 小寨 20 名 · 真机比例预览（2026-12-08）
================================================================================
用户 20 名 == 分类表「小寨」20 名。青茅山归山（复用 22..24）、寨墙已做，
其余 18 名分 6 组：橙色阁楼建筑 13 / 寨门双开木门 / 擂台 / 悬赏榜 /
后山瀑布（蓝色水从上面流下来）/ 花酒传承山洞。

小寨功能格在大地图分三簇，单视口最多 13 个功能格；选 4 个视口：
  r 69 c101 簇1左 13 功能格 + 寨墙 34 + 青茅山 21
  r 89 c110 簇2   13 功能格 + 寨墙 34 + 青茅山 65（归山后变深棕山）
  r100 c 91 簇3    瀑布 + 花酒传承 2 格 + 青茅山 137
  r 69 c120 簇1右 11 功能格（镜像寨子，看另一套变体）

每坐标四态：默认原版 → dark → pixel_a → 切回原版，真机 2800×1260。
瀑布单独取证：::after 动画名 / 时长 / 两帧差分（证明水在流）。
服务按坐标停机→写原子快照→重启；runtime 临时替换，atexit 严格还原。
"""
import os, json, hashlib, atexit, sqlite3, subprocess, time, socket, io, math
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'runtime/server/client.html')
BASE = os.path.join(HERE, 'styles/base/client.html')
DB = os.path.join(HERE, 'runtime/server/data/qingmao.db')
SNAP = DB + '.snapshot.json'
OUT = os.path.join(HERE, '预览/第6批_小寨')
os.makedirs(OUT, exist_ok=True)
LOG = '/tmp/qm8820_batch6.log'
FONT = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'

_o = open(T,'rb').read(); _m = hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('\n✓ runtime 已还原 md5', _m[:12])
atexit.register(_restore)
open(T,'w',encoding='utf-8').write(open(BASE,encoding='utf-8').read())

COORDS = [
    ('A_簇1左',  69, 101, '建筑群 + 寨门 + 寨墙 + 青茅山'),
    ('B_簇2',    89, 110, '建筑群 + 大面积青茅山（归山）'),
    ('C_簇3',   100,  91, '后山瀑布 + 花酒传承 + 大片青茅山'),
    ('D_簇1右',  69, 120, '镜像寨子（另一套变体）'),
]

def port_ok():
    s=socket.socket(); s.settimeout(.4)
    try: s.connect(('127.0.0.1',8820)); return True
    except Exception: return False
    finally: s.close()

_srv=None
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
  var c={mountain:0,water:0,road:0,bone:0,meadow:0,orchid:0,
         blackthorn:0,wildpine:0,bamboo_moon:0,thorn:0,
         building:0,gate:0,arena:0,board:0,waterfall:0,cave:0,
         other:0,wall:0,qingmao:0,motes:0,deep:0,sp:0,anim:0};
  a.forEach(function(e){
    var k=e.dataset.qmArt||'other'; c[k]=(c[k]||0)+1;
    var nm=e.dataset.qmTile||'';
    if(nm==='寨墙')c.wall++;
    if(nm==='青茅山')c.qingmao++;
    if(e.style.getPropertyValue('--qm-sp')!=='')c.sp++;
    if(e.dataset.qmDeep==='1')c.deep++;
    c.motes+=e.querySelectorAll('.qm-mote').length;
    var af=getComputedStyle(e,'::after');
    if(af&&af.animationName&&af.animationName!=='none')c.anim++;
  });
  var t=a[0],b=t?t.getBoundingClientRect():null,gr=g.getBoundingClientRect();
  var st=document.getElementById('qmTileArtActive');
  return {skin:R.getAttribute('data-qm-tile-art-style'),
    onAttr:R.getAttribute('data-qm-tile-art'),
    api:window.QM_TILE_ART?window.QM_TILE_ART.VERSION:null,
    activeStyleTags:document.querySelectorAll('style#qmTileArtActive').length,
    activeCssBytes:st?st.textContent.length:0,
    counts:c,
    tileW:b?+b.width.toFixed(2):0,tileH:b?+b.height.toFixed(2):0,
    gap:getComputedStyle(g).gap,gridW:+gr.width.toFixed(1),
    miniTop:(function(){var q=document.getElementById('miniWrap');
      return q?+q.getBoundingClientRect().top.toFixed(1):-1;})()};
}"""

FALL_AUDIT = """()=>{
  var g=document.getElementById('mapGrid');
  var t=[].slice.call(g.querySelectorAll('.tile[data-qm-art="waterfall"]'));
  var out=[];
  t.forEach(function(e){
    var a=getComputedStyle(e,'::after'),s=getComputedStyle(e);
    out.push({title:e.getAttribute('title'),anim:a.animationName,
      dur:a.animationDuration,bgImg:a.backgroundImage.slice(0,42),
      bgSize:a.backgroundSize,posY:a.backgroundPositionY,
      tileBorder:s.borderColor,var:e.dataset.qmVar});
  });
  return {fallTiles:t.length,items:out};
}"""

def login(pg):
    for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                  ('#code','TEST-ONLY'),('#nick','第6批'),('#pass','test1234')]:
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

def fall_diff(pg, label, delay=320):
    """瀑布格局部两帧差分：裁瀑布格本身（64×64）+ 周边，放大 6× 看水流。"""
    box=pg.evaluate("""()=>{
      var e=document.querySelector('#mapGrid .tile[data-qm-art="waterfall"]');
      if(!e)return null;var r=e.getBoundingClientRect();
      return {x:Math.max(0,r.left-24),y:Math.max(0,r.top-24),
              width:r.width+48,height:r.height+48};}""")
    if not box: return None
    a=pg.screenshot(clip=box);pg.wait_for_timeout(delay);b=pg.screenshot(clip=box)
    ia=Image.open(io.BytesIO(a)).convert('RGB');ib=Image.open(io.BytesIO(b)).convert('RGB')
    d=ImageChops.difference(ia,ib);mean=sum(ImageStat.Stat(d).mean)/3
    Z=6;W,H=ia.width*Z,ia.height*Z
    F=ImageFont.truetype(FONT,15)
    board=Image.new('RGB',(W*3+24,H+40),(10,12,16));dd=ImageDraw.Draw(board)
    dd.text((8,9),label+' · 帧1 / 帧2 / 差分×5 · 平均像素差 %.2f'%mean,
            font=F,fill=(150,220,200))
    board.paste(ia.resize((W,H),Image.NEAREST),(0,34))
    board.paste(ib.resize((W,H),Image.NEAREST),(W+8,34))
    board.paste(d.point(lambda x:min(255,x*5)).resize((W,H),Image.NEAREST),(W*2+16,34))
    board.save(os.path.join(OUT,label+'.png'))
    return round(mean,2)

rep=[];fall_reports=[]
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
        if 'C_' in key:
            fa=pg.evaluate(FALL_AUDIT);fa['skin']='dark';fa['name']=key
            fall_reports.append(fa)
            print('  dark 瀑布取证:',json.dumps(fa,ensure_ascii=False))
            print('  dark 瀑布两帧平均像素差',fall_diff(pg,'W1_暗黑瀑布_流水两帧差分'))
        apply(pg,'pixel_a')
        d2=snap(pg,key+'_2_A档像素',desc+' / pixel_a');d2['jsErrors']=errs[:];rep.append(d2)
        if 'C_' in key:
            fb=pg.evaluate(FALL_AUDIT);fb['skin']='pixel_a';fb['name']=key
            fall_reports.append(fb)
            print('  pixel 瀑布取证:',json.dumps(fb,ensure_ascii=False))
            print('  pixel 瀑布两帧平均像素差',fall_diff(pg,'W2_像素瀑布_流水两帧差分'))
        pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(500)
        pg.evaluate("()=>{if(typeof render==='function')render();}")
        pg.wait_for_timeout(250)
        d3=snap(pg,key+'_3_切回原版',desc+' / 切回');d3['jsErrors']=errs[:];rep.append(d3)
        pg.close()
        for d in (d0,d1,d2,d3):
            cc=d['counts']
            print('  %-18s skin=%-8s css=%6d 山%3d 阁%2d 门%2d 台%2d 榜%2d 瀑%2d 洞%2d 墙%3d 青茅山%3d JSerr=%d'%(
                d['name'].split('_',2)[-1][:18],str(d['skin']),d['activeCssBytes'],
                cc['mountain'],cc['building'],cc['gate'],cc['arena'],cc['board'],
                cc['waterfall'],cc['cave'],cc['wall'],cc['qingmao'],len(d['jsErrors'])))
    br.close()

# ── 单格放大板：6 组（瀑布单独 4 帧）────────────────────────────────
im=Image.open(os.path.join(HERE,'styles/pixel_a/qm_tiles_pixel.png')).convert('RGB')
groups=[('橙色阁楼 · 13 个建筑功能格',53,3),
        ('寨门 · 双开木门',56,3),('演武广场 · 擂台剪影',59,3),
        ('悬赏榜 · 悬赏榜剪影',62,3),('后山瀑布 · 蓝色流水 4 帧',65,4),
        ('花酒传承 · 山洞剪影（橙色）',69,3)]
F=ImageFont.truetype(FONT,19);FS=ImageFont.truetype(FONT,12)
BW,BH=168,168
board=Image.new('RGB',(BW*4+50,(BH+42)*6+20),(14,16,20));dd=ImageDraw.Draw(board)
for gi,(lab,start,n) in enumerate(groups):
    y=gi*(BH+42);dd.text((10,y+5),lab,font=F,fill=(160,220,200))
    for v in range(n):
        board.paste(im.crop(((start+v)*64,0,(start+v+1)*64,64)).resize((BW,BH),Image.NEAREST),
                    (20+v*BW,y+36))
    dd.text((10,y+BH+22),('帧 0 / 1 / 2 / 3' if n==4 else '变体 0 / 1 / 2'),
            font=FS,fill=(120,140,135))
board.save(os.path.join(OUT,'M_小寨六组_单格放大.png'))

# 八态主对照板
W,H=700,315
pairs=[]
for key,r,c,desc in COORDS:
    for sk in ['1_暗黑厚涂','2_A档像素']:
        pairs.append((key+'_'+sk,key.replace('_',' ')+' · '+('dark' if '1_' in sk else 'pixel_a')))
grid=Image.new('RGB',(W*2+18,(H+34)*4),(14,16,20));gd=ImageDraw.Draw(grid)
for i,(n,lab) in enumerate(pairs):
    p=os.path.join(OUT,n+'.png')
    if not os.path.exists(p):continue
    col=i%2;row=i//2;x=col*(W+18);y=row*(H+34)
    gd.text((x+8,y+7),lab,font=FS,fill=(160,220,200))
    grid.paste(Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS),(x,y+28))
grid.save(os.path.join(OUT,'Z_八态主对照板.png'))

open(os.path.join(OUT,'量测.json'),'w',encoding='utf-8').write(
    json.dumps({'states':rep,'fall':fall_reports},ensure_ascii=False,indent=2))
print('\n图已出到',OUT)
