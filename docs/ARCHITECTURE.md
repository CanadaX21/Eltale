# Architecture: where the game's code and data are

A map of the source for a developer who has not worked on it before. It covers:
- how the game runs;
- what each source file holds;
- where each system lives when it spans several files;
- the words the source uses.

[GAME_FLOW.md](GAME_FLOW.md) follows the game from mode to mode. [MONSTERS.md](MONSTERS.md) and [SPELLS.md](SPELLS.md) have its monsters,
bosses and spells. [WORLD.md](WORLD.md) says what is in it: the places and how
they join, the people, the items, and what opens the way from the first room to the last; [WORLD_INDEX.md](WORLD_INDEX.md)
lists every room and character. The system pages go deeper:
- [BATTLE.md](BATTLE.md): battles;
- [EFFECTS.md](EFFECTS.md): the effects: the particle pool, the flames, the sparkles and the battle's marks;
- [INTERFACE.md](INTERFACE.md): the interface: menus, items, the HUD and message windows;
- [MAPS.md](MAPS.md): maps;
- [MOVEMENT.md](MOVEMENT.md): movement and the world collision: the collision service, the maps' collision data
  and Brian's step;
- [NPCS.md](NPCS.md): NPCs and their talk;
- [PLAYER.md](PLAYER.md): Brian's model and animations;
- [PRESENTATION.md](PRESENTATION.md): the title, the ending's scenes, the epilogue and the staff credits: their data and how to change it;
- [SAVE.md](SAVE.md): saving;
- [TEXT.md](TEXT.md): the game's two text encodings, the glyph tables and the names as the game spells them;
- [VIEW.md](VIEW.md): the frame, the camera, the projection and its culls, lights and the time of day, and the
  graphics commands the game uses.

[ASSETS.md](ASSETS.md) says what `./configure` writes from the ROM and how to change it and keep the change.
[DECLARATIONS.md](DECLARATIONS.md) says where every declaration lives. [METHODOLOGY.md](METHODOLOGY.md) says what
counts as a match, what the figures cover and what a byte match does not prove. [PORTING.md](PORTING.md) says what the
source gives a port and what a port must supply. [OBSERVING.md](OBSERVING.md) says how to run the original game in an
emulator and check, with this build's own symbols and types, what these pages say it does at run time.

## How the game runs

- **Threads.** The boot entry clears main's `.bss` from `gBootStack` up ([MEMORY.md](MEMORY.md)) and jumps to `boot`
  (`src/game/boot.c`). `boot` initialises the system and starts
  the idle thread (`idle`), and `idle` starts the PI manager and the main thread, which runs `mainproc`
  (`src/game/main.c`). `mainproc` starts the SDK sample scheduler (`nnsched`, `src/sched/nnsched.c`, its own threads for the
  retrace, graphics and audio tasks) and the audio thread (`AudioThread`, `src/game/audio.c`). All game logic runs on the
  main thread, one frame at a time.
- **The frame.** Each mode's loop reads the controller, updates the systems, builds the frame's display list
  (`BuildFrame`), waits for the scheduler and sends the frame to it, then swaps `gCurrentFrame`. There are two frames,
  `gFrames[2]`. The display lists name some data by RSP segment: segment 2 holds the frame's matrices (`D_2000000`),
segment 1 shared display lists such as Brian's render setup and the shadow quad (`include/variables.h`).
- **Modes.** `gGameMode` picks the loop: field, menu, title, splash, the ending's scenes, the epilogue, the staff
  credits ([GAME_FLOW.md](GAME_FLOW.md)).

The RAM a game uses, outside main's own image (code, data and `.bss` from 0x80000400); [MEMORY.md](MEMORY.md) gives
the whole layout, its one definition (`tools/memory_layout.tsv`), when each region is live and how far each can grow:

