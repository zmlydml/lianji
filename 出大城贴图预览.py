# -*- coding: utf-8 -*-
"""第 9 批 · 大城贴图预览（2026-12-08）
================================================================================
出四类图：
  ① 石路 / 城墙 青灰石砖放大对照（dark SVG 真实渲染 + pixel 位图）
  ② 10 组基础格 × 3 变体总览
  ③ 3×3「整体剪影」拼合演示：3 个不同建筑 × 2 版皮肤，
     九格拼起来是一栋完整大建筑（顶行屋顶 / 中行窗格 / 底行基座 / 左右收边）
  ④ 两城全城贴图（商家城 32×32 / 铁家城 15×15，pixel 位图逐格贴）
  ⑤ 真机 2800×1260 四视口 × 四态
"""
import os,json,csv,re,hashlib,atexit,sqlite3,subprocess,time,socket,collections
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright

ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(ROOT,'预览','大城贴图');os.makedirs(OUT,exist_ok=True)
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc';F=lambda s:ImageFont.truetype(FONT,s)
SNAP=os.path.join(ROOT,'存档','大城贴图前_关键文件')
S=64;SLOT0=75
SHEET=Image.open(os.path.join(ROOT,'styles','pixel_a','qm_tiles_pixel.png')).convert('RGB')
DCSS=open(os.path.join(ROOT,'styles','skins','dark.css'),encoding='utf-8').read()
MP=json.load(open(os.path.join(ROOT,'runtime','大城贴图','映射表.json'),encoding='utf-8'))
CB,BL=MP['CITY_BASE'],MP['CITY_BLD']
POS=MP['槽位']['位置类']
BGN=[x['组'] for x in MP['基础格组']];BGG=MP['建筑组']

# dark 版 110 个 data URI（按 cs 0..109）
DSEG=DCSS[DCSS.find('QM_CITY_DARK_BEGIN'):DCSS.find('QM_CITY_DARK_END')]
URIS={}
for m in re.finditer(r'data-qm-cs="(\d+)"[^\{]*\{[^}]*?url\("(data:image/svg\+xml;base64,[^"]+)"\)',DSEG,re.S):
    URIS[int(m.group(1))]=m.group(2)
print('dark URI 提取',len(URIS),'个（期望 110）')
assert len(URIS)==110

def citySlot(n,r,c):
    v=(r*31+c*17+len(n)*11)%3
    if n in CB:return CB[n]*3+v
    m=re.search(r'·(\d+)$',n);k=n[:m.start()] if m else n;b=BL.get(k)
    if not b:return -1
    g,H,W=b;num=int(m.group(1)) if m else 1
    i=(num-1)//W;j=(num-1)%W
    if H<=1 or W<=1:pos=9
    else:
        row=0 if i==0 else (2 if i==H-1 else 1)
        col=0 if j==0 else (2 if j==W-1 else 1)
        pos=row*3+col
    return 30+g*10+pos
def px(cs):return SHEET.crop(((SLOT0+cs)*S,0,(SLOT0+cs+1)*S,S))

