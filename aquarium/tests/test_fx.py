"""Tests for 2.6.0's effects (not shipped in the zip: .gitattributes). Run from the Matrix's tree:

    cd /home/claude/wt/merged2 && python3 -m pytest -q <module>/tests/test_fx.py"""
import datetime as dt
import importlib.util
import random
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def aq():
    spec = importlib.util.spec_from_file_location("aquarium", HERE / "__init__.py", submodule_search_locations=[str(HERE)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules["aquarium"] = mod
    spec.loader.exec_module(mod)
    import aquarium.keep as keep
    keep.look = lambda *a, **k: {}
    keep.save = lambda *a, **k: None
    return mod


def screen(aq, style="reef", settings=None, w=64, h=32):
    from bongo.module import Context
    import aquarium.tank as tank
    tank.WORLDS.clear(); tank.LAST.clear(); tank.SEED = 7
    return aq.MODULE.create(style, {"fish": 5, **(settings or {})}, Context(width=w, height=h, rng=random.Random(7)))


T = dt.datetime(2026, 12, 2, 14, 0, tzinfo=dt.timezone.utc)


def at(k):
    return T + dt.timedelta(seconds=k / 12)


def calls(world, name):
    """Wrap world.<name> to record the times it really ran."""
    seen, real = [], getattr(world, name)
    def spy(*a, **k):
        seen.append(a[0] if a else k.get("t"))
        return real(*a, **k)
    setattr(world, name, spy)
    return seen


def test_timed_feed_keeps_the_rate_rule_with_the_button(aq, monkeypatch):
    import aquarium.tank as tank
    s = screen(aq)
    s.render(at(0))
    world = s.shared()
    feeds = calls(world, "feed")
    due = at(2).timestamp()
    monkeypatch.setattr(tank, "last_feeding", lambda now, name: due if now.timestamp() >= due else None)
    world.fed, world.dropped = due - 3600, None           # a timed feed is due from frame 2
    s.act("feed")                                        # ...and the button lands on the frame before
    s.render(at(1))
    s.render(at(2))                                      # 0.083 s later: the timed feed must wait...
    for k in range(3, 8):
        s.render(at(k))
    gaps = [b - a for a, b in zip(feeds, feeds[1:])]
    assert len(feeds) == 2 and all(g >= 0.25 - 1e-6 for g in gaps), (feeds, gaps)   # ...not be lost


def test_setting_driven_add_keeps_the_rate_rule_with_the_button(aq):
    s = screen(aq, settings={"fish": 8})
    s.render(at(0))                                       # (the tank is made with 8: start it at 5)
    world = s.shared()
    world.count = 5
    while len(world.kinds()) > 5:
        world.fish.pop()
    adds = calls(world, "add")
    for k in range(1, 40):
        s.act("add")                                      # the button held down, while the setting adds too
        s.render(at(k))
    gaps = [b - a for a, b in zip(adds, adds[1:])]
    assert len(adds) >= 3 and all(g >= 0.25 - 1e-6 for g in gaps), (adds, gaps)


def test_effect_drawings_are_kept_for_a_few_glow_colours_only(aq):
    import aquarium.tank as tank
    tank.SHEETS.clear()
    for n in range(40):
        s = screen(aq, "deep", {"glow": "#%02X%02XFF" % (n * 5, 255 - n * 5)})
        s.render(at(0))
        s.act("tap")
        for k in range(1, 6):
            s.render(at(k))
        assert len(tank.SHEETS) <= tank.GLOWS
    assert len(tank.SHEETS) == tank.GLOWS
    newest = list(tank.SHEETS)[-1]
    assert newest == s.glow()                             # the colour in use is kept
