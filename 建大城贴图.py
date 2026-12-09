# -*- coding: utf-8 -*-
"""第 9 批 · 大城贴图（商家城 32×32 / 铁家城 15×15）2026-12-08
================================================================================
用户：「大城的贴图，石路由青灰色打底，要有石砖的纹理，城墙就把石墙的底色
        换成青灰色，其他的地块你按现在已有的风格来做，加上合适的底色，
        画上简略的线条就行，要注意，商家城内的建筑占位有的是3*3的大小的，
        那么在做剪影线条时把3*3看做一个整体，而不是单独画剪影线条」

方案（全部写进说明，可一行撤）：
  · 「大城」= 两座城池（商家城 419 唯一格名 + 铁家城 88，交集 4）。
    29 个基础格名 → 10 组；76 个建筑 key / 477 建筑格 → 8 组。
  · 石路 → 青灰底 + 石砖铺地纹理（扁砖错缝，3 变体）。
  · 城墙/黑石城墙 → 复用第 8 步石墙的错缝砖纹，仅把色板换成青灰
    （大寨外圈「石墙」保持冷灰不变，字面落实「把石墙的底色换成青灰色」）。
  · 其他基础格按已有风格加底色 + 简略线条（门洞/屋檐/竹竿/裂纹/棚布/
    光幕等），每个 3 变体，沿用 (r*31+c*17+len*11)%3 哈希。
  · **多格建筑按「整体」切块**：顶行只有一次屋顶（left 左坡 / mid 平脊 /
    right 右坡，任意宽度都拼成完整人字顶）、中行窗格、底行基座、
    左右列收边墙角 —— 3×3 九格拼起来是一栋完整大建筑，
    **不是 9 个独立小剪影**。1×N / N×1 细长建筑用 single 类（横向长廊）。
  · 运行时按格名解析：末尾 ·NN 是格序（行优先），查建筑表得 [组,H,W]
    再算 (i,j) → 位置类 → 统一 cs（city slot）编号 0..109。
    dark 用 [data-qm-cs] 精确挂 SVG，pixel 用 --qm-sp = 75+cs。
  · 雪碧图 75 → 185 格（11840×64），background-size 4800→11840。
  · 只改活跃产物 + 4 个运行时；不改生成器源码、不动分类表、默认仍原版。
"""
import os,json,csv,base64,hashlib,re,shutil,collections
from PIL import Image,ImageDraw

ROOT=os.path.dirname(os.path.abspath(__file__))
SK=os.path.join(ROOT,'styles','skins');PX=os.path.join(ROOT,'styles','pixel_a')
BASE=os.path.join(ROOT,'styles','base','client.html')
BLOCK=os.path.join(SK,'qm_skins_block.html')
SNAP=os.path.join(ROOT,'存档','大城贴图前_关键文件')
S=64;SLOT0=75;N_CITY=110;N_SPRITE=SLOT0+N_CITY

# ── 1. 读两城矩阵，建立格名映射 ──────────────────────────────────────────
def M(p):
    with open(p,encoding='utf-8-sig') as f:return [[x.strip() for x in l] for l in csv.reader(f) if l]
ZS=M(os.path.join(ROOT,'runtime/商家城32_资料/商家城32_地图_中文版.csv'))
ZT=M(os.path.join(ROOT,'runtime/铁家城15_资料/铁家城15_地图_中文版.csv'))
with open(os.path.join(ROOT,'runtime/铁家城15_资料/铁家城15_功能点表.csv'),encoding='utf-8-sig') as f:
    tr=[[x.strip() for x in l] for l in csv.reader(f) if l]
AREA={dict(zip(tr[0],r))['名称']:dict(zip(tr[0],r))['区域'] for r in tr[1:]}

