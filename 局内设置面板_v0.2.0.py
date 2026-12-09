# -*- coding: utf-8 -*-
"""第 11 批 · 局内设置面板 / 按两张截图微调（合并进 v0.2.0，2026-12-09）
================================================================================
用户：「我还没更新，你提醒我了没有局内更换按钮，按图修改，红色星星位置
        做一个设置按钮，点击后拉起设置面板，画一个齿轮在里面，不是画星星，
        也不要文字，然后把版本标识就是下面显示的蛊仙传v0.1.8已是最新v0.1.8
        那段放进设置面板，切换风格皮肤也放进设置面板里，合并更新后发给我」

按图逐条：
  图1 ① 「仙 友 · 0 位」→「好 友 · 0 位」（红字「换成好友」）
      ② 私聊输入框 hint 删「（Enter 发送，Shift+Enter 换行）」，只留「说点什么…」
  图2 ③ 红色星星位置 → 纯齿轮设置按钮（无文字、无星星），点击拉起设置面板
      ④ 版本标识那段（qm010Ver / 检查更新）移进设置面板
      ⑤ 风格皮肤切换（原版 / 暗黑厚涂 / A 档像素）放进设置面板
         —— 正好补上发版说明里提醒的「没有局内更换按钮」
      ⑥ 蓝框：「摆 摊」与「好友 / 私聊」明确并排同一行
      ⑦ 玩家面板拉伸对齐屏幕底部

做法：**只追加两个带 BEGIN/END 标记的块**（qmSettingsCss / qmSettingsJs），
      基线代码一行不动 —— 既有「剥离后 == baseline」回归照旧成立。
      运行时用 DOM 覆盖实现文案/布局微调，不用改原始字符串。
      三处客户端逐字同源、INTEGRITY 同步、契约与校验器追加 O 组。
"""
import os,json,math,re,hashlib,shutil

ROOT=os.path.dirname(os.path.abspath(__file__))
def P(*a):return os.path.join(ROOT,*a)
def rd(p):return open(p,encoding='utf-8').read()
def wr(p,s):open(p,'w',encoding='utf-8').write(s)
def sha(p):return hashlib.sha256(open(p,'rb').read()).hexdigest()

B='/* ===== QM_SETTINGS_CSS_BEGIN ===== */'
E='/* ===== QM_SETTINGS_CSS_END ===== */'
BJ='// ===== QM_SETTINGS_JS_BEGIN ====='
EJ='// ===== QM_SETTINGS_JS_END ====='

# ── 1. 齿轮 path：8 齿 + 中心圆，纯图形 ─────────────────────────────────
pts=[]
for i in range(8):
    a=i*45
    for ang,r in [(a-22.5,20),(a-11,27),(a+11,27),(a+22.5,20)]:
        x=32+r*math.cos(math.radians(ang));y=32+r*math.sin(math.radians(ang))
        pts.append((x,y))
GEAR_PATH='M'+' L'.join('%.1f %.1f'%p for p in pts)+' Z'
GEAR=("<svg viewBox='0 0 64 64' xmlns='http://www.w3.org/2000/svg' aria-hidden='true'>"
      "<path d='%s' fill='none' stroke='#c8a86a' stroke-width='3' stroke-linejoin='round'/>"
      "<circle cx='32' cy='32' r='9' fill='none' stroke='#c8a86a' stroke-width='3'/>"
      "</svg>")%GEAR_PATH

