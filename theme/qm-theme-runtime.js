// ===== QM_THEME_RUNTIME_BEGIN =====
(function(){
  'use strict';
  var KEY='qm_theme_current', DEFAULT='qingmao', STYLE_ID='qmThemeActive';
  var ROOT=document.documentElement, VER='qm-themes/1.0';
  var THEMES = [
  {
    "id": "qingmao",
    "name": "青茅 · 默认",
    "desc": "基线原色，不注入任何覆盖",
    "builtin": true,
    "tokens": {},
    "css": ""
  },
  {
    "id": "zhujian",
    "name": "竹简 · 日读",
    "desc": "浅色纸底 / 墨字 / 赭金强调，演示全量令牌覆盖",
    "builtin": true,
    "tokens": {
      "--qm-surface-0": "#e9e1cb",
      "--qm-surface-1": "#f5eed9",
      "--qm-surface-2": "#e3d8bb",
      "--qm-surface-3": "#fbf6e7",
      "--qm-ink": "#2b2820",
      "--qm-ink-dim": "#6c6450",
      "--qm-ink-faint": "#9a907a",
      "--qm-line": "#b7a983",
      "--qm-line-soft": "#d4c8a7",
      "--qm-accent": "#8a652c",
      "--qm-accent-hi": "#b08a3c",
      "--qm-accent-lo": "#6a4d22",
      "--qm-danger": "#9c4636",
      "--qm-success": "#4c7450",
      "--qm-info": "#4a6683",
      "--qm-radius": "4px",
      "--qm-shadow": "0 2px 10px rgba(60,48,24,.18)",
      "--qm-tile-base-bg": "#e3d8bb",
      "--qm-tile-base-line": "#c2b287",
      "--qm-tile-base-ink": "#6c6450",
      "--qm-tile-blank-bg": "#ded2b0",
      "--qm-tile-blank-line": "#d4c8a7",
      "--qm-tile-blank-ink": "#9a907a",
      "--qm-tile-road-bg": "#d6c9a4",
      "--qm-tile-road-line": "#b7a983",
      "--qm-tile-road-ink": "#4a4334",
      "--qm-tile-func-bg": "#e8dcb6",
      "--qm-tile-func-line": "#8a652c",
      "--qm-tile-func-ink": "#6a4d22",
      "--qm-tile-danger-bg": "#e8c3b6",
      "--qm-tile-danger-line": "#b4695a",
      "--qm-tile-danger-ink": "#8a3527",
      "--qm-tile-deep-bg": "#dbaaa6",
      "--qm-tile-deep-line": "#a9544c",
      "--qm-tile-deep-ink": "#7a2b25",
      "--qm-tile-place-bg": "#cfe0dc",
      "--qm-tile-place-line": "#5f8f8c",
      "--qm-tile-place-ink": "#35605d",
      "--qm-tile-river-bg": "#c3dcea",
      "--qm-tile-river-line": "#4a82a8",
      "--qm-tile-river-ink": "#2d5c7a",
      "--qm-tile-bridge-bg": "#ecd9a6",
      "--qm-tile-bridge-line": "#a8802c",
      "--qm-tile-bridge-ink": "#6a4d22",
      "--qm-tile-wade-bg": "#c9dfe8",
      "--qm-tile-wade-line": "#5b93ad",
      "--qm-tile-wade-ink": "#33627d",
      "--qm-tile-wall-bg": "#cdc3a4",
      "--qm-tile-wall-line": "#a99b76",
      "--qm-tile-wall-ink": "#6c6450",
      "--qm-tile-grass-bg": "#d5dfc4",
      "--qm-tile-grass-line": "#8ba075",
      "--qm-tile-grass-ink": "#456038",
      "--qm-tile-rock-bg": "#d8d2bf",
      "--qm-tile-rock-line": "#a49c80",
      "--qm-tile-rock-ink": "#5a5342",
      "--qm-tile-me-bg": "#e8dcb0",
      "--qm-tile-me-line": "#8a652c",
      "--qm-tile-me-ink": "#4a3818",
      "--qm-tile-task-bg": "#efe0a8",
      "--qm-tile-task-line": "#8a652c",
      "--qm-tile-task-ink": "#6a4d22"
    },
    "css": "html[data-qm-theme='zhujian'] body{background:#e9e1cb;color:#2b2820}\nhtml[data-qm-theme='zhujian'] .card,html[data-qm-theme='zhujian'] .mbox{background:#f5eed9;border-color:#b7a983;color:#2b2820}\nhtml[data-qm-theme='zhujian'] #login,html[data-qm-theme='zhujian'] #mBody{background:#f5eed9;border-color:#b7a983;color:#2b2820}\nhtml[data-qm-theme='zhujian'] input,html[data-qm-theme='zhujian'] select{background:#fbf6e7;border-color:#b7a983;color:#2b2820}\nhtml[data-qm-theme='zhujian'] #mapGrid,html[data-qm-theme='zhujian'] .tile.blank{background:#e3d8bb}\nhtml[data-qm-theme='zhujian'] .bcard,html[data-qm-theme='zhujian'] .res,html[data-qm-theme='zhujian'] .tpanel{background:#f5eed9;border-color:#b7a983;color:#2b2820}\nhtml[data-qm-theme='zhujian'] #chatCard,html[data-qm-theme='zhujian'] #miniWrap{background:#f5eed9;border-color:#b7a983;color:#2b2820}\nhtml[data-qm-theme='zhujian'] .st-panel,html[data-qm-theme='zhujian'] .st-exchange,html[data-qm-theme='zhujian'] .st-modal{background:#f5eed9;border-color:#b7a983;color:#2b2820}\nhtml[data-qm-theme='zhujian'] #fightCard,html[data-qm-theme='zhujian'] #fightCard>h2{background:#f5eed9;border-color:#b7a983;color:#2b2820}"
  },
  {
    "id": "chixiao",
    "name": "赤霄 · 夜炼",
    "desc": "暖深底 / 赤金强调，演示只换令牌的轻量皮肤（不动容器规则）",
    "builtin": true,
    "tokens": {
      "--qm-surface-0": "#170f11",
      "--qm-surface-1": "#22171a",
      "--qm-surface-2": "#2c1e21",
      "--qm-surface-3": "#38262a",
      "--qm-ink": "#f1ddd2",
      "--qm-ink-dim": "#a98b80",
      "--qm-ink-faint": "#7a605a",
      "--qm-line": "#4b2c30",
      "--qm-line-soft": "#3a2226",
      "--qm-accent": "#d98b4a",
      "--qm-accent-hi": "#f0b273",
      "--qm-accent-lo": "#9c5f2e",
      "--qm-danger": "#cf5b50",
      "--qm-success": "#90ad72",
      "--qm-info": "#9c88b4",
      "--qm-radius": "10px",
      "--qm-shadow": "0 3px 16px rgba(0,0,0,.55)"
    },
    "css": ""
  }
];
  var BASE_TOKENS = {
  "--qm-surface-0": "#0e1114",
  "--qm-surface-1": "#181c1f",
  "--qm-surface-2": "#101316",
  "--qm-surface-3": "#14181b",
  "--qm-ink": "#d6d2c6",
  "--qm-ink-dim": "#86837c",
  "--qm-ink-faint": "#5b6673",
  "--qm-line": "#2a3034",
  "--qm-line-soft": "#23282c",
  "--qm-accent": "#b99a5b",
  "--qm-accent-hi": "#e8c56a",
  "--qm-accent-lo": "#8a6f3a",
  "--qm-danger": "#a85b4c",
  "--qm-success": "#7fa08c",
  "--qm-info": "#7f95b0",
  "--qm-radius": "6px",
  "--qm-shadow": "0 2px 12px rgba(0,0,0,.45)",
  "--qm-glow": "rgba(185,154,91,.35)",
  "--qm-tile-base-bg": "#161b1d",
  "--qm-tile-base-line": "#262d30",
  "--qm-tile-base-ink": "#86837c",
  "--qm-tile-blank-bg": "#101316",
  "--qm-tile-blank-line": "#181d20",
  "--qm-tile-blank-ink": "#1e2426",
  "--qm-tile-road-bg": "#22262a",
  "--qm-tile-road-line": "#3a4145",
  "--qm-tile-road-ink": "#b9c2c6",
  "--qm-tile-func-bg": "#242822",
  "--qm-tile-func-line": "#5a5136",
  "--qm-tile-func-ink": "#b99a5b",
  "--qm-tile-danger-bg": "#4a2320",
  "--qm-tile-danger-line": "#8a3f37",
  "--qm-tile-danger-ink": "#e4b3a8",
  "--qm-tile-deep-bg": "#2c1013",
  "--qm-tile-deep-line": "#6b2028",
  "--qm-tile-deep-ink": "#e0a0a8",
  "--qm-tile-place-bg": "#18282b",
  "--qm-tile-place-line": "#3a6b70",
  "--qm-tile-place-ink": "#a8d8dc",
  "--qm-tile-river-bg": "#102b3d",
  "--qm-tile-river-line": "#2b6a94",
  "--qm-tile-river-ink": "#8fc8ec",
  "--qm-tile-bridge-bg": "#4a3c1d",
  "--qm-tile-bridge-line": "#b58a2a",
  "--qm-tile-bridge-ink": "#ffd98a",
  "--qm-tile-wade-bg": "#173044",
  "--qm-tile-wade-line": "#4a8fb4",
  "--qm-tile-wade-ink": "#a8d8dc",
  "--qm-tile-wall-bg": "#1b1d1f",
  "--qm-tile-wall-line": "#33383c",
  "--qm-tile-wall-ink": "#52585c",
  "--qm-tile-grass-bg": "#1b241d",
  "--qm-tile-grass-line": "#33402f",
  "--qm-tile-grass-ink": "#93a88d",
  "--qm-tile-rock-bg": "#222326",
  "--qm-tile-rock-line": "#3d4147",
  "--qm-tile-rock-ink": "#6b7078",
  "--qm-tile-me-bg": "#33382a",
  "--qm-tile-me-line": "#b99a5b",
  "--qm-tile-me-ink": "#e8d9a8",
  "--qm-tile-task-bg": "#3a3218",
  "--qm-tile-task-line": "#b99a5b",
  "--qm-tile-task-ink": "#f0d68a"
};
  var registry={}, order=[], listeners=[], current=DEFAULT;
  var healthy=true, lastError='';
  THEMES.forEach(function(d){ registry[d.id]=d; order.push(d.id); });

  function safeGet(k){ try{ return window.localStorage.getItem(k); }catch(e){ return null; } }
  function safeSet(k,v){ try{ window.localStorage.setItem(k,v); }catch(e){ /* 隐私模式 / WebView 禁存储：静默降级 */ } }
  function norm(id){ return registry[id] ? id : DEFAULT; }

  function clearInjected(){
    var old=document.getElementById(STYLE_ID);
    if(old && old.parentNode) old.parentNode.removeChild(old);
  }

  function apply(id, opts){
    opts=opts||{};
    try{
      id=norm(id);
      var def=registry[id];
      clearInjected();
      if(id===DEFAULT){
        /* 默认皮肤：连 data 属性都不设 → 与原基线完全等价 */
        ROOT.removeAttribute('data-qm-theme');
      }else{
        ROOT.setAttribute('data-qm-theme',id);
        var st=document.createElement('style'); st.id=STYLE_ID; st.type='text/css';
        var lines=['html[data-qm-theme="'+id+'"]{'];
        var tk=def.tokens||{}, ks=Object.keys(tk);
        for(var i=0;i<ks.length;i++){
          var k=ks[i];
          if(/^--qm-[A-Za-z0-9-]+$/.test(k)) lines.push(k+':'+String(tk[k])+';');
        }
        lines.push('}');
        if(def.css) lines.push(String(def.css));
        st.textContent=lines.join('\n');
        document.head.appendChild(st);
      }
      current=id;
      if(!opts.silent) safeSet(KEY,id);
      broadcast(id,def);
      return true;
    }catch(e){
      /* 任何异常都回到基线，绝不让界面卡在半套主题 */
      healthy=false; lastError=String(e&&e.message||e);
      try{ clearInjected(); ROOT.removeAttribute('data-qm-theme'); }catch(_){}
      current=DEFAULT;
      return false;
    }
  }

  function palette(){
    var out={}, k, d=registry[current]||registry[DEFAULT];
    for(k in BASE_TOKENS) if(Object.prototype.hasOwnProperty.call(BASE_TOKENS,k)) out[k]=BASE_TOKENS[k];
    var tk=d.tokens||{};
    for(k in tk) if(Object.prototype.hasOwnProperty.call(tk,k) && /^--qm-/.test(k)) out[k]=tk[k];
    return out;
  }

  function broadcast(id,def){
    var pal=palette();
    for(var i=0;i<listeners.length;i++){ try{ listeners[i](id,def,pal); }catch(e){} }
    try{
      /* canvas / JS 绘制层订阅此处自行重绘；框架不侵入任何绘制逻辑 */
      document.dispatchEvent(new CustomEvent('qm:theme',{
        detail:{id:id,name:def.name,tokens:def.tokens||{},palette:pal}}));
    }catch(e){}
  }

  /* ---- 公开 API：全部挂在单一命名空间 window.QM_THEME，不碰 qm01x / st- / b3l- ---- */
  var API={
    VERSION:VER,
    list:function(){ return order.map(function(id){
      var d=registry[id]; return {id:id,name:d.name,desc:d.desc,builtin:!!d.builtin,
        tokenCount:Object.keys(d.tokens||{}).length}; }); },
    get:function(){ return current; },
    getDef:function(id){ return registry[norm(id)]||null; },
    /* 完整调色板（基线默认值 + 当前皮肤覆盖），供 canvas / JS 绘制层取色 */
    palette:palette,
    use:function(id){ return apply(id); },
    reset:function(){ return apply(DEFAULT); },
    /* 注册 / 覆盖一套风格；tokens 缺项自动回退基线色 */
    register:function(def){
      if(!def||!def.id||!/^[A-Za-z0-9_-]+$/.test(def.id)||def.id===DEFAULT) return false;
      if(!registry[def.id]) order.push(def.id);
      registry[def.id]={ id:def.id, name:def.name||def.id, desc:def.desc||'',
        builtin:false, tokens:def.tokens||{}, css:def.css||'' };
      if(current===def.id) apply(def.id);
      return true;
    },
    unregister:function(id){
      if(id===DEFAULT||!registry[id]||registry[id].builtin) return false;
      delete registry[id]; order=order.filter(function(x){return x!==id;});
      if(current===id) apply(DEFAULT);
      return true;
    },
    /* 从扁平 json 文件加载风格包。文件名必须无子目录（安卓 safeName 禁止 '/'） */
    load:function(url){
      try{
        return window.fetch(url,{cache:'no-cache'}).then(function(r){
          if(!r.ok) throw new Error('HTTP '+r.status);
          return r.json();
        }).then(function(j){
          var arr=(j&&j.themes)||[];
          arr.forEach(function(d){ API.register(d); });
          broadcast(current,registry[current]);
          return arr.length;
        });
      }catch(e){ return Promise.reject(e); }
    },
    /* 订阅：供 canvas / JS 动态绘制层同步配色；事件同时以 qm:theme 广播到 document */
    onChange:function(fn){ if(typeof fn==='function'){ listeners.push(fn); return function(){
      listeners=listeners.filter(function(f){return f!==fn;}); }; } return function(){}; },
    /* 入口挂点：默认不自挂载，避免第 1 轮就改变可见界面 */
    mount:function(el,opts){
      opts=opts||{};
      try{
        var host=(typeof el==='string')?document.querySelector(el):(el||document.body);
        if(!host) return null;
        var old=document.getElementById('qmThemeSwitch'); if(old&&old.parentNode) old.parentNode.removeChild(old);
        var box=document.createElement('div'); box.id='qmThemeSwitch'; box.className='qm-theme-switch';
        if(opts.position){ box.style.position=opts.position; }
        if(opts.top!=null) box.style.top=opts.top;
        if(opts.right!=null) box.style.right=opts.right;
        if(opts.left!=null){ box.style.left=opts.left; box.style.right='auto'; }
        var lab=document.createElement('span'); lab.className='qm-theme-label'; lab.textContent=opts.label||'界面风格';
        box.appendChild(lab);
        order.forEach(function(id){
          var d=registry[id], b=document.createElement('button');
          b.type='button'; b.setAttribute('data-qm-theme-id',id);
          b.setAttribute('aria-pressed', String(current===id));
          var dot=document.createElement('span'); dot.className='qm-theme-dot';
          dot.style.background=(d.tokens&&d.tokens['--qm-accent'])||'#b99a5b';
          b.appendChild(dot); b.appendChild(document.createTextNode(d.name));
          b.addEventListener('click',function(){ API.use(id); API.mount(el,opts); });
          box.appendChild(b);
        });
        host.appendChild(box);
        return box;
      }catch(e){ return null; }
    },
    unmount:function(){
      var b=document.getElementById('qmThemeSwitch'); if(b&&b.parentNode) b.parentNode.removeChild(b);
    },
    /* 诊断：健康状态 + 桥接覆盖情况 + CSS 里仍未被令牌覆盖的高频硬编码色 */
    audit:function(){
      var hard={}, n=0;
      try{
        var ss=document.styleSheets;
        for(var i=0;i<ss.length;i++){
          var t; try{ t=ss[i].ownerNode&&ss[i].ownerNode.textContent||''; }catch(e){ continue; }
          if(t.indexOf('QM_THEME_FRAMEWORK_BEGIN')>=0) continue;
          var ms=t.match(/#[0-9a-fA-F]{6}\b/g)||[];
          for(var j=0;j<ms.length;j++){ var k=ms[j].toLowerCase(); hard[k]=(hard[k]||0)+1; n++; }
        }
      }catch(e){}
      var top=Object.keys(hard).sort(function(a,b){return hard[b]-hard[a];}).slice(0,12)
        .map(function(k){ return {color:k,count:hard[k]}; });
      return { version:VER, healthy:healthy, error:lastError, current:current,
        activeAttr:ROOT.getAttribute('data-qm-theme'), themes:order.length,
        bridgedVars:21, varCalls:570, hardColorTotal:n, hardColorTop:top,
        note:'硬编码色不阻塞框架；逐批令牌化时用 register(css) 覆盖即可' };
    }
  };
  window.QM_THEME=API;

  /* 启动：读本机偏好。默认 / 未知 / 存储异常 → 什么都不注入，界面 = 基线。 */
  var saved=safeGet(KEY);
  apply(saved?norm(saved):DEFAULT,{silent:true});
})();
// ===== QM_THEME_RUNTIME_END =====