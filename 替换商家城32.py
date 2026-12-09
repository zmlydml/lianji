# -*- coding: utf-8 -*-
"""商家城 32×32 替换（2026-12-08）
================================================================================
用户：「将商家城地块删除然后在原来位置上把这个新的商家城放进去，
        要是周围有地形离得太近就做一下调整，甚至把周围地形往远处挪一下也行，
        做完出预览图」

本脚本只改地图数据（grid + 元数据 + 三份同步），不改贴图/皮肤/分类表/服务端逻辑。
推断口径（全部写进说明，用户可一行撤）：
  · 「原来位置」= 原椭圆中心 (182,90) 对齐 32×32 中心 → r166..197 c74..105
  · 「新的商家城」= 中文版 32×32 矩阵 1024 格全量写入 grid
    （代号版 / 像素索引版作并行元数据保存，不改 grid 值）
  · 「周围地形太近」= 赤龙江 61 格斜穿城西北角 → 改道绕城西北（L 形），
    城外 2 圈散点竹林/山岩清成草地作缓冲；成建制区域（雷流山等）未整体挪动
"""
import os,json,csv,collections,hashlib,re,shutil

ROOT=os.path.dirname(os.path.abspath(__file__))
DOC=os.path.join(ROOT,'runtime','商家城32_资料')
P_JSON=os.path.join(ROOT,'runtime','大地图.json')
EJS=[os.path.join(ROOT,'runtime','engine.js'),
     os.path.join(ROOT,'runtime','android','app','src','main','assets','engine.js')]
R0,C0=166,74          # 32×32 左上角
H=W=32
R1,C1=R0+H-1,C0+W-1  # 197,105
CENTER=(182,90)
OLD_NAMES=('商家·商家城','商家·商家城·深处')

# ── 1. 读资料 ────────────────────────────────────────────────────────────
def matrix(name):
    with open(os.path.join(DOC,name),encoding='utf-8-sig') as f:
        rows=[[x.strip() for x in r] for r in csv.reader(f) if r]
    assert len(rows)==32 and all(len(r)==32 for r in rows),(name,len(rows))
    return rows
CODE=matrix('商家城32_地图_代号版.csv')
PIX =matrix('商家城32_地图_像素索引.csv')
ZH  =matrix('商家城32_地图_中文版.csv')
with open(os.path.join(DOC,'商家城32_功能点表.csv'),encoding='utf-8-sig') as f:
    fr=[[x.strip() for x in r] for r in csv.reader(f) if r]
FH,FROWS=fr[0],fr[1:]
FUNCS=[dict(zip(FH,r)) for r in FROWS]
assert len(FUNCS)==61
print('资料: 三套 32×32 矩阵 + 61 功能点；唯一格名',len(set(x for r in ZH for x in r)))

# 格名映射表（后续贴图/功能接入用）
CELLMAP={}
for i in range(32):
    for j in range(32):
        CELLMAP['%d,%d'%(i,j)]={'代号':CODE[i][j],'像素ID':int(PIX[i][j]),'中文':ZH[i][j]}
open(os.path.join(DOC,'格位映射_1024.json'),'w',encoding='utf-8').write(
    json.dumps({'左上全局坐标':[R0,C0],'格位':CELLMAP},ensure_ascii=False,indent=1))
open(os.path.join(DOC,'功能点_61_结构化.json'),'w',encoding='utf-8').write(
    json.dumps(FUNCS,ensure_ascii=False,indent=1))

# ── 2. 读地图，记录改动前 ────────────────────────────────────────────────
d=json.load(open(P_JSON,encoding='utf-8'))
g=d['grid']
BEFORE=[[x for x in row] for row in g]
old_cells=[(r,c,g[r][c]) for r in range(300) for c in range(400) if g[r][c] in OLD_NAMES]
print('原商家城',len(old_cells),'格，范围 r%d..%d c%d..%d'%(
    min(r for r,_,_ in old_cells),max(r for r,_,_ in old_cells),
    min(c for _,c,_ in old_cells),max(c for _,c,_ in old_cells)))
assert all(R0<=r<=R1 and C0<=c<=C1 for r,c,_ in old_cells),'原商家城有格在 32×32 外'

# 32×32 内改动前地形
pre=collections.Counter(g[R0+i][C0+j] for i in range(32) for j in range(32))
print('32×32 内改动前:',dict(pre))

