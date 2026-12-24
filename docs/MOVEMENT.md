# Movement and collision

[Documentation](README.md) · Gameplay

This page explains how characters move through the world and collide with it:
- the collision service that every mover calls;
- the maps' collision data: the faces, their flags, the walls;
- Brian's step from the stick to his new place, frame by frame;
- the doors: how the game finds one, and how Brian leaves and arrives;
- how the NPCs, the enemies and the camera use the same service.

Read it before you change Brian's movement, edit a map's collision data, or port the game.

**Where to find the rest.** [MAPS.md](MAPS.md) describes the map files that hold the collision data,
[PLAYER.md](PLAYER.md) Brian's model and the animations his states play, [BATTLE.md](BATTLE.md) movement inside a
battle, [VIEW.md](VIEW.md) the camera and the frame's pacing.

**How it is known.** Each statement says:
- **read from the code** (the default): from the C this source builds;
- **measured**: in an emulator on the original ROM, at the places named;
- **counted**: over the typed map sources (`assets/world/maps/*/*.maprecords.inc.c`, written by `./configure`).

**On this page:** [Where it lives](#where-it-lives) · [The service: PollWorldCollision](#the-service-pollworldcollision)
· [The collision data: an editable layer in the typed maps](#the-collision-data-an-editable-layer-in-the-typed-maps) ·
[Brian's step, frame by frame](#brians-step-frame-by-frame) · [Doors](#doors) · [Changing movement and
collision](#changing-movement-and-collision) · [For a port](#for-a-port) · [Limits](#limits)

## Where it lives

| File | What |
|---|---|
| `src/world/collision.c` | the service: `PollWorldCollision`, the floor's faces (`PollModelInstance`, `PollModelFaces`, `EdgeCrossesRight`), the walls (`PushOutOfWalls`, `PushOutOfWallSegment`); the doors (`CheckDoorTriggers`, `CheckDoorKeyItem`, `SetDoorWarp`) |
| `src/actors/player.c` | Brian: `BrianFieldMovement`, the states `BrianState_Stand`, `_Walk`, `_Run` and `_Slide`, the step `MoveBrian`, `PushBrianOutOfEnemies`, `ApplyFloorEffect`, root motion (`ApplyBrianMovement`); `gBrianStateHandlers` |
| `src/actors/npc_enemy.c` | the NPCs' steps (`MoveActorWithCollision`, from `UpdateNPCs`' walk); the enemies' (`SpawnEnemy`, `MoveEnemy`) |
| `src/graphics/camera.c` | the camera's poll; the camera setup taken from Brian's floor (`InitRoomCamera`, `UpdateCamera`) |
| `src/system/main.c` | the field loop, which checks the doors each frame |
| `src/world/collision.h` | the poll's flags and masks (`COLLISION_`, `POLL_MASK_`, `POLL_NO_FLOOR`) |
| `src/world/world_types.h` | `CollisionPollingResult`, `GeometryFace` and its flags (`FACE_`, `FLOOR_KIND_`), `NavMeshData`, `MapModelData` |
| `src/actors/actor_types.h` | `ActorTransform` (`floorNormalX/Y/Z`, `floorFlags`), `PlayerState` |

## The service: `PollWorldCollision`

`PollWorldCollision(x, y, z, flags, &result)` takes a place and returns where a mover of a given radius may stand there:
- the place pushed out of the walls;
- the height of the floor under it;
- that floor's normal and flags.

**The contract**, the same for every caller:
- **The radius goes in through `result.x`, and only the walls use it.** The movers set it before their polls: Brian's is
  his data's radius times its model scale (3.5), an enemy's the same from its base record, the NPCs' and the camera's
  4.0. The service keeps it in `gCollisionRadius`. A `POLL_MASK_OBJECTS` poll selects no walls, so whatever its caller
  leaves in `result.x` (often the last poll's x) does nothing.
- **The result starts as the sample itself.** Its flags start as `POLL_NO_FLOOR` (0x8000) and its normal as (0, 1, 0).
- **The low bits of `flags` choose the walls.** With `COLLISION_ACTOR_WALLS` (bit 0) the sample is pushed out of the
  submap's actor walls (`gWallNavmeshActors[gCurrentSubmap]`); otherwise, with `COLLISION_CAMERA_WALLS` (bit 1), out of
  its camera walls.
- **The whole `flags` value is also the face mask.** A face counts only if its flags share a bit with it.
- **The floor is chosen in x and z only.**
  - Order: the poll walks the model instances of the sample's tile (or the untiled set's list), then the set's non-tiled
    models. A model collides only if its `flags & 0xFF` is below 0x10; props, flames and translucent models do not.
  - Inside a model it walks the faces in order. The first face whose triangle holds (x, z) wins (a ray-crossing test),
    and the poll stops.
  - The sample's y never decides which face is taken. Floors stacked over one another are told apart only by the face
    order and the mask.
- **The result:**
  - `y` is the winning face's plane height at (x, z), plus the model instance's y. A vertical face (normal y 0) has no
    plane height: y becomes the sample's y plus the instance's y (in the data only 3 vertical faces have any area in x
    and z);
  - `flags` are the face's flags;
  - `sn_x`, `sn_y`, `sn_z` are its normal.

  With no face found, the flags stay `POLL_NO_FLOOR` and y stays the sample's.

**The walls** (`NavMeshData`, one for the actors and one for the camera per submap):
- **The shape:** a list of groups. Each group is a polyline of `count` segments over consecutive index pairs into the
  wall vertices.
- **The push:** segment by segment, the mover's circle is pushed out of each one it overlaps. It moves along the
  segment's normal, or away from the segment's end when the nearest point lies past it, to the radius plus 0.1. The
  pushes add up, in one pass per poll: where two segments push opposite ways, a mover can be left overlapping and creep.
  Measured on the original ROM in map 28, room 0, Brian standing still drifted about (−0.05, −0.16) a frame, and a
  replay of the room's walls reproduces each frame. A port that repeats the pass until it settles changes this.
- **Not a ray cast:** a step longer than the wall's reach can pass through a thin wall.
- **A known original bug:** at the second end of a segment the push goes away from the first end. It is marked in
  `PushOutOfWallSegment`.
- **A mover exactly on some vertices of a slanted segment stops the game.** At a first end whose rounded foot point
  falls outside the segment's box, the end push divides by the mover's distance to that end, 0. The push along the
  segment tests the distance to the line (`dist != 0.0f`), not to the foot point, so a rounding residue with the foot
  point on the mover divides by 0 too (at a second end). 0 × infinity then raises the invalid-operation exception, which
  the SDK enables on every thread (`FPCSR_EV`): the thread stops. A segment along x or z gives its foot point exactly
  and never stops.

  Measured in ares on the original ROM: Brian put at (3150, -1750) in map 27, room 0 (a first end), and at (72, 170) in
  map 0, room 0 (a second end), stopped the main thread in `PushOutOfWallSegment` on the first frame; 0.37 units away,
  nothing happened.

  Over the actor walls, 2,784 of the 20,492 wall vertices stop a mover at a first end and 121 in the push along the
  segment, in the order `PushOutOfWalls` takes the walls [static]. None of the 722 fixed places checked (the entrances,
  NPC records, respawn rows and Wings destinations), nor the new game's spawn or the ending's NPC records, lies on such
  a vertex [static].

  A walking mover is pushed out to its radius plus 0.1 from the walls it touches, so it would meet one only by a step
  that lands exactly on it. That was not checked, and neither were the places the game computes: a door arrival set by
  its door model, an enemy set at an encounter circle by its pack's offset, a knockback. One comes close: map 27's
  encounter circle is centred exactly on a wall's first end, where no pack of that map sets an enemy (none has a zero
  offset).

  Whether normal play can reach a trap is neither shown nor ruled out. A modified placement, a warp or a tool that puts
  a mover exactly on such a vertex reaches it.

**Who calls it** (read from the code):

| Caller | Mask | Radius | What it takes |
|---|---|---|---|
| Brian's step (`MoveBrian`, from the field states 0-2, the skid, the walk-in and the defeat) | `POLL_MASK_MOVE` (0xA01) | his (3.5) | position, height, normal, flags |
| Brian through a door, and while picking up an item (`MoveBrian`, from `BrianState_ThroughDoor` and `_PickUpItem`) | `POLL_MASK_OBJECTS` (0xA00) | unused | the same, no walls |
| Brian's shadow (`DrawBrian`, at his root part) | `POLL_MASK_OBJECTS` | unused | the height only. The shadow's direction is `floorNormalX/Y/Z` from his step's poll, so on a `FACE_FOR_MOVEMENT` face, which this mask does not see, the height and the direction come from different faces |
| Brian's arrival (`SpawnBrian`) | `POLL_MASK_OBJECTS` | unused | height, normal, flags (0 with no floor) |
| an NPC's placement (`SpawnNPCs`) | `POLL_MASK_OBJECTS` | unused | height, normal |
| an NPC's step (`MoveActorWithCollision`) | `POLL_MASK_MOVE` | 4.0 | position, height, normal |
| an enemy's spawn (`SpawnEnemy`) | `POLL_MASK_MOVE`. With no floor, a ground enemy tries 0.5 further on x and z, then takes Brian's height; one that is not a ground monster (a flying one, or BODY_LAST_BOSS) takes his height | its | position, height, normal, flags |
| an enemy's move (`MoveEnemy`) | `POLL_MASK_MOVE` for a ground enemy that is acting; otherwise `POLL_MASK_OBJECTS`, no walls (not a ground monster, or idle) | its | position, height, normal, flags |
| the camera (`CameraMode_Field`) | `POLL_MASK_CAMERA` (0x602) | 4.0 | x and z out of the camera walls; the floor's height, at least the target's height plus the camera's height (`local_camera_height`); `gCameraFloorFlags` |
| map objects, spirits, the boss's placement, the battle ring's points, spells' ground samples, models set on the floor when the map loads (`LoadMap`, which also keeps each prop's floor normal in `gPropFloorNormals` for its shadow) | `POLL_MASK_OBJECTS` | unused | height and, for some, normal |

