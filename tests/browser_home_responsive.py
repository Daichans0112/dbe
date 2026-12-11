"""Real browser checks of all seven DBE tabs and compact HOME controls."""
from contextlib import redirect_stdout
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import shutil
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from browser_bridge import Bridge
from browser_release_walkthrough import acknowledge
from career_turning_points_regression import prepared, trial_offer
from career_final_regression import pitching_fixture

WIDTHS=(320,375,390,430,768,1280,1920)
TABS=('HOME','PLAYER','RECORDS','WORLD','MUSEUM','EVENTS','SYSTEM')


def fit(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), page.evaluate('({tab,w:innerWidth,scroll:document.documentElement.scrollWidth})')
    assert page.evaluate("""() => [...document.querySelectorAll('nav button')].every(b=>{
      const r=b.getBoundingClientRect();return r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight+1;
    })""")


def run(page,url,slots):
    page.goto(url)
    page.wait_for_function("window.startupPerformance!=null",timeout=120000)
    for width in WIDTHS:
        page.set_viewport_size(dict(width=width,height=844))
        fit(page)
        expect(page.locator('#restorefile')).to_be_visible()
    page.once('dialog',lambda dialog:dialog.accept())
    backup={'format':'DBE-slots-1','slots':slots}
    page.locator('#restorefile').set_input_files({
        'name':'home.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
    expect(page.locator('#status')).to_have_text('復元完了',timeout=120000)
    acknowledge(page)
    assert page.evaluate('[yen(5),yen(128)]')==['500万円','1億2,800万円']
    for width in WIDTHS:
        page.set_viewport_size(dict(width=width,height=844))
        for name in TABS:
            page.locator('#nav').get_by_role('button',name=name,exact=True).click()
            page.wait_for_function('!busy',timeout=120000)
            fit(page)
        expect(page.locator('#restorefile')).to_be_visible()
    page.set_viewport_size(dict(width=320,height=844))
    page.locator('#nav').get_by_role('button',name='HOME',exact=True).click()
    expect(page.locator('#homeProgress')).to_be_visible()
    page.locator('#homePreparation > summary').click()
    fit(page)
    page.get_by_role('button',name='この選手と練習',exact=True).first.click()
    page.wait_for_function("!busy && state.season_training==='mentor'",timeout=120000)
    page.get_by_role('button',name='3日休む',exact=True).click()
    expect(page.locator('[data-mentor-paused]')).to_contain_text('負傷・休養',timeout=120000)
    assert page.evaluate("state.mentor_selection.name && state.season_training==='mentor'")
    page.get_by_role('button',name='動作解析・技術研究').click()
    page.wait_for_function("!busy && state.season_training==='analysis'",timeout=120000)
    old=page.evaluate('state.day')
    page.evaluate("""async()=>await Promise.all([act({op:'advance',days:1}),act({op:'advance',days:1})])""")
    assert page.evaluate('state.day')==old+1
    page.reload()
    page.wait_for_function("window.startupPerformance!=null",timeout=120000)
    assert page.evaluate('state.season_training')=='analysis'
    expect(page.locator('#homeProgress')).to_be_visible()
    print(f'{len(WIDTHS)} widths x {len(TABS)} tabs; restored preparation and duplicate click passed')


def trial_walkthrough(page, url):
    b,_ = prepared()
    b.state['season_offer'] = trial_offer(b)
    b.state['offer_year'] = 2027
    b.state['notifications'] = []
    page.set_viewport_size(dict(width=320,height=844))
    page.goto(url)
    page.wait_for_function("window.startupPerformance!=null",timeout=120000)
    page.once('dialog',lambda dialog:dialog.accept())
    backup = {'format':'DBE-slots-1','slots':{'auto':json.dumps(b.state)}}
    page.locator('#restorefile').set_input_files({
        'name':'trial.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
    dialog = page.locator('#seasonOfferDialog')
    expect(dialog).to_contain_text('最大10試合先発',timeout=120000)
    fit(page)
    dialog.get_by_role('button',name='一軍の起用トライアルを受ける').click()
    expect(page.locator('#careerOpportunity')).to_contain_text('0 / 10試合',timeout=120000)
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    expect(page.locator('#careerOpportunity')).to_contain_text('7 / 10試合',timeout=120000)
    acknowledge(page)
    page.reload()
    expect(page.locator('#careerOpportunity')).to_contain_text('7 / 10試合',timeout=120000)
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    expect(page.locator('#notificationDialog')).to_contain_text('トライアル終了',timeout=120000)
    acknowledge(page)
    page.locator('#nav').get_by_role('button',name='RECORDS',exact=True).click()
    expect(page.get_by_text('節目 · 一軍初出場',exact=True)).to_be_visible()
    fit(page)
    print('320px career trial: choice, seven recorded starts, reload, completion, real debut')


def pitching_walkthrough(page, url):
    b,_ = pitching_fixture('mixed')
    b.state['notifications'] = []
    page.set_viewport_size(dict(width=390,height=844))
    page.goto(url)
    page.wait_for_function("window.startupPerformance!=null",timeout=120000)
    page.once('dialog',lambda dialog:dialog.accept())
    backup={'format':'DBE-slots-1','slots':{'auto':json.dumps(b.state)}}
    page.locator('#restorefile').set_input_files({
        'name':'pitch-trial.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
    dialog=page.locator('#seasonOfferDialog')
    expect(dialog).to_contain_text('先発2試合／救援4試合',timeout=120000)
    fit(page)
    dialog.get_by_role('button',name='一軍の起用トライアルを受ける').click()
    panel=page.locator('#careerOpportunity')
    expect(panel).to_contain_text('混合型',timeout=120000)
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    expect(panel).to_contain_text('先発 1 / 2',timeout=120000)
    acknowledge(page)
    page.reload()
    expect(panel).to_contain_text('先発 1 / 2',timeout=120000)
    page.locator('#nav').get_by_role('button',name='RECORDS',exact=True).click()
    expect(page.get_by_text('節目 · 一軍初登板',exact=True)).to_be_visible()
    fit(page)
    print('390px mixed-role pitcher: proposal, first-team start, checkpoint, first appearance')


if __name__=='__main__':
    with redirect_stdout(io.StringIO()):
        b=Bridge()
        b.step(dict(op='new',seed=509,teams=2,games=(36,30)))
    slots={'auto':json.dumps(b.state)}
    with ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler) as server, sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(args=['--no-sandbox'],executable_path=shutil.which('chromium') if '--system-chromium' in sys.argv else None)
        try:
            url=f'http://127.0.0.1:{server.server_port}/'
            run(browser.new_page(),url,slots)
            trial_walkthrough(browser.new_page(),url)
            pitching_walkthrough(browser.new_page(),url)
        finally:
            browser.close()
            server.shutdown()