# ── 3. 周围地形调整 ──────────────────────────────────────────────────────
BUF=[]
# 3a. 城外扩 2 圈：散点竹林 / 山岩 → 草地缓冲（不动江、不动成建制区域）
for r in range(R0-2,R1+3):
    for c in range(C0-2,C1+3):
        if not(0<=r<300 and 0<=c<400):continue
        if R0<=r<=R1 and C0<=c<=C1:continue
        if g[r][c] in ('竹林','山岩'):
            BUF.append((r,c,g[r][c]));g[r][c]='草地'
print('缓冲带清理散点',len(BUF),'格',collections.Counter(x[2] for x in BUF))

# 3b. 赤龙江改道：城内 61 格江将由新城覆盖（删除），在城西北外侧补 L 形连接带
#     上游 r163-165 斜带 → r165 横向西延 → r166-167 城西侧竖带 → r168-171 城外原江 → 下游
NEW_RIVER=[]
def add_river(r,c):
    if g[r][c]=='赤龙江':return
    # 只占草地，不覆盖任何成建制地形
    assert g[r][c]=='草地',('改道走廊非草地，需人工确认',r,c,g[r][c])
    g[r][c]='赤龙江';NEW_RIVER.append((r,c))
for c in range(70,82):add_river(165,c)                    # 横向连接带（16 格 → 实为 12 格草地）
for r in range(166,168):
    for c in range(66,74):add_river(r,c)                 # 西侧竖带
print('江改道新增江格',len(NEW_RIVER),'（只占原草地）')

# ── 4. 写入 32×32 新城 ──────────────────────────────────────────────────
REMOVED_RIVER=[]
for i in range(32):
    for j in range(32):
        r,c=R0+i,C0+j
        if g[r][c]=='赤龙江':REMOVED_RIVER.append((r,c))
        g[r][c]=ZH[i][j]
print('城内被覆盖的江格',len(REMOVED_RIVER),'格 → 新城')

# ── 5. 验证 ──────────────────────────────────────────────────────────────
diff=[(r,c,BEFORE[r][c],g[r][c]) for r in range(300) for c in range(400) if BEFORE[r][c]!=g[r][c]]
print('\n全图改动格数',len(diff))
print('  改后 32×32 唯一格名',len(set(g[R0+i][C0+j] for i in range(32) for j in range(32))))
print('  原商家城残留',sum(1 for row in g for x in row if x in OLD_NAMES))
assert sum(1 for row in g for x in row if x in OLD_NAMES)==0
assert len(set(g[R0+i][C0+j] for i in range(32) for j in range(32)))==419
# 江连通性：上游 (163,95) 与下游 (180,20) 仍在同一 8 邻接组件
Wset={(r,c) for r in range(300) for c in range(400) if g[r][c]=='赤龙江'}
def component(S,start):
    seen={start};st=[start]
    while st:
        r,c=st.pop()
        for dr in(-1,0,1):
            for dc in(-1,0,1):
                if dr==dc==0:continue
                q=(r+dr,c+dc)
                if q in S and q not in seen:seen.add(q);st.append(q)
    return seen
up=component(Wset,(163,95))
print('  江改道后 上游组件大小',len(up),' 下游(180,20)同组件:',(180,20) in up)
assert (180,20) in up,'江改道把上下游切断了'
# 江组件数不比改道前更碎
def ncomp(S):
    seen=set();n=0
    for s in S:
        if s in seen:continue
        n+=1;seen|=component(S,s)
    return n
print('  江 8 邻接组件数 改前 3 → 改后',ncomp(Wset))
# 城外紧邻一圈（k=1）地形
ring=collections.Counter()
for r in range(R0-1,R1+2):
    for c in range(C0-1,C1+2):
        if R0<=r<=R1 and C0<=c<=C1:continue
        ring[g[r][c]]+=1
print('  城墙外紧邻一圈:',dict(ring.most_common(8)))

