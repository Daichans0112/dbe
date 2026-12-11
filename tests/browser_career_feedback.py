"""Walk through a saved training plan and three-option event at phone widths."""
import argparse
from contextlib import redirect_stdout
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from browser_bridge import Bridge, current_players
from simulation_lab import advance_season
from career_feedback_regression import fixture
from browser_release_walkthrough import acknowledge, goto_tab
from career_turning_points import ENCOUNTER
from season_events import variants


def serve(root):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    return server


def restore(page, url, payload):
    page.goto(url)
    page.wait_for_function('window.startupPerformance!=null',timeout=120000)
    page.once('dialog',lambda dialog:dialog.accept())
    backup=dict(format='DBE-slots-1',slots={'auto':json.dumps(payload)})
    page.locator('#restorefile').set_input_files(dict(name='career.json',mimeType='application/json',
        buffer=json.dumps(backup).encode()))
    expect(page.locator('#nav [data-tab="PLAYER"]')).to_be_visible(timeout=120000)


def capture(section, target, name):
    if target:
        target.mkdir(parents=True,exist_ok=True)
        section.screenshot(path=target/f'{name}.png')


def sample():
    with redirect_stdout(StringIO()):
        b,_=fixture()
        for _ in range(6):
            b.step(dict(op='advance',days=7))
    return b.state


def check(page,url,pictures):
    state=sample()
    restore(page,url,state)
    page.locator('#nav [data-tab="PLAYER"]').click()
    panel=page.locator('#careerGrowth')
    expect(panel.locator('#maintenancePending')).to_contain_text('能力値には加算されていません')
    expect(panel).to_contain_text('0.00')
    expect(panel).to_contain_text('前年同日比')
    expect(page.get_by_text('成長タイプ',exact=True)).to_be_visible()
    capture(page.locator('.trait-grid'),pictures,'player-traits-390')
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if pictures:
        page.set_viewport_size(dict(width=390,height=1100))
        capture(panel,pictures,'growth-after-390')
        page.set_viewport_size(dict(width=390,height=844))

    b,player=fixture(21)
    b.state['offer_year']=2027
    p=next(p for p in current_players(b.state)
           if p['league']=='first' and p['role']==player['role'] and p['club']==player['club'])
    p['ability']['skill']=[98,89,80]
    b.state['season_offer']=variants(dict(key='browser-mentor',event='season_coach_offer',
        kind=ENCOUNTER,plan='mentor',day=1,duration=14,
        details=dict(partner=p['id'],name=p['ability']['profile']['name'],known=False,techniques=[],intensive=True)))
    goto_tab(page,'SYSTEM')
    page.once('dialog',lambda dialog:dialog.accept())
    backup=dict(format='DBE-slots-1',slots={'auto':json.dumps(b.state)})
    page.locator('#restorefile').set_input_files(dict(name='offer.json',mimeType='application/json',
        buffer=json.dumps(backup).encode()))
    modal=page.locator('#seasonOfferDialog')
    expect(modal).to_contain_text('一週間だけ教わる',timeout=120000)
    assert modal.locator('button').count()==3
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    capture(modal,pictures,'mentor-choices-390')
    modal.get_by_role('button',name='一週間だけ教わる').click()
    page.wait_for_function("!busy && state.career_project?.days===7",timeout=120000)
    page.reload()
    page.wait_for_function("window.startupPerformance!=null && state.career_project?.days===7",timeout=120000)
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    page.wait_for_function("!busy && state.day===8 && state.career_project===null",timeout=120000)
    assert page.evaluate("state.season_training==='contact' && state.events.some(e=>e.decision==='short_mentor')")
    print('Career feedback Chromium: 320/390 px, growth details, three choices, reload, short project completion')

