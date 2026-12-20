# Effects: particles, flames, shadows, the marks of a battle

[Documentation](README.md) · Rendering and presentation

This page says how the game makes and draws its effects:
- the particle pool every puff, dust and sparkle comes from, and the templates that fill it;
- the effects that keep their own slots: damage numbers, the staff's hits, the ground rings, the projectiles, the
  level-up glows;
- the map's effect props: the flames, the spinning props, the smoke (on this page a map prop is any placed model of a
  special kind; where [MAPS.md](MAPS.md) and [VIEW.md](VIEW.md) say just "props" they mean those of `MODEL_KIND_PROP`,
  the trees and the like);
- how each one is created, how long it lives, what happens when its slots are full, how it is drawn and how it picks its
  frames;
- where its art is, and what an edit of it can change.

It is for anyone who changes an effect, its art or its numbers, or ports the game's drawing.

**Where to find the rest.** [VIEW.md](VIEW.md) describes the frame the effects are drawn into (the camera, the matrices,
the display lists), [BATTLE.md](BATTLE.md) the battle that spawns the damage numbers, the rings and the projectiles,
[MAPS.md](MAPS.md) the map files whose placed models include the effect props. [ASSETS.md](ASSETS.md) describes how the
art is built from its PNGs; [CATALOGUE.md](CATALOGUE.md) lists it.

**How it is known.** Each statement says:
- **read from the code** (the default): from the C this source builds;
- **counted**: over the typed map sources (`assets/world/maps/*/*.maprecords.inc.c`, written by `./configure`);
- **measured**: in ares, on the original ROM or on a test build where one is named.

**On this page:** [Where it lives](#where-it-lives) · [The frame](#the-frame) · [The particle pool](#the-particle-pool)
· [The flames](#the-flames) · [The spinning props](#the-spinning-props) · [The shadows](#the-shadows) · [The battle's
marks and the effects with slots of their own](#the-battles-marks-and-the-effects-with-slots-of-their-own) · [The
art](#the-art) · [Changing the effects](#changing-the-effects) · [Limits](#limits)

## Where it lives

| File | What |
|---|---|
| `src/graphics/dust.c` | the particle pool: `gDust[0x100]`, `ResetDust`, `SpawnDust`, `DrawDust`, `LoadDustTexture`; its default list `gDustDefaultGfx` and the mask table `gTexMaskSides` |
| `src/graphics/effects.c` | the effects with slots of their own and the templates of most particles: `ResetEffects`, `UpdateEffects`; the running dust, the smoke puffs, the sparkle bursts, the damage numbers, the staff's hits, the ground rings, the projectiles, the glows |
| `src/world/map.c` | the map's effect props: `DrawFlames`, the spinning props, the two dust emitters (`UpdateDustEmitter`, `TickDustEmitter`) and their templates; `SortMapModels` sorts the placed models into them |
| `src/world/spirits.c` | the spirits' sparkles: `UpdateSpiritSparkles`, `DrawSpiritSparkle` and the sparkle's frames |
| `src/world/map_tables.c` | the flames' lists and frame tables, the map dust's and the second dust's lists; it includes their art |
| `src/system/main.c` | the field loop, which resets the effects on a map's load and draws them each frame |
| the spell bank (`assets/battle/effects/`) | the particles' textures and lists (puff, burst, ring, glow, staff hit), the projectiles' models, animations and materials, `gParticleColours` |
| `assets/world/effects/` | the flames', the map dust's, the second dust's and the spirit sparkle's art as PNGs, written by `./configure`: the records files map_tables.c and spirits.c include |
| `src/graphics/effects.h`, `src/graphics/graphics_types.h`, `src/system/system_types.h` | the slots' records (`DustEmitter`, `SmokeTimer`, `SparkleBurst`, `StaffHitSlot`, `GlowSlot`, `ProjSlot`, `GroundRing`), `Dust`, `EFFECT_MATRIX_LIMIT` |

## The frame

The field loop (`src/system/main.c`) resets every effect when a map loads: `ResetEffects` clears the slots of
`src/graphics/effects.c` (the running-dust emitters, the smoke timers, the sparkle bursts, the staff's hits, the glows,
the damage numbers, the projectiles, the rings) and `ResetDust` the particle pool. Each frame `BuildFrame` draws, in
this order:
1. the map (`DrawMapFrame`): its geometry and the spinning props; it also sorts the placed models of the tiles it draws
   (`SortMapModels`), which collects the flames and the translucent models and runs the smoke's timers and the dust
   emitters;
2. Brian, the NPCs, the map's objects;
3. the translucent models, the scrolling textures (`MODEL_KIND_SCROLLING` to `_4`) and then the flames
   (`DrawMapTranslucent`, which calls `DrawFlames`);
4. the enemies and the boss;
5. `UpdateSpiritSparkles`, which spawns the spirits' sparkles into the pool;
6. the shadows (below);
7. `DrawDust`, the particle pool;
8. `UpdateEffects`: it spawns the running dust and the smoke puffs and the queued sparkle bursts into the pool (drawn
   next frame), then draws the staff's hits, the glows, the rings, the projectiles and the damage numbers;
9. the screen fade, the dialogue box and the HUD.

The particles, the staff's streaks and the glows take a matrix of the frame's matrix area (`dyn->drawMtx`) only while
`gMatrixHead < EFFECT_MATRIX_LIMIT` (486): past it they are updated but not drawn that frame. A projectile's model is
tested once, then takes one matrix for each part; the rings, the flames and the spinning props take theirs without the
test ([VIEW.md](VIEW.md), the matrix area).

## The particle pool

`gDust` holds 0x100 particles of 0x40 bytes (`Dust`); `gDustCount` counts the live ones. A particle is live while its
`frames` is not zero.
- **Created:** `SpawnDust(template)` copies the template into the first free particle and returns it; with all 256 live
  it returns NULL and the particle is not made (no caller tests it). A spawner fills a template (a static one, or a
  local copy of one: the sparkle bursts) with the place, size, velocity or texture of this particle, then spawns it.
- **Lifetime:** `DrawDust` counts `frames` down by one each frame before drawing, so a particle lives the template's
  `frames` frames.
- **Update:** the template's `update` function runs each frame, after the texture load and before the particle's matrix.
  What it does depends on the particle (the table below): most move it, some scale it or pick its next texture, and each
  sets the environment colour (its alpha) the particle's list draws with. A particle without one gets `gDustDefaultGfx`
  (a decal through the 2-cycle pipeline) instead.
- **Drawn:** a billboard facing the camera (`BuildLookAtMatrix`, turned by `roll`, scaled by `scaleX` and `scaleY`), or,
  with `flags & 1`, a matrix along its velocity scaled by `scaleX`; then its list `dustDL`. The texture is loaded only
  when its address differs from the last live particle's, drawn or not (`LoadDustTexture` with its format, width, height
  and clamps; only the address is compared): particles of one kind next to each other in the pool share one load.
- **Texture formats** (`texFmt`, `LoadDustTexture`): `DUST_TEX_` RGBA16, RGBA32, I8, IA8, I4, IA4, CI4 and CI8 (the
  colour-indexed ones with the RGBA16 lookup on). Each side's mask is the index of the first `gTexMaskSides` entry (2,
  4, 8 ... 128) not smaller than the side, plus one: the log2 of the side rounded up to a power of two.

