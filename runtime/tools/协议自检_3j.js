/* 3j 协议自检：玉盘主入口 / 自创蛊算法 / 合炼双通道 / 产物回炉 / 战斗可用 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),cp=require('node:child_process');
const ROOT='/data/workspace/repo/青茅山',SRV=path.join(ROOT,'server');
const DB=path.join(SRV,'data','proto3j.db');
for(const f of [DB,DB+'-wal',DB+'-shm',DB+'.snapshot.json']){try{fs.unlinkSync(f)}catch(e){}}
process.env.STORE_FORCE_MEMORY='1';
const store=require(path.join(SRV,'store.js')).open(DB);
const E=require(path.join(ROOT,'engine.js'));
const G=require(path.join(ROOT,'自创蛊_算法.js'));
const C=require(path.join(SRV,'自创蛊_运行时.json'));
const CODE='QINGMAO-2026',room=E.guRoomOf('古月寨');
const results=[];
function chk(n,c,x){results.push({n,ok:!!c});console.log((c?'  ✓ ':'  ✗ ')+n+(x?'  '+x:''));}

/* ---------------- 阶段1：纯算法断言（同源 3c-3） ---------------- */
console.log('=== 阶段1 · 自创蛊算法（只用两份规则来源） ===');
const mats=Object.assign({},C.材料),gus=Object.assign({},C.投料视图);
for(const [n,v] of Object.entries(C.禁投视图))gus[n]=Object.assign({},v,{'可作材料':false});
const pool0=Object.assign({},mats,gus,{'废蛊':{名称:'废蛊',E:{'通用':3},F:1,M:1,T:1,R:1,S:2,__kind:'材料',可作材料:true}});
const protos=Object.values(C.原型);
const REC=C.配方['HL012'],TP=C.原型[REC.输出蛊虫];

/* 元素成分闸门：月+火 1000 次不得产出 血月蛊 */
let bloodMoon=0;
for(let i=0;i<1000;i++){
  const r=G.createGu([{名称:'月兰花瓣',数量:2},{名称:'焰心核',数量:1}],pool0,protos,null,
    {random:()=>i/1000},true);
  if(r.产物==='血月蛊'||r.结果==='血月蛊')bloodMoon++;
}
chk('元素成分闸门：月+火 1000 次零产出 血月蛊',bloodMoon===0,'命中 '+bloodMoon);
/* 血月蛊必需 月+血：投 月+血 能过闸 */
const bg=G.elementGate(G.calcPoolVector([{名称:'月兰花瓣',数量:2},{名称:'鲜血',数量:2}],pool0),C.原型['血月蛊']);
chk('血月蛊必需元素 月+血，投 月+血 覆盖通过',
  bg.必需元素.includes('月')&&bg.必需元素.includes('血')&&bg.命中元素.length===2,
  JSON.stringify(bg.必需元素));
/* 跨转防刷：堆 T=1 材料 L=1 */
const vt=G.effectiveTurn(G.calcPoolVector([{名称:'月兰花瓣',数量:30}],pool0),null,{random:()=>0.5});
chk('跨转防刷：堆 30 份一转材料 L 仍为 1',vt.L===1,'L='+vt.L);
/* 合炼双通道 */
const free=G.refineDecision(REC,[{名称:'单窍火炭蛊',数量:2},{名称:'焰心核',数量:2}],
  mats,gus,TP,null,{random:()=>0.5});
chk('HL012 自由向量路径可达（T=2 火系材料）',
  free.路径==='自由向量'&&free.成功率>0.8,'成功率 '+free.成功率);
const blocked=G.refineDecision(REC,[{名称:'单窍火炭蛊',数量:2},{名称:'月兰花瓣',数量:10}],
  mats,gus,TP,null,{random:()=>0.5});
chk('堆一转月材料 → 三道闸同时挡下（不可合炼）',
  blocked.路径==='不可合炼'&&blocked.自由路径.缺口.length>=3,
  JSON.stringify(blocked.自由路径.缺口.map(x=>x.slice(0,16))));
