# -*- coding: utf-8 -*-
"""铁家城 15×15 替换 · 预览图（2026-12-08）
================================================================================
出三类图：
  ① 全城 15×15 色块图（冷铁灰 / 黑石 / 金铜，镇魔塔金铜描边，纵向结构标注）
  ② 大地图局部新旧对照（原 212 格椭圆 → 新 15×15 / 矩形外 14 格残留已清 /
     碧龙江在城北不穿城 / 周边区域距离）
  ③ 真机 15×15 四态（默认 / dark / pixel_a / 切回）
另做布局说明里的 BFS 自检（可通行格 / 孤岛）。
"""
import os,json,csv,collections,hashlib,atexit,sqlite3,subprocess,time,socket
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright

ROOT=os.path.dirname(os.path.abspath(__file__))
DOC=os.path.join(ROOT,'runtime','铁家城15_资料')
OUT=os.path.join(ROOT,'预览','铁家城15替换');os.makedirs(OUT,exist_ok=True)
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
R0,C0,R1,C1=106,145,120,159
SNAP=os.path.join(ROOT,'存档','铁家城替换前_关键文件','大地图.json')

def M(n,cast=str):
    with open(os.path.join(DOC,n),encoding='utf-8-sig') as f:
        return [[cast(x.strip()) for x in r] for r in csv.reader(f) if r]
CODE=M('铁家城15_地图_代号版.csv');PIX=M('铁家城15_地图_像素索引.csv',int)
ZH=M('铁家城15_地图_中文版.csv')
F=lambda s:ImageFont.truetype(FONT,s)

# ── 冷铁灰 / 黑石 / 金铜 配色（不套商家城暖色商贸风） ──────────────────
BASE={'W':(40,46,54),'G':(198,158,82),'S':(118,126,136),'s':(96,104,114),
      'r':(78,86,98),'R':(60,64,72),'U':(56,62,72),'Z':(68,92,118),
      'k':(88,100,116),'g':(70,92,80),'L':(54,86,68),'X':(50,48,46),
      'e':(138,114,72),'t':(124,102,70),'.':(94,90,78)}
# 纵向结构：r1 北墙 / r2-6 山顶核心 / r7 内墙 / r8-13 山腰外城 / r14 南墙 / r15 城外
BAND=[('北墙',0,0,(40,46,54)),('山顶核心',1,5,(58,68,82)),
      ('内城墙',6,6,(40,46,54)),('山腰外城',7,12,(76,82,94)),
      ('南墙',13,13,(40,46,54)),('城外山道',14,14,(86,94,80))]
def band_of(i):
    for nm,a,b,col in BAND:
        if a<=i<=b:return nm,col
    return '',(60,60,60)
