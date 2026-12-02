"""What lives in the tank and how it moves: fish, flakes of food, ripples.

No drawing here (that is ``tank.py``), and no clock of its own: ``World.step(t)`` is told the time and
moves everything on from the last time it was told. A long gap, or the clock going backwards, moves
nothing: the tank simply carries on from where it was.

Everything a person can do (feed, tap the glass, add or remove a fish) is optional. Left alone the fish
cruise for ever; nothing gets hungry and nothing needs looking after.
"""
import math
import random

from . import fx as F
from .fx import Fx, Mote

MOST_FISH, FEWEST_FISH = 10, 1
FLAKES = 5              # in one feed
MOST_FLAKES = 12        # in the water at once: feeding again and again doesn't fill the tank
FLAKE_LIFE = 20.0       # s until an uneaten flake is gone
BITE = 1.6              # s of nibbling to finish a flake
EATERS = 4              # fish eating at once, two to a flake; the others wait their turn in the ring
RING = 3                # fish circling the food while others eat
FLEE, SCARED = 0.6, 1.8 # s a fish darts away after a tap, and how long it stays startled
STEP = 0.1              # s: the longest move made in one go


class Fish:
    __slots__ = ("kind", "x", "y", "vx", "vy", "direction", "speed", "lane", "bob", "beat", "phase", "gap",
                 "state", "flake", "side", "close", "flee_until", "scared_until", "away", "turned",
                 "startle_at", "look_x", "look_from", "look_until", "cruise", "hide", "hide_until",
                 "born", "y0", "first", "trail", "trail_next", "flick", "kick", "floor_puff")

    def __init__(self, kind, rng, w, h, size, floor):
        self.kind = kind
        self.direction = rng.choice((1, -1))
        self.speed = rng.uniform(2.5, 8.0)                                   # LEDs a second when cruising
        self.lane = rng.uniform(1, max(2, h - size[1] - floor - 1))          # the depth it keeps to
        self.bob, self.beat, self.phase = rng.uniform(0.5, 2.0), rng.uniform(0.3, 0.9), rng.uniform(0, 6.28)
        self.gap = rng.uniform(6, 30)                                        # LEDs of empty water before it comes round again
        self.x, self.y = rng.uniform(-size[0], w), self.lane
        self.vx = self.vy = 0.0
        self.state = "swim"                                                  # or "arrive" (dropping in), "leave" (swimming off)
        self.flake, self.side, self.close = None, 1, False                   # the flake it is eating, from which side
        self.flee_until = self.scared_until = 0.0
        self.away = (0.0, 0.0)
        self.turned = 0.0                                                    # when it last turned round
        # effects (2.6.0, fx.py): none of it is saved
        self.startle_at = None                                               # a tap's startle reaches it then
        self.look_x, self.look_from, self.look_until = 0.0, 0.0, 0.0         # turned to look at something
        self.cruise = None                                                   # the way it was going before it looked
        self.hide, self.hide_until = None, 0.0                               # (a clownfish) tucked into the anemone
        self.born = self.y0 = None                                           # dropping in: since when, from where
        self.first = self.direction                                          # (the way it first faced, for shaking off)
        self.trail = self.trail_next = 0.0                                   # bubbles or sparkles behind it, until
        self.flick = -1.0                                                    # swimming off: the tail flick
        self.kick = self.floor_puff = -9.0                                   # the last puff it kicked up


class Flake:
    __slots__ = ("x", "y", "born", "phase", "settled", "bitten", "coral")

    def __init__(self, x, t, rng):
        self.x, self.y, self.born = x, 0.0, t
        self.phase, self.coral = rng.uniform(0, 6.28), rng.random() < 0.4
        self.settled, self.bitten = False, 0.0