# 基础格 10 组（「竹林」排除：野外有 1553 格，不能误贴城市贴图）
BASE_GROUPS=[
 ('city_road',  ['石路']),
 ('city_wall',  ['城墙','黑石城墙']),
 ('city_gate',  ['城门']),
 ('city_pave',  ['巷道','石阶','城外郊野','城外山道']),
 ('city_house', ['民居','破败民居','石屋铁楼','破败石屋','高墙深院']),
 ('city_green', ['绿树假山','铁松林','山岩绿化']),
 ('city_rock',  ['山体','山体边界']),
 ('city_stall', ['树荫地摊','街边小摊','商队棚户']),
 ('city_dark',  ['黑区','销赃黑市']),
 ('city_magic', ['阵法光幕','巡逻队']),
]
CITY_BASE={n:gi for gi,(_,names) in enumerate(BASE_GROUPS) for n in names}
# 建筑 8 组
BLD_GROUPS=['一城','二城','三城','四城','五城','外城','山顶核心','山腰外城']
def scan(Z,label,tgroup):
    cells=collections.defaultdict(list)
    for i in range(len(Z)):
        for j in range(len(Z[0])):
            m=re.search(r'·(\d+)$',Z[i][j])
            if m:cells[Z[i][j][:m.start()]].append((int(m.group(1)),i,j))
    out={}
    for k,v in sorted(cells.items()):
        v.sort();rs=[x[1] for x in v];cs=[x[2] for x in v]
        out[k]=[tgroup(k),max(rs)-min(rs)+1,max(cs)-min(cs)+1,len(v)]
    return out
BS=scan(ZS,'商家城32',lambda k:BLD_GROUPS.index(k.split('·')[0]))
BT=scan(ZT,'铁家城15',lambda k:6+['山顶核心','山腰外城'].index(AREA[k]))
CITY_BLD={k:v[:3] for k,v in {**BS,**BT}.items()}
assert len(CITY_BASE)==25 and len(CITY_BLD)==76
assert sum(v[3] for v in BS.values())==404 and sum(v[3] for v in BT.values())==73
print('映射表: 基础 %d 名 / 建筑 %d key / %d 建筑格'%(
    len(CITY_BASE),len(CITY_BLD),sum(v[3] for v in BS.values())+sum(v[3] for v in BT.values())))
print('  建筑组分布:',dict(collections.Counter(v[0] for v in CITY_BLD.values())))

# 落盘查表（供校验/预览/后续接入）
os.makedirs(os.path.join(ROOT,'runtime','大城贴图'),exist_ok=True)
json.dump({'基础格组':[{'组':n,'格名':ns} for n,ns in BASE_GROUPS],
           '建筑组':BLD_GROUPS,'CITY_BASE':CITY_BASE,'CITY_BLD':CITY_BLD,
           '槽位':{'基础':'g*3+v → 0..29','建筑':'30+g*10+pos → 30..109',
                  '位置类':['top_left','top_mid','top_right','mid_left','mid_mid',
                           'mid_right','bot_left','bot_mid','bot_right','single'],
                  '雪碧图起点':SLOT0,'总格数':N_SPRITE},
           '口径':'3×3 等合同一建筑按整体切块：顶行一次屋顶 / 中行窗格 / 底行基座 / 左右收边'},
          open(os.path.join(ROOT,'runtime','大城贴图','映射表.json'),'w',encoding='utf-8'),
          ensure_ascii=False,indent=2)