def tile_color(i,j):
    code=CODE[i][j];pid=PIX[i][j]
    if code in BASE:return BASE[code]
    nm,col=band_of(i)
    k=(pid//100)%4 if pid>=100 else 0
    f=[1.0,.84,1.14,.70][k]
    return tuple(min(255,max(0,int(x*f))) for x in col)

# ── ① 全城 15×15 色块图 ─────────────────────────────────────────────────
def full_city():
    Z=34;LX,TY=104,64;GW=15*Z;GH=15*Z;RW=326
    W,H=LX+GW+RW+24,TY+GH+104
    im=Image.new('RGB',(W,H),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(23);fS=F(14);fX=F(10);fN=F(9)
    d.text((20,12),'铁家城 · 15×15 山城 · 已放入大地图 r106..120 / c145..159',font=fT,fill=(214,222,232))
    d.text((20,37),'冷铁灰 / 黑石 / 金铜 · 从南门上山 · 15 建筑 73 格 · 两道门洞刻意错开',
           font=fS,fill=(150,170,186))
    for j in range(15):
        d.text((LX+j*Z+11,TY-20),str(j+1),font=fX,fill=(120,138,150))
    for nm,a,b,col in BAND:
        y0=TY+a*Z;y1=TY+(b+1)*Z
        d.rectangle([14,y0,96,y1-2],fill=tuple(int(x*.42) for x in col))
        if b>a:
            d.text((18,(y0+y1)//2-8),nm,font=fS,fill=(224,232,240))
            d.text((18,(y0+y1)//2+10),'r%d–%d'%(a+1,b+1),font=fN,fill=(150,170,186))
        else:
            # 单行带（北墙 / 内墙 / 南墙 / 城外）只有一格高，只放名称避免重叠
            d.text((18,(y0+y1)//2-8),nm,font=fN,fill=(224,232,240))
    tower=[]
    for i in range(15):
        y=TY+i*Z
        d.text((LX-26,y+10),str(i+1),font=fX,fill=(120,138,150))
        for j in range(15):
            x=LX+j*Z;code=CODE[i][j];col=tile_color(i,j)
            d.rectangle([x,y,x+Z-1,y+Z-1],fill=col)
            if code.startswith('b'):
                d.rectangle([x+2,y+2,x+Z-3,y+Z-3],outline=(30,34,40),width=1)
                d.text((x+5,y+8),str(PIX[i][j]%100),font=fN,fill=(232,238,244))
                if ZH[i][j].startswith('镇魔塔'):tower.append((x,y))
            elif code in ('G','S','X','.','W'):
                lab={'G':'门','S':'·','X':'▲','.':'·','W':''}[code]
                if lab:d.text((x+10,y+9),lab,font=fX,
                              fill=(240,206,120) if code=='G' else (180,190,198))
            d.rectangle([x,y,x+Z-1,y+Z-1],outline=(24,28,34),width=1)
    # 镇魔塔 3×3 金铜描边（布局说明要求）
    if tower:
        xs=[p[0] for p in tower];ys=[p[1] for p in tower]
        d.rectangle([min(xs)-3,min(ys)-3,max(xs)+Z+2,max(ys)+Z+2],
                    outline=(230,190,96),width=3)
        d.text((min(xs),min(ys)-20),'镇魔塔 3×3',font=fX,fill=(230,190,96))
    # 门洞标记
    for i,cols,lab in [(6,(9,11),'内墙门洞 c9–11'),(13,(7,9),'南门 c7–9')]:
        x0=LX+(cols[0]-1)*Z;x1=LX+cols[1]*Z;y=TY+i*Z
        d.line([x0,y-4,x1,y-4],fill=(240,206,120),width=2)
        d.text((x0,y-20),lab,font=fX,fill=(240,206,120))
    d.rectangle([LX,TY,LX+GW-1,TY+GH-1],outline=(206,220,236),width=2)
    # 右侧图例
    RX=LX+GW+22;y=TY
    d.text((RX,y),'纵向结构',font=fS,fill=(214,222,232));y+=24
    for nm,a,b,col in BAND:
        d.rectangle([RX,y,RX+16,y+14],fill=col)
        d.text((RX+22,y-1),'%s  r%d–%d'%(nm,a+1,b+1),font=fX,fill=(188,200,212));y+=19
    y+=10
    d.text((RX,y),'基础格（15 种）',font=fS,fill=(214,222,232));y+=22
    for code,lab in [('W','黑石城墙'),('G','城门'),('S','石路'),('s','石阶'),
                     ('r','石屋铁楼'),('R','破败石屋'),('U','高墙深院'),('Z','阵法光幕'),
                     ('k','巡逻队'),('g','山岩绿化'),('L','铁松林'),('X','山体'),
                     ('e','街边小摊'),('t','商队棚户'),('.','城外山道')]:
        d.rectangle([RX,y,RX+16,y+14],fill=BASE[code])
        d.text((RX+22,y-1),'%s  %s'%(code,lab),font=fX,fill=(176,190,202));y+=17
    y+=8
    d.text((RX,y),'建筑格：底色=所属纵带',font=fX,fill=(150,170,186));y+=15
    d.text((RX,y),'格内数字=该建筑格序',font=fX,fill=(150,170,186));y+=15
    d.text((RX,y),'73 格 / 15 建筑 / 6 种尺寸',font=fX,fill=(150,170,186));y+=18
    d.text((RX,y),'金铜框 = 镇魔塔（山巅）',font=fX,fill=(230,190,96))
    d.text((LX,TY+GH+16),'中心对齐原铁家万程山 (113,152) · 原 212 格椭圆已全部删除 · 碧龙江在城北不穿城',
           font=fS,fill=(150,198,190))
    im.save(os.path.join(OUT,'1_铁家城15_全城预览.png'))
    print('① 全城预览',im.size,' 镇魔塔格',len(tower))

# ── BFS 自检 ─────────────────────────────────────────────────────────────
def bfs_check():
    BLOCK={'W','X','Z','U'}
    ok=lambda i,j:0<=i<15 and 0<=j<15 and CODE[i][j] not in BLOCK
    # 南门外石路：最后一行中轴 S 格
    starts=[(14,j) for j in range(15) if CODE[14][j] in ('S','.')]
    seen=set();st=list(starts);seen.update(starts)
    while st:
        i,j=st.pop()
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
            q=(i+di,j+dj)
            if ok(*q) and q not in seen:seen.add(q);st.append(q)
    passable=sum(1 for i in range(15) for j in range(15) if ok(i,j))
    islands=passable-len(seen)
    print('BFS 自检: 可通行 %d 格 / 从南门可达 %d 格 / 孤岛 %d 格'%(passable,len(seen),islands))
    print('  （布局说明称 152 格、孤岛 0；本自检按 非W/X/Z/U 定义阻挡，口径不同数字会差）')
    return {'可通行定义':'非 W黑石城墙 / X山体 / Z阵法光幕 / U高墙深院',
            '可通行格数':passable,'南门可达':len(seen),'孤岛':islands}

# ── ② 大地图局部新旧对照 ────────────────────────────────────────────────
def terrain_color(n):
    if n in ('铁家·万程山','铁家·万程山·深处'):return (176,120,58)
    if '龙江' in n:return (44,104,148)
    if n=='草地':return (34,52,42)
    if n in ('竹林','竹林深处'):return (52,96,58)
    if n=='山岩':return (78,74,66)
    if n in ('黑石城墙','城门','山体','阵法光幕'):return (78,86,98)
    if n=='石路':return (150,158,168)
    if n in ('石阶','石屋铁楼','巡逻队','高墙深院'):return (96,104,116)
    if n in ('铁松林','山岩绿化'):return (62,102,74)
    if n in ('商队棚户','城外山道','街边小摊'):return (124,108,78)
    if n.startswith(('镇魔塔','家主阁','铁家十三堂','巡守营','看守司','金道商铺','蛊虫商铺',
                     '治疗蛊师庐','缉魔榜','内务堂','演武场','铁匠铺','酒肆','客栈','杂货商铺')):
        return (118,134,154)
    if '深处' in n:return (104,82,58)
    return (58,64,58)
def context():
    before=json.load(open(SNAP,encoding='utf-8'))['grid']
    after=json.load(open(os.path.join(ROOT,'runtime','大地图.json'),encoding='utf-8'))['grid']
    r0,r1,c0,c1=98,128,134,170;Z=11
    pw,ph=(c1-c0+1)*Z,(r1-r0+1)*Z
    TW=62;BH=118
    im=Image.new('RGB',(pw*2+36+TW,ph+TW+BH),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(21);fS=F(13);fX=F(10)
    d.text((16,10),'铁家城替换 · 大地图局部对照（r98..128 / c134..170）',font=fT,fill=(214,222,232))
    for k,(title,G) in enumerate([('改动前：212 格椭圆 铁家·万程山',before),
                                  ('改动后：15×15 山城（225 格）',after)]):
        ox=TW+k*(pw+18)
        for r in range(r0,r1+1):
            for c in range(c0,c1+1):
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.rectangle([x,y,x+Z-1,y+Z-1],fill=terrain_color(G[r][c]))
        d.text((ox,34),title,font=fS,fill=(214,226,238))   # 画在色块之后，不被覆盖
        for r in range(r0,r1+1,6):d.text((2,TW+(r-r0)*Z-5),'r%d'%r,font=fX,fill=(110,126,138))
        for c in range(c0,c1+1,8):d.text((ox+(c-c0)*Z,TW+ph+3),'c%d'%c,font=fX,fill=(110,126,138))
        if k==0:
            d.ellipse([ox+(152-7.67-c0)*Z,TW+(113-8.76-r0)*Z,
                       ox+(152+7.67-c0)*Z,TW+(113+8.76-r0)*Z],outline=(240,150,70),width=2)
            d.text((ox+(152+8-c0)*Z,TW+(113-10-r0)*Z-14),'原椭圆 212 格',font=fX,fill=(240,150,70))
            # 左右溢出的 14 格
            for r,c in [(r,144) for r in range(110,117)]+[(r,160) for r in range(110,117)]:
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.rectangle([x+1,y+1,x+Z-2,y+Z-2],outline=(250,90,90),width=2)
            d.text((ox+(144-c0)*Z-14,TW+(109-r0)*Z-14),'红框=矩形外 14 格残留',font=fX,fill=(250,110,110))
        else:
            x0=ox+(C0-c0)*Z;y0=TW+(R0-r0)*Z;x1=ox+(C1+1-c0)*Z;y1=TW+(R1+1-r0)*Z
            d.rectangle([x0,y0,x1,y1],outline=(214,226,240),width=3)
            d.text((x0,y0-17),'新铁家城 15×15',font=fX,fill=(214,226,240))
            d.rectangle([x0-Z*2,y0-Z*2,x1+Z*2,y1+Z*2],outline=(90,130,100),width=1)
            # 原残留位置现在是草地
            for r,c in [(r,144) for r in range(110,117)]+[(r,160) for r in range(110,117)]:
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.rectangle([x+1,y+1,x+Z-2,y+Z-2],outline=(120,190,130),width=1)
            d.text((ox+(144-c0)*Z-14,TW+(109-r0)*Z-14),'已清 → 草地',font=fX,fill=(150,220,160))
            # 周边区域标注
            for name,r,c,dist in [('百兽山',133,132,None),('猴群石林',113,133,None),
                                  ('狮子岭',92,151,None),('铁鳞坡',117,113,None)]:
                if not(r0<=r<=r1 and c0<=c<=c1):continue
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.text((x-14,y-20),name,font=fX,fill=(250,190,140))
            d.text((ox+(140-c0)*Z,TW+(102-r0)*Z-16),'碧龙江（城北，不穿城）',font=fX,fill=(120,210,250))
    yb=TW+ph+26
    d.text((16,yb),'图例：',font=fS,fill=(214,222,232))
    for i,(lab,col) in enumerate([('草地',(34,52,42)),('碧龙江',(44,104,148)),
            ('原铁家椭圆',(176,120,58)),('新山城建筑',(118,134,154)),
            ('黑石城墙',(78,86,98)),('石路',(150,158,168))]):
        x=68+i*146
        d.rectangle([x,yb,x+14,yb+12],fill=col);d.text((x+18,yb-1),lab,font=fX,fill=(190,202,214))
    d.text((16,yb+22),'白框=新 15×15 矩形  橙虚线椭圆=原 212 格  红框=矩形外 14 格残留（改后已清成草地）  绿细框=城外 2 圈缓冲带',
           font=fS,fill=(150,198,190))
    d.text((16,yb+42),'碧龙江在城北 3~5 行外斜带，15×15 内 0 格江、0 桥、0 浅滩 → 本轮不改道，江组件数 3 不变',
           font=fS,fill=(150,198,190))
    im.save(os.path.join(OUT,'2_大地图新旧对照.png'))
    print('② 新旧对照',im.size)

# ── ③ 真机 15×15 四态 ───────────────────────────────────────────────────
T=os.path.join(ROOT,'runtime','server','client.html');BASE_HTML=os.path.join(ROOT,'styles','base','client.html')
DB=os.path.join(ROOT,'runtime','server','data','qingmao.db');SNAPDB=DB+'.snapshot.json'
_o=open(T,'rb').read();_m=hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('✓ runtime 已还原 md5',_m[:12])
atexit.register(_restore)
open(T,'w',encoding='utf-8').write(open(BASE_HTML,encoding='utf-8').read())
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
    lf=open('/tmp/qm8820_tie15.log','ab')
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
DOM="""()=>{
 var a=[].slice.call(document.querySelectorAll('#mapGrid .tile')),names={},arts={};
 a.forEach(function(e){var t=e.getAttribute('title')||'';
   var m=t.match(/^r(\\d+)c(\\d+)\\s+(.+?)(?:\\s*｜.*)?$/);
   if(m)names[m[1]+','+m[2]]=m[3];
   var k=e.dataset.qmArt||'other';arts[k]=(arts[k]||0)+1;});
 return {n:a.length,names:names,arts:arts,
  skin:document.documentElement.getAttribute('data-qm-tile-art-style'),
  css:(document.getElementById('qmTileArtActive')||{}).textContent?.length||0};}"""
# 新城 88 个格名
CITY_NAMES=set(x for r in ZH for x in r)

def real_machine():
    rep={'bfs':bfs_check()}
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.add_init_script(INIT15)
        assert restart(113,152),'服务未起'
        pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
        for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                      ('#code','TEST-ONLY'),('#nick','铁家城15'),('#pass','test1234')]:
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
        city=[(k,v) for k,v in d0['names'].items() if v in CITY_NAMES]
        other=[(k,v) for k,v in d0['names'].items() if v not in CITY_NAMES]
        print('  视口格数',d0['n'],' 新城格名',len(city),' 非新城格名',len(other),other[:6])
        print('  抽样:',list(d0['names'].items())[:5])
        # 逐格核对：视口 r106..120 c145..159 应恰好等于中文版矩阵
        expect={(R0+i,C0+j):ZH[i][j] for i in range(15) for j in range(15)}
        got={}
        for k,v in d0['names'].items():
            r,c=map(int,k.split(','));got[(r,c)]=v
        mismatch=[(k,expect[k],got.get(k)) for k in expect if got.get(k)!=expect[k]]
        print('  逐格核对 225 格：不一致',len(mismatch),'格',mismatch[:4])
        rep['默认原版']={'格数':d0['n'],'css':d0['css'],'skin':d0['skin'],
                        '新城格名数':len(city),'逐格不一致':len(mismatch),
                        '抽样':dict(list(d0['names'].items())[:8])}
        pg.screenshot(path=os.path.join(OUT,'3_真机_0_默认原版.png'))
        for skin,lab in [('dark','1_暗黑厚涂'),('pixel_a','2_A档像素')]:
            pg.evaluate("s=>QM_TILE_ART.apply(s)",skin);pg.wait_for_timeout(750)
            pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
            pg.wait_for_timeout(350)
            d=pg.evaluate(DOM);rep[lab]={'css':d['css'],'skin':d['skin'],'arts':d['arts']}
            pg.screenshot(path=os.path.join(OUT,'3_真机_'+lab+'.png'))
            print('  %-9s css %d arts %s'%(skin,d['css'],str(d['arts'])[:100]))
        pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(500)
        pg.evaluate("()=>{if(typeof render==='function')render();}");pg.wait_for_timeout(300)
        d3=pg.evaluate(DOM);rep['3_切回原版']={'css':d3['css'],'skin':d3['skin']}
        pg.screenshot(path=os.path.join(OUT,'3_真机_3_切回原版.png'))
        rep['jsErrors']=errs
        print('  JS 异常',len(errs),errs[:2])
        br.close()
    open(os.path.join(OUT,'真机量测.json'),'w',encoding='utf-8').write(
        json.dumps(rep,ensure_ascii=False,indent=2))
    print('③ 真机四态完成')

full_city();context();real_machine()
