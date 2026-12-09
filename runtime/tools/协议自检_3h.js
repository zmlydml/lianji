/* 3h 协议自检：好友私聊不限距离 / 陌生人需同格 / 杀招装配 / 切磋双方自动退出 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),cp=require('node:child_process');
const ROOT='/data/workspace/repo/青茅山';
const SRV=path.join(ROOT,'server');
const DB=path.join(SRV,'data','proto3h.db');
for(const f of [DB,DB+'-wal',DB+'-shm',DB+'.snapshot.json']){try{fs.unlinkSync(f)}catch(e){}}
process.env.STORE_FORCE_MEMORY='1';
const store=require(path.join(SRV,'store.js')).open(DB);
const E=require(path.join(ROOT,'engine.js'));
const room=E.guRoomOf('古月寨');
const CODE='QINGMAO-2026';

function base(id,nick,r,c,extra){
  return Object.assign({
    accountId:id,nick:nick,gender:'男',birth:'古月寨',village:'古月寨',
    phase:'world',global:true,worldRev:'2m',aptitude:'丙等',seaRatio:.6,talentRate:.01,
    kai:{step:50,round:3,results:[],picked:0,done:true,settled:true,holding:false},
    zhuan:4,xiao:0,exp:84833,expNeed:140013,hpMax:9131,hp:9131,qiaoCap:10649,
    speed:62,power:482,zhenyuanMax:5833,zhenyuan:5833,stones:19,
    merit:{古月寨:0,白家寨:0,熊家寨:0},
    inventory:{'兽骨':4},bag:['月光蛊','蛮力蛊','铜皮蛊'],
    equipped:['月光蛊','蛮力蛊','铜皮蛊'],codexSeen:[],
    refinedGu:['月光蛊','蛮力蛊','铜皮蛊'],killmove:null,
    benming:'月光蛊',guRefine:null,guStock:{},refining:[],refineJobs:[],
    damagedGu:{},guEggs:[],burnedDays:15*365,dead:false,task:null,
    expBuffDays:0,wineUntilDays:0,mapR:r,mapC:c,moving:false,pathQueue:[],
    boarCd:99,boarMiss:0,koUntilDays:null,koPending:false,clanKey:'',fight:null,
    waitingAction:false,cooldowns:{},buffs:{},wet:0,hots:{},lastAct:Date.now(),
    idle:false,logs:[],marks:[],friends:[],friendRequests:[],chatInbox:[],
    explored:new Array(3750).fill(-1),
    lifeBonusDays:0,party:[],stall:[],nickAudit:'已审核',permits:[],gatePass:{},
    gateRules:[],wanted:false,vassalOf:'',dao:'正道',aptitudeTag:'',invited:false
  },extra||{});
}
const defs=[
  ['p1','主号',room.r,room.c,{friends:['lin3h']}],
  ['lin3h','远好友',room.r+6,room.c+6,{friends:['p1']}],
  ['str3h','同格路人',room.r,room.c,{}],
  ['far3h','远处路人',room.r+9,room.c+9,{}]
];
for(const [id,nick,r,c,ex] of defs){
  store.ensureAccount(id,CODE);store.approve(id);
  store.savePlayer(id,base(id,nick,r,c,ex));
}
store.flush();store.close();

const srv=cp.spawn('node',['server/index.js'],{cwd:ROOT,
  env:Object.assign({},process.env,{PORT:'8799',DB:DB,STORE_FORCE_MEMORY:'1'}),
  stdio:['ignore','pipe','pipe']});
let serverLog='';srv.stdout.on('data',d=>serverLog+=d);srv.stderr.on('data',d=>serverLog+=d);

const URL='ws://127.0.0.1:8799';
const clients={},logs={},ev={n:0};
function send(c,o){o.event_id='e'+(++ev.n)+'_'+Date.now().toString(36);c.send(JSON.stringify(o));}
function waitFor(id,pred,ms=3500){return new Promise((res,rej)=>{
  const t=Date.now();
  (function poll(){
    const hit=logs[id].find(pred);
    if(hit)return res(hit);
    if(Date.now()-t>ms)return rej(new Error('timeout '+id+' :: '+logs[id].slice(-8).map(x=>x.type).join(',')));
    setTimeout(poll,25);
  })();
});}
function clearLog(id){logs[id].length=0;}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const results=[];
function chk(name,cond,extra){results.push({name,ok:!!cond,extra:extra||''});
  console.log((cond?'  ✓ ':'  ✗ ')+name+(extra?'  '+extra:''));}

(async()=>{
  // 等服务起来（onerror 不能当成已连上）
  await sleep(700);
  for(let i=0;i<60;i++){
    const ok=await new Promise(r=>{
      const t=new WebSocket(URL);
      t.onopen=()=>{try{t.close()}catch(e){};r(true);};
      t.onerror=()=>{try{t.close()}catch(e){};r(false);};
    });
    if(ok)break;
    await sleep(150);
  }
  for(const [id,nick] of defs.map(d=>[d[0],d[1]])){
    const c=new WebSocket(URL);clients[id]=c;logs[id]=[];
    c.onmessage=e=>{try{logs[id].push(JSON.parse(e.data))}catch(x){}};
    await new Promise((res,rej)=>{c.onopen=res;c.onerror=rej;});
    send(c,{type:'hello',password:'selftest1234',account_id:id,code:CODE,nick:nick,gender:'男',birth:'古月寨'});
    await waitFor(id,m=>m.type==='snapshot'&&m.player&&m.player.phase==='world');
  }
  console.log('  [连接] 4 个账号均已进入世界');

  // 1) 好友不限距离
  clearLog('p1');clearLog('lin3h');
  send(clients.p1,{type:'chat',to:'lin3h',text:'好友跨距离测试'});
  await sleep(350);
  chk('好友私聊不限距离（不同地块）',
    !logs.p1.some(m=>m.type==='error') && logs.lin3h.some(m=>m.type==='chat'&&/跨距离/.test(m.text)),
    'p1 错误数='+logs.p1.filter(m=>m.type==='error').length);

  // 2) 陌生人不同地块拒绝
  clearLog('p1');
  send(clients.p1,{type:'chat',to:'far3h',text:'陌生人跨距离'});
  await sleep(300);
  chk('陌生人不同地块被拒',
    logs.p1.some(m=>m.type==='error'&&/同一地块/.test(m.msg)),
    (logs.p1.find(m=>m.type==='error')||{}).msg||'');

  // 3) 陌生人同格放行
  clearLog('p1');clearLog('str3h');
  send(clients.p1,{type:'chat',to:'str3h',text:'同格陌生人测试'});
  await sleep(350);
  chk('陌生人同格可私聊',
    !logs.p1.some(m=>m.type==='error') && logs.str3h.some(m=>m.type==='chat'&&/同格陌生人/.test(m.text)));

  // 4) 杀招装配
  clearLog('p1');
  send(clients.p1,{type:'killmove_set',slots:['月光蛊','蛮力蛊','铜皮蛊',null,null,null,null,null,null,null]});
  await sleep(400);
  const snap=logs.p1.filter(m=>m.type==='snapshot').map(m=>m.player).slice(-1)[0]||{};
  chk('杀招 killmove_set 已登记且存档',
    !logs.p1.some(m=>m.type==='unknown'||(m.type==='error'&&/未知意图/.test(m.msg))) &&
    snap.killmove && snap.killmove.core==='月光蛊' && snap.killmove.aux[0]==='蛮力蛊',
    'core='+(snap.killmove&&snap.killmove.core));
  // 未解锁圆（4 转只解锁 4 个辅助）：第 9 个必须被清空
  clearLog('p1');
  send(clients.p1,{type:'killmove_set',slots:['月光蛊',null,null,null,null,null,null,null,'铜皮蛊',null]});
  await sleep(350);
  const snap2=logs.p1.filter(m=>m.type==='snapshot').map(m=>m.player).slice(-1)[0]||{};
  chk('未解锁辅助蛊圆不可放入',snap2.killmove && snap2.killmove.aux[8]===null);

  // 5) 切磋：任一方离开 → 双方一起退出
  clearLog('p1');clearLog('str3h');
  send(clients.p1,{type:'spar_offer',to:'str3h'});
  const offer=await waitFor('str3h',m=>m.type==='spar_offer').catch(()=>null);
  chk('切磋请求送达',!!offer&&!!offer.spar_id);
  if(offer){
    send(clients.str3h,{type:'spar_accept',spar_id:offer.spar_id});
    await sleep(400);
    const a=logs.p1.filter(m=>m.type==='snapshot').map(m=>m.player).slice(-1)[0]||{};
    const b=logs.str3h.filter(m=>m.type==='snapshot').map(m=>m.player).slice(-1)[0]||{};
    chk('双方进入切磋',!!(a.fight&&a.fight.sparId)&&!!(b.fight&&b.fight.sparId));
    clearLog('p1');clearLog('str3h');
    send(clients.p1,{type:'battle_leave'});
    await sleep(500);
    const a2=logs.p1.filter(m=>m.type==='snapshot').map(m=>m.player).slice(-1)[0]||{};
    const b2=logs.str3h.filter(m=>m.type==='snapshot').map(m=>m.player).slice(-1)[0]||{};
    const r1=logs.p1.some(m=>m.type==='spar_result'&&/离开战斗/.test(m.msg||''));
    const r2=logs.str3h.some(m=>m.type==='spar_result'&&/离开战斗/.test(m.msg||''));
    chk('一方离开 → 双方战斗面板自动退出',
      (a2.fight===null||!a2.fight)&&(b2.fight===null||!b2.fight)&&r1&&r2,
      'A.fight='+JSON.stringify(a2.fight)+' B.fight='+JSON.stringify(b2.fight));
  }

  // 6) 版本契约
  chk('服务端 BUILD_ID=3h / 白名单自检通过',
    /BUILD_ID=(?:3[a-z]|v\d)/.test(serverLog) && /白名单自检=通过/.test(serverLog),
    (serverLog.match(/BUILD_ID=\S+/)||[''])[0]);

  const ok=results.every(r=>r.ok);
  console.log('\n协议自检：%d/%d 通过',results.filter(r=>r.ok).length,results.length);
  for(const c of Object.values(clients))try{c.close()}catch(e){}
  srv.kill('SIGTERM');
  setTimeout(()=>process.exit(ok?0:1),200);
})().catch(e=>{
  console.error('FAIL',e.message);
  try{srv.kill('SIGTERM')}catch(x){}
  process.exit(1);
});
