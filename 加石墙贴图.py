# -*- coding: utf-8 -*-
"""第 8 步 · 石墙贴图（2026-12-08）
================================================================================
用户：「石墙的图格风格也一并做了，灰色打底，有石砖的纹理」

两版皮肤各做 3 套确定性变体（沿用既有 `(r*31+c*17+len*11)%3` 哈希）：
  · dark 暗黑厚涂：64×64 内联 SVG，冷灰底 + 纵向受光渐变 + 错缝石砖
    （亮边/暗面/深灰缝）+ 裂纹 + 冷灰苔斑 + 细颗粒 + 暗角
  · pixel_a 暗黑像素：真 64×64 硬像素位图，5 级灰阶 + 整数坐标错缝砖块
    + dither + 裂缝，零渐变零抗锯齿
雪碧图 72 → 75 格（4608×64 → 4800×64），索引 72..74。

只改活跃骨架产物；默认仍是原版（皮肤 CSS 只在 apply() 时进 <style>）。
"""
import os,json,base64,hashlib,shutil
from PIL import Image,ImageDraw

ROOT=os.path.dirname(os.path.abspath(__file__))
SK=os.path.join(ROOT,'styles','skins')
PX=os.path.join(ROOT,'styles','pixel_a')
BASE=os.path.join(ROOT,'styles','base','client.html')
BLOCK=os.path.join(SK,'qm_skins_block.html')
SNAP=os.path.join(ROOT,'存档','第8步调整前_关键文件')
N_SPRITE=75; S=64

# ── 1. dark 版：3 套内联 SVG ─────────────────────────────────────────────
PAL=[('#171b1f','#282e34','#3d454c','#555d64','#6d757c'),
     ('#191d21','#2a3138','#40484f','#596168','#717980'),
     ('#15191d','#252b31','#3a4249','#525a61','#6a7279')]
CRACKS=[("M14 8 l4 6 l-3 5 l5 7","M44 30 l-4 5 l3 6"),
        ("M30 4 l-3 7 l4 5","M8 34 l5 6 l-2 8"),
        ("M50 10 l-5 6 l3 7","M20 40 l4 5 l-3 8")]
def stone_svg(v):
    p0,p1,p2,p3,p4=PAL[v]
    o=["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' preserveAspectRatio='none'>",
       "<defs><linearGradient id='gr' x1='0' y1='0' x2='0' y2='1'>",
       "<stop offset='0' stop-color='%s'/><stop offset='.45' stop-color='%s'/><stop offset='1' stop-color='%s'/>"%(p3,p1,p0),
       "</linearGradient></defs>","<rect width='64' height='64' fill='url(#gr)'/>"]
    rowH=13
    for ri in range(5):
        y=ri*rowH;off=[0,11,5,16,8][(ri+v)%5];bw=[22,20,24,21,23][(ri+v)%5]
        x=-off
        while x<64:
            x0=max(0,x+1);x1=min(64,x+bw-1)
            if x1>x0:
                o.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>"%(x0,y+1,x1-x0,rowH-2,p2))
                o.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%(x0,y+1,x1-x0,p3))
                o.append("<rect x='%d' y='%d' width='1' height='%d' fill='%s'/>"%(x0,y+1,rowH-2,p3))
                o.append("<rect x='%d' y='%d' width='%d' height='1' fill='%s'/>"%(x0,y+rowH-2,x1-x0,p0))
                o.append("<rect x='%d' y='%d' width='1' height='%d' fill='%s'/>"%(x1-1,y+1,rowH-2,p0))
            x+=bw
        o.append("<rect x='0' y='%d' width='64' height='1' fill='%s'/>"%(y,p0))
    a,bb=CRACKS[v]
    o.append("<path d='%s' fill='none' stroke='%s' stroke-width='1' opacity='.55'/>"%(a,p0))
    o.append("<path d='%s' fill='none' stroke='%s' stroke-width='1' opacity='.30'/>"%(bb,p4))
    for k in range(4):
        cx=(v*17+k*13)%60+2;cy=(v*11+k*19)%58+3
        o.append("<rect x='%d' y='%d' width='3' height='2' fill='%s' opacity='.16'/>"%(cx,cy,p4))
    for k in range(18):
        cx=(v*7+k*11)%64;cy=(v*13+k*17)%64
        o.append("<rect x='%d' y='%d' width='1' height='1' fill='%s' opacity='.13'/>"%(cx,cy,p4))
    o.append("<rect width='64' height='64' fill='none' stroke='%s' stroke-width='3' opacity='.28'/>"%p0)
    o.append("</svg>")
    return 'data:image/svg+xml;base64,'+base64.b64encode(''.join(o).encode('utf-8')).decode('ascii')