### What the pool's particles are

| Particle | Spawned by | Template, texture | Lives | Update: what changes |
|---|---|---|---|---|
| the running dust | `SpawnRunningDust`, from the emitter `StartDustEmitter` starts when Brian goes into a slide (`BrianState_Walk`, `BrianState_Run`); and `BrianFieldMovement` (`src/actors/player.c`) at the start of a run: 7 puffs, one each time the run's timer (30 when the run starts) is a multiple of 4 | `gRunDustTemplate`, the puff (16 x 16 I8) | 12 frames | `UpdateRunDust`: moves and slows (x and z 0.8, y 0.9 a frame); size and alpha from `gRunDustScales` and `gRunDustAlphas` by the frames left |
| the smoke | `UpdateSmokeTimers`, for the smoke sources (map models of `MODEL_KIND_SMOKE`) | `gFadingPuffTemplate`, the puff | 45 frames | `UpdateLevelUpPuff`: drifts up (0.1, 0.25 and 0.05 a frame in x, y and z), grows (0.08 a frame); colour the fog's plus 0x40 each, alpha `gLevelUpPuffAlphas` by the frames left (in, hold, out) |
| a queued burst's sparkle | `UpdateSparkleBursts`, from a burst `QueueSparkleBurst` queued (the spells, `src/battle/spells.c`; `src/actors/npc_enemy.c`) | `gBurstTemplate`, the burst (16 x 16 I8) | 20 frames | `UpdateSparkle`: starts on a sphere of the burst's size around its centre and moves in (0.03 of its offset, slowing 0.9 a frame), turns 22.5 degrees a frame; the burst's colour from `gParticleColours`, alpha 0xDC and 0x20 on alternate frames; size 1.3 for its first 10 frames, then 1.0 |
| an immediate burst's sparkle | `SpawnSparkleBurst` (the spells): 15 at once | `gBurstDustTemplate`, the burst | 20 frames | `UpdateBurstSparkle`: flies out from the centre (slowing 0.8 a frame); the rest as above |
| a spirit's sparkle | `UpdateSpiritSparkles`, for each spirit of the submap not yet found | `sFx` (spirits.c), `gSparkleFrames` (four 16 x 16 I8 frames) | 30 frames | `DrawSpiritSparkle`: rises (0.3 a frame) with a sideways wobble; colour `gSparkleEnvColors[frames & 1]`: the same purple at alpha 0xDC and 0x78 on alternate frames (`frames` is the particle's count of frames left) |
| the map dust | `UpdateDustEmitter`, for a map model of `MODEL_KIND_DUST_PUFFS` | `gMapDustTemplate`, `gMapDustTextures` (8 CI8 32 x 32: a fiery burst with embers) | 35 frames | `UpdateFallingParticle`: thrown up (the template's vy 15) and pushed along the model's angle, pulled down 0.9 a frame: an arc; alpha 220 or 120 by `gLavaFrames`' bit 0, a counter only map 29 (Boil Hole) advances |
| the second dust | `TickDustEmitter`, for a map model of `MODEL_KIND_DUST_TIMER` | `gDustEmitterTemplate`, `gDustTexture2` (8 x 16 RGBA16: a blue drop) | 15 frames | `UpdateArcParticle`: falls (its speed 0.2 a frame faster, half of it applied); alpha its frames left x 5 |
| the framed-puff sparkle | `SpawnSparkle` | `gSparkleTemplate`, `gSparkleTexture` and the three framed puffs (32 x 32 I4) | 12 frames | `UpdateFramedPuff`: a frame every 4 (`gFramedPuffTextures`), size and alpha by tables |

**Not drawn in the original:**
- **The map dust and the second dust** (counted): no map places a model of either kind in its model sets, though
  `LoadMap` sets their timers up and `SortMapModels` calls their emitters.
- **The framed-puff sparkle:** nothing calls `SpawnSparkle` (no code, table, data or assembly names it). Its first
  framed puff (`gFramedPuffTexture0`) would not be drawn even if something did: `UpdateFramedPuff` picks it only when
  `frames` reaches 0, on the particle's last draw, after that draw's texture load; the particle shows `gSparkleTexture`,
  then `gFramedPuffTexture2`, then `gFramedPuffTexture1`, four draws each.

Their art is in the catalogue with `not_known_drawn` and its reason ([CATALOGUE.md](CATALOGUE.md)).

### The emitters and timers that feed it

- **The running dust:** when Brian goes into a slide (the stick let go while he runs, or while he walks at a speed over
  1.0: `BrianState_Run`, `BrianState_Walk`), `StartDustEmitter(actor)` gives an emitter of `gDustEmitters` (8) a timer
  of 4 and the actor. `SpawnRunningDust` counts each live timer down and spawns a puff when the new value is odd (3,
  then 1): two puffs at the actor's feet, moving along its facing (0.7) and up (0.2). With every emitter busy the eighth
  is taken again (the search stops at it). At the start of a run, `BrianFieldMovement` spawns the same puff at Brian's
  feet, rising (0.2), while the run's timer counts down from 30: 7 puffs (above).
- **The smoke:** each frame `SortMapModels` calls `UpdateSmokeSource` for each placed model of `MODEL_KIND_SMOKE` on the
  tiles `DrawMapFrame` draws that frame (counted: 55 such models in 12 maps). It keeps a timer for those within 90
  degrees of the camera's view, at most 8 a frame, in one of two banks that swap each frame (`gSmokeTimers0`,
  `gSmokeTimers1`): a model that had a timer last frame keeps its count, a new one starts at 1, 5, 9 or 13 frames.
  `UpdateSmokeTimers` counts them down; at zero it spawns a smoke puff the size of the model's scale and starts the
  count again at 25.
