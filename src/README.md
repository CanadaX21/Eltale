# The source, by system

One folder for each system of the game. A module is a C file with its header beside it: the `.c` holds the code and the
data, the `.h` says what other modules may use. [The architecture page](../docs/ARCHITECTURE.md) goes through every
file.

| Folder | What is in it | Read |
|---|---|---|
| `system/` | `main.c`: start-up, the loop of each mode of the game, the frame. `boot.c`: the threads' start. `controller.c`: the controllers and the Controller Pak. `dma.c`: copies from the ROM. `math.c`, `spline.c`, `overlay.c` | [The game's flow](../docs/GAME_FLOW.md) |
| `audio/` | `sound.c` decides: which song plays where, when a sound starts. `audio.c` carries it out: the audio thread, the players, the sound effects' scripts. `sound_ids.h`: the names of the songs and sounds | [Sound and music](../docs/AUDIO.md) |
| `world/` | `map.c` loads and draws a map, `map_tables.c` has a row for each. `collision.c`: floors, walls, doors. `map_objects.c`: chests. `spirits.c`, `signs.c` | [Maps](../docs/MAPS.md), [movement](../docs/MOVEMENT.md) |
| `actors/` | `player.c`: Brian. `npc_enemy.c`: **the people, then the enemies**, with their turns and the choice of a move. `boss.c`: the bosses and the story's progress. `model.c` animates and draws them all. `*_tables.c`, `boss_anims.c`: their data | [Brian](../docs/PLAYER.md), [people](../docs/NPCS.md), [monsters](../docs/MONSTERS.md) |
| `battle/` | `encounter.c`: how a battle starts, goes on and ends. `spells.c`: every spell, from casting to its effect | [Battles](../docs/BATTLE.md), [spells](../docs/SPELLS.md) |
| `graphics/` | `camera.c`, `lighting.c` (with the time of day), `shadow.c`, `effects.c`, `dust.c` (every particle), `screen_fade.c` | [The view](../docs/VIEW.md), [effects](../docs/EFFECTS.md) |
| `interface/` | `hud_items.c`: **the HUD, then the inventory and the use of items**. `start_menu.c`. `save_menu.c`: the save pages, and what a save records. `message.c`, `text.c` | [The interface](../docs/INTERFACE.md), [saves](../docs/SAVE.md) |
| `ending/` | `ending_text.c`: the ending's scenes. `staff_credits.c` | [Presentation](../docs/PRESENTATION.md) |
| `overlays/` | programs that are in memory only at times: the title, the intro, the epilogue, the Controller Pak manager. `scene2d.inc.c` is one source that two of them compile | [Presentation](../docs/PRESENTATION.md) |
| `sched/`, `libultra/` | Nintendo's: the sample scheduler, six modules of the library | [The platform](../docs/PLATFORM.md) |
| `brian_model/` | the tables at the start of Brian's model | [Brian](../docs/PLAYER.md) |

Files of your own go into `src/mods/` ([Adding files](../docs/NEW_FILES.md)).

## Where to change what

| To change | Open | What else it touches |
|---|---|---|
| which song plays in a place | `gMapBgmTable` in `audio/sound.c` | the first row that fits is taken, so a room's row stands before its map's |
| a song itself | `assets/audio/songs/` | [Changing the audio](../docs/AUDIO.md#changing-the-audio) |
| which move an enemy picks | the moves in `assets/monsters_0/` to `monsters_5/`; the rule, `PickEnemyAIOption` in `actors/npc_enemy.c` | the distance a move is picked from is stored apart from how far it reaches |
| how far a spell reaches | its record in `assets/spell_bank/`; `battle/spells.c` | everyone who casts it: [Changing a spell](../docs/SPELLS.md#changing-a-spell) |
| how many items Brian can carry | `INVENTORY_SIZE` in `include/game_types.h`; the code in `interface/hud_items.c` | a save has room for 150 items: [To save more](../docs/SAVE.md#to-save-more) |
| what a save holds | `include/save_format.h`; `WriteSaveRecord` and `ReadSaveRecord` in `interface/save_menu.c` | saves that exist already |
| Brian's numbers in a new game, the experience each level takes | `actors/player_tables.c` | [Growth](../docs/BATTLE.md#growth) |
| a room, its doors, its people | `assets/map_00/` to `map_35/` | [Changing a map](../docs/MAPS.md#changing-a-map) |

## Before you look for something

- **`assets/` is not on GitHub.** `./configure` writes it from your own ROM: the maps, monsters, spells, texts, pictures
  and sounds, as files that can be edited. [The game's data](../docs/ASSETS.md) says how to change one and keep the
  change.
- **A system can be wider than its folder.** A battle runs through seven files in four folders;
  [Battles](../docs/BATTLE.md#where-it-lives) lists them.
- **After a change to a header,** run `python3 tools/bss_order.py fix` before you build the original ROM. The compiler
  places variables by the order of the declarations it has read ([Declarations](../docs/DECLARATIONS.md)).
