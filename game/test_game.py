"""Browser check for the kitchen test. Needs: pip install playwright && playwright install chromium
Run:  python3 -m http.server 8000 --bind 127.0.0.1   (in this folder), then  python3 test_game.py
Or point it at a running site:  python3 test_game.py http://127.0.0.1:5312/play/
"""
import itertools
import sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/"
SHOT = sys.argv[2] if len(sys.argv) > 2 else None
BREAKFAST = {"news": ("Coffee + Berea News", "HP 3 / CHA 1"),
             "coffee": ("Just coffee", "HP 3 / CHA 0"),
             "class": ("Head to class", "HP 2 / CHA 0")}
endings, runs = set(), 0


def btn(pg, label):
    pg.get_by_role("button", name=label, exact=True).click()


def spot(pg, name):
    pg.locator(f'button.spot[aria-label="{name}"]').click(force=True)


def speaker(pg):
    return pg.inner_text("#speaker")


def stats(pg):
    return " ".join(pg.inner_text("#stats").split())


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1100, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL, wait_until="load")

    # title screen: house art, no clickable spots, then into Friday morning
    assert "ONE FRIDAY IN SEPTEMBER" in speaker(pg).upper(), speaker(pg)
    assert pg.get_attribute("#art", "src").endswith("title-house.png")
    assert pg.evaluate("document.getElementById('art').naturalWidth") == 480
    assert not pg.is_visible("#spots") and not pg.is_visible("#targets")
    if SHOT:
        pg.screenshot(path=SHOT)
    pg.keyboard.press("h")                       # must not reveal spots on the title
    assert not pg.is_visible("#spots")
    btn(pg, "Start Friday")
    assert "FRIDAY MORNING" in speaker(pg).upper() and pg.is_visible("#targets")
    assert pg.get_attribute("#art", "src").endswith("kitchen-day.png")

    for meal, party, delay, route in itertools.product(BREAKFAST, ("open", "closed"), (False, True),
                                                       ("mike", "mayor", "pancakes", "yell")):
        if (route == "mayor" and meal != "news") or (route == "pancakes" and party != "closed"):
            continue
        pg.locator("#reset").click(); pg.locator("#again").click()
        assert "FRIDAY MORNING" in speaker(pg).upper()        # restart skips the title
        spot(pg, "Fridge"); btn(pg, "Back")                    # looking around is free
        assert stats(pg) == "HP 2 / CHA 0"
        btn(pg, BREAKFAST[meal][0])
        assert stats(pg) == BREAKFAST[meal][1], stats(pg)
        if delay:
            btn(pg, "Give it an hour")
            assert pg.get_by_role("button", name="Give it an hour").count() == 0   # defer once only
            assert "12:30 AM" in pg.inner_text("#clock")
        btn(pg, "Open it up" if party == "open" else "Keep it closed")
        assert stats(pg) == BREAKFAST[meal][1]                       # no repeat reward
        if route == "mike":
            btn(pg, "Let Mike take it")
        else:
            spot(pg, "Keg"); btn(pg, "Back")                   # keg does nothing before the camera
            spot(pg, "Camera")
            spot(pg, "Fridge")                                 # plausible wrong spot, recoverable
            assert speaker(pg).upper() == "TRY ANOTHER SPOT"
            btn(pg, "Back")
            btn(pg, "Hint"); btn(pg, "Back")
            spot(pg, "Keg")
            has_mayor = pg.get_by_role("button", name="Tell the mayor story").count() == 1
            has_cakes = pg.get_by_role("button", name="Ask Rod for pancakes").count() == 1
            assert has_mayor == (meal == "news") and has_cakes == (party == "closed")
            btn(pg, {"mayor": "Tell the mayor story", "pancakes": "Ask Rod for pancakes",
                     "yell": "Yell “PICTURE!”"}[route])
        end = speaker(pg).upper().split("/")[-1].strip()
        want = {"mike": "PHOTO BY MIKE", "yell": "CLOSE ENOUGH"}.get(route, "EVERYBODY MADE IT")
        assert end == want, (meal, party, delay, route, end)
        assert pg.is_visible("#sheet") and not pg.is_visible("#scene")
        endings.add(end); runs += 1

    # pixel lab still opens and can feed the last frame
    pg.locator("#openLab").click()
    assert pg.evaluate("[preview.width, preview.height]") == [160, 120]
    btn(pg, "Use in ending")
    assert "frame 03" in pg.inner_text("#notice")
    pg.select_option("#kind", "480,270")
    assert pg.evaluate("[preview.width, preview.height]") == [480, 270] and not pg.is_visible("#apply")
    btn(pg, "Back to game")
    btn(pg, "Play another Friday")
    assert "FRIDAY MORNING" in speaker(pg).upper()

    # phone width: title and first choice still usable
    ph = b.new_page(viewport={"width": 390, "height": 800})
    ph.goto(URL, wait_until="load"); btn(ph, "Start Friday"); btn(ph, "Just coffee")
    assert "WHO GETS IN" in speaker(ph).upper()
    assert ph.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    b.close()

assert endings == {"PHOTO BY MIKE", "CLOSE ENOUGH", "EVERYBODY MADE IT"}, endings
assert not errors, errors
print(f"ok: {runs} full runs, endings reached: {sorted(endings)}, no page errors")
