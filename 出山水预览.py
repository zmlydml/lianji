# -*- coding: utf-8 -*-
"""第 2 批 · 山 / 水 预览（真机 2800×1260）
用户：默认原版；只保留暗黑厚涂 + 像素两版；山=山岳剪影，水=蓝色波浪动效；
      切换入口最后做（本轮无入口）；内嵌；做完再一并封包。

四态：
  0 默认原版（off，零皮肤生效）
  1 dark 暗黑厚涂 + 山水
  2 pixel_a A 档像素 + 山水
  3 切回原版（验证零残留）
另出：山水局部放大、波浪两帧差分（证明动效真的在跑）、四态对照板。
runtime 临时替换，atexit 严格还原暗黑定稿 df853467…
"""
import os, json, hashlib, atexit, sqlite3, io
from PIL import Image, ImageChops, ImageStat, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, 'runtime/server/client.html')
BASE = os.path.join(HERE, 'styles/base/client.html')
OUT = os.path.join(HERE, '预览/山水_第2批')
os.makedirs(OUT, exist_ok=True)

_o = open(T,'rb').read(); _m = hashlib.md5(_o).hexdigest()
def _restore():
    open(T,'wb').write(_o)
    assert hashlib.md5(open(T,'rb').read()).hexdigest()==_m
    print('\n✓ runtime 已还原 md5', _m[:12])
atexit.register(_restore)

# 预览库：把玩家挪到同时有山+水的 15×15 视口中心（仅工作台 DB，与线上无关）
DB = os.path.join(HERE,'runtime/server/data/qingmao.db')
def move_player(r,c):
    try:
        con=sqlite3.connect(DB,timeout=10)
        row=con.execute("select snapshot from players where account_id='v018_preview'").fetchone()
        s=json.loads(row[0]); s['mapR']=r; s['mapC']=c; s['phase']='world'
        con.execute("update players set snapshot=? where account_id='v018_preview'",
                    (json.dumps(s,ensure_ascii=False),))
        con.commit(); con.close()
        print('预览玩家定位 r%d c%d（山 57 / 水 56 同屏）'%(r,c))
    except Exception as e:
        print('定位失败（沿用原坐标）:',e)
move_player(80,57)

# 15 列真实半格（用户已认可的方向，仍需 Q1 落成正式层；预览动态注入）
SQ15 = """
html[data-qm-square] #mapGrid{width:var(--qm-try-w)!important;max-width:var(--qm-try-w)!important;min-width:0!important;grid-template-columns:repeat(15,var(--qm-sq-size))!important;grid-template-rows:repeat(15,var(--qm-sq-size))!important;}
html[data-qm-square] #mapCard{min-width:0!important;}
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{display:none!important;}
"""
INIT15=("Object.defineProperty(window,'QM_VIEW_N',{get:function(){return 15;},"
        "set:function(){},configurable:false,enumerable:true});")

open(T,'w',encoding='utf-8').write(open(BASE,encoding='utf-8').read())
print('活跃骨架已装入', os.path.getsize(T),'B')

MEASURE = """()=>{
  var g=document.getElementById('mapGrid'),R=document.documentElement;
  var a=[].slice.call(g.querySelectorAll('.tile'));
  var m=0,w=0,o=0,anim=0,sp=0,mtnBg='',watBg='',watAnim='';
  a.forEach(function(e){
    var k=e.dataset.qmArt;
    if(k==='mountain')m++;else if(k==='water')w++;else o++;
    if(e.style.getPropertyValue('--qm-sp')!=='')sp++;
    var af=getComputedStyle(e,'::after');
    if(af&&af.animationName&&af.animationName!=='none')anim++;
    if(k==='mountain'&&!mtnBg)mtnBg=getComputedStyle(e).backgroundImage.slice(0,90);
    if(k==='water'&&!watBg){watBg=getComputedStyle(e).backgroundImage.slice(0,90);
      watAnim=af?af.animationName+' '+af.animationDuration:'none';}
  });
  var t=a[0],b=t?t.getBoundingClientRect():null,gr=g.getBoundingClientRect();
  var st=document.getElementById('qmTileArtActive');
  return {
    skin:R.getAttribute('data-qm-tile-art-style'),
    onAttr:R.getAttribute('data-qm-tile-art'),
    api:window.QM_TILE_ART?window.QM_TILE_ART.VERSION:null,
    activeStyleTags:document.querySelectorAll('style#qmTileArtActive').length,
    activeCssBytes:st?st.textContent.length:0,
    mountain:m,water:w,other:o,animatedWater:anim,spCount:sp,
    mtnBg:mtnBg,watBg:watBg,watAnim:watAnim,
    tileW:b?+b.width.toFixed(2):0,tileH:b?+b.height.toFixed(2):0,
    gap:getComputedStyle(g).gap,gridW:+gr.width.toFixed(1),
    miniTop:(function(){var q=document.getElementById('miniWrap');
      return q?+q.getBoundingClientRect().top.toFixed(1):-1;})()
  };
}"""