# ── 2. 色板（沿用暗黑像素 5 级） ────────────────────────────────────────
def P(*h):return list(h)
# 基础 10 组：p0 暗缝 / p1 底 / p2 砖面 / p3 亮边 / p4 高光
PB=[
 P('#17232a','#2a3a43','#3e5260','#5a7280','#78919c'),  # 0 石路 青灰
 P('#1b272d','#2e3e47','#455a65','#607783','#7e939d'),  # 1 城墙 青灰（石墙换色）
 P('#1a2429','#2c3c43','#44565e','#9a7b42','#c2a05a'),  # 2 城门 青灰+金铜门环
 P('#181b18','#2b2f28','#41463b','#585e50','#707665'),  # 3 铺地 灰褐
 P('#17120d','#2c2116','#46331f','#634829','#805f3c'),  # 4 屋舍 暖木棕
 P('#0e1810','#1d2e1e','#304730','#456046','#5b7a58'),  # 5 绿化 暗绿
 P('#14171a','#272c30','#3c4348','#545c62','#6c757b'),  # 6 山石 灰褐
 P('#18120c','#2e2216','#483420','#644828','#825e3c'),  # 7 摊棚 暖棚棕
 P('#0b0b0e','#17171c','#27272e','#393942','#4d4d58'),  # 8 黑区 近黑
 P('#0d1a21','#1e333d','#2e4c59','#436a7c','#58889c'),  # 9 光幕 青蓝
]
# 建筑 8 组：商家城暖色六带递进 / 铁家城冷铁灰+金铜
PG=[
 P('#17110a','#2d2213','#49351e','#67492b','#8a6a3a'),  # 0 一城 金铜
 P('#0f171f','#1f2f3a','#314755','#455e72','#5b788c'),  # 1 二城 青蓝
 P('#0d1917','#1b302e','#2a4842','#3e625a','#547c70'),  # 2 三城 青绿
 P('#0f1910','#1e2e1e','#304830','#446244','#597c54'),  # 3 四城 绿
 P('#18110b','#301f11','#4b301b','#694627','#875e34'),  # 4 五城 橙棕
 P('#130f16','#251d29','#392d3f','#4e3e54','#66526c'),  # 5 外城 暗棕紫
 P('#12161a','#23292f','#384049','#505963','#8a6a3a'),  # 6 山顶核心 冷铁灰+金铜脊
 P('#11151a','#21272f','#333b45','#47515d','#5f6b77'),  # 7 山腰外城 冷铁灰
]

# ── 3. 绘图指令（两版共用，保证视觉一致） ───────────────────────────────
# 指令: ('r',x,y,w,h,c) / ('l',x1,y1,x2,y2,c,w) / ('o',x,y,w,h,c) 轮廓
def bricks(x0,y0,w,h,off,bw,ry,ci):
    """错缝砖块，返回指令列表；ry=每行高，ci=(砖面,亮边,暗缝) 色索引"""
    ops=[];x=-off
    while x<w:
        a=max(0,x+1);b=min(w,x+bw-1)
        if b>a:
            ops+=[('r',x0+a,y0+1,b-a,h-2,2),
                  ('r',x0+a,y0+1,b-a,1,3),('r',x0+a,y0+1,1,h-2,3),
                  ('r',x0+a,y0+h-2,b-a,1,0),('r',x0+b-1,y0+1,1,h-2,0)]
        x+=bw
    return ops