- **The map dust** (`MODEL_KIND_DUST_PUFFS`): `LoadMap` sets the model's `index` to 0. Each frame `UpdateDustEmitter`
  adds one to it and, while it is 0 or more, spawns a particle with texture `index`
  (`gMapDustTextures + (index << 10)`), its size the model's scale x 10, pushed along the model's angle (2 x its scale).
  After texture 7 it sets `index` to a random -120 to -61: a wait of 61 to 120 frames, then textures 0 to 7 again. The
  first cycle after a load starts at texture 1, since the index is stepped before the test. Each particle keeps its
  texture: the eight frames of the picture are eight particles, one a frame.
- **The second dust** (`MODEL_KIND_DUST_TIMER`): `LoadMap` gives the model a random wait of 150 to 299 frames;
  `TickDustEmitter` counts it down and spawns one particle, then waits again.
- **The spirits' sparkles:** each spirit of the submap's list (`SetupMapSpirits`, from `gSubmapSpiritTable`) keeps an
  `animTimer`. Each frame it goes up by one. At the odd values 1, 3, 5 and 7 a sparkle is spawned with frame
  `animTimer >> 1` (all four frames, in order), one unit from the spirit at an angle that turns 22.5 degrees each cycle.
  After the sparkle at 7 the timer is set to a random -60 to -31, so the next one comes 32 to 61 frames later. A found
  spirit makes none.

## The flames

