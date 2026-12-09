# -*- coding: utf-8 -*-
"""铁家城 15×15 替换（2026-12-08）
================================================================================
用户：「把铁家万程山的相关地块删除，换上这个」
给出 5 份资料：代号版 / 像素索引 / 中文版（三套 15×15 矩阵）、
              功能点表（15 建筑）、布局说明（山城、冷铁灰、从南门上山）。

口径（全部写进说明，可一行撤）：
  · 「相关地块」= 全图 212 格 铁家·万程山 / 铁家·万程山·深处 全部删除
  · 「换上这个」= 中文版 225 格全量写入 grid，中心对齐原椭圆 (113,152)
  · 原椭圆 17 列宽（c144..160），15×15 只有 15 列 → 左右各 7 格共 14 格
    落在矩形外，必须单独清掉（恢复草地），否则「删除」不干净
  · 碧龙江在城北 3~5 行外、不穿 15×15（0 格）→ 不需要改道，
    成建制区域一律不整体挪动；周边距离如实量出，等下一轮大改动
"""
import os,json,csv,collections,hashlib

ROOT=os.path.dirname(os.path.abspath(__file__))
DOC=os.path.join(ROOT,'runtime','铁家城15_资料')
P_JSON=os.path.join(ROOT,'runtime','大地图.json')
EJS=[os.path.join(ROOT,'runtime','engine.js'),
     os.path.join(ROOT,'runtime','android','app','src','main','assets','engine.js')]
CENTER=(113,152)
R0,C0=CENTER[0]-7,CENTER[1]-7          # 106,145
R1,C1=R0+14,C0+14                      # 120,159
OLD_NAMES=('铁家·万程山','铁家·万程山·深处')

# ── 1. 读资料 ────────────────────────────────────────────────────────────
def M(n,cast=str):
    with open(os.path.join(DOC,n),encoding='utf-8-sig') as f:
        rows=[[cast(x.strip()) for x in r] for r in csv.reader(f) if r]
    assert len(rows)==15 and all(len(r)==15 for r in rows),(n,len(rows))
    return rows
CODE=M('铁家城15_地图_代号版.csv');PIX=M('铁家城15_地图_像素索引.csv',int)
ZH=M('铁家城15_地图_中文版.csv')
with open(os.path.join(DOC,'铁家城15_功能点表.csv'),encoding='utf-8-sig') as f:
    fr=[[x.strip() for x in r] for r in csv.reader(f) if r]
FH,FROWS=fr[0],fr[1:]
FUNCS=[dict(zip(FH,r)) for r in FROWS]
assert len(FUNCS)==15 and sum(int(x['格数']) for x in FUNCS)==73
uniq=len(set(x for r in ZH for x in r))
print('资料: 三套 15×15 矩阵 / %d 唯一格名 / 15 建筑 73 格'%uniq)
assert uniq==88 and sum(1 for r in CODE for x in r if x.startswith('b'))==73

CELLMAP={}
for i in range(15):
    for j in range(15):
        CELLMAP['%d,%d'%(i,j)]={'代号':CODE[i][j],'像素ID':PIX[i][j],'中文':ZH[i][j]}
open(os.path.join(DOC,'格位映射_225.json'),'w',encoding='utf-8').write(
    json.dumps({'左上全局坐标':[R0,C0],'格位':CELLMAP},ensure_ascii=False,indent=1))
open(os.path.join(DOC,'功能点_15_结构化.json'),'w',encoding='utf-8').write(
    json.dumps(FUNCS,ensure_ascii=False,indent=1))

# ── 2. 读地图 ────────────────────────────────────────────────────────────
d=json.load(open(P_JSON,encoding='utf-8'))
g=d['grid'];BEFORE=[[x for x in row] for row in g]
old=[(r,c,g[r][c]) for r in range(300) for c in range(400) if g[r][c] in OLD_NAMES]
print('原铁家万程山',len(old),'格，范围 r%d..%d c%d..%d'%(
    min(r for r,_,_ in old),max(r for r,_,_ in old),
    min(c for _,c,_ in old),max(c for _,c,_ in old)))
inside=[x for x in old if R0<=x[0]<=R1 and C0<=x[1]<=C1]
outside=[x for x in old if not(R0<=x[0]<=R1 and C0<=x[1]<=C1)]
print('  落在 15×15 内',len(inside),'格（由新城覆盖）；矩形外',len(outside),'格（须单独删除）')
pre=collections.Counter(g[R0+i][C0+j] for i in range(15) for j in range(15))
print('  15×15 内改动前:',dict(pre))
# 15×15 内不应有江 / 桥 / 浅滩穿过
assert sum(1 for r in range(R0,R1+1) for c in range(C0,C1+1) if '龙江' in g[r][c])==0
for key in ('BRIDGE_TILES','WADE_TILES'):
    hit=[p for p in d[key] if R0<=int(p[0])<=R1 and C0<=int(p[1])<=C1]
    assert not hit,(key,hit)