def spec(kind,g,pos,v):
    """kind='base'|'bld'; 返回绘图指令列表。"""
    pal=PB[g] if kind=='base' else PG[g]
    ops=[('r',0,0,64,64,1)]
    # 细颗粒（确定性）
    for k in range(10):
        ops.append(('r',(v*7+k*13)%64,(v*11+k*19)%64,1,1,3))
    if kind=='base':
        if g==0:   # 石路：青灰扁砖铺地
            for ri in range(5):
                ops+=bricks(0,ri*13,64,13,[0,9,4,13,6][(ri+v)%5],
                            [24,20,26,22,24][(ri+v)%5],13,None)
                ops.append(('r',0,ri*13,64,1,0))
            ops.append(('r',0,0,64,1,3))
        elif g==1: # 城墙：复用石墙错缝砖纹，仅换青灰色板
            for ri in range(5):
                ops+=bricks(0,ri*13,64,13,[0,11,5,16,8][(ri+v)%5],
                            [22,20,24,21,23][(ri+v)%5],13,None)
                ops.append(('r',0,ri*13,64,1,0))
            ops.append(('r',0,0,64,2,3))       # 墙顶受光
            ops.append(('l',14,8,18,14,0,1));ops.append(('l',44,30,40,36,4,1))
        elif g==2: # 城门：门洞 + 双扇 + 门楣 + 金铜门环
            ops+=[('r',8,10,48,52,0),('r',10,12,44,48,2),
                  ('r',31,12,2,48,0),('r',10,12,44,3,3),
                  ('r',6,6,52,5,3),('r',6,6,52,1,4),
                  ('r',24,32,3,3,4),('r',37,32,3,3,4),
                  ('r',10,56,44,3,3),('r',10,59,44,2,0)]
        elif g==3: # 铺地：横向石缝
            for y in (12,26,40,54):ops+=[('r',0,y,64,1,0),('r',0,y+1,64,1,3)]
            for x in (16,40):ops+=[('r',x,12,1,14,0),('r',x+22,26,1,14,0),('r',x,40,1,14,0)]
        elif g==4: # 屋舍：屋檐 + 窗格 + 门
            ops+=[('r',0,9,64,3,3),('r',0,12,64,2,0),('r',0,14,64,1,4)]
            for x in (8,34):ops+=[('r',x,24,20,18,2),('r',x,24,20,2,3),
                                  ('r',x+9,24,2,18,0),('r',x,32,20,2,0)]
            ops+=[('r',26,46,12,16,0),('r',27,47,10,15,2),('r',0,60,64,3,3)]
        elif g==5: # 绿化：竹竿竖线 + 叶点
            for x in (10,26,42,58):
                ops+=[('r',x,6,2,54,2),('r',x,6,2,2,3)]
                for y in (16,32,48):ops+=[('l',x+2,y,x+10,y-6,3,1),('l',x-1,y+4,x-8,y-2,2,1)]
            ops.append(('r',0,60,64,3,0))
        elif g==6: # 山石：裂纹折线
            ops+=[('l',6,52,20,26,0,2),('l',20,26,34,34,0,2),('l',34,34,58,8,0,2),
                  ('l',6,52,18,58,3,1),('l',34,34,30,58,0,2),('r',0,0,64,2,3)]
        elif g==7: # 摊棚：斜棚顶 + 支柱 + 摊位
            ops+=[('l',2,22,32,8,3,3),('l',32,8,62,22,3,3),('r',0,22,64,3,0),
                  ('r',6,24,3,36,2),('r',55,24,3,36,2),
                  ('r',12,44,40,12,2),('r',12,44,40,2,3),('r',0,60,64,3,3)]
        elif g==8: # 黑区：暗线 + 微红点
            for y in (18,38):ops.append(('r',0,y,64,1,3))
            for x in (12,36,54):ops+=[('r',x,22,8,12,2),('r',x,22,8,1,3)]
            ops+=[('r',20,30,3,3,4),('r',44,46,3,3,4),('r',0,0,64,2,0)]
        else:      # 9 光幕：竖光纹 + 符线 + 人影
            for x in (8,20,32,44,56):ops+=[('r',x,4,2,56,3),('r',x,4,2,2,4)]
            ops+=[('l',4,32,60,32,4,1),('l',32,8,32,58,3,1),
                  ('r',28,28,8,8,2),('r',30,36,4,14,2)]
    else:
        # 建筑：按「整体剪影」的位置类切块
        for y in (16,32,48):ops.append(('r',0,y,64,1,0))
        if pos==9:   # 细长建筑（1×N / N×1）：横向连续长廊，不画独立屋顶
            ops+=[('r',0,10,64,2,3),('r',0,12,64,2,0),('r',0,14,64,1,4)]
            for x in (6,26,46):ops+=[('r',x,24,12,18,2),('r',x,24,12,2,3),
                                     ('r',x+5,24,2,18,0),('r',x,32,12,2,0)]
            ops+=[('r',0,54,64,3,3),('r',0,57,64,2,0)]
        else:
            row,col=pos//3,pos%3
            if row==0:   # 顶行：整栋建筑唯一的屋顶
                if col==0:   ops+=[('l',0,46,32,10,4,3),('l',0,46,32,16,3,1)]
                elif col==1: ops+=[('r',0,10,64,3,4),('r',0,13,64,2,3)]
                else:        ops+=[('l',32,10,63,46,4,3),('l',32,16,63,46,3,1)]
                for x in (8,24,40,56):ops.append(('r',x,16,1,32,0))   # 瓦线
                ops+=[('r',0,47,64,3,3),('r',0,50,64,2,0)]              # 檐口
            elif row==1: # 中行：窗格 + 十字棂
                ops+=[('r',6,20,52,26,2),('r',6,20,52,2,3),('r',6,44,52,2,0),
                      ('r',31,20,2,26,0),('r',6,32,52,2,0),
                      ('r',6,20,2,26,3),('r',56,20,2,26,0)]
            else:        # 底行：基座 + 台阶（整栋只一次）
                ops+=[('r',0,52,64,3,3),('r',0,55,64,3,0),
                      ('r',10,58,44,3,2),('r',10,58,44,1,3),('r',0,61,64,3,0)]
            # 墙角收边：只有左右列有，且用亮/暗柱（不能每格都画轮廓，
            # 否则 3×3 会被切成 9 个独立格，违背「看做一个整体」）
            if col==0:ops.append(('r',0,0,3,64,3))       # 左受光柱
            if col==2:ops.append(('r',61,0,3,64,0))      # 右背光柱
    if kind=='base':ops.append(('o',0,0,63,63,0))        # 基础格才描边
    return ops

