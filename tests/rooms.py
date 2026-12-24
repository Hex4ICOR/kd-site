"""Exercise the rooms of knuckledown.app: the ways in and out, the moves, and the sample schedule.

Nothing leaves this computer: the database, the email list and the booking pages are played by this file.
With Python Playwright: python3 -m unittest discover -s tests -p "*.py"
"""
import mimetypes
import os
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SITE = "https://knuckledown.app/"
BOOK = "https://book.knuckledown.app/"
ROOMS = ("taster", "venues", "prices", "how", "live", "easy", "contact")
VENUES = {"today": "2026-12-09", "now": "12:00:00", "venues": [
    {"slug": slug, "name": name, "where": "", "price_pence": 1500, "session_min": 15,
     "days": [{"day": day, "start": "10:00", "end": "14:00", "open": 5, "busy": False}] if day else []}
    for slug, name, day in (("north", "Fictional <North>", "2026-12-09"), ("south", "Fictional South", "2027-01-07"), ("east", "Fictional East", None))]}
MOVES = "document.getAnimations({subtree: true}).filter(a => a.effect.getComputedTiming().iterations < Infinity)"
SAFE = "[...document.querySelectorAll('.kd-ghost')].every(g => g.inert && g.ariaHidden === 'true' && !g.id && !g.querySelector('[id]'))"
MIDDLE = "el => { const r = el.getBoundingClientRect(); return [r.left, r.top + r.height / 2]; }"


