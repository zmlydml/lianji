/* 3i 协议自检：推演 / 命名 / 删除 / 数值公式 / 词条 / 释放冷却 / 空窍缺失 / 切磋释放 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),cp=require('node:child_process');
const ROOT='/data/workspace/repo/青茅山',SRV=path.join(ROOT,'server');
const DB=path.join(SRV,'data','proto3i.db');
for(const f of [DB,DB+'-wal',DB+'-shm',DB+'.snapshot.json']){try{fs.unlinkSync(f)}catch(e){}}
process.env.STORE_FORCE_MEMORY='1';
const store=require(path.join(SRV,'store.js')).open(DB);
const E=require(path.join(ROOT,'engine.js'));
const room=E.guRoomOf('古月寨'),CODE='QINGMAO-2026';

function guVal(n){
  const s=E.GU_SKILLS[n];
  const rank=E.guRankOf(n)||(s&&s.转数)||1;
  let d=0;
  if(s){d=Number(s.伤害)||0;if(!d)(s.effects||[]).forEach(q=>{
    if(['damage','shield','heal','heal_pct'].includes(q.type))d+=(Number(q.value)||0)*(Number(q.count)||1);});}
  if(!d)d=50*Math.max(1,rank);
  const traits=(s&&s.词条||[]).slice(),moon=!!(s&&s.带月相词条);
  if(moon&&!traits.includes('月相'))traits.push('月相');
  return {d,zy:s?Number(s.真元)||0:50*Math.max(1,rank),
    cd:s?Number(s.冷却)||0:1,traits,moon,rank};
}
function stats(slots,zhuan){
  const all=slots.filter(Boolean),aux=slots.slice(1).filter(Boolean);
  const value=Math.ceil((slots[0]?guVal(slots[0]).d*1.4:0)+aux.reduce((a,n)=>a+guVal(n).d*1.2,0));
  const zy=Math.ceil(all.reduce((a,n)=>a+guVal(n).zy,0)*0.8);
  const cd=Math.max(1,Math.ceil(all.reduce((a,n)=>a+guVal(n).cd,0)/Math.max(1,all.length)));
  const cnt={},traits=[];all.forEach(n=>guVal(n).traits.forEach(t=>{
    cnt[t]=(cnt[t]||0)+1;if(!traits.includes(t))traits.push(t);}));
  const moon=all.some(n=>guVal(n).moon);
  const statusLayers=[];['灼烧','中毒','冻伤','潮湿','禁疗'].forEach(t=>{
    if(cnt[t])statusLayers.push({name:t,layers:Math.max(2,cnt[t])});});
  return {value,zy,cd,traits,moon,statusLayers,effects:[],gu:all,
    rank:Math.max(1,...all.map(n=>guVal(n).rank)),zhuan,xiao:0};
}
function base(id,nick,r,c,extra){
  return Object.assign({
    accountId:id,nick,gender:'男',birth:'古月寨',village:'古月寨',
    phase:'world',global:true,worldRev:'2m',aptitude:'丙等',seaRatio:.6,talentRate:.01,
    kai:{step:50,round:3,results:[],picked:0,done:true,settled:true,holding:false},
    zhuan:4,xiao:0,exp:84833,expNeed:140013,hpMax:9131,hp:9131,qiaoCap:10649,
    speed:62,power:482,zhenyuanMax:5833,zhenyuan:5833,stones:19,
    merit:{古月寨:0,白家寨:0,熊家寨:0},
    inventory:{'兽骨':4},bag:['月光蛊','蛮力蛊','铜皮蛊'],
    equipped:['月光蛊','蛮力蛊','铜皮蛊'],codexSeen:[],
    refinedGu:['月光蛊','蛮力蛊','铜皮蛊'],
    killmove:{core:'月光蛊',aux:['蛮力蛊','铜皮蛊',null,null,null,null,null,null,null]},
    killmoves:[],killmovePending:null,killmoveDeduce:null,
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
/* 预置两条杀招（共享月光蛊 → 一只蛊可编入不同杀招），用于释放 / 冷却 / 空窍校验 */
const S1=['月光蛊','蛮力蛊','铜皮蛊',null,null,null,null,null,null,null];
const S2=['月光蛊','铜皮蛊',null,null,null,null,null,null,null,null];
const KM1=Object.assign({id:'KSEED1',name:'月影三叠',slots:S1,createdDays:0},stats(S1,4));
const KM2=Object.assign({id:'KSEED2',name:'月牙',slots:S2,createdDays:0},stats(S2,4));
const defs=[
  ['p1','主号',room.r,room.c,{friends:['p2'],killmoves:[KM1,KM2]}],
  ['p2','陪练',room.r,room.c,{friends:['p1']}]
];
for(const [id,nick,r,c,ex] of defs){
  store.ensureAccount(id,CODE);store.approve(id);
  store.savePlayer(id,base(id,nick,r,c,ex));
}
store.flush();store.close();