def check_update6(page,url,pictures):
    page.goto(url+'?experiments=1')
    page.wait_for_function('window.startupPerformance!=null',timeout=120000)
    page.evaluate("localStorage.setItem('dbe-draft-v1:P',JSON.stringify({role:'P',seed:861,remaining:2}))")
    page.locator('#role').select_option('P')
    page.locator('#start').click()
    page.locator('#pitchExperiment').check(timeout=120000)
    page.locator('#update6Model').check(timeout=120000)
    expect(page.locator('#update6Model')).to_be_checked(timeout=120000)
    expect(page.locator('#pitchExperiment')).to_be_checked()
    page.locator('[data-pick]').first.click()
    page.wait_for_function("!busy && state.career_info?.model_g===true",timeout=120000)
    acknowledge(page)
    goto_tab(page,'TRAINING')
    page.locator('#homePreparation > summary').click()
    page.locator('button.training-card').filter(has_text='コントロール').click()
    page.wait_for_function("!busy && state.season_training==='control'",timeout=120000)
    goto_tab(page,'HOME')
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    page.wait_for_function("!busy && state.day===7",timeout=120000)
    acknowledge(page)
    page.goto(url)
    page.wait_for_function("window.startupPerformance!=null && state.career_info?.model_g",timeout=120000)
    page.locator('#nav [data-tab="PLAYER"]').click()
    expect(page.locator('#careerGrowth')).to_contain_text('コントロール')
    assert page.evaluate('state.career_info.growth.practice.control.gains.skill2>0')
    expect(page.locator('#careerGrowth')).to_contain_text('統合候補')
    expect(page.get_by_role('heading',name='球速・球種（実験版）')).to_be_visible()
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    capture(page.locator('#careerGrowth'),pictures,'update6-g-career-390')
    print('Update 6 G Chromium: opt-in draft, pitch, actual control practice and saved resume')
    goto_tab(page,'WORLD')
    expect(page.locator('#content')).to_contain_text('シーズン途中',timeout=120000)
    old_revision=page.evaluate('worldData.revision')
    page.locator('[data-world-mode=roster]').click()
    page.locator('#worldTier').select_option('farm')
    expect(page.locator('[data-world-id]').first).to_be_visible(timeout=120000)
    expect(page.locator('#worldNext')).to_be_enabled()
    page.locator('#worldNext').click()
    expect(page.locator('#content')).to_contain_text('2ページ',timeout=120000)
    page.locator('[data-world-id]').first.click()
    expect(page.locator('#worldBack')).to_be_visible(timeout=120000)
    expect(page.locator('#content')).to_contain_text('2027年の成績')
    page.locator('#worldBack').click()
    page.locator('[data-world-mode=leaders]').click()
    page.locator('#worldMetric').select_option('ERA')
    expect(page.locator('#content h3')).to_have_text('防御率',timeout=120000)
    goto_tab(page,'HOME')
    expect(page.locator('#homeGrowth')).to_contain_text('年次記録がまだありません。')
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='翌日',exact=True).click()
    page.wait_for_function("!busy && state.day===8",timeout=120000)
    acknowledge(page)
    goto_tab(page,'WORLD')
    page.locator('[data-world-mode=summary]').click()
    page.wait_for_function('worldData?.revision>'+str(old_revision),timeout=120000)
    expect(page.locator('#content')).to_contain_text('シーズン途中')
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    capture(page.locator('#content section'),pictures,'update7-world-390')
    print('WORLD Chromium: farm pagination, player detail, ranking, stale-world invalidation, fits 320/390px')


