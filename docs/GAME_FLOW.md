# The game's flow: its modes and changes of place

[Documentation](README.md) · Project overview

This page explains how the game moves between the title screen, the field, the menus and the ending. It also describes
what happens when Brian goes through a door, warps, rests at an inn, is defeated or beats the last boss. The headers
name every value used here and comment on the code that sets and reads it. This page shows how those values work
together. [ARCHITECTURE.md](ARCHITECTURE.md) lists where the code is.

**How it is known.** Everything here is read from the code (`src/system/main.c` for the loops), unless noted otherwise.
The following was observed in the ares emulator:
- the frame counts of the end sequence ([The opening and the ending](#the-opening-and-the-ending), step 5);
- the Start menu's check during a spirit window ([The Start menu and the save
  pages](#the-start-menu-and-the-save-pages));
- the Return spell after the Wings to map 6 ([Warps, a defeat, the inn](#warps-a-defeat-the-inn));
- the 19 doors that test an item ([WORLD.md](WORLD.md#what-was-seen-running)).

[BATTLE.md](BATTLE.md) and [SAVE.md](SAVE.md) state what was observed for their own subjects.

**On this page:** [The modes, and the loop that runs them](#the-modes-and-the-loop-that-runs-them) · [The state of play:
gGameState](#the-state-of-play-ggamestate) · [A field start](#a-field-start) · [A change of place](#a-change-of-place) ·
[The Start menu and the save pages](#the-start-menu-and-the-save-pages) · [The opening and the
ending](#the-opening-and-the-ending) · [The story's progress: the bosses' flags and the key
items](#the-storys-progress-the-bosses-flags-and-the-key-items) · [Where the other states
are](#where-the-other-states-are)

## The modes, and the loop that runs them

The main thread runs `mainproc` (`src/system/main.c`). It sets up the video, the audio, the scheduler and the
controllers, runs the boot-time Controller Pak manager (`ControllerPakMenu`, loaded at 0x80100000: [SAVE.md](SAVE.md)),
starts the scheduler and the audio thread, and then runs two loops:

- **the outer loop: one new game each time round.** It clears the story flags (`gStoryFlags[0]`, the eight bosses' bits;
  `gStoryFlags[1]` to `[3]` stay as they were), the opened map objects and the spirits found, sets Brian up
  (`InitBrian`), empties the inventory, resets the time of day and the sound, and calls `InitNewGame`, which keeps only
  `GAME_STATE_CLEARED` of `gGameState`, starts on `MODE_SPLASH`, and puts the first field start in map 13
  (`MAP_MELRODE_MONASTERY`), submap 17, with `FIELD_MODE_NEW_GAME`;
- **the inner loop: one mode at a time.** It runs the loop of `gGameMode` until the mode changes, then the next mode's.
  It leaves for the outer loop, a new game, when `GAME_STATE_RESTART` is set.

| Mode (`gGameMode`) | Loop | What it is | How it ends |
|---|---|---|---|
| `MODE_NONE` (0) | none | the inner loop turns it into `MODE_GAMEPLAY`: a new field start | |
| `MODE_GAMEPLAY` (1) | `FieldLoop` | the field, and the battles in it | Start: `MODE_MENU`; a change of place: `MODE_NONE`; after the last boss: `MODE_ENDING` |
| `MODE_MENU` (2) | `MenuLoop` | the Start menu (`StartMenu`), and its save pages (`SaveMenu`) for the inn's save and the title's Continue and Delete | B or Start: back to the field; after Continue or Delete: the field (a game loaded) or the title |
| `MODE_TITLE` (3) | `TitleLoop` | the title overlay | its choice (`gTitleChoice`): New Game to the field, Continue or Delete to `MODE_MENU`; with B, or left alone, back to `MODE_SPLASH` |
| `MODE_SPLASH` (4) | `IntroLoop` | the splash and intro overlay | to the title |
| `MODE_EPILOGUE` (5) | `EpilogueLoop` | the epilogue: a narration over a painting of the castle in the clouds, no credits; the overlay `LoadOvl_Epilogue` loads (its segment keeps the historical name `credits_overlay`) | its frame function returns 0: `MODE_STAFF_CREDITS` |
| `MODE_ENDING` (6) | `EndingLoop` | the ending's seven scenes | `MODE_EPILOGUE` |
| `MODE_STAFF_CREDITS` (7) | `StaffCreditsLoop` | the staff credits: fourteen scenes of the world with the credit images, then End | `GAME_STATE_RESTART`: a new game |

`BuildFrame` builds every mode's display list. Its first branch, for the field, the ending's scenes and the staff
credits, draws the world: camera, lights, sky, map, Brian (unless `GAME_STATE_HIDE_BRIAN`), NPCs, map objects, the
translucent models, enemies, the boss, sparkles, shadows, dust, effects, the screen fade, the message box, the HUD (not
after the last boss: `FIELD_MODE_LAST_BOSS`) and the item menu, and in the staff credits the credit images
(`DrawCreditImages`). The other modes draw their menu or overlay.

## The state of play: gGameState

`gGameState` (`src/system/main.c`; `src/system/main.h`, every bit named there) is the word the loops and the field
share.

| Bit | Name | Set by | What it does |
|---|---|---|---|
| 0x1 | `GAME_STATE_ITEM_MENU` | R in the field (`UpdateBrian`) | the item menu is open |
| 0x2 | `GAME_STATE_MESSAGE` | `OpenMessageWindow`, and the talks and pick-ups | a message window holds play |
| 0x4 | `GAME_STATE_SPELL_INPUT` | `BrianSpellInput` | a spell's directions are being entered |
| 0x8 | `GAME_STATE_SPIRIT_WINDOW` | `UpdateBrian` (a spirit picked up), `UpdateBrianGrowth` | the window that adds a spirit is open |
| 0x10 | `GAME_STATE_INN_CHOICE` | an inn's NPC (`NPC_TALK_INN`) | its Yes / No is up; `BrianState_TalkEnd` acts on the answer |
| 0x20 | `GAME_STATE_FADE_IN` | the end of a change of place | the next loop fades the screen in once its place is loaded |
| 0x40 | `GAME_STATE_LOAD_NEXT` | the end of a change of place, `InitNewGame`, the scenes | the loop loads its next place at its top |
| 0x80 | `GAME_STATE_MAP_CHANGE` | a door, a warp, a defeat, the inn, the last boss, a scene's end | the mode loop's countdown runs (`gModeCountdown`): to the next place, to the save pages after the inn, or to the next scene |
| 0x100 | `GAME_STATE_MAP_MUSIC` | the end of a change of place | the next field start picks the map's music |
| 0x200 | `GAME_STATE_STOP_MUSIC` | `EndSequenceScene` after the last scene | the loop stops the music and waits for it as it ends |
| 0x400 | `GAME_STATE_SAVE_MENU` | the inn's Yes, the title's Continue and Delete | a visit to the save pages; the field keeps its place |
| 0x800 | `GAME_STATE_RESPAWN` | a defeat (`BrianState_KnockedDown`) | the next field start puts Brian at his save point with 1 HP |
| 0x1000, 0x2000, 0x4000 | `GAME_STATE_UNSET_*` | no code | each would stop something if set (the Start menu, Brian's movement, the HUD and talking); the game never sets them |
| 0x8000 | `GAME_STATE_RESTART` | `EndSequenceScene` after the last scene | `mainproc` starts a new game |
| 0x10000 | `GAME_STATE_HIDE_BRIAN` | the ending's scenes without Brian, the staff credits' scenes | Brian is not drawn; `SpawnBrian` clears it |
| 0x20000 | `GAME_STATE_CLEARED` | the end of the staff credits, a load, the save list's scan | a finished game has been seen since power-on: the credits ended, or a save that has it was loaded or listed. Only power-on clears it (`InitNewGame` keeps it) and only the save writer reads it, so every later save of that power-on carries it, whatever game was played |

## A field start

When `FieldLoop` starts with `GAME_STATE_LOAD_NEXT` set, it loads the place `gNextMap` / `gNextSubmap` names before its
first frame. After a defeat (`GAME_STATE_RESPAWN`) it first takes the save point (`RespawnAtSavePoint`). Then, in order:

- `LoadMap` (the map file and the blocks it needs: [MAPS.md](MAPS.md));
- `SpawnMapObjects`, `SetupMapSpirits`, `LoadRoomSigns`;
- `SpawnBrian` (his place, and his arrival by `gArrivalFlags`);
- `SetupNPCs` (the area's NPC files, not in a submap with `SUBMAP_ENCOUNTERS`: [NPCS.md](NPCS.md));
- `ResetEnemies`, `LoadMapBoss`, `InitRoomCamera`;
- the light animators, `InitEncounters`, the spell, effect, dust and HUD resets.

With `GAME_STATE_FADE_IN` it fades the screen in (`FadeScreenIn`, by `gTransitionStyle`), and with
`GAME_STATE_MAP_MUSIC` it picks the map's music. `gFieldMode` then goes back to `FIELD_MODE_NORMAL`.

A load from the title enters the field through this start, though nothing on the load's way sets `GAME_STATE_LOAD_NEXT`:
it is still set from `InitNewGame`, which `mainproc`'s outer loop runs before every title, and the load relies on it.

`gFieldMode` says how the field was entered:

| Value | Name | Set by | Read by |
|---|---|---|---|
| 0 | `FIELD_MODE_NORMAL` | `FieldLoop`, once the place is loaded | |
| 1 | `FIELD_MODE_NEW_GAME` | `InitNewGame` | `SetupNPCs`: the opening speech |
| 2 | `FIELD_MODE_LOADED` | `MenuLoop`, after a load | no code tests it |
| 4 | `FIELD_MODE_LAST_BOSS` | `OnBossDefeated` | `FieldLoop` (the ending next), `BuildFrame` (no HUD), `BrianState_Victory` (no map music) |

## A change of place

### Through a door

This section follows a change of place from the door to the next room. [Movement and collision](MOVEMENT.md#doors)
describes how the game finds the door that Brian has walked into, and how he moves through each kind of door.

1. `CheckDoorTriggers` (`src/world/collision.c`) finds a door Brian walked into: inside its box, facing its way unless
   the door has `DOOR_ANY_FACING`, and its key test passed (`CheckDoorKeyItem`: `DOOR_NEEDS_ITEM`, `DOOR_REFUSES_ITEM`).
   `SetDoorWarp` copies its destination (map, submap, entrance), its flags and its angle into `gPendingWarp`.
2. `FieldLoop` sets `GAME_STATE_MAP_CHANGE`. `ClampCameraToTarget` keeps the camera's angle for the next submap
   (`Camera.arrivalYaw`), `StartBrianDeparture` makes Brian leave by the door's kind and sets the countdown, and the
   transition is `TRANSITION_BLACK`.
3. While no message is open, `gModeCountdown` counts down. At `gFadeOutAt` the screen fades out (`FadeScreenOut`,
   `FADE_HOLD`). At 0:
   - the mode becomes `MODE_NONE`, or `MODE_ENDING` after the last boss;
   - `GAME_STATE_FADE_IN`, `GAME_STATE_LOAD_NEXT` (not on an inn's rest) and `GAME_STATE_MAP_MUSIC` are set;
   - `gNextMap` / `gNextSubmap` take the pending warp's.
4. The loop ends; `mainproc` runs `FieldLoop` again, and the field start loads the new place. `SpawnBrian` puts Brian at
   the entrance and makes his arrival from the same door flags (`gArrivalFlags`): standing (`DOOR_ARRIVE_STANDING`), or
   by the kind (walking in, or through the door model). Through a `DOOR_THROUGH` door it places him by the entrance's
   door model (`gEntranceDoorModel`: its place and angle, and the arrival's offset), not by the entrance: the entrance's
   x and z then give only his first floor poll. The kinds are listed at `MapDoor.flags` (`src/world/world_types.h`).

`LoadMap` also records where the Return and Exit spells lead (`gReturnDest` and `gExitDest`, with their rooms and
entrances). It does not do so when `gCurrentMap` was set to -1 before the load: on a new game's first load, on a respawn
at the save point after a defeat or a loaded save, and on the loads of the ending and the staff credits. Otherwise it
applies the first of these rules that matches the arrival:

1. **Into map 11 (Brannoch and the moor).** An arrival in submap 0 sets the Return point if the submap just left
   (`gCurrentSubmap`) was number 2. The code does not check which map that submap belonged to. Any other arrival in map
   11 records nothing, and rules 3 and 4 are not tried even though map 11 is a field.
2. **Into map 6 (Normoon).** Every arrival sets the Return point, with the arrival's entrance. After the Wings that
   entrance is -1 (see below).
3. **From a town (`MAP_IS_TOWN`) to a field (`MAP_IS_FIELD`).** The Return point becomes the field's entrance.
4. **From another map to a dungeon (`MAP_IS_DUNGEON`).** The Exit point becomes the dungeon's entrance. An arrival in
   room 4 of map 26 (the Blue Cave) is stored as room 2, entrance 1.

No other arrival changes either point.

### Warps, a defeat, the inn

| What | Where it goes | Conditions | Transition |
|---|---|---|---|
| The Wings (`UseWings`) | the item's `gWingData` row: a map, a submap and Brian's place | not in a `MAP_IS_INTERIOR` or `MAP_IS_DUNGEON` map, nor a `SUBMAP_NO_RETURN` submap (`CheckIfTeleportPossible`) | `TRANSITION_WHITE` |
| Return (`SpellEffect_Return`) | the Return point | only where the map's flags are exactly `MAP_IS_FIELD`, not in a `SUBMAP_NO_RETURN` submap | `TRANSITION_BLACK`: the field start's, which the spell keeps |
| Exit (`SpellEffect_Exit`) | the Exit point | in a `MAP_IS_DUNGEON` map but maps 30 and 34, not in a `SUBMAP_NO_EXIT` submap | `TRANSITION_BLACK`, likewise |
| A defeat (`BrianState_KnockedDown`) | the save point's map and submap (`gSavedMap`, `gSavedSubmap`); `RespawnAtSavePoint` puts Brian at that submap's place in `gRespawnLocationTbl`, or at its entrance 0 | `GAME_STATE_RESPAWN`: 1 HP, full MP, no statuses | `TRANSITION_BLACK_SLOW` |
| The inn (an `NPC_TALK_INN` NPC, Yes) | stays in place | `GAME_STATE_SAVE_MENU`: full HP and MP, the day moves on, this place becomes the save point | `TRANSITION_BLACK_SLOW` |

A warp puts Brian down standing (`WARP_ARRIVAL`): the Wings at the place they name (an entrance of -1: `gBrianSpawnX`,
`gBrianSpawnZ`, `gBrianSpawnYaw`), Return and Exit at the entrance `LoadMap` recorded for their point
(`gReturnEntrance`, `gExitEntrance`). After the inn's rest the field loop ends without loading (`GAME_STATE_LOAD_NEXT`
is not set), and `EnterSaveMode(SAVE_MODE_SAVE)` opens the save pages in `MODE_MENU`. When they close, the field comes
back in the same place, with `GAME_STATE_FADE_IN` and the map's music.

**Return after the Wings to map 6** (a defect of the original, marked `BUG` in `LoadMap`). The Wings' arrival makes the
Return point (6, 0, -1), and an entrance of -1 keeps the spawn place as the last arrival left it. Leaving map 6 through
a dungeon into a field records no new Return point (rule 4 records only the Exit point), so Return cast in that field
sets Brian down in map 6 at the field arrival's coordinates. Seen in ares: out through map 27 into map 5's room 0,
Return put him in map 6 at (-685, 1325), outside the built area, at height 0, where the floor poll finds no face; he
could walk there, and the Return point was (6, 0, -1) again.

### Battles

A battle does not change the mode: it runs inside `FieldLoop` (`gBattleState`, [BATTLE.md](BATTLE.md)). Random battles
happen only in submaps with `SUBMAP_ENCOUNTERS`, and those submaps set up no NPCs.

## The Start menu and the save pages

Start in the field sets `MODE_MENU` when Brian is free (not `ACTOR_BUSY`), Z is not held, and no battle, message, spell
input, item menu or change of place is on. The spirit window is not among them, and a spirit's pickup leaves Brian free,
so Start opens the menu while the window waits for its element. Its bit (`GAME_STATE_SPIRIT_WINDOW`) survives the menu.
(Seen in ares on the original ROM with the bit set as a pickup sets it, Brian standing; a pickup itself was not played.)
So the window, which `DrawHUD` draws while the bit is set, is back after it (read from the code).

`MenuLoop` then builds `StartMenu`'s frames: the pages, or `SaveMenu` when `MENU_SAVE` is set. B or Start clears
`MENU_OPEN`, and `StartMenu` returns to `MODE_GAMEPLAY`, or after the title's Continue or Delete to `MODE_TITLE` or the
field. `EnterSaveMode(mode)` opens the save pages with `SAVE_MODE_LOAD`, `SAVE_MODE_SAVE` or `SAVE_MODE_DELETE`
([SAVE.md](SAVE.md)). After a load, `MenuLoop` puts Brian at the save point and sets `FIELD_MODE_LOADED`.

The menu's own states are the `MENU_` bits of `gMenuState` (`src/interface/start_menu.h`) and, in the save pages, the
`SAVE_MENU_` bits and the `SAVE_STEP_` steps of `gSaveMenuState` (`src/interface/save_menu.h`).

## The opening and the ending

**A new game.** `InitNewGame`'s field start loads map 13, submap 17. `SetupNPCs` sees `FIELD_MODE_NEW_GAME` and starts
the opening speech (`gOpeningSpeechText`) with `StartNPCTextFromRAM`, the submap's first NPC as the speaker, then opens
the message window. `SpawnBrian` set `PLAYER_MESSAGE_HOLD`, because Brian is put down away from an entrance: the message
state holds until every window has closed, and no one can be talked to meanwhile.

**The last boss.** `OnBossDefeated(LAST_BOSS)` (`src/actors/boss.c`):
1. It shows the boss's last words, sets `PLAYER_MESSAGE_HOLD` and `GAME_STATE_MAP_CHANGE`, a 0x40-frame countdown (the
   fade at 0x3E), `TRANSITION_WHITE_SLOW` and `FIELD_MODE_LAST_BOSS`.
2. When the countdown ends, `FieldLoop` sets `MODE_ENDING`.
3. `EndingLoop` loads the ending's data (`event_blob_a`, at `gEventBlob`) and plays its seven scenes (`gEndingScenes`,
   `LoadEndingScene`). Each scene gives a map and submap, the camera's place and angles, Brian's place, the NPCs, the
   text records (`TimedTextPage`: on screen each one message window) and the music. Brian is hidden unless the scene's
   flag bit 0 says he appears. A scene's NPC records must name the scene's submap (`SpawnNPCs` keeps only those), and
   their models must be in that submap's NPC area file (`LoadNPCArea(gSubmapHeader->area)`). The scenes, their text
   pages and texts and the NPC records are typed in `event_blob_a` ([PRESENTATION.md](PRESENTATION.md)): a scene can
   change its map, its places, its NPCs and its text records, and the file may grow up to `field_shared`'s link address.
4. `MODE_EPILOGUE` follows, the epilogue: `EpilogueLoop` loads the overlay (`LoadOvl_Epilogue`), queues the credits'
   song (20) and runs the overlay's 2D scene: a painting of the castle in the clouds, with a narration scrolling over it
   that closes the story. When the overlay's frame function returns 0, `BuildFrame` sets `MODE_STAFF_CREDITS`.
5. Then `MODE_STAFF_CREDITS`, the staff credits: `StaffCreditsLoop` loads `event_blob_b` and plays fourteen scenes
   (`gSceneSequence`: `StartSequenceScene`, `StepSequenceScene`, `EndSequenceScene`; not the ending's `gEndingScenes`),
   each a camera path over a map with its credit images (`DrawCreditImages`): the staff's roles and names, and in the
   last scene End. It sets the sound effects' volume scale to 0, which skips the map models' sounds (`PlaySoundNow`) but
   would not quiet a `PlaySound` ([AUDIO.md](AUDIO.md)), and asks for no music: the epilogue's song plays on and fades
   out in the last scene, where the fade itself stops it (72 to 150 frames into the last countdown, by the music volume
   setting: [PRESENTATION.md](PRESENTATION.md)). On the original ROM `BuildFrame` ran 3,571 times in the epilogue and
   9,571 times in the staff credits. After the last scene, `EndSequenceScene` sets `MODE_NONE` with
   `GAME_STATE_RESTART`, `GAME_STATE_STOP_MUSIC` and `GAME_STATE_LOAD_NEXT`, and the loop sets `GAME_STATE_CLEARED`.
6. `mainproc` starts a new game from the splash screen, and `InitNewGame` keeps `GAME_STATE_CLEARED`. The ending's and
   then the staff credits' data were loaded over the Map page's buffer (`event_blob_b` last), and `DrawMapPage`'s record
   of the file it loaded is not reset, so a Map page of the new game that shows the file shown last before the ending
   draws the staff credits' data left there ([INTERFACE.md](INTERFACE.md), The Map page).

**What the end sequence relies on.** Its hand-offs are implicit, and a way into it other than the last boss's defeat (a
debug jump, a moved last boss) must set them up itself:
- the ending's first scene loads because the field's countdown set `GAME_STATE_LOAD_NEXT` and `GAME_STATE_FADE_IN` with
  `MODE_ENDING` (`EndingLoop` loads a scene only on `GAME_STATE_LOAD_NEXT`); the staff credits' first, because the
  ending's last countdown set them again with `MODE_EPILOGUE`, and the epilogue's loop neither reads nor clears them. A
  jump straight into `MODE_ENDING` or `MODE_EPILOGUE` must set both;
- no HUD is drawn in the ending and the staff credits because `gFieldMode` stays `FIELD_MODE_LAST_BOSS`, which
  `OnBossDefeated` set: `BuildFrame` skips `DrawHUD` in that mode, and neither loop writes it;
- neither scene loader sets up map objects or spirits (`LoadEndingScene` loads the scene's NPCs only,
  `StartSequenceScene` none), so what the last field room left stays; the last boss's map (34) has neither. Nor do they
  clear the boss: `DrawBoss` draws while `gBossLoaded` is nonzero, and only `LoadMapBoss` and `StartScriptedBattle`
  write it (the last boss's battle leaves it 0), so a jump from a room with an unbeaten boss draws that boss in every
  scene.

An NPC with `NPC_TALK_BOSS_FLAG` whose flag is `LAST_BOSS` would also set `GAME_STATE_RESTART`, through a branch of
`StartNPCTalk`. None of the 169 NPC records has that flag, so the branch never runs.

## The story's progress: the bosses' flags and the key items

Two things record progress, and they gate different things.
- **The story flags** (`gStoryFlags[0]`, a bit for each boss's placement row, set when its battle is won:
  [BATTLE.md](BATTLE.md)) have three readers: `LoadMapBoss` does not load a beaten boss; an NPC of talk type 5
  (`NPC_TALK_BOSS_FLAG`) says its `altMessage` once its boss is beaten ([NPCS.md](NPCS.md)); and a save keeps them
  ([SAVE.md](SAVE.md)).
- **The key items** open the way: 19 of the 538 doors test an item in the inventory (`DOOR_NEEDS_ITEM`, or
  `DOOR_REFUSES_ITEM` for a door that is passable only without it; [MOVEMENT.md](MOVEMENT.md)). Items 20 to 23 are the
  drops of bosses 0, 1, 2 and 4 (`gBossBaseData`'s `itemDrop`), and items 24 and 25 are gifts of two NPCs (talk type 2).
  No code removes them (`RemoveKeyItem` has no caller) and they have no use, so once held they stay.

[WORLD.md](WORLD.md#what-opens-the-way) names the six items, where each comes from and its doors, shows how the bosses
bar the way as well, and works out the order of the story from both.

The way therefore opens for whoever holds the item, whether or not the boss's story flag is set. A port or a mod that
tests the flags instead behaves differently from the original.

A boss's drop, like a monster's, is refused when Brian already holds 3 of the item or 141 items in all (`UpdateBrian`;
[INTERFACE.md](INTERFACE.md)), and nothing else gives items 20 to 23. According to the data, a player who takes every
item and uses none can hold at most 142 ([INTERFACE.md](INTERFACE.md)), so the data does not rule out that the last key
item is refused. This is a conclusion from the data and has not been reproduced in play.

## Where the other states are

Each part of the game keeps states of its own beside the ones above. Their names, with what sets and what reads each,
are in the headers:
  - the kinds of door (`DOOR_`, at `MapDoor.flags`, with what each does on leaving and on arriving);
  - the title's states (`TITLE_STATE_`, `TITLE_MENU_`), the Start menu's (`MENU_`), the save pages' (`SAVE_MENU_`,
    [SAVE.md](SAVE.md)) and the Controller Pak manager's (`PAK_MENU_`);
  - the message windows' flag word (`MESSAGE_`, [INTERFACE.md](INTERFACE.md#message-windows));
  - the sound and music ids (`src/audio/sound_ids.h`);
  - the camera's modes and flags, and the light records' flags ([VIEW.md](VIEW.md));
  - the bits of an effect, its material and a model's part (`EFFECT_`, `PROJ_TEX_`, `PART_`).

Two kinds of number have no names. The animation ids of people and map objects are the rows of each model's own table
([NPCS.md](NPCS.md) says what the rows are). The steps that a function counts through by itself, an attack's phases or a
fade's, are explained by the comments beside them.