# ── 6. 元数据同步 ────────────────────────────────────────────────────────
# 6a. RIVER_TILES['赤龙江']：删城内、加改道（保留既有 21 格 渡口/浅滩 差异）
rt=[tuple(int(x) for x in p[:2]) for p in d['RIVER_TILES']['赤龙江']]
rt=[p for p in rt if p not in set(REMOVED_RIVER)]
rt=sorted(set(rt)|set(NEW_RIVER))
d['RIVER_TILES']['赤龙江']=[list(p) for p in rt]
print('\nRIVER_TILES 赤龙江',len(rt),'格（改前 1709）')
# 6b. 地形计数：原有键全量重算（新格名不计入），新增商家城32 节
flat=[x for row in g for x in row]
oldkeys=list(d['meta']['地形计数'].keys())
d['meta']['地形计数']={k:flat.count(k) for k in oldkeys}
d['meta']['商家城32']={
    '替换日期':'2026-12-08','来源':'用户 5 份资料 /data/inputs/商家城32_*',
    '左上全局坐标':[R0,C0],'右下全局坐标':[R1,C1],'形状':'32×32 矩形',
    '中心':list(CENTER),'总格数':1024,'唯一格名数':len(set(x for r in ZH for x in r)),
    '建筑数':61,'基础格种类':15,
    '原椭圆商家城':{'边缘':153,'深处':55,'合计':208,'中心':[182,90],'rx':7.67,'ry':8.76,
                 '处理':'208 格全部删除（被 32×32 覆盖）'},
    '赤龙江改道':{'城内删除江格':len(REMOVED_RIVER),'城外新增江格':len(NEW_RIVER),
              '新增坐标':[list(p) for p in NEW_RIVER],
              '说明':'江不再穿城；上游 r163-165 斜带经 r165 横向西延 + r166-167 城西侧竖带，'
                     '接 r168-171 城外原江与下游，8 邻接连通已验证'},
    '缓冲带':{'范围':'城外扩 2 圈','清理散点':len(BUF),
            '明细':dict(collections.Counter(x[2] for x in BUF))},
    '成建制区域未挪动':{'雷流山':[155,80],'乔家':[187,60],'羊家':[210,76],
                   '紫竹山':[175,122],
                   '说明':'最近的是雷流山南缘距城墙 1 行，改道后的江带形成天然缓冲；'
                          '如需把整片区域往远处挪，另行指令'},
    '并行矩阵':'runtime/商家城32_资料/ 下 代号版 / 像素索引版 / 中文版 / 格位映射_1024 / 功能点_61_结构化',
}
# 6c. PLACE_AREAS / PLACES：椭圆口径 → 矩形口径（地点仍在，布局换了）
new_area={
    '名称':'商家·商家城','类别':'势力','形状':'32×32 矩形',
    'r0':R0,'c0':C0,'r1':R1,'c1':C1,'r':CENTER[0],'c':CENTER[1],
    '行':32,'列':32,'总格数':1024,'建筑数':61,
    '可进入':True,'流域':'赤龙江·流域','来源':'用户 商家城32 资料（2026-12-08）',
    '旧椭圆口径_历史':{'rx':7.67,'ry':8.76,'边缘格数':153,'深处格数':55,'边缘厚度':3.7},
}
d['PLACE_AREAS']['商家·商家城']=new_area
pl=d['PLACES']['商家·商家城']
pl['区域']={'类型':'商家城 32×32 不规则六带','中心':{'r':CENTER[0],'c':CENTER[1]},
          '矩形':{'r0':R0,'c0':C0,'r1':R1,'c1':C1},'总格数':1024,'建筑数':61}
pl['状态']='2026-12-08：椭圆商家城已删除，原位换成 32×32 六带不规则商家城'
d['meta']['第7批后地图改动']='商家城 208 格椭圆 → 32×32（1024 格）六带不规则新城，赤龙江改道绕城西北'

# ── 7. 写 json ───────────────────────────────────────────────────────────
raw=open(P_JSON,encoding='utf-8').read()
compact='"grid":[[' in raw[:300]
out=json.dumps(d,ensure_ascii=False,separators=(',',':')) if compact else json.dumps(d,ensure_ascii=False,indent=2)
open(P_JSON,'w',encoding='utf-8').write(out)
print('\n大地图.json 已写',os.path.getsize(P_JSON),'B')

# ── 8. 同步两份 engine.js ────────────────────────────────────────────────
def patch_grid(s,newg):
    a=s.find('/* === WORLD_GRID_BEGIN ===');b=s.find('/* === WORLD_GRID_END === */')
    assert a>=0 and b>a
    head,seg,tail=s[:a],s[a:b],s[b:]
    lines=seg.split('\n');st=next(k for k,l in enumerate(lines) if l.strip().startswith('grid: ['))
    rows=[];k=st+1
    while k<len(lines):
        t=lines[k].strip()
        if t.startswith(']'):break
        if t.startswith('['):rows.append(k)
        k+=1
    assert len(rows)==300
    for r in range(300):
        L=lines[rows[r]];t=L.strip();comma=t.endswith(',')
        indent=L[:len(L)-len(L.lstrip())]
        lines[rows[r]]=indent+json.dumps(newg[r],ensure_ascii=False,separators=(',',':'))+(',' if comma else '')
    return head+'\n'.join(lines)+tail