def check_chart(page,url,pictures):
    fixture=Bridge()
    with redirect_stdout(StringIO()):
        fixture.step(dict(op='new',seed=859,teams=4,games=(54,44),role='P'))
        for _ in range(3):
            advance_season(fixture,fixture.step)
    fixture.state['notifications']=[]
    assert fixture.view()['career_info']['growth_chart']['forecast']
    restore(page,url,fixture.state)
    acknowledge(page)
    expect(page.locator('#homeGrowth svg')).to_be_visible()
    goto_tab(page,'PLAYER')
    section=page.locator('#playerGrowth')
    expect(section.locator('path[stroke-dasharray]')).to_have_count(2)
    expect(section).to_contain_text('期間内の推定最高点')
    expect(section.locator('[data-growth-tick]').last).to_have_text('100')
    expect(section.locator('figcaption')).to_contain_text('平均能力')
    scale=section.get_by_role('button',name='拡大表示')
    scale.click()
    expect(scale).to_have_attribute('aria-pressed','true')
    expect(section.locator('[data-growth-tick]').last).not_to_have_text('100')
    section.locator('[data-growth-point]').last.click()
    expect(section.locator('[data-growth-reading]')).to_contain_text('推定 · 平均')
    section.get_by_label('確認する年度').select_option('0')
    expect(section.locator('[data-growth-reading]')).to_contain_text('2027年')
    expect(section.locator('[data-growth-reading]')).to_contain_text('実績 · 平均')
    scale.click()
    expect(section.locator('[data-growth-tick]').last).to_have_text('100')
    section.locator('summary').click()
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    section.locator('summary').click()
    capture(section,pictures,'growth-forecast-390')
    messages=page.evaluate("""()=>{
        const prior=state;
        try{
            const draw=(league)=>{state={...prior,player:{...prior.player,league},
                career_info:{...prior.career_info,growth_chart:{...prior.career_info.growth_chart,history:[],forecast:[]}}};
                return growthChart(false);};
            return [draw('unsigned'),draw('farm')];
        }finally{state=prior;}
    }""")
    assert '無所属期間は成長予測の対象外' in messages[0]
    assert '連続する年次観測が不足' in messages[1]
    goto_tab(page,'WORLD')
    page.locator('#worldYear').select_option('2027')
    expect(page.locator('#content')).to_contain_text('確定',timeout=120000)
    page.locator('#worldTier').select_option('farm')
    expect(page.locator('#content')).to_contain_text('二軍 · 確定',timeout=120000)
    print('Chromium: growth chart scales, forecast point interaction, distinct missing states, 320/390px fits and historical farm standings')



def check_practice_depth(page,url,pictures):
    page.goto(url+'?experiments=1')
    page.wait_for_function('window.startupPerformance!=null',timeout=120000)
    page.evaluate("localStorage.setItem('dbe-draft-v1:B',JSON.stringify({role:'B',seed:873,remaining:2}))")
    page.locator('#role').select_option('B')
    page.locator('#start').click()
    expect(page.locator('#practiceDepth')).to_be_disabled(timeout=120000)
    page.locator('#update6Model').check(timeout=120000)
    page.locator('#practiceDepth').check(timeout=120000)
    page.locator('#experienceFocus').check(timeout=120000)
    page.locator('[data-pick]').first.click()
    page.wait_for_function('!busy && state.practice_depth===1 && state.experience_focus===1',timeout=120000)
    expect(page.locator('#notificationDialog')).to_contain_text('入団おめでとうございます')
    expect(page.locator('#notificationDialog')).to_contain_text('入団時の武器')
    expect(page.locator('#notificationDialog')).to_contain_text(page.evaluate("state.events.find(e=>e.event==='rookie').entry_name"))
    capture(page.locator('#notificationDialog'),pictures,'draft-390')
    acknowledge(page)
    goto_tab(page,'TRAINING')
    page.locator('#homePreparation > summary').click()
    page.locator('button.training-card').filter(has_text='コンタクト').click()
    page.wait_for_function("!busy && state.season_training==='contact'",timeout=120000)
    intensity=page.locator('#practiceIntensity')
    intensity.get_by_role('button',name='高強度').click()
    page.wait_for_function("!busy && state.practice_intensity==='high'",timeout=120000)
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    capture(intensity,pictures,'practice-depth-390')
    goto_tab(page,'HOME')
    page.locator('#stopOnStatus').uncheck()
    page.get_by_role('button',name='1週間',exact=True).click()
    page.wait_for_function('!busy && state.day===7',timeout=120000)
    page.reload()
    page.wait_for_function("!busy && state?.practice_intensity==='high' && state.day===7",timeout=120000)
    assert page.evaluate('state.career_info.growth.practice.contact.gains.skill0')>0
    print('Practice depth Chromium: draft ceremony, workload, actual growth and reload, 320/390px')