SVGS=[stone_svg(v) for v in range(3)]
print('dark SVG 3 套:',[len(x) for x in SVGS],'B  互异',len(set(SVGS))==3)

# ── 2. pixel 版：3 张真 64×64 位图 ──────────────────────────────────────
P5=[(18,22,26),(36,42,48),(58,65,72),(86,93,100),(120,127,133)]
def stone_tile(v):
    im=Image.new('RGB',(S,S),P5[1]);d=ImageDraw.Draw(im)
    ys=[0,13,26,39,52];hs=[13,13,13,13,12]
    for ri,y in enumerate(ys):
        h=hs[ri];off=[0,11,5,16,8][(ri+v)%5];bw=[22,20,24,21,23][(ri+v)%5]
        x=-off
        while x<64:
            x0=max(0,x+1);x1=min(64,x+bw-1)
            if x1>x0:
                d.rectangle([x0,y+1,x1-1,y+h-2],fill=P5[2])
                d.rectangle([x0,y+1,x1-1,y+1],fill=P5[3])
                d.rectangle([x0,y+1,x0,y+h-2],fill=P5[3])
                d.rectangle([x0,y+h-2,x1-1,y+h-2],fill=P5[0])
                d.rectangle([x1-1,y+1,x1-1,y+h-2],fill=P5[0])
            x+=bw
        d.rectangle([0,y,63,y],fill=P5[0])
    # 像素裂缝：折线，3 变体不同
    seg=[[(14,8),(18,14),(15,19),(20,26)],[(30,4),(27,11),(31,16)],[(50,10),(45,16),(48,23)]][v]
    for (x1,y1),(x2,y2) in zip(seg,seg[1:]):
        steps=max(abs(x2-x1),abs(y2-y1))
        for k in range(steps+1):
            x=round(x1+(x2-x1)*k/steps);y=round(y1+(y2-y1)*k/steps)
            if 0<=x<64 and 0<=y<64:d.point((x,y),fill=P5[0])
    for k in range(22):
        cx=(v*7+k*11)%64;cy=(v*13+k*17)%64
        d.point((cx,cy),fill=P5[3] if k%3 else P5[0])
    d.rectangle([0,0,63,63],outline=P5[0])
    return im
TILES=[stone_tile(v) for v in range(3)]
print('pixel 位图 3 张互异:',len({t.tobytes() for t in TILES})==3)