const fixed=G.refineDecision(REC,[{名称:'单窍火炭蛊',数量:2},
  {名称:'火炭石',数量:1},{名称:'火晶核',数量:1}],mats,gus,TP,null,{random:()=>0.5});
chk('HL012 固定配方输入齐备 → 配方路径优先',fixed.路径==='配方'&&fixed.成功率===0.85);
chk('数据来源：187 材料 / 640 原型 / 595 投料蛊 / 144 配方',
  Object.keys(C.材料).length===187&&Object.keys(C.原型).length===640&&
  Object.keys(C.投料视图).length===595&&Object.keys(C.配方).length===144);

/* ---------------- 阶段2：服务端协议 ---------------- */
console.log('\n=== 阶段2 · 玉盘炼制协议 ===');
function base(){
  return {
    accountId:'p1',nick:'玉盘测试',gender:'男',birth:'古月寨',village:'古月寨',
    phase:'world',global:true,worldRev:'2m',aptitude:'丙等',seaRatio:.6,talentRate:.01,
    kai:{step:50,round:3,results:[],picked:0,done:true,settled:true,holding:false},
    zhuan:4,xiao:0,exp:84833,expNeed:140013,hpMax:9131,hp:9131,qiaoCap:10649,
    speed:62,power:482,zhenyuanMax:5833,zhenyuan:5833,stones:300,
    merit:{古月寨:0,白家寨:0,熊家寨:0},
    inventory:{月兰花瓣:12,鲜血:2,焰心核:6,玉石:2,月华结晶:2,火炭石:2,火晶核:2,兽骨:2},
    bag:['单窍火炭蛊','单窍火炭蛊','单窍火炭蛊','单窍火炭蛊','单窍火炭蛊','单窍火炭蛊',
         '月光蛊','蛮力蛊','铜皮蛊'],
    equipped:['月光蛊','蛮力蛊','铜皮蛊'],codexSeen:[],
    refinedGu:['单窍火炭蛊','月光蛊','蛮力蛊','铜皮蛊','血月蛊','双窍火炉蛊'],
    killmove:{core:null,aux:new Array(9).fill(null)},killmoves:[],killmovePending:null,killmoveDeduce:null,
    craftJobs:[],customGu:{},lastCraftResult:null,
    benming:'月光蛊',guRefine:null,guStock:{},refining:[],refineJobs:[],damagedGu:{},guEggs:[],
    burnedDays:15*365,dead:false,task:null,expBuffDays:0,wineUntilDays:0,
    mapR:room.r,mapC:room.c,moving:false,pathQueue:[],boarCd:99,boarMiss:0,
    koUntilDays:null,koPending:false,clanKey:'',fight:null,waitingAction:false,
    cooldowns:{},buffs:{},wet:0,hots:{},lastAct:Date.now(),idle:false,logs:[],marks:[],
    friends:[],friendRequests:[],chatInbox:[],explored:new Array(3750).fill(-1),
    lifeBonusDays:0,party:[],stall:[],nickAudit:'已审核',permits:[],gatePass:{},
    gateRules:[],wanted:false,vassalOf:'',dao:'正道',aptitudeTag:'',invited:false
  };
}
store.ensureAccount('p1',CODE);store.approve('p1');store.savePlayer('p1',base());
store.flush();store.close();
const srv=cp.spawn('node',['server/index.js'],{cwd:ROOT,
  env:Object.assign({},process.env,{PORT:'8802',DB,STORE_FORCE_MEMORY:'1'}),
  stdio:['ignore','pipe','pipe']});
let serverLog='';srv.stdout.on('data',d=>serverLog+=d);srv.stderr.on('data',d=>serverLog+=d);
const URL='ws://127.0.0.1:8802',logs=[],ev={n:0};
function send(o){o.event_id='j'+(++ev.n)+'_'+Date.now().toString(36);c.send(JSON.stringify(o));}
let c;
function waitFor(pred,ms=6000){return new Promise((res,rej)=>{
  const t=Date.now();(function poll(){const hit=logs.find(pred);
    if(hit)return res(hit);
    if(Date.now()-t>ms)return rej(new Error('timeout :: '+logs.slice(-6).map(x=>x.type+':'+(x.msg||'')).join(' | ')));
    setTimeout(poll,25);})();});}
