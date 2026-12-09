# -*- coding: utf-8 -*-
"""
地块方格层 · 正式追加块（第 6 轮，用户拍板）
================================================================================
用户原话：「图格就定64*64大小，合适，不满一格的地方依旧显示图格，
          不显示完整的图格就行」

落地口径：
  · 图格固定 **64×64 CSS px**（主视口），aspect-ratio 1/1
  · **13×13 = 169 格一个都不隐藏**（与上一轮 J/K「砍掉前后 3 行凑满铺」相反）
  · 网格整体比容器高（13×64=832 > 519），align-content:center + overflow:hidden
    → 上下边缘自然裁出**半格 / 不完整格子**，被裁的格子照常带贴图和格名
  · 玩家所在第 7 行仍在容器中心
  · 横向 13 列各 64px、gap:0，格与格**紧贴无缝**；整块居中在容器里
    （第 7 轮修正：上一版用 1fr 铺满 944px，每列 72.7px 而格固定 64px 居中，
      相邻格之间就漏出约 8.7px 缝 —— 用户指出「应该贴在一起」，已改回）
  · **第 8 轮**：紧贴后两侧各留约 56px 深色底。用户要求「边缘留白的地方，
    将不完整的图格也显示出来，而不是空白」→ 在 #mapGrid 内追加左右各 13 个
    装饰性半格（clone 对应行首尾真实格），绝对定位、不占网格流、pointer-events:none，
    被 overflow:clip 裁掉约 8px → 露出约 56px 的不完整图格，与中间真实格无缝衔接。
    靠 MutationObserver 跟随 drawMap 重绘重建，setInterval 校正坐标与贴图。
  · 小屏 800×360：默认按 32×32（64 的一半）等比，否则只能露 4 行；
    另给「小屏也强制 64」的对照，由用户定
  · 贴图沿用 S1（background-size:100% auto 居中 + 底色兜底），元素不变形；
    另给 S1b「按高度铺满、左右裁掉」的对照
  · 可一键回退：window.QM_SQUARE.off() → 恢复原始长方形格

零冲突保障：
  · 仍为追加块，剥离 6 块后逐字节 == baseline 66d700e3…
  · 用 html[data-qm-square] 提高特异性，压过基线 6 处 aspect-ratio !important
  · 不改 drawMap() / 不新增文件 / 不碰服务端 / 不改 snapshot 字段
"""
import os

SQ_CSS_BEGIN = '/* ===== QM_SQUARE_CSS_BEGIN ===== */'
SQ_CSS_END = '/* ===== QM_SQUARE_CSS_END ===== */'
SQ_JS_BEGIN = '// ===== QM_SQUARE_JS_BEGIN ====='
SQ_JS_END = '// ===== QM_SQUARE_JS_END ====='

# 主视口 64px；小屏默认 32px（--qm-sq-size 变量，方便一行改口径）
SQ_TILES_CSS = """/* 地块方格层 qm-square/1.1：64×64 固定，13×13 全保留，
   格与格紧贴（gap:0 + 列宽=格宽），边缘裁半格。
   基线里 aspect-ratio 被 6 处 !important 覆盖（1.35→1.42→1.9→2.3→auto），
   故用 html[data-qm-square] 提升特异性并放在所有艺术层之后。 */
html[data-qm-square] #mapGrid{
  --qm-sq-size:64px;
  /* 边缘装饰半格用绝对定位，containing block 必须落在 #mapGrid 自己身上 */
  position:relative !important;
  /* clip 而非 hidden：hidden 的容器仍可被 JS 设置 scrollTop 滚走，
     一旦游戏里有「滚到玩家」逻辑，半格裁切就会被破坏。clip 完全不可滚。 */
  overflow:hidden !important;
  overflow:clip !important;
  /* 关键：列宽必须等于格宽。用 1fr 铺满 944px 时每列 72.7px，
     而格固定 64px 居中 → 相邻格之间漏出 8.7px 缝。 */
  grid-template-columns:repeat(13,var(--qm-sq-size)) !important;
  grid-template-rows:repeat(13,var(--qm-sq-size)) !important;
  grid-auto-rows:var(--qm-sq-size) !important;
  align-content:center !important;
  justify-content:center !important;
  gap:0 !important;
  padding:0 !important;
}
html[data-qm-square] #mapGrid .tile{
  width:var(--qm-sq-size) !important;
  max-width:var(--qm-sq-size) !important;
  height:var(--qm-sq-size) !important;
  min-height:0 !important;
  aspect-ratio:1/1 !important;
  justify-self:stretch !important;
  align-self:stretch !important;
  font-size:9px !important;
  padding:1px !important;
  line-height:1.2 !important;
  overflow:hidden !important;
  /* 圆角会在紧贴的格子之间挖出小三角缝，贴在一起时归零 */
  border-radius:0 !important;
}
/* ---- 第 8 轮：左右边缘的「不完整图格」 ----
   装饰节点带 .tile 类（自动继承全部地形贴图/边框/文字样式），
   但 position:absolute 不参与 grid 自动放置，因此 169 个真实格的
   行列映射与紧贴关系一点不变。pointer-events:none 保证点击穿透。 */
html[data-qm-square] #mapGrid .tile[data-qm-sq-deco]{
  position:absolute !important;
  width:var(--qm-sq-size) !important;
  max-width:none !important;
  height:var(--qm-sq-size) !important;
  min-height:0 !important;
  aspect-ratio:1/1 !important;
  justify-self:auto !important;
  align-self:auto !important;
  grid-column:auto !important;
  grid-row:auto !important;
  pointer-events:none !important;
  border-radius:0 !important;
  z-index:1 !important;
}
/* 前后对照开关：off 时回到第 7 轮的「两侧纯留白」 */
html[data-qm-square][data-qm-sq-edges="off"] #mapGrid .tile[data-qm-sq-deco]{
  display:none !important;
}

/* 贴图 2:1 → 方格：保持元素比例，上下由底色兜底（S1） */
html[data-qm-square] #mapGrid .tile[data-qm-tile]{
  background-size:100% auto !important;
  background-position:center !important;
  background-repeat:no-repeat !important;
}
/* S1b 对照开关：按高度铺满、左右裁掉（贴图不完整但格填满） */
html[data-qm-square][data-qm-sq-fit="cover"] #mapGrid .tile[data-qm-tile]{
  background-size:auto 100% !important;
}

/* 小屏：等比一半，保住约 8 行视野；强制 64 版由 data-qm-sq-small="64" 切换 */
@media (max-width:900px){
  html[data-qm-square] #mapGrid{--qm-sq-size:32px}
  html[data-qm-square] #mapGrid .tile{font-size:7px !important;padding:0 !important}
}
html[data-qm-square][data-qm-sq-small="64"] #mapGrid{--qm-sq-size:64px !important}
html[data-qm-square][data-qm-sq-small="64"] #mapGrid .tile{font-size:9px !important}
"""