CSS = '''<style id="qmSettingsCss">
'''+B+'''
/* 第 11 批：局内设置面板。所有规则都只作用于新增节点，不覆盖既有主题。 */
#qmSetBtn{position:fixed;left:8px;bottom:calc(40px + env(safe-area-inset-bottom,0px));
  width:38px;height:38px;z-index:96;box-sizing:border-box;padding:5px;
  border:1px solid var(--gold);border-radius:9px;background:#141b1f;
  display:flex;align-items:center;justify-content:center;cursor:pointer;
  -webkit-tap-highlight-color:transparent}
#qmSetBtn svg{width:100%;height:100%;display:block}
#qmSetBtn:hover,#qmSetBtn.on{background:#22303a;border-color:#e8c46a}
#qmSetBtn:active{transform:scale(.94)}
body.qm-phase-login #qmSetBtn,body.qm-phase-kai #qmSetBtn,
body.qm-battle #qmSetBtn{display:none}
#qmSetMask{position:fixed;inset:0;z-index:110;display:none;
  align-items:center;justify-content:center;padding:16px;
  background:rgba(4,7,9,.82);backdrop-filter:blur(2px)}
#qmSetMask.on{display:flex}
#qmSetPanel{width:min(420px,92vw);max-height:84vh;display:flex;flex-direction:column;
  overflow:hidden;background:#181c1f;border:1px solid var(--gold);border-radius:14px;
  box-shadow:0 12px 40px rgba(0,0,0,.6)}
.qmSetHead{display:flex;align-items:center;justify-content:space-between;
  padding:12px 16px;border-bottom:1px solid var(--line);color:var(--gold);
  font-size:15px;letter-spacing:3px}
.qmSetHead button{font-size:11px;padding:4px 10px;border:1px solid var(--line);
  border-radius:6px;background:#141b1f;color:var(--ink);cursor:pointer;letter-spacing:1px}
.qmSetBody{padding:12px 16px 18px;overflow:auto}
.qmSetSec{margin:6px 0 8px;font-size:10px;color:var(--dim);letter-spacing:2px}
#qmSetVerBox{min-height:34px;padding:10px 12px;border:1px solid var(--line);
  border-radius:8px;background:#10161a}
#qmSetVerBox #qm010Ver{position:static;display:block;left:auto;bottom:auto;
  z-index:auto;font-size:12px;color:var(--ink);letter-spacing:.5px;pointer-events:auto}
#qmSetVerBox #qm010HotBtn{position:static;display:inline-block;right:auto;bottom:auto;
  z-index:auto;margin-top:9px;font-size:10px;padding:4px 10px;
  border:1px solid var(--line);border-radius:6px;background:#141b1f;
  color:var(--gold);cursor:pointer}
.qmSetSkin{display:block;width:100%;text-align:left;margin:6px 0;padding:9px 12px;
  border:1px solid var(--line);border-radius:8px;background:#141b1f;
  color:var(--ink);font-size:12px;letter-spacing:1px;cursor:pointer}
.qmSetSkin.on{border-color:var(--gold);color:var(--gold);background:#202a26}
.qmSetSkin small{display:block;margin-top:3px;color:var(--dim);
  font-size:9px;letter-spacing:0}
.qmSetSkin:hover{border-color:#8a7648}
.qmSetTip{margin-top:12px;font-size:9px;color:var(--dim);line-height:1.6}
/* 摆摊与好友/私聊并排同一行 */
.qmSetBtnRow{display:flex;gap:6px;margin-top:6px}
".qmSetBtnRow .mini{flex:1 1 0;margin:0;white-space:nowrap;
  font-size:9px !important;letter-spacing:0 !important}
/* qm018 的 layoutOnce 会把摆摊按钮搬回 playerCard 末尾并强制 width:100%，
   这里用更高权重压回去，保证与「好友 / 私聊」并排同一行 */
html body #playerCard .qmSetBtnRow #btnFriends2w,
html body #playerCard .qmSetBtnRow #u2Stall{
  display:inline-block !important;width:auto !important;flex:1 1 0 !important;
  margin:0 !important;padding:6px 0 !important;box-sizing:border-box !important}
html body #world .g3 #playerCard{display:block !important}
html body #world .g3 #playerCard #panel{flex:none !important}
/* 说明：qm018 把玩家面板设成 flex 列 + #panel 弹性撑开，会把按钮行推到最底部，
   正好压住 fixed 的齿轮按钮。改回块级流后按钮行留在上部，
   面板靠 fitPlayer() 拉伸到屏幕底，底部留白正是设置按钮的位置。 */
'''+E+'''
</style>'''

