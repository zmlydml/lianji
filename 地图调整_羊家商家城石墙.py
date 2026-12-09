# -*- coding: utf-8 -*-
"""第 8 步 · 地图调整（2026-12-08）
================================================================================
用户：「商家城那里，你把羊家往左边移，移到乔家下面差不多，
        然后把商家城也往下面移一点，3~6格差不多，，
        然后所有的大寨最外面一层，改为石墙，石墙的图格风格也一并做了，
        灰色打底，有石砖的纹理」
附 地块风格类型.txt（7 类 154 名，与既有分类表逐行一致）。

本脚本只动地图数据层（grid + 元数据 + 三份同步）；
石墙贴图由 `加石墙贴图.py` 单独做，两脚本互不覆盖。

口径（全部写进说明，可一行撤）：
  · 羊家「往左移到乔家下面差不多」= 只横向平移 c -16（76→60），
    r 保持 210。乔家中心 (187,60)，羊家新中心 (210,60) 正好在其正下方。
  · 商家城「往下面移一点 3~6 格」= 取中值 **k=5**，32×32 整体平移
    r166..197 → r171..202，c74..105 不变。实测 k=3/4/5 均无江/大寨冲突，
    k=6 会压到羊家原位 6 格；k=5 居中且最干净。
  · 空出的 r166..170 c74..105（5×32=160 格）恢复草地；
    赤龙江改道带在 c66..73 / r165..167，全在矩形西侧与上方，
    **江一格不动**，上下游连通不变。
  · 「所有的大寨最外面一层」= 分类表【大寨】12 个边缘名对应的 12 个区域，
    按 4 邻接定义边界（区域内且上下左右至少一邻不在区域内），
    每区 44 格 × 12 = **528 格** → 统一改成新格名「石墙」。
    城池（商家城/铁家城）不在「大寨」类，不加石墙。
  · 羊家先移动，再统一算边界（新位置的外层照样 44 格）。
"""
import os,json,collections,hashlib

ROOT=os.path.dirname(os.path.abspath(__file__))
P_JSON=os.path.join(ROOT,'runtime','大地图.json')
EJS=[os.path.join(ROOT,'runtime','engine.js'),
     os.path.join(ROOT,'runtime','android','app','src','main','assets','engine.js')]
BIG=['乔家','巴家','武家·武仪山','罗家·天蓝山','影宗','翼家',
     '蟾鸣山·贾家','池家','柴家·人烟山','夏家','羊家','侯家']
NAMES={b:{b,b+'·深处'} for b in BIG}
DS=5            # 商家城下移行数（3~6 内取中值）
DC=-16          # 羊家左移列数
OLD_R0,OLD_C0=166,74
NEW_R0,NEW_C0=OLD_R0+DS,OLD_C0

d=json.load(open(P_JSON,encoding='utf-8'))
g=d['grid'];BEFORE=[[x for x in row] for row in g]

# ── 1. 商家城 32×32 整体平移 ─────────────────────────────────────────────
MATRIX=[[g[OLD_R0+i][OLD_C0+j] for j in range(32)] for i in range(32)]
assert len(set(x for row in MATRIX for x in row))==419,'商家城矩阵不是 419 唯一名'
# 空出行内不能有江（上一轮改道带都在 c<74）
assert all('龙江' not in g[r][c] for r in range(OLD_R0,NEW_R0) for c in range(OLD_C0,OLD_C0+32))
# 新矩形内除「城自身格名」与草地外不得覆盖别的地形
CITYNAMES=set(x for row in MATRIX for x in row)
inv=collections.Counter(g[r][c] for r in range(NEW_R0,NEW_R0+32) for c in range(NEW_C0,NEW_C0+32)
                        if g[r][c] not in CITYNAMES)
print('商家城下移 k=%d：新矩形内非城地形 %s'%(DS,dict(inv)))
assert set(inv)<= {'草地'},'新矩形会覆盖非草地地形，终止'
# 清空旧矩形 → 写新矩形（顺序保证 r171..197 由矩阵重新写回）
for i in range(32):
    for j in range(32):g[OLD_R0+i][OLD_C0+j]='草地'
for i in range(32):
    for j in range(32):g[NEW_R0+i][NEW_C0+j]=MATRIX[i][j]
print('  商家城 r166..197 → r171..202；空出 160 格恢复草地；江未动')

