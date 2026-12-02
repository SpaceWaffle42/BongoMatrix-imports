# Aquarium for Bongo Matrix

A tank of fish. Leave it alone and they swim, and food drops in by itself now and then; or feed them, tap the glass, drop a fish in or let one
swim off. Something calm to have on between the useful screens.

Version 2.6.0, by spacewaffle42. MIT licence.

## Two looks

| Look | What it shows |
|---|---|
| **Reef** | Bright water with sunbeams swaying down from a shimmering surface; sand with pebbles and shells, a shaded rock, pale coral, a sea fan, an anemone, and weed of three kinds swaying behind and in front of the fish; bubbles; four kinds of bright fish (clownfish, yellow tang, puffer, minnow) |
| **Deep** | Very dark water with a faint light from far above and marine snow drifting down; dark rock and silt with a chimney glowing at its mouth, anemones and tube worms whose tips glow in turn, a sea pen in front with lights running up it; bubbles; jellyfish, an anglerfish whose lure lights the water, lantern fish. Everything that glows is in the `glow` colour |

The scenery is drawn for the 64 x 32 panel and fits any other size: the water fills the height, and the
seabed runs along the bottom. The rocks and weed are spread to the width, from an arrangement for 64 wide
or, from 96 wide up, one with more pieces for 128 wide. On a panel under 24 tall the scenery keeps low
(no anemone or sea fan, shorter weed) and the fish swim in the clear water above it. Nothing is stretched
but the soft water.

## From one look to the other

When a Deep screen comes straight after a Reef one, the view sinks for four seconds: the reef rises out of
sight, the water darkens, specks stream upwards, and the Deep comes up from below. From the Deep to
the Reef it rises the same way. (Only when one comes straight after the other on the panel, at the
same size; a preview just shows the look.)

## Feeding by itself

Food drops in by itself **8 times a day**, at random times that are at least **45 minutes apart**. The
times are different every day. There is nothing to set. If one comes round while another screen is on,
the food drops in when the Aquarium is next on, but never sooner than 45 minutes after the last.

## Playing with it

While the Aquarium is on the panel, the dashboard's Now page shows four buttons under the picture:

| Button | What happens |
|---|---|
| **Feed now** | Flakes of food drop in and flutter down. Up to four fish eat at a time, two to a flake, a few more circle, and the rest carry on until there is room. In the Deep it is glowing "snow": the lantern fish come for it, the jellyfish take no notice, and the angler stays where it is. On the Reef each flake makes a small pair of ripples as it touches the surface, and a fish that finishes one lets out a bubble. In the Deep each flake twinkles as it comes in at the top |
| **Tap the glass** | A knock lands somewhere in the middle of the water: a ring spreads on the glass and the tank shakes by one LED (not on a panel under 24 tall). Fish near it dart away at once, the rest as the startle spreads, and fish far off just turn to look; a couple of seconds later they peek back. The puffer puffs up, minnows dart off together, a clownfish near the anemone hides in it for 3 seconds. Sand puffs up under the knock and a few bubbles come loose from the rock or coral. In the Deep the ring is light: every glowing fish and the sea pen flare, lantern fish go dark for half a second then flare, jellyfish shoot upwards leaving sparkles, the angler stays put and its lure flares, silt puffs up and the vent lets go a few glowing bubbles |
| **Add a fish** | One more plunges in at the top (up to 10), slows near its depth, and shakes itself off (turns one way, the other, and back) before swimming. On the Reef: a splash of foam on the top rows, spray, ripples and a trail of bubbles. In the Deep: a soft bloom of light from above, a glowing wake behind it, and its own light comes in bright. Fish nearby turn to look |
| **Remove a fish** | The newest one in view flicks its tail and swims off the side quickly, leaving bubbles and a little foam (Reef) or a fading glowing wake (Deep). It doesn't come back (down to 1) |

A fish nibbling food on the seabed, or turning just above it, kicks up a little puff of sand or silt.
Each effect is over in about 3 seconds. Pressing a button again and again is fine: the same button counts
at most every quarter second, the tank never shakes harder or the lights flare brighter than once, at most
two rings show at once, and there are only so many bubbles and sparkles (48, or 24 on a short panel): past
that, new ones just aren't made.

