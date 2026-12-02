"""The tank on the panel: the two looks, and what the dashboard's buttons do.

The fish themselves live in ``world.py`` (how they move) and are remembered by ``keep.py`` (which ones
there are). This file draws them, and passes on what a person asks for.

The scenery (water, seabed, rocks, weed: ``scenery.py``, drawn in the Animator) and the bubbles are worked
out from the time alone; the scenery loops, so each frame of it is put together once and then just shown. The fish are different: they
turn and chase food, so they have places of their own that move on a little each frame. One tank is
shared by every screen of the same look, size and starting number of fish, and it lasts as long as
the module is running, so the fish are where you left them when the Aquarium's turn comes round again.

A preview in the dashboard (``ctx.preview``) can be of a made-up moment, and several can be drawn at
once. Each gets a tank of its own, so looking at a preview never disturbs the one on the panel.
"""
import datetime as dt
import math
import random

from PIL import ImageColor

from bongo.module import Style

from . import art, keep, scenery, sprites
from . import fx as F
from .world import FLAKE_LIFE, World

WORLDS = {}             # (tank's name, width, height) -> the tank on the panel
FEEDS, APART = 8, 45    # food drops in by itself 8 times a day, at random times at least 45 minutes apart
SETTLE = 0.7            # s between one fish and the next when the number of fish is changed
DIVE = 4.0              # s to sink from the Reef down to the Deep (or rise back up) when one follows the other
LAST = {}               # the Aquarium screen last on the panel: {"tank": that screen, "at": when it last drew}
CREAM, CORAL, AMBER = (255, 210, 110), (255, 120, 90), (255, 190, 80)
FOAM, BUBBLE, WHITE = (232, 248, 255), (140, 202, 240), (255, 255, 255)   # (the two colours of the Reef's bubbles)
SEED = None             # the panel's tanks' random numbers (fish, taps, moments): set a number to get the same frames
SHEETS = {}             # glow colour -> {(effect drawing, mirrored): Sheet}, for the last few glow colours used
GLOWS = 3               # glow colours whose effect drawings are kept (about 37 KB each)


def blend(a, b, by):
    return tuple(round(x + (y - x) * by) for x, y in zip(a, b))


def feeding_times(day, name):
    """The minutes of ``day`` when food drops in by itself: ``FEEDS`` of them at random, each at least
    ``APART`` minutes from the next, the last of one day and the first of the next too. Worked out
    from the date alone, so a restart doesn't change them."""
    rng = random.Random(f"{day.isoformat()} {name}")
    room = 24 * 60 - FEEDS * APART                     # the minutes left to share out at random
    spare = sorted(rng.uniform(0, room) for _ in range(FEEDS))
    return [APART / 2 + spare[k] + k * APART for k in range(FEEDS)]


def last_feeding(now, name):
    """When the most recent of these times was (a timestamp), today's or else yesterday's last."""
    for day in (now.date(), now.date() - dt.timedelta(days=1)):
        midnight = dt.datetime.combine(day, dt.time(), tzinfo=now.tzinfo)
        due = [m for m in feeding_times(day, name) if midnight + dt.timedelta(minutes=m) <= now]
        if due:
            return (midnight + dt.timedelta(minutes=due[-1])).timestamp()
    return None


