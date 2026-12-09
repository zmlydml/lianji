/* 预览预置：干净 DB + 已审核 4 转玩家 + 共享蛊的两条杀招 + 圆内 3 蛊 */
'use strict';
const path = require('node:path'), fs = require('node:fs');
const SRV = '/data/workspace/repo/青茅山/server';
const ROOT = path.resolve(SRV, '..');
const E = require(path.join(ROOT, 'engine.js'));
const DB = process.env.DB || path.join(SRV, 'data', 'preview.db');
for (const f of [DB, DB + '-wal', DB + '-shm', DB + '.snapshot.json']) {
  try { fs.unlinkSync(f); } catch (e) {}
}
process.env.STORE_FORCE_MEMORY = '1';
const store = require(path.join(SRV, 'store.js')).open(DB);
store.ensureAccount('preview', 'QINGMAO-2026');
store.approve('preview');

/* 与服务端 3i 同源的杀招数值口径（预览预置用） */
function gv(n){
  const s=E.GU_SKILLS[n],rank=E.guRankOf(n)||(s&&s.转数)||1;
  let d=0;
  if(s){d=Number(s.伤害)||0;if(!d)(s.effects||[]).forEach(q=>{
    if(['damage','shield','heal','heal_pct'].includes(q.type))d+=(Number(q.value)||0)*(Number(q.count)||1);});}
  if(!d)d=50*Math.max(1,rank);
  const traits=(s&&s.词条||[]).slice(),moon=!!(s&&s.带月相词条);
  if(moon&&!traits.includes('月相'))traits.push('月相');
  return {d,zy:s?Number(s.真元)||0:50*Math.max(1,rank),
    cd:s?Number(s.冷却)||0:1,traits,moon,rank};
}
function stats(slots){
  const all=slots.filter(Boolean),aux=slots.slice(1).filter(Boolean);
  const value=Math.ceil((slots[0]?gv(slots[0]).d*1.4:0)+aux.reduce((a,n)=>a+gv(n).d*1.2,0));
  const zy=Math.ceil(all.reduce((a,n)=>a+gv(n).zy,0)*0.8);
  const cd=Math.max(1,Math.ceil(all.reduce((a,n)=>a+gv(n).cd,0)/Math.max(1,all.length)));
  const cnt={},traits=[];all.forEach(n=>gv(n).traits.forEach(t=>{
    cnt[t]=(cnt[t]||0)+1;if(!traits.includes(t))traits.push(t);}));
  const moon=all.some(n=>gv(n).moon),statusLayers=[];
  ['灼烧','中毒','冻伤','潮湿','禁疗'].forEach(t=>{if(cnt[t])statusLayers.push({name:t,layers:Math.max(2,cnt[t])});});
  return {value,zy,cd,traits,moon,statusLayers,effects:[],gu:all,
    rank:Math.max(1,...all.map(n=>gv(n).rank)),zhuan:4,xiao:0};
}
const S1=['月光蛊','蛮力蛊','铜皮蛊',null,null,null,null,null,null,null];
const S2=['月光蛊','铜皮蛊','蛮力蛊',null,null,null,null,null,null,null];
const KM1=Object.assign({id:'KPRE1',name:'月影三叠',slots:S1,createdDays:0},stats(S1));
const KM2=Object.assign({id:'KPRE2',name:'月牙',slots:S2,createdDays:0},stats(S2));

const room = E.guRoomOf('古月寨');
store.savePlayer('preview', {
  accountId: 'preview', nick: '元宝测试', gender: '男', birth: '古月寨', village: '古月寨',
  phase: 'world', global: true, worldRev: '2m', aptitude: '丙等', seaRatio: .6, talentRate: .01,
  kai: { step: 50, round: 3, results: [], picked: 0, done: true, settled: true, holding: false },
  zhuan: 4, xiao: 0, exp: 84833, expNeed: 140013, hpMax: 9131, hp: 9131, qiaoCap: 10649,
  speed: 62, power: 482, zhenyuanMax: 5833, zhenyuan: 5833, stones: 19,
  merit: { 古月寨: 0, 白家寨: 0, 熊家寨: 0 },
  inventory: { '兽骨': 4, '兽肉': 2, '青竹酒': 1,
    '月兰花瓣': 12, '鲜血': 3, '焰心核': 6, '月华结晶': 2, '玉石': 2,
    '火炭石': 2, '火晶核': 2 },  /* 3j：187 种库内实物材料里有 6 维向量的样例 */
  bag: ['月光蛊', '蛮力蛊', '铜皮蛊', '单窍火炭蛊', '单窍火炭蛊'],
  equipped: ['月光蛊', '蛮力蛊', '铜皮蛊'], codexSeen: [],
  refinedGu: ['月光蛊', '蛮力蛊', '铜皮蛊', '单窍火炭蛊', '月光蛊·改'],
  /* 3i：圆内已装 3 蛊（核心+2辅助 → 可推演）；两条已有杀招共享月光蛊 */
  killmove: { core: '月光蛊', aux: ['蛮力蛊', '铜皮蛊', null, null, null, null, null, null, null] },
  killmoves: [KM1, KM2], killmovePending: null, killmoveDeduce: null,
  /* 3j：玉盘状态 + 一只自创蛊（可在「我的蛊虫」里再次回炉） */
  craftJobs: [], lastCraftResult: null,
  customGu: { '月光蛊·改': { 名称:'月光蛊·改', T:1, 来源:'自创', 原型:'月光蛊',
    变体:'generic', 数值:{伤害:61,消耗:48,冷却:0}, 消耗:48, 冷却:0,
    词条:'月相', E:{'月':5}, F:5, M:3, R:1, S:0, 主元素:'月',
    沿用库内:false, __kind:'蛊', 可作材料:true } },
  benming: '月光蛊', guRefine: null, guStock: {}, refining: [],
  refineJobs: [], damagedGu: {}, guEggs: [], burnedDays: 15 * 365, dead: false, task: null,
  expBuffDays: 0, wineUntilDays: 0, mapR: room.r, mapC: room.c, moving: false, pathQueue: [],
  boarCd: 99, boarMiss: 0, koUntilDays: null, koPending: false, clanKey: '', fight: null,
  waitingAction: false, cooldowns: {}, buffs: {}, wet: 0, hots: {}, lastAct: Date.now(),
  idle: false, logs: [], marks: [], friends: ['lin'], friendRequests: [], chatInbox: [],
  explored: new Array(3750).fill(-1),
  lifeBonusDays: 0, party: [], stall: [], nickAudit: '已审核', permits: [], gatePass: {},
  gateRules: [], wanted: false, vassalOf: '', dao: '正道', aptitudeTag: '', invited: false
});
store.worldSet('stalls', [
  { id: 'S1', seller: 'other1', sellerNick: '路人甲', name: '兽骨', qty: 3, price: 8, kind: '物品', 元石: false },
  { id: 'S2', seller: 'other2', sellerNick: '路人乙', name: '月光蛊', qty: 1, price: 120, kind: '蛊虫', 元石: false }
]);
store.flush(); store.close();
console.log('[preset] OK', DB);