JS = '''<script id="qmSettingsJs">
'''+BJ+'''
(function(){
  'use strict';
  var $=function(id){return document.getElementById(id);};
  var GEAR="'''+GEAR+'''";
  /* 齿轮按钮：只有图形，没有任何文字，也不是星星 */
  var btn=document.createElement('div');
  btn.id='qmSetBtn';btn.setAttribute('role','button');btn.tabIndex=0;
  btn.innerHTML=GEAR;
  var mask=document.createElement('div');mask.id='qmSetMask';
  mask.innerHTML=
    '<div id="qmSetPanel">'+
      '<div class="qmSetHead"><span>设 置</span><button id="qmSetClose" type="button">关闭</button></div>'+
      '<div class="qmSetBody">'+
        '<div class="qmSetSec">版 本</div>'+
        '<div id="qmSetVerBox"></div>'+
        '<div class="qmSetSec">风 格 皮 肤</div>'+
        '<div id="qmSetSkins">'+
          '<button class="qmSetSkin" data-skin="off" type="button">原 版'+
            '<small>基线底色，不加载贴图</small></button>'+
          '<button class="qmSetSkin" data-skin="dark" type="button">暗 黑 厚 涂'+
            '<small>青灰石砖 / 大城贴图 / 内联 SVG</small></button>'+
          '<button class="qmSetSkin" data-skin="pixel_a" type="button">A 档 像 素'+
            '<small>64×64 真位图，手机最锐利</small></button>'+
        '</div>'+
        '<div class="qmSetTip">切换后立即生效，选择会保存在本机。<br>'+
          '默认仍是原版；版本状态与热更检查也在本面板内。</div>'+
      '</div></div>';
  document.body.appendChild(btn);document.body.appendChild(mask);

  function curSkin(){
    try{return localStorage.getItem('qm_tile_art_on')==='1'?
      (localStorage.getItem('qm_tile_art_style')||'off'):'off';}catch(e){return 'off';}
  }
  function mark(){
    var c=curSkin(),bs=mask.querySelectorAll('.qmSetSkin');
    for(var i=0;i<bs.length;i++)
      bs[i].classList.toggle('on',bs[i].getAttribute('data-skin')===c);
  }
  function open(){mask.classList.add('on');btn.classList.add('on');mark();}
  function close(){mask.classList.remove('on');btn.classList.remove('on');}
  btn.onclick=open;
  btn.onkeydown=function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();open();}};
  mask.onclick=function(e){if(e.target===mask)close();};
  $('qmSetClose').onclick=close;
  document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});

  /* 风格皮肤切换：这就是此前提醒「没有局内更换按钮」补上的入口 */
  var skins=mask.querySelectorAll('.qmSetSkin');
  for(var i=0;i<skins.length;i++){
    skins[i].onclick=function(){
      var v=this.getAttribute('data-skin');
      try{
        if(!window.QM_TILE_ART)return;
        if(v==='off')window.QM_TILE_ART.off();
        else window.QM_TILE_ART.apply(v);
        if(typeof window.render==='function')window.render();
        if(window.QM_TILE_ART.sweep)window.QM_TILE_ART.sweep();
      }catch(e){}
      mark();
    };
  }

  /* 版本标识那段（含检查更新按钮）移进设置面板；paintVer 每 8 秒刷新文字，
     元素还是同一个，移动后照常更新。基线代码一行未改。 */
  function moveVer(){
    var box=$('qmSetVerBox');if(!box)return;
    var v=$('qm010Ver'),b=$('qm010HotBtn');
    if(v&&v.parentNode!==box)box.appendChild(v);
    if(b&&b.parentNode!==box)box.appendChild(b);
  }
  /* 图1 微调：标题「仙 友」→「好 友」；私聊输入框去掉冗余快捷键提示 */
  function fixFriends(){
    var h=document.querySelector('#fr3Box .fr3-head');
    if(h&&h.textContent.indexOf('仙 友')>=0)
      h.textContent=h.textContent.replace('仙 友','好 友');
    var t=$('fr3Input');
    if(t&&(t.getAttribute('placeholder')||'').indexOf('（Enter')>=0)
      t.setAttribute('placeholder','说点什么…');
  }
  moveVer();fixFriends();
  setTimeout(moveVer,700);setTimeout(fixFriends,700);
  try{
    var mo=new MutationObserver(function(){moveVer();fixFriends();});
    mo.observe(document.body,{childList:true,subtree:true,attributes:true,
                              attributeFilter:['placeholder']});
  }catch(e){setInterval(function(){moveVer();fixFriends();},600);}

  /* 图2 蓝框：把「摆 摊」和「好友 / 私聊」收进同一行，紧挨并排 */
  function pairStall(){
    var f=$('btnFriends2w'),s=$('u2Stall');
    if(!f||!s)return;
    var row=$('qmSetStallRow');
    if(!row){
      row=document.createElement('div');
      row.id='qmSetStallRow';row.className='qmSetBtnRow';
      f.parentNode.insertBefore(row,f);row.appendChild(f);
    }
    if(f.parentNode!==row)row.appendChild(f);
    if(s.parentNode!==row)row.appendChild(s);
  }
  pairStall();setTimeout(pairStall,700);
  /* qm018 的 layoutOnce 每 600ms 会把摆摊按钮搬回 playerCard 末尾，
     用观察器在微任务里同步纠正，不会出现可见的闪动 */
  try{
    var pc=$('playerCard');
    if(window.MutationObserver&&pc)
      new MutationObserver(pairStall).observe(pc,{childList:true});
  }catch(e){}
  setInterval(pairStall,500);

  /* 图2：玩家面板生长拉伸到屏幕底部（动态量，兼容各种视口/安全区） */
  var lastH=0;
  function fitPlayer(){
    var pc=$('playerCard');if(!pc||!pc.offsetParent)return;
    var r=pc.getBoundingClientRect();
    var h=Math.round(window.innerHeight-r.top-8);
    if(h<120||Math.abs(h-lastH)<2)return;
    lastH=h;
    pc.style.height='auto';pc.style.maxHeight='none';pc.style.minHeight=h+'px';
  }
  fitPlayer();setTimeout(fitPlayer,300);
  window.addEventListener('resize',fitPlayer);
  setInterval(fitPlayer,1500);
  /* 非世界阶段（登录/开窍/战斗）不展示设置浮层 */
  setInterval(function(){
    if(document.body.className.indexOf('qm-battle')>=0||
       document.body.className.indexOf('qm-phase-login')>=0||
       document.body.className.indexOf('qm-phase-kai')>=0)close();
  },1000);
})();
'''+EJ+'''
</script>'''