## The collision data: an editable layer in the typed maps

Each map's geometry (`ModelGeometry`) holds collision faces (`GeometryFace`: three vertex indices, flags and a normal)
and vertices beside its display list. The collision mesh is not the drawn one: a change to one does not change the other
([MAPS.md](MAPS.md)).

**The faces' flags** (`FACE_` in `src/world/world_types.h`). Counted over the 36 maps and `field_shared`: 23,264 faces,
10 distinct flags values.

| Bits | Name | Faces | Meaning |
|---|---|---|---|
| 0x0200 | `FACE_FOR_ALL` | 15,910 | a floor for every poll: movers, shadows, objects and the camera |
| 0x0800 | `FACE_FOR_ACTORS` | 5,843 | a floor for the movers' and objects' polls, not the camera's |
| 0x0400 | `FACE_FOR_CAMERA` | 37 | a floor for the camera's poll only: 35 faces, near-flat, in maps 0, 1 and 4 (the other 2, in map 21, carry all three bits) |
| 0x0001 | `FACE_FOR_MOVEMENT` | 1,478 | seen only by the movement mask (0xA01, through its wall bit) |
| 1-3 | `FACE_CAMERA_SETUP(setup)`; `FACE_CAMERA_SETUP_OF(flags)` reads it | 2,272 non-zero (setups 1 to 4, in 26 maps) | an index into the submap's camera setups (below) |
| 6-8 | `FACE_FLOOR_KIND(kind)`; `FACE_FLOOR_KIND_OF(flags)` reads it | none | the floor's effect on Brian (below) |

