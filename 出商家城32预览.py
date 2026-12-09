# -*- coding: utf-8 -*-
"""商家城 32×32 替换 · 预览图（2026-12-08）
================================================================================
出三类图：
  ① 全城 32×32 色块图（六带配色 + 61 建筑 + 15 基础格 + 折线石路 / 错位门洞）
  ② 大地图局部 新旧对照（原椭圆 → 新矩形 / 赤龙江改道 / 缓冲带 / 周边距离）
  ③ 真机 15×15 四态（默认 / dark / pixel_a / 切回），验证数据已进服务端
"""
import os,json,csv,collections,hashlib,atexit,sqlite3,subprocess,time,socket,re
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright

ROOT=os.path.dirname(os.path.abspath(__file__))
DOC=os.path.join(ROOT,'runtime','商家城32_资料')
OUT=os.path.join(ROOT,'预览','商家城32替换');os.makedirs(OUT,exist_ok=True)
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
R0,C0,R1,C1=166,74,197,105
SNAP=os.path.join(ROOT,'存档','商家城替换前_关键文件','大地图.json')

def M(name,cast=str):
    with open(os.path.join(DOC,name),encoding='utf-8-sig') as f:
        return [[cast(x.strip()) for x in r] for r in csv.reader(f) if r]
CODE=M('商家城32_地图_代号版.csv');PIX=M('商家城32_地图_像素索引.csv',int);ZH=M('商家城32_地图_中文版.csv')
F=lambda s:ImageFont.truetype(FONT,s)

# ── 配色 ────────────────────────────────────────────────────────────────
BAND=[('北墙',0,0,(70,80,92)),('第一内城',1,3,(196,150,62)),('内墙',4,4,(70,80,92)),
      ('第二内城',5,7,(86,132,190)),('内墙',8,8,(70,80,92)),('第三内城',9,11,(72,158,158)),
      ('内墙',12,12,(70,80,92)),('第四内城',13,15,(96,160,96)),('内墙',16,16,(70,80,92)),
      ('第五内城',17,20,(206,126,60)),('内墙',21,21,(70,80,92)),('外城',22,28,(150,102,166)),
      ('南墙',29,29,(70,80,92)),('城外',30,31,(86,104,80))]
BASE={'W':(58,68,80),'G':(214,178,74),'X':(74,58,42),'S':(186,178,158),
      'g':(74,138,90),'L':(106,170,90),'.':(58,74,56),'r':(138,122,106),
      'R':(106,90,74),'U':(90,74,90),'s':(122,122,112),'e':(154,154,74),
      't':(160,138,90),'d':(42,42,42),'n':(90,42,58)}
def band_of(i):
    for nm,a,b,col in BAND:
        if a<=i<=b:return nm,col
    return '',(60,60,60)