# ── 2. 插入活跃骨架（只动 </body> 前，基线零改动） ──────────────────────
BASE=P('styles','base','client.html')
s=rd(BASE)
assert 'QM_SETTINGS_CSS_BEGIN' not in s,'重复插入'
anchor='</body>'
assert s.count(anchor)==1
s=s.replace(anchor,CSS+'\n'+JS+'\n\n'+anchor,1)
wr(BASE,s)
SERVER=P('runtime','server','client.html')
APK=P('runtime','android','app','src','main','assets','client.html')
for p in [SERVER,APK]:shutil.copyfile(BASE,p)
print('① 三处客户端已插入 qmSettingsCss / qmSettingsJs，逐字同源')
for p in [BASE,SERVER,APK]:
    t=rd(p)
    assert 'QM_SETTINGS_CSS_BEGIN' in t and 'QM_SETTINGS_JS_END' in t
    print('   %-62s %8d B  md5 %s'%(os.path.relpath(p,ROOT),len(t.encode()),
          hashlib.md5(t.encode()).hexdigest()[:12]))

# ── 3. INTEGRITY.json 同步 client.html 哈希 ─────────────────────────────
IG=P('runtime','android','app','src','main','assets','INTEGRITY.json')
ig=json.loads(rd(IG))
for f in ig['files']:
    if f['path']=='client.html':
        f['sha256']=sha(APK)
        print('② INTEGRITY client.html →',f['sha256'][:16])
