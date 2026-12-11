"""Prove recovery with real IndexedDB and two tabs in Chromium."""
import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def boot(page, url):
    page.goto(url)
    page.wait_for_function('window.startupPerformance!=null',timeout=120000)


with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(Path(__file__).resolve().parents[1]))) as http, sync_playwright() as p:
    Thread(target=http.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{http.server_port}/'
    proxy=os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    transport={'proxy':{'server':proxy,'bypass':'localhost,127.0.0.1'}} if '--system' in sys.argv and proxy else {}
    args=['--no-sandbox','--ignore-certificate-errors'] if transport else ['--no-sandbox']
    browser=p.chromium.launch(executable_path='/usr/bin/chromium' if '--system' in sys.argv else None,args=args,**transport)
    context=browser.new_context(viewport={'width':390,'height':844},ignore_https_errors=bool(transport))
    first=context.new_page()
    boot(first,url)
    first.evaluate("async()=>await act({op:'new',seed:509,role:'B'})")
    second=context.new_page()
    boot(second,url)
    second.evaluate("async()=>await durableAction({op:'save',slot:'1'})")
    newer=second.evaluate('async()=>await readSlots()')
    # A closed IndexedDB connection with no close event simulates a stale
    # handle after the page resumes. Retrying must retain the latest data.
    second.evaluate('async()=>{(await openSaveDatabase()).close()}')
    assert second.evaluate('async()=>await readSlots()') == newer
    reopen_before_write = """async()=>{
        const db=await openSaveDatabase();
        db.close();
        await durableAction({op:'save',slot:'2'});
        return await readSlots();
    }"""
    updated=second.evaluate(reopen_before_write)
    assert updated['1']==newer['1'] and updated['auto']==newer['auto'] and '2' in updated
    newer=updated
    first.evaluate("async()=>await act({op:'advance',days:1})")
    expect(first.locator('#status')).to_contain_text('別の画面で保存データが変更')
    expect(first.locator('#recoveryBackup')).to_be_visible()
    assert first.evaluate('async()=>await readSlots()')==newer
    recovery=context.new_page()
    recovery.add_init_script("window.Worker=class {constructor(){throw Error('simulated Web Worker startup failure')}};")
    recovery.goto(url)
    expect(recovery.locator('#status')).to_contain_text('simulated Web Worker startup failure',timeout=120000)
    with recovery.expect_download() as captured:
        recovery.locator('#recoveryBackup').click()
    backup=json.loads(Path(captured.value.path()).read_text())
    assert backup['format']=='DBE-slots-2' and backup['slots']==newer
    assert recovery.evaluate('async()=>await readSlots()')==newer
    pitch_context=browser.new_context(viewport={'width':390,'height':844},ignore_https_errors=bool(transport))
    pitch=pitch_context.new_page()
    boot(pitch,url+'?experiments=1')
    pitch.locator('#role').select_option('P')
    pitch.locator('#start').click()
    pitch.locator('#pitchExperiment').check(timeout=120000)
    pitch.locator('[data-pick]').first.click()
    notice=pitch.locator('#notificationDialog')
    notice.get_by_role('button',name='確認して閉じる').click(timeout=120000)
    pitch.wait_for_function('!busy',timeout=120000)
    pitch.locator('#nav [data-tab="PLAYER"]').click(timeout=120000)
    panel=pitch.locator('section',has=pitch.get_by_role('heading',name='球速・球種（実験版）'))
    expect(panel).to_contain_text('km/h')
    expect(panel).to_contain_text('フォーシーム')
    previously=panel.inner_text()
    boot(pitch,url)
    pitch.locator('#nav [data-tab="PLAYER"]').click()
    assert panel.inner_text()==previously
    assert pitch.evaluate('document.documentElement.scrollWidth')==390
    browser.close()
    http.shutdown()
print('IndexedDB: closed handle reopens for reads and writes; stale tab blocked; Worker failure still exports exact slots')

print('Pitch experiment: opt-in draft, 390 px PLAYER profile and reload through the normal URL')
