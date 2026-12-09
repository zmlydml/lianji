// ===== QM_TILE_ART_JS_BEGIN =====
(function(){
  'use strict';
  var ON_KEY='qm_tile_art_on', GRASS_KEY='qm_tile_grass';
  var ROOT=document.documentElement, gridEl=null, obs=null, on=false, grass='mix';
  var VAR_N={'草地':3,'竹林':3,'竹林深处':3,'寨墙':3};
  var CATS = {"城池": 4, "大寨": 24, "小寨": 20, "山": 63, "水": 21, "平原": 12, "树林": 10};

  function get(k){ try{return localStorage.getItem(k);}catch(e){return null;} }
  function set(k,v){ try{localStorage.setItem(k,v);}catch(e){} }
  function parse(el){
    var t=el.getAttribute('title')||'';
    var m=t.match(/^r(\d+)c(\d+)\s+(.+?)(?:\s*｜.*)?$/);
    return m?{r:+m[1],c:+m[2],name:m[3]}:null;
  }
  function grassMode(p){
    if(grass!=='mix') return grass;
    var h=(p.r*7+p.c*13)%10;
    return h<3?'light':(h<7?'normal':'dark');
  }
  function variantOf(name,p){
    var n=VAR_N[name]||0; if(!n) return null;
    return (p.r*31+p.c*17+name.length*11)%n;
  }
  function decorate(el){
    if(!on) return;
    if(!el||el.nodeType!==1||!el.classList||!el.classList.contains('tile')) return;
    var p=parse(el); if(!p) return;
    if(el.dataset.qmTile!==p.name) el.dataset.qmTile=p.name;
    if(p.name==='草地'){
      var g=grassMode(p); if(el.dataset.qmGrass!==g) el.dataset.qmGrass=g;
    }else if(el.dataset.qmGrass){ delete el.dataset.qmGrass; }
    var v=variantOf(p.name,p);
    if(v===null){ if(el.dataset.qmVar) delete el.dataset.qmVar; }
    else if(String(v)!==el.dataset.qmVar) el.dataset.qmVar=String(v);
  }
  function sweep(){
    if(!gridEl) gridEl=document.getElementById('mapGrid');
    if(!gridEl) return 0;
    var a=gridEl.querySelectorAll('.tile'), n=0;
    for(var i=0;i<a.length;i++){decorate(a[i]);n++;}
    return n;
  }
  function start(){
    if(obs) return true;
    gridEl=document.getElementById('mapGrid'); if(!gridEl) return false;
    obs=new MutationObserver(function(recs){
      for(var i=0;i<recs.length;i++){
        var ns=recs[i].addedNodes;
        for(var j=0;j<ns.length;j++) decorate(ns[j]);
      }
    });
    obs.observe(gridEl,{childList:true}); sweep(); return true;
  }
  var API={
    VERSION:'qm-tile-art/0.5',
    STYLE:'dark-pixel',
    categories:CATS,
    variants:VAR_N,
    on:function(){
      on=true; ROOT.setAttribute('data-qm-tile-art','1'); set(ON_KEY,'1');
      if(!start()){
        var tries=0,tm=setInterval(function(){
          tries++; if(start()||tries>200) clearInterval(tm);
        },100);
      }
      sweep(); return true;
    },
    off:function(){
      on=false; ROOT.removeAttribute('data-qm-tile-art'); set(ON_KEY,'0');
      if(gridEl){
        var a=gridEl.querySelectorAll('.tile[data-qm-tile]');
        for(var i=0;i<a.length;i++){
          delete a[i].dataset.qmTile; delete a[i].dataset.qmGrass; delete a[i].dataset.qmVar;
        }
      }
      return true;
    },
    isOn:function(){return on;},
    setGrass:function(m){
      if(['light','normal','dark','mix'].indexOf(m)<0) return false;
      grass=m; set(GRASS_KEY,m); sweep(); return true;
    },
    getGrass:function(){return grass;},
    sweep:sweep,
    variantOf:function(name,r,c){return variantOf(name,{r:r,c:c});},
    audit:function(){
      if(!gridEl) gridEl=document.getElementById('mapGrid');
      var out={on:on,grass:grass,gridFound:!!gridEl,decorated:0,names:{},variants:{}};
      if(!gridEl) return out;
      var a=gridEl.querySelectorAll('.tile');
      for(var i=0;i<a.length;i++){
        var n=a[i].dataset.qmTile;
        if(n){
          out.decorated++; out.names[n]=(out.names[n]||0)+1;
          var k=n+'#'+(a[i].dataset.qmGrass||'-')+'/'+a[i].dataset.qmVar;
          out.variants[k]=(out.variants[k]||0)+1;
        }
      }
      return out;
    }
  };
  window.QM_TILE_ART=API;
  var g0=get(GRASS_KEY);
  if(['light','normal','dark','mix'].indexOf(g0)>=0) grass=g0;
  if(get(ON_KEY)==='1') API.on();
})();
// ===== QM_TILE_ART_JS_END =====