**None of this is needed.** Nothing gets hungry, nothing sulks and nothing dies. A tank nobody touches
for a year looks the same as it did on the first day.

The buttons need a Matrix that has module buttons. On an older Matrix the module still works as a
tank to watch.

## Quiet moments

Every 3 to 6 minutes of the Aquarium being on the panel (counted across its turns), something happens by
itself, one at a time and over in 10 seconds at most: on the Reef a burst of bubbles from under the rock,
or a manta ray gliding across the top (not on a panel under 24 tall); in the Deep the vent's chimney
belches, or a glowing chain (a siphonophore) drifts past far above. Fish nearby turn to look. A moment never
comes within 20 seconds of a button (or of food or a fish arriving by itself), during the dive between the
looks, or in a dashboard preview. With `bubbles` off there is no bubble burst.

The `moments` setting switches these off. **It doesn't switch off** anything a button does (the ring,
shake, splash, wake, flares and the rest above), the puffs when a fish nibbles or turns on the seabed, the
touches when food drops in by itself, the fish arriving or leaving when `fish` is changed, or the scenery's
own movement (sunbeams, weed, bubbles, glowing worms). Those all follow something happening in the tank.

## Installing

In the Matrix's dashboard: **Settings > Modules > Import**, then choose this .zip.
The Matrix draws each look on a test screen first, and asks you to tick that you trust the author.
If you have version 1 installed, importing this one updates it.

## Settings

| Setting | What it does | Default |
|---|---|---|
| `fish` | How many fish (1 to 10). Change it and, next time the Aquarium is on, new fish drop in at the top, or fish swim off the side, one at a time, until there are that many. Every Aquarium screen of the same look shares one tank, so give them the same number | 5 |
| `bubbles` | Columns of bubbles rising (a drawing, `reef_bubbles` / `deep_bubbles`). Off, the effects make no bubbles either (none knocked loose, no trail, no burst) | on |
| `moments` | Now and then something happens by itself (see Quiet moments) | on |
| `water` (Reef) | The colour of the water at the surface: the whole water, sunbeams and all, is turned to it. (`#0A3A66`, the default before 2.5.0, is drawn as `#2A8AC8`) | `#2A8AC8` |
| `glow` (Deep) | The colour of everything that glows | `#7FFFD4` |

## Internet and files

No internet. It keeps one small file, `tank.json`, in its own working folder: which fish are in each
tank (so the ones you added are still there after a restart) and when food last dropped in by itself.
Removing the module removes the file.

## The pictures

Everything you see is an **Animator project**: the same files the Matrix's Animator opens and saves.
The fish are in `art`, the scenery in `art/scenery`:

| File | What it is |
|---|---|
| `reef_water` | The Reef's water: a gradient, a layer of sunbeams and a layer of surface shimmer, both adding light (48 frames). Drawn in the default blue; the `water` setting turns it |
| `reef_sand` | The sand, 64 wide; it repeats along the bottom |
| `reef_rock`, `reef_coral`, `reef_fan`, `reef_anemone` | Behind the fish |
| `reef_kelp`, `reef_weed`, `reef_grass` | Weed that sways, tall to short (a short panel uses a shorter one) |
| `reef_front` | Weed in front of the fish, darker so the fish stay the brightest |
| `deep_water` | The Deep's water: a gradient, the faint light from above, and marine snow on a Glow layer (64 frames) |
| `deep_floor`, `deep_rocks`, `deep_vent`, `deep_anemone`, `deep_worms` | The seabed, behind the fish |
| `deep_pen` | The sea pen, in front of the fish |
| `reef_bubbles`, `deep_bubbles` | A column of bubbles rising, 32 tall, looping top to bottom; a few go across the tank. The Deep's are magenta: the `glow` colour |
| `reef_bubbles_tall`, `deep_bubbles_tall` | The same, 64 tall, for a panel over 40 tall, so a bubble rises the whole way up |

The effects are in `art/fx`. Each plays once from its start, except the ray and the chain, which loop while they pass (83 ms a frame unless noted):

