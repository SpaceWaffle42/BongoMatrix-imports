"""The effects in the tank (2.6.0): what a tap, a splash, food and the odd quiet moment leave behind.

Like ``world.py`` this only keeps track of things (no drawing: that is ``tank.py``). Two short lists live on
the ``World``: ``fx``, the effects in progress that are drawings (a ring on the glass, a splash crown, a puff
of sand, a ray passing...), and ``motes``, single LEDs that move (bubbles, spray, sparkles, sand grains).
Neither is ever saved: they last a few seconds at most, and a long gap in time clears them.

Everything is worked out from the time since it began, so it looks the same at any frame rate, and every
random choice comes from the world's own ``rng`` (seed it, and the same presses give the same frames).
"""
import math

POOL, POOL_SMALL = 48, 24  # motes at once (24 on a panel under 24 tall); when full, a new one just isn't made
RINGS = 2                  # rings on the glass at once: a third replaces the oldest
FRAME = 1 / 12             # one frame at the Aquarium's 12 fps (the drawings' 83 ms)
SHAKE = 0.25               # s the tank shakes after a tap (1 LED: +1, -1, +1)
RATE = 0.25                # s: the same button again sooner than this is let go
QUIET = 20.0               # s after a button (or a fish or food coming by itself) before a moment may come
EVERY = (180.0, 360.0)     # s of the Aquarium being on between moments (counted across its turns)
WAVE = 60.0                # px/s: how fast the startle spreads from a tap
NEAR, FAR = 12.0, 48.0     # px: fish this near dart at once; beyond FAR they only turn to look
NOTICE = 20.0              # px: fish this near something happening turn to look at it
RAY_SPEED = 15.0           # px/s: one speed for every panel, so the widest (128 + the ray) is crossed in under 10 s
CHAIN = (4.0, 9.0, 1.5)    # the passing chain: px/s, how long it shows, and its fade in and out (s)
SPLASH_DOWN = 1.0          # s of the plunge, then...
SHAKE_OFF = 0.25           # ...it faces one way, the other, and back, this long each


class Fx:
    """An effect that is a drawing: ``kind`` (ring, crown, bloom, puff, ray, belch, chain), where, since
    when, for how long (s) and, for a ray or a chain, which way it goes."""
    __slots__ = ("kind", "x", "y", "born", "life", "way", "small", "seen")

    def __init__(self, kind, x, y, born, life, way=1, small=False):
        self.kind, self.x, self.y, self.born, self.life, self.way, self.small = kind, x, y, born, life, way, small
        self.seen = set()          # (a passing ray or chain) the fish that have looked up at it


class Mote:
    """One LED that moves: ``kind`` is bubble, pop, spray, fleck, foam, sparkle, twinkle or grain."""
    __slots__ = ("kind", "x", "y", "vx", "vy", "born", "life", "phase")

    def __init__(self, kind, x, y, vx, vy, born, life, phase=0.0):
        self.kind, self.x, self.y, self.vx, self.vy, self.born, self.life, self.phase = kind, x, y, vx, vy, born, life, phase


def flare(age):
    """How strongly a light shows ``age`` s after a flare: twice as bright for 0.25 s, easing back to normal
    by 1.5 s. 1 before and after."""
    if age < 0 or age >= 1.5:
        return 1.0
    if age < 0.25:
        return 2.0
    p = (age - 0.25) / 1.25
    return 2.0 - p * p * (3 - 2 * p)


def arrival(age):
    """A new Deep fish's light: half as bright again as it comes in, easing to normal over 1.5 s."""
    if age < 0 or age >= 1.5:
        return 1.0
    p = age / 1.5
    return 1.5 - 0.5 * p * p * (3 - 2 * p)


def plunge(y0, lane, age):
    """Where a fish dropping in is ``age`` s after it went in at ``y0``: fast, then slowing near its lane."""
    return y0 + (lane - y0) * (1 - math.exp(-2.2 * max(0.0, age)))