| RAM | What | Where it is described |
|---|---|---|
| 0x800C0000 | the spell bank, resident (`gEffectsBlock`) | the spell records' types: `include/structs.h`, `include/spell_bank.h` |
| 0x80100000 | in play, `gameplay_common`, a block every map uses; at boot, the Controller Pak manager | [MAPS.md](MAPS.md), [SAVE.md](SAVE.md) |
| 0x8010FE00 | an outdoor map; or `interiors_common`, with an interior map after it at 0x801539F0 | [MAPS.md](MAPS.md) |
| 0x801C0000 | `gEventBlob`: the ending's data (two pieces, one for the ending's scenes, one for the staff credits); while the Start menu is open, the Map page's file on show | [GAME_FLOW.md](GAME_FLOW.md), [INTERFACE.md](INTERFACE.md) |
| 0x801E0000, 0x801F8000 | `field_shared` (maps 3, 5, 7, 12); a region block | [MAPS.md](MAPS.md) |
| 0x80200000, 0x80206000 | Brian's animation playing; his model | [PLAYER.md](PLAYER.md) |
| 0x8020C0D0 | the overlay slot: the NPCs' held objects in play; the title, splash and intro, and epilogue overlays | [NPCS.md](NPCS.md) |
| 0x8020E6F0 | the area's monster set (`gMonsterFileBuffer`, battles) or NPC file (`gNpcFileBuffer`, towns), never both | [NPCS.md](NPCS.md), [BATTLE.md](BATTLE.md) |
| 0x802A0000, 0x802A7BC0 | Shannon's block; the boss file (`gBossVAddr`) | [NPCS.md](NPCS.md), [BATTLE.md](BATTLE.md) |
| 0x8039ADB0 | the resident bank (the "cutscene bank", below), then the item icons' palettes (`gInventoryPalette`) | [MEMORY.md](MEMORY.md), [INTERFACE.md](INTERFACE.md) |

The framebuffers, the depth buffer, the audio heap and the RSP's buffers are at fixed addresses, declared in
`include/variables.h` and listed in [MEMORY.md](MEMORY.md).

## The source files

