"""Measure a fixed checkpoint through actual Chromium Worker, IndexedDB and UI."""
import argparse
from hashlib import sha256
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def run(browser,url,raw):
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url)
    page.wait_for_function('window.startupPerformance != null',timeout=120000)
    state=json.loads(raw)
    state['notifications']=[]
    roster=(state.get('partial') or state)['players']
    focus=next(p for p in roster if p['id']==state['focus'])
    if focus['league']=='retired':
        state['focus']=next(p['id'] for p in roster if p['league']=='first')
        state.pop('season_training',None)
    backup={'format':'DBE-slots-1','slots':{'auto':json.dumps(state,ensure_ascii=False)}}
    page.once('dialog',lambda dialog:dialog.accept())
    page.locator('#restorefile').set_input_files({'name':'perf.json','mimeType':'application/json',
                                                  'buffer':json.dumps(backup).encode()})
    expect(page.locator('#status')).to_have_text('復元完了',timeout=120000)
    restore=page.evaluate('window.lastPerformance')
    page.evaluate("""()=>{
      window.longTasks=[];
      const observer=new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(e=>e.duration)));
      observer.observe({entryTypes:['longtask']});
    }""")
    tabs=page.evaluate("""()=>{
      const times=[];
      for(const name of ['PLAYER','RECORDS','EVENTS','SYSTEM','HOME']){
        const t=performance.now();
        document.querySelector('#nav [data-tab="'+name+'"]').click();
        times.push([name,performance.now()-t]);
      }
      return times;
    }""")
    if page.locator('#stopOnStatus').count():page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    page.wait_for_function('state.day>=7 && !busy',timeout=120000)
    data=page.evaluate("""()=>({step:window.lastPerformance,main_thread_long_tasks:longTasks})""")
    data['tabs']=tabs
    data['restore']=restore
    raw_slot=page.evaluate("async()=> (await request({op:'snapshot'})).auto")
    data['state_sha256']=sha256(json.dumps(json.loads(raw_slot),sort_keys=True).encode()).hexdigest()
    assert not errors,errors
    page.close()
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site',type=Path)
    parser.add_argument('checkpoint',type=Path)
    parser.add_argument('--repeats',type=int,default=2)
    args=parser.parse_args()
    handler=partial(SimpleHTTPRequestHandler,directory=str(args.site.resolve()))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as playwright:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        browser=playwright.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        try:
            for _ in range(args.repeats):
                print(json.dumps(run(browser,f'http://127.0.0.1:{server.server_port}/',args.checkpoint.read_text())),flush=True)
        finally:
            browser.close()
            server.shutdown()
            thread.join()


if __name__=='__main__':
    main()