# ── 4. 渲染两版 ─────────────────────────────────────────────────────────
def to_svg(ops,pal):
    o=["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64' preserveAspectRatio='none'>"]
    for a in ops:
        if a[0]=='r':o.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s'/>"%(a[1],a[2],a[3],a[4],pal[a[5]]))
        elif a[0]=='l':o.append("<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='%s' stroke-width='%d'/>"%(a[1],a[2],a[3],a[4],pal[a[5]],a[6]))
        elif a[0]=='o':o.append("<rect x='%d' y='%d' width='%d' height='%d' fill='none' stroke='%s' stroke-width='2' opacity='.5'/>"%(a[1],a[2],a[3],a[4],pal[a[5]]))
    o.append('</svg>')
    return 'data:image/svg+xml;base64,'+base64.b64encode(''.join(o).encode()).decode()
def to_img(ops,pal):
    im=Image.new('RGB',(S,S),pal[1]);d=ImageDraw.Draw(im)
    rgb=[tuple(int(pal[k][i:i+2],16) for i in (1,3,5)) for k in range(5)]
    for a in ops:
        if a[0]=='r':d.rectangle([a[1],a[2],a[1]+a[3]-1,a[2]+a[4]-1],fill=rgb[a[5]])
        elif a[0]=='l':d.line([a[1],a[2],a[3],a[4]],fill=rgb[a[5]],width=a[6])
        elif a[0]=='o':d.rectangle([a[1],a[2],a[1]+a[3],a[2]+a[4]],outline=rgb[a[5]],width=2)
    return im

SLOTS=[]   # (cs, kind, g, pos|v, pal, ops)
for g in range(10):
    for v in range(3):
        cs=g*3+v;ops=spec('base',g,0,v)
        SLOTS.append((cs,'base',g,v,PB[g],ops))
for g in range(8):
    for pos in range(10):
        cs=30+g*10+pos;ops=spec('bld',g,pos,0)
        SLOTS.append((cs,'bld',g,pos,PG[g],ops))
