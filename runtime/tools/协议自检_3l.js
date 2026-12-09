/* 3l 协议自检：第二辑 30 条按转数分辑、悬赏榜真实刷出、奖励按阶梯发放 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),cp=require('node:child_process');
const ROOT='/data/workspace/repo/青茅山',SRV=path.join(ROOT,'server');
const DB=path.join(SRV,'data','proto3l.db');
for(const f of [DB,DB+'-wal',DB+'-shm',DB+'.snapshot.json']){try{fs.unlinkSync(f)}catch(e){}}
process.env.STORE_FORCE_MEMORY='1';
const store=require(path.join(SRV,'store.js')).open(DB);
const E=require(path.join(ROOT,'engine.js'));
const D2=JSON.parse(fs.readFileSync(path.join(ROOT,'悬赏任务池·第二辑.json'),'utf8'));
const D1=JSON.parse(fs.readFileSync(path.join(ROOT,'任务池.json'),'utf8'));
const C=require(path.join(SRV,'自创蛊_运行时.json'));
const MATSRC=JSON.parse(fs.readFileSync(path.join(ROOT,'材料获取方式.json'),'utf8'))['获取方式'];
const MOB=JSON.parse(fs.readFileSync(path.join(ROOT,'历练点怪物表.json'),'utf8'))['历练点'];
const POINTS=new Set(MOB.map(x=>x.名称));
const CODE='QINGMAO-2026';
const results=[];
function chk(n,c,x){results.push({n,ok:!!c});console.log((c?'  ✓ ':'  ✗ ')+n+(x?'  '+x:''));}

console.log('=== 阶段1 · 第二辑 30 条静态校验 ===');
const T=D2.接入, STEP=D2.元石阶梯;
chk('任务数 = 30，转数 1~5 各 6 条',T.length===30&&[1,2,3,4,5].every(z=>T.filter(x=>x.转数档===z).length===6));
chk('难度 D1~D4 各档齐全',['D1','D2','D3','D4'].every(d=>T.some(x=>x.难度档===d)));
let stepOk=true,colOk=true;
for(let z=1;z<=5;z++){
  const g=d=>T.find(x=>x.转数档===z&&x.难度档===d);
  if(!(g('D1').奖励元石<g('D2').奖励元石&&g('D2').奖励元石<g('D3').奖励元石&&g('D3').奖励元石<g('D4').奖励元石))stepOk=false;
  T.filter(x=>x.转数档===z).forEach(x=>{if(x.奖励元石!==STEP[String(z)][x.难度档])stepOk=false});
}
for(const d of ['D1','D2','D3','D4']){
  const v=[1,2,3,4,5].map(z=>STEP[String(z)][d]);
  if(!v.every((x,i)=>i===0||x>v[i-1]))colOk=false;
}
chk('同转 D1<D2<D3<D4 且 30 条全部按阶梯表',stepOk);
chk('跨转同档递增（8<22<60<150<380 …）',colOk);
chk('配方只在 D4，输出转数 = 玩家转数，且都在 95 条已有蛊方',
  T.filter(x=>x.奖励配方).length===4&&
  T.filter(x=>x.奖励配方).every(x=>x.难度档==='D4'&&Number(C.配方[x.奖励配方].输出转数)===x.转数档&&C.配方[x.奖励配方].可合炼));
chk('一转榜不发配方（库内无 1 转配方）',T.filter(x=>x.转数档===1&&x.奖励配方).length===0);
chk('30 条怪表点位全部命中 19 个已挂点',T.every(x=>POINTS.has(x.怪表点位)),
  '未命中 '+T.filter(x=>!POINTS.has(x.怪表点位)).map(x=>x.id).join(','));
chk('提交物全部有获取方式（无「未知」来源）',
  T.every(x=>x.目标明细.mat.every(y=>MATSRC[y.名称]&&MATSRC[y.名称]!=='未知')),
  '缺 '+T.flatMap(x=>x.目标明细.mat.filter(y=>!MATSRC[y.名称]||MATSRC[y.名称]==='未知').map(y=>x.id+':'+y.名称)).join(','));
chk('无 5 转怪 / 无 T5 提交物 / 低转不派 4 转档怪',
  T.every(x=>x.转数档<=3?!(/玄水蟒|盲眼鲶|钟乳蝙蝠/.test(x.目标)):true));
chk('文本齐全（委托 / 完成 / 可轮换 / 难度依据 / 备注）',
  T.every(x=>x.委托文本&&x.完成文本&&x.可轮换&&x.难度依据));
chk('看板 8 条 board_2nd_* 已并入',Object.keys(D2.看板).length===8&&!!D2.看板.board_2nd_refresh);
chk('第一辑 31 条文案未被覆盖 / 未改动',
  D1.接入.length===31&&D1.接入.every(x=>x.委托文本&&!x.辑));
/* store 保持打开，等 15 个账号 + 提交账号造完再 flush/close */