def login(pg):
    for sel,v in [('#url','ws://127.0.0.1:8820'),('#aid','v018_preview'),
                  ('#code','TEST-ONLY'),('#nick','山水预览'),('#pass','test1234')]:
        pg.eval_on_selector(sel,'(e,v)=>e.value=v',v)
    pg.click('#connect')
    pg.wait_for_function('()=>window.me&&window.me.accountId',timeout=30000)
    pg.wait_for_selector('#mapGrid .tile',timeout=30000)
    pg.wait_for_timeout(800)

def setup(pg):
    pg.evaluate("""()=>{var g=document.getElementById('mapGrid');
      document.documentElement.style.setProperty('--qm-try-w',
        g.getBoundingClientRect().width.toFixed(1)+'px');}""")
    pg.add_style_tag(content=SQ15)
    pg.evaluate("()=>{if(window.QM_SQUARE){QM_SQUARE.on();QM_SQUARE.setEdges(false);}"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(600)
    pg.evaluate("()=>{if(window.QM_TILE_ART)QM_TILE_ART.sweep();"
                "if(typeof render==='function')render();}")
    pg.wait_for_timeout(350)

def water_clip(pg):
    """返回一个**实际可见**水格的裁切框（用于两帧差分）。
    15 行里只有约 9 行在 overflow:clip 内可见，DOM 第一个水格常在离屏行，
    第 1 次取到 (0,0) 裁到了页头，两帧差恒 0 —— 必须按可见矩形过滤。"""
    r = pg.evaluate("""()=>{
      var g=document.getElementById('mapGrid'),gr=g.getBoundingClientRect();
      var list=[].slice.call(g.querySelectorAll('.tile[data-qm-art="water"]'));
      for(var i=0;i<list.length;i++){
        var b=list[i].getBoundingClientRect();
        if(b.left>=gr.left+1 && b.right<=gr.right-1 &&
           b.top>=gr.top+1 && b.bottom<=gr.bottom-1 &&
           b.left>=0 && b.top>=0 &&
           b.right<=innerWidth && b.bottom<=innerHeight)
          return {x:b.x,y:b.y,w:b.width,h:b.height,idx:i};
      }
      return null;}""")
    if not r: return None
    print('  波浪取证选中可见水格 #%d @ (%.1f,%.1f)'%(r['idx'],r['x'],r['y']))
    return {'x':r['x'],'y':r['y'],'width':r['w'],'height':r['h']}

def wave_diff(pg, clip, name, delay):
    if not clip: return None
    a=pg.screenshot(clip=clip)
    pg.wait_for_timeout(delay)
    b=pg.screenshot(clip=clip)
    ia=Image.open(io.BytesIO(a)).convert('RGB'); ib=Image.open(io.BytesIO(b)).convert('RGB')
    d=ImageChops.difference(ia,ib)
    mean=sum(ImageStat.Stat(d).mean)/3
    # 拼成「帧1 | 帧2 | 差分放大」直览
    W=ia.width; H=ia.height
    board=Image.new('RGB',(W*3+24,H+34),(14,16,20))
    dd=ImageDraw.Draw(board)
    dd.text((8,8),name+'  ·  帧1 / 帧2 / 差分×4  ·  平均像素差 %.2f'%mean,fill=(150,220,200))
    board.paste(ia,(0,30));board.paste(ib,(W+8,30))
    board.paste(d.point(lambda x:min(255,x*4)),(W*2+16,30))
    board.save(os.path.join(OUT,name+'.png'))
    return round(mean,2)

rep=[]
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                          args=['--no-sandbox','--disable-dev-shm-usage'])
    pg=br.new_page(viewport={'width':1400,'height':630},device_scale_factor=2)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:150]))
    pg.add_init_script(INIT15)
    pg.goto('http://127.0.0.1:8820/client.html',wait_until='load')
    login(pg);setup(pg)

    def snap(name,desc):
        d=pg.evaluate(MEASURE);d['name']=name;d['desc']=desc;d['jsErrors']=errs[:]
        pg.screenshot(path=os.path.join(OUT,name+'.png'))
        rep.append(d);return d

    snap('0_默认原版_无贴图_2800x1260','默认 = 原版，零皮肤生效')

    pg.evaluate("()=>QM_TILE_ART.apply('dark')");pg.wait_for_timeout(700)
    pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(350)
    snap('1_暗黑厚涂_山水_2800x1260','暗黑厚涂 + 山岳剪影 + 蓝色波浪')
    c=water_clip(pg)
    dark_diff=wave_diff(pg,c,'W1_暗黑厚涂_波浪两帧差分',1300)
    print('暗黑厚涂 波浪两帧平均像素差',dark_diff)

    pg.evaluate("()=>QM_TILE_ART.apply('pixel_a')");pg.wait_for_timeout(700)
    pg.evaluate("()=>{if(typeof render==='function')render();QM_TILE_ART.sweep();}")
    pg.wait_for_timeout(350)
    snap('2_A档像素_山水_2800x1260','A 档像素 + 像素山岳 + 4 帧蓝色波浪')
    c2=water_clip(pg)
    px_diff=wave_diff(pg,c2,'W2_像素版_波浪两帧差分',450)
    print('像素版 波浪两帧平均像素差',px_diff)

    pg.evaluate("()=>QM_TILE_ART.off()");pg.wait_for_timeout(600)
    pg.evaluate("()=>{if(typeof render==='function')render();}")
    pg.wait_for_timeout(300)
    snap('3_切回原版_零残留_2800x1260','切回原版，属性/动画/贴图全部清空')
    pg.close();br.close()

