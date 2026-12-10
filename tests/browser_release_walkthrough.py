from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright,expect
import json

def acknowledge(page):
    for _ in range(10):
        page.wait_for_function('!busy',timeout=120000)
        dialog=page.locator('#notificationDialog')
        if page.locator('#progressDialog[open]').count():
            page.locator('#progressDialog button').click()
            continue
        if not dialog.count():return
        dialog.get_by_role('button',name='確認して閉じる').click()
        page.wait_for_function('!busy',timeout=120000)
    raise AssertionError('notification queue did not clear')

def run(browser,url,role):
    context=browser.new_context(viewport={'width':390,'height':844})
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    page.wait_for_function('window.startupPerformance != null',timeout=120000)
    page.locator('#role').select_option(role)
    page.locator('#start').click()
    expect(page.locator('[data-pick]')).to_have_count(3,timeout=120000)
    page.locator('#redraw').click()
    expect(page.locator('#redraw')).to_have_text('引き直す（残り1回）',timeout=120000)
    page.locator('#redraw').click()
    expect(page.locator('#redraw')).to_be_disabled(timeout=120000)
    chosen=int(page.locator('[data-pick]').first.get_attribute('data-pick'))
    page.locator('[data-pick]').first.click()
    expect(page.locator('[data-tab=HOME]')).to_be_visible(timeout=120000)
    assert page.evaluate('state.player.id')==chosen
    acknowledge(page)
    page.evaluate("""()=>{const blocker=document.createElement('dialog');blocker.id='notificationDialog';document.body.append(blocker);blocker.showModal();showProgressFeedback({id:1,role:'B',league:'farm',ability:{}},{id:1,role:'B',league:'first',ability:{}},{},{});}""")
    expect(page.locator('#progressDialog')).to_have_count(1)
    assert not page.locator('#progressDialog').evaluate('(d)=>d.open')
    page.evaluate('()=>render()')
    expect(page.locator('#progressDialog[open]')).to_be_visible()
    page.locator('#progressDialog button').click()
    expect(page.locator('#progressDialog')).to_have_count(0)
    for tab in ('PLAYER','RECORDS','WORLD','MUSEUM','EVENTS','SYSTEM','HOME'):
        page.locator('[data-tab='+tab+']').click()
        expect(page.locator('#content section').first).to_be_visible(timeout=120000)
    page.locator('[data-tab=MUSEUM]').click()
    page.locator('#saveExhibit').click(timeout=120000)
    page.wait_for_function('!busy',timeout=120000)
    assert len(page.evaluate('async()=>await readExhibits()'))==1
    page.locator('[data-tab=HOME]').click()
    cards=page.locator('.training-card')
    assert cards.count()>0
    assert all(t.strip() for t in cards.locator('strong').all_text_contents())
    page.get_by_role('button',name='動作解析・技術研究').click()
    page.wait_for_function("state.season_training==='analysis'",timeout=120000)
    page.get_by_role('button',name='1週間',exact=True).click()
    page.wait_for_function('state.day>=7',timeout=120000)
    acknowledge(page)
    page.wait_for_function('!busy',timeout=120000)
    page.wait_for_function("window.lastPerformance != null",timeout=120000)
    page.locator('[data-tab=SYSTEM]').click()
    before=page.evaluate("async()=>await readSlots()")
    assert json.loads(before['auto'])['awakening_policy']==2
    page.reload()
    page.wait_for_function('window.startupPerformance != null',timeout=120000)
    assert page.evaluate("async()=>await readSlots()")==before
    assert len(page.evaluate('async()=>await readExhibits()'))==1
    exhibits=page.evaluate('async()=>await readExhibits()')
    page.evaluate("""async()=>{const slots=await readSlots();await importBackup(new File([JSON.stringify({format:'DBE-slots-2',slots,exhibits:[]})],'test.json'));}""")
    assert page.evaluate('async()=>await readExhibits()')==[]
    page.evaluate("""async exhibits=>{const slots=await readSlots();await importBackup(new File([JSON.stringify({format:'DBE-slots-2',slots,exhibits})],'test.json'));}""",exhibits)
    assert page.evaluate('async()=>await readExhibits()')==exhibits
    page.evaluate("""async()=>{const slots=await readSlots();await importBackup(new File([JSON.stringify({format:'DBE-slots-1',slots})],'legacy.json'));}""")
    assert page.evaluate('async()=>await readExhibits()')==exhibits
    page.evaluate("async()=>await durableAction({op:'save',slot:'1'})")
    manual=page.evaluate("async()=>(await readSlots())['1']")
    page.evaluate("async()=>await durableAction({op:'new',seed:123456,role:'P',confirm:true})")
    assert page.evaluate("async()=>(await readSlots())['1']")==manual
    assert page.evaluate('async()=>await readExhibits()')==exhibits
    page.locator('[data-tab=MUSEUM]').click()
    page.locator('[data-exhibit-favorite]').first.locator('xpath=ancestor::details[1]').locator(':scope > summary').click()
    page.locator('[data-exhibit-favorite]').first.click()
    page.wait_for_function('!busy',timeout=120000)
    assert page.evaluate('async()=>(await readExhibits())[0].favorite') is True
    page.evaluate('async()=>{const x=(await readExhibits())[0];await saveExhibit({...x,favorite:false})}')
    assert page.evaluate('async()=>(await readExhibits())[0].favorite') is True
    slots_before=page.evaluate('async()=>await readSlots()')
    page.locator('[data-tab=HOME]').click()
    page.locator('[data-tab=MUSEUM]').click()
    page.locator('[data-exhibit-delete]').first.locator('xpath=ancestor::details[1]').locator(':scope > summary').click()
    page.once('dialog',lambda d:d.accept())
    page.locator('[data-exhibit-delete]').first.click()
    page.wait_for_function('!busy',timeout=120000)
    assert page.evaluate('async()=>await readExhibits()')==[]
    assert page.evaluate('async()=>await readSlots()')==slots_before
    assert not errors,errors
    print('BROWSER WT PASS',role,flush=True)
    context.close()

with ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler) as server:
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(args=['--no-sandbox'])
            for role in ('B','P'):run(browser,f'http://127.0.0.1:{server.server_port}/',role)
            browser.close()
    finally:server.shutdown();thread.join()
