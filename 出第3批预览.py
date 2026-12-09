# -*- coding: utf-8 -*-
"""第 3 批 · 深棕山 / 黄棕路 / 灰白白骨原 · 真机比例预览（2026-12-08）
================================================================================
用户：「山的色系不要绿色，改成深棕色，然后做路和白骨原，现在的需要细分，
       路要主要是黄棕色，有石子点缀，白骨原配色灰白，做一些白骨或骷髅点缀」

四个 15×15 视口坐标（大地图实测格数）：
  r80 c57  山 56 / 水 55            → 深棕连绵山峦 + 蓝色波浪
  r47 c108 白骨原 65 / 水 46        → 灰白白骨/骷髅
  r70 c110 路 46                    → 黄棕土路 + 冷灰石子
  r52 c111 山 50 / 水 38 / 骨 37   → 三类同屏综合

每坐标出 dark / pixel_a 两张真机 2800×1260（viewport 1400×630 + DPR=2），
并验证默认原版 / 切回原版零残留。服务按坐标停机→改存档→重启，确保读新坐标。
runtime 临时替换，atexit 严格还原暗黑定稿 df853467…
"""
import os, json, hashlib, atexit, sqlite3, subprocess, time, socket, sys, io
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'runtime/server/client.html')
BASE = os.path.join(HERE, 'styles/base/client.html')
DB = os.path.join(HERE, 'runtime/server/data/qingmao.db')
OUT = os.path.join(HERE, '预览/第3批_山路白骨原')
os.makedirs(OUT, exist_ok=True)
LOG = '/tmp/qm8820_batch3.log'
FONT = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'

_o = open(T,'rb').read(); _m = hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('\n✓ runtime 已还原 md5', _m[:12])
atexit.register(_restore)
open(T,'w',encoding='utf-8').write(open(BASE,encoding='utf-8').read())

COORDS = [
    ('A_山水_深棕', 80, 57, '深棕连绵山峦 + 蓝色波浪'),
    ('B_白骨原_灰白', 47, 108, '灰白白骨原 + 骷髅/长骨'),
    ('C_路_黄棕', 70, 110, '黄棕土路 + 冷灰石子'),
    ('D_综合_山骨水', 52, 111, '深棕山 / 灰白骨 / 蓝水 同屏'),
]

def port_ok():
    s=socket.socket(); s.settimeout(.4)
    try: s.connect(('127.0.0.1',8820)); return True
    except Exception: return False
    finally: s.close()

SNAP = DB + '.snapshot.json'
_srv = None

