# -*- coding: utf-8 -*-
"""第 8 步 · 预览（2026-12-08）
================================================================================
用户：「把羊家往左边移，移到乔家下面差不多；把商家城也往下面移一点 3~6 格；
        所有的大寨最外面一层改为石墙，灰色打底，有石砖的纹理」

出三类图：
  ① 位置调整对照（大地图局部，改动前/后双联 + 箭头标注）
  ② 12 大寨石墙外层总览 + 石墙 6 变体贴图放大（dark 3 / pixel 3）
  ③ 真机 2800×1260 多视口四态（默认 / dark / pixel_a / 切回）
"""
import os,json,hashlib,atexit,sqlite3,subprocess,time,socket,base64,collections
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'预览','第8步_地图调整');os.makedirs(OUT,exist_ok=True)
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
F=lambda s:ImageFont.truetype(FONT,s)
SNAP=os.path.join(ROOT,'存档','第8步调整前_关键文件','大地图.json')
BIG=['乔家','巴家','武家·武仪山','罗家·天蓝山','影宗','翼家',
     '蟾鸣山·贾家','池家','柴家·人烟山','夏家','羊家','侯家']
CENT=[(187,60),(94,260),(90,202),(110,180),(118,320),(171,306),
      (192,170),(225,102),(40,134),(139,242),(210,60),(148,274)]
AFTER=json.load(open(os.path.join(ROOT,'runtime','大地图.json'),encoding='utf-8'))['grid']
BEFORE=json.load(open(SNAP,encoding='utf-8'))['grid']

def tcol(n):
    if n=='石墙':return (92,100,108)
    if '龙江' in n:return (44,104,148)
    if n=='草地':return (32,50,40)
    if n=='山岩':return (78,74,66)
    if n in ('竹林','竹林深处'):return (52,96,58)
    if n in [x for b in BIG for x in (b,b+'·深处')]:return (150,104,62)
    if 171<=0 and False:pass
    # 商家城 / 铁家城新格名（419 + 88 个）统一城色
    if n in ('黑石城墙','城门','山体','阵法光幕','城墙','山体边界'):return (104,112,122)
    if n.startswith(('一城','二城','三城','四城','五城','外城','镇魔塔','家主阁','铁家十三堂',
                     '巡守营','看守司','金道商铺','蛊虫商铺','治疗蛊师庐','缉魔榜','内务堂',
                     '演武场','铁匠铺','酒肆','客栈','杂货商铺','商字','商家')):
        return (146,120,80)
    if n=='石路' or n=='巷道':return (150,146,132)
    if '深处' in n:return (104,82,58)
    return (62,68,60)