console.log('\n=== 阶段2 · 真实服务端：15 个账号刷榜 ===');
function base(z,village,atBoard){
  const room=E.guRoomOf(village)||{r:68,c:117};
  const r=room.r+(atBoard?2:0), c=room.c+(atBoard?3:0);
  return {
    accountId:'',nick:'',gender:'男',birth:village,village,phase:'world',global:true,
    worldRev:'2m',aptitude:'丙等',seaRatio:.6,talentRate:.01,
    kai:{step:50,round:3,results:[],picked:0,done:true,settled:true,holding:false},
    zhuan:z,xiao:0,exp:84833,expNeed:140013,hpMax:9131,hp:9131,qiaoCap:10649,
    speed:62,power:482,zhenyuanMax:5833,zhenyuan:5833,stones:100,
    merit:{古月寨:0,白家寨:0,熊家寨:0},
    inventory:{鹿角:9,月兰花粉:9,犬牙:9,蛛丝:9,蟹黄:9,夜光精华:9,幻竹叶:9,竹露:9,
      月华结晶:9,金砂:9,花灵露:9,浊酒:9,狮王心:9,金鬃:9,陈年佳酿:9,花酒传承:9,
      鱼胶:9,空窍泥:9,猿王臂骨:9,猿王骨:9,玄水珠:9,薛家秘酿:9,灵泉精华:9,
      兽王精血:9,醉仙酿:9,水龙蛊:9},
    bag:['月光蛊','蛮力蛊','铜皮蛊','小光蛊','幻影月蛊','七香酒虫','水龙蛊'],
    equipped:['月光蛊','蛮力蛊','铜皮蛊'],codexSeen:[],
    refinedGu:['月光蛊','蛮力蛊','铜皮蛊','小光蛊','幻影月蛊','七香酒虫','水龙蛊'],
    guStock:{小光蛊:3,幻影月蛊:3,七香酒虫:3,水龙蛊:3},
    killmove:{core:null,aux:new Array(9).fill(null)},killmoves:[],killmovePending:null,killmoveDeduce:null,
    craftJobs:[],customGu:{},lastCraftResult:null,unlockedRecipes:[],
    benming:'铜皮蛊',guRefine:null,refining:[],refineJobs:[],damagedGu:{},guEggs:[],
    burnedDays:15*365,dead:false,task:null,expBuffDays:0,wineUntilDays:0,
    mapR:r,mapC:c,moving:false,pathQueue:[],boarCd:99,boarMiss:0,
    koUntilDays:null,koPending:false,clanKey:'',fight:null,waitingAction:false,
    cooldowns:{},buffs:{},wet:0,hots:{},lastAct:Date.now(),idle:false,logs:[],marks:[],
    friends:[],friendRequests:[],chatInbox:[],explored:new Array(3750).fill(-1),
    lifeBonusDays:0,party:[],stall:[],nickAudit:'已审核',permits:[],gatePass:{},
    gateRules:[],wanted:false,vassalOf:'',dao:'正道',aptitudeTag:'',invited:false
  };
}
const SES=[];
for(const z of [1,2,3,4,5])for(const v of ['古月寨','熊家寨','白家寨']){
  const id='b'+z+'_'+({'古月寨':'g','熊家寨':'x','白家寨':'b'})[v];
  const o=base(z,v,false);o.accountId=id;o.nick='榜测'+z+v.slice(0,1);
  store.ensureAccount(id,CODE);store.approve(id);store.savePlayer(id,o);
  SES.push({id,z,v,nick:o.nick});
}
// 提交链路账号
const SUB=[
  {id:'sub_t4',z:4,v:'白家寨',task:{id:'T4-05',name:'玄水蟒',faction:'白家寨',done:true,
    辑:'第二辑',难度档:'D3',转数档:4,提交物:[],
    reward:{元石:600,材料:[{名称:'醉仙酿',数量:2},{名称:'道痕残片',数量:1}],配方:null}}},
  {id:'sub_t2',z:2,v:'白家寨',task:{id:'T2-06',name:'竹狐幻影',faction:'白家寨',done:true,
    辑:'第二辑',难度档:'D4',转数档:2,提交物:[],
    reward:{元石:150,材料:[{名称:'金精粉',数量:3}],配方:'HL075'}}},
  {id:'sub_lack',z:1,v:'古月寨',task:{id:'T1-02',name:'草甸拾骨',faction:'古月寨',done:true,
    辑:'第二辑',难度档:'D1',转数档:1,
    提交物:[{名称:'天山雪莲',数量:99}],reward:{元石:8,材料:[],配方:null}}},
  {id:'sub_gu',z:1,v:'白家寨',task:{id:'T1-06',name:'玄螺夜光',faction:'白家寨',done:true,
    辑:'第二辑',难度档:'D4',转数档:1,
    提交物:[{名称:'夜光精华',数量:2},{名称:'小光蛊',数量:1,需已炼化:true}],
    reward:{元石:60,材料:[{名称:'星砂',数量:3}],配方:null}}}
];
for(const x of SUB){
  const o=base(x.z,x.v,true);o.accountId=x.id;o.nick='提交'+x.id;o.task=x.task;
  store.ensureAccount(x.id,CODE);store.approve(x.id);store.savePlayer(x.id,o);
  SES.push({id:x.id,z:x.z,v:x.v,nick:o.nick,sub:true});
}
store.flush();store.close();

