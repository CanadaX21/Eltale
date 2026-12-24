# The view: frame, camera, lights and sky

[Documentation](README.md) · Rendering and presentation

This page explains how the game renders each frame:
- how a frame is constructed, and the memory that it uses;
- the graphics state at each drawing step, and how each kind of object is blended into the image;
- the camera and its modes;
- the projection and what is culled;
- the lights, the fog, the sky and the day's palettes;
- the graphics commands the game uses.

Read it before you change the camera or the lighting, or port the game to another renderer. It also documents how the
game uses the N64's graphics hardware.

**Where to find the rest.** [EFFECTS.md](EFFECTS.md) has the shadows, particles and flames, [INTERFACE.md](INTERFACE.md)
the 2D layer drawn on top, and [ARCHITECTURE.md](ARCHITECTURE.md) maps the source.

**How it is known.** Each statement says:
- **read from the code** (the default): from the C this source builds;
- **measured**: counted in an emulator on the original ROM, for the frames named;
- **seen**: read from the display list that drew a picture of the original game, captured in ares. It shows what the
  game asked the graphics hardware for in that frame; what the hardware makes of it is the platform's part;
- **counted**: counted over the ROM's data by `tools/gfx_census.py` or from the typed map sources.

**On this page:** [Where it lives](#where-it-lives) · [The frame](#the-frame) · [What a draw finds](#what-a-draw-finds)
· [The camera](#the-camera) · [The projection and the view](#the-projection-and-the-view) · [Lights, fog, the sky and
the time of day](#lights-fog-the-sky-and-the-time-of-day) · [The graphics census](#the-graphics-census) · [Changing the
view](#changing-the-view) · [For a port](#for-a-port) · [Limits](#limits)

## Where it lives

| File | What |
|---|---|
| `src/system/main.c` | `BuildFrame` (each frame's display list), `InitGraphics`, `InitFrameTask`, the mode loops and their pacing |
| `src/graphics/camera.c` | the camera: its modes, setups, the projection and view (`UpdateCamera`), the battle's action camera (`SnapSpellCamera`), the shake and the bob |
| `src/graphics/lighting.c` | the time of day, the lights and their animations, the sky's palette fade |
| `src/world/map.c` | the map's drawing: `DrawMapFrame`, the props and their cull (`DrawMapProps`), the sky (`DrawSky`), the maps' palette fade (`FadeMapPalette`), the lava's palette (`UpdateLavaPalette`), `RotatePalette` |
| `src/system/math.c` | matrices, and `WorldToScreen` |
| `src/graphics/shadow.c` | shadows |
| `src/actors/model.c` | drawing a model; `AdvanceAnimation` |
| `src/graphics/camera.h` | the camera's modes, flags and shake kinds |
| `src/graphics/lighting.h` | the day's constants |
| `src/graphics/graphics_types.h` | `Camera`, `CameraSetup`, `MapLight` and its flags |
| `src/system/system_types.h` | `FrameDynamic` |

## The frame

The game builds one display list per frame in the frame's own block. `gFrames[2]`: `BuildFrame` builds one while the RSP
draws the other.

**The display list's opening** (`BuildFrame`):
1. Segment 0 is 0 (physical addresses), segment 1 the shared display lists (`gSegment1Data`, loaded by `InitGraphics`),
   segment 2 this frame's `FrameDynamic`. Nothing else sets a segment.
2. The frame setup, segment 1's `gFrameSetupDL`. It sets:
   - the viewport, 320x240 and centred;
   - the scissor, (8,8)-(312,232);
   - the clip ratio, 3;
   - the starting modes: every geometry mode off, no render mode yet, alpha compare off, no mip-mapping, no palette. It
     also turns the RDP's dithering on, which gives the frame buffer a fine checker pattern. (At start-up the game
     switches on the video interface's filter that smooths the pattern on its way to the screen:
     `osViSetSpecialFeatures`.)

   (Counted: decoded from the ROM.)
3. The depth buffer is cleared by FILL to 0xFFFC, then the frame's framebuffer is filled with the sky's clear colour (in
   the field, the ending and the staff credits) or black. Both fills cover (8,8)-(311,231): the picture is 304x224, with
   8 pixels left blank on each side. The clear colour (`gSkyFillR` and the rest) is set by `StepLightAnim`, which the
   frame runs after the clear (on `MAP_FOG_SKY` maps the fog colour it computes, else black; the map's light animation
   first, the actor light's last), so each frame clears with the colour the last light animation stepped in the frame
   before left: a change shows a frame late.
4. The cycle type is set to 2-cycle.

**The world, in this order** (the field, the ending's scenes and the staff credits):
1. the camera (`UpdateCamera`), the lights' directions and the fog's range (`UpdateFrameLights`);
2. the sky, under `LIGHT_SKY`;
3. the map (`DrawMapFrame`): the first list of its models, the late list, the spinning models, then the props (the trees
   and the like);
4. Brian (unless `GAME_STATE_HIDE_BRIAN`), the people, the map objects;
5. the see-through pass (`DrawMapTranslucent`): the see-through models and the water, the scrolling textures, the
   flames;
6. the enemies, the boss;
7. the shadows;
8. the particles (`DrawDust`): puffs, smoke, sparkles;
9. the effects with slots of their own (`UpdateEffects`): the staff's hits, the glows, the rings, the spells' models,
   the damage numbers;
10. the screen fade (in the ending and the staff credits after the letterbox's two black bars, which the same call
    draws);
11. the message windows, the HUD, the item bar;
12. in the staff credits, the credit images.

The order is part of the picture: what is drawn late finds the settings that earlier draws left ("What a draw finds",
below).

The other modes draw only their 2D screens: the Start menu, the title, the splash and intro, and the epilogue.

**Drawing is also updating.** `UpdateCamera` runs the camera's mode, and the draws step what they draw:
- `DrawBrian`, `DrawNPCs`, `DrawEnemies`, `DrawBoss` and `DrawMapObjects` all call `AdvanceAnimation`.
- `DrawMapFrame` moves the animated models along their paths (`gMapModelPaths`) and sways the water surfaces. It picks
  the nearest music source and starts or stops its song ([AUDIO.md](AUDIO.md)), and fades the maps' palette and turns
  the rotating one (`FadeMapPalette`, `RotatePalette`). The scrolling textures scroll, the flames change frame and the
  spinning models turn as they are drawn. The doors are stepped elsewhere: `FieldLoop` calls `UpdateDoorAnimations`, and
  the draw only places them.
- `StepLightAnim` steps the map's light animation, twice a frame on a map with `LIGHT_SKY` (before the sky and before
  the map). It steps the actors' light animation twice too: in `DrawBrian` and before the shadows.
- `UpdateEffects` spawns and steps the dust, the puffs and the sparkles as it draws the effects
  ([EFFECTS.md](EFFECTS.md)).
- `DrawScreenFade` steps the fade. Its data is `src/graphics/screen_fade.c`'s: `gScreenFadeGfx` draws `gScreenFadeQuad`,
  the screen as a quad, in the environment colour `DrawScreenFade` sets from the ramp's current entry; with
  `FADE_SETUP`, `gScreenFadeSetupGfx` first sets an opaque mode and fills two rectangles black, (0, 0)-(319, 40) and (0,
  200)-(319, 239). The ramps (`gFadeRampBlack16`, `gFadeRampWhite16`, `gFadeRampBlack32`, `gFadeRampWhite32`,
  `gCritFade`) are `FadeRGBA` steps, one a frame; the 32-step ramps hold eight more full entries no fade reaches.
  `gCritFade` is the flash of a critical hit, four grey steps.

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
  (`&gSegment2Matrices[gMatrixHead] + 3`). The models load theirs as the modelview (`G_MTX_LOAD | G_MTX_NOPUSH`). The
  shake's matrix and the HUD's origin go onto the projection instead ("The projection and the view"). Nothing pushes or
  pops the matrix stack.
  - **Four places test the count** against `EFFECT_MATRIX_LIMIT` (486). The staff's hit effects, the glows and the dust
    stop there, matrix by matrix. A projectile's model is tested once, then takes one matrix per part.
  - **Everything else takes its matrices unchecked:** the map, the props, the models, the shadows (at most 64), the
    ground rings (up to 64), the HUD, the fade and the shake.
  - **A frame that drew more than 550** would write over the look-at and then the display list.
- **The display list.** `BuildFrame` keeps each frame's length in `gDisplayListLength` and the longest so far in
  `gLongestDisplayList`, a running maximum nothing else reads. Nothing checks either against the 2,560.

**Measured** (ares, the original ROM). Each frame's `gMatrixHead` and `gDisplayListLength`, over 3,268 frames:
- **18 places reached by warps,** standing, then walking forward. In some, the walk took Brian into a neighbouring map.
  The map is recorded every fourth frame, and the results by map come from those frames.
- **The Start menu.**
- **A battle in the first field.** The script set it up: an encounter forced, the two monsters' type set to 0, the
  spirits set to 50, Brian's HP kept full and his MP set to 99 (current and maximum, up from 15). One spell of each
  element was cast.
- In the field: at most 174 matrices (map 0) and 687 commands (map 8); with Brian standing in map 26's densest view
  (room 0, where the first draw list holds 286 models: [MAPS.md](MAPS.md)), 357 matrices and 1,106 commands.
- In the battle: at most 196 matrices (while a spell was drawn) and 1,195 commands.

These are only the frames measured. A fuller battle, a place not measured or a modification can use more, and nothing
stops at either limit.

**Pacing:**
- **The field, the ending and the staff credits** send a frame only after two retraces since the last
  (`gRetraceCount >= 2`): at most 30 frames a second at NTSC's 60 fields. A slower frame waits longer. The scheduler
  sends both its messages, a retrace (1) and a task done (2), on one queue (`gSchedDoneQueue`): `WaitForScheduler` takes
  messages until one of the type it wants arrives and drops the others; the first frame waits for a retrace, each later
  one for the last task's end and then until two retraces are counted; the count is reset after the frame is sent, so
  retraces that pass while a frame is built count toward the next.
- **The Start menu, the title, the splash and the epilogue** wait only for the scheduler.
- **Measured** in ares on the original ROM, counting `BuildFrame` calls (the frames built) against libultra's count of
  the VI's retraces (`__osViIntrCount`) and the buffers the graphics thread shows (`osViSwapBuffer`):
  - the field, 299 frames in 598 retraces, and the staff credits, 299 in 598: two retraces a frame, 30 a second;
  - the Start menu, idle and turning pages, 299 frames in 299 retraces each, and the whole epilogue, 3,570 frames in
    3,569: one retrace a frame, 60 a second;
  - every frame built was shown.

  The credits' window was their first 300 frames, and the ending was started by memory writes, as the last boss's defeat
  starts it. No loop builds more than a frame a retrace: the scheduler's graphics thread waits until the VI no longer
  shows a frame's buffer before it sends the frame (`nnScWaitTaskReady`). So the menu's and the epilogue's frames are
  retraces: the menu's 32-frame page turn takes about half a second, and the epilogue's 3,571 frames about 60 seconds.
  ares models the RCP's timing approximately, so these are the emulator's rates: on a console, a frame the RCP takes
  longer than a retrace to draw would wait for the next one. The splash and the title's menu also read the controller
  once a retrace in ares, so they run at 60 frames a second.
- **No fixed time step.** `FieldLoop` measures a time each frame (`gFrameDeltaMicros`), but no game C reads it: the
  game's logic steps once per frame, whatever the frame's length.

## What a draw finds

The RSP and the RDP keep every setting until a command changes it, and this game leans on that. A display list in the
data brings only part of what it needs. (The *environment* below is one colour and one opacity that the RDP keeps for
the lists' colour formulas. The code sets it. A formula may add the colour or multiply by it, and may multiply the
texture's alpha by the opacity.)

| A list of the world sets for itself | It takes from whatever ran before it |
|---|---|
| its textures, its combiner and its render mode; whether it is lit, fogged, culled and tested for depth | the lights; the fog's colour and range; the environment colour and its alpha; the texture filter; the palette mode |

Counted over the 3,696 such lists (the maps' and the shared blocks', Brian's, the people's, the monsters' and the
bosses'): none sets a light, the fog, the environment or the filter. 47 of the maps' turn the palette mode on for their
parts with palettes, and off again. (Two kinds bring less. The models of the maps' props, 38 more, hold triangles alone,
and each runs right after the setup list of its kind; the 15 lists of the scrolling textures are drawn with a texture
that the code loads.) The code sets these things between the draws, often once for a whole run of them. **So how a thing
looks depends on when in the frame it is drawn.** In the frame's order:

| Drawn | Lights | Environment: the colour added, the alpha | Filter |
|---|---|---|---|
| the sky | none (its list turns them off) | not added: its texture is multiplied by it, the tint | smooth |
| the map's models, the spinning ones, the props (trees and the like, always facing the camera) | **the place's** | black, 180 | smooth |
| Brian | **the characters'** | black, 180 | smooth |
| the people | the characters' | black, 180 | smooth near Brian, hard farther off ("The other culls") |
| the map objects (chests and the like) | the characters' | black, 180 | **the last person's** |
| the see-through models and the water, the scrolling textures | **the characters'** | black, the map's `gPropAlpha` (120 to 200) | smooth; a scrolling texture keeps the last person's when the frame has no see-through model, no water |
| the flames | none | black, each flame's own flicker | smooth |
| the enemies, the boss | the characters' | **what the last draw above left** | smooth |
| the shadows, the dust, the battle's marks, the spells | none; the characters' for a spell's model marked as lit | their own | smooth; hard for the damage numbers |

Seen: the lights and the environment of every draw in 84 captured frames (fields, a town by day and by night, caves,
fights, spells, the ending). The filter's column is read from the code, and seen changing from person to person.

What follows from it in the original's pictures:
- **The characters are lit apart from the place,** and so is the scenery that is drawn after them ("Two sets of lights",
  below).
- **Some monsters' see-through parts change with the scenery.** The Multi Optics, the Scorpion, the Blood Gel, the Pixie
  and the boss Fargo have parts whose opacity is their texture's alpha times the environment's, and neither their lists
  nor `DrawEnemies` and `DrawBoss` set that. It is 180 of 255 when the map's tiles (its ground squares,
  [MAPS.md](MAPS.md)) drawn in this frame hold no see-through model, no water and no scrolling texture, and the map's
  `gPropAlpha` when they do. Seen in the Blue Cave (map 26, where `gPropAlpha` is 120): a Scorpion's parts at 180 near
  the entrance, the Multi Optics' at 120 farther in, after twelve triangles of see-through scenery. (A flame drawn last
  would leave its flicker; none of these is met where there are flames.)
- **A chest can look hard-edged or smooth** by how far off the last person drawn stands.
- **After the shadows the fog is turned round and black** ([EFFECTS.md](EFFECTS.md#the-shadows)). Nothing drawn later
  uses the fog, so the original never shows it.

A renderer that draws each kind by itself, in batches or in another order must give every draw these settings itself.

### How each kind meets the picture behind it

Which kind uses which render mode is the game's doing. What a mode does is the RDP's, and given here as the platform
documents it.

| Kind | Tests depth | Writes it | How it is mixed in | Modes |
|---|---|---|---|---|
| the sky | no | no | covers everything: it is drawn first | `G_RM_OPA_SURF` |
| solid surfaces: most of the maps, Brian, the people, the monsters | yes | yes | covers what is behind it | `G_RM_RA_ZB_OPA_SURF2`, `G_RM_AA_ZB_OPA_SURF2` |
| cut-outs: trees, railings, leaves; parts of many monsters, of Brian and of a few people | yes | yes | a texel is there or not, by its alpha | `G_RM_AA_ZB_TEX_EDGE2` |
| marks on a surface: paths, door frames, the shadows | only where the depth is the surface's own | no | covers the surface, or is mixed with it by its alpha | `G_RM_RA_ZB_OPA_DECAL2`, `G_RM_AA_ZB_XLU_DECAL2`, `G_RM_ZB_XLU_DECAL2` |
| see-through things: water, glass, flames, parts of some monsters | yes | no | its colour times its alpha, plus what is behind times the rest | `G_RM_AA_ZB_XLU_SURF2` |
| the dust, the battle's marks, the spells | yes (not the sparkle bursts; the damage numbers are drawn as the 2D layer is) | no | the same ([EFFECTS.md](EFFECTS.md#how-an-effect-gets-its-colour)) | `G_RM_ZB_XLU_SURF2`, `G_RM_ZB_CLD_SURF2`, `G_RM_CLD_SURF2` |
| the 2D layer | no | no | a texel is drawn unless its alpha is 0; a few parts by their alpha | `G_RM_OPA_SURF`, `G_RM_XLU_SURF`, `G_RM_CLD_SURF` |

- **The fog** is mixed into the world's surfaces, the marks on them and the see-through scenery. The sky, the flames,
  the effects and the 2D layer leave it out.
- **Nothing is sorted from back to front.** See-through things are drawn in the frame's order, and within a kind in the
  order of its list. Where two overlap, the later one lies over the earlier, whichever is nearer.
- **A mark must come after its surface,** whose depth it is compared with. Most marks lie on the model that holds them.
  The maps' late list ([MAPS.md](MAPS.md)) is drawn after all the other solid models: 92 of its 97 models hold a mark
  (counted).
- **No texture has smaller versions of itself** (mip-maps). Far things therefore look hard-edged and shimmer, whatever
  the filter.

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

**Following** (`CameraMode_Field`). The eye hangs on a spring that holds its distance from the target, on whatever side
of him it is; only a few things take it round him. Each frame, with the target at T, the eye at E and the point looked
at, F:

```
# on the ground (x and z)
d = the distance from E to T;  D = the setup's distance
push = (T - E) * (1 - D / d) * pull                  toward T when farther than D; away, and halved, when nearer
speed += push;   E += speed;   speed *= drag
if d < 25:                        turning = yes; if T faces the eye, wanted angle = T's nearer side, so that he passes it
else if B is held, or CAMERA_FOLLOW_BEHIND:     turning = yes; wanted angle = behind T
turn = orbit_speed + (if turning: orbit_pull * (the eye's angle round T - the wanted angle))
E goes round T by `turn`, toward the wanted angle;   orbit_speed = turn * orbit_drag
the room's camera walls, where it has any, push E out (a floor poll with a radius of 4)
# the eye's height
want = the greater of the floor under E and T.y + the setup's camera height
       (or 30 above a drawn person's feet, when the eye is within 30 units of them on the ground and they are less than 20
       above `want`; in a battle never below Brian's feet)
speed_y += (want - E.y) * pull * (0.8 going up, 0.2 going down);   E.y += speed_y;   speed_y *= drag
# the point looked at
F.x, F.z = T's
speed_F += (T.y + the setup's focus height - F.y) * pull * 2;   F.y += speed_F;   speed_F *= drag * 0.8
if E is within 0.5 of F in both x and z:   E.x += 0.5;   E.z += 0.5
```

`pull` is 0.02 (0.01 in a fight's opening shot and at a defeat), `drag` 0.8, `orbit_pull` 0.005 and `orbit_drag` 0.8
(0.9 after a battle, until the next room): all but the 0.9 seen in the game's memory in 87 captured frames. For a flying
monster T.y is its `flyY` in the last step. The person is the first one drawn that fits (`CameraAboveNpcs`).
- **When it turns.** B and `CAMERA_FOLLOW_BEHIND` count only outside messages, changes of place, a battle's opening and
  an override; the rule for d < 25 rests during a change of place. `CAMERA_TURN_KEEP` keeps the turning on with a wanted
  angle of its own: in a battle (below), in the last 75 frames of the after-battle camera, and from Brian's step into a
  door (the door's angle plus 180 degrees) until the next room sets its camera up.
- **Whether T faces the eye** is judged by `target_yaw`, the camera's yaw, which stands still while d < 25. Brian's
  stick is read by the same yaw, so his course does not swing while he passes the camera.
- **The camera's walls** are not those that stop Brian ([MOVEMENT.md](MOVEMENT.md)). 41 of the 258 submaps have any: 40
  in maps 13 to 17, 20 to 24 and 30, and one in map 11 (counted). In the towns and nearly all the open land nothing
  pushes the eye aside.

**The flags** (`Camera.flags`):

| Flag | Set by | What it does |
|---|---|---|
| `CAMERA_TURN` 0x04 | `CameraMode_Field`, each frame: B held or `CAMERA_FOLLOW_BEHIND` (outside messages, a change of place, the battle intro and an override), or the target within 25 | the orbit turns toward `orbit_yaw` |
| `CAMERA_TURN_KEEP` 0x10 | a change of place (`ClampCameraToTarget`), the battle's start, the after-battle camera; a setup's load clears it (`LoadCameraSetup`, `InitRoomCamera`, `ApplyCameraSetup`), and so does the after-battle restore | the same, until a setup is loaded |
| `CAMERA_BEHIND` 0x20 | B held, or `CAMERA_FOLLOW_BEHIND` | `orbit_yaw` is behind the target |
| `CAMERA_OVERRIDE` 0x40 | `SnapSpellCamera`, `ApplyCameraSetup` | an override: the battle's action camera, or a boss scene's setup |
| 0x01 | `InitRoomCamera` | nothing tests it |

**The setups** (`CameraSetup`, a map's table per submap; `gDefaultCameraSetups` for a map without one).
- A setup gives the mode, a fixed eye, the heights, the distance, the limits and the view (field of view, near, far).
- `InitRoomCamera` loads one when a submap starts.
- On a submap with `SUBMAP_FLOOR_CAMERAS` the setup follows Brian's floor (bits 1-3 of its floor flags).
- Elsewhere L cycles the setups when there are two or more, outside battles, messages and changes of place. The test
  does not look at the camera's mode, and `BuildFrame` runs `UpdateCamera` in the ending and the staff credits too. In
  the original's data this reaches only two scenes of the staff credits, 6 and 10 (map 9 room 0, map 3 room 0: two
  setups, no floor cameras), where L loads the room's next setup over the scripted camera; each of the ending's rooms
  has one setup or floor cameras.

**In battles:**
- **The orbit.** Between the shots below the camera follows Brian, in a monster's turn too, and looks over him at the
  battle's centre: the wanted angle is the side of him turned away from that centre. `CameraMode_Battle` snaps that
  angle to 22.5-degree steps (it is truncated toward zero, then 11.25 degrees taken off), turned by
  `gBattleCameraYawOffset`; L adds 45 degrees. The rest is the following above.
- **The action camera.** `SnapSpellCamera` turns the camera to an actor for a fixed time:
  - Brian's staff swing: 35 frames, started again by a combo;
  - Brian's spells: 45 frames from the button press, whatever the spell (the spell itself leaves 17 frames after the
    press);
  - every enemy action: its cast delay + 15.

  The count goes down before the frame's camera is worked out, and at 0 the saved camera is back in that same frame, so
  a shot is in one picture less than its count.

  It saves the camera in `gSavedCamera` unless an override is already running (`CAMERA_OVERRIDE`, `Camera.timer`), and
  puts the eye at once in its new place, low and close to the actor. With D the greater of the actor's radius and
  height, doubled, times its scale, plus 40, the eye stands D + 10 away, on the side the fight's orbit has at that
  moment (`orbit_yaw`), and 16.5 above the actor's feet, or above the height a flying monster flies at, but never below
  Brian's feet. The following camera's spring then draws it in to a distance of D and a height of 15. (For the last boss
  D is his height times his scale, plus 40, and the height 20.) When the timer ends, `gSavedCamera` comes back. (Seen in
  every captured shot of five fights: D to the hundredth, the start at D + 10 and 16.50, and the drawing in.)
- **The opening shot** (`BattleStartCamera`, 60 frames; not in a boss's battle). It looks at one of the enemies, picked
  at random. The line from Brian to that enemy is turned by 22.5 degrees, and the eye stands on it behind the enemy or,
  by another roll, on Brian's side of it. It stands twice the enemy's radius or height (the greater, times its scale)
  plus 15 away, and 15 above the floor under it (under a flying one too), but never below Brian's feet. The spring then
  draws back to one and a half times that distance. After it the eye is set 50 units behind Brian, as seen from the
  middle of the battle's circle, and 30 above him, and the orbit takes over.
- **After the battle,** `StartAfterBattleCamera` loads the setup again and runs `CAMERA_AFTER_BATTLE`.
  - The turn keeps the orbit's spring as it is.
  - When it ends, the setup's mode and flags come back with an orbit pull of 0.005 and a drag of 0.9. These stay until
    the next submap loads; otherwise the drag is 0.8.

**The shake and the bob:**
- **The shake.** `StartCameraShake` sets a 15-frame timer and an offset by kind. While the timer runs, `UpdateCamera`
  puts a translation by the offset after the projection, so the picture moves on the screen, and multiplies the offset
  by -0.8 for the next frame.
  - `CAMERA_SHAKE_IMPACT` (0, -0.05): a spell landing, or a boss effect step.
  - `CAMERA_SHAKE_HIT` (0.1, -0.1): Brian hurt.
  - Kinds 0 and 3 have no caller.
- **The bob.** On the ship and in the cabins (`gCameraBobRooms`: map 25's submaps 2-5, 8 and 9, and map 12's submap 2)
  the eye's height moves by sin(p1 + p2), with p1 gaining pi/120 and p2 pi/200 each frame.

## The projection and the view

`UpdateCamera` builds both every frame into the frame block:
- **The projection.** `guPerspectiveF(gFieldOfView, 4.0f / 3.0f, gNearPlane, gFarPlane)`, where `gFieldOfView` is the
  vertical field of view in degrees.
  - The camera setup gives it: counted from the typed maps, 25 to 40 degrees (mostly 35 and 38), near 15, far 1,000 to
    2,400.
  - The staff credits set 35, and each ending scene its own.
  - `gSPPerspNormalize` gets the scale `guPerspectiveF` computes.
- **The view.** `guLookAtReflectF` from the eye (with the bob) to the focus, y up. It also writes the look-at for
  texture generation.
- **The HUD's projection,** `guOrtho(-159, 159, 119, -119, 10, 200)`, made once per submap. `DrawHUD` loads it and
  multiplies a translation onto it, so its origin is the screen's top left.
- **`gTanHalfFieldOfView`** is tan(`gFieldOfView` / 2), for `WorldToScreen`.

**The props' cull** (`DrawMapProps`). A map has up to four kinds of props, flat models drawn facing the camera (trees
and the like), turned about the vertical only: `DrawMapFrame` draws each kind with `DrawMapProps`. A prop is drawn when
it is within 1,500 units of the eye, measured horizontally, and the horizontal angle between its direction from the eye
and the view direction is under `gFieldOfView` degrees.
- **The cone.** It is horizontal, ±`gFieldOfView` around the view direction. `gCamera.yaw` points from the focus to the
  eye, hence the code's added pi. A prop's size is not taken into account: its origin (x, z) decides.
- **What it covers.** The picture reaches furthest sideways at its two corners on the side the camera pitches toward:
  the lower two when it looks down. With the aspect a, t = tan(fov/2) and the camera pitched by θ, those corners'
  horizontal angle is atan(a · t / (cos θ − t · sin |θ|)). The cone covers the picture while that stays under the field
  of view.
  - **A level camera** (θ = 0): up to an aspect of tan(fov)/tan(fov/2), which is 2.10 at 25 degrees, 2.22 at 35 and 2.31
    at 40.
  - **The pitch narrows it.** At 4:3 the cone covers the picture to a pitch of about 37 degrees (39 at a field of view
    of 25). At 16:9 it covers it only to about 22-24 degrees.
  - **Within the game's border.** The 304x224 picture inside the 8-pixel border reaches less far: about 40-42 degrees at
    4:3, and 26.5-27 at 16:9.
- **Measured** (ares, the original ROM, 817 sampled frames: the places and the battle above). The pitch ran from -6 to
  27 degrees:
  - -6 to 12 in the towns, the fields, the castles, the caves, the forests, the ship and map 34;
  - up to 20 under two interiors' following cameras (maps 13 and 14), and about 24 under a fixed camera (map 15);
  - about 24 for most of the battle, and up to 27.

  In every sampled frame the cone covered the picture at 4:3, and at 16:9 within the border. The battle's camera came
  within 0.1 degree of the edge.
- **The setups allow steeper cameras** (counted from the typed maps).
  - A following camera settles at about atan((camera height − focus height) / distance): 28 of the 164 following setups
    give 20 to 30 degrees.
  - That matched the frames measured in eight maps, but it is not a bound. Near NPCs the camera rises above them
    (`CameraAboveNpcs`): in maps 13 and 14 it reached 20 and 17 degrees over setups of -1 and 2.
  - A fixed camera's pitch follows Brian, within its setup's limits when it has them. 20 of the 166 fixed setups allow
    more than 27 degrees, up to 48, and 12 set no upper limit.
  - Under such a camera, a prop near a lower corner of the picture can be culled while in view, at 4:3 too. Which places
    have props under such cameras was not checked.
- **Steeper cameras seen running** (Project64: 329 logged samples of `gCamera`'s pitch and of the aspect in
  `gProjectionMtxF`, read from the game's memory, so the emulator's display settings change none of them; the 16:9 build
  below and the original ROM).
  - **Observed.** In the 16:9 build: Melrode's following camera at 30.3 degrees beside an NPC (field of view 35), the
    camera after a battle at 27.2 (38), and map 13's fixed cameras at 47.8 (submap 14, its setup's upper limit) and up
    to 65.3 (submap 12, whose setup sets no upper limit; 35). The original ROM was sampled up to 20.1 (map 13, submap
    17). The aspect read 1.778 in every sample of the build and 1.333 in every sample of the original. No prop was seen
    to disappear.
  - **Calculated** from those pitches (the bordered picture's lower corners against the cone): at 16:9, 36.7 degrees for
    Melrode's camera against a cone of 35, 38.1 after a battle against 38, and 49.6 to 74.2 for map 13's against 35, all
    past it. At 4:3 the same pitches give 29.2 and 30.4, inside the cone, and 41.4 to 69.4 for map 13, past it too. Map
    13's 4:3 figures are computed only: the original was not sampled in submaps 12 or 14. The camera's pitch does not
    depend on the aspect, which enters only the projection.
  - **Not checked:** whether a prop stood in those corners. A prop there would be culled while in view; none was seen to
    vanish.

**The other culls:**
- **NPCs** (`DrawNPCs`) are drawn within 300 units of Brian, measured horizontally (distance² under 90,000). Within
  about 141 units of him (distance² under 20,000) they are filtered bilinearly, and point-sampled beyond. The setting
  stays for the map objects drawn next ("What a draw finds").
- **The map's geometry** is drawn by the tile set's neighbourhood around the eye ([MAPS.md](MAPS.md)), and its display
  lists hold RSP culls (`G_CULLDL`, 1,348 in the decoded lists).
- **The far plane and the fog** close the distance.

**Screen positions from the world** (`WorldToScreen`). It transforms a point by the view matrix, and when the point is
in front of the near plane gives x = 160 - 160 · 0.75 · ox / w and y = 120 + 120 · oy / w, with w = oz ·
`gTanHalfFieldOfView`.
- **Its 0.75 is the 4:3 aspect,** written separately from `UpdateCamera`'s.
- **The HUD's markers and the damage numbers use it.** One value is read by game logic: the NPC talk marker's screen y
  (`gMarkerScreenY`) picks the text window. Brian's talk code calls `OpenMessageWindow(gMarkerScreenY < 0x46 ? 0 : 1)`
  (`src/actors/player.c`), and `MESSAGE_WINDOW_LOWER` (0) is the lower one (`src/interface/message.c`). So a marker
  above y 70 on the screen opens the lower window, and the upper one otherwise.

## Lights, fog, the sky and the time of day

**The day** (`src/graphics/lighting.c`):
- `gTimeOfDay` counts frames from 0 to `DAY_LENGTH` (27,000).
- It runs in towns and fields only, outside battles, the item menu and messages (`UpdateTimeOfDay` also tests a field
  freeze, `gFieldFreeze`, which the game only ever sets to 0).
- Only the lights and the sky's palettes (`src/graphics/lighting.c`), the maps' palette fade (`FadeMapPalette`) and the
  inn's rest, which moves it on 9,000 frames, read it: no NPC, encounter, enemy, door or map object code does.
- A new game starts at `TIME_OF_DAY_NEW_GAME` (7,875).
- At the end of a day `gDayCount` goes up (to `DAY_COUNT_MAX`, 999; `SetTimeOfDay` counts to 9,999).
- `gPlayTime`, the saved play time in minutes, gains one every `PLAY_MINUTE_TICKS` (1,501) calls of `UpdateTimeOfDay`
  within one room, up to `PLAY_TIME_MAX`. `InitDayPalette` zeroes the count (`gPlayTimeTicks`) at every field start, and
  nothing else reads it: each room's partial minute is lost, and a stay shorter than 1,501 frames never counts. A defect
  of the original, marked `BUG` in the source; a port that keeps the save list's times as the original shows them keeps
  it.

**The lights.** A submap's light record (`MapLight`) gives the light keys. Each key holds a time, four colours (the
ambient, the directional light, the camera's light, and the fog's) and a fog range.
- **Interpolation.** `UpdateMapLights` interpolates the colours and the fog between the keys around the light time.
- **The light time.**
  - **In towns and fields** it is the world's clock: `UpdateTimeOfDay` sets it to `gTimeOfDay` every frame the clock
    runs, whatever the record's flags.
  - **Elsewhere** it stands. `LIGHT_CYCLE` would make it run there, but only the towns' and fields' records have that
    flag.
  - **At a submap's start** (`InitDayPalette`) it begins at the world's time when the record has `LIGHT_WORLD_CLOCK`
    (the towns' and fields' main records, and the three forests'). Otherwise it begins at 0, with a cycle as long as the
    last key's time.
- **The lights** (`Lights3`, filled by `SetupLights`):
  - the ambient;
  - one directional light: under `LIGHT_CYCLE` the sun, which turns with the light time (the towns' and fields' main
    records); otherwise the record's own direction when it gives one, and the fixed direction (-89, 89, 20) when it does
    not;
  - the camera's light, which comes from over the camera's left shoulder wherever the camera goes: (-89, 89, 20) in the
    camera's own axes, carried through the view matrix. It fills two of the three lights with the same colour and
    direction, **so it counts twice**.
- **The sun's path.** Its direction is (-90 sin a, 90 cos a, 50), with a = 2π · (light time) / 27,000 - π. It rises in
  the east (+x) a quarter into the day, stands highest at noon (13,500), leaning to the south (+z), and sets in the
  west. It goes on round below the ground at night, so the night's directional light comes from beneath (seen in room
  4.0: from (-56, -70, 50)).
- **The fog's colour** is the key's fourth colour. On maps with `MAP_FOG_SKY` (maps 0, 26 to 29 and 35) it is also the
  frame's clear colour; elsewhere the picture is cleared to black.
- **The fog's range** goes to `gSPFogPosition` every frame. Its two numbers are not distances: they are places on the
  projected depth, from 0 to 1,000 at the far plane. With the near plane n and the far plane f, a value p lies at the
  distance 2fn / ((f + n) - (f - n)(p / 500 - 1)). In room 4.0 (n 15, f 2,400) the midnight key's 960 and 990 are 326
  and 927 units; noon's 980 is 574, and its 1,008 lies beyond the far plane, so there nothing is ever wholly fogged. The
  shadows set the range the other way round ([EFFECTS.md](EFFECTS.md#the-shadows)).

### The light on a surface

A lit, textured, fogged surface, which is most of the world, gets its colour so:

```
shade  = min(255, ambient + sun * max(0, dot(N, S)) + 2 * camera * max(0, dot(N, K)))
colour = texel * shade / 255 + environment
colour = colour * (1 - fog) + fog colour * fog
```

- The first line is the RSP microcode's, at each vertex: `sun` (the directional light) and `camera` are the two colours,
  S and K their directions, made unit length, N the vertex's normal, turned by its model's matrix and stored at unit
  length (127 is 1; nine of the maps' normals are zero, so a port should not normalise them again). A lit list's
  vertices hold normals where an unlit list's hold colours. The shade runs smoothly from vertex to vertex, so a flat
  wall can have a slanting edge between light and dark.
- The second and the third are the RDP's, for each pixel, as the list's combiner and render mode ask.
- The environment's colour is black wherever the original draws this way (below), so it adds nothing.
- **A few surfaces of the places take no light** but the fog alone: 143 of the 6,310 placed models that draw one
  (without the props and the flames) have some, counted. 83 of them show a texture at its own brightness (the stained
  glass in map 13 is one), 53 a flat white and 7 a flat black. A spell darkens those only where fog lies on them.
- The fog's factor is worked out at each vertex too, from its depth: 0 at the range's first number, full at its second,
  in between by the projected depth and not by the distance. So it rises fast at first and then slowly.

### Two sets of lights: the place's and the characters'

`UpdateMapLights` works out one set of colours a frame, the place's. `StepLightAnim` loads them, and `BuildFrame` calls
it for two "animators" (slots of `gLightAnims`), each with a rule of its own:
- **The map's** (`gMapLightAnim`), before the sky and the map: the colours as they are, or darkened by a spell (below).
- **The characters'** (`gActorLightAnim`, `mode` 2), as `DrawBrian` starts and again before the shadows. Each channel c
  of the ambient and of the two light colours becomes `c - c/4 + 63`: three quarters of it and a quarter of white. 35
  becomes 90, 150 becomes 176, 255 stays. The fog's colour is left alone.

So a character is lit more strongly than the place, and with whiter light: each channel is raised by itself, the weak
ones most. In room 4.0 at night the houses' ambient light is (37, 56, 164) and Brian's (91, 105, 186) (seen). He keeps
his own colours while the walls take on the night's. (That is said of the light: a pale floor can still look brighter
than he does.)

Nothing marks a model as a character. **The lights stay loaded until the next `StepLightAnim`: what is drawn before
`DrawBrian` has the place's, and everything after it the characters'.** Three cases follow that are easy to miss:
- **See-through scenery is lit as the characters are,** since `DrawMapTranslucent` runs after them (seen). Eight models
  of the maps' first list have see-through parts too (in rooms 3.0, 3.1, 9.0, 10.0, 10.1, 17.7, 25.4 and 34.4, counted):
  they are drawn before Brian, and so have the place's lights, and six of them an opacity of 180 (the two in 17.7 take
  theirs from their picture alone).
- **Where Brian is hidden, the people are as dark as the place.** Under `GAME_STATE_HIDE_BRIAN` `BuildFrame` leaves
  `DrawBrian` out, and with it the characters' lights: the people of the ending's first six scenes get the place's (seen
  in the first two). They are raised again only before the shadows, when the people are drawn already. The staff credits
  hide him in every scene, and show no people.
- **A spell darkens the place and not the characters.**

A renderer that lights each model from its own room record alone draws the characters as dark as the walls.

**Two things the code has and the game never uses.** An animator could also add a colour to what is drawn, through the
environment (`SetLightAnimColours`), or turn the lights (`SetLightAnimDirections`). Nothing calls either (no call, jump
or stored address in the whole ROM, and no code that forms one), so the colour added stays black. (It would reach the
ground, the buildings, the people and the objects, but not the props, the see-through scenery, the sky or the effects,
and the monsters only in frames without see-through scenery.) And `UpdateFrameLights` fills a set of lights of its own
(`gFrameLights`) that no list loads. What counts of that function are the directions it works out for both animators
(`gLightDirections`) and the fog's range (`gFogNear`, `gFogFar`).

### A spell's darkening

When a spell's first shot is made, whoever casts it, `SpawnSpell` starts an animation on the map's animator: in eight
steps the place's lights, its fog colour and the sky's tint are scaled from 232 down to 64 of 256, a quarter, and held
(`gSpellCastLights`). When no spell is left in flight, 30 frames pass, and eight steps bring the light back
(`gSpellEndLights`, 88 to 255).
- **How long the steps take.** Each call of `StepLightAnim` is one step. A map with a sky calls it twice a frame, before
  the sky and before the map: four frames there, eight elsewhere. The sky is drawn between the two, so it runs one step
  behind the land.
- **What stays bright:** the characters, the scenery drawn after them, the effects and the HUD. The spell lights up the
  fight by contrast.
- **Seen** in room 2.0, Brian's Fire Ball: the land's ambient light falls from (164, 151, 184) to (41, 38, 46) between
  the second and the sixth picture after the spell appears; the sky's tint is 88 when the land has reached 64; the land
  is still dark in the fortieth picture and bright again in the fiftieth. The lights on Brian and the monsters are the
  same in all the pictures, and so are their colours on the screen (compared piece by piece in three of them).
- **The backdrop stays bright too,** on the maps where it takes the fog's colour (`MAP_FOG_SKY`): the clear colour is
  the one the last `StepLightAnim` left, the characters', which no spell scales. Seen in the Blue Cave: (8, 8, 41)
  throughout, while the rock's light and its fog fall to a quarter. Far rock then no longer fades into the backdrop's
  colour but into a darker one.
- **A spell cast within those 30 frames** (read from the code, not seen) is darkened for eight frames only: its cast
  sets the same timer to 8, the wait then runs out, and the light comes back while the spell still flies.

### The sky

`DrawSky` draws it first, under the light record's `LIGHT_SKY`: maps 0 to 12, the forests (31 to 33) and map 34 have
such records. It is a drum around the camera:
- **Where.** Its middle is at the camera's x and z, 10 units below the eye. It is never turned, so a cloud or a painted
  hill keeps its place by the compass.
- **Its shape** is one of three display lists of segment 1, picked by the sky's record (`gSkyRecords`, the light
  record's `skyRecord`). All have a radius of 300:

  | Skies | From, to | Lid | Floor |
  |---|---|---|---|
  | 0, 1 | -85 to 90 | yes, in one colour | no |
  | 2 | -100 to 100 | no | yes |
  | 3 to 7 | -90 to 90 | yes | yes |

  The rim of skies 0 and 1 is about 15 degrees above the eye's level. While Brian walks in the open fields the picture
  ends just under it. The lid comes into view, where nothing covers it, when the camera stands lower than the point it
  looks at: in several towns, in the opening shot of a fight with a flying monster, and in some scenes (calculated from
  the cameras' setups; seen in the ending's second scene). Sky 2, which has no lid, belongs to one light record of
  map 0.
- **How it is drawn.** It neither tests nor writes the depth, takes no light and no fog, and everything else covers it.
  So only its angles count, not its size, and the far plane does not cut it.
- **Its colour** is its texture (CI8, 64 x 32 pieces) times a tint: white, or a spell's darkening. The palette is
  `gFadingPalette`, which follows the hour ("The palettes that change at run time").

**The palettes that change at run time:**
- **The sky's.** A sky record brings four palettes (`gSkyPalettes`). `StartPaletteFade` and `StepPaletteFade` fade
  `gFadingPalette` between them over 128 frames, when the light time reaches the next of `gDayPalettePeriods` (5,625,
  9,000, 19,125, 21,375: in turn the morning's, the day's, the evening's and the night's). The sky's display lists load
  `gFadingPalette`.
  - **Only the next period is tested** (`gNextDayPeriod`, which only moves forward; `InitDayPalette` sets it from the
    time when a submap starts).
  - A clock set forward past several periods fades through them one after another, 128 frames each.
  - A clock set back changes nothing until it reaches that next period.
- **The maps'.** `FadeMapPalette` fades `gMapPalette` between three palettes `LoadMap` reads once (`gMapDayPalettes`,
  from `day_palettes`; pictures in `assets/world/palettes/day_palettes/`), by the ranges of `gMapPaletteKeys`: palette 0
  by day, from 5,625 (faded in over 128 frames), 1 in the evening, from 20,250 (28 frames), and 2 at night, from 25,875
  to 5,624 (28 frames). The maps' CI8 textures load `gMapPalette` as their palette (counted: 50 palette loads), all but
  map 29's. Its statics start as a fade with 1 step left, a total of 0 and no palettes, so a first call that wanted
  palette 1 (a time from 20,250 to 25,874) would read through a NULL pointer, a TLB miss that stops the thread, before
  it divided by that
  0. Every identified path to the first call wants palette 0: every title follows `ResetTimeOfDay`'s 7,875, the time is
     not saved, and the ending's 16,875 and the staff credits' 13,500 want palette 0 too. No shipped path is known to
     reach the palette-1 case. It is a latent defect, marked `BUG`, that a modification or a port reaches by starting or
     restoring the clock in that range.
- **The lava's.** Map 29's CI8 textures load their own palette, `gLavaPalette` (counted: 4 palette loads).
  `UpdateLavaPalette` turns 19 of its colours by one each frame on that map.
- **`RotatePalette`** turns `gRotatingPalette` by one colour each frame, but no list loads it: no word in the ROM holds
  its address.

## The graphics census

`tools/gfx_census.py` decodes display lists with one F3DEX 1.x decoder. What it counts statically is what the decoded
lists hold, and it does not decode every list in the ROM (below). What it counts at run time is what the game sent in
the frames captured, and nothing beyond them. Neither shows that a renderer would draw the game correctly.

**The microcode:**
- **Graphics: F3DEX 1.23.** `InitFrameTask` points every graphics task at it, and the build defines `F3DEX_GBI`.
- **Audio:** `aspMain` ([AUDIO.md](AUDIO.md)). The platform report lists both.

**Statically** (counted). The census decodes the 3,705 display lists of the typed `gfx` files (the maps 1,358, the NPC
files 1,269, the monster sets 739, the shared blocks 163: interiors_common 90, the region blocks 56, gameplay_common 10,
field_shared 7; the bosses 152, Brian's model 21, segment 1's three sky lists) and segment 1's five named lists, each
counted once.
- **Not decoded:**
  - the 122 display lists typed inside record files: the maps' 66 (their props' lists among them, with 21 CI4 textures),
    the spell bank's 52 (its effects) and Brian's model's 4;
  - the 61 lists the NPC files keep as raw data (`RawGfx`);
  - the lists of models no map draws that the shared blocks keep as raw pieces.

  What the census says of the static data is said of the decoded lists only.
- **Never used in the decoded lists:** a matrix load, a call or a branch to another list, a branch on depth
  (`G_BRANCH_Z`), a vertex modification, a line, or a matrix pop.
- **Outside them:** three of Brian's lists branch to a shared one (`gsSPBranchList`,
  `assets/actors/brian/model/lists_03E30.gfxrecords.inc.c`), so a renderer needs G_DL's branch form.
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
- **Combiners:** nine. The most common is the lit, textured, environment-added one, `(TEXEL0 × SHADE)` then
  `+ ENVIRONMENT`. The colour it adds is the one the draws before left, and in the shipped game that is always black.
  What does show is the environment's alpha, in the see-through parts of some monsters ("What a draw finds").
- **Textures,** by their render tiles' formats:
  - RGBA16 (6,486), I4 (548), CI8 (69, with RGBA16 palettes), IA4 (6) and I8 (2). A 4-bit texture's image is set up as
    8-bit for its load (`gDPLoadTextureTile_4b`), so the image settings alone would show I8 and IA8;
  - wrap, mirror and clamp. Of 7,111 render tiles, 4,250 wrap both ways and 1,462 mirror both ways;
  - no mip-mapping: the geometry mode's LOD bit is never set, and the texture LOD mode is TILE wherever it is set.

**In the C** (counted: 547 GBI macro sites in the game's units): the 2D layer's texture rectangles and palette loads,
the matrices and the environment colours, most with values computed per frame.

**At run time** (measured). 22 frames as the game sent them to the RSP, captured in ares on the original ROM:
- the splash screen;
- the Start menu;
- 18 places;
- two frames of the battle's spells.

Each list was walked with its segments (`tools/gfx_census.py runtime`):
- **Calls** go one level deep. The frame's list calls segment 1's lists and the data's (1,955 calls), and none of those
  calls another.
- **Branches:** each frame that draws the world follows one (20 in all): Brian's lists, above.
- **Matrices:** the frame's own list loads every modelview matrix (1,924 loads, all `G_MTX_LOAD | G_MTX_NOPUSH`). None
  is loaded inside a called list, and nothing pushes or pops.
- **Images:** the colour image is one of the two framebuffers, or the depth buffer for its clear. No texture is loaded
  from a framebuffer or from the depth buffer.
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
- **Texture generation:** 45 of the typed lists turn it on (counted): shiny parts of monsters (28 lists), of Beigis (7),
  of people (8) and of Brian (2). The RSP then takes the texture's place from the normal, seen from the camera (the
  look-at that `UpdateCamera` writes), in place of the vertex's own coordinates, so the shine slides over the part as it
  or the camera turns.

## Changing the view

- **A map's cameras:** the camera setups in the map's records (`assets/world/maps/NN_<name>/*.maprecords.inc.c`, typed:
  [MAPS.md](MAPS.md)), each with its mode, eye, heights, distance, limits and view. Keep a change with
  `tools/asset_patches.py`, as for any generated file.
- **The field of view, near and far:** the setup's `fieldOfView`, `nearPlane` and `farPlane`. The cone cull follows the
  field of view.
- **The aspect:** `UpdateCamera`'s 4.0f / 3.0f and `WorldToScreen`'s 0.75, together.
- **The day's length:** `DAY_LENGTH`, the two palettes' key times (`gDayPalettePeriods`, `gMapPaletteKeys`) and the
  light records' keys, together. Every town's, field's and forest's light table ends at 27,000. `UpdateMapLights` looks
  for the key past the light time with no bound, so a longer day needs longer tables.
- **The colour of daylight:** the colours of the outdoor light records' keys (`LightKey`; 17 lists: maps 0 to 12, of
  which 11 has two, and 31 to 33). **Daylight is brighter than white, so a moderate change of its colours shows in the
  shadows alone.** A surface that faces both lights gets the ambient colour, the sun's and twice the camera's, and what
  passes 255 is cut off, each channel by itself ("The light on a surface"). At noon in the Holy Plains the sums are 735,
  675 and 725. A channel tints the daylit land only where its sum stays below 255, so choose the sum first and then its
  parts. In the game's own records only the blue of maps 9 and 10 does so, with 120 and 115 at noon. Three things go
  with it:
  - the fog, the fourth colour of a key, which colours all that is far away;
  - the sky, which takes no light: each hour has a palette of its own (`assets/world/skies/sky_0/pal_0` to `pal_3`:
    morning, day, evening, night; map 11 has `sky_1`);
  - the figures, who keep three quarters of each channel and 63 more ("Two sets of lights"), and so stay nearly white
    where the land is tinted.
- **The clock's step:** the step `UpdateTimeOfDay` adds each frame. The day's tests are crossings and ranges (`>=`,
  `<`), so a larger step meets every key but the maps' short key at 26,999, which repeats the night palette.

**Tried: a modified build.** It changes `UpdateCamera`'s aspect to 16.0f / 9.0f, `WorldToScreen`'s factor to 0.5625 and
the clock's step to 8.
- **The build:** it differs from the original ROM in those three constants and the header's checksum, and nothing moves.
- **In ares:** every frame's projection had the aspect 16:9, and the clock gained 8 a frame in towns and fields.
- **The picture** is anamorphic: squeezed in the 320x240 framebuffer and right on a 16:9 screen. The 2D layer stays 320
  wide, so it is stretched there.
- **The props' cone was not changed.** Within the border it covers such a picture to a pitch of about 27 degrees
  (above).
- **In Project64,** with its display set to 16:9, the picture was right and showed more of the scene at the sides. The
  cameras ran up to 65 degrees (above) and no prop was seen to disappear. The HUD, the menus and the message windows
  were stretched sideways, as the 2D layer's 320-wide screen predicts.

<a id="what-a-camera-or-a-light-moves-besides-the-picture"></a>

### What a camera or a light affects besides the picture

**A camera setup** (`CameraSetup`) does more than frame the room, because other parts of the game ask where the camera
is.

| You change | What follows from it |
|---|---|
| where the camera looks from: its type, place, distance, yaw limits | **which way the stick takes Brian.** His stick is turned by the camera's yaw (`BrianFieldMovement`), so a fixed camera moved to the other side of a room turns "up" round with it. **Which trees are solid.** In the rooms divided into tiles, Brian, people and enemies are pushed out of the props of the tiles around the camera's eye, not around themselves ([MAPS.md](MAPS.md), "Collision"): a tree by Brian, far from the eye, does not stop him. **The random numbers,** which the drawing takes part in ([BATTLE.md](BATTLE.md#the-random-numbers)) |
| the field of view | which props are drawn (`DrawMapProps` culls by it); where the marks over the figures stand, which are placed through it (`WorldToScreen`) |
| the near and far planes | **the fog.** Its two numbers are places between the planes, not distances (above), so the same light record fogs nearer or farther under another camera. The shadows fade by the same range. Nothing nearer than the near plane gets a mark or a number. The sky is not cut by the far plane. The ground is drawn only for the tiles round the camera, whatever the far plane |
| the order or the number of a room's setups | the floors' camera bits, which name a setup by its place in the list ([MOVEMENT.md](MOVEMENT.md)), and the order in which L steps through them. Nothing checks the number: on a floor that names a setup past the list, the camera takes what lies behind it for one and calls a mode's function by it. Two rooms of the original have such floor, 10.1 (44 faces) and 11.0 (28), outside the walls that keep Brian in |
| its height and distance, in a room with fights | the battle camera, which is the room's setup raised and drawn back by the map's row of `gBattleCameraMapAdjust` |

**A light record** (`MapLight`, its `LightKey`s) changes only what is seen, but in more places than the room. The
figures take three quarters of its colours and a quarter of white ("Two sets of lights"), and a spell's darkening is a
part of them ("A spell's darkening"). The shadows fade where its fog is full. On the maps with `MAP_FOG_SKY` its fog
colour also clears the screen. And its `skyRecord` picks the sky, with the palettes that fade with the hour.

Three rules hold for its keys, since `UpdateMapLights` looks for the key after the hour with no end and then takes the
one before it: the keys' times must rise, the first must be 0, and **the last must lie past every hour the room can
have**. All 97 lists of keys in the game begin at 0 and end at 27,000, a day's length.

**Inside a building or a dungeon the time stands still** (`InitDayPalette`), so only the first key is ever seen there,
or, with `LIGHT_WORLD_CLOCK`, the light of the hour at which Brian came in.

A record can light several rooms of its map, and 46 do.

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

- **Widescreen.** Three places assume 4:3:
  - the projection's aspect (`UpdateCamera`);
  - `WorldToScreen`'s 0.75;
  - the 320-wide screen of the 2D layer and its 8-pixel border.

  - **The props' cone** covers a 16:9 picture only while the camera's pitch stays under about 22 degrees (27 within the
    game's border). The battle's camera and the steeper setups exceed that (above), so a widescreen port widens the
    cone, for example to the corner angle above.
  - **The HUD's markers and the damage numbers** follow `WorldToScreen`. The talk marker's y must keep its value,
    because the text window's choice reads it.
- **Higher frame rates.** The logic steps once per frame, at most 30 a second, and the draw functions step it. A port
  that interpolates must record a whole tick at the end of `BuildFrame` and not call the draws again. Then the battles
  stay the original's: the random numbers, the matrices taken and the lists that the drawing leaves for the next step
  are as they were. Drawing again changes all three ([BATTLE.md](BATTLE.md), "For a port"). What it records:
  - the camera's eye and focus. Where the game sets the camera down it jumps, and the two steps must not be mixed: in
    `InitRoomCamera`, `LoadCameraSetup`, `ApplyCameraSetup`, `SnapSpellCamera` and `LoadEndingScene`, and in both steps
    of `BattleStartCamera`. (The staff credits' flights set it in every frame, along a path, and do not jump);
  - the actors' transforms and animation frames (an animation switch snaps);
  - the map objects, the doors, the animated models on their paths, the water surfaces' sway, the spinning models;
  - the scrolling textures and the flames' frames;
  - the effects;
  - the palettes (the maps', the lava's, the sky's fade) and the light animations;
  - the fade and the HUD's moving parts;
  - gameplay, which a port that draws apart from its logic must move into its tick: `DrawDialogueBox` closes a message
    window, counts `gMessageWindowsOpen` down and takes a choice box's answer (`gMessageChoice`, `gSavePromptChoice`),
    and a boss's battle, every return of control after a message window and the ending's page timer wait for the count
    to reach 0; `ItemMenu` uses the chosen item (it takes it from the inventory, closes the menu and starts Brian's
    use); `SpiritGainWindow`, which `DrawHUD` draws, adds the chosen spirit and ends its window (`DrawHUD` is skipped
    after the last boss); the draw pass's random draws ([BATTLE.md](BATTLE.md)); and three lists the draw builds, which
    the logic reads the next frame: the NPCs within 300 units of Brian (`DrawNPCs`: `gNpcsDrawn`, `gNpcsDrawnList`),
    which talking (`FindTalkTarget`), the pushes (`PushBrianOutOfEnemies`, `PushNPCOutOfBrian`) and the camera's lift
    over NPCs (`CameraAboveNpcs`) read; the enemies drawn (`DrawEnemies`: `gDrawnEnemies`), for the pushes; and the
    props of the tiles around the camera's eye (`SortMapModels`: `gPropsNear`), for the three pushes.
  - **What moves in the world lies in one place.** Each of these models takes a matrix from the frame's pool
    (`drawMtx[]`, counted by `gMatrixHead`), and the display list names it by its number, through segment 2. So a
    finished list can be drawn a second time with a copy of the pool in which each matrix lies between the last step's
    and this one's, without calling the game. The view is not in the pool: make it anew from the mixed eye and focus.
    And the number does not say whose matrix it is, since one tree more in view moves all that follow. Give each its
    owner where it is taken: in the map's drawing (`src/world/map.c`, eight places), the figures' parts
    (`src/actors/model.c`), the effects (`src/graphics/effects.c`, three), the dust (`src/graphics/dust.c`), the shadows
    (`src/graphics/shadow.c`) and the camera's shake (`src/graphics/camera.c`). A slot used again for another thing, a
    spark's or a spell's, needs a count of its own. The HUD's six (`src/interface/hud_items.c`) and the screen fade's
    one (`src/graphics/screen_fade.c`) can stay as they are. (Worked out from the code, not built.)
  - **The first frame of a room reads the last room's NPC list** (a defect of the original). `SetupNPCs` counts the new
    room's NPCs from 0 and spawns them over the first slots of `gNpcs`. It clears neither the list nor the slots past
    the new count, which still hold the last room's NPCs where they stood. Until the first `DrawNPCs` the list points at
    both, and two readers run before it:
    - **The push.** After all but two of the game's 538 doors `MoveBrian` runs on that first frame, and it pushes Brian
      out of a listed NPC, one of the last room's too. (Those two doors, with `DOOR_ARRIVE_STANDING`, and every warp
      hold him still for 15 frames.) Passing 134 of the doors can leave an NPC of the last room listed, but nearly
      always too far from where he arrives. At one door it always stands close enough: from map 17 submap 0 through door
      1, an NPC 3.4 units away moves him 4 units aside (seen in ares). At eight more it can, if an NPC that wanders has
      walked there: map 6 submap 0's doors 2 to 6, and map 13's submap 10 doors 0 and 1 and submap 15 door 1. (By
      distance only: walls, which can keep an NPC away, were not considered.)
    - **The camera.** The following camera, which keeps its eye above NPCs near it (`CameraAboveNpcs`), reads the list
      later in that frame, after a warp too. An NPC of the last room within 30 units of the eye makes it aim 30 units
      above that NPC for one frame, which moves it less than two hundredths of the way (`gCamera.pull`, 0.02, times 0.8
      up or 0.2 down).

    A port that clears the list at the set-up changes these arrivals.
- **What is the game's and what is the N64's.** A port keeps the first column and supplies the second:

  | | The game decides | The N64 does |
  |---|---|---|
  | shape | each part's matrix, worked out on the CPU ([NPCS.md](NPCS.md#how-the-parts-become-a-figure)); which lists run, in what order; what is left out by distance and angle | transforms and clips the triangles, drops those turned away, fills them; it prepares the antialiasing of edges, which the video interface finishes, so in the frame buffer itself (and in pictures taken from it) edges are hard steps |
  | light | the colours and directions of the lights, and which set is loaded when | adds them up at each vertex and runs the shade smoothly between |
  | fog | its colour and range, by room and hour | its factor at each vertex, and the mix |
  | textures | which picture and palette, the palettes it changes itself, the filter by kind | samples them (its smooth filter blends three texels, not four); its 4 KB of texture memory is why large pictures are drawn in strips |
  | what lies over what | the frame's order, and each kind's mode and alpha | the depth test, the decals' tolerance, the mixing |
  | the picture | 304 x 224 pixels of 320 x 240, 16 bits each, 30 a second in play; that it is dithered, and smoothed again on the way out | the dithering to those 16 bits, and the video interface's filters |

- **The renderer's contract.** The renderer must support:
  - F3DEX 1.23 commands, with G_DL's call and branch forms;
  - the RDP's 2-cycle mode with the fog blender;
  - three directional lights and an ambient, and texture generation from the look-at;
  - mirror and clamp addressing, and palettes that change at run time;
  - decals, and translucency in the game's own order, with no sorting (what may change places: below);
  - settings that stay from one draw to the next ("What a draw finds");
  - fill rectangles: in FILL mode for the frame's two clears and for the lines that frame the item menu
    (`src/interface/hud_items.c`), and in 1-cycle mode, blended, for the title screen's fade
    (`src/interface/title/title_fade.c`).

  The census lists what the decoded lists and the captured frames used.

  - **What may be drawn in another order.** Only the solid surfaces among themselves, which both test and write the
    depth. And only once each draw's state is known: a list takes its lights, its fog, its environment colour and its
    filter from whatever ran before it ("What a draw finds"). So walk the frame's list in its own order first, note each
    draw with the state it finds, and sort after that. The marks come after the surfaces they lie on, and the
    see-through things stay in the list's order.
  - **The monsters come after the water** and the rest of the see-through scenery (`BuildFrame`: `DrawMapTranslucent`,
    then `DrawEnemies` and `DrawBoss`), which writes no depth. So a monster's legs below the surface are drawn over the
    water and not tinted by it, while those of Brian and the people, who are drawn before it, are. A renderer that draws
    all that is solid first and the water last shows another picture.

  Besides the maps' and the models' own data a renderer needs tables of main's and the spell bank's, all typed in the
  source:
  - **the world:** `gPropAlpha` (200 for maps 0 to 25, 120 for 26 to 30, 34 and 35, 150 for 31 to 33), `gTileOffsets1`
    to `4`, the models' paths (`gMapModelPaths`), the doors' animations (`gDoorAnimPush`, `gDoorAnimPull`,
    `gDoorAnimSlide`), the sway's and the scrolling textures' tables ([MAPS.md](MAPS.md));
  - **the light and the sky:** `gMapPaletteKeys`, `gDayPalettePeriods`, `gSkyRecords`, `gSpellCastLights`,
    `gSpellEndLights`;
  - **the effects and the screen:** `gParticleColours` and the size and opacity tables that [EFFECTS.md](EFFECTS.md)
    names, the fades' ramps; and `gBattleCameraMapAdjust` for the fight's camera.

  An animation's speed is in no table: each `SetAnimation` call gives its rate ([PLAYER.md](PLAYER.md), "Playing").
  - **The view sits on the projection stack.** `UpdateCamera` loads the projection and multiplies the view onto it, so
    the modelview holds only each draw's model matrix. The lights and texture generation therefore work in world space,
    which is why the camera's light is carried through the view matrix.
  - **Framebuffers in the game's frames.** The game's C uses the frame's framebuffers only as the colour image, for the
    VI's swap and the scheduler's wait, and clears them once at the start. In the 22 frames captured, no texture came
    from a framebuffer or the depth buffer. The screen transitions were not captured.
  - **The Controller Pak manager** uses no display list. Before the scheduler starts, the CPU writes its screens into
    two framebuffers of its own (0x80200000 and 0x80225800; [SAVE.md](SAVE.md)).
- **Fixed memory.** The framebuffers (`gFramebuffer0/1`), the depth buffer and the frame blocks (`gFrames`) are at fixed
  addresses ([ARCHITECTURE.md](ARCHITECTURE.md)). The display lists carry RDRAM addresses: segment 0 is physical.
- **Capacities.**
  - A port that keeps the frame block must keep the 550-matrix pool and the 2,560-command list, or bound them. A
    modification that draws more risks both, since only some effects and the dust stop themselves (above). The frames
    measured used at most 357 matrices and 1,195 commands.
  - The props' 1,500-unit range, the NPCs' 300 and the far plane are the game's draw distance.

## Limits

- **The camera's paths in the scenes** (the ending's scenes, the staff credits' flights) are the scenes' own data
  ([GAME_FLOW.md](GAME_FLOW.md)).
- **The census does not render,** so a renderer's fidelity is not shown here. Its runtime counts cover only the frames
  captured.
- **The camera's behaviour** is read from the code.
  - The frames measured saw modes 0, 1, 3 (the ending's scenes) and 4, the flags 0x01, 0x04, 0x10 and 0x40, and fields
    of view of 35 and 38.
  - Modes 2 and 5 and `CAMERA_BEHIND` were not seen running.
- **The static census** decodes the typed `gfx` files and segment 1's named lists, not every list (above).
- **The props under steep cameras:** which places have props where a camera can pitch past the cone's cover was not
  checked, though such cameras were seen running (above).
- **The screen transitions** (the fades at a change of place) are not among the frames captured. A battle's start has
  none.
- **The light** is read from the code and seen in what the game loaded (above). The formula for a lit surface is the
  microcode's and the RDP's documented behaviour, not measured here pixel by pixel.
- **The 0x10 bytes after the look-at** are unaccounted for.