class World:
    def __init__(self, w, h, floor, sizes, kinds, rng=None, ignores=(), jets=(), sink=3.0):
        """``sizes``: {kind: (width, height)} of every picture. ``kinds``: the kind of each fish to start with.
        ``ignores``: kinds that take no notice of food. ``jets``: kinds that shoot upwards when startled.
        ``sink``: how fast food falls, in LEDs a second."""
        self.w, self.h, self.floor, self.sizes = w, h, floor, sizes
        self.rng = rng or random.Random()
        self.ignores, self.jets, self.sink = set(ignores), set(jets), sink
        self.fish = [Fish(k, self.rng, w, h, sizes[k], floor) for k in kinds if k in sizes]
        self.flakes, self.ripples = [], []            # ripples: (x, when, LEDs a second, how long, row, just a touch)
        self.at = None                                # the time everything is at
        self.asked = []                               # buttons pressed, for the next frame to do (tank.py, act)
        # effects (fx.py). The look sets ``look``, ``bubbles`` and ``spots`` (where the rocks, anemones, vent are)
        self.fx, self.motes = [], []
        self.pool = F.POOL if h >= 24 else F.POOL_SMALL
        self.look, self.bubbles, self.spots, self.bed = "reef", True, {}, h - 4
        self.still = set()                            # kinds a tap doesn't startle (the Deep's angler)
        self.shook = self.flared = self.darkened = self.pressed = -math.inf
        self.last = {}                                # button -> when it was last done (fx.RATE)
        self.puffed = {}                              # 8-LED column -> when it last puffed
        self.on, self.next_moment = 0.0, None         # s the tank has been moving; when the next moment is due

    # -- what a person can do -------------------------------------------------------------------
    def kinds(self):
        """The fish that live here (not one that is swimming off for good)."""
        return [f.kind for f in self.fish if f.state != "leave"]

    def feed(self, t):
        self.pressed = t
        room = MOST_FLAKES - len(self.flakes)
        middle = self.rng.uniform(self.w * 0.25, self.w * 0.75)
        for k in range(min(FLAKES, room)):
            x = min(self.w - 2.0, max(1.0, middle + (k - FLAKES // 2) * 6 + self.rng.uniform(-1.5, 1.5)))
            flake = Flake(x, t, self.rng)
            flake.y = -self.rng.uniform(0, 9)          # not all at once
            self.flakes.append(flake)
        self.ripples.append((middle, t, 5.0, 1.5, 0, False))

    def tap(self, t):
        """A knock on the glass at a random spot in the middle of the water (``fx`` has the distances)."""
        self.pressed = t
        rng, w, water = self.rng, self.w, self.h - self.floor
        cx, cy = rng.uniform(0.35, 0.65) * w, rng.uniform(0.3, 0.6) * water
        cx = min(w - 7.0, max(6.0, cx)) if w >= 13 else w / 2            # at least 6 LEDs from every edge
        cy = min(self.h - 7.0, max(6.0, cy)) if self.h >= 13 else self.h / 2
        rings = [e for e in self.fx if e.kind == "ring"]
        if len(rings) >= F.RINGS:
            self.fx.remove(rings[0])
        small = self.h < 24
        self.fx.append(Fx("ring", cx, cy, t, F.FRAME * (3 if small else 5), small=small))
        if not small and t - self.shook >= F.SHAKE:                     # (a 1-LED shake can't be halved; and one
            self.shook = t                                              # shake finishes before the next begins)
        deep = self.look == "deep"
        if deep:
            self.flared, self.darkened = t, t + F.FRAME / 2             # (the flare is set again, never added up)
        self.puff(cx, t + 3 * F.FRAME)
        if self.bubbles:                                                # bubbles knocked loose
            source = self._near(("vent",) if deep else ("rock", "coral"), cx)
            if source is not None:
                sx, sy = source
                for k in range(rng.randint(2, 3) if deep else rng.randint(2, 4)):
                    rise = rng.uniform(3.5, 5.0) if deep else rng.uniform(8.0, 11.0)
                    self.mote("bubble", sx + rng.uniform(-2, 2), sy, 0.0, -rise, t + 3 * F.FRAME + k * 0.12,
                              (1.75 if deep else (sy + 1) / rise), rng.uniform(0, 6.28))
        minnows = []
        for f in self.fish:
            width, height = self.sizes[f.kind]
            if f.state != "swim" or not self._in_view(f) or f.kind in self.still:   # out of sight, or sits tight
                continue
            dx, dy = f.x + width / 2 - cx, f.y + height / 2 - cy
            far = math.hypot(dx, dy) or 1.0
            dash = max(14.0, f.speed * 3)
            f.away = (0.0, -12.0) if f.kind in self.jets else ((dx / far or f.direction) * dash, dy / far * dash * 0.5)
            anemone = self._near(("anemone",), f.x + width / 2) if f.kind.endswith("_clown") else None
            if anemone is not None and abs(anemone[0] - (f.x + width / 2)) <= w / 3:
                f.hide, f.hide_until = (anemone[0] - width / 2, anemone[1] - height + 2), t + 3.0
                f.startle_at = t + F.FRAME
            elif far <= F.NEAR:
                f.startle_at = t + F.FRAME
            elif far <= F.FAR:
                f.startle_at = t + 4 * F.FRAME + far / F.WAVE           # the startle spreads from the knock
            else:
                self.turn_to(f, cx, t + 4 * F.FRAME + F.FAR / F.WAVE, 0.5)   # too far to dart: it only turns
                continue
            if f.kind in self.jets and deep:                            # a jellyfish leaves sparkles behind
                for k in range(rng.randint(2, 3)):
                    self.mote("sparkle", f.x + width / 2 + rng.uniform(-1.5, 1.5), f.y + height - 1 + rng.uniform(0, 2),
                              0.0, -0.6, f.startle_at + 0.08 * k, 1.6, rng.uniform(0, 6.28))
            if f.kind.endswith("_minnow"):
                minnows.append(f)
            self.turn_to(f, cx, t + 1.8 + rng.uniform(0, 0.45), 0.4)        # then it peeks back
        if len(minnows) > 1:                                            # minnows dart the same way as each other
            ax = sum(f.away[0] for f in minnows) / len(minnows)
            ay = sum(f.away[1] for f in minnows) / len(minnows)
            for f in minnows:
                f.away = (ax if abs(ax) > 4 else math.copysign(14.0, ax or 1), ay)

    def turn_to(self, f, x, when, hold):
        """``f`` turns to face ``x`` from ``when`` for ``hold`` s (if it is just cruising then)."""
        f.look_x, f.look_from, f.look_until = x, when, when + hold

    def notice(self, x, y, t, hold=0.5):
        """Something happened at (x, y): cruising fish within ``fx.NOTICE`` turn to look at it."""
        for f in self.fish:
            width, height = self.sizes[f.kind]
            if (f.state == "swim" and f.flake is None and t >= f.flee_until and f.look_until <= t
                    and math.hypot(f.x + width / 2 - x, f.y + height / 2 - y) <= F.NOTICE):
                self.turn_to(f, x, t, hold)

    def _near(self, kinds, x):
        """The (middle, top) of the nearest of these pieces of scenery to ``x``, or None."""
        best = None
        for kind in kinds:
            for spot in self.spots.get(kind, ()):
                if best is None or abs(spot[0] - x) < abs(best[0] - x):
                    best = spot
        return best

    def allow(self, name, t):
        """The rate rule (fx.RATE): True, and noted, unless ``name`` (feed, tap, add, remove) was done less than
        0.25 s ago. Buttons, timed feeds and changes to the ``fish`` setting all go through it."""
        if 0 <= t - self.last.get(name, -math.inf) < F.RATE:
            return False
        self.last[name] = t
        return True

    def mote(self, kind, x, y, vx, vy, born, life, phase=0.0):
        """One more LED on the move, if the pool has room (when it is full, it just isn't made)."""
        if len(self.motes) < self.pool:
            self.motes.append(Mote(kind, x, y, vx, vy, born, life, phase))

    def puff(self, x, t, small=False):
        """A puff of sand (or silt) on the seabed under ``x``: one per 8-LED column per 0.5 s."""
        column = int(x) // 8
        if t - self.puffed.get(column, -math.inf) < 0.5:
            return
        self.puffed[column] = t
        self.fx.append(Fx("puff", x, self.bed, t, 0.3 if small else 0.6, small=small))
        for k in range(1 if small else self.rng.randint(2, 3)):        # grains thrown up, settling again
            self.mote("grain", x + self.rng.uniform(-3, 3), self.bed - 1, self.rng.uniform(-2.5, 2.5),
                      -self.rng.uniform(4, 7), t, self.rng.uniform(0.9, 1.4))
        self.notice(x, self.bed, t)

    def _in_view(self, f):
        return -2 <= f.x <= self.w - self.sizes[f.kind][0] + 2

    def add(self, t):
        """Drop one more fish in at the top: the kind there are fewest of. False when the tank is full."""
        living = self.kinds()
        if len(living) >= MOST_FISH or not self.sizes:
            return False
        self.pressed = t
        kind = min(sorted(self.sizes), key=living.count)
        width, height = self.sizes[kind]
        f = Fish(kind, self.rng, self.w, self.h, self.sizes[kind], self.floor)
        f.x = self.rng.uniform(self.w * 0.2, max(self.w * 0.2, self.w * 0.8 - width))
        f.y, f.state = -float(height), "arrive"
        f.born, f.y0, f.first = t, f.y, f.direction
        f.lane = min(f.lane, max(0.0, self.h - self.floor - height))
        f.trail, f.trail_next = t + 0.9, t
        self.fish.append(f)
        cx = f.x + width / 2
        if self.look == "reef":                       # a splash: crown, spray, ripples
            self.fx.append(Fx("crown", cx, 0, t, 6 * F.FRAME))
            for k in range(6):
                way = -1 if k % 2 else 1
                self.mote("spray", cx + way * self.rng.uniform(0, 1.5), 0.0, way * self.rng.uniform(8, 16), 0.0,
                          t + F.FRAME * (1 + k // 2), self.rng.uniform(0.25, 0.42))
            self.ripples.append((cx, t, 8.0, 1.6, 0, False))
            self.ripples.append((cx, t + 0.2, 4.0, 1.4, 1, False))
        else:                                         # out of the dark: a bloom of light from above
            self.fx.append(Fx("bloom", cx, 0, t, 8 * F.FRAME))
        self.notice(cx, 0, t)
        return True

    def remove(self, t=None):
        """The newest fish swims off the nearest side and doesn't come back. False when only one is left."""
        living = [f for f in self.fish if f.state != "leave"]
        if len(living) <= FEWEST_FISH:
            return False
        f = next((k for k in reversed(living) if self._in_view(k) and k.state == "swim"),       # one you can see go
                 next((k for k in reversed(living) if k.state != "arrive"), living[-1]))
        f.state, f.flake = "leave", None
        f.direction = -1 if f.x + self.sizes[f.kind][0] / 2 < self.w / 2 else 1
        if t is not None:                             # a tail flick, and a wake behind it
            self.pressed = t
            f.flick, f.trail, f.trail_next = t, t + 1.0, t
        return True

    # -- time passing ---------------------------------------------------------------------------
    def step(self, t):
        if self.at is not None and -1 <= t - self.at <= 0:    # the same moment again (or a hair earlier): nothing to do
            return
        if self.at is None or not 0 <= t - self.at <= 3:      # the first frame, a long gap, or the clock moved:
            self.at = t                                       # carry on from here, moving nothing
            self.flakes = [f for f in self.flakes if -1 <= t - f.born < FLAKE_LIFE]
            self.ripples = []
            self.fx, self.motes, self.puffed = [], [], {}     # (effects never outlast a gap: nothing stale left)
            self.shook = self.flared = self.darkened = -math.inf
            for f in self.fish:
                f.startle_at, f.look_until, f.trail = None, 0.0, 0.0
                if f.cruise is not None:
                    f.direction, f.cruise = f.cruise, None
                if f.state == "arrive":
                    f.born, f.y0 = t, f.y
            return
        while t - self.at > 1e-6:
            dt = min(STEP, t - self.at)
            self.at += dt
            self._move(self.at, dt)

    def _move(self, t, dt):
        self.on += dt
        bottom = self.h - self.floor - 1
        for flake in self.flakes:
            if not flake.settled:
                before = flake.y
                flake.y += self.sink * dt
                if before < 0 <= flake.y:                         # it comes in at the top
                    if self.look == "reef":
                        self.ripples.append((flake.x + 1, t, 5.0, 0.4, 0, True))
                    else:
                        self.mote("twinkle", flake.x, 0.0, 0.0, 0.0, t, 2 * F.FRAME)
                flake.x += math.sin(t * 2.2 + flake.phase) * 1.5 * dt       # it flutters as it falls
                if flake.y >= bottom:
                    flake.y, flake.settled = bottom, True
        if self.look == "reef" and self.bubbles:
            for flake in self.flakes:
                if flake.bitten >= BITE:                           # finished: the one eating lets out a bubble
                    eater = next((f for f in self.fish if f.flake is flake), None)
                    if eater is not None:
                        width, height = self.sizes[eater.kind]
                        mouth = eater.x + (width if eater.direction > 0 else -1)
                        self.mote("bubble", mouth, eater.y + height / 2 - 1, 0.0, -7.0, t,
                                  (eater.y + height / 2) / 7.0, self.rng.uniform(0, 6.28))
        self.flakes = [f for f in self.flakes if t - f.born < FLAKE_LIFE and f.bitten < BITE]
        self.ripples = [r for r in self.ripples if t - r[1] < r[3]]
        ring = self._roles()
        for f in list(self.fish):
            self._swim(f, t, dt, ring.get(id(f)))
            self._wake(f, t)
        self._effects(t, dt)

    def _wake(self, f, t):
        """What a fish leaves behind it while it drops in or swims off: bubbles (Reef) or sparkles (Deep)."""
        if t >= f.trail or t < f.trail_next:
            return
        width, height = self.sizes[f.kind]
        rng = self.rng
        leaving = f.state == "leave"
        tail = f.x + (-1 if f.direction > 0 else width) if leaving else f.x + width / 2
        y = f.y + height / 2 if leaving else f.y + rng.uniform(0, 1)
        if self.look == "reef":
            f.trail_next = t + (0.2 if leaving else 2 * F.FRAME)
            if leaving:
                for k in range(2):                                 # a short line of foam at 30 %
                    self.mote("foam", tail - f.direction * k, y, 0.0, 0.0, t, 0.5)
            if self.bubbles and y > 1:
                self.mote("bubble", tail + rng.uniform(-0.5, 0.5), y, 0.0, -7.0, t, y / 7.0, rng.uniform(0, 6.28))
        else:
            f.trail_next = t + 2 * F.FRAME
            fade = (f.trail - t) / 1.0 if leaving else 1.0         # (swimming off: it fades as it goes)
            if y > 0:
                self.mote("sparkle", tail + rng.uniform(-1, 1), y + rng.uniform(-0.5, 0.5), 0.0, -0.6, t,
                          1.6 * max(0.3, fade), rng.uniform(0, 6.28))

    def _effects(self, t, dt):
        """The effects move on: motes fly and fade, drawings run out, a passing ray is looked at."""
        keep = []
        for m in self.motes:
            age = t - m.born
            if age < 0:
                keep.append(m)
                continue
            if age >= m.life:
                if m.kind == "spray":                              # it lands: a fleck on the top row
                    keep.append(Mote("fleck", m.x, 0.0, 0.0, 0.0, t, 2 * F.FRAME))
                continue
            m.x += m.vx * dt
            m.y += m.vy * dt
            if m.kind == "grain":                                  # thrown up, then settling
                m.vy += 14.0 * dt
                if m.y >= self.bed:
                    m.y, m.vy, m.vx = float(self.bed), 0.0, 0.0
            elif m.kind == "bubble" and m.y <= 0:
                if self.look == "reef":                            # it pops: one foam LED for a frame
                    keep.append(Mote("pop", m.x, 0.0, 0.0, 0.0, t, F.FRAME))
                continue
            keep.append(m)
        self.motes = keep
        self.fx = [e for e in self.fx if t - e.born < e.life]
        for e in self.fx:
            if e.kind in ("ray", "chain") and t >= e.born:
                x = self.passing(e, t) + (10 if e.kind == "ray" else 15)
                for f in self.fish:
                    if id(f) not in e.seen and abs(f.x + self.sizes[f.kind][0] / 2 - x) <= F.NOTICE / 2:
                        e.seen.add(id(f))
                        self.notice_one(f, x, t)

    def notice_one(self, f, x, t):
        if f.state == "swim" and f.flake is None and t >= f.flee_until and f.look_until <= t:
            self.turn_to(f, x, t, 0.5)

    @staticmethod
    def passing(e, t):
        """Where a passing ray or chain's left edge is at ``t``."""
        speed = F.RAY_SPEED if e.kind == "ray" else F.CHAIN[0]
        return e.x + e.way * speed * (t - e.born)

    # -- the odd quiet moment (fx.EVERY) -------------------------------------------------------------
    def moment(self, t, kinds):
        """Called by the panel's screen each frame (never a preview's, never during the dive): when one is
        due and nothing has been pressed for ``fx.QUIET`` s, one of ``kinds`` happens. True if one began."""
        if self.next_moment is None:
            self.next_moment = self.on + self.rng.uniform(*F.EVERY)
        busy = any(e.kind in ("ray", "belch", "chain") for e in self.fx)
        if self.on < self.next_moment or t - self.pressed < F.QUIET or busy or not kinds:
            return False
        self.next_moment = self.on + self.rng.uniform(*F.EVERY)
        self.begin(self.rng.choice(sorted(kinds)), t)
        return True

    def begin(self, kind, t):
        rng, w = self.rng, self.w
        if kind == "burst":                                # bubbles break from under the rock
            spot = self._near(("rock",), rng.uniform(0, w))
            if spot is None or not self.bubbles:
                return
            for k in range(rng.randint(6, 8)):
                y = self.bed - rng.uniform(0, 2)
                rise = rng.uniform(7.0, 10.0)
                self.mote("bubble", spot[0] + rng.uniform(-3, 3), y, 0.0, -rise, t + k / 7, y / rise, rng.uniform(0, 6.28))
            self.notice(spot[0], self.bed, t)
        elif kind == "ray":                                # a manta glides across the top third
            way = rng.choice((1, -1))
            y = round(rng.uniform(0, max(0.0, (self.h - self.floor) / 3 - 5)))
            self.fx.append(Fx("ray", -20.0 if way > 0 else float(w), y, t, (w + 20) / F.RAY_SPEED, way))
        elif kind == "belch":                              # the vent's plume flares
            spot = self._near(("vent",), rng.uniform(0, w))
            if spot is None:
                return
            self.fx.append(Fx("belch", spot[0], spot[1], t, 8 * F.FRAME))
            if self.bubbles:
                for k in range(5):
                    self.mote("bubble", spot[0] + rng.uniform(-1, 1), spot[1] - 1, 0.0, -rng.uniform(4.0, 5.5),
                              t + 0.1 + k * 0.15, 1.75, rng.uniform(0, 6.28))
            self.notice(spot[0], spot[1], t)
        elif kind == "chain":                              # a siphonophore drifts past far above
            speed, life, _ = F.CHAIN
            way = rng.choice((1, -1))
            span = speed * life
            x = rng.uniform(0, max(0.0, w - 30 - span)) if way > 0 else rng.uniform(min(w - 30.0, span), max(span, w - 30.0))
            self.fx.append(Fx("chain", x, rng.randint(0, 2), t, life, way))

    def _roles(self):
        """Who does what about the food. Two fish eat each flake, one from each side; a few more circle
        the food; the rest keep cruising. (Everyone heading for one spot is a blob, not a swarm.)
        Returns the place in the ring of each circling fish: {id(fish): (place, of how many)}."""
        food = [f for f in self.flakes if f.y >= 5 or f.settled]      # left to flutter down a little first
        free = []
        for f in self.fish:
            if f.flake is not None and f.flake not in food:
                f.flake = None
            keen = f.state == "swim" and f.kind not in self.ignores and self._in_view(f)
            if keen and f.flake is None:
                free.append(f)
        busy = sum(f.flake is not None for f in self.fish)
        for flake in sorted(food, key=lambda k: -k.y):                 # the lowest flake first
            eating = [f for f in self.fish if f.flake is flake]
            while len(eating) < 2 and free and busy < EATERS:
                busy += 1
                f = min(free, key=lambda f: abs(f.x - flake.x) + abs(f.y - flake.y))
                free.remove(f)
                f.flake = flake
                f.side = -eating[0].side if eating else (-1 if f.x < flake.x else 1)   # -1: on its left
                eating.append(f)
        circling = free[:RING] if food else []
        return {id(f): (k, len(circling)) for k, f in enumerate(circling)}

    def _swim(self, f, t, dt, place):
        width, height = self.sizes[f.kind]
        deepest = max(0.0, self.h - self.floor - height)
        f.close = False
        if f.state == "arrive":                                  # it plunges in, slows near its lane, shakes itself off
            if f.born is None:                                   # (one from before 2.6.0's splash: from here)
                f.born, f.y0 = t, f.y
            age = t - f.born
            y = F.plunge(f.y0, min(f.lane, deepest), age)
            f.vx, f.vy = 0.0, (y - f.y) / dt
            f.y = y
            if age >= F.SPLASH_DOWN:
                turn = int((age - F.SPLASH_DOWN) / F.SHAKE_OFF)
                f.direction = -f.first if turn % 2 == 0 else f.first    # the other way, back, the other way...
                if turn >= 3:
                    f.state, f.lane, f.direction, f.turned = "swim", f.y, f.first, t
            return
        if f.startle_at is not None and t >= f.startle_at:       # a tap's startle has reached it
            f.flee_until, f.scared_until = f.startle_at + FLEE, f.startle_at + SCARED
            f.startle_at, f.flake = None, None
        looking = (f.state == "swim" and f.flake is None and place is None and t >= f.flee_until
                   and f.look_from <= t < f.look_until)
        if looking and f.cruise is None:
            f.cruise = f.direction
        elif not looking and f.cruise is not None:               # it has looked: on its way again
            f.direction, f.cruise, f.turned = f.cruise, None, t
        if f.state == "leave":                                   # off the side, and gone (quickly when asked)
            want = (f.direction * max(18.0 if f.flick >= 0 else 12.0, f.speed * 3), 0.0)
        elif t < f.hide_until and f.hide is not None:            # a clownfish tucked into its anemone
            tx, ty = f.hide[0], min(deepest, max(0.0, f.hide[1]))
            dx, dy = tx - f.x, ty - f.y
            far = math.hypot(dx, dy)
            pace = min(16.0, far * 5)
            want = (dx / far * pace, dy / far * pace) if far > 0.05 else (0.0, 0.0)
            f.flee_until = max(f.flee_until, t)
        elif t < f.flee_until:
            want = f.away
        elif f.flake is not None:                                # to its side of the flake, then nibble
            tx = f.flake.x - width - 0.5 if f.side < 0 else f.flake.x + 1.5
            ty = min(deepest, max(0.0, f.flake.y - height / 2))
            dx, dy = tx - f.x, ty - f.y
            far = math.hypot(dx, dy)
            pace = min(12.0, far * 4)
            want = (dx / far * pace, dy / far * pace) if far > 0.05 else (0.0, 0.0)
            if far < 2.5:
                f.close = True
                if abs(f.vx) < 2.5 and t - f.turned >= 0.6:      # facing the food, once it has slowed down
                    f.direction, f.turned = (1 if f.side < 0 else -1), t
                f.flake.bitten += dt
                if f.flake.settled and t - f.kick >= 1.0:        # nibbling on the bottom kicks up a little sand
                    f.kick = t
                    self.puff(f.flake.x, t, small=True)
        elif place is not None:                                  # circling the food
            food = [k for k in self.flakes if k.y >= 0] or self.flakes
            cx = min(self.w - 10.0, max(10.0, sum(k.x for k in food) / len(food)))
            cy = min(deepest - 4, max(4.0, sum(k.y for k in food) / len(food)))
            angle = t * 0.9 + place[0] * 2 * math.pi / place[1]
            tx = cx + min(9.0, self.w / 5) * math.cos(angle) - width / 2
            ty = cy + min(5.0, self.h / 6) * math.sin(angle) - height / 2
            dx, dy = tx - f.x, ty - f.y
            far = math.hypot(dx, dy)
            pace = min(9.0, far * 3)
            want = (dx / far * pace, dy / far * pace) if far > 0.05 else (0.0, 0.0)
        elif looking:                                            # turned to look at something, nearly still
            f.direction = 1 if f.look_x > f.x + width / 2 else -1
            want = (f.direction * 0.4, (f.lane + f.bob * math.sin(t * f.beat + f.phase) - f.y) * 1.5)
        else:                                                    # cruising along its lane, bobbing a little
            want = (f.direction * f.speed, (f.lane + f.bob * math.sin(t * f.beat + f.phase) - f.y) * 1.5)
        if f.flake is not None or place is not None:             # round the food, fish keep out of each other's way
            for other in self.fish:
                if other is not f and (other.flake is not None or other.state == "swim"):
                    ow, oh = self.sizes[other.kind]
                    dx = (f.x + width / 2) - (other.x + ow / 2)
                    dy = (f.y + height / 2) - (other.y + oh / 2)
                    if abs(dx) < (width + ow) / 2 and abs(dy) < (height + oh) / 2 + 1:
                        want = (want[0] + (3.0 if dx >= 0 else -3.0), want[1] + (5.0 if dy >= 0 else -5.0))
        ease = min(1.0, 5 * dt)                                  # it turns; it doesn't snap round
        f.vx += (want[0] - f.vx) * ease
        f.vy += (want[1] - f.vy) * ease
        f.x += f.vx * dt
        f.y += f.vy * dt
        f.y = min(deepest, max(0.0, f.y))
        if (not f.close and not looking and abs(f.vx) > 2.5 and (f.vx > 0) != (f.direction > 0)
                and t - f.turned >= 0.6):
            f.direction, f.turned = (1 if f.vx > 0 else -1), t    # (not at every little change of mind)
            if f.y >= deepest - 1 and t - f.floor_puff >= 4.0:   # turning just above the floor stirs it up
                f.floor_puff = t
                self.puff(f.x + width / 2, t, small=True)
        cruising = f.state == "swim" and f.flake is None and place is None and t >= f.flee_until
        if f.state == "leave":
            if f.x > self.w + 1 or f.x < -width - 1:
                self.fish.remove(f)
        elif cruising:                                           # off one side, a wait, and in at the other
            if f.direction > 0 and f.x > self.w + f.gap:
                f.x = -float(width)
            elif f.direction < 0 and f.x < -width - f.gap:
                f.x = float(self.w)
        else:                                                    # busy with food or startled: stays in the tank
            f.x = min(self.w - width + 2.0, max(-2.0, f.x))