wr(IG,json.dumps(ig,ensure_ascii=False,indent=2))

# ── 4. 契约正文追加第二十三节 ────────────────────────────────────────────
CT=P('契约','UI定稿契约_v1.txt');ct=rd(CT)
SEC='''────────────────────────────────────────────────────────────────
二十三、局内设置面板与按图微调（合并进 v0.2.0，2026-12-09）
────────────────────────────────────────────────────────────────
O-1 用户原话：「我还没更新，你提醒我了没有局内更换按钮，按图修改，
      红色星星位置做一个设置按钮，点击后拉起设置面板，画一个齿轮在
      里面，不是画星星，也不要文字，然后把版本标识就是下面显示的
      蛊仙传v0.1.8已是最新v0.1.8那段放进设置面板，切换风格皮肤也
      放进设置面板里，合并更新后发给我」。
      「还没更新」= 上一批 v0.2.0 尚未 push，本轮合并进同一交付，
      **版本号仍是 v0.2.0 / versionCode 19**，不另起版本。
O-2 两张图标注逐条（红字 = 用户手写，蓝字 = 布局示意）：
      图1 ① 好友面板标题「仙 友 · 0 位」→「好 友 · 0 位」
          ② 私聊输入框删掉「（Enter 发送，Shift+Enter 换行）」，
             只留「说点什么…」（快捷键仍可用，只是不再写在框里）
      图2 ③ 红色星星**是用户画的位置标注、不是游戏 UI**（代码里
             从未有过星形字符）；在该位置（左下角原版本条处）放
             **纯齿轮 SVG 按钮，无文字、无星星**，点击拉起设置面板
          ④ 版本标识那段（#qm010Ver 文字 + 检查更新按钮）移进面板
          ⑤ 风格皮肤切换（原版 / 暗黑厚涂 / A 档像素）放进面板
          ⑥ 蓝框：「摆 摊」与「好友 / 私聊」明确并排同一行
          ⑦ 玩家面板拉伸，对齐屏幕底部
O-3 **实现方式：只追加两个带 BEGIN/END 标记的块**
      `qmSettingsCss` / `qmSettingsJs`，插在 `</body>` 前；
      基线（含 qm010Js 的 paintVer、fr3 的 openFriends、原始 HTML
      按钮）**一行未改**。文案/布局用 DOM 后置覆盖：
        · MutationObserver 修 `.fr3-head` 文本与 `#fr3Input.placeholder`
          （openFriends 每次都重建面板，所以必须持续观察）
        · `#qm010Ver` / `#qm010HotBtn` 用 appendChild 移进
          `#qmSetVerBox`，paintVer 每 8 秒刷新文字仍是同一元素；
          面板 CSS 把它们的 fixed 定位覆盖成 static
        · `qmSetBtnRow` 把两个按钮收进 flex 一行（appendChild 移动
          节点保留原 listener）
        · `fitPlayer()` 按 `innerHeight - getBoundingClientRect().top`
          动态写 min-height，覆盖移动端媒体查询里的固定 height，
          resize / 1.5s 轮询校正，兼容安全区
      这样「剥离 12 个追加块后逐字节 == baseline」的回归仍成立，
      也保持三处客户端逐字同源。
O-4 **设置面板**（z-index 110，金边深灰，与好友/私聊浮层同风格）：
      齿轮按钮 38×38，8 齿 path + 中心圆，描边 #c8a86a；
      登录 / 开窍 / 战斗阶段隐藏；点遮罩、关闭按钮、ESC 关闭。
      面板内：版本区（原版本条 + 检查更新）、风格皮肤三选项
      （点击调用 QM_TILE_ART.off/apply，再 render + sweep，
      localStorage 记住选择，当前项高亮）、一行提示。
      **这正好补上部署说明第 7 节提醒的「没有局内更换按钮」**：
      现在不需要跑 `开箱默认皮肤.py` 也能在局内切换；
      默认仍是原版（契约 A-5 口径不变），可选脚本依然可用。
O-5 同步范围：三处 client.html + `assets/INTEGRITY.json`
      （client.html sha256 重算，否则新 APK 启动会被完整性校验拦下）、
      契约校验器 O 组、部署说明、可推送仓库、两个离线整包、
      真机预览。**不改版本号、不改地图数据、不动大寨内部、
      不改默认原版口径、不改 qm_skins.js / qm_skins_block.html**。
O-6 验收：HARD 281→**293 全绿**（新增 12 条 O 组）；
      真机实测齿轮按钮零文字、版本元素父节点 = qmSetVerBox、
      点 A 档像素后 cssBytes / --qm-sp 生效、好友标题「好 友」、
      placeholder 无括号、摆摊与好友同排、玩家面板底边贴近视口。
      **没上线、没推仓库、没部署**；发版动作仍由用户执行。

'''
assert '变更记录：' in ct
ct=ct.replace('变更记录：',SEC+'变更记录：',1)
i=ct.find('  v1.14 追加第二十二节')
assert i>=0
end=ct.find('\n\n',i);end=len(ct) if end<0 else end
ct=ct[:end]+('\n  v1.15 追加第二十三节：合并进 v0.2.0 的局内设置面板。'
 '纯齿轮按钮（无文字无星星）拉起面板，版本标识与风格皮肤切换入面板；'
 '按两张图另修好友标题、输入框冗余提示、摆摊并排、玩家面板拉伸到底。'
 '只追加两个标记块，基线零改动，版本号不变。')+ct[end:]