# ── 2. 羊家左移（只搬属于羊家的 209 格，保留原位置里本来的草地/竹林） ───
SHEEP={(r,c):g[r][c] for r in range(300) for c in range(400)
       if g[r][c] in ('羊家','羊家·深处')}
assert len(SHEEP)==209
SHAPE=[(r,c,n) for (r,c),n in SHEEP.items()]
tgt=collections.Counter(g[r][c+DC] for r,c,_ in SHAPE)
print('\n羊家左移 dc=%d：目标区 %d 格改动前 %s'%(DC,len(SHAPE),dict(tgt.most_common(6))))
covered=[(r,c+DC,g[r][c+DC]) for r,c,_ in SHAPE if g[r][c+DC] not in ('草地','羊家','羊家·深处')]
print('  目标区被覆盖的非草地/非羊家格:',len(covered),covered[:6])
# 清原位（只清羊家格），写新位
for r,c,_ in SHAPE:g[r][c]='草地'
for r,c,n in SHAPE:g[r][c+DC]=n
print('  羊家中心 (210,76) → (210,60)，与乔家 (187,60) 同列、正下方 23 行')
# 元数据
for key in ('PLACES','PLACE_AREAS'):
    a=d[key]['羊家']
    if 'c' in a:a['c']=60
    if key=='PLACES' and isinstance(a.get('区域'),dict):
        if isinstance(a['区域'].get('中心'),dict):a['区域']['中心']['c']=60
    a['左移记录']={'原中心':[210,76],'新中心':[210,60],'平移':[0,-16],
                 '日期':'2026-12-08','依据':'用户「往左边移，移到乔家下面差不多」'}
pa=d['PLACE_AREAS']['羊家']
# 兼容旧字段（r/c/rx/ry 口径不动，只改中心 c）

# ── 3. 商家城元数据 ──────────────────────────────────────────────────────
for key in ('PLACES','PLACE_AREAS'):
    a=d[key]['商家·商家城']
    for k,v in [('r0',NEW_R0),('c0',NEW_C0),('r1',NEW_R0+31),('c1',NEW_C0+31)]:
        if k in a:a[k]=v
    if key=='PLACES' and isinstance(a.get('区域'),dict):
        a['区域']['矩形']={'r0':NEW_R0,'c0':NEW_C0,'r1':NEW_R0+31,'c1':NEW_C0+31}
    a['平移记录']={'原矩形':[166,74,197,105],'新矩形':[NEW_R0,NEW_C0,NEW_R0+31,NEW_C0+31],
                 '平移':[DS,0],'日期':'2026-12-08','依据':'用户「往下面移一点，3~6格」'}
if '商家城32' in d['meta']:
    m=d['meta']['商家城32']
    m['左上全局坐标']=[NEW_R0,NEW_C0];m['右下全局坐标']=[NEW_R0+31,NEW_C0+31]
    m['平移记录']={'k':DS,'原':[166,74],'新':[NEW_R0,NEW_C0],
                 '空出':'r166..170 c74..105 共 160 格恢复草地',
                 '江':'赤龙江改道带一格未动，上下游连通不变'}

# ── 4. 12 大寨「最外面一层」→ 石墙 ──────────────────────────────────────
print('\n=== 12 大寨最外层 → 石墙 ===')
WALL=[]
for b in BIG:
    S={(r,c) for r in range(300) for c in range(400) if g[r][c] in NAMES[b]}
    edge={(r,c) for r,c in S if any((r+dr,c+dc) not in S
          for dr,dc in ((1,0),(-1,0),(0,1),(0,-1)))}
    for r,c in sorted(edge):WALL.append((r,c,g[r][c]))
    print('  %-14s 区域 %3d → 外层 %3d 格  r%d..%d c%d..%d'%(
        b,len(S),len(edge),min(r for r,_ in S),max(r for r,_ in S),
        min(c for _,c in S),max(c for _,c in S)))
assert len(WALL)==528,(len(WALL),'外层格数异常')
byold=collections.Counter(x[2] for x in WALL)
print('  合计 %d 格；原格名 %s'%(len(WALL),dict(byold)))
for r,c,n in WALL:g[r][c]='石墙'
assert sum(1 for row in g for x in row if x=='石墙')==528
# 每个 PLACE_AREAS 记一笔（引擎按 r/c/rx/ry 判区域，不读该字段）
for b in BIG:
    d['PLACE_AREAS'][b]['石墙外层格数']=44
    d['PLACE_AREAS'][b]['石墙外层口径']='4 邻接边界：区域内且上下左右至少一邻不在区域内（2026-12-08）'