for d in rep:
    print('\n=== %s | %s ==='%(d['name'],d['desc']))
    print(' skin=%s on=%s api=%s activeStyleTags=%d cssBytes=%d'%(
        d['skin'],d['onAttr'],d['api'],d['activeStyleTags'],d['activeCssBytes']))
    print(' 山 %d / 水 %d / 其他 %d · 有动效的水格 %d · --qm-sp %d'%(
        d['mountain'],d['water'],d['other'],d['animatedWater'],d['spCount']))
    print(' 水格动画: %s   山格背景: %s'%(d['watAnim'],d['mtnBg'][:60]))
    print(' 格 %.2f×%.2f gap=%s 容器 %.1f 小地图顶=%s JS异常=%d'%(
        d['tileW'],d['tileH'],d['gap'],d['gridW'],d['miniTop'],len(d['jsErrors'])))

# 山水局部放大（取像素版主图左下山水交界）
A=Image.open(os.path.join(OUT,'2_A档像素_山水_2800x1260.png')).convert('RGB')
crop=A.crop((int(A.width*.20),int(A.height*.10),int(A.width*.56),int(A.height*.62)))
crop.resize((crop.width*2,crop.height*2),Image.NEAREST).save(
    os.path.join(OUT,'D_像素版_山水局部_2倍硬边.png'))
B=Image.open(os.path.join(OUT,'1_暗黑厚涂_山水_2800x1260.png')).convert('RGB')
B.crop((int(B.width*.20),int(B.height*.10),int(B.width*.56),int(B.height*.62))).resize(
    (crop.width*2,crop.height*2),Image.LANCZOS).save(
    os.path.join(OUT,'D_暗黑版_山水局部_2倍.png'))

# 四态对照板（缩到 1400×630 竖排）
names=['0_默认原版_无贴图_2800x1260','1_暗黑厚涂_山水_2800x1260',
       '2_A档像素_山水_2800x1260','3_切回原版_零残留_2800x1260']
labels=['0  默认原版（零贴图，封包后开箱即此态）',
        '1  暗黑厚涂 · 山岳剪影 + 蓝色波浪动效',
        '2  A 档像素 · 像素山岳 + 4 帧蓝色波浪',
        '3  切回原版 · 零残留']
w,h=1400,630
board=Image.new('RGB',(w,(h+34)*4),(14,16,20));dd=ImageDraw.Draw(board)
for i,(n,lb) in enumerate(zip(names,labels)):
    y=i*(h+34);dd.text((12,y+8),lb,fill=(150,220,200))
    board.paste(Image.open(os.path.join(OUT,n+'.png')).convert('RGB').resize((w,h),Image.LANCZOS),(0,y+30))
board.save(os.path.join(OUT,'Z_四态对照板.png'))

open(os.path.join(OUT,'量测.json'),'w',encoding='utf-8').write(json.dumps(
    {'states':rep,'waveDiffDark':dark_diff,'waveDiffPixel':px_diff},ensure_ascii=False,indent=2))
print('\n图已出到',OUT)
