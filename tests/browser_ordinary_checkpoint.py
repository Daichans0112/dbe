"""Review the six-year ordinary batter and a natural retirement in his world."""
import argparse
import json
import shutil
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def restore(page, payload):
    if page.locator('[data-tab=SYSTEM]').count():
        page.locator('[data-tab=SYSTEM]').click()
    page.once('dialog', lambda dialog: dialog.accept())
    page.locator('#restorefile').set_input_files({
        'name': 'ordinary.json', 'mimeType': 'application/json', 'buffer': json.dumps(payload).encode(),
    })
    expect(page.locator('#nav [data-tab=HOME]')).to_have_class('active', timeout=120000)
    expect(page.locator('#status')).to_have_text('復元完了', timeout=120000)


def review(page, payload):
    state = json.loads(payload['slots']['auto'])
    assert (state['seed'], state['focus']) == (42, 391)
    assert len(state['history']) >= 6
    state['notifications'] = []
    restore(page, {'format': 'DBE-slots-1', 'slots': {'auto': json.dumps(state)}})
    page.locator('[data-tab=RECORDS]').click()
    timeline = page.locator('section').filter(has=page.get_by_role('heading', name='キャリア年表'))
    timeline.get_by_text('2028年', exact=True).click()
    expect(timeline.get_by_text('一軍・二軍とも出場記録なし')).to_be_visible()
    drought = timeline.locator('details[open]').filter(has_text='2028年')
    expect(drought.get_by_text('戦力外通告', exact=True)).to_be_visible()
    moves = [event for event in state['events'] if event.get('event') == 'roster_move']
    if moves:
        assert [(event['day'], event['league']) for event in moves[:3]] == [(71, 'first'), (99, 'farm'), (113, 'first')]
        expect(timeline.get_by_text('第99日 · 二軍降格')).to_be_visible()
    page.locator('[data-tab=MUSEUM]').click()
    page.locator('#saveExhibit').click(timeout=120000)
    page.wait_for_function('!busy', timeout=120000)
    exhibits = page.evaluate('async()=>await readExhibits()')
    assert len(exhibits) == 1 and exhibits[0]['records']['2029:farm']['G'] == 86
    if moves:
        assert [moment['event'] for moment in exhibits[0]['moments']
                if moment['event']['event'] == 'roster_move'] == moves

    # View a documented NPC retirement through the protagonist UI in a separate fixture.
    retired = next(p for p in state['players'] if p['id'] == 625)
    assert retired['league'] == 'retired' and retired['ability']['traits']['potential'] == 'normal'
    assert any(e.get('id') == retired['id'] and e['event'] in ('voluntary_retire', 'no_offer_retire') for e in state['events'])
    state['focus'] = retired['id']
    state.pop('career_instance', None)
    restore(page, {'format': 'DBE-slots-1', 'slots': {'auto': json.dumps(state)}})
    panel = page.locator('#retirementSummary')
    expect(panel.get_by_role('heading', name='現役引退')).to_be_visible()
    expect(page.get_by_role('button', name='シーズン終了')).to_have_count(0)
    panel.get_by_role('button', name='博物館で振り返る').click()
    page.locator('#saveExhibit').click(timeout=120000)
    page.wait_for_function('!busy', timeout=120000)
    exhibits = page.evaluate('async()=>await readExhibits()')
    assert len(exhibits) == 2 and exhibits[-1]['league'] == 'retired'
    before = page.evaluate('async()=>await readSlots()')
    page.reload()
    page.wait_for_function('window.startupPerformance != null', timeout=120000)
    expect(page.locator('#retirementSummary')).to_be_visible()
    assert page.evaluate('async()=>await readSlots()') == before
    assert page.evaluate('async()=>await readExhibits()') == exhibits
    print('Ordinary checkpoint WT passed: season without appearances, release, retirement, two exhibits and exact reload', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backup', type=Path)
    parser.add_argument('--system-chromium', action='store_true')
    args = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler) as server, sync_playwright() as p:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        browser = p.chromium.launch(args=['--no-sandbox'], executable_path=shutil.which('chromium') if args.system_chromium else None)
        try:
            page = browser.new_page(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.wait_for_function('window.startupPerformance != null', timeout=120000)
            review(page, json.loads(args.backup.read_text()))
            assert not errors, errors
        finally:
            browser.close()
            server.shutdown()
            thread.join()