print('  15×15 内江格 0 / 桥格 0 / 浅滩格 0 → 不需要改道')

# ── 3. 删除：矩形外的残留先恢复草地 ─────────────────────────────────────
CLEARED=[]
for r,c,n in outside:
    # 残留格四周都是草地（实测），恢复草地
    g[r][c]='草地';CLEARED.append((r,c,n))
print('矩形外残留已清',len(CLEARED),'格，明细',collections.Counter(x[2] for x in CLEARED))

# 城外扩 2 圈缓冲带：清散点竹林/山岩（本区域实测 0 个，江是成建制的不动）
BUF=[]
for r in range(R0-2,R1+3):
    for c in range(C0-2,C1+3):
        if not(0<=r<300 and 0<=c<400):continue
        if R0<=r<=R1 and C0<=c<=C1:continue
        if g[r][c] in ('竹林','山岩'):
            BUF.append((r,c,g[r][c]));g[r][c]='草地'
print('缓冲带清理散点',len(BUF),'格（本区域无散点，碧龙江保持原样）')

# 碧龙江连通性基准（江在城北，不动 → 组件数必须不变）
W0={(r,c) for r in range(300) for c in range(400) if BEFORE[r][c]=='碧龙江'}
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
def ncomp(S):
    seen=set();n=0
    for s in S:
        if s in seen:continue
        n+=1;seen|=comp(S,s)
    return n
NC0=ncomp(W0)

# ── 4. 写入 15×15 新城 ──────────────────────────────────────────────────
for i in range(15):
    for j in range(15):g[R0+i][C0+j]=ZH[i][j]

# ── 5. 验证 ──────────────────────────────────────────────────────────────
diff=[(r,c,BEFORE[r][c],g[r][c]) for r in range(300) for c in range(400) if BEFORE[r][c]!=g[r][c]]
print('\n全图改动格数',len(diff))
assert sum(1 for row in g for x in row if x in OLD_NAMES)==0,'原铁家残留'
rect=[g[R0+i][C0+j] for i in range(15) for j in range(15)]
assert len(set(rect))==88
W1={(r,c) for r in range(300) for c in range(400) if g[r][c]=='碧龙江'}
print('  新城 15×15 唯一格名',len(set(rect)),' 原铁家残留 0')
print('  碧龙江组件数 改前 %d → 改后 %d（江没动）'%(NC0,ncomp(W1)))
assert NC0==ncomp(W1) and W0==W1
ring=collections.Counter(g[r][c] for r in range(R0-1,R1+2) for c in range(C0-1,C1+2)
     if not(R0<=r<=R1 and C0<=c<=C1))
print('  城墙外紧邻一圈:',dict(ring.most_common(8)))
# 上一轮的商家城 / 瀑布山洞 没被误伤
print('  商家城32 仍在:',len(set(g[r][c] for r in range(166,198) for c in range(74,106))),'唯一格名')
print('  瀑布/山洞:',[(r,c,g[r][c]) for r in range(300) for c in range(400) if g[r][c] in ('后山瀑布','花酒传承')])

# ── 6. 元数据 ────────────────────────────────────────────────────────────
new_area={
    '名称':'铁家·万程山','类别':'势力','形状':'15×15 矩形（山城）',
    'r0':R0,'c0':C0,'r1':R1,'c1':C1,'r':CENTER[0],'c':CENTER[1],
    '行':15,'列':15,'总格数':225,'建筑数':15,'建筑格数':73,'唯一格名数':88,
    '可进入':True,'流域':'赤龙江·附近','来源':'用户 铁家城15 资料（2026-12-08）',
    '旧椭圆口径_历史':{'rx':7.67,'ry':8.76,'边缘格数':157,'深处格数':55,'总格数':212,
                   '边缘厚度':3.7,'范围':'r106..120 c144..160'},
}
d['PLACE_AREAS']['铁家·万程山']=new_area
pl=d['PLACES']['铁家·万程山']
pl['区域']={'类型':'铁家城 15×15 山城（从南门上山，纵向结构）',
          '中心':{'r':CENTER[0],'c':CENTER[1]},
          '矩形':{'r0':R0,'c0':C0,'r1':R1,'c1':C1},'总格数':225,'建筑数':15,
          '结构':'r1 北墙 / r2-6 山顶核心 / r7 内城墙(门洞c9-11) / r8-13 山腰外城 / '
                 'r14 南墙(主城门c7-9) / r15 城外山道'}