def _set_pos(r,c):
    """把预览玩家挪到 (r,c) 并强制进入 world。
    ⚠ 服务端的 SQLite 文件曾被强杀弄成 malformed，会自动回退到
      「内存 SQLite + 原子快照」。因此**必须同时改 DB 与快照**，
      且只在服务完全停止时写，否则内存态会反过来覆盖快照。"""
    want = dict(mapR=r, mapC=c, phase='world')
    # 1) DB（若可用）
    try:
        con=sqlite3.connect(DB,timeout=10)
        row=con.execute("select snapshot from players where account_id='v018_preview'").fetchone()
        s=json.loads(row[0]); s.update(want)
        con.execute("update players set snapshot=? where account_id='v018_preview'",
                    (json.dumps(s,ensure_ascii=False),))
        con.commit(); con.close()
        db_ok=True
    except Exception as e:
        db_ok=False
    # 2) 原子快照（服务回退模式实际读这个）
    snap_ok=False
    if os.path.exists(SNAP):
        try:
            d=json.load(open(SNAP,encoding='utf-8'))
            for p in d.get('players',[]):
                if p.get('account_id')=='v018_preview':
                    s=json.loads(p['snapshot']); s.update(want)
                    p['snapshot']=json.dumps(s,ensure_ascii=False)
                    snap_ok=True
            open(SNAP,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False))
        except Exception as e:
            print('  改快照失败:',e)
    return db_ok,snap_ok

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
    db_ok,snap_ok = _set_pos(r,c)
    print('  坐标写入 db=%s snap=%s'%(db_ok,snap_ok))
    lf=open(LOG,'ab')
    _srv=subprocess.Popen(['env','PORT=8820','node','runtime/server/index.js'],
                          cwd=HERE,stdout=lf,stderr=lf,
                          start_new_session=True)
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
  var c={mountain:0,water:0,road:0,bone:0,other:0},anim=0,sp=0;
  var bgSample={road:'',bone:'',mountain:''};
  a.forEach(function(e){
    var k=e.dataset.qmArt||'other';
    c[k]=(c[k]||0)+1;
    if(e.style.getPropertyValue('--qm-sp')!=='')sp++;
    var af=getComputedStyle(e,'::after');
    if(af&&af.animationName&&af.animationName!=='none')anim++;
    if(k in bgSample && !bgSample[k])bgSample[k]=getComputedStyle(e).backgroundImage.slice(0,80);
  });
  var t=a[0],b=t?t.getBoundingClientRect():null,gr=g.getBoundingClientRect();
  var st=document.getElementById('qmTileArtActive');
  var au=window.QM_TILE_ART?window.QM_TILE_ART.audit():{};
  return {
    skin:R.getAttribute('data-qm-tile-art-style'),
    onAttr:R.getAttribute('data-qm-tile-art'),
    api:window.QM_TILE_ART?window.QM_TILE_ART.VERSION:null,
    activeStyleTags:document.querySelectorAll('style#qmTileArtActive').length,
    activeCssBytes:st?st.textContent.length:0,
    counts:c, animatedWater:anim, spCount:sp, bgSample:bgSample,
    audit:au,
    tileW:b?+b.width.toFixed(2):0,tileH:b?+b.height.toFixed(2):0,
    gap:getComputedStyle(g).gap,gridW:+gr.width.toFixed(1),
    miniTop:(function(){var q=document.getElementById('miniWrap');
      return q?+q.getBoundingClientRect().top.toFixed(1):-1;})()
  };
}"""

def login(pg):
    for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                  ('#code','TEST-ONLY'),('#nick','第3批'),('#pass','test1234')]:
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
    pg.wait_for_timeout(650)
    pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(300)

def snap(pg, name, tag):
    d=pg.evaluate(MEASURE); d['name']=name; d['tag']=tag
    pg.screenshot(path=os.path.join(OUT,name+'.png'))
    return d

rep=[]
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                          args=['--no-sandbox','--disable-dev-shm-usage'])
    for key,r,c,desc in COORDS:
        ok=restart(r,c)
        print('\n=== %s  r%d c%d  %s  服务=%s ==='%(key,r,c,desc,ok))
        if not ok:
            print('  服务未起，跳过'); continue
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:150]))
        pg.add_init_script(INIT15)
        pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
        login(pg);setup(pg)
        d0=snap(pg,key+'_0_默认原版',desc+' / 默认');d0['jsErrors']=errs[:];rep.append(d0)
        apply(pg,'dark')
        d1=snap(pg,key+'_1_暗黑厚涂',desc+' / dark');d1['jsErrors']=errs[:];rep.append(d1)
        apply(pg,'pixel_a')
        d2=snap(pg,key+'_2_A档像素',desc+' / pixel_a');d2['jsErrors']=errs[:];rep.append(d2)
        pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(500)
        pg.evaluate("()=>{if(typeof render==='function')render();}")
        pg.wait_for_timeout(250)
        d3=snap(pg,key+'_3_切回原版',desc+' / 切回');d3['jsErrors']=errs[:];rep.append(d3)
        pg.close()
        for d in (d0,d1,d2,d3):
            c2=d['counts']
            print('  %-24s skin=%-8s css=%6d 山%3d 水%3d 路%3d 骨%3d 动效%3d sp%3d JSerr=%d'%(
                d['name'].split('_',2)[-1][:24],str(d['skin']),d['activeCssBytes'],
                c2['mountain'],c2['water'],c2['road'],c2['bone'],
                d['animatedWater'],d['spCount'],len(d['jsErrors'])))
    br.close()

# ── 单格放大板：山 / 水首帧 / 路 / 骨 各 3 套（像素硬边 3×） ───────────
im=Image.open(os.path.join(HERE,'styles/pixel_a/qm_tiles_pixel.png')).convert('RGB')
groups=[('深棕连绵山峦',22),('蓝色波浪（首帧）',25),('黄棕土路+石子',29),('灰白白骨原',32)]
F=ImageFont.truetype(FONT,20); FS=ImageFont.truetype(FONT,13)
BW,BH=192,192
board=Image.new('RGB',(BW*3+40,(BH+46)*4+20),(14,16,20))
dd=ImageDraw.Draw(board)
for gi,(lab,start) in enumerate(groups):
    y=gi*(BH+46)
    dd.text((10,y+6),lab,font=F,fill=(160,220,200))
    for v in range(3):
        t=im.crop(((start+v)*64,0,(start+v+1)*64,64)).resize((BW,BH),Image.NEAREST)
        board.paste(t,(20+v*BW,y+40))
    dd.text((10,y+BH+26),'变体 0 / 1 / 2',font=FS,fill=(120,140,135))
board.save(os.path.join(OUT,'M_四类新贴图_单格放大.png'))

# ── 八态主对照板（4 坐标 × 2 皮肤，2 列 × 4 行，每格 700×315） ──────────
W,H=700,315
pairs=[]
for key,r,c,desc in COORDS:
    for sk,tag in [('1_暗黑厚涂','dark'),('2_A档像素','pixel_a')]:
        n=key+'_'+sk+'_2800x1260'
        # 实际文件名不带 _2800x1260 后缀
        n=key+'_'+sk
        pairs.append((n,key.replace('_',' ')+' · '+tag))
grid=Image.new('RGB',(W*2+18,(H+34)*4),(14,16,20));gd=ImageDraw.Draw(grid)
for i,(n,lab) in enumerate(pairs):
    p=os.path.join(OUT,n+'.png')
    if not os.path.exists(p): continue
    col=i%2;row=i//2;x=col*(W+18);y=row*(H+34)
    gd.text((x+8,y+7),lab,font=FS,fill=(160,220,200))
    grid.paste(Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS),(x,y+28))
grid.save(os.path.join(OUT,'Z_八态主对照板.png'))

open(os.path.join(OUT,'量测.json'),'w',encoding='utf-8').write(
    json.dumps(rep,ensure_ascii=False,indent=2))
print('\n图已出到',OUT)
