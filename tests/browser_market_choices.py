"""Mobile walkthrough of two independently valid contract alternatives."""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from market_choices_regression import fixture
from browser_bridge import Bridge
from browser_release_walkthrough import acknowledge, goto_tab
from career_reentry_regression import until_market
from unittest.mock import patch


def walk(page, state):
    page.once('dialog',lambda dialog:dialog.accept())
    backup = {'format':'DBE-slots-1','slots':{'auto':json.dumps(state)}}
    page.locator('#restorefile').set_input_files({
        'name':'market.json','mimeType':'application/json','buffer':json.dumps(backup).encode(),
    })
    panel=page.locator('#marketDecision')
    expect(panel.locator('article')).to_have_count(2,timeout=120000)
    before=panel.inner_text()
    assert all(label in before for label in ('総額','今季勝率','現年俸比','現契約'))
    page.reload()
    page.wait_for_function('window.startupPerformance != null',timeout=120000)
    assert panel.inner_text()==before
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    alternate=next(o for o in state['offseason']['market']['options']
                   if o['slot']!=state['offseason']['market']['default'])
    panel.get_by_role('button',name=f"球団 {alternate['club']+1}の提示を選ぶ").click()
    expect(panel).to_have_count(0,timeout=120000)
    page.wait_for_function('!busy',timeout=120000)
    while page.evaluate('state.choices.length'):
        page.get_by_role('button',name='辞退する',exact=True).click()
        page.wait_for_function('!busy',timeout=120000)
    page.get_by_role('button',name='翌年へ',exact=True).click()
    page.wait_for_function('state.year===2028 && !busy',timeout=120000)
    assert page.evaluate('state.contracts.current.club')==alternate['club']
    assert page.evaluate("state.contracts.earnings['2027'].salary")>0
    print('Mobile Chromium market WT passed: two offers, exact reload and alternate contract')


def walk_unsigned(page):
    bridge=Bridge()
    bridge.step(dict(op='new',seed=509,teams=2,games=(36,30),economy_policy=2))
    focus=bridge.state['focus']
    with patch('career.exit_probabilities',side_effect=lambda p,*_,**__: (0,int(p.id==focus))):
        until_market(bridge)
    page.once('dialog',lambda dialog:dialog.accept())
    backup={'format':'DBE-slots-1','slots':{'auto':json.dumps(bridge.state)}}
    page.locator('#restorefile').set_input_files({
        'name':'unsigned.json','mimeType':'application/json','buffer':json.dumps(backup).encode(),
    })
    panel=page.locator('#marketDecision')
    expect(panel).to_be_visible(timeout=120000)
    acknowledge(page)
    panel.get_by_role('button',name='無所属で現役続行',exact=True).click(timeout=120000)
    page.get_by_role('button',name='翌年へ',exact=True).click(timeout=120000)
    page.wait_for_function("state.player.league==='unsigned' && !busy",timeout=120000)
    acknowledge(page)
    page.get_by_role('button',name='HOME',exact=True).click()
    goto_tab(page,'TRAINING')
    expect(page.locator('#unsignedCareer')).to_be_visible()
    page.locator('#unsignedCareer').get_by_role('button',name='技術研究',exact=True).click()
    expect(page.locator('#unsignedCareer')).to_contain_text('技術研究（選択中）')
    page.reload()
    page.wait_for_function("state?.player?.league==='unsigned'",timeout=120000)
    expect(page.get_by_role('button',name='シーズン終了',exact=True)).to_be_visible()
    assert page.evaluate('state.independent_plan')=='research'
    page.locator('#homeProgress').get_by_role('button',name='最大1季進める',exact=True).click()
    expect(page.locator('#marketDecision')).to_be_visible(timeout=120000)
    assert page.evaluate("state.auto_progress.reason")=='market'
    assert page.evaluate("state.player.league")=='unsigned'
    print('Mobile Chromium unsigned career WT passed: choice, reload and automatic stop at re-entry market')


if __name__=='__main__':
    state=fixture()
    root=Path(__file__).resolve().parents[1]
    assert Path.cwd()==root
    with ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler) as server, sync_playwright() as p:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        browser=p.chromium.launch(args=['--no-sandbox'],executable_path=shutil.which('chromium') if '--system-chromium' in sys.argv else None)
        try:
            page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.wait_for_function('window.startupPerformance != null',timeout=120000)
            walk(page,state)
            unsigned_page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
            unsigned_page.on('pageerror',lambda error:errors.append(str(error)))
            unsigned_page.goto(f'http://127.0.0.1:{server.server_port}/')
            unsigned_page.wait_for_function('window.startupPerformance != null',timeout=120000)
            walk_unsigned(unsigned_page)
            assert not errors,errors
        finally:
            browser.close()
            server.shutdown()
            thread.join()