Map models of `MODEL_KIND_FLAME_0` and `_1` (0x11 and 0x12; counted: 42 of the first in maps 10, 13, 16, 21 and 24, 28
of the second in maps 14 and 24). `LoadMap` gives a model whose whole flags word is 0x11 to 0x14 a random `index` from 0
to 15 (counted: every flame the maps place has flags exactly 0x11 or 0x12); `SortMapModels` collects them
(`gFlameProps`, `gFlameCount`); `DrawMapTranslucent` calls `DrawFlames` once for each kind, after the translucent models
and the scrolling textures.
- **Drawn:** the kind's setup list once (`gFlameModelLists[kind - 0x11].setup`: the 256-colour palette, the combiner).
  Then, for each flame of the kind:
  - its frame is loaded (`gDPLoadTextureBlock`, CI8, width `gFlameTexWidths[kind - 0x11]`, height 32);
  - a matrix faces it to the camera's yaw at its place and scale;
  - its alpha is set (`gFlameAlphas[index & 3]`: 0x82, 0xDC, 0x78, 0xF0, a flicker), and the kind's quad is drawn (16 x
    23 or 16 x 32 units).
- **Frame selection:** frame `(index >> 1) & 7` of the kind's table (`gFlameFrameTables`): `DrawFlames` adds one to
  `index` each draw, so each of the 8 frames shows for two draws; the random start keeps neighbouring flames apart.
- **The art** (`assets/world/effects/flame_art.records.inc.c`, PNGs `Flame{0,1}Palette{n}`, `Flame{0,1}Frame{n}`): per
  kind, eight times a 256-colour palette, 0x200 zero bytes no code reads, and a 16 x 32 CI8 frame. All sixteen palettes
  are the same bytes; each kind's setup list loads only its first, so a colour change goes in `Flame{k}Palette0`.
- **Alignment:** the original has this art 4 bytes past an 8-byte boundary (after `gMapModelPaths`); its arrays are
  `u32`, the strongest alignment that keeps that place. Measured in ares: two test builds, one with the first kind's
  frames where the original has them and one with them moved onto 8-byte boundaries, each with the frames replaced by a
  pattern (columns 0 to 7 opaque, 8 to 15 transparent), draw the same pixels at map 13 in four frames 20 apart. So ares
  loads a texture from the address as given. What the console's RDP does with a texture address 4 past 8 is not measured
  here; the palettes' placement was not part of the test.

## The spinning props

Map models of `MODEL_KIND_SPINNING` (counted: 10 in maps 6, 11 and 19). `SortMapModels` calls `AddSpinningProp` for
each, at most 8 a frame, in two banks like the smoke's timers: a prop keeps its turn from the last frame, a new one
starts at a random eighth of a turn. `DrawSpinningProps` (from `DrawMapFrame`) turns each about the vertical by the
model's angle and spins it about its own z axis, 0.9 degrees a frame, then draws the model's geometry.

## The shadows

Every shadow is the same soft black disc, laid on the floor. While the actors are drawn, `AddShadow`
(`src/graphics/shadow.c`) only notes where each needs one. `DrawShadows` then draws them all, after the last actor and
before the dust.