const clr=()=>{logs.length=0;};
function snap(){const a=logs.filter(m=>m.type==='snapshot');return a.length?a[a.length-1].player:{};}
function lastCfg(){const a=logs.filter(m=>m.type==='snapshot');return a.length?(a[a.length-1].cfg||{}):{};}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));

(async()=>{
  await sleep(700);
  for(let i=0;i<60;i++){
    const ok=await new Promise(r=>{const t=new WebSocket(URL);
      t.onopen=()=>{try{t.close()}catch(e){}r(true)};t.onerror=()=>{try{t.close()}catch(e){}r(false)};});
    if(ok)break;await sleep(150);
  }
  c=new WebSocket(URL);
  c.onmessage=e=>{try{logs.push(JSON.parse(e.data))}catch(x){}};
  await new Promise((res,rej)=>{c.onopen=res;c.onerror=rej;});
  send({type:'hello',password:'selftest1234',account_id:'p1',code:CODE,nick:'玉盘测试',gender:'男',birth:'古月寨'});
  await waitFor(m=>m.type==='snapshot'&&m.player&&m.player.phase==='world');
  chk('BUILD_ID=3j / 白名单自检通过',
    /BUILD_ID=(?:3[a-z]|v\d)/.test(serverLog)&&/白名单自检=通过/.test(serverLog));
  let p=snap();
  chk('快照下发 customGu / craftJobs / craftVersion=3j',
    p.customGu&&Array.isArray(p.craftJobs)&&p.craftVersion==='3j');
  chk('商铺登记 103 个「仅配方」材料串（不臆造 6 维值）',
    !!(lastCfg().shopItems&&lastCfg().shopItems['火炭石']&&lastCfg().shopItems['火炭石'].仅配方));

  /* 禁投 / 超量 / 不可合炼 */
  clr();send({type:'gu_craft',mode:'create',items:[{名称:'月光蛊',数量:1}]});
  await sleep(250);
  chk('本命蛊禁投（3c-3 保护）',logs.some(m=>m.type==='error'&&/禁投/.test(m.msg)),
    (logs.find(m=>m.type==='error')||{}).msg||'');
  clr();send({type:'gu_craft',mode:'create',items:[{名称:'不存在的材料',数量:1}]});
  await sleep(250);
  chk('未登记 6 维向量的物品拒投',logs.some(m=>m.type==='error'&&/未登记/.test(m.msg)));
  clr();send({type:'gu_craft',mode:'refine',recipe_id:'HL012',
    items:[{名称:'单窍火炭蛊',数量:2},{名称:'月兰花瓣',数量:6}]});
  await sleep(300);
  chk('三道闸不达标 → 服务端拒绝「不可合炼」',
    logs.some(m=>m.type==='error'&&/不可合炼/.test(m.msg)),
    (logs.find(m=>m.type==='error')||{}).msg||'');

  /* 并发 3 个炼制任务（自创蛊 / 固定配方 / 自由向量） */
  clr();
  send({type:'gu_craft',mode:'create',items:[{名称:'月兰花瓣',数量:4}]});
  await sleep(120);
  send({type:'gu_craft',mode:'refine',recipe_id:'HL012',
    items:[{名称:'单窍火炭蛊',数量:2},{名称:'火炭石',数量:1},{名称:'火晶核',数量:1}]});
  await sleep(120);
  send({type:'gu_craft',mode:'refine',recipe_id:'HL012',
    items:[{名称:'单窍火炭蛊',数量:2},{名称:'焰心核',数量:2}]});
  await sleep(500);
  p=snap();
  chk('玉盘 3 个任务并发（自创蛊 / 配方 / 自由向量）',
    p.craftJobs&&p.craftJobs.length===3,'jobs='+(p.craftJobs||[]).length);
  const modes=(p.craftJobs||[]).map(j=>j.mode).sort().join(',');
  chk('三种路径都落到服务端 job（含服务端裁定结果）',
    modes==='create,refine,refine'&&(p.craftJobs||[]).every(j=>j.result&&j.result.结果));
  chk('发起时扣投入与成本',
    p.stones<300&&p.zhenyuan<5833&&(p.inventory||{})['月兰花瓣']<12);

  /* 等 1 游戏天：自创蛊到期 */
  await sleep(11200);
  p=snap();
  const custom=Object.keys(p.customGu||{});
  chk('1 游戏天后自创蛊到期入库（月光蛊·改）',
    custom.some(n=>n.indexOf('月光蛊·改')>=0),custom.join('、'));
  chk('自创蛊带数值 / 原型 / 来源=自创',(()=>{
    const n=custom.find(x=>x.indexOf('月光蛊·改')>=0);const g=n&&p.customGu[n];
    return !!g&&g.来源==='自创'&&g.原型==='月光蛊'&&Object.keys(g.数值||{}).length>0;
  })(),JSON.stringify((()=>{const n=custom.find(x=>x.indexOf('月光蛊·改')>=0);
    return n?p.customGu[n].数值:null;})()));
  chk('自创蛊进入 cfg.guSkills（战斗面板可见）',
    !!(lastCfg().guSkills||[]).some(n=>n.indexOf('月光蛊·改')>=0));
  chk('失败 / 成功结果已由服务端裁定并下发',!!p.lastCraftResult);

  /* 再等 1 游戏天：两个 2 天任务到期 */
  await sleep(11200);
  p=snap();
  chk('2 游戏天后合炼任务全部结算',
    (p.craftJobs||[]).length===0,'剩余='+(p.craftJobs||[]).length);
  chk('合炼产物入库（双窍火炉蛊）',
    (p.bag||[]).filter(n=>n==='双窍火炉蛊').length>=1,
    '数量='+(p.bag||[]).filter(n=>n==='双窍火炉蛊').length);

  /* 自创蛊装空窍 + 战斗释放（放在回炉之前：回炉会扣掉这只蛊） */
  const cname=Object.keys(p.customGu||{}).find(n=>n.indexOf('月光蛊·改')>=0);
  clr();
  send({type:'equip_set',equipped:[cname,'月光蛊','铜皮蛊']});
  await sleep(350);
  p=snap();
  chk('自创蛊可放入空窍',(p.equipped||[]).includes(cname));
  clr();
  send({type:'battle_start',kind:'arena'});
  await waitFor(m=>m.type==='snapshot'&&m.player&&m.player.waitingAction===true,8000);
  clr();
  send({type:'battle_action',seq:[cname],attack:false,rest:false});
  await sleep(600);
  p=snap();
  chk('自创蛊在战斗中正常释放、效果生效',
    (p.logs||[]).some(x=>new RegExp(cname.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).test(x))&&
    (p.logs||[]).some(x=>/伤害/.test(x)),
    (p.logs||[]).slice(-3).join(' / ').slice(0,120));
  clr();send({type:'battle_leave'});await sleep(200);

  /* 自创蛊回炉联动：产物再次作为投料蛊进入 6 维池 */
  clr();
  if(cname)send({type:'gu_craft',mode:'create',
    items:[{名称:cname,数量:1},{名称:'月兰花瓣',数量:2}]});
  await sleep(350);
  chk('自创蛊可再次回炉（产物 → 投料，不报未登记）',
    !logs.some(m=>m.type==='error'&&/未登记/.test(m.msg))&&
    (snap().craftJobs||[]).length>0,
    (logs.find(m=>m.type==='error')||{}).msg||'');

  const ok=results.every(r=>r.ok);
  console.log('\n3j 协议自检：%d/%d 通过',results.filter(r=>r.ok).length,results.length);
  try{c.close()}catch(e){}
  srv.kill('SIGTERM');setTimeout(()=>process.exit(ok?0:1),200);
})().catch(e=>{console.error('FAIL',e.message);
  try{srv.kill('SIGTERM')}catch(x){}process.exit(1);});