# ── 5. 验证 ──────────────────────────────────────────────────────────────
diff=[(r,c,BEFORE[r][c],g[r][c]) for r in range(300) for c in range(400) if BEFORE[r][c]!=g[r][c]]
print('\n全图改动格数',len(diff))
print('  商家城新矩形唯一格名',len(set(g[r][c] for r in range(NEW_R0,NEW_R0+32) for c in range(NEW_C0,NEW_C0+32))))
print('  铁家城 15×15 唯一格名',len(set(g[r][c] for r in range(106,121) for c in range(145,160))))
print('  羊家 209 格:',collections.Counter(g[r][c] for r in range(300) for c in range(400) if g[r][c] in ('羊家','羊家·深处')))
print('  乔家 212 格未动:',sum(1 for row in g for x in row if x in ('乔家','乔家·深处')))
print('  石墙 528 格 / 瀑布山洞:',
      sum(1 for row in g for x in row if x=='石墙'),
      [(r,c,g[r][c]) for r in range(300) for c in range(400) if g[r][c] in ('后山瀑布','花酒传承')])
# 江连通
def comp(S,s):
    seen={s};st=[s]
    while st:
        r,c=st.pop()
        for dr in(-1,0,1):
            for dc in(-1,0,1):
                if dr==dc==0:continue
                q=(r+dr,c+dc)
                if q in S and q not in seen:seen.add(q);st.append(q)
    return seen
W={(r,c) for r in range(300) for c in range(400) if g[r][c]=='赤龙江'}
print('  赤龙江改道上下游仍连通:',(163,95) in W and (180,20) in comp(W,(163,95)))
print('  赤龙江总格数',len(W),' 碧龙江总格数',sum(1 for row in g for x in row if x=='碧龙江'))
assert (180,20) in comp(W,(163,95))
assert sum(1 for row in g for x in row if x=='碧龙江')==641

# ── 6. meta ──────────────────────────────────────────────────────────────
flat=[x for row in g for x in row]
keys=list(d['meta']['地形计数'].keys())
if '石墙' not in keys:keys.append('石墙')
d['meta']['地形计数']={k:flat.count(k) for k in keys}
d['meta']['第8批地图调整']={
    '日期':'2026-12-08',
    '用户原话':'把羊家往左边移，移到乔家下面差不多；把商家城也往下面移一点 3~6 格；'
             '所有的大寨最外面一层改为石墙（灰色打底 + 石砖纹理）',
    '羊家左移':{'原中心':[210,76],'新中心':[210,60],'平移':[0,-16],
             '参照':'乔家中心 (187,60)，新羊家在其正下方 23 行',
             '搬运':'只搬属于羊家的 209 格；原位置里的 45 草地 + 1 竹林原样保留',
             '目标区覆盖':{'格数':len(covered),'明细':[[r,c,n] for r,c,n in covered]}},
    '商家城下移':{'k':DS,'候选':'3/4/5/6 实测；3/4/5 无江与大寨冲突，6 压羊家原位 6 格；取中值 5',
              '原矩形':[166,74,197,105],'新矩形':[NEW_R0,NEW_C0,NEW_R0+31,NEW_C0+31],
              '空出':'r166..170 c74..105 共 160 格恢复草地',
              '江':'赤龙江改道带（r165 c70..81 / r166..167 c66..73）全在矩形西侧与上方，'
                   '一格未动；上下游 8 邻接仍同组件',
              '可改':'把脚本顶部 DS 改成 3/4/6 重跑即可'},
    '大寨石墙外层':{'范围':'分类表【大寨】12 个边缘名对应的 12 个区域（不含城池）',
              '定义':'4 邻接边界：区域内且上下左右至少一邻不在区域内',
              '每区格数':44,'合计':528,'新格名':'石墙',
              '原格名分布':dict(byold),
              '说明':'石墙是新格名，不在原 154 格名分类表内；'
                     '分类表未改，运行时按格名精确匹配 art=stone_wall（同「青茅山归山」口径）',
              '内部':'大寨内部仍为原边缘名 / 深处名，贴图属下一批（本轮只做石墙）'},
    '前几轮成果':{'商家城32':'419 唯一格名，整体平移未变',
              '铁家城15':'88 唯一格名，未动',
              '瀑布花酒':' (96,98)/(97,98) 未动',
              '赤龙江改道':'L 形绕城，未动'},
}

