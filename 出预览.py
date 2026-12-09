# -*- coding: utf-8 -*-
"""UI 工作台 · 基线复刻预览（真实 client.html + 真实 Chromium + 已开窍账号）"""
import os
from playwright.sync_api import sync_playwright
PORT=8820
OUT='/data/workspace/ui_workbench/预览'
os.makedirs(OUT,exist_ok=True)

def login(pg,aid):
    pg.goto('http://127.0.0.1:%d/client.html'%PORT,wait_until='load',timeout=30000)
    for sel,val in [('#url','ws://127.0.0.1:%d'%PORT),('#aid',aid),('#code','TEST-ONLY'),('#nick','界面基线'),('#pass','test1234')]:
        pg.eval_on_selector(sel,"(e,v)=>e.value=v",val)
    pg.click('#connect')
    pg.wait_for_function("()=>window.me && window.me.accountId",timeout=30000)
    pg.wait_for_timeout(1500)

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
                         args=['--no-sandbox','--disable-dev-shm-usage'])
    for w,h,aid in [(1400,630,'v018_preview'),(800,360,'v018_preview_s')]:
        pg=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        login(pg,aid)
        phase=pg.evaluate("()=>window.me&&window.me.phase")
        p=os.path.join(OUT,'UI基线_主界面_%dx%d.png'%(w,h))
        pg.screenshot(path=p)
        print('%dx%d'% (w,h),'phase=',phase,'图',os.path.getsize(p),'B  JS异常',len(errs))
        if w==1400:
            pg.evaluate("()=>{if(window.openCodex)window.openCodex();else if(window.qm3jCodexOpen)window.qm3jCodexOpen();}")
            pg.wait_for_timeout(1000)
            p2=os.path.join(OUT,'UI基线_图鉴_1400x630.png')
            pg.screenshot(path=p2)
            broken=pg.evaluate("()=>Array.from(document.querySelectorAll('img')).filter(i=>i.complete&&i.naturalWidth===0).length")
            imgs=pg.evaluate("()=>Array.from(document.querySelectorAll('img')).filter(i=>i.naturalWidth>0).length")
            print('  图鉴',os.path.getsize(p2),'B  已载图',imgs,'破图',broken)
        pg.close()
    b.close()