SQ_RUNTIME_JS = """(function(){
  'use strict';
  var R=document.documentElement;
  /* 本副本默认开启方格；off() 即回到原始长方形，便于逐像素回归 */
  R.setAttribute('data-qm-square','1');

  var g=null, mo=null, timer=null, decos=[], busy=false;
  var COLS=13, ROWS=13;

  function realTiles(){
    return g ? g.querySelectorAll('.tile:not([data-qm-sq-deco])') : [];
  }
  function myDecos(){
    return g ? g.querySelectorAll('.tile[data-qm-sq-deco]') : [];
  }
  function ensure(){
    if(!g)return;
    var need=ROWS*2, cur=myDecos();
    /* drawMap 整块替换 innerHTML 后装饰节点会被清掉，这里补齐 */
    for(var i=cur.length;i<need;i++){
      var d=document.createElement('div');
      d.className='tile qm-sq-edge';
      d.setAttribute('data-qm-sq-deco','1');
      d.setAttribute('aria-hidden','true');
      g.appendChild(d);
    }
    decos=[].slice.call(myDecos());
  }
  function sync(){
    if(!g||busy)return;
    busy=true;
    try{
      ensure();
      var tiles=realTiles();
      if(tiles.length<COLS*ROWS||decos.length<ROWS*2){return;}
      var gr=g.getBoundingClientRect(), cs=getComputedStyle(g);
      var bl=parseFloat(cs.borderLeftWidth)||0, bt=parseFloat(cs.borderTopWidth)||0;
      var size=parseFloat(cs.getPropertyValue('--qm-sq-size'))||64;
      var t0=tiles[0].getBoundingClientRect();
      var left0=t0.left-gr.left-bl;      /* 第 1 列相对 padding box 的左边缘 */
      var top0=t0.top-gr.top-bt;         /* 第 1 行相对 padding box 的上边缘（可为负，被裁） */
      var lx=left0-size, rx=left0+COLS*size;
      for(var i=0;i<ROWS;i++){
        var pair=[{src:tiles[i*COLS],d:decos[i],x:lx},
                  {src:tiles[i*COLS+COLS-1],d:decos[ROWS+i],x:rx}];
        for(var k=0;k<2;k++){
          var s=pair[k].src, d=pair[k].d;
          if(!s||!d)continue;
          /* 拷地形外观；去掉 me 避免复制出第二个玩家标记 */
          var cls=s.className.replace(/\\b(me|sel|active|cur)\\b/g,'').replace(/\\s+/g,' ').trim();
          if(d.className!==cls+' qm-sq-edge')d.className=cls+' qm-sq-edge';
          d.setAttribute('data-qm-sq-deco','1');
          d.setAttribute('title',s.getAttribute('title')||'');
          ['data-qm-tile','data-qm-grass','data-qm-var'].forEach(function(a){
            var v=s.getAttribute(a);
            if(v!==null)d.setAttribute(a,v); else d.removeAttribute(a);
          });
          if(d.textContent!==s.textContent)d.textContent=s.textContent;
          d.style.left=pair[k].x+'px';
          d.style.top=(top0+i*size)+'px';
        }
      }
    } finally { busy=false; }
  }
  function start(){
    if(!g)return;
    ensure(); sync();
    if(!mo){
      mo=new MutationObserver(function(){
        /* drawMap 每次整块重绘都会清掉装饰节点；回调内先断开，避免自触发递归 */
        mo.disconnect();
        try{ ensure(); sync(); } finally { mo.observe(g,{childList:true}); }
      });
    }
    mo.disconnect(); mo.observe(g,{childList:true});
    if(!timer)timer=setInterval(sync,900);   /* 校正 resize / 小屏切换 / 属性漂移 */
    window.addEventListener('resize',sync);
  }

  window.QM_SQUARE={
    VERSION:'qm-square/1.2',
    SIZE:64,
    on:function(){R.setAttribute('data-qm-square','1');return true;},
    off:function(){R.removeAttribute('data-qm-square');return true;},
    isOn:function(){return R.hasAttribute('data-qm-square');},
    setFit:function(m){
      if(m==='cover')R.setAttribute('data-qm-sq-fit','cover');
      else R.removeAttribute('data-qm-sq-fit');
      return true;
    },
    /* 左右边缘不完整图格：true(默认) / false(纯留白，做前后对照) */
    setEdges:function(on){
      if(on===false)R.setAttribute('data-qm-sq-edges','off');
      else R.removeAttribute('data-qm-sq-edges');
      return true;
    },
    /* 'half'(默认,32px) / '64'(小屏也强制 64) */
    setSmall:function(m){
      if(m==='64')R.setAttribute('data-qm-sq-small','64');
      else R.removeAttribute('data-qm-sq-small');
      sync();
      return true;
    },
    audit:function(){
      var g=document.getElementById('mapGrid');
      if(!g)return{gridFound:false};
      var gr=g.getBoundingClientRect(),a=g.querySelectorAll('.tile:not([data-qm-sq-deco])');
      var decos=g.querySelectorAll('.tile[data-qm-sq-deco]');
      var decoVisible=0,decoW=[],decoArt=0;
      for(var j=0;j<decos.length;j++){
        var db=decos[j].getBoundingClientRect(),dc=getComputedStyle(decos[j]);
        if(dc.display==='none'||dc.visibility==='hidden')continue;
        var vw=Math.min(db.right,gr.right)-Math.max(db.left,gr.left);
        if(vw>1){decoVisible++;decoW.push(+vw.toFixed(1));
          if(decos[j].hasAttribute('data-qm-tile'))decoArt++;}
      }
      var full=0,partial=0,hidden=0;
      for(var i=0;i<a.length;i++){
        var b=a[i].getBoundingClientRect(),cs=getComputedStyle(a[i]);
        if(cs.display==='none'){hidden++;continue;}
        var visH=Math.min(b.bottom,gr.bottom)-Math.max(b.top,gr.top);
        if(visH<=0)continue;
        if(visH<b.height-1)partial++;else full++;
      }
      var t=g.querySelector('.tile');
      var tr=t?t.getBoundingClientRect():null;
      /* 同一行相邻两格的水平空隙：0 = 紧贴 */
      var gapX=null,gapY=null;
      if(a.length>1){
        var b0=a[0].getBoundingClientRect(),b1=a[1].getBoundingClientRect();
        gapX=+(b1.left-(b0.left+b0.width)).toFixed(2);
        var b13=a[13]?a[13].getBoundingClientRect():null;
        if(b13)gapY=+(b13.top-(b0.top+b0.height)).toFixed(2);
      }
      return {gridFound:true,tiles:a.length,decos:decos.length,
        decoVisible:decoVisible,decoArt:decoArt,
        decoWidthMin:decoW.length?Math.min.apply(null,decoW):null,
        decoWidthMax:decoW.length?Math.max.apply(null,decoW):null,
        full:full,partial:partial,hidden:hidden,
        tileW:tr?+tr.width.toFixed(1):null,tileH:tr?+tr.height.toFixed(1):null,
        gapX:gapX,gapY:gapY,
        gridH:+gr.height.toFixed(1),scrollTop:g.scrollTop,
        needScroll:+(g.scrollHeight-g.clientHeight).toFixed(1)};
    }
  };

  /* 地图节点可能晚于本脚本出现，轮询等到 #mapGrid 有 169 个真实格再启动 */
  function boot(){
    g=document.getElementById('mapGrid');
    if(!g||g.querySelectorAll('.tile').length<COLS*ROWS){
      setTimeout(boot,120);return;
    }
    start();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot);
  else boot();
})();"""