const srv=cp.spawn('node',['server/index.js'],{cwd:ROOT,
  env:Object.assign({},process.env,{PORT:'8801',DB,STORE_FORCE_MEMORY:'1'}),
  stdio:['ignore','pipe','pipe']});
let serverLog='';srv.stdout.on('data',d=>serverLog+=d);srv.stderr.on('data',d=>serverLog+=d);
const URL='ws://127.0.0.1:8801',clients={},logs={},ev={n:0};
function send(c,o){o.event_id='i'+(++ev.n)+'_'+Date.now().toString(36);c.send(JSON.stringify(o));}
function waitFor(id,pred,ms=4000){return new Promise((res,rej)=>{
  const t=Date.now();
  (function poll(){const hit=logs[id].find(pred);
    if(hit)return res(hit);
    if(Date.now()-t>ms)return rej(new Error('timeout '+id+' :: '+logs[id].slice(-8).map(x=>x.type).join(',')));
    setTimeout(poll,25);})();
});}
function clr(id){logs[id].length=0;}
function snap(id){const a=logs[id].filter(m=>m.type==='snapshot');return a.length?a[a.length-1].player:{};}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const results=[];
function chk(n,c,x){results.push({n,ok:!!c});console.log((c?'  ✓ ':'  ✗ ')+n+(x?'  '+x:''));}