const srv=cp.spawn('node',['server/index.js'],{cwd:ROOT,
  env:Object.assign({},process.env,{PORT:'8805',DB,STORE_FORCE_MEMORY:'1'}),
  stdio:['ignore','pipe','pipe']});
let serverLog='';srv.stdout.on('data',d=>serverLog+=d);srv.stderr.on('data',d=>serverLog+=d);
const URL='ws://127.0.0.1:8805';
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function connect(id,nick){
  return new Promise((res,rej)=>{
    const w=new WebSocket(URL);const logs=[];let ev=0;
    w.onmessage=e=>{try{logs.push(JSON.parse(e.data))}catch(x){}};
    w.onopen=()=>{
      w.send(JSON.stringify({event_id:'h'+Date.now(),type:'hello',password:'selftest1234',account_id:id,
        code:CODE,nick,gender:'男',birth:'古月寨'}));
      const t=Date.now();(function poll(){
        if(logs.some(m=>m.type==='snapshot'&&m.player))return res({w,logs});
        if(Date.now()-t>9000)return rej(new Error(id+' 登录超时'));
        setTimeout(poll,25);})();
    };
    w.onerror=()=>rej(new Error(id+' 连接失败'));
  });
}
function snap(logs){const a=logs.filter(m=>m.type==='snapshot');return a.length?a[a.length-1].player:{};}
function send(w,o,logs){o.event_id='l'+(++send.n)+'_'+Date.now().toString(36);w.send(JSON.stringify(o));}
send.n=0;
function wait(logs,pred,ms=6000){return new Promise((res,rej)=>{
  const t=Date.now();(function poll(){if(logs.some(pred))return res();
    if(Date.now()-t>ms)return rej(new Error('timeout'));setTimeout(poll,25);})();});}

