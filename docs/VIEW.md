# The view: the frame, the camera, the projection, lights and the time of day

How the game turns its world into a picture each frame:
- the frame's build and its memory;
- the camera and its modes;
- the projection and what is culled;
- the lights, the fog and the day's palettes;
- the graphics commands the game uses.

It is for anyone who changes the camera or the lighting, ports the game to another renderer, or wants to know what
the game asks of the N64's graphics hardware. [ARCHITECTURE.md](ARCHITECTURE.md) maps the source, and
[INTERFACE.md](INTERFACE.md) covers the 2D layer drawn on top.

Each statement says how it is known:
- **read from the code** (the default): from the C this source builds;
- **measured**: counted in an emulator on the original ROM, for the frames named;
- **counted**: counted over the ROM's data by `tools/gfx_census.py` or from the typed map sources.

## Where it lives

| File | What |
|---|---|
| `src/game/main.c` | `BuildFrame` (each frame's display list), `InitGraphics`, `InitFrameTask`, the mode loops and their pacing |
| `src/game/camera.c` | the camera: its modes, setups, the projection and view (`UpdateCamera`), the battle's action camera (`SnapSpellCamera`), the shake and the bob |
| `src/game/lighting.c` | the time of day, the lights and their animations, the sky's palette fade |
| `src/game/map.c` | the map's drawing: `DrawMapFrame`, the props and their cull (`DrawMapProps`), the sky (`DrawSky`), the maps' palette fade (`FadeMapPalette`), the lava's palette (`UpdateLavaPalette`), `RotatePalette` |
| `src/game/math.c` | matrices, and `WorldToScreen` |
| `src/game/shadow.c` | shadows |
| `src/game/model.c` | drawing a model; `AdvanceAnimation` |
| `include/game/camera.h` | the camera's modes, flags and shake kinds |
| `include/game/lighting.h` | the day's constants |
| `include/quest_types.h` | `Camera`, `CameraSetup`, `FrameDynamic`, `MapLight` and its flags |

## The frame

The game builds one display list per frame in the frame's own block. `gFrames[2]`: `BuildFrame` builds one while the
RSP draws the other.

**The display list's opening** (`BuildFrame`):
1. Segment 0 is 0 (physical addresses), segment 1 the shared display lists (`gSegment1Data`, loaded by
   `InitGraphics`), segment 2 this frame's `FrameDynamic`. Nothing else sets a segment.
2. The frame setup, segment 1's `D_1000010`. It sets:
   - the viewport, 320x240 and centred;
   - the scissor, (8,8)-(312,232);
   - the clip ratio, 3;
   - the default modes.

   (Counted: decoded from the ROM.)
3. The depth buffer is cleared by FILL to 0xFFFC, then the frame's framebuffer is filled with the sky's clear colour
   (in the field, the ending and the staff credits) or black. Both fills cover (8,8)-(311,231): the picture is
   304x224, with 8 pixels left blank on each side. The clear colour (`gSkyFillR` and the rest) is set by
   `StepLightAnim`, which the frame runs after the clear (on `MAP_FOG_SKY` maps the fog colour it computes, else
   black; the map's light animation first, the actor light's last), so each frame clears with the colour the last
   light animation stepped in the frame before left: a change shows a frame late.
4. The cycle type is set to 2-cycle.

**The world, in this order** (the field, the ending's scenes and the staff credits):
1. `UpdateCamera`;
2. `UpdateFrameLights`;
3. the sky, under `LIGHT_SKY`;
4. the map (`DrawMapFrame`);
5. Brian, the NPCs, the map objects, the translucent models, the enemies, the boss;
6. the spirits' sparkles;
7. the shadows, the dust, the effects;
8. the screen fade;
9. the dialogue box, the HUD, the item menu;
10. in the staff credits, the credit images.

The other modes draw only their 2D screens: the Start menu, the title, the splash and intro, and the epilogue.

**Drawing is also updating.** `UpdateCamera` runs the camera's mode, and the draws step what they draw:
- `DrawBrian`, `DrawNPCs`, `DrawEnemies`, `DrawBoss` and `DrawMapObjects` all call `AdvanceAnimation`.
- `DrawMapFrame` moves the animated models along their paths (`gMapModelPaths`) and sways the floating models. It
  picks the nearest music source and starts or stops its song ([AUDIO.md](AUDIO.md)), and fades the maps' palette
  and turns the rotating one (`FadeMapPalette`, `RotatePalette`). The scrolling props scroll, the flames change frame
  and the spinning props turn as they are drawn. The doors are stepped elsewhere: `FieldLoop` calls
  `UpdateDoorAnimations`, and the draw only places them.
- `StepLightAnim` steps the map's light animation, twice a frame on a map with `LIGHT_SKY` (before the sky and before
  the map). It steps the actors' light animation twice too: in `DrawBrian` and before the shadows.
- `UpdateEffects` spawns and steps the dust, the puffs and the sparkles as it draws the effects ([EFFECTS.md](EFFECTS.md)).
- `DrawScreenFade` steps the fade. Its data is `src/game/screen_fade.c`'s: `gScreenFadeGfx` draws `gScreenFadeQuad`, the screen
  as a quad, in the environment colour `DrawScreenFade` sets from the ramp's current entry; with `FADE_SETUP`,
  `gScreenFadeSetupGfx` first sets an opaque mode and fills two rectangles black, (0, 0)-(319, 40) and
  (0, 200)-(319, 239). The ramps
  (`gFadeRampBlack16`, `gFadeRampWhite16`, `gFadeRampBlack32`, `gFadeRampWhite32`, `gCritFade`) are `FadeRGBA` steps,
  one a frame; the 32-step ramps hold eight more full entries no fade reaches.

A frame cannot be drawn twice without stepping the game twice. Everything one tick draws is complete at the end of
`BuildFrame`.

**The frame block** (`FrameDynamic`, 0xDA70 bytes, segment 2):

| Offset | What | Size |
|---|---|---|
| 0x0000 | `mtx.list[3]`: the projection, the HUD's orthographic projection, the view | 3 matrices |
| 0x00C0 | `mtx.drawMtx[MATRIX_POOL_SIZE]`: one matrix per draw, counted by `gMatrixHead` | 550 matrices |
| 0x8A40 | `lookat`: the camera's look-at, for texture generation | 0x20 bytes |
| 0x8A60 | nothing reads or writes these bytes | 0x10 bytes |
| 0x8A70 | `glist`: the display list | 0xA00 commands (2,560) |

**What bounds them:**
- **The matrix pool.** Every frame loop sets `gMatrixHead` to 0. Every draw takes a matrix from the pool
  (`&D_2000000[gMatrixHead] + 3`). The models load theirs as the modelview (`G_MTX_LOAD | G_MTX_NOPUSH`). The shake's
  matrix and the HUD's origin go onto the projection instead ("The projection and the view"). Nothing pushes or pops
  the matrix stack.
  - **Four places test the count** against `EFFECT_MATRIX_LIMIT` (486). The staff's hit effects, the glows and the
    dust stop there, matrix by matrix. A projectile's model is tested once, then takes one matrix per part.
  - **Everything else takes its matrices unchecked:** the map, the props, the models, the shadows (at most 64), the
    ground rings (up to 64), the HUD, the fade and the shake.
  - **A frame that drew more than 550** would write over the look-at and then the display list.
- **The display list.** `BuildFrame` keeps each frame's length in `gDisplayListLength` and the longest so far in
  `gLongestDisplayList`, a running maximum nothing else reads. Nothing checks either against the 2,560.

**Measured** (ares, the original ROM). Each frame's `gMatrixHead` and `gDisplayListLength`, over 3,268 frames:
- **18 places reached by warps,** standing, then walking forward. In some, the walk took Brian into a neighbouring
  map. The map is recorded every fourth frame, and the results by map come from those frames.
- **The Start menu.**
- **A battle in the first field.** The script set it up: an encounter forced, the two monsters' type set to 0, the
  spirits set to 50, Brian's HP kept full and his MP set to 99 (current and maximum, up from 15). One spell of each
  element was cast.
- In the field: at most 174 matrices (map 0) and 687 commands (map 8); with Brian standing in map 26's densest view
  (room 0, where the first draw list holds 286 models: [MAPS.md](MAPS.md)), 357 matrices and 1,106 commands.
- In the battle: at most 196 matrices (while a spell was drawn) and 1,195 commands.

These are only the frames measured. A fuller battle, a place not measured or a modification can use more, and
nothing stops at either limit.

**Pacing:**
- **The field, the ending and the staff credits** send a frame only after two retraces since the last
  (`gRetraceCount >= 2`): at most 30 frames a second at NTSC's 60 fields. A slower frame waits longer. The
  scheduler sends both its messages, a retrace (1) and a task done (2), on one queue (`gSchedDoneQueue`):
  `WaitForScheduler` takes messages until one of the type it wants arrives and drops the others; the first frame
  waits for a retrace, each later one for the last task's end and then until two retraces are counted; the count is
  reset after the frame is sent, so retraces that pass while a frame is built count toward the next.
- **The Start menu, the title, the splash and the epilogue** wait only for the scheduler.
- **Measured** in ares on the original ROM, counting `BuildFrame` calls (the frames built) against libultra's count
  of the VI's retraces (`__osViIntrCount`) and the buffers the graphics thread shows (`osViSwapBuffer`):
  - the field, 299 frames in 598 retraces, and the staff credits, 299 in 598: two retraces a frame, 30 a second;
  - the Start menu, idle and turning pages, 299 frames in 299 retraces each, and the whole epilogue, 3,570 frames in
    3,569: one retrace a frame, 60 a second;
  - every frame built was shown.

  The credits' window was their first 300 frames, and the ending was started by memory writes, as the last boss's
  defeat starts it. No loop builds more than a frame a retrace: the scheduler's graphics thread waits until the VI
  no longer shows a frame's buffer before it sends the frame (`nnScWaitTaskReady`). So the menu's and the epilogue's
  frames are retraces: the menu's 32-frame page turn takes about half a second,
  and the epilogue's 3,571 frames about 60 seconds. ares models the RCP's timing approximately, so these are the
  emulator's rates: on a console, a frame the RCP takes longer than a retrace to draw would wait for the next one.
  The splash and the title's menu also read the controller once a retrace in ares, so they run at 60 frames a second.
- **No fixed time step.** `FieldLoop` measures a time each frame (`gFrameDeltaMicros`), but no game C reads it: the
  game's logic steps once per frame, whatever the frame's length.

## The camera

**The state.** `gCamera` (`Camera`, 0x88 bytes) holds:
- the eye (`cam_x/y/z`) and the point it looks at (`focus_x/y/z`);
- its yaw and pitch;
- the spring that moves it (`cam_speed_*`, `pull`, `drag`);
- the orbit around the target (`orbit_yaw`, `orbit_speed`, `orbit_pull`, `orbit_drag`);
- the setup's distance and heights;
- the pitch and yaw limits;
- the target (`target_transform`).

The field names come from vbhayden's Quest 64 work, checked against this game's code. Three fields are only zeroed
(`unk30`, `unk38`, `unk50`) and one is never touched (`unkA`).

**The modes** (`Camera.mode`, the index of `gCameraModeHandlers`):

| Mode | Handler | What it does | Set by |
|---|---|---|---|
| `CAMERA_FOLLOW` 0 | `CameraMode_Field` | trails the target at the setup's distance (below) | a setup; a random battle's intro (`BattleStartCamera`: 60 frames, the enemy as the target; a boss battle's skips that step) |
| `CAMERA_FIXED` 1 | `CameraMode_Fixed` | the eye stays at the setup's x, y, z and turns to the target, within the setup's pitch and yaw limits | a setup |
| `CAMERA_FOLLOW_BEHIND` 2 | `CameraMode_Field` | as 0, but always turning behind the target, as if B were held | a setup |
| `CAMERA_SCRIPTED` 3 | `AimFixedCamera` | keeps the yaw only; the scene places the eye and the focus | the ending's scenes, the staff credits |
| `CAMERA_BATTLE` 4 | `CameraMode_Battle` | the battle's orbit, then `CameraMode_Field` | the battle's start, after the intro (`BattleStartCamera` adds the map's row of `gBattleCameraMapAdjust` to the height and the planar distance, or sets the last boss's own); the action camera |
| `CAMERA_AFTER_BATTLE` 5 | `CameraMode_AfterBattle` | 15 frames, then 75 turning toward the yaw saved at the battle's start, then the setup's mode and flags | `StartAfterBattleCamera` |

Counted from the typed map sources: the 36 maps hold 330 camera setups.
- 151 are `CAMERA_FOLLOW`, 166 `CAMERA_FIXED` and 13 `CAMERA_FOLLOW_BEHIND` (all in interiors).
- None is `CAMERA_SCRIPTED`.
- 46 submaps have two setups or more.

**Following** (`CameraMode_Field`). The eye is held by a spring whose rest length is the setup's distance from the
target, with a pull of 0.02 and a drag of 0.8 per frame. Farther than that, it is pulled in; nearer, it is pushed
away at half strength.
- **Vertically,** a spring moves the eye toward its wanted height, rising at 0.8 of the pull and falling at 0.2 of
  it. The wanted height is the setup's camera height above the target, or 30 above any drawn NPC within 30 units
  (`CameraAboveNpcs`), and in a battle no lower than Brian.
- **Walls:** a floor poll (`PollWorldCollision`) keeps it out of them.
- **The orbit** turns toward `orbit_yaw` while `CAMERA_TURN` or `CAMERA_TURN_KEEP` is set.
  - With `CAMERA_BEHIND` (B held, or mode 2), `orbit_yaw` is behind the target.
  - Within 25 units it is the target's side, so the camera does not run into Brian.
- **The focus** follows the target's height with its own spring (a flying monster: its `flyY`).

**The flags** (`Camera.flags`):

| Flag | Set by | What it does |
|---|---|---|
| `CAMERA_TURN` 0x04 | `CameraMode_Field`, each frame: B held or mode 2 (outside messages, a change of place, the battle intro and an override), or the target within 25 | the orbit turns toward `orbit_yaw` |
| `CAMERA_TURN_KEEP` 0x10 | a change of place (`ClampCameraToTarget`), the battle's start, the after-battle camera; a setup's load clears it (`LoadCameraSetup`, `InitRoomCamera`, `ApplyCameraSetup`), and so does the after-battle restore | the same, until a setup is loaded |
| `CAMERA_BEHIND` 0x20 | B held, or mode 2 | `orbit_yaw` is behind the target |
| `CAMERA_OVERRIDE` 0x40 | `SnapSpellCamera`, `ApplyCameraSetup` | an override: the battle's action camera, or a boss scene's setup |
| 0x01 | `InitRoomCamera` | nothing tests it |

**The setups** (`CameraSetup`, a map's table per submap; `gDefaultCameraSetups` for a map without one).
- A setup gives the mode, a fixed eye, the heights, the distance, the limits and the view (field of view, near,
  far).
- `InitRoomCamera` loads one when a submap starts.
- On a submap with `SUBMAP_FLOOR_CAMERAS` the setup follows Brian's floor (bits 1-3 of its floor flags).
- Elsewhere L cycles the setups when there are two or more, outside battles, messages and changes of place. The
  test does not look at the camera's mode, and `BuildFrame` runs `UpdateCamera` in the ending and the staff credits
  too. In the original's data this reaches only two scenes of the staff credits, 6 and 10 (map 9 room 0, map 3 room
  0: two setups, no floor cameras), where L loads the room's next setup over the scripted camera; each of the
  ending's rooms has one setup or floor cameras.

**In battles:**
- **The orbit.** `CameraMode_Battle` snaps the orbit's angle around the battle centre to 22.5-degree steps (the angle
  is truncated toward zero, then 11.25 degrees taken off), turned by `gBattleCameraYawOffset`; L adds 45 degrees.
- **The action camera.** `SnapSpellCamera` turns the camera to an actor for a fixed time:
  - Brian's staff swing: 35 frames, started again by a combo;
  - Brian's spells: 45 frames, whatever the spell;
  - every enemy action: its cast delay + 15.

  It saves the camera in `gSavedCamera` unless an override is already running, and moves toward the actor at a
  distance from its size (`CAMERA_OVERRIDE`, `Camera.timer`). When the timer ends, `gSavedCamera` comes back.
- **After the battle,** `StartAfterBattleCamera` loads the setup again and runs `CAMERA_AFTER_BATTLE`.
  - The turn keeps the orbit's spring as it is.
  - When it ends, the setup's mode and flags come back with an orbit pull of 0.005 and a drag of 0.9. These stay
    until the next submap loads; otherwise the drag is 0.8.

**The shake and the bob:**
- **The shake.** `StartCameraShake` sets a 15-frame timer and an offset by kind. While the timer runs,
  `UpdateCamera` puts a translation by the offset after the projection, so the picture moves on the screen, and
  multiplies the offset by -0.8 for the next frame.
  - `CAMERA_SHAKE_IMPACT` (0, -0.05): a spell landing, or a boss effect step.
  - `CAMERA_SHAKE_HIT` (0.1, -0.1): Brian hurt.
  - Kinds 0 and 3 have no caller.
- **The bob.** On the ship and in the cabins (`gCameraBobRooms`: map 25's submaps 2-5, 8 and 9, and map 12's
  submap 2) the eye's height moves by sin(p1 + p2), with p1 gaining pi/120 and p2 pi/200 each frame.

## The projection and the view

`UpdateCamera` builds both every frame into the frame block:
- **The projection.** `guPerspectiveF(gFieldOfView, 4.0f / 3.0f, gNearPlane, gFarPlane)`, where `gFieldOfView` is the
  vertical field of view in degrees.
  - The camera setup gives it: counted from the typed maps, 25 to 40 degrees (mostly 35 and 38), near 15, far 1,000
    to 2,400.
  - The staff credits set 35, and each ending scene its own.
  - `gSPPerspNormalize` gets the scale `guPerspectiveF` computes.
- **The view.** `guLookAtReflectF` from the eye (with the bob) to the focus, y up. It also writes the look-at for
  texture generation.
- **The HUD's projection,** `guOrtho(-159, 159, 119, -119, 10, 200)`, made once per submap. `DrawHUD` loads it and
  multiplies a translation onto it, so its origin is the screen's top left.
- **`gTanHalfFieldOfView`** is tan(`gFieldOfView` / 2), for `WorldToScreen`.

**The props' cull** (`DrawMapProps`). A map has up to four kinds of props, models drawn facing the camera (trees and
the like): `DrawMapFrame` draws each kind with `DrawMapProps`. A prop is drawn when it is within 1,500 units of the
eye, measured horizontally, and the horizontal angle between its direction from the eye and the view direction is
under `gFieldOfView` degrees.
- **The cone.** It is horizontal, ±`gFieldOfView` around the view direction. `gCamera.yaw` points from the focus to the
  eye, hence the code's added pi. A prop's size is not taken into account: its origin (x, z) decides.