# ── ① 位置调整对照 ───────────────────────────────────────────────────────
def position_map():
    r0,r1,c0,c1=155,232,40,120;Z=9
    pw,ph=(c1-c0+1)*Z,(r1-r0+1)*Z
    TW=64;BH=150
    im=Image.new('RGB',(pw*2+36+TW,ph+TW+BH),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(21);fS=F(13);fX=F(10)
    d.text((16,10),'第 8 步 · 位置调整对照（r155..232 / c40..120）',font=fT,fill=(226,222,210))
    for k,(title,G) in enumerate([('改动前：羊家 (210,76) / 商家城 r166..197',BEFORE),
                                  ('改动后：羊家 (210,60) / 商家城 r171..202 / 大寨外圈石墙',AFTER)]):
        ox=TW+k*(pw+18)
        for r in range(r0,r1+1):
            for c in range(c0,c1+1):
                x=ox+(c-c0)*Z;y=TW+(r-r0)*Z
                d.rectangle([x,y,x+Z-1,y+Z-1],fill=tcol(G[r][c]))
        d.text((ox,36),title,font=fS,fill=(214,222,232))
        for r in range(r0,r1+1,10):d.text((2,TW+(r-r0)*Z-5),'r%d'%r,font=fX,fill=(110,126,138))
        for c in range(c0,c1+1,10):d.text((ox+(c-c0)*Z,TW+ph+3),'c%d'%c,font=fX,fill=(110,126,138))
        # 乔家参照圈
        jc=(187,60);jx=ox+(jc[1]-c0)*Z;jy=TW+(jc[0]-r0)*Z
        d.ellipse([jx-8*Z,jy-9*Z,jx+9*Z,jy+9*Z],outline=(240,206,110),width=2)
        d.text((jx-40,jy-9*Z-18),'乔家 (187,60) 参照',font=fX,fill=(240,206,110))
        # 商家城矩形
        cr=(166,74,197,105) if k==0 else (171,74,202,105)
        x0=ox+(cr[1]-c0)*Z;y0=TW+(cr[0]-r0)*Z
        x1=ox+(cr[3]+1-c0)*Z;y1=TW+(cr[2]+1-r0)*Z
        d.rectangle([x0,y0,x1,y1],outline=(120,200,240),width=3)
        d.text((x0,y0-17),'商家城 r%d..%d'%(cr[0],cr[2]),font=fX,fill=(120,200,240))
        # 羊家位置
        sc=(210,76) if k==0 else (210,60)
        sx=ox+(sc[1]-c0)*Z;sy=TW+(sc[0]-r0)*Z
        d.ellipse([sx-8*Z,sy-8*Z,sx+8*Z,sy+8*Z],outline=(230,140,90),width=2)
        d.text((sx-24,sy-8*Z-18),'羊家 (%d,%d)'%sc,font=fX,fill=(230,140,90))
        if k==1:
            # 左移箭头
            ox0=ox+(76-c0)*Z;ox1=ox+(60-c0)*Z;ay=TW+(210-r0)*Z-11*Z
            d.line([ox0,ay,ox1,ay],fill=(230,140,90),width=3)
            d.polygon([(ox1,ay),(ox1+10,ay-5),(ox1+10,ay+5)],fill=(230,140,90))
            d.text((ox1-10,ay-20),'← 左移 16 列，到乔家正下方',font=fX,fill=(230,140,90))
            # 下移箭头
            dx=x0-3*Z
            d.line([dx,y0-5*Z,dx,y0],fill=(120,200,240),width=3)
            d.polygon([(dx,y0),(dx-5,y0-10),(dx+5,y0-10)],fill=(120,200,240))
            d.text((dx-8*Z,y0-5*Z-8),'↓ 下移 5 行',font=fX,fill=(120,200,240))
    yb=TW+ph+26
    d.text((16,yb),'图例：',font=fS,fill=(226,222,210))
    for i,(lab,col) in enumerate([('草地',(32,50,40)),('赤/碧龙江',(44,104,148)),
            ('大寨内部',(150,104,62)),('石墙外层',(92,100,108)),
            ('商家/铁家城',(146,120,80)),('城墙/城门',(104,112,122))]):
        x=70+i*150
        d.rectangle([x,yb,x+14,yb+12],fill=col);d.text((x+18,yb-1),lab,font=fX,fill=(190,200,194))
    d.text((16,yb+24),'灰框=商家城 32×32（右图下移 5 行）  橙圈=羊家（右图左移 16 列）  黄圈=乔家参照  灰蓝粗线=江',
           font=fS,fill=(150,198,190))
    d.text((16,yb+46),'12 个大寨最外一圈 44 格 × 12 = 528 格已改为「石墙」（灰蓝小方块）；城池不在「大寨」类，不加石墙。',
           font=fS,fill=(150,198,190))
    d.text((16,yb+66),'赤龙江改道带一格未动，上下游 8 邻接仍连通；空出的 r166..170 c74..105 共 160 格恢复草地。',
           font=fS,fill=(150,198,190))
    im.save(os.path.join(OUT,'1_位置调整对照.png'))
    print('① 位置调整对照',im.size)

# ── ② 12 大寨石墙外层总览 ───────────────────────────────────────────────
def wall_overview():
    CW,CH=19,19;Z=13;PAD=34
    cols,rows=4,3;PW=CW*Z;PH=CH*Z
    W=cols*(PW+PAD)+PAD;H=rows*(PH+PAD+26)+56
    im=Image.new('RGB',(W,H),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(21);fS=F(12);fX=F(9)
    d.text((16,12),'12 个大寨 · 最外面一层 = 石墙（每寨 44 格，合计 528 格）',font=fT,fill=(226,222,210))
    d.text((16,36),'4 邻接边界口径：区域内且上下左右至少一邻不在区域内；内部仍为原大寨格名',
           font=fS,fill=(150,170,186))
    for k,(b,(cr,cc)) in enumerate(zip(BIG,CENT)):
        col=k%cols;row=k//cols
        ox=PAD+col*(PW+PAD);oy=56+row*(PH+PAD+26)
        r0,c0=cr-9,cc-9
        for r in range(r0,r0+CH):
            for c in range(c0,c0+CW):
                x=ox+(c-c0)*Z;y=oy+(r-r0)*Z
                if not(0<=r<300 and 0<=c<400):col2=(20,22,26)
                else:col2=tcol(AFTER[r][c])
                d.rectangle([x,y,x+Z-1,y+Z-1],fill=col2)
                if 0<=r<300 and 0<=c<400 and AFTER[r][c]=='石墙':
                    d.rectangle([x+2,y+2,x+Z-3,y+Z-3],outline=(180,190,200),width=1)
        d.rectangle([ox,oy,ox+PW-1,oy+PH-1],outline=(96,110,124),width=2)
        n=sum(1 for r in range(r0,r0+CH) for c in range(c0,c0+CW)
              if 0<=r<300 and 0<=c<400 and AFTER[r][c]=='石墙')
        d.text((ox,oy+PH+4),'%s  (%d,%d)  视口内石墙 %d 格'%(b,cr,cc,n),font=fS,fill=(200,212,222))
    im.save(os.path.join(OUT,'2_十二大寨石墙总览.png'))
    print('② 12 寨总览',im.size)

# ── ②b 石墙贴图 6 变体放大（dark SVG 用浏览器真实渲染） ─────────────────
def tile_board():
    dark=open(os.path.join(ROOT,'styles','skins','dark.css'),encoding='utf-8').read()
    import re
    uris=re.findall(r'background-image:url\("(data:image/svg\+xml;base64,[^"]+)"\)!important;\n  background-size:100% 100%!important;\n  background-position:center!important;\n  background-color:#2c3238',dark)
    # 退路：直接按 stone_wall 段截取
    if len(uris)!=3:
        seg=dark[dark.find('QM_STONEWALL_DARK_BEGIN'):dark.find('QM_STONEWALL_DARK_END')]
        uris=re.findall(r'url\("(data:image/svg\+xml;base64,[^"]+)"\)',seg)
    print('  dark URI 取到',len(uris),'个')
    pngs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':420,'height':160},device_scale_factor=1)
        for u in uris:
            pg.set_content('<body style="margin:0;background:#000"><img id="i" src="%s" style="width:128px;height:128px;image-rendering:auto"></body>'%u)
            pg.wait_for_timeout(120)
            pg.locator('#i').screenshot(path=os.path.join(OUT,'_tmp_dark.png'))
            pngs.append(Image.open(os.path.join(OUT,'_tmp_dark.png')).convert('RGB').resize((192,192),Image.NEAREST))
        br.close()
    sheet=Image.open(os.path.join(ROOT,'styles','pixel_a','qm_tiles_pixel.png')).convert('RGB')
    pix=[sheet.crop(((72+v)*64,0,(73+v)*64,64)).resize((192,192),Image.NEAREST) for v in range(3)]
    Z=192;GAP=22;LW=200;W=LW+3*(Z+GAP)+20;H=2*(Z+GAP)+90
    im=Image.new('RGB',(W,H),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(20);fS=F(12)
    d.text((16,10),'石墙贴图 · 灰色打底 + 错缝石砖纹理（3 套确定性变体 × 2 版皮肤）',font=fT,fill=(226,222,210))
    for row,(lab,arr) in enumerate([('暗黑厚涂 dark（内联 SVG）',pngs),('A 档暗黑像素（真 64×64 位图）',pix)]):
        y=62+row*(Z+GAP)
        d.text((16,y+70),lab,font=fS,fill=(170,190,206))
        for k,t in enumerate(arr):
            x=LW+k*(Z+GAP)
            d.text((x,y-16),'变体 %d'%(k+1),font=fS,fill=(190,202,214))
            im.paste(t,(x,y))
            d.rectangle([x,y,x+Z-1,y+Z-1],outline=(70,80,90),width=1)
    d.text((16,H-22),'纹理：错缝砖块（亮边/暗面/2px 深灰缝）+ 裂纹 + 冷灰苔斑 + 细颗粒；'
           '像素版 5 级灰阶、最亮 100/255，不刺眼。',font=fS,fill=(150,198,190))
    im.save(os.path.join(OUT,'3_石墙贴图六变体放大.png'))
    tmp=os.path.join(OUT,'_tmp_dark.png')
    if os.path.exists(tmp):os.remove(tmp)
    print('③ 贴图放大',im.size)

# ── ③ 真机多视口四态 ────────────────────────────────────────────────────
T=os.path.join(ROOT,'runtime','server','client.html')
BASE_HTML=os.path.join(ROOT,'styles','base','client.html')
DB=os.path.join(ROOT,'runtime','server','data','qingmao.db');SNAPDB=DB+'.snapshot.json'
SPRITE=os.path.join(ROOT,'runtime','server','qm_tiles_pixel.png')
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
    lf=open('/tmp/qm8820_step8.log','ab')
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
 var a=[].slice.call(document.querySelectorAll('#mapGrid .tile')),names={},stones=[],arts={};
 a.forEach(function(e){
   var t=e.getAttribute('title')||'',m=t.match(/^r(\\d+)c(\\d+)\\s+(.+?)(?:\\s*｜.*)?$/);
   if(m)names[m[1]+','+m[2]]=m[3];
   var k=e.dataset.qmArt||'other';arts[k]=(arts[k]||0)+1;
   if(k==='stone_wall')stones.push({sp:e.style.getPropertyValue('--qm-sp'),v:e.dataset.qmVar,
       name:m?m[3]:'',bi:getComputedStyle(e).backgroundImage.slice(0,50)});
 });
 return {n:a.length,names:names,arts:arts,stone:stones.length,stoneSample:stones.slice(0,4),
   spSet:Array.from(new Set(stones.map(function(x){return x.sp;}))).sort(),
   varSet:Array.from(new Set(stones.map(function(x){return x.v;}))).sort(),
   css:(document.getElementById('qmTileArtActive')||{}).textContent?.length||0,
   skin:document.documentElement.getAttribute('data-qm-tile-art-style'),
   on:document.documentElement.getAttribute('data-qm-tile-art')};}"""
VIEWS=[('A_商家城新位',187,90),('B_乔家石墙',187,60),('C_羊家新位',210,60),
       ('D_乔家西墙特写',187,53)]

def real_machine():
    rep={}
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.add_init_script(INIT15)
        # 雪碧图兜底（服务端已放一份，这里再保证）
        _sprite=open(SPRITE,'rb').read()
        pg.route('**/qm_tiles_pixel.png',lambda route:route.fulfill(
            status=200,content_type='image/png',body=_sprite))
        for label,r,c in VIEWS:
            assert restart(r,c),'服务未起'
            # 每次重启后连接会断，必须重新 goto + 登录；add_init_script 跨导航仍生效
            pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
            for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                          ('#code','TEST-ONLY'),('#nick','第8步'),('#pass','test1234')]:
                pg.eval_on_selector(sel,'(e,v)=>e.value=v',v)
            pg.click('#connect')
            pg.wait_for_function('()=>window.me&&window.me.accountId',timeout=30000)
            pg.wait_for_selector('#mapGrid .tile',timeout=30000);pg.wait_for_timeout(600)
            pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
              document.documentElement.style.setProperty('--qm-try-w',g.getBoundingClientRect().width.toFixed(1)+'px');}""")
            pg.add_style_tag(content=SQ15)
            pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                        "if(typeof render==='function')render();}")
            pg.wait_for_timeout(500)
            d0=pg.evaluate(MEASURE)
            print('\n  %s 格数 %d  arts %s'%(label,d0['n'],str(d0['arts'])[:120]))
            rep[label]={'默认原版':{'格数':d0['n'],'css':d0['css'],'skin':d0['skin'],
                        '石墙视口内':d0['stone'],'抽样':dict(list(d0['names'].items())[:5])}}
            pg.screenshot(path=os.path.join(OUT,'4_真机_'+label+'_0_默认原版.png'))
            for skin,lab in [('dark','1_暗黑厚涂'),('pixel_a','2_A档像素')]:
                pg.evaluate("s=>QM_TILE_ART.apply(s)",skin);pg.wait_for_timeout(700)
                pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
                pg.wait_for_timeout(300)
                q=pg.evaluate(MEASURE)
                rep[label][lab]={'css':q['css'],'skin':q['skin'],'arts':q['arts'],
                    '石墙视口内':q['stone'],'spSet':q['spSet'],'varSet':q['varSet'],
                    '样本':q['stoneSample']}
                print('    %-9s css %d  stone %d  sp %s  var %s'%(
                    skin,q['css'],q['stone'],q['spSet'],q['varSet']))
                pg.screenshot(path=os.path.join(OUT,'4_真机_'+label+'_'+lab+'.png'))
            pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(450)
            pg.evaluate("()=>{if(typeof render==='function')render();}");pg.wait_for_timeout(250)
            q3=pg.evaluate(MEASURE)
            rep[label]['3_切回原版']={'css':q3['css'],'skin':q3['skin'],'on':q3['on'],
                                     'arts':q3['arts']}
            pg.screenshot(path=os.path.join(OUT,'4_真机_'+label+'_3_切回原版.png'))
        rep['jsErrors']=errs
        print('\n  JS 异常',len(errs),errs[:3])
        br.close()
    open(os.path.join(OUT,'真机量测.json'),'w',encoding='utf-8').write(
        json.dumps(rep,ensure_ascii=False,indent=2))

position_map();wall_overview();tile_board();real_machine()
print('\n✓ 第 8 步预览全部完成')
