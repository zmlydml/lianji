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