The ROM does not record the original file names. The files here are the original compilation units, cut where the
code shows a unit boundary, and named by what they hold (other Quest 64 and Eltale decomps name them by
their ROM offset: the README's file-name table maps the two). One unit holds whatever its original file held, so some systems span several files, and some files
hold more than their name says (below). Every unit has its own header in `include/game/`, named as its module;
it declares the unit's functions, types and state ([DECLARATIONS.md](DECLARATIONS.md)).

| File | Module | What it holds |
|---|---|---|
| `src/game/boot.c` | `game/boot` | `boot` and `idle`: the threads' start |
| `src/sched/nnsched.c` | `sched/nnsched` | the SDK sample scheduler |
| `src/game/main.c` | `game/main` | `mainproc`, the mode loops, `BuildFrame`, `InitNewGame`, `InitGraphics`, the transitions' fades; the game mode, field mode and transition state |
| `src/game/ending_text.c` | `game/ending_text` | the ending's seven scenes (`LoadEndingScene`) and their timed text pages |
| `src/game/player.c` | `game/player` | Brian: his setup, place and arrival, his states, his movement in the field and in battle, the staff, damage to him, growth, spell input, finding someone to talk to; `gPlayerState`, `gBrianStats` |
| `src/game/enemy.c` | `game/enemy` | **the NPCs** (its first half: setting up, talking, wandering) and **the enemies** (its second half: spawning, turn order, actions, AI, damage), and the boss effect scripts |
| `src/game/boss.c` | `game/boss` | the bosses (loading, spawning, their scenes, `OnBossDefeated`) and **the story flags** (`gStoryFlags`: the bosses beaten) |
| `src/game/map.c` | `game/map` | `LoadMap` (with the Return and Exit points), drawing the map (its frame, the translucent models, sky, props, flames), door animations, the map's dust, palettes; the current map's state |
| `src/game/collision.c` | `game/collision` | the floor and wall polls; door triggers and warps (`CheckDoorTriggers`, `SetDoorWarp`, `gPendingWarp`) |
| `src/game/lighting.c` | `game/lighting` | the time of day, the lights and their animations, palette fades |
| `src/game/shadow.c` | `game/shadow` | shadows |
| `src/game/map_objects.c` | `game/map_objects` | the objects Brian opens (spawning, drawing, opening, the pick-up message) |
| `src/game/spirits.c` | `game/spirits` | the spirits on the maps |
| `src/game/signs.c` | `game/signs` | signs: finding and reading them |
| `src/game/camera.c` | `game/camera` | the camera modes (field, fixed, battle, after a battle), its setups, shake |
| `src/game/spells.c` | `game/spells` | spells: casting, slots, movement, collision, effects, statuses; `SpawnEffectObject` for every effect |
| `src/game/effects.c` | `game/effects` | effects: running dust, puffs, sparkles, damage numbers, staff hits, ground rings, projectiles (`gProjSlots`), glows |
| `src/game/dust.c` | `game/dust` | dust puffs |
| `src/game/encounter.c` | `game/encounter` | **the battle's flow**: random encounters, the battle starts, the round and turns, the drop; `gBattleState` |
| `src/game/model.c` | `game/model` | animating and drawing models (`SetAnimation`, `DrawModel`) |
| `src/game/hud.c` | `game/hud` | the HUD, the monster card, status icons and effects, markers, the MISS label; also **the inventory and item use** (`ItemMenu`, `UseItem`, the item handlers) |
| `src/game/screen_fade.c` | `game/screen_fade` | the screen fade |
| `src/game/spline.c` | `game/spline` | spline sampling (animation keys, camera paths) |
| `src/game/math.c` | `game/math` | random numbers, angles, matrices |
| `src/game/dma.c` | `game/dma` | ROM reads (`dma_write`); `count_digits` |
| `src/game/audio.c` | `game/audio` | the audio thread, the music players, sound effects and their scripts |
| `src/game/sound.c` | `game/sound` | music and sound requests (`RequestMusic`, `PlaySound`), then **main's game tables in its data**: the map table (`gMapTable`), the monster sets' and NPC files' ROM ranges, Brian's animation table, the experience tables (`gXPTable`, `gSpiritExpTable`), the new game's stats, the respawn table, door animations, flames, the maps' dust, the sky records, the opening speech. They are declared in `game/sound.h` because this unit defines them |
| `src/game/start_menu.c` | `game/start_menu` | the Start menu and its pages (status, map, elements, environment) |
| `src/game/save_menu.c` | `game/save_menu` | the save pages (load, save, delete) and the save records (`WriteSaveRecord`, `ReadSaveRecord`) |
| `src/game/message.c` | `game/message` | message windows and the dialogue box |
| `src/game/text.c` | `game/text` | the font and string drawing |
| `src/game/controller.c` | `game/controller` | the controllers and the Controller Pak's notes |
| `src/game/overlay.c` | `game/overlay` | the overlay loaders (`LoadOvl_TitleScreen`, `LoadOvl_Splash_and_Intro`, `LoadOvl_Epilogue`) |
| `src/game/staff_credits.c` | `game/staff_credits` | the staff credits' scenes (`gSceneSequence`: `StartSequenceScene`, `StepSequenceScene`, `EndSequenceScene`), camera paths, the credit images |
| `src/game/boss_tables.c`, `src/game/boss_anims.c` | `game/boss_tables`, `game/boss_anims` | data in the cutscene bank: the boss files' ROM bounds and placements, the bosses' animation tables and names |
| `src/title_overlay/` | `title_overlay/` | the title screen, three files (`game/title.h`) |
| `src/intro_overlay/` | `intro_overlay/` | the splash and intro: two files of code and one of data (`game/intro.h`); 3 of its 32 functions are assembly in the original build, each with equivalent C (PORTING.md, "The non-matching configuration") |
| `src/epilogue_overlay/epilogue.c` | `epilogue_overlay/` | the epilogue, one file (`game/epilogue.h`; its segment keeps the historical name `credits_overlay`); 3 of its 23 functions are assembly in the original build, each with equivalent C |
| `src/scene2d/scene2d.inc.c` | `scene2d/` | the 2D scene engine: the functions the intro and the epilogue hold word for word, one source each overlay's first file includes and compiles as its own (`Intro_<name>`, `Epilogue_<name>`; `include/scene2d.h`); all 18 in C |
| `src/pak_menu_module/pak_menu.c` | `pak_menu_module/pak_menu` | the boot-time Controller Pak manager (`game/pak_menu.h`) |
| `src/brian_model/brian_model.c` | `brian_model/brian_model` | Brian's model's tables (`include/brian.h`) |
| `src/libultra/initialize.c` to `src/libultra/visetevent.c` | `libultra/` | six libultra modules written in C |

The epilogue overlay's data and the intro overlay's images are typed ([PRESENTATION.md](PRESENTATION.md)). The SDK library code is assembly too; the platform report (`PLATFORM.md`) says
what the game takes from it.

**Cuts the code does not settle.** IDO pads each object's code to 16 bytes, so zero words after a function's return
mark the end of a unit, unless its last function happens to end on a 16-byte boundary. Six cuts fall where no such
words are. Another public decompilation of this game (Acranon/eltale-decomp) places them differently, and its C compiles to
this ROM's code, function for function (the two projects' ROM files differ: [PORTING.md](PORTING.md)):

