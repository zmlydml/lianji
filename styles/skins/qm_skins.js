
(function(){
  'use strict';
  var R=document.documentElement;
  var SKINS={
    dark:    document.getElementById('qmSkinDark').textContent,
    pixel_a: document.getElementById('qmSkinPixelA').textContent
  };
  var st=document.createElement('style'); st.id='qmTileArtActive';
  document.head.appendChild(st);
  var MOUNTAIN=new Set(["山岩", "凤凰山", "剑断山谷", "玄冥山", "西部群山", "黄果山", "百炼山", "百兽山", "花果山", "蜈蚣峡谷", "弑魂大凹地", "顽石滩", "悲风山脉", "栖凰顶", "云竹山脉", "紫竹山", "火炭山", "悬磁山·雷磁山", "腐臭烂泥山", "人烟山脉", "白骨山", "雷流山", "东南群山", "黄果山·深处", "玄冥山·深处", "悲风山脉·深处", "剑断山谷·深处", "百炼山·深处", "栖凰顶·深处", "人烟山脉·深处", "云竹山脉·深处", "凤凰山·深处", "西部群山·深处", "百兽山·深处", "白骨山·深处", "雷流山·深处", "花果山·深处", "紫竹山·深处", "火炭山·深处", "东南群山·深处", "悬磁山·雷磁山·深处", "腐臭烂泥山·深处", "蜈蚣峡谷·深处", "弑魂大凹地·深处", "顽石滩·深处", "赤炎坡", "毒虫崖", "龟背山", "狮子岭", "轰雷山·禁地", "猴群石林", "铁鳞坡", "狗熊岭", "黄金山", "赤炎坡·深处", "毒虫崖·深处", "龟背山·深处", "狮子岭·深处", "轰雷山·禁地·深处", "猴群石林·深处", "铁鳞坡·深处", "狗熊岭·深处", "黄金山·深处"]), WATER=new Set(["赤龙江", "黄龙江", "碧龙江", "黄龙江入海口", "江心大漩涡·尸皇芋顶天", "江心大漩涡·尸皇芋顶天·深处", "黄龙江入海口·深处", "大瀑布", "山溪瀑布", "地下溶洞·灵泉", "深潭·苦贝", "寒潭", "溪流分支", "渡口", "大瀑布·深处", "山溪瀑布·深处", "地下溶洞·灵泉·深处", "深潭·苦贝·深处", "寒潭深处", "溪流分支·深处", "浅滩"]);
  /* 第 3 批「细分」：路 / 白骨原各自独立贴图，不再混进草地底或过渡格。 */
  var ROAD_NAME=new Set(['路']);
  var BONE_NAME=new Set(['白骨原','白骨原·深处']);
  /* 第 4 批：平原剩余 8 名。草甸 4 名 / 花海 4 名各共用一套模板。 */
  var MEADOW_NAME=new Set(['豺狼领地','山鹿草甸','豺狼领地·深处','山鹿草甸·深处']);
  var ORCHID_NAME=new Set(['月兰花海','月兰花田','月兰花海·深处','月兰花田·深处']);
  /* 第 5 批：树林剩余 8 名，4 组各 2 名（普通 + 深处）。 */
  var BLACKTHORN_NAME=new Set(['黑棘林','黑棘林·深处']);
  var WILDPINE_NAME  =new Set(['野松林','野松林·深处']);
  var MOONBAMBOO_NAME=new Set(['月下竹林','月下竹林·深处']);
  var THORN_NAME     =new Set(['刺棘林','刺棘林·深处']);
  var DEEP_NAME=new Set(['豺狼领地·深处','山鹿草甸·深处','月兰花海·深处',
                         '月兰花田·深处','白骨原·深处','黑棘林·深处',
                         '野松林·深处','月下竹林·深处','刺棘林·深处']);
  /* 第 6 批：小寨 20 名。青茅山归山组（复用 22..24 深棕连绵山形），
     寨墙沿用既有 wood_tile 15..17，其余 18 名分 6 组。 */
  var QINGMAO_NAME=new Set(['青茅山']);
  var BUILDING_NAME=new Set(['蛊室','酒肆','学堂','客栈','商铺','家主阁',
      '花酒行商','熊家聚材坊','熊家酒场','醉肆','东坡养鱼鳞盘','东坡蜂箱','白家聚材坊']);
  var GATE_NAME=new Set(['寨门']);
  var ARENA_NAME=new Set(['演武广场']);
  var BOARD_NAME=new Set(['悬赏榜']);
  var FALL_NAME=new Set(['后山瀑布']);
  var CAVE_NAME=new Set(['花酒传承']);
  /* 第 6 批把 EDGE_ROAD 里 11 个功能格全部分出独立贴图，石板过渡格
     不再有人用；正则置空保留变量，避免改动兜底分支结构。 */
  var EDGE_ROAD=/^$/;
/* ── 第 9 批：大城贴图查表 ─────────────────────────────────────────── */
var CITY_BASE={"石路":0,"城墙":1,"黑石城墙":1,"城门":2,"巷道":3,"石阶":3,"城外郊野":3,"城外山道":3,"民居":4,"破败民居":4,"石屋铁楼":4,"破败石屋":4,"高墙深院":4,"绿树假山":5,"铁松林":5,"山岩绿化":5,"山体":6,"山体边界":6,"树荫地摊":7,"街边小摊":7,"商队棚户":7,"黑区":8,"销赃黑市":8,"阵法光幕":9,"巡逻队":9};
var CITY_BLD={"一城·令牌查验处":[0,1,3],"一城·城主府·家主阁":[0,3,4],"一城·家主园林":[0,1,4],"一城·藏蛊楼":[0,3,4],"一城·议事堂":[0,2,3],"一城·阵法光幕":[0,1,3],"一城·顶级商铺·仙材":[0,2,3],"一城·顶级商铺·高转蛊":[0,2,3],"三城·三转蛊虫商铺":[2,3,4],"三城·假山名木":[2,1,4],"三城·园林客舍·楠秋苑":[2,2,4],"三城·寄养区":[2,3,2],"三城·拍卖场":[2,3,4],"三城·竞买登记处":[2,1,3],"三城·竹林":[2,1,5],"三城·荷塘":[2,2,2],"三城·蛊材商铺":[2,2,3],"二城·代练司":[1,2,3],"二城·元石钱庄":[1,2,3],"二城·绸庄":[1,1,4],"二城·蛊材商铺":[1,1,3],"二城·贵客园林":[1,1,3],"二城·雅楼":[1,2,3],"二城·风雨楼·情报":[1,3,4],"二城·高转蛊虫商铺":[1,3,3],"五城·一转蛊虫商铺":[4,1,3],"五城·兵器铺":[4,1,3],"五城·客栈":[4,1,3],"五城·演武场·擂台":[4,4,5],"五城·演武报名接待处":[4,2,3],"五城·美食区·早点铺":[4,2,3],"五城·胜场榜":[4,1,3],"五城·蛊材商铺":[4,2,3],"五城·解石台":[4,1,3],"五城·赌石商铺":[4,2,3],"五城·赌石坊":[4,3,4],"四城·二转蛊虫商铺":[3,3,4],"四城·寄养区":[3,1,3],"四城·杂货商铺":[3,1,3],"四城·演武场·小场":[3,3,4],"四城·演武报名处":[3,1,3],"四城·美食区":[3,2,4],"四城·蛊材商铺":[3,2,3],"四城·酒肆":[3,1,4],"四城·风月区":[3,1,4],"外城·低转蛊虫商铺":[5,2,4],"外城·凡人商铺":[5,2,4],"外城·商队棚户":[5,2,3],"外城·商队货栈":[5,3,5],"外城·城门税卡":[5,1,3],"外城·客栈":[5,2,4],"外城·巡城卫":[5,2,3],"外城·杂货商铺":[5,2,4],"外城·树荫地摊":[5,1,4],"外城·破败民居":[5,2,4],"外城·蛊材商铺":[5,2,4],"外城·贫民窟黑区":[5,2,4],"外城·车马行":[5,2,4],"外城·通缉悬赏榜":[5,2,3],"外城·酒肆":[5,2,4],"外城·销赃黑市":[5,1,5],"内务堂·审案":[7,2,2],"客栈":[7,2,2],"家主阁":[6,2,3],"巡守营":[6,2,2],"杂货商铺":[7,1,3],"治疗蛊师庐":[7,1,2],"演武场·擂台":[7,3,3],"看守司·押囚口":[6,2,2],"缉魔榜·悬赏":[7,1,3],"蛊虫商铺":[7,2,3],"酒肆":[7,2,2],"金道商铺·铁材":[7,1,3],"铁匠铺·铸器":[7,3,2],"铁家十三堂·议事堂":[6,2,3],"镇魔塔":[6,3,3]};
function citySlot(n,r,c){
  var v=(r*31+c*17+n.length*11)%3;
  if(CITY_BASE[n]!==undefined)return CITY_BASE[n]*3+v;
  var m=n.match(/·(\d+)$/),k=m?n.slice(0,m.index):n,b=CITY_BLD[k];
  if(!b)return -1;
  var H=b[1],W=b[2],num=m?+m[1]:1,i=Math.floor((num-1)/W),j=(num-1)%W,pos;
  if(H<=1||W<=1)pos=9;
  else{var row=i===0?0:(i===H-1?2:1),col=j===0?0:(j===W-1?2:1);pos=row*3+col;}
  return 30+b[0]*10+pos;
}

  var grid=null,obs=null,timer=null,on=false,cur=null;
  /* ============================================================================
   月光粒子注入 · 第 4 批（2026-12-08）· 单一事实源
   ============================================================================
   qm_skins.js（统一注册表）与 qm_tile_art_pixel_a.js（A 档独立运行时）
   都把本段文本拼进自己的 IIFE 作用域，保证两份运行时粒子行为一致。

   逐条对应需求：
     淡蓝色小粒子         → .qm-mote 2×2px / #a8d8f0 / 冷蓝辉光（见 qm_motes.css）
     渐隐渐显             → @keyframes qmMote opacity 0 → .95 → .7 → 0
     每图格 1~2 个        → n = 1 + (hash % 2)
     可能飘出图格         → tile overflow:visible + z-index:2（CSS），
                            粒子 transform 位移不受格子边界裁剪
     出现到消失 ≤5 秒     → --dur = 2.80~4.20s；用**负 delay** 错开相位，
                            不产生「等待出现」的空档，单次循环即完整生命周期
     最多飘行 64px        → rad = 24~56，hypot(dx,dy) ≈ rad ≤ 57 < 64
     出现位置不固定       → 由 (r,c,k) 确定性哈希决定 left/top/dx/dy/dur/delay

   ⚠ 用格坐标哈希而不是 Math.random：sweep 每 900ms 跑一次、renderMap 还会
     整批重建 DOM，真随机会导致粒子每次刷新都跳位（闪）。哈希让「不同格
     位置不同」但「同一格永远稳定」，既不闪也满足『位置不固定』的观感。
   ========================================================================== */
function _mHash(r,c,i,salt){
  var x=(r*73856093 ^ c*19349663 ^ i*83492791 ^ salt*2654435761)>>>0;
  x ^= x>>>13; x=(x*1274126177)>>>0; x ^= x>>>16;
  return x>>>0;
}
function installMotes(el,p){
  if(el.querySelector('.qm-mote'))return 0;      /* 已注入：sweep 不重复叠加 */
  var h=_mHash(p.r,p.c,0,11);
  var n=1+(h%2);                                 /* 1~2 个 */
  for(var k=0;k<n;k++){
    var q=_mHash(p.r,p.c,k+1,29);
    var mx=8+(q%48), my=8+((q>>>7)%48);         /* 8..55，位置不固定 */
    var rad=24+((q>>>13)%33);                    /* 24..56 */
    var ang=-1.5707963 + ((((q>>>19)%100)/100)-.5)*1.1;  /* 偏上 ±0.55rad */
    var dx=Math.round(rad*Math.cos(ang));
    var dy=Math.round(rad*Math.sin(ang));
    var dur=(2.8+((q>>>23)%15)/10);              /* 2.80..4.20s */
    var delay=-(((q>>>27)%100)/100)*dur;         /* 负相位，无等待空档 */
    var m=document.createElement('i');
    m.className='qm-mote';
    m.style.setProperty('--mx',mx+'px');
    m.style.setProperty('--my',my+'px');
    m.style.setProperty('--dx',dx+'px');
    m.style.setProperty('--dy',dy+'px');
    m.style.setProperty('--dur',dur.toFixed(2)+'s');
    m.style.setProperty('--delay',delay.toFixed(2)+'s');
    el.appendChild(m);
  }
  return n;
}
function clearMotes(el){
  if(!el||!el.querySelectorAll)return;
  var a=el.querySelectorAll('.qm-mote');
  for(var i=0;i<a.length;i++)a[i].remove();
}


  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\d+)c(\d+)\s+(.+?)(?:\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function gmode(p){var h=(p.r*7+p.c*13)%10;return h<3?'light':(h<7?'normal':'dark');}
  function spOf(p,v){
    var n=p.name;
    var cs=citySlot(n,p.r,p.c); if(cs>=0)return 75+cs;
    if(n==='草地')return {'light':0,'normal':3,'dark':6}[gmode(p)]+v;
    if(n==='竹林')return 9+v;
    if(n==='竹林深处')return 12+v;
    if(n==='寨墙')return 15+v;
    if(MOUNTAIN.has(n)||QINGMAO_NAME.has(n))return 22+v; /* 深棕山峦 22..24（青茅山归山） */
    if(WATER.has(n))return 25;             /* 水波首帧 25，动效由 CSS 逐帧 */
    if(ROAD_NAME.has(n))return 29+v;       /* 黄棕路 29..31 */
    if(BONE_NAME.has(n))return 32+v;       /* 灰白白骨原 32..34 */
    if(MEADOW_NAME.has(n))return 35+v;     /* 棕绿草甸 35..37 */
    if(ORCHID_NAME.has(n))return 38+v;     /* 月兰花海 38..40 */
    if(BLACKTHORN_NAME.has(n))return 41+v; /* 黑棘林 41..43 */
    if(WILDPINE_NAME.has(n))return 44+v;   /* 野松林 44..46 */
    if(MOONBAMBOO_NAME.has(n))return 47+v; /* 月下竹林 47..49 */
    if(THORN_NAME.has(n))return 50+v;      /* 刺棘林 50..52 */
    if(BUILDING_NAME.has(n))return 53+v;   /* 橙色阁楼 53..55 */
    if(GATE_NAME.has(n))return 56+v;       /* 寨门 56..58 */
    if(ARENA_NAME.has(n))return 59+v;      /* 擂台 59..61 */
    if(BOARD_NAME.has(n))return 62+v;      /* 悬赏榜 62..64 */
    if(FALL_NAME.has(n))return 65;         /* 瀑布首帧 65（4 帧动效由 CSS 逐帧） */
    if(CAVE_NAME.has(n))return 69+v;
    if(n==='石墙')return 72+v;      /* 大寨外层石墙 72..74 */       /* 山洞 69..71 */
    if(EDGE_ROAD.test(n))return 18;
    return 3;                              /* 全图暗黑草地底（模块四步骤1） */
  }
  function deco(el){
    if(!on||!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile'))return;
    var p=parse(el); if(!p)return;
    var v=(p.r*31+p.c*17+p.name.length*11)%3;
    var n=p.name, art='other';
    if(MOUNTAIN.has(n)||QINGMAO_NAME.has(n))art='mountain';
    else if(WATER.has(n))art='water';
    else if(ROAD_NAME.has(n))art='road';
    else if(BONE_NAME.has(n))art='bone';
    else if(MEADOW_NAME.has(n))art='meadow';
    else if(ORCHID_NAME.has(n))art='orchid';
    else if(BLACKTHORN_NAME.has(n))art='blackthorn';
    else if(WILDPINE_NAME.has(n))art='wildpine';
    else if(MOONBAMBOO_NAME.has(n))art='bamboo_moon';
    else if(THORN_NAME.has(n))art='thorn';
    else if(BUILDING_NAME.has(n))art='building';
    else if(GATE_NAME.has(n))art='gate';
    else if(ARENA_NAME.has(n))art='arena';
    else if(BOARD_NAME.has(n))art='board';
    else if(FALL_NAME.has(n))art='waterfall';
    else if(CAVE_NAME.has(n))art='cave';
    else if(n==='石墙')art='stone_wall';
    var cs=citySlot(n,p.r,p.c);
    if(cs>=0){art='city';if(el.dataset.qmCs!==String(cs))el.dataset.qmCs=String(cs);}
    else if(el.dataset.qmCs)delete el.dataset.qmCs;
    if(el.dataset.qmTile!==p.name)el.dataset.qmTile=p.name;
    if(el.dataset.qmArt!==art)el.dataset.qmArt=art;
    if(String(v)!==el.dataset.qmVar)el.dataset.qmVar=String(v);
    if(DEEP_NAME.has(p.name))el.dataset.qmDeep='1';
    else if(el.dataset.qmDeep)delete el.dataset.qmDeep;
    if(p.name==='草地'){
      if(el.dataset.qmGrass!==gmode(p))el.dataset.qmGrass=gmode(p);
    }else if(el.dataset.qmGrass){delete el.dataset.qmGrass;}
    if(cur==='pixel_a')el.style.setProperty('--qm-sp',String(spOf(p,v)));
    else el.style.removeProperty('--qm-sp');
    /* 月光两类共用粒子层：月兰花海 + 月下竹林（「跟月兰花海差不多」）。
       ⚠ 推断口径：用户只说了剪影换竹子、线条蓝色，未明说粒子是否保留；
       不认可就把 'bamboo_moon' 从这行去掉，CSS 规则可留着不生效。 */
    if(art==='orchid'||art==='bamboo_moon')installMotes(el,p);
    else clearMotes(el);
  }
  function sweep(){
    if(!grid)grid=document.getElementById('mapGrid');
    if(!grid)return 0;
    var a=grid.querySelectorAll('.tile'),n=0;
    for(var i=0;i<a.length;i++){deco(a[i]);n++;}
    return n;
  }
  function start(){
    if(obs)return true;
    grid=document.getElementById('mapGrid'); if(!grid)return false;
    obs=new MutationObserver(function(recs){
      for(var i=0;i<recs.length;i++){
        var ns=recs[i].addedNodes;
        for(var j=0;j<ns.length;j++)deco(ns[j]);
      }
    });
    obs.observe(grid,{childList:true});sweep();return true;
  }
  function clear(){
    if(!grid)return;
    var a=grid.querySelectorAll('.tile');
    for(var i=0;i<a.length;i++){
      a[i].style.removeProperty('--qm-sp');
      delete a[i].dataset.qmTile;delete a[i].dataset.qmGrass;
      delete a[i].dataset.qmArt;delete a[i].dataset.qmVar;
      delete a[i].dataset.qmDeep;
      clearMotes(a[i]);
    }
  }
  function apply(id){
    if(!SKINS[id])return false;
    cur=id;on=true;st.textContent=SKINS[id];
    R.setAttribute('data-qm-tile-art','1');
    R.setAttribute('data-qm-tile-art-style',id);
    if(!start()){var k=0,t=setInterval(function(){k++;if(start()||k>200)clearInterval(t);},100);}
    sweep();
    if(!timer)timer=setInterval(sweep,900);
    try{localStorage.setItem('qm_tile_art_style',id);
        localStorage.setItem('qm_tile_art_on','1');}catch(e){}
    return true;
  }
  function off(){
    on=false;cur=null;st.textContent='';
    R.removeAttribute('data-qm-tile-art');
    R.removeAttribute('data-qm-tile-art-style');
    clear();
    try{localStorage.setItem('qm_tile_art_on','0');}catch(e){}
    return true;
  }
  window.QM_TILE_ART={
    VERSION:'qm-tile-art/skins-2.0',
    styles:Object.keys(SKINS),apply:apply,off:off,get:function(){return cur;},
    sweep:sweep,
    audit:function(){
      var g=document.getElementById('mapGrid');if(!g)return{gridFound:false};
      var a=g.querySelectorAll('.tile'),m=0,w=0,rd=0,bn=0,md=0,oc=0,
          bt=0,wp=0,mb=0,th=0,bld=0,gt=0,ar=0,bd=0,fl=0,cv=0,
          o=0,sp=0,anim=0,motes=0,deep=0;
      for(var i=0;i<a.length;i++){
        var k=a[i].dataset.qmArt;
        if(k==='mountain')m++;else if(k==='water')w++;
        else if(k==='road')rd++;else if(k==='bone')bn++;
        else if(k==='meadow')md++;else if(k==='orchid')oc++;
        else if(k==='blackthorn')bt++;else if(k==='wildpine')wp++;
        else if(k==='bamboo_moon')mb++;else if(k==='thorn')th++;
        else if(k==='building')bld++;else if(k==='gate')gt++;
        else if(k==='arena')ar++;else if(k==='board')bd++;
        else if(k==='waterfall')fl++;else if(k==='cave')cv++;else o++;
        if(a[i].style.getPropertyValue('--qm-sp')!=='')sp++;
        if(a[i].dataset.qmDeep==='1')deep++;
        motes+=a[i].querySelectorAll('.qm-mote').length;
        var aft=getComputedStyle(a[i],'::after');
        if(aft&&aft.animationName&&aft.animationName!=='none')anim++;
      }
      return {style:cur,on:on,mountain:m,water:w,road:rd,bone:bn,
              meadow:md,orchid:oc,blackthorn:bt,wildpine:wp,
              bamboo_moon:mb,thorn:th,building:bld,gate:gt,arena:ar,
              board:bd,waterfall:fl,cave:cv,other:o,spCount:sp,deep:deep,motes:motes,
              animatedWater:anim,
              activeStyleTags:document.querySelectorAll('style[id="qmTileArtActive"][style*=""], style#qmTileArtActive').length,
              cssBytes:st.textContent.length};
    }
  };
  /* 默认 = 原版：没有显式 on=1 + 合法 style 就什么都不启用。
     切换入口「最后做」，本轮不提供任何 UI 按钮。 */
  var s=null;
  try{s=localStorage.getItem('qm_tile_art_on')==='1'?
        localStorage.getItem('qm_tile_art_style'):null;}catch(e){}
  if(s&&SKINS[s])apply(s);else off();
})();
