"""Upgrade a real LAB r9 browser save and service worker on the same origin."""
import shutil
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def boot(page, url):
    page.goto(url)
    page.wait_for_function('window.startupPerformance != null', timeout=120000)


def run(browser, candidate, legacy):
    served = {'directory': str(legacy)}

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args):
            super().__init__(*args, directory=served['directory'])

        def send_head(self):
            # A directory switch is a new release, regardless of local file mtimes.
            if 'If-Modified-Since' in self.headers:
                del self.headers['If-Modified-Since']
            return super().send_head()

    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f'http://127.0.0.1:{server.server_port}/'
        context = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        errors = []
        try:
            old = context.new_page()
            old.on('pageerror', lambda e: errors.append(str(e)))
            boot(old, url)
            old.locator('#seed').fill('42')
            old.locator('#start').click()
            expect(old.locator('[data-tab=HOME]')).to_be_visible(timeout=120000)
            old.wait_for_function('!busy', timeout=120000)
            old.evaluate("async()=>await durableAction({op:'save',slot:'1'})")
            slots = old.evaluate('async()=>await readSlots()')
            assert slots['auto'] and slots['1']
            assert old.evaluate("async()=> (await caches.keys()).some(x=>x.startsWith('dbe-237-r9:'))")

            served['directory'] = str(candidate)
            old.evaluate("async()=>{const r=await navigator.serviceWorker.ready;await r.update()}")
            old.wait_for_function("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting", timeout=120000)
            # The older page stays coherent until its last controlled tab closes.
            assert old.evaluate("async()=> (await fetch('./index.html').then(r=>r.text())).includes('id=\"seed\"')")
            old.close()

            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            boot(page, url)
            expect(page.locator('#nextMilestone')).to_be_visible(timeout=120000)
            assert page.evaluate('async()=>await readSlots()') == slots
            assert page.evaluate('state.contracts') is None
            assert page.evaluate("""async()=>{
              const keys=await caches.keys();
              const key=keys.find(x=>x.startsWith('dbe-237-r12c-career-flow-dev:'));
              const c=await caches.open(key);
              return !!(await c.match('./engine_worker.js?build=r12c-career-flow-dev')) &&
                !!(await c.match('./engine_bundle.json?build=r12c-career-flow-dev'));
            }""")
            if page.locator('#notificationDialog').count():
                page.locator('#notificationDialog').get_by_role('button',name='確認して閉じる').click()
                page.wait_for_function('!busy', timeout=120000)
            page.get_by_role('button', name='1週間', exact=True).click()
            page.wait_for_function('state.day>=7 && !busy', timeout=120000)
            advanced = page.evaluate('async()=>await readSlots()')
            assert advanced['auto'] != slots['auto'] and advanced['1'] == slots['1']
            page.reload()
            page.wait_for_function('window.startupPerformance != null', timeout=120000)
            assert page.evaluate('async()=>await readSlots()') == advanced
            context.set_offline(True)
            page.reload()
            page.wait_for_function('window.startupPerformance != null', timeout=120000)
            assert page.evaluate('async()=>await readSlots()') == advanced
            context.set_offline(False)
            assert not errors, errors
            print('LAB r9 upgrade passed: old client, waiting worker, new assets, both slots, advance and exact offline reload', flush=True)
        finally:
            context.close()
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    candidate = Path(__file__).resolve().parents[1]
    revision = 'f8020378f5cd6c5e6dd6e51ce7152188798a71be'
    with TemporaryDirectory() as directory, sync_playwright() as p:
        legacy = Path(directory)
        for name in ('index.html', 'engine_bundle.json', 'engine_worker.js', 'persistence.js', 'sw.js', 'manifest.webmanifest'):
            (legacy/name).write_bytes(subprocess.check_output(['git', 'show', f'{revision}:{name}'], cwd=candidate))
        browser = p.chromium.launch(args=['--no-sandbox'], executable_path=shutil.which('chromium') if '--system-chromium' in sys.argv else None)
        run(browser, candidate, legacy)
        browser.close()