| Whose | The disc's radius | Where |
|---|---|---|
| Brian | his collision radius (`collisionScale` times `scale`: 3.5) | under the point his root part records ([NPCS.md](NPCS.md#how-the-parts-become-a-figure), bit 1), at the height of the floor polled there: so it follows him, within a few units, when an animation carries his body from his place |
| an enemy, a boss | its collision radius | on the floor at its place, under a flying monster too; none for Mammon, nor for an enemy with no floor below |
| a person | 5 | at its place |
| a map object | 6 | at its place |
| a prop (trees and the like) | 8 | at its place |

A frame holds 64 at most, and a further one is left out without a sign.

- **The shape** is one flat square, 2 units on a side times the radius, turned so that its upward axis is the floor's
  normal (`MatrixFromDirection`). On uneven ground it lies on the plane under the actor's middle.
- **How it is mixed in.** The square is black. Its opacity is a 16 x 16 picture (I8: a quarter of a soft disc, mirrored
  both ways) times a second factor, which the game takes from the fog. `DrawShadows` sets the fog's range the other way
  round (`gSPFogPosition(far, near)`), and with the fog on the RSP writes each vertex's fog factor into its alpha. So
  that alpha is full where there is no fog and falls to nothing where the fog is full. **A shadow fades out just as the
  fog covers the floor it lies on.** Without this, black discs would show through the fog.
- **Where it shows.** It is a decal: drawn only where the depth already there is the square's own, within the RDP's
  tolerance. So it marks the floor, and not a foot or a wall in front of it. A renderer without decals needs a small
  depth offset, or has to lay the disc on the floor's own triangles.
- **What it leaves behind.** The fog stays turned round, and its colour black, for the rest of the frame. Nothing drawn
  later uses the fog, so the original never shows it; a change that draws something fogged after the shadows would.

## The battle's marks and the effects with slots of their own

| Effect | Slots | Started by | Lives | When the slots are full |
|---|---|---|---|---|
| damage numbers | 10 (`gDamageNumbers`) | `SpawnDamageNumber(target, kind, damage)`: the battle (`src/battle/spells.c`, `src/interface/hud_items.c`, `src/actors/npc_enemy.c`, `src/actors/player.c`) | 45 frames | the tenth is taken again |
| staff's hits | 32 (`gStaffHitSlots`) | `SpawnStaffHitEffect(x, y, z)`: Brian's staff hitting (`src/actors/player.c`) and an enemy's melee hit (`EnemyMeleeAttack`, `src/actors/npc_enemy.c`): 16 streaks | 10 to 17 frames | the streaks stop at the last slot, which is taken |
| ground rings | 4 (`gGroundRings`) | `SpawnBattleRing(type, x, y, z, radius)`, `StartGroundRing(index, ...)`: a battle's start and its turns (`src/battle/encounter.c`) | 20 or 12 frames growing, then 10 fading | the fourth is taken again |
| projectiles | 32 (`gProjSlots`) | `AllocProjectileSlot(anim, model, texture, colour, flags, ...)`: the spells (`src/battle/spells.c`); the status visuals (`UpdateStatusVisuals`), the healing item's and the Wings' light rings (`UseHealingItem`, `UseWings`; `src/interface/hud_items.c`); an enemy's death burst (`SpawnEnemyLandingBurst`) and the boss effect scripts (`UpdateBossEffectScript`; `src/actors/npc_enemy.c`) | the animation's frames, or looping | the thirty-second is taken again |
| level-up glows | 4 (`gGlowSlots`), one for each stat | `StartLevelUpEffect(stat)`: a stat rising (`src/actors/player.c`) | 25 frames | (one slot a stat) |

- **Damage numbers:** the digits (`count_digits`) of the absolute damage, over the target on screen (`WorldToScreen`).
  They stand at its height: a ground monster's height, a flying one's fly height, else 600 x its scale. For its first 15
  frames the number bounces (a sine of its age). Numbers over one target stack, each 5 pixels higher and half a digit's
  width to the left. Each digit is a 128 x 10 RGBA16 sheet's cell (`gDigitSheet`) drawn as a rectangle, 12 x 16 pixels
  with `DIGITS_LARGE`, else 8 x 10; the colour by the kind: `DIGITS_DAMAGE` white, `DIGITS_HP` green, `DIGITS_MP` blue,
  `DIGITS_CRITICAL` red.
- **Staff's hits:** 16 streaks from the hit in random directions (3 to 6 units a frame, slowing 0.6 a frame), each drawn
  along its velocity and stretched by the distance it has gone; alpha 250 and 150 on alternate frames, fading over the
  last 8.
- **Ground rings:** 16 points on a circle, each at the height of the floor under it (a floor more than 40 units off
  keeps the ring's height); phase 1 grows the ring (a quarter sine) over its type's duration, phase 3 fades it over 10
  frames; it then holds (phase 2) until `StartGroundRing` fades it.
  - **They float.** `DrawGroundRings` takes each point 5 units above its floor. From point to point runs an upright
    band, 3 units high with its middle at those 5, about half Brian's height, and 2 units inside the line between the
    two points, so neighbouring bands cross at the joints. (Measured: the battle circle's points are 104 from its
    middle, the middles of its bands 100 and their ends 102.) So a ring passes in front of the legs of whoever stands
    behind it, and comes out of a wall half-way up and not at its foot (seen).
  - **The look.** The band's picture is an 8 x 8 I8 strip (`gRingTexture`): white at its heart, with the type's colour
    at its edges ("How an effect gets its colour", below): yellow for the battle's circle, red for an enemy's turn, blue
    for Brian's. The circle grows in 20 frames, a turn's ring in 12. Its opacity changes between 255 and 150 from one
    frame to the next, so the ring shimmers.
- **Projectiles:** a slot holds an animation (`gProjAnims`), a model (`gProjGfx`) and a material (`gProjModelDefs`: 16
  or 32 square, I8 or CI8 on one of four palettes, scrolling, frames picked by age, mirrored or placed as a reflection:
  `PROJ_TEX_`), a colour from `gParticleColours` and flags (`EFFECT_LOOPS`, `_FLICKERS`, `_ALONG_VELOCITY`,
  `_CULLS_BACK`, `_LIT`, and `_FADES_IN`, over its first 8 frames; every one that does not loop fades out over its last
  7). `DrawProjectiles` draws each through `DrawProjectileModel`; a CI8 material's palette is loaded only when it
  differs from the last.
  - **Holders keep pointers into the pool.** A spell writes its model's place every frame (`UpdateSpells`) and a status
    visual keeps its row (`statusFx`), with no check that the slot is still theirs. A slot changes hands under its
    holder in two ways: the holder's own model has ended, which frees it (below), or the pool is full and the
    thirty-second slot is taken again.
  - **The spells can fill it.** Boosted Fire Ball Lv3 (fire 5) fires five shots a frame apart, each trailing a piece
    every frame that lives 8 frames: up to 40 at once by the records, so its trail loses pieces once all four elements
    are at 50. In ares one cast of it filled all 32 slots and took the thirty-second again 9 times.
  - **A model can end before its spell.** Water Pillar's at all three levels (water 0's `gEffectModels[53]`, water 1's
    and 4's `gEffectModels[20]`, all animation 23: 25 frames, not looping) ends 5 frames before the spell's 30, which
    can still hit. Two more spells outlive their model: wind 10 (40 frames of its 45) and earth 6 (35 of its 58). (Water
    6 and water 10 would, but each ends at its own hit first.)
  - **Such a spell carries the next effect along.** It goes on writing its place into the slot, so whatever effect takes
    the slot next is drawn at the spell's place until one of the two ends. Wind 10 does this to itself: it drops a trail
    piece every 5 frames, the next piece takes the freed slot when no lower one is free, and that piece travels with the
    spell instead of staying where it was dropped. In ares it was carried for the spell's last 5 frames, 4.9 units.
    Boosted, the spell lives half as long again: one piece was carried for the whole 20 frames of its own life, 17.5
    units, and the next for the spell's last 7. For the other four spells it takes another effect's start in those few
    frames, such as an enemy's death burst, and none came then.
- **Level-up glows:** at Brian's place, 70 x his scale up, facing the camera; alpha 200 less a random 0 to 31, fading in
  over the first 4 frames and out over the last 8; the stat's colour (`gGlowColours`: red, yellow, blue, green).

### How an effect gets its colour

The particles, the rings, the glows, the staff's streaks and the spells' models are drawn without fog, and without the
lights. (A spell's model with `EFFECT_LIT` is lit, by the characters' lights:
[VIEW.md](VIEW.md#two-sets-of-lights-the-places-and-the-characters).) They are tested against the depth and do not write
it, so bodies in front hide them and they hide nothing behind them for good. The particles of a sparkle burst are not
even tested: they show through everything.

Each gets one colour and one opacity, through the environment: E and A below. E comes from `gParticleColours` for the
bursts and the spells' models and from the tables named above for the rest; the running dust and the streaks are white.
How much of it shows is the doing of the effect's picture, its texture:

| What | Colour | Opacity |
|---|---|---|
| puffs, smoke | E | T x A |
| the bursts' and the spirits' sparkles, the rings | T + (1 - T) x E | T x A |
| a spell's model with a grey picture (I8) | T + (1 - T) x E | T x A with the material's `PROJ_TEX_GREY_OPACITY`, A alone without it; times the vertex's alpha |
| a spell's model with a palette (CI8) | the picture's colour x E | A x the picture's and the vertex's alpha |
| a spell's model without a picture (the healing spells, an enemy's death burst and others), the level-up glows | V + (1 - V) x E | the vertex's alpha x A |
| the staff's streaks (no picture) | V x E | the vertex's alpha x A |

T is the grey picture's value and V the vertex's own colour, from 0 to 1. A lit model's colour is multiplied by its
shade as well (the Rock spells, Magma Ball). With `T + (1 - T) x E` the bright heart of the picture is white and its dim
rim takes the colour. That is why Fire Ball is a white cloud that fades through pink at its edge, though only one
colour, red, is named for it, and why the rings are white lines with a tinted rim.

Many effects change A between two values on alternate frames (a spell's model with `EFFECT_FLICKERS`: 240 and 150), so
they shimmer. The later effect is laid over the earlier one, in the frame's order, whichever is nearer.

**Others go their own way:** the shadows (above); the flames, which keep their picture's colours and take only A; the
spinning props, which are lit and fogged as the rest of the map is; and the damage numbers, hard-edged and opaque, which
lie on top of the whole scene, as the 2D layer does.

### What a spell spawns

A spell's look and sounds are two records of the spell bank, by element and index, beside its rules
([BATTLE.md](BATTLE.md)): its `SpellAnimDef` (`gSpellAnimDefs`) and its `SpellBurstDef` (`gSpellBurstDefs`). The first
has four stages, each a model of `gEffectModels` (none when negative) with its colour, flags and size, and a sound with
its delay. The model's size modes scale each axis of the size (`SpawnEffectObject`): by the spell's radius
(`EFFECT_SIZE_BY_BASE`), by the radius or the height, times its scale, of the actor the model is tied to
(`EFFECT_SIZE_BY_RADIUS` and `_BY_HEIGHT`: the caster, but for the hit the actor hit, or the caster with
`EFFECT_ON_CASTER`), or not at all (`EFFECT_SIZE_AS_IS`). The second record gives three of the stages a sparkle burst at
the top of an actor: a sparkle every other frame for 30 frames (`SPELL_BURST_STEADY`, `QueueSparkleBurst`) or all at
once (`SPELL_BURST_AT_ONCE`, `SpawnSparkleBurst`), both the particle pool's sparkles (above). Every stage's model is a
projectile slot (`SpawnEffectObject`, the table above). The spell's start also darkens the place around the fight
([VIEW.md](VIEW.md#a-spells-darkening)). In `src/battle/spells.c`:
- **The main stage** (`StartSpellVisual`, from `SpawnSpell`): the model that travels with the spell (`fx`), turned along
  its course, or as the caster faces for a spell that starts still. `UpdateSpells` moves it with the spell every frame;
  at the spell's end a looping one gets 7 more frames. The burst at the caster; the spell's sound.
- **The trail** (`SpawnSpellTrail`, from `UpdateSpells`, when the record has a trail model): a piece at the spell's
  place, given the spell's velocity, with as many frames between two as `trail_rate` says and in the colour it names
  (`SPELL_TRAIL(frames, colour)`); with `EFFECT_TURNS` each piece is turned by the spell's lifetime x pi / 10. A sound
  with each piece.
- **The hit** (`StartSpellHitVisual`, when a hit resolves in `UpdateSpells`): on the actor hit, or on the caster with
  `EFFECT_ON_CASTER`; at its place's height, or with `EFFECT_AT_MIDDLE` at mid-body (a flying monster: its flying
  height); the burst there; the hit sound, or `SFX_HIT` when the record has none and the spell was not cast on its
  caster.
- **The landing:** when a `SPELL_GROUND_LANDS` spell goes below the floor it stops and lives 8 more frames, its main
  model 15, and the camera shakes. Then `StartSpellLandVisual` (in `SpellMove_Flies` only when the record has a landing
  model, always in `SpellMove_Stays`) puts a model at the spell's place and the burst at the target, with the landing
  sound.

### What a boss's move draws

13 of the bosses' 17 spells show little or only a part by themselves. The rest of what is seen comes from an effect
script that runs beside them (`src/actors/npc_enemy_tables.c`, `gBossEffectScripts`, by the low byte of the move's tag;
`StartBossEffectScript` starts it as the move begins). Four have none (4.4, 4.6, 4.9 and 4.15; nor has the second boss's
3.6) and are drawn by their records like any spell.

A script is a list of steps (`BossFxEntry`), and `UpdateBossEffectScript` takes the next one once the script's count of
frames has passed its `frame`. Most steps put one model into the scene:
- **Which model:** `stage` picks a row of `gEnemySpellEffects`: the model (in `gEffectModels`), its colour, flags and
  size, the size read as a spell's is (above).
- **Where:** at the boss, or at Brian with `BOSS_FX_AT_BRIAN`, plus an offset (x, y, z) times the boss's scale. The
  offset's x and z and the model itself are turned by the boss's facing plus the step's `angle`.
- **The other flags:** `BOSS_FX_SHAKE` also shakes the camera; `BOSS_FX_PUSH` draws nothing and pushes the boss
  ([BATTLE.md](BATTLE.md)); `BOSS_FX_LAST` marks the last step.

The model then lives by itself, as a spell's does. **An example** (seen): the first boss's first script. At frame 25 it
puts a fan of flames before him, at (0, 190, 200) times his scale, which lasts 25 frames, and one frame later it pushes
him back. At frames 29, 33, 37 and 41 it puts a ring at the same offset from wherever he has slid to by then. Each lasts
12 frames, so two or three rings stand one behind the other while he slides away from the fan.

## The art

| Art | Where (source) | Format | Drawn by | |
|---|---|---|---|---|
| the flames' palettes and frames | `assets/world/effects/flame_art.records.inc.c` | 16 x 32 CI8, 256-colour palettes | `DrawFlames` | the palettes after each kind's first: not known drawn |
| the map dust's palette and 8 frames (a fiery burst with embers) | `assets/world/effects/map_dust_art.records.inc.c` | 32 x 32 CI8 (one picture of 8) | the map dust | not known drawn |
| the second dust's texture (a blue drop) | `assets/world/effects/dust2_art.records.inc.c` | 8 x 16 RGBA16 | the second dust | not known drawn |
| the spirit sparkle's 4 frames | `assets/world/effects/sparkle_art.records.inc.c` | 16 x 16 I8 (one picture of 4) | the spirits' sparkles | |
| the puff, the framed puffs, the sparkle | the spell bank's images | I8, I4 | the running dust and smoke; (the framed-puff sparkle) | the framed-puff sparkle's four: not known drawn |
| the burst | the spell bank's `records_040C0` (a PNG-backed array) | 16 x 16 I8 | the sparkle bursts | |
| the ring | the spell bank's `records_04748` (a PNG-backed array) | 8 x 8 I8 | the rings | |
| the projectiles' textures | the spell bank's images | I8 or CI8, 16 or 32 square | the projectiles | five only unused materials name: not known drawn |

**What nothing reaches in the spell bank** (1,933 bytes no table or code reaches, the vertices named only by their own
lists; this source keeps them raw):
- an effect model no table names at 0x800C42B8 (1,224 bytes):
  - 1,024 bytes of texels (`gSpellBankRaw_042B8` and `gSpellBankRaw_042C0`, raw bytes: no load of this game states their
    format): a soft round glow. They are Quest 64's ground-ring texture: its `DrawGroundRings` loads them as 32 x 32 I8,
    where this game's loads `gRingTexture` (8 x 8 I8);
  - a unit quad's four vertices (`gSpellBankOrphan046F8Vtx`), whose texture coordinates span 64 texels each way;
  - the list that draws it (`gSpellBankOrphan046F8DL`): render modes, the four vertices, two triangles. It loads no
    texture: the bank's materials give its lists their textures;
  - a 56-byte list of render modes (`gSpellBankOrphan04748DL`);
- the mesh of six quads at 0x800C52D8 (464 bytes; [ASSETS.md](ASSETS.md)): 24 vertices (`gSpellBankOrphan05458Vtx`) and
  the list that draws them (`gSpellBankOrphan05458DL`, three loads of 8);
- 16 end-command words stored between items, 15 after a texture and one after a palette (`gSpellBankRaw_0B668` and the
  others, one each);
- 117 bytes of zero padding: after the spell names' strings, after `gSpellMpCosts` (the code never reads a fourth cost)
  and at the bank's end.

No word of the ROM holds an address of any of them (as a RAM, ROM, PI or KSEG1 address), and no code builds one: the two
drawing lists load their own vertices, and nothing loads the lists. Quest 64's bank, loaded at 0x800C0000 too, holds the
same bytes 0x6E0 and 0x738 bytes further on, only the lists' vertex addresses moved with them; there its rings load the
texels, and nothing reaches the rest. The RSP reads such data, and a CPU read watch cannot see it, so no run watched
them: they are unreferenced, not shown unused. A port that loads the bank whole keeps them, and with them every later
record's address; one that rebuilds the bank from its records may leave them out, at the risk of a reader no search
covers.

The three lists and the vertices they load are raw records, `RawGfx` and `RawVtx` (`include/raw_data.h`), named
`gSpellBankOrphan<the list's offset>DL` and `Vtx` as the map blocks' meshes no table names are: no type is claimed, and
each vertex load's address word is written as the vertices' name, so it follows a change of the bank's layout. A C unit
of the bank is a multiple of 16 bytes, and the run of records from the ring texture to the mesh is 8 bytes off, so the
mesh's unit needs a run that starts inside the effect model's bytes (at its quad or at either list) and takes the ring
texture in: `gRingTexture` is a PNG-backed array of `records_04748`, as the burst's texture is of `records_040C0`. The
quad and the list that draws it are records too, so that the list's vertex address is a name; only the texels before
them stay raw bytes. (Absorbing the lone end-command word at 0x800CB668 instead would re-split the units over the 25 KB
between.)

## Changing the effects

- **Pictures:** every texture above is a PNG; an edit is kept with `tools/asset_patches.py` ([ASSETS.md](ASSETS.md)).
- **Colours:** the colours of colour-indexed art change in its palette's PNG, except the projectiles'. Their four
  palettes are bytes in `assets/battle/effects/palettes.spellrecords.inc.c` (`gProjPalette0`, `gProjPalette1`,
  `gProjPalette2`, `gProjPalette3`), and 13, 9, 10 and 1 of their pictures share them. 21 pictures are grey and have no
  colours of their own: they take a row of `gParticleColours`, chosen by the look's `color`. (One, `gProjTex32`, is
  drawn both ways.) Another row recolours one spell; a changed row recolours every effect that uses it ("How an effect
  gets its colour", above).
- **Sizes the data holds:** a flame frame's width (`gFlameTexWidths`, with the kind's quad in `src/world/map_tables.c`);
  a particle's texture size and format (its template's `texFmt`, `texWidth`, `texHeight`); the projectiles' materials.
- **Sizes the code holds:** a flame frame's height (32, `DrawFlames`); the map dust's step between its 8 frames (0x400,
  `UpdateDustEmitter`); the spirit sparkle's count of frames (4: the timer's odd values 1 to 7, `UpdateSpiritSparkles`).
  A picture of another size there needs that code changed too. The sparkle frames' size is data: the template's
  `texWidth` and `texHeight` (`sFx`, 16 x 16) and `gSparkleFrames`' row (0x100 bytes).
- **Alignment:** the art on 8-byte boundaries in the original keeps them whatever comes before it (`u64` arrays, or the
  8-aligned lists before them). The flames' art is 4 past one in the original and keeps that only while what comes
  before it keeps its size modulo 8; ares draws it the same either way (the flames, above).
- **Counts:** every pool's size is in the code (the loops' 8, 10, 32, 0x100): a larger pool is a code and .bss change.

## Limits

- The census of map props is over the typed model sets of the 36 maps; a model set the code builds at run time would not
  be in it (none is known).
- Each spell's models, colours and sounds are its two records in the spell bank ("What a spell spawns", above), not
  listed here spell by spell.
