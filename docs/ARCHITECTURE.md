# Source architecture

[Documentation](README.md) · Project overview

This page introduces the source to a developer who has not worked on it before. It lists where to find each kind of
information, outlines how the game runs, describes every source file and the systems that span several of them, and
defines the terms that the source uses.

**Where to find the rest.** The [documentation index](README.md) describes every page. Continue with
[GAME_FLOW.md](GAME_FLOW.md), which follows the game from power-on to the staff credits, and then read the page of the
system you are working on. The tables below list that page next to the system's code and data.

**On this page:** [Where to find what](#where-to-find-what) · [How the game runs](#how-the-game-runs) · [The source
files](#the-source-files) · [Where a system lives](#where-a-system-lives) · [Words the source
uses](#words-the-source-uses) · [Names kept from the Quest 64
decompilations](#names-kept-from-the-quest-64-decompilations) · [What is not in C](#what-is-not-in-c)

## Where to find what

| To find | Look at |
|---|---|
| where the game starts | the boot entry at ROM 0x1000 (`asm/entry.s`), `boot` and `idle` in `src/system/boot.c`, then `mainproc` in `src/system/main.c`: the start-up, then a loop that runs one game mode at a time (`gGameMode`): `FieldLoop` for play, `TitleLoop`, `IntroLoop`, `MenuLoop`, `EndingLoop` (the ending's scenes), `EpilogueLoop`, `StaffCreditsLoop` ([GAME_FLOW.md](GAME_FLOW.md)) |
| the game's types, structures and constants | its system's `_types.h`: `src/actors/actor_types.h`, `src/battle/battle_types.h`, `src/graphics/graphics_types.h`, `src/world/world_types.h`, `src/interface/interface_types.h`, `src/system/system_types.h`; the vectors and matrices in `include/game_types.h`; what one module alone uses in the header beside its C file |
| a function's or a variable's declaration | its module's header, beside the C file: `src/actors/player.h` for `src/actors/player.c` ([DECLARATIONS.md](DECLARATIONS.md) says where every kind is declared and lists the few exceptions) |
| a function or a variable by name or address | `symbol_addrs.txt` (names and addresses for splat and the linker); `undefined_syms.jp.txt` (link names the C uses that the split does not define, and the linker's checks) |
| what is where in the ROM, and which function loads it | `eltail.jp.yaml`, whose comments give every segment; the blocks in short: [ROM_MAP.md](ROM_MAP.md) |
| the maps, the NPCs, the monsters and bosses, the spells, Brian's model, the dialogue | the files `./configure` writes in `assets/`, declared in `src/world/map_data.h`, `src/actors/` (`npc_data.h`, `monster_data.h`, `boss_data.h`, `player_model.h`), `src/battle/spell_data.h` and `src/interface/dialogue.h` ([ASSETS.md](ASSETS.md)) |
| which places, people, items, chests and spirits the game has, where each is, and what opens the way | [WORLD.md](WORLD.md), [WORLD_INDEX.md](WORLD_INDEX.md); `tools/world.py` gives the same as JSON |
| which monsters, bosses and spells the game has, what each does, and from where it can reach | [MONSTERS.md](MONSTERS.md), [SPELLS.md](SPELLS.md); `tools/combat.py` gives the same as JSON |
| how a spell flies, how an enemy moves and attacks, how an animation is played: the algorithms | [SPELLS.md](SPELLS.md#how-a-spell-travels), [BATTLE.md](BATTLE.md#what-the-enemies-do), [PLAYER.md](PLAYER.md#how-the-game-loads-selects-and-plays-an-animation) |
| what a Japanese name in the source refers to | [WORLD.md](WORLD.md), `tools/world_names.tsv` |
| what a number in the extracted data is | `tools/record_columns.tsv`; the names in `src/world/map_ids.h`, `src/interface/item_ids.h`, `src/battle/spell_ids.h`, `src/actors/enemy_ids.h` |
| the game's text and its two fonts | [TEXT.md](TEXT.md), `text/`, `tools/text_codec.py` |
| the menus, the HUD, the message windows and the items | [INTERFACE.md](INTERFACE.md), `src/interface/interface_data.h` |
| the sounds, the songs and the samples | [AUDIO.md](AUDIO.md), `src/audio/sound_ids.h`; the samples' WAV files `./configure` writes in `assets/audio/samples/` |
| the camera, the lights and how a frame is drawn | [VIEW.md](VIEW.md), `tools/gfx_census.py` |
| how Brian and the actors move, and what the maps' collision data means | [MOVEMENT.md](MOVEMENT.md), `src/world/collision.h` |
| the splash and intro, the title, the ending's scenes, the epilogue and the staff credits | [PRESENTATION.md](PRESENTATION.md), `src/cutscenes/scene2d.h` (the 2D scene format the intro and the epilogue share) |
| every image and palette, with a stable identity and what loads it; the records' layouts, regions, blocks and root tables | [CATALOGUE.md](CATALOGUE.md); `ninja -f catalogue.ninja build/eltail.jp.catalogue.json` writes it |
| the effects: the particles, the flames, the dust and their art | [EFFECTS.md](EFFECTS.md) |
| what is in RAM, where and when, and what can grow | [MEMORY.md](MEMORY.md), `tools/memory_layout.tsv` |
| what else a change to a monster, a spell, a room, a person, an item, a scene or the save affects | [ASSETS.md](ASSETS.md#what-else-a-change-affects), which leads to each page's table |
| what links the systems when something new is added (an NPC, a line, an item), and the limit each sets | [ADDING_CONTENT.md](ADDING_CONTENT.md) |
| what the original does when it runs, measured in an emulator, and how to check a statement or answer a new question | [OBSERVING.md](OBSERVING.md), `tools/observe/` (optional) |
| what a port must supply, what a host compiler reports, and the game's defects a port must keep harmless | [PORTING.md](PORTING.md), `tools/n64recomp.toml` (N64Recomp's configuration for this build) |
| why some code is written the way it is | the comments at the code, and the documented exceptions in [METHODOLOGY.md](METHODOLOGY.md#documented-exceptions) |

## How the game runs

- **Threads.** The boot entry clears main's `.bss` from `gBootStack` up ([MEMORY.md](MEMORY.md)) and jumps to `boot`
  (`src/system/boot.c`). `boot` initialises the system and starts the idle thread (`idle`), and `idle` starts the PI
  manager and the main thread, which runs `mainproc` (`src/system/main.c`). `mainproc` starts the SDK sample scheduler
  (`nnsched`, `src/sched/nnsched.c`, its own threads for the retrace, graphics and audio tasks) and the audio thread
  (`AudioThread`, `src/audio/audio.c`). All game logic runs on the main thread, one frame at a time.
- **The frame.** Each mode's loop reads the controller, updates the systems, builds the frame's display list
  (`BuildFrame`), waits for the scheduler and sends the frame to it, then swaps `gCurrentFrame`. There are two frames,
  `gFrames[2]`. The display lists name some data by RSP segment: segment 2 holds the frame's matrices
  (`gSegment2Matrices`, `src/system/main.h`), segment 1 shared display lists such as Brian's render setup and the shadow
  quad, each declared in the header of the module that draws it.
- **Modes.** `gGameMode` picks the loop: field, menu, title, splash, the ending's scenes, the epilogue, the staff
  credits ([GAME_FLOW.md](GAME_FLOW.md)).

The RAM a game uses, outside main's own image (code, data and `.bss` from 0x80000400); [MEMORY.md](MEMORY.md) gives the
whole layout, its one definition (`tools/memory_layout.tsv`), when each region is live and how far each can grow:

| RAM | What | Where it is described |
|---|---|---|
| 0x800C0000 | the spell bank, resident (`gEffectsBlock`) | the spell records' types: `src/battle/battle_types.h`, `src/battle/spell_data.h` |
| 0x80100000 | in play, `gameplay_common`, a block every map uses; at boot, the Controller Pak manager | [MAPS.md](MAPS.md), [SAVE.md](SAVE.md) |
| 0x8010FE00 | an outdoor map; or `interiors_common`, with an interior map after it at 0x801539F0 | [MAPS.md](MAPS.md) |
| 0x801C0000 | `gEventBlob`: the ending's data (two pieces, one for the ending's scenes, one for the staff credits); while the Start menu is open, the Map page's file on show | [GAME_FLOW.md](GAME_FLOW.md), [INTERFACE.md](INTERFACE.md) |
| 0x801E0000, 0x801F8000 | `field_shared` (maps 3, 5, 7, 12); a region block | [MAPS.md](MAPS.md) |
| 0x80200000, 0x80206000 | Brian's animation playing; his model | [PLAYER.md](PLAYER.md) |
| 0x8020C0D0 | the overlay slot: the NPCs' held objects in play; the title, splash and intro, and epilogue overlays | [NPCS.md](NPCS.md) |
| 0x8020E6F0 | the area's monster set (`gMonsterFileBuffer`, battles) or NPC file (`gNpcFileBuffer`, towns), never both | [NPCS.md](NPCS.md), [BATTLE.md](BATTLE.md) |
| 0x802A0000, 0x802A7BC0 | Shannon's block; the boss file (`gBossVAddr`) | [NPCS.md](NPCS.md), [BATTLE.md](BATTLE.md) |
| 0x8039ADB0 | the resident bank (below), then the item icons' palettes (`gInventoryPalette`) | [MEMORY.md](MEMORY.md), [INTERFACE.md](INTERFACE.md) |

The framebuffers, the depth buffer, the audio heap and the RSP's buffers are at fixed addresses, declared in the header
of the module that uses them (`src/system/main.h`, `src/audio/audio.h`) and listed in [MEMORY.md](MEMORY.md).

## The source files

Each folder in `src/` contains everything that belongs to one system: the C files and their headers, the system's types
(`*_types.h`), the named constants for the game's numeric IDs (`*_ids.h`) and the declarations of the extracted data
(`*_data.h`). A folder inside one of them, such as `interface/title/`, is an overlay that the game loads only when
needed. [`src/README.md`](../src/README.md) summarizes this table and lists starting points for common changes. Headers
that do not belong to a single system are in `include/` ([`include/README.md`](../include/README.md)).

The ROM does not record the original file names. The division into files follows the original's compilation units as far
as the ROM reveals them ([below](#how-the-rom-shows-where-a-file-ended)). File names and folders were chosen by this
project, except for the scheduler's and libultra's, which use their known SDK names. Because the original boundaries are
preserved, some systems span several files, and two files cover two subjects each: `npc_enemy.c` (the people, then the
enemies) and `hud_items.c` (the HUD, then the inventory and the use of items). Other Quest 64 and Eltale decompilations
name a file by its ROM offset, so the table gives it. Where each kind of declaration belongs:
[DECLARATIONS.md](DECLARATIONS.md).

| File | ROM offset | What it holds |
|---|---|---|
| `src/system/boot.c` | 0x1050, after the boot entry | `boot` and `idle`: the threads' start |
| `src/system/main.c` | 0x1870 | `mainproc`, the mode loops, `BuildFrame`, `InitNewGame`, `InitGraphics`, the transitions' fades; the game mode, field mode and transition state |
| `src/system/spline.c` | 0x27600 | spline sampling (animation keys, camera paths) |
| `src/system/math.c` | 0x27A90 | random numbers, angles, matrices |
| `src/system/dma.c` | 0x28D20 | ROM reads (`dma_write`); `count_digits` |
| `src/system/controller.c` | 0x363B0 | the controllers and the Controller Pak's notes |
| `src/system/overlay.c` | 0x36DB0 | the overlay loaders (`LoadOvl_TitleScreen`, `LoadOvl_Splash_and_Intro`, `LoadOvl_Epilogue`) |
| `src/audio/sound.c` | 0x2B0F0 | the requests: which song plays where (`RequestMusic`, `FindMapBGM`, `gMapBgmTable`), sound effects now or after a delay (`PlaySound`), the volumes |
| `src/audio/audio.c` | 0x29150 | the audio thread, the music players, sound effects and their scripts |
| `src/world/map.c` | 0xE2A0 | `LoadMap` (with the Return and Exit points), drawing the map (its frame, the translucent models, sky, props, flames), door animations, the map's dust, palettes; the current map's state |
| `src/world/map_tables.c` | 0x577B0 (data) | every map's header (`gMapTable`), the region blocks, the animations of doors and moving models, the flames, the maps' dust, the skies |
| `src/world/collision.c` | 0x113F0 | the floor and wall polls; door triggers and warps (`CheckDoorTriggers`, `SetDoorWarp`, `gPendingWarp`) |
| `src/world/map_objects.c` | 0x140D0 | the objects Brian opens (spawning, drawing, opening, the pick-up message) |
| `src/world/spirits.c` | 0x147A0 | the spirits on the maps |
| `src/world/signs.c` | 0x14D30 | signs: finding and reading them |
| `src/actors/player.c` | 0x3F50 | Brian: his setup, place and arrival, his states, his movement in the field and in battle, the staff, damage to him, growth, spell input, finding someone to talk to; `gPlayerState`, `gBrianStats` |
| `src/actors/player_tables.c` | 0x56940 (data) | Brian's animations and where each lies in the ROM, his numbers in a new game (`gNewGameStats`), the experience tables (`gXPTable`, `gSpiritExpTable`), where he wakes up after a defeat (`gRespawnLocationTbl`) |
| `src/actors/npc_enemy.c` | 0x9D50 | **the NPCs** (its first half: setting up, talking, wandering) and **the enemies** (its second half: spawning, turn order, actions, AI, damage), and the boss effect scripts |
| `src/actors/npc_enemy_tables.c` | 0x56DA0 (data) | the monster sets (`gMonsterSets`), the scripts of the bosses' effects, the people's files by area (`gNpcBlobs`), the opening speech |
| `src/actors/boss.c` | 0xDAE0 | the bosses (loading, spawning, their scenes, `OnBossDefeated`) and **the story flags** (`gStoryFlags`: the bosses beaten) |
| `src/actors/boss_tables.c`, `src/actors/boss_anims.c` | 0xD850A0, 0xD856F0 (data) | data in the resident bank: the boss files' ROM bounds and placements, the bosses' animation tables and names |
| `src/actors/model.c` | 0x20DA0 | animating and drawing models (`SetAnimation`, `DrawModel`) |
| `src/battle/encounter.c` | 0x1FA00 | **the battle's flow**: random encounters, the battle starts, the round and turns, the drop; `gBattleState` |
| `src/battle/spells.c` | 0x17360 | spells: casting, slots, movement, collision, effects, statuses; `SpawnEffectObject` for every effect |
| `src/graphics/lighting.c` | 0x12660 | the time of day, the lights and their animations, palette fades |
| `src/graphics/shadow.c` | 0x13DE0 | shadows |
| `src/graphics/camera.c` | 0x15150 | the camera modes (field, fixed, battle, after a battle), its setups, shake |
| `src/graphics/effects.c` | 0x1B200 | effects: running dust, puffs, sparkles, damage numbers, staff hits, ground rings, projectiles (`gProjSlots`), glows |
| `src/graphics/dust.c` | 0x1E570 | the particle pool: every puff of dust, smoke and sparkle, and how they are drawn |
| `src/graphics/screen_fade.c` | 0x272D0 | the screen fade |
| `src/interface/hud_items.c` | 0x216E0 | the HUD, the monster card, status icons and effects, markers, the MISS label; also **the inventory and item use** (`ItemMenu`, `UseItem`, the item handlers) |
| `src/interface/start_menu.c` | 0x2B530 | the Start menu and its pages (status, map, elements, environment) |
| `src/interface/save_menu.c` | 0x30600 | the save pages (load, save, delete) and the save records (`WriteSaveRecord`, `ReadSaveRecord`) |
| `src/interface/message.c` | 0x337B0 | message windows and the dialogue box |
| `src/interface/text.c` | 0x35EC0 | the font and string drawing |
| `src/cutscenes/ending_text.c` | 0x3B40 | the ending's seven scenes (`LoadEndingScene`) and their timed text pages |
| `src/cutscenes/staff_credits.c` | 0x36E60 | the staff credits' scenes (`gSceneSequence`: `StartSequenceScene`, `StepSequenceScene`, `EndSequenceScene`), camera paths, the credit images |
| `src/interface/title/` | `title_screen.c` 0xDAB5F0, `title_menu.c` 0xDAC190, `title_fade.c` 0xDAE420 | the title screen, three files (`interface/title/title.h`) |
| `src/cutscenes/intro/` | `intro.c` 0xDC62B0, `intro_screens.c` 0xDC9350, `intro_data.c` 0xDCC450 (data) | the splash and intro: two files of code and one of data (`cutscenes/intro/intro.h`); 3 of its 32 functions are assembly in the original build, each with equivalent C ([PORTING.md](PORTING.md#the-non-matching-configuration)) |
| `src/cutscenes/epilogue/epilogue.c` | 0xE22690 | the epilogue, one file (`cutscenes/epilogue/epilogue.h`; its segment keeps the historical name `credits_overlay`); 3 of its 23 functions are assembly in the original build, each with equivalent C |
| `src/cutscenes/scene2d.inc.c` | in both overlays | the 2D scene engine: the functions the intro and the epilogue hold word for word, one source each overlay's first file includes and compiles as its own (`Intro_<name>`, `Epilogue_<name>`; `src/cutscenes/scene2d.h`); all 18 in C |
| `src/interface/pak_menu/pak_menu.c` | 0xDA4570 | the boot-time Controller Pak manager (`interface/pak_menu/pak_menu.h`) |
| `src/sched/nnsched.c` | 0x1130 | the SDK sample scheduler |
| `src/actors/player_model.c` | 0x869620 (data) | Brian's model's tables (`src/actors/player_model.h`) |
| `src/libultra/initialize.c` to `src/libultra/visetevent.c` | `initialize.c` 0x376C0, `createthread.c` 0x37980, `startthread.c` 0x37AD0, `pimgr.c` 0x37C20, `createmesgqueue.c` 0x37E10, `visetevent.c` 0x37E40 | six libultra modules written in C |

The epilogue overlay's data and the intro overlay's images are typed ([PRESENTATION.md](PRESENTATION.md)). The SDK
library code is assembly too; the platform report ([PLATFORM.md](PLATFORM.md)) says what the game takes from it.

### How the ROM shows where a file ended

The compiler pads each file's code and each kind of its data to 16 bytes. Zero words after a function's return therefore
mark the end of a file. If a file's last function happens to end on a 16-byte boundary, there is no padding, and the ROM
cannot show whether a file ended there. This is common: of the 490 places between two functions of one file, about fifty
are compatible with a file boundary in both the code and all of the data. This project divides the code only where
padding shows a boundary. Six of the unproven places are of interest because they separate two subjects or are close to
a proven boundary:

| ROM offset | What a boundary there would separate | Where that is now |
|---|---|---|
| 0xAEA0 | the enemies from the people | inside `src/actors/npc_enemy.c` |
| 0x12610 | `SetDoorWarp` and the function after it from the collision code, joining them to the lighting | `src/graphics/lighting.c` starts at 0x12660 |
| 0x13DF0 | the first, 16-byte function of `shadow.c` from the rest | inside `src/graphics/shadow.c` |
| 0x14760 | `SetMapObjectOpened` from the rest | inside `src/world/map_objects.c` |
| 0x14CF0 | `SetSpiritFound` from the spirits, joining it to the signs | `src/world/signs.c` starts at 0x14D30 |
| 0x25B20 | the items from the HUD | inside `src/interface/hud_items.c` |

**The tables that are files of their own.** `player_tables.c`, `npc_enemy_tables.c` and `map_tables.c` hold data alone,
which follows `sound.c`'s in the ROM. Each of the three blocks is read by other code than the one before it and starts
on a 16-byte boundary, and two of them start behind eight zero bytes that no code reads, as a file's padding leaves
them. So they were probably files of their own in the original too. The bytes are the same either way.

## Where a system lives

| System | Code | Data | Reference |
|---|---|---|---|
| The game's flow | `src/system/main.c` | | [GAME_FLOW.md](GAME_FLOW.md) |
| Brian | `src/actors/player.c`, `src/actors/model.c` | `brian_model`, `brian_anim_NN`, `gBrianStats`, `src/actors/player_tables.c` | [PLAYER.md](PLAYER.md), [BATTLE.md](BATTLE.md) |
| NPCs and talk | `src/actors/npc_enemy.c` (first half), `src/interface/message.c`, `src/interface/text.c` | the NPC files, the maps' NPC lists, the dialogue bank | [NPCS.md](NPCS.md) |
| Battles | `src/battle/encounter.c`, `src/actors/npc_enemy.c` (second half), `src/battle/spells.c`, `src/actors/player.c`, `src/actors/boss.c`, `src/interface/hud_items.c`, `src/graphics/effects.c` | the monster sets, the boss files, the spell bank, `src/actors/npc_enemy_tables.c` | [BATTLE.md](BATTLE.md) |
| Items | `src/interface/hud_items.c` | the item records, names and descriptions (the resident bank's item tail, typed: `assets/interface/items/items.textrecords.inc.c`, `assets/interface/items/items.strings.txt`); the check and use handler tables (`src/interface/hud_items.c`'s .data); the icons (`assets/interface/items/icons/`) | `ITEM_TYPE_` and `ITEM_USE_` (`src/interface/interface_types.h`), [INTERFACE.md](INTERFACE.md), [BATTLE.md](BATTLE.md) |
| Movement and the world collision | `src/world/collision.c` (the collision service, the doors), `src/actors/player.c` (`BrianFieldMovement`, the field states, `MoveBrian`), `src/actors/npc_enemy.c` (`MoveActorWithCollision`, `MoveEnemy`) | the maps' collision faces and walls | [MOVEMENT.md](MOVEMENT.md) |
| Maps and places | `src/world/map.c`, `src/world/map_tables.c`, `src/world/collision.c`, `src/world/map_objects.c`, `src/world/spirits.c`, `src/world/signs.c`, `src/graphics/lighting.c`, `src/graphics/camera.c` | the 36 maps, the shared blocks, `gMapTable` (`src/world/map_tables.c`) | [MAPS.md](MAPS.md) |
| The effects | `src/graphics/dust.c` (the particle pool), `src/graphics/effects.c`, `src/world/map.c` (the flames, the dust emitters, the spinning props), `src/world/spirits.c` (the spirits' sparkles) | the spell bank's particle art and projectiles; `assets/world/effects/` (the flames', the dusts' and the sparkle's art in main's data) | [EFFECTS.md](EFFECTS.md) |
| Progress | `src/actors/boss.c` (the bosses beaten), `src/world/map_objects.c` (objects opened), `src/world/spirits.c` (spirits found) | | [SAVE.md](SAVE.md) |
| Saving | `src/interface/save_menu.c`, `src/system/controller.c`, the Pak manager | | [SAVE.md](SAVE.md) |
| Menus and the HUD | `src/interface/start_menu.c`, `src/interface/save_menu.c`, `src/interface/message.c`, `src/interface/hud_items.c` | main's interface block (the window art, the menu sheet, the background, the gauges; the save pages' texts and tables), the HUD art (resident bank) | [INTERFACE.md](INTERFACE.md) |
| Audio | `src/audio/audio.c`, `src/audio/sound.c` (the requests) | the two sound banks and the sequence bank (`assets/audio/`), the sound scripts (`src/audio/audio.c`), `gMapBgmTable`; the names in `src/audio/sound_ids.h` | [AUDIO.md](AUDIO.md) |
| The view: the frame, the camera, lights and the time of day | `src/system/main.c` (`BuildFrame`), `src/graphics/camera.c`, `src/graphics/lighting.c`, `src/world/map.c` (the map's drawing, its palette), `src/system/math.c` (`WorldToScreen`), `src/graphics/shadow.c` | the maps' camera setups and light records, segment 1's display lists, the frame blocks (`gFrames`); the names in `src/graphics/camera.h`, `src/graphics/lighting.h` | [VIEW.md](VIEW.md) |
| The title, the ending's scenes, the epilogue, the staff credits | `src/interface/title/`, `src/cutscenes/ending_text.c`, `src/cutscenes/epilogue/`, `src/cutscenes/staff_credits.c` | the title's art and prompts; `gEventBlob`'s two files (`gEndingScenes`, `gSceneSequence`); the epilogue's 2D scene: all typed | [PRESENTATION.md](PRESENTATION.md), [GAME_FLOW.md](GAME_FLOW.md) |

## Words the source uses

- **Brian.** The character the player leads, a young spirit tamer (精霊使い). What he is doing is in `gPlayerState`, his
  numbers are in `gBrianStats` (below).
- **element, spirit.** Magic has four elements: fire, earth, water and wind (`ELEMENT_`). Spirits stand about in the
  world and are also won by experience; each one adds a point to the element the player chooses, up to 50. How many he
  has of an element decides which of its spells Brian can cast, and how strong they are ([SPELLS.md](SPELLS.md)). All
  four together are his attack, which is what his staff strikes with ([BATTLE.md](BATTLE.md)).
- **the Wings.** Six items; each carries Brian to one town (`UseWings`, `gWingData`).
- **Shannon.** A character who meets Brian at eight inns along his way and later gives him two of the key items. Her
  model lies in a block of its own, which is loaded with the people of every area (`shannon_actor`).
- **the SDK, libultra.** Nintendo's development kit for the console, and its library, which is linked into the game.
- **splat.** The tool that takes the ROM apart when `./configure` runs; `eltail.jp.yaml` tells it how.
- **ares.** An emulator. Where a page says that something was seen or measured, the original ROM was run in it
  ([OBSERVING.md](OBSERVING.md)).
- **map, submap.** A map is one of the 36 files in `gMapTable` (`gCurrentMap`). A submap is one of its parts, with its
  own models, doors, entrances, cameras, lights and flags (`gCurrentSubmap`, `gSubmapHeader`). The game's rooms and
  local areas are submaps. Identifiers say submap; some older ones say room for the same thing (`gExitRoom`,
  `gReturnRoom`, `InitRoomCamera`, `LoadRoomSigns`, the maps' `RoomN` symbols). The world's pages write one as map.room:
  13.17 is submap 17 of map 13 ([WORLD.md](WORLD.md)).
- **area.** A submap's `area` picks the NPC file of a submap without random battles, and the monster set of one with
  them (`SUBMAP_ENCOUNTERS`). Both start at 0x8020E6F0 in the original: the NPC file at `gNpcFileBuffer` (after the held
  objects), the monster set at `gMonsterFileBuffer`; never both ([MEMORY.md](MEMORY.md)).
- **the kinds of place.** `MAP_IS_TOWN`, `MAP_IS_INTERIOR`, `MAP_IS_FIELD` and `MAP_IS_DUNGEON` (`sMapData.flags`) sort
  the maps; `SUBMAP_` flags mark a submap's own rules.
- **place, change of place.** A map and submap, and the countdown that moves Brian between them
  ([GAME_FLOW.md](GAME_FLOW.md)).
- **field.** Play outside the menus and scenes: `MODE_GAMEPLAY`, `FieldLoop`. Battles happen in the field.
- **actor.** Anything placed and animated: `ActorTransform` holds its place, motion, model and animation. Brian, an
  enemy, an NPC and a map object each have one.
- **battle actor.** `MonsterBattleData`: an actor with its battle stats (`ActorStats`). Brian has one
  (`gPlayerState.brian`) as well as every enemy. The name is the Quest 64 decompilations'.
- **enemy record.** `EnemyAction`: one of the six enemies in a battle (`gEnemies`): its action, timers, HP and MP, AI,
  base data and battle actor. The name is the Quest 64 decompilations'; it is not one action.
- **Brian's stats.** `BrianData1` (`gBrianStats`): his HP, MP, agility, defence, experience, spirits and growth
  counters, the 0x38 bytes a save keeps. The name is the Quest 64 decompilations'.
- **story flags.** `gStoryFlags`: the bosses beaten, one bit each (`SetStoryFlag` after a boss battle won). An NPC with
  `NPC_TALK_BOSS_FLAG` changes its line by one.
- **talk type.** `NpcRecord.talkType`: what talking to an NPC does ([NPCS.md](NPCS.md)).
- **game mode, field mode, transition.** `gGameMode`, `gFieldMode`, `gTransitionStyle` ([GAME_FLOW.md](GAME_FLOW.md)).
- **Return point, Exit point, save point.** The first two are where the Return and Exit spells lead (`gReturnDest`,
  `gExitDest`, set by `LoadMap`). The third is where Brian comes back. After a defeat that is the room of the last inn
  rest (`gSavedMap`, `gSavedSubmap`; before any, a new game's first room). After a load it is the save record's own map
  and room, the same room for every save the game makes ([SAVE.md](SAVE.md)).
- **the resident bank.** A block that is loaded once, at boot, and stays in RAM at 0x8039ADB0: HUD and menu art, the
  item records, names and descriptions, the bosses' data and scene texts. Its segment keeps a historical name that does
  not fit it, `cutscene_bank`. All of it is built from typed sources: the HUD's art and records (one unit), the item
  records and texts, the boss tables, the bosses' data and texts. What nothing refers to stays raw: a 32-byte binary
  piece, and three runs and two 16-byte records in the HUD's unit. A change of size anywhere in it moves what follows,
  and `gInventoryPalette` follows its end.
- **the overlay slot.** RAM at 0x8020C0D0 that the title, splash and intro, and epilogue overlays share with the NPCs'
  held objects.
- **event blobs.** The two files loaded at `gEventBlob`, one at a time: the ending's data (`event_blob_a`: its scenes,
  their texts and NPC records) and the staff credits' (`event_blob_b`: their scenes, camera paths and credit images).
- **the ending, the epilogue, the staff credits.** The game's end, in order: the ending's seven scenes (`MODE_ENDING`,
  `EndingLoop`, `gEndingScenes`), the epilogue (`MODE_EPILOGUE`, `EpilogueLoop`: a narration over a painting of the
  castle in the clouds, with no credits), the staff credits (`MODE_STAFF_CREDITS`, `StaffCreditsLoop`, `gSceneSequence`:
  fourteen scenes of the world with the credit images, then End), then a new game. The epilogue's overlay keeps its
  segment's historical name, `credits_overlay`, which does not describe what it shows. One song (20) runs from the
  epilogue to the end of the staff credits ([GAME_FLOW.md](GAME_FLOW.md)).
- **ids.** What the ROM numbers (the maps, the items, the spells, the monsters of each set, the bosses) has a name in a
  file of its system (`src/world/map_ids.h`, `src/interface/item_ids.h`, `src/battle/spell_ids.h`,
  `src/actors/enemy_ids.h`): `MAP_DONDORAN`, `ITEM_FRESH_BREAD`, `SPELL_FIRE_BALL_1`, `MONSTER0_WERE_HARE`,
  `BOSS_SOLVARING`. Where each name comes from: [WORLD.md](WORLD.md#names).
- **typed source.** An extracted file written as C records of a known type: the maps, NPC files, monster sets, boss
  files, the spell bank and Brian's files.
- **raw.** Data whose type no evidence establishes. It is written as words or bytes and labelled as raw.
- **inferred length.** The length of a table that no field or constant states. The comment over such a table starts with
  "inferred length" ([MAPS.md](MAPS.md), [NPCS.md](NPCS.md)).

## Names kept from the Quest 64 decompilations

This game shares much of its code with Quest 64, and many names come from the Quest 64 decompilations, checked against
this game's code. A Quest name is kept where it is accurate enough. That covers `EnemyAction`, `MonsterBattleData` and
`BrianData1` above, the lower-case function names (`getRandomNumber`, `dma_write`, `string_copy`) and many types and
members in `include/game_types.h` and the systems' `_types.h` files, whose comments say where one came from. A Quest
name that the code contradicts is replaced, with the Quest name in the comment: for example `MODE_MENU` (`MODE_PAUSED`),
`MODE_EPILOGUE` (`MODE_CREDITS`) and the screen fade's flags.

## What is not in C

- in the original build, 7 of the game's functions, each with equivalent C that the non-matching configuration compiles
  ([PORTING.md](PORTING.md)): 3 of the intro overlay's 32 (its scene player and its two Controller Pak questions), 3 of
  the epilogue overlay's 23 (its frame, its scene player and its scrolling backdrop; segment `credits_overlay`) and the
  Controller Pak manager's entry, `ControllerPakMenu`;
- the SDK library code;
- data defined only in assembly (`asm/data/`): six doubles (declared in `src/system/math.h`) and libultra's own data;
- main's binary pieces: the RSP microcode's text, libultra's data, the end-command words between stored items and a few
  interface pieces (two stored blocks of the menu sheet no view names, eight-byte sprite stubs that nothing draws).
  Main's game `.data` is all C. `tools/check_main_data.py` checks that after a build: no name resolves into a binary
  piece but the ones it lists, each with its reason. The resident bank keeps one binary piece, 32 bytes nothing refers
  to. `tools/check_raw_pieces.py` accounts for every binary piece of the ROM ([ASSETS.md](ASSETS.md)).

[PORTING.md](PORTING.md) says what these mean for a port, and [METHODOLOGY.md](METHODOLOGY.md#what-the-figures-cover)
has the figures.
