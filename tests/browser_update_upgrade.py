"""Upgrade real LAB browser saves and service workers on the same origin."""
import re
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


def run(browser, candidate, legacy, legacy_build):
    modern = legacy_build != "r9"
    model_g = legacy_build.startswith("r12j-")
    served = {'directory': str(legacy)}
    build = re.search(r"const build='([^']+)'", (candidate/'engine_worker.js').read_text())[1]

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
            if modern:
                old.evaluate("async model=>await durableAction({op:'new',seed:42,role:'B',update6_model:model})", int(model_g))
                if model_g:
                    assert old.evaluate('state.career_info.model_g')
            else:
                old.locator('#seed').fill('42')
                old.locator('#start').click()
                expect(old.locator('[data-tab=HOME]')).to_be_visible(timeout=120000)
                old.wait_for_function('!busy', timeout=120000)
            old.evaluate("async()=>await durableAction({op:'save',slot:'1'})")
            slots = old.evaluate('async()=>await readSlots()')
            assert slots['auto'] and slots['1']
            prefix=f'dbe-237-{legacy_build}:'
            assert old.evaluate("async prefix=> (await caches.keys()).some(x=>x.startsWith(prefix))",prefix)

            served['directory'] = str(candidate)
            old.evaluate("async()=>{const r=await navigator.serviceWorker.ready;await r.update()}")
            old.wait_for_function("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting", timeout=120000)
            # The older page stays coherent until its last controlled tab closes.
            marker=legacy_build if modern else 'id="seed"'
            assert old.evaluate("async marker=> (await fetch('./index.html').then(r=>r.text())).includes(marker)",marker)
            old.close()

            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            boot(page, url)
            expect(page.locator('#nextMilestone')).to_be_visible(timeout=120000)
            assert page.evaluate('async()=>await readSlots()') == slots
            assert (page.evaluate('state.contracts') is not None) == modern
            if model_g:
                assert page.evaluate('state.career_info.model_g')
            assert page.evaluate("""async build=>{
              const keys=await caches.keys();
              const key=keys.find(x=>x.startsWith('dbe-237-'+build+':'));
              if(!key)return false;
              const c=await caches.open(key);
              return !!(await c.match('./engine_worker.js?build='+build)) &&
                !!(await c.match('./engine_bundle.json?build='+build));
            }""",build)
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
            # The active worker must control a completed online boot before
            # network access is removed so the runtime can enter its cache.
            page.wait_for_function('!!navigator.serviceWorker.controller')
            context.set_offline(True)
            page.reload()
            page.wait_for_function('window.startupPerformance != null', timeout=120000)
            assert page.evaluate('async()=>await readSlots()') == advanced
            context.set_offline(False)
            assert not errors, errors
            print(f'LAB {legacy_build} upgrade passed: old client, waiting worker, new assets, both slots, advance and exact offline reload', flush=True)
        finally:
            context.close()
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    candidate = Path(__file__).resolve().parents[1]
    revisions = (
        ('f8020378f5cd6c5e6dd6e51ce7152188798a71be', 'r9'),
        ('af126a2', 'r12c-model-g-dev'),
        ('14b8b94', 'r12j-update6-g-candidate'),
    )
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--no-sandbox'], executable_path=shutil.which('chromium') if '--system-chromium' in sys.argv else None)
        try:
            for revision, legacy_build in revisions:
                with TemporaryDirectory() as directory:
                    legacy=Path(directory)
                    for name in ('index.html','engine_bundle.json','engine_worker.js','persistence.js','sw.js','manifest.webmanifest'):
                        (legacy/name).write_bytes(subprocess.check_output(['git','show',f'{revision}:{name}'],cwd=candidate))
                    run(browser, candidate, legacy, legacy_build)
        finally:
            browser.close()