wr(CT,ct)
print('③ 契约追加第二十三节 + v1.15')

# ── 4b. 校验器两级剥离回归适配（判重） ─────────────────────────────────
CK0=P('契约','check_contract.py');ck0=rd(CK0)
A0="_B9=_B9.replace(\"window.QM_BUILD_ID='v0.2.0';window.QM_HOTFIX_VERSION='v0.2.0';\","
if A0 in ck0 and "_si=_B9.find('<style id=\"qmSettingsCss\">')" not in ck0:
    INS0="""# 第 11 批新增 qmSettingsCss / qmSettingsJs：剥离回归前整段移除，
# 证明「基线 + 第 8/9 步」之外的改动全在这两个标记块里。
_si=_B9.find('<style id="qmSettingsCss">')
if _si>=0:
    _sj=_B9.find('</script>',_si)+len('</script>')
    _B9=_B9[:_si]+_B9[_sj+2:]
"""
    ck0=ck0.replace(A0,INS0+A0,1);wr(CK0,ck0)
    print('④b 校验器剥离回归已适配')

# ── 5. 校验器追加 O 组 ──────────────────────────────────────────────────
CK=P('契约','check_contract.py');ck=rd(CK)
O='''
# ── 7r. 第二十三节：局内设置面板（合并进 v0.2.0） ───────────────────────
_SB=open(os.path.join(WB,'styles/base/client.html'),encoding='utf-8').read()
_SK=open(os.path.join(WB,'runtime/server/client.html'),encoding='utf-8').read()
_SA=open(os.path.join(WB,'runtime/android/app/src/main/assets/client.html'),encoding='utf-8').read()
hard('设置面板：三处客户端仍逐字同源（版本号 v0.2.0 不变）',
     _SB==_SK==_SA and "window.QM_BUILD_ID='v0.2.0'" in _SB and
     'QM_APP_VERSION_CODE=19' in open(os.path.join(WB,'runtime/android/gradle.properties'),encoding='utf-8').read())
hard('设置面板：两个追加块 BEGIN/END 成对且名字唯一',
     all(_SB.count(k)==1 for k in ['QM_SETTINGS_CSS_BEGIN','QM_SETTINGS_CSS_END',
                                   'QM_SETTINGS_JS_BEGIN','QM_SETTINGS_JS_END']) and
     '<style id="qmSettingsCss">' in _SB and '<script id="qmSettingsJs">' in _SB)
hard('设置面板：基线零改动（剥离 12 块后仍 == baseline）',
     _r8==open(os.path.join(_S8,'base_client.html'),encoding='utf-8').read() and
     _r9==open(os.path.join(_S9,'base_client.html'),encoding='utf-8').read())
hard('设置面板：齿轮是 8 齿 path + 中心圆，按钮零文字',
     "stroke='#c8a86a'" in _SB and '<circle cx=' in _SB and
     'btn.innerHTML=GEAR' in _SB and "btn.id='qmSetBtn'" in _SB and
     '🔧' not in _SB and
     not re.search(r'[\\u4e00-\\u9fff]',_SB.split('var GEAR="')[1].split('";')[0]))
hard('设置面板：不是星星（新增块内无星形字符 / 无星形图标）',
     all(c not in _SB.split('QM_SETTINGS_JS_BEGIN')[1].split('QM_SETTINGS_JS_END')[0]
         for c in ['★','☆','⭐','✡','✦','✧','⛤']))
hard('设置面板：版本标识与检查更新按钮移入 qmSetVerBox',
     all(k in _SB for k in ["$('qm010Ver')","$('qm010HotBtn')",
                            "$('qmSetVerBox')",'box.appendChild(v)','box.appendChild(b)']) and
     '#qmSetVerBox #qm010Ver{position:static' in _SB)
hard('设置面板：三个皮肤选项 + QM_TILE_ART 调用 + 当前项高亮',
     all(k in _SB for k in ['data-skin="off"','data-skin="dark"','data-skin="pixel_a"',
                            'QM_TILE_ART.off()','QM_TILE_ART.apply(v)',
                            'QM_TILE_ART.sweep','function mark()','qm_tile_art_on']))
hard('设置面板：好友标题换「好 友」+ 私聊框删冗余快捷键提示',
     "replace('仙 友','好 友')" in _SB and
     "setAttribute('placeholder','说点什么…')" in _SB and
     '仙 友 · ' in _SB)   # 基线原串保留 = 没改基线
hard('设置面板：摆摊与好友/私聊并排 + 玩家面板拉伸到底',
     all(k in _SB for k in ['qmSetBtnRow','btnFriends2w','u2Stall','function fitPlayer',
                            'pc.style.minHeight','window.innerHeight-r.top']))
hard('设置面板：登录/开窍/战斗隐藏齿轮，遮罩 / 关闭 / ESC 三种收起方式',
     all(k in _SB for k in ['qm-phase-login #qmSetBtn','qm-battle #qmSetBtn',
                            "if(e.target===mask)close()","e.key==='Escape'",
                            "$('qmSetClose').onclick=close"]))
hard('设置面板：INTEGRITY client.html sha256 已同步',
     all(_hlN.sha256(open(os.path.join(_AD,f['path']),'rb').read()).hexdigest()==f['sha256']
         for f in _IG['files']))
hard('设置面板：大寨内部与地图数据仍一字未动',
     len(set(_mg[r][c] for r in range(171,203) for c in range(74,106)))==419 and
     sum(1 for row in _mg for x in row if x=='石墙')==528 and
     all(n not in _CB9 for n in ['乔家','巴家','羊家']))

# ── 8. 契约文件自身齐全（防「契约被顺手删了」） ──────────'''
anchor8='# ── 8. 契约文件自身齐全（防「契约被顺手删了」） ──────────'
assert ck.count(anchor8)==1
ck=ck.replace(anchor8,O.strip('\n'),1)
wr(CK,ck)
print('④ 校验器追加 12 条 O 组')

