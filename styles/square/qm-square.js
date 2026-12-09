(function(){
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
          var cls=s.className.replace(/\b(me|sel|active|cur)\b/g,'').replace(/\s+/g,' ').trim();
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
})();