# ── 7. 写 json ───────────────────────────────────────────────────────────
raw=open(P_JSON,encoding='utf-8').read()
compact='"grid":[[' in raw[:300]
out=json.dumps(d,ensure_ascii=False,separators=(',',':')) if compact else json.dumps(d,ensure_ascii=False,indent=2)
open(P_JSON,'w',encoding='utf-8').write(out)
print('\n大地图.json 已写',os.path.getsize(P_JSON),'B')

# ── 8. 同步两份 engine.js ────────────────────────────────────────────────
def patch_grid(s,newg):
    a=s.find('/* === WORLD_GRID_BEGIN ===');b=s.find('/* === WORLD_GRID_END === */')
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
        if newg[r]==json.loads(lines[rows[r]].strip().rstrip(',')):continue
        L=lines[rows[r]];comma=L.strip().endswith(',')
        indent=L[:len(L)-len(L.lstrip())]
        lines[rows[r]]=indent+json.dumps(newg[r],ensure_ascii=False,separators=(',',':'))+(',' if comma else '')
    return head+'\n'.join(lines)+tail
def replace_obj(s,marker,key,obj):
    m=s.find(marker);assert m>=0,marker
    kp=s.find('"%s": {'%key,m);assert kp>=0,(marker,key)
    st=s.find('{',kp);dep=0;i=st;ins=False;esc=False
    while i<len(s):
        ch=s[i]
        if ins:
            if esc:esc=False
            elif ch=='\\':esc=True
            elif ch=='"':ins=False
        else:
            if ch=='"':ins=True
            elif ch=='{':dep+=1
            elif ch=='}':
                dep-=1
                if dep==0:break
        i+=1
    return s[:st]+json.dumps(obj,ensure_ascii=False,indent=2)+s[i+1:]

s0=open(EJS[0],encoding='utf-8').read()
assert hashlib.md5(s0.encode()).hexdigest()==hashlib.md5(open(EJS[1],'rb').read()).hexdigest()
s1=patch_grid(s0,g)
for key in ['羊家','商家·商家城']:
    s1=replace_obj(s1,'PLACE_AREAS: {',key,d['PLACE_AREAS'][key])
    s1=replace_obj(s1,'PLACES: {',key,d['PLACES'][key])
for b in BIG:
    s1=replace_obj(s1,'PLACE_AREAS: {',b,d['PLACE_AREAS'][b])
for p in EJS:open(p,'w',encoding='utf-8').write(s1)
print('两份 engine.js 已同步')

# ── 9. 三份同源验证 ──────────────────────────────────────────────────────
d2=json.load(open(P_JSON,encoding='utf-8'))
s=open(EJS[0],encoding='utf-8').read()
a=s.find('/* === WORLD_GRID_BEGIN ===');b=s.find('/* === WORLD_GRID_END === */')
seg=s[a:b];i=seg.find('grid: [')+len('grid: ');j=seg.find('REGIONS:',i)
EG=json.loads(seg[i:j].strip().rstrip().rstrip(','))
print('\n三份同源: json↔engine grid 差异',sum(1 for r in range(300) for c in range(400) if EG[r][c]!=d2['grid'][r][c]))
print('  两份 engine.js md5',[hashlib.md5(open(p,'rb').read()).hexdigest()[:12] for p in EJS])
assert EG==d2['grid'] and open(EJS[0],'rb').read()==open(EJS[1],'rb').read()

os.makedirs(os.path.join(ROOT,'预览','第8步_地图调整'),exist_ok=True)
open(os.path.join(ROOT,'预览','第8步_地图调整','改动报告.json'),'w',encoding='utf-8').write(
    json.dumps({'商家城下移':DS,'羊家左移':DC,'石墙外层':len(WALL),
                '全图改动格数':len(diff),'石墙原格名':dict(byold),
                '目标区覆盖非草地':[[r,c,n] for r,c,n in covered],
                '三份同源':True},ensure_ascii=False,indent=2))
print('\n改动报告已写')