- **The `FACE_FOR_MOVEMENT` faces are surfaces only the movement polls stand on.** Brian, the NPCs and the acting ground
  enemies walk on them; shadows, objects and the camera do not see them. Counted over 17 maps, of the 1,478:
  - 967 are steep (normal y below 0.5), 376 of them vertical (normal y 0);
  - 237 lie between (normal y 0.5 to 0.95);
  - 274 are near-flat (normal y 0.95 or more): most of the bit-0 faces in 9 of the 17 maps;
  - 376 have no area in x and z (373 of the vertical ones, and 3 nearly vertical in map 26). The floor test, in x and z
    only, takes such a face only at a point on it (at its vertices it does).
  - Measured in map 28, room 0, with Brian set down at points along a line (his x and z written each frame): a floor of
    camera setup 1, then a steep bank (`FACE_FOR_MOVEMENT`, normal y 0.35, his height on its slope), then a floor of
    camera setup 3. Points 6 to 8 were pushed by the walls to the same spot.
  - Measured in the modified build: running into an obstacle, he went from y 50 to a flat `FACE_FOR_MOVEMENT` top at y
    64 in one frame.
- **The camera setup.** `gCameraSetupIndex` selects among the current submap's camera setups (`gCameraSetups`: its
  `MapCameras` row, or one default setup when the map has none).
  - **At arrival:** `InitRoomCamera` takes it from Brian's `floorFlags`, in any submap.
  - **While he walks:** his floor drives it only in a submap flagged `SUBMAP_FLOOR_CAMERAS`, outside battle, unless the
    camera is scripted. There it follows his floor in the same frame (measured in map 28: 1, then 0 on the bank, then
    3), so camera zones are drawn on the floors he walks on.
  - **Elsewhere:** L cycles through the setups.
  - **No bounds check:** nothing checks the index against the setup count. Counted: map 11's room 0 (one setup, not
    flagged) and map 10's room 1 (three setups, flagged) have faces naming a setup beyond their tables. Whether Brian
    can stand on them there was not checked.
