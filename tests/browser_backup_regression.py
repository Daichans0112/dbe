"""Check rarity evidence and optional long-career backup in real Chromium."""
import argparse
import functools
import json
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import perf_counter

from browser_release_walkthrough import goto_tab
from playwright.sync_api import expect, sync_playwright

from browser_smoke import QuietHandler


def exercise(page, url, seed, role):
    page.goto(url)
    expect(page.get_by_role('button', name='キャリア開始')).to_be_visible(timeout=65000)
    page.locator('#seed').fill(str(seed))
    page.locator('#role').select_option(role)
    page.get_by_role('button', name='キャリア開始').click()
    notice = page.locator('#notificationDialog')
    evidence = notice.locator('p').filter(has_text='参考監査で')
    expect(evidence.first).to_be_visible(timeout=65000)
    before = evidence.all_text_contents()
    notice.get_by_role('button', name='確認して閉じる').click()
    expect(notice).to_have_count(0, timeout=65000)
    page.reload()
    nav = page.locator('#nav')
    expect(nav.locator('[data-tab=MORE], [data-tab=MUSEUM]')).to_be_visible(timeout=65000)
    goto_tab(page,'MUSEUM')
    page.get_by_text('キャリアの記録（1件）').click()
    restored = page.locator('#content p').filter(has_text='参考監査で').all_text_contents()
    assert restored == before
    return before


def check_backup(page, path):
    target = json.loads(json.loads(path.read_text())['slots']['auto'])
    goto_tab(page,'SYSTEM')
    page.once('dialog', lambda dialog: dialog.accept())
    started = perf_counter()
    page.locator('#restorefile').set_input_files(str(path.resolve()))
    expect(page.locator('#status')).to_have_text('復元完了', timeout=120000)
    import_ms = round((perf_counter()-started)*1000)
    page.reload()
    page.wait_for_function('window.startupPerformance != null', timeout=120000)
    timings = page.evaluate('window.startupPerformance')
    assert page.evaluate('[state.year, state.player.id]') == [target['next_year'], target['focus']]
    restored = page.evaluate("async () => JSON.parse((await readSlots()).auto)")
    assert restored == target
    roster = (target.get('offseason', {}).get('result') or target.get('partial') or target)['players']
    return dict(seasons=len(target['history']), players=len(roster),
                file_bytes=path.stat().st_size, import_wall_ms=import_ms,
                reload_total_ms=round(timings['total']),
                reload_worker_restore_ms=round(timings['workerRestore']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--role', choices=('B','P'), required=True)
    parser.add_argument('--backup', type=Path)
    args = parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    handler=functools.partial(QuietHandler,directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
                page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                evidence=exercise(page,f'http://127.0.0.1:{server.server_port}/',args.seed,args.role)
                data=dict(rarity=evidence)
                if args.backup:
                    data['backup']=check_backup(page,args.backup)
                assert not errors,errors
                print(json.dumps(data,ensure_ascii=False))
                browser.close()
        finally:
            server.shutdown()


if __name__=='__main__':
    main()