class _Tank(Style):
    fps = 12
    prefix = ""            # which sprites this look uses
    ignores = ()           # kinds that take no notice of food
    jets = ()              # kinds that shoot upwards when startled
    still = ()             # kinds a tap doesn't startle
    sink = 3.0             # how fast food falls, LEDs a second

    def setup(self):
        rng = self.ctx.rng                       # the Matrix's own random numbers: a seed redraws the same tank
        w = self.ctx.width
        self.kinds = sprites.load(self.prefix, self.glow())
        self.sizes = {name: (s.width, s.height) for name, s in self.kinds.items()}
        self.own = None                          # a tank of this screen's own, for previews at made-up times
        self.seed = rng.getrandbits(32)
        self.passing = [(rng.randrange(w), rng.random()) for _ in range(10)]   # what drifts past on the way down
        self.came_from = None                    # (the other look's screen, when this one came on): diving or rising
        self.first = True
        self.prepare(rng)

    # -- for a look to fill in -----------------------------------------------------------------
    def glow(self):
        return None

    def floor(self):
        return 0

    def prepare(self, rng):
        pass

    def water(self, img, t):
        """Behind the fish: the water and everything in it (a frame of the scenery)."""
        img.paste(self.scenery.back.at(t))

    def front(self, img, t):
        """In front of the fish: the bubbles (if ``bubbles`` is on), the front scenery and the light it gives."""
        if self.scenery.front is not None:
            over = self.scenery.front.at(t)
            img.paste(over, (0, 0), over)
        if self.scenery.front_light is not None:
            light = self.scenery.front_light.at(t)
            if light is not None:
                art.add(img, art.brighter(light, getattr(self, "flare", 1.0)))   # (a tap flares the sea pen)

    def flake(self, img, flake, t, fade):
        pass

    def ripple(self, img, x, age, speed=5.0, life=1.5, row=0, touch=False):
        pass

    def bed(self):
        """The row a puff of sand sits on (its bottom), on this panel."""
        return self.ctx.height - 4

    def moments(self):
        """The quiet moments this look can have on this panel (fx.EVERY)."""
        return set()

    def shine(self, world, f, t):
        """How strongly fish ``f``'s light shows now (1: as drawn)."""
        return 1.0

    def mote(self, px, m, x, y, age):
        """One moving LED (fx.Mote) at (x, y), on the canvas's pixels ``px``."""

    # -- effects (fx.py): the drawings in art/fx ------------------------------------------------
    def sheet(self, name, way=1):
        """``art/fx/<name>`` ready to draw: [(what is drawn or None, the light it adds or None)] by frame."""
        glow = self.glow()
        kept = SHEETS.pop(glow, None)
        if kept is None:
            kept = {}
            while len(SHEETS) >= GLOWS:
                SHEETS.pop(next(iter(SHEETS)))           # the colour used longest ago goes
        SHEETS[glow] = kept                              # (put back last: the most recently used)
        key = (name, way)
        if key not in kept:
            if way < 0:
                ahead = self.sheet(name)
                frames = [(s and s.transpose(0), l and l.transpose(0)) for s, l in ahead.frames]   # (0: left to right)
                kept[key] = Sheet(frames, ahead.ms, ahead.loop)
            else:
                clip = art.clip(f"fx/{name}")
                frames = []
                for i, solid in enumerate(clip.solid):
                    if glow and clip.magenta:
                        solid = art.tinted(solid, glow, loose=clip.flat)
                    parts = ([clip.light[i]] if clip.light else []) + ([art.glowing(clip.glow[i], glow or (255, 0, 255))] if clip.glow else [])
                    light = None if not parts else parts[0] if len(parts) == 1 else art.ImageChops.add(*parts)
                    frames.append((solid if solid.getbbox() else None, light if light is not None and light.getbbox() else None))
                kept[key] = Sheet(frames, clip.ms, clip.loop)
        return kept[key]

    def draw_fx(self, img, name, x, y, age, last=None, strength=1.0, way=1):
        """Frame ``age`` s into ``art/fx/<name>``, its top-left at (x, y). Nothing once a play-once drawing is over,
        or past frame ``last``."""
        sheet = self.sheet(name, way)
        if age < 0 or (sheet.loop == "once" and age >= sheet.total):
            return
        i = art.index(sheet.ms, sheet.loop, age)
        if last is not None and i > last:
            return
        solid, light = sheet.frames[i]
        if solid is not None:
            img.paste(solid, (x, y), solid)
        if light is not None and strength > 0:
            art.add(img, art.brighter(light, strength), (x, y))

    def behind(self, img, world, t):
        """The effects behind the fish: puffs on the seabed, a vent's belch, what passes far off."""
        small = self.ctx.height < 24
        for e in world.fx:
            age = t - e.born
            if age < 0:
                continue
            if e.kind == "puff":
                rise = (1 if small else 2) * min(1.0, age / 0.6)
                self.draw_fx(img, f"{self.prefix}fx_puff", round(e.x) - 3, e.y - 3 - round(rise), age, last=2 if e.small else None)
            elif e.kind == "belch":
                self.draw_fx(img, "deep_fx_belch", round(e.x) - 3, round(e.y) - 8, age)
            elif e.kind == "ray":
                self.draw_fx(img, "reef_fx_ray", round(world.passing(e, t)), e.y, age, way=e.way)
            elif e.kind == "chain":
                fade = min(1.0, age / F.CHAIN[2], (e.life - age) / F.CHAIN[2])
                self.draw_fx(img, "deep_fx_chain", round(world.passing(e, t)), e.y, age, strength=max(0.0, fade), way=e.way)

    def over(self, img, world, t):
        """The effects in front of everything: the ring on the glass, a splash or a bloom at the top, the motes."""
        small = self.ctx.height < 24
        for e in world.fx:
            age = t - e.born
            if age < 0:
                continue
            if e.kind == "ring":
                self.draw_fx(img, f"{self.prefix}fx_ring", round(e.x) - 5, round(e.y) - 4, age, last=2 if e.small else None)
            elif e.kind == "crown":
                self.draw_fx(img, "reef_fx_crown", round(e.x) - 4, 0, age)
            elif e.kind == "bloom":
                self.draw_fx(img, "deep_fx_bloom", round(e.x) - 5, 0, age)
        if world.motes:
            px, w, h = img.load(), self.ctx.width, self.ctx.height
            for m in world.motes:
                age = t - m.born
                x, y = round(m.x), round(m.y)
                if m.kind == "bubble":
                    x = round(m.x + 0.5 * math.sin(m.phase + age * 7))         # a little wobble as it rises
                if age >= 0 and 0 <= x < w and 0 <= y < h:
                    self.mote(px, m, x, y, age)

    # -- the tank -------------------------------------------------------------------------------
    def name(self):
        """What this tank is kept under: one tank for each look."""
        return self.prefix

    def _new(self, rng):
        """A tank with the fish that were in it last time, or as many as the ``fish`` setting says."""
        names, count = list(self.kinds), self.settings["fish"]
        kept = keep.look(self.name()) or keep.look(f"{self.name()}{count}")   # (2.2 and before: a tank for each number)
        kinds = kept.get("kinds")
        if not isinstance(kinds, list) or not 1 <= len(kinds) <= 10 or not all(isinstance(k, str) and k in self.kinds for k in kinds):
            kinds = [names[k % len(names)] for k in range(count)] if names else []     # nothing kept (or nonsense): the setting
            kept = {}
        world = World(self.ctx.width, self.ctx.height, self.floor(), self.sizes, kinds, rng, self.ignores, self.jets, self.sink)
        number = lambda v: v if type(v) in (int, float) and math.isfinite(v) else None   # (not true/false, NaN, Infinity)
        world.count = kept.get("count") if type(kept.get("count")) is int else count   # the setting it last went by
        world.fed, world.dropped = number(kept.get("fed")), number(kept.get("dropped"))
        world.changed = -math.inf                           # when a fish last came or went for a change of setting
        world.look, world.bubbles, world.bed = self.prefix.rstrip("_"), bool(self.settings["bubbles"]), self.bed()
        world.spots = scenery.spots(self.scenery.placed)
        world.still = set(self.still)
        return world

    def shared(self):
        """The tank on the panel for this look and size (made on first use)."""
        key = (self.name(), self.ctx.width, self.ctx.height)
        if key not in WORLDS:
            WORLDS[key] = self._new(random.Random(SEED))
        return WORLDS[key]

    def world(self, now):
        if not getattr(self.ctx, "preview", True):          # the screen on the panel: the tank that lasts
            world = self.shared()                           # (a Matrix too old to say which it is: always its own)
            self.recount(world, now.timestamp())
            self.feed_by_itself(world, now)
            return world
        if self.own is None:                                # a preview: a tank of its own
            self.own = self._new(random.Random(self.seed))
        return self.own

    def recount(self, world, t):
        """The ``fish`` setting was changed: fish drop in, or swim off the side, one at a time, until there
        are that many. (The buttons add and remove fish too; only a change to the setting does this.)"""
        want = self.settings["fish"]
        if world.count == want or 0 <= t - world.changed < SETTLE:   # (one at a time, a moment apart)
            return
        have = len(world.kinds())
        if have != want and not world.allow("add" if have < want else "remove", t):
            return                                           # (a button did the same just now: next frame)
        if have == want or not (world.add(t) if have < want else world.remove(t)):   # there (or full, or down to one)
            world.count = want
        world.changed = t
        keep.save(self.name(), kinds=world.kinds(), count=world.count)   # (part way: a restart carries on)

    def feed_by_itself(self, world, now):
        """Food drops in at the day's ``feeding_times`` while this screen is on. One missed while another
        screen was on comes when the Aquarium next is, but never sooner than ``APART`` minutes after the last."""
        t = now.timestamp()
        if world.fed is not None and world.fed > t + 60:    # remembered from a clock that was once ahead (set wrong,
            world.fed = None                                 # since put right): start again, rather than wait for that day
        if world.dropped is not None and world.dropped > t + 60:
            world.dropped = None
        due = last_feeding(now, self.name())
        if due is None or (world.fed is not None and due <= world.fed):
            return
        if world.fed is None:                               # the very first time: nothing to catch up on
            world.fed = due
        elif world.dropped is not None and 0 <= t - world.dropped < APART * 60:
            return                                          # too soon after the last: it waits
        elif not world.allow("feed", t):                    # the Feed button just now: it waits for a later frame
            return
        else:
            world.feed(t)
            world.fed, world.dropped = due, t
        keep.save(self.name(), fed=world.fed, dropped=world.dropped)

    def act(self, name):
        """A button in the dashboard. It is only noted here; the next frame does it, at that frame's moment."""
        self.shared().asked.append(name)

    def do(self, world, name, t):
        if name not in ("feed", "tap", "add", "remove") or not world.allow(name, t):   # the same again too soon: let go
            return
        if name == "feed":
            world.feed(t)
        elif name == "tap":
            world.tap(t)
        elif name in ("add", "remove") and (world.add(t) if name == "add" else world.remove(t)):
            keep.save(self.name(), kinds=world.kinds())           # the same fish next time

    # -- drawing --------------------------------------------------------------------------------
    def swim(self, img, world, t):
        for flake in world.flakes:
            if flake.y >= 0:
                left = FLAKE_LIFE - (t - flake.born)
                self.flake(img, flake, t, min(1.0, left / 2))        # it fades over its last two seconds
        for f in world.fish:
            x, y = round(f.x), round(f.y)
            direction = f.direction
            if f.close and int(t * 4) % 2:                           # a nibble: one LED towards the food and back
                x += f.direction
            if f.state == "leave" and 0 <= t - f.flick < F.FRAME:     # swimming off: a flick of the tail first
                direction = -direction
            if f.state == "arrive" and abs(f.vy) > 6:                # plunging in: a wobble while it is fast
                x += round(math.sin((t - f.born) * 30))
            self.kinds[f.kind].draw(img, x, y, direction, int(t * 3 + f.phase), scared=t < f.scared_until,
                                    shine=self.shine(world, f, t))

    def scene(self, now, quiet=False):
        """This look at ``now``, fish and all. ``quiet``: drawn under the dive, so no moment starts."""
        img = self.ctx.canvas()
        t = now.timestamp()
        world = self.world(now)
        world.bubbles = bool(self.settings["bubbles"])
        world.step(t)
        while world.asked:                                       # buttons pressed since the last frame
            self.do(world, world.asked.pop(0), t)
        if (not quiet and not getattr(self.ctx, "preview", True) and self.came_from is None
                and self.settings.get("moments", True)):         # the panel only: never a preview, never in the dive
            world.moment(t, self.moments())
        self.flare = F.flare(t - world.flared)
        self.water(img, t)
        self.behind(img, world, t)
        self.swim(img, world, t)
        self.front(img, t)
        self.over(img, world, t)
        for r in world.ripples:
            x, when, speed, life, row, touch = r if len(r) == 6 else (r[0], r[1], 5.0, 1.5, 0, False)
            self.ripple(img, x, t - when, speed, life, row, touch)
        step = round((t - world.shook) / F.FRAME) if world.shook > -math.inf else -1   # (frames since: round, not int,
        if 0 <= step < 3:                                        # which drops 1.99999 to 1) a tap: the tank shakes +1, -1, +1
            img.paste(img.copy(), (-1 if step % 2 else 1, 0))   # (the edge column stays: a copy)
        return img

    def render(self, now):
        t = now.timestamp()
        if not getattr(self.ctx, "preview", True):               # (the panel: previews never dive)
            if self.first:                                       # the other look was on just before this one: go there
                last = LAST.get("tank")
                if (last is not None and last.prefix != self.prefix and 0 <= t - LAST["at"] < 3
                        and (last.ctx.width, last.ctx.height) == (self.ctx.width, self.ctx.height)):
                    self.came_from = (last, t)
            LAST.update(tank=self, at=t)
        self.first = False
        img = self.scene(now)
        if self.came_from is not None:
            last, start = self.came_from
            gone = t - start
            if 0 <= gone < DIVE:
                self.busy = True                                 # (a screen shorter than the dive still finishes it)
                return self.dive(last.scene(now, quiet=True), img, gone / DIVE)
            self.came_from, self.busy = None, False              # (there, or the clock jumped: just this look now)
        return img

    def dive(self, before, after, p):
        """Part ``p`` (0 to 1) of the way from the look that was on to this one, as if the tank were one tall
        column of water with the Reef at the top and the Deep below: it sinks from one to the other (or
        rises), through water that darkens, with specks streaming past the other way."""
        w, h = self.ctx.width, self.ctx.height
        p = p * p * (3 - 2 * p)                                  # gently away, gently to a stop
        reef, deep = (before, after) if isinstance(self, Deep) else (after, before)
        reef_tank, deep_tank = (self.came_from[0], self) if isinstance(self, Deep) else (self, self.came_from[0])
        down = isinstance(self, Deep)
        gap = h                                                  # the water between the two
        travel = h + gap
        y = round((p if down else 1 - p) * travel)               # how far down the column the view is
        shallow = reef_tank.rows[-1]                             # the reef's deepest water...
        top = deep_tank.rows[0]                                  # ...to the very top of the Deep
        img = self.ctx.canvas()
        img.paste(reef, (0, -y))
        for row in range(gap):                                   # the reef's water fading into the deep's
            yy = h - y + row
            if 0 <= yy < h:
                colour = blend(shallow, top, (row + 1) / gap)
                for x in range(w):
                    img.putpixel((x, yy), colour)
        img.paste(deep, (0, h + gap - y))
        moving = math.sin(math.pi * p)                           # specks show while it moves
        if moving > 0.15:
            ink = blend(top, (190, 220, 255), 0.35 * moving)
            for x, at in self.passing:                            # rising past as it sinks, falling as it rises
                img.putpixel((x, int((at * h - y * 1.6) % h)), ink)
        return img