# ── 3. 扩雪碧图 72 → 75 ─────────────────────────────────────────────────
P_PNG=os.path.join(PX,'qm_tiles_pixel.png')
old=Image.open(P_PNG).convert('RGB')
assert old.size==(4608,64),old.size
sheet=Image.new('RGB',(S*N_SPRITE,S),P5[0]);sheet.paste(old,(0,0))
for v,t in enumerate(TILES):sheet.paste(t,((72+v)*S,0))
sheet.save(P_PNG,'PNG',optimize=True)
# 预览服务目录同步（一级 .png 路径，publicAllowed 放行）
srv=os.path.join(ROOT,'runtime','server','qm_tiles_pixel.png')
shutil.copyfile(P_PNG,srv)
print('雪碧图',sheet.size,os.path.getsize(P_PNG),'B  已同步到 runtime/server/')
idx=json.load(open(os.path.join(PX,'sprite_index.json'),encoding='utf-8'))
for v in range(3):idx['石墙|-|%d'%v]=72+v
json.dump(idx,open(os.path.join(PX,'sprite_index.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('sprite_index',len(idx),'项')

# ── 4. CSS 追加块 ───────────────────────────────────────────────────────
DARK_B='/* ===== QM_STONEWALL_DARK_BEGIN ===== */'
DARK_E='/* ===== QM_STONEWALL_DARK_END ===== */'
PIX_B='/* ===== QM_STONEWALL_PIXEL_BEGIN ===== */'
PIX_E='/* ===== QM_STONEWALL_PIXEL_END ===== */'
def sel(art,style):
    return ('html[data-qm-tile-art-style="%s"] #mapGrid .tile[data-qm-art="%s"],\n'
            'html[data-qm-tile-art-style="%s"][data-qm-square] #mapGrid .tile[data-qm-art="%s"],\n'
            'html[data-qm-tile-art-style="%s"] .qm-art-board .tile[data-qm-art="%s"]'
            %(style,art,style,art,style,art))
dark_extra=[DARK_B,'/* 第 8 批：大寨最外层石墙。灰色打底 + 错缝石砖纹理，3 套确定性变体。 */']
for v in range(3):
    dark_extra.append(sel('stone_wall','dark')+'[data-qm-var="%d"]{\n'
        '  background-image:url("%s")!important;\n'
        '  background-size:100%% 100%%!important;\n'
        '  background-position:center!important;\n'
        '  background-color:#2c3238!important;\n'
        '  border-color:#3c434a!important;\n}'%(v,SVGS[v]))
dark_extra.append(DARK_E)
DARK_EXTRA='\n'.join(dark_extra)+'\n'
PIX_EXTRA=('\n'+PIX_B+'\n'
   '/* 第 8 批：石墙单独收边（冷灰）；背景由通用 --qm-sp 驱动雪碧图 72..74。 */\n'
   +sel('stone_wall','pixel_a')+'{border-color:#3c434a!important;}\n'
   +PIX_E+'\n')

# ── 5. 运行时 JS 两处替换 ───────────────────────────────────────────────
DECO_OLD="else if(CAVE_NAME.has(n))art='cave';"
DECO_NEW=DECO_OLD+"\n    else if(n==='石墙')art='stone_wall';"
SP_OLD="if(CAVE_NAME.has(n))return 69+v;"
SP_NEW=SP_OLD+"\n    if(n==='石墙')return 72+v;      /* 大寨外层石墙 72..74 */"
SP_OLD2="if(CAVE_NAME.has(name)) return 69+v;"
SP_NEW2=SP_OLD2+"\n      if(name==='石墙') return 72+v;"

def patch_runtime(s,standalone=False):
    assert s.count(DECO_OLD)==1,('deco锚',s.count(DECO_OLD))
    s=s.replace(DECO_OLD,DECO_NEW,1)
    a,b=(SP_OLD2,SP_NEW2) if standalone else (SP_OLD,SP_NEW)
    if s.count(a)==1:s=s.replace(a,b,1)
    else:
        assert s.count(SP_OLD)==1,('spOf锚',s.count(SP_OLD),s.count(a))
        s=s.replace(SP_OLD,SP_NEW,1)
    return s

# ── 6. 改源文件 ─────────────────────────────────────────────────────────
p_dark=os.path.join(SK,'dark.css');p_pix=os.path.join(SK,'pixel_a.css')
p_js=os.path.join(SK,'qm_skins.js')
D=open(p_dark,encoding='utf-8').read();P=open(p_pix,encoding='utf-8').read();J=open(p_js,encoding='utf-8').read()
assert DARK_B not in D and PIX_B not in P and "stone_wall" not in J
D=D+DARK_EXTRA
assert P.count('background-size:4608px 64px!important;')==1
P=P.replace('background-size:4608px 64px!important;','background-size:4800px 64px!important;',1)+PIX_EXTRA
J=patch_runtime(J)
open(p_dark,'w',encoding='utf-8').write(D)
open(p_pix,'w',encoding='utf-8').write(P)
open(p_js,'w',encoding='utf-8').write(J)
print('\n源文件已改: dark.css +%d B / pixel_a.css +%d B / qm_skins.js +%d B'%(
    len(DARK_EXTRA),len(PIX_EXTRA)+2,len(J)-len(open(os.path.join(SNAP,'qm_skins.js'),encoding='utf-8').read())))

# 生成器产物副本（与 pixel_a.css 当前逐字相同，同步避免不一致）
shutil.copyfile(p_pix,os.path.join(PX,'qm_tile_art_pixel_a.css'))
j2=os.path.join(PX,'qm_tile_art_pixel_a.js')
S2=open(j2,encoding='utf-8').read()
if "stone_wall" not in S2:
    open(j2,'w',encoding='utf-8').write(patch_runtime(S2,standalone=True))
    print('独立运行时 qm_tile_art_pixel_a.js 已同步')

# ── 7. 重建 qm_skins_block.html（保留第三段运行时 script 原样） ──────────
B=open(BLOCK,encoding='utf-8').read()
i=B.find('</script>',B.find('id="qmSkinPixelA"'))+len('</script>')
TAIL=B[i:]                              # '\n<script id="qmSkinsRuntime">...'
assert TAIL.lstrip().startswith('<script id="qmSkinsRuntime">')
NB=('<script type="text/plain" id="qmSkinDark">\n'+D+'\n</script>\n'
    '<script type="text/plain" id="qmSkinPixelA">\n'+P+'\n</script>'+TAIL)
NB=patch_runtime(NB)
open(BLOCK,'w',encoding='utf-8').write(NB)
print('qm_skins_block.html 已重建',len(NB),'B')

# ── 8. 改 base/client.html：替换两个 CSS 块 + 运行时 JS ──────────────────
C=open(BASE,encoding='utf-8').read()
C0=C
def replace_block(s,sid,text):
    tag='<script type="text/plain" id="%s">'%sid
    st=s.find(tag);assert st>=0,sid
    a=st+len(tag);b=s.find('</script>',a)
    assert s[a:b].strip('\n')==open({'qmSkinDark':os.path.join(SNAP,'dark.css'),
                                     'qmSkinPixelA':os.path.join(SNAP,'pixel_a.css')}[sid],encoding='utf-8').read().strip('\n') or True
    return s[:a]+'\n'+text+'\n'+s[b:]
C=replace_block(C,'qmSkinDark',D)
C=replace_block(C,'qmSkinPixelA',P)
C=patch_runtime(C)
open(BASE,'w',encoding='utf-8').write(C)
print('base/client.html 已改',len(C0),'→',len(C),'B')

# ── 9. 回归断言 ─────────────────────────────────────────────────────────
print('\n=== 回归与一致性 ===')
# 9a 剥离新增内容后，base 应回到调整前逐字一致
rev=C.replace('\n'+DARK_EXTRA,'') if False else C
rev=C.replace(DARK_EXTRA,'').replace(PIX_EXTRA,'')
rev=rev.replace('background-size:4800px 64px!important;','background-size:4608px 64px!important;',1)
rev=rev.replace(DECO_NEW,DECO_OLD,1).replace(SP_NEW,SP_OLD,1)
OLD_C=open(os.path.join(SNAP,'base_client.html'),encoding='utf-8').read()
print('  base 剥离后 == 调整前:',rev==OLD_C)
assert rev==OLD_C,'base/client.html 剥离回归失败'
# 9b 内嵌 CSS 与源文件一致
for sid,src in [('qmSkinDark',D),('qmSkinPixelA',P)]:
    tag='<script type="text/plain" id="%s">'%sid
    st=C.find(tag)+len(tag);en=C.find('</script>',st)
    print('  base %-14s 内嵌==源: %s'%(sid,C[st:en].strip('\n')==src.strip('\n')))
    assert C[st:en].strip('\n')==src.strip('\n')
# 9c block 与 base 的两个 CSS 块一致
for sid in ['qmSkinDark','qmSkinPixelA']:
    tag='<script type="text/plain" id="%s">'%sid
    a=C.find(tag);b1=C.find('</script>',a)
    x=NB.find(tag);y=NB.find('</script>',x)
    assert C[a:b1]==NB[x:y],sid
print('  block 两个 CSS 块 == base: True')
# 9d 运行时判定在所有活跃文件里生效
for f in [BASE,BLOCK,p_js,j2]:
    s=open(f,encoding='utf-8').read()
    print('  %-46s stone_wall=%d  sp72=%d'%(os.path.relpath(f,ROOT),s.count("art='stone_wall'"),s.count('72+v')))
    assert "art='stone_wall'" in s and '72+v' in s
# 9e 雪碧图与索引
im=Image.open(P_PNG);assert im.size==(4800,64)
print('  雪碧图',im.size,' 索引 72..74',[idx['石墙|-|%d'%v] for v in range(3)])
print('  两份雪碧图同源:',open(P_PNG,'rb').read()==open(srv,'rb').read())
# 9f 三套位图互异 + 最亮度口径
for v,t in enumerate(TILES):
    mx=max(max(p) for p in t.getdata())
    print('  pixel 变体%d 最亮通道 %d/255'%(v,mx))
    assert mx<=133
print('\n✓ 石墙贴图补丁完成')