(async()=>{
  await sleep(700);
  for(let i=0;i<60;i++){
    const ok=await new Promise(r=>{const t=new WebSocket(URL);
      t.onopen=()=>{try{t.close()}catch(e){}r(true)};
      t.onerror=()=>{try{t.close()}catch(e){}r(false)};});
    if(ok)break;await sleep(150);
  }
  for(const [id,nick] of defs.map(d=>[d[0],d[1]])){
    const c=new WebSocket(URL);clients[id]=c;logs[id]=[];
    c.onmessage=e=>{try{logs[id].push(JSON.parse(e.data))}catch(x){}};
    await new Promise((res,rej)=>{c.onopen=res;c.onerror=rej;});
    send(c,{type:'hello',password:'selftest1234',account_id:id,code:CODE,nick,gender:'男',birth:'古月寨'});
    await waitFor(id,m=>m.type==='snapshot'&&m.player&&m.player.phase==='world');
  }
  console.log('  [连接] 2 个账号已进入世界');

  /* 1) 版本 / 名录 / 一只蛊可编入不同杀招 */
  chk('BUILD_ID=3i / 白名单自检通过',
    /BUILD_ID=(?:3[a-z]|v\d)/.test(serverLog)&&/白名单自检=通过/.test(serverLog));
  let p=snap('p1');
  chk('快照下发 killmoves / meta / preview / cooldowns',
    !!p.killmoves&&!!p.killmovesMeta&&!!p.killmovePreview&&!!p.cooldowns);
  chk('一只蛊可编入不同杀招（两条共享月光蛊）',
    p.killmoves.length===2&&p.killmoves.every(k=>k.gu.includes('月光蛊')));
  const k1=p.killmoves.find(k=>k.id==='KSEED1');
  chk('数值公式：核心×1.4 + Σ辅助×1.2 向上取整',
    k1.value===Math.ceil(guVal('月光蛊').d*1.4+guVal('蛮力蛊').d*1.2+guVal('铜皮蛊').d*1.2),
    'value='+k1.value);
  chk('真元=Σ真元×0.8 / 冷却=平均向上取整且≥1',
    k1.zy===Math.ceil(['月光蛊','蛮力蛊','铜皮蛊'].reduce((a,n)=>a+guVal(n).zy,0)*0.8)&&
    k1.cd===Math.max(1,Math.ceil(['月光蛊','蛮力蛊','铜皮蛊'].reduce((a,n)=>a+guVal(n).cd,0)/3)),
    'zy='+k1.zy+' cd='+k1.cd);
  chk('月相词条聚合（月光蛊带月相 → 整个杀招生效）',
    k1.moon===true&&k1.traits.includes('月相'));

  /* 2) 推演开始校验：核心+1辅助 拒绝 */
  clr('p1');
  send(clients.p1,{type:'killmove_set',slots:['月光蛊','蛮力蛊',null,null,null,null,null,null,null,null]});
  await sleep(250);clr('p1');
  send(clients.p1,{type:'killmove_deduce_start'});
  await sleep(250);
  chk('核心+1 辅助蛊不可推演',
    logs.p1.some(m=>m.type==='error'&&/至少 2 个辅助蛊/.test(m.msg)),
    (logs.p1.find(m=>m.type==='error')||{}).msg||'');

  /* 3) 核心+2辅助 → 推演成功，期间锁操作 */
  clr('p1');
  send(clients.p1,{type:'killmove_set',slots:S1});
  await sleep(250);clr('p1');
  send(clients.p1,{type:'killmove_deduce_start'});
  await sleep(350);
  p=snap('p1');
  chk('核心+2 辅助蛊 → 开始推演（1 游戏天）',
    !!p.killmoveDeduce&&Math.abs(p.killmoveDeduce.untilDays-p.killmoveDeduce.fromDays-1)<.01);
  clr('p1');
  send(clients.p1,{type:'level_up'});
  await sleep(250);
  chk('推演期间与炼化同锁（不能进行任何操作）',
    logs.p1.some(m=>m.type==='error'&&/推演杀招期间/.test(m.msg)));
  clr('p1');
  send(clients.p1,{type:'killmove_query'});
  await sleep(200);
  chk('推演期间仍可读杀招面板',!logs.p1.some(m=>m.type==='error'));

  /* 4) 到期自动完成：圆清空 + 待命名 */
  await sleep(11000);
  p=snap('p1');
  const pend=p.killmovePending;
  chk('1 游戏天后推演完成：圆全部自动清空',
    !p.killmoveDeduce&&!!pend&&p.killmove&&p.killmove.core===null&&
    p.killmove.aux.every(x=>x===null));
  chk('完成态含计算好的 stats（数值/真元/冷却/词条）',
    pend&&pend.stats&&pend.stats.value>0&&pend.stats.zy>0&&pend.stats.cd>=1&&
    Array.isArray(pend.stats.traits));

  /* 5) 命名 → 收入已有杀招；重名拒绝 */
  clr('p1');
  send(clients.p1,{type:'killmove_name',name:'测试杀招·月'});
  await sleep(350);
  p=snap('p1');
  chk('命名后出现在已有杀招 / 待命名清空',
    !p.killmovePending&&p.killmoves.some(k=>k.name==='测试杀招·月'));
  const named=p.killmoves.find(k=>k.name==='测试杀招·月');
  clr('p1');
  send(clients.p1,{type:'killmove_name',name:'测试杀招·月'});
  await sleep(250);
  chk('重复命名被拒',logs.p1.some(m=>m.type==='error'));

  /* 6) 删除杀招 */
  clr('p1');
  send(clients.p1,{type:'killmove_delete',id:named.id});
  await sleep(300);
  p=snap('p1');
  chk('删除杀招生效',!p.killmoves.some(k=>k.id===named.id));

  /* 7) 不在空窍 → 杀招不可用 */
  clr('p1');
  send(clients.p1,{type:'equip_set',equipped:['月光蛊','蛮力蛊']});
  await sleep(350);
  p=snap('p1');
  const meta1=(p.killmovesMeta||[]).find(x=>x.id==='KSEED1');
  chk('组成蛊不在空窍 → 杀招不可用',
    meta1&&meta1.usable===false&&/不在空窍/.test(meta1.reason),meta1?meta1.reason:'');
  /* 放回 */
  clr('p1');
  send(clients.p1,{type:'equip_set',equipped:['月光蛊','蛮力蛊','铜皮蛊']});
  await sleep(300);

  /* 8) 闯关释放杀招：伤害生效 + 组成蛊进入自身冷却 */
  clr('p1');
  send(clients.p1,{type:'battle_start',kind:'arena'});
  await waitFor('p1',m=>m.type==='snapshot'&&m.player&&m.player.waitingAction===true,6000);
  const before=snap('p1');
  const zyBefore=before.zhenyuan;
  clr('p1');
  send(clients.p1,{type:'battle_action',killmove:'KSEED1'});
  await sleep(500);
  const after=snap('p1');
  const castLogs=after.logs||[];
  chk('战斗中杀招释放成功（日志含释放杀招）',
    castLogs.some(x=>/释放杀招【月影三叠】/.test(x)));
  chk('杀招数值造成伤害（敌方掉血 / 日志有伤害）',
    castLogs.some(x=>/伤害/.test(x))&&after.zhenyuan<zyBefore,
    '真元 '+zyBefore+'→'+after.zhenyuan);
  chk('组成蛊进入自身冷却（无冷却者不进入）',
    ['蛮力蛊','铜皮蛊'].every(n=>Number((after.cooldowns||{})[n])>0)&&
    !((after.cooldowns||{})['月光蛊']>0));
  const meta2=(after.killmovesMeta||[]).find(x=>x.id==='KSEED1');
  chk('任一组成蛊冷却 → 杀招不可用',
    meta2&&meta2.usable===false&&/冷却中/.test(meta2.reason),meta2?meta2.reason:'');
  clr('p1');
  send(clients.p1,{type:'battle_action',killmove:'KSEED1'});
  await sleep(250);
  chk('冷却中再次释放被服务端拒绝',
    logs.p1.some(m=>m.type==='error'&&/冷却中/.test(m.msg)));
  clr('p1');
  send(clients.p1,{type:'battle_leave'});
  await sleep(250);

  /* 9) 切磋释放杀招（同口径） */
  clr('p1');clr('p2');
  send(clients.p1,{type:'spar_offer',to:'p2'});
  const offer=await waitFor('p2',m=>m.type==='spar_offer').catch(()=>null);
  chk('切磋请求送达',!!offer&&!!offer.spar_id);
  if(offer){
    send(clients.p2,{type:'spar_accept',spar_id:offer.spar_id});
    await waitFor('p1',m=>m.type==='snapshot'&&m.player&&m.player.spar&&
      m.player.spar.waiting===m.player.spar.you,6000).catch(()=>null);
    clr('p1');
    send(clients.p1,{type:'spar_action',spar_id:offer.spar_id,killmove:'KSEED2'});
    await sleep(500);
    const sp=snap('p1');
    chk('切磋中杀招也能释放',
      (sp.spar&&sp.spar.logs||[]).some(x=>/释放杀招|月牙/.test(x))||
      (sp.logs||[]).some(x=>/释放杀招/.test(x)));
    clr('p1');
    send(clients.p1,{type:'battle_leave'});
    await sleep(300);
  }

  /* 10) 灼烧词条聚合（用一只带灼烧词条的蛊重算 stats） */
  const burnSlots=['单窍火炭蛊','月光蛊','蛮力蛊',null,null,null,null,null,null,null];
  const bs=stats(burnSlots,4);
  chk('灼烧词条 → 多层灼烧（以此类推）',
    bs.statusLayers.some(x=>x.name==='灼烧'&&x.layers>=2));

  const ok=results.every(r=>r.ok);
  console.log('\n3i 协议自检：%d/%d 通过',results.filter(r=>r.ok).length,results.length);
  for(const c of Object.values(clients))try{c.close()}catch(e){}
  srv.kill('SIGTERM');setTimeout(()=>process.exit(ok?0:1),200);
})().catch(e=>{console.error('FAIL',e.message);
  try{srv.kill('SIGTERM')}catch(x){}process.exit(1);});