- **What it covers.** The picture reaches furthest sideways at its two corners on the side the camera pitches toward:
  the lower two when it looks down. With the aspect a, t = tan(fov/2) and the camera pitched by θ, those corners'
  horizontal angle is atan(a · t / (cos θ − t · sin |θ|)). The cone covers the picture while that stays under the
  field of view.
  - **A level camera** (θ = 0): up to an aspect of tan(fov)/tan(fov/2), which is 2.10 at 25 degrees, 2.22 at 35 and
    2.31 at 40.
  - **The pitch narrows it.** At 4:3 the cone covers the picture to a pitch of about 37 degrees (39 at a field of
    view of 25). At 16:9 it covers it only to about 22-24 degrees.
  - **Within the game's border.** The 304x224 picture inside the 8-pixel border reaches less far: about 40-42
    degrees at 4:3, and 26.5-27 at 16:9.
- **Measured** (ares, the original ROM, 817 sampled frames: the places and the battle above). The pitch ran from -6
  to 27 degrees:
  - -6 to 12 in the towns, the fields, the castles, the caves, the forests, the ship and map 34;
  - up to 20 under two interiors' following cameras (maps 13 and 14), and about 24 under a fixed camera (map 15);
  - about 24 for most of the battle, and up to 27.

  In every sampled frame the cone covered the picture at 4:3, and at 16:9 within the border. The battle's camera
  came within 0.1 degree of the edge.
