"""Mobile presentation and reload of a committed real-game comeback notice."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_career_feedback import capture, restore, serve
from browser_release_walkthrough import acknowledge, goto_tab
from career_reentry_regression import run as reentry_fixture


def verify(page, url, sample, pictures):
    restore(page, url, sample.state)
    dialog = page.locator('#notificationDialog')
    expect(dialog).to_contain_text('公式戦に復帰', timeout=120000)
    evidence = next(e for e in sample.state['events'] if e['event']=='match_competitive_return')
    current_count = page.evaluate("""()=>state.events.filter(e=>e.event==='match_competitive_return').length""")
    assert current_count == 1
    capture(dialog, pictures, 'competitive-return-390')
    for width in (320, 390):
        page.set_viewport_size(dict(width=width, height=844))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert dialog.evaluate('e=>e.getBoundingClientRect().width<=innerWidth')
    page.reload()
    expect(dialog).to_contain_text('公式戦に復帰', timeout=120000)
    acknowledge(page)
    goto_tab(page, 'RECORDS')
    timeline = page.locator('section').filter(has=page.get_by_role('heading', name='キャリア年表'))
    expect(timeline.get_by_text('公式戦に復帰', exact=False)).to_have_count(1)
    expect(timeline).to_contain_text('再契約')
    capture(timeline.get_by_text('公式戦に復帰', exact=False), pictures, 'competitive-return-timeline-390')
    page.reload()
    page.wait_for_function('window.startupPerformance != null', timeout=120000)
    assert not dialog.count()
    assert page.evaluate("""()=>state.events.filter(e=>e.event==='match_competitive_return').length""") == 1
    assert page.evaluate("""()=>state.events.find(e=>e.event==='match_competitive_return').day""") == evidence['day']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--system-chromium', action='store_true')
    args = parser.parse_args()
    with redirect_stdout(StringIO()):
        sample = reentry_fixture(3)
    proxy = os.environ.get('HTTPS_PROXY') if args.system_chromium else None
    transport = {'proxy': {'server':proxy, 'bypass':'localhost,127.0.0.1'}} if proxy else {}
    with serve(Path(__file__).resolve().parents[1]) as server, sync_playwright() as p:
        flags = ['--no-sandbox','--ignore-certificate-errors'] if proxy else ['--no-sandbox']
        browser = p.chromium.launch(args=flags, **transport,
                                    executable_path=shutil.which('chromium') if args.system_chromium else None)
        page = browser.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        verify(page, f'http://127.0.0.1:{server.server_port}/', sample, args.screenshots)
        assert not errors, errors
        browser.close()
        server.shutdown()
    print('Competitive return Chromium: 320/390 px, committed notice, date, timeline deduplication and reload')