- **Bit 1 is shared.** It is the camera setup's lowest bit and also `COLLISION_CAMERA_WALLS`, which is in the camera's
  mask (0x602). So the camera's poll sees any face whose setup is odd, whatever its `FACE_FOR_` bits. No face in the
  original is affected (setups 1 and 3 appear only with `FACE_FOR_ALL`); a `FACE_FOR_ACTORS` or `FACE_FOR_MOVEMENT` face
  with an odd setup would be.
- **The floor kinds are code the original's data never reaches.** No face carries a kind, and nothing else writes
  Brian's `floorFlags`. `ApplyFloorEffect` runs only in states 0-2 (its one caller is `BrianFieldMovement`), not in the
  skid, through doors or in a battle action:
  - `FLOOR_KIND_DAMAGE` (1): `DamageBrian(1, 4, Brian)` while `floorTimer` is 0, then the timer counts down from 0xFFFF.
    It is reset only when Brian is placed (`SpawnBrian`): the floor hits on his first frame on it, then only when the
    u16 wraps, after 65,536 frames on it in states 0-2.
  - `FLOOR_KIND_DOWNHILL` (2): each frame his position and speed move by twice the floor normal's x and z, down the
    slope. The push comes after `MoveBrian`, so the walls check it only in the next frame's step.
  - Measured in a modified build, which gave two sloped faces of the small rock just west of map 12's entrance
    `FLOOR_KIND_DOWNHILL`: Brian set on the rock was pushed (−0.571, −0.190), then (−1.000, +0.067) a frame (twice those
    faces' normals), and came to rest on the flat ground beside it.
  - A push into a wall is taken back by the wall in the next step. An earlier modified build (since removed) gave a bank
    in map 28 the same kind: the first frame's step added twice the normal, then Brian only crept along the wall (−0.13,
    −0.38 a frame at first) and had nearly stopped after 30 frames. He creeps at that spot on the original too, without
    the kind (−0.05, −0.16 a frame: the single wall pass, above).

**The walls** are the submap's actor and camera `NavMeshData` in the map's records. A wall is a segment between two
vertices, and a group is a run of them. Moving a vertex moves every segment that uses it, and a mover then stops at
whatever wall is next: in the modified build, map 12's corner at (462, 45) moved to (432, 45) let Brian run 7 units
further, to the obstacle's next wall (x 455 plus his radius), not 30.

## Brian's step, frame by frame

**Input** (`BrianFieldMovement`, states 0-2):
- **The stick:** both axes are negated, and anything within ±8 counts as 0. The rest is rotated by the camera's target
  yaw, so the stick is relative to the view.
- **What stops it:** it counts as 0 during the item menu, a message, spell input, the spirit window, `STATUS_IMMOBILE`,
  the enemies' turn or a battle's start, and the turn delay. The code also tests a field and an input freeze
  (`gFieldFreeze`, `gInputFreeze`), which the game only ever sets to 0.
- **The target speed** is the stick's length × 0.025, at most 2.0 (units a frame). Above 1.5 Brian runs.