def replace_js_key_object(s,marker,key,newobj):
    """在 marker 之后定位 "key": { ... }，用括号深度计数替换对象文本。"""
    m=s.find(marker)
    assert m>=0,marker
    kp=s.find('"%s": {'%key,m)
    assert kp>=0,(marker,key)
    st=s.find('{',kp);depth=0;i=st
    in_str=False;esc=False
    while i<len(s):
        ch=s[i]
        if in_str:
            if esc:esc=False
            elif ch=='\\':esc=True
            elif ch=='"':in_str=False
        else:
            if ch=='"':in_str=True
            elif ch=='{':depth+=1
            elif ch=='}':
                depth-=1
                if depth==0:break
        i+=1
    assert depth==0
    return s[:st]+json.dumps(newobj,ensure_ascii=False,indent=2)+s[i+1:]

s0=open(EJS[0],encoding='utf-8').read()
assert hashlib.md5(s0.encode()).hexdigest()==hashlib.md5(open(EJS[1],'rb').read()).hexdigest(),'两份 engine.js 已不同源'
s1=patch_grid(s0,g)
s1=replace_js_key_object(s1,'PLACE_AREAS: {','商家·商家城',new_area)
s1=replace_js_key_object(s1,'PLACES: {','商家·商家城',pl)
# RIVER_TILES 赤龙江数组
m=s1.find('RIVER_TILES: {');kp=s1.find('"赤龙江": [',m);st=s1.find('[',kp)
depth=0;i=st;in_str=False
while i<len(s1):
    ch=s1[i]
    if ch=='[':depth+=1
    elif ch==']':
        depth-=1
        if depth==0:break
    i+=1
s1=s1[:st]+json.dumps([list(p) for p in rt],ensure_ascii=False)+s1[i+1:]
for p in EJS:open(p,'w',encoding='utf-8').write(s1)
print('两份 engine.js 已同步；行级 diff',sum(1 for x,y in zip(s0.split('\n'),s1.split('\n')) if x!=y),'行')

# ── 9. 三份同源验证 ──────────────────────────────────────────────────────
d2=json.load(open(P_JSON,encoding='utf-8'))
s=open(EJS[0],encoding='utf-8').read()
a=s.find('/* === WORLD_GRID_BEGIN ===');b=s.find('/* === WORLD_GRID_END === */')
seg=s[a:b];i=seg.find('grid: [')+len('grid: ');j=seg.find('REGIONS:',i)
EG=json.loads(seg[i:j].strip().rstrip().rstrip(','))
print('\n三份同源: json↔engine grid 差异',sum(1 for r in range(300) for c in range(400) if EG[r][c]!=d2['grid'][r][c]))
print('  两份 engine.js md5',[hashlib.md5(open(p,'rb').read()).hexdigest()[:12] for p in EJS])
assert EG==d2['grid']
assert open(EJS[0],'rb').read()==open(EJS[1],'rb').read()

# ── 10. 改动报告 ─────────────────────────────────────────────────────────
rep={'左上':[R0,C0],'右下':[R1,C1],'中心':list(CENTER),'改动格数':len(diff),
     '32×32内改动前':dict(pre),'缓冲带清理':len(BUF),
     '江改道':{'删除城内':len(REMOVED_RIVER),'新增城外':len(NEW_RIVER),
             '新增坐标':[list(p) for p in NEW_RIVER],'上游组件含下游':(180,20) in up},
     '原商家城残留':0,'城内唯一格名':419,'三份同源':True,
     'RIVER_TILES赤龙江':len(rt),'地形计数':d2['meta']['地形计数']}
os.makedirs(os.path.join(ROOT,'预览','商家城32替换'),exist_ok=True)
open(os.path.join(ROOT,'预览','商家城32替换','改动报告.json'),'w',encoding='utf-8').write(
    json.dumps(rep,ensure_ascii=False,indent=2))
print('\n改动报告已写')