- **The setups allow steeper cameras** (counted from the typed maps).
  - A following camera settles at about atan((camera height − focus height) / distance): 28 of the 164 following
    setups give 20 to 30 degrees.
  - That matched the frames measured in eight maps, but it is not a bound. Near NPCs the camera rises above them
    (`CameraAboveNpcs`): in maps 13 and 14 it reached 20 and 17 degrees over setups of -1 and 2.
  - A fixed camera's pitch follows Brian, within its setup's limits when it has them. 20 of the 166 fixed setups
    allow more than 27 degrees, up to 48, and 12 set no upper limit.
  - Under such a camera, a prop near a lower corner of the picture can be culled while in view, at 4:3 too. Which
    places have props under such cameras was not checked.
- **Steeper cameras seen running** (Project64: 329 logged samples of `gCamera`'s pitch and of the aspect in
  `gProjectionMtxF`, read from the game's memory, so the emulator's display settings change none of them; the 16:9
  build below and the original ROM).
  - **Observed.** In the 16:9 build: Melrode's following camera at 30.3 degrees beside an NPC (field of view 35), the
    camera after a battle at 27.2 (38), and map 13's fixed cameras at 47.8 (submap 14, its setup's upper limit) and
    up to 65.3 (submap 12, whose setup sets no upper limit; 35). The original ROM was sampled up to 20.1 (map 13,
    submap 17). The aspect read 1.778 in every sample of the build and 1.333 in every sample of the original. No prop
    was seen to disappear.
  - **Calculated** from those pitches (the bordered picture's lower corners against the cone): at 16:9, 36.7 degrees
    for Melrode's camera against a cone of 35, 38.1 after a battle against 38, and 49.6 to 74.2 for map 13's against
    35, all past it. At 4:3 the same pitches give 29.2 and 30.4, inside the cone, and 41.4 to 69.4 for map 13, past it
    too. Map 13's 4:3 figures are computed only: the original was not sampled in submaps 12 or 14. The camera's pitch
    does not depend on the aspect, which enters only the projection.
  - **Not checked:** whether a prop stood in those corners. A prop there would be culled while in view; none was seen
    to vanish.

**The other culls:**
- **NPCs** (`DrawNPCs`) are drawn within 300 units of Brian, measured horizontally (distance² under 90,000). Within
  about 141 units of him (distance² under 20,000) they are filtered bilinearly, and point-sampled beyond.
- **The map's geometry** is drawn by the tile set's neighbourhood around the eye ([MAPS.md](MAPS.md)), and its display
  lists hold RSP culls (`G_CULLDL`, 1,348 in the decoded lists).
- **The far plane and the fog** close the distance.

**Screen positions from the world** (`WorldToScreen`). It transforms a point by the view matrix, and when the point
is in front of the near plane gives x = 160 - 160 · 0.75 · ox / w and y = 120 + 120 · oy / w, with w = oz ·
`gTanHalfFieldOfView`.
- **Its 0.75 is the 4:3 aspect,** written separately from `UpdateCamera`'s.
- **The HUD's markers and the damage numbers use it.** One value is read by game logic: the NPC talk marker's screen
  y (`gMarkerScreenY`) picks the text window. Brian's talk code calls `OpenMessageWindow(gMarkerScreenY < 0x46 ? 0 :
  1)` (`src/game/player.c`), and window type 0 is the lower one (`src/game/message.c`). So a marker above y 70 on the screen opens
  the lower window, and the upper one otherwise.

## Lights, fog and the time of day

**The day** (`src/game/lighting.c`):
- `gTimeOfDay` counts frames from 0 to `DAY_LENGTH` (27,000).
- It runs in towns and fields only, outside battles, the item menu and messages (`UpdateTimeOfDay` also tests a
  field freeze, `gFieldFreeze`, which the game only ever sets to 0).
- Only the lights and the sky's palettes (`src/game/lighting.c`), the maps' palette fade (`FadeMapPalette`) and the inn's
  rest, which moves it on 9,000 frames, read it: no NPC, encounter, enemy, door or map object code does.
- A new game starts at `TIME_OF_DAY_NEW_GAME` (7,875).
- At the end of a day `gDayCount` goes up (to `DAY_COUNT_MAX`, 999; `SetTimeOfDay` counts to 9,999).
- `gPlayTime`, the saved play time in minutes, gains one every `PLAY_MINUTE_TICKS` (1,501) calls of
  `UpdateTimeOfDay` within one room, up to `PLAY_TIME_MAX`. `InitDayPalette` zeroes the count (`gPlayTimeTicks`) at
  every field start, and nothing else reads it: each room's partial minute is lost, and a stay shorter than 1,501
  frames never counts. A defect of the original, marked `BUG` in the source; a port that keeps the save list's
  times as the original shows them keeps it.

**The lights.** A submap's light record (`MapLight`) gives the light keys. Each key holds a time, four colours (the
ambient, the directional light, the camera's light, and the fog's) and a fog range.
- **Interpolation.** `UpdateMapLights` interpolates the colours and the fog between the keys around the light time.
- **The light time.**
  - **In towns and fields** it is the world's clock: `UpdateTimeOfDay` sets it to `gTimeOfDay` every frame the clock
    runs, whatever the record's flags.
  - **Elsewhere** it stands. `LIGHT_CYCLE` would make it run there, but only the towns' and fields' records have that
    flag.
  - **At a submap's start** (`InitDayPalette`) it begins at the world's time when the record has `LIGHT_WORLD_CLOCK`
    (the towns' and fields' main records, and the three forests'). Otherwise it begins at 0, with a cycle as long as
    the last key's time.
- **The lights** (`Lights3`), set each frame:
  - the ambient;
  - one directional light: under `LIGHT_CYCLE` a sun that turns with the light time (the towns' and fields' main
    records); otherwise the record's own direction when it gives one, and the fixed direction (-89, 89, 20) when it
    does not;
  - two lights from the fixed direction (-89, 89, 20) carried through the view matrix: a light fixed to the camera.
- **The fog's colour** is the key's fourth colour. On maps with `MAP_FOG_SKY` it is also the frame's clear colour.
- **The fog's range** goes to `gSPFogPosition` every frame. The shadows set it reversed.
- **The light animations** (`gLightAnims`, eight, stepped in `BuildFrame`) override the colours, the lights or their
  directions for the map's lights and for the actors'.

**The palettes that change at run time:**
- **The sky's.** A sky record brings four palettes (`gSkyPalettes`). `StartPaletteFade` and `StepPaletteFade` fade
  `gFadingPalette` between them over 128 frames, when the light time reaches the next of `gDayPalettePeriods`
  (5,625, 9,000, 19,125, 21,375). The sky's display lists load `gFadingPalette`.
  - **Only the next period is tested** (`gNextDayPeriod`, which only moves forward; `InitDayPalette` sets it from the
    time when a submap starts).
  - A clock set forward past several periods fades through them one after another, 128 frames each.
  - A clock set back changes nothing until it reaches that next period.
- **The maps'.** `FadeMapPalette` fades `gMapPalette` between three palettes `LoadMap` reads once (`gMapDayPalettes`,
  from the segment `sky_palettes`, an older name), by the ranges of `gMapPaletteKeys`. The maps' CI8 textures load
  `gMapPalette` as their palette (counted: 50 palette loads), all but map 29's. Its statics start as a fade with 1
  step left, a total of 0 and no palettes, so a first call that wanted palette 1 (a time from 20,250 to 25,874)
  would read through a NULL pointer, a TLB miss that stops the thread, before it divided by that 0. Every identified
  path to the first call wants palette 0 (every title follows `ResetTimeOfDay`'s 7,875, the time is not saved, and
  the ending's 16,875 and the staff credits' 13,500 want palette 0 too), and no shipped path is known to reach the
  palette-1 case: a latent defect, marked `BUG`, that a modification or a port reaches by starting or restoring the
  clock in that range.
- **The lava's.** Map 29's CI8 textures load their own palette, `gLavaPalette` (counted: 4 palette loads).
  `UpdateLavaPalette` turns 19 of its colours by one each frame on that map.
- **`RotatePalette`** turns `gRotatingPalette` by one colour each frame, but no list loads it: no word in the ROM
  holds its address.

## The graphics census

`tools/gfx_census.py` decodes display lists with one F3DEX 1.x decoder. What it counts statically is what the
decoded lists hold, and it does not decode every list in the ROM (below). What it counts at run time is what the game
sent in the frames captured, and nothing beyond them. Neither shows that a renderer would draw the game correctly.

**The microcode:**
- **Graphics: F3DEX 1.23.** `InitFrameTask` points every graphics task at it, and the build defines `F3DEX_GBI`.
- **Audio:** `aspMain` ([AUDIO.md](AUDIO.md)). The platform report lists both.

**Statically** (counted). The census decodes the 3,705 display lists of the typed `gfx` files (the maps 1,358, the
NPC files 1,269, the monster sets 739, the shared blocks 163: interiors_common 90, the region blocks 56,
gameplay_common 10, field_shared 7; the bosses 152, Brian's model 21, segment 1's three sky lists) and segment 1's
five named lists, each counted once.
- **Not decoded:**
  - the 122 display lists typed inside record files: the maps' 66 (their props' lists among them, with 21 CI4
    textures), the spell bank's 52 (its effects) and Brian's model's 4;
  - the 61 lists the NPC files keep as raw data (`RawGfx`);
  - the lists of models no map draws that the shared blocks keep as raw pieces.

  What the census says of the static data is said of the decoded lists only.
- **Never used in the decoded lists:** a matrix load, a call or a branch to another list, a branch on depth
  (`G_BRANCH_Z`), a vertex modification, a line, or a matrix pop.
- **Outside them:** three of Brian's lists branch to a shared one (`gsSPBranchList`,
  `assets/brian_model/lists_03E30.gfxrecords.inc.c`), so a renderer needs G_DL's branch form.
- **The commands most used:**
  - triangles in pairs (`G_TRI2`, 57,538) and vertex loads (16,416);
  - tile settings (14,276) and pipe syncs (10,272);
  - 7,165 image settings, each with a load sync, for 7,100 tile loads, 54 palette loads and 11 block loads.
- **Render modes:** nine values, seven of them with the fog blender in the first cycle. The counts are settings, not
  lists (a list may set several):
  - `G_RM_FOG_SHADE_A, G_RM_RA_ZB_OPA_SURF2`, 3,484 settings;
  - the texture-edge cutout `G_RM_AA_ZB_TEX_EDGE2` (263);
  - decals `G_RM_RA_ZB_OPA_DECAL2` (116);
  - translucent `G_RM_AA_ZB_XLU_SURF2` (71) and `G_RM_AA_ZB_XLU_DECAL2` (13);
  - `G_RM_AA_ZB_OPA_SURF2` (13);
  - the shadows' `G_RM_ZB_XLU_DECAL2`;
  - one 1-cycle `G_RM_OPA_SURF`;
  - 0 in segment 1's frame setup, before any draw sets its own.
- **Combiners:** nine. The most common is the lit, textured, environment-added one, `(TEXEL0 × SHADE)` then `+
  ENVIRONMENT`. The monsters' models use it and set no environment colour, nor does `DrawEnemies`: they add the
  colour the draws before them left, in `BuildFrame`'s order the translucent models' black (0, 0, 0, the prop alpha:
  `DrawMapTranslucent`) in a frame that draws a translucent model, a scrolling texture or a flame, and otherwise the
  actor light's
  (`StepLightAnim(gActorLightAnim)` in `DrawBrian`: its colour channel, black with the channel off, alpha 0xB4). A
  renderer that does not carry the environment colour from draw to draw changes the enemies' colour whenever the
  actor light has one.
- **Textures,** by their render tiles' formats:
  - RGBA16 (6,486), I4 (548), CI8 (69, with RGBA16 palettes), IA4 (6) and I8 (2). A 4-bit texture's image is set up
    as 8-bit for its load (`gDPLoadTextureTile_4b`), so the image settings alone would show I8 and IA8;
  - wrap, mirror and clamp. Of 7,111 render tiles, 4,250 wrap both ways and 1,462 mirror both ways;
  - no mip-mapping: the geometry mode's LOD bit is never set, and the texture LOD mode is TILE wherever it is set.

**In the C** (counted: 547 GBI macro sites in the game's units): the 2D layer's texture rectangles and palette
loads, the matrices and the environment colours, most with values computed per frame.

**At run time** (measured). 22 frames as the game sent them to the RSP, captured in ares on the original ROM:
- the splash screen;
- the Start menu;
- 18 places;
- two frames of the battle's spells.

Each list was walked with its segments (`tools/gfx_census.py runtime`):
- **Calls** go one level deep. The frame's list calls segment 1's lists and the data's (1,955 calls), and none of
  those calls another.
- **Branches:** each frame that draws the world follows one (20 in all): Brian's lists, above.
- **Matrices:** the frame's own list loads every modelview matrix (1,924 loads, all `G_MTX_LOAD | G_MTX_NOPUSH`).
  None is loaded inside a called list, and nothing pushes or pops.
- **Images:** the colour image is one of the two framebuffers, or the depth buffer for its clear. No texture is
  loaded from a framebuffer or from the depth buffer.
- **Render modes:** 14 values, the decoded lists' nine plus five:
  - the 2D layer's 1-cycle `G_RM_XLU_SURF` and `G_RM_CLD_SURF`, set by the C;
  - three 2-cycle translucent modes after `G_RM_PASS`:
    - `G_RM_ZB_XLU_SURF2`, from the C's lists and the spell bank's;
    - `G_RM_AA_ZB_XLU_SURF2`, from the C;
    - `G_RM_ZB_CLD_SURF2`, from the spell bank's puffs, sparkles and projectiles.
- **Combiners:** 18.
- **Cycle types:** 2-cycle (216 settings), 1-cycle (37) and FILL for the clears.
- **Textures,** by their render tiles: RGBA16, CI8, IA4, I4, I8 and CI4.
- **Lights:** the frames that draw the world load `G_MV_L0` to `L3`: three directional lights and the ambient.

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must
supply, and the findings a port must handle.

- **Widescreen.** Three places assume 4:3:
  - the projection's aspect (`UpdateCamera`);
  - `WorldToScreen`'s 0.75;
  - the 320-wide screen of the 2D layer and its 8-pixel border.

  - **The props' cone** covers a 16:9 picture only while the camera's pitch stays under about 22 degrees (27 within
    the game's border). The battle's camera and the steeper setups exceed that (above), so a widescreen port widens
    the cone, for example to the corner angle above.
  - **The HUD's markers and the damage numbers** follow `WorldToScreen`. The talk marker's y must keep its value,
    because the text window's choice reads it.
- **Higher frame rates.** The logic steps once per frame, at most 30 a second, and the draw functions step it. A port
  that interpolates must record a whole tick at the end of `BuildFrame` and not call the draws again:
  - the camera's eye and focus (a setup change snaps);
  - the actors' transforms and animation frames (an animation switch snaps);
  - the map objects, the doors, the animated models on their paths, the floating models' sway, the spinning props;
  - the scrolling props and the flames' frames;
  - the effects;
  - the palettes (the maps', the lava's, the sky's fade) and the light animations;
  - the fade and the HUD's moving parts;
  - gameplay, which a port that draws apart from its logic must move into its tick: `DrawDialogueBox` closes a
    message window, counts `gMessageWindowsOpen` down and takes a choice box's answer (`gMessageChoice`,
    `gSavePromptHand`), and a boss's battle, every return of control after a message window and the ending's page
    timer wait for the count to reach 0; `ItemMenu` uses the chosen item (it takes it from the inventory, closes the
    menu and starts Brian's use); `SpiritGainWindow`, which `DrawHUD` draws, adds the chosen spirit and ends its window
    (`DrawHUD` is skipped after the last boss); the draw pass's random draws ([BATTLE.md](BATTLE.md)); and three
    lists the draw builds, which the logic reads the next frame: the NPCs within 300 units of Brian (`DrawNPCs`:
    `gNpcsDrawn`, `gNpcsDrawnList`), which talking (`FindTalkTarget`), the pushes (`PushBrianOutOfEnemies`,
    `PushNPCOutOfBrian`) and the camera's lift over NPCs (`CameraAboveNpcs`) read; the enemies drawn (`DrawEnemies`:
    `gDrawnEnemies`), for the pushes; and the props of the tiles around the camera's eye (`SortMapModels`:
    `gPropsNear`), for the three pushes.
  - **The first frame of a room reads the last room's NPC list** (a defect of the original). `SetupNPCs` counts the new
    room's NPCs from 0 and spawns them over the first slots of `gNpcs`. It clears neither the list nor the slots past
    the new count, which still hold the last room's NPCs where they stood. Until the first `DrawNPCs` the list points
    at both, and two readers run before it:
    - **The push.** After all but two of the game's 538 doors `MoveBrian` runs on that first frame, and it pushes Brian
      out of a listed NPC, one of the last room's too. (Those two doors, with `DOOR_ARRIVE_STANDING`, and every warp hold
      him still for 15 frames.) Passing 134 of the doors can leave an NPC of the last room listed, but nearly always too
      far from where he arrives. At one door it always stands close enough: from map 17 submap 0 through door 1, an NPC
      3.4 units away moves him 4 units aside (seen in ares). At eight more it can, if an NPC that wanders has walked
      there: map 6 submap 0's doors 2 to 6, and map 13's submap 10 doors 0 and 1 and submap 15 door 1. (By distance only:
      walls, which can keep an NPC away, were not considered.)
    - **The camera.** The following camera, which keeps its eye above NPCs near it (`CameraAboveNpcs`), reads the list
      later in that frame, after a warp too. An NPC of the last room within 30 units of the eye makes it aim 30 units
      above that NPC for one frame, which moves it less than two hundredths of the way (`gCamera.pull`, 0.02, times 0.8
      up or 0.2 down).

    A port that clears the list at the set-up changes these arrivals.
- **The renderer's contract.** The renderer must support:
  - F3DEX 1.23 commands, with G_DL's call and branch forms;
  - the RDP's 2-cycle mode with the fog blender;
  - three directional lights and an ambient, and texture generation from the look-at;
  - mirror and clamp addressing, and palettes that change at run time;
  - decals, and translucency in the game's own order, with no sorting;
  - fill rectangles: in FILL mode for the frame's two clears and for the lines that frame the item menu
    (`src/game/hud.c`), and in 1-cycle mode, blended, for the title screen's fade (`src/title_overlay/title_fade.c`).

  The census lists what the decoded lists and the captured frames used.
  - **The view sits on the projection stack.** `UpdateCamera` loads the projection and multiplies the view onto it,
    so the modelview holds only each draw's model matrix. The lights and texture generation therefore work in world
    space, which is why the camera's light is carried through the view matrix.
  - **Framebuffers in the game's frames.** The game's C uses the frame's framebuffers only as the colour image, for
    the VI's swap and the scheduler's wait, and clears them once at the start. In the 22 frames captured, no texture
    came from a framebuffer or the depth buffer. The screen transitions were not captured.
  - **The Controller Pak manager** uses no display list. Before the scheduler starts, the CPU writes its screens into
    two framebuffers of its own (0x80200000 and 0x80225800; [SAVE.md](SAVE.md)).
- **Fixed memory.** The framebuffers (`gFramebuffer0/1`), the depth buffer and the frame blocks (`gFrames`) are at
  fixed addresses ([ARCHITECTURE.md](ARCHITECTURE.md)). The display lists carry RDRAM addresses: segment 0 is
  physical.
- **Capacities.**
  - A port that keeps the frame block must keep the 550-matrix pool and the 2,560-command list, or bound them. A
    modification that draws more risks both, since only some effects and the dust stop themselves (above). The
    frames measured used at most 357 matrices and 1,195 commands.
  - The props' 1,500-unit range, the NPCs' 300 and the far plane are the game's draw distance.

## Changing the view

- **A map's cameras:** the camera setups in the map's records (`assets/map_NN/*.maprecords.inc.c`, typed:
  [MAPS.md](MAPS.md)), each with its mode, eye, heights, distance, limits and view. Keep a change with
  `tools/asset_patches.py`, as for any generated file.
- **The field of view, near and far:** the setup's `view`. The cone cull follows the field of view.
- **The aspect:** `UpdateCamera`'s 4.0f / 3.0f and `WorldToScreen`'s 0.75, together.
- **The day's length:** `DAY_LENGTH`, the two palettes' key times (`gDayPalettePeriods`, `gMapPaletteKeys`) and the
  light records' keys, together. Every town's, field's and forest's light table ends at 27,000. `UpdateMapLights`
  looks for the key past the light time with no bound, so a longer day needs longer tables.
- **The clock's step:** the step `UpdateTimeOfDay` adds each frame. The day's tests are crossings and ranges (`>=`,
  `<`), so a larger step meets every key but the maps' short key at 26,999, which repeats the night palette.

**Tried: a modified build.** It changes `UpdateCamera`'s aspect to 16.0f / 9.0f, `WorldToScreen`'s factor to 0.5625
and the clock's step to 8.
- **The build:** it differs from the original ROM in those three constants and the header's checksum, and nothing
  moves.
- **In ares:** every frame's projection had the aspect 16:9, and the clock gained 8 a frame in towns and fields.
- **The picture** is anamorphic: squeezed in the 320x240 framebuffer and right on a 16:9 screen. The 2D layer stays
  320 wide, so it is stretched there.
- **The props' cone was not changed.** Within the border it covers such a picture to a pitch of about 27 degrees
  (above).
- **In Project64,** with its display set to 16:9, the picture was right and showed more of the scene at the sides.
  The cameras ran up to 65 degrees (above) and no prop was seen to disappear. The HUD, the menus and the message
  windows were stretched sideways, as the 2D layer's 320-wide screen predicts.

## Not covered, and known limits

- **The camera's paths in the scenes** (the ending's scenes, the staff credits' flights) are the scenes' own data
  ([GAME_FLOW.md](GAME_FLOW.md)).
- **The census does not render,** so a renderer's fidelity is not shown here. Its runtime counts cover only the
  frames captured.
- **The camera's behaviour** is read from the code.
  - The frames measured saw modes 0, 1 and 4, the flags 0x01, 0x04, 0x10 and 0x40, and fields of view of 35 and 38.
  - Modes 2, 3 and 5 and `CAMERA_BEHIND` were not seen running.
- **The static census** decodes the typed `gfx` files and segment 1's named lists, not every list (above).
- **The props under steep cameras:** which places have props where a camera can pitch past the cone's cover was not
  checked, though such cameras were seen running (above).
- **The screen transitions** (a battle's start, a change of place) are not among the frames captured.
- **The 0x10 bytes after the look-at** are unaccounted for.