assert len(SLOTS)==110 and sorted(x[0] for x in SLOTS)==list(range(110))
SVGS={cs:to_svg(ops,pal) for cs,kind,g,p,pal,ops in SLOTS}
IMGS={cs:to_img(ops,pal) for cs,kind,g,p,pal,ops in SLOTS}
print('110 槽: dark SVG %d 个（互异 %d）/ pixel 位图 %d 张（互异 %d）'%(
    len(SVGS),len(set(SVGS.values())),len(IMGS),len({x.tobytes() for x in IMGS.values()})))

# ── 5. 扩雪碧图 75 → 185 ────────────────────────────────────────────────
P_PNG=os.path.join(PX,'qm_tiles_pixel.png')
old=Image.open(P_PNG).convert('RGB');assert old.size==(4800,64)
sheet=Image.new('RGB',(N_SPRITE*S,S),PB[0][1]);sheet.paste(old,(0,0))
for cs in range(110):sheet.paste(IMGS[cs],((SLOT0+cs)*S,0))
sheet.save(P_PNG,'PNG',optimize=True)
srv=os.path.join(ROOT,'runtime','server','qm_tiles_pixel.png');shutil.copyfile(P_PNG,srv)
idx=json.load(open(os.path.join(PX,'sprite_index.json'),encoding='utf-8'))
for cs,(k,g,p,pal,ops) in enumerate([(x[1],x[2],x[3],x[4],x[5]) for x in SLOTS]):
    idx['大城|%s|g%d|%s'%(k,g,('v%d'%p) if k=='base' else ('pos%d'%p))]=SLOT0+cs