def check_team_competition(page,url,pictures):
    from daily_checkpoint import advance_days

    with redirect_stdout(StringIO()):
        b=Bridge()
        b.step(dict(op='new',seed=859,teams=4,games=(36,30),role='P'))
        b.state=advance_days(b.state,19,True)
        rankings=b.world_read(dict(kind='leaders',metric='K'))['rows']
        active={p['id'] for p in current_players(b.state) if p['league']=='first'}
        lead=next(p for p in rankings if p['id'] in active)
        assert lead['rank']<=3
        b.state['focus']=lead['id']
        b.state.pop('career_goal',None)
    restore(page,url,b.state)
    acknowledge(page)
    goto_tab(page,'HOME')
    panel=page.locator('#homeTeam')
    expect(panel.locator('summary')).to_contain_text('次戦')
    panel.locator('summary').click()
    expect(panel).to_contain_text('今季の球団内成績')
    expect(panel.locator('.recent-team-games li')).to_have_count(5)
    expect(panel).to_contain_text('タイトル争い')
    for width in (320,390):
        page.set_viewport_size(dict(width=width,height=844))
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        capture(panel,pictures,f'home-team-{width}')
    panel.locator('[data-home-world="K"]').click()
    expect(page.locator('#worldMetric')).to_have_value('K',timeout=120000)
    expect(page.locator('#worldTier')).to_have_value('first')
    page.locator(f'[data-world-id="{lead["id"]}"]').click()
    expect(page.get_by_role('heading',name='一軍の奪三振の推移')).to_be_visible(timeout=120000)
    print('Team competition Chromium: dates, five actual results, title race, WORLD career trend and 320/390px')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--system',action='store_true')
    parser.add_argument('--pictures',type=Path)
    parser.add_argument('--before-root',type=Path)
    parser.add_argument('--before-save',type=Path)
    args=parser.parse_args()
    proxy=os.environ.get('HTTPS_PROXY') if args.system else None
    transport={'proxy':{'server':proxy,'bypass':'localhost,127.0.0.1'}} if proxy else {}
    root=Path(__file__).resolve().parents[1]
    with serve(root) as server,sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium' if args.system else None,
          args=['--no-sandbox','--ignore-certificate-errors'] if proxy else ['--no-sandbox'],**transport)
        page=browser.new_page(viewport={'width':390,'height':844},ignore_https_errors=bool(proxy))
        check(page,f'http://127.0.0.1:{server.server_port}/',args.pictures)
        candidate=browser.new_page(viewport={'width':390,'height':844},ignore_https_errors=bool(proxy))
        check_update6(candidate,f'http://127.0.0.1:{server.server_port}/',args.pictures)
        charts=browser.new_page(viewport={'width':390,'height':844},ignore_https_errors=bool(proxy))
        check_chart(charts,f'http://127.0.0.1:{server.server_port}/',args.pictures)
        depth=browser.new_page(viewport={'width':390,'height':844},ignore_https_errors=bool(proxy))
        check_practice_depth(depth,f'http://127.0.0.1:{server.server_port}/',args.pictures)
        team=browser.new_page(viewport={'width':390,'height':844},ignore_https_errors=bool(proxy))
        check_team_competition(team,f'http://127.0.0.1:{server.server_port}/',args.pictures)
        if args.before_root and args.before_save:
            with serve(args.before_root) as old:
                page=browser.new_page(viewport={'width':390,'height':1100},ignore_https_errors=bool(proxy))
                restore(page,f'http://127.0.0.1:{old.server_port}/',json.loads(args.before_save.read_text()))
                page.locator('#nav [data-tab="PLAYER"]').click()
                capture(page.locator('section').filter(has=page.get_by_role('heading',name='能力推移',exact=True)),
                        args.pictures,'growth-before-390')
                old.shutdown()
        browser.close()
        server.shutdown()