def tile_color(i,j):
    code=CODE[i][j];pid=PIX[i][j]
    if code in BASE:return BASE[code]
    nm,col=band_of(i)
    k=(pid//100)%4
    f=[1.0,.86,1.12,.72][k]
    return tuple(min(255,max(0,int(x*f))) for x in col)

# ── ① 全城 32×32 色块图 ─────────────────────────────────────────────────
def full_city():
    Z=22;LX,TY=92,58;GW=32*Z;GH=32*Z;RW=300
    W,H= LX+GW+RW+24, TY+GH+96
    im=Image.new('RGB',(W,H),(16,18,22));d=ImageDraw.Draw(im)
    fT=F(23);fS=F(13);fX=F(9)
    d.text((20,14),'商家城 · 32×32 不规则版 · 已放入大地图 r166..197 / c74..105',font=fT,fill=(226,214,178))
    d.text((20,38),'六带高度 3/3/3/3/4/7 · 61 建筑 404 格 · 折线石路 · 五道错位门洞',font=fS,fill=(150,168,160))
    # 列号
    for j in range(32):
        d.text((LX+j*Z+5,TY-19),str(j+1),font=fX,fill=(120,138,132))
    # 带标签
    for nm,a,b,col in BAND:
        y0=TY+a*Z;y1=TY+(b+1)*Z
        d.rectangle([14,y0,84,y1-2],fill=tuple(int(x*.34) for x in col))
        d.text((18,(y0+y1)//2-9),nm,font=fS,fill=(232,226,208))
    for i in range(32):
        y=TY+i*Z
        d.text((LX-22,y+6),str(i+1),font=fX,fill=(120,138,132))
        for j in range(32):
            x=LX+j*Z
            col=tile_color(i,j);code=CODE[i][j]
            d.rectangle([x,y,x+Z-1,y+Z-1],fill=col)
            if code.startswith('b'):
                d.rectangle([x+2,y+2,x+Z-3,y+Z-3],outline=(28,28,30),width=1)
                d.text((x+4,y+5),str(PIX[i][j]%100),font=fX,fill=(250,246,232))
            elif code in ('G','S','X','.'):
                lab={'G':'门','S':'·','X':'▲','.':'·'}[code]
                d.text((x+7,y+5),lab,font=fX,fill=(250,246,232) if code=='G' else (36,38,36))
            d.rectangle([x,y,x+Z-1,y+Z-1],outline=(26,28,32),width=1)
    # 新矩形外框
    d.rectangle([LX,TY,LX+GW-1,TY+GH-1],outline=(230,196,110),width=2)
    # 右侧图例
    RX=LX+GW+22;y=TY
    d.text((RX,y),'图例',font=fS,fill=(226,214,178));y+=26
    for nm,a,b,col in BAND:
        if nm in ('北墙','内墙','南墙','城外'):continue
        d.rectangle([RX,y,RX+16,y+14],fill=col)
        d.text((RX+22,y-1),'%s  r%d–%d'%(nm,a+1,b+1),font=fS,fill=(196,206,200));y+=20
    y+=8
    d.text((RX,y),'基础格',font=fS,fill=(226,214,178));y+=22
    for code,lab in [('W','城墙'),('G','城门'),('S','石路'),('g','绿树假山'),('L','竹林'),
                     ('U','高墙深院'),('r','民居'),('R','破败民居'),('s','巷道'),
                     ('e','树荫地摊'),('t','商队棚户'),('d','黑区'),('n','销赃黑市'),
                     ('X','山体边界'),('.','城外郊野')]:
        d.rectangle([RX,y,RX+16,y+14],fill=BASE[code])
        d.text((RX+22,y-1),'%s  %s'%(code,lab),font=fX,fill=(180,192,186));y+=17
    y+=10
    d.text((RX,y),'建筑格：底色=所属带',font=fX,fill=(150,168,160));y+=16
    d.text((RX,y),'格内数字=该建筑格序',font=fX,fill=(150,168,160));y+=16
    d.text((RX,y),'共 404 格 / 61 建筑',font=fX,fill=(150,168,160))
    d.text((LX,TY+GH+16),'中心对齐原商家城 (182,90) · 原 208 格椭圆已全部删除 · 赤龙江已改道绕城西北',
           font=fS,fill=(150,200,190))
    im.save(os.path.join(OUT,'1_商家城32_全城预览.png'))
    print('① 全城预览',im.size)

# ── ② 大地图局部 新旧对照 ───────────────────────────────────────────────
def terrain_color(n):
    if n in ('商家·商家城','商家·商家城·深处'):return (196,132,54)
    if n in ('赤龙江','黄龙江','碧龙江'):return (44,104,148)
    if n in ('草地',):return (34,52,42)
    if n in ('竹林','竹林深处'):return (52,96,58)
    if n=='山岩':return (78,74,66)
    if '深处' in n or n in ('雷流山','乔家','羊家','紫竹山','花果山','黄金山','刺棘林','月兰花田'):
        return (104,82,58)
    if n.startswith(('一城','二城','三城','四城','五城','外城')):return (150,116,72)
    if n in ('城墙','城门','山体边界'):return (96,104,112)
    if n=='石路':return (176,168,148)
    if n in ('绿树假山','竹林'):return (66,120,76)
    return (58,64,58)
def context():
    before=json.load(open(SNAP,encoding='utf-8'))['grid']
    after=json.load(open(os.path.join(ROOT,'runtime','大地图.json'),encoding='utf-8'))['grid']
    r0,r1,c0,c1=148,212,48,132;Z=9
    pw,ph=(c1-c0+1)*Z,(r1-r0+1)*Z
    TW=40;BH=110
    im=Image.new('RGB',(pw*2+36+TW,ph+TW+BH),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(21);fS=F(13);fX=F(10)
    d.text((16,10),'商家城替换 · 大地图局部对照（r148..212 / c48..132）',font=fT,fill=(226,214,178))
    titles=[('改动前：208 格椭圆商家城 + 赤龙江斜穿',before),
            ('改动后：32×32 新城 + 赤龙江绕城西北',after)]
    for k,(title,G) in enumerate(titles):
        ox=TW+k*(pw+18)
        d.text((ox,36),title,font=fS,fill=(196,206,200))
        for r in range(r0,r1+1):
            for c in range(c0,c1+1):
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.rectangle([x,y,x+Z-1,y+Z-1],fill=terrain_color(G[r][c]))
        # 坐标刻度
        for r in range(r0,r1+1,8):
            d.text((2,TW+(r-r0)*Z-5),'r%d'%r,font=fX,fill=(110,126,120))
        for c in range(c0,c1+1,10):
            d.text((ox+(c-c0)*Z,TW+ph+3),'c%d'%c,font=fX,fill=(110,126,120))
        # 原椭圆框
        if k==0:
            d.ellipse([ox+(90-7.67-c0)*Z,TW+(182-8.76-r0)*Z,
                       ox+(90+7.67-c0)*Z,TW+(182+8.76-r0)*Z],outline=(240,150,70),width=2)
            d.text((ox+(90+8-c0)*Z,TW+(182-9-r0)*Z-16),'原商家城 208 格',font=fX,fill=(240,150,70))
        else:
            x0=ox+(C0-c0)*Z;y0=TW+(R0-r0)*Z
            x1=ox+(C1+1-c0)*Z;y1=TW+(R1+1-r0)*Z
            d.rectangle([x0,y0,x1,y1],outline=(240,206,110),width=3)
            d.text((x0,y0-17),'新商家城 32×32',font=fX,fill=(240,206,110))
            d.rectangle([x0-Z*2,y0-Z*2,x1+Z*2,y1+Z*2],outline=(90,130,100),width=1)
            # 江改道连接带高亮
            for r,c in [(165,c) for c in range(70,82)]+[(r,c) for r in range(166,168) for c in range(66,74)]:
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.rectangle([x+1,y+1,x+Z-2,y+Z-2],outline=(120,210,250),width=2)
            d.text((ox+(66-c0)*Z,TW+(168-r0)*Z+6),'江改道 L 形',font=fX,fill=(120,210,250))
            # 周边区域标注 + 距离
            for name,r,c,dist in [('雷流山',155,80,1),('乔家',187,60,5),
                                  ('羊家',210,76,3),('紫竹山',175,122,8)]:
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.text((x-16,y-22),'%s %d格'%(name,dist),font=fX,fill=(250,190,140))
    yb=TW+ph+28
    d.text((16,yb),'图例：',font=fS,fill=(226,214,178))
    for i,(lab,col) in enumerate([('草地',(34,52,42)),('赤龙江',(44,104,148)),
            ('原商家城',(196,132,54)),('新城建筑',(150,116,72)),('城墙/城门',(96,104,112)),
            ('石路',(176,168,148)),('周边山/寨',(104,82,58))]):
        x=70+i*140
        d.rectangle([x,yb,x+14,yb+12],fill=col);d.text((x+18,yb-1),lab,font=fX,fill=(190,200,194))
    d.text((16,yb+22),'金框=新 32×32 矩形  橙虚线椭圆=原 208 格  蓝框=赤龙江改道新增江格  绿细框=城外 2 圈缓冲带',
           font=fS,fill=(150,200,190))
    d.text((16,yb+42),'周边最近成建制区域：雷流山 1 格 / 羊家 3 格 / 乔家 5 格 / 紫竹山 8 格；本次未整体挪动（江带已形成天然缓冲）',
           font=fS,fill=(150,200,190))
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
    lf=open('/tmp/qm8820_city32.log','ab')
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

def real_machine():
    rep={}
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.add_init_script(INIT15)
        assert restart(182,90),'服务未起'
        pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
        for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                      ('#code','TEST-ONLY'),('#nick','商家城32'),('#pass','test1234')]:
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
        # 逐格核对：视口中心 (182,90) → r175..189 c83..97，应全是新城格名
        city=[(k,v) for k,v in d0['names'].items() if not v.startswith(('一城','二城','三城','四城','五城','外城','城墙','城门','石路','巷道','民居','破败民居','高墙深院','绿树假山','竹林','树荫地摊','商队棚户','黑区','销赃黑市','山体边界','城外郊野'))]
        print('  视口格数',d0['n'],' 非新城格名',len(city),city[:6])
        print('  抽样格名:',list(d0['names'].items())[:6])
        rep['默认原版']={'格数':d0['n'],'css':d0['css'],'skin':d0['skin'],
                        '新城格名数':d0['n']-len(city),'抽样':dict(list(d0['names'].items())[:8])}
        pg.screenshot(path=os.path.join(OUT,'3_真机_0_默认原版.png'))
        for skin,lab in [('dark','1_暗黑厚涂'),('pixel_a','2_A档像素')]:
            pg.evaluate("s=>QM_TILE_ART.apply(s)",skin);pg.wait_for_timeout(750)
            pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
            pg.wait_for_timeout(350)
            d=pg.evaluate(DOM);rep[lab]={'css':d['css'],'skin':d['skin'],'arts':d['arts']}
            pg.screenshot(path=os.path.join(OUT,'3_真机_'+lab+'.png'))
            print('  %-9s css %d arts %s'%(skin,d['css'],str(d['arts'])[:120]))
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
