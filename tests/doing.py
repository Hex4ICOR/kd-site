"""Exercise what people do on knuckledown.app: pick a venue, give an office postcode, ask for an email, save our details."""
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

import rooms

expect, SITE, BOOK = rooms.expect, rooms.SITE, rooms.BOOK


class Doing(rooms.Page):
    def leaves_for(self, address):
        self.page.wait_for_url(re.compile("^" + re.escape(BOOK)))
        self.assertEqual(self.page.url, address)

    def told(self, button):
        """The file a button hands over."""
        with self.page.expect_download() as it:
            self.page.click(button)
        return it.value.suggested_filename, Path(it.value.path()).read_bytes().decode()

    def test_the_venues_come_from_the_list_and_one_opens_its_own_page(self):
        self.open()
        expect(self.page.locator("#next")).to_have_text("Today, Fictional <North>")
        self.page.click("#start a[href='#venues']")
        expect(self.page.locator("#places .place b")).to_have_text(["Fictional <North>", "Fictional South", "Fictional East"])
        self.assertEqual(self.page.locator("#places a").count(), 2)                     # one with no days cannot be opened
        expect(self.page.locator("#places-msg")).to_be_hidden()
        self.page.click("[data-v=north]")
        expect(self.page.locator("#door h1")).to_have_text("Chair massage at Fictional <North>")
        expect(self.page.locator("main")).to_be_hidden()
        self.leaves_for(BOOK + "?v=north#Fictional%20%3CNorth%3E")
        self.page.go_back()
        self.page.wait_for_function("document.querySelector('main').dataset.at === 'venues'")
        expect(self.page.locator("main")).to_be_visible()
        expect(self.page.locator("#door")).to_be_hidden()
        self.assertEqual({what for what, _ in self.sent}, {"sess_venues_public"})       # looking around sends nothing about the visitor
        self.assertTrue(all(body == {} for _, body in self.sent))

    def test_a_list_that_does_not_load_leaves_a_plain_link(self):
        type(self).down = True
        self.addCleanup(setattr, type(self), "down", False)
        self.open(SITE + "#venues")
        expect(self.page.locator("#next")).to_have_text("Pick your venue, then a time")
        self.page.click("#all-venues")
        self.leaves_for(BOOK)

    def test_an_office_postcode_opens_the_taster_page(self):
        self.open()
        self.page.click("#start a[href='#taster']")
        self.page.fill("#pc", "paisley")
        self.page.click("#office .go")
        expect(self.page.locator("#pc-msg")).to_have_text("Type the full postcode, like G2 1AL.")
        expect(self.page.locator("#pc")).to_be_focused()
        self.page.fill("#pc", " pa1-1aa")
        self.page.press("#pc", "Enter")
        expect(self.page.locator("#door [data-fly=at]")).to_have_text("PA1 1AA")
        self.leaves_for(BOOK + "taster#PA1%201AA")
        self.assertNotIn("PA1", str(self.sent))

    def test_a_visitor_can_call_it_off_while_the_next_page_is_coming(self):
        self.open(SITE + "#taster", reduced_motion="no-preference")
        for back in ("#home", None):
            self.page.fill("#pc", "PA1 1AA")
            self.page.evaluate("""back => { document.querySelector('#office .go').click(); back ? document.querySelector(back).click() : history.back(); }""", back)
            if back:
                expect(self.page.locator("#home")).to_have_text("Back to start")
                expect(self.page.locator("main")).to_be_visible()
                self.page.wait_for_timeout(500)
                self.assertEqual(self.went, [])
                self.assertEqual(self.at(), "taster")
                self.page.evaluate("history.pushState({ deep: 1 }, '', '#taster')")
        expect(self.page.locator("main")).to_be_visible()
        self.page.wait_for_timeout(500)
        self.assertEqual(self.went, [])

    def test_an_email_address_goes_only_with_the_box_ticked(self):
        self.open(SITE + "#taster")
        self.page.click("#write")
        expect(self.page.locator("#mail")).to_be_focused()
        for email, tick, says in (("sam", True, "Check the email address."), ("sam@example.com", False, "Tick the box so we can email you.")):
            self.page.fill("#mail", email)
            self.page.set_checked("#mail-on", tick)
            self.page.click("#follow .go")
            expect(self.page.locator("#mail-msg")).to_have_text(says)
        self.assertNotIn("snn-signup", dict(self.sent))
        self.page.check("#mail-on")
        type(self).down = True
        self.page.click("#follow .go")
        expect(self.page.locator("#mail-msg")).to_contain_text("That did not save.")
        type(self).down = False
        self.page.click("#follow .go")
        expect(self.page.locator("#sent")).to_have_text("Thanks. We will write to sam@example.com.")
        body = dict(self.sent)["snn-signup"]
        self.assertEqual({**body, "consent_text": ""}, {"email": "sam@example.com", "consent": True, "consent_text": "", "source": "knuckledown.app/#taster", "page_ref": ""})
        self.assertEqual(body["consent_text"], " ".join(self.page.locator(".offer").text_content().split()))
        self.assertIn("Kenn Mann Massage and Bodywork Limited", body["consent_text"])
        self.assertLess(len(body["consent_text"]), 1000)

    def test_the_reminder_and_the_contact_card(self):
        self.open(SITE + "#taster")
        expect(self.page.locator("#remind")).to_have_text("Remind me tomorrow")
        name, text = self.told("#remind")
        self.assertEqual(name, "knuckledown-20261210-1000.ics")
        self.assertIn("SUMMARY:Book the free KnuckleDown taster", text)
        self.assertIn(BOOK + "taster", text)
        name, text = self.told("#keep")
        self.assertEqual(name, "KnuckleDown.vcf")
        self.assertIn("EMAIL;TYPE=WORK:info@knuckledown.app", text)

    def test_a_business_sees_what_its_rate_buys(self):
        self.open()
        expect(self.page.locator("#start a[href='#prices'] .note")).to_have_text("A bespoke visit, dedicated to your team")
        self.page.click("#start a[href='#prices']")
        expect(self.page.locator("#prices h2")).to_have_text("A bespoke visit, dedicated to your team.")
        expect(self.page.locator("#prices .tile .who")).to_have_text(["£100 an hour", "£200 an hour", "£150 an hour"])
        expect(self.page.locator("#prices .gets h3")).to_have_text(["Only your team", "Planned around your day", "We bring everything", "Your own live schedule", "Qualified and insured", "Larger teams covered"])
        expect(self.page.locator("#prices .gets")).to_contain_text("You get the certificates before every visit.")

    def test_our_pages_elsewhere_are_plain_links_that_load_nothing_here(self):
        self.open(SITE + "#contact")
        self.assertLessEqual(self.page.locator("#contact").bounding_box()["height"], self.size["height"] - 78)       # all of it on one screen
        for name, address in (("Google", "https://g.page/r/CTgivibqYDxCEBM"), ("Facebook", "https://www.facebook.com/knuckledownglasgow"),
                              ("Instagram", "https://www.instagram.com/knuckledownglasgow/")):
            self.assertLessEqual({what for what, _ in self.sent}, {"sess_venues_public"})
            self.page.get_by_role("link", name=name, exact=True).click()
            self.page.wait_for_url(address)
            self.page.go_back()
            self.page.wait_for_function("document.querySelector('main').dataset.at === 'contact'")
            self.assert_in("contact")
            self.sent.clear()

    # ---- without the extras ----

    def test_everything_is_instant_with_reduce_motion_or_no_motion_files(self):
        for blocked, options in (("", {"reduced_motion": "reduce"}), ("/motion/", {})):
            type(self).blocked = blocked
            self.addCleanup(setattr, type(self), "blocked", "")
            self.open(**options)
            self.page.evaluate("document.querySelector(\"#start a[href='#taster']\").click()")
            self.assertEqual(self.page.evaluate(f"[{rooms.MOVES}.length, document.querySelectorAll('.kd-ghost').length]"), [0, 0])
            self.assert_in("taster")
            self.page.fill("#pc", "PA1 1AA")
            self.page.click("#office .go")
            self.leaves_for(BOOK + "taster#PA1%201AA")

    def test_without_scripts_every_part_shows_and_every_link_leads_on(self):
        self.open(java_script_enabled=False)
        for room in rooms.ROOMS:
            self.page.goto(SITE + "#" + room)
            expect(self.page.locator(f"#{room} h2")).to_be_in_viewport()
        for button in ("#remind", "#write", "#keep", "#finish", "#home", "#follow", "#door"):
            expect(self.page.locator(button)).to_be_hidden()                            # nothing dead to press
        self.page.goto(SITE + "#taster")
        self.page.click("#office .go")
        self.leaves_for(BOOK + "taster?")

    def test_every_width_fits_and_every_button_is_big_enough(self):
        self.venues = {**rooms.VENUES, "venues": [{**v, "name": v["name"] + ", Long Example Street"} for v in rooms.VENUES["venues"]]}       # as long as a real one
        small = "[...document.querySelectorAll('a, button, input:not([type=checkbox])')].filter(e => e.offsetParent).map(e => [e, e.getBoundingClientRect()]).filter(([e, r]) => r.height < 43.5 && !e.closest('p')).map(([e]) => e.outerHTML.slice(0, 90))"
        press = "([what, times]) => { for (let i = 0; i < times; i++) document.querySelector(what).click(); }"
        self.open(reduced_motion="reduce")
        expect(self.page.locator("#places a").first).to_be_attached()
        for width, height in ((320, 553), (344, 740), (360, 640), (375, 667), (390, 760), (430, 740), (560, 800), (760, 1000), (820, 1180), (1180, 820), (1440, 789)):
            self.page.set_viewport_size({"width": width, "height": height})
            for what, times in (("#home", 1), ("#start a[href='#live']", 1), ("#free button", 1), ("#finish", 2), ("#finish", 3), ("#finish", 1), ("#write", 1), ("#office .go", 1), ("#follow .go", 1), ("#write", 1)):
                self.page.evaluate(press, [what, times])
                self.assertEqual(self.page.evaluate(rooms.LOOSE), [], (width, what))
                self.assertLessEqual(max(self.page.evaluate(rooms.EDGES)), 1, (width, what))
            self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth"), width)
            self.assertEqual(self.page.evaluate(small), [], width)

    def test_the_first_picture_of_the_next_page_fits_a_small_phone(self):
        self.size = {"width": 320, "height": 553}
        self.venues = {**rooms.VENUES, "venues": [{**rooms.VENUES["venues"][0], "name": "Fictional Offices, Long Example Street"}]}
        for way in ("[data-v=north]", "#office .go"):
            self.open(reduced_motion="reduce")
            expect(self.page.locator("#places a").first).to_be_attached()
            self.page.fill("#pc", "PA1 1AA")
            self.assertEqual(self.page.evaluate("way => { document.querySelector(way).click(); return (" + rooms.LOOSE + ")(); }", way), [], way)
            self.page.wait_for_url(re.compile("^" + re.escape(BOOK)))


if __name__ == "__main__":
    unittest.main()
