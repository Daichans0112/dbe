from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright,expect
import json
import shutil
import sys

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

def goto_tab(page, name):
    nav=page.locator('#nav')
    direct=nav.locator(f'[data-tab="{name}"]')
    if direct.count():
        direct.click()
        return direct
    parent='PLAYER' if name=='RECORDS' else 'MORE'
    button=nav.locator(f'[data-tab="{parent}"]')
    button.click()
    page.locator(f'#subnav [data-section="{name}"]').click()
    return button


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
    expect(page.locator('#contractPanel')).to_contain_text('年俸')
    assert page.evaluate('state.contracts.current.player')==chosen
    acknowledge(page)
    page.evaluate("""()=>{const blocker=document.createElement('dialog');blocker.id='notificationDialog';document.body.append(blocker);blocker.showModal();showProgressFeedback({id:1,role:'B',league:'farm',ability:{}},{id:1,role:'B',league:'first',ability:{}},{},{});}""")
    expect(page.locator('#progressDialog')).to_have_count(1)
    assert not page.locator('#progressDialog').evaluate('(d)=>d.open')
    page.evaluate('()=>render()')
    expect(page.locator('#progressDialog[open]')).to_be_visible()
    page.locator('#progressDialog button').click()
    expect(page.locator('#progressDialog')).to_have_count(0)
    for tab in ('PLAYER','RECORDS','WORLD','MUSEUM','EVENTS','SYSTEM','HOME'):
        page.wait_for_function('!busy',timeout=120000)
        button=goto_tab(page,tab)
        expect(button).to_have_class('active')
        expect(page.locator('#content section').first).to_be_visible(timeout=120000)
        if tab=='WORLD':
            page.locator('[data-world-mode=roster]').click()
            expect(page.locator('#worldSearch')).to_be_visible(timeout=120000)
        if tab=='MUSEUM':
            expect(page.locator('#saveExhibit')).to_be_visible(timeout=120000)
    goto_tab(page,'MUSEUM')
    page.locator('#saveExhibit').click(timeout=120000)
    page.wait_for_function('!busy',timeout=120000)
    assert len(page.evaluate('async()=>await readExhibits()'))==1
    goto_tab(page,'TRAINING')
    page.locator('#homePreparation > summary').click()
    cards=page.locator('.training-card')
    assert cards.count()>0
    assert all(t.strip() for t in cards.locator('strong').all_text_contents())
    page.get_by_role('button',name='動作解析・技術研究').click()
    page.wait_for_function("state.season_training==='analysis' && !busy",timeout=120000)
    goto_tab(page,'HOME')
    page.get_by_role('button',name='1週間',exact=True).click()
    page.wait_for_function('state.day>=7',timeout=120000)
    page.wait_for_function('!busy',timeout=120000)
    page.wait_for_function("window.lastPerformance != null",timeout=120000)
    practice=page.evaluate("state.career_info.growth.practice.analysis?.sessions || 0")
    assert practice>0
    expect(page.locator('.progress-feedback')).to_contain_text(f'動作解析・技術研究：{practice}日実施')
    acknowledge(page)
    goto_tab(page,'RECORDS')
    expect(page.locator('section').filter(has=page.get_by_role('heading',name='キャリア年表'))).to_contain_text('プロ入り')
    goto_tab(page,'SYSTEM')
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
    goto_tab(page,'MUSEUM')
    expect(page.locator('#saveExhibit')).to_be_visible(timeout=120000)
    assert page.evaluate('museum!==null')
    goto_tab(page,'SYSTEM')
    legacy=json.dumps({'format':'DBE-slots-1','slots':before})
    page.once('dialog',lambda d:d.accept())
    page.locator('#restorefile').set_input_files({
        'name':'legacy.json','mimeType':'application/json','buffer':legacy.encode(),
    })
    expect(page.locator('#status')).to_have_text('復元完了',timeout=120000)
    assert page.evaluate('museum===null')
    assert page.evaluate('async()=>await readExhibits()')==exhibits
    assert page.evaluate('async()=>await readSlots()')==before
    page.evaluate("async()=>await durableAction({op:'save',slot:'1'})")
    manual=page.evaluate("async()=>(await readSlots())['1']")
    page.evaluate("async()=>await durableAction({op:'new',seed:123456,role:'P',confirm:true})")
    assert page.evaluate("async()=>(await readSlots())['1']")==manual
    assert page.evaluate('async()=>await readExhibits()')==exhibits
    goto_tab(page,'MUSEUM')
    page.locator('[data-exhibit-favorite]').first.locator('xpath=ancestor::details[1]').locator(':scope > summary').click()
    page.locator('[data-exhibit-favorite]').first.click()
    page.wait_for_function('!busy',timeout=120000)
    assert page.evaluate('async()=>(await readExhibits())[0].favorite') is True
    page.evaluate('async()=>{const x=(await readExhibits())[0];await saveExhibit({...x,favorite:false})}')
    assert page.evaluate('async()=>(await readExhibits())[0].favorite') is True
    page.evaluate("""async()=>await saveExhibit({
      key:'older-exhibit',name:'比較用の過去選手',role:'P',year:2032,league:'retired',
      achievements:[],moments:[],records:{'2031:first':{G:10,O:20,K:12},'2032:first':{G:5,O:3,K:2}}
    })""")
    page.locator('[data-tab=HOME]').click()
    goto_tab(page,'MUSEUM')
    page.locator('#museumFavorites').check()
    expect(page.locator('[data-exhibit-compare]')).to_have_count(1)
    page.locator('#museumFavorites').uncheck()
    expect(page.locator('[data-exhibit-compare]')).to_have_count(2)
    for box in page.locator('[data-exhibit-compare]').all():
        box.locator('xpath=ancestor::details[1]').locator(':scope > summary').click()
        box.check()
    expect(page.locator('#exhibitComparison')).to_contain_text('IP 7.2')
    expect(page.locator('#exhibitComparison')).to_contain_text('比較用の過去選手')
    page.locator('#museumRole').select_option('B')
    expect(page.locator('[data-exhibit-compare]')).to_have_count(1 if role=='B' else 0)
    expect(page.locator('#exhibitComparison')).to_contain_text('比較用の過去選手')
    page.locator('#clearComparison').click()
    expect(page.locator('#exhibitComparison')).to_contain_text('展示を2件')
    page.locator('#museumRole').select_option('')
    expect(page.locator('[data-exhibit-compare]')).to_have_count(2)
    page.evaluate("async()=>await manageExhibit('older-exhibit','delete')")
    slots_before=page.evaluate('async()=>await readSlots()')
    page.locator('[data-tab=HOME]').click()
    goto_tab(page,'MUSEUM')
    page.locator('[data-exhibit-delete]').first.locator('xpath=ancestor::details[1]').locator(':scope > summary').click()
    page.once('dialog',lambda d:d.accept())
    page.locator('[data-exhibit-delete]').first.click()
    page.wait_for_function('!busy',timeout=120000)
    assert page.evaluate('async()=>await readExhibits()')==[]
    assert page.evaluate('async()=>await readSlots()')==slots_before
    assert not errors,errors
    print('BROWSER WT PASS',role,flush=True)
    context.close()

def institutional_draft(browser,url):
    page=browser.new_page(viewport={'width':390,'height':844})
    page.goto(url)
    page.wait_for_function('window.startupPerformance != null',timeout=120000)
    page.locator('#start').click()
    page.locator('#institutionalEconomy').check(timeout=120000)
    page.locator('[data-pick]').first.click()
    page.wait_for_function('state?.contracts?.policy===3',timeout=120000)
    acknowledge(page)
    page.locator('#nav [data-tab=PLAYER]').click()
    expect(page.locator('#content')).to_contain_text('登録換算')
    expect(page.locator('#content')).to_contain_text('海外FA')
    page.reload()
    page.wait_for_function('window.startupPerformance != null',timeout=120000)
    assert page.evaluate('state.contracts.policy')==3
    page.close()
    print('BROWSER WT PASS institutional draft and restore',flush=True)

if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler) as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(args=['--no-sandbox'], executable_path=shutil.which('chromium') if '--system-chromium' in sys.argv else None)
                for role in ('B','P'):run(browser,f'http://127.0.0.1:{server.server_port}/',role)
                institutional_draft(browser,f'http://127.0.0.1:{server.server_port}/')
                browser.close()
        finally:server.shutdown();thread.join()
