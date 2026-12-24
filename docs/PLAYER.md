# Brian's model and animations

[Documentation](README.md) · Gameplay

Brian, the player character, is one model (`brian_model`) and thirty animation files (`brian_anim_00` to
`brian_anim_29`). Unlike every other character's, his model stays in RAM for the whole game, and his animations are
streamed one at a time into a buffer below it. This page describes the contents of these files, how the game loads,
selects and plays the animations, how the build represents them, how to change them, and which parts remain untyped. To
change the shape of the model, see [MODELS.md](MODELS.md).

**Where to find the rest.** [MOVEMENT.md](MOVEMENT.md) has how he walks, turns and goes through doors,
[BATTLE.md](BATTLE.md) what he does in a battle, [NPCS.md](NPCS.md) the other characters. The record types are
`AnimEntry`, `ModelPart` and `ModelKeyFrame` in `src/actors/actor_types.h`.

**On this page:** [Where the files live in RAM](#where-the-files-live-in-ram) · [How the game loads, selects and plays
an animation](#how-the-game-loads-selects-and-plays-an-animation) · [Which state plays which
animation](#which-state-plays-which-animation) · [The model](#the-model) · [How the build represents the
files](#how-the-build-represents-the-files) · [Changing Brian](#changing-brian) · [For a port](#for-a-port) ·
[Limits](#limits)

## Where the files live in RAM

| File | Size | RAM | Loaded by |
|---|---|---|---|
| `brian_model` | 24,784 B | `brian_model_VRAM`: linked at `brian_model_LINK` (0x80206000) | `InitBrian` (`src/actors/player.c`), once a game, from mainproc's outer loop |
| `brian_anim_NN` | 4,016 - 18,688 B | `BRIAN_ANIM_BUFFER` (0x80200000) | `LoadBrianAnimation` (`src/actors/player.c`), whenever the animation changes |

In play the RAM around them is:

| RAM | Holds | Bound |
|---|---|---|
| 0x801F8000 | the region block `LoadMap` loads | at most 0x7A70 B (region_1); each region block must end below 0x80200000 (a link assert) |
| 0x80200000 | the animation playing (`BRIAN_ANIM_BUFFER`) | the largest file, animation 21, 0x4900 B |
| 0x80206000 | his model | 0x60D0 B, ending exactly at the overlay slot |
| 0x8020C0D0 | the overlay slot: the NPCs' held objects in play; the title, intro and epilogue overlays | |

The largest animation file and the model share the 0xC0D0 bytes between the buffer's start and the slot: 43,472 B are
used, 5,888 B are free. Before `InitBrian` runs, the boot-time Controller Pak manager uses 0x80200000 onward as two
frame buffers ([SAVE.md](SAVE.md)); nothing else the code is known to load uses this range in play.

The link asserts the real limits (`undefined_syms.jp.txt`): every animation file linked at `BRIAN_ANIM_BUFFER` and
ending below `brian_model_VRAM`, and the model ending below `npc_held_objects_VRAM` (the slot). A file that outgrows its
room stops the link with its name.

## How the game loads, selects and plays an animation

- **Loading.** `LoadBrianAnimation(brian)` keeps the ID it last loaded in a static (`sLoaded`, -1 at boot). When
  `brian->animID` differs, it DMAs `gBrianAnimRom[animID]` (`src/actors/player_tables.c`: each file's ROM start and end)
  to `BRIAN_ANIM_BUFFER`. Every reader of an animation calls it first: `DrawBrian` before drawing and again after
  `AdvanceAnimation` (which may have switched to the next animation), `ApplyBrianMovement` (root motion), and the starts
  that read an animation's first frame at once (the door arrivals in `SpawnBrian` and `BrianState_EnterDoor`,
  `StartBrianPickUp`). The buffer is an immediate in the code (`lui` alone: a symbol would compile to one instruction
  more), so it is a named constant, not a symbol; the model's address is a symbol (`brian_model_VRAM`), and follows a
  change of layout.
- **Selecting.** `gBrianAnims[modelID]` (`src/actors/player_tables.c`, one row) is the model's animation table,
  `gBrianModelAnims` (`src/actors/player_model.c`). The game sets an animation with
  `SetAnimation(transform, anim, rate, afterAnim, afterRate, flags)` (`src/actors/model.c`); the IDs it sets are named
  `BRIAN_ANIM_...` in `src/actors/player.h`. Every `SetAnimation` call in the ROM is main's C, and Brian's are in
  `src/actors/player.c` and once in `src/system/main.c`. `PlayerState.animCue` is only ever 0, `BRIAN_ANIM_DOOR_PUSH` or
  `BRIAN_ANIM_DOOR_PULL`.
- **Playing.** The same code plays every model: Brian's, the NPCs', the monsters' and the bosses' (and `SampleSpline`
  the staff credits' camera paths, [PRESENTATION.md](PRESENTATION.md)).
  - `AdvanceAnimation(rate, transform, entry)`, called by the draws ([VIEW.md](VIEW.md); `DrawEnemies` after each enemy
    is drawn), adds the rate to `animFrame`. Past the entry's `frames` it switches to `afterAnim` at frame 0 and sets
    `ANIM_CHANGED`, or, when that is the same animation, wraps round (`animFrame -= frames`) and sets `ANIM_LOOPED`. A
    frame that does neither clears both. `totalAnimFrames` counts the frames drawn since the animation changed (not
    reset on a loop). The rate is 1 in 44 of the game's 51 `SetAnimation` calls: everyone who stands, the people who
    walk, the bosses, the monsters' moves, and nearly all that Brian does. It is 10 where an ordinary monster walks up
    or is hit, and where Brian walks through a door; his own walk and run take it from the stick, `want * 14 + 3`, where
    `want` is the speed asked for.
  - `DrawModel(flags, transform, entry, matrices)` draws each part of the entry at its sampled keys, with the part's
    display list from the model's table. How the keys, the pivots and the parents make a part's matrix is in
    [NPCS.md](NPCS.md#how-the-parts-become-a-figure). With `DRAW_WITHOUT_ROOT_XZ` it leaves out the x and z of the root,
    which is any part with no parent. Root motion (below) has already moved the actor's place by them, so drawing them
    too would show the movement twice.
    - **Drawn with `DRAW_WITHOUT_ROOT_XZ`:** every enemy and boss (`DrawEnemies`, `DrawBoss`), whose place the game
      moves itself; and Brian while he goes through a door's model or picks something up (`BRIAN_STATE_THROUGH_DOOR`,
      `BRIAN_STATE_PICK_UP`), as his root motion moves him.
    - **Drawn without it:** the NPCs and the map objects, which no root motion moves, and Brian in every other state. In
      one of those, his fall at a defeat (`BRIAN_STATE_DEFEATED`), root motion moves him as well, so there the picture
      does move twice as far as the animation's root (seen in ares over 15 frames of the fall: his place moved by 2.8
      and 4.0 units in x and z, and the drawn root by 3.0 and 3.7 more).
    - Flag 2 would leave out the root's height. No call passes it.
- **Sampling** (`SampleSpline`, `src/system/spline.c`). A part's keys each hold nine channels (the position; the
  rotations about y, x and z, in degrees; three scales), a frame, tension T, continuity C, bias B and a linear flag.
  They run from frame 0 to the part's `frames`. A part with one key holds it. Otherwise, at frame f, with N the first
  key after the first whose frame is at least f and P the key before N, each channel v is interpolated on a
  Kochanek-Bartels (TCB) spline with the cubic Hermite basis:

  ```
  u = (f - P.frame) / (N.frame - P.frame);   delta = N.v - P.v
  if N.linear: v = P.v + u * delta
  else:
      a = (1 - P.T)(1 + P.C)(1 + P.B);   b = (1 - P.T)(1 - P.C)(1 - P.B)
      c = (1 - N.T)(1 - N.C)(1 + N.B);   d = (1 - N.T)(1 + N.C)(1 - N.B)
      tP = (a + b) / 2 * delta                                   if P.frame == 0
           (a * (P.v - Pp.v) + b * delta) * (N.frame - P.frame) / (N.frame - Pp.frame)    otherwise
      tN = (c + d) / 2 * delta                                   if N.frame == frames
           (c * delta + d * (Nn.v - N.v)) * (N.frame - P.frame) / (Nn.frame - P.frame)    otherwise
      v = (1 - 3u^2 + 2u^3) * P.v + (3u^2 - 2u^3) * N.v + (u^3 - 2u^2 + u) * tP + (u^3 - u^2) * tN
  ```

  Pp is the key before P and Nn the key after N. The two ratios of frames are the usual Kochanek-Bartels adjustment for
  keys unevenly spaced in time: with even spacing each is a half. No key of the boss files, the monster sets or the NPC
  blobs is linear.
- **Root motion** (`ApplyRootMotion`, `src/actors/model.c`). The root is the first part with no parent (`parent` 0;
  another part's is its parent's number plus 1). Root motion is how far it has moved since the last call, in the model's
  own axes, times the actor's scale:

  ```
  k = the root's position (x, y, z), sampled at animFrame mod its frames
  if ANIM_LOOPED:    move = (k + the root's position at its key at frames) * scale - root
  elif ANIM_CHANGED: move = 0
  else:              move = k * scale - root
  root = k * scale
  ```

  It is measured between calls, not between frames: where frames pass with no call, the next call makes up their travel
  in one step. The enemies turn it into a step on the ground ([BATTLE.md](BATTLE.md), "What the enemies do"), and so
  does Brian: `ApplyBrianMovement` calls the same function and turns its result by his yaw ([MOVEMENT.md](MOVEMENT.md)).
  These rules are read from the code; an enemy's root motion has been followed frame by frame in the original ROM
  ([MONSTERS.md](MONSTERS.md), "How this was checked").
- **The blink.** Part 0's display list is chosen per drawn frame from `gBrianModelDlFrames[totalAnimFrames % 80]` where
  the part's `dlistFrames` points at it (animations 0, 1, 2, 13, 25 and 27): list 0, with lists 23 and 24 at frames
  20-21 and 28-29. Lists 0, 23 and 24 each set a texture and branch to one shared list (`gBrianModelDL_03E30`).
- **The face.** The head's lists differ only in the face texture they load before that branch:

  | List | Face | Texture |
  |---|---|---|
  | 0 (`gBrianModelDL_00`) | eyes open | `gBrianModelTex_00560` (32x32 RGBA16) |
  | 23 (`gBrianModelDL_23`) | eyes closed | `gBrianModelTex_01560` (32x32 RGBA16) |
  | 24 (`gBrianModelDL_24`) | eyes half closed | `gBrianModelTex_00D60` (32x32 RGBA16) |

  Part 0 draws list 0 in 21 animations; the per-frame table in animations 0, 1, 2, 13, 25 and 27 (the blink, open ->
  closed -> half -> open); and list 23 throughout animations 7, 8 and 9 (the dodge, the hit, defeated: eyes closed). A
  change to Brian's face therefore changes all three textures, or the face reverts while he blinks and in those three
  animations.

## Which state plays which animation

`UpdateBrian` runs `gBrianStateHandlers[PlayerState.state]` each frame ([MOVEMENT.md](MOVEMENT.md) follows his field
step: the speeds, the step and the floor). Standing, his idle (`gBrianIdleAnim`) is `BRIAN_ANIM_STAND`,
`BRIAN_ANIM_BATTLE_STAND` in a battle, or `BRIAN_ANIM_STAND_LOW_HP` with HP under a third.

| ID | Name | Frames | Parts | File | Played by |
|---|---|---|---|---|---|
| 0 | `BRIAN_ANIM_STAND` | 70 | 23 | 5,584 B | the idle; `src/system/main.c` on leaving the save mode |
| 1 | `BRIAN_ANIM_WALK` | 300 | 23 | 9,120 B | `BrianState_Walk` (state 1; rate want * 14 + 3); `BrianWalkThroughDoor` (rate 10) |
| 2 | `BRIAN_ANIM_RUN` | 300 | 23 | 9,120 B | `BrianState_Run` (state 2) |
| 3 | `BRIAN_ANIM_CAST` | 30 | 24 | 9,200 B | `BrianStartCast`: a spell at a target (state 14) |
| 4 | none | 13 | 24 | 6,800 B | structurally verified; no normal-game playback path identified |
| 5 | none | 16 | 23 | 5,728 B | structurally verified; no normal-game playback path identified |
| 6 | none | 27 | 23 | 7,920 B | structurally verified; no normal-game playback path identified |
| 7 | `BRIAN_ANIM_DODGE` | 20 | 24 | 6,800 B | `StartBrianDodge`: an attack missed (state 3 for its frames) |
| 8 | `BRIAN_ANIM_HIT` | 15 | 24 | 6,800 B | `DamageBrian` (state 5 for its frames) |
| 9 | `BRIAN_ANIM_DEFEATED` | 300 | 23 | 14,256 B | `BrianState_KnockedDown` at HP 0 (state 6) |
| 10 | `BRIAN_ANIM_STAFF_SWING` | 30 | 23 | 7,664 B | `StartBrianStaffSwing` (state 13) |
| 11 | `BRIAN_ANIM_STAFF_COMBO` | 36 | 23 | 8,432 B | `BrianState_StaffSwing`: the second swing (state 16) |
| 12 | `BRIAN_ANIM_SIGN_START` | 30 | 23 | 4,016 B | `UpdateBrian`: reading a sign; then 13 |
| 13 | `BRIAN_ANIM_SIGN_LOOP` | 60 | 23 | 6,352 B | after 12 |
| 14 | `BRIAN_ANIM_SIGN_END` | 30 | 23 | 4,480 B | `BrianState_FaceAndMessage`, after the message |
| 15 | `BRIAN_ANIM_STOP` | 32 | 23 | 9,120 B | `BrianState_Walk`, `BrianState_Run`: stopping from speed, from its frame 3 (state 4) |
| 16 | `BRIAN_ANIM_VICTORY` | 83 | 23 | 18,576 B | `UpdateBrian`: a battle won (state 15 for its frames) |
| 17 | `BRIAN_ANIM_BATTLE_STAND` | 27 | 23 | 5,520 B | the idle in a battle |
| 18 | `BRIAN_ANIM_BATTLE_START` | 35 | 24 | 9,200 B | `SetupBrianForBattle` (state 3 for its frames) |
| 19 | none | 20 | 23 | 5,008 B | structurally verified; no normal-game playback path identified |
| 20 | `BRIAN_ANIM_DOOR_PUSH` | 90 | 23 | 15,200 B | through a `DOOR_THROUGH` door, pushing it (`animCue`; root motion) |
| 21 | `BRIAN_ANIM_DOOR_PULL` | 105 | 23 | 18,688 B | through a `DOOR_THROUGH` door with `DOOR_PULL`, pulling it (`animCue`; root motion) |
| 22 | `BRIAN_ANIM_USE_LOOP` | 10 | 24 | 6,800 B | after 23 |
| 23 | `BRIAN_ANIM_USE_START` | 18 | 23 | 6,720 B | `StartBrianUseItem` (state 12), `BrianStartCast` for a spell on himself; then 22 |
| 24 | `BRIAN_ANIM_USE_END` | 24 | 23 | 6,720 B | `BrianState_Cast`, `BrianState_UseItem` at their end (state 3) |
| 25 | `BRIAN_ANIM_STAND_LOW_HP` | 24 | 23 | 5,104 B | the idle with HP under a third |
| 26 | `BRIAN_ANIM_DOOR_SWINGS` | 53 | 23 | 11,456 B | `BrianWalkThroughDoor`, before a `DOOR_SWINGS` door (state 3 with a 75-frame timer; the room changes 50 frames on, before the animation's 53 frames end, so the walk chained after it at rate 10 never shows) |
| 27 | `BRIAN_ANIM_NO_TARGET` | 40 | 23 | 7,088 B | `UpdateBrian`: A with nothing to act on; a sign with `SIGN_NO_POSE` |
| 28 | `BRIAN_ANIM_PICK_UP` | 41 | 23 | 7,088 B | `StartBrianPickUp`: taking an item from a map object (state 11; root motion); then 29 |
| 29 | `BRIAN_ANIM_PICK_UP_END` | 50 | 23 | 7,808 B | after 28 |

The names say what plays an animation, not what it shows.

Animations 4, 5, 6 and 19 are **structurally verified animations with no identified normal-game playback path**. They
are complete files that the loader's table and the model's table both list: each row bounds its file, and each entry
counts a part table that fills it. They load and play through the game's own loader and draw path when their ID is set.
But no code sets it, so no code indexes either table with them in normal play. (The ROM walk,
[METHODOLOGY.md](METHODOLOGY.md#how-the-data-was-found), reads them as it reads the others, and marks them as recognised
by their content alone.) They are typed source, and their notes say so ("not played"). This is a distinction between
structural understanding and runtime use; it is not a rule for other unplayed data (the NPC files and the monster sets
declare the records only an unplayed entry reaches raw: [NPCS.md](NPCS.md), `src/actors/monster_data.h`).

Animations 3 (the cast), 4, 7 (the dodge), 8 (the hit), 18 (the battle start) and 22 have 24 parts: the 24th (part 23)
hangs from part 21 and draws no list.

## The model

| Offset | Holds | In the source |
|---|---|---|
| +0x000 | the display-list table, 25 lists by index (index 22 holds none) | `gBrianModelDLists`, `src/actors/player_model.c` |
| +0x064 | the animation table, 30 entries (part count, frames, part table, display-list table) | `gBrianModelAnims`, the same file |
| +0x1CC | part 0's display list per drawn frame, 80 entries | `gBrianModelDlFrames`, the same file |
| +0x30C | 41 words no part points at (raw) | `gBrianModelRaw_0030C`, the same file |
| +0x3B0 | 23 textures: 19 RGBA16, 2 I4, 2 IA4 (no palettes) | `assets/actors/brian/model/tex_*.png` |
| +0x3940 | vertex runs and display lists, each run before the list that loads it | `assets/actors/brian/model/vtx_*`, `dl_*`, `lists_03E30` |

The skeleton: part 2 is the root; parts 1, 7 and 12 hang from it, part 0 from part 1, parts 5, 10 and 22 from part 1,
and so on (each part's parent is in its record). Part 22 draws no list (its index is the table's empty one): parts 15
and 18 hang from it. Part 21 changes parent between animations (part 6 or part 11). Part 0's list is the one that
changes per frame.

## How the build represents the files

- `brian_model` is a code segment in a RAM family of its own, extracted at 0x80206000 (its yaml `vram`) and linked at
  `brian_model_LINK`, which `configure.py` writes into the linker script (the original's 0x80206000; `brian_model_VRAM`
  is wherever the link puts it). Its first 0x3B0 bytes are the C unit `src/actors/player_model.c`, written once from the
  ROM and kept as source. Its animation table names, entry by entry, the part table of the file that `gBrianAnimRom`
  loads for that ID, which no address could tell apart: all thirty files are linked at the same address. It counts each
  entry's parts with `ARRAY_COUNT` against the size `src/actors/player_model.h` declares, so an animation file whose
  part table has another length does not compile. The rest is written from the ROM at extraction: each texture an image,
  each vertex run `vtx`, each display list `gfx`, and lists 0, 23 and 24 with the list they branch to as one
  `gfxrecords` unit (they follow one another with no 16-byte boundary between them, and every C unit pads itself to 16).
- Each `brian_anim_NN` is a code segment at `BRIAN_ANIM_BUFFER` in the `brian_anim` RAM family, one `anim` run: each
  part's keys (`gBrianAnimNNPartPPKeys`), then its part table (`gBrianAnimNNParts`). A part that uses the per-frame
  table names `gBrianModelDlFrames`.
- Names are structural: by animation and part, by display-list index, and by offset in the model for textures and vertex
  runs (`gBrianModelTex_01F60` is the texture NPC area 0's lists, Auden's and Gylmyne's, take from the model: a record
  of the model, so it follows it).
- `src/actors/player_model.h` declares the records; the model's unit, the generated files and any game unit that uses a
  record include it.
- The definitions were checked against the ROM walk, which reads each entry of the model's table with its file at the
  buffer.

## Changing Brian

- **Keys and parts:** edit `assets/actors/brian/animations/NN_<name>.anim.inc.c`, then keep the change with
  `python3 tools/asset_patches.py save <file>`. A part's key count follows its array (`ARRAY_COUNT`). A file may grow
  until it reaches the model; the link says so if it does not fit.
- **Textures, vertices and lists:** edit the files in `assets/actors/brian/model/` and keep them the same way (an image
  whole).
- **The model's tables:** edit `src/actors/player_model.c` (source). An entry must keep pointing at its own file's part
  table: the loader loads file k for animation k.
- **More room for the model:** lower `brian_model_LINK` (`undefined_syms.jp.txt`); the model may then grow by as much,
  as long as it stays above the largest animation file (the link asserts both ends). Nothing else changes: every
  reference into the model is a name. Leave the segment's `vram` in `eltail.jp.yaml` as it is: it is the address splat
  extracts the original ROM at, whose own pointers name the records there; `configure.py` writes the section's link
  address as `brian_model_LINK` in the linker script after the split.
- **A new animation:** not without code: the loader's table and the model's table have thirty rows, and the IDs are set
  by the C code.
- After a change: `ninja`, then `python3 tools/n64crc.py build/eltail.jp.z64` (a modified build fails the checksum step
  by design).

### What his animations carry with them

Two kinds of number in the code are copies of what lies in his animations: places and frames. Nothing ties the two
together, so a change to the one has to be made in the other by hand.

**Where he stands at a door or a chest.** `src/actors/player.c` places him by offsets that are these animations' own
root keys, so that the figure does not jump when the animation takes over:

| Function | Numbers in the code | Where they come from |
|---|---|---|
| `BrianWalkThroughDoor`, `DOOR_PULL` | -133, -92, turned 4 degrees | animation 21, the root's first key (its turn with the sign reversed) |
| `BrianWalkThroughDoor`, without it | -119, 125, turned 162 degrees | animation 20, the root's first key (its z is 125.5) |
| `SpawnBrian`, `DOOR_PULL` | -115.61, 15.746, from frame 0x55 | animation 21's root at frame 85 |
| `SpawnBrian`, without it | -132.831, -120.681, from frame 0x3C | animation 20's root at frame 60 |
| `UpdateBrian`, at a chest | 171 | animation 28, the root's first z |

All are in the model's units, before his scale. With other keys he stands beside the door or the chest, or slides as the
animation begins.

**When things happen in them.** The code counts frames of its own from the start of each:

| Animation | What happens, and when |
|---|---|
| 10, 11: the staff's two swings | the blow lands at frame 20 and at frame 18; after either he is busy for animation 11's length less 22, since the test meant for the first never passes (`BrianState_StaffSwing`) |
| 3, 23: casting, at another and on himself | the spell leaves at frame 18. His turn ends when the animation's whole length has passed again from there and no spell is in the air, which is asked every 8 frames (`BrianState_Cast`). After a spell on himself he stays busy for animation 24's length more |
| 20, 21: through a door | he slides to the first key for 8 frames, then walks for 80; the room changes 50 frames after the start. On the other side the rest of the animation is counted as 31 and 21 frames |
| 28, 29: taking an item | 90 frames in all; the message and the item come after 58. The chest has a count of its own, 91 (`OpenMapObject`) |
| 23: using an item | the item acts when the animation ends. His turn ends 15 frames later, or after that as soon as no spell is in the air |
| 7, the dodge; 8, a hit; 16, victory; 18, the start of a battle | how long he is busy is the animation's own length, so here a longer animation is a longer wait |

**His step in every other state is not the animation's.** Walking and running move him by the stick, and the animation
only keeps pace ([MOVEMENT.md](MOVEMENT.md)). His root motion moves him through a door, to a chest and in his fall, and
nowhere else.

### His proportions and his size

- **The skeleton is in every animation file.** Each part's pivot and its parent are fields of `ModelPart`, and each of
  the thirty files has its own copy of the 23 or 24 rows. Two of them already differ in up to five parts. Longer arms
  are thirty edits.
- **His scale and radius** are in his stats (`gNewGameStats`: 0.07, 50), and reach what a monster's do ([What each field
  of a monster's record affects](MONSTERS.md#what-each-field-of-a-monsters-record-affects)): how near everything comes,
  what touches him, where his spells start, how far back the cameras stand. Two more things hang on them: the door and
  chest offsets above, and **the doorways**, whose walls leave room for 3.5 units. `RespawnAtSavePoint` sets his radius
  back to 50 after every load and every defeat, so another radius has to be written there too. A save holds his stats,
  the scale among them. The size he is drawn at is set before a save is loaded (`InitBrian`) and not again, so an old
  save leaves him at the new size and gives the walls the old one (`MoveBrian`).
- **His other starting stats** feed the battle's rules: the four spirits together are his attack
  ([BATTLE.md](BATTLE.md)).

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

- The model is resident; one animation file is resident at a time, reloaded on a change of ID (at most twice a frame). A
  port can keep all thirty in memory and drop the streaming: nothing reads the buffer but the current animation.
- The buffer's address is an immediate in `LoadBrianAnimation`; the link's asserts tie the animation files to it.
- `sLoaded` survives a new game while `InitBrian` sets `animID` to -1. Every path into play the code has calls
  `SpawnBrian` (which sets an animation) before Brian is first drawn, so the load with ID -1 (it would read the row
  before `gBrianAnimRom`) is not reached; a port that draws him earlier must not rely on it.
- Part 22's list index names the table's empty entry; `DrawModelPart` tests it and draws nothing.
- `DrawModelPart` stores the position of each part with `PART_RECORDS_PLACE` in `gPartPositions`, with no bound on the
  index. The array holds four, and `DrawModel` and `DrawProjectileModel` reset the count. `DrawBrian` polls the floor
  under the first position.
  - Only Brian's animations record positions, at most 3. No monster, boss, NPC, spell or map-object animation records
    one: this covers every part array the ROM walk reaches, and the map objects' table.
  - A model given a fifth such part writes its position over `gPartPositionCount`, and the next ones through a wild
    index. Keep a model to four, and bound the index in a port.
  - The array has been reported to overrun in battles in a native build of the game ([CREDITS.md](../CREDITS.md)). It
    does not with this game's code and data.

## Limits

- 41 words after the per-frame table (`gBrianModelRaw_0030C`): by their values more per-frame indices (as if the table
  ran to 121 entries: 23 at 87-91, 24 at 92); no part points at them and no code is known to read them.
- Animations 4, 5, 6 and 19: structurally verified, with no normal-game playback path identified; what they show is
  known from their keys and from forcing them at run time (they play without fault).
- The animation names follow the code that plays them; what an animation looks like is not recorded here.