| ROM offset | There | Here |
|---|---|---|
| 0xAEA0 | a new unit (the enemies apart from the NPCs) | inside `src/game/enemy.c` |
| 0x12610 | the lighting unit starts here (`SetDoorWarp` and the next function in it) | `src/game/lighting.c` starts at 0x12660 |
| 0x13DF0 | a new unit (`shadow.c`'s first, 16-byte function on its own) | inside `src/game/shadow.c` |
| 0x14760 | a new unit (`SetMapObjectOpened` on its own) | inside `src/game/map_objects.c` |
| 0x14CF0 | the signs' unit starts here (with `SetSpiritFound`) | `src/game/signs.c` starts at 0x14D30 |
| 0x25B20 | a new unit (the items apart from the HUD) | inside `src/game/hud.c` |

At each of these offsets the function before ends exactly on a 16-byte boundary, so the code alone cannot decide. The
files keep their cuts until the evidence of the data, .rodata or .bss settles one.

## Where a system lives

| System | Code | Data | Reference |
|---|---|---|---|
| The game's flow | `src/game/main.c` | | [GAME_FLOW.md](GAME_FLOW.md) |
| Brian | `src/game/player.c`, `src/game/model.c` | `brian_model`, `brian_anim_NN`, `gBrianStats` | [PLAYER.md](PLAYER.md), [BATTLE.md](BATTLE.md) |
| NPCs and talk | `src/game/enemy.c` (first half), `src/game/message.c`, `src/game/text.c` | the NPC files, the maps' NPC lists, the dialogue bank | [NPCS.md](NPCS.md) |
| Battles | `src/game/encounter.c`, `src/game/enemy.c` (second half), `src/game/spells.c`, `src/game/player.c`, `src/game/boss.c`, `src/game/hud.c`, `src/game/effects.c` | the monster sets, the boss files, the spell bank | [BATTLE.md](BATTLE.md) |
| Items | `src/game/hud.c` | the item records, names and descriptions (the cutscene bank's item tail, typed: `assets/items.textrecords.inc.c`, `assets/items.strings.txt`); the check and use handler tables (`src/game/hud.c`'s .data); the icons (`assets/item_icons/`) | `ITEM_TYPE_` and `ITEM_USE_` (`include/quest_types.h`), [INTERFACE.md](INTERFACE.md), [BATTLE.md](BATTLE.md) |
| Movement and the world collision | `src/game/collision.c` (the collision service, the doors), `src/game/player.c` (`BrianFieldMovement`, the field states, `MoveBrian`), `src/game/enemy.c` (`MoveActorWithCollision`, `MoveEnemy`) | the maps' collision faces and walls | [MOVEMENT.md](MOVEMENT.md) |
| Maps and places | `src/game/map.c`, `src/game/collision.c`, `src/game/map_objects.c`, `src/game/spirits.c`, `src/game/signs.c`, `src/game/lighting.c`, `src/game/camera.c` | the 36 maps, the shared blocks, `gMapTable` (`src/game/sound.c`) | [MAPS.md](MAPS.md) |
| The effects | `src/game/dust.c` (the particle pool), `src/game/effects.c`, `src/game/map.c` (the flames, the dust emitters, the spinning props), `src/game/spirits.c` (the spirits' sparkles) | the spell bank's particle art and projectiles; `assets/effects/` (the flames', the dusts' and the sparkle's art in main's data) | [EFFECTS.md](EFFECTS.md) |
| Progress | `src/game/boss.c` (the bosses beaten), `src/game/map_objects.c` (objects opened), `src/game/spirits.c` (spirits found) | | [SAVE.md](SAVE.md) |
| Saving | `src/game/save_menu.c`, `src/game/controller.c`, the Pak manager | | [SAVE.md](SAVE.md) |
| Menus and the HUD | `src/game/start_menu.c`, `src/game/save_menu.c`, `src/game/message.c`, `src/game/hud.c` | main's interface block (the window art, the menu sheet, the background, the gauges; the save pages' texts and tables), the HUD art (cutscene bank) | [INTERFACE.md](INTERFACE.md) |
| Audio | `src/game/audio.c`, `src/game/sound.c` (the requests) | the two sound banks and the sequence bank (`assets/audio/`), the sound scripts (`src/game/audio.c`), `gMapBgmTable`; the names in `include/game/sound_ids.h` | [AUDIO.md](AUDIO.md) |
| The view: the frame, the camera, lights and the time of day | `src/game/main.c` (`BuildFrame`), `src/game/camera.c`, `src/game/lighting.c`, `src/game/map.c` (the map's drawing, its palette), `src/game/math.c` (`WorldToScreen`), `src/game/shadow.c` | the maps' camera setups and light records, segment 1's display lists, the frame blocks (`gFrames`); the names in `include/game/camera.h`, `include/game/lighting.h` | [VIEW.md](VIEW.md) |
| The title, the ending's scenes, the epilogue, the staff credits | `src/title_overlay/`, `src/game/ending_text.c`, the epilogue overlay, `src/game/staff_credits.c` | the title's art and prompts; `gEventBlob`'s two files (`gEndingScenes`, `gSceneSequence`); the epilogue's 2D scene: all typed | [PRESENTATION.md](PRESENTATION.md), [GAME_FLOW.md](GAME_FLOW.md) |

## Words the source uses

- **map, submap.** A map is one of the 36 files in `gMapTable` (`gCurrentMap`). A submap is one of its parts, with its
  own models, doors, entrances, cameras, lights and flags (`gCurrentSubmap`, `gSubmapHeader`). The game's rooms and
  local areas are submaps. Identifiers say submap; some older ones say room for the same thing (`gExitRoom`,
  `gReturnRoom`, `InitRoomCamera`, `LoadRoomSigns`, the maps' `RoomN` symbols). The world's pages write one as map.room:
  13.17 is submap 17 of map 13 ([WORLD.md](WORLD.md)).
- **area.** A submap's `area` picks the NPC file of a submap without random battles, and the monster set of one with
  them (`SUBMAP_ENCOUNTERS`). Both start at 0x8020E6F0 in the original: the NPC file at `gNpcFileBuffer` (after the
  held objects), the monster set at `gMonsterFileBuffer`; never both ([MEMORY.md](MEMORY.md)).
- **the kinds of place.** `MAP_TOWN`, `MAP_INTERIOR`, `MAP_FIELD` and `MAP_DUNGEON` (`sMapData.flags`) sort the maps;
  `SUBMAP_` flags mark a submap's own rules.
- **place, change of place.** A map and submap, and the countdown that moves Brian between them
  ([GAME_FLOW.md](GAME_FLOW.md)).
- **field.** Play outside the menus and scenes: `MODE_GAMEPLAY`, `FieldLoop`. Battles happen in the field.
- **actor.** Anything placed and animated: `ActorTransform` holds its place, motion, model and animation. Brian, an
  enemy, an NPC and a map object each have one.
- **battle actor.** `MonsterBattleData`: an actor with its battle stats (`ActorStats`). Brian has one
  (`gPlayerState.brian`) as well as every enemy. The name is the Quest 64 decompilations'.
- **enemy record.** `EnemyAction`: one of the six enemies in a battle (`gEnemies`): its action, timers, HP and MP,
  AI, base data and battle actor. The name is the Quest 64 decompilations'; it is not one action.
- **Brian's stats.** `BrianData1` (`gBrianStats`): his HP, MP, agility, defence, experience, spirits and growth
  counters, the 0x38 bytes a save keeps. The name is the Quest 64 decompilations'.
- **story flags.** `gStoryFlags`: the bosses beaten, one bit each (`SetStoryFlag` after a boss battle won). An NPC with
  `NPC_TALK_BOSS_FLAG` changes its line by one.
- **talk type.** `NpcRecord.talkType`: what talking to an NPC does ([NPCS.md](NPCS.md)).
- **game mode, field mode, transition.** `gGameMode`, `gFieldMode`, `gTransitionStyle` ([GAME_FLOW.md](GAME_FLOW.md)).
- **Return point, Exit point, save point.** Where the Return and Exit spells lead (`gReturnDest`, `gExitDest`, set by
  `LoadMap`), and where Brian comes back: after a defeat, the room of the last inn rest (`gSavedMap`,
  `gSavedSubmap`; before any, a new game's first room);
  after a load, the save record's own map and room, the same room for every save the game makes ([SAVE.md](SAVE.md)).
- **the cutscene bank.** A block loaded once at boot and kept resident at 0x8039ADB0 (`cutscene_bank` in the splat
  config; [MEMORY.md](MEMORY.md) calls it the resident bank). Despite the name, what the code reads from it is HUD and
  menu art, the item records, names and descriptions, and the bosses' data and scene texts. All of it is built from
  typed sources: the HUD's art and records (one unit), the item records and texts, the boss tables, the bosses' data
  and texts. What nothing refers to stays raw: a 32-byte binary piece, and three runs and two 16-byte records in the
  HUD's unit. A change of size anywhere in it moves what follows, and `gInventoryPalette` follows its end.
- **the overlay slot.** RAM at 0x8020C0D0 that the title, splash and intro, and epilogue overlays share with the NPCs'
  held objects.
- **event blobs.** The two files loaded at `gEventBlob`, one at a time: the ending's data (`event_blob_a`: its scenes,
  their texts and NPC records) and the staff credits' (`event_blob_b`: their scenes, camera paths and credit images).
- **the ending, the epilogue, the staff credits.** The game's end, in order: the ending's seven scenes (`MODE_ENDING`,
  `EndingLoop`, `gEndingScenes`), the epilogue (`MODE_EPILOGUE`, `EpilogueLoop`: a narration over a painting of the
  castle in the clouds, with no credits), the staff credits (`MODE_STAFF_CREDITS`, `StaffCreditsLoop`,
  `gSceneSequence`: fourteen scenes of the world with the credit images, then End), then a new game. The epilogue's
  overlay keeps its segment's historical name, `credits_overlay`, which does not describe what it shows. One song
  (20) runs from the epilogue to the end of the staff credits ([GAME_FLOW.md](GAME_FLOW.md)).
- **typed sources, raw, inferred length.** Asset files built from C types (the maps, NPC files, monster sets, boss
  files, the spell bank, Brian); bytes no evidence types are labelled raw; a table whose length no code states says
  "inferred length" ([MAPS.md](MAPS.md), [NPCS.md](NPCS.md)).

## Names kept from the Quest 64 decompilations

About 600 of the game's functions are identical to Quest 64's, and many names come from the Quest 64 decompilations,
checked against this game's code. A Quest name is kept where it is accurate enough. That covers `EnemyAction`,
`MonsterBattleData` and `BrianData1` above, the lower-case function names (`getRandomNumber`, `dma_write`,
`string_copy`), and `include/quest_types.h`, which still holds the types the whole game shares. A Quest name that the
code contradicts is replaced, with the Quest name in the comment: for example `MODE_MENU` (`MODE_PAUSED`), `MODE_EPILOGUE`
(`MODE_CREDITS`) and the screen fade's flags.

## Not in C yet

- in the original build, 7 of the game's functions, each with equivalent C that the non-matching configuration
  compiles (PORTING.md): 3 of the intro overlay's 32 (its scene player and its two Controller Pak questions), 3 of the
  epilogue overlay's 23 (its frame, its scene player and its scrolling backdrop; segment `credits_overlay`) and the
  Controller Pak manager's entry, `ControllerPakMenu`;
- the SDK library code;
- data defined only in assembly (`asm/data/`): six doubles (`include/variables.h`, "Storage defined by assembly") and
  libultra's own data;
- main's binary pieces: the RSP microcode's text, libultra's data, the end-command words between stored items and a few interface pieces
  (the message window's edge, two stored blocks of the menu sheet no view names, eight-byte sprite stubs); main's game
  `.data` is all C, which `tools/check_main_data.py` checks after a build (no name resolves into a binary piece but the
  ones it lists, each with its reason). The cutscene bank keeps one binary piece, 32 bytes nothing refers to.

[PORTING.md](PORTING.md) says what these mean for a port.

The repository's README gives the current figures.
