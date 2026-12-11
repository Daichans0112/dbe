"""Real browser checks of all seven DBE tabs and compact HOME controls."""
from contextlib import redirect_stdout
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import shutil
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from browser_bridge import Bridge
from browser_release_walkthrough import acknowledge, goto_tab
from career_turning_points_regression import prepared, trial_offer
from career_final_regression import pitching_fixture

WIDTHS=(320,375,390,430,768,1280,1920)
TABS=('HOME','PLAYER','TRAINING','WORLD','MORE','RECORDS','MUSEUM','EVENTS','SYSTEM')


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
            goto_tab(page,name)
            page.wait_for_function('!busy',timeout=120000)
            fit(page)
        expect(page.locator('#restorefile')).to_be_visible()
    page.set_viewport_size(dict(width=320,height=844))
    page.locator('#nav').get_by_role('button',name='HOME',exact=True).click()
    expect(page.locator('#homeProgress')).to_be_visible()
    goto_tab(page,'TRAINING')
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
    goto_tab(page,'HOME')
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
    goto_tab(page,'RECORDS')
    debut=page.evaluate("state.events.find(e=>e.event==='match_first_team_debut')")
    assert debut['league']=='first' and 1<=debut['day']<=page.evaluate('state.day')
    expect(page.get_by_text(f"一軍初出場 · 一軍 第{debut['day']}日",exact=True)).to_be_visible()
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
    goto_tab(page,'RECORDS')
    debut=page.evaluate("state.events.find(e=>e.event==='match_first_team_debut')")
    assert debut['league']=='first' and 1<=debut['day']<=page.evaluate('state.day')
    expect(page.get_by_text(f"一軍初登板 · 一軍 第{debut['day']}日",exact=True)).to_be_visible()
    fit(page)
    print('390px mixed-role pitcher: proposal, first-team start, checkpoint, first appearance')


def ability_walkthrough(page, url):
    b, player = prepared()
    b.state['notifications'] = []
    player['ability']['skill'] = [108, 100, 85]
    player['ability']['apt']['SS'] = 112
    page.set_viewport_size(dict(width=320,height=844))
    page.goto(url)
    page.wait_for_function("window.startupPerformance!=null",timeout=120000)
    page.once('dialog',lambda dialog:dialog.accept())
    backup={'format':'DBE-slots-1','slots':{'auto':json.dumps(b.state)}}
    page.locator('#restorefile').set_input_files({
        'name':'ratings.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
    page.locator('#nav').get_by_role('button',name='PLAYER',exact=True).click(timeout=120000)
    meters=page.locator('.ability-meter')
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        fit(page)
        assert page.evaluate("state.player.ability.skill.slice(0,3)") == [108,100,85]
        for label in ('SS 108','SS 112'):
            row=meters.filter(has=page.get_by_text(label,exact=True))
            expect(row.locator('b')).to_have_class('ability-grade--ss')
            assert row.locator('b').evaluate("el => getComputedStyle(el).backgroundImage.startsWith('linear-gradient')")
            bar=row.locator('.bar i')
            expect(bar).to_have_class('ability-fill--ss')
            assert bar.evaluate("""el => getComputedStyle(el).backgroundImage.startsWith('linear-gradient')
                                           && el.style.width === '100%'
                                           && el.clientWidth === el.parentElement.clientWidth""")
        for label,color,fill in (('S 100','rgb(232, 195, 107)','100%'),('A 85','rgb(183, 160, 237)','85%')):
            row=meters.filter(has=page.get_by_text(label,exact=True))
            expect(row.locator('b')).to_have_css('color',color)
            expect(row.locator('.bar i')).to_have_css('background-color',color)
            expect(row.locator('.bar i')).to_have_css('background-image','none')
            assert row.locator('.bar i').evaluate('el => el.style.width') == fill
        if directory:=os.environ.get('DBE_RATING_SCREENSHOTS'):
            path=Path(directory)
            path.mkdir(parents=True,exist_ok=True)
            meters.first.scroll_into_view_if_needed()
            page.evaluate("window.scrollBy(0, document.querySelector('.ability-meter').getBoundingClientRect().top - 120)")
            page.screenshot(path=str(path/f'ability-{width}.png'))
    for label,rank,color in ((39,'F','#88929e'),(40,'E','#a0a8b2'),(50,'D','#b8c3ce'),
                             (60,'C','#75b6a4'),(70,'B','#77b5e9'),(80,'A','#b7a0ed'),(90,'S','#e8c36b')):
        assert page.evaluate('v => rating(v)',label)==[rank,color]
    assert page.evaluate('rating(100.01)[0]')=='SS'
    print('320/390px ratings: gold S 100, unchanged A–F, spectrum SS 108 and SS 112, fitted bars')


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
            ability_walkthrough(browser.new_page(),url)
        finally:
            browser.close()
            server.shutdown()
