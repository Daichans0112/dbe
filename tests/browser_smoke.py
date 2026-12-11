"""Headless Chromium smoke against the real DBE worker and Service Worker.

Requires Playwright, system Chromium, and network access to the pinned CDN.
Example: python tests/browser_smoke.py --repo . --width 390
"""

import argparse
import functools
import json
import subprocess
import tempfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def exercise(page, url, expect_cumulative, expect_recruitment, expect_lineage, expect_information):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url, wait_until="domcontentloaded")
    start = page.get_by_role("button", name="キャリア開始")
    expect(start).to_be_visible(timeout=65000)
    page.wait_for_function("window.startupPerformance != null")
    startup = page.evaluate("window.startupPerformance")
    start.click()

    page.wait_for_function("state?.ready", timeout=65000)
    notification = page.locator("#notificationDialog")
    if expect_recruitment:
        expect(notification.get_by_role("heading", name="プロ入り", exact=True)).to_be_visible(timeout=65000)
    if notification.is_visible():
        notification.get_by_role("button", name="確認して閉じる").click()
        expect(notification).to_have_count(0, timeout=65000)

    nav = page.locator("#nav")
    rest = page.get_by_role("button", name="3日休む")
    expect(rest).to_be_visible(timeout=65000)
    for tab, heading in (
        ("PLAYER", "能力・プロフィール"),
        ("RECORDS", "年度別成績"),
        ("WORLD", "選手名鑑"),
        ("MUSEUM", "球界博物館"),
        ("EVENTS", "キャリアの転機"),
        ("SYSTEM", "セーブ管理"),
        ("HOME", "日程進行" if expect_information else "日程を進める"),
    ):
        button = nav.get_by_role("button", name=tab, exact=True)
        button.click(timeout=15000)
        # Check intersection with the viewport, not just CSS visibility.
        box = button.bounding_box()
        assert box and box["x"] >= -1 and box["x"] + box["width"] <= page.viewport_size["width"] + 1, (tab, box)
        if tab == 'HOME':
            heading='日程進行' if page.locator('#homeProgress').count() else '日程を進める'
        expect(page.get_by_role("heading", name=heading, exact=True).first).to_be_visible(timeout=15000)
        page.wait_for_function("!busy")
        if expect_information and tab == "PLAYER":
            for section in ("能力推移", "練習効果", "チーム内競争"):
                expect(page.get_by_role("heading", name=section, exact=True)).to_be_visible()
        if expect_information and tab == "RECORDS":
            expect(page.get_by_role("heading", name="キャリア目標", exact=True)).to_be_visible()
        if expect_information and tab == "MUSEUM":
            timeline = page.get_by_text("キャリアの記録（1件）", exact=True)
            timeline.click(timeout=15000)
            expect(page.get_by_role("heading", name="プロ入り", exact=True)).to_be_visible()

    expect(page.locator("progress").first).to_be_visible()
    expect(page.get_by_text("怪我リスクの目安", exact=False)).to_be_visible()
    if expect_cumulative:
        expect(page.get_by_text("回以内に1回以上負傷する目安", exact=False)).to_be_visible()
    if page.locator('#homePreparation:not([open]) > summary').count():
        page.locator('#homePreparation > summary').click()
    rest.click()
    expect(page.get_by_text("自主休養中", exact=False).first).to_contain_text("3日" if page.locator("#homePreparation").count() else "復帰まで 3 日")
    expect(page.get_by_text("怪我リスクの目安", exact=False)).to_have_count(0)

    page.reload(wait_until="domcontentloaded")
    expect(page.get_by_text("自主休養中", exact=False).first).to_contain_text("3日" if page.locator("#homePreparation").count() else "復帰まで 3 日", timeout=65000)
    page.wait_for_function("window.startupPerformance != null")
    restart = page.evaluate("window.startupPerformance")
    page.get_by_role("button", name="翌日").click()
    try:
        expect(page.get_by_text("自主休養中", exact=False).first).to_contain_text("2日" if page.locator("#homePreparation").count() else "復帰まで 2 日", timeout=65000)
    except AssertionError as error:
        raise AssertionError(page.locator("#status").text_content()) from error
    if page.locator('#homePreparation:not([open]) > summary').count():
        page.locator('#homePreparation > summary').click()
    page.get_by_role("button", name="自主休養を終了").click()
    expect(page.get_by_text("怪我リスクの目安", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="自主休養を終了")).to_have_count(0)

    if expect_cumulative:
        backup = page.evaluate("""async ([withLineage, withInformation]) => {
            const slots = await readSlots();
            const career = JSON.parse(slots.auto);
            const roster = (career.partial || career).players;
            const player = roster.find(p => p.id === career.focus);
            player.fatigue = 30;
            player.injured_until = career.partial.day + 4;
            player.rest_until = career.partial.day + 2;
            if (withLineage) {
                const technique = {id:"smoke-lineage", name:"極致・広角打法", role:player.role, legendary:true,
                    inventor:player.id, inventor_name:"Smoke Test", day:0, skill:0,
                    power:1.5, effects:{"0":1.5}, difficulty:2};
                player.ability.technologies = [technique];
                player.ability.technology_history = [{event:"invent", day:0, technology:technique}];
            }
            if (withLineage && withInformation) {
                const archived = {id:"smoke-archived", name:"復活研究テスト", inventor:player.id,
                    day:0, skill:1, power:1.5, effects:{"1":1.5}, difficulty:1};
                player.ability.skill[1] = 80;
                player.ability.latent = {learning:80, adaptation:80, innovation:80};
                player.ability.technology_history.push({event:"predecessor", day:1, technology:archived});
            }
            slots.auto = JSON.stringify(career);
            return JSON.stringify({format:"DBE-slots-1", slots});
        }""", [expect_lineage, expect_information])
        nav.get_by_role("button", name="SYSTEM").click()
        page.once("dialog", lambda prompt: prompt.accept())
        page.locator("#restorefile").set_input_files({
            "name": "injured.json", "mimeType": "application/json", "buffer": backup.encode(),
        })
        expect(page.get_by_text("強制療養中", exact=False)).to_contain_text("復帰まで 4 日", timeout=65000)
        expect(page.get_by_text("危険域", exact=False)).to_be_visible()
        expect(page.get_by_text("以下まで約", exact=False)).to_be_visible()
        expect(page.get_by_text("怪我リスクの目安", exact=False)).to_have_count(0)
        if expect_lineage:
            nav.get_by_role("button", name="PLAYER").click()
            disclosure = page.locator("details[data-lineage-id='smoke-lineage']").first
            disclosure.get_by_text("技術系譜と普及").click()
            expect(disclosure).to_contain_text("現役保有あり", timeout=65000)
            expect(disclosure).to_contain_text("確認済み保有者 1人")
            if expect_information:
                revival = page.locator("details[data-revival]")
                revival.get_by_text("失われた技術の復活研究").click()
                expect(revival.get_by_role("combobox", name="研究対象")).to_have_value("smoke-archived", timeout=65000)
                revival.get_by_role("button", name="復活研究を始める").click()
                page.wait_for_function("state.season_training === 'revival' && !busy", timeout=65000)
                revival.get_by_text("失われた技術の復活研究").click()
                expect(revival.get_by_role("button", name="研究中")).to_be_disabled(timeout=65000)
    assert not errors, errors
    assert startup["total"] > 0 and restart["total"] > 0
    return startup, restart


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--revision", help="Serve the six app files at this committed revision")
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    parser.add_argument("--width", type=int, action="append", default=[])
    parser.add_argument("--expect-cumulative", action="store_true")
    parser.add_argument("--expect-recruitment", action="store_true")
    parser.add_argument("--expect-lineage", action="store_true")
    parser.add_argument("--expect-information", action="store_true")
    args = parser.parse_args()
    if args.expect_lineage and not args.expect_cumulative:
        parser.error("--expect-lineage requires --expect-cumulative for the backup fixture")
    if args.revision:
        app_files = ("index.html", "persistence.js", "engine_worker.js", "engine_bundle.json",
                     "manifest.webmanifest", "sw.js")
        with tempfile.TemporaryDirectory(prefix="dbe-browser-") as directory:
            for name in app_files:
                (Path(directory) / name).write_bytes(subprocess.check_output(
                    ["git", "-C", str(args.repo.resolve()), "show", f"{args.revision}:{name}"]
                ))
            run(args, Path(directory))
    else:
        run(args, args.repo.resolve())


def run(args, site):
    widths = args.width or [390]
    handler = functools.partial(QuietHandler, directory=str(site))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
                for width in widths:
                    page = browser.new_page(viewport={"width": width, "height": 844}, is_mobile=True, has_touch=True)
                    url = "http://127.0.0.1:" + str(server.server_port)
                    startup, restart = exercise(page, url, args.expect_cumulative,
                                                args.expect_recruitment, args.expect_lineage, args.expect_information)
                    print(json.dumps({"width": width, "navigation_tabs": 7, "startup_ms": startup,
                                      "restart_ms": restart, "health_persistence": "PASS"}, ensure_ascii=False))
                    page.close()
                browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
