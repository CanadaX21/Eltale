# The source, by system

One folder for each system of the game, with everything that belongs to it: the code, the headers, the names, the
declarations of its data. [The architecture page](../docs/ARCHITECTURE.md) goes through every file.

| Folder | What is in it | Read |
|---|---|---|
| `actors/` | Brian, in four parts: `player.c` is what he does, `player_model.c` his model, `player_tables.c` his numbers and animations. `npc_enemy.c`: **the people, then the enemies**, with their turns and the choice of a move. `boss.c`: the bosses and the story's progress. `model.c` animates and draws them all | [Brian](../docs/PLAYER.md), [people](../docs/NPCS.md), [monsters](../docs/MONSTERS.md) |
| `audio/` | `sound.c` decides: which song plays where, when a sound starts. `audio.c` carries it out: the audio thread, the players, the sound effects' scripts | [Sound and music](../docs/AUDIO.md) |
| `battle/` | `encounter.c`: how a battle starts, goes on and ends. `spells.c`: every spell, from casting to its effect | [Battles](../docs/BATTLE.md), [spells](../docs/SPELLS.md) |
| `cutscenes/` | `intro/`: the splash screens and the intro. `ending_text.c`: the ending's scenes. `epilogue/`. `staff_credits.c`. `scene2d.inc.c` plays a 2D scene: one source that the intro and the epilogue each compile | [Presentation](../docs/PRESENTATION.md) |
| `graphics/` | `camera.c`, `lighting.c` (with the time of day), `shadow.c`, `effects.c`, `dust.c` (every particle), `screen_fade.c` | [The view](../docs/VIEW.md), [effects](../docs/EFFECTS.md) |
| `interface/` | every menu and all text on the screen. `hud_items.c`: **the HUD, then the inventory and the use of items**. `start_menu.c`. `save_menu.c`: the save pages, and what a save records. `title/`: the title screen. `pak_menu/`: the Controller Pak manager. `message.c`, `text.c` | [The interface](../docs/INTERFACE.md), [saves](../docs/SAVE.md) |
| `system/` | `main.c`: start-up, the loop of each mode of the game, the frame. `boot.c`: the threads' start. `controller.c`: the controllers and the Controller Pak. `dma.c`: copies from the ROM. `math.c`, `spline.c`, `overlay.c` | [The game's flow](../docs/GAME_FLOW.md) |
| `world/` | `map.c` loads and draws a map, `map_tables.c` has a row for each. `collision.c`: floors, walls, doors. `map_objects.c`: chests. `spirits.c`, `signs.c` | [Maps](../docs/MAPS.md), [movement](../docs/MOVEMENT.md) |
| `sched/`, `libultra/` | Nintendo's: the sample scheduler, six modules of the library | [The platform](../docs/PLATFORM.md) |

Files of your own go into `src/mods/` ([Adding files](../docs/NEW_FILES.md)).

**A file's name says what it holds.**

| Name | What it holds |
|---|---|
| `<module>.c`, `<module>.h` | the code and its variables; beside it, what other modules may use of them |
| `*_tables.c` | tables that the module of the same name reads, and no code |
| `*_types.h` | the structures and constants of the system. `common.h` includes them all, so every file knows them |
| `*_ids.h` | the names of the game's numbers: `MAP_DONDORAN`, `ITEM_FRESH_BREAD`, `SPELL_FIRE_BALL_1` |
| `*_data.h` | the records in the files that `./configure` writes to `assets/` from your ROM |
| a folder inside a system's folder | a program of its own, which the game loads only when it needs it: the title screen, the Controller Pak manager, the intro, the epilogue. The rest of the game cannot call its functions at other times |

## Where to change what

| To change | Open | What else it touches |
|---|---|---|
| which song plays in a place | `gMapBgmTable` in `audio/sound.c` | the first row that fits is taken, so a room's row stands before its map's |
| a song itself | `assets/audio/songs/` | [Changing the audio](../docs/AUDIO.md#changing-the-audio) |
| the HUD | `interface/hud_items.c`; its pictures, in `assets/interface/hud/` | [Where everything is](../docs/INTERFACE.md) |
| a menu | `interface/start_menu.c`, `save_menu.c`, `title/title_menu.c` | the menus share one sheet of pictures, declared in `interface/interface_data.h` with the save pages' texts |
| which move an enemy picks | the moves in `assets/actors/monsters/shared/set_0/` to `set_5/`; the rule, `PickEnemyAIOption` in `actors/npc_enemy.c` | the distance a move is picked from is stored apart from how far it reaches |
| how far a spell reaches | its record in `assets/battle/spells/`; `battle/spells.c` | everyone who casts it: [Changing a spell](../docs/SPELLS.md#changing-a-spell) |
| how many items Brian can carry | `INVENTORY_SIZE` in `interface/interface_types.h`; the code in `interface/hud_items.c` | a save has room for 150 items: [To save more](../docs/SAVE.md#to-save-more) |
| what a save holds | `interface/save_format.h`; `WriteSaveRecord` and `ReadSaveRecord` in `interface/save_menu.c` | saves that exist already |
| Brian's numbers in a new game, the experience each level takes | `actors/player_tables.c` | [Growth](../docs/BATTLE.md#growth) |
| a room, its doors, its people | its folder in `assets/world/maps/` | [Changing a map](../docs/MAPS.md#changing-a-map) |

## Before you look for something

- **`assets/` is not on GitHub.** `./configure` writes it from your own ROM: the maps, monsters, spells, texts, pictures
  and sounds, as files that can be edited. [The game's data](../docs/ASSETS.md) says how to change one and keep the
  change.
- **A system can be wider than its folder.** A battle runs through seven files in four folders;
  [Battles](../docs/BATTLE.md#where-it-lives) lists them.
- **After a change to a header,** run `python3 tools/bss_order.py fix` before you build the original ROM. The compiler
  places variables by the order of the declarations it has read ([Declarations](../docs/DECLARATIONS.md)).