class Page(unittest.TestCase):
    size, blocked, down = {"width": 390, "height": 760}, "", False

    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = getattr(cls.playwright, os.getenv("SITE_BROWSER", "chromium")).launch()
        cls.addClassCleanup(cls.browser.close)

    def open(self, address=SITE, **options):
        self.sent, self.went, self.errors = [], [], []
        self.context = self.browser.new_context(viewport=self.size, **options)
        self.addCleanup(self.context.close)
        self.context.route("**/*", self.serve)
        self.page = self.context.new_page()
        self.page.set_default_timeout(5000)
        self.page.clock.install(time="2026-12-09T12:00:00Z")
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.addCleanup(lambda: self.assertEqual(self.errors, []))
        self.page.goto(address)

    def serve(self, route):
        url = urlsplit(route.request.url)
        if url.hostname == urlsplit(BOOK).hostname:
            self.went.append(route.request.url)
            return route.fulfill(body="<title>Booking</title>", content_type="text/html")
        if url.hostname != urlsplit(SITE).hostname:
            if route.request.method != "OPTIONS":
                self.sent.append((url.path.rsplit("/", 1)[-1], route.request.post_data_json))
            return route.fulfill(status=500 if self.down else 200, json=VENUES if "sess_venues_public" in url.path else {"ok": True},
                                 headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"})
        path = ROOT / (url.path.lstrip("/") or "index.html")
        if not path.is_file() or (self.blocked and self.blocked in url.path):
            return route.abort()
        route.fulfill(body=path.read_bytes(), content_type=mimetypes.guess_type(path)[0] or "font/woff2")

    def at(self):
        return self.page.evaluate("document.querySelector('main').dataset.at")

    def assert_in(self, room):
        self.assertEqual(self.at(), room)
        self.assertEqual(urlsplit(self.page.url).fragment, "" if room == "start" else room)
        top = self.page.evaluate("id => { const el = document.getElementById(id), r = el.getBoundingClientRect(); return r.top - parseFloat(getComputedStyle(el).scrollMarginTop || 0); }", room)
        end = self.page.evaluate("scrollY + innerHeight >= document.documentElement.scrollHeight - 1")
        self.assertTrue(abs(top) < 2 or (room == "start" and top > 0) or (end and top > 0), (room, top))

    def assert_all_clear(self):
        self.page.wait_for_function(f"() => !{MOVES}.some(a => a.playState === 'running')")
        self.assertEqual(self.page.locator(".kd-ghost").count(), 0)


class Files(unittest.TestCase):
    def test_every_page_asks_for_the_files_it_was_tested_with(self):
        import stamp
        self.assertEqual([page.name for page in stamp.pages(ROOT) if stamp.stamped(page) != page.read_text(encoding="utf-8")], [], "run python3 stamp.py")

    def test_the_company_is_named_the_way_the_law_asks(self):
        footer = re.search(r"<footer>(.*)</footer>", (ROOT / "index.html").read_text(encoding="utf-8").replace("&nbsp;", " "))[1]
        for part in ("Kenn Mann Massage and Bodywork Limited", "Registered in Scotland, number SC854327", "Registered office: 4th Floor", "G2 4HG"):
            self.assertIn(part, footer)


class Rooms(Page):
    def test_every_way_in_opens_its_room_and_every_way_out_leads_back(self):
        self.open()
        self.page.evaluate("addEventListener('click', () => { window.here = scrollY; }, true)")
        for room in ROOMS:
            way_in = self.page.locator(f"#start a[href='#{room}']")
            way_in.click()
            here = self.page.evaluate("here")
            self.assert_in(room)
            expect(self.page.locator(f"#{room}")).to_be_focused()
            self.page.click("#home") if room in ("prices", "live") else self.page.go_back()
            self.page.wait_for_function("document.querySelector('main').dataset.at === 'start'")
            self.assertEqual(self.page.evaluate("[scrollY, location.hash]"), [here, ""])
            expect(way_in).to_be_focused()
            expect(self.page.locator("#home")).to_be_hidden()
        self.page.go_forward()
        self.page.wait_for_function("document.querySelector('main').dataset.at === 'contact'")
        self.assert_in("contact")
        self.assert_all_clear()

    def test_words_travel_from_the_row_into_the_room_and_home_again(self):
        self.open()
        for room in ROOMS:
            for start, press, lands in ((f"#start [data-fly='{room}']", f"#start a[href='#{room}']", f"#{room} [data-fly='{room}']"),
                                        (f"#{room} [data-fly='{room}']", "#home", f"#start [data-fly='{room}']")):
                here = self.page.locator(start).evaluate(MIDDLE)
                self.page.evaluate("s => document.querySelector(s).click()", press)
                self.page.wait_for_function(f"() => {MOVES}.length")
                self.page.evaluate(f"{MOVES}.forEach(a => {{ a.pause(); a.currentTime = 0; }})")
                self.assertTrue(self.page.evaluate(SAFE))
                there = self.page.locator(lands).evaluate(MIDDLE)
                self.assertTrue(all(abs(a - b) < 1.5 for a, b in zip(here, there)), (press, here, there))
                self.page.evaluate(f"{MOVES}.forEach(a => a.play())")
                self.assert_all_clear()

    def test_a_link_to_one_room_opens_there_and_scrolling_says_where_you_are(self):
        self.open(SITE + "#taster")
        self.page.wait_for_function("document.querySelector('main').dataset.at === 'taster'")
        self.assert_in("taster")
        self.page.click("#home")
        self.assert_in("start")
        self.page.evaluate("document.getElementById('prices').scrollIntoView()")
        self.page.wait_for_function("document.querySelector('main').dataset.at === 'prices'")
        expect(self.page.locator("#home")).to_be_visible()
        self.page.wait_for_function("history.state.y > 0")
        self.page.reload()
        self.page.wait_for_function("document.querySelector('main').dataset.at === 'prices'")

    def test_the_sample_schedule_moves_everyone_up_and_starts_again(self):
        self.open(SITE + "#live")
        who = lambda: [text.strip() for text in self.page.locator("#rows .seat").all_inner_texts()]
        self.assertEqual([re.sub(r"\s+", " ", x) for x in who()], ["NOW 11:00 RB", "NEXT 11:20 MK", "THEN 12:00 JD"])
        self.page.click("#free [data-t='11:40']")
        self.assertIn("YOU", who()[2])
        self.assertEqual(self.page.locator("#free [data-t='11:40']").count(), 0)
        for name in ("MK", "YOU", "JD", "AS"):
            self.page.click("#finish")
            self.assertIn(name, who()[0])
        self.page.click("#finish")
        self.assertIn("All done", who()[0])
        self.page.click("#finish")
        self.assertIn("RB", who()[0])
        self.assert_all_clear()


if __name__ == "__main__":
    unittest.main()