class Reef(_Tank):
    """Sunlit water, sand, swaying weed and bright fish."""
    prefix = "reef_"
    defaults = {"water": "#2A8AC8"}
    OLD_DEFAULT = "#0A3A66"                # 2.4.0's default water, too dark for the new scenery: drawn as the new one

    def floor(self):
        """Rows at the bottom the fish keep out of. Under ``scenery.LOW`` tall the scenery keeps low and the
        fish keep above it, in clear water."""
        h = self.ctx.height
        if h >= scenery.LOW:
            return 4
        return min(h // 2, max(4, round((h - 7) * 0.5)) + 1) if h >= 12 else 0

    def colour(self):
        """The water's colour: the setting, except 2.4.0's default (saved as it was) is the new default."""
        chosen = self.settings["water"]
        return ImageColor.getrgb(self.defaults["water"] if chosen.strip().upper() == self.OLD_DEFAULT else chosen)

    def prepare(self, rng):
        self.scenery = scenery.scene("reef", self.ctx.width, self.ctx.height, water=self.colour(), bubbles=self.settings["bubbles"])
        self.rows = self.scenery.rows          # the water's colour row by row (the dive starts from the last)

    def flake(self, img, flake, t, fade):
        """A flake of food: two LEDs wide while it flutters down (a bubble is one), one once it has settled."""
        x, y = round(flake.x), round(flake.y)
        colour = CREAM if flake.settled or not flake.coral else CORAL      # (coral is lost against the sand)
        wide = not flake.settled
        for dx in range(2 if wide else 1):
            if 0 <= x + dx < self.ctx.width and 0 <= y < self.ctx.height:
                img.putpixel((x + dx, y), blend(img.getpixel((x + dx, y)), colour, fade))

    def ripple(self, img, x, age, speed=5.0, life=1.5, row=0, touch=False):
        """Something went in at the surface: a short bright line on the top row that spreads apart and fades
        (a second, fainter one on row 1 after a splash; just a pair of LEDs where a flake touches). Foam on
        the ``water`` colour, so it follows the setting and still shows on the darkest water."""
        if not 0 <= age < life or row >= self.ctx.height:
            return
        reach, strength = round(age * speed), (1.0 if touch else 0.9) * (1 - age / life) * (0.6 if row else 1.0)
        c = round(x)
        spots = {c - reach, c + reach} if touch else {c - reach - 1, c - reach, c + reach, c + reach + 1}
        colour = blend(self.rows[row], FOAM, strength)
        for px in spots:
            if 0 <= px < self.ctx.width:
                img.putpixel((px, row), colour)

    def bed(self):
        return self.ctx.height - 4

    def moments(self):
        kinds = {"burst"} if self.settings["bubbles"] else set()
        return kinds | ({"ray"} if self.ctx.height >= 24 else set())

    def mote(self, px, m, x, y, age):
        k = m.kind
        if k == "bubble":
            px[x, y] = blend(px[x, y], FOAM if y < 3 else BUBBLE, 0.85)
        elif k == "pop":
            px[x, y] = blend(px[x, y], FOAM, 0.9)
        elif k == "spray":                                   # up and over, within the top rows
            row = 0 if math.sin(math.pi * age / m.life) > 0.5 else 1
            px[x, row] = blend(px[x, row], FOAM, 0.8)
        elif k == "fleck":
            px[x, y] = blend(px[x, y], FOAM, 0.6)
        elif k == "foam":
            px[x, y] = blend(px[x, y], FOAM, 0.3 * (1 - age / m.life))
        elif k == "grain":                                   # the seabed under it, lightened
            px[x, y] = blend(px[x, min(self.ctx.height - 1, self.bed() + 1)], WHITE, 0.35)


class Deep(_Tank):
    """Dark water where the only light is what lives there. ``glow`` is its colour."""
    prefix = "deep_"
    defaults = {"glow": "#7FFFD4"}
    ignores = ("deep_jelly", "deep_angler")      # jellyfish don't care; the angler waits for food to come to it
    jets = ("deep_jelly",)                       # startled, a jellyfish shoots upwards
    still = ("deep_angler",)                     # a tap doesn't move the angler (it sits and waits): its lure just flares
    sink = 1.5                                   # "marine snow" drifts down slowly

    def glow(self):
        return ImageColor.getrgb(self.settings["glow"])

    def floor(self):
        return 3 if self.ctx.height >= 20 else 1 if self.ctx.height >= 12 else 0

    def prepare(self, rng):
        self.scenery = scenery.scene("deep", self.ctx.width, self.ctx.height, glow=self.glow(), bubbles=self.settings["bubbles"])
        self.glow_rgb = tuple(self.glow()[:3])
        self.rows = self.scenery.rows          # the water's colour row by row (the dive ends at the first)


    def flake(self, img, flake, t, fade):
        x, y = round(flake.x), round(flake.y)
        if 0 <= x < self.ctx.width and 0 <= y < self.ctx.height:
            img.putpixel((x, y), blend(img.getpixel((x, y)), AMBER, fade * 0.9))

    def bed(self):
        return self.ctx.height - 3

    def moments(self):
        return {"belch", "chain"} if self.ctx.height >= 20 else {"chain"}

    def shine(self, world, f, t):
        """A tap flares every light (and a lantern fish goes dark for a moment first); a new fish comes in bright."""
        k = self.flare if f.kind != "deep_lantern" else F.flare(t - world.flared)
        if f.kind == "deep_lantern" and world.darkened <= t:
            back = world.darkened + 5 * F.FRAME                  # dark for frames 1-5 (0.08-0.5 s), then it flares
            if t < back:
                return 0.0
            k = F.flare(t - back)
        if f.born is not None:
            k = max(k, F.arrival(t - f.born))
        return k

    def mote(self, px, m, x, y, age):
        k = m.kind
        if k == "bubble":                                    # the colours of deep_bubbles: glow x 0.5, x 0.22 as it fades
            strength = 0.5 if m.life - age > 0.4 else 0.22
        elif k == "sparkle":                                 # plankton lit up: it twinkles and fades
            strength = (0.6 + 0.4 * (0.5 + 0.5 * math.sin(m.phase + age * 9))) * (1 - age / m.life)
        elif k == "twinkle":
            strength = 0.9
        elif k == "grain":
            px[x, y] = blend(px[x, min(self.ctx.height - 1, self.bed() + 1)], WHITE, 0.35)
            return
        else:
            return
        r, g, b = px[x, y]
        gr, gg, gb = self.glow_rgb
        px[x, y] = (min(255, r + round(gr * strength)), min(255, g + round(gg * strength)), min(255, b + round(gb * strength)))


class Sheet:
    """An effect drawing ready to draw: ``frames`` [(what is drawn, RGBA, or None; the light it adds, RGB, or None)],
    each shown ``ms``, played ``loop`` ("once" or "loop"); ``total``: s it plays for."""

    def __init__(self, frames, ms, loop):
        self.frames, self.ms, self.loop = frames, list(ms), loop
        self.total = sum(self.ms) / 1000