**The states** (read from the code; measured in map 12, room 0, and each figure the code's):

| State | Each frame |
|---|---|
| Stand (0) | speed 0. With input, Run if the target is above 1.5 (`timer` 30), otherwise Walk |
| Walk (1) | **Turning:** the turn toward the stick is clamped to ±45°, the yaw moves half of it, and the target is cut by (1 − turn / 45°). Turning in place therefore runs at π/8 a frame with speed 0 (measured). **Speed:** it moves 85% of the way to the target (measured: 0.85, 0.9775, 0.9966 … 1.0 at stick 40). The animation rate is target × 14 + 3. To Run above 1.5. **With no input:** × 0.82 a frame (measured: 0.82, 0.6724, 0.5514 …). Above 1.0 it goes to the skid; below 0.1, Stand. The test is strict, on a float: a walking speed a hair above 1.0, as a push can leave it, skids (measured in the modified build; at stick 40 the original's speed approaches 1.0 from below and does not skid) |
| Run (2) | **Turning:** the yaw moves 40% of the turn, unclamped. **Speed:** 20% of the way to the target (measured: 0.4, 0.72, 0.976, 1.18, 1.34 … toward 2.0). Back to Walk when speed and target are both below 1.0. **Effects:** a footstep each time the animation rates add up to 151; dust every 4th frame while `timer` runs. **With no input:** the skid |
| Slide, the skid (4) | entered from Walk at × 0.82 × 0.9 = × 0.738 (measured in the modified build, whose entry is the original's: 1.0 → 0.738), and from Run at any speed at × 0.9 (measured: 2.0 → 1.8; a run held against a wall skidded at 0.0046), with the stop animation from its frame 3 and a dust emitter. Then each frame the step, then × 0.68, for 8 frames (measured from a run: 1.8, 1.224, 0.832, 0.566 …); then Stand. No floor effect acts in it |

**The step: `MoveBrian(mask)`.** In states 0-2 it runs every field frame, after the state. The skid, the walk-in, the
defeat, the walk through a door and the pick-up call it too. The other states run no poll; the door slide
`BrianState_EnterDoor` moves him without one. The step:
1. **Battle limits** (only in a battle, on his turn): the step is held inside his turn circle (`moveRadius × moveScale`
   around where the turn began). For a boss it is also held inside the battle circle; otherwise leaving it marks
   `PLAYER_OUTSIDE_CIRCLE` (an escape) ([BATTLE.md](BATTLE.md)).
2. **Push:** `PushBrianOutOfEnemies` puts the step on the edge of the first drawn enemy, drawn NPC or nearby prop it
   overlaps: each by its collision size, a prop by twice its scale, plus his radius. Only one push acts each frame. It
   is Brian's only collision with NPCs and props. **Exactly on one of them he stops the game:** the push divides by
   their distance, 0, and 0 × infinity is the invalid operation of the wall vertices above. Seen in ares on the original
   ROM: set down exactly on Shannon in map 17, room 0, he stopped the main thread in `PushBrianOutOfEnemies`; set down 2
   units off, he was pushed aside. None of the game's 552 arrivals (529 by doors, 6 by the Wings, 17 at the saves'
   return places) sets him down exactly on a character or a prop [static]. A new character or entrance must not either.
3. **The poll:** `PollWorldCollision(position + step, his y, mask)`, with his radius in the result.
4. **The result:**
   - his speed becomes the step he actually made (after the walls' push);
   - his position becomes the poll's, so **his height is the floor's height**;
   - `floorNormalX/Y/Z` take the floor's normal (his shadow lies on it);
   - `floorFlags` take the face's flags.

   **There is no gravity and no fall.** With no floor under him he keeps his height.

   **There is no slope or step limit either.** Any face the mask lets through is his floor: in the modified build,
   running into an obstacle whose wall corner had moved, he went from y 50 to its flat `FACE_FOR_MOVEMENT` top at y 64
   in one frame.
- **Against a wall:** measured in map 12, room 0, a run stopped at the wall. The speed (the step made) fell from 1.79 to
  1.08, then to about 0, and with the stick held he crept along the wall.

Then, in states 0-2, `ApplyFloorEffect` runs.

**The state table.** `gBrianStateHandlers` (`BrianStateHandler`: transform, state block, animation table) holds one
handler per state. `UpdateBrian` calls the current one each frame. States 0-2 share `BrianFieldMovement`.

## Doors

This section describes how the game finds the door that Brian has walked into, and how he leaves the room and arrives in
the next one. [The game's flow](GAME_FLOW.md#through-a-door) follows the rest of the change of place: the fade, the
loading of the next room and the entrance.

The field loop calls `CheckDoorTriggers` (`src/world/collision.c`) with Brian's position and yaw, while no item menu,
message, spell input or map change is active and Brian is not busy (`ACTOR_BUSY`). The function returns 0 in a battle.
Its tests, and what follows when a door passes them:

- **The door's rectangle:** each door of the submap is a rectangle turned by the door's angle (`halfWidth`,
  `halfDepth`).
- **Doors that ask for an item:** `DOOR_NEEDS_ITEM` opens only with the item (`keyItem`) in the inventory, and
  `DOOR_REFUSES_ITEM` only without it. A door whose test fails is skipped, and the search goes on. [The story's
  progress](GAME_FLOW.md#the-storys-progress-the-bosses-flags-and-the-key-items) lists the original's 19 such doors,
  their items and where the items come from.
- **Facing:** unless `DOOR_ANY_FACING`, Brian must face within 22.5° of the door's angle.
- **One door per frame:** the first rectangle he is inside, of a door whose key test passed, ends the search, whether or
  not he warps.
- **The warp:** `SetDoorWarp` fills `gPendingWarp`, and the field loop sets `GAME_STATE_MAP_CHANGE`.
- **The departure:** Brian leaves (`StartBrianDeparture`) by the door's kind (bits 8-11 of its flags), and
  `gModeCountdown` decides when the room changes. The loop counts it down once a frame (not while a message is open),
  starts the fade-out at 18 and loads the next room at 0. So each departure lasts until then, before its state's own
  timer runs out:
  - **`DOOR_LEAVE_STANDING`,** whatever the kind: he stands (the wait state); the room changes 19 frames on;
  - **`DOOR_PASSAGE`,** an open way: he walks on (the walk-in state, `POLL_MASK_MOVE`). Walk is given a stick of length
    40 in the door's direction, a target of 1.0. The room changes 19 frames on, so he covers about 19 units;
  - **`DOOR_THROUGH`:** he opens a hinged door and goes through it, pulling the leaf toward him with `DOOR_PULL` and
    pushing it away without: 8 frames in `BrianState_EnterDoor`, sliding to the door's offset point with no poll, then
    `BrianState_ThroughDoor` by root motion with `MoveBrian(POLL_MASK_OBJECTS)`. The room changes 50 frames on (measured
    in map 12: 50 frames after the trigger, with ThroughDoor's timer still at 39);
  - **`DOOR_SWINGS`:** the door swings open, away from him, and he stays before it playing `BRIAN_ANIM_DOOR_SWINGS` (the
    wait state; his speeds zeroed, no poll). The room changes 50 frames on;
  - **`DOOR_SLIDES`:** the model (a rock, a wall, a bookcase) slides 12 units aside, and he stands. The room changes 25
    frames on;
  - **no kind** (two doors, both `DOOR_LEAVE_STANDING`): no departure of its own.
- **The arrival:** he arrives (`SpawnBrian`) by the same door's kind. The new room's loop clears the flag first, so
  these states run in full. `DOOR_ARRIVE_STANDING` has him stand for 15 frames; it is independent of
  `DOOR_LEAVE_STANDING`. Otherwise:
  - **`DOOR_PASSAGE`, `DOOR_SWINGS` and `DOOR_SLIDES`:** he walks in for 15 frames from rest: a stick of length 20, a
    target of 0.5, about 7.4 units. `DOOR_SWINGS` also starts a door's animation, through an unset local that in this
    build names no model, so the door on the other side never moves (the quirk below);
  - **`DOOR_THROUGH`:** out of the door model that the entrance names (`MapEntrance.doorModel`), by root motion
    (`BrianState_ThroughDoor`);
  - **no kind:** he stands, in the state `SpawnBrian` set before its switch.

## Changing movement and collision

- **Brian's speeds and their factors** are constants in the states (a change is C, built as any other
  ([ASSETS.md](ASSETS.md))):
  - `BrianState_Stand` and `_Walk` each have their own copy of the 0.025 stick scale, the 2.0 cap and the 1.5 run
    threshold; `_Run` has its own 0.025 and 2.0, and its 1.0 test back to Walk;
  - Walk has 0.85, 0.82, its turn's 0.5 and the 45° clamp; Run has 0.2 and its turn's 0.4;
  - the skid's entry × 0.9 (both) and its 8 frames are set in Walk and Run, and its × 0.68 is in `BrianState_Slide`.
- **A face's flags** are a field of its `GeometryFace` row in the map's typed records. For example,
  `FACE_FOR_ALL | FACE_CAMERA_SETUP(2)` is a floor for everyone on which the room's camera setup 2 applies, and
  `FACE_FOR_ALL | FACE_FLOOR_KIND(FLOOR_KIND_DOWNHILL)` one that slides him down. [ASSETS.md](ASSETS.md) says how to
  keep such an edit across `./configure`.
  - A floor kind makes the dormant code run.
  - A changed mask bit changes who stands on the face; an odd camera setup also makes the camera's poll see it (bit 1,
    above).
- **Walls** are the vertices and index pairs of the submap's `NavMeshData` rows. Moving a vertex moves every segment
  that uses it.

<a id="what-brians-speed-moves"></a>

### What Brian's speed affects

His step is more than how fast he looks. `UpdateBrian` keeps its length (`gBrianStepDistance`), and the rest of the game
counts time in it:

| What counts his steps | How |
|---|---|
| random fights | every 50 units he walks, the chance of one grows by 50 in 2,000 (`RollRandomEncounter`) |
| his MP | one point back for every 60 units, outside battle (`UpdateBrian`) |
| his agility | one point toward its next level for every 800 units in a room with fights and 1,500 elsewhere (`UpdateBrianGrowth`); in battle for every 35 units between where his turn began and where he acts (`CountBattleAgility`) |
| how he looks | the animation's rate follows the speed asked for: 14 times it, plus 3 |

So a faster Brian meets as many fights on the same road, in less time. He does not go farther in a battle's turn: there
his ring decides, which comes from his agility ([BATTLE.md](BATTLE.md)).

**The limit is his radius.** Walls push him out to 3.5 units, and each frame tests only where he ends up. A step longer
than that can set his centre down beyond a wall, and he is then pushed out on its far side. He runs at 2.0 units a
frame. A spell that doubles his movement (`moveScale`) widens his ring and not his step.

**A floor moved or widened** needs its box and its normals changed with it, and a wall that held the old edge stays
([What a change to a room affects](MAPS.md#what-a-change-to-a-room-affects)).

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

- **Every figure here is per frame of game logic.** In the field the logic steps at most 30 times a second, once per
  frame, whatever the frame's length ([VIEW.md](VIEW.md)). A port that steps it more often must scale:
  - the speeds, and Walk's clamped turn of π/8 a frame (halve them at 60);
  - the approach factors, an approach of p a frame becoming 1 − (1 − p)^½: the speeds' 0.85 → 0.61 and 0.2 → 0.106; the
    turns' 0.5 (Walk, unclamped) → 0.293 and 0.4 (Run) → 0.225;
  - the decays (× 0.82 → × 0.906, × 0.68 → × 0.825);
  - the timers (the skid's 8 frames, the run dust's 4, the footsteps' 151, the doors' and arrivals' frame counts, the
    map change's countdown of 19, 25 or 50 frames).

  Otherwise Brian moves, turns and stops faster.
- **The poll is two-dimensional and takes the first face that holds the point.** A port that replaces it with a 3D ray
  or a nearest-floor search changes which floor wins where floors overlap.
- **Its arithmetic is mostly single-precision.** The wall margin (radius + 0.1) and the degree-to-radian constant are
  double. Points exactly on an edge depend on `EdgeCrossesRight`'s comparisons.
- **The original's quirks, kept:**
  - the wall push's second-end bug (`PushOutOfWallSegment`), and its divisions by zero at some vertices of slanted
    walls, which on the N64 stop the thread and on a host with the exception masked give a position of NaN;
  - Brian's door arrival reading an unset local (`door`, case 3 of the arrival in `SpawnBrian`, marked `BUG`): in this
    build the stack word `SetupMapSpirits`' frame leaves, 0xFFFFFFFC (read in ares at a passage, and the same at every
    field start by the stack's layout), which names no model, so no arrival by a `DOOR_SWINGS` door moves a door. A host
    compile leaves another stale value, which could move a model;
  - the damage floor's timer (a hit, then the next only after 65,536 frames);
  - the single wall pass, which can leave a mover overlapping.

## Limits

- **Measured places only:** map 12, room 0 (the states, the skid, a wall) and map 28, room 0 (the banks and the camera
  setups). Elsewhere the figures are the code's.
- **Measured only in a modified build:** the downhill floor (two of map 12's faces given the kind), and a walk's release
  into the skid (its entry code is the original's).
- **Not measured:** the NPCs' and enemies' polls, the camera walls, and the damage floor.
- **Not checked:** whether the camera setups beyond their tables (map 11's room 0, map 10's room 1) are reached.
- **Undetermined:** why `FACE_FOR_MOVEMENT` faces exist apart from floors. The data and the masks show who sees them,
  not the designers' reason.
- **Model collision:** `PollModelInstance` rotates the sample into a model's frame only when the model's angle is not 0,
  and negates x when it does.