pl['状态']='2026-12-08：椭圆铁家·万程山已删除，原位换成 15×15 山城（冷铁灰 / 黑石 / 金铜）'
flat=[x for row in g for x in row]
d['meta']['地形计数']={k:flat.count(k) for k in list(d['meta']['地形计数'].keys())}
d['meta']['铁家城15']={
    '替换日期':'2026-12-08','来源':'用户 5 份资料 /data/inputs/铁家城15_*',
    '左上全局坐标':[R0,C0],'右下全局坐标':[R1,C1],'形状':'15×15 矩形','中心':list(CENTER),
    '总格数':225,'唯一格名数':88,'建筑数':15,'建筑格数':73,'基础格种类':15,
    '原椭圆铁家万程山':{'边缘':157,'深处':55,'合计':212,'中心':[113,152],
                   '范围':'r106..120 c144..160','rx':7.67,'ry':8.76,
                   '处理':'212 格全部删除：198 格由 15×15 覆盖，矩形外 14 格恢复草地'},
    '矩形外残留清理':{'格数':len(CLEARED),'坐标':[list(p[:2]) for p in CLEARED],
                 '说明':'c144 / c160 各 r110..116 共 14 格，四周都是草地 → 恢复草地'},
    '碧龙江':{'城内江格':0,'城外3圈江格':26,'组件数':NC0,
            '说明':'江在城北 3~5 行外斜带，不穿 15×15 → 本轮不改道、组件数不变'},
    '缓冲带':{'范围':'城外扩 2 圈','清理散点':len(BUF),
            '说明':'本区域外 2 圈除碧龙江外全是草地，无竹林/山岩散点可清；'
                   '碧龙江是成建制大江，保持原样形成天然北界'},
    '并行矩阵':'runtime/铁家城15_资料/ 下 代号版 / 像素索引版 / 中文版 / '
             '格位映射_225 / 功能点_15_结构化',
    '历史死项保留':'PLACE_TILE_MAP / DEEP_TILES 里 铁家·万程山 两条映射留档，'
                '全图已无格子叫这些名字，按名查找不会炸',
}
d['meta']['铁家城替换记录']='2026-12-08：铁家·万程山 212 格椭圆删除 → 15×15（225 格）山城'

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
    # 只重写有变化的行，避免无谓的整段格式 diff
    for r in range(300):
        if newg[r]==json.loads(lines[rows[r]].strip().rstrip(',')):continue
        L=lines[rows[r]];comma=L.strip().endswith(',')
        indent=L[:len(L)-len(L.lstrip())]
        lines[rows[r]]=indent+json.dumps(newg[r],ensure_ascii=False,separators=(',',':'))+(',' if comma else '')
    return head+'\n'.join(lines)+tail

def replace_js_key_object(s,marker,key,newobj):
    m=s.find(marker);assert m>=0,marker
    kp=s.find('"%s": {'%key,m);assert kp>=0,(marker,key)
    st=s.find('{',kp);depth=0;i=st;in_str=False;esc=False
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
s1=replace_js_key_object(s1,'PLACE_AREAS: {','铁家·万程山',new_area)
s1=replace_js_key_object(s1,'PLACES: {','铁家·万程山',pl)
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
assert EG==d2['grid'] and open(EJS[0],'rb').read()==open(EJS[1],'rb').read()

# ── 10. 改动报告 ─────────────────────────────────────────────────────────
rep={'左上':[R0,C0],'右下':[R1,C1],'中心':list(CENTER),'改动格数':len(diff),
     '15×15内改动前':dict(pre),'矩形外残留清理':len(CLEARED),
     '碧龙江':{'城内江格':0,'组件数':NC0,'未改道':True},
     '缓冲带清理':len(BUF),'原铁家残留':0,'城内唯一格名':88,'三份同源':True,
     '商家城32未受影响':len(set(g[r][c] for r in range(166,198) for c in range(74,106)))}
os.makedirs(os.path.join(ROOT,'预览','铁家城15替换'),exist_ok=True)
open(os.path.join(ROOT,'预览','铁家城15替换','改动报告.json'),'w',encoding='utf-8').write(
    json.dumps(rep,ensure_ascii=False,indent=2))
print('\n改动报告已写')