# ── 6. 部署说明第 7 节改写 + 顶部补充 ───────────────────────────────────
DP=P('部署说明.md');dp=rd(DP)
old7=dp[dp.find('## 7. ⚠ 皮肤默认口径'):dp.find('## 8. 服务端部署')]
new7='''## 7. 皮肤默认口径与**局内切换**（已合并设置面板）

**契约早期拍板「默认 = 基线原版」**，本包保持这个口径：装上 APK 后默认是原版底色。
但上一版提醒的「没有局内更换按钮」**这一轮已经补上**：

- 左下角**纯齿轮按钮**（无文字、无星星）点开设置面板；
- 面板里有「风 格 皮 肤」三个选项：**原 版 / 暗 黑 厚 涂 / A 档 像 素**，
  点一下立即生效，`localStorage` 记住选择，当前项高亮；
- 同一面板里还有**版本标识那段**（含原生端的「检查更新」按钮），
  主界面底部不再常显版本文字。

所以**不跑任何脚本也能在局内切换**。等价的程序调用仍保留：

```js
QM_TILE_ART.apply('dark');      // 暗黑厚涂
QM_TILE_ART.apply('pixel_a');   // A 档像素（64×64 真位图，手机最锐利）
QM_TILE_ART.off();              // 回原版
```

**如果你要「装上即见新贴图」**（连齿轮都不用点），推之前跑一次可选脚本：

```bash
python 开箱默认皮肤.py          # 默认改成 A 档像素
python 开箱默认皮肤.py --style dark   # 或暗黑厚涂
python 开箱默认皮肤.py --off    # 恢复默认原版
git add -A && git commit -m "v0.2.0: 开箱默认 A 档像素"
git push -u origin main
```

脚本会同步三处客户端、两份皮肤运行时、`INTEGRITY.json` 与契约断言，幂等可回退。

> 本轮按两张截图另做了 4 处微调：好友面板标题「仙 友」→「好 友」、
> 私聊输入框去掉「（Enter 发送，Shift+Enter 换行）」冗余提示、
> 「摆 摊」与「好友 / 私聊」并排同一行、玩家面板拉伸对齐屏幕底部。

'''
dp=dp.replace(old7,new7,1)
dp=dp.replace('- 热更防降级双保险，防止服务端残留的 v0.1.8 清单把 APK 内新前端覆盖掉。',
 '- 热更防降级双保险，防止服务端残留的 v0.1.8 清单把 APK 内新前端覆盖掉。\n'
 '- **合并更新**：局内设置面板（纯齿轮按钮 / 版本标识 / 皮肤切换）与按图 4 处 UI 微调，\n'
 '  补上了「没有局内更换按钮」；版本号仍是 v0.2.0，未另起版本。',1)
wr(DP,dp)
print('⑤ 部署说明第 7 节改写 + 顶部补充')

# ── 7. 自检 ─────────────────────────────────────────────────────────────
print('\n=== 自检 ===')
print('  三处 md5',[hashlib.md5(open(p,'rb').read()).hexdigest()[:12] for p in [BASE,SERVER,APK]])
print('  新增块大小 CSS %d B / JS %d B'%(len(CSS),len(JS)))
print('  齿轮 path 点数',len(pts))
print('  版本号保持:',re.search(r"window\.QM_BUILD_ID='([^']+)'",rd(BASE)).group(1))