| File | What it is |
|---|---|
| `reef_fx_ring`, `deep_fx_ring` | The ring a tap leaves on the glass, 11 x 9, 5 frames (a panel under 24 tall shows the first 3). The Reef's adds pale light; the Deep's is on a Glow layer |
| `reef_fx_crown` | A fish splashing in: foam on the top 3 rows, 9 x 3, 6 frames |
| `deep_fx_bloom` | A fish coming down into the Deep: a soft arc of Glow at the top, 11 x 3, 8 frames |
| `reef_fx_puff`, `deep_fx_puff` | A puff of sand or silt, 7 x 4, 6 frames of 100 ms; the last two on a layer at 50 %. The Deep's has a Glow speck or two |
| `reef_fx_ray` | The passing manta, 20 x 7, 2 wing frames of 250 ms on a layer at 35 % |
| `deep_fx_belch` | The vent's belch, 7 x 8, 8 frames: a plume that adds light, and Glow |
| `deep_fx_chain` | The passing chain, 30 x 3, 4 twinkle frames of 200 ms on a Glow layer |

Single LEDs that move (bubbles, spray, sparkles, grains of sand) are drawn by the code, in the look's own
colours: the Reef's two bubble colours and foam on the `water` colour; the Deep's in the `glow` colour.

The scenery all loops in step: the Reef's in 6 seconds (48 frames of 125 ms), the Deep's in 8 (64 frames).
Keep a changed piece to the same frames and timing and it stays in step with the rest.

**Glow.** Pure magenta (`#FF00FF`) is the Deep's `glow` colour, and darker magenta (`#800080`: red and blue
the same, no green) is that colour, darker. A layer named **Glow** whose mode is "Adds light", drawn in
magenta, is light in the `glow` colour, added onto the water round it, so it brightens what is behind
rather than covering it. Other layers that add light (the sunbeams, the vent's plume) are added as light too.

The drawings were made with the Animator's own tools, by a script that drives the Animator page (it is
not part of this .zip). Opening any of them in the Animator shows its layers.

## Adding your own fish

The fish are **Animator projects** in the `art` folder: the same files the Matrix's Animator opens and
saves. To change one, open it there (Animator > More > "Open a drawing file…"), edit it, and download
the project file back into `art`.

To add one, draw it in the Animator facing right, with **two frames** (the tail in two positions), on a
canvas the size of the fish: the ones here are 5 to 9 LEDs wide. Save the project file into `art` with a
name starting `reef_` to join the Reef or `deep_` for the Deep. Pure magenta (`#FF00FF`) is swapped for
the Deep look's `glow` colour.

A fish can have a second picture for when it is startled: a project of the same name in `art/scared`
(the puffer has one). It can be a different size.

Put the file in the folder before you zip and import the module (an installed module's folder can't be
changed). The tank starts with the kinds dealt out in file-name order, and **Add a fish** drops in
whichever kind there are fewest of.

## For people writing their own module

This is the example to read if your module needs pictures, things that move by themselves, or buttons.
- `art.py`: the pictures are Animator projects in `art`; nothing is exported from them. It takes a drawing
  apart into what is drawn, the light it adds and its Glow, reading the project's text itself (the
  Matrix's `bongo.sprites` gives the layers already put together), and falls back to `bongo.sprites` if a
  file won't read that way. `sprites.py` flips and tints the fish.
- `scenery.py`: scenery that loops, fitted to the panel's size and put together once per frame of the loop,
  so drawing a frame on the panel is a copy and a paste. Shown by time with `bongo.sprites`.
- `fx.py`: effects that last a few seconds (a list of drawings in progress and a capped pool of moving
  LEDs), worked out from the time since they began, so they look the same at any frame rate. Every random
  choice comes from the tank's own random numbers: `tank.SEED` makes the panel's tank repeatable.
- `world.py`: the fish, with no drawing in it. `step(t)` is told the time and moves everything on from
  the last time it was told, in small steps, so a slow frame never makes a fish jump.
- `tank.py`: drawing, and `act(name)`, which the Matrix calls when a button is pressed. It only notes
  what was asked; the next frame does it. The tank is kept at module level, because the Matrix
  builds a new screen object every time the module's turn comes round.
- `keep.py`: a small file in the working folder, written only when something changes and replaced
  whole, so a power cut can't leave half of one.
- `__init__.py`: `actions=` is passed only if the Matrix knows about buttons, so the module still
  imports on an older one.
- A dashboard preview can ask for any moment, real or made up, so each preview (`ctx.preview`) gets a
  tank of its own and only the screen on the panel moves the real one.