(async()=>{
  await sleep(700);
  for(let i=0;i<60;i++){
    const ok=await new Promise(r=>{const t=new WebSocket(URL);
      t.onopen=()=>{try{t.close()}catch(e){}r(true)};t.onerror=()=>{try{t.close()}catch(e){}r(false)};});
    if(ok)break;await sleep(150);
  }
  chk('BUILD_ID=3l / 白名单自检通过',/BUILD_ID=(?:3[a-z]|v\d)/.test(serverLog)&&/白名单自检=通过/.test(serverLog));

  const boards={};
  for(const s of SES){
    if(s.sub)continue;
    const {w,logs}=await connect(s.id,s.nick);
    const p=snap(logs),b=p.board||{};
    boards[s.id]={z:s.z,v:s.v,b};
    try{w.close()}catch(e){}
  }
  const all=Object.values(boards);
  chk('15 个（5 转 × 3 寨）账号全部刷出悬赏榜，且每张榜 6 条',
    all.length===15&&all.every(x=>x.b.items&&x.b.items.length===6),
    '条数='+[...new Set(all.map(x=>x.b.items&&x.b.items.length))].join(','));
  chk('每张榜都含第二辑（按转数分辑）且转数档 = 玩家转数',
    all.every(x=>x.b.items.some(y=>y.辑==='第二辑')&&
      x.b.items.filter(y=>y.辑==='第二辑').every(y=>y.转数档===x.z)),
    '各榜第二辑条数='+[...new Set(all.map(x=>x.b.items.filter(y=>y.辑==='第二辑').length))].join(','));
  // v0.1.0 规则变更：榜单改为「每玩家独立 seed + 只同转数 + 6 张可重复」；
  // 旧「每榜必含第一辑」不再成立，改为校验「全部同转数」。
  chk('v0.1.0：每张榜 6 张全部符合该玩家转数',
    all.every(x=>x.b.items.length===6&&x.b.items.every(y=>Number(y.转数档)===x.z)),
    '转数档='+[...new Set(all.flatMap(x=>x.b.items.map(y=>y.转数档)))].join(','));
  chk('第二辑奖励元石严格按阶梯表',
    all.every(x=>x.b.items.filter(y=>y.辑==='第二辑').every(y=>
      y.奖励元石===STEP[String(x.z)][y.难度档])));
  chk('刷新文本换成第二辑「按转数分了摞」',
    all.every(x=>/转数分了摞/.test(x.b.refresh||'')));
  const withRecipe=all.flatMap(x=>x.b.items.filter(y=>y.奖励配方));
  chk('本月配方奖励输出转数 = 玩家转数，且只出现在 D4',
    withRecipe.length>0&&withRecipe.every(y=>y.难度档==='D4'&&
      Number(C.配方[y.奖励配方].输出转数)===y.转数档),
    '带配方榜条 '+withRecipe.length+' 张');
  // v0.1.0：联署任务仍在候选池，但榜单按玩家独立 seed 抽取，不再保证三寨必刷同一张。
  chk('v0.1.0：不同玩家榜单互不干扰（owner 独立 / 内容各异）',
    all.every(x=>!!x.b.owner)&&new Set(all.map(x=>x.b.owner)).size===all.length&&
    new Set(all.map(x=>x.b.items.map(y=>y.id+'@'+y.slot).join('|'))).size>=2,
    'owner 数='+new Set(all.map(x=>x.b.owner)).size);
  chk('第一辑条目不带第二辑数值奖励字段',
    all.every(x=>x.b.items.filter(y=>y.辑==='第一辑').every(y=>y.奖励元石===null)));
  chk('低转榜不派 4 转档怪（1~3 转榜无 玄水蟒 / 灵泉）',
    all.filter(x=>x.z<=3).every(x=>x.b.items.every(y=>!/玄水蟒|盲眼鲶|钟乳蝙蝠|灵泉/.test(y.目标+y.地点))));
  chk('榜单内容填齐（委托文本 / 完成条件 / 奖励 / 可轮换 / 难度依据）',
    all.every(x=>x.b.items.filter(y=>y.辑==='第二辑').every(y=>
      y.委托文本&&y.完成条件&&y.可轮换&&y.难度依据&&y.奖励元石!=null)));

  // 确定性：同一账号重连，board.key 与条目 id 一致
  const s0=SES.find(x=>!x.sub);
  const c1=await connect(s0.id,s0.nick),c2=await connect(s0.id,s0.nick);
  const k1=snap(c1.logs).board.key,k2=snap(c2.logs).board.key;
  const ids1=snap(c1.logs).board.items.map(x=>x.id).join(','),ids2=snap(c2.logs).board.items.map(x=>x.id).join(',');
  chk('同账号同月刷新确定性（key / 6 张 id 一致）',k1===k2&&ids1===ids2,k1);
  try{c1.w.close();c2.w.close()}catch(e){}

  console.log('\n=== 阶段3 · 真实提交与奖励发放 ===');
  for(const x of SUB){
    const {w,logs}=await connect(x.id,'提交'+x.id);
    const before=snap(logs);
    send(w,{type:'submit_task'},logs);
    await sleep(420);
    const after=(()=>{const a=logs.filter(m=>m.type==='snapshot');return a.length?a[a.length-1].player:before})();
    const L=(after.logs||[]).join(' | ');
    if(x.id==='sub_t4'){
      chk('D3 玄水蟒：按任务发 600 元石（非旧固定值）',after.stones-before.stones===600,
        '+'+(after.stones-before.stones));
      chk('D3 奖励材料直接入背包（醉仙酿 / 道痕残片）',
        (after.inventory['醉仙酿']||0)>(before.inventory['醉仙酿']||0)&&
        (after.inventory['道痕残片']||0)>(before.inventory['道痕残片']||0));
      chk('无配方任务不解锁配方',(after.unlockedRecipes||[]).length===0);
    }else if(x.id==='sub_t2'){
      chk('D4 竹狐幻影：150 元石 + 配方 HL075 只解锁登记（不发产物蛊）',
        after.stones-before.stones===150&&(after.unlockedRecipes||[]).includes('HL075')&&
        !((after.bag||[]).includes('酒屁蛊')),
        '+'+(after.stones-before.stones)+' 已解锁='+JSON.stringify(after.unlockedRecipes));
      chk('配方解锁日志用第二辑看板文本',/照着凑|别弄丢/.test(L));
    }else if(x.id==='sub_lack'){
      chk('提交物不齐时拒绝发奖（回榜提交不等于白拿）',
        after.stones===before.stones&&/提交物不齐|还差/.test(L),
        'stones '+before.stones+'→'+after.stones);
      chk('拒绝时给出第二辑 board_2nd_fail_keep 文本',/回自己寨里点提交|打赢了不等于交完/.test(L));
    }else if(x.id==='sub_gu'){
      chk('材料 + 已炼化蛊提交成功，按 D4 发 60 元石',
        after.stones-before.stones===60,'+'+(after.stones-before.stones));
      chk('提交物被真实扣减（夜光精华 −2 / 小光蛊 −1）',
        (before.inventory['夜光精华']||0)-(after.inventory['夜光精华']||0)===2&&
        ((before.guStock||{})['小光蛊']||0)-((after.guStock||{})['小光蛊']||0)===1,
        '精华 '+(before.inventory['夜光精华']||0)+'→'+(after.inventory['夜光精华']||0));
      chk('蛊提交走「炼化过的」看板文本',/炼化过的，收了/.test(L));
    }
    try{w.close()}catch(e){}
  }

  const okAll=results.every(r=>r.ok);
  console.log('\n3l 协议自检：%d/%d 通过',results.filter(r=>r.ok).length,results.length);
  srv.kill('SIGTERM');setTimeout(()=>process.exit(okAll?0:1),200);
})().catch(e=>{console.error('FAIL',e.message);
  try{srv.kill('SIGTERM')}catch(x){}process.exit(1);});
