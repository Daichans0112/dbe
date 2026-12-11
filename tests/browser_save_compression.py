"""Profile real Chromium migration and advance replay using save_profile.py exports."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from time import perf_counter

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


RAW_RECORD = """
async () => {
 const db = await database;
 return new Promise((resolve, reject) => {
  const r = db.transaction('saves').objectStore('saves').get('slots');
  r.onsuccess = () => {
   const item=r.result;
   resolve(item?.format ? {format:item.format, bytes:item.bytes.byteLength} : {raw:!!item});
  };
  r.onerror = () => reject(r.error);
 });
}
"""


def reload_and_verify(page, slots):
    page.reload()
    page.wait_for_function('window.startupPerformance != null', timeout=120000)
    assert page.evaluate("""async expected => {
        const actual = await readSlots();
        return Object.keys(actual).length === Object.keys(expected).length &&
            Object.entries(expected).every(([key, value]) => actual[key] === value);
    }""", slots)
    return page.evaluate('window.startupPerformance')


def measure(browser, url, backup):
    target = json.loads(backup.read_text(encoding='utf-8'))
    original = target['slots']
    state = json.loads(original['auto'])
    context = browser.new_context(viewport={'width': 390, 'height': 844})
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url)
    page.wait_for_function('window.startupPerformance != null', timeout=120000)
    raw_write = page.evaluate("""async slots => {
        const db=await database;
        const started=performance.now();
        return new Promise((resolve, reject) => {
            const t=db.transaction('saves','readwrite');
            t.oncomplete=()=>resolve(performance.now()-started);
            t.onabort=t.onerror=() => reject(t.error);
            t.objectStore('saves').put(slots,'slots');
        });
    }""", original)
    raw_boot = reload_and_verify(page, original)
    assert page.evaluate(RAW_RECORD) == {'raw': True}
    reference_next = page.evaluate("""async () => {
        await request({op:'advance',days:7});
        return request({op:'snapshot'});
    }""")
    # Keep the pre-migration raw state authoritative before the UI import.
    page.evaluate("slots => request({op:'restore',slots})", original)
    page.get_by_role('button', name='SYSTEM').click()
    page.once('dialog', lambda dialog: dialog.accept())
    started = perf_counter()
    page.locator('#restorefile').set_input_files(str(backup.resolve()))
    expect(page.locator('#status')).to_have_text('復元完了', timeout=120000)
    import_ms = 1000 * (perf_counter() - started)
    compressed_write = page.evaluate('window.lastPerformance.write')
    stored = page.evaluate(RAW_RECORD)
    assert stored['format'] == 'DBE-slots-gzip-1'
    compressed_boot = reload_and_verify(page, original)
    assert page.evaluate('[state.year,state.player.id]') == [state['next_year'], state['focus']]
    page.get_by_role('button', name='SYSTEM').click()
    with page.expect_download() as download:
        page.locator('#backup').click()
    exported = json.loads(Path(download.value.path()).read_text(encoding='utf-8'))
    assert exported == target
    assert page.evaluate("""async baseline => {
        await durableAction({op:'advance',days:7});
        return (await readSlots()).auto === baseline.auto;
    }""", reference_next)
    advance = page.evaluate('window.lastPerformance')
    assert not errors, errors
    context.close()
    return dict(years=len(state['history']), slot_bytes=len(original['auto'].encode()),
                gzip_bytes=stored['bytes'], import_ms=round(import_ms, 1),
                raw_boot_ms=round(raw_boot['total'], 1),
                raw_write_ms=round(raw_write,1),
                compressed_write_ms=round(compressed_write,1),
                seven_days_write_ms=round(advance['write'],1),
                raw_read_ms=round(raw_boot['read'], 1),
                compressed_boot_ms=round(compressed_boot['total'], 1),
                compressed_read_ms=round(compressed_boot['read'], 1),
                compressed_worker_restore_ms=round(compressed_boot['workerRestore'], 1),
                seven_days_engine_ms=round(advance['engineRoundTrip'], 1),
                seven_days_total_ms=round(advance['total'], 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('backups', type=Path, nargs='+')
    args = parser.parse_args()
    handler = partial(QuietHandler, directory=str(args.site.resolve()))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path='/usr/bin/chromium',
                                                       args=['--no-sandbox'])
                url = f'http://127.0.0.1:{server.server_port}/'
                for backup in args.backups:
                    print(json.dumps(measure(browser, url, backup)), flush=True)
                browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    main()