# ── 一次性把 110 个 SVG 渲染成 64×64 PNG（浏览器真实渲染） ──────────────
def render_dark():
    cache=os.path.join(OUT,'_dark_cache');os.makedirs(cache,exist_ok=True)
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':64*10,'height':64*11},device_scale_factor=1)
        html=['<body style="margin:0;background:#000;display:flex;flex-wrap:wrap;width:640px">']
        for cs in range(110):
            html.append('<img id="i%d" src="%s" style="width:64px;height:64px;display:block">'%(cs,URIS[cs]))
        html.append('</body>')
        pg.set_content(''.join(html));pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(cache,'all.png'))
        br.close()
    sheet=Image.open(os.path.join(cache,'all.png')).convert('RGB')
    dark={}
    for cs in range(110):
        x=(cs%10)*64;y=(cs//10)*64
        dark[cs]=sheet.crop((x,y,x+64,y+64))
    print('dark 110 张渲染完成',sheet.size)
    return dark
DARK=render_dark()

def board(rows,title,sub,Z=128,GAP=12,LW=190,W_extra=0):
    """rows=[(label, [(cs,caption),...]), ...] → 贴图板"""
    maxn=max(len(r[1]) for r in rows)
    W=LW+maxn*(Z+GAP)+18;H=52+len(rows)*(Z+GAP+18)+30
    im=Image.new('RGB',(W,H),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(20);fS=F(12);fX=F(10)
    d.text((16,9),title,font=fT,fill=(226,222,210))
    d.text((16,32),sub,font=fS,fill=(150,170,186))
    for ri,(lab,cells) in enumerate(rows):
        y=50+ri*(Z+GAP+18)
        d.text((16,y+Z//2-8),lab,font=fS,fill=(200,212,222))
        for k,(cs,cap,use_dark) in enumerate(cells):
            x=LW+k*(Z+GAP)
            t=(DARK[cs] if use_dark else px(cs)).resize((Z,Z),Image.NEAREST)
            im.paste(t,(x,y))
            d.rectangle([x,y,x+Z-1,y+Z-1],outline=(70,80,90),width=1)
            d.text((x,y+Z+2),cap,font=fX,fill=(170,184,196))
    return im

# ── ① 石路 / 城墙 青灰石砖放大对照 ──────────────────────────────────────
def stone_board():
    rows=[]
    for g,lab in [(0,'石路（青灰石砖铺地）'),(1,'城墙（石墙砖纹换青灰）')]:
        for use_dark,sk in [(True,'dark'),(False,'pixel')]:
            rows.append(('%s · %s'%(lab,sk),[(g*3+v,'变体%d / cs%d'%(v+1,g*3+v),use_dark) for v in range(3)]))
    im=board(rows,'石路 / 城墙 · 青灰色打底 + 石砖纹理',
             '石路=扁砖错缝铺地；城墙=复用第 8 步石墙砖纹，仅色板换青灰；大寨外圈「石墙」仍为冷灰不变',
             Z=150,GAP=14,LW=250)
    d=ImageDraw.Draw(im)
    d.text((16,im.height-24),'两版各 3 套确定性变体（同一格永远同一套，不闪）；dark 内联 SVG / pixel 真 64×64 位图。',
           font=F(12),fill=(150,198,190))
    im.save(os.path.join(OUT,'1_石路与城墙青灰石砖.png'))
    print('① 石路/城墙',im.size)

# ── ② 10 组基础格总览 ───────────────────────────────────────────────────
def base_board():
    rows=[]
    for g,n in enumerate(BGN):
        rows.append((n.replace('city_',''),[(g*3+v,'v%d'%(v+1),False) for v in range(3)]))
    im=board(rows,'大城 · 10 组基础格贴图（各 3 变体）',
             '石路/城墙青灰石砖；其余按已有风格加合适底色 + 简略线条（门洞/屋檐/竹竿/裂纹/棚布/光幕…）',
             Z=96,GAP=10,LW=170)
    im.save(os.path.join(OUT,'2_十组基础格贴图.png'))
    print('② 基础格总览',im.size)

# ── ③ 3×3 整体剪影拼合演示 ──────────────────────────────────────────────
def whole_building():
    """把 3×3 九个 cs 拼成一张大图，直观看到「一栋完整建筑」。"""
    Z=76;GAP=8;PANEL=3*Z+2*GAP
    samples=[('铁家城 镇魔塔 3×3（真实建筑）','山顶核心',6),
             ('铁家城 演武场·擂台 3×3（真实建筑）','山腰外城',7),
             ('商家城 高转蛊虫商铺 3×3（真实建筑）','二城',1),
             ('商家城 一城组 3×3 配色示意','一城',0)]
    rows=2;cols=2;PW=2*(PANEL+40)+30
    im=Image.new('RGB',(PW,rows*(PANEL*2+90)+56),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(20);fS=F(12);fX=F(10)
    d.text((16,8),'多格建筑「看做一个整体」· 3×3 九格拼成 1 栋完整建筑',font=fT,fill=(226,222,210))
    d.text((16,32),'顶行=唯一屋顶（左坡/平脊/右坡）  中行=窗格  底行=基座  左右列=墙角收边；没有逐格小剪影、没有格子边框',
           font=fS,fill=(150,170,186))
    for idx,(lab,_,g) in enumerate(samples):
        col=idx%2;row=idx//2
        ox=20+col*(PANEL+40)+PANEL//2+20;oy=52+row*(PANEL*2+90)
        # 该组 3×3 的 9 个 cs
        cs9=[30+g*10+p for p in range(9)]
        for use_dark,sk,dy in [(False,'pixel',0),(True,'dark',PANEL+34)]:
            for k,cs in enumerate(cs9):
                i,j=k//3,k%3
                x=ox-PANEL//2+j*(Z+GAP);y=oy+dy+i*(Z+GAP)
                t=(DARK[cs] if use_dark else px(cs)).resize((Z,Z),Image.NEAREST)
                im.paste(t,(x,y))
                d.rectangle([x,y,x+Z-1,y+Z-1],outline=(60,70,80),width=1)
            d.text((ox-PANEL//2,oy+dy+PANEL+3),'%s · %s'%(lab,sk),font=fX,fill=(180,194,206))
    d.text((16,im.height-24),'对照：若「单独画剪影线条」，9 格会各出现一栋小楼；现在九格连成一栋，屋顶只出现一次。',
           font=F(12),fill=(150,198,190))
    im.save(os.path.join(OUT,'3_三乘三整体剪影拼合.png'))
    print('③ 3×3 拼合',im.size)

# ── ④ 两城全城贴图（pixel 逐格贴） ──────────────────────────────────────
def M(p):
    with open(p,encoding='utf-8-sig') as f:return [[x.strip() for x in l] for l in csv.reader(f) if l]
def full_city(Z,r0,c0,title,sub,path,ZM=20):
    H,W=len(Z),len(Z[0]);LW=190
    im=Image.new('RGB',(LW+W*ZM+18,56+H*ZM+40),(14,16,20));d=ImageDraw.Draw(im)
    fT=F(20);fS=F(12);fX=F(9)
    d.text((16,8),title,font=fT,fill=(226,222,210));d.text((16,32),sub,font=fS,fill=(150,170,186))
    for i in range(H):
        for j in range(W):
            n=Z[i][j];cs=citySlot(n,r0+i,c0+j)
            if cs<0:t=Image.new('RGB',(S,S),(40,58,44))   # 城内那 1 格「竹林」保持野外绿
            else:t=px(cs)
            im.paste(t.resize((ZM,ZM),Image.NEAREST),(LW+j*ZM,56+i*ZM))
    d.rectangle([LW,56,LW+W*ZM-1,56+H*ZM-1],outline=(200,210,220),width=2)
    d.text((16,56+H*ZM+12),'石路 / 城墙青灰石砖；477 建筑格按整体切块；1 格「竹林」沿用野外既有贴图（不误贴）',
           font=fS,fill=(150,198,190))
    im.save(path);print('④',title,im.size)
    return im
full_city(M(os.path.join(ROOT,'runtime/商家城32_资料/商家城32_地图_中文版.csv')),171,74,
          '商家城 32×32 · 全城贴图（pixel 版）','61 建筑 / 404 建筑格 / 六带暖色递进 / 3×3 整体剪影',
          os.path.join(OUT,'4_商家城32全城贴图.png'),ZM=20)
full_city(M(os.path.join(ROOT,'runtime/铁家城15_资料/铁家城15_地图_中文版.csv')),106,145,
          '铁家城 15×15 · 全城贴图（pixel 版）','15 建筑 / 73 建筑格 / 冷铁灰+黑石+金铜 / 镇魔塔 3×3 整体剪影',
          os.path.join(OUT,'5_铁家城15全城贴图.png'),ZM=30)

# ── ⑤ 真机四视口 × 四态 ─────────────────────────────────────────────────
T=os.path.join(ROOT,'runtime','server','client.html');BASE_HTML=os.path.join(ROOT,'styles','base','client.html')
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
    lf=open('/tmp/qm8820_cityart.log','ab')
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
 var a=[].slice.call(document.querySelectorAll('#mapGrid .tile')),city=[],arts={},csSet={},spSet={};
 a.forEach(function(e){
   var k=e.dataset.qmArt||'other';arts[k]=(arts[k]||0)+1;
   if(k==='city'){var cs=e.dataset.qmCs,sp=e.style.getPropertyValue('--qm-sp');
     city.push({cs:cs,sp:sp,name:(e.getAttribute('title')||'').slice(0,26)});
     csSet[cs]=1;spSet[sp]=1;}
 });
 return {n:a.length,arts:arts,city:city.length,csCount:Object.keys(csSet).length,
   spCount:Object.keys(spSet).length,csRange:[Math.min.apply(null,Object.keys(csSet).map(Number)),
                                             Math.max.apply(null,Object.keys(csSet).map(Number))],
   spSample:Object.keys(spSet).slice(0,12).sort(function(x,y){return x-y;}),
   citySample:city.slice(0,5),
   css:(document.getElementById('qmTileArtActive')||{}).textContent?.length||0,
   skin:document.documentElement.getAttribute('data-qm-tile-art-style'),
   on:document.documentElement.getAttribute('data-qm-tile-art')};}"""
VIEWS=[('A_商家城中心',187,90),('B_铁家城中心',113,152),
       ('C_乔家石墙',187,60),('D_野外竹林',60,200)]

def real_machine():
    rep={}
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                              args=['--no-sandbox','--disable-dev-shm-usage'])
        pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.add_init_script(INIT15)
        _sprite=open(SPRITE,'rb').read()
        pg.route('**/qm_tiles_pixel.png',lambda route:route.fulfill(
            status=200,content_type='image/png',body=_sprite))
        for label,r,c in VIEWS:
            assert restart(r,c),'服务未起'
            pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
            for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                          ('#code','TEST-ONLY'),('#nick','大城贴图'),('#pass','test1234')]:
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
            print('\n  %s 格数 %d  arts %s'%(label,d0['n'],str(d0['arts'])[:150]))
            rep[label]={'默认原版':{'格数':d0['n'],'css':d0['css'],'skin':d0['skin'],
                        'city格':d0['city'],'cs种类':d0['csCount']}}
            pg.screenshot(path=os.path.join(OUT,'6_真机_'+label+'_0_默认原版.png'))
            for skin,lab in [('dark','1_暗黑厚涂'),('pixel_a','2_A档像素')]:
                pg.evaluate("s=>QM_TILE_ART.apply(s)",skin);pg.wait_for_timeout(750)
                pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
                pg.wait_for_timeout(350)
                q=pg.evaluate(MEASURE)
                rep[label][lab]={'css':q['css'],'skin':q['skin'],'arts':q['arts'],
                    'city格':q['city'],'cs种类':q['csCount'],'sp种类':q['spCount'],
                    'cs范围':q['csRange'],'sp样例':q['spSample'],'样本':q['citySample']}
                print('    %-9s css %7d  city %3d  cs %2d  sp %2d  cs范围 %s'%(
                    skin,q['css'],q['city'],q['csCount'],q['spCount'],q['csRange']))
                pg.screenshot(path=os.path.join(OUT,'6_真机_'+label+'_'+lab+'.png'))
            pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(450)
            pg.evaluate("()=>{if(typeof render==='function')render();}");pg.wait_for_timeout(250)
            q3=pg.evaluate(MEASURE)
            rep[label]['3_切回原版']={'css':q3['css'],'skin':q3['skin'],'on':q3['on'],'arts':q3['arts']}
            pg.screenshot(path=os.path.join(OUT,'6_真机_'+label+'_3_切回原版.png'))
        rep['jsErrors']=errs
        print('\n  JS 异常',len(errs),errs[:3])
        br.close()
    open(os.path.join(OUT,'真机量测.json'),'w',encoding='utf-8').write(
        json.dumps(rep,ensure_ascii=False,indent=2))

stone_board();base_board();whole_building();real_machine()
# 清缓存
import shutil
shutil.rmtree(os.path.join(OUT,'_dark_cache'),ignore_errors=True)
print('\n✓ 大城贴图预览全部完成')