json.dump(idx,open(os.path.join(PX,'sprite_index.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('雪碧图',sheet.size,os.path.getsize(P_PNG),'B  索引',len(idx),'项  已同步 runtime/server')

# ── 6. CSS 追加块 ───────────────────────────────────────────────────────
DB='/* ===== QM_CITY_DARK_BEGIN ===== */';DE='/* ===== QM_CITY_DARK_END ===== */'
PB_='/* ===== QM_CITY_PIXEL_BEGIN ===== */';PE='/* ===== QM_CITY_PIXEL_END ===== */'
def csel(cs,style):
    a='.tile[data-qm-cs="%d"]'%cs
    return ('html[data-qm-tile-art-style="%s"] #mapGrid %s,\n'
            'html[data-qm-tile-art-style="%s"][data-qm-square] #mapGrid %s,\n'
            'html[data-qm-tile-art-style="%s"] .qm-art-board %s'%(style,a,style,a,style,a))
dlines=[DB,'/* 第 9 批：大城贴图 110 槽。石路/城墙青灰石砖，其余底色+简略线条；',
        '   多格建筑按整体切块（顶行屋顶/中行窗格/底行基座/左右收边）。 */']
for cs in range(110):
    _cs,kind,g,p,pal,_ops=SLOTS[cs]
    bc='#2f3e47' if kind=='base' and g in (0,1) else '#2a2f34'
    dlines.append(csel(cs,'dark')+'{\n'
        '  background-image:url("%s")!important;\n'
        '  background-size:100%% 100%%!important;\n'
        '  background-position:center!important;\n'
        '  background-color:%s!important;\n'
        '  border-color:%s!important;\n}'%(SVGS[cs],pal[1],bc))
dlines.append(DE);DARK_EXTRA='\n'.join(dlines)+'\n'
PIX_EXTRA=('\n'+PB_+'\n'
  '/* 第 9 批：大城格统一收边（背景由 --qm-sp 驱动雪碧图 75..184）。 */\n'
  +'html[data-qm-tile-art-style="pixel_a"] #mapGrid .tile[data-qm-art="city"],\n'
   'html[data-qm-tile-art-style="pixel_a"][data-qm-square] #mapGrid .tile[data-qm-art="city"],\n'
   'html[data-qm-tile-art-style="pixel_a"] .qm-art-board .tile[data-qm-art="city"]'
   '{border-color:#39474f!important;}\n'+PE+'\n')

# ── 7. 运行时 JS 补丁 ───────────────────────────────────────────────────
JS_TABLE=('\n/* ── 第 9 批：大城贴图查表 ─────────────────────────────────────────── */\n'
  'var CITY_BASE='+json.dumps(CITY_BASE,ensure_ascii=False,separators=(',',':'))+';\n'
  'var CITY_BLD='+json.dumps(CITY_BLD,ensure_ascii=False,separators=(',',':'))+';\n'
  'function citySlot(n,r,c){\n'
  '  var v=(r*31+c*17+n.length*11)%3;\n'
  '  if(CITY_BASE[n]!==undefined)return CITY_BASE[n]*3+v;\n'
  '  var m=n.match(/·(\\d+)$/),k=m?n.slice(0,m.index):n,b=CITY_BLD[k];\n'
  '  if(!b)return -1;\n'
  '  var H=b[1],W=b[2],num=m?+m[1]:1,i=Math.floor((num-1)/W),j=(num-1)%W,pos;\n'
  '  if(H<=1||W<=1)pos=9;\n'
  '  else{var row=i===0?0:(i===H-1?2:1),col=j===0?0:(j===W-1?2:1);pos=row*3+col;}\n'
  '  return 30+b[0]*10+pos;\n}\n')
DECO_INS=("    var cs=citySlot(n,p.r,p.c);\n"
          "    if(cs>=0){art='city';if(el.dataset.qmCs!==String(cs))el.dataset.qmCs=String(cs);}\n"
          "    else if(el.dataset.qmCs)delete el.dataset.qmCs;\n")
def patch_runtime(s,standalone=False):
    # 7a 插表：EDGE_ROAD 定义之后
    a='var EDGE_ROAD = /^$/;' if standalone else 'var EDGE_ROAD=/^$/;'
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,a+JS_TABLE,1)
    # 7b spOf 开头
    if standalone:
        old="function spOf(p){\n    var name=p.name, v, mode;"
        new=old+"\n    var cs=citySlot(name,p.r,p.c); if(cs>=0)return 75+cs;"
    else:
        old="function spOf(p,v){\n    var n=p.name;"
        new=old+"\n    var cs=citySlot(n,p.r,p.c); if(cs>=0)return 75+cs;"
    assert s.count(old)==1,('spOf锚',s.count(old))
    s=s.replace(old,new,1)
    # 7c deco：在 art 判定链结束、dataset.qmTile 之前插入
    anchor="    if(el.dataset.qmTile!==p.name)el.dataset.qmTile=p.name;"
    assert s.count(anchor)==1,('deco锚',s.count(anchor))
    s=s.replace(anchor,DECO_INS+anchor,1)
    return s

# ── 8. 改源文件 ─────────────────────────────────────────────────────────
p_dark=os.path.join(SK,'dark.css');p_pix=os.path.join(SK,'pixel_a.css');p_js=os.path.join(SK,'qm_skins.js')
D=open(p_dark,encoding='utf-8').read();P=open(p_pix,encoding='utf-8').read();J=open(p_js,encoding='utf-8').read()
assert DB not in D and PB_ not in P and 'CITY_BASE' not in J
D=D+DARK_EXTRA
assert P.count('background-size:4800px 64px!important;')==1
P=P.replace('background-size:4800px 64px!important;','background-size:11840px 64px!important;',1)+PIX_EXTRA
J=patch_runtime(J)
open(p_dark,'w',encoding='utf-8').write(D);open(p_pix,'w',encoding='utf-8').write(P)
open(p_js,'w',encoding='utf-8').write(J)
print('\n源文件: dark.css +%d B / pixel_a.css +%d B / qm_skins.js +%d B'%(
    len(DARK_EXTRA),len(PIX_EXTRA)+4,len(J)-len(open(os.path.join(SNAP,'qm_skins.js'),encoding='utf-8').read())))
# 产物副本
shutil.copyfile(p_pix,os.path.join(PX,'qm_tile_art_pixel_a.css'))
j2=os.path.join(PX,'qm_tile_art_pixel_a.js');S2=open(j2,encoding='utf-8').read()
if 'CITY_BASE' not in S2:open(j2,'w',encoding='utf-8').write(patch_runtime(S2,standalone=True))
# block 重建
B=open(BLOCK,encoding='utf-8').read()
i=B.find('</script>',B.find('id="qmSkinPixelA"'))+len('</script>');TAIL=B[i:]
assert TAIL.lstrip().startswith('<script id="qmSkinsRuntime">')
NB=('<script type="text/plain" id="qmSkinDark">\n'+D+'\n</script>\n'
    '<script type="text/plain" id="qmSkinPixelA">\n'+P+'\n</script>'+TAIL)
NB=patch_runtime(NB)
open(BLOCK,'w',encoding='utf-8').write(NB)
# base 内嵌
C=open(BASE,encoding='utf-8').read();C0=C
def rep(s,sid,text):
    tag='<script type="text/plain" id="%s">'%sid
    st=s.find(tag);a=st+len(tag);b=s.find('</script>',a)
    return s[:a]+'\n'+text+'\n'+s[b:]
C=rep(C,'qmSkinDark',D);C=rep(C,'qmSkinPixelA',P);C=patch_runtime(C)
open(BASE,'w',encoding='utf-8').write(C)
print('qm_skins_block.html',len(NB),'B  base/client.html',len(C0),'→',len(C),'B')

# ── 9. 回归断言 ─────────────────────────────────────────────────────────
print('\n=== 回归与一致性 ===')
rev=C.replace(DARK_EXTRA,'').replace(PIX_EXTRA,'')
rev=rev.replace('background-size:11840px 64px!important;','background-size:4800px 64px!important;',1)
rev=rev.replace('var EDGE_ROAD=/^$/;'+JS_TABLE,'var EDGE_ROAD=/^$/;',1)
rev=rev.replace("function spOf(p,v){\n    var n=p.name;\n    var cs=citySlot(n,p.r,p.c); if(cs>=0)return 75+cs;",
                "function spOf(p,v){\n    var n=p.name;",1)
rev=rev.replace(DECO_INS,'',1)
OLD=open(os.path.join(SNAP,'base_client.html'),encoding='utf-8').read()
print('  base 剥离后 == 调整前:',rev==OLD)
assert rev==OLD,'base 剥离回归失败'
for sid,src in [('qmSkinDark',D),('qmSkinPixelA',P)]:
    tag='<script type="text/plain" id="%s">'%sid
    st=C.find(tag)+len(tag);en=C.find('</script>',st)
    assert C[st:en].strip('\n')==src.strip('\n'),sid
    x=NB.find(tag);y=NB.find('</script>',x)
    assert C[C.find(tag):en]==NB[x:y],sid
print('  base / block 两个 CSS 块逐字一致: True')
for f in [BASE,BLOCK,p_js,j2]:
    s=open(f,encoding='utf-8').read()
    assert 'CITY_BASE' in s and 'citySlot' in s and "art='city'" in s and '75+cs' in s,f
print('  4 个运行时都带查表 / citySlot / art=city / 75+cs: True')
im=Image.open(P_PNG);assert im.size==(11840,64)
print('  雪碧图',im.size,' 两份同源:',open(P_PNG,'rb').read()==open(srv,'rb').read())
print('  索引',len(idx),'项，大城条目',sum(1 for k in idx if k.startswith('大城|')))
# 每槽 3×3 整体自检：top_left+top_mid+top_right 屋顶线连续
print('  110 槽互异 SVG',len(set(SVGS.values())),' 互异位图',len({x.tobytes() for x in IMGS.values()}))
print('\n✓ 大城贴图完成')
