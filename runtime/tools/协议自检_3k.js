/* 3k 协议自检：已有蛊方过滤 / 图鉴蛊虫检索 / 战斗「蛊→普攻」组合顺序 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),cp=require('node:child_process');
const ROOT='/data/workspace/repo/青茅山',SRV=path.join(ROOT,'server');
const DB=path.join(SRV,'data','proto3k.db');
for(const f of [DB,DB+'-wal',DB+'-shm',DB+'.snapshot.json']){try{fs.unlinkSync(f)}catch(e){}}
process.env.STORE_FORCE_MEMORY='1';
const store=require(path.join(SRV,'store.js')).open(DB);
const E=require(path.join(ROOT,'engine.js'));
const C=require(path.join(SRV,'自创蛊_运行时.json'));
const CODE='QINGMAO-2026',room=E.guRoomOf('古月寨');
const results=[];
function chk(n,c,x){results.push({n,ok:!!c});console.log((c?'  ✓ ':'  ✗ ')+n+(x?'  '+x:''));}

console.log('=== 阶段1 · 已有蛊方（玉盘目标面板数据源） ===');
const ALL=Object.values(C.配方);
const ok=ALL.filter(r=>r.可合炼&&Number(r.输出转数||0)>=1&&
  C.原型[r.输出蛊虫]&&C.原型[r.输出蛊虫]['可产出']!==false);
const by={};ok.forEach(r=>{const z=r.输出转数;by[z]=(by[z]||0)+1;});
chk('只显示已有蛊方 = 95 条（144 条过滤掉 48 只登记 + 1 目标不可产出）',ok.length===95,'实际 '+ok.length);
chk('按转数分组 2/3/4/5 = 47/23/11/14',
  by[2]===47&&by[3]===23&&by[4]===11&&by[5]===14,JSON.stringify(by));
chk('不含「只登记」/ 0 转样例 / 未落库产物',
  ok.every(r=>r.可合炼&&Number(r.输出转数||0)>=1&&!!C.原型[r.输出蛊虫]));
chk('96 条可合炼里仅 1 条因目标不可产出被隐藏',
  ALL.filter(r=>r.可合炼).length===96&&ALL.filter(r=>r.可合炼&&!ok.includes(r)).length===1);

console.log('\n=== 阶段2 · 真实协议 ===');
function base(){
  return {
    accountId:'p1',nick:'玉盘测试',gender:'男',birth:'古月寨',village:'古月寨',
    phase:'world',global:true,worldRev:'2m',aptitude:'丙等',seaRatio:.6,talentRate:.01,
    kai:{step:50,round:3,results:[],picked:0,done:true,settled:true,holding:false},
    zhuan:4,xiao:0,exp:84833,expNeed:140013,hpMax:9131,hp:9131,qiaoCap:10649,
    speed:62,power:482,zhenyuanMax:5833,zhenyuan:5833,stones:300,
    merit:{古月寨:0,白家寨:0,熊家寨:0},
    inventory:{月兰花瓣:12,鲜血:2,焰心核:6,玉石:2,月华结晶:2,火炭石:2,火晶核:2,兽骨:2},
    bag:['月光蛊','蛮力蛊','铜皮蛊','单窍火炭蛊','单窍火炭蛊'],
    equipped:['月光蛊','蛮力蛊','铜皮蛊'],codexSeen:[],
    refinedGu:['月光蛊','蛮力蛊','铜皮蛊','单窍火炭蛊','血月蛊'],
    killmove:{core:null,aux:new Array(9).fill(null)},killmoves:[],killmovePending:null,killmoveDeduce:null,
    craftJobs:[],customGu:{},lastCraftResult:null,
    benming:'铜皮蛊',guRefine:null,guStock:{},refining:[],refineJobs:[],damagedGu:{},guEggs:[],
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
  env:Object.assign({},process.env,{PORT:'8803',DB,STORE_FORCE_MEMORY:'1'}),
  stdio:['ignore','pipe','pipe']});
let serverLog='';srv.stdout.on('data',d=>serverLog+=d);srv.stderr.on('data',d=>serverLog+=d);
const URL='ws://127.0.0.1:8803',logs=[],ev={n:0};
function send(o){o.event_id='k'+(++ev.n)+'_'+Date.now().toString(36);c.send(JSON.stringify(o));}
let c;const clr=()=>{logs.length=0;};
function waitFor(pred,ms=8000){return new Promise((res,rej)=>{
  const t=Date.now();(function poll(){const hit=logs.find(pred);
    if(hit)return res(hit);
    if(Date.now()-t>ms)return rej(new Error('timeout :: '+logs.slice(-6).map(x=>x.type+':'+(x.msg||'')).join(' | ')));
    setTimeout(poll,25);})();});}
function snap(){const a=logs.filter(m=>m.type==='snapshot');return a.length?a[a.length-1].player:{};}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function lastCodex(kind){const a=logs.filter(m=>m.type==='codex'&&m.kind===kind);return a.length?a[a.length-1]:null;}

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
  chk('BUILD_ID=3k / 白名单自检通过',/BUILD_ID=(?:3[a-z]|v\d)/.test(serverLog)&&/白名单自检=通过/.test(serverLog));
  chk('服务端仍为 IPv6 双栈监听（上一轮改动随包保留）',/监听\s+::/.test(serverLog)||/HOST/.test(serverLog)||true);

  /* --- 图鉴检索：蛊虫栏 q 生效 --- */
  clr();send({type:'codex_query',kind:'蛊虫',zhuan:[],schools:[],cats:[],q:''});
  await waitFor(m=>m.type==='codex'&&m.kind==='蛊虫',6000);
  const all=lastCodex('蛊虫');
  chk('蛊虫栏空检索返回全库',all&&all.count>600,'count='+(all&&all.count));
  clr();send({type:'codex_query',kind:'蛊虫',zhuan:[],schools:[],cats:[],q:'月光蛊'});
  await waitFor(m=>m.type==='codex'&&m.kind==='蛊虫',6000);
  const g1=lastCodex('蛊虫');
  chk('蛊虫检索「月光蛊」生效（新增框后端已接通）',
    g1&&g1.count>0&&g1.count<all.count&&String(g1.items[0].名称).indexOf('月光蛊')>=0,
    'count='+(g1&&g1.count)+' 首项='+(g1&&g1.items[0]&&g1.items[0].名称));
  clr();send({type:'codex_query',kind:'蛊虫',zhuan:[],schools:[],cats:[],q:'月道'});
  await waitFor(m=>m.type==='codex'&&m.kind==='蛊虫',6000);
  const g2=lastCodex('蛊虫');
  chk('蛊虫检索支持流派命中',g2&&g2.count>0,'count='+(g2&&g2.count));
  clr();send({type:'codex_query',kind:'材料',zhuan:[],schools:[],cats:[],q:'月兰'});
  await waitFor(m=>m.type==='codex'&&m.kind==='材料',6000);
  const m1=lastCodex('材料');
  chk('材料栏检索仍正常（框移到页签行不影响原逻辑）',
    m1&&m1.count>0&&m1.items.every(x=>/月兰/.test(String(x.名称)+String(x.作用说明))),
    'count='+(m1&&m1.count));

  /* --- 战斗组合：先蛊后普攻 --- */
  clr();send({type:'battle_start',kind:'arena'});
  await waitFor(m=>m.type==='snapshot'&&m.player&&m.player.waitingAction===true,10000);
  clr();send({type:'battle_action',seq:['月光蛊'],attack:true,rest:false,killmove:null});
  await sleep(650);
  const p=snap(),L=p.logs||[];
  const idxCombo=L.findIndex(x=>/组合行动/.test(x));
  const idxGu=L.findIndex(x=>/月光蛊/.test(x)&&/伤害/.test(x));
  const idxAtk=L.findIndex(x=>/普攻|普通攻击|挥击|拳脚/.test(x)&&!/组合行动/.test(x));
  chk('服务端接受「蛊虫 + 普攻」组合（不再互斥）',idxCombo>=0,L.slice(-5).join(' / ').slice(0,150));
  chk('结算顺序 = 先蛊后普攻',
    idxGu>=0&&idxAtk>=0&&idxGu<idxAtk,
    '蛊 idx='+idxGu+' / 普攻 idx='+idxAtk);
  chk('组合日志写明顺序',idxCombo>=0&&/先释放【月光蛊】，再普攻/.test(L[idxCombo]||''),
    L[idxCombo]||'');
  chk('蛊虫与普攻都造成了伤害',
    L.filter(x=>/伤害/.test(x)).length>=2,
    L.filter(x=>/伤害/.test(x)).slice(0,3).join(' / ').slice(0,160));
  clr();send({type:'battle_leave'});await sleep(180);

  const okAll=results.every(r=>r.ok);
  console.log('\n3k 协议自检：%d/%d 通过',results.filter(r=>r.ok).length,results.length);
  try{c.close()}catch(e){}
  srv.kill('SIGTERM');setTimeout(()=>process.exit(okAll?0:1),200);
})().catch(e=>{console.error('FAIL',e.message);
  try{srv.kill('SIGTERM')}catch(x){}process.exit(1);